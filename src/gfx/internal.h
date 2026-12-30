// Black Friday - what the renderer's own files share. The frame is described in src/gfx/README.md.
#pragma once
#include "asset/assets.h"
#include "gfx/gfx.h"
#include "gfx/shared.h"
#include "gfx/vk.h"
namespace bf {
using namespace gpu_t;
constexpr u32 MAX_DYNAMIC = 4096, MAX_SKINNED_VERTS = 600000, BODY_VERTS = 540000;   // moving things per frame, vertices the skinning pass may write per frame, and how many of them the picture takes (the mirrors want some bodies at another level)
constexpr u32 DYNAMIC_DRAWS[BUCKET_COUNT] = {6144, 2048, 2048, 2048};                // room for moving things in every indirect draw list
constexpr VkFormat FMT_DEPTH = VK_FORMAT_D32_SFLOAT, FMT_NR = VK_FORMAT_A2B10G10R10_UNORM_PACK32, FMT_MOTION = VK_FORMAT_R16G16_SFLOAT, FMT_HDR = VK_FORMAT_B10G11R11_UFLOAT_PACK32, FMT_FINAL = VK_FORMAT_R8G8B8A8_UNORM;

// ---- CPU copies of the GPU tables ----
struct MeshLodRec { u32 first_sub, sub_count, first_vertex, vertex_count; f32 max_dist; };
struct MeshRec { MeshInfo info; std::vector<MeshLodRec> lods; std::vector<aabb> bone_box; u32 vertex_base = 0, skin_base = 0, bones = 0; bool see_through = false, lightmap_uv = false, absent = false; f32 area = 0; };      // see_through: at least one submesh is glass or blended. absent: this map does not need it (load_list.cpp), so only its name and number are here
struct MaterialRec { MaterialDesc desc; GpuMaterial gpu; };
struct TextureRec { std::string name; Image img; vec2 size; vec3 average{1, 1, 1}; bool asked = false; };      // no img: no map needs it at the moment, its place in the table stays (tex_drop). asked: somebody wanted it by name, so it never goes

struct SkinJob { u32 mesh, lod, dst, bones, prev_bones; };     // dst: first vertex in the skinned part of the pool; bones: offsets into FrameInput
struct CpuDraw { f32 dist; u32 inst, sub; u8 bucket; bool viewmodel; };              // draws recorded one by one: the gun, and everything see-through (sorted)
struct ShadowSlot { mat4 vp; vec3 pos; f32 radius; vec4 planes[6]; };

struct MapLook {                                            // what surrounds the level: from data/map/<name>_card.json. The store has no such file, it is what stands here
    std::vector<f32> floors{0.f}; bool rain = true, open_below = false, open_sky = false;      // floors: heights, lowest first. rain: it can rain here. open_below: no ground, one can fall out of the level. open_sky: the card has hours, so the sky is the one of sky_open.glsl
    int light_size = 0;                                     // width of the baked light picture, 0 = the baker's own choice
    u32 tex_clouds = 0, tex_sea = 0; f32 sun_side = 0;      // pictures of the open sky (art/sky); where the sun stands in the first hour of the card, degrees
    f32 floor_at(f32 y) const { f32 at = floors.front(); for (const f32 h : floors) if (h <= y + .3f) at = h; return at; }      // the floor below this height
};
struct MapState {                                           // the loaded level
    bool loaded = false; MapFile file; std::vector<u32> see_through; std::vector<GpuInst> inst; u32 bucket_cap[BUCKET_COUNT] = {}; bool baked = false;
    Image lightmap, light_way; bool thin = false; u8 group_of[16] = {}; Buffer probes; u32 probe_n[3] = {1, 1, 1}; vec3 probe_lo, probe_step{1, 1, 1}; aabb bounds; std::vector<GpuLight> lights; std::vector<f32> lamp_seen; vec3 group_color[LIGHT_GROUPS]; bool group_known[LIGHT_GROUPS] = {}; MapLook look; vec3 sun_dir; bool has_sun = false;      // thin: the light is a BLT3 file (src/asset/formats.h), two groups per layer of lightmap, their direction in light_way. group_color: the map's own color of each light group. sun_dir: where its light goes
};
// Collision boxes with a tree over them: quick ray tests on the CPU for the light solution that is used until a real bake exists.
struct BoxWorld {
    struct Box { vec3 c, h; f32 cs, sn; }; struct Node { aabb b; i32 first, count; }; std::vector<Box> boxes; std::vector<Node> nodes;
    void build(); bool ray(vec3 o, vec3 d, f32 tmax, f32& t, vec3& n) const; bool blocked(vec3 o, vec3 d, f32 tmax) const; bool inside(vec3 p) const;
};
// Packing for the graphics card.
inline u16 half_of(f32 v) { u32 x; std::memcpy(&x, &v, 4); u32 s = x >> 16 & 0x8000; i32 e = (i32)(x >> 23 & 255) - 112; u32 m = x & 0x7fffff; if (e <= 0) { if (e < -10) return (u16)s; m |= 0x800000; u32 k = (u32)(14 - e); return (u16)(s | ((m + (1u << (k - 1))) >> k)); } if (e >= 31) return (u16)(s | 0x7bff); u32 r = (u32)e << 10 | m >> 13; if (m & 0x1000) r++; return (u16)(s | std::min(r, 0x7bffu)); }
inline u32 pack_oct(vec3 n) { f32 l = std::fabs(n.x) + std::fabs(n.y) + std::fabs(n.z); if (l < 1e-9f) return 0; f32 x = n.x / l, y = n.y / l; if (n.z < 0) { f32 ox = x; x = (1 - std::fabs(y)) * (ox >= 0 ? 1.f : -1.f); y = (1 - std::fabs(ox)) * (y >= 0 ? 1.f : -1.f); } auto q = [](f32 v) { return (u32)(u16)(i16)std::lround(clampf(v, -1.f, 1.f) * 32767.f); }; return q(x) | q(y) << 16; }      // = packSnorm2x16
inline u32 pack_color(vec3 c) { f32 m = std::max({c.x, c.y, c.z, 1e-6f}); int e = std::clamp((int)std::floor(std::log2(m)) + 1, -15, 16); f32 k = std::exp2(9.f - (f32)e); if (m * k > 511.4f && e < 16) { e++; k *= .5f; } auto q = [&](f32 v) { return (u32)std::clamp((int)std::lround(v * k), 0, 511); }; return q(c.x) | q(c.y) << 9 | q(c.z) << 18 | (u32)(e + 15) << 27; }      // 9 bits per color + shared exponent
struct FrameCtx {                                           // handed to every pass
    VkCommandBuffer cmd = VK_NULL_HANDLE; const FrameInput* in = nullptr; Globals* g = nullptr; bool history = false; int shadow_count = 0; ShadowSlot shadow[MAX_SHADOWS];
    std::vector<GpuInst> dyn; std::vector<GpuXf> prev; std::vector<SkinJob> skins; std::vector<CpuDraw> vm, blend; std::vector<GpuLight> lights; bool outlines = false; vec4 planes[6]; FrameMem dyn_mem; GpuView* views = nullptr;
    bool own_reflections = false, own_occlusion = false;    // set in Part::frame by a part that fills R.refl[1] + R.refl_info[1], or R.ao[1], in Stage::ScreenLight; the screen-space version is then left out
};
struct Pipes { Pipe pre, pre_mask, shadow, shadow_mask, fwd, blend, sky, cull, hzb, cluster, lamp_tiles, skin, relight, taa, bloom_down, exposure, tonemap, ui, blur, lut_brdf, lut_noise, ssr, ssr_filter, ao, ao_filter; };

// ---- parts: pieces of the renderer in files of their own ------------------------------------------------------------------
// A table of functions per piece, listed in PARTS (gfx.cpp) and called in that order. Leave out what you do not need. src/gfx/outline.cpp is a small complete example, README.md explains the stages.
enum class Stage : u8 {
    Geometry,                                               // moving bodies are skinned: build or refit ray tracing structures
    Depth,                                                  // depth, normal + roughness and motion of all solid things exist; decals can still change R.nr here
    ScreenLight,                                            // shadow maps and light grid too: reflections, occlusion, light in the haze
    Lit,                                                    // solid things and the sky are in R.hdr
    Picture,                                                // see-through things too: particles, rain; the anti-aliasing comes next
    Final                                                   // R.final is finished, only the interface is missing
};
struct Part {
    const char* name;
    bool (*start)() = nullptr;                              // once, everything else is ready: pipelines, fixed images. false = this part stays off, the game goes on without it
    void (*stop)() = nullptr;                               // free what start() made (pipelines are freed by themselves); the card is idle here and in the next three
    void (*size)(bool create) = nullptr;                    // images that follow R.w x R.h or R.out_w x R.out_h: false = free them, true = make them. Must stand two calls of the same kind in a row
    void (*assets)() = nullptr;                             // meshes, materials and textures were loaded (again)
    void (*map)(bool loaded) = nullptr;                     // true: a level was loaded into R.map; false: it is about to go
    void (*frame)(FrameCtx&) = nullptr;                     // the scene of this frame is known, nothing is recorded yet: fill your numbers in *f.g
    void (*pass)(FrameCtx&, Stage) = nullptr;               // record your commands
};
extern const Part part_rt, part_bounce, part_outline, part_heat, part_decals, part_air, part_rain, part_sprites, part_post, part_lens, part_sun;
void parts_size(bool create); void parts_map(bool loaded); void parts_run(FrameCtx& f, Stage s);

struct Renderer {
    GfxInit init; GfxSettings set; bool ready = false, headless = false; int out_w = 0, out_h = 0, w = 0, h = 0;      // out = window, w/h = internal render size
    Pipes pipe;
    // geometry pool: static vertices, then MAX_SKINNED_VERTS written by skinning
    Buffer pos, nt, attr, index, skin, prev_pos, meshes_buf, lods_buf, subs_buf, mats_buf; u32 static_verts = 0;
    // instances: map first, then this frame's moving things
    Buffer inst, visible, cmds, draws, counts, clusters, tiles, exposure, stats[FRAMES]; u32 map_count = 0, view_cap = 0, bucket_first[BUCKET_COUNT] = {}, bucket_cap[BUCKET_COUNT] = {};
    std::vector<MeshRec> meshes; std::unordered_map<std::string, u32> mesh_by_name; std::vector<GpuSub> subs; std::vector<MaterialRec> mats; std::unordered_map<std::string, u32> mat_by_name;
    std::vector<TextureRec> textures; std::unordered_map<std::string, u32> tex_by_name; std::unordered_map<u32, vec3> tex_info /* width, height, 1 = decoded from sRGB */; std::unordered_map<std::string, bool> complained; u32 tex_less = 0 /* the largest allowed texture is halved so many times, because the card is short of memory */;
    u32 bodies = 0, bodies_simpler = 0;                      // of the last picture: how many bodies it shows, and how many of them simpler than their distance asks for (there were too many)
    MapState map; std::string asset_map;                    // asset_map: whose things are loaded, a name from LoadList::name_of()
    // images that depend on the picture size
    Image depth, nr, motion, hdr, taa[2], hzb, bloom, final, ui_blur, ao[2], half_z, refl[3], refl_info[3]; u32 taa_cur = 0; bool history_ok = false, refl_ok = false;      // refl: 0 = raw, 1 = this frame, 2 = the last frame (only when refl_ok)
    Image white, black, lut_brdf, noise, shadow, probe[3], probe_walls; VkImageView shadow_layer[MAX_SHADOWS] = {}; u32 shadow_size = 0;
    std::array<vec3, LIGHT_GROUPS> relit{}; bool relight_needed = true; f32 fallback_exposure = 1.f;
    // last frame
    mat4 prev_view, prev_proj, prev_vm_proj; vec3 prev_cam; vec2 prev_jitter; u32 frame = 0; bool have_prev = false;
    // switches for tools and tests
    u32 debug = 0; bool freeze_jitter = false, material_samples = false, rest_by_thread = false /* tests: images that rest are read by a thread also without a window */; int force_lod = -1;      // material_samples: load "*ball:<material>" and "*box:<material>" for every material
    std::vector<Decal> decals; GfxStats stat; f32 cpu_ms = 0;
};
extern Renderer R;

// ---- small helpers for passes ----
inline void bind(VkCommandBuffer c, const Pipe& p) { vk.CmdBindPipeline(c, p.point, p.h); }
template <class T> inline void push(VkCommandBuffer c, const T& t) { static_assert(sizeof(T) <= 128); vk.CmdPushConstants(c, g_layout, VK_SHADER_STAGE_ALL, 0, sizeof(T), &t); }
inline void dispatch_px(VkCommandBuffer c, u32 w, u32 h, u32 group = 8) { vk.CmdDispatch(c, (w + group - 1) / group, (h + group - 1) / group, 1); }
struct Attach { VkImageView view; VkAttachmentLoadOp load; VkClearColorValue clear; };
void begin_draw(VkCommandBuffer c, u32 w, u32 h, std::span<const Attach> color, VkImageView depth = VK_NULL_HANDLE, VkAttachmentLoadOp depth_load = VK_ATTACHMENT_LOAD_OP_LOAD, bool depth_write = true);     // sets viewport and scissor too
void end_draw(VkCommandBuffer c);
void set_depth(VkCommandBuffer c, bool test, bool write, VkCompareOp op, VkCullModeFlags cull = VK_CULL_MODE_BACK_BIT);
void cull(FrameCtx& f, u32 view, u32 phase, u32 count, u32 first = 0); void lists_ready(VkCommandBuffer c); void draw_view(FrameCtx& f, u32 view, const Pipe& solid, const Pipe& mask);      // instances first .. first + count - 1 make the draw list of a view, a barrier, then the list is drawn
void draw_one(FrameCtx& f, const CpuDraw& d);               // one submesh of one instance with the bound pipeline (vertex shader mesh.vert)
bool sphere_in(const vec4* planes, int n, vec3 c, f32 r);
void frustum_planes(const mat4& vp, vec4 out[6], bool far_plane);
void complain_once(const std::string& what);                // logs a message one time per run

// ---- sun.cpp ----
bool sun_reaches_view(const FrameCtx& f, vec3 center, f32 radius);      // its shadow may fall into the picture
// ---- load_list.cpp ----
struct LoadList {                                           // what one map needs on the card
    std::string map; bool store = true;                     // map: the section of data/shared.txt it was made from; a map without one takes the things of the store
    std::vector<std::string> wanted, mine, others, kept, placed;  // names and beginnings of names: of every map and this one | of the other maps | that the store keeps although they look like another map's. placed: models in the map file, sorted
    explicit LoadList(std::string_view name); static std::string name_of(std::string_view map); bool mesh(std::string_view name) const, foreign(std::string_view name) const, is_placed(std::string_view name) const, own(std::string_view name) const;
};
// ---- assets.cpp ----
bool assets_init(); void assets_shutdown(); bool assets_load(const std::function<void(f32, const char*)>& progress, const char* map = "store"); bool assets_fit(const char* map) /* are the things of this map loaded? */; void textures_reload(); void textures_rest(const FrameInput& in) /* wakes the images of what is large in this picture */; void textures_rest_map() /* after a level was loaded */; void make_room(const std::function<void()>& create);
u32 texture_load(const std::string& name), texture_ask(const std::string& name);      // index into R.textures, 0 = missing (logged once). ask: for everything that is not named by a material: it stays when the map changes
u32 mesh_add(const MeshData& m);                             // before the pool is uploaded
u32 material_find(std::string_view name);                    // unknown names give the loud checkerboard
// ---- map.cpp ----
f32 lamp_mirror_visible(size_t lamp, vec3 cam, f32 floor, f32 dt);      // 0..1, smoothed: does a level floor show this lamp to the camera, or is a wall in between?
bool map_load_render(const char* name, const std::function<void(f32)>& building = {}) /* building: shaders of another kind of level are being made, 0 to 1 */; void map_unload(); void lists_rebuild(); void lights_fallback();
// ---- targets.cpp ----
void boot_start(); bool boot_frame(f32 done); void boot_stop();      // boot.cpp: the picture before the first picture
void targets_create(); void targets_destroy(); void shadow_create(); void luts_create();
// ---- scene.cpp: turns FrameInput into GPU tables ----
bool scene_build(FrameCtx& f);
// ---- passes ----
void pass_upload(FrameCtx& f); void pass_skin(FrameCtx& f); void pass_relight(FrameCtx& f); void pass_prepass(FrameCtx& f); void pass_shadows(FrameCtx& f); void pass_clusters(FrameCtx& f); void pass_screen_light(FrameCtx& f);
void pass_forward(FrameCtx& f); void pass_blend(FrameCtx& f); void pass_post(FrameCtx& f); void pass_ui(FrameCtx& f);
bool png_write(const char* path, const u8* rgba, int w, int h, bool alpha);
} // namespace bf
