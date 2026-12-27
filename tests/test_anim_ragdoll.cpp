// Ragdolls: they start exactly in the pose the body had, survive anything in any place, come to rest quickly and stay out of walls. With a folder as argument it also draws film strips.
#include "anim/anim.h"
#include "phys/phys.h"
#include "asset/assets.h"
#include "test_phys_canvas.h"
#include <ctime>
#include <limits>
using namespace bf;
static int g_fail = 0; static bool g_tell = false;
#define CHECK(x, ...) do { if (!(x)) { if (g_fail++ < 40) { std::printf("FAIL %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
static bool fine(vec3 v) { return std::isfinite(length2(v)); }
static f32 angle(quat a, quat b) { const quat d = conj(a) * b; return 2 * std::atan2(std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z), std::fabs(d.w)); }
static vec3 point(Rng& r, f32 s) { return {r.range(-s, s), r.range(-s, s), r.range(-s, s)}; }
static Obb box(vec3 c, vec3 h, f32 yaw = 0, u32 flags = COL_BLOCKS_MOVE | COL_BLOCKS_BULLETS) { Obb o; o.center = c; o.half = h; o.yaw = yaw; o.flags = flags; return o; }
static bool usable(const Skeleton& s, i32 c) { return c >= 0 && !(s.clips[c].flags & CLIP_ADDITIVE); }

