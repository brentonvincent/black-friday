#include "audio/reverb.h"
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC optimize("O3")
#endif
namespace bf {
static constexpr f32 FS = 48000.f;
void Reverb::allocate() {
    for (auto& l : line_) l.assign(RING, 0.f);
    for (auto& p : pre_) p.assign(PRE, 0.f);
    static const int AP[2][4] = {{229, 347, 523, 811}, {241, 331, 557, 787}};
    for (int c = 0; c < 2; c++) for (int i = 0; i < 4; i++) { diff_[c][i].m.assign(AP[c][i], 0.f); diff_[c][i].at = 0; }
}
void Reverb::setup(const RoomParams& p) {
    room = p; const f32 size = clampf(p.size, 3.f, 160.f), damp = sat(p.damp);
    // Lines span roughly a third to one crossing of the room; the ratios avoid common factors so no pitch builds up.
    static const f32 REL[LINES] = {.3271f, .3617f, .3989f, .4391f, .4733f, .5167f, .5531f, .5987f, .6361f, .6803f, .7211f, .7649f, .8117f, .8521f, .9013f, .9629f};
    const f32 longest = clampf(size / 343.f * FS * .62f, 1500.f, (f32)RING - 700.f);         // 80 m -> 6900 samples = 145 ms; shorter than 1500 and small rooms ring like a pipe
    seconds = clampf(.28f + .245f * std::sqrt(size) + .0055f * size, .3f, 4.f) * lerpf(1.25f, .72f, damp);
    const f32 t_low = seconds * 1.12f, t_high = seconds * lerpf(.62f, .20f, damp);
    for (int i = 0; i < LINES; i++) {
        len_[i] = std::max(BLOCK + 24, (int)(longest * REL[i])) | 1; const f32 s = len_[i] / FS;
        low_g_[i] = std::pow(10.f, -3.f * s / t_low); high_g_[i] = std::pow(10.f, -3.f * s / t_high); lp_[i] = 0; std::fill(line_[i].begin(), line_[i].end(), 0.f);
    }
    lp_k_ = 1.f - std::exp(-TAU * lerpf(2600.f, 1100.f, damp) / FS); hp_k_ = 1.f - std::exp(-TAU * 95.f / FS); air_k_ = 1.f - std::exp(-TAU * lerpf(9000.f, 3800.f, damp) / FS); out_k_ = 1.f - std::exp(-TAU * lerpf(11000.f, 5200.f, damp) / FS);
    for (int c = 0; c < 2; c++) { std::fill(pre_[c].begin(), pre_[c].end(), 0.f); hp_[c] = air_[c] = out_lp_[c] = 0; for (auto& a : diff_[c]) std::fill(a.m.begin(), a.m.end(), 0.f); }
    predelay_ = (int)clampf(size * .00026f * FS, 60.f, 1100.f);                              // 80 m -> 21 ms
    // Early echoes: floor and roof first, then the nearer walls, then the slap from the far ones.
    static const f32 T[2][12] = {{.031f, .058f, .083f, .121f, .164f, .213f, .287f, .362f, .455f, .583f, .771f, 1.02f}, {.036f, .049f, .092f, .113f, .179f, .231f, .268f, .391f, .478f, .611f, .737f, 1.09f}};
    static const f32 G[12] = {.62f, .55f, .48f, .45f, .40f, .36f, .33f, .29f, .26f, .23f, .20f, .22f};
    const f32 cross = size / 343.f * FS;
    for (int c = 0; c < 2; c++) for (int i = 0; i < 12; i++) { tap_[c][i] = (int)clampf(cross * T[c][i], 12.f + 7.f * i, PRE - 2.f * BLOCK); tap_g_[c][i] = G[i] * ((i * 7 + c * 3) % 5 < 2 ? -1.f : 1.f); }
    er_ = .50f; late_ = .34f; w_ = pw_ = 0; quiet_ = 0;
}
void Reverb::add(const f32* il, const f32* ir, f32* ol, f32* or_, int n, bool feed) {
    alignas(32) f32 x[LINES][BLOCK], d[2][BLOCK], in[2][BLOCK]; const f32* src[2] = {il, ir}; f32* dst[2] = {ol, or_}; f32 energy = 0; bool fed = false; if (feed) for (int i = 0; i < n; i++) fed |= il[i] != 0.f || ir[i] != 0.f;
    // 1. low cut and air loss on the way in, pre-delay ring, early echoes
    for (int c = 0; c < 2; c++) {
        f32 hp = hp_[c], air = air_[c]; f32* pre = pre_[c].data();
        for (int i = 0; i < n; i++) { f32 v = feed ? src[c][i] : 0.f; hp += hp_k_ * (v - hp); air += air_k_ * (v - hp - air); in[c][i] = air; }
        hp_[c] = hp; air_[c] = air;
        for (int i = 0; i < n; i++) pre[(pw_ + i) & (PRE - 1)] = in[c][i];
    }
    for (int c = 0; c < 2; c++) {
        f32 e[BLOCK] = {};
        for (int t = 0; t < 12; t++) { const f32* pre = pre_[(t ^ c) & 1 ? c : 1 - c].data(); const f32 g = tap_g_[c][t] * er_; int r = (pw_ - tap_[c][t]) & (PRE - 1); int i = 0; while (i < n) { int m = std::min(n - i, PRE - r); for (int k = 0; k < m; k++) e[i + k] += pre[r + k] * g; i += m; r = 0; } }
        for (int i = 0; i < n; i++) d[c][i] = e[i];
        // smear the pre-delayed signal so a single gunshot becomes a wash instead of a row of clicks
        f32 z[BLOCK]; for (int i = 0; i < n; i++) z[i] = pre_[c][(pw_ - predelay_ + i) & (PRE - 1)];
        for (auto& a : diff_[c]) { const int L = (int)a.m.size(); for (int i = 0; i < n;) { const int m = std::min(n - i, L - a.at); f32 *__restrict q = a.m.data() + a.at, *__restrict y = z + i; for (int k = 0; k < m; k++) { const f32 b = q[k], v = y[k] - b * .62f; q[k] = v; y[k] = b + v * .62f; } i += m; if ((a.at += m) == L) a.at = 0; } }     // longer than a block, so no sample meets itself
        for (int i = 0; i < n; i++) in[c][i] = z[i];
    }
    pw_ = (pw_ + n) & (PRE - 1);
    // 2. read the lines; each one drifts by a few samples so no metallic pitch can build up
    lfo_ += (f32)n / FS; if (lfo_ > 1000.f) lfo_ -= 1000.f;
    for (int k = 0; k < LINES; k++) {
        const f32 to = 5.f * std::sin(lfo_ * TAU * (.13f + .037f * k) + k * 1.7f), from = mod_[k]; mod_[k] = to; const f32* m = line_[k].data(); const f32 off = from + 8.f, step = (to - from) / n; const int base = w_ - len_[k]; f32* o = x[k];
        for (int i = 0; i < n;) {                                                             // straight stretches: until the ring ends or the drift passes a whole sample
            const f32 now = off + step * (i + 1); const int a = (int)now, r = (base + i + a) & (RING - 1); int m2 = std::min(n - i, RING - 1 - r); if (step > 0) m2 = std::min(m2, std::max(1, (int)((a + 1 - off) / step) - i)); else if (step < 0) m2 = std::min(m2, std::max(1, (int)((off - a) / -step) - i));
            if (m2 <= 0) { o[i] = m[r] + (m[(r + 1) & (RING - 1)] - m[r]) * (now - a); i++; continue; }
            const f32 f0 = now - a; const f32* p = m + r; f32* q = o + i; for (int j = 0; j < m2; j++) q[j] = p[j] + (p[j + 1] - p[j]) * (f0 + step * (f32)j); i += m2;
        }
    }
    // 3. absorption: highs die faster than lows
    for (int k = 0; k < LINES; k += 4) {
        using v4 = f32 __attribute__((vector_size(16))); v4 s, lo, hi; std::memcpy(&s, lp_ + k, 16); std::memcpy(&lo, low_g_ + k, 16); std::memcpy(&hi, high_g_ + k, 16); f32 *x0 = x[k], *x1 = x[k + 1], *x2 = x[k + 2], *x3 = x[k + 3];
        for (int i = 0; i < n; i++) { const v4 v{x0[i], x1[i], x2[i], x3[i]}; s += lp_k_ * (v - s); const v4 y = s * lo + (v - s) * hi; x0[i] = y[0]; x1[i] = y[1]; x2[i] = y[2]; x3[i] = y[3]; }
        std::memcpy(lp_ + k, &s, 16);
    }
    // 4. listen, half the lines per ear with mixed signs
    for (int c = 0; c < 2; c++) {
        f32 o[BLOCK] = {};
        for (int k = c; k < LINES; k += 2) { const f32 g = ((k >> 1) * 5 + c) % 3 == 0 ? -late_ : late_; for (int i = 0; i < n; i++) o[i] += x[k][i] * g; }
        f32 lp = out_lp_[c], e = 0; for (int i = 0; i < n; i++) { lp += out_k_ * (o[i] + d[c][i] - lp); const f32 v = lp * room.wet; dst[c][i] += v; e += v * v; } out_lp_[c] = lp; energy += e;
    }
    // 5. mix all lines with a 16 x 16 Hadamard matrix and feed them back together with the new sound
    for (int h = 1; h < LINES; h *= 2) for (int a = 0; a < LINES; a += 2 * h) for (int k = a; k < a + h; k++) { f32 *p = x[k], *q = x[k + h]; for (int i = 0; i < n; i++) { const f32 u = p[i], v = q[i]; p[i] = u + v; q[i] = u - v; } }
    for (int k = 0; k < LINES; k++) { f32* m = line_[k].data(); const f32* a = in[k & 1]; const f32 g = (k & 2) ? -.5f : .5f; const f32* b = x[k]; int i = 0, at = w_; while (i < n) { const int c = std::min(n - i, RING - at); for (int j = 0; j < c; j++) m[at + j] = b[i + j] * .25f + a[i + j] * g; i += c; at = 0; } }
    w_ = (w_ + n) & (RING - 1);
    quiet_ = fed || energy >= 1e-9f * n ? 0 : quiet_ + n;                                      // a short click must keep the room awake until its first echo
}
} // namespace bf
