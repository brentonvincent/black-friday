// Movement of bodies, thrown things and carts, checked against separate, simple reference geometry:
//   millions of random steps in random box worlds, plus the situations players feel at once: seams, corners, doors, steps, jumps, low ceilings, mantling, carts.
//   test_phys_move [scale of the random part]
#include "phys/phys.h"
#include <ctime>
#include <atomic>
using namespace bf;
// Time this thread really worked: many builders share the test machine, and a wall clock would also count the waits in between.
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
static std::atomic<int> g_fail = 0;
#define CHECK(x, ...) do { if (!(x)) { if (g_fail++ < 40) { std::printf("FAIL %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
constexpr f32 DT = 1.f / 60, G = 18.f; constexpr u8 SOLID = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT;
static vec3 ball(Rng& r) { for (;;) { const vec3 v{r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)}; if (const f32 l = length2(v); l > .01f && l < 1) return normalize(v); } }
static bool same(vec3 a, vec3 b) { return a.x == b.x && a.y == b.y && a.z == b.z; }
static bool fine(vec3 v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }

// Distance from a point to a turned rectangle, negative inside. Written independently of the library, in doubles.
static f64 rect_distance(const Obb& o, f64 x, f64 z) {
    const f64 c = std::cos((f64)o.yaw), s = std::sin((f64)o.yaw), dx = x - o.center.x, dz = z - o.center.z, u = std::fabs(dx * c - dz * s) - o.half.x, v = std::fabs(dx * s + dz * c) - o.half.z;
    return u > 0 || v > 0 ? std::hypot(std::max(u, 0.0), std::max(v, 0.0)) : std::max(u, v);
}
static f64 depth(const CollisionWorld& w, const CharBody& b, const Obb** who = nullptr) {
    f64 d = 0; for (const Obb& o : w.statics) { if (!(o.flags & COL_BLOCKS_MOVE) || o.center.y + o.half.y <= b.pos.y + .003f || o.center.y - o.half.y >= b.pos.y + b.height - .003f) continue; const f64 r = b.radius - rect_distance(o, b.pos.x, b.pos.z); if (r > d) { d = r; if (who) *who = &o; } }
    return d;
}
// Did the middle of the body pass through a wall between two ticks?
static bool crossed(const CollisionWorld& w, vec3 a, vec3 b, f32 height) {
    for (const Obb& o : w.statics) {
        if (!(o.flags & COL_BLOCKS_MOVE)) continue;
        const f32 lo = std::max(a.y, b.y) + .45f, hi = std::min(a.y, b.y) + height - .003f; if (o.center.y + o.half.y <= lo || o.center.y - o.half.y >= hi) continue;
        const f64 c = std::cos((f64)o.yaw), s = std::sin((f64)o.yaw); f64 p[2], q[2]; const f64 h[2] = {o.half.x, o.half.z}; auto turn = [&](vec3 v, f64* r) { const f64 x = v.x - o.center.x, z = v.z - o.center.z; r[0] = x * c - z * s; r[1] = x * s + z * c; }; turn(a, p); turn(b, q);
        f64 t0 = 0, t1 = 1; bool hit = true; for (int k = 0; k < 2; k++) { const f64 d = q[k] - p[k]; if (std::fabs(d) < 1e-12) { hit &= std::fabs(p[k]) < h[k]; continue; } f64 u = (-h[k] - p[k]) / d, v = (h[k] - p[k]) / d; if (u > v) std::swap(u, v); t0 = std::max(t0, u); t1 = std::min(t1, v); } if (hit && t1 - t0 > 1e-6) return true;
    }
    return false;
}
static CollisionWorld random_world(Rng& r, int boxes, f32 size) {
    CollisionWorld w; w.statics.push_back({{0, -.5f, 0}, {size + 2, .5f, size + 2}, 0, Surface::Concrete, SOLID});
    for (int i = 0; i < 4; i++) { const f32 s = i & 1 ? 1.f : -1.f; w.statics.push_back({i < 2 ? vec3{s * (size + .5f), 2, 0} : vec3{0, 2, s * (size + .5f)}, i < 2 ? vec3{.5f, 8, size + 1} : vec3{size + 1, 8, .5f}, 0, Surface::Concrete, SOLID}); }
    w.statics.push_back({{0, 9.5f, 0}, {size + 2, .5f, size + 2}, 0, Surface::Concrete, SOLID});
    for (int i = 0; i < boxes; i++) {
        Obb o; const int k = r.irange(0, 9); o.half = k < 3 ? vec3{r.range(.05f, .6f), r.range(.05f, .6f), r.range(.05f, .6f)} : k < 6 ? vec3{r.range(.2f, 3), r.range(.4f, 1.6f), r.range(.03f, .3f)} : k < 8 ? vec3{r.range(.3f, 1.5f), r.range(.03f, .25f), r.range(.3f, 1.5f)} : vec3{r.range(.01f, .08f), r.range(.5f, 2), r.range(.01f, .08f)};
        o.yaw = r.irange(0, 2) ? r.range(-PI, PI) : (f32)r.irange(0, 3) * PI * .5f; o.center = {r.range(-size, size), k == 6 || !r.irange(0, 4) ? r.range(.1f, 2.6f) : o.half.y, r.range(-size, size)}; o.flags = r.irange(0, 14) ? SOLID : (u8)COL_BLOCKS_BULLETS; w.statics.push_back(o);
    }
    w.build(); return w;
}
static bool place(const CollisionWorld& w, Rng& r, CharBody& b, f32 size) { for (int i = 0; i < 200; i++) { b.pos = {r.range(-size, size), r.range(0, 3.f), r.range(-size, size)}; if (char_fits(w, b.pos, b.radius + .002f, b.height)) { b.vel = {}; b.grounded = false; b.smooth_y = 0; return true; } } return false; }

