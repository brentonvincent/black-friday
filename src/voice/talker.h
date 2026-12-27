// Black Friday - somebody else's voice on our side. Packets come in whenever the line lets them; sound goes out without a gap, a little later, and sounds like a walkie-talkie.
// Two threads: whoever has a packet calls take() (one at a time), the sound thread calls play(). They never wait for each other, and play() never allocates.
#pragma once
#include "voice/again.h"
#include <atomic>
namespace bf::voice {
// A packet on the wire: four bytes of head, the beginning of the packet before it once more, then this one.
//   0  low three bits 0 = a voice (the messages of a match have other numbers there) | player << 3, the host writes it | FIRST | LAST | EARLY
//   1  number u16, counts up with every 40 ms that are sent
//   3  how many bytes of the packet before stand in front, low six bits | version << 6
constexpr size_t HEAD = 4, MOST = 132; constexpr u8 FIRST = 32, LAST = 64, EARLY = 128, VERSION = 1;          // EARLY: was waiting when the key went down, so it says nothing about how even the line is
struct Heard { u32 packets = 0, lost = 0, mended = 0, late = 0; f32 wait_ms = 0, cushion_ms = 0, seconds = 0; };          // mended: lost, but the next one brought its rough copy. late: came when its moment was over. wait: from coming in to being heard
class Radio {                                               // the sound of it: narrow, pressed, a bit of grit; a click and a breath of static at both ends
public:
    void run(const f32* x, int n, f32* out);                // n samples at 12 kHz in, 4 n at 48 kHz out
    int tail(f32* out, int most); void key(bool down);      // key: starts the click and the static. tail: what still sounds after the voice, 0 = quiet
    void reset() { *this = Radio{}; }
private:
    void prepare(); f32 dress(f32 x); f32 noise() { dice = dice * 1664525u + 1013904223u; return (f32)(i32)dice / 2147483648.f; }
    struct Biquad { f32 b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0; f32 run(f32 x) { const f32 y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; } } hp, peak, lp[2], air[2];
    bool ready = false; f32 up[4][24] = {}, hist[24] = {}, env = 0, burst = 0, burst_fall = 1, tick = 0; int tick_n = 0; u32 dice = 7;
};
class Talker {
public:
    const Before* note = nullptr;                           // what our own microphone has heard lately (Capture::note). What we have heard a moment ago is not played again
    std::atomic<bool> aloud{false};                         // we have no headphones on: our own microphone hears our loudspeakers
    void take(const u8* d, size_t n, f64 at);               // at: when it came in
    f32 play(f32* add, int n, f64 now, f32 gain);           // adds n samples at 48 kHz; now: when the first of them will be heard, on the clock of `at`. Returns how loud the voice is, 0..1
    bool talking() const { return busy.load(std::memory_order_relaxed); } f32 across() const { return beside.load(std::memory_order_relaxed); } f32 level() const { return bar.load(std::memory_order_relaxed); }
    Heard heard() const; void hush() { stop.store(true, std::memory_order_relaxed); }        // hush: forget what is waiting (muted, or somebody else has this place now)
private:
    struct Slot { f64 at = 0; u16 number = 0; u8 flags = 0, copy = 0, n = 0; u8 d[MOST]; };
    static constexpr u32 IN = 32, KEEP = 32;
    Slot in[IN]; std::atomic<u32> put{0}, got{0}; std::atomic<bool> busy{false}, stop{false}; std::atomic<f32> beside{-120}; std::atomic<f32> bar{0};
    std::atomic<u32> n_packets{0}, n_lost{0}, n_mended{0}, n_late{0}; std::atomic<f32> s_wait{0}, s_cushion{0}, s_seconds{0};
    // the sound thread's own
    void collect(f64 now); void next(f64 now); int stretch(const f32* x, int n, int by, f32* out); void quit(bool rest);
    Slot keep[KEEP]; bool have[KEEP] = {}; enum { Idle, Filling, Playing } state = Idle; u16 want = 0, newest = 0; f64 begin_at = 0; int dry = 0; bool ending = false;
    f64 fast[2] = {1e18, 1e18}; int fast_n = 0; f64 zero_at = 0; u16 zero = 0; f32 cushion = .030f, holes = 0;     // fast: the quickest packet of the last seconds, as seconds between its number and its coming. holes: 0..1, whether packets got lost lately
    Printer hears; Again again; f32 turned = 1, mine = 0, next_to = -120; void once(f32* x, int n, f64 now);              // mine: 0..1, whether what comes back is our own voice. next_to: a friend in the same room, and how loud he arrives at our microphone
    Decoder codec; Radio radio; f32 fifo[(PACK + 200) * 4] = {}; int fifo_n = 0, fifo_at = 0; f32 loud = 0;
};
} // namespace bf::voice
