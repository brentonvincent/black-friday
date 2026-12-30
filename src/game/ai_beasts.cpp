// Black Friday - dogs, robot dogs and drones, and those of them that fight for the players.
//   Dog       comes in curves, crouches for a moment, leaps in a straight line to where you are about to be: do something else now. Two at a time. When their handler dies, they lose their heads for a while
//   Robot dog plants its feet and fires, then walks a little; its battery sits at the back
//   Drone     over the shelves from one hover place to the next, shoots only while it hangs still
#include "game/ai.h"
#include "game/falls.h"
namespace bf::ai {
constexpr f32 CROUCH_S = .30f, LEAP_S = .42f, LEAP_V = 7.4f, START_S = .09f, JAW_M = .68f, BITE_M = .55f;     // START_S: lost while it gets going. JAW_M: so far in front of its middle are the teeth. BITE_M: and so close they have to come to the middle of his legs

void dog(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const Player& p = s.players[m.who]; const vec3 to = flat(p.body.pos - e.pos); const f32 range = length(to); m.wait -= t.dt; m.lost_t -= t.dt; vec3 dir{}; f32 speed = d.speed_run;
    if (e.state == EState::Leap) {
        if (!m.bit && dist_xz(e.pos + forward_of(e.yaw) * JAW_M, p.body.pos) < BITE_M && e.state_t > .08f && std::fabs(p.body.pos.y - e.pos.y) < 1.1f) { m.bit = true; s.emit({Ev::DogBite, (i16)e.id, (i16)m.who, 0, eye_of(e)}); sim_hurt_player(s, m.who, d.gun_damage, e.pos, e.id); }
        const bool there = range < .95f; if (there) e.vel.x = e.vel.z = 0;                   // its jaws reach .8 m ahead of its paws: it stops there and does not slide through his legs
        walk(t, e, m, there ? vec3{} : m.leap, LEAP_V); e.aim_yaw = e.yaw; if (e.state_t > LEAP_S) { set(e, EState::Move); m.wait = d.burst_pause * s.rng.range(1.f, 1.6f) / t.skill * (t.w.handlers ? 1.f : 1.25f) * (m.bit ? 1.5f : 1.f); m.side = -m.side; m.think_t = 0; } return;
    }
    if (e.state == EState::Aim) {                           // low on its paws, eyes on the spot where he will be if he goes on like this: whoever turns, stops or starts to run now is safe
        const vec3 spot = flat(m.look_at - e.pos); turn_to(e, yaw_from_dir(spot), 10.f, t.dt); e.aim_yaw = e.yaw; walk(t, e, m, {}, 0); if (!m.sees || range > 4.4f) { set(e, EState::Move); m.wait = .3f; } else if (e.state_t > CROUCH_S) { set(e, EState::Leap); m.leap = normalize(spot); m.bit = false; } return;
    }
    if (m.lost_t > 0) {                                     // nobody tells it what to do: runs about, barks at nothing
        if ((m.goal_t -= t.dt) <= 0) { m.goal_t = s.rng.range(.8f, 1.8f); const f32 a = s.rng.range(0, TAU); m.look_at = s.nav->nearest(e.pos + vec3{std::cos(a), 0, std::sin(a)} * s.rng.range(3.f, 7.f), d.radius); if (s.rng.chance(.5f)) s.emit({Ev::DogBark, (i16)e.id, -1, 0, eye_of(e)}); }
        moves(e, m); if (go(t, e, m, m.look_at, .5f, dir)) dir = {}; face(t, e, dir, 8.f); e.aim_yaw = e.yaw; walk(t, e, m, dir, d.speed_run * .55f); return;
    }
    if (std::fabs(t.floor[m.who] - e.pos.y) > 1.3f) {        // he is up there, or down there: to the stairs, not jumping about below him
        if ((m.goal_t -= t.dt) <= 0) { m.goal_t = s.rng.range(2.f, 5.f); if (m.sees) s.emit({Ev::DogBark, (i16)e.id, -1, 0, eye_of(e)}); }
        moves(e, m); dir = toward(t, e, m, m.who); face(t, e, dir, 9.f); e.aim_yaw = e.yaw; e.aim_pitch = 0; walk(t, e, m, dir, speed); return;
    }
    int busy = 0; for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& q = s.enemies[i]; busy += &q != &e && q.hostile() && q.type == E::Dog && t.w.minds[i].who == m.who && (q.state == EState::Leap || q.state == EState::Aim); }
    moves(e, m);
    // Where will he be when the teeth arrive? It only lies down when that is within one leap. From behind a man who walks away it never is: then it runs past him and turns.
    const vec3 v = flat(p.body.vel); f32 when = CROUCH_S + START_S; for (int i = 0; i < 2; i++) when = CROUCH_S + START_S + std::max(0.f, length(to + v * when) - JAW_M) / LEAP_V; const vec3 spot = to + v * when; const bool hungry = m.sees && m.wait <= 0 && busy < (s.wave.number <= 5 ? 1 : 2) && p.spawn_protect <= 0;
    if (hungry && range > .7f && length(spot) < LEAP_V * (LEAP_S - START_S) + JAW_M - .1f) { set(e, EState::Aim); m.look_at = e.pos + spot; return; }
    if ((m.goal_t -= t.dt) <= 0) { m.goal_t = s.rng.range(2.f, 5.f); if (m.sees && range < 16.f) s.emit({Ev::DogBark, (i16)e.id, -1, 0, eye_of(e)}); }
    if ((m.wait > 0 || busy >= 2) && range < 6.5f && m.sees) { dir = sidestep(t, e, m, to, range < 3.f ? 1.1f : range > 5.f ? -.4f : 0.f); speed = 4.4f; }      // circles before the next leap
    else {
        dir = toward(t, e, m, m.who); if (m.sees && range > 4.5f && range < 20.f && length2(dir) > .01f) { const f32 bend = std::sin((f32)s.time * 3.1f + (f32)e.id * 1.7f) * .62f; const vec3 n = normalize(dir), curve = n + vec3{-n.z, 0, n.x} * bend; if (s.nav->walkable(e.pos + normalize(curve) * 1.1f, d.radius)) dir = curve; }
        if (hungry && range < 7.f && length2(v) > 4.f) { const vec3 ahead = to + v * .9f; const f32 l = length(ahead); if (l > .5f && s.nav->straight(e.pos, e.pos + ahead, d.radius) && s.nav->dearest(e.pos, e.pos + ahead) < WRECK_COST) dir = ahead / l; }
        if (t.w.handlers && t.w.sic_t <= 0 && range < 11.f && m.sees) { dir = sidestep(t, e, m, to, range < 8.f ? .8f : 0.f); speed = 3.f; if (length2(dir) < .01f && range > 6.f) { dir = toward(t, e, m, m.who); speed = 1.5f; } }      // waits for the word. Where it cannot pace to and fro it creeps closer
    }
    if (length2(dir) < .01f) set(e, EState::Idle);          // no room beside it: stands and growls
    face(t, e, dir, 9.f); e.aim_yaw = e.yaw; e.aim_pitch = 0; walk(t, e, m, dir, speed);
}

