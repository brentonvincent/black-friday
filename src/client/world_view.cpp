// Everything in the store that is not a person: carts and what is in them, things to pick up, claymores, flying grenades, terminals, breaker panels,
// sliding doors, the prize claw, broken skylights. Lamps are in world_lights.cpp, helicopters in world_air.cpp, windows in world_glass.cpp.
// The static store is drawn by the renderer from the map file. Where something has to move or change, its static copy is hidden and drawn here instead.
#include "client/world_internal.h"
#include "ui/words.h"
namespace bf::world {
namespace {
struct Panel { int circuit = -1; u32 instance = ~0u; mat4 x; bool found = false; f32 lever = 0, lever_v = 0, spark = 1, arc = 0, held = 0; CircuitState was = CircuitState::On; };
struct Door { vec3 pos; f32 yaw = 0, width = 3.2f, height = 2.6f, open = 0, v = 0; bool inward = false; int kind = 0, leaves = 2; MeshId leaf = 0; vec3 scale{1, 1, 1}; };       // kind as in DoorState
struct Screen { Interact::Kind kind; int interact = -1; vec3 pos, front; vec3 color; f32 on = 1; };
struct Claw { bool found = false; u32 instance = ~0u; mat4 x; f32 t = -1, idle = 0; };
struct CartLook { TickTrack at; u32 frame = 0; f32 rattle = 0, squash = 0; };
struct Item { const char *mesh, *spare; f32 scale; vec3 color; };
Panel panels[CIRCUITS]; std::vector<Door> doors; std::vector<Screen> screens; Claw claw; std::vector<u32> skylights; std::vector<u32> hidden; CartLook carts[MAX_CARTS]; TickTrack shots[MAX_PROJECTILES]; u16 shot_id[MAX_PROJECTILES] = {}; quat shot_rot[MAX_PROJECTILES]; std::unordered_map<std::string, MeshId> known; Rng rng{9};
bool screens_ready = false; struct Squash { u8 state = 0; bool known = false; f32 t = 9; }; std::vector<Squash> squash;

// what lies in a cart: up to four things from the store, tossed in
struct Load { const char* mesh; vec3 at; f32 yaw, roll, scale; };
constexpr Load LOADS[6][4] = {
    {{"box_c", {.02f, .02f, .10f}, .2f, .05f, 1.05f}, {"box_c", {-.03f, .22f, .06f}, 1.5f, .12f, .9f}, {"box_b", {.0f, .02f, -.20f}, 1.6f, 0, .72f}, {nullptr, {}, 0, 0, 0}},
    {{"box_a", {.0f, .02f, -.05f}, 1.57f, .03f, .86f}, {"flyer_pile", {.02f, .37f, -.02f}, .7f, 0, .42f}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}},
    {{"box_b", {.02f, .02f, .12f}, .1f, 0, .9f}, {"box_c", {-.04f, .02f, -.22f}, 1.2f, .1f, .95f}, {"box_c", {.03f, .29f, .08f}, .6f, .35f, .8f}, {"box_crushed", {-.02f, .20f, -.22f}, .4f, .2f, .42f}},
    {{"box_open", {.0f, .02f, .02f}, 1.57f, .02f, .80f}, {"box_c", {.02f, .12f, .04f}, .5f, .5f, .7f}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}},
    {{"flyer_pile", {.0f, .03f, .0f}, 1.4f, 0, .55f}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}},
    {{nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}, {nullptr, {}, 0, 0, 0}},
};
Item item_of(PickupKind k) {
    switch (k) {
        case PickupKind::Ammo: return {"eq_ammo", "box_c", .5f, {1.f, .72f, .30f}}; case PickupKind::Cash: return {"eq_cash", "box_c", .35f, {.35f, 1.f, .45f}}; case PickupKind::Drink: return {"eq_drink", "box_c", .35f, {.30f, .80f, 1.f}};
        case PickupKind::Plate: return {"eq_plate", "box_c", .6f, {.55f, .75f, 1.f}}; case PickupKind::Medicine: return {"eq_pills", "box_c", .35f, {1.f, .45f, .42f}}; case PickupKind::Bolt: return {"eq_bolt", "", 1, {1.f, .85f, .55f}}; case PickupKind::Shield: return {"shield_riot", "box_c", 1.f, {.55f, .80f, 1.f}}; default: return {"", "", 1, {1, 1, 1}};
    }
}
void sparks(vec3 pos, vec3 dir, int n) { fx_sparks(pos, dir, n); }
// A gun on the floor lies on its side. In its first moments it still falls out of the hands.
void draw_floor_gun(const Pickup& p, int i, f32 d, bool ammo, Scene& out) {
    static MeshId mesh[(int)WeaponId::COUNT] = {}; static bool asked = false; if (!asked) { asked = true; for (int k = 1; k < (int)WeaponId::COUNT; k++) if (weapon_ready((WeaponId)k)) { const std::string one = std::string(WEAPONS[k].mesh) + "_world"; mesh[k] = mesh_or(one.c_str(), WEAPONS[k].mesh); } }
    const MeshId m = mesh[(int)p.gun.id]; if (!m) return;
    const f32 turn = (f32)p.id * 2.4f, k = sat((sim_gun_lies_for(p.gun) - p.ttl) / .42f), fall = k * k; const quat q = slerp(quat_yaw_pitch_roll(turn + .6f, -.5f, 0), quat_yaw_pitch_roll(turn, 0, p.gun.id == WeaponId::SpinCycle ? 0.f /* it stands on its tub */ : p.id & 1 ? 1.52f : -1.52f), fall);
    const aabb b = gfx_mesh_info(m).bounds; const vec3 mid = rotate(q, b.center()); f32 low = 1e9f; for (int c = 0; c < 8; c++) low = std::min(low, rotate(q, vec3{c & 1 ? b.hi.x : b.lo.x, c & 2 ? b.hi.y : b.lo.y, c & 4 ? b.hi.z : b.lo.z}).y);
    DrawItem& it = out.moving(m, mat_trs(p.pos + vec3{-mid.x, 1.05f * (1.f - fall) - low - .015f, -mid.z}, q), scene_key(KeyKind::Pickup, (u32)i));
    if (d < 6.f && k >= 1) { it.flags |= DRAW_OUTLINE | DRAW_OUTLINE_SEEN; it.outline = ammo ? vec3{1.f, .72f, .30f} : vec3{.72f, .78f, .85f}; it.outline_strength = (ammo ? .8f : .4f) * (1.f - d / 6.f); }          // amber: rounds for one of my guns, like the ammo box
}

