// Everything above the shelves: helicopters that bring paratroopers, the gunship you can call, ropes, falling mortar shells and bombs,
// and the two scenes behind the menus (in the store: the parking lot in the rain, and the helicopter over the roof). Other maps say in their markers where these things are: actor title_figure, fx_spot title_heli, loading_heli, loading_flare.
#include "client/world_internal.h"
#include "game/map_rules.h"
namespace bf::world {
namespace {
constexpr f32 ROPE = 12.f, HOVER = 16.8f;                   // HOVER: height of the skids while ropes are out
struct Rope { vec3 top; f32 height = 0, t = 0, idle = 0, gone = -1; };
struct Heli { bool on = false; enum Job : u8 { Drop, Gunship, Scene } job = Drop; vec3 over, pos, vel, aim, base, from; bool moved = false; f32 yaw = 0, floor = 0, t = 0, lead = 5, leave = -1, pitch = 0, roll = 0, spin = 0; u32 seed = 1; int slot = -1; };
struct Shell { vec3 at; f32 left = 0, total = 1; };
struct Jets { bool on = false; vec3 at, dir; f32 t = 0; };          // the airstrike: two of them cross the target just before the first bomb lands
Heli helis[4]; std::vector<Rope> ropes; std::vector<Shell> shells; std::string scene; vec3 lot_figure; bool have_figure = false; u32 next_seed = 1; vec3 gun_at; f32 gun_t = 9; Jets jets;

vec3 flat(vec3 v) { return {v.x, 0, v.z}; }
// Where a machine that brings men hangs, and the floor below it. In the store that is always the same height; elsewhere the ropes say how high the opening is (rope_spawn: pos = floor, a = height of the rope).
struct Hang { f32 y, floor; };
Hang hang_over(const Sim& s, vec3 at) {
    if (store_map_here(s.map)) return {HOVER, 0};
    const Marker* best = nullptr; f32 near = 7.f; for (const Marker& m : s.map->markers) if (m.kind == "rope_spawn") if (const f32 d = dist_xz(m.pos, at); d < near) { near = d; best = &m; }
    return best ? Hang{best->pos.y + (best->a > 1.f ? best->a : 9.f) + (HOVER - 9.f), best->pos.y} : Hang{at.y - 6.f + HOVER, at.y - 6.f};
}
const Marker* air_marker(const MapData* m, std::string_view kind, std::string_view name) { if (m) for (const Marker& k : m->markers) if (k.kind == kind && (name.empty() || k.name == name)) return &k; return nullptr; }
Heli* fresh_heli(Heli::Job job) { for (Heli& h : helis) if (!h.on) { h = Heli{}; h.on = true; h.job = job; h.seed = next_seed++; return &h; } return nullptr; }
// Somebody stands under its ropes: the same machine flies on to the next skylight. Best the one that has no ropes out yet; what hangs from it already is let go.
bool move_on(vec3 to, f32 seconds) {
    Heli* best = nullptr; bool best_free = false; auto its_own = [](const Rope& r, const Heli& h) { return r.gone < 0 && dist_xz(r.top, h.over) < 6.f; };
    for (Heli& h : helis) if (h.on && h.job == Heli::Drop && h.leave < 0) { bool free = std::none_of(ropes.begin(), ropes.end(), [&](const Rope& r) { return its_own(r, h); }); if (!best || (free && !best_free)) { best = &h; best_free = free; } }
    if (!best) return false;
    for (Rope& r : ropes) if (its_own(r, *best)) r.gone = 0;
    best->from = best->base; best->over = to; best->t = 0; best->lead = seconds; best->moved = true; return true;
}
// Where the pilot wants to be. Arrives nose up from behind the store's roof line, hangs there breathing, leaves nose down.
void fly(Heli& h, f32 dt, f64 time) {
    h.t += dt; h.spin += dt * 38.f; vec3 fwd = dir_from_yaw_pitch(h.yaw, 0); f32 wind = 1.f; vec3 want = h.over;
    if (h.leave >= 0) { h.leave += dt; f32 k = h.leave; want = h.over + fwd * (4.f * k * k) + vec3{0, 1.1f * k * k, 0}; if (k > 9.f) h.on = false; }
    else if (h.moved) want = lerp(h.from, h.over, smooth01(h.t / h.lead));
    else if (h.t < h.lead) { f32 k = 1.f - h.t / h.lead; k = k * k * (1.6f - .6f * k); want = h.over - fwd * (150.f * k) + vec3{0, 26.f * k, 0}; }
    h.base = want; want += vec3{noise(time * .37, h.seed), .6f * noise(time * .5, h.seed + 1), noise(time * .33, h.seed + 2)} * (.55f * wind); vec3 vel = dt > 0 ? (want - h.pos) / std::max(dt, 1e-3f) : h.vel; if (h.t <= dt * 1.5f && !h.moved) vel = {};
    vec3 acc = dt > 0 ? (vel - h.vel) / std::max(dt, 1e-3f) : vec3{}; if (length(acc) > 30.f) acc = normalize(acc) * 30.f; vec3 right{-fwd.z, 0, fwd.x};
    h.pitch = damp(h.pitch, clampf(-dot(acc, fwd) * .045f - dot(vel, fwd) * .0035f, -.30f, .24f), 2.5f, dt); h.roll = damp(h.roll, clampf(-dot(acc, right) * .05f, -.30f, .30f), 2.5f, dt); h.vel = vel; h.pos = want;
}
void draw_heli(Heli& h, int index, const View& v, Scene& out, bool search, f32 lamp) {
    MeshId body = mesh_or("heli"); mat4 x = mat_trs(h.pos, quat_yaw_pitch_roll(h.yaw, h.pitch, h.roll)); auto at = [&](const char* socket, vec3 def, quat* q = nullptr) { quat r; gfx_socket(body, socket, def, r); if (q) *q = r; return mul_point(x, def); };
    if (body) {
        static const f32 lamps = vfs_exists("tex/heli_e.bft") ? 1.f : 0.f;                         // the texture says which spots of the hull are lamps; without it the whole machine would glow
        out.moving(body, x, scene_key(KeyKind::Aircraft, (u32)index, 1)).emissive = lamps; vec3 p; quat q; MeshId r = mesh_or("heli_rotor"), tr = mesh_or("heli_tailrotor");
        if (r && gfx_socket(body, "rotor", p, q)) out.moving(r, x * mat_trs(p, quat_yaw(h.spin)), scene_key(KeyKind::Aircraft, (u32)index, 2)).emissive = lamps;
        if (tr && gfx_socket(body, "tailrotor", p, q)) out.moving(tr, x * mat_trs(p, quat_axis({1, 0, 0}, h.spin * 2.7f)), scene_key(KeyKind::Aircraft, (u32)index, 3)).emissive = lamps;
    }
    f32 blink = std::fmod(out.time * 1.1 + h.seed * .3, 1.0) < .12 ? 1.f : 0.f; glow(out, at("nav_l", {-1.08f, 1.4f, -1}), .35f, {1, .1f, .06f}, .9f); glow(out, at("nav_r", {1.08f, 1.4f, -1}), .35f, {.1f, 1, .3f}, .9f); glow(out, at("nav_tail", {0, 3, 6.75f}), .30f, {1, 1, 1}, .7f); if (blink > 0) glow(out, at("beacon", {0, 3.35f, 1.2f}), 1.1f, {1, .08f, .04f}, 2.4f);
    if (!search) return;
    vec3 from = at("searchlight", {.35f, .82f, -4.7f}), d = normalize(h.aim - from); f32 chop = 1.f + .035f * std::sin(h.spin * 2.f);
    Light l; l.type = LightType::Spot; l.flags = LIGHT_SHADOW | LIGHT_VOLUMETRIC; l.pos = from; l.dir = d; l.color = {.88f, .94f, 1.f}; l.intensity = lamp * chop; l.radius = h.job == Heli::Scene ? 140.f : 75.f; l.cos_inner = std::cos(3.6f * DEG); l.cos_outer = std::cos(7.f * DEG); l.source_radius = .16f; out.lights.push_back(l);
    f32 face = std::max(0.f, dot(normalize(v.eye - from), d)); glow(out, from, .8f + 5.f * std::pow(face, 24.f), {.88f, .95f, 1.f}, .9f + 2.6f * std::pow(face, 10.f));
}
void draw_rope(vec3 top, vec3 bottom, Scene& out, u32 key, bool fit) {                       // the mesh is 12 m long and hangs down from its origin
    MeshId m = mesh_or("rope"); vec3 d = bottom - top; f32 len = length(d); if (len < .05f) return; quat q = quat_from_to({0, -1, 0}, d / len);
    if (m) out.moving(m, mat_trs(top, q, {1, fit ? len / ROPE : 1.f, 1}), key); else { Beam b; b.a = top; b.b = bottom; b.width = .03f; b.color = {.05f, .05f, .05f, 1}; b.flags = 0; b.tex = fx_sprite("glow"); out.beams.push_back(b); }
}
}
void air_reset() { for (Heli& h : helis) h.on = false; ropes.clear(); shells.clear(); scene.clear(); gun_t = 9; jets.on = false; }
void air_event(const SimEvent& e, const Sim& s) {
    switch (e.type) {
        case Ev::Heli: { const Hang hang = hang_over(s, e.pos); if (e.f < 5.f && move_on({e.pos.x, hang.y, e.pos.z}, std::max(1.5f, e.f))) break; if (Heli* h = fresh_heli(Heli::Drop)) { h->floor = hang.floor; h->over = {e.pos.x, hang.y, e.pos.z}; h->lead = std::max(1.5f, e.f); vec3 mid = s.map && s.map->bounds.valid() ? s.map->bounds.center() : vec3{}; h->yaw = yaw_from_dir(vec3{mid.x - e.pos.x, 0, mid.z - e.pos.z} + vec3{.3f, 0, -8.f}) + .5f * hash1(h->seed * 71u); h->pos = h->over + vec3{0, 60, 0}; h->aim = {e.pos.x, hang.floor, e.pos.z}; } break; }
        case Ev::RopeDrop: { Rope r; r.top = e.pos; r.height = e.f > 1.f ? e.f : e.pos.y; ropes.push_back(r); break; }
        case Ev::MortarFall: shells.push_back({e.pos, std::max(.1f, e.f), std::max(.1f, e.f)}); break;
        case Ev::CallinStart: if (e.b == (i16)CallinId::Airstrike) { jets.on = true; jets.t = 0; jets.at = e.pos; jets.dir = length2(flat(e.dir)) > .01f ? normalize(flat(e.dir)) : vec3{0, 0, -1}; } break;
        case Ev::EnemyShot: if (e.a < 0) { gun_at = e.pos + normalize(e.dir) * (e.f > 0 ? e.f : 20.f); gun_t = 0; } break;
        default: break;
    }
}
void air_stage(std::string_view name, Sim& stage) {
    scene = name; for (Heli& h : helis) h.on = false; ropes.clear(); shells.clear(); if (scene.empty()) return;
    stage.rain = scene == "title" ? .85f : .6f; have_figure = false; if (!stage.map) return;
    const bool store = store_map_here(stage.map); if (!store && stage.map->card.weather != MapWeather::Storm) stage.rain = 0;
    for (const Marker& m : stage.map->markers) if (m.kind == "actor" && m.name == "title_figure") { lot_figure = m.pos; have_figure = true; Enemy& e = stage.enemies[0]; e = Enemy{}; e.id = 1; e.type = EnemyType::Assault; e.state = EState::Idle; e.pos = m.pos; e.yaw = e.aim_yaw = m.yaw; e.gun = WeaponId::AssemblyRequired; e.hp = e.hp_max = 100; }
    if (Heli* h = fresh_heli(Heli::Scene)) {                // hangs over the roof and searches the lot
        vec3 at = scene == "title" ? vec3{26, 27, -8} : vec3{4, 19, 24}; for (const Marker& m : stage.map->markers) if (m.kind == "fx_spot" && m.name == scene + "_heli") at = m.pos;
        if (!store && !air_marker(stage.map, "fx_spot", scene + "_heli")) { const Marker* q = air_marker(stage.map, "air_spot", {}); if (!q) { h->on = false; return; } at = q->pos + vec3{0, 9, 0}; }      // no place for it on this map: over the first spot where a helicopter may wait
        h->over = h->pos = at; h->t = 99; h->lead = 0; h->yaw = scene == "title" ? PI + .5f : PI - .35f; h->floor = store || !have_figure ? 0.f : lot_figure.y; h->aim = {at.x - 6.f, h->floor, at.z + 30.f};
    }
}
// The big lighter that brings the tank to a deck in the air (game/map_rules.h says where it is, the same on every machine). While it flies it sways a little; its burners light the haze below it.
static void draw_ship(const Sim& s, const View& v, Scene& out) {
    const TankShip t = tank_ship(s, (v.alpha - 1.f) * TICK); if (!t.here) return; const MeshId hull = mesh_or("car_lighter_big"), ramp = mesh_or("car_lighter_big_ramp"); if (!hull || !ramp) return;
    const Marker* dock = nullptr; for (const Marker& k : s.map->markers) if (k.kind == "tank_ship") dock = &k;
    const f32 away = dock ? length(t.pos - dock->pos) : 0.f, loose = sat(away / 12.f), roll = loose * .022f * noise(out.time * .55, 611), nose = loose * .016f * noise(out.time * .43, 612), burn = .55f + .45f * sat(away / 3.f);
    const mat4 x = mat_trs(t.pos, quat_yaw(t.yaw) * quat_axis({0, 0, 1}, roll) * quat_axis({1, 0, 0}, nose)); out.moving(hull, x, scene_key(KeyKind::Aircraft, 900, 1)); out.moving(ramp, x * mat_trs({0, 0, SHIP_HINGE}, quat_axis({1, 0, 0}, (1.f - t.ramp) * PI * .5f)), scene_key(KeyKind::Aircraft, 900, 2));
    for (const f32 z : {6.6f, 14.4f}) for (const f32 e : {-1.f, 1.f}) { const f32 f = burn * (.9f + .1f * noise(out.time * 13.0, 620 + (u32)(z * 3.f + e))); glow(out, mul_point(x, {e * 5.45f, .55f, z}), 2.1f, {1.f, .46f, .16f}, 1.5f * f); }
    point_light(out, mul_point(x, {0, 3.3f, 7.f}), {1.f, .62f, .32f}, 26.f, 11.f); point_light(out, mul_point(x, {0, 3.3f, 14.f}), {1.f, .62f, .32f}, 20.f, 10.f); point_light(out, mul_point(x, {0, -1.6f, 10.5f}), {1.f, .48f, .18f}, 60.f * burn, 18.f);
    if (t.ramp > .02f || away < 40.f) for (const f32 e : {-1.f, 1.f}) { const f32 blink = std::fmod(out.time * 1.6 + (e > 0 ? .5 : 0.), 1.0) < .5 ? 1.f : .06f; glow(out, mul_point(x, {e * 2.55f, 4.2f, 3.36f}), .55f, {1.f, .30f, .05f}, 7.f * blink); }        // two warning lamps beside the ramp
}
void air_draw(const Sim& s, const View& v, Scene& out) {
    f32 dt = out.dt; gun_t += dt; draw_ship(s, v, out);
    // The gunship you called. The rules fly it in a circle around its owner; here it gets its nose along the path and its lamp on whatever it shoots at.
    for (int i = 0; i < 4; i++) {
        const ActiveCallin& c = s.callins[i]; Heli* mine = nullptr; for (Heli& h : helis) if (h.on && h.job == Heli::Gunship && h.slot == i) mine = &h;
        if (c.id != CallinId::Gunship) { if (mine && mine->leave < 0) { mine->leave = 0; mine->slot = -1; } continue; }
        if (!mine) { if (!(mine = fresh_heli(Heli::Gunship))) continue; mine->slot = i; mine->lead = 2.5f; mine->over = mine->pos = c.pos; mine->yaw = c.t * .32f + c.yaw - PI * .5f; mine->floor = floor_below(s, c.owner >= 0 && c.owner < SIM_PLAYERS ? s.players[c.owner].body.pos : c.pos); mine->aim = {c.pos.x, mine->floor, c.pos.z}; }
        vec3 step = flat(c.pos - mine->over); mine->over = damp(mine->over, c.pos, 9.f, dt); if (length(step) > .1f) mine->yaw = wrap_pi(mine->yaw + wrap_pi(yaw_from_dir(step) - mine->yaw) * (1.f - std::exp(-2.5f * dt)));
        const vec3 owner = c.owner >= 0 && c.owner < SIM_PLAYERS ? s.players[c.owner].body.pos : vec3{c.pos.x, mine->floor, c.pos.z}; f32 q = c.t * .7f; mine->aim = damp(mine->aim, gun_t < 1.5f ? gun_at : owner + vec3{9.f * std::sin(q), 0, 9.f * std::cos(q * 1.3f)}, 3.f, dt);
    }
    bool sliding = false; for (const Enemy& e : s.enemies) sliding |= e.state == EState::Rappel;
    for (int i = 0; i < 4; i++) {
        Heli& h = helis[i]; if (!h.on) continue;
        fly(h, dt, out.time);
        if (h.job == Heli::Drop) {                          // leaves when its last rope has been let go
            bool mine = false; for (const Rope& r : ropes) mine |= dist_xz(r.top, h.over) < 6.f && r.gone < 0; if (h.leave < 0 && h.t > h.lead + 4.f && !mine) h.leave = 0;
            vec3 look{h.over.x + 1.6f * noise(out.time * .6, h.seed + 7), h.floor, h.over.z + 1.1f * noise(out.time * .5, h.seed + 8)}; h.aim = h.t < h.lead ? lerp(h.pos + vec3{0, -40, 0} + dir_from_yaw_pitch(h.yaw, 0) * 24.f, look, smooth01(h.t / h.lead * 1.3f - .3f)) : look;
        } else if (h.job == Heli::Scene) {                  // slow sweep across the parking lot
            bool title = scene == "title"; vec3 base = !store_map_here(s.map) ? (have_figure ? lot_figure + vec3{0, 0, 2.f} : vec3{h.over.x, h.floor, h.over.z}) : title ? vec3{have_figure ? lot_figure.x : 2.f, 0, have_figure ? lot_figure.z + 2.f : 46.f} : vec3{-8, 0, 40}; h.aim = base + vec3{11.f * std::sin((f32)out.time * .19f), 0, 7.f * std::sin((f32)out.time * .27f + 1.f)};
        }
        draw_heli(h, i, v, out, true, h.job == Heli::Scene ? 5200.f : 2400.f);
    }
    int k = 0; for (Rope& r : ropes) {
        r.t += dt; k++; bool used = false; for (const Enemy& e : s.enemies) used |= e.state == EState::Rappel && dist_xz(e.pos, r.top) < 1.5f; r.idle = used || (sliding && r.t < 14.f) ? 0.f : r.idle + dt; if (r.gone < 0 && r.t > 5.f && r.idle > 4.f) r.gone = 0; if (r.gone >= 0) r.gone += dt;
        f32 drop = r.gone > 0 ? 9.f * r.gone * r.gone : 0.f, out_len = std::min(1.f, r.t / .55f); out_len *= out_len; vec3 top = r.top + vec3{0, .35f - drop, 0}, sway{.05f * noise(out.time * 1.3, 90 + k), 0, .05f * noise(out.time * 1.1, 95 + k)}; vec3 floor{r.top.x, r.top.y - r.height, r.top.z};
        if (top.y > floor.y) draw_rope(top, top + (floor + sway - vec3{0, .3f, 0} - top) * out_len, out, scene_key(KeyKind::Rope, (u32)k, 0), true);
        for (Heli& h : helis) if (h.on && h.job == Heli::Drop && h.leave < 0 && r.gone < 0 && dist_xz(h.over, r.top) < 6.f) { vec3 a{r.top.x < h.over.x ? -1.15f : 1.15f, 2.45f, -.9f}; draw_rope(mul_point(mat_trs(h.pos, quat_yaw_pitch_roll(h.yaw, h.pitch, h.roll)), a), top, out, scene_key(KeyKind::Rope, (u32)k, 1), true); break; }
        if (r.gone < 0 && r.t > 1.f && used) glow(out, top, .25f, {.8f, .9f, 1.f}, .15f);
    }
    std::erase_if(ropes, [](const Rope& r) { return r.gone > 1.6f; });
    for (Shell& q : shells) {                               // a shrinking ring says "not here", then a streak from the roof
        q.left -= dt; f32 t = 1.f - sat(q.left / q.total); ring(out, q.at, lerpf(3.6f, 1.1f, t), (f32)out.time * 1.6f, {1.f, .22f, .08f, .55f + .35f * t}, .045f, 14);
        if (q.left < .42f && q.left > 0) { f32 h = q.left * 46.f; Beam b; b.a = q.at + vec3{.35f * q.left, h, 0}; b.b = b.a + vec3{.5f, 5.5f, 0}; b.width = .07f; b.color = {1.f, .75f, .45f, .85f}; b.tex = fx_sprite("streak"); out.beams.push_back(b); point_light(out, b.a, {1.f, .7f, .4f}, 14.f, 9.f); }
    }
    std::erase_if(shells, [](const Shell& q) { return q.left < 0; });
    if (jets.on) {                                          // at night that is engine glow, wing lights and a very fast shadow
        jets.t += dt; const vec3 right = normalize(cross(jets.dir, {0, 1, 0})); jets.on = jets.t < 7.f;
        for (int k = 0; k < 2; k++) {
            const f32 along = (jets.t - 2.25f) * 165.f - 26.f * (f32)k; if (std::fabs(along) > 620.f) continue; const vec3 p = jets.at + jets.dir * along + right * (15.f * (f32)k) + vec3{0, 46.f + 5.f * (f32)k + .00012f * along * along, 0};
            const f32 behind = sat(.35f + .65f * dot(normalize(v.eye - p), -jets.dir)); for (f32 side : {-.7f, .7f}) { glow(out, p + right * side, 1.5f + 2.f * behind, {1.f, .62f, .34f}, 2.2f + 5.f * behind); glow(out, p + right * side, .5f, {.75f, .85f, 1.f}, 5.f); }
            Beam b; b.a = p; b.b = p - jets.dir * 13.f; b.width = .55f; b.color = {1.f, .55f, .28f, .8f}; b.tex = fx_sprite("streak"); out.beams.push_back(b);
            glow(out, p + right * 4.6f + jets.dir * 5.f, .6f, {.1f, 1.f, .3f}, 1.6f); glow(out, p - right * 4.6f + jets.dir * 5.f, .6f, {1.f, .1f, .06f}, 1.6f); if (std::fmod(out.time * 1.6 + .4 * k, 1.0) < .15) glow(out, p + jets.dir * 2.f + vec3{0, .8f, 0}, 1.6f, {1, 1, 1}, 3.f);
        }
    }
    if (scene == "loading" && s.map && (store_map_here(s.map) || air_marker(s.map, "fx_spot", "loading_flare"))) {                      // red flare on the asphalt
        vec3 at{-9.5f, .06f, 41.f}; for (const Marker& m : s.map->markers) if (m.kind == "fx_spot" && m.name == "loading_flare") at = m.pos + vec3{0, .06f, 0};
        f32 f = .82f + .22f * noise(out.time * 17.0, 71) + .14f * noise(out.time * 41.0, 72); point_light(out, at + vec3{0, .22f, 0}, {1.f, .13f, .07f}, 60.f * f, 24.f); glow(out, at + vec3{0, .10f, 0}, .9f, {1.f, .20f, .12f}, 2.2f * f); glow(out, at + vec3{0, .06f, 0}, .16f, {1.f, .85f, .75f}, 5.f * f);
        for (int i = 0; i < 14; i++) { f32 a = std::fmod((f32)out.time * .16f + (f32)i / 14.f, 1.f); Sprite p; p.pos = at + vec3{(.25f + 1.6f * a) * noise(i * 1.7 + out.time * .11, 73) + .9f * a, .2f + 3.4f * a, .8f * a * noise(i * 2.3 + out.time * .09, 74)}; p.size = .35f + 1.9f * a; p.color = {.42f, .10f, .08f, .26f * (1.f - a) * std::min(1.f, a * 6.f)}; p.rot = (f32)i * 1.9f + a; p.tex = fx_sprite("smoke"); p.flags = SPRITE_LIT | SPRITE_SOFT; out.sprites.push_back(p); }
    }
}
} // namespace bf::world
namespace bf { f32 world_hang_height(const Sim& s, vec3 over) { return world::hang_over(s, over).y; } }