// How deep the thickest sphere at this joint is inside a solid box, 0 when it is free.
static f32 depth(const CollisionWorld& w, vec3 p) {
    f32 deep = 0; for (const Obb& b : w.statics) { if (!(b.flags & COL_BLOCKS_MOVE)) continue; const f32 c = std::cos(b.yaw), s = std::sin(b.yaw); const vec3 d = p - b.center; const f32 x = b.half.x - std::fabs(d.x * c - d.z * s), y = b.half.y - std::fabs(d.y), z = b.half.z - std::fabs(d.x * s + d.z * c); if (x > 0 && y > 0 && z > 0) deep = std::max(deep, std::min({x, y, z})); } return deep;
}
static void starts(const Skeleton& s) {
    Pose p; std::vector<mat4> m, out; Rng r(5); f32 far = 0, turned = 0; for (int i = 0; i < 400; i++) {
        i32 c = r.irange(0, (int)s.clips.size() - 1); if (!usable(s, c)) continue;
        pose_sample(s, c, r.range(0, 2), p); pose_to_model(s, p, m); const mat4 w = mat_trs(point(r, 20), quat_yaw(r.range(-PI, PI)) * quat_axis({1, 0, 0}, i % 5 ? 0 : r.range(-1, 1)), vec3{1, 1, 1} * r.range(.8f, 1.3f)); Ragdoll d; ragdoll_start(d, s, m, w, {}, w.pos(), {}); CHECK(d.active, "%s does not start", s.clips[c].name.c_str()); if (!d.active) return;
        const mat4 other = i % 2 ? w : mat_trs(point(r, 5), quat_yaw(1), {1, 1, 1}); ragdoll_pose(d, s, other, out); for (size_t k = 0; k < m.size(); k++) { const mat4 a = w * m[k], b = other * out[k]; const f32 e = dist(a.pos(), b.pos()); if (e > far) { far = e; if (e > 1e-3f) std::printf("   %s: %s off by %.4f\n", s.clips[c].name.c_str(), s.bones[k].name.c_str(), e); } const f32 sa = length(a.col3(0)), sb = length(b.col3(0)); turned = std::max(turned, angle(quat_from_mat(a * mat_scale(vec3{1, 1, 1} / sa)), quat_from_mat(b * mat_scale(vec3{1, 1, 1} / sb)))); CHECK(std::fabs(sa - sb) < 1e-3f, "scale changes"); }
    }
    std::printf("  start pose kept to %.2f mm and %.2f degrees\n", far * 1000, turned / DEG); CHECK(far < 1e-3f && turned < .01f, "the pose jumps when the ragdoll takes over");
}
static void fuzz(const Skeleton& s, int count) {
    Pose p; std::vector<mat4> m, out; f32 torn = 0; Rng r(77); f32 stretch = 0, inside = 0, knee = -1, elbow = -1, rest_max = 0, rest_sum = 0, fast = 0; int never = 0, n = 0, high = 0, late = 0; f64 spent = 0; u64 steps = 0; std::vector<f32> rests; f64 apart_sum = 0; u64 apart_n = 0; int stretch_at = -1;
    for (int i = 0; i < count; i++) {
        CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); const int boxes = r.irange(0, 14); for (int k = 0; k < boxes; k++) { const vec3 h{r.range(.05f, 1.6f), r.range(.05f, 1.3f), r.range(.05f, 1.6f)}; vec3 c{r.range(-4, 4), h.y, r.range(-4, 4)}; if (std::sqrt(c.x * c.x + c.z * c.z) < std::sqrt(h.x * h.x + h.z * h.z) + .45f) continue; w.statics.push_back(box(c, h, r.range(-PI, PI))); } w.build();
        i32 c = r.irange(0, (int)s.clips.size() - 1); if (!usable(s, c)) continue;
        pose_sample(s, c, r.range(0, 2), p); pose_to_model(s, p, m); const f32 lift = i % 7 ? 0.f : r.range(0, 5); const mat4 world = mat_trs({0, lift, 0}, quat_yaw(r.range(-PI, PI)), vec3{1, 1, 1} * (i % 4 ? 1.f : r.range(.9f, 1.25f))); const vec3 v = i % 3 ? vec3{r.range(-6, 6), r.range(-1, 2), r.range(-6, 6)} : vec3{}; const f32 power = i % 5 ? r.range(0, 120) : r.range(100, 420);
        Ragdoll d; d.girth = i % 4 ? 1.f : 1.2f; const vec3 at = (world * m[(size_t)r.irange(0, (int)m.size() - 1)]).pos(); ragdoll_start(d, s, m, world, v, at, normalize(point(r, 1)) * power); if (!d.active) { CHECK(false, "not active"); continue; }
        const f32 dt = i % 3 == 0 ? 1.f / 60 : i % 3 == 1 ? 1.f / 144 : r.range(.004f, .05f); f32 t = 0, was = 1e9f; n++;
        for (; t < 9 && !d.asleep; t += dt) {
            const f64 t0 = time_now(); ragdoll_step(d, w, dt); spent += time_now() - t0; steps++; bool ok = true; for (auto& q : d.nodes) ok &= fine(q.p); CHECK(ok, "ragdoll %d is gone after %.2f s", i, t); if (!ok) return;
            for (auto& j : d.joints) if (t > .1f) { auto &a = d.parts[j.up], &b = d.parts[j.down]; const f32 e = dist(a.x + rotate(a.q, j.ra), b.x + rotate(b.q, j.rb)); apart_sum += e; apart_n++; if (e > stretch) { stretch = e; stretch_at = i; } if (e > .04f && g_tell) std::printf("   fall %d (%s, lift %.1f, push %.0f, dt %.3f) t %.2f: %s apart by %.0f mm, speeds %.1f %.1f, spins %.1f %.1f\n", i, s.clips[c].name.c_str(), lift, power, dt, t, s.bones[d.nodes[j.down].bone].name.c_str(), e * 1000, length(a.v), length(b.v), length(a.w), length(b.w)); }
            ragdoll_pose(d, s, world, out); for (size_t k = 0; k < m.size(); k++) if (const i32 up = s.bones[k].parent; up >= 0 && d.riders[k].mix == 0 && d.riders[(size_t)up].mix == 0) if (const f32 e = std::fabs(dist(out[k].pos(), out[(size_t)up].pos()) - dist(m[k].pos(), m[(size_t)up].pos())); e > torn) torn = e;
            for (auto& q : d.parts) if (t > .05f) fast = std::max(fast, length(q.v));
            const f32 up = d.center().y; if (t > .4f && up > was + .25f && up > 1.2f + lift) high++; was = up;
        }
        f32 worst = 0; i32 which = 0; for (auto& q : d.nodes) if (const f32 z = depth(w, q.p); z > worst) { worst = z; which = q.bone; } if (worst > .012f) { CHECK(false, "ragdoll %d ends with its %s %.0f mm inside a box (started %s, lift %.1f)", i, s.bones[which].name.c_str(), worst * 1000, s.clips[c].name.c_str(), lift); } inside = std::max(inside, worst); never += !d.asleep; rests.push_back(t); rest_sum += t; rest_max = std::max(rest_max, t); late += t > 3.5f;
        for (auto& j : d.joints) { const std::string& nm = s.bones[d.nodes[j.down].bone].name; const auto &a = d.parts[j.up], &b = d.parts[j.down]; const vec3 dir = rotate(conj(a.q) * b.q, j.dir), lies = rotate(conj(a.q), normalize(rotate(b.q, b.b - b.a))); (void)dir; if (s.name == "human" && nm.starts_with("calf")) knee = std::max(knee, -lies.z); if (s.name == "human" && nm.starts_with("forearm")) elbow = std::max(elbow, lies.z); }
    }
    std::sort(rests.begin(), rests.end());
    std::printf("  %d random falls: at rest after %.2f s on average, 95%% within %.2f s, longest %.2f s, %d of them later than 3.5 s; joints come apart by %.1f mm on average, %.0f mm at worst (fall %d), parts inside boxes at rest at most %.1f mm, fastest part %.1f m/s, knees bend forward by at most %.2f, elbows back %.2f\n", n, rest_sum / n, rests[rests.size() * 95 / 100], rest_max, late, apart_sum / apart_n * 1000, stretch * 1000, stretch_at, inside * 1000, fast, knee, elbow);
    std::printf("  %.1f us per step; on the screen no bone gets longer or shorter by more than %.2f mm\n", spent / steps * 1e6, torn * 1000); CHECK(torn < .001f, "the body is torn apart on the screen"); CHECK(!never, "%d never rest", never); CHECK(stretch < .15f, "joints come apart"); CHECK(!high, "%d are thrown upwards long after the hit", high);
}

