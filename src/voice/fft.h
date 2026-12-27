// Black Friday - a small Fourier transform for the voices, for any length made of 2, 3, 4 and 5.
#pragma once
#include "core/math.h"
namespace bf::voice {
struct Cpx { f32 r, i; };
class Fft {
public:
    explicit Fft(int points) : m(points), twist((size_t)points) { for (int i = 0; i < m; i++) { const f64 a = -2. * PI * i / m; twist[(size_t)i] = {(f32)std::cos(a), (f32)std::sin(a)}; } }
    void run(Cpx* out, const Cpx* in) const { go(out, in, m, 1); }                             // never in place
private:
    int m; std::vector<Cpx> twist;
    void go(Cpx* out, const Cpx* in, int n, int step) const {
        if (n == 1) { *out = *in; return; }
        const int p = n % 4 == 0 ? 4 : n % 3 == 0 ? 3 : n % 5 == 0 ? 5 : 2, q = n / p; for (int k = 0; k < p; k++) go(out + k * q, in + k * step, q, step * p);
        const int w = m / n;                                // the twiddles of this size are every w-th of the table
        for (int k = 0; k < q; k++) {
            Cpx t[5]; for (int j = 0; j < p; j++) { const Cpx a = out[k + j * q], b = twist[(size_t)(j * k * w)]; t[j] = {a.r * b.r - a.i * b.i, a.r * b.i + a.i * b.r}; }
            if (p == 2) { out[k] = {t[0].r + t[1].r, t[0].i + t[1].i}; out[k + q] = {t[0].r - t[1].r, t[0].i - t[1].i}; }
            else if (p == 4) { const Cpx a{t[0].r + t[2].r, t[0].i + t[2].i}, b{t[0].r - t[2].r, t[0].i - t[2].i}, c{t[1].r + t[3].r, t[1].i + t[3].i}, d{t[1].i - t[3].i, t[3].r - t[1].r}; out[k] = {a.r + c.r, a.i + c.i}; out[k + q] = {b.r + d.r, b.i + d.i}; out[k + 2 * q] = {a.r - c.r, a.i - c.i}; out[k + 3 * q] = {b.r - d.r, b.i - d.i}; }
            else for (int j = 0; j < p; j++) { Cpx s = t[0]; for (int l = 1; l < p; l++) { const Cpx b = twist[(size_t)((j * l) % p * (m / p))]; s.r += t[l].r * b.r - t[l].i * b.i; s.i += t[l].r * b.i + t[l].i * b.r; } out[k + j * q] = s; }
        }
    }
};
} // namespace bf::voice
