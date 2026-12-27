// Black Friday - what hangs from the ceiling of the store and swings when something big goes off: lamps on their chains, signs on their cables, banners, the rods of the walkways. See fx_sway.cpp.
#pragma once
#include "client/client.h"
namespace bf {
// How much of the building a blast of this kind moves. 1: the shell of a tank. Below .45 nobody hears the building answer, only what hangs right above it stirs. Hand grenades and darts move nothing:
// they go off all the time, and whenever something is taken out of the map or goes back into it the renderer needs 5 ms more for one picture. (Up on a walkway they do, fx.cpp: there the lamps are close.)
constexpr f32 sways(Boom k) {
    switch (k) { case Boom::TankShell: return 1.f; case Boom::Airstrike: return .95f; case Boom::Mortar: return .75f; case Boom::Rocket: case Boom::Wreck: return .62f; case Boom::SmallRocket: case Boom::Claymore: case Boom::Sentry: case Boom::Bomber: case Boom::Dive: return .32f; default: return 0.f; }
}
void sway_step(const Sim& s, f32 dt);                               // once a frame: lets it swing, and finds everything that hangs when the map is a new one
int  sway_push(vec3 at, f32 power, vec3 eye, std::span<vec3> dust); // something went off. Fills in the places near the eye from which dust falls now, nearest first, and says how many
void sway_draw(const View& v, Scene& out);
void sway_still();                                                  // a new match: everything hangs still
struct SwayNow { int moving = 0, things = 0, rods = 0; f32 widest = 0, bent = 0; }; SwayNow sway_now(); // for the tests: how much hangs, how much of it moves, rods among them, the largest angle and how far a rod is bent (meters)
} // namespace bf
