// The sun (or the moon) of an open sky as a light with shadows: two pictures of the level seen from its direction, one of everything that stands still, drawn once, one of everything that moves, drawn in every frame.
// The direction never changes during a match, only color and strength do. What the sunlight does after it has hit something is baked (group LIGHT_SUN), here is only the first hit. Shaders read the pictures through sun.glsl.
#include "gfx/internal.h"
namespace bf {
namespace {
struct Sun { Image map; VkImageView layer[2] = {}; Pipe draw, draw_mask; bool stale = true, blank = false; u64 hidden = 0; mat4 vp; vec3 across, up, away; f32 texel = 0; bool on = false, still = false; } S;
constexpr VkFormat FMT = VK_FORMAT_D16_UNORM;
void images(u32 w) {
    for (VkImageView& v : S.layer) { if (v) vk.DestroyImageView(gpu.dev, v, nullptr); v = VK_NULL_HANDLE; }
    if (S.map) img_destroy(S.map);
    if (!w) return;
    ImageDesc d{FMT, w, w / 2}; d.layers = 2; d.usage = VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT; d.name = "shadows of the sun"; S.map = img_create(d); for (u32 i = 0; i < 2; i++) S.layer[i] = view_create(S.map.h, FMT, VK_IMAGE_VIEW_TYPE_2D, VK_IMAGE_ASPECT_DEPTH_BIT, 0, 1, i, 1);
    gpu_once([](VkCommandBuffer c) { Barriers(c).add(S.map, use::depth_read, true); }); S.stale = true; S.blank = false;
}
u32 wanted_size() { return R.set.shadows == 0 ? 2048 : 4096; }
// A box around the level that looks along the light. One pixel is as wide as it is high.
void aim() {
    const vec3 f = R.map.sun_dir, r = normalize(cross(f, vec3{0, 1, 0})), u = cross(r, f); const aabb& b = R.map.bounds; vec3 lo{1e30f, 1e30f, 1e30f}, hi = lo * -1.f;
    for (int k = 0; k < 8; k++) { const vec3 p{k & 1 ? b.hi.x : b.lo.x, k & 2 ? b.hi.y : b.lo.y, k & 4 ? b.hi.z : b.lo.z}, q{dot(p, r), dot(p, u), dot(p, f)}; lo = vmin(lo, q); hi = vmax(hi, q); }
    const f32 w = std::max(hi.x - lo.x, (hi.y - lo.y) * 2.f) + 1.f, h = w * .5f, range = hi.z - lo.z + 2.f, cx = (lo.x + hi.x) * .5f, cy = (lo.y + hi.y) * .5f, z0 = lo.z - 1.f; mat4 m = mat_zero();      // near the sun 1, far away 0, like all depth here
    for (int a = 0; a < 3; a++) { m.m[a][0] = r[a] * 2.f / w; m.m[a][1] = -u[a] * 2.f / h; m.m[a][2] = -f[a] / range; } m.m[3][0] = -cx * 2.f / w; m.m[3][1] = cy * 2.f / h; m.m[3][2] = 1.f + z0 / range; m.m[3][3] = 1.f;
    S.vp = m; S.across = r * w; S.up = u * -h; S.away = f * -range; S.texel = w / (f32)S.map.w; S.stale = true;
}
bool start() { S.draw = pipe_graphics({"mesh_shadow.vert", gpu.validation ? "mesh_shadow_mask.frag" : nullptr, {}, FMT, Blend::Off, "sun"}); S.draw_mask = pipe_graphics({"mesh_shadow.vert", "mesh_shadow_mask.frag", {}, FMT, Blend::Off, "sun cut-out"}); return true; }
void stop() { images(0); S = {}; }
void map(bool loaded) { if (loaded && R.map.has_sun && R.map.look.open_sky) { if (!S.map || S.map.w != wanted_size()) images(wanted_size()); aim(); } else if (S.map) images(0); }
void frame(FrameCtx& f) {
    Globals& g = *f.g; S.on = g.sky.kind && S.map && std::max({g.sky.sun.x, g.sky.sun.y, g.sky.sun.z}) > 0; if (!S.on) return;
    if (S.map.w != wanted_size()) { gpu_wait_idle(); images(wanted_size()); aim(); }
    u64 h = 1469598103934665603ull; for (const u32 i : f.in->hidden_instances) h = (h ^ i) * 1099511628211ull; if (h != S.hidden) { S.hidden = h; S.stale = true; }      // a pane broke, a door is gone: once more
    S.still = S.stale; g.shadow_vp[MAX_SHADOWS] = S.vp; g.sky.sun_vp = S.vp; g.sky.sun_across = S.across; g.sky.sun_up = S.up; g.sky.sun_away = S.away; g.sky.tex_sun = S.map.tex; g.sky.sun_texel = 1.f / (f32)S.map.w; g.sky.sun_soft = R.set.shadows == 0 ? 0.f : 1.f;
    for (const u32 k : {(u32)VIEW_SUN_STILL, (u32)VIEW_SUN_MOVING}) { GpuView& o = f.views[k]; const bool still = k == VIEW_SUN_STILL; o = {}; o.vp = S.vp; for (vec4& p : o.planes) p = {0, 0, 0, 1e9f}; o.origin = g.cam; o.lod_scale = still ? 0.f : f.views[VIEW_MAIN_A].lod_scale; o.force_lod = still ? NONE : f.views[VIEW_MAIN_A].force_lod; o.skip_flags = IF_FAR; for (u32 b = 0; b < BUCKET_COUNT; b++) { o.first_draw[b] = k * R.view_cap + R.bucket_first[b]; o.max_draws[b] = R.bucket_cap[b]; } }
}
void layer(FrameCtx& f, u32 i, u32 view) {
    VkCommandBuffer c = f.cmd; begin_draw(c, S.map.w, S.map.h_, {}, S.layer[i], VK_ATTACHMENT_LOAD_OP_CLEAR, true); set_depth(c, true, true, VK_COMPARE_OP_GREATER_OR_EQUAL); vk.CmdSetDepthBiasEnable(c, VK_TRUE); vk.CmdSetDepthBias(c, -2.f, 0.f, -1.25f); draw_view(f, view, S.draw, S.draw_mask); end_draw(c);
}
void pass(FrameCtx& f, Stage s) {
    if (!S.on || s != Stage::Depth) return;
    VkCommandBuffer c = f.cmd; const bool move = !f.dyn.empty() || !S.blank; if (!S.still && !move) return;
    PassScope ps(c, "sun shadows"); if (S.still) cull(f, VIEW_SUN_STILL, 2, R.map_count); if (!f.dyn.empty()) cull(f, VIEW_SUN_MOVING, 2, (u32)f.dyn.size(), R.map_count); lists_ready(c);
    Barriers(c).add(S.map, use::depth, S.still); if (S.still) layer(f, 0, VIEW_SUN_STILL); layer(f, 1, VIEW_SUN_MOVING); Barriers(c).add(S.map, use::depth_read); S.stale = false; S.blank = f.dyn.empty();
}
}
bool sun_reaches_view(const FrameCtx& f, vec3 center, f32 radius) {      // something out of view whose shadow may fall into the picture
    if (!f.g->sky.kind || !S.map || f.g->sky.sun.x + f.g->sky.sun.y + f.g->sky.sun.z <= 0) return false;
    for (f32 t = 4; t < 60; t += 8) if (sphere_in(f.planes, 5, center + R.map.sun_dir * t, radius + 4.f)) return true;
    return false;
}
extern const Part part_sun = {"shadows of the sun", start, stop, nullptr, nullptr, map, frame, pass};
} // namespace bf
