// First-person arms and gun: where everything is in every frame. The order of a frame:
//   1. what the rules say (Player), read between two ticks so that 144 and 240 pictures a second stay smooth,
//   2. how the gun is carried: hip, sights, sprint, crouch, close to a wall, on the floor, plus the curve of the move that runs (data/viewmodel/*.json),
//   3. the weight of it all: springs for recoil, for turning the view, for steps, jumps and magazines that slam in,
//   4. parts and things in the hands, then the hands themselves, then the arms (viewmodel_rig.cpp).
// When one move ends and another begins, the difference to the picture before melts away, so nothing ever jumps, whatever the player does.
#include "client/viewmodel_internal.h"
#include "client/heat_sight.h"
#include "game/rules.h"
#include "ui/ui.h"
#include <optional>
namespace bf {
using namespace fp;
namespace {
constexpr vec3 ACCENT[4] = {{.93f, .60f, .06f}, {.13f, .46f, .91f}, {.24f, .71f, .17f}, {.78f, .26f, .55f}};              // colour of the player on the strap of the glove, the same as on his gear (art/characters/gear_p_looks.py)
// Tune-Ups heat the metal: blue, violet, straw gold. Strongest on the bare moving parts, a breath of it on everything else.
constexpr vec3 HEAT[4] = {{1, 1, 1}, {.62f, .88f, 1.55f}, {1.25f, .66f, 1.60f}, {1.75f, 1.16f, .46f}}, HEAT_BODY[4] = {{1, 1, 1}, {.86f, .97f, 1.18f}, {1.08f, .87f, 1.20f}, {1.26f, 1.06f, .78f}};
constexpr f32 FOV_HIP = .93f, FOV_AIM = .72f;               // the gun has its own, fixed field of view: it looks the same at 60 and at 110 degrees
// The knife is a double click of the aim button, so every thrust begins like aiming. The gun is only drawn in and braced during the first part of the way: a quick pair of clicks never looks like aiming.
constexpr f32 AIM_LATE = .32f;
// Arms that hold on to something of the world are drawn in the depth of the world: so the rung lies in his fist and not behind it. DRAW_HANDS lights them like the gun meanwhile; a renderer that does not have it yet keeps them in front of everything where it is dark.
// From the gun to the ladder and back. The two hold a hand quite differently and both move: the shortest turn between them would change its side in the middle of the way, so the way round that was taken first is kept.
Xf ladder_way(int i, const Xf& gun, const Xf& ladder, f32 on, bool begins) {
    static quat way[2]; quat q = normalize(conj(gun.r) * ladder.r); if (begins ? q.w < 0 : dot(q, way[i]) < 0) q = {-q.x, -q.y, -q.z, -q.w};
    way[i] = q; const vec3 v{q.x, q.y, q.z}; const f32 l = length(v), half = std::atan2(l, q.w); return {lerp(gun.p, ladder.p, on), l > 1e-5f ? normalize(gun.r * quat_axis(v / l, 2 * half * on)) : gun.r};
}
template <class T = DrawFlags> u32 arms_in_world(f32 light) { if constexpr (requires { T::DRAW_HANDS; }) return (u32)DRAW_NO_SHADOW | (u32)DRAW_NO_REFLECT | (u32)T::DRAW_HANDS; else return light > .5f ? (u32)DRAW_NO_SHADOW | (u32)DRAW_NO_REFLECT : (u32)DRAW_VIEWMODEL | (u32)DRAW_NO_SHADOW; }
// Under a dark ceiling dark sleeves and gloves are one black shape, also with the little light that the shader always leaves them (HAND_SEEN in lighting.glsl). A weak lamp over his shoulder shows them on a ladder, as strong as the eye
// needs it at the moment. It reaches the rungs in front of him and no further, and in a blackout it is off.
void hands_light(vec3 eye, f32 on, f32 zone, f32 dt, Scene& out) {
    static f32 lit = 1; lit += ((zone > .5f ? 1.f : 0.f) - lit) * (1 - std::exp(-10 * dt));
    Light l; l.pos = eye + vec3{0, .30f, 0}; l.color = {.92f, .97f, 1.f}; l.radius = 1.15f; l.source_radius = .50f; l.intensity = .20f * on * lit / std::max(.05f, gfx_stats().exposure); if (l.intensity > 1e-4f) out.lights.push_back(l);
}

struct Tween { f32 a = 0, b = 0; void push(f32 v, bool jump) { a = jump ? v : b; b = v; } f32 at(f32 k) const { return lerpf(a, b, k); } };

// A hand that turns over can do so in two ways. An arm can only do it with the thumb passing the top, so that way is chosen when the turn is large, and kept until the hand has arrived.
struct Way { const Place* from = nullptr; quat turn; };

// The thrust. The rules hit MELEE_HIT seconds after it began and say what was there: 0 air, 1 somebody, 2 a wall. Then the arm stands still for two frames before it comes back: that is what makes it heavy.
struct Stab { int what = 0; f32 from = -1, sunk = 0; bool soft = false; }; constexpr f32 STAB_HOLD = .036f, STAB_CATCH = .20f;         // seconds: stands still, and has caught up with the rules. sunk: 0..1 of the blade is inside. soft: it went into somebody, not against armor

struct State {
    bool live = false; u32 tick = 0, ticks = 1; Tween ads, act_t, phase, side, ahead, up, use; TickTrack body; Act act = Act::None; f32 act_len = 1; bool restart = false;
    WeaponId id = WeaponId::None; const GunData* g = nullptr; const Move* move = nullptr; f32 clock = 0, t = 0, before = 0;
    Way ways[2]; Melt gun_melt, hand_melt[2], node_melt[MAX_NODES]; Shown gun_shown, hand_shown[2], node_shown[MAX_NODES]; Fingers finger_shown[2], finger_off[2]; f32 melt_speed = 28;
    Layer quick{40.f, .60f}, slow{13.f, .80f}, turn{15.f, .62f}, lean{11.f, .75f}; Spring run, low, crouch, slide, wall, down, trigger, work; vec3 elbow[2]; bool elbows = false;
    Ev struck = Ev::None; TickTrack cart, spot, ground; int busy = -1; vec3 spot_at{-.03f, -.14f, -.47f}; f32 spot_tilt = 0, yaw = 0, pitch = 0, bob = 0, since = 9, last_shot = 9, on_trigger = 0, wet = 0, pull = 0, breath = 0, drink = -1, drink_wait = 0, help = 0; f64 time = 0; int shots = 0; f32 drum = 0; u32 dice = 7; mat4 view, last_world; bool has_last = false, laid = false; Stab stab; Layer jar{52.f, .42f};
    Layer snap{40.f, .60f}, shove{13.f, .80f}; int in_row = 0; f32 row = 0, carried_off = 0, other_side = 1, spin = 0, spun = 0, faster = 0;          // the shot itself, tuned for every gun (Feel): hands and gun jump, arms and shoulder follow. in_row, row: shots without a pause, and what is left of them after one. spin: 0..1, how fast the barrels of a rotary gun turn, spun: how far they have, degrees
    vec3 muzzle, muzzle_dir; bool muzzle_ok = false; std::vector<mat4> skin; Xf gun_last, view_last;           // the last two in eye space: gun and "view" node of the picture before
};
State g; Probe seen;
f32 roll_dice() { g.dice = g.dice * 1664525u + 1013904223u; return (f32)(g.dice >> 8) / 8388608.f - 1.f; }

int knife_blade() { static const int id = node_id("knife_blade"); return id; } constexpr vec4 BLOODY{.42f, .035f, .025f, 1};
// How fast the barrels of a rotary gun turn, 0..1. Player::spin of the rules says it, where they have it; without it one can only go by the shots.
template <class P> f32 spin_of(const P& p, f32 had, f32 since, f32 up_s, f32 dt) { if constexpr (requires { p.spin; }) return clampf(p.spin, 0.f, 1.f); else return clampf(had + (since < .10f ? dt / (up_s * .25f) : -dt / (up_s * 1.6f)), 0.f, 1.f); }
// ---- one frame of hands, parts and things ----
struct Eval {
    f32 sunk = 0; const GunData& d; const Move* m; f32 t; const Player& p; Xf gun, view; f32 since, drum, trigger, index_on; bool magx, foregrip, laid = false;
    f32 rise = 0;                                           // 1 when a move begins, soon 0: how much is left of the way that things with "in" come up from
    Way* ways = nullptr; struct Fixed { int id = -1; Xf at; }; Fixed fixed[4] = {};          // places in the world that hands go to: both ends of the bar of a shopping cart, the spot where they are busy, and the ground where something is set down
    Xf at[MAX_NODES] = {}; u8 state[MAX_NODES] = {}; bool hidden[MAX_NODES] = {}, tracked[MAX_NODES] = {}; vec3 scale[MAX_NODES] = {}; Fingers fingers[2] = {};
    const Thing* thing(int id) const { if (m) for (const Thing& x : m->things) if (x.id == id) return &x; return nullptr; }
    const Part* part(int id) const { for (const Part& x : d.parts) if (x.id == id) return &x; return nullptr; }
    // how far a part is out of its place: [slide, turn]
    void out_of_place(const Part& q, f32& s, f32& r) const {
        if (m) for (const auto& [id, c] : m->parts) if (id == q.id) { const auto v = c.at(t); s = v[0]; r = c.n > 1 ? v[1] : v[0]; return; }
        if (q.name == "trigger") { s = r = trigger; return; }
        s = r = 0; if (q.fire.any()) { const auto v = q.fire.at(since); s = v[0]; r = q.fire.n > 1 ? v[1] : v[0]; } if (q.name == "blade" && sunk > 0) s = r = std::max(s, sunk * .92f); if (q.lock && !p.chambered && since > .02f) { f32 top = 0, when = 0; for (const auto& k : q.fire.k) if (k.v[0] > top) { top = k.v[0]; when = k.t; } if (since >= when || q.fire.k.empty()) s = r = 1; }
    }
    Xf seat_of(int id) {
        if (const Part* q = part(id)) { const Part* base = q->on == GUN ? nullptr : part(q->on); return base ? node(q->on) * inverse(base->seat) * q->seat : gun * q->seat; }
        if (const Thing* x = thing(id)) for (const Part& q : d.parts) if (q.mesh == x->m) return seat_of(q.id);        // a second magazine belongs where the first one sits, a new shell into the opened barrels
        return gun;
    }
    // Something that a hand or a loader is put on. A drum or cylinder that turns with every shot does not take the hand along.
    Xf steady(int id) { const Xf x = node(id); const Part* q = part(id); return q && q->per_shot != 0 ? Xf{x.p, normalize(x.r * quat_axis({0, 0, 1}, -q->per_shot * drum * DEG))} : x; }
    Xf place(const Place& q, int self, int hand) {
        if (hand >= 0) {
            if (q.home) return home(hand);
            if (q.hidden) return view * d.free_l;
            const Xf base = steady(q.on) * q.off; return q.g ? base * q.g->at : base;
        }
        if (q.seat) return seat_of(self) * q.off;
        if (q.hidden) return seat_of(self);
        if (q.on == HAND_L || q.on == HAND_R) return node(q.on) * (q.g ? inverse(q.g->at) : Xf{}) * q.off;
        return steady(q.on) * q.off;
    }
    Xf home(int k) {
        if (k) return node(GUN) * d.hold_r->at;
        if (laid || (d.one_hand && !d.hold_l->known)) return view * d.free_l;
        const Grasp* h = foregrip && d.foregrip ? d.foregrip : d.hold_l; const int on = foregrip && d.foregrip ? d.grip_on : d.hold_l_on; const Part* q = on == GUN ? nullptr : part(on);
        if (!q) return gun * h->at;
        const Xf now = node(on); return foregrip && d.foregrip ? now * inverse(q->seat) * h->at : now * h->at;       // hold_l is already kept in the axes of the part it rides on
    }
    const Fingers& home_fingers(int k) const { return k ? d.hold_r->f : laid || (d.one_hand && !d.hold_l->known) ? relaxed() : foregrip && d.foregrip ? d.foregrip->f : d.hold_l->f; }
    static const Fingers& relaxed() { static const Fingers& f = grasp("pose/relaxed_l").f; return f; }
    Fingers fingers_at(const Place& q, int k) const { if (q.f) return *q.f; if (q.g) return q.g->f; if (q.home) return k ? mix(d.off_r->f, d.hold_r->f, index_on) : home_fingers(k); return relaxed(); }
    static bool same(const Place& a, const Place& b) { return a.on == b.on && a.g == b.g && a.home == b.home && a.seat == b.seat && a.hidden == b.hidden && length2(a.off.p - b.off.p) < 1e-10f && std::fabs(dot(a.off.r, b.off.r)) > .999999f; }
    Xf along(const Track& w, int self, int hand) {
        size_t i = 0; while (i + 1 < w.size() && w[i + 1].t <= t) i++; const Place& a = w[i];
        if (hand < 0) {                                     // a thing that is out of sight waits where it was seen last, later where it will be seen next: a hand that lets go of it or reaches for it has something to go by
            hidden[self] = a.hidden; if (a.hidden) { size_t j = i, n = i; while (j > 0 && w[j].hidden) j--; while (n + 1 < w.size() && w[n].hidden) n++; const bool before = !w[j].hidden, after = !w[n].hidden; if (before && (!after || t < (w[j + 1].t + w[n].t) * .5f)) return place(w[j], self, hand); return place(after ? w[n] : a, self, hand); }
        }
        if (i + 1 >= w.size() || t <= a.t) { if (hand >= 0) fingers[hand] = fingers_at(a, hand); return place(a, self, hand); }
        const Place& b = w[i + 1]; const f32 h = std::max(1e-4f, b.t - a.t), u = sat((t - a.t) / h);
        if (hand >= 0) {                                    // fingers let go first and close last
            const Fingers fa = fingers_at(a, hand), fb = fingers_at(b, hand); if ((a.g == b.g && a.f == b.f && a.home == b.home) || a.via || b.via) fingers[hand] = mix(fa, fb, smooth01(u));
            else { static const Fingers& wide = grasp("pose/open_l").f; const f32 o = b.open > 0 ? b.open : .42f; const Fingers between = mix(mix(fa, fb, .5f), wide, o); fingers[hand] = u < .5f ? mix(fa, between, smooth01(u / .38f)) : mix(between, fb, smooth01((u - .60f) / .40f)); }
        }
        const Xf A = place(a, self, hand); if (same(a, b) || (hand < 0 && b.hidden)) return A; const Xf B = place(b, self, hand);
        vec3 ta, tb; f32 ma = 0, mb = 0; if (a.via && i > 0) { ta = (B.p - place(w[i - 1], self, hand).p) * (h / std::max(1e-4f, b.t - w[i - 1].t)); ma = 1; } if (b.via && i + 2 < w.size()) { tb = (place(w[i + 2], self, hand).p - A.p) * (h / std::max(1e-4f, w[i + 2].t - a.t)); mb = 1; }
        const f32 u2 = u * u, u3 = u2 * u, h01 = 3 * u2 - 2 * u3, h10 = u3 - 2 * u2 + u, h11 = u3 - u2, s = sat(h01 + ma * h10 + mb * h11);
        return {A.p * (1 - h01) + B.p * h01 + ta * h10 + tb * h11 + b.arc * (4 * s * (1 - s)), hand >= 0 && ways ? turned(A.r, B.r, s, &a, hand) : slerp(A.r, B.r, s)};
    }
    quat turned(quat a, quat b, f32 s, const Place* from, int hand) const {
        quat d = conj(a) * b; Way& y = ways[hand]; auto flip = [&] { d = {-d.x, -d.y, -d.z, -d.w}; };
        if (y.from == from) { if (dot(d, y.turn) < 0) flip(); }
        else {
            if (d.w < 0) flip();
            if (d.w < .5f) { const vec3 thumb{hand ? -1.f : 1.f, 0, 0}; auto half = [&](f32 sign) { return rotate(a * normalize(quat{d.x * sign, d.y * sign, d.z * sign, d.w * sign + 1.f}), thumb).y; }; if (half(-1) > half(1) + .1f) flip(); }          // more than 120 degrees
            y.from = from;
        }
        y.turn = d; const vec3 v{d.x, d.y, d.z}; const f32 l = length(v); return l < 1e-5f ? a : normalize(a * quat_axis(v / l, 2.f * std::atan2(l, d.w) * s));
    }
    Xf node(int id) {
        if (id == VIEW) return view;
        if (id == GUN) return gun;
        if (id < 0 || id >= MAX_NODES) return gun;
        for (const Fixed& q : fixed) if (q.id == id) return q.at;
        if (state[id] == 2) return at[id];
        if (state[id] == 1) return gun;        // 1: two things wait for each other, a mistake in the data
        state[id] = 1; Xf x; scale[id] = {1, 1, 1};
        if (id == HAND_L || id == HAND_R) { const int k = id == HAND_R; if (m && !m->hand[k].empty()) x = along(m->hand[k], id, k); else { x = home(k); fingers[k] = k ? mix(d.off_r->f, d.hold_r->f, index_on) : home_fingers(k); } }
        else {
            const Thing* w = thing(id); const Part* q = part(id);
            if (w && !w->way.empty()) { tracked[id] = true; x = along(w->way, id, -1); if (sunk > 0 && id == knife_blade()) x.p += rotate(x.r, {0, 0, .074f * sunk}); if (w->has_in && rise > .001f) x = {x.p + w->in.p * rise, normalize(slerp(quat{}, w->in.r, rise) * x.r)}; } else x = seat_of(id);
            if (q) { f32 s, r; out_of_place(*q, s, r); if (q->per_shot != 0) r = 0; x = x * Xf{q->slide * s, quat_axis({1, 0, 0}, q->turn.x * r * DEG) * quat_axis({0, 1, 0}, q->turn.y * r * DEG) * quat_axis({0, 0, 1}, (q->turn.z * r + q->per_shot * drum) * DEG)}; scale[id] = lerp({1, 1, 1}, q->scale, s); }
        }
        state[id] = 2; at[id] = x; return x;
    }
};

// ---- which move runs ----
// The friend who is helping this player up right now.
const Player* helper_of(const Sim& s, const Player& p) { const int me = (int)(&p - &s.players[0]); if (p.stance == Stance::Downed) for (const Player& q : s.players) if (q.active && q.reviving == me && &q != &p && q.can_fight()) return &q; return nullptr; }
const Move* choose(const Sim& s, const Player& p, const GunData& d, bool& by_act) {
    if (climb_busy(p)) { by_act = false; return find_move(d, "climb"); }          // on a ladder the gun hangs on his back
    by_act = true; const Move* m = nullptr;
    switch (p.act) {
        case Act::Reload: m = find_move(d, "reload"); break; case Act::ReloadEmpty: m = find_move(d, "reload_empty"); if (!m) m = find_move(d, "reload"); break; case Act::ShellIn: m = find_move(d, "shell_in"); break; case Act::Cycle: m = find_move(d, "cycle"); break;
        case Act::Draw: m = find_move(d, "draw"); break; case Act::Holster: m = find_move(d, "holster"); break; case Act::Melee: m = find_move(d, "melee"); break; case Act::Throw: m = find_move(d, "throw"); break; case Act::ThrowSmoke: m = find_move(d, "throw_smoke"); break; case Act::Place: m = find_move(d, "place"); break; case Act::PlaceSentry: m = find_move(d, "place_sentry"); break;
        case Act::UseCallin: m = find_move(d, "callin"); break; case Act::Medkit: m = find_move(d, "medkit"); break; case Act::Inspect: m = find_move(d, "inspect"); break; case Act::Revive: m = find_move(d, "revive"); by_act = false; break;
        case Act::Use: { const char* n = p.use_target >= 0 && p.use_target < (int)s.interacts.size() && s.interacts[(size_t)p.use_target].kind == Interact::Breaker ? "use_breaker" : p.use_target >= USE_PICKUP && p.use_target < USE_DOOR ? "use_item" : p.use_target >= USE_ENEMY && p.use_target < USE_PICKUP ? "use_dog" : p.use_target >= USE_PLAYER && p.use_target < USE_ENEMY ? "use_wind" : "use"; m = find_move(d, n); if (!m) m = find_move(d, "use"); by_act = m && !m->loop; break; }
        default: break;
    }
    if (m) return m;
    by_act = false; if (p.reviving >= 0) return find_move(d, "revive"); if (p.stance == Stance::Mantle) return find_move(d, "mantle"); if (p.cart >= 0) return find_move(d, "cart"); if (p.marking) return find_move(d, "mark");
    if (g.drink >= 0) return find_move(d, "drink");
    // A friend helps him up: the pistol goes onto the floor and his hands are free, as the others see it. The rules still let him shoot, then it comes up again.
    if (p.ads < .05f && g.since > .7f && helper_of(s, p)) return find_move(d, "helped");
    return nullptr;
}

// The hand that a kneeling friend holds out, seen from the feet of the friend: read from his own clip, so it stays right when somebody changes that.
vec3 offered_hand() {
    vec3 a{-.45f, .55f, -.40f};
    for (const char* file : {"human", "human_run"}) if (vfs_exists(std::string("anim/") + file + ".bfa")) if (const Skeleton* k = skeleton_get(file)) {
        i32 clip = k->find_clip("revive_helper"), bone = k->find_bone("middle_01_l"); if (bone < 0) bone = k->find_bone("hand_l"); if (clip < 0 || bone < 0) continue;
        Pose pose; std::vector<mat4> model; pose_sample(*k, clip, 1.5f, pose); pose_to_model(*k, pose, model); a = model[(size_t)bone].pos();
    }
    return a;
}

// The place in the world where the hands are busy: the chest of the friend on the floor, the hand of the friend who helps, the grip of a breaker lever, a robot dog, a thing on the floor, a shelf.
bool busy_at(const Sim& s, const Player& p, vec3& at) {
    if (const Player* q = helper_of(s, p)) { static const vec3 HAND = offered_hand(); const vec3 to = flat(q->body.pos - p.body.pos); const vec3 dir = length(to) > .05f ? normalize(to) : dir_from_yaw_pitch(p.yaw, 0); at = p.body.pos + dir * 1.05f + rotate(quat_yaw(yaw_from_dir(dir * -1.f)), HAND); return true; }          // 1.05: SEEN in characters.cpp, there he kneels for my eyes
    if (p.reviving >= 0 && p.reviving < SIM_PLAYERS) { at = s.players[p.reviving].body.pos + vec3{0, .36f, 0}; return true; }
    const int t = p.use_target; if (p.act != Act::Use || t < 0) return false;
    if (t < (int)s.interacts.size()) {
        const Interact& i = s.interacts[(size_t)t]; const quat q = quat_yaw(i.yaw); if (i.kind != Interact::Breaker) { at = i.pos + rotate(q, {0, i.pos.y < .4f ? 1.2f : .15f, -.2f}); return true; }
        static const vec3 PIVOT = [] { vec3 a{.225f, 1.12f, -.09f}; quat r; if (vfs_exists("mesh/breaker_panel.bfm")) gfx_socket(gfx_mesh("breaker_panel"), "lever", a, r); return a; }();          // draw_panels() in world_view.cpp turns the lever by the same angle while F is held
        at = i.pos + rotate(q, PIVOT + rotate(quat_axis({1, 0, 0}, -2.45f * (1.f - .80f * smooth01(p.use_t))), {0, .21f, 0})); return true;
    }
    if (t >= USE_PICKUP && t - USE_PICKUP < MAX_PICKUPS) { at = s.pickups[t - USE_PICKUP].pos + vec3{0, .08f, 0}; return true; }
    if (t >= USE_ENEMY && t - USE_ENEMY < MAX_ENEMIES) { at = s.enemies[t - USE_ENEMY].pos + vec3{0, .40f, 0}; return true; }
    return false;
}
// Seconds of the thrust as they are shown: they stop when the blade meets something and catch up on the way back.
f32 stab_time(f32 a) {
    if (g.act != Act::Melee) return a;
    Stab& q = g.stab; if (!q.what) return a;
    if (q.from < 0) q.from = std::max(a, MELEE_HIT);
    const f32 since = a - q.from; if (since <= 0) return a;
    if (q.what == 1) q.sunk = q.soft ? 1.f - smooth01((since - STAB_HOLD - .02f) / .05f) : 0.f;
    return since < STAB_HOLD ? q.from : since < STAB_CATCH ? q.from + STAB_CATCH * (since - STAB_HOLD) / (STAB_CATCH - STAB_HOLD) : a;
}
void read_rules(const Sim& s, const View& v, const Player& p) {
    const bool jump = !g.live || s.tick < g.tick || s.tick - g.tick > 30; g.restart = false;
    if (jump || s.tick != g.tick) {
        const bool again = p.act != g.act || (p.act_t < g.act_t.b - .02f && p.act_t < .15f); g.restart = again; if (again) g.stab = {}; g.ticks = jump ? 1 : std::max(1u, s.tick - g.tick); g.tick = s.tick; g.act = p.act; g.act_len = std::max(.03f, p.act_len);
        g.ads.push(p.ads, jump); g.act_t.push(p.act_t, jump); if (again) g.act_t.a = std::min(p.act_t, 0.f); g.use.push(p.use_t, jump);
        const vec3 fw{-std::sin(p.yaw), 0, -std::cos(p.yaw)}, rt{std::cos(p.yaw), 0, -std::sin(p.yaw)}; g.side.push(dot(p.body.vel, rt), jump); g.ahead.push(dot(p.body.vel, fw), jump); g.up.push(p.body.vel.y, jump);
        g.phase.push(p.step_phase, jump); if (g.phase.b < g.phase.a - 1.f) g.phase.a -= 2.f; else if (g.phase.b > g.phase.a + 1.f) g.phase.a += 2.f;
    }
    g.body.push(s.tick, p.body.pos, p.yaw); (void)v;
}
// Is the claymore or the sentry gun that he has just set down there already?
bool stands_there(const Sim& s, Act act, vec3 at) {
    if (act == Act::PlaceSentry) { for (const Enemy& e : s.enemies) if (e.active() && e.type == EnemyType::Sentry && length2(e.pos - at) < .36f) return true; return false; }
    for (const Placed& q : s.placed) if (q.active && length2(q.pos - at) < (q.cart >= 0 ? 1.f : .12f)) return true;
    return false;
}
} // namespace

const fp::Probe& fp::probe() { return seen; }
void fp::dice_are(u32 seed) { g.dice = seed; shield_dice_are(seed + 17); }
// Whoever sets something on the floor bends down to it: meters that his eye goes down (y) and ahead (z) meanwhile, seen from where he looks along the floor. 0 at any other time. camera_update() adds it to the eye.
vec3 viewmodel_bend(const Player& p, f32 dt) {
    static Spring bend; static const Player* who = nullptr; if (who != &p || dt > .09f) bend = {}; who = &p; const bool down = (p.act == Act::Place || p.act == Act::PlaceSentry) && p.act_t > PLACE_HOLD_S + .004f && p.act_t < PLACE_HIT + .03f && p.can_fight(); const f32 w = down ? 13.f : 9.5f; bend.step(down ? 1.f : 0.f, w * w, 2 * w, dt);
    static f32 lean = 0; if (down) lean = p.act == Act::PlaceSentry && g.ground.any ? clampf(length(flat(g.ground.pos(1) - p.body.pos)) - 1.1f, 0.f, .28f) : 0.f;          // a sentry gun that has to stand farther away than he can reach: he leans toward it. The rules have made sure that the way there is free
    const f32 k = std::fabs(bend.x) < .0005f && !down ? 0.f : bend.x; return vec3{0, -.27f * p.eye, -.13f - lean} * k;
}
static HeatSight warm; const HeatSight& heat_sight() { return warm; }
void viewmodel_reset() { warm = {}; const u32 dice = g.dice; g = State{}; g.dice = dice; seen = Probe{}; }
bool viewmodel_muzzle(vec3& pos, vec3& dir) { pos = g.muzzle; dir = g.muzzle_dir; return g.muzzle_ok; }

void viewmodel_event(const SimEvent& e, const Sim& s, int me) {
    if ((e.type == Ev::BloodHit || e.type == Ev::ArmorHit || e.type == Ev::ShieldHit) && (int)e.c == me) { g.struck = e.type; for (const Enemy& q : s.enemies) if (q.active() && (int)q.id == e.a && machine_here(q.type)) g.struck = Ev::ArmorHit; }          // comes right before Ev::Melee: what the blade met
    if (e.a != me || me < 0 || me >= SIM_PLAYERS) return;
    const Player& p = s.players[me];
    switch (e.type) {
        case Ev::PlayerShot: if (e.b > 0 && e.b < (int)WeaponId::COUNT) {
            const Feel& q = gun_data((WeaponId)e.b).feel; const f32 a = smooth01(p.ads), side = roll_dice(), tilt = roll_dice(); g.last_shot = g.since; g.since = 0; g.shots++; g.pull = 1; g.row = std::min(g.row + 1.f, q.row_shots * 4.f); g.other_side = -g.other_side;
            const f32 grip = lerpf(q.first, q.later, 1.f - std::exp(-q.later_by * (f32)g.in_row++)) * ((p.held().attach & ATT_GRIP) ? .76f : 1.f) * (p.stance == Stance::Crouch ? .88f : p.stance == Stance::Downed ? 1.15f : 1.f), kp = lerpf(1.f, q.aim_p, a) * grip, kr = lerpf(1.f, q.aim_r, a) * grip, late = q.share_push * lerpf(1.f, q.aim_push, a), r = g.other_side * (.75f + .25f * tilt);
            const vec3 far_p = vec3{q.p.x * side + q.rattle.x * r, q.p.y, q.p.z} * kp, far_r = vec3{q.r.x, q.r.y * side + q.rattle.y * r, q.r.z * tilt - q.rattle.z * r} * (kr * DEG); g.snap.push(far_p * q.share_snap, far_r * q.share_snap); g.shove.push(far_p * late, far_r * late); } break;
        case Ev::DryFire: g.pull = 1; g.quick.push({0, -.0006f, .0008f}, vec3{-.10f, 0, .12f} * DEG); break;
        case Ev::Land: { const f32 k = clampf((e.f - 1.2f) / 7.f, 0, 1.3f); g.slow.push({0, -.030f * k, .006f * k}, vec3{-2.6f, .8f * roll_dice(), 1.6f * roll_dice()} * (k * DEG)); g.quick.push({0, -.010f * k, 0}, vec3{-1.2f, 0, 0} * (k * DEG)); break; }
        case Ev::Slide: g.slow.push({0, -.02f, .015f}, vec3{-2.f, 0, 3.f} * DEG); break;
        case Ev::CartGrab: g.slow.push({0, 0, .01f}, vec3{-1.f, 0, 0} * DEG); break;
        case Ev::Drink: g.drink = 0; g.drink_wait = .5f; break;
        case Ev::Melee:
            g.stab = {e.b, -1, 0, e.b == 1 && g.struck == Ev::BloodHit}; if (!g.stab.what) break;
            if (g.stab.what == 1) g.jar.push({.001f, .002f, g.stab.soft ? .010f : .020f}, vec3{1.1f, .5f * roll_dice(), -1.2f} * DEG); else g.jar.push({.004f, .003f, .034f}, vec3{2.4f, -1.6f, -3.0f} * DEG);
            g.slow.push({0, -.004f, .010f}, vec3{-.7f, .4f * roll_dice(), .8f} * DEG); break;
        case Ev::ShieldBlock: case Ev::ShieldBreak: { const f32 k = shield_event(e); g.quick.push(vec3{.001f * roll_dice(), .0015f, .0050f} * k, vec3{.45f, .30f * roll_dice(), .5f * roll_dice()} * (k * DEG)); g.slow.push(vec3{0, -.003f, .006f} * k, vec3{-.5f, 0, .5f * roll_dice()} * (k * DEG)); break; }
        case Ev::PlayerSpawn: viewmodel_reset(); break;
        default: break;
    }
}

void viewmodel_draw(const Sim& s, const View& v, Scene& out) {
    g.muzzle_ok = false; seen.drawn = false; if (v.me < 0 || v.me >= SIM_PLAYERS) return; const Player& p = s.players[v.me]; const WeaponSlot& w = p.held(); const f32 dt = clampf(out.dt, 0.f, .1f);
    if (v.third_person || !p.alive() || w.id == WeaponId::None) { g.live = false; g.has_last = false; return; }
    const GunData& d = gun_data(w.id); if (!d.body) return; read_rules(s, v, p); const f32 k = g.ticks > 0 ? sat(((f32)g.ticks - 1.f + v.alpha) / (f32)g.ticks) : 1.f;
    const bool fresh = !g.live, other = w.id != g.id; if (fresh || other) { g.id = w.id; g.g = &d; g.move = nullptr; g.since = g.last_shot = 9; g.shots = 0; g.drum = 0; g.gun_melt.on = false; for (Melt& x : g.hand_melt) x.on = false; for (Melt& x : g.node_melt) x.on = false; for (Shown& x : g.node_shown) x.any = false; g.gun_shown.any = g.hand_shown[0].any = g.hand_shown[1].any = false; g.drink = -1; }
    g.time += dt; g.since += dt; const f32 ads = sat(g.ads.at(k)), aim = smooth01((ads - AIM_LATE) / (1.f - AIM_LATE)), brace = smooth01(ads / AIM_LATE) * (1.f - aim); const bool down = p.stance == Stance::Downed;

    // ---- the move ----
    // The can is his a moment before the hand that takes it is done (the rules finish a hair early, on a guest's machine the news may take longer still), so the drink waits for that.
    const ClimbHands ladder = climb_hands({.s = &s, .p = &p, .me = v.me, .eye = v.eye, .feet = g.body.pos(v.alpha), .rot = v.rot, .edge = vec2{clampf(out.ui.width / std::max(1.f, out.ui.height), 1.f, 2.6f), 1} * std::tan(v.fov_y * .5f), .dt = dt, .fresh = fresh}); const bool climbs = climb_busy(p);
    bool by_act; const Move* m = choose(s, p, d, by_act); if (g.drink == 0 && g.drink_wait > 0 && p.act == Act::Use) g.drink_wait -= dt; else if (g.drink >= 0) { g.drink += dt; if (p.act != Act::None && p.act != Act::Fire) g.drink = -1; else if (m && g.drink > m->len) { g.drink = -1; m = nullptr; } }
    const bool change = m != g.move || (by_act && g.restart && m), melt = change || down != g.laid;       // melt: hands and things go to new places, their way from the old ones has to be made up
    const f32 since_tick = std::min(dt, v.alpha * TICK); if (change) { g.clock = since_tick; g.before = 0; g.ways[0] = g.ways[1] = {}; } else g.clock += dt; f32 t = 0; const f32 fade = melt ? since_tick : dt;
    if (m) {
        if (by_act) t = sat(stab_time(g.act_t.at(k)) / g.act_len);
        else if (p.stance == Stance::Mantle && p.reviving < 0 && !climbs) t = sat(g.clock / (.24f + .17f * std::max(.3f, p.mantle_to.y - p.mantle_from.y)));          // as long as the rules take for the climb
        else if (p.stance == Stance::Downed) { g.help = change ? 0.f : g.help + clampf(dt / m->len + (p.revive_t - g.help) * std::min(1.f, 5.f * dt), 0.f, 1.2f * dt); t = sat(g.help); }          // follows how far the friend has got, never faster than hands can
        else { const f32 turns = g.clock / m->len; t = m->loop ? turns - std::floor(turns) : sat(turns); }
        if (change) g.before = t;
        for (const Move::Kick& q : m->kicks) if (t >= q.t && (g.before < q.t || (change && q.t <= .001f))) { g.quick.push(q.p, q.r * DEG); g.slow.push(q.p * .35f, q.r * (.3f * DEG)); }
        g.before = t;
    }
    const bool hands_busy = m != nullptr && p.act != Act::Draw && p.act != Act::Holster; const f32 steady = m ? m->steady : 0.f;

    // ---- how it is carried ----
    const f32 side = g.side.at(k), ahead = g.ahead.at(k), up = g.up.at(k), speed = std::sqrt(side * side + ahead * ahead); const bool on_foot = p.stance == Stance::Stand || p.stance == Stance::Crouch, grounded = p.body.grounded || std::fabs(up) < .2f;
    const bool sprinting = on_foot && speed > 5.3f * std::min(1.f, wdef(w.id).move_speed) && ads < .2f && p.cart < 0; const f32 run_to = sprinting ? (hands_busy ? .22f : g.since < .35f ? 0.f : 1.f) : 0.f, ready = clampf(wdef(w.id).draw_s * .34f, .12f, .28f);
    auto critical = [&](Spring& q, f32 to, f32 speed_) { if (fresh) q = {to, 0}; q.step(to, speed_ * speed_, 2 * speed_, dt); return q.x; };
    const f32 run = critical(g.run, run_to, run_to > g.run.x ? 11.f : 4.4f / ready), crouch = critical(g.crouch, p.stance == Stance::Crouch ? 1.f : 0.f, 11.f), slide = critical(g.slide, p.stance == Stance::Slide ? 1.f : 0.f, 13.f), laid = critical(g.down, down ? 1.f : 0.f, 9.f);
    // Carried, the gun stands close at the shoulder. Hands that load, look or reach hold it out a little and let it back a moment before they are done. Bolt and pump are worked at the shoulder.
    const bool at_work = down || (hands_busy && p.act != Act::Cycle && p.act != Act::Fire && (m->loop || t < .92f)); const Xf home = mix(d.rest, d.hip, critical(g.work, at_work ? 1.f : 0.f, 14.f));
    f32 near_wall = 0; if (!down && p.cart < 0) { const f32 reach = d.length - home.p.z + .10f; const RayHit h = s.world.ray(v.eye, rotate(v.rot, {0, 0, -1}), reach, 0); if (h.hit) near_wall = sat((reach - h.t) / .30f); } const f32 wall = critical(g.wall, near_wall * (1.f - .8f * aim), 12.f);
    // eye behind the sight
    const u16 at = w.attach; const std::string_view optic = at & ATT_HOLO ? "att_holo" : at & ATT_SCOPE ? "att_scope4" : !(at & ATT_REDDOT) ? "" : w.id == WeaponId::StockingStuffer || w.id == WeaponId::PriceCheck || w.id == WeaponId::RestockingFee || w.id == WeaponId::SelfCheckout ? "att_reddot_low" : "att_reddot";          // the same guns as in characters_gear.cpp
    static const MeshId OPTIC[4] = {gfx_mesh("att_holo"), gfx_mesh("att_scope4"), gfx_mesh("att_reddot"), gfx_mesh("att_reddot_low")}; const MeshId optic_mesh = optic.empty() || !d.has_optic ? 0 : OPTIC[optic == "att_holo" ? 0 : optic == "att_scope4" ? 1 : optic == "att_reddot" ? 2 : 3];
    vec3 eye_at = d.iron_eye, bead_at = d.iron_bead; quat eye_turn = d.iron_turn; if (vec3 b; optic_mesh) { quat q; if (gfx_socket(optic_mesh, "eye", b, q)) { eye_at = d.optic.p + rotate(d.optic.r, b); bead_at = eye_at + vec3{0, 0, -1}; eye_turn = {}; } }
    Xf hold = home; { const f32 r = smooth01(run); hold = mix(hold, d.sprint, r); const f32 c = smooth01(crouch) * (1 - r); hold = {hold.p + d.crouch.p * c, normalize(slerp(quat{}, d.crouch.r, c) * hold.r)}; const f32 sl = smooth01(slide); hold = {hold.p + vec3{-.020f, .012f, .03f} * sl, normalize(slerp(quat{}, quat_deg({4, 5, 15}), sl) * hold.r)}; }
    if (laid > .001f) { const f32 q = smooth01(laid); hold = {hold.p + vec3{-.045f, .015f, -.05f} * q, normalize(slerp(quat{}, quat_deg({2, 2, 9}), q) * hold.r)}; }
    if (wall > .001f) hold = {hold.p + d.wall.p * wall, normalize(slerp(quat{}, d.wall.r, wall) * hold.r)};
    hold = {hold.p + vec3{-.003f, .003f, .009f} * brace, normalize(quat_deg({0, .4f, 1.6f * brace}) * hold.r)}; Xf base = mix(hold, Xf{-rotate(eye_turn, eye_at), eye_turn}, aim); const f32 mid = 4 * aim * (1 - aim); base.p += vec3{0, -.010f, .012f} * mid; base.r = normalize(quat_deg({0, 0, 3.5f * mid}) * base.r);
    // curve of the move. Behind the sights only a third of it is left. What takes the gun away from the eye stays whole when it has a scope of its own: nobody sees it in there, and the hand on the bolt keeps clear of the eye
    // Through a scope it turns about the rear lens instead of the grip and hardly leaves the line of sight: else the picture would be half black until the bolt is home, just when he wants to see whether he has hit.
    const bool own_scope = optic.empty() && gun_scope(w.id) > 0, scope = own_scope || optic == "att_scope4"; constexpr vec3 LENS{0, 0, -.092f};          // from the eye
    auto carried = [&](f32 at_t) {
        if (!m || !m->gun.any()) return Xf{};
        const auto c = m->gun.at(at_t); const bool shoulder = by_act && (p.act == Act::Cycle || p.act == Act::Fire); const f32 q = shoulder ? lerpf(1.f, .30f, aim) : 1.f; Xf x{vec3{c[0] * q, c[1] * q, own_scope && c[2] < 0 ? c[2] : c[2] * q} * .01f, quat_deg(vec3{c[3], c[4], c[5]} * q)};
        if (shoulder && scope && aim > 0) { const f32 off = std::sqrt(x.p.x * x.p.x + x.p.y * x.p.y), k_ = lerpf(1.f, 1.f / (1.f + off / .003f), aim); x.p = vec3{x.p.x * k_, x.p.y * k_, x.p.z} + (rotate(x.r, base.p - LENS) + LENS - base.p) * aim; }
        return x; }; Xf offset = carried(t);

    // ---- melt what was before ----
    // Always measured against the first moment of the new move, not against the moment of this picture: so it looks the same at 60 and at 240 pictures a second.
    const f32 t_first = change ? 0.f : t;
    if (melt && !fresh && !other && g.gun_shown.any) { g.gun_melt.start(g.gun_shown.x, carried(t_first), g.gun_shown.vp, g.gun_shown.vr); g.melt_speed = 4.4f / (m ? m->blend : .20f); }
    if (g.gun_melt.on) { g.gun_melt.step(g.melt_speed, fade); offset = g.gun_melt.over(offset); }
    g.gun_shown.set(offset, dt);

    // ---- weight ----
    const vec3 look = rotate(v.rot, {0, 0, -1}); const f32 yaw = yaw_from_dir(look), pitch = pitch_from_dir(look); f32 dyaw = fresh ? 0.f : wrap_pi(yaw - g.yaw), dpitch = fresh ? 0.f : pitch - g.pitch; if (std::fabs(dyaw) > 1.2f || std::fabs(dpitch) > 1.2f) dyaw = dpitch = 0; g.yaw = yaw; g.pitch = pitch;
    if (fresh) { g.quick = Layer{40.f, .60f}; g.slow = Layer{13.f, .80f}; g.turn = Layer{15.f, .62f}; g.lean = Layer{11.f, .75f}; g.jar = Layer{52.f, .42f}; }
    if (fresh || other) { const Feel& q = d.feel; g.snap = Layer{q.snap, q.snap_z}; g.shove = Layer{q.push, q.push_z}; g.in_row = 0; g.row = g.carried_off = 0; }
    if (fresh || other) { const f32 slower = 1.f / std::sqrt(d.mass); g.slow.tune(13.f * slower, .80f); g.turn.tune(15.f * slower, .62f); g.lean.tune(11.f * slower, .75f); }
    const int steps = std::max(1, (int)std::ceil(dt * 240.f)); const f32 h = dt / (f32)steps; for (int i = 0; i < steps; i++) { g.turn.r.x += vec3{-dpitch, -dyaw, 0} / (f32)steps; g.turn.r.x = clamp_len(g.turn.r.x, 14.f * DEG); g.turn.step(h); }
    const f32 calm = (1.f - .85f * aim) * (1.f - .6f * steady); const vec3 lag = g.turn.r.x;       // the gun comes after the view
    { const f32 vs = clampf(side, -7.f, 7.f), va = clampf(ahead, -7.f, 7.f), vu = grounded ? 0.f : clampf(up, -7.f, 6.f); const vec3 to_p{-.0016f * vs, -.0050f * vu - .0007f * speed, .0014f * va}, to_r = vec3{-.55f * vu, .22f * vs, -.62f * vs} * DEG; const f32 q = g.lean.w; g.lean.p.step(to_p, q * q, 2 * g.lean.z * q, dt); g.lean.r.step(to_r, q * q, 2 * g.lean.z * q, dt); }
    g.quick.step(dt); g.slow.step(dt); g.jar.step(dt); if (g.pull > 0) g.pull = std::max(0.f, g.pull - dt * 9.f);
    const f32 ph = g.phase.at(k) * PI, walk = grounded && on_foot && p.cart < 0 ? clampf(speed / 4.2f, 0, 1.6f) : 0.f; g.bob = fresh ? walk : damp(g.bob, walk, 9.f, dt); const f32 b = g.bob * lerpf(1.f, 1.55f, sat(run)), t_ = (f32)std::fmod(g.time, 4000.0);
    vec3 soft_p = vec3{.0050f * std::sin(ph - .25f), -.0034f * std::cos(2 * ph - .5f), .0016f * std::sin(2 * ph)} * (b * calm), soft_r = vec3{.30f * std::cos(2 * ph + .5f), .42f * std::sin(ph - .6f), .55f * std::sin(ph - .1f)} * (b * calm * DEG);
    const f32 rest = (1.f - sat(b)) * lerpf(1.f, .16f, aim); soft_p += vec3{.0006f * std::sin(t_ * .83f), .0016f * std::sin(t_ * 1.55f), 0} * rest; soft_r += vec3{.16f * std::sin(t_ * 1.55f + .7f), .13f * std::sin(t_ * .71f + 2.f), .10f * std::sin(t_ * .53f)} * (rest * DEG);
    soft_p += vec3{lag.y * -.045f, lag.x * .040f, 0} * calm + g.lean.p.x * calm; soft_r += vec3{lag.x * .30f, lag.y * .34f, -lag.y * .30f} * calm + g.lean.r.x * calm; vec3 hit_p = g.quick.p.x + g.slow.p.x, hit_r = g.quick.r.x + g.slow.r.x;
    if (d.recoil.any() && g.since < d.recoil.k.back().t) { const auto c = d.recoil.at(g.since); const f32 q = lerpf(1.f, .55f, aim); hit_p += vec3{c[0], c[1], c[2]} * (.01f * q); hit_r += vec3{c[4], c[3], c[5]} * (DEG * q); }
    // The shot. A row of shots carries the gun away from where it was held, until he has a grip on it; when he lets go of the trigger it comes back, a heavy one with a nod.
    const Feel& feel = d.feel; const f32 pause = std::max(83.f / d.rpm + .02f, wdef(w.id).mode == FireMode::Auto ? 0.f : .26f); const bool quiet = g.since > pause; if (quiet) { if (g.in_row >= 3) { const f32 q = sat((f32)g.in_row / 7.f) * lerpf(1.f, .3f, aim); g.shove.push(feel.after_p * q, feel.after_r * (q * DEG)); } g.in_row = 0; g.row *= std::exp(-dt / feel.row_back); }
    const f32 rows = g.row / feel.row_shots; g.carried_off = feel.row ? damp(g.carried_off, quiet ? 0.f : feel.row_held * (1.f - std::exp(-rows)) + (1.f - feel.row_held) * rows * std::exp(1.f - rows), quiet ? 1.f / feel.row_back : 15.f, dt) : 0.f; g.shove.tune(feel.push * (scope ? lerpf(1.f, 1.8f, aim) : 1.f), feel.push_z); g.snap.step(dt); g.shove.step(dt);          // behind a scope he pulls the butt in and has his eye at the lens again sooner
    const vec3 shot_p = g.snap.p.x + g.shove.p.x + feel.row_p * (g.carried_off * lerpf(1.f, .35f, aim)), shot_r = g.snap.r.x + g.shove.r.x + feel.row_r * (g.carried_off * lerpf(1.f, .08f, aim) * DEG);
    // At the hip the gun turns about its pivot (wrist, elbow or shoulder), behind the sights about the eye, so that front and rear sight stay in line, or nearly: how far they part is part of how a gun feels.
    const quat calm_turn = turn_of(soft_r + hit_r), soft = turn_of(soft_r + hit_r + shot_r); Xf gun{base.p + offset.p, normalize(offset.r * base.r)}; const vec3 arm_ = rotate(gun.r, feel.pivot), lift = arm_ - rotate(turn_of(shot_r), arm_);
    gun = {lerp(gun.p + lift, lerp(rotate(soft, gun.p), rotate(calm_turn, gun.p) + lift, feel.sights), aim) + soft_p + hit_p + shot_p, normalize(soft * gun.r)}; const Xf view_soft{soft_p * .8f + (hit_p + shot_p) * .25f + g.jar.p.x, turn_of(soft_r * .6f + (hit_r + shot_r) * .2f + g.jar.r.x)};

    // ---- parts, things, hands ----
    bool faster = false; if (const f32 up_s = wdef(w.id).spin_s; up_s > 0) { const f32 to = spin_of(p, g.spin, g.since, up_s, dt); if (to > g.spin + 1e-5f || to >= 1.f) g.faster = .05f; else g.faster -= dt; faster = g.faster > 0; g.spin = to; } else g.spin = 0;          // his finger is on the trigger while the barrels get faster
    const bool shooting = g.since < std::max(.09f, 60.f / d.rpm + .04f) || g.pull > 0 || faster; g.on_trigger = damp(g.on_trigger, down || ads > .05f || g.since < 1.1f || shooting ? 1.f : 0.f, 14.f, dt); const f32 trig = critical(g.trigger, shooting && p.act != Act::Reload && p.act != Act::ReloadEmpty && !hands_busy ? 1.f : 0.f, 55.f);
    g.drum = damp(g.drum, (f32)g.shots, 26.f, dt); if (std::fabs((f32)g.shots - g.drum) < .002f) g.drum = (f32)g.shots;
    const f32 rising = m ? g.clock * 6.2f / m->blend : 0.f; Eval e{.sunk = p.act == Act::Melee ? g.stab.sunk : 0.f, .d = d, .m = m, .t = t, .p = p, .gun = gun, .view = view_soft, .since = g.since, .drum = g.drum, .trigger = trig, .index_on = smooth01(g.on_trigger), .magx = (at & ATT_EXTMAG) != 0, .foregrip = (at & ATT_GRIP) != 0, .laid = down, .rise = (1.f + rising) * std::exp(-rising), .ways = g.ways};
    const f32 fov = lerpf(lerpf(FOV_HIP, FOV_AIM, aim), v.fov_y, ladder.on), squeeze = std::tan(fov * .5f) / std::max(.05f, std::tan(v.fov_y * .5f));        // squeeze: turns a place in the world into the place where the gun's field of view shows it
    if (p.cart >= 0 && p.cart < MAX_CARTS && s.carts[p.cart].active) {
        static const std::array<vec3, 2> BAR = [] { std::array<vec3, 2> b{vec3{-.2f, 1.005f, .465f}, vec3{.2f, 1.005f, .465f}}; quat q; if (vfs_exists("mesh/cart.bfm")) for (size_t i = 0; i < 2; i++) gfx_socket(gfx_mesh("cart"), i ? "handle_r" : "handle_l", b[i], q); return b; }(); static const int IDS[2] = {node_id("cart_l"), node_id("cart_r")};
        const CartBody& c = s.carts[p.cart].body; g.cart.push(s.tick, c.pos, c.yaw); const Xf rel = inverse(Xf{v.eye, v.rot}) * Xf{g.cart.pos(v.alpha), quat_yaw(g.cart.angle(v.alpha))}; vec3 a = rel.p + rotate(rel.r, BAR[0]), b_ = rel.p + rotate(rel.r, BAR[1]); if (a.x > b_.x) std::swap(a, b_);
        for (int i = 0; i < 2; i++) { const vec3 q = i ? b_ : a; vec3 to{q.x * squeeze, q.y * squeeze, q.z}; if (to.z < -.52f) to *= lerpf(1.f, -.50f / to.z, smooth01((to.y / -to.z + .12f) / .26f)); e.fixed[i] = {IDS[i], {to, rel.r}}; }          // looking straight down at the bar shows more of an arm than there is: then the hands come closer along the line of sight
    }
    if (vec3 at_; busy_at(s, p, at_)) {                     // An arm is shorter than the reach the rules allow. So the hand goes to a place on the line of sight to the spot: it covers it on the screen and looks as if it touched it.
        const bool helped = p.stance == Stance::Downed && p.act != Act::Use; const int busy = helped ? USE_PLAYER : p.reviving >= 0 ? USE_PLAYER + p.reviving : p.use_target; if (busy != g.busy) g.spot = {}; g.busy = busy; g.spot.push(s.tick, at_); const vec3 q = rotate(conj(v.rot), g.spot.pos(v.alpha) - v.eye);
        if (helped) { if (q.z < -.10f) { const vec3 to{clampf(q.x * squeeze * .47f / -q.z, -.34f, .52f), clampf(q.y * squeeze * .47f / -q.z, -.48f, .26f), -.47f}; g.spot_at = to; g.spot_tilt = 0; } }          // his hand may be outside of the picture, then mine is there too
        else if (q.z < -.15f) { const f32 far = clampf(-q.z * .5f, .42f, .54f), n = far / -q.z; g.spot_at = {clampf(q.x * squeeze * n, -.20f, .12f), clampf(q.y * squeeze * n, -.24f, .06f), -far}; g.spot_tilt = p.act == Act::Use && p.use_target < USE_CART ? 0.f : clampf((g.spot_at.y + .14f) * 2.6f, -.25f, .55f); }          // the higher in the view, the more the hands point up, as the forearm does. Shelves and levers have a direction of their own
    } else g.busy = -1;
    static const int SPOT = node_id("spot"), GROUND = node_id("ground"); e.fixed[2] = {SPOT, {g.spot_at, quat_axis({1, 0, 0}, g.spot_tilt)}};
    if (p.act == Act::Place || p.act == Act::PlaceSentry) {  // `ground` is where the rules will put it, turned the way it will stand; `spot` lies on the line of sight to it, as far away as an arm reaches. He sets it down there and it goes the rest of the way by itself, so nothing jumps when the one in the hand becomes the one on the floor
        vec3 at_; f32 yaw_ = p.yaw; int cart_ = -1; if (g.restart || fresh) g.ground = {}; if (p.act_t <= PLACE_HIT || !g.ground.any) { if (sim_place_spot(s, v.me, at_, yaw_, cart_)) { if (cart_ >= 0 && cart_ < MAX_CARTS) { yaw_ = s.carts[cart_].body.yaw; at_ += rotate(quat_yaw(yaw_), {0, .62f, -.40f}); } } else at_ = p.body.pos + dir_from_yaw_pitch(p.yaw, 0) * 1.1f; g.ground.push(s.tick, at_, yaw_); }          // .62, -.40: SEEN in draw_things(), where it rides in a cart
        const vec3 q = rotate(conj(v.rot), g.ground.pos(v.alpha) - v.eye), far{q.x * squeeze, q.y * squeeze, std::min(q.z, -.25f)}; const quat turn = normalize(conj(v.rot) * quat_yaw(g.ground.angle(v.alpha))); const bool big = p.act == Act::PlaceSentry; const vec3 held = rotate(turn, big ? vec3{0, .71f, .056f} : vec3{}), reach = far + held; const f32 len = length(reach);          // the sentry gun hangs from the handle on its back: that one has to be within reach, not its feet
        vec3 there = reach * (std::min(len, big ? clampf(len * .62f, .60f, .84f) : clampf(len * .40f, .52f, .66f)) / len); if (big) there.y = std::min(there.y, .07f);          // whoever looks at his feet would have the whole arm in the picture
        e.fixed[2] = {SPOT, {there - held, turn}}; e.fixed[3] = {GROUND, {far, turn}};
    }
    for (const Part& q : d.parts) if (q.spins != 0) g.spun = std::fmod(g.spun + q.spins * g.spin * dt, 360.f);
    std::optional<Eval> first; if (melt && !fresh && !other) { first.emplace(e); first->t = t_first; first->rise = 1; first->ways = nullptr; first->gun = g.gun_last; first->view = g.view_last; }          // the first moment of the new move, seen from the gun of the last picture
    const Xf from_gun = inverse(g.gun_last);
    const Xf to_gun = inverse(gun); Xf hand[2]; for (int i = 0; i < 2; i++) {
        Xf rel = to_gun * e.node(i ? HAND_R : HAND_L); Fingers f = e.fingers[i]; if (i) { f.a[6] += 2.5f * trig; f.a[7] += 7.f * trig; f.a[8] += 4.f * trig; }
        if (melt && !fresh && !other && g.hand_shown[i].any) { g.hand_melt[i].start(g.hand_shown[i].x, from_gun * first->node(i ? HAND_R : HAND_L), g.hand_shown[i].vp, g.hand_shown[i].vr); for (size_t q = 0; q < 21; q++) g.finger_off[i].a[q] = g.finger_shown[i].a[q] - first->fingers[i].a[q]; } else if (fresh || other) g.finger_off[i] = Fingers{};
        { g.hand_melt[i].step(g.melt_speed, fade); const f32 q = std::exp(-fade * g.melt_speed * .8f); for (f32& x : g.finger_off[i].a) x *= q; }
        rel = g.hand_melt[i].over(rel); for (size_t q = 0; q < 21; q++) f.a[q] += g.finger_off[i].a[q]; g.hand_shown[i].set(rel, dt); g.finger_shown[i] = f; e.fingers[i] = f; hand[i] = gun * rel;
    }
    // Things in a hand must follow the hand as it is shown now, also while it melts.
    e.at[HAND_L] = hand[0]; e.at[HAND_R] = hand[1]; for (int i = FIRST_NAME; i < MAX_NODES; i++) e.state[i] = 0;
    static const int SHUT[] = {node_id("barrels"), node_id("lever"), node_id("shell_a"), node_id("shell_b")};
    auto place = [&](int id) {
        Xf rel = to_gun * e.node(id); if (id >= MAX_NODES) return gun * rel; if (melt && !fresh && !other && g.node_shown[id].any) g.node_melt[id].start(g.node_shown[id].x, from_gun * first->node(id), g.node_shown[id].vp, g.node_shown[id].vr);
        if (!g.node_shown[id].any || (p.act == Act::Fire && std::find(std::begin(SHUT), std::end(SHUT), id) != std::end(SHUT))) g.node_melt[id].on = false;          // a gun that is broken open is shut the moment it goes off
        g.node_melt[id].step(g.melt_speed * 1.4f, fade); if (g.node_melt[id].on) rel = g.node_melt[id].over(rel);
        g.node_shown[id].set(rel, dt); return gun * rel;
    };

    // ---- draw ----
    g.view = mat_trs(v.eye, v.rot); if (!g.has_last) { g.last_world = g.view; g.has_last = true; } out.frame.cam.viewmodel_fov_y = fov; const mat4 x = g.view * mat(gun); ui_env().gun_at = x; ui_env().gun_fov = fov; ui_env().gun_id = w.id;
    const bool sky = s.rain > .05f && world_under_sky(s, v.eye); g.wet = fresh ? (sky ? .7f * s.rain : 0.f) : sky ? std::min(1.f, g.wet + dt * .16f * s.rain) : std::max(0.f, g.wet - dt * .012f); constexpr u32 FLAGS = DRAW_VIEWMODEL | DRAW_NO_SHADOW;
    const f32 look_in = scope ? sat((aim - .90f) / .10f) : 0.f;
    warm.step(optic == "att_holo" && aim > .60f && !down, dt); if (warm.shown > 0) { out.frame.post.heat = warm.shown; heat_mark(s, v, out); } out.frame.post.heat_left = warm.left;
    if (look_in > 0) {                                      // eye at the scope: the renderer shows its round picture, which follows the gun a little
        PostParams& q = out.frame.post; q.scope = look_in; q.scope_power = own_scope ? gun_scope(w.id) : 4.f; const vec3 lens = gun.p + rotate(gun.r, eye_at + LENS); const f32 half = std::tan(fov * .5f) * std::max(.03f, -lens.z); q.scope_at = {clampf(lens.x / half, -.22f, .22f), clampf(lens.y / half, -.22f, .22f)};
    }
    const vec4 heat{HEAT[w.tier & 3], 1}, heat_body{HEAT_BODY[w.tier & 3], 1}; auto put = [&](MeshId mesh, const mat4& at_, int part, u64 mask = ~0ull) { DrawItem& q = out.moving(mesh, at_, scene_key(KeyKind::Viewmodel, 0, (u32)part), FLAGS); q.submesh_mask = mask; q.wet = g.wet; return &q; };
    seen = Probe{.drawn = true, .noses = 0, .spun = g.spun, .id = w.id, .move = m, .t = t, .gun = gun, .hand = {hand[0], hand[1]}, .f = {e.fingers[0], e.fingers[1]}, .look = {}, .node = {}, .shown = {}, .muzzle = {}, .aim = aim, .skin = std::move(seen.skin)}; const bool visible = look_in < 1.f && ladder.on < .98f; auto xf = [&](const Xf& q) { return g.view * mat(q); };
    if (visible) put(d.body, x, 0, optic_mesh ? d.no_irons : d.all)->tint = heat_body;
    for (const Part& q : d.parts) {
        const Xf now = place(q.id); const bool empty = w.mag == 0 && !e.tracked[q.id] && d.empty_hides.find(q.name) != std::string::npos, gone = e.hidden[q.id] || empty || (q.name == "dart" && g.since < .16f) || (q.name == "scope8" && optic_mesh) || (q.name == "shell" && w.reserve == 0 && !e.tracked[q.id]); seen.node[q.id] = now; seen.shown[q.id] = !gone; if (gone) g.node_shown[q.id].any = false; if (gone || !visible) continue;
        const quat round = quat_axis({0, 0, 1}, q.spins != 0 ? g.spun * DEG : 0.f); DrawItem* i = put(e.magx && q.mesh_long ? q.mesh_long : q.mesh, xf(now * Xf{{}, round}) * mat_scale(e.scale[q.id]), q.id); i->tint = q.name == "mag" || q.name == "box" ? heat_body : q.name == "blade" && g.stab.soft ? BLOODY : heat; if (q.name == "coil") i->emissive = g.since < .10f ? 3.f : w.mag == 0 ? .15f : 1.f;
    }
    if (d.nose && !d.noses.empty()) {                       // the rockets that look out of the pack
        static const int MAG = node_id("mag"); const int size = weapon_mag_size(w), left = std::clamp(m && t >= m->fresh ? std::min(size, (int)w.mag + (int)w.reserve) : (int)w.mag, 0, (int)d.noses.size()); seen.noses = seen.shown[MAG] ? left : 0;
        if (visible) for (int i = 0; i < seen.noses; i++) put(d.nose, xf(seen.node[MAG] * d.noses[(size_t)i]), 110 + i)->tint = heat;
    }
    if (e.magx && !e.part(node_id("mag")) && d.mag_extra && visible) put(d.mag_extra, xf(gun * d.mag_seat), 100);
    static const int MINE = node_id("mine"); const bool stands = (p.act == Act::Place || p.act == Act::PlaceSentry) && p.act_t >= PLACE_HIT && stands_there(s, p.act, g.ground.pos(v.alpha));          // for a guest the real one comes a moment later. Until then the one from his hand stays where he put it
    if (m) for (const Thing& q : m->things) if (q.m && !e.part(q.id)) { const Xf now = place(q.id); seen.node[q.id] = now; const bool gone = e.hidden[q.id] || (stands && q.id == MINE); seen.shown[q.id] = !gone; if (gone) { g.node_shown[q.id].any = false; continue; } MeshId mesh = q.m; if (e.magx) for (const Part& r : d.parts) if (r.mesh == q.m && r.mesh_long) mesh = r.mesh_long; if (visible) { DrawItem* i = put(mesh, xf(now), q.id); if (q.id == knife_blade() && g.stab.soft) i->tint = BLOODY; } }
    for (int i = FIRST_NAME; i < MAX_NODES; i++) if (!e.state[i]) g.node_shown[i].any = false;
    auto rides = [&](int on, const Xf& seat) { const Part* q = on == GUN ? nullptr : e.part(on); return q ? gun * (g.node_shown[on].any ? g.node_shown[on].x : to_gun * e.node(on)) * inverse(q->seat) * seat : gun * seat; };
    static const MeshId SUPP = gfx_mesh("att_suppressor"), GRIP = gfx_mesh("att_grip"), LASER = gfx_mesh("att_laser");
    if (visible) { if (optic_mesh) { put(optic_mesh, xf(rides(d.optic_on, d.optic)), 101); if (d.irons_down) put(d.irons_down, x, 102); } if ((at & ATT_SUPPRESSOR) && d.has_tube) put(SUPP, xf(gun * d.tube), 103); if ((at & ATT_GRIP) && d.has_under) put(GRIP, xf(rides(d.grip_on, d.under)), 104); if ((at & ATT_LASER) && d.has_laser) put(LASER, xf(rides(d.laser_on, d.laser)), 105); }
    // the shield of a player who crouches behind it
    if (const f32 thud = shield_draw({.p = &p, .world = &s.world, .eye = v.eye, .rot = v.rot, .yaw = yaw, .floor = g.body.pos(v.alpha).y, .squeeze = squeeze, .aim = aim, .lag = lag.y, .phase = ph, .walk = walk, .wet = g.wet, .dt = dt, .light = zone_light_level(s, v.eye + rotate(v.rot, {0, 0, -1.5f})), .fresh = fresh, .scope = scope, .visible = visible, .flags = FLAGS}, out); thud > 0) g.slow.push({0, -.006f * thud, .002f}, vec3{-.9f, 0, .6f} * (thud * DEG));
    // arms
    static f32 seen_on = 0; ArmPose arm[2]; auto keyed = [&](int i) { const auto c = m->elbow[i].at(t); return vec3{c[0], c[1], c[2]} * .01f; }; const vec3 want_elbow[2] = {m && m->elbow[0].any() ? keyed(0) : down ? vec3{-.30f, -.48f, -.05f} : lerp(d.elbow_l, d.elbow_l + vec3{0, -.05f, 0}, aim), m && m->elbow[1].any() ? keyed(1) : d.elbow_r}; const bool no_elbows = fresh || !g.elbows; for (int i = 0; i < 2; i++) { g.elbow[i] = no_elbows ? want_elbow[i] : damp(g.elbow[i], want_elbow[i], 9.f, dt); arm[i] = {hand[i], e.fingers[i], g.elbow[i] + shot_p * (i ? .85f : .45f)}; if (ladder.on > 0) { arm[i].wrist = ladder_way(i, hand[i], ladder.hand[i], ladder.on, seen_on <= 0); arm[i].f = mix(e.fingers[i], ladder.f[i], ladder.on); const vec3 away = ladder.away[i] * ladder.on; arm[i].wrist.p += away; arm[i].given = ladder.on; arm[i].elbow_at = ladder.elbow[i] + away; arm[i].shoulder = ladder.shoulder[i] + away; seen.hand[i] = arm[i].wrist; seen.f[i] = arm[i].f; } } g.elbows = true; seen.climb = ladder; seen_on = ladder.on;
    if (ladder.on > 0) hands_light(v.eye, smooth01(ladder.on), zone_light_level(s, v.eye), dt, out);
    if (rig_ready()) { const f32 edge = std::tan(fov * .5f); rig_solve(arm, {edge * clampf(out.ui.width / std::max(1.f, out.ui.height), 1.f, 2.6f), edge}, no_elbows ? -1.f : dt, g.skin, seen.look); if (look_in < 1.f) { DrawItem& q = out.skinned(rig_mesh(), g.view, g.last_world, g.skin, scene_key(KeyKind::Viewmodel, 0, 255), ladder.on >= 1.f ? arms_in_world(zone_light_level(s, v.eye)) : FLAGS); q.submesh_mask = rig_mask(p.skin); q.wet = g.wet; q.tint = vec4{ACCENT[p.skin % 4], 1}; } seen.skin = g.skin; }

    // The laser marks where the gun really points: on the aim point at rest, away from it while the hands are busy.
    if ((at & ATT_LASER) && d.has_laser && visible) {
        vec3 lens; quat q; if (!gfx_socket(LASER, "laser", lens, q)) lens = {}; const Xf mount = rides(d.laser_on, d.laser); const vec3 le = mount.p + rotate(mount.r, lens), from = mul_point(g.view, {le.x / squeeze, le.y / squeeze, le.z}); const quat rest = slerp(home.r, quat{}, aim); const vec3 dir = rotate(v.rot, rotate(mount.r * conj(d.laser.r) * conj(rest), {0, 0, -1}));
        const RayHit h = s.world.ray(v.eye, dir, 60.f, 0); const f32 far = h.hit ? h.t : 60.f; const vec3 to = v.eye + dir * far; static const u16 GLOW = fx_sprite("glow");
        if (h.hit) for (const vec2 k : {vec2{.034f, .55f}, vec2{.011f, 5.f}}) { Sprite m2; m2.pos = to - dir * .012f; m2.size = std::max(k.x, far * k.x * .10f); m2.color = {1.f * k.y, .045f * k.y, .030f * k.y, 1.f}; m2.tex = GLOW; m2.flags = SPRITE_ADDITIVE; out.sprites.push_back(m2); }
        Beam line; line.a = from; line.b = from + (to - from) * std::min(1.f, 5.f / std::max(.1f, far)); line.width = .0035f; line.color = {1.f, .04f, .03f, .055f}; line.tex = GLOW; out.beams.push_back(line);
    }
    vec3 mz = d.muzzle; if (vec3 a; (at & ATT_SUPPRESSOR) && d.has_tube) { quat q; if (gfx_socket(SUPP, "muzzle", a, q)) mz = d.tube.p + rotate(d.tube.r, a); } g.muzzle = mul_point(x, mz); g.muzzle_dir = look; g.muzzle_ok = true; seen.muzzle = g.muzzle; seen.sight = gun.p + rotate(gun.r, eye_at); seen.bead = gun.p + rotate(gun.r, bead_at);
    g.last_world = g.view; g.live = true; g.move = m; g.laid = down; g.gun_last = gun; g.view_last = view_soft;
}
} // namespace bf
