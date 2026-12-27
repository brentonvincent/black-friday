// Ragdolls: rigid parts (one per big bone) with real masses and inertia, held together by joints that stop where the ones of a body do.
// Solved with positions and many small steps, which never gains energy. What makes it look heavy: muscles hold the pose for a moment and then let go,
// joints are damped, nothing bounces, and floors grip. All part frames are "turned away from the bind pose", so limits can be written in bind-pose directions: x = right, y = up, z = back.
#include "anim/anim.h"
#include "phys/accel.h"
#include <atomic>
namespace bf {
namespace {
using Part = Ragdoll::Part; using Joint = Ragdoll::Joint; using Ball = Ragdoll::Ball;
constexpr f32 GRAVITY = 14.f, RATE = 240.f, GRIP = .85f, TOP_SPEED = 12.f, TOP_SPIN = 24.f, PUSH_OUT = 2.5f;      // PUSH_OUT: how fast a part that started inside something is moved out (m/s)
constexpr int MAX_PARTS = 18;
constexpr f32 CURVE[5] = {2.000273f, .654542f, .352270f, -.088299f, .222535f};      // see turned_by()

enum Kind : u8 { NONE, HINGE, BOX, CONE };
// HINGE: bends toward `flex` between lim[0] and lim[1] degrees, may lean lim[2] degrees off its axis.
// BOX: turn about x, y, z between lim[0..1], [2..3], [4..5] degrees (small joints).
// CONE: how far the bone may point back, outward, inward, up (cosines lim[0..3]), and twist lim[4] degrees either way (hips and shoulders).
struct PartDef { const char* bone; i8 up; f32 mass, radius; const char* tip; f32 out; Kind kind; vec3 flex; f32 lim[6]; f32 hold, hold_s, drag, dry; };      // up: trunk part it hangs on, -1 = the limb part before it. hold = muscle stiffness (N m / rad) at the start, gone after hold_s. drag = N m s / rad, dry = friction that holds small motions completely (N m)
constexpr PartDef HUMAN_TRUNK[] = {
    {"pelvis", -1, 13, .105f, nullptr, 0, NONE, {}, {}, 0, 0, 0, 0},
    {"spine_03", 0, 24, .125f, nullptr, 0, BOX, {}, {-55, 24, -35, 35, -30, 30}, 260, .45f, 4, 20},
    {"head", 1, 6, .095f, nullptr, .09f, BOX, {}, {-45, 38, -55, 55, -35, 35}, 34, .5f, .8f, 3.5f}};
constexpr PartDef HUMAN_LIMBS[] = {
    {"upperarm", 1, 2.8f, .046f, "forearm", 0, CONE, {}, {.50f, 2, .45f, .93f, 75}, 34, .5f, .8f, 4},
    {"forearm", -1, 1.9f, .040f, "hand", 0, HINGE, {0, 0, -1}, {-4, 140, 9}, 22, .5f, .4f, 2},
    {"hand", -1, .9f, .030f, "hand", .13f, BOX, {}, {-45, 45, -45, 45, -45, 45}, 6, .5f, .1f, .5f},
    {"thigh", 0, 9.5f, .074f, "calf", 0, CONE, {}, {.30f, .62f, .30f, .45f, 32}, 170, .32f, 2.4f, 12},
    {"calf", -1, 4.8f, .054f, "foot", 0, HINGE, {0, 0, 1}, {-6, 138, 5}, 120, .30f, 1.4f, 7},
    {"foot", -1, 1.9f, .036f, "toe", .05f, BOX, {}, {-40, 20, -15, 15, -20, 20}, 30, .35f, .4f, 2}};
constexpr PartDef DOG_TRUNK[] = {
    {"pelvis", -1, 6.5f, .072f, nullptr, 0, NONE, {}, {}, 0, 0, 0, 0},
    {"spine_03", 0, 12, .105f, nullptr, 0, BOX, {}, {-28, 28, -28, 28, -22, 22}, 90, .4f, 1.4f, 6},
    {"neck", 1, 2.2f, .062f, "head", 0, BOX, {}, {-55, 45, -45, 45, -30, 30}, 16, .4f, .35f, 1.8f},
    {"head", 2, 2.2f, .062f, nullptr, .17f, BOX, {}, {-45, 50, -35, 35, -35, 35}, 7, .4f, .15f, .7f},
    {"tail_01", 0, .45f, .020f, "tail_03", 0, BOX, {}, {-50, 50, -45, 45, -45, 45}, 1.2f, .4f, .03f, .06f},
    {"tail_03", 4, .30f, .018f, "tail_05", .07f, BOX, {}, {-45, 45, -45, 45, -45, 45}, .5f, .4f, .015f, .03f}};
constexpr PartDef DOG_LIMBS[] = {
    {"upperarm", 1, 1.3f, .042f, "forearm", 0, HINGE, {0, 0, -1}, {-50, 55, 13}, 20, .32f, .25f, 1.1f},
    {"forearm", -1, .8f, .026f, "hand", 0, HINGE, {0, 0, -1}, {-32, 85, 6}, 13, .32f, .14f, .6f},
    {"hand", -1, .5f, .020f, "fingers", .03f, HINGE, {0, 0, 1}, {-25, 85, 7}, 5, .32f, .05f, .18f},
    {"thigh", 0, 1.9f, .056f, "calf", 0, HINGE, {0, 0, -1}, {-45, 60, 14}, 32, .32f, .32f, 1.7f},
    {"calf", -1, .9f, .030f, "foot", 0, HINGE, {0, 0, 1}, {-48, 60, 5}, 20, .32f, .16f, .8f},
    {"foot", -1, .55f, .020f, "toe", .03f, HINGE, {0, 0, -1}, {-42, 55, 6}, 9, .32f, .06f, .25f}};
struct Rig { std::span<const PartDef> trunk, limbs; bool dog; };

// Where the skin needs contact: position along the part's bone (0 = joint, 1 = tip) and radius.
struct BallDef { u8 limb; f32 at, r; };
constexpr BallDef HUMAN_BALLS[] = {{0, .45f, .047f}, {0, 1, .042f}, {1, .5f, .040f}, {1, 1, .034f}, {2, .55f, .030f}, {2, 1, .024f}, {3, .32f, .080f}, {3, .68f, .068f}, {3, 1, .058f}, {4, .35f, .056f}, {4, .7f, .046f}, {4, 1, .046f}, {5, .45f, .036f}, {5, 1, .028f}};
constexpr BallDef DOG_BALLS[] = {{0, .5f, .044f}, {0, 1, .034f}, {1, .5f, .026f}, {1, 1, .022f}, {2, .5f, .020f}, {2, 1, .020f}, {3, .5f, .056f}, {3, 1, .038f}, {4, .5f, .030f}, {4, 1, .023f}, {5, .5f, .021f}, {5, 1, .020f}};

bool pick_rig(const Skeleton& s, Rig& out) {
    if (s.find_bone("scapula_l") >= 0 && s.find_bone("neck_02") >= 0) out = {DOG_TRUNK, DOG_LIMBS, true}; else out = {HUMAN_TRUNK, HUMAN_LIMBS, false};
    if (s.bind_model.size() != s.bones.size() || s.find_bone("neck") < 0 || s.find_bone("spine_02") < 0) return false;
    for (const PartDef& d : out.trunk) if (s.find_bone(d.bone) < 0 || (d.tip && s.find_bone(d.tip) < 0)) return false;
    for (const PartDef& d : out.limbs) for (const char* e : {"_l", "_r"}) if (s.find_bone(std::string(d.bone) + e) < 0 || s.find_bone(std::string(d.tip) + e) < 0) return false;
    return true;
}

// ---- moving rigid parts ----
struct Live { vec3 px; quat pq; vec3 aw; };                  // per part and small step: where it was, and its long axis in the world
inline vec3 give_way(const Part& p, const Live& l, vec3 t) { return t * p.it + l.aw * (dot(l.aw, t) * (p.ia - p.it)); }        // inverse inertia times t
inline void turn(Part& p, vec3 r) { const quat d{r.x * .5f, r.y * .5f, r.z * .5f, 0}, e = d * p.q; quat q{p.q.x + e.x, p.q.y + e.y, p.q.z + e.z, p.q.w + e.w}; const f32 k = 1.5f - .5f * (q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w); p.q = k > .8f ? quat{q.x * k, q.y * k, q.z * k, q.w * k} : normalize(q); }
inline vec3 turned_by(const quat& q) {                      // rotation vector. The fitted curve is angle / sin(angle / 2) over cos(angle / 2), right to 0.1 percent
    const f32 s = q.w < 0 ? -1.f : 1.f, x = 1 - q.w * s; return vec3{q.x, q.y, q.z} * (s * (CURVE[0] + x * (CURVE[1] + x * (CURVE[2] + x * (CURVE[3] + x * CURVE[4])))));
}

inline vec3 small_turn(const quat& now, const quat& before) { const quat d = now * conj(before); return vec3{d.x, d.y, d.z} * (d.w < 0 ? -2.f : 2.f); }       // rotation vector of a small turn
// Turns b against a by the rotation vector e; both give way by their inertia.
inline void bend(Part& a, const Live& la, Part& b, const Live& lb, vec3 e) {
    const f32 th = length(e); if (th < 1e-5f) return;
    const vec3 n = e / th, ia = give_way(a, la, n), ib = give_way(b, lb, n); const f32 l = th / (dot(n, ia) + dot(n, ib)); turn(a, ia * -l); turn(b, ib * l);
}
// Muscles and dry friction of a joint in one go. pull = turn that would bring the held pose back, given way to softly (soft = 1 / (stiffness * h * h)); slip = turn of this small step, taken back as far as the torque `most` allows.
inline void hold_joint(Part& a, const Live& la, Part& b, const Live& lb, vec3 pull, f32 soft, vec3 slip, f32 most) {
    vec3 t; if (const f32 l2 = length2(pull); l2 > 1e-10f) t = pull * (l2 / (dot(pull, give_way(a, la, pull)) + dot(pull, give_way(b, lb, pull)) + soft * l2));
    if (const f32 l2 = length2(slip); l2 > 1e-12f) t += slip * std::min(l2 / (dot(slip, give_way(a, la, slip)) + dot(slip, give_way(b, lb, slip))), most / std::sqrt(l2));
    turn(a, give_way(a, la, t) * -1.f); turn(b, give_way(b, lb, t));
}
// Moves the point at lever rb of b by c along n against the point at lever ra of a.
inline void shift(Part& a, const Live& la, vec3 ra, Part& b, const Live& lb, vec3 rb, vec3 n, f32 c) {
    const vec3 ta = cross(ra, n), tb = cross(rb, n), ia = give_way(a, la, ta), ib = give_way(b, lb, tb); const f32 l = c / (a.im + b.im + dot(ta, ia) + dot(tb, ib));
    a.x -= n * (l * a.im); turn(a, ia * -l); b.x += n * (l * b.im); turn(b, ib * l);
}

// The angles a joint has now, in the order of its limits. Used to solve and to find out how far the start pose is outside.
struct Angles { f32 v[5]; vec3 axis[5]; int n; };            // v = how far beyond the limit (radians, > 0 = too far); axis = turning b about it by v[i] brings it back
inline void measure(const Joint& j, const Part& a, const Part& b, f32 slack, Angles& out) {
    const PartDef& d = *(const PartDef*)j.def; out.n = 0; auto add = [&](int i, f32 over, vec3 axis) { over -= j.give[i] * slack; if (over > 0) { out.v[out.n] = over; out.axis[out.n++] = axis; } };
    if (d.kind == HINGE) {
        const vec3 ha = rotate(a.q, j.hinge), hb = rotate(b.q, j.hinge), c = cross(hb, ha); const f32 s = length(c), off = std::atan2(s, dot(ha, hb)); if (s > 1e-5f) add(2, off - d.lim[2] * DEG, c / s);
        const vec3 ta = rotate(a.q, j.dir), tb = rotate(b.q, j.dir); const f32 phi = std::atan2(dot(cross(ta, tb), ha), dot(ta, tb)); add(0, d.lim[0] * DEG - phi, ha); add(1, phi - d.lim[1] * DEG, -ha);
    } else if (d.kind == BOX) {
        const vec3 r = turned_by(conj(a.q) * b.q); for (int i = 0; i < 3; i++) { vec3 e; e[i] = 1; if (const f32 lo = d.lim[i * 2] * DEG - r[i]; lo > -.35f) add(i * 2, lo, rotate(a.q, e)); if (const f32 hi = r[i] - d.lim[i * 2 + 1] * DEG; hi > -.35f && out.n < 5) add(i * 2 + 1, hi, rotate(a.q, -e)); }
    } else if (d.kind == CONE) {
        const quat rel = conj(a.q) * b.q; const vec3 u = rotate(rel, j.dir); const vec3 toward[4] = {{0, 0, 1}, {j.side, 0, 0}, {-j.side, 0, 0}, {0, 1, 0}};
        for (int i = 0; i < 4; i++) { const f32 c = dot(u, toward[i]); if (c <= d.lim[i]) continue; const vec3 n = cross(toward[i], u); const f32 s = length(n); if (s > 1e-4f) add(i, std::acos(clampf(d.lim[i], -1.f, 1.f)) - std::acos(std::min(c, 1.f)), rotate(a.q, n / s)); }
        const f32 t = wrap_pi(2 * std::atan2(dot(vec3{rel.x, rel.y, rel.z}, j.dir), rel.w)), over = std::fabs(t) - d.lim[4] * DEG; if (over > 0 && out.n < 5) add(4, over, rotate(a.q, u) * (t > 0 ? -1.f : 1.f));
    }
}
// The usual answer, without any trigonometry: this joint is well inside its limits. rel = turn of the lower part seen from the upper one.
inline void prepare_quick(Joint& j) {
    const PartDef& d = *(const PartDef*)j.def; if (d.kind == HINGE) { const f32 mid = (d.lim[0] + d.lim[1]) * .5f * DEG; j.quick[0] = std::cos(mid); j.quick[1] = std::sin(mid); j.quick[2] = std::cos((d.lim[1] - d.lim[0]) * .5f * DEG); j.quick[3] = std::cos(d.lim[2] * DEG); }
    else if (d.kind == CONE) j.quick[0] = std::tan(d.lim[4] * .5f * DEG);
}
inline bool inside(const Joint& j, const quat& rel) {
    const PartDef& d = *(const PartDef*)j.def; const f32 sg = rel.w < 0 ? -1.f : 1.f;
    if (d.kind == HINGE) { const vec3 t = rotate(rel, j.dir); return dot(rotate(rel, j.hinge), j.hinge) >= j.quick[3] && dot(t, j.dir) * j.quick[0] + dot(cross(j.dir, t), j.hinge) * j.quick[1] >= j.quick[2]; }
    if (d.kind == BOX) { constexpr f32 K = 2.15f / DEG; return rel.w * sg > .8f && rel.x * sg * K > d.lim[0] && rel.x * sg * K < d.lim[1] && rel.y * sg * K > d.lim[2] && rel.y * sg * K < d.lim[3] && rel.z * sg * K > d.lim[4] && rel.z * sg * K < d.lim[5]; }        // 2.15 >= angle / sin(angle / 2) up to 74 degrees
    const vec3 u = rotate(rel, j.dir); return u.z <= d.lim[0] && u.x * j.side <= d.lim[1] && -u.x * j.side <= d.lim[2] && u.y <= d.lim[3] && std::fabs(rel.x * j.dir.x + rel.y * j.dir.y + rel.z * j.dir.z) <= j.quick[0] * std::fabs(rel.w);
}
inline void closest(vec3 p1, vec3 q1, vec3 p2, vec3 q2, f32& s, f32& t) {       // nearest points of two segments
    const vec3 d1 = q1 - p1, d2 = q2 - p2, r = p1 - p2; const f32 a = std::max(length2(d1), 1e-9f), e = std::max(length2(d2), 1e-9f), f = dot(d2, r), c = dot(d1, r), b = dot(d1, d2), den = a * e - b * b;
    s = den > 1e-9f ? sat((b * f - c * e) / den) : .5f; t = (b * s + f) / e; if (t < 0) { t = 0; s = sat(-c / a); } else if (t > 1) { t = 1; s = sat((b - c) / a); }
}
inline bool resting_height(const Ragdoll& r, f32 low) { const f32 up = (r.parts[0].x.y + r.parts[1].x.y) * .5f - low; return up < (r.parts.size() == 15 ? .52f : .30f) * r.size || r.age > 4; }        // not standing or kneeling upright any more
} // namespace

vec3 Ragdoll::center() const { return parts.size() < 2 ? vec3{} : lerp(parts[0].x, parts[1].x, .55f); }

void ragdoll_start(Ragdoll& r, const Skeleton& s, const std::vector<mat4>& model, const mat4& world, vec3 velocity, vec3 hit, vec3 impulse) {
    const f32 girth = std::isfinite(r.girth) ? clampf(r.girth, .5f, 2.f) : 1.f; r = Ragdoll{}; r.girth = girth;
    Rig rig; if (model.size() != s.bones.size() || !pick_rig(s, rig)) { static std::atomic<bool> told{false}; if (!told.exchange(true)) LOGW("ragdoll: skeleton \"%s\" has no joints for it, a clip has to do", s.name.c_str()); return; }
    const f32 size = length(world.col3(0)); if (!(size > .01f && size < 100.f)) return;
    if (!finite3(velocity)) velocity = {};
    std::vector<vec3> at(s.bones.size()); std::vector<quat> rot(s.bones.size()); const mat4 even = mat_scale({1 / size, 1 / size, 1 / size});
    for (size_t i = 0; i < at.size(); i++) { const mat4 m = world * model[i]; at[i] = m.pos(); if (!finite3(at[i])) return; rot[i] = quat_from_mat(m * even); }
    r.size = size; const f32 g = girth * size; const int T = (int)rig.trunk.size(), L = (int)rig.limbs.size(), count = T + 2 * L;
    auto bone = [&](const char* n, const char* e = "") { return s.find_bone(std::string(n) + e); };
    auto turned = [&](i32 b) { return normalize(rot[b] * conj(quat_from_mat(s.bind_model[b]))); };       // how far the bone is turned from the bind pose
    const vec3 stand{world.pos().x, at[bone("pelvis")].y, world.pos().z};      // hip height above the place where he stood: that spot is free, whatever the pose does. See the first step
    auto ball = [&](int part, vec3 p, f32 radius) { Ball b{}; b.part = (u8)part; b.at = p; b.r = radius * g; b.good = stand; r.balls.push_back(b); };      // world positions for now
    const vec3 hip_l = at[bone("thigh_l")], hip_r = at[bone("thigh_r")], arm_l = at[bone("upperarm_l")], arm_r = at[bone("upperarm_r")], waist = at[bone("spine_02")], neck = at[bone("neck")], hips = (hip_l + hip_r) * .5f, chest = lerp(waist, neck, rig.dog ? .45f : .58f);
    r.parts.resize((size_t)count); r.nodes.resize((size_t)count); std::vector<vec3> joint_at((size_t)count);
    for (int i = 0; i < count; i++) {
        const int k = i < T ? i : (i - T) % L; const PartDef& d = i < T ? rig.trunk[k] : rig.limbs[k]; const char* e = i < T ? "" : i < T + L ? "_l" : "_r"; const i32 b = bone(d.bone, e); Part& p = r.parts[i];
        const vec3 along = rotate(rot[b], {0, 0, -1}); joint_at[i] = i == 1 ? waist : i == 2 ? neck : at[b]; p.q = turned(b); p.r = d.radius * g; f32 round = 1;
        if (i == 0) { p.a = rig.dog ? hips : lerp(hips, hip_l, .85f); p.b = rig.dog ? lerp(hips, waist, .6f) : lerp(hips, hip_r, .85f); }
        else if (i == 1) { const vec3 x = rig.dog ? normalize(neck - waist) * (.075f * size) : rotate(p.q, {.07f * size, 0, 0}); p.a = chest - x; p.b = chest + x; round = 1.5f; }
        else { p.a = i == 2 && rig.dog ? neck : at[b]; p.b = (d.tip ? at[bone(d.tip, e)] : at[b]) + (d.out > 0 ? along * (d.out * size) : vec3{}); }
        p.x = (p.a + p.b) * .5f; const f32 len = std::max(length(p.b - p.a), .06f * size); vec3 axis = p.b - p.a; axis = length2(axis) > 1e-8f ? normalize(axis) : along;
        // Thin limbs get somewhat more inertia than they have: it calms the joints and nobody sees it.
        const f32 across = d.mass * (len * len / 12 + p.r * p.r * .5f) * 1.35f * round, around = std::max(d.mass * p.r * p.r * .9f, across * .22f); p.im = 1 / d.mass; p.it = 1 / across; p.ia = 1 / around;
        const quat back = conj(p.q); p.axis = rotate(back, axis); p.a = rotate(back, p.a - p.x); p.b = rotate(back, p.b - p.x); p.v = velocity; p.w = {}; r.nodes[i] = {b, p.x, p.x, p.r, p.im};
    }
    for (int i = 1; i < count; i++) {
        const int k = i < T ? i : (i - T) % L; const PartDef& d = i < T ? rig.trunk[k] : rig.limbs[k]; const int up = d.up >= 0 ? d.up : i - 1; const Part &a = r.parts[up], &b = r.parts[i]; Joint j{}; j.up = (u8)up; j.down = (u8)i; j.def = &d; j.side = i < T + L ? -1.f : 1.f;
        const vec3 p = joint_at[i]; j.ra = rotate(conj(a.q), p - a.x); j.rb = rotate(conj(b.q), p - b.x); j.keep = conj(a.q) * b.q; const vec3 u = normalize(rotate(conj(b.q), b.x + rotate(b.q, b.b) - p));
        const char* e = i < T ? "" : i < T + L ? "_l" : "_r"; const i32 bi = bone(d.bone, e); vec3 lies = rotate(quat_from_mat(s.bind_model[bi]), {0, 0, -1}); (void)u;       // direction of the bone in the bind pose
        if (d.kind == HINGE) { j.hinge = normalize(cross(lies, d.flex)); j.dir = normalize(cross(j.hinge, cross(lies, j.hinge))); } else j.dir = lies;
        Angles now; measure(j, a, b, 0, now); for (f32& g0 : j.give) g0 = 0;
        // A start pose beyond a limit is allowed for a moment. measure() does not say which limit it was, so ask again with each one alone.
        if (now.n) for (int q = 0; q < 6; q++) { Joint t = j; for (int z = 0; z < 6; z++) t.give[z] = z == q ? 0.f : 1e3f; Angles one; measure(t, a, b, 1, one); if (one.n) j.give[q] = one.v[0] + .01f; }
        prepare_quick(j); r.joints.push_back(j); r.links.push_back({(u16)up, (u16)i, dist(a.x, b.x), 1});
    }
    // Contact balls
    if (rig.dog) { ball(0, hip_l, .058f); ball(0, hip_r, .058f); ball(0, lerp(hips, waist, .45f), .080f); ball(1, lerp(waist, neck, .25f), .098f); ball(1, chest, .112f); ball(1, lerp(waist, neck, .75f), .098f); ball(2, lerp(neck, at[bone("head")], .55f), .060f); const vec3 h = at[bone("head")], f = rotate(rot[bone("head")], {0, 0, -1}) * size; ball(3, h + f * .04f, .064f); ball(3, h + f * .17f, .032f); ball(4, lerp(at[bone("tail_01")], at[bone("tail_03")], .5f), .020f); ball(4, at[bone("tail_03")], .018f); ball(5, lerp(at[bone("tail_03")], at[bone("tail_05")], .6f), .017f); ball(5, at[bone("tail_05")] + rotate(rot[bone("tail_05")], {0, 0, -.06f * size}), .015f); }
    else { const vec3 up = rotate(r.parts[1].q, {0, size, 0}); ball(0, hip_l, .088f); ball(0, hip_r, .088f); ball(0, lerp(hips, waist, .6f), .108f); ball(1, chest, .125f); ball(1, lerp(chest, arm_l, .92f), .064f); ball(1, lerp(chest, arm_r, .92f), .064f); ball(1, neck - up * .02f, .066f); ball(2, r.parts[2].x + rotate(r.parts[2].q, r.parts[2].b), .096f); }
    for (int side = 0; side < 2; side++) {
        for (const BallDef& b : rig.dog ? std::span<const BallDef>(DOG_BALLS) : std::span<const BallDef>(HUMAN_BALLS)) { const int i = T + side * L + b.limb; const Part& p = r.parts[i]; ball(i, p.x + rotate(p.q, lerp(p.a, p.b, b.at)), b.r); }
        if (!rig.dog) { const int i = T + side * L + 5; const Part& p = r.parts[i]; ball(i, p.x + rotate(p.q, p.a) + rotate(p.q, {0, -.055f * size, .03f * size}), .044f); }       // heel
    }
    for (Ball& b : r.balls) { const Part& p = r.parts[b.part]; b.at = rotate(conj(p.q), b.at - p.x); }
    // Parts that must not pass through each other
    auto keep = [&](int a, int b) { const Part &p = r.parts[a], &q = r.parts[b]; const vec3 p1 = p.x + rotate(p.q, p.a), q1 = p.x + rotate(p.q, p.b), p2 = q.x + rotate(q.q, q.a), q2 = q.x + rotate(q.q, q.b); f32 k, t; closest(p1, q1, p2, q2, k, t); r.pairs.push_back({(u8)a, (u8)b, std::min((p.r + q.r) * .96f, dist(lerp(p1, q1, k), lerp(p2, q2, t)))}); };
    const int l = T, m = T + L; for (int i = 1; i < 3; i++) for (int side : {l, m}) { keep(side + i, 1); if (!rig.dog) keep(side + i, 0); } for (int i = 1; i < 6; i++) keep(l + i, m + i); keep(l + 3, m + 4); keep(l + 4, m + 3); if (!rig.dog) { keep(l + 1, m + 2); keep(l + 2, m + 1); } else { for (int side : {l, m}) for (int i = 4; i < 6; i++) keep(side + i, 0); keep(3, 1); }

    // Every bone rides on the part it hangs on. The bones between two parts share the bend.
    r.riders.resize(s.bones.size()); std::vector<int> part(s.bones.size(), 0);
    for (size_t i = 0; i < part.size(); i++) {
        const std::string& n = s.bones[i].name; int k = s.bones[i].parent >= 0 ? part[(size_t)s.bones[i].parent] : 0, other = -1; f32 mix = 0; for (int q = 0; q < count; q++) if (r.nodes[q].bone == (i32)i) k = q;
        if (n == "spine_01") { k = 0; other = 1; mix = .3f; } else if (n == "spine_02") { k = 0; other = 1; mix = .62f; } else if (n == "neck" && !rig.dog) { k = 1; other = 2; mix = .5f; } else if (n.starts_with("clavicle") || n.starts_with("scapula")) k = 1;
        auto on = [&](int q, vec3& p, quat& o) { const Part& t = r.parts[q]; p = rotate(conj(t.q), at[i] - t.x); o = conj(t.q) * rot[i]; };
        Ragdoll::Rider& d = r.riders[i]; d.a = d.b = (u8)k; d.mix = mix; on(k, d.pa, d.qa); if (other >= 0) { d.b = (u8)other; on(other, d.pb, d.qb); } part[i] = n.starts_with("spine") || n == "neck" ? (rig.dog && n == "neck" ? 2 : 1) : k;
    }
    r.active = true; ragdoll_push(r, hit, impulse, .24f + .0022f * std::min(length(impulse), 400.f));
}

void ragdoll_motion(Ragdoll& r, const Skeleton& s, const std::vector<mat4>& before, const mat4& world, f32 dt) {
    if (!r.active || before.size() != s.bones.size() || r.riders.size() != s.bones.size() || !(dt > 1e-4f)) return;
    const mat4 even = mat_scale(vec3{1, 1, 1} / r.size);
    for (size_t i = 0; i < r.parts.size(); i++) {
        Part& p = r.parts[i]; const i32 b = r.nodes[i].bone; const Ragdoll::Rider& d = r.riders[(size_t)b]; const mat4 m = world * before[(size_t)b]; const quat q = quat_from_mat(m * even) * conj(d.qa); const vec3 x = m.pos() - rotate(q, d.pa);
        vec3 v = (p.x - x) / dt, w = turned_by(p.q * conj(q)) / dt; if (!finite3(v) || !finite3(w) || d.a != i) continue;
        if (const f32 l = length(v); l > 10) v *= 10 / l;
        if (const f32 l = length(w); l > 12) w *= 12 / l;
        p.v += v; p.w += w;
    }
}

void ragdoll_push(Ragdoll& r, vec3 at, vec3 j, f32 reach) {
    if (!r.active || !finite3(at) || !finite3(j) || !(length2(j) > 0) || !(reach > 0)) return;
    f32 far[MAX_PARTS], near = 1e30f, sum = 0, all = 0; vec3 lever[MAX_PARTS]; const size_t n = std::min<size_t>(r.parts.size(), MAX_PARTS);
    for (size_t i = 0; i < n; i++) { const Part& p = r.parts[i]; const vec3 a = p.x + rotate(p.q, p.a), ab = rotate(p.q, p.b - p.a), c = a + ab * sat(dot(at - a, ab) / std::max(length2(ab), 1e-8f)); far[i] = std::max(0.f, dist(at, c) - p.r); near = std::min(near, far[i]); lever[i] = c + (at - c) * std::min(1.f, p.r / std::max(dist(at, c), 1e-4f)) - p.x; }
    auto share = [&](size_t i) { const f32 d = (far[i] - near) / reach; return std::exp(-d * d) / r.parts[i].im; }; for (size_t i = 0; i < n; i++) { sum += share(i); all += 1 / r.parts[i].im; }
    vec3 left;                                              // what a small part cannot take goes into the whole body
    for (size_t i = 0; i < n; i++) { Part& p = r.parts[i]; vec3 dv = j * (share(i) / sum * p.im); if (const f32 l = length(dv); l > 7.f) { const vec3 cut = dv * (7.f / l); left += (dv - cut) / p.im; dv = cut; } p.v += dv; Live o; o.aw = rotate(p.q, p.axis); vec3 dw = give_way(p, o, cross(lever[i], dv / p.im)) * .6f; if (const f32 l = length(dw); l > 9.f) dw *= 9.f / l; p.w += dw; }
    for (size_t i = 0; i < n; i++) r.parts[i].v += left / all;
    r.asleep = false; r.still = 0;
}

// A point in the space of a box: l = place relative to its middle, h = half size.
static void local(const Wall& q, vec3 p, f32* l, f32* h) { to_box(q.c, q.s, p.x - q.cx, p.z - q.cz, l[0], l[2]); l[1] = p.y - (q.y0 + q.y1) * .5f; h[0] = q.h[0]; h[1] = (q.y1 - q.y0) * .5f; h[2] = q.h[1]; }
// Does a bone go through this box?
static bool pierced(const Ragdoll& r, const Wall& q) {
    auto crosses = [&](vec3 a, vec3 b) { f32 l[3], h[3], d[3], n[3], t; local(q, a, l, h); if (point_box<3>(l, h, n) < 0) return true; const vec3 e = b - a; to_box(q.c, q.s, e.x, e.z, d[0], d[2]); d[1] = e.y; return sweep_point_box<3>(l, d, h, 0, 1, t, n); };
    for (const Part& p : r.parts) if (crosses(p.x + rotate(p.q, p.a), p.x + rotate(p.q, p.b))) return true;
    for (const Joint& j : r.joints) { const Part &a = r.parts[j.up], &b = r.parts[j.down]; if (crosses(a.x, a.x + rotate(a.q, j.ra)) || crosses(b.x, b.x + rotate(b.q, j.rb))) return true; }
    return false;
}
// Did the door or the cart that a sleeping body leans on go away?
static bool let_down(const Ragdoll& r, const CollisionWorld& w) {
    for (int k = 0; k < r.nears; k++) if (const Ragdoll::Near& o = r.near[k]; o.leans) {
        bool there = false; for (const Obb& d : w.dynamics) if (d.user == o.user && dist(d.center, o.at) < .02f && std::fabs(wrap_pi(d.yaw - o.yaw)) < .02f) { there = true; break; }
        if (!there) return true;
    }
    return false;
}

void ragdoll_step(Ragdoll& r, const CollisionWorld& w, f32 dt) {
    if (!r.active || !(dt > 0)) return;
    dt = std::min(dt, .1f); const bool first = r.age <= 0; r.age += dt; if (r.asleep) { if (!r.nears || !let_down(r, w)) return; r.asleep = false; r.still = 0; r.busy = 9; }          // busy: with its full weight again
    const size_t n = std::min<size_t>(r.parts.size(), MAX_PARTS); static thread_local std::vector<Wall> walls; Part start[MAX_PARTS]; aabb box, reach[MAX_PARTS];
    for (size_t i = 0; i < n; i++) start[i] = r.parts[i];
    for (const Ball& b : r.balls) { const Part& p = r.parts[b.part]; const vec3 c = p.x + rotate(p.q, b.at), e{b.r + .06f, b.r + .06f, b.r + .06f}; aabb& q = reach[b.part]; q.add(c - e); q.add(c + e); q.add(c + p.v * dt - e); q.add(c + p.v * dt + e); q.add(b.good); }
    for (size_t i = 0; i < n; i++) { box.add(reach[i].lo); box.add(reach[i].hi); }
    gather_walls(w, box, COL_BLOCKS_MOVE, 0, true, walls); if (walls.size() > 64) walls.resize(64);       // carts and closed doors count as well
    u64 mask[MAX_PARTS] = {}; for (size_t k = 0; k < walls.size(); k++) { const Wall& q = walls[k]; const f32 ex = q.h[0] * std::fabs(q.c) + q.h[1] * std::fabs(q.s), ez = q.h[0] * std::fabs(q.s) + q.h[1] * std::fabs(q.c); for (size_t i = 0; i < n; i++) if (reach[i].hi.x > q.cx - ex && reach[i].lo.x < q.cx + ex && reach[i].hi.z > q.cz - ez && reach[i].lo.z < q.cz + ez && reach[i].hi.y > q.y0 && reach[i].lo.y < q.y1) mask[i] |= 1ull << k; }
    // A door that falls shut on somebody who lies in the opening would tear him apart. So a moving box that turns up in the middle of a body is not felt until the body is out of it; one that was there before is as solid as a wall.
    Ragdoll::Near was[8]; const int had = r.nears; std::copy(r.near, r.near + had, was); r.nears = 0; u8 which[8]; u64 unfelt = 0;
    for (size_t k = 0; k < walls.size() && r.nears < 8; k++) if (const Wall& q = walls[k]; q.moving) {
        const Ragdoll::Near* old = std::find_if(was, was + had, [&](const Ragdoll::Near& o) { return o.user == q.user; }); const bool through = !first && (old == was + had || old->through) && pierced(r, q); const Obb& o = w.box(q.index);
        which[r.nears] = (u8)k; r.near[r.nears++] = {q.user, o.center, o.yaw, through, false}; if (through) unfelt |= 1ull << k;
    }
    for (size_t i = 0; i < n; i++) mask[i] &= ~unfelt;
    // A clip knows nothing about walls, so at the start an arm or half of the body may be inside or behind one. Where did it go in? Follow the body from the place where he stood through the hips and the joints to each ball: it was fine up to the last stretch that is free.
    if (first) for (Ball& b : r.balls) {
        auto free = [&](vec3 a, vec3 to) { for (const Wall& q : walls) { f32 l[3], h[3], d[3], nn[3], t; local(q, a, l, h); const vec3 e = to - a; to_box(q.c, q.s, e.x, e.z, d[0], d[2]); d[1] = e.y; if (point_box<3>(l, h, nn) > 0 && sweep_point_box<3>(l, d, h, 0, 1, t, nn)) return false; } return true; };
        vec3 way[10]; int k = 0; const Part& own = r.parts[b.part]; way[k++] = own.x + rotate(own.q, b.at); for (int i = b.part; i > 0 && k < 8; i = r.joints[(size_t)i - 1].up) { const Joint& j = r.joints[(size_t)i - 1]; way[k++] = r.parts[j.up].x + rotate(r.parts[j.up].q, j.ra); }
        way[k++] = r.parts[0].x; while (k > 0 && free(b.good, way[k - 1])) b.good = way[--k];
    }
    // Did a ball get to the far side of something since it was last in the open? Then it goes back through the face where it went in.
    for (Ball& b : r.balls) {
        const Part& p = r.parts[b.part]; const vec3 c = p.x + rotate(p.q, b.at); b.behind = false; f32 first = 1; bool free = true;
        for (u64 m = mask[b.part]; m; m &= m - 1) {
            const Wall& q = walls[(size_t)__builtin_ctzll(m)]; if (q.moving && (q.flags & COL_PUSHABLE)) continue;       // a cart may roll over the place
            f32 l[3], h[3], e[3], nn[3], t; const vec3 d = c - b.good; local(q, c, l, h); if (point_box<3>(l, h, nn) < 0) free = false;
            local(q, b.good, l, h); to_box(q.c, q.s, d.x, d.z, e[0], e[2]); e[1] = d.y; if (point_box<3>(l, h, nn) <= 0) continue;
            if (sweep_point_box<3>(l, e, h, 0, first, t, nn) && t < first) { first = t; vec3 v; from_box(q.c, q.s, nn[0], nn[2], v.x, v.z); v.y = nn[1]; b.n = v; b.d = dot(b.good + d * t, v); b.behind = true; }
        }
        if (free && !b.behind) b.good = c;
    }
    // Once the body is down and everything moves slowly, weight and speed fade together: it eases to a stop instead of creeping on.
    f32 low = 1e30f; for (const Ball& b : r.balls) low = std::min(low, r.parts[b.part].x.y + rotate(r.parts[b.part].q, b.at).y - b.r);
    const bool down = resting_height(r, low); const f32 ease = down && r.age > .6f ? 1 - sat((r.busy - .12f) / .4f) : 0, weight = GRAVITY * (1 - .92f * ease);
    const int steps = std::clamp((int)std::ceil(dt * RATE - .01f), 1, 30); const f32 h = dt / (f32)steps; Live live[MAX_PARTS]; struct Touch { u8 part; vec3 r, n, turn; f32 w; }; Touch touch[96]; struct Stop { u8 a, b; vec3 n, ra, rb; bool angle; }; Stop stop[96]; int resting = 0;
    for (int st = 0; st < steps; st++) {
        const f32 age = r.age - dt + h * (f32)(st + 1), slack = 1 - sat((age - .1f) / .6f), stiff = 1 + 1.5f * sat((age - .8f) * 1.2f); int touches = 0, stops = 0; f32 budget[MAX_PARTS]; std::fill(budget, budget + n, PUSH_OUT * h);       // how far each part may still be moved out of something in this step
        for (size_t i = 0; i < n; i++) {
            Part& p = r.parts[i]; Live& l = live[i]; l.px = p.x; l.pq = p.q; l.aw = rotate(p.q, p.axis); p.v.y -= weight * h; if (const f32 v = length2(p.v); v > TOP_SPEED * TOP_SPEED) p.v *= TOP_SPEED / std::sqrt(v);
            if (const f32 v = length2(p.w); v > TOP_SPIN * TOP_SPIN) p.w *= TOP_SPIN / std::sqrt(v);
            p.x += p.v * h; turn(p, p.w * h);
        }
        for (const Joint& j : r.joints) {                   // muscles, then limits
            Part &a = r.parts[j.up], &b = r.parts[j.down]; const Live &la = live[j.up], &lb = live[j.down]; const PartDef& d = *(const PartDef*)j.def;
            // Dry friction stops small motions completely; big ones hardly notice it.
            // A dog shot in full gallop is bent double with its legs under the belly. It goes slack: the held pose of back and legs drifts to the one of standing, so in the end it lies there stretched out.
            const bool loose = &d == &DOG_TRUNK[1] || (&d >= DOG_LIMBS && &d < DOG_LIMBS + std::size(DOG_LIMBS)); const f32 k = std::max(1 - age / d.hold_s, loose ? .45f * sat((1.3f - age) * 4) : 0.f);
            vec3 pull; if (k > .05f) pull = turned_by(a.q * (loose ? nlerp(j.keep, quat{}, .9f * smooth01(age / .5f)) : j.keep) * conj(b.q));
            hold_joint(a, la, b, lb, pull, k > .05f ? 1 / (d.hold * k * k * h * h) : 0, small_turn(a.q, la.pq) - small_turn(b.q, lb.pq), d.dry * stiff * h * h);
            if (inside(j, conj(a.q) * b.q)) continue;
            Angles o; measure(j, a, b, slack, o); for (int i = 0; i < o.n; i++) { bend(a, la, b, lb, o.axis[i] * o.v[i]); if (stops < 96) stop[stops++] = {j.up, j.down, o.axis[i], {}, {}, true}; }
        }
        for (const Ragdoll::Pair& q : r.pairs) {
            Part &a = r.parts[q.a], &b = r.parts[q.b]; if (const f32 far = q.min + length(a.a) + length(b.a); length2(a.x - b.x) > far * far) continue;
            const vec3 p1 = a.x + rotate(a.q, a.a), q1 = a.x + rotate(a.q, a.b), p2 = b.x + rotate(b.q, b.a), q2 = b.x + rotate(b.q, b.b); f32 s, t; closest(p1, q1, p2, q2, s, t); const vec3 c1 = lerp(p1, q1, s), c2 = lerp(p2, q2, t), d = c2 - c1; const f32 l2 = length2(d);
            if (l2 < q.min * q.min && l2 > 1e-10f) { const f32 l = std::sqrt(l2); shift(a, live[q.a], c1 - a.x, b, live[q.b], c2 - b.x, d / l, std::min(q.min - l, PUSH_OUT * h * 2)); if (stops < 96) stop[stops++] = {q.a, q.b, d / l, c1 - a.x, c2 - b.x, false}; }
        }
        for (int pass = 0; pass < 6; pass++) {              // one pass does, except when a hard landing pulls joints apart
            if (pass) { f32 gap = 0; for (const Joint& j : r.joints) { const Part &a = r.parts[j.up], &b = r.parts[j.down]; gap = std::max(gap, length2(a.x + rotate(a.q, j.ra) - b.x - rotate(b.q, j.rb))); } if (gap < .008f * .008f) break; }
            for (const Joint& j : r.joints) { Part &a = r.parts[j.up], &b = r.parts[j.down]; const vec3 ra = rotate(a.q, j.ra), rb = rotate(b.q, j.rb), e = a.x + ra - b.x - rb; const f32 c = length(e); if (c > 1e-6f) shift(a, live[j.up], ra, b, live[j.down], rb, e / c, c); }
            for (const Ball& b : r.balls) {
                Part& p = r.parts[b.part]; Live& l = live[b.part]; if (!mask[b.part]) continue;
                auto press = [&](vec3 c, vec3 nrm, f32 deep) {
                    const vec3 rel = c - nrm * b.r - p.x, was = l.px + rotate(l.pq, b.at), tn = cross(rel, nrm), in = give_way(p, l, tn); const f32 inv = p.im + dot(tn, in), closing = std::max(0.f, dot(was - c, nrm)), own = std::min(deep, closing + 1e-4f), f = own / inv;
                    const vec3 spot = rotate(conj(p.q), rel); p.x += nrm * (f * p.im); turn(p, in * f);
                    if (deep > own) { f32& may = budget[b.part]; const f32 d = std::min(deep - own, may); may -= d; const vec3 out = nrm * d; p.x += out; l.px += out; }        // undoing the motion of this step changes speed; freeing something that was stuck does not
                    vec3 slip = p.x + rotate(p.q, spot) - l.px - rotate(l.pq, spot); slip -= nrm * dot(slip, nrm);
                    if (const f32 sl = length(slip); sl > 1e-7f) { const vec3 t = slip / sl, tt = cross(rel, t), it = give_way(p, l, tt); const f32 g = std::min(sl / (p.im + dot(tt, it)), GRIP * f); p.x -= t * (g * p.im); turn(p, it * -g); }
                    if (touches < 96) touch[touches++] = {b.part, rel, nrm, in, inv};
                };
                vec3 c = p.x + rotate(p.q, b.at); if (b.behind) { const f32 deep = b.d + b.r - dot(c, b.n); if (deep > 0) press(c, b.n, deep); continue; }
                for (u64 m = mask[b.part]; m; m &= m - 1) {
                    const Wall& o = walls[(size_t)__builtin_ctzll(m)]; if (c.y - b.r >= o.y1 || c.y + b.r <= o.y0) continue;
                    f32 q[3], half[3], e[3]; local(o, c, q, half); if (std::fabs(q[0]) >= half[0] + b.r || std::fabs(q[2]) >= half[2] + b.r) continue;
                    const f32 deep = b.r - point_box<3>(q, half, e); if (deep <= 0) continue;
                    vec3 nrm; from_box(o.c, o.s, e[0], e[2], nrm.x, nrm.z); nrm.y = e[1]; press(c, nrm, deep); c = p.x + rotate(p.q, b.at);
                }
            }
        }
        // Speeds follow from the positions. Nothing bounces: a touching point may not leave faster than it came.
        for (size_t i = 0; i < n; i++) { Part& p = r.parts[i]; const Live& l = live[i]; p.v = (p.x - l.px) / h; p.w = small_turn(p.q, l.pq) / h; }
        for (int i = 0; i < touches; i++) { const Touch& t = touch[i]; Part& p = r.parts[t.part]; const f32 out = dot(p.v + cross(p.w, t.r), t.n); if (out > 0) { const f32 f = out / t.w; p.v -= t.n * (f * p.im); p.w -= t.turn * f; } }
        // The same for joints at their limit and limbs that lie against each other: they stop, they do not spring back.
        for (int i = 0; i < stops; i++) {
            const Stop& t = stop[i]; Part &a = r.parts[t.a], &b = r.parts[t.b]; const Live &la = live[t.a], &lb = live[t.b];
            if (t.angle) { const f32 out = dot(b.w - a.w, t.n); if (out > 0) { const vec3 ia = give_way(a, la, t.n), ib = give_way(b, lb, t.n); const f32 f = out / (dot(t.n, ia) + dot(t.n, ib)); a.w += ia * f; b.w -= ib * f; } }
            else { const f32 out = dot(b.v + cross(b.w, t.rb) - a.v - cross(a.w, t.ra), t.n); if (out > 0) { const vec3 ta = cross(t.ra, t.n), tb = cross(t.rb, t.n), ia = give_way(a, la, ta), ib = give_way(b, lb, tb); const f32 f = out / (a.im + b.im + dot(ta, ia) + dot(tb, ib)); a.v += t.n * (f * a.im); a.w += ia * f; b.v -= t.n * (f * b.im); b.w -= ib * f; } }
        }
        const f32 lying = touches > 3 ? 1.f + sat((age - .7f) * 1.2f) : 1.f;
        for (const Joint& j : r.joints) {                   // drag in the joint. Measured with the inertia about the very axis they turn, so it can only take speed away
            Part &a = r.parts[j.up], &b = r.parts[j.down]; const PartDef& d = *(const PartDef*)j.def; const vec3 dw = b.w - a.w; const f32 l = length(dw); if (l < 1e-5f) continue;
            const vec3 e = dw / l, ia = give_way(a, live[j.up], e), ib = give_way(b, live[j.down], e); const f32 inv = dot(e, ia) + dot(e, ib), x = d.drag * lying * inv * h, f = l * x / ((1 + x) * inv); a.w += ia * f; b.w -= ib * f;
        }
        const f32 calm = std::exp(-(.1f + (touches > 3 ? .6f + 1.5f * sat(age - 1.2f) : 0.f) + 16 * ease) * h); for (size_t i = 0; i < n; i++) { r.parts[i].v *= calm; r.parts[i].w *= calm; }
        resting = touches;
    }
    bool sane = true; for (size_t i = 0; i < n; i++) { const Part& p = r.parts[i]; if (!finite3(p.x) || !finite3(p.v) || !finite3(p.w) || !std::isfinite(p.q.x + p.q.y + p.q.z + p.q.w) || dist(p.x, start[i].x) > 3) sane = false; }
    if (!sane) { for (size_t i = 0; i < n; i++) { r.parts[i] = start[i]; r.parts[i].v = r.parts[i].w = {}; } r.asleep = true; return; }
    f32 quick = 0; for (size_t i = 0; i < n; i++) { const Part &p = r.parts[i], &q = start[i]; for (const vec3& e : {p.a, p.b}) quick = std::max(quick, length2(p.x + rotate(p.q, e) - q.x - rotate(q.q, e))); }
    r.busy = std::max(std::sqrt(quick) / dt, r.busy * std::exp(-dt * 9));      // the fastest end of any part, remembered for a tenth of a second
    // At rest = no end of any part has left its place for a moment. The older the fall, the less it takes.
    bool still = resting > 0; const f32 near = .006f + .008f * sat((r.age - 1.8f) * .6f) + .02f * sat((r.age - 3.5f) * .5f);
    for (size_t i = 0; i < n; i++) { Part& p = r.parts[i]; p.q = normalize(p.q); r.nodes[i].prev = start[i].x; r.nodes[i].p = p.x; still = still && length2(p.x + rotate(p.q, p.a) - p.mark_a) < near * near && length2(p.x + rotate(p.q, p.b) - p.mark_b) < near * near; }
    r.still = still ? r.still + dt : 0; if (!still) for (size_t i = 0; i < n; i++) { Part& p = r.parts[i]; p.mark_a = p.x + rotate(p.q, p.a); p.mark_b = p.x + rotate(p.q, p.b); }
    if (r.still > .22f && r.age > .5f) {
        r.asleep = true; for (Part& p : r.parts) p.v = p.w = {}; for (auto& q : r.nodes) q.prev = q.p;
        for (int k = 0; k < r.nears; k++) for (const Ball& b : r.balls) { const Part& p = r.parts[b.part]; f32 l[3], h[3], e[3]; local(walls[which[k]], p.x + rotate(p.q, b.at), l, h); if (!r.near[k].through && point_box<3>(l, h, e) < b.r + .02f) r.near[k].leans = true; }
    }
}

void ragdoll_pose(const Ragdoll& r, const Skeleton& s, const mat4& world, std::vector<mat4>& model) {
    if (!r.active || r.riders.size() != s.bones.size()) return;
    model.resize(s.bones.size()); const mat4 back = inverse_affine(world); const vec3 scale{r.size, r.size, r.size};
    // Every part hangs exactly on the one before it, from the hips outwards. The solver leaves half a millimeter between them, but a tail that whips around may be 10 cm off for one frame.
    vec3 slip[MAX_PARTS]; slip[0] = {}; for (const Joint& j : r.joints) { const Part &a = r.parts[j.up], &b = r.parts[j.down]; slip[j.down] = slip[j.up] + a.x + rotate(a.q, j.ra) - b.x - rotate(b.q, j.rb); }
    for (size_t i = 0; i < model.size(); i++) {
        const Ragdoll::Rider& d = r.riders[i]; const Part& a = r.parts[d.a]; vec3 p = a.x + slip[d.a] + rotate(a.q, d.pa); quat q = a.q * d.qa;
        if (d.mix > 0) { const Part& b = r.parts[d.b]; p = lerp(p, b.x + slip[d.b] + rotate(b.q, d.pb), d.mix); q = nlerp(q, b.q * d.qb, d.mix); }
        model[i] = back * mat_trs(p, normalize(q), scale);
    }
}
} // namespace bf