// Limbs go on with the swing they had in the clip, and a body on the floor can be hit again.
static void motion(const Skeleton& s) {
    const i32 c = s.find_clip(s.name == "human" ? "sprint_f" : "run"); CHECK(c >= 0, "no running clip"); if (c < 0) return;
    CollisionWorld w; w.build(); Pose p; std::vector<mat4> was, now, out; const f32 dt = 1.f / 60; f64 with = 0, without = 0; f32 most = 0; int n = 0;
    for (int i = 0; i < 40; i++) {
        const f32 t = .1f + (f32)i * .017f; const vec3 v{0, 0, -6}; const mat4 a = mat_trs({0, 3, 0}, quat_yaw(.3f), {1, 1, 1}), b = mat_trs(vec3{0, 3, 0} + v * dt, quat_yaw(.3f), {1, 1, 1});
        pose_sample(s, c, t, p); pose_to_model(s, p, was); pose_sample(s, c, t + dt, p); pose_to_model(s, p, now);
        for (int k = 0; k < 2; k++) {                       // k = 1: only the speed of the whole body, for comparison
            Ragdoll d; ragdoll_start(d, s, now, b, k ? v : vec3{}, b.pos(), {}); if (!k) ragdoll_motion(d, s, was, a, dt); ragdoll_step(d, w, dt); out = now; ragdoll_pose(d, s, b, out);
            for (auto& q : d.nodes) { const size_t z = (size_t)q.bone; const vec3 x = (b * now[z]).pos(), on = x + (x - (a * was[z]).pos()); const f32 e = dist((b * out[z]).pos(), on); (k ? without : with) += e; if (!k) most = std::max(most, e); n += !k; }
        }
    }
    std::printf("  one step after the start the joints are %.1f mm from where the clip was carrying them (%.0f at most), %.1f mm without ragdoll_motion\n", with / n * 1000, most * 1000, without / n * 1000); CHECK(with < without * .6 && most < .1f, "limbs lose their swing");       // a paw at a gallop changes its speed by up to 5 m/s from one frame to the next
}
static void pushes(const Skeleton& s) {
    CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); w.build(); Pose p; std::vector<mat4> m; const bool man = s.name == "human"; const f32 mass = man ? 1.f : .4f; f32 slid = 0, flew = 0, longest = 0; int n = 0;
    for (int i = 0; i < 60; i++) {
        pose_sample(s, s.find_clip(man ? "run_f" : "trot"), (f32)i * .037f, p); pose_to_model(s, p, m); Ragdoll d; ragdoll_push(d, {}, {0, 0, 50}); CHECK(!d.active, "a push starts nothing"); ragdoll_start(d, s, m, mat4{}, {0, 0, -3}, {}, {});
        auto settle = [&](f32& high) { f32 t = 0; high = d.center().y; for (; t < 8 && !d.asleep; t += 1.f / 60) { ragdoll_step(d, w, 1.f / 60); high = std::max(high, d.center().y); } CHECK(d.asleep && fine(d.center()), "does not rest again after a push"); return t; };
        f32 high; settle(high); const vec3 nan{0, std::numeric_limits<f32>::quiet_NaN(), 0}; ragdoll_push(d, d.center(), nan); ragdoll_push(d, nan, {1, 0, 0}); CHECK(d.asleep, "nonsense wakes a body");
        const f32 a = (f32)i * .7f; const vec3 dir{std::cos(a), 0, std::sin(a)}, from = d.center(); ragdoll_push(d, d.nodes[(size_t)i % d.nodes.size()].p, dir * (110 * mass)); CHECK(!d.asleep, "a hit wakes the body"); longest = std::max(longest, settle(high)); slid += dot(d.center() - from, dir); n++;
        const f32 low = d.center().y; ragdoll_push(d, d.center() - vec3{0, .1f, 0}, {0, 330 * mass, 0}, 1.5f); longest = std::max(longest, settle(high)); flew += high - low;
    }
    std::printf("  hit again on the floor: moves %.0f mm with the shot, a blast lifts it %.2f m, at rest again within %.1f s\n", slid / n * 1000, flew / n, longest); CHECK(slid / n > .02f && slid / n < 1 && flew / n > .15f && flew / n < 1.5f, "pushes have no weight");
}

