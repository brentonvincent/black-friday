// Checks the renderer feature by feature, by looking at the pixels. Needs no window and none of the game's art: the little test level is made here.
//   test_gfx_features [--validation] [--out folder]      --out also saves every picture
#include "gfx/internal.h"
#include <cstdarg>
#include <filesystem>
#include <unistd.h>
using namespace bf;
static int g_bad = 0, g_count = 0; static std::string g_out;
static void check(bool ok, const char* f, ...) { char b[400]; va_list a; va_start(a, f); std::vsnprintf(b, sizeof b, f, a); va_end(a); g_count++; if (!ok) g_bad++; std::printf("%s %s\n", ok ? "  ok  " : "FAILED", b); std::fflush(stdout); }

struct Shot {
    std::vector<u8> px; int w = 0, h = 0;
    vec3 at(int x, int y) const { if (px.empty()) return {}; x = std::clamp(x, 0, w - 1); y = std::clamp(y, 0, h - 1); const u8* p = &px[((size_t)y * (size_t)w + (size_t)x) * 4]; return {(f32)p[0], (f32)p[1], (f32)p[2]}; }
    vec3 mean(int x0, int y0, int x1, int y1) const { vec3 s; int n = 0; for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++, n++) s += at(x, y); return s / (f32)std::max(n, 1); }
    f32 mean() const { vec3 m = mean(0, 0, w, h); return (m.x + m.y + m.z) / 3; }
    f32 flicker(const Shot& o) const { if (px.size() != o.px.size() || px.empty()) return 100; size_t n = 0; for (int y = 0; y + 2 <= h; y += 2) for (int x = 0; x + 2 <= w; x += 2) { vec3 d = mean(x, y, x + 2, y + 2) - o.mean(x, y, x + 2, y + 2); n += std::max({std::fabs(d.x), std::fabs(d.y), std::fabs(d.z)}) > 5.f; } return 100.f * (f32)n * 4.f / (f32)(w * h); }      // percent of the picture that visibly changed
    f32 diff(const Shot& o) const { if (px.size() != o.px.size() || px.empty()) return 255; f64 s = 0; for (size_t i = 0; i < px.size(); i++) s += std::abs((int)px[i] - (int)o.px[i]); return (f32)(s / ((f64)px.size() * .75)); }
};
static Shot shot(FrameInput& in, int frames, const char* name) {
    for (int i = 0; i < frames; i++) { in.camera_cut = i == 0; in.time += in.dt; gfx_render(in); }
    Shot s; s.w = (int)R.final.w; s.h = (int)R.final.h_; img_read(R.final, 0, s.px); if (!g_out.empty()) gfx_save_png((g_out + "/" + name + ".png").c_str()); return s;
}
static bool close_to(vec3 a, vec3 b, f32 tol) { return std::fabs(a.x - b.x) <= tol && std::fabs(a.y - b.y) <= tol && std::fabs(a.z - b.z) <= tol; }
static DrawItem thing(const char* mesh, vec3 p, f32 yaw = 0, vec3 scale = {1, 1, 1}, vec4 tint = {1, 1, 1, 1}, u32 flags = 0) { DrawItem d; d.mesh = gfx_mesh(mesh); d.xform = d.prev_xform = mat_trs(p, quat_yaw(yaw), scale); d.tint = tint; d.flags = flags; static u32 k = 1; d.key = k++; return d; }
static Color rgba(f32 r, f32 g, f32 b, f32 a) { auto q = [](f32 v) { return (u8)(clampf(v, 0, 1) * 255.f + .5f); }; return {q(r), q(g), q(b), q(a)}; }
struct Ui : UiDrawList {
    void quad(Rect r, Color c, UiMode m = UiMode::Solid, TexId t = 0, vec4 p = {}, Rect clip = {}, bool local = false) {
        u32 b = (u32)verts.size(), f = (u32)indices.size(); for (int k = 0; k < 4; k++) { f32 u = k == 1 || k == 2, v = k >= 2; UiVertex q; q.pos = {r.x + r.w * u, r.y + r.h * v}; q.uv = local ? vec2{(u - .5f) * r.w, (v - .5f) * r.h} : vec2{u, v}; q.color = c; q.p0 = p.x; q.p1 = p.y; q.p2 = p.z; q.p3 = p.w; verts.push_back(q); }
        for (u32 i : {0u, 1u, 2u, 0u, 2u, 3u}) indices.push_back(b + i);
        cmds.push_back({f, 6, t, m, clip});
    }
};

