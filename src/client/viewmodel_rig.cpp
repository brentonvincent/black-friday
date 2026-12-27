// First-person arms: from two wrists and the angles of the fingers to the bones of the skeleton `fparms`. The hand decides, the arm follows: nobody sees the shoulder, so the forearm may choose the direction that is easiest for the wrist.
#include "client/viewmodel_internal.h"
namespace bf::fp {
namespace {
constexpr const char* FINGER[5] = {"thumb", "index", "middle", "ring", "pinky"};
struct SideBones { i32 upper = -1, elbow = -1, fore = -1, twist = -1, end = -1, wrist = -1, hand = -1, joint[5][3], half[5][3]; Xf bind[5][3]; quat thumb; };
struct Rig { const Skeleton* s = nullptr; SideBones side[2]; MeshId mesh = 0; u64 mask[4] = {}; f32 forearm = .268f, upperarm = .30f; bool tried = false; std::vector<mat4> model; } rig;

bool load() {
    if (rig.tried) return rig.s;
    rig.tried = true; const Skeleton* s = skeleton_get("fparms"); if (!s || !vfs_exists("mesh/fp_arms.bfm")) { LOGE("viewmodel: anim/fparms.bfs or mesh/fp_arms.bfm is missing, no arms"); return false; }
    bool ok = true; auto bone = [&](std::string n, int side) { n += side ? "_r" : "_l"; const i32 b = s->find_bone(n); if (b < 0) { LOGE("viewmodel: skeleton fparms has no bone %s", n.c_str()); ok = false; } return b; };
    for (int k = 0; k < 2; k++) {
        SideBones& b = rig.side[k]; b.upper = bone("upperarm", k); b.elbow = bone("elbow_k", k); b.fore = bone("forearm", k); b.twist = bone("forearm_twist", k); b.end = bone("forearm_end", k); b.wrist = bone("wrist_k", k); b.hand = bone("hand", k);
        for (int f = 0; f < 5; f++) for (int j = 0; j < 3; j++) { const std::string n = FINGER[f]; b.joint[f][j] = bone(n + "_0" + std::to_string(j + 1), k); b.half[f][j] = bone(n + "_k" + std::to_string(j + 1), k); }
        if (!ok) return false;
        for (int f = 0; f < 5; f++) for (int j = 0; j < 3; j++) { const BoneXf& x = s->bones[(size_t)b.joint[f][j]].bind; b.bind[f][j] = {x.t, x.r}; }
        b.thumb = b.bind[0][0].r;                           // the thumb lies turned against the palm; its zero is the rest pose
        rig.forearm = dist(s->bind_model[(size_t)b.fore].pos(), s->bind_model[(size_t)b.hand].pos()); rig.upperarm = dist(s->bind_model[(size_t)b.upper].pos(), s->bind_model[(size_t)b.fore].pos());
    }
    rig.mesh = gfx_mesh("fp_arms"); const auto& sub = gfx_mesh_info(rig.mesh).submeshes; for (size_t i = 0; i < sub.size() && i < 64; i++) { const int look = sub[i].empty() ? 0 : sub[i].back() - '0'; if (look >= 0 && look < 4) rig.mask[look] |= 1ull << i; }
    rig.model.assign(s->bones.size(), mat4{}); rig.s = s; return true;
}
const quat MIRROR(quat q) { return {q.x, -q.y, -q.z, q.w}; }                    // the same turn on the other hand
quat axes(vec3 y, vec3 z) { z = normalize(z); vec3 x = cross(y, z); const f32 l = length(x); x = l > 1e-4f ? x / l : normalize(cross(std::fabs(z.y) < .9f ? vec3{0, 1, 0} : vec3{1, 0, 0}, z)); y = cross(z, x); mat4 m; for (int i = 0; i < 3; i++) { m.m[0][i] = x[i]; m.m[1][i] = y[i]; m.m[2][i] = z[i]; } return quat_from_mat(m); }

constexpr f32 SLEEVE_END = .174f, SLEEVE_ROOM = .11f, SLEEVE_MORE = .34f;       // the sleeve ends this far behind the elbow, its end wants to be this far outside the picture, and it can get this much longer for it
f32 swung[2] = {};                                          // how far each forearm has swung down for it, 0..1

void solve_side(int k, const ArmPose& a, vec2 edge, f32 dt, ArmLook& look) {
    SideBones& b = rig.side[k]; std::vector<mat4>& M = rig.model; const f32 out = k ? 1.f : -1.f;
    // Forearm: between what the wrist would like (straight on from the hand) and where the elbow would like to be, but never more than 62 degrees of bend.
    const vec3 back = rotate(a.wrist.r, {0, 0, 1}), want = normalize(a.elbow - a.wrist.p); vec3 dir = normalize(back * .42f + want * .58f); if (length2(dir) < .01f) dir = back;
    auto limit = [&](vec3 d, f32 most) { const f32 q = std::acos(clampf(dot(back, d), -1.f, 1.f)); return q > most ? rotate(quat_axis(cross(back, d), most), back) : d; }; dir = limit(dir, 62.f * DEG);
    const vec3 shoulder = lerp(vec3{out * .19f, -.24f, .16f}, a.shoulder, a.given); auto upper_arm = [&](vec3 elbow_) { const vec3 u = shoulder - elbow_; return length2(u) < 1e-4f ? vec3{0, 0, 1} : normalize(u); };
    // The sleeve is cut off behind the elbow. If that end came near the picture, the forearm swings down and the wrist gives way a little more. How far is a matter of price: six centimeters too few cost as much as a swing of 70 degrees.
    // A hard limit instead made the elbow hop from one side of the picture to the other for the sake of two millimeters. What is left of such changes glides.
    auto outside = [&](vec3 d) { const vec3 e = a.wrist.p + d * rig.forearm, q = e + upper_arm(e) * SLEEVE_END; return std::max((edge.y * q.z - q.y) / std::sqrt(1 + edge.y * edge.y), (out * q.x + edge.x * q.z) / std::sqrt(1 + edge.x * edge.x)); };
    const vec3 down = normalize(vec3{out * .22f, -1.f, .20f}); const f32 way = std::acos(clampf(dot(dir, down), -1.f, 1.f)); const vec3 hinge_ = cross(dir, down); const vec3 about = length2(hinge_) > 1e-8f ? normalize(hinge_) : vec3{1, 0, 0};
    auto swing = [&](f32 q) { return limit(rotate(quat_axis(about, way * q), dir), 80.f * DEG); };
    constexpr int STEPS = 12; f32 price[STEPS + 1]; int low = 0;
    for (int i = 0; i <= STEPS; i++) { const f32 q = (f32)i / STEPS, lack = std::max(0.f, SLEEVE_ROOM - outside(swing(q))) / .06f, pay = q * way / 1.2f; price[i] = lack * lack + pay * pay; if (price[i] < price[low]) low = i; if (i == 0 && lack <= 0) break; }
    f32 best = (f32)low / STEPS; if (low > 0 && low < STEPS) if (const f32 n = price[low - 1] - 2 * price[low] + price[low + 1]; n > 1e-9f) best += .5f * (price[low - 1] - price[low + 1]) / n / STEPS;
    swung[k] = dt < 0 ? best : damp(swung[k], best, 20.f, dt); if (swung[k] > .001f) dir = swing(swung[k]);
    if (a.given > 0) {                                       // on a ladder the arm is worked out from the shoulder. An elbow that ought to be on the far side of the hand goes below it: without that it would hop from one side to the other there
        vec3 to = normalize(a.elbow_at - a.wrist.p); if (const f32 far = dot(back, to); far < std::cos(80.f * DEG)) { const f32 o = std::max(0.f, -far); to = rotate(quat_axis(cross(back, to) + cross(back, down) * (.8f * o * o), 80.f * DEG), back); }
        dir = normalize(lerp(dir, to, a.given));
    }
    const f32 bend = std::acos(clampf(dot(back, dir), -1.f, 1.f)); const vec3 elbow = a.wrist.p + dir * rig.forearm, up = upper_arm(elbow); vec3 stub = elbow + up * SLEEVE_END;
    // Whoever reaches far ahead shows more of his upper arm than the sleeve has. Then it gets longer toward the shoulder until its end is far enough outside again, below or at the side, whichever is nearer.
    const f32 low_n = 1 / std::sqrt(1 + edge.y * edge.y), side_n = 1 / std::sqrt(1 + edge.x * edge.x); auto below = [&](vec3 q) { return (edge.y * q.z - q.y) * low_n; }; auto beside = [&](vec3 q) { return (out * q.x + edge.x * q.z) * side_n; };
    auto more = [](f32 has, f32 gain) { constexpr f32 WANT = SLEEVE_ROOM + .02f; return has >= WANT ? 0.f : gain > .05f ? (WANT - has) / gain : 1.f; }; const f32 longer = std::min({more(below(stub), below(up)), more(beside(stub), beside(up)), SLEEVE_MORE}); stub += up * longer; look.end = stub; look.hidden = std::max(below(stub), beside(stub));
    // Roll: the hand's own at the wrist, less and less toward the elbow, as skin and sleeve do.
    const quat end = axes(rotate(a.wrist.r, {0, 1, 0}), dir); vec3 hinge = cross(up, -dir); const f32 hl = length(hinge); hinge = hl > .05f ? hinge / hl : vec3{-out, 0, 0}; const vec3 natural = normalize(cross(dir, hinge) * -.35f + vec3{out * .75f, .65f, .25f});
    const quat calm = axes(natural, dir); const quat d = conj(end) * calm; f32 roll = wrap_pi(2.f * std::atan2(d.z, d.w)); look.twist = roll / DEG; look.bend = bend / DEG; look.elbow = elbow; const f32 r = clampf(roll, -1.9f, 1.9f);
    const quat fore = end * quat_axis({0, 0, 1}, r * .8f), mid = end * quat_axis({0, 0, 1}, r * .45f); const vec3 fy = rotate(fore, {0, 1, 0}); const quat upper = axes(fy, up); const quat half = nlerp(fore, upper, .5f);
    M[(size_t)b.upper] = mat_trs(elbow + up * (rig.upperarm + longer), upper); M[(size_t)b.elbow] = mat_trs(elbow, half); M[(size_t)b.fore] = mat_trs(elbow, fore); M[(size_t)b.twist] = mat_trs(a.wrist.p + dir * (rig.forearm * .45f), mid); M[(size_t)b.end] = mat_trs(a.wrist.p, end); M[(size_t)b.wrist] = mat_trs(a.wrist.p, nlerp(end, a.wrist.r, .5f)); M[(size_t)b.hand] = mat(a.wrist);
    // Fingers. A bend is a turn about -X on both hands, sideways and twist change their sign on the left one.
    const quat ident; auto bent = [](f32 deg) { return quat_axis({1, 0, 0}, -deg * DEG); };
    for (int f = 0; f < 5; f++) {
        const f32* q = a.f.a.data() + (f ? 5 + 4 * (f - 1) : 0); quat first, first_half; f32 b2, b3;
        if (f == 0) { first = quat_axis({0, 1, 0}, -q[0] * DEG) * bent(q[1]) * quat_axis({0, 0, 1}, q[2] * DEG); first_half = quat_axis({0, 1, 0}, -q[0] * .5f * DEG) * bent(q[1] * .5f) * quat_axis({0, 0, 1}, q[2] * .5f * DEG); b2 = q[3]; b3 = q[4]; }
        else { const quat s = quat_axis({0, 1, 0}, -q[0] * DEG); first = s * bent(q[1]); first_half = s * bent(q[1] * .5f); b2 = q[2]; b3 = q[3]; }
        if (!k) { first = MIRROR(first); first_half = MIRROR(first_half); }
        const quat base = f == 0 ? b.thumb : ident; const Xf j1 = a.wrist * Xf{b.bind[f][0].p, base * first}, j2_at = j1 * Xf{b.bind[f][1].p, ident}, j2 = j1 * Xf{b.bind[f][1].p, bent(b2)}, j3 = j2 * Xf{b.bind[f][2].p, bent(b3)};
        M[(size_t)b.joint[f][0]] = mat(j1); M[(size_t)b.joint[f][1]] = mat(j2); M[(size_t)b.joint[f][2]] = mat(j3); M[(size_t)b.half[f][0]] = mat(a.wrist * Xf{b.bind[f][0].p, base * first_half}); M[(size_t)b.half[f][1]] = mat(Xf{j2_at.p, j1.r * bent(b2 * .5f)}); M[(size_t)b.half[f][2]] = mat(Xf{j3.p, j2.r * bent(b3 * .5f)});
    }
}
} // namespace

bool rig_ready() { return load(); }
MeshId rig_mesh() { return load() ? rig.mesh : 0; }
u64 rig_mask(int skin) { return rig.mask[(skin % 4 + 4) % 4]; }
void rig_solve(const ArmPose (&arm)[2], vec2 edge, f32 dt, std::vector<mat4>& skin, ArmLook (&look)[2]) {
    if (!load()) { skin.clear(); return; }
    for (int k = 0; k < 2; k++) solve_side(k, arm[k], edge, dt, look[k]);
    skin.resize(rig.model.size()); model_to_skin(*rig.s, rig.model, skin.data());
}
} // namespace bf::fp