static void fuzz_bodies(f32 scale) {
    std::atomic<i64> steps = 0, air = 0, jumps = 0, risen = 0, frozen = 0, reverts = 0; std::atomic<int> worst_um = 0; const f64 t0 = time_now(); const int worlds = (int)(160 * scale);
    parallel_for(worlds, 1, [&](int from, int to) { for (int wi = from; wi < to; wi++) {
        Rng r(9000 + (u64)wi); const f32 size = r.range(3, 9); CollisionWorld w = random_world(r, r.irange(10, 90), size); i64 n = 0, in_air = 0, nj = 0, nr = 0, still = 0;
        for (int walker = 0; walker < 8; walker++) {
            CharBody b; b.radius = r.irange(0, 3) ? .34f : r.range(.2f, .52f); b.height = r.irange(0, 3) ? 1.8f : r.range(.5f, 2.05f); if (!place(w, r, b, size - 1)) continue;
            f32 yaw = r.range(-PI, PI), speed = 5, wish = 1; int stuck = 0;
            for (int i = 0; i < 3500; i++) {
                if (!r.irange(0, 40)) { yaw = r.range(-PI, PI); speed = r.irange(0, 4) ? r.range(1, 7) : r.range(7, 30); wish = (f32)(r.irange(0, 7) != 0); } yaw += r.range(-.05f, .05f);
                const vec3 d = dir_from_yaw_pitch(yaw, 0) * (speed * wish); b.vel.x = damp(b.vel.x, d.x, b.grounded ? 14.f : 2.f, DT); b.vel.z = damp(b.vel.z, d.z, b.grounded ? 14.f : 2.f, DT);
                if (b.grounded && !r.irange(0, 50)) { b.vel.y = r.range(3, 9); b.grounded = false; nj++; } else if (!b.grounded) b.vel.y = std::max(b.vel.y - G * DT, -40.f);
                if (!r.irange(0, 900)) b.vel += ball(r) * 25.f;                      // blown away by an explosion
                const vec3 was = b.pos; const f32 dt = r.irange(0, 30) ? DT : r.range(.001f, .1f), up = std::max(b.vel.y * dt, 0.f); char_move(b, w, dt); n++; in_air += !b.grounded; nr += b.pos.y > was.y + .02f && b.grounded;
                const Obb* who = nullptr; const f64 pen = depth(w, b, &who); int um = (int)(pen * 1e6), old = worst_um.load(); while (um > old && !worst_um.compare_exchange_weak(old, um)) {}
                CHECK(fine(b.pos) && fine(b.vel) && std::isfinite(b.smooth_y), "not a number, world %d step %d", wi, i); if (!fine(b.pos)) break;
                CHECK(pen < .002, "%.4f m inside a wall, world %d walker %d step %d at %.3f %.3f %.3f (box %.2f %.2f %.2f half %.2f %.2f %.2f yaw %.2f)", pen, wi, walker, i, b.pos.x, b.pos.y, b.pos.z, who ? who->center.x : 0, who ? who->center.y : 0, who ? who->center.z : 0, who ? who->half.x : 0, who ? who->half.y : 0, who ? who->half.z : 0, who ? who->yaw : 0);
                CHECK(!crossed(w, was, b.pos, b.height), "through a wall, world %d walker %d step %d", wi, walker, i); CHECK(b.pos.y > -.01f && std::fabs(b.pos.x) < size && std::fabs(b.pos.z) < size, "left the world %d: %.2f %.2f %.2f", wi, b.pos.x, b.pos.y, b.pos.z);
                CHECK(std::fabs(b.smooth_y) <= b.step + .01f && b.pos.y - was.y < b.step + up + .01f, "jump in height %.3f", b.pos.y - was.y);
                stuck = b.grounded && wish > 0 && speed > 1 && dist_xz(was, b.pos) < 1e-5f ? stuck + 1 : 0; still += stuck == 600;
            }
        }
        steps += n; air += in_air; jumps += nj; risen += nr; frozen += still;
    } });
    std::printf("bodies: %.2f million random steps in %d worlds, deepest %.3f mm, %.0f%% airborne, %lld jumps, %lld steps climbed, %.2f us per step with checks\n", steps / 1e6, worlds, worst_um / 1000.0, 100.0 * air / std::max<i64>(steps, 1), (long long)jumps, (long long)risen, (time_now() - t0) * 1e6 * 4 / std::max<i64>(steps, 1)); (void)frozen; (void)reverts;
}

