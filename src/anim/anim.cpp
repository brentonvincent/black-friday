// Skeletons and clips from anim/*.bfs and *.bfa, poses, blending, inverse kinematics and springs. Files are checked completely before use.
#include "anim/anim.h"
#include <emmintrin.h>
#include <memory>
#include <mutex>
namespace bf {
// ---- loading ----
i32 Skeleton::find_bone(std::string_view n) const { for (size_t i = 0; i < bones.size(); i++) if (bones[i].name == n) return (i32)i; return -1; }
i32 Skeleton::find_clip(std::string_view n) const { for (size_t i = 0; i < clips.size(); i++) if (clips[i].name == n) return (i32)i; return -1; }

namespace {
constexpr u32 MAX_BONES = 512, MAX_CLIPS = 4096;
bool all_finite(const f32* v, size_t n, f32 limit) { for (size_t i = 0; i < n; i++) if (!(std::fabs(v[i]) <= limit)) return false; return true; }
std::string label(const char* s, size_t n) { std::string r(s, strnlen(s, n)); for (char& c : r) if ((unsigned char)c < 32 || c == 127) c = '?'; return r; }

bool read_bones(const std::string& name, Skeleton& s) {
    std::vector<u8> f; if (!vfs_read("anim/" + name + ".bfs", f)) { LOGE("anim: anim/%s.bfs is missing", name.c_str()); return false; }
    auto bad = [&](const char* why) { LOGE("anim: %s.bfs is damaged (%s)", name.c_str(), why); return false; };
    SkeletonHeader head; if (f.size() < sizeof head) return bad("too short");
    std::memcpy(&head, f.data(), sizeof head); const u32 n = head.bone_count; if (head.magic != BFS_MAGIC) return bad("not a skeleton of this version");
    if (n == 0 || n > MAX_BONES || f.size() != sizeof head + (size_t)n * sizeof(BoneRecord)) return bad("size does not match its bone count");
    s.bones.resize(n);
    for (u32 i = 0; i < n; i++) {
        BoneRecord r; std::memcpy(&r, f.data() + sizeof head + i * sizeof r, sizeof r); Bone& b = s.bones[i];
        if (r.parent < -1 || r.parent >= (i32)i) return bad("a bone comes before its parent");
        if (!all_finite(r.bind_t, 3, 1e4f) || !all_finite(r.bind_r, 4, 2.f) || !all_finite(r.inv_bind, 16, 1e5f)) return bad("numbers out of range");
        b.name = label(r.name, sizeof r.name); b.parent = r.parent; b.bind = {normalize(quat{r.bind_r[0], r.bind_r[1], r.bind_r[2], r.bind_r[3]}), {r.bind_t[0], r.bind_t[1], r.bind_t[2]}}; std::memcpy(b.inv_bind.m, r.inv_bind, sizeof r.inv_bind);
    }
    std::vector<mat4> stored(n); for (u32 i = 0; i < n; i++) stored[i] = s.bones[i].inv_bind;
    skeleton_finish(s); f32 off = 0; for (u32 i = 0; i < n; i++) off = std::max(off, length(mul_point(s.bind_model[i] * stored[i], {.1f, .2f, .3f}) - vec3{.1f, .2f, .3f}));
    if (off > .005f) LOGW("anim: %s.bfs: bind pose and inverse bind matrices disagree by %.1f mm; the bind pose is used", name.c_str(), off * 1000);
    return true;
}
bool read_clips(const std::string& name, Skeleton& s) {
    std::vector<u8> f; if (!vfs_read("anim/" + name + ".bfa", f)) { LOGW("anim: anim/%s.bfa is missing, %s stays in its bind pose", name.c_str(), name.c_str()); return true; }
    auto bad = [&](const char* why) { LOGE("anim: %s.bfa is damaged (%s)", name.c_str(), why); s.clips.clear(); return true; };         // the skeleton itself is still useful
    ClipFileHeader h; if (f.size() < sizeof h) return bad("too short");
    std::memcpy(&h, f.data(), sizeof h); const size_t n = s.bones.size(); if (h.magic != BFA_MAGIC) return bad("not a clip file of this version");
    if (h.bone_count != n) return bad("made for another skeleton");
    if (h.clip_count > MAX_CLIPS || f.size() < sizeof h + (size_t)h.clip_count * sizeof(ClipRecord)) return bad("impossible clip count");
    const size_t keys_at = sizeof h + (size_t)h.clip_count * sizeof(ClipRecord), frame = n * sizeof(BoneKey), frames = (f.size() - keys_at) / frame; if (frames * frame != f.size() - keys_at) return bad("cut off in the middle of a frame");
    for (u32 i = 0; i < h.clip_count; i++) {
        ClipRecord r; std::memcpy(&r, f.data() + sizeof h + i * sizeof r, sizeof r); const std::string id = label(r.name, sizeof r.name);
        if (r.frame_count == 0 || r.frame_count > frames || r.first_frame > frames - r.frame_count || !(r.fps >= 1.f && r.fps <= 1000.f) || !all_finite(&r.stride_m, 1, 1000.f)) { LOGE("anim: %s.bfa: clip \"%s\" is damaged and left out", name.c_str(), id.c_str()); continue; }
        Clip c; c.name = id; c.frames = r.frame_count; c.fps = r.fps; c.stride = r.stride_m; c.flags = r.flags; c.keys.resize((size_t)r.frame_count * n); bool ok = true;
        for (size_t k = 0; k < c.keys.size(); k++) {
            BoneKey q; std::memcpy(&q, f.data() + keys_at + ((size_t)r.first_frame * n + k) * sizeof q, sizeof q); ok &= all_finite(q.t, 3, 1e4f);
            quat g{q.r[0] / 32767.f, q.r[1] / 32767.f, q.r[2] / 32767.f, q.r[3] / 32767.f}; ok &= dot(g, g) > .25f; c.keys[k] = {normalize(g), {q.t[0], q.t[1], q.t[2]}};
        }
        if (!ok) { LOGE("anim: %s.bfa: clip \"%s\" has impossible keys and is left out", name.c_str(), id.c_str()); continue; }
        if (s.find_clip(id) >= 0) LOGW("anim: %s.bfa has two clips named \"%s\"", name.c_str(), id.c_str());
        s.clips.push_back(std::move(c));
    }
    return true;
}
} // namespace

void skeleton_finish(Skeleton& s) {
    s.bind_model.resize(s.bones.size());
    for (size_t i = 0; i < s.bones.size(); i++) { Bone& b = s.bones[i]; const mat4 l = mat_trs(b.bind.t, b.bind.r); s.bind_model[i] = b.parent >= 0 && b.parent < (i32)i ? s.bind_model[b.parent] * l : l; b.inv_bind = inverse_affine(s.bind_model[i]); }
}
const Skeleton* skeleton_get(std::string_view name) {
    static std::mutex lock; static std::vector<std::pair<std::string, std::unique_ptr<Skeleton>>> cache; std::lock_guard hold(lock);
    for (auto& c : cache) if (c.first == name) return c.second.get();
    const std::string id(name.substr(0, 64)); bool plain = !id.empty(); for (char c : id) plain &= std::isalnum((unsigned char)c) || c == '_' || c == '-';
    auto s = std::make_unique<Skeleton>(); s->name = id;
    if (!plain || !read_bones(id, *s) || !read_clips(id, *s)) s.reset(); else LOGI("anim: %s, %zu bones, %zu clips", id.c_str(), s->bones.size(), s->clips.size());
    cache.emplace_back(std::string(name), std::move(s)); return cache.back().second.get();
}

// ---- poses ----
namespace {
// A bone transform is 7 floats: rotation xyzw, then translation. Read as two overlapping groups of four (xyzw and w+t) it never touches memory outside.
static_assert(sizeof(BoneXf) == 28);
inline __m128 load_r(const BoneXf& b) { return _mm_loadu_ps(&b.r.x); }
inline __m128 load_t(const BoneXf& b) { return _mm_loadu_ps(&b.r.w); }
inline __m128 dot4(__m128 a, __m128 b) { __m128 m = _mm_mul_ps(a, b), s = _mm_add_ps(m, _mm_movehl_ps(m, m)); s = _mm_add_ss(s, _mm_shuffle_ps(s, s, 1)); return _mm_shuffle_ps(s, s, 0); }
inline void store(BoneXf& o, __m128 r, __m128 t) {
    const __m128 l = dot4(r, r); _mm_storeu_ps(&o.r.w, t);
    if (_mm_cvtss_f32(l) > 1e-12f) _mm_storeu_ps(&o.r.x, _mm_div_ps(r, _mm_sqrt_ps(l))); else o.r = {};
}
inline void mix(const BoneXf& a, const BoneXf& b, f32 w, BoneXf& o) {
    const __m128 ra = load_r(a), rb = load_r(b), ta = load_t(a), tb = load_t(b), k = _mm_set1_ps(w), flip = _mm_and_ps(dot4(ra, rb), _mm_set1_ps(-0.f));     // the shorter way round
    store(o, _mm_add_ps(ra, _mm_mul_ps(_mm_sub_ps(_mm_xor_ps(rb, flip), ra), k)), _mm_add_ps(ta, _mm_mul_ps(_mm_sub_ps(tb, ta), k)));
}
// a * b for matrices whose last row is 0 0 0 1.
inline void mul_affine(const mat4& a, const mat4& b, mat4& o) {
    const __m128 c0 = _mm_loadu_ps(a.m[0]), c1 = _mm_loadu_ps(a.m[1]), c2 = _mm_loadu_ps(a.m[2]), c3 = _mm_loadu_ps(a.m[3]); __m128 r[4];
    for (int c = 0; c < 4; c++) r[c] = _mm_add_ps(_mm_add_ps(_mm_mul_ps(c0, _mm_set1_ps(b.m[c][0])), _mm_mul_ps(c1, _mm_set1_ps(b.m[c][1]))), _mm_mul_ps(c2, _mm_set1_ps(b.m[c][2])));
    r[3] = _mm_add_ps(r[3], c3); for (int c = 0; c < 4; c++) _mm_storeu_ps(o.m[c], r[c]);
}
inline void local_matrix(const BoneXf& b, mat4& m) {
    const f32 x = b.r.x, y = b.r.y, z = b.r.z, w = b.r.w, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, yy = y * y2, zz = z * z2, xy = x * y2, xz = x * z2, yz = y * z2, wx = w * x2, wy = w * y2, wz = w * z2;
    m.m[0][0] = 1 - yy - zz; m.m[0][1] = xy + wz; m.m[0][2] = xz - wy; m.m[0][3] = 0; m.m[1][0] = xy - wz; m.m[1][1] = 1 - xx - zz; m.m[1][2] = yz + wx; m.m[1][3] = 0;
    m.m[2][0] = xz + wy; m.m[2][1] = yz - wx; m.m[2][2] = 1 - xx - yy; m.m[2][3] = 0; m.m[3][0] = b.t.x; m.m[3][1] = b.t.y; m.m[3][2] = b.t.z; m.m[3][3] = 1;
}
inline bool valid(const Skeleton& s, const Pose& p, const std::vector<mat4>& m, i32 b) { return b >= 0 && b < (i32)s.bones.size() && p.size() == s.bones.size() && m.size() == s.bones.size(); }
quat parent_rot(const Skeleton& s, const std::vector<mat4>& m, i32 b) { const i32 p = s.bones[b].parent; return p >= 0 ? quat_from_mat(m[p]) : quat{}; }
} // namespace

void pose_bind(const Skeleton& s, Pose& out) { out.resize(s.bones.size()); for (size_t i = 0; i < out.size(); i++) out[i] = s.bones[i].bind; }

void pose_sample(const Skeleton& s, i32 ci, f32 time, Pose& out) {
    const size_t n = s.bones.size(); if (ci < 0 || ci >= (i32)s.clips.size() || s.clips[ci].frames == 0 || s.clips[ci].keys.size() < n * s.clips[ci].frames) { pose_bind(s, out); return; }
    const Clip& c = s.clips[ci]; const f32 len = c.duration(); out.resize(n); if (!std::isfinite(time)) time = 0;
    if ((c.flags & CLIP_LOOP) && len > 0) { time = std::fmod(time, len); if (time < 0) time += len; }
    const f32 at = clampf(time * c.fps, 0.f, (f32)(c.frames - 1)); const u32 i = std::min((u32)at, c.frames - 1), j = std::min(i + 1, c.frames - 1); const f32 k = at - (f32)i; const BoneXf *a = &c.keys[i * n], *b = &c.keys[j * n];
    if (k < 1e-4f) { std::copy(a, a + n, out.begin()); return; }
    for (size_t q = 0; q < n; q++) mix(a[q], b[q], k, out[q]);
}
void pose_blend(Pose& a, const Pose& b, f32 w) { if (w <= 0) return; for (size_t i = 0, n = std::min(a.size(), b.size()); i < n; i++) mix(a[i], b[i], w, a[i]); }
void pose_blend_masked(Pose& a, const Pose& b, f32 w, std::span<const f32> mask) { for (size_t i = 0, n = std::min({a.size(), b.size(), mask.size()}); i < n; i++) if (const f32 k = w * mask[i]; k > 0) mix(a[i], b[i], k, a[i]); }
void pose_add(Pose& a, const Pose& d, f32 w) {
    if (w == 0) return;
    for (size_t i = 0, n = std::min(a.size(), d.size()); i < n; i++) { const quat q = d[i].r; const f32 s = q.w < 0 ? -w : w; a[i].r = normalize(a[i].r * normalize(quat{q.x * s, q.y * s, q.z * s, 1 + (q.w * (q.w < 0 ? -1.f : 1.f) - 1) * w})); a[i].t += d[i].t * w; }
}
std::vector<f32> bone_mask_from(const Skeleton& s, std::string_view root, f32 falloff) {
    std::vector<f32> m(s.bones.size(), 0.f); const i32 r = s.find_bone(root); if (r < 0) return m;
    std::vector<int> depth(s.bones.size(), -1); depth[r] = 0; for (size_t i = r + 1; i < s.bones.size(); i++) if (const i32 p = s.bones[i].parent; p >= 0 && depth[p] >= 0) depth[i] = depth[p] + 1;
    for (size_t i = 0; i < m.size(); i++) if (depth[i] >= 0) m[i] = falloff > 0 ? std::min(1.f, (f32)(depth[i] + 1) / (falloff + 1)) : 1.f;
    return m;
}
void pose_to_model(const Skeleton& s, const Pose& p, std::vector<mat4>& model) {
    const size_t n = std::min(s.bones.size(), p.size()); model.resize(s.bones.size()); mat4 l;
    for (size_t i = 0; i < n; i++) { if (const i32 q = s.bones[i].parent; q >= 0) { local_matrix(p[i], l); mul_affine(model[q], l, model[i]); } else local_matrix(p[i], model[i]); }
}
void pose_to_model(const Skeleton& s, const Pose& p, std::vector<mat4>& model, i32 from) {
    if (!valid(s, p, model, from)) return;
    static thread_local std::vector<u8> touched; touched.assign(s.bones.size(), 0); mat4 l;
    for (size_t i = (size_t)from; i < s.bones.size(); i++) { const i32 q = s.bones[i].parent; if ((i32)i != from && !(q >= from && touched[q])) continue; touched[i] = 1; local_matrix(p[i], l); if (q >= 0) mul_affine(model[q], l, model[i]); else model[i] = l; }
}
void model_to_skin(const Skeleton& s, const std::vector<mat4>& model, mat4* out) { for (size_t i = 0, n = std::min(s.bones.size(), model.size()); i < n; i++) mul_affine(model[i], s.bones[i].inv_bind, out[i]); }

// ---- inverse kinematics ----
void ik_two_bone(const Skeleton& s, Pose& p, std::vector<mat4>& model, i32 upper, i32 mid, i32 end, vec3 target, vec3 pole, f32 w, const quat* end_rot) {
    if (!valid(s, p, model, upper) || !valid(s, p, model, mid) || !valid(s, p, model, end) || !(w > 0) || !std::isfinite(length2(target)) || !std::isfinite(length2(pole))) return;
    w = std::min(w, 1.f); const vec3 a = model[upper].pos(), b = model[mid].pos(), c = model[end].pos(); const f32 l1 = dist(a, b), l2 = dist(b, c); if (l1 < 1e-5f || l2 < 1e-5f) return;
    const quat ru = quat_from_mat(model[upper]), rm = quat_from_mat(model[mid]);
    vec3 to = target - a; f32 d = length(to); to = d > 1e-5f ? to / d : normalize(c - a);
    // Close to full stretch the reach eases off, so the elbow does not snap straight.
    const f32 full = l1 + l2, soft = full * .97f, room = full * .9995f - soft; if (d > soft) d = soft + room * (1 - std::exp(-(d - soft) / room));
    d = std::max(d, std::fabs(l1 - l2) * 1.001f + 1e-4f);
    vec3 side = pole - a; side = side - to * dot(side, to); if (length(side) < 1e-4f * full) { side = b - a; side = side - to * dot(side, to); } if (length(side) < 1e-5f) side = std::fabs(to.y) < .9f ? cross(cross(to, {0, 1, 0}), to) : cross(cross(to, {1, 0, 0}), to);
    side = normalize(side); const f32 cs = clampf((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1.f, 1.f), sn = std::sqrt(1 - cs * cs); const vec3 elbow = a + to * (l1 * cs) + side * (l1 * sn), tip = a + to * d;
    // The joint is a hinge: its axis has to end up at right angles to the new plane. The axis comes from the present bend; the straighter the limb, the more the bind pose decides (without a jump in between).
    const vec3 u0 = (b - a) / l1, v0 = (c - b) / l2; vec3 axis = cross(u0, v0);
    if (const f32 bend = length(axis); bend < .16f && s.bind_model.size() == s.bones.size()) {
        const vec3 A = s.bind_model[upper].pos(), B = s.bind_model[mid].pos(), C = s.bind_model[end].pos(), h = cross(normalize(B - A), normalize(C - B));
        if (length(h) > .01f) { const f32 k = sat((bend - .04f) / .12f), own = k * k * (3 - 2 * k); axis = rotate(ru, rotate(conj(quat_from_mat(s.bind_model[upper])), normalize(h))) * (1 - own) + (bend > 1e-6f ? axis / bend : vec3{}) * own; }
    }
    const vec3 u1 = normalize(elbow - a), v1 = normalize(tip - elbow), n1 = normalize(cross(to, side)) * -1.f;      // cross(upper, lower) of the new shape points along -(to x side)
    auto turn = [](vec3 d0, vec3 n0, vec3 d1, vec3 nn) {    // rotation that takes direction d0 to d1 and the hinge n0 to nn
        n0 = normalize(n0 - d0 * dot(n0, d0)); nn = normalize(nn - d1 * dot(nn, d1)); if (length2(n0) < .5f || length2(nn) < .5f) return quat_from_to(d0, d1);
        const vec3 b0 = cross(d0, n0), b1 = cross(d1, nn); mat4 m; for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) m.m[j][i] = d1[i] * d0[j] + nn[i] * n0[j] + b1[i] * b0[j]; return quat_from_mat(m);
    };
    const quat nu = turn(u0, axis, u1, n1) * ru, nm = turn(v0, axis, v1, n1) * rm, ne = end_rot ? normalize(*end_rot) : nm * p[end].r;
    p[upper].r = nlerp(p[upper].r, normalize(conj(parent_rot(s, model, upper)) * nu), w);
    if (s.bones[mid].parent == upper && s.bones[end].parent == mid) { p[mid].r = nlerp(p[mid].r, normalize(conj(nu) * nm), w); if (end_rot) p[end].r = nlerp(p[end].r, normalize(conj(nm) * ne), w); pose_to_model(s, p, model, upper); }
    else {                                                  // twist bones in between: bring the chain up to date step by step
        pose_to_model(s, p, model, upper); p[mid].r = nlerp(p[mid].r, normalize(conj(parent_rot(s, model, mid)) * nm), w); pose_to_model(s, p, model, mid);
        if (end_rot) { p[end].r = nlerp(p[end].r, normalize(conj(parent_rot(s, model, end)) * ne), w); pose_to_model(s, p, model, end); }
    }
}
void aim_chain(const Skeleton& s, Pose& p, std::vector<mat4>& model, std::span<const i32> bones, vec3 from, vec3 to, f32 w) {
    size_t n = 0; for (i32 b : bones) n += valid(s, p, model, b);
    from = normalize(from); to = normalize(to); if (!n || !(w > 0) || !(length2(from) > .5f) || !(length2(to) > .5f)) return;
    // Yaw about the vertical, then pitch about the level axis of the new direction: a leaning-free turn. Straight up or down has no yaw, there the shortest turn is right.
    quat q; const f32 hf = std::sqrt(from.x * from.x + from.z * from.z), ht = std::sqrt(to.x * to.x + to.z * to.z);
    if (hf > .05f && ht > .05f) { const f32 yaw = wrap_pi(yaw_from_dir(to) - yaw_from_dir(from)), pitch = std::atan2(to.y, ht) - std::atan2(from.y, hf); q = quat_axis(cross({to.x / ht, 0, to.z / ht}, {0, 1, 0}), pitch) * quat_yaw(yaw); } else q = quat_from_to(from, to);
    if (q.w < 0) q = {-q.x, -q.y, -q.z, -q.w};
    const f32 share = std::min(w, 1.f) / (f32)n, half = std::acos(clampf(q.w, -1.f, 1.f)), sn = std::sin(half); if (sn < 1e-6f) return;
    const f32 k = std::sin(half * share) / sn; const quat part{q.x * k, q.y * k, q.z * k, std::cos(half * share)};
    // Turning each bone by the same model-space rotation adds up exactly, whatever hangs in between: local' = parent^-1 * part * parent * local, with the parent as it was.
    i32 first = -1; for (i32 b : bones) if (valid(s, p, model, b)) { const quat r = parent_rot(s, model, b); p[b].r = normalize(conj(r) * part * r * p[b].r); first = first < 0 ? b : std::min(first, b); }
    pose_to_model(s, p, model, first);
}

// ---- springs ----
// The exact solution of x'' = -stiffness * (x - target) - damping * x' for the step, in all three cases.
static void spring_step(f32& x, f32& v, f32 target, f32 k, f32 c, f32 dt) {
    if (!(dt > 0) || !(k > 0)) return;
    if (!std::isfinite(x) || !std::isfinite(v)) { x = target; v = 0; return; }
    const f32 y = x - target, a = c * .5f, q = k - a * a, e = std::exp(-a * dt);
    if (q > 1e-4f * k) { const f32 o = std::sqrt(q), cs = std::cos(o * dt), sn = std::sin(o * dt), b = (v + a * y) / o; x = target + e * (y * cs + b * sn); v = e * (v * cs - (a * b + o * y) * sn); }
    else if (q < -1e-4f * k) { const f32 o = std::sqrt(-q), r1 = -a + o, r2 = -a - o, c1 = (v - r2 * y) / (r1 - r2), c2 = y - c1, e1 = c1 * std::exp(r1 * dt), e2 = c2 * std::exp(r2 * dt); x = target + e1 + e2; v = r1 * e1 + r2 * e2; }
    else { const f32 b = v + a * y; x = target + (y + b * dt) * e; v = (v - a * b * dt) * e; }
}
void Spring::step(f32 target, f32 stiffness, f32 damping, f32 dt) { spring_step(x, v, target, stiffness, damping, dt); }
void Spring3::step(vec3 target, f32 stiffness, f32 damping, f32 dt) { for (int i = 0; i < 3; i++) spring_step(x[i], v[i], target[i], stiffness, damping, dt); }

// ---- changing clips ----
namespace {
vec3 turn_vector(quat q) { if (q.w < 0) q = {-q.x, -q.y, -q.z, -q.w}; const f32 s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z); const f32 k = s > 1e-6f ? 2 * std::atan2(s, q.w) / s : 2.f; return {q.x * k, q.y * k, q.z * k}; }     // axis * angle
quat turn_from(vec3 v) { const f32 a = length(v); const f32 k = a > 1e-6f ? std::sin(a * .5f) / a : .5f; return normalize(quat{v.x * k, v.y * k, v.z * k, std::cos(a * .5f)}); }
}
void PoseInertia::apply(Pose& p, f32 dt) {
    const size_t n = p.size();
    if (ask > 0 && last.size() == n) {                      // remember how far the shown pose is from the new clip, and how fast it was moving
        off.resize(n); const bool moving = before.size() == n && last_dt > 1e-5f; const f32 inv = moving ? 1.f / last_dt : 0.f, cap = 3.f / ask;
        for (size_t i = 0; i < n; i++) {
            Offset& o = off[i]; o.r = turn_vector(last[i].r * conj(p[i].r)); o.t = last[i].t - p[i].t; o.r_v = moving ? turn_vector(last[i].r * conj(before[i].r)) * inv : vec3{}; o.t_v = moving ? (last[i].t - before[i].t) * inv : vec3{};
            // Momentum may carry on a little, but never so much that the offset grows a lot.
            const f32 rl = length(o.r_v), rm = cap * (length(o.r) + .15f), tl = length(o.t_v), tm = cap * (length(o.t) + .01f); if (rl > rm) o.r_v *= rm / rl; if (tl > tm) o.t_v *= tm / tl;
        }
        span = left = ask;
    } else if (ask > 0) left = 0;
    ask = 0;
    if (left > 0 && off.size() == n) {
        left = std::max(0.f, left - std::max(dt, 0.f)); const f32 x = 1 - left / span, t = span - left, y = 1 - x, fall = y * y * y * (1 + 3 * x + 6 * x * x), run = t * y * y * y * (1 + 3 * x);      // quintics that reach 0 with no speed and no acceleration; they start with value 1 / slope 0 and value 0 / slope 1
        for (size_t i = 0; i < n; i++) { p[i].r = normalize(turn_from(off[i].r * fall + off[i].r_v * run) * p[i].r); p[i].t += off[i].t * fall + off[i].t_v * run; }
    }
    before.swap(last); last = p; last_dt = dt;
}
} // namespace bf
