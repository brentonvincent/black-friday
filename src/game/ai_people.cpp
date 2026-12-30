// Black Friday - everybody on two legs. Each type asks for another answer:
//   Looter       runs at you, shoots early and badly, loses his nerve when he is hurt and alone
//   Assault      from cover to cover, leans out, one keeps you busy while another comes round the side, reloads out of sight
//   Specialist   smoke between you and him, then through it at a run; or slips away to a breaker panel
//   Marksman     a long view, a red beam that freezes a moment before the shot, never twice from the same place for long
//   Riot         shield up while he comes, open while he shoots, turns slowly, strikes with the shield up close
//   Heavy        spins up, long bursts at a walk, swings slowly, needs forever to change the belt
//   Handler      stays back and sends his dogs
//   Paratrooper  helpless on the rope, runs for cover first, then like Assault
//   Juggernaut   walks. Falls to one knee when a layer of his armor breaks or when he takes a lot at once
#include "game/ai.h"
namespace bf::ai {
static f64 quiet_for(const Turn& t, const Mind& m) { return t.now - m.known_at; }
static int mates(const Turn& t, const Enemy& e, f32 r) { int n = 0; for (const Enemy& q : t.s.enemies) n += &q != &e && q.hostile() && human(q.type) && dist(q.pos, e.pos) < r; return n; }
static int flankers(const Turn& t, int pid) { int n = 0; for (int i = 0; i < MAX_ENEMIES; i++) n += t.s.enemies[i].hostile() && t.w.minds[i].flanks && t.w.minds[i].who == pid; return n; }
static void stand(Turn& t, Enemy& e, Mind& m) { walk(t, e, m, {}, 0); }
static void to_hunt(Turn& t, Enemy& e, Mind& m) { leave_spot(t, m); flag(e, EF_CROUCH, false); if (m.burst <= 0) drop_aim(e, m); m.job = m.door >= 0 ? Job::Come : Job::Hunt; m.goal_t = 0; m.wait = 0; m.job_t = 0; m.flanks = false; }

// ---- looking for a player ----
void hunt(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const vec3 c = believed(t, e, m); const f32 far = apart(e.pos, c); const bool fresh = quiet_for(t, m) < 3.; vec3 dir{}; m.job_t += t.dt; m.goal_t -= t.dt; flag(e, EF_CROUCH, false);
    if (m.goal_t <= 0 || apart(c, m.center) > 8.f) {      // a new idea where he is: come from a side that is still free
        m.center = c; m.stage = 0; m.wait = 0; m.goal_t = s.rng.range(6.f, 9.f); if (!last_ones(t) && likes_heights(e) && perch_point(t, e, m, c, m.look_at)) m.goal_t += 8.f; else if (!last_ones(t) && likes_edges(s, e) && rim_point(t, e, m, c, m.look_at)) m.goal_t += 6.f; else if (far < 9.f || last_ones(t) || !approach_point(t, e, m, c, std::min(habit(e).best_m, far * .7f), m.look_at)) { m.look_at = c; m.stage = 1; }
    }
    if (m.odd_t > 0 && m.lure && quiet_for(t, m) > 1.2) {   // a car howls: over there, slowly, eyes on it
        if (go(t, e, m, m.odd, 4.f, dir)) dir = {};
        const vec3 to = m.odd - e.pos; set(e, length2(dir) > .01f ? EState::Move : EState::Idle); face(t, e, to, 5.f); m.glance = 0; aim_at(t, e, m.odd, 5.f); walk(t, e, m, dir, d.speed_walk); return;
    }
    const bool peers = m.notice > .1f && !m.sees && m.who >= 0 && m.odd_t <= 0; m.peer_t = m.peer_t < 0 ? std::min(0.f, m.peer_t + t.dt) : peers ? m.peer_t + t.dt : std::max(0.f, m.peer_t - .5f * t.dt); if (m.peer_t > 1.8f) m.peer_t = -4.f;
    if (peers && m.peer_t >= 0) {                           // was there somebody? He stops and looks again, but not for ever: then he goes and sees for himself
        set(e, EState::Idle); turn_to(e, yaw_from_dir(s.players[m.who].body.pos - e.pos), 5.f, t.dt); m.glance = damp(m.glance, 0.f, 8.f, t.dt); e.aim_yaw = wrap_pi(e.yaw + m.glance); stand(t, e, m); return;
    }
    if (!knows(t, e, m)) { const f32 calm = t.dark ? .8f : 1.f; search(t, e, m, lerpf(d.speed_walk, d.speed_run, .28f) * calm, lerpf(d.speed_walk, d.speed_run, .62f) * calm, 6.f); return; }
    if (m.square >= 0) { m.square = -1; m.goal_t = 0; m.wait = 0; }                         // now he knows more: over there
    if (m.wait > 0) {                                       // stands for a moment and looks around
        m.wait -= t.dt; set(e, EState::Idle); glance(t, e, m, 1.2f); if (std::fabs(m.glance) > .8f) turn_to(e, e.aim_yaw, 1.5f, t.dt); stand(t, e, m); return;
    }
    if (go(t, e, m, m.look_at, .8f, dir)) {
        if (++m.stage == 1) m.look_at = c; else { const f32 a = s.rng.range(0, TAU), r = s.rng.range(3.f, 9.f); m.look_at = s.nav->nearest(c + vec3{std::cos(a) * r, 0, std::sin(a) * r}, body_radius(e.type)); m.wait = s.rng.range(.3f, 1.f); }
    }
    const bool careful = far < 16.f && (!fresh || t.dark) && !last_ones(t); f32 speed = careful ? d.speed_walk * (t.dark ? 1.15f : 1.4f) : d.speed_run * (far > 20.f ? 1.f : .8f); if (m.odd_t > 0 && !m.alert) speed = d.speed_walk;
    moves(e, m); face(t, e, dir); glance(t, e, m, careful ? 1.15f : .7f); walk(t, e, m, dir, speed);
}

// Somebody's sights rest on him.
static f32 l2_off(f32 l, f32 a) { return std::sqrt(std::max(0.f, l * l - a * a)); }       // how far beside a line something is
static bool aimed_at(const Turn& t, const Enemy& e, const Mind& m) {
    if (t.skill < .8f || m.who < 0 || !m.sees) return false;
    const Player& p = t.s.players[m.who]; const vec3 to = eye_of(e) - vec3{0, .4f, 0} - p.eye_pos(); const f32 l = length(to), a = dot(to, p.look()); return a > 0 && l2_off(l, a) < .45f;
}

// The player he is after stands on another floor than he does.
static bool storeys(const Turn& t, const Enemy& e, const Mind& m) { return m.who >= 0 && m.foe < 0 && std::fabs(t.floor[m.who] - stands_on(t.s, e)) > 1.3f; }

// ---- in the open: shoots, keeps moving, comes closer until `stop` ----
static void open_fight(Turn& t, Enemy& e, Mind& m, f32 stop) {
    const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const vec3 at = target_point(t, m), to = flat(at - e.pos); const f32 range = length(to); flag(e, EF_CROUCH, m.press > .8f && m.burst <= 0); if (m.press > .8f) m.stage_t = std::min(m.stage_t, .2f); vec3 dir{}; f32 speed = d.speed_walk;
    m.step_t += t.dt; if (m.step_t > 1.1f && t.s.rng.chance(t.dt * .7f)) { m.side = -m.side; m.step_t = 0; }
    const bool aimed = aimed_at(t, e, m);                   // he looks into a gun: from wave 6 on he does not stand still for that
    if (aimed && m.step_t > .55f && t.s.rng.chance(t.dt * 3.f)) { m.side = -m.side; m.step_t = 0; }
    if (e.state == EState::Reload) { if (reloading(t, e, m)) { aim_at(t, e, at, h.swing); dir = sidestep(t, e, m, to, range < h.best_m ? .8f : 0.f); walk(t, e, m, dir, d.speed_walk * 1.2f); return; } }
    if (m.mag <= 0) { start_reload(t, e, m); return; }
    const Hands hands = use_gun(t, e, m, at, m.sees && range < h.far_m + 1.f && (m.open || m.foe >= 0 || !from_hip(e.type)));
    if (range > h.far_m) { dir = m.who >= 0 ? toward(t, e, m, m.who) : to; speed = d.speed_run; if (hands == Hands::Low) moves(e, m); }
    else if (range > stop || (m.lost >= 3 && (range > 1.6f || storeys(t, e, m)))) { dir = m.who >= 0 ? toward(t, e, m, m.who) : to; speed = hands == Hands::Burst ? d.speed_walk * .55f : lerpf(d.speed_walk, d.speed_run, .35f); }
    else { dir = sidestep(t, e, m, to, range < h.near_m ? 1.2f : 0.f); speed = hands == Hands::Burst ? d.speed_walk * .4f : d.speed_walk * (aimed ? 1.6f : 1.1f); }
    if (hands == Hands::Low && e.state != EState::Reload) moves(e, m);
    walk(t, e, m, dir, speed);
}

// He sees them for the first time: stops, brings the gun up, shouts. In the first waves he stays there until his first burst is out. Whoever comes behind the others closes up, so that they stand side by side.
static bool surprised(Turn& t, Enemy& e, Mind& m) {
    if (!m.sees || (m.startle <= 0 && !(t.skill < .8f && m.bursts < 1 && m.see_t < 2.6f && m.hurt_t > .4f && m.mag > 0))) return false;
    const vec3 at = target_point(t, m); const Hands h = use_gun(t, e, m, at, dist_xz(at, e.pos) < habit(e).far_m + 1.f); if (h == Hands::Low) set(e, EState::Aim);
    f32 back = 0; const f32 range = dist_xz(at, e.pos); for (const Enemy& q : t.s.enemies) if (&q != &e && q.hostile() && human(q.type) && dist_xz(q.pos, e.pos) < 5.f) back = std::max(back, range - dist_xz(q.pos, at));
    walk(t, e, m, back > .4f && h != Hands::Burst && range > 5.f ? at - e.pos : vec3{}, std::min(1.f, back) * 2.f); return true;
}

// ---- away from him, out of sight ----
static bool start_flee(Turn& t, Enemy& e, Mind& m, f32 reach, f32 stay) {
    const f32 far = dist_xz(m.known, e.pos); Want q; q.target = m.known; q.reach = reach; q.near_m = std::max(5.f, far * .75f); q.best_m = far + 5.f; q.far_m = 80.f; q.shoot = false; q.out = outdoors(t.s, e.pos); const int c = pick_spot(t, e, m, q); if (c < 0) return false;
    take_spot(t, e, m, c); m.job = Job::Flee; m.job_t = 0; m.wait = stay; m.flanks = false; drop_aim(e, m); return true;
}
static void flee(Turn& t, Enemy& e, Mind& m) {
    if (m.spot < 0) { to_hunt(t, e, m); return; }
    const Spot& c = t.w.spots[(size_t)m.spot]; vec3 dir{}; m.job_t += t.dt;
    if (m.step == Step::Run) {
        if (go(t, e, m, c.pos, .4f, dir)) { m.step = Step::Hide; m.step_t = 0; } else if (m.job_t > 6.f) { to_hunt(t, e, m); return; }
        moves(e, m); flag(e, EF_CROUCH, false); face(t, e, dir, 8.f); glance(t, e, m, .3f); walk(t, e, m, dir, edef(e.type).speed_run * 1.05f); return;
    }
    flag(e, EF_CROUCH, c.low); m.step_t += t.dt; const vec3 back = flat(c.pos - e.pos); const f32 wall = std::fabs(wrap_pi(yaw_from_dir(m.known - c.pos) - c.yaw));
    if (e.state == EState::Reload) reloading(t, e, m); else if (m.mag < std::max(1, wdef(e.gun).mag) / 2) start_reload(t, e, m); else set(e, EState::Cover);
    settle(e, c.yaw, 7.f, 0, 8.f, t.dt); walk(t, e, m, length(back) > .15f ? back : vec3{}, .9f); if (e.state != EState::Reload) m.wait -= t.dt;
    if (m.wait <= 0 || (m.sees && (wall > 1.3f || dist_xz(m.known, e.pos) < 4.f))) to_hunt(t, e, m);
}

// ---- a place to fight from ----
static bool find_post(Turn& t, Enemy& e, Mind& m, f32 best, f32 reach, f32 ring = 99) {
    const Habit& h = habit(e); Want q; q.target = m.sees && m.who >= 0 ? t.s.players[m.who].body.pos : m.known; q.reach = reach; q.near_m = h.near_m; q.best_m = best; q.far_m = h.far_m; q.ring = ring; q.out = outdoors(t.s, e.pos); const int c = pick_spot(t, e, m, q); if (c < 0) return false;
    take_spot(t, e, m, c); m.job = Job::Post; m.job_t = 0; m.stay = t.s.rng.irange(2, 4) + 3 * t.w.spots[(size_t)c].rim; m.ring = yaw_from_dir(t.w.spots[(size_t)c].pos - q.target); return true;
}
// Runs to it, hides, leans out, shoots, hides again. False: he has left it (it is no good any more, or there is nobody to shoot at).
bool post(Turn& t, Enemy& e, Mind& m) {
    if (m.spot < 0) { to_hunt(t, e, m); return false; }
    Sim& s = t.s; Spot& c = t.w.spots[(size_t)m.spot]; const Habit& h = habit(e); const EnemyDef& d = edef(e.type); const bool sniper = e.type == E::Marksman; const vec3 at = target_point(t, m); const f32 range = dist_xz(at, e.pos), wall = std::fabs(wrap_pi(yaw_from_dir(at - c.pos) - c.yaw)); const f64 quiet = quiet_for(t, m); vec3 dir{}; m.step_t += t.dt; m.job_t += t.dt;
    auto quit = [&] { c.bad = t.now + 6.; to_hunt(t, e, m); return false; };
    if (m.step == Step::Run) {
        if (m.sees && range < std::max(3.5f, h.near_m * .7f)) return quit();                // too late, he is here
        if (go(t, e, m, c.pos, .35f, dir)) { m.step = Step::Hide; m.step_t = 0; m.wait = s.rng.range(.2f, .8f) / t.skill; }
        else if (m.step_t > (sniper ? 30.f : 5.5f) || (wall > 1.5f && (!sniper || m.sees)) || m.stuck >= (sniper ? 6 : 2)) { m.stage_t = 3.f; return quit(); }
        flag(e, EF_CROUCH, false); moves(e, m); face(t, e, dir, 8.f); m.glance = damp(m.glance, clampf(wrap_pi(yaw_from_dir(at - e.pos) - e.yaw), -1.2f, 1.2f), 7.f, t.dt); e.aim_yaw = wrap_pi(e.yaw + m.glance); walk(t, e, m, dir, d.speed_run); return true;
    }
    if (wall > (c.rim ? 1.9f : 1.4f) || (m.sees && range < 3.6f && !sniper) || (!sniper && quiet > 4.5 && m.step_t > 1.f)) return quit();
    const vec3 out = lean_place(c), place = m.step == Step::Lean ? out : c.pos, back = flat(place - e.pos); const f32 off = length(back); const vec3 feet = off > .07f ? back : vec3{}; const f32 pace = std::min(2.1f, .5f + off * 4.f);
    if (m.step == Step::Hide) {
        flag(e, EF_CROUCH, c.low); settle(e, c.yaw, 7.f, clampf(wrap_pi(yaw_from_dir(at - e.pos) - c.yaw), -.9f, .9f), 9.f, t.dt); e.aim_pitch = damp(e.aim_pitch, 0.f, 6.f, t.dt); m.burst = 0; m.raise = 0; walk(t, e, m, feet, pace);
        if (e.state == EState::Reload) { reloading(t, e, m); return true; }
        if (m.mag < std::min(d.burst, std::max(1, wdef(e.gun).mag)) || (m.mag <= wdef(e.gun).mag / 3 && !sniper && s.rng.chance(t.dt * .6f))) { start_reload(t, e, m); return true; }
        set(e, EState::Cover); if (m.press < .5f) m.wait -= t.dt;                           // as long as a machine gun hammers at his corner he stays behind it
        if (m.turns >= m.stay && m.wait <= .2f) return quit();                              // long enough at one place
        if (m.wait <= 0 && (m.who < 0 || turn_free(t, m, m.who) || m.step_t > 3.5f)) { m.step = Step::Lean; m.step_t = 0; m.salvo = 0; m.plan = s.rng.chance(.35f) ? 2 : 1; }
        return true;
    }
    // Lean: out of the corner or up from behind it
    flag(e, EF_CROUCH, false); const bool ready = c.low || off < .3f, busy = e.type == E::Assault || e.type == E::Paratrooper || e.type == E::Handler, blind = !m.sees && quiet < 3.5 && m.step_t > .8f && busy && t.skill > .7f && (e.id + m.turns) % 2 == 0;
    const Hands hands = use_gun(t, e, m, at, ready && (m.sees || blind || (sniper && m.raise > 0)), blind); if (hands == Hands::Low) { set(e, EState::Aim); }
    walk(t, e, m, feet, pace); const f32 patience = sniper ? 7.f : 1.9f; if (m.sees) m.lost_t = 0; else m.lost_t += t.dt;
    const bool hit = (m.hurt_t < .06f && m.step_t > .25f) || (m.press > .9f && m.burst <= 0), done = m.salvo >= m.plan, waits = !sniper && m.burst <= 0 && m.raise > h.raise_s + 1.f && m.rest < -1.f && m.sees && m.who >= 0 && !turn_free(t, m, m.who), bored = m.burst <= 0 && (waits || m.lost_t > patience || m.step_t > (sniper ? 11.f : 5.5f)), empty = m.mag <= 0 && m.burst <= 0;
    if (hit || (done && m.burst <= 0) || bored || empty || m.lost >= 3) {        // back behind it; for good when this place shows him nobody or stops his bullets
        m.vainly |= sniper && bored && !m.sees; m.step = Step::Hide; m.step_t = 0; m.turns++; m.lost_t = 0; m.wait = s.rng.range(.6f, 1.5f) / t.skill * (hit ? 1.4f : 1.f); if (m.lost >= 3) { m.lost = 0; m.turns = 99; } else if (bored && !m.salvo && m.blind_t > patience) m.turns = 99; drop_aim(e, m); if (sniper && hit) m.turns = 99;
    }
    return true;
}

// ---- round the back ----
// One of his own stands in his line of fire and stays there, as behind a wall of shields in a narrow aisle: he turns round, runs to the other side of the player and comes from there. Nobody who has not a single round left can hold a whole crew off with a knife.
static bool round_them(Turn& t, Enemy& e, Mind& m) {
    if (m.shut_t < 2.2f || m.who < 0 || m.foe >= 0 || m.door >= 0 || m.burst > 0 || e.state == EState::Reload) return false;
    Sim& s = t.s; m.shut_t = 0; if (s.rng.chance(.35f)) return false;                       // not all of them in the same moment
    const vec3 c = s.players[m.who].body.pos; const f32 r = body_radius(e.type), mine = yaw_from_dir(e.pos - c); f32 best = 1e9f; vec3 to; const bool out = outdoors(s, c);
    for (int i = 0; i < 16; i++) {
        const f32 a = mine + (f32)i * TAU / 16.f, turn = std::fabs(wrap_pi(a - mine)); if (turn < .9f) continue;
        for (const f32 far : {5.f, 9.f}) { const vec3 at = c + forward_of(a) * far, q = s.nav->nearest(at, r); if (dist_xz(q, at) > 2.5f || outdoors(s, q) != out || !sim_sight(s, q + vec3{0, 1.5f, 0}, c + vec3{0, 1.2f, 0})) continue; const f32 k = dist_xz(e.pos, q) - turn * 5.f + s.rng.range(0, 6.f); if (k < best) { best = k; to = q; } }
    }
    if (best > 1e8f) return false;
    leave_spot(t, m); drop_aim(e, m); m.job = Job::Round; m.job_t = 0; m.look_at = to; m.ring = yaw_from_dir(to - c); m.flanks = true; m.vain = 0; m.jam_t = 8.f; m.path_t = 0; m.goal = {0, -99, 0}; flag(e, EF_CROUCH, false); say(t, e, m, Voice::Attack, 4.f); return true;
}
static bool goes_round(Turn& t, Enemy& e, Mind& m) {         // false: he is there, or he sees his man and nobody is in the way any more
    m.job_t += t.dt; m.jam_t = 8.f; vec3 dir{}; if (m.job_t > 14.f || m.who < 0 || (m.job_t > 1.f && m.sees && !in_line(t.s, e, target_point(t, m))) || go(t, e, m, m.look_at, 1.f, dir)) { m.jam_t = 0; to_hunt(t, e, m); return false; }
    moves(e, m); face(t, e, dir, 8.f); m.glance = 0; e.aim_yaw = e.yaw; walk(t, e, m, dir, edef(e.type).speed_run); return true;
}

// ---- straight at him ----
static bool floored(const Turn& t, const Enemy& e, const Mind& m) { return m.who >= 0 && m.foe < 0 && t.s.players[m.who].stance == Stance::Downed && knows(t, e, m); }       // the player he is after lies on the floor
static void start_push(Turn& t, Enemy& e, Mind& m, f32 seconds, f32 stop) { leave_spot(t, m); m.job = Job::Push; m.job_t = 0; m.wait = seconds; m.stop = stop; m.vain = 0; m.flanks = false; flag(e, EF_CROUCH, false); say(t, e, m, Voice::Attack, 3.f); }
static bool push(Turn& t, Enemy& e, Mind& m) {
    m.job_t += t.dt; const vec3 at = target_point(t, m); const f32 range = dist_xz(at, e.pos); if (m.job_t > m.wait || m.who < 0 || (range < m.stop && !m.sees)) { to_hunt(t, e, m); return false; }
    if (const Habit& h = habit(e); m.sees && range < (h.far_m < 14.f ? h.far_m : std::max(h.best_m, m.stop + 4.f))) { open_fight(t, e, m, m.stop); return true; }
    vec3 dir{}; if (m.sees || quiet_for(t, m) < 2. || last_ones(t)) dir = toward(t, e, m, m.who); else if (go(t, e, m, m.known, 1.2f, dir)) { to_hunt(t, e, m); return false; }      // he runs to where he last saw him, not after somebody he does not see
    moves(e, m); face(t, e, dir, 8.f); m.glance = 0; e.aim_yaw = e.yaw; walk(t, e, m, dir, edef(e.type).speed_run * 1.05f); return true;
}

// The player's magazine is out: one of the bold ones uses that. Never in the first waves, and never two at a time.
static bool rush(Turn& t, Enemy& e, Mind& m, f32 range) {
    if (t.skill < .8f || m.who < 0 || m.nerve < .45f || range < 5.f || range > 17.f || m.burst > 0) return false;
    const Player& p = t.s.players[m.who]; if ((p.act != Act::Reload && p.act != Act::ReloadEmpty) || p.act_t > .5f || m.wait_rush > t.now) return false;
    m.wait_rush = t.now + 6.; if (!t.s.rng.chance(.5f)) return false;
    for (int i = 0; i < MAX_ENEMIES; i++) if (t.s.enemies[i].hostile() && t.w.minds[i].job == Job::Push && t.w.minds[i].who == m.who) return false;
    start_push(t, e, m, t.s.rng.range(2.6f, 3.8f), 3.6f); return true;
}

// ---- smoke ----
static bool smoke(Turn& t, Enemy& e, Mind& m) {              // the can leaves his hand .68 s after he reaches for it
    Sim& s = t.s; const vec3 at = m.known; const f32 range = dist_xz(at, e.pos);
    if (m.throw_t < 0) {
        if (m.smoke_t > 0 || m.burst > 0 || quiet_for(t, m) > 4. || range < 8.f || range > 25.f || outdoors(s, e.pos) || s.world.ray(eye_of(e), {0, 1, 0}, 1.6f, COL_BLOCKS_MOVE).hit) return false;
        const vec3 land = e.pos + flat(at - e.pos) * .62f; if (!s.nav->straight(e.pos, land, .2f) && s.world.blocked(eye_of(e) + vec3{0, .9f, 0}, land + vec3{0, 2.4f, 0}, COL_BLOCKS_MOVE)) { m.smoke_t = 1.5f; return false; }
        m.throw_t = 0; m.look_at = land; leave_spot(t, m); flag(e, EF_CROUCH, false); drop_aim(e, m); set(e, EState::Throw); return true;
    }
    const f32 before = m.throw_t; m.throw_t += t.dt; set(e, EState::Throw); face(t, e, m.look_at - e.pos, 7.f); e.aim_yaw = e.yaw; stand(t, e, m);
    if (before < .68f && m.throw_t >= .68f) { const vec3 from = eye_of(e) + forward_of(e.yaw) * .4f + vec3{0, .15f, 0}, way = m.look_at - from; const f32 fly = .95f; vec3 v = way / fly; v.y = (way.y + .5f * GRAVITY * fly * fly) / fly; sim_throw(s, ProjKind::SmokeCan, from, v, -1, 1.5f, 0); s.emit({Ev::Throw, -1, (i16)ProjKind::SmokeCan, 0, from, normalize(v)}); }
    if (m.throw_t > 1.15f) { m.throw_t = -1; m.smoke_t = s.rng.range(16.f, 26.f); for (int i = 0; i < MAX_ENEMIES; i++) { Enemy& q = s.enemies[i]; Mind& o = t.w.minds[i]; if (q.hostile() && q.type == E::Specialist && !(q.flags & EF_SABOTEUR) && dist(q.pos, e.pos) < 9.f && o.job != Job::Flee) start_push(t, q, o, s.rng.range(6.f, 8.f), habit(q).best_m * .6f); } }      // everybody of his trade goes in with him
    return true;
}

static void soldier(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const Habit& h = habit(e); m.smoke_t -= t.dt; m.stage_t -= t.dt;
    if (m.job == Job::Flee) { flee(t, e, m); return; }
    if (m.job == Job::Round && goes_round(t, e, m)) return;
    if (m.job != Job::Post && m.throw_t < 0 && surprised(t, e, m)) return;
    if (round_them(t, e, m)) return;
    if (e.type == E::Specialist && smoke(t, e, m)) return;
    // Badly hurt: once in his life he gets out of there.
    if (!m.fled && e.hp < e.hp_max * .4f && m.hurt_t < .5f && m.sees) { m.fled = true; if (s.rng.chance(.7f) && start_flee(t, e, m, 14.f, s.rng.range(1.5f, 3.f))) return; }
    // Nothing he fires arrives, or he has aimed at them for ages: he gives up his place and comes. The last ones of a wave have less patience.
    if (m.job != Job::Push && m.burst <= 0 && m.door < 0 && e.state != EState::Reload && (m.lost >= 4 || m.vain > (last_ones(t) ? 6.f : 12.f))) { m.lost = 0; start_push(t, e, m, s.rng.range(4.f, 6.f), 3.2f); }
    if (floored(t, e, m) && m.job != Job::Push && m.burst <= 0 && m.door < 0 && e.state != EState::Reload) start_push(t, e, m, s.rng.range(5.f, 8.f), s.rng.range(5.f, 8.f));      // he comes out from behind his shelf to finish it, which is the other one's chance
    if (m.sees && m.job != Job::Push && m.door < 0 && e.state != EState::Reload) rush(t, e, m, dist_xz(target_point(t, m), e.pos));
    if (m.job == Job::Post) {
        if (post(t, e, m)) return;
        if (m.job == Job::Come) return;
        if (m.sees && s.rng.chance(.45f * t.skill) && flankers(t, m.who) < 1 + (s.wave.number > 7)) {      // round the side while the others keep him busy
            const f32 mine = yaw_from_dir(e.pos - m.known), side = mine + (s.rng.chance(.5f) ? 1.f : -1.f) * s.rng.range(1.1f, 1.9f); if (find_post(t, e, m, h.best_m * .7f, 22.f, wrap_pi(side))) { m.flanks = true; say(t, e, m, Voice::Attack, 4.f); return; }
        }
    }
    if (m.job == Job::Push && push(t, e, m)) return;
    if (m.sees) {
        const f32 range = dist_xz(target_point(t, m), e.pos);
        if (m.stage_t <= 0 && m.burst <= 0) { m.stage_t = .7f; if (find_post(t, e, m, clampf(range - 3.f, h.near_m + 1.f, h.best_m), likes_edges(s, e) ? 20.f : 11.f)) return; }
        const bool above = e.pos.y - m.known.y > 1.5f && likes_heights(e) && !last_ones(t);           // from up there he does not come down as long as he hits something
        open_fight(t, e, m, above ? h.far_m : h.best_m * .75f); return;
    }
    if (m.burst > 0) { use_gun(t, e, m, target_point(t, m), true, true); stand(t, e, m); return; }
    if (e.state == EState::Reload && reloading(t, e, m)) { stand(t, e, m); return; }
    if (m.mag < std::max(1, wdef(e.gun).mag) / 3) { start_reload(t, e, m); return; }
    hunt(t, e, m);
}

static void looter(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; if (m.job == Job::Flee) { flee(t, e, m); return; }
    if (!m.fled && m.hurt_t < 1.f && e.hp < e.hp_max * .55f && m.sees && mates(t, e, 15.f) == 0 && t.hostile + s.wave.to_spawn > 1) { m.fled = true; if (s.rng.chance(1.05f - m.nerve) && start_flee(t, e, m, 16.f, s.rng.range(1.5f, 3.5f))) { say(t, e, m, Voice::Pain, 2.f); return; } }     // all alone and bleeding: he runs
    if (m.job == Job::Round && goes_round(t, e, m)) return;
    if (m.job == Job::Post) { if (post(t, e, m)) return; if (m.job == Job::Come) return; }
    if (surprised(t, e, m) || round_them(t, e, m)) return;
    if (m.sees) {
        if ((m.nerve < .4f || likes_edges(s, e)) && !floored(t, e, m) && (m.stage_t -= t.dt) <= 0 && m.burst <= 0) { m.stage_t = 2.5f; if (find_post(t, e, m, 9.f, likes_edges(s, e) ? 16.f : 7.f)) return; }      // the timid ones look for something to hide behind
        open_fight(t, e, m, m.lost >= 3 || m.vain > 8.f ? 2.5f : lerpf(9.f, 4.5f, m.nerve)); return;
    }
    if (m.burst > 0) { use_gun(t, e, m, target_point(t, m), true, true); stand(t, e, m); return; }
    if (e.state == EState::Reload && reloading(t, e, m)) { stand(t, e, m); return; }
    if (m.mag < 3) { start_reload(t, e, m); return; }
    hunt(t, e, m);
}

static void riot(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const vec3 at = target_point(t, m), to = flat(at - e.pos); const f32 range = length(to); const bool faces = std::fabs(wrap_pi(yaw_from_dir(to) - e.yaw)) < .45f;
    if (e.state == EState::Melee) {                         // the whole weight behind the shield
        flag(e, EF_SHIELD_UP, true); if (!m.bit && e.state_t >= .34f) { m.bit = true; if (range < 1.95f && faces && m.who >= 0 && m.foe < 0 && std::fabs(s.players[m.who].body.pos.y - e.pos.y) < 1.2f) sim_hurt_player(s, m.who, 20.f, e.pos, e.id); }
        walk(t, e, m, e.state_t < .4f && range > .9f ? to : vec3{}, 3.f); if (e.state_t > .85f) { set(e, EState::Move); m.rest = 1.5f; } return;
    }
    if (e.state == EState::Reload && reloading(t, e, m)) { flag(e, EF_SHIELD_UP, true); if (m.sees) aim_at(t, e, at, h.swing); walk(t, e, m, sidestep(t, e, m, to, .8f), .8f); return; }
    if (!m.sees && quiet_for(t, m) > 2.) { flag(e, EF_SHIELD_UP, true); if (m.burst > 0) m.burst = 0; if (m.mag < 4) { start_reload(t, e, m); return; } if (!knows(t, e, m)) { search(t, e, m, d.speed_walk * 1.1f, d.speed_run, 3.f); return; } vec3 dir{}; if (last_ones(t)) dir = toward(t, e, m, m.who); else if (go(t, e, m, m.known, 1.2f, dir)) { m.known_at = std::min(m.known_at, t.now - MEMORY_S); dir = {}; } moves(e, m); face(t, e, dir, 3.f); glance(t, e, m, .4f); walk(t, e, m, dir, range > 16.f ? d.speed_run : d.speed_walk * 1.15f); return; }
    if (m.mag <= 0) { start_reload(t, e, m); return; }
    const bool below = storeys(t, e, m); if (m.sees && range < 1.7f && faces && !below && m.rest <= .4f && m.burst <= 0 && m.see_t > .5f / t.skill) { set(e, EState::Melee); m.bit = false; drop_aim(e, m); say(t, e, m, Voice::Attack, 2.f); return; }
    const Hands hands = use_gun(t, e, m, at, m.sees && range < h.far_m && (range > 1.5f || below)); const bool soon = hands == Hands::Up && m.raise > h.raise_s - .25f && m.rest < .25f && m.see_t > d.reaction_s / t.skill - .25f && faces && (m.who < 0 || turn_free(t, m, m.who));
    flag(e, EF_SHIELD_UP, !(hands == Hands::Burst || soon)); if (hands == Hands::Low) { if (range > 1.5f || below) moves(e, m); else set(e, EState::Idle); }
    walk(t, e, m, range > 1.5f || below ? (m.who >= 0 ? toward(t, e, m, m.who) : to) : vec3{}, hands == Hands::Burst || soon ? .35f : d.speed_walk);
}

static void heavy(Turn& t, Enemy& e, Mind& m) {              // Heavy and Juggernaut: they walk, they shoot, they walk
    const EnemyDef& d = edef(e.type); const Habit& h = habit(e); const bool jugg = e.type == E::Juggernaut; const vec3 at = target_point(t, m), to = flat(at - e.pos); const f32 range = length(to);
    if (e.state == EState::Reload && reloading(t, e, m)) { if (m.sees) aim_at(t, e, at, h.swing); walk(t, e, m, jugg && range > 4.f && m.who >= 0 ? toward(t, e, m, m.who) : vec3{}, d.speed_walk * .6f); return; }
    if (m.mag <= 0 && m.burst <= 0) { start_reload(t, e, m); return; }
    const bool near = m.sees || quiet_for(t, m) < 2.5; const vec3 way = m.who >= 0 ? toward(t, e, m, m.who) : to;
    if (!near && m.burst <= 0) {
        drop_aim(e, m); if (!knows(t, e, m)) { search(t, e, m, d.speed_walk * 1.15f, d.speed_run, 2.6f); return; }
        vec3 dir = way; if (!jugg && !last_ones(t) && go(t, e, m, m.known, 1.5f, dir)) { m.known_at = std::min(m.known_at, t.now - MEMORY_S); dir = {}; }      // nobody there any more
        moves(e, m); face(t, e, dir, 2.6f); glance(t, e, m, .35f); walk(t, e, m, dir, range > 14.f ? d.speed_run : d.speed_walk * 1.2f); return;
    }
    const bool clear = m.sees && (m.open || m.foe >= 0);                     // his eyes look over things that his gun does not
    const Hands hands = use_gun(t, e, m, at, range < h.far_m && (clear || m.burst > 0 || (!m.sees && m.bursts > 0 && !t.s.world.blocked(gun_of(e), lerp(gun_of(e), at, .5f), COL_BLOCKS_MOVE))), !m.sees);
    const bool goes = range > (!clear || m.lost >= 6 ? 1.2f : jugg ? h.near_m : h.near_m + 2.f) || ((!clear || m.lost >= 6) && storeys(t, e, m)); if (hands == Hands::Low) { if (goes) moves(e, m); else set(e, EState::Idle); }      // something stands between them: he walks on until nothing does
    walk(t, e, m, goes ? way : vec3{}, d.speed_walk * (hands == Hands::Burst ? (jugg ? .85f : .6f) : 1.f));
}

// ---- marksman ----
static bool find_nest(Turn& t, Enemy& e, Mind& m) {          // a place with a long view of where he believes the player to be
    Sim& s = t.s; AiWorld& w = t.w; const vec3 c = believed(t, e, m); const bool here = outdoors(s, e.pos), far_out = m.who >= 0 && !t.out[m.who], out = here && !(far_out && s.wave.number > WAVES_PER_SHIFT), last = last_ones(t) && m.bursts > 1; const f32 least = last ? 10.f : 15.f, best = out && far_out ? 34.f : last ? 17.f : 30.f; Top<14> top;       // in the first shift he stays on the lot, later he comes in when they are inside. The last ones of a wave take a closer place after two shots, so that it comes to an end
    auto offer = [&](int i, f32 bonus) {
        const Spot& q = w.spots[(size_t)i]; const f32 far = dist_xz(q.pos, c), run = dist_xz(q.pos, e.pos); if (q.out != out || q.bad > t.now || i == m.spot || far < least || far > 78.f || run > (out == here ? 45.f : 95.f) || (m.bursts > 0 && run < 6.f)) return;
        if (q.by && q.by != e.id && s.enemies[q.slot].id == q.by && s.enemies[q.slot].alive()) return;
        const f32 wall = std::fabs(wrap_pi(yaw_from_dir(c - q.pos) - q.yaw)); if (wall > .95f) return;
        top.offer(run * .5f + std::fabs(far - best) * .5f - bonus + s.rng.range(0, 8.f), i);
    };
    for (const int i : w.posts) offer(i, 14.f);
    for (const int i : w.nests) offer(i, 0);
    for (int j = 0; j < top.n; j++) if (sim_sight(s, lean_place(w.spots[(size_t)top.a[j].i]) + vec3{0, 1.5f, 0}, c + vec3{0, 1.3f, 0})) { take_spot(t, e, m, top.a[j].i); m.job = Job::Post; m.job_t = 0; m.stay = s.rng.irange(1, 2); return true; }
    if (m.fled || !top.n) return false;                         // once he may lie in wait where he sees nothing yet
    m.fled = true; take_spot(t, e, m, top.a[0].i); m.job = Job::Post; m.job_t = 0; m.stay = 1; return true;
}
static void marksman(Turn& t, Enemy& e, Mind& m) {
    if (m.job == Job::Flee) { flee(t, e, m); return; }
    if (m.sees) m.vainly = false;
    const bool comes = last_ones(t) && ((m.vainly && quiet_for(t, m) > 10.) || t.w.few_t > 40.f);      // the last ones of a wave do not lie in wait forever for somebody who does not come: after one place in vain they go and look for him, after a while they do nothing else
    if (m.job == Job::Post) { if (comes && m.step != Step::Run && m.burst <= 0 && m.raise <= 0) to_hunt(t, e, m); else if (post(t, e, m)) return; m.stage_t = 0; }
    const f32 range = dist_xz(target_point(t, m), e.pos); m.stage_t -= t.dt;
    if (m.job == Job::Push && push(t, e, m)) return;
    if (m.burst <= 0 && m.raise <= 0 && (m.lost >= 2 || m.vain > 16.f)) { m.lost = 0; start_push(t, e, m, t.s.rng.range(3.f, 5.f), 5.f); return; }        // nothing he fires from here arrives: out of there
    if (m.sees && range < 9.f && m.burst <= 0 && (m.hurt_t < 2.f || (range < 6.f && m.see_t > 1.f)) && m.raise <= 0 && start_flee(t, e, m, 18.f, .8f)) return;                // caught, or somebody is far too close: he runs for another place
    if (!comes && m.stage_t <= 0 && m.burst <= 0 && m.raise <= 0) { m.stage_t = 1.2f; if (find_nest(t, e, m)) return; }
    if (e.state == EState::Reload && reloading(t, e, m)) { stand(t, e, m); return; }
    if (m.sees) {                                           // no better place: from where he is. Between two shots he does not stand there like a post while somebody is near
        if (m.mag <= 0) { start_reload(t, e, m); return; } const vec3 at = target_point(t, m); if (use_gun(t, e, m, at, true) == Hands::Low) set(e, EState::Aim);
        walk(t, e, m, range < 12.f && m.raise <= 0 && m.rest > .4f ? sidestep(t, e, m, flat(at - e.pos), range < 7.f ? .8f : 0.f) : vec3{}, edef(e.type).speed_walk * 1.15f); return;
    }
    drop_aim(e, m); if (m.mag < 2) { start_reload(t, e, m); return; }
    hunt(t, e, m);
}

// ---- handler ----
static void handler(Turn& t, Enemy& e, Mind& m) {
    m.smoke_t -= t.dt; if (m.throw_t >= 0) { m.throw_t += t.dt; set(e, EState::Throw); face(t, e, m.known - e.pos, 7.f); e.aim_yaw = e.yaw; stand(t, e, m); if (m.throw_t > .95f) { m.throw_t = -1; set(e, EState::Move); } return; }
    if (m.smoke_t <= 0 && quiet_for(t, m) < 2.5 && m.burst <= 0 && m.raise <= 0) {
        int dogs = 0; for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& q = t.s.enemies[i]; if (q.hostile() && q.type == E::Dog && dist(q.pos, e.pos) < 45.f) { dogs++; Mind& o = t.w.minds[i]; o.who = m.who; o.known = m.known; o.known_at = t.now; } }
        m.smoke_t = 7.f; if (dogs) { m.throw_t = 0; t.w.sic_t = 7.f; leave_spot(t, m); if (m.job == Job::Post) m.job = Job::Hunt; flag(e, EF_CROUCH, false); drop_aim(e, m); m.voice_t = 0; say(t, e, m, Voice::Attack, 3.f); return; }
    }
    soldier(t, e, m);
}

