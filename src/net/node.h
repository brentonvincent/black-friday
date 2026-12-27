// Black Friday - one machine in the network: opens a room or joins one, finds the other side, gets through both routers, keeps the connection alive.
// Runs on whatever Io it is given; step() does everything that is due and never blocks. net.cpp runs it on its own thread.
// node_room.cpp: rooms, the list, finding the host, what the player reads. node.cpp: everything from the first word of the other side on.
//
// Order of attempts: 1 the home network (multicast and broadcast), 2 the brokers as meeting point, where both sides swap sealed address lists,
// 3 pings to every address of the other side at once until one answers ("hole punching"), with guessed ports when a router hides behind changing
// ones, 4 the brokers as relay. A better way found later takes over without a pause.
//
// Visitors: a guest with an older version of the game cannot play here, but may come for the newer one (haul.h), and a guest with our version who lacks the map comes for that. In a room with a password only, two at a time, never over a relay.
// The host keeps them apart from the players (`desk`, not `peers`): no slot, no name in the lobby, nothing they say reaches the match, and nothing of the match reaches them.
#pragma once
#include "net/haul.h"
#include "net/list.h"
#include "net/mqtt.h"
#include "net/portmap.h"
#include "net/wire.h"
namespace bf::net {
constexpr int PLACES = MAX_PLAYERS + 3;                     // more than players: somebody who comes back while his old connection still looks alive needs a place of his own until he has proven who he is
constexpr int DESK = 2;                                     // visitors at a time
constexpr f64 CLAIM = 2.5;                                  // seconds in which a new host finds out whether his room is open somewhere else already
inline constexpr const char *OTHER_VERSION = "The two copies of the game are different versions. Give both players the same one.", *REMOVED = "The host removed you from this room.", *NO_ROOM = "This room is full.", *ELSEWHERE = "This room is open on another computer. Join it once more.", *CLOSED = "The host has just closed this room.", *TWICE = "You joined again from another window.", *AWAY = "Your connection was gone for too long. Join the same room again to go on.", *BROKE = "The connection broke.",
    *NO_WAY = "The two routers let no direct line through, and a relay is too slow for a whole version of the game. Ask the host to send it to you another way.", *BUSY = "Two players are getting this version right now. Try again in a moment.", *NOT_GIVING = "This copy of the game cannot be handed on.", *IDLE = "You were away for a while.";
std::string said(const std::string& who, const std::string& text);         // for texts that the other side sends us: the sentences above as they are, anything else with a note who says so. A stranger must not be able to speak in the name of the game

struct Path {                                               // one way to reach the other machine
    int sock = -1, broker = -1; Addr to; u8 rank = 1;       // broker >= 0: as messages through that broker. rank 0 same network, 1 across the internet, 2 relay
    f64 born = 0, next = 0, ok_at = -1e9, asked = 0; f32 rtt = 0; int tries = 0; std::array<u32, 8> ping{}; std::array<f64, 8> ping_at{}; u8 turn = 0;       // ok_at: when a ping of ours last came back. asked: since when one is waiting for its answer, 0 = none
    f32 bad = 0; f64 bad_at = 0;                            // relays: share of our packets that got lost there, and when that was
    bool proven() const { return ok_at > 0; }
};
struct Visit { HaulLine line; HaulOut out; f64 busy_at = 0; bool done = false, map = false; };              // what a visit needs beside the connection. busy_at: when they last wanted something. map: at the host's, they have our version and come for the pack of a map
struct Peer {
    bool used = false, joined = false, fresh = false; int slot = 0; u64 id = 0, install = 0; std::string name; Key secret{}, pub{}; Link link; Signal theirs; std::vector<Path> paths; int best = -1;
    f64 since = 0, joined_at = 0, note_at = 0, repair_at = 0, seen_note = 0; int notes = 0; bool interrupted = false, relayed = false; std::array<f64, 8> answered{};       // relayed: the other side already uses the relay
    std::vector<int> spray; size_t spray_turn = 0; f64 spray_at = 0, guess_at = 0; int guesses = 0, sprayed = 0;                            // difficult routers, see spray_step()
    f64 talk_room = 0, talk_at = -1; int hears = -1; f64 hears_at = 0;                       // his voice: how much of it may still come right now; through a relay: the one voice he gets, and when its last piece went there
    std::unique_ptr<Visit> visit;                           // only for visitors, on both sides
    f64 gone_at = 0, bye_at = 0; int byes = 0; std::string bye;                              // after leaving: repeat the goodbye for a moment, it may get lost
    // fresh: he has said something that only somebody can say who hears us today. Until then he may be an old note that came once more: some brokers repeat them, and anybody who listens there can
};

class Node {
public:
    Node(Io& io, const NetConfig& cfg, u64 install); ~Node();
    void host(const NetRoom& r); void join(const NetRoom& r, u64 before = 0);        // open_to_all: the public room with this name; before: the number of the one we were in last, in case there are several
    void join_listed(const ListedRoom& r, std::string_view password); void join_address(std::string_view address, std::string_view password);
    void visit(const NetRoom& r, std::string_view address, HaulIn* in); void want(const std::vector<HaulIn::File>& f, HaulSink* to, bool before_the_click = false); void have_it();       // come only for the newer version. address: where, when it was typed. in: what has arrived so far, it outlives this Node. have_it: tell the host that this was all
    std::shared_ptr<HaulSource> gift; std::string giving, gift_list; bool final = false;    // gift: what visitors get here, nullptr = nothing. giving: one line for the host about them. gift_list: what the host has sent us as list, not checked yet. final: the other side has said why it ends here, trying again makes no sense
    void step(); f64 wake_at(); void shut(); bool finished() const { return done; }                                   // shut: say goodbye and tidy up, step() until finished()
    void send(int peer, NetChannel ch, const void* d, size_t n, int slot = -1); void kick(int peer, std::string_view reason); void rename(int peer, std::string_view name); void tell(int players, int wave, int map = 0);           // rename: -1 = ourselves. tell: what the list should show about our room
    void talk(const void* d, size_t n); struct Voice { int player; f64 at; std::vector<u8> data; }; std::vector<Voice> voices; bool voice_on = false;       // the walkie-talkie: ours goes out, theirs wait in `voices` for whoever runs us. voice_on = false: they are ordinary messages
    NetState state = NetState::Idle; std::string status; NetOther other; NetRoom room; u64 number = 0; bool taken = false; std::vector<NetEvent> events; int switches = 0;            // number: the room's in the list, 0 = unknown. taken: failed because it is open already. switches: how often the way to somebody changed, for the tests
    NetPeerInfo info(int peer) const; std::string lan_address() const; int my_slot() const { return hosting ? 0 : peers[0].slot; } u64 peer_install(int peer) const; f64 silent_for(int peer) const;
    std::string diagnosis() const;                          // for the log and the tests: what was found out about both routers and the way in use
    int guests_now() const { int n = 0; for (const Peer& p : peers) n += p.used && p.joined && !p.gone_at; return n; } int visitors() const { int n = 0; for (const Peer& p : desk) n += p.used && !p.gone_at; return n; } const Link* desk_link() const { for (const Peer& p : desk) if (p.used) return &p.link; return nullptr; }        // for the tests, too
    void play_back(const std::string& topic, const std::vector<u8>& d) { Via v; v.broker = 0; if (topic == inbox_of(id, hosting)) { now = io.now(); on_packet(v, d.data(), d.size()); } }       // for the tests: a message that comes from the first broker once more
private:
    struct Via { int sock = -1; Addr from; int broker = -1; bool shout = false; };       // shout: came by multicast or broadcast
    struct Stun { std::string host; u16 port = 0; int ticket = -1; Addr addr; std::array<u8, 12> id{}; f64 next = 0, seen_at = -1e9; int tries = 0; Addr seen; };
    struct Held { f64 at; int sock, broker; Addr to; std::string topic; std::vector<u8> d; };          // the bad line of NetConfig::sim_*
    // ---- node_room.cpp
    void seek(); void enter(const ListedRoom& r); void choose_room(); void finding_step(); void derive(const std::string& text); std::string not_found() const;
    void opening_step(); void ask(const Via& v, u64 to); void rival(const Signal& s, const Via& v); void give_way(); void turn_away(const char* text); void on_note(const Via& v, const u8* d, size_t n); std::vector<u8> sealed(const RoomNote& n); bool say_closed(); void new_line(); void to_lookers(const std::vector<u8>& b); void soon(Broker& b, f64 delay); bool guests() const; void describe();
    // ---- node.cpp
    void begin(bool as_host); void look_around(); void receive(); void on_packet(const Via& v, const u8* d, size_t n); void on_signal(const Signal& s, const Via& v); void on_probe(const Via& v, const u8* d, size_t n); void on_data(const Via& v, const u8* d, size_t n); void on_haul(const Via& v, const u8* d, size_t n);
    void visitor(const Signal& s, const Via& v); void word(Peer& p, const std::vector<u8>& d); void haul(Peer& p); bool gives() const { return hosting && gift && !room.open_to_all && !gift->list().empty(); } bool gives_maps() const { return hosting && gift && !room.open_to_all && !gift->maps().empty(); } template <class F> void each(F f) { for (Peer& p : peers) f(p); for (Peer& p : desk) f(p); }        // each: everybody we have a connection to, players and visitors
    void brokers_step(); void stun_step(); void peer_step(Peer& p); void spray_step(Peer& p); void choose(Peer& p); void flush(Peer& p); void deliver(Peer& p); void heard(Peer& p, Message& m); void pass_on(const u8* d, size_t n, int from); void route_facts();
    Peer* by_id(u64 id); Peer* by_index(int peer); const Peer* by_index(int peer) const; Peer* place_for(const Signal& s, bool direct); bool holds(int slot, u64 but, bool sure) const; void drop(Peer& p); void once_more(const Via& v, u64 to); bool set_up(Peer& p, const Signal& s); void learn(Peer& p, const Signal& s, const Via& v); void leave(Peer& p, std::string to_us, std::string_view to_them, bool tell); void fail(std::string text); void fail_other(const std::string& host, const std::string& version, u8 flags); void halt(); void set_state(NetState s); int index_of(const Peer& p) const { return hosting ? p.slot : 0; }
    std::vector<Candidate> my_candidates(); Signal signal(Signal::Kind k, u64 to) const; Signal note_for(Signal::Kind k, u64 to, const Peer* p); void send_signal(const Signal& s, const Via& v); void spread(const Signal& s, const Peer& p, bool loud); void note(Peer& p); void refuse(const Via& v, u64 to, std::string text); std::string other_guest(const Signal& s) const;
    int add_path(Peer& p, int sock, const Addr& to, int broker); void ping(Peer& p, Path& a); void probe(Peer& p, int sock, const Addr& to, int broker, u8 kind, u32 id); void out(Peer& p, int sock, const Addr& to, int broker, const u8* d, size_t n); f64 ping_pause(const Peer& p, const Path& a) const; bool alive(const Path& a) const; bool direct(const Peer& p) const;
    std::string inbox_of(u64 who, bool host) const; u8 rank_of(const Addr& a) const; bool mine(const Addr& a) const; bool nearby(const Addr& a) const; bool same_home(const Peer& p) const; int sock_for(const Addr& a) const { return a.fam == 6 ? sock6 : sock4; } bool relay_allowed(const Peer& p) const; f64 patience(const Peer& p) const; bool online() const;

