// Black Friday - machines too big for the enemies' brain: attack helicopters, the tank. Host only, except sim_objective() and wrecks_to_world().
// An attack helicopter hangs where it can see somebody: before the windows, over a hole in the roof, over the lot. Its stream of bullets starts beside him and creeps after him, so whoever keeps
// running or gets behind something lives. In a wave with WaveDef::heli_drops it stays over the lot and lets men down on ropes until somebody shoots it out of the sky.
// A map with markers `air_spot` says itself where it hangs, at any height, also beside a deck. Where one can fall out of the map it falls past everything, and its money lies at the nearest edge.
#include "game/ai.h"
#include "game/blocks.h"
#include "game/falls.h"
#include <map>
namespace bf {
using namespace ai;
namespace {
constexpr f32 CELL = 2.f, SKY_M = 14.f;                     // the map from above: the highest thing in every square of 2 m, and a rim around it
constexpr f32 BODY_M = 3.4f, ROTOR_M = 7.4f, DISC_UP = 2.6f, LOW_Y = 5.4f, ROOF_Y = 2.7f;    // it hangs this high over the lot (skids), and over a skylight
constexpr f32 GUN_X = 1.25f, GUN_Y = .75f, GUN_Z = 1.3f, ROPE_X = 1.35f, ROPE_Z = -.15f, ROPE_UP = 1.75f;      // where its guns and ropes hang, beside and above the middle between the skids
constexpr f32 DROP_HP = .65f, ROUNDS_S = 26.f, SPREAD = .8f * DEG, SEE_M = 62.f;
constexpr int BACK = 60;                                    // so many meters behind the lot it comes from

struct Sky { int w = 0, h = 0; vec3 lo; };
Sky sky_of(const Sim& s) { const aabb b = s.map->bounds; return {(int)std::ceil((b.hi.x - b.lo.x + 2 * SKY_M) / CELL), (int)std::ceil((b.hi.z - b.lo.z + 2 * SKY_M) / CELL), {b.lo.x - SKY_M, 0, b.lo.z - SKY_M}}; }
// The highest thing within r around a place.
f32 top_near(const Sim& s, vec3 p, f32 r) {
    const auto& t = pv(s).air_top; const Sky k = sky_of(s); if (t.empty()) return 0;
    f32 best = 0; const int x0 = (int)std::floor((p.x - r - k.lo.x) / CELL), x1 = (int)std::floor((p.x + r - k.lo.x) / CELL), z0 = (int)std::floor((p.z - r - k.lo.z) / CELL), z1 = (int)std::floor((p.z + r - k.lo.z) / CELL);
    for (int z = std::max(0, z0); z <= std::min(k.h - 1, z1); z++) for (int x = std::max(0, x0); x <= std::min(k.w - 1, x1); x++) best = std::max(best, t[(size_t)(z * k.w + x)]);
    return best;
}
bool air_free(const Sim& s, vec3 p) { return top_near(s, p, BODY_M) < p.y - .6f && top_near(s, p, ROTOR_M) < p.y + DISC_UP; }
vec3 heli_eye(const Enemy& e) { return e.pos + vec3{0, .6f, 0} + forward_of(e.yaw) * 2.4f; }
bool sees(const Sim& s, vec3 eye, const Player& p) { return p.can_fight() && dist(eye, p.body.pos) < SEE_M && (sim_sight(s, eye, p.body.pos + vec3{0, p.body.height * .62f, 0}) || sim_sight(s, eye, p.eye_pos())); }
bool drops_men(const Sim& s) { return pv(s).def.heli_drops && std::any_of(pv(s).air.begin(), pv(s).air.end(), [](const AirSpot& a) { return a.men; }); }

// ---- where it goes next: a look at a few places in every tick, and when it has been through all of them it takes the best ----
void look_around(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    SimPriv& v = pv(s); if (v.air.empty()) return;
    if (m.been.size() != v.air.size()) m.been.assign(v.air.size(), -1e3); m.spot_t -= dt; if (m.look < 0) { if (m.spot_t > 0 && m.spot >= 0) return; m.look = 0; m.best = -1; m.best_k = 1e9f; }
    const bool drops = drops_men(s), tall = s.map->card.tall(); bool lot = false; for (const AirSpot& a : v.air) lot |= a.skylight < 0;      // men come down on the lot; where there is none, through a skylight
    auto taken = [&](vec3 at) { for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& q = s.enemies[i]; &q != &e && q.active() && q.type == EnemyType::AttackHeli) if (q.state == EState::Dead ? dist_xz(q.pos, at) < 9.f : v.mh[i].spot >= 0 && dist_xz(v.air[(size_t)v.mh[i].spot].pos, at) < 19.f) return true; return false; };
    for (int k = 0; k < 7 && m.look < (int)v.air.size(); k++, m.look++) {
        const AirSpot& a = v.air[(size_t)m.look]; if ((drops && ((lot && a.skylight >= 0) || !a.men)) || taken(a.pos)) continue;
        f32 near = 1e9f, seen = 1e9f; for (const Player& p : s.players) if (p.alive()) near = std::min(near, tall ? dist(p.body.pos, a.pos) : dist_xz(p.body.pos, a.pos));
        const bool close = drops && near < SPAWN_MIN_DIST + 3.f;                             // nobody comes down on a rope right beside a player: such a place only when there is no other
        const f32 idle = (a.marked ? 45.f + (1.f - a.view) * 12.f + 60.f * (1.f - sat((f32)(s.time - m.been[(size_t)m.look]) / 50.f)) : 45.f + (1.f - a.view) * 70.f) + dist_xz(a.pos, e.pos) * .2f + s.rng.range(0, 14.f) + (m.look == m.spot ? 9.f : 0.f);      // where nobody is in sight: over the lot, before the big windows. Behind the house nobody would ever find it. Between places the map has marked it goes round: whoever hides below a deck is looked for there too
        f32 score = (close ? 60.f : 0.f) + dist_xz(a.pos, e.pos) * .30f + std::fabs(near - (drops ? 32.f : 24.f)) * .8f + s.rng.range(0, 14.f) + (m.look == m.spot ? 9.f : 0.f) + (a.skylight >= 0 ? 5.f : 0.f); if ((drops ? score : std::min(score, idle)) > m.best_k) continue;
        const vec3 eye = a.pos + vec3{0, .8f, 0}; for (const Player& p : s.players) if (p.can_fight()) if (const f32 far = dist(p.body.pos, a.pos); far > 6.f && far < seen && sees(s, eye, p)) seen = far;
        if (seen > 1e8f) score = drops ? score + 45.f : idle; if (score < m.best_k) { m.best_k = score; m.best = m.look; }
    }
    if (m.look < (int)v.air.size()) return;
    m.look = -1; if (m.best >= 0 && taken(v.air[(size_t)m.best].pos)) { m.spot_t = 0; return; }       // the other one was quicker: look again
    if (m.best >= 0) { m.spot = m.best; if (m.best < (int)m.been.size()) m.been[(size_t)m.best] = s.time; }
    m.spot_t = drops ? 1e9f : m.best_k < 45.f ? s.rng.range(9.f, 14.f) : s.rng.range(3.5f, 5.5f);     // found somebody: it stays there for two or three bursts. Nobody anywhere: on to the next window
}

// ---- flying. It speeds up and slows down like something heavy, and climbs over whatever lies on the way ----
void fly(Sim& s, Enemy& e, MachineHost& m, vec3 to, f32 nose, f32 dt) {
    const EnemyDef& d = edef(e.type); const vec3 way = flat(to - e.pos); const f32 far = length(way); const vec3 dir = far > .01f ? way / far : vec3{};
    f32 need = 0; for (f32 k = 0; k <= std::min(far, 20.f); k += 4.f) need = std::max(need, top_near(s, e.pos + dir * k, k < 5.f ? BODY_M + .6f : ROTOR_M) + 2.f);
    if (far < 1.5f) need = std::min(need, to.y);
    const f32 high = std::max(far < 16.f ? to.y : std::max(to.y, 9.f), need), climb = high - e.pos.y; f32 speed = std::min(d.speed_run, std::sqrt(2.f * 4.2f * far) * .92f); if (climb > .5f) speed *= std::max(.08f, 1.f - (climb - .5f) / 4.f);      // up first, then on
    m.vel = approach(m.vel, vec3{dir.x * speed, m.vel.y, dir.z * speed}, 6.5f * dt); m.vel.y = damp(m.vel.y, clampf(climb * 1.1f, -4.f, 6.f), 2.6f, dt);
    e.pos += m.vel * dt; e.vel = m.vel;
    const f32 want = far > 11.f ? yaw_from_dir(dir) : nose, turn = wrap_pi(want - e.yaw); m.turn = damp(m.turn, clampf(turn * 1.6f, -1.35f, 1.35f), 3.5f, dt); e.yaw = wrap_pi(e.yaw + m.turn * dt);
}

// ---- its guns ----
void one_round(Sim& s, Enemy& e, MachineHost& m) {
    const EnemyDef& d = edef(e.type); const vec3 f = forward_of(e.yaw), r = right_of(e.yaw); const vec3 from = e.pos + r * (m.shots & 1 ? GUN_X : -GUN_X) + vec3{0, GUN_Y, 0} + f * GUN_Z; m.shots++;
    auto bell = [&] { return (s.rng.f01() + s.rng.f01() + s.rng.f01() - 1.5f) * 2.f; }; const vec3 aim = normalize(m.stream - from), side = normalize(cross(aim, vec3{0, 1, 0})), up = cross(side, aim); const vec3 dir = normalize(aim + side * (bell() * SPREAD) + up * (bell() * SPREAD));
    const f32 far = 90.f; const RayHit wall = s.world.ray(from, dir, far, COL_BLOCKS_BULLETS); f32 gone = wall.hit ? wall.t : far;
    if (wall.hit && (wall.flags & COL_THIN)) gone = sim_stray_bullet(s, from, dir, far); else if (wall.hit && m.shots % 2 == 0) sim_stray_bullet(s, from, dir, far);      // through a window: the pane bursts, the bullet flies on
    if (m.shots % 2 == 0) { e.shot_seq++; s.emit({Ev::EnemyShot, (i16)e.id, (i16)WeaponId::SpinCycle, 0, from, dir, gone}); }
    if (const int n = m.spot >= 0 ? pv(s).air[(size_t)m.spot].skylight : -1; n >= 0 && dist_xz(e.pos, pv(s).air[(size_t)m.spot].pos) < 5.f) break_skylight(s, n);
    auto passes = [&](vec3 feet, f32 low, f32 tall, f32 wide) { return line_meets(from, dir, gone, feet, low, tall, wide); };
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.alive() && passes(p.body.pos, .05f, p.body.height, p.body.radius + .03f)) { sim_hurt_player(s, i, d.gun_damage * lerpf(.33f, 1.1f, std::pow(sat((f32)(s.wave.number - 5) / 15.f), 1.4f)) * (player_count(s) == 1 ? .7f : 1.f) * (drops_men(s) ? .6f : 1.f) /* two of them at once */, from, e.id); if (s.ai) s.ai->pain[i] = std::max(s.ai->pain[i], std::min(s.ai->pain[i] + 1.f, 60.f)) /* the men on the ground hold back a little meanwhile, but they never fall silent because of it */; return; }
    for (Enemy& q : s.enemies) if (q.alive() && q.team == TEAM_PLAYERS && passes(q.pos, .05f, edef(q.type).height, edef(q.type).radius + .05f)) { hurt_enemy(s, q, d.gun_damage * 2.f, HIT_BODY, from + dir * std::min(gone, dist(q.pos, from)), dir, -1, WeaponId::SpinCycle, Hurt::Bullet, false); return; }
}
// Two helicopters never pour their bullets on the same player at the same time: they take turns.
bool busy_with(const Sim& s, const Enemy& me, int who) { for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& q = s.enemies[i]; &q != &me && q.hostile() && q.type == EnemyType::AttackHeli && (q.state == EState::Aim || q.state == EState::Fire) && pv(s).mh[i].who == who) return true; return false; }
void guns(Sim& s, Enemy& e, MachineHost& m, bool ready, f32 dt) {
    const EnemyDef& d = edef(e.type); const vec3 eye = heli_eye(e); m.rest -= dt; m.see_t -= dt; const int wave = std::max(1, s.wave.number);
    if (m.see_t <= 0) {                                      // whom does it see? It keeps the one it has as long as it can
        m.see_t = .15f; if (m.who >= 0 && !s.players[m.who].can_fight()) m.who = -1;
        const bool same = m.who >= 0 && sees(s, eye, s.players[m.who]); m.sees = same;
        if (!same) { f32 best = 1e9f; for (int i = 0; i < SIM_PLAYERS; i++) if (const f32 far = dist_xz(s.players[i].body.pos, e.pos); s.players[i].active && far < best && sees(s, eye, s.players[i])) { best = far; m.who = i; m.sees = true; } }
        if (m.sees) { if (s.ai) { s.ai->rumor[m.who].seen = s.time; } m.blind = 0; } else m.blind += .15f;
    }
    if (m.who < 0) { if (e.state != EState::Move) { e.state = EState::Move; e.state_t = 0; } e.aim_yaw = wrap_pi(e.aim_yaw + clampf(wrap_pi(e.yaw + .5f * std::sin((f32)s.time * .8f) - e.aim_yaw), -1.2f * dt, 1.2f * dt)); e.aim_pitch = damp(e.aim_pitch, -.35f, 2.f, dt); return; }
    const Player& p = s.players[m.who]; const vec3 chest = p.body.pos + vec3{0, p.body.height * .55f, 0};
    if (m.sees) m.known = chest;
    const vec3 at = e.state == EState::Fire ? m.stream : m.known, way = at - eye; const f32 yaw = yaw_from_dir(way), pitch = pitch_from_dir(way), k = 3.2f * dt; e.aim_yaw = e.state == EState::Fire ? yaw : wrap_pi(e.aim_yaw + clampf(wrap_pi(yaw - e.aim_yaw), -k, k)); e.aim_pitch = e.state == EState::Fire ? pitch : e.aim_pitch + clampf(pitch - e.aim_pitch, -k, k);
    if (e.state == EState::Move) { if (ready && m.sees && m.rest <= 0 && std::fabs(wrap_pi(yaw - e.yaw)) < 1.3f) { if (busy_with(s, e, m.who)) m.rest = .5f; else { e.state = EState::Aim; e.state_t = 0; } } return; }
    if (e.state == EState::Aim) {
        if (!m.sees && m.blind > 1.2f) { e.state = EState::Move; e.state_t = 0; m.rest = .6f; return; }
        if (e.state_t < d.reaction_s) return;
        const vec3 flat_way = normalize(flat(m.known - e.pos)), side{-flat_way.z, 0, flat_way.x}; const f32 off = s.rng.chance(.5f) ? 1.f : -1.f; m.stream = m.known + side * (off * s.rng.range(3.2f, 4.8f)) - flat_way * s.rng.range(1.f, 2.4f) - vec3{0, 1.f, 0}; m.next = 0; e.state = EState::Fire; e.state_t = 0; return;
    }
    // Firing: the stream runs after him over the floor. A player who sprints is as fast as it is.
    const f32 creep = lerpf(5.6f, 8.4f, sat((f32)(wave - 5) / 15.f)); m.stream = approach(m.stream, m.known, creep * dt);
    for (m.next -= dt; m.next <= 0; m.next += 1.f / ROUNDS_S) one_round(s, e, m);
    if (e.state_t > lerpf(4.f, 5.5f, sat((f32)(wave - 5) / 15.f)) || (m.blind > 1.4f)) { e.state = EState::Move; e.state_t = 0; m.rest = wave <= 5 ? 2.6f : lerpf(2.2f, 1.4f, sat((f32)(wave - 6) / 14.f)); }
}

