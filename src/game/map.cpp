// Map loading for gameplay: collision boxes, markers, zones and lamps. The file may come from anywhere, so every count, index and number is checked.
#include "game/map.h"
#include <cctype>
namespace bf {
const char* ZONE_NAMES[(int)Zone::COUNT] = {"Electronics", "Home & Living", "Garden & Outdoor", "Toys", "Auto Center", "Center Aisle", "Apparel", "Grocery", "Checkout", "Pharmacy", "Loading Dock", "Parking Lot"};

bool zone_from_name(std::string_view name, Zone& out) {
    static const char* KEY[(int)Zone::COUNT] = {"electronics", "home", "garden", "toys", "auto", "center", "apparel", "grocery", "checkout", "pharmacy", "dock", "outside"};
    std::string t; for (char c : name) if (std::isalpha((unsigned char)c)) t += (char)std::tolower((unsigned char)c);
    if (t == "parkinglot" || t == "parking" || t == "lot") { out = Zone::Outside; return true; }
    if (t == "entrance") { out = Zone::Checkout; return true; }
    if (t == "loadingdock" || t == "loading") { out = Zone::Dock; return true; }
    for (int i = 0; i < (int)Zone::COUNT; i++) if (t.starts_with(KEY[i])) { out = (Zone)i; return true; }
    return false;
}
std::vector<const Marker*> MapData::find(std::string_view kind) const { std::vector<const Marker*> r; for (auto& m : markers) if (m.kind == kind) r.push_back(&m); return r; }

// Which area a `zone` marker means. Outside the store the card names the slots; a map without a card has those of the store.
static bool area_from_name(const MapCard& c, std::string_view name, Zone& out) { if (c.id != "store" && c.id != "test") if (const int i = card_slot(c, name); i >= 0) { out = (Zone)i; return true; } return zone_from_name(name, out); }
static std::vector<ZoneBox> zone_boxes(const std::vector<Marker>& markers, const MapCard& card) {
    std::vector<ZoneBox> r; for (auto& m : markers) if (Zone z; m.kind == "zone" && area_from_name(card, m.name, z)) r.push_back({z, m.pos, std::fabs(m.a), std::fabs(m.b), m.yaw});
    std::stable_sort(r.begin(), r.end(), [](const ZoneBox& a, const ZoneBox& b) { return a.hx * a.hz < b.hx * b.hz; }); return r;
}
Zone MapData::zone_at(vec3 p) const {
    std::vector<ZoneBox> made; const std::vector<ZoneBox>* list = &zones; if (zones.empty() && !markers.empty()) { made = zone_boxes(markers, card); list = &made; }       // a hand-made map without the parsed list
    // Floors over each other: only boxes that are not above his feet count (a step is allowed), and beside all boxes only those of the floor he is on. Whoever is below all of them, falling, belongs to the lowest ones.
    f32 low = 1e30f, high = -1e30f, top = -1e30f; for (auto& z : *list) { low = std::min(low, z.center.y); high = std::max(high, z.center.y); if (z.center.y <= p.y + .6f) top = std::max(top, z.center.y); }
    const bool one = low == high, under = top < low; const f32 floor = under ? low : top; Zone best = Zone::Center, in = Zone::Center; f32 best_d = 1e30f, in_y = -1e30f;
    for (auto& z : *list) {
        if (!one && (under ? z.center.y > low + 1.5f : z.center.y > p.y + .6f)) continue;
        const f32 dx = p.x - z.center.x, dz = p.z - z.center.z, c = std::cos(z.yaw), s = std::sin(z.yaw), ax = std::max(std::fabs(dx * c - dz * s) - z.hx, 0.f), az = std::max(std::fabs(dx * s + dz * c) - z.hz, 0.f), d = ax * ax + az * az;
        if (d <= 0) { if (one) return z.zone; if (z.center.y > in_y) { in_y = z.center.y; in = z.zone; } } else if (d < best_d && (one || z.center.y > floor - 1.5f)) { best_d = d; best = z.zone; }
    }
    return in_y > -1e29f ? in : best;
}
const AreaSet& MapData::set(f32 y) const {
    if (card.sets.empty()) { static const MapCard STORE = [] { MapCard c; card_read("store", c); return c; }(); return STORE.sets[0]; }      // a hand-made map
    if (card.sets.size() < 2 || card.level_h <= 0) return card.sets[0];
    return card.sets[(size_t)std::clamp((int)std::floor((y - card.floors[0] + .6f) / card.level_h), 0, (int)card.sets.size() - 1)];
}

// ---- file ----
namespace {
struct Reader { const std::vector<u8>& f; size_t at = 0; template <class T> T next() { T v; std::memcpy(&v, f.data() + at, sizeof(T)); at += sizeof(T); return v; } };
bool ok(const f32* v, int n, f32 limit) { for (int i = 0; i < n; i++) if (!(std::fabs(v[i]) <= limit)) return false; return true; }       // also false for NaN
std::string text(const char* s, size_t n) { std::string r(s, strnlen(s, n)); for (char& c : r) if ((unsigned char)c < 32 || c == 127) c = '?'; return r; }
}
bool map_load(const char* name, MapData& out) {
    out = MapData{}; const std::string id = name ? name : ""; bool plain = !id.empty() && id.size() < 48; for (char c : id) plain &= std::isalnum((unsigned char)c) || c == '_' || c == '-';
    if (!plain) { LOGE("map: \"%s\" is not a map name", text(id.c_str(), 60).c_str()); return false; }
    std::vector<u8> file; if (!vfs_read("map/" + id + ".bfmap", file)) { if (id == "test") return map_make_test(out); LOGE("map: map/%s.bfmap is missing", id.c_str()); return false; }
    auto damaged = [&](const char* why) { LOGE("map: %s.bfmap is damaged (%s)", id.c_str(), why); out = MapData{}; return false; };
    if (file.size() < sizeof(MapHeader)) return damaged("too short");
    card_read(id, out.card); Reader r{file}; const MapHeader h = r.next<MapHeader>(); if (h.magic != BFMAP_MAGIC) return damaged("not a map of this version");
    if (h.mesh_name_count > 20000 || h.instance_count > 500000 || h.collider_count > 200000 || h.light_count > 20000 || h.marker_count > 20000) return damaged("impossible counts");
    const u64 need = sizeof(MapHeader) + (u64)h.mesh_name_count * sizeof(MapMeshName) + (u64)h.instance_count * sizeof(MapInstance) + (u64)h.collider_count * sizeof(MapCollider) + (u64)h.light_count * sizeof(MapLight) + (u64)h.marker_count * sizeof(MapMarker);
    if (need != file.size()) return damaged("size does not match its counts");
    int bad_inst = 0, bad_col = 0, bad_light = 0, bad_mark = 0; r.at += (size_t)h.mesh_name_count * sizeof(MapMeshName);
    for (u32 i = 0; i < h.instance_count; i++) { const auto m = r.next<MapInstance>(); bad_inst += m.mesh >= h.mesh_name_count || m.light_group >= (u32)LIGHT_GROUPS || !ok(m.xform, 12, 1e5f); }      // drawn by the renderer; only counted here
    out.world.statics.reserve(h.collider_count);
    for (u32 i = 0; i < h.collider_count; i++) {
        const auto c = r.next<MapCollider>(); if (!ok(c.center, 3, 5000.f) || !ok(c.half, 3, 2000.f) || !ok(&c.yaw, 1, 1e4f) || c.half[0] <= 0 || c.half[1] <= 0 || c.half[2] <= 0 || (c.instance != 0xFFFF && c.instance >= h.instance_count)) { bad_col++; continue; }
        Obb o; o.center = {c.center[0], c.center[1], c.center[2]}; o.half = {c.half[0], c.half[1], c.half[2]}; o.yaw = wrap_pi(c.yaw); o.surface = c.surface < (u8)Surface::COUNT ? (Surface)c.surface : Surface::Concrete; o.flags = c.flags; out.world.statics.push_back(o);
    }
    for (u32 i = 0; i < h.light_count; i++) {
        const auto l = r.next<MapLight>(); if (l.type > 3 || l.group >= (u32)LIGHT_GROUPS || !ok(l.pos, 3, 5000.f) || !ok(l.dir, 3, 10.f) || !ok(l.color, 3, 1e4f) || !ok(&l.intensity, 1, 1e7f) || !ok(&l.radius, 1, 5000.f) || !ok(l.size, 2, 500.f) || !ok(&l.cos_inner, 2, 1.01f) || !ok(&l.flicker, 1, 100.f)) { bad_light++; continue; }
        out.lights.push_back(l);
    }
    for (u32 i = 0; i < h.marker_count; i++) {
        const auto m = r.next<MapMarker>(); Marker k{text(m.kind, sizeof m.kind), text(m.name, sizeof m.name), {m.pos[0], m.pos[1], m.pos[2]}, m.yaw, m.a, m.b, m.c};
        if (k.kind.empty() || !ok(m.pos, 3, 5000.f) || !ok(&m.yaw, 4, 1e5f)) { bad_mark++; continue; }
        k.yaw = wrap_pi(k.yaw); if (Zone z; k.kind == "zone" && !area_from_name(out.card, k.name, z)) { LOGW("map: zone \"%s\" is unknown", k.name.c_str()); bad_mark++; continue; }
        out.markers.push_back(std::move(k));
    }
    if (bad_inst + bad_col + bad_light + bad_mark) LOGW("map: %s has entries that make no sense: %d instances, %d colliders, %d lights, %d markers. They are ignored", id.c_str(), bad_inst, bad_col, bad_light, bad_mark);
    if (out.world.statics.empty()) return damaged("nothing to stand on");
    out.name = id; out.hash = map_file_hash(file.data(), file.size()); out.world.build(); out.zones = zone_boxes(out.markers, out.card); out.blocks = blocks_read(out.markers, out.card);
    const aabb b{{h.lo[0], h.lo[1], h.lo[2]}, {h.hi[0], h.hi[1], h.hi[2]}}; out.bounds = ok(h.lo, 6, 1e5f) && b.valid() && b.lo.z <= b.hi.z && b.lo.y <= b.hi.y ? b : out.world.bounds;
    LOGI("map %s: %zu colliders, %zu markers, %zu lights, %zu zone boxes", id.c_str(), out.world.statics.size(), out.markers.size(), out.lights.size(), out.zones.size()); return true;
}

// ---- built-in arena ----
// A small store, 44 x 32 m, with a service corridor all around it where enemies gather. Same marker kinds and conventions as the real map.
//   north corridor and loading dock at the top, front doors at the bottom, Auto Center room on the left, customer service in the middle.
namespace {
struct Arena {
    MapData& m;
    void box(vec3 c, vec3 h, f32 yaw, Surface s, u8 flags) { m.world.statics.push_back({c, h, yaw, s, flags, 0}); }
    static constexpr u8 SOLID = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT, SHELF = SOLID | COL_THIN, LOW = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_LOW_COVER;
    // Things standing on the floor, by footprint and height.
    void prop(f32 x, f32 z, f32 w, f32 d, f32 h, f32 yaw, Surface s, u8 flags, f32 y = 0) { box({x, y + h * .5f, z}, {w * .5f, h * .5f, d * .5f}, yaw, s, flags); }
    // A wall along x (or along z) with door openings {middle, width}; lintels above 2.6 m.
    void wall(bool along_x, f32 at, f32 from, f32 to, std::initializer_list<std::pair<f32, f32>> doors, f32 height = 6.6f, f32 thick = .3f) {
        auto part = [&](f32 a, f32 b, f32 y0, f32 y1) { if (b - a < .01f) return; const vec3 c{(a + b) * .5f, (y0 + y1) * .5f, at}, h{(b - a) * .5f, (y1 - y0) * .5f, thick * .5f}; box(along_x ? c : vec3{c.z, c.y, c.x}, along_x ? h : vec3{h.z, h.y, h.x}, 0, Surface::Concrete, SOLID); };
        f32 a = from;
        for (auto [mid, width] : doors) {
            part(a, mid - width * .5f, 0, height); if (height > 2.61f) part(mid - width * .5f, mid + width * .5f, 2.6f, height); a = mid + width * .5f;
            mark("door", "", along_x ? mid : at, along_x ? at : mid, along_x ? 0.f : PI * .5f, width, 2.6f);
        }
        part(a, to, 0, height);
    }
    void shelves(f32 x, f32 z, int sections, bool along_x) { const f32 len = 1.22f * sections; prop(x, z, along_x ? len : .9f, along_x ? .9f : len, 2.1f, 0, Surface::Cardboard, SHELF); for (f32 s : {-1.f, 1.f}) { const f32 e = s * (len * .5f + .24f); prop(along_x ? x + e : x, along_x ? z : z + e, along_x ? .45f : .95f, along_x ? .95f : .45f, 2.1f, 0, Surface::Cardboard, SHELF); } }
    void counter(f32 x, f32 z, f32 w, f32 d, f32 yaw = 0) { prop(x, z, w, d, 1.05f, yaw, Surface::Wood, LOW); }
    void pallet(f32 x, f32 z, f32 load, f32 yaw) { prop(x, z, 1.2f, 1.f, .145f, yaw, Surface::Wood, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE); if (load > 0) prop(x, z, 1.1f, .92f, load, yaw, Surface::Cardboard, load < 1.35f ? (u8)(LOW | COL_THIN) : SHELF, .145f); }
    void mark(const char* kind, std::string name, f32 x, f32 z, f32 yaw = 0, f32 a = 0, f32 b = 0, f32 c = 0, f32 y = 0) { m.markers.push_back({kind, std::move(name), {x, y, z}, yaw, a, b, c}); }
    void zone(Zone z, f32 x0, f32 x1, f32 z0, f32 z1, int light_group) { mark("zone", ZONE_NAMES[(int)z], (x0 + x1) * .5f, (z0 + z1) * .5f, 0, (x1 - x0) * .5f, (z1 - z0) * .5f, (f32)light_group); }
};
constexpr f32 NORTH = 0, SOUTH = PI, WEST = PI * .5f, EAST = -PI * .5f;      // yaw values: which way a thing faces
}
bool map_make_test(MapData& out) {
    out = MapData{}; out.name = "test"; card_read("test", out.card); Arena a{out}; using S = Surface; const u8 SOLID = Arena::SOLID;
    a.box({0, -.25f, 0}, {28.5f, .25f, 22.5f}, 0, S::Concrete, SOLID);
    // Outer shell of the corridor, then the store walls with two or more doors on every side.
    a.wall(true, -22.f, -28.15f, 28.15f, {}); a.wall(true, 22.f, -28.15f, 28.15f, {}); a.wall(false, -28.f, -21.85f, 21.85f, {}); a.wall(false, 28.f, -21.85f, 21.85f, {});
    a.wall(true, -16.f, -22.15f, 22.15f, {{-15.f, 2.4f}, {0.f, 3.f}, {15.f, 2.4f}}); a.wall(true, 16.f, -22.15f, 22.15f, {{-14.f, 2.4f}, {0.f, 4.f}, {14.f, 2.4f}});
    a.wall(false, -22.f, -15.85f, 15.85f, {{-10.f, 2.4f}, {0.f, 3.f}, {10.f, 2.4f}}); a.wall(false, 22.f, -15.85f, 15.85f, {{-9.f, 2.4f}, {9.5f, 2.4f}});
    // Two rooms: the loading dock behind the store and the Auto Center on the left. Each has three ways out.
    a.wall(true, -9.5f, -7.f, 7.f, {{-4.f, 2.f}}, 3.4f, .2f); a.wall(false, -7.f, -15.85f, -9.4f, {}, 3.4f, .2f); a.wall(false, 7.f, -15.85f, -9.4f, {{-12.6f, 2.f}}, 3.4f, .2f);
    a.wall(false, -13.f, -4.f, 4.f, {{0.f, 2.4f}}, 3.4f, .2f); a.wall(true, -4.f, -21.85f, -12.9f, {}, 3.4f, .2f); a.wall(true, 4.f, -21.85f, -12.9f, {{-18.5f, 2.f}}, 3.4f, .2f);
    // Roof with two skylights: 6 x 4 m over the middle, 4 x 3 m on the right.
    auto roof = [&](f32 x0, f32 x1, f32 z0, f32 z1, bool glass) { a.box({(x0 + x1) * .5f, glass ? 6.68f : 6.75f, (z0 + z1) * .5f}, {(x1 - x0) * .5f, glass ? .03f : .15f, (z1 - z0) * .5f}, 0, glass ? S::Glass : S::Metal, glass ? (u8)(COL_BLOCKS_BULLETS | COL_THIN) : SOLID); };
    roof(-28.15f, -3, -22.15f, 22.15f, false); roof(-3, 3, -22.15f, -2, false); roof(-3, 3, 2, 22.15f, false); roof(3, 12, -22.15f, 22.15f, false); roof(12, 16, -22.15f, 5, false); roof(12, 16, 8, 22.15f, false); roof(16, 28.15f, -22.15f, 22.15f, false);
    roof(-3, 3, -2, 2, true); roof(12, 16, 5, 8, true);
    // Electronics (top left), Garden (top right), Grocery (bottom left), Pharmacy (bottom right): shelf rows with 2.6 to 3 m aisles.
    a.shelves(-16.2f, -7.2f, 5, true); a.shelves(-15.4f, -10.8f, 4, true); a.counter(-12.4f, -14.1f, 3.2f, .8f);
    a.shelves(14.5f, -7.0f, 5, true); a.shelves(14.f, -10.6f, 4, true); a.counter(17.f, -13.9f, 4.f, .8f);
    a.shelves(-15.5f, 7.6f, 5, true); a.shelves(-16.2f, 11.2f, 5, true); a.shelves(-9.6f, 9.4f, 3, false);
    a.shelves(13.f, 11.6f, 4, true); a.counter(17.5f, 13.6f, 4.f, .7f); a.shelves(9.f, 9.4f, 3, false);
    // Toys and Apparel on either side of the middle: short rows and low tables, so there is a flank everywhere.
    a.shelves(-9.8f, -.2f, 3, false); a.counter(11.2f, -1.6f, 1.6f, 1.f, .3f); a.counter(15.2f, 1.4f, 1.6f, 1.f, -.2f); a.shelves(18.8f, 0.f, 3, false); a.prop(11.6f, 2.1f, 1.2f, 1.2f, 1.45f, .5f, S::Cloth, Arena::LOW | COL_THIN);
    // Customer service: a ring of counters with a post, open at two corners.
    a.counter(-.9f, -1.5f, 3.2f, .6f); a.counter(.9f, 1.5f, 3.2f, .6f); a.counter(-2.2f, -.25f, .6f, 1.8f); a.counter(2.2f, .25f, .6f, 1.8f); a.prop(0, 0, .5f, .5f, 3.4f, 0, S::Metal, SOLID);
    // Home: sofas and a kitchen island. Checkout: three lanes.
    a.prop(-3.2f, -6.8f, 2.1f, .95f, .85f, .1f, S::Cloth, Arena::LOW); a.counter(2.6f, -6.6f, 2.4f, 1.f, -.08f);
    for (f32 x : {-4.f, 0.f, 4.f}) a.counter(x, 8.6f, 1.1f, 3.6f);
    // Loose goods: pallets high and low, boxes that can be stepped on, stacks to vault.
    a.pallet(-5.f, 4.6f, 1.1f, .4f); a.pallet(5.2f, -3.6f, 1.45f, -.3f); a.pallet(6.6f, 5.4f, 1.1f, .1f); a.pallet(-6.6f, -4.4f, .9f, 1.2f); a.pallet(3.8f, 12.8f, 0.f, .2f); a.pallet(-18.4f, -13.2f, 1.45f, 0.f); a.pallet(20.f, 4.6f, .9f, .2f);
    a.prop(-3.4f, -13.2f, 1.2f, 1.f, 1.25f, .2f, S::Cardboard, Arena::LOW | COL_THIN); a.prop(3.4f, -14.4f, 2.4f, 1.f, 1.6f, 0.f, S::Cardboard, Arena::SHELF); a.prop(-3.6f, 12.4f, .6f, .4f, .4f, .5f, S::Cardboard, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_THIN); a.prop(8.2f, -5.4f, .6f, .4f, .38f, -.7f, S::Cardboard, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_THIN);
    // Auto Center: car on the floor, bench, tires. Corridor: crates that break up the long views.
    a.prop(-17.f, .9f, 4.6f, 1.8f, 1.45f, .06f, S::Metal, SOLID); a.counter(-17.2f, -3.4f, 2.4f, .7f); a.prop(-14.f, 3.3f, .7f, .7f, 1.1f, 0.f, S::Plastic, Arena::LOW);
    for (auto [x, z, yaw] : {std::tuple{-8.f, -19.4f, .2f}, {8.5f, -18.6f, -.3f}, {-7.f, 19.2f, .1f}, {8.f, 18.6f, .5f}, {-25.4f, -5.5f, 1.4f}, {-24.7f, 5.5f, 1.7f}, {25.3f, 1.f, 1.5f}, {24.8f, -14.f, 1.3f}}) a.prop(x, z, 1.2f, 1.f, 1.7f, yaw, S::Wood, SOLID);
    // Columns
    for (f32 x : {-6.4f, 6.4f}) for (f32 z : {-8.2f, 6.9f}) a.prop(x, z, .35f, .35f, 6.6f, 0, S::Metal, SOLID);

    // Zones. The corridor counts as outside.
    a.zone(Zone::Electronics, -22, -7, -16, -4, 1); a.zone(Zone::Home, -7, 7, -9.5f, -4, 2); a.zone(Zone::Garden, 7, 22, -16, -4, 3); a.zone(Zone::Toys, -13, -6, -4, 4, 4); a.zone(Zone::Auto, -22, -13, -4, 4, 5); a.zone(Zone::Center, -6, 6, -4, 4, 6);
    a.zone(Zone::Apparel, 6, 22, -4, 4, 7); a.zone(Zone::Grocery, -22, -6, 4, 16, 8); a.zone(Zone::Checkout, -6, 6, 4, 16, 9); a.zone(Zone::Pharmacy, 6, 22, 4, 16, 10); a.zone(Zone::Dock, -7, 7, -16, -9.5f, 11); a.zone(Zone::Outside, -28, 28, -22, 22, 15);
    // Players, enemies
    a.mark("player_spawn", "", -3.6f, 2.9f, SOUTH); a.mark("player_spawn", "", 3.6f, 2.9f, SOUTH); a.mark("player_spawn", "", -3.6f, -2.9f, NORTH); a.mark("player_spawn", "", 3.6f, -2.9f, NORTH);
    struct Spawn { f32 x, z, yaw, wave; const char* entry; };
    for (auto& s : {Spawn{-25.f, -19.f, EAST, 1, "northwest"}, {-19.f, -19.f, SOUTH, 1, "northwest"}, {-2.5f, -19.2f, SOUTH, 1, "dock"}, {3.f, -19.6f, SOUTH, 2, "dock"}, {19.f, -19.f, SOUTH, 1, "northeast"}, {25.f, -18.5f, WEST, 1, "northeast"}, {25.f, -4.f, WEST, 1, "garden_gate"}, {25.2f, 5.5f, WEST, 2, "garden_gate"},
                    {25.f, 18.5f, WEST, 1, "southeast"}, {18.f, 19.f, NORTH, 1, "southeast"}, {-2.f, 19.6f, NORTH, 3, "front_doors"}, {3.f, 19.2f, NORTH, 3, "front_doors"}, {-19.f, 19.f, NORTH, 1, "southwest"}, {-25.f, 18.5f, EAST, 1, "southwest"}, {-25.f, 1.5f, EAST, 1, "auto_doors"}, {-25.f, -1.5f, EAST, 2, "auto_doors"}}) a.mark("enemy_spawn", s.entry, s.x, s.z, s.yaw, s.wave);
    for (auto [x, z] : {std::pair{-20.f, -18.5f}, {20.f, -18.5f}, {-20.f, 18.5f}, {21.f, 18.5f}}) a.mark("dog_spawn", "", x, z, z < 0 ? SOUTH : NORTH, 1);
    for (auto [x, z] : {std::pair{-24.f, -20.f}, {24.f, -20.f}, {24.f, 20.f}}) a.mark("drone_spawn", "", x, z, 0, 1, 0, 0, 3.f);
    for (auto [x, z, n] : {std::tuple{-1.2f, -.6f, 0}, {1.2f, .6f, 0}, {1.2f, -.8f, 0}, {13.f, 5.8f, 1}, {15.f, 7.2f, 1}}) a.mark("rope_spawn", strf("skylight_%d", n), x, z, 0, 6.6f, (f32)n);
    // Breaker panels, named by circuit, with the panel at the wall and the front toward the room.
    a.mark("breaker", "0", 5.6f, -15.72f, SOUTH, 0); a.mark("breaker", "1", -21.72f, 2.9f, EAST, 1); a.mark("breaker", "2", -21.72f, 14.4f, EAST, 2); a.mark("breaker", "3", 21.72f, -14.4f, WEST, 3);
    // Terminals and machines
    a.mark("gun_laptop", "", 16.6f, -13.9f, NORTH, 0, 0, 0, 1.05f); a.mark("tech_laptop", "", -12.4f, -14.1f, NORTH, 0, 0, 0, 1.05f); a.mark("armor_counter", "", 17.5f, 13.6f, NORTH, 0, 0, 0, 1.05f); a.mark("tuneup_bench", "", -17.2f, -3.4f, SOUTH, 0, 0, 0, 1.05f); a.mark("buy_station", "", .9f, 1.5f, SOUTH, 0, 0, 0, 1.05f);
    a.prop(3.6f, 15.4f, .6f, .7f, 1.7f, 0, S::Metal, SOLID); a.mark("atm", "", 3.6f, 15.4f, NORTH); a.prop(-3.8f, 15.2f, .9f, .9f, 2.f, 0, S::Glass, SOLID); a.mark("claw_machine", "", -3.8f, 15.2f, NORTH);
    a.prop(5.2f, 15.3f, 1.f, .85f, 1.95f, 0, S::Metal, SOLID); a.mark("vending", "", 5.2f, 15.3f, NORTH); a.mark("drink_spawn", "", 5.2f, 14.5f); a.mark("drink_spawn", "", -20.4f, 6.f);
    for (auto [x, z] : {std::pair{12.4f, 10.7f}, {19.6f, 12.3f}, {10.2f, 9.f}}) a.mark("med_spawn", "", x, z);
    for (auto [x, z] : {std::pair{-12.f, -12.9f}, {-20.8f, -2.f}, {5.6f, -11.2f}}) a.mark("battery_spawn", "", x, z);
    for (auto [x, z, yaw] : {std::tuple{-1.6f, 13.2f, .1f}, {1.6f, 12.8f, -.3f}, {-7.6f, 5.4f, 1.2f}, {8.f, 2.6f, -.9f}, {-8.f, -6.6f, 2.4f}, {9.4f, -13.2f, 1.7f}, {.4f, -5.6f, .5f}, {-19.6f, 13.6f, 1.4f}}) a.mark("cart_spawn", "", x, z, yaw);
    // Cover worth using, sniper spots, patrol route, cameras
    for (auto [x, z, yaw, tall] : {std::tuple{-.9f, -2.3f, SOUTH, 0}, {.9f, 2.3f, NORTH, 0}, {-12.4f, -13.2f, NORTH, 0}, {17.f, -13.f, NORTH, 0}, {-3.2f, -5.8f, NORTH, 0}, {2.6f, -5.6f, NORTH, 0}, {-4.f, 10.9f, NORTH, 0}, {4.f, 10.9f, NORTH, 0}, {17.5f, 12.7f, SOUTH, 0}, {-19.6f, -6.f, EAST, 1}, {18.4f, -8.3f, SOUTH, 1}}) a.mark("cover", "", x, z, yaw, tall ? 2.f : 1.f);
    a.mark("sniper_nest", "", -20.6f, -5.4f, EAST); a.mark("sniper_nest", "", 20.4f, 7.6f, WEST); a.mark("sniper_nest", "", 5.8f, -10.6f, SOUTH);
    int k = 0; for (auto [x, z] : {std::pair{-20.f, -5.4f}, {0.f, -8.2f}, {19.6f, -5.2f}, {20.f, 8.2f}, {6.f, 13.2f}, {-6.6f, 13.4f}, {-20.f, 9.4f}, {-11.6f, 2.4f}}) a.mark("patrol", "loop", x, z, 0, (f32)k++);
    a.mark("camera", "hero", -20.5f, 13.f, -.95f, -.06f, 1.f, 0, 1.66f); a.mark("camera", "overview", 0, 21.f, 0, -.9f, 1.1f, 0, 6.2f); a.mark("camera", "title", 0, 20.5f, 0, 0, 1.f, 0, 1.5f); a.mark("camera", "loading", 25.f, 20.f, .7f, 0, 1.f, 0, 1.5f);

    static const vec3 WARM{1.f, .82f, .6f}, COOL{.62f, .78f, 1.f};
    for (auto& z : out.markers) if (z.kind == "zone") {
        MapLight l{}; l.type = 0; l.group = (u32)z.c; l.pos[0] = z.pos.x; l.pos[1] = 5.2f; l.pos[2] = z.pos.z; l.dir[1] = -1; const vec3 c = l.group % 2 ? WARM : COOL; for (int i = 0; i < 3; i++) l.color[i] = c[i]; l.intensity = 40; l.radius = 14; l.cos_inner = l.cos_outer = -1; out.lights.push_back(l);
    }
    out.world.build(); out.bounds = out.world.bounds; out.zones = zone_boxes(out.markers, out.card); out.blocks = blocks_read(out.markers, out.card);
    u64 h = map_file_hash(out.name.data(), out.name.size()); for (auto& b : out.world.statics) h = h * 1099511628211ull ^ map_file_hash(&b, offsetof(Obb, surface)); for (auto& q : out.markers) h = h * 1099511628211ull ^ map_file_hash(&q.pos, sizeof(vec3) + sizeof(f32) * 4); out.hash = h;
    return true;
}
} // namespace bf
