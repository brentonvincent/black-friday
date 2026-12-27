// Black Friday - interface drawing: letter and icon atlas, text layout, shapes, glass panels.
#include "ui/kit.h"
#include "ui/draw_pad.h"
#include "platform/platform.h"
#include "ui/words.h"
namespace bf {
namespace {
struct Glyph { u32 code; u16 x, y, w, h; f32 ox, oy, adv; };
struct Face { f32 em = 56, line = 1.2f; std::vector<Glyph> g; std::array<i16, 384> fast{}; std::vector<i8> kern; };
struct IconRec { u16 x, y, w, h; f32 pad; u16 bw, bh; };
struct Atlas { u32 w = 1, h = 1; f32 range = 14; Face face[5]; std::unordered_map<u32, IconRec> icons; TexId tex = 0, soft = 0, grain = 0; bool ok = false; } A;
f32 g_px = 1; Rect g_clip; std::unordered_map<std::string, TexId> g_tex;

bool parse(const std::vector<u8>& file, std::vector<u8>& pixels) {
    ByteReader r(file.data(), file.size()); char mg[4] = {}; r.bytes(mg, 4); u32 ver = r.u32_(), w = r.u32_(), h = r.u32_(), range = r.u32_(), faces = r.u32_(), icons = r.u32_();
    if (!r.ok || std::memcmp(mg, "BFUI", 4) || ver != 1 || !w || !h || w > 8192 || h > 8192 || faces != 5 || icons > 4096 || !range || range > 64) return false;
    A.w = w; A.h = h; A.range = (f32)range; auto inside = [&](u16 x, u16 y, u16 gw, u16 gh) { return (u32)x + gw <= w && (u32)y + gh <= h; };
    for (Face& f : A.face) {
        u32 n = r.u32_(); f.em = r.f32_(); f.line = r.f32_(); if (!r.ok || n > 4096 || f.em < 8) return false;
        f.g.resize(n); f.fast.fill(-1);
        for (u32 i = 0; i < n; i++) { Glyph& g = f.g[i]; g.code = r.u32_(); g.x = r.u16_(); g.y = r.u16_(); g.w = r.u16_(); g.h = r.u16_(); g.ox = r.f32_(); g.oy = r.f32_(); g.adv = r.f32_(); if (!r.ok || !inside(g.x, g.y, g.w, g.h)) return false; if (g.code < f.fast.size()) f.fast[g.code] = (i16)i; }
        f.kern.resize(128 * 128); if (!r.bytes(f.kern.data(), f.kern.size())) return false;
    }
    A.icons.clear(); for (u32 i = 0; i < icons; i++) { u32 id = r.u32_(); IconRec q{}; q.x = r.u16_(); q.y = r.u16_(); q.w = r.u16_(); q.h = r.u16_(); q.pad = r.f32_(); q.bw = r.u16_(); q.bh = r.u16_(); if (!r.ok || !inside(q.x, q.y, q.w, q.h) || !q.bw || !q.bh) return false; A.icons[id] = q; }
    if (r.left() < (size_t)w * h) return false;
    pixels.resize((size_t)w * h * 4); const u8* p = r.p + r.at; for (size_t i = 0; i < (size_t)w * h; i++) std::memset(&pixels[i * 4], p[i], 4);       // the same value in all channels, so any sampler setup works
    return true;
}
const Glyph* find(const Face& f, u32 code) {
    if (code < f.fast.size()) return f.fast[code] >= 0 ? &f.g[(size_t)f.fast[code]] : nullptr;
    auto it = std::lower_bound(f.g.begin(), f.g.end(), code, [](const Glyph& g, u32 c) { return g.code < c; }); return it != f.g.end() && it->code == code ? &*it : nullptr;
}
// The buttons of a controller go below the letters: more rows for the atlas, more glyphs for the face that helps out when another one lacks a character.
void add_pad(std::vector<u8>& px) {
    const Face& bold = A.face[(int)Font::Bold]; PadLetters l; l.wide = [&](u32 c) { const Glyph* g = find(bold, c >= '0' && c <= '9' ? 0xE000 + c : c); return g ? g->adv : 0.f; };
    l.at = [&](u32 c, vec2 p) {                             // the letter as it stands in the atlas, smooth between its texels
        const Glyph* g = find(bold, c >= '0' && c <= '9' ? 0xE000 + c : c); if (!g || !g->w) return -9.f; const f32 x = (p.x - g->ox) * bold.em - .5f, y = (p.y - g->oy) * bold.em - .5f; if (x < 0 || y < 0 || x > g->w - 1.001f || y > g->h - 1.001f) return -A.range * .5f / bold.em;
        const int i = (int)x, j = (int)y; const f32 u = x - (f32)i, v = y - (f32)j; auto t = [&](int a, int b) { return (f32)px[((size_t)(g->y + b) * A.w + (size_t)(g->x + a)) * 4]; }; return (lerpf(lerpf(t(i, j), t(i + 1, j), u), lerpf(t(i, j + 1), t(i + 1, j + 1), u), v) / 255.f - .5f) * A.range / bold.em; };
    Face& f = A.face[(int)Font::Medium]; auto list = pad_glyphs(l, f.em, A.range); u32 x = 0, y = A.h, row = 0; std::vector<Glyph> add;
    for (const PadGlyph& g : list) { if (x + (u32)g.w > A.w) { x = 0; y += row; row = 0; } add.push_back({g.code, (u16)x, (u16)y, (u16)g.w, (u16)g.h, g.ox, g.oy, g.adv}); x += (u32)g.w; row = std::max(row, (u32)g.h); }
    A.h = (y + row + 3) & ~3u; px.resize((size_t)A.w * A.h * 4, 0); for (size_t k = 0; k < list.size(); k++) for (int j = 0; j < list[k].h; j++) for (int i = 0; i < list[k].w; i++) std::memset(&px[((size_t)(add[k].y + j) * A.w + (size_t)(add[k].x + i)) * 4], list[k].px[(size_t)(j * list[k].w + i)], 4);
    const f32 rim = A.range * .5f + 1; for (const Glyph& g : add) for (u32 i = 0; i < 2; i++) if (g.code == PAD_PICTURE + i) A.icons[fnv1a(i ? "keys" : "controller")] = {g.x, g.y, g.w, g.h, rim, (u16)std::lround(g.w - 2 * rim), (u16)std::lround(g.h - 2 * rim)};
    f.g.insert(std::lower_bound(f.g.begin(), f.g.end(), add.front().code, [](const Glyph& g, u32 c) { return g.code < c; }), add.begin(), add.end());
}
u32 next_code(std::string_view s, size_t& i) {
    u8 c = (u8)s[i++]; if (c < 0x80) return c;
    int n = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0; if (!n) return 0xFFFD;
    u32 v = c & (0x3Fu >> n); while (n--) { if (i >= s.size() || ((u8)s[i] & 0xC0) != 0x80) return 0xFFFD; v = v << 6 | ((u8)s[i++] & 0x3F); } return v;
}
u32 to_upper(u32 c) { if (c >= 'a' && c <= 'z') return c - 32; if (c >= 0xE0 && c <= 0xFE && c != 0xF7) return c - 32; return c == 0xFF ? 0x178 : c; }
void put_code(std::string& o, u32 c) { if (c < 0x80) o += (char)c; else if (c < 0x800) { o += (char)(0xC0 | c >> 6); o += (char)(0x80 | (c & 63)); } else if (c < 0x10000) { o += (char)(0xE0 | c >> 12); o += (char)(0x80 | (c >> 6 & 63)); o += (char)(0x80 | (c & 63)); } else { o += (char)(0xF0 | c >> 18); o += (char)(0x80 | (c >> 12 & 63)); o += (char)(0x80 | (c >> 6 & 63)); o += (char)(0x80 | (c & 63)); } }
u32 kern_base(u32 c) {                                      // accented letters kern like their base letter
    static constexpr char B[65] = "AAAAAAACEEEEIIIIDNOOOOO\0OUUUUYPsaaaaaaaceeeeiiiionooooo\0ouuuuypy"; return c < 128 ? c : c >= 0xC0 && c <= 0xFF ? (u8)B[c - 0xC0] : 0;
}
bool is_digit(u32 c) { return c >= '0' && c <= '9'; }

// Calls fn(glyph, face, pen x) for every visible glyph; returns the advance width.
template <class F> f32 walk(const TextStyle& t, f32 size, std::string_view s, F&& fn) {
    f32 x = 0; u32 prev = 0; bool any = false; const Face& own = A.face[(int)t.font];
    for (size_t i = 0; i < s.size();) {
        u32 c = next_code(s, i); if (c < 32) continue;
        if (t.font == Font::Display) c = to_upper(c);
        bool natural = is_digit(c) && !t.tab && t.font != Font::Mono; const Face* f = &own; const Glyph* g = find(own, natural ? 0xE000 + c : c);
        if (!g) { f = &A.face[(int)Font::Medium]; g = find(*f, natural ? 0xE000 + c : c); if (!g) g = find(*f, 0xFFFD); if (!g) continue; }
        if (any && f == &own && !(t.tab && (is_digit(c) || is_digit(prev)))) { u32 a = kern_base(prev), b = kern_base(c); if (a && b && !own.kern.empty()) x += own.kern[a * 128 + b] * .001f * size; }
        if (any && t.tab && prev == '$' && is_digit(c)) x -= std::max(0.f, g->ox + (A.range * .5f + 1) / f->em - .06f) * size;      // a narrow 1 in fixed-width figures would stand far from the dollar sign
        fn(*g, *f, x); x += (g->adv + t.track) * size; prev = c; any = true;
    }
    return any ? x - t.track * size : 0;
}
struct Extent { f32 adv = 0, lo = 1e9f, hi = -1e9f; };       // lo..hi = ink
Extent measure(const TextStyle& t, f32 size, std::string_view s) {
    Extent e; f32 pad = A.range * .5f + 1; e.adv = walk(t, size, s, [&](const Glyph& g, const Face& f, f32 x) { if (!g.w) return; f32 l = x + (g.ox + pad / f.em) * size, r = x + (g.ox + (g.w - pad) / f.em) * size; e.lo = std::min(e.lo, l); e.hi = std::max(e.hi, r); });
    if (t.tab || e.hi < e.lo) { e.lo = 0; e.hi = e.adv; } return e;                                                        // fixed-width figures keep their place, whatever the digits are
}
f32 snapped(const TextStyle& t) { if (!t.snap || t.size > 200) return t.size; f32 k = CAP / g_px; return std::max(1.f, std::round(t.size * k)) / k; }

UiCmd& cmd(UiDrawList& d, UiMode m, TexId tex) {
    if (d.cmds.empty() || d.cmds.back().mode != m || d.cmds.back().tex != tex || std::memcmp(&d.cmds.back().clip, &g_clip, sizeof(Rect))) { UiCmd c; c.first_index = (u32)d.indices.size(); c.mode = m; c.tex = tex; c.clip = g_clip; d.cmds.push_back(c); }
    return d.cmds.back();
}
void quad(UiDrawList& d, UiCmd& c, const UiVertex v[4]) { u32 b = (u32)d.verts.size(); d.verts.insert(d.verts.end(), v, v + 4); const u32 q[6] = {b, b + 1, b + 2, b, b + 2, b + 3}; d.indices.insert(d.indices.end(), q, q + 6); c.index_count += 6; }
void box_quad(UiDrawList& d, UiMode m, Rect r, f32 radius, f32 border, Color c) {
    if (!c.a || r.w <= 0 || r.h <= 0) return;
    f32 e = g_px, hx = r.w * .5f, hy = r.h * .5f; radius = std::min(radius, std::min(hx, hy)); vec2 o = mid(r); UiVertex v[4]; const vec2 k[4] = {{-1, -1}, {1, -1}, {1, 1}, {-1, 1}};
    for (int i = 0; i < 4; i++) { vec2 l{k[i].x * (hx + e), k[i].y * (hy + e)}; v[i] = {o + l, l, c, hx, hy, radius, border}; }
    quad(d, cmd(d, m, 0), v);
}
// A strip of points with a one pixel soft edge on both sides. n points along the path, each with its normal.
void ribbon(UiDrawList& d, std::span<const vec2> p, std::span<const vec2> n, f32 w, Color c, bool closed) {
    if (p.size() < 2 || !c.a) return;
    f32 h = std::max(w, g_px) * .5f, in = std::max(0.f, h - g_px * .5f), out = h + g_px * .5f; Color z = c; z.a = 0; if (w < g_px) c.a = (u8)(c.a * w / g_px);
    UiCmd& k = cmd(d, UiMode::Solid, 0); u32 b = (u32)d.verts.size(), m = (u32)p.size();
    for (u32 i = 0; i < m; i++) { UiVertex v; v.color = z; v.pos = p[i] + n[i] * out; d.verts.push_back(v); v.color = c; v.pos = p[i] + n[i] * in; d.verts.push_back(v); v.pos = p[i] - n[i] * in; d.verts.push_back(v); v.color = z; v.pos = p[i] - n[i] * out; d.verts.push_back(v); }
    for (u32 i = 0; i + 1 < m + (closed ? 1 : 0); i++) { u32 s = b + i * 4, t = b + ((i + 1) % m) * 4; for (u32 j = 0; j < 3; j++) { const u32 q[6] = {s + j, t + j, t + j + 1, s + j, t + j + 1, s + j + 1}; d.indices.insert(d.indices.end(), q, q + 6); k.index_count += 6; } }
}
} // namespace

bool (*ui_tex_exists)(const std::string&) = [](const std::string& n) { return vfs_exists("tex/" + n + ".bft"); };
UiEnv& ui_env() { static UiEnv e; return e; }

static constexpr int GRAIN_W = 384, GRAIN_H = 192;
bool ui_init() {
    std::vector<u8> file, px; g_tex.clear(); A = Atlas{};
    if (!vfs_read("ui/ui.bfu", file) || !parse(file, px)) { LOGE("interface font data/ui/ui.bfu is missing or damaged, texts will not show"); A = Atlas{}; return false; }
    add_pad(px); A.tex = gfx_upload_rgba8(px.data(), (int)A.w, (int)A.h, false);
    constexpr int N = 64; std::vector<u8> s(N * N * 4, 255);                                                                // white disc with a gentle falloff: glows and drop shadows
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { f32 u = (x + .5f) / N * 2 - 1, v = (y + .5f) / N * 2 - 1, r = std::sqrt(u * u + v * v), k = r >= 1 ? 0 : (1 - r * r) * (1 - r * r); s[(size_t)(y * N + x) * 4 + 3] = (u8)(k * 255.f + .5f); }
    A.soft = gfx_upload_rgba8(s.data(), N, N, false);
    std::vector<u8> g(GRAIN_W * GRAIN_H * 4, 0); u32 seed = 4; auto rnd = [&] { seed = seed * 1664525u + 1013904223u; return (f32)(seed >> 16) / 65536.f; }; f32 coarse[GRAIN_H / 3 + 2][GRAIN_W / 3 + 2]; for (auto& row : coarse) for (f32& v : row) v = rnd();        // paper: black specks, fine ones over soft ones
    for (int y = 0; y < GRAIN_H; y++) for (int x = 0; x < GRAIN_W; x++) { const f32 u = x / 3.f, v = y / 3.f; const int i = (int)u, j = (int)v; const f32 a = u - (f32)i, b = v - (f32)j, k = lerpf(lerpf(coarse[j][i], coarse[j][i + 1], a), lerpf(coarse[j + 1][i], coarse[j + 1][i + 1], a), b); g[(size_t)(y * GRAIN_W + x) * 4 + 3] = (u8)(sat(.16f * rnd() + .16f * k - .10f) * 255.f); }
    A.grain = gfx_upload_rgba8(g.data(), GRAIN_W, GRAIN_H, false); A.ok = true; return true;
}

// ---- text ----
int ui_words = 0; std::vector<UiText>* ui_texts = nullptr; std::vector<Rect>* ui_ink = nullptr;
f32 text(UiDrawList& d, const TextStyle& t, vec2 pos, std::string_view s) {
    if (!A.ok || s.empty() || !t.color.a) return 0;
    s = tr(s); if (t.color.a > 40) { bool in = false; for (char ch : s) { u8 u = (u8)ch; if (u == ' ') in = false; else if (!in && (std::isalnum(u) || (u >= 0x80 && u != 0xC2 && u != 0xB7 && u != 0xE2))) { in = true; ui_words++; } } }
    f32 size = snapped(t); Extent e = measure(t, size, s); f32 wide = e.hi - e.lo, x = pos.x - e.lo - (t.align == 0 ? wide * .5f : t.align > 0 ? wide : 0.f), base = pos.y + CAP * t.size;
    if (t.snap) { base = std::round((base + (size - t.size) * CAP * .5f) / g_px) * g_px; x = std::round(x / g_px) * g_px; }
    auto pass = [&](Color c, vec2 off, f32 soft, f32 grow) {
        UiCmd& k = cmd(d, UiMode::Sdf, A.tex); f32 iw = 1.f / A.w, ih = 1.f / A.h;
        walk(t, size, s, [&](const Glyph& g, const Face& f, f32 gx) {
            if (!g.w) return;
            f32 q = size / f.em, x0 = x + off.x + gx + g.ox * size, y0 = base + off.y + g.oy * size, x1 = x0 + g.w * q, y1 = y0 + g.h * q, s0 = (base + off.y - y0) * t.slant, s1 = (base + off.y - y1) * t.slant, u0 = g.x * iw, v0 = g.y * ih, u1 = (g.x + g.w) * iw, v1 = (g.y + g.h) * ih, p1 = grow + t.bold * f.em / A.range;
            const UiVertex v[4] = {{{x0 + s0, y0}, {u0, v0}, c, soft, p1, A.range}, {{x1 + s0, y0}, {u1, v0}, c, soft, p1, A.range}, {{x1 + s1, y1}, {u1, v1}, c, soft, p1, A.range}, {{x0 + s1, y1}, {u0, v1}, c, soft, p1, A.range}}; quad(d, k, v);
        });
    };
    if (t.glow > 0) pass(fade(t.glow_color, t.glow), {0, 0}, .30f, .16f);
    if (t.shadow > 0) pass(fade(pal::black, t.shadow * (t.color.a / 255.f)), {0, std::max(g_px, size * .035f)}, .16f, .10f);
    const u32 first = (u32)d.verts.size(); pass(t.color, {0, 0}, 0, 0); if (ui_texts) ui_texts->push_back({&d, first, (u32)d.verts.size(), g_clip, std::string(s)}); if (ui_ink && t.color.a > 60) ui_ink->push_back({x + e.lo, base - CAP * size, wide, CAP * size}); return wide;
}
f32 text_w(const TextStyle& t, std::string_view s) { if (!A.ok || s.empty()) return 0; Extent e = measure(t, snapped(t), tr(s)); return e.hi - e.lo; }
f32 text_mid(UiDrawList& d, const TextStyle& t, vec2 pos, std::string_view s) { return text(d, t, {pos.x, pos.y - CAP * t.size * .5f}, s); }
f32 ui_cover = 0; std::vector<std::string> ui_cut;
f32 text_fit(UiDrawList& d, TextStyle t, vec2 pos, f32 max_w, std::string_view s) {
    s = tr(s); f32 w = text_w(t, s), low = t.size * .8f; for (int i = 0; i < 6 && w > max_w && t.size > low; i++) { const f32 was = snapped(t); t.size = std::max(low, t.size * max_w / w * .995f); if (t.snap && t.size <= 200 && snapped(t) == was) t.size = std::max(low, was - g_px / CAP); w = text_w(t, s); }        // smaller first, cut only when that is not enough. Letters are whole pixels high: on small screens the next smaller size is a real step away
    if (w <= max_w + .5f) return text_mid(d, t, pos, s);
    if (ui_cut.size() < 64 && std::find(ui_cut.begin(), ui_cut.end(), s) == ui_cut.end()) ui_cut.emplace_back(s);
    std::string cut(s); while (!cut.empty() && text_w(t, cut + "…") > max_w) { do cut.pop_back(); while (!cut.empty() && ((u8)cut.back() & 0xC0) == 0x80); if (!cut.empty() && (u8)cut.back() >= 0xC0) cut.pop_back(); while (!cut.empty() && cut.back() == ' ') cut.pop_back(); }
    return text_mid(d, t, pos, cut + "…");
}
std::vector<std::string> text_wrap(const TextStyle& t, f32 max_w, std::string_view s) {
    std::vector<std::string> out; std::string line; size_t i = 0; s = tr(s);
    while (i <= s.size()) {
        size_t e = s.find_first_of(" \n", i); if (e == std::string_view::npos) e = s.size(); std::string word(s.substr(i, e - i)), next = line.empty() ? word : line + " " + word;
        if (!line.empty() && text_w(t, next) > max_w) { out.push_back(line); line = word; } else line = next;
        if (e < s.size() && s[e] == '\n') { out.push_back(line); line.clear(); } if (e == s.size()) break; i = e + 1;
    }
    if (!line.empty()) out.push_back(line);
    return out;
}
f32 text_block(UiDrawList& d, const TextStyle& t, vec2 pos, f32 max_w, std::string_view s, f32 line) { f32 y = pos.y; for (auto& l : text_wrap(t, max_w, s)) { text(d, t, {pos.x, y}, l); y += t.size * line; } return y - pos.y; }
Str::Str(const char* f, ...) { va_list a; va_start(a, f); n = std::clamp(std::vsnprintf(b, sizeof b, trf(f), a), 0, (int)sizeof b - 1); va_end(a); }
std::string upper(std::string_view s) { std::string o; s = tr(s); for (size_t i = 0; i < s.size();) put_code(o, to_upper(next_code(s, i))); return o; }
std::string money_text(i64 v) { std::string n = std::to_string(v < 0 ? -v : v); for (int i = (int)n.size() - 3; i > 0; i -= 3) n.insert((size_t)i, ","); return (v < 0 ? "-$" : "$") + n; }
std::string clock_text(f32 s, bool tenths) { s = std::max(0.f, s); if (tenths) { int t = (int)(s * 10.f); return strf("%d:%02d.%d", t / 600, t / 10 % 60, t % 10); } int t = (int)std::ceil(s - .001f); return t >= 3600 ? strf("%d:%02d:%02d", t / 3600, t / 60 % 60, t % 60) : strf("%d:%02d", t / 60, t % 60); }
f32 ui_text(UiDrawList& d, Font f, f32 size, vec2 pos, std::string_view s, Color c, int align, f32 shadow) { set_scale(d); TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return text(d, t, pos, s); }
f32 ui_text_width(Font f, f32 size, std::string_view s) { TextStyle t; t.font = f; t.size = size; return text_w(t, s); }

// ---- shapes ----
void set_scale(const UiDrawList& d) { g_px = d.px > .01f ? 1.f / d.px : 1.f; }
f32 px_size() { return g_px; }
void ui_rect(UiDrawList& d, Rect r, Color c) { if (!c.a || r.w <= 0 || r.h <= 0) return; const UiVertex v[4] = {{{r.x, r.y}, {}, c}, {{r.x + r.w, r.y}, {}, c}, {{r.x + r.w, r.y + r.h}, {}, c}, {{r.x, r.y + r.h}, {}, c}}; quad(d, cmd(d, UiMode::Solid, 0), v); }
void ui_round(UiDrawList& d, Rect r, f32 radius, Color fill, f32 border, Color edge) { box_quad(d, UiMode::RoundRect, r, radius, 0, fill); if (border > 0) box_quad(d, UiMode::RoundRect, r, radius, std::max(border, g_px), edge); }
void round_v(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom) { const size_t n = d.verts.size(); box_quad(d, UiMode::RoundRect, r, radius, 0, top.a ? top : bottom); if (d.verts.size() == n + 4) { d.verts[n].color = d.verts[n + 1].color = top; d.verts[n + 2].color = d.verts[n + 3].color = bottom; } }
void paper(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom) { round_v(d, r, radius, top, bottom); ui_image(d, A.grain, r, rgba(0xffffff, top.a / 255.f), {0, 0, std::min(1.f, r.w / GRAIN_W), std::min(1.f, r.h / GRAIN_H)}); }
void curve(UiDrawList& d, std::span<const vec2> p, f32 w, Color c) { vec2 n[64]; const size_t m = std::min<size_t>(p.size(), 64); if (m < 2) return; for (size_t i = 0; i < m; i++) { const vec2 t = p[std::min(i + 1, m - 1)] - p[i ? i - 1 : 0]; const f32 l = std::max(length(t), 1e-5f); n[i] = {-t.y / l, t.x / l}; } ribbon(d, p.first(m), {n, m}, w, c, false); }
void frame(UiDrawList& d, Rect r, f32 radius, f32 w, Color c) { box_quad(d, UiMode::RoundRect, r, radius, std::max(w, g_px), c); }
void glass(UiDrawList& d, Rect r, f32 radius, f32 dark, f32 edge) {
    box_quad(d, UiMode::BlurBehind, r, radius, 0, pal::white); box_quad(d, UiMode::RoundRect, r, radius, 0, rgba(0x0A0C0C, dark));
    if (edge > 0) box_quad(d, UiMode::RoundRect, r, radius, g_px, rgba(0xffffff, edge));
}
void ui_panel(UiDrawList& d, Rect r, f32 radius, f32 dark) { set_scale(d); glass(d, r, radius, dark); }
void grad_v(UiDrawList& d, Rect r, Color a, Color b) { if (r.w <= 0 || r.h <= 0) return; const UiVertex v[4] = {{{r.x, r.y}, {}, a}, {{r.x + r.w, r.y}, {}, a}, {{r.x + r.w, r.y + r.h}, {}, b}, {{r.x, r.y + r.h}, {}, b}}; quad(d, cmd(d, UiMode::Solid, 0), v); }
void grad_h(UiDrawList& d, Rect r, Color a, Color b) { if (r.w <= 0 || r.h <= 0) return; const UiVertex v[4] = {{{r.x, r.y}, {}, a}, {{r.x + r.w, r.y}, {}, b}, {{r.x + r.w, r.y + r.h}, {}, b}, {{r.x, r.y + r.h}, {}, a}}; quad(d, cmd(d, UiMode::Solid, 0), v); }
void image_quad(UiDrawList& d, TexId t, const vec2 p[4], const vec2 uv[4], Color c) { if (!t || !c.a) return; const UiVertex v[4] = {{p[0], uv[0], c}, {p[1], uv[1], c}, {p[2], uv[2], c}, {p[3], uv[3], c}}; quad(d, cmd(d, UiMode::Image, t), v); }
void ui_image(UiDrawList& d, TexId t, Rect r, Color tint, Rect uv) { const vec2 p[4] = {{r.x, r.y}, {r.x + r.w, r.y}, {r.x + r.w, r.y + r.h}, {r.x, r.y + r.h}}, q[4] = {{uv.x, uv.y}, {uv.x + uv.w, uv.y}, {uv.x + uv.w, uv.y + uv.h}, {uv.x, uv.y + uv.h}}; image_quad(d, t, p, q, tint); }
void soft_oval(UiDrawList& d, vec2 c, f32 rx, f32 ry, Color col) { ui_image(d, A.soft, {c.x - rx, c.y - ry, 2 * rx, 2 * ry}, col); }
void soft_dot(UiDrawList& d, vec2 c, f32 r, Color col) { soft_oval(d, c, r, r, col); }
void soft_box(UiDrawList& d, Rect r, f32 s, Color c) {        // nine-slice of the soft disc
    if (!c.a || r.w <= 0 || r.h <= 0) return;
    f32 in = std::min(s, std::min(r.w, r.h) * .5f); const f32 X[4] = {r.x - s, r.x + in, r.x + r.w - in, r.x + r.w + s}, Y[4] = {r.y - s, r.y + in, r.y + r.h - in, r.y + r.h + s}, U[4] = {0, .5f, .5f, 1};
    for (int y = 0; y < 3; y++) for (int x = 0; x < 3; x++) ui_image(d, A.soft, {X[x], Y[y], X[x + 1] - X[x], Y[y + 1] - Y[y]}, c, {U[x], U[y], U[x + 1] - U[x], U[y + 1] - U[y]});
}
void ui_line(UiDrawList& d, vec2 a, vec2 b, f32 w, Color c) { vec2 t = b - a; f32 l = length(t); if (l < 1e-4f) return; t = t * (1.f / l); vec2 n{-t.y, t.x}; const vec2 p[2] = {a, b}, q[2] = {n, n}; ribbon(d, p, q, w, c, false); }
void ui_arc(UiDrawList& d, vec2 c, f32 r, f32 w, f32 a0, f32 a1, Color col) {
    if (a1 < a0) std::swap(a0, a1);
    f32 span = std::min(a1 - a0, TAU); bool closed = span > TAU - 1e-3f; int n = std::clamp((int)(span * std::sqrt(std::max(r, 1.f) / g_px) * 1.6f), 3, 160); vec2 p[161], q[161]; int m = closed ? n : n + 1;
    for (int i = 0; i < m; i++) { f32 a = a0 + span * i / n; q[i] = {std::sin(a), -std::cos(a)}; p[i] = c + q[i] * r; }
    ribbon(d, {p, (size_t)m}, {q, (size_t)m}, w, col, closed);
}
void poly(UiDrawList& d, std::span<const vec2> p, Color c) {
    size_t n = p.size(); if (n < 3 || n > 64 || !c.a) return;
    f32 area = 0; for (size_t i = 0; i < n; i++) { vec2 a = p[i], b = p[(i + 1) % n]; area += a.x * b.y - b.x * a.y; } f32 sg = area < 0 ? -1.f : 1.f; Color z = c; z.a = 0;
    UiCmd& k = cmd(d, UiMode::Solid, 0); u32 b = (u32)d.verts.size();
    for (size_t i = 0; i < n; i++) {                        // push every corner out and in along the bisector of its two edges
        vec2 e0 = p[i] - p[(i + n - 1) % n], e1 = p[(i + 1) % n] - p[i]; f32 l0 = std::max(length(e0), 1e-5f), l1 = std::max(length(e1), 1e-5f); vec2 n0{e0.y / l0 * sg, -e0.x / l0 * sg}, n1{e1.y / l1 * sg, -e1.x / l1 * sg}, m = n0 + n1; f32 q = std::max(dot(m, m), .35f); m = m * (2.f / q);
        UiVertex v; v.color = c; v.pos = p[i] - m * (g_px * .5f); d.verts.push_back(v); v.color = z; v.pos = p[i] + m * (g_px * .5f); d.verts.push_back(v);
    }
    for (u32 i = 1; i + 1 < n; i++) { const u32 q[3] = {b, b + i * 2, b + (i + 1) * 2}; d.indices.insert(d.indices.end(), q, q + 3); k.index_count += 3; }
    for (u32 i = 0; i < n; i++) { u32 s = b + i * 2, t = b + (u32)((i + 1) % n) * 2; const u32 q[6] = {s, s + 1, t + 1, s, t + 1, t}; d.indices.insert(d.indices.end(), q, q + 6); k.index_count += 6; }
}
static void band(UiDrawList& d, UiMode mode, std::span<const vec2> a, std::span<const vec2> b, std::span<const Color> ca, std::span<const Color> cb) {
    size_t n = std::min({a.size(), b.size(), ca.size(), cb.size()}); if (n < 2) return; UiCmd& k = cmd(d, mode, 0); u32 s = (u32)d.verts.size();
    for (size_t i = 0; i < n; i++) { UiVertex v; v.pos = a[i]; v.color = ca[i]; d.verts.push_back(v); v.pos = b[i]; v.color = cb[i]; d.verts.push_back(v); }
    for (u32 i = 0; i + 1 < n; i++) { u32 q = s + i * 2; const u32 t[6] = {q, q + 1, q + 3, q, q + 3, q + 2}; d.indices.insert(d.indices.end(), t, t + 6); k.index_count += 6; }
}
f32 icon_aspect(std::string_view name) { auto it = A.icons.find(fnv1a(name)); return it == A.icons.end() ? 0.f : (f32)it->second.bw / it->second.bh; }
void strip(UiDrawList& d, std::span<const vec2> a, std::span<const vec2> b, std::span<const Color> ca, std::span<const Color> cb) { band(d, UiMode::Solid, a, b, ca, cb); }
void blur_strip(UiDrawList& d, std::span<const vec2> a, std::span<const vec2> b, std::span<const Color> ca, std::span<const Color> cb) { band(d, UiMode::BlurBehind, a, b, ca, cb); }
std::vector<std::string> ui_no_picture;
bool icon(UiDrawList& d, std::string_view name, Rect box, Color c, f32 shadow, f32 turn) {
    auto it = A.icons.find(fnv1a(name)); if (it == A.icons.end()) { if (std::find(ui_no_picture.begin(), ui_no_picture.end(), name) == ui_no_picture.end()) ui_no_picture.emplace_back(name); return false; }
    const IconRec& q = it->second; f32 k = std::min(box.w / q.bw, box.h / q.bh); vec2 o = mid(box); f32 hx = (q.bw * .5f + q.pad) * k, hy = (q.bh * .5f + q.pad) * k, u0 = (f32)q.x / A.w, v0 = (f32)q.y / A.h, u1 = u0 + (q.bw + 2 * q.pad) / A.w, v1 = v0 + (q.bh + 2 * q.pad) / A.h, cs = std::cos(turn), sn = std::sin(turn);
    auto pass = [&](Color col, vec2 off, f32 soft, f32 grow) { UiVertex v[4]; const vec2 e[4] = {{-hx, -hy}, {hx, -hy}, {hx, hy}, {-hx, hy}}, uv[4] = {{u0, v0}, {u1, v0}, {u1, v1}, {u0, v1}}; for (int i = 0; i < 4; i++) v[i] = {o + off + vec2{e[i].x * cs - e[i].y * sn, e[i].x * sn + e[i].y * cs}, uv[i], col, soft, grow, A.range}; quad(d, cmd(d, UiMode::Sdf, A.tex), v); };
    if (shadow > 0) pass(fade(pal::black, shadow * (c.a / 255.f)), {0, g_px}, .16f, .08f);
    pass(c, {0, 0}, 0, 0); return true;
}
TexId ui_tex(std::string_view name) { std::string n(name); auto it = g_tex.find(n); if (it != g_tex.end()) return it->second; TexId t = ui_tex_exists(n) ? gfx_texture(n) : 0; g_tex[n] = t; return t; }
bool weapon_icon(UiDrawList& d, WeaponId id, Rect box, Color c, f32 shadow) {
    if (id == WeaponId::None || id >= WeaponId::COUNT) return false;
    if (TexId t = ui_tex(std::string("ui/") + wdef(id).icon)) {
        vec2 s = gfx_texture_size(t); if (s.x < 1 || s.y < 1) return false; f32 k = std::min(box.w / s.x, box.h / s.y); Rect r = around(mid(box), s.x * k, s.y * k);
        if (shadow > 0) ui_image(d, t, {r.x + g_px, r.y + 2 * g_px, r.w, r.h}, fade(pal::black, shadow * (c.a / 255.f)));
        ui_image(d, t, r, c); return true;
    }
    return icon(d, wdef(id).icon, box, c, shadow);
}
// The mouse buttons are drawn as a small mouse with the button filled in, everything else as its name.
static const char* mouse_icon(std::string_view label) { return label == "Left mouse" ? "mouse_l" : label == "Right mouse" ? "mouse_r" : label == "Middle mouse" ? "mouse_m" : nullptr; }
// A button of the controller has no key around it: its own shape, light, with a dark letter, and "hold" in front of it when a short press does something else.
std::string pad_char(u32 code) { std::string o; put_code(o, code); return o; }
bool pad_label(std::string_view s) { size_t i = 0; if (s.empty()) return false; const u32 c = next_code(s, i); return c >= PAD_CHAR && c < PAD_CHAR + PAD_FULL; }
static constexpr f32 PAD_SIZE = 1.06f;                      // a round button is a little larger than a key cap, then both look the same
static f32 pad_cap(UiDrawList* d, vec2 c, std::string_view label, f32 h, Color face, Color ink) {
    const f32 size = h * PAD_SIZE, a = face.a / 255.f; const Face& f = A.face[(int)Font::Medium]; f32 w = 0, x = 0; u32 code[4]; int n = 0; for (size_t i = 0; i < label.size() && n < 4;) { code[n] = next_code(label, i); if (const Glyph* g = find(f, code[n])) { w += g->adv * size + (code[n] == PAD_HOLD ? h * .12f : 0.f); n++; } } if (!d) return w;
    x = std::round((c.x - w * .5f) / g_px) * g_px; const f32 base = std::round((c.y + .35f * size) / g_px) * g_px; auto stamp = [&](u32 which, Color k, f32 soft, f32 grow, bool counts) { const Glyph* g = find(f, which); if (!g) return;
        const f32 q = size / f.em, x0 = x + g->ox * size, y0 = base + g->oy * size, x1 = x0 + g->w * q, y1 = y0 + g->h * q, u0 = (f32)g->x / A.w, v0 = (f32)g->y / A.h, u1 = (f32)(g->x + g->w) / A.w, v1 = (f32)(g->y + g->h) / A.h; const u32 first = (u32)d->verts.size();
        const UiVertex v[4] = {{{x0, y0}, {u0, v0}, k, soft, grow, A.range}, {{x1, y0}, {u1, v0}, k, soft, grow, A.range}, {{x1, y1}, {u1, v1}, k, soft, grow, A.range}, {{x0, y1}, {u0, v1}, k, soft, grow, A.range}}; quad(*d, cmd(*d, UiMode::Sdf, A.tex), v);
        if (counts && ui_texts) ui_texts->push_back({d, first, (u32)d->verts.size(), g_clip, std::string(label)}); if (counts && ui_ink && k.a > 60) ui_ink->push_back({x, c.y - h * .5f, g->adv * size, h}); };
    for (int i = 0; i < n; i++) { const Glyph* g = find(f, code[i]); if (code[i] == PAD_HOLD) { stamp(code[i], rgba(0, .7f * a), .16f, .12f, false); stamp(code[i], face, 0, 0, true); x += h * .12f; } else { ink.a = face.a; stamp(code[i] + PAD_FULL, rgba(0, .55f * a), .10f, .16f, false); stamp(code[i] + PAD_FULL, ink, 0, 0, false); stamp(code[i], face, 0, 0, true); } x += g->adv * size; }
    return w;
}
void pad_shape(UiDrawList& d, u32 code, vec2 c, f32 em, Color k, f32 grow, f32 soft) {
    const Face& f = A.face[(int)Font::Medium]; const Glyph* g = find(f, code); if (!g) return; const f32 q = em / f.em, x0 = c.x - g->w * q * .5f, y0 = c.y - g->h * q * .5f, x1 = x0 + g->w * q, y1 = y0 + g->h * q, u0 = (f32)g->x / A.w, v0 = (f32)g->y / A.h, u1 = (f32)(g->x + g->w) / A.w, v1 = (f32)(g->y + g->h) / A.h;
    const UiVertex v[4] = {{{x0, y0}, {u0, v0}, k, soft, grow, A.range}, {{x1, y0}, {u1, v0}, k, soft, grow, A.range}, {{x1, y1}, {u1, v1}, k, soft, grow, A.range}, {{x0, y1}, {u0, v1}, k, soft, grow, A.range}}; quad(d, cmd(d, UiMode::Sdf, A.tex), v);
}
f32 key_cap_w(std::string_view label, f32 h) { if (mouse_icon(label)) return h; if (pad_label(label)) { UiDrawList* no = nullptr; return pad_cap(no, {}, label, h, {}, {}); } TextStyle t; t.font = Font::Bold; t.size = h * .76f; return std::max(h, text_w(t, label) + h * .62f); }
static bool arrow_key(std::string_view label, vec2& to) { static constexpr struct { const char* s; vec2 v; } A4[] = {{"→", {1, 0}}, {"←", {-1, 0}}, {"↓", {0, 1}}, {"↑", {0, -1}}}; for (auto& q : A4) if (label == q.s) { to = q.v; return true; } return false; }      // the letters have only tiny ones
f32 key_cap(UiDrawList& d, vec2 c, std::string_view label, f32 h, Color face, Color ink) {
    if (pad_label(label)) return pad_cap(&d, c, label, h, face, ink);
    f32 w = key_cap_w(label, h), a = face.a / 255.f; Rect r = around(c, w, h); r.x = std::round(r.x / g_px) * g_px; r.y = std::round(r.y / g_px) * g_px;
    ui_round(d, {r.x - 2, r.y - 2, r.w + 4, r.h + 4}, 6, rgba(0x000000, .55f * a)); ui_round(d, r, 4, face); ui_round(d, {r.x + 1, r.y + r.h - h * .10f, r.w - 2, h * .10f}, 2, rgba(0x000000, .14f * a));
    if (const char* m = mouse_icon(label)) { ink.a = face.a; icon(d, m, around({r.x + r.w * .5f, r.y + r.h * .48f}, h * .80f, h * .80f), ink); return w; }
    if (vec2 v; arrow_key(label, v)) { ink.a = face.a; const vec2 m{r.x + r.w * .5f, r.y + r.h * .47f}, n{-v.y, v.x}, tip = m + v * (h * .27f), foot = m - v * (h * .25f); ui_line(d, foot, tip - v * (h * .16f), h * .11f, ink); const vec2 head[3] = {tip, tip - v * (h * .27f) + n * (h * .22f), tip - v * (h * .27f) - n * (h * .22f)}; poly(d, head, ink); return w; }
    TextStyle t; t.font = Font::Bold; t.size = h * .76f; t.color = ink; t.color.a = face.a; t.align = 0; t.shadow = 0; text_mid(d, t, {r.x + r.w * .5f, r.y + r.h * .5f}, label); return w;
}
static bool aims_twice(const Settings& cfg) { return cfg.aim_twice && !ui_env().pad; }      // two quick presses of the aim button are the knife: not on a controller, and not when he has switched it off
KeyLine key_line(int i) { const KeyLine q = KEY_LINES[i]; return ui_env().pad && std::string_view(q.act).starts_with("mouse_slower") ? KeyLine{"look", "Look around"} : q; }
f32 key_row(UiDrawList* d, vec2 left, std::string_view acts, const Settings& cfg, f32 h, f32 a) {
    const bool pad = ui_env().pad; if (pad && acts == "forward left back right") acts = "walk"; std::string last;      // walk, look: a whole stick, only on a controller
    f32 x = left.x; const bool alone = acts.find(' ') == std::string_view::npos; for (bool more = true; more;) {
        const size_t e = acts.find(' '); std::string_view one = acts.substr(0, e); more = e != std::string_view::npos; if (more) acts.remove_prefix(e + 1); bool twice = one.ends_with("*2"); if (twice) { one.remove_suffix(2); if (!aims_twice(cfg)) { if (!alone) continue; one = "melee"; twice = false; } }
        const std::string k = one.empty() ? pad ? key_label(CODE_PAD + 6) : "Esc" : pad && (one == "walk" || one == "look") ? pad_char(PAD_CHAR + (u32)ui_env().pad_kind * 64 + PAD_STICK + (u32)((one == "look") != cfg.pad_swap)) : key_label(key_for(cfg, one)); if (k == last) { if (!more) x -= h * .2f; continue; } last = k;      // both guns are on one button
        const f32 w = key_cap_w(k, h); if (d) key_cap(*d, {x + w * .5f, left.y}, k, h, fade(rgba(0xE9ECEA), a)); x += w;
        if (twice) { TextStyle t; t.font = Font::Bold; t.size = h * .74f; t.color = fade(pal::white, a); t.align = -1; t.shadow = .6f; if (d) text_mid(*d, t, {x + 4, left.y}, "x2"); x += 4 + text_w(t, "x2"); }
        if (more) x += h * .2f; }
    return x - left.x;
}
// ---- walkie-talkie ----
void radio_icon(UiDrawList& d, vec2 c, f32 h, Color k, bool off, f32 shadow) { icon(d, off ? "radio_off" : "radio", around(c, h, h), k, shadow); }
f32 voice_bars(UiDrawList& d, vec2 left, f32 h, f32 level, f64 time, Color k) {              // every bar answers a little differently: it looks like speech, not like one block
    const f32 w = h * .13f, gap = h * .12f, a = k.a / 255.f; static constexpr f32 SHARE[4] = {.66f, 1.f, .82f, .5f}; for (int pass = 0; pass < 2; pass++) for (int i = 0; i < 4; i++) {
        const f32 wave = .74f + .26f * std::sin((f32)std::fmod(time * (9.1 + 2.3 * i), (f64)TAU) + i * 1.7f), t = std::max(w, h * sat(level * SHARE[i] * wave * 1.2f)), e = pass ? 0.f : 1.6f; const Rect r{left.x + i * (w + gap) - e, left.y - t * .5f - e, w + 2 * e, t + 2 * e}; ui_round(d, r, r.w * .5f, pass ? k : rgba(0, .5f * a)); }
    return 4 * w + 3 * gap;
}
void voice_mark(UiDrawList& d, vec2 c, int i, int me, f32 heat, f32 h) {
    const UiRadio& r = ui_env().radio; const bool off = r.muted >> i & 1, talks = !off && (i == me ? r.mine : r.talking >> i & 1), open = i == me && r.open; const f32 v = talks ? sat(r.level[i]) : 0; const Color k = off ? pal::amber : talks || open ? pal::player[i & 3] : mix(pal::faint, pal::white, heat);
    if (talks) { const f32 q = h * (.62f + .30f * v); soft_dot(d, c, q * 1.5f, fade(pal::player[i & 3], .22f + .30f * v)); ui_arc(d, c, q, 2, 0, TAU, fade(pal::player[i & 3], .35f + .55f * v)); }      // a ring that swells with the voice
    radio_icon(d, c, h, k, off, .5f);
}
// A key in the middle of a sentence. Two of them on one button of a controller, one for a long press: "Hold" in front of it is enough, and "Press" becomes "Hold".
static std::string key_after(std::string& before, int code) {
    if (code < PAD_LONG) return key_label(code); std::string_view t = before; while (t.ends_with(' ')) t.remove_suffix(1); auto last = [&](std::string_view w) { return t.ends_with(w) && (t.size() == w.size() || t[t.size() - w.size() - 1] == ' '); };
    if (last("Hold") || last("hold")) return key_label(code - PAD_LONG); if (last("Press") || last("press")) { const size_t at = t.size() - 5; before.replace(at, 5, before[at] == 'P' ? "Hold" : "hold"); return key_label(code - PAD_LONG); } return key_label(code);
}
std::string with_keys(const char* s, const Settings& cfg) {
    std::string o; for (const char* p = s; *p; p++) { if (*p != '{') { o += *p; continue; } const char* q = std::strchr(p, '}'); if (!q) break; std::string_view id(p + 1, (size_t)(q - p - 1)); p = q; if (id == "aim" && !aims_twice(cfg) && std::string_view(q + 1).starts_with(" twice")) { id = "melee"; p += 6; } o += key_after(o, key_for(cfg, id)); } return o; }
struct KeyText {                                            // a sentence with the key cap in it, taken apart
    std::string a; std::string_view b; std::string key; bool cap = false; f32 h, gap, kw, wa, wb, w;
    KeyText(const TextStyle& t, std::string_view s, const Settings& cfg) : a(s) {
        for (size_t i = s.find_first_of("FN^"); i != std::string_view::npos; i = s.find_first_of("FN^", i + 1)) if ((i == 0 || s[i - 1] == ' ') && (i + 1 == s.size() || s[i + 1] == ' ' || s[i + 1] == ',')) { a = s.substr(0, i ? i - 1 : 0); b = s.substr(i + 1); while (!b.empty() && b[0] == ' ') b.remove_prefix(1); cap = true; key = key_after(a, key_for(cfg, s[i] == 'F' ? "use" : s[i] == 'N' ? "ready" : "forward")); break; }
        h = t.size * 1.22f; gap = t.size * .42f; kw = cap ? key_cap_w(key, h) : 0; wa = a.empty() ? 0 : text_w(t, a) + (cap ? gap : 0); wb = b.empty() ? 0 : text_w(t, b) + gap; w = wa + kw + wb; }
};
f32 key_text_w(const TextStyle& t, std::string_view s, const Settings& cfg) { return KeyText(t, s, cfg).w; }
f32 key_text(UiDrawList& d, const TextStyle& base, vec2 c, std::string_view s, const Settings& cfg, f32 hold) {
    TextStyle t = base; t.align = -1; const KeyText q(t, s, cfg); const auto& [a, b, key, cap, h, gap, kw, wa, wb, w] = q; f32 x = c.x - w * .5f;
    if (!a.empty()) text_mid(d, t, {x, c.y}, a);
    x += wa;
    if (cap) { vec2 k{x + kw * .5f, c.y}; if (hold >= 0) { Rect r = around(k, kw + 14, h + 14); f32 per = 2 * (r.w + r.h), left = per * sat(hold); frame(d, r, 6, 3, fade(rgba(0xffffff, .28f), t.color.a / 255.f));     // the ring runs around the cap, clockwise from the top middle
            const vec2 q[6] = {{k.x, r.y + 1.5f}, {r.x + r.w - 1.5f, r.y + 1.5f}, {r.x + r.w - 1.5f, r.y + r.h - 1.5f}, {r.x + 1.5f, r.y + r.h - 1.5f}, {r.x + 1.5f, r.y + 1.5f}, {k.x, r.y + 1.5f}}; for (int i = 0; i < 5 && left > 0; i++) { vec2 e = q[i + 1] - q[i]; f32 l = length(e), u = std::min(1.f, left / l); ui_line(d, q[i], q[i] + e * u, 4, fade(pal::amber, t.color.a / 255.f)); left -= l; } }
        key_cap(d, k, key, h, fade(rgba(0xE9ECEA), t.color.a / 255.f)); x += kw + gap; }
    if (!b.empty()) text_mid(d, t, {x, c.y}, b);
    return w;
}
void meter(UiDrawList& d, Rect r, f32 v, Color fill, Color back) { ui_rect(d, r, back); ui_rect(d, {r.x, r.y, r.w * sat(v), r.h}, fill); }
void ring(UiDrawList& d, vec2 c, f32 r, f32 w, f32 v, Color fill, Color back) { ui_arc(d, c, r, w, 0, TAU, back); if (v > .002f) ui_arc(d, c, r, w, 0, TAU * sat(v), fill); }
void hatch(UiDrawList& d, Rect r, f32 step, f32 w, Color c) { ClipTo k(d, r); for (f32 x = r.x - r.h; x < r.x + r.w; x += step) { const vec2 p[4] = {{x, r.y + r.h}, {x + r.h, r.y}, {x + r.h + w, r.y}, {x + w, r.y + r.h}}; poly(d, p, c); } }

ClipTo::ClipTo(UiDrawList& dl, Rect r) : d(dl), old(g_clip) {
    if (old.w > 0) { f32 x1 = std::min(r.x + r.w, old.x + old.w), y1 = std::min(r.y + r.h, old.y + old.h); r.x = std::max(r.x, old.x); r.y = std::max(r.y, old.y); r.w = std::max(.01f, x1 - r.x); r.h = std::max(.01f, y1 - r.y); }
    g_clip = r;
}
ClipTo::~ClipTo() { g_clip = old; }
Unclipped::Unclipped() : old(g_clip) { g_clip = {}; }
Unclipped::~Unclipped() { g_clip = old; }
void append(UiDrawList& d, const UiDrawList& o, vec2 at, f32 k, Rect clip) {
    const u32 v0 = (u32)d.verts.size(); d.verts.insert(d.verts.end(), o.verts.begin(), o.verts.end()); for (size_t i = v0; i < d.verts.size(); i++) d.verts[i].pos = at + d.verts[i].pos * k;
    for (const UiCmd& c : o.cmds) {
        if (!c.index_count || c.mode == UiMode::BlurBehind) continue;
        Rect r = clip; if (c.clip.w > 0) { const f32 x0 = std::max(r.x, at.x + c.clip.x * k), y0 = std::max(r.y, at.y + c.clip.y * k), x1 = std::min(r.x + r.w, at.x + (c.clip.x + c.clip.w) * k), y1 = std::min(r.y + r.h, at.y + (c.clip.y + c.clip.h) * k); if (x1 <= x0 || y1 <= y0) continue; r = {x0, y0, x1 - x0, y1 - y0}; }
        UiCmd q = c; q.clip = r; q.first_index = (u32)d.indices.size(); u32 low = ~0u, high = 0; for (u32 i = 0; i < c.index_count; i++) { const u32 v = v0 + o.indices[c.first_index + i]; d.indices.push_back(v); low = std::min(low, v); high = std::max(high, v); } d.cmds.push_back(q);
        if (c.mode == UiMode::RoundRect) for (u32 v = low; v <= high; v++) { UiVertex& p = d.verts[v]; p.uv = p.uv * k; p.p0 *= k; p.p1 *= k; p.p2 *= k; p.p3 *= k; }      // a command uses a run of corners of its own
    }
}
void append_quad(UiDrawList& d, const UiDrawList& o, vec2 size, const vec2 p[4]) {
    const vec2 a = p[1] - p[2], b = p[3] - p[2], s = p[0] - p[1] + p[2] - p[3]; const f32 k = a.x * b.y - b.x * a.y; if (std::fabs(k) < 1e-4f || size.x <= 0 || size.y <= 0) return;
    const f32 g = (s.x * b.y - b.x * s.y) / k, h = (a.x * s.y - s.x * a.y) / k; const vec2 u = p[1] - p[0] + p[1] * g, v = p[3] - p[0] + p[3] * h; const u32 v0 = (u32)d.verts.size(); d.verts.insert(d.verts.end(), o.verts.begin(), o.verts.end());
    for (size_t i = v0; i < d.verts.size(); i++) { const f32 x = d.verts[i].pos.x / size.x, y = d.verts[i].pos.y / size.y, w = 1.f / std::max(.05f, 1 + g * x + h * y); d.verts[i].pos = (p[0] + u * x + v * y) * w; }
    for (const UiCmd& c : o.cmds) { if (!c.index_count || c.mode == UiMode::BlurBehind) continue; UiCmd& q = cmd(d, c.mode, c.tex); for (u32 i = 0; i < c.index_count; i++) d.indices.push_back(v0 + o.indices[c.first_index + i]); q.index_count += c.index_count; }
}
Group::Group(UiDrawList& dl) : d(dl), v0((u32)dl.verts.size()), c0((u32)dl.cmds.size()), ink(ui_ink), i0(ui_ink ? ui_ink->size() : 0) { UiCmd c; c.first_index = (u32)d.indices.size(); c.clip = g_clip; d.cmds.push_back(c); }
void Group::end(vec2 o, f32 k, vec2 move, f32 alpha) {
    if (k == 1.f && move.x == 0 && move.y == 0 && alpha >= 1.f) return;
    if (ink && ink == ui_ink && ink->size() > i0) { if (alpha < .25f) ink->resize(i0); else for (size_t i = i0; i < ink->size(); i++) { Rect& r = (*ink)[i]; const vec2 p = o + (vec2{r.x, r.y} - o) * k + move; r = {p.x, p.y, r.w * k, r.h * k}; } }
    for (u32 i = v0; i < d.verts.size(); i++) d.verts[i].pos = o + (d.verts[i].pos - o) * k + move;
    if (alpha < 1.f) for (u32 i = v0; i < d.verts.size(); i++) d.verts[i].color.a = (u8)(d.verts[i].color.a * sat(alpha));
    for (u32 c = c0; c < d.cmds.size(); c++) {
        UiCmd& q = d.cmds[c]; if (q.clip.w > 0 && std::memcmp(&q.clip, &g_clip, sizeof(Rect))) { vec2 p = o + (vec2{q.clip.x, q.clip.y} - o) * k + move; q.clip = {p.x, p.y, q.clip.w * k, q.clip.h * k}; }
        if (k != 1.f && (q.mode == UiMode::RoundRect || q.mode == UiMode::BlurBehind)) for (u32 i = q.first_index; i < q.first_index + q.index_count; i++) { UiVertex& v = d.verts[d.indices[i]]; if (v.p3 < 0) continue; v.uv = v.uv * k; v.p0 *= k; v.p1 *= k; v.p2 *= k; v.p3 = -1.f - v.p3 * k; }      // p3 < 0 marks "done": two triangles share corners
    }
    if (k != 1.f) for (u32 i = v0; i < d.verts.size(); i++) if (d.verts[i].p3 < 0) d.verts[i].p3 = -1.f - d.verts[i].p3;
}
} // namespace bf
