// Black Friday - the small formats spoken before two players are connected: STUN (what does my address look like from outside) and signals
// (the sealed notes with which host and joiner tell each other who and where they are). Everything parsed here may come from anybody.
#pragma once
#include "net/os.h"
namespace bf::net {
// ---- STUN, RFC 8489: one question, one answer ----
constexpr size_t STUN_REQUEST = 20;
void stun_request(const std::array<u8, 12>& id, u8 out[STUN_REQUEST]);
bool stun_looks_like(const u8* d, size_t n);
bool stun_answer(const u8* d, size_t n, const std::array<u8, 12>& id, Addr& seen);      // seen = our address as the server saw it

// ---- signals ----
enum class Nat : u8 { Unknown, Easy, Hard };                // Easy: the router shows the same outside port to everyone. Hard: a new port for every destination
struct Candidate { enum Kind : u8 { Own, Seen, Opened } kind = Own; Addr addr; };            // Own: on a network card; Seen: by a STUN server; Opened: forwarded by the router for us
constexpr size_t MAX_CANDIDATES = 12;
struct Signal {
    enum Kind : u8 { Hello = 1, Answer = 2, Refuse = 3, Ask = 4, Taken = 5, Cancel = 6, Again = 7 } kind = Hello; u32 protocol = 0; u64 from = 0, to = 0;       // Hello, Answer: a guest and the host. Ask: a new host, is this room open already? Taken: yes, here. Cancel: the guest has changed his mind. Again: the host to a guest: knock once more, with my number in it, so that I know that you are here now. These four and text keep their place in every version, so that different versions can still explain themselves
    std::string text;                                       // Refuse: why
    u32 build = 0, seq = 0, age = 0; Key mark{}; u64 install = 0; Key pub{}; std::string name; u8 slot = 0; std::string room, password; Nat nat = Nat::Unknown; u16 port_last = 0; i16 port_step = 0; std::vector<Candidate> cand; std::string version; u8 flags = 0;     // version, flags: at the very end, since 1.2 (see NOTE_* below); empty = the other copy is older than that and does not say. room, password: in an Answer, the way the host writes them; whoever can open the note knows both already, only perhaps in other letters. age: Ask and Taken: for how many ms this room has been open here. mark: the public half of the key by which a host knows this copy of the game again; install: the short number that follows from it, not sent. port_*: how the router hands out ports, for guessing the next one
};
enum : u8 { NOTE_VISIT = 1, NOTE_GIVES = 2, NOTE_TAKES = 4 };              // flags. VISIT, in a Hello: I do not want to play, I come for your newer version. GIVES: whoever gets as far as my room can get my version from me; in a note of the list only a public room says it, since 2.1. TAKES: I could get a newer one from a host (src/session/update.h). Bits that nobody knows yet are passed over
u64 mark_number(const Key& mark);
std::string version_clean(std::string_view s);              // "1.2", "1.10.3": what a version may look like (net/sign.h). Anything else that somebody writes there is empty, which means unknown
int version_order(std::string_view a, std::string_view b);  // the one of net/sign.h
std::vector<u8> signal_seal(const Key& k, const Signal& s, const std::array<u8, 12>& nonce);      // always one of a few sizes, so that length says nothing
bool signal_open(const Key& k, const u8* d, size_t n, Signal& out);
bool signal_parse(const u8* plain, size_t n, Signal& out);  // the part after decryption; public for the fuzz tests
} // namespace bf::net
