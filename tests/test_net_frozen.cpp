// What has to stay readable for ever. The versions 1.1 and 1.2 are with the players and cannot be changed any more. A newer version reaches a player with 1.2 only if the two still understand each other
// up to the moment when all files are across: names and passwords lead to the same keys, the notes, the list of rooms, the packets of a connection, the pieces of a file, the signed list.
// Two kinds of proof. What the old versions really said (tests/net/frozen_1_2.h) is read by the code of today. And what the code of today says is read by `old`, a reader written down on the day 1.2 went out.
// When something in here fails, the code of today is wrong, not this file: src/net/README.md, "What must never change". New things go to the end of a note, or get new numbers that are only sent to somebody who knows them.
#define LIST_MAX LIST_BYTES                                 // net/sign.h and net/list.h both have a constant of this name
#include "net/sign.h"
#undef LIST_MAX
#include "net/frozen_1_2.h"
#include "net/simnet.h"
#include <cstdio>
#include <fstream>
#include <sstream>
using namespace simnet;
namespace {
using Bytes = std::vector<u8>;
Bytes raw(std::string_view h) { Bytes b(h.size() / 2); auto v = [](char c) { return c <= '9' ? c - '0' : c - 'a' + 10; }; for (size_t i = 0; i < b.size(); i++) b[i] = (u8)(v(h[2 * i]) << 4 | v(h[2 * i + 1])); return b; }
Key key(std::string_view h) { const Bytes b = raw(h); Key k; BF_ASSERT(b.size() == 32); std::copy(b.begin(), b.end(), k.begin()); return k; }
std::string text(const void* d, size_t n) { std::string s; for (size_t i = 0; i < n; i++) s += strf("%02x", ((const u8*)d)[i]); return s; }
Key fill(int a, int b) { Key k; for (size_t i = 0; i < 32; i++) k[i] = (u8)(a + b * (int)i); return k; }

// ================================================================ 1.2 as the players have it. Nothing in here is ever changed ================================================================
namespace old {
struct Reader { const u8* p; size_t n, at = 0; bool ok = true; u64 num(int bytes) { u64 v = 0; if (at + (size_t)bytes > n) { ok = false; at = n; return 0; } for (int i = 0; i < bytes; i++) v |= (u64)p[at + (size_t)i] << (8 * i); at += (size_t)bytes; return v; } std::string str() { const size_t c = num(1); if (!ok || at + c > n) { ok = false; at = n; return {}; } std::string s((const char*)p + at, c); at += c; return s; } };
bool open(const Key& k, const Bytes& d, size_t open_part, Bytes& plain) { if (d.size() < open_part + 12 + 16) return false; plain.resize(d.size() - open_part - 12 - 16); return aead_open(k, &d[open_part], d.data(), open_part, &d[open_part + 12], plain.size() + 16, plain.data()); }
bool a_version(const std::string& v) { int parts = 1, digits = 0; if (v.empty() || v.size() > 19) return false; for (char c : v) { if (c == '.') { if (!digits) return false; parts++; digits = 0; } else if (c < '0' || c > '9' || ++digits > 4) return false; } return digits && parts >= 2 && parts <= 4; }
// ---- the notes: 0x53 | nonce 12 | sealed, the first byte goes into the seal
struct Note { int kind = 0; u32 protocol = 0; u64 from = 0, to = 0; std::string text; u32 build = 0, seq = 0, age = 0; Key mark{}, pub{}; std::string name; int slot = 0, nat = 0, port_last = 0, port_step = 0, ways = 0; std::string room, password, version; int flags = 0; };
bool note(const Key& k, const Bytes& d, Note& o) {
    o = {}; Bytes b; if (d.size() > 1024 || d.empty() || d[0] != 0x53 || !open(k, d, 1, b)) return false;
    Reader r{b.data(), b.size()}; o.kind = (int)r.num(1); if (o.kind < 1 || o.kind > 7) return false;
    o.protocol = (u32)r.num(4); o.from = r.num(8); o.to = r.num(8); o.text = r.str(); if (!r.ok) return false;
    if (o.protocol != 4) return true;                       // "The two copies of the game are different versions": the end of the way for 1.2, the new version has to be carried over by hand
    o.build = (u32)r.num(4); o.seq = (u32)r.num(4); o.age = (u32)r.num(4); for (u8& c : o.mark) c = (u8)r.num(1); for (u8& c : o.pub) c = (u8)r.num(1); o.name = r.str(); o.slot = (int)r.num(1); o.nat = (int)r.num(1); o.port_last = (int)r.num(2); o.port_step = (i16)r.num(2);
    const int ways = (int)r.num(1); if (!r.ok || ways > 12) return false;
    for (int i = 0; i < ways; i++) { if (r.num(1) > 2) return false; const u64 fam = r.num(1); if (fam != 4 && fam != 6) return false; for (int j = 0; j < (fam == 4 ? 4 : 16); j++) r.num(1); r.num(2); if (!r.ok) return false; o.ways++; }
    o.room = r.str(); o.password = r.str(); if (!r.ok) return false;
    if (r.at < r.n) { o.version = r.str(); if (!a_version(o.version)) o.version.clear(); if (r.ok && r.at < r.n) o.flags = (int)r.num(1); }
    return true;
}
// ---- the list of rooms: 0x54 | nonce 12 | sealed
struct Room { int kind = 0; u64 id = 0, token = 0; u32 protocol = 0, build = 0; bool locked = false; u64 bits = 0; std::string name, host; int players = 0, places = 0, wave = 0; std::string version; };
bool room(const Bytes& d, Room& o) {
    o = {}; Bytes b; if (d.size() > 400 || d.empty() || d[0] != 0x54 || !open(key(frozen::LIST_KEY), d, 1, b)) return false;
    Reader r{b.data(), b.size()}; o.kind = (int)r.num(1); if (o.kind < 1 || o.kind > 3) return false;
    o.id = r.num(8); o.token = r.num(8); if (o.kind == 2) { r.num(8); r.num(8); }
    if (o.kind != 1) return r.ok;
    const size_t from = r.at; o.protocol = (u32)r.num(4); o.build = (u32)r.num(4); o.locked = r.num(1) & 1; o.bits = r.num(8); r.num(8); r.num(8); o.name = r.str(); o.host = r.str(); if (!r.ok) return false;
    Sha256 h; h.add("room id v1", 10); h.add(&b[from], r.at - from); const Key sum = h.done(); u64 id; std::memcpy(&id, sum.data(), 8); if (o.id != (id | 1)) return false;                // a note whose number does not fit is thrown away
    o.players = (int)r.num(1); o.places = (int)r.num(1); o.wave = (int)r.num(2); if (!r.ok) return false;
    if (r.at < r.n) o.version = r.str();
    return true;
}
// ---- a connection: 0x51 | link u32 | number u32 | sealed { newest u32, bits u64, delay u8, frames } with the number as nonce
struct Frame { int kind; u32 seq = 0; int part = 0, parts = 0; Bytes data; };
bool packet(const Key& k, u32 link, const Bytes& d, std::vector<Frame>& o) {                                    // false: 1.2 would not understand it. A kind of frame that it does not know breaks its connection
    o.clear(); if (d.size() < 9 + 16 + 13 || d.size() > 1200 || d[0] != 0x51) return false;
    Reader h{d.data() + 1, 8}; if (h.num(4) != link) return false; const u32 number = (u32)h.num(4); u8 nonce[12] = {}; std::memcpy(nonce + 4, &number, 4);
    Bytes b(d.size() - 9 - 16); if (!aead_open(k, nonce, d.data(), 9, &d[9], d.size() - 9, b.data())) return false;
    Reader r{b.data(), b.size()}; r.num(4); r.num(8); r.num(1); auto take = [&](Frame& f, size_t n) { if (r.at + n > r.n) { r.ok = false; return; } f.data.assign(r.p + r.at, r.p + r.at + n); r.at += n; };
    while (r.ok && r.at < r.n) {
        Frame f{(int)r.num(1), 0, 0, 0, {}}; if (f.kind >= 0x10 && f.kind <= 0x13) { f.seq = (u32)r.num(4); take(f, r.num(2)); } else if (f.kind == 0x20) take(f, r.num(2)); else if (f.kind == 0x21) { f.seq = (u32)r.num(2); f.part = (int)r.num(1); f.parts = (int)r.num(1); take(f, r.num(2)); }
        else if (f.kind == 0x30) { const std::string s = r.str(); f.data.assign(s.begin(), s.end()); } else if (f.kind != 0x40) return false;
        o.push_back(std::move(f));
    }
    return r.ok;
}
bool probe(const Key& k, u32 link, const Bytes& d) { if (d.size() != 49 || d[0] != 0x52) return false; Reader h{d.data() + 1, 4}; Bytes b; return h.num(4) == link && open(k, d, 5, b) && (b[0] == 1 || b[0] == 2); }           // 1: does this way work? 2: yes. The number of the question stands behind it
// ---- the pieces of files: 0x55 | link u32 | number u32 | sealed, with a key of its own
struct Piece { int kind = 0; bool match = false; int file = 0; u32 piece = 0; int question = 0; Bytes data; int percent = 0; u32 speed = 0; struct Wish { int file; u32 first; int n; }; std::vector<Wish> wishes; };
bool haul(const Key& link_key, u32 link, const Bytes& d, Piece& o) {
    o = {}; if (d.size() < 9 + 16 + 1 || d.size() > 1200 || d[0] != 0x55) return false;
    Key k{}; hkdf_expand(hkdf_extract("haul", 4, link_key.data(), 32), "haul v1", k.data(), 32); Reader h{d.data() + 1, 8}; if (h.num(4) != link) return false; const u32 number = (u32)h.num(4); u8 nonce[12] = {}; std::memcpy(nonce + 4, &number, 4);
    Bytes b(d.size() - 9 - 16); if (!aead_open(k, nonce, d.data(), 9, &d[9], d.size() - 9, b.data())) return false;
    Reader r{b.data(), b.size()}; o.kind = (int)r.num(1);
    if (o.kind == 1) { o.percent = (int)r.num(1); o.question = (int)r.num(2); o.speed = (u32)r.num(4); const int n = (int)r.num(1); for (int i = 0; i < n; i++) { Piece::Wish w{(int)r.num(1), (u32)r.num(4), (int)r.num(2)}; o.wishes.push_back(w); } return r.ok; }
    if (o.kind == 2) { o.match = r.num(1) & 1; o.file = (int)r.num(1); o.piece = (u32)r.num(4); o.question = (int)r.num(2); r.num(4); r.num(2); if (!r.ok || r.at >= r.n) return false; o.data.assign(b.begin() + (std::ptrdiff_t)r.at, b.end()); return o.data.size() <= 1152; }
    return true;                                            // passed over
}
// ---- the signed list
constexpr const char* NAMES[] = {"blackfriday", "blackfriday.pak", "blackfriday_update.pak", "play.sh", "blackfriday.png", "blackfriday.desktop", "README.txt", "LICENSES.txt"};
bool list(const std::string& t, const Key& maker, std::string& version) {
    const size_t e = t.rfind("signed "); if (t.size() > 2048 || e == t.npos || t.size() - e != 7 + 128 + 1 || t.back() != '\n' || !ed25519_ok(raw(std::string_view(t).substr(e + 7, 128)).data(), t.data(), e, maker.data())) return false;
    std::set<std::string> seen; std::string_view r(t.data(), e); auto line = [&] { const size_t n = r.find('\n'); const std::string l(r.substr(0, n)); r.remove_prefix(n + 1); return l; }; if (line() != "Black Friday files 1") return false;
    version = line(); if (!version.starts_with("version ") || !a_version(version.substr(8))) return false; version = version.substr(8); u64 all = 0;
    while (!r.empty()) { const std::string l = line(); char name[64] = {}, sum[80] = {}; unsigned long long size = 0; int end = 0; if (std::sscanf(l.c_str(), "file %60s %llu %70s%n", name, &size, sum, &end) != 3 || (size_t)end != l.size() || std::strlen(sum) != 64 || !size || std::find_if(std::begin(NAMES), std::end(NAMES), [&](const char* x) { return !std::strcmp(x, name); }) == std::end(NAMES) || !seen.insert(name).second) return false; all += size; }
    return seen.count("blackfriday") && seen.count("blackfriday.pak") && seen.count("play.sh") && all <= 4ull << 30;
}
} // namespace old

// ================================================================ the same words lead to the same place ================================================================
static_assert(NET_PROTOCOL == 4, "1.1 and 1.2 say 4. With another number they only read 'different versions', and nobody gets a newer version from a friend any more");
static_assert(HOST_PORT == 27500 && PK_DATA == 0x51 && PK_PROBE == 0x52 && PK_SIGNAL == 0x53 && PK_LIST == 0x54 && PK_HAUL == 0x55 && TAG == 16 && PACKET_MAX == 1200 && PIECE == 1152 && HAUL_ASK == 1 && HAUL_PIECE == 2 && JUNK_FILE == 255);
static_assert(WORD_LIST == 1 && WORD_HERE == 2 && WORD_NO == 3 && WORD_DONE == 4 && NOTE_VISIT == 1 && NOTE_GIVES == 2 && NOTE_TAKES == 4 && MAX_CANDIDATES == 12);
static_assert(Signal::Hello == 1 && Signal::Answer == 2 && Signal::Refuse == 3 && Signal::Ask == 4 && Signal::Taken == 5 && Signal::Cancel == 6 && Signal::Again == 7 && RoomNote::Open == 1 && RoomNote::Closed == 2 && RoomNote::Ask == 3);
void keys() {
    Secrets s; for (const char* name : {"Sam's store", "SAMS-STORE", " sams  store "}) { BF_ASSERT(secrets_from_text(room_key_text(name, "Mop Bucket 27"), s) && s.topic == frozen::TOPIC && s.signal == key(frozen::SIGNAL) && s.psk == key(frozen::PSK)); }
    BF_ASSERT(secrets_from_text(room_key_text(0x123456789Aull), s) && s.topic == frozen::PUBLIC_TOPIC && s.signal == key(frozen::PUBLIC_SIGNAL) && s.psk == key(frozen::PUBLIC_PSK));
    BF_ASSERT(list_topic() == frozen::LIST_TOPIC && question_topic() == frozen::QUESTION_TOPIC && list_secrets().signal == key(frozen::LIST_KEY)); puts("  names and passwords lead to the same meeting place and the same keys as in 1.2");
}

// ================================================================ what they said, read today ================================================================
void notes() {
    const Key k = key(frozen::SIGNAL); int n = 0; auto read = [&](const char* h) { Signal s; const Bytes d = raw(h); BF_ASSERT(signal_open(k, d.data(), d.size(), s) && s.protocol == 4 && s.from); n++; return s; };
    auto is = [](const Signal& s, Signal::Kind kind, u32 build, const char* version, int flags, const char* name) { if (s.kind != kind || s.build != build || s.version != version || s.flags != flags || s.name != name) printf("  kind %d build %08x version '%s' flags %d name '%s'\n", s.kind, s.build, s.version.c_str(), s.flags, s.name.c_str()); return s.kind == kind && s.build == build && s.version == version && s.flags == flags && s.name == name; };
    constexpr u32 B11 = 0xec0863b1, B12 = 0xdb74d900; constexpr const char* DIFFERENT = "The two copies of the game are different versions. Give both players the same one.";
    BF_ASSERT(is(read(frozen::ASK_1_1), Signal::Ask, B11, "", 0, "") && is(read(frozen::ASK_1_2), Signal::Ask, B12, "1.2", NOTE_GIVES | NOTE_TAKES, ""));
    for (bool newer : {false, true}) { const Signal s = read(newer ? frozen::HELLO_1_2 : frozen::HELLO_1_1); BF_ASSERT(is(s, Signal::Hello, newer ? B12 : B11, newer ? "1.2" : "", 0, "Alex") && s.seq == 1 && s.cand.size() == 1 && s.install && s.pub != Key{} && s.nat == Nat::Easy); }
    for (bool newer : {false, true}) { const Signal s = read(newer ? frozen::ANSWER_1_2 : frozen::ANSWER_1_1); BF_ASSERT(is(s, Signal::Answer, newer ? B12 : B11, newer ? "1.2" : "", newer ? NOTE_GIVES | NOTE_TAKES : 0, "Sam") && s.slot == 1 && s.room == "Sam's store" && s.password == "mop-bucket-27" && s.to && s.cand.size() == 1); }
    Signal s = read(frozen::REFUSE_1_1); BF_ASSERT(is(s, Signal::Refuse, B11, "", 0, "") && s.text == DIFFERENT); s = read(frozen::REFUSE_1_2); BF_ASSERT(is(s, Signal::Refuse, B12, "1.2", NOTE_GIVES | NOTE_TAKES, "Sam") && s.text == DIFFERENT);
    s = read(frozen::VISIT_1_2); BF_ASSERT(is(s, Signal::Hello, B12, "1.2", NOTE_VISIT, "Alex") && s.pub != Key{} && s.mark != Key{});
    auto room = [&](const char* h) { RoomNote r; const Bytes d = raw(h); BF_ASSERT(note_open(d.data(), d.size(), r)); n++; return r; };
    for (bool newer : {false, true}) {
        const RoomNote home = room(newer ? frozen::HOME_1_2 : frozen::HOME_1_1), open = room(newer ? frozen::OPEN_1_2 : frozen::OPEN_1_1), closed = room(newer ? frozen::CLOSED_1_2 : frozen::CLOSED_1_1);
        for (const RoomNote* r : {&home, &open}) BF_ASSERT(r->kind == RoomNote::Open && r->protocol == 4 && r->build == (newer ? B12 : B11) && r->name == "Sam's store" && r->host == "Sam" && r->players == 1 && r->places == 4 && r->wave == 0 && r->version == (newer ? "1.2" : "") && r->id == room_id(*r));
        BF_ASSERT(home.locked && !home.bits && home.token && !open.locked && open.bits && closed.kind == RoomNote::Closed && closed.id == open.id && proof_of(closed.proof) == open.proof);                    // whoever opened it, and nobody else, takes it off the list
    }
    BF_ASSERT(room(frozen::LOOK_1_2).kind == RoomNote::Ask); printf("  %d notes of the finished games 1.1 and 1.2 say today what they said then\n", n);
}
void talk(LinkKeys& host, LinkKeys& guest) {
    const Key psk = fill(3, 7), hs = fill(1, 5), gs = fill(9, 11), ms = fill(77, 3); Key hp, gp, mp; x25519_public(hp.data(), hs.data()); x25519_public(gp.data(), gs.data()); x25519_public(mp.data(), ms.data());
    BF_ASSERT(link_keys(true, psk, hs, hp, gp, 0x1111222233334444ull, 0x5555666677778888ull, host, &mp) && link_keys(false, psk, gs, gp, hp, 0x1111222233334444ull, 0x5555666677778888ull, guest, &ms));
    BF_ASSERT(guest.tx == key(frozen::GUEST_TX) && guest.rx == key(frozen::GUEST_RX) && guest.probe_tx == key(frozen::GUEST_PROBE_TX) && guest.probe_rx == key(frozen::GUEST_PROBE_RX) && guest.id_tx == frozen::GUEST_ID_TX && guest.id_rx == frozen::GUEST_ID_RX && host.tx == guest.rx && host.rx == guest.tx && strf("%016llx", (unsigned long long)mark_number(mp)) == frozen::MARK);
    Link h, g; h.start(host, 0); g.start(guest, 0); f64 t = 0; for (const frozen::Said& s : frozen::TALK) { const Bytes d = raw(s.hex); BF_ASSERT((s.guest ? h : g).take(t += .01, d.data(), d.size())); }
    BF_ASSERT(!h.broken && !g.broken && h.inbox.size() == 2 && h.inbox[0].data == Bytes{WORD_LIST} && h.inbox[1].data == Bytes{WORD_DONE} && h.inbox[0].channel == NetChannel::Reliable && g.inbox.size() == 4);
    int list = 0, few = 0, big = 0, no = 0; for (const Message& m : g.inbox) {
        const Bytes& d = m.data; const bool sure = m.channel == NetChannel::Reliable; if (sure && d.size() == 1501 && d[0] == WORD_HERE) { list++; for (size_t i = 1; i < d.size(); i++) BF_ASSERT(d[i] == 'a' + (i - 1) % 26); } else if (sure && std::string(d.begin(), d.end()) == "\3Because.") no++;
        else if (!sure && d == Bytes{0xF0, 1, 2}) few++; else if (!sure && d.size() == 3000) { big++; for (size_t i = 0; i < d.size(); i++) BF_ASSERT(d[i] == (u8)(i * 13)); } }
    BF_ASSERT(list == 1 && few == 1 && big == 1 && no == 1); const Bytes bye = raw(frozen::BYE); BF_ASSERT(g.take(t, bye.data(), bye.size()) && g.said_bye && g.bye_text == "The room is closed."); BF_ASSERT(old::probe(host.probe_rx, host.id_rx, raw(frozen::PROBE)));
    printf("  %zu packets between a visitor and a host with 1.2 are understood, with the same keys\n", std::size(frozen::TALK) + 1);
}
struct Drawer final : HaulSource, HaulSink {                // file 2: 4000 bytes, file 0: 100000, as in the recording
    std::string l = "x"; std::map<std::pair<int, u32>, Bytes> got; const std::string& list() const override { return l; } size_t room() override { return 1000; } bool put(int f, u32 p, const u8* d, size_t n) override { got[{f, p}].assign(d, d + n); return true; }
    int read(int f, u32 p, u8* o) override { const u64 size = f == 2 ? 4000 : 100000, at = (u64)p * PIECE; if (at >= size) return -1; const size_t n = (size_t)std::min<u64>(PIECE, size - at); for (size_t i = 0; i < n; i++) o[i] = (u8)(f * 50 + p * 7 + i); return (int)n; }
};
void pieces(const LinkKeys& host, const LinkKeys& guest) {
    HaulLine h, g; h.start(host); g.start(guest); u8 plain[PACKET_MAX], packet[PACKET_MAX]; Drawer files; HaulOut out; Bytes d = raw(frozen::ASK_MEASURE); int n = h.open(d.data(), d.size(), plain); BF_ASSERT(n > 0 && out.ask(10, plain, (size_t)n) && out.percent == -1);
    size_t m = out.next(10.002, files, true, packet + HAUL_HEAD); BF_ASSERT(m == PIECE_HEAD + PIECE && packet[HAUL_HEAD + 2] == JUNK_FILE);                                                      // the host of today measures the line for a guest with 1.2
    d = raw(frozen::ASK_WANT); n = h.open(d.data(), d.size(), plain); HaulOut now; BF_ASSERT(n > 0 && now.ask(20, plain, (size_t)n) && now.percent == 0); std::map<int, u64> came; f64 t = 20; const u16 question = (u16)(plain[2] | plain[3] << 8);
    for (int i = 0; i < 200; i++) { m = now.next(t += .02, files, false, packet + HAUL_HEAD); if (!m) break; const size_t size = h.seal(packet, m); old::Piece p; BF_ASSERT(old::haul(guest.rx, guest.id_rx, Bytes(packet, packet + size), p) && p.kind == 2 && !p.match && p.question == question && (p.file == 2 || p.file == 0)); for (size_t k = 0; k < p.data.size(); k++) BF_ASSERT(p.data[k] == (u8)((u32)p.file * 50 + p.piece * 7 + k)); came[p.file] += p.data.size(); }
    BF_ASSERT(came[2] == 4000 && came[0] >= 5 * PIECE);     // and hands out what that guest has asked for, in the order in which they wanted it
    HaulIn in; in.want({{2, 4000}, {0, 100000}}, 20); m = 0; for (t = 20; !m && t < 21; t += .001) m = in.ask(t, &files, packet + HAUL_HEAD); BF_ASSERT(m); u16 mine; std::memcpy(&mine, packet + HAUL_HEAD + 2, 2);
    for (const char* x : {frozen::PIECE_0, frozen::PIECE_3}) { d = raw(x); n = g.open(d.data(), d.size(), plain); BF_ASSERT(n > (int)PIECE_HEAD); std::memcpy(plain + 7, &mine, 2); BF_ASSERT(in.take(t += .001, plain, (size_t)n, &files)); }       // the number of the question is the only thing that differs from one evening to the next
    BF_ASSERT(files.got.size() == 2 && (files.got[{2, 0}].size() == PIECE) && (files.got[{2, 3}].size() == 4000 - 3 * PIECE) && in.got() == PIECE + 4000 - 3 * PIECE); puts("  the questions of a guest with 1.2 get their pieces, and pieces of 1.2 are taken");
}
void signed_list() {
    GameList l; BF_ASSERT(game_list_read(frozen::LIST, l) && l.version == "1.2" && l.files.size() == 8 && l.find("blackfriday") && l.find("blackfriday")->size == 5320544); std::string v; BF_ASSERT(old::list(frozen::LIST, MAKER_KEY, v) && v == "1.2");       // signed by the maker: the key is the same as well
    std::string root = BF_DEV_DATA_DIR; root.resize(root.rfind('/')); std::ifstream f(root + "/tools/sign_list.sh"); BF_ASSERT(f.good()); std::string line, names; while (std::getline(f, line)) if (const size_t a = line.find("for f in "); a != line.npos) names = line.substr(a + 9, line.find(';', a) - a - 9);
    std::istringstream s(names); std::string x; int n = 0; while (s >> x) { n++; if (std::find_if(std::begin(old::NAMES), std::end(old::NAMES), [&](const char* y) { return x == y; }) == std::end(old::NAMES)) { printf("  %s: a list with this file is refused by every 1.2, so nobody with 1.2 gets a newer version any more. Put it into a pack instead.\n", x.c_str()); BF_ASSERT(false); } } BF_ASSERT(n == 8);
    static constexpr char SEED[33] = "only for tests, never for users!"; Key pub; ed25519_public(pub.data(), (const u8*)SEED); l.version = "1.3"; const std::string t = game_list_write(l, (const u8*)SEED); BF_ASSERT(old::list(t, pub, v) && v == "1.3"); puts("  the signed list of 1.2 is still right, and a list made today is one that 1.2 takes");
}

// ================================================================ a whole evening of today, listened to with the ears of 1.2 ================================================================
void evening(bool match) {
    World w(match ? 71 : 70); Router &a = w.home(KEEP, 1), &b = w.home(KEEP, 2), &c = w.home(FULL, 3); a.out_rate = a.in_rate = 3e6; Machine &h = w.pc(&a, 20), &g = w.pc(&b, 21), &k = w.pc(&c, 22); const Secrets s = quick_keys(room_key_text("Sam's store", "mop-bucket-27"));
    int notes = 0, rooms = 0, packets = 0, probes = 0, hauls = 0, bad = 0; std::set<int> kinds, flags; std::string offered, list; std::map<u32, Bytes> sure; bool open_house = false; const LinkKeys* there = nullptr;
    auto listen = [&](const Addr& to, const u8* p, size_t n) {
        const Bytes d(p, p + n); if (!n || to.port == 3478 || to.port == 1900 || to.port == 5351 || d[0] < 0x50 || d[0] > 0x5F) return;                  // STUN and the router
        old::Note o; old::Room r; std::vector<old::Frame> f; old::Piece q; bool fine = false;
        if (d[0] == 0x53) { fine = old::note(s.signal, d, o) && o.protocol == 4; notes++; if (fine) { kinds.insert(o.kind); if (o.kind == 3 || o.kind == 2) { flags.insert(o.flags); offered = o.version; fine = o.version == "1.3" && o.flags & 2; } } }
        else if (d[0] == 0x54) { fine = old::room(d, r) && (r.kind != 1 || (r.version == "1.3" && r.name == "Sam's store")); rooms++; }
        else { const Link* l = h.node->desk_link(); if (!l || !l->started()) return; there = &l->keys(); u32 id = 0; if (n >= 5) std::memcpy(&id, p + 1, 4); if (id != there->id_tx) return;                        // the packets of the other players may say whatever today's players understand
            if (d[0] == 0x51) { fine = old::packet(there->tx, there->id_tx, d, f); packets++; for (old::Frame& e : f) if (e.kind >= 0x10 && e.kind <= 0x13) sure[e.seq] = e.data; else if (e.kind == 0x20 || e.kind == 0x21) fine = false; }     // nothing of the match is for a visitor
            else if (d[0] == 0x52) { fine = old::probe(there->probe_tx, there->id_tx, d); probes++; } else { fine = old::haul(there->tx, there->id_tx, d, q) && q.kind == 2; hauls++; open_house |= q.match; } }
        if (!fine) { bad++; printf("  1.2 would not understand: %02x, %zu bytes, %s\n", d[0], n, text(p, std::min<size_t>(n, 24)).c_str()); }
    };
    h.tap = listen; auto shelf = std::make_shared<Drawer>(); shelf->l = frozen::LIST; auto start = [&](Machine& m, const char* name, const char* version, u32 build, u64 install) { NetConfig n = config(w, name); n.version = version; n.build = build; n.takes = true; m.node = std::make_unique<Node>(m, n, install); m.next_step = 0; };
    start(h, "Sam", "1.3", 13, 11); h.node->gift = shelf; h.node->host(STORE); w.run(4); if (match) { start(k, "Kim", "1.3", 13, 33); k.node->join(TYPED); w.run(8, [&] { return ended(k); }); h.node->tell(2, 5); w.run(1); BF_ASSERT(k.node->state == NetState::Connected); }
    start(g, "Alex", "1.2", 12, 22); g.node->join(TYPED); w.run(20, [&] { return ended(g); }); BF_ASSERT(g.node->other.newer && g.node->other.gives);
    Drawer box; HaulIn in; NetConfig n = config(w, "Alex"); n.version = "1.2"; n.build = 12; n.takes = true; g.node = std::make_unique<Node>(g, n, 22); g.next_step = 0; g.node->visit(TYPED, {}, &in); w.run(20, [&] { return !g.node->gift_list.empty() && in.measured(); }); BF_ASSERT(g.node->gift_list == frozen::LIST);
    g.node->want({{2, 4000}, {0, 100000}}, &box); w.run(20, [&] { return in.complete(); }); BF_ASSERT(in.complete()); g.node->have_it(); w.run(2); h.node->shut(); w.run(2);
    for (BrokerSim& m : w.brokers) for (auto& [topic, d] : m.tape) if (d.size() && (u8)d[0] <= 0x54 && (topic.ends_with("/l") || (topic.starts_with(s.topic + "/") && !topic.ends_with("/h")))) listen(Addr{}, (const u8*)d.data(), d.size());       // what the host said at the meeting points
    std::string whole; for (auto& [seq, d] : sure) whole.append(d.begin(), d.end()); BF_ASSERT(whole.starts_with(std::string(1, (char)WORD_HERE) + frozen::LIST)); if (match) BF_ASSERT(open_house);
    printf("  a visit%s: %d notes, %d lines of the list, %d packets, %d probes and %d pieces of the host of today, %d that 1.2 would not understand\n", match ? " beside a match" : "", notes, rooms, packets, probes, hauls, bad); BF_ASSERT(!bad && offered == "1.3" && kinds.count(Signal::Refuse) && kinds.count(Signal::Answer) && notes > 3 && packets > 3 && probes > 1 && hauls > 90);
}
void open_room() {                                          // the list of public rooms: what a host of today writes there
    World w(72); Router& a = w.home(KEEP, 1); Machine& h = w.pc(&a, 20); NetConfig n = config(w, "Sam"); n.version = "1.3"; n.build = 13; h.node = std::make_unique<Node>(h, n, 11); h.node->host(OPEN); w.run(20); h.node->tell(3, 17); w.run(20); h.node->shut(); w.run(2); int lines = 0; bool closed = false, played = false;
    for (BrokerSim& m : w.brokers) for (auto& [topic, d] : m.tape) if (topic == frozen::LIST_TOPIC) { old::Room r; BF_ASSERT(old::room(Bytes(d.begin(), d.end()), r)); lines++; closed |= r.kind == 2; played |= r.players == 3 && r.wave == 17; if (r.kind == 1) BF_ASSERT(r.protocol == 4 && r.build == 13 && r.version == "1.3" && r.name == "Sam's store" && r.host == "Sam" && !r.locked && r.bits && r.places == 4); }
    BF_ASSERT(lines > 6 && closed && played); printf("  a public room: 1.2 reads all %d lines about it in the list\n", lines);
}
} // namespace
int main() { std::setvbuf(stdout, nullptr, _IOLBF, 0); keys(); notes(); LinkKeys host, guest; talk(host, guest); pieces(host, guest); signed_list(); evening(false); evening(true); open_room(); puts("everything that the players' versions say and need is still there"); }
