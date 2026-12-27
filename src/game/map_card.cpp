// Black Friday - reads the cards of the maps. A card may come with a pack from another computer, so everything in it is checked and nothing in it can do harm: what makes no sense is left as the store has it.
#include "game/map_card.h"
#include "asset/json.h"
#include <cctype>
namespace bf {
namespace {
std::string letters(std::string_view t) { std::string r; for (const char c : t) if (std::isalnum((unsigned char)c)) r += (char)std::tolower((unsigned char)c); return r; }
std::string words(const Json& j, size_t most, std::string_view def = {}) { std::string r = j.str(def); if (r.size() > most) r.resize(most); for (char& c : r) if ((unsigned char)c < 32 || c == 127) c = ' '; return r; }
f32 within(const Json& j, f32 lo, f32 hi, f32 def) { const f32 v = j.num(def); return std::isfinite(v) ? clampf(v, lo, hi) : def; }
vec3 color(const Json& j, vec3 def) { const vec3 v = j.v3(def); return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z) ? vmax(vmin(v, {1000, 1000, 1000}), {0, 0, 0}) : def; }

MapCard store_card(std::string_view id) {
    MapCard c; c.id = std::string(id); c.name = "Value Center"; c.line = "The store. Everything must go."; c.picture = "map/store_menu"; c.floors = {0, 3.2f}; AreaSet s; s.name = "Value Center";
    // The names are those of ZONE_NAMES (map.cpp), the circuits those of ZONE_CIRCUIT (sim.h): 0 Dock panel | 1 Auto panel | 2 Grocery panel | 3 Garden panel
    static const struct { const char *name, *brief; u8 circuit, room; } AREA[12] = {{"Electronics", "Electronics", 0, ROOM_HALL}, {"Home & Living", "Home", 0, ROOM_HALL}, {"Garden & Outdoor", "Garden", 3, ROOM_HALL}, {"Toys", "Toys", 1, ROOM_HALL}, {"Auto Center", "Auto", 1, ROOM_SHOP}, {"Center Aisle", "Center", 1, ROOM_HALL},
        {"Apparel", "Apparel", 3, ROOM_HALL}, {"Grocery", "Grocery", 2, ROOM_HALL}, {"Checkout", "Checkout", 2, ROOM_HALL}, {"Pharmacy", "Pharmacy", 3, ROOM_HALL}, {"Loading Dock", "Dock", 0, ROOM_DOCK}, {"Parking Lot", "Lot", NO_CIRCUIT, ROOM_OPEN}};
    for (size_t i = 0; i < 12; i++) { AreaInfo& a = s.areas[i]; a.name = AREA[i].name; a.brief = AREA[i].brief; a.circuit = AREA[i].circuit; a.room = AREA[i].room; a.open = a.field = AREA[i].room == ROOM_OPEN; }
    s.circuits = {"Dock", "Auto", "Grocery", "Garden"}; c.sets.push_back(std::move(s)); return c;
}
AreaSet read_set(const Json& j, const std::string& id) {
    AreaSet s; s.name = words(j["name"], 40); s.color = color(j["color"], {1, 1, 1}); for (size_t i = 0; i < 4; i++) s.circuits[i] = words(j["circuits"][i], 24, strf("%zu", i + 1));
    static const char* ROOM[] = {"hall", "dock", "shop", "open"}; const Json& list = j["areas"];
    for (size_t k = 0; k < list.size() && k < 12; k++) {
        const Json& q = list[k]; const int slot = q["slot"].integer((int)k); if (slot < 0 || slot > 11) { LOGW("card %s: there are only the areas 0 to 11, not %d", id.c_str(), slot); continue; }
        AreaInfo& a = s.areas[(size_t)slot]; a.name = words(q["name"], 40); a.brief = words(q["brief"], 24, a.name); const int c = q["circuit"].integer(NO_CIRCUIT); if (c != NO_CIRCUIT && (c < 0 || c > 3)) LOGW("card %s: %s hangs on circuit %d, there are 0 to 3, and 255 for none", id.c_str(), a.name.c_str(), c); a.circuit = c >= 0 && c <= 3 ? (u8)c : NO_CIRCUIT;
        a.open = q["open"].boolean(false); a.field = q["field"].boolean(false); a.room = (u8)std::clamp(q["room"].integer(a.open ? ROOM_OPEN : ROOM_HALL), 0, 3); for (u8 r = 0; r < 4; r++) if (q["room"].str() == ROOM[r]) a.room = r;
        a.haze = within(q["haze"], 0, 100, 0); a.dark = color(q["dark"], {});
    }
    return s;
}
bool read(const Json& j, const std::string& id, MapCard& out) {
    if (j.type != Json::Object) return false;
    MapCard c; c.id = id; c.name = words(j["name"], 40, id); c.line = words(j["line"], 120); c.picture = words(j["picture"], 80, "map/" + id + "_menu"); c.number = (u8)within(j["number"], 0, 255, 255); c.mode = j["mode"].str() == "climb" ? MapMode::Climb : MapMode::Waves;
    const std::string sky = j["weather"].str(); c.weather = sky == "dry" ? MapWeather::Dry : sky == "snow" ? MapWeather::Snow : MapWeather::Storm;
    const Json& sets = j["sets"]; for (size_t i = 0; i < sets.size() && i < 64; i++) c.sets.push_back(read_set(sets[i], id)); if (c.sets.empty()) c.sets.push_back(read_set(j, id));      // a map with one set may write its areas and circuits straight into the card
    const Json& f = j["floors"]; for (size_t i = 0; i < f.size() && i < 64; i++) c.floors.push_back(within(f[i], -1000, 1000, 0)); if (c.floors.empty()) c.floors.push_back(0); std::sort(c.floors.begin(), c.floors.end());
    c.lost_y = j["lost_y"].type == Json::Number ? within(j["lost_y"], -5000, 5000, -1e9f) : -1e9f; c.fall_most = j["fall_most"].type == Json::Number && j["fall_most"].num() > 0 ? within(j["fall_most"], 1, 5000, 1e9f) : 1e9f; c.hush = within(j["hush"], 0, 100, 0); c.level_h = within(j["level_h"], 0, 100, 0);
    const Json& h = j["hours"]; for (size_t i = 0; i < h.size() && i < 64; i++) { const Json& q = h[i]; Hour o; o.wave = q["wave"].integer((int)i + 1); o.sun_high = within(q["sun_high"], -90, 90, -10); o.sun_side = within(q["sun_side"], -720, 720, 0); o.zenith = color(q["zenith"], {}); o.horizon = color(q["horizon"], {}); o.sun = color(q["sun"], {}); o.stars = within(q["stars"], 0, 4, 0); o.haze = within(q["haze"], 0, 100, 0); o.clouds = within(q["clouds"], 0, 4, 0); o.light = within(q["light"], 0, 1, .3f); c.hours.push_back(o); }
    std::stable_sort(c.hours.begin(), c.hours.end(), [](const Hour& a, const Hour& b) { return a.wave < b.wave; }); c.hours_again = j["hours_again"].integer(0);
    const Json& s = j["sees"]; for (size_t i = 0; i < s.size() && i < 64; i++) { u64 bits = 1ull << i; for (size_t k = 0; k < s[i].size(); k++) if (const int r = s[i][k].integer(-1); r >= 0 && r < 64) bits |= 1ull << r; c.sees.push_back(bits); }
    static const char* SURFACE[] = {"concrete", "metal", "wood", "glass", "cardboard", "cloth", "plastic"}; static const Surface OF[] = {Surface::Concrete, Surface::Metal, Surface::Wood, Surface::Glass, Surface::Cardboard, Surface::Cloth, Surface::Plastic};
    if (const Json& b = j["blocks"]; b.type == Json::Object) for (auto& [name, q] : b.o) { if (c.blocks.size() >= 32) break; BlockKind k; k.name = name; const Json& m = q["mesh"]; k.mesh = {words(m[0], 47, name), words(m[1], 47, name + "_cracked"), words(m[2], 47, name + "_open")}; k.sight = q["sight"].boolean(true); k.thin = q["thin"].boolean(true); k.low = q["low"].boolean(false); for (size_t i = 0; i < std::size(OF); i++) if (q["surface"].str() == SURFACE[i]) k.surface = OF[i]; c.blocks.push_back(std::move(k)); }
    c.pack_bytes = j["pack_bytes"].type == Json::Number && j["pack_bytes"].n > 0 && j["pack_bytes"].n < 1e12 ? (u64)j["pack_bytes"].n : 0;
    if (const std::string t = j["pack_sum"].str(); t.size() == 64) for (size_t i = 0; i < 32; i++) { auto half = [&](char q) { return q >= '0' && q <= '9' ? q - '0' : q >= 'a' && q <= 'f' ? q - 'a' + 10 : 0; }; c.pack_sum[i] = (u8)(half(t[i * 2]) * 16 + half(t[i * 2 + 1])); }
    out = std::move(c); return true;
}
Hour at_wave(const MapCard& c, int w) {
    const auto& h = c.hours; if (h.empty()) return {}; const int last = h.back().wave; if (w > last && c.hours_again > 0 && c.hours_again <= last) w = c.hours_again + (w - c.hours_again) % (last + 1 - c.hours_again);
    if (w <= h.front().wave || w >= last) return w >= last ? h.back() : h.front();
    size_t i = 1; while (h[i].wave < w) i++; const Hour &a = h[i - 1], &b = h[i]; if (b.wave == w) return b; const f32 k = (f32)(w - a.wave) / (f32)(b.wave - a.wave);
    Hour o; o.wave = w; o.sun_high = lerpf(a.sun_high, b.sun_high, k); o.sun_side = lerpf(a.sun_side, b.sun_side, k); o.zenith = lerp(a.zenith, b.zenith, k); o.horizon = lerp(a.horizon, b.horizon, k); o.sun = lerp(a.sun, b.sun, k); o.stars = lerpf(a.stars, b.stars, k); o.haze = lerpf(a.haze, b.haze, k); o.clouds = lerpf(a.clouds, b.clouds, k); o.light = lerpf(a.light, b.light, k); return o;
}
}
bool card_read(std::string_view id, MapCard& out) {
    out = store_card(id); if (id == "store" || id == "test") return true;
    if (id.empty() || id.size() > 40 || !std::all_of(id.begin(), id.end(), [](char c) { return std::isalnum((unsigned char)c) || c == '_' || c == '-'; })) return false;
    const std::string name(id), path = "map/" + name + "_card.json"; std::vector<u8> file; if (!vfs_read(path, file)) { LOGW("card %s: %s is missing, so this map has the areas and rules of the store", name.c_str(), path.c_str()); return false; }
    Json j; std::string why; if (file.size() > 1u << 20 || !json_parse({(const char*)file.data(), file.size()}, j, &why) || !read(j, name, out)) { LOGE("card %s: %s is damaged (%s)", name.c_str(), path.c_str(), why.c_str()); return false; }
    return true;
}
const std::vector<MapCard>& cards() {
    static const std::vector<MapCard> ALL = [] {
        std::vector<MapCard> r(1); card_read("store", r[0]); for (const std::string& f : vfs_list("map/", "_card.json")) { std::string id = f.substr(f.rfind('/') + 1); id.resize(id.size() - std::strlen("_card.json")); if (MapCard c; id != "store" && id != "test" && card_read(id, c)) r.push_back(std::move(c)); }
        std::stable_sort(r.begin(), r.end(), [](const MapCard& a, const MapCard& b) { return a.number < b.number; }); for (size_t i = 1; i < r.size(); i++) if (r[i].number == r[i - 1].number) LOGE("cards: %s and %s have the same number %d", r[i - 1].id.c_str(), r[i].id.c_str(), r[i].number); return r;
    }();
    return ALL;
}
bool map_here(const MapCard& c) { return vfs_exists("map/" + c.id + ".bfmap"); }
const MapCard* card_by_number(int number) { for (const MapCard& c : cards()) if (c.number == number) return &c; return nullptr; }
Hour card_hour(const MapCard& c, f32 wave) {
    const f32 whole = std::floor(std::max(wave, 0.f)), k = std::max(wave, 0.f) - whole; const Hour a = at_wave(c, (int)whole); if (k < .001f) return a; const Hour b = at_wave(c, (int)whole + 1);
    Hour o = a; o.sun_high = lerpf(a.sun_high, b.sun_high, k); o.sun_side = lerpf(a.sun_side, b.sun_side, k); o.zenith = lerp(a.zenith, b.zenith, k); o.horizon = lerp(a.horizon, b.horizon, k); o.sun = lerp(a.sun, b.sun, k); o.stars = lerpf(a.stars, b.stars, k); o.haze = lerpf(a.haze, b.haze, k); o.clouds = lerpf(a.clouds, b.clouds, k); o.light = lerpf(a.light, b.light, k); return o;
}
int card_slot(const MapCard& c, std::string_view name) {
    const std::string t = letters(name); if (t.empty()) return -1; if (t.size() <= 2 && std::all_of(t.begin(), t.end(), [](char q) { return q >= '0' && q <= '9'; })) { const int n = std::atoi(t.c_str()); return n < 12 ? n : -1; }
    for (const AreaSet& s : c.sets) for (size_t i = 0; i < s.areas.size(); i++) if (!s.areas[i].name.empty() && (letters(s.areas[i].name) == t || letters(s.areas[i].brief) == t)) return (int)i;
    return -1;
}
} // namespace bf
