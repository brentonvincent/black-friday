// Black Friday - electricity: four circuits, their breaker panels, saboteurs, blackouts, and how bright every part of the store is.
#include "game/rules.h"
namespace bf {
namespace {
constexpr f32 PANEL_REACH = 1.6f, LEVEL_DARK = .0f;
f32 flicker(u32 seed, f64 time, f32 rate) { const f64 k = time * rate; const u32 i = (u32)k; const f32 a = hash01(mix_hash(seed, i)), b = hash01(mix_hash(seed, i + 1)), f = (f32)(k - i); return lerpf(a, b, f < .5f ? 0.f : 1.f); }      // steps, not a wave: that is what a bad contact looks like
}
void interacts_power(Sim& s) { for (Interact& i : s.interacts) i.available = i.kind == Interact::Breaker ? i.circuit < CIRCUITS && s.circuits[i.circuit].state != CircuitState::On : i.kind == Interact::Medicine || i.kind == Interact::Vending ? i.cooldown <= 0 : i.circuit >= CIRCUITS || s.circuits[i.circuit].state != CircuitState::Off; }
void power_init(Sim& s) { for (Circuit& c : s.circuits) c = Circuit{}; for (ZoneLight& z : s.zones) z = ZoneLight{}; pv(s).light_seed = (u32)pv(s).seed * 2654435761u | 1u; pv(s).next_lightning = 9.f + 8.f * hash01((u32)pv(s).seed); interacts_power(s);
    for (int c = 0; c < CIRCUITS; c++) { s.power[c] = 1; pv(s).power_s[c][0] = pv(s).power_s[c][1] = 0; if (s.map) for (const Marker& m : s.map->markers) if (m.kind == "power_time" && ((int)std::lround(m.a) == c || m.a < 0)) { pv(s).power_s[c][0] = std::max(0.f, m.b); pv(s).power_s[c][1] = std::max(0.f, m.c); } }
}
vec3 panel_pos(const Sim& s, int c) { for (const Interact& i : s.interacts) if (i.kind == Interact::Breaker && i.circuit == c) return i.pos + forward_of(i.yaw) * .7f; return s.map && s.map->bounds.valid() ? s.map->bounds.center() : vec3{}; }
int power_random_live(Sim& s) { int live[CIRCUITS], n = 0; for (int c = 0; c < CIRCUITS; c++) if (s.circuits[c].state == CircuitState::On) live[n++] = c; return n ? live[s.rng.irange(0, n - 1)] : -1; }

void power_fail(Sim& s, int c) {
    if (c < 0 || c >= CIRCUITS || s.circuits[c].state != CircuitState::On) return;
    s.circuits[c].state = CircuitState::Failing; s.circuits[c].t = 0; s.emit({Ev::CircuitFailing, (i16)c, -1, 0, panel_pos(s, c)}); announce(s, (Line)((int)Line::Failing0 + c)); interacts_power(s);
}
void power_off(Sim& s, int c, bool tell) {
    if (c < 0 || c >= CIRCUITS || s.circuits[c].state == CircuitState::Off) return;
    s.circuits[c] = {CircuitState::Off, 0, 0}; s.emit({Ev::CircuitOff, (i16)c, -1, 0, panel_pos(s, c)});
    if (s.map) for (const ZoneBox& z : s.map->zones) if (s.map->circuit_of(z.zone, z.center.y) == c) {
        if (s.map->card.number && std::any_of(s.map->zones.begin(), s.map->zones.end(), [&](const ZoneBox& q) { const f32 a = q.hx * q.hz, b = z.hx * z.hz; return q.zone == z.zone && (a > b || (a == b && &q < &z)); })) continue;      // an area made of many boxes pops once
        s.emit({Ev::LightPop, (i16)z.zone, -1, 0, z.center + vec3{0, 5, 0}});
    }
    if (tell) announce(s, (Line)((int)Line::Dark0 + c));
    interacts_power(s);
}
void power_on(Sim& s, int c, int pid) {
    if (c < 0 || c >= CIRCUITS || s.circuits[c].state == CircuitState::On) return;
    s.circuits[c] = {CircuitState::On, 0, 0}; s.emit({Ev::CircuitOn, (i16)c, (i16)pid, 0, panel_pos(s, c)}); interacts_power(s); if (pid >= 0) sim_money(s, pid, 300, (int)Pay::Breaker);
    bool all = true; for (const Circuit& q : s.circuits) all &= q.state == CircuitState::On; if (!all) return;
    if (s.wave.blackout && s.wave.blackout_t <= FLASH_SALE_LIMIT_S && !s.wave.flash_sale_next) { s.wave.flash_sale_next = true; s.emit({Ev::FlashSale, (i16)pid}); announce(s, Line::FlashSale); } else announce(s, Line::PowerBack);
    s.wave.blackout = false;
}
// cut_s: the street power is gone as well, so for that long the panels are dead and nobody can bring the light back.
void power_blackout(Sim& s, f32 cut_s) {
    s.wave.blackout = true; s.wave.blackout_t = -cut_s; for (int c = 0; c < CIRCUITS; c++) power_off(s, c, false);
    s.emit({Ev::Blackout}); announce(s, cut_s > 0 ? Line::LongBlackout : Line::Blackout);
}

void power_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s); if (const bool cut = sim_power_cut(s); s.wave.blackout) { s.wave.blackout_t += dt; if (cut && !sim_power_cut(s)) { s.wave.blackout_t = 0; if (s.wave.phase != Phase::Defeat) { s.emit({Ev::PowerReady}); announce(s, Line::PowerReady); } } }
    for (int c = 0; c < CIRCUITS; c++) {
        Circuit& q = s.circuits[c]; q.t += dt; if (q.state == CircuitState::Failing && q.t >= FAILING_S) { power_off(s, c, true); continue; }
        // A saboteur at the panel needs six seconds. Shot or chased away, the work is half undone before the next one arrives.
        const Enemy* at = nullptr; if (q.state != CircuitState::Off) { const vec3 p = panel_pos(s, c); for (const Enemy& e : s.enemies) if (e.hostile() && (e.flags & EF_SABOTEUR) && e.goal == c && e.state != EState::Stagger && dist_xz(e.pos, p) < PANEL_REACH && (!s.map->card.tall() || std::fabs(e.pos.y - p.y) < 2.5f)) at = &e; }
        if (at) { q.cut += dt / SABOTAGE_S; if (q.cut >= 1) { const u16 id = at->id; power_off(s, c, true); if (Enemy* e = enemy_by_id(s, id)) { e->flags &= (u8)~EF_SABOTEUR; e->goal = -1; } } } else q.cut = std::max(0.f, q.cut - dt * .25f);
    }
    // One whose panel went dark without its help has nothing left to do there.
    for (Enemy& e : s.enemies) if (e.hostile() && (e.flags & EF_SABOTEUR) && (e.goal < 0 || e.goal >= CIRCUITS || s.circuits[e.goal].state == CircuitState::Off)) { const int c = power_random_live(s); if (c >= 0 && e.goal >= 0) e.goal = (i8)c; else { e.flags &= (u8)~EF_SABOTEUR; e.goal = -1; } }
    for (Interact& i : s.interacts) if (i.cooldown > 0) i.cooldown = std::max(0.f, i.cooldown - dt);
    interacts_power(s);
    if ((!s.map || s.map->card.weather == MapWeather::Storm) && (v.next_lightning -= dt) <= 0) {
        const f32 power = s.rng.range(.45f, 1.f); v.next_lightning = lerpf(34.f, 13.f, sat(s.rain)) * s.rng.range(.6f, 1.5f); v.flash = power; const vec3 c = s.map && s.map->bounds.valid() ? s.map->bounds.center() : vec3{};
        s.emit({Ev::Lightning, -1, -1, 0, c + vec3{s.rng.range(-60, 60), 40, s.rng.range(-60, 60)}, {}, power});
    }
    v.flash = std::max(0.f, v.flash - dt * 2.4f);
    sim_lights_tick(s, dt);
}
// The power itself, for everything that winds down and starts up again: at once, or in the seconds of a marker `power_time` (a = circuit 0 to 3 or -1 for all, b = seconds until it is gone, c = seconds until it is back).
void power_follow(Sim& s, f32 dt) {
    for (int c = 0; c < CIRCUITS; c++) { const bool on = s.circuits[c].state != CircuitState::Off; const f32 t = s.priv ? pv(s).power_s[c][on] : 0.f; s.power[c] = t > 0 ? approach(s.power[c], on ? 1.f : 0.f, dt / t) : on ? 1.f : 0.f; }
}
f32 power_level(const Sim& s, int c) { return c >= 0 && c < CIRCUITS ? s.power[c] : 1.f; }
// Every machine can run this for itself: the lamps depend only on the circuits, the clock and the zone, so all players see the same flicker.
void sim_lights_tick(Sim& s, f32 dt) {
    const u32 seed = s.priv ? pv(s).light_seed : 1u; power_follow(s, dt); blocks_tick(s);
    for (int z = 0; z < (int)Zone::COUNT; z++) {
        ZoneLight& l = s.zones[z]; const u8 c = s.map ? s.map->circuit_of((Zone)z) : ZONE_CIRCUIT[z]; const Circuit q = c < CIRCUITS ? s.circuits[c] : Circuit{}; const u8 mode = q.state == CircuitState::Off ? (q.t < .7f ? 2 : 3) : q.state == CircuitState::Failing || q.cut > .5f ? 1 : 0;
        if (mode != l.mode) { l.mode = mode; l.mode_t = 0; } else l.mode_t += dt;
        l.target = mode >= 2 ? LEVEL_DARK : 1.f;
        if (mode == 0) { const f32 warm = sat(l.mode_t / 1.1f); f32 k = l.mode_t < 1.1f && c < CIRCUITS && s.time > 2 ? (flicker(seed + z, s.time, 15.f) > .75f - warm * .75f ? 1.f : .12f) * (.4f + .6f * warm) : 1.f; l.level = damp(l.level, k, 26.f, dt); }                 // tubes stutter before they catch
        else if (mode == 1) { const f32 worse = sat(l.mode_t / FAILING_S), n = flicker(seed + z * 7u, s.time, lerpf(7.f, 17.f, worse)); l.level = damp(l.level, n > .25f + .4f * worse ? 1.f - .25f * worse : .15f + .3f * n, 34.f, dt); }
        else if (mode == 2) l.level = damp(l.level, flicker(seed + z * 13u, s.time, 22.f) > .8f ? .7f : 0.f, 30.f, dt);
        else l.level = damp(l.level, 0.f, 14.f, dt);
        l.level = sat(l.level); if (mode == 3 && l.level < .004f) l.level = 0;
    }
}
// ---- black spots: patches of a dead department that neither the moon nor the glow of the other lamps reaches. What shines by itself in there (exit signs, red lamps, screens) still does. ----
constexpr f32 SPOT_LIFE = 18.f, SPOT_FADE = 2.5f, SPOT_DELAY = 4.f, SPOT_ROOM = 150.f;       // seconds one stays, fades, and lets you wait after the lights went out; m2 a department needs to hide one
static BlackSpot black_spot(const Sim& s, int i) {
    BlackSpot o; const int c = i % CIRCUITS; const Circuit& q = s.circuits[c]; if (q.state != CircuitState::Off || q.t <= SPOT_DELAY || !s.map) return o;
    const f64 t = s.time + SPOT_LIFE * (.5 * (i / CIRCUITS) + .23 * c), k = std::floor(t / SPOT_LIFE); const f32 u = (f32)(t - k * SPOT_LIFE); const u32 key = mix_hash((u32)(i64)k, 0xB1ACu + (u32)i); auto h = [&](u32 n) { return hash01(mix_hash(key, n)); };
    f32 all = 0; auto fits = [&](const ZoneBox& z) { return s.map->circuit_of(z.zone, z.center.y) == c && z.hx * z.hz * 4.f >= SPOT_ROOM; }; for (const ZoneBox& z : s.map->zones) if (fits(z)) all += z.hx * z.hz;
    f32 at = h(1) * all; const ZoneBox* in = nullptr; for (const ZoneBox& z : s.map->zones) if (fits(z)) { in = &z; if ((at -= z.hx * z.hz) < 0) break; } if (!in) return o;
    const f32 radius = std::min(lerpf(7.f, 10.f, h(6)), std::max(in->hx, in->hz)), rx = std::max(0.f, in->hx - .8f * radius), rz = std::max(0.f, in->hz - .8f * radius), ax = (2.f * h(2) - 1.f) * rx, az = (2.f * h(3) - 1.f) * rz, turn = h(4) * TAU, far = lerpf(8.f, 16.f, h(5));         // it stays off the walls, so the next room keeps its light
    const f32 bx = clampf(ax + std::cos(turn) * far, -rx, rx), bz = clampf(az + std::sin(turn) * far, -rz, rz), x = lerpf(ax, bx, u / SPOT_LIFE), z = lerpf(az, bz, u / SPOT_LIFE);                                   // under one meter per second
    if (s.map->card.tall()) { o.lo = in->center.y - 1.f; for (const f32 f : s.map->card.floors) if (f > in->center.y + 2.f) { o.hi = f - .6f; break; } }      // it does not reach through the floor into the deck above
    o.pos = in->center + right_of(in->yaw) * x - forward_of(in->yaw) * z; o.radius = radius; o.black = smooth01(std::min(u, SPOT_LIFE - u) / SPOT_FADE) * smooth01((q.t - SPOT_DELAY) / SPOT_FADE); return o;
}
void sim_black_spots(const Sim& s, BlackSpot (&out)[BLACK_SPOTS]) { for (int i = 0; i < BLACK_SPOTS; i++) out[i] = black_spot(s, i); }
f32 sim_blackness(const Sim& s, vec3 pos) {
    bool dead = false; for (const Circuit& c : s.circuits) dead |= c.state == CircuitState::Off; if (!dead) return 0;
    f32 light = 1; for (int i = 0; i < BLACK_SPOTS; i++) if (const BlackSpot b = black_spot(s, i); b.black > 0 && pos.y > b.lo && pos.y < b.hi) { const f32 d = dist_xz(b.pos, pos) / b.radius; light *= 1.f - b.black * (1.f - smooth01((d * d - .25f) / .75f)); }       // the same curve as store_light() in shaders/black.glsl
    return 1.f - light;
}
// The hour of the sky, for the picture and for the eyes of the enemies alike: a map with `hours` on its card goes on by one with every wave, in the first 20 s of it.
f32 sim_hour(const Sim& s) { const f32 n = (f32)std::max(1, s.wave.number); return s.wave.phase == Phase::Fight ? std::max(1.f, n - 1.f + sat(s.wave.elapsed / 20.f)) : s.wave.phase == Phase::Prep ? std::max(1.f, n - 1.f) : n; }
f32 zone_light_level(const Sim& s, vec3 pos) {
    if (s.map && s.map->card.number) {                      // a map with a card of its own: what the sky gives in this hour, what the lamps give while there is power, and the emergency lamps
        const Zone z = s.map->zone_at(pos); const AreaInfo& a = s.map->area(z, pos.y); const f32 sky = s.map->card.hours.empty() ? .3f : card_hour(s.map->card, sim_hour(s)).light, least = std::max(.06f, dot(a.dark, vec3{.3f, .6f, .1f})), lamps = a.circuit < CIRCUITS ? .84f * s.zones[(int)z].level : a.open ? 0.f : .84f;
        return sat(std::max((least + lamps) * (1.f - sim_blackness(s, pos)), a.open ? sky : a.room == ROOM_OPEN ? sky * .6f : 0.f) + (s.priv ? pv(s).flash * .6f : 0.f));      // a deck with open sides gets a good part of the daylight
    }
    const Zone z = s.map ? s.map->zone_at(pos) : Zone::Center; const f32 flash = s.priv ? pv(s).flash * .6f : 0.f;
    return sat((z == Zone::Outside ? .30f : (.06f + .84f * s.zones[(int)z].level) * (1.f - sim_blackness(s, pos))) + flash);  // emergency lamps and exit signs never let it get pitch black; outside there is only the parking lot glow
}
f32 sim_exposure(const Sim& s, int pid) { const Player& p = s.players[pid]; return p.flashlight ? 1.f : lerpf(.4f, 1.f, zone_light_level(s, p.body.pos)) * lerpf(1.f, .6f, sim_blackness(s, p.body.pos)); }
int sim_beam_on(const Sim& s, const Enemy& e) {
    const vec3 at = enemy_center(e); if (zone_light_level(s, at) > .5f) return -1;          // nobody notices a flashlight under working lamps
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; if (!p.alive() || !p.flashlight) continue;
        const vec3 eye = p.eye_pos(), look = p.look(), to = at - eye; const f32 l = length(to); if (l > 36.f) continue;
        if (dot(to, look) > l * .96f && sim_sight(s, eye, at)) return i;                    // in the bright part of the cone
        const RayHit h = s.world.ray(eye, look, 34.f, COL_BLOCKS_SIGHT); if (h.hit && dist(h.pos, at) < 2.8f && !s.world.blocked(at, h.pos + h.normal * .05f, COL_BLOCKS_SIGHT)) return i;      // the spot dances on the wall beside it
    }
    return -1;
}
} // namespace bf
