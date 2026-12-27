// Small moving things: thrown objects, shopping carts, and rays against people-shaped volumes.
#include "phys/accel.h"
namespace bf {
namespace {
constexpr f32 SLOP = .001f, GRAVITY = 18.f;
struct P2 { f32 x, z; };
}

// ---- thrown things ----
bool throw_step(ThrowBody& b, const CollisionWorld& w, f32 dt, f32 gravity) {
    if (!(dt > 0) || !finite3(b.pos)) return false;
    if (!finite3(b.vel)) b.vel = {};
    if (b.resting) {                                        // wake up when whatever it lay on is gone
        const vec3 up = b.pos + vec3{0, .01f, 0}; if (cast_solid_ball(w, up, b.radius * .9f, {0, -1, 0}, .05f + b.radius * .1f).hit || cast_solid_ball(w, up, b.radius, {0, -1, 0}, .03f).normal.y > .05f) return false;       // the second one: wedged between a wall and an edge
        b.resting = false; b.vel = {};
    }
    b.vel.y -= gravity * dt; f32 left = dt; bool heard = false, floor = false; vec3 held; int contacts = 0;
    for (int i = 0; i < 6 && left > 1e-6f; i++) {
        if (length2(b.vel) < 1e-10f) break;
        const RayHit h = cast_solid_ball(w, b.pos, b.radius, b.vel, left);
        if (!h.hit) { b.pos += b.vel * left; break; }
        b.pos += b.vel * h.t + h.normal * 2e-4f; left -= h.t; b.last_normal = h.normal; floor |= h.normal.y > .7f; held += h.normal; contacts++;
        // Coulomb friction at the contact: a hard hit scrubs off more sideways speed than a graze.
        const f32 in = -dot(b.vel, h.normal); if (in <= 0) continue;
        vec3 along = b.vel + h.normal * in; const f32 slide = length(along), back = in > .9f ? b.bounce : 0.f, grip = std::min(slide, b.friction * .5f * (1.f + back) * in);
        if (slide > 1e-6f) along *= (slide - grip) / slide;
        b.vel = along + h.normal * (in * back); heard |= in > .9f;
    }
    floor |= contacts > 1 && held.y > .7f * length(held);   // lies in a groove: no contact alone carries it, but together they do
    if (floor && std::fabs(b.vel.y) < .6f) {                // rolling to a stop
        vec3 roll{b.vel.x, 0, b.vel.z}; const f32 v = length(roll), slow = b.friction * 6.f * dt;
        if (v <= std::max(slow, .06f)) { b.vel = {}; b.resting = true; } else { roll *= (v - slow) / v; b.vel.x = roll.x; b.vel.z = roll.z; }
    }
    return heard;
}

// ---- shopping cart ----
namespace {
constexpr f32 AXLE = .33f;                                  // wheels sit this far in front of and behind the middle
constexpr f32 REAR_GRIP = .74f, CASTER_GRIP = .16f;         // the rear wheels are fixed and scrub, the front casters swivel and mostly follow
constexpr f32 ROLL_DRAG = .42f, ROLL_DRAG_SPEED = .11f;     // m/s2 and 1/s: about 14 m from a full shove
constexpr f32 CART_BOUNCE = .22f, CART_RUB = .25f, CART_SILL = .03f;    // rolls over door sills up to 3 cm

f32 cart_inertia(const CartBody& c) { return c.mass * (c.half.x * c.half.x + c.half.z * c.half.z) / 3.f * 1.25f; }
// Impulse j at offset r from the middle. Turning is about +Y: a point at r moves with (vel.x + w*r.z, vel.z - w*r.x).
void push_at(CartBody& c, P2 r, f32 jx, f32 jz) { c.vel.x += jx / c.mass; c.vel.z += jz / c.mass; c.yaw_vel += (r.z * jx - r.x * jz) / cart_inertia(c); }
P2 speed_at(const CartBody& c, P2 r) { return {c.vel.x + c.yaw_vel * r.z, c.vel.z - c.yaw_vel * r.x}; }
f32 give_at(const CartBody& c, P2 r, f32 nx, f32 nz) { const f32 a = r.z * nx - r.x * nz; return 1.f / c.mass + a * a / cart_inertia(c); }   // speed gained along n per unit of impulse

struct Overlap { f32 depth = 0; f32 nx = 0, nz = 0; P2 at[4]; int n = 0; };        // n points from the wall to the cart, at = corners inside each other
Overlap cart_overlap(const CartBody& c, f32 cs, f32 sn, const Wall& w) {
    Overlap o; const f32 h[2] = {c.half.x, c.half.z}; f32 best = 1e30f;
    const f32 dx = c.pos.x - w.cx, dz = c.pos.z - w.cz, rc = std::fabs(cs * w.c + sn * w.s), rs = std::fabs(sn * w.c - cs * w.s);       // cos and sin of the angle between them
    f32 l[2]; to_box(w.c, w.s, dx, dz, l[0], l[1]);
    const f32 ew[2] = {h[0] * rc + h[1] * rs, h[0] * rs + h[1] * rc};
    for (int a = 0; a < 2; a++) { const f32 d = w.h[a] + ew[a] - std::fabs(l[a]); if (d <= 0) return o; if (d < best) { best = d; const f32 s = l[a] < 0 ? -1.f : 1.f; from_box(w.c, w.s, a ? 0 : s, a ? s : 0, o.nx, o.nz); } }
    to_box(cs, sn, dx, dz, l[0], l[1]);
    const f32 ec[2] = {w.h[0] * rc + w.h[1] * rs, w.h[0] * rs + w.h[1] * rc};
    for (int a = 0; a < 2; a++) { const f32 d = h[a] + ec[a] - std::fabs(l[a]); if (d <= 0) return o; if (d < best - 1e-4f) { best = d; const f32 s = l[a] < 0 ? -1.f : 1.f; from_box(cs, sn, a ? 0 : s, a ? s : 0, o.nx, o.nz); } }
    o.depth = best;
    for (int k = 0; k < 4 && o.n < 4; k++) {                // corners of the cart inside the wall, then corners of the wall inside the cart
        f32 x, z, u, v; from_box(cs, sn, k & 1 ? h[0] : -h[0], k & 2 ? h[1] : -h[1], x, z); x += c.pos.x; z += c.pos.z; to_box(w.c, w.s, x - w.cx, z - w.cz, u, v);
        if (std::fabs(u) <= w.h[0] + SLOP && std::fabs(v) <= w.h[1] + SLOP) o.at[o.n++] = {x, z};
    }
    for (int k = 0; k < 4 && o.n < 4; k++) {
        f32 x, z, u, v; from_box(w.c, w.s, k & 1 ? w.h[0] : -w.h[0], k & 2 ? w.h[1] : -w.h[1], x, z); x += w.cx; z += w.cz; to_box(cs, sn, x - c.pos.x, z - c.pos.z, u, v);
        if (std::fabs(u) <= h[0] + SLOP && std::fabs(v) <= h[1] + SLOP) o.at[o.n++] = {x, z};
    }
    if (!o.n) o.at[o.n++] = {c.pos.x - o.nx * std::min(h[0], h[1]), c.pos.z - o.nz * std::min(h[0], h[1])};
    return o;
}
bool cart_blocks(const CartBody& c, const Wall& w) { return w.y1 > c.pos.y + CART_SILL && w.y0 < c.pos.y + c.half.y * 2.f - .01f; }
f32 cart_depth(const CartBody& c, const std::vector<Wall>& walls, bool moving_too) {
    f32 d = 0; const f32 cs = std::cos(c.yaw), sn = std::sin(c.yaw); for (const Wall& w : walls) if ((moving_too || !w.moving) && cart_blocks(c, w)) d = std::max(d, cart_overlap(c, cs, sn, w).depth);
    return d;
}
// Moves the cart a little without turning it, along walls if need be. False and no change when it would end inside one.
bool ease_out(CartBody& c, const std::vector<Wall>& walls, f32 dx, f32 dz) {
    const vec3 was = c.pos; const f32 cs = std::cos(c.yaw), sn = std::sin(c.yaw); c.pos.x += dx; c.pos.z += dz;
    for (int it = 0; it < 5; it++) {
        Overlap worst; for (const Wall& w : walls) if (!w.moving && cart_blocks(c, w)) if (const Overlap o = cart_overlap(c, cs, sn, w); o.depth > worst.depth) worst = o;
        if (worst.depth < .0015f) return true;
        c.pos.x += worst.nx * (worst.depth + .0002f); c.pos.z += worst.nz * (worst.depth + .0002f);
    }
    c.pos = was; return false;
}
// Its own box, still in the list from the start of the tick.
bool is_self(const CartBody& c, const Obb& o) { return (c.user && o.user == c.user) || (!c.user && dist(o.center, c.pos + vec3{0, c.half.y, 0}) < .06f && dist(o.half, c.half) < .01f); }
} // namespace

Obb cart_box(const CartBody& c) { return {c.pos + vec3{0, c.half.y, 0}, c.half, c.yaw, Surface::Metal, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_THIN | COL_PUSHABLE, c.user}; }
void cart_impulse(CartBody& c, vec3 at, vec3 j) { if (finite3(at) && finite3(j)) push_at(c, {at.x - c.pos.x, at.z - c.pos.z}, j.x, j.z); }

CartImpact cart_step(CartBody& c, const CollisionWorld& w, f32 dt) {
    CartImpact out; if (!(dt > 0) || !finite3(c.pos) || !std::isfinite(c.yaw)) return out;
    if (!finite3(c.vel)) c.vel = {};
    if (!std::isfinite(c.yaw_vel)) c.yaw_vel = 0;
    c.yaw_vel = clampf(c.yaw_vel, -14.f, 14.f); if (const f32 v = std::sqrt(c.vel.x * c.vel.x + c.vel.z * c.vel.z); v > 14.f) { c.vel.x *= 14.f / v; c.vel.z *= 14.f / v; }
    const f32 reach = std::sqrt(c.half.x * c.half.x + c.half.z * c.half.z), move = std::sqrt(c.vel.x * c.vel.x + c.vel.z * c.vel.z) * dt, ext = reach + move + .3f, fall = std::fabs(c.vel.y) * dt + GRAVITY * dt * dt + .3f;
    static thread_local std::vector<Wall> walls;
    gather_walls(w, {c.pos - vec3{ext, fall, ext}, c.pos + vec3{ext, c.half.y * 2.f + .1f, ext}}, COL_BLOCKS_MOVE, c.user, true, walls);
    std::erase_if(walls, [&](const Wall& q) { return q.moving && is_self(c, w.box(q.index)); });
    // Something came to lie on it, say a door that fell shut: it eases out from under it at walking speed instead of leaping, and that box does not count until it is nearly free. Carts may overlap by what two fast ones cover in a tick.
    for (size_t i = 0; i < walls.size(); i++) if (const Wall q = walls[i]; q.moving && cart_blocks(c, q)) if (const Overlap o = cart_overlap(c, std::cos(c.yaw), std::sin(c.yaw), q); o.depth > (q.flags & COL_PUSHABLE ? .16f : .02f)) { const f32 d = std::min(o.depth, 2.5f * dt); ease_out(c, walls, o.nx * d, o.nz * d); walls.erase(walls.begin() + (i64)i--); }

    const int steps = std::clamp((int)std::ceil((move + std::fabs(c.yaw_vel) * dt * reach) / .06f), 1, 24); const f32 h = dt / (f32)steps, g = 9.8f; const f32 inertia = cart_inertia(c);
    for (int st = 0; st < steps; st++) {
        const f32 cs = std::cos(c.yaw), sn = std::sin(c.yaw), fx = -sn, fz = -cs, rx = cs, rz = -sn;                // forward and right on the floor
        // Up and down: the wheels need a floor under the middle of the cart.
        f32 floor = -1e30f, nx, nz; for (const Wall& q : walls) if (q.y1 <= c.pos.y + CART_SILL && q.y1 > floor && wall_distance(q, c.pos.x, c.pos.z, nx, nz) < .15f) floor = q.y1;
        const bool rolling = c.pos.y - floor < .06f && c.vel.y <= .5f;
        if (rolling) { c.pos.y = floor; c.vel.y = 0; } else { c.vel.y -= GRAVITY * h; c.pos.y = std::max(floor, c.pos.y + c.vel.y * h); if (c.pos.y == floor) c.vel.y = 0; }
        if (rolling) {
            // Each axle resists sideways motion with limited grip; the fixed rear wheels far more than the casters, which makes the cart track straight and swing round its rear.
            for (int axle = 0; axle < 2; axle++) {
                const f32 a = axle ? -AXLE : AXLE, side = c.vel.x * rx + c.vel.z * rz + c.yaw_vel * a, grip = (axle ? CASTER_GRIP : REAR_GRIP) * c.mass * g * .5f * h;
                const f32 j = clampf(-side / (1.f / c.mass + a * a / inertia), -grip, grip); c.vel.x += rx * j / c.mass; c.vel.z += rz * j / c.mass; c.yaw_vel += a * j / inertia;
            }
            const f32 ahead = c.vel.x * fx + c.vel.z * fz, drag = std::min(std::fabs(ahead), (ROLL_DRAG + ROLL_DRAG_SPEED * std::fabs(ahead)) * h) * (ahead < 0 ? -1.f : 1.f); c.vel.x -= fx * drag; c.vel.z -= fz * drag;
            c.yaw_vel = approach(c.yaw_vel * std::exp(-.9f * h), 0.f, .5f * h);
            if (c.vel.x * c.vel.x + c.vel.z * c.vel.z < 1e-4f && std::fabs(c.yaw_vel) < .01f) { c.vel.x = c.vel.z = 0; c.yaw_vel = 0; }
        }
        const CartBody before = c; c.pos.x += c.vel.x * h; c.pos.z += c.vel.z * h; c.yaw += c.yaw_vel * h;
        for (int it = 0; it < 6; it++) {
            const f32 cc = std::cos(c.yaw), ss = std::sin(c.yaw); Overlap worst; int wi = -1;
            for (int i = 0; i < (int)walls.size(); i++) if (cart_blocks(c, walls[i])) if (const Overlap o = cart_overlap(c, cc, ss, walls[i]); o.depth > worst.depth) { worst = o; wi = i; }
            if (wi < 0 || worst.depth < .0002f) break;
            for (int k = 0; k < worst.n; k++) {
                const P2 r{worst.at[k].x - c.pos.x, worst.at[k].z - c.pos.z}; P2 v = speed_at(c, r); const f32 in = -(v.x * worst.nx + v.z * worst.nz); if (in <= 0) continue;
                const Wall& q = walls[wi]; const bool other = q.moving && (q.flags & COL_PUSHABLE);       // another cart takes its half of the blow
                const f32 jn = in * (in > .4f ? 1.f + CART_BOUNCE : 1.f) / (give_at(c, r, worst.nx, worst.nz) + (other ? 1.f / c.mass : 0.f)) / (k + 1 < worst.n ? 2.f : 1.f); push_at(c, r, worst.nx * jn, worst.nz * jn);
                v = speed_at(c, r); const f32 tx = -worst.nz, tz = worst.nx, along = v.x * tx + v.z * tz, jt = clampf(-along / give_at(c, r, tx, tz), -CART_RUB * jn, CART_RUB * jn); push_at(c, r, tx * jt, tz * jt);
                if (in > .25f && (in > out.speed || (q.user && q.user == out.user))) {
                    if (!out.hit || q.user != out.user) out.impulse = {};
                    out.impulse += vec3{worst.nx * jn + tx * jt, 0, worst.nz * jn + tz * jt}; out.user = q.moving ? q.user : 0;
                    if (in > out.speed) { out.hit = true; out.speed = in; out.normal = {worst.nx, 0, worst.nz}; out.pos = {worst.at[k].x, c.pos.y + c.half.y, worst.at[k].z}; }
                }
            }
            c.pos.x += worst.nx * (worst.depth + .0002f); c.pos.z += worst.nz * (worst.depth + .0002f);
        }
        const f32 jx = c.pos.x - before.pos.x, jz = c.pos.z - before.pos.z, far = move / (f32)steps + .2f;
        if (jx * jx + jz * jz > far * far) { c.pos.x = before.pos.x; c.pos.z = before.pos.z; c.yaw = before.yaw; c.vel.x *= .3f; c.vel.z *= .3f; c.yaw_vel *= -.15f; }       // squeezed from one cart into the next: stay instead of leaping out
        else if (cart_depth(c, walls, true) > .0015f) {     // wedged: give up the turn first, then the move
            const f32 was = cart_depth(before, walls, true); const f32 yaw = c.yaw; c.yaw = before.yaw; c.yaw_vel *= -.15f;
            if (cart_depth(c, walls, true) > std::max(.0015f, was)) { c.pos.x = before.pos.x; c.pos.z = before.pos.z; c.vel.x *= .3f; c.vel.z *= .3f; if (was > .0015f && cart_depth(c, walls, false) > .0015f) c.yaw = yaw; }
        }
    }
    c.yaw = wrap_pi(c.yaw); return out;
}

bool cart_push(CartBody& c, const CharBody& who, f32 dt) {
    if (!(dt > 0) || (who.ignore && who.ignore == c.user) || who.pos.y > c.pos.y + c.half.y * 2.f - .05f || who.pos.y + who.height < c.pos.y) return false;
    const Wall w{c.pos.x, c.pos.z, std::cos(c.yaw), std::sin(c.yaw), {c.half.x, c.half.z}, 0, 0, 0, 0, 0, true}; f32 nx, nz;
    const f32 d = wall_distance(w, who.pos.x, who.pos.z, nx, nz); if (!(d < who.radius + .03f)) return false;
    // The touching point keeps up with the body: at least as fast as it walks, a bit faster when they already overlap.
    const f32 want = std::min(std::max(0.f, -(who.vel.x * nx + who.vel.z * nz)), 7.f) + clampf((who.radius - d) * 6.f, 0.f, 1.5f); if (want <= 0) return true;
    const P2 r{who.pos.x - nx * std::max(d, 0.f) - c.pos.x, who.pos.z - nz * std::max(d, 0.f) - c.pos.z}; const P2 v = speed_at(c, r); const f32 lack = want + (v.x * nx + v.z * nz);
    if (lack > 0) { const f32 j = std::min(lack / give_at(c, r, nx, nz), 900.f * dt); push_at(c, r, -nx * j, -nz * j); }
    return true;
}

void cart_hold(CartBody& c, const CharBody& who, f32 yaw, f32 dt, f32 reach) {
    if (!(dt > 0) || !finite3(who.pos) || !finite3(who.vel) || !std::isfinite(yaw) || !finite3(c.pos)) return;
    const f32 turn = wrap_pi(yaw - c.yaw); const vec3 ahead = dir_from_yaw_pitch(c.yaw + clampf(turn, -.6f, .6f), 0); vec3 gap = who.pos + ahead * reach - c.pos; gap.y = 0;
    const f32 l = length(gap); if (l > .5f) gap *= .5f / l;       // caught on something: pull, but do not catapult it when it comes free
    // Arms are springs: the cart lags a little in turns and settles without swinging.
    const vec3 want{who.vel.x + gap.x * 9.f, 0, who.vel.z + gap.z * 9.f}; const f32 k = 1.f - std::exp(-26.f * dt); c.vel.x += (want.x - c.vel.x) * k; c.vel.z += (want.z - c.vel.z) * k;
    c.yaw_vel += (clampf(turn * 10.f, -7.f, 7.f) - c.yaw_vel) * k;
}

// ---- rays against balls and capsules ----
bool ray_sphere(vec3 o, vec3 d, vec3 c, f32 r, f32 tmax, f32& t) {
    const vec3 m = o - c; const f32 a = dot(d, d); if (length2(m) <= r * r) { t = 0; return tmax >= 0; }
    if (!(a > 0)) return false;
    const f32 b = dot(m, d) / a; if (b >= 0) return false;                                  // measured from the closest point, which stays exact at long range
    const f32 q = r * r - length2(m - d * b); if (q < 0) return false;
    t = -b - std::sqrt(q / a); return t >= 0 && t <= tmax;
}
bool ray_capsule(vec3 o, vec3 d, vec3 a, vec3 b, f32 r, f32 tmax, f32& t) {
    const vec3 ab = b - a; const f32 len2 = length2(ab); if (len2 < 1e-10f) return ray_sphere(o, d, a, r, tmax, t);
    const f32 s0 = clampf(dot(o - a, ab) / len2, 0.f, 1.f); if (length2(o - (a + ab * s0)) <= r * r) { t = 0; return tmax >= 0; }
    // The side: intersect with the endless cylinder, working at right angles to its axis.
    const vec3 m = o - a, dp = d - ab * (dot(d, ab) / len2), mp = m - ab * (dot(m, ab) / len2); const f32 aa = dot(dp, dp); bool hit = false; f32 best = tmax;
    if (aa > 1e-12f * std::max(1e-12f, dot(d, d))) {
        const f32 k = dot(mp, dp) / aa, q = r * r - length2(mp - dp * k);
        if (q >= 0) { const f32 u = -k - std::sqrt(q / aa), s = dot(m + d * u, ab) / len2; if (u >= 0 && u <= best && s >= 0 && s <= 1) { t = u; return true; } }
        else return false;
    }
    f32 u; if (ray_sphere(o, d, a, r, best, u)) { best = u; hit = true; } if (ray_sphere(o, d, b, r, best, u)) { best = u; hit = true; }
    if (hit) t = best;
    return hit;
}
} // namespace bf
