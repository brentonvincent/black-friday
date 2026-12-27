#include "voice/again.h"
#include "voice/fft.h"
namespace bf::voice {
namespace {
constexpr f32 STILL = .32f, KEEP_S = 300.f, DOUBT_S = .8f, FALL_DB = 1.2f;       // below that we begin to doubt, and after so long we give up; so long without anything to compare we still remember; a room swallows an echo this fast, in 10 ms
constexpr int FIRST = 45;                                   // not sure of anything before there was so much to compare
}
Print Printer::next(const f32* x) {
    static const Fft fft(2 * STEP); static const std::array<f32, 2 * STEP> win = [] { std::array<f32, 2 * STEP> w; for (int i = 0; i < 2 * STEP; i++) w[(size_t)i] = .5f - .5f * std::cos(TAU * ((f32)i + .5f) / (2 * STEP)); return w; }();
    constexpr int EDGES[RANGES + 1] = {5, 8, 11, 14, 18, 23, 29, 36, 45, 56, 70}; static constexpr f32 QUIET[STEP] = {}; if (!x) x = QUIET;           // 50 Hz apart
    Cpx a[2 * STEP], b[2 * STEP]; for (int i = 0; i < STEP; i++) { a[i] = {old[i] * win[(size_t)i], 0}; a[STEP + i] = {x[i] * win[(size_t)(STEP + i)], 0}; } std::memcpy(old, x, sizeof old); fft.run(b, a);
    Print p; f32 v[RANGES], all = 0, most = -120, level = 0; for (int r = 0; r < RANGES; r++) { f32 e = 0; for (int k = EDGES[r]; k < EDGES[r + 1]; k++) e += b[k].r * b[k].r + b[k].i * b[k].i; e /= STEP * STEP * .75f; all += e; v[r] = 10 * std::log10(e + 1e-12f); most = std::max(most, v[r]); }
    p.db = 10 * std::log10(all + 1e-12f); top = most > top ? most : std::max(-75.f, top - .03f); p.loud = most > top - 26;                              // top falls by 3 dB a second
    for (f32& u : v) { u = std::max(u, top - 40); level += u / RANGES; }
    if (p.loud) for (int r = 0; r < RANGES; r++) { const f32 u = v[r] - level; mean[r] += (u - mean[r]) * (begun ? .0125f : 1.f); p.r[r] = clampf(u - mean[r], -15, 15); }
    begun = begun || p.loud; return p;
}
void Before::add(const Print& p, f64 now) {
    const u32 k = n.load(std::memory_order_relaxed); ring[k % KEEP] = p; const f64 z = now - k * .01, was = zero.load(std::memory_order_relaxed);
    zero.store(std::fabs(z - was) > .15 ? z : was + (z - was) * .02, std::memory_order_relaxed); n.store(k + 1, std::memory_order_release);              // a device delivers in bursts, the numbers go on evenly
}
void Again::now(const Print& p, const Before& b, i64 at) {
    const f32 K = how.pace; const int from = how.from; constexpr f32 SMALL = 60; f32 e = 0; for (f32 v : p.r) e += v * v; here += (e - here) * K; best = 0; best_at = 0; print_db = p.db;
    const i64 end = b.count(), first = std::max<i64>(0, end - (i64)Before::KEEP + 4); const int low = known > 0 ? std::max(from, where - 4) : from, high = known > 0 ? std::min(TO, where + 4) : TO;
    auto was = [&](int d) -> const Print* { const i64 k = at - d; return k >= first && k < end ? &b.at((u32)k) : nullptr; };
    for (int d = from; d <= TO; d++) {
        f32 s = 0, w = 0; if (const Print* q = was(d)) for (int r = 0; r < RANGES; r++) { s += p.r[r] * q->r[r]; w += q->r[r] * q->r[r]; }
        both[d] += (s - both[d]) * K; then[d] += (w - then[d]) * K; if (d >= low && d <= high) { const f32 l = both[d] / std::sqrt((here + SMALL) * (then[d] + SMALL)); if (l > best) { best = l; best_at = d; } }
    }
    expect = std::max(-120.f, expect - FALL_DB); known = std::max(0.f, known - .01f);
    seen += p.loud; run = best > how.yes ? run + 1 : 0; if (known > 0 ? best > how.yes : run >= how.run && seen >= FIRST) { if (known <= 0) { where = best_at; sum = 0; sums = 0; doubt = 0; } else where += best_at > where ? 1 : best_at < where ? -1 : 0; known = KEEP_S; }
    if (known <= 0) return;
    f32 ref = -120; bool loud = false; for (int d = std::max(from, where - 2); d <= std::min(TO, where + 2); d++) if (const Print* q = was(d)) { ref = std::max(ref, q->db); loud = loud || q->loud; }
    if (p.loud && loud) {                                   // how much louder it comes back than it was. Mostly from below: somebody may be talking on top of it
        const f32 more = p.db - ref; if (best > .4f || !sums) { if (sums < 30) { sum += more; louder = sum / (f32)++sums; } else louder += (more - louder) * (more < louder ? .03f : .008f); }
        doubt = best < STILL ? doubt + .01f : std::max(0.f, doubt - .02f); if (doubt > DOUBT_S) { known = 0; doubt = 0; run = 0; expect = -120; return; }
    }
    expect = std::max(expect, ref + louder);
}
const Print* Again::past(const Before& b, i64 at) const { const i64 k = at - where, end = b.count(); return known > 0 && k >= std::max<i64>(0, end - (i64)Before::KEEP + 4) && k < end ? &b.at((u32)k) : nullptr; }
} // namespace bf::voice
