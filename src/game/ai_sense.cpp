// Black Friday - eyes and ears of the enemies: sight cones, light, smoke, sounds, beams of flashlights, last known places, and what they tell each other.
#include "game/ai.h"
namespace bf {
f32 to_hear(const Sim& s, vec3 from, vec3 ear) {
    const f32 far = dist(from, ear); if (!s.map || s.map->card.hush <= 0) return far;
    const vec3 lo = from.y < ear.y ? from : ear, hi = from.y < ear.y ? ear : from; f32 more = 0;
    for (const f32 y : s.map->card.floors) if (y > lo.y + .3f && y < hi.y + .1f && hi.y - lo.y > 1.5f) { const vec3 at = lerp(lo, hi, sat((y - lo.y) / (hi.y - lo.y))); if (s.world.ray({at.x, y + .3f, at.z}, {0, -1, 0}, .5f, COL_BLOCKS_BULLETS).hit) more += s.map->card.hush; }
    return far + more;
}
namespace ai {
constexpr f32 VOICE_M = 8.f, RADIO_M = 28.f, SHARE_AFTER = .8f, RADIO_AFTER = 1.6f;          // only who stands close to him is told, except by those who hunt the players for the others: they have a radio. How long it takes until they do
constexpr f32 SCAN_M = 48.f;                                 // reach of a specialist's scanner
constexpr f32 LAMP_M = 13.f;                                 // how far his own weapon light shows him a player who stands in the dark
constexpr f32 FRESH_S = 6.f;                                 // for so long the last known place is worth more than what everybody believes

void say(Turn& t, const Enemy& e, Mind& m, Voice v, f32 quiet) { if (m.voice_t <= 0) { m.voice_t = quiet; t.s.emit({Ev::EnemyVoice, (i16)e.id, (i16)v, 0, eye_of(e)}); } }
Mind& mind_of(Turn& t, const Enemy& e) { return t.w.minds[enemy_index(t.s, e)]; }

// What he sees is what he could hit: the line starts at his gun, or he would aim over a pallet for ever and shoot into it. 2: the whole man, 1: only the head.
static bool calls(E t) { return t == E::Specialist || (tracker(t) && t != E::Dog); }        // has a radio and tells everybody around
static int clear_view(const Sim& s, vec3 from, const Player& p) {
    if (length2(p.eye_pos() - from) < 1.9f * 1.9f && !s.world.blocked(from, chest_of(p), COL_BLOCKS_MOVE) && !s.world.blocked(from, chest_of(p), COL_BLOCKS_BULLETS)) return 2;      // an arm's length away nobody hides behind a strip curtain
    return sim_sight(s, from, chest_of(p)) ? 2 : sim_sight(s, from, p.eye_pos()) ? 1 : 0;
}
// How far he can make this player out: good light or a flashlight that is on give the full distance, and nobody has eyes in the back of his head.
static f32 view_range(const Turn& t, const Enemy& e, const Mind& m, int pid, f32 far) {
    if (far < 2.6f) return 99.f;                            // breathing down his neck
    const vec3 to = flat(t.s.players[pid].body.pos - e.pos); const f32 c = dot(to, forward_of(e.aim_yaw)) / std::max(.1f, length(to));
    const f32 cone = m.sees || c > .5f ? 1.f : m.alert ? (c > -.25f ? 1.f : .30f) : c > 0.f ? .55f : .12f;
    f32 light = t.seen_from[pid]; if ((e.flags & EF_LIGHT_ON) && c > .95f && far < LAMP_M) light = std::max(light, .95f);
    return edef(e.type).sight_m * light * cone;
}

void sense(Turn& t, Enemy& e, Mind& m, f32 dt) {
    Sim& s = t.s; const vec3 eye = from_hip(e.type) ? eye_of(e) : gun_of(e); const bool beast = e.type == E::Dog; f32 best = 1e9f; int who = -1, line_to = 0; bool seen = false;
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; if (!p.alive()) continue;
        const f32 far = dist(p.body.pos, e.pos), range = view_range(t, e, m, i, far); const int line = far < edef(e.type).sight_m + 12.f ? clear_view(s, eye, p) : 0; const bool vis = line && far < range;
        // nearest first, but not everybody at the same one, and whoever lies on the floor can wait. The one he has just lost from sight stays his man for a while, or he would turn round and round between two
        const f32 k = far + (p.can_fight() ? 0.f : 18.f) - (i == m.who ? 4.f : 0.f) - (vis ? 14.f : i == m.who && m.blind_t < 3.f ? 10.f : 0.f) + 2.5f * (f32)std::max(0, t.after[i] - (i == m.who)) - (i == m.hurt_by && m.hurt_t < 4.f ? 8.f : 0.f);
        if (k < best) { best = k; who = i; seen = vis; line_to = line; }
    }
    if (who != m.who && m.who >= 0) { m.see_t = 0; m.notice = 0; m.burst = 0; }              // somebody else now: aim anew, ask for a turn anew
    m.who = who; m.open = line_to > 0 && (!from_hip(e.type) || clear_view(s, gun_of(e), s.players[who])); m.head = line_to == 1 && (e.type == E::Marksman || std::fabs(s.players[who].lean) > .3f); m.foe = -1; if (who < 0) { m.sees = false; return; }
    const Player& p = s.players[who]; const f32 far = dist(p.body.pos, e.pos);
    // A robot dog or a sentry gun that stands closer than the player draws the fire. A drone hangs over his head where everybody sees it: every third one shoots at that first, unless the player stands right in front of him.
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& q = s.enemies[i]; if (!q.alive() || q.team != TEAM_PLAYERS || q.state == EState::Booting || q.state == EState::Knocked || (q.type == E::Sentry && !q.rounds) /* it has gone quiet: nobody wastes a bullet on it */) continue;
        const bool air = q.type == E::Drone; if (air ? beast || e.id % 3 || far < 6.f : q.type != E::RoboDog && q.type != E::Sentry) continue;
        const f32 k = dist(q.pos, e.pos); if (k < (air ? 24.f : 18.f) && (air || k + 1.f < far) && sim_sight(s, eye, q.pos + vec3{0, air ? .15f : .5f, 0})) { m.foe = i; break; }
    }
    // Noticing takes a moment: a blink from close up, more than a second at the limit of what he can make out.
    if (seen) m.notice += dt * lerpf(6.f, 1.2f, sat(far / std::max(6.f, view_range(t, e, m, who, far)))) * (m.alert || beast ? 2.5f : 1.f); else m.notice = std::max(0.f, std::min(m.notice, 1.f) - dt * .8f);
    const bool had = m.sees; m.sees = (seen && (had || m.notice >= 1.f)) || m.foe >= 0;
    // The scanner of a specialist, the noses of a handler's dogs: now and then they know exactly where he is, however well he hides, and call the others there.
    if ((e.type == E::Specialist || e.type == E::Handler) && !(e.flags & EF_SABOTEUR) && !m.sees && (m.scan_t -= dt) <= 0) {
        if (far > SCAN_M || outdoors(s, e.pos) != t.out[who]) m.scan_t = 1.f;
        else { m.scan_t = s.rng.range(11.f, 15.f); m.known = p.body.pos; m.known_at = t.now; m.alert = true; m.goal_t = 0; t.w.rumor[who].seen = t.now; if (e.type == E::Specialist) s.emit({Ev::Tracked, (i16)e.id, (i16)who, 0, eye}); say(t, e, m, Voice::Alert, 3.f); tell(t, e, m, RADIO_M, 2.5f); }
    }
    // What somebody told him he passes on to the next one, as long as it is new.
    if (const f64 old = t.now - m.known_at; !m.sees && human(e.type) && old > SHARE_AFTER && old < 4. && t.now >= m.tell_t) { m.tell_t = (f32)t.now + 1.5f; tell(t, e, m, VOICE_M, 2.f); }
    if (seen && m.sees) {
        m.known = p.body.pos; m.known_at = t.now; t.w.rumor[who].seen = t.now; if (!had && m.blind_t > 2.5f) m.see_t = 0;
        if (!m.alert) { m.alert = true; m.startle = human(e.type) ? edef(e.type).reaction_s * s.rng.range(.6f, .9f) / t.skill : 0.f; if (human(e.type)) say(t, e, m, Voice::Alert, 3.f); else if (beast) s.emit({Ev::DogBark, (i16)e.id, -1, 0, eye}); }
        if (m.see_t > SHARE_AFTER && t.now >= m.tell_t) { m.tell_t = (f32)t.now + .5f; tell(t, e, m, calls(e.type) && m.see_t > RADIO_AFTER ? RADIO_M : e.type == E::Dog ? VOICE_M * 1.6f : VOICE_M, e.type == E::Dog ? 4.f : 1.5f); }      // whoever stands near him hears it, a dog's barking is heard a little farther
    }
}
void tell(Turn& t, const Enemy& e, const Mind& m, f32 reach, f32 blur) {
    Sim& s = t.s; for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& q = s.enemies[i]; Mind& o = t.w.minds[i]; if (!q.hostile() || &q == &e || is_vehicle(q.type) || o.id != q.id || q.rope_y > 0 || (q.flags & EF_SABOTEUR) || o.sees || o.known_at > m.known_at - .4 || (reach < RADIO_M ? to_hear(s, e.pos, q.pos) : dist(q.pos, e.pos)) > reach) continue;
        if (o.who >= 0 && o.who != m.who && o.blind_t < 4.f) continue;                      // he is busy with somebody else
        o.who = m.who; o.known = m.known + vec3{s.rng.range(-blur, blur), 0, s.rng.range(-blur, blur)}; o.known_at = m.known_at; o.alert = true; o.goal_t = 0; if (o.odd_t <= 0) { o.odd = o.known; o.odd_t = .6f; o.lure = false; }      // his head goes round
    }
}

