// Black Friday - renderer public API. Game/client code only ever talks to the GPU through this file.
// One-way data flow: the client fills a FrameInput each frame, the renderer draws it. The renderer never reads game state.
#pragma once
#include "core/math.h"
#include "asset/formats.h"
#include "ui/draw.h"
namespace bf {

using MeshId = u32;                                        // 0 = none
struct MeshInfo { std::string name, skeleton; aabb bounds; bool skinned = false; std::vector<Socket> sockets; std::vector<std::string> submeshes; u32 tris = 0; };

enum class RtMode : u8 { Off, Medium, High };              // Off: screen-space reflections + probes. Medium: half-res traced reflections and contact shadows. High: full quality.
constexpr int FPS_FREE = 1000;
struct GfxSettings {
    int width = 1920, height = 1080; bool fullscreen = true, vsync = false; int fps_cap = 0;          // fps_cap: 0 = as many as the monitor shows, FPS_FREE or more = no limit
    f32 render_scale = 1.f;                                 // 0.5..1, temporal upscaling to output size
    RtMode rt = RtMode::Medium; u8 shadows = 2, volumetrics = 2, textures = 2, effects = 2;   // 0 low .. 3 ultra
    bool motion_blur = false, film_grain = true; f32 brightness = 1.f, fov_deg = 80.f;       // horizontal-ish FOV at 16:9
};
struct GfxInit { void* sdl_window = nullptr; int width = 1920, height = 1080; bool headless = false, validation = false; GfxSettings settings; std::function<void()> busy; };      // busy: called many times a second while gfx_init takes its time, so that the window can answer the desktop

// ---- per-frame scene description ----
enum DrawFlags : u32 { DRAW_VIEWMODEL = 1, DRAW_NO_SHADOW = 2, DRAW_NO_REFLECT = 4, DRAW_OUTLINE = 8, DRAW_BLEND = 16, DRAW_ONLY_REFLECT_SHADOW = 32, DRAW_OUTLINE_SEEN = 64, DRAW_HANDS = 128, DRAW_HELD_BY = 256 };   // ONLY_REFLECT_SHADOW: your own body, seen only in mirrors/shadows. OUTLINE_SEEN (with OUTLINE): no line where something stands in front, for things that should not shine through walls
// DRAW_HELD_BY << n on somebody's body and gun together with LIGHT_HELD_BY << n on his lamp (n 0..3): that lamp throws no shadow of him, or his own hands and gun would stand in the middle of the beam
struct DrawItem {
    MeshId mesh = 0; mat4 xform, prev_xform; i32 bones = -1, prev_bones = -1;   // offsets into FrameInput::bones / prev_bones
    u32 flags = 0; vec4 tint{1, 1, 1, 1}; f32 emissive = 1.f, wet = 0.f; vec3 outline; f32 outline_strength = 1.f; u8 heat = 0; u64 submesh_mask = ~0ull; u32 key = 0;   // key: stable per object across frames. heat: how warm it is for the holographic sight, 1 .. 127, + 128 = a friend
};
enum class LightType : u8 { Point, Spot };
enum LightFlags : u8 { LIGHT_SHADOW = 1, LIGHT_VOLUMETRIC = 2, LIGHT_SOFT_NEAR = 4, LIGHT_WALL = 8, LIGHT_HELD_BY = 16 };       // WALL: a lamp without shadow that hangs on an outer wall, `wall` points into the room: it reaches nothing behind the wall, nothing that is marked as outside and no outer side of the walls beside it
                                                                                            // SOFT_NEAR: for lamps in a hand. Closer than about 5 m it gets hardly any brighter, so that nobody right in front of you turns white
struct Light { LightType type = LightType::Point; u8 flags = 0; vec3 pos, dir{0, 0, -1}, color{1, 1, 1}; f32 intensity = 1.f, radius = 5.f, cos_inner = .95f, cos_outer = .85f, source_radius = .05f; vec3 wall; };       // wall: only for LIGHT_WALL
enum SpriteFlags : u16 { SPRITE_ADDITIVE = 1, SPRITE_LIT = 2, SPRITE_STRETCH = 4, SPRITE_VIEWMODEL = 8, SPRITE_SOFT = 16, SPRITE_FLAT = 32 };     // STRETCH: the picture's left-to-right side lies along `axis` (world), size = width, size * stretch = length, pos = middle. FLAT: lies in the plane across `axis` (ripples, rings and rolling dust on a floor)
struct Sprite { vec3 pos; f32 size = .1f; vec4 color{1, 1, 1, 1}; f32 rot = 0, frame = 0; u16 tex = 0, flags = 0; vec3 axis; f32 stretch = 0, heat = 0; };       // tex = index into the FX atlas, see fx_sprite(). heat: how strongly the fire inside the smoke glows by itself (glow map = blue of fx_atlas_m), on top of a lit sprite
struct Beam { vec3 a, b; f32 width = .02f; vec4 color{1, 1, 1, 1}; u16 tex = 0, flags = SPRITE_ADDITIVE; };
struct Decal { vec3 pos; quat rot; vec3 size{.1f, .1f, .1f}; u16 tex = 0; vec4 tint{1, 1, 1, 1}; f32 rough = -1.f, life = 60.f, frame = 0; };               // projects along local -Z. frame: which of the pictures of this name
struct Camera { vec3 pos; quat rot; f32 fov_y = 1.0f, viewmodel_fov_y = .9f, znear = .05f; };
struct PostParams {
    f32 exposure = 1.f, damage = 0.f, low_health = 0.f, flash = 0.f, blur = 0.f, desaturate = 0.f, droplets = 0.f, dof_viewmodel = 0.f, dof_focus = 0.f, vignette = .3f, fade_black = 0.f; vec3 tint{1, 1, 1};
    f32 heat = 0.f, heat_left = 1.f;                        // the glass of a holographic sight shows heat through walls: how much of it (0 = off), and how much charge is left
    f32 scope = 0.f, scope_power = 4.f; vec2 scope_at;       // 0..1: the eye is behind a scope, its round picture with the aiming mark takes over the screen. scope_power: 4 or 8, which mark. scope_at: where the middle of the rear lens is on the screen, in half picture heights from the middle, y up
};                                                         // droplets: rain water on the visor/lens, 0..1
// Baked light groups that mean the same on every map but the store (docs/ENGINE.md has those of the store): 1 to 11 are the areas 0 to 10. LIGHT_OUT: the twelfth area, or on a map that does not need it a group of its own (the bells of the carrier).
constexpr int LIGHT_SKY = 0, LIGHT_RED = 12, LIGHT_ALWAYS = 13, LIGHT_SUN = 14, LIGHT_OUT = 15;
struct Sky {                                                // what is around the level. kind 0: the storm over the store, nothing else in here counts. kind 1: an open sky over an endless sea, calculated from an hour of the map's card
    u8 kind = 0; f32 sun_high = -10.f, sun_side = 0.f;      // where the sun stands: degrees above the horizon, and to which side, like yaw (0 = north, 90 = west). While the stars are out it is the moon
    vec3 zenith, horizon, sun; f32 stars = 0.f, haze = 0.f, clouds = 0.f;      // brightness of the sky straight above and at the horizon; light of the sun on a white wall that faces it (0 = none). From 0 to 1: how many stars, how thick the haze over the sea, how much of the sky the clouds cover
};
Sky sky_blend(const Sky& a, const Sky& b, f32 k);           // from one hour (k = 0) to another (k = 1). The sun takes the short way around
void sky_light(const Sky& s, std::array<vec3, LIGHT_GROUPS>& group_light);      // what sky and sun give to the level: fills the groups LIGHT_SKY and LIGHT_SUN. Leaves everything as it is for kind 0
struct Weather { f32 rain = 0.f, lightning = 0.f, wetness = .35f, fog = 1.f; vec3 wind{.6f, 0, .2f}; };
struct FrameInput {
    f64 time = 0; f32 dt = 1.f / 60.f; Camera cam; bool camera_cut = false;
    std::span<const DrawItem> draws; std::span<const mat4> bones, prev_bones;   // skinning matrices (model space, already multiplied by inv_bind)
    std::span<const Light> lights; std::span<const Sprite> sprites; std::span<const Beam> beams;
    std::array<vec3, LIGHT_GROUPS> group_light{};           // RGB multiplier per baked light group: blackouts, flicker and lightning are done with this
    std::array<vec4, 8> black_spots{};                      // patches of the store where its own light is gone: x, z, radius, how black (0..1, 0 = not used). Torches, muzzle flashes and fires still work there
    std::array<vec2, 8> black_tall{};                       // the same patches: the lowest and the highest place they reach, on maps with several floors. 0, 0 = every height
    std::span<const u32> hidden_instances;                  // broken glass, opened doors...
    PostParams post; Weather weather; Sky sky; const UiDrawList* ui = nullptr;
};
struct GfxStats { f32 cpu_ms = 0, gpu_ms = 0; u32 draws = 0, tris = 0; u64 vram_used = 0, vram_budget = 0; std::string gpu; std::vector<std::pair<std::string, f32>> passes; bool rt_supported = false; f32 exposure = 1, scene_luminance = 0; };      // exposure: what the eye adaptation multiplies the picture with right now; scene_luminance: the brightness it sees

// ---- lifetime ----
bool gfx_init(const GfxInit& init);
void gfx_shutdown();
void gfx_resize(int w, int h);
void gfx_apply_settings(const GfxSettings& s);
const GfxSettings& gfx_settings();
bool gfx_load_assets(const std::function<void(f32 progress, const char* what)>& progress = {}, const char* map = "store");     // materials, models and images for this map: what data/shared.txt lists, and what the map file places. The numbers of meshes and images stay the same on every map
bool gfx_first_picture(f32 done);                          // from gfx_init until the first map: the loading screen as a photo, with its line at 0..1. false: there is no photo (headless, or its file is missing)
bool gfx_load_map(const char* name, const std::function<void(f32 progress, const char* what)>& progress = {});      // static world + baked lighting ("" unloads). When the things of another map are loaded, it changes them first, which takes seconds: progress is for the loading screen
bool gfx_sharpen(u64 bytes = 8ull << 20);                   // once per picture in a quiet moment (menu, break between two waves): when textures had to be small because the card's memory was taken, and it is free again, brings the full ones back, about this much per call. true = it did something

// ---- lookups (cheap, stable for the whole run; unknown names log once and return a visible magenta box) ----
MeshId gfx_mesh(std::string_view name);
const MeshInfo& gfx_mesh_info(MeshId id);
bool gfx_socket(MeshId id, std::string_view name, vec3& pos, quat& rot, i32* bone = nullptr);
TexId gfx_texture(std::string_view name);                  // for UI images, e.g. "ui/icon_ar"
vec2 gfx_texture_size(TexId t);
TexId gfx_upload_rgba8(const u8* px, int w, int h, bool srgb);   // runtime textures (font atlas, minimap)
u16 fx_sprite(std::string_view name);                      // index of an effect sprite, e.g. "smoke", "muzzle_a", "bullet_concrete"

// ---- per frame ----
void gfx_add_decal(const Decal& d);
void gfx_clear_decals();
void gfx_render(const FrameInput& f);                      // draws and presents (or keeps the image for gfx_save_png when headless)
bool gfx_save_png(const char* path);                       // last rendered frame
GfxStats gfx_stats();
std::string gfx_memory_list(size_t lines);                  // what lies in video memory, the largest first; 0: everything

// ---- offline tools (development machine, needs ray tracing hardware) ----
struct BakeSettings { int atlas = 4096, samples = 512, bounces = 6, probe_samples = 1024; f32 probe_step = 1.0f; bool preview = false; };
bool gfx_bake_lighting(const char* map, const BakeSettings& s);   // writes data/map/<map>.bflight
} // namespace bf
