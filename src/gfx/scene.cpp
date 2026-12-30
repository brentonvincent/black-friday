// Turns one FrameInput into the tables the GPU works with: camera, moving instances, skinning jobs, lamps, flashlight shadow views, sorted see-through draws.
#include "gfx/internal.h"
namespace bf {
constexpr f32 SEA_LEVEL = -600.f;                           // of an open sky
constexpr f32 VM_NEAR = .01f;                               // near plane of the first-person gun; must match VM_ZNEAR in shaders/common.glsl
static f32 halton(u32 i, u32 b) { f32 f = 1, r = 0; while (i) { f /= (f32)b; r += f * (f32)(i % b); i /= b; } return r; }
static f32 lum(vec3 c) { return c.x * .2126f + c.y * .7152f + c.z * .0722f; }
static vec4 row(const mat4& m, int r) { return {m.m[0][r], m.m[1][r], m.m[2][r], m.m[3][r]}; }

static void camera_setup(FrameCtx& f) {
    const FrameInput& in = *f.in; Globals& g = *f.g; const Camera& c = in.cam; f32 aspect = (f32)R.w / (f32)R.h, zn = clampf(c.znear, .01f, .2f), fov = clampf(c.fov_y, .05f, 2.6f), vfov = clampf(c.viewmodel_fov_y, .05f, 2.6f);
    bool cut = in.camera_cut || !R.have_prev || dist(c.pos, R.prev_cam) > 4.f; mat4 view = view_from(c.pos, normalize(c.rot)), proj = perspective_vk(fov, aspect, zn), vmp = perspective_vk(vfov, aspect, VM_NEAR);
    const f32 up = (f32)R.out_h / (f32)std::max(R.h, 1); u32 s = R.frame % (u32)clampf(std::ceil(8.f * up * up - .01f), 8.f, 32.f) + 1; vec2 j = R.freeze_jitter ? vec2{0, 0} : vec2{halton(s, 2) - .5f, halton(s, 3) - .5f}; auto jit = [&](mat4 p) { p.m[2][0] -= 2.f * j.x / (f32)R.w; p.m[2][1] -= 2.f * j.y / (f32)R.h; return p; };      // moves the picture by j pixels
    g.view = view; g.proj = jit(proj); g.vp = g.proj * view; g.inv_vp = inverse(g.vp); g.vp_nj = proj * view; g.vm_vp = jit(vmp) * view; g.vm_inv_vp = inverse(g.vm_vp); g.vm_vp_nj = vmp * view;
    if (cut) { R.prev_view = view; R.prev_proj = proj; R.prev_vm_proj = vmp; R.prev_cam = c.pos; R.prev_jitter = j; }
    g.prev_vp_nj = R.prev_proj * R.prev_view; g.vm_prev_vp_nj = R.prev_vm_proj * R.prev_view; g.prev_cam = R.prev_cam; g.prev_jitter = R.prev_jitter; g.jitter = j; f.history = R.history_ok && !cut;
    g.cam = c.pos; g.cam_fwd = rotate(normalize(c.rot), {0, 0, -1}); g.znear = zn; g.proj_x = proj.m[0][0]; g.proj_y = -proj.m[1][1]; g.res = {(f32)R.w, (f32)R.h}; g.inv_res = {1.f / (f32)R.w, 1.f / (f32)R.h}; g.out_res = {(f32)R.out_w, (f32)R.out_h};
    R.prev_view = view; R.prev_proj = proj; R.prev_vm_proj = vmp; R.prev_cam = c.pos; R.prev_jitter = j; R.have_prev = true; frustum_planes(g.vp_nj, f.planes, false);
}

// The most important shadow-casting spot lights get a shadow map: bright, near and in view first.
// A map lamp inside a black spot is out: no highlight on the floor either. Emergency lamps, exit signs, fridges and screens (12 to 14) and the parking lot (15) are none of its business.
static f32 black_keep(const FrameInput& in, const GpuLight& l) { f32 k = 1; if (l.group >= 12) return k; for (size_t i = 0; i < in.black_spots.size(); i++) if (const vec4& b = in.black_spots[i]; b.w > 0 && b.z > 0) { const vec2 tall = in.black_tall[i]; if (tall.y > tall.x && (l.pos.y < tall.x || l.pos.y > tall.y)) continue; const f32 d = std::hypot(l.pos.x - b.x, l.pos.z - b.y) / b.z; k *= 1.f - b.w * (1.f - smooth01((d * d - .25f) / .75f)); } return k; }
static u32 shadow_skip[MAX_SHADOWS];                       // whose body and gun a lamp leaves out of its shadow (LIGHT_HELD_BY): bits 12 to 15 of the instance flags, one per player
static void lights_setup(FrameCtx& f) {
    const FrameInput& in = *f.in; Globals& g = *f.g; struct Cand { f32 score; u32 i; }; static std::vector<Cand> cand; cand.clear(); f.lights.clear(); f.shadow_count = 0;
    for (u32 i = 0; i < in.lights.size(); i++) {
        const Light& l = in.lights[i]; if (l.intensity <= 0 || l.radius <= 0 || !sphere_in(f.planes, 5, l.pos, l.radius)) continue;
        GpuLight o{}; o.pos = l.pos; o.radius = l.radius; o.color = l.color * l.intensity; o.source_radius = l.source_radius; o.dir = normalize(l.dir); o.shadow = -1; o.group = NONE; o.cos_outer = -1; o.right = {1, 0, 0}; if (l.flags & LIGHT_VOLUMETRIC) o.flags |= LF_VOLUMETRIC;
        if (l.flags & LIGHT_SOFT_NEAR) o.flags |= LF_SOFT_NEAR;
        o.flags |= (u32)(l.flags / LIGHT_HELD_BY) << 24;     // bits 24 to 27: the player who wears it
        if (l.flags & LIGHT_WALL) { o.flags |= LF_WALL; o.right = l.wall; }
        if (l.type == LightType::Spot) { o.flags |= LF_SPOT; o.cos_outer = l.cos_outer; o.cos_scale = 1.f / std::max(l.cos_inner - l.cos_outer, .01f); if (l.flags & LIGHT_SHADOW) { if (l.cos_outer > .7f) o.flags |= LF_COOKIE;      // torches and searchlights have a visible beam pattern, wide lamps do not
            cand.push_back({l.intensity * l.radius / (1.f + dist(l.pos, g.cam)), (u32)f.lights.size()}); } }
        f.lights.push_back(o);
    }
    std::sort(cand.begin(), cand.end(), [](const Cand& a, const Cand& b) { return a.score > b.score; }); int max_shadows = R.set.shadows == 0 ? 2 : MAX_SHADOWS; f32 texel = 0;
    for (const Cand& c : cand) {
        if (f.shadow_count >= max_shadows) break;
        GpuLight& l = f.lights[c.i]; ShadowSlot& s = f.shadow[f.shadow_count]; f32 half = std::acos(clampf(l.cos_outer, .05f, .9999f)) + .02f; vec3 up = std::fabs(l.dir.y) > .95f ? vec3{0, 0, 1} : vec3{0, 1, 0}; mat4 v = look_at(l.pos, l.pos + l.dir, up);
        s.vp = perspective_vk(half * 2.f, 1.f, .06f) * v; s.pos = l.pos; s.radius = l.radius; shadow_skip[f.shadow_count] = (l.flags >> 24 & 15u) << 12; frustum_planes(s.vp, s.planes, false); s.planes[4] = vec4{-l.dir, dot(l.dir, l.pos) + l.radius}; g.shadow_vp[f.shadow_count] = s.vp; l.shadow = f.shadow_count++; texel = std::max(texel, 2.f * std::tan(half) / (f32)R.shadow_size);
    }
    g.shadow_texel = texel; g.shadow_soft = R.set.shadows == 0 ? 0.f : R.set.shadows == 1 ? 3.f : R.set.shadows == 2 ? 7.f : 11.f;
    g.moving_lights = (u32)std::min<size_t>(f.lights.size(), MAX_LIGHTS);
    // Lamps of the map: their diffuse light is in the lightmap or the probes, here they only add highlights.
    static std::vector<std::pair<f32, u32>> near; near.clear();
    // Heights are measured from the floor below the camera. When that changes (a ladder, stairs, a fall), the lamps that show in the floor fade out and come back in the other one, and the haze glides along.
    static f32 floor = 0, haze = 0, shown = 1; const f32 below = R.map.look.floor_at(g.cam.y), dt = clampf(in.dt, 0.f, .1f); if (in.camera_cut || !f.history) { floor = haze = below; shown = 1; } else if (below != floor) { shown -= dt * 6.f; if (shown <= 0) { floor = below; shown = 0; } } else shown = std::min(1.f, shown + dt * 6.f);
    haze += (below - haze) * (1.f - std::exp(-dt * 2.5f)); g.floor_y = floor; g.haze_y = haze; g.ground_y = R.map.look.floors.front();
    for (u32 i = 0; i < R.map.lights.size(); i++) { const GpuLight& l = R.map.lights[i]; if (lum(in.group_light[l.group]) * l.color.x <= 0) continue; f32 away = dist(l.pos, g.cam); bool mirrored = away < MIRROR_RANGE && sphere_in(f.planes, 5, {l.pos.x, 2.f * floor - l.pos.y, l.pos.z}, 2.f + away * .5f); if (!mirrored && !sphere_in(f.planes, 5, l.pos, l.radius)) continue; near.push_back({away - l.radius, i}); }
    if (near.size() + f.lights.size() > MAX_LIGHTS) std::sort(near.begin(), near.end());
    for (auto& [d, i] : near) { if (f.lights.size() >= MAX_LIGHTS) break; GpuLight l = R.map.lights[i]; l.color = in.group_light[l.group] * (l.color.x * black_keep(in, l)); l.shadow = -1; l.mirror = lamp_mirror_visible(i, g.cam, floor, in.camera_cut ? 1e3f : in.dt) * shown; f.lights.push_back(l); }
    if (f.lights.size() > MAX_LIGHTS) { complain_once("more than 256 lamps in view, the last ones are left out"); f.lights.resize(MAX_LIGHTS); }
}

static u32 pick_lod(const MeshRec& m, f32 d) { if (R.force_lod >= 0) return std::min((u32)R.force_lod, (u32)m.lods.size() - 1); u32 k = 0; while (k + 1 < m.lods.size() && d >= m.lods[k].max_dist) k++; return k; }
static void queue_direct(FrameCtx& f, std::vector<CpuDraw>& out, u32 inst, const MeshRec& m, u32 lod, u64 mask, f32 d, bool only_see_through, bool vm) {
    const MeshLodRec& l = m.lods[lod]; for (u32 k = 0; k < l.sub_count; k++) { const GpuSub& s = R.subs[l.first_sub + k]; if (!(mask >> s.mask_bit & 1)) continue; u32 mf = R.mats[s.material].gpu.flags; bool st = mf & MF_SEE_THROUGH; if (only_see_through && !st) continue; if (vm && st) { f.blend.push_back({d, inst, l.first_sub + k, 0, true}); continue; } out.push_back({d, inst, l.first_sub + k, (u8)(((mf & MF_MASK) ? 2 : 0) + ((mf & MF_TWO_SIDED) ? 1 : 0)), vm}); }
}
struct Bent { u32 dyn, draw, lod; f32 far, dist; bool vm; };        // a body of this frame: its place in f.dyn, its DrawItem, its level of detail
// More bodies in view than the pool has room for (a crowd up close, or a scope that brings the fine levels nearer): all of them stay, but they get simpler, the farthest first, one level at a time.
static void bodies_setup(FrameCtx& f, std::vector<Bent>& all) {
    const FrameInput& in = *f.in; auto lods = [&](const Bent& b) -> const std::vector<MeshLodRec>& { return R.meshes[in.draws[b.draw].mesh].lods; }; auto size = [&](const Bent& b) { return (lods(b)[b.lod].vertex_count + 3) & ~3u; };
    u32 sum = 0, at = 0; for (const Bent& b : all) sum += size(b); R.bodies = R.bodies_simpler = 0;
    if (sum > BODY_VERTS) {
        std::vector<u32> far((size_t)all.size()); for (u32 i = 0; i < far.size(); i++) far[i] = i; std::sort(far.begin(), far.end(), [&](u32 a, u32 b) { return all[a].far > all[b].far; });
        for (int round = 0; round < 8 && sum > BODY_VERTS; round++) for (u32 i : far) { Bent& b = all[i]; if (b.vm || b.lod + 1 >= lods(b).size()) continue; sum -= size(b); b.lod++; sum += size(b); R.bodies_simpler++; if (sum <= BODY_VERTS) break; }
    }
    for (const Bent& b : all) {
        const DrawItem& d = in.draws[b.draw]; const MeshRec& m = R.meshes[d.mesh]; const MeshLodRec& l = m.lods[b.lod]; GpuInst& o = f.dyn[b.dyn]; const u32 id = R.map_count + b.dyn;
        if (at + l.vertex_count > MAX_SKINNED_VERTS) { complain_once("too many animated vertices in view, some bodies are left out"); o.sub_mask_lo = o.sub_mask_hi = 0; o.lod = b.lod; continue; } R.bodies++;
        const bool hist = d.prev_bones >= 0 && (size_t)d.prev_bones + m.bones <= in.prev_bones.size(); f.skins.push_back({d.mesh, b.lod, at, (u32)d.bones, hist ? (u32)d.prev_bones : NONE}); o.lod = b.lod; o.skin_delta = (i32)(R.static_verts + at) - (i32)l.first_vertex; at += (l.vertex_count + 3) & ~3u;
        if (b.vm) queue_direct(f, f.vm, id, m, 0, d.submesh_mask, 0, false, true);
        else if (d.flags & DRAW_BLEND) queue_direct(f, f.blend, id, m, b.lod, d.submesh_mask, b.dist, false, false);
        else if (m.see_through && !(d.flags & DRAW_ONLY_REFLECT_SHADOW)) queue_direct(f, f.blend, id, m, b.lod, d.submesh_mask, b.dist, true, false);
    }
}
#ifdef BF_RELEASE
constexpr u32 LOUD = 0;
#else
constexpr u32 LOUD = 1;                                     // "*error", the magenta box
#endif
static void instances_setup(FrameCtx& f, f32 lod_scale) {
    const FrameInput& in = *f.in; Globals& g = *f.g; f.dyn.clear(); f.prev.clear(); f.skins.clear(); f.vm.clear(); f.blend.clear(); f.outlines = false; static std::vector<Bent> bent; bent.clear();
    for (const DrawItem& d : in.draws) {
        u32 shape = d.mesh; if (shape < R.meshes.size() && R.meshes[shape].absent) { complain_once("mesh " + R.meshes[shape].info.name + " is not in the list of this map, see data/shared.txt"); shape = LOUD; }      // a magenta box while we build, nothing in the finished game
        if (!shape || shape >= R.meshes.size() || R.meshes[shape].lods.empty()) continue;
        if (f.dyn.size() >= MAX_DYNAMIC) { complain_once("more than 4096 moving things, the last ones are left out"); break; }
        const MeshRec& m = R.meshes[shape]; const mat4& x = d.xform; GpuInst o{}; o.r0 = row(x, 0); o.r1 = row(x, 1); o.r2 = row(x, 2); o.tint = d.tint; o.emissive = d.emissive; o.wet = d.wet; o.mesh = shape; o.group = NONE; o.key = d.key; o.sub_mask_lo = (u32)d.submesh_mask; o.sub_mask_hi = (u32)(d.submesh_mask >> 32); o.lod = R.force_lod < 0 ? NONE : std::min((u32)R.force_lod, (u32)m.lods.size() - 1); o.flags = IF_DYNAMIC;
        if (!std::isfinite(x.m[3][0] + x.m[3][1] + x.m[3][2] + x.m[0][0] + x.m[1][1] + x.m[2][2])) { complain_once("an object with a broken position (not a number) was skipped: " + m.info.name); continue; }
        if (d.flags & DRAW_VIEWMODEL) o.flags |= IF_VIEWMODEL;
        if (d.flags & DRAW_HANDS) o.flags |= IF_HANDS;
        if (d.flags & DRAW_NO_SHADOW) o.flags |= IF_NO_SHADOW;
        if (d.flags & DRAW_NO_REFLECT) o.flags |= IF_NO_REFLECT;
        if (d.flags & DRAW_BLEND) o.flags |= IF_BLEND;
        if (d.flags & DRAW_ONLY_REFLECT_SHADOW) o.flags |= IF_ONLY_REFLECT_SHADOW;
        o.flags |= (d.flags / DRAW_HELD_BY & 15u) << 12;
        if (d.flags & DRAW_OUTLINE) { o.flags |= IF_OUTLINE; o.lm = vec4{d.outline, d.flags & DRAW_OUTLINE_SEEN ? -d.outline_strength : d.outline_strength}; f.outlines = true; }      // moving things have no lightmap, so the slot carries the outline color and how strong it is (below 0: only where the thing is in view)
        o.flags |= (u32)d.heat << IF_HEAT_SHIFT;
        vec3 c0 = x.col3(0), c1 = x.col3(1), c2 = x.col3(2); o.scale = std::max({length(c0), length(c1), length(c2)}); if (dot(cross(c0, c1), c2) < 0) o.flags |= IF_MIRRORED;
        aabb box = m.info.bounds; bool skinned = m.info.skinned && d.bones >= 0 && (size_t)d.bones + m.bones <= in.bones.size();
        if (skinned) { box = {}; for (size_t b = 0; b < m.bone_box.size(); b++) if (m.bone_box[b].valid()) box.add(transform(in.bones[(size_t)d.bones + b], m.bone_box[b])); if (!box.valid() || !std::isfinite(box.lo.x + box.hi.x + box.lo.y + box.hi.y + box.lo.z + box.hi.z)) { complain_once("a body with a broken pose (not a number) was skipped: " + m.info.name); continue; } }
        o.center = mul_point(x, box.center()); o.radius = length(box.half()) * o.scale; bool vm = d.flags & DRAW_VIEWMODEL, seen = vm || sphere_in(f.planes, 5, o.center, o.radius); if (!seen) for (int s = 0; s < f.shadow_count && !seen; s++) seen = sphere_in(f.shadow[s].planes, 5, o.center, o.radius);
        if (!seen && !(o.flags & (IF_NO_SHADOW | IF_BLEND)) && sun_reaches_view(f, o.center, o.radius)) seen = true;
        if (!seen) continue;
        f32 dd = std::max(0.f, dist(o.center, g.cam) - o.radius) * lod_scale; u32 id = R.map_count + (u32)f.dyn.size(); o.prev = (u32)f.prev.size(); f.prev.push_back({row(d.prev_xform, 0), row(d.prev_xform, 1), row(d.prev_xform, 2)});
        f.dyn.push_back(o); if (skinned) { bent.push_back({(u32)f.dyn.size() - 1, (u32)(&d - in.draws.data()), vm ? 0u : pick_lod(m, dd), dd, dist(o.center, g.cam), vm}); continue; }
        if (vm) queue_direct(f, f.vm, id, m, 0, d.submesh_mask, 0, false, true);
        else if (d.flags & DRAW_BLEND) queue_direct(f, f.blend, id, m, pick_lod(m, dd), d.submesh_mask, dist(o.center, g.cam), false, false);
        else if (m.see_through && !(d.flags & DRAW_ONLY_REFLECT_SHADOW)) queue_direct(f, f.blend, id, m, pick_lod(m, dd), d.submesh_mask, dist(o.center, g.cam), true, false);
    }
    bodies_setup(f, bent);
    u32 words = (R.map_count + 31) / 32; u32* bits = frame_alloc_t<u32>(words, g.hidden); if (bits) { std::memset(bits, 0, words * 4ull); for (u32 i : in.hidden_instances) if (i < R.map_count) bits[i >> 5] |= 1u << (i & 31); }
    for (u32 i : R.map.see_through) {
        const GpuInst& s = R.map.inst[i]; if ((bits && (bits[i >> 5] >> (i & 31) & 1)) || !sphere_in(f.planes, 5, s.center, s.radius)) continue;
        const MeshRec& m = R.meshes[s.mesh]; f32 d = dist(s.center, g.cam); queue_direct(f, f.blend, i, m, pick_lod(m, std::max(0.f, d - s.radius) * lod_scale), ~0ull, d, true, false);
    }
    std::sort(f.blend.begin(), f.blend.end(), [](const CpuDraw& a, const CpuDraw& b) { return a.viewmodel != b.viewmodel ? b.viewmodel : a.dist > b.dist; });      // far to near, the gun last
}

static void sky_setup(FrameCtx& f) {
    const Sky& s = f.in->sky; const MapLook& l = R.map.look; if (!s.kind || !l.open_sky) return;
    auto to = [](f32 side, f32 high) { side *= PI / 180.f; high *= PI / 180.f; return vec3{-std::sin(side) * std::cos(high), std::sin(high), -std::cos(side) * std::cos(high)}; }; GpuSky& o = f.g->sky; const bool pictures = l.tex_clouds && l.tex_sea;
    o.kind = s.kind; o.sun_at = to(s.sun_side, s.sun_high); o.sun_to = R.map.has_sun ? R.map.sun_dir * -1.f : to(10.4f, 6.f); o.sea_y = SEA_LEVEL; o.zenith = s.zenith; o.horizon = s.horizon; o.sun = s.sun; o.haze = sat(s.haze); o.clouds = pictures ? sat(s.clouds) : 0.f; o.stars = sat(s.stars); o.tex_clouds = l.tex_clouds; o.tex_sea = l.tex_sea;
}
bool scene_build(FrameCtx& f) {
    const FrameInput& in = *f.in; Globals& g = *f.g; g = {}; camera_setup(f); sky_setup(f);
    g.pos = R.pos.addr; g.nt = R.nt.addr; g.attr = R.attr.addr; g.prev_pos = R.prev_pos.addr; g.meshes = R.meshes_buf.addr; g.lods = R.lods_buf.addr; g.subs = R.subs_buf.addr; g.mats = R.mats_buf.addr; g.inst = R.inst.addr; g.draws = R.draws.addr; g.clusters = R.clusters.addr; g.exposure = R.exposure.addr;
    f32 lod_scale = std::tan(clampf(in.cam.fov_y, .05f, 2.6f) * .5f) / std::tan(.48f) * (R.set.effects == 0 ? 1.35f : 1.f);      // zooming in brings detail closer; the lowest preset switches earlier
    lights_setup(f); instances_setup(f, lod_scale);
    if (!f.dyn.empty()) { f.dyn_mem = frame_alloc(f.dyn.size() * sizeof(GpuInst)); if (!f.dyn_mem.p) return false; std::memcpy(f.dyn_mem.p, f.dyn.data(), f.dyn.size() * sizeof(GpuInst)); }      // no room: better no picture than one made from garbage
    if (!f.prev.empty()) { GpuXf* p = frame_alloc_t<GpuXf>(f.prev.size(), g.prev_xf); if (!p) return false; std::memcpy(p, f.prev.data(), f.prev.size() * sizeof(GpuXf)); } else g.prev_xf = R.inst.addr;
    GpuLight* l = frame_alloc_t<GpuLight>(f.lights.size(), g.lights); if (!l) return false;
    std::memcpy(l, f.lights.data(), f.lights.size() * sizeof(GpuLight)); u32 lamps = (u32)f.lights.size() - g.moving_lights; GpuLamp* packed = frame_alloc_t<GpuLamp>(lamps, g.lamps); if (!packed) return false;
    for (u32 i = 0; i < lamps; i++) {
        const GpuLight& k = f.lights[g.moving_lights + i]; bool rect = k.flags & LF_RECT, spot = k.flags & LF_SPOT; GpuLamp o{}; o.pos = k.pos; o.color = pack_color(k.color); o.dir = pack_oct(k.dir); o.right = rect ? pack_oct(k.right) : spot ? half_of(k.cos_outer) | (u32)half_of(k.cos_scale) << 16 : 0u;
        o.size = rect ? half_of(k.half_w) | (u32)half_of(k.half_h) << 16 : (u32)half_of(k.source_radius); o.misc = half_of(k.radius) | (u32)std::lround(sat(k.mirror) * 255.f) << 16 | (k.flags & 255u) << 24; packed[i] = o;
    }
    g.tiles = R.tiles.addr; g.tiles_x = (u32)(R.w + TILE - 1) / TILE;
    g.light_count = (u32)f.lights.size();
    GpuView* v = f.views = frame_alloc_t<GpuView>(VIEW_COUNT, g.views); if (!v) return false;
    for (u32 k = 0; k < VIEW_COUNT; k++) {
        GpuView& o = v[k]; o = {}; bool sh = k >= VIEW_SHADOW; int si = (int)k - VIEW_SHADOW; if (sh && si >= f.shadow_count) continue;
        o.vp = sh ? f.shadow[si].vp : g.vp; for (int p = 0; p < 6; p++) o.planes[p] = sh ? f.shadow[si].planes[p] : f.planes[p];
        o.origin = g.cam; o.lod_scale = lod_scale; o.force_lod = R.force_lod >= 0 ? (u32)R.force_lod : NONE; o.skip_flags = sh && dist(f.shadow[si].pos, g.cam) < 1.2f ? IF_ONLY_REFLECT_SHADOW : 0u; if (sh) o.skip_flags |= shadow_skip[si]; for (u32 b = 0; b < BUCKET_COUNT; b++) { o.first_draw[b] = k * R.view_cap + R.bucket_first[b]; o.max_draws[b] = R.bucket_cap[b]; }
    }
    // Everything else a shader may ask for.
    g.time = (f32)std::fmod(in.time, 3600.0); g.dt = clampf(in.dt, 0.f, .1f); g.frame = R.frame; g.debug = R.debug; g.skin_base = R.static_verts; g.map_count = R.map_count; g.inst_count = R.map_count + (u32)f.dyn.size(); g.mip_bias = std::log2(clampf((f32)R.h / (f32)R.out_h, .5f, 1.f)) - (R.freeze_jitter ? 0.f : .4f);
    for (u32 k = 0; k < GROUPS; k++) { vec3 c = in.group_light[k]; f32 ref = lum(R.map.group_color[k]); g.group_light[k] = {c.x, c.y, c.z, ref > 1e-4f ? lum(c) / ref : 1.f}; (&g.group_r[k / 4].x)[k % 4] = c.x; (&g.group_g[k / 4].x)[k % 4] = c.y; (&g.group_b[k / 4].x)[k % 4] = c.z; }
    for (int a = 0; a < 3; a++) { g.probe_lo[a] = R.map.probe_lo[a]; g.probe_scale[a] = 1.f / std::max(R.map.probe_step[a], 1e-3f); g.probe_n[a] = (f32)R.map.probe_n[a]; }
    g.black_count = 0; for (size_t i = 0; i < in.black_spots.size(); i++) if (const vec4& b = in.black_spots[i]; b.w > 0 && b.z > 0 && g.black_count < MAX_BLACK) { const vec2 tall = in.black_tall[i]; g.black_tall[g.black_count] = tall.y > tall.x ? vec4{tall.x, tall.y, 0, 0} : vec4{-1e9f, 1e9f, 0, 0}; g.black_spot[g.black_count++] = {b.x, b.y, 1.f / (b.z * b.z), b.w}; }
    const Weather& w = in.weather; vec3 sky = in.group_light[0]; g.lightning = std::max(w.lightning, 0.f); g.sky_color = sky * SKY_RADIANCE; g.moon_dir = normalize(vec3{-.42f, .55f, -.72f}); g.moon_color = sky * 1.8f; g.rain = sat(w.rain); g.wetness = sat(w.wetness); g.wind_x = w.wind.x; g.wind_z = w.wind.z;
    g.fog_density = .008f * std::max(w.fog, 0.f); g.fog_height = 5.f; g.fog_color = {.94f, .97f, 1.f};
    if (g.sky.kind) { g.lightning = 0; g.rain = 0; g.sky_color = in.sky.zenith * .8f + in.sky.horizon * .2f; }      // under an open sky the storm, its moon and its lightning have no part
    if (R.map.thin) for (u32 k = 0; k < GROUPS; k++) {      // glowing parts take the color of their group. A fire that sinks to embers loses far more of its brightness than the light around it, which the eye gets used to
        const vec3 c = in.group_light[k], full = R.map.group_color[k]; const f32 w = g.group_light[k].w; g.group_tone[k] = {1, 1, 1, 0}; if (!R.map.group_known[k] || w <= 1e-4f) continue;
        const vec3 part = {c.x / std::max(full.x, 1e-3f), c.y / std::max(full.y, 1e-3f), c.z / std::max(full.z, 1e-3f)}; const f32 most = std::max({part.x, part.y, part.z, 1e-4f}), keep = std::pow(sat(w), 1.5f); auto pure = [&](f32 v) { v = sat(v / most); return v * std::sqrt(v) * keep; }; g.group_tone[k] = {pure(part.x), pure(part.y), pure(part.z), 0};
    }
    if (R.map.thin) { g.tex_light_way = R.map.light_way.tex; for (u32 k = 0; k < 16; k++) { const u32 from = R.map.group_of[k]; const vec3 c = from < GROUPS ? in.group_light[from] : vec3{}; (k & 1 ? g.light_b : g.light_a)[k / 2] = {c.x, c.y, c.z, 0}; if (std::max({c.x, c.y, c.z}) > 0) g.light_layers |= 1u << k / 2; } }
    g.flags = (R.map.baked ? FF_LIGHTMAP : 0u) | (f.history ? FF_HISTORY : 0u) | (f.history ? FF_REFLECTIONS : 0u);
    std::swap(R.refl[1], R.refl[2]); std::swap(R.refl_info[1], R.refl_info[2]);                   // the last frame's reflections become the history of this one
    g.tex_depth = R.depth.tex; g.tex_nr = R.nr.tex; g.tex_velocity = R.motion.tex; g.tex_ao = R.ao[1].tex; g.tex_refl = R.refl[1].tex; g.tex_refl_info = R.refl_info[1].tex; g.tex_half_z = R.half_z.tex; g.half_shift = R.freeze_jitter ? 0u : R.frame & 3u; g.tex_hzb = R.hzb.tex; g.tex_lightmap = R.map.lightmap ? R.map.lightmap.tex : 0; g.tex_probe_r = R.probe[0].tex; g.tex_probe_g = R.probe[1].tex; g.tex_probe_b = R.probe[2].tex; g.tex_probe_walls = R.probe_walls.tex; g.tex_brdf = R.lut_brdf.tex; g.tex_shadow = R.shadow.tex; g.tex_noise = R.noise.tex;
    const PostParams& p = in.post; GpuPost& q = g.post; q.exposure = clampf(p.exposure, 0.f, 64.f); q.damage = sat(p.damage); q.low_health = sat(p.low_health); q.flash = sat(p.flash); q.blur = sat(p.blur); q.desaturate = sat(p.desaturate); q.droplets = sat(p.droplets); q.dof_viewmodel = sat(p.dof_viewmodel); q.dof_focus = p.dof_focus; q.vignette = sat(p.vignette); q.fade_black = sat(p.fade_black); q.grain = R.set.film_grain ? 1.f : 0.f; q.brightness = clampf(R.set.brightness, .25f, 4.f); q.bloom = .055f; q.sharpen = R.freeze_jitter ? 0.f : .13f; q.tint = p.tint; q.scope = sat(p.scope); q.scope_power = p.scope_power; q.scope_at = p.scope_at;
    return true;
}
} // namespace bf
