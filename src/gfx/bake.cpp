// Offline light baker: fills lightmaps and light probes of a level with ray tracing and writes map/<name>.bflight. How it works: src/gfx/README.md, "Baked light".
#include "gfx/rt.h"
#include "../../tools/bcn.h"
#include <filesystem>
#include <numeric>
#include <unistd.h>
namespace bf {
namespace gpu_t {
#include "../../shaders/bake_shared.h"
static_assert(sizeof(PushBake) <= 128);
}
namespace {
// ---- how well does a mesh suit a lightmap? ----------------------------------------------------------------------------------------
struct Chart { f32 area, width; };                          // m2 in the mesh's own size; how wide the piece is on average, in lightmap uv
struct Sheet { bool ok = false; vec2 lo, hi; f32 per_uv = 1; std::vector<Chart> charts; };      // per_uv: meters per lightmap uv unit
static Sheet sheet_of(const std::string& mesh) {            // finds the separate pieces of the unwrapped surface
    Sheet s; std::vector<u8> d; MeshData m; std::string err; if (!vfs_read("mesh/" + mesh + ".bfm", d) || !mesh_read(d, m, err) || m.lods.empty()) return s;
    std::vector<u32> tri; for (u32 k = 0; k < m.lods[0].submesh_count; k++) { const SubMesh& q = m.subs[m.lods[0].first_submesh + k]; tri.insert(tri.end(), m.indices.begin() + q.first_index, m.indices.begin() + q.first_index + q.index_count); }
    std::unordered_map<u32, u32> node; std::vector<u32> up; auto id = [&](u32 v) { u32 key; std::memcpy(&key, m.verts[v].uv1, 4); auto [it, fresh] = node.try_emplace(key, (u32)up.size()); if (fresh) up.push_back(it->second); return it->second; };
    auto root = [&](u32 a) { while (up[a] != a) a = up[a] = up[up[a]]; return a; };
    for (size_t t = 0; t + 2 < tri.size(); t += 3) { const u32 a = root(id(tri[t])); up[root(id(tri[t + 1]))] = a; up[root(id(tri[t + 2]))] = root(a); }
    struct Sum { f32 area = 0, uv = 0; vec2 lo{9, 9}, hi{-9, -9}; }; std::unordered_map<u32, Sum> sum; f32 area = 0, uva = 0; s.lo = {9, 9}; s.hi = {-9, -9};
    for (size_t t = 0; t + 2 < tri.size(); t += 3) {
        vec3 p[3]; vec2 u[3]; for (int k = 0; k < 3; k++) { const Vertex& v = m.verts[tri[t + (size_t)k]]; p[k] = {v.pos[0], v.pos[1], v.pos[2]}; u[k] = {v.uv1[0] / 65535.f, v.uv1[1] / 65535.f}; }
        Sum& q = sum[root(id(tri[t]))]; const f32 a = length(cross(p[1] - p[0], p[2] - p[0])) * .5f, b = std::fabs((u[1].x - u[0].x) * (u[2].y - u[0].y) - (u[1].y - u[0].y) * (u[2].x - u[0].x)) * .5f; q.area += a; q.uv += b; area += a; uva += b;
        for (vec2 x : u) { q.lo = {std::min(q.lo.x, x.x), std::min(q.lo.y, x.y)}; q.hi = {std::max(q.hi.x, x.x), std::max(q.hi.y, x.y)}; s.lo = {std::min(s.lo.x, x.x), std::min(s.lo.y, x.y)}; s.hi = {std::max(s.hi.x, x.x), std::max(s.hi.y, x.y)}; }
    }
    if (uva < 1e-9f || area < 1e-9f) return s;
    for (auto& [k, q] : sum) s.charts.push_back({q.area, q.uv / std::max({q.hi.x - q.lo.x, q.hi.y - q.lo.y, 1e-6f})});
    s.per_uv = std::sqrt(area / uva); s.ok = true; return s;
}
static f32 crumbs(const Sheet& s, f32 texels_per_uv) { f32 bad = 0, all = 0; for (const Chart& c : s.charts) { all += c.area; if (c.width * texels_per_uv < 2.2f) bad += c.area; } return bad / std::max(all, 1e-9f); }      // share of the surface in pieces too small to hold light of their own

// ---- packing rectangles into the atlas: each goes to the lowest place where it fits ---------------------------------------------------
struct Patch { u32 w = 0, h = 0, x = 0, y = 0, id = 0; };
static bool pack(std::vector<Patch>& r, u32 size) {
    std::sort(r.begin(), r.end(), [](const Patch& a, const Patch& b) { return a.h != b.h ? a.h > b.h : a.w != b.w ? a.w > b.w : a.id < b.id; }); struct Step { u32 x, y, w; }; std::vector<Step> sky{{0, 0, size}};
    for (Patch& q : r) {
        u32 best = ~0u, at = 0, by = 0; if (q.w > size) return false;
        for (size_t i = 0; i < sky.size() && sky[i].x + q.w <= size; i++) { u32 y = 0, w = 0; for (size_t k = i; w < q.w; k++) { y = std::max(y, sky[k].y); w += sky[k].w; } if (y + q.h <= size && y < best) { best = y; at = (u32)i; by = y; } }
        if (best == ~0u) return false;
        q.x = sky[at].x; q.y = by; const u32 end = q.x + q.w; sky.insert(sky.begin() + at, {q.x, by + q.h, q.w}); size_t k = at + 1;
        while (k < sky.size() && sky[k].x < end) { const u32 e = sky[k].x + sky[k].w; if (e <= end) sky.erase(sky.begin() + (long)k); else { sky[k].x = end; sky[k].w = e - end; break; } }
        for (size_t j = 0; j + 1 < sky.size();) if (sky[j].y == sky[j + 1].y) { sky[j].w += sky[j + 1].w; sky.erase(sky.begin() + (long)j + 1); } else j++;
    }
    return true;
}

// ---- running the shaders in small portions, because the desktop uses the same card ---------------------------------------------------------------
struct Runner {
    u32 many = 1; f64 busy = 0;
    void go(const Pipe& pipe, const PushBake& base, u32 n, const std::function<void(PushBake&, u32)>& set, const std::function<void(VkCommandBuffer, const PushBake&)>& dispatch) {      // n independent jobs of the same kind
        for (u32 at = 0; at < n;) {
            const u32 k = std::min(many, n - at); const f64 t = time_now();
            gpu_once([&](VkCommandBuffer c) { vk.CmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_COMPUTE, g_layout, 0, 1, &g_bindless, 0, nullptr); bind(c, pipe); for (u32 i = 0; i < k; i++) { PushBake p = base; set(p, at + i); push(c, p); dispatch(c, p); } });
            const f64 d = time_now() - t; busy += d; at += k; if (d < .05 && k == many && many < 256) many *= 2; else if (d > .20 && many > 1) many = std::max(1u, many / 2);
        }
    }
    void tiles(const Pipe& pipe, const PushBake& base, u32 atlas) { const u32 n = (atlas + BAKE_TILE - 1) / BAKE_TILE; go(pipe, base, n * n, [&](PushBake& p, u32 i) { p.x = i % n * BAKE_TILE; p.y = i / n * BAKE_TILE; }, [](VkCommandBuffer c, const PushBake&) { vk.CmdDispatch(c, BAKE_TILE / 8, BAKE_TILE / 8, 1); }); }
};
// Sixteen values of 0 to 255 into a BC4 block: two ends and eight steps between them. The ends are whole numbers, the steps are finer, so slow changes in the dark stay smooth.
static void bc4_of(const f32* v, u8* o) {
    f32 lo = 255, hi = 0; for (int i = 0; i < 16; i++) { lo = std::min(lo, v[i]); hi = std::max(hi, v[i]); } int a = (int)std::ceil(hi), b = (int)std::floor(lo); if (a == b) { if (a < 255) a++; else b--; }
    u64 bits = 0; for (int i = 0; i < 16; i++) { const int k = std::clamp((int)std::lround(((f32)a - v[i]) * 7.f / (f32)(a - b)), 0, 7); bits |= (u64)(k == 0 ? 0 : k == 7 ? 1 : k + 1) << (3 * i); } o[0] = (u8)a; o[1] = (u8)b; for (int i = 0; i < 6; i++) o[2 + i] = (u8)(bits >> (8 * i));
}
static f32 half_to(u16 h) { const u32 e = h >> 10 & 31, m = h & 1023; const f32 v = e ? std::ldexp(1.f + (f32)m / 1024.f, (int)e - 15) : std::ldexp((f32)m, -24); return h & 0x8000 ? -v : v; }
} // namespace

