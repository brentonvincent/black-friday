// Black Friday - the tank in the parking lot. It rolls in from the street, takes a place from which it sees into the store, and shells it until somebody comes out and ends it.
// The big gun aims for almost two seconds and never right at anybody: the shell lands a few steps beside him, and every second one takes the light of a part of the store with it. The machine gun on the
// roof is for whoever comes out. Bullets hardly scratch the hull. The grill at its back, grenades, rockets, claymores and an airstrike do. Host only, except tank_out().
// A map with markers `tank_way` and `tank_stop` says itself where it comes in and where it halts, at any height and also under a roof. There it rolls every block on its way flat (game/blocks.h) and gives its own men time to get out of its way.
#include "game/ai.h"
#include "game/blocks.h"
#include "game/map_rules.h"
#include <queue>
namespace bf {
using namespace ai;
namespace {
constexpr f32 WIDE = 2.1f, SPIN_M = 3.6f, HALF_W = 1.75f, HALF_L = 3.35f, DECK = 1.5f;       // room it needs to drive and to turn on the spot; its hull
constexpr f32 GUN_UP = 1.95f, BARREL = 5.f, EYE_UP = 2.35f, ROOF_UP = 2.55f, TURN_GUN = .9f, AIM_S = 1.7f, SHELL_SPEED = 90.f, SEE_M = 85.f, SHELL_BESIDE = 4.4f /* so far beside somebody it wants its shells to burst */, ROOF_M = 46.f, ROOF_ROUND_S = .11f, SPREAD = 1.1f * DEG;
constexpr f32 BURN_S = 1.3f;                                // so long it burns before it blows up

int cell(const TankLot& l, vec3 p) { const int x = (int)std::floor(p.x - l.lo.x), z = (int)std::floor(p.z - l.lo.z); return x < 0 || z < 0 || x >= l.w || z >= l.h ? -1 : z * l.w + x; }
vec3 middle(const TankLot& l, int c) { return {l.lo.x + (f32)(c % l.w) + .5f, 0, l.lo.z + (f32)(c / l.w) + .5f}; }
f32 room_at(const TankLot& l, vec3 p) { const int c = cell(l, p); return c < 0 ? 0.f : l.room[(size_t)c]; }
bool straight(const TankLot& l, vec3 a, vec3 b, f32 least) { const f32 far = dist_xz(a, b); for (f32 t = 0; t < far; t += .5f) if (room_at(l, a + (b - a) * (t / far)) < least) return false; return true; }
vec3 eye_of(const Enemy& e) { return e.pos + vec3{0, EYE_UP, 0}; }

// How far a shell flies until it meets something harder than a window.
f32 shell_way(const Sim& s, vec3 from, vec3 dir, f32 far, std::vector<RayHit>* panes = nullptr) {
    f32 gone = 0; for (int k = 0; k < 8 && gone < far; k++) { const RayHit h = s.world.ray(from + dir * gone, dir, far - gone, COL_BLOCKS_BULLETS); if (!h.hit) return far; if (h.surface != Surface::Glass) return gone + h.t; if (panes) panes->push_back(h); gone += h.t_exit + .002f; }
    return std::min(gone, far);
}

// ---- the way through the lot ----
struct WayField { std::vector<f32> cost; std::vector<int> back; };                           // from every square to one place: how far, and the next square on the way
int near_cell(const TankLot& l, vec3 p) { int best = -1; f32 d = 1e9f; for (int z = -4; z <= 4; z++) for (int x = -4; x <= 4; x++) if (const int c = cell(l, p + vec3{(f32)x, 0, (f32)z}); c >= 0 && l.room[(size_t)c] >= WIDE) if (const f32 k = dist_xz(middle(l, c), p); k < d) { d = k; best = c; } return best; }
WayField field_to(const TankLot& l, int goal, int stop = -1) {
    const size_t n = l.room.size(); WayField f; f.cost.assign(n, 1e9f); f.back.assign(n, -1); std::priority_queue<std::pair<f32, int>, std::vector<std::pair<f32, int>>, std::greater<>> open; f.cost[(size_t)goal] = 0; open.push({0, goal});
    while (!open.empty()) {
        const auto [k, c] = open.top(); open.pop(); if (k > f.cost[(size_t)c]) continue; if (c == stop) break; const int cx = c % l.w, cz = c / l.w;
        for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++) {
            const int x = cx + dx, z = cz + dz; if ((!dx && !dz) || x < 0 || z < 0 || x >= l.w || z >= l.h) continue; const int q = z * l.w + x; const f32 r = l.room[(size_t)q]; if (r < WIDE || (dx && dz && (l.room[(size_t)(cz * l.w + x)] < WIDE || l.room[(size_t)(z * l.w + cx)] < WIDE))) continue;
            const f32 tight = std::max(0.f, SPIN_M + .3f - r), next = k + (dx && dz ? 1.414f : 1.f) * (1.f + 3.f * tight * tight); if (next < f.cost[(size_t)q]) { f.cost[(size_t)q] = next; f.back[(size_t)q] = c; open.push({next, q}); }      // where it is tight it can go straight on, but hardly turn
        }
    }
    return f;
}
std::vector<vec3> way_to(const TankLot& l, vec3 from, vec3 to) {
    std::vector<vec3> out; const int a = near_cell(l, from), b = near_cell(l, to); if (a < 0 || b < 0) return out; const WayField f = field_to(l, b, a); if (f.back[(size_t)a] < 0 && a != b) return out;
    std::vector<int> all; for (int c = a; c >= 0; c = f.back[(size_t)c]) all.push_back(c);
    vec3 at = middle(l, a); out.push_back(at); for (size_t i = 0; i + 1 < all.size();) {      // straight lines as long as they do not lead closer to anything than the way itself
        size_t j = i + 1; f32 least = SPIN_M; for (size_t k = i; k < all.size() && k < i + 60; k++) { least = std::min(least, l.room[(size_t)all[k]]); if (k > j && straight(l, at, middle(l, all[k]), std::max(WIDE, least - .1f))) j = k; }
        at = middle(l, all[j]); out.push_back(at); i = j; }
    return out;
}
bool drive(Sim& s, Enemy& e, MachineHost& m, bool hold, f32 dt) {                            // true: it is there
    const EnemyDef& d = edef(e.type); while (m.step < (int)m.way.size() && dist_xz(e.pos, m.way[(size_t)m.step]) < (m.step + 1 < (int)m.way.size() ? 1.8f : .7f)) m.step++;
    const bool there = m.step >= (int)m.way.size(); f32 want = 0, left = 0, v = 0; bool back = false;
    if (!there) {
        const vec3 to = m.way[(size_t)m.step] - e.pos; left = length(flat(to)); vec3 at = e.pos; f32 whole = 0; for (size_t i = (size_t)m.step; i < m.way.size(); i++) { whole += dist_xz(at, m.way[i]); at = m.way[i]; }
        want = wrap_pi(yaw_from_dir(flat(to)) - e.yaw); back = std::fabs(want) > 2.f && whole < 16.f; if (back) want = wrap_pi(want + PI);      // a short way behind it: it backs up
        const bool last = m.step + 1 == (int)m.way.size(); v = std::min(last ? std::sqrt(2.f * 1.5f * left) : d.speed_run, back ? d.speed_walk : d.speed_run) * clampf(1.15f - std::fabs(want) * 1.9f, 0.f, 1.f);
        const vec3 f = forward_of(e.yaw) * (back ? -1.f : 1.f), r = right_of(e.yaw); for (const Player& p : s.players) if (const vec3 o = p.body.pos - e.pos; p.alive() && o.y < DECK && std::fabs(dot(o, r)) < HALF_W + .45f && dot(o, f) > 0 && dot(o, f) < HALF_L + 1.8f) hold = true;      // it does not run anybody over. Whoever dares to stand before it holds it up
        if (pv(s).tank.marked && !hold) {                   // its own men: it waits two seconds for them, then it rolls on slowly and shoulders them aside
            bool man = false; for (const Enemy& q : s.enemies) if (const vec3 o = q.pos - e.pos; q.hostile() && !is_vehicle(q.type) && q.type != EnemyType::Drone && q.rope_y < .5f && std::fabs(o.y) < DECK && std::fabs(dot(o, r)) < HALF_W + .5f && dot(o, f) > 0 && dot(o, f) < HALF_L + 2.6f) man = true;
            m.wait = man ? m.wait + dt : std::max(0.f, m.wait - dt * 2.f); if (man) v = m.wait < 2.f ? 0.f : std::min(v, 1.f);
        }
        if (hold) v = 0;
    } else want = m.face - e.yaw;
    want = wrap_pi(want); m.turn = approach(m.turn, hold ? 0.f : clampf(want * 1.8f, -.7f, .7f), 1.6f * dt); e.yaw = wrap_pi(e.yaw + m.turn * dt);
    const f32 aim = back ? -v : v; m.speed = approach(m.speed, aim, (std::fabs(aim) < std::fabs(m.speed) ? 3.f : 1.3f) * dt); const vec3 before = e.pos; e.pos += forward_of(e.yaw) * (m.speed * dt); if (s.nav) e.pos.y = damp(e.pos.y, s.nav->floor_y({e.pos.x, pv(s).tank.marked ? pv(s).tank.y : 0.f, e.pos.z}), 7.f, dt);
    e.vel = (e.pos - before) / std::max(dt, 1e-4f); return there && std::fabs(want) < .08f;
}
// Whoever stands beside it is pushed away, carts fly, and a sentry gun gets under its tracks.
void shoulder(Sim& s, Enemy& e, f32 dt) {
    if (std::fabs(pv(s).mh[enemy_index(s, e)].speed) < .05f && std::fabs(pv(s).mh[enemy_index(s, e)].turn) < .03f) return;
    for (Enemy& q : s.enemies) if (&q != &e && q.alive() && !is_vehicle(q.type) && q.type != EnemyType::Drone && q.rope_y < .5f) if (const vec3 out = tank_out(e, q.pos, edef(q.type).radius); length2(out) > 0) {
        if (q.type == EnemyType::Sentry) { if (length(out) > .25f) hurt_enemy(s, q, 1e5f, HIT_BODY, q.pos, {0, -1, 0}, -1, WeaponId::None, Hurt::Fall, false); continue; }
        const vec3 to = q.pos + normalize(out) * std::min(length(out), 5.f * dt); if (!s.nav || s.nav->walkable(to, .3f)) q.pos = to;
    }
    for (Cart& c : s.carts) if (c.active) if (const vec3 out = tank_out(e, c.body.pos, .5f); length2(out) > 0) cart_impulse(c.body, c.body.pos + vec3{0, .5f, 0}, normalize(out) * (260.f * dt));
}
// Pallets and boxes under its tracks: flat from now on, for everybody, and the way over them is free.
void crush(Sim& s, const Enemy& e, const MachineHost& m) {
    const auto& all = blocks_of(s); if (all.empty() || (std::fabs(m.speed) < .05f && std::fabs(m.turn) < .03f)) return; const vec3 f = forward_of(e.yaw), r = right_of(e.yaw);
    for (int i = 0; i < (int)all.size(); i++) if (block_state(s, i) != BLOCK_OPEN) {
        const Obb& b = all[(size_t)i].box; if (b.center.y - b.half.y > e.pos.y + 2.f || b.center.y + b.half.y < e.pos.y + .2f || dist_xz(b.center, e.pos) > 7.f) continue;
        const vec3 br = right_of(b.yaw), bf = forward_of(b.yaw), d = b.center - e.pos; bool apart = false; for (const vec3 a : {f, r, br, bf}) apart |= std::fabs(dot(d, a)) > (HALF_L + .15f) * std::fabs(dot(f, a)) + HALF_W * std::fabs(dot(r, a)) + b.half.x * std::fabs(dot(br, a)) + b.half.z * std::fabs(dot(bf, a));      // two boxes meet when no side of either lies between them
        if (!apart && block_set(s, i, BLOCK_OPEN)) { s.emit({Ev::Impact, -1, -1, (u32)b.surface, b.center, {0, 1, 0}, 0}); sim_noise(s, b.center, 14.f, -1); }
    }
}
// Everybody who looks for a way walks around the place where it stands.
void floor_cost(Sim& s, const Enemy& e, MachineHost& m, bool on) {
    if (!s.nav) return; NavGrid& n = *s.nav; for (const int c : m.floor) n.cost[(size_t)c] = (u8)(n.cost[(size_t)c] - WRECK_COST); m.floor.clear(); if (!on) return;
    const int x0 = (int)std::floor((e.pos.x - n.origin.x) / n.cell), z0 = (int)std::floor((e.pos.z - n.origin.z) / n.cell), reach = (int)(5.f / n.cell); for (int z = std::max(0, z0 - reach); z <= std::min(n.h - 1, z0 + reach); z++) for (int x = std::max(0, x0 - reach); x <= std::min(n.w - 1, x0 + reach); x++) {
        const vec3 p = n.origin + vec3{((f32)x + .5f) * n.cell, 0, ((f32)z + .5f) * n.cell}; const int c = pv(s).tank.marked ? n.cell_at({p.x, e.pos.y + .3f, p.z}) : z * n.w + x; if (c >= 0 && length2(tank_out(e, {p.x, e.pos.y, p.z}, .6f)) > 0 && n.cost[(size_t)c] + WRECK_COST < 250) { n.cost[(size_t)c] = (u8)(n.cost[(size_t)c] + WRECK_COST); m.floor.push_back(c); } }
}

// ---- whom it sees, and where the next shell goes ----
bool sees(const Sim& s, const Enemy& e, const Player& p) { const vec3 eye = eye_of(e); return p.can_fight() && dist(eye, p.body.pos) < SEE_M && (sim_sight(s, eye, p.body.pos + vec3{0, p.body.height * .62f, 0}) || sim_sight(s, eye, p.eye_pos())); }
void look(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    if ((m.see_t -= dt) > 0) return; m.see_t = .2f; if (m.who >= 0 && !s.players[m.who].can_fight()) m.who = -1;
    m.sees = m.who >= 0 && sees(s, e, s.players[m.who]); if (!m.sees) { f32 best = 1e9f; for (int i = 0; i < SIM_PLAYERS; i++) if (const f32 far = dist_xz(s.players[i].body.pos, e.pos); s.players[i].active && far < best && sees(s, e, s.players[i])) { best = far; m.who = i; m.sees = true; } }
    if (m.sees) { m.known = s.players[m.who].body.pos; m.blind = 0; if (s.ai) s.ai->rumor[m.who].seen = s.time; } else m.blind += .2f;
}
bool take_mark(Sim& s, const Enemy& e, MachineHost& m) {
    const vec3 gun = e.pos + vec3{0, GUN_UP, 0};
    if (m.blind < 4.f && m.who >= 0) {                      // beside the one it has seen, wherever the shell bursts there: near enough to hurt, too far to kill
        f32 best = 1e9f; for (int k = 0; k < 26; k++) {
            const vec3 at = m.known + vec3{s.rng.range(-6.f, 6.f), s.rng.range(0, 2.4f), s.rng.range(-6.f, 6.f)}, dir = normalize(at - gun); if (std::fabs(pitch_from_dir(dir)) > 9.f * DEG) continue; const f32 far = shell_way(s, gun + dir * BARREL, dir, 130.f); if (far < 3.f || far > 129.f) continue;
            const vec3 end = gun + dir * (BARREL + far); const f32 d = nearest_player(s, end), off = std::fabs(d - SHELL_BESIDE); if (d > SHELL_BESIDE - 1.2f && off < best) { best = off; m.mark = end - vec3{0, .1f, 0}; } }
        if (best < 3.f) return true;
    }
    // Nobody to be seen: into the store. What counts is where the shell bursts, not what it was aimed at: through a window it flies on to the next shelf.
    const TankLot& l = pv(s).tank; if (m.spot < 0 || m.spot >= (int)l.posts.size() || dist_xz(e.pos, l.posts[(size_t)m.spot].pos) > 4.f) return false;
    const std::vector<vec3>& all = l.posts[(size_t)m.spot].sees; f32 best = 1e9f; for (int k = 0; k < 24 && !all.empty(); k++) {
        const vec3 at = all[(size_t)s.rng.irange(0, (i32)all.size() - 1)], dir = normalize(at - gun); const f32 far = shell_way(s, gun + dir * BARREL, dir, 130.f); if (far < 3.f || far > 129.f) continue;
        const vec3 end = gun + dir * (BARREL + far); if (s.map->open(s.map->zone_at(end))) continue; const f32 d = nearest_player(s, end), score = d + s.rng.range(0, 14.f); if (d > 6.f && score < best) { best = score; m.mark = end - vec3{0, .1f, 0}; } }
    return best < 1e8f;
}
void lights_out(Sim& s, vec3 at) {                          // never the last one: a dark store is a wave of its own
    int live = 0; for (const Circuit& c : s.circuits) live += c.state != CircuitState::Off; if (live < 2) return;
    int c = s.map->circuit_of(s.map->zone_at(at), at.y); if (c < 0 || c >= CIRCUITS || s.circuits[c].state == CircuitState::Off) c = power_random_live(s); if (c >= 0) power_off(s, c, true);
}
void fire(Sim& s, Enemy& e, MachineHost& m) {
    const vec3 dir = dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch), from = e.pos + vec3{0, GUN_UP, 0} + dir * BARREL; std::vector<RayHit> panes; const f32 far = shell_way(s, from, dir, 140.f, &panes);
    for (const RayHit& h : panes) { break_pane(s, -1, h.index, h.pos, h.normal); std::vector<i32> around; s.world.overlap({h.pos - vec3{1.6f, 1.6f, 1.6f}, h.pos + vec3{1.6f, 1.6f, 1.6f}}, around); int n = 0; for (const i32 i : around) if (i != h.index && i < (i32)s.world.statics.size() && s.world.statics[(size_t)i].surface == Surface::Glass && n++ < 4) break_pane(s, -1, i, s.world.statics[(size_t)i].center, h.normal); }      // the whole window goes
    m.shell_at = from + dir * std::max(0.f, far - .15f); m.shell_t = far / SHELL_SPEED; m.flying = true; e.shot_seq++; s.emit({Ev::TankShot, (i16)e.id, -1, 0, from, dir, far});
}
// The machine gun on the roof: a burst that starts beside him and creeps after him.
void roof_gun(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    const EnemyDef& d = edef(e.type); m.rest -= dt; const vec3 eye = e.pos + vec3{0, ROOF_UP, 0}; int who = m.whom; if (who >= 0 && (!s.players[who].can_fight() || dist_xz(s.players[who].body.pos, e.pos) > ROOF_M)) who = -1;
    if ((m.roof_t -= dt) <= 0) { m.roof_t = .2f; f32 best = 1e9f; who = -1; for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.can_fight()) if (const f32 far = dist_xz(p.body.pos, e.pos); far < ROOF_M && far < best && (outdoors(s, p.body.pos) || far < 20.f || (pv(s).tank.marked && s.map->open(s.map->zone_at(p.body.pos)))) && sees(s, e, p)) { best = far; who = i; } }
    m.whom = (i8)who; if (who < 0) { m.shots = 0; return; }
    const Player& p = s.players[who]; const vec3 chest = p.body.pos + vec3{0, p.body.height * .55f, 0};
    if (e.state == EState::Aim && m.shots <= 0) return;      // silent while the big gun aims: whoever listens hears the turret turn and has time to get away
    if (m.shots <= 0) { if (m.rest > 0) return; const vec3 way = normalize(flat(chest - e.pos)), side{-way.z, 0, way.x}; m.shots = 13; m.stream = chest + side * (s.rng.chance(.5f) ? 1.f : -1.f) * s.rng.range(2.6f, 4.2f) - vec3{0, .8f, 0}; m.next = .3f; }
    m.stream = approach(m.stream, chest, lerpf(5.f, 7.f, sat((f32)(s.wave.number - 15) / 15.f)) * dt); auto bell = [&] { return (s.rng.f01() + s.rng.f01() + s.rng.f01() - 1.5f) * 2.f; };
    for (m.next -= dt; m.next <= 0 && m.shots > 0; m.next += ROOF_ROUND_S) {
        m.shots--; const vec3 aim = normalize(m.stream - eye); if (aim.y < -.62f) continue;      // it cannot point down at whoever has climbed onto it
        const vec3 side = normalize(cross(aim, vec3{0, 1, 0})), up = cross(side, aim), dir = normalize(aim + side * (bell() * SPREAD) + up * (bell() * SPREAD)), from = eye + dir; const f32 gone = sim_stray_bullet(s, from, dir, 90.f); s.emit({Ev::EnemyShot, (i16)e.id, (i16)WeaponId::BulkBuy, 0, from, dir, gone}); bool hit = false;
        for (int i = 0; i < SIM_PLAYERS && !hit; i++) if (const Player& q = s.players[i]; q.alive() && line_meets(from, dir, gone, q.body.pos, .05f, q.body.height, q.body.radius + .03f)) { sim_hurt_player(s, i, d.gun_damage, from, e.id); if (s.ai) s.ai->pain[i] += d.gun_damage; hit = true; }
        for (Enemy& q : s.enemies) if (!hit && q.alive() && q.team == TEAM_PLAYERS && line_meets(from, dir, gone, q.pos, .05f, edef(q.type).height, edef(q.type).radius + .05f)) { hurt_enemy(s, q, d.gun_damage * 2.f, HIT_BODY, q.pos, dir, -1, WeaponId::BulkBuy, Hurt::Bullet, false); hit = true; }
    }
    if (m.shots <= 0) m.rest = s.rng.range(1.7f, 2.8f);
}
void next_post(Sim& s, Enemy& e, MachineHost& m) {
    const TankLot& l = pv(s).tank; f32 best = 1e9f; int to = -1; for (int i = 0; i < (int)l.posts.size(); i++) {
        const TankPost& q = l.posts[(size_t)i]; bool taken = false; for (int k = 0; k < MAX_ENEMIES; k++) if (const Enemy& o = s.enemies[k]; &o != &e && o.active() && o.type == EnemyType::Tank && (o.alive() ? pv(s).mh[k].spot == i : dist_xz(o.pos, q.pos) < 9.f)) taken = true;
        for (const Enemy& o : s.enemies) if (o.state == EState::Dead && o.type == EnemyType::AttackHeli && dist_xz(o.pos, q.pos) < 10.f) taken = true;
        if (taken) continue; f32 near = 1e9f, open = 1e9f; for (const Player& p : s.players) if (p.alive()) near = std::min(near, dist_xz(p.body.pos, q.pos)); for (const vec3 p : q.sees) open = std::min(open, from_players(s, p));
        const f32 k = std::min(open, 40.f) + dist_xz(q.pos, e.pos) * .25f + (i == m.spot ? 60.f : 0.f) + (near < 9.f ? 30.f : 0.f) + s.rng.range(0, 14.f); if (k < best) { best = k; to = i; } }
    if (to < 0) { m.spot_t = 6.f; return; }
    std::vector<vec3> way = way_to(l, e.pos, l.posts[(size_t)to].pos); if (way.empty()) { m.spot_t = 6.f; return; }
    floor_cost(s, e, m, false); m.spot = to; m.way = std::move(way); m.step = 0; m.arrived = false; m.face = yaw_from_dir(flat(l.posts[(size_t)to].look - l.posts[(size_t)to].pos));
}
}

