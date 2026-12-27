// Black Friday - shared by the world_*.cpp files only. world_view.cpp: things that stand and move in the store. world_lights.cpp: lamps, power, storm, flashlights.
// world_air.cpp: helicopters, ropes, falling shells, and the title and loading scenes. world_vehicles.cpp: the machines that fight against you.
#pragma once
#include "client/client.h"
#include "asset/assets.h"
namespace bf::world {
inline f32 hash1(u32 n) { n = (n << 13) ^ n; n = n * (n * n * 15731u + 789221u) + 1376312589u; return 1.f - (f32)(n & 0x7fffffffu) / 1073741824.f; }        // -1..1
inline f32 noise(f64 t, u32 seed) { f64 fl = std::floor(t); u32 i = (u32)(i64)fl; f32 f = smooth01((f32)(t - fl)); return lerpf(hash1(i * 7919u + seed * 131u), hash1((i + 1) * 7919u + seed * 131u), f); }
inline f32 noise01(f64 t, u32 seed) { return noise(t, seed) * .5f + .5f; }
MeshId mesh_or(const char* name, const char* spare = nullptr);      // 0 when neither file exists, so nothing magenta is drawn for a part that has not been made yet
void glow(Scene& out, vec3 pos, f32 size, vec3 color, f32 strength);                                // small halo around a light source
void point_light(Scene& out, vec3 pos, vec3 color, f32 intensity, f32 radius);
void ring(Scene& out, vec3 center, f32 radius, f32 turn, vec4 color, f32 width, int dashes);        // dashed circle on the floor
// where things stand on a map with several floors
bool store_map_here(const MapData* m);                              // the store or the test arena: everything here is as it always was
f32  floor_below(const Sim& s, vec3 p);                             // height of the floor one stands on in front of a machine at p
// lights
void lights_reset(const MapData& m); void lights_event(const SimEvent& e, const Sim& s); void lights_draw(const Sim& s, const View& v, Scene& out);
f32 lamp_level(int group);                                          // what the lamps of a light group show right now, 0..1
// windows that burst (world_glass.cpp)
void glass_reset(const MapData& m, const MapFile& f); void glass_event(const SimEvent& e, const Sim& s); void glass_draw(const Sim& s, Scene& out);
// sky and air
void air_reset(); void air_event(const SimEvent& e, const Sim& s); void air_draw(const Sim& s, const View& v, Scene& out); void air_stage(std::string_view name, Sim& stage);
// attack helicopters, the tank, sentry guns (world_vehicles.cpp)
void vehicles_reset(); void vehicles_event(const SimEvent& e, const Sim& s); void vehicles_draw(const Sim& s, const View& v, Scene& out);
extern f32 storm;                                                   // lightning brightness this frame, 0 = none
} // namespace bf::world
