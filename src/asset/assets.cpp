#include "asset/assets.h"
#include <algorithm>
namespace bf {
static std::string fixed_name(const char* p, size_t n) { size_t l = 0; while (l < n && p[l]) l++; return {p, l}; }
template <size_t N> static void set_name(char (&dst)[N], std::string_view s) { std::memset(dst, 0, N); std::memcpy(dst, s.data(), std::min(s.size(), N - 1)); }
template <class T> static bool take(std::span<const u8> f, size_t& at, u64 count, std::vector<T>& out) {
    if (count > (f.size() - at) / sizeof(T)) return false;
    out.resize((size_t)count); if (count) std::memcpy((void*)out.data(), f.data() + at, (size_t)count * sizeof(T)); at += (size_t)count * sizeof(T); return true;
}
static bool finite(const f32* p, size_t n) { for (size_t i = 0; i < n; i++) if (!std::isfinite(p[i])) return false; return true; }

// ---- meshes ----
bool mesh_read(std::span<const u8> f, MeshData& m, std::string& err) {
    m = MeshData{}; auto bad = [&](const char* e) { err = e; return false; };
    if (f.size() < sizeof(MeshHeader)) return bad("file is too short");
    std::memcpy(&m.head, f.data(), sizeof m.head); MeshHeader& h = m.head; size_t at = sizeof h;
    if (h.magic != BFM_MAGIC) return bad("not a BFM3 mesh");
    if (!h.lod_count || h.lod_count > 8 || !h.submesh_total || h.submesh_total > 512 || h.socket_count > 256 || !h.vertex_count || !h.index_count || h.vertex_count > 20000000 || h.index_count > 60000000) return bad("counts make no sense");
    if (!finite(h.lo, 3) || !finite(h.hi, 3)) return bad("bounds are not numbers");
    h.skeleton[31] = 0;
    if (!take(f, at, h.lod_count, m.lods) || !take(f, at, h.submesh_total, m.subs) || !take(f, at, h.socket_count, m.sockets) || !take(f, at, h.vertex_count, m.verts) || !take(f, at, h.vertex_count, m.extra)) return bad("file ends too early");
    if ((h.flags & MESH_SKINNED) && !take(f, at, h.vertex_count, m.skin)) return bad("file ends too early");
    if (!take(f, at, h.index_count, m.indices)) return bad("file ends too early");
    if (at != f.size()) return bad("extra bytes at the end");
    for (MeshLod& l : m.lods) { if (l.first_submesh > h.submesh_total || l.submesh_count > h.submesh_total - l.first_submesh || !l.submesh_count) return bad("a LOD points outside the submesh list"); if (!(l.max_distance >= 0)) return bad("bad LOD distance"); }
    for (SubMesh& s : m.subs) { if (s.first_index > h.index_count || s.index_count > h.index_count - s.first_index || s.index_count % 3) return bad("a submesh points outside the index list"); s.material[47] = 0; }
    for (Socket& s : m.sockets) { s.name[31] = 0; if (!finite(s.pos, 3) || !finite(s.rot, 4)) return bad("a socket is not a number"); }
    for (u32 i : m.indices) if (i >= h.vertex_count) return bad("an index points past the last vertex");
    for (const Vertex& v : m.verts) if (!finite(v.pos, 3) || !finite(v.uv0, 2)) return bad("a vertex is not a number");
    return true;
}
std::vector<u8> mesh_write(const MeshData& m) {
    ByteWriter w; MeshHeader h = m.head; h.magic = BFM_MAGIC; h.vertex_count = (u32)m.verts.size(); h.index_count = (u32)m.indices.size(); h.lod_count = (u32)m.lods.size(); h.submesh_total = (u32)m.subs.size(); h.socket_count = (u32)m.sockets.size(); w.raw(h);
    auto put = [&](const auto& v) { w.bytes(v.data(), v.size() * sizeof v[0]); }; put(m.lods); put(m.subs); put(m.sockets); put(m.verts); put(m.extra); if (h.flags & MESH_SKINNED) put(m.skin); put(m.indices); return std::move(w.buf);
}

// ---- textures ----
u32 tex_block_bytes(TexFormat f, bool& c) {
    c = false;
    switch (f) {
        case TexFormat::RGBA8_SRGB: case TexFormat::RGBA8: return 4; case TexFormat::RGBA16F: return 8; case TexFormat::R8: return 1;
        case TexFormat::BC7_SRGB: case TexFormat::BC7: case TexFormat::BC5: case TexFormat::BC6H: c = true; return 16; case TexFormat::BC4: case TexFormat::BC1_SRGB: c = true; return 8;
    }
    return 0;
}
bool tex_read(std::vector<u8> file, TexData& t, std::string& err) {
    t = TexData{}; auto bad = [&](const char* e) { err = e; return false; };
    if (file.size() < sizeof(TexHeader)) return bad("file is too short");
    std::memcpy(&t.head, file.data(), sizeof t.head); const TexHeader& h = t.head; if (h.magic != BFT_MAGIC) return bad("not a BFT1 texture");
    bool c; if ((u32)h.format > (u32)TexFormat::BC1_SRGB || !tex_block_bytes(h.format, c)) return bad("unknown pixel format");
    if (!h.width || !h.height || h.width > 16384 || h.height > 16384 || !h.mips || h.mips > 15 || !h.layers || h.layers > 256 || (std::max(h.width, h.height) >> (h.mips - 1)) == 0) return bad("size makes no sense");
    u64 at = sizeof h; for (u32 m = 0; m < h.mips; m++) for (u32 l = 0; l < h.layers; l++) { u32 w = std::max(1u, h.width >> m), hh = std::max(1u, h.height >> m); u64 n = tex_level_bytes(h.format, w, hh); if (at + n > file.size()) return bad("file ends too early"); t.levels.push_back({m, l, w, hh, at, n}); at += n; }
    if (at != file.size()) return bad("extra bytes at the end");
    t.bytes = std::move(file); return true;
}

// ---- materials ----
static const char* g_surface[] = {"concrete", "metal", "wood", "glass", "cloth", "flesh", "plastic", "cardboard", "water", "dirt", "grate"};
const char* surface_name(Surface s) { return (u32)s < (u32)Surface::COUNT ? g_surface[(int)s] : "?"; }
Surface surface_from(std::string_view s, Surface def) { for (int i = 0; i < (int)Surface::COUNT; i++) if (s == g_surface[i]) return (Surface)i; return def; }
static f32 pick(const Json& j, const char* k, f32 def, f32 lo, f32 hi) { return clampf(j[k].num(def), lo, hi); }
bool material_from_json(std::string_view name, const Json& j, MaterialDesc& m) {
    if (j.type != Json::Object) return false;
    m = {}; m.name = name; m.albedo = j["albedo"].str(); m.normal = j["normal"].str(); m.orm = j["orm"].str(); m.emissive = j["emissive"].str(); m.detail = j["detail"].str(); m.macro = j["macro"].str();
    m.tint = j["tint"].v3({1, 1, 1}); m.emissive_color = j["emissive_color"].v3({1, 1, 1}); m.rough = pick(j, "rough", 1, 0, 4); m.metal = pick(j, "metal", m.orm.empty() ? 0.f : 1.f, 0, 4); m.emissive_scale = pick(j, "emissive_scale", m.emissive.empty() ? 0.f : 1.f, 0, 10000);
    m.normal_scale = pick(j, "normal_scale", 1, 0, 8); m.uv_scale = pick(j, "uv_scale", 1, 1e-4f, 1e4f); m.clearcoat = pick(j, "clearcoat", 0, 0, 1); m.sheen = pick(j, "sheen", 0, 0, 1); m.wet = pick(j, "wet", 0, 0, 1);
    m.macro_m = pick(j, "macro_m", 16, .01f, 1e4f); m.cutoff = pick(j, "cutoff", .5f, 0, 1); m.detail_scale = pick(j, "detail_scale", 8, .01f, 1e3f); m.two_sided = j["two_sided"].boolean(); m.surface = surface_from(j["surface"].str(), Surface::Plastic);
    std::string mode = j["mode"].str("opaque"); m.mode = mode == "mask" ? MatMode::Mask : mode == "blend" ? MatMode::Blend : mode == "glass" ? MatMode::Glass : MatMode::Opaque; if (m.mode == MatMode::Opaque && mode != "opaque") LOGW("material %s: unknown mode \"%s\"", m.name.c_str(), mode.c_str());
    std::string tf = j["tint_from"].str("all"); m.tint_from = tf == "vertex" ? TintFrom::Vertex : tf == "alpha" ? TintFrom::Alpha : tf == "off" ? TintFrom::Off : TintFrom::All; return true;
}
void materials_read_all(std::vector<MaterialDesc>& out) {
    out.clear(); std::unordered_map<std::string, std::string> seen;
    for (const std::string& path : vfs_list("materials", ".json")) {
        Json j; if (!json_load(path, j)) continue;
        for (auto& [name, v] : j.o) {
            if (name.empty() || name[0] == '_' || name[0] == '$') continue;      // "_comment" and similar
            MaterialDesc m; if (!material_from_json(name, v, m)) continue;
            if (auto it = seen.find(name); it != seen.end()) { LOGW("material %s is in both %s and %s, using the first", name.c_str(), it->second.c_str(), path.c_str()); continue; }
            seen[name] = path; out.push_back(std::move(m));
        }
    }
}

// ---- maps ----
bool mapfile_read(std::span<const u8> f, MapFile& m, std::string& err) {
    std::string keep = m.name; m = MapFile{}; m.name = keep; auto bad = [&](const char* e) { err = e; return false; };
    if (f.size() < sizeof(MapHeader)) return bad("file is too short");
    std::memcpy(&m.head, f.data(), sizeof m.head); const MapHeader& h = m.head; size_t at = sizeof h; if (h.magic != BFMAP_MAGIC) return bad("not a MAP2 file");
    if (h.instance_count > 1000000 || h.collider_count > 1000000 || h.light_count > 100000 || h.marker_count > 100000 || h.mesh_name_count > 100000 || !finite(h.lo, 6)) return bad("counts make no sense");
    std::vector<MapMeshName> names; if (!take(f, at, h.mesh_name_count, names) || !take(f, at, h.instance_count, m.instances) || !take(f, at, h.collider_count, m.colliders) || !take(f, at, h.light_count, m.lights) || !take(f, at, h.marker_count, m.markers)) return bad("file ends too early");
    if (at != f.size()) return bad("extra bytes at the end");
    for (auto& n : names) m.meshes.push_back(fixed_name(n.name, sizeof n.name));
    for (MapInstance& i : m.instances) { if (i.mesh >= m.meshes.size()) return bad("an instance uses a mesh that is not in the list"); if (!finite(i.xform, 12) || !finite(i.tint, 4)) return bad("an instance is not a number"); if (i.light_group >= (u32)LIGHT_GROUPS) i.light_group = 0; }
    for (MapLight& l : m.lights) { if (!finite(l.pos, 3) || !finite(l.dir, 3) || !finite(l.color, 3) || !std::isfinite(l.intensity) || !std::isfinite(l.radius) || !finite(l.size, 2)) return bad("a light is not a number"); if (l.group >= (u32)LIGHT_GROUPS) l.group = 0; }
    for (MapCollider& c : m.colliders) if (!finite(c.center, 7)) return bad("a collider is not a number");
    for (MapMarker& k : m.markers) { k.kind[23] = 0; k.name[23] = 0; if (!finite(k.pos, 7)) return bad("a marker is not a number"); }
    m.hash = map_file_hash(f.data(), f.size()); return true;
}
bool mapfile_load(const char* map_name, MapFile& out) {
    std::string path = strf("map/%s.bfmap", map_name), err; std::vector<u8> d; out = MapFile{}; out.name = map_name;
    if (!vfs_read(path, d)) { LOGE("map %s not found", path.c_str()); return false; }
    if (!mapfile_read(d, out, err)) { LOGE("%s: %s", path.c_str(), err.c_str()); return false; }
    return true;
}

// ---- baked lighting ----
bool lightfile_read(std::vector<u8> file, LightFile& l, std::string& err) {
    l = LightFile{}; auto bad = [&](const char* e) { err = e; return false; };
    if (file.size() < sizeof(LightHeader)) return bad("file is too short");
    std::memcpy(&l.head, file.data(), sizeof l.head); const LightHeader& h = l.head; size_t at = sizeof h; l.thin = h.magic == BFLIGHT3_MAGIC; if (h.magic != BFLIGHT_MAGIC && !l.thin) return bad("not a file with baked light");
    if (!h.atlas_size || h.atlas_size > 16384 || (l.thin ? h.layers < 1 || h.layers > 8 || h.atlas_size % 4 : h.layers != 5) || h.instance_count > 1000000 || !finite(h.probe_lo, 3) || !finite(h.probe_step, 3) || h.probe_n[0] > 1024 || h.probe_n[1] > 1024 || h.probe_n[2] > 1024) return bad("sizes make no sense");
    if (!take(file, at, h.instance_count, l.rects)) return bad("file ends too early");
    if (l.thin) { std::vector<u8> g; if (!take(file, at, 16, g) || !take(file, at, h.instance_count, l.needs)) return bad("file ends too early"); std::memcpy(l.group_of, g.data(), 16); at += (8 - h.instance_count % 8) % 8; if (at > file.size()) return bad("file ends too early"); l.head.layers++; }
    const u32 pictures = l.head.layers; u64 layer = (u64)h.atlas_size * h.atlas_size * (l.thin ? 1 : 4), probes = (u64)h.probe_n[0] * h.probe_n[1] * h.probe_n[2] * LIGHT_GROUPS * 4; if (file.size() - at != layer * pictures + probes * 2) return bad("file size does not match its header");
    l.bytes = std::move(file); for (u32 i = 0; i < pictures; i++) l.atlas[i] = {l.bytes.data() + at + layer * i, (size_t)layer};
    std::vector<u16> unused; const u8* p = l.bytes.data() + at + layer * pictures; if ((uintptr_t)p % 2) return bad("probe data is not aligned"); l.probes = {(const u16*)p, (size_t)probes}; return true;
}
} // namespace bf