// Every beam that moves over a wall or a person in the dark is noticed by whoever is within 12 m of the spot and can see it.
void beams(Turn& t) {
    Sim& s = t.s; if (s.tick % 7) return;
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; if (!p.alive() || !p.flashlight) { t.w.beam_on[i] = false; continue; }
        const RayHit h = s.world.ray(p.eye_pos(), p.look(), 34.f, COL_BLOCKS_SIGHT); const vec3 at = h.hit ? h.pos + h.normal * .06f : p.eye_pos() + p.look() * 34.f; const bool moved = !t.w.beam_on[i] || dist(at, t.w.beam[i]) > .35f; t.w.beam_on[i] = true; t.w.beam[i] = at;
        if (!moved || zone_light_level(s, at) > .5f) continue;                              // nobody notices a flashlight under working lamps
        for (int k = 0; k < MAX_ENEMIES; k++) {
            Enemy& e = s.enemies[k]; Mind& m = t.w.minds[k]; if (!e.hostile() || m.sees || !(human(e.type) || e.type == E::Drone) || (e.flags & EF_SABOTEUR) || e.rope_y > 0) continue;
            const vec3 eye = eye_of(e), to = eye - p.eye_pos(); const f32 l = length(to); const bool on_him = l < 36.f && dot(to, p.look()) > l * .965f && sim_sight(s, p.eye_pos(), eye);
            if (!on_him && !(h.hit && dist(at, eye) < 12.f && !s.world.blocked(eye, at, COL_BLOCKS_SIGHT))) continue;
            m.who = i; m.known = p.body.pos + vec3{s.rng.range(-2.f, 2.f), 0, s.rng.range(-2.f, 2.f)}; m.known_at = t.now - (on_him ? 0. : 1.); m.odd = on_him ? p.eye_pos() : at; m.odd_t = std::max(m.odd_t, on_him ? .5f : .9f); m.lure = false; m.goal_t = 0; if (on_him) m.alert = true;
        }
    }
}

