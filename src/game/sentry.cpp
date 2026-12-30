// Black Friday - the sentry gun: bought at the gun counter, carried folded, put down on its tripod. It shoots at whoever it sees until its last round is gone. In every break it is loaded and repaired; while a wave is running that costs money. Shot to pieces it beeps and blows up. Host only, except sentry_spot().
#include "game/ai.h"
namespace bf {
using namespace ai;
namespace {
constexpr f32 HEAD_UP = .80f, MUZZLE_UP = .75f, MUZZLE = .61f, TURN = 6.f, ROUND_S = .10f, SPREAD = 1.05f * DEG, LOWEST = -52.f * DEG, HIGHEST = 64.f * DEG;
constexpr f32 GONE_S = 14.f;                                // so long the burnt remains lie around

// Whom to shoot: the nearest one it sees. It keeps the one it has until somebody else is clearly closer, prefers those it does not have to turn far for (a pack of dogs all around it), and leaves shields that point at it for later.
int pick(const Sim& s, const Enemy& e, vec3 eye, int had) {
    f32 best = 1e9f; int who = -1;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& q = s.enemies[i]; if (!q.hostile() || q.type == EnemyType::Tank) continue;      // its rounds do nothing to a tank
        const vec3 at = enemy_center(q); const f32 far = dist(at, eye), pitch = pitch_from_dir(at - eye); if (far > SENTRY_REACH_M || pitch < LOWEST || pitch > HIGHEST) continue;
        const f32 k = far + std::fabs(wrap_pi(yaw_from_dir(at - eye) - e.aim_yaw)) * 1.2f - (i == had ? 4.f : 0.f) + ((q.flags & EF_SHIELD_UP) && dot(normalize(flat(eye - q.pos)), forward_of(q.yaw)) > .5f ? 12.f : 0.f);
        if (k < best && sim_sight(s, eye, at)) { best = k; who = i; }
    }
    return who;
}
void one_round(Sim& s, Enemy& e, int who) {
    const HelperRule rule = helper_rule(s, e); const f32 wide = SPREAD * HELPER_WIDE[std::min<int>(rule.aim, 3)];
    const vec3 aim = dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch), side = right_of(e.aim_yaw), up = cross(side, aim), from = e.pos + vec3{0, MUZZLE_UP, 0} + aim * MUZZLE; auto bell = [&] { return (s.rng.f01() + s.rng.f01() + s.rng.f01() - 1.5f) * 2.f; };
    const vec3 dir = normalize((rule.aim >= 3 ? normalize(enemy_center(s.enemies[who]) - from) : aim) + side * (bell() * wide) + up * (bell() * wide)); f32 t; HitPart part = HIT_BODY; const f32 far = SENTRY_REACH_M + 14.f; const int hit = ray_enemies(s, from, dir, far, t, part); const f32 way = hit >= 0 ? t : far, flew = sim_stray_bullet(s, from, dir, way);
    e.shot_seq++; e.rounds--; s.emit({Ev::EnemyShot, (i16)e.id, (i16)e.gun, 0, from, dir, std::min(way, flew)});
    if (hit >= 0 && flew >= way - .05f) { const WeaponDef& w = wdef(e.gun); pv(s).helper = true; hurt_enemy(s, s.enemies[hit], edef(e.type).gun_damage * part_factor(part, w) * HELPER_POWER[std::min<int>(rule.power, 3)], part, from + dir * t, dir, e.owner, e.gun, Hurt::Bullet, false); pv(s).helper = false; }
}
}