struct Blob : std::vector<u8> {
    Blob& raw(const void* p, size_t n) { insert(end(), (const u8*)p, (const u8*)p + n); return *this; }
    template <class T> Blob& add(const T& v) { return raw(&v, sizeof v); }
    template <class T> Blob& all(const std::vector<T>& v) { return raw(v.data(), v.size() * sizeof(T)); }
};
struct File { std::string name; std::vector<u8> data; };
// ---- baked light with known numbers: two cards of 2 x 2 m that face +Z. The left one has a lightmap, the right one is lit by probes ----
// Lightmap: the left half gets irradiance 1 from group 1, the right half 1 from group 6, the upper half another 0.5 from group 15. Probes: 1 from everywhere (group 1), 0.5 with a direction (group 6).
static f32 half_dir_irradiance() { return .5f * (1.f / 3 + 2.f / 3 * 3.f); }      // what lighting.glsl makes of c = {.5, 0, 0, .5} for a surface that faces the light
static void baked_files(std::vector<File>& out) {
    MeshHeader h{}; h.magic = BFM_MAGIC; h.flags = MESH_LIGHTMAP_UV; h.vertex_count = 4; h.index_count = 6; h.lod_count = h.submesh_total = 1; h.lo[0] = -1; h.hi[0] = 1; h.hi[1] = 2; h.surface_area_m2 = 4; h.lightmap_fill = 1;
    SubMesh sub{0, 6, {}}; std::snprintf(sub.material, sizeof sub.material, "test_card"); std::vector<Vertex> v; std::vector<VertexExtra> x;
    for (int i = 0; i < 4; i++) { const int a = i == 1 || i == 2, b = i >= 2; Vertex q{}; q.pos[0] = (f32)(a * 2 - 1); q.pos[1] = (f32)(b * 2); oct_encode(vec3{0, 0, 1}, q.normal_oct); oct_encode(vec3{1, 0, 0}, q.tangent_oct); q.uv0[0] = (f32)a; q.uv0[1] = (f32)b; q.uv1[0] = (u16)(a * 65535); q.uv1[1] = (u16)(b * 65535); v.push_back(q); x.push_back({{255, 0, 0, 255}}); }
    out.push_back({"mesh/bake_card.bfm", Blob().add(h).add(MeshLod{0, 1, 1e9f}).add(sub).all(v).all(x).all(std::vector<u32>{0, 1, 2, 0, 2, 3})});
    const std::string mat = "{ \"test_card\": { \"tint\": [0.5, 0.5, 0.5], \"rough\": 1.0, \"metal\": 0.0 }, \"test_wire\": { \"albedo\": \"tex/test_wire_a\", \"tint\": [0.5, 0.5, 0.5], \"rough\": 1.0, \"metal\": 0.0, \"mode\": \"mask\", \"uv_scale\": 16 }, \"test_ink\": { \"tint\": [0.39, 0.05, 0.02], \"rough\": 0.39, \"metal\": 0.0 }, \"test_paper\": { \"tint\": [0.7, 0.7, 0.7], \"rough\": 0.9, \"metal\": 0.0 } }"; out.push_back({"materials/test_gfx.json", {mat.begin(), mat.end()}});
    for (const char* n : {"ink", "paper"}) { std::snprintf(sub.material, sizeof sub.material, "test_%s", n); out.push_back({strf("mesh/%s_card.bfm", n), Blob().add(h).add(MeshLod{0, 1, 1e9f}).add(sub).all(v).all(x).all(std::vector<u32>{0, 1, 2, 0, 2, 3})}); }
    // The same card as a fence: 256 upright wires, a quarter of it is filled. The small sizes hold the filled share, like bfcook makes them.
    std::snprintf(sub.material, sizeof sub.material, "test_wire"); out.push_back({"mesh/wire_card.bfm", Blob().add(h).add(MeshLod{0, 1, 1e9f}).add(sub).all(v).all(x).all(std::vector<u32>{0, 1, 2, 0, 2, 3})});
    { Blob t; t.add(TexHeader{BFT_MAGIC, TexFormat::RGBA8_SRGB, 128, 128, 8, 1}); for (int m = 0; m < 8; m++) for (int i = 0, n = 128 >> m; i < n * n; i++) { int filled = 0; for (int k = 0; k < 1 << m; k++) filled += (((i % n) << m) + k) % 8 < 2; t.push_back(255); t.push_back(255); t.push_back(255); t.push_back((u8)(filled * 255 / (1 << m))); } out.push_back({"tex/test_wire_a.bft", t}); }
    MapHeader m{}; m.magic = BFMAP_MAGIC; m.instance_count = 2; m.mesh_name_count = 1; m.lo[0] = -4; m.lo[2] = -1; m.hi[0] = m.hi[1] = 4; m.hi[2] = 3; MapMeshName name{}; std::snprintf(name.name, sizeof name.name, "bake_card");
    std::vector<MapInstance> in; for (int i = 0; i < 2; i++) { MapInstance q{}; q.flags = INST_LIGHTMAPPED | (i ? (u32)INST_PROBE_LIT : 0u); q.xform[0] = q.xform[5] = q.xform[10] = 1; q.xform[3] = i ? 1.5f : -1.5f; q.lm_density = 8; for (f32& t : q.tint) t = 1; in.push_back(q); }
    const Blob map = Blob().add(m).add(name).all(in); constexpr int N = 64; std::vector<u8> atlas((size_t)N * N * 4 * 5, 255);      // outside the card's rectangle everything is glaring, so that a wrong rectangle shows
    for (int y = N / 4; y < N * 3 / 4; y++) for (int t = N / 4; t < N * 3 / 4; t++) { auto px = [&](int layer) { return &atlas[(size_t)(((layer * N + y) * N + t) * 4)]; }; for (int k = 0; k < 4; k++) std::memset(px(k), 0, 4); px(t < N / 2 ? 0 : 1)[t < N / 2 ? 1 : 2] = 128; if (y >= N / 2) px(3)[3] = 90; const u8 dir[4] = {128, 128, 255, 0}; std::memcpy(px(4), dir, 4); }
    std::vector<u16> probes(2 * 2 * 2 * LIGHT_GROUPS * 4, 0); for (size_t p = 0; p < 8; p++) { u16* c = &probes[p * LIGHT_GROUPS * 4]; c[1 * 4] = half_of(1.f); c[6 * 4] = c[6 * 4 + 3] = half_of(.5f); }
    auto bake = [&](u64 hash, u32 floors = 1) { LightHeader l{}; l.magic = BFLIGHT_MAGIC; l.atlas_size = N; l.layers = 5; l.instance_count = 2; const f32 lo[3] = {-4, 0, -1}, step[3] = {8, 4, 4}; for (int k = 0; k < 3; k++) { l.probe_lo[k] = lo[k]; l.probe_step[k] = step[k]; l.probe_n[k] = 2; } if (floors > 1) { l.probe_n[1] = floors + 1; l.probe_lo[1] = -1; l.probe_step[1] = 2; } l.map_hash = hash; return Blob().add(l).add(LightmapRect{{.5f, .5f}, {.25f, .25f}}).add(LightmapRect{}).all(atlas).all(probes); };
    const u64 hash = map_file_hash(map.data(), map.size()); Blob good = bake(hash), cut = good; cut.resize(good.size() - 1000);
    for (const char* n : {"bake_ok", "bake_old", "bake_cut"}) out.push_back({strf("map/%s.bfmap", n), map});
    out.push_back({"map/bake_ok.bflight", good}); out.push_back({"map/bake_old.bflight", bake(hash + 1)}); out.push_back({"map/bake_cut.bflight", cut});
    // Probes left of x = 0 hold light of group 6, those on the right light of group 1. "bake_wall" has a wall between them, "bake_open" has none.
    std::fill(probes.begin(), probes.end(), (u16)0); for (size_t p = 0; p < 8; p++) probes[(p * LIGHT_GROUPS + (p & 1 ? 1 : 6)) * 4] = half_of(1.f);
    for (int wall = 0; wall < 2; wall++) {
        MapHeader mw = m; mw.collider_count = (u32)wall; Blob b = Blob().add(mw).add(name).all(in); MapCollider c{}; c.half[0] = .1f; c.half[1] = c.half[2] = 6; c.flags = COL_BLOCKS_SIGHT; if (wall) b.add(c);
        const std::string n = wall ? "map/bake_wall" : "map/bake_open"; out.push_back({n + ".bfmap", b}); out.push_back({n + ".bflight", bake(map_file_hash(b.data(), b.size()))});
    }
    // "bake_door": two cells of probes one above the other, and the wall stands in the upper one only, like the wall above a door.
    probes.assign(2 * 3 * 2 * LIGHT_GROUPS * 4, 0); for (size_t p = 0; p < 12; p++) probes[(p * LIGHT_GROUPS + (p & 1 ? 1 : 6)) * 4] = half_of(1.f);
    { MapHeader mw = m; mw.collider_count = 1; MapCollider c{}; c.center[1] = 5.5f; c.half[0] = .1f; c.half[1] = 5; c.half[2] = 6; c.flags = COL_BLOCKS_SIGHT; const Blob b = Blob().add(mw).add(name).all(in).add(c); out.push_back({"map/bake_door.bfmap", b}); out.push_back({"map/bake_door.bflight", bake(map_file_hash(b.data(), b.size()), 2)}); }
}

