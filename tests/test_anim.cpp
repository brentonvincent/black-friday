// Animation runtime: files (also damaged ones), sampling, blending, inverse kinematics, aiming, springs, clip changes and speed. Uses a small skeleton made here plus every real one that exists.
#include "anim/anim.h"
#include "asset/assets.h"
#include <ctime>
#include <filesystem>
using namespace bf;
// Time this thread really worked: many builders share the test machine, and a wall clock would also count the waits in between.
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
static int g_fail = 0;
#define CHECK(x, ...) do { if (!(x)) { if (g_fail++ < 40) { std::printf("FAIL %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
static bool fine(vec3 v) { return std::isfinite(length2(v)); }
static quat spin(Rng& r, f32 most = PI) { return quat_axis(normalize(vec3{r.signed1(), r.signed1(), r.signed1()} + vec3{0, .001f, 0}), r.range(-most, most)); }
static f32 angle(quat a, quat b) { const quat d = conj(a) * b; return 2 * std::atan2(std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z), std::fabs(d.w)); }
static vec3 point(Rng& r, f32 s) { return {r.range(-s, s), r.range(-s, s), r.range(-s, s)}; }
// A whole pose to start from. Additive clips hold only differences (no bone lengths), so they are not poses.
static i32 whole_clip(const Skeleton& s, int i) { if (s.clips.empty()) return -1; for (size_t k = 0; k < s.clips.size(); k++) { const size_t c = ((size_t)i + k) % s.clips.size(); if (!(s.clips[c].flags & CLIP_ADDITIVE)) return (i32)c; } return -1; }

static Skeleton small() {                                   // root - three spine bones - arm with a slight bend, and a branch
    Skeleton s; s.name = "small"; auto add = [&](const char* n, i32 p, vec3 t, quat r = {}) { Bone b; b.name = n; b.parent = p; b.bind = {r, t}; s.bones.push_back(b); return (i32)s.bones.size() - 1; };
    const i32 root = add("root", -1, {}), a = add("spine_01", root, {0, 1, 0}, quat_axis({1, 0, 0}, .1f)), b = add("spine_02", a, {0, .2f, 0}), c = add("spine_03", b, {0, .2f, 0}, quat_axis({1, 0, 0}, -.1f)); add("head", c, {0, .3f, 0}); const i32 u = add("upperarm_r", c, {.2f, .1f, 0}, quat_axis({0, 0, 1}, -.8f)), f = add("forearm_r", u, {.3f, 0, 0}, quat_axis({0, 1, 0}, .15f)); add("hand_r", f, {.26f, 0, 0}); add("leg", root, {0, .9f, 0});
    skeleton_finish(s); Clip k; k.name = "loop"; k.frames = 31; k.fps = 30; k.flags = CLIP_LOOP; k.stride = 1.5f; for (u32 i = 0; i < k.frames; i++) for (size_t q = 0; q < s.bones.size(); q++) { const f32 w = TAU * i / 30; k.keys.push_back({s.bones[q].bind.r * quat_axis({1, .3f, 0}, .5f * std::sin(w + (f32)q)), s.bones[q].bind.t + vec3{0, .02f * std::sin(w), 0}}); }
    s.clips.push_back(k); k.name = "once"; k.flags = 0; s.clips.push_back(k); return s;
}
static std::vector<u8> bones_file(const Skeleton& s) { std::vector<u8> f; auto put = [&](const auto& v) { const u8* p = (const u8*)&v; f.insert(f.end(), p, p + sizeof v); }; put(SkeletonHeader{BFS_MAGIC, (u32)s.bones.size()}); for (auto& b : s.bones) { BoneRecord r{}; std::strncpy(r.name, b.name.c_str(), 31); r.parent = b.parent; std::memcpy(r.bind_t, &b.bind.t, 12); std::memcpy(r.bind_r, &b.bind.r, 16); std::memcpy(r.inv_bind, b.inv_bind.m, 64); put(r); } return f; }
static std::vector<u8> clips_file(const Skeleton& s) { std::vector<u8> f; auto put = [&](const auto& v) { const u8* p = (const u8*)&v; f.insert(f.end(), p, p + sizeof v); }; put(ClipFileHeader{BFA_MAGIC, (u32)s.clips.size(), (u32)s.bones.size()}); u32 at = 0; for (auto& c : s.clips) { ClipRecord r{}; std::strncpy(r.name, c.name.c_str(), 31); r.frame_count = c.frames; r.fps = c.fps; r.flags = c.flags; r.first_frame = at; r.stride_m = c.stride; at += c.frames; put(r); } for (auto& c : s.clips) for (auto& k : c.keys) { BoneKey q; for (int i = 0; i < 4; i++) q.r[i] = (i16)std::lround((&k.r.x)[i] * 32767); std::memcpy(q.t, &k.t, 12); put(q); } return f; }