// ---- the big lighter that brings it over the sea ----
static const Marker* dock_of(const Sim& s) { if (s.map) for (const Marker& k : s.map->markers) if (k.kind == "tank_ship") return &k; return nullptr; }
TankShip tank_ship(const Sim& s, f32 more) {
    TankShip t; const u32 from = s.map_state[STATE_RULES], left = s.map_state[STATE_RULES + 1]; if (!from) return t; const Marker* dock = dock_of(s); if (!dock) return t;
    const auto since = [&](u32 tick) { return (f32)(i32)(s.tick - tick) * TICK + more; }; const f32 come = since(from), go = left ? since(left) : 0.f; if (come < 0 || go > SHIP_SHUT + SHIP_GO) return t;
    t.here = true; t.yaw = dock->yaw; t.docked = come >= SHIP_COME && go <= SHIP_SHUT; t.ramp = left ? 1.f - smooth01(sat(go / SHIP_SHUT)) : smooth01(sat((come - SHIP_COME) / SHIP_RAMP));
    const f32 a = left ? sat((go - SHIP_SHUT) / SHIP_GO) : 1.f - sat(come / SHIP_COME); t.pos = dock->pos - forward_of(t.yaw) * (140.f * a * a) + vec3{0, 26.f * a * a * a, 0};       // it glides in along a flat curve and comes to rest; it leaves the same way, slowly at first
    return t;
}
// It waits until nothing of a tank stands on it any more, no wreck either.
void ship_tick(Sim& s) {
    u32 &from = s.map_state[STATE_RULES], &left = s.map_state[STATE_RULES + 1]; if (!from || !dock_of(s)) return; const TankShip t = tank_ship(s); if (!t.here) { from = left = 0; return; }
    if (left || t.ramp < 1.f) return; for (const Enemy& e : s.enemies) if (e.type == EnemyType::Tank && e.active() && dist_xz(e.pos, t.pos) < 30.f && dot(e.pos - t.pos, forward_of(t.yaw)) < HALF_L + .4f) return;
    left = std::max(1u, s.tick);
}
void ship_to_world(Sim& s) {                                // solid while it lies at the deck: whoever is quick can look inside, and flies with it for a moment
    if (!s.map_state[STATE_RULES]) return; const TankShip t = tank_ship(s); if (!t.docked) return; const vec3 f = forward_of(t.yaw), r = right_of(t.yaw); const f32 mid = (SHIP_HINGE + SHIP_END) * .5f, half = (SHIP_END - SHIP_HINGE) * .5f;
    auto put = [&](vec3 at, vec3 size) { Obb b; b.center = t.pos + r * at.x + vec3{0, at.y, 0} - f * at.z; b.half = size; b.yaw = t.yaw; b.surface = Surface::Metal; b.user = 3900u; s.world.dynamics.push_back(b); };
    put({0, -.3f, mid}, {4.f, .3f, half}); put({0, 4.25f, mid}, {4.f, .15f, half}); put({0, 2.05f, SHIP_END - .15f}, {4.f, 2.05f, .15f}); for (const f32 x : {-1.f, 1.f}) { put({x * 3.85f, 2.05f, mid}, {.15f, 2.05f, half}); put({x * 3.15f, 2.05f, SHIP_HINGE + .1f}, {.85f, 2.05f, .1f}); }
    if (t.ramp > .95f) put({0, -.06f, SHIP_HINGE - 2.f}, {2.3f, .06f, 2.f}); else if (t.ramp < .5f) put({0, 2.f, SHIP_HINGE}, {2.3f, 2.f, .06f});
}
static void stand_aboard(const Sim& s, Enemy& e) { const TankShip t = tank_ship(s); e.pos = t.pos - forward_of(t.yaw) * (SHIP_HINGE + 5.7f); e.yaw = e.aim_yaw = t.yaw; e.vel = {}; }

