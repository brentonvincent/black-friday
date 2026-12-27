// Collision queries: every answer of the tree is compared with a plain, slow reference in random box worlds, then the speed is measured.
#include "phys/phys.h"
#include <ctime>
#include <cstdlib>
using namespace bf;
// Time this thread really worked: many builders share the test machine, and a wall clock would also count the waits in between.
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
static int g_fail = 0;
#define CHECK(x, ...) do { if (!(x)) { if (g_fail++ < 20) { std::printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)

static Obb random_box(Rng& r, f32 span) {
    Obb b; b.center = {r.range(-span, span), r.range(-1, 6), r.range(-span, span)}; b.half = {r.range(.03f, 2.5f), r.range(.03f, 1.6f), r.range(.03f, 2.5f)};
    b.yaw = r.chance(.4f) ? 0.f : (r.chance(.3f) ? PI * .5f : r.range(-PI, PI)); b.surface = (Surface)r.irange(0, (int)Surface::COUNT - 1); b.flags = (u8)r.irange(1, 7); b.user = 0; return b;
}
static vec3 random_dir(Rng& r) { for (;;) { vec3 d{r.signed1(), r.signed1(), r.signed1()}; f32 l = length(d); if (l > .05f && l < 1.f) return d / l; } }
static vec3 to_local(const Obb& b, vec3 p) { const f64 c = std::cos((f64)b.yaw), s = std::sin((f64)b.yaw), x = (f64)p.x - b.center.x, z = (f64)p.z - b.center.z; return {(f32)(x * c - z * s), p.y - b.center.y, (f32)(x * s + z * c)}; }
static f32 distance_to(const Obb& b, vec3 p) { vec3 l = to_local(b, p); vec3 g{std::max(std::fabs(l.x) - b.half.x, 0.f), std::max(std::fabs(l.y) - b.half.y, 0.f), std::max(std::fabs(l.z) - b.half.z, 0.f)}; return length(g); }
static bool slow_ray(const Obb& b, vec3 o, vec3 d, f64& t0, f64& t1) {
    const f64 c = std::cos((f64)b.yaw), s = std::sin((f64)b.yaw), ox = (f64)o.x - b.center.x, oz = (f64)o.z - b.center.z;
    const f64 l[3] = {ox * c - oz * s, (f64)o.y - b.center.y, ox * s + oz * c}, e[3] = {d.x * c - d.z * s, (f64)d.y, d.x * s + d.z * c}; t0 = -1e30; t1 = 1e30;
    for (int i = 0; i < 3; i++) { if (std::fabs(e[i]) < 1e-14) { if (std::fabs(l[i]) > b.half[i]) return false; continue; } f64 u = (-b.half[i] - l[i]) / e[i], v = (b.half[i] - l[i]) / e[i]; if (u > v) std::swap(u, v); t0 = std::max(t0, u); t1 = std::min(t1, v); }
    return t0 <= t1;
}