// ---- the things players notice ----
static Obb box(f32 x, f32 y, f32 z, f32 hx, f32 hy, f32 hz, f32 yaw = 0, u8 flags = SOLID) { return {{x, y, z}, {hx, hy, hz}, yaw, Surface::Concrete, flags}; }
static CharBody at(f32 x, f32 z, f32 y = 0) { CharBody b; b.pos = {x, y, z}; b.grounded = true; return b; }
static void walk(CharBody& b, const CollisionWorld& w, vec3 v, int ticks, f32* least = nullptr) { for (int i = 0; i < ticks; i++) { b.vel.x = v.x; b.vel.z = v.z; const vec3 was = b.pos; char_move(b, w, DT); if (!b.grounded) b.vel.y -= G * DT; if (least) *least = std::min(*least, dist_xz(was, b.pos) / DT); } }
static bool jump(CharBody& b, const CollisionWorld& w, vec3 v, f32 v0, f32 seconds, f32* apex = nullptr) {      // the same integration as the player code: exact arc at any tick rate
    b.vel = v; b.vel.y = v0; b.grounded = false; f32 top = b.pos.y; for (f32 t = 0; t < seconds; t += DT) { const bool fly = !b.grounded; if (fly) b.vel.y -= G * .5f * DT; char_move(b, w, DT); if (!b.grounded) b.vel.y -= G * (fly ? .5f : 1.f) * DT; top = std::max(top, b.pos.y); if (b.grounded && t > .1f) break; } if (apex) *apex = top; return b.grounded;
}
static void feel() {
    { // A wall made of many boxes, a floor made of many tiles: no seam may be felt.
        CollisionWorld w; for (int i = 0; i < 60; i++) { w.statics.push_back(box(i * .7f, 1, -.5f, .35f, 1, .5f)); for (int k = 0; k < 6; k++) w.statics.push_back(box(i * .7f, -.1f, k * .7f, .35f, .1f, .35f)); } w.build();
        for (f32 angle : {5.f, 20.f, 45.f, 70.f, 85.f}) for (f32 v : {2.f, 4.2f, 6.6f, 8.4f}) { CharBody b = at(1, .36f); const vec3 d{std::cos(angle * DEG) * v, 0, -std::sin(angle * DEG) * v}; walk(b, w, d, 10); f32 least = 1e9f; walk(b, w, d, 200, &least); CHECK(least > d.x * .999f, "wall seams slow a body at %.0f degrees: %.3f of %.3f m/s", angle, least, d.x); CHECK(b.pos.y == 0, "floor seams lift the body"); }
    }
    { // A turned wall: slide along it with exactly the part of the speed that runs along it.
        for (f32 yaw = -1.5f; yaw < 1.5f; yaw += .1f) { CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, 1, 0, 40, 1, .5f, yaw)}; w.build(); const vec3 n{std::sin(yaw), 0, std::cos(yaw)}, t{std::cos(yaw), 0, -std::sin(yaw)}; CharBody b; b.pos = n * .9f; b.grounded = true; const vec3 v = t * 4.f - n * 3.f; walk(b, w, v, 20); f32 least = 1e9f; walk(b, w, v, 100, &least); CHECK(std::fabs(least - 4) < .01f && std::fabs(dot(b.pos, n) - .84f) < .003f, "turned wall %.2f: %.3f m/s, gap %.4f", yaw, least, dot(b.pos, n)); }
    }
    { // Clipping a corner: a body whose middle is just past the edge slides off round it.
        CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, 1, 0, 1, 1, 1)}; w.build();
        for (f32 off : {.02f, .1f, .2f, .3f}) { CharBody b = at(1 + off, 3); f32 least = 1e9f; walk(b, w, {0, 0, -5}, 70, &least); CHECK(b.pos.z < -1.2f, "caught on a corner %.2f m from the edge: z %.2f", off, b.pos.z); }
        CharBody b = at(.9f, 3); walk(b, w, {0, 0, -5}, 60); CHECK(std::fabs(b.pos.z - 1.341f) < .002f && std::fabs(b.pos.x - .9f) < .001f, "flat hit must stop: %.3f %.3f", b.pos.x, b.pos.z);
    }
    { // Inner corners, sharp and blunt: come to rest without shaking.
        for (f32 a = .3f; a < 3.f; a += .15f) { CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, 1, 0, 20, 1, .2f, a * .5f), box(0, 1, 0, 20, 1, .2f, -a * .5f)}; w.build(); CharBody b = at(6, .1f); walk(b, w, {-5, 0, .3f}, 200); vec3 lo = b.pos, hi = b.pos; for (int i = 0; i < 200; i++) { walk(b, w, {-5, 0, .3f}, 1); lo = vmin(lo, b.pos); hi = vmax(hi, b.pos); } CHECK(length(hi - lo) < .0005f, "shakes in a corner of %.2f rad by %.2f mm", a, length(hi - lo) * 1000); }
    }
    { // Doors as wide as a body plus a little.
        for (f32 gap : {.69f, .72f, .8f, 1.f}) for (f32 off : {-.3f, 0.f, .25f}) { CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(-5 - gap * .5f, 1, 0, 5, 1, .15f), box(5 + gap * .5f, 1, 0, 5, 1, .15f)}; w.build(); CharBody b = at(off, 2); for (int i = 0; i < 150; i++) walk(b, w, {clampf(-b.pos.x * 8, -2, 2), 0, -4.2f}, 1); CHECK(b.pos.z < -2, "cannot pass a %.2f m door from %.2f: at %.2f %.2f", gap, off, b.pos.x, b.pos.z); }
    }
    { // Steps up and down, the highest that must work and the first that must not.
        for (f32 rise : {.05f, .18f, .3f, .42f}) {
            CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50)}; for (int i = 0; i < 8; i++) w.statics.push_back(box(0, rise * (i + 1) * .5f, -1 - i * .3f - 5, 2, rise * (i + 1) * .5f, 5)); w.build(); CharBody b = at(0, 1); f32 least = 1e9f, dip = 0; for (int i = 0; i < 90; i++) { walk(b, w, {0, 0, -4.2f}, 1, &least); dip = std::max(dip, std::fabs(b.smooth_y)); } CHECK(std::fabs(b.pos.y - rise * 8) < .001f && least > 4.1f, "stairs of %.2f: height %.2f, slowest %.2f", rise, b.pos.y, least); CHECK(dip <= .421f, "eye offset %.2f", dip);
            f32 fly = 0; b.pos.z += -1; for (int i = 0; i < 100; i++) { walk(b, w, {0, 0, 4.2f}, 1); fly += !b.grounded; } CHECK(b.pos.y == 0 && fly == 0, "going down stairs of %.2f must stay on the ground: y %.3f, %g ticks in the air", rise, b.pos.y, fly);
        }
        CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, .22f, -3, 2, .22f, 1)}; w.build(); CharBody b = at(0, 1); walk(b, w, {0, 0, -4}, 90); CHECK(b.pos.y == 0 && b.pos.z > -1.7f, "climbed .44 m");
        w.statics[1] = box(0, .2f, -3, 2, .2f, 1); w.statics.push_back(box(0, 2.6f, -3, 2, .5f, 1)); w.build(); b = at(0, 1); walk(b, w, {0, 0, -4}, 90); CHECK(b.pos.z > -1.7f && b.pos.y == 0, "stepped up under a ceiling that is too low"); b.height = 1.6f; walk(b, w, {0, 0, -4}, 25); CHECK(b.pos.z < -2 && std::fabs(b.pos.y - .4f) < .001f, "crouched body must fit: %.2f %.2f", b.pos.y, b.pos.z);
    }
    { // Standing still means still.
        Rng r(5); CollisionWorld w = random_world(r, 80, 6); int moved = 0; for (int i = 0; i < 300; i++) { CharBody b; if (!place(w, r, b, 5)) continue; for (int k = 0; k < 200; k++) walk(b, w, {}, 1); const vec3 p = b.pos; walk(b, w, {}, 300); moved += !same(b.pos, p) || !b.grounded; } CHECK(!moved, "%d bodies drift at rest", moved);
        for (int i = 0; i < 200; i++) { CharBody b; if (!place(w, r, b, 5)) continue; const vec3 d = dir_from_yaw_pitch(r.range(-PI, PI), 0) * 4.f; walk(b, w, d, 400); const vec3 from = b.pos; f32 way = 0; for (int k = 0; k < 60; k++) { const vec3 was = b.pos; walk(b, w, d, 1); way += dist(was, b.pos); } const f32 waste = way - dist(from, b.pos); CHECK(waste < .002f || way > 1.f, "shivers against a wall: moves %.1f mm to get %.1f mm on", way * 1000, dist(from, b.pos) * 1000); }
    }
    { // Jumping: height, reach onto a ledge, and keeping the speed over it.
        CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, .45f, -3, 3, .45f, 1), box(6, 2.4f, 0, 1, .1f, 1)}; w.build(); const f32 v0 = std::sqrt(2 * G * 1.05f); f32 apex; CharBody b = at(0, 5); jump(b, w, {}, v0, 2, &apex); CHECK(std::fabs(apex - 1.05f) < .01f && b.pos.y == 0, "jump apex %.3f", apex);
        b = at(0, -1.3f); jump(b, w, {0, 0, -4.2f}, v0, 1); CHECK(std::fabs(b.pos.y - .9f) < .001f && b.vel.z < -4.f, "jump from right in front of a .9 m ledge: y %.2f, speed %.2f", b.pos.y, b.vel.z);
        b = at(6, 0); jump(b, w, {}, v0, 1, &apex); CHECK(std::fabs(apex - .5f) < .01f, "head stops at the ceiling: %.3f", apex);
        b = at(0, 5, 3); b.grounded = false; b.vel = {}; walk(b, w, {}, 60); CHECK(b.grounded && b.pos.y == 0, "falls and lands");
    }
    { // Standing up under a table
        CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, 1.35f, 0, 1, .05f, 1)}; w.build(); CHECK(char_fits(w, {0, 0, 0}, .34f, 1.15f) && !char_fits(w, {0, 0, 0}, .34f, 1.8f) && char_fits(w, {1.35f, 0, 0}, .34f, 1.8f) && !char_fits(w, {1.3f, 0, 0}, .34f, 1.8f), "stand-up check");
        CharBody b = at(0, 0); b.height = 1.8f; walk(b, w, {2, 0, 0}, 5); CHECK(fine(b.pos) && length(b.pos) < 2, "stood up too early: not thrown away (%.2f %.2f %.2f)", b.pos.x, b.pos.y, b.pos.z);
    }
}
static void mantles(f32 scale) {
    { CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, .525f, -2, 2, .525f, .4f), box(5, .65f, -2, 2, .65f, .4f), box(10, .7f, -2, 2, .7f, .4f), box(15, .5f, -2, 1.5f, .5f, 1.5f), box(15, 1.9f, -2, 1.5f, .1f, 1.5f), box(20, .5f, -2, 1, .5f, .5f), box(20, 2, -2.1f, 1, 2, .3f)}; w.build(); vec3 t; const vec3 f{0, 0, -1};
        CHECK(find_mantle(w, at(0, -1.2f), f, 1.3f, t) && std::fabs(t.y - 1.05f) < .001f && t.z < -1.7f && t.z > -1.8f, "counter: lands at %.2f %.2f", t.y, t.z); CHECK(find_mantle(w, at(5, -1.2f), f, 1.3f, t) && std::fabs(t.y - 1.3f) < .001f, "1.3 m"); CHECK(!find_mantle(w, at(10, -1.2f), f, 1.3f, t), "1.4 m is too high"); CHECK(!find_mantle(w, at(0, -1.2f), {0, 0, 1}, 1.3f, t), "facing away"); CHECK(!find_mantle(w, at(0, .5f), f, 1.3f, t), "too far"); CHECK(!find_mantle(w, at(15, -.1f), f, 1.3f, t), "only .8 m of room on top"); CHECK(!find_mantle(w, at(20, -1.1f), f, 1.3f, t), "wall right behind the edge"); CHECK(!find_mantle(w, at(0, -1.2f), {NAN, 0, 0}, 1.3f, t), "nonsense direction"); }
    { CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, .75f, 0, .6f, .75f, .6f), box(0, 1.35f, -.65f, 1.3f, 1.35f, .05f), box(0, 2.75f, 5.3f, 1.3f, .05f, 6)}; w.build(); vec3 t; CharBody b = at(0, -.2f); b.pos.y = 1.5f; b.height = 1.15f;
        CHECK(!find_mantle(w, b, {0, 0, -1}, 1.3f, t), "crouched on a crate in a trailer: climbs through the roof"); w.statics.pop_back(); w.build(); CHECK(find_mantle(w, b, {0, 0, -1}, 1.3f, t) && std::fabs(t.y - 2.7f) < .001f, "without the roof he gets on the wall"); }
    Rng r(77); int found = 0, tried = 0; for (int wi = 0; wi < (int)(60 * scale); wi++) { CollisionWorld w = random_world(r, 60, 6); for (int i = 0; i < 20; i++) w.statics.push_back(box(r.range(-5, 5), r.range(1.1f, 3), r.range(-5, 5), r.range(.4f, 1.6f), r.range(.02f, .1f), r.range(.4f, 1.6f), r.range(-PI, PI))); w.build();
        for (int i = 0; i < 1500; i++) { CharBody b; const Obb& on = w.statics[(size_t)r.irange(0, (int)w.statics.size() - 1)]; const bool up = r.chance(.5f); b.pos = up ? vec3{on.center.x + r.range(-.3f, .3f), on.center.y + on.half.y, on.center.z + r.range(-.3f, .3f)} : vec3{r.range(-5, 5), 0, r.range(-5, 5)}; const f32 tall[] = {1.8f, 1.15f, 1.f}; b.height = tall[r.irange(0, 2)]; const f32 room = std::min(b.height, 1.15f);
        if (!char_fits(w, b.pos, b.radius, b.height)) continue;
        b.grounded = true; vec3 t; const vec3 f = dir_from_yaw_pitch(r.range(-PI, PI), 0); tried++; if (!find_mantle(w, b, f, 1.3f, t)) continue;
        found++; CHECK(fine(t) && t.y > b.pos.y && t.y < b.pos.y + 1.302f && dist_xz(t, b.pos) < 1.7f, "odd mantle target"); CHECK(char_fits(w, t, b.radius, room), "no room on top"); CHECK(char_fits(w, b.pos, b.radius - .002f, t.y + room - b.pos.y), "something is above him on the way up (%.2f m tall, from %.2f to %.2f m)", b.height, b.pos.y, t.y); CharBody q = b; q.pos = t; q.height = room; for (int k = 0; k < 30; k++) { char_move(q, w, DT); if (!q.grounded) q.vel.y -= G * DT; } CHECK(std::fabs(q.pos.y - t.y) < .002f && dist_xz(q.pos, t) < .01f, "slips off after a mantle: %.3f m down", t.y - q.pos.y); CHECK(!crossed(w, {b.pos.x, t.y, b.pos.z}, t, .9f), "mantled through a wall"); } } std::printf("mantling: %d of %d tries found a spot, all of them hold\n", found, tried);
}