// The trackers know roughly where the players are, corrected every few seconds, and better when nobody has seen them for long. A marksman knows which part of the store to watch. Everybody else gets nothing of it, see knows().
void rumors(Turn& t) {
    Sim& s = t.s;
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; Rumor& r = t.w.rumor[i]; if (!p.alive()) { r.at = -99; continue; }
        if (r.seen < -50) r.seen = t.now;
        const bool last = last_ones(t) || p.stance == Stance::Downed; if (t.now - r.at < (last ? 1.5 : 4.5)) continue;
        const f32 quiet = (f32)(t.now - r.seen), wide = last ? 2.5f : (s.wave.blackout ? 13.f : 9.f) * lerpf(1.f, .22f, sat((quiet - 6.f) / 18.f)), a = s.rng.range(0, TAU), d = std::sqrt(s.rng.f01()) * wide; r.pos = s.nav->nearest(p.body.pos + vec3{std::cos(a) * d, 0, std::sin(a) * d}, .4f); r.at = t.now;
    }
}
vec3 believed(Turn& t, const Enemy& e, const Mind& m) { return m.who < 0 || t.now - m.known_at < (last_ones(t) ? 2.f : FRESH_S) || !(tracks(e) || e.type == E::Marksman || last_ones(t)) ? m.known : t.w.rumor[m.who].pos; }
vec3 target_point(const Turn& t, const Mind& m) {
    if (m.foe >= 0) return t.s.enemies[m.foe].pos + vec3{0, t.s.enemies[m.foe].type == E::Drone ? .15f : .5f, 0};
    if (m.sees && m.who >= 0) { const Player& p = t.s.players[m.who]; return m.head ? p.eye_pos() - vec3{0, .03f, 0} : chest_of(p); }      // behind a counter a marksman takes what looks over it, the others only keep that head down. Whoever leans round a corner is a mark for all of them
    return m.known + vec3{0, 1.2f, 0};
}

