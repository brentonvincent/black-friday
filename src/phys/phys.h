// Black Friday - collision and simple physics. Deterministic enough for one authority (the host); no renderer dependency.
// Every solid is a box that may be turned about the vertical axis, so all walls are vertical and all floors are level.
#pragma once
#include "core/math.h"
#include "asset/formats.h"
namespace bf {
struct Obb { vec3 center, half; f32 yaw = 0; Surface surface = Surface::Concrete; u8 flags = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT; u32 user = 0; };   // user = entity tag for dynamic colliders
struct RayHit { bool hit = false; f32 t = 0; vec3 pos, normal; Surface surface = Surface::Concrete; u8 flags = 0; u32 user = 0; i32 index = -1; f32 t_exit = 0; };     // t_exit: where the ray leaves the same box, so t_exit - t is what a bullet has to get through
// Queries: `need_flags` = all of these ColliderFlags must be set on a box (0 = any box). `ignore_user` skips moving boxes with that tag (your own shield or cart). Boxes that contain the start
// point are not hit, so a bullet continues behind a wall with ray(pos + dir * (t_exit + .001f), ...). `dir` need not be unit length, t counts in lengths of dir. Safe to call from several threads.
struct CollisionWorld {
    std::vector<Obb> statics; std::vector<Obb> dynamics;    // dynamics are rebuilt by the game every tick (carts, doors, shields)
    aabb bounds; struct Accel; std::shared_ptr<Accel> accel;
    void build();                                           // after changing statics
    RayHit ray(vec3 o, vec3 dir, f32 tmax, u8 need_flags = COL_BLOCKS_BULLETS, u32 ignore_user = 0) const;      // closest
    bool blocked(vec3 a, vec3 b, u8 need_flags = COL_BLOCKS_SIGHT, u32 ignore_user = 0) const;                  // any hit between two points (the last 5 mm do not count, so b may lie on a wall)
    RayHit sphere_cast(vec3 o, f32 r, vec3 dir, f32 tmax, u8 need_flags = COL_BLOCKS_MOVE, u32 ignore_user = 0) const;   // pos = contact point; the ball's center is then at o + dir * t. Touching at the start counts only when moving inward
    void overlap(const aabb& box, std::vector<i32>& out_indices) const;                      // index >= statics.size() means dynamic
    const Obb& box(i32 index) const { return index < (i32)statics.size() ? statics[index] : dynamics[index - (i32)statics.size()]; }   // for RayHit::index and overlap()
};
struct CharBody { vec3 pos; vec3 vel; f32 radius = .34f, height = 1.8f, step = .42f; bool grounded = false; vec3 ground_normal{0, 1, 0}; Surface ground = Surface::Concrete;    // pos = feet center
    u32 ignore = 0;                                         // moving boxes with this tag do not block this body (its own shield, the cart it holds)
    u32 touched = 0; vec3 touch_dir;                        // out: tag of the COL_PUSHABLE box it leaned on during the last move, and the push direction (see cart_push)
    f32 smooth_y = 0;                                       // out: add this to the eye height so steps feel like a ramp; fades to 0 by itself
    u32 ground_user = 0; };                                 // out: tag of the moving box underfoot, 0 = he stands on something fixed or on nothing
void char_move(CharBody& b, const CollisionWorld& w, f32 dt);                                // integrates vel, slides, steps up, snaps down. Gravity is the caller's: vel.y -= 18 * dt while not grounded. To jump set vel.y > 0
bool char_fits(const CollisionWorld& w, vec3 feet, f32 radius, f32 height, u32 ignore_user = 0);             // stand up / mantle check
bool find_mantle(const CollisionWorld& w, const CharBody& b, vec3 facing_xz, f32 max_height, vec3& out_top);   // vault counters, pallets, checkouts. out_top = feet position on top; there is room to crouch there, use char_fits before standing up

struct ThrowBody { vec3 pos, vel; f32 radius = .05f, bounce = .38f, friction = .55f; bool resting = false; vec3 last_normal; };          // grenades, casings, dropped loot
bool throw_step(ThrowBody& b, const CollisionWorld& w, f32 dt, f32 gravity = 18.f);           // returns true on a bounce (for sound)
struct CartBody { vec3 pos; f32 yaw = 0; vec3 vel; f32 yaw_vel = 0; f32 mass = 28.f; vec3 half{.29f, .5f, .48f};      // shopping cart: rolls well along its length, scrubs sideways. pos = middle of its floor area, front = yaw direction
    u32 user = 0; };                                        // tag of this cart's own box in CollisionWorld::dynamics, so it does not bump into itself
struct CartImpact { bool hit = false; vec3 pos, normal; f32 speed = 0; u32 user = 0; vec3 impulse; };     // hardest contact of the tick. user = tag of the moving box it ran into; when that is another cart call cart_impulse(other, pos, -impulse)
CartImpact cart_step(CartBody& c, const CollisionWorld& w, f32 dt);
Obb  cart_box(const CartBody& c);                           // its collider for CollisionWorld::dynamics (carries c.user and COL_PUSHABLE)
bool cart_push(CartBody& c, const CharBody& who, f32 dt);   // call for bodies near a cart: someone walking into it shoves it aside. True while they touch
void cart_hold(CartBody& c, const CharBody& who, f32 yaw, f32 dt, f32 reach = .98f);         // someone pushes it by the handle: call before cart_step every tick, it then rides `reach` ahead of the body and swings to yaw, still stopped by walls. The body must ignore the cart (CharBody::ignore = its tag)
void cart_impulse(CartBody& c, vec3 at, vec3 impulse);      // kg m/s at a world point: shove, bullets, explosions
bool ray_capsule(vec3 o, vec3 d, vec3 a, vec3 b, f32 r, f32 tmax, f32& t);                   // both: t = 0 when the start point is already inside
bool ray_sphere(vec3 o, vec3 d, vec3 c, f32 r, f32 tmax, f32& t);
} // namespace bf