bool gfx_bake_lighting(const char* map, const BakeSettings& want) {
    if (!R.ready || !R.map.loaded || !map || R.map.file.name != map) { LOGE("cannot bake: load the map \"%s\" first", map ? map : ""); return false; }
    if (!gpu.rt) { LOGE("cannot bake: this graphics card or driver has no ray tracing"); return false; }
    gpu_wait_idle(); const f64 t0 = time_now(); f64 t = t0; auto lap = [&](const char* what) { const f64 n = time_now(); LOGI("  %-28s %6.1f s", what, n - t); t = n; };
    MapState& m = R.map; const std::vector<MapInstance>& in = m.file.instances; const bool thin = m.look.open_sky || m.look.light_size > 0; const u32 own = m.look.light_size > 0 ? std::clamp((u32)m.look.light_size, 256u, 4096u) / 4 * 4 : 2048u, atlas = thin ? (want.preview ? std::min(own, 2048u) : own) : want.preview ? 2048u : std::clamp((u32)want.atlas, 256u, 2048u);      // thin: writes a BLT3 file, as large as the card of the map says
    const u32 samples = want.preview ? 64u : (u32)std::clamp(want.samples, 16, 4096);

    const LoadList list(map); const auto built = [&](const std::string& n) { return n.starts_with("arch_") || list.own(n); };      // walls and floors, not goods

    // 1. Which things get a lightmap, and where it lies.
    std::vector<Sheet> sheets(R.meshes.size()); std::vector<u32> used; std::vector<u8> asks(R.meshes.size(), 0); for (size_t i = 0; i < in.size(); i++) if ((in[i].flags & INST_LIGHTMAPPED) && !(in[i].flags & INST_PROBE_LIT) && R.meshes[m.inst[i].mesh].lightmap_uv && !asks[m.inst[i].mesh]) { asks[m.inst[i].mesh] = 1; used.push_back(m.inst[i].mesh); }
    parallel_for((int)used.size(), 1, [&](int a, int b) { for (int i = a; i < b; i++) sheets[used[(size_t)i]] = sheet_of(R.meshes[used[(size_t)i]].info.name); });
    std::vector<LightmapRect> rects(in.size()); std::vector<u8> mapped(in.size(), 0); std::vector<Patch> r; f32 k = 1; u64 texels = 0; std::unordered_map<std::string, int> left_out;
    auto side = [&](size_t i, f32 scale) { const Sheet& s = sheets[m.inst[i].mesh]; const GpuInst& g = m.inst[i]; const f32 vol = std::fabs(dot(cross(g.r0.xyz(), g.r1.xyz()), g.r2.xyz())); return s.per_uv * std::cbrt(vol) * std::max(in[i].lm_density, .1f) * scale; };      // lightmap pixels per uv unit
    auto layout = [&](f32 scale) { r.clear(); texels = 0; for (size_t i = 0; i < in.size(); i++) if (mapped[i]) { const Sheet& s = sheets[m.inst[i].mesh]; const f32 q = side(i, scale); auto px = [&](f32 v) { return (u32)std::min(8191.f, std::ceil(v * q) + 3.f) / 4 * 4 + 4; }; r.push_back({px(s.hi.x - s.lo.x), px(s.hi.y - s.lo.y), 0, 0, (u32)i}); texels += (u64)r.back().w * r.back().h; } return pack(r, atlas); };      // whole blocks of 4 x 4, so that things never share a compressed block
    for (size_t i = 0; i < in.size(); i++) mapped[i] = asks[m.inst[i].mesh] && (in[i].flags & INST_LIGHTMAPPED) && !(in[i].flags & INST_PROBE_LIT) && sheets[m.inst[i].mesh].ok;
    for (int round = 0; round < 4; round++) {
        f32 lo = .02f, hi = 3.f; for (int i = 0; i < 14; i++) { const f32 mid = (lo + hi) * .5f; (layout(mid) ? lo : hi) = mid; } k = lo; if (round == 3) break;
        size_t gone = 0; for (size_t i = 0; i < in.size(); i++) if (mapped[i]) { const std::string& n = R.meshes[m.inst[i].mesh].info.name; if (crumbs(sheets[m.inst[i].mesh], side(i, k)) > (built(n) ? .60f : .30f)) { mapped[i] = 0; gone++; left_out[n]++; } }      // goods on shelves, wire racks: pieces smaller than a lightmap pixel would only show noise, light probes suit them better
        if (!gone) break;
    }
    if (!layout(k)) { LOGE("cannot bake: the lightmaps do not fit"); return false; }
    std::vector<BakeInst> bi(in.size()); for (size_t i = 0; i < in.size(); i++) { const GpuInst& g = m.inst[i]; const MeshRec& mr = R.meshes[g.mesh]; bi[i] = {g.r0, g.r1, g.r2, {0, 0, 0, 0}, g.tint.xyz(), 0, mr.lods.empty() ? 0u : mr.lods[0].first_sub, in[i].flags, in[i].light_group, g.mesh}; }
    for (const Patch& q : r) { const Sheet& s = sheets[m.inst[q.id].mesh]; const f32 a = side(q.id, k), n = (f32)atlas; LightmapRect& o = rects[q.id]; o.scale[0] = o.scale[1] = a / n; o.offset[0] = ((f32)q.x + ((f32)q.w - (s.hi.x - s.lo.x) * a) * .5f - s.lo.x * a) / n; o.offset[1] = ((f32)q.y + ((f32)q.h - (s.hi.y - s.lo.y) * a) * .5f - s.lo.y * a) / n; bi[q.id].lm = {o.scale[0], o.scale[1], o.offset[0], o.offset[1]}; bi[q.id].texel = 1.f / (std::max(in[q.id].lm_density, .1f) * k); }
    LOGI("baking %s: %zu lightmaps in %u x %u (%.0f %% full), %.2f of the wanted density, %zu kinds of things left to the probes", map, r.size(), atlas, atlas, 100. * (f64)texels / ((f64)atlas * atlas), k, left_out.size());
    lap("layout");

    // 2. The level for the rays. Left out: glass, decals and litter (INST_NO_SHADOW_BAKE), what can break. Doors and movable carts are not part of the map file at all, but steel doors are shut nearly all the time:
    // each gets a plate in its place, or the lamp over it would shine through the leaves onto the floor behind.
    const size_t things = in.size(); std::vector<vec4> plate; const auto box = R.mesh_by_name.find("*box");
    if (box != R.mesh_by_name.end()) for (const MapMarker& k : m.file.markers) if (!std::strncmp(k.kind, "door", sizeof k.kind) && std::lround(k.c) == 1 && k.a > .3f && k.b > .5f) {
        const mat4 x = mat_trs(vec3{k.pos[0], k.pos[1], k.pos[2]} + rotate(quat_yaw(k.yaw), {0, 0, -.08f}), quat_yaw(k.yaw), {k.a, k.b, .04f}); BakeInst o{}; vec4* row[3] = {&o.r0, &o.r1, &o.r2}; for (int a = 0; a < 3; a++) { *row[a] = {x.m[0][a], x.m[1][a], x.m[2][a], x.m[3][a]}; plate.push_back(*row[a]); }
        o.tint = {.3f, .3f, .3f}; o.first_sub = R.meshes[box->second].lods[0].first_sub; o.mesh = box->second; bi.push_back(o);
    }
    std::vector<u32> slot(R.meshes.size(), ~0u); std::vector<BlasWant> wants; std::vector<VkAccelerationStructureInstanceKHR> ti; BlasPool blas; Tlas tlas;
    for (size_t i = 0; i < in.size(); i++) if (!(in[i].flags & (INST_NO_SHADOW_BAKE | INST_BREAKABLE | INST_SKYLIGHT_GLASS)) && m.inst[i].mesh > 1 && slot[m.inst[i].mesh] == ~0u) { slot[m.inst[i].mesh] = (u32)wants.size(); wants.push_back({m.inst[i].mesh, 0}); }
    if (!plate.empty() && slot[box->second] == ~0u) { slot[box->second] = (u32)wants.size(); wants.push_back({box->second, 0}); }
    blas_build(wants, blas); for (size_t i = 0; i < in.size(); i++) { const u32 s = slot[m.inst[i].mesh]; if (s == ~0u || (in[i].flags & (INST_NO_SHADOW_BAKE | INST_BREAKABLE | INST_SKYLIGHT_GLASS)) || !blas.blas[s].addr) continue; const GpuInst& g = m.inst[i]; ti.push_back(rt_instance(g.r0, g.r1, g.r2, (u32)i, mapped[i] || built(R.meshes[g.mesh].info.name) ? 1 : 2, blas.blas[s].addr)); }
    if (ti.empty()) { LOGE("cannot bake: there is nothing solid in the map"); return false; }
    for (size_t k = 0; k * 3 < plate.size(); k++) ti.push_back(rt_instance(plate[k * 3], plate[k * 3 + 1], plate[k * 3 + 2], (u32)(things + k), 1, blas.blas[slot[box->second]].addr));
    Buffer tib = buf_create(ti.size() * sizeof ti[0], Mem::Gpu, "bake things"); upload_buffer(tib, 0, ti.data(), ti.size() * sizeof ti[0]); tlas_create(tlas, (u32)ti.size(), false, "bake level"); gpu_once([&](VkCommandBuffer c) { tlas_build(c, tlas, tib.addr, (u32)ti.size()); });
    LOGI("  %zu things, %zu meshes, %.2f million triangles, %llu MB", ti.size(), wants.size(), (f64)blas.tris * 1e-6, (unsigned long long)((blas.bytes + tlas.mem.size) >> 20)); lap("ray tracing structures");

    // 3. Images and tables.
    BakeWorld w{}; std::vector<BakeLamp> lamps; for (const MapLight& s : m.file.lights) {
        if (s.type == 3) continue;                          // the sun: BakeWorld::sun_to
        BakeLamp l{}; l.pos = {s.pos[0], s.pos[1], s.pos[2]}; l.dir = normalize(vec3{s.dir[0], s.dir[1], s.dir[2]}); if (length2(l.dir) < .5f) l.dir = {0, -1, 0}; l.radius = std::max(s.radius, .5f); l.power = std::max(s.intensity, 0.f); l.type = s.type; l.group = std::min(s.group, 15u); l.cos_outer = s.cos_outer; l.cos_scale = 1.f / std::max(s.cos_inner - s.cos_outer, .01f);
        const vec3 q = cross(l.dir, vec3{0, 1, 0}); l.right = length2(q) > 1e-4f ? normalize(q) : vec3{1, 0, 0}; l.up = cross(l.dir, l.right); if (s.type == 2) { l.half_w = s.size[0] * .5f; l.half_h = s.size[1] * .5f; l.over = l.dir.y < -.95f && std::max(s.size[0], s.size[1]) > .9f ? .17f : 0.f; } else l.size = std::max(.03f, s.size[0] * .5f); lamps.push_back(l); }
    const u32 probes = m.probe_n[0] * m.probe_n[1] * m.probe_n[2]; Buffer world = buf_create(sizeof(BakeWorld), Mem::Gpu, "bake table"), inst = buf_create(bi.size() * sizeof(BakeInst), Mem::Gpu, "bake things"), lampb = buf_create(std::max<size_t>(lamps.size(), 1) * sizeof(BakeLamp), Mem::Gpu, "bake lamps"), pr[2], bad = buf_create(probes * 4ull, Mem::Gpu, "bake probes");
    for (Buffer& b : pr) { b = buf_create((u64)probes * 256, Mem::Gpu, "bake probes"); buf_clear(b); } buf_clear(bad); upload_buffer(inst, 0, bi.data(), bi.size() * sizeof(BakeInst)); if (!lamps.empty()) upload_buffer(lampb, 0, lamps.data(), lamps.size() * sizeof(BakeLamp));
    ImageDesc d{VK_FORMAT_R32G32B32A32_SFLOAT, atlas, atlas}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT; d.name = "bake positions"; Image pos = img_create(d); d.fmt = VK_FORMAT_R16G16B16A16_SNORM; d.name = "bake normals"; Image nrm = img_create(d);
    Image direct[5], ind[5], cur[5]; d.fmt = VK_FORMAT_R16G16B16A16_SFLOAT; d.usage = VK_IMAGE_USAGE_STORAGE_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = "bake light"; for (Image* s : {direct, ind, cur}) for (int i = 0; i < 5; i++) s[i] = img_create(d);
    w.tlas = tlas.addr; w.inst = inst.addr; w.lamps = lampb.addr; w.pos = R.pos.addr; w.nt = R.nt.addr; w.attr = R.attr.addr; w.index = R.index.addr; w.subs = R.subs_buf.addr; w.mats = R.mats_buf.addr; w.probes = pr[0].addr; w.probes_new = pr[1].addr; w.probe_bad = bad.addr; w.lamp_count = (u32)lamps.size(); w.atlas = atlas; w.tex_pos = pos.tex; w.tex_nrm = nrm.tex;
    for (int i = 0; i < 5; i++) { w.direct[i] = direct[i].img; w.ind[i] = ind[i].img; w.cur[i] = cur[i].img; w.cur_tex[i] = cur[i].tex; }
    w.probe_lo = m.probe_lo; w.probe_step = m.probe_step; for (int i = 0; i < 3; i++) w.probe_n[i] = m.probe_n[i]; w.probe_count = probes; w.sky = SKY_RADIANCE; w.ambient = 0; w.open = m.look.open_sky; w.sun_to = m.sun_dir * -1.f; for (int g = 0; g < LIGHT_GROUPS; g++) { const vec3 c = m.group_color[g]; w.weight[g] = (c.x * .2126f + c.y * .7152f + c.z * .0722f) * (g == 12 ? .34f : 1.f); }
    upload_buffer(world, 0, &w, sizeof w); upload_flush();
    const Pipe p_uv = pipe_graphics({"bake_uv.vert", "bake_uv.frag", {VK_FORMAT_R32G32B32A32_SFLOAT, VK_FORMAT_R16G16B16A16_SNORM}}), p_direct = pipe_compute("bake_direct.comp"), p_gather = pipe_compute("bake_gather.comp"), p_filter = pipe_compute("bake_filter.comp"), p_probe = pipe_compute("bake_probe.comp");
    const bool pipes = p_uv.h && p_direct.h && p_gather.h && p_filter.h && p_probe.h; PushBake base{}; base.world = world.addr; Runner run;
    auto all = [&](VkCommandBuffer c, Image* s, const Use& u, bool discard = false) { Barriers b(c); for (int i = 0; i < 5; i++) b.add(s[i], u, discard); }; auto clear = [&](Image* s) { gpu_once([&](VkCommandBuffer c) { all(c, s, use::copy_dst, true); for (int i = 0; i < 5; i++) { const VkClearColorValue z{}; const VkImageSubresourceRange q{VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1}; vk.CmdClearColorImage(c, s[i].h, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, &z, 1, &q); } all(c, s, use::storage); }); };
    auto settle = [&](Image* s) { gpu_once([&](VkCommandBuffer c) { Barriers b(c); for (int i = 0; i < 5; i++) b.add(s[i], use::storage); }); };      // everything written so far may be read
    lap("images and shaders"); u64 vram, budget; gpu_memory_stats(vram, budget); LOGI("  video memory %llu of %llu MB", (unsigned long long)(vram >> 20), (unsigned long long)(budget >> 20));

    if (pipes) {
        // 4. Every texel learns its place in the world. Drawn many times, a little shifted, so that pieces also own the texels they only touch; the exact picture comes last and wins.
        const vec2 shift[] = {{-.49f, -.49f}, {.49f, -.49f}, {-.49f, .49f}, {.49f, .49f}, {-.49f, 0}, {.49f, 0}, {0, -.49f}, {0, .49f}, {-.25f, -.25f}, {.25f, -.25f}, {-.25f, .25f}, {.25f, .25f}, {0, 0}}; bool first = true;
        for (vec2 sh : shift) { gpu_once([&](VkCommandBuffer c) {
            vk.CmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_GRAPHICS, g_layout, 0, 1, &g_bindless, 0, nullptr); Barriers(c).add(pos, use::color, first).add(nrm, use::color, first); const Attach a[2] = {{pos.view, first ? VK_ATTACHMENT_LOAD_OP_CLEAR : VK_ATTACHMENT_LOAD_OP_LOAD, {}}, {nrm.view, first ? VK_ATTACHMENT_LOAD_OP_CLEAR : VK_ATTACHMENT_LOAD_OP_LOAD, {}}};
            begin_draw(c, atlas, atlas, a); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); bind(c, p_uv); vk.CmdBindIndexBuffer(c, R.index.h, 0, VK_INDEX_TYPE_UINT32); PushBake p = base; p.shift = sh;
            for (const Patch& q : r) { p.inst = q.id; push(c, p); const MeshLodRec& l = R.meshes[m.inst[q.id].mesh].lods[0]; for (u32 s = 0; s < l.sub_count; s++) { const GpuSub& sub = R.subs[l.first_sub + s]; vk.CmdDrawIndexed(c, sub.index_count, 1, sub.first_index, sub.vertex_offset, 0); } }
            end_draw(c); }); first = false; }
        gpu_once([&](VkCommandBuffer c) { Barriers(c).add(pos, use::comp).add(nrm, use::comp); }); lap("texels");

        // 5. Light straight from the lamps, then rounds of bounced light. Every round starts from the complete light of the one before.
        clear(direct); { const u32 rounds = std::max(1u, samples / 64), rays = 16; for (u32 q = 0; q < rounds; q++) { PushBake p = base; p.round = q; p.first = q * rays; p.count = rays; run.tiles(p_direct, p, atlas); settle(direct); } } lap("lamps");
        auto finish = [&](int smooth) {                     // ind -> cur: smoothed, lamps added, holes filled
            for (int s = 0; s < smooth; s++) { PushBake p = base; p.mode = 0; p.round = (u32)s & 1; p.step_ = 1u << s; run.tiles(p_filter, p, atlas); settle(s & 1 ? ind : cur); }
            PushBake p = base; p.mode = 1; run.tiles(p_filter, p, atlas); settle(cur); for (int q = 0; q < 6; q++) { p.mode = 2; p.shift = {1.f - .05f * (f32)q - .01f, 1.f - .05f * (f32)(q + 1)}; run.tiles(p_filter, p, atlas); settle(cur); } };
        auto gather = [&](u32 rays) { clear(ind); const u32 batch = 32; for (u32 q = 0; q < std::max(1u, rays / batch); q++) { PushBake p = base; p.round = q; p.first = q * batch; p.count = batch; run.tiles(p_gather, p, atlas); settle(ind); } };
        auto air = [&](u32 rays) { PushBake p = base; p.step_ = rays; Runner s; s.go(p_probe, p, (probes + 255) / 256, [&](PushBake& x, u32 i) { x.first = i * 256; x.count = 256; }, [](VkCommandBuffer c, const PushBake&) { vk.CmdDispatch(c, 16, 1, 1); }); std::swap(w.probes, w.probes_new); upload_buffer(world, 0, &w, sizeof w); upload_flush(); };
        clear(ind); clear(cur); finish(1); const int bounces = std::clamp(want.bounces, 1, 8);
        for (int b = 0; b < bounces; b++) {
            const bool last = b == bounces - 1; if (last) w.ambient = .076f; upload_buffer(world, 0, &w, sizeof w); upload_flush(); gpu_once([&](VkCommandBuffer c) { all(c, cur, use::comp); }); air(last ? std::min(1024u, samples * 2) : 128u); gather(last ? samples : 32u); gpu_once([&](VkCommandBuffer c) { all(c, cur, use::storage, true); }); clear(cur); finish(last ? 3 : 1); lap(last ? "last bounce" : strf("bounce %d", b + 1).c_str());
        }
    }
    // 6. Back to normal memory, into the format of the game.
    bool ok = pipes; std::vector<u8> file;
    if (ok) {
        LightHeader h{}; h.magic = BFLIGHT_MAGIC; h.atlas_size = atlas; h.layers = 5; h.instance_count = (u32)rects.size(); h.map_hash = m.file.hash; for (int a = 0; a < 3; a++) { h.probe_lo[a] = m.probe_lo[a]; h.probe_step[a] = m.probe_step[a]; h.probe_n[a] = m.probe_n[a]; }
        std::vector<u8> px[5]; for (int i = 0; i < 5; i++) { img_read(cur[i], 0, px[i]); }
        size_t probes_at = 0; const size_t all_probes = (size_t)probes * LIGHT_GROUPS * 4; const auto way_of = [&](size_t at, u8* o) {      // direction and how sharp the light is
            u16 q[4]; std::memcpy(q, &px[4][at * 8], 8); f32 v[3]; for (int c = 0; c < 3; c++) v[c] = half_to(q[c]);
            const f32 l = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]), focus = sat((l - .58f) / .38f); for (int c = 0; c < 3; c++) o[c] = (u8)std::clamp((int)std::lround((l > 1e-4f ? v[c] / l : c == 1 ? 1.f : 0.f) * 127.5f + 127.5f), 0, 255); o[3] = (u8)std::lround(focus * 255.f); };
        if (thin) {                                         // BLT3
            const u32 bw = atlas / 4; const auto root = [&](u32 g, size_t at) { u16 q; std::memcpy(&q, &px[g / 4][at * 8 + (g % 4) * 2], 2); return std::min(std::sqrt(std::max(half_to(q), 0.f) * .25f) * 255.f, 255.f); };
            std::vector<u16> seen(in.size(), 0);            // which groups shine on each thing: a fiftieth of all light somewhere on it, with power (the areas) or without (sky, sun, red lamps, bells)
            parallel_for((int)r.size(), 1, [&](int a, int b) { for (int i = a; i < b; i++) { const Patch& q = r[(size_t)i]; for (u32 y = q.y; y < q.y + q.h; y++) for (u32 x = q.x; x < q.x + q.w; x++) {
                f32 e[LIGHT_GROUPS], on = 0, off = 0; for (u32 g = 0; g < LIGHT_GROUPS; g++) { const f32 q8 = root(g, (size_t)y * atlas + x); e[g] = q8 * q8 * w.weight[g]; on += e[g]; if (g == LIGHT_SKY || g >= LIGHT_RED) off += e[g]; }
                for (u32 g = 0; g < LIGHT_GROUPS; g++) if (e[g] > .02f * (g == LIGHT_SKY || g >= LIGHT_RED ? off : on) && e[g] > 4.f) seen[q.id] |= (u16)(1u << g); } } });
            u16 any = 0; for (const u16 s : seen) any |= s; u8 group_of[16]; std::memset(group_of, 255, 16); u32 k = 0; for (const u32 g : {(u32)LIGHT_SKY, (u32)LIGHT_SUN, (u32)LIGHT_ALWAYS, (u32)LIGHT_RED, 1u, 2u, 3u, 4u, 5u, 6u, 7u, 8u, 9u, 10u, 11u, (u32)LIGHT_OUT}) if (any >> g & 1) group_of[k++] = (u8)g;      // neighbours in number are often neighbours in the level
            if (k == 0) group_of[k++] = 0;
            h.magic = BFLIGHT3_MAGIC; h.layers = (k + 1) / 2; std::vector<u8> needs(in.size() + (8 - in.size() % 8) % 8, 0); for (size_t i = 0; i < in.size(); i++) for (u32 c = 0; c < k; c++) if (seen[i] >> group_of[c] & 1) needs[i] |= (u8)(1u << c / 2);
            const size_t layer = (size_t)atlas * atlas, head = sizeof h + rects.size() * sizeof(LightmapRect) + 16 + needs.size(); probes_at = head + layer * (h.layers + 1); file.resize(probes_at + all_probes * 2); u8* o = file.data();
            for (const auto& [from, n] : {std::pair<const void*, size_t>{&h, sizeof h}, {rects.data(), rects.size() * sizeof(LightmapRect)}, {group_of, 16}, {needs.data(), needs.size()}}) { std::memcpy(o, from, n); o += n; }
            parallel_for((int)bw, 4, [&](int a, int b) { for (int by = a; by < b; by++) for (u32 bx = 0; bx < bw; bx++) {
                const size_t block = ((size_t)by * bw + bx) * 16; const auto at = [&](int i) { return ((size_t)by * 4 + (size_t)i / 4) * atlas + bx * 4 + (size_t)i % 4; };
                for (u32 c = 0; c < h.layers * 2; c++) { f32 v[16] = {}; if (c < k) for (int i = 0; i < 16; i++) v[i] = root(group_of[c], at(i)); bc4_of(v, &file[head + layer * (c / 2) + block + c % 2 * 8]); }
                u8 w[64]; for (int i = 0; i < 16; i++) way_of(at(i), &w[i * 4]); bcn::bc7(w, &file[head + layer * h.layers + block], 1);
            } });
            size_t asked = 0; for (const Patch& q : r) asked += (size_t)std::popcount(needs[q.id]); LOGI("  %u groups in %u layers, %.1f of them per thing", k, h.layers, (f64)asked / (f64)std::max<size_t>(r.size(), 1));
        } else {
        const size_t layer = (size_t)atlas * atlas * 4, head = sizeof h + rects.size() * sizeof(LightmapRect); probes_at = head + layer * 5; file.resize(probes_at + all_probes * 2); std::memcpy(file.data(), &h, sizeof h); std::memcpy(file.data() + sizeof h, rects.data(), rects.size() * sizeof(LightmapRect));
        parallel_for((int)atlas, 16, [&](int a, int b) { for (int y = a; y < b; y++) for (u32 x = 0; x < atlas; x++) {
            const size_t at = (size_t)y * atlas + x; f32 v[4]; auto read = [&](int i) { u16 q[4]; std::memcpy(q, &px[i][at * 8], 8); for (int c = 0; c < 4; c++) v[c] = half_to(q[c]); }; u32 rnd = (u32)(x * 0x9E3779B1u ^ (u32)y * 0x85EBCA77u);
            for (int i = 0; i < 4; i++) { read(i); u8* o = &file[head + layer * (size_t)i + at * 4]; for (int c = 0; c < 4; c++) { rnd = rnd * 1664525u + 1013904223u; const f32 e = std::sqrt(std::max(v[c], 0.f) * .25f) * 255.f + (f32)(rnd >> 16) / 65536.f; o[c] = (u8)std::clamp((int)e, 0, 255); } }      // the random part hides the steps between dark values
            way_of(at, &file[head + layer * 4 + at * 4]);
        } });
        }
        std::vector<f32> sh((size_t)probes * 64); std::vector<u32> badv(probes); const Buffer& done = w.probes == pr[0].addr ? pr[0] : pr[1]; Buffer back = buf_create((u64)probes * 260, Mem::Readback, "bake readback");
        gpu_once([&](VkCommandBuffer c) { Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_READ_BIT | VK_ACCESS_2_TRANSFER_WRITE_BIT); const VkBufferCopy a{0, 0, (u64)probes * 256}, b{0, (u64)probes * 256, probes * 4ull}; vk.CmdCopyBuffer(c, done.h, back.h, 1, &a); vk.CmdCopyBuffer(c, bad.h, back.h, 1, &b); Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_HOST_BIT, VK_ACCESS_2_HOST_READ_BIT); });
        std::memcpy(sh.data(), back.map, (size_t)probes * 256); std::memcpy(badv.data(), back.map + (size_t)probes * 256, (size_t)probes * 4); buf_destroy(back); std::vector<u8> valid(probes); size_t lost = 0; for (u32 i = 0; i < probes; i++) { valid[i] = badv[i] < 250; lost += !valid[i]; }
        for (int it = 0; it < 6; it++) {                    // probes inside of walls and shelves borrow from their neighbours
            std::vector<u8> v2 = valid; for (u32 i = 0; i < probes; i++) if (!valid[i]) { const i32 x = (i32)(i % m.probe_n[0]), y = (i32)(i / m.probe_n[0] % m.probe_n[1]), z = (i32)(i / m.probe_n[0] / m.probe_n[1]); f32 n = 0, acc[64] = {}; for (auto [dx, dy, dz] : {std::array<i32, 3>{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}}) { const i32 a = x + dx, b = y + dy, c = z + dz; if (a < 0 || b < 0 || c < 0 || a >= (i32)m.probe_n[0] || b >= (i32)m.probe_n[1] || c >= (i32)m.probe_n[2]) continue; const size_t j = (size_t)a + m.probe_n[0] * ((size_t)b + (size_t)m.probe_n[1] * (size_t)c); if (!valid[j]) continue; n++; for (size_t q = 0; q < 64; q++) acc[q] += sh[j * 64 + q]; } if (n > 0) { for (size_t q = 0; q < 64; q++) sh[(size_t)i * 64 + q] = acc[q] / n; v2[i] = 1; } }
            valid.swap(v2); }
        u16* o = (u16*)(file.data() + probes_at); parallel_for((int)(all_probes / 1024 + 1), 8, [&](int a, int b) { for (size_t i = (size_t)a * 1024; i < std::min(all_probes, (size_t)b * 1024); i++) o[i] = half_of(sh[i]); });
        LOGI("  %u probes, %zu of them inside of something", probes, lost); lap("packing");
    }
    gpu_wait_idle(); for (Image* s : {direct, ind, cur}) for (int i = 0; i < 5; i++) img_destroy(s[i]);
    img_destroy(pos); img_destroy(nrm); for (Buffer* b : {&world, &inst, &lampb, &pr[0], &pr[1], &bad, &tib}) buf_destroy(*b);
    tlas_free(tlas); blas_free(blas);
    if (ok) {                                               // others may be loading the old file right now: write next to it, then swap
        const std::string to = vfs_real_path(strf("map/%s.bflight", map)), tmp = to + strf(".%d", (int)getpid()); std::error_code ec; ok = !to.empty() && file_write(tmp, file.data(), file.size()); if (ok) { std::filesystem::rename(tmp, to, ec); ok = !ec; } if (!ok) LOGE("cannot write %s", to.empty() ? "the light: the game runs from a packed file" : to.c_str());
        if (ok) { LOGI("%s: %.1f MB, %.0f s", to.c_str(), (f64)file.size() / 1048576., time_now() - t0); file = {}; gfx_load_map(map); }
    }
    return ok;
}
} // namespace bf
