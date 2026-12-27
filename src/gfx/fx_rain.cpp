// Rain. The level is drawn once from straight above, which tells where the sky is open; the card then works out all drops, splashes and dripping edges of a picture by itself (rain_fall.comp).
#include "gfx/fx.h"
#include <algorithm>
#include <cstring>
namespace bf {
constexpr u32 TOP = 1024, MAX_DRIPS = 1024, NEAR_DROPS = 5200, FAR_DROPS = 5600, SPLASHES = 3000, ROOM = NEAR_DROPS + FAR_DROPS + SPLASHES + MAX_DRIPS * 4;
constexpr f32 FALL = 8.2f, OPEN = 1.f / 42.f;               // m/s; how long a picture collects light (s): longer = longer streaks
struct Leak { vec4 at; bool drips; f32 soak; }; static std::vector<Leak> g_leaks;      // first the skylights in the order of g_panes, then other places: middle and half size (x, z), water comes in from the start, how far the floor below is soaked
static Pipe g_from_above, g_fall, g_draw; static Image g_top; static Buffer g_list, g_args, g_drips; static u32 g_drip_count = 0; static std::vector<u32> g_panes; static u64 g_open = 0, g_open_seen = 0; static vec4 g_map; static bool g_on = false; static PushRain g_push; static f64 g_fallen[3] = {}; static vec3 g_cam_speed;

// ---- the level from above ----
static void look_down(VkCommandBuffer c, std::span<const u32> gone) {
    std::vector<bool> skip(R.map.inst.size()); for (u32 i : gone) if (i < skip.size()) skip[i] = true;
    Barriers(c).add(g_top, use::depth, true); begin_draw(c, TOP, TOP, {}, g_top.view, VK_ATTACHMENT_LOAD_OP_CLEAR, true); set_depth(c, true, true, VK_COMPARE_OP_GREATER_OR_EQUAL, VK_CULL_MODE_NONE); bind(c, g_from_above); vk.CmdBindIndexBuffer(c, R.index.h, 0, VK_INDEX_TYPE_UINT32);
    PushRainTop p{}; p.inst = R.inst.addr; p.pos = R.pos.addr; p.map = g_map; push(c, p);
    for (u32 i = 0; i < (u32)R.map.inst.size(); i++) {
        const GpuInst& s = R.map.inst[i]; const MeshRec& m = R.meshes[s.mesh]; if (skip[i] || m.lods.empty()) continue;
        const MeshLodRec& l = m.lods[std::min<size_t>(1, m.lods.size() - 1)]; const u64 mask = s.sub_mask_lo | (u64)s.sub_mask_hi << 32;
        for (u32 k = 0; k < l.sub_count; k++) { const GpuSub& q = R.subs[l.first_sub + k]; if (q.index_count && (mask >> (q.mask_bit & 63) & 1)) vk.CmdDrawIndexed(c, q.index_count, 1, q.first_index, q.vertex_offset, i); }
    }
    end_draw(c); Barriers(c).add(g_top, use::sample);
}
static u32 scramble(u32 x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; return x ^ x >> 16; }
// Where water runs off: the edge of something flat, higher than a person and lower than the roof of the store.
static std::vector<GpuDrip> edges(const std::vector<u8>& raw) {
    std::vector<GpuDrip> all; const vec2 one{1.f / (g_map.z * (f32)TOP), 1.f / (g_map.w * (f32)TOP)}; const f32* d = (const f32*)raw.data(); if (raw.size() < (size_t)TOP * TOP * 4) return all;
    auto h = [&](int x, int z) { return d[(size_t)z * TOP + (size_t)x] * (f32)RAIN_SPAN + (f32)RAIN_LOW; }; constexpr int WAY[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    for (int z = 6; z < (int)TOP - 6; z++) for (int x = 6; x < (int)TOP - 6; x++) {
        const f32 a = h(x, z); if (a < 2.3f || a > 7.4f) continue;
        for (const auto& w : WAY) {
            const int dx = w[0], dz = w[1]; const f32 low = std::max(h(x + dx, z + dz), h(x + 2 * dx, z + 2 * dz)); if (a - low < 1.6f) continue;
            bool edge = true; for (int k = 1; k <= 3 && edge; k++) edge = std::fabs(h(x - k * dx, z - k * dz) - a) < .30f; for (int k = -4; k <= 4 && edge; k++) edge = std::fabs(h(x + k * dz, z + k * dx) - a) < .12f && a - h(x + k * dz + dx, z + k * dx + dz) > 1.2f;
            const u32 n = scramble((u32)x * 4099u + (u32)z * 17u + (u32)dx + 7u); const f32 step = dx ? one.y : one.x; if (!edge || (f32)(n & 0xffff) / 65536.f > step * 5.f) continue;      // about five places on every metre
            all.push_back({{g_map.x + ((f32)x + .5f + .75f * (f32)dx) * one.x, a - .03f, g_map.y + ((f32)z + .5f + .75f * (f32)dz) * one.y}, low, (f32)(n >> 16) / 65536.f});
        }
    }
    if (all.size() > MAX_DRIPS) { std::vector<GpuDrip> some; for (size_t i = 0; i < MAX_DRIPS; i++) some.push_back(all[i * all.size() / MAX_DRIPS]); all = std::move(some); }
    return all;
}
// Where water comes in: every skylight that breaks, and the places the level marks as leaking. Those have been dripping for hours.
static void find_leaks() {
    for (u32 i : g_panes) {
        const aabb& b = R.meshes[R.map.inst[i].mesh].info.bounds; aabb box; for (int k = 0; k < 8; k++) box.add(mul_point(map_xform(R.map.file.instances[i]), {k & 1 ? b.hi.x : b.lo.x, k & 2 ? b.hi.y : b.lo.y, k & 4 ? b.hi.z : b.lo.z}));
        g_leaks.push_back({{box.center().x, box.center().z, box.half().x, box.half().z}, false, 0});
    }
    for (const MapMarker& m : R.map.file.markers) {
        if (std::strcmp(m.kind, "leak")) continue;
        auto same = std::find_if(g_leaks.begin(), g_leaks.end(), [&](const Leak& l) { return std::fabs(l.at.x - m.pos[0]) < l.at.z && std::fabs(l.at.y - m.pos[2]) < l.at.w; }); Leak l{{m.pos[0], m.pos[2], std::max(m.a, .3f), std::max(m.b, .3f)}, true, 1};
        if (same != g_leaks.end()) *same = l; else g_leaks.push_back(l);
    }
}
static u64 open_panes(std::span<const u32> hidden) { u64 b = 0; for (u32 i : hidden) for (size_t k = 0; k < g_panes.size() && k < 64; k++) if (g_panes[k] == i) b |= 1ull << k; return b; }
static void map(bool loaded) {
    g_on = false; g_drip_count = 0; g_open = g_open_seen = 0; g_panes.clear(); g_leaks.clear(); if (g_top) img_destroy(g_top); if (!loaded || R.map.inst.empty() || !R.map.look.rain) return;
    for (u32 i = 0; i < (u32)R.map.file.instances.size(); i++) if (R.map.file.instances[i].flags & INST_SKYLIGHT_GLASS) g_panes.push_back(i);
    const aabb& b = R.map.bounds; g_map = {b.lo.x, b.lo.z, 1.f / std::max(1.f, b.hi.x - b.lo.x), 1.f / std::max(1.f, b.hi.z - b.lo.z)};
    ImageDesc d{FMT_DEPTH, TOP, TOP}; d.usage = VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT; d.name = "level from above"; g_top = img_create(d); upload_flush(); gpu_once([](VkCommandBuffer c) { look_down(c, {}); });
    std::vector<u8> raw; std::vector<GpuDrip> all; if (img_read(g_top, 0, raw)) all = edges(raw); g_drip_count = (u32)all.size(); find_leaks(); if (!all.empty()) { upload_buffer(g_drips, 0, all.data(), all.size() * sizeof(GpuDrip)); upload_flush(); }
    LOGI("rain: water runs off at %u places and drips in at %d", g_drip_count, (int)std::count_if(g_leaks.begin(), g_leaks.end(), [](const Leak& l) { return l.drips; }));
}

// ---- every frame ----
bool rain_here() { return g_on; }
static void frame(FrameCtx& f) {
    const FrameInput& in = *f.in; Globals& g = *f.g; g.tex_rain = g_top ? g_top.tex : 0; g.rain_map = g_map; g_on = g_top && g.rain > .01f && g.debug == DBG_OFF; g_open = open_panes(in.hidden_instances); const f32 dt = clampf(g.dt, 0.f, .1f);
    const vec3 speed{g.wind_x * 1.3f, -FALL, g.wind_z * 1.3f}; for (int i = 0; i < 3; i++) { f64& s = g_fallen[i]; s += (f64)((&speed.x)[i] * dt); if (std::fabs(s) > 30000) s = 0; }      // back to the start after an hour of rain: later the numbers get too coarse
    const vec3 went = f.history && dt > 1e-4f ? (g.cam - g.prev_cam) * (1.f / dt) : vec3{}; g_cam_speed = lerp(g_cam_speed, went * std::min(1.f, 9.f / std::max(length(went), 1e-3f)), f.history ? 1.f - std::exp(-dt * 14.f) : 1.f);
    static f32 clock = 0; const f32 passed = g.time - clock > 0 && g.time - clock < 120 ? g.time - clock : dt; clock = g.time; g.leak_count = 0;      // by the clock of the game, so a break in drawing does not stop the water
    for (size_t i = 0; i < g_leaks.size(); i++) {           // half a minute until the puddle has its full size, minutes until it is dry again
        Leak& l = g_leaks[i]; const bool open = l.drips || (i < g_panes.size() && i < 64 && g_open >> i & 1); l.soak = clampf(l.soak + (open && g.rain > .01f ? passed * (.3f + .7f * g.rain) / 28.f : -passed / 240.f), 0.f, 1.f); if (l.soak <= 0 || g.leak_count >= MAX_LEAKS) continue;
        (&g.leak_wet[g.leak_count / 4].x)[g.leak_count % 4] = l.soak; g.leak[g.leak_count++] = l.at;
    }
    if (!g_on) return;
    const f32 many = (R.set.effects == 0 ? .55f : R.set.effects == 1 ? .8f : 1.f) * std::min(1.f, .25f + .9f * g.rain); PushRain& p = g_push; p = {}; p.out_ = g_list.addr; p.args = g_args.addr; p.drips = g_drips.addr; p.rain = g.rain; p.open = OPEN; p.speed = speed; p.fallen = {(f32)g_fallen[0], (f32)g_fallen[1], (f32)g_fallen[2]}; p.cam_speed = g_cam_speed;
    p.near = (u32)((f32)NEAR_DROPS * many); p.far = (u32)((f32)FAR_DROPS * many); p.splash = (u32)((f32)SPLASHES * many); p.drip_count = g_drip_count;
}
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::ScreenLight || !g_top) return;
    VkCommandBuffer c = f.cmd; constexpr VkPipelineStageFlags2 COMP = VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, VERT = VK_PIPELINE_STAGE_2_VERTEX_SHADER_BIT, IND = VK_PIPELINE_STAGE_2_DRAW_INDIRECT_BIT, COPY = VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT;
    if (g_open != g_open_seen) { PassScope ps(c, "rain: level from above"); look_down(c, f.in->hidden_instances); g_open_seen = g_open; }      // a skylight broke: now it rains in there
    if (!g_on) return;
    PassScope ps(c, "rain drops"); const u32 args[4] = {6, 0, 0, 0}; Barriers(c).buffers(VERT | IND, VK_ACCESS_2_SHADER_READ_BIT | VK_ACCESS_2_INDIRECT_COMMAND_READ_BIT, COPY | COMP, VK_ACCESS_2_TRANSFER_WRITE_BIT | VK_ACCESS_2_SHADER_WRITE_BIT); vk.CmdUpdateBuffer(c, g_args.h, 0, sizeof args, args);
    Barriers(c).buffers(COPY, VK_ACCESS_2_TRANSFER_WRITE_BIT, COMP, VK_ACCESS_2_SHADER_READ_BIT | VK_ACCESS_2_SHADER_WRITE_BIT); bind(c, g_fall); push(c, g_push); vk.CmdDispatch(c, (g_push.near + g_push.far + g_push.splash + g_push.drip_count * 4 + 63) / 64, 1, 1);
    Barriers(c).buffers(COMP, VK_ACCESS_2_SHADER_WRITE_BIT, VERT | IND, VK_ACCESS_2_SHADER_READ_BIT | VK_ACCESS_2_INDIRECT_COMMAND_READ_BIT);
}
void rain_draw(FrameCtx& f) { if (!g_on) return; bind(f.cmd, g_draw); PushRainDraw p{}; p.list = g_list.addr; push(f.cmd, p); vk.CmdDrawIndirect(f.cmd, g_args.h, 0, 1, 16); }      // inside the pass of the particles
static bool start() {
    GfxPipeDesc top{"rain_top.vert", "rain_top.frag"}; top.depth = FMT_DEPTH; top.name = "level from above"; g_from_above = pipe_graphics(top); GfxPipeDesc d{"rain_drop.vert", "rain_drop.frag", {FMT_HDR, VK_FORMAT_R8_UNORM}, FMT_DEPTH, Blend::Premul, "rain"}; d.blend_all = true; g_draw = pipe_graphics(d); g_fall = pipe_compute("rain_fall.comp");
    g_list = buf_create(ROOM * sizeof(GpuRain), Mem::Gpu, "rain"); g_args = buf_create(16, Mem::Gpu, "rain: how much"); g_drips = buf_create(MAX_DRIPS * sizeof(GpuDrip), Mem::Gpu, "dripping edges"); return g_from_above.h && g_draw.h && g_fall.h;
}
static void stop() { map(false); buf_destroy(g_list); buf_destroy(g_args); buf_destroy(g_drips); }
const Part part_rain{"rain", start, stop, nullptr, nullptr, map, frame, pass};
} // namespace bf
