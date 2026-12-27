// Black Friday - presentation layer. Reads Sim, produces a gfx FrameInput + sounds. Never changes game state.
#pragma once
#include "game/sim.h"
#include "gfx/gfx.h"
#include "audio/audio.h"
#include "anim/anim.h"
namespace bf {
bool machine_here(EnemyType t);                             // is_machine(), and the animals that are machines on this map (data/map/<id>_theme.json): sparks instead of blood
// Collects everything visible this frame. Modules append; app.cpp hands the result to gfx_render().
struct Scene {
    std::vector<DrawItem> draws; std::vector<mat4> bones, prev_bones; std::vector<Light> lights; std::vector<Sprite> sprites; std::vector<Beam> beams; std::vector<u32> hidden; FrameInput frame; UiDrawList ui; f32 dt = 0; f64 time = 0;
    void begin(f64 t, f32 dt); void finish();               // finish() points frame.* at the arrays
    DrawItem& rigid(MeshId m, const mat4& x, const mat4& prev, u32 key, u32 flags = 0);
    DrawItem& skinned(MeshId m, const mat4& x, const mat4& prev, std::span<const mat4> skin, u32 key, u32 flags = 0);        // keeps last frame's bones per key
    std::unordered_map<u32, std::vector<mat4>> last_bones, this_bones;
    DrawItem& moving(MeshId m, const mat4& x, u32 key, u32 flags = 0);      // like rigid(), but remembers last frame's transform by itself; key + mesh must be unique per object
    void outlines();                                        // "set outlines on": every sprite, beam and lamp of this frame as a thin line on top of the picture, to check place and timing
    struct Past { u32 frame = 0; mat4 x; }; std::unordered_map<u64, Past> past; u32 frame_no = 0;
};
// Keys are stable per object for the whole match. Use one kind per module so they never collide.
enum class KeyKind : u8 { Player = 1, Enemy, Cart, Pickup, Placed, Projectile, Fixture, Aircraft, Rope, Door, Viewmodel, Menu, Debris, Test };
constexpr u32 scene_key(KeyKind kind, u32 index, u32 part = 0) { return (u32)kind << 24 | (index & 0xffff) << 8 | (part & 0xff); }
// Smooth motion between 60 Hz ticks: push() the state every frame (same tick twice is fine), then read it at the render time. Jumps snap instead of smearing.
struct TickTrack {
    u32 t0 = 0, t1 = 0; vec3 p0, p1; f32 a0 = 0, a1 = 0; bool any = false;                                   // a = any angle, usually yaw
    void push(u32 tick, vec3 p, f32 angle = 0) {
        if (any && tick == t1) { p1 = p; a1 = angle; return; }
        bool jump = !any || tick < t1 || tick - t1 > 30 || length2(p - p1) > 9.f; t0 = t1; p0 = p1; a0 = a1; t1 = tick; p1 = p; a1 = angle; any = true;
        if (jump) { t0 = t1 - 1; p0 = p; a0 = angle; }
    }
    f32 k(f32 alpha) const { f32 n = (f32)(t1 - t0); return n > 0 ? sat((n - 1.f + alpha) / n) : 1.f; }
    vec3 pos(f32 alpha) const { return lerp(p0, p1, k(alpha)); } f32 angle(f32 alpha) const { return a0 + wrap_pi(a1 - a0) * k(alpha); }
};
struct View { int me = 0; f32 alpha = 1; vec3 eye; quat rot; f32 fov_y = 1; bool third_person = false; };    // alpha = position between the last two ticks
// camera.cpp: eye position, recoil, bob, landing dip, shake, death cam, menu cameras
void camera_update(const Sim& s, View& v, f32 dt); void camera_event(const SimEvent& e, const Sim& s, int me); void camera_shake(f32 amount, f32 seconds);
void camera_reset();                                        // new match or map: forget springs, shake and the death view
void camera_aim(f32 yaw, f32 pitch);                        // newest mouse aim of the local player: shown this frame instead of at the next tick
f32  camera_zoom(const Player& p);                          // how much the held gun magnifies right now: 1 = hip, 4 = 4x scope. Mouse speed divides by it
void camera_spectate(int step);                             // while dead: next (+1) or previous (-1) teammate
bool camera_marker(const MapData& m, std::string_view name, vec3& pos, quat& rot, f32& fov_y);               // a `camera` marker of the map: a = pitch, b = vertical field of view, both in radians (0 = the player's setting)
void camera_menu(const MapData& m, std::string_view marker, View& v, f32 dt);                                // slow drift around a camera marker for title, menus and loading
f32  fall_shown(const Sim& s, int pid, f32 alpha = 1);      // whoever fell out of the map (game/falls.h): his body stops at a depth, but on the screen he goes on falling, so many meters below it. 0 = he is not falling
f32  fov_y_from_deg(f32 fov_deg);                           // GfxSettings::fov_deg (horizontal at 16:9) -> vertical radians
// viewmodel.cpp: first-person arms and gun, all handling animation
void viewmodel_reset(); void viewmodel_draw(const Sim& s, const View& v, Scene& out); void viewmodel_event(const SimEvent& e, const Sim& s, int me); bool viewmodel_muzzle(vec3& world_pos, vec3& dir);
vec3 viewmodel_bend(const Player& p, f32 dt);                // how far the eye of the local player bends down (y) and ahead (z) while he sets a claymore or a sentry gun on the floor: camera_update() adds it, turned by his yaw
vec4 viewmodel_climb(const Sim& s, const Player& p, f32 feet_y, f32 dt); // what climbing a ladder does to the eye: xyz = how far it is moved (world), w = roll. For camera_update()
bool viewmodel_shield(mat4& at);                             // where the riot shield of the local player stands right now, in the world (origin and axes of the mesh shield_riot), for sparks and splinters on it. false = he does not hold it up
// characters.cpp: enemies, teammates, dogs, drones, ragdolls, ropes
void characters_reset(); void characters_draw(const Sim& s, const View& v, Scene& out); void characters_event(const SimEvent& e, const Sim& s);
bool characters_lamp(const Sim& s, const View& v, int player, vec3& pos, vec3* dir = nullptr); // the lamp on a teammate's shoulder strap in this frame, for the beam of his flashlight. false = not drawn yet. dir: changed only while his body decides where it shines (he kneels over a friend)
void characters_floor_shield(const Sim& s, const View& v, Scene& out, int slot);          // a riot shield on the floor, the pickup in this slot of Sim::pickups: it falls out of the hand of whoever had it and then lies flat (called by world_view.cpp)
bool characters_muzzle(bool enemy, int index, vec3& pos, vec3& dir);                      // muzzle of the gun as it was drawn last (index into Sim::enemies or players), for flashes, tracers and smoke
// fx.cpp: particles, tracers, decals, muzzle and explosion lights, casings, rain
void fx_reset(); void fx_event(const SimEvent& e, const Sim& s, const View& v); void fx_update(const Sim& s, const View& v, f32 dt); void fx_draw(const View& v, Scene& out);
void fx_sparks(vec3 pos, vec3 dir, int count);              // electric sparks that spray along dir and bounce: dead breaker panels, broken lamps (called by world_view.cpp)
void fx_dust(vec3 middle, vec3 half, f32 amount);           // something big gives way: dust and splinters out of a box of this size (called by world_view.cpp for blocks)
// world_view.cpp: carts, pickups, claymores, laptops, helicopters, store lights (flicker, blackout, lightning), flashlights
void world_reset(const MapData& m); void world_event(const SimEvent& e, const Sim& s); void world_draw(const Sim& s, const View& v, Scene& out);
void world_stage(std::string_view name, Sim& stage);         // behind menus: fills an idle Sim with what stands around for "title" or "loading" (lone figure, rain); world_draw() then adds the helicopter, cart and flare. "" = back to a match
f32  world_hang_height(const Sim& s, vec3 over);            // so high hangs the helicopter that lets men down here (as in the picture)
bool world_under_sky(const Sim& s, vec3 p);                 // true where rain falls: parking lot, under leaking and broken skylights
// soundscape.cpp: SimEvent -> sound, loops (rain, hum, helicopter, radio), music, announcer
void sound_reset(); void sound_event(const SimEvent& e, const Sim& s, const View& v); void sound_update(const Sim& s, const View& v, f32 dt); void sound_menu(bool on);
} // namespace bf
