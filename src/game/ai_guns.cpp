// Black Friday - guns in the hands of the enemies: aiming, taking turns, bursts, hits and misses, reloading.
#include "game/ai.h"
namespace bf::ai {
//                                                              near   best   far    aim    raise  swing  cover  radio
static const Habit HABITS[(int)E::COUNT] = { /* Looter */      {3.0f,  7.0f,  13.f,  12.f,  .45f,  5.0f,  false, false},
                                             /* Assault */     {6.0f,  14.f,  25.f,  16.f,  .40f,  5.5f,  true,  true},
                                             /* Specialist */  {3.5f,  8.0f,  15.f,  9.0f,  .38f,  6.0f,  true,  true},
                                             /* Marksman */    {14.f,  42.f,  85.f,  60.f,  1.25f, 1.7f,  true,  true},
                                             /* Riot */        {2.0f,  5.0f,  10.f,  6.0f,  .40f,  1.9f,  false, true},
                                             /* Heavy */       {5.0f,  13.f,  26.f,  18.f,  .90f,  1.5f,  false, true},
                                             /* Handler */     {9.0f,  17.f,  28.f,  17.f,  .40f,  5.0f,  true,  true},
                                             /* Dog */         {0.0f,  0.0f,  0.0f,  1.0f,  .30f,  9.0f,  false, false},
                                             /* RoboDog */     {4.0f,  10.f,  17.f,  11.f,  .50f,  3.2f,  false, true},
                                             /* Drone */       {5.0f,  8.0f,  13.f,  8.0f,  .45f,  4.0f,  false, true},
                                             /* Paratrooper */ {5.0f,  12.f,  23.f,  14.f,  .38f,  5.5f,  true,  true},
                                             /* Juggernaut */  {2.5f,  6.0f,  18.f,  7.0f,  .70f,  1.4f,  false, false},
                                             /* AttackHeli */  {}, /* Tank */ {}, /* Sentry */ {}};
static const Habit PUMP_RUSH{2.0f, 4.5f, 12.f, 4.4f, .45f, 5.0f, false, false}, PUMP_CREW{2.0f, 5.0f, 13.f, 4.4f, .45f, 5.5f, true, true};      // with a shotgun everybody comes closer
static f32 pump_at(f32 d) { return d < 6.f ? lerpf(2.f, 1.f, sat((d - 3.f) / 3.f)) : lerpf(1.f, .08f, sat((d - 6.f) / 14.f)); }      // theirs do not reach as far as ours
static bool pumps(const Enemy& e) { return wdef(e.gun).cls == WeaponClass::Shotgun; }                 // some of the pellets nearly always arrive up close, but never all of them
static f32 pace(WeaponId g) { return clampf(wdef(g).rpm * .85f, 60.f, 800.f); }                            // rounds a minute in an enemy's hands
static f32 heft(const Enemy& e) { return lame(e) ? 1.f : clampf(pace(edef(e.type).gun) / pace(e.gun), 1.f, 1.6f); }        // whoever carries something slower than the usual gun of his kind hits harder with it: a heavy machine gun must not make him harmless
const Habit& habit(const Enemy& e) { return lame(e) ? HABITS[(int)E::Looter] : !pumps(e) ? HABITS[(int)e.type] : HABITS[(int)e.type].cover ? PUMP_CREW : PUMP_RUSH; }

void aim_at(Turn& t, Enemy& e, vec3 at, f32 swing) {
    const vec3 d = at - (from_hip(e.type) ? gun_of(e) : eye_of(e)); const f32 k = 1.f - std::exp(-16.f * t.dt), most = swing * t.dt;
    e.aim_yaw = wrap_pi(e.aim_yaw + clampf(wrap_pi(yaw_from_dir(d) - e.aim_yaw) * k, -most, most)); e.aim_pitch += clampf((pitch_from_dir(d) - e.aim_pitch) * k, -most, most); turn_to(e, e.aim_yaw, swing, t.dt);
}
void drop_aim(Enemy& e, Mind& m) { m.raise = 0; m.burst = 0; flag(e, EF_LASER, false); }
bool in_line(const Sim& s, const Enemy& e, vec3 at) {
    const vec3 to = flat(at - e.pos); const f32 far = length(to); if (far < .5f) return false;
    const vec3 n = to / far; for (const Enemy& q : s.enemies) { if (&q == &e || !q.alive() || q.team != e.team || q.type == E::Drone || q.rope_y > .5f || (lame(q) && !lame(e)) /* over somebody on the floor they shoot */) continue; const vec3 a = flat(q.pos - e.pos); const f32 f = dot(a, n); if (f < .3f || f > far - .3f) continue; if (length2(a - n * f) < .16f && (q.type != E::Dog || f < 4.f)) return true; }
    return false;
}

// In the first waves whoever is having a hard time is hit less often: the more this wave has cost him already (half of what the one before did counts, too), and the less he
// would be left with after this hit (`bite`: what it costs). Nobody is told. From wave 4 on hardly anything is left of it, from wave 10 on nothing.
static f32 mercy(const Turn& t, int pid, f32 bite) {
    if (pid < 0) return 1.f;
    const int wave = t.s.wave.number; const f32 much = climbs(wave, 45.f, 260.f, 700.f, 2000.f), least = climbs(wave, .30f, .75f, .95f, 1.f); const Player& p = t.s.players[pid]; return 1.f / (1.f + t.w.hurt[pid] / much) * lerpf(least, 1.f, sat((p.health + p.plate_hp - bite) / 55.f));
}
// So much may come together within a few seconds; then the next ones wait a moment before they pull the trigger. A player always has the time to notice that he is in the wrong place.
static bool enough(const Turn& t, int pid) { return t.w.pain[pid] > climbs(t.s.wave.number, 32.f, 70.f, 105.f, 150.f); }

// He may shoot when fewer than `most` others are shooting at the same player. A turn lasts until half a second after his last round, so that never more than that many are heard at once.
bool turn_free(const Turn& t, const Mind& m, int pid) {
    if (m.slot >= 0) return m.slot == pid;                  // has just shot at the other one: that turn ends first, see ai_tick()
    return t.firing[pid] < t.most && !enough(t, pid);
}
static bool my_turn(Turn& t, Mind& m, int pid) {
    if (!turn_free(t, m, pid)) return false;
    if (m.slot < 0) { m.slot = (i8)pid; t.firing[pid]++; }
    return true;
}

// One round. Whether it hits is a matter of chance, distance, movement and light; a miss still flies past close by and leaves its mark on a wall.
static void shoot(Turn& t, Enemy& e, Mind& m, vec3 at, bool blind) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const vec3 from = gun_of(e) + forward_of(e.aim_yaw) * .45f; const f32 range = std::max(.5f, dist(from, at)); const bool sniper = e.type == E::Marksman && !lame(e), at_dog = m.foe >= 0;
    const f32 off = std::fabs(wrap_pi(yaw_from_dir(at - from) - e.aim_yaw)), bite = lame(e) ? LAME_BITE : !pumps(e) ? d.gun_damage * heft(e) : !h.cover ? 19.f : e.type == E::Assault ? 25.f : 28.f; bool hit = false; vec3 dir;
    if (sniper) {                                           // the beam froze a moment ago: whoever has moved out of it since is safe
        dir = dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch); const vec3 to = at - eye_of(e); const f32 along = dot(to, dir), aside = length(to - dir * along); const bool warns = m.bursts <= 1 && !at_dog && m.who >= 0 && dot(normalize(flat(e.pos - s.players[m.who].body.pos)), forward_of(s.players[m.who].yaw)) < .35f;      // whoever cannot have seen the beam hears the first one crack past
        hit = !blind && !warns && aside < .40f && s.rng.chance(at_dog ? .9f : std::min(1.f, d.gun_accuracy * enemy_aim(std::max(1, s.wave.number)) * 1.3f) * mercy(t, m.who, bite));
        dir = normalize((hit ? at : eye_of(e) + dir * std::max(2.f, along) + right_of(e.aim_yaw) * s.rng.range(-.5f, .5f) + vec3{0, s.rng.range(-.1f, .5f), 0}) - from);
    } else {
        f32 chance = (lame(e) ? LAME_AIM : d.gun_accuracy) * (!pumps(e) ? 1.f : h.cover ? 3.2f : 2.2f) * enemy_aim(std::max(1, s.wave.number)) * clampf(1.2f - range / (h.aim_m * 2.6f), .15f, 1.f);
        if (m.bursts <= 1) chance *= .35f;                  // the first burst is a warning
        chance *= 1.f - .8f * sat(m.press);                 // rounds of a machine gun fly past his ears
        if (length(flat(e.vel)) > 1.2f && e.type != E::Juggernaut && e.type != E::Heavy) chance *= .75f;
        if (at_dog && s.enemies[m.foe].type == E::Drone) chance *= .7f;
        if (!at_dog && m.who >= 0) {
            const Player& p = s.players[m.who]; const f32 v = length(flat(p.body.vel)); chance *= 1.f - .5f * sat((v - 1.5f) / 5.f);
            if (p.stance == Stance::Slide) chance *= .5f; else if (p.stance == Stance::Crouch) chance *= .85f; else if (p.stance == Stance::Downed) chance *= .4f;
            if (m.head) chance *= .4f;                      // most of him is behind the corner
            if (zone_light_level(s, p.body.pos) < .3f) chance *= p.flashlight ? .8f : .6f;      // in the dark they see him worse than he sees them
            if (m.bursts <= 1 && dot(normalize(flat(e.pos - p.body.pos)), forward_of(p.yaw)) < .1f) chance = 0;     // from behind: the first ones only whistle past his ears
            chance *= mercy(t, m.who, bite);
        }
        // Hits come as often as the chances say, but not by the dozen in a row and not never: that is what makes a fight readable.
        if (!blind && off < .09f + .35f / range) { m.luck += std::min(chance, .95f); hit = m.luck >= m.due && chance > 0; if (hit) { m.luck -= m.due; m.due = s.rng.range(.45f, 1.55f); } }
        const vec3 side = right_of(e.aim_yaw); const f32 wide = blind ? .55f : 1.f; vec3 aim = at; if (!hit) { aim = off < .3f ? at : from + dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch) * range; aim += side * (s.rng.range(.35f, 1.1f) * wide * (s.rng.chance(.5f) ? 1.f : -1.f)) + vec3{0, s.rng.range(-.3f, .7f) * wide, 0}; }
        dir = normalize(aim - from);
    }
    const f32 way = hit ? range - .4f : 90.f, flew = sim_stray_bullet(s, from, dir, way); e.shot_seq++; s.emit({Ev::EnemyShot, (i16)e.id, (i16)e.gun, 0, from, dir, flew < way ? flew : hit ? range : 60.f});
    if (hit && flew < way) m.lost++; else if (hit) {        // stopped by a counter: see use_gun()
        m.lost = 0; m.vain = 0;
        if (at_dog) sim_hurt_enemy(s, s.enemies[m.foe], bite * 1.6f, HIT_BODY, at, dir, -1, e.gun, (u8)Hurt::Bullet); else { const f32 harm = bite * (pumps(e) ? .88f * pump_at(range) : weapon_damage({e.gun}, range) / std::max(1.f, wdef(e.gun).damage)); t.w.hurt[m.who] += harm; t.w.pain[m.who] += harm; sim_hurt_player(s, m.who, harm, from, e.id); }
    }
}