static void refill(Mind& m, const Enemy& e) { if (m.mag <= 0 && m.burst <= 0) { m.mag = std::max(1, wdef(e.gun).mag); m.rest = std::max(m.rest, 2.6f); } }       // machines feed themselves, which takes a moment, too
void robodog(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const vec3 at = target_point(t, m), to = flat(at - e.pos); const f32 range = length(to); refill(m, e); m.wait -= t.dt; vec3 dir{};
    if (m.sees && range < h.far_m) {
        const Hands hands = use_gun(t, e, m, at, true); if (hands != Hands::Low) { if (hands == Hands::Burst) m.wait = s.rng.range(.5f, 1.3f); }
        if (hands != Hands::Burst && m.rest > .5f && m.wait > 0) dir = range > h.best_m ? toward(t, e, m, m.who) : sidestep(t, e, m, to, range < h.near_m ? 1.f : 0.f);         // a few steps between two bursts
        walk(t, e, m, dir, d.speed_walk * 1.2f); return;
    }
    if (m.burst > 0) { use_gun(t, e, m, at, true, true); walk(t, e, m, {}, 0); return; }
    drop_aim(e, m); moves(e, m); dir = toward(t, e, m, m.who); face(t, e, dir, 5.f); glance(t, e, m, .6f); walk(t, e, m, dir, d.speed_run * (range > 14.f ? .9f : .6f));
}