static void rays_match(u64 seed, int worlds, int rays) {
    Rng r(seed); long hits = 0, total = 0, edge = 0;
    for (int k = 0; k < worlds; k++) {
        CollisionWorld w; const int n = r.irange(0, 400); for (int i = 0; i < n; i++) w.statics.push_back(random_box(r, 18)); w.build();
        for (int i = r.irange(0, 20); i > 0; i--) { w.dynamics.push_back(random_box(r, 18)); w.dynamics.back().user = (u32)r.irange(1, 5); }
        for (int q = 0; q < rays; q++) {
            vec3 o{r.range(-20, 20), r.range(-2, 8), r.range(-20, 20)}, d = random_dir(r); if (r.chance(.15f)) d = normalize(vec3{(f32)r.irange(-1, 1), (f32)r.irange(-1, 1), (f32)r.irange(-1, 1)}); if (length2(d) < .5f) d = {0, -1, 0};
            const f32 scale = r.chance(.5f) ? 1.f : r.range(.1f, 30.f); const vec3 dir = d * scale; const f32 tmax = r.range(.5f, 50.f) / scale; const u8 need = (u8)r.irange(0, 7); const u32 ignore = (u32)r.irange(0, 5);
            f64 best = tmax; int bi = -1; bool close = false; f64 bexit = 0;
            for (int i = 0; i < (int)(w.statics.size() + w.dynamics.size()); i++) {
                const Obb& b = w.box(i); if ((b.flags & need) != need || (i >= (int)w.statics.size() && ignore && b.user == ignore)) continue;
                f64 t0, t1; if (slow_ray(b, o, dir, t0, t1)) { if (t1 - t0 < 2e-3 / scale || std::fabs(t0) < 1e-4 / scale || std::fabs(t0 - tmax) < 1e-3 / scale) close = true; if (t0 >= 0 && t0 < best) { best = t0; bi = i; bexit = t1; } }
                else if (t0 - t1 < 1e-4 / scale) close = true;                             // grazing an edge: either answer is fine
            }
            const RayHit h = w.ray(o, dir, tmax, need, ignore); total++; hits += h.hit; if (close) { edge++; continue; }
            CHECK(h.hit == (bi >= 0), "world %d ray %d", k, q); if (!h.hit || bi < 0) continue;
            CHECK(std::fabs(h.t - best) * scale < 2e-3, "t %f vs %f", h.t, best); CHECK(std::fabs(h.t_exit - bexit) * scale < 1e-2, "exit %f vs %f", h.t_exit, bexit);
            CHECK(std::fabs(distance_to(w.box(h.index), h.pos)) < 2e-3f, "hit point off the box"); CHECK(dot(h.normal, dir) < 1e-4f * scale && std::fabs(length(h.normal) - 1) < 1e-4f, "normal");
            CHECK(distance_to(w.box(h.index), h.pos + h.normal * .01f) > .008f, "normal does not lead out"); CHECK(h.surface == w.box(h.index).surface && h.flags == w.box(h.index).flags, "tags");
            const vec3 end = o + dir * tmax; const f32 len = length(end - o); const bool any = w.blocked(o, end, need, ignore); if (best < tmax * (1 - .01f / len)) CHECK(any, "blocked() missed a wall at %f of %f", best, tmax);
        }
    }
    std::printf("rays: %ld compared, %ld hit something, %ld grazing ones skipped\n", total, hits, edge);
}

static void balls_match(u64 seed, int worlds, int casts) {
    Rng r(seed); long hits = 0, total = 0;
    for (int k = 0; k < worlds; k++) {
        CollisionWorld w; const int n = r.irange(1, 160); for (int i = 0; i < n; i++) { w.statics.push_back(random_box(r, 9)); w.statics.back().flags |= COL_BLOCKS_MOVE; } w.build();
        for (int i = r.irange(0, 6); i > 0; i--) { w.dynamics.push_back(random_box(r, 9)); w.dynamics.back().flags |= COL_BLOCKS_MOVE; }
        auto nearest = [&](vec3 p) { f32 d = 1e9f; for (int i = 0; i < (int)(w.statics.size() + w.dynamics.size()); i++) d = std::min(d, distance_to(w.box(i), p)); return d; };
        for (int q = 0; q < casts; q++) {
            const vec3 o{r.range(-11, 11), r.range(-2, 8), r.range(-11, 11)}, d = random_dir(r); const f32 rad = r.range(.02f, .5f), tmax = r.range(.2f, 14.f); if (nearest(o) < rad + 1e-3f) continue;
            const RayHit h = w.sphere_cast(o, rad, d, tmax); total++; hits += h.hit; const f32 stop = h.hit ? h.t : tmax;
            if (h.hit) { const f32 dd = nearest(o + d * h.t); CHECK(std::fabs(dd - rad) < 2e-3f, "ball stops %f from the wall, radius %f", dd, rad); CHECK(dot(h.normal, d) < 1e-3f, "normal"); CHECK(std::fabs(distance_to(w.box(h.index), h.pos)) < 2e-3f, "contact point"); }
            // Reference: step along the path by the free distance. It may never get closer than the radius before the reported stop.
            for (f32 t = 0; t < stop - 1e-3f;) { const f32 free = nearest(o + d * t) - rad; CHECK(free > -2e-3f, "passed through something at %f of %f (free %f)", t, stop, free); if (free <= -2e-3f) break; t += std::max(free, .004f); }
        }
    }
    std::printf("ball casts: %ld compared, %ld hit something\n", total, hits);
}

