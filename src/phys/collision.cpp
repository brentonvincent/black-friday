// Collision world: a four-wide box tree over the statics (built once) and a plain list of moving boxes (rebuilt every tick).
#include "phys/accel.h"
namespace bf {
using Accel = CollisionWorld::Accel;
namespace {
f32 half_area(const aabb& b) { const vec3 e = b.hi - b.lo; return e.x * e.y + e.y * e.z + e.z * e.x; }

struct Builder {
    const std::vector<Obb>& boxes; const std::vector<aabb>& bounds; std::vector<u32>& ix; Accel& out; std::vector<f32> suffix;
    struct Range { u32 first, count; aabb box; };
    aabb range_box(u32 first, u32 count) const { aabb b; for (u32 i = 0; i < count; i++) b.add(bounds[ix[first + i]]); return b; }
    // Splits where the surface area heuristic says rays will do the least work. Very deep or unsplittable ranges are halved, so a hostile map cannot build a degenerate tree.
    void split(Range& a, Range& b, int depth) {
        const u32 first = a.first, n = a.count; int best_axis = -1; u32 best_at = n / 2; f32 best = 1e30f;
        auto sort_by = [&](int ax) { std::sort(ix.begin() + first, ix.begin() + first + n, [&](u32 p, u32 q) { const f32 u = bounds[p].lo[ax] + bounds[p].hi[ax], v = bounds[q].lo[ax] + bounds[q].hi[ax]; return u != v ? u < v : p < q; }); };
        int last = -1;
        if (depth < 24) for (int ax = 0; ax < 3; ax++) {
            sort_by(ax); last = ax; aabb acc;
            for (u32 i = n; i-- > 1;) { acc.add(bounds[ix[first + i]]); suffix[i] = half_area(acc); }
            acc = aabb{};
            for (u32 i = 1; i < n; i++) {
                acc.add(bounds[ix[first + i - 1]]);
                const f32 cost = half_area(acc) * (f32)((i + 3) / 4) + suffix[i] * (f32)((n - i + 3) / 4);
                if (cost < best) { best = cost; best_axis = ax; best_at = i; }
            }
        }
        if (best_axis < 0) { const vec3 e = a.box.hi - a.box.lo; best_axis = e.x > e.z ? 0 : 2; best_at = n / 2; }
        if (best_axis != last) sort_by(best_axis);
        b = {first + best_at, n - best_at, range_box(first + best_at, n - best_at)}; a = {first, best_at, range_box(first, best_at)};
    }
    u32 leaf(const Range& r) {
        Accel::Leaf l; std::memset(&l, 0, sizeof l);
        for (int k = 0; k < 4; k++) { l.index[k] = -1; l.cs[k] = 1.f; for (int a = 0; a < 3; a++) { l.c[a][k] = 1e18f; l.h[a][k] = 0.f; } }
        for (u32 k = 0; k < r.count; k++) {
            const u32 id = ix[r.first + k]; const Obb& o = boxes[id]; l.index[k] = (i32)id; l.flags[k] = o.flags; l.cs[k] = std::cos(o.yaw); l.sn[k] = std::sin(o.yaw);
            for (int a = 0; a < 3; a++) { l.c[a][k] = o.center[a]; l.h[a][k] = o.half[a]; }
        }
        out.leaves.push_back(l); return (u32)(out.leaves.size() - 1) | Accel::LEAF;
    }
    u32 node(const Range& all, int depth) {
        Range r[4] = {all}; int k = 1;
        while (k < 4) {
            int pick = -1; f32 most = -1.f;
            for (int i = 0; i < k; i++) if (r[i].count > 4 && half_area(r[i].box) > most) { most = half_area(r[i].box); pick = i; }
            if (pick < 0) break;
            split(r[pick], r[k], depth); k++;
        }
        const u32 id = (u32)out.nodes.size(); out.nodes.emplace_back();
        Accel::Node q; std::memset(&q, 0, sizeof q);
        for (int i = 0; i < 4; i++) {
            q.child[i] = Accel::EMPTY; for (int a = 0; a < 3; a++) { q.lo[a][i] = 1e30f; q.hi[a][i] = -1e30f; }
            if (i >= k) continue;
            q.child[i] = r[i].count <= 4 ? leaf(r[i]) : node(r[i], depth + 1);
            for (u32 j = 0; j < r[i].count; j++) q.flags[i] |= boxes[ix[r[i].first + j]].flags;
            for (int a = 0; a < 3; a++) { q.lo[a][i] = r[i].box.lo[a] - .001f; q.hi[a][i] = r[i].box.hi[a] + .001f; }   // a little slack so rounding never hides a box
        }
        out.nodes[id] = q; return id;
    }
};

// Which boxes a query looks at: all bits of `all` set, and at least one bit of `any` (0 = do not care).
struct Filter { u32 all, any; bool ok(u32 f) const { return (f & all) == all && (!any || (f & any)); } };

struct Ray4 {
    __m128 o[3], d[3], inv[3]; int neg[3]; vec3 ro, rd;
    static __m128 safe_inv(__m128 v) { const __m128 sign = _mm_and_ps(v, _mm_set1_ps(-0.f)); return _mm_or_ps(_mm_div_ps(_mm_set1_ps(1.f), _mm_max_ps(_mm_andnot_ps(_mm_set1_ps(-0.f), v), _mm_set1_ps(1e-12f))), sign); }
    Ray4(vec3 ro_, vec3 rd_) : ro(ro_), rd(rd_) { for (int a = 0; a < 3; a++) { o[a] = _mm_set1_ps(ro[a]); d[a] = _mm_set1_ps(rd[a]); inv[a] = safe_inv(d[a]); neg[a] = std::signbit(rd[a]); } }
};
// Children whose bounds, grown by `grow`, are crossed before `best`. Fills their entry times.
struct Grow { __m128 v[3]; Grow(f32 xz, f32 y) : v{_mm_set1_ps(xz), _mm_set1_ps(y), _mm_set1_ps(xz)} {} };
inline int hit_children(const Accel::Node& q, const Ray4& r, const Grow& grow, __m128 best, __m128& tn) {
    __m128 n[3], f[3];
    for (int a = 0; a < 3; a++) {
        const __m128 lo = _mm_sub_ps(_mm_load_ps(q.lo[a]), grow.v[a]), hi = _mm_add_ps(_mm_load_ps(q.hi[a]), grow.v[a]);
        n[a] = _mm_mul_ps(_mm_sub_ps(r.neg[a] ? hi : lo, r.o[a]), r.inv[a]); f[a] = _mm_mul_ps(_mm_sub_ps(r.neg[a] ? lo : hi, r.o[a]), r.inv[a]);
    }
    tn = _mm_max_ps(_mm_max_ps(n[0], n[1]), _mm_max_ps(n[2], _mm_setzero_ps())); const __m128 tf = _mm_min_ps(_mm_min_ps(f[0], f[1]), _mm_min_ps(f[2], best));
    return _mm_movemask_ps(_mm_cmple_ps(tn, tf));
}
// Entry and exit times of the ray for the four boxes of a leaf, each grown by `grow`.
inline void hit_boxes(const Accel::Leaf& l, const Ray4& r, const Grow& grow, __m128& tn, __m128& tf) {
    const __m128 c = _mm_load_ps(l.cs), s = _mm_load_ps(l.sn), x = _mm_sub_ps(r.o[0], _mm_load_ps(l.c[0])), y = _mm_sub_ps(r.o[1], _mm_load_ps(l.c[1])), z = _mm_sub_ps(r.o[2], _mm_load_ps(l.c[2]));
    const __m128 lx = _mm_sub_ps(_mm_mul_ps(x, c), _mm_mul_ps(z, s)), lz = _mm_add_ps(_mm_mul_ps(x, s), _mm_mul_ps(z, c));
    const __m128 ix = Ray4::safe_inv(_mm_sub_ps(_mm_mul_ps(r.d[0], c), _mm_mul_ps(r.d[2], s))), iz = Ray4::safe_inv(_mm_add_ps(_mm_mul_ps(r.d[0], s), _mm_mul_ps(r.d[2], c)));
    const __m128 abs = _mm_set1_ps(-0.f), zero = _mm_setzero_ps();
    const __m128 mx = _mm_mul_ps(_mm_sub_ps(zero, lx), ix), my = _mm_mul_ps(_mm_sub_ps(zero, y), r.inv[1]), mz = _mm_mul_ps(_mm_sub_ps(zero, lz), iz);
    const __m128 wx = _mm_mul_ps(_mm_add_ps(_mm_load_ps(l.h[0]), grow.v[0]), _mm_andnot_ps(abs, ix)), wy = _mm_mul_ps(_mm_add_ps(_mm_load_ps(l.h[1]), grow.v[1]), _mm_andnot_ps(abs, r.inv[1])), wz = _mm_mul_ps(_mm_add_ps(_mm_load_ps(l.h[2]), grow.v[2]), _mm_andnot_ps(abs, iz));
    tn = _mm_max_ps(_mm_max_ps(_mm_sub_ps(mx, wx), _mm_sub_ps(my, wy)), _mm_sub_ps(mz, wz)); tf = _mm_min_ps(_mm_min_ps(_mm_add_ps(mx, wx), _mm_add_ps(my, wy)), _mm_add_ps(mz, wz));
}
// Walks the tree front to back. leaf_fn(leaf, best) may lower best; returning true ends the walk.
template <class F> void walk(const Accel& a, const Ray4& r, const Grow& g, const Filter& flt, f32& best, F&& leaf_fn) {
    if (a.nodes.empty()) return;
    struct Item { u32 id; f32 t; } stack[128]; int n = 0; stack[n++] = {0, 0.f};
    while (n) {
        const Item it = stack[--n]; if (it.t > best) continue;
        if (it.id & Accel::LEAF) { if (leaf_fn(a.leaves[it.id & ~Accel::LEAF], best)) return; continue; }
        const Accel::Node& q = a.nodes[it.id]; __m128 tn; const int base = n;
        int m = hit_children(q, r, g, _mm_set1_ps(best), tn); if (!m) continue;
        alignas(16) f32 t[4]; _mm_store_ps(t, tn);
        for (; m; m &= m - 1) {
            const int k = __builtin_ctz((unsigned)m); if (!flt.ok(q.flags[k])) continue;
            int j = n++; while (j > base && stack[j - 1].t < t[k]) { stack[j] = stack[j - 1]; j--; }    // nearest child ends up on top
            stack[j] = {q.child[k], t[k]};
        }
    }
}
// Without an up-to-date tree (someone forgot build()) every box is tested: slow but right.
template <class F> void each_loose(const CollisionWorld& w, F&& fn) {
    if (!tree_ready(w)) for (size_t i = 0; i < w.statics.size(); i++) fn(w.statics[i], (i32)i);
    for (size_t i = 0; i < w.dynamics.size(); i++) fn(w.dynamics[i], (i32)(w.statics.size() + i));
}
// Cheap test before the trigonometry: does the ray pass within reach of the ball around the box?
bool near_ray(const Obb& b, vec3 o, vec3 d, f32 inv_len2, f32 tmax, f32 grow) {
    const vec3 m = b.center - o; const f32 t = clampf(dot(m, d) * inv_len2, 0.f, tmax), r = length(b.half) + grow; return length2(m - d * t) <= r * r;
}
void fill(RayHit& h, const CollisionWorld& w, i32 index) { const Obb& b = w.box(index); h.hit = true; h.index = index; h.surface = b.surface; h.flags = b.flags; h.user = b.user; }

bool sweep_ball(const Obb& b, f32 c, f32 s, vec3 o, f32 r, vec3 dir, f32 tmax, f32& t, vec3& n) {
    f32 l[3], d[3], m[3]; to_box(c, s, o.x - b.center.x, o.z - b.center.z, l[0], l[2]); to_box(c, s, dir.x, dir.z, d[0], d[2]); l[1] = o.y - b.center.y; d[1] = dir.y;
    if (!sweep_point_box<3>(l, d, &b.half.x, r, tmax, t, m)) return false;
    if (t <= 0 && d[0] * m[0] + d[1] * m[1] + d[2] * m[2] >= 0) return false;               // touching but moving along or away
    n.y = m[1]; from_box(c, s, m[0], m[2], n.x, n.z); return true;
}
} // namespace

void CollisionWorld::build() {
    auto a = std::make_shared<Accel>(); bounds = aabb{}; a->count = (u32)statics.size();
    std::vector<aabb> bb(statics.size()); std::vector<u32> ix; ix.reserve(statics.size()); u32 bad = 0;
    for (u32 i = 0; i < (u32)statics.size(); i++) {
        Obb& o = statics[i]; o.half = vmax(o.half, vec3{0, 0, 0});
        if (!finite3(o.center) || !finite3(o.half) || !std::isfinite(o.yaw) || length2(o.center) > 1e12f || length2(o.half) > 1e12f) { bad++; continue; }
        bb[i] = obb_bounds(o); bounds.add(bb[i]); ix.push_back(i);
    }
    if (bad) LOGW("collision: %u boxes with impossible sizes were left out", bad);
    if (!bounds.valid()) bounds = {{0, 0, 0}, {0, 0, 0}};
    if (!ix.empty()) { Builder b{statics, bb, ix, *a, std::vector<f32>(ix.size() + 1)}; b.node({0, (u32)ix.size(), b.range_box(0, (u32)ix.size())}, 0); }
    accel = std::move(a);                                   // never edit a shared tree: copies of this world may still use the old one
}

RayHit CollisionWorld::ray(vec3 o, vec3 dir, f32 tmax, u8 need, u32 ignore) const {
    RayHit h; const f32 len2 = length2(dir); if (!(len2 > 0) || !(tmax > 0) || !finite3(o)) return h;
    const Filter flt{need, 0}; f32 best = tmax; i32 index = -1;
    if (tree_ready(*this)) {
        const Ray4 r(o, dir);
        walk(*accel, r, Grow(0, 0), flt, best, [&](const Accel::Leaf& l, f32& b) {
            __m128 tn, tf; hit_boxes(l, r, Grow(0, 0), tn, tf);
            int m = _mm_movemask_ps(_mm_and_ps(_mm_and_ps(_mm_cmple_ps(tn, tf), _mm_cmpge_ps(tn, _mm_setzero_ps())), _mm_cmplt_ps(tn, _mm_set1_ps(b)))); if (!m) return false;
            alignas(16) f32 t[4]; _mm_store_ps(t, tn);
            for (; m; m &= m - 1) { const int k = __builtin_ctz((unsigned)m); if (t[k] < b && flt.ok(l.flags[k]) && l.index[k] >= 0) { b = t[k]; index = l.index[k]; } }
            return false;
        });
    }
    each_loose(*this, [&](const Obb& b, i32 i) {
        if (!flt.ok(b.flags) || (ignore && b.user == ignore) || !near_ray(b, o, dir, 1.f / len2, best, 0.f)) return;
        f32 t0, t1; vec3 n; if (ray_box(o, dir, b.center, b.half, std::cos(b.yaw), std::sin(b.yaw), t0, t1, n) && t0 >= 0 && t0 < best) { best = t0; index = i; }
    });
    if (index < 0) return h;
    const Obb& b = box(index); f32 t0, t1; ray_box(o, dir, b.center, b.half, std::cos(b.yaw), std::sin(b.yaw), t0, t1, h.normal);
    fill(h, *this, index); h.t = best; h.t_exit = std::max(best, t1); h.pos = o + dir * best; return h;
}

bool CollisionWorld::blocked(vec3 a, vec3 b, u8 need, u32 ignore) const {
    const vec3 d = b - a; const f32 len = length(d); if (!(len > .005f) || !finite3(a)) return false;
    const Filter flt{need, 0}; f32 tmax = 1.f - .005f / len; bool hit = false;
    if (tree_ready(*this)) {
        const Ray4 r(a, d);
        walk(*accel, r, Grow(0, 0), flt, tmax, [&](const Accel::Leaf& l, f32& best) {
            __m128 tn, tf; hit_boxes(l, r, Grow(0, 0), tn, tf);
            int m = _mm_movemask_ps(_mm_and_ps(_mm_and_ps(_mm_cmple_ps(tn, tf), _mm_cmpge_ps(tn, _mm_setzero_ps())), _mm_cmplt_ps(tn, _mm_set1_ps(best))));
            for (; m; m &= m - 1) if (flt.ok(l.flags[__builtin_ctz((unsigned)m)]) && l.index[__builtin_ctz((unsigned)m)] >= 0) return hit = true;
            return false;
        });
        if (hit) return true;
    }
    each_loose(*this, [&](const Obb& o, i32) {
        if (hit || !flt.ok(o.flags) || (ignore && o.user == ignore) || !near_ray(o, a, d, 1.f / (len * len), tmax, 0.f)) return;
        f32 t0, t1; vec3 n; hit = ray_box(a, d, o.center, o.half, std::cos(o.yaw), std::sin(o.yaw), t0, t1, n) && t0 >= 0 && t0 < tmax;
    });
    return hit;
}

static RayHit cast_ball(const CollisionWorld& w, vec3 o, f32 r, vec3 dir, f32 tmax, const Filter& flt, u32 ignore) {
    RayHit h; const f32 len2 = length2(dir); if (!(len2 > 0) || !(tmax > 0) || !(r >= 0) || !finite3(o)) return h;
    f32 best = tmax; i32 index = -1; vec3 normal;
    auto test = [&](const Obb& b, f32 c, f32 s, i32 i) { f32 t; vec3 n; if (sweep_ball(b, c, s, o, r, dir, best, t, n) && (t < best || index < 0)) { best = t; index = i; normal = n; } };
    if (tree_ready(w)) {
        const Ray4 q(o, dir);
        walk(*w.accel, q, Grow(r, r), flt, best, [&](const Accel::Leaf& l, f32& b) {
            __m128 tn, tf; hit_boxes(l, q, Grow(r, r), tn, tf);                        // the box grown by r contains the rounded one: a cheap first test
            for (int m = _mm_movemask_ps(_mm_and_ps(_mm_cmple_ps(tn, tf), _mm_and_ps(_mm_cmpge_ps(tf, _mm_setzero_ps()), _mm_cmple_ps(tn, _mm_set1_ps(b))))); m; m &= m - 1) {
                const int k = __builtin_ctz((unsigned)m); if (l.index[k] >= 0 && flt.ok(l.flags[k])) test(w.statics[l.index[k]], l.cs[k], l.sn[k], l.index[k]);
            }
            return false;
        });
    }
    each_loose(w, [&](const Obb& b, i32 i) { if (flt.ok(b.flags) && !(ignore && b.user == ignore) && near_ray(b, o, dir, 1.f / len2, best, r)) test(b, std::cos(b.yaw), std::sin(b.yaw), i); });
    if (index < 0) return h;
    fill(h, w, index); h.t = h.t_exit = best; h.normal = normal; h.pos = o + dir * best - normal * r; return h;
}
RayHit CollisionWorld::sphere_cast(vec3 o, f32 r, vec3 dir, f32 tmax, u8 need, u32 ignore) const { return cast_ball(*this, o, r, dir, tmax, {need, 0}, ignore); }
RayHit cast_solid_ball(const CollisionWorld& w, vec3 o, f32 r, vec3 dir, f32 tmax) { return cast_ball(w, o, r, dir, tmax, {0, COL_BLOCKS_MOVE | COL_BLOCKS_BULLETS}, 0); }

bool cylinder_clear(const CollisionWorld& w, vec3 a, vec3 b, f32 r, f32 y0, f32 y1, u8 flags) {
    if (!tree_ready(w) || !finite3(a) || !finite3(b)) return false;
    const vec3 o{a.x, (y0 + y1) * .5f, a.z}, d{b.x - a.x, 0, b.z - a.z}; const Ray4 q(o, d); const Grow g(r, (y1 - y0) * .5f); f32 best = 1.f; bool clear = true;
    walk(*w.accel, q, g, {0, flags}, best, [&](const Accel::Leaf& l, f32&) {
        __m128 tn, tf; hit_boxes(l, q, g, tn, tf);
        for (int m = _mm_movemask_ps(_mm_and_ps(_mm_cmple_ps(tn, tf), _mm_and_ps(_mm_cmpge_ps(tf, _mm_setzero_ps()), _mm_cmple_ps(tn, _mm_set1_ps(1.f))))); m; m &= m - 1) {
            const int k = __builtin_ctz((unsigned)m); if (l.index[k] < 0 || !(l.flags[k] & flags) || l.c[1][k] + l.h[1][k] <= y0 || l.c[1][k] - l.h[1][k] >= y1) continue;
            f32 p[2], e[2], n[2], t; const f32 h[2] = {l.h[0][k], l.h[2][k]}; to_box(l.cs[k], l.sn[k], a.x - l.c[0][k], a.z - l.c[2][k], p[0], p[1]); to_box(l.cs[k], l.sn[k], d.x, d.z, e[0], e[1]);
            if (sweep_point_box<2>(p, e, h, r, 1.f, t, n) && (t > 0 || e[0] * n[0] + e[1] * n[1] < 0)) { clear = false; return true; }
        }
        return false;
    });
    return clear;
}

void CollisionWorld::overlap(const aabb& q, std::vector<i32>& out) const {
    out.clear(); const vec3 c = q.center(), e = q.half();
    auto touches = [&](const Obb& b, f32 cs, f32 sn) {
        const f32 ac = std::fabs(cs), as = std::fabs(sn), dx = c.x - b.center.x, dz = c.z - b.center.z; f32 lx, lz; to_box(cs, sn, dx, dz, lx, lz);
        return std::fabs(c.y - b.center.y) <= e.y + b.half.y && std::fabs(dx) <= e.x + ac * b.half.x + as * b.half.z && std::fabs(dz) <= e.z + as * b.half.x + ac * b.half.z
            && std::fabs(lx) <= b.half.x + e.x * ac + e.z * as && std::fabs(lz) <= b.half.z + e.x * as + e.z * ac;
    };
    if (tree_ready(*this)) accel->visit(q, [&](const Accel::Leaf& l, int k) { if (touches(statics[l.index[k]], l.cs[k], l.sn[k])) out.push_back(l.index[k]); });
    each_loose(*this, [&](const Obb& b, i32 i) { if (touches(b, std::cos(b.yaw), std::sin(b.yaw))) out.push_back(i); });
}
} // namespace bf
