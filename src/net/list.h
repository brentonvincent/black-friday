// Black Friday - the list of open rooms. Hosts tell about their room in short notes, the Join screen collects them.
// The key of these notes is in every copy of the game: the seal only keeps them out of sight of everybody who has not got it. So a note proves nothing, may
// come from anybody, and is treated like that: it can put a line into the list and nothing more. Connecting happens after a click, never because of a note.
#pragma once
#include "net/mqtt.h"
namespace bf::net {
constexpr size_t LIST_MAX = 64, LIST_SAME = 3, NOTE_MAX = 400;             // rooms in the list; of them from one sender; bytes of a note
constexpr f64 LIST_FORGET = 40, HOME_FORGET = 15;           // seconds without a word until a room leaves the list: through a broker, where hosts speak every 13 to 17 s, and at home, where they answer every question (one in 2.5 s)
using Proof = std::array<u8, 16>;

struct RoomNote {
    enum Kind : u8 { Open = 1, Closed = 2, Ask = 3 } kind = Open;                         // a room is open; it closes; somebody looks: who is there?
    u64 id = 0, token = 0;                                  // token: Ask: any number; Open: the number of the question it answers, 0 = nobody asked
    u32 protocol = 0, build = 0; bool locked = false; u64 bits = 0; Proof proof{}; std::string name, host;       // these do not change while the room is open, and the id is made of them: nobody can give a room of somebody else another name or other keys. bits: the keys of a public room follow from them, 0 when locked
    int players = 1, places = MAX_PLAYERS, wave = 0; std::string version; u8 flags = 0, map = 0;          // version: of the host's game, for the screen only, "" = older than 1.2. flags: NOTE_GIVES (wire.h). map: number of the map (MapCard::number), since 1.6; 0 = the store, and what everybody before 1.6 plays. None of them is in the id
};
// proof: the host draws 16 secret bytes, every note carries their check sum, and only the last one ("it closes") the bytes themselves: nobody else can take a room off the list.
Proof proof_of(const Proof& secret);
u64 room_id(const RoomNote& n);
bool other_version(const RoomNote& n, u32 build);           // build: ours, 0 = not known
std::vector<u8> note_seal(const RoomNote& n, const std::array<u8, 12>& nonce);           // always the same size
bool note_open(const u8* d, size_t n, RoomNote& out);
bool note_parse(const u8* plain, size_t n, RoomNote& out);  // the part after decryption; public for the fuzz tests. Whatever comes out is harmless to show
std::string list_topic(); std::string question_topic();     // at the brokers: hosts speak on the first and listen to the second, whoever looks does it the other way round

struct ListedRoom { RoomNote note; f64 seen_net = -1e9, seen_home = -1e9; bool home = false, asked = false; Addr at; f32 ping_ms = -1; u64 token = 0; std::string host_kind, name_kind; };      // home: it answered in the home network, from `at`; asked: from an address of ask_at(). *_kind: what tells one sender from another
class RoomWatch {                                           // everything behind the Join screen's list. Only listens and asks; never answers and never connects to anybody but the brokers
public:
    RoomWatch(Io& io, const NetConfig& cfg, bool internet); ~RoomWatch();                 // internet: also ask and listen at the brokers
    void ask_at(const Addr& a);                             // a typed address: ask there, too
    void step(); f64 wake_at() const;
    void read();                                            // takes in what has arrived, when nobody else reads from this Io
    bool take(int sock, const Addr& from, const u8* d, size_t n);                         // a datagram for one of our sockets; false: it is not ours
    void hear(const u8* d, size_t n, const Addr* from);     // a note; from: where in the home network, null = through a broker
    std::string text() const;                               // for the screen: why the list may still miss something. Empty = it is complete
    std::vector<ListedRoom> rooms; f64 reached = 0; u64 noise = 0; f64 left_out = -1e9; std::string only;      // reached: since when a broker answers, 0 = none yet; noise: notes that were ignored; left_out: when a room was last kept off because of too many like it, or too many at all; only: a room_fold()ed name, for somebody who joins by name: no crowd of other rooms can push this one out
private:
    struct Question { u64 token = 0; f64 at = 0; bool there = false; };                   // there: it went to a typed address
    std::vector<u8> question(bool to_there); bool is_there(const Addr& a) const { return std::find(there.begin(), there.end(), a) != there.end(); }
    Io& io; HomeNet home; int sock4 = -1, sock6 = -1; std::vector<Broker> brokers; std::string topic; f64 now = 0, began = 0, look_at = 0, home_at = 0, there_at = 0; int home_asks = 0; std::vector<Addr> there; std::array<Question, 32> asked{}; size_t turn = 0; std::vector<u64> closed;
};
void list_age(std::vector<ListedRoom>& rooms, f64 now);     // forgets the rooms that have been silent for too long
std::vector<NetRoomInfo> list_for_screen(const std::vector<ListedRoom>& rooms, u32 build, std::string_view version = {});          // sorted as net_rooms() promises
} // namespace bf::net
