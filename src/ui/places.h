// Black Friday - what the places of a map are called on the display: its name, its areas, and the four switches with what they light.
// The store has its names here; every other map brings them on its card (data/map/<id>_card.json).
#pragma once
#include "game/sim.h"
#if __has_include("game/map_card.h")
#include "game/map_card.h"
#define BF_MAP_CARDS 1
#endif
namespace bf {
struct Places {
    std::string id = "store", title = "Value Center"; std::string panel[CIRCUITS], tab[CIRCUITS], areas[CIRCUITS], lamp[CIRCUITS];      // panel: where a switch hangs, "Loading Dock"; tab: the short form under its lamp, "DOCK"; lamp: the same in small letters, "Dock"; areas: what it lights, "Electronics, Home, Dock"
    bool store = true;
};
const std::string& map_id(const MapData& m);                // "store", "carrier": what its files begin with
const Places& places(const Sim& s);                         // of the map being played. Cheap: worked out once per map
const char* area_name(const Sim& s, Zone z, f32 y = 0); u8 area_circuit(const Sim& s, Zone z, f32 y = 0);      // y: height of the feet, for maps whose levels have areas of their own
bool area_open(const Sim& s, Zone z);                       // no roof over it
} // namespace bf
