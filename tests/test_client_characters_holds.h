// How well somebody holds on to a ladder, and how he stands on stairs: measured on the bones that were drawn, not on what the program wanted. Used with and without a network.
#pragma once
#include "client/characters_internal.h"
#include "game/map.h"
namespace holds {
using namespace bf; using namespace bf::people;
inline vec3 place(const Person& p, u8 b) { return mul_point(p.x, p.model[(size_t)rig()->b[b]].pos()); }
inline f32 to_line(vec3 p, vec3 a, vec3 b) { const vec3 d = b - a; const f32 t = sat(dot(p - a, d) / std::max(1e-9f, dot(d, d))); return dist(p, a + d * t); }
// Everything one can hold on to: the rungs, the rails, and what stands up over the edge.
inline f32 to_ladder(const Ladder& q, vec3 p) {
    const quat t = quat_yaw(q.yaw); const vec3 side = rotate(t, {1, 0, 0}), up{0, 1, 0}; f32 best = 9; for (int i = 1; (f32)i * RUNG <= q.height + .01f; i++) best = std::min(best, to_line(p, q.foot + up * ((f32)i * RUNG) - side * .25f, q.foot + up * ((f32)i * RUNG) + side * .25f));
    for (const f32 s : {-1.f, 1.f}) { const vec3 a = q.foot + side * (.25f * s), b = a + up * (q.height + .1f), c = q.foot + side * (.3125f * s) + up * (q.height + .35f); best = std::min({best, to_line(p, a, b), to_line(p, b, c), to_line(p, c, c + up * .7f)}); }
    return best;
}
struct Grip { f32 hand[2], foot[2]; int on = 0; f32 worst = 0; };      // meters from the middle of what his fingers close around, and from his sole, to the nearest rung or rail. on: how many of the four have hold of something
inline Grip grip(const Person& p, const Ladder& q) {
    const Rig& r = *rig(); Grip g; for (int i = 0; i < 2; i++) {
        const mat4 h = p.x * p.model[(size_t)r.b[i ? HAND_L : HAND_R]], f = p.x * p.model[(size_t)r.b[i ? FOOT_L : FOOT_R]]; g.hand[i] = to_ladder(q, mul_point(h, {i ? FIST_L.x : -FIST_L.x, FIST_L.y, FIST_L.z}));
        const vec3 a = mul_point(f, r.heel[i]), b = mul_point(f, r.ball[i]); g.foot[i] = 9; for (int k = 0; k <= 12; k++) g.foot[i] = std::min(g.foot[i], to_ladder(q, lerp(a, b, (f32)k / 12.f)));
        if (std::min(a.y, b.y) < q.foot.y + .05f || (std::min(a.y, b.y) > q.foot.y + q.height - .03f && std::min(a.y, b.y) < q.foot.y + q.height + .06f)) g.foot[i] = 0;      // on the floor below or above
    }
    for (int i = 0; i < 2; i++) { g.on += g.hand[i] < .04f; g.on += g.foot[i] < .05f; g.worst = std::max({g.worst, g.hand[i], g.foot[i]}); }
    return g;
}
// Steps in the ground under his standing feet. deep: how far one is in a step, high: how far above it.
inline void stand(const Person& p, const CollisionWorld& w, f32& deep, f32& high) {
    const Rig& r = *rig(); auto under = [&](vec3 at) { const RayHit g = w.ray({at.x, at.y + .42f, at.z}, {0, -1, 0}, 1.4f, COL_BLOCKS_MOVE); return g.hit ? g.pos.y : at.y; };
    for (int i = 0; i < 2; i++) if (p.leg[i].how == Leg::Down) { const mat4 f = p.x * p.model[(size_t)r.b[i ? FOOT_L : FOOT_R]]; const vec3 a = mul_point(f, r.heel[i]), b = mul_point(f, r.ball[i]); const f32 floor = std::max(under(a), under(b)); deep = std::max(deep, floor - std::min(b.y, floor > under(a) + .05f ? 9.f : a.y)); high = std::max(high, std::min(a.y, b.y) - floor); }
}
}
