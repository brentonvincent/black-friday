// The encrypted transport on simulated bad lines, in virtual time: nothing lost or out of order on the reliable channel, honest statistics,
// bounded bandwidth, no replay, no crash on nonsense.
#include "net/link.h"
#include <cmath>
#include <queue>
using namespace bf; using namespace bf::net;
namespace {
struct Line { f64 loss = 0, delay = 0, jitter = 0, repeat = 0; };
struct Packet { f64 at; u64 order; std::vector<u8> d; bool operator<(const Packet& o) const { return at != o.at ? at > o.at : order > o.order; } };
struct Pair {
    Link a, b; std::priority_queue<Packet> to_a, to_b; Rng r; Line line; f64 now = 100; u64 order = 0; std::vector<std::vector<u8>> tape_b; size_t biggest = 0; u64 bytes_ab = 0;
    explicit Pair(u64 seed, Line l) : r(seed), line(l) {
        Key sa{}, sb{}, pa, pb, psk{}; for (u8& x : sa) x = (u8)r.next(); for (u8& x : sb) x = (u8)r.next(); x25519_public(pa.data(), sa.data()); x25519_public(pb.data(), sb.data());
        LinkKeys ka, kb; BF_ASSERT(link_keys(true, psk, sa, pa, pb, 1, 2, ka) && link_keys(false, psk, sb, pb, pa, 1, 2, kb)); BF_ASSERT(ka.tx == kb.rx && ka.rx == kb.tx && ka.probe_tx == kb.probe_rx && ka.id_tx == kb.id_rx && ka.id_rx == kb.id_tx && !(ka.tx == ka.rx)); a.start(ka, now); b.start(kb, now);
    }
    void carry(std::priority_queue<Packet>& q, const u8* d, size_t n) { biggest = std::max(biggest, n); for (int c = r.chance((f32)line.repeat) ? 2 : 1; c--;) if (!r.chance((f32)line.loss)) q.push({now + line.delay + r.signed1() * line.jitter, order++, std::vector<u8>(d, d + n)}); }
    void step(f64 dt) {
        now += dt; u8 buf[PACKET_MAX]; size_t n;
        while (!to_a.empty() && to_a.top().at <= now) { a.take(now, to_a.top().d.data(), to_a.top().d.size()); to_a.pop(); }
        while (!to_b.empty() && to_b.top().at <= now) { if (tape_b.size() < 4000) tape_b.push_back(to_b.top().d); b.take(now, to_b.top().d.data(), to_b.top().d.size()); to_b.pop(); }
        while ((n = a.build(now, buf))) { bytes_ab += n + 28; carry(to_b, buf, n); } while ((n = b.build(now, buf))) carry(to_a, buf, n);
    }
};
std::vector<u8> body(u32 id, size_t n) { std::vector<u8> v(n + 8); u32 len = (u32)n; std::memcpy(&v[0], &id, 4); std::memcpy(&v[4], &len, 4); for (size_t i = 0; i < n; i++) v[8 + i] = (u8)(id * 31 + i * 7); return v; }
u32 check(const std::vector<u8>& v) { BF_ASSERT(v.size() >= 8); u32 id, len; std::memcpy(&id, &v[0], 4); std::memcpy(&len, &v[4], 4); BF_ASSERT(v.size() == len + 8); for (size_t i = 0; i < len; i++) BF_ASSERT(v[8 + i] == (u8)(id * 31 + i * 7)); return id; }

void game_traffic(const char* name, Line l, f64 seconds, u64 seed) {        // what a match sends: a snapshot 25 times a second, states and events, now and then something big
    Pair p(seed, l); u32 rel_sent = 0, rel_got = 0, un_sent = 0, un_got = 0, back_got = 0, back_sent = 0; std::vector<f64> born; f64 worst = 0, sum = 0; int tick = 0; f64 peak = 0; u64 last_bytes = 0;
    for (f64 t = 0; t < seconds; t += .002, tick++) {
        if (tick % 20 == 0) { auto m = body(un_sent++, (size_t)p.r.irange(300, 1140)); p.a.queue(NetChannel::Unreliable, m.data(), m.size(), 0); }
        if (tick % 17 == 0) { auto m = body(back_sent++, 60); p.b.queue(NetChannel::Unreliable, m.data(), m.size(), 0); }
        if (p.r.chance(.03f)) { auto m = body(rel_sent++, (size_t)p.r.irange(0, 90)); BF_ASSERT(p.a.queue(NetChannel::Reliable, m.data(), m.size())); born.push_back(p.now); }
        if (tick % 5000 == 2500) { auto m = body(rel_sent++, 9000); BF_ASSERT(p.a.queue(NetChannel::Reliable, m.data(), m.size())); born.push_back(p.now); }
        p.step(.002);
        for (auto& m : p.b.inbox) if (m.channel == NetChannel::Reliable) { const u32 id = check(m.data); BF_ASSERT(id == rel_got); const f64 d = p.now - born[id]; worst = std::max(worst, d); sum += d; rel_got++; } else { BF_ASSERT(check(m.data) < un_sent); un_got++; }
        for (auto& m : p.a.inbox) { check(m.data); back_got++; }
        p.a.inbox.clear(); p.b.inbox.clear(); if (tick % 500 == 499) { peak = std::max(peak, (f64)(p.bytes_ab - last_bytes)); last_bytes = p.bytes_ab; }
    }
    for (int i = 0; i < 3000 && rel_got < rel_sent; i++) { p.step(.002); for (auto& m : p.b.inbox) if (m.channel == NetChannel::Reliable) { BF_ASSERT(check(m.data) == rel_got); rel_got++; } p.b.inbox.clear(); }
    BF_ASSERT(rel_got == rel_sent && !p.a.broken && !p.b.broken && p.biggest <= PACKET_MAX);
    const f64 want_rtt = 2 * l.delay, want_loss = l.loss;
    printf("  %-28s reliable %u/%u (mean %3.0f ms, worst %4.0f ms)  unreliable %4.1f%% arrived  rtt %3.0f ms  loss %4.1f%% (all: %4.1f%%)  out %4.1f KB/s, worst second %4.1f KB  resent %u\n", name, rel_got, rel_sent, sum / std::max(1u, rel_got) * 1e3, worst * 1e3, 100. * un_got / un_sent, p.a.rtt() * 1e3, p.a.loss() * 100, 100. * p.a.packets_lost / p.a.packets_out, p.bytes_ab / p.now * (p.now / seconds) / 1e3, peak / 1e3, p.a.resent);
    BF_ASSERT(std::fabs(p.a.rtt() - want_rtt) < .012 + l.jitter + want_rtt * .15); BF_ASSERT(std::fabs((f64)p.a.packets_lost / p.a.packets_out - want_loss) < .008 + want_loss * .12); BF_ASSERT(std::fabs(p.a.loss() - want_loss) < .04 + want_loss * .5); BF_ASSERT(peak < 41000); BF_ASSERT(un_got > un_sent * (1 - l.loss) * .93); BF_ASSERT(back_got > back_sent * (1 - l.loss) * .93 - 3);
}
void bulk() {                                               // 64 KB messages, both channels, and what they do to each other
    Pair p(5, {.02, .04, .005}); for (u32 i = 0; i < 4; i++) { auto m = body(i, 65000); BF_ASSERT(p.a.queue(NetChannel::Reliable, m.data(), m.size())); }
    std::vector<u8> too(MESSAGE_MAX + 1); BF_ASSERT(!p.a.queue(NetChannel::Reliable, too.data(), too.size()) && !p.a.queue(NetChannel::Unreliable, too.data(), too.size()));
    u32 got = 0, small = 0; f64 worst = 0, last = p.now; const f64 t0 = p.now; int tick = 0;
    while (got < 4) { if (tick++ % 20 == 0) { auto m = body(1000, 500); p.a.queue(NetChannel::Unreliable, m.data(), m.size(), 1); } p.step(.002); for (auto& m : p.b.inbox) if (m.channel == NetChannel::Reliable) { BF_ASSERT(check(m.data) == got); got++; } else { check(m.data); small++; worst = std::max(worst, p.now - last); last = p.now; } p.b.inbox.clear(); BF_ASSERT(p.now - t0 < 60); }
    printf("  4 x 64 KB in %.1f s next to 25 snapshots a second; longest wait between snapshots %.0f ms\n", p.now - t0, worst * 1e3); BF_ASSERT(worst < .25 && small > 100);
    Pair q(6, {0, .02, .004}); u32 back = 0; for (int i = 0; i < 40; i++) { auto m = body((u32)i, i % 2 ? 6000 : 20000); q.a.queue(NetChannel::Unreliable, m.data(), m.size()); for (int k = 0; k < 400; k++) { q.step(.002); for (auto& x : q.b.inbox) { check(x.data); back++; } q.b.inbox.clear(); } } BF_ASSERT(back >= 38);
}
void newest_wins() {                                        // when the line is too slow only the newest of each slot survives
    Pair p(8, {0, .05, 0}); p.a.set_pace(12000, .1f); u32 sent = 0, got = 0, last = 0; f64 age = 0; std::vector<f64> born;
    for (int i = 0; i < 5000; i++) { if (i % 10 == 0) { auto m = body(sent++, 300); born.push_back(p.now); p.a.queue(NetChannel::Unreliable, m.data(), m.size(), 3); } p.step(.002); for (auto& m : p.b.inbox) { const u32 id = check(m.data); BF_ASSERT(id >= last); last = id; got++; age = std::max(age, p.now - born[id]); } p.b.inbox.clear(); }
    printf("  relay pace: %u states offered, %u sent, oldest on arrival %.0f ms\n", sent, got, age * 1e3); BF_ASSERT(got > 80 && got < 110 && age < .09);
}
void attacks(u64 seed) {
    Pair p(seed, {0, .01, 0}); u32 sent = 0, got = 0; auto drain = [&] { for (auto& m : p.b.inbox) { check(m.data); got++; } p.b.inbox.clear(); };
    for (int i = 0; i < 6000; i++) {
        if (i % 4 == 0) { auto m = body(sent++, 20); p.a.queue(NetChannel::Unreliable, m.data(), m.size()); } p.step(.002); drain();
        if (!p.tape_b.empty()) for (int k = 0; k < 3; k++) { auto d = p.tape_b[p.r.next() % p.tape_b.size()]; BF_ASSERT(!p.b.take(p.now, d.data(), d.size())); drain(); }        // replay anything ever sent: refused
        if (!p.tape_b.empty()) { auto d = p.tape_b.back(); d[p.r.next() % d.size()] ^= (u8)(1 << (p.r.next() % 8)); BF_ASSERT(!p.b.take(p.now, d.data(), d.size())); d.resize(p.r.next() % (d.size() + 1)); BF_ASSERT(!p.b.take(p.now, d.data(), d.size())); }
    }
    BF_ASSERT(got <= sent && got + 10 > sent);
    Pair q(seed + 50, {0, .01, 0}); q.a.set_pace(1e7f, 0);                                          // the edges of the replay window: everything ever sent comes again after every packet
    for (int i = 0; i < 9000; i++) { auto m = body((u32)i, 1); q.a.queue(NetChannel::Unreliable, m.data(), m.size()); q.step(.002); if (i > 1900 && i % 16 == (int)(seed % 16)) for (auto& d : q.tape_b) BF_ASSERT(!q.b.take(q.now, d.data(), d.size())); if (q.tape_b.size() > 3500) q.tape_b.erase(q.tape_b.begin(), q.tape_b.begin() + 1000); }
    BF_ASSERT(q.b.packets_in > 8000);
    {   // the key of a copy in the connection: both get the same keys, and somebody who only knows its public half gets others
        Rng q(77); Key sh{}, sg{}, own{}, his{}, ph, pg, mark, psk{}; for (Key* x : {&sh, &sg, &own, &his}) for (u8& b : *x) b = (u8)q.next(); x25519_public(ph.data(), sh.data()); x25519_public(pg.data(), sg.data()); x25519_public(mark.data(), own.data());
        LinkKeys h, g, o, plain; BF_ASSERT(link_keys(true, psk, sh, ph, pg, 1, 2, h, &mark) && link_keys(false, psk, sg, pg, ph, 1, 2, g, &own) && link_keys(false, psk, sg, pg, ph, 1, 2, o, &his) && link_keys(false, psk, sg, pg, ph, 1, 2, plain)); BF_ASSERT(h.tx == g.rx && h.rx == g.tx && h.id_rx == g.id_tx && !(h.rx == o.tx) && !(h.tx == o.rx) && !(h.rx == plain.tx));
        Link a, b, c; a.start(h, 1); b.start(g, 1); c.start(o, 1); u8 d[PACKET_MAX]; size_t n = c.build(1, d); BF_ASSERT(n && !a.take(1, d, n)); n = b.build(1, d); BF_ASSERT(n && a.take(1, d, n)); const Key none{}; BF_ASSERT(!link_keys(true, psk, sh, ph, pg, 1, 2, h, &none));
    }
    Link stranger; Key k{}; BF_ASSERT(!stranger.take(1, k.data(), 32)); Key zero{}, s{}; s[0] = 1; LinkKeys lk; BF_ASSERT(!link_keys(true, zero, s, zero, zero, 1, 2, lk));   // the all-zero public key is refused
}
void fuzz(u64 seed) {                                       // whatever a hostile but authenticated machine puts into a packet: no crash, no unbounded memory
    Pair p(seed, {0, .01, 0}); Rng& r = p.r; std::vector<std::vector<u8>> good; size_t held = 0;
    for (int i = 0; i < 40; i++) { auto m = body((u32)i, (size_t)r.irange(0, 5000)); p.a.queue(i & 1 ? NetChannel::Reliable : NetChannel::Unreliable, m.data(), m.size()); p.step(.02); }
    for (int i = 0; i < 60000; i++) {
        std::vector<u8> d((size_t)r.irange(0, 1160)); for (u8& b : d) b = (u8)r.next();
        if (d.size() > 13 && r.chance(.9f)) { ByteWriter w; w.u32_(r.next() % 200); w.u64_((u64)r.next() << 32 | r.next()); w.u8_((u8)r.next()); static const u8 kinds[] = {0x10, 0x11, 0x12, 0x13, 0x20, 0x21, 0x30, 0x40}; while (w.buf.size() < d.size()) { const u8 kind = kinds[r.next() % 8]; w.u8_(kind); if (kind < 0x20) w.u32_(r.next() % 300); if (kind == 0x21) { w.u16_((u16)(r.next() % 6)); w.u8_((u8)(r.next() % 60)); w.u8_((u8)(r.next() % 62)); } const u16 len = r.chance(.2f) ? (u16)r.next() : (u16)(r.next() % 1200); if (kind != 0x40 && kind != 0x30) w.u16_(len); for (int k = 0; k < std::min<int>(len, 1160); k++) w.u8_((u8)k); } w.buf.resize(d.size()); d = w.buf; }
        p.b.take_plain(p.now, d.data(), d.size()); for (auto& m : p.b.inbox) held = std::max(held, m.data.size()); p.b.inbox.clear();
    }
    BF_ASSERT(held <= MESSAGE_MAX);
}
}
int main() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    puts("transport on simulated lines (virtual time):");
    game_traffic("perfect", {0, 0, 0}, 20, 1); game_traffic("same city, 15 ms", {.001, .0075, .002}, 60, 2); game_traffic("80 ms, 3% loss", {.03, .04, .006}, 120, 3); game_traffic("80 ms, 3% loss, repeats", {.03, .04, .02, .05}, 60, 4); game_traffic("bad wifi: 60 ms, 10% loss", {.10, .03, .025}, 60, 5); game_traffic("far away, 250 ms, 1%", {.01, .125, .004}, 60, 6);
    bulk(); newest_wins(); for (u64 s = 1; s <= 3; s++) attacks(s); for (u64 s = 1; s <= 3; s++) fuzz(s);
    puts("link ok");
}