    Io& io; NetConfig cfg; u64 install = 0, id = 0; Key mark_secret{}, mark{}; f64 now = 0, began = 0; bool hosting = false, halted = true, closing = false, done = false; f64 done_by = 0;
    int sock4 = -1, sock6 = -1; HomeNet home; f64 look_at = 0; Addr main4, main6;
    Secrets secret; bool deriving = false, ready = false; f64 ready_at = 0;                  // ready: we have the keys of the room
    std::vector<Broker> brokers; std::vector<Stun> stuns; PortMapper mapper; bool mapper_started = false; Nat nat = Nat::Unknown; u16 port_last = 0; i16 port_step = 0; u32 seq = 1; u64 cand_hash = 0;
    Peer peers[PLACES], desk[DESK]; bool visiting = false; HaulIn* taking = nullptr; HaulSink* into = nullptr; std::string gave; f64 gave_at = -1e9; u64 gave_to = 0; u64 last_install[MAX_PLAYERS] = {}; f64 first_ready = 0, refuse_at = 0; bool any_internet = false; std::vector<Held> held; Rng dice; std::string last_text, why; u8 buf[2048];
    // joining
    std::unique_ptr<RoomWatch> look; bool looking = false, known = false; f64 doubt_at = 0;                    // looking: we need the list to learn the keys. known: the room was in the list a moment ago. doubt_at: since when we see a room of this name at home that does not answer us
    std::vector<Addr> typed; int typed_ticket = -1; u16 typed_port = 0; std::string typed_text; f64 hello_at = 0, broker_hello_at = 0; int hellos = 0, broker_hellos = 0;       // typed: addresses that hear our Hello directly
    // hosting
    RoomNote about; Proof closer{}; bool told = false; f64 answer_at = 0; std::array<u64, 16> answered{}; size_t answered_turn = 0; struct Looker { Addr at; f64 when; }; std::vector<Looker> lookers;       // about: our line in the list. told: the game itself counts the players. lookers: who at home has the list open, they get our goodbye
    f64 settle_at = 0, ask_at = 0; int asks = 0; struct Early { Signal s; Via v; }; std::vector<Early> early; std::vector<u64> beaten, banned, met; struct Asked { u64 from; int broker; f64 at; bool direct = false; }; std::vector<Asked> asked_back, called; struct Doubt { u64 from; Via v; f64 at; int tries; }; std::vector<Doubt> doubts;            // until settle_at we find out whether this room is open elsewhere; early: who knocked meanwhile. beaten: other hosts of this room that had to give way. met: numbers of guests who are gone; whoever comes back has a new one. called: whom we have just asked to knock once more. doubts: other hosts who may be here or may be an old note, we have asked them
};
} // namespace bf::net