// ---- men on ropes ----
int nearest_way_in(Sim& s, vec3 at, EnemyType t) {           // like somebody who got out of a van right here
    const SimPriv& v = pv(s); const SpawnPoint* best = nullptr; f32 d = 1e9f; for (const SpawnPoint& q : v.spawns) if (q.kind == 0 && !q.ways.empty()) if (const f32 k = dist_xz(q.pos, at); k < d) { d = k; best = &q; }
    return best ? choose_door(s, *best, t) : -1;
}
void let_down(Sim& s, Enemy& e, MachineHost& m, bool still, f32 dt) {
    SimPriv& v = pv(s); const int cap = wave_alive_cap(v.def, player_count(s)); if (!still) return;
    if ((m.drop_t -= dt) > 0 || e.rounds == 0) return;
    const f32 most = std::min(.65f * (f32)cap, 5.f + 3.f * (f32)player_count(s) + .15f * (f32)std::max(0, s.wave.number - 10)); const int room = (int)std::lround(most) - (team_alive(s) - vehicles_left(s)); if (room < (m.men > 0 ? 1 : 2)) { m.drop_t = m.men > 0 ? .4f : 1.f; return; }       // counted again for every man: the other helicopter lets men down, too. Never more than two thirds of what the store holds, 8 for one player and 3 more for each friend: somebody has to get out to the helicopters
    if (m.men <= 0) m.men = 2;
    const vec3 foot{e.pos.x, s.nav->floor_y(e.pos), e.pos.z}; if (from_players(s, foot) < SPAWN_MIN_DIST + 1.5f) { m.drop_t = .5f; m.spot_t = std::min(m.spot_t, 0.f); return; }       // somebody came out to it: it finds another place, and shoots at him meanwhile
    const int side = m.men == 2 ? -1 : 1; const vec3 rope = e.pos + right_of(e.yaw) * (ROPE_X * (f32)side) + forward_of(e.yaw) * ROPE_Z; const vec3 from{rope.x, e.pos.y + ROPE_UP, rope.z};
    if (!s.nav->walkable({rope.x, s.nav->floor_y(rope), rope.z}, .34f)) { m.drop_t = 1.f; m.men--; return; }
    Enemy* n = ai_spawn(s, EnemyType::Paratrooper, from, wrap_pi(e.yaw + (f32)side * PI * .5f), s.wave.number, true); if (!n) { m.drop_t = 1.f; return; }
    n->hp *= DROP_HP; n->hp_max *= DROP_HP; n->armor *= DROP_HP;                             // there is no end to them, so each one falls sooner
    EnemyHost& h = v.eh[enemy_index(s, *n)]; h = EnemyHost{}; h.last_pos = n->pos; n->door = (i8)nearest_way_in(s, n->pos, EnemyType::Paratrooper); s.wave.total++; v.spawns_made++; v.closest_spawn = std::min(v.closest_spawn, from_players(s, n->pos)); v.dropped++;
    e.rounds--; m.men = std::min(m.men - 1, (int)e.rounds); m.drop_t = m.men ? .5f : s.rng.range(13.f, 17.f) /* it takes twice as long to bring one down as it used to: the same number of men, not twice as many */ * (player_count(s) > 1 ? 1.f : 1.3f) * (1.f + std::max(0.f, s.wave.elapsed - 90.f) / 120.f);      // the longer it takes them, the fewer come: they get a chance to go out
}