static void throwables(f32 scale) {
    Rng r(31); int never = 0, count = 0; f64 seconds = 0; i64 steps = 0; const f64 t0 = time_now();
    for (int wi = 0; wi < (int)(50 * scale); wi++) { CollisionWorld w = random_world(r, 70, 6); for (int i = 0; i < 60; i++) {
        ThrowBody b; b.radius = r.range(.01f, .09f); b.bounce = r.range(.1f, .6f); b.friction = r.range(.3f, .8f); CharBody c; c.radius = .1f; c.height = .3f; if (!place(w, r, c, 5)) continue; b.pos = c.pos + vec3{0, .15f, 0}; b.vel = ball(r) * r.range(1, 24); f32 t = 0; bool rest = false, inside = false; for (const Obb& o : w.statics) inside |= rect_distance(o, b.pos.x, b.pos.z) < b.radius && std::fabs(b.pos.y - o.center.y) < o.half.y + b.radius; if (inside) continue;
        for (; t < 14; t += DT) { throw_step(b, w, DT); steps++; CHECK(fine(b.pos) && std::fabs(b.pos.x) < 7 && std::fabs(b.pos.z) < 7 && b.pos.y > -.01f, "thrown out of the world"); for (const Obb& o : w.statics) { const f64 d = rect_distance(o, b.pos.x, b.pos.z), dy = std::fabs(b.pos.y - o.center.y) - o.half.y, deep = b.radius - (d > 0 && dy > 0 ? std::hypot(d, dy) : std::max(d, dy)); CHECK(deep < .001, "thrown object %.2f mm inside a box, world %d object %d", deep * 1000, wi, i); } if (b.resting) { rest = true; break; } }
        count++; never += !rest; seconds += t; if (rest) { const vec3 p = b.pos; for (int k = 0; k < 60; k++) throw_step(b, w, DT); CHECK(same(b.pos, p), "a resting object moves"); }
    } }
    std::printf("throwables: %d thrown, %.2f s until rest on average, %d still moving after 14 s, %.2f us per step with checks\n", count, seconds / count, never, (time_now() - t0) * 1e6 / steps); CHECK(!never, "%d never come to rest", never);
    CollisionWorld w; w.statics = {box(0, -.1f, 0, 50, .1f, 50), box(0, 1, -12, 5, 1, .2f)}; w.build(); ThrowBody g; g.pos = {0, 1.6f, 0}; g.vel = vec3{0, 4, -17}; int sounds = 0; f32 t = 0; for (; t < 8 && !g.resting; t += DT) sounds += throw_step(g, w, DT); std::printf("  a grenade at 17 m/s against a wall 12 m away: %d bounces, lies %.1f m from the wall after %.1f s\n", sounds, g.pos.z + 11.8f, t); CHECK(g.resting && sounds >= 2 && sounds < 12 && g.pos.z > -11.8f, "grenade");
    w.dynamics = {box(0, .5f, 0, .5f, .5f, .5f)}; g = ThrowBody{}; g.pos = {0, 1.3f, 0}; for (int i = 0; i < 200; i++) throw_step(g, w, DT); CHECK(g.resting && std::fabs(g.pos.y - 1.05f) < .01f, "rests on a moving box"); w.dynamics.clear(); for (int i = 0; i < 100; i++) throw_step(g, w, DT); CHECK(g.resting && g.pos.y < .06f, "falls when the box is gone: %.2f", g.pos.y);
}

