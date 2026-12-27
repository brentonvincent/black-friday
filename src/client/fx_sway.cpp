// Black Friday - lamps, signs and banners that swing when a shell hits the store.
// The map shows them as long as they hang still. While they move, their copy in the map is hidden (Scene::hidden) and they are drawn here, on the same hooks. All of them start and all of them go back
// into the map at the same moment, because every change of that list costs the renderer a new picture of the store for its reflections. The light of the lamps is baked and cannot swing: the three lamps
// next to you get a beam of their own for as long as they do, and the baked light gives way a little. The rods that carry the walkways are held at both ends: they do not swing, they bend
// in the middle like a plucked string. For that they are drawn in two parts (fx_rod_*, art/fx/rods.py) that meet at the turnbuckle.
#include "client/fx_sway.h"
#include "client/world_internal.h"
namespace bf {
namespace {
constexpr f32 REACH = 36.f, WIDEST = .17f, STILL = .006f, ROCKS = 6.6f;        // meters around a tank shell in which things swing; how far the nearest go (radians); less than this nobody sees; how fast a lamp tilts between its chains
struct Piece { u32 instance = 0; MeshId mesh = 0; mat4 rest; vec4 tint{1, 1, 1, 1}; f32 glow = 1; };
struct Swing {                                              // one direction of a pendulum: how far it is out, how fast it moves
    f32 x = 0, v = 0; void step(f32 w, f32 tau, f32 dt) { const f32 c = std::cos(w * dt), s = std::sin(w * dt), k = std::exp(-dt / tau), a = x; x = k * (a * c + v / w * s); v = k * (v * c - a * w * s); }        // exact, whatever dt is
    f32 widest(f32 w) const { return std::sqrt(x * x + v * v / (w * w)); }
    void hold(f32 w, f32 most) { const f32 m = w * std::sqrt(std::max(0.f, most * most - x * x)); v = clampf(v, -m, m); }       // several blows one after the other: never farther out than this
};
constexpr f32 ROD_WIDEST = .055f, ROD_STILL = .003f, ROD_RATE = 25.f, CUT = 1.71f;                   // rods count in meters: so far the turnbuckle goes out, less than this nobody sees; four times a second; height of the turnbuckle
enum Kind : u8 { Lamp, Sign, Banner, Rod };
struct Hanging {
    Piece body, line[2]; int lines = 0; Kind kind = Lamp; vec3 top, hook, along; f32 rate = 2, lit = 1; int group = 0; bool on = false;      // top: what it turns around. hook: where the thing itself begins. along: its long side. lit: 0 inside a black spot
    Swing across, sideways, rock; vec3 kick; f32 wait = 0;  // kick: on its way, arrives after `wait`
    f32 widest() const { return std::max(across.widest(rate), sideways.widest(rate)); } bool quiet() const { return length2(kick) <= 0 && widest() < (kind == Rod ? ROD_STILL : STILL) && rock.widest(ROCKS) < STILL; }
};
std::vector<Hanging> all; u64 known_map = 0; bool known = false; int moving = 0;

vec3 top_of(MeshId m, const mat4& x) { return mul_point(x, {0, std::max(0.f, gfx_mesh_info(m).bounds.hi.y), 0}); }
Piece piece(const MapFile& f, u32 i) { const MapInstance& q = f.instances[i]; return {i, gfx_mesh(f.meshes[q.mesh]), map_xform(q), {q.tint[0], q.tint[1], q.tint[2], 1}, q.tint[3]}; }
quat turned(vec3 toward, f32 angle) { return quat_axis(cross(vec3{0, -1, 0}, toward), angle); }     // what hangs below the hook moves toward `toward`
mat4 about(vec3 p, quat q) { return mat_translate(p) * mat_from_quat(q) * mat_translate(-p); }

void know(const MapData* m) {
    const u64 is = m ? m->hash : 0; if (known && is == known_map) return;
    known = true; known_map = is; all.clear(); moving = 0; MapFile f; if (!m || m->name.empty() || m->name == "test" || !mapfile_load(m->name.c_str(), f)) return;
    std::vector<u32> chains, cables; auto name = [&](u32 i) { const u32 n = f.instances[i].mesh; return n < f.meshes.size() ? std::string_view(f.meshes[n]) : std::string_view(); };
    for (u32 i = 0; i < f.instances.size(); i++) { if (name(i) == "arch_lamp_chain") chains.push_back(i); else if (name(i) == "arch_sign_cable") cables.push_back(i); }
    for (u32 i = 0; i < f.instances.size(); i++) {
        const std::string_view n = name(i); const bool lamp = n == "lamp_highbay", sign = n.starts_with("sign_dept_") || n.starts_with("sign_aisle_"), rod = n.starts_with("arch_walk_rod"); if (!lamp && !sign && !rod && n != "banner_blackfriday") continue;
        Hanging h; h.kind = lamp ? Lamp : sign ? Sign : rod ? Rod : Banner; h.body = piece(f, i); h.group = (int)f.instances[i].light_group; h.hook = h.body.rest.pos(); h.along = mul_dir(h.body.rest, {1, 0, 0}); if (std::fabs(h.along.y) > .2f || mul_dir(h.body.rest, {0, 1, 0}).y < .95f) continue;       // the two that hang by one chain already are part of the ruin
        h.along = normalize(vec3{h.along.x, 0, h.along.z}); h.top = lamp ? h.hook : top_of(h.body.mesh, h.body.rest); auto line = [&](u32 c) { h.line[h.lines] = piece(f, c); h.top.y = std::max(h.top.y, top_of(h.line[h.lines].mesh, h.line[h.lines].rest).y); h.lines++; };
        if (lamp) { for (u32 c : chains) if (h.lines < 1 && length2(map_xform(f.instances[c]).pos() - h.hook) < .01f) line(c); }
        if (sign) { for (u32 c : cables) if (const vec3 p = map_xform(f.instances[c]).pos(); h.lines < 2 && dist_xz(p, h.hook) < 1.2f && std::fabs(p.y - h.hook.y) < .35f) line(c); }
        if (rod) {                                          // upper part: body, lower part: line. When the map has new rods and these are still the old ones they rather stay still
            const MeshId high = gfx_mesh(std::string("fx_rod") + std::string(n.substr(n.rfind('_')))), low = gfx_mesh("fx_rod_low"); if (std::fabs(gfx_mesh_info(high).bounds.hi.y - gfx_mesh_info(h.body.mesh).bounds.hi.y) > .02f || std::fabs(gfx_mesh_info(low).bounds.hi.y - CUT) > .02f) continue;
            h.body.mesh = high; h.line[0] = h.body; h.line[0].mesh = low; h.lines = 1; h.hook = h.top; h.rate = ROD_RATE * (.93f + .14f * world::hash1(i)); all.push_back(h); continue;
        }
        const f32 low = mul_point(h.body.rest, {0, gfx_mesh_info(h.body.mesh).bounds.lo.y, 0}).y, len = std::max(.45f, h.top.y - lerpf(h.hook.y, low, .5f)); h.rate = std::sqrt(9.81f / len) * (h.kind == Banner ? .8f : 1.f); all.push_back(h);       // cloth is held back by the air
    }
}
}

int sway_push(vec3 at, f32 power, vec3 eye, std::span<vec3> dust) {
    if (!(power > 0) || !std::isfinite(at.x + at.y + at.z)) return 0;
    const f32 reach = REACH * lerpf(.35f, 1.f, sat(power)); int n = 0; std::vector<std::pair<f32, const Hanging*>> near;
    for (Hanging& h : all) {
        const bool rod = h.kind == Rod; const vec3 d = (rod ? h.body.rest.pos() : h.hook) - at; const f32 m = length(d), k = power * std::pow(sat(1.25f - m / (rod ? reach * .42f : reach)), 1.5f), away = dist(h.hook, eye); if (k < .06f) continue;
        const u32 seed = (u32)std::lround(h.hook.x * 2.f) * 73856093u ^ (u32)std::lround(h.hook.z * 2.f) * 19349663u ^ (u32)std::lround(at.x * 7.f); const vec3 flat{d.x, 0, d.z}, stray{world::hash1(seed), 0, world::hash1(seed + 1)}, dir = normalize((length2(flat) > .01f ? normalize(flat) : vec3{1, 0, 0}) + stray * .55f);        // the two sides of a banner get the same number
        h.kick += dir * (k * (.95f + .25f * world::hash1(seed + 2)) * (h.kind == Banner ? 1.7f : h.kind == Sign ? .8f : 1.f)); h.wait = m / 150.f; if (!h.on) { h.on = true; moving++; }
        if (k > .22f && away < 26.f && h.kind != Banner && !rod) near.push_back({away, &h});
    }
    std::sort(near.begin(), near.end(), [](const auto& a, const auto& b) { return a.first < b.first; }); for (const auto& q : near) if (n < (int)dust.size()) dust[(size_t)n++] = q.second->hook;
    return n;
}
void sway_still() { for (Hanging& h : all) { h.on = false; h.across = h.sideways = h.rock = {}; h.kick = {}; h.wait = 0; } moving = 0; }
SwayNow sway_now() { SwayNow r; r.things = (int)all.size(); r.moving = moving; for (const Hanging& h : all) if (h.on) { f32& most = h.kind == Rod ? r.bent : r.widest; most = std::max(most, h.widest()); r.rods += h.kind == Rod; } return r; }
void sway_step(const Sim& s, f32 dt) {
    know(s.map); if (!moving) return;
    bool still = true; for (Hanging& h : all) if (h.on) {
        if (length2(h.kick) > 0 && (h.wait -= dt) <= 0) {   // the blow arrives. A push at the lowest point: it gives speed, not place
            const vec3 across = normalize(cross(h.along, vec3{0, 1, 0})); const f32 a = clampf(dot(h.kick, across), -1.6f, 1.6f), b = clampf(dot(h.kick, h.along), -1.6f, 1.6f);
            if (h.kind == Rod) { h.across.v += clampf(a * 2.4f, -1.f, 1.f) * ROD_WIDEST * h.rate; h.sideways.v += clampf(b * 2.4f, -1.f, 1.f) * ROD_WIDEST * h.rate; h.kick = {}; h.wait = 0; } else { h.across.v += a * WIDEST * h.rate; if (h.kind != Banner) h.sideways.v += b * WIDEST * .7f * h.rate; if (h.kind == Lamp) h.rock.v += .10f * ROCKS * std::copysign(std::min(1.f, length(h.kick)), b); h.kick = {}; h.wait = 0; }
        }
        const f32 tau = h.kind == Rod ? .85f : 2.2f, most = h.kind == Rod ? ROD_WIDEST * 1.3f : .40f; h.across.hold(h.rate, most); h.sideways.hold(h.rate, most); h.across.step(h.rate, tau, dt); h.sideways.step(h.rate, tau, dt); h.rock.step(ROCKS, 1.5f, dt); h.lit = 1.f - sim_blackness(s, h.hook); still &= h.quiet();
    }
    if (still) sway_still();
}
void sway_draw(const View& v, Scene& out) {
    if (!moving) return;
    struct Near { f32 d; const Hanging* h; vec3 pos, down; }; std::vector<Near> lit; const vec3 ahead = rotate(v.rot, {0, 0, -1});
    for (size_t i = 0; i < all.size(); i++) {
        const Hanging& h = all[i]; if (!h.on) continue;
        const vec3 beside = normalize(cross(h.along, vec3{0, 1, 0})); const quat swing = turned(h.along, h.sideways.x) * turned(beside, h.across.x); mat4 body, line[2];
        if (h.kind == Rod) {                                // both parts turn about their held end until they meet again beside the place where they were
            const f32 up = 1.f / std::max(.2f, h.top.y - h.body.rest.pos().y - CUT), down = 1.f / CUT; body = about(h.top, turned(h.along, h.sideways.x * up) * turned(beside, h.across.x * up)) * h.body.rest; line[0] = about(h.body.rest.pos(), turned(h.along, -h.sideways.x * down) * turned(beside, -h.across.x * down)) * h.body.rest;
        } else if (h.kind == Sign && h.lines) {                    // two cables of the same length: along its long side the sign stays level
            vec3 moved; for (int k = 0; k < h.lines; k++) { line[k] = about(top_of(h.line[k].mesh, h.line[k].rest), swing) * h.line[k].rest; if (!k) moved = line[k].pos() - h.line[k].rest.pos(); } body = mat_translate(moved) * about(h.hook, turned(beside, h.across.x)) * h.body.rest;
        } else { const mat4 x = about(h.top, swing); for (int k = 0; k < h.lines; k++) line[k] = x * h.line[k].rest; body = x * about(h.hook, turned(h.along, h.rock.x)) * h.body.rest; }
        const f32 level = world::lamp_level(h.group) * h.lit; auto show = [&](const Piece& p, const mat4& x, u32 part) { if (!part || h.kind != Rod) out.hidden.push_back(p.instance); if (!p.mesh) return; DrawItem& d = out.moving(p.mesh, x, scene_key(KeyKind::Fixture, 0x4000u | (u32)i, part), DRAW_NO_SHADOW); d.tint = p.tint; d.emissive = p.glow * level; };
        show(h.body, body, 0); for (int k = 0; k < h.lines; k++) show(h.line[k], line[k], 1 + (u32)k);
        if (h.kind == Lamp && h.body.glow > .1f && level > .25f) { const vec3 at = mul_point(body, {0, -.22f, 0}), to = at - v.eye, flat{to.x, 0, to.z}; lit.push_back({length(flat) + (dot(flat, vec3{ahead.x, 0, ahead.z}) < -4.f ? 9.f : 0.f), &h, at, normalize(mul_dir(body, {0, -1, 0}))}); }
    }
    // The light. The beam takes the place of a part of what is baked on the floor: it does not get brighter in here, the light only starts to move
    std::sort(lit.begin(), lit.end(), [](const Near& a, const Near& b) { return a.d < b.d; }); int shadows = 0; for (const Light& l : out.lights) shadows += l.flags & LIGHT_SHADOW ? 1 : 0; f32 dim[LIGHT_GROUPS] = {};
    for (size_t k = 0; k < lit.size() && k < 3; k++) {
        const Near& q = lit[k]; const f32 share = sat(q.h->widest() / WIDEST * 1.6f) * sat((24.f - q.d) / 8.f) * q.h->lit; if (share < .02f) continue;
        Light l; l.type = LightType::Spot; l.flags = k == 0 && shadows < 2 && gfx_settings().effects > 0 ? LIGHT_SHADOW : 0; l.pos = q.pos; l.dir = q.down; l.color = out.frame.group_light[(size_t)q.h->group]; l.intensity = 34.f * share; l.radius = 13.f; l.cos_inner = std::cos(24.f * DEG); l.cos_outer = std::cos(50.f * DEG); l.source_radius = .12f;
        out.lights.push_back(l); dim[q.h->group] = std::max(dim[q.h->group], .16f * share);
    }
    for (int g = 1; g < LIGHT_GROUPS; g++) if (dim[g] > 0) out.frame.group_light[(size_t)g] = out.frame.group_light[(size_t)g] * (1.f - dim[g]);
}
} // namespace bf
