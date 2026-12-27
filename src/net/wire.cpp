#include "net/wire.h"
#include "net/link.h"
namespace bf::net {
static constexpr u8 COOKIE[4] = {0x21, 0x12, 0xA4, 0x42};
void stun_request(const std::array<u8, 12>& id, u8 out[STUN_REQUEST]) { const u8 h[4] = {0, 1, 0, 0}; std::memcpy(out, h, 4); std::memcpy(out + 4, COOKIE, 4); std::memcpy(out + 8, id.data(), 12); }
bool stun_looks_like(const u8* d, size_t n) { return n >= 20 && (d[0] & 0xC0) == 0 && !std::memcmp(d + 4, COOKIE, 4); }
bool stun_answer(const u8* d, size_t n, const std::array<u8, 12>& id, Addr& seen) {
    if (!stun_looks_like(d, n) || d[0] != 1 || d[1] != 1 || std::memcmp(d + 8, id.data(), 12)) return false;       // 0x0101 = binding success
    const size_t len = (size_t)d[2] << 8 | d[3]; if (len > n - 20) return false;
    Addr plain; bool got = false;
    for (size_t at = 20; at + 4 <= 20 + len;) {
        const u16 type = (u16)(d[at] << 8 | d[at + 1]); const size_t l = (size_t)d[at + 2] << 8 | d[at + 3]; const u8* v = d + at + 4; if (l > 20 + len - at - 4) return false;
        const bool x = type == 0x0020 || type == 0x8020;    // XOR-MAPPED-ADDRESS, and its number from before the standard
        if ((x || type == 0x0001) && l >= 8 && ((v[1] == 1 && l == 8) || (v[1] == 2 && l == 20))) {
            Addr a; a.fam = v[1] == 1 ? 4 : 6; a.port = (u16)(v[2] << 8 | v[3]); std::memcpy(a.ip.data(), v + 4, a.fam == 4 ? 4 : 16);
            if (x) { a.port ^= 0x2112; for (size_t i = 0; i < (a.fam == 4 ? 4u : 16u); i++) a.ip[i] ^= i < 4 ? COOKIE[i] : id[i - 4]; }
            if (x || !got) plain = a;
            got = true; if (x) break;
        }
        at += 4 + ((l + 3) & ~(size_t)3);
    }
    if (!got || !plain.port) return false;
    seen = plain; return true;
}

std::string version_clean(std::string_view v) {
    int parts = 1, digits = 0; if (v.empty() || v.size() > 19) return {};
    for (char c : v) { if (c == '.') { if (!digits) return {}; parts++; digits = 0; } else if (c < '0' || c > '9' || ++digits > 4) return {}; }
    return digits && parts >= 2 && parts <= 4 ? std::string(v) : std::string();
}
static void put_addr(ByteWriter& w, const Addr& a) { w.u8_(a.fam); w.bytes(a.ip.data(), a.fam == 4 ? 4 : 16); w.u16_(a.port); }
static bool get_addr(ByteReader& r, Addr& a) { a = Addr{}; a.fam = r.u8_(); if (a.fam != 4 && a.fam != 6) return false; r.bytes(a.ip.data(), a.fam == 4 ? 4 : 16); a.port = r.u16_(); return r.ok; }
u64 mark_number(const Key& mark) { const Key h = sha256(mark.data(), mark.size()); u64 v; std::memcpy(&v, h.data(), 8); return v | 1; }
std::vector<u8> signal_seal(const Key& k, const Signal& s, const std::array<u8, 12>& nonce) {
    ByteWriter w; w.u8_((u8)s.kind); w.u32_(s.protocol); w.u64_(s.from); w.u64_(s.to); w.str(std::string_view(s.text).substr(0, 200));
    w.u32_(s.build); w.u32_(s.seq); w.u32_(s.age); w.bytes(s.mark.data(), 32); w.bytes(s.pub.data(), 32); w.str(clean_name(s.name)); w.u8_(s.slot); w.u8_((u8)s.nat); w.u16_(s.port_last); w.i16_(s.port_step);
    const size_t n = std::min(s.cand.size(), MAX_CANDIDATES); w.u8_((u8)n); for (size_t i = 0; i < n; i++) { w.u8_(s.cand[i].kind); put_addr(w, s.cand[i].addr); }
    w.str(room_name(s.room)); w.str(clean_text(s.password, PASSWORD_MAX, PASSWORD_MAX * 4)); w.str(version_clean(s.version)); w.u8_(s.flags);
    w.buf.resize(w.buf.size() <= 240 ? 240 : w.buf.size() <= 400 ? 400 : w.buf.size() <= 640 ? 640 : 900);          // 900: more than all fields together can have
    std::vector<u8> out(13 + w.buf.size() + TAG); out[0] = PK_SIGNAL; std::memcpy(&out[1], nonce.data(), 12); aead_seal(k, nonce.data(), out.data(), 1, w.buf.data(), w.buf.size(), &out[13]); return out;
}
bool signal_open(const Key& k, const u8* d, size_t n, Signal& out) {
    if (n < 13 + TAG || n > 1024 || d[0] != PK_SIGNAL) return false;
    u8 plain[1024]; return aead_open(k, d + 1, d, 1, d + 13, n - 13, plain) && signal_parse(plain, n - 13 - TAG, out);
}
bool signal_parse(const u8* plain, size_t n, Signal& s) {
    ByteReader r(plain, n); s = Signal{}; const u8 kind = r.u8_(); if (kind < 1 || kind > 7) return false;
    s.kind = (Signal::Kind)kind; s.protocol = r.u32_(); s.from = r.u64_(); s.to = r.u64_(); s.text = clean_text(r.str(), 200, 250); if (!r.ok) return false;
    if (s.protocol != NET_PROTOCOL) return true;            // the rest may look different over there
    s.build = r.u32_(); s.seq = r.u32_(); s.age = r.u32_(); r.bytes(s.mark.data(), 32); s.install = mark_number(s.mark); r.bytes(s.pub.data(), 32); s.name = clean_name(r.str()); s.slot = r.u8_(); const u8 nat = r.u8_(); s.nat = nat <= 2 ? (Nat)nat : Nat::Unknown; s.port_last = r.u16_(); s.port_step = r.i16_();
    const u8 count = r.u8_(); if (!r.ok || count > MAX_CANDIDATES) return false;
    for (u8 i = 0; i < count; i++) { Candidate c; const u8 ck = r.u8_(); if (ck > 2 || !get_addr(r, c.addr)) return false; c.kind = (Candidate::Kind)ck; if (addr_reach(c.addr) != Reach::Bad && c.addr.port) s.cand.push_back(c); }
    s.room = room_name(r.str()); s.password = clean_text(r.str(), PASSWORD_MAX, PASSWORD_MAX * 4); if (!r.ok) return false;
    if (r.left()) { s.version = version_clean(r.str()); if (r.ok && r.left()) s.flags = r.u8_(); }          // a note of 1.1 ends before this, or has zeros here: that is no mistake
    return true;
}
} // namespace bf::net
