// Black Friday - a newer version of the game on its way from the host of a private room to a guest, beside a running match.
// Only bytes, numbers and time: no sockets, no files, no threads. What the pieces belong to is decided in session/update.h: a guest asks for no file before a list that was
// signed by the maker of the game (net/sign.h) has named it, with its size and its check sum. Before the player has clicked "Get it" it asks for nothing but the first pieces of a pack, its table of contents, and keeps
// them in memory: they say how much there is to travel.
//
// The guest pulls: "send me pieces 100 to 160". So the guest alone finds out how fast the line is, nothing that has arrived travels twice, a broken line costs what was in the air
// and no more, and the host has nothing to remember.
//
// Packet   0x55 | link number u32 | packet number u32 | sealed { what follows } | tag 16            the key is made of the link's key and the words "haul v1", the packet number is the nonce
//   ask    1 | how far the guest is: percent u8, 255 = the player has not said yes yet | number of this question u16 | how fast to send them: bytes a second u32 | count u8 | count times { file u8, first piece u32, how many u16 }
//   piece  2 | bit 0: a match is running here, u8 | file u8 | piece u32 | number of the question u16 | when it left: microseconds of the host's clock u32 | how long it had to wait at the host's before that, tenths of a millisecond, u16 | up to 1152 bytes of the file
//   file   its place in the signed list, counted from 0. From 16 on: the pack of a map, 16 + its number (game/map_card.h, since 1.6). 255: bytes without a meaning, which show how fast the line is before the player is asked
// Words    reliable messages over the link of a visitor (node.h); the first byte says which:
//   1 what have you got?      2 the signed list, as it lies beside the host's game      3 nothing for you, and why: a text      4 I have everything
// A visitor with the same version as the host comes for a map (since 1.6). To him word 2 brings the maps that this host can give, one line each: number, bytes, SHA-256 in hex. They need no signature: the guest
// compares what comes with the card of the map in his own signed pack (session/map_pack.h).
//
// This is for ever, like the notes in wire.h and list.h: the hosts of all later versions have to understand the guests of the first version that could do this (tests/test_net_frozen.cpp).
// New things get new numbers; what is not known is passed over.
#pragma once
#include "net/link.h"
namespace bf::net {
constexpr size_t PIECE = 1152, HAUL_HEAD = 9, PIECE_HEAD = 15, ASK_HEAD = 9, HAUL_PLAIN = PACKET_MAX - HAUL_HEAD - TAG;      // of a file in one packet | before the sealed part | before the bytes of the file, before the wishes | the most that can be sealed
constexpr u8 PK_HAUL = 0x55, HAUL_ASK = 1, HAUL_PIECE = 2, JUNK_FILE = 255; constexpr int HAUL_FILES = 16, MAP_FILE = 16; constexpr u64 HAUL_MOST = 5ull << 30;            // files in a list, the number of the first map, bytes in one of them
enum HaulWord : u8 { WORD_LIST = 1, WORD_HERE = 2, WORD_NO = 3, WORD_DONE = 4 };
constexpr f64 HAUL_PACE = 40e6, HAUL_PACE_MATCH = 12e6;     // bytes a second the host gives away at most, to all visitors together; the second while a match runs

struct HaulSource {                                         // what a host can give. Called by the network's thread, never waits
    virtual ~HaulSource() = default;
    virtual const std::string& list() const = 0;            // blackfriday.list as it is, empty = this copy of the game cannot be handed on
    virtual const std::string& maps() const { static const std::string none; return none; }                  // the packs of maps that lie here, for visitors with the same version: "1 286000000 <64 hex digits>\n" each
    virtual int read(int file, u32 piece, u8* out) = 0;     // up to PIECE bytes; 0 = not loaded yet, ask again in a moment; -1 = there is no such piece
};
struct HaulSink {                                           // where the pieces go at the guest's. Called by the network's thread, never waits
    virtual ~HaulSink() = default;
    virtual size_t room() = 0;                              // how many more pieces it can take right now
    virtual bool put(int file, u32 piece, const u8* d, size_t n) = 0;    // false: no room after all, the piece is asked for once more
};

class HaulLine {                                            // seals and opens the packets of one connection
public:
    void start(const LinkKeys& k); bool started() const { return on; }
    size_t seal(u8* packet, size_t plain);                  // the plain bytes stand at packet + HAUL_HEAD already. Returns the size of the packet, 0 = this connection has used up its numbers
    int open(const u8* d, size_t n, u8* plain);             // how many plain bytes; -1 = not genuine, or a repeat
private:
    static constexpr u32 WINDOW = 4096; Key tx{}, rx{}; u32 id_tx = 0, id_rx = 0, next = 1, top = 0; std::array<u64, WINDOW / 64> seen{}; bool on = false;
};

class HaulOut {                                             // the host's side of one visitor: what they have asked for and not got yet
public:
    bool ask(f64 now, const u8* plain, size_t n);           // false: nonsense
    size_t next(f64 now, HaulSource& from, bool match, u8* plain);       // the next piece as plain bytes, 0 = nothing to send at the moment
    f64 wake_at(f64 now) const;                             // when to call next() again
    void most(f64 bytes_per_s) { limit = bytes_per_s; }     // whatever they ask for, not faster than this
    int percent = -1; f64 asked_at = -1e9; u64 bytes = 0;   // percent: how far they are, -1 = they have not begun
private:
    struct Range { u8 file; u32 first, n; u16 question; f64 at; }; std::deque<Range> line; u32 queued = 0; f64 pace = 0, limit = HAUL_PACE, room = 0, room_at = 0, dry_at = -1; bool dry = false;
};

// The guest's side. How fast to ask is found out like this: it begins slowly and doubles the speed until less arrives than was asked for, or until the pieces travel longer than the
// fastest ones did, which means that they stand in a queue in front of some router. What arrives then is what the line carries. Of this it takes nine tenths, and six tenths while a
// match runs at the host's (`crowded`), so that more than a third of the line stays free. Every few seconds it looks whether the line has more to give, the first time at once.
// One hiccup in the first moments must not count as the end of the line, or the player reads "about 3 minutes" for what takes four seconds: a line that is full makes the pieces wait or loses them. When
// less arrives and neither of it is to be seen, or when a question of ours got lost with all the pieces it stood for, the same speed is tried once more, up to three times.
class HaulIn {
public:
    struct File { int index = 0; u64 size = 0; std::vector<std::pair<u32, u32>> here = {}; bool operator==(const File&) const = default; };          // index: the place in the signed list. here: pieces that need not travel: the first one, how many
    void measure(f64 now);                                  // how fast is this line? Half a second or so of bytes without a meaning
    void want(const std::vector<File>& f, f64 now, bool before_the_click = false);          // from now on these files, from the beginning. The same ones once more change nothing: what is here stays here
    void new_line(f64 now);                                 // another connection, or another way: what was in the air does not come any more, and the speed is found out anew
    bool take(f64 now, const u8* plain, size_t n, HaulSink* sink);       // false: nonsense
    size_t ask(f64 now, HaulSink* sink, u8* plain);         // the next question as plain bytes, 0 = nothing to ask at the moment
    f64 wake_at(f64 now) const;                             // when to call ask() again
    bool measured() const { return known; } f32 line() const { return top; }                 // bytes a second that this line carries
    f32 pace() const { return rate; } f32 speed() const { return pace_seen; }                // that we ask for just now; that really arrive, smoothed over a second
    u64 got() const { return have; } u64 total() const { return all; } int percent() const { return all ? (int)(have * 100 / all) : 0; } bool wanting() const { return !files.empty(); } bool complete() const { return wanting() && have == all; }
    bool crowded = false; f64 heard = -1e9; u32 lost_n = 0, twice_n = 0; f64 queue_most = 0;      // heard: when the last piece came. The last three are for the tests
private:
    enum : u8 { WANTED, AIR, HERE }; struct Air { u32 id; f64 at; bool done; u16 question; }; static constexpr u32 JUNK = 0xC0000000u; static constexpr f32 SLOWEST = 24000;
    u32 count_of(size_t f) const { return (u32)((files[f].size + PIECE - 1) / PIECE); } size_t size_of(size_t f, u32 piece) const { return (size_t)std::min<u64>(PIECE, files[f].size - (u64)piece * PIECE); }
    f32 share() const { return crowded ? .6f : .92f; } bool more() const { return junk || !again.empty() || next < pieces; }
    void begin(f64 now, f32 first_rate); void turn(f64 now); void steer(f64 now); void settle(u32 serial); void lose(Air& a); void sweep(f64 now); void silence(f64 now);
    f64 turn_len() const { return lap + (starting ? .030 : .060) + 4 * jit; }
    std::vector<File> files; std::vector<u32> first; std::vector<u8> mark; std::vector<u32> asked; u32 pieces = 0, next = 0; std::deque<u32> again; u64 have = 0, all = 0;        // every piece of all files has one number, counted through; asked: the serial number it had when it was asked for last, 0 = never
    bool junk = false, known = false, looking = false; u32 junk_next = 0, junk_from = 0; f64 junk_until = 0;
    std::deque<Air> air; u32 air_from = 1; int flying = 0; u32 newest = 0; std::deque<std::pair<u32, f64>> trail; f64 patience = .010;       // air: everything asked for, oldest first; its first one has the serial number air_from. trail: the newest serial number that was here at that time. patience: pieces overtake each other by this much
    struct Question { u16 number = 0; f64 at = -1; u32 came = 0; }; std::array<Question, 1024> questions; u16 question = 0;
    f64 lap = .1, laps[2] = {1e9, 1e9}; f64 lap_turn = 0; u32 stamp_ref = 0; bool have_ref = false; f64 base[2] = {1e9, 1e9}, base_turn = 0;          // the shortest way there and back, and the shortest way here, of the last ten to twenty seconds
    f32 rate = 0, top = 0; bool starting = true; int probing = 0, weak = 0, blinds = 0; bool blind = false; f64 turn_at = 0, hold = 0, probe_at = 0, probe_gap = 1.5, said_at = 0;
    std::vector<f64> t_at; int t_lost = 0; f64 t_low = 1e9, t_late = 0;             // this turn, of the pieces that were asked for in it: when each one came, how many got lost, the lowest and the smoothed lateness (against the shortest way)
    f64 jit = 0, late_was = -1; int jit_n = 0;                             // how much the way of one piece differs from that of the piece before it, on average: with Wi-Fi some milliseconds
    f32 pace_seen = 0; u64 s_bytes = 0; f64 s_at = 0, nudged = -1e9; int silent = 0;         // nudged: when everything was asked for once more because nothing came
};
} // namespace bf::net
