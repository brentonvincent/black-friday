// Small PNG writer: adaptive row filters, LZ77 with hash chains, dynamic Huffman codes. Screenshots only, so the game needs no image library at run time.
#include "gfx/internal.h"
namespace bf {
static u32 crc_of(u32 c, const u8* p, size_t n) { static const auto T = [] { std::array<u32, 256> t{}; for (u32 i = 0; i < 256; i++) { u32 k = i; for (int b = 0; b < 8; b++) k = k & 1 ? 0xedb88320u ^ (k >> 1) : k >> 1; t[i] = k; } return t; }(); c = ~c; for (size_t i = 0; i < n; i++) c = T[(c ^ p[i]) & 255] ^ (c >> 8); return ~c; }
struct BitOut { std::vector<u8> b; u64 acc = 0; u32 n = 0; void put(u32 v, u32 k) { acc |= (u64)v << n; n += k; while (n >= 8) { b.push_back((u8)acc); acc >>= 8; n -= 8; } } void flush() { if (n) b.push_back((u8)acc); acc = 0; n = 0; } };
// Code lengths from counts, limited to `limit` bits (build a normal Huffman tree, then push over-long codes up until the code is valid again).
static void code_lengths(const std::vector<u32>& freq, std::vector<u8>& len, u32 limit) {
    size_t n = freq.size(); len.assign(n, 0); struct Node { u64 f; int a, b; }; std::vector<Node> nodes; std::vector<int> heap; auto cmp = [&](int x, int y) { return nodes[(size_t)x].f > nodes[(size_t)y].f; };
    std::vector<int> sym; for (size_t i = 0; i < n; i++) if (freq[i]) { nodes.push_back({freq[i], -1, (int)i}); heap.push_back((int)nodes.size() - 1); sym.push_back((int)i); }
    if (sym.empty()) return;
    if (sym.size() == 1) { len[(size_t)sym[0]] = 1; return; }
    std::make_heap(heap.begin(), heap.end(), cmp); while (heap.size() > 1) { std::pop_heap(heap.begin(), heap.end(), cmp); int a = heap.back(); heap.pop_back(); std::pop_heap(heap.begin(), heap.end(), cmp); int b = heap.back(); heap.pop_back(); nodes.push_back({nodes[(size_t)a].f + nodes[(size_t)b].f, a, b}); heap.push_back((int)nodes.size() - 1); std::push_heap(heap.begin(), heap.end(), cmp); }
    std::vector<std::pair<int, u32>> st{{heap[0], 0}}; while (!st.empty()) { auto [i, d] = st.back(); st.pop_back(); const Node& k = nodes[(size_t)i]; if (k.a < 0) len[(size_t)k.b] = (u8)std::min(std::max(d, 1u), limit); else { st.push_back({k.a, d + 1}); st.push_back({k.b, d + 1}); } }
    std::sort(sym.begin(), sym.end(), [&](int a, int b) { return freq[(size_t)a] < freq[(size_t)b]; }); i64 k = 0; for (int s : sym) k += 1ll << (limit - len[(size_t)s]);
    for (size_t i = 0; k > (1ll << limit);) { u8& l = len[(size_t)sym[i]]; if (l < limit) { k -= 1ll << (limit - l - 1); l++; } else i++; }      // rarest symbols get longer first
    for (size_t i = sym.size(); i-- > 0;) { u8& l = len[(size_t)sym[i]]; while (l > 1 && k + (1ll << (limit - l)) <= (1ll << limit)) { k += 1ll << (limit - l); l--; } }
}
static std::vector<u16> codes_from(const std::vector<u8>& len) { u32 cnt[16] = {}, next[16] = {}; for (u8 l : len) cnt[l]++; cnt[0] = 0; for (int i = 1; i < 16; i++) next[i] = (next[i - 1] + cnt[i - 1]) << 1; std::vector<u16> c(len.size()); for (size_t i = 0; i < len.size(); i++) if (len[i]) { u32 v = next[len[i]]++, r = 0; for (int b = 0; b < len[i]; b++) r = r << 1 | (v >> b & 1); c[i] = (u16)r; } return c; }
static const u16 LB[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258}, DB[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577};
static const u8 LX[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0}, DX[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
struct Tok { u16 len, dist; };                              // dist 0: len holds a plain byte
static void write_block(BitOut& o, const std::vector<Tok>& tok, bool last) {
    static const auto lcode = [] { std::array<u8, 259> t{}; for (int l = 3; l <= 258; l++) { int k = 28; while (LB[k] > l) k--; t[(size_t)l] = (u8)k; } return t; }(); auto dcode = [](u32 d) { int k = 29; while (DB[k] > d) k--; return k; };
    std::vector<u32> lf(286, 0), df(30, 0); lf[256] = 1; for (const Tok& t : tok) if (t.dist) { lf[257u + lcode[t.len]]++; df[(size_t)dcode(t.dist)]++; } else lf[t.len]++;
    std::vector<u8> ll, dl; code_lengths(lf, ll, 15); code_lengths(df, dl, 15); if (std::all_of(dl.begin(), dl.end(), [](u8 v) { return !v; })) dl[0] = 1;
    u32 nl = 286, nd = 30; while (nl > 257 && !ll[nl - 1]) nl--; while (nd > 1 && !dl[nd - 1]) nd--;
    std::vector<u8> all(ll.begin(), ll.begin() + nl); all.insert(all.end(), dl.begin(), dl.begin() + nd); std::vector<std::pair<u8, u8>> rl;      // run-length coded list of code lengths
    for (size_t i = 0; i < all.size();) { size_t r = 1; while (i + r < all.size() && all[i + r] == all[i]) r++; if (all[i] == 0 && r >= 3) { r = std::min<size_t>(r, 138); rl.push_back(r <= 10 ? std::pair<u8, u8>{17, (u8)(r - 3)} : std::pair<u8, u8>{18, (u8)(r - 11)}); i += r; } else { rl.push_back({all[i], 0}); u8 v = all[i]; i++; r--; while (v && r >= 3) { size_t k = std::min<size_t>(r, 6); rl.push_back({16, (u8)(k - 3)}); r -= k; i += k; } } }
    std::vector<u32> cf(19, 0); for (auto& [s, x] : rl) cf[s]++; std::vector<u8> cl; code_lengths(cf, cl, 7); auto cc = codes_from(cl), lc = codes_from(ll), dc = codes_from(dl); static const u8 ord[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
    u32 nc = 19; while (nc > 4 && !cl[ord[nc - 1]]) nc--; o.put(last, 1); o.put(2, 2); o.put(nl - 257, 5); o.put(nd - 1, 5); o.put(nc - 4, 4); for (u32 i = 0; i < nc; i++) o.put(cl[ord[i]], 3);
    for (auto& [s, x] : rl) { o.put(cc[s], cl[s]); if (s == 16) o.put(x, 2); if (s == 17) o.put(x, 3); if (s == 18) o.put(x, 7); }
    for (const Tok& t : tok) if (!t.dist) o.put(lc[t.len], ll[t.len]); else { u32 k = lcode[t.len]; o.put(lc[257 + k], ll[257 + k]); o.put((u32)t.len - LB[k], LX[k]); u32 d = (u32)dcode(t.dist); o.put(dc[d], dl[d]); o.put((u32)t.dist - DB[d], DX[d]); }
    o.put(lc[256], ll[256]);
}
static std::vector<u8> deflate(const std::vector<u8>& in) {
    BitOut o; o.b.reserve(in.size() / 2); o.put(0x78, 8); o.put(0x9c, 8); constexpr u32 HB = 15, W = 32768; std::vector<i32> head(1u << HB, -1), prev(W, -1); std::vector<Tok> tok; tok.reserve(1 << 16); size_t n = in.size();
    auto hash = [&](size_t i) { return ((u32)in[i] | (u32)in[i + 1] << 8 | (u32)in[i + 2] << 16) * 2654435761u >> (32 - HB); }; auto insert = [&](size_t i) { if (i + 2 < n) { u32 h = hash(i); prev[i % W] = head[h]; head[h] = (i32)i; } };
    for (size_t i = 0; i < n;) {
        u32 best = 0, bd = 0; if (i + 3 < n) { i32 c = head[hash(i)]; u32 mx = (u32)std::min<size_t>(258, n - i); for (int chain = 24; c >= 0 && i - (size_t)c <= W - 1 && chain; chain--, c = prev[(size_t)c % W]) { if (best && in[(size_t)c + best] != in[i + best]) continue; u32 l = 0; while (l < mx && in[(size_t)c + l] == in[i + l]) l++; if (l > best) { best = l; bd = (u32)(i - (size_t)c); if (l >= 96) break; } } }
        if (best >= 4 || (best == 3 && bd < 4096)) { tok.push_back({(u16)best, (u16)bd}); for (u32 k = 0; k < best; k++) insert(i + k); i += best; } else { tok.push_back({in[i], 0}); insert(i); i++; }
        if (tok.size() >= 1 << 16) { write_block(o, tok, false); tok.clear(); }
    }
    write_block(o, tok, true); o.flush(); u32 a = 1, b = 0; for (size_t i = 0; i < n;) { size_t e = std::min(n, i + 5552); for (; i < e; i++) { a += in[i]; b += a; } a %= 65521; b %= 65521; }
    u32 ad = b << 16 | a; for (int s = 24; s >= 0; s -= 8) o.b.push_back((u8)(ad >> s)); return std::move(o.b);
}
bool png_write(const char* path, const u8* px, int w, int h, bool alpha) {
    if (!px || w <= 0 || h <= 0) return false;
    const size_t bpp = alpha ? 4 : 3, row = (size_t)w * bpp; std::vector<u8> raw((row + 1) * (size_t)h), src((size_t)h * row); for (size_t i = 0; i < (size_t)w * (size_t)h; i++) std::memcpy(&src[i * bpp], px + i * 4, bpp);
    parallel_for(h, 32, [&](int y0, int y1) {               // per row the filter with the smallest sum of differences
        std::vector<u8> t(row); for (int y = y0; y < y1; y++) { const u8 *c = &src[(size_t)y * row], *u = y ? c - row : nullptr; u64 best = ~0ull; u8* dst = &raw[(size_t)y * (row + 1)];
            for (u8 f = 0; f < 5; f++) { u64 sum = 0; for (size_t i = 0; i < row; i++) { int a = i >= bpp ? c[i - bpp] : 0, b = u ? u[i] : 0, d = u && i >= bpp ? u[i - bpp] : 0, p = 0; if (f == 1) p = a; else if (f == 2) p = b; else if (f == 3) p = (a + b) / 2; else if (f == 4) { int q = a + b - d, pa = std::abs(q - a), pb = std::abs(q - b), pd = std::abs(q - d); p = pa <= pb && pa <= pd ? a : pb <= pd ? b : d; } u8 v = (u8)(c[i] - p); t[i] = v; sum += v < 128 ? v : 256 - v; } if (sum < best) { best = sum; dst[0] = f; std::memcpy(dst + 1, t.data(), row); } } }
    });
    std::vector<u8> z = deflate(raw), out = {0x89, 'P', 'N', 'G', 13, 10, 26, 10}; auto be = [&](u32 v) { for (int s = 24; s >= 0; s -= 8) out.push_back((u8)(v >> s)); };
    auto chunk = [&](const char* id, const u8* p, size_t n) { be((u32)n); size_t at = out.size(); out.insert(out.end(), id, id + 4); out.insert(out.end(), p, p + n); be(crc_of(0, &out[at], n + 4)); };
    u8 hd[13] = {(u8)(w >> 24), (u8)(w >> 16), (u8)(w >> 8), (u8)w, (u8)(h >> 24), (u8)(h >> 16), (u8)(h >> 8), (u8)h, 8, (u8)(alpha ? 6 : 2), 0, 0, 0}; u8 srgb = 0; chunk("IHDR", hd, 13); chunk("sRGB", &srgb, 1); chunk("IDAT", z.data(), z.size()); chunk("IEND", nullptr, 0);
    return file_write(path, out.data(), out.size());
}
} // namespace bf