// Eyes (and the lamp on the gun) wander while he walks: ahead, into the aisle on the left, ahead, to the right.
void glance(Turn& t, Enemy& e, Mind& m, f32 wide) {
    Rng& r = t.s.rng; m.glance_t -= t.dt; if (m.glance_t <= 0) { const bool ahead = std::fabs(m.glance_to) > .2f; m.glance_t = ahead ? r.range(.5f, 1.6f) : r.range(.45f, .9f); m.glance_to = ahead ? r.range(-.12f, .12f) : wide * r.range(.55f, 1.f) * (r.chance(.5f) ? 1.f : -1.f); }
    f32 want = m.glance_to; if (m.corner_t > 0) want = m.corner * lerpf(.5f, 1.15f, sat(m.corner_t / .8f));                          // just came through a door: first one side, then the other
    if (m.odd_t > 0) want = clampf(wrap_pi(yaw_from_dir(m.odd - e.pos) - e.yaw), -1.2f, 1.2f);
    m.glance = damp(m.glance, want, 6.f, t.dt); e.aim_yaw = wrap_pi(e.yaw + m.glance); e.aim_pitch = damp(e.aim_pitch, -.06f, 5.f, t.dt);
}
} // namespace ai

using namespace ai;
// A sound. pid: whose, -1 = nobody's (a howling car, once a second). Whoever hears it knows roughly where it came from.
void ai_noise(Sim& s, vec3 pos, f32 radius, int pid) {
    if (!s.ai) return;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        Enemy& e = s.enemies[i]; Mind& m = s.ai->minds[i]; if (!e.hostile() || is_vehicle(e.type) || m.id != e.id || m.sees || e.rope_y > 0 || (e.flags & EF_SABOTEUR)) continue;
        const f32 far = to_hear(s, pos, e.pos); if (far > radius * (pid < 0 ? 1.f : edef(e.type).hear_mult)) continue;
        if (pid < 0) { if (human(e.type) && radius > 20.f) { m.odd = pos; m.odd_t = 1.3f; m.lure = true; } continue; }
        const f32 blur = std::min(6.f, .5f + far * .10f); if (s.time - m.known_at > .5) { m.known = pos + vec3{s.rng.range(-blur, blur), 0, s.rng.range(-blur, blur)}; m.known_at = s.time - (far > 25.f ? 2. : 0.); if (m.who != pid && m.blind_t > 3.f) m.who = pid; }
        if (m.odd_t <= 0 && far < 25.f) { m.odd = pos; m.odd_t = .7f; m.lure = false; }
        if (far < 14.f) { m.alert = true; m.think_t = std::min(m.think_t, .05f); }
    }
}
} // namespace bf
