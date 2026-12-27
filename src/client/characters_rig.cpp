// The pose of one person. Nothing here plays "a clip": the clips are taken apart into hips, chest, head and limbs and put together again every frame.
//   Legs   Each foot has a place in the world. While it carries weight it does not move, whatever the body does; in between it swings along the path of the walk, run or sidestep that fits speed and direction.
//   Trunk  Hips follow the legs, the chest follows the gun, the spine shares what lies between, the head looks where he looks.
//   Hands  The gun is placed first (exactly on the line of fire while he aims, with its recoil), then both hands are brought to it.
#include "client/characters_internal.h"
#include <memory>
namespace bf::people {
namespace {
constexpr const char* BONE_NAME[BONES] = {"root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head", "clavicle_l", "upperarm_l", "forearm_l", "hand_l", "fingers_l", "thumb_l", "clavicle_r", "upperarm_r", "forearm_r", "hand_r", "fingers_r", "thumb_r", "thigh_l", "calf_l", "foot_l", "toe_l", "thigh_r", "calf_r", "foot_r", "toe_r", "weapon", "prop_l"};
constexpr const char* CLIP_NAME[CLIPS] = {"idle_rifle", "idle_pistol", "aim_rifle", "aim_pistol", "crouch_idle", "shield_idle", "heavy_fire", "run_pistol", "fire_rifle", "fire_pistol", "hit_front", "hit_back", "hit_head", "reload_rifle", "reload_pistol", "throw", "melee", "stagger", "vault", "land", "rappel", "handler_point", "sabotage", "use",
    "downed_idle", "downed_crawl", "revive_helper", "revive_friend", "revive_rise", "death_f", "death_b", "death_side", "kick", "slide", "climb", "phone", "medkit", "place", "shield_bash", "cover", "go_down", "thrust_rifle", "thrust_pistol", "thrust_knife", "fall_leg_r", "fall_leg_l", "fall_shield_r", "fall_shield_l", "tube_aim", "tube_low", "tube_load", "spin_aim", "spin_load", "place_tall", "stagger_shield"};
struct GaitDef { const char *clip, *spare; f32 duty, heading; bool back; };                      // back: the clip played backward, which is what walking backward looks like
constexpr GaitDef GAIT[GAITS] = {{"walk_f", "", .61f, 0, false}, {"walk_b", "", .64f, PI, false}, {"strafe_l", "", .60f, PI * .5f, false}, {"strafe_r", "", .60f, -PI * .5f, false}, {"run_f", "", .325f, 0, false}, {"run_b", "run_f", .37f, PI, false}, {"sprint_f", "", .232f, 0, false},
    {"crouch_walk", "", .63f, 0, false}, {"crouch_walk", "", .63f, PI, true}, {"heavy_walk", "", .66f, 0, false}, {"shield_walk", "", .66f, 0, false}, {"push_cart", "", .61f, 0, false}};
constexpr int STEPS = 48; constexpr u8 FOOT[2] = {FOOT_R, FOOT_L}, TOE[2] = {TOE_R, TOE_L}, CALF[2] = {CALF_R, CALF_L}, THIGH[2] = {THIGH_R, THIGH_L};
constexpr f32 HEEL_BACK = .072f, FAR_TURN = 1.0f;           // FAR_TURN: how far the hips turn away from the chest before the legs go sideways instead
constexpr f32 SPINE[2] = {.30f, .66f}, NECK_SHARE = .45f;   // how the spine shares the turn between hips and chest: the same numbers the clips were made with

inline quat rx(f32 a) { return {std::sin(a * .5f), 0, 0, std::cos(a * .5f)}; } inline quat ry(f32 a) { return ry_free(a); } inline quat rz(f32 a) { return {0, 0, std::sin(a * .5f), std::cos(a * .5f)}; }
inline quat turn_from(vec3 v) { const f32 a = length(v), k = a > 1e-6f ? std::sin(a * .5f) / a : .5f; return normalize(quat{v.x * k, v.y * k, v.z * k, std::cos(a * .5f)}); }
inline f32 frac(f32 a) { return a - std::floor(a); }

// ---- feet as keys ----
// The foot rolls over the heel while the toes point ahead and up, over the ball in every other position, also when the heel swings up behind him until the sole looks at the sky.
inline bool on_heel(vec3 heel_to_ball, quat yaw) { return heel_to_ball.y >= 0 && dot(heel_to_ball, rotate(yaw, {0, 0, -1})) > 0; }
// How far a foot is rolled: toes up at most a quarter turn, toes down as far as the heel gets behind him. Mixing two of them goes through these angles, never the short way over the toes.
inline f32 roll_of(quat t) { const f32 a = wrap_pi(2 * std::atan2(t.x, t.w)); return a > 1.5f ? a - TAU : a; }
quat tilt_mix(quat a, quat b, f32 t) { const f32 x = roll_of(a), y = roll_of(b); return normalize(rx(lerpf(x, y, t)) * nlerp(conj(rx(x)) * a, conj(rx(y)) * b, t)); }
void tilt_keep(Leg& l, quat now, quat goal) { const f32 x = roll_of(now), y = roll_of(goal); l.off_pitch = x - y; l.off_tilt = conj(rx(x)) * now * conj(conj(rx(y)) * goal); }      // the difference to the path, to be let go of slowly
quat tilt_off(const Leg& l, quat goal, f32 w) { const f32 y = roll_of(goal); return normalize(rx(y + l.off_pitch * w) * nlerp(quat{}, l.off_tilt, w) * (conj(rx(y)) * goal)); }
FootKey foot_key(const Rig& r, int f, vec3 ankle, quat q, quat toe) {
    // Which way it points is read from its ankle axis: when the heel swings up behind him in a sprint the toes point backward for a moment, the axis does not.
    FootKey k; const vec3 h = rotate(q, r.heel[f]), b = rotate(q, r.ball[f]), d = b - h, side = rotate(q * conj(r.rest[FOOT[f]]) * ry(r.toe_out[f]), vec3{1, 0, 0}), way = std::fabs(side.y) < .8f ? cross({0, 1, 0}, side) : vec3{d.x, 0, d.z}; k.yaw = yaw_from_dir({way.x, 0, way.z}); const quat y = ry(k.yaw); k.tilt = conj(y) * q; k.toe = toe;
    k.base = on_heel(d, y) ? ankle + h - rotate(y, r.flat_heel[f]) : ankle + b - rotate(y, r.flat_ball[f]); return k;
}
void foot_place(const Rig& r, int f, const FootKey& k, vec3& ankle, quat& q) {
    const quat y = ry(k.yaw); q = y * k.tilt; const vec3 h = rotate(q, r.heel[f]), b = rotate(q, r.ball[f]); ankle = k.base + (on_heel(b - h, y) ? rotate(y, r.flat_heel[f]) - h : rotate(y, r.flat_ball[f]) - b);
}
// The feet of a frame that has not become a pose yet.
FootKey foot_of(const Rig& r, const Frame& f, int i) {
    quat q = f.hips * r.rest[PELVIS]; vec3 at = f.at; for (u8 n : {THIGH[i], CALF[i], FOOT[i]}) { at += rotate(q, f.limb[n].t); q = q * f.limb[n].r; } return foot_key(r, i, at, q, f.limb[TOE[i]].r);
}
FootKey path_at(const Gait& g, int f, f32 q) {
    const std::vector<FootKey>& p = g.path[f]; const f32 at = frac(q) * STEPS; const size_t i = std::min((size_t)at, (size_t)STEPS - 1); const f32 k = at - (f32)i; const FootKey &a = p[i], &b = p[i + 1];
    FootKey o; o.base = lerp(a.base, b.base, k); o.yaw = a.yaw + wrap_pi(b.yaw - a.yaw) * k; o.tilt = nlerp(a.tilt, b.tilt, k); o.toe = nlerp(a.toe, b.toe, k); return o;
}

std::unique_ptr<Rig> load() {
    const Skeleton* s = skeleton_get("human"); if (!s) return nullptr;
    auto r = std::make_unique<Rig>(); r->sk = *s;
    if (const Skeleton* more = vfs_exists("anim/human_run.bfa") ? skeleton_get("human_run") : nullptr; more && more->bones.size() == s->bones.size()) for (const Clip& c : more->clips) { if (i32 i = r->sk.find_clip(c.name); i >= 0) r->sk.clips[(size_t)i] = c; else r->sk.clips.push_back(c); }      // clips only this file needs: art/characters/run_clips.py
    const Skeleton& sk = r->sk; for (int i = 0; i < BONES; i++) { r->b[i] = sk.find_bone(BONE_NAME[i]); if (r->b[i] < 0) { LOGE("characters: the person has no bone '%s', nobody is drawn", BONE_NAME[i]); return nullptr; } r->rest[i] = quat_from_mat(sk.bind_model[(size_t)r->b[i]]); r->at[i] = sk.bind_model[(size_t)r->b[i]].pos(); }
    for (int i = 0; i < CLIPS; i++) r->clip[i] = sk.find_clip(CLIP_NAME[i]);
    r->eye = rotate(conj(r->rest[HEAD]), {.032f, .070f, -.087f}); r->thigh = dist(r->at[THIGH_R], r->at[CALF_R]); r->calf = dist(r->at[CALF_R], r->at[FOOT_R]); r->sole = r->at[FOOT_R].y;
    for (int f = 0; f < 2; f++) {
        const vec3 a = r->at[FOOT[f]], t = r->at[TOE[f]], under{a.x, 0, a.z}, ball{t.x, 0, t.z}; const f32 y = yaw_from_dir(ball - under); const vec3 heel = under - dir_from_yaw_pitch(y, 0) * HEEL_BACK; r->toe_out[f] = y;
        r->heel[f] = rotate(conj(r->rest[FOOT[f]]), heel - a); r->ball[f] = rotate(conj(r->rest[FOOT[f]]), ball - a); r->flat_heel[f] = rotate(ry(-y), heel - under); r->flat_ball[f] = rotate(ry(-y), ball - under);
    }
    for (int i = 0; i < GAITS; i++) {
        const GaitDef& d = GAIT[i]; Gait& g = r->gait[i]; g.clip = sk.find_clip(d.clip); g.back = d.back; g.heading = d.heading; g.duty = d.duty; if (g.clip < 0 && d.spare[0]) { g.clip = sk.find_clip(d.spare); g.back = true; g.duty = .325f; }
        if (g.clip < 0) { LOGW("characters: clip '%s' is missing", d.clip); continue; }
        const Clip& c = sk.clips[(size_t)g.clip]; g.stride = std::max(.1f, c.stride); g.secs = std::max(.05f, c.duration()); Frame fr; quat sum{0, 0, 0, 0};
        for (int f = 0; f < 2; f++) { g.path[f].resize(STEPS + 1); for (int n = 0; n <= STEPS; n++) { f32 q = (f32)n / STEPS; if (g.back) q = g.duty - q; const f32 u = frac(q + (f ? .5f : 0.f)); frame_take(*r, g.clip, u * g.secs, fr); g.path[f][(size_t)n] = foot_of(*r, fr, f); if (!f && n < STEPS) { const quat a = fr.chest; const f32 s = sum.w * a.w + sum.x * a.x + sum.y * a.y + sum.z * a.z < 0 ? -1.f : 1.f; sum = {sum.x + a.x * s, sum.y + a.y * s, sum.z + a.z * s, sum.w + a.w * s}; } }
            const vec3 h = dir_from_yaw_pitch(g.heading, 0); g.middle[f] = .5f * (dot(path_at(g, f, 0).base, h) + dot(path_at(g, f, g.duty).base, h)); }
        g.chest = normalize(sum);
    }
    // How the hands of the clips hold the two guns they were made with.
    auto left = [&](int clip) { Pose p; std::vector<mat4> m; pose_sample(sk, r->clip[clip], 0, p); pose_to_model(sk, p, m); return inverse_affine(m[(size_t)r->b[WEAPON]]) * m[(size_t)r->b[HAND_L]]; };
    r->rifle_l = left(AIM_RIFLE); r->pistol_l = left(AIM_PISTOL);
    auto grasp = [&](Rig::Grasp& g, int clip, vec3 at) { g.hand = r->rifle_l; g.at = r->rifle_grip; if (r->clip[clip] < 0) return; g.hand = left(clip); g.at = at; Pose p; pose_sample(sk, r->clip[clip], 0, p); g.fingers = p[(size_t)r->b[FINGERS_L]].r; g.thumb = p[(size_t)r->b[THUMB_L]].r; g.own = true; };
    { Pose p; std::vector<mat4> m; pose_sample(sk, r->clip[RELOAD_RIFLE], 1.40f, p); pose_to_model(sk, p, m); r->mag_hand = inverse_affine(m[(size_t)r->b[PROP_L]]) * m[(size_t)r->b[HAND_L]]; }
    grasp(r->bar, TUBE_AIM, {0, .012f, -.205f}); grasp(r->iron, SPIN_AIM, {-.004f, .231f, -.188f});
    { Pose p; pose_sample(sk, r->clip[SHIELD_IDLE], 0, p); r->fist = p[(size_t)r->b[PROP_L]]; }
    { Pose p; std::vector<mat4> m; pose_sample(sk, r->clip[REVIVE_HELPER], .4f, p); pose_to_model(sk, p, m); const mat4 chest = mat_trs(r->at[CHEST], r->rest[CHEST]); r->on_back = inverse_affine(chest) * mat_translate({.03f, -.11f, 0}) * chest * inverse_affine(m[(size_t)r->b[CHEST]]) * m[(size_t)r->b[WEAPON]]; for (int i = 0; i < 2; i++) { pose_sample(sk, r->clip[i ? IDLE_PISTOL : IDLE_RIFLE], 0, p); r->in_hand[i] = p[(size_t)r->b[WEAPON]]; } }
    r->in_belt = inverse_affine(mat_trs(r->at[PELVIS], r->rest[PELVIS])) * mat_trs(r->at[PELVIS] + vec3{.190f, .160f, .062f}, ry(-.314f) * rx(-1.990f)); return r;      // a little behind the hip bone: the only place free on all four friends
}
}
const Rig* rig() { static const std::unique_ptr<Rig> r = load(); return r.get(); }
mat4 hook_of(const Rig& r, const std::vector<mat4>& M, WeaponId id, int slot, f32 back, f32 floor) {
    const Gun& g = gun_of(id); auto mirrored = [](const mat4& m) { const quat q = quat_from_mat(m); return mat_trs({-m.pos().x, m.pos().y, m.pos().z}, {q.x, -q.y, -q.z, q.w}); };
    if (!wdef(id).two_handed) { const mat4 hips = mat_trs(r.at[PELVIS], r.rest[PELVIS]); return M[(size_t)r.b[PELVIS]] * (slot ? inverse_affine(hips) * mirrored(hips * r.in_belt) : r.in_belt); }
    const f32 out = g.thick + std::max(0.f, back - .165f); const mat4 m = slung_gun(r, M[(size_t)r.b[CHEST]], g.muzzle, floor, out, slot); if (wdef(id).cls != WeaponClass::Crossbow) return m;
    const quat q = quat_from_mat(m); const vec3 away = rotate(quat_from_mat(M[(size_t)r.b[CHEST]]) * conj(r.rest[CHEST]), {0, 0, 1}); const quat flat = q * quat_axis({0, 0, 1}, dot(rotate(q * quat_axis({0, 0, 1}, PI * .5f), {0, 1, 0}), away) > 0 ? PI * .5f : -PI * .5f); return mat_trs(m.pos() + away * .025f, flat);      // a crossbow lies with its underside to him, or half of the bow would be in his back
}
mat4 slung_gun(const Rig& r, const mat4& chest, vec3 muzzle, f32 floor, f32 thick, int slot) { mat4 m = chest * r.on_back; if (slot) { const mat4 rest = mat_trs(r.at[CHEST], r.rest[CHEST]), a = rest * r.on_back; const quat q = quat_from_mat(a); m = chest * inverse_affine(rest) * mat_trs({-a.pos().x, a.pos().y, a.pos().z}, {q.x, -q.y, -q.z, q.w}); } if (thick > 0) { const vec3 out = rotate(quat_from_mat(chest) * conj(r.rest[CHEST]), {0, 0, thick}); m.m[3][0] += out.x; m.m[3][1] += out.y; m.m[3][2] += out.z; } m.m[3][1] += std::max(0.f, floor + .02f - mul_point(m, muzzle).y); return m; }

void frame_take(const Rig& r, int clip, f32 t, Frame& f) {
    static thread_local Pose p; pose_sample(r.sk, clip, t, p); quat q = p[(size_t)r.b[ROOT]].r * p[(size_t)r.b[PELVIS]].r; f.hips = q * conj(r.rest[PELVIS]); f.at = p[(size_t)r.b[ROOT]].t + rotate(p[(size_t)r.b[ROOT]].r, p[(size_t)r.b[PELVIS]].t);
    for (u8 n : {SPINE1, SPINE2, CHEST}) q = q * p[(size_t)r.b[n]].r;
    f.chest = q * conj(r.rest[CHEST]); f.head = q * p[(size_t)r.b[NECK]].r * p[(size_t)r.b[HEAD]].r * conj(r.rest[HEAD]); for (int i = 0; i < BONES; i++) f.limb[i] = p[(size_t)r.b[i]];
}
void frame_mix(Frame& a, const Frame& b, f32 w, int parts) {
    if (w <= .0005f) return;
    auto one = [&](int i) { a.limb[i].r = nlerp(a.limb[i].r, b.limb[i].r, w); a.limb[i].t = lerp(a.limb[i].t, b.limb[i].t, w); };
    if (parts & LOWER) { a.hips = nlerp(a.hips, b.hips, w); a.at = lerp(a.at, b.at, w); for (int i = THIGH_L; i <= TOE_R; i++) one(i); }
    if (parts & UPPER) { a.chest = nlerp(a.chest, b.chest, w); a.head = nlerp(a.head, b.head, w); for (int i = CLAV_L; i <= THUMB_R; i++) one(i); one(WEAPON); one(PROP_L); }
}
// Two steps cover this much ground: people lengthen their stride as they get faster, from .6 m steps in a slow walk to 2 m in a sprint.
f32 cycle_length(f32 v, bool crouch, bool back) {
    if (crouch) return 1.36f * std::pow(std::max(.12f, v) / 1.46f, .66f);
    const f32 l = v < 1.37f ? 1.46f * std::pow(std::max(.08f, v) / 1.37f, .60f) : v < 4.f ? lerpf(1.46f, 2.80f, (v - 1.37f) / 2.63f) : v < 6.67f ? lerpf(2.80f, 4.f, (v - 4.f) / 2.67f) : 4.f * v / 6.67f; return back ? l * .82f : l;
}

namespace {
// Between two clips every joint takes the short way, and for legs that way can lead through the floor (from lying to sitting, into a slide). Foot and knee are lifted back onto it:
// the foot straight up; the knee turns around the line from hip to ankle until it is free, no faster than a knee can and never by way of the floor.
void off_floor(const Rig& r, Pose& pose, std::vector<mat4>& M, int n, vec3 last, f32 dt, f32 floor) {
    const i32 T = r.b[THIGH[n]], C = r.b[CALF[n]], F = r.b[FOOT[n]]; const mat4 foot = M[(size_t)F]; const quat sole = quat_from_mat(foot); const vec3 h = M[(size_t)T].pos(); vec3 a = foot.pos();
    const f32 low = std::min(mul_point(foot, r.heel[n]).y, mul_point(foot, r.ball[n]).y) + .010f - floor; const bool deep = low < 0; if (deep) a.y -= low;
    vec3 line = a - h; const f32 d = length(line); if (d < .05f) return; line = line * (1 / d); const f32 steep = std::sqrt(std::max(0.f, 1 - line.y * line.y)); if (steep < .05f) { if (deep) ik_two_bone(r.sk, pose, M, T, C, F, a, M[(size_t)C].pos(), 1.f, &sole); return; }
    const vec3 e = (vec3{0, 1, 0} - line * line.y) * (1 / steep), s = cross(line, e); auto around = [&](vec3 v) { return std::atan2(dot(v, s), dot(v, e)); };      // where on its circle the knee is: 0 = at the highest point
    const f32 along = clampf((r.thigh * r.thigh - r.calf * r.calf + d * d) / (2 * d), -r.thigh, r.thigh), ring = std::sqrt(std::max(0.f, r.thigh * r.thigh - along * along)); if (ring < .02f && !deep) return;
    const f32 is = around(M[(size_t)C].pos() - h), was = length2(last - line * dot(last, line)) > 1e-3f ? around(last) : is, most = std::acos(clampf((.055f + floor - h.y - line.y * along) / std::max(.02f, ring * steep), -1.f, 1.f));      // most: from there on it would be in the floor
    const f32 to = std::fabs(is) <= most ? is : std::copysign(most, std::fabs(is) > PI - .6f ? was : is), way = most < 3.0f ? to - was : wrap_pi(to - was), at = was + clampf(way, -18.f * dt, 18.f * dt);
    if (deep || std::fabs(wrap_pi(at - is)) > .01f) ik_two_bone(r.sk, pose, M, T, C, F, a, lerp(h, a, .5f) + (e * std::cos(at) + s * std::sin(at)) * 2.f, 1.f, &sole);
}

void to_pose(const Rig& r, const Frame& f, Pose& p) {
    p.resize(r.sk.bones.size()); for (int i = 0; i < BONES; i++) p[(size_t)r.b[i]] = f.limb[i];
    const quat h = f.hips * r.rest[PELVIS], a = slerp(f.hips, f.chest, SPINE[0]) * r.rest[SPINE1], b = slerp(f.hips, f.chest, SPINE[1]) * r.rest[SPINE2], c = f.chest * r.rest[CHEST], n = slerp(f.chest, f.head, NECK_SHARE) * r.rest[NECK], e = f.head * r.rest[HEAD];
    p[(size_t)r.b[ROOT]] = {}; p[(size_t)r.b[PELVIS]] = {normalize(h), f.at}; auto set = [&](u8 i, quat q) { p[(size_t)r.b[i]].r = normalize(q); }; set(SPINE1, conj(h) * a); set(SPINE2, conj(a) * b); set(CHEST, conj(b) * c); set(NECK, conj(c) * n); set(HEAD, conj(n) * e);
}

// Where the middle of the head comes to lie in a frame that has not become a pose yet.
vec3 head_of(const Rig& r, const Frame& f) {
    const quat q[5] = {f.hips * r.rest[PELVIS], slerp(f.hips, f.chest, SPINE[0]) * r.rest[SPINE1], slerp(f.hips, f.chest, SPINE[1]) * r.rest[SPINE2], f.chest * r.rest[CHEST], slerp(f.chest, f.head, NECK_SHARE) * r.rest[NECK]}; const u8 next[5] = {SPINE1, SPINE2, CHEST, NECK, HEAD};
    vec3 at = f.at; for (int i = 0; i < 5; i++) at += rotate(q[i], f.limb[next[i]].t); return at + rotate(f.head, vec3{0, .085f, -.02f});
}

// ---- legs ----
struct Stride { f32 length = 1.4f, duty = .6f, turn[GAITS] = {}, slide[GAITS] = {}; };       // the walk of this moment: turn = how far the hips of each gait go toward the direction of travel, slide = the rest, taken by the feet alone
FootKey stride_key(const Rig& r, const Person& p, const Stride& s, int f, f32 q) {
    FootKey o; o.tilt = o.toe = {0, 0, 0, 0}; f32 sum = 0; vec3 dir;
    auto add = [](quat& a, quat b, f32 w) { if (a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w < 0) w = -w; a = {a.x + b.x * w, a.y + b.y * w, a.z + b.z * w, a.w + b.w * w}; };
    for (int i = 0; i < GAITS; i++) if (const f32 w = p.w[i]; w > .002f && r.gait[i]) {
        const Gait& g = r.gait[i]; const FootKey k = path_at(g, f, q < s.duty ? q / s.duty * g.duty : g.duty + (q - s.duty) / (1 - s.duty) * (1 - g.duty));
        const f32 grow = s.length * s.duty / (g.stride * g.duty); const vec3 h = dir_from_yaw_pitch(g.heading, 0); vec3 b = k.base + h * ((dot(k.base, h) - g.middle[f]) * (grow - 1)); b.y *= clampf(.40f + .60f * grow, .45f, 1.15f);
        b = rotate(ry(s.turn[i] + s.slide[i]), b); const f32 yaw = k.yaw + s.turn[i] + s.slide[i] * .5f; o.base += b * w; dir += dir_from_yaw_pitch(yaw, 0) * w; add(o.tilt, k.tilt, w); add(o.toe, k.toe, w); sum += w;
    }
    if (sum <= 0) return path_at(r.gait[WALK_F], f, q);
    o.base *= 1.f / sum; o.yaw = yaw_from_dir(dir); o.tilt = normalize(o.tilt); o.toe = normalize(o.toe); return o;
}
}

void person_shot(Person& p, WeaponId gun, bool big) {
    const WeaponDef& d = wdef(gun); const f32 g = clampf(d.kick_back * 26.f, .35f, 2.2f); p.shot = 0; p.kick.v += g * (big ? .8f : 1.f); p.climb.v += clampf(d.kick_pitch * DEG * 14.f, .25f, 3.4f) * (big ? .6f : 1.f); p.burst = std::floor(p.burst * 10.f + 1.001f) * .1f; p.flinch.v += vec3{.5f, .22f, 0} * g * .34f;
}
void person_hit(Person& p, vec3 dir, int part, f32 yaw, u32 seed, bool big) {      // seed: which arm or leg (even: the right one)
    const vec3 d = rotate(ry(-yaw), dir); const f32 k = big ? .35f : 1.f; vec3 axis = cross({0, 1, 0}, d); if (p.hurt < .5f) p.flow.change(std::max(p.flow.left, .12f));
    p.hurt = 0; p.hurt_clip = part == HIT_HEAD ? JOLT_HEAD : d.z < 0 ? JOLT_BACK : JOLT_FRONT;       // axis: a push along d tips him over it
    auto push = [k](Spring3& s, vec3 v, f32 most) { s.v += v * (k * (1 - sat(length(s.x) / .42f))); if (const f32 l = length(s.v); l > most) s.v *= most / l; };      // the further he is bent already the less the next one adds: a burst shakes him, it does not fold him
    if (part == HIT_HEAD) push(p.jolt, axis * 14.f, 16);
    else if (part == HIT_LEG || part == HIT_LIMB) { const int f = seed & 1; p.knee[f] = std::max(p.knee[f], k); push(p.flinch, axis * 2.4f + vec3{0, f ? -2.f : 2.f, 0}, 14); }
    else { push(p.flinch, axis * 7.5f + vec3{0, seed & 2 ? 12.f : -12.f, 0}, 14); push(p.jolt, axis * -4.f, 16); }      // one shoulder flies back, the head stays behind for a moment
}

void person_pose(const Rig& r, Person& p, const Ask& k, const CollisionWorld* world, f32 dt) {
    const bool fresh = p.fresh; const Skeleton& sk = r.sk; p.scale = k.size; p.clock = std::fmod(p.clock + dt, 720.f); if (fresh) p.clock = (f32)((u32)(k.pos.x * 97.f + k.pos.z * 31.f) % 37u);
    auto ease = [&](f32 now, f32 want, f32 rate) { return fresh ? want : damp(now, want, rate, dt); }; auto B = [&](u8 i) { return (size_t)r.b[i]; };
    if (!fresh && dist_xz(k.pos, p.at) > 1.2f) for (Leg& l : p.leg) l.looked = false;                                     // put somewhere else: his feet come along
    p.at = k.pos;
    // ---- how he moves ----
    { const vec3 v{k.vel.x, 0, k.vel.z}, old = p.vel; p.vel = fresh ? v : damp(p.vel, v, 17.f, dt); if (dt > 0 && !fresh) p.acc = damp(p.acc, (p.vel - old) / dt, 11.f, dt); }
    const f32 speed = length(p.vel), v = speed / k.size, along = std::max(0.f, dot(p.vel, vec3{k.vel.x, 0, k.vel.z})) / std::max(.1f, speed), pace = p.pace = fresh ? speed : damp(p.pace, along, 40.f, dt); const bool was_moving = p.moving;      // along, pace: the ground he covers. The smoothed speed lags behind when he sets off or brakes, and steps that went by it would come too late
    { bool ahead = false; for (const Leg& l : p.leg) ahead |= l.looked && std::fabs(l.floor_to - k.pos.y) > .05f; p.feel(k.far < 2 ? world : nullptr, k.pos, p.vel, ahead, fresh, k.air || k.climbs, dt); }      // ahead: a foot has found another floor before the rules lift him or let him down
    const f32 steep = length(p.hill); vec3 uphill = steep > .01f ? p.hill / steep : vec3{}; const f32 grade = p.incline * dot(uphill, p.vel) / std::max(.1f, speed), falls = std::max(0.f, -grade), rises = std::max(0.f, grade);      // grade: 1 straight up the stairs, 0 along a step, -1 straight down
    p.moving = !k.whole && !k.air && speed > (p.moving ? .16f : .30f); p.still = p.moving || p.turning ? 0 : p.still + dt;
    auto swing = [&](f32 x, f32 to, f32 rate, f32 most) { return fresh ? to : x + clampf(damp(x, to, rate, dt) - x, -most * dt, most * dt); };      // like ease, but arms need a moment to get going: never more than `most` of the way in a second
    p.crouch = ease(p.crouch, k.crouch ? 1.f : 0.f, 9.f); p.go = ease(p.go, p.moving ? smooth01(speed / .7f) : 0.f, p.moving ? 13.f : 9.f); p.air = ease(p.air, k.air ? 1.f : 0.f, k.air ? 9.f : 16.f); p.cart = ease(p.cart, k.cart ? 1.f : 0.f, 9.f);
    const f32 hurry = k.player && p.shot < .3f ? 2.f : 1.f; p.aim = swing(p.aim, k.aims || k.ready ? 1.f : 0.f, k.aims || k.ready ? 15.f * hurry : k.player ? 12.f : 5.5f, 8.f * hurry);      // hurry: the shot is out already
    p.ready = ease(p.ready, k.ready ? 1.f : 0.f, 9.f); p.ads = ease(p.ads, k.ads, 16.f);
    p.shot += dt; p.hurt += dt; p.cut += dt; p.kick.step(0, 420, 34, dt); p.climb.step(0, 260, 27, dt); p.flinch.step({}, 190, 21, dt); p.jolt.step({}, 240, 20, dt); p.dip.step(0, 150, 21, dt); for (f32& n : p.knee) n = damp(n, 0, 4.2f, dt); p.give = damp(p.give, std::max(p.knee[0], p.knee[1]), 26.f, dt);
    p.open = ease(p.open, k.open, 10.f); p.fed = ease(p.fed, k.feed >= 0 ? 1.f : 0.f, 14.f); p.carry = ease(p.carry, k.toolbox ? 1.f : 0.f, 7.f); if (p.shot < .13f) p.burst = std::min(p.burst + dt, std::floor(p.burst * 10.f + .001f) * .1f + .097f); if (p.burst > 60.f) p.burst -= 60.f;      // burst: the clip of the Heavy shakes ten times a second, one pulse belongs to one shot
    { vec3 a = rotate(ry(-p.root), p.acc); const f32 l = length(a); if (l > 1e-3f) a = a * (std::min(l * .0135f, .20f) / l); p.lean.step(cross({0, 1, 0}, a), 110, 19, dt); }

    // ---- which way the legs face ----
    // Running, they follow the chest at once. Standing, the feet stay where they are until the chest has turned too far for the spine, then he steps around.
    if (fresh) p.root = k.face;
    const f32 root_was = p.root;
    f32 off = wrap_pi(k.face - p.root);
    if (p.moving || k.whole || k.air) { p.root = wrap_pi(p.root + clampf(off * (1 - std::exp(-(k.whole ? 10.f : 15.f) * dt)), -k.turn * dt, k.turn * dt)); p.turning = false; }
    else {
        const f32 most = k.crouch ? .62f : .80f; if (std::fabs(off) > most || (std::fabs(off) > .30f && p.still > 1.1f)) p.turning = true; else if (std::fabs(off) < .05f) p.turning = false;
        if (p.turning) { const f32 step = clampf(off * 7.f, -5.2f, 5.2f) * dt; p.root = wrap_pi(p.root + (std::fabs(step) > std::fabs(off) ? off : step)); off = wrap_pi(k.face - p.root); }
        if (std::fabs(off) > 1.25f) p.root = wrap_pi(k.face - (off > 0 ? 1.25f : -1.25f));
    }
    const f32 face = wrap_pi(k.face - p.root), look = wrap_pi(k.aim - p.root);
    // Straight behind him right turns into left. Whoever has his gun only half raised, or his hands full, turns to the front again before that, or he would flip from one side to the other. (Early enough: a carried gun points 30 degrees to the left by itself.)
    const f32 rear = 1 - smooth01((std::fabs(look) - 1.4f) / .8f); auto half = [&](f32 w) { return w * lerpf(rear, 1.f, smooth01((w - .5f) / .4f)); };
    f32 travel = (p.moving || k.air) && speed > .1f ? wrap_pi(yaw_from_dir(p.vel) - p.root) : p.travel;      // while he stands the last direction stays: when he turns back his speed passes through zero, and the walk that fades out must not turn around with it
    bool sharp = false; if (!fresh && (p.moving ? was_moving : k.air && p.go > .05f)) { const f32 last = wrap_pi(p.travel + root_was - p.root), d = wrap_pi(travel - last); sharp = p.moving && std::fabs(d) > 1.1f; if (!sharp) travel = wrap_pi(last + clampf(d, -9.f * dt, 9.f * dt)); }      // almost standing, the direction swings around in no time: the feet follow it as fast as feet can
    const f32 side = std::fabs(travel);

    // ---- which gaits, and how much of each ----
    Stride stride; const f32 beat = p.incline > .3f ? -1.f : k.step;      // on stairs his steps are as long as the stairs want them
    const bool anew = fresh || (p.moving && (!was_moving || sharp));      // another walk begins
    if (p.moving || p.go > .01f) {
        f32 w[GAITS] = {}; const f32 run = smooth01((v - 1.55f) / 1.95f), dash = smooth01((v - 4.7f) / 1.5f), back_run = smooth01((side - 1.98f) / .42f), back = smooth01((side - 1.92f) / .42f), across = smooth01((side - .85f) / .42f) * (1 - back), low = p.crouch * (1 - p.cart);
        const bool odd = k.big || k.hold == Hold::Shield || k.cart; const f32 up = 1 - low;
        w[k.cart ? CART_F : k.hold == Hold::Shield ? SHIELD_F : k.big ? HEAVY_F : WALK_F] = up * (1 - run) * (odd ? 1 - back : 1 - back - across); w[WALK_B] = up * (1 - run) * back; if (!odd) w[travel > 0 ? WALK_L : WALK_R] = up * (1 - run) * across;
        w[RUN_F] = up * run * (1 - dash) * (1 - back_run); w[SPRINT_F] = up * run * dash * (1 - back_run); w[RUN_B] = up * run * back_run; w[CROUCH_F] = low * (1 - back_run); w[CROUCH_B] = low * back_run;
        f32 sum = 0; for (int i = 0; i < GAITS; i++) { p.w[i] = anew ? w[i] : p.moving ? damp(p.w[i], w[i], 11.f, dt) : p.w[i]; if (p.w[i] < .003f) p.w[i] = 0; sum += p.w[i]; } if (sum > 0) for (f32& i : p.w) i /= sum;
        if (anew && !fresh && p.go > .05f) p.flow.change(.24f);                         // he only turned around: another walk, but not another pose
        const bool goes_back = side > 1.98f; f32 l = (k.player && !k.big && beat >= 0 ? 1.24f + .38f * pace : cycle_length(pace / k.size, k.crouch, goes_back) * k.size) / k.size; auto quicker = [&](f32 than, int n) { return pace > than * k.size * (p.treads > n ? .88f : p.treads ? 1.08f : 1.f); }; if (rises + falls > .02f) { p.treads = quicker(3.6f, 2) ? 3 : quicker(grade > 0 ? .9f : 1.9f, 1) ? 2 : 1; l = lerpf(l, (f32)p.treads * 2 * TREAD / k.size, rises + falls); } else p.treads = 0; p.cycle = anew || !was_moving ? l : damp(p.cycle, l, 12.f, dt); stride.length = std::max(.25f, p.cycle);      // up he takes two or three steps at once, down one after the other, and in a hurry he hops over some
        stride.duty = clampf(lerpf(lerpf(.90f, .80f, p.crouch), grade > 0 ? .56f : .37f, rises + falls) / stride.length, lerpf(.20f, .16f, falls), lerpf(.64f, .66f, p.crouch));      // on stairs a foot stays where it is for a shorter way: the leg in front of him has to reach further down than on a floor, or the one behind him is folded up
        for (int i = 0; i < GAITS; i++) if (p.w[i] > 0) { f32 d = wrap_pi(travel - r.gait[i].heading); if (!anew && p.way[i] < 9) { d = p.way[i] + wrap_pi(d - p.way[i]); if (std::fabs(d) > PI + .9f) d = wrap_pi(d); } p.way[i] = d; const f32 most = i == WALK_F || i == WALK_B || i >= CROUCH_F ? .80f : i == WALK_L || i == WALK_R ? .5f : FAR_TURN; stride.turn[i] = clampf(d, -most, most); stride.slide[i] = d - stride.turn[i]; } else p.way[i] = 9;      // way: a gait that fades out while he goes the opposite way keeps its hips turned to the side they are on
    }

    // ---- the layers ----
    const bool pistol = k.hold == Hold::Pistol || k.hold == Hold::Empty, shield = k.hold == Hold::Shield, tube = k.hold == Hold::Tube && r.clip[TUBE_AIM] >= 0 && r.clip[TUBE_LOW] >= 0, spin = k.hold == Hold::Spin && r.clip[SPIN_AIM] >= 0, giant = k.hold == Hold::Hip || (k.hold == Hold::Spin && !spin), hip = giant || spin, bulky = tube || spin; Frame low, up, f; const f32 t = p.clock;      // bulky: a thing so big that the right arm stays with it whatever he does
    frame_take(r, r.clip[shield ? SHIELD_IDLE : pistol ? IDLE_PISTOL : tube ? TUBE_LOW : spin ? SPIN_AIM : IDLE_RIFLE], t, low); up = low;
    if (p.crouch > .001f) { frame_take(r, r.clip[CROUCH_IDLE], t, f); frame_mix(low, f, p.crouch, LOWER); if (pistol || shield || bulky) { const quat c = f.chest; up.chest = nlerp(up.chest, c, p.crouch * .6f); } else frame_mix(up, f, p.crouch, UPPER); }
    Frame aim; if (p.aim > .001f) frame_take(r, r.clip[shield ? SHIELD_IDLE : tube ? TUBE_AIM : spin ? SPIN_AIM : giant ? HEAVY_FIRE : pistol ? AIM_PISTOL : AIM_RIFLE], giant ? p.burst : t, aim);
    if (shield && p.open > .001f && p.aim > .001f) { frame_take(r, r.clip[AIM_PISTOL], t, f); aim.chest = nlerp(aim.chest, f.chest, p.open * .8f); aim.head = nlerp(aim.head, f.head, p.open); for (u8 i : {CLAV_R, ARM_R, FORE_R, HAND_R, FINGERS_R, THUMB_R, WEAPON}) { aim.limb[i].r = nlerp(aim.limb[i].r, f.limb[i].r, p.open); aim.limb[i].t = lerp(aim.limb[i].t, f.limb[i].t, p.open); } }      // he shoots past the open shield
    if (p.aim > .001f && !shield) frame_mix(low, aim, p.aim * (1 - p.crouch), LOWER);
    // A clip on top: reload, throw, flinch. It has the arms for itself; the legs only while he stands.
    if (k.act >= 0 && (k.act != p.act || k.act_at < p.act_t - .3f)) { if (p.act_w > .05f && !k.whole) { p.act_from = p.act_last; p.act_mix = 0; } p.act = k.act; }
    if (k.act >= 0) p.act_t = k.act_at;
    const f32 act_was = p.act_w; p.act_w = swing(p.act_w, k.act >= 0 && !k.whole ? 1.f : 0.f, 3.f / std::max(.03f, k.act_fade), 9.f); if (p.act_w < .004f && k.act < 0) { p.act_w = 0; p.act = -1; }
    Frame act, plain; const bool acts = p.act >= 0 && p.act_w > 0 && !k.whole && r.clip[p.act] >= 0; if (acts) {
        frame_take(r, r.clip[p.act], p.act_t, act); if (p.act_mix < 1) { p.act_mix = std::min(1.f, p.act_mix + dt / .16f); frame_mix(act, p.act_from, 1 - smooth01(p.act_mix)); }      // one action straight after another
        p.act_last = act; if (shield) plain = low; frame_mix(low, act, p.act_w * (1 - p.crouch), LOWER);
    }
    const FootKey stand[2] = {foot_of(r, low, 0), foot_of(r, low, 1)}; quat sway;
    p.trot = swing(p.trot, smooth01((v - 1.6f) / 1.8f), 11.f, 6.f);      // how much his arms run (with a pistol)
    if (p.go > .001f) {
        Frame m; f32 sum = 0; quat mean{0, 0, 0, 1};
        for (int i = 0; i < GAITS; i++) if (const f32 w = p.w[i]; w > 0 && r.gait[i]) {
            const Gait& g = r.gait[i]; frame_take(r, g.clip, frac(g.back ? g.duty - p.phase : p.phase) * g.secs, f); const quat y = ry(stride.turn[i]); f.hips = y * f.hips; f.at = rotate(y, f.at);
            sum += w; if (sum - w <= 0) { m = f; mean = g.chest; } else { frame_mix(m, f, w / sum); mean = nlerp(mean, g.chest, w / sum); }
        }
        if (sum > 0) {
            sway = m.chest * conj(mean); frame_mix(low, m, p.go, LOWER); if (acts && shield) frame_mix(plain, m, p.go, LOWER);
            if (pistol && !k.cart) { const f32 run = p.trot * (1 - p.crouch); up.chest = nlerp(quat{}, sway, p.go) * up.chest; if (run > .01f) { frame_take(r, r.clip[RUN_PISTOL], p.phase * r.secs(RUN_PISTOL), f); frame_mix(up, f, run * p.go, UPPER); } }
            else if (shield) { up.chest = nlerp(quat{}, sway, p.go * .7f) * up.chest; frame_mix(up, m, p.go * .5f * p.w[SHIELD_F], UPPER); }
            else if (k.big || bulky) up.chest = nlerp(quat{}, sway, p.go) * up.chest;      // the giants carry the gun as they do standing: the arms of heavy_walk lie inside their armor. So does everybody with a tube or the Spin Cycle
            else frame_mix(up, m, p.go, UPPER);
        }
    }
    const f32 pitch = clampf(k.pitch, -1.35f, 1.35f), behind = wrap_pi(look - face), glance = p.glance = ease(p.glance, clampf(behind, -1.25f, 1.25f) * (1 - smooth01((std::fabs(behind) - 2.3f) / .6f)), 14.f);      // straight behind him: he does not throw his head from one shoulder to the other
    { const quat c = ry(face + glance * .30f), h = ry(face + glance) * rx(pitch * .75f); up.chest = c * up.chest; up.head = h * up.head; }                 // carrying the gun he looks around with his head, the chest follows a little
    if (p.aim > .001f) {
        const quat y = ry(look); aim.chest = y * rx(pitch * (hip ? .35f : .52f)) * nlerp(quat{}, sway, p.go * .45f) * aim.chest; aim.head = y * rx(pitch * .88f) * nlerp(aim.head, quat{}, p.ready * (1 - p.ads) * .75f); frame_mix(up, aim, half(p.aim), UPPER);
    }
    if (acts) { const quat y = ry(face + wrap_pi(look - face) * .6f * (1 - smooth01((std::fabs(wrap_pi(look - face)) - 2.0f) / .8f))); const bool stabs = p.act >= THRUST_RIFLE && p.act <= THRUST_KNIFE; act.chest = y * rx(stabs ? pitch * .40f : 0.f) * nlerp(quat{}, sway, p.go * .5f) * act.chest; act.head = y * rx(pitch * (stabs ? .85f : .4f)) * act.head; if (shield) { for (u8 i : {CLAV_L, ARM_L, FORE_L, HAND_L, FINGERS_L, THUMB_L, PROP_L}) act.limb[i] = up.limb[i]; } if (bulky && !stabs && !loads_big(p.act)) for (u8 i : {CLAV_R, ARM_R, FORE_R, HAND_R, FINGERS_R, THUMB_R, WEAPON}) act.limb[i] = up.limb[i]; if (shield) frame_mix(plain, up, 1.f, UPPER); frame_mix(up, act, p.act_w, UPPER); }      // the shield stays in front of him, a tube on his shoulder
    Frame& all = low; frame_mix(all, up, 1.f, UPPER);
    if (acts && shield && !fresh && p.act_w > .02f) { p.fit += (head_of(r, all) - head_of(r, plain)) * ((act_was - p.act_w) / p.act_w); p.fit.y = clampf(p.fit.y, -.18f, .16f); }      // his clips stand taller than he does behind his shield: the shift further down knows it at once, or he would dip whenever one ends
    const bool whole = k.whole && k.act >= 0 && r.clip[k.act] >= 0; if (whole) { frame_take(r, r.clip[k.act], k.act_at, all); if (k.aim_keep > 0) { const f32 g = clampf(look, -1.9f, 1.9f) * rear * k.aim_keep; all.chest = ry(g * .7f) * rx(pitch * .3f * k.aim_keep) * all.chest; all.head = ry(g) * rx(pitch * .6f * k.aim_keep) * all.head; } }
    const bool climbs = whole && k.climbs; if (climbs) { ladder_frame(r, p, k, all, dt); p.off_ladder = 0; } else { p.climbs = false; p.off_ladder += dt; }
    if (p.other_step) { p.flow.change(.24f); p.other_step = false; }      // the arms swing with the steps
    if (k.gun != p.gun_id) { if (!fresh) { p.flow.change(.22f); p.cut = 0; if (whole && k.act == REVIVE_RISE) p.sling = 1; else if (k.player && p.gun_id == k.spare && p.sling < .9f) { p.sling = 1; p.let_go = p.gun; p.let_go_t = 0; } } p.gun_id = k.gun; }      // on the floor he had only the pistol: his big gun comes from his back
    if (const int now = whole ? k.act : -1; now != p.whole) { p.cut = 0; if (!fresh) p.flow.change(now >= FALL_LEG_R && now <= FALL_SHIELD_L ? .15f : now >= 0 && p.whole >= 0 ? .36f : .26f); p.whole = now; } else if (whole && !fresh && std::fabs(k.act_at - p.whole_at) > .12f + 3 * dt) p.flow.change(.26f);      // or another moment of the same clip: he staggers again, he crawls the other way
    p.whole_at = k.act_at;
    if (k.big && !whole) all.chest = turn_from(cross(rotate(all.chest, vec3{0, 1, 0}), {0, 1, 0}) * .55f) * all.chest;                 // the giants stand tall behind the big gun
    if (p.guard > .001f && !whole) { const f32 g = smooth01(p.guard); const quat y = ry(look), l = y * rz(-.24f * g) * ry(-.16f * g) * conj(y), h = y * rz(-.08f * g) * conj(y); all.chest = l * all.chest; all.hips = h * all.hips; }      // behind his shield: hips and feet to the left, where it covers him, the gun and half of his face past its right edge
    // Round a corner: the trunk tips over from the hips, the feet stay. The head has to end up where his eyes are for the rules, see eye_pos().
    const f32 peek = whole ? 0.f : k.lean; if (peek != 0) { const quat y = ry(look); auto tip = [&](f32 a) { return y * rz(-a * peek) * conj(y); }; all.chest = tip(.52f) * all.chest; all.head = tip(.30f) * all.head; all.hips = tip(.17f) * all.hips; all.at += rotate(y, vec3{peek * .12f, -.02f * std::fabs(peek), 0}); }
    // Bullets look for his head where the rules have it (enemy_hit_shapes, the eyes of a player), so it has to be drawn there: the whole figure shifts by a hand's width, the knees give or stretch.
    // Where the knees alone would have to give too much (walking crouched), he bows over the gun as well.
    { const bool fits = !whole && k.head > 0; const f32 high = (lerpf(k.head, k.head_low, p.crouch) - LEAN_DROP * peek * peek) / k.size; const vec3 out = rotate(ry(look), vec3{peek * LEAN_M / k.size, 0, 0}); vec3 want; p.bow = ease(p.bow, fits && !k.air ? clampf((head_of(r, all).y - high - .07f) * 3.f, 0.f, .55f) : 0.f, 4.5f);
        if (p.bow > .002f && !whole) { const quat a = ry(lerpf(face, look, half(p.aim))), b = a * rx(-p.bow) * conj(a); all.chest = b * all.chest; all.hips = slerp(quat{}, b, .45f) * all.hips; }
        if (fits) { const vec3 h = head_of(r, all); want = {out.x - h.x, k.air ? 0.f : clampf(high - h.y, -.18f, .16f), out.z - .03f / k.size - h.z}; if (const f32 l = std::sqrt(want.x * want.x + want.z * want.z); l > .32f) { want.x *= .32f / l; want.z *= .32f / l; } }
        p.fit = fresh ? want : damp(p.fit, want, 4.5f, dt); if (!whole) all.at.y += p.fit.y; }
    // Weight: he leans into a start, back into a stop, and gives way where a bullet or the recoil hits him.
    if (!whole) {
        all.hips = turn_from(p.lean.x * .45f) * all.hips; all.chest = turn_from(p.lean.x + vec3{std::max(p.dip.x, -.36f) * 1.3f, 0, 0}) * all.chest; all.head = turn_from(p.lean.x * .35f) * all.head; const vec3 h = head_of(r, all);
        all.hips = turn_from(p.flinch.x * .30f) * all.hips; all.chest = turn_from(p.flinch.x) * all.chest; all.head = turn_from(p.flinch.x * .35f + p.jolt.x) * all.head; all.at += h - head_of(r, all);      // the hips swing the other way, so his head stays about where the next bullet looks for it
        if (rises + falls > .01f) { const vec3 way = rotate(conj(ry(p.root)), p.vel / std::max(.1f, speed)), l = cross({0, 1, 0}, way) * ((.13f * rises - .05f * falls) * p.go), at = head_of(r, all); all.hips = turn_from(l * .5f) * all.hips; all.chest = turn_from(l) * all.chest; all.at += at - head_of(r, all); }      // up the stairs he leans into it, down he keeps back
    } else all.head = turn_from(p.jolt.x) * all.head;

    // ---- legs in the world ----
    const quat rot = ry(p.root); const f32 size = k.size; const vec3 pos = k.pos + rotate(rot, vec3{p.fit.x, 0, p.fit.z} * size) + vec3{0, p.off, 0}; p.x = mat_trs(pos, rot, {size, size, size}); auto to_world = [&](vec3 b) { return pos + rotate(rot, b * size); }; auto to_body = [&](vec3 b) { return rotate(conj(rot), b - pos) / size; };
    static thread_local Pose pose; vec3 ankle[2]; quat sole[2]; FootKey shown[2]; const bool own_legs = !whole;
    if (own_legs) {
        for (Leg& l : p.leg) { if (l.flat) l.how = Leg::Down; l.flat = false; }
        vec3 mark, slope; bool marked = false;             // the stairs a foot is heading for, before his body is on them
        auto ramp = [&](vec3 at) { return marked ? mark.y + slope.x * (at.x - mark.x) + slope.z * (at.z - mark.z) : pos.y + (p.hill.x * (at.x - k.pos.x) + p.hill.z * (at.z - k.pos.z)) * p.incline; };      // the floor as his body feels it
        const vec3 aside = rotate(conj(rot), uphill) * ((.22f * rises - .03f * falls) * p.go / size);
        auto step_key = [&](int n, f32 q) {                 // going up, the feet work further ahead: the leg below does not have to reach down behind him. Going down, the heel behind him comes up less, and the foot in front reaches for its step with the ball first
            FootKey c = stride_key(r, p, stride, n, q); if (rises + falls < .01f) return c;
            c.base += aside; if (falls > .01f) { const f32 lands = q > .5f ? smooth01((q - .80f) / .14f) : 1 - smooth01(q / (stride.duty * .30f)); c.base.y *= 1 - .45f * falls; c.tilt = rx(-.34f * lands * falls) * nlerp(c.tilt, quat{}, .40f * falls); }
            return c;
        };
        auto floor_at = [&](vec3 at, f32 yaw, bool one = false) {              // under heel and ball: a foot on an edge rests on the higher side
            const f32 about = ramp(at), low = std::min(about, pos.y), high = std::max(about, pos.y); if (!world || k.far) return about;      // his line goes on where the stairs end already: what lies between it and his own height is the floor there
            f32 y = -1e9f; for (const f32 along : {-.085f, .15f}) { const vec3 o = at + dir_from_yaw_pitch(yaw, 0) * (one ? 0.f : along * k.size); if (const RayHit h = world->ray({o.x, high + .64f, o.z}, {0, -1, 0}, high - low + 1.28f, COL_BLOCKS_MOVE); h.hit && (std::fabs(h.pos.y - about) < .60f || (h.pos.y > low - .05f && h.pos.y < high + .05f))) y = std::max(y, h.pos.y); }
            return y < -1e8f ? about : y;
        };
        auto edges = [&](Leg& l, f32 s0) {                  // a landing before or after the steps, or a step he hops over: its edge sticks out over the line from here to there
            l.hump = 0; if (world && !k.far) for (int i = 1; i < 8; i++) { const f32 s = (f32)i / 8.f; if (s < s0) continue; const vec3 o = lerp(vec3{l.from.x, 0, l.from.z}, l.land, s); const RayHit g = world->ray({o.x, std::max(l.from.y, l.floor_to) + .5f, o.z}, {0, -1, 0}, 2.f, COL_BLOCKS_MOVE); if (const f32 more = g.pos.y - lerpf(l.from.y, l.floor_to, s) - .06f; g.hit && more > l.hump) { l.hump = more; l.hump_at = s; } }
        };
        auto on_step = [&](vec3 at, f32 yaw) { const f32 s = dot(vec3{p.edge.x - at.x, 0, p.edge.z - at.z}, uphill) + lerpf(TREAD - .108f * size, .066f * size, dot(uphill, dir_from_yaw_pitch(yaw, 0)) * .5f + .5f); return s - TREAD * std::round(s / TREAD); };      // going up the toes are on it and the heel is at its edge, going down it is the other way round
        auto snap = [&](vec3 at, f32 yaw) {                 // on stairs a foot comes down on a step, not across its edge. How far that is from where it would land by itself
            if (!world || k.far) return vec3{};
            constexpr int N = 5; const f32 gap = (TREAD + .01f) / (N - 1), about = ramp(at); auto high = [&](f32 s) { const vec3 o = at + uphill * s; const RayHit g = world->ray({o.x, about + .64f, o.z}, {0, -1, 0}, 1.28f, COL_BLOCKS_MOVE); return g.hit ? g.pos.y : -1e9f; };
            f32 h[N]; for (int i = 0; i < N; i++) h[i] = high(((f32)i - (N - 1) * .5f) * gap); p.edged = false;
            for (int i = 0; i + 1 < N && !p.edged; i++) if (const f32 up = h[i + 1] - h[i]; up > .08f && up < .30f) { f32 a = ((f32)i - (N - 1) * .5f) * gap, b = a + gap; for (int j = 0; j < 5; j++) { const f32 m = (a + b) * .5f; (high(m) > h[i] + .04f ? b : a) = m; } p.edge = at + uphill * b; p.edged = true; }
            return p.edged ? uphill * on_step(at, yaw) : vec3{};
        };
        const f32 pass = p.moving && !fresh ? along * dt / (stride.length * size) : 0;
        bool other = false;                                 // another step than the last picture had
        if (p.moving && (!was_moving || fresh)) {           // off he goes: with the foot that is behind, from where it stands
            f32 best = 1e9f, at = 0; for (int i = 0; i < 24; i++) { f32 cost = 0; for (int n = 0; n < 2; n++) { const f32 q = frac((f32)i / 24.f + (n ? .5f : 0.f)); const FootKey c = step_key(n, q); const vec3 d = fresh ? vec3{} : to_body(p.leg[n].at) - c.base; cost += d.x * d.x + d.z * d.z + (q < stride.duty || p.leg[n].how != Leg::Down ? 0.f : .02f); } if (cost < best) { best = cost; at = (f32)i / 24.f; } }
            p.phase = fresh && beat >= 0 ? beat : fresh ? frac(p.clock * .37f) : at; p.old_travel = travel; other = true; p.other_step = !fresh && p.go > .05f;
        } else if (sharp || (p.moving && std::fabs(wrap_pi(travel - p.old_travel)) > 1.1f)) {                                       // a sharp turn on the spot: go on in the step that fits the feet as they are
            f32 best = 1e9f, at = p.phase; for (int i = 0; i < 24; i++) { f32 cost = 0; for (int n = 0; n < 2; n++) { const f32 q = frac((f32)i / 24.f + (n ? .5f : 0.f)); const FootKey c = step_key(n, q); const vec3 d = to_body(p.leg[n].at) - c.base; cost += d.x * d.x + d.z * d.z + ((q < stride.duty) == (p.leg[n].how == Leg::Down) ? 0.f : .03f); } if (cost < best) { best = cost; at = (f32)i / 24.f; } }
            p.phase = at; p.old_travel = travel; other = p.other_step = true; for (Leg& l : p.leg) if (l.how == Leg::Swing) { l.how = Leg::Step; l.t = 0; l.len = 0; l.off = {l.at.x, l.rise, l.at.z}; l.from = {l.at.x, l.floor, l.at.z}; l.off_yaw = l.yaw; l.off_tilt = l.tilt; }
        } else p.old_travel = wrap_pi(p.old_travel + wrap_pi(travel - p.old_travel) * (1 - std::exp(-6.f * dt)));
        p.phase = frac(p.phase + pass); if (beat >= 0 && p.moving && !fresh && speed > .6f) { const f32 miss = wrap_pi((beat - p.phase) * TAU) / TAU; p.phase = frac(p.phase + clampf(miss * 4.f * dt, -pass * .16f, pass * .16f)); }        // in step with the sound of his steps
        if (!p.moving || (beat >= 0 && p.incline <= 0)) p.waits = 0; if (const f32 wait = clampf(p.waits, -pass * .25f, pass * .25f); wait != 0) { p.phase = frac(p.phase - wait + 1); p.waits -= wait; }      // so that his steps and those of the stairs go together
        p.travel = travel;
        f32 worst[2] = {0, 0}; FootKey key[2];
        for (int n = 0; n < 2; n++) {
            Leg& l = p.leg[n]; const f32 q = frac(p.phase + (n ? .5f : 0.f)); key[n] = p.moving ? step_key(n, q) : stand[n]; if (!p.moving && p.go > .02f) key[n].base.y = 0;
            const vec3 want = to_world(key[n].base); const f32 want_yaw = wrap_pi(p.root + key[n].yaw);
            if (fresh || !l.looked) { l.snap = p.incline < .3f ? vec3{} : snap(want, want_yaw); l.steps = false; l.over = 0; l.how = p.moving && q >= stride.duty ? Leg::Swing : Leg::Down; l.at = l.from = l.goal = want + l.snap; l.yaw = want_yaw; l.off = {}; l.off_yaw = 0; l.off_tilt = {}; l.off_pitch = 0; l.left = stride.duty; l.floor = l.floor_to = floor_at(l.at, want_yaw); l.looked = true; l.fix = 0; l.tilt = key[n].tilt; l.toe = key[n].toe; l.rise = key[n].base.y * size; }
        }
        if (k.air) {                                        // in the air: legs trail and pull up a little, they reach for the floor again before he lands
            const f32 up = clampf(.10f + .035f * k.vel.y, .02f, .26f), tuck = p.tuck = p.in_air ? damp(p.tuck, up, 14.f, dt) : up, wide = std::min(1.f, speed / 5.f); if (!p.in_air) p.leap = speed > .3f ? dir_from_yaw_pitch(travel, 0) : vec3{0, 0, -1}; else if (speed > .8f) p.leap = damp(p.leap, dir_from_yaw_pitch(travel, 0), 6.f, dt); const vec3 way = p.leap; vec3 hang[2] = {way * -(.14f + .22f * wide), way * (.13f + .20f * wide)}; hang[0] += {.13f, tuck + .05f + .10f * wide, 0}; hang[1] += {-.11f, tuck, 0};      // one leg ahead, one behind, wider the faster he jumped
            for (int n = 0; n < 2; n++) { Leg& l = p.leg[n]; key[n].base = hang[n]; key[n].yaw = n ? .12f : -.16f; key[n].tilt = rx(n ? -.35f : -.75f) * key[n].tilt; const vec3 want = to_world(hang[n]); if (!p.in_air) { l.off = l.at + vec3{0, l.rise + l.floor - want.y, 0} - vec3{want.x, 0, want.z}; l.off_yaw = wrap_pi(l.yaw - p.root - key[n].yaw); l.fix = 1; tilt_keep(l, l.tilt, key[n].tilt); }
                l.fix = damp(l.fix, 0, 11.f, dt); l.how = Leg::Swing; l.at = {want.x + l.off.x * l.fix, 0, want.z + l.off.z * l.fix}; l.rise = want.y + l.off.y * l.fix - pos.y; l.floor = l.floor_to = pos.y; l.yaw = wrap_pi(p.root + key[n].yaw + l.off_yaw * l.fix); l.tilt = tilt_off(l, key[n].tilt, l.fix); l.toe = key[n].toe; }
            p.in_air = true; p.fell = std::min(0.f, k.vel.y);
        } else {
            if (p.in_air) { p.in_air = false; p.dip.v -= clampf(-p.fell, 0.f, 8.f) * .9f; for (int n = 0; n < 2; n++) { Leg& l = p.leg[n]; l.how = Leg::Step; l.t = .55f; l.len = .16f; l.way = 0; l.off = {l.at.x, l.rise, l.at.z}; l.from = {l.at.x, l.floor, l.at.z}; l.off_yaw = l.yaw; l.floor_to = floor_at(l.at, l.yaw); } }
            for (int n = 0; n < 2; n++) {
                Leg &l = p.leg[n], &o = p.leg[1 - n]; const FootKey& c = key[n]; const f32 q = frac(p.phase + (n ? .5f : 0.f)); const vec3 want = to_world(c.base) + (p.moving ? vec3{} : l.snap); const f32 want_yaw = wrap_pi(p.root + c.yaw), rise = std::max(0.f, c.base.y * size); if (q >= stride.duty || !p.moving) l.early = false; const bool stands = !p.moving || (q < stride.duty && !l.early);
                FootKey next; auto landing = [&] { next = step_key(n, 0); const vec3 to = l.snap + to_world(next.base) + p.vel * (std::min((1 - q) * stride.length * size, pace * (l.how == Leg::Step ? (1 - l.t) * std::max(.1f, l.len) : .26f)) / std::max(.3f, speed)); return vec3{to.x, 0, to.z}; };       // where this foot will come down when he goes on like this, and nearer when he brakes
                auto begin_step = [&](f32 len) { l.snap = {}; l.snap = p.incline < .3f ? vec3{} : snap(p.moving ? landing() : to_world(c.base), want_yaw); l.how = Leg::Step; l.t = 0; l.len = len; l.off = {l.at.x, l.rise, l.at.z}; l.from = {l.at.x, l.floor, l.at.z}; l.off_yaw = l.yaw; l.off_tilt = l.tilt; };
                auto lift = [&] { l.how = Leg::Swing; l.t = 0; l.left = q; l.from = l.at; l.off = {l.at.x - want.x, 0, l.at.z - want.z}; l.off.y = l.rise - rise; l.off_yaw = wrap_pi(l.yaw - want_yaw); tilt_keep(l, l.tilt, c.tilt); l.fix = 0; l.snap = {}; l.land = landing(); const f32 yaw = wrap_pi(p.root + next.yaw); l.steps = p.incline > .3f; l.from.y = l.floor + l.rise; l.up = p.hill; l.late = {}; l.late_at = 1;
                    if (world && !k.far) for (const f32 along : {0.f, .15f * size}) { const vec3 o = l.land + dir_from_yaw_pitch(yaw, 0) * along; const RayHit g = world->ray({o.x, std::max(pos.y, l.floor) + 1.f, o.z}, {0, -1, 0}, 3.4f, COL_BLOCKS_MOVE); if (!g.hit || (!l.steps && std::fabs(g.pos.y - l.floor) < .05f)) continue; vec3 h; f32 mid; if (stairs_at(*world, g.pos, h, mid)) { l.steps = marked = true; mark = g.pos; slope = l.up = h; } break; }      // also the first step onto the stairs, or down from above
                    const vec3 was_up = uphill; if (l.steps) { uphill = normalize(l.up); const vec3 s = snap(l.land, yaw); if (p.edged) { l.land += s; p.waits = dot(s, p.vel) / std::max(.1f, speed) / (stride.length * size) * .8f; } l.edged = p.edged; } else l.edged = false;
                    l.floor_to = floor_at(l.land, yaw, l.edged); marked = false; uphill = was_up; l.hump = 0; if (l.steps) edges(l, 0); };
                if (other && !fresh && l.how == Leg::Down) { tilt_keep(l, l.tilt, c.tilt); l.fix = 1; }        // the heel comes down from where it is
                if (l.how == Leg::Down) {
                    const vec3 d{l.at.x - want.x, 0, l.at.z - want.z}; const f32 miss = length(d), twist = std::fabs(wrap_pi(l.yaw - want_yaw)); worst[n] = miss + twist * .22f;
                    if (p.moving && !stands) lift();
                    else if (p.moving && !other && l.pull > .04f && miss > .06f * size && q > stride.duty * .35f && (speed > 2.f || o.how == Leg::Down || (o.how == Leg::Step && o.t > .8f))) { l.early = true; l.snap = {}; if (p.incline > .02f || (world && !k.far && std::fabs(floor_at(landing(), want_yaw) - l.floor) > .05f)) lift(); else begin_step(clampf((1 - q) * stride.length * size / std::max(.3f, pace), .15f, .50f)); }      // he runs away from this foot: it leaves the floor now, before the leg pulls it along. Walking, one foot stays down
                    else if (p.moving && miss > (k.crouch ? .30f : .36f) * size) begin_step(.17f);
                    else if (!p.moving && (o.how == Leg::Down || (l.pull > .04f && p.go > .3f)) && (miss > .10f * size || twist > .45f || (p.turning && (miss > .055f * size || twist > .20f)) || (p.still > .8f && (miss > .05f * size || twist > .16f))) && (o.how != Leg::Down || worst[n] >= worst[1 - n] - (n ? .0f : 1.f))) begin_step(.21f + std::min(.10f, miss * .22f));
                    l.rise = damp(l.rise, p.moving ? rise : std::max(0.f, stand[n].base.y * size), 30.f, dt);
                }
                auto lag = [](const Leg& a, f32 u) { return 1 - smooth01((u - a.late_at) / std::max(.02f, .92f * (1 - a.late_at))); };      // when he takes another step than he had in mind, the foot turns toward it on the way instead of being there at once
                const vec3 was = l.at; const f32 was_yaw = l.yaw, was_floor = l.floor; const bool airborne = l.how != Leg::Down; bool replan = false; if (l.how == Leg::Swing) {
                    if (!p.moving) begin_step(.24f);
                    else if (q < stride.duty && !l.early) { l.how = Leg::Down; if (!l.steps || dist_xz(l.at, l.land) > .05f) l.floor_to = floor_at(l.at, l.yaw); l.rise = rise; tilt_keep(l, l.tilt, c.tilt); l.fix = 1; l.off = {}; }
                    else { const f32 w = 1 - smooth01((q - l.left) / std::max(.05f, 1 - l.left)); l.at = {want.x + l.off.x * w, 0, want.z + l.off.z * w}; if (const f32 up = smooth01((q - l.left) / (.26f * (1 - stride.duty))); up < 1 && l.left < 1) { l.at.x = lerpf(l.from.x, l.at.x, up); l.at.z = lerpf(l.from.z, l.at.z, up); } l.rise = std::max(0.f, rise + l.off.y * w); l.yaw = wrap_pi(want_yaw + l.off_yaw * w); if (const f32 u = (q - stride.duty) / (1 - stride.duty); u > .5f) { const vec3 there = landing(); if (l.t != -1) { if (!l.steps) { l.floor_to = floor_at(there, wrap_pi(p.root + next.yaw)); replan = u < .9f && world && !k.far && std::fabs(l.floor_to - l.floor) > .05f; } l.t = -1; } const f32 from = std::clamp((l.left - stride.duty) / (1 - stride.duty), .62f, .97f), rest = smooth01((u - from) / (1 - from)); l.at.x = lerpf(l.at.x, there.x, rest); l.at.z = lerpf(l.at.z, there.z, rest); } l.tilt = tilt_off(l, c.tilt, w); l.toe = c.toe;
                        if (l.steps) {                      // from one step to another: along the line through both and over the edges in between. Going up it rises first and then goes ahead, going down it goes ahead first and then comes down
                            const f32 u = sat((q - l.left) / std::max(.05f, 1 - l.left)), yaw = wrap_pi(p.root + next.yaw); const vec3 raw = landing(), was_up = uphill; uphill = normalize(l.up); const f32 off = dot(l.land - raw, uphill); if (std::fabs(off) > (l.edged ? .21f : .08f) && u < .65f) { const vec3 before{l.land.x, l.floor_to, l.land.z}; marked = true; mark = before; slope = l.up; l.land = raw + (l.edged ? uphill * on_step(raw, yaw) : vec3{}); l.floor_to = floor_at(l.land, yaw, l.edged); marked = false; l.late = l.late * lag(l, u) + before - vec3{l.land.x, l.floor_to, l.land.z}; l.late_at = u; edges(l, u - .1f); } else l.land = raw + uphill * off; uphill = was_up; const vec3 to = vec3{l.land.x, l.floor_to, l.land.z} + l.late * lag(l, u);      // where it will stand is settled when it leaves, unless he changes his mind
                            const f32 d = to.y - l.from.y, far = std::max(.25f, dist_xz(l.from, to)), s = smooth01(d > .03f ? (u - .10f) / .86f : u / (d < -.03f ? .84f : 1.f)), arc = d > .03f ? .215f * smooth01(u / .20f) * (1 - smooth01((u - .74f) / .26f)) : d < -.03f ? .235f * smooth01(u / clampf(.23f / far, .15f, .40f)) * (1 - smooth01((u - .80f) / .20f)) : .10f * std::sin(u * PI);
                            l.at = {lerpf(l.from.x, to.x, s), 0, lerpf(l.from.z, to.z, s)}; l.floor = lerpf(l.from.y, to.y, s) + l.hump * std::min(s / l.hump_at, (1 - s) / (1 - l.hump_at)); l.rise = arc;
                        }
                    }
                }
                if (replan) { lift(); l.t = -1; }           // he came faster than this foot expected: there are stairs already where it will come down
                if (l.how == Leg::Step) {
                    const bool flies = p.moving && (!stands || l.early); const vec3 to = flies ? landing() : want; const f32 to_yaw = flies ? wrap_pi(p.root + next.yaw) : want_yaw, far_off = dist_xz(l.at, to) * lerpf(.21f, .13f, sat((speed - 1) / 3)), until = std::max(far_off, flies ? clampf((1 - q) * stride.length * size / std::max(.3f, pace), .13f, .36f) : .18f);        // walking, it comes down where and when the next step begins
                    if (l.len <= 0) l.len = until;
                    if (l.t <= 0) l.way = 0;             // how far this foot has to turn: the same way around all the time, also while his body turns on
                    const bool astray = (dist_xz(to, l.goal) > speed * dt + .06f || other || was_moving != p.moving) && l.t > 0; if (astray && l.t < .93f) begin_step(flies ? until : std::max({.16f, far_off, l.len * (1 - l.t)}));        // he stops or turns while the foot is in the air: from here to the new place
                    if (astray && l.t >= .93f) { l.how = Leg::Down; l.floor_to = floor_at(l.at, l.yaw); tilt_keep(l, l.tilt, c.tilt); l.fix = 1; l.goal = want; } else {      // almost down already: it stays here
                    const f32 t = l.t; l.t = std::min(1.f, l.t + std::clamp(flies ? (1 - l.t) * pass / std::max(.001f, 1 - q) : 0.f, dt / l.len, dt / std::min(l.len, .15f))); if (flies) l.t = std::min(l.t, .97f);      // and it waits a finger's breadth above the floor for its turn
                    if (t <= 0 || (t < .5f && l.t >= .5f) || (p.incline > .02f && l.t < .9f)) l.floor_to = floor_at(to, to_yaw);
                    const f32 e = l.t * l.t * l.t * (l.t * (l.t * 6 - 15) + 10), far = dist_xz({l.off.x, 0, l.off.z}, to), arc = std::sin(l.t * PI), quick = p.moving ? clampf(dot(p.vel, vec3{to.x - l.off.x, 0, to.z - l.off.z}) * l.len / std::max(.01f, far * far), 0.f, 1.2f) : 0.f, go = e + quick * l.t * (1 - l.t) * (1 - l.t) * (1 - l.t);      // quick: it leaves the floor as fast as he moves, or he would run away from it
                    l.at = {lerpf(l.off.x, to.x, go), 0, lerpf(l.off.z, to.z, go)}; l.way += wrap_pi(to_yaw - l.off_yaw - l.way); l.yaw = wrap_pi(l.off_yaw + l.way * e);
                    l.rise = l.off.y * (1 - e) + (flies ? 0.f : rise) * e + arc * (.035f + .10f * std::min(1.f, far)) * size; l.tilt = rx(-.42f * arc * (1 - l.t * .6f)) * tilt_mix(l.off_tilt, flies ? next.tilt : c.tilt, e); l.toe = nlerp(l.toe, flies ? next.toe : c.toe, e); l.goal = to; if (l.t >= 1) { l.how = Leg::Down; l.floor_to = floor_at(l.at, l.yaw); l.fix = 0; }
                    }
                } else if (l.how == Leg::Down) { l.fix = damp(l.fix, 0, 20.f, dt); const quat goal = p.moving ? c.tilt : stand[n].tilt; if (p.moving && was_moving) { l.tilt = tilt_off(l, goal, l.fix); } else { l.tilt = nlerp(l.tilt, goal, 1 - std::exp(-16.f * dt)); tilt_keep(l, l.tilt, c.tilt); l.fix = 1; } l.toe = nlerp(l.toe, c.toe, 1 - std::exp(-40.f * dt)); }
                if (l.how != Leg::Step) l.goal = want;
                if (airborne && !fresh) {                   // no foot swings faster than that past his body or turns faster around its heel, also when he turns and speeds up at once and the landing place runs away
                    vec3 d = l.at - was - p.vel * dt; d.y = 0; if (const f32 go = length(d), most = 12.f * size * dt; go > most) l.at -= d * (1 - most / go); l.yaw = wrap_pi(was_yaw + clampf(wrap_pi(l.yaw - was_yaw), -22.f * dt, 22.f * dt));
                }
                if (l.how != Leg::Swing) l.steps = false; if (l.how == Leg::Step && p.incline > .3f) l.floor = damp(l.floor, lerpf(l.from.y, l.floor_to, l.floor_to > l.from.y ? smooth01(l.t / .55f) : smooth01((l.t - .25f) / .75f)), 60.f, dt); else if (!l.steps) l.floor = damp(l.floor, l.floor_to, l.how == Leg::Down ? 26.f : 15.f, dt); if (const f32 about = ramp(l.at); std::fabs(l.floor - about) > .62f * size) l.floor = l.floor_to = about;
                if (airborne && !fresh && p.incline > .01f) { const f32 most = (l.how == Leg::Step ? 4.5f + .8f * speed : 7 + 1.6f * speed) * size * dt; l.floor = was_floor + clampf(l.floor - was_floor, -most, most); }      // nor up and down
                f32 over = 0; if (p.incline > .01f && l.how != Leg::Down && !l.steps) { const f32 u = l.how == Leg::Swing ? sat((q - l.left) / std::max(.05f, 1 - l.left)) : l.t; over = std::max(0.f, std::max(ramp(l.at), ramp(l.at + dir_from_yaw_pitch(l.yaw, 0) * (.15f * size))) + .175f - l.floor - l.rise) * smooth01(u / .24f) * (1 - smooth01((u - .70f) / .30f)) * p.incline; }
                l.over = l.how == Leg::Down ? damp(l.over, 0, 40.f, dt) : over;      // over the edges of the steps in between
            }
        }
        for (int n = 0; n < 2; n++) { const Leg& l = p.leg[n]; shown[n].base = to_body({l.at.x, k.air ? pos.y + l.rise : l.floor + l.rise + l.over, l.at.z}); shown[n].yaw = wrap_pi(l.yaw - p.root); shown[n].tilt = l.tilt; shown[n].toe = l.toe; foot_place(r, n, shown[n], ankle[n], sole[n]); }
        // The hips stay between the feet and come down when one of them stands lower or too far away.
        vec3 mid; if (!k.air) for (int n = 0; n < 2; n++) if (p.leg[n].how != Leg::Swing) { const vec3 d = shown[n].base - key[n].base; mid += vec3{d.x, 0, d.z} * .5f; } const f32 ml = length(mid); if (ml > .20f) mid *= .20f / ml; p.shift = fresh ? vec3{} : damp(p.shift, mid * .75f, 11.f, dt); all.at += p.shift;
        p.drop = ease(p.drop, k.air ? 0.f : clampf(std::min(p.leg[0].floor, p.leg[1].floor) - pos.y, -.45f, .12f) * (1 - p.incline * p.go) / size, 9.f); all.at.y += p.drop * .92f - .11f * p.give + std::max(p.dip.x, -.36f) - (.085f * rises + .045f * falls) * p.go;
        const f32 most = (r.thigh + r.calf) * .985f; f32 need = 0; for (int n = 0; n < 2; n++) if (Leg& l = p.leg[n]; l.pull = 0, true) if (const f32 w = l.how == Leg::Down ? 1.f : l.how == Leg::Step ? smooth01((l.t - .5f) * 2.f) : 0.f; w > 0) {      // for a foot in the air nobody goes down on his knees, only for one that is about to land
            const vec3 h = all.at + rotate(all.hips * r.rest[PELVIS], all.limb[THIGH[n]].t), d = h - ankle[n]; const f32 flat = d.x * d.x + d.z * d.z; l.pull = flat < most * most ? d.y - std::sqrt(most * most - flat) : .5f; if (flat < most * most) need = std::max(need, l.pull * w); }
        need = std::min(need, lerpf(.42f, .13f + std::max(0.f, pos.y - std::min(p.leg[0].floor, p.leg[1].floor)) / size, p.go)); const f32 gentle = lerpf(1.f, .40f, p.incline * p.go); p.sink = fresh ? need : p.sink + clampf(damp(p.sink, need, (need > p.sink ? 40.f : k.air ? 15.f : 9.f) * gentle, dt) - p.sink, -2.2f * gentle * dt, 2.2f * gentle * dt); all.at.y -= p.sink;      // in motion only a little and never in no time: a leg that gets too short lets go of the floor
    }
    to_pose(r, all, pose);
    static thread_local Pose more; auto add = [&](int clip, f32 at, f32 w) { if (r.clip[clip] < 0 || w <= 0 || at >= r.secs(clip)) return; pose_sample(sk, r.clip[clip], at, more); for (u8 i : {PELVIS, THIGH_L, CALF_L, FOOT_L, TOE_L, THIGH_R, CALF_R, FOOT_R, TOE_R, WEAPON, PROP_L}) more[B(i)] = {}; pose_add(pose, more, w); };
    if (!k.far) { if (!whole) add(pistol || shield ? FIRE_PISTOL : FIRE_RIFLE, p.shot, .7f); add(p.hurt_clip, p.hurt, k.big ? .15f : .3f); }
    if (const quat now = pose[B(PELVIS)].r; true) { if (own_legs && p.moving && was_moving && std::fabs(dot(now, p.turned)) < std::cos(.03f + 12.f * dt)) p.flow.change(.16f); p.turned = now; }      // whatever makes the hips turn faster than a person can, for instance from running ahead to running back: it takes its time
    p.flow.apply(pose, dt); static thread_local Pose bare; bare = pose; std::vector<mat4>& M = p.model; pose_to_model(sk, pose, M); if (climbs) ladder_limbs(r, p, k, pose, M, true, 0);
    if (own_legs) for (int n = 0; n < 2; n++) {
        const vec3 h = M[B(THIGH[n])].pos(), kn = M[B(CALF[n])].pos(), an = M[B(FOOT[n])].pos(); vec3 bend = kn - lerp(h, an, .5f), line = normalize(an - h); bend = bend - line * dot(bend, line); const vec3 toes = dir_from_yaw_pitch(shown[n].yaw, 0); bend = normalize(bend) * .55f + toes * .55f + vec3{n ? -.10f : .10f, 0, 0}; // knees point where hips and feet agree
        if (const f32 flat = (ankle[n].x - h.x) * (ankle[n].x - h.x) + (ankle[n].z - h.z) * (ankle[n].z - h.z); flat < .30f * .30f) ankle[n].y = std::max(std::min(ankle[n].y, h.y - std::sqrt(.30f * .30f - flat)), k.air ? -1.f : ankle[n].y - p.leg[n].rise / size);       // a leg folds only so far: the foot goes by under the hip, not through it (and not through the floor)
        if (vec3& last = p.leg[n].bend; !fresh) {           // and swing around the leg no faster than a knee can
            line = normalize(ankle[n] - h); const vec3 a = last - line * dot(last, line), b = bend - line * dot(bend, line); if (length2(a) > 1e-4f) { const f32 way = length2(b) > 4e-3f ? std::atan2(dot(cross(a, b), line), dot(a, b)) : 0.f; bend = rotate(turn_from(line * clampf(way * (1 - std::exp(-26.f * dt)), -13.f * dt, 13.f * dt)), normalize(a)); } last = normalize(bend);
        } else last = normalize(bend);
        ik_two_bone(sk, pose, M, r.b[THIGH[n]], r.b[CALF[n]], r.b[FOOT[n]], ankle[n], lerp(h, ankle[n], .5f) + bend * 2.f, 1.f, &sole[n]); pose[B(TOE[n])].r = shown[n].toe; pose_to_model(sk, pose, M, r.b[TOE[n]]);
    } else for (int n = 0; n < 2; n++) { Leg& l = p.leg[n]; const f32 under = fresh ? 0.f : clampf(damp(l.floor - pos.y, 0, 8.f, dt) / size, -.35f, 0.f);      // hit while one foot stands lower than he does: that foot comes up while he staggers, not at once
        if (!k.far && k.act != CLIMB && k.act != VAULT && k.act != RAPPEL) off_floor(r, pose, M, n, l.bend, fresh ? 9.f : dt, under);
        { const vec3 h = M[B(THIGH[n])].pos(), kn = M[B(CALF[n])].pos(), an = M[B(FOOT[n])].pos(), line = normalize(an - h), b = kn - h; l.bend = normalize(b - line * dot(b, line)); } const FootKey c = foot_key(r, n, M[B(FOOT[n])].pos(), quat_from_mat(M[B(FOOT[n])]), pose[B(TOE[n])].r); const vec3 a = to_world(c.base); const mat4& foot = M[B(FOOT[n])]; l.how = Leg::Step; l.t = 0; l.len = .30f; l.at = {a.x, 0, a.z};      // when the clip is over a foot that stands flat stays where it is, the other one steps
        l.flat = speed < 1 && std::max(mul_point(foot, r.heel[n]).y, mul_point(foot, r.ball[n]).y) < .025f + under; l.floor = pos.y + under * size; l.floor_to = pos.y; l.rise = std::max(0.f, a.y - l.floor); l.off = {a.x, l.rise, a.z}; l.off_yaw = l.yaw = wrap_pi(p.root + c.yaw); l.off_tilt = l.tilt = c.tilt; l.toe = c.toe; l.looked = true; }

    // ---- gun and hands ----
    // The gun is put in its place first, then the hands are brought to it. While he aims, the barrel lies exactly on the line of fire and the sights in front of his right eye.
    const Gun& gun = gun_of(k.gun); p.has_gun = (bool)gun; p.muzzle = gun.muzzle; const f32 slid = p.slide, turned = p.turn; p.slide = p.turn = 0; const bool long_gun = k.hold == Hold::Rifle || hip || k.hold == Hold::Tube;
    const bool stows = k.stow >= 0 && gun && !whole, away = whole && gun && (climbs || k.act == REVIVE_HELPER || k.act == REVIVE_FRIEND); p.sling = fresh || k.far > 1 ? stows ? k.stow : (f32)away : stows ? p.sling + clampf(k.stow - p.sling, -9.f * dt, 9.f * dt) : clampf(p.sling + dt * (climbs ? STOW : away ? 1.8f : p.shot < .3f ? -12.f : p.off_ladder < 1.f ? -3.2f : -1.35f), 0.f, 1.f); const bool slings = p.sling > 0 || (whole && k.act == REVIVE_RISE && k.act_at < .6f);      // the one who helps and the one who is helped need their hands: the gun is on its way to his back or into his belt (1: there), or from there into his hands (0)
    const BoneXf held = !slings ? pose[B(WEAPON)] : whole ? r.in_hand[pistol] : all.limb[WEAPON]; const quat r0 = slings ? normalize(quat_from_mat(M[B(HAND_R)]) * held.r) : quat_from_mat(M[B(WEAPON)]); const vec3 p0 = slings ? mul_point(M[B(HAND_R)], held.t) : M[B(WEAPON)].pos(); quat gr = r0; vec3 gp = p0; p.line = [&] { const f32 to = whole ? k.aim_keep : p.aim * (1 - p.act_w * (1 - k.aim_keep)); return fresh ? to : p.line + clampf(to - p.line, -7.f * dt, 9.f * hurry * dt); }();      // never faster than a man lifts a gun, also when a clip takes over the whole body
    p.aside = fresh ? 0.f : p.aside + clampf((p.shot < .12f ? 0.f : p.shot < .8f ? .35f : .9f) - p.aside, -30.f * dt, 4.f * dt);      // a hit knocks the gun aside. Whoever fires keeps it on the line, and a shot brings it back there within three hundredths of a second
    const quat line = ry(look) * rx(pitch); const f32 w = half(p.line);
    if (w > .001f) gr = slerp(r0, turn_from(p.flinch.x * p.aside) * line, w);
    if (p.low = ease(p.low, k.low && long_gun && !bulky ? 1.f : 0.f, k.low ? 8.f : 8.f * hurry); p.low > .001f) gr = slerp(gr, ry(look + .70f) * rx(-.95f), smooth01(p.low));      // carried low a pistol points at the floor anyway
    {   // An arm swings a gun only so fast. Raising it toward something behind him is half a turn, and that would be over within three pictures.
        const quat was = conj(ry(p.root)) * p.swing; const f32 off = 2 * std::acos(std::min(1.f, std::fabs(dot(was, gr)))), most = (p.line > .99f && !p.late ? 70.f : 26.f) * dt;
        p.late = !fresh && (w > .001f || p.low > .001f || p.late) && off > most + 1e-3f; if (p.late) gr = slerp(was, gr, most / off); p.swing = ry(p.root) * gr;
    }
    if (w > .001f || p.low > .001f || p.late) {
        const vec3 s = M[B(ARM_R)].pos(); gp = s + rotate(gr * conj(r0), p0 - s);
        if (!shield && !hip) {
            if (pistol && gun.fore == Gun::Bar) gp += rotate(line, {0, 0, .085f}) * w;      // his left hand holds a grip eleven centimeters ahead of the right one: with arms as straight as for a pistol it would not get there
            const f32 below = p.ready * (1 - p.ads); if (!tube) gp += rotate(line, vec3{.012f, pistol ? -.05f : -.075f, pistol ? .04f : -.02f}) * (w * below);      // a tube stays on his shoulder
            if (const f32 see = w * (1 - below); see > .01f && !k.far) {
                const vec3 gap = rotate(conj(line), mul_point(M[B(HEAD)], r.eye) - gp) - gun.eye / size; const f32 x = clampf(gap.x, -.018f, .018f), y = clampf(gap.y, -.03f, .075f); gp += rotate(line, {x, y, 0}) * see;
                if (const f32 roll = clampf((gap.x - x) / .19f, -.24f, .24f) * see; std::fabs(roll) > .002f) { const quat h = ry(look), n = quat_from_mat(M[B(NECK)]), c = quat_from_mat(M[B(CHEST)]); pose[B(NECK)].r = normalize(conj(c) * (h * rz(roll) * conj(h)) * n); pose_to_model(sk, pose, M, r.b[NECK]); }      // cheek to the stock
            }
        }
    }
    if (!whole || w > .001f) { gp += rotate(gr, {0, 0, p.kick.x * (pistol ? .5f : 1.f)}); gr = gr * rx(p.climb.x * (pistol ? 1.f : .45f)); }
    if (slings) {                                           // his right hand takes it there and back, around his right side with the muzzle down. A gun never flies by itself
        const mat4 hook = hook_of(r, M, k.gun, k.slot, k.back, climbs ? -9.f : 0.f); const vec3 s = M[B(ARM_R)].pos(), h = hook.pos(); p.slung_yaw = p.root + face - (fresh ? 0.f : wrap_pi(p.root + face - p.slung_yaw) * std::exp(-11.f * dt)); const quat q = quat_from_mat(hook), turn = ry(wrap_pi(p.slung_yaw - p.root)); if (away) { gp = s + p.slung_at; gr = p.slung_r; } else { p.slung_at = gp - s; p.slung_r = gr; }
        const f32 m = smooth01((.72f - p.sling) / .72f); const quat mid = slerp(q, gr, .5f), down = quat_from_to(rotate(mid, {0, 0, -1}), rotate(turn, long_gun ? vec3{.40f, -1, 0} : vec3{0, -1, -.3f})) * mid; const vec3 over = long_gun ? s + rotate(turn, {.26f, -.42f, .02f}) : (h + gp) * .5f + rotate(turn, {.10f, 0, 0});
        gp = lerp(lerp(h, over, m), lerp(over, gp, m), m); gr = slerp(slerp(q, down, m), slerp(down, gr, m), m);
    }
    quat right = normalize(gr * conj(held.r)); vec3 wrist = gp - rotate(right, held.t); f32 off_grip = 0;
    // The thrust: that hand goes where the clip has it, up or down with his look (a dog lies at his feet). The other one keeps the gun.
    p.stab = fresh || k.stab > p.stab ? k.stab : std::max(k.stab, p.stab - 7.f * dt); const quat dip = ry(look) * rx(pitch * .60f * smooth01(p.stab)) * ry(-look); auto stabs = [&](u8 arm, u8 h, vec3& at, quat& q) { const vec3 s = M[B(arm)].pos(); at = s + rotate(dip, M[B(h)].pos() - s); q = normalize(dip * quat_from_mat(M[B(h)])); };
    const bool stab_r = p.stab > .001f && !k.stab_left; if (stab_r) { vec3 at; quat q; stabs(ARM_R, HAND_R, at, q); wrist = lerp(wrist, at, smooth01(p.stab)); right = slerp(right, q, smooth01(p.stab)); }
    if (gun && (k.work >= 0 || slid > 0 || turned > 0 || p.off_grip > 0)) {        // pump: the left hand does it. Bolt: the right hand leaves the grip, lifts the handle, pulls, pushes, and comes back
        const f32 q = k.work; if (q >= 0 && !gun.bolts) p.slide = smooth01((q - .08f) / .26f) * (1 - smooth01((q - .46f) / .30f));
        if (q >= 0 && gun.bolts) { p.turn = smooth01((q - .16f) / .12f) * (1 - smooth01((q - .74f) / .12f)); p.slide = smooth01((q - .28f) / .17f) * (1 - smooth01((q - .52f) / .20f)); off_grip = smooth01(q / .16f) * (1 - smooth01((q - .86f) / .14f)); }
        if (!fresh) { p.slide = std::max(p.slide, slid - 9.f * dt); p.turn = std::max(p.turn, turned - 9.f * dt); off_grip = std::max(off_grip, p.off_grip - 8.f * dt); }      // a hit in the middle of it: hand and bolt go back, they do not jump
        if (gun.lever != 0) { if (off_grip = p.slide > .001f ? 1.f : 0.f; off_grip > 0) { const quat swing = rx(p.slide * gun.lever); const vec3 pivot = gun.hinge / size; wrist = gp + rotate(gr, pivot + rotate(swing, rotate(conj(gr), wrist - gp) - pivot)); right = normalize(gr * swing * conj(gr) * right); } p.off_grip = off_grip; }      // his fingers stay in the loop: the whole hand swings down with the lever and back, and the left one holds the gun
        else if (p.off_grip = off_grip; off_grip > 0) wrist = lerp(wrist, gp + rotate(gr, (gun.bolt + rotate(rz(p.turn * gun.lifts), gun.handle) + vec3{0, 0, p.slide * gun.draws}) / size) - rotate(right, held.t), off_grip);
    } else p.off_grip = 0;
    if (slings) {
        if (const f32 holds = climbs ? p.sling < 1 ? 1.f : p.hold[0].on < 0 ? 1 - smooth01(p.stowed / .18f) : 0.f : smooth01((1 - p.sling) / .28f); holds > 0) { const quat turn = ry(face), to = nlerp(quat_from_mat(M[B(HAND_R)]), right, holds); ik_two_bone(sk, pose, M, r.b[ARM_R], r.b[FORE_R], r.b[HAND_R], lerp(M[B(HAND_R)].pos(), wrist, holds) + rotate(turn, {.9f * holds * (1 - holds), 0, 0}), lerp(M[B(FORE_R)].pos() + vec3{0, -.12f, 0}, M[B(ARM_R)].pos() + rotate(turn, {.40f, -.25f, .25f}), holds * smooth01(p.sling / .4f)), 1.f, &to); }
    } else if (w > .001f || p.low > .001f || p.late || off_grip > 0 || stab_r || std::fabs(p.kick.x) > 1e-4f) { ik_two_bone(sk, pose, M, r.b[ARM_R], r.b[FORE_R], r.b[HAND_R], wrist, M[B(FORE_R)].pos() + vec3{0, -.12f, 0}, 1.f, &right); if (off_grip <= 0 && !stab_r) { gp = M[B(WEAPON)].pos(); gr = quat_from_mat(M[B(WEAPON)]); } }
    p.stowed = p.sling < 1 ? 0.f : p.stowed + dt; if (climbs) ladder_limbs(r, p, k, pose, M, false, p.sling < 1 ? 1.f : 0.f);      // on a ladder his right hand stays at the gun until that hangs, then it goes to the rung from there
    if (p.has_spare = k.spare != WeaponId::None && gun_of(k.spare) && wdef(k.spare).cls != WeaponClass::Melee; p.has_spare) { const mat4 at = hook_of(r, M, k.spare, 1 - k.slot, k.back, climbs ? -9.f : 0.f); const vec3 to = mul_point(p.x, at.pos()); const quat q = rot * quat_from_mat(at); p.let_go_t += dt; const f32 u = p.let_go_t < .16f ? smooth01(p.let_go_t / .16f) : 1.f; p.spare = u < 1 ? mat_trs(lerp(p.let_go.pos(), to, u), nlerp(quat_from_mat(p.let_go), q, u)) : mat_trs(to, q); }      // let_go: on a bad line nobody saw how he put it away, then it goes there quickly instead of jumping
    { const bool under = p.has_spare && wdef(k.spare).two_handed, own = long_gun && gun && p.sling > .3f; p.room = ease(p.room, std::max(under ? .075f + gun_of(k.spare).thick : 0.f, own ? .075f + gun.thick : 0.f), 9.f); const mat4 c = p.x * M[B(CHEST)]; shield_place(r, p, k, mat_trs(c.pos(), rot * quat_from_mat(M[B(CHEST)])), world, dt); }
    auto left_to = [&](vec3 at, quat q, vec3 elbow, f32 much) { ik_two_bone(sk, pose, M, r.b[ARM_L], r.b[FORE_L], r.b[HAND_L], at, M[B(FORE_L)].pos() + elbow, much, &q); };
    // The left hand belongs on the gun's own fore-end; the clips were made with the carbine and the pistol.
    p.lid = ease(p.lid, k.lid, 30.f); p.touch = ease(p.touch, k.touch, k.touch > p.touch ? 13.f : 18.f);
    { f32 lw = !gun || shield || k.left_free ? 0.f : long_gun || whole ? 1.f : p.aim; lw *= (1 - p.cart) * (1 - p.carry) * (1 - smooth01(p.grab * 2)) * smooth01((.32f - p.sling) / .32f); p.reach = ease(p.reach, lw, lw < p.reach ? 22.f : 13.f); }
    if (p.reach > .01f && !k.far) {
        const Rig::Grasp* around = gun.fore == Gun::Bar ? &r.bar : gun.fore == Gun::Iron ? &r.iron : nullptr; const mat4& ref = around ? around->hand : long_gun ? r.rifle_l : r.pistol_l; const vec3 from = around ? around->at : long_gun ? r.rifle_grip : r.pistol_grip; const quat drop = rx(gun.breaks * p.lid), ref_r = quat_from_mat(ref), own = conj(r0) * quat_from_mat(M[B(HAND_L)]), hand = normalize(gr * drop * nlerp(own, ref_r, std::max(p.aim, .35f)));
        const vec3 fore = gun.breaks != 0 ? gun.hinge + rotate(drop, gun.grip_l - gun.hinge) : gun.grip_l; if (around && around->own) { pose[B(FINGERS_L)].r = nlerp(pose[B(FINGERS_L)].r, around->fingers, p.reach); pose[B(THUMB_L)].r = nlerp(pose[B(THUMB_L)].r, around->thumb, p.reach); } const vec3 palm = rotate(conj(ref_r), from - ref.pos());
        left_to(gp + rotate(gr, (fore + vec3{0, 0, gun.bolts || gun.lever != 0 ? 0.f : p.slide * .082f}) / size) - rotate(hand, palm), hand, lerp(M[B(ARM_L)].pos() + rotate(ry(face), {-.34f, -.24f, .03f}) - M[B(FORE_L)].pos(), k.big ? rotate(quat_from_mat(M[B(CHEST)]), vec3{-.34f, -.10f, 0}) : vec3{-.05f, -.15f, 0}, p.aim), p.reach);      // carrying the gun low, the elbow stays outside the vest, and the giants keep it outside their padded chest all the time
    }
    if (p.stab > .001f && k.stab_left) { vec3 at; quat q; stabs(ARM_L, HAND_L, at, q); left_to(at, q, {-.05f, -.10f, 0}, 1.f); }
    {   // Every gun has its magazine well somewhere else: near it the thing goes there, not where the carbine has its own, and the hand goes where it holds that thing.
        const f32 t = k.act_at; const bool big = loads_big(k.act), on = gun && !k.far && (big || k.act == RELOAD_PISTOL); auto span = [t](f32 a, f32 b, f32 c, f32 d) { return smooth01((t - a) / (b - a)) * (1 - smooth01((t - c) / (d - c))); };
        p.dock = ease(p.dock, !on ? 0.f : big ? std::max(span(.20f, .38f, .50f, .80f), span(1.12f, 1.42f, 1.55f, 1.65f)) : std::max(span(.06f, .20f, .28f, .50f), span(.76f, 1.0f, 1.10f, 1.18f)), 34.f);
        p.clasp = ease(p.clasp, !on ? 0.f : big ? span(.22f, .38f, 1.55f, 1.68f) : span(.60f, .76f, 1.10f, 1.22f), 24.f);
        if (p.clasp > .01f) {
            const mat4 prop = M[B(PROP_L)], hand = M[B(HAND_L)], held = grip_of(gun, p.dock); const vec3 off = rotate(gr, vec3{0, 0, gun.nearer * smooth01((t - 1.04f) / .10f) * (1 - smooth01((t - 1.40f) / .11f))} / size) + rotate(gr, (gun.well - (k.act == TUBE_LOAD ? CLIP_WELL_T : k.act == SPIN_LOAD ? CLIP_WELL_H : long_gun ? CLIP_WELL_L : CLIP_WELL_S)) / size) * p.dock; const quat q = quat_from_mat(prop), turn = q * quat_from_mat(held) * conj(q);
            if (gun.spread > 0) pose[B(FINGERS_L)].r = pose[B(FINGERS_L)].r * ry(gun.spread * p.clasp * 50 * DEG);
            left_to(lerp(hand.pos(), prop.pos() + off + rotate(q, held.pos() / size) + rotate(turn, hand.pos() - prop.pos()), p.clasp), normalize(slerp(quat{}, turn, p.clasp) * quat_from_mat(hand)), {}, 1.f);
        }
    }
    p.rack = k.rack; if (p.pull = ease(p.pull, k.pull, k.pull > p.pull ? 26.f : 16.f); p.pull > .01f && gun && !k.far) { const quat hand = quat_from_mat(M[B(HAND_L)]); left_to(gp + rotate(gr, (gun.knob + vec3{0, 0, k.rack * gun.rack}) / size) - rotate(hand, FIST_L), hand, {-.06f, -.06f, 0}, smooth01(p.pull)); }      // the handle of his bolt is on the left: he pulls it back with that hand and lets it fly
    if (p.touch > .01f && gun && !k.far) {                  // the machine gun's cover: the left hand throws it open on its way to the box and shuts it when the new one sits. It holds the rear edge, from the left
        const quat ref_r = quat_from_mat(r.rifle_l), up = rx(COVER_UP * p.lid), hand = normalize(gr * up * rz(-PI * .5f) * ref_r); const vec3 palm = rotate(conj(ref_r), r.rifle_grip - r.rifle_l.pos());
        left_to(gp + rotate(gr, (gun.hinge + rotate(up, COVER_EDGE)) / size) - rotate(hand, palm), hand, {-.20f, -.05f, .05f}, smooth01(p.touch));
    }
    if (p.fed > .01f && gun) {                              // shells, one by one: down to the belt, up to the port under the gun, a push
        const f32 q = std::max(0.f, k.feed); const vec3 port = gp + rotate(gr, (gun.mag_at + vec3{0, -.055f, 0}) / size), belt = M[B(PELVIS)].pos() + rotate(ry(face), {-.17f, .10f, -.15f}), rest = lerp(port, belt, .35f);
        const vec3 at = q < .24f ? lerp(rest, belt, smooth01(q / .24f)) : q < .58f ? lerp(belt, port, smooth01((q - .28f) / .30f)) : q < .70f ? port + rotate(gr, {0, .02f, -.03f}) * smooth01((q - .58f) / .08f) : lerp(port, rest, smooth01((q - .70f) / .30f));
        mat4 up; up.m[0][0] = 0; up.m[0][1] = 1; up.m[1][0] = -.894f; up.m[1][1] = 0; up.m[1][2] = -.448f; up.m[2][0] = -.448f; up.m[2][1] = 0; up.m[2][2] = .894f; const quat hand = normalize(gr * quat_from_mat(up)); left_to(at - rotate(hand, FIST_L), hand, {-.08f, -.15f, .02f}, p.fed);      // palm up, fingers ahead under the gun
    }
    if (shield && !whole && p.open > .001f) {   // the shield swings to his left side like a door
        const f32 o = smooth01(p.open); const mat4 at = M[B(PROP_L)]; const quat turn = ry(1.05f * o), q = turn * quat_from_mat(at), hand = normalize(q * conj(pose[B(PROP_L)].r)); const vec3 s = M[B(ARM_L)].pos(), to = s + rotate(turn, at.pos() - s) + rotate(ry(face), {-.04f, -.10f, .02f}) * o; left_to(to - rotate(hand, pose[B(PROP_L)].t), hand, {-.15f, -.15f, .05f}, 1.f);
    }
    // His own plate never cuts through his helmet, whether a blow throws it back or he hangs on it with one knee on the floor: he pushes its upper half away from him as far as his head needs. Where the arm is too short for that, it tips around the handle.
    if (shield) for (const f32 low : {.30f, 0.f}) {
        constexpr f32 HELMET = .172f; const mat4 at = M[B(PROP_L)]; const quat q = quat_from_mat(at); const vec3 h0 = rotate(conj(q), mul_point(M[B(HEAD)], rotate(conj(r.rest[HEAD]), vec3{0, .072f, -.018f})) - at.pos()) * size + vec3{0, low, 0}; f32 tip = 0;
        for (int n = 0; n < 3; n++) { const vec3 h = rotate(rx(tip), h0); const f32 off = std::hypot(std::max(0.f, std::fabs(h.x) - .309f), std::max({0.f, h.y - low - .689f, low - .609f - h.y})); tip = off >= HELMET || h0.y < .05f ? 0.f : clampf(std::asin(clampf((-.093f + .66f * h.x * h.x + std::sqrt(HELMET * HELMET - off * off)) / std::hypot(h0.y, h0.z), -1.f, 1.f)) - std::atan2(h0.z, h0.y), 0.f, 1.2f) * smooth01((HELMET - off) / .06f) * smooth01((h0.y - .05f) / .12f); }
        if (tip > .002f) { const quat hand = normalize(q * rx(-tip) * conj(pose[B(PROP_L)].r)); left_to(at.pos() - rotate(q, vec3{0, low * (1 - std::cos(tip)), low * std::sin(tip)}) / size - rotate(hand, pose[B(PROP_L)].t), hand, {}, 1.f); }
    }
    if (p.grab > .01f) { const quat q = conj(rot) * quat_from_mat(p.shield), hand = normalize(q * conj(r.fist.r)); left_to(to_body(p.shield.pos()) - rotate(hand, r.fist.t), hand, {-.15f, -.15f, .05f}, p.grab); }      // his own shield swings around his left side: that hand takes it there
    if (slings && !whole) left_to(M[B(ARM_L)].pos() + rotate(ry(face), {-.09f, -.40f, -.19f}), quat_from_mat(M[B(HAND_L)]), {-.12f, -.10f, .12f}, smooth01(std::min(p.sling, 1 - p.sling) / .35f));      // while the right hand fetches the gun the left one does not wait in the air
    if (p.carry > .01f && !whole) {                         // the arm hangs down with the weight of the box
        const f32 swing = p.go * .05f * std::sin(p.phase * TAU); mat4 down; down.m[1][1] = 0; down.m[1][2] = -1; down.m[2][1] = 1; down.m[2][2] = 0; const quat hand = ry(face) * quat_from_mat(down); left_to(M[B(ARM_L)].pos() + rotate(ry(face), {-.155f, -.520f, -.01f + swing}), hand, {-.10f, -.05f, .15f}, p.carry * (1 - p.act_w));
    }
    if (p.cart > .01f) {                                    // both hands on the handle of the cart, wherever it swings
        const mat4 clip = mat_trs({0, 1.02f, -.50f}, {}), handle = mat_trs(to_body(k.cart_at), ry(wrap_pi(k.cart_yaw - p.root))) * inverse_affine(clip);
        for (int n = 0; n < 2; n++) { const u8 h = n ? HAND_L : HAND_R, a = n ? ARM_L : ARM_R, e = n ? FORE_L : FORE_R; const mat4 to = handle * M[B(h)]; const quat q = quat_from_mat(to); ik_two_bone(sk, pose, M, r.b[a], r.b[e], r.b[h], to.pos(), M[B(e)].pos() + vec3{0, -.2f, 0}, p.cart, &q); }
    }
    // A hand has weight: when something new begins (another gun, a clip that ends early, a hit) it gets there quickly, but it is never somewhere else at once. On the gun it stays on the gun.
    { const bool swings = k.act == THROW || k.act == MELEE || k.act == BASH || p.stab > 0; const vec3 at = M[B(HAND_L)].pos(), d = at - p.palm; if (const f32 l = length(d), most = (climbs ? 60.f : swings ? 21.f : 8.5f) * dt; !fresh && dt > 0 && l > most && l < 1.5f && (p.reach < .97f || p.cut < .3f)) { const quat q = quat_from_mat(M[B(HAND_L)]); left_to(p.palm + d * (most / l), q, {-.05f, -.12f, 0}, 1.f); } p.palm = M[B(HAND_L)].pos(); }
    if (!slings) { p.slung_at = gp - M[B(ARM_R)].pos(); p.slung_r = gr; p.slung_yaw = p.root + face; }
    p.gun = mat_trs(mul_point(p.x, gp), rot * gr);
    // Where the next clip has to begin: the legs as they are on the screen, the arms as they were before they were brought to the gun. That is done again in every picture, with weights of its own that never jump.
    p.flow.last = pose; if (!climbs) for (u8 i : {NECK, CLAV_L, ARM_L, FORE_L, HAND_L, FINGERS_L, THUMB_L, CLAV_R, ARM_R, FORE_R, HAND_R, FINGERS_R, THUMB_R, WEAPON, PROP_L}) p.flow.last[B(i)] = bare[B(i)];
    p.fresh = false;
}
} // namespace bf::people
