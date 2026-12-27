// Black Friday - blocks: things that change the way through a map while it is played (pallets a tank rolls flat, shutters, panes, shelves on rails). One mechanism for all of them.
// A block stands in the map as marker `block`: name = its kind (a line "blocks" in the map's card gives the kind its three models, else they are called <name>, <name>_cracked and <name>_open), pos = middle of its foot, yaw, a = width, b = depth, c = height in meters.
// The map file holds neither its model nor its collision box: every machine makes both from the marker, whoever draws asks for blocks_of(), block_state() and MapBlock::mesh. An open block takes no room at all: its third model is only a picture (boxes on the floor, a rolled up shutter).
#pragma once
#include "phys/phys.h"
namespace bf {
struct Sim; struct MapData; struct Marker; struct MapCard;
constexpr int MAX_BLOCKS = 128, BLOCK_WORDS = 8;             // two bits each, so they take the first eight numbers of Sim::map_state
enum BlockState : u8 { BLOCK_SHUT, BLOCK_CRACKED, BLOCK_OPEN };       // cracked: still in the way, but looks and is weaker (the rules of the map say what that means)
struct MapBlock { std::array<std::string, 3> mesh; Obb box; std::string name; };    // mesh: shut, cracked, open. box: turned as the model is; the model's foot lies at box.center - {0, box.half.y, 0}
std::vector<MapBlock> blocks_read(const std::vector<Marker>& markers, const MapCard& card);       // for map_load
const std::vector<MapBlock>& blocks_of(const Sim& s);           // MapData::blocks; block_state(s, i) belongs to blocks_of(s)[i]
u8   block_state(const Sim& s, int i);                       // BlockState, on every machine
bool block_set(Sim& s, int i, u8 state);                     // host; false while somebody stands in the box (only when it would shut) or when there is no such block
void blocks_init(Sim& s);                                    // everything shut, as the map has it. sim_init calls it
void blocks_tick(Sim& s);                                    // every machine, every tick: collision box, and on the host the way cells, follow Sim::map_state
int  block_near(const Sim& s, vec3 at, f32 reach);           // the nearest block that is not open and whose box is nearer than `reach`; -1 = none
void blocks_to_nav(Sim& s);                                  // host, once the way grid is there
void wall_put(CollisionWorld& w, i32 index, const Obb& box, bool there);      // a fixed box out of the world or back into it, without building the tree anew. Only for a world whose tree belongs to it alone
} // namespace bf