void heli_tick(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    SimPriv& v = pv(s); const bool drops = drops_men(s); e.state_t += dt; e.flags |= EF_SEEN;
    look_around(s, e, m, dt); const AirSpot* a = m.spot >= 0 ? &v.air[(size_t)m.spot] : nullptr; const bool hole = a && a->skylight >= 0 && !drops; vec3 to = !a ? e.pos : hole ? a->pos - forward_of(e.yaw) * 2.9f /* its eye and its guns over the opening, not its middle */ : a->pos; const bool there = a && dist_xz(e.pos, to) < 3.2f && std::fabs(e.pos.y - a->pos.y) < 1.6f;
    const f32 nose = m.who >= 0 ? yaw_from_dir(m.known - e.pos) : yaw_from_dir(flat(pv(s).home - e.pos));
    if (there && !drops) { const f32 t = (f32)s.time * .55f + (f32)(e.id % 7); to += right_of(e.yaw) * ((hole ? .4f : 1.9f) * std::sin(t)) + vec3{0, .35f * std::sin(t * 1.7f), 0}; }      // it never hangs quite still, except with men on its ropes
    fly(s, e, m, to, drops ? wrap_pi(yaw_from_dir(flat(v.home - e.pos)) + .5f) : nose, dt); if (there && !m.arrived) { m.arrived = true; m.blind = std::min(m.blind, 4.f); }
    guns(s, e, m, there || (m.arrived && dist_xz(e.pos, to) < 9.f), dt); flag(e, EF_NOBODY, m.arrived && m.blind > 8.f);
    if (drops) { const bool still = a && dist_xz(e.pos, a->pos) < .5f && std::fabs(e.pos.y - a->pos.y) < .4f && length(m.vel) < .6f && std::fabs(m.turn) < .12f; if (still && !m.told) { m.told = true; m.drop_t = .8f; announce(s, Line::HeliDrops); } let_down(s, e, m, still, dt); }
}

