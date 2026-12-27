// Black Friday - where a bullet really meets a prop. The rules only know boxes; the picture shows cars, filled shelves and chairs, up to half a meter behind the side of the box.
// Reads the props of the map once and finds the drawn surface behind a hit, its material and its paint, so that holes, sparks and chips sit on the thing itself.
#pragma once
#include "client/client.h"
namespace bf::fx {
enum class Part : u8 { Plain, Paint, Window, Tire, Lamp };                // what of a car was hit; Plain = any other thing
struct Touch { vec3 pos, normal, paint{1, 1, 1}; Surface surface = Surface::Concrete; Part part = Part::Plain; u32 spot = 0; };                 // spot: tells the panes and wheels of all cars apart
void surface_load(const MapData& m);                        // the first call for a map reads about 130 files on all processors (some hundredths of a second), later calls do nothing
bool surface_find(vec3 at, vec3 dir, Touch& out);           // at = the place the rules report, dir = the way the bullet flies. False: no prop there (walls, floors) or it flew through a gap
// The panes of windows, fridge doors and counters, one by one, and which of them have burst: the same rules as world_glass.cpp, which draws the frames without them.
struct Pane { aabb box; i32 solid = -1; bool gone = false, cold = false; };                                        // solid: its collision box, several panes may share one; cold: the door of a fridge
std::span<Pane> surface_panes();
Pane* surface_pane(vec3 at, i32 solid = -1);                // the pane at a place, burst or not. solid: the box that Ev::GlassBreak names. Null: glass, but no pane that can burst
vec3 surface_lamp(vec3 near, f32 within);                   // the lamp of the map that hangs nearest to this place, or the place itself
std::span<const vec3> surface_exhausts();                   // tail pipes of the cars whose engines run: position, direction, position, direction, ...
size_t surface_bytes();
}
