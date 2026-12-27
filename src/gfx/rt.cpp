// Light of moving things and mirrors, while playing: the structures that rays walk through, reflections with rays, and the shadows that people, dogs and carts throw in the light of the store's lamps.
// Rays need RtMode::Medium or High and a card that can do it. Without them reflections come from the picture itself (ssr.comp) and the shadows from balls and boxes that stand for the bodies (contact.comp).
// Two structures instead of one: the level stands still and is built once (again only when a pane breaks or a door opens), the few things that move are built in every frame. Bodies keep a slot of their own whose triangles follow the skinned vertices.
#include "gfx/rt.h"
#include <algorithm>
namespace bf {
namespace gpu_t {
#include "../../shaders/rt_shared.h"
static_assert(sizeof(PushRt) <= 128);
}
namespace {
constexpr u32 BODIES = 24, THINGS = 1024, NEW_BODIES = 4, CASTERS = 250, BALLS = 12;      // bodies that rays see at once (the nearest), moving things, bodies that get completely new triangles in one frame; things with a shadow, balls per body
constexpr f32 REACH = 45.f, SHADOW_FAR = 32.f;              // moving things farther away than this are not seen by rays, throw no shadow
constexpr VkBuildAccelerationStructureFlagsKHR BODY_FLAGS = VK_BUILD_ACCELERATION_STRUCTURE_PREFER_FAST_TRACE_BIT_KHR | VK_BUILD_ACCELERATION_STRUCTURE_ALLOW_UPDATE_BIT_KHR;
struct Body { u32 key = 0, mesh = NONE, lod = 0, built = 0, used = 0; u64 mask = 0; bool ready = false; VkAccelerationStructureKHR h = VK_NULL_HANDLE; VkDeviceAddress addr = 0; };      // built, used: frame numbers
struct Job { u32 body, first; bool fresh; };                // first: number that is added to the mesh's vertex numbers to reach the skinned copy
struct Near { f32 d; u32 i; bool bends; vec3 c; f32 r; };    // a moving thing around the camera: distance, number in FrameInput::draws, middle and radius
struct {
    Pipe reflect, ray_shadow, ball_shadow, smooth; Image raw, lost[2], occ; u32 cur = 0; bool lost_ok = false;      // raw, lost: shadows of moving things, half size; occ: ambient occlusion with these shadows, for the shading pass
    Image big[3], big_info[3]; u32 big_cur = 0; bool big_ok = false;      // RtMode::High: reflections as large as the picture. 0 = raw, 1 and 2 take turns
    std::vector<Near> near; std::vector<std::vector<std::pair<u32, mat4>>> balls;      // balls: per mesh, bone and its ball
    bool ready = false, still_ok = false; BlasPool pool; std::vector<VkDeviceAddress> blas; std::vector<u32> lod; Tlas still, moving; std::vector<u32> hidden, off; std::vector<VkAccelerationStructureInstanceKHR> list;      // list: everything of the map, off: what is masked in it
    Body body[BODIES]; Buffer body_mem, scratch; u64 scratch_new = 0, scratch_fit = 0; std::vector<Job> jobs; u32 count = 0, still_count = 0; VkDeviceAddress inst_still = 0, inst_moving = 0;
    VkDeviceAddress world = 0; bool rays = false, shadows = false;      // of this frame
} A;
static u64 up(u64 v, u64 a) { return (v + a - 1) / a * a; }
static vec4 row(const mat4& m, int r) { return {m.m[0][r], m.m[1][r], m.m[2][r], m.m[3][r]}; }

// ---- triangles of a body ----
struct BodyShape { std::vector<VkAccelerationStructureGeometryKHR> geo; std::vector<VkAccelerationStructureBuildRangeInfoKHR> range; std::vector<u32> most; VkAccelerationStructureBuildGeometryInfoKHR info; };
static void shape_of(u32 mesh, u32 lod, u64 mask, u32 first, BodyShape& s) {      // hidden parts of the outfit take part without triangles, so that every geometry keeps its number
    const MeshLodRec& l = R.meshes[mesh].lods[lod]; s.geo.clear(); s.range.clear(); s.most.clear();
    for (u32 k = 0; k < l.sub_count; k++) {
        const GpuSub& sub = R.subs[l.first_sub + k]; const u32 f = R.mats[sub.material].gpu.flags, n = (f & MF_SEE_THROUGH) || !(mask >> sub.mask_bit & 1) ? 0u : sub.index_count / 3; VkAccelerationStructureGeometryKHR g{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_KHR}; g.geometryType = VK_GEOMETRY_TYPE_TRIANGLES_KHR; g.flags = VK_GEOMETRY_OPAQUE_BIT_KHR;
        VkAccelerationStructureGeometryTrianglesDataKHR& t = g.geometry.triangles; t = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_TRIANGLES_DATA_KHR}; t.vertexFormat = VK_FORMAT_R32G32B32_SFLOAT; t.vertexData.deviceAddress = R.pos.addr + (u64)first * 12; t.vertexStride = 12; t.maxVertex = l.first_vertex + l.vertex_count - 1; t.indexType = VK_INDEX_TYPE_UINT32; t.indexData.deviceAddress = R.index.addr;
        s.geo.push_back(g); s.range.push_back({n, sub.first_index * 4u, (u32)sub.vertex_offset, 0}); s.most.push_back(n);
    }
    s.info = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_GEOMETRY_INFO_KHR}; s.info.type = VK_ACCELERATION_STRUCTURE_TYPE_BOTTOM_LEVEL_KHR; s.info.flags = BODY_FLAGS; s.info.mode = VK_BUILD_ACCELERATION_STRUCTURE_MODE_BUILD_KHR; s.info.geometryCount = (u32)s.geo.size(); s.info.pGeometries = s.geo.data();
}
static u32 body_lod(const MeshRec& m, f32 d, u32 now) { const u32 last = (u32)m.lods.size() - 1; return std::min(last, d < (now == 1 ? 12.f : 10.f) ? 1u : last); }      // the full detail is never needed: rays see bodies in wet floors and as shadows