// ---- saboteur ----
static bool saboteur(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const Interact* panel = nullptr; for (const Interact& i : s.interacts) if (i.kind == Interact::Breaker && i.circuit == e.goal) panel = &i;
    if (!panel) { e.flags &= (u8)~EF_SABOTEUR; return false; }
    if (m.hurt_t < 2.5f && m.sees && dist_xz(m.known, e.pos) < 14.f) { open_fight(t, e, m, 6.f); return true; }                           // caught in the act: he defends himself
    if (e.state == EState::Reload) reloading(t, e, m);
    drop_aim(e, m); vec3 dir{}; const vec3 spot = s.nav->nearest(panel->pos + forward_of(panel->yaw) * .7f, .34f); const bool there = go(t, e, m, spot, .3f, dir) || apart(e.pos, spot) < .35f; if (there) dir = {};
    if (there) set(e, EState::Idle); else moves(e, m); flag(e, EF_CROUCH, false); face(t, e, there ? panel->pos - e.pos : dir, 7.f); if (there) { e.aim_yaw = e.yaw; e.aim_pitch = 0; } else glance(t, e, m, .8f); walk(t, e, m, dir, edef(e.type).speed_run * .85f); return true;       // power.cpp watches who stands at a panel
}

// ---- the Maniac ----
// Around his chest he carries what the others hide on their backs, and no gun. He knows where you are like a dog does, runs faster than anybody else and screams all the way. Next to somebody he pulls the cord, and CORD_S later there is nothing
// left of him, nor of whoever still stands there. Shot from afar he takes his own people with him: the charges go off where he falls. A hit in the leg brings him down like everybody else.
static bool within_reach(const Turn& t, const Enemy& e, const Mind& m) {
    const Sim& s = t.s; const vec3 eye = eye_of(e); auto near = [&](vec3 at, f32 far, f32 high) { return dist_xz(at, e.pos) < far && std::fabs(at.y - e.pos.y) < 2.6f && sim_sight(s, eye, at + vec3{0, high, 0}); };
    const f32 far = m.wait > 1.2f ? 4.5f : CORD_M;          // he gets no nearer (somebody stands on a shelf): that has to do
    for (const Player& p : s.players) if (p.alive() && p.spawn_protect <= 0 && near(p.body.pos, far, p.body.height * .7f)) return true;
    for (const Enemy& q : s.enemies) if (q.alive() && q.team == TEAM_PLAYERS && q.type != E::Drone && q.state != EState::Knocked && near(q.pos, CORD_M - .4f, edef(q.type).height * .7f)) return true;
    return false;
}
static void maniac(Turn& t, Enemy& e, Mind& m) {
    Sim& s = t.s; const bool pulled = e.state == EState::Throw; if (pulled && e.state_t >= CORD_S) { dive_ends(s, e); return; }
    vec3 dir = toward(t, e, m, m.who); if (length(flat(e.vel)) < 1.f) m.wait = std::min(m.wait, 3.f) + t.dt; else m.wait = std::max(0.f, m.wait - 2.f * t.dt);
    if (!pulled) { if (within_reach(t, e, m)) { set(e, EState::Throw); say(t, e, m, Voice::Attack, 0); } else { moves(e, m); say(t, e, m, Voice::Attack, 1.5f); } }
    face(t, e, dir, 10.f); e.aim_yaw = e.yaw; e.aim_pitch = 0; flag(e, EF_CROUCH, false); walk(t, e, m, dir, e.state == EState::Throw ? CORD_V : MANIAC_RUN);
}

