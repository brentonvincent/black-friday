// Black Friday - from the vans to a door. Over the lot they go from car to car, crouch behind an engine block, look, and run on. Beside a closed steel door two or three of them line up along the wall;
// one kicks it open and they go in one after the other, each looking into another corner first.
#include "game/ai.h"
namespace bf::ai {
constexpr f32 STACK_M = 9.f, PATIENCE_S = 11.f, IN_GAP_S = .45f, KICK_HIT_S = .34f;           // from here on he goes to the wall beside the door; so long the first one waits for somebody who is on the way; between two who go in; when the boot hits
// A door as somebody outside sees it: which way is out, and a place along the wall (along) and in front of it (across: + outside, - inside).
struct Door { const DoorState& d; vec3 out, side; f32 along(vec3 p) const { return dot(p - d.pos, side); } f32 across(vec3 p) const { return dot(p - d.pos, out); } vec3 at(f32 a, f32 o) const { return d.pos + side * a + out * o; } f32 in_yaw() const { return yaw_from_dir(-out); } };
static Door door_of(const Turn& t, int i) { const DoorState& d = t.s.doors[i]; return {d, forward_of(d.yaw) * t.w.out_side[i], right_of(d.yaw)}; }
static int doorway_at(const Sim& s, vec3 p) { const NavGrid& n = *s.nav; const auto& w = pv(s).doorway; const int i = (int)std::floor((p.x - n.origin.x) / n.cell), k = (int)std::floor((p.z - n.origin.z) / n.cell); return i < 0 || k < 0 || i >= n.w || k >= n.h || w.empty() ? -1 : (int)w[(size_t)(k * n.w + i)] - 1; }
static vec3 stack_place(const Door& w, int k) { const f32 side = k & 1 ? 1.f : -1.f; return w.at(side * (w.d.width * .5f + .66f + .92f * (f32)(k / 2)), .60f); }

// Crews. The rules let everybody arrive alone, each time on another side of the store. Whoever comes shortly after a comrade who is on the way to a closed side door gets out of the same van
// instead, and up to three of them go in there together. As for everybody else: at least 20 m from all players, and out of their sight.
static bool hidden(const Sim& s, vec3 feet, f32 height, f32 wide) {
    if (nearest_player(s, feet) < SPAWN_MIN_DIST + .3f) return false;
    for (const Player& p : s.players) if (p.alive()) { const vec3 eye = p.eye_pos(), to = normalize(flat(feet - eye)), side = vec3{-to.z, 0, to.x} * wide; for (const f32 h : {.12f, .3f, .5f, .72f, .95f}) for (const f32 k : {0.f, 1.f, -1.f}) if (!s.world.blocked(eye, feet + side * k + vec3{0, height * h, 0}, COL_BLOCKS_SIGHT)) return false; }
    return true;
}
void team_up(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; SimPriv& v = pv(s); const int me = enemy_index(s, e), wave = s.wave.number; const f32 r = body_radius(e.type), fast = edef(e.type).speed_run;
    if (!human(e.type) || e.type == E::Marksman || r > .41f || (e.flags & EF_SABOTEUR) || v.eh[me].spawn < 0 || v.def.front > .7f || !s.rng.chance(wave <= 3 ? .4f : .65f)) return;
    int with = -1; f32 least = PATIENCE_S - 1.f; const auto going = [&](int i, int door) { const Enemy& q = s.enemies[i]; return i != me && q.hostile() && human(q.type) && !(q.flags & EF_SABOTEUR) && t.w.minds[i].id == q.id && t.w.minds[i].door == door && (t.w.minds[i].job == Job::Come || t.w.minds[i].job == Job::Stack); };
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const int door = t.w.minds[i].door, from = v.eh[i].spawn; if (door < 0 || !going(i, door) || from < 0 || v.spawns[(size_t)from].kind || s.doors[door].kind != DOOR_STEEL || s.doors[door].want_open || s.doors[door].width < edef(e.type).radius * 2.f + .25f) continue;
        int n = 0; for (int k = 0; k < MAX_ENEMIES; k++) n += going(k, door); if (n > 2) continue;
        const NavGrid::Flow* f = sim_door_flow(s, door); if (!f) continue;
        if (const f32 late = (way_left(s, *f, v.spawns[(size_t)from].pos) - way_left(s, *f, s.enemies[i].pos)) / fast; late < least) { least = late; with = i; }
    }
    if (with < 0) return;
    const SpawnPoint& van = v.spawns[(size_t)v.eh[with].spawn];
    for (int k = 0; k < 10; k++) {
        const int i = s.rng.irange(0, (int)v.spawns.size() - 1); const SpawnPoint& q = k < 2 ? van : v.spawns[(size_t)i]; if (q.kind || q.group != van.group) continue;
        const vec3 at = q.pos + vec3{s.rng.range(-1.1f, 1.1f), 0, s.rng.range(-1.1f, 1.1f)}; if (!s.nav->walkable(at, r) || s.world.blocked(q.pos + vec3{0, .5f, 0}, at + vec3{0, .5f, 0}, COL_BLOCKS_MOVE) || !hidden(s, at, edef(e.type).height, r)) continue;
        bool room = true; for (const Enemy& o : s.enemies) room &= &o == &e || !o.alive() || dist_xz(o.pos, at) > r + body_radius(o.type) + .1f; if (!room) continue;
        e.pos = {at.x, s.nav->floor_y(at), at.z}; e.yaw = e.aim_yaw = q.yaw; m.body.pos = m.mark = e.pos; v.eh[me].last_pos = e.pos; v.eh[me].spawn = (int)(&q - v.spawns.data()); v.closest_spawn = std::min(v.closest_spawn, nearest_player(s, e.pos)); m.door = e.door = t.w.minds[with].door; return;
    }
}

