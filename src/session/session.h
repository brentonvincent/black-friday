// Black Friday - one match, the same way for solo, host and joined games. Glue between game rules and networking; no rendering.
//
//   Solo    the rules run here, nothing touches the network
//   Host    the same rules, plus what the other players' machines report. A host can always play on, whoever leaves and whatever the network does
//   Client  a mirror of the host's game; only our own player is calculated on this PC
//
// How a match travels is written down in game/replication.h, how two computers find each other in net/net.h.
#pragma once
#include "game/sim.h"
#include "net/net.h"
namespace bf {
struct SpeedNote;                                           // game/replication.h
enum class SessionMode : u8 { None, Solo, Host, Client };
struct Session {
    SessionMode mode = SessionMode::None; Sim sim; int me = 0; bool in_match = false, map_ready = false; f32 accumulator = 0, alpha = 1; std::string error;      // me: our place in sim.players, 0 until a joined game tells us another one. error: why the last game ended or did not begin, in plain words
    int wants_map = -1;                                     // a joined game: the host plays another map than the one we came with, this is its number (MapCard::number). The line to him stays open: load it, then call session_map(). -1 = nothing to do
    bool no_retry = false;                                  // `error` is final, joining this room again will not help: we were removed, or the two games are different versions
    struct Impl; std::shared_ptr<Impl> impl;                // the way to the others, and what there is to tell about them
};
bool session_solo(Session& s, const MapData& map, const std::string& name, u64 seed = 0);   // opens the lobby; seed 0 = a different game every time, tests pass a fixed one
bool session_host(Session& s, const MapData& map, const NetConfig& cfg, const NetRoom& room, u64 seed = 0);      // the lobby opens at once, the room a moment later (session_status). When net_room_taken() turns true, ask the player: join that room, or leave
bool session_join(Session& s, const MapData& map, const NetConfig& cfg, const NetRoom& room);                    // these three return at once. As long as session_here() is false we are on the way; when it fails, mode turns None and `error` says why
bool session_join(Session& s, const MapData& map, const NetConfig& cfg, u64 room_id, std::string_view password = {});                  // from net_rooms()
bool session_join_address(Session& s, const MapData& map, const NetConfig& cfg, std::string_view address, std::string_view password = {});
bool session_map(Session& s, const MapData& map);           // from now on this map. A guest: the answer to wants_map. Solo and host: only in the lobby and when a match is over, everybody is in the lobby of the new map afterwards; the guests load it, too. false: not now, or not this one. The map of before may be freed as soon as this returns, and has to stay until then
std::string session_coming(const Session& s, int slot);     // host: who is connected in this place but not in the game yet, because he still loads the map. Empty = nobody
bool session_here(const Session& s);                        // our player stands in a lobby or a match. Solo and host: at once; a joined game: when the first state has come
void session_start_match(Session& s);                       // host/solo: leave the lobby. Host: also the next match in the same room, when the last one is over
void session_frame(Session& s, const PlayerCmd& cmd, f32 dt, std::vector<SimEvent>& events);   // runs 0..n fixed ticks, sends and receives, returns every event to present; sets alpha. Call it in the lobby as well
void session_request(Session& s, const Request& r);         // from UI (buy, ready, skip...)
void session_kick(Session& s, int slot);                    // host: this player has to go, and stays out until the room closes
void session_rename(Session& s, const std::string& name);   // our own name, when the player has typed another one: everybody sees it a moment later, in the lobby and during a match. Without a game, or with the name we have already, nothing happens
void session_speed(Session& s, const SpeedNote& n);         // how smoothly the game ran here just now: a guest tells the host's computer, whose log then knows about both
void session_leave(Session& s);                             // also closes the room or the connection. After a game that ended by itself the room is still known (net_room(), for "Join again") until the next one begins
std::string session_status(const Session& s);               // plain words for the lobby and while joining: "Connecting directly...", "Sam left the game."
std::string session_news(const Session& s);                 // one short line for a running match: somebody came or went, the connection is being repaired. Empty nearly always
} // namespace bf