// ---- in the air ----
static bool free_air(const Sim& s, vec3 a, vec3 b) { const vec3 d = b - a; const f32 l = length(d); return l < .05f || !s.world.sphere_cast(a, .28f, d / l, l, COL_BLOCKS_MOVE).hit; }
// The floor under a drone: the highest one that lies below it. Shelves and cars are none. Where there is nothing at all below it, it hangs over a floor that it only imagines, as high as it is now.
static f32 floor_under(const Sim& s, const Enemy& e, bool* none = nullptr) {
    const NavGrid& n = *s.nav; if (const int c = n.cell_at(feet(e)); c >= 0 && n.height[(size_t)c] != NavGrid::NO_FLOOR && n.height[(size_t)c] < e.pos.y + .3f) return n.height[(size_t)c];
    const RayHit g = s.world.ray(e.pos + vec3{0, .1f, 0}, {0, -1, 0}, 20.f, COL_BLOCKS_MOVE); if (!falls_on(s)) return g.hit ? std::min(g.pos.y, .3f) : 0.f;
    if (!g.hit) { if (none) *none = true; return e.pos.y - 3.f; }
    f32 floor = g.pos.y; for (const f32 y : s.map->card.floors) if (y <= g.pos.y + .3f && y > g.pos.y - 4.f) floor = y; return floor;      // the top of a roof is a floor of its own
}
static f32 over(f32 floor) { return floor + (floor > 1.f ? 2.2f : 3.f); }                    // how high it hangs over a floor: over the shelves on the ground, upstairs there is nothing to look over
static void fly(Turn& t, Enemy& e, Mind& m, vec3 want, f32 speed, f32 height) {              // to that height in the world: over the shelves, around everything that reaches higher, low through doors, over the railing of a gallery
    Sim& s = t.s; bool none = false; const f32 under = floor_under(s, e, &none), low = none ? e.pos.y : under + 1.35f; height = none ? height : std::max(height, low); const f32 far = length(flat(want)); vec3 v = far > .05f ? flat(want) * (std::min(speed, far * 2.2f) / far) : vec3{};
    // It hangs in front of something: for two seconds it stays as low as a person, the ways are made for those.
    m.mark_t += t.dt; if (far < .7f || dist_xz(m.mark, e.pos) > .4f) { m.mark = e.pos; m.mark_t = 0; if (m.free_t <= 0) m.stuck = 0; } else if (m.mark_t > .7f && m.free_t <= .4f) { m.mark_t = 0; m.free_t = 1.6f; m.stuck++; }
    if (m.free_t > 0) { m.free_t -= t.dt; height = low; if (far > .05f) v = flat(want) * (std::min(3.f, speed) / far * (m.stuck % 2 ? 1.f : -.7f)); }      // and when that does not help, it backs off first
    else if (far > .3f) {                                   // a door or a low passage ahead: down in time, and not faster than it can sink
        const vec3 n = flat(want) / far; const f32 ahead = std::min(far + .6f, 1.7f + length(flat(e.vel)) * .5f); const f32 up = height > under + 3.2f ? e.pos.y : height; const RayHit h = s.world.sphere_cast({e.pos.x, up + .15f, e.pos.z}, .25f, n, ahead, COL_BLOCKS_MOVE);
        if (h.hit && !s.world.sphere_cast({e.pos.x, under + 1.70f, e.pos.z}, .30f, n, h.t + .8f, COL_BLOCKS_MOVE).hit) { height = under + 1.55f; if (const f32 sink = e.pos.y - under - 1.75f; sink > .1f) v = n * std::min(length(v), clampf((h.t - .7f) * 1.7f / sink, -1.f, speed)); }
    }
    for (const Enemy& q : s.enemies) if (&q != &e && q.alive() && q.type == E::Drone) { const vec3 a = e.pos - q.pos; const f32 l = length(a); if (l < 1.3f && l > .01f) v += a * ((1.3f - l) * 3.f / l); }
    v.y = clampf((height + .10f * std::sin((f32)s.time * 1.9f + e.id) - e.pos.y) * 2.5f, -2.f, 2.f);
    e.vel = damp(e.vel, v, 3.4f, t.dt); const f32 l = length(e.vel); if (l < .01f) return;
    if (const RayHit h = s.world.sphere_cast(e.pos + vec3{0, .15f, 0}, .28f, e.vel / l, l * t.dt + .05f, COL_BLOCKS_MOVE); h.hit) { const f32 in = dot(e.vel, h.normal); if (in < 0) e.vel -= h.normal * (in * 1.3f); }
    e.pos += e.vel * t.dt;
}
// A kamikaze has no gun, it has a charge. It comes like the others; when it sees somebody and the air between them is free, it hangs still, whines up for LOCK_S and dives at him. It steers badly: whoever jumps aside
// late, or gets a shelf between them, lets it crash. One after the other, so that there is a moment for each. One bullet is enough for it, and then it goes off where it is.
constexpr f32 DIVE_FAR = 24.f, DIVE_SPEED = 12.5f, DIVE_PUSH = 17.f, DIVE_TURN = .95f, DIVE_LONGEST = 3.2f;
static bool kamikaze(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const vec3 me = e.pos + vec3{0, .15f, 0}, to = target_point(t, m) - me; const f32 far = std::max(.01f, length(to)); const bool any = m.who >= 0 || m.foe >= 0; if (e.state == EState::Aim || e.state == EState::Leap) pv(s).eh[enemy_index(s, e)].seen_t = 1.f;
    if (e.state == EState::Leap) {
        vec3 dir = length2(e.vel) > .04f ? normalize(e.vel) : to / far;
        if (any && far > .3f && dot(dir, to) > 0) { const vec3 want = to / far; const f32 off = std::acos(clampf(dot(dir, want), -1.f, 1.f)); dir = normalize(lerp(dir, want, off > .001f ? std::min(1.f, DIVE_TURN * t.dt / off) : 1.f)); }      // once it is past him it does not turn round
        const f32 v = std::min(DIVE_SPEED, length(e.vel) + DIVE_PUSH * t.dt), step = v * t.dt; const RayHit h = s.world.sphere_cast(me, .20f, dir, step + .04f, COL_BLOCKS_MOVE); bool boom = h.hit || e.state_t > DIVE_LONGEST;
        e.vel = dir * v; e.pos += dir * (h.hit ? std::max(0.f, h.t - .02f) : step); if (length2(flat(dir)) > .01f) turn_to(e, yaw_from_dir(flat(dir)), 9.f, t.dt); e.aim_yaw = e.yaw; e.aim_pitch = std::asin(clampf(dir.y, -1.f, 1.f)); const vec3 now = e.pos + vec3{0, .15f, 0};
        for (const Player& p : s.players) if (p.alive()) boom |= length2(vec3{p.body.pos.x, clampf(now.y, p.body.pos.y + .2f, p.body.pos.y + std::max(.3f, p.body.height - .1f)), p.body.pos.z} - now) < .62f * .62f;
        for (const Enemy& q : s.enemies) if (q.alive() && q.team == TEAM_PLAYERS) boom |= length2(q.pos + vec3{0, edef(q.type).height * .5f, 0} - now) < .75f * .75f;
        if (boom) dive_ends(s, e);
        return true;
    }
    if (e.state == EState::Aim) {
        if (!any || (!m.sees && e.state_t > .25f)) { set(e, EState::Move); return false; }      // he is gone again
        turn_to(e, yaw_from_dir(flat(to)), 9.f, t.dt); e.aim_yaw = e.yaw; e.aim_pitch = std::asin(clampf(to.y / far, -1.f, 1.f)); fly(t, e, m, {}, 0, e.pos.y); if (e.state_t >= LOCK_S) { set(e, EState::Leap); e.vel = to / far * 2.f; } return true;
    }
    if (!m.sees || !any || far > DIVE_FAR) return false;
    bool turn = free_air(s, me, me + to * (std::max(0.f, far - .5f) / far)); for (int i = 0; i < MAX_ENEMIES && turn; i++) { const Enemy& q = s.enemies[i]; if (&q != &e && q.alive() && dives(q) && (q.state == EState::Aim || q.state == EState::Leap) && t.w.minds[i].who == m.who && t.w.minds[i].foe == m.foe) turn = false; }
    if (turn) { set(e, EState::Aim); return true; }
    if (far > 9.f) return false;                            // it waits, and not right over his head
    turn_to(e, yaw_from_dir(flat(to)), 5.f, t.dt); e.aim_yaw = e.yaw; set(e, EState::Move); fly(t, e, m, flat(to) * (-5.f / std::max(.3f, length(flat(to)))), edef(e.type).speed_walk, e.pos.y); return true;
}
// A map with a depth: below all floors a drone rises along the marked way through the air (marker air_way, a = order from below). Beside the building, or over a hole that no way on foot leads out of, it looks for
// the best place with a floor that it can fly to in a straight line. True: `at` is where it has to go, in all three directions.
static bool through_the_air(Turn& t, const Enemy& e, Mind& m, vec3& at) {
    Sim& s = t.s; const NavGrid& n = *s.nav; if (!falls_on(s) || m.door >= 0 || m.who < 0 || s.map->card.floors.empty()) return false;
    const int c0 = n.cell_at(feet(e)); const bool floor = c0 >= 0 && n.height[(size_t)c0] != NavGrid::NO_FLOOR && n.height[(size_t)c0] < e.pos.y + .3f;
    if (!floor && e.pos.y < s.map->card.floors.front() + 1.f) {      // below everything: the next higher point of the marked way that it sees, else the highest one below, else down until it sees one
        const Marker *up = nullptr, *down = nullptr; for (const Marker& k : s.map->markers) if (k.kind == "air_way" && free_air(s, e.pos + vec3{0, .15f, 0}, k.pos)) { if (k.pos.y > e.pos.y + .5f ? !up || k.pos.y < up->pos.y : false) up = &k; if (k.pos.y <= e.pos.y + .5f && dist(k.pos, e.pos) > .8f && (!down || k.pos.y > down->pos.y)) down = &k; }
        if (up || down) { at = (up ? up : down)->pos; return true; }
        if (e.pos.y > lost_height(s)) { at = e.pos - vec3{0, 3, 0}; return true; }
    }
    Field& f = t.w.field[m.who][0]; f.used = 0; if (!f.ok || (floor && way_left(s, f.flow, feet(e)) < 1e8f)) { m.entry_t = 0; return false; }
    if ((m.entry_t -= t.dt) <= 0) {
        m.entry_t = 1.f; f32 best = 1e9f; m.entry = {0, -1e9f, 0};
        for (const f32 y : s.map->card.floors) for (const f32 r : {0.f, 3.f, 6.f, 10.f, 15.f, 21.f}) for (int i = 0; i < (r > 0 ? 16 : 1); i++) {
            const vec3 p = vec3{e.pos.x, y + .1f, e.pos.z} + forward_of((f32)i * TAU / 16.f) * r; const int c = n.cell_at(p); if (c < 0 || n.height[(size_t)c] == NavGrid::NO_FLOOR || std::fabs(n.height[(size_t)c] - y) > 1.5f) continue;
            const f32 way = way_left(s, f.flow, p); const vec3 q{p.x, n.height[(size_t)c] + 2.f, p.z}; const f32 k = way + dist(e.pos, q); if (k < best && free_air(s, e.pos + vec3{0, .15f, 0}, q)) { best = k; m.entry = q; }
        }
    }
    if (m.entry.y < -1e8f) return false;
    at = m.entry; return true;
}
void drone(Turn& t, Enemy& e, Mind& m) {
    if (dives(e) && kamikaze(t, e, m)) return;
    Sim& s = t.s; if (air_in(s, e, t.dt)) return;      // still on its way in from below
    const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const vec3 at = target_point(t, m), to = flat(at - e.pos); const f32 range = length(to); refill(m, e); m.wait -= t.dt; m.step_t += t.dt;
    const bool apart = m.who >= 0 && m.foe < 0 && (m.door >= 0 || outdoors(s, e.pos) != t.out[m.who]);        // one of them inside, the other one outside: first through the door, or it would hang behind the wall over it for ever
    if (m.sees && !apart && range < h.far_m && !dives(e)) {
        const bool hangs = m.step == Step::Lean; if (!hangs) {                              // on the way to the next place
            if (m.goal_t <= 0 || dist_xz(m.look_at, at) > h.far_m) {
                bool ok = false; for (int k = 0; k < 6 && !ok; k++) { const f32 a = yaw_from_dir(-to) + s.rng.range(.45f, 1.5f) * (s.rng.chance(.5f) ? 1.f : -1.f), r = s.rng.range(h.near_m + 1.f, h.best_m + 1.5f); const vec3 q = vec3{at.x, e.pos.y, at.z} + forward_of(a) * r; ok = free_air(s, {e.pos.x, e.pos.y + .15f, e.pos.z}, {q.x, q.y + .15f, q.z}) && !s.world.blocked(q, at, COL_BLOCKS_SIGHT); if (ok) m.look_at = q; }
                if (!ok) m.look_at = e.pos;
                const f32 floor = m.foe < 0 && m.who >= 0 ? t.floor[m.who] : s.nav->floor_y(at), under = floor_under(s, e); const vec3 top{m.look_at.x, over(floor), m.look_at.z}; m.high = !s.world.blocked(top, at, COL_BLOCKS_SIGHT) && free_air(s, m.look_at, top) ? top.y : clampf(e.pos.y, under + 1.35f, std::max(over(under), over(floor)));        // over the shelves, but not where it would lose him by climbing: in a low room it stays down
                m.goal_t = 2.6f;
            }
            m.goal_t -= t.dt; if (dist_xz(m.look_at, e.pos) < .7f || m.goal_t <= 0) { m.step = Step::Lean; m.step_t = 0; m.salvo = 0; }
        }
        const Hands hands = use_gun(t, e, m, at, hangs); if (hands == Hands::Low) set(e, EState::Move);
        fly(t, e, m, hangs ? vec3{} : m.look_at - e.pos, d.speed_run, m.high); if (hangs && ((m.salvo > 0 && m.burst <= 0) || m.step_t > 3.2f)) { m.step = Step::Run; m.goal_t = 0; }
        return;
    }
    m.step = Step::Run; m.goal_t = 0; if (m.burst > 0) m.burst = 0;
    drop_aim(e, m); set(e, EState::Move); const vec3 c = believed(t, e, m); vec3 dir = flat(c - e.pos); const f32 far = length(dir);
    if (m.door >= 0) {                                      // to its door, right through the middle of it, and on until the door lies well behind it
        const DoorState& g = s.doors[m.door]; const vec3 in = forward_of(g.yaw) * -t.w.out_side[m.door], off = flat(e.pos - g.pos); const f32 past = dot(off, in); const vec3 beside = off - in * past; const NavGrid::Flow* f = sim_door_flow(s, m.door);
        if (!f || m.who < 0 || t.out[m.who] || (!outdoors(s, e.pos) && (past > 1.5f || length2(beside) > 16.f))) m.door = -1;
        else if (std::fabs(past) < 1.6f && length2(beside) < 1.f) dir = in * 4.f - beside * 3.f;
        else { const vec3 w = s.nav->flow_dir(*f, feet(e)); dir = length2(w) > .01f ? w * 4.f : -off; }
    }
    if (vec3 way; through_the_air(t, e, m, way)) {
        const vec3 to = way - e.pos; if (length2(flat(to)) > .04f) turn_to(e, yaw_from_dir(to), 4.f, t.dt);
        glance(t, e, m, .9f); e.aim_pitch = -.1f; const f32 l = length(to), run = d.speed_run; e.vel = damp(e.vel, l > .3f ? to * (run / l) : vec3{}, 3.4f, t.dt); const f32 v = length(e.vel); if (v < .01f) return;
        if (const RayHit g = s.world.sphere_cast(e.pos + vec3{0, .15f, 0}, .28f, e.vel / v, v * t.dt + .05f, COL_BLOCKS_MOVE); g.hit) if (const f32 in = dot(e.vel, g.normal); in < 0) e.vel -= g.normal * (in * 1.3f);
        e.pos += e.vel * t.dt; return;
    }
    // He is on another floor: up or down through the open air where there is some. Otherwise along the stairs like everybody, until there is.
    const f32 under = floor_under(s, e), floor = m.door < 0 ? s.nav->floor_y(c) : under; f32 high = over(under); if (std::fabs(floor - under) > 1.3f && free_air(s, e.pos + vec3{0, .15f, 0}, {e.pos.x, over(floor) + .15f, e.pos.z})) high = over(floor);
    m.aisle_t -= t.dt; if (m.door < 0 && (far < 3.f || m.aisle_t > 0 || !free_air(s, e.pos + vec3{0, .15f, 0}, e.pos + vec3{0, .15f, 0} + dir * (std::min(6.f, far) / far)))) { if (m.aisle_t <= 0) m.aisle_t = 1.8f; dir = (m.who >= 0 ? toward(t, e, m, m.who) : dir) * 4.f; }      // straight to where it believes him where the air is free. Else, or when he is not there, along the aisles like everybody, and then for a while: no wavering between the two
    // Right over his head it does not see him: it backs off with its nose towards him, until he is in front of it again.
    const f32 above = e.pos.y - at.y; const bool blind = m.who >= 0 && m.foe < 0 && m.door < 0 && range < 1.7f && above > .3f && above < 2.9f; if (blind) dir = (range > .05f ? to / range : forward_of(e.yaw)) * -4.f;
    turn_to(e, yaw_from_dir(blind ? dir * -1.f : dir), 4.f, t.dt); glance(t, e, m, .9f); e.aim_pitch = -.25f; fly(t, e, m, dir, t.dark && far < 14.f ? d.speed_walk * .8f : d.speed_run, high);
}

