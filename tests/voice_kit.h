// What the tests of the walkie-talkie share: speech to work with, a bad line, and ears that can count.
// Nothing here touches a sound device. Speech is made up (src/voice/pretend.h); when the computer has the speaker test phrases of ALSA ("front left"...), a real voice is tried as well.
#pragma once
#include "core/math.h"
#include "voice/pretend.h"
#include "voice/talker.h"
#include <map>
namespace kit {
using namespace bf; using V = std::vector<f32>;

// ---- signals ----
inline V made_up(f32 rate, f32 pitch, u64 seed, f32 seconds, f32 throat = 1, f32 level = .1f) {      // level: root mean square of what is not silence
    voice::Babble b(rate, pitch, seed, throat); V x((size_t)(rate * seconds)); for (f32& v : x) v = b.next();
    f64 e = 0; int n = 0; for (f32 v : x) if (std::fabs(v) > .001f) { e += v * v; n++; } const f32 g = level / std::sqrt((f32)(e / std::max(1, n))); for (f32& v : x) v = clampf(v * g, -1, 1); return x;
}
inline V wav(const std::string& path) {                     // 16 bit, one channel, 48 kHz, or nothing
    std::vector<u8> d; V x; if (!file_read(path, d) || d.size() < 44 || std::memcmp(d.data(), "RIFF", 4)) return x;
    for (size_t at = 12; at + 8 <= d.size();) { u32 n; std::memcpy(&n, &d[at + 4], 4); if (!std::memcmp(&d[at], "data", 4)) { for (size_t i = at + 8; i + 1 < std::min(d.size(), at + 8 + n); i += 2) x.push_back((f32)(i16)(d[i] | d[i + 1] << 8) / 32768.f); break; } at += 8 + n + (n & 1); } return x;
}
inline V real_voice() {                                     // eight short phrases of a woman, 11 s with their pauses; empty when this computer does not have them
    static const V all = [] { V a; for (const char* n : {"Front_Center", "Front_Left", "Front_Right", "Rear_Center", "Rear_Left", "Rear_Right", "Side_Left", "Side_Right"}) { const V x = wav(std::string("/usr/share/sounds/alsa/") + n + ".wav"); if (x.empty()) return V{}; a.insert(a.end(), x.begin(), x.end()); } f64 e = 0; int n = 0; for (f32 v : a) if (std::fabs(v) > .003f) { e += v * v; n++; } for (f32& v : a) v *= .1f / std::sqrt((f32)(e / n)); return a; }(); return all;
}
inline V fir(const V& x, const V& h, int step = 1) {        // step 4: only every fourth sample. No delay
    const int H = (int)h.size() / 2; V y; y.reserve(x.size() / (size_t)step + 1); for (i64 n = 0; n < (i64)x.size(); n += step) { f32 a = 0; for (int i = 0; i < (int)h.size(); i++) { const i64 j = n + i - H; if (j >= 0 && j < (i64)x.size()) a += h[(size_t)i] * x[(size_t)j]; } y.push_back(a); } return y;
}
inline V band(f32 lo, f32 hi, f32 rate, int H) { V h((size_t)(2 * H + 1)); for (int i = -H; i <= H; i++) { const f32 w = .42f + .5f * std::cos(PI * i / H) + .08f * std::cos(TAU * i / H); auto sinc = [&](f32 f) { return i ? std::sin(TAU * f / rate * i) / (PI * i) : 2 * f / rate; }; h[(size_t)(i + H)] = w * (sinc(hi) - (lo > 0 ? sinc(lo) : 0)); } return h; }
inline V down(const V& x) { static const V h = band(0, 5400, 48000, 96); return fir(x, h, 4); }                         // 48 -> 12 kHz
inline f32 rms(const f32* x, size_t n) { f64 e = 0; for (size_t i = 0; i < n; i++) e += x[i] * x[i]; return std::sqrt((f32)(e / (f64)std::max<size_t>(1, n))); }
inline f32 db(f32 x) { return 20 * std::log10(x + 1e-9f); }
inline f32 speech_db(const V& x, int rate) {                // how loud the speech in it is: the mean power of the 20 ms pieces that are at most 25 dB below the loudest
    const size_t F = (size_t)rate / 50; V p; f32 top = 0; for (size_t i = 0; i + F <= x.size(); i += F) { const f32 e = rms(&x[i], F); p.push_back(e * e); top = std::max(top, e * e); } f64 s = 0; int n = 0; for (f32 e : p) if (e > top * .00316f) { s += e; n++; } return n ? 10 * std::log10((f32)(s / n) + 1e-12f) : -99;
}

// ---- how close is it to the original? both at 12 kHz ----
struct Spectra { int w, hop, n; V m; const f32* at(int f) const { return &m[(size_t)(f * (w / 2))]; } };                  // power per frequency, Hann windows
inline Spectra spectra(const V& x, int w, int hop) {
    Spectra s{w, hop, x.size() < (size_t)w ? 0 : (int)((x.size() - (size_t)w) / (size_t)hop) + 1, {}}; s.m.resize((size_t)(s.n * (w / 2))); static std::map<int, V> cs; V& c = cs[w]; if (c.empty()) for (int i = 0; i < w; i++) c.push_back(std::cos(TAU * i / w));
    V a((size_t)w); for (int f = 0; f < s.n; f++) { for (int i = 0; i < w; i++) a[(size_t)i] = x[(size_t)(f * hop + i)] * (.5f - .5f * c[(size_t)i]); for (int k = 0; k < w / 2; k++) { f32 r = 0, m = 0; for (int i = 0, j = 0, q = w / 4 * 3 % w; i < w; i++) { r += a[(size_t)i] * c[(size_t)j]; m += a[(size_t)i] * c[(size_t)q]; if ((j += k) >= w) j -= w; if ((q += k) >= w) q -= w; } s.m[(size_t)(f * (w / 2) + k)] = r * r + m * m; } }
    return s;
}
struct Score { f32 seg = 0, lsd = 0, bands = 0, clear = 0; };                                  // segmental signal-to-noise ratio in dB (more is better), log-spectral distance in dB, the same over the ear's bands, and the intelligibility below
// Intelligibility, after STOI (Taal and others, 2011): how well the ups and downs of fifteen bands over .38 s follow the original. 1 = the same; everything is understood from about .85 on, most of it from .75, little under .6.
inline f32 clear(const V& ref, const V& out) {
    constexpr int W = 300, HOP = 150, N = 30, J = 15; const Spectra a = spectra(ref, W, HOP), b = spectra(out, W, HOP); const int n = std::min(a.n, b.n); f32 top = 0; V e; for (int f = 0; f < n; f++) { f32 s = 0; for (int k = 3; k < W / 2; k++) s += a.at(f)[k]; e.push_back(s); top = std::max(top, s); }
    std::vector<std::array<f32, J>> x, y; for (int f = 0; f < n; f++) { if (e[(size_t)f] < top * 1e-4f) continue; x.emplace_back(); y.emplace_back(); for (int j = 0; j < J; j++) { const f32 c = 160 * std::pow(2.f, (f32)j / 3), lo = c * .891f / 40, hi = c * 1.122f / 40; f32 p = 0, q = 0; for (int k = (int)std::ceil(lo - .5f); k < std::min(W / 2, (int)std::ceil(hi + .5f)); k++) { p += a.at(f)[k]; q += b.at(f)[k]; } x.back()[(size_t)j] = std::sqrt(p); y.back()[(size_t)j] = std::sqrt(q); } }
    f64 sum = 0; int m = 0; for (size_t t = N; t <= x.size(); t++) for (size_t j = 0; j < J; j++) {
        f32 xx = 1e-9f, yy = 1e-9f; for (size_t i = t - N; i < t; i++) xx += x[i][j] * x[i][j], yy += y[i][j] * y[i][j]; const f32 g = std::sqrt(xx / yy); f32 mx = 0, my = 0, v[N]; for (size_t i = 0; i < N; i++) { v[i] = std::min(y[t - N + i][j] * g, x[t - N + i][j] * (1 + 5.62f)); mx += x[t - N + i][j] / N; my += v[i] / N; }
        f32 s = 0, p = 1e-9f, q = 1e-9f; for (size_t i = 0; i < N; i++) { const f32 u = x[t - N + i][j] - mx, w = v[i] - my; s += u * w; p += u * u; q += w * w; } sum += s / std::sqrt(p * q); m++;
    }
    return m ? (f32)(sum / m) : 0;
}
inline Score score(const V& ref, const V& out, f32 lo = 300, f32 hi = 3700) {                  // the same alignment
    Score r; const V h = band(lo, hi, 12000, 120), a = fir(ref, h), b = fir(out, h); const size_t F = 240, n = std::min(a.size(), b.size()); f32 top = 0; for (size_t i = 0; i + F <= n; i += F) top = std::max(top, rms(&a[i], F));
    f64 s = 0; int c = 0; for (size_t i = 0; i + F <= n; i += F) { const f32 e = rms(&a[i], F); if (e < top * .01f) continue; f64 d = 0; for (size_t k = 0; k < F; k++) d += (a[i + k] - b[i + k]) * (a[i + k] - b[i + k]); s += clampf(10 * std::log10(e * e * F / ((f32)d + 1e-12f)), -10, 40); c++; } r.seg = (f32)(s / std::max(1, c));
    const Spectra x = spectra(a, 300, 120), y = spectra(b, 300, 120); static const int E[] = {7, 10, 12, 15, 19, 23, 27, 31, 36, 42, 50, 58, 67, 78, 92}; f32 loud = 0; for (int f = 0; f < std::min(x.n, y.n); f++) { f32 e = 0; for (int k = 7; k < 92; k++) e += x.at(f)[k]; loud = std::max(loud, e); }
    f64 l = 0, g = 0; c = 0; for (int f = 0; f < std::min(x.n, y.n); f++) { f32 e = 0, p = 0; for (int k = 7; k < 92; k++) { e += x.at(f)[k]; p = std::max(p, x.at(f)[k]); } if (e < loud * 1e-4f) continue; const f32 fl = p * 1e-4f; f64 q = 0; for (int k = 7; k < 92; k++) { const f32 v = 10 * std::log10((x.at(f)[k] + fl) / (y.at(f)[k] + fl)); q += v * v; } l += std::sqrt(q / 85); q = 0; for (int j = 0; j < 14; j++) { f32 u = fl, v = fl; for (int k = E[j]; k < E[j + 1]; k++) u += x.at(f)[k], v += y.at(f)[k]; const f32 w = 10 * std::log10(u / v); q += w * w; } g += std::sqrt(q / 14); c++; }
    r.lsd = (f32)(l / std::max(1, c)); r.bands = (f32)(g / std::max(1, c)); r.clear = clear(a, b); return r;
}
// ---- how late is it? ----
// The delay changes on the way (the cushion against an uneven line grows and shrinks), so it is looked for in every quarter of a second of speech. Both at 12 kHz.
struct Lag { f32 at, s, like; };
inline std::vector<Lag> lags(const V& ref, const V& out, f32 most = .8f) {
    const V h = band(400, 3000, 12000, 60), a = fir(ref, h), b = fir(out, h); const size_t W = 3000, M = (size_t)(most * 12000); std::vector<Lag> r; f32 top = 0; for (size_t i = 0; i + W <= a.size(); i += W / 2) top = std::max(top, rms(&a[i], W));
    for (size_t i = 0; i + W + M <= std::min(a.size(), b.size()); i += W / 2) { if (rms(&a[i], W) < top * .12f) continue; f32 best = -1; size_t at = 0; for (size_t l = 0; l < M; l += 3) { f32 s = 0, x = 1e-9f, y = 1e-9f; for (size_t k = 0; k < W; k += 2) { const f32 u = a[i + k], v = b[i + l + k]; s += u * v; x += u * u; y += v * v; } if (const f32 c = s / std::sqrt(x * y); c > best) { best = c; at = l; } } r.push_back({(f32)i / 12000, (f32)at / 12000, best}); }
    return r;
}
inline V follow(const V& out, const std::vector<Lag>& l, size_t n) {                             // the heard sound moved back piece by piece, so that it lies under the original
    V y(n, 0.f); if (l.empty()) return y; size_t k = 0; for (size_t i = 0; i < n; i++) { while (k + 1 < l.size() && (f32)i / 12000 > (l[k].at + l[k + 1].at) / 2 + .125f) k++; const size_t j = i + (size_t)(l[k].s * 12000); if (j < out.size()) y[i] = out[j]; } return y;
}
} // namespace kit