void draw_carts(const Sim& s, const View& v, Scene& out) {
    MeshId m = mesh_or("cart"); if (!m) return;
    static vec3 basket{0, .49f, -.03f}; static bool asked = false; if (!asked) { asked = true; quat q; gfx_socket(m, "basket", basket, q); }
    for (int i = 0; i < MAX_CARTS; i++) {
        const Cart& c = s.carts[i]; CartLook& l = carts[i]; if (!c.active) { l.at.any = false; continue; }
        l.at.push(s.tick, c.body.pos, c.body.yaw); f32 speed = length(vec3{c.body.vel.x, 0, c.body.vel.z}); l.rattle = damp(l.rattle, sat(speed / 5.f), 6.f, out.dt); l.squash = std::max(0.f, l.squash - out.dt * 3.f);
        vec3 p = l.at.pos(v.alpha); f32 yaw = l.at.angle(v.alpha); f64 t = out.time * 31.0; f32 r = l.rattle * .010f + l.squash * .05f; quat q = quat_yaw_pitch_roll(yaw + r * .6f * noise(t, 300 + i), r * noise(t, 340 + i), r * noise(t, 380 + i)); p.y += .006f * l.rattle * std::fabs(noise(t, 420 + i));
        mat4 x = mat_trs(p, q); u32 key = scene_key(KeyKind::Cart, (u32)i); out.moving(m, x, key);
        const Load* load = LOADS[c.cargo % 6]; for (int k = 0; k < 4 && load[k].mesh; k++) if (MeshId b = mesh_or(load[k].mesh)) out.moving(b, x * mat_trs(basket + load[k].at, quat_yaw_pitch_roll(load[k].yaw, 0, load[k].roll), {load[k].scale, load[k].scale, load[k].scale}), key + 1 + (u32)k, DRAW_NO_SHADOW);
    }
}
// Things that change the way (game/blocks.h): pallets and boxes a tank rolls flat, later shutters and panes. The map file does not hold them. Whatever gives way squashes for a moment and throws up dust.
void draw_blocks(const Sim& s, const View& v, Scene& out) {
    const std::vector<MapBlock>& all = blocks_of(s); if (squash.size() != all.size()) squash.assign(all.size(), {});
    for (size_t i = 0; i < all.size(); i++) {
        const MapBlock& b = all[i]; Squash& q = squash[i]; const u8 now = block_state(s, (int)i); const vec3 foot = b.box.center - vec3{0, b.box.half.y, 0};
        if (q.state != now) { if (q.known && now != BLOCK_SHUT && dist(foot, v.eye) < 60.f) { q.t = 0; fx_dust(b.box.center, b.box.half, now == BLOCK_OPEN ? 1.f : .4f); } q.state = now; q.known = true; }
        q.known = true; q.t += out.dt; const MeshId m = mesh_or(b.mesh[std::min<size_t>(now, 2)].c_str()); if (!m) continue;
        const f32 give = now == BLOCK_SHUT ? 0.f : std::exp(-q.t * 9.f); DrawItem& it = out.moving(m, mat_trs(foot, quat_yaw(b.box.yaw), {1.f + .10f * give, 1.f + (now == BLOCK_OPEN ? 1.4f : .25f) * give, 1.f + .10f * give}), scene_key(KeyKind::Fixture, 1000u + (u32)i)); (void)it;
    }
}
void draw_claymore(Scene& out, const mat4& x, bool armed, u32 key, u32 seed) {
    MeshId m = mesh_or("eq_claymore", "box_c"); f32 k = mesh_or("eq_claymore") ? 1.f : .55f; if (m) out.moving(m, x * mat_scale({k, k, k}), key);
    static vec3 led{0, .13f, -.02f}; static bool asked = false; if (!asked && m && mesh_or("eq_claymore")) { asked = true; quat q; gfx_socket(m, "sensor", led, q); }
    vec3 at = mul_point(x, led); bool on = armed ? std::fmod(out.time * 1.6 + seed * .37, 1.0) < .5 : std::fmod(out.time * 7.0, 1.0) < .5; if (on) glow(out, at, .05f, {1.f, .10f, .05f}, 1.8f);
}
// Where a claymore blows: three red lines low over the floor and the rim of the wedge between them, as far as the blast reaches. A wall that would stop it ends them.
struct Wedge { vec3 at; f32 yaw = 99; vec3 end[11]; }; Wedge wedges[MAX_PLACED + 1];
void draw_wedge(const Sim& s, const View& v, Scene& out, Wedge& w, vec3 at, f32 yaw, f32 strength) {
    if (dist(at, v.eye) > 45.f) return;
    if (w.yaw != yaw || dist(w.at, at) > .004f) { w.at = at; w.yaw = yaw; for (int i = 0; i <= 10; i++) { const vec3 d = dir_from_yaw_pitch(yaw + CLAY_WEDGE * ((f32)i / 5.f - 1.f), 0), from = at + vec3{0, .12f, 0}; const RayHit h = s.world.ray(from, d, CLAY_REACH_M, COL_BLOCKS_MOVE); w.end[i] = at + vec3{0, .05f, 0} + d * (h.hit ? std::max(.1f, h.t - .05f) : CLAY_REACH_M); } }
    auto line = [&](vec3 a, vec3 b, f32 wide, f32 k) { Beam q; q.a = a; q.b = b; q.width = wide; q.color = {1.f, .06f, .035f, k * strength}; q.tex = fx_sprite("glow"); out.beams.push_back(q); };
    for (int i = 0; i <= 10; i++) { if (i % 5 == 0) line(at + vec3{0, .05f, 0}, w.end[i], .022f, .60f); if (i && std::fabs(dist(at, w.end[i]) - dist(at, w.end[i - 1])) < 1.2f) line(w.end[i - 1], w.end[i], .014f, .32f); }
}
void draw_things(const Sim& s, const View& v, Scene& out) {
    for (int i = 0; i < MAX_PLACED; i++) {
        const Placed& p = s.placed[i]; if (!p.active) continue;
        mat4 x = mat_trs(p.pos, quat_yaw(p.yaw)); if (p.cart >= 0 && p.cart < MAX_CARTS && s.carts[p.cart].active) { const CartLook& l = carts[p.cart]; x = mat_trs(l.at.pos(v.alpha), quat_yaw(l.at.angle(v.alpha))) * mat_translate({0, .62f, -.40f}); } draw_claymore(out, x, p.arm <= 0, scene_key(KeyKind::Placed, (u32)i), p.id);
        const bool rides = p.cart >= 0 && p.cart < MAX_CARTS && s.carts[p.cart].active; if (p.arm <= 0) draw_wedge(s, v, out, wedges[i], mul_point(x, {}), rides ? carts[p.cart].at.angle(v.alpha) : p.yaw, .8f);
    }
    if (const Player& me = s.players[v.me]; !v.third_person && me.active && me.act == Act::Place && me.act_t <= PLACE_HOLD_S + .01f) { vec3 at; f32 yaw; int cart; if (sim_place_spot(s, v.me, at, yaw, cart)) draw_wedge(s, v, out, wedges[MAX_PLACED], at, yaw, 1.5f); }      // before he puts it down he sees where it would point
    if (const Player& me = s.players[v.me]; !v.third_person && me.active && me.act == Act::PlaceSentry && me.act_t <= PLACE_HOLD_S + .01f) {      // the sentry gun turns all the way round, so it is a circle with its three feet. No circle: no room
        vec3 at; f32 yaw; int cart; if (sim_place_spot(s, v.me, at, yaw, cart)) {
            auto line = [&](vec3 a, vec3 b, f32 wide, f32 k) { Beam q; q.a = a; q.b = b; q.width = wide; q.color = {.22f, 1.f, .38f, k}; q.tex = fx_sprite("glow"); out.beams.push_back(q); }; const vec3 o = at + vec3{0, .03f, 0};
            constexpr int N = 28; for (int i = 0; i < N; i++) line(o + dir_from_yaw_pitch((f32)i * TAU / N, 0) * .50f, o + dir_from_yaw_pitch((f32)(i + 1) * TAU / N, 0) * .50f, .024f, .85f);
            for (int k = 0; k < 3; k++) { const vec3 f = dir_from_yaw_pitch(yaw + (f32)k * TAU / 3.f, 0); line(o + f * .10f, o + f * .44f, .030f, .9f); }
        }
    }
    for (int i = 0; i < MAX_PICKUPS; i++) {
        const Pickup& p = s.pickups[i]; if (p.kind == PickupKind::None) continue;
        if (p.ttl > 0 && p.ttl < 5.f && std::fmod(p.ttl * (p.ttl < 2.f ? 6.f : 3.f), 1.f) < .35f) continue;                   // blinks before it is gone
        if (p.kind == PickupKind::Gun) { const Player& me = s.players[v.me]; draw_floor_gun(p, i, dist(p.pos, v.eye), sim_gun_is_ammo(p.gun) && (me.weapons[0].id == p.gun.id || me.weapons[1].id == p.gun.id), out); continue; }
        if (p.kind == PickupKind::Shield && mesh_or("shield_riot")) { characters_floor_shield(s, v, out, i); continue; }      // it lies flat, nobody could take it for one of the small things that float
        Item it = item_of(p.kind); MeshId m = mesh_or(it.mesh, it.spare); f32 ph = (f32)out.time + (f32)p.id * 1.7f, d = dist(p.pos, v.eye), k = mesh_or(it.mesh) ? 1.f : it.scale; bool loose = p.kind != PickupKind::Bolt; vec3 at = p.pos + (loose ? vec3{0, .10f + .035f * std::sin(ph * 1.9f), 0} : vec3{});
        if (m) { DrawItem& q = out.moving(m, mat_trs(at, loose ? quat_yaw(ph * .8f) : quat_yaw_pitch_roll((f32)p.id, -1.2f, 0), {k, k, k}), scene_key(KeyKind::Pickup, (u32)i)); if (d < 7.f) { q.flags |= DRAW_OUTLINE | DRAW_OUTLINE_SEEN; q.outline = it.color; q.outline_strength = .6f * (1.f - d / 7.f); } }
        if (d < 32.f) { glow(out, at + vec3{0, .05f, 0}, .34f, it.color, .28f + .06f * std::sin(ph * 2.6f)); if (d < 12.f) point_light(out, at + vec3{0, .14f, 0}, it.color, .22f, 1.6f); }
    }
    for (int i = 0; i < MAX_PROJECTILES; i++) {
        const Projectile& p = s.projectiles[i]; if (p.kind == ProjKind::None) { shot_id[i] = 0; continue; }
        if (shot_id[i] != p.id) { shot_id[i] = p.id; shots[i] = TickTrack{}; shot_rot[i] = quat_yaw((f32)p.id); }
        shots[i].push(s.tick, p.body.pos); vec3 at = shots[i].pos(v.alpha), vel = p.body.vel; f32 speed = length(vel); u32 key = scene_key(KeyKind::Projectile, (u32)i); const char *name = mesh_or("eq_frag_live") ? "eq_frag_live" : "eq_frag", *spare = "box_c"; f32 k = .16f;
        const bool rocket = p.kind == ProjKind::Rocket || p.kind == ProjKind::SmallRocket, arrow = p.kind == ProjKind::Bolt || p.kind == ProjKind::Dart || rocket; if (rocket) name = p.kind == ProjKind::Rocket && mesh_or("eq_rocket") ? "eq_rocket" : mesh_or("eq_rocket_small") ? "eq_rocket_small" : "eq_bolt"; else if (p.kind == ProjKind::Bolt) name = "eq_bolt"; else if (p.kind == ProjKind::Dart) name = "eq_dart"; else if (p.kind == ProjKind::SmokeCan) name = mesh_or("eq_smoke_live") ? "eq_smoke_live" : "eq_smoke"; else if (p.kind == ProjKind::MortarShell || p.kind == ProjKind::Bomb) k = 1.6f;
        if (arrow) { if (!p.stuck && speed > .5f) shot_rot[i] = quat_from_to({0, 0, -1}, vel); } else if (!p.body.resting && !p.stuck) shot_rot[i] = normalize(quat_axis(normalize(vec3{vel.z, .3f * speed, -vel.x} + vec3{.01f, 0, 0}), speed * 2.2f * out.dt) * shot_rot[i]);
        MeshId m = mesh_or(name, spare); f32 z = mesh_or(name) ? (p.kind == ProjKind::MortarShell || p.kind == ProjKind::Bomb ? 3.f : 1.f) : k; if (m) out.moving(m, mat_trs(at, shot_rot[i], {z, z, z}), key);
        if (p.kind == ProjKind::Frag) { if (std::fmod(p.fuse * (p.fuse < 1.f ? 9.f : 4.f), 1.f) < .5f) glow(out, at + vec3{0, .05f, 0}, .07f, {1.f, .12f, .05f}, 1.6f); }
        else if (p.kind == ProjKind::Dart) { f32 f = p.stuck ? .6f + .4f * std::sin((f32)out.time * 60.f) : 1.f; const f32 far = sat((dist(at, v.eye) - .5f) / 3.f); glow(out, at, .28f * far, {.35f, .95f, 1.f}, 2.2f * f * far); point_light(out, at, {.35f, .95f, 1.f}, 6.f * f, 5.f); }        // small right in front of the eyes: it must not hide whom you shoot at
        else if (p.kind == ProjKind::Bomb || p.kind == ProjKind::MortarShell || rocket) glow(out, at, .5f, {1.f, .6f, .3f}, 1.2f);
    }
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.active && p.marking) {                        // the spot a player is choosing for a call-in
        CallinId id = p.callins[0] != CallinId::None && CALLINS[(int)p.callins[0]].needs_target ? p.callins[0] : p.callins[1]; f32 r = id == CallinId::Airstrike ? BLASTS[(int)Boom::Airstrike].radius : BLASTS[(int)Boom::Mortar].radius; vec4 c = i == v.me ? vec4{1.f, .55f, .12f, .9f} : vec4{.3f, .85f, 1.f, .7f};
        ring(out, p.mark_pos, r, (f32)out.time * .7f, c, .05f, 20); ring(out, p.mark_pos, .28f, -(f32)out.time * 1.5f, c, .035f, 3); Beam b; b.a = p.mark_pos; b.b = p.mark_pos + vec3{0, 2.4f, 0}; b.width = .03f; b.color = {c.x, c.y, c.z, .35f}; b.tex = fx_sprite("glow"); out.beams.push_back(b);
    }
}
// A panel is found by ear and eye: small green lamp while all is well, amber stutter while the circuit fails. When it is dead the lamp becomes a green beacon that washes over the wall and
// the ceiling, so in a dark department green always means "here is a breaker you can reset". Red: the street power is cut and the panel is dead for now. Plus sparks and a hanging lever.
void draw_panels(const Sim& s, const View& v, Scene& out) {
    MeshId body = mesh_or("breaker_panel"), lever = mesh_or("breaker_lever"), lamp = mesh_or("breaker_lamp"); static u64 mask = 0; static vec3 at_lever{.225f, 1.12f, -.09f}, at_lamp{0, 1.8f, -.125f};
    if (!mask && body) { mask = ~0ull; const MeshInfo& i = gfx_mesh_info(body); for (size_t k = 0; k < i.submeshes.size() && k < 64; k++) if (i.submeshes[k] == "breaker_lever" || i.submeshes[k] == "breaker_lamp") mask &= ~(1ull << k); quat q; gfx_socket(body, "lever", at_lever, q); gfx_socket(body, "lamp", at_lamp, q); }
    for (int c = 0; c < CIRCUITS; c++) {
        Panel& p = panels[c]; if (!p.found) continue;
        const Circuit& q = s.circuits[c]; f32 dt = out.dt; f32 pull = 0; for (const Player& w : s.players) if (w.active && w.use_target >= 0 && w.use_target < (int)s.interacts.size() && s.interacts[w.use_target].kind == Interact::Breaker && s.interacts[w.use_target].circuit == c) pull = std::max(pull, w.use_t);
        if (q.state != p.was) { if (q.state == CircuitState::Off) { p.lever_v = 9.f; p.arc = 1; sparks(mul_point(p.x, at_lever), mul_dir(p.x, {0, .3f, -1}), 26); } if (q.state == CircuitState::On && p.was == CircuitState::Off) { p.arc = .7f; sparks(mul_point(p.x, at_lever), mul_dir(p.x, {0, .5f, -1}), 14); } p.was = q.state; }
        f32 want = q.state == CircuitState::Off ? 1.f - .80f * smooth01(pull) : 0.f; for (f32 left = dt; left > 0; left -= .005f) { f32 h = std::min(left, .005f); p.lever_v += ((want - p.lever) * 420.f - p.lever_v * 21.f) * h; p.lever += p.lever_v * h; if (p.lever > 1.f && p.lever_v > 0) { p.lever = 1.f; p.lever_v *= -.35f; } }
        f64 t = out.time; f32 bright = 1; vec3 color{.10f, 1.f, .22f}; bool dead = q.state == CircuitState::Off, bad = q.state == CircuitState::Failing || q.cut > .02f;
        if (bad) { color = {1.f, .50f, .05f}; bright = noise(t * 15.0, 500 + c) > -.1f ? 1.f : .1f; } const bool cut = dead && sim_power_cut(s); if (cut) { color = {1.f, .07f, .03f}; bright = .55f + .45f * (f32)std::sin(t * 1.9 + c); } else if (dead) { color = {.08f, 1.f, .26f}; bright = .78f + .22f * (f32)std::sin(t * 3.4 + c); if (pull > 0) bright = std::fmod(t * 5.0, 1.0) < .5 ? 1.f : .35f; }
        u32 key = scene_key(KeyKind::Fixture, (u32)c); if (body) out.moving(body, p.x, key).submesh_mask = mask;
        if (lever) out.moving(lever, p.x * mat_trs(at_lever, quat_axis({1, 0, 0}, -2.45f * p.lever)), key + 1);
        vec3 lp = mul_point(p.x, at_lamp + vec3{0, 0, -.03f});
        if (lamp) { DrawItem& d = out.moving(lamp, p.x * mat_translate(at_lamp), key + 2); bool green = (!bad || dead) && !cut; d.tint = green ? vec4{.1f, 4.5f, 2.f, 1} : cut ? vec4{1.f, .16f, .10f, 1} : vec4{1, 1, 1, 1}; d.emissive = green ? 0.f : bright * 1.4f; if (green && !dead) glow(out, lp, .075f, {.15f, 1.f, .30f}, 1.6f); }     // the glass itself glows amber; the green comes from the light in front of it
        glow(out, lp, dead ? .85f : .20f, color, bright * (dead ? 1.6f : .55f)); if (bad && !dead) point_light(out, lp + mul_dir(p.x, {0, 0, -.12f}), color, 3.2f * bright, 6.5f);
        if (dead) { constexpr f32 G1 = 16.f, G2 = 220.f; point_light(out, lp + mul_dir(p.x, {0, .05f, -.45f}), color, (cut ? .45f : 1.f) * G1 * bright, 15.f); out.lights.back().source_radius = 1.5f; out.lights.back().flags |= LIGHT_WALL; out.lights.back().wall = normalize(mul_dir(p.x, {0, 0, -1})); Light up; up.type = LightType::Spot; up.flags = LIGHT_VOLUMETRIC | LIGHT_WALL; up.wall = normalize(mul_dir(p.x, {0, 0, -1})); up.pos = lp + mul_dir(p.x, {0, .25f, -.30f}); up.dir = normalize(mul_dir(p.x, {0, 1.f, -.16f})); up.color = color; up.intensity = (cut ? .35f : 1.f) * G2 * bright; up.radius = 14.f; up.cos_inner = std::cos(7.f * DEG); up.cos_outer = std::cos(30.f * DEG); up.source_radius = .05f; out.lights.push_back(up); }      // seen above the shelves
        if ((dead || bad) && dt > 0) { p.spark -= dt; if (p.spark <= 0) { p.spark = dead ? rng.range(.35f, 2.6f) : rng.range(.15f, .9f); p.arc = rng.range(.4f, 1.f); sparks(mul_point(p.x, at_lever + vec3{rng.range(-.12f, .12f), rng.range(-.15f, .25f), 0}), mul_dir(p.x, {rng.range(-.5f, .5f), rng.range(-.2f, .8f), -1}), 5 + (int)(p.arc * 14.f)); } }
        if (p.arc > .02f) { f32 a = p.arc * (noise(t * 55.0, 520 + c) > -.3f ? 1.f : .2f); point_light(out, mul_point(p.x, at_lever + vec3{0, .1f, -.18f}), {.62f, .80f, 1.f}, 16.f * a, 7.f); glow(out, mul_point(p.x, at_lever + vec3{0, .05f, -.04f}), .5f, {.65f, .82f, 1.f}, 2.f * a); p.arc *= std::exp(-13.f * dt); }
    }
    (void)v;
}
// The rules say how far each door is open (glass doors slide for anyone who comes near, steel doors are pushed or kicked); this shows it. Steel doors hang on their hinges and
// swing away from whoever opens them: kicked in from outside they fly into the store, hit the stop and bounce back a little. While its bell rings, a red lamp flashes above a door. Roll-up doors never move, the map shows them.
void slide_door(Door& d, f32 want, u32 i, Scene& out) {
    d.open = damp(d.open, want, 22.f, out.dt); vec3 right{std::cos(d.yaw), 0, -std::sin(d.yaw)};
    for (int k = 0; k < 2; k++) { f32 side = k ? 1.f : -1.f; out.moving(d.leaf, mat_trs(d.pos + right * (side * d.width * (.25f + .46f * smooth01(d.open))) + rotate(quat_yaw(d.yaw), {0, 0, .03f * side}), quat_yaw(d.yaw), d.scale), scene_key(KeyKind::Door, i, (u32)k)); }
}
void swing_door(Door& d, f32 want, bool inward, u32 i, Scene& out) {
    if (d.open < .02f) d.inward = inward;                   // a leaf may still be falling shut when the rules call the door closed; it never jumps to the other side of the wall
    for (f32 left = out.dt; left > 0; left -= .004f) {      // a spring for the kick, a slow closer for the way back
        f32 h = std::min(left, .004f), pull = want > d.open ? (want - d.open) * 260.f - d.v * 13.f : (want - d.open) * 9.f - d.v * 7.f; d.v += pull * h; d.open += d.v * h; if (d.open > 1.f && d.v > 0) { d.open = 1.f; d.v *= -.32f; } if (d.open < 0) { d.open = 0; d.v = 0; }
    }
    f32 hang = d.inward ? lerpf(-.10f, .12f, std::min(1.f, d.open * 3)) : -.10f;                                             // inward it turns around the inner edge of the wall, so it does not cut into it
    for (int k = 0; k < d.leaves; k++) {                    // the right leaf is the left one seen in a mirror
        f32 side = k ? 1.f : -1.f, turn = d.open * (d.inward ? k ? -119.f : -125.f : k ? 101.f : 108.f) * DEG; mat4 x = mat_trs(d.pos, quat_yaw(d.yaw)) * mat_trs({side * d.width * .5f, 0, hang}, quat_yaw(-side * turn), {-side * d.scale.x, d.scale.y, 1}); out.moving(d.leaf, x, scene_key(KeyKind::Door, i, (u32)k));
    }
}
void draw_doors(const Sim& s, Scene& out) {
    for (u32 i = 0; i < doors.size(); i++) {
        Door& d = doors[i]; const DoorState* rule = (int)i < s.door_count ? &s.doors[i] : nullptr; f32 open = rule ? rule->open : 0.f; if (d.leaf && d.kind == 0) slide_door(d, open, i, out); if (d.leaf && d.kind == 1) swing_door(d, open, rule && rule->inward, i, out);
        if (rule && rule->ring > 0 && std::fmod(out.time * 3.2, 1.0) < .45) for (f32 side : {-.42f, .42f}) { vec3 at = d.pos + rotate(quat_yaw(d.yaw), {0, d.height + .26f, side}); glow(out, at, .15f, {1.f, .12f, .06f}, 1.5f); point_light(out, at + rotate(quat_yaw(d.yaw), {0, 0, side}), {1.f, .08f, .04f}, 5.f, 8.f); }
    }
}
// Finds the leaf for a door: the map builder names steel leaves by kind and width in centimeters (arch_leaf_staff_69). The closest width wins and is stretched the last few percent.
void hang_door(Door& d, std::string_view name) {
    if (d.kind == 0) d.leaf = mesh_or("arch_door_leaf");
    if (d.kind == 1) { d.leaves = d.width > 1.35f ? 2 : 1; int cm = (int)std::lround(d.width / d.leaves * 100.f) - 1; const char* style = name.find("fire") != name.npos ? "fire" : name.find("pharm") != name.npos || name.find("rx") != name.npos ? "rx" : "staff"; for (const char* k : {style, "staff", "fire"}) for (int off = 0; off < 60 && !d.leaf; off++) for (int w : {cm + off, cm - off}) if (!d.leaf && w > 0) d.leaf = mesh_or(strf("arch_leaf_%s_%d", k, w).c_str()); }
    if (!d.leaf) return;
    aabb b = gfx_mesh_info(d.leaf).bounds; d.scale = {(d.kind == 0 ? d.width * .5f : d.width / d.leaves - .0025f) / std::max(.1f, d.kind == 0 ? b.hi.x - b.lo.x : b.hi.x), d.kind == 0 ? 1.f : (d.height - .015f) / std::max(.1f, b.hi.y), 1};
}
// Terminals throw a little light on the counter while they work, so a player can see from afar that the shop is open.
void draw_screens(const Sim& s, const View& v, Scene& out) {
    for (Screen& q : screens) {
        if (q.interact < 0 || q.interact >= (int)s.interacts.size()) continue;
        const Interact& i = s.interacts[q.interact]; bool on = i.kind == Interact::Vending ? true : i.available; q.on = damp(q.on, on ? 1.f : 0.f, on ? 3.f : 14.f, out.dt); if (dist(q.pos, v.eye) > 45.f) continue;
        f32 l = q.on * (1.f + .05f * noise(out.time * 9.0, 600 + (u32)q.interact)); if (l > .02f) point_light(out, q.pos + q.front * .35f, q.color, .9f * l, 2.8f);
        if (i.kind == Interact::Vending) glow(out, q.pos + q.front * .46f + vec3{.33f * q.front.z, .15f, -.33f * q.front.x}, .035f, i.cooldown > 0 ? vec3{1.f, .12f, .05f} : vec3{.15f, 1.f, .3f}, 1.4f);
    }
}
// The prize claw: hangs and sways, and dives when somebody has paid.
void draw_claw(const Sim& s, Scene& out) {
    if (!claw.found) return;
    MeshId head = mesh_or("claw_head"); const vec3 stands = claw.x.pos(); const int on = store_map_here(s.map) ? (int)ZONE_CIRCUIT[(int)Zone::Checkout] : (int)s.map->circuit_of(s.map->zone_at(stands + vec3{0, .3f, 0}), stands.y); bool power = on >= CIRCUITS || s.circuits[on].state != CircuitState::Off; claw.idle += power ? out.dt : 0; if (claw.t >= 0) { claw.t += out.dt; if (claw.t > 4.2f) claw.t = -1; }
    f32 t = claw.t, down = t < 0 ? 0.f : t < 1.2f ? smooth01(t / 1.2f) : t < 1.7f ? 1.f : t < 2.9f ? 1.f - smooth01((t - 1.7f) / 1.2f) : 0.f, go = t < 2.9f || t < 0 ? 0.f : smooth01((t - 2.9f) / .9f); vec3 home{.18f * std::sin(claw.idle * .5f), 0, .14f * std::sin(claw.idle * .37f + 1.f)}; vec3 at = lerp(t < 0 ? home : vec3{.10f, 0, -.05f}, vec3{-.24f, 0, -.24f}, go); at.y = 1.72f - .62f * down; f32 grip = t > 1.35f && t < 3.9f ? 1.f : 0.f;
    if (head) out.moving(head, claw.x * mat_trs(at, quat_yaw(claw.idle * .1f), {1.f - .15f * grip, 1, 1.f - .15f * grip}), scene_key(KeyKind::Fixture, 40));
    Beam b; b.a = mul_point(claw.x, {at.x, 1.86f, at.z}); b.b = mul_point(claw.x, at); b.width = .008f; b.flags = 0; b.color = {.05f, .05f, .055f, 1.f}; b.tex = fx_sprite("glow"); out.beams.push_back(b);
    if (t >= 0) { f32 c = std::fmod((f32)out.time * 3.f, 1.f); point_light(out, mul_point(claw.x, {0, 1.75f, 0}), c < .33f ? vec3{1.f, .3f, .3f} : c < .66f ? vec3{.3f, 1.f, .5f} : vec3{.4f, .5f, 1.f}, 4.f, 4.f); }
}
}

