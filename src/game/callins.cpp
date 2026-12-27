// Black Friday - what the tech laptop sells: scan, mortar, airstrike, gunship, robot dog, patrol drone.
#include "game/rules.h"
namespace bf {
namespace {
constexpr f32 MARK_RANGE = 75.f, BOMB_GAP = 5.5f, BOMBS_FROM = 2.6f, BOMB_EVERY = .22f; constexpr int BOMBS = 7;
f32 roof_height(const Sim& s) { for (const SpawnPoint& q : pv(s).spawns) if (q.kind == 3) return (s.map->card.tall() ? q.pos.y : 0.f) + q.height; return s.map && s.map->bounds.valid() ? std::max(4.f, s.map->bounds.hi.y) : 7.f; }
void fall(Sim& s, ProjKind k, vec3 at, int owner, f32 in) {                                  // starts high enough to arrive after `in` seconds
    const f32 v = 34.f, h = v * in + .5f * GRAVITY * in * in; const int i = sim_throw(s, k, at + vec3{0, h, 0}, {0, -v, 0}, owner, in + 1.f, blast_damage(s, k == ProjKind::Bomb ? Boom::Airstrike : Boom::Mortar)); if (i >= 0) pv(s).stuck_off[i].y = at.y;
    s.emit({Ev::MortarFall, (i16)owner, (i16)k, 0, at, {}, in});
}
// Where does it burst? In the store always on the floor below the mark. On other maps only where the sky or a hole in the roof lets it through, and beside a deck it falls past everything.
bool comes_down(const Sim& s, vec3 p) { return s.map->card.number == 0 || (from_above(s, p) && s.world.blocked(p + vec3{0, .6f, 0}, p - vec3{0, 3.f, 0}, COL_BLOCKS_MOVE)); }
vec3 on_floor(const Sim& s, vec3 p) { const RayHit h = s.world.ray({p.x, p.y + .6f, p.z}, {0, -1, 0}, 8.f, COL_BLOCKS_MOVE); return {p.x, h.hit ? h.pos.y : p.y, p.z}; }
int allies(const Sim& s, int pid, EnemyType t) { int n = 0; for (const Enemy& e : s.enemies) n += e.alive() && e.state != EState::Knocked && e.team == TEAM_PLAYERS && e.type == t && e.owner == pid; return n; }
vec3 beside(const Sim& s, const Player& p) {
    for (const bool alone : {true, false}) for (const f32 a : {PI * .75f, -PI * .75f, PI, PI * .5f, -PI * .5f, 0.f}) { const vec3 q = p.body.pos + forward_of(p.yaw + a) * 1.5f; if (alone && std::any_of(std::begin(s.enemies), std::end(s.enemies), [&](const Enemy& e) { return e.alive() && dist_xz(e.pos, q) < .8f && std::fabs(e.pos.y - q.y) < 1.5f; })) continue; if (s.nav && s.nav->walkable(q, .4f) && !s.world.blocked(p.body.pos + vec3{0, .6f, 0}, q + vec3{0, .6f, 0}, COL_BLOCKS_MOVE)) return on_floor(s, q); }
    return s.nav ? s.nav->nearest(p.body.pos, .4f) : p.body.pos;
}
}
int helpers_there(const Sim& s) { int n = 0; for (const Enemy& e : s.enemies) n += e.team == TEAM_PLAYERS && e.active() && e.state != EState::Dead; return n; }      // of all players: whatever stands, flies, or waits to be repaired
WeaponSlot sim_ally_gun(const Sim& s, const Enemy& e) { const WeaponSlot& g = pv(s).eh[enemy_index(s, e)].gun; return g.id == e.gun ? g : WeaponSlot{e.gun, 0, 0, (u16)wdef(e.gun).mag, (u16)wdef(e.gun).reserve}; }
bool callin_start(Sim& s, int pid, const Request& r) {
    SimPriv& v = pv(s); Player& p = s.players[pid]; auto no = [&](Deny why) { deny(s, pid, why); return false; };
    if (!p.can_fight() || r.arg > 1 || s.wave.phase == Phase::Defeat || s.wave.phase == Phase::Lobby) return false;
    const CallinId id = p.callins[r.arg]; if (id == CallinId::None || id >= CallinId::COUNT) return no(Deny::Empty);
    const CallinDef& d = CALLINS[(int)id]; vec3 at = p.body.pos; f32 yaw = length2(flat(r.dir)) > .01f ? yaw_from_dir(r.dir) : p.yaw;
    if (d.needs_target) { if (dist(r.pos, p.body.pos) > MARK_RANGE) return no(Deny::TooFar); if (s.map->bounds.valid() && (r.pos.x < s.map->bounds.lo.x || r.pos.x > s.map->bounds.hi.x || r.pos.z < s.map->bounds.lo.z || r.pos.z > s.map->bounds.hi.z)) return no(Deny::NoTarget); at = on_floor(s, r.pos); }
    if ((id == CallinId::Mortar || id == CallinId::Airstrike || id == CallinId::Gunship) && !from_above(s, at)) return no(Deny::NoSky);      // under a deck nothing from the sky reaches anybody: he keeps it
    int slot = -1; const bool lasts = id == CallinId::Mortar || id == CallinId::Airstrike || id == CallinId::Gunship;
    if (lasts) { for (int i = 0; i < 4 && slot < 0; i++) if (s.callins[i].id == CallinId::None) slot = i; if (slot < 0) return no(Deny::NotNow); }
    if (id == CallinId::RoboDog && allies(s, pid, EnemyType::RoboDog) >= s.caps.of(Cap::Dogs)) return no(Deny::Full);
    if (id == CallinId::Drone && allies(s, pid, EnemyType::Drone) >= s.caps.of(Cap::Drones)) return no(Deny::Full);
    if ((id == CallinId::RoboDog || id == CallinId::Drone) && helpers_there(s) >= MAX_HELPERS) return no(Deny::Full);
    if (id == CallinId::Gunship) for (const ActiveCallin& c : s.callins) if (c.id == CallinId::Gunship) return no(Deny::NotNow);
    if (id == CallinId::RoboDog || id == CallinId::Drone) {
        const WeaponId gun = WeaponId::ExpressLane; Enemy* e = ai_spawn_ally(s, id == CallinId::RoboDog ? EnemyType::RoboDog : EnemyType::Drone, beside(s, p), pid, gun); if (!e) return no(Deny::NotNow);
        EnemyHost& h = v.eh[enemy_index(s, *e)]; h = EnemyHost{}; h.gun = {gun, 0, 0, (u16)wdef(gun).mag, (u16)wdef(gun).reserve}; h.last_pos = e->pos; at = e->pos; if (slot >= 0) v.cih[slot] = {0, (int)e->id};
    } else if (slot >= 0) v.cih[slot] = {1.2f, -1};
    if (id == CallinId::Scan) s.scan_t = std::max(s.scan_t, d.duration);
    if (slot >= 0) s.callins[slot] = {id, (i8)pid, at, yaw, 0, 0};
    p.callins[r.arg] = CallinId::None; s.emit({Ev::CallinStart, (i16)pid, (i16)id, 0, at, forward_of(yaw)});
    if (id == CallinId::Airstrike) announce(s, Line::Airstrike);
    if (id == CallinId::Gunship) announce(s, Line::Gunship);
    return true;
}

// The gunship circles high above the player who called it. It hits what stands under the open sky, and through the skylights what it can see inside.
static void gunship_tick(Sim& s, ActiveCallin& c, SimPriv::CallinHost& h, f32 dt) {
    SimPriv& v = pv(s); const bool there = c.owner >= 0 && c.owner < SIM_PLAYERS && s.players[c.owner].active; const vec3 mid = there ? s.players[c.owner].body.pos : s.map->bounds.valid() ? s.map->bounds.center() : vec3{}; const f32 a = c.t * .32f + c.yaw, roof = roof_height(s); c.pos = {mid.x + std::sin(a) * 22.f, roof + 14.f, mid.z + std::cos(a) * 22.f}; c.yaw = wrap_pi(c.yaw);
    if (c.t < 1.5f || c.t > CALLINS[(int)CallinId::Gunship].duration - .8f || (h.next -= dt) > 0) return;
    int light = -1; auto window = [&](const Enemy& e, vec3& through) {
        light = -1; through = c.pos; if (!s.world.blocked(through, enemy_center(e), COL_BLOCKS_BULLETS)) return true;
        if (!v.openings.empty()) { for (const Opening& q : v.openings) if (q.sky) { through = q.at - vec3{0, .35f, 0}; light = q.glass ? q.number : -1; if (dist_xz(e.pos, q.at) < 24.f && !s.world.blocked(through, enemy_center(e), COL_BLOCKS_SIGHT)) return true; } return false; }
        for (const SpawnPoint& q : v.spawns) if (q.kind == 3) { through = q.pos + vec3{0, q.height - .35f, 0}; light = q.skylight; if (dist_xz(e.pos, q.pos) < 24.f && !s.world.blocked(through, enemy_center(e), COL_BLOCKS_SIGHT)) return true; }
        return false; };
    Enemy* e = h.enemy >= 0 ? enemy_by_id(s, (u16)h.enemy) : nullptr; vec3 through; if (e && (!e->hostile() || !window(*e, through))) e = nullptr;
    if (!e) { f32 best = 1e9f; for (Enemy& q : s.enemies) { vec3 w; if (!q.hostile() || !window(q, w)) continue; const f32 k = nearest_player(s, q.pos) - (q.type == EnemyType::Juggernaut || q.type == EnemyType::Heavy ? 8.f : 0.f); if (k < best) { best = k; e = &q; through = w; } } h.enemy = e ? e->id : -1; h.next = e ? .45f : .25f; if (e) return; }    // it needs a moment to swing the gun over
    if (!e) return;
    break_skylight(s, light); h.next = .11f; const vec3 to = enemy_center(*e), dir = normalize(to - through); const bool hit = s.rng.chance(.42f); const vec3 at = hit ? to : to + vec3{s.rng.range(-.9f, .9f), -.4f, s.rng.range(-.9f, .9f)}; s.emit({Ev::EnemyShot, -1, (i16)WeaponId::BulkBuy, 0, through, normalize(at - through), dist(at, through)});
    if (hit) hurt_enemy(s, *e, 46.f * std::max(1.f, std::pow(enemy_hp_scale(std::max(1, s.wave.number), std::max(1, player_count(s))), .7f)), HIT_BODY, to, dir, c.owner, WeaponId::None, Hurt::Bullet, false);
    else sim_stray_bullet(s, through, at - through, 60.f);
}
void callins_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s); s.scan_t = std::max(0.f, s.scan_t - dt);
    for (int i = 0; i < 4; i++) {
        ActiveCallin& c = s.callins[i]; SimPriv::CallinHost& h = v.cih[i]; if (c.id == CallinId::None) continue; c.t += dt; bool done = false;
        switch (c.id) {
        case CallinId::Mortar: {                                                            // three shells, the first one right on the mark
            static const f32 AT[3] = {.3f, 1.1f, 1.9f}; while (c.step < 3 && c.t >= AT[c.step]) { const f32 a = s.rng.range(0, TAU), r = c.step ? s.rng.range(1.2f, 2.6f) : 0.f; if (const vec3 to = c.pos + vec3{std::cos(a) * r, 0, std::sin(a) * r}; comes_down(s, to)) fall(s, ProjKind::MortarShell, on_floor(s, to), c.owner, .9f); c.step++; }
            done = c.t > 3.5f; break; }
        case CallinId::Airstrike: while (c.step < BOMBS && c.t >= BOMBS_FROM - .6f + BOMB_EVERY * c.step) { if (const vec3 to = c.pos + forward_of(c.yaw) * ((c.step - BOMBS / 2) * BOMB_GAP); comes_down(s, to)) fall(s, ProjKind::Bomb, on_floor(s, to), c.owner, .6f); c.step++; } done = c.t > BOMBS_FROM + BOMB_EVERY * BOMBS + 1.f; break;
        case CallinId::Gunship: gunship_tick(s, c, h, dt); done = c.t > CALLINS[(int)c.id].duration; break;
        default: done = true;
        }
        if (done) { c = ActiveCallin{}; h = {}; }
    }
}
} // namespace bf