// A closed steel door is one of the moving boxes: a body thrown at it stays on its side.
static void closed_door(const Skeleton& s) {
    CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); for (f32 e : {-1.f, 1.f}) w.statics.push_back(box({e * 3.6f, 2, 0}, {3, 2, .12f})); w.statics.push_back(box({0, 3.1f, 0}, {.6f, .9f, .12f})); w.build(); Obb d = box({0, 1.1f, 0}, {.6f, 1.1f, .06f}); d.user = 2003; w.dynamics.push_back(d);
    Pose p; std::vector<mat4> m; Rng r(6); const bool man = s.name == "human"; int through = 0, bodies = 0, awake = 0;
    for (int i = 0; i < 150; i++) {
        const char* clips[] = {man ? "run_f" : "run", man ? "aim_rifle" : "trot", man ? "walk_f" : "idle"}; pose_sample(s, s.find_clip(clips[i % 3]), r.range(0, 2), p); pose_to_model(s, p, m); const mat4 world = mat_trs({r.range(-.3f, .3f), 0, r.range(1.1f, 1.8f)}, quat_yaw(r.range(-PI, PI)), {1, 1, 1});
        Ragdoll q; const vec3 at = (world * m[(size_t)s.find_bone("spine_03")]).pos(); ragdoll_start(q, s, m, world, {r.range(-.5f, .5f), 0, r.range(-6, -2)}, at, {r.range(-15, 15), r.range(0, 30), r.range(-190, -30) * (man ? 1.f : .4f)}); f32 t = 0; for (; t < 8 && !q.asleep; t += 1.f / 60) ragdoll_step(q, w, 1.f / 60);
        bodies++; awake += !q.asleep; bool out = false; for (auto& n : q.nodes) out |= n.p.z < .05f; through += out;
    }
    std::printf("  thrown at a closed door: %d of %d reach through it\n", through, bodies); CHECK(!through && !awake, "bodies fall through doors");
}

// A door or a cart turns up in the middle of somebody who lies there, and a grenade wakes him: he has to come to rest again in one piece, without a leap.
static void run_through(const Skeleton& s, bool door) {
    CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); if (door) for (f32 e : {-1.f, 1.f}) w.statics.push_back(box({e * 3.6f, 2, 0}, {3, 2, .12f})); w.build(); Obb d = door ? box({0, 1.1f, 0}, {.6f, 1.1f, .06f}) : box({0, .5f, 0}, {.29f, .5f, .48f}); d.user = 7; if (!door) d.flags |= COL_PUSHABLE;
    Pose p; std::vector<mat4> m; Rng r(8); const bool man = s.name == "human"; f32 fast = 0, gap = 0, longest = 0; int restless = 0, across = 0;
    for (int i = 0; i < 100; i++) {
        w.dynamics.clear(); pose_sample(s, s.find_clip(man ? "aim_rifle" : "idle"), r.range(0, 2), p); pose_to_model(s, p, m); Ragdoll q; ragdoll_start(q, s, m, mat_trs({r.range(-.2f, .2f), 0, r.range(-.5f, .5f)}, quat_yaw(r.range(-PI, PI)), {1, 1, 1}), {}, {0, 1, 0}, {r.range(-20, 20), 0, r.range(-20, 20)});
        for (f32 t = 0; t < 8 && !q.asleep; t += 1.f / 60) ragdoll_step(q, w, 1.f / 60);
        bool front = false, back = false; for (auto& n : q.nodes) (n.p.z > .06f ? front : back) = true; if (!front || !back) continue;
        across++; w.dynamics.push_back(d); ragdoll_push(q, q.center() + vec3{r.range(-.5f, .5f), -.3f, r.range(-.5f, .5f)}, {0, i & 1 ? 150.f : 1.f, 0}, 1.5f); std::vector<vec3> last; for (auto& n : q.nodes) last.push_back(n.p);
        f32 t = 0; for (; t < 8 && !q.asleep; t += 1.f / 60) { ragdoll_step(q, w, 1.f / 60); for (size_t k = 0; k < q.nodes.size(); k++) { CHECK(fine(q.nodes[k].p), "a box in a body: not a number"); fast = std::max(fast, dist(q.nodes[k].p, last[k]) * 60); last[k] = q.nodes[k].p; } for (auto& j : q.joints) { const auto &a = q.parts[j.up], &b = q.parts[j.down]; gap = std::max(gap, dist(a.x + rotate(a.q, j.ra), b.x + rotate(b.q, j.rb))); } }
        restless += !q.asleep; longest = std::max(longest, t);
    }
    std::printf("  a %s runs through a body on the floor (%d times): fastest part %.1f m/s, joints at most %.0f mm apart, at rest within %.1f s\n", door ? "door" : "cart", across, fast, gap * 1000, longest); CHECK(across > 30 && !restless && fast < 9 && gap < .06f, "a moving box tears a body apart");
}
// Somebody lies on a cart or leans against a door. When it goes away he falls on; when it stays he does not move.
static void support(const Skeleton& s, bool door) {
    CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); w.build(); Obb d = door ? box({0, 1.1f, 0}, {.9f, 1.1f, .06f}) : box({0, .45f, 0}, {.4f, .45f, .6f}); d.user = 7; if (!door) d.flags |= COL_PUSHABLE;
    Pose p; std::vector<mat4> m; Rng r(9); const bool man = s.name == "human"; int held = 0, floating = 0, restless = 0, moved = 0; f32 before = 0, after = 0;
    for (int i = 0; i < 120; i++) {
        w.dynamics.assign(1, d); pose_sample(s, s.find_clip(man ? "aim_rifle" : "idle"), r.range(0, 2), p); pose_to_model(s, p, m); Ragdoll q; ragdoll_start(q, s, m, mat_trs(door ? vec3{0, 0, r.range(.4f, .7f)} : vec3{r.range(-.1f, .1f), .95f, r.range(-.1f, .1f)}, quat_yaw(r.range(-PI, PI)), {1, 1, 1}), {0, 0, door ? -1.5f : 0.f}, {0, 1, 0}, {r.range(-9, 9), 0, r.range(-9, 9)});
        for (f32 t = 0; t < 9 && !q.asleep; t += 1.f / 60) ragdoll_step(q, w, 1.f / 60);
        const bool leans = [&] { for (int k = 0; k < q.nears; k++) if (q.near[k].leans) return true; return false; }(); if (!leans || !q.asleep) continue;
        std::vector<vec3> was; for (auto& n : q.nodes) was.push_back(n.p); for (int k = 0; k < 120; k++) ragdoll_step(q, w, 1.f / 60); for (size_t k = 0; k < was.size(); k++) moved += dist(was[k], q.nodes[k].p) > 0;
        held++; before += q.center().y; if (door) w.dynamics.clear(); else w.dynamics[0].center.x += 3;
        ragdoll_step(q, w, 1.f / 60); const bool woke = !q.asleep; for (f32 t = 0; t < 9 && !q.asleep; t += 1.f / 60) ragdoll_step(q, w, 1.f / 60);
        after += q.center().y; restless += !q.asleep; floating += !woke || q.center().y > .5f;
    }
    std::printf("  %s goes away under %d resting bodies: middle of the body %.2f m high before, %.2f m after, %d left in the air\n", door ? "door" : "cart", held, before / (f32)std::max(held, 1), after / (f32)std::max(held, 1), floating); CHECK(held > 15 && !floating && !restless && !moved, "bodies hang in the air (%d of %d, %d restless, %d moved)", floating, held, restless, moved);
}

