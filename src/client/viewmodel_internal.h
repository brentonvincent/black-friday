// First-person arms and guns, what viewmodel.cpp, viewmodel_data.cpp and viewmodel_rig.cpp share. How the data files work: data/viewmodel/README.md.
// Everything is worked out in eye space: origin = the eye, +X right, +Y up, -Z ahead, metres.
#pragma once
#include "client/client.h"
#include "asset/json.h"
namespace bf::fp {
struct Xf { vec3 p; quat r; };                              // first turned, then moved
inline Xf operator*(const Xf& a, const Xf& b) { return {a.p + rotate(a.r, b.p), normalize(a.r * b.r)}; }
inline Xf inverse(const Xf& a) { const quat q = conj(a.r); return {rotate(q, -a.p), q}; }
inline Xf mix(const Xf& a, const Xf& b, f32 t) { return {lerp(a.p, b.p, t), slerp(a.r, b.r, t)}; }
inline mat4 mat(const Xf& a) { return mat_trs(a.p, a.r); }
inline quat quat_deg(vec3 ypr) { return quat_yaw_pitch_roll(ypr.x * DEG, ypr.y * DEG, ypr.z * DEG); }

// ---- hands ----
// 21 angles in degrees: thumb (abduct, flex, twist, second joint, last joint), then index, middle, ring, little finger (sideways, knuckle, middle joint, last joint). The same order as art/fparms/rig.py.
struct Fingers { std::array<f32, 21> a{}; };
inline Fingers mix(const Fingers& a, const Fingers& b, f32 t) { Fingers o; for (size_t i = 0; i < 21; i++) o.a[i] = lerpf(a.a[i], b.a[i], t); return o; }
struct Grasp { Xf at; Fingers f; bool left = false, known = false; };       // the wrist in the axes of the thing it holds
const Grasp& grasp(const std::string& name);                // "wpn_rifle/grip_r", "wpn_rifle_mag/l", "pose/relaxed" (only the fingers count). An unknown name gives a relaxed hand and one line in the log
struct ArmPose { Xf wrist; Fingers f; vec3 elbow; f32 given = 0; vec3 elbow_at, shoulder; };        // elbow: where it would like to be, in eye space. given: 0..1, how much elbow_at and shoulder count instead (on a ladder)
struct ArmLook { f32 twist = 0, bend = 0, hidden = 0; vec3 elbow, end; };           // for the tests: roll between elbow and hand, bend of the wrist (degrees), places of the elbow and of the cut end of the sleeve, how far that end is outside the picture (metres)
bool rig_ready();
void rig_solve(const ArmPose (&arm)[2], vec2 edge, f32 dt, std::vector<mat4>& skin, ArmLook (&look)[2]); // arm[0] = left. edge: tangents of half the picture's width and height. dt: seconds since the picture before, below 0 = there was none. Fills one skinning matrix per bone of `fparms`, eye space
MeshId rig_mesh(); u64 rig_mask(int skin);                  // arms and the submeshes of one of the four pairs of clothes

// ---- curves and moves ----
struct Curve {                                              // n numbers (up to six) over time, smooth, flat at its turning points so that nothing swings past a key
    struct Key { f32 t; std::array<f32, 6> v, m; }; std::vector<Key> k; int n = 1;
    std::array<f32, 6> at(f32 t) const; bool any() const { return !k.empty(); }
};
constexpr int VIEW = 0, GUN = 1, HAND_L = 2, HAND_R = 3, FIRST_NAME = 4, MAX_NODES = 48;             // nodes: things that other things can be attached to. Parts of guns and items get their number from node_id()
int node_id(std::string_view name); const std::string& node_name(int id);
struct Place {                                              // where a hand or a thing is at a moment
    f32 t = 0; int on = VIEW; const Grasp* g = nullptr; Xf off; bool seat = false, hidden = false, via = false, home = false; f32 open = 0; vec3 arc; const Fingers* f = nullptr;
};                                                          // home: the hand's usual hold on this gun. arc: how far the way TO this place bends, metres in eye space. via: passes through without stopping. open: 0..1 fingers spread
using Track = std::vector<Place>;
struct Thing { int id = 0; std::string mesh; MeshId m = 0; Track way; Xf in; bool has_in = false; };         // in: where it comes from when it was not there before, relative to its place, in the axes of the view
struct Move {
    f32 len = 1; bool loop = false; f32 blend = .16f, finger_off = 0;           // blend: seconds in which the pose before melts into this one. len: only for moves that do not follow Player::act_len
    Curve gun; Track hand[2]; std::vector<Thing> things; std::vector<std::pair<int, Curve>> parts; Curve elbow[2];          // elbow: where they would like to be, cm in eye space, fixed or keyed
    struct Kick { f32 t; vec3 p, r; }; std::vector<Kick> kicks; f32 steady = 0;                // steady: how much of bob and sway is taken out while it runs
    f32 fresh = 2;                                          // from here on the pack of a launcher is a new one and shows the rockets it will have
};
// What a shot does to the gun in his hands: `kick` in the file of the gun. Every gun has its own weight here, that is how a hand tells them apart. The rules (how far the aim climbs) know nothing about it.
struct Feel {
    vec3 p{0, .004f, .02f}, r{1.2f, .5f, .8f};              // one shot: right, up, back in metres. Pitch, yaw, roll in degrees (right, yaw and roll to a random side)
    f32 snap = 40, snap_z = .60f, push = 13, push_z = .80f, share_snap = .74f, share_push = .40f;        // two springs: how fast hands and gun jump, how fast arms and shoulder follow (higher = quicker, _z lower = swings longer), and how much of the shot each of them gets
    vec3 pivot; f32 sights = 0, aim_p = .50f, aim_r = .28f, aim_push = 1; // pivot: what the gun turns about, seen from the grip (wrist, elbow, shoulder). sights: how far front and rear sight part while he aims, 0..1. aim: what is left of the shot then, aim_push: and of that part of it which arms and shoulder take
    vec3 rattle; f32 first = 1, later = 1, later_by = .28f; // rattle: from shot to shot to the other side (metres, yaw and roll in degrees). first, later: the first round of a row counts this much, the last ones this much. later_by: how soon (.28 = the tenth, 3 = the second)
    vec3 row_p, row_r; f32 row_shots = 4, row_held = 1, row_back = .2f; bool row = false;          // where a row of shots carries the gun: reached after so many shots, then he gets a grip on it and only `held` of it is left. back: seconds until it has come down
    vec3 after_p, after_r;                                  // and what it does when he lets go of the trigger after a row
};
struct Part {                                               // a mesh of its own on the gun. How far it is out of its place: 0..1 along `slide` and 0..1 of `turn`
    int id = 0, on = GUN; std::string name; MeshId mesh = 0, mesh_long = 0; Xf seat; vec3 slide, turn, scale{1, 1, 1}; Curve fire; bool lock = false; f32 per_shot = 0, spins = 0;       // on: rides on another part. fire: over the seconds after a shot. lock: stays out while nothing is chambered. per_shot: degrees about Z. spins: degrees a second about Z while the barrels of a rotary gun turn at full speed
};
struct GunData {
    bool ready = false; std::string mesh; MeshId body = 0; std::vector<Part> parts; u64 all = ~0ull, no_irons = ~0ull; MeshId irons_down = 0;
    Xf rest, hip, sprint, crouch, wall;                      // rest: carried, close at the shoulder. hip: held out a little for hands that work on it, every move starts from there
    vec3 iron_eye, iron_bead; quat iron_turn;                // where the eye goes when he aims, the point that then lies under the crosshair, and how the gun is turned for that
    vec3 elbow_l{-.16f, -.50f, -.12f}, elbow_r{.26f, -.46f, -.02f}; const Grasp *hold_l = nullptr, *hold_r = nullptr, *off_r = nullptr, *foregrip = nullptr; int hold_l_on = GUN; bool one_hand = false;
    f32 mass = 1; Feel feel;                                 // mass: 1 = a rifle, heavier things follow the view later and swing longer
    Curve recoil;                                           // what a shot of a very heavy gun does to it, written out by hand: seconds since the shot, on top of the springs
    MeshId nose = 0; std::vector<Xf> noses;                 // a launcher with a pack of tubes: one nose for every rocket that is left, at these places of the part `mag`
    int optic_on = GUN, grip_on = GUN, laser_on = GUN; Xf optic, under, laser, tube; bool has_optic = false, has_under = false, has_laser = false, has_tube = false; MeshId mag_extra = 0; Xf mag_seat;       // seats of the attachments. mag_extra: an extended magazine that is drawn in addition (longer tube of the shotgun)
    Xf free_l{{-.17f, -.34f, -.36f}, {}}; std::string empty_hides; f32 rpm = 600; std::unordered_map<std::string, Move> moves; vec3 muzzle; f32 length = .5f;     // free_l: the left hand of a one-handed thing
};
const GunData& gun_data(WeaponId id);
const Move* find_move(const GunData& g, const char* name);  // the gun's own, else the common one, else nullptr
void data_reset();                                          // the test program changes files while it runs
int data_errors();                                          // unknown holds, meshes and names met so far (each one is in the log)

// Two layers of springs move everything: a quick one (hands and gun) and a slow one (arms and shoulder). A push is given as the farthest point it shall reach.
struct Layer { Spring3 p, r; f32 w = 1, z = .5f, c = 1; Layer(f32 w_, f32 z_) { tune(w_, z_); } void tune(f32 w_, f32 z_) { w = w_; z = z_; c = w * std::exp(z / std::sqrt(1 - z * z) * std::atan(std::sqrt(1 - z * z) / z)); } void push(vec3 far_p, vec3 far_r) { p.v += far_p * c; r.v += far_r * c; } void step(f32 dt) { p.step({}, w * w, 2 * z * w, dt); r.step({}, w * w, 2 * z * w, dt); } };

// ---- the difference between what was shown and what a new move wants: keeps the speed of the old motion and dies away ----
inline quat turn_of(vec3 w) { const f32 a = length(w); return a > 1e-6f ? quat_axis(w / a, a) : quat{}; }
inline vec3 vector_of(quat q) { if (q.w < 0) q = {-q.x, -q.y, -q.z, -q.w}; const vec3 v{q.x, q.y, q.z}; const f32 s = length(v); return s > 1e-6f ? v * (2.f * std::atan2(s, q.w) / s) : v * 2.f; }
inline vec3 clamp_len(vec3 v, f32 most) { const f32 l = length(v); return l > most ? v * (most / l) : v; }
struct Melt {
    Spring3 p, r; bool on = false;
    void start(const Xf& shown, const Xf& now, vec3 vp, vec3 vr) { p.x = shown.p - now.p; p.v = clamp_len(vp, 3.f); r.x = vector_of(shown.r * conj(now.r)); r.v = clamp_len(vr, 18.f); on = true; }
    void step(f32 speed, f32 dt) { if (!on) return; p.step({}, speed * speed, 2 * speed, dt); r.step({}, speed * speed, 2 * speed, dt); if (length2(p.x) < 1e-10f && length2(r.x) < 1e-8f && length2(p.v) < 1e-7f) on = false; }
    Xf over(const Xf& x) const { return on ? Xf{x.p + p.x, normalize(turn_of(r.x) * x.r)} : x; }
};
struct Shown { Xf x; vec3 vp, vr; bool any = false; void set(const Xf& n, f32 dt) { if (any && dt > 1e-5f) { vp = (n.p - x.p) / dt; vr = vector_of(n.r * conj(x.r)) / dt; } else vp = vr = {}; x = n; any = true; } };

// ---- both hands on a ladder (viewmodel_climb.cpp) ----
struct ClimbScene { const Sim* s = nullptr; const Player* p = nullptr; int me = 0; vec3 eye, feet; quat rot; vec2 edge{1.49f, .84f}; f32 dt = 0; bool fresh = false; };           // feet: between the last two ticks, like the eye. edge: half the width and height of the picture one meter ahead
struct ClimbHands { f32 on = 0; Xf hand[2]; Fingers f[2]; vec3 elbow[2], shoulder[2], away[2]; int mode = 0; bool holds[2] = {}; f32 rung[2] = {-1, -1}; Xf frame; };       // on: 0..1 from the gun to the ladder. Eye space. away: a hand outside the picture is drawn this much further out, so that its arm does not lie across the view. mode: 1 rungs, 2 sliding, 3 getting on from above, 4 over the edge. holds: this hand is closed round the ladder and does not move. frame: the ladder in the world
void climb_reset(); ClimbHands climb_hands(const ClimbScene& c); bool climb_busy(const Player& p);

// ---- the riot shield in front of the crouching player (viewmodel_shield.cpp) ----
struct ShieldScene { const Player* p = nullptr; const CollisionWorld* world = nullptr; vec3 eye; quat rot; f32 yaw = 0, floor = 0, squeeze = 1, aim = 0, lag = 0, phase = 0, walk = 0, wet = 0, dt = 0, light = 1; bool fresh = false, scope = false, visible = true; u32 flags = 0; };       // lag: how far the gun is behind the turn of the view, radians. light: how lit the place is, 0..1
void shield_reset(); bool shield_stands(mat4& at); int shield_cracks(f32 left);           // cracks: 0 whole, 1 from 60 %, 2 from 25 % of SHIELD_HP. The others see the same steps (characters.cpp)
f32 shield_event(const SimEvent& e);                        // ShieldBlock or ShieldBreak of this player: how hard it was, about 1
f32 shield_draw(const ShieldScene& c, Scene& out);          // 1 in the moment when it lands on the floor, else 0

// What was drawn last, for the test program.
struct Probe { ClimbHands climb; bool drawn = false; int noses = 0; f32 spun = 0; WeaponId id = WeaponId::None; const Move* move = nullptr; f32 t = 0; Xf gun, hand[2]; Fingers f[2]; ArmLook look[2]; Xf node[MAX_NODES]; bool shown[MAX_NODES] = {}; vec3 muzzle{}, sight{}, bead{}; f32 aim = 0; std::vector<mat4> skin; };          // sight: where the eye point of the sights is, zero when the eye is exactly behind. bead: what should lie under the crosshair then them
void dice_are(u32 seed); void shield_dice_are(u32 seed);    // the chance in kicks and jolts goes on from here: a test that compares two runs throws the same dice in both
const Probe& probe();
} // namespace bf::fp