// ---- the wreck: two boxes, the cabin and the tail. Everybody who looks for a way finds the floor under it so expensive that he walks around it ----
struct WreckBox { vec3 at; f32 wide, tall, deep; };
void wreck_boxes(const Enemy& e, WreckBox out[2]) { const vec3 f = forward_of(e.yaw); if (e.type == EnemyType::Tank) { out[0] = {e.pos + vec3{0, .76f, 0}, 1.62f, .76f, 3.3f}; out[1] = {e.pos + vec3{0, 1.95f, 0}, 1.05f, .45f, 1.5f}; return; }       // hull and turret
    out[0] = {e.pos + vec3{0, 1.05f, 0} + f * .55f, 1.1f, 1.05f, 2.6f}; out[1] = {e.pos + vec3{0, 1.1f, 0} - f * 4.6f, .32f, .55f, 2.5f}; }
void scar(Sim& s, const Enemy& e) {
    NavGrid& n = *s.nav; auto& scars = pv(s).scars; WreckBox box[2]; wreck_boxes(e, box); const vec3 f = forward_of(e.yaw), r = right_of(e.yaw); const int x0 = (int)std::floor((e.pos.x - n.origin.x) / n.cell), z0 = (int)std::floor((e.pos.z - n.origin.z) / n.cell), reach = (int)(8.f / n.cell);
    for (int z = std::max(0, z0 - reach); z <= std::min(n.h - 1, z0 + reach); z++) for (int x = std::max(0, x0 - reach); x <= std::min(n.w - 1, x0 + reach); x++) {
        const vec3 p = n.origin + vec3{((f32)x + .5f) * n.cell, 0, ((f32)z + .5f) * n.cell}; int most = 0; for (const WreckBox& b : box) { const vec3 d = p - b.at; const f32 out = std::max(std::fabs(dot(d, r)) - b.wide, std::fabs(dot(d, f)) - b.deep); most = std::max(most, out < .2f ? WRECK_DEEP : out < .65f ? WRECK_COST : 0); }
        const int c = s.map->card.tall() ? n.cell_at({p.x, e.pos.y + .3f, p.z}) : z * n.w + x; if (!most || c < 0) continue; const auto had = std::find_if(scars.begin(), scars.end(), [&](const Scar& q) { return q.cell == c; }); const int now = n.cost[(size_t)c], more = most == WRECK_DEEP ? WRECK_DEEP - now : had == scars.end() && now + WRECK_COST < 250 ? WRECK_COST : 0; if (more <= 0) continue;
        n.cost[(size_t)c] = (u8)(n.cost[(size_t)c] + more); if (had == scars.end()) scars.push_back({c, (u8)more}); else had->cost = (u8)(had->cost + more);
    }
}
// ---- shot down: it spins, sinks, and comes down in a part of the lot where nobody walks ----
void crash_place(Sim& s, const Enemy& e, MachineHost& m) {
    const SimPriv& v = pv(s); f32 best = 1e9f; m.crash = e.pos; if (falls_on(s) && s.map->find("air_crash").empty()) {      // the nearest place with nothing but air below it, and nothing in between
        for (const vec3 c : v.crash) { const vec3 way = flat(c - e.pos); const f32 far = length(way), k = far + (far > .1f && s.world.sphere_cast(e.pos + vec3{0, 1.2f, 0}, 2.2f, way / far, far, COL_BLOCKS_BULLETS).hit ? 40.f : 0.f); if (k < best) { best = k; m.crash = {c.x, e.pos.y, c.z}; } }
        return;
    }
    for (const vec3 c : v.crash) {
        const f32 far = dist_xz(c, e.pos), near = nearest_player(s, c); f32 k = std::fabs(far - 12.f) + (near < 9.f ? 60.f : 0.f) + (top_near(s, c, 3.f) > .9f ? 14.f : 0.f) /* not across a parked car when there is room beside it */; for (const Enemy& q : s.enemies) if (&q != &e && is_vehicle(q.type) && (q.state == EState::Dead || q.state == EState::Dying) && dist_xz(q.type == EnemyType::AttackHeli && q.state == EState::Dying ? v.mh[enemy_index(s, q)].crash : q.pos, c) < 11.f) k += 80.f;      /* nor on a wreck, nor where another one is about to fall */
        if (k < best) { best = k; m.crash = c; }
    }
}
// The roof under a machine that falls, 0 over open ground. What lies under most of it counts: the top of a lamp post is no roof.
static f32 roof_under(const Sim& s, vec3 p) {
    const f32 top = top_near(s, p, 1.f); if (top <= 3.2f) return 0; f32 h[5]; constexpr vec3 D[5] = {{0, 0, 0}, {1.6f, 0, 0}, {-1.6f, 0, 0}, {0, 0, 1.6f}, {0, 0, -1.6f}};
    for (int i = 0; i < 5; i++) { const RayHit r = s.world.ray(vec3{p.x, top + 1.f, p.z} + D[i], {0, -1, 0}, top - 2.f); h[i] = r.hit ? r.pos.y : 0.f; } std::sort(h, h + 5); return h[2];
}
// A map with nothing below it: it staggers away from the building, falls past every deck and is gone. What it had lies at the edge nearest to where it went down.
void falls_away(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    e.state_t += dt; const f32 t = e.state_t, top = top_near(s, e.pos, BODY_M + .8f), low = lost_height(s); const vec3 way = flat(m.crash - e.pos); const f32 far = length(way); const bool over_house = top > 0 && e.pos.y > top - 1.f && far > 1.f;
    e.yaw = wrap_pi(e.yaw + m.spin * std::min(5.f, 1.f + 1.5f * t) * dt); const vec3 want = far > .3f ? way / far * std::min(over_house ? 14.f : 9.f, far * 1.4f + 1.f) : vec3{}; m.vel = approach(m.vel, vec3{want.x, m.vel.y, want.z}, 8.f * dt);
    if (over_house) m.vel.y = damp(m.vel.y, clampf((top + 2.2f - e.pos.y) * 1.5f, -1.5f, 7.f), 4.f, dt); else if (t < 1.2f) m.vel.y = damp(m.vel.y, 1.7f * (1.f - t), 3.f, dt); else m.vel.y = std::max(-38.f, m.vel.y - 9.f * dt);
    const f32 before = e.pos.y; e.pos += m.vel * dt; e.vel = m.vel;
    if (before >= low && e.pos.y < low) { const vec3 at = e.pos; vec3 edge = at; if (thing_lands(s, edge, true)) { e.pos = edge; drop_loot(s, e, m.killer); e.pos = at; } }
    if (before >= low - 12.f && e.pos.y < low - 12.f) s.emit({Ev::Explosion, (i16)m.killer, -1, (u8)Boom::Wreck, e.pos, {}, BLASTS[(int)Boom::Wreck].radius});      // a flash deep below: nobody is there to be hurt, and nobody goes to look what that was
    if (e.pos.y < low - 60.f || t > 25.f) { const int i = enemy_index(s, e); e = Enemy{}; pv(s).eh[i] = EnemyHost{}; pv(s).mh[i] = MachineHost{}; }
}
void falling(Sim& s, Enemy& e, MachineHost& m, f32 dt) {
    if (falls_on(s) && s.map->find("air_crash").empty()) { falls_away(s, e, m, dt); return; }
    e.state_t += dt; const f32 t = e.state_t; const vec3 way = flat(m.crash - e.pos); const f32 far = length(way), top = top_near(s, e.pos, BODY_M), roof = roof_under(s, e.pos); const bool over_house = top > 3.2f;
    e.yaw = wrap_pi(e.yaw + m.spin * std::min(5.f, 1.f + 1.5f * t) * dt); const vec3 want = far > .3f ? way / far * std::min(over_house ? 13.f : 7.5f, far * 1.4f + 1.f) : vec3{}; m.vel = approach(m.vel, vec3{want.x, m.vel.y, want.z}, 7.f * dt);
    if (over_house && e.pos.y > top - 1.f) m.vel.y = damp(m.vel.y, clampf((top + 2.2f - e.pos.y) * 1.5f, -1.5f, 7.f), 4.f, dt); else if (t < 1.4f) m.vel.y = damp(m.vel.y, 1.7f * (1.f - t), 3.f, dt); else m.vel.y = std::max(-13.f, m.vel.y - 6.f * dt);      // it does not come through the roof
    e.pos += m.vel * dt; e.vel = m.vel; const f32 ground = roof > 3.2f ? roof : 0.f; const RayHit below = s.world.ray({e.pos.x, ground + 3.f, e.pos.z}, {0, -1, 0}, 6.f, COL_BLOCKS_MOVE); const f32 floor = s.nav && ground <= 0 ? std::min(below.hit ? below.pos.y : 0.f, s.nav->floor_y({e.pos.x, 0, e.pos.z})) : ground;
    if (e.pos.y > floor + .25f && t < 12.f) return;
    if (t >= 12.f) e.pos = m.crash;
    e.pos.y = floor; e.vel = m.vel = {}; e.state = EState::Dead; e.state_t = 0; const BlastDef& b = BLASTS[(int)Boom::Wreck]; sim_explode(s, e.pos + vec3{0, 1.2f, 0}, b.radius, b.damage, m.killer, (u8)Boom::Wreck); drop_loot(s, e, m.killer); if (s.nav && ground <= 0) scar(s, e);
}
}

