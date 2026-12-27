// Black Friday - draws a UiDrawList on the CPU with exactly the rules written in ui/draw.h, so interface pictures need no graphics card.
// Also a small PNG reader and writer, so tests need no image library.
#pragma once
#include "ui/draw.h"
#include "gfx/gfx.h"
#include "ui/kit.h"
namespace bf {
struct Picture { int w = 0, h = 0; std::vector<u8> px; Picture() = default; Picture(int w_, int h_) : w(w_), h(h_), px((size_t)w_ * h_ * 4, 255) {} u8* at(int x, int y) { return &px[((size_t)y * w + x) * 4]; } const u8* at(int x, int y) const { return &px[((size_t)y * w + x) * 4]; } };      // RGBA, 8 bits

// ---- PNG ----
namespace png {
inline u32 crc(const u8* p, size_t n, u32 c = 0) { static const auto T = [] { std::array<u32, 256> t{}; for (u32 i = 0; i < 256; i++) { u32 v = i; for (int k = 0; k < 8; k++) v = v & 1 ? 0xEDB88320u ^ (v >> 1) : v >> 1; t[i] = v; } return t; }(); c = ~c; while (n--) c = T[(c ^ *p++) & 255] ^ (c >> 8); return ~c; }
constexpr u16 LB[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258}, DB[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577};
constexpr u8 LX[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0}, DX[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
struct Bits { std::vector<u8>& o; u32 v = 0; int n = 0; void put(u32 x, int c) { v |= x << n; n += c; while (n >= 8) { o.push_back((u8)v); v >>= 8; n -= 8; } } void code(u32 x, int c) { u32 r = 0; for (int i = 0; i < c; i++) r |= (x >> i & 1) << (c - 1 - i); put(r, c); }
    void sym(int s) { if (s < 144) code(0x30 + s, 8); else if (s < 256) code(0x190 + s - 144, 9); else if (s < 280) code(s - 256, 7); else code(0xC0 + s - 280, 8); } void end() { if (n) { o.push_back((u8)v); v = 0; n = 0; } } };
inline std::vector<u8> deflate(const std::vector<u8>& in) {
    std::vector<u8> out{0x78, 0x01}; Bits b{out}; b.put(1, 1); b.put(1, 2); size_t n = in.size(), i = 0; std::vector<i32> head(1 << 15, -1), prev(n, -1);
    auto hash = [&](size_t p) { return (u32)((in[p] | in[p + 1] << 8 | in[p + 2] << 16) * 2654435761u) >> 17; }; auto add = [&](size_t p) { if (p + 2 < n) { u32 h = hash(p); prev[p] = head[h]; head[h] = (i32)p; } };
    while (i < n) {
        int best = 0; size_t from = 0;
        if (i + 2 < n) { i32 p = head[hash(i)]; for (int tries = 0; p >= 0 && i - (size_t)p <= 32768 && tries < 24; tries++, p = prev[(size_t)p]) { int l = 0, m = (int)std::min<size_t>(258, n - i); while (l < m && in[(size_t)p + l] == in[i + l]) l++; if (l > best) { best = l; from = (size_t)p; if (l == m) break; } } }
        if (best >= 4) { int s = 28; while (LB[s] > best) s--; b.sym(257 + s); b.put((u32)(best - LB[s]), LX[s]); u32 dist = (u32)(i - from); int q = 29; while (DB[q] > dist) q--; b.code((u32)q, 5); b.put(dist - DB[q], DX[q]); for (int k = 0; k < best; k++) add(i + k); i += (size_t)best; }
        else { b.sym(in[i]); add(i); i++; }
    }
    b.sym(256); b.end(); u32 a = 1, c = 0; for (size_t k = 0; k < n; k++) { a = (a + in[k]) % 65521; c = (c + a) % 65521; } for (int k : {24, 16, 8, 0}) out.push_back((u8)((c << 16 | a) >> k)); return out;
}
struct Huff { u16 count[16] = {}, sym[320] = {}; void build(const u8* len, int n) { std::memset(count, 0, sizeof count); for (int i = 0; i < n; i++) count[len[i]]++; count[0] = 0; u16 at[16] = {}; for (int i = 1; i < 16; i++) at[i] = (u16)(at[i - 1] + count[i - 1]); for (int i = 0; i < n; i++) if (len[i]) sym[at[len[i]]++] = (u16)i; } };
inline bool inflate(const u8* p, size_t n, std::vector<u8>& out, size_t want) {
    if (n < 6) return false;
    size_t at = 2; u32 v = 0; int have = 0; bool bad = false; out.reserve(want);
    auto bits = [&](int c) { while (have < c) { if (at >= n) { bad = true; return 0u; } v |= (u32)p[at++] << have; have += 8; } u32 r = v & ((1u << c) - 1); v >>= c; have -= c; return r; };
    auto sym = [&](const Huff& h) { int code = 0, first = 0, idx = 0; for (int l = 1; l < 16; l++) { code |= (int)bits(1); if (bad) return 0; int c = h.count[l]; if (code - c < first) return (int)h.sym[idx + code - first]; idx += c; first = (first + c) << 1; code <<= 1; } bad = true; return 0; };
    for (bool last = false; !last && !bad;) {
        last = bits(1); u32 type = bits(2); if (type == 3) return false;
        if (type == 0) { v = 0; have = 0; if (at + 4 > n) return false; u32 l = p[at] | p[at + 1] << 8; at += 4; if (at + l > n) return false; out.insert(out.end(), p + at, p + at + l); at += l; continue; }
        Huff a, d; u8 len[320] = {};
        if (type == 1) { for (int i = 0; i < 288; i++) len[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8; a.build(len, 288); for (int i = 0; i < 30; i++) len[i] = 5; d.build(len, 30); }
        else { int nl = (int)bits(5) + 257, nd = (int)bits(5) + 1, nc = (int)bits(4) + 4; static constexpr u8 O[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15}; u8 cl[19] = {}; for (int i = 0; i < nc; i++) cl[O[i]] = (u8)bits(3); Huff c; c.build(cl, 19);
            for (int i = 0; i < nl + nd && !bad;) { int s = sym(c); if (s < 16) len[i++] = (u8)s; else { u8 q = 0; int r; if (s == 16) { q = i ? len[i - 1] : 0; r = 3 + (int)bits(2); } else r = s == 17 ? 3 + (int)bits(3) : 11 + (int)bits(7); while (r-- && i < nl + nd) len[i++] = q; } } u8 dl[32] = {}; std::memcpy(dl, len + nl, (size_t)std::min(nd, 32)); a.build(len, nl); d.build(dl, std::min(nd, 32)); }
        while (!bad) { int s = sym(a); if (s < 256) { out.push_back((u8)s); if (out.size() > want + 64) return false; } else if (s == 256) break; else { s -= 257; if (s >= 29) return false; u32 l = LB[s] + bits(LX[s]); int q = sym(d); if (q >= 30) return false; u32 dist = DB[q] + bits(DX[q]); if (dist > out.size()) return false; size_t f = out.size() - dist; for (u32 k = 0; k < l; k++) out.push_back(out[f + k]); } }
    }
    return !bad;
}
} // namespace png
inline bool png_write(const std::string& path, const Picture& p, bool alpha = false) {
    int c = alpha ? 4 : 3; std::vector<u8> raw; raw.reserve((size_t)p.h * (p.w * c + 1)); std::vector<u8> up((size_t)p.w * c), row((size_t)p.w * c);
    for (int y = 0; y < p.h; y++) { for (int x = 0; x < p.w; x++) std::memcpy(&row[(size_t)x * c], p.at(x, y), (size_t)c);         // Paeth filter
        raw.push_back(4); for (int i = 0; i < p.w * c; i++) { int a = i >= c ? row[i - c] : 0, b = up[i], d = i >= c ? up[i - c] : 0, q = a + b - d, pa = std::abs(q - a), pb = std::abs(q - b), pd = std::abs(q - d); raw.push_back((u8)(row[i] - (pa <= pb && pa <= pd ? a : pb <= pd ? b : d))); } up = row; }
    std::vector<u8> o{137, 80, 78, 71, 13, 10, 26, 10}; auto be = [](std::vector<u8>& v, u32 x) { for (int k : {24, 16, 8, 0}) v.push_back((u8)(x >> k)); };
    auto chunk = [&](const char* t, const std::vector<u8>& d) { be(o, (u32)d.size()); size_t s = o.size(); o.insert(o.end(), t, t + 4); o.insert(o.end(), d.begin(), d.end()); be(o, png::crc(&o[s], o.size() - s)); };
    std::vector<u8> h; be(h, (u32)p.w); be(h, (u32)p.h); h.insert(h.end(), {8, (u8)(alpha ? 6 : 2), 0, 0, 0}); chunk("IHDR", h); chunk("IDAT", png::deflate(raw)); chunk("IEND", {}); return file_write(path, o.data(), o.size());
}
inline bool png_read(const std::string& path, Picture& out) {
    std::vector<u8> f; if (!file_read(path, f) || f.size() < 33 || std::memcmp(&f[1], "PNG", 3)) return false;
    auto be = [&](size_t i) { return (u32)f[i] << 24 | f[i + 1] << 16 | f[i + 2] << 8 | f[i + 3]; }; u32 w = be(16), h = be(20); int depth = f[24], type = f[25]; if (depth != 8 || f[28] || !w || !h || w > 16384 || h > 16384) return false;
    int c = type == 0 ? 1 : type == 2 ? 3 : type == 3 ? 1 : type == 4 ? 2 : 4; std::vector<u8> z, pal, raw; for (size_t i = 8; i + 12 <= f.size();) { u32 l = be(i); if (i + 12 + l > f.size()) break; if (!std::memcmp(&f[i + 4], "IDAT", 4)) z.insert(z.end(), &f[i + 8], &f[i + 8] + l); else if (!std::memcmp(&f[i + 4], "PLTE", 4)) pal.assign(&f[i + 8], &f[i + 8] + l); i += 12 + l; }
    size_t line = (size_t)w * c, need = (line + 1) * h; if (!png::inflate(z.data(), z.size(), raw, need) || raw.size() < need) return false;
    out = Picture((int)w, (int)h); std::vector<u8> up(line, 0);
    for (u32 y = 0; y < h; y++) { u8 ft = raw[y * (line + 1)], *r = &raw[y * (line + 1) + 1]; for (size_t i = 0; i < line; i++) { int a = i >= (size_t)c ? r[i - c] : 0, b = up[i], d = i >= (size_t)c ? up[i - c] : 0, q = a + b - d, pa = std::abs(q - a), pb = std::abs(q - b), pd = std::abs(q - d); r[i] = (u8)(r[i] + (ft == 1 ? a : ft == 2 ? b : ft == 3 ? (a + b) / 2 : ft == 4 ? (pa <= pb && pa <= pd ? a : pb <= pd ? b : d) : 0)); } std::memcpy(up.data(), r, line);
        for (u32 x = 0; x < w; x++) { u8* o = out.at((int)x, (int)y); const u8* s = r + (size_t)x * c; if (type == 3) { if (*s * 3u + 2 < pal.size()) std::memcpy(o, &pal[*s * 3u], 3); } else if (c < 3) o[0] = o[1] = o[2] = s[0]; else std::memcpy(o, s, 3); o[3] = type == 4 ? s[1] : type == 6 ? s[3] : 255; } }
    return true;
}

// ---- pictures ----
inline Picture half(const Picture& a) {                     // next smaller mip level; colors weighted by alpha so edges stay clean
    Picture b(std::max(1, a.w / 2), std::max(1, a.h / 2)); for (int y = 0; y < b.h; y++) for (int x = 0; x < b.w; x++) { u32 s[4] = {}, wsum = 0; for (int k = 0; k < 4; k++) { const u8* p = a.at(std::min(a.w - 1, x * 2 + (k & 1)), std::min(a.h - 1, y * 2 + (k >> 1))); u32 w = p[3] + 1u; for (int i = 0; i < 3; i++) s[i] += p[i] * w; s[3] += p[3]; wsum += w; } u8* o = b.at(x, y); for (int i = 0; i < 3; i++) o[i] = (u8)(s[i] / wsum); o[3] = (u8)((s[3] + 2) / 4); } return b;
}
inline Picture resize(const Picture& a, int w, int h) {     // smooth scaling, any size
    const Picture* s = &a; Picture small; while (s->w >= w * 2 && s->h >= h * 2) { small = half(*s); s = &small; } Picture b(w, h);
    auto cubic = [](f32 t, f32 k[4]) { k[0] = ((-.5f * t + 1.f) * t - .5f) * t; k[1] = (1.5f * t - 2.5f) * t * t + 1.f; k[2] = ((-1.5f * t + 2.f) * t + .5f) * t; k[3] = (.5f * t - .5f) * t * t; };
    parallel_for(h, 16, [&](int y0, int y1) { for (int y = y0; y < y1; y++) for (int x = 0; x < w; x++) { f32 u = (x + .5f) * s->w / w - .5f, v = (y + .5f) * s->h / h - .5f, kx[4], ky[4], c[4] = {}; int ix = (int)std::floor(u), iy = (int)std::floor(v); cubic(u - ix, kx); cubic(v - iy, ky);
        for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { const u8* p = s->at(std::clamp(ix + i - 1, 0, s->w - 1), std::clamp(iy + j - 1, 0, s->h - 1)); for (int q = 0; q < 4; q++) c[q] += p[q] * kx[i] * ky[j]; }
        u8* o = b.at(x, y); for (int q = 0; q < 4; q++) o[q] = (u8)clampf(c[q] + .5f, 0, 255); } }); return b;
}
inline Picture blurred(const Picture& a, f32 points) {      // what BlurBehind samples: the scene shrunk to 270 lines and blurred
    Picture s = resize(a, std::max(1, a.w * 270 / a.h), 270); f32 sg = points * .25f; int r = std::max(1, (int)(sg * 2.6f)); std::vector<f32> k((size_t)r + 1); f32 sum = 0; for (int i = 0; i <= r; i++) { k[(size_t)i] = std::exp(-.5f * i * i / (sg * sg)); sum += k[(size_t)i] * (i ? 2 : 1); }
    for (int pass = 0; pass < 2; pass++) { Picture t(s.w, s.h); for (int y = 0; y < s.h; y++) for (int x = 0; x < s.w; x++) { f32 c[3] = {}; for (int i = -r; i <= r; i++) { const u8* p = pass ? s.at(x, std::clamp(y + i, 0, s.h - 1)) : s.at(std::clamp(x + i, 0, s.w - 1), y); for (int q = 0; q < 3; q++) c[q] += p[q] * k[(size_t)std::abs(i)]; } for (int q = 0; q < 3; q++) t.at(x, y)[q] = (u8)(c[q] / sum + .5f); } s = std::move(t); } return s;
}

// ---- drawing ----
struct UiRaster {
    struct Tex { std::vector<Picture> mip; }; std::vector<Tex> tex{1};                          // TexId = index, 0 = none
    TexId add(Picture p) { Tex t; t.mip.push_back(std::move(p)); while (t.mip.back().w > 1 || t.mip.back().h > 1) t.mip.push_back(half(t.mip.back())); tex.push_back(std::move(t)); return (TexId)tex.size() - 1; }
    static void sample(const Picture& p, f32 u, f32 v, f32 o[4]) { u = u * p.w - .5f; v = v * p.h - .5f; int x = (int)std::floor(u), y = (int)std::floor(v); f32 fx = u - x, fy = v - y; auto at = [&](int i, int j) { return p.at(std::clamp(i, 0, p.w - 1), std::clamp(j, 0, p.h - 1)); }; const u8 *a = at(x, y), *b = at(x + 1, y), *c = at(x, y + 1), *d = at(x + 1, y + 1); for (int i = 0; i < 4; i++) o[i] = ((a[i] * (1 - fx) + b[i] * fx) * (1 - fy) + (c[i] * (1 - fx) + d[i] * fx) * fy) * (1.f / 255.f); }
    void draw(const UiDrawList& d, Picture& out) const {
        const f32 k = out.h / d.height; Picture soft; for (auto& c : d.cmds) if (c.mode == UiMode::BlurBehind) { soft = blurred(out, 30.f); break; }
        constexpr int BAND = 24; int bands = (out.h + BAND - 1) / BAND;
        parallel_for(bands, 1, [&](int b0, int b1) { int Y0 = b0 * BAND, Y1 = std::min(out.h, b1 * BAND);
            for (auto& c : d.cmds) {
                f32 cx0 = 0, cy0 = 0, cx1 = (f32)out.w, cy1 = (f32)out.h; if (c.clip.w > 0) { cx0 = std::max(cx0, std::round(c.clip.x * k)); cy0 = std::max(cy0, std::round(c.clip.y * k)); cx1 = std::min(cx1, std::round((c.clip.x + c.clip.w) * k)); cy1 = std::min(cy1, std::round((c.clip.y + c.clip.h) * k)); }
                for (u32 i = c.first_index; i + 2 < c.first_index + c.index_count; i += 3) tri(d.verts[d.indices[i]], d.verts[d.indices[i + 1]], d.verts[d.indices[i + 2]], c, k, out, soft, (int)cx0, std::max(Y0, (int)cy0), (int)cx1, std::min(Y1, (int)cy1));
            } });
    }
private:
    void tri(UiVertex a, UiVertex b, UiVertex c, const UiCmd& cmd, f32 k, Picture& out, const Picture& soft, int X0, int Y0, int X1, int Y1) const {
        f64 ax = a.pos.x * (f64)k, ay = a.pos.y * (f64)k, bx = b.pos.x * (f64)k, by = b.pos.y * (f64)k, cx = c.pos.x * (f64)k, cy = c.pos.y * (f64)k, area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        if (std::fabs(area) < 1e-9 || !std::isfinite(area)) return;
        if (area < 0) { std::swap(b, c); std::swap(bx, cx); std::swap(by, cy); area = -area; }
        int x0 = std::max(X0, (int)std::floor(std::min({ax, bx, cx}))), x1 = std::min(X1, (int)std::ceil(std::max({ax, bx, cx}))), y0 = std::max(Y0, (int)std::floor(std::min({ay, by, cy}))), y1 = std::min(Y1, (int)std::ceil(std::max({ay, by, cy}))); if (x0 >= x1 || y0 >= y1) return;
        auto tl = [](f64 dx, f64 dy) { return dy < 0 || (dy == 0 && dx > 0); }; bool ta = tl(cx - bx, cy - by), tb = tl(ax - cx, ay - cy), tc = tl(bx - ax, by - ay); f64 inv = 1 / area;
        f64 wax = -(cy - by) * inv, way = (cx - bx) * inv, wbx = -(ay - cy) * inv, wby = (ax - cx) * inv, wcx = -(by - ay) * inv, wcy = (bx - ax) * inv;       // gradients of the three weights
        auto gx = [&](f32 p, f32 q, f32 r) { return (f32)(p * wax + q * wbx + r * wcx); }; auto gy = [&](f32 p, f32 q, f32 r) { return (f32)(p * way + q * wby + r * wcy); };
        f32 ux = gx(a.uv.x, b.uv.x, c.uv.x), uy = gy(a.uv.x, b.uv.x, c.uv.x), vx = gx(a.uv.y, b.uv.y, c.uv.y), vy = gy(a.uv.y, b.uv.y, c.uv.y); const Tex* t = cmd.tex < tex.size() && !tex[cmd.tex].mip.empty() ? &tex[cmd.tex] : nullptr; if ((cmd.mode == UiMode::Image || cmd.mode == UiMode::Sdf) && !t) return;
        f32 ppt = 1, lod = 0; if (t) { f32 tw = (f32)t->mip[0].w, th = (f32)t->mip[0].h, fu = (std::fabs(ux) + std::fabs(uy)) * tw, fv = (std::fabs(vx) + std::fabs(vy)) * th; ppt = .5f * (1 / std::max(fu, 1e-6f) + 1 / std::max(fv, 1e-6f)); f32 lu = std::sqrt(ux * ux * tw * tw + vx * vx * th * th), lv = std::sqrt(uy * uy * tw * tw + vy * vy * th * th); lod = clampf(std::log2(std::max({lu, lv, 1e-6f})), 0, (f32)t->mip.size() - 1); }
        f32 px = std::max(1e-6f, .5f * (std::sqrt(ux * ux + uy * uy) + std::sqrt(vx * vx + vy * vy))); const f32 col[3][4] = {{a.color.r / 255.f, a.color.g / 255.f, a.color.b / 255.f, a.color.a / 255.f}, {b.color.r / 255.f, b.color.g / 255.f, b.color.b / 255.f, b.color.a / 255.f}, {c.color.r / 255.f, c.color.g / 255.f, c.color.b / 255.f, c.color.a / 255.f}};
        for (int y = y0; y < y1; y++) { f64 Y = y + .5; for (int x = x0; x < x1; x++) {
            f64 X = x + .5, wa = ((cx - bx) * (Y - by) - (cy - by) * (X - bx)) * inv, wb = ((ax - cx) * (Y - cy) - (ay - cy) * (X - cx)) * inv, wc = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) * inv;
            if (wa < 0 || wb < 0 || wc < 0 || (wa == 0 && !ta) || (wb == 0 && !tb) || (wc == 0 && !tc)) continue;
            f32 A = (f32)wa, B = (f32)wb, C = (f32)wc, r[4]; for (int i = 0; i < 4; i++) r[i] = col[0][i] * A + col[1][i] * B + col[2][i] * C; f32 u = a.uv.x * A + b.uv.x * B + c.uv.x * C, v = a.uv.y * A + b.uv.y * B + c.uv.y * C, p0 = a.p0 * A + b.p0 * B + c.p0 * C, p1 = a.p1 * A + b.p1 * B + c.p1 * C, p2 = a.p2 * A + b.p2 * B + c.p2 * C, p3 = a.p3 * A + b.p3 * B + c.p3 * C;
            auto box = [&](bool ring) { f32 qx = std::fabs(u) - (p0 - p2), qy = std::fabs(v) - (p1 - p2), mx = std::max(qx, 0.f), my = std::max(qy, 0.f), dd = std::sqrt(mx * mx + my * my) + std::min(std::max(qx, qy), 0.f) - p2, q = sat(.5f - dd / px); if (ring && p3 > 0) q *= sat(.5f + (dd + p3) / px); return q; };
            switch (cmd.mode) {
            case UiMode::Solid: break;
            case UiMode::Image: { f32 s0[4], s1[4]; int l = (int)lod; sample(t->mip[(size_t)l], u, v, s0); sample(t->mip[std::min((size_t)l + 1, t->mip.size() - 1)], u, v, s1); for (int i = 0; i < 4; i++) r[i] *= lerpf(s0[i], s1[i], lod - l); break; }
            case UiMode::Sdf: { f32 s[4]; sample(t->mip[0], u, v, s); f32 w = p2 > 0 ? 1 / (p2 * ppt) : .02f, h = .5f * w + p0, q = sat((s[0] - (.5f - p1)) / (2 * h) + .5f); if (p0 > 0) q = q * q * (3 - 2 * q); r[3] *= q; break; }
            case UiMode::RoundRect: r[3] *= box(true); break;
            case UiMode::BlurBehind: { f32 s[4]; sample(soft, (f32)(X / out.w), (f32)(Y / out.h), s); for (int i = 0; i < 3; i++) r[i] *= s[i]; if (p0 > 0) r[3] *= box(false); break; }
            }
            u8* o = out.at(x, y); f32 al = sat(r[3]); for (int i = 0; i < 3; i++) o[i] = (u8)clampf(o[i] + (r[i] * 255.f - o[i]) * al + .5f, 0, 255);
        } }
    }
};

// ---- two texts on one spot ----
// Which text lies on another one? Needs the list ui_texts points at. What is nearly faded out does not count, and neither does what a panel covers.
inline std::string crossed(const UiDrawList& d, const std::vector<UiText>& all) {
    struct Ink { f32 x0, y0, x1, y1; }; auto meet = [](const Ink& a, const Ink& b) { return std::min(a.x1, b.x1) - std::max(a.x0, b.x0) > 1.5f && std::min(a.y1, b.y1) - std::max(a.y0, b.y0) > 1.5f; };
    struct Line { const UiText* t; Ink box; std::vector<Ink> ink; }; std::vector<Line> lines;
    for (const UiText& t : all) { if (t.d != &d || t.v1 <= t.v0 || t.v1 > d.verts.size() || d.verts[t.v0].color.a < 70) continue; Line l{&t, {1e9f, 1e9f, -1e9f, -1e9f}, {}};
        for (u32 i = t.v0; i + 3 < t.v1; i += 4) { const vec2 a = d.verts[i].pos, b = d.verts[i + 2].pos; const f32 w = b.x - a.x, h = b.y - a.y; Ink q{a.x + w * .24f, a.y + h * .24f, b.x - w * .24f, b.y - h * .24f}; if (t.clip.w > 0) { q.x0 = std::max(q.x0, t.clip.x); q.y0 = std::max(q.y0, t.clip.y); q.x1 = std::min(q.x1, t.clip.x + t.clip.w); q.y1 = std::min(q.y1, t.clip.y + t.clip.h); } if (q.x1 <= q.x0 || q.y1 <= q.y0) continue; l.ink.push_back(q); l.box = {std::min(l.box.x0, q.x0), std::min(l.box.y0, q.y0), std::max(l.box.x1, q.x1), std::max(l.box.y1, q.y1)}; }
        if (!l.ink.empty()) lines.push_back(std::move(l)); }
    auto covered = [&](u32 from, u32 to, vec2 p) { for (u32 i = from; i + 3 < to; i += 4) { const UiVertex &a = d.verts[i], &b = d.verts[i + 2]; if (a.color.a > 200 && a.p2 >= 0 && a.pos.x <= p.x && a.pos.y <= p.y && b.pos.x >= p.x && b.pos.y >= p.y && b.pos.x - a.pos.x > 60 && b.pos.y - a.pos.y > 24) return true; } return false; };
    for (size_t i = 0; i < lines.size(); i++) for (size_t k = i + 1; k < lines.size(); k++) { const Line &a = lines[i], &b = lines[k]; if (!meet(a.box, b.box) || a.t->s == b.t->s) continue;
        for (const Ink& p : a.ink) for (const Ink& q : b.ink) if (meet(p, q)) { const vec2 at{std::max(p.x0, q.x0), std::max(p.y0, q.y0)}; if (covered(a.t->v1, b.t->v0, at)) goto next; return strf("'%s' on '%s' at %.0f %.0f", b.t->s.c_str(), a.t->s.c_str(), (f64)at.x, (f64)at.y); }
        next:; }
    return {};
}
} // namespace bf
