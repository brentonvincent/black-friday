// Black Friday - readers for the binary formats in formats.h plus the material files. CPU side only, no graphics calls.
// Every reader checks sizes, counts and indices: a damaged file gives `false` and a reason, never a crash.
#pragma once
#include "asset/formats.h"
#include "asset/json.h"
namespace bf {
struct MeshData {
    std::string name; MeshHeader head{}; std::vector<MeshLod> lods; std::vector<SubMesh> subs; std::vector<Socket> sockets;
    std::vector<Vertex> verts; std::vector<VertexExtra> extra; std::vector<VertexSkin> skin; std::vector<u32> indices;
};
bool mesh_read(std::span<const u8> file, MeshData& out, std::string& err);
std::vector<u8> mesh_write(const MeshData& m);              // for tools and tests

struct TexLevel { u32 mip, layer, w, h; u64 off, size; };   // off: into TexData::bytes
struct TexData { TexHeader head{}; std::vector<u8> bytes; std::vector<TexLevel> levels; };
bool tex_read(std::vector<u8> file, TexData& out, std::string& err);
u32 tex_block_bytes(TexFormat f, bool& compressed);          // bytes per texel, or per 4x4 block when compressed
inline u64 tex_level_bytes(TexFormat f, u32 w, u32 h) { bool c; u32 b = tex_block_bytes(f, c); return c ? (u64)((w + 3) / 4) * ((h + 3) / 4) * b : (u64)w * h * b; }

enum class MatMode : u8 { Opaque, Mask, Blend, Glass };
enum class TintFrom : u8 { All, Vertex, Alpha, Off };         // where DrawItem / map instance tint applies: whole surface, vertex color B, albedo alpha, nowhere
struct MaterialDesc {
    std::string name, albedo, normal, orm, emissive, detail, macro; vec3 tint{1, 1, 1}, emissive_color{1, 1, 1}; f32 rough = 1, metal = 0, emissive_scale = 0, normal_scale = 1, uv_scale = 1, clearcoat = 0, sheen = 0, wet = 0, macro_m = 16, cutoff = .5f, detail_scale = 8;
    MatMode mode = MatMode::Opaque; TintFrom tint_from = TintFrom::All; bool two_sided = false; Surface surface = Surface::Plastic;
};
bool material_from_json(std::string_view name, const Json& j, MaterialDesc& out);
void materials_read_all(std::vector<MaterialDesc>& out);     // merges every data/materials/*.json; a name defined twice is reported and the first one wins

struct MapFile {
    std::string name; MapHeader head{}; std::vector<std::string> meshes; std::vector<MapInstance> instances; std::vector<MapCollider> colliders; std::vector<MapLight> lights; std::vector<MapMarker> markers;
    u64 hash = 0;                                           // map_file_hash() of the whole file; a .bflight file belongs to a map when LightHeader::map_hash is the same
};
bool mapfile_read(std::span<const u8> file, MapFile& out, std::string& err);
bool mapfile_load(const char* map_name, MapFile& out);       // "store" -> map/store.bfmap; logs the reason when it fails
inline mat4 map_xform(const MapInstance& i) { mat4 m; for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) m.m[c][r] = i.xform[r * 4 + c]; return m; }

struct LightFile { LightHeader head{}; std::vector<LightmapRect> rects; bool thin = false; u8 group_of[16] = {}; std::vector<u8> needs; std::span<const u8> atlas[9]; std::span<const u16> probes; std::vector<u8> bytes; };      // atlas[0..layers-2] = groups, atlas[layers-1] = direction; spans point into bytes. thin: a BLT3 file, its pictures are compressed; head.layers counts the direction in both
bool lightfile_read(std::vector<u8> file, LightFile& out, std::string& err);
const char* surface_name(Surface s); Surface surface_from(std::string_view s, Surface def);
} // namespace bf
