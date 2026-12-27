#pragma once
// Steel grating, the floor of the walkways. Bullets and looks go through it, feet do not. What the effects (fx.cpp) and the sounds (soundscape.cpp) both have to know about it, so that a spark and its ping are one thing.
#include "game/sim.h"
#include <cstring>
namespace bf {
inline bool open_floor(const RayHit& h) { return h.hit && h.surface == Surface::Grate && !(h.flags & COL_BLOCKS_BULLETS); }
struct Barred { vec3 pos, normal; };                        // where a bullet met a bar, and the side it came from
// A bullet flies from `from` along `dir` (unit length) as far as `reach`. The rules let it through every grating. Now and then it meets a bar on its way: straight from below one in six, at a flat angle every second one,
// and of a shot of pellets one or the other does nearly always. Whoever asks with the same numbers gets the same answer, so both ask with the event of the shot.
inline bool grate_struck(const Sim& s, vec3 from, vec3 dir, f32 reach, bool pellets, Barred& out) {
    u32 h = 2166136261u; for (f32 f : {from.x, from.y, from.z, dir.x, dir.y, dir.z}) { u32 b; std::memcpy(&b, &f, 4); h = (h ^ b) * 16777619u; h ^= h >> 13; }
    const f32 flat = 1.f - std::fabs(dir.y), chance = std::min(.85f, (.17f + .36f * flat * flat) * (pellets ? 2.4f : 1.f));
    for (int i = 0; i < 6 && reach > .05f; i++) {
        const RayHit r = s.world.ray(from, dir, reach, COL_BLOCKS_MOVE); if (!r.hit) return false;
        if (open_floor(r)) {
            h = h * 1664525u + 1013904223u; const Obb& b = s.world.box(r.index); const f32 bars = b.center.y + b.half.y - .016f, t = std::fabs(dir.y) > .02f ? std::clamp((bars - from.y) / dir.y, r.t, r.t_exit) : r.t;      // the box is 12 cm thick, the bars are the upper 3
            if ((f32)(h >> 12 & 1023) < chance * 1024.f) { out = {from + dir * t, dir.y > 0 ? vec3{0, -1, 0} : vec3{0, 1, 0}}; return true; }
        }
        const f32 on = std::max(r.t_exit, r.t) + .002f; from += dir * on; reach -= on;
    }
    return false;
}
inline bool grate_struck(const Sim& s, const SimEvent& shot, Barred& out) {
    const f32 l = length(shot.dir), way = shot.type == Ev::PlayerShot ? shot.f - .55f : shot.f; if (l < .5f || shot.b <= 0 || shot.b >= (int)WeaponId::COUNT || WEAPONS[shot.b].cls == WeaponClass::Melee || WEAPONS[shot.b].projectile_speed > 0) return false;      // the rules measure a player's shot from the eye, .55 m behind the muzzle
    return grate_struck(s, shot.pos, shot.dir * (1.f / l), shot.f > 0 ? way : 60.f, WEAPONS[shot.b].pellets > 1, out);
}
// What lies under a grating: the next closed floor below `p`, seen through every open one. 0 open floors passed: there is none under p
struct Under { f32 grate = 0, floor = 0; int open = 0; };   // grate: height of the first open floor under p
inline Under under_grate(const Sim& s, vec3 p, f32 far = 14.f) {
    Under u; vec3 o = p + vec3{0, .05f, 0}; u.floor = p.y - far;
    for (int i = 0; i < 4; i++) {
        const RayHit r = s.world.ray(o, {0, -1, 0}, far, 0); if (!r.hit) break;
        if (!open_floor(r)) { u.floor = r.pos.y; break; }
        if (!u.open++) u.grate = r.pos.y;
        far -= r.t_exit + .002f; o.y -= r.t_exit + .002f;
    }
    return u;
}
} // namespace bf