// Aims at `at`. When he may, he raises the gun, waits until he has reacted and until it is his turn, shoots a burst and rests. blind: at a place where he only thinks somebody is.
Hands use_gun(Turn& t, Enemy& e, Mind& m, vec3 at, bool may, bool blind) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const bool sniper = e.type == E::Marksman && !lame(e), heavy = e.type == E::Heavy || e.type == E::Juggernaut;
    if (!(sniper && m.raise > h.raise_s - .35f)) aim_at(t, e, at, h.swing);                  // the beam stands still for the last third of a second
    if (m.burst > 0 && m.foe < 0 && m.who >= 0 && m.slot != m.who) m.burst = 0;             // somebody else has hit him in the middle of it and he has turned round: that one needs a turn of its own
    if (m.burst > 0) {
        set(e, EState::Fire); m.slot_t = .6f; const f32 gap = 60.f / pace(e.gun);
        for (int n = 0; n < 2 && m.shot_t <= 0 && m.burst > 0; n++) { shoot(t, e, m, at, blind || !m.sees); m.shot_t += gap; m.burst--; m.mag--; }
        if (m.mag <= 0) m.burst = 0;
        if (m.burst <= 0) { m.rest = (lame(e) ? LAME_REST_S : d.burst_pause) * s.rng.range(.8f, 1.5f) / t.skill; m.raise = sniper ? 0.f : h.raise_s * .5f; m.salvo++; flag(e, EF_LASER, false); }
        return Hands::Burst;
    }
    if (!may || m.mag <= 0) { drop_aim(e, m); return Hands::Low; }
    const vec3 to = at - eye_of(e); const f32 off = std::fabs(wrap_pi(yaw_from_dir(to) - e.aim_yaw)); set(e, EState::Aim);
    if (sniper && m.press > .9f) { m.raise = 0; flag(e, EF_LASER, false); return Hands::Up; }                                              // a machine gun hammers at him: the beam goes out
    if (sniper) { if (m.rest > 0) return Hands::Up; if (m.who >= 0 && m.foe < 0 && !my_turn(t, m, m.who)) return Hands::Up; m.slot_t = .5f; if (!(e.flags & EF_LASER)) { e.state_t = 0; flag(e, EF_LASER, true); } }      // the beam goes on when he means it; from then on the clock of the state is the clock of the beam
    m.raise += t.dt; if (m.raise < h.raise_s || m.rest > 0) return Hands::Up;
    if (!blind && m.see_t < d.reaction_s / t.skill) return Hands::Up;
    if (!sniper && off > (heavy ? .30f : .14f)) return Hands::Up;
    if (in_line(s, e, at)) { m.shut_t += t.dt; if (m.shot_t <= 0) { m.side = -m.side; m.shot_t = .8f; } return Hands::Up; }                // a friend in the way: one step aside, no shot. When that goes on he walks round, see round_them()
    m.shut_t = 0; if (m.press > .9f && !s.rng.chance(t.dt * .5f)) return Hands::Up;      // under machine gun fire only now and then one dares to
    if (m.foe < 0 && m.who >= 0 && !my_turn(t, m, m.who)) return Hands::Up;
    m.burst = std::clamp(lame(e) ? LAME_BURST : pumps(e) ? 1 : (int)std::lround((f32)d.burst * s.rng.range(.75f, 1.25f)), 1, m.mag); m.bursts++; m.shot_t = 0; if (s.rng.chance(.22f)) say(t, e, m, Voice::Attack, 5.f);
    return Hands::Burst;
}

f32 reload_time(const Enemy& e) { switch (wdef(e.gun).cls) { case WeaponClass::Pistol: case WeaponClass::MachinePistol: return 1.7f; case WeaponClass::Lmg: return 4.6f; case WeaponClass::Shotgun: case WeaponClass::Sniper: return 2.8f; default: return 2.4f; } }
void start_reload(Turn& t, Enemy& e, Mind& m) { drop_aim(e, m); set(e, EState::Reload); if (human(e.type) && t.s.rng.chance(.6f)) say(t, e, m, Voice::Reload, 4.f); }
bool reloading(Turn&, Enemy& e, Mind& m) {                                                   // true while the magazine is out
    if (e.state != EState::Reload) return false;
    if (e.state_t < reload_time(e)) return true;
    m.mag = std::max(1, wdef(e.gun).mag); m.raise = 0; set(e, EState::Move); return false;
}
} // namespace bf::ai
