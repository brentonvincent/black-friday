// Black Friday - the enemies: birth, one tick for everybody, whose turn it is to shoot, the ways to the players. What the other files do is listed at the top of ai.h.
#include "game/ai.h"
#include "game/falls.h"
namespace bf {
using namespace ai;
void AiWorldDeleter::operator()(AiWorld* w) const { delete w; }
void ai_init(Sim& s) { s.ai.reset(new AiWorld()); if (s.nav && s.map && s.priv) prepare(s); }

static Enemy* place(Sim& s, E t, vec3 pos, f32 yaw, WeaponId gun, f32 hp, f32 armor) {
    if (!s.ai) ai_init(s);
    int slot = -1; for (int i = 0; i < MAX_ENEMIES && slot < 0; i++) if (!s.enemies[i].active()) slot = i;
    for (int i = 0; i < MAX_ENEMIES && slot < 0; i++) if (s.enemies[i].state == EState::Dead) slot = i;     // a body has to go to make room
    if (slot < 0) return nullptr;
    if (!s.next_id) s.next_id = 1;
    Enemy& e = s.enemies[slot]; e = Enemy{}; e.id = s.next_id++; e.type = t; e.pos = pos; e.yaw = e.aim_yaw = yaw; e.hp = e.hp_max = hp; e.armor = armor; e.gun = gun; e.state = EState::Move;
    // Clothes: the first of a kind draws lots, each one after him wears the next thing on the list. So nobody meets his twin before everything has been worn once.
    const int lot = s.rng.irange(1, 256); u16& worn = s.ai->dressed[(int)t]; e.look = (u8)(worn = worn ? worn + 1 : lot);
    Mind& m = s.ai->minds[slot]; m = Mind{}; m.id = e.id; m.body.pos = pos; m.body.radius = body_radius(t); m.body.height = edef(t).height; m.mark = pos; m.known = pos;
    m.nerve = s.rng.f01(); m.side = s.rng.chance(.5f) ? 1.f : -1.f; m.lane = s.rng.signed1(); m.think_t = s.rng.range(0, .15f); m.smoke_t = s.rng.range(1.f, 5.f); m.careful = s.rng.chance(t == E::Looter ? .35f : .8f); m.glance_t = s.rng.range(.2f, 1.2f); m.due = s.rng.range(.45f, 1.55f); m.scan_t = s.rng.range(5.f, 9.f); return &e;
}
// rope: pos is where the rope hangs under the roof, the landing spot is straight below. With a place on the floor it hangs seven meters above that.
Enemy* ai_spawn(Sim& s, E t, vec3 pos, f32 yaw, int wave, bool rope) {
    if (rope) if (const RayHit under = s.world.ray(pos + vec3{0, .4f, 0}, {0, -1, 0}, 1.4f, COL_BLOCKS_MOVE); under.hit) pos.y = under.pos.y + 7.f;
    if (rope && falls_on(s) && s.nav) { const vec3 to = rope_foot(s, pos); pos.x = to.x; pos.z = to.z; }      // nothing but air under the rope: it hangs beside the hole
    const EnemyDef& d = edef(t); const f32 scale = enemy_hp_scale(t, wave, std::max(1, player_count(s))); Enemy* e = place(s, t, pos, yaw, d.gun, d.hp * scale, d.armor * std::sqrt(scale)); if (!e) return nullptr;
    if (rope) { const RayHit h = s.world.ray(pos - vec3{0, .1f, 0}, {0, -1, 0}, 30.f, COL_BLOCKS_MOVE); const f32 floor = h.hit ? h.pos.y : pos.y - 6.f; e->rope_y = std::max(.5f, pos.y - floor - d.height); e->pos.y = floor; e->state = EState::Rappel; s.ai->minds[e - s.enemies].body.pos = e->pos; }
    if (t == E::Riot) e->flags |= EF_SHIELD_UP;
    if (t == E::Drone) { e->hp = e->hp_max = 1; e->armor = 0; }     // a toy with a gun: whatever touches it brings it down, in every wave
    return e;
}
void make_maniac(Sim& s, Enemy& e) { e.flags |= EF_BOMB; e.gun = WeaponId::None; e.armor = 0; e.hp = e.hp_max = MANIAC_HP * enemy_hp_scale(std::max(1, s.wave.number), std::max(1, player_count(s))); }      // out of a looter
Enemy* ai_spawn_ally(Sim& s, E t, vec3 pos, int owner, WeaponId gun) { Enemy* e = place(s, t, pos + vec3{0, t == E::Drone ? 2.4f : 0.f, 0}, 0, gun == WeaponId::None ? edef(t).gun : gun, t == E::Drone ? DRONE_HP : t == E::RoboDog ? DOG_HP : edef(t).hp, t == E::RoboDog ? DOG_ARMOR : 0.f); if (e) { e->team = TEAM_PLAYERS; e->owner = (i8)owner; } return e; }

// He lies on the floor: what he carried slides away from him, and out comes the pistol that everybody has in his belt. A man who runs at us with a bomb keeps nothing but that.
static void draws_pistol(Sim& s, Enemy& e, Mind& m) {
    e.flags &= (u8)~EF_LAME; drop_carried(s, e); e.flags |= EF_LAME; if (!rushes(e)) e.gun = WeaponId::StockingStuffer; m.mag = std::max(1, wdef(e.gun).mag); m.burst = 0; m.rest = .5f; m.job = Job::Hunt; m.door = -1; m.flanks = false; m.path.clear(); m.path_t = 0;
}
void ai_on_hurt(Sim& s, Enemy& e, int pid, f32 damage) {
    if (!s.ai || !e.hostile()) return;
    Mind& m = s.ai->minds[enemy_index(s, e)]; if (m.id != e.id) return;
    const EnemyDef& d = edef(e.type); m.hurt_t = 0; m.hurt_sum += damage;
    if (pid >= 0 && pid < SIM_PLAYERS && s.players[pid].active) {                            // now he knows roughly where they are
        m.hurt_by = pid; m.alert = true; m.think_t = 0; if (!m.sees) { const vec3 at = s.players[pid].body.pos; m.who = pid; m.known = at + vec3{s.rng.range(-1.5f, 1.5f), 0, s.rng.range(-1.5f, 1.5f)}; m.known_at = s.time; m.odd = at; m.odd_t = .7f; m.lure = false; }
        m.see_t = std::max(m.see_t, d.reaction_s * .5f);
    }
    if (m.voice_t <= 0 && human(e.type) && s.rng.chance(.4f)) { m.voice_t = 1.5f; s.emit({Ev::EnemyVoice, (i16)e.id, (i16)Voice::Pain, 0, eye_of(e)}); }
    const bool can = lame(e) ? false : e.state == EState::Move || e.state == EState::Aim || e.state == EState::Fire || e.state == EState::Idle || e.state == EState::Reload || e.state == EState::Cover || e.state == EState::Throw, giant = e.type == E::Heavy || e.type == E::Juggernaut, leg = e.hit_part == HIT_LEG && human(e.type) && (giant ? damage >= e.hp_max * .12f : (m.leg_sum += damage) >= e.hp_max * LAME_SHARE),
        much = (e.type == E::Juggernaut && m.hurt_sum > e.hp_max * .10f) || (e.type == E::Heavy && m.hurt_sum > e.hp_max * .34f);
    // A leg gives way: he goes down and never gets up again (EF_LAME). From the floor he goes on shooting, see cripple(). The two giants only stumble.
    if (can && leg && !giant) { m.throw_t = -1; e.state = EState::Fallen; e.state_t = 0; m.bleed = 0; flag(e, EF_LAME, true); drop_aim(e, m); flag(e, EF_SHIELD_UP, false); flag(e, EF_CROUCH, false); return; }
    if (can && m.stagger_t <= 0 && (damage * (rushes(e) ? MANIAC_FIRM : d.stagger) > 40.f || much || (leg && giant))) { if (e.state == EState::Throw) m.throw_t = -1; set(e, EState::Stagger); e.state_t = 0; m.stagger_len = much ? .85f : .38f; m.stagger_t = much ? 6.f : 1.4f; if (much) m.hurt_sum = 0; drop_aim(e, m); }
}

// Rounds of a machine gun fly past (WeaponDef::scare): whoever is close to their line keeps his head down, shoots worse and stays behind his cover. That is what such a gun is for. Heavy, Juggernaut and the men with shields do not care.
void ai_press(Sim& s, int pid, int rounds) {
    const Player& p = s.players[pid]; const f32 scare = wdef(p.held().id).scare; if (!s.ai || scare <= 0 || rounds <= 0) return;
    const vec3 o = p.eye_pos(), d = p.look();
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; if (!e.hostile() || !human(e.type) || e.type == E::Heavy || e.type == E::Juggernaut || e.type == E::Riot) continue;
        const vec3 to = enemy_center(e) - o; const f32 along = dot(to, d), wide = 1.2f + along * .035f; if (along < 1.f || along > 50.f || length2(to - d * along) > wide * wide) continue;
        if (Mind& m = s.ai->minds[i]; m.id == e.id) m.press = std::min(1.8f, m.press + scare * .35f * (f32)rounds);
    }
}