// The next car on the way: nearer to the door than here, with its body between him and the store.
int next_car(Turn& t, const Enemy& e, const Mind& m, const NavGrid::Flow& f, f32 left) {
    Sim& s = t.s; f32 best = 1e9f; int found = -1; const vec3 danger = m.open || m.sees ? m.known : s.doors[std::max<int>(0, m.door)].pos;
    for (const int i : t.w.lot) {
        const Spot& c = t.w.spots[(size_t)i]; const f32 run = dist_xz(c.pos, e.pos); if (run > 14.f || run < 2.f || i == m.spot || c.bad > t.now) continue;
        if (c.by && c.by != e.id && s.enemies[c.slot].id == c.by && s.enemies[c.slot].alive() && t.w.minds[c.slot].spot == i) continue;
        const f32 then = way_left(s, f, c.pos); if (then > left - 3.f || std::fabs(wrap_pi(yaw_from_dir(danger - c.pos) - c.yaw)) > 1.15f) continue;
        if (const f32 k = then + run * 1.05f + s.rng.range(0, 6.f); k < best) { best = k; found = i; }
    }
    return found;
}

static void through(Turn& t, Enemy& e, Mind& m, const Door& w, f32 speed) {                  // straight through the opening, wherever he stands in front of it
    const f32 along = w.along(e.pos), across = w.across(e.pos), free = w.d.width * .5f - body_radius(e.type), room = std::max(0.f, free - .08f); const bool beside = std::fabs(along) > free;
    const vec3 to = w.at(clampf(along, -room, room), beside && across > .2f ? std::min(.9f, across) : -1.2f) - e.pos; moves(e, m); face(t, e, to, 8.f); glance(t, e, m, .5f); walk(t, e, m, to, speed);
}

