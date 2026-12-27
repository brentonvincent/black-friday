// Block compression for bfcook: BC7 (modes 6, 1 and 5), BC5, BC4, and decoders for checking. Input is always 4x4 texels of RGBA8.
#pragma once
#include "core/math.h"
namespace bcn {
using namespace bf;
struct Bits { u64 lo = 0, hi = 0; u32 at = 0; void put(u32 v, u32 n) { if (at < 64) { lo |= (u64)v << at; if (at + n > 64) hi |= (u64)v >> (64 - at); } else hi |= (u64)v << (at - 64); at += n; } void store(u8* d) const { std::memcpy(d, &lo, 8); std::memcpy(d + 8, &hi, 8); } };
struct Read { u64 lo, hi; u32 at = 0; explicit Read(const u8* s) { std::memcpy(&lo, s, 8); std::memcpy(&hi, s + 8, 8); } u32 get(u32 n) { u32 v; if (at < 64) { u64 q = lo >> at; if (at + n > 64) q |= hi << (64 - at); v = (u32)(q & ((1ull << n) - 1)); } else v = (u32)(hi >> (at - 64) & ((1ull << n) - 1)); at += n; return v; } };
inline const u8 W2[4] = {0, 21, 43, 64}, W3[8] = {0, 9, 18, 27, 37, 46, 55, 64}, W4[16] = {0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64};
// Two-part shapes: bit i = part of texel i.
inline const u16 SHAPE[64] = {0xcccc, 0x8888, 0xeeee, 0xecc8, 0xc880, 0xfeec, 0xfec8, 0xec80, 0xc800, 0xffec, 0xfe80, 0xe800, 0xffe8, 0xff00, 0xfff0, 0xf000, 0xf710, 0x008e, 0x7100, 0x08ce, 0x008c, 0x7310, 0x3100, 0x8cce, 0x088c, 0x3110, 0x6666, 0x366c, 0x17e8, 0x0ff0, 0x718e, 0x399c,
    0xaaaa, 0xf0f0, 0x5a5a, 0x33cc, 0x3c3c, 0x55aa, 0x9696, 0xa55a, 0x73ce, 0x13c8, 0x324c, 0x3bdc, 0x6996, 0xc33c, 0x9966, 0x0660, 0x0272, 0x04e4, 0x4e40, 0x2720, 0xc936, 0x936c, 0x39c6, 0x639c, 0x9336, 0x9cc6, 0x817e, 0xe718, 0xccf0, 0x0fcc, 0x7744, 0xee22};
inline const u8 ANCHOR[64] = {15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 2, 8, 2, 2, 8, 8, 15, 2, 8, 2, 2, 8, 8, 2, 2, 15, 15, 6, 8, 2, 8, 15, 15, 2, 8, 2, 2, 2, 15, 15, 6, 6, 2, 6, 8, 15, 15, 2, 2, 15, 15, 15, 15, 15, 2, 2, 15};
inline int lerp6(int a, int b, int w) { return ((64 - w) * a + w * b + 32) >> 6; }

// ---- fitting a line through the colors of a group of texels (C = 3 or 4 channels) --------------------------------------------
template <int C> struct Line { f32 a[4], b[4]; };
template <int C> static Line<C> fit(const f32 (*px)[4], const u8* sel, int n) {
    f32 m[4] = {}, cv[4][4] = {}; for (int i = 0; i < n; i++) for (int c = 0; c < C; c++) m[c] += px[sel[i]][c];
    for (int c = 0; c < C; c++) m[c] /= (f32)n;
    for (int i = 0; i < n; i++) { f32 d[4]; for (int c = 0; c < C; c++) d[c] = px[sel[i]][c] - m[c]; for (int a = 0; a < C; a++) for (int b = a; b < C; b++) cv[a][b] += d[a] * d[b]; }
    for (int a = 0; a < C; a++) for (int b = 0; b < a; b++) cv[a][b] = cv[b][a];
    int k = 0; for (int c = 1; c < C; c++) if (cv[c][c] > cv[k][k]) k = c;
    f32 v[4] = {}; for (int c = 0; c < C; c++) v[c] = cv[k][c];
    for (int it = 0; it < 4; it++) { f32 q[4] = {}, l = 0; for (int a = 0; a < C; a++) { for (int b = 0; b < C; b++) q[a] += cv[a][b] * v[b]; l = std::max(l, std::fabs(q[a])); } if (l < 1e-6f) break; for (int c = 0; c < C; c++) v[c] = q[c] / l; }
    f32 l2 = 0; for (int c = 0; c < C; c++) l2 += v[c] * v[c]; Line<C> o{}; f32 t0 = 0, t1 = 0; if (l2 > 1e-8f) { t0 = 1e9f; t1 = -1e9f; for (int i = 0; i < n; i++) { f32 t = 0; for (int c = 0; c < C; c++) t += (px[sel[i]][c] - m[c]) * v[c]; t0 = std::min(t0, t); t1 = std::max(t1, t); } t0 /= l2; t1 /= l2; }
    for (int c = 0; c < C; c++) { o.a[c] = clampf(m[c] + v[c] * t0, 0, 255); o.b[c] = clampf(m[c] + v[c] * t1, 0, 255); } return o;
}
template <int C> static void refine(const f32 (*px)[4], const u8* sel, int n, const u8* idx, const u8* W, Line<C>& o) {      // best endpoints for given positions along the line (least squares)
    f32 aa = 0, ab = 0, bb = 0, x[4] = {}, y[4] = {}; for (int i = 0; i < n; i++) { f32 w = W[idx[sel[i]]] / 64.f, u = 1 - w; aa += u * u; ab += u * w; bb += w * w; for (int c = 0; c < C; c++) { x[c] += u * px[sel[i]][c]; y[c] += w * px[sel[i]][c]; } }
    f32 d = aa * bb - ab * ab; if (std::fabs(d) < 1e-4f) return; d = 1 / d; for (int c = 0; c < C; c++) { o.a[c] = clampf((x[c] * bb - y[c] * ab) * d, 0, 255); o.b[c] = clampf((y[c] * aa - x[c] * ab) * d, 0, 255); }
}
// Nearest palette entry for every selected texel; returns the squared error.
template <int C, int N> static f32 assign(const f32 (*px)[4], const u8* sel, int n, const int* a, const int* b, const u8* W, u8* idx) {
    f32 pal[16][4]; for (int k = 0; k < N; k++) for (int c = 0; c < C; c++) pal[k][c] = (f32)lerp6(a[c], b[c], W[k]);
    f32 d[4], l = 0; for (int c = 0; c < C; c++) { d[c] = (f32)(b[c] - a[c]); l += d[c] * d[c]; } f32 inv = l > 0 ? (f32)(N - 1) / l : 0, sum = 0;
    for (int i = 0; i < n; i++) { const f32* p = px[sel[i]]; f32 t = 0; for (int c = 0; c < C; c++) t += (p[c] - (f32)a[c]) * d[c]; int g = (int)clampf(t * inv + .5f, 0, (f32)(N - 1)), best = g; f32 be = 1e30f; for (int k = std::max(0, g - 1); k <= std::min(N - 1, g + 1); k++) { f32 e = 0; for (int c = 0; c < C; c++) { f32 q = p[c] - pal[k][c]; e += q * q; } if (e < be) { be = e; best = k; } } idx[sel[i]] = (u8)best; sum += be; }
    return sum;
}

// ---- mode 6: one line in RGBA, 16 steps ------------------------------------------------------------------------------------------
struct M6 { int a[4], b[4], pa, pb; u8 idx[16]; f32 err; };
static void q7p(const f32* v, int p, int* out) { for (int c = 0; c < 4; c++) { int q = (int)std::floor((v[c] - (f32)p) * .5f + .5f); out[c] = std::clamp(q, 0, 127) << 1 | p; } }
static M6 mode6(const f32 (*px)[4], bool opaque) {
    static const u8 all[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}; Line<4> l = opaque ? Line<4>{} : fit<4>(px, all, 16); if (opaque) { Line<3> k = fit<3>(px, all, 16); for (int c = 0; c < 3; c++) { l.a[c] = k.a[c]; l.b[c] = k.b[c]; } l.a[3] = l.b[3] = 255; }
    M6 best{}; best.err = 1e30f;
    for (int it = 0; it < 3; it++) {
        M6 round{}; round.err = 1e30f; for (int k = opaque ? 3 : 0; k < 4; k++) { M6 t; t.pa = k & 1; t.pb = k >> 1; q7p(l.a, t.pa, t.a); q7p(l.b, t.pb, t.b); t.err = assign<4, 16>(px, all, 16, t.a, t.b, W4, t.idx); if (t.err < round.err) round = t; }
        if (round.err < best.err) best = round; else break;
        if (best.err == 0) break;
        refine<4>(px, all, 16, best.idx, W4, l); if (opaque) l.a[3] = l.b[3] = 255;
    }
    return best;
}
static void pack6(M6 m, u8* out) {
    if (m.idx[0] & 8) { std::swap(m.a, m.b); std::swap(m.pa, m.pb); for (u8& i : m.idx) i = 15 - i; }
    Bits w; w.put(64, 7); for (int c = 0; c < 4; c++) { w.put((u32)m.a[c] >> 1, 7); w.put((u32)m.b[c] >> 1, 7); } w.put((u32)m.pa, 1); w.put((u32)m.pb, 1); w.put(m.idx[0], 3); for (int i = 1; i < 16; i++) w.put(m.idx[i], 4); w.store(out);
}
// ---- mode 1: two parts with their own RGB line, 8 steps each ------------------------------------------------------------------------
struct M1 { int shape, a[2][3], b[2][3], p[2]; u8 idx[16]; f32 err; };
static void q6p(const f32* v, int p, int* q, int* full) { for (int c = 0; c < 3; c++) { int best = 0; f32 be = 1e9f; int g = (int)(v[c] * (63.f / 255.f)); for (int k = std::max(0, g - 1); k <= std::min(63, g + 1); k++) { int x = k << 1 | p; x = x << 1 | x >> 6; f32 e = std::fabs((f32)x - v[c]); if (e < be) { be = e; best = k; } } int x = best << 1 | p; q[c] = best; full[c] = x << 1 | x >> 6; } }
static M1 mode1_shape(const f32 (*px)[4], int shape, f32 give_up) {
    M1 o{}; o.shape = shape; o.err = 0; for (int s = 0; s < 2; s++) {
        u8 sel[16]; int n = 0; for (int i = 0; i < 16; i++) if ((SHAPE[shape] >> i & 1) == s) sel[n++] = (u8)i;
        Line<3> l = fit<3>(px, sel, n); f32 best = 1e30f; u8 keep[16] = {}; for (int it = 0; it < 3; it++) {
            f32 round = 1e30f; u8 ri[16] = {}; int ra[3] = {}, rb[3] = {}, rp = 0; for (int p = 0; p < 2; p++) { int qa[3], qb[3], fa[3], fb[3]; q6p(l.a, p, qa, fa); q6p(l.b, p, qb, fb); u8 t[16]; f32 e = assign<3, 8>(px, sel, n, fa, fb, W3, t); if (e < round) { round = e; rp = p; for (int k = 0; k < n; k++) ri[sel[k]] = t[sel[k]]; for (int c = 0; c < 3; c++) { ra[c] = qa[c]; rb[c] = qb[c]; } } }
            if (round >= best) break;
            best = round; o.p[s] = rp; for (int c = 0; c < 3; c++) { o.a[s][c] = ra[c]; o.b[s][c] = rb[c]; } std::memcpy(keep, ri, 16); if (best == 0) break;
            refine<3>(px, sel, n, keep, W3, l);
        }
        for (int k = 0; k < n; k++) o.idx[sel[k]] = keep[sel[k]];
        o.err += best; if (o.err >= give_up) return o;
    }
    return o;
}
static void pack1(M1 m, u8* out) {
    const int anchor[2] = {0, ANCHOR[m.shape]}; for (int s = 0; s < 2; s++) if (m.idx[anchor[s]] & 4) { for (int c = 0; c < 3; c++) std::swap(m.a[s][c], m.b[s][c]); for (int i = 0; i < 16; i++) if ((SHAPE[m.shape] >> i & 1) == s) m.idx[i] = 7 - m.idx[i]; }
    Bits w; w.put(2, 2); w.put((u32)m.shape, 6); for (int c = 0; c < 3; c++) for (int s = 0; s < 2; s++) { w.put((u32)m.a[s][c], 6); w.put((u32)m.b[s][c], 6); } w.put((u32)m.p[0], 1); w.put((u32)m.p[1], 1); for (int i = 0; i < 16; i++) w.put(m.idx[i], i == anchor[0] || i == anchor[1] ? 2 : 3); w.store(out);
}
// How badly two straight lines fit the colors of each shape; the few best shapes get the full treatment.
static void shape_scores(const f32 (*px)[4], f32* score) {
    f32 v[16][9], tot[9] = {}; for (int i = 0; i < 16; i++) { f32 r = px[i][0] - px[0][0], g = px[i][1] - px[0][1], b = px[i][2] - px[0][2]; f32 q[9] = {r, g, b, r * r, r * g, r * b, g * g, g * b, b * b}; for (int k = 0; k < 9; k++) { v[i][k] = q[k]; tot[k] += q[k]; } }
    auto rest = [](const f32* s, f32 n) { if (n < 1) return 0.f; f32 i = 1 / n, xx = s[3] - s[0] * s[0] * i, xy = s[4] - s[0] * s[1] * i, xz = s[5] - s[0] * s[2] * i, yy = s[6] - s[1] * s[1] * i, yz = s[7] - s[1] * s[2] * i, zz = s[8] - s[2] * s[2] * i; f32 a = 1, b = 1, c = 1, l = 0; if (xx >= yy && xx >= zz) { a = xx; b = xy; c = xz; } else if (yy >= zz) { a = xy; b = yy; c = yz; } else { a = xz; b = yz; c = zz; }
        for (int it = 0; it < 3; it++) { f32 q = xx * a + xy * b + xz * c, r = xy * a + yy * b + yz * c, t = xz * a + yz * b + zz * c; l = std::sqrt(q * q + r * r + t * t); if (l < 1e-6f) return std::max(0.f, xx + yy + zz); a = q / l; b = r / l; c = t / l; } f32 lam = a * (xx * a + xy * b + xz * c) + b * (xy * a + yy * b + yz * c) + c * (xz * a + yz * b + zz * c); return std::max(0.f, xx + yy + zz - lam) + lam * .012f; };
    for (int p = 0; p < 64; p++) { f32 s1[9] = {}, s0[9]; int n = 0; for (int i = 0; i < 16; i++) if (SHAPE[p] >> i & 1) { n++; for (int k = 0; k < 9; k++) s1[k] += v[i][k]; } for (int k = 0; k < 9; k++) s0[k] = tot[k] - s1[k]; score[p] = rest(s0, (f32)(16 - n)) + rest(s1, (f32)n); }
}
// ---- mode 5: RGB line plus one separate channel, 4 steps each; `rot` swaps a color channel with alpha first ------------------------------
struct M5 { int rot, a[3], b[3], sa, sb; u8 ci[16], ai[16]; f32 err; };
static M5 mode5(const f32 (*src)[4], int rot) {
    static const u8 all[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}; f32 px[16][4]; std::memcpy(px, src, sizeof px); if (rot) for (auto& p : px) std::swap(p[rot - 1], p[3]);
    M5 o{}; o.rot = rot; Line<3> l = fit<3>(px, all, 16); f32 best = 1e30f; for (int it = 0; it < 3; it++) { int qa[3], qb[3], fa[3], fb[3]; for (int c = 0; c < 3; c++) { qa[c] = std::clamp((int)(l.a[c] * (127.f / 255.f) + .5f), 0, 127); qb[c] = std::clamp((int)(l.b[c] * (127.f / 255.f) + .5f), 0, 127); fa[c] = qa[c] << 1 | qa[c] >> 6; fb[c] = qb[c] << 1 | qb[c] >> 6; } u8 t[16]; f32 e = assign<3, 4>(px, all, 16, fa, fb, W2, t); if (e >= best) break; best = e; std::memcpy(o.ci, t, 16); for (int c = 0; c < 3; c++) { o.a[c] = qa[c]; o.b[c] = qb[c]; } refine<3>(px, all, 16, o.ci, W2, l); }
    f32 al[16][4]; f32 lo = 255, hi = 0; for (int i = 0; i < 16; i++) { al[i][0] = px[i][3]; lo = std::min(lo, px[i][3]); hi = std::max(hi, px[i][3]); } Line<1> s{}; s.a[0] = lo; s.b[0] = hi; f32 ab = 1e30f; for (int it = 0; it < 3; it++) { int a = (int)(s.a[0] + .5f), b = (int)(s.b[0] + .5f); u8 t[16]; f32 e = assign<1, 4>(al, all, 16, &a, &b, W2, t); if (e >= ab) break; ab = e; std::memcpy(o.ai, t, 16); o.sa = a; o.sb = b; refine<1>(al, all, 16, o.ai, W2, s); }
    o.err = best + ab; return o;
}
static void pack5(M5 m, u8* out) {
    if (m.ci[0] & 2) { std::swap(m.a, m.b); for (u8& i : m.ci) i = 3 - i; }
    if (m.ai[0] & 2) { std::swap(m.sa, m.sb); for (u8& i : m.ai) i = 3 - i; }
    Bits w; w.put(32, 6); w.put((u32)m.rot, 2); for (int c = 0; c < 3; c++) { w.put((u32)m.a[c], 7); w.put((u32)m.b[c], 7); } w.put((u32)m.sa, 8); w.put((u32)m.sb, 8); w.put(m.ci[0], 1); for (int i = 1; i < 16; i++) w.put(m.ci[i], 2); w.put(m.ai[0], 1); for (int i = 1; i < 16; i++) w.put(m.ai[i], 2); w.store(out);
}
inline void bc7(const u8* rgba, u8* out, int tries) {           // tries: how many two-part shapes are worked out fully (0 = fastest)
    f32 px[16][4]; bool opaque = true; for (int i = 0; i < 16; i++) { for (int c = 0; c < 4; c++) px[i][c] = rgba[i * 4 + c]; opaque &= rgba[i * 4 + 3] == 255; }
    M6 m6 = mode6(px, opaque); f32 best = m6.err; int mode = 6; M5 m5{}; M1 m1{};
    if (best > 24.f) { for (int r = 0; r < 4; r++) { M5 t = mode5(px, r); if (t.err < best) { best = t.err; m5 = t; mode = 5; } } }
    if (opaque && tries > 0 && best > 24.f) {
        f32 sc[64]; shape_scores(px, sc); for (int k = 0; k < tries; k++) { int b = 0; for (int p = 1; p < 64; p++) if (sc[p] < sc[b]) b = p; if (sc[b] > best) break; sc[b] = 1e30f; M1 t = mode1_shape(px, b, best); if (t.err < best) { best = t.err; m1 = t; mode = 1; } if (best < 24.f) break; }
    }
    if (mode == 6) pack6(m6, out); else if (mode == 5) pack5(m5, out); else pack1(m1, out);
}
inline bool bc7_decode(const u8* in, u8* rgba) {                // only the modes written above
    Read r(in); int mode = 0; while (mode < 8 && !r.get(1)) mode++;
    if (mode == 6) { int e[2][4]; for (int c = 0; c < 4; c++) for (auto& k : e) k[c] = (int)r.get(7) << 1; int p0 = (int)r.get(1), p1 = (int)r.get(1); for (int c = 0; c < 4; c++) { e[0][c] |= p0; e[1][c] |= p1; } for (int i = 0; i < 16; i++) { int w = W4[r.get(i ? 4 : 3)]; for (int c = 0; c < 4; c++) rgba[i * 4 + c] = (u8)lerp6(e[0][c], e[1][c], w); } return true; }
    if (mode == 5) { int rot = (int)r.get(2), e[2][3], a[2]; for (int c = 0; c < 3; c++) for (auto& k : e) { int v = (int)r.get(7); k[c] = v << 1 | v >> 6; } a[0] = (int)r.get(8); a[1] = (int)r.get(8); int ci[16], ai[16]; for (int i = 0; i < 16; i++) ci[i] = (int)r.get(i ? 2 : 1); for (int i = 0; i < 16; i++) ai[i] = (int)r.get(i ? 2 : 1); for (int i = 0; i < 16; i++) { for (int c = 0; c < 3; c++) rgba[i * 4 + c] = (u8)lerp6(e[0][c], e[1][c], W2[ci[i]]); rgba[i * 4 + 3] = (u8)lerp6(a[0], a[1], W2[ai[i]]); if (rot) std::swap(rgba[i * 4 + rot - 1], rgba[i * 4 + 3]); } return true; }
    if (mode == 1) { int sh = (int)r.get(6), e[2][2][3]; for (int c = 0; c < 3; c++) for (auto& s : e) for (auto& k : s) k[c] = (int)r.get(6) << 1; for (auto& s : e) { int p = (int)r.get(1); for (auto& k : s) for (int c = 0; c < 3; c++) { int v = k[c] | p; k[c] = v << 1 | v >> 6; } } for (int i = 0; i < 16; i++) { int s = SHAPE[sh] >> i & 1, w = W3[r.get(i == 0 || i == ANCHOR[sh] ? 2 : 3)]; for (int c = 0; c < 3; c++) rgba[i * 4 + c] = (u8)lerp6(e[s][0][c], e[s][1][c], w); rgba[i * 4 + 3] = 255; } return true; }
    return false;
}
// ---- one channel, 8 steps ------------------------------------------------------------------------------------------------------------------
inline void bc4_palette(int a, int b, int* p) { p[0] = a; p[1] = b; if (a > b) for (int i = 1; i < 7; i++) p[i + 1] = ((7 - i) * a + i * b + 3) / 7; else { for (int i = 1; i < 5; i++) p[i + 1] = ((5 - i) * a + i * b + 2) / 5; p[6] = 0; p[7] = 255; } }
inline void bc4(const u8* v, int stride, u8* out) {
    f32 x[16], lo = 255, hi = 0; for (int i = 0; i < 16; i++) { x[i] = v[i * stride]; lo = std::min(lo, x[i]); hi = std::max(hi, x[i]); }
    int a = (int)hi, b = (int)lo; f32 best = 1e30f; int ba = a, bb = b; u8 bi[16] = {}; f32 ea = hi, eb = lo;
    for (int it = 0; it < 4; it++) {
        a = std::clamp((int)(ea + .5f), 0, 255); b = std::clamp((int)(eb + .5f), 0, 255); if (a == b) { if (a < 255) a++; else b--; } if (a < b) std::swap(a, b);
        int p[8]; bc4_palette(a, b, p); u8 t[16]; f32 e = 0; for (int i = 0; i < 16; i++) { int k = 0; f32 be = 1e9f; for (int j = 0; j < 8; j++) { f32 d = std::fabs(x[i] - (f32)p[j]); if (d < be) { be = d; k = j; } } t[i] = (u8)k; e += be * be; }
        if (e >= best) break;
        best = e; ba = a; bb = b; std::memcpy(bi, t, 16); if (e == 0) break;
        f32 aa = 0, ab = 0, b2 = 0, xa = 0, xb = 0; for (int i = 0; i < 16; i++) { f32 w = bi[i] == 0 ? 0.f : bi[i] == 1 ? 1.f : (f32)(bi[i] - 1) / 7.f, u = 1 - w; aa += u * u; ab += u * w; b2 += w * w; xa += u * x[i]; xb += w * x[i]; } f32 d = aa * b2 - ab * ab; if (std::fabs(d) < 1e-4f) break; ea = (xa * b2 - xb * ab) / d; eb = (xb * aa - xa * ab) / d;
    }
    u64 q = (u64)ba | (u64)bb << 8; for (int i = 0; i < 16; i++) q |= (u64)bi[i] << (16 + 3 * i); std::memcpy(out, &q, 8);
}
inline void bc4_decode(const u8* in, u8* v, int stride) { u64 q; std::memcpy(&q, in, 8); int p[8]; bc4_palette((int)(q & 255), (int)(q >> 8 & 255), p); for (int i = 0; i < 16; i++) v[i * stride] = (u8)p[q >> (16 + 3 * i) & 7]; }
} // namespace bcn
