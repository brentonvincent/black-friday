// Black Friday - the box tree behind CollisionWorld and exact tests of moving points, circles and balls against turned boxes.
// Internal: used by src/phys and by game/nav.cpp. Everyone else uses phys.h.
#pragma once
#include "phys/phys.h"
#include <emmintrin.h>
namespace bf {

// Four-wide tree. Children and boxes are stored four at a time so SSE2 (always present on x86-64) tests them together.
struct CollisionWorld::Accel {
    static constexpr u32 LEAF = 1u << 31, EMPTY = ~0u;
    struct alignas(16) Node { f32 lo[3][4], hi[3][4]; u32 child[4], flags[4]; };                          // flags = union of everything below, to skip whole branches
    struct alignas(16) Leaf { f32 c[3][4], h[3][4], cs[4], sn[4]; u32 flags[4]; i32 index[4]; };          // unused lanes have index -1 and flags 0
    std::vector<Node> nodes; std::vector<Leaf> leaves; u32 count = 0;

    // Calls fn(leaf, lane) for every static box whose bounds touch b.
    template <class F> void visit(const aabb& b, F&& fn) const {
        if (nodes.empty()) return;
        const __m128 blo[3] = {_mm_set1_ps(b.lo.x), _mm_set1_ps(b.lo.y), _mm_set1_ps(b.lo.z)}, bhi[3] = {_mm_set1_ps(b.hi.x), _mm_set1_ps(b.hi.y), _mm_set1_ps(b.hi.z)};
        u32 stack[256]; int n = 0; stack[n++] = 0;
        while (n) {
            const Node& q = nodes[stack[--n]];
            __m128 in = _mm_and_ps(_mm_cmple_ps(_mm_load_ps(q.lo[0]), bhi[0]), _mm_cmpge_ps(_mm_load_ps(q.hi[0]), blo[0]));
            in = _mm_and_ps(in, _mm_and_ps(_mm_cmple_ps(_mm_load_ps(q.lo[1]), bhi[1]), _mm_cmpge_ps(_mm_load_ps(q.hi[1]), blo[1])));
            in = _mm_and_ps(in, _mm_and_ps(_mm_cmple_ps(_mm_load_ps(q.lo[2]), bhi[2]), _mm_cmpge_ps(_mm_load_ps(q.hi[2]), blo[2])));
            for (int m = _mm_movemask_ps(in); m; m &= m - 1) {
                const u32 c = q.child[__builtin_ctz((unsigned)m)];
                if (!(c & LEAF)) { stack[n++] = c; continue; }
                const Leaf& l = leaves[c & ~LEAF];
                for (int k = 0; k < 4 && l.index[k] >= 0; k++) fn(l, k);
            }
        }
    }
};

// Box space of a box turned by yaw: x' = x*c - z*s, z' = x*s + z*c, and back x = x'*c + z'*s, z = -x'*s + z'*c.
inline void to_box(f32 c, f32 s, f32 x, f32 z, f32& lx, f32& lz) { lx = x * c - z * s; lz = x * s + z * c; }
inline void from_box(f32 c, f32 s, f32 lx, f32 lz, f32& x, f32& z) { x = lx * c + lz * s; z = -lx * s + lz * c; }

inline aabb obb_bounds(const Obb& o) {
    const f32 c = std::fabs(std::cos(o.yaw)), s = std::fabs(std::sin(o.yaw)); const vec3 e{c * o.half.x + s * o.half.z, o.half.y, s * o.half.x + c * o.half.z};
    return {o.center - e, o.center + e};
}
inline bool finite3(vec3 v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }

inline bool tree_ready(const CollisionWorld& w) { return w.accel && w.accel->count == (u32)w.statics.size(); }

// One box as the movement code sees it: position and turn on the floor plan, and its height range.
struct Wall { f32 cx, cz, c, s, h[2], y0, y1; u32 user; i32 index; u8 flags; bool moving; };
// Collects the boxes with any of `any_flags` whose bounds touch b. Statics come from the tree (or one by one when build() was forgotten), moving boxes from the list.
inline void gather_walls(const CollisionWorld& w, const aabb& b, u8 any_flags, u32 ignore_user, bool moving_too, std::vector<Wall>& out) {
    out.clear();
    auto loose = [&](const Obb& o, i32 index, bool moving) {
        if (!(o.flags & any_flags) || (moving && ignore_user && o.user == ignore_user) || !finite3(o.center) || !std::isfinite(o.yaw)) return;
        const f32 r = std::sqrt(o.half.x * o.half.x + o.half.z * o.half.z);
        if (o.center.y - o.half.y > b.hi.y || o.center.y + o.half.y < b.lo.y || o.center.x - r > b.hi.x || o.center.x + r < b.lo.x || o.center.z - r > b.hi.z || o.center.z + r < b.lo.z) return;
        out.push_back({o.center.x, o.center.z, std::cos(o.yaw), std::sin(o.yaw), {o.half.x, o.half.z}, o.center.y - o.half.y, o.center.y + o.half.y, o.user, index, o.flags, moving});
    };
    if (tree_ready(w)) w.accel->visit(b, [&](const CollisionWorld::Accel::Leaf& l, int k) {
        if (l.flags[k] & any_flags) out.push_back({l.c[0][k], l.c[2][k], l.cs[k], l.sn[k], {l.h[0][k], l.h[2][k]}, l.c[1][k] - l.h[1][k], l.c[1][k] + l.h[1][k], 0, l.index[k], (u8)l.flags[k], false});
    });
    else for (size_t i = 0; i < w.statics.size(); i++) loose(w.statics[i], (i32)i, false);
    if (moving_too) for (size_t i = 0; i < w.dynamics.size(); i++) loose(w.dynamics[i], (i32)(w.statics.size() + i), true);
}

// Distance from a point to the box |x| <= h in N axes (box space). Outside: positive distance, n points from the box to the point. Inside: minus the depth to the nearest face, n = that face.
template <int N> inline f32 point_box(const f32* l, const f32* h, f32* n) {
    f32 g[N], d2 = 0, deep = -1e30f; int face = 0;
    for (int i = 0; i < N; i++) { const f32 a = std::fabs(l[i]) - h[i]; g[i] = a > 0 ? std::copysign(a, l[i]) : 0.f; d2 += g[i] * g[i]; if (a > deep) { deep = a; face = i; } }
    const f32 d = std::sqrt(d2);
    if (d > 1e-6f) { for (int i = 0; i < N; i++) n[i] = g[i] / d; return d; }
    for (int i = 0; i < N; i++) n[i] = 0.f;
    n[face] = l[face] < 0 ? -1.f : 1.f; return deep;
}

// First time t in [0, tmax] when the point l + d*t comes within r of the box |x| <= h (all in box space), N = 2 or 3 axes.
// The squared distance to a box is a convex, piecewise quadratic function of t; walking its pieces in order gives the exact answer for faces, edges and corners alike.
// Already within r at the start: t = 0 with the way out in n (the caller decides whether that counts).
template <int N> inline bool sweep_point_box(const f32* l, const f32* d, const f32* h, f32 r, f32 tmax, f32& t_hit, f32* n) {
    if (point_box<N>(l, h, n) <= r) { t_hit = 0; return true; }
    f32 ts[2 * N + 1]; int k = 0;
    for (int i = 0; i < N; i++) {
        if (std::fabs(d[i]) < 1e-12f) { if (std::fabs(l[i]) > h[i] + r) return false; continue; }
        const f32 inv = 1.f / d[i];
        for (f32 side : {-h[i], h[i]}) { const f32 t = (side - l[i]) * inv; if (t > 0 && t < tmax) { int j = k++; while (j > 0 && ts[j - 1] > t) { ts[j] = ts[j - 1]; j--; } ts[j] = t; } }
    }
    ts[k++] = tmax;
    f32 t0 = 0;
    for (int j = 0; j < k; j++) {
        const f32 t1 = ts[j], tm = .5f * (t0 + t1); f64 A = 0, B = 0, C = -(f64)r * r;
        for (int i = 0; i < N; i++) {
            const f32 x = l[i] + d[i] * tm; f64 a, b;
            if (x > h[i]) { a = d[i]; b = (f64)l[i] - h[i]; } else if (x < -h[i]) { a = -d[i]; b = -(f64)l[i] - h[i]; } else continue;
            A += a * a; B += a * b; C += b * b;
        }
        f32 t = -1.f;
        if (A <= 0) { if (C <= 0) t = t0; }
        else if (const f64 q = B * B - A * C; q >= 0) { const f64 e = std::sqrt(q), a = (-B - e) / A, b = (-B + e) / A; if (a <= (f64)t1 && b >= (f64)t0) t = std::max((f32)a, t0); }
        if (t >= 0) {
            t_hit = std::min(t, tmax); f32 p[N], m[N]; for (int i = 0; i < N; i++) p[i] = l[i] + d[i] * t_hit;
            if (point_box<N>(p, h, m) > 0 || r <= 0) for (int i = 0; i < N; i++) n[i] = m[i];
            return true;
        }
        t0 = t1;
    }
    return false;
}

// Distance on the floor plan from a point to a wall (negative inside), and the world direction that leads away from it.
inline f32 wall_distance(const Wall& w, f32 x, f32 z, f32& nx, f32& nz) {
    f32 l[2], n[2]; to_box(w.c, w.s, x - w.cx, z - w.cz, l[0], l[1]); const f32 d = point_box<2>(l, w.h, n); from_box(w.c, w.s, n[0], n[1], nx, nz); return d;
}
RayHit cast_solid_ball(const CollisionWorld& w, vec3 o, f32 r, vec3 dir, f32 tmax);                       // like sphere_cast, but against everything that stops bodies or bullets (collision.cpp)

// Can an upright cylinder of radius r, standing between heights y0 and y1, go straight from a to b past the static boxes that have any of `flags`? Leaving a wall it already touches is allowed.
bool cylinder_clear(const CollisionWorld& w, vec3 a, vec3 b, f32 r, f32 y0, f32 y1, u8 flags);

// Entry and exit of a ray through a turned box. Works for any direction length. n = world normal of the entry face.
inline bool ray_box(vec3 o, vec3 d, vec3 center, vec3 half, f32 c, f32 s, f32& t0, f32& t1, vec3& n) {
    f32 l[3], e[3]; to_box(c, s, o.x - center.x, o.z - center.z, l[0], l[2]); to_box(c, s, d.x, d.z, e[0], e[2]); l[1] = o.y - center.y; e[1] = d.y;
    t0 = -1e30f; t1 = 1e30f; int axis = 0;
    for (int i = 0; i < 3; i++) {
        if (std::fabs(e[i]) < 1e-12f) { if (std::fabs(l[i]) > half[i]) return false; continue; }
        const f32 inv = 1.f / e[i], mid = -l[i] * inv, w = half[i] * std::fabs(inv);
        if (mid - w > t0) { t0 = mid - w; axis = i; }
        t1 = std::min(t1, mid + w);
    }
    f32 m[3] = {0, 0, 0}; m[axis] = e[axis] > 0 ? -1.f : 1.f; n.y = m[1]; from_box(c, s, m[0], m[2], n.x, n.z);
    return t0 <= t1;
}
} // namespace bf