// ---- for the other rule files ----
bool line_meets(vec3 from, vec3 dir, f32 gone, vec3 feet, f32 low, f32 tall, f32 wide) {
    const f32 across = std::sqrt(std::max(1e-6f, dir.x * dir.x + dir.z * dir.z)), t = across > .02f ? ((feet.x - from.x) * dir.x + (feet.z - from.z) * dir.z) / (across * across) : (from.y - feet.y) / std::max(.02f, -dir.y); if (t < 0 || t > gone + .1f) return false;
    const vec3 at = from + dir * t; if (dist_xz(at, feet) > wide) return false; const f32 steep = std::fabs(dir.y) / across * wide; return at.y > feet.y + low - steep && at.y < feet.y + tall + steep;
}
// The map says itself where a helicopter hangs (marker `air_spot`, its height is that of the skids) and where it falls (`air_crash`; where one can fall out of the map none is needed).
static void marked_air(Sim& s, const std::vector<const Marker*>& spots) {
    SimPriv& v = pv(s); const NavGrid& n = *s.nav; std::vector<vec3> rooms; for (int c = 0; c < n.cells(); c += 7) if (n.height[(size_t)c] != NavGrid::NO_FLOOR && n.clearance[(size_t)c] > 1) if (const vec3 p = n.middle(c); ((int)std::floor(p.x) + (int)std::floor(p.z)) % 5 == 0) rooms.push_back(p + vec3{0, 1.2f, 0});
    f32 most = 0; for (const Marker* k : spots) {
        AirSpot a; a.pos = k->pos; a.view = 0; a.marked = true; for (const vec3 q : rooms) a.view += dist(q, a.pos) < SEE_M && sim_sight(s, a.pos + vec3{0, .8f, 0}, q); most = std::max(most, a.view);
        // Can men come down here? Both ropes must end on a floor from which one gets to the players, whichever way it turns.
        for (int t = 0; t < 8 && a.men; t++) for (const f32 side : {-1.f, 1.f}) { const f32 yaw = (f32)t * TAU / 8.f; const vec3 rope = a.pos + right_of(yaw) * (ROPE_X * side) + forward_of(yaw) * ROPE_Z, to{rope.x, n.floor_y(rope), rope.z}; a.men &= to.y < a.pos.y - 3.f && n.walkable(to, .34f) && dist(n.nearest(to, .4f), to) < .3f; }
        v.air.push_back(a);
    }
    for (AirSpot& a : v.air) a.view = most > 0 ? a.view / most : 1.f;
    for (const Marker* k : s.map->find("air_crash")) v.crash.push_back(k->pos);
    if (!v.crash.empty() || !falls_on(s)) return;
    const Sky k = sky_of(s); std::vector<u8> solid((size_t)(k.w * k.h), 0); for (const Obb& b : s.world.statics) {      // free air all the way down, 7 m from everything
        const f32 c = std::fabs(std::cos(b.yaw)), q = std::fabs(std::sin(b.yaw)), rx = b.half.x * c + b.half.z * q + 7.f, rz = b.half.x * q + b.half.z * c + 7.f; if (!(b.flags & COL_BLOCKS_BULLETS) || b.center.y + b.half.y < lost_height(s)) continue;
        for (int z = std::max(0, (int)std::floor((b.center.z - rz - k.lo.z) / CELL)); z <= std::min(k.h - 1, (int)std::floor((b.center.z + rz - k.lo.z) / CELL)); z++) for (int x = std::max(0, (int)std::floor((b.center.x - rx - k.lo.x) / CELL)); x <= std::min(k.w - 1, (int)std::floor((b.center.x + rx - k.lo.x) / CELL)); x++) solid[(size_t)(z * k.w + x)] = 1;
    }
    for (int z = 0; z < k.h; z += 2) for (int x = 0; x < k.w; x += 2) if (!solid[(size_t)(z * k.w + x)]) v.crash.push_back(k.lo + vec3{((f32)x + .5f) * CELL, 0, ((f32)z + .5f) * CELL});
}
// A drone that comes from below flies along the `air_way` that begins near it, until there is a floor beside it: from there on its own brain finds the way.
void air_start(Sim& s, Enemy& e) {
    MachineHost& m = pv(s).mh[enemy_index(s, e)]; m = MachineHost{}; f32 best = 10.f; for (const AirWay& w : pv(s).air_ways) if (!w.at.empty()) if (const f32 d = dist(w.at[0], e.pos); d < best) { best = d; m.way = w.at; }
    while (!m.way.empty() && m.step + 1 < (int)m.way.size() && dist(m.way[(size_t)m.step + 1], e.pos) < dist(m.way[(size_t)m.step], e.pos)) m.step++;
}
bool air_in(Sim& s, Enemy& e, f32 dt) {
    MachineHost& m = pv(s).mh[enemy_index(s, e)]; if (m.step >= (int)m.way.size() || !e.hostile()) return false;
    const vec3 to = m.way[(size_t)m.step], way = to - e.pos; const f32 far = length(way), speed = edef(e.type).speed_run;
    if (far < .9f) { m.step++; if (s.nav) if (const vec3 q = s.nav->nearest(to, .4f); dist_xz(q, to) < 8.f && q.y < to.y && q.y > to.y - 4.f) m.step = (int)m.way.size(); return m.step < (int)m.way.size(); }
    const vec3 want = way * (std::min(speed, far * 2.2f) / far); e.vel = damp(e.vel, want, 3.4f, dt); vec3 at = e.pos + e.vel * dt; if (const f32 l = length(e.vel); l > .01f) if (const RayHit h = s.world.sphere_cast(e.pos + vec3{0, .15f, 0}, .28f, e.vel / l, l * dt + .05f, COL_BLOCKS_MOVE); h.hit) { const f32 in = dot(e.vel, h.normal); if (in < 0) e.vel -= h.normal * (in * 1.3f); const vec3 round = cross(h.normal, vec3{0, 1, 0}); if (length2(round) > .1f) e.vel += normalize(round) * (speed * 3.f * dt); at = e.pos + e.vel * dt; }      // around whatever hangs there
    e.pos = at; if (length2(flat(way)) > .04f) e.yaw = wrap_pi(e.yaw + clampf(wrap_pi(yaw_from_dir(flat(way)) - e.yaw), -4.f * dt, 4.f * dt)); e.aim_yaw = e.yaw; e.aim_pitch = -.25f; if (e.state != EState::Move) { e.state = EState::Move; e.state_t = 0; } return true;
}
int vehicles_left(const Sim& s) { int n = 0; for (const Enemy& e : s.enemies) n += e.hostile() && is_vehicle(e.type); return n; }
void vehicles_init(Sim& s) {
    SimPriv& v = pv(s); v.air.clear(); v.air_ways.clear(); v.crash.clear(); v.air_top.clear(); v.scars.clear(); if (!s.map->bounds.valid() || !s.nav) return;
    { std::vector<const Marker*> all = s.map->find("air_way"); std::sort(all.begin(), all.end(), [](const Marker* a, const Marker* b) { return a->name != b->name ? a->name < b->name : a->a < b->a; }); for (const Marker* k : all) { if (v.air_ways.empty() || v.air_ways.back().name != k->name) v.air_ways.push_back({k->name, {}}); v.air_ways.back().at.push_back(k->pos); } }
    const Sky k = sky_of(s); v.air_top.assign((size_t)(k.w * k.h), 0.f); vec3 at; f32 yaw; player_spawn_point(s, 0, at, yaw); v.home = at;
    for (const Obb& b : s.world.statics) {
        const f32 top = b.center.y + b.half.y; if (!(b.flags & COL_BLOCKS_BULLETS) || top < 1.f) continue;
        const f32 c = std::fabs(std::cos(b.yaw)), n = std::fabs(std::sin(b.yaw)), rx = b.half.x * c + b.half.z * n, rz = b.half.x * n + b.half.z * c; const int x0 = std::max(0, (int)std::floor((b.center.x - rx - k.lo.x) / CELL)), x1 = std::min(k.w - 1, (int)std::floor((b.center.x + rx - k.lo.x) / CELL)), z0 = std::max(0, (int)std::floor((b.center.z - rz - k.lo.z) / CELL)), z1 = std::min(k.h - 1, (int)std::floor((b.center.z + rz - k.lo.z) / CELL));
        for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) { f32& t = v.air_top[(size_t)(z * k.w + x)]; t = std::max(t, top); }
    }
    if (const std::vector<const Marker*> spots = s.map->find("air_spot"); !spots.empty()) { marked_air(s, spots); tank_init(s); return; }
    // Over every skylight, and over the free ground outside
    std::map<int, std::pair<vec3, int>> holes; for (const SpawnPoint& q : v.spawns) if (q.kind == 3) { auto& h = holes[q.skylight]; h.first += q.pos + vec3{0, q.height, 0}; h.second++; }
    for (const auto& [n, h] : holes) { const vec3 c = h.first / (f32)h.second; v.air.push_back({{c.x, std::max(c.y, top_near(s, c, BODY_M)) + ROOF_Y, c.z}, n}); }
    const aabb b = s.map->bounds; std::vector<vec3> lot; for (f32 z = b.lo.z + 6.f; z < b.hi.z - 5.f; z += 4.f) for (f32 x = b.lo.x + 6.f; x < b.hi.x - 5.f; x += 4.f) if (const vec3 p{x, 0, z}; outdoors(s, p) && s.nav->walkable({x, s.nav->floor_y(p), z}, .5f)) lot.push_back({x, s.nav->floor_y(p), z});
    std::vector<vec3> walked; for (int d = 0; d < s.door_count; d++) if (const NavGrid::Flow* f = sim_door_flow(s, d)) for (const SpawnPoint& q : v.spawns) if (q.kind == 0) { vec3 p = q.pos; for (int i = 0; i < 160 && outdoors(s, p); i++) { const vec3 dir = s.nav->flow_dir(*f, p); if (length2(dir) < .01f) break; p += dir * 1.5f; walked.push_back(p); } }
    int nth = 0; for (const vec3 p : lot) {
        if (air_free(s, p + vec3{0, LOW_Y, 0}) && nth++ % 2 == 0) v.air.push_back({p + vec3{0, LOW_Y, 0}, -1});
        if (top_near(s, p, 3.f) > 3.f) continue;
        int busy = 0; for (const vec3 q : walked) busy += dist_xz(p, q) < 3.6f; if (busy <= 2) v.crash.push_back(p);
    }
    if (v.crash.empty()) v.crash = lot;
    // From where does one look into the store? There it waits when it finds nobody.
    std::vector<vec3> rooms; for (f32 z = b.lo.z + 4.f; z < b.hi.z; z += 7.f) for (f32 x = b.lo.x + 4.f; x < b.hi.x; x += 7.f) if (const vec3 p{x, 0, z}; !outdoors(s, p) && s.map->zone_at(p) != Zone::Outside && s.nav->walkable({x, s.nav->floor_y(p), z}, .4f)) rooms.push_back({x, s.nav->floor_y(p) + 1.2f, z});
    bool ground = false; for (const AirSpot& a : v.air) ground |= a.skylight < 0;
    f32 most = 0; for (AirSpot& a : v.air) { a.view = 0; if (a.skylight < 0 || !ground) for (const vec3 q : rooms) a.view += dist(q, a.pos) < SEE_M && sim_sight(s, a.pos + vec3{0, .8f, 0}, q); most = std::max(most, a.view); }
    for (AirSpot& a : v.air) a.view = most > 0 ? a.view / most : 1.f;
    tank_init(s);
}
Enemy* vehicle_enter(Sim& s, EnemyType t, f32 share) {
    SimPriv& v = pv(s); if (t == EnemyType::Tank) return tank_enter(s, share); if (t != EnemyType::AttackHeli || v.air.empty()) return nullptr;
    const aabb b = s.map->bounds; const vec3 from{b.center().x + s.rng.range(-.5f, .5f) * (b.hi.x - b.lo.x) * .7f, 24.f, b.hi.z + (f32)BACK}; Enemy* e = ai_spawn(s, t, from, 0, s.wave.number); if (!e) return nullptr;
    const EnemyDef& d = edef(t); const int players = std::max(1, player_count(s)); e->hp = e->hp_max = std::round(d.hp * share * (1.f + .55f * (f32)(players - 1)) * std::max(1.f, enemy_hp_scale(t, s.wave.number, 1)) * (t == EnemyType::AttackHeli ? (players == 1 ? .6f : 1.f) * (drops_men(s) ? .7f : 1.f) /* those that bring men come in pairs */ : 1.f) /* alone nobody covers him while he reloads */); e->armor = 0; e->pos = from; e->yaw = e->aim_yaw = 0; e->state = EState::Move; e->flags |= EF_SEEN; e->rounds = drops_men(s) ? (u16)(10 + 8 * players) : 0;      // so many men sit in it. There has to be an end, or it would be a machine for money
    const int i = enemy_index(s, *e); v.eh[i] = EnemyHost{}; v.eh[i].last_pos = from; v.mh[i] = MachineHost{}; v.mh[i].known = v.home; v.mh[i].spin = s.rng.chance(.5f) ? 1.f : -1.f; v.mh[i].vel = {0, 0, -d.speed_run}; if (vehicles_left(s) == 1) announce(s, Line::HeliAttack); return e;
}
void vehicles_tick(Sim& s, f32 dt) { ship_tick(s); for (int i = 0; i < MAX_ENEMIES; i++) if (Enemy& e = s.enemies[i]; e.hostile() && e.type == EnemyType::AttackHeli) heli_tick(s, e, pv(s).mh[i], dt); else if (e.hostile() && e.type == EnemyType::Tank) tank_tick(s, e, pv(s).mh[i], dt); else if (e.type == EnemyType::Sentry && e.alive()) sentry_tick(s, e, dt); }
void vehicle_down(Sim& s, Enemy& e, int pid) {
    SimPriv& v = pv(s); MachineHost& m = v.mh[enemy_index(s, e)]; if (e.type == EnemyType::Tank) { tank_down(s, e, m, pid); return; } m.killer = (i8)pid; m.vel = e.vel; e.hp = 0; e.state = EState::Dying; e.state_t = 0; crash_place(s, e, m);
    for (Enemy& q : s.enemies) if (q.hostile() && q.state == EState::Rappel && q.rope_y > .6f && dist_xz(q.pos, e.pos) < 2.6f) hurt_enemy(s, q, 1e5f, HIT_BODY, enemy_center(q), {0, -1, 0}, pid, WeaponId::None, Hurt::Fall, false);       // whoever hung on its ropes falls with it
    s.emit({Ev::VehicleDown, (i16)e.id, (i16)e.type, (u32)std::max(0, pid), e.pos}); announce(s, Line::HeliDown);
}
void vehicle_hurt(Sim& s, Enemy& e, int pid) { MachineHost& m = pv(s).mh[enemy_index(s, e)]; if (pid < 0 || pid >= SIM_PLAYERS || m.sees || !s.players[pid].can_fight()) return; m.who = pid; m.known = s.players[pid].body.pos + vec3{0, 1.f, 0}; }      // it turns to whoever shoots at it
// Wrecks of earlier waves go one by one, when nobody has had them in view for a moment: a thing that vanishes under one's eyes looks like a mistake.
static bool in_view(const Sim& s, const Enemy& e) {
    for (const Player& p : s.players) {
        if (!p.active || !p.alive()) continue;
        const vec3 eye = p.eye_pos(); for (const f32 along : {-5.f, -1.f, 2.4f}) for (const f32 up : {.8f, 2.4f}) {
            const vec3 at = e.pos + forward_of(e.yaw) * along + vec3{0, up, 0}, way = at - eye; const f32 far = length(way); if (far < 7.f || (far < 140.f && dot(flat(way), forward_of(p.yaw)) > .30f * far && sim_sight(s, eye, at))) return true; }
    }
    return false;
}
static void heal(Sim& s) { SimPriv& v = pv(s); if (s.nav) for (const Scar& c : v.scars) s.nav->cost[(size_t)c.cell] = (u8)(s.nav->cost[(size_t)c.cell] - c.cost); v.scars.clear(); }
static void wreck_goes(Sim& s, Enemy& e) {
    SimPriv& v = pv(s); const int i = enemy_index(s, e); heal(s); e = Enemy{}; v.eh[i] = EnemyHost{}; v.mh[i] = MachineHost{}; if (s.nav) for (const Enemy& q : s.enemies) if (is_vehicle(q.type) && q.state == EState::Dead && q.pos.y < .5f) scar(s, q);
}
void vehicles_age(Sim& s) { for (const Enemy& e : s.enemies) if (is_vehicle(e.type) && e.state == EState::Dead) { MachineHost& m = pv(s).mh[enemy_index(s, e)]; m.old = true; m.unseen = 0; m.look = 0; } }
bool vehicle_upkeep(Sim& s, Enemy& e, f32 dt) { if (!is_vehicle(e.type)) return false; if (e.type == EnemyType::Tank && e.state == EState::Dying) { if (tank_burns(s, e, pv(s).mh[enemy_index(s, e)], dt) && s.nav) scar(s, e); } else if (e.state == EState::Dying) falling(s, e, pv(s).mh[enemy_index(s, e)], dt); else if (e.state == EState::Dead) {
        e.state_t += dt; MachineHost& m = pv(s).mh[enemy_index(s, e)]; if (m.old && (m.unseen += dt) > .25f * (f32)(m.look + 1)) { m.look++; if (in_view(s, e)) { m.unseen = 0; m.look = 0; } else if (m.unseen > 1.4f) { wreck_goes(s, e); return true; } }
    }
    return e.state == EState::Dying || e.state == EState::Dead; }
