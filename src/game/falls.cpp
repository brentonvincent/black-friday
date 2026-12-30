// Black Friday - falling out of the map. Who is lost, what it costs, where he comes back, what happens to things, and how enemies are pushed over an edge or keep away from it.
// In the store there is no depth: falls_on() is false there, nothing is stored and nobody asks for a random number.
#include "game/falls.h"
#include "game/ai.h"
namespace bf {
constexpr f32 NO_DEPTH = -1e9f, SAFE_EVERY = .25f, SAFE_EDGE = 1.f, SAFE_APART = 2.5f, SAFE_FREE = 6.f, BY_S = 5.f, OUT_OF_SIGHT = 45.f;      // a safe spot: so far from a drop, so far from the one before, no enemy so close when he comes back. BY_S: so long a hit counts for whoever made it
constexpr f32 BODY_SLIP = 9.f, LIFT = .28f, MOST_SHOVE = 9.f, STUMBLE_M = 1.1f;      // BODY_SLIP: m/s2, how fast a dead body comes to rest (the living: walk() in ai_move.cpp). LIFT: part of a hard push that goes up
struct FallHost {
    struct Man { bool known = false; u8 spawn = 0; f32 gone_t = 0, note_t = 0; int safes = 0; vec3 safe[4]; f32 yaw[4] = {}; } man[SIM_PLAYERS];      // the newest safe spot comes first
    struct Foe { u16 id = 0; f32 from = 0; vec3 floor; i8 by = -1; f64 hit_at = -99, loose = -99, push_at = -99; vec3 push; bool dead = false; f32 slip = 0, throws = 0; CharBody body; } foe[MAX_ENEMIES];      // from: height of the last floor he stood on, floor: that place. body: of a dead one, which may slide and fall, slip: how fast it comes to rest, throws: so far the last hit can throw a dying man
};
namespace {
// Maps without the two heights in their card are like the store.
f32 low(const Sim& s) { const f32 y = s.map ? s.map->card.lost_y : NO_DEPTH; return y > -900.f && y < 0.f ? y : NO_DEPTH; }
f32 most(const Sim& s) { const f32 m = s.map ? s.map->card.fall_most : 0.f; return m > 0 && m < 900.f ? m : 0.f; }
// How far it is to the nearest open edge (3.2 m at most) and which way leads away from it.
f32 edge_of(const NavGrid& n, vec3 p) { return n.edge(p); }
vec3 inward_of(const NavGrid& n, vec3 p) { return n.inward(p); }
FallHost& host_of(Sim& s) { auto& p = pv(s).falls; if (!p) p = std::make_shared<FallHost>(); return *p; }
FallHost::Foe& foe_of(Sim& s, const Enemy& e) { FallHost::Foe& q = host_of(s).foe[enemy_index(s, e)]; if (q.id != e.id) { q = {}; q.id = e.id; q.from = e.pos.y; q.floor = e.pos; } return q; }
bool giant(EnemyType t) { return t == EnemyType::Heavy || t == EnemyType::Juggernaut; }
bool on_foot(const Enemy& e) { return !is_vehicle(e.type) && e.type != EnemyType::Sentry && e.type != EnemyType::Drone; }
// The floor here, up to a meter lower: the next steps of a stair are no drop. Between two steel steps there is a slit of two centimeters, so one look is not enough to say that there is nothing.
bool floor_at(const Sim& s, vec3 p, f32 y, f32* top = nullptr) {
    constexpr f32 O[4][2] = {{0, 0}, {.07f, .07f}, {-.07f, .07f}, {.02f, -.09f}};
    for (const auto& o : O) if (const RayHit h = s.world.ray({p.x + o[0], y + .5f, p.z + o[1]}, {0, -1, 0}, 1.55f, COL_BLOCKS_MOVE); h.hit) { if (top) *top = h.pos.y; return true; }
    return false;
}
}

bool falls_on(const Sim& s) { return low(s) > NO_DEPTH || most(s) > 0; }
f32 lost_height(const Sim& s) { const f32 y = low(s); return y > NO_DEPTH || !s.map || most(s) <= 0 ? y : s.map->bounds.lo.y - 12.f; }
bool lost(const Sim& s, vec3 feet, f32 fallen) { const f32 m = most(s); return (m > 0 && fallen > m) || (falls_on(s) && feet.y < lost_height(s)); }
f32 fall_gone(const Sim& s, int pid) {
    if (pid < 0 || pid >= SIM_PLAYERS || !s.priv || !falls_on(s) || !s.players[pid].active) return 0;
    if (const f32 own = pv(s).local[pid].lost_t; own > 0) return own;
    if (pv(s).falls) return pv(s).falls->man[pid].gone_t;
    return lost(s, s.players[pid].body.pos, 0) ? TICK : 0.f;
}

f32 drop_ahead(const Sim& s, vec3 feet, vec3 dir, f32 far) {
    dir = flat(dir); if (length2(dir) < 1e-4f) return far;
    dir = normalize(dir); const vec3 from = feet + vec3{0, .55f, 0}; const RayHit wall = s.world.ray(from, dir, far, COL_BLOCKS_MOVE); const f32 free = wall.hit ? wall.t : far; f32 y = feet.y;
    for (f32 d = .2f; d < free; d += .2f) { if (!floor_at(s, feet + dir * d, y, &y)) return d; }
    return far;
}

// ---- things ----
bool thing_lands(const Sim& s, vec3& pos, bool money) {
    const RayHit h = s.world.ray(pos + vec3{0, .4f, 0}, {0, -1, 0}, 60.f, COL_BLOCKS_MOVE); if (h.hit && h.pos.y > lost_height(s)) { pos.y = h.pos.y; if (money && s.nav) if (const vec3 g = s.nav->nearest(pos, .4f); dist_xz(g, pos) > 1.f || std::fabs(g.y - pos.y) > 1.2f) pos = g; return true; }      // money never lies where nobody can get it
    if (!s.nav) return false;
    const vec3 q = s.nav->nearest(pos, .4f); if (dist_xz(q, pos) < 1.f && std::fabs(q.y - pos.y) < 1.2f) { pos = q; return true; }      // let go right at an edge: it stays there
    if (!money) return false;
    pos = s.nav->nearest(q + inward_of(*s.nav, q), .4f); return true;
}

vec3 rope_foot(const Sim& s, vec3 from) {
    if (!s.nav) return from;
    const NavGrid& n = *s.nav; auto good = [&](vec3 p, vec3& out) { const RayHit h = s.world.ray({p.x, from.y, p.z}, {0, -1, 0}, 60.f, COL_BLOCKS_MOVE); if (!h.hit || h.pos.y < lost_height(s)) return false; const vec3 q = n.nearest(h.pos, .4f); out = q; return dist_xz(q, h.pos) < .3f && std::fabs(q.y - h.pos.y) < .3f && edge_of(n, q) >= .8f; };
    vec3 at; if (good(from, at)) return at;
    for (int r = 1; r <= 40; r++) { const int m = std::min(48, 8 + r * 3); for (int k = 0; k < m; k++) if (good(from + forward_of((f32)k * TAU / (f32)m) * (f32)r, at)) return at; }      // nothing but air, a roof or the top of a box under it: the nearest place that one can come down to from up there and walk away from
    return n.nearest(from, .4f);
}

// ---- pushing ----
bool shoved(Sim& s, Enemy& e) {
    const auto& p = pv(s).falls; if (!p) return false; FallHost::Foe& q = p->foe[enemy_index(s, e)]; if (q.id != e.id || s.time > q.loose + .25) return false;
    if (floor_at(s, e.pos, e.pos.y)) return s.time < q.loose;
    const vec3 dir = normalize(flat(q.push)); if (const f32 v = dot(e.vel, dir); v < 1.6f) e.vel += dir * (1.6f - v);
    q.loose = std::max(q.loose, s.time + .1); return true;
}
void shove_enemy(Sim& s, Enemy& e, vec3 push, int by) {
    if (!s.host || !falls_on(s) || !e.alive() || !on_foot(e) || e.rope_y > 0 || e.state == EState::Booting || !finite(push)) return;
    const f32 v = std::min(length(flat(push)), MOST_SHOVE) * (giant(e.type) ? 1.f / 3.f : 1.f); if (v < .3f) return;
    FallHost::Foe& q = foe_of(s, e); if (by >= 0) { q.by = (i8)by; q.hit_at = s.time; }
    const vec3 dir = normalize(flat(push)); if (const f32 have = dot(e.vel, dir); have < v) e.vel += dir * (v - have);
    if (v > 3.5f) e.vel.y = std::max(e.vel.y, v * LIFT);
    q.loose = s.time + SHOVE_FREE_S; q.push = e.vel; q.push_at = s.time;
    if (v > 2.4f && e.team == TEAM_LIQUIDATORS && e.state != EState::Stagger && e.state != EState::Fallen && e.state != EState::Knocked && !lame(e)) { e.state = EState::Stagger; e.state_t = -.2f; }      // he needs a moment to find his feet
}
// A hit right at an open edge: he takes a step back, and when there is no floor for it, over he goes.
static void stumble(Sim& s, Enemy& e, vec3 dir, f32 v, int pid) {
    if (!s.nav || s.nav->edge(e.pos) > STUMBLE_M) return;
    const vec3 out = s.nav->inward(e.pos) * -1.f; dir = flat(dir); if (length2(out) < .5f || length2(dir) < 1e-4f) return;
    dir = normalize(dir); if (dot(dir, out) > .35f) shove_enemy(s, e, normalize(dir + out) * v, pid);
}
void falls_hit(Sim& s, Enemy& e, vec3 dir, int pid, WeaponId weapon, u8 kind) {
    if (!falls_on(s) || kind == (u8)Hurt::Fall || pid < 0 || pid >= SIM_PLAYERS) return;
    FallHost::Foe& q = foe_of(s, e); q.by = (i8)pid; q.hit_at = s.time; const Player& p = s.players[pid]; q.throws = weapon < WeaponId::COUNT && wdef(weapon).damage * (f32)std::max(1, (int)wdef(weapon).pellets) > 90.f ? STUMBLE_M + .6f : STUMBLE_M;
    if (kind == (u8)Hurt::Melee) shove_enemy(s, e, normalize(flat(dir)) * (shield_up(p) ? 4.f : 2.5f), pid);
    else if (kind == (u8)Hurt::Bullet && weapon < WeaponId::COUNT && wdef(weapon).pellets > 1 && dist(p.body.pos, e.pos) < 4.f) shove_enemy(s, e, normalize(flat(dir)) * 3.f, pid);
    else if (weapon < WeaponId::COUNT && (kind == (u8)Hurt::Bullet || kind == (u8)Hurt::Bolt)) stumble(s, e, dir, clampf(2.f + wdef(weapon).damage * .012f, 2.2f, 3.2f), pid);
}

// ---- edges ----
// Neither their own steps nor their comrades bring them closer to an open edge than that: such a step goes along it instead, at a corner along both sides. Who stands closer (somebody has pushed him) goes back a bit while he walks on.
void keep_off_edges(const Sim& s, vec3 pos, vec3& vel, f32 dt) {
    if (!s.nav) return;
    const NavGrid& n = *s.nav; const f32 far = n.edge(pos); if (far > EDGE_KEEP + 1.2f) return;
    vec3 v = flat(vel); for (int i = 0; i < 2; i++) { const vec3 to = pos + v * dt; const f32 next = n.edge(to); if (next >= EDGE_KEEP || next >= far + 1e-4f) break; const vec3 out = n.inward(to) * -1.f; const f32 k = dot(v, out); if (k <= 0) break; v -= out * k; }
    if (far < EDGE_KEEP - .01f) v += n.inward(pos) * std::min(1.2f, (EDGE_KEEP - far) * 8.f);
    vel.x = v.x; vel.z = v.z;
}

// ---- the host's share of a fall ----
static bool good_place(const Sim& s, const Player& p) {      // fixed floor that belongs to the rest of the map, a meter from every drop, room to stand
    if (!p.body.grounded || p.body.ground_user || !s.nav) return false;
    const vec3 q = s.nav->nearest(p.body.pos, .36f); return dist_xz(q, p.body.pos) < .05f && std::fabs(q.y - p.body.pos.y) < .25f && edge_of(*s.nav, p.body.pos) >= SAFE_EDGE;
}
static bool safe_place(Sim& s, const FallHost::Man& m, int pid, vec3& pos, f32& yaw) {
    int best = -1; f32 most = -1; for (int i = 0; i < m.safes; i++) {
        if (!char_fits(s.world, m.safe[i] + vec3{0, .02f, 0}, s.players[pid].body.radius, H_STAND)) continue;      // something stands there by now
        f32 d = 1e9f; for (const Enemy& e : s.enemies) if (e.hostile()) d = std::min(d, dist(e.pos, m.safe[i])); if (d > SAFE_FREE) { best = i; break; } if (d > most) { most = d; best = i; } }
    if (best < 0) return player_spawn_point(s, pid, pos, yaw);
    pos = m.safe[best]; yaw = m.yaw[best]; return true;
}
static void man_tick(Sim& s, FallHost::Man& m, int pid, f32 dt) {
    Player& p = s.players[pid]; if (!p.active) { m = {}; return; }
    if (!m.known || m.spawn != p.spawn_seq) { m = {}; m.known = true; m.spawn = p.spawn_seq; }      // the rules have put him somewhere
    if (p.stance == Stance::Dead) { m.gone_t = 0; return; }
    if (m.gone_t <= 0 && !lost(s, p.body.pos, 0)) {
        if ((m.note_t -= dt) > 0) return;
        m.note_t = SAFE_EVERY; if (!good_place(s, p) || (m.safes && dist(m.safe[0], p.body.pos) < SAFE_APART)) return;
        for (int i = 3; i > 0; i--) { m.safe[i] = m.safe[i - 1]; m.yaw[i] = m.yaw[i - 1]; } m.safe[0] = p.body.pos; m.yaw[0] = p.yaw; m.safes = std::min(m.safes + 1, 4); return;
    }
    if (m.gone_t <= 0) { cart_release(s, pid); pv(s).ph[pid].use_target = -1; }
    m.gone_t += dt; p.spawn_protect = std::max(p.spawn_protect, .2f); if (m.gone_t < FALL_BACK_S) return;
    vec3 at; f32 yaw; safe_place(s, m, pid, at, yaw); place_player(s, pid, at, yaw); m.spawn = p.spawn_seq; m.gone_t = 0; m.note_t = SAFE_EVERY; player_sync_life(p);
    if (p.bleed > 0 || s.wave.over || s.wave.phase == Phase::Lobby) return;      // he lay on the floor when he fell, and there he lies again
    SimEvent e{Ev::PlayerHurt, (i16)pid, -1}; e.pos = at; e.dir = {0, -1, 0}; e.f = FALL_COSTS; s.emit(e); p.since_hurt = 0;
    if (p.health > FALL_COSTS) p.health -= FALL_COSTS; else if (s.wave.phase == Phase::Fight) player_down(s, pid); else p.health = std::min(p.health, 5.f);      // in a break nobody goes down
}
// Whoever fell out of the map is dead, for whoever hit him last. His money lies at the edge he fell from, whatever else he had is gone.
static void enemy_lost(Sim& s, Enemy& e, FallHost::Foe& q) {
    const int by = s.time - q.hit_at < BY_S ? q.by : -1; const vec3 fell = e.pos, vel = e.vel; vec3 edge = q.floor; thing_lands(s, edge, true); if (s.nav) edge = s.nav->nearest(edge + inward_of(*s.nav, edge), .4f);
    u16 had[MAX_PICKUPS]; for (int i = 0; i < MAX_PICKUPS; i++) had[i] = s.pickups[i].kind == PickupKind::None ? (u16)0 : s.pickups[i].id;
    e.pos = edge; hurt_enemy(s, e, 1e6f, HIT_BODY, edge, {0, -1, 0}, by, WeaponId::None, Hurt::Fall, true); e.pos = fell; if (e.alive()) { e.hp = 0; e.state = EState::Dying; e.state_t = 0; }
    for (int i = 0; i < MAX_PICKUPS; i++) if (Pickup& k = s.pickups[i]; k.kind != PickupKind::None && k.kind != PickupKind::Cash && k.id != had[i]) k = Pickup{};
    q.dead = true; q.body = CharBody{}; q.body.radius = .25f; q.body.height = .5f; q.body.step = .1f; q.body.pos = fell; q.body.vel = vel;
}
void falls_tick(Sim& s, f32 dt) {
    if (!s.host || !falls_on(s)) return;
    FallHost& f = host_of(s); for (int i = 0; i < SIM_PLAYERS; i++) man_tick(s, f.man[i], i, dt);
    for (int i = 0; i < MAX_ENEMIES; i++) {
        Enemy& e = s.enemies[i]; if (!e.active() || !on_foot(e)) continue;
        FallHost::Foe& q = foe_of(s, e); const bool stands = s.ai && s.ai->minds[i].id == e.id && s.ai->minds[i].body.grounded;
        if (!e.alive() || e.state == EState::Knocked) { if (!q.dead && !stands && s.time - q.push_at > .25) { q.push = e.vel; q.push_at = s.time; } if (e.alive() && lost(s, e.pos, 0)) { e.hp = 0; e.state = EState::Dying; e.state_t = 0; } continue; }      // shot while he fell: he keeps falling. A robot dog that lies down there cannot be put back on its feet
        q.dead = false; if (lost(s, e.pos, q.from - e.pos.y)) { enemy_lost(s, e, q); continue; }
        if (stands || e.state == EState::Rappel) { q.from = e.pos.y; q.floor = e.pos; }
    }
}
// The dead do not hang in the air on a map with a depth: what threw them down carries them on, over the edge too.
bool falls_corpse(Sim& s, Enemy& e, f32 dt) {
    if (!falls_on(s) || is_vehicle(e.type) || e.type == EnemyType::Sentry) return false;
    FallHost::Foe& q = foe_of(s, e); if (!q.dead || dist(q.body.pos, e.pos) > .6f) {
        q.dead = true; CharBody& b = q.body; b = CharBody{}; b.radius = .25f; b.height = e.type == EnemyType::Drone ? .3f : .5f; b.step = .1f; b.pos = e.pos + vec3{0, e.rope_y, 0}; e.rope_y = 0; b.vel = s.time - q.push_at < .25 ? q.push : e.type == EnemyType::Drone ? vec3{} : flat(e.vel);
        q.slip = BODY_SLIP; if (on_foot(e) && s.nav) if (const f32 far = s.nav->edge(e.pos); far < std::max(q.throws, STUMBLE_M)) {      // who dies right at an open edge falls over it: always when the shot threw him that way or when he stood with his heels over it, every other one otherwise
            const vec3 out = s.nav->inward(e.pos) * -1.f; const f32 v = dot(b.vel, out); if (v > .5f || dot(flat(e.hit_dir), out) > .35f || far < .7f || (e.id % 2 && far < STUMBLE_M)) { q.slip = 4.f; b.vel += out * std::max(0.f, std::sqrt(2.f * q.slip * (far + .45f)) - v); }
        }
        b.grounded = e.type != EnemyType::Drone && b.vel.y <= .1f && floor_at(s, b.pos, b.pos.y);
    }
    CharBody& b = q.body; const bool drone = e.type == EnemyType::Drone, was = b.grounded; vec3 v = flat(b.vel); const f32 speed = length(v);
    if (b.grounded && speed < .05f && s.world.dynamics.empty()) { b.vel = {}; return true; }
    if (b.grounded) { v = approach(v, {}, q.slip * dt); b.vel = {v.x, 0, v.z}; } else b.vel.y = std::max(b.vel.y - GRAVITY * dt, -40.f);
    if (lost(s, b.pos, 0)) b.pos += b.vel * dt; else char_move(b, s.world, dt);
    if (drone && !was && b.grounded) s.emit({Ev::Impact, -1, -1, (u32)b.ground, b.pos, {0, 1, 0}, 0});
    e.pos = b.pos; if (b.pos.y < lost_height(s) - OUT_OF_SIGHT) { q = {}; pv(s).eh[enemy_index(s, e)] = EnemyHost{}; e = Enemy{}; } return true;
}
} // namespace bf
