#include "voice/talker.h"
#include "core/math.h"
namespace bf::voice {
namespace {
constexpr auto RLX = std::memory_order_relaxed; constexpr auto ACQ = std::memory_order_acquire; constexpr auto REL = std::memory_order_release;
constexpr f32 SPARE_S = .010f, LEAST_S = .012f, PATCH_S = .036f, MOST_S = .20f;            // what the cushion holds on top of the unevenness of the line; its limits. PATCH: on a line that loses packets the next one has to be there in time, it brings the copy of the lost one
constexpr int GIVE_UP = 6;                                  // so many packets in a row that did not come (a quarter of a second), and the transmission is over
f32 likeness(const f32* a, const f32* b, int n) { f32 s = 0, x = 1e-9f, y = 1e-9f; for (int i = 0; i < n; i++) { s += a[i] * b[i]; x += a[i] * a[i]; y += b[i] * b[i]; } return s / std::sqrt(x * y); }
}

// ================================================================ the sound of a walkie-talkie ================================================================
void Radio::key(bool down) { prepare(); burst = down ? .050f : .085f; burst_fall = down ? .99925f : .99965f; tick = .30f; tick_n = 0; }
f32 Radio::dress(f32 x) {
    x = peak.run(hp.run(x)); const f32 a = std::fabs(x); env += (a - env) * (a > env ? .012f : .0006f); x *= env > .05f ? std::pow(env / .05f, -.45f) : 1.f;                   // loud and quiet come closer together
    const f32 d = x * 5.5f; x = (d + .10f * d * d / (1 + std::fabs(d))) / (1 + std::fabs(d)) * .30f;                                                       // pressed into a small loudspeaker
    f32 s = noise() * (.0035f + .010f * std::min(1.f, env * 6)); if (burst > 1e-4f) { s += noise() * burst * 2.2f; burst *= burst_fall; } if (tick > 1e-3f) { s += tick * std::sin((f32)tick_n * .23f) * .5f; tick *= .985f; tick_n++; }
    return lp[1].run(lp[0].run(x + air[1].run(air[0].run(s))));
}
void Radio::prepare() {
    if (ready) return;
    ready = true; f32 h[96], sum = 0; for (int i = 0; i < 96; i++) { const f32 t = (f32)i - 47.5f, w = .5f + .5f * std::cos(TAU * t / 97); sum += h[i] = w * std::sin(TAU * 5000 / 48000 * t) / (PI * t); } for (int i = 0; i < 96; i++) up[i % 4][i / 4] = h[i] / sum * 4;
    auto low = [](Biquad& b, f32 f, f32 q) { const f32 w = TAU * f / 48000, a = std::sin(w) / (2 * q), c = std::cos(w), a0 = 1 + a; b.b0 = b.b2 = (1 - c) / 2 / a0; b.b1 = (1 - c) / a0; b.a1 = -2 * c / a0; b.a2 = (1 - a) / a0; };
    auto high = [](Biquad& b, f32 f, f32 q) { const f32 w = TAU * f / 48000, a = std::sin(w) / (2 * q), c = std::cos(w), a0 = 1 + a; b.b0 = b.b2 = (1 + c) / 2 / a0; b.b1 = -(1 + c) / a0; b.a1 = -2 * c / a0; b.a2 = (1 - a) / a0; };
    high(hp, 340, .9f); low(lp[0], 3500, .60f); low(lp[1], 3700, 1.2f); high(air[0], 900, .7f); low(air[1], 3200, .7f);
    { const f32 A = std::pow(10.f, 7.f / 40), w = TAU * 2100 / 48000, a = std::sin(w) / (2 * .8f), c = std::cos(w), a0 = 1 + a / A; peak.b0 = (1 + a * A) / a0; peak.b1 = -2 * c / a0; peak.b2 = (1 - a * A) / a0; peak.a1 = -2 * c / a0; peak.a2 = (1 - a / A) / a0; }
}
void Radio::run(const f32* x, int n, f32* out) {
    prepare();
    for (int i = 0; i < n; i++) { std::memmove(hist + 1, hist, sizeof hist - sizeof(f32)); hist[0] = x[i]; for (int p = 0; p < 4; p++) { f32 s = 0; for (int k = 0; k < 24; k++) s += up[p][k] * hist[k]; *out++ = dress(s); } }
}
int Radio::tail(f32* out, int most) { if (!ready || (burst <= 1e-3f && tick <= 1e-3f)) return 0; for (int i = 0; i < most; i++) out[i] = dress(0); return most; }

// ================================================================ from the line to the ear ================================================================
void Talker::take(const u8* d, size_t n, f64 at) {
    if (n < HEAD || n > HEAD + MOST || (d[0] & 7) || d[3] >> 6 != VERSION || HEAD + (size_t)(d[3] & 63) > n) return;
    const u32 p = put.load(RLX); if (p - got.load(ACQ) >= IN) return;                       // nobody listens
    Slot& s = in[p % IN]; s.at = at; s.number = (u16)(d[1] | d[2] << 8); s.flags = d[0]; s.copy = d[3] & 63; s.n = (u8)(n - HEAD); std::memcpy(s.d, d + HEAD, s.n); put.store(p + 1, REL);
}
Heard Talker::heard() const { Heard h; h.packets = n_packets.load(RLX); h.lost = n_lost.load(RLX); h.mended = n_mended.load(RLX); h.late = n_late.load(RLX); h.wait_ms = s_wait.load(RLX) * 1000; h.cushion_ms = s_cushion.load(RLX) * 1000; h.seconds = s_seconds.load(RLX); return h; }

void Talker::collect(f64 now) {
    for (u32 g = got.load(RLX); g != put.load(ACQ); got.store(++g, REL)) {
        const Slot& s = in[g % IN]; const bool end = s.flags & LAST && s.n == s.copy; int ahead = (i16)(s.number - want);
        if (state != Idle && (ahead < -100 || ahead >= (int)KEEP - 1)) { quit(false); }      // he began to count anew
        if (state == Idle) { if (end) continue; state = Filling; want = newest = zero = s.number; zero_at = s.at; fast[0] = fast[1] = 1e18; fast_n = 0; begin_at = s.at + (s.flags & EARLY ? 0.f : cushion + SPARE_S); dry = 0; std::memset(have, 0, sizeof have); codec.reset(); ahead = 0; }
        n_packets.fetch_add(1, RLX);
        if (ahead < 0) { if (state == Filling && ahead > -8) want = s.number; else { n_late.fetch_add(1, RLX); if (!(s.flags & EARLY)) cushion = std::min(MOST_S, cushion + .015f); continue; } }
        keep[s.number % KEEP] = s; have[s.number % KEEP] = true; if ((i16)(s.number - newest) > 0) newest = s.number;
        if (s.flags & EARLY || end) continue;
        const f64 took = s.at - zero_at - (i16)(s.number - zero) * (f64)PACK_S; if (++fast_n > 60) { fast_n = 0; fast[1] = fast[0]; fast[0] = 1e18; } fast[0] = std::min(fast[0], took);
        const f32 slow = (f32)(took - std::min(fast[0], fast[1])); cushion = clampf(slow > cushion ? cushion + (slow - cushion) * .7f : cushion + (slow - cushion) * .008f, holes > .2f ? PATCH_S : LEAST_S, MOST_S); holes *= .993f;
    }
    if (state == Filling && now >= begin_at) { state = Playing; radio.key(true); }
    s_cushion.store(cushion, RLX);
}
// Longer or shorter without changing the pitch: one period of the voice is left out, or said twice. Returns the new length. by: how many samples would be right, negative = shorter.
int Talker::stretch(const f32* x, int n, int by, f32* out) {
    constexpr int WIN = 120, FADE = 90; f32 e = 0; for (int i = 0; i < n; i++) e += x[i] * x[i];
    int lag = 0; f32 best = -1, like[173]; for (int l = 32; l <= 172; l++) { like[l] = likeness(x, x + l, WIN); if (like[l] > best) { best = like[l]; lag = l; } }
    const bool silent = e / (f32)n < 1.6e-5f; if (silent && by < -60) lag = std::min(-by, n - FADE - 60);                                                          // nothing is said: the whole pause can go
    else if (by < -300) for (int l = 124; l > lag; l--) if (like[l] > best - .05f) { lag = l; break; }                                                              // far behind: two periods of a high voice at once, a quarter faster than spoken
    if ((best < .5f && !silent) || lag > std::abs(by) + 24) { std::memcpy(out, x, sizeof(f32) * (size_t)n); return n; }
    auto blend = [&](const f32* a, const f32* b, f32* o) { for (int i = 0; i < FADE; i++) { const f32 t = .5f - .5f * std::cos(PI * ((f32)i + .5f) / FADE); o[i] = a[i] + (b[i] - a[i]) * t; } };
    if (by < 0) { blend(x, x + lag, out); std::memcpy(out + FADE, x + lag + FADE, sizeof(f32) * (size_t)(n - lag - FADE)); return n - lag; }
    std::memcpy(out, x, sizeof(f32) * (size_t)lag); blend(x + lag, x, out + lag); std::memcpy(out + lag + FADE, x + FADE, sizeof(f32) * (size_t)(n - FADE)); return n + lag;
}
// What our own microphone has heard a moment ago. Our own voice, out of a friend's loudspeakers and back to us: nobody wants to hear that. A friend in the same room, first through the air and then over the
// radio: with headphones on we may not have heard him, so he is only turned down. Without them we have, and once more would be an echo that goes into the microphones again.
void Talker::once(f32* x, int n, f64 now) {
    if (!note) return;
    for (int i = 0; i + STEP <= n; i += STEP) {
        const i64 at = note->when(now + (f64)i / RATE); again.now(hears.next(x + i), *note, at); const Print* q = again.past(*note, at); if (q && q->loud) { mine += ((q->own ? 1.f : 0.f) - mine) * .06f; if (mine < .5f) next_to = std::max(q->db, next_to - .03f); }
        const bool echo = again.only(6), own = mine > .5f; if (!again.sure() || own) next_to = -120;
        const f32 to = !echo ? 1.f : own || aloud.load(RLX) ? .03f : .35f, from = turned; turned += (to - turned) * (to < turned ? .7f : .4f); const int m = i + 2 * STEP > n ? n - i : STEP; for (int k = 0; k < m; k++) x[i + k] *= lerpf(from, turned, (f32)std::min(k + 1, STEP) / STEP);
    }
    beside.store(next_to, RLX);
}
void Talker::quit(bool rest) { state = Idle; ending = rest; if (rest) radio.key(false); std::memset(have, 0, sizeof have); }
void Talker::next(f64 now) {                                // the next 40 ms
    fifo_n = fifo_at = 0; Slot& s = keep[want % KEEP]; Slot& after = keep[(u16)(want + 1) % KEEP]; const bool here = have[want % KEEP] && s.number == want, then = have[(u16)(want + 1) % KEEP] && after.number == (u16)(want + 1); f32 x[PACK], y[PACK + 200];
    if (here && s.flags & LAST && s.n == s.copy) { quit(true); return; }
    bool moved = true; if (here) { codec.decode(s.d + s.copy, s.n - s.copy, x); have[want % KEEP] = false; dry = 0; const f32 w = (f32)(now - s.at); s_wait.store(s_wait.load(RLX) + (w - s_wait.load(RLX)) * .1f, RLX); }
    else if (then && after.copy) { codec.decode(after.d, after.copy, x); n_mended.fetch_add(1, RLX); dry = 0; holes = std::min(1.f, holes + .4f); }
    else if ((i16)(newest - want) > 0) { codec.conceal(x); n_lost.fetch_add(1, RLX); dry = 0; holes = std::min(1.f, holes + .4f); }
    else { if (++dry > GIVE_UP) { quit(true); return; } codec.conceal(x); moved = false; }           // nothing at all: he is late, or gone. The voice waits here, and the cushion grows by itself
    int n = PACK; const f64 base = std::min(fast[0], fast[1]); if (moved && base < 1e17) {
        const f32 off = clampf((f32)(now - zero_at - base - (i16)(want - zero) * (f64)PACK_S), -1, 1), goal = cushion + SPARE_S; const int by = off > goal + .016f ? (int)((goal - off) * RATE) : off < goal - .012f ? (int)((goal - off) * RATE) : 0;
        if (by) n = stretch(x, PACK, by, y); else std::memcpy(y, x, sizeof x);
    } else std::memcpy(y, x, sizeof x);
    if (moved) want++;
    once(y, n, now); radio.run(y, n, fifo); fifo_n = 4 * n; s_seconds.store(s_seconds.load(RLX) + (f32)n / RATE, RLX);
}
f32 Talker::play(f32* add, int n, f64 now, f32 gain) {
    if (stop.load(RLX)) { stop.store(false, RLX); got.store(put.load(ACQ), REL); if (state != Idle) quit(false); fifo_n = fifo_at = 0; ending = false; radio.reset(); again = Again{again.how}; hears = Printer{}; turned = 1; mine = 0; next_to = -120; beside.store(-120, RLX); }        // and whether he sat beside us: the next one with this place may be far away
    collect(now); f32 e = 0; int at = 0;
    while (at < n) {
        if (fifo_at >= fifo_n) {
            if (state == Playing) next(now + (f64)at / 48000);
            if (fifo_at >= fifo_n) { if (!ending) break; fifo_at = 0; fifo_n = radio.tail(fifo, 256); if (!fifo_n) { ending = false; break; } }
        }
        const int c = std::min(n - at, fifo_n - fifo_at); for (int i = 0; i < c; i++) { const f32 v = fifo[fifo_at + i]; add[at + i] += v * gain; e += v * v; } at += c; fifo_at += c;
    }
    busy.store(state == Playing, RLX); const f32 db = 10 * std::log10(e / (f32)n + 1e-9f), want_bar = state == Playing ? sat((db + 44) / 30) : 0.f, now_bar = bar.load(RLX); loud = want_bar > now_bar ? now_bar + (want_bar - now_bar) * .5f : std::max(want_bar, now_bar - (f32)n / 48000 * 4); bar.store(loud, RLX);
    return loud;
}
} // namespace bf::voice
