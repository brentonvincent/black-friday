// A newer version of the game on its way to a guest (net/haul.h), on simulated lines of every kind, in virtual time: everything arrives, each byte once and right, the line is used
// but never blocked, the match beside it keeps its room, and nobody can make the other side write or read anything that was not agreed on.
#include "net/haul.h"
#include <cmath>
#include <map>
#include <queue>
#include <set>
using namespace bf; using namespace bf::net;
namespace {
struct Way { f64 rate = 0, delay = .005, loss = 0, jitter = 0; f64 queue = 250000; };             // bytes a second (0 = no limit), queue: bytes that wait in front of the slowest part before it drops
struct Fly { f64 at; u64 order; bool match; std::vector<u8> d; f64 born = 0; bool operator<(const Fly& o) const { return at != o.at ? at > o.at : order > o.order; } };
struct Pipe {
    Way w; std::priority_queue<Fly> q; f64 busy = 0; u64 sent = 0, dropped = 0, order = 0; bool dead = false;
    void send(f64 now, Rng& r, const u8* d, size_t n, bool match = false) { sent += n; if (dead || r.chance((f32)w.loss)) { dropped++; return; } f64 at = now; if (w.rate > 0) { busy = std::max(busy, now); if ((busy - now) * w.rate > w.queue) { dropped++; return; } busy += (f64)(n + 46) / w.rate; at = busy; } q.push({at + w.delay + r.f01() * w.jitter, order++, match, std::vector<u8>(d, d + n), now}); }
};
u8 byte_of(int file, u64 at) { return (u8)((at * 2654435761u >> 13) + at * 7 + (u64)file * 91); }
struct Shelf final : HaulSource {
    std::string text = "list"; std::vector<u64> size; f64 slow = 0; mutable Rng r{77}; u64 reads = 0;               // slow: how often the disk has to be waited for
    const std::string& list() const override { return text; }
    int read(int f, u32 piece, u8* o) override { if (f < 0 || f >= (int)size.size() || (u64)piece * PIECE >= size[(size_t)f]) return -1; if (slow > 0 && r.chance((f32)slow)) return 0; const u64 at = (u64)piece * PIECE; const size_t n = (size_t)std::min<u64>(PIECE, size[(size_t)f] - at); for (size_t i = 0; i < n; i++) o[i] = byte_of(f, at + i); reads++; return (int)n; }
};
struct Box final : HaulSink {
    std::map<int, std::vector<u8>> files; std::map<int, std::vector<u8>> seen; size_t free = 7000, cap = 7000; f64 drain = 0; u64 wrong = 0;       // drain: pieces a second the disk takes, 0 = at once
    f64 at = 0; void pass(f64 now) { if (drain > 0) { free = std::min(cap, free + (size_t)((now - at) * drain)); if ((now - at) * drain >= 1) at = now; } }
    size_t room() override { return free; }
    bool put(int f, u32 piece, const u8* d, size_t n) override { if (!free) return false; if (drain > 0) free--; auto& v = files[f]; auto& s = seen[f]; BF_ASSERT((u64)piece * PIECE + n <= v.size()); if (s[piece]++) wrong++; std::memcpy(&v[(size_t)piece * PIECE], d, n); return true; }
    void expect(int f, u64 size) { files[f].assign(size, 0); seen[f].assign((size + PIECE - 1) / PIECE, 0); }
};
const bool LOG = getenv("HAUL_LOG");
struct Pair {
    f64 told = 0; void log(const char* what) { if (LOG && now >= told + .5) { told = now; printf("      %-10s %6.1f s  %3d %%  line %.2f MB/s  asks %.2f  arrives %.2f  lost %u  room %zu\n", what, now, in.percent(), in.line() / 1e6, in.pace() / 1e6, in.speed() / 1e6, in.lost_n, box.free); } }
    HaulLine a, b; HaulOut out; HaulIn in; Shelf shelf; Box box; Pipe down, up; Rng r; f64 now = 100; bool match = false; f64 match_worst = 0, match_sum = 0; int match_n = 0, match_sent = 0; f64 next_match = 0; u64 pieces_out = 0; f64 clock = 5000;
    Pair(u64 seed, Way d, Way u) : r(seed) {
        Key sa{}, sb{}, pa, pb, psk{}; for (u8& x : sa) x = (u8)r.next(); for (u8& x : sb) x = (u8)r.next(); x25519_public(pa.data(), sa.data()); x25519_public(pb.data(), sb.data()); LinkKeys ka, kb;
        BF_ASSERT(link_keys(true, psk, sa, pa, pb, 1, 2, ka) && link_keys(false, psk, sb, pb, pa, 1, 2, kb)); a.start(ka); b.start(kb); down.w = d; up.w = u;
    }
    void step(f64 dt) {
        now += dt; u8 plain[PACKET_MAX], pk[PACKET_MAX]; box.pass(now);
        while (!up.q.empty() && up.q.top().at <= now) { const auto& d = up.q.top().d; const int n = a.open(d.data(), d.size(), plain); if (n > 0) BF_ASSERT(out.ask(now + clock, plain, (size_t)n)); up.q.pop(); }
        while (!down.q.empty() && down.q.top().at <= now) { const Fly& f = down.q.top(); if (f.match) { const f64 w = f.at - f.born; match_worst = std::max(match_worst, w); match_sum += w; match_n++; } else { const int n = b.open(f.d.data(), f.d.size(), plain); if (n > 0) BF_ASSERT(in.take(now, plain, (size_t)n, &box)); } down.q.pop(); }
        if (match && now >= next_match) { next_match = now + 1. / 60; u8 snap[700] = {}; down.send(now, r, snap, sizeof snap, true); match_sent++; }                    // a snapshot for this guest's friends, over the same line
        for (int i = 0; i < 200; i++) { const size_t n = out.next(now + clock, shelf, match, pk + HAUL_HEAD); if (!n) break; const size_t k = a.seal(pk, n); BF_ASSERT(k && k <= PACKET_MAX); down.send(now, r, pk, k); pieces_out++; }
        if (const size_t n = in.ask(now, &box, pk + HAUL_HEAD)) { const size_t k = b.seal(pk, n); BF_ASSERT(k && k <= PACKET_MAX); up.send(now, r, pk, k); }
    }
    bool right() const { for (auto& [f, v] : box.files) for (size_t i = 0; i < v.size(); i++) if (v[i] != byte_of(f, i)) return false; return !box.wrong; }
};
struct Case { const char* name; Way down, up; u64 bytes; bool match; f64 most, share; f64 match_ms; };     // most: seconds it may take. share: of the line it has to use at least. match_ms: how much longer than usual a packet of the match may take, the worst one and on average a third of it
void carry(const Case& c, u64 seed) {
    Pair p(seed, c.down, c.up); p.match = c.match; p.shelf.size = {4000000, 1500000000, c.bytes}; if (c.match) for (int i = 0; i < 200; i++) p.step(.002);
    const f64 t0 = p.now; p.in.measure(p.now); while (!p.in.measured() && p.now - t0 < 5) p.step(.0005);
    BF_ASSERT(p.in.measured()); const f64 t_measured = p.now - t0; const f32 line = p.in.line(); for (int i = 0; i < 1000; i++) p.step(.001);             // the player reads the question
    BF_ASSERT(p.shelf.reads == 0);                          // not a byte of a file before the click
    const f64 t1 = p.now; p.box.expect(0, 4000000); p.box.expect(2, c.bytes); p.in.want({{0, 4000000}, {2, c.bytes}}, p.now); p.match_worst = p.match_sum = 0; p.match_n = p.match_sent = 0; p.in.queue_most = 0;
    while (!p.in.complete() && p.now - t1 < c.most * 3 + 20) { p.step(.0005); p.log("line"); }
    const f64 took = p.now - t1, speed = (f64)(4000000 + c.bytes) / took, carries = std::min(HAUL_PACE, c.down.rate > 0 ? c.down.rate * PIECE / (PIECE + PIECE_HEAD + HAUL_HEAD + TAG + 46) : HAUL_PACE);
    printf("  %-44s measured %5.2f MB/s in %.2f s, then %5.1f MB in %6.2f s = %5.2f MB/s, %3.0f %% of the line; asked again %4.1f %%, came twice %.2f %%; longest queue %4.0f ms", c.name, line / 1e6, t_measured, (4e6 + c.bytes) / 1e6, took, speed / 1e6, 100 * speed / carries, 100. * p.in.lost_n / (f64)((4000000 + c.bytes) / PIECE), 100. * p.in.twice_n / (f64)((4000000 + c.bytes) / PIECE), p.in.queue_most * 1e3);
    if (c.match) printf("; the match waits %.1f ms longer, at worst %.0f, %.1f %% lost", (p.match_sum / std::max(1, p.match_n) - c.down.delay - c.down.jitter / 2) * 1e3, (p.match_worst - c.down.delay) * 1e3, 100. * std::max(0, p.match_sent - p.match_n) / std::max(1, p.match_sent));
    printf("\n"); fflush(stdout);
    BF_ASSERT(p.in.complete() && p.right() && p.in.percent() == 100); BF_ASSERT(took < c.most); BF_ASSERT(speed > carries * c.share);
    if (c.match) { BF_ASSERT(p.match_worst - c.down.delay - c.down.jitter < c.match_ms * 1e-3); BF_ASSERT(p.match_sum / p.match_n - c.down.delay - c.down.jitter / 2 < c.match_ms * .33e-3); }
    if (!c.match) BF_ASSERT((f64)p.pieces_out * PIECE < ((f64)(4000000 + c.bytes) * 1.08 + line * 1.5) / (1 - c.down.loss) + 1e6);              // hardly anything travels twice
    for (int i = 0; i < 2000; i++) p.step(.001);
    BF_ASSERT(p.in.complete() && p.right());                // nothing late does any harm
}
void lines(bool all) {
    auto ms = [](f64 mbit, f64 delay_ms, f64 loss = 0, f64 jitter_ms = 0, f64 queue = 250000) { return Way{mbit * 1e6 / 8, delay_ms / 1e3, loss, jitter_ms / 1e3, queue}; };
    const Case cs[] = {
        {"home network, 1 Gbit/s", ms(1000, .3), ms(1000, .3), 34000000, false, 3, .5, 0},
        {"Wi-Fi at home, 100 Mbit/s, 5 ms", ms(100, 5), ms(100, 5), 34000000, false, 6, .65, 0},
        {"the same beside a match", ms(100, 5), ms(100, 5), 34000000, true, 8, .45, 40},
        {"20 Mbit/s up, 15 ms", ms(20, 15), ms(20, 15), 34000000, false, 24, .7, 0},
        {"20 Mbit/s up, 15 ms, beside a match", ms(20, 15), ms(20, 15), 34000000, true, 36, .45, 60},
        {"5 Mbit/s up, 25 ms, beside a match", ms(5, 25), ms(10, 25), 8000000, true, 55, .4, 110},
        {"1 Mbit/s up, 40 ms, a router that keeps 2 s", ms(1, 40, 0, 0, 250000), ms(5, 40), 1000000, false, 75, .6, 0},
        {"50 Mbit/s, 1 % gets lost", ms(50, 20, .01), ms(50, 20, .01), 34000000, false, 14, .55, 0},
        {"50 Mbit/s, 8 % gets lost", ms(50, 20, .08), ms(50, 20, .08), 34000000, false, 25, .35, 0},
        {"50 Mbit/s, pieces overtake each other", ms(50, 20, .002, 25), ms(50, 20, .002, 25), 34000000, false, 14, .5, 0},
        {"100 Mbit/s, a router that keeps 20 packets", ms(100, 10, 0, 0, 24000), ms(100, 10), 34000000, false, 9, .4, 0},
        {"other side of the world, 30 Mbit/s, 150 ms", ms(30, 150, .002, 5), ms(30, 150, .002, 5), 34000000, false, 26, .45, 0},
    };
    int i = 0; for (const Case& c : cs) if (all || i < 100) { carry(c, 11 + (u64)i); i++; }
}
void promises() {                                           // "38 MB, about 10 seconds" has to be true before the click: the speed that was measured against what the line can do, on many lines of each kind
    const struct { const char* name; Way down, up; bool match; f64 off, most; } LINES[] = {     // off: how many of a hundred may promise less than half of the speed or more than the line has. most: seconds that measuring may take on average
        {"at home, 1 % lost, 30 ms", {0, .03, .01, .005}, {0, .03, .01, .005}, false, 1.5, 1.6}, {"100 Mbit/s, 5 ms, 1 % lost", {12.5e6, .005, .01, .002}, {12.5e6, .005, .01, .002}, false, 1.5, 1.2}, {"40 Mbit/s up, 20 ms, .3 % lost", {5e6, .02, .003, .003}, {12e6, .02, .003, .003}, false, 1.5, 1.2}, {"10 Mbit/s up, 20 ms, beside a match", {1.25e6, .02, .003, .003}, {5e6, .02, .003, .003}, true, 1.5, 1.2}, {"Wi-Fi, 3 % lost, 3 ms", {8e6, .003, .03, .006}, {8e6, .003, .03, .006}, false, 1.5, 1.2}};
    for (auto& l : LINES) {
        constexpr int N = 150; std::vector<f64> got; f64 took = 0, worst = 0; int low = 0, high = 0; const f64 carries = std::min(HAUL_PACE, l.down.rate > 0 ? l.down.rate * PIECE / (PIECE + PIECE_HEAD + HAUL_HEAD + TAG + 46) : HAUL_PACE) - (l.match ? 60. * 900 : 0);
        for (int k = 0; k < N; k++) { Pair p(5000 + (u64)k, l.down, l.up); p.match = l.match; if (l.match) for (int i = 0; i < 100; i++) p.step(.002); const f64 t0 = p.now; p.in.measure(p.now); while (!p.in.measured() && p.now - t0 < 5) p.step(.001); took += p.now - t0; const f64 share = p.in.line() / carries; got.push_back(share); low += share < .5; high += share > 1.4; worst = std::max(worst, p.match_worst - l.down.delay - l.down.jitter); }
        std::sort(got.begin(), got.end()); printf("  %-38s measured in %.2f s: %3.0f %% of what the line carries, the worst of a hundred %3.0f %%; less than half: %.1f of a hundred, too much: %.1f%s\n", l.name, took / N, 100 * got[N / 2], 100 * got[N / 100], 100. * low / N, 100. * high / N, l.match ? strf("; the match waits %.0f ms at worst", worst * 1e3).c_str() : ""); fflush(stdout);
        BF_ASSERT(100. * low / N <= l.off && 100. * high / N <= l.off && took / N < l.most);
    }
}
void breaks() {                                             // the line dies and comes back; what is here stays here
    Pair p(3, {4e6, .01, .002}, {4e6, .01}); p.shelf.size = {20000000}; p.box.expect(0, 20000000); p.in.measure(p.now); for (int i = 0; i < 2000; i++) p.step(.0005);
    p.in.want({{0, 20000000}}, p.now); while (p.in.percent() < 30) p.step(.0005);
    const u64 had = p.in.got(); p.up.dead = p.down.dead = true; for (int i = 0; i < 12000; i++) p.step(.001);
    BF_ASSERT(p.in.got() - had < 200000); const u64 mid = p.in.got(), out0 = p.pieces_out; p.up.dead = p.down.dead = false; f64 t = p.now; while (p.in.got() < mid + 100000 && p.now - t < 30) p.step(.001);
    printf("  a line that is dead for 12 s: %.1f s after it is back it goes on", p.now - t); BF_ASSERT(p.now - t < 3); while (!p.in.complete()) { p.step(.0005); p.log("after it"); BF_ASSERT(p.now - t < 40); }
    BF_ASSERT(p.right()); BF_ASSERT((f64)(p.pieces_out - out0) * PIECE < (f64)(20000000 - mid) * 1.1 + 5e5);
    // and with a new connection in the middle, as after a change of the way or of the room's keys
    Pair q(4, {9e6, .01}, {9e6, .01}); q.shelf.size = {20000000}; q.box.expect(0, 20000000); q.in.want({{0, 20000000}}, q.now); while (q.in.percent() < 50) q.step(.0005);
    const u64 half = q.in.got(); q.out = {}; while (!q.down.q.empty()) q.down.q.pop(); q.in.new_line(q.now); q.in.want({{0, 20000000}}, q.now); BF_ASSERT(q.in.got() == half); const u64 o0 = q.pieces_out; t = q.now; while (!q.in.complete()) { q.step(.0005); BF_ASSERT(q.now - t < 10); }
    BF_ASSERT(q.right() && (f64)(q.pieces_out - o0) * PIECE < (f64)(20000000 - half) * 1.1 + 3e5); printf("; a new connection in the middle costs nothing but what was in the air\n");
}
void left_out() {                                           // what is here already does not travel, whatever the line is like, and what was left out can be fetched afterwards
    Rng r(31); u64 travelled = 0, whole = 0; auto pieces = [](u64 b) { return (u32)((b + PIECE - 1) / PIECE); };
    for (int k = 0; k < 60; k++) {
        Pair p(100 + (u64)k, {12e6, .005, k % 4 == 3 ? .05 : 0, k % 3 == 1 ? .004 : 0}, {12e6, .005}); const u64 size = k % 6 ? 1 + r.next() % 3000000 : PIECE * (1 + r.next() % 900), small = 1 + r.next() % 50000; p.shelf.size = {small, size}; const u32 n = pieces(size);
        HaulIn::File f{1, size}, rest{1, size}; std::vector<u8> here(n, 0); const int ranges = (int)(r.next() % 14);
        for (int i = 0; i < ranges; i++) { const u32 a = r.next() % (n + 3), c = r.chance(.1f) ? ~0u - r.next() % 5 : r.next() % (n / 4 + 2); f.here.push_back({a, c}); for (u32 q = a; q < n && q - a < c; q++) here[q] = 1; }         // also on top of each other and past the end
        if (k == 7) { f.here = {{0, n}}; here.assign(n, 1); }
        auto weigh = [&](u8 which) { u64 b = 0; for (u32 q = 0; q < n; q++) if (here[q] == which) b += std::min<u64>(PIECE, size - (u64)q * PIECE); return b; }; const u64 ours = weigh(1), theirs = weigh(0);
        p.box.expect(0, small); p.box.expect(1, size); for (u32 q = 0; q < n; q++) if (here[q]) { p.box.seen[1][q] = 1; for (u64 at = (u64)q * PIECE; at < std::min(size, (u64)(q + 1) * PIECE); at++) p.box.files[1][at] = byte_of(1, at); }           // should one of them come after all, the box counts it as wrong
        p.in.want({{0, small}, f}, p.now, k % 2); BF_ASSERT(p.in.total() == small + theirs && p.in.got() == 0); f64 t = p.now; while (!p.in.complete()) { p.step(.0005); BF_ASSERT(p.now - t < 10); }
        BF_ASSERT(p.right() && p.in.got() == p.in.total() && (p.out.percent < 0) == (bool)(k % 2)); p.in.want({{0, small}, f}, p.now, k % 2); BF_ASSERT(p.in.complete()); travelled += p.in.total(); whole += small + size;
        for (int i = 0; i < 300; i++) p.step(.001);
        BF_ASSERT(p.right());
        // the other way round: the check sum did not fit, so we want what we had ourselves, too
        if (!ours) continue;
        u32 at = 0; for (u32 q = 0; q <= n; q++) if (q == n || here[q]) { if (q > at) rest.here.push_back({at, q - at}); at = q + 1; }
        for (u32 q = 0; q < n; q++) p.box.seen[1][q] = !here[q];
        for (u32 q = 0; q < n; q++) if (here[q]) for (u64 b = (u64)q * PIECE; b < std::min(size, (u64)(q + 1) * PIECE); b++) p.box.files[1][b] = 0;
        p.in.want({rest}, p.now); BF_ASSERT(p.in.total() == ours && !p.in.complete()); t = p.now; while (!p.in.complete()) { p.step(.0005); BF_ASSERT(p.now - t < 10); } for (int i = 0; i < 300; i++) p.step(.001); BF_ASSERT(p.right() && p.out.percent >= 0);
    }
    printf("  pieces that are here already: %.0f of %.0f MB travelled, and nothing of the rest\n", travelled / 1e6, whole / 1e6);
}
void slow_disks() {
    Pair p(5, {12e6, .005}, {12e6, .005}); p.shelf.size = {20000000}; p.shelf.slow = .3; p.box.expect(0, 20000000); p.in.want({{0, 20000000}}, p.now); f64 t = p.now; while (!p.in.complete()) { p.step(.0005); p.log("slow host"); BF_ASSERT(p.now - t < 15); } BF_ASSERT(p.right()); printf("  a host whose disk is slow: %.1f s", p.now - t);
    Pair q(6, {12e6, .005}, {12e6, .005}); q.shelf.size = {20000000}; q.box.expect(0, 20000000); q.box.cap = q.box.free = 3000; q.box.drain = 3000; q.box.at = q.now; q.in.want({{0, 20000000}}, q.now); t = q.now; while (!q.in.complete()) { q.step(.0005); q.log("slow guest"); BF_ASSERT(q.now - t < 20); }
    BF_ASSERT(q.right()); printf("; a guest whose disk takes 3.5 MB/s: %.1f s, %u pieces asked for twice\n", q.now - t, q.in.lost_n); BF_ASSERT(q.in.lost_n < 900);
}
void two_guests() {                                         // both share what the host gives away
    Pair p(7, {}, {}), q(8, {}, {}); p.shelf.size = q.shelf.size = {30000000}; p.box.expect(0, 30000000); q.box.expect(0, 30000000); p.out.most(HAUL_PACE / 2); q.out.most(HAUL_PACE / 2); p.in.want({{0, 30000000}}, p.now); q.in.want({{0, 30000000}}, q.now); const f64 t = p.now;
    while (!p.in.complete() || !q.in.complete()) { p.step(.0005); q.step(.0005); p.log("one of two"); BF_ASSERT(p.now - t < 6); } BF_ASSERT(p.right() && q.right()); printf("  two guests at once: 30 MB each in %.1f s\n", p.now - t);
}
void seals() {                                              // nobody who does not have the keys of this connection can say anything
    Pair p(9, {}, {}); u8 pk[PACKET_MAX], out[PACKET_MAX]; Rng r(1); std::vector<std::vector<u8>> tape;
    for (int i = 0; i < 6000; i++) { const size_t n = 1 + r.next() % HAUL_PLAIN; std::vector<u8> plain(n); for (u8& x : plain) x = (u8)r.next(); std::memcpy(pk + HAUL_HEAD, plain.data(), n); const size_t k = p.a.seal(pk, n); BF_ASSERT(k == n + HAUL_HEAD + TAG); tape.emplace_back(pk, pk + k);
        if (r.chance(.5f)) { auto bad = tape.back(); bad[r.next() % bad.size()] ^= (u8)(1 << r.next() % 8); BF_ASSERT(p.b.open(bad.data(), bad.size(), out) == -1); }
        if (r.chance(.2f)) { auto cut = tape.back(); cut.resize(r.next() % cut.size()); BF_ASSERT(p.b.open(cut.data(), cut.size(), out) == -1); }
        BF_ASSERT(p.a.open(pk, k, out) == -1); if (i % 7 == 3) continue;                    // one's own packet played back; and some get lost
        BF_ASSERT(p.b.open(pk, k, out) == (int)n && !std::memcmp(out, plain.data(), n)); BF_ASSERT(p.b.open(pk, k, out) == -1); const auto& old = tape[r.next() % tape.size()]; if (tape.size() > 6000 || (i % 7 != 3 && &old != &tape.back() && (&old - tape.data()) % 7 != 3)) BF_ASSERT(p.b.open(old.data(), old.size(), out) == -1); }
    BF_ASSERT(p.b.open(tape[3].data(), tape[3].size(), out) == -1);                         // too old, whether it came or not
    BF_ASSERT(p.b.open(tape[5995].data(), tape[5995].size(), out) >= -1); Pair q(10, {}, {}); BF_ASSERT(q.b.open(tape[1].data(), tape[1].size(), out) == -1); BF_ASSERT(!p.a.seal(pk, HAUL_PLAIN + 1)); printf("  seal: changed, cut, repeated, played back and foreign packets are thrown away\n");
}
void nonsense() {                                           // both sides read whatever the other one makes up, and nothing leaves the frame that was agreed on
    Rng r(21); int refused = 0;
    struct Watch final : HaulSource { std::string t; u64 asked = 0; const std::string& list() const override { return t; } int read(int f, u32 p, u8* o) override { asked++; if (f > 3 || p > 1000) return -1; std::memset(o, 1, PIECE); return (int)PIECE; } } src;
    for (int k = 0; k < 4000; k++) { HaulOut o; f64 now = 10; for (int i = 0; i < 12; i++) { u8 b[1300]; const size_t n = 1 + r.next() % 1175; for (size_t j = 0; j < n; j++) b[j] = (u8)r.next(); if (r.chance(.8f)) b[0] = HAUL_ASK; if (r.chance(.6f) && n > ASK_HEAD) b[8] = (u8)((n - ASK_HEAD) / 7); refused += !o.ask(now, b, n); u8 out[PACKET_MAX]; for (int j = 0; j < 40; j++) { const size_t m = o.next(now, src, false, out); BF_ASSERT(m <= HAUL_PLAIN); now += .001; } BF_ASSERT(o.wake_at(now) >= now); } }
    struct Strict final : HaulSink { std::set<std::pair<int, u32>> got; size_t room() override { return 500; } bool put(int f, u32 p, const u8*, size_t n) override { BF_ASSERT((f == 1 && p < 35 && n == (p == 34 ? 40000 - 34 * PIECE : PIECE)) || (f == 4 && p == 0 && n == 10)); BF_ASSERT(got.insert({f, p}).second); return true; } };
    int taken = 0; for (int k = 0; k < 3000; k++) { HaulIn in; Strict box; f64 now = 50; in.want({{1, 40000}, {4, 10}}, now); u8 q[PACKET_MAX]; std::vector<u16> asked; for (int i = 0; i < 60; i++) { now += .004; if (const size_t n = in.ask(now, &box, q)) { u16 no; std::memcpy(&no, q + 2, 2); asked.push_back(no); }
        u8 b[1300]; size_t n = 1 + r.next() % 1175; for (size_t j = 0; j < std::min<size_t>(n, 40); j++) b[j] = (u8)r.next(); if (n >= PIECE_HEAD && r.chance(.9f)) { b[0] = HAUL_PIECE; b[2] = r.chance(.6f) ? 1 : r.chance(.5f) ? 4 : (u8)r.next(); u32 piece = r.chance(.9f) ? r.next() % 40 : (u32)r.next(); std::memcpy(b + 3, &piece, 4); if (!asked.empty()) std::memcpy(b + 7, &asked[r.next() % asked.size()], 2); if (r.chance(.7f)) n = PIECE_HEAD + (b[2] == 4 ? 10 : piece == 34 ? 40000 - 34 * PIECE : PIECE); }
        in.take(now, b, n, &box); BF_ASSERT(in.got() <= in.total()); } taken += (int)box.got.size(); }
    printf("  nonsense: %d of 48000 made-up questions refused, %d made-up pieces that fitted a question were taken, none outside of what was asked for\n", refused, taken); BF_ASSERT(refused > 300 && taken > 3000);
}
} // namespace
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0);
    const std::string only = argc > 1 ? argv[1] : ""; auto run = [&](const char* n, auto f) { if (only.empty() || only == n) f(); };
    run("seals", [] { seals(); }); run("nonsense", [] { nonsense(); }); run("lines", [] { lines(true); }); run("promises", [] { promises(); }); run("breaks", [] { breaks(); }); run("left", [] { left_out(); }); run("disks", [] { slow_disks(); }); run("two", [] { two_guests(); }); puts("haul ok"); return 0;
}
