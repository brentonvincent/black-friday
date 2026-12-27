// Runs the renderer through its window code without showing anything: SDL's "offscreen" driver keeps the window in memory, and what is presented to it goes nowhere.
// The driver is also made to "fail" on purpose, to see that lost windows, timeouts and endless complaints are survived.      test_gfx_window [--validation]
// NVIDIA's driver cannot present to such a window, so on most machines the picture is drawn by the processor; that is why everything here is tiny. Takes one to three minutes.
#include "gfx/internal.h"
#include <SDL3/SDL.h>
#include <cstdarg>
#include <sys/wait.h>
namespace bf { extern void* g_window; }
using namespace bf;
static int g_bad = 0, g_count = 0;
static void check(bool ok, const char* f, ...) { char b[400]; va_list a; va_start(a, f); std::vsnprintf(b, sizeof b, f, a); va_end(a); g_count++; if (!ok) g_bad++; std::printf("%s %s\n", ok ? "  ok  " : "FAILED", b); std::fflush(stdout); }

// Every call into the window system goes through the table `vk`, so a test can stand in between: it counts, and it returns the error it was told to.
static VkFns real; static int g_shown = 0, g_built = 0, g_surfaces = 0; struct Fault { VkResult r = VK_SUCCESS; int times = 0; bool take(VkResult& out) { if (!times) return false; times--; out = r; return true; } }; static Fault g_acquire, g_present, g_caps;
static VkResult VKAPI_PTR fake_acquire(VkDevice d, VkSwapchainKHR s, uint64_t t, VkSemaphore a, VkFence f, uint32_t* i) { VkResult r; bool hit = g_acquire.take(r); if (hit && r != VK_SUBOPTIMAL_KHR) return r; VkResult q = real.AcquireNextImageKHR(d, s, t, a, f, i); return hit && q == VK_SUCCESS ? r : q; }
static VkResult VKAPI_PTR fake_present(VkQueue q, const VkPresentInfoKHR* p) { VkResult r = real.QueuePresentKHR(q, p), f; g_shown++; return g_present.take(f) ? f : r; }
static VkResult VKAPI_PTR fake_caps(VkPhysicalDevice d, VkSurfaceKHR s, VkSurfaceCapabilitiesKHR* c) { VkResult r; return g_caps.take(r) ? r : real.GetPhysicalDeviceSurfaceCapabilitiesKHR(d, s, c); }
static VkResult VKAPI_PTR fake_create(VkDevice d, const VkSwapchainCreateInfoKHR* c, const VkAllocationCallbacks* a, VkSwapchainKHR* o) { g_built++; return real.CreateSwapchainKHR(d, c, a, o); }
static void VKAPI_PTR fake_destroy_surface(VkInstance i, VkSurfaceKHR s, const VkAllocationCallbacks* a) { g_surfaces++; real.DestroySurfaceKHR(i, s, a); }
static void stand_between() { real = vk; vk.AcquireNextImageKHR = fake_acquire; vk.QueuePresentKHR = fake_present; vk.GetPhysicalDeviceSurfaceCapabilitiesKHR = fake_caps; vk.CreateSwapchainKHR = fake_create; vk.DestroySurfaceKHR = fake_destroy_surface; }

