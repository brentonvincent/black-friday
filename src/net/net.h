// Black Friday - networking. Up to 4 players, one of them is the host. Encrypted UDP. People meet in rooms: a name and a password, or public for everybody.
// How a join works: name and password give both sides the same keys and the same meeting place. They swap sealed address lists in the home network and
// through public message brokers, punch through both routers, then talk directly. If that is impossible the traffic is relayed.
#pragma once
#include "core/core.h"
namespace bf {
constexpr int MAX_PLAYERS = 4; constexpr u32 NET_PROTOCOL = 4;
enum class NetChannel : u8 { Unreliable, Reliable };        // Unreliable: newest snapshots/inputs. Reliable: ordered, resent until acknowledged
enum class NetState : u8 { Idle, Starting, Hosting, Finding, Punching, Connected, Failed };
enum class NetPath : u8 { None, Local, Lan, Direct, Relay };
struct NetEvent { enum Type : u8 { PeerJoined, PeerLeft, Message, StateChanged } type; int peer = 0; NetChannel channel = NetChannel::Unreliable; std::vector<u8> data; std::string text; f64 time = 0; };   // peer: host sees 1..3, a client sees 0 (the host). time: when it came in (time_now()), also when the game reads it much later
struct NetPeerInfo { bool connected = false; std::string name; f32 rtt_ms = 0, loss = 0, kbps_in = 0, kbps_out = 0; NetPath path = NetPath::None; u64 install = 0; f32 silent_s = 0; };   // loss 0..1; kbps: thousand bits a second; install: random number of that player's copy of the game in this room, the same when he comes back; silent_s: seconds since we last heard him, above 2.5 the connection is being repaired
struct NetConfig { std::string player_name = "Player"; u16 port = 0; bool allow_internet = true, allow_relay = true; std::string override_broker, override_stun; f32 sim_loss = 0, sim_latency_ms = 0, sim_jitter_ms = 0; u64 install = 0; u32 build = 0; std::string version; bool takes = false; };   // sim_*: bad-network testing on everything this machine sends to players: share lost 0..1, delay one way. override_*: "host:port,host:port". install: 0 = the number stored in user_dir(); tests with two copies on one PC pass their own. build: a number that differs whenever two copies cannot play together (rep_layout() and VERSION, see match_number() in main.cpp); 0 = do not compare. version: "1.2", what players and later versions read about our copy; it decides nothing by itself

// ---- rooms ----
struct NetRoom { std::string name, password; bool open_to_all = false; };             // open_to_all: everybody may join, the password is ignored
struct NetRoomInfo { u64 id = 0; std::string name, host; int players = 1, places = 4, wave = 0; bool locked = false, home = false, full = false, other_version = false, newer = false, older = false; std::string version; f32 ping_ms = -1; u8 map = 0; };   // home: in the same home network; locked: needs a password; wave 0: in the lobby; map: number of the map (MapCard::number), 0 = the store; ping_ms: -1 = not known; other_version: we cannot play there. Then newer, older and version say which one it is, as far as that is known
bool net_host(const NetConfig& c, const NetRoom& r);        // returns at once; watch net_state(). false: the room cannot be opened like this, net_status_text() says why
bool net_join(const NetConfig& c, const NetRoom& r);        // name + password, typed, pasted or from the recent rooms. open_to_all: the public room with this name
bool net_join(const NetConfig& c, u64 room_id, std::string_view password = {});       // from the list; password only for a locked room at home
bool net_join_address(const NetConfig& c, std::string_view address, std::string_view password = {});   // "192.168.1.5:27500"; password: if the room there has one
void net_rooms_watch(bool on, const NetConfig& c = {});     // the Join screen is open. Cheap, may be called every frame. c: only override_broker, allow_internet and build matter
std::vector<NetRoomInfo> net_rooms();                       // sorted: at home first, then with free places, then by name; stable from frame to frame. Empty while nobody watches
std::string net_rooms_text();                               // why the list may still miss something: "Looking for open rooms...", that the internet does not answer, or that there are too many. Empty = the list is complete: a room that is not on it is not open to all
void net_room_note(int players, int wave, int map = 0);     // the host tells what the list should show; cheap, call it every frame
NetRoom net_room();                                         // the room we are in, for lobby and pause screen. Still there after it failed, for "Join again"; empty after net_close()
struct NetOther { bool yes = false, newer = false, older = false, gives = false, takes = false; std::string host, version, at; NetRoom room; };         // yes: the last join failed because the two copies of the game are different versions. host: who has the other one; version, newer, older: which one it is, all empty when that copy does not say (1.1). gives: whoever knows the password of that room can get the version from the host. takes: that copy could get a newer one from us, if we opened a room
NetOther net_here();                                        // a guest who is connected: the same facts about the room he is in, for a visit to the same host (visit.h). yes = false: he is in none
NetOther net_other();                                       // stays until the next net_...join, net_host() or net_close()
bool net_room_taken();                                      // net_host() failed because this room is already open somewhere else: join it with net_join(c, net_room())
std::string net_password_make();                            // "mop-bucket-27": two words from a list of 1024 and a number from 10 to 99
bool net_room_check(const NetRoom& r, std::string* why = nullptr);        // false: not possible like this, why = "The password needs at least four letters or numbers." true with a text in why: allowed, but show the friendly hint
std::string net_room_text(const NetRoom& r);                // the line for the clipboard: "Black Friday room: Sam's store, password: mop-bucket-27"
bool net_room_parse(std::string_view text, NetRoom& out);   // finds that line in a pasted text; false: there is none
bool net_is_address(std::string_view text);                 // the name field holds "192.168.1.5" or "192.168.1.5:27500" instead of a name: use net_join_address()

// ---- the connection ----
void net_close();
void net_pump(std::vector<NetEvent>& out);                  // call once per frame
void net_send(int peer, NetChannel ch, const void* data, size_t size);   // up to 64 KB; large messages are split and rejoined
void net_send_latest(int peer, int slot, const void* data, size_t size); // Unreliable, and replaces a message of the same slot (0..255) that is still waiting: snapshots, player states. On a slow line only the newest leaves
void net_broadcast(NetChannel ch, const void* data, size_t size, int except_peer = -1);
// The walkie-talkie (src/voice). A voice packet is at most 140 bytes: 0 low three bits 0, then the player's number in two bits (the host writes it, so nobody can speak as somebody else), then three free ones | 1, 2 free |
// 3 low six bits: how many bytes of the packet before stand in front, left out on a relay | the rest, which may be cut off anywhere. It is never sent again and never in front of the game's own messages; when the line is full it is thrown away.
void net_voice(const void* data, size_t size);              // ours, to everybody in the room. From any thread
void net_voice_sink(void (*f)(int player, const u8* data, size_t size, f64 time));       // gets the voices of the others on the network's own thread as soon as they come in; time: when that was, time_now(). nullptr = nobody listens
void net_kick(int peer, std::string_view reason);           // removes him and keeps his copy of the game out until the room closes
void net_rename(int peer, std::string_view name);           // what our sentences call this player from now on. -1 = ourselves: whoever we meet later reads the new name, and so does the list of open rooms
NetState net_state(); std::string net_status_text();       // status text is shown to players: plain words, e.g. "Connecting directly..."
NetPeerInfo net_peer(int peer);
int net_my_slot();                                          // our place in the match: host 0, clients 1..3 as given by the host, the same again after a reconnect
std::string net_lan_address();                              // "192.168.1.5:27500" for friends in the same home who rather type an address; empty without a network
std::string net_diagnosis();                                // one line for the log: what was found out about both routers and the way in use
void net_shutdown();                                        // at the end of the program: waits for the last goodbyes (at most .6 s). Also happens by itself at exit
} // namespace bf
