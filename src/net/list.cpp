#include "net/list.h"
#include "net/link.h"
#include "net/wire.h"
namespace bf::net {
constexpr size_t PLAIN = 200;                               // room for the longest names; every note has this size, whatever is in it
// ================================================================ notes ================================================================
static u64 number_of(const void* d, size_t n) { Sha256 h; h.add("room id v1", 10); h.add(d, n); const Key k = h.done(); u64 v; std::memcpy(&v, k.data(), 8); return v | 1; }
static void put_fixed(ByteWriter& w, const RoomNote& n) { w.u32_(n.protocol); w.u32_(n.build); w.u8_(n.locked ? 1 : 0); w.u64_(n.bits); w.bytes(n.proof.data(), n.proof.size()); w.str(n.name); w.str(n.host); }
Proof proof_of(const Proof& secret) { Sha256 h; h.add("room closer v1", 14); h.add(secret.data(), secret.size()); const Key k = h.done(); Proof p; std::memcpy(p.data(), k.data(), p.size()); return p; }
u64 room_id(const RoomNote& n) { ByteWriter w; put_fixed(w, n); return number_of(w.buf.data(), w.buf.size()); }
std::string list_topic() { return list_secrets().topic + "/l"; }
std::string question_topic() { return list_secrets().topic + "/q"; }
std::vector<u8> note_seal(const RoomNote& n, const std::array<u8, 12>& nonce) {
    ByteWriter w; w.u8_(n.kind); w.u64_(n.id); w.u64_(n.token);
    if (n.kind == RoomNote::Closed) w.bytes(n.proof.data(), n.proof.size());
    if (n.kind == RoomNote::Open) { put_fixed(w, n); w.u8_((u8)n.players); w.u8_((u8)n.places); w.u16_((u16)n.wave); w.str(version_clean(n.version)); w.u8_(n.flags); w.u8_(n.map); }
    BF_ASSERT(w.buf.size() <= PLAIN); w.buf.resize(PLAIN);
    std::vector<u8> out(13 + PLAIN + TAG); out[0] = PK_LIST; std::memcpy(&out[1], nonce.data(), 12); aead_seal(list_secrets().signal, nonce.data(), out.data(), 1, w.buf.data(), PLAIN, &out[13]); return out;
}
bool note_open(const u8* d, size_t n, RoomNote& out) {
    if (n < 13 + TAG || n > NOTE_MAX || d[0] != PK_LIST) return false;
    u8 plain[NOTE_MAX]; return aead_open(list_secrets().signal, d + 1, d, 1, d + 13, n - 13, plain) && note_parse(plain, n - 13 - TAG, out);
}
bool note_parse(const u8* d, size_t n, RoomNote& out) {     // this layout is for ever: other versions of the game are to be recognised, too. New things go to the end
    ByteReader r(d, n); RoomNote o; const u8 kind = r.u8_(); if (kind < 1 || kind > 3) return false;
    o.kind = (RoomNote::Kind)kind; o.id = r.u64_(); o.token = r.u64_();
    if (kind == RoomNote::Closed) r.bytes(o.proof.data(), o.proof.size());
    if (kind == RoomNote::Open) {
        const size_t from = r.at; o.protocol = r.u32_(); o.build = r.u32_(); o.locked = r.u8_() & 1; o.bits = r.u64_(); r.bytes(o.proof.data(), o.proof.size()); const std::string name = r.str(), host = r.str();
        if (!r.ok || o.id != number_of(d + from, r.at - from)) return false;
        o.name = room_name(name); o.host = clean_name(host); if (o.host.empty()) o.host = "Player"; if (room_fold(o.name).empty()) return false;
        o.players = r.u8_(); o.places = std::clamp<int>(r.u8_(), 1, 99); o.players = std::clamp(o.players, 1, o.places); o.wave = std::min<int>(r.u16_(), 9999);
        if (!r.ok) return false;
        if (r.left()) { o.version = version_clean(r.str()); if (r.ok && r.left()) o.flags = r.u8_(); if (r.ok && r.left()) o.map = r.u8_(); r.ok = true; }            // version and flags: since 1.2, the map: since 1.6. Older notes have zeros here
    }
    if (!r.ok) return false;
    out = std::move(o); return true;
}
bool other_version(const RoomNote& n, u32 build) { return n.protocol != NET_PROTOCOL || (n.build && build && n.build != build); }

// ================================================================ the list ================================================================
RoomWatch::RoomWatch(Io& i, const NetConfig& cfg, bool internet) : io(i), topic(list_topic()) {
    home.open(io); sock4 = io.udp_open(4, 0, false); sock6 = io.udp_open(6, 0, false); if (internet) brokers = broker_list(cfg); now = began = io.now(); look_at = now + 4;
}
RoomWatch::~RoomWatch() { for (Broker& b : brokers) b.m.close(io); home.close(io); for (int s : {sock4, sock6}) if (s >= 0) io.close(s); }
void RoomWatch::ask_at(const Addr& a) { if (there.size() < 4) there.push_back(a); }
std::vector<u8> RoomWatch::question(bool to_there) {
    Question& q = asked[turn++ % asked.size()]; do io.random(&q.token, 8); while (!q.token); q.at = now; q.there = to_there;
    RoomNote n; n.kind = RoomNote::Ask; n.token = q.token; std::array<u8, 12> nonce; io.random(nonce.data(), 12); return note_seal(n, nonce);
}
void RoomWatch::step() {
    now = io.now(); if (now >= look_at) { look_at = now + 4; home.look(io); }
    if (now >= home_at) { static constexpr f64 gaps[] = {.25, .5, 1}; home_at = now + (home_asks < 3 ? gaps[home_asks] : 2.5); home_asks++; home.shout(io, sock4, question(false), true); }
    if (now >= there_at && !there.empty()) { there_at = now + (now - began < 3 ? .3 : 1); const auto q = question(true); for (const Addr& a : there) if (const int s = a.fam == 6 ? sock6 : sock4; s >= 0) io.udp_send(s, a, q.data(), q.size()); }
    for (Broker& b : brokers) {
        if (b.step(io, now, topic) > 0) { if (reached <= 0) reached = now; b.tell_at = now; b.told = 0; }
        if (b.ready && now >= b.tell_at) { const auto q = question(false); b.m.publish(io, question_topic(), q.data(), q.size()); b.tell_at = ++b.told < 2 ? now + 4 : 1e30; }       // twice, one may get lost. From then on the hosts speak by themselves
        std::vector<std::vector<u8>> in; in.swap(b.m.inbox); for (const auto& d : in) hear(d.data(), d.size(), nullptr);
    }
    brokers_wake(brokers, now);
    for (ListedRoom& r : rooms) {                           // from the last time the screen was open. Whoever is still there has answered our first questions by now
        if (r.home && r.seen_home < began && now - began > 2.5) r.seen_home = -1e9;
        if (r.seen_net < began && reached > 0 && now - reached > 6) r.seen_net = -1e9;
    }
    list_age(rooms, now);
}
f64 RoomWatch::wake_at() const { f64 t = std::min(now + .25, home_at); if (!there.empty()) t = std::min(t, there_at); for (const Broker& b : brokers) if (!b.ready) t = std::min(t, now + .05); return std::max(t, now + .001); }
void RoomWatch::read() { u8 b[2048]; int s; Addr from; now = io.now(); for (int k = 0; k < 500; k++) { const int n = io.udp_recv(s, from, b, sizeof b); if (n < 0) return; take(s, from, b, (size_t)n); } }
bool RoomWatch::take(int s, const Addr& from, const u8* d, size_t n) { if (s < 0 || (s != sock4 && s != sock6 && s != home.ear)) return false; hear(d, n, &from); return true; }
std::string RoomWatch::text() const {
    if (!brokers.empty()) { if (reached > 0 ? now - reached < 1.2 : now - began < 6) return "Looking for open rooms..."; if (!(reached > 0)) return "The list on the internet does not answer. Only rooms in your home network are shown."; }
    return now - left_out < LIST_FORGET ? "There are more rooms than this list shows. Type the name of yours to find it." : "";
}
static std::string kind_of(const std::string& name) { std::string r; for (char c : room_fold(name)) if ((u8)c >= 128 || (c >= 'a' && c <= 'z')) r += c; return r; }       // "Buy 1", "buy-2" and "BUY 3!" are one and the same sender
void RoomWatch::hear(const u8* d, size_t n, const Addr* from) {
    RoomNote o; if (!note_open(d, n, o)) { noise++; return; }
    if (o.kind == RoomNote::Ask) return;                    // somebody else is looking, or our own question comes back
    if (o.kind == RoomNote::Open && !only.empty() && room_fold(o.name) != only) return;
    if (o.kind == RoomNote::Open && o.locked && !from) { noise++; return; }                 // a room with a password is nobody's business on the internet: such a note could only be bait for passwords
    auto r = std::find_if(rooms.begin(), rooms.end(), [&](const ListedRoom& x) { return x.note.id == o.id; });
    if (o.kind == RoomNote::Closed) {
        if (r == rooms.end() || r->note.proof != proof_of(o.proof)) { noise++; return; }
        rooms.erase(r); if (closed.size() >= 256) closed.erase(closed.begin()); closed.push_back(o.id); return;
    }
    if (std::find(closed.begin(), closed.end(), o.id) != closed.end()) return;               // an old note that comes late, or again
    if (r == rooms.end()) {
        ListedRoom x; x.host_kind = kind_of(o.host); x.name_kind = kind_of(o.name); size_t same_host = 0, same_name = 0;
        for (const ListedRoom& y : rooms) if (from) same_host += y.home && addr_same_ip(y.at, *from); else if (!y.home) { same_host += y.host_kind == x.host_kind; same_name += y.name_kind == x.name_kind; }
        if (only.empty() && (same_host >= LIST_SAME || same_name >= LIST_SAME)) { noise++; left_out = now; return; }
        if (rooms.size() >= LIST_MAX) { left_out = now; auto far = rooms.end(); if (from) for (auto y = rooms.begin(); y != rooms.end(); ++y) if (!y->home && (far == rooms.end() || y->seen_net < far->seen_net)) far = y; if (far == rooms.end()) { noise++; return; } rooms.erase(far); }      // the own home comes first
        rooms.push_back(std::move(x)); r = rooms.end() - 1;
    }
    r->note = o; if (!from) { r->seen_net = now; return; }
    r->seen_home = now;
    if (!r->home || is_there(*from) || !is_there(r->at)) r->at = *from;
    r->home = true; if (!o.token || o.token == r->token) return;
    for (const Question& q : asked) if (q.token == o.token) { const f32 ms = (f32)((now - q.at) * 1000); r->ping_ms = r->ping_ms < 0 ? ms : r->ping_ms + (ms - r->ping_ms) * .3f; r->token = o.token; r->asked = r->asked || q.there; }
}
void list_age(std::vector<ListedRoom>& rooms, f64 now) {
    for (ListedRoom& r : rooms) if (r.home && now - r.seen_home > HOME_FORGET) { r.home = r.asked = false; r.at = {}; r.ping_ms = -1; }
    std::erase_if(rooms, [&](const ListedRoom& r) { return !r.home && now - r.seen_net > LIST_FORGET; });
}
std::vector<NetRoomInfo> list_for_screen(const std::vector<ListedRoom>& rooms, u32 build, std::string_view version) {
    struct Line { NetRoomInfo i; std::string key; }; std::vector<Line> l; l.reserve(rooms.size());
    for (const ListedRoom& r : rooms) { NetRoomInfo i; const RoomNote& n = r.note; i.id = n.id; i.name = n.name; i.host = n.host; i.players = n.players; i.places = n.places; i.wave = n.wave; i.map = n.map; i.locked = n.locked; i.home = r.home; i.full = n.players >= n.places; i.other_version = other_version(n, build); if (i.other_version && !version.empty() && !n.version.empty()) { i.version = n.version; const int o = version_order(n.version, version); i.newer = o > 0; i.older = o < 0; } i.ping_ms = r.ping_ms; l.push_back({std::move(i), room_fold(n.name)}); }
    std::sort(l.begin(), l.end(), [](const Line& a, const Line& b) { const bool fa = !a.i.full && !a.i.other_version, fb = !b.i.full && !b.i.other_version; return a.i.home != b.i.home ? a.i.home : fa != fb ? fa : a.key != b.key ? a.key < b.key : a.i.id < b.i.id; });
    std::vector<NetRoomInfo> out; for (Line& x : l) out.push_back(std::move(x.i));
    return out;
}
} // namespace bf::net
