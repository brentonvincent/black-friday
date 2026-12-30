// Black Friday - the buttons of a controller as characters: drawn here from circles, boxes, lines and our own letters when the game starts, and put into the font atlas behind the letters.
// Every shape is a signed distance, like the letters: positive inside, so it stays sharp at every size. Unit: one em, y down, 0 = the line the letters stand on. A capital is .7 high, its middle at -.35.
#include "ui/draw_pad.h"
#include "platform/platform.h"
#include "ui/kit.h"
namespace bf {
namespace {
constexpr f32 MID = -.35f, FAR = -9;
f32 disc(vec2 p, vec2 c, f32 r) { return r - length(p - c); }
f32 box(vec2 p, vec2 c, vec2 half, f32 r) { const vec2 q{std::fabs(p.x - c.x) - half.x + r, std::fabs(p.y - c.y) - half.y + r}, o{std::max(q.x, 0.f), std::max(q.y, 0.f)}; return r - length(o) - std::min(std::max(q.x, q.y), 0.f); }
f32 line(vec2 p, vec2 a, vec2 b, f32 w) { const vec2 v = b - a; const f32 t = sat(dot(p - a, v) / std::max(1e-6f, dot(v, v))); return w - length(p - a - v * t); }
f32 tri(vec2 p, vec2 a, vec2 b, vec2 c, f32 round) {        // corners clockwise as seen on the screen
    f32 d = 1e9f; const vec2 q[4] = {a, b, c, a}; for (int i = 0; i < 3; i++) { const vec2 e = q[i + 1] - q[i]; const f32 l = length(e); d = std::min(d, ((p.y - q[i].y) * e.x - (p.x - q[i].x) * e.y) / l); }
    return d + round; }
f32 rim(f32 d, f32 w) { return std::min(d, w - d); }        // only a line of that width along the inside of the edge
f32 cut(f32 d, f32 hole) { return std::min(d, -hole); }
vec2 way(int i) { static constexpr vec2 W[4] = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}}; return W[i & 3]; }                      // up down left right

struct Pen {                                                // writes with the letters of the font
    const PadLetters& a; f32 width(std::string_view s, f32 size) const { f32 w = 0; for (char c : s) w += a.wide((u32)(u8)c) * size; return w; }
    f32 operator()(vec2 p, std::string_view s, vec2 mid, f32 cap) const { const f32 size = cap / CAP; f32 x = mid.x - width(s, size) * .5f, d = FAR; for (char c : s) { d = std::max(d, a.at((u32)(u8)c, {(p.x - x) / size, (p.y - mid.y - cap * .5f) / size}) * size); x += a.wide((u32)(u8)c) * size; } return d; }
};
// One button: how wide it is, its outline, and what is cut out of it.
struct Shape { u32 code; f32 w; std::function<f32(vec2)> body, hole; f32 half = .62f; };      // half: how far it reaches above and below the middle
f32 melt(f32 a, f32 b, f32 k) { const f32 h = std::max(k - std::fabs(a - b), 0.f) / k; return std::max(a, b) + h * h * k * .25f; }      // two shapes that flow into each other
f32 cone(vec2 p, vec2 a, vec2 b, f32 ra, f32 rb) { const vec2 v = b - a; const f32 t = sat(dot(p - a, v) / dot(v, v)); return lerpf(ra, rb, t) - length(p - a - v * t); }
}

