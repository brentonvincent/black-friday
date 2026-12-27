// Black Friday - names of the places on the display. See places.h.
#include "ui/places.h"
#include "ui/words.h"
#include "ui/kit.h"
namespace bf {
static const char* PANEL[CIRCUITS] = {"Loading Dock", "Auto Center", "Grocery", "Garden"}; static const char* TAB[CIRCUITS] = {"DOCK", "AUTO", "GROCERY", "GARDEN"};
static const char* LIGHTS[CIRCUITS] = {"Electronics, Home, Dock", "Toys, Auto, Center", "Grocery, Checkout", "Garden, Apparel, Pharmacy"};
const std::string& map_id(const MapData& m) {
    static const std::string STORE = "store"; if (!m.name.empty()) return m.name;
#ifdef BF_MAP_CARDS
    if (!m.card.id.empty()) return m.card.id;
#endif
    return STORE;
}
static bool is_store(const Sim& s) { if (!s.map) return true; const std::string& id = map_id(*s.map); return id == "store" || id == "test"; }
static void lamps(Places& p) { for (int i = 0; i < CIRCUITS; i++) { p.lamp[i] = p.tab[i]; bool first = true; for (char& c : p.lamp[i]) { if (!first && c >= 'A' && c <= 'Z') c = (char)(c + 32); first = c == ' '; } } }
const Places& places(const Sim& s) {
    static thread_local Places p; static thread_local const void* of = &p; static thread_local std::string name; static thread_local size_t marks = 0;
    if (of == s.map && (!s.map || (name == map_id(*s.map) && marks == s.map->markers.size()))) return p;
    of = s.map; name = s.map ? map_id(*s.map) : ""; marks = s.map ? s.map->markers.size() : 0; p = {}; p.store = is_store(s); for (int i = 0; i < CIRCUITS; i++) p.panel[i] = PANEL[i], p.tab[i] = TAB[i], p.areas[i] = LIGHTS[i]; lamps(p); if (p.store) return p;
    p.id = map_id(*s.map); p.title = p.id;
#ifdef BF_MAP_CARDS
    const MapCard& c = s.map->card; if (!c.name.empty()) p.title = c.name; if (c.sets.empty()) return p; const AreaSet& set = c.sets[0]; auto brief = [&](size_t i) -> const std::string& { return set.areas[i].brief.empty() ? set.areas[i].name : set.areas[i].brief; };
    for (int i = 0; i < CIRCUITS; i++) {
        p.areas[i].clear(); for (size_t k = 0; k < set.areas.size(); k++) if (set.areas[k].circuit == i && !set.areas[k].name.empty()) p.areas[i] += (p.areas[i].empty() ? "" : ", ") + brief(k);
        const Marker* at = nullptr; for (const Marker& m : s.map->markers) if (m.kind == "breaker" && (int)std::lround(m.a) == i) at = &m;      // a switch is called by the area it hangs in
        const size_t z = at ? (size_t)s.map->zone_at(at->pos) : 0; const std::string& own = set.circuits[(size_t)i]; const bool named = own.size() > 1; p.panel[i] = at && !set.areas[z].name.empty() ? set.areas[z].name : named ? own : strf("Switch %d", i + 1); p.tab[i] = upper(at && !brief(z).empty() && (!named || brief(z).size() < own.size()) ? brief(z) : own);      // under a lamp there is room for eight letters
    }
    lamps(p);
#endif
    return p;
}
const char* area_name(const Sim& s, Zone z, f32 y) {
    if (z >= Zone::COUNT) return "";
#ifdef BF_MAP_CARDS
    if (!is_store(s)) return s.map->area_name(z, y);
#endif
    (void)y; return ZONE_NAMES[(int)z];
}
u8 area_circuit(const Sim& s, Zone z, f32 y) {
    if (z >= Zone::COUNT) return NO_CIRCUIT;
#ifdef BF_MAP_CARDS
    if (!is_store(s)) return s.map->circuit_of(z, y);
#endif
    (void)y; return ZONE_CIRCUIT[(int)z];
}
bool area_open(const Sim& s, Zone z) {
#ifdef BF_MAP_CARDS
    if (!is_store(s)) return s.map->open(z);
#endif
    return z == Zone::Outside;
}
} // namespace bf
