#include "voice/codec.h"
#include "voice/fft.h"
namespace bf::voice {
namespace {
constexpr int HALF = EDGE / 2, LOW = 150, HIGH = 3800;      // Hz that are sent at all: a radio carries no more, and what it does carry gets the bits
constexpr int SPLITS = 4;                                   // 1, 2, 4 or 8 blocks in a packet
constexpr f32 POWER = .75f, SCALE = 4000.f;                 // squeezing; and how fine the lowest plane is

// ---- block transform: DCT-IV of N points with a complex FFT of N / 2 ----
struct Dct {
    int n = 0; Fft fft; std::vector<Cpx> turn; f32 gain = 0;
    explicit Dct(int size) : n(size), fft(size / 2), turn((size_t)size / 2), gain(std::sqrt(2.f / (f32)size)) { for (int i = 0; i < n / 2; i++) { const f64 a = -PI * (4. * i + 1) / (4. * n); turn[(size_t)i] = {(f32)std::cos(a), (f32)std::sin(a)}; } }
    void run(const f32* in, f32* out) const {               // its own inverse
        Cpx a[PACK / 2], b[PACK / 2]; const int h = n / 2;
        for (int i = 0; i < h; i++) { const f32 x = in[2 * i], y = in[n - 1 - 2 * i]; const Cpx t = turn[(size_t)i]; a[i] = {x * t.r - y * t.i, x * t.i + y * t.r}; }
        fft.run(b, a);
        for (int i = 0; i < h; i++) { const Cpx t = turn[(size_t)i]; const f32 r = b[i].r * t.r - b[i].i * t.i, m = b[i].r * t.i + b[i].i * t.r; out[2 * i] = r * gain; out[n - 1 - 2 * i] = -m * gain; }
    }
};
struct Seam { int half = 0; f32 c[PACK / 4], s[PACK / 4]; explicit Seam(int h) : half(h) { for (int i = 0; i < h; i++) { const f32 u = ((f32)i + .5f) / (f32)h, v = std::sin(PI / 2 * u); const f32 a = PI / 4 * (1 - v * v * .5f - u * .5f); c[i] = std::cos(a); s[i] = std::sin(a); } } };      // a turn for each pair of samples left and right of a seam
struct Tables {
    Dct dct[SPLITS] = {Dct(480), Dct(240), Dct(120), Dct(60)}; Seam edge{HALF}, inner[SPLITS] = {Seam(0), Seam(120), Seam(60), Seam(30)}; f32 up[PACK];
    Tables() { for (int k = 0; k < PACK; k++) { const f32 f = ((f32)k + .5f) * RATE / 2 / PACK; up[k] = std::sqrt((1 + (f / 600) * (f / 600)) / (1 + (f / 3000) * (f / 3000))); } }           // speech gets weaker towards the top, by about this much: with it every pitch counts the same
};
const Tables& tab() { static const Tables t; return t; }

// Where a seam lies the two sides are turned into each other. fold: before the transform; unfold: after it.
void fold(f32* x, const Seam& w) { for (int i = 0; i < w.half; i++) { const f32 l = x[-1 - i], r = x[i]; x[-1 - i] = w.c[i] * l - w.s[i] * r; x[i] = w.s[i] * l + w.c[i] * r; } }
void unfold(f32* x, const Seam& w) { for (int i = 0; i < w.half; i++) { const f32 a = x[-1 - i], b = x[i]; x[-1 - i] = w.c[i] * a + w.s[i] * b; x[i] = w.c[i] * b - w.s[i] * a; } }

// ---- range coder for single bits ----
struct Put {
    u8* out; int cap, n = 0; u64 low = 0; u32 range = 0xFFFFFFFFu; u8 cache = 0; int held = 1; bool first = true;
    void byte(u8 b) { if (first) { first = false; return; } if (n < cap) out[n] = b; n++; }
    void shift() { if (low < 0xFF000000u || low > 0xFFFFFFFFull) { const u8 carry = (u8)(low >> 32); u8 c = cache; do { byte((u8)(c + carry)); c = 0xFF; } while (--held); cache = (u8)(low >> 24); } held++; low = (low & 0x00FFFFFFu) << 8; }
    void bit(int b, u32 zero) { const u32 mid = (range >> 16) * zero; if (!b) range = mid; else { low += mid; range -= mid; } while (range < (1u << 24)) { range <<= 8; shift(); } }
    void end() { for (int i = 0; i < 5; i++) shift(); }
};
struct Get {                                                // knows which part of its window is only guessed because the packet was cut off, and stops exactly where that would matter
    const u8* d; int n, at = 0; u32 range = 0xFFFFFFFFu, code = 0; int blind = 0; bool dry = false;
    Get(const u8* p, int size) : d(p), n(size) { for (int i = 0; i < 4; i++) next(); }
    void next() { code <<= 8; if (at < n) code |= d[at++]; else blind++; }
    int bit(u32 zero) {
        const u32 mid = (range >> 16) * zero; const u64 most = (u64)code + (blind >= 4 ? 0xFFFFFFFFull : (1ull << (8 * blind)) - 1); int b;
        if (code >= mid) b = 1; else if (most < mid) b = 0; else { dry = true; return 0; }
        if (!b) range = mid; else { code -= mid; range -= mid; }
        while (range < (1u << 24)) { range <<= 8; next(); }
        return b;
    }
};

// ---- the bits, plane by plane ----
constexpr int CONTEXTS = 16, ZONES = 4;
// How likely a frequency stays silent in this plane, out of 65536, by how loud it is around it. Counted on made-up speech; every packet goes on learning from there.
#ifndef BF_VOICE_LAB
const
#endif
u16 ODDS[ZONES][CONTEXTS] = {
    {63130, 61000, 53631, 55500, 47220, 45310, 40041, 36961, 34020, 31427, 29313, 28141, 29082, 27535, 27492, 28106},
    {64161, 61000, 53335, 55500, 47744, 44824, 39645, 35268, 32610, 30574, 29596, 29687, 28387, 27772, 34094, 30216},
    {64386, 61000, 52290, 55500, 47393, 43827, 38767, 35122, 32651, 30986, 30928, 31350, 30476, 35495, 41170, 38081},
    {64685, 61000, 52465, 55500, 46880, 44738, 39630, 34993, 32556, 29697, 28382, 30327, 34624, 36117, 49563, 52011}}, FINER[3] = {44647, 39737, 35914};
struct Spectrum {                                           // one packet as whole numbers. known: the lowest plane whose bit has been sent
    int split = 0, blocks = 1, len = PACK, lo = 0, hi = PACK; u32 mag[8][PACK + 4] = {}; u8 sign[8][PACK + 4] = {}, known[8][PACK + 4] = {};
    void shape(int s) { split = s; blocks = 1 << s; len = PACK >> s; lo = std::max(0, LOW * 2 * len / RATE); hi = std::min(len, HIGH * 2 * len / RATE); }
};
// The same walk for sending and for reading. io.bit(block, k, plane, chance of zero) and io.sign(block, k) send a bit or read it, and return it; -1 = the packet is full, or at its end.
// Three rounds in every plane: what lies next to something loud, finer steps of what is known already, the rest.
template <class Io> void walk(Spectrum& q, int planes, Io& io) {
    u16 zero[ZONES][CONTEXTS], more[3]; std::memcpy(zero, ODDS, sizeof zero); std::memcpy(more, FINER, sizeof more); u8 when[8][PACK + 4] = {};          // when: the plane in which it was looked at last, + 1
    auto learn = [](u16& p, int bit) { p = (u16)(bit ? p - (p >> 5) : p + ((65535 - p) >> 5)); p = std::clamp<u16>(p, 700, 64900); };
    for (int p = planes - 1; p >= 0; p--) for (int round = p == planes - 1 ? 2 : 0; round < 3; round++) for (int k = q.lo; k < q.hi; k++) for (int b = 0; b < q.blocks; b++) {
        u32* m = &q.mag[b][k + 2]; u8& seen = when[b][k]; if (seen == p + 1) continue;
        if (round == 1) { if (!*m) continue; const u32 h = *m >> (p + 1); const int i = h == 1 ? 0 : h < 4 ? 1 : 2, bit = io.bit(b, k, p, more[i], ZONES, i); if (bit < 0) return; learn(more[i], bit); *m |= (u32)bit << p; q.known[b][k + 2] = (u8)p; seen = (u8)(p + 1); continue; }
        if (*m) continue;                                   // was found in a plane above, or in this one
        u32 near = 2 * (m[-1] + m[1]) + m[-2] + m[2];
        if (q.blocks > 1) { u32 t = 0; int n = 0; if (b) { const u32* a = &q.mag[b - 1][k + 2]; t += 2 * a[0] + a[-1] + a[1]; n++; } if (b + 1 < q.blocks) { const u32* a = &q.mag[b + 1][k + 2]; t += 2 * a[0] + a[-1] + a[1]; n++; } near += n == 2 ? t / 2 : t; }
        near >>= p; if (round == 0 && !near) continue;
        const int hz = k * (RATE / 2) / q.len, zone = hz < 900 ? 0 : hz < 2000 ? 1 : hz < 3300 ? 2 : 3, i = near ? std::min(CONTEXTS - 1, (int)(std::log2((f32)near + 1) * 2.4f + .5f)) : 0;
        const int bit = io.bit(b, k, p, zero[zone][i], zone, i); if (bit < 0) return;
        learn(zero[zone][i], bit); q.known[b][k + 2] = (u8)p; seen = (u8)(p + 1);
        if (bit) { const int s = io.sign(b, k); if (s < 0) return; *m = 1u << p; q.sign[b][k + 2] = (u8)s; }
    }
}
struct Send {
    Put& c; const Spectrum& all; int stop;
    int bit(int b, int k, int p, u32 zero, int zone, int ctx) { if (c.n > stop) return -1; const int v = (int)(all.mag[b][k + 2] >> p & 1); note(zone, ctx, v); c.bit(v, zero); return v; }
    int sign(int b, int k) { const int v = all.sign[b][k + 2]; c.bit(v, 32768); return v; }
#ifdef BF_VOICE_LAB
    static inline u64 seen[ZONES + 1][CONTEXTS][2]; static void note(int z, int c, int v) { seen[z][c][v]++; }
#else
    static void note(int, int, int) {}
#endif
};
struct Read {
    Get& c;
    int bit(int, int, int, u32 zero, int, int) { const int v = c.bit(zero); return c.dry ? -1 : v; }
    int sign(int, int) { const int v = c.bit(32768); return c.dry ? -1 : v; }
};
// Loud frequencies are squeezed: the error grows with what it hides behind.
f32 squeeze(f32 x) { return std::pow(std::fabs(x) * SCALE, POWER); }
f32 widen(f32 y) { return std::pow(y, 1 / POWER) / SCALE; }
} // namespace

int Encoder::encode(const f32* pcm, u8* out, int bytes) {
    const Tables& t = tab(); f32 x[EDGE + PACK]; std::memcpy(x, keep, sizeof keep); std::memcpy(x + EDGE, pcm, PACK * sizeof(f32)); std::memcpy(keep, x + PACK, sizeof keep);
    for (f32& v : x) if (!(v > -4 && v < 4)) v = 0;          // also not a number
    fold(x + HALF, t.edge); fold(x + HALF + PACK, t.edge);
    // Which cut says it in the fewest bits? A rough count: the sum of the logarithms.
    f32 best = 1e30f, coef[PACK] = {}; int split = 0;
    for (int s = 0; s < SPLITS; s++) {
        const int len = PACK >> s; f32 z[PACK], c[PACK]; std::memcpy(z, x + HALF, sizeof z); for (int b = 1; b < 1 << s; b++) fold(z + b * len, t.inner[s]);
        f32 cost = 0; const int lo = LOW * 2 * len / RATE, hi = HIGH * 2 * len / RATE; for (int b = 0; b < 1 << s; b++) { t.dct[s].run(z + b * len, c + b * len); for (int k = lo; k < hi; k++) { f32& v = c[b * len + k]; v *= t.up[k << s]; cost += std::log2(1 + std::fabs(v) * 200); } }
        if (cost < best - (s ? 4 : 0)) { best = cost; split = s; std::memcpy(coef, c, sizeof c); }
    }
    static thread_local Spectrum all, sent; all.shape(split); sent = Spectrum{}; sent.shape(split); std::memset(all.mag, 0, sizeof all.mag); u32 top = 0;
    for (int b = 0; b < all.blocks; b++) for (int k = all.lo; k < all.hi; k++) { const f32 v = coef[b * all.len + k]; const u32 m = (u32)squeeze(v); all.mag[b][k + 2] = m; all.sign[b][k + 2] = v < 0; top = std::max(top, m); }
    int planes = 0; while (planes < 31 && top >> planes) planes++;
    out[0] = (u8)(planes | split << 5); if (!planes || bytes < 2) return 1;
    Put c{out + 1, bytes - 1}; Send io{c, all, bytes + 3}; walk(sent, planes, io); c.end(); return 1 + std::min(c.n, bytes - 1);
}

void Decoder::decode(const u8* d, int n, f32* out) {
    const Tables& t = tab(); f32 x[PACK] = {}; const int planes = n > 0 ? d[0] & 31 : 0, split = n > 0 ? d[0] >> 5 & 3 : 0;
    if (planes && n > 1) {
        static thread_local Spectrum q; q = Spectrum{}; q.shape(split); std::memset(q.known, planes, sizeof q.known); Get c(d + 1, n - 1); Read io{c}; walk(q, planes, io);
        for (int b = 0; b < q.blocks; b++) {
            f32 f[PACK] = {};
            for (int k = q.lo; k < q.hi; k++) {
                const u32 m = q.mag[b][k + 2]; const f32 step = (f32)(1u << std::min<int>(q.known[b][k + 2], 30)); f32 v;
                if (m) v = widen((f32)m + step * .45f) * (q.sign[b][k + 2] ? -1.f : 1.f);
                else { dice = dice * 1664525u + 1013904223u; v = widen(step) * .28f * ((f32)(i32)dice / 2147483648.f); }        // too quiet to be told: a little noise is closer to it than nothing
                f[k] = v / t.up[k << split];
            }
            t.dct[split].run(f, x + b * q.len);
        }
        for (int b = 1; b < q.blocks; b++) unfold(x + b * q.len, t.inner[split]);
        for (f32& v : x) v = v > 2 ? 2.f : v > -2 ? v : -2.f;             // speech never gets there, but bytes that somebody has made up do
    }
    join(x, out);
}
void Decoder::join(const f32* fresh, f32* out) {
    const Tables& t = tab(); f32 w[HALF + PACK]; std::memcpy(w, seam, sizeof seam); std::memcpy(w + HALF, fresh, PACK * sizeof(f32)); unfold(w + HALF, t.edge);
    std::memcpy(out, w, PACK * sizeof(f32)); std::memcpy(seam, w + PACK, sizeof seam); std::memmove(past, past + PACK, sizeof past - PACK * sizeof(f32)); std::memcpy(past + 240, out, PACK * sizeof(f32)); lost = 0;
}
// Nothing came. The voice goes on for a moment as it was: its last period again and again, softer each time, and only a hiss when there was no pitch in it.
void Decoder::conceal(f32* out) {
    const Tables& t = tab(); constexpr int END = PACK + 240, WIN = 200;
    if (lost == 0) { lag = 0; f32 best = 0; const f32* a = past + END - WIN; for (int l = 32; l <= 180; l++) { const f32* b = a - l; f32 s = 0, x = 1e-9f, y = 1e-9f; for (int i = 0; i < WIN; i++) { s += a[i] * b[i]; x += a[i] * a[i]; y += b[i] * b[i]; } if (const f32 c = s / std::sqrt(x * y); c > best) { best = c; lag = l; } } voiced = sat((best - .35f) / .4f); if (!lag) lag = 120; }
    f32 y[PACK + EDGE], w[EDGE]; auto fade = [&](int i) { const f32 u = lost + (f32)i / RATE; return u < .02f ? 1.f : std::max(0.f, 1 - (u - .02f) / .11f); };
    for (int i = 0; i < PACK + EDGE; i++) { dice = dice * 1664525u + 1013904223u; const f32 back = i < lag ? past[END - lag + i] : y[i - lag], hiss = past[END - 1 - (int)((dice >> 8) % 160)]; y[i] = back * (.25f + .75f * voiced) + hiss * .5f * (1 - voiced); }
    std::memcpy(w, seam, sizeof seam); for (int i = 0; i < HALF; i++) w[HALF + i] = t.edge.s[i] * y[HALF - 1 - i] + t.edge.c[i] * y[HALF + i];       // the seam folds what we make up exactly as it would have folded the real thing
    unfold(w + HALF, t.edge); for (int i = 0; i < PACK; i++) out[i] = (i < EDGE ? w[i] : y[i]) * fade(i);
    for (int i = 0; i < HALF; i++) { const int l = PACK + HALF - 1 - i, r = PACK + HALF + i; seam[HALF - 1 - i] = t.edge.c[i] * y[l] * fade(l) - t.edge.s[i] * y[r] * fade(r); }
    std::memmove(past, past + PACK, sizeof past - PACK * sizeof(f32)); std::memcpy(past + 240, out, PACK * sizeof(f32)); lost += PACK_S;
}
} // namespace bf::voice
