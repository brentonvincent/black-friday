// Glass that bursts pane by pane: the front windows, fridge doors, show cases, the pharmacy counter, the claw machine. Skylights are in world_view.cpp.
// art/client/panes.py makes three meshes for each of them: the panes one by one, what is left of each in its frame, and the bright broken edges. While everything is whole the map
// shows the thing. After the first shot its copy in the map is hidden, and it is drawn here: the thing without its glass, the panes that are whole, the remains of the others.
#include "client/world_internal.h"
namespace bf::world {
namespace {
struct Pane { aabb box; i32 solid = -1; };                  // solid = the collision box it belongs to; one box may hold several panes
struct Thing { u32 instance = 0; mat4 x; MeshId base = 0, panes = 0, burst = 0, edges = 0; u64 rest = 0; vec4 tint; f32 glow = 1; int group = 0; std::vector<Pane> pane; u64 gone = 0; };     // rest: parts of the base mesh that are not glass
struct Heap { vec3 pos; f32 yaw = 0, size = 1; };           // shards on the floor
std::vector<Thing> things; std::vector<Heap> heaps; size_t told = 0;

f32 gap(const aabb& b, vec3 p) { return length(vmax(vmax(b.lo - p, p - b.hi), vec3{0, 0, 0})); }
f32 gap(const Obb& b, vec3 p) { return gap(aabb{-b.half, b.half}, rotate(quat_yaw(-b.yaw), p - b.center)); }
void burst(const Sim& s, Thing& t, size_t k) {
    if (t.gone >> k & 1) return;
    t.gone |= 1ull << k; const Pane& p = t.pane[k]; vec3 c = p.box.center(), size = p.box.hi - p.box.lo, out = size.x < size.z ? vec3{1, 0, 0} : vec3{0, 0, 1}; u32 h = t.instance * 64u + (u32)k;
    for (f32 side : {-1.f, 1.f}) {                          // it falls out on both sides and lies below, on the floor or on the roof of the entrance
        vec3 from = c + out * (side * (.55f + .15f * hash1(h * 3 + 1))); if (p.solid >= 0 && gap(s.world.statics[(size_t)p.solid], from) <= 0) continue;            // the inside of a fridge
        RayHit f = s.world.ray(from, {0, -1, 0}, 14.f, 0); if (!f.hit || f.normal.y < .9f || f.index < 0) continue;
        const Obb& floor = s.world.box(f.index); if (std::min(floor.half.x, floor.half.z) < .6f) continue;                                // not on top of a barrier or a bench
        bool there = false; for (const Heap& q : heaps) there |= dist(q.pos, f.pos) < .8f; if (there) continue;
        if (heaps.size() >= 48) heaps.erase(heaps.begin());
        heaps.push_back({f.pos, PI * hash1(h * 5 + (side > 0)), clampf(std::max(size.x, size.z) * .55f, .75f, 1.2f)});
    }
}
}

void glass_reset(const MapData& m, const MapFile& f) {
    things.clear(); heaps.clear(); told = 0; const auto& solid = m.world.statics; bool numbered = f.colliders.size() == solid.size(); std::string err; std::vector<u8> file;
    for (size_t n = 0; n < f.meshes.size(); n++) {
        const std::string& name = f.meshes[n]; Thing t; t.panes = mesh_or((name + "_panes").c_str()); t.burst = mesh_or((name + "_burst").c_str()); t.edges = mesh_or((name + "_edges").c_str()); if (!t.panes || !t.burst || !t.edges) continue;
        MeshData d; t.base = gfx_mesh(name); if (!vfs_read("mesh/" + name + ".bfm", file)) continue; u32 mark = (u32)(map_file_hash(file.data(), file.size()) & 0xFFFFFF);
        if (!vfs_read("mesh/" + name + "_panes.bfm", file) || !mesh_read(file, d, err) || (u32)d.head.lightmap_fill != mark) { LOGW("mesh %s has changed: run python3 art/client/panes.py, until then its glass stays whole", name.c_str()); continue; }
        const auto& parts = gfx_mesh_info(t.base).submeshes; for (size_t j = 0; j < parts.size() && j < 64; j++) if (parts[j].find("glass") == std::string::npos) t.rest |= 1ull << j;
        size_t count = std::min<size_t>(gfx_mesh_info(t.burst).submeshes.size(), 63);
        for (u32 i = 0; i < f.instances.size(); i++) if (const MapInstance& q = f.instances[i]; q.mesh == n) {
            Thing k = t; k.instance = i; k.x = map_xform(q); k.tint = {q.tint[0], q.tint[1], q.tint[2], 1}; k.glow = q.tint[3]; k.group = (int)q.light_group;
            for (size_t j = 0; j < count; j++) {
                const SubMesh& u = d.subs[d.lods[0].first_submesh + j]; Pane p; for (u32 v = 0; v < u.index_count; v++) { const f32* a = d.verts[d.indices[u.first_index + v]].pos; p.box.add(mul_point(k.x, {a[0], a[1], a[2]})); }
                f32 best = .3f; for (size_t c = 0; c < solid.size(); c++) if (solid[c].surface == Surface::Glass && (!numbered || f.colliders[c].instance == 0xFFFF || f.colliders[c].instance == i)) if (f32 g = gap(solid[c], p.box.center()); g < best) { best = g; p.solid = (i32)c; }
                k.pane.push_back(p);
            }
            things.push_back(std::move(k));
        }
    }
}
// The rules report a collision box only once, when the first shot hits it. Every further hit on glass takes out the pane it goes through.
void glass_event(const SimEvent& e, const Sim& s) {
    if (e.type == Ev::Explosion) { for (Thing& t : things) for (size_t k = 0; k < t.pane.size(); k++) if (gap(t.pane[k].box, e.pos) < e.f * .6f) burst(s, t, k); return; }
    bool first = e.type == Ev::GlassBreak; if (!first && !(e.type == Ev::Impact && e.c == (u32)Surface::Glass)) return;
    Thing* hit = nullptr; size_t at = 0; f32 best = first ? 1.2f : .17f;
    for (Thing& t : things) for (size_t k = 0; k < t.pane.size(); k++) if (f32 g = gap(t.pane[k].box, e.pos); g < best && (!first || t.pane[k].solid == (i32)e.c)) { best = g; hit = &t; at = k; }
    if (hit) burst(s, *hit, at);
}
void glass_draw(const Sim& s, Scene& out) {
    std::span<const i32> gone = sim_panes_gone(s);
    if (gone.empty() && (told || !heaps.empty())) { for (Thing& t : things) t.gone = 0; heaps.clear(); }                               // a new match: everything is whole again
    if (gone.size() != told) for (i32 b : gone) for (Thing& t : things) {     // somebody who joins late has not seen the shots: one pane of every box that was hit, the one at eye height near its middle
        size_t pick = ~(size_t)0; f32 best = 1e9f; bool seen = false; const Obb& q = s.world.statics[(size_t)b]; vec3 mid{q.center.x, 1.6f, q.center.z};
        for (size_t k = 0; k < t.pane.size(); k++) if (t.pane[k].solid == b) { seen |= t.gone >> k & 1; if (f32 g = gap(t.pane[k].box, mid); g < best) { best = g; pick = k; } }
        if (!seen && pick < t.pane.size()) burst(s, t, pick);
    }
    told = gone.size(); u32 n = 200;
    for (const Thing& t : things) {
        u32 key = scene_key(KeyKind::Fixture, n++); if (!t.gone) continue;
        out.hidden.push_back(t.instance); auto draw = [&](MeshId m, u64 mask, u32 part, u32 flags) -> DrawItem& { DrawItem& d = out.moving(m, t.x, key + part, flags); d.submesh_mask = mask; return d; };
        if (t.rest) { DrawItem& d = draw(t.base, t.rest, 0, 0); d.tint = t.tint; d.emissive = t.glow * (t.group ? lamp_level(t.group) : 1.f); }
        draw(t.panes, ~t.gone, 1, DRAW_NO_SHADOW); draw(t.burst, t.gone, 2, DRAW_NO_SHADOW); draw(t.edges, t.gone, 3, DRAW_NO_SHADOW);
    }
    if (MeshId m = heaps.empty() ? 0 : mesh_or("glass_shards")) for (const Heap& q : heaps) out.moving(m, mat_trs(q.pos, quat_yaw(q.yaw), {q.size, 1, q.size}), scene_key(KeyKind::Fixture, n++), DRAW_NO_SHADOW);
}
} // namespace bf::world
