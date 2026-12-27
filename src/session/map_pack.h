// Black Friday - the packs of the maps. The store lies in the pack of the game; every other map has a pack of its own with its level, its light, its models and images. Its card (data/map/<id>_card.json) lies in the signed pack
// of the game and names the size and the SHA-256 of that pack. So a map that comes from another computer needs no signature of its own: either it is exactly that one, or it is thrown away.
//   user_dir()/maps/<id>.pak            where the game looks first. An update replaces the folder of the game, and the maps stay
//   <folder of the game>/maps/<id>.pak  how it comes with the download; it gets a second name up there (or is copied, when that is another disk)
//   user_dir()/maps/.<id>.part          on its way in
//   user_dir()/maps/checked             which of them have been compared already, so that a start does not read them all
// A guest whose room plays a map that is missing here reads how much would travel, and gets it with one click over a visit (net/visit.h) beside his connection as a player. He keeps his place in the room and is in it as soon as the map
// is here, without a restart. Nothing from a public room, nothing without a click, nothing through a relay. What has arrived stays when the line breaks or he changes his mind, until the game ends.
// A development copy finds the maps as loose files and has none of this.
#pragma once
#include "game/map_card.h"
#include "session/install.h"
#include "session/update.h"
namespace bf {
void maps_start(const std::string& folder);                 // once, after vfs_init() and before anything is loaded: finds the packs and adds them to the files of the game. folder: of the game, without a slash at its end. Comparing one for the first time takes about a second
bool map_ready(const MapCard& c);                           // finished: its card says "ready": true. Only then does it go into a package, like weapon_ready() for guns (blackfriday --data data --shown, tools/bfpack.py). A development copy shows every map it finds
const std::vector<MapPack>& maps_packed();                  // the ones in use, for the host to hand on

// Look: asking the host for it. Offer: the question. Get: on its way. Check: compared with its card. Ready: it is one of the maps of this game now, load it. Failed: `why` says it in a sentence
enum class MapStep : u8 { None, Look, Offer, Get, Check, Ready, Failed };
struct MapView { MapStep step = MapStep::None; int number = -1; std::string map, host, why; u64 bytes = 0, got = 0; f64 seconds = 0, since = 0; f32 speed = 0, part = 0; bool quiet = false, wait = false; };       // as in UpdateView. wait: others are being served, we are next
UpdateText map_text(const MapView& v);                      // the page, as for a new version (ui/menu_update.cpp)
void map_look(const NetConfig& c, const NetOther& host, const MapCard& card);           // the page opens. host: net_here()
void map_yes();                                             // the click on "Get it", or on "Try again"
void map_no();                                              // "Not now", "Cancel", "Close", or the host has gone on to another map
const MapView& map_frame();                                 // every frame
const NetOther& map_from();                                 // whose room it is, to join it once more when the connection as a player broke meanwhile
void maps_stop();                                           // at the end of the program
extern void (*map_step)(const char* where);                 // tests stop here
} // namespace bf
