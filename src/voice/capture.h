// Black Friday - what happens to our own voice before it is sent: any microphone in, equally loud and clean speech out. No device, no thread, no network in here, so tests can feed it.
#pragma once
#include "voice/again.h"
namespace bf::voice {
constexpr int MIC_RATE = 48000;                             // what the microphone delivers
constexpr f32 BEFORE_S = .15f, AFTER_S = .15f;              // so much from before the key went down is sent as well, and so much after it came up
class Cleaner {                                             // takes away what is always there: a fan, hiss, hum. What comes out is STEP samples late
public:
    void step(const f32* in, f32* out);                     // STEP samples each
    f32 before_db = -120;                                   // how loud it was before that, 250 to 3500 Hz
private:
    static constexpr int SPAN = 2 * STEP, BINS = STEP + 1, PARTS = 8;                             // 20 ms at a time, 50 Hz apart; the quietest moments of the last PARTS * .2 s are the background
    f32 old[STEP] = {}, rest[STEP] = {}, soft[BINS] = {}, low[BINS] = {}, lows[PARTS][BINS] = {}, back[BINS] = {}, was[BINS] = {}; int n = 0, part = 0, parts = 0; bool begun = false;
};
class Floor {                                               // the quietest moments of the last two seconds: that is the background
public:
    f32 db = -62; void add(f32 v) { now = n ? std::min(now, v) : v; if (++n < 12) return; low[at++ & 15] = now; n = 0; f32 m = now; for (int i = 0; i < std::min(at, 16); i++) m = std::min(m, low[i]); db += (m + 3 - db) * (m + 3 < db ? .6f : .12f); }
private:
    f32 low[16] = {}, now = 0; int n = 0, at = 0;
};
class Capture {
public:
    enum Mode : u8 { Off, Gate, Key };                      // nobody talks; the line is open and the gate decides; the key is held: everything goes out
    struct Pack { f32 pcm[PACK]; bool first = false, last = false, empty = false; };                  // empty: only says that this was the end
    void feed(const f32* x, int n, Mode mode, f32 gain, f64 now = 0);                                   // MIC_RATE, one channel. gain: the player's own slider. now: when the last of it was heard
    std::vector<Pack> out;                                  // finished packets, whoever feeds takes them away
    bool sending() const { return on; } f32 level() const { return meter; }           // level: 0..1, how loud we are right now, for the picture
    f32 gain_db() const { return agc_db; } f32 floor_db() const { return quiet.db; } bool speech() const { return heard; }
    f32 ears = 0;                                           // how loud our own loudspeakers are right now, 0..1. Without headphones the microphone hears them, too: how much of it is learned, and the gate opens only for what is louder than that. Or the others would get their own voices back
    f32 across = -120;                                      // how loud a friend in the same room arrives at our microphone, in dB; the talkers find out (Talker::across). He has a radio of his own, so the gate does not open for him
    Before* note = nullptr;                                 // what the microphone hears is written down here, for the talkers (talker.h)
    f32 leak_db() const { return leak; } const Again& round() const { return loop; }                    // round: whether our own voice comes back out of a friend's loudspeakers in the same room
    void reset() { const f32 a = agc_db, l = loud_db, o = own_db; const bool k = learned; Before* const b = note; *this = Capture{}; agc_db = a; loud_db = l; own_db = o; learned = k; note = b; }              // how loud this player speaks is still true the next time
private:
    void step(const f32* x, Mode mode, f32 gain, f64 now); void judge(const f32* x, f32 in_db); f32 echo(); bool even(); void push(const f32* x, int n); void finish();
    struct Biquad { f32 b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0; f32 run(f32 x) { const f32 y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; } } hp[2];
    bool ready = false; f32 taps[96] = {}, line[96 + 4096] = {}; int have = 0, phase = 0;             // from 48 to 12 kHz
    f32 small[STEP] = {}; int small_n = 0; f32 hist[360] = {};                                        // hist: the last 30 ms, for finding the pitch
    static constexpr int PAST = 48, SURELY = 22, GONE = 36, HALVES = 24; Cleaner cleaner; f32 played[PAST], heard_db[PAST], gap = 99, gaps[HALVES], leak = -8; int echo_at = 0, gap_n = 0, gap_at = 0;         // the last .4 s of the loudspeakers and of the microphone (what was played SURELY steps ago has arrived by now, however slow the devices are); the smallest distance between them in the last twelve seconds with sound
    Printer hears, says; Before said; Again loop{{8, .54f, 40, .008f}}; f32 same_room = 0; bool back = false;                                  // what we sent a moment ago, and whether it is all the microphone hears now
    Floor quiet, rough; f32 lately[10] = {}, block = 0, last_db = -120; int lately_n = 0, block_n = 0; bool level_same = true;       // the last half second, 50 ms at a time
    bool heard = false; int voiced_run = 0; f32 since = 9, open_for = 0;
    f32 agc_db = 12, loud_db = -40, own_db = -90, limit = 1, hush = 1, meter = 0; bool learned = false;
    static constexpr int RING = (int)(BEFORE_S * RATE / STEP) + 1; f32 ring[RING][STEP] = {}; f32 ring_db[RING] = {}; int ring_at = 0, ring_n = 0;
    bool on = false, fresh = true; Pack pack; int fill = 0; f32 tail = 0;
};
} // namespace bf::voice