// ---- a small room: floor, a wall in the middle, two lamps in different light groups, one box that can be hidden ----
static std::string make_pak() {
    MapHeader h{}; std::vector<MapMeshName> names(3); std::snprintf(names[0].name, 48, "*floor"); std::snprintf(names[1].name, 48, "*box"); std::snprintf(names[2].name, 48, "*ball");
    std::vector<MapInstance> in; auto add = [&](u32 mesh, vec3 p, vec3 s, vec3 tint, u32 group = 0, u32 flags = 0) { MapInstance i{}; i.mesh = mesh; i.flags = flags; i.light_group = group; f32 x[12] = {s.x, 0, 0, p.x, 0, s.y, 0, p.y, 0, 0, s.z, p.z}; std::memcpy(i.xform, x, sizeof x); i.lm_density = 8; i.tint[0] = tint.x; i.tint[1] = tint.y; i.tint[2] = tint.z; i.tint[3] = 1; in.push_back(i); };
    add(0, {0, 0, 0}, {.25f, 1, .25f}, {1, 1, 1}); add(1, {0, 0, -6}, {.3f, 4, 8}, {.8f, .8f, .8f}); add(1, {-3, 0, -5}, {1, 1, 1}, {.9f, .1f, .1f}); add(1, {3, 0, -5}, {1, 1, 1}, {.1f, .2f, .9f}); add(2, {-1.6f, 0, -4}, {.8f, .8f, .8f}, {.8f, .8f, .8f});
    std::vector<MapCollider> co; auto box = [&](vec3 c, vec3 half) { MapCollider q{}; for (int k = 0; k < 3; k++) { q.center[k] = c[k]; q.half[k] = half[k]; } q.flags = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT; q.instance = 0xffff; co.push_back(q); }; box({0, 2, -6}, {.15f, 2, 4}); box({0, -.5f, 0}, {10, .5f, 10}); for (f32 s : {-1.f, 1.f}) { box({s * 10, 2.5f, 0}, {.2f, 2.5f, 10}); box({0, 2.5f, s * 10}, {10, 2.5f, .2f}); } box({0, 5.2f, 0}, {10, .2f, 10});
    std::vector<MapLight> li; for (int k = 0; k < 2; k++) { MapLight l{}; l.type = 2; l.group = (u32)k + 1; f32 p[3] = {k ? 3.f : -3.f, 4.4f, -5}; std::memcpy(l.pos, p, 12); l.dir[1] = -1; l.color[0] = l.color[1] = l.color[2] = 1; l.intensity = 40; l.radius = 14; l.size[0] = 1.2f; l.size[1] = .3f; li.push_back(l); }
    std::vector<MapMarker> mk(1); std::snprintf(mk[0].kind, 24, "camera"); std::snprintf(mk[0].name, 24, "test");
    h.instance_count = (u32)in.size(); h.collider_count = (u32)co.size(); h.light_count = (u32)li.size(); h.marker_count = 1; h.mesh_name_count = 3; f32 b[6] = {-10, -1, -10, 10, 5.4f, 10}; std::memcpy(h.lo, b, 24); h.magic = BFMAP_MAGIC;
    std::vector<u8> m; auto put = [&](const void* p, size_t n) { m.insert(m.end(), (const u8*)p, (const u8*)p + n); }; put(&h, sizeof h); put(names.data(), names.size() * sizeof(MapMeshName)); put(in.data(), in.size() * sizeof(MapInstance)); put(co.data(), co.size() * sizeof(MapCollider)); put(li.data(), li.size() * sizeof(MapLight)); put(mk.data(), sizeof(MapMarker));
    std::vector<File> files; baked_files(files); files.push_back({"map/testroom.bfmap", m}); m.resize(m.size() / 2); files.push_back({"map/broken.bfmap", m}); std::string bad = "this is not a texture"; files.push_back({"tex/ui/broken.bft", {bad.begin(), bad.end()}}); files.push_back({"mesh/broken_test.bfm", {bad.begin(), bad.end()}});
    std::vector<u8> pak = {'B', 'F', 'P', 'K'}; auto raw = [&](const void* p, size_t n) { pak.insert(pak.end(), (const u8*)p, (const u8*)p + n); }; u32 n = (u32)files.size(); raw(&n, 4); u64 at = 8; for (auto& f : files) at += 2 + f.name.size() + 16;
    for (auto& f : files) { u16 l = (u16)f.name.size(); u64 size = f.data.size(); raw(&l, 2); raw(f.name.data(), l); raw(&at, 8); raw(&size, 8); at += size; }
    for (auto& f : files) raw(f.data.data(), f.data.size());
    std::string path = (std::filesystem::temp_directory_path() / strf("bf_test_gfx_%d.pak", (int)getpid())).string(); file_write(path, pak.data(), pak.size()); return path;
}