// The death clip has laid him down through a wall. He slides out to the side where he stood, and nothing shoots him across the room.
static void in_wall(const Skeleton& s) {
    Pose p; std::vector<mat4> m; Rng r(12); const bool man = s.name == "human"; f32 fast = 0, deepest = 0, slid = 0; int count = 0, wrong = 0, restless = 0;
    for (int i = 0; i < 300; i++) {
        const char* clips[] = {man ? "death_b" : "death", man ? "death_f" : "idle", man ? "death_side" : "run"}; const i32 c = s.find_clip(clips[i % 3]); if (c < 0) continue;
        pose_sample(s, c, s.clips[(size_t)c].duration() * r.range(.6f, .98f), p); pose_to_model(s, p, m); const mat4 world = mat_trs({}, quat_yaw(r.range(-PI, PI)), {1, 1, 1}); const f32 away = man ? r.range(.36f, .8f) : r.range(.24f, .45f), thick = r.range(.05f, .6f);
        CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); w.statics.push_back(box({0, 1.5f, away + thick}, {6, 1.5f, thick})); w.build();
        Ragdoll q; ragdoll_start(q, s, m, world, {}, {}, {}); f32 far = 0; for (auto& n : q.nodes) far = std::max(far, n.p.z - away); if (far < .1f) continue;
        count++; deepest = std::max(deepest, far); const vec3 start = q.center(); vec3 last = start; for (f32 t = 0; t < 9 && !q.asleep; t += 1.f / 60) { ragdoll_step(q, w, 1.f / 60); fast = std::max(fast, dist(q.center(), last) * 60); last = q.center(); }
        restless += !q.asleep; slid = std::max(slid, dist_xz(last, start) - far); bool out = true; for (auto& n : q.nodes) out &= n.p.z < away; wrong += !out;
    }
    std::printf("  laid through a wall by the clip (%d times, up to %.0f cm deep): slides out at %.1f m/s at most and at most %.0f cm further than it has to, %d not out\n", count, deepest * 100, fast, slid * 100, wrong); CHECK(count > 40 && !wrong && !restless && fast < 3.2f && slid < .5f, "bodies do not come out of a wall properly (%d wrong, %d restless)", wrong, restless);
}

