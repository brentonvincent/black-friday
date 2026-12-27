// Character movement. A body is an upright cylinder and every solid is an upright box, so the problem splits cleanly:
// sideways a circle slides along rectangles (exact and continuous, nothing can be tunnelled through), up and down it meets level floors and ceilings.
#include "phys/accel.h"
namespace bf {
namespace {
constexpr f32 SKIN = .001f;                                 // gap kept to walls, so the true radius never touches them
constexpr f32 FLAT = .002f;                                 // height differences this small are the same floor
constexpr f32 AIR_STEP = .2f;                               // in the air, a ledge this little above the feet is stepped on instead of bumped into
constexpr f32 PUSH_SPEED = 2.2f;                            // how fast a body keeps leaning into a cart
constexpr f32 GRAVITY = 18.f;                               // DESIGN.md; only used to judge whether a jump will still clear a ledge

struct Touch { f32 t = 2.f, nx = 0, nz = 0; int wall = -1; };
struct Slide { f32 x = 0, z = 0; int n = 0; struct { f32 nx, nz; int wall; } hit[8]; };

struct Mover {
    const std::vector<Wall>& walls; f32 r;
    static bool beside(const Wall& w, f32 y0, f32 y1) { return w.y1 > y0 + FLAT && w.y0 < y1 - FLAT; }