// ---- everything that needs waiting: triangles of all things that do not bend, and room for the rest ----
static void drop() {
    if (A.pool.blas.empty() && !A.body_mem) return;
    gpu_wait_idle(); blas_free(A.pool); tlas_free(A.still); tlas_free(A.moving); for (Body& b : A.body) { if (b.h) vk.DestroyAccelerationStructureKHR(gpu.dev, b.h, nullptr); b = {}; } if (A.body_mem) buf_destroy(A.body_mem); if (A.scratch) buf_destroy(A.scratch); A.blas.clear(); A.lod.clear(); A.ready = A.still_ok = false;
}
static void build() {
    drop(); if (!gpu.rt || !A.reflect.h || !R.map.loaded || R.map.inst.empty() || R.set.rt == RtMode::Off) return;
    std::vector<u8> in_map(R.meshes.size()); for (const GpuInst& i : R.map.inst) in_map[i.mesh] = i.flags & IF_FAR ? 2 : 1;      // 2: far land, no ray ever gets there
    std::vector<BlasWant> want; std::vector<u32> of(R.meshes.size(), NONE); A.lod.assign(R.meshes.size(), 0); u64 size = 0; A.scratch_new = A.scratch_fit = 0;
    for (u32 m = 1; m < R.meshes.size(); m++) {
        const MeshRec& r = R.meshes[m]; if (r.lods.empty()) continue;
        if (in_map[m] == 2) continue;
        if (!r.info.skinned) { A.lod[m] = in_map[m] ? 0 : std::min<u32>(1, (u32)r.lods.size() - 1); of[m] = (u32)want.size(); want.push_back({m, A.lod[m]}); continue; }
        if (r.lods.size() < 2) continue;                    // the arms of the first person have one level of detail only and are never seen by rays
        BodyShape s; shape_of(m, 1, ~0ull, 0, s); VkAccelerationStructureBuildSizesInfoKHR z{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_SIZES_INFO_KHR}; vk.GetAccelerationStructureBuildSizesKHR(gpu.dev, VK_ACCELERATION_STRUCTURE_BUILD_TYPE_DEVICE_KHR, &s.info, s.most.data(), &z);
        size = std::max<u64>(size, z.accelerationStructureSize); A.scratch_new = std::max<u64>(A.scratch_new, z.buildScratchSize); A.scratch_fit = std::max<u64>(A.scratch_fit, z.updateScratchSize);
    }
    if (!blas_build(want, A.pool) || !tlas_create(A.still, (u32)R.map.inst.size(), false, "ray tracing level") || !tlas_create(A.moving, THINGS, true, "ray tracing things")) { LOGE("no ray tracing: the structures could not be made"); drop(); return; }
    A.blas.assign(R.meshes.size(), 0); for (u32 m = 0; m < of.size(); m++) if (of[m] != NONE) A.blas[m] = A.pool.blas[of[m]].addr;
    A.list.clear(); A.off.clear(); A.list.reserve(R.map.inst.size()); for (const GpuInst& s : R.map.inst) { auto r = rt_instance(s.r0, s.r1, s.r2, (u32)A.list.size(), 0xff, A.blas[s.mesh]); r.instanceShaderBindingTableRecordOffset = R.meshes[s.mesh].lods.empty() ? 0 : R.meshes[s.mesh].lods[0].first_sub & 0xffffff; A.list.push_back(r); }
    const u64 al = std::max<u64>(gpu.rt_scratch_align, 256); size = up(size, 256); A.scratch_new = up(A.scratch_new, al); A.scratch_fit = up(A.scratch_fit, al);
    if (size) {
        A.body_mem = buf_create(size * BODIES, Mem::Gpu, "ray tracing bodies"); A.scratch = buf_create(A.scratch_new * (NEW_BODIES + 1) + A.scratch_fit * BODIES + al, Mem::Gpu, "ray tracing scratch");
        for (u32 k = 0; k < BODIES; k++) A.body[k].h = blas_place(A.body_mem, size * k, size, A.body[k].addr);
    }
    A.ready = true; LOGI("ray tracing: %zu meshes, %.2f million triangles, %.0f MB, %u bodies at once (%.0f MB) in %.2f s", want.size(), (f64)A.pool.tris * 1e-6, (f64)(A.pool.bytes + A.still.mem.size + A.moving.mem.size) / 1048576., BODIES, (f64)(size * BODIES + A.scratch.size) / 1048576., (f64)A.pool.seconds);
}