bool arrive(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; if (m.door < 0 || m.door >= s.door_count) return false;
    const Door w = door_of(t, m.door); const DoorState& d = w.d; const EnemyDef& def = edef(e.type); const bool out = outdoors(s, e.pos), frame = doorway_at(s, e.pos) == m.door;
    if (!out && !(frame && w.across(e.pos) > -.35f)) {             // he is in: first a look into the corner nobody has looked into yet
        leave_spot(t, m); int n = 0; for (int i = 0; i < MAX_ENEMIES; i++) n += s.enemies[i].hostile() && t.w.minds[i].corner_t > 0; m.door = -1; m.place = -1; m.job = Job::Hunt; m.goal_t = 0; m.corner_t = 1.f; m.corner = n & 1 ? -1.f : 1.f; return false;
    }
    if (m.who >= 0 && t.out[m.who]) { leave_spot(t, m); m.door = -1; m.place = -1; m.job = Job::Hunt; m.goal_t = 0; return false; }      // the fight is out here
    const NavGrid::Flow* f = sim_door_flow(s, m.door); if (!f) { m.door = -1; return false; }
    const f32 left = way_left(s, *f, e.pos); const bool steel = d.kind == DOOR_STEEL, shut = steel && d.open < .6f, slow = e.type == E::Heavy || e.type == E::Juggernaut || e.type == E::Riot, dog = e.type == E::Dog || rushes(e) /* nobody he would wait for */; const f32 run = rushes(e) ? MANIAC_RUN : def.speed_run;
    flag(e, EF_CROUCH, false); m.job_t += t.dt;

    // ---- the last meters: a closed steel door ----
    if (m.job == Job::Kick) {
        if (!shut) { m.job = Job::Come; }
        else if (e.state == EState::Melee) { turn_to(e, w.in_yaw(), 9.f, t.dt); e.aim_yaw = e.yaw; walk(t, e, m, e.state_t > KICK_HIT_S ? -w.out : vec3{}, 2.4f); if (e.state_t > 1.1f) set(e, EState::Move); return true; }      // the boot hits, then he pushes on: the rules open the door when somebody walks into it
        else {
            const vec3 at = w.at(clampf(w.along(e.pos), -.15f, .15f), .80f), to = flat(at - e.pos); const f32 far = length(to); moves(e, m);
            if (far > 1.6f) { vec3 dir{}; go(t, e, m, at, .3f, dir); m.job_t = 0; face(t, e, dir); e.aim_yaw = e.yaw; walk(t, e, m, dir, slow ? def.speed_walk : 2.6f); return true; }      // no room beside the door: he comes straight from the yard
            turn_to(e, w.in_yaw(), 7.f, t.dt); e.aim_yaw = e.yaw; if (far < .16f || m.job_t > 2.f) { set(e, EState::Melee); say(t, e, m, Voice::Attack, 3.f); walk(t, e, m, {}, 0); } else walk(t, e, m, to, std::min(2.2f, .6f + far * 3.f));
            return true;
        }
    }
    if (steel && (shut || m.job == Job::Stack) && !dog && left < STACK_M) {
        if (m.job != Job::Stack) { leave_spot(t, m); m.job = Job::Stack; m.job_t = 0; m.place = -1; m.wait = -1; }
        if (m.place < 0) {                                  // the free place nearest to the door
            u32 used = 0; for (int i = 0; i < MAX_ENEMIES; i++) if (const Mind& o = t.w.minds[i]; s.enemies[i].hostile() && &o != &m && o.door == m.door && o.job == Job::Stack && o.place >= 0) used |= 1u << o.place;
            const int first = w.along(e.pos) > 0 ? 1 : 0; for (int k = 0; k < 6 && m.place < 0; k++) { const int p = k ^ first; const vec3 at = stack_place(w, p); if (!(used >> p & 1) && s.nav->walkable(at, body_radius(e.type) - .03f) && outdoors(s, at)) m.place = (i8)p; }
            if (m.place < 0) m.place = 7;                   // no room at the wall: he takes the door himself
        }
        const vec3 at = m.place < 6 ? stack_place(w, m.place) : e.pos; const bool there = dist_xz(at, e.pos) < .35f;
        int here = 0, coming = 0, rank = 0; f32 longest = m.job_t; for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& q = s.enemies[i]; const Mind& o = t.w.minds[i]; if (!q.hostile() || &q == &e || o.door != m.door || q.type == E::Dog) continue; if (o.job == Job::Stack && o.place < 6 && o.place >= 0 && dist_xz(stack_place(w, o.place), q.pos) < .5f) { here++; rank += o.place < m.place; longest = std::max(longest, o.job_t); } else if (o.job != Job::Kick && way_left(s, *f, q.pos) < 50.f) coming++; }
        if (!shut) {                                        // it is open: in, one after the other
            if (m.wait < 0) m.wait = .12f + IN_GAP_S * (f32)rank;
            m.wait -= t.dt;
            if (m.wait <= 0) { m.job = Job::Come; through(t, e, m, w, def.speed_run * .8f); return true; }
        } else if (there || m.place >= 6) {
            const bool kicker = std::none_of(std::begin(t.w.minds), std::end(t.w.minds), [&](const Mind& o) { return o.job == Job::Kick && o.door == m.door && s.enemies[&o - t.w.minds].hostile(); }) && rank == 0;
            if (kicker && (here >= 2 || m.place >= 6 || (longest > .8f && coming == 0) || longest > PATIENCE_S)) { m.job = Job::Kick; m.job_t = 0; m.place = -1; return true; }
        }
        vec3 dir{}; const bool arrived = there || m.place >= 6 || go(t, e, m, at, .3f, dir); if (arrived) set(e, EState::Idle); else moves(e, m);
        if (arrived) { settle(e, yaw_from_dir(d.pos - e.pos), 6.f, 0, 8.f, t.dt); e.aim_pitch = -.1f; const vec3 back = flat(at - e.pos); walk(t, e, m, length(back) > .12f ? back : vec3{}, .8f); } else { face(t, e, dir); glance(t, e, m, .3f); walk(t, e, m, dir, slow ? def.speed_walk : def.speed_run * .7f); }
        return true;
    }
    if (left < 2.2f || frame) { m.job = Job::Come; leave_spot(t, m); through(t, e, m, w, slow ? def.speed_walk * 1.1f : dog ? run : def.speed_run * .85f); return true; }

    // ---- across the lot ----
    if (m.lure && m.odd_t > 0 && m.fooled < 3.f && !m.sees && human(e.type)) { m.fooled += t.dt; set(e, EState::Idle); face(t, e, m.odd - e.pos, 5.f); aim_at(t, e, m.odd, 5.f); walk(t, e, m, {}, 0); return true; }      // a car howls: what is that?
    m.job = Job::Come; const bool sneaks = !slow && !dog && (m.careful || m.open);
    if (m.spot >= 0) {
        const Spot& c = t.w.spots[(size_t)m.spot]; vec3 dir{}; m.step_t += t.dt;
        if (m.step == Step::Run) {
            if (go(t, e, m, c.pos, .4f, dir)) { m.step = Step::Hide; m.step_t = 0; m.wait = m.open ? s.rng.range(.7f, 1.7f) : s.rng.range(.35f, 1.f); }       // long enough that one sees him duck
            else if (m.step_t > 5.f) { t.w.spots[(size_t)m.spot].bad = t.now + 8.; leave_spot(t, m); }
            moves(e, m); face(t, e, dir, 7.f); glance(t, e, m, .8f); walk(t, e, m, dir, def.speed_run); return true;
        }
        m.wait -= t.dt; set(e, EState::Cover); flag(e, EF_CROUCH, c.low); const vec3 look = (m.open || m.sees ? m.known : d.pos) - e.pos; settle(e, c.yaw, 6.f, clampf(wrap_pi(yaw_from_dir(look) - c.yaw), -1.2f, 1.2f), 6.f, t.dt); e.aim_pitch = 0;
        const vec3 back = flat(c.pos - e.pos); walk(t, e, m, length(back) > .15f ? back : vec3{}, .8f); if (m.wait <= 0) { t.w.spots[(size_t)m.spot].bad = t.now + 2.; leave_spot(t, m); } return true;
    }
    if (sneaks && left > 9.f && (m.path_t -= t.dt) <= 0) { m.path_t = .4f; if (const int c = next_car(t, e, m, *f, left); c >= 0) { take_spot(t, e, m, c); return true; } }
    vec3 dir = along(t, e, m, *f); if (body_radius(e.type) > .41f && !go(t, e, m, w.at(0, .9f), .5f, dir)) {}       // the ways to the doors are made for normal people: a big one looks for his own
    moves(e, m); face(t, e, dir); glance(t, e, m, .7f);
    f32 speed = slow ? def.speed_walk * 1.25f : dog ? run * .8f : def.speed_run * (m.open ? 1.f : .88f);
    // Nobody pushes into a doorway that is full: with somebody close in front he slows down.
    for (const Enemy& q : s.enemies) if (&q != &e && q.hostile() && q.type != E::Drone) { const vec3 a = flat(q.pos - e.pos); const f32 l = length(a); if (l < 1.7f && dot(a, dir) > l * .8f && left < 12.f) speed *= .72f; }
    walk(t, e, m, dir, speed); return true;
}
} // namespace bf::ai
