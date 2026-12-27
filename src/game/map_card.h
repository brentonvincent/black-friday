// Black Friday - the card of a map: names, areas and their circuits, floors, how deep one falls, the sky by wave. It lies in data/map/<id>_card.json (docs/ASSETS.md, "Card of a map"); the store's is built in.
// Cards are small and stand in the main pack, also those of maps this computer does not have yet. MapData::card is the one of the map that is loaded.
#pragma once
#include "core/math.h"
#include "asset/formats.h"
namespace bf {
constexpr u8 NO_CIRCUIT = 255;
enum class MapMode : u8 { Waves, Climb };
enum class MapWeather : u8 { Storm, Dry, Snow };                // Storm: rain and lightning, the store. Dry: neither. Snow: Sim::rain says how much of it falls, no lightning
enum RoomSound : u8 { ROOM_HALL, ROOM_DOCK, ROOM_SHOP, ROOM_OPEN };        // AreaInfo::room: the store's hall | a bare concrete hall | a small workshop | under the sky. In a card: 0 to 3 or "hall", "dock", "shop", "open"
struct AreaInfo {                                            // one of the twelve areas. Zone is only the number of the slot: outside the store Zone::Toys says nothing about toys
    std::string name, brief; u8 circuit = NO_CIRCUIT, room = ROOM_HALL;      // brief: short name for the small map. circuit: 0 to 3 like `a` of a breaker marker, NO_CIRCUIT (in a card 255) = its light does not hang on a switch
    bool open = false, field = false; f32 haze = 0; vec3 dark; };            // open: no roof over it. field: cars arrive here, the enemies come over it. dark: its light without power, {0, 0, 0} = the store's emergency light
struct AreaSet { std::string name; vec3 color{1, 1, 1}; std::array<AreaInfo, 12> areas; std::array<std::string, 4> circuits; };      // silo: one per level
struct Hour { int wave = 1; f32 sun_high = -10, sun_side = 0; vec3 zenith, horizon, sun; f32 stars = 0, haze = 0, clouds = 0, light = .3f; };      // the sky from this wave on. sun_high, sun_side: degrees above the horizon, and like yaw. light: how well enemies see in an open area, 0 to 1; the store's night is .3
struct BlockKind { std::string name; std::array<std::string, 3> mesh; bool sight = true, thin = true, low = false; Surface surface = Surface::Cardboard; };       // see game/blocks.h
struct MapCard {
    std::string id = "store", name, line, picture; u8 number = 0;             // number: travels in the messages, never changes. 0 store, 1 carrier, 2 carnival, 3 silo, 4 mall
    MapMode mode = MapMode::Waves; std::vector<AreaSet> sets; std::vector<f32> floors;       // sets: at least one. floors: height of every floor, lowest first; at least one
    f32 lost_y = -1e9f, fall_most = 1e9f, hush = 0, level_h = 0;              // who is below lost_y or fell deeper than fall_most is lost (game/falls.h). hush: a closed floor in between makes a sound as quiet as so many meters more. level_h: height of one level when every level has a set of its own
    std::vector<Hour> hours; int hours_again = 0; MapWeather weather = MapWeather::Storm;       // hours: by wave, the first to the last; after the last one they go on from wave hours_again (0: the last one stays)
    std::vector<u64> sees; std::vector<BlockKind> blocks;     // sees: a bit per room which each room can see (empty: everything)
    u64 pack_bytes = 0; std::array<u8, 32> pack_sum{};        // size and SHA-256 of the map's own pack, 0 = it is part of the main pack
    bool falls() const { return lost_y > -1e8f || fall_most < 1e8f; }        // can one fall to his death here?
    bool tall() const { return floors.size() > 1 && floors.back() - floors.front() >= 5.f; }      // whole floors over each other: how far apart two people are is more than what the ground plan says. The walkways of the store are no floors of that kind
};
bool card_read(std::string_view id, MapCard& out);     // "store" is built in. False = no card or a damaged one, out is then the store's with that id
const std::vector<MapCard>& cards();                   // all maps, by number, also those whose pack is missing. Read once
bool map_here(const MapCard& c);                       // is the map itself on this computer?
const MapCard* card_by_number(int number);             // nullptr = a map this version does not know
Hour card_hour(const MapCard& c, f32 wave);            // the sky at this wave; 4.5 = halfway from wave 4 to wave 5
int  card_slot(const MapCard& c, std::string_view name);     // which area a `zone` marker means: its number ("0" to "11") or its name on the card, capitals and spaces do not matter. -1 = none
} // namespace bf