// ---- one frame ----
static void gather(const FrameInput& in) {                  // everything that moves around the camera, near things first; also what is not in the picture
    A.near.clear();
    for (u32 i = 0; i < in.draws.size(); i++) {
        const DrawItem& d = in.draws[i]; if (!d.mesh || d.mesh >= R.meshes.size() || R.meshes[d.mesh].lods.empty() || d.flags & (DRAW_VIEWMODEL | DRAW_BLEND) || (d.flags & DRAW_NO_REFLECT && d.flags & DRAW_NO_SHADOW)) continue;
        const MeshRec& m = R.meshes[d.mesh]; const mat4& x = d.xform; const f32 sum = x.m[3][0] + x.m[3][1] + x.m[3][2] + x.m[0][0] + x.m[1][1] + x.m[2][2]; if (!std::isfinite(sum) || (m.info.skinned && (d.bones < 0 || (size_t)d.bones + m.bones > in.bones.size()))) continue;
        const vec3 c = mul_point(x, m.info.bounds.center()); const f32 away = dist(c, in.cam.pos), r = length(m.info.bounds.half()) * std::max({length(x.col3(0)), length(x.col3(1)), length(x.col3(2))}); if (away - r > REACH || (!m.info.skinned && r < away * .004f)) continue;      // too far, or too small to be noticed
        A.near.push_back({away, i, m.info.skinned, c, r});
    }
    std::sort(A.near.begin(), A.near.end(), [](const Near& a, const Near& b) { return a.d < b.d; });
}
static bool level_changed(const FrameInput& in) { static std::vector<u32> now; now.assign(in.hidden_instances.begin(), in.hidden_instances.end()); std::sort(now.begin(), now.end()); if (A.still_ok && now == A.hidden) return false; A.hidden = now; return true; }
static Body* body_for(const DrawItem& d, u32 frame) {      // the slot this body had in the last frame, or the one that has been idle the longest
    Body* best = nullptr; for (Body& b : A.body) { if (b.used == frame) continue; if (b.mesh == d.mesh && b.key == d.key) return &b; if (!best || b.used < best->used) best = &b; }
    if (best) { best->key = d.key; best->mesh = d.mesh; best->ready = false; } return best;
}
static bool moving_things(FrameCtx& f, RtWorld& w) {        // tables, skinning jobs and structures of what moves in this frame
    const FrameInput& in = *f.in; A.jobs.clear(); A.count = 0; const u32 now = R.frame + 1, room = std::min<u32>((u32)A.near.size(), THINGS); if (!room) return true;
    VkDeviceAddress table = 0; GpuInst* t = frame_alloc_t<GpuInst>(room, table); auto* ti = frame_alloc_t<VkAccelerationStructureInstanceKHR>(room, A.inst_moving); if (!t || !ti) return false;
    u32 skin_at = 0, bodies = 0, fresh = 0; for (const SkinJob& s : f.skins) skin_at = std::max(skin_at, s.dst + ((R.meshes[s.mesh].lods[s.lod].vertex_count + 3) & ~3u));
    const size_t drawn = f.skins.size();
    for (const Near& q : A.near) {
        if (A.count >= room) break;
        const DrawItem& d = in.draws[q.i]; const MeshRec& m = R.meshes[d.mesh]; const mat4& x = d.xform; VkDeviceAddress blas = A.blas[d.mesh]; if (q.bends ? m.lods.size() < 2 : !blas) continue;
        GpuInst o{}; o.r0 = row(x, 0); o.r1 = row(x, 1); o.r2 = row(x, 2); o.tint = d.tint; o.emissive = d.emissive; o.wet = d.wet; o.mesh = d.mesh; o.group = NONE; o.key = d.key; o.sub_mask_lo = (u32)d.submesh_mask; o.sub_mask_hi = (u32)(d.submesh_mask >> 32); o.flags = IF_DYNAMIC; o.prev = NONE; o.center = q.c; o.radius = q.r; o.lod = A.lod[d.mesh];
        if (q.bends) {
            if (bodies >= BODIES) continue;
            Body* b = body_for(d, now); if (!b) continue;
            const u32 lod = body_lod(m, q.d, b->ready ? b->lod : 0); const bool change = !b->ready || lod != b->lod || b->mask != d.submesh_mask; if (change && fresh < NEW_BODIES) { b->lod = lod; b->mask = d.submesh_mask; b->ready = true; b->built = 0; fresh++; }
            b->used = now; if (!b->ready) continue;         // its turn comes in the next frame
            const MeshLodRec& l = m.lods[b->lod]; u32 dst = NONE; for (size_t k = 0; k < drawn; k++) if (f.skins[k].mesh == d.mesh && f.skins[k].lod == b->lod && f.skins[k].bones == (u32)d.bones) dst = f.skins[k].dst;      // the picture needs the same vertices anyway
            if (dst == NONE) { if (skin_at + l.vertex_count > MAX_SKINNED_VERTS) continue; dst = skin_at; skin_at += (l.vertex_count + 3) & ~3u; f.skins.push_back({d.mesh, b->lod, dst, (u32)d.bones, NONE}); }
            o.skin_delta = (i32)(R.static_verts + dst) - (i32)l.first_vertex; o.lod = b->lod; blas = b->addr; bodies++; const u32 me = (u32)(b - A.body), turns = q.d > 20.f ? 3 : q.d > 10.f ? 2 : 1; if (!b->built || (now + me) % turns == 0) A.jobs.push_back({me, (u32)o.skin_delta, b->built == 0});      // who is farther away moves in the mirror only every second or third frame
        }
        const u64 all = m.info.submeshes.size() >= 64 ? ~0ull : (1ull << m.info.submeshes.size()) - 1; auto& r = ti[A.count]; r = rt_instance(o.r0, o.r1, o.r2, A.count, (d.flags & DRAW_NO_REFLECT ? 0u : RT_REFLECT) | (d.flags & DRAW_NO_SHADOW ? 0u : RT_SHADOW), blas); r.instanceShaderBindingTableRecordOffset = m.lods[o.lod].first_sub & 0xffffff;
        if (!q.bends && (d.submesh_mask & all) != all) r.flags = VK_GEOMETRY_INSTANCE_FORCE_NO_OPAQUE_BIT_KHR;      // then the shader looks which parts are there
        t[A.count++] = o;
    }
    Job* oldest = nullptr; for (Job& j : A.jobs) if (!j.fresh && (!oldest || A.body[j.body].built < A.body[oldest->body].built)) oldest = &j;
    if (oldest && now - A.body[oldest->body].built > 60) oldest->fresh = true;      // triangles that only follow the bones fit worse and worse: one body per frame gets new ones
    for (const Job& j : A.jobs) if (j.fresh) A.body[j.body].built = now;
    w.things = table; w.moving = A.count ? A.moving.addr : 0; return true;
}
static bool level(FrameCtx& f) {                            // the table of everything that stands still, when something in it has changed. It is kept ready in memory: what is hidden only gets the mask 0, which no ray sees
    if (!level_changed(*f.in)) return true;
    auto* t = frame_alloc_t<VkAccelerationStructureInstanceKHR>(A.list.size(), A.inst_still); if (!t) { A.still_ok = false; return false; }
    for (u32 i : A.off) A.list[i].mask = 0xff;
    A.off.clear(); for (u32 i : A.hidden) if (i < A.list.size()) { A.list[i].mask = 0; A.off.push_back(i); }
    std::memcpy(t, A.list.data(), A.list.size() * sizeof *t); A.still_count = (u32)A.list.size(); A.still_ok = false; return true;
}
static bool casters(const FrameInput& in, RtWorld& w) {     // who can throw a shadow on which square meter around the camera
    static std::vector<const Near*> who; who.clear(); for (const Near& q : A.near) if (!(in.draws[q.i].flags & DRAW_NO_SHADOW) && q.r > .1f && q.d - q.r < SHADOW_FAR && who.size() < CASTERS) who.push_back(&q);
    if (who.empty()) return false;
    u32* cells = frame_alloc_t<u32>(CELLS * CELLS, w.cells); GpuCaster* t = frame_alloc_t<GpuCaster>(who.size(), w.casters); if (!cells || !t) return false;
    static u32 cell[CELLS * CELLS]; std::memset(cell, 0xff, sizeof cell);      // the memory of the card is slow to read back, so the grid is put together here
    w.cell_lo = {std::floor(in.cam.pos.x) - CELLS / 2, std::floor(in.cam.pos.z) - CELLS / 2}; static std::vector<u8> used; used.assign(CELLS * CELLS, 0); static std::vector<GpuBall> balls; balls.clear();
    for (size_t k = 0; k < who.size(); k++) {               // near things come first, so in a crowd the far ones are the ones that find no room
        const Near& q = *who[k]; const DrawItem& d = in.draws[q.i]; const MeshRec& m = R.meshes[d.mesh]; GpuCaster o{}; o.center = q.c; o.radius = q.bends ? std::max(q.r, 1.1f) : q.r; o.first = (u32)balls.size(); o.solid = 1.f;
        if (!A.rays) {
            if (q.bends) { if (d.mesh < A.balls.size()) for (const auto& [bone, ball] : A.balls[d.mesh]) { const mat4 inv = inverse(d.xform * in.bones[(size_t)d.bones + bone] * ball); balls.push_back({row(inv, 0), row(inv, 1), row(inv, 2)}); } }
            else { const aabb& b = m.info.bounds; const vec3 h = vmax(b.half(), vec3{.01f, .01f, .01f}); const mat4 inv = inverse(d.xform * mat_trs(b.center(), {}, h)); balls.push_back({row(inv, 0), row(inv, 1), row(inv, 2)}); o.box = 1; o.solid = clampf(m.area / (8.f * (h.x * h.y + h.y * h.z + h.z * h.x)) * .8f, .3f, 1.f); }      // little surface for its size: a basket of wire
        }
        o.count = (u32)balls.size() - o.first; t[k] = o; const f32 reach = std::min(o.radius, 3.f) + SHADOW_REACH * .85f; const int x0 = std::max(0, (int)std::floor(q.c.x - reach - w.cell_lo.x)), x1 = std::min((int)CELLS - 1, (int)std::floor(q.c.x + reach - w.cell_lo.x)), z0 = std::max(0, (int)std::floor(q.c.z - reach - w.cell_lo.y)), z1 = std::min((int)CELLS - 1, (int)std::floor(q.c.z + reach - w.cell_lo.y));
        for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) { const f32 ex = w.cell_lo.x + (f32)x + .5f - q.c.x, ez = w.cell_lo.y + (f32)z + .5f - q.c.z; const size_t n = (size_t)z * CELLS + (size_t)x; if (ex * ex + ez * ez > (reach + .71f) * (reach + .71f) || used[n] >= 4) continue; cell[n] = (cell[n] & ~(255u << (used[n] * 8))) | (u32)k << (used[n] * 8); used[n]++; }
    }
    std::memcpy(cells, cell, sizeof cell); if (!balls.empty()) { GpuBall* b = frame_alloc_t<GpuBall>(balls.size(), w.balls); if (!b) return false; std::memcpy(b, balls.data(), balls.size() * sizeof(GpuBall)); }
    return true;
}
static void size_big(bool create) {
    for (Image* i : {&A.big[0], &A.big[1], &A.big[2], &A.big_info[0], &A.big_info[1], &A.big_info[2]}) if (*i) img_destroy(*i);
    A.big_ok = false; if (!create) return;
    for (int k = 0; k < 3; k++) for (Image* i : {&A.big[k], &A.big_info[k]}) { ImageDesc d{i == &A.big[k] ? FMT_HDR : k ? VK_FORMAT_R8G8B8A8_UNORM : VK_FORMAT_R8G8_UNORM, (u32)R.w, (u32)R.h}; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "large reflections"; *i = img_create(d); }
}
static void frame(FrameCtx& f) {
    A.world = 0; const bool large = R.set.rt == RtMode::High && gpu.rt && A.reflect.h; if (large != (bool)A.big[0] && R.w) { if (A.big[0]) gpu_wait_idle(); size_big(large); } A.rays = A.shadows = false; const bool want = gpu.rt && A.reflect.h && R.set.rt != RtMode::Off && R.map.loaded; if (want && !A.ready) build();      // switched on while playing: one short stop
    if (!R.map.loaded || !A.smooth.h || !A.occ) return;
    RtWorld* p = frame_alloc_t<RtWorld>(1, A.world); if (!p) { A.world = 0; return; }
    RtWorld w{}; gather(*f.in);
    if (want && A.ready && level(f) && moving_things(f, w)) { A.rays = true; w.still = A.still.addr; w.index = R.index.addr; f.own_reflections = true; f.g->flags |= FF_REFLECTIONS; if (A.big[0]) { f.g->tex_refl = A.big[1 + A.big_cur].tex; f.g->tex_refl_info = A.big_info[1 + A.big_cur].tex; } }
    A.shadows = casters(*f.in, w); *p = w; if (A.shadows) { f.own_occlusion = true; f.g->tex_ao = A.occ.tex; }
}
static void bodies_build(VkCommandBuffer c) {
    if (A.jobs.empty()) return;
    static std::vector<BodyShape> shape; if (shape.size() < A.jobs.size()) shape.resize(A.jobs.size());
    static std::vector<VkAccelerationStructureBuildGeometryInfoKHR> info; static std::vector<const VkAccelerationStructureBuildRangeInfoKHR*> range; info.clear(); range.clear(); u64 at = up(A.scratch.addr, std::max<u64>(gpu.rt_scratch_align, 256));
    for (size_t k = 0; k < A.jobs.size(); k++) {
        const Job& j = A.jobs[k]; const Body& b = A.body[j.body]; BodyShape& s = shape[k]; shape_of(b.mesh, b.lod, b.mask, j.first, s); s.info.dstAccelerationStructure = b.h; if (!j.fresh) { s.info.mode = VK_BUILD_ACCELERATION_STRUCTURE_MODE_UPDATE_KHR; s.info.srcAccelerationStructure = b.h; }
        s.info.scratchData.deviceAddress = at; at += j.fresh ? A.scratch_new : A.scratch_fit; info.push_back(s.info); range.push_back(s.range.data());
    }
    constexpr VkPipelineStageFlags2 S_AS = VK_PIPELINE_STAGE_2_ACCELERATION_STRUCTURE_BUILD_BIT_KHR; constexpr VkAccessFlags2 A_R = VK_ACCESS_2_ACCELERATION_STRUCTURE_READ_BIT_KHR, A_W = VK_ACCESS_2_ACCELERATION_STRUCTURE_WRITE_BIT_KHR;
    Barriers(c).buffers(S_AS | VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, A_W | VK_ACCESS_2_SHADER_WRITE_BIT, S_AS, A_R | A_W | VK_ACCESS_2_SHADER_READ_BIT); vk.CmdBuildAccelerationStructuresKHR(c, (u32)info.size(), info.data(), range.data()); Barriers(c).buffers(S_AS, A_W, S_AS, A_R);
}
static PushRt push_of(const Image& dst) { PushRt p{}; p.world = A.world; p.dst = dst.img; p.size = {(f32)dst.w, (f32)dst.h_}; p.inv_size = {1.f / (f32)dst.w, 1.f / (f32)dst.h_}; return p; }
static PushImage image_of(const Image& dst) { PushImage p{}; p.dst = dst.img; p.size = {(f32)dst.w, (f32)dst.h_}; p.inv_size = {1.f / (f32)dst.w, 1.f / (f32)dst.h_}; return p; }
static void shadows(FrameCtx& f) {                          // the same steps as pass_screen_light() for ambient occlusion, with the shadows of moving things between them
    VkCommandBuffer c = f.cmd;
    {   PassScope ps(c, "ambient occlusion"); Barriers(c).add(R.ao[0], use::storage, true).add(R.half_z, use::storage, true); PushImage p = image_of(R.ao[0]); p.dst2 = R.half_z.img; p.u0 = R.set.effects >= 3 ? 2 : 1; bind(c, R.pipe.ao); push(c, p); dispatch_px(c, R.ao[0].w, R.ao[0].h_); }
    Image &now = A.lost[A.cur], &old = A.lost[A.cur ^ 1]; const bool history = A.lost_ok && f.history;
    {   PassScope ps(c, "contact shadows"); Barriers(c).add(A.raw, use::storage, true).add(R.half_z, use::sample); PushRt p = push_of(A.raw); bind(c, A.rays ? A.ray_shadow : A.ball_shadow); push(c, p); dispatch_px(c, A.raw.w, A.raw.h_);
        Barriers b(c); b.add(A.raw, use::comp).add(now, use::storage, true); if (history) b.add(old, use::comp); b.flush(); PushImage q = image_of(now); q.src = A.raw.tex; q.src2 = history ? old.tex : 0; bind(c, A.smooth); push(c, q); dispatch_px(c, now.w, now.h_); }
    {   PassScope ps(c, "ambient occlusion"); Barriers(c).add(R.ao[0], use::comp).add(now, use::comp).add(A.occ, use::storage, true); PushImage p = image_of(A.occ); p.src = R.ao[0].tex; p.src2 = now.tex; p.p0 = R.map.baked ? AO_POWER_BAKED : AO_POWER; bind(c, R.pipe.ao_filter); push(c, p); dispatch_px(c, A.occ.w, A.occ.h_); }
    Barriers(c).add(A.occ, use::sample); A.cur ^= 1; A.lost_ok = true;
}
static void reflections(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; const bool large = (bool)A.big[0], ok = f.history && (large ? A.big_ok : R.refl_ok); Image &raw = large ? A.big[0] : R.refl[0], &raw_info = large ? A.big_info[0] : R.refl_info[0], &now = large ? A.big[1 + A.big_cur] : R.refl[1], &now_info = large ? A.big_info[1 + A.big_cur] : R.refl_info[1], &old = large ? A.big[2 - A.big_cur] : R.refl[2], &old_info = large ? A.big_info[2 - A.big_cur] : R.refl_info[2];
    {   PassScope ps(c, "reflections"); Barriers(c).add(raw, use::storage, true).add(raw_info, use::storage, true); PushRt p = push_of(raw); p.dst2 = raw_info.img; p.src = f.history ? R.bloom.tex : 0; p.p0 = (f32)R.bloom.mips; bind(c, A.reflect); push(c, p); vk.CmdDispatch(c, (raw.w + 7) / 8, (raw.h_ + 3) / 4, 1); }
    PassScope ps(c, "smooth reflections"); Barriers(c).add(raw, use::comp).add(raw_info, use::comp).add(now, use::storage, true).add(now_info, use::storage, true); PushImage p = image_of(now); p.dst2 = now_info.img; p.src = raw.tex; p.src2 = raw_info.tex;
    if (ok) { Barriers(c).add(old, use::comp).add(old_info, use::comp); p.u0 = old.tex; p.u1 = old_info.tex; } bind(c, R.pipe.ssr_filter); push(c, p); dispatch_px(c, now.w, now.h_);
    if (large) { Barriers(c).add(now, use::sample).add(now_info, use::sample); A.big_cur ^= 1; A.big_ok = true; }
}
static void pass(FrameCtx& f, Stage s) {
    if (s == Stage::Geometry && A.rays) {
        PassScope ps(f.cmd, "ray tracing structures"); if (!A.still_ok) { tlas_build(f.cmd, A.still, A.inst_still, A.still_count); A.still_ok = true; }
        bodies_build(f.cmd); if (A.count) tlas_build(f.cmd, A.moving, A.inst_moving, A.count);
    }
    if (s == Stage::ScreenLight) { if (A.shadows) shadows(f); else A.lost_ok = false; if (A.rays) reflections(f); else A.big_ok = false; }
}

