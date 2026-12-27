// Black Friday - runtime binary asset formats. Little-endian, tightly packed, versioned by magic.
// Writers: art/lib/bfexport.py (meshes, skeletons, clips), tools/bfcook (textures), art/map/*.py (map), --bake (lighting).
// Reader: src/asset/assets.cpp. If you change a struct here you must change every writer in the same edit.
#pragma once
#include "core/math.h"
namespace bf {

// ------------------------------------------------------------------ mesh/<name>.bfm
// FileHeader, then: MeshLod[lod_count], SubMesh[submesh_total], Socket[socket_count], vertices, indices (u32).
// All LODs share the one vertex buffer and index buffer. Front faces are counter-clockwise.
constexpr u32 BFM_MAGIC = 0x334D4642;                      // "BFM3"
enum MeshFlags : u32 { MESH_SKINNED = 1, MESH_LIGHTMAP_UV = 2, MESH_TWO_SIDED_HINT = 4, MESH_VERTEX_COLOR = 8 };
#pragma pack(push, 1)
struct MeshHeader {
    u32 magic, flags, vertex_count, index_count, lod_count, submesh_total, socket_count;
    f32 lo[3], hi[3];                                       // bind-pose bounds
    f32 surface_area_m2;                                    // world m2 of LOD0, for lightmap texel budgeting
    f32 lightmap_fill;                                      // fraction of the unit UV1 square that charts cover
    char skeleton[32];                                      // "" when rigid, else skeleton name e.g. "human"
};
struct MeshLod { u32 first_submesh, submesh_count; f32 max_distance; };   // use this LOD while distance < max_distance
struct SubMesh { u32 first_index, index_count; char material[48]; };      // material name -> data/materials.json
struct Socket { char name[32]; i32 bone; f32 pos[3]; f32 rot[4]; };       // named attach point, bone = -1 for rigid meshes
struct Vertex {                                            // 32 bytes, used by every mesh
    f32 pos[3];
    i16 normal_oct[2];                                      // octahedral, snorm16
    i16 tangent_oct[2];                                     // octahedral; bitangent sign lives in color[3] bit 7
    f32 uv0[2];                                             // material UV, may tile beyond 0..1
    u16 uv1[2];                                             // lightmap UV, unorm16 inside the mesh's own 0..1 chart
};
struct VertexExtra { u8 color[4]; };                       // stream 2 for every mesh: rgb = AO, dirt/wear, wetness/paint mask; a = tangent sign (0 or 255)
struct VertexSkin { u8 joint[4]; u8 weight[4]; };          // stream 3, only when MESH_SKINNED; weights sum to 255
#pragma pack(pop)
// On disk after sockets: Vertex[vertex_count], VertexExtra[vertex_count], (VertexSkin[vertex_count]), u32[index_count].

// ------------------------------------------------------------------ anim/<skeleton>.bfs and anim/<skeleton>.bfa
constexpr u32 BFS_MAGIC = 0x31534642;                      // "BFS1"
constexpr u32 BFA_MAGIC = 0x31414642;                      // "BFA1"
#pragma pack(push, 1)
struct SkeletonHeader { u32 magic, bone_count; };
struct BoneRecord { char name[32]; i32 parent; f32 bind_t[3], bind_r[4]; f32 inv_bind[16]; };  // bind_* is local to parent; parents come first
struct ClipFileHeader { u32 magic, clip_count, bone_count; };
struct ClipRecord { char name[32]; u32 frame_count; f32 fps; u32 flags; u32 first_frame; f32 stride_m; };   // stride_m: ground distance per loop (0 = in place)
struct BoneKey { i16 r[4]; f32 t[3]; };                    // local rotation snorm16, local translation; frames are [frame][bone]
#pragma pack(pop)
enum ClipFlags : u32 { CLIP_LOOP = 1, CLIP_ADDITIVE = 2 };

// ------------------------------------------------------------------ tex/<name>.bft
constexpr u32 BFT_MAGIC = 0x31544642;                      // "BFT1"
enum class TexFormat : u32 { RGBA8_SRGB = 0, RGBA8 = 1, BC7_SRGB = 2, BC7 = 3, BC5 = 4, BC4 = 5, BC6H = 6, RGBA16F = 7, R8 = 8, BC1_SRGB = 9 };
#pragma pack(push, 1)
struct TexHeader { u32 magic; TexFormat format; u32 width, height, mips, layers; };             // then mip0 of every layer, mip1 of every layer, ...
#pragma pack(pop)

// ------------------------------------------------------------------ data/materials.json
// { "<material name>": { "albedo": "tex/x_a", "normal": "tex/x_n", "orm": "tex/x_orm", "emissive": "tex/x_e",
//     "tint": [r,g,b], "rough": 1.0, "metal": 1.0, "emissive_scale": 0, "normal_scale": 1, "uv_scale": 1,
//     "mode": "opaque" | "mask" | "blend" | "glass", "two_sided": false, "clearcoat": 0, "sheen": 0, "wet": 0..1, "detail": "tex/y_n",
//     "surface": "concrete" | "metal" | "wood" | "glass" | "cloth" | "flesh" | "plastic" | "cardboard" | "water" | "dirt" } }
// Texture packing: _a = sRGB albedo (alpha = mask), _n = tangent-space normal XY (BC5, +Y up / OpenGL style),
// _orm = R occlusion, G roughness, B metallic (BC7 linear), _e = sRGB emissive. Missing textures fall back to flat constants.
// tint and emissive_color are linear and multiply the images; rough and metal multiply the _orm channels (so they are the plain value when there is no _orm).
// Optional extras: "emissive_color": [r,g,b] (glow color when there is no emissive image, default white) |
//   "macro": "tex/x_m", "macro_m": 16  = building-scale variation for floors and walls, one repeat every macro_m meters, sampled by WORLD position
//   (x,z where the surface faces up or down, else x+z,y): R albedo x2 (0.5 = unchanged), G roughness shift (rough += G - 0.5), B puddle mask (standing water
//   appears where B > 1 - wetness, smooth over about 0.2), A joint/crack cavity (1 = open surface, multiplies albedo and occlusion, breaks reflections).
enum class Surface : u8 { Concrete, Metal, Wood, Glass, Cloth, Flesh, Plastic, Cardboard, Water, Dirt, Grate, COUNT };             // Grate: open steel grating, the floor of the walkways. Bullets and looks go through it

// ------------------------------------------------------------------ map/<name>.bfmap
constexpr u32 BFMAP_MAGIC = 0x3250414D;                    // "MAP2"
constexpr int LIGHT_GROUPS = 16;                           // see docs/ENGINE.md "Light groups"
enum MapInstFlags : u32 { INST_LIGHTMAPPED = 1, INST_PROBE_LIT = 2, INST_NO_COLLIDE = 4, INST_NO_SHADOW_BAKE = 8, INST_EXTERIOR = 16, INST_SKYLIGHT_GLASS = 32, INST_BREAKABLE = 64 };
#pragma pack(push, 1)
struct MapHeader { u32 magic, instance_count, collider_count, light_count, marker_count, mesh_name_count; f32 lo[3], hi[3]; };
struct MapMeshName { char name[48]; };
struct MapInstance { u32 mesh; u32 flags; u32 light_group; f32 xform[12]; f32 lm_density; f32 tint[4]; };     // xform = 3 rows x 4 cols; lm_density = lightmap texels per meter
struct MapCollider { f32 center[3], half[3], yaw; u8 surface; u8 flags; u16 instance; };                        // yaw-rotated boxes; see ColliderFlags
struct MapLight { u32 type; u32 group; f32 pos[3], dir[3], color[3]; f32 intensity, radius, size[2], cos_inner, cos_outer; f32 flicker; }; // type 0 sphere, 1 spot, 2 rect area, 3 the sun: only its direction counts (dir: where its light goes), intensity = 1, group 14. One per map at most
struct MapMarker { char kind[24]; char name[24]; f32 pos[3]; f32 yaw; f32 a, b, c; };                          // spawns, interactables, breakers, zones...
#pragma pack(pop)
// On disk after MapHeader, in this order: MapMeshName[mesh_name_count], MapInstance[instance_count], MapCollider[collider_count], MapLight[light_count], MapMarker[marker_count]. Nothing follows.
inline u64 map_file_hash(const void* file, size_t size) { u64 h = 14695981039346656037ull; for (size_t i = 0; i < size; i++) { h ^= ((const u8*)file)[i]; h *= 1099511628211ull; } return h; }   // of the whole .bfmap; MapData::hash and LightHeader::map_hash
enum ColliderFlags : u8 { COL_BLOCKS_BULLETS = 1, COL_BLOCKS_MOVE = 2, COL_BLOCKS_SIGHT = 4, COL_LOW_COVER = 8, COL_THIN = 16, COL_PUSHABLE = 32 };    // COL_THIN: bullets penetrate with damage loss. COL_PUSHABLE: moving boxes (carts) that give way when a body leans on them
// Marker kinds: player_spawn, enemy_spawn (a = first wave), rope_spawn (skylight, a = drop height), dog_spawn, drone_spawn, breaker (name = zone),
// zone (a,b = half extents x,z; name = zone name), buy_station, gun_laptop, tech_laptop, atm, armor_counter, tuneup_bench, claw_machine, med_spawn, drink_spawn,
// battery_spawn, cart_spawn, cover (yaw = facing), sniper_nest, door, vending, patrol, camera (name = shot name, used by --shot).

// ------------------------------------------------------------------ map/<name>.bflight  (written by the light baker)
// Header, LightmapRect[instance_count], 4 RGBA8 atlas layers (group 0-3, 4-7, 8-11, 12-15; value = sqrt(irradiance / 4)), 1 RGBA8 dominant-direction layer
// (xyz*0.5+0.5, a = directionality), then the probe volume: per probe, per group, 4 x f16 (SH L1: band0, then x,y,z).
constexpr u32 BFLIGHT_MAGIC = 0x32544C42;                  // "BLT2"
// "BLT3", for the maps that came after the store: 5 to 9 bytes per light pixel instead of 20. The same LightHeader, layers = pictures of light groups (two groups each, at most 8, as many as the map needs), LightmapRect[instance_count], then
// u8 group_of[16] (group in the red and the green of each layer, 255 = none), u8 needs[instance_count] rounded up to 8 (bit k: this thing has light in layer k), layers x BC5 (sqrt(irradiance / 4)), one BC7 (direction, focus), the probes as in BLT2.
constexpr u32 BFLIGHT3_MAGIC = 0x33544C42;
#pragma pack(push, 1)
struct LightHeader { u32 magic, atlas_size, layers, instance_count; f32 probe_lo[3], probe_step[3]; u32 probe_n[3]; u64 map_hash; };
struct LightmapRect { f32 scale[2], offset[2]; };          // atlas_uv = uv1 * scale + offset; scale 0 = not lightmapped
#pragma pack(pop)

// octahedral helpers shared by CPU code
inline void oct_encode(vec3 n, i16 out[2]) { f32 s = 1.f / (std::fabs(n.x) + std::fabs(n.y) + std::fabs(n.z)); f32 u = n.x * s, v = n.y * s; if (n.z < 0) { f32 a = (1 - std::fabs(v)) * (u >= 0 ? 1.f : -1.f), b = (1 - std::fabs(u)) * (v >= 0 ? 1.f : -1.f); u = a; v = b; } out[0] = (i16)std::lround(clampf(u, -1, 1) * 32767.f); out[1] = (i16)std::lround(clampf(v, -1, 1) * 32767.f); }
inline vec3 oct_decode(const i16 e[2]) { f32 u = e[0] / 32767.f, v = e[1] / 32767.f; vec3 n{u, v, 1 - std::fabs(u) - std::fabs(v)}; if (n.z < 0) { f32 a = (1 - std::fabs(n.y)) * (n.x >= 0 ? 1.f : -1.f), b = (1 - std::fabs(n.x)) * (n.y >= 0 ? 1.f : -1.f); n.x = a; n.y = b; } return normalize(n); }
static_assert(sizeof(Vertex) == 32 && sizeof(VertexSkin) == 8);
} // namespace bf
