// Black Friday - the drawn surface behind a hit, see fx_surface.h.
#include "client/fx_surface.h"
#include "asset/assets.h"
namespace bf::fx {
namespace {
struct Tri { vec3 a, e1, e2; };
struct Hull {                                               // one mesh: its triangles in lumps of 16 with a box around each, so that a ray looks at few of them
    struct Lump { aabb box; u32 first = 0, count = 0; }; struct Look { Surface surface; Part part; vec3 tint; bool painted; };
    std::vector<Tri> tris; std::vector<u8> look; std::vector<Lump> lumps; std::vector<Look> looks; aabb box;
    bool cast(vec3 o, vec3 d, f32& t, u32& tri) const {
        const vec3 inv{1.f / (std::fabs(d.x) > 1e-8f ? d.x : 1e-8f), 1.f / (std::fabs(d.y) > 1e-8f ? d.y : 1e-8f), 1.f / (std::fabs(d.z) > 1e-8f ? d.z : 1e-8f)}; f32 near; bool hit = false; if (!ray_aabb(o, inv, box, t, near)) return false;
        for (const Lump& l : lumps) if (ray_aabb(o, inv, l.box, t, near)) for (u32 i = l.first; i < l.first + l.count; i++) {
            const Tri& q = tris[i]; const vec3 p = cross(d, q.e2); const f32 det = dot(q.e1, p); if (std::fabs(det) < 1e-12f) continue; const f32 k = 1.f / det; const vec3 s = o - q.a; const f32 u = dot(s, p) * k; if (u < 0 || u > 1) continue;
            const vec3 r = cross(s, q.e1); const f32 v = dot(d, r) * k, w = dot(q.e2, r) * k; if (v < 0 || u + v > 1 || w < 0 || w >= t) continue; t = w; tri = i; hit = true;
        }
        return hit;
    }
};
struct Solid { Obb box; u32 thing; };                       // a collision box that belongs to a prop
struct Thing { u32 hull = 0; mat4 x, back; vec3 tint; };
std::vector<Pane> panes; std::vector<vec3> ceiling;
std::vector<Hull> hulls; std::vector<Solid> solids; std::vector<Thing> things; std::vector<vec3> pipes; u64 loaded = 0; bool any = false;

f32 gap(const aabb& b, vec3 p) { return length(vmax(vmax(b.lo - p, p - b.hi), vec3{0, 0, 0})); }
void read_panes(const MapFile& f, const std::vector<Obb>& solid) {
    const bool numbered = f.colliders.size() == solid.size(); std::vector<u8> file; std::string err;
    for (size_t n = 0; n < f.meshes.size(); n++) {
        MeshData d; if (!vfs_exists("mesh/" + f.meshes[n] + "_panes.bfm") || !vfs_read("mesh/" + f.meshes[n] + "_panes.bfm", file) || !mesh_read(file, d, err) || d.lods.empty()) continue;
        for (u32 i = 0; i < f.instances.size(); i++) if (f.instances[i].mesh == n) { const mat4 x = map_xform(f.instances[i]); for (u32 j = 0; j < d.lods[0].submesh_count; j++) {
            const SubMesh& u = d.subs[d.lods[0].first_submesh + j]; Pane p; p.cold = f.meshes[n].find("fridge") != std::string::npos; for (u32 v = 0; v < u.index_count; v++) { const f32* a = d.verts[d.indices[u.first_index + v]].pos; p.box.add(mul_point(x, {a[0], a[1], a[2]})); }
            f32 best = .3f; for (size_t c = 0; c < solid.size(); c++) if (solid[c].surface == Surface::Glass && (!numbered || f.colliders[c].instance == 0xFFFF || f.colliders[c].instance == i)) if (const f32 g = gap(aabb{-solid[c].half, solid[c].half}, rotate(quat_yaw(-solid[c].yaw), p.box.center() - solid[c].center)); g < best) { best = g; p.solid = (i32)c; }
            panes.push_back(p); } }
    }
}
Part part_of(const std::string& material) { auto has = [&](const char* w) { return material.find(w) != std::string::npos; }; return has("glass_car") ? Part::Window : has("paint_car") ? Part::Paint : has("tire") ? Part::Tire : has("dp_lamp") ? Part::Lamp : Part::Plain; }
void read_hull(const std::string& mesh, const std::vector<MaterialDesc>& mats, Hull& h) {
    std::vector<u8> file; MeshData d; std::string err; if (!vfs_read("mesh/" + mesh + ".bfm", file) || !mesh_read(file, d, err) || d.lods.empty()) return;
    auto count = [&](const MeshLod& l) { u32 n = 0; for (u32 k = 0; k < l.submesh_count; k++) n += d.subs[l.first_submesh + k].index_count / 3; return n; };
    const MeshLod& l = d.lods.size() > 1 && count(d.lods[0]) > 2500 ? d.lods[1] : d.lods[0]; h.tris.reserve(count(l)); h.look.reserve(count(l));      // the second level of detail lies within a centimeter of the first
    for (u32 k = 0; k < l.submesh_count && k < 255; k++) {
        const SubMesh& s = d.subs[l.first_submesh + k]; Hull::Look look{Surface::Plastic, part_of(s.material), {1, 1, 1}, false}; for (const MaterialDesc& m : mats) if (m.name == s.material) look = {m.surface, look.part, m.tint, m.tint_from == TintFrom::All};
        h.looks.push_back(look);
        for (u32 i = 0; i + 2 < s.index_count; i += 3) {
            if (h.lumps.empty() || h.lumps.back().count >= 16 || i == 0) h.lumps.push_back({{}, (u32)h.tris.size(), 0});
            vec3 p[3]; for (int c = 0; c < 3; c++) { const f32* v = d.verts[d.indices[s.first_index + i + (u32)c]].pos; p[c] = {v[0], v[1], v[2]}; h.lumps.back().box.add(p[c]); h.box.add(p[c]); }
            h.tris.push_back({p[0], p[1] - p[0], p[2] - p[0]}); h.look.push_back((u8)k); h.lumps.back().count++;
        }
    }
}
}
void surface_load(const MapData& m) {
    if (any && loaded == m.hash) return;
    any = true; loaded = m.hash; hulls.clear(); solids.clear(); things.clear(); pipes.clear(); panes.clear(); ceiling.clear(); if (!vfs_exists("map/" + m.name + ".bfmap")) return;         // the built-in arena has no props
    MapFile f; if (!mapfile_load(m.name.c_str(), f)) return;
    std::vector<u32> hull_of(f.meshes.size(), ~0u), mesh_of, thing_of(f.instances.size(), ~0u);
    read_panes(f, m.world.statics);
    for (const MapCollider& c : f.colliders) if (c.instance < f.instances.size()) {
        const u32 i = c.instance; if (thing_of[i] == ~0u) {
            const MapInstance& q = f.instances[i]; if (hull_of[q.mesh] == ~0u) { hull_of[q.mesh] = (u32)mesh_of.size(); mesh_of.push_back(q.mesh); }
            const mat4 x = map_xform(q); thing_of[i] = (u32)things.size(); things.push_back({hull_of[q.mesh], x, inverse_affine(x), {q.tint[0], q.tint[1], q.tint[2]}});
        }
        solids.push_back({{{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, c.yaw}, thing_of[i]});
    }
    for (const MapLight& l : f.lights) if (l.pos[1] > 2.4f && l.pos[1] < 7.6f && l.type == 2) ceiling.push_back({l.pos[0], l.pos[1], l.pos[2]});
    std::vector<MaterialDesc> mats; materials_read_all(mats); hulls.resize(mesh_of.size()); parallel_for((int)hulls.size(), 2, [&](int a, int b) { for (int i = a; i < b; i++) read_hull(f.meshes[mesh_of[(size_t)i]], mats, hulls[(size_t)i]); });
    for (const Thing& t : things) if (f.meshes[mesh_of[t.hull]].rfind("car_", 0) == 0) {       // a car with a lamp of the map at its nose or tail has its engine on
        const aabb& b = hulls[t.hull].box; bool runs = false; for (const MapLight& l : f.lights) { const vec3 q = mul_point(t.back, {l.pos[0], l.pos[1], l.pos[2]}); runs |= std::fabs(std::fabs(q.x) - b.hi.x) < .35f && std::fabs(q.z) < .9f && q.y > .3f && q.y < 1.2f; }
        if (runs) { pipes.push_back(mul_point(t.x, {b.lo.x - .02f, .27f, .48f})); pipes.push_back(normalize(mul_dir(t.x, {-1, -.12f, 0}))); }
    }
}
bool surface_find(vec3 at, vec3 dir, Touch& out) {
    const Solid* best = nullptr; f32 gap = .06f;            // the box whose side is nearest to the place
    for (const Solid& s : solids) {
        const vec3 r = at - s.box.center; if (std::fabs(r.y) > s.box.half.y + gap || r.x * r.x + r.z * r.z > (s.box.half.x + s.box.half.z + gap) * (s.box.half.x + s.box.half.z + gap)) continue;
        const vec3 q = rotate(quat_yaw(-s.box.yaw), r); const f32 g = std::fabs(std::max({std::fabs(q.x) - s.box.half.x, std::fabs(q.y) - s.box.half.y, std::fabs(q.z) - s.box.half.z})); if (g < gap) { gap = g; best = &s; }
    }
    if (!best) return false;
    const Thing& t = things[best->thing]; const Hull& h = hulls[t.hull]; if (h.tris.empty()) return false;
    const vec3 o = mul_point(t.back, at - dir * .05f); const f32 reach = 2.f * std::max(best->box.half.x, best->box.half.z) + .3f; f32 far = reach; u32 tri = 0; vec3 d = mul_dir(t.back, dir);
    if (!h.cast(o, d, far, tri)) { d = normalize(d) + normalize(h.box.center() * vec3{.6f, .55f, .6f} - o) * .8f; far = reach; if (!h.cast(o, d, far, tri)) return false; }          // just over the hood or between two boxes: the box of the rules has stopped it, so show it on the nearest part
    const Tri& q = h.tris[tri]; const Hull::Look& l = h.looks[h.look[tri]]; const vec3 local = o + d * far; vec3 side = cross(q.e1, q.e2); if (dot(side, d) > 0) side = -side; out.pos = mul_point(t.x, local); out.normal = normalize(mul_dir(transpose(t.back), side));
    out.surface = l.surface; out.part = l.part; if (l.part == Part::Lamp && std::fabs(local.x) < 1.85f) { out.surface = Surface::Metal; out.part = Part::Plain; }       /* the rims are made of the same shiny stuff as the lamps */ out.paint = l.painted ? l.tint * t.tint : l.tint; out.spot = best->thing * 8 + (l.part == Part::Window && std::fabs(side.x) > std::fabs(side.z) ? (local.x > 0 ? 0u : 1u) : 2u + (local.z > 0 ? 1u : 0u) + (local.x > .1f ? 2u : 0u)); return true;
}
vec3 surface_lamp(vec3 near, f32 within) { vec3 best = near; f32 d = within; for (const vec3& p : ceiling) if (const f32 q = dist(p, near); q < d) { d = q; best = p; } return best; }
std::span<Pane> surface_panes() { return panes; }
Pane* surface_pane(vec3 at, i32 solid) { Pane* hit = nullptr; f32 best = solid >= 0 ? 1.2f : .17f; for (Pane& p : panes) if (const f32 g = gap(p.box, at); g < best && (solid < 0 || p.solid == solid)) { best = g; hit = &p; } return hit; }
std::span<const vec3> surface_exhausts() { return pipes; }
size_t surface_bytes() { size_t n = 0; for (const Hull& h : hulls) n += h.tris.size() * (sizeof(Tri) + 1) + h.lumps.size() * sizeof(Hull::Lump); return n; }
}
