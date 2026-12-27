// Black Friday - how a match travels between the players' machines. No sockets in here: the session hands over what arrived and a way to send.
//
// The host runs the game. Each other player ("guest") gets snapshots, about 24 a second: the whole world in small whole numbers, written as the
// difference to the newest state this guest is known to have. A lost snapshot costs nothing, the next one simply starts from an older state.
// A guest runs only its own player, at once and without waiting for anybody. Everything else it shows about a tenth of a second late, so that it can
// move smoothly between two known states. What the guest does itself (shots, purchases, thrown frags, the cart in its hands) answers immediately.
//
//   RepHost    on the host: one tick() call runs the whole match, guests included. With no guests this is a solo game
//   RepClient  on a guest: tick() moves the mirror forward, runs the own player and sends what he did
//   the rest   building blocks of the two, open for the tests
#pragma once
#include <optional>
#include "game/sim.h"
#include <deque>
namespace bf {

// ---- bits ----
struct BitOut { std::vector<u8>& to; u64 acc = 0; int held = 0; explicit BitOut(std::vector<u8>& v) : to(v) {} void put(u32 v, int n); bool flag(bool b) { put(b, 1); return b; } void end(); };      // end(): fill up the last byte
struct BitIn { const u8* p; size_t bits, at = 0; bool ok = true; BitIn(const u8* d, size_t bytes) : p(d), bits(bytes * 8) {} u32 get(int n); bool flag() { return get(1); } size_t bytes_used() const { return (at + 7) / 8; } };    // past the end: zeros, and ok = false

// ---- the world in whole numbers ----
// A row per thing, a column per property. Both sides keep the same rows, so a snapshot needs only the columns that changed.
enum RowKind : u8 { RK_WORLD, RK_MAP, RK_PLAYER, RK_CIRCUIT, RK_DOOR, RK_CALLIN, RK_SMOKE, RK_ENEMY, RK_SHOT, RK_CART, RK_PLACED, RK_PICKUP, RK_INTERACT, RK_COUNT };
struct WorldState {
    u16 seq = 0; u32 tick = 0; std::vector<i32> v; std::vector<u32> as_of;                   // tick: host's tick it shows. as_of: per row, the tick its values are from (older when it had to wait for room in a snapshot)
    const i32* row(RowKind k, int i) const; i32* row(RowKind k, int i) { return const_cast<i32*>(std::as_const(*this).row(k, i)); } u32 age_of(RowKind k, int i) const;
};
// What the host tells a guest about the guest's own player, frozen at the moment the host changed it (see "who owns what" in src/net/README.md)
struct OwnNote { WeaponSlot guns[2]; u8 cur = 0; u32 base = 0; vec3 put; f32 put_yaw = 0; }; // cur: only for the start, when he has nothing in his hands yet. base: stamp of the guest's report the host was working with when it changed the guns
void world_pack(const Sim& s, int for_player, const OwnNote* own, WorldState& out);          // for_player: that player's own movement is left out, he knows better. -1 = nobody, everything goes in
u32  rep_layout();                                          // changes with every table, enum or column that both sides must agree on: different = the two copies of the game do not fit together

class SnapSender {                                          // on the host, one per guest
public:
    void reset(); void ack(u16 seq);
    bool write(const WorldState& now, vec3 eye, vec3 look, size_t budget, f64 time, ByteWriter& w);     // false = nothing to send now (the first full state is still on its way). Stays under `budget` bytes by leaving the least important rows for later; the very first state is written completely
    struct Stats { u32 count = 0, full = 0, partial = 0, left_out = 0; u64 bytes = 0; u32 largest = 0; } stats; std::array<u64, RK_COUNT> kind_bits{};
    const WorldState* sent(u16 seq) const;                  // what the guest has after receiving this one
private:
    static constexpr int KEEP = 64; std::vector<WorldState> ring; std::vector<u16> waiting; u16 next = 1, known = 0; bool have = false; f64 full_at = -1e30; f32 full_wait = .3f;
    struct Pick { u16 row; u8 kind, how; u16 bits; f32 score; }; std::vector<Pick> picks; std::vector<u8> chosen;
};
class SnapReceiver {                                        // on a guest
public:
    void reset(); bool read(ByteReader& r);                 // false = damaged, or it builds on a state that is no longer here; nothing changes then
    u16 newest() const { return top; } bool any() const { return have; } const WorldState* latest() const { return have ? &ring[top % KEEP] : nullptr; }
    // One row at a given time. Rows wait for room in a snapshot now and then, so each one has its own history.
    const i32* known(RowKind k, int i, f64 tick, u32* as_of = nullptr) const;                // the last thing known about it at or before that time (the first thing at all when everything is later)
    const i32* next_known(RowKind k, int i, u32 after, u32* as_of = nullptr) const;          // the first thing known later than that, or nullptr
    u32 broken = 0, unknown_base = 0, taken = 0;
private:
    static constexpr int KEEP = 64; std::vector<WorldState> ring; u16 top = 0; bool have = false; WorldState work;
};

// Turns uneven arrivals into an even clock. Stamps and times in seconds.
struct Playout {
    bool on = false; f64 view = 0, best = 0, newest = 0, off_best = 0; f32 gap = .042f, late = .01f, delay = .1f, floor = .1f; int snaps = 0, off_run = 0;    // floor: never closer to the newest data than this. off_*: messages in a row that were all much too late, and the best of them
    void arrived(f64 stamp, f64 now); f64 step(f64 now, f32 dt);                              // arrived: when it came in, not when somebody got around to reading it. step: moves on by dt, a little faster or slower when the line changed, and returns the time to show
};

// ---- messages ----
// `to`: number of the player it goes to (0 = the host). slot >= 0: unreliable, and a newer one with this slot replaces it as long as it has not left. REP_LOOSE: unreliable
using RepSend = std::function<void(int to, int slot, const std::vector<u8>& data)>; constexpr int REP_RELIABLE = -2, REP_LOOSE = -1;
struct OwnerState { u32 stamp = 0; u16 seen = 0; u8 loadout = 0, spawn = 0; Player p; };     // a guest's report about its own player: stamp = its tick, seen = newest snapshot it has, loadout / spawn = the host's changes it has taken over
void owner_write(const OwnerState& o, ByteWriter& w); bool owner_read(OwnerState& o, ByteReader& r);
struct Happened { u32 tick = 0; SimEvent e; };              // an event and when it was, on the clock of the machine that sends it
void happened_write(std::span<const Happened> e, ByteWriter& w); bool happened_read(std::vector<Happened>& e, ByteReader& r);
bool event_matters(const SimEvent& e);                      // must not get lost (kills, power, doors...); the others are effects
bool event_from_guest(const SimEvent& e, int pid);          // things a guest's machine decides about its own player
bool event_at_once(const SimEvent& e, int me);              // the answer to something I did: shown when it arrives, not with the rest of the world
int  rep_event_count();                                     // number of event types
struct SpeedNote {                                          // how smoothly the game ran on one computer. A guest's notes go to the host as well, so that one log.txt tells about everybody
    std::string card; u16 width = 0, height = 0, window = 0, wave = 0, phase = 0, seconds = 0, pictures = 0, half = 0, most = 0, worst = 0, worst_at = 0, late = 0, gpu = 0, cpu = 0, used = 0, budget = 0;
    // pictures: per second. half, most (of them), worst, gpu, cpu: tenths of a millisecond. used, budget: MB of the card's memory. seconds 0: too little to say anything
    std::string line() const;                               // "during wave 4, 1920x1080 full screen: 106 s, 81 pictures a second, ..."
};
void speed_write(const SpeedNote& s, ByteWriter& w); bool speed_read(SpeedNote& s, ByteReader& r);

class RepHost {
public:
    RepSend send; std::string error;                        // error: plain words for the player when somebody's game does not fit to this one
    void begin();                                           // after every sim_init(..., host = true). Everybody has to join() again then
    void join(Sim& s, int slot, std::string_view name, u64 install, bool relay = false);     // he is connected; his body appears as soon as his machine is ready. The same install gets its money and guns back
    void leave(Sim& s, int slot);                           // his things are kept in case he returns during this match
    void request(Sim& s, int me, const Request& r) { sim_outbox(s).push_back({(u8)me, r}); }                // from the shop screens and menus of the player on this machine: done in the next tick, so that the others hear of it as well
    void rename(int slot, std::string_view name) { if (slot > 0 && slot < SIM_PLAYERS) peers[slot].name = name; }          // what the match calls him from now on (the name that everybody sees is Player::name)
    std::string asked_name(int slot) { return slot > 0 && slot < SIM_PLAYERS ? std::exchange(peers[slot].wish, {}) : std::string(); }              // he has typed another name since the last call: the text as it came, not cleaned. Empty nearly always
    bool speed(int slot, SpeedNote& n) { if (slot <= 0 || slot >= SIM_PLAYERS || !peers[slot].speed) return false; n = *std::exchange(peers[slot].speed, std::nullopt); return true; }     // his computer has told how smoothly it runs since the last call
    void slow_line(int slot, bool on) { if (slot > 0 && slot < SIM_PLAYERS) peers[slot].slow = on; }        // reached through a relay: ten snapshots a second and fewer effects
    bool take(Sim& s, int slot, const u8* d, size_t n, f64 when);  // a message from him, and when it came in (NetEvent::time). false = nonsense
    void start(Sim& s);                                     // use this instead of sim_start()
    void tick(Sim& s, int me, const PlayerCmd& cmd, f64 now);      // one 60 Hz tick, also in the lobby. Afterwards s.events holds what happened: present it and empty the list before the next tick. What something else adds to the list between two ticks reaches the guests as well. me = -1: nobody plays on this machine
    bool ready(int slot) const { return slot > 0 && slot < SIM_PLAYERS && peers[slot].on && peers[slot].ready; }
    const SnapSender& snaps(int slot) const { return peers[slot].snaps; } const Playout& clock(int slot) const { return peers[slot].clock; }
    size_t budget = 1100;                                   // bytes per snapshot; with everything around it that still is a single packet. 140 less through a relay: only ten packets a second go there, and a voice (src/voice) rides along in what is left of them
    f32 every = 2.4f;                                       // ticks between two snapshots
    u32 nonsense = 0;                                       // messages that made no sense
private:
    struct Deed { bool hit = false; HitClaim claim; Request ask; };                          // what a guest reports, in the order in which he did it
    struct Peer {
        bool on = false, ready = false, slow = false; u8 round = 0; std::string name, wish; std::optional<SpeedNote> speed; u64 install = 0; SnapSender snaps; Playout clock; std::deque<OwnerState> reports; f32 silent = 0, next_snap = 0;
        OwnNote note; u32 gun_stamp = 0; u8 loadout = 0, spawn = 0; std::vector<Deed> deeds; std::vector<Happened> from, sure, loose;            // gun_stamp: the report from which the rounds in his guns are known here. from: his own events, waiting for the moment at which we show him
    } peers[SIM_PLAYERS];
    struct Kept { u64 install = 0; Player p; int wave = 0; bool out = false; }; std::vector<Kept> kept; u8 round = 0; WorldState scratch; ByteWriter w; std::vector<i8> origin; std::vector<SimEvent> extra; std::vector<std::pair<SimEvent, int>> news;
    size_t told = 0; SimEvent mark;                         // the list of events when we last looked at it: its length and its last entry. Everything behind that is new
    void open(u8 msg, int slot); void post(int slot, int how) { if (send) send(slot, how, w.buf); } void looked(const Sim& s) { told = s.events.size(); if (told) mark = s.events.back(); } void gather(const Sim& s);
    void add(Sim& s, int slot); void guest_moves(Sim& s, int slot, f64 now); void guest_acts(Sim& s, int slot); void notes(Sim& s, int slot); void share(Sim& s, int slot, f64 now); void tell(int slot, std::vector<Happened>& list, bool reliable);
};

class RepClient {
public:
    RepSend send; std::string error;                        // error: plain words for the player when the two games do not fit together
    void begin(); bool take(Sim& m, const MapData& map, const u8* d, size_t n, f64 when);     // when: the moment it came in (NetEvent::time). The first message makes the mirror (sim_init inside). false = nonsense
    int wants_map() const { return held.on ? held.number : -1; }       // the host plays another map than the one take() was given: its number. The host waits for our answer until map_ready() is called with that map. -1 = nothing to do
    bool map_ready(Sim& m, const MapData& map);             // here it is. false: nobody asked for this one
    bool ready() const { return made && snaps.any(); } int me() const { return pid; }         // ready: there is something to show and to play in
    void tick(Sim& m, const PlayerCmd& cmd, f64 now);       // one 60 Hz tick. Afterwards m.events holds what to present; empty it before the next tick
    void request(const Request& r) { if (asked.size() < 64) asked.push_back(r); }            // from the shop screens and menus
    void speed(const SpeedNote& n);                         // how smoothly the game runs here
    void rename(std::string_view name);                     // I want to be called like this from now on, once ready(). What the host makes of it comes back with the snapshots
    const SnapReceiver& received() const { return snaps; } const Playout& clock() const { return play; } f64 view_tick() const { return view; } u32 nonsense = 0;
private:
    struct Between { const i32 *a = nullptr, *from = nullptr, *to = nullptr; f32 k = 0, dt = 0; }; Between between(RowKind kind, int i, f32 fastest) const;       // a: the row to show. from, to: its two states around the shown moment, k: how far between them (above 1 when nothing newer has come yet), dt: seconds from one to the other
    void open(u8 msg) { w.buf.clear(); w.u8_((u8)(msg | round << 3)); } void post(int how) { if (send) send(0, how, w.buf); }
    void show_enemies(Sim& m); void show_players(Sim& m); void show_mine(Sim& m); void show_things(Sim& m); void show_events(Sim& m); void take_over_guns(Sim& m, Player& p, const i32* row);
    void own_deeds(Sim& m); void ghost_make(const Request& r, const Player& p); void ghosts_tick(Sim& m); void ghosts_show(Sim& m); void cart_show(Sim& m); void cart_tick(Sim& m); void report(Sim& m);
    struct Welcome { bool on = false; u32 layout = 0; u64 print = 0, seed = 0; u8 slot = 0, number = 0, round = 0; } held;
    bool made = false, any_guns = false, any_place = false; u8 round = 0; int pid = -1; SnapReceiver snaps; Playout play; f64 view = 0; std::vector<Happened> later, sure, loose; std::vector<Request> asked; ByteWriter w, deeds; int since_report = 0;       // later: events that wait until the picture has reached their moment. deeds: hits and requests, already in the form in which they are sent
    // The host changes our guns (shop, pickups) while we use them. used_*: everything this machine did to magazine and reserve so far; bags: the same at the time of each report. So what we did since the state the host changed is added to his numbers.
    struct Bag { u32 stamp = 0; WeaponId id[2] = {}; i32 mag[2] = {}, spare[2] = {}; }; std::array<Bag, 256> bags{}; i32 used_mag[2] = {}, used_spare[2] = {}; u8 loadout = 0, spawn = 0; u32 panes[4] = {};
    struct Fallen { u16 id = 0; f64 since = 0; }; std::array<Fallen, MAX_ENEMIES> fallen{};  // the newest state says he is dying: he falls at once, not a tenth of a second later
    // What leaves my hand flies at once, not after the way to the host and back. twin: the host's number for the same thing, which is not drawn while mine is.
    struct Ghost { bool on = false; Projectile q; vec3 off; u16 twin = 0; f32 age = 0, stuck_t = 0; int place = -1; }; std::array<Ghost, 8> ghosts{}; std::array<u16, 32> twins{}; u8 twin_at = 0; u16 ghost_id = 0;
    struct MyCart { int index = -1; CartBody body; bool held = false; f32 free_t = 0; } cart; std::array<f32, MAX_DOORS> door_guess{};      // the cart in my hands is where my hands are; a door I lean on opens at once, and stays so for these seconds unless the host agrees
};
} // namespace bf