int main(int argc, char** argv) {
    bool validation = false; for (int i = 1; i < argc; i++) { std::string a = argv[i]; if (a == "--validation") validation = true; else if (a == "--out" && i + 1 < argc) g_out = argv[++i]; }
    std::string pak = make_pak(); vfs_init(BF_DEV_DATA_DIR, pak.c_str()); jobs_init(0); const int W = 384, H = 216;
    GfxInit gi; gi.headless = true; gi.width = W; gi.height = H; gi.validation = validation; gi.settings.film_grain = false; if (!gfx_init(gi)) { std::puts("the renderer did not start"); jobs_shutdown(); return 1; }
    { FrameInput in; gfx_render(in); check(true, "drawing before anything is loaded does nothing bad"); }
    int calls = 0; f32 last = 0; bool forward = true; check(gfx_load_assets([&](f32 p, const char*) { calls++; forward &= p >= last - 1e-3f; last = p; }), "assets load, damaged files are skipped"); check(calls > 3 && forward && last >= .99f, "loading progress runs from 0 to 1 (%d steps)", calls);
    check(gfx_mesh("no such mesh") == gfx_mesh("*error") && gfx_mesh("*error") != 0, "unknown meshes become the magenta box"); check(gfx_mesh("") == 0, "an empty mesh name is nothing"); check(gfx_texture("ui/broken") == 0, "a damaged texture is refused");

    std::vector<DrawItem> d; std::vector<Light> l; FrameInput in; in.group_light[0] = {.4f, .45f, .5f}; in.cam.pos = {0, 1.6f, 4}; in.cam.fov_y = 1.f; in.weather.fog = 0; in.weather.wetness = 0;

    // --- interface: exact numbers, because it is blended as stored ---
    {   Ui u; u.width = (f32)W; u.height = (f32)H; in.post.fade_black = 1; in.ui = &u; u8 gray[16 * 16 * 4], ramp[32 * 32 * 4]; for (int i = 0; i < 256; i++) { gray[i * 4] = 100; gray[i * 4 + 1] = 150; gray[i * 4 + 2] = 200; gray[i * 4 + 3] = 255; }
        for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) { f32 r = std::hypot((f32)x - 15.5f, (f32)y - 15.5f), v = clampf(.5f + (10.f - r) / 8.f, 0, 1); for (int c = 0; c < 4; c++) ramp[(y * 32 + x) * 4 + c] = (u8)(v * 255); }
        TexId tu = gfx_upload_rgba8(gray, 16, 16, false), ts = gfx_upload_rgba8(gray, 16, 16, true), sdf = gfx_upload_rgba8(ramp, 32, 32, false); check(tu && ts && sdf && gfx_texture_size(sdf).x == 32, "runtime textures are created");
        u.quad({10, 10, 40, 40}, rgba(.2f, .4f, .6f, 1)); u.quad({60, 10, 40, 40}, rgba(1, 1, 1, .5f)); u.quad({110, 10, 40, 40}, rgba(1, 1, 1, 1), UiMode::Image, tu); u.quad({160, 10, 40, 40}, rgba(1, 1, 1, 1), UiMode::Image, ts); u.quad({210, 10, 40, 40}, rgba(1, 1, 1, 1), UiMode::RoundRect, 0, {20, 20, 12, 0}, {}, true); u.quad({260, 10, 40, 40}, rgba(1, 1, 1, 1), UiMode::RoundRect, 0, {20, 20, 0, 3}, {}, true);
        u.quad({310, 10, 64, 64}, rgba(1, 1, 0, 1), UiMode::Sdf, sdf); u.quad({10, 100, 100, 40}, rgba(1, 0, 0, 1), UiMode::Solid, 0, {}, {10, 100, 30, 40}); Shot s = shot(in, 2, "ui");
        check(close_to(s.at(30, 30), {51, 102, 153}, 1), "solid color comes out unchanged (%.0f %.0f %.0f)", s.at(30, 30).x, s.at(30, 30).y, s.at(30, 30).z); check(close_to(s.at(80, 30), {128, 128, 128}, 1), "half-transparent white over black is 128 (%.0f)", s.at(80, 30).x); check(close_to(s.at(130, 30), {100, 150, 200}, 1), "image, stored as is"); check(close_to(s.at(180, 30), {100, 150, 200}, 2), "image, stored as sRGB color");
        check(s.at(230, 30).x > 250 && s.at(212, 12).x < 40, "rounded box: middle filled, corner empty"); check(s.at(280, 30).x < 5 && s.at(261, 30).x > 250, "ring: middle empty, border filled"); check(s.at(342, 42).x > 250 && s.at(342, 42).z < 5 && s.at(312, 12).x < 5, "distance field shape"); check(s.at(25, 120).x > 250 && s.at(60, 120).x < 5, "clip rectangle");
        check(s.at(5, 5).x == 0 && s.at(200, 190).x == 0, "fade to black hides the scene"); in.post.fade_black = 0; }

    // --- plain scene, transparency, outline, gun ---
    in.ui = nullptr; d = {thing("*floor", {0, 0, 0}), thing("*ball", {-1.5f, 0, -1}, 0, {1.5f, 1.5f, 1.5f}), thing("*box", {1.5f, 0, -1}, .5f)}; in.draws = d; Light p; p.pos = {0, 3, 2}; p.intensity = 14; p.radius = 12; l = {p}; in.lights = l; Shot base = shot(in, 8, "plain"); GfxStats st = gfx_stats();
    check(base.mean() > 12 && base.mean() < 180, "a lit scene is neither black nor white (%.1f)", base.mean()); check(st.draws >= 3 && st.draws < 40 && st.tris > 1000, "numbers from the graphics card arrive (%u draws, %u triangles)", st.draws, st.tris);
    { Shot b = shot(in, 1, "plain2"); in.camera_cut = false; Shot c0, c1; for (int i = 0; i < 24; i++) gfx_render(in); img_read(R.final, 0, c0.px); c0.w = W; c0.h = H; gfx_render(in); img_read(R.final, 0, c1.px); c1.w = W; c1.h = H; check(c0.flicker(c1) < .3f, "a still picture is still (%.2f percent of it flickers, average change %.2f of 255)", c0.flicker(c1), c0.diff(c1)); if (!g_out.empty()) { std::vector<u8> e(c0.px); for (size_t i = 0; i < e.size(); i++) e[i] = i % 4 == 3 ? 255 : (u8)std::min(255, std::abs((int)c0.px[i] - (int)c1.px[i]) * 20); png_write((g_out + "/flicker.png").c_str(), e.data(), W, H, false); } }
    d.push_back(thing("*box", {0, 0, .5f}, 0, {1, 1, 1}, {1, 1, 1, .35f}, DRAW_BLEND)); in.draws = d; { Shot s = shot(in, 8, "blend"); f32 k = s.diff(base); check(k > .3f && k < 40, "a see-through object changes the picture a little (%.2f)", k); } d.pop_back();
    d[2].flags |= DRAW_OUTLINE; d[2].outline = {0, 1, 0}; in.draws = d; { Shot s = shot(in, 6, "outline"); int green = 0; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { vec3 c = s.at(x, y); green += c.y > 150 && c.y > c.x * 1.5f && c.y > c.z * 1.5f; } check(green > 60 && green < 6000, "outline is visible (%d green pixels)", green); } d[2].flags = 0;
    {   std::vector<DrawItem> wall = {thing("*box", {0, -1, 3.4f}, 0, {8, 6, 1})}; in.draws = wall; Shot a = shot(in, 6, "wall"); DrawItem g = thing("*box", {.12f, 1.3f, 3.4f}, 0, {.1f, .1f, .7f}, {.9f, .1f, .1f, 1}, DRAW_VIEWMODEL); wall.push_back(g); in.draws = wall; Shot b = shot(in, 6, "gun_in_wall"); vec3 c = b.mean(W / 2 + 40, H - 40, W / 2 + 60, H - 25); check(c.x > c.y * 1.3f && a.diff(b) > 1, "the gun is not cut off by a wall 10 cm away (%.0f %.0f %.0f)", c.x, c.y, c.z); }
    in.draws = d;

    // --- flashlight shadow ---
    {   std::vector<DrawItem> s2 = {thing("*floor", {0, 0, 0}), thing("*box", {0, 0, 0}, 0, {1, 1, 1})}; in.draws = s2; Light t; t.type = LightType::Spot; t.flags = LIGHT_SHADOW; t.pos = {0, 3, 3}; t.dir = normalize(vec3{0, -.62f, -1}); t.intensity = 80; t.radius = 20; t.cos_outer = std::cos(.75f); t.cos_inner = std::cos(.5f); l = {t}; in.lights = l; vec3 sky = in.group_light[0]; in.group_light[0] = sky * .1f;
        in.cam.pos = {0, 7, 1.5f}; in.cam.rot = quat_yaw_pitch_roll(0, -1.35f, 0); Shot on = shot(in, 8, "shadow"); l[0].flags = 0; Shot off = shot(in, 8, "no_shadow"); vec4 h = (perspective_vk(1.f, (f32)W / H, .05f) * view_from(in.cam.pos, in.cam.rot)) * vec4{0, 0, -1.4f, 1}; int x = (int)((h.x / h.w * .5f + .5f) * W), y = (int)((h.y / h.w * .5f + .5f) * H); f32 a = on.mean(x - 4, y - 3, x + 4, y + 3).x, b = off.mean(x - 4, y - 3, x + 4, y + 3).x;
        check(a < b * .6f && b > 25, "a box throws a shadow in the flashlight (%.0f in shadow, %.0f without)", a, b); in.group_light[0] = sky; l.clear(); in.lights = l; in.cam = Camera{}; in.cam.pos = {0, 1.6f, 4}; in.cam.fov_y = 1.f; }

    // --- a level: lamps by group, hidden parts, damaged and missing files ---
    in.draws = {}; check(!gfx_load_map("broken"), "a damaged map is refused"); check(!gfx_load_map("nowhere"), "a missing map is refused"); { Shot s = shot(in, 2, "no_map"); check(s.px.size() == (size_t)W * H * 4, "still drawing without a map"); }
    check(gfx_load_map("testroom"), "the test room loads"); in.group_light = {}; in.group_light[0] = {.02f, .02f, .02f}; in.group_light[1] = in.group_light[2] = {1, 1, 1}; in.cam.pos = {0, 1.8f, 3.5f}; Shot both = shot(in, 10, "room"); in.group_light[2] = {0, 0, 0}; Shot left = shot(in, 10, "room_left_only");
    {   vec3 a = both.mean(W * 3 / 4, H / 2, W - 10, H - 20), b = left.mean(W * 3 / 4, H / 2, W - 10, H - 20), c = left.mean(10, H / 2, W / 4, H - 20); check(b.y < a.y * .8f && b.y < c.y * .8f, "switching a light group off darkens its side only (right %.0f -> %.0f, left %.0f)", a.y, b.y, c.y); }
    in.group_light[1] = {0, 0, 0}; { Shot dark = shot(in, 10, "blackout"); check(dark.mean() < both.mean() * .45f, "blackout is dark (%.1f -> %.1f)", both.mean(), dark.mean()); } in.group_light[1] = in.group_light[2] = {1, 1, 1};
    { u32 hide[1] = {2}; in.hidden_instances = hide; Shot s = shot(in, 10, "room_hidden"); int red0 = 0, red1 = 0; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { vec3 a = both.at(x, y), b = s.at(x, y); red0 += a.x > 35 && a.x > a.y * 2.f; red1 += b.x > 35 && b.x > b.y * 2.f; } check(red0 > 150 && red1 < red0 / 6, "a hidden map part disappears (%d -> %d red pixels)", red0, red1); in.hidden_instances = {}; }
    {   Ui u; u.width = (f32)W; u.height = (f32)H; u.quad({0, 0, 120, (f32)H}, rgba(.5f, .5f, .5f, 1), UiMode::BlurBehind); in.ui = &u; Shot s = shot(in, 10, "blur_behind"); f32 rough0 = 0, rough1 = 0; for (int y = 60; y < H - 10; y++) for (int x = 4; x < 110; x++) { rough0 += std::fabs(both.at(x, y).x - both.at(x + 1, y).x); rough1 += std::fabs(s.at(x, y).x - s.at(x + 1, y).x); } vec3 a = both.mean(0, 0, 120, H), b = s.mean(0, 0, 120, H); check(rough1 < rough0 * .5f && b.x < a.x * .75f && b.x > a.x * .25f, "blurred glass panel (detail %.0f -> %.0f, brightness %.0f -> %.0f)", rough0, rough1, a.x, b.x); in.ui = nullptr; }

    // --- picture effects ---
    { in.post.flash = 1; Shot s = shot(in, 4, "flashbang"); check(s.mean() > 200, "flashbang is white (%.0f)", s.mean()); in.post.flash = 0; in.post.damage = 1; Shot q = shot(in, 6, "damage"); check(q.diff(both) > 1.5f, "damage is visible (%.1f)", q.diff(both)); in.post.damage = 0; in.post.low_health = 1; Shot r = shot(in, 6, "low_health"); check(r.diff(both) > 1.5f, "low health is visible (%.1f)", r.diff(both)); in.post.low_health = 0; in.post.blur = 1; Shot t = shot(in, 6, "menu_blur"); check(t.diff(both) > 1, "menu blur is visible (%.1f)", t.diff(both)); in.post = PostParams{}; in.post.exposure = 2; Shot e = shot(in, 10, "exposure2"); check(e.mean() > both.mean() * 1.15f, "exposure works (%.0f -> %.0f)", both.mean(), e.mean()); in.post = PostParams{}; }
    { in.weather.wetness = 1; in.weather.rain = 1; in.weather.fog = 2; in.weather.lightning = 1; Shot s = shot(in, 6, "wet"); check(s.diff(both) > .5f, "wet floor and haze change the picture (%.1f)", s.diff(both)); in.weather = Weather{}; in.weather.fog = 0; in.weather.wetness = 0; }

    // --- every setting, every size ---
    {   GfxSettings s = gfx_settings(), old = s; f32 lo = 255, hi = 0; for (int q = 0; q < 4; q++) for (f32 rs : {1.f, .6f}) { s.shadows = s.textures = s.effects = s.volumetrics = (u8)q; s.render_scale = rs; s.rt = q == 0 ? RtMode::Off : q == 1 ? RtMode::Medium : RtMode::High; s.vsync = q & 1; gfx_apply_settings(s); Shot k = shot(in, 6, strf("quality%d_%d", q, (int)(rs * 100)).c_str()); check(k.w == W && k.h == H, "quality %d at scale %.1f keeps the output size", q, rs); lo = std::min(lo, k.mean()); hi = std::max(hi, k.mean()); } check(hi < lo * 1.35f, "all quality levels are about equally bright (%.0f .. %.0f)", lo, hi); gfx_apply_settings(old); }
    for (auto [w, h] : {std::pair{640, 360}, {333, 777}, {64, 36}, {1000, 100}, {16, 16}, {0, 0}, {-5, 300}, {W, H}}) { gfx_resize(w, h); Shot s = shot(in, 2, "resize"); if (w >= 16 && h >= 16) check(s.w == w && s.h == h, "resized to %d x %d", w, h); }
    { Shot s = shot(in, 10, "room_again"); check(s.diff(both) < 1.5f, "after all that the room looks the same (%.2f)", s.diff(both)); }

    // --- nonsense input must not hurt ---
    {   f32 nan = std::nanf(""); std::vector<DrawItem> x(6000, thing("*box", {0, 0, -3}, 0, {.1f, .1f, .1f})); x[1].xform.m[3][0] = nan; x[2].mesh = 123456; x[3].bones = 99999; x[4].flags = ~0u; x[5].xform = mat_trs({0, 0, -2}, {}, {0, 0, 0}); x[6].tint = {nan, 1, 1, 1}; std::vector<Light> y(700, p); y[0].pos.x = nan; y[1].radius = -1; y[2].dir = {0, 0, 0}; y[2].type = LightType::Spot; y[2].flags = LIGHT_SHADOW; y[3].type = LightType::Spot; y[3].flags = LIGHT_SHADOW; y[3].cos_outer = -1; y[4].intensity = 1e12f; u32 hide[3] = {4000000000u, 1, 99};
        Ui u; u.quad({0, 0, 50, 50}, rgba(1, 1, 1, 1), UiMode::Image, 999999); u.quad({0, 0, 50, 50}, rgba(1, 1, 1, 1), (UiMode)77); u.cmds.push_back({5000, 6, 0, UiMode::Solid, {}}); u.quad({-1e9f, -1e9f, 2e9f, 2e9f}, rgba(0, 0, 0, .1f), UiMode::Solid, 0, {}, {-1e6f, -1e6f, 5e6f, 5e6f}); in.ui = &u; in.draws = x; in.lights = y; in.hidden_instances = hide; Shot s = shot(in, 4, "nonsense"); (void)s; check(true, "6000 objects, broken numbers and wrong ids survive"); in.ui = nullptr; in.draws = {}; in.lights = {}; in.hidden_instances = {}; }
    { Shot s = shot(in, 12, "recovered"); check(s.diff(both) < 1.5f, "one frame later everything is fine again (%.2f)", s.diff(both)); }
    { const f32 usual = [&] { in.cam.pos = {0, 1.8f, 9}; shot(in, 2, "elsewhere"); in.cam.pos = {0, 1.8f, 3.5f}; return shot(in, 12, "back_again").diff(both); }();      // two good pictures of the same room differ a little, too
      in.cam.pos = {std::nanf(""), 0, 0}; shot(in, 2, "nan_camera"); in.cam.pos = {0, 1.8f, 3.5f}; const f32 now = shot(in, 12, "nan_recovered").diff(both); check(now < usual + .25f, "a camera without a position does not poison later frames (%.2f, usual are %.2f)", now, usual); }
    { Decal q; for (int i = 0; i < 3000; i++) gfx_add_decal(q); gfx_clear_decals(); check(R.decals.empty(), "decal list"); }

    // --- baked light: the same irradiance has to look the same from a lightmap, from probes and from a lamp ---
    {   FrameInput b; b.cam.pos = {0, 1, 5}; b.cam.fov_y = .7f; b.weather.fog = 0; b.weather.wetness = 0; b.group_light[1] = {1, 0, 0}; b.group_light[6] = {0, 1, 0}; b.group_light[15] = {0, 0, 1}; R.debug = DBG_DIFFUSE;
        auto light_at = [&](const Shot& s, vec3 p) {        // irradiance, worked out from the picture
            vec4 h = (perspective_vk(b.cam.fov_y, (f32)W / H, .05f) * view_from(b.cam.pos, b.cam.rot)) * vec4{p.x, p.y, p.z, 1}; int x = (int)((h.x / h.w * .5f + .5f) * W), y = (int)((h.y / h.w * .5f + .5f) * H); vec3 c = s.mean(x - 3, y - 3, x + 4, y + 4);
            auto lin = [](f32 v) { v /= 255; return v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f); }; return vec3{lin(c.x), lin(c.y), lin(c.z)} * (PI / (.5f * gfx_stats().exposure)); };
        auto expect = [&](const Shot& s, const char* what, vec3 p, vec3 e) { vec3 g = light_at(s, p); check(std::fabs(g.x - e.x) < .09f && std::fabs(g.y - e.y) < .09f && std::fabs(g.z - e.z) < .06f, "%s: red %.2f green %.2f blue %.2f (should be %.2f %.2f %.2f)", what, g.x, g.y, g.z, e.x, e.y, e.z); };
        check(gfx_load_map("bake_ok") && R.map.baked, "a level with baked light loads"); Shot s = shot(b, 60, "baked");
        expect(s, "lightmap, lower left", {-2, .5f, 0}, {1, 0, 0}); expect(s, "lightmap, lower right", {-1, .5f, 0}, {0, 1, 0}); expect(s, "lightmap, upper left", {-2, 1.5f, 0}, {1, 0, .5f}); expect(s, "lightmap, upper right", {-1, 1.5f, 0}, {0, 1, .5f}); expect(s, "probes", {1.5f, 1, 0}, {1, half_dir_irradiance(), 0});
        check(gfx_load_map("bake_open") && R.map.baked, "a level with light on two sides loads"); s = shot(b, 60, "bake_open"); expect(s, "between two probes both count", {1.5f, 1, 0}, {.69f, .31f, 0});
        check(gfx_load_map("bake_wall") && R.map.baked, "the same with a wall between the probes"); s = shot(b, 60, "bake_wall"); expect(s, "light behind a wall stays behind it", {1.5f, 1, 0}, {1, 0, 0}); expect(s, "also right next to the wall", {.7f, 1, 0}, {1, 0, 0});
        check(gfx_load_map("bake_door") && R.map.baked, "the same with an opening under the wall"); s = shot(b, 60, "bake_door"); f32 low = light_at(s, {1.3f, .15f, 0}).x, was = low, jump = 0; for (f32 y = .25f; y < 1.9f; y += .1f) { const f32 v = light_at(s, {1.3f, y, 0}).x; jump = std::max(jump, std::fabs(v - was)); was = v; }
        check(was - low > .08f && jump < .04f, "next to a door the light changes gradually (%.2f below, %.2f above, at most %.3f in 10 cm)", low, was, jump);
        b.group_light = {}; Light far; far.pos = {0, 1, 30}; far.intensity = 900; far.radius = 1000; b.lights = {&far, 1}; s = shot(b, 60, "lamp"); expect(s, "the same card in the light of a lamp", {-1.5f, 1, 0}, {1, 1, 1}); b.lights = {}; for (vec3& g : b.group_light) g = {1, 1, 1};
        check(gfx_load_map("bake_old") && !R.map.baked, "baked light of an older map is not used"); check(shot(b, 10, "bake_old").mean() > 20, "and the quick light takes over"); check(gfx_load_map("bake_cut") && !R.map.baked, "a damaged light file is refused"); check(shot(b, 10, "bake_cut").mean() > 20, "and the quick light takes over"); R.debug = 0; }

    // --- a fence near and far: a quarter of it is wire, so it must always hide a quarter of what is behind it ---
    {   FrameInput b; b.cam.fov_y = .7f; b.weather.fog = 0; b.weather.wetness = 0; Light sun; sun.pos = {0, 1, 200}; sun.intensity = 40000 * 2; sun.radius = 5000; b.lights = {&sun, 1}; R.debug = DBG_DIFFUSE; gfx_load_map("");
        for (f32 away : {3.f, 12.f, 40.f, 90.f}) {
            b.cam.fov_y = away < 20 ? .7f : 5.f / away; b.cam.pos = {0, 1, away}; const f32 half = .8f / (away * std::tan(b.cam.fov_y * .5f)) * H * .5f; f32 lit[2]; int k = 0; if (away > 20) R.set.effects = 2;
            for (const char* m : {"bake_card", "wire_card"}) { DrawItem c = thing(m, {0, 0, 0}); b.draws = {&c, 1}; Shot s = shot(b, 70, strf("%s_%.0fm", m, away).c_str()); f64 sum = 0; int n = 0; for (int y = (int)(H / 2 - half); y < (int)(H / 2 + half); y++) for (int x0 = (int)(W / 2 - half); x0 < (int)(W / 2 + half); x0++, n++) { f32 q = s.at(x0, y).x / 255; sum += q <= .04045f ? q / 12.92f : std::pow((q + .055f) / 1.055f, 2.4f); } lit[k++] = (f32)(sum / std::max(n, 1)) / gfx_stats().exposure; }
            check(std::fabs(lit[1] / lit[0] - .25f) < .055f, "a wire fence at %.0f m covers %.0f percent (should be 25)", away, 100 * lit[1] / lit[0]); }
        R.debug = 0; }

    // --- wishes of the game: black spots, lamps that do not blind at arm's length, outlines that stay behind walls ---
    {   FrameInput b = in; b.group_light = {}; b.group_light[1] = b.group_light[2] = {1, 1, 1}; b.cam.pos = {0, 1.8f, 3.5f}; b.cam.rot = quat{}; b.cam.fov_y = 1.f; b.draws = {}; b.lights = {}; check(gfx_load_map("testroom"), "the test room loads again"); auto right = [&](const Shot& s) { return s.mean(W * 3 / 4, H / 2, W - 10, H - 20).y; }; auto left2 = [&](const Shot& s) { return s.mean(10, H / 2, W / 4, H - 20).y; };
        Shot lit = shot(b, 12, "spot_none"); const f32 e0 = gfx_stats().exposure; b.black_spots[3] = {4, -3, 9, 1}; Shot spot = shot(b, 12, "spot_right"); const f32 e1 = gfx_stats().exposure; check(right(spot) < right(lit) * .45f && left2(spot) > left2(lit) * .75f, "a black spot swallows the light of the store in one place only (right %.0f -> %.0f, left %.0f -> %.0f, exposure %.2f -> %.2f)", right(lit), right(spot), left2(lit), left2(spot), e0, e1);
        Light torch; torch.type = LightType::Spot; torch.pos = {1, 2, 3}; torch.dir = normalize(vec3{.3f, -.35f, -1}); torch.intensity = 60; torch.radius = 25; torch.cos_inner = .9f; torch.cos_outer = .75f; b.lights = {&torch, 1}; Shot t = shot(b, 12, "spot_torch"); check(right(t) > right(spot) * 2.f && right(t) > 25, "a torch shines in a black spot (%.0f -> %.0f)", right(spot), right(t));
        gfx_load_map(""); b = FrameInput{}; b.weather.fog = 0; b.weather.wetness = 0; b.cam.pos = {0, 1, 1.9f}; b.cam.fov_y = .7f; DrawItem c = thing("bake_card", {0, 0, 0}); b.draws = {&c, 1}; R.debug = DBG_DIFFUSE; f32 e[2][3]; const f32 at[3] = {2, 8, 30};
        for (int soft = 0; soft < 2; soft++) for (int k = 0; k < 3; k++) { Light q; q.pos = {0, 1, at[k]}; q.intensity = 4 * at[k] * at[k]; q.radius = 500; q.flags = soft ? LIGHT_SOFT_NEAR : 0; b.lights = {&q, 1}; Shot s = shot(b, 40, "soft_near"); f32 v = s.mean(W / 2 - 8, H / 2 - 8, W / 2 + 8, H / 2 + 8).x / 255; e[soft][k] = std::pow((v + .055f) / 1.055f, 2.4f) / gfx_stats().exposure / (at[k] * at[k]); }
        check(e[0][0] > e[0][1] * 11 && e[0][0] < e[0][1] * 21, "a plain lamp is sixteen times as strong at 2 m as at 8 m (%.1f)", e[0][0] / e[0][1]); check(e[1][0] < e[1][1] * 4 && e[1][0] > e[1][1] * .8f, "a lamp in a hand only %.1f times", e[1][0] / e[1][1]); check(e[1][2] > e[0][2] * .6f && e[1][2] < e[0][2] * 1.6f, "far away both are the same (%.2f)", e[1][2] / e[0][2]); R.debug = 0;
        b.cam.pos = {0, 1, 6}; b.cam.fov_y = 1.f; vec3 seen[2][2]; f32 eye = 0;              // a poster in a dark store, eyes wide open: once in a plain lamp, once in a lamp in the hand that sends the same light
        for (int ink = 0; ink < 2; ink++) for (int soft = 0; soft < 2; soft++) { DrawItem q = thing(ink ? "ink_card" : "paper_card", {0, .3f, 0}, 0, {.7f, .7f, .7f}); b.draws = {&q, 1}; Light t; t.pos = {.17f, .85f, 5.9f}; t.radius = 60; t.source_radius = .025f; t.intensity = soft ? 1300.f : 1300.f * 1.28f / (34.f + 130.f) * 34.f; t.flags = soft ? LIGHT_SOFT_NEAR : 0; b.lights = {&t, 1}; Shot p = shot(b, 50, strf("poster_%d%d", ink, soft).c_str()); seen[ink][soft] = p.mean(W / 2 - 8, H / 2 - 8, W / 2 + 8, H / 2 + 8); eye = gfx_stats().exposure; }
        check(eye > 3 && seen[0][1].y < seen[0][0].y - 12 && seen[0][1].y > 170, "in a blackout a lamp in the hand levels off before paper turns glaring white (%.0f instead of %.0f, exposure %.1f)", seen[0][1].y, seen[0][0].y, eye);
        check(seen[1][1].x - seen[1][1].y > 28 && seen[1][0].x - seen[1][0].y < 20, "red ink stays red in it, even where the poster mirrors the lamp (red minus green %.0f instead of %.0f)", seen[1][1].x - seen[1][1].y, seen[1][0].x - seen[1][0].y);
        std::vector<DrawItem> o = {thing("*floor", {0, 0, 0}), thing("*ball", {0, .5f, -3}, 0, {1, 1, 1}, {.5f, .5f, .5f, 1}, DRAW_OUTLINE), thing("*box", {0, 0, -1}, 0, {3, 3, .2f}, {.5f, .5f, .5f, 1})}; o[1].outline = {0, 1, 0}; b = FrameInput{}; b.group_light[0] = {.4f, .4f, .4f}; b.cam.pos = {0, 1, 4}; b.weather.fog = 0; b.weather.wetness = 0; b.draws = o;
        auto green = [&](const char* name) {                // how much green the outline adds to the picture
            f64 n = 0; for (int with = 0; with < 2; with++) { const u32 keep = o[1].flags; if (!with) o[1].flags = 0; Shot s = shot(b, 8, name); o[1].flags = keep; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { vec3 q = s.at(x, y); n += (with ? 1 : -1) * std::max(0.f, q.y - std::max(q.x, q.z)); } }
            return (f32)(n / 255); };
        const f32 through = green("outline_wall"); o[1].flags |= DRAW_OUTLINE_SEEN; const f32 hidden = green("outline_wall_seen"); std::swap(o[1].xform, o[2].xform); std::swap(o[1].prev_xform, o[2].prev_xform); o[1].xform = o[1].prev_xform = mat_trs({0, .5f, 1}, {}, {1, 1, 1}); const f32 front = green("outline_front_seen"); o[1].outline_strength = .3f; const f32 weak = green("outline_weak");
        check(through > 20 && hidden < through * .1f, "an outline shines through a wall, unless it may not (%.0f, %.0f)", through, hidden); check(front > 60 && weak < front * .6f && weak > front * .1f, "in front of the wall it is there, weaker if asked for (%.0f, %.0f)", front, weak); in.draws = {}; }

    // --- stop and start again ---
    u32 bad = gpu.validation_errors; gfx_load_map(""); gfx_shutdown(); gfx_shutdown(); check(gfx_init(gi) && gfx_load_assets() && gfx_load_assets() && gfx_load_map("testroom"), "second start in the same program, assets loaded twice"); { Shot s = shot(in, 10, "second_start"); check(s.diff(both) < 1.5f, "same picture after a restart (%.2f)", s.diff(both)); }
    // --- a card that is much too small, or full of other people's things: smaller textures first, then system memory, never the end of the game ---
    bool other_memory = false; for (u32 i = 0; i < gpu.mem.memoryTypeCount; i++) other_memory |= !(gpu.mem.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    if (other_memory) for (int mb : {1000, 120}) {      // 1000: enough for smaller textures. 120: not even enough for the models
        bad += gpu.validation_errors; gfx_shutdown(); setenv("BF_VRAM_MB", strf("%d", mb).c_str(), 1); const bool up = gfx_init(gi) && gfx_load_assets() && gfx_load_map("testroom"); unsetenv("BF_VRAM_MB"); check(up, "starts with %d MB of video memory", mb); if (!up) break;
        Shot s = shot(in, 10, strf("small_card_%d", mb).c_str()); GfxStats g = gfx_stats(); const u64 out = gpu_memory_spilled(); check(s.diff(both) < 2.5f, "and draws the same picture (%.2f)", s.diff(both)); check(g.vram_used <= (u64)mb << 20 && R.tex_less > 0 && (mb > 500 ? out == 0 : out > 0), "uses %.0f MB of it, textures %u steps smaller, %.0f MB in system memory", (f64)g.vram_used / 1048576., R.tex_less, (f64)out / 1048576.);
        GfxSettings b = gfx_settings(), a = b; a.render_scale = .7f; a.shadows = a.shadows >= 2 ? 1 : 2; gfx_apply_settings(a); gfx_render(in); gfx_apply_settings(b); Shot t = shot(in, 10, "small_card_again"); check(t.diff(both) < 2.5f, "changed settings and back work, too (%.2f)", t.diff(both)); }
    bad += gpu.validation_errors; gfx_shutdown(); jobs_shutdown(); std::error_code ec; std::filesystem::remove(pak, ec); if (validation) check(bad == 0, "no complaints from the validation layer (%u)", bad);
    std::printf("%d checks, %d failed\n", g_count, g_bad); return g_bad ? 1 : 0;
}