// How far, and which way, somebody with radius r has to go to be out of its hull. Zero: he is not in it, or stands on its deck. Right on every machine.
vec3 tank_out(const Enemy& e, vec3 feet, f32 r) {
    const vec3 d = feet - e.pos, f = forward_of(e.yaw), q = right_of(e.yaw); const f32 x = dot(d, q), z = dot(d, f), w = HALF_W + r - std::fabs(x), l = HALF_L + r - std::fabs(z); if (w <= 0 || l <= 0 || d.y > DECK - .05f || d.y < -2.f) return {};
    return w < l ? q * (x < 0 ? -w : w) : f * (z < 0 ? -l : l);
}
// How far a point is from its hull, for blasts: it is so long that its middle says little.
vec3 tank_near(const Enemy& e, vec3 p) { const vec3 d = p - e.pos, r = right_of(e.yaw), f = forward_of(e.yaw); return e.pos + r * clampf(dot(d, r), -HALF_W, HALF_W) + f * clampf(dot(d, f), -HALF_L, HALF_L) + vec3{0, .9f, 0}; }      // the part of its hull that is nearest
f32 tank_far(const Enemy& e, vec3 p) { const vec3 d = p - e.pos; const f32 x = std::max(0.f, std::fabs(dot(d, right_of(e.yaw))) - HALF_W), z = std::max(0.f, std::fabs(dot(d, forward_of(e.yaw))) - HALF_L), y = std::max({0.f, d.y - 2.5f, -d.y}); return std::sqrt(x * x + y * y + z * z); }
// What a hit is worth. Its armor stops nearly every bullet; heavy rounds do a bit, and the grill at its back lets everything through.
f32 tank_takes(WeaponId w, HitPart part, bool blast) { if (blast || w == WeaponId::None) return 1.f; if (part == HIT_WEAK) return .9375f /* with the 1.6 of every weak spot: 1.5 */; const f32 p = wdef(w).pierce; return wdef(w).cls == WeaponClass::Crossbow || p >= .9f ? .4f : p >= .5f ? .1f : .03f; }