static f64 cart_depth(const CollisionWorld& w, const CartBody& c) {        // corners of either in the other, by brute force
    f64 worst = 0; const Obb m = cart_box(c); for (const Obb& o : w.statics) { if (!(o.flags & COL_BLOCKS_MOVE) || o.center.y + o.half.y <= c.pos.y + .031f || o.center.y - o.half.y >= c.pos.y + c.half.y * 2 - .011f) continue; f64 deep = 1e9; for (int side = 0; side < 2; side++) { const Obb &a = side ? m : o, &b = side ? o : m; for (int ax = 0; ax < 2; ax++) { const f64 cs = std::cos((f64)a.yaw), sn = std::sin((f64)a.yaw), nx = ax ? sn : cs, nz = ax ? cs : -sn; f64 lo = 1e9, hi = -1e9; for (int k = 0; k < 4; k++) { const f64 u = k & 1 ? b.half.x : -b.half.x, v = k & 2 ? b.half.z : -b.half.z, c2 = std::cos((f64)b.yaw), s2 = std::sin((f64)b.yaw); const f64 x = b.center.x - a.center.x + u * c2 + v * s2, z = b.center.z - a.center.z - u * s2 + v * c2, p = x * nx + z * nz; lo = std::min(lo, p); hi = std::max(hi, p); } const f64 h = ax ? a.half.z : a.half.x; deep = std::min(deep, std::min(hi + h, h - lo)); } } worst = std::max(worst, deep); }
    return worst;
}
static f64 cart_energy(const CartBody& c) { const f64 i = c.mass * (c.half.x * c.half.x + c.half.z * c.half.z) / 3 * 1.25; return .5 * c.mass * ((f64)c.vel.x * c.vel.x + (f64)c.vel.z * c.vel.z) + .5 * i * c.yaw_vel * c.yaw_vel; }
static void carts(f32 scale) {
    CollisionWorld w; w.statics = {box(0, -.1f, 0, 60, .1f, 60)}; w.build();
    auto run = [&](vec3 v, f32 spin, f32& t, f32& turned) { CartBody c; c.vel = v; c.yaw_vel = spin; f32 yaw = 0; turned = 0; for (t = 0; t < 40; t += DT) { yaw = c.yaw; cart_step(c, w, DT); turned += wrap_pi(c.yaw - yaw); if (length(c.vel) == 0 && c.yaw_vel == 0) break; } return c.pos; };
    f32 t, turned; vec3 p = run({0, 0, -5.2f}, 0, t, turned); std::printf("carts: shoved at 5.2 m/s it rolls %.1f m in %.1f s", -p.z, t); CHECK(-p.z > 9 && -p.z < 20 && std::fabs(p.x) < .1f && t < 14, "shoved forward: %.2f %.2f in %.1f s", p.x, p.z, t);
    p = run({5.2f, 0, 0}, 0, t, turned); std::printf(", sideways it stops after %.1f m and turns %.0f degrees", p.x, turned / DEG); CHECK(p.x > 1.5f && p.x < 9.5f && t < 14, "sideways %.2f", p.x); p = run({0, 0, 0}, 9, t, turned); std::printf(", spun at 9 rad/s it turns %.0f degrees in %.1f s\n", turned / DEG, t); CHECK(t < 6 && length(p) < 1.5f, "spin");
    { CartBody c; cart_impulse(c, c.pos + vec3{.29f, .5f, -.48f}, {-60, 0, 0}); CHECK(c.yaw_vel > 1.f, "clipping the front right corner toward the left must spin it to the left: %.2f", c.yaw_vel); }
    { // One cart runs into another: momentum passes on, energy does not grow.
        CartBody a, b; a.user = 1; b.user = 2; a.pos = {0, 0, 2}; a.vel = {0, 0, -5}; const f64 e0 = cart_energy(a); bool hit = false; f64 most = 0; for (int i = 0; i < 300; i++) { for (int k = 0; k < 2; k++) { CartBody &c = k ? b : a, &o = k ? a : b; w.dynamics = {cart_box(a), cart_box(b)}; const CartImpact q = cart_step(c, w, DT); if (q.hit && q.user == o.user) { cart_impulse(o, q.pos, -q.impulse); hit = true; } } if (hit) most = std::max(most, cart_energy(a) + cart_energy(b)); } CHECK(hit && b.pos.z < -2 && b.pos.z < a.pos.z - .9f && most <= e0 * 1.01, "cart into cart: %d, a %.2f b %.2f, energy %.0f of %.0f", hit, a.pos.z, b.pos.z, most, e0); w.dynamics.clear(); std::printf("  a cart at 5 m/s hits a standing one: they stop %.1f m and %.1f m on\n", 0.96f - a.pos.z, -b.pos.z); }
    { // Pushed by hand: follows the body, turns with it, stops at a wall.
        CollisionWorld v; v.statics = {box(0, -.1f, 0, 60, .1f, 60), box(0, 1, -8, 9, 1, .3f)}; v.build(); CharBody b = at(0, 0); b.ignore = 7; CartBody c; c.user = 7; c.pos = {0, 0, -.98f}; f32 yaw = 0, lag = 0; for (int i = 0; i < 400; i++) { if (i > 40 && i < 110) yaw += 1.8f * DT; else if (i >= 110 && i < 180) yaw -= 1.8f * DT; b.vel = dir_from_yaw_pitch(yaw, 0) * 3.7f; char_move(b, v, DT); cart_hold(c, b, yaw, DT); cart_step(c, v, DT); if (i > 20 && b.pos.z > -5) lag = std::max(lag, std::fabs(dist_xz(b.pos, c.pos) - .98f)); CHECK(cart_depth(v, c) < .002, "held cart in a wall"); } std::printf("  pushed by hand through a bend: distance to the hands varies by %.0f mm\n", lag * 1000); CHECK(lag < .2f && c.pos.z > -7.7f + .28f, "held cart: lag %.2f, z %.2f", lag, c.pos.z); }
    { // Somebody walks into a cart, and into a cart against a wall.
        CollisionWorld v; v.statics = {box(0, -.1f, 0, 60, .1f, 60), box(0, 1, -5, 9, 1, .3f)}; v.build(); CharBody b = at(.1f, 2); CartBody c; c.user = 3; f32 slow = 1e9f; for (int i = 0; i < 200; i++) { v.dynamics = {cart_box(c)}; b.vel.x = 0; b.vel.z = -4.2f; char_move(b, v, DT); cart_push(c, b, DT); cart_step(c, v, DT); if (i > 30 && b.pos.z > -3.f) slow = std::min(slow, -b.vel.z); CHECK(cart_depth(v, c) < .002 && depth(v, b) < .002, "pushed into the wall"); } CHECK(slow > 1.9f && b.pos.z < -2.f, "a cart in the way must give way: slowest %.2f, reached %.2f", slow, b.pos.z); }
    // Random carts and people in random worlds.
    std::atomic<i64> steps = 0, hits = 0; std::atomic<int> worst_um = 0, awake = 0, total = 0; const f64 t0 = time_now(); parallel_for((int)(120 * scale), 1, [&](int from, int to) { for (int wi = from; wi < to; wi++) {
        Rng r(400 + (u64)wi); const f32 size = r.range(4, 9); CollisionWorld v = random_world(r, r.irange(5, 40), size); std::vector<CartBody> cs; std::vector<CharBody> bs; for (int i = 0; i < 60 && cs.size() < 4; i++) { CartBody c; c.pos = {r.range(-size + 1, size - 1), 0, r.range(-size + 1, size - 1)}; c.yaw = r.range(-PI, PI); c.user = (u32)cs.size() + 10; bool free = cart_depth(v, c) <= 0; for (auto& o : cs) free &= dist(o.pos, c.pos) > 1.2f; if (free) cs.push_back(c); } for (int i = 0; i < 3; i++) { CharBody b; if (place(v, r, b, size - 1)) bs.push_back(b); }
        for (int i = 0; i < 5000; i++) {
            const bool quiet = i > 4200; if (!quiet) for (auto& c : cs) if (!r.irange(0, 200)) cart_impulse(c, c.pos + vec3{r.range(-.3f, .3f), .5f, r.range(-.5f, .5f)}, {r.range(-200, 200), 0, r.range(-200, 200)});
            v.dynamics.clear(); for (auto& c : cs) v.dynamics.push_back(cart_box(c));
            for (auto& b : bs) { const vec3 d = quiet ? vec3{} : dir_from_yaw_pitch(std::sin(i * .01f + b.radius * 50 + (f32)(&b - bs.data())) * 6, 0) * 5.f; b.vel.x = d.x; b.vel.z = d.z; char_move(b, v, DT); if (!b.grounded) b.vel.y -= G * DT; for (auto& c : cs) cart_push(c, b, DT); CHECK(fine(b.pos) && depth(v, b) < .002, "a cart pushed somebody %.4f m into a wall, world %d step %d", depth(v, b), wi, i); }
            for (auto& c : cs) { const vec3 was = c.pos; const CartImpact q = cart_step(c, v, DT); hits += q.hit; if (q.user) for (auto& o : cs) if (o.user == q.user) cart_impulse(o, q.pos, -q.impulse); for (size_t k = 0; k < cs.size(); k++) if (&cs[k] == &c) v.dynamics[k] = cart_box(c); steps++; const f64 d = cart_depth(v, c); int um = (int)(d * 1e6), old = worst_um.load(); while (um > old && !worst_um.compare_exchange_weak(old, um)) {} CHECK(fine(c.pos) && std::isfinite(c.yaw) && fine(c.vel), "cart not a number"); CHECK(d < .002, "cart %.4f m inside a wall, world %d step %d", d, wi, i); CHECK(dist(was, c.pos) < .5f, "cart jumps %.2f m", dist(was, c.pos)); }
        }
        for (auto& c : cs) { total++; awake += length(c.vel) > .02f; }
    } });
    std::printf("  %.2f million random cart steps with people around, %lld crashes, deepest %.3f mm, %d of %d still rolling at the end\n", steps / 1e6, (long long)hits, worst_um / 1000.0, awake.load(), total.load()); CHECK(awake <= total / 50 + 1, "carts never stop"); (void)t0;
}
static void moving_boxes() {                                                                  // shields, doors and carts that come at a body
    Rng r(8); int bad = 0; for (int i = 0; i < 400; i++) { CollisionWorld w = random_world(r, 20, 4); CharBody b; if (!place(w, r, b, 3)) continue; const f32 a = r.range(-PI, PI), v = r.range(.5f, 8); vec3 p = b.pos - dir_from_yaw_pitch(a, 0) * 3.f; p.y = b.pos.y + .6f; for (int k = 0; k < 120; k++) { p += dir_from_yaw_pitch(a, 0) * (v * DT); w.dynamics = {box(p.x, p.y, p.z, .5f, .6f, .05f, a)}; char_move(b, w, DT); if (!b.grounded) b.vel.y -= G * DT; CHECK(fine(b.pos) && depth(w, b) < .002, "shoved %.4f m into a wall by a moving box", depth(w, b)); } bad += b.pos.y < -.1f; } CHECK(!bad, "fell through");
}
// A steel door as the rules make it: one moving box in an opening. Closed it stops bodies, eyes, bullets, thrown things and carts; when it falls shut on something it moves that aside, never into the wall.
static void steel_doors() {
    Rng r(12); int through = 0, seen = 0, shot = 0, thrown = 0, carts_in = 0, n = 0, stuck_body = 0, stuck_cart = 0, closed_on = 0; f32 leap_body = 0, leap_cart = 0;
    for (int i = 0; i < 400; i++) {
        const f32 yaw = i % 4 ? r.range(-PI, PI) : 0, half = r.range(.55f, .9f), thick = r.range(.08f, .15f); const vec3 ax{std::cos(yaw), 0, -std::sin(yaw)}, az{std::sin(yaw), 0, std::cos(yaw)}; auto to = [&](f32 x, f32 y, f32 z) { return ax * x + az * z + vec3{0, y, 0}; };
        CollisionWorld w; w.statics.push_back(box(0, -.1f, 0, 30, .1f, 30)); for (f32 e : {-1.f, 1.f}) { const vec3 c = to(e * (half + 3), 2, 0); w.statics.push_back(box(c.x, c.y, c.z, 3, 2, thick, yaw)); } const vec3 top = to(0, 3.1f, 0); w.statics.push_back(box(top.x, top.y, top.z, half, .9f, thick, yaw)); w.build();
        Obb door{to(0, 1.1f, 0), {half, 1.1f, .06f}, yaw, Surface::Metal, SOLID, 2003}; const f32 e = i & 1 ? 1.f : -1.f; auto side = [&](vec3 p) { return dot(p, az) * e; }; n++;
        { CharBody b; b.radius = r.range(.28f, .52f); b.height = r.range(1, 2.05f); b.pos = to(r.range(-1, 1), 0, e * r.range(.8f, 3)); b.grounded = true; const vec3 goal = to(r.range(-half, half), 0, -e * 2); const f32 v = r.range(1, 14); w.dynamics = {door}; for (int k = 0; k < 90; k++) { const vec3 d = normalize(vec3{goal.x - b.pos.x, 0, goal.z - b.pos.z}); b.vel.x = d.x * v; b.vel.z = d.z * v; char_move(b, w, DT); } through += side(b.pos) < b.radius + .055f; }
        { const vec3 a = to(r.range(-.4f, .4f) * half, r.range(.3f, 1.9f), e * r.range(.3f, 9)), b = to(r.range(-.4f, .4f) * half, r.range(.3f, 1.9f), -e * r.range(.3f, 9)); w.dynamics = {door}; const RayHit h = w.ray(a, b - a, 1); const f32 len = length(b - a), steel = (h.t_exit - h.t) * len, want = .12f * len / std::fabs(dot(b - a, az)); seen += !w.blocked(a, b, COL_BLOCKS_SIGHT); shot += !(h.hit && h.user == 2003 && h.surface == Surface::Metal && std::fabs(steel - want) < .002f); w.dynamics.clear(); CHECK(!w.blocked(a, b, COL_BLOCKS_SIGHT) && !w.ray(a, b - a, 1).hit, "an open door lets eyes and bullets pass"); }
        { ThrowBody b; b.pos = to(r.range(-.8f, .8f) * half, r.range(.4f, 1.8f), e * r.range(.3f, 4)); b.vel = (to(r.range(-.5f, .5f) * half, r.range(.2f, 2), 0) - b.pos) * r.range(3, 30); if (length(b.vel) > 28) b.vel *= 28 / length(b.vel); w.dynamics = {door}; for (int k = 0; k < 120; k++) throw_step(b, w, DT); thrown += side(b.pos) < .06f + b.radius - .003f; }
        { CartBody c; c.user = 1004; c.pos = to(r.range(-1, 1), 0, e * r.range(1, 3)); c.yaw = r.range(-PI, PI); c.vel = normalize(to(r.range(-half, half), 0, 0) - c.pos) * r.range(1, 9); c.yaw_vel = r.range(-4, 4); w.dynamics = {door}; if (cart_depth(w, c) <= 0) { for (int k = 0; k < 120; k++) cart_step(c, w, DT); carts_in += side(c.pos) < .3f; } }
        { // Falling shut on a body, and on a cart left in the opening.
            w.dynamics.clear(); CharBody b; b.radius = r.range(.28f, .52f); b.height = 1.8f; b.pos = to(r.range(-1, 1) * std::max(0.f, half - b.radius - .01f), 0, r.range(-.5f, .5f)); b.grounded = true; if (char_fits(w, b.pos, b.radius, b.height)) { closed_on++; w.dynamics = {door}; for (int k = 0; k < 40; k++) { const vec3 was = b.pos; b.vel = {}; char_move(b, w, DT); leap_body = std::max(leap_body, dist(was, b.pos)); CHECK(depth(w, b) < .002, "a door pushes somebody %.4f into the wall", depth(w, b)); } stuck_body += std::fabs(side(b.pos)) < b.radius + .055f; }
            w.dynamics.clear(); CartBody c; c.user = 1004; c.pos = to(r.range(-.3f, .3f), 0, r.range(-.7f, .7f)); c.yaw = r.range(-PI, PI); if (cart_depth(w, c) <= 0) { w.dynamics = {door}; for (int k = 0; k < 90; k++) { const vec3 was = c.pos; cart_step(c, w, DT); leap_cart = std::max(leap_cart, dist(was, c.pos)); } const f64 in = cart_depth(w, c); w.dynamics.clear(); CHECK(cart_depth(w, c) < .002, "a door pushes a cart into the wall"); stuck_cart += in > .003; } }
    }
    std::printf("steel doors: %d openings; closed ones let %d bodies, %d looks, %d bullets, %d grenades and %d carts through; closing on %d bodies leaves %d inside (moved by at most %.0f mm a tick), on carts %d (%.0f mm)\n", n, through, seen, shot, thrown, carts_in, closed_on, stuck_body, leap_body * 1000, stuck_cart, leap_cart * 1000);
    CHECK(!through && !seen && !shot && !thrown && !carts_in, "a closed door is a wall"); CHECK(!stuck_body && !stuck_cart, "a closing door traps things"); CHECK(leap_body < .15f && leap_cart < .15f, "a closing door throws things");
}
static void speed() {
    CollisionWorld w; w.statics = {box(0, -.1f, 0, 60, .1f, 60)}; for (int a = 0; a < 20; a++) for (int b = 0; b < 40; b++) w.statics.push_back(box(-38 + a * 4.f, 1, -38 + b * 1.95f, .45f, 1, .6f, 0)); w.build(); for (int i = 0; i < 16; i++) w.dynamics.push_back(box((f32)i * 3 - 20, .5f, 0, .3f, .5f, .5f, (f32)i)); Rng r(1); std::vector<CharBody> b(64); for (auto& k : b) place(w, r, k, 30); const int n = 4000; const f64 t0 = cpu(); for (int i = 0; i < n; i++) for (size_t k = 0; k < b.size(); k++) { const vec3 d = dir_from_yaw_pitch((f32)k + (f32)i * .01f, 0) * 5.f; b[k].vel.x = d.x; b[k].vel.z = d.z; char_move(b[k], w, DT); if (!b[k].grounded) b[k].vel.y -= G * DT; } std::printf("speed: %.2f us per body and tick between store shelves (%zu boxes)\n", (cpu() - t0) * 1e6 / n / b.size(), w.statics.size());
}
int main(int argc, char** argv) {
    const f32 scale = argc > 1 ? (f32)std::atof(argv[1]) : 1.f; jobs_init(4); feel(); mantles(scale); moving_boxes(); steel_doors(); fuzz_bodies(scale); throwables(scale); carts(scale); speed(); jobs_shutdown(); std::printf(g_fail ? "movement: %d checks failed\n" : "movement ok\n", g_fail.load()); return g_fail != 0;
}