// The ways toward the players, one after the other and a slice per tick, because a whole one costs two milliseconds on the big map.
static void fields(Sim& s, AiWorld& w, f32 dt) {
    for (auto& a : w.field) for (Field& f : a) { f.age += dt; f.used += dt; }
    for (int k = 0; k < 8 && w.making < 0; k++) {
        w.turn = (w.turn + 1) & 7; const int p = w.turn & 3, c = w.turn >> 2; Field& f = w.field[p][c]; const Player& q = s.players[p]; if (!q.alive()) { f.ok = false; continue; } if (f.used > 1.5f && (c || f.ok)) continue;
        if (const f32 moved = apart(f.at, q.body.pos); f.ok && (f.age < .25f || (f.age < .6f && moved < 2.f) || (f.age < 2.5f && moved < .5f))) continue;
        w.making = w.turn; w.making_for = q.body.pos;
    }
    if (w.making >= 0) if (Field& f = w.field[w.making & 3][w.making >> 2]; s.nav->flow_slice(w.making_for, f.flow, w.work, w.making >> 2 ? .5f : .4f)) { f.at = w.making_for; f.age = 0; f.ok = !f.flow.dist.empty(); w.making = -1; }
}

void ai_tick(Sim& s, f32 dt) {
    if (!s.ai) ai_init(s);
    AiWorld& w = *s.ai; if (!s.nav) return;
    if (!w.ready) prepare(s);
    cool(s);
    bool any = false; for (const Enemy& e : s.enemies) any |= e.alive(); if (!any) return;
    fields(s, w, dt);
    const int wave = std::max(1, s.wave.number); Turn t{s, w, dt, s.time, enemy_skill(wave), most_shooters(wave)}; if (w.hurt_wave != wave) { w.hurt_wave = wave; for (f32& h : w.hurt) h *= .5f; for (Rumor& r : w.rumor) r.seen = t.now + 20.; }      // a new wave: they need their time to come in before anybody wonders where the players are
    for (f32& p : w.pain) p = std::max(0.f, p - climbs(wave, 8.f, 14.f, 20.f, 28.f) * dt);
    t.dark = s.wave.blackout;
    for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].alive()) { t.seen_from[i] = sim_exposure(s, i); t.out[i] = outdoors(s, s.players[i].body.pos); const vec3 at = s.players[i].body.pos; const int c = s.nav->cell_at(at); t.floor[i] = c >= 0 && s.nav->height[(size_t)c] != NavGrid::NO_FLOOR ? s.nav->height[(size_t)c] : s.nav->nearest(at, .34f).y; }
    int handlers = 0; w.sic_t -= dt;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; Mind& m = w.minds[i]; if (!e.hostile() || is_vehicle(e.type)) { if (m.spot >= 0) leave_spot(t, m); continue; }
        if (m.id != e.id) { m = Mind{}; m.id = e.id; m.body.pos = e.pos; m.body.radius = body_radius(e.type); m.body.height = edef(e.type).height; m.mark = e.pos; m.known = e.pos; }        // somebody the rules put there without asking
        t.hostile++; handlers += e.type == E::Handler; if (m.slot >= 0) t.firing[m.slot]++; if (m.who >= 0) t.after[m.who]++; if (m.job == Job::Post && m.spot >= 0 && w.spots[(size_t)m.spot].out && m.door >= 0) t.stay_out++;
    }
    if (handlers < w.handlers && !handlers) for (int i = 0; i < MAX_ENEMIES; i++) if (s.enemies[i].hostile() && s.enemies[i].type == E::Dog) { w.minds[i].lost_t = s.rng.range(4.f, 7.f); w.minds[i].goal_t = 0; }       // the last handler is dead
    w.handlers = handlers; w.few_t = last_ones(t) ? w.few_t + dt : 0; rumors(t); beams(t);
    w.first = (w.first + 7) % MAX_ENEMIES;                  // somebody else is first in line for a new way in every tick
    for (int k = 0; k < MAX_ENEMIES; k++) {
        const int i = (k + w.first) % MAX_ENEMIES; Enemy& e = s.enemies[i]; Mind& m = w.minds[i]; if (!e.alive() || e.state == EState::Knocked || is_vehicle(e.type) || e.type == E::Sentry) continue;      // vehicles and sentry guns think in vehicles.cpp
        if (m.id != e.id) { m = Mind{}; m.id = e.id; m.body.pos = e.pos; m.body.radius = body_radius(e.type); m.body.height = edef(e.type).height; m.mark = e.pos; m.known = e.pos; }
        e.state_t += dt; m.voice_t -= dt; m.stagger_t -= dt; m.think_t -= dt; m.rest -= dt; m.shot_t -= dt; m.odd_t -= dt; m.corner_t -= dt; m.startle -= dt; m.press = std::max(0.f, m.press - .5f * dt); m.hurt_t += dt; m.hurt_sum = std::max(0.f, m.hurt_sum - e.hp_max * .06f * dt); if (m.sees) { m.see_t += dt; m.vain += dt; m.blind_t = 0; } else { m.blind_t += dt; if (m.blind_t > 6.f) m.vain = 0; }
        if (m.slot >= 0 && m.burst <= 0 && (m.slot_t -= dt) <= 0) m.slot = -1;
        if (e.state == EState::Booting) { e.vel = {}; continue; }
        if (m.mag <= 0 && m.armor0 < 0) { m.mag = std::max(1, wdef(e.gun).mag); m.armor0 = std::max(1.f, e.armor); if (e.door >= 0 && s.map && s.map->has_field()) { m.door = e.door; m.job = Job::Come; team_up(t, e, m); } m.was_out = outdoors(s, e.pos); }         // first tick: gun and door come from the rules
        if (m.think_t <= 0 && e.team == TEAM_LIQUIDATORS) {
            const f32 step = .15f; m.think_t += step; if (m.think_t < 0) m.think_t = 0;
            if (e.state != EState::Rappel) sense(t, e, m, step);
            const f32 light = zone_light_level(s, e.pos); if (e.type != E::Dog && e.type != E::Marksman && !rushes(e)) { if (light < .32f) flag(e, EF_LIGHT_ON, true); else if (light > .38f) flag(e, EF_LIGHT_ON, false); }
        } else if (e.team == TEAM_PLAYERS && s.tick % 10 == (u32)i % 10) flag(e, EF_LIGHT_ON, zone_light_level(s, e.pos) < .32f);
        if (e.state == EState::Rappel) { e.rope_y -= 4.4f * dt; e.vel = {0, -4.4f, 0}; if (e.rope_y <= 0) { e.rope_y = 0; e.vel = {}; m.body.pos = e.pos; m.body.grounded = false; m.mark = e.pos; set(e, EState::Move); } continue; }
        // A layer of the Juggernaut's armor breaks: he goes down on one knee for a moment.
        if (e.type == E::Juggernaut) if (const int plates = (int)std::ceil(e.armor / m.armor0 * 3.f - .001f); plates < m.plates) { m.plates = plates; set(e, EState::Stagger); e.state_t = 0; m.stagger_len = 1.1f; m.stagger_t = 3.f; drop_aim(e, m); m.voice_t = 0; say(t, e, m, Voice::Pain, 2.f); }
        if (e.state == EState::Stagger && e.state_t < 0) { m.stagger_len = .38f - e.state_t; e.state_t = 0; }       // a cart ran into him (objects.cpp): that takes him longer. Everybody else counts the age of a state from 0
        if (e.state == EState::Stagger || e.state == EState::Fallen) drop_aim(e, m);           // whoever was thrown off his balance has to bring his gun up again
        if (e.state == EState::Stagger) { walk(t, e, m, {}, 0); if (e.state_t > m.stagger_len) { set(e, EState::Move); m.stagger_len = .38f; } continue; }
        if (e.state == EState::Fallen) { walk(t, e, m, {}, 0); if (e.state_t > LAME_AT_S) { leave_spot(t, m); draws_pistol(s, e, m); set(e, EState::Move); } continue; }
        if (lame(e) && (m.bleed += dt * (last_ones(t) ? 2.5f : 1.f)) > LAME_S) { hurt_enemy(s, e, 1e6f, HIT_BODY, enemy_center(e), {0, -1, 0}, m.hurt_by, WeaponId::None, Hurt::Bullet, true); continue; }      // whoever shot his leg away gets the kill
        if (e.team == TEAM_PLAYERS) { ally(t, e, m); continue; }
        if (m.who < 0 && !(dives(e) && e.state == EState::Leap)) { set(e, EState::Idle); drop_aim(e, m); if (e.type != E::Drone) walk(t, e, m, {}, 0); else e.vel = damp(e.vel, vec3{}, 3.f, dt); continue; }
        if (e.type == E::Drone) { drone(t, e, m); continue; }
        m.walked = false; const bool coming = !human(e.type) && m.job == Job::Come && m.door >= 0 && !m.sees && arrive(t, e, m);
        if (e.type == E::Dog) { if (!coming) dog(t, e, m); } else if (e.type == E::RoboDog) { if (!coming) robodog(t, e, m); } else person(t, e, m);
        if (const f32 twist = human(e.type) ? wrap_pi(e.aim_yaw - e.yaw) : 0.f; std::fabs(twist) > 1.9f) e.yaw = wrap_pi(e.aim_yaw - std::copysign(1.9f, twist));      // nobody looks farther over his shoulder than that: the feet come along
        if (!m.walked) walk(t, e, m, {}, 0);                // whatever he was busy with: he slows down, makes room, and is pushed out of things
        if (e.state != EState::Aim && e.state != EState::Fire && (m.raise > 0 || m.burst > 0 || (e.flags & EF_LASER))) drop_aim(e, m);      // a gun that is not up has to come up again before the next round
    }
}
} // namespace bf
