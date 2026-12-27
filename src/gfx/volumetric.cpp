// The air: haze that takes on the light around it, the cones of flashlights and headlights, moonlight falling through the skylights.
#include "gfx/fx.h"
#include <algorithm>
namespace bf {
constexpr u32 MAX_BEAMS = 12, MAX_SHAFTS = 8, SHAFT_W = 64, SHAFT_H = 32;
constexpr f32 TORCH_GAIN = 1.1f, HEADLIGHT_GAIN = 1.5f, MOON_GAIN = 5.5f;            // how much more dust hangs in these beams than in the rest of the air: subtle, but seen by everybody
static Pipe g_volume_pipe, g_beam_pipe, g_soft_pipe; static Image g_volume, g_cone[2], g_ends; static std::vector<GpuShaft> g_shafts; static std::vector<GpuBeam> g_headlights; static std::vector<u8> g_head_group;
static VkDeviceAddress g_beam_list = 0, g_shaft_list = 0; static u32 g_beams = 0, g_shaft_count = 0;

static f32 brightest(vec3 c) { return std::max({c.x, c.y, c.z}); }

// ---- moonlight: which skylights the level has, and where their light ends ----
static vec4 plane_through(vec3 a, vec3 b, vec3 c, vec3 inside) { vec3 n = normalize(cross(b - a, c - a)); f32 w = -dot(n, a); if (dot(n, inside) + w < 0) { n = n * -1.f; w = -w; } return {n, w}; }
static void find_shafts(const BoxWorld& w) {
    std::vector<u16> ends; const MapState& m = R.map; const f32 ground = m.look.floors.front();
    for (size_t i = 0; i < m.file.instances.size() && g_shafts.size() < MAX_SHAFTS; i++) {
        if (!(m.file.instances[i].flags & INST_SKYLIGHT_GLASS)) continue;
        const aabb& b = R.meshes[m.inst[i].mesh].info.bounds; aabb box; for (int k = 0; k < 8; k++) box.add(mul_point(map_xform(m.file.instances[i]), {k & 1 ? b.hi.x : b.lo.x, k & 2 ? b.hi.y : b.lo.y, k & 4 ? b.hi.z : b.lo.z}));
        const vec3 mid = box.center(); const GpuLight* moon = nullptr; f32 best = 1.5f;
        for (const GpuLight& l : m.lights) if (l.group == 0 && l.flags & LF_SPOT && l.dir.y < -.3f) { const vec3 at = l.pos + l.dir * ((mid.y - l.pos.y) / l.dir.y); const f32 d = std::hypot(at.x - mid.x, at.z - mid.z); if (d < best) best = d, moon = &l; }
        if (!moon) continue;
        GpuShaft s{}; s.lamp = moon->pos; s.y = box.lo.y - .6f;                     // light enters through the glass and leaves the curb below it
        auto below = [&](f32 x, f32 z) { const vec3 d = vec3{x, box.lo.y, z} - s.lamp; const f32 k = (s.y - s.lamp.y) / d.y; return vec2{s.lamp.x + d.x * k, s.lamp.z + d.z * k}; }; const vec2 a = below(box.lo.x, box.lo.z), c = below(box.hi.x, box.hi.z);
        s.lo = {std::max(a.x, box.lo.x), std::max(a.y, box.lo.z)}; const vec2 hi{std::min(c.x, box.hi.x), std::min(c.y, box.hi.z)}; s.size = {hi.x - s.lo.x, hi.y - s.lo.y}; if (s.size.x < .3f || s.size.y < .3f) continue;
        const bool big = s.size.x > 8.f; s.panes = big ? vec2{6, 4} : vec2{3, 2}; s.layer = (f32)g_shafts.size(); s.power = MOON_GAIN * (big ? .4f : 1.f) * moon->color.x / length2(mid - s.lamp);
        vec3 q[4]; for (int k = 0; k < 4; k++) q[k] = {k == 1 || k == 2 ? hi.x : s.lo.x, s.y, k >= 2 ? hi.y : s.lo.y}; const vec3 inside{s.lo.x + s.size.x * .5f, s.y, s.lo.y + s.size.y * .5f}; for (int k = 0; k < 4; k++) s.side[k] = plane_through(s.lamp, q[k], q[(k + 1) & 3], inside);
        aabb all; for (const vec3& v : q) { all.add(v); all.add(s.lamp + (v - s.lamp) * ((s.lamp.y - ground) / (s.lamp.y - v.y))); } s.mid = all.center(); s.round = length(all.half()); g_shafts.push_back(s);
        for (u32 y = 0; y < SHAFT_H; y++) for (u32 x = 0; x < SHAFT_W; x++) {
            const vec3 p{s.lo.x + s.size.x * ((f32)x + .5f) / SHAFT_W, s.y, s.lo.y + s.size.y * ((f32)y + .5f) / SHAFT_H}, d = normalize(p - s.lamp); f32 t = 0; vec3 n; const f32 far = (s.y - ground) / -d.y; ends.push_back(half_of(w.ray(p, d, far, t, n) ? p.y + d.y * t : ground - .5f)); }
    }
    if (g_shafts.empty()) return;
    ImageDesc d{VK_FORMAT_R16_SFLOAT, SHAFT_W, SHAFT_H}; d.layers = (u32)g_shafts.size(); d.array_view = true; d.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = "where moonlight ends"; g_ends = img_create(d);
    std::vector<UploadRegion> all; for (u32 k = 0; k < d.layers; k++) all.push_back({0, k, SHAFT_W, SHAFT_H, 1, (const u8*)(ends.data() + k * SHAFT_W * SHAFT_H), SHAFT_W * SHAFT_H * 2}); upload_image(g_ends, all); upload_flush();
}
static void map(bool loaded) {
    g_shafts.clear(); g_headlights.clear(); g_head_group.clear(); g_beams = g_shaft_count = 0; if (g_ends) img_destroy(g_ends);
    if (!loaded || R.map.file.colliders.empty()) return;
    BoxWorld w; for (const MapCollider& c : R.map.file.colliders) if (c.flags & COL_BLOCKS_SIGHT) w.boxes.push_back({{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, std::cos(c.yaw), std::sin(c.yaw)});
    w.build(); find_shafts(w);
    for (const GpuLight& l : R.map.lights) {                // narrow lamps of the level: cars with their headlights on
        if (!(l.flags & LF_SPOT) || l.group == 0 || l.cos_outer < .86f) continue;
        GpuBeam b{}; b.pos = l.pos; b.dir = l.dir; b.cos_outer = l.cos_outer; b.cos_scale = l.cos_scale; b.color = l.color * HEADLIGHT_GAIN; b.soften = .35f; b.shadow = -1; b.reach = l.radius; f32 t; vec3 n; if (w.ray(l.pos + l.dir * .1f, l.dir, l.radius, t, n)) b.reach = std::max(1.f, t); g_headlights.push_back(b); g_head_group.push_back((u8)l.group);
    }
}

// ---- every frame ----
static void frame(FrameCtx& f) {
    Globals& g = *f.g; g_beams = g_shaft_count = 0; g.tex_haze = g.tex_air = 0; if (!g_volume) return;
    g.tex_haze = g_volume.tex; g.tex_air = g_cone[1].tex; if (g.fog_density <= 0 || g.debug != DBG_OFF) { g.tex_haze = g.tex_air = 0; return; }
    static std::vector<std::pair<f32, GpuBeam>> list; list.clear();
    for (u32 i = 0; i < g.moving_lights; i++) {
        const GpuLight& l = f.lights[i]; if ((l.flags & (LF_VOLUMETRIC | LF_SPOT)) != (LF_VOLUMETRIC | LF_SPOT)) continue;
        GpuBeam b{}; b.pos = l.pos; b.reach = l.radius; b.dir = l.dir; b.cos_outer = std::max(l.cos_outer, .2f); b.cos_scale = l.cos_scale; const bool hand = l.flags & LF_SOFT_NEAR; b.color = l.color * (TORCH_GAIN * (hand ? .57f : 1.f)); b.soften = hand ? 1.5f : .5f; b.shadow = l.shadow; const f32 away = dist(l.pos, g.cam); b.own = away < .8f ? 1.f : 0.f; if (b.own > 0) b.color = b.color * .2f;
        else { const f32 into_eye = sat((dot(normalize(g.cam - l.pos), l.dir) - b.cos_outer) * l.cos_scale); b.color = b.color * lerpf(1.f, .06f, smooth01(sat(into_eye * 2.5f)) * sat(1.6f / (1.f + away * away / 200.f))); }      // whoever looks into a lamp close by sees a bright spot with a glow around it (the game draws it), not a white wall of fog
        list.push_back({b.own > 0 ? -1.f : away, b});
    }
    for (size_t i = 0; i < g_headlights.size(); i++) { GpuBeam b = g_headlights[i]; b.color = b.color * g.group_light[g_head_group[i]].xyz(); const f32 away = dist(b.pos, g.cam); if (away < 70.f && brightest(b.color) > .01f && sphere_in(f.planes, 5, b.pos + b.dir * (b.reach * .5f), b.reach * .6f)) list.push_back({away + 8.f, b}); }
    std::sort(list.begin(), list.end(), [](const auto& a, const auto& b) { return a.first < b.first; }); if (list.size() > MAX_BEAMS) list.resize(MAX_BEAMS);
    if (!list.empty()) if (GpuBeam* o = frame_alloc_t<GpuBeam>(list.size(), g_beam_list)) { for (auto& [d, b] : list) *o++ = b; g_beams = (u32)list.size(); }
    GpuShaft* o = g_shafts.empty() || brightest(g.group_light[0].xyz()) <= .001f ? nullptr : frame_alloc_t<GpuShaft>(g_shafts.size(), g_shaft_list); if (o) for (const GpuShaft& s : g_shafts) if (sphere_in(f.planes, 5, s.mid, s.round)) { *o++ = s; g_shaft_count++; }
    if (!g_beams && !g_shaft_count) g.tex_air = 0;
}
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::ScreenLight || !g_volume) return;
    if (!f.g->tex_haze) { for (Image* i : {&g_volume, &g_cone[1]}) if (i->state.layout == VK_IMAGE_LAYOUT_UNDEFINED) Barriers(f.cmd).add(*i, use::sample, true); return; }
    VkCommandBuffer c = f.cmd; PassScope ps(c, "haze"); PushAir p{}; Barriers(c).add(g_volume, use::storage, true).add(g_cone[0], use::storage, true); p.dst = g_volume.img; p.nx = g_volume.w; p.ny = g_volume.h_; p.nz = g_volume.d; bind(c, g_volume_pipe); push(c, p); dispatch_px(c, p.nx, p.ny);
    if (f.g->tex_air) {                                     // an empty list gets some other address that exists: drivers may read the first entry before the loop asks how many there are, and the software driver crashes at address 0
        p.dst = g_cone[0].img; p.nx = g_cone[0].w; p.ny = g_cone[0].h_; p.beams = g_beams ? g_beam_list : R.inst.addr; p.beam_count = g_beams; p.shafts = g_shaft_count ? g_shaft_list : R.inst.addr; p.shaft_count = g_shaft_count; p.blocked = g_ends.tex; p.steps = R.set.volumetrics == 0 ? 5 : R.set.volumetrics == 1 ? 6 : R.set.volumetrics == 2 ? 8 : 12; bind(c, g_beam_pipe); push(c, p); dispatch_px(c, p.nx, p.ny);
        Barriers(c).add(g_cone[0], use::comp).add(g_cone[1], use::storage, true); p.src = g_cone[0].tex; p.dst = g_cone[1].img; bind(c, g_soft_pipe); push(c, p); dispatch_px(c, p.nx, p.ny);
    }
    Barriers(c).add(g_volume, use::sample).add(g_cone[1], use::sample, !f.g->tex_air);
}
static bool start() { g_volume_pipe = pipe_compute("vol_air.comp"); g_beam_pipe = pipe_compute("vol_beams.comp"); g_soft_pipe = pipe_compute("vol_soft.comp"); return g_volume_pipe.h && g_beam_pipe.h && g_soft_pipe.h; }
static void stop() { map(false); }
static void size(bool create) {
    for (Image* i : {&g_volume, &g_cone[0], &g_cone[1]}) if (*i) img_destroy(*i);
    if (!create) return;
    const int q = std::clamp((int)R.set.volumetrics, 0, 3); constexpr u32 CELLS[4][2] = {{80, 48}, {120, 56}, {160, 64}, {192, 80}};      // across the picture, in depth
    const u32 across = CELLS[q][0]; ImageDesc d{VK_FORMAT_R16G16B16A16_SFLOAT, across, std::max(8u, (u32)std::lround((f32)across * (f32)R.h / (f32)R.w))}; d.d = CELLS[q][1]; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "haze"; g_volume = img_create(d);
    ImageDesc h{FMT_HDR, (u32)(R.w + 1) / 2, (u32)(R.h + 1) / 2}; h.usage = VK_IMAGE_USAGE_STORAGE_BIT; h.name = "light in the air"; for (Image& i : g_cone) i = img_create(h);
}
const Part part_air{"haze", start, stop, size, nullptr, map, frame, pass};
} // namespace bf