// Typical load: somebody drops between shelves. Counts processor time, so a busy machine does not matter much.
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static void speed(const Skeleton& s) {
    CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {30, .5f, 30})); for (int i = -3; i <= 3; i++) for (f32 x : {-1.1f, 1.1f}) { w.statics.push_back(box({x, .12f, i * 1.2f}, {.35f, .12f, .6f})); w.statics.push_back(box({x * 1.25f, 1.f, i * 1.2f}, {.05f, 1.f, .6f})); } w.build();
    Pose p; std::vector<mat4> m; const char* clips[] = {"run_f", "aim_rifle", "sprint_f", "walk_f", "run", "idle", "trot", "walk"}; f64 best = 1e9, pose = 1e9, first = 1e9; int steps = 0;
    for (int round = 0; round < 12; round++) { f64 sum = 0; int n = 0; for (int i = 0; i < 24; i++) { const i32 c = s.find_clip(clips[i % 8]); if (c < 0) continue; pose_sample(s, c, i * .07f, p); pose_to_model(s, p, m); Ragdoll d; ragdoll_start(d, s, m, mat_trs({0, 0, i * .05f}, quat_yaw(i * .4f), {1, 1, 1}), {0, 0, -2}, {0, 1.2f, 0}, {20, 0, 60}); const f64 t = cpu(); int k = 0; while (!d.asleep && k < 200) { ragdoll_step(d, w, 1.f / 60); k++; } sum += cpu() - t; n += k; if (first > 1 || i < 4) { const f64 t1 = cpu(); for (int q = 0; q < 200; q++) ragdoll_pose(d, s, {}, m); pose = std::min(pose, (cpu() - t1) / 200); const f64 t2 = cpu(); for (int q = 0; q < 50; q++) ragdoll_start(d, s, m, {}, {}, {0, 1, 0}, {0, 0, 30}); first = std::min(first, (cpu() - t2) / 50); } } if (n) { best = std::min(best, sum / n); steps = n; } }
    std::printf("  falling between shelves: %.1f us per step at 60 Hz (%d steps), start %.1f us, pose %.2f us\n", best * 1e6, steps / 24, first * 1e6, pose * 1e6);
}