// ---- shared helpers ----
MeshId mesh_or(const char* name, const char* spare) {
    if (!name || !*name) return 0;
    if (const std::string_view o = theme().model(name); o != name) if (const MeshId m = mesh_or(std::string(o).c_str())) return m;      // the way this map has it
    auto k = known.find(name); if (k == known.end()) k = known.emplace(name, vfs_exists(std::string("mesh/") + name + ".bfm") ? gfx_mesh(name) : 0).first;
    return k->second ? k->second : spare ? mesh_or(spare) : 0;
}
bool store_map_here(const MapData* m) { return !m || m->card.number == 0; }
f32 floor_below(const Sim& s, vec3 p) { return s.nav && !store_map_here(s.map) ? s.nav->floor_y(s.nav->nearest(p, .3f)) : 0.f; }
void glow(Scene& out, vec3 pos, f32 size, vec3 color, f32 strength) { if (strength < .004f || size <= 0) return; Sprite p; p.pos = pos; p.size = size; p.color = {color.x * strength, color.y * strength, color.z * strength, 1.f}; static const u16 tex = fx_sprite("glow"); p.tex = tex; p.flags = SPRITE_ADDITIVE | SPRITE_SOFT; out.sprites.push_back(p); }
void point_light(Scene& out, vec3 pos, vec3 color, f32 intensity, f32 radius) { if (intensity < .01f) return; Light l; l.pos = pos; l.color = color; l.intensity = intensity; l.radius = radius; out.lights.push_back(l); }
void ring(Scene& out, vec3 c, f32 r, f32 turn, vec4 color, f32 width, int dashes) {
    static const u16 tex = fx_sprite("glow"); for (int i = 0; i < dashes; i++) for (int k = 0; k < 2; k++) { f32 a = turn + ((f32)i + .32f * (f32)k) * TAU / (f32)dashes, b = a + .32f * TAU / (f32)dashes; Beam q; q.a = c + vec3{std::cos(a) * r, .035f, std::sin(a) * r}; q.b = c + vec3{std::cos(b) * r, .035f, std::sin(b) * r}; q.width = width; q.color = color; q.tex = tex; out.beams.push_back(q); }
}
} // namespace bf::world

