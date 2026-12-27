// Light that the beam of a torch throws back from what it hits (shaders/rt_bounce.comp): in a dark store the lit shelf gives the floor in front of it, the ceiling and your own arms a soft glow in its color.
// Works with and without ray tracing, because the shadow map of the torch already knows where the beam ends. Walls stop it: rt_bounce_seen.comp finds out for every light probe who can see the lit patch. rt_glow.comp then works out at half size how much arrives at everything solid in the picture. Costs nothing while no torch is on.
#include "gfx/internal.h"
namespace bf {
namespace gpu_t {
#include "../../shaders/rt_shared.h"
static_assert(sizeof(PushSeen) <= 128);
}
static Pipe g_pipe, g_pipe_seen, g_pipe_glow; static Image g_glow; static Buffer g_mem, g_nodes, g_boxes; static Image g_seen; static u32 g_lamp[MAX_SHADOWS], g_count = 0; static bool g_fresh = true, g_seen_old = false;      // g_seen_old: there is an answer from the last frame
static bool start() { g_pipe = pipe_compute("rt_bounce.comp"); g_pipe_seen = pipe_compute("rt_bounce_seen.comp"); g_pipe_glow = pipe_compute("rt_glow.comp"); g_mem = buf_create(sizeof(gpu_t::GpuBounce) * 2 * MAX_SHADOWS, Mem::Gpu, "torch light thrown back"); g_fresh = true; return g_pipe.h && g_pipe_seen.h && g_pipe_glow.h && g_mem; }
static void map(bool loaded) {
    for (Buffer* b : {&g_nodes, &g_boxes}) if (*b) { buf_destroy(*b); *b = {}; }
    if (g_seen) img_destroy(g_seen);
    g_seen_old = false; if (!loaded || !g_mem) return;
    BoxWorld w; for (const MapCollider& c : R.map.file.colliders) if (c.flags & COL_BLOCKS_SIGHT) w.boxes.push_back({{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, std::cos(c.yaw), std::sin(c.yaw)});
    for (const MapMarker& k : R.map.file.markers) if (!std::strncmp(k.kind, "door", sizeof k.kind) && std::lround(k.c) == 1) w.boxes.push_back({vec3{k.pos[0], k.pos[1] + k.b * .5f, k.pos[2]} + rotate(quat_yaw(k.yaw), {0, 0, -.08f}), {k.a * .5f, k.b * .5f, .05f}, std::cos(k.yaw), std::sin(k.yaw)});      // steel doors are shut nearly all the time, as in the bake
    if (w.boxes.empty() || R.map.probe_n[0] * R.map.probe_n[1] * R.map.probe_n[2] < 9) return;      // no walls, or no probes: the glow goes everywhere
    w.build(); std::vector<gpu_t::SightNode> n; std::vector<gpu_t::SightBox> b; for (const BoxWorld::Node& q : w.nodes) n.push_back({q.b.lo, q.first, q.b.hi, q.count}); for (const BoxWorld::Box& q : w.boxes) b.push_back({q.c, q.cs, q.h, q.sn});
    g_nodes = buf_create(n.size() * sizeof n[0], Mem::Gpu, "what blocks the view"); g_boxes = buf_create(b.size() * sizeof b[0], Mem::Gpu, "what blocks the view"); upload_buffer(g_nodes, 0, n.data(), n.size() * sizeof n[0]); upload_buffer(g_boxes, 0, b.data(), b.size() * sizeof b[0]); upload_flush();
    ImageDesc d{VK_FORMAT_R8G8B8A8_UNORM, R.map.probe_n[0], R.map.probe_n[1]}; d.d = R.map.probe_n[2]; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "who sees the lit patch"; g_seen = img_create(d);
}
static void size(bool create) { if (g_glow) img_destroy(g_glow); if (!create) return; ImageDesc d{FMT_HDR, (u32)(R.w + 1) / 2, (u32)(R.h + 1) / 2}; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "torch glow"; g_glow = img_create(d); }
static void stop() { map(false); size(false); if (g_mem) buf_destroy(g_mem); g_mem = {}; g_pipe = g_pipe_seen = g_pipe_glow = {}; }
static void frame(FrameCtx& f) {
    g_count = 0; Globals& g = *f.g; g.bounce = g_mem.addr; g.bounce_count = 0; g.tex_bounce_seen = g.tex_glow = 0; if (!R.map.loaded || !g_mem) return;
    for (u32 i = 0; i < g.moving_lights; i++) if (f.lights[i].shadow >= 0 && f.lights[i].shadow < MAX_SHADOWS) { g_lamp[f.lights[i].shadow] = i; g_count++; }
    if (g_count != (u32)f.shadow_count) g_count = 0;
    g.bounce_count = g_count * 2;                           // the near and the far end of every beam
    if (g_count && g_seen) g.tex_bounce_seen = g_seen.tex;
    if (g_count && g_glow) g.tex_glow = g_glow.tex;
}
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::ScreenLight || (!g_count && !g_fresh)) { if (s == Stage::ScreenLight) g_fresh = g_seen_old = false; return; }
    VkCommandBuffer c = f.cmd; if (g_fresh) { vk.CmdFillBuffer(c, g_mem.h, 0, VK_WHOLE_SIZE, 0); Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, VK_ACCESS_2_SHADER_READ_BIT | VK_ACCESS_2_SHADER_WRITE_BIT); g_fresh = false; }
    if (!g_count) return;
    PassScope ps(c, "torch glow"); PushImage p{}; p.src = f.history ? R.bloom.tex : 0; for (u32 k = 0; k < g_count; k++) (&p.u0)[k] = g_lamp[k];
    bind(c, g_pipe); push(c, p); vk.CmdDispatch(c, g_count, 1, 1); Barriers(c).buffers(VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, VK_ACCESS_2_SHADER_WRITE_BIT, VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, VK_ACCESS_2_SHADER_READ_BIT | VK_ACCESS_2_SHADER_WRITE_BIT);
    if (g_seen) {
        gpu_t::PushSeen q{}; q.nodes = g_nodes.addr; q.boxes = g_boxes.addr; q.dst = g_seen.img; q.keep = g_seen_old && f.history ? std::exp(-4.f * f.in->dt * 9.f) : 0.f; const u32* n = R.map.probe_n;      // every probe looks in every fourth frame
        Barriers(c).add(g_seen, use::storage, !g_seen_old); bind(c, g_pipe_seen);
        for (u32 t = 0; t < (q.keep > 0 ? 1u : 4u); t++) { q.turn = R.frame + t; push(c, q); vk.CmdDispatch(c, (n[0] + 15) / 16, (n[1] + 3) / 4, (n[2] + 3) / 4); }      // after a cut all of them
        Barriers(c).add(g_seen, use::sample); g_seen_old = true;
    }
    if (g_glow) { Barriers(c).add(g_glow, use::storage, true); PushImage q{}; q.dst = g_glow.img; q.size = {(f32)g_glow.w, (f32)g_glow.h_}; q.inv_size = {1.f / q.size.x, 1.f / q.size.y}; bind(c, g_pipe_glow); push(c, q); dispatch_px(c, g_glow.w, g_glow.h_); Barriers(c).add(g_glow, use::sample); }
}
const Part part_bounce{"torch glow", start, stop, size, nullptr, map, frame, pass};
} // namespace bf