static DrawItem thing(const char* mesh, vec3 p, vec3 s) { DrawItem d; d.mesh = gfx_mesh(mesh); d.xform = d.prev_xform = mat_trs(p, {}, s); static u32 k = 1; d.key = k++; return d; }
struct Run { int shown, built; f32 mean; f64 seconds; };
static Run play(FrameInput& in, int frames) {               // draws frames and says how many reached the window, how often the swapchain was built and how bright the picture is
    int s = g_shown, b = g_built; f64 t = time_now(); for (int i = 0; i < frames; i++) { SDL_PumpEvents(); in.time += in.dt; gfx_render(in); } t = time_now() - t;
    std::vector<u8> px; f64 m = 0; if (img_read(R.final, 0, px)) for (size_t i = 0; i < px.size(); i += 4) m += px[i] + px[i + 1] + px[i + 2]; return {g_shown - s, g_built - b, (f32)(m / std::max<f64>(1, (f64)px.size() * .75)), t};
}
// A card that never answers again. The program has to end by itself and say in which pass it stopped, so this runs in a second copy of the test ("--hang").
static VkResult VKAPI_PTR never_done(VkDevice, const VkSemaphoreWaitInfo*, uint64_t) { return VK_TIMEOUT; }
static VkResult VKAPI_PTR third_pass_open(VkDevice d, VkQueryPool p, uint32_t a, uint32_t n, size_t s, void* out, VkDeviceSize stride, VkQueryResultFlags f) { VkResult r = real.GetQueryPoolResults(d, p, a, n, s, out, stride, f); if (f & VK_QUERY_RESULT_WITH_AVAILABILITY_BIT) for (uint32_t i = 0; i < n; i++) if (i == 1 || i >= 7) ((u64*)((u8*)out + i * stride))[1] = 0; return r; }
static int hang() {
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(0); GfxInit gi; gi.headless = true; gi.width = 64; gi.height = 64; gi.settings.shadows = gi.settings.textures = gi.settings.effects = 0; if (!gfx_init(gi) || !gfx_load_assets()) { jobs_shutdown(); return 1; }
    FrameInput in; std::vector<DrawItem> d{thing("*box", {0, 0, -3}, {1, 1, 1})}; in.draws = d; gfx_render(in); real = vk; vk.WaitSemaphores = never_done; vk.GetQueryPoolResults = third_pass_open; for (int i = 0; i < 4; i++) gfx_render(in); jobs_shutdown(); return 1;
}
static void hang_test(const char* self) {
    std::string out; FILE* p = popen((std::string("'") + self + "' --hang 2>&1").c_str(), "r"); if (!p) { check(false, "a second copy of the test starts"); return; }
    char b[512]; while (std::fgets(b, sizeof b, p)) out += b;
    int code = pclose(p); size_t at = out.find("it stopped in the pass"); check(WIFEXITED(code) && WEXITSTATUS(code) == GPU_LOST_EXIT && at != out.npos, "a card that hangs ends the program with a reason: %s", at == out.npos ? "none given" : out.substr(at, out.find('\n', at) - at).c_str());
}
int main(int argc, char** argv) {
    if (argc > 1 && std::string(argv[1]) == "--hang") return hang();
    bool validation = argc > 1 && std::string(argv[1]) == "--validation"; hang_test(argv[0]);
    setenv("SDL_VIDEO_DRIVER", "offscreen", 1); SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "offscreen", SDL_HINT_OVERRIDE); if (!SDL_Init(SDL_INIT_VIDEO)) { std::printf("skipped, no offscreen driver here: %s\n", SDL_GetError()); return 0; }
    if (const char* d = SDL_GetCurrentVideoDriver(); !d || std::string(d) != "offscreen") { std::puts("this would open a real window, stopping"); SDL_Quit(); return 1; }
    SDL_Window* win = SDL_CreateWindow("test", 192, 108, SDL_WINDOW_VULKAN | SDL_WINDOW_RESIZABLE); if (!win) { std::printf("skipped, no Vulkan window in memory: %s\n", SDL_GetError()); SDL_Quit(); return 0; }
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(0); GfxInit gi; gi.sdl_window = win; gi.width = 192; gi.height = 108; gi.validation = validation; gi.settings.film_grain = false; gi.settings.shadows = gi.settings.textures = gi.settings.effects = 0; gi.settings.rt = RtMode::Off; auto finish = [&](int r) { gfx_shutdown(); jobs_shutdown(); SDL_DestroyWindow(win); SDL_Quit(); return r; };
    if (!gfx_init(gi)) { std::puts("skipped, no graphics card here can present to a window in memory"); return finish(0); }
    stand_between(); { FrameInput none; gfx_render(none); check(true, "drawing before anything is loaded does nothing bad"); } if (!gfx_load_assets()) { check(false, "assets load"); return finish(1); }
    std::vector<DrawItem> d{thing("*floor", {}, {1, 1, 1}), thing("*box", {-1, 0, -4}, {1, 1, 1}), thing("*ball", {1, 0, -4}, {1, 1, 1})}; std::vector<Light> l(1); l[0].pos = {0, 2.5f, -2}; l[0].intensity = 30; l[0].radius = 12;
    FrameInput in; in.draws = d; in.lights = l; in.cam.pos = {0, 1.6f, 1}; in.group_light[0] = {1, 1, 1}; auto ok = [&](const Run& r, int frames) { return r.shown == frames && r.mean > 12; };

    Run r = play(in, 15); check(ok(r, 15) && r.built <= 1 /* the loading picture has built it already */ && R.out_w == 192 && R.out_h == 108 && swap.w == 192, "15 pictures reach a window of 192x108 (%d shown, swapchain built %d time, brightness %.0f, %.2f s each)", r.shown, r.built, r.mean, r.seconds / 15);
    SDL_SetWindowSize(win, 256, 144); r = play(in, 4); check(ok(r, 4) && r.built == 1 && swap.w == 256 && R.out_w == 256 && R.out_h == 144, "follows a new window size by itself (%ux%u, built %d)", swap.w, swap.h_, r.built);
    SDL_SetWindowSize(win, 320, 180); SDL_PumpEvents(); gfx_resize(320, 180); r = play(in, 4); check(ok(r, 4) && r.built == 1 && R.out_w == 320, "and when it is told (%dx%d, built %d)", R.out_w, R.out_h, r.built);
    for (int i = 0; i < 8; i++) { SDL_SetWindowSize(win, 161 + i * 13, 101 + i * 7); r = play(in, 1); } check(r.shown == 1 && R.out_w == 252 && R.out_h == 150, "dragging the edge: a new size in every frame (%dx%d)", R.out_w, R.out_h);
    SDL_SetWindowSize(win, 192, 108); GfxSettings s = gfx_settings(); s.vsync = true; gfx_apply_settings(s); r = play(in, 5); check(ok(r, 5) && r.built == 1, "vsync on (built %d)", r.built); s.vsync = false; gfx_apply_settings(s); r = play(in, 5); check(ok(r, 5) && r.built == 1, "vsync off");
    s.render_scale = .6f; s.shadows = 0; s.textures = 0; gfx_apply_settings(s); r = play(in, 5); check(ok(r, 5) && R.w == 115 && R.out_w == 192, "smaller inner picture (%dx%d for a window of %d)", R.w, R.h, R.out_w); s.render_scale = 1; s.shadows = 2; s.textures = 1; gfx_apply_settings(s); r = play(in, 5); check(ok(r, 5) && R.w == 192, "and back, with bigger shadow maps and textures"); s.shadows = s.textures = 0; gfx_apply_settings(s);

    struct Case { Fault* f; VkResult r; const char* what; }; for (const Case& c : {Case{&g_acquire, VK_ERROR_OUT_OF_DATE_KHR, "asking for a picture: out of date"}, {&g_acquire, VK_ERROR_SURFACE_LOST_KHR, "asking for a picture: surface lost"}, {&g_present, VK_ERROR_OUT_OF_DATE_KHR, "showing it: out of date"}, {&g_present, VK_ERROR_SURFACE_LOST_KHR, "showing it: surface lost"}}) { *c.f = {c.r, 1}; r = play(in, 6); check(ok(r, 6) && r.built == 1, "%s (%d of 6 shown, built %d)", c.what, r.shown, r.built); }
    int before = g_surfaces; g_acquire = {VK_ERROR_SURFACE_LOST_KHR, 1}; g_caps = {VK_ERROR_SURFACE_LOST_KHR, 1}; r = play(in, 6); check(ok(r, 6) && g_surfaces == before + 1, "a surface that is really gone is made again (%d shown)", r.shown);
    g_acquire = {VK_SUBOPTIMAL_KHR, 1000}; r = play(in, 15); check(ok(r, 15) && r.built <= 1, "a driver that always calls it suboptimal costs one rebuild, not one per frame (%d)", r.built); g_acquire = {}; g_present = {VK_SUBOPTIMAL_KHR, 1000}; r = play(in, 15); check(ok(r, 15) && r.built <= 1, "the same while showing (%d)", r.built); g_present = {};
    g_acquire = {VK_TIMEOUT, 3}; r = play(in, 6); check(r.shown == 3 && r.mean > 12, "a hidden window gives no pictures for a while: 3 frames skipped, 3 shown (%d)", r.shown);
    void* w = g_window; g_window = nullptr; r = play(in, 5); check(r.shown == 0 && r.seconds < 1, "a window without a size is left alone (%.2f s for 5 frames)", r.seconds); g_window = w; r = play(in, 5); check(ok(r, 5), "and drawn again afterwards");
    gfx_shutdown(); gi.settings.vsync = true; bool again = gfx_init(gi); check(again, "started a second time in the same window"); if (again) { stand_between(); gfx_load_assets(); d[0].mesh = gfx_mesh("*floor"); d[1].mesh = gfx_mesh("*box"); d[2].mesh = gfx_mesh("*ball"); r = play(in, 5); check(ok(r, 5), "and draws (%d shown)", r.shown); }
    std::string card = gpu.props.deviceName; gpu_wait_idle(); u32 errors = gpu.validation_errors; if (validation) check(errors == 0, "no complaints from the validation layer (%u)", errors);
    std::printf("%s: %d checks, %d failed\n", card.c_str(), g_count, g_bad); return finish(g_bad ? 1 : 0);
}