void vehicles_clear(Sim& s) { heal(s); for (Enemy& e : s.enemies) if (is_vehicle(e.type) && e.state == EState::Dead) e = Enemy{}; }
// A wreck is as solid as a wall, on every machine, and so is a tank that still drives, but only for whoever walks: bullets shall meet its hull and its grill, not a box. If somebody stood where it came down, it lets him out first.
void wrecks_to_world(Sim& s) {
    ship_to_world(s);
    for (const Enemy& e : s.enemies) if (is_vehicle(e.type) && (e.state == EState::Dead || (e.type == EnemyType::Tank && e.active()))) {
        const bool dead = e.state == EState::Dead;
        const vec3 f = forward_of(e.yaw); WreckBox size[2]; wreck_boxes(e, size); Obb box[2]; for (int k = 0; k < 2; k++) { box[k].center = size[k].at; box[k].half = {size[k].wide, size[k].tall, size[k].deep}; } const u32 i = (u32)enemy_index(s, e);
        for (int k = 0; k < 2; k++) {
            Obb& b = box[k]; b.yaw = e.yaw; b.surface = Surface::Metal; if (!dead) b.flags = COL_BLOCKS_MOVE; b.user = 3000u + i * 2u + (u32)k; auto inside = [&](vec3 p, f32 r) { const vec3 d = p - b.center; r -= .03f; return std::fabs(dot(d, right_of(b.yaw))) < b.half.x + r && std::fabs(dot(d, f)) < b.half.z + r; };      // whoever only leans against it stays outside
            bool someone = false; for (const Player& p : s.players) someone |= p.alive() && inside(p.body.pos, p.body.radius); for (const Enemy& q : s.enemies) someone |= q.alive() && !is_vehicle(q.type) && inside(q.pos, edef(q.type).radius);
            if (!someone) s.world.dynamics.push_back(b);
        }
    }
}
// Right on every machine: it only reads what is replicated.
Objective sim_objective(const Sim& s) {
    Objective o; if (s.wave.phase != Phase::Fight) return o;
    int helis = 0, tanks = 0, full = 0, lost = 0;
    for (const Enemy& e : s.enemies) if (e.hostile() && is_vehicle(e.type)) {
        helis += e.type == EnemyType::AttackHeli; full += e.type == EnemyType::AttackHeli && e.rounds > 0; tanks += e.type == EnemyType::Tank; lost += e.type == EnemyType::AttackHeli && (e.flags & EF_NOBODY); o.left++;
        if (o.count < (int)std::size(o.at)) o.at[o.count++] = {e.id, e.type, e.pos, sat(e.hp / std::max(1.f, e.hp_max))};
    }
    o.text = helis > 1 ? "Shoot down the helicopters" : helis ? "Shoot down the helicopter" : tanks ? "Destroy the tank in the parking lot" : nullptr;
    if (tanks && !helis) o.why = "Explosives, or shoot the grill at its back";
    if (full) o.why = full > 1 ? "Men keep coming until both are down" : helis > 1 ? "One of them still brings men" : "Men keep coming until it is down";
    else if (helis && lost == helis) { o.why = "Go out to the parking lot"; o.go = true; }      // from inside they would look for it for ever
    return o;
}
} // namespace bf
