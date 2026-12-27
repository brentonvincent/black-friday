// The memory of the graphics card is taken by other programs when the game starts, and free again later: small textures first, then the full ones come back while the game goes on.
//   test_gfx_memory [--validation] [--out folder]       draws with the real data, without a window. About half a minute, also with the processor's own driver.
#include "gfx/internal.h"
#include <cstdarg>
#include <cstdlib>
#include <map>
using namespace bf;
static int g_bad = 0, g_count = 0; static std::string g_out;
static void check(bool ok, const char* f, ...) { char b[400]; va_list a; va_start(a, f); std::vsnprintf(b, sizeof b, f, a); va_end(a); g_count++; if (!ok) g_bad++; std::printf("%s %s\n", ok ? "  ok  " : "FAILED", b); std::fflush(stdout); }
static std::vector<u8> shot(FrameInput& in, const char* name, int frames = 10) { gpu_wait_idle(); R.frame = 64; in.time = 0; in.camera_cut = true; /* the same tiny camera shifts and grain every time */ for (int i = 0; i < frames; i++) { gfx_render(in); in.camera_cut = false; } std::vector<u8> px; img_read(R.final, 0, px); if (!g_out.empty()) gfx_save_png((g_out + "/" + name + ".png").c_str()); return px; }
// Mean difference in steps of 255, times 100. Two steps are nothing: the brightness of the picture settles a little differently every time.
static f64 diff(const std::vector<u8>& a, const std::vector<u8>& b) { if (a.size() != b.size() || a.empty()) return 1e4; f64 s = 0; for (size_t i = 0; i < a.size(); i++) if (i % 4 != 3) s += std::max(0, std::abs((int)a[i] - (int)b[i]) - 2); return 100 * s / ((f64)a.size() * .75); }
static std::map<std::string, std::pair<u32, u32>> sizes() { std::map<std::string, std::pair<u32, u32>> m; for (auto& t : R.textures) if (t.img && !t.name.empty()) m[t.name] = {t.img.w, t.img.h_}; return m; }
static void scene(FrameInput& in, std::vector<DrawItem>& d, std::vector<Light>& l) {      // things with large textures, close to the camera
    in = FrameInput{}; d.clear(); l.clear(); u32 k = 1; auto put = [&](const char* m, vec3 p, f32 yaw) { DrawItem i; i.mesh = gfx_mesh(m); i.xform = i.prev_xform = mat_trs(p, quat_yaw(yaw), {1, 1, 1}); i.key = k++; d.push_back(i); };
    put("*floor", {0, 0, 0}, 0); put("car_sedan", {-1.6f, 0, -2.6f}, .7f); put("wpn_rifle_world", {.35f, 1.35f, 1.2f}, 1.5f); put("wpn_shotgun_world", {.35f, 1.15f, 1.2f}, 1.5f); put("shield_riot", {1.5f, .9f, -.6f}, .2f); put("*box", {2.6f, 0, -2.4f}, .4f);
    Light p; p.pos = {0, 3, 2}; p.intensity = 14; p.radius = 12; l.push_back(p); in.draws = d; in.lights = l; in.group_light[0] = {.4f, .45f, .5f}; in.cam.pos = {0, 1.5f, 2.6f}; in.cam.fov_y = 1.f; in.weather.fog = 0; in.weather.wetness = 0;
}
int main(int argc, char** argv) {
    bool validation = false; for (int i = 1; i < argc; i++) { std::string a = argv[i]; if (a == "--validation") validation = true; else if (a == "--out" && i + 1 < argc) g_out = argv[++i]; }
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(0); GfxInit gi; gi.headless = true; gi.width = 640; gi.height = 360; gi.validation = validation; gi.settings.film_grain = false; gi.settings.textures = 2; gi.settings.rt = RtMode::Off; FrameInput in; std::vector<DrawItem> d; std::vector<Light> l; u32 bad = 0;
    if (!gfx_init(gi) || !gfx_load_assets()) { std::puts("the renderer did not start"); jobs_shutdown(); return 1; }
    scene(in, d, l); const std::vector<u8> full = shot(in, "full"); const u64 need = gfx_stats().vram_used; const auto want = sizes(); check(!R.tex_less && !gfx_sharpen(), "a card with room has full textures (%.0f MB in use) and nothing to do", (f64)need / 1048576.); bad += gpu.validation_errors; gfx_shutdown();
    bool other = false; for (u32 i = 0; i < gpu.mem.memoryTypeCount; i++) other |= !(gpu.mem.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);

    // --- others hold most of the card while the game starts ---
    setenv("BF_VRAM_MB", "1100", 1); const bool up = gfx_init(gi) && gfx_load_assets(); unsetenv("BF_VRAM_MB"); check(up, "starts on a full card"); if (!up) return 1;
    scene(in, d, l); const std::vector<u8> small = shot(in, "small"); const u32 less = R.tex_less; const u64 had = gfx_stats().vram_used; check(less > 0 && !gpu_memory_spilled(), "with textures %u steps smaller, %.0f MB in use", less, (f64)had / 1048576.);
    check(!gfx_sharpen() && R.tex_less == less, "while the card is full they stay small"); int n = 0; f64 worst = 0, all = 0;
    auto come = [&](int most) { sleep_seconds(2.1); n = 0; worst = all = 0; for (; n < most; n++) { f64 t = time_now(); if (!gfx_sharpen()) break; t = time_now() - t; worst = std::max(worst, t); all += t; if (n % 12 == 0) gfx_render(in); } };

    // --- a little room: one step up, and what the rest of the game may still need stays free ---
    u64 step = 0; for (u64 mb = 1200; mb < 6000 && !step; mb += 200) { gpu.vram_limit = mb << 20; sleep_seconds(2.01); if (gfx_sharpen()) step = mb; } come(4000); const u32 half = R.tex_less; const u64 mid = gfx_stats().vram_used;
    check(step && half < less, "at %llu MB they grow by %u, in %d pictures", (unsigned long long)step, less - half, n); check(mid + (500ull << 20) < step << 20, "and %.0f MB stay free", (f64)((step << 20) - mid) / 1048576.);

    // --- all of it is free ---
    gpu.vram_limit = need + (700ull << 20); come(4000); const std::vector<u8> back = shot(in, "back");
    check(R.tex_less == 0 && !gpu_memory_spilled(), "with everything free they are full again: %d pictures, %.2f s of work, the longest %.0f ms", n, all, worst * 1e3); check(gfx_stats().vram_used <= need + (160ull << 20), "in hardly more memory than on an empty card (%.0f and %.0f MB)", (f64)gfx_stats().vram_used / 1048576., (f64)need / 1048576.);
    { size_t off = 0; std::string first; for (auto& [name, wh] : sizes()) if (auto it = want.find(name); it == want.end() || it->second != wh) { if (!off++) first = strf("%s is %u x %u instead of %u x %u", name.c_str(), wh.first, wh.second, it == want.end() ? 0 : it->second.first, it == want.end() ? 0 : it->second.second); } check(!off && want.size() > 300, "every one of the %zu textures has its full size again (%zu do not: %s)", want.size(), off, first.c_str()); }
    check(diff(small, full) > 2 && diff(back, full) < diff(small, full) * .2, "the picture is the one of an empty card (off by %.2f, with small textures %.2f)", diff(back, full), diff(small, full)); check(!gfx_sharpen(), "then there is nothing more to do"); bad += gpu.validation_errors;

    // --- somebody takes the memory while they are coming back ---
    if (other) {
        gfx_shutdown(); setenv("BF_VRAM_MB", "1100", 1); const bool again = gfx_init(gi) && gfx_load_assets(); unsetenv("BF_VRAM_MB"); check(again, "starts on a full card again"); if (!again) return 1;
        scene(in, d, l); shot(in, "small_2", 2); gpu.vram_limit = need + (700ull << 20); come(12); const u32 was = R.tex_less; gpu.vram_limit = gfx_stats().vram_used + (8ull << 20); int k = 0; while (k < 4000 && gfx_sharpen()) k++;
        check(k < 4000 && R.tex_less == was + 1, "memory runs out on the way: it stops after %d more pictures", k); const std::vector<u8> s = shot(in, "stopped"); check(diff(s, full) <= diff(small, full) * 1.5, "and the picture is whole (off by %.2f)", diff(s, full)); bad += gpu.validation_errors;
    }

    // --- images that rest: guns and machines come in small, only what is large in the picture gets its full ones (here read by a thread, as in a window) ---
    {
        gfx_shutdown(); if (!(gfx_init(gi) && gfx_load_assets())) { check(false, "starts again"); return 1; }
        R.rest_by_thread = true; auto resting = [](const std::string& n) { for (const char* p : {"wpn_", "att_", "eq_", "gunheli_", "tank_", "sentry_", "heli_", "robodog_", "dog_"}) if (n.starts_with(p)) return true; return false; };
        auto large = [](const std::string& group) { u32 b = 0; for (auto& t : R.textures) if (t.img && t.name.starts_with(group + "_")) b = std::max(b, std::max(t.img.w, t.img.h_)); return b; };
        auto awake = [&] { u64 b = 0; for (auto& t : R.textures) if (t.img && resting(t.name) && std::max(t.img.w, t.img.h_) > 512) b += (u64)t.img.w * t.img.h_ * 4 / 3; return b; };
        size_t many = 0, not_small = 0; for (auto& t : R.textures) if (t.img && resting(t.name)) { many++; not_small += std::max(t.img.w, t.img.h_) > 512; } const u64 start = gfx_stats().vram_used;
        check(many > 40 && !not_small, "%zu images of guns and machines rest after loading (%zu do not), %.0f MB in use", many, not_small, (f64)start / 1048576.);
        std::vector<std::pair<std::string, u32>> guns; for (auto& [name, id] : R.mesh_by_name) if (name.starts_with("wpn_") && name.ends_with("_world")) { const std::string g = name.substr(0, name.size() - 6); if (R.tex_by_name.count(g + "_a") && R.tex_by_name[g + "_a"] && R.textures[R.tex_by_name[g + "_a"]].size.x > 1024) guns.push_back({g, id}); } std::sort(guns.begin(), guns.end());
        scene(in, d, l); auto show = [&](u32 mesh, f32 away) { DrawItem i; i.mesh = mesh; i.xform = i.prev_xform = mat_trs(in.cam.pos + vec3{0, 0, -away}, quat_yaw(1.4f), {1, 1, 1}); i.key = 99; d.resize(1); d.push_back(i); in.draws = d; };
        f64 normal = 0, worst = 0; auto picture = [&] { const f64 t = time_now(); gfx_render(in); in.camera_cut = false; const f64 took = time_now() - t; sleep_seconds(.002); return took; };
        show(guns[0].second, 14); for (int i = 0; i < 40; i++) { const f64 t = picture(); if (i > 20) normal = std::max(normal, t); } check(large(guns[0].first) <= 512, "a gun 14 m away keeps its small images");
        { d.back().flags = DRAW_VIEWMODEL; in.draws = d; int k = 0; for (; k < 400 && large(guns[0].first) <= 512; k++) picture(); check(k > 0 && k < 400, "in somebody's own hands it gets them however small it is drawn (after %d pictures)", k); }
        auto wake = [&](const std::pair<std::string, u32>& g) { show(g.second, .3f); int k = 0; for (; k < 400 && large(g.first) <= 512; k++) worst = std::max(worst, picture()); return k; };
        const int first = wake(guns[1]); check(first > 0 && first < 400, "in front of the camera a gun gets its full ones after %d pictures (%u pixels)", first, large(guns[1].first));
        for (auto& g : guns) wake(g); size_t now = 0; for (auto& g : guns) now += large(g.first) > 512; const u64 held = awake();
        check(now >= 8 && held <= (245ull << 20), "%zu of %zu guns shown within seconds have their full images, together %.0f MB; the longest picture %.1f ms (usual %.1f)", now, guns.size(), (f64)held / 1048576., worst * 1e3, normal * 1e3);
        check(gfx_stats().vram_used <= start + (340ull << 20), "%.0f MB in use, %.0f more than after loading (in blocks of 64)", (f64)gfx_stats().vram_used / 1048576., ((f64)gfx_stats().vram_used - (f64)start) / 1048576.);
        if (now < guns.size()) { sleep_seconds(8.1); int late = 0; for (auto& g : guns) if (large(g.first) <= 512 && late < 3) { wake(g); late += large(g.first) > 512; } check(late == 3 && awake() <= (245ull << 20), "later the others get theirs (%d of 3) and older ones become small again: %.0f MB", late, (f64)awake() / 1048576.); }
        show(guns[0].second, .8f); const std::vector<u8> by_thread = shot(in, "rest_thread", 60); R.rest_by_thread = false; const std::vector<u8> at_once = shot(in, "rest_at_once", 60); check(diff(by_thread, at_once) < .3, "the picture is the one without a thread (off by %.2f)", diff(by_thread, at_once)); R.rest_by_thread = true;
        GfxSettings q = gi.settings; for (int i = 0; i < 6; i++) { show(guns[(size_t)i % guns.size()].second, .8f); picture(); q.textures = i % 3; gfx_apply_settings(q); picture(); } q.textures = 1; gfx_apply_settings(q); u32 big = 0; for (auto& t : R.textures) if (t.img && resting(t.name)) big = std::max(big, std::max(t.img.w, t.img.h_)); check(big <= 1024, "changing the quality while the thread reads: no image of a gun is larger than %u at medium", big);
        q.textures = 2; gfx_apply_settings(q); for (auto& g : guns) if (large(g.first) <= 512) { show(g.second, .8f); picture(); break; }      // and out, with the thread at work
        bad += gpu.validation_errors;
    }
    // --- a crowd: more vertices than there is room for. Nobody may be missing, the farthest get simpler ---
    {
        R.rest_by_thread = false; const u32 suit = gfx_mesh("fit_juggernaut_a"), body = gfx_mesh("chr_base_heavy"); const MeshRec &a = R.meshes[suit], &b = R.meshes[body]; std::vector<mat4> bones((size_t)std::max({a.bones, b.bones, R.meshes[gfx_mesh("fit_riot_a")].bones, R.meshes[gfx_mesh("chr_base_tac")].bones}), mat_trs({0, 0, 0}, quat{}, {1, 1, 1})); check(a.info.skinned && b.info.skinned && !bones.empty(), "the largest suit and its body bend");
        auto crowd = [&](int n) { scene(in, d, l); d.resize(1); for (int i = 0; i < n; i++) for (const u32 m : {i % 5 ? gfx_mesh("chr_base_tac") : body, i % 5 && n > 6 ? gfx_mesh("fit_riot_a") : suit}) { DrawItem q; q.mesh = m; q.bones = q.prev_bones = 0; q.xform = q.prev_xform = mat_trs({((f32)(i % 6) - 2.5f) * .9f, 0, -1.2f - (f32)(i / 6) * .8f}, quat_yaw(PI), {1, 1, 1}); q.key = 100 + (u32)d.size(); d.push_back(q); } in.draws = d; in.bones = in.prev_bones = bones; };
        crowd(6); shot(in, "crowd_6"); check(R.bodies == 12 && !R.bodies_simpler, "six of them: %u parts, %u simpler", R.bodies, R.bodies_simpler); const u32 fine = a.lods[0].vertex_count + b.lods[0].vertex_count;
        for (const int n : {24, 48, 90}) { crowd(n); in.cam.fov_y = n == 48 ? .2f : 1.f; const std::vector<u8> all = shot(in, n == 24 ? "crowd_24" : n == 48 ? "crowd_48_scope" : "crowd_90"); const u32 seen = R.bodies, less = R.bodies_simpler; check(seen == (u32)n * 2 || (n == 48 && seen > 0), "%d people up close (every fifth of them would need %u vertices at full detail): %u parts in the picture, %u steps simpler", n, fine, seen, less); if (n == 90) check(less > 0, "and that needed simpler ones"); (void)all; }
        bool out = false; for (const auto& w : R.complained) out |= w.first.find("too many animated") != std::string::npos; check(!out, "nobody was left out"); bad += gpu.validation_errors;
    }
    gfx_shutdown(); jobs_shutdown(); if (validation) check(bad == 0, "no complaints from the validation layer (%u)", bad); std::printf("%d checks, %d failed\n", g_count, g_bad); return g_bad ? 1 : 0;
}