// The map says where it drives: floor in the height of the first marker `tank_way` that it has room on, without the blocks it rolls flat. a = 0 of `tank_way` is where it comes in, every `tank_stop` a place from which it shoots.
static void marked_lot(Sim& s, const std::vector<const Marker*>& ways) {
    SimPriv& v = pv(s); TankLot& l = v.tank; const aabb b = s.map->bounds; const Marker* in = ways[0]; for (const Marker* k : ways) if (k->a < in->a) in = k;
    l.marked = true; l.y = in->pos.y; l.lo = {std::floor(b.lo.x), 0, std::floor(b.lo.z)}; l.w = (int)std::ceil(b.hi.x - l.lo.x); l.h = (int)std::ceil(b.hi.z - l.lo.z); l.room.assign((size_t)(l.w * l.h), 0.f); const i32 blocks = v.block_first < 0 ? (i32)s.world.statics.size() : v.block_first;
    std::vector<Obb> solid; for (i32 i = 0; i < blocks; i++) if (const Obb& q = s.world.statics[(size_t)i]; q.center.y + q.half.y > l.y + .45f && q.center.y - q.half.y < l.y + 2.7f && (q.flags & ~COL_BLOCKS_MOVE)) solid.push_back(q);
    for (int c = 0; c < l.w * l.h; c++) { const vec3 p = middle(l, c); if (s.world.ray({p.x, l.y + .3f, p.z}, {0, -1, 0}, .8f, COL_BLOCKS_MOVE).hit) l.room[(size_t)c] = 6.f; else { Obb o; o.center = {p.x, l.y + 1.f, p.z}; o.half = {.5f, 1.f, .5f}; solid.push_back(o); } }      // where the floor ends is as good as a wall
    for (const Obb& q : solid) {
        const f32 c = std::fabs(std::cos(q.yaw)), n = std::fabs(std::sin(q.yaw)), rx = q.half.x * c + q.half.z * n + 5.f, rz = q.half.x * n + q.half.z * c + 5.f; const vec3 r = right_of(q.yaw), f = forward_of(q.yaw);
        for (int z = std::max(0, (int)(q.center.z - rz - l.lo.z)); z <= std::min(l.h - 1, (int)(q.center.z + rz - l.lo.z)); z++) for (int x = std::max(0, (int)(q.center.x - rx - l.lo.x)); x <= std::min(l.w - 1, (int)(q.center.x + rx - l.lo.x)); x++) {
            f32& k = l.room[(size_t)(z * l.w + x)]; if (k <= 0) continue; const vec3 d = middle(l, z * l.w + x) - q.center; const f32 u = std::max(0.f, std::fabs(dot(d, r)) - q.half.x), w = std::max(0.f, std::fabs(dot(d, f)) - q.half.z); k = std::min(k, std::sqrt(u * u + w * w)); }
    }
    std::vector<vec3> rooms; const NavGrid& n = *s.nav; for (int c = 0; c < n.cells(); c++) if (n.height[(size_t)c] != NavGrid::NO_FLOOR && n.clearance[(size_t)c] > 1) if (const vec3 p = n.middle(c); (int)std::floor(p.x / n.cell) % 7 == 0 && (int)std::floor(p.z / n.cell) % 7 == 0 && !s.map->open(s.map->zone_at(p))) for (const f32 up : {.3f, 1.7f}) rooms.push_back(p + vec3{0, up, 0});
    std::vector<const Marker*> stops = s.map->find("tank_stop"); if (stops.empty()) stops = ways; int cut = 0;
    for (const Marker* k : stops) {
        const int c = near_cell(l, k->pos); if (c < 0) { cut++; continue; } const vec3 at = middle(l, c); if (way_to(l, in->pos, at).empty()) { cut++; continue; }
        TankPost q; q.pos = {at.x, s.nav->floor_y({at.x, l.y, at.z}), at.z}; vec3 sum; for (const vec3 p : rooms) if (dist_xz(p, q.pos) < 66.f && sim_sight(s, q.pos + vec3{0, EYE_UP, 0}, p)) { q.sees.push_back(p); sum += p; } q.look = q.sees.empty() ? q.pos + forward_of(k->yaw) * 9.f : sum / (f32)q.sees.size(); l.posts.push_back(std::move(q));
    }
    if (cut) LOGW("map %s: the tank does not get to %d of its %d stops", s.map->name.c_str(), cut, (int)stops.size());
    if (!l.posts.empty()) l.gates.push_back(in->pos);
}
// The lot, seen by something 3.5 m wide. Made once per match.
void tank_init(Sim& s) {
    SimPriv& v = pv(s); TankLot& l = v.tank; l = TankLot{}; const aabb b = s.map->bounds; if (!b.valid() || !s.nav) return;
    if (const std::vector<const Marker*> ways = s.map->find("tank_way"); !ways.empty()) { marked_lot(s, ways); return; }
    if (s.map->card.number && !s.map->has_field()) return;  // no lot and no way for it on this map
    l.lo = {std::floor(b.lo.x), 0, std::floor(b.lo.z)}; l.w = (int)std::ceil(b.hi.x - l.lo.x); l.h = (int)std::ceil(b.hi.z - l.lo.z); l.room.assign((size_t)(l.w * l.h), 0.f); for (int c = 0; c < l.w * l.h; c++) if (const vec3 p = middle(l, c); outdoors(s, p) || (s.map->zone_at(p) == Zone::Outside && !s.world.blocked(p + vec3{0, 2.6f, 0}, p + vec3{0, 30.f, 0}, COL_BLOCKS_BULLETS))) l.room[(size_t)c] = 6.f;
    for (const Obb& q : s.world.statics) {
        if (q.center.y + q.half.y < .45f || q.center.y - q.half.y > 2.7f || !(q.flags & ~COL_BLOCKS_MOVE)) continue;                                                      // what only holds back people is a wall nobody sees, at the edge of the map: it comes from beyond that
        const f32 c = std::fabs(std::cos(q.yaw)), n = std::fabs(std::sin(q.yaw)), rx = q.half.x * c + q.half.z * n + 5.f, rz = q.half.x * n + q.half.z * c + 5.f; const vec3 r = right_of(q.yaw), f = forward_of(q.yaw);
        for (int z = std::max(0, (int)(q.center.z - rz - l.lo.z)); z <= std::min(l.h - 1, (int)(q.center.z + rz - l.lo.z)); z++) for (int x = std::max(0, (int)(q.center.x - rx - l.lo.x)); x <= std::min(l.w - 1, (int)(q.center.x + rx - l.lo.x)); x++) {
            f32& k = l.room[(size_t)(z * l.w + x)]; if (k <= 0) continue; const vec3 d = middle(l, z * l.w + x) - q.center; const f32 u = std::max(0.f, std::fabs(dot(d, r)) - q.half.x), w = std::max(0.f, std::fabs(dot(d, f)) - q.half.z); k = std::min(k, std::sqrt(u * u + w * w)); }
    }
    // The floor of the store that can be seen from outside, and the places that see most of it
    std::vector<vec3> in; for (f32 z = b.lo.z + 2.f; z < b.hi.z; z += 3.f) for (f32 x = b.lo.x + 2.f; x < b.hi.x; x += 3.f) if (const vec3 p{x, 0, z}; s.nav->walkable(p, .4f) && !outdoors(s, p) && s.map->zone_at(p) != Zone::Outside) for (const f32 up : {.3f, 1.7f}) in.push_back({x, s.nav->floor_y(p) + up, z});
    if (in.empty()) return; Rng rng(77); struct Try { vec3 pos; f32 open; }; std::vector<Try> all;
    for (int z = 2; z < l.h; z += 4) for (int x = 2; x < l.w; x += 4) { const int c = z * l.w + x; if (l.room[(size_t)c] < SPIN_M) continue; const vec3 p = middle(l, c), eye = p + vec3{0, EYE_UP, 0}; int seen = 0, looked = 0; for (int k = 0; k < 90 && looked < 40; k++) { const vec3 q = in[(size_t)rng.irange(0, (int)in.size() - 1)]; const f32 far = dist_xz(p, q); if (far > 62.f) continue; looked++; seen += sim_sight(s, eye, q); } if (outdoors(s, p) && looked > 8 && seen) all.push_back({p, (f32)seen / (f32)looked}); }
    std::sort(all.begin(), all.end(), [](const Try& p, const Try& q) { return p.open > q.open; });
    for (const Try& t : all) {
        if (l.posts.size() >= 7) break; bool near = false; for (const TankPost& q : l.posts) near |= dist_xz(q.pos, t.pos) < 11.f; if (near) continue;
        TankPost q; q.pos = t.pos; q.pos.y = s.nav->floor_y(t.pos); vec3 sum; for (const vec3 p : in) if (const f32 far = dist_xz(p, t.pos); far < 66.f && sim_sight(s, t.pos + vec3{0, EYE_UP, 0}, p)) { q.sees.push_back(p); sum += p; } if (q.sees.size() < 5) continue; q.look = sum / (f32)q.sees.size(); if (!l.posts.empty() && way_to(l, l.posts[0].pos, q.pos).empty()) continue; l.posts.push_back(std::move(q));
    }
    if (l.posts.empty()) return;
    // Where it comes in: from the edge of the map, on the shortest ways, and far enough from its places to be seen coming
    const WayField f = field_to(l, near_cell(l, l.posts[0].pos)); std::vector<std::pair<f32, vec3>> rim; for (int c = 0; c < l.w * l.h; c++) if (l.room[(size_t)c] >= WIDE + .4f && f.back[(size_t)c] >= 0) { const vec3 p = middle(l, c); if (std::min({p.x - b.lo.x, b.hi.x - p.x, p.z - b.lo.z, b.hi.z - p.z}) > 1.6f) continue; f32 near = 1e9f; for (const TankPost& q : l.posts) near = std::min(near, dist_xz(p, q.pos)); if (near > 28.f) rim.push_back({f.cost[(size_t)c], p}); }
    std::sort(rim.begin(), rim.end(), [](const auto& p, const auto& q) { return p.first < q.first; });
    for (const auto& [far, p] : rim) { if (l.gates.size() >= 3 || (!l.gates.empty() && far > rim[0].first + 30.f)) break; bool near = false; for (const vec3 q : l.gates) near |= dist_xz(p, q) < 15.f; if (!near) l.gates.push_back(p); }
}
static void tank_ready(Sim& s, Enemy& e, f32 share) {
    SimPriv& v = pv(s); const EnemyDef& d = edef(e.type); const int players = std::max(1, player_count(s)); e.hp = e.hp_max = std::round(d.hp * share * (1.f + .5f * (f32)(players - 1)) * (1.f + .04f * (f32)std::clamp(s.wave.number - 15, 0, 20))); e.armor = 0; e.aim_pitch = 0; e.state = EState::Move; e.state_t = 0; e.flags |= EF_SEEN;
    const int i = enemy_index(s, e); v.eh[i] = EnemyHost{}; v.eh[i].last_pos = e.pos; MachineHost& m = v.mh[i] = MachineHost{}; m.known = v.home; m.rest = 1.f; m.reload = 2.f;
}
Enemy* tank_enter(Sim& s, f32 share) {
    SimPriv& v = pv(s); const TankLot& l = v.tank; if (l.posts.empty() || l.gates.empty()) return nullptr;
    int gate = 0; f32 best = -1; for (int i = 0; i < (int)l.gates.size(); i++) if (const f32 k = std::min(nearest_player(s, l.gates[(size_t)i]), 60.f) + s.rng.range(0, 25.f); k > best) { best = k; gate = i; }
    const vec3 at = l.gates[(size_t)gate]; const aabb b = s.map->bounds; const f32 west = at.x - b.lo.x, east = b.hi.x - at.x, north = at.z - b.lo.z, south = b.hi.z - at.z, least = std::min({west, east, north, south}); const vec3 out = least == south ? vec3{0, 0, 1} : least == north ? vec3{0, 0, -1} : least == east ? vec3{1, 0, 0} : vec3{-1, 0, 0};
    if (l.marked) {                                         // straight from its marker, its nose toward the first piece of the way
        Enemy* e = ai_spawn(s, EnemyType::Tank, at, 0, s.wave.number); if (!e) return nullptr;
        tank_ready(s, *e, share); MachineHost& m = v.mh[enemy_index(s, *e)]; e->pos = at; next_post(s, *e, m); if (m.way.empty()) { *e = Enemy{}; return nullptr; }
        vec3 to = l.posts[(size_t)m.spot].pos; for (const vec3 p : m.way) if (dist_xz(p, at) > 1.5f) { to = p; break; } e->yaw = e->aim_yaw = yaw_from_dir(flat(to - at));
        if (dock_of(s) && !s.map_state[STATE_RULES]) { s.map_state[STATE_RULES] = std::max(1u, s.tick); s.map_state[STATE_RULES + 1] = 0; m.aboard = true; m.way.insert(m.way.begin(), at); stand_aboard(s, *e); v.eh[enemy_index(s, *e)].last_pos = e->pos; }      // a lighter brings it, unless the last one is still here
        announce(s, Line::TankHere); return e;
    }
    const vec3 from = at + out * (least + 9.f); Enemy* e = ai_spawn(s, EnemyType::Tank, from, yaw_from_dir(-out), s.wave.number); if (!e) return nullptr;
    tank_ready(s, *e, share); e->yaw = e->aim_yaw = yaw_from_dir(-out); const int i = enemy_index(s, *e); v.eh[i].last_pos = from; MachineHost& m = v.mh[i]; e->pos = at; next_post(s, *e, m); if (m.way.empty()) { *e = Enemy{}; return nullptr; } m.way.insert(m.way.begin(), at); e->pos = {from.x, s.nav->floor_y(at), from.z}; announce(s, Line::TankHere); return e;
}
void tank_tick(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    e.state_t += dt; e.flags |= EF_SEEN; if (m.aboard) { stand_aboard(s, e); m.aboard = tank_ship(s).ramp < 1.f; m.reload = 1.5f; return; }      // it rolls when the ramp lies on the deck
    const int wave = s.wave.number; auto go = [&](EState n) { if (e.state != n) { e.state = n; e.state_t = 0; } };
    if (m.flying && (m.shell_t -= dt) <= 0) { m.flying = false; const BlastDef& b = BLASTS[(int)Boom::TankShell]; sim_explode(s, m.shell_at, b.radius, b.damage, -1, (u8)Boom::TankShell); if (++m.shells % 2 == 0) lights_out(s, m.shell_at); }
    look(s, e, m, dt); roof_gun(s, e, m, dt); m.reload -= dt; m.spot_t -= dt;
    const bool still = e.state == EState::Aim || e.state == EState::Fire, was = m.arrived; const bool there = drive(s, e, m, still, dt); shoulder(s, e, dt); crush(s, e, m); if (there && !was) { m.arrived = true; m.spot_t = s.rng.range(26.f, 38.f); floor_cost(s, e, m, true); }
    // ---- the big gun
    const vec3 gun = e.pos + vec3{0, GUN_UP, 0}, at = still ? m.mark : m.sees || m.blind < 5.f ? m.known : e.pos + forward_of(e.yaw) * 30.f; const vec3 to = at + vec3{0, still ? .1f : .9f, 0} - gun; const f32 off = wrap_pi(yaw_from_dir(to) - e.aim_yaw), rise = clampf(pitch_from_dir(to), -9.f * DEG, 18.f * DEG) - e.aim_pitch, k = TURN_GUN * dt; e.aim_yaw = wrap_pi(e.aim_yaw + clampf(off, -k, k)); e.aim_pitch += clampf(rise, -k * .5f, k * .5f);
    if (e.state == EState::Fire) { if (e.state_t > .5f) { go(EState::Move); m.reload = lerpf(7.5f, 5.f, sat((f32)(wave - 15) / 15.f)) * s.rng.range(.9f, 1.15f); } return; }
    if (e.state == EState::Aim) { if (e.state_t >= AIM_S && std::fabs(off) < .02f && std::fabs(rise) < .02f) { fire(s, e, m); go(EState::Fire); } else if (e.state_t > 9.f) { go(EState::Move); m.reload = 1.f; } return; }
    if (m.reload <= 0 && std::fabs(m.speed) < .4f && (m.arrived || m.sees)) { if (take_mark(s, e, m)) go(EState::Aim); else m.reload = 1.2f; return; }
    if (m.arrived && (m.spot_t <= 0 || (m.blind > 14.f && m.spot_t < 20.f))) next_post(s, e, m);      // nobody lets himself be seen, or it has been here long enough
}
void tank_down(Sim& s, Enemy& e, MachineHost& m, int pid) { floor_cost(s, e, m, false); m.killer = (i8)pid; m.flying = false; e.hp = 0; e.vel = {}; e.state = EState::Dying; e.state_t = 0; s.emit({Ev::VehicleDown, (i16)e.id, (i16)e.type, (u32)std::max(0, pid), e.pos}); announce(s, Line::TankDown); }
bool tank_burns(Sim& s, Enemy& e, MachineHost& m, f32 dt) {      // true in the moment in which it blows up
    e.state_t += dt; if (e.state != EState::Dying || e.state_t < BURN_S) return false;
    e.state = EState::Dead; e.state_t = 0; const BlastDef& b = BLASTS[(int)Boom::Wreck]; sim_explode(s, e.pos + vec3{0, 1.4f, 0}, b.radius, b.damage, m.killer, (u8)Boom::Wreck); drop_loot(s, e, m.killer); return true;
}
} // namespace bf