// ---- start, sizes, loading ----
static bool start() {
    A.ball_shadow = pipe_compute("contact.comp"); A.smooth = pipe_compute("contact_filter.comp"); if (gpu.rt) { A.reflect = pipe_compute("rt_reflect.comp"); A.ray_shadow = pipe_compute("rt_contact.comp"); }
    return A.ball_shadow.h && A.smooth.h && (!gpu.rt || (A.reflect.h && A.ray_shadow.h));
}
static void stop() { drop(); A = {}; }
static void size(bool create) {
    for (Image* i : {&A.raw, &A.lost[0], &A.lost[1], &A.occ}) if (*i) img_destroy(*i);
    size_big(false); A.lost_ok = false; if (!create) return;
    auto half = [](VkFormat f, const char* name) { ImageDesc d{f, (u32)(R.w + 1) / 2, (u32)(R.h + 1) / 2}; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = name; return img_create(d); };
    A.raw = half(VK_FORMAT_R8_UNORM, "contact shadows"); for (Image& i : A.lost) i = half(VK_FORMAT_R16_SFLOAT, "smooth contact shadows"); A.occ = half(VK_FORMAT_R8G8_UNORM, "occlusion and contact shadows");
}
static void assets() {                                      // the balls that stand for a body when there are no rays: one for each of its largest bones
    A.balls.assign(R.meshes.size(), {});
    for (u32 i = 1; i < R.meshes.size(); i++) {
        const MeshRec& m = R.meshes[i]; if (!m.info.skinned || m.lods.size() < 2) continue;
        std::vector<std::pair<f32, u32>> best; for (u32 b = 0; b < m.bone_box.size(); b++) if (m.bone_box[b].valid()) { const vec3 h = m.bone_box[b].half(); best.push_back({-h.x * h.y * h.z, b}); }
        std::sort(best.begin(), best.end()); if (best.size() > BALLS) best.resize(BALLS);
        for (auto& [v, b] : best) A.balls[i].push_back({b, mat_trs(m.bone_box[b].center(), {}, vmax(m.bone_box[b].half() * .95f, vec3{.02f, .02f, .02f}))});
    }
    if (A.ready) build();
}
static void map(bool loaded) { if (loaded) build(); else drop(); }
} // namespace
const Part part_rt{"ray tracing", start, stop, size, assets, map, frame, pass};
} // namespace bf