namespace bf {
using namespace world;
__attribute__((weak)) void fx_sparks(vec3, vec3, int) {}    // the effects module draws them
__attribute__((weak)) void fx_dust(vec3, vec3, f32) {}
void world_reset(const MapData& m) {
    theme_use(m.card.id); squash.clear(); known.clear(); hidden.clear(); doors.clear(); screens.clear(); skylights.clear(); claw = Claw{}; screens_ready = false; for (Panel& p : panels) p = Panel{}; for (CartLook& c : carts) c = CartLook{}; for (u16& i : shot_id) i = 0;
    lights_reset(m); air_reset(); vehicles_reset(); MapFile f; if (m.name.empty() || m.name == "test" || !mapfile_load(m.name.c_str(), f)) f = MapFile{};
    auto mesh_of = [&](const MapInstance& i) -> std::string_view { return i.mesh < f.meshes.size() ? std::string_view(f.meshes[i.mesh]) : std::string_view{}; };
    for (u32 i = 0; i < f.instances.size(); i++) if (f.instances[i].flags & INST_SKYLIGHT_GLASS) skylights.push_back(i);
    auto nearest = [&](std::string_view mesh, vec3 at, f32 reach) { u32 best = ~0u; for (u32 i = 0; i < f.instances.size(); i++) if (mesh_of(f.instances[i]) == mesh) { const vec3 p = map_xform(f.instances[i]).pos(); f32 d = dist_xz(p, at); if (std::fabs(p.y - at.y) > 2.6f) continue; if (d < reach) { reach = d; best = i; } } return best; };
    for (const Marker& k : m.markers) {
        if (k.kind == "breaker") { int c = (int)std::lround(k.a); if (c < 0 || c >= CIRCUITS) continue; Panel& p = panels[c]; p.found = true; p.circuit = c; p.instance = nearest("breaker_panel", k.pos, 1.5f); p.x = p.instance != ~0u ? map_xform(f.instances[p.instance]) : mat_trs(k.pos, quat_yaw(k.yaw)); if (p.instance != ~0u) hidden.push_back(p.instance); }
        else if (k.kind == "door") { Door d; d.pos = k.pos; d.yaw = k.yaw; if (k.a > .5f) d.width = k.a; if (k.b > .5f) d.height = k.b; d.kind = (int)std::lround(k.c); hang_door(d, k.name); doors.push_back(d); }
        else if (k.kind == "claw_machine") { claw.found = true; claw.instance = nearest("claw_machine", k.pos, 1.5f); claw.x = claw.instance != ~0u ? map_xform(f.instances[claw.instance]) : mat_trs(k.pos, quat_yaw(k.yaw)); }
    }
    glass_reset(m, f);
}
void world_event(const SimEvent& e, const Sim& s) {
    lights_event(e, s); air_event(e, s); vehicles_event(e, s); glass_event(e, s);
    if (e.type == Ev::CartHit && e.b >= 0 && e.b < MAX_CARTS) carts[e.b].squash = std::max(carts[e.b].squash, sat(e.f / 6.f));
    if (e.type == Ev::Purchase && e.b == (int)ItemKind::ClawPull) claw.t = 0;
}
void world_stage(std::string_view name, Sim& stage) { air_stage(name, stage); }
bool world_under_sky(const Sim& s, vec3 p) {
    if (!s.map) return false;
    if (!store_map_here(s.map)) return !s.world.ray(p + vec3{0, .6f, 0}, {0, 1, 0}, 60.f, COL_BLOCKS_MOVE).hit;      // whatever is over him keeps it off, on any floor
    if (s.map->under_sky(p)) return true;
    for (const Marker& m : s.map->markers) if (m.kind == "leak" && std::fabs(p.x - m.pos.x) < m.a && std::fabs(p.z - m.pos.z) < m.b) return true;
    for (u8 n : s.skylights_broken) for (const Marker& m : s.map->markers) if (m.kind == "rope_spawn" && (int)std::lround(m.b) == n && std::fabs(p.x - m.pos.x) < 2.6f && std::fabs(p.z - m.pos.z) < 1.5f) return true;
    return false;
}
void world_draw(const Sim& s, const View& v, Scene& out) {
    if (!screens_ready) {                                   // the list of terminals comes from the rules, which start after the map is loaded
        screens_ready = !s.interacts.empty(); for (int i = 0; i < (int)s.interacts.size(); i++) { const Interact& k = s.interacts[i]; vec3 c{.62f, .80f, 1.f}; ShopKind shop; if (!interact_shop(k, shop) && k.kind != Interact::Vending) continue; if (k.kind == Interact::TuneUpBench || k.kind == Interact::ServiceDesk || k.kind == Interact::ArmorCounter) c = {1.f, .86f, .66f}; if (k.kind == Interact::Atm) c = {.45f, 1.f, .75f}; if (k.kind == Interact::Vending) c = {.45f, .75f, 1.f}; screens.push_back({k.kind, i, k.pos + vec3{0, k.pos.y - floor_below(s, k.pos + dir_from_yaw_pitch(k.yaw, 0)) > .4f ? .15f : 1.2f, 0}, dir_from_yaw_pitch(k.yaw, 0), c, 1}); }
    }
    lights_draw(s, v, out); out.hidden.insert(out.hidden.end(), hidden.begin(), hidden.end()); for (u8 n : s.skylights_broken) if (n < skylights.size()) out.hidden.push_back(skylights[n]);
    draw_carts(s, v, out); draw_blocks(s, v, out); draw_things(s, v, out); draw_panels(s, v, out); draw_doors(s, out); draw_screens(s, v, out); draw_claw(s, out); glass_draw(s, out); air_draw(s, v, out); vehicles_draw(s, v, out);
}
} // namespace bf
