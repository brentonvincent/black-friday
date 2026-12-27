// Changing the map: what another map does not need leaves the card, numbers of models and images stay what they were, and the store looks the same afterwards, pixel for pixel. Draws without a window.
#include "gfx/internal.h"
#include <cstdlib>
using namespace bf;
static int g_checks = 0, g_failed = 0;
static bool check(bool ok, const std::string& what) { g_checks++; g_failed += !ok; std::printf("  %s   %s\n", ok ? "ok  " : "FAILED", what.c_str()); return ok; }
static u64 used() { u64 u = 0, b = 0; gpu_memory_stats(u, b); return (u - std::min(u, gpu_memory_gaps())) >> 20; }      // without the free places inside our own blocks
static std::vector<u8> picture(const char* camera) {
    R.frame = 0; FrameInput in; in.time = 10; in.cam.fov_y = .96f; in.cam.pos = {0, 1.7f, 0}; for (const MapMarker& m : R.map.file.markers) if (!std::strcmp(m.kind, "camera") && !std::strcmp(m.name, camera)) { in.cam.pos = {m.pos[0], m.pos[1], m.pos[2]}; in.cam.rot = quat_yaw_pitch_roll(m.yaw, m.a, 0); }
    for (int g = 0; g < LIGHT_GROUPS; g++) in.group_light[(size_t)g] = R.map.group_known[g] ? R.map.group_color[g] : vec3{1, 1, 1};
    DrawItem gun; gun.mesh = gfx_mesh("wpn_rifle"); gun.flags = DRAW_VIEWMODEL; gun.key = 900; gun.xform = gun.prev_xform = mat_trs(in.cam.pos + rotate(in.cam.rot, {.14f, -.13f, -.34f}), in.cam.rot, {1, 1, 1}); in.draws = {&gun, 1};
    for (int f = 0; f < 40; f++) { in.camera_cut = f < 16; gfx_render(in); in.time += 1. / 60.; } std::vector<u8> px; img_read(R.final, 0, px); return px;
}
static f64 mean(const std::vector<u8>& px) { u64 s = 0; for (size_t i = 0; i < px.size(); i++) if (i % 4 != 3) s += px[i]; return px.empty() ? 0 : (f64)s / (f64)(px.size() / 4 * 3); }
int main() {
    const char* root = std::getenv("BF_ROOT"); if (!vfs_init(root ? (std::string(root) + "/data").c_str() : BF_DEV_DATA_DIR, nullptr)) return 1;
    if (!vfs_exists("map/carrier.bfmap")) { std::puts("there is no second map yet: nothing to test"); return 0; }
    jobs_init(0); GfxInit gi; gi.headless = true; gi.width = 960; gi.height = 540; gi.validation = std::getenv("BF_VALIDATION") != nullptr; gi.settings.film_grain = false; if (!gfx_init(gi) || !gfx_load_assets()) { std::puts("the renderer did not start"); jobs_shutdown(); return 1; }
    auto few = [](size_t n, int most) { return n < 500 && most < 16; };      // of two million. Where two surfaces lie in the same place, the card draws now this one, now that one first; a wrong image or lamp changes thousands
    auto differ = [](const std::vector<u8>& a, const std::vector<u8>& b, int& most) { size_t n = 0; most = 0; for (size_t i = 0; i < a.size() && i < b.size(); i++) if (const int d = std::abs((int)a[i] - (int)b[i])) { n++; most = std::max(most, d); } return a.size() == b.size() ? n : a.size(); }; int most = 0;
    check(gfx_load_map("store") && R.asset_map == "store", "the store loads"); picture("hero"); gfx_load_map("store"); const std::vector<u8> first = picture("hero"); const u64 store = used();
    { gfx_load_map("store"); const std::vector<u8> twice = picture("hero"); const size_t n = differ(first, twice, most); check(few(n, most), strf("loading the same map again changes nothing (%zu numbers differ, by %d at most)", n, most)); }
    std::vector<std::string> names; for (const MeshRec& m : R.meshes) names.push_back(m.info.name); std::unordered_map<std::string, u32> mats = R.mat_by_name; const TexId icon = gfx_texture("ui/icon_ar"); std::unordered_map<std::string, u32> slot; for (const TextureRec& t : R.textures) if (t.img) slot[t.name] = t.img.tex;
    size_t foreign = 0; for (const std::string& n : R.map.file.meshes) if (const u32 i = R.mesh_by_name.count(n) ? R.mesh_by_name[n] : 0; !i || R.meshes[i].lods.empty()) foreign++; check(!foreign, "every model of the store is there");
    check(R.meshes[gfx_mesh("car_sedan")].lods.size() && R.meshes[gfx_mesh("car_lift")].lods.size(), "the cars of the store belong to the store");
    for (int round = 0; round < 2; round++) {
        f64 t0 = time_now(); int calls = 0; f32 last = 0; bool forward = true, up = gfx_load_map("carrier", [&](f32 p, const char*) { calls++; forward &= p >= last - 1e-3f; last = p; }); check(up && R.asset_map == "carrier", strf("the carrier takes its place (%.1f s)", time_now() - t0)); check(calls > 5 && forward, "the loading screen hears about it");
        const u64 now = used(); check(now + 400 < store, strf("what only the store needs has left the card (%llu MB, before %llu)", (unsigned long long)now, (unsigned long long)store));
        size_t moved = 0; for (size_t i = 0; i < R.meshes.size() && i < names.size(); i++) moved += names[i] != R.meshes[i].info.name; check(!moved && names.size() == R.meshes.size() && mats == R.mat_by_name, "numbers of models and materials stay"); check(gfx_texture("ui/icon_ar") == icon, "so do those of images");
        size_t gone = 0; for (const std::string& n : R.map.file.meshes) if (const u32 i = R.mesh_by_name.count(n) ? R.mesh_by_name[n] : 0; !i || R.meshes[i].lods.empty()) gone++; check(!gone, "every model of the carrier is there");
        for (const char* n : {"wpn_rifle", "wpn_rifle_world", "att_holo", "eq_frag", "chr_dog", "fit_player_1", "fp_arms", "veh_tank_hull", "veh_gunheli", "drone", "glass_shards", "fx_shell_rifle", "claw_machine_burst"}) if (gfx_mesh_info(gfx_mesh(n)).tris == 0) check(false, std::string(n) + " belongs to every map");
        check(R.meshes[R.mesh_by_name["shelf_gondola"]].lods.empty() || !R.mesh_by_name.count("shelf_gondola"), "a shelf of the store is not there"); const std::vector<u8> px = picture("start"); check(mean(px) > 4 && mean(px) < 230, strf("a picture of the carrier (brightness %.0f)", mean(px))); if (const char* o = std::getenv("BF_OUT")) { gfx_save_png(strf("%s/carrier_%d.png", o, round).c_str()); if (!round) std::puts(gfx_memory_list(40).c_str()); }
        t0 = time_now(); up = gfx_load_map("store"); check(up && R.asset_map == "store", strf("back to the store (%.1f s)", time_now() - t0)); size_t other = 0; for (const TextureRec& t : R.textures) if (auto it = slot.find(t.name); t.img && it != slot.end() && it->second != t.img.tex) other++; check(!other, "its images have the numbers they had");
        const std::vector<u8> again = picture("hero"); const size_t n = differ(first, again, most); check(few(n, most), strf("the store looks as before (%zu numbers differ, by %d at most)", n, most)); if (const char* o = std::getenv("BF_OUT")) gfx_save_png(strf("%s/store_%d.png", o, round).c_str());
        const u64 back = used(); check(back <= store + 24, strf("and takes as much as before (%llu MB, %llu)", (unsigned long long)back, (unsigned long long)store));
    }
    const u32 bad = gpu.validation_errors; gfx_shutdown(); jobs_shutdown(); if (bad) check(false, strf("%u complaints from the validation layer", bad)); std::printf("%d checks, %d failed\n", g_checks, g_failed); return g_failed ? 1 : 0;
}