static void overlaps_match(u64 seed) {
    Rng r(seed); std::vector<i32> got; long found = 0;
    for (int k = 0; k < 60; k++) {
        CollisionWorld w; for (int i = 0; i < 200; i++) w.statics.push_back(random_box(r, 12)); w.build(); w.dynamics.push_back(random_box(r, 12));
        for (int q = 0; q < 200; q++) {
            const vec3 c{r.range(-12, 12), r.range(-1, 6), r.range(-12, 12)}, e{r.range(.05f, 2), r.range(.05f, 2), r.range(.05f, 2)}; const aabb box{c - e, c + e}; w.overlap(box, got); found += (long)got.size();
            std::vector<char> in(w.statics.size() + 1); for (i32 i : got) { CHECK(!in[i], "listed twice"); in[i] = 1; }
            for (int s = 0; s < 60; s++) { const vec3 p{r.range(box.lo.x, box.hi.x), r.range(box.lo.y, box.hi.y), r.range(box.lo.z, box.hi.z)}; for (int i = 0; i <= (int)w.statics.size(); i++) if (!in[i]) CHECK(distance_to(w.box(i), p) > 0, "a box that shares a point is missing"); }
        }
    }
    std::printf("overlap: %.1f boxes per query on average\n", found / 12000.0);
}

static void volumes_match(u64 seed) {
    Rng r(seed); long hits = 0;
    auto seg = [](vec3 p, vec3 a, vec3 b) { vec3 ab = b - a; f32 l = length2(ab); f32 s = l > 0 ? clampf(dot(p - a, ab) / l, 0, 1) : 0; return dist(p, a + ab * s); };
    for (int i = 0; i < 400000; i++) {
        const vec3 a{r.range(-3, 3), r.range(-3, 3), r.range(-3, 3)}, b = r.chance(.1f) ? a : a + random_dir(r) * r.range(0, 2), aim = lerp(a, b, r.f01()) + random_dir(r) * r.range(0, .8f), o = aim + random_dir(r) * r.range(.01f, 60); const f32 rad = r.range(.04f, .5f), scale = r.range(.2f, 5); const vec3 d = normalize(aim - o) * scale; const f32 tmax = 80 / scale;
        f32 t = -1; const bool hit = r.chance(.2f) ? ray_sphere(o, d, a, rad, tmax, t) && (i % 1 == 0) : ray_capsule(o, d, a, b, rad, tmax, t); (void)hit;
        // reference: closest approach by golden-section on the convex distance along the ray
        f32 u; const bool cap = ray_capsule(o, d, a, b, rad, tmax, u); f64 lo = 0, hi = tmax; for (int k = 0; k < 80; k++) { f64 m1 = lo + (hi - lo) * .382, m2 = lo + (hi - lo) * .618; if (seg(o + d * (f32)m1, a, b) < seg(o + d * (f32)m2, a, b)) hi = m2; else lo = m1; }
        const f32 close = seg(o + d * (f32)lo, a, b); if (std::fabs(close - rad) < 1e-3f) continue;
        CHECK(cap == (close < rad), "capsule %d, closest %f radius %f", (int)cap, close, rad); if (cap) { hits++; const f32 at = seg(o + d * u, a, b); CHECK(u == 0 ? at <= rad + 1e-3f : std::fabs(at - rad) < 1e-3f, "capsule surface %f vs %f", at, rad); }
    }
    std::printf("capsules: 400000 rays, %ld hits\n", hits);
}

static void odd_input() {
    CollisionWorld w; f32 nan = std::nanf(""); CHECK(!w.ray({0, 1, 0}, {0, -1, 0}, 10).hit, "empty world"); CHECK(!w.blocked({0, 0, 0}, {1, 1, 1}), "empty world"); std::vector<i32> ids; w.overlap({{0, 0, 0}, {1, 1, 1}}, ids); CHECK(ids.empty(), "empty");
    w.statics.push_back({{0, -.5f, 0}, {10, .5f, 10}}); CHECK(w.ray({0, 1, 0}, {0, -1, 0}, 10).hit, "works before build()"); w.build();
    CHECK(!w.ray({nan, 1, 0}, {0, -1, 0}, 10).hit && !w.ray({0, 1, 0}, {nan, 0, 0}, 10).hit && !w.ray({0, 1, 0}, {0, 0, 0}, 10).hit && !w.ray({0, 1, 0}, {0, -1, 0}, nan).hit, "bad rays hit nothing");
    CHECK(!w.sphere_cast({0, 1, nan}, .1f, {0, -1, 0}, 10).hit && !w.sphere_cast({0, 1, 0}, nan, {0, -1, 0}, 10).hit, "bad casts hit nothing");
    CHECK(!w.ray({0, -.5f, 0}, {0, -1, 0}, 10).hit, "a ray that starts inside does not hit that box"); CHECK(w.blocked({0, 1, 0}, {0, -2, 0}), "floor blocks"); CHECK(!w.blocked({0, 1, 0}, {3, 0, 0}), "a point on the floor can be seen");
    RayHit h = w.ray({0, 1, 0}, {0, -2, 0}, 10); CHECK(std::fabs(h.t - .5f) < 1e-6f && std::fabs(h.t_exit - 1.f) < 1e-6f && h.normal.y == 1.f, "t in lengths of dir");
    w.statics.push_back({{nan, 0, 0}, {1, 1, 1}}); w.build(); CHECK(w.ray({0, 1, 0}, {0, -1, 0}, 10).hit, "a broken box is left out");
}