    // First contact of the circle on its way along (dx, dz). A wall it already touches counts only when moving into it.
    Touch sweep(f32 x, f32 z, f32 dx, f32 dz, f32 y0, f32 y1, bool moving_too = true) const {
        Touch best; const f32 reach = r + SKIN, len = std::fabs(dx) + std::fabs(dz); f32 best_into = 0;
        for (int i = 0; i < (int)walls.size(); i++) {
            const Wall& w = walls[i]; if (!beside(w, y0, y1) || (w.moving && !moving_too)) continue;
            f32 l[2], d[2], n[2], t; to_box(w.c, w.s, x - w.cx, z - w.cz, l[0], l[1]);
            if (std::fabs(l[0]) > w.h[0] + reach + len || std::fabs(l[1]) > w.h[1] + reach + len) continue;
            to_box(w.c, w.s, dx, dz, d[0], d[1]); if (!sweep_point_box<2>(l, d, w.h, reach, 1.f, t, n)) continue;
            const f32 into = d[0] * n[0] + d[1] * n[1]; if (into >= -1e-5f * len) continue;
            if (t < best.t || (t == best.t && into < best_into)) { best.t = t; best_into = into; best.wall = i; from_box(w.c, w.s, n[0], n[1], best.nx, best.nz); }
        }
        return best;
    }
    Slide slide(f32 x, f32 z, f32 dx, f32 dz, f32 y0, f32 y1, bool moving_too = true) const {
        Slide s; s.x = x; s.z = z; const f32 ox = dx, oz = dz;
        for (int it = 0; it < 8 && dx * dx + dz * dz > 1e-14f; it++) {
            const Touch c = sweep(s.x, s.z, dx, dz, y0, y1, moving_too); if (c.wall < 0) { s.x += dx; s.z += dz; break; }
            s.x += dx * c.t; s.z += dz * c.t; dx *= 1.f - c.t; dz *= 1.f - c.t;
            const f32 into = dx * c.nx + dz * c.nz; dx -= into * c.nx; dz -= into * c.nz;
            for (int k = 0; k < s.n; k++) {                 // sliding off this wall would press into one touched before: a corner, so stop there
                f32 nx, nz; if (dx * s.hit[k].nx + dz * s.hit[k].nz < -1e-4f * (std::fabs(dx) + std::fabs(dz)) && wall_distance(walls[s.hit[k].wall], s.x, s.z, nx, nz) < r + 2.f * SKIN) dx = dz = 0;
            }
            s.hit[s.n++] = {c.nx, c.nz, c.wall};
            if (dx * ox + dz * oz <= 0) break;              // never slide backwards
        }
        return s;
    }
    // Highest top between lo and hi that carries the circle. -1 = nothing there.
    int floor_under(f32 x, f32 z, f32 lo, f32 hi) const {
        int best = -1; f32 nx, nz, best_d = 0;
        for (int i = 0; i < (int)walls.size(); i++) {
            const Wall& w = walls[i]; if (w.y1 > hi || w.y1 < lo || (best >= 0 && w.y1 < walls[best].y1)) continue;
            const f32 d = wall_distance(w, x, z, nx, nz); if (d >= r) continue;
            if (best < 0 || w.y1 > walls[best].y1 || d < best_d) { best = i; best_d = d; }       // same height: the one more under the middle names the surface
        }
        return best;
    }
    f32 ceiling_over(f32 x, f32 z, f32 head) const {
        f32 y = 1e30f, nx, nz; for (const Wall& w : walls) if (w.y0 >= head - FLAT && w.y0 < y && wall_distance(w, x, z, nx, nz) < r) y = w.y0;
        return y;
    }
    bool room(f32 x, f32 z, f32 y0, f32 y1, f32 slack, bool moving_too = true) const {
        f32 nx, nz; for (const Wall& w : walls) if ((moving_too || !w.moving) && beside(w, y0, y1) && wall_distance(w, x, z, nx, nz) < r - slack) return false;
        return true;
    }
};
std::vector<Wall>& scratch() { static thread_local std::vector<Wall> v; return v; }
} // namespace

void char_move(CharBody& b, const CollisionWorld& w, f32 dt) {
    b.touched = 0; b.touch_dir = {};
    if (!(dt > 0) || !finite3(b.pos)) return;
    if (!finite3(b.vel)) b.vel = {};
    b.smooth_y *= std::exp(-12.f * dt); if (std::fabs(b.smooth_y) < .001f) b.smooth_y = 0;
    const bool walking = b.grounded && b.vel.y <= .01f; const f32 h = b.height, step = b.step; const vec3 d = b.vel * dt;
    const f32 reach = std::sqrt(d.x * d.x + d.z * d.z) + b.radius + .3f;           // in every direction: a diagonal wall can turn the whole move sideways
    std::vector<Wall>& walls = scratch(); Mover m{walls, b.radius};
    gather_walls(w, {{b.pos.x - reach, b.pos.y + std::min(d.y, 0.f) - step - .05f, b.pos.z - reach}, {b.pos.x + reach, b.pos.y + h + std::max(d.y, 0.f) + step + .05f, b.pos.z + reach}},
                 COL_BLOCKS_MOVE, b.ignore, true, walls);
    f32 &x = b.pos.x, &y = b.pos.y, &z = b.pos.z;

    // Overlaps come from things that moved into the body, or from being placed badly. Statics push it out directly; moving boxes shove it along, but never through a wall.
    for (int it = 0; it < 8; it++) {
        f32 worst = SKIN * .5f, ox = 0, oz = 0; int lift = -1;
        for (int i = 0; i < (int)walls.size(); i++) {
            const Wall& q = walls[i]; f32 nx, nz; if (q.moving || !Mover::beside(q, y, y + h)) continue;
            const f32 pen = b.radius + SKIN - wall_distance(q, x, z, nx, nz); if (pen <= worst) continue;
            if (pen > SKIN + FLAT && q.y1 - y < .25f) { lift = i; break; }                    // the floor itself, slightly above the feet
            if (q.y0 > y + step && pen > b.radius) continue;                                   // a ceiling over a body that stood up too early: only crouching helps
            worst = pen; ox = nx * pen; oz = nz * pen;
        }
        if (lift >= 0) { y = walls[lift].y1; continue; }
        if (ox == 0 && oz == 0) break;
        x += ox; z += oz;
    }
    for (const Wall& q : walls) {
        f32 nx, nz; if (!q.moving || !Mover::beside(q, y, y + h)) continue;
        const f32 pen = b.radius + SKIN - wall_distance(q, x, z, nx, nz); if (pen <= SKIN * .5f) continue;
        const f32 k = std::min(pen, q.flags & COL_PUSHABLE ? .25f : 4.f * dt);          // carts come fast; a door that falls shut on somebody eases him out
        const Slide s = m.slide(x, z, nx * k, nz * k, y, y + h, false); x = s.x; z = s.z;
    }
    const vec3 start = b.pos; const bool was_free = m.room(x, z, y, y + h, SKIN * .5f, false);

    Slide s = m.slide(x, z, d.x, d.z, y, y + h); int ground = -1; const f32 full = d.x * d.x + d.z * d.z;
    auto gain = [&](const Slide& a) { return (a.x - start.x) * d.x + (a.z - start.z) * d.z; };
    if (s.n && full > 0 && (walking || b.vel.y < 1.f)) {   // something is in the way: would it work one step higher?
        f32 up = walking ? step : AIR_STEP; bool low = false;
        for (int k = 0; k < s.n; k++) low |= walls[s.hit[k].wall].y1 <= y + up + FLAT;
        if (low) up = std::min(up, m.ceiling_over(x, z, y + h) - (y + h));
        if (low && up > FLAT) {
            const Slide a = m.slide(x, z, d.x, d.z, y + up, y + up + h);
            if (gain(a) > gain(s) + 1e-3f * full) if (const int f = m.floor_under(a.x, a.z, y + FLAT, y + up + FLAT); f >= 0) { s = a; ground = f; }
        }
    }
    x = s.x; z = s.z;
    if (ground < 0 && walking) ground = m.floor_under(x, z, y - step - FLAT, y + FLAT);
    if (ground < 0) {                                       // in the air
        const f32 dy = b.vel.y * dt;
        if (dy > 0) { const f32 roof = m.ceiling_over(x, z, y + h); if (y + h + dy > roof) { y = std::max(y, roof - h); b.vel.y = 0; } else y += dy; }
        else { ground = m.floor_under(x, z, y + dy - .0005f, y + FLAT); if (ground < 0) y += dy; }
    }
    b.grounded = ground >= 0; b.ground_user = 0;
    if (b.grounded) {
        const f32 top = walls[ground].y1; if (walls[ground].moving) b.ground_user = walls[ground].user; if (walking || top > y + FLAT) b.smooth_y = clampf(b.smooth_y + y - top, -step, step);
        y = top; b.vel.y = 0; b.ground_normal = {0, 1, 0}; b.ground = w.box(walls[ground].index).surface;
    }

    // Take the part of the velocity that points into walls away. Two exceptions keep the flow: a ledge this jump will still clear, and carts, which give way.
    const f32 rise = b.vel.y > 0 ? b.vel.y * b.vel.y / (2.f * GRAVITY) : 0.f;
    for (int pass = 0; pass < 2; pass++) for (int k = 0; k < s.n; k++) {
        const Wall& q = walls[s.hit[k].wall]; const f32 nx = s.hit[k].nx, nz = s.hit[k].nz, into = -(b.vel.x * nx + b.vel.z * nz); if (into <= 0) continue;
        f32 keep = 0;
        if (q.flags & COL_PUSHABLE) { keep = PUSH_SPEED; b.touched = q.user; b.touch_dir = {-nx, 0, -nz}; }
        else if (!b.grounded && q.y1 < y + rise + AIR_STEP * .5f) keep = into;
        if (into > keep) { b.vel.x += (into - keep) * nx; b.vel.z += (into - keep) * nz; }
    }
    // Belt and braces: whatever happened above, a body that was free of static walls stays free of them.
    if (was_free && !m.room(x, z, y, y + h, SKIN * .5f, false)) { b.pos = start; b.vel.x = b.vel.z = 0; }
}

bool char_fits(const CollisionWorld& w, vec3 feet, f32 radius, f32 height, u32 ignore) {
    if (!finite3(feet)) return false;
    std::vector<Wall>& walls = scratch();
    gather_walls(w, {feet - vec3{radius, 0, radius}, feet + vec3{radius, height, radius}}, COL_BLOCKS_MOVE, ignore, true, walls);
    return Mover{walls, radius}.room(feet.x, feet.z, feet.y, feet.y + height, SKIN);
}

bool find_mantle(const CollisionWorld& w, const CharBody& b, vec3 f, f32 max_height, vec3& out) {
    constexpr f32 REACH = .6f, CROUCH = 1.15f, LOOK_DOWN = 1.2f;
    f.y = 0; f = normalize(f); if (!(length2(f) > .5f) || !finite3(b.pos)) return false;
    const f32 x = b.pos.x, z = b.pos.z, far = REACH + 1.f + b.radius, room = std::min(b.height, CROUCH); f32 y = b.pos.y;
    std::vector<Wall>& walls = scratch(); const Mover m{walls, b.radius};
    gather_walls(w, {{x - far, y - LOOK_DOWN, z - far}, {x + far, y + max_height + CROUCH, z + far}}, COL_BLOCKS_MOVE, b.ignore, true, walls);
    f32 limit = y + max_height;                             // heights count from the floor, so jumping first does not reach higher shelves
    if (!b.grounded) { const int g = m.floor_under(x, z, y - LOOK_DOWN, y + FLAT); limit = std::min(limit, (g >= 0 ? walls[g].y1 : y - LOOK_DOWN) + max_height); }
    const Touch c = m.sweep(x, z, f.x * REACH, f.z * REACH, y + b.step * (b.grounded ? 1.f : .2f), std::max(limit, y + b.step + .1f), false);
    if (c.wall < 0 || f.x * c.nx + f.z * c.nz > -.5f) return false;
    for (f32 in : {.14f, .08f, .03f, .3f, .5f}) {           // how far behind the edge the middle of the body lands: well on it, or balanced on something thin
        const f32 go = c.t * REACH + b.radius + in, tx = x + f.x * go, tz = z + f.z * go; const int g = m.floor_under(tx, tz, y + b.step * (b.grounded ? 1.f : .2f), limit + FLAT);
        if (g < 0 || walls[g].moving) continue;
        const f32 top = walls[g].y1; f32 nx, nz; if (wall_distance(walls[g], tx, tz, nx, nz) > .01f) continue;      // the middle has to stand on something
        if (!m.room(tx, tz, top, top + room, SKIN) || !m.room(x, z, std::min(top, y + b.height), top + room, SKIN) || m.sweep(x, z, f.x * go, f.z * go, top, top + room).wall >= 0) continue;     // free on top, straight up from his head (a thin roof is no floor for him), and over the edge
        out = {tx, top, tz}; return true;
    }
    return false;
}
} // namespace bf
