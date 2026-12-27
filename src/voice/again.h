// Black Friday - recognises what was there a moment ago. A friend without headphones sends us our own voice back; two players in one room hear each other through the air and then once more over the
// radio; a voice from the friend's loudspeakers gets into our microphone and goes round and round until it howls. All three are the same thing: what comes now has been there before, only duller, louder
// or quieter. Compared is which of ten pitch ranges are strong, a hundred times a second. The sound of a room, the codec and a second clock change little about that, and two people who talk at the same
// time are hardly ever alike for long (measured: in 56 minutes of two people talking at once never for a whole .4 s, and a real echo is found after 1.2 s of speech).
#pragma once
#include "voice/codec.h"
#include <atomic>
#include <cmath>
#include <cstring>
namespace bf::voice {
constexpr int STEP = 120, RANGES = 10;                      // 10 ms at our own rate, the pace at which everything is judged
struct Print { f32 r[RANGES] = {}, db = -120; bool loud = false, own = false; }; // 10 ms of sound: every pitch range against its usual share, and how loud it is, 250 to 3500 Hz, in dB. loud: not just the noise behind it. own: this was the player himself, close to his microphone and on the air
class Printer {
public:
    Print next(const f32* x);                               // STEP samples; nullptr = silence
private:
    f32 old[STEP] = {}, mean[RANGES] = {}, top = -60; bool begun = false;
};
class Before {                                              // the last seconds of one sound, as prints. One thread writes, others may read
public:
    static constexpr u32 KEEP = 256;
    Before() = default; Before(const Before& o) { *this = o; }
    Before& operator=(const Before& o) { std::memcpy(ring, o.ring, sizeof ring); n.store(o.n.load()); zero.store(o.zero.load()); return *this; }
    void add(const Print& p, f64 now);                      // now: when its last sample was heard
    u32 count() const { return n.load(std::memory_order_acquire); } const Print& at(u32 k) const { return ring[k % KEEP]; }
    i64 when(f64 now) const { return (i64)std::floor((now - zero.load(std::memory_order_relaxed)) * 100 + .5); }                       // the number of the print that was made then. May lie before the first or after the last one
private:
    Print ring[KEEP]; std::atomic<u32> n{0}; std::atomic<f64> zero{-1e9};
};
class Again {
public:
    struct How { int from = 5; f32 yes = .60f; int run = 40; f32 pace = .008f; };         // the shortest way in hundredths; how alike it must be, for so many hundredths in a row; how fast the comparison forgets
    How how; Again() = default; explicit Again(const How& h) : how(h) {}
    static constexpr int TO = 99;                           // so many hundredths of a second ago, at most
    void now(const Print& p, const Before& b, i64 at);      // at: the number of the print in b that belongs to this moment
    bool only(f32 more_db = 5) const { return known > 0 && print_db < expect + more_db; }                                            // what we hear is nothing but what was there before
    bool sure() const { return known > 0; } f32 most_db() const { return known > 0 ? expect : -120.f; }                              // there is such an echo at the moment; how loud it can be right now
    const Print* past(const Before& b, i64 at) const;       // what it is a copy of, right now; nullptr: nothing
    f32 like() const { return best; } int lag() const { return known > 0 ? where : best_at; } f32 louder_db() const { return louder; }
private:
    f32 both[TO + 1] = {}, then[TO + 1] = {}, here = 0, best = 0, louder = 0, expect = -120, print_db = -120, known = 0, doubt = 0; int best_at = 0, where = 0, sums = 0, run = 0, seen = 0; f32 sum = 0;
};
} // namespace bf::voice
