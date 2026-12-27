// Black Friday - the parts of a map that gameplay needs (collision, markers, zones, nav). Loaded from map/<name>.bfmap.
#pragma once
#include "game/map_card.h"
#include "game/blocks.h"
namespace bf {
struct Marker { std::string kind, name; vec3 pos; f32 yaw = 0, a = 0, b = 0, c = 0; };
enum class Zone : u8 { Electronics, Home, Garden, Toys, Auto, Center, Apparel, Grocery, Checkout, Pharmacy, Dock, Outside, COUNT };
extern const char* ZONE_NAMES[(int)Zone::COUNT];            // "Electronics", "Home & Living", "Garden & Outdoor", "Toys", "Auto Center", "Center Aisle", "Apparel", "Grocery", "Checkout", "Pharmacy", "Loading Dock", "Parking Lot"
struct ZoneBox { Zone zone; vec3 center; f32 hx = 0, hz = 0, yaw = 0; };                                 // parsed from the `zone` markers when a map is loaded or made
struct MapData {
    std::string name; CollisionWorld world; std::vector<Marker> markers; std::vector<MapLight> lights; aabb bounds; u64 hash = 0; std::vector<const Marker*> find(std::string_view kind) const;
    Zone zone_at(vec3 p) const; std::vector<ZoneBox> zones;                                   // zone_at: of the zone boxes around p the highest that is not above p, then the smallest; between boxes the nearest one
    // What the areas are called, on which switch they hang, whether they have a roof: always from here, never from ZONE_NAMES or ZONE_CIRCUIT, those are the store's. y: the height, it matters only in a map with a set of areas per level.
    MapCard card; std::vector<MapBlock> blocks; const AreaSet& set(f32 y = 0) const; const AreaInfo& area(Zone z, f32 y = 0) const { return set(y).areas[std::min<size_t>((size_t)z, 11)]; }
    u8 circuit_of(Zone z, f32 y = 0) const { return area(z, y).circuit; } const char* area_name(Zone z, f32 y = 0) const { return area(z, y).name.c_str(); } bool open(Zone z) const { return area(z).open; } bool field(Zone z) const { return area(z).field; }      // circuit_of: 0 to 3 or NO_CIRCUIT. open: no roof over it. field: cars arrive there
    bool under_sky(vec3 p) const { return open(zone_at(p)); } bool has_field() const { for (const AreaInfo& a : set().areas) if (a.field) return true; return false; }
};
bool zone_from_name(std::string_view name, Zone& out);      // forgiving: "Garden & Outdoor", "garden", "Loading Dock", "dock", "entrance" (= Checkout)
bool map_load(const char* name, MapData& out);              // game/map.cpp; no renderer needed. "test" gives the built-in arena. False = missing or damaged file, out is then empty
bool map_make_test(MapData& out);                           // small built-in arena so gameplay, AI and physics can run before the art exists

// Grid navigation, 0.4 m cells, built from the colliders. Several agent sizes share one grid through a clearance field.
struct NavGrid {
    // Storeys: the first w * h cells are the ground floor. What lies above it (galleries, catwalks, the upper part of a staircase) follows storey by storey, only the rows that are needed. A map without upper floors has one storey.
    struct Storey { int first = 0, row = 0, rows = 0; f32 lo = 0, hi = 0; }; std::vector<Storey> storeys;     // cell (i, k) of a storey has the number first + (k - row) * w + i. lo, hi: its lowest and highest floor
    f32 cell = .4f; int w = 0, h = 0; vec3 origin; std::vector<u8> clearance; std::vector<u8> cost;   // clearance in cells to the nearest wall (0 = blocked). Cell (i, k) of the ground floor has index k * w + i and its low corner at origin + {i * cell, 0, k * cell}
    int cells() const { return (int)height.size(); } int cell_at(vec3 p) const;                         // number of the cell p stands on: the highest floor that is not above p. -1 = off the map. The cell may have no floor at all
    int storey_at(vec3 p) const { const int c = cell_at(p); int s = 0; for (int i = 1; i < (int)storeys.size() && c >= storeys[(size_t)i].first; i++) s = i; return s; }      // 0 = the ground floor
    vec3 middle(int c) const; int cell_in(int storey, int i, int k) const { const Storey& q = storeys[(size_t)storey]; return i < 0 || i >= w || k < q.row || k >= q.row + q.rows ? -1 : q.first + (k - q.row) * w + i; }
    void build(const MapData& m); bool walkable(vec3 p, f32 radius) const; vec3 nearest(vec3 p, f32 radius) const;     // walkable is exact, not per cell. nearest: closest spot that is connected to the rest of the store
    bool path(vec3 from, vec3 to, f32 radius, std::vector<vec3>& out) const;                             // smoothed corners, out excludes `from`. Ends at the closest reachable spot when `to` is on a counter or inside something; false = no way at all
    struct Flow { std::vector<u16> dist; vec3 goal; u8 size_class = 0; }; void flow(vec3 goal, Flow& out, f32 radius = .4f) const; vec3 flow_dir(const Flow& f, vec3 p) const;   // cheap pursuit for crowds. dist in tenths of a cell, 65535 = unreachable; flow_dir is a level unit vector, zero at the goal
    // The same field in slices, for the big map: call it every tick with the same `work` until it returns true. Until then `out` keeps the last complete field, so nobody has to wait. 20000 cells take about a third of a millisecond; a slice of a finished work starts the next field.
    struct FlowWork { struct Front; Flow next; std::shared_ptr<Front> front; bool busy = false; }; bool flow_slice(vec3 goal, Flow& out, FlowWork& work, f32 radius = .4f, int cells = 20000, f32 far = 0) const;      // far: only so many meters of way around the goal, all beyond stays 65535 (0 = the whole map)
    bool straight(vec3 a, vec3 b, f32 radius) const;        // can a body walk from a to b in a straight line?
    int  dearest(vec3 a, vec3 b) const;                     // the highest `cost` on the straight line from a to b
    f32  strain(vec3 a, vec3 b) const;                      // and the sum of what lies under or beside a wreck on it, in cells times cost
    f32  floor_y(vec3 p) const;                             // height of the walkable floor here (p.y when there is none). With several storeys: of the one p stands on
    std::span<const int> column(vec3 p) const;              // the cells with a floor over and under each other here, lowest first
    // Meters to the nearest open edge: the floor ends there, it goes down more than 1.2 m, and neither a wall nor a handrail stands before it. At most EDGE_FAR; 0 = he is over the edge already. Only on maps where one can fall to
    // his death (MapCard::falls), in the store always EDGE_FAR. A microsecond in the middle of a floor, two at the edge.
    f32  edge(vec3 p) const;
    vec3 inward(vec3 p) const;                              // the level direction away from it, and back onto the floor for somebody beyond it. {0, 0, 0} = none within EDGE_FAR
    size_t bytes() const;                                   // what the grid takes in memory
    // Things that stand in the way or do not (game/blocks.h). build() never sees them; blocks() names their boxes once, all of them out of the way at first, and block() closes and opens the steps they cut: some 50 microseconds.
    void blocks(const std::vector<Obb>& boxes); void block(int i, bool shut);
    // `cost` is extra effort per cell in tenths of a cell; build() fills in a little near walls. AI may raise it (danger, crowding) and lower it again at any time, path() and flow() follow.
    std::vector<f32> height; struct Detail; std::shared_ptr<Detail> detail;                       // floor per cell (NO_FLOOR = none), and private data of nav.cpp
    static constexpr f32 NO_FLOOR = -1e30f, EDGE_FAR = 3.2f;
};
constexpr int WRECK_COST = 90, WRECK_DEEP = 195;              // the floor beside a wreck costs so much more, the floor under it so much in all: nobody walks there as long as there is a way round it
constexpr int NAV_CLOSED = 150;                              // from here on a cell counts as 650 more, 25 m of a way. (Not simply 255: whoever adds to a cell for a moment must not run over.)
inline int nav_effort(int cost) { return cost >= NAV_CLOSED ? cost + 650 : cost; }
struct CoverPoint { vec3 pos; f32 yaw; bool low; };         // stand here, wall is toward yaw
void find_cover(const MapData& m, const NavGrid& n, std::vector<CoverPoint>& out);
} // namespace bf
