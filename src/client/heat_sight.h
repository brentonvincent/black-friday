#pragma once
// The heat view of the holographic sight. It comes on by itself when he aims, eats its charge while he looks, and fills up again as soon as he does not. Only the player's own picture knows of it: no rules, nothing for the network.
#include "core/math.h"
namespace bf {
constexpr f32 HEAT_LOOK_S = 9.f, HEAT_FILL_S = 15.f, HEAT_AGAIN = .4f;      // how long one full charge lasts; how long it takes to fill up; run empty, it stays off until it has this much again
struct HeatSight {
    f32 left = 1.f, shown = 0.f; bool on = false, tired = false; u32 started = 0, ended = 0, full = 0;      // left, shown: 0 .. 1; the three numbers count up, the sounds listen to them
    void step(bool aims, f32 dt) {
        if (tired && left >= HEAT_AGAIN) { tired = false; full++; }
        const bool was = on; on = aims && !tired && left > 0; if (on && !was) started++;
        if (on) { left = left - dt / HEAT_LOOK_S; if (left <= 0) { left = 0; tired = true; on = false; ended++; } } else left = std::min(1.f, left + dt / HEAT_FILL_S);
        shown = clampf(shown + (on ? dt / .16f : -dt / .12f), 0.f, 1.f);
    }
};
struct Sim; struct View; struct Scene;
const HeatSight& heat_sight();                                          // viewmodel.cpp
void heat_mark(const Sim& s, const View& v, Scene& out);                // heat_sight.cpp: marks everything warm in the list of this picture
} // namespace bf