std::vector<PadGlyph> pad_glyphs(const PadLetters& letters, f32 em, f32 range) {
    const Pen pen{letters}; std::vector<Shape> all; constexpr f32 R = .5f, STROKE = .05f;
    auto round = [&](u32 code, std::function<f32(vec2)> hole) { all.push_back({code, 1, [](vec2 p) { return disc(p, {.5f, MID}, R); }, std::move(hole)}); };
    auto word = [&](u32 code, const char* t) { round(code, [=](vec2 p) { return pen(p, t, {.5f, MID}, t[1] ? .40f : .58f); }); };
    auto shoulder = [&](u32 code, const char* t, bool trigger) {        // a trigger is higher and has a round back
        const f32 w = std::max(trigger ? 1.10f : 1.24f, pen.width(t, .48f / CAP) + .36f); all.push_back({code, w, [=](vec2 p) { const vec2 c{w * .5f, MID}; return trigger ? p.y < MID ? box(p, {c.x, c.y + .1f}, {w * .5f, .62f}, .42f) : box(p, {c.x, c.y - .1f}, {w * .5f, .62f}, .16f) : box(p, c, {w * .5f, .40f}, .22f); }, [=](vec2 p) { return pen(p, t, {w * .5f, MID + (trigger ? .03f : 0.f)}, .48f); }}); };
    for (int kind = 0; kind < 3; kind++) {
        const u32 K = PAD_CHAR + (u32)kind * 64; const bool sony = kind == (int)PadKind::PlayStation, nin = kind == (int)PadKind::Switch;
        if (sony) {                                         // cross, circle, square, triangle: lines of one strength
            round(K, [](vec2 p) { const vec2 c{.5f, MID}; constexpr f32 q = .19f; return std::max(line(p, c - vec2{q, q}, c + vec2{q, q}, STROKE), line(p, c + vec2{q, -q}, c + vec2{-q, q}, STROKE)); });
            round(K + 1, [](vec2 p) { return STROKE - std::fabs(length(p - vec2{.5f, MID}) - .225f); }); round(K + 2, [](vec2 p) { return STROKE - std::fabs(box(p, {.5f, MID}, {.19f, .19f}, .02f)); });
            round(K + 3, [](vec2 p) { const vec2 a{.5f, MID - .25f}, b{.735f, MID + .155f}, c{.265f, MID + .155f}; return std::max({line(p, a, b, STROKE), line(p, b, c, STROKE), line(p, c, a, STROKE)}); });
        } else { const char* const N[4] = {nin ? "B" : "A", nin ? "A" : "B", nin ? "Y" : "X", nin ? "X" : "Y"}; for (u32 i = 0; i < 4; i++) word(K + i, N[i]); }
        if (nin) { round(K + 4, [](vec2 p) { return line(p, {.31f, MID}, {.69f, MID}, .065f); }); round(K + 6, [](vec2 p) { return std::max(line(p, {.31f, MID}, {.69f, MID}, .065f), line(p, {.5f, MID - .19f}, {.5f, MID + .19f}, .065f)); }); }
        else {                                              // two windows (or three rays) and three lines
            if (sony) round(K + 4, [](vec2 p) { const vec2 c{.5f, MID + .17f}; return std::max({line(p, c + vec2{0, -.12f}, c + vec2{0, -.34f}, STROKE), line(p, c + vec2{-.13f, -.08f}, c + vec2{-.23f, -.27f}, STROKE), line(p, c + vec2{.13f, -.08f}, c + vec2{.23f, -.27f}, STROKE)}); });
            else round(K + 4, [](vec2 p) { const f32 front = box(p, {.565f, MID + .065f}, {.175f, .145f}, .03f), back = box(p, {.435f, MID - .065f}, {.175f, .145f}, .03f); return std::max(rim(front, .07f), std::min(rim(back, .07f), -front - .045f)); });
            round(K + 6, [](vec2 p) { f32 d = FAR; for (int i = -1; i < 2; i++) d = std::max(d, line(p, {.31f, MID + i * .15f}, {.69f, MID + i * .15f}, .042f)); return d; }); }
        round(K + 5, [](vec2 p) { return std::max(disc(p, {.5f, MID}, .12f), .035f - std::fabs(length(p - vec2{.5f, MID}) - .28f)); });
        for (u32 side = 0; side < 2; side++) {              // the sticks: pressed = a ring around it, pushed = an arrow on that side
            const char *const press = sony ? side ? "R3" : "L3" : side ? "RS" : "LS", *const name = side ? "R" : "L";
            all.push_back({K + 7 + side, 1.16f, [](vec2 p) { return disc(p, {.58f, MID}, .58f); }, [=](vec2 p) { return std::max(pen(p, press, {.58f, MID}, .38f), .035f - std::fabs(length(p - vec2{.58f, MID}) - .475f)); }});
            for (int i = 0; i < 4; i++) { const vec2 g = way(i), n{-g.y, g.x}; all.push_back({K + 32 + side * 4 + (u32)i, 1.1f, [=](vec2 p) { const vec2 c = vec2{.55f, MID} - g * .13f, t = c + g * .72f, b = c + g * .50f; return std::max(disc(p, c, .41f), tri(p, t, b + n * .20f, b - n * .20f, .02f)); }, [=](vec2 p) { return pen(p, name, vec2{.55f, MID} - g * .13f, .46f); }}); }
            all.push_back({K + PAD_STICK + side, 1.3f, [=](vec2 p) { const vec2 c{.65f, MID}; f32 d = disc(p, c, .37f); for (int i = 0; i < 4; i++) { const vec2 g = way(i), n{-g.y, g.x}; d = std::max(d, tri(p, c + g * .63f, c + g * .45f + n * .16f, c + g * .45f - n * .16f, .02f)); } return d; }, [=](vec2 p) { return pen(p, name, {.65f, MID}, .42f); }});      // the whole stick: an arrow on every side
            shoulder(K + 9 + side, sony ? side ? "R1" : "L1" : nin ? name : side ? "RB" : "LB", false); shoulder(K + 30 + side, sony ? side ? "R2" : "L2" : nin ? side ? "ZR" : "ZL" : side ? "RT" : "LT", true); }
        for (int i = 0; i < 4; i++) { const vec2 g = way(i); all.push_back({K + 11 + (u32)i, 1.08f, [](vec2 p) { const vec2 c{.54f, MID}; return std::max(box(p, c, {.54f, .20f}, .07f), box(p, c, {.20f, .54f}, .07f)); }, [=](vec2 p) { const vec2 c{.54f, MID}; const f32 plus = std::max(box(p, c, {.54f, .20f}, .07f), box(p, c, {.20f, .54f}, .07f)); return std::min(plus - .06f, .16f - dot(p - c, g)); }}); }      // a cross of which one arm is full and the rest is only its outline
        word(K + 15, "M"); static constexpr const char* PADDLE[4] = {"MR", "ML", "MR2", "ML2"}; for (u32 i = 0; i < 4; i++) shoulder(K + 16 + i, PADDLE[i], false);
        all.push_back({K + 20, 1.3f, [](vec2 p) { return box(p, {.65f, MID}, {.65f, .42f}, .14f); }, [](vec2 p) { return std::max(rim(box(p, {.65f, MID}, {.55f, .32f}, .07f), .055f), disc(p, {.65f, MID}, .09f)); }}); static constexpr const char* MORE[5] = {"M2", "M3", "M4", "M5", "M6"}; for (u32 i = 0; i < 5; i++) word(K + 21 + i, MORE[i]);
    }
    const f32 hold = pen.width("hold", .66f); all.push_back({PAD_HOLD, hold, [=](vec2 p) { return pen(p, "hold", {hold * .5f, -.25f}, .66f * CAP); }, nullptr});       // small letters in front of a button: hold it. They sit a little above the line, in the middle of the button
    // the controller itself, seen from the front: a flat middle and two grips that lean outwards. Nobody's in particular
    all.push_back({PAD_BODY, 5.7f, [](vec2 p) { const vec2 q{std::fabs(p.x - 2.85f), p.y - MID}; const f32 flat = box(q, {0, -.02f}, {2.0f, 1.02f}, .55f), grip = cone(q, {1.66f, -.10f}, {2.20f, 1.36f}, .98f, .46f); return melt(flat, grip, .34f); }, nullptr, 1.95f});
    // two pictures for the card with the news: the controller once more, small and with holes for its buttons, and a keyboard
    all.push_back({PAD_PICTURE, 1.7f, [](vec2 p) { constexpr f32 k = 5.7f / 1.7f; const vec2 q{std::fabs(p.x - .85f) * k, (p.y - MID + .10f) * k}; return melt(box(q, {0, -.02f}, {2.0f, 1.02f}, .55f), cone(q, {1.66f, -.10f}, {2.20f, 1.36f}, .98f, .46f), .34f) / k; },
        [](vec2 p) { const vec2 c{p.x - .85f, p.y - MID + .10f}, l{-.36f, -.10f}, r{.36f, -.10f}; f32 d = std::max({box(c, l, {.15f, .05f}, .015f), box(c, l, {.05f, .15f}, .015f), disc(c, {-.17f, .15f}, .085f), disc(c, {.17f, .15f}, .085f)}); for (int i = 0; i < 4; i++) d = std::max(d, disc(c, r + way(i) * .115f, .05f)); return d; }});
    all.push_back({PAD_PICTURE + 1, 1.7f, [](vec2 p) { return box(p, {.85f, MID}, {.85f, .50f}, .12f); }, [](vec2 p) { const vec2 c{p.x - .85f, p.y - MID}; f32 d = box(c, {0, .24f}, {.40f, .085f}, .03f); for (int row = 0; row < 2; row++) for (int i = 0; i < 5; i++) d = std::max(d, box(c, {(i - 2) * .29f, row * .245f - .25f}, {.095f, .085f}, .03f)); return d; }});

    std::vector<PadGlyph> out; const f32 pad = range * .5f + 1;
    for (const Shape& s : all) for (int full = 0; full < (s.hole ? 2 : 1); full++) {                                           // full: the same button without letters, it lies under it on a key cap
        PadGlyph g; g.code = s.code + (full ? PAD_FULL : 0); f32 x0 = 0, x1 = s.w, y0 = MID - s.half, y1 = MID + s.half; g.w = (int)std::ceil((x1 - x0) * em + 2 * pad); g.h = (int)std::ceil((y1 - y0) * em + 2 * pad); g.ox = x0 + SIDE - pad / em; g.oy = y0 - pad / em; g.adv = s.w + 2 * SIDE;
        g.px.resize((size_t)g.w * (size_t)g.h); for (int y = 0; y < g.h; y++) for (int x = 0; x < g.w; x++) { const vec2 p{x0 + ((f32)x + .5f - pad) / em, y0 + ((f32)y + .5f - pad) / em}; f32 d = s.body(p); if (s.hole && !full) d = cut(d, s.hole(p)); g.px[(size_t)(y * g.w + x)] = (u8)std::lround(sat(d * em / range + .5f) * 255.f); }
        out.push_back(std::move(g)); }
    std::sort(out.begin(), out.end(), [](const PadGlyph& a, const PadGlyph& b) { return a.code < b.code; }); return out;
}
} // namespace bf
