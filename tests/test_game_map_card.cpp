// Cards of maps: the store's is built in and says what the old tables say, a card file is read with everything in it, damaged ones do no harm; areas over each other, the sky by wave, blocks, the power that fades.
#include "game/sim.h"
#include "game/rules.h"
#include "game/map_rules.h"
#include "asset/json.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <filesystem>
#include <unistd.h>
using namespace bf;
static int fails = 0, checks = 0;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; std::printf("FAIL %s:%d ", __FILE__, __LINE__); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
static const char* CARD = R"({ "number": 77, "name": "Try Out", "line": "Two decks.", "weather": "dry", "lost_y": -14, "hush": 10, "floors": [0, -6], "circuits": ["Hall", "Yard", "Walks", "Hangar"], "hours_again": 3,
  "areas": [ { "name": "Front Desk", "brief": "Desk", "circuit": 0 }, { "name": "Yard", "circuit": 1, "open": true, "dark": [0.1, 0.1, 0.2] }, { "slot": 5, "name": "Low Walk", "circuit": 2, "room": "dock", "haze": 0.5 }, { "slot": 11, "name": "Bells", "circuit": 255 }, { "slot": 14, "name": "no such place" } ],
  "hours": [ { "wave": 4, "light": 0.2, "sun_high": -10 }, { "wave": 1, "light": 0.8, "sun_high": 5, "sun": [3, 2, 1] }, { "wave": 6, "light": 0.1, "sun_high": -20 } ],
  "sees": [[1, 2], [0], [0, 1]], "blocks": { "pallet": { "mesh": ["car_pallet", "car_pallet_bent", "car_pallet_flat"], "surface": "wood", "low": true } }, "pack_bytes": 183500800, "pack_sum": "00ff10aa00ff10aa00ff10aa00ff10aa00ff10aa00ff10aa00ff10aa00ff10aa" })";