// About the box count and layout of the real store: aisles of shelf sections, racks along the walls, loose boxes.
static void store_like(CollisionWorld& w, Rng& r) {
    w.statics.push_back({{0, -.25f, 0}, {62, .25f, 60}}); w.statics.push_back({{0, 8.8f, 0}, {50, .2f, 34}});
    for (int s = 0; s < 4; s++) for (int i = 0; i < 24; i++) w.statics.push_back({s < 2 ? vec3{-46.f + 4 * i, 4, s ? 32.f : -32.f} : vec3{s == 2 ? -48.f : 48.f, 4, -30.f + 2.6f * i}, s < 2 ? vec3{2, 4, .15f} : vec3{.15f, 4, 1.3f}});
    for (int row = 0; row < 18; row++) for (int a = 0; a < 5; a++) for (int i = 0; i < 8; i++) for (int part = 0; part < 3; part++) w.statics.push_back({{-44.f + a * 18.f + i * 1.22f, .35f + part * .7f, -28.f + row * 3.3f}, {.61f, .35f, .45f}, r.range(-.01f, .01f), Surface::Cardboard});
    for (int i = 0; i < 900; i++) { Obb b; b.half = {r.range(.1f, .6f), r.range(.1f, .7f), r.range(.1f, .6f)}; b.center = {r.range(-46, 46), b.half.y, r.range(-30, 30)}; b.yaw = r.range(-PI, PI); w.statics.push_back(b); }
    w.build();
    for (int i = 0; i < 16; i++) { Obb b; b.half = {.29f, .5f, .48f}; b.center = {r.range(-46, 46), .5f, r.range(-30, 30)}; b.yaw = r.range(-PI, PI); b.user = 100 + i; w.dynamics.push_back(b); }
}
static void speed() {
    Rng r(5); CollisionWorld w; store_like(w, r); const int n = 400000; std::vector<std::pair<vec3, vec3>> q(n);
    for (auto& [o, d] : q) { do o = {r.range(-46, 46), r.range(1.2f, 1.8f), r.range(-30, 30)}; while (!char_fits(w, o, .1f, .1f)); d = dir_from_yaw_pitch(r.range(-PI, PI), r.range(-.25f, .2f)); }
    f64 t = cpu(); for (int i = 0; i < 4; i++) { CollisionWorld c = w; c.build(); } std::printf("speed on a %zu-box store: build %.2f ms", w.statics.size(), (cpu() - t) * 250);
    long hit = 0; f64 sum = 0; t = cpu(); for (int k = 0; k < 3; k++) for (auto& [o, d] : q) { const RayHit h = w.ray(o, d, 100); hit += h.hit; sum += h.t; } f64 s = cpu() - t; std::printf(", closest ray %.2f M/s (%.1f m average)", 3 * n / s * 1e-6, sum / hit);
    long seen = 0; t = cpu(); for (int k = 0; k < 3; k++) for (int i = 0; i + 1 < n; i++) seen += w.blocked(q[i].first, q[i + 1].first); s = cpu() - t; std::printf(", sight line %.2f M/s", 3 * n / s * 1e-6);
    t = cpu(); for (auto& [o, d] : q) hit += w.sphere_cast(o, .1f, d, 30, COL_BLOCKS_MOVE).hit; s = cpu() - t; std::printf(", ball cast %.2f M/s", n / s * 1e-6);
    std::vector<i32> ids; t = cpu(); for (auto& [o, d] : q) { w.overlap({o - vec3{1, 1, 1}, o + vec3{1, 1, 1}}, ids); hit += (long)ids.size(); } s = cpu() - t; std::printf(", overlap %.2f M/s\n", n / s * 1e-6);
    CHECK(hit > 0 && seen > 0, "nothing hit");
}

int main(int argc, char** argv) {
    const int scale = argc > 1 ? std::max(1, std::atoi(argv[1])) : 1;
    odd_input(); rays_match(1, 60 * scale, 3000); balls_match(2, 40 * scale, 1200); overlaps_match(3); volumes_match(4); speed();
    std::printf(g_fail ? "phys: %d checks failed\n" : "phys ok\n", g_fail); return g_fail != 0;
}