// ---- film strips ----
struct Actor { const Skeleton* s = nullptr; MeshData mesh; };
static bool actor(const char* mesh, const char* skel, Actor& a) { std::string e; std::vector<u8> f; a.s = skeleton_get(skel); return a.s && vfs_read(std::string("mesh/") + mesh + ".bfm", f) && mesh_read(f, a.mesh, e) && !a.mesh.skin.empty(); }
static void figure(Stage& st, const Actor& a, const std::vector<mat4>& model, const mat4& world, vec3 tint) {
    std::vector<mat4> skin(a.s->bones.size()); model_to_skin(*a.s, model, skin.data()); std::vector<vec3> p(a.mesh.verts.size()), n(p.size());
    for (size_t i = 0; i < p.size(); i++) { const Vertex& v = a.mesh.verts[i]; const vec3 q{v.pos[0], v.pos[1], v.pos[2]}, m = oct_decode(v.normal_oct); vec3 x, y; for (int k = 0; k < 4; k++) if (const f32 w = a.mesh.skin[i].weight[k] / 255.f; w > 0) { const mat4& b = skin[a.mesh.skin[i].joint[k]]; x += mul_point(b, q) * w; y += mul_dir(b, m) * w; } p[i] = mul_point(world, x); n[i] = normalize(mul_dir(world, y)); }
    const MeshLod& l = a.mesh.lods[0]; for (u32 k = 0; k < l.submesh_count; k++) { const SubMesh& u = a.mesh.subs[l.first_submesh + k]; const std::string name = u.material; const f32 g = .55f + (f32)(std::hash<std::string>{}(name) % 100) / 220.f; const vec3 c = name.find("skin") != name.npos || name.find("head") != name.npos ? vec3{.55f, .38f, .30f} : tint * g; for (u32 i = u.first_index; i + 2 < u.first_index + u.index_count; i += 3) { Stage::Tri t; for (int q = 0; q < 3; q++) { const u32 ix = a.mesh.indices[i + q]; t.p[q] = p[ix]; t.n[q] = n[ix]; } t.color = c; st.tris.push_back(t); } }
    for (size_t i = 1; i < model.size(); i++) if (a.s->bones[i].parent > 0) { const std::string& nm = a.s->bones[i].name; const f32 r = nm.starts_with("spine") || nm == "neck" ? .10f : nm.starts_with("thigh") || nm.starts_with("calf") ? .06f : .035f; st.caps.push_back({mul_point(world, model[a.s->bones[i].parent].pos()), mul_point(world, model[i].pos()), r, {}, true}); }
}
struct Shot { const char* title; const Actor* who; const char* clip; f32 time; vec3 velocity; const char* bone; vec3 impulse; f32 height, yaw; std::vector<Obb> props; vec3 eye, at; f32 girth = 1; std::vector<Obb> moving = {}; vec3 away = {}; };      // moving: a door or a cart, `away` after the body has come to rest (0 = gone)
static const f32 TIMES[] = {0, .1f, .22f, .36f, .52f, .75f, 1.1f, 9};
static void strip(const std::vector<Shot>& shots, const std::string& file) {
    const int W = 300, H = 270; Canvas c(W * (int)std::size(TIMES), H * (int)shots.size(), {.05f, .05f, .06f});
    for (size_t k = 0; k < shots.size(); k++) {
        const Shot& q = shots[k]; const Skeleton& s = *q.who->s; Pose p; std::vector<mat4> m, now; pose_sample(s, s.find_clip(q.clip), q.time, p); pose_to_model(s, p, m); const mat4 world = mat_trs({0, q.height, 0}, quat_yaw(q.yaw), {1, 1, 1}); CollisionWorld w; w.statics.push_back(box({0, -.5f, 0}, {20, .5f, 20})); for (auto& b : q.props) w.statics.push_back(b); w.build(); w.dynamics = q.moving;
        Ragdoll d; d.girth = q.girth; ragdoll_start(d, s, m, world, q.velocity, (world * m[s.find_bone(q.bone)]).pos(), q.impulse); f32 t = 0, rest = 0;
        for (size_t i = 0; i < std::size(TIMES); i++) {
            if (i == 0 && !q.moving.empty()) { while (!d.asleep && d.age < 9) ragdoll_step(d, w, 1.f / 60); }      // the film starts when it goes away
            if (i == 1 && !q.moving.empty()) { if (length2(q.away) > 0) w.dynamics[0].center += q.away; else w.dynamics.clear(); ragdoll_step(d, w, 1.f / 60); t += 1.f / 60; }
            while (t < TIMES[i] - 1e-4f && !d.asleep) { ragdoll_step(d, w, 1.f / 60); t += 1.f / 60; } if (d.asleep && rest == 0) rest = t; now = m; ragdoll_pose(d, s, world, now);
            Stage st; const vec3 follow{d.center().x * .75f, 0, d.center().z * .75f}; st.eye = q.eye + follow; st.at = q.at + follow; st.fov = 40 * DEG; st.boxes.push_back({{0, -.5f, 0}, {20, .5f, 20}, 0, {.42f, .42f, .44f}}); for (auto& b : q.props) st.boxes.push_back({b.center, b.half, b.yaw, {.50f, .44f, .38f}}); for (auto& b : w.dynamics) st.boxes.push_back({b.center, b.half, b.yaw, {.30f, .36f, .44f}}); figure(st, *q.who, now, world, {.34f, .38f, .42f}); st.draw(c, (int)i * W + 2, (int)k * H + 2, W - 4, H - 4);
        }
        std::printf("  %s: at rest after %.2f s\n", q.title, rest);
    }
    c.save(file.c_str());
}
static void films(const std::string& dir) {
    Actor man, dog; if (!actor("chr_base_tac", "human", man)) { std::printf("no character mesh, no pictures\n"); return; } const bool has_dog = actor("chr_dog", "dog", dog); jobs_init(4); const vec3 eye{3.0f, 1.7f, -2.4f}, at{0, .75f, 0};
    strip({{"rifle hits in the chest while sprinting", &man, "sprint_f", .2f, {0, 0, -5.6f}, "spine_03", {10, 0, 95}, 0, 0, {}, eye, at},
        {"standing, single hit in the head", &man, "aim_rifle", .3f, {}, "head", {0, 6, 45}, 0, 0, {}, eye, at},
        {"running, shotgun from the front", &man, "run_f", .1f, {0, 0, -3.8f}, "spine_03", {-20, 25, 190}, 0, 0, {}, eye, at},
        {"hit in the leg from the side", &man, "walk_f", .4f, {0, 0, -1.5f}, "calf_l", {55, 0, 0}, 0, 0, {}, eye, at},
        {"grenade at the feet", &man, "idle_rifle", 0, {}, "foot_r", {-170, 260, 60}, 0, 0, {}, {4.2f, 2.2f, -3.4f}, at}}, dir + "/ragdoll_open.ppm");
    strip({{"thrown back against a wall", &man, "aim_rifle", .2f, {}, "spine_03", {0, 0, 150}, 0, 0, {box({0, 1.25f, .85f}, {2, 1.25f, .15f})}, eye, at},
        {"drops over a counter", &man, "aim_pistol", .1f, {0, 0, -1.5f}, "spine_03", {0, 10, -90}, 0, 0, {box({0, .5f, -.75f}, {1.6f, .5f, .3f})}, {3.4f, 2.1f, .8f}, at},
        {"shot on a flight of steps", &man, "run_f", .3f, {0, 0, 2}, "spine_02", {10, 0, 80}, 1.05f, PI, {box({0, .5f, -.6f}, {1.3f, .5f, .9f}), box({0, .4f, .45f}, {1.3f, .4f, .15f}), box({0, .3f, .75f}, {1.3f, .3f, .15f}), box({0, .2f, 1.05f}, {1.3f, .2f, .15f}), box({0, .1f, 1.35f}, {1.3f, .1f, .15f})}, {3.8f, 2.3f, 1.2f}, {0, .8f, .6f}},
        {"falls off the rope from 4 m", &man, "rappel", .2f, {}, "spine_03", {25, 0, 30}, 4.f, .4f, {}, {7.2f, 3.4f, -8.4f}, {0, 2.8f, 0}},
        {"heavy, thick suit", &man, "heavy_walk", .3f, {0, 0, -1.2f}, "spine_03", {0, 0, 120}, 0, 0, {}, eye, at, 1.25f}}, dir + "/ragdoll_places.ppm");
    Obb door = box({0, 1.1f, .52f}, {.8f, 1.1f, .06f}), cart = box({0, .48f, .5f}, {.6f, .48f, .4f}); door.user = cart.user = 7; cart.flags |= COL_PUSHABLE; const vec3 side{3.6f, 1.9f, .2f};
    strip({{"the death clip ends half inside a wall", &man, "death_b", 1.4f, {}, "spine_03", {}, 0, 0, {box({0, 1.25f, 1.05f}, {2, 1.25f, .15f})}, side, {0, .5f, .2f}},
        {"the death clip ends with the legs under a shelf", &man, "death_f", 1.4f, {}, "spine_03", {}, 0, PI, {box({0, .3f, 1.1f}, {1.5f, .3f, .4f})}, side, {0, .4f, .4f}},
        {"the door he leans on opens", &man, "aim_rifle", .2f, {0, 0, 1.2f}, "spine_03", {0, 0, 60}, 0, 0, {}, side, {0, .4f, .4f}, 1, {door}},
        {"the cart he lies on rolls away", &man, "death_b", 1.4f, {}, "head", {}, .97f, 0, {}, {3.4f, 2.1f, -1.f}, {0, .5f, .3f}, 1, {cart}, {-3, 0, 0}}}, dir + "/ragdoll_support.ppm");
    if (has_dog) strip({{"dog, shot at a gallop", &dog, "run", .1f, {0, 0, -8}, "spine_03", {15, 0, 40}, 0, 0, {}, {2.2f, 1.1f, -1.9f}, {0, .35f, 0}}, {"dog, shot standing, from the side", &dog, "idle", 0, {}, "rib_l", {30, 0, 0}, 0, 0, {}, {2.2f, 1.1f, -1.9f}, {0, .35f, 0}}, {"dog, shot in the leap", &dog, "leap", .3f, {0, 1, -6}, "head", {0, 5, 45}, .5f, 0, {}, {2.2f, 1.1f, -1.9f}, {0, .35f, 0}}, {"dog, blast", &dog, "trot", .1f, {0, 0, -2.8f}, "belly", {60, 90, 10}, 0, 0, {box({-1.1f, .6f, 0}, {.2f, .6f, 2})}, {2.4f, 1.3f, -2.4f}, {0, .45f, 0}}}, dir + "/ragdoll_dog.ppm");
    jobs_shutdown();
}
int main(int argc, char** argv) {
    vfs_init(BF_DEV_DATA_DIR, nullptr); const int count = argc > 2 ? std::atoi(argv[2]) : 1500; g_tell = argc > 3;
    for (const char* n : {"human", "dog"}) if (const Skeleton* s = skeleton_get(n)) { std::printf("%s\n", n); starts(*s); motion(*s); pushes(*s); closed_door(*s); in_wall(*s); for (bool door : {true, false}) { run_through(*s, door); support(*s, door); } speed(*s); fuzz(*s, count); }
    if (const Skeleton* s = skeleton_get("robodog")) { Pose p; std::vector<mat4> m; pose_bind(*s, p); pose_to_model(*s, p, m); Ragdoll d; ragdoll_start(d, *s, m, {}, {}, {}, {}); CollisionWorld w; w.build(); ragdoll_step(d, w, .1f); ragdoll_pose(d, *s, {}, m); CHECK(!d.active, "robot dog has no ragdoll"); }
    if (argc > 1 && argv[1][0] != '-') films(argv[1]);
    std::printf(g_fail ? "ragdoll: %d checks failed\n" : "ragdoll ok\n", g_fail); return g_fail != 0;
}