// Where it would stand: flat floor a step and a half ahead, with room for three legs. The player's own machine asks this for the picture, the host before it stands there.
bool sentry_spot(const Sim& s, const Player& p, vec3& pos) {
    const vec3 f = forward_of(p.yaw), hip = p.body.pos + vec3{0, .55f, 0}; const RayHit wall = s.world.sphere_cast(hip, .30f, f, 1.5f); const f32 far = wall.hit ? wall.t - .05f : 1.5f; if (far < .60f) return false;
    const vec3 at = hip + f * far; const RayHit g = s.world.ray(at, {0, -1, 0}, 1.7f, COL_BLOCKS_MOVE); if (!g.hit || g.normal.y < .8f) return false;
    for (int k = 0; k < 3; k++) { const vec3 leg = at + forward_of(p.yaw + (f32)k * TAU / 3.f) * .40f; const RayHit h = s.world.ray(leg, {0, -1, 0}, 1.9f, COL_BLOCKS_MOVE); if (!h.hit || std::fabs(h.pos.y - g.pos.y) > .13f) return false; }
    pos = g.pos; return true;
}
bool req_sentry(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; if (!p.can_fight() || h.last_place < .5f) return false;
    if (!p.sentries) { deny(s, pid, Deny::Empty); return false; }
    if (dist(r.pos, p.body.pos) > 3.4f + REACH_SLACK) { deny(s, pid, Deny::TooFar); return false; }
    int mine = 0; for (const Enemy& q : s.enemies) mine += q.alive() && q.type == EnemyType::Sentry && q.owner == pid; if (mine >= s.caps.of(Cap::Turrets) || helpers_there(s) >= MAX_HELPERS) { deny(s, pid, Deny::Full); return false; }
    const RayHit g = s.world.ray(r.pos + vec3{0, .3f, 0}, {0, -1, 0}, 2.f, COL_BLOCKS_MOVE); if (!g.hit) { deny(s, pid, Deny::NoRoom); return false; }
    Enemy* e = ai_spawn_ally(s, EnemyType::Sentry, g.pos, pid, edef(EnemyType::Sentry).gun); if (!e) { deny(s, pid, Deny::NotNow); return false; }
    e->pos = g.pos; e->yaw = e->aim_yaw = std::isfinite(r.f) ? wrap_pi(r.f) : p.yaw; e->rounds = SENTRY_ROUNDS; e->state = EState::Booting; e->state_t = 0; e->flags |= EF_SEEN; const int i = enemy_index(s, *e); pv(s).eh[i] = EnemyHost{}; pv(s).eh[i].last_pos = g.pos; pv(s).mh[i] = MachineHost{};
    p.sentries--; h.last_place = 0; return true;
}
void sentry_tick(Sim& s, Enemy& e, f32 dt) {
    MachineHost& m = pv(s).mh[enemy_index(s, e)]; e.state_t += dt; e.flags |= EF_SEEN; auto go = [&](EState n) { if (e.state != n) { e.state = n; e.state_t = 0; } };
    if (e.state == EState::Booting) { if (e.state_t >= SENTRY_BOOT_S) go(EState::Idle); return; }
    if (!e.rounds) { go(EState::Idle); m.who = -1; m.next = 0; e.aim_pitch = damp(e.aim_pitch, -.42f, 3.f, dt); return; }      // empty: it lets its head hang and waits for somebody who loads it, or for the break
    const vec3 eye = e.pos + vec3{0, HEAD_UP, 0};
    if (m.who >= 0 && !s.enemies[m.who].hostile()) m.who = -1;
    if ((m.see_t -= dt) <= 0 || (m.who < 0 && m.see_t < .06f)) { m.see_t = .12f; m.who = pick(s, e, eye, m.who); }
    if (m.who < 0) { go(EState::Idle); m.next = 0; e.aim_pitch = damp(e.aim_pitch, 0.f, 3.f, dt); return; }      // nobody there. The picture lets it look around by itself
    const vec3 to = enemy_center(s.enemies[m.who]) - eye; const f32 off = wrap_pi(yaw_from_dir(to) - e.aim_yaw), rise = clampf(pitch_from_dir(to), LOWEST, HIGHEST) - e.aim_pitch, k = TURN * dt; e.aim_yaw = wrap_pi(e.aim_yaw + clampf(off, -k, k)); e.aim_pitch += clampf(rise, -k, k);
    const f32 wide = std::max(.10f, std::atan(.34f / std::max(.3f, length(to))));            // how far off it may point and still hit: an arm's length away a dog fills half its view
    if (std::fabs(off) > wide || std::fabs(rise) > wide) { go(EState::Aim); m.next = std::max(m.next, .06f); return; }
    go(EState::Fire); for (m.next -= dt; m.next <= 0 && e.rounds > 0; m.next += ROUND_S) { one_round(s, e, m.who); if (e.rounds % 6 == 0) sim_noise(s, e.pos, 26.f, e.owner); }      // it draws them to itself
    if (!e.rounds) { go(EState::Idle); s.emit({Ev::SentryEmpty, (i16)e.id, e.owner, 0, eye}); announce(s, Line::SentryEmpty); }
}
// Why F would do nothing at a sentry gun. While a wave is running everybody can load and repair one that needs it, for money. In the break its owner folds it up and takes it along: it is as good as new then.
Deny sentry_use(const Sim& s, int pid, const Enemy& e) {
    const Player& p = s.players[pid]; if (e.type != EnemyType::Sentry || e.team != TEAM_PLAYERS || !e.alive() || e.state == EState::Booting) return Deny::NotNow;
    if (s.wave.phase == Phase::Fight) return e.rounds >= SENTRY_ROUNDS * 3 / 4 && e.hp >= e.hp_max * .75f ? Deny::NotNow : p.money < SENTRY_LOAD ? Deny::Money : Deny::None;
    return e.owner != pid ? Deny::NotNow : p.sentries >= s.caps.of(Cap::Turrets) ? Deny::Full : Deny::None;
}
void sentry_used(Sim& s, int pid, Enemy& e) {
    Player& p = s.players[pid]; const vec3 at = e.pos + vec3{0, .7f, 0}; const i16 id = (i16)e.id;
    if (s.wave.phase == Phase::Fight) { sim_money(s, pid, -SENTRY_LOAD, (int)Pay::Spent); sentry_ready(e); } else { p.sentries++; pv(s).eh[enemy_index(s, e)] = EnemyHost{}; e = Enemy{}; }
    s.emit({Ev::RoboBoot, (i16)pid, id, 2, at});
}
void sentry_ready(Enemy& e) { e.hp = e.hp_max; e.rounds = SENTRY_ROUNDS; }
// The break: what stands there of ours is mended and loaded.
void helpers_mend(Sim& s) { for (Enemy& e : s.enemies) if (e.alive() && e.team == TEAM_PLAYERS && e.state != EState::Knocked) { if (e.type == EnemyType::Sentry) sentry_ready(e); else if (e.type == EnemyType::RoboDog) e.armor = std::max(e.armor, DOG_ARMOR); } }
// Shot to pieces: it beeps, then it blows up. True as long as this file looks after it.
bool sentry_upkeep(Sim& s, Enemy& e, f32 dt) {
    if (e.type != EnemyType::Sentry || (e.state != EState::Dying && e.state != EState::Dead)) return false;
    e.state_t += dt; e.vel = {};
    if (e.state == EState::Dying && e.state_t >= SENTRY_BEEP_S) { const BlastDef& b = BLASTS[(int)Boom::Sentry]; const int owner = e.owner; e.state = EState::Dead; e.state_t = 0; sim_explode(s, e.pos + vec3{0, .45f, 0}, b.radius, b.damage, owner >= 0 ? owner : 0, (u8)Boom::Sentry); }
    else if (e.state == EState::Dead && e.state_t > GONE_S) { pv(s).eh[enemy_index(s, e)] = EnemyHost{}; e = Enemy{}; }
    return true;
}
} // namespace bf