// A leg is gone, he never stands up again. As soon as he sees somebody he lies still and shoots, worse than on his feet and with longer pauses; otherwise he drags himself to where he believes them to be. In the end he bleeds to death (ai_tick), so nobody has to look for him behind a shelf.
static void cripple(Turn& t, Enemy& e, Mind& m) {
    if (e.state == EState::Reload && reloading(t, e, m)) { stand(t, e, m); return; }
    if (m.mag <= 0) { start_reload(t, e, m); stand(t, e, m); return; }
    const bool may = m.sees && dist_xz(target_point(t, m), e.pos) < LAME_SHOOTS_M; if (may || m.burst > 0) { use_gun(t, e, m, target_point(t, m), may); stand(t, e, m); return; }
    drop_aim(e, m); set(e, EState::Move); vec3 dir; const bool there = !knows(t, e, m) || go(t, e, m, believed(t, e, m), 2.f, dir);
    if (there) { stand(t, e, m); glance(t, e, m, .9f); return; }
    face(t, e, dir, 1.5f); walk(t, e, m, dir, LAME_SPEED); e.aim_yaw = wrap_pi(e.aim_yaw + wrap_pi(e.yaw - e.aim_yaw) * (1.f - std::exp(-5.f * t.dt))); e.aim_pitch = damp(e.aim_pitch, 0.f, 5.f, t.dt); if (t.s.rng.chance(t.dt * .22f)) say(t, e, m, Voice::Pain, 3.f);
}
void person(Turn& t, Enemy& e, Mind& m) {
    if (lame(e) && !rushes(e)) { cripple(t, e, m); return; }
    if (rushes(e)) { m.throw_t = -1; if (e.state == EState::Throw || !(m.job == Job::Come && m.door >= 0 && !m.sees && arrive(t, e, m))) maniac(t, e, m); return; }
    if (m.throw_t < 0 && (m.job == Job::Come || m.job == Job::Stack || m.job == Job::Kick)) {
        // From the lot he only stops for a fight when he sees somebody worth it, and only some of them do: the others keep going.
        const bool base = m.job == Job::Come && m.sees && m.door >= 0 && outdoors(t.s, e.pos) && habit(e).cover && t.stay_out < 1 + t.hostile / 4 && dist_xz(m.known, e.pos) < habit(e).far_m + 8.f; if (base && (m.stage_t -= t.dt) <= 0) { m.stage_t = 1.5f; if (find_post(t, e, m, habit(e).best_m, 12.f)) { t.stay_out++; soldier(t, e, m); return; } }
        if (e.state == EState::Reload && reloading(t, e, m)) { stand(t, e, m); return; }
        if (m.sees && m.job == Job::Come && !habit(e).cover && e.type != E::Riot && dist_xz(m.known, e.pos) < habit(e).far_m && m.spot < 0) { open_fight(t, e, m, 3.f); if (outdoors(t.s, e.pos)) return; }
        if (arrive(t, e, m)) return;
    }
    if ((e.flags & EF_SABOTEUR) && e.goal >= 0 && saboteur(t, e, m)) return;
    switch (e.type) {
        case E::Looter: looter(t, e, m); break;
        case E::Riot: riot(t, e, m); break;
        case E::Heavy: case E::Juggernaut: heavy(t, e, m); break;
        case E::Marksman: marksman(t, e, m); break;
        case E::Handler: handler(t, e, m); break;
        default: soldier(t, e, m);
    }
}
} // namespace bf::ai
