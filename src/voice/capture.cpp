#include "voice/capture.h"
#include "voice/fft.h"
namespace bf::voice {
namespace {
constexpr f32 TARGET_DB = -21, HOLD_S = .5f;                // how loud speech is when it leaves (mean of what is not silence); how long the gate stays open after the last word
f32 db_of(f32 power) { return 10 * std::log10(power + 1e-10f); }
}
void Cleaner::step(const f32* in, f32* out) {
    static const Fft fft(SPAN); static const std::array<f32, SPAN> win = [] { std::array<f32, SPAN> w; for (int i = 0; i < SPAN; i++) w[(size_t)i] = std::sin(PI * ((f32)i + .5f) / SPAN); return w; }();
    constexpr f32 LEAST = .20f, MORE = 1.6f;                // nothing is turned down by more than 14 dB, or what is left sounds like water; the quietest moments lie so much below the mean of the background
    Cpx a[SPAN], b[SPAN]; f32 g[BINS], all = 0; for (int i = 0; i < STEP; i++) { a[i] = {old[i] * win[(size_t)i], 0}; a[STEP + i] = {in[i] * win[(size_t)(STEP + i)], 0}; all += in[i] * in[i]; } std::memcpy(old, in, sizeof old); fft.run(b, a);
    f32 e = 0; for (int k = 5; k < 70; k++) e += b[k].r * b[k].r + b[k].i * b[k].i; before_db = db_of(e / (STEP * STEP)); const bool sound = all > 1e-10f; if (sound) n++;        // a device that is just starting delivers nothing at all
    for (int k = 0; k < BINS; k++) {
        const f32 p = b[k].r * b[k].r + b[k].i * b[k].i; if (sound) { soft[k] = begun ? soft[k] + (p - soft[k]) * .2f : p; low[k] = n == 1 ? soft[k] : std::min(low[k], soft[k]); back[k] = parts ? std::min(back[k], low[k] * MORE) : low[k] * MORE; }
        const f32 over = p / (back[k] + 1e-9f), snr = .94f * was[k] + .06f * std::max(0.f, over - 1), want = snr / (1 + snr); was[k] = want * want * over; g[k] = std::max(LEAST, want);
    }
    if (sound) begun = true;
    if (n == 20) { std::memcpy(lows[part], low, sizeof low); part = (part + 1) % PARTS; parts = std::min(parts + 1, PARTS); n = 0; for (int k = 0; k < BINS; k++) { f32 m = low[k]; for (int i = 0; i < parts; i++) m = std::min(m, lows[i][k]); back[k] = m * MORE; } }
    for (int k = 0; k < BINS; k++) { const f32 v = .25f * g[std::max(0, k - 1)] + .5f * g[k] + .25f * g[std::min(BINS - 1, k + 1)]; b[k].r *= v; b[k].i *= -v; if (k && k < STEP) b[SPAN - k] = {b[k].r, -b[k].i}; }
    fft.run(a, b); for (int i = 0; i < STEP; i++) { out[i] = rest[i] + a[i].r / SPAN * win[(size_t)i]; rest[i] = a[STEP + i].r / SPAN * win[(size_t)(STEP + i)]; }
}
void Capture::feed(const f32* x, int n, Mode mode, f32 gain, f64 now) {
    if (!ready) {                                           // a low-pass at 5.4 kHz for going down to a quarter of the samples, and two high-passes at 110 Hz against hum, rumble and pops
        ready = true; f32 sum = 0; for (int i = 0; i < 96; i++) { const f32 t = (f32)i - 47.5f, w = .5f + .5f * std::cos(TAU * t / 97); sum += taps[i] = w * std::sin(TAU * 5400 / MIC_RATE * t) / (PI * t); } for (f32& v : taps) v /= sum;
        for (f32& v : played) v = -120;
        for (f32& v : heard_db) v = -120;
        for (f32& v : gaps) v = 99;
        for (int k = 0; k < 2; k++) { const f32 w = TAU * 110 / RATE, q = k ? 1.3066f : .5412f, a = std::sin(w) / (2 * q), c = std::cos(w), a0 = 1 + a; hp[k].b0 = hp[k].b2 = (1 + c) / 2 / a0; hp[k].b1 = -(1 + c) / a0; hp[k].a1 = -2 * c / a0; hp[k].a2 = (1 - a) / a0; }
    }
    while (n > 0) {
        const int c = std::min(n, 4096 - have); for (int i = 0; i < c; i++) line[95 + have + i] = x[i] > -8 && x[i] < 8 ? x[i] : 0.f;         // also what is not a number
        have += c; x += c; n -= c; int at = phase; for (; at < have; at += 4) {
            f32 s = 0; const f32* p = &line[at]; for (int k = 0; k < 96; k++) s += p[k] * taps[k];
            small[small_n++] = hp[1].run(hp[0].run(s)); if (small_n == STEP) { small_n = 0; f32 clean[STEP]; cleaner.step(small, clean); step(clean, mode, gain, now - (f64)(have - at + n) / MIC_RATE); }
        }
        phase = at - have; std::memmove(line, line + have, 95 * sizeof(f32)); have = 0;
    }
}
// Loudspeakers instead of headphones: what the game plays comes back through the microphone. When we say nothing, the microphone is quieter than the loudspeakers by always the same distance, and that is the
// smallest one of the last seconds. Returns how loud the echo of what was just played can be. With headphones that is next to nothing. Until something has been learned we expect the worst.
f32 Capture::echo() {
    const f32 now_db = cleaner.before_db; rough.add(now_db); const int k = echo_at++; played[k % PAST] = 20 * std::log10(clampf(ears, 0, 4) + 1e-6f); heard_db[k % PAST] = now_db; f32 out = -120, old = -120, in = -120;
    for (int i = 0; i < PAST; i++) { const int j = (k - i + PAST * 2) % PAST; out = std::max(out, played[j]); if (i >= SURELY && i < GONE) old = std::max(old, played[j]); in = std::max(in, heard_db[j]); }
    if (k >= PAST && old > -50 && (in - old < leak || in > rough.db + 6)) {                             // when the microphone hears nothing but its own hiss, that can only prove that there is less of an echo, not more
        gap = std::min(gap, in - old); if (++gap_n == 50) { gap_n = 0; gaps[gap_at++ % HALVES] = gap; gap = 99; f32 m = 99; for (f32 v : gaps) m = std::min(m, v); leak += (m - leak) * (m < leak ? .8f : .5f); }
    }
    return out < -55 ? -120 : out + leak;
}
// What stays equally loud for half a second is the room and not a voice: a fan, the hum of a cable. In the first moment after the microphone has been opened we do not know yet.
bool Capture::even() {
    block += std::pow(10.f, cleaner.before_db / 10); if (++block_n < 5) return level_same;
    lately[lately_n++ % 10] = db_of(block / 5); block = 0; block_n = 0; f32 lo = 99, hi = -199; for (int i = 0; i < std::min(lately_n, 10); i++) { lo = std::min(lo, lately[i]); hi = std::max(hi, lately[i]); }
    return level_same = lately_n < 7 || hi - lo < 3.5f;
}
// Is this speech? A voice has a pitch: it repeats itself 70 to 400 times a second. Breath, keys and fans do not, and what never changes is background. A knock on the table has one, too, but it dies away much faster than any voice.
void Capture::judge(const f32* x, f32 in_db) {
    std::memmove(hist, hist + STEP, sizeof hist - sizeof(f32) * STEP); std::memcpy(hist + 240, x, sizeof(f32) * STEP);
    f32 e = 0; for (int i = 0; i < STEP; i++) e += x[i] * x[i]; const f32 now_db = db_of(e / STEP);
    quiet.add(now_db); const bool same = even(), knock = now_db < last_db - 2.5f; last_db = now_db;
    f32 best = 0; const f32 want = std::max(quiet.db + 8, -72.f), room = std::max(echo() + 5, std::min(across + 6, own_db - 6)); const bool ours = now_db > want && in_db > room && !back && !same; if (ours && !knock) {
        const f32* a = hist + 180; f32 ea = 1e-9f; for (int i = 0; i < 180; i++) ea += a[i] * a[i];
        for (int lag = 30; lag <= 171; lag++) { const f32* b = a - lag; f32 s = 0, eb = 1e-9f; for (int i = 0; i < 180; i++) { s += a[i] * b[i]; eb += b[i] * b[i]; } best = std::max(best, s / std::sqrt(ea * eb)); }
    }
    voiced_run = best > .55f ? voiced_run + 1 : 0; heard = voiced_run >= 3 || (since < .12f && now_db > want - 2 && in_db > room - 2 && !back); since = heard ? 0 : since + (f32)STEP / RATE;
    if (voiced_run >= 2) own_db = std::max(in_db, own_db - .002f);                                // the loudest voice at our own microphone is ours
    if (voiced_run >= 2) loud_db += (now_db - loud_db) * (learned ? (now_db > loud_db ? .06f : .015f) : .35f), learned = learned || voiced_run > 12;
}
void Capture::step(const f32* x, Mode mode, f32 gain, f64 now) {
    constexpr f32 dt = (f32)STEP / RATE; Print p = hears.next(x); same_room = across > -119 ? 600 : std::max(0.f, same_room - dt); loop.how.yes = same_room > 0 ? .50f : .54f; loop.how.run = same_room > 0 ? 20 : 40; loop.now(p, said, (i64)said.count()); back = loop.only() && p.db < own_db - 4; judge(x, p.db);                    // an echo from across the room is quieter than we are ourselves; a long shout is not one, however much it resembles itself
    p.own = on && p.db > own_db - 15;
    if (note) note->add(p, now);
    // Equally loud: turned up or down slowly towards the target, by what the voice itself measures.
    if (learned || voiced_run >= 2) { const f32 want = clampf(TARGET_DB - loud_db, -20, 50); agc_db += (want - agc_db) * (want < agc_db ? .10f : learned ? .02f : .25f); }
    f32 y[STEP], g = std::pow(10.f, agc_db / 20) * clampf(gain, .1f, 8.f), top = 0; for (int i = 0; i < STEP; i++) top = std::max(top, std::fabs(x[i]) * g);
    const f32 lim = top > .8f ? .8f / top : 1.f, from = limit; limit = std::min(lim, limit + (1 - limit) * .15f);
    const f32 hush_to = heard || since < .2f ? 1.f : back ? .05f : .6f, hush_from = hush; hush += (hush_to - hush) * (hush_to > hush ? .6f : .10f); f32 e = 0;                                          // between the words the background steps back a little further
    for (int i = 0; i < STEP; i++) { const f32 u = (f32)(i + 1) / STEP, v = x[i] * g * lerpf(from, limit, u) * lerpf(hush_from, hush, u); y[i] = v > .95f ? .95f : v < -.95f ? -.95f : v; e += y[i] * y[i]; }
    const f32 out_db = db_of(e / STEP), bar = sat((out_db + 48) / 36); meter = bar > meter ? bar : std::max(bar, meter - dt * 3.f);
    // Send or not?
    open_for = heard ? HOLD_S : open_for - dt; const bool go = mode == Key || (mode == Gate && open_for > 0);
    if (go) tail = AFTER_S; else if (mode == Gate) tail = 0; else tail -= dt;
    if (go && !on) {
        on = true; fresh = true; fill = 0; int k = ring_n; while (k > 0 && ring_db[(ring_at - k + RING * 2) % RING] < quiet.db + 5) k--;              // from the beginning of the first word on, not the silence before it: that would only be delay
        for (; k > 0; k--) push(ring[(ring_at - k + RING * 2) % RING], STEP);
    }
    if (on) { if (go || tail > 0) push(y, STEP); else finish(); }
    said.add(says.next(on ? y : nullptr), 0);
    std::memcpy(ring[ring_at], y, sizeof y); f32 raw = 0; for (int i = 0; i < STEP; i++) raw += x[i] * x[i]; ring_db[ring_at] = db_of(raw / STEP); ring_at = (ring_at + 1) % RING; ring_n = std::min(ring_n + 1, RING);
    if (!on && mode == Off) tail = 0;
}
void Capture::push(const f32* x, int n) {
    std::memcpy(pack.pcm + fill, x, sizeof(f32) * (size_t)n); fill += n; if (fill < PACK) return;
    fill = 0; pack.first = fresh; pack.last = pack.empty = false; fresh = false; out.push_back(pack);
}
void Capture::finish() {                                    // what is left is filled up with silence
    if (fill) { std::memset(pack.pcm + fill, 0, sizeof(f32) * (size_t)(PACK - fill)); fill = 0; pack.first = fresh; pack.last = pack.empty = false; out.push_back(pack); }
    on = false; Pack end{}; end.last = end.empty = true; out.push_back(end); ring_n = 0;
}
} // namespace bf::voice
