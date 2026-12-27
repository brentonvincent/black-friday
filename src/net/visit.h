// Black Friday - handing on the game itself: a host of a private room gives his newer version, a guest gets it. What session/update.cpp needs from the network; the bytes travel in net/haul.h. The pack of a map goes the same way to
// a guest who has our version already (session/map_pack.cpp): it is the version of the NetConfig that decides at the host's what he hears.
// Nothing here writes a file or decides what is taken: the list that comes from the host is unread text until game_list_read() (net/sign.h) has found the maker's signature under it.
#pragma once
#include "net/haul.h"
#include "net/net.h"
namespace bf {
void net_give(std::shared_ptr<net::HaulSource> from);       // from now on whoever has an older version and knows the password of our room can get this one. nullptr: nothing
std::string net_giving();                                   // for the host: "“Alex” is getting your version, 40 %.", empty = nobody is

enum class NoVisit : u8 { Other, Busy, NoWay, Nothing };    // why it failed, for whoever has better words for it than `why`: two others are being served | the routers let no direct line through | this host cannot give that
struct NetVisit {
    NetState state = NetState::Idle; std::string why, list; // Finding: on the way there. Connected: talking. Failed: over, `why` says so in a sentence for the player. list: the host's blackfriday.list, as it came
    bool measured = false, quiet = false, changed = false; NoVisit reason = NoVisit::Other; f32 line = 0, pace = 0, speed = 0; u64 got = 0, total = 0;      // line: bytes a second that fit through, known when `measured`. pace: how much of that we ask for; less while a match runs there. changed: they have another version now than the one we asked for. quiet: the connection is gone, it is being looked for. speed: what arrives now. got, total: of what net_visit_want() asked for last, 0 of 0 until the first piece can be asked for
};
bool net_visit(const NetConfig& c, const NetOther& host);   // go to this host as a visitor, for the version that net_other() told us about. On a line of its own: no player, no match, beside everything else in net.h. What has arrived stays, whatever happens to the line, until net_visit_end()
void net_visit_want(std::vector<net::HaulIn::File> files, std::shared_ptr<net::HaulSink> into, std::string list, bool before_the_click = false);    // before_the_click: only to look, the host hears nothing about how far we are. list: what these files belong to; when the host has another one by now, nothing is asked for. The same files once more after a new net_visit(): it goes on where it was
NetVisit net_visiting();
void net_visit_end(bool have_it, bool wait = false);        // have_it: we have everything, tell the host. Saying goodbye takes a tenth of a second or two, in the background unless `wait`
namespace net { u64 stored_install(); }                     // net.cpp: the number of this copy of the game
} // namespace bf