static void files(const char* program) {                    // works in a folder of its own beside the test program
    const std::filesystem::path home = std::filesystem::absolute(program).parent_path() / "test_anim_files"; const std::string dir = home.string(); std::error_code ec; std::filesystem::create_directories(home / "anim", ec); CHECK(!ec, "cannot write %s", dir.c_str()); if (ec) return;
    vfs_init(dir.c_str(), nullptr); log_set_level((LogLevel)4); const Skeleton s = small(); const auto b = bones_file(s), c = clips_file(s); int n = 0; std::string id; auto load = [&](const std::vector<u8>& x, const std::vector<u8>& y) { id = strf("t%d", n++); file_write(dir + "/anim/" + id + ".bfs", x.data(), x.size()); file_write(dir + "/anim/" + id + ".bfa", y.data(), y.size()); const Skeleton* r = skeleton_get(id); std::remove((dir + "/anim/" + id + ".bfs").c_str()); std::remove((dir + "/anim/" + id + ".bfa").c_str()); return r; };
    const Skeleton* g = load(b, c); CHECK(g && g->bones.size() == s.bones.size() && g->clips.size() == 2 && g->find_clip("once") == 1 && g->find_bone("hand_r") == 7 && g->clips[0].stride == 1.5f, "good files"); CHECK(g == skeleton_get(id), "cached"); if (!g) return;
    Pose p, q; pose_sample(s, 0, .37f, p); pose_sample(*g, 0, .37f, q); for (size_t i = 0; i < p.size(); i++) CHECK(angle(p[i].r, q[i].r) < 2e-3f && dist(p[i].t, q[i].t) < 1e-5f, "bone %zu differs after a round trip by %g rad", i, angle(p[i].r, q[i].r));
    int used = 0; for (size_t k = 0; k < b.size(); k += 7) { auto x = b; x.resize(k); CHECK(!load(x, c), "short skeleton accepted"); } for (size_t k = 0; k < c.size(); k += 211) { auto x = c; x.resize(k); const Skeleton* r = load(b, x); CHECK(r && r->clips.size() < 2 + (k == c.size()), "short clip file accepted"); }
    Rng r(4); std::vector<mat4> m, skin(64); for (int i = 0; i < 1500; i++) { auto x = b, y = c; for (int k = r.irange(1, 5); k > 0; k--) if (r.irange(0, 1)) x[(size_t)r.irange(0, i % 2 ? 60 : (int)x.size() - 1)] = (u8)r.next(); else y[(size_t)r.irange(0, i % 2 ? 120 : (int)y.size() - 1)] = (u8)r.next(); if (const Skeleton* k = load(x, y)) { used++; for (size_t j = 0; j <= k->clips.size(); j++) { pose_sample(*k, (i32)j, r.range(-5, 5), p); pose_to_model(*k, p, m); model_to_skin(*k, m, skin.data()); for (auto& v : m) CHECK(fine(v.pos()), "damaged file gives nonsense"); } } }
    CHECK(!skeleton_get("../x") && !skeleton_get("") && !skeleton_get("no_such_thing"), "bad names"); log_set_level(LogLevel::Info); std::filesystem::remove_all(home, ec); std::printf("files: round trip exact, damage refused or left out (%d of 1500 still usable)\n", used);
}
static void poses(const Skeleton& s) {
    Pose a, b, c; std::vector<mat4> m, m2, skin(s.bones.size()); pose_bind(s, a); pose_to_model(s, a, m); model_to_skin(s, m, skin.data()); for (auto& k : skin) CHECK(length(mul_point(k, {.3f, .7f, -.2f}) - vec3{.3f, .7f, -.2f}) < 1e-4f, "%s: skinning the bind pose must change nothing", s.name.c_str());
    pose_sample(s, -1, 1, b); CHECK(b.size() == a.size(), "missing clip gives the bind pose"); Rng r(3);
    for (size_t k = 0; k < s.clips.size(); k++) {
        const Clip& cl = s.clips[k]; const size_t n = s.bones.size(); const f32 len = cl.duration(); if (len <= 0) continue;
        for (int i = 0; i < 20; i++) { const u32 f = (u32)r.irange(0, (int)cl.frames - 1); pose_sample(s, (i32)k, f / cl.fps + 1e-6f, a); if (f + 1 < cl.frames) for (size_t q = 0; q < n; q++) CHECK(angle(a[q].r, cl.keys[f * n + q].r) < .002f && dist(a[q].t, cl.keys[f * n + q].t) < 1e-3f, "%s/%s: key %u of bone %zu not hit (%.4f)", s.name.c_str(), cl.name.c_str(), f, q, angle(a[q].r, cl.keys[f * n + q].r)); }
        f32 seam = 0; if (cl.flags & CLIP_LOOP) { pose_sample(s, (i32)k, len - 1e-4f, a); pose_sample(s, (i32)k, 1e-4f, b); pose_sample(s, (i32)k, len * 3 + 1e-4f, c); for (size_t q = 0; q < n; q++) { seam = std::max(seam, angle(a[q].r, b[q].r)); CHECK(angle(b[q].r, c[q].r) < .02f, "%s: loop time", cl.name.c_str()); } CHECK(seam < .06f, "%s/%s jumps by %.1f degrees where it loops", s.name.c_str(), cl.name.c_str(), seam / DEG); } else { pose_sample(s, (i32)k, 1e6f, a); pose_sample(s, (i32)k, len, b); for (size_t q = 0; q < n; q++) CHECK(angle(a[q].r, b[q].r) < 1e-3f, "must hold the last frame"); }
        for (f32 t : {NAN, INFINITY, -3.f, 1e30f}) { pose_sample(s, (i32)k, t, a); CHECK(fine(a[n - 1].t), "odd time"); }
    }
    if (s.clips.empty()) return;
    pose_sample(s, 0, .1f, a); b = a; for (auto& k : b) { k.r = k.r * spin(r, 1.f); k.t += point(r, .1f); } c = a; pose_blend(c, b, 0); CHECK(angle(c[3].r, a[3].r) < 1e-3f, "w = 0"); pose_blend(c, b, 1); for (size_t i = 0; i < c.size(); i++) CHECK(angle(c[i].r, b[i].r) < 2e-3f && dist(c[i].t, b[i].t) < 1e-5f, "w = 1"); c = a; pose_blend(c, b, .5f); for (size_t i = 0; i < c.size(); i++) CHECK(std::fabs(angle(c[i].r, a[i].r) - angle(c[i].r, b[i].r)) < 2e-3f, "halfway");
    Pose none(a.size()); c = a; pose_add(c, none, 1); for (size_t i = 0; i < c.size(); i++) CHECK(angle(c[i].r, a[i].r) < 1e-3f, "identity added"); Pose d(a.size()); for (auto& k : d) k.r = quat_axis({1, 0, 0}, .4f); c = a; pose_add(c, d, .5f); for (size_t i = 0; i < c.size(); i++) CHECK(std::fabs(angle(c[i].r, a[i].r) - .2f) < 2e-3f, "half of an additive: %.4f", angle(c[i].r, a[i].r));
    const auto mask = bone_mask_from(s, "spine_02", 1); const i32 sp = s.find_bone("spine_02"); if (sp >= 0) { CHECK(mask[sp] == .5f && mask[0] == 0, "mask ramps"); for (size_t i = 0; i < mask.size(); i++) if (s.bones[i].parent == sp) CHECK(mask[i] == 1, "mask reaches 1"); c = a; pose_blend_masked(c, b, 1, mask); CHECK(angle(c[0].r, a[0].r) < 1e-4f, "mask keeps the root"); }
    pose_to_model(s, b, m); for (size_t i = 1; i < b.size(); i++) { b[i].r = b[i].r * spin(r, .7f); pose_to_model(s, b, m, (i32)i); pose_to_model(s, b, m2); for (size_t k = 0; k < m.size(); k++) CHECK(dist(m[k].pos(), m2[k].pos()) < 1e-3f, "partial update of bone %zu", i); }
}
static void limbs(const Skeleton& s, const char* U, const char* M, const char* E, vec3 pole_dir) {
    const i32 u = s.find_bone(U), m = s.find_bone(M), e = s.find_bone(E); if (u < 0 || m < 0 || e < 0) return;
    Rng r(9); Pose p; std::vector<mat4> md, full; f32 worst = 0, worst_rot = 0, twist = 0, len = 0; int bent_wrong = 0;
    for (int i = 0; i < 4000; i++) {
        pose_sample(s, whole_clip(s, i), r.range(0, 2), p); if (i % 3 == 0) p[u].r = p[u].r * spin(r, .5f); pose_to_model(s, p, md); const vec3 a = md[u].pos(); const f32 l1 = dist(a, md[m].pos()), l2 = dist(md[m].pos(), md[e].pos()); len = l1 + l2;
        const vec3 axis0 = cross(normalize(md[m].pos() - a), normalize(md[e].pos() - md[m].pos())); const f32 bend0 = length(axis0); const vec3 hinge_u = rotate(conj(quat_from_mat(md[u])), normalize(axis0)), hinge_m = rotate(conj(quat_from_mat(md[m])), normalize(axis0));
        const vec3 dir = normalize(point(r, 1)); const f32 reach = r.range(std::fabs(l1 - l2) + .02f, len * 1.3f); const vec3 t = a + dir * reach, pole = a + pole_dir * .5f + dir * .2f; const quat want = spin(r); ik_two_bone(s, p, md, u, m, e, t, pole, 1, i % 2 ? &want : nullptr);
        pose_to_model(s, p, full); for (size_t k = 0; k < md.size(); k++) CHECK(dist(full[k].pos(), md[k].pos()) < 2e-3f, "model matrices out of date after ik");
        const f32 miss = dist(md[e].pos(), t); if (reach < len * .96f) worst = std::max(worst, miss); else CHECK(miss < std::max(0.f, reach - len) + len * .04f, "stretch: misses by %.3f at reach %.2f of %.2f", miss, reach, len);
        if (i % 2) worst_rot = std::max(worst_rot, angle(quat_from_mat(md[e]), want));
        const vec3 ax = cross(md[m].pos() - a, t - a), pl = cross(pole - a, t - a); if (reach < len * .9f && length(ax) > .01f && length(pl) > .02f && dot(normalize(ax), normalize(pl)) < .99f) bent_wrong++;
        // The elbow stays a hinge: the bend axis has to lie in both bones where it was before, or the forearm twists.
        if (reach < len * .9f && bend0 > .2f) { const vec3 now = cross(md[m].pos() - a, md[e].pos() - md[m].pos()); if (length(now) > .02f * len * len) for (i32 k : {u, m}) twist = std::max(twist, std::acos(clampf(dot(rotate(conj(quat_from_mat(md[k])), normalize(now)), k == u ? hinge_u : hinge_m), -1.f, 1.f))); }
        CHECK(fine(md[e].pos()), "not finite");
    }
    std::printf("  ik %s/%s: misses by at most %.2f mm, end turned to within %.2f degrees, hinge off by at most %.2f degrees, bent the wrong way %d times\n", s.name.c_str(), E, worst * 1000, worst_rot / DEG, twist / DEG, bent_wrong); CHECK(worst < .002f && worst_rot < .01f && twist < .02f && !bent_wrong, "ik is not exact");
    pose_bind(s, p); pose_to_model(s, p, md); const vec3 a = md[u].pos(); for (vec3 t : {a, a + vec3{0, 0, 0}, vec3{NAN, 0, 0}, a + vec3{0, 1e-7f, 0}, a + vec3{0, 50, 0}}) for (vec3 q : {a, t, a + vec3{0, 1, 0}}) { ik_two_bone(s, p, md, u, m, e, t, q, 1); CHECK(fine(md[e].pos()), "odd target"); }
}
static void aiming(const Skeleton& s) {
    const i32 chain[] = {s.find_bone("spine_01"), s.find_bone("spine_02"), s.find_bone("spine_03")}; if (chain[0] < 0 || chain[2] < 0) return;
    Rng r(12); Pose p; std::vector<mat4> m, before; f32 worst = 0, share = 0; for (int i = 0; i < 3000; i++) { pose_sample(s, whole_clip(s, i), r.range(0, 2), p); pose_to_model(s, p, before); m = before; const vec3 f = dir_from_yaw_pitch(r.range(-PI, PI), r.range(-1.2f, 1.2f)), t = dir_from_yaw_pitch(r.range(-PI, PI), r.range(-1.2f, 1.2f)); aim_chain(s, p, m, chain, f, t, 1); const quat d = quat_from_mat(m[chain[2]]) * conj(quat_from_mat(before[chain[2]])); worst = std::max(worst, length(rotate(d, f) - t)); const f32 whole = angle(quat_from_mat(before[chain[2]]), quat_from_mat(m[chain[2]])), one = angle(quat_from_mat(before[chain[0]]), quat_from_mat(m[chain[0]])); share = std::max(share, std::fabs(one - whole / 3)); }
    std::printf("  aiming the spine of %s: off by at most %.3f degrees, shares equal to %.2f degrees\n", s.name.c_str(), worst / DEG, share / DEG); CHECK(worst < .01f, "aim is not exact"); pose_bind(s, p); pose_to_model(s, p, m); aim_chain(s, p, m, chain, {0, 0, -1}, {0, 1, 0}, 1); aim_chain(s, p, m, chain, {0, 0, -1}, {0, 0, 1}, .5f); aim_chain(s, p, m, chain, {}, {NAN, 0, 0}, 1); CHECK(fine(m.back().pos()), "odd directions");
}
static void springs() {
    for (f32 dt : {1.f / 240, 1.f / 60, .1f, 1.f, 30.f}) for (f32 k : {5.f, 200.f, 9000.f}) for (f32 c : {0.f, 3.f, 2 * std::sqrt(k), 400.f}) { Spring s; f32 most = 0; for (int i = 0; i < 400; i++) { s.step(1, k, c, dt); most = std::max(most, std::fabs(s.x)); } CHECK(std::isfinite(s.x) && most < 2.05f, "spring k %.0f c %.0f dt %.3f grows to %g", k, c, dt, most); }
    Spring a, b; for (int i = 0; i < 60; i++) a.step(1, 120, 9, 1.f / 60); for (int i = 0; i < 10; i++) b.step(1, 120, 9, .1f); CHECK(std::fabs(a.x - b.x) < 1e-4f && std::fabs(a.v - b.v) < 1e-3f, "same result at any frame rate: %f %f", a.x, b.x);
}
static void changes(const Skeleton& s) {                    // no jump in position or speed when the clip changes
    if (s.clips.size() < 2) return;
    const i32 a = 0, b = (i32)std::min<size_t>(5, s.clips.size() - 1); Pose p, q, last; std::vector<mat4> m; PoseInertia in; const f32 dt = 1.f / 120; f32 worst = 0, usual = 0, plain = 0; vec3 w0, w1; const size_t bone = s.bones.size() / 2;
    for (int i = 0; i < 240; i++) { const bool second = i >= 100; if (i == 100) in.change(.25f); pose_sample(s, second ? b : a, second ? (i - 100) * dt : .3f + i * dt, p); if (i == 100 && !last.empty()) plain = angle(last[bone].r, p[bone].r); in.apply(p, dt); if (!last.empty()) { f32 step = 0; for (size_t k = 0; k < p.size(); k++) step = std::max(step, angle(last[k].r, p[k].r)); if (i >= 98 && i <= 104) worst = std::max(worst, step); else usual = std::max(usual, step); } last = p; if (i == 200) { pose_sample(s, b, 100 * dt, q); for (size_t k = 0; k < p.size(); k++) CHECK(angle(p[k].r, q[k].r) < 1e-3f, "the change never ends"); } }
    std::printf("  changing clips on %s: largest step per frame %.2f degrees at the change, %.2f elsewhere\n", s.name.c_str(), worst / DEG, usual / DEG); CHECK(worst < std::max(usual, .02f) * 1.6f, "jump at a clip change"); (void)plain; (void)w0; (void)w1;
}
static void speed(const Skeleton& s) {
    if (s.clips.size() < 2) return;
    Pose a, b, c; std::vector<mat4> m, skin(s.bones.size()); const auto mask = bone_mask_from(s, "spine_01", 2); const int n = 20000; f64 t = cpu(); f32 sink = 0;
    for (int i = 0; i < n; i++) { pose_sample(s, 0, i * .013f, a); pose_sample(s, 1, i * .011f, b); pose_blend(a, b, .3f); pose_to_model(s, a, m); model_to_skin(s, m, skin.data()); sink += skin.back().m[3][0]; } const f64 basic = (cpu() - t) / n * 1e6;
    const i32 chain[] = {s.find_bone("spine_01"), s.find_bone("spine_02"), s.find_bone("spine_03")}, u = s.find_bone("upperarm_l"), f = s.find_bone("forearm_l"), h = s.find_bone("hand_l"); t = cpu();
    for (int i = 0; i < n; i++) { pose_sample(s, 0, i * .013f, a); pose_sample(s, 1, i * .011f, b); pose_blend(a, b, .3f); pose_sample(s, 1, i * .02f, c); pose_blend_masked(a, c, .8f, mask); pose_add(a, b, .1f); pose_to_model(s, a, m); aim_chain(s, a, m, chain, {0, 0, -1}, dir_from_yaw_pitch(.4f, .2f), 1); ik_two_bone(s, a, m, u, f, h, {-.1f, 1.2f, -.5f}, {-.8f, .5f, 0}, 1); model_to_skin(s, m, skin.data()); sink += skin.back().m[3][0]; }
    std::printf("  %s, %zu bones: sample two clips, blend, palette %.2f us; with a masked layer, additive, aim and one arm ik %.2f us%s\n", s.name.c_str(), s.bones.size(), basic, (cpu() - t) / n * 1e6, sink == 12345.f ? "!" : ""); CHECK(basic < 25, "too slow");
}
// Skin that leaps in a single frame and stands nearly still before and after it: a clip that flickers. Only reported, for the makers of the clips.
static void flickers(const Skeleton& s, const char* mesh) {
    MeshData m; std::string e; std::vector<u8> f; if (!vfs_read(std::string("mesh/") + mesh + ".bfm", f) || !mesh_read(f, m, e) || m.skin.size() != m.verts.size()) return;
    std::vector<mat4> model, skin(s.bones.size()); Pose p; int found = 0;
    for (size_t c = 0; c < s.clips.size(); c++) {
        const Clip& k = s.clips[c]; const size_t n = k.frames; if ((k.flags & CLIP_ADDITIVE) || n < 5) continue; std::vector<std::vector<vec3>> v(n);
        for (size_t i = 0; i < n; i++) { pose_sample(s, (i32)c, (f32)i / k.fps, p); pose_to_model(s, p, model); model_to_skin(s, model, skin.data()); v[i].resize(m.verts.size() / 3); for (size_t q = 0; q < v[i].size(); q++) { const Vertex& a = m.verts[q * 3]; const auto& w = m.skin[q * 3]; vec3 x; for (int z = 0; z < 4; z++) if (w.weight[z] && w.joint[z] < skin.size()) x += mul_point(skin[w.joint[z]], {a.pos[0], a.pos[1], a.pos[2]}) * (w.weight[z] / 255.f); v[i][q] = x; } }
        for (size_t i = 2; i + 1 < n; i++) {
            f32 most = .025f, leap = 0; size_t at = 0; for (size_t q = 0; q < v[0].size(); q++) { const f32 d = dist(v[i][q], v[i - 1][q]), odd = d - 2 * std::max(dist(v[i - 1][q], v[i - 2][q]), dist(v[i + 1][q], v[i][q])); if (odd > most) { most = odd; leap = d; at = q; } }
            if (leap > 0) { if (!found++) std::printf("%s: clips that flicker\n", s.name.c_str()); std::printf("  %s, frame %zu of %zu: the skin at %s leaps %.0f mm\n", k.name.c_str(), i, n, s.bones[m.skin[at * 3].joint[0]].name.c_str(), leap * 1000); }
        }
    }
}
int main(int, char** argv) {
    files(argv[0]); springs(); const Skeleton s = small(); std::printf("small test skeleton\n"); poses(s); limbs(s, "upperarm_r", "forearm_r", "hand_r", {0, 0, 1}); aiming(s); changes(s);
    vfs_init(BF_DEV_DATA_DIR, nullptr); for (const char* n : {"human", "dog", "robodog", "fparms"}) if (vfs_exists(std::string("anim/") + n + ".bfs")) if (const Skeleton* k = skeleton_get(n)) { poses(*k); const bool dog = k->find_bone("scapula_l") >= 0; for (const char* side : {"l", "r"}) { auto b = [&](const char* x) { return std::string(x) + "_" + side; }; limbs(*k, b("upperarm").c_str(), b("forearm").c_str(), b("hand").c_str(), dog ? vec3{0, 0, 1} : vec3{0, -1, .4f}); limbs(*k, b("thigh").c_str(), b("calf").c_str(), b("foot").c_str(), {0, 0, -1}); } aiming(*k); changes(*k); speed(*k); }
    for (auto [n, mesh] : {std::pair{"human", "chr_base_tac"}, {"dog", "chr_dog"}, {"robodog", "chr_robodog"}}) if (const Skeleton* k = skeleton_get(n)) flickers(*k, mesh);
    std::printf(g_fail ? "anim: %d checks failed\n" : "anim ok\n", g_fail); return g_fail != 0;
}