int main() {
    log_set_level(LogLevel::Error); namespace fs = std::filesystem; const fs::path dir = fs::temp_directory_path() / strf("bf_card_%d", (int)getpid()); fs::create_directories(dir / "map"); std::ofstream(dir / "map/tryout_card.json") << CARD; std::ofstream(dir / "map/broken_card.json") << "{ \"name\": ";
    // the store: exactly the tables everybody used so far
    vfs_init(BF_DEV_DATA_DIR, nullptr); MapData store; const bool have = map_load("store", store); MapData arena; map_make_test(arena);
    for (const MapData* m : {&arena, &store}) for (int z = 0; z < (int)Zone::COUNT; z++) {
        CHECK(std::string(m->area_name((Zone)z)) == ZONE_NAMES[z] && m->circuit_of((Zone)z) == ZONE_CIRCUIT[z], "area %d is %s on circuit %d", z, m->area_name((Zone)z), m->circuit_of((Zone)z)); CHECK(m->open((Zone)z) == (z == (int)Zone::Outside) && m->field((Zone)z) == (z == (int)Zone::Outside), "area %d has no roof", z);
    }
    CHECK(!store.card.falls() && store.card.number == 0 && store.card.weather == MapWeather::Storm && store.blocks.empty() && (!have || store.has_field()), "the store's card"); MapData bare; CHECK(std::string(bare.area_name(Zone::Toys)) == "Toys" && bare.circuit_of(Zone::Outside) == NO_CIRCUIT, "a hand-made map without a card");
    for (const MapCard& c : cards()) CHECK(!c.id.empty() && !c.sets.empty() && !c.floors.empty() && card_by_number(c.number) == &c, "card %s", c.id.c_str());
    CHECK(!cards().empty() && cards()[0].id == "store" && map_rules("store") == nullptr, "the store comes first");
    for (const MapCard& c : cards()) if (c.id != "store" && map_here(c)) { MapData m; CHECK(map_load(c.id.c_str(), m) && m.card.id == c.id && m.card.number == c.number, "map %s", c.id.c_str()); int named = 0; for (const AreaSet& s : c.sets) for (const AreaInfo& a : s.areas) named += !a.name.empty(); std::printf("%s: number %d, %d areas, %zu zone boxes, floors %.1f to %.1f, lost below %.0f\n", c.name.c_str(), c.number, named, m.zones.size(), c.floors.front(), c.floors.back(), c.lost_y);
        for (const Marker& k : m.markers) if (k.kind == "breaker") CHECK(m.circuit_of(m.zone_at(k.pos)) != (u8)std::lround(k.a), "%s: the switch of circuit %d hangs in the dark it is for (%s)", c.id.c_str(), (int)std::lround(k.a), m.area_name(m.zone_at(k.pos))); }
    // a card of its own
    vfs_init(dir.c_str(), nullptr); MapCard c; CHECK(card_read("tryout", c), "the card was not read");
    CHECK(c.id == "tryout" && c.number == 77 && c.name == "Try Out" && c.weather == MapWeather::Dry && c.falls() && c.lost_y == -14 && c.fall_most > 1e8f && c.hush == 10 && c.floors.size() == 2 && c.floors[0] == -6 && c.floors[1] == 0 && c.pack_bytes == 183500800 && c.pack_sum[1] == 0xFF && c.pack_sum[31] == 0xAA, "head of the card");
    CHECK(c.sets.size() == 1 && c.sets[0].areas[0].name == "Front Desk" && c.sets[0].areas[0].brief == "Desk" && c.sets[0].areas[0].circuit == 0 && c.sets[0].areas[1].open && c.sets[0].areas[1].room == ROOM_OPEN && !c.sets[0].areas[1].field && c.sets[0].areas[5].room == ROOM_DOCK && c.sets[0].areas[5].haze == .5f && c.sets[0].areas[11].circuit == NO_CIRCUIT && c.sets[0].circuits[3] == "Hangar", "areas");
    CHECK(card_slot(c, "front desk") == 0 && card_slot(c, "Desk") == 0 && card_slot(c, "5") == 5 && card_slot(c, "LOW WALK") == 5 && card_slot(c, "12") == -1 && card_slot(c, "roof") == -1 && card_slot(c, "") == -1, "which area a marker means");
    CHECK(c.sees.size() == 3 && c.sees[0] == 7 && c.sees[1] == 3 && c.sees[2] == 7 && c.blocks.size() == 1 && c.blocks[0].mesh[2] == "car_pallet_flat" && c.blocks[0].surface == Surface::Wood && c.blocks[0].low, "rooms and blocks");
    auto light = [&](f32 w) { return card_hour(c, w).light; }; CHECK(std::fabs(light(1) - .8f) < 1e-4f && std::fabs(light(0) - .8f) < 1e-4f && std::fabs(light(2) - .6f) < 1e-4f && std::fabs(light(4) - .2f) < 1e-4f && std::fabs(light(4.5f) - .175f) < 1e-4f && std::fabs(light(6) - .1f) < 1e-4f && std::fabs(light(7) - .4f) < 1e-4f && std::fabs(light(10) - .1f) < 1e-4f && std::fabs(light(11) - .4f) < 1e-4f, "hours: %.3f %.3f %.3f %.3f %.3f", light(2), light(4.5f), light(6), light(7), light(10));
    MapCard d; CHECK(!card_read("broken", d) && d.id == "broken" && d.sets.size() == 1 && d.sets[0].areas[3].name == "Toys", "a damaged card leaves the store's"); CHECK(!card_read("../secret", d) && !card_read("", d) && !card_read("nothing", d), "names that are no maps");
    // areas over each other: boxes at 0 and at -6, and one a step lower
    MapData m; m.card = c; auto zone = [&](const char* n, f32 x, f32 y, f32 z, f32 hx, f32 hz) { m.markers.push_back({"zone", n, {x, y, z}, 0, hx, hz, 0}); }; zone("Front Desk", 0, 0, 0, 20, 20); zone("Yard", 40, 0, 0, 20, 20); zone("Low Walk", 0, -6, 0, 30, 30); zone("Bells", 0, -1, 24, 20, 4);
    struct { vec3 at; int slot; const char* what; } WHERE[] = {{{0, 0, 0}, 0, "hall"}, {{0, 1.2f, 0}, 0, "in a jump"}, {{0, -.4f, 0}, 0, "a step down"}, {{0, -3, 0}, 5, "falling through the opening"}, {{0, -6, 0}, 5, "lower deck"}, {{25, -6, 0}, 5, "lower deck, under the yard"}, {{25, 0, 0}, 1, "yard"}, {{61, 0, 0}, 1, "beside the yard"}, {{61, -6, 0}, 5, "far out on the lower deck"}, {{0, -1, 24}, 11, "the sunken room"}, {{0, -40, 0}, 5, "below everything"}, {{0, 0, 31}, 11, "beside the sunken room"}};
    for (auto& w : WHERE) CHECK((int)m.zone_at(w.at) == w.slot, "%s: area %d instead of %d", w.what, (int)m.zone_at(w.at), w.slot);
    // power that fades, blocks, no lightning
    m.markers.push_back({"power_time", "", {}, 0, 2, 4, 2}); m.markers.push_back({"player_spawn", "", {}, 0}); m.markers.push_back({"block", "pallet", {3, 0, 3}, .5f, 1.2f, 1.f, 1.25f}); m.name = "tryout"; m.world.statics.push_back({{0, -.5f, 0}, {20, .5f, 20}}); m.world.build(); m.bounds = m.world.bounds; m.blocks = blocks_read(m.markers, m.card);
    Sim s; sim_init(s, m, 3, true); sim_add_player(s, "A"); sim_start(s); CHECK(blocks_of(s).size() == 1 && std::fabs(blocks_of(s)[0].box.half.y - .625f) < 1e-4f && block_state(s, 0) == BLOCK_SHUT && block_near(s, {3, 0, 4}, 2) == 0, "one block");
    CHECK(block_set(s, 0, BLOCK_OPEN) && block_state(s, 0) == BLOCK_OPEN && !block_set(s, 1, BLOCK_OPEN) && block_near(s, {3, 0, 4}, 2) == -1, "it opens"); bool flash = false;
    auto run = [&](f32 sec) { for (int i = 0; i < (int)(sec * 60); i++) { sim_tick(s, TICK); for (const SimEvent& e : s.events) flash |= e.type == Ev::Lightning; s.events.clear(); } };
    run(1); power_off(s, 2, false); power_off(s, 1, false); run(1); CHECK(std::fabs(power_level(s, 2) - .75f) < .02f && power_level(s, 1) == 0 && power_level(s, 0) == 1 && power_level(s, 9) == 1, "after 1 s: %.2f and %.2f", power_level(s, 2), power_level(s, 1)); run(4); CHECK(power_level(s, 2) == 0, "gone"); power_on(s, 2, -1); run(1); CHECK(std::fabs(power_level(s, 2) - .5f) < .02f, "coming back: %.2f", power_level(s, 2)); run(60); CHECK(!flash, "lightning in a dry sky");
    CHECK(spawn_gap({0, 0, 0}, {3, 4.9f, 4}) == 5 && spawn_gap({0, 0, 0}, {3, -6, 4}) == 23, "spawn_gap");
    fs::remove_all(dir); if (fails) { std::printf("map_card: %d of %d checks failed\n", fails, checks); return 1; } std::printf("map_card ok (%d checks)\n", checks); return 0;
}
