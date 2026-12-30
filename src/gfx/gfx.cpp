// Public entry points of gfx.h: start, stop, settings, one frame, screenshots, numbers.
#include "gfx/internal.h"
namespace bf {
void* g_window = nullptr;
void samplers_create(f32 aniso); bool bindless_init(); void bindless_shutdown(); void pipe_cache_open(); extern bool g_pipes_ok; void pipe_cache_close(); void uploads_shutdown();
static FrameCtx g_ctx; static Globals g_globals; static bool g_drawn = false;
constexpr u64 COUNT_BYTES = sizeof(u32) * (VIEW_COUNT * BUCKET_COUNT + VIEW_COUNT * 2);      // R.counts, copied back every frame for the statistics; the exposure follows behind it
static f32 aniso_of(const GfxSettings& s) { return s.textures == 0 ? 2.f : s.textures == 1 ? 4.f : 8.f; }

static bool pipes_create() {
    Pipes& p = R.pipe; g_pipes_ok = true; pipes_owner(0); auto gp = [](const char* vs, const char* fs, std::vector<VkFormat> col, VkFormat depth, Blend b, const char* n) { return pipe_graphics({vs, fs, std::move(col), depth, b, n}); };
    p.pre = gp("mesh.vert", "mesh_pre.frag", {FMT_NR, FMT_MOTION}, FMT_DEPTH, Blend::Off, "prepass"); p.pre_mask = gp("mesh.vert", "mesh_pre_mask.frag", {FMT_NR, FMT_MOTION}, FMT_DEPTH, Blend::Off, "prepass cut-out"); p.shadow = gp("mesh_shadow.vert", gpu.validation ? "mesh_shadow_mask.frag" : nullptr, {}, FMT_DEPTH, Blend::Off, "shadow");      // the validation layer loses the multisample state of pipelines without a fragment shader and then crashes the driver
    p.shadow_mask = gp("mesh_shadow.vert", "mesh_shadow_mask.frag", {}, FMT_DEPTH, Blend::Off, "shadow cut-out");
    p.fwd = gp("mesh.vert", "mesh_fwd.frag", {FMT_HDR}, FMT_DEPTH, Blend::Off, "shading"); p.blend = gp("mesh.vert", "mesh_blend.frag", {FMT_HDR}, FMT_DEPTH, Blend::Premul, "see-through"); p.sky = gp("full.vert", "sky.frag", {FMT_HDR}, FMT_DEPTH, Blend::Off, "sky");
    p.tonemap = gp("full.vert", "tonemap.frag", {FMT_FINAL}, VK_FORMAT_UNDEFINED, Blend::Off, "tone + grade"); p.ui = gp("ui.vert", "ui.frag", {FMT_FINAL}, VK_FORMAT_UNDEFINED, Blend::Alpha, "interface");
    for (auto [pipe, name] : std::initializer_list<std::pair<Pipe*, const char*>>{{&p.cull, "cull.comp"}, {&p.hzb, "hzb.comp"}, {&p.cluster, "cluster.comp"}, {&p.lamp_tiles, "lamp_tiles.comp"}, {&p.skin, "skin.comp"}, {&p.relight, "probe_relight.comp"}, {&p.taa, "taa.comp"}, {&p.bloom_down, "bloom_down.comp"}, {&p.exposure, "exposure.comp"}, {&p.blur, "blur.comp"}, {&p.lut_brdf, "lut_brdf.comp"}, {&p.lut_noise, "lut_noise.comp"}, {&p.ssr, "ssr.comp"}, {&p.ssr_filter, "ssr_filter.comp"}, {&p.ao, "ao.comp"}, {&p.ao_filter, "ao_filter.comp"}}) *pipe = pipe_compute(name);
    return g_pipes_ok;
}

// ---- parts in files of their own (struct Part in internal.h). To add one: declare it there, name it here. Within a stage they run in this order.
static const Part* const PARTS[] = {&part_sun, &part_rt, &part_bounce, &part_outline, &part_heat, &part_decals, &part_air, &part_rain, &part_sprites, &part_post, &part_lens};
static bool g_part_on[std::size(PARTS)] = {};
template <class F> static void parts(const F& f) { for (size_t i = 0; i < std::size(PARTS); i++) if (g_part_on[i]) f(*PARTS[i]); }
void parts_size(bool create) { parts([&](const Part& p) { if (p.size) p.size(create); }); }
void parts_map(bool loaded) { parts([&](const Part& p) { if (p.map) p.map(loaded); }); }
void parts_run(FrameCtx& f, Stage s) { parts([&](const Part& p) { if (p.pass) p.pass(f, s); }); }
static void parts_start() { for (size_t i = 0; i < std::size(PARTS); i++) { const Part& p = *PARTS[i]; pipes_owner((int)i + 1); g_part_on[i] = !p.start || p.start(); if (!g_part_on[i]) { LOGE("%s could not be started, the game goes on without it", p.name); if (p.stop) p.stop(); } else if (p.size) p.size(true); } pipes_owner(0); upload_flush(); }
static void parts_stop() { if (R.map.loaded) parts_map(false); parts_size(false); for (size_t i = std::size(PARTS); i-- > 0;) if (g_part_on[i]) { if (PARTS[i]->stop) PARTS[i]->stop(); g_part_on[i] = false; } }

// Until here all shaders are only ordered. Building them takes some seconds on the very first start; meanwhile the first picture shows how far it is and the window keeps answering the desktop.
static bool pipes_finish(const GfxInit& init) {
    const f64 t = time_now(); pipes_ready([&](f32 done) { if (init.busy) init.busy(); boot_frame(.35f * done); });
    for (size_t i = 0; i < std::size(PARTS); i++) if (g_part_on[i] && pipes_failed((int)i + 1)) { const Part& p = *PARTS[i]; LOGE("%s could not be started, the game goes on without it", p.name); gpu_wait_idle(); if (p.size) p.size(false); if (p.stop) p.stop(); g_part_on[i] = false; }
    if (pipes_failed(0)) return false;
    LOGI("shaders ready in %.2f s", time_now() - t); return true;
}
bool gfx_init(const GfxInit& init) {
    if (R.ready) { LOGW("gfx_init was called twice"); return true; }
    R = Renderer{}; R.init = init; R.set = init.settings; R.headless = init.headless || !init.sdl_window; g_window = R.headless ? nullptr : init.sdl_window; R.out_w = std::max(16, init.width); R.out_h = std::max(16, init.height);
    VkSurfaceKHR surf = VK_NULL_HANDLE; if (!gpu_init(g_window, init.validation, &surf)) { gpu_shutdown(); return false; }
    swap.surface = surf; swap.vsync = init.settings.vsync; if (!frames_init(12ull << 20) || !bindless_init()) { gfx_shutdown(); return false; }
    samplers_create(aniso_of(R.set)); pipe_cache_open(); if (!assets_init()) { gfx_shutdown(); return false; }      // first of all: the plain white texture has to get number 0
    boot_start(); if (!pipes_create()) { gfx_shutdown(); return false; }
    luts_create(); targets_create(); shadow_create();
    R.counts = buf_create((VIEW_COUNT * BUCKET_COUNT + VIEW_COUNT * 2) * 4, Mem::Gpu, "draw counts"); R.clusters = buf_create((u64)CLUSTER_X * CLUSTER_Y * CLUSTER_Z * sizeof(GpuCluster), Mem::Gpu, "light grid"); R.exposure = buf_create(sizeof(GpuExposure), Mem::Gpu, "exposure"); GpuExposure e{1, 1, .1f, 0}; upload_buffer(R.exposure, 0, &e, sizeof e); buf_clear(R.counts); buf_clear(R.clusters); upload_flush();
    for (Buffer& b : R.stats) b = buf_create(COUNT_BYTES + sizeof(GpuExposure), Mem::Readback, "statistics");
    for (vec3& c : R.map.group_color) c = {1, 1, 1};
    lists_rebuild(); lights_fallback(); parts_start(); if (!pipes_finish(init)) { gfx_shutdown(); return false; }
    R.ready = true; g_drawn = false; return true;
}
void gfx_shutdown() {
    if (!gpu.dev) { gpu_shutdown(); return; }
    gpu_wait_idle(); boot_stop(); parts_stop(); map_unload(); targets_destroy(); for (VkImageView& v : R.shadow_layer) { if (v) vk.DestroyImageView(gpu.dev, v, nullptr); v = VK_NULL_HANDLE; }
    for (Image* i : {&R.shadow, &R.lut_brdf, &R.noise, &R.probe[0], &R.probe[1], &R.probe[2], &R.probe_walls}) if (*i) img_destroy(*i);
    for (Buffer* b : {&R.inst, &R.visible, &R.cmds, &R.draws, &R.counts, &R.clusters, &R.exposure, &R.stats[0], &R.stats[1]}) buf_destroy(*b);
    assets_shutdown(); uploads_shutdown(); pipes_destroy_all(); pipe_cache_close(); swapchain_destroy(); frames_shutdown(); bindless_shutdown(); if (gpu.validation) LOGI("validation errors: %u", gpu.validation_errors);
    gpu_shutdown(); R = Renderer{}; g_window = nullptr; g_ctx = FrameCtx{};
}
static void size_to(int w, int h) { if (w < 16 || h < 16 || (w == R.out_w && h == R.out_h && R.depth)) return; gpu_wait_idle(); R.out_w = w; R.out_h = h; make_room([] { targets_destroy(); targets_create(); }); }
void gfx_resize(int w, int h) { if (!R.ready) return; swap.stale = true; if (R.headless) size_to(w, h); }      // with a window the picture follows the real size of its surface, see gfx_render
const GfxSettings& gfx_settings() { return R.set; }
void gfx_apply_settings(const GfxSettings& s) {
    if (!R.ready) { R.set = s; return; }
    GfxSettings old = R.set; R.set = s; if (old.render_scale != s.render_scale || old.volumetrics != s.volumetrics) { gpu_wait_idle(); make_room([] { targets_destroy(); targets_create(); }); }
    if ((old.shadows >= 2) != (s.shadows >= 2)) { gpu_wait_idle(); make_room(shadow_create); }
    if (old.textures != s.textures) { gpu_wait_idle(); R.tex_less = 0; if (aniso_of(old) != aniso_of(s)) samplers_create(aniso_of(s)); textures_reload(); upload_flush(); }
    if (old.vsync != s.vsync) { swap.vsync = s.vsync; swap.stale = true; }
}
bool gfx_load_assets(const std::function<void(f32, const char*)>& progress, const char* map) { if (!R.ready) return false; gpu_wait_idle(); bool ok = assets_load(progress, map && *map ? map : "store"); if (ok && gpu_memory_spilled()) make_room([] { targets_destroy(); targets_create(); }); if (ok) parts([](const Part& p) { if (p.assets) p.assets(); }); return ok; }
bool gfx_load_map(const char* name, const std::function<void(f32, const char*)>& progress) { if (!R.ready) return false; if (name && *name && R.pos && !assets_fit(name) && !gfx_load_assets(progress, name)) return false; gpu_wait_idle(); boot_stop(); bool ok = map_load_render(name ? name : "", [&](f32 done) { if (progress) progress(1.f, done < 1 ? "shaders" : ""); }); R.history_ok = false; return ok; }

static void read_stats(u32 slot) {                          // numbers from the last time this frame slot was used
    const u32* w = (const u32*)R.stats[slot].map; if (!w || !g_drawn) return;
    R.stat.draws = R.stat.tris = 0; for (u32 v = 0; v < VIEW_COUNT; v++) { for (u32 b = 0; b < BUCKET_COUNT; b++) R.stat.draws += std::min(w[v * BUCKET_COUNT + b], R.bucket_cap[b]); R.stat.tris += w[VIEW_COUNT * BUCKET_COUNT + v]; }
    GpuExposure e; std::memcpy(&e, R.stats[slot].map + COUNT_BYTES, sizeof e); R.stat.exposure = e.value; R.stat.scene_luminance = e.avg_lum;
}
void gfx_render(const FrameInput& in) {
    if (!R.ready || R.meshes.empty()) return;
    textures_rest(in); Frame& fr = frame_begin(); const f64 t = time_now(); u32 slot = (u32)(frames_submitted() % FRAMES), image = 0; read_stats(slot); bool present = false;
    if (!R.headless) { present = swapchain_acquire(fr, image); if (!present) { frame_submit(fr, VK_NULL_HANDLE, VK_NULL_HANDLE); sleep_seconds(.01); return; } size_to((int)swap.w, (int)swap.h_); }      // minimized: nothing to draw to, do not burn power
    FrameCtx& f = g_ctx; f.cmd = fr.cmd; f.in = &in; f.g = &g_globals; VkCommandBuffer c = f.cmd;
    vk.CmdBindIndexBuffer(c, R.index.h, 0, VK_INDEX_TYPE_UINT32);
    FrameMem gm = frame_alloc(sizeof(Globals), 256); if (gm.p) bind_frame(c, fr, gm, sizeof(Globals));
    if (gm.p && scene_build(f)) {
        f.own_reflections = f.own_occlusion = false; parts([&](const Part& p) { if (p.frame) p.frame(f); }); std::memcpy(gm.p, &g_globals, sizeof(Globals));
        pass_upload(f); pass_skin(f); parts_run(f, Stage::Geometry); pass_relight(f); pass_prepass(f); parts_run(f, Stage::Depth); pass_shadows(f); pass_clusters(f); pass_screen_light(f);      // runs Stage::ScreenLight before the lamp tiles
        pass_forward(f); parts_run(f, Stage::Lit); pass_blend(f); parts_run(f, Stage::Picture); pass_post(f); parts_run(f, Stage::Final); pass_ui(f);
        Barriers(c).buffers(VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, VK_ACCESS_2_SHADER_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_READ_BIT); VkBufferCopy r{0, 0, COUNT_BYTES}; vk.CmdCopyBuffer(c, R.counts.h, R.stats[slot].h, 1, &r); r = {0, COUNT_BYTES, sizeof(GpuExposure)}; vk.CmdCopyBuffer(c, R.exposure.h, R.stats[slot].h, 1, &r); Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_HOST_BIT, VK_ACCESS_2_HOST_READ_BIT);
        g_drawn = true; R.history_ok = true;
    }
    if (present) {
        Image& s = swap.images[image]; s.state = {VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, 0, VK_IMAGE_LAYOUT_UNDEFINED, false}; Barriers(c).add(R.final, use::copy_src).add(s, use::copy_dst, true); VkImageBlit b{}; b.srcSubresource = b.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1}; b.srcOffsets[1] = {(i32)R.final.w, (i32)R.final.h_, 1}; b.dstOffsets[1] = {(i32)s.w, (i32)s.h_, 1};
        vk.CmdBlitImage(c, R.final.h, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, s.h, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &b, VK_FILTER_NEAREST); Barriers(c).add(s, use::present); frame_submit(fr, fr.acquired, swap.done[image]); swapchain_present(image);
    } else frame_submit(fr, VK_NULL_HANDLE, VK_NULL_HANDLE);
    R.frame++; R.cpu_ms = (f32)((time_now() - t) * 1000.);
}
bool gfx_save_png(const char* path) {
    if (!R.ready || !g_drawn || !path) return false;
    std::vector<u8> px; if (!img_read(R.final, 0, px)) return false;
    bool ok = png_write(path, px.data(), (int)R.final.w, (int)R.final.h_, false); if (!ok) LOGE("could not write %s", path); return ok;
}
GfxStats gfx_stats() { GfxStats s = R.stat; s.cpu_ms = R.cpu_ms; s.gpu_ms = g_gpu_ms; s.passes = g_pass_ms; s.gpu = gpu.props.deviceName; s.rt_supported = gpu.rt; if (gpu.dev) gpu_memory_stats(s.vram_used, s.vram_budget); return s; }
} // namespace bf
