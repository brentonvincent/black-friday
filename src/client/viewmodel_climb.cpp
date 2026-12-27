// First-person hands on a ladder. They belong to the ladder, not to the picture: everything is worked out in its axes (origin = Ladder::foot, +X right, +Y up, -Z the way somebody faces who climbs it).
// Only the result goes into eye space. So a hand stays on its rung whatever the eye does, and leaves the picture when he looks aside.
//   where a hand is    a function of the height of his feet, counted in rungs (Player::step_phase is the same number without the whole pairs): it holds a rung while he passes it, then takes the next one higher up. Backwards that is the way down.
//   how it holds       three holds of data/viewmodel/grasps.json: a rung, the flat side rail (sliding) and the round handrail that stands above the upper floor. The model of the ladder: ladder() in art/map/upper_look.py
//   surprises          he crouches to slide, the host moves him, he looks back, he lets go: the hand sets out from where it is, nothing jumps
#include "client/viewmodel_internal.h"
#include "game/rules.h"
namespace bf::fp {
namespace {
constexpr f32 PACE = 2, REACH = 6, LATE = .30f, KEEP = .12f; // a hand holds on for PACE rungs of the way and then takes one 2 x PACE higher: at 2.4 m/s one rung at a time would be eight grips a second. It takes the one that is REACH - LATE rungs above his feet, 15 cm over his eyes. KEEP: for this share of a step both hands hold on
constexpr f32 GRIP_X = .155f, RAIL_X = .25f, PIPE_X = .3125f; // from the middle of the ladder: hand on a rung, flat rail, handrail
constexpr f32 ON_S = .17f, OFF_S = .20f, TOP_S = .40f;      // seconds from the gun to the ladder and back; TOP_S: how long the rules take for the way over the edge
constexpr f32 UPPER = .30f, FORE = .268f;                   // bones of the arm, as in art/fparms/rig.py
enum class Mode : u8 { None, Rungs, Slide, Above, Top };    // Above: getting on from the upper floor, both hands on the handrails. Top: over the edge, both palms on the floor
struct Hold { Xf at; Fingers f; int thing = 0; };             // thing: 0 rung, 1 handrail, 2 flat rail, 3 floor
struct Side { Shown shown; Hold now, from; vec3 speed; f32 change = 1, len = .15f, wait = -1; };      // from, speed, change: on the way to something else since that place, 0..1. wait: he hangs there, and this hand was in the air: the rung it has taken instead
struct State { Mode mode = Mode::None; int ladder = -1; f32 on = 0, n = 0, since = 0, still = 0; bool out = false; f32 turned = 0; Side side[2]; Xf last[2]; Fingers last_f[2]; vec3 elbow[2], shoulder[2], away[2]; f64 time = 0; } g;

Hold held(const char* what, int k, const Xf& thing) { const std::string name = std::string("ladder_") + what + (k ? "/r" : "/l"); const Grasp& q = grasp(name); return {thing * q.at, q.f}; }
Hold between(const Hold& a, const Hold& b, f32 t) { return {mix(a.at, b.at, t), mix(a.f, b.f, t), t < .5f ? a.thing : b.thing}; }
const Fingers& pose(const char* what, int k) { return grasp(std::string("pose/") + what + (k ? "_r" : "_l")).f; }
f32 pipe_x(f32 above) { return lerpf(RAIL_X, PIPE_X, sat((above - .10f) / .25f)); }      // above: metres over the upper floor

// Shoulder, elbow, and the direction the forearm comes from. All in the axes of the ladder.
vec3 elbow_of(vec3 wrist, vec3 shoulder, vec3 pole) {
    const vec3 d = shoulder - wrist; const f32 far = std::max(.05f, length(d)), r = std::min(far, (UPPER + FORE) * .985f), a = (FORE * FORE - UPPER * UPPER + r * r) / (2 * r), h = std::sqrt(std::max(0.f, FORE * FORE - a * a)); const vec3 u = d / far; vec3 side = pole - u * dot(pole, u); side = length2(side) > 1e-6f ? normalize(side) : vec3{0, -1, 0};
    return wrist + u * a + side * h;
}

// From one hold to the next: the fingers open, the hand comes off the steel on the side of its back, travels in front of the ladder and closes on the other one in the same way. s = 0..1.
vec3 off(const Hold& h) { return rotate(h.at.r, {0, .085f, 0}); }
Fingers opened(int k) { Fingers f = mix(pose("relaxed", k), pose("open", k), .55f); for (size_t i = 0; i < 5; i++) f.a[i] = pose("press", k).a[i]; f.a[1] -= 20; return f; }          // the thumb beside the palm and a little behind it: in front of it there is the steel
Fingers grip(const Fingers& shut, const Fingers& open, f32 o) { Fingers f = mix(shut, open, o); f.a[1] -= 72 * o * (1 - o); return f; }          // the thumb swings round the steel, not through it
Hold path(const Hold& a, const Hold& b, f32 s, int k) {
    if (s <= 0) return a;
    if (s >= 1) return b;
    const f32 e = std::min(s, 1 - s), way = smooth01((s - .16f) / .68f); Hold h = between(a, b, way); h.at.p += lerp(off(a), off(b), way) * smooth01((e - .05f) / .16f) + vec3{0, 0, a.thing != b.thing ? .17f : .075f} * smooth01((e - .11f) / .26f); h.f = grip(h.f, opened(k), smooth01(e / .10f)); return h;
}

struct Scene_ { const Ladder* q; int k; f32 sx; vec3 shoulder, pole; bool out; };
Hold on_rung(const Scene_& c, f32 y) {                      // the rung is round: the hand sits on it at the angle at which the forearm comes
    f32 lean = 45 * DEG; Hold h; for (int i = 0; i < 4; i++) { h = held("rung", c.k, {{c.sx * (c.out ? .12f : GRIP_X), y, 0}, quat_axis({1, 0, 0}, lean)}); const vec3 d = elbow_of(h.at.p, c.shoulder, c.pole) - h.at.p; lean = lerpf(lean, clampf(std::atan2(-d.y, std::max(.02f, d.z)), 8 * DEG, 74 * DEG), .7f); }
    return h;
}
Hold on_pipe(const Scene_& c, f32 y) {
    const f32 back = c.out ? PI : 0.f; f32 turn = 0; Hold h; for (int i = 0; i < 3; i++) { h = held("pipe", c.k, {{c.sx * pipe_x(y - c.q->height), y, 0}, quat_yaw(back + turn)}); const vec3 d = rotate(quat_yaw(-back), elbow_of(h.at.p, c.shoulder, c.pole) - h.at.p); turn = lerpf(turn, clampf(std::atan2(d.x, std::max(.02f, d.z)), -32 * DEG, 32 * DEG), .7f); }
    h.thing = 1; return h;
}
Hold on_rail(const Scene_& c, f32 y) {                      // sliding: along the flat rail, higher up along the round one
    const f32 round = smooth01((y - c.q->height + .02f) / .20f); Hold a = held("rail", c.k, {{c.sx * RAIL_X, y, 0}, quat_yaw(c.out ? PI : 0.f)}); a.thing = 2; if (round <= 0) return a; const f32 loose = 4 * round * (1 - round); a = between(a, on_pipe(c, y), round); a.at.p += off(a) * (.6f * loose); a.f = grip(a.f, opened(c.k), loose); return a;
}
Hold at_height(const Scene_& c, f32 rung) {                 // counted in rungs. Above the last one there is only the handrail
    const f32 last = std::floor(c.q->height / RUNG + .001f); return rung <= last + .01f ? on_rung(c, rung * RUNG) : on_pipe(c, clampf(rung * RUNG, c.q->height + .42f, c.q->height + .64f));
}
Hold on_floor(const Scene_& c) { const f32 s = c.sx; Hold h; h.at = {{s * .205f, c.q->height + .034f, -.11f}, quat_yaw_pitch_roll((c.out ? PI : 0.f) - s * 10 * DEG, -3 * DEG, 0)}; h.f = pose("press", c.k); h.thing = 3; return h; }

// Hand over hand: from which rung to which one this hand is on its way at a height of n rungs, and how far (0 = holds on to `from`).
struct Step { f32 from, to, s; };
Step step_of(int k, f32 n) { const f32 u = (n - LATE) / PACE - (f32)k, j = std::floor(u * .5f), f = u - 2 * j, from = PACE * (2 * j + (f32)k) + REACH; return {from, from + 2 * PACE, sat((f - 1 - KEEP) / (1 - 2 * KEEP))}; }
Hold climbing(const Scene_& c, f32 n) { const Step q = step_of(c.k, n); return q.s <= 0 ? at_height(c, q.from) : q.s >= 1 ? at_height(c, q.to) : path(at_height(c, q.from), at_height(c, q.to), q.s, c.k); }
// The arm one sees comes from the shoulders of the picture, as with a gun. When he looks aside and a hand is on the wrong side of the picture, its arm comes straight from below, and once the hand is outside the whole arm follows it out: it never lies across the view.
void arm_seen(ClimbHands& o, int k, vec2 edge, f32 high) {
    const f32 mine = k ? 1.f : -1.f; const vec3 at = o.hand[k].p, palm = at + rotate(o.hand[k].r, vec3{0, 0, -.09f}); const f32 wrong = smooth01(sat(-mine * at.x / std::max(.32f, -at.z) / .30f)); o.shoulder[k] = lerp(vec3{mine * .19f, high, .16f}, vec3{at.x, std::min(-.75f, at.y - .60f), std::min(.02f, at.z + .20f)}, wrong); o.elbow[k] = elbow_of(at, o.shoulder[k], normalize(vec3{mine * .62f * (1 - wrong), wrong - 1, .30f - 1.30f * wrong}));          // the elbow turns with the arm, so the two never point the same way
    // Which way out: at the sides and below straight on. A hand that leaves at the top has its arm still in the picture, all of it; that one goes to the nearer side, else the open end of the sleeve would come up from below.
    const f32 tall = sat((edge.y - .48f) / .20f), across = at.x / (std::max(.15f, -at.z) * edge.x) * 7, near = std::max(-1.f, std::min(1.f, across));
    vec3 sum{}; f32 most = 0; auto leaves = [&](vec3 n, f32 room, f32 soft, vec3 out) { if (const f32 far = (dot(normalize(n), palm) - room) / soft; far > 0) { sum += out * far; most = std::max(most, far); } };
    leaves({1, 0, edge.x}, .05f, .11f, {1, 0, 0}); leaves({-1, 0, edge.x}, .05f, .11f, {-1, 0, 0}); leaves({0, -1, edge.y}, .05f, .11f, {0, -1, 0}); leaves({0, 1, edge.y}, .05f * (1 - tall), .045f, normalize(vec3{near, .30f, 0}));
    o.away[k] = most > 0 ? normalize(sum) * (std::max(.62f, .45f * edge.x + .28f) * smooth01(sat(most))) : vec3{};
}
} // namespace

void climb_reset() { g = State{}; }

ClimbHands climb_hands(const ClimbScene& c) {
    ClimbHands o; const Sim& s = *c.s; const Player& p = *c.p; const PlayerLocal& l = pv(const_cast<Sim&>(s)).local[c.me]; const f32 dt = c.dt; g.time += dt; if (c.fresh) climb_reset();
    // which ladder, and what he does on it
    Mode to = Mode::None; int at = -1; const f32 rad = p.body.radius + CLIMB_GAP;
    if (p.stance == Stance::Climb) { at = sim_ladder_of(s, p); if (at < 0 && l.ladder >= 0 && l.ladder < (int)s.ladders.size()) at = l.ladder; if (at < 0) at = g.ladder; const bool above = l.climb_in < 1 && l.climb_from.y > l.climb_y + .3f; to = above ? Mode::Above : p.body.vel.y < -5.f ? Mode::Slide : Mode::Rungs; }
    else if (p.stance == Stance::Mantle) for (int i = 0; i < (int)s.ladders.size(); i++) if (const Ladder& q = s.ladders[(size_t)i]; dist_xz(p.mantle_from, q.foot - dir_from_yaw_pitch(q.yaw, 0) * rad) < .25f && std::fabs(p.mantle_to.y - q.foot.y - q.height) < .35f) { at = i; to = Mode::Top; }
    if (at < 0 || at >= (int)s.ladders.size()) to = Mode::None;
    if (to == Mode::Top && g.mode == Mode::Top && g.since > TOP_S * .62f) to = Mode::None; else if (to == Mode::Top && g.mode == Mode::None && g.ladder == at) to = Mode::None;          // the hands have done their work before he stands up there
    const bool begins = to != Mode::None && (g.mode == Mode::None || at != g.ladder), change = to != g.mode;
    g.since = change ? 0 : g.since + dt;
    if (to == Mode::None) {                                 // he lets go: the hands come along with him from where they were in his picture
        g.mode = to; if (g.on <= 0) { if (p.stance != Stance::Mantle) g.ladder = -1; return o; }
        g.on = std::max(0.f, g.on - dt / OFF_S); o.on = smooth01(g.on); for (int k = 0; k < 2; k++) { o.hand[k] = g.last[k]; o.f[k] = mix(g.last_f[k], pose("relaxed", k), smooth01((1 - g.on) * 3)); o.elbow[k] = g.elbow[k]; o.shoulder[k] = g.shoulder[k]; o.away[k] = g.away[k]; } return o;
    }
    const Ladder& q = s.ladders[(size_t)at]; const Xf frame{q.foot, quat_yaw(q.yaw)}, back = inverse(frame); const vec3 eye = back.p + rotate(back.r, c.eye), feet = back.p + rotate(back.r, c.feet), look = rotate(back.r * c.rot, {0, 0, -1});
    // Whoever looks out from the ladder holds on behind his back: left is then the other side of the ladder.
    const f32 ahead = -look.z / std::max(.2f, std::sqrt(look.x * look.x + look.z * look.z)); const bool was = g.out; if (begins) g.out = ahead < -.1f; else if (g.out ? ahead > .10f : ahead < -.30f) g.out = !g.out; const bool swap = !begins && was != g.out; g.turned = begins ? (g.out ? 1.f : 0.f) : damp(g.turned, g.out ? 1.f : 0.f, 16.f, dt);
    // how high he is, in rungs, and whether he waits
    const f32 n = std::max(0.f, feet.y) / RUNG, moved = std::fabs(n - g.n); const bool jump = !begins && to == Mode::Rungs && moved > .05f + dt * 18.f; g.still = begins || moved > dt * .4f ? 0.f : g.still + dt; g.n = n;
    const Xf eye_of = inverse(Xf{c.eye, c.rot}) * frame;
    for (int k = 0; k < 2; k++) {
        Side& me = g.side[k]; const f32 mine = k ? 1.f : -1.f, sx = g.out ? -mine : mine;
        const vec3 straight{mine * .19f, eye.y - .22f, eye.z + .07f}, turned{-mine * .19f, eye.y - .22f, eye.z - .07f}; Scene_ sc{&q, k, sx, lerp(straight, turned, g.turned), normalize(vec3{lerpf(mine, -mine, g.turned) * .62f, -1.f, lerpf(.30f, -.30f, g.turned)}), g.out};
        if (me.shown.any) sc.shoulder.y += clampf((me.shown.x.p.y - eye.y + .10f) * .30f, -.05f, .09f);          // a raised arm takes its shoulder along
        const Step q_ = step_of(k, n); const bool air = q_.s > 0 && q_.s < 1; f32 wait = -1; if (to == Mode::Rungs && g.still > .05f && (air || me.wait >= 0)) wait = me.wait >= 0 ? me.wait : std::round(lerpf(q_.from, q_.to, smooth01(q_.s))); const bool other = !begins && wait != me.wait; me.wait = wait;
        Hold h; switch (to) {
            case Mode::Slide: { const f32 t = (f32)std::fmod(g.time, 1000.0) * 70.f; h = on_rail(sc, eye.y + (k ? -.09f : -.16f)); h.at.p += vec3{std::sin(t + k), 0, std::sin(t * 1.31f + 2 * k)} * .0009f; break; }
            case Mode::Above: h = on_pipe(sc, q.height + (k ? .80f : .87f)); break;
            case Mode::Top: { h = on_floor(sc); const vec3 from{sx * .19f, eye.y - .26f, eye.z}; h.at.p = from + clamp_len(h.at.p - from, .60f); break; }          // he stands up over them: when the arms are straight the palms leave the floor
            default: h = wait >= 0 ? at_height(sc, wait) : climbing(sc, n); break;
        }
        if (begins) { me.change = 1; me.shown.any = false; }
        else if (change || swap || jump || other) { me.from = me.now; me.speed = clamp_len(me.shown.vp, 4.f); me.change = 0; me.len = to == Mode::Slide ? .17f : .20f; }
        if (me.change < 1) { me.change = std::min(1.f, me.change + dt / me.len); Hold a = me.from; a.at.p += me.speed * (.05f * (1 - std::exp(-me.change * me.len / .05f))); h = path(a, h, me.change, k); }
        me.shown.set(h.at, dt); me.now = h;
        // Into eye space. How a hand lies on the ladder comes from a body that faces it, so it does not stir when he looks around. The arm one sees does not (arm_seen()).
        o.hand[k] = eye_of * h.at; o.f[k] = h.f; arm_seen(o, k, c.edge, sc.shoulder.y - eye.y - .06f);
        g.last[k] = o.hand[k]; g.last_f[k] = o.f[k]; g.elbow[k] = o.elbow[k]; g.shoulder[k] = o.shoulder[k]; g.away[k] = o.away[k]; o.rung[k] = to == Mode::Rungs ? step_of(k, n).from : -1; o.holds[k] = me.change >= 1 && (to == Mode::Rungs ? wait >= 0 || !air : to != Mode::Top);
    }
    g.mode = to; g.ladder = at; g.on = std::min(1.f, g.on + dt / ON_S); o.on = smooth01(g.on); o.mode = (int)to; o.frame = frame; return o;
}
} // namespace bf::fp
namespace bf {
using namespace fp;
// What climbing does to the eye. Every hand that holds on pulls: the way goes a little faster in the middle of its pull, and he hangs toward it. Sliding shivers. The eye is moved by millimetres and rolls by a quarter of a degree; it never turns.
vec4 viewmodel_climb(const Sim& s, const Player& p, f32 feet_y, f32 dt) {
    static f32 pull = 0, slide = 0, had = 1; static f64 t = 0; static vec4 last; t = std::fmod(t + dt, 1000.0); const int at = p.stance == Stance::Climb ? sim_ladder_of(s, p) : -1; const f32 v = std::fabs(p.body.vel.y); const bool on = at >= 0 && at < (int)s.ladders.size();
    pull = damp(pull, on && v < 5.f ? sat(v / 2.4f) : 0.f, 9.f, dt); slide = damp(slide, on && v >= 5.f ? 1.f : 0.f, 14.f, dt); if (pull < .002f && slide < .002f) return last = {};
    if (!on) return last * (std::max(pull, slide) / had);   // he let go: what is left dies away
    had = std::max(pull, slide);
    const Ladder& q = s.ladders[(size_t)at]; const f32 u = ((feet_y - q.foot.y) / RUNG - LATE) / PACE, a = (f32)t; const f32 side = -.010f * pull * std::sin(PI * u);
    const vec3 move = rotate(quat_yaw(q.yaw), {side + slide * .0011f * std::sin(a * 141.f), -.0065f * pull * std::sin(TAU * u) + slide * .0013f * std::sin(a * 173.f + 1.f), -.005f * pull * (.5f - .5f * std::cos(TAU * u))});
    return last = {move.x, move.y, move.z, (side * .42f + slide * .0014f * std::sin(a * 97.f)) * std::cos(p.yaw - q.yaw)};
}
} // namespace bf
namespace bf::fp {
bool climb_busy(const Player& p) {                           // no hand is free for the gun
    return p.stance == Stance::Climb || g.mode != Mode::None || (g.on > .42f && p.can_fight() && p.act == Act::None && p.ads < .05f);          // the gun stays down until the hands are back at it
}
} // namespace bf::fp