// ---- on our side ----
// Whom to shoot: whoever is close to it or to its owner, first those who are shooting at him; not a shield from the front.
// A marksman lies too still for the sensors of a robot dog: it never sees him. And nobody wastes his bullets on the hull of a tank.
static int pick_target(Turn& t, const Enemy& e, const Mind& m, const Player& boss, int owner, f32 reach) {
    Sim& s = t.s; const vec3 eye = eye_of(e); f32 best = 1e9f; int who = -1;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& q = s.enemies[i]; if (!q.hostile() || (q.type == E::Marksman && e.type == E::RoboDog) || q.type == E::Tank) continue; const f32 far = dist(q.pos, e.pos); if (far > reach || dist(q.pos, boss.body.pos) > reach + 6.f) continue; const Mind& o = t.w.minds[i];
        f32 k = far * .6f + dist(q.pos, boss.body.pos) * .7f - (i == m.foe ? 4.f : 0.f) - (o.who == owner && (o.burst > 0 || o.slot == owner || q.state == EState::Aim || q.state == EState::Leap) ? 6.f : 0.f) - (q.type == E::Marksman ? 5.f : 0.f) - (dives(q) || rushes(q) ? 9.f : 0.f) + (q.type == E::Juggernaut ? 4.f : 0.f); if (const int big = q.type == E::Juggernaut || q.type == E::Heavy; !big) for (int j = 0; j < MAX_ENEMIES; j++) k += &s.enemies[j] != &e && s.enemies[j].team == TEAM_PLAYERS && s.enemies[j].alive() && t.w.minds[j].foe == i ? 3.f : 0.f;      /* one after the other, not all of them at the same man */ if ((q.flags & EF_SHIELD_UP) && dot(normalize(flat(e.pos - q.pos)), forward_of(q.yaw)) > .5f) k += 14.f;
        if (k < best && sim_sight(s, eye, q.pos + vec3{0, q.rope_y + edef(q.type).height * .6f, 0})) { best = k; who = i; }
    }
    return who;
}
// The host may allow several of a kind: which one of its owner's is this, and how many are there?
static int rank_of(const Sim& s, const Enemy& e, int& all) { int rank = 0; all = 0; for (const Enemy& q : s.enemies) if (q.alive() && q.team == TEAM_PLAYERS && q.type == e.type && q.owner == e.owner && q.state != EState::Knocked) { all++; rank += q.id < e.id; } return rank; }
void ally(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; int owner = e.owner; if (owner < 0 || owner >= SIM_PLAYERS || !s.players[owner].active || !s.players[owner].alive()) { owner = -1; f32 near = 1e9f; for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].alive()) if (const f32 k = dist(s.players[i].body.pos, e.pos); k < near) { near = k; owner = i; } }      // its owner is gone: it stays with whoever is left
    const bool flies = e.type == E::Drone; const HelperRule rule = helper_rule(s, e); f32& age = pv(s).eh[enemy_index(s, e)].age; if (s.wave.phase == Phase::Fight) age += t.dt;      // its clock only runs while there is a wave
    const f32 left = (f32)rule.minutes * 60.f - age; e.rounds = rule.minutes ? (u16)clampf(std::ceil(left), 1.f, 1000.f) : 0; if (rule.minutes && left <= 0) { helper_spent(s, e); return; }
    if (owner < 0) { set(e, EState::Idle); if (!flies) walk(t, e, m, {}, 0); return; }
    const Player& boss = s.players[owner]; const EnemyDef& d = edef(e.type); m.wait -= t.dt; m.who = owner;
    if (!flies && s.wave.phase == Phase::Prep) e.hp = std::min(e.hp_max, e.hp + e.hp_max * .03f * t.dt);      // in the break it mends itself
    if (m.think_t <= 0) { m.think_t = .2f; const int was = m.foe; m.foe = pick_target(t, e, m, boss, owner, 26.f); if (m.foe != was) m.raise = 0;
        if (flies) for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& q = s.enemies[i]; q.hostile() && !(q.flags & EF_SEEN && pv(s).eh[i].seen_t > .5f) && dist(q.pos, e.pos) < DRONE_EYE_M && sim_sight(s, eye_of(e), q.pos + vec3{0, q.rope_y + edef(q.type).height * .6f, 0})) pv(s).eh[i].seen_t = 1.f; }      // the eye in the air: whoever it sees is on everybody's map
    if (m.foe >= 0 && !s.enemies[m.foe].hostile()) { m.foe = -1; m.burst = 0; }
    const f32 lag = apart(e.pos, {boss.body.pos.x, t.floor[owner], boss.body.pos.z}); vec3 dir{};
    if (m.foe >= 0) {
        Enemy& q = s.enemies[m.foe]; const vec3 at = q.pos + vec3{0, q.rope_y + edef(q.type).height * .6f, 0}, from = eye_of(e) + forward_of(e.yaw) * .3f, to = at - from; turn_to(e, yaw_from_dir(to), 7.f, t.dt); e.aim_yaw = yaw_from_dir(to); e.aim_pitch = pitch_from_dir(to); set(e, m.burst > 0 ? EState::Fire : EState::Aim); m.raise += t.dt;
        const WeaponSlot g = sim_ally_gun(s, e); const WeaponDef& w = wdef(g.id);
        if (m.burst <= 0 && m.rest <= 0 && m.raise > .3f && std::fabs(wrap_pi(e.aim_yaw - e.yaw)) < .25f && !in_line(s, e, at)) { m.burst = w.mode == FireMode::Bolt || w.mode == FireMode::Pump ? 1 : std::clamp(w.cls == WeaponClass::Lmg ? 14 : w.mode == FireMode::Semi ? 3 : flies ? 9 : d.burst, 1, std::max(1, w.mag)); m.shot_t = 0; }
        while (m.burst > 0 && m.shot_t <= 0) {
            const f32 far = length(to); const bool hit = s.rng.chance(helper_hits(rule.aim, clampf(.80f - far * .012f, .3f, .75f))); const vec3 dir1 = normalize(hit ? to : to + vec3{s.rng.range(-.7f, .7f), s.rng.range(-.3f, .5f), s.rng.range(-.7f, .7f)}); e.shot_seq++; m.burst--; m.shot_t += 60.f / clampf(w.rpm, 50.f, 650.f); const f32 way = hit ? far - .4f : 60.f, flew = sim_stray_bullet(s, from, dir1, way); s.emit({Ev::EnemyShot, (i16)e.id, (i16)g.id, 0, from, dir1, flew < way || !hit ? flew : far});
            if (hit && flew >= way && s.enemies[m.foe].hostile()) pv(s).helper = true, sim_hurt_enemy(s, s.enemies[m.foe], weapon_damage(g, far) * (f32)std::max(1, w.pellets) * HELPER_POWER[std::min<int>(rule.power, 3)] * (flies ? .75f * std::pow(std::max(1.f, enemy_hp_scale(std::max(1, s.wave.number), std::max(1, player_count(s)))), .8f) /* it has no gun one could upgrade */ : DOG_HITS), HIT_BODY, at, dir1, e.owner, g.id, (u8)Hurt::Bullet), pv(s).helper = false;
            if (m.burst <= 0) m.rest = flies ? .7f : d.burst_pause * .8f;
        }
    } else { m.burst = 0; m.raise = 0; e.aim_pitch = damp(e.aim_pitch, 0.f, 5.f, t.dt); }
    int all = 1; const int rank = rank_of(s, e, all);
    if (flies) {
        const f32 a = (f32)s.time * .7f + (all > 1 ? TAU * (f32)rank / (f32)all : (f32)e.id);      /* several of them spread around him */ const vec3 spot = boss.body.pos + vec3{std::cos(a), 0, std::sin(a)} * 2.2f, from = e.pos + vec3{0, .15f, 0}; vec3 want = flat(spot - e.pos); const f32 far = length(want), floor = t.floor[owner], under = floor_under(s, e); f32 high = floor + (floor > 1.f ? 2.2f : 2.6f);
        const bool below = std::fabs(floor - under) > 1.3f && !free_air(s, from, {from.x, high + .15f, from.z}); if (below) high = over(under); m.aisle_t -= t.dt;        // he is on another floor with something between them: first out from under it
        if (below || (far > 2.6f && (m.aisle_t > 0 || !free_air(s, from, from + want * (std::min(6.f, far) / far))))) { if (m.aisle_t <= 0) m.aisle_t = 1.f; if (const vec3 w = toward(t, e, m, owner); length2(w) > .01f) want = normalize(w) * 4.f; }      // a wall between them: through the doors and along the aisles, like everybody
        fly(t, e, m, want, 7.f, high); if (m.foe < 0) { set(e, EState::Move); turn_to(e, boss.yaw, 3.f, t.dt); e.aim_yaw = e.yaw; } return;
    }
    // At his heel: behind him to one side, never in front of his gun.
    const vec3 f = forward_of(boss.yaw), r = right_of(boss.yaw), rel = flat(e.pos - boss.body.pos); const f32 ahead = dot(rel, f), aside = dot(rel, r); if (std::fabs(aside) > .3f) m.side = aside > 0 ? 1.f : -1.f;
    const bool in_front = ahead > .3f && std::fabs(aside) < .5f + ahead * .18f && ahead < 9.f; if (lag > (m.foe >= 0 ? 8.f : 3.4f)) m.step = Step::Run; else if (lag < 2.2f) m.step = Step::Hide;
    if (m.step == Step::Run) { dir = toward(t, e, m, owner); const f32 row = (f32)(rank / 2); if (rank > 1 || all > 2) m.side = rank & 1 ? 1.f : -1.f; if (lag < 3.f + row) dir = boss.body.pos - f * (1.3f + 1.1f * row) + r * (m.side * (1.4f + .3f * row)) - e.pos; } else if (in_front) dir = r * m.side + f * -.4f;
    const f32 speed = lag > 7.f ? d.speed_run * 1.3f : lag > 3.f ? d.speed_run * .85f : d.speed_walk * 1.2f; if (m.foe < 0) { if (length2(dir) > .01f) { turn_to(e, yaw_from_dir(dir), 7.f, t.dt); set(e, EState::Move); } else set(e, EState::Idle); e.aim_yaw = e.yaw; }
    walk(t, e, m, dir, speed);
}
} // namespace bf::ai
