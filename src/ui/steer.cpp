// Black Friday - menus and counters without a mouse (steer.h): where the highlight goes, which button stands in a hint, and our own keyboard on the screen.
#include "ui/steer.h"
namespace bf {
// ---- hints ----
static TextStyle line_style(Font f, f32 size, Color c = pal::white, int align = -1, f32 shadow = .5f) { TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return t; }
static void cross_cap(UiDrawList& d, vec2 c, f32 h, Color k) {      // the directions of a controller as one sign: all four arms are full
    const f32 a = h * .5f, b = h * .19f; for (int i = 0; i < 2; i++) { const f32 grow = i ? 0.f : 2.f; const Color q = i ? k : fade(pal::black, .5f * (f32)k.a / 255.f); ui_round(d, around(c, 2 * (a + grow), 2 * (b + grow)), h * .08f, q); ui_round(d, around(c, 2 * (b + grow), 2 * (a + grow)), h * .08f, q); }
}
f32 hint_cap(UiDrawList* d, vec2 left, std::string_view key, f32 h, Color face) {
    std::string own; if (ui_env().pad) {
        if (key == "Arrows") { if (d) cross_cap(*d, {left.x + h * .5f, left.y}, h, face); return h; }
        static constexpr struct { std::string_view key; int code; } SAME[] = {{"Enter", PAD_OK}, {"Esc", PAD_NO}, {"Del", PAD_THIRD}, {"Up", CODE_PAD + 11}, {"Down", CODE_PAD + 12}, {"Left", CODE_PAD + 13}, {"Right", CODE_PAD + 14}};
        for (auto& q : SAME) if (q.key == key) { own = key_label(q.code); key = own; break; } }
    const f32 w = key_cap_w(key, h); if (d) key_cap(*d, {left.x + w * .5f, left.y}, key, h, face); return w;
}

// ---- the highlight ----
static const Gui::Item* item_of(const std::vector<Gui::Item>& l, int id) { if (id) for (auto& i : l) if (i.id == id) return &i; return nullptr; }
void gui_fresh(Gui& g) { g.items.clear(); g.last_items.clear(); }
template <class I> static bool listed(const I& i) { if constexpr (requires { i.listed; }) return i.listed; else return false; }
template <class I> static bool away(const I& i) { if constexpr (requires { i.away; }) return i.away; else return false; }
// Lines of a list that have rolled out of sight still lie somewhere, right behind the buttons under the list. Sideways and down from outside only the lines count that can be seen (up leads to the last one, wherever it is), and up and down stay in the list as long as there is one more line.
static void only_what_is_meant(Gui& g, const UiInput& in) {
    const Gui::Item* now = item_of(g.items, g.focus); if (!now) return; const Gui::Item cur = *now; const f32 dy = (f32)in.down_key - (f32)in.up; bool more = false;
    if (listed(cur) && dy != 0) for (auto& i : g.items) more |= i.enabled && listed(i) && i.id != cur.id && (mid(i.r).y - mid(cur.r).y) * dy > cur.r.h * .5f;
    if (!listed(cur) || more) std::erase_if(g.items, [&](const Gui::Item& i) { return i.id != cur.id && (listed(cur) ? !listed(i) : away(i) && !in.up); });
}
void gui_begin(Gui& g, UiDrawList& d, const UiInput& input, f32 dt, bool rows) {
    UiInput in = input; const bool pad = ui_env().pad && g.active, free = g.active && !g.typing(); bool any = in.up || in.down_key || in.left || in.right;
    if (pad && free) if (const Gui::Item* now = item_of(g.items, g.focus); (!now || !now->enabled) && !g.items.empty()) {      // it is gone: bought, forgotten, or the page has only just opened
        const Gui::Item* old = now ? now : item_of(g.last_items, g.focus); f32 best = 1e9f; int to = 0;
        for (auto& i : g.items) if (i.enabled && i.id != g.focus) { const f32 far = old ? length(mid(i.r) - mid(old->r)) : 0.f; if (far < best) { best = far; to = i.id; } }
        if (to) { g.focus = g.last_focus = to; in.enter = in.up = in.down_key = in.left = in.right = any = false; } }       // what was pressed was meant for the thing that is no longer there
    if (free && any) only_what_is_meant(g, in);
    const int from = g.focus; g.begin(d, in, dt); if (pad && !g.moved && !in.pressed && !in.down && !in.released) g.key_mode = true;      // the mouse only has to move and it is about the mouse again
    if (!free || !any || g.focus != from) return;
    // Nothing on the same shelf in that direction: then whatever lies there at all, the closest first. Without this some buttons could only be reached with the mouse.
    const Gui::Item* cur = item_of(g.last_items, from); if (!cur || !cur->enabled) return;
    const f32 across = (f32)in.right - (f32)in.left; const vec2 dir{across, across != 0 ? 0.f : (f32)in.down_key - (f32)in.up}; if ((dir.x == 0 && dir.y == 0) || (dir.x != 0 && (cur->sideways || (rows && cur->r.w > 600)))) return;
    const vec2 a = mid(cur->r); f32 best = 1e9f; int to = 0;
    for (auto& i : g.last_items) if (i.enabled && i.id != from) {
        const vec2 b = mid(i.r); const f32 along = dir.x != 0 ? (b.x - a.x) * dir.x : (b.y - a.y) * dir.y; if (along < 6) continue;
        const f32 side = dir.x != 0 ? std::max({0.f, i.r.y - (cur->r.y + cur->r.h), cur->r.y - (i.r.y + i.r.h)}) : std::max({0.f, i.r.x - (cur->r.x + cur->r.w), cur->r.x - (i.r.x + i.r.w)});
        if (dir.x != 0 && side > along * 1.5f) continue;    // far above or below is not to the side
        if (const f32 cost = along + side * 2; cost < best) { best = cost; to = i.id; } }
    if (to) { g.focus = to; g.key_mode = true; }
}
void gui_ring(Gui& g, Rect clip) {
    if (!ui_env().pad || !g.active || g.typing()) return;
    const Gui::Item* i = item_of(g.items, g.focus); if (!i || !i->enabled) return;
    const auto heat = g.smooth.find(i->id); const f32 k = heat == g.smooth.end() ? 1.f : sat(heat->second); if (k < .02f) return;
    UiDrawList& d = *g.d; const Rect r = inset(i->r, -5); const bool cut = clip.w > 0 && i->r.y + i->r.h > clip.y - 1 && i->r.y < clip.y + clip.h + 1 && clip.has(mid(i->r)); ClipTo c(d, cut ? inset(clip, -6) : Rect{-2, -2, d.width + 4, d.height + 4});
    frame(d, inset(r, -1.5f), 7, 5.5f, rgba(0x000000, .55f * k)); frame(d, r, 6, 2.6f, fade(pal::amber, k));
}

// ---- our own keyboard ----
namespace {
constexpr int COLS = 10, ROWS = 5;                          // four rows of ten letters, and one with four wide keys
constexpr std::string_view SMALL[4] = {"1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm.-:"}, BIG[4] = {"1234567890", "QWERTYUIOP", "ASDFGHJKL&", "ZXCVBNM,_!"};
enum Wide { CAPITALS, SPACE, ERASE, DONE }; constexpr struct { const char* label; int from, to, button; } WIDE[4] = {{"Capitals", 0, 2, PAD_PREV}, {"Space", 3, 5, PAD_FOURTH}, {"Delete", 6, 7, PAD_THIRD}, {"Done", 8, 9, PAD_START}};
constexpr int wide_at(int col) { for (int i = 0; i < 4; i++) if (col <= WIDE[i].to) return i; return DONE; }
struct { int id = 0; std::string what; bool secret = true, empty = false; } writing;      // the text field somebody writes in
constexpr int KEY_ERASE = 42;                               // Backspace
}
void writing_in(int id, std::string_view what, bool secret, bool empty) { writing.id = id; writing.what = what; writing.secret = secret; writing.empty = empty; }
void write_in(Gui& g, int id) { g.focus = id; g.text_id = ui_env().pad ? 0 : id; g.caret_t = 0; }
bool screen_keys(ScreenKeys& k, Gui& g, UiInput& in, f32 dt) {
    UiEnv& e = ui_env(); if (!e.pad || !g.active || !g.text_id) { k.field = 0; return false; }
    if (k.field != g.text_id) { const f32 age = k.field ? k.age : 0.f; k = {}; k.field = g.text_id; k.age = age; k.caps = writing.id == k.field && !writing.secret && writing.empty; in.enter = false; }
    k.age += dt; const int dx = (int)in.right - (int)in.left, dy = (int)in.down_key - (int)in.up;
    if (dy) k.row = (k.row + dy + ROWS) % ROWS; if (dx) k.col = k.row < 4 ? (k.col + dx + COLS) % COLS : WIDE[(wide_at(k.col) + dx + 4) % 4].from; if (dx || dy) e.moves++;
    const int wide = k.row < 4 ? -1 : wide_at(k.col); bool caps = came(in, PAD_PREV), space = came(in, PAD_FOURTH), erase = came(in, PAD_THIRD), done = came(in, PAD_START); char letter = 0;
    if (in.enter) { if (wide < 0) letter = (k.caps ? BIG : SMALL)[k.row][(size_t)k.col]; caps |= wide == CAPITALS; space |= wide == SPACE; erase |= wide == ERASE; done |= wide == DONE; }
    // Held down it deletes letter after letter, like the key of a keyboard.
    const bool down = (e.pad_down >> (PAD_THIRD - CODE_PAD) & 1) || (wide == ERASE && (e.pad_down & 1)); k.held = down ? k.held + dt : 0; if (k.held > .5f) { erase = true; k.held -= .07f; }
    const bool close = in.back; in.enter = in.back = in.up = in.down_key = in.left = in.right = in.prev = in.next = false; in.wheel = 0; std::erase_if(in.keys_pressed, code_is_pad);
    if (letter) { in.text += letter; if (k.caps == 1) k.caps = 0; } if (space) in.text += ' '; if (erase) in.keys_pressed.push_back(KEY_ERASE); if (caps) k.caps = k.caps ? 0 : 2;
    if (letter || space) k.held = -1e6f;                    // whoever writes on while the thumb is still on Delete does not lose the new letter: it has to be pressed again
    if (letter || space || erase || caps) e.clicks++;
    if (done) in.enter = true;                              // the field takes it like the Enter key
    else if (close) { g.focus = k.field; g.text_id = k.field = 0; e.backs++; return false; }      // what was typed stays
    return true;
}
void screen_keys_draw(ScreenKeys& k, const Gui& g, UiDrawList& d) {
    if (!k.field || g.text_id != k.field) return;
    constexpr f32 KW = 78, KH = 62, GAP = 8, EDGE = 28, TOP = 66; const f32 w = COLS * KW + (COLS - 1) * GAP + 2 * EDGE, h = TOP + ROWS * KH + (ROWS - 1) * GAP + EDGE, a = ease_out(k.age / .16f);
    const Gui::Item* f = item_of(g.items, k.field); const Rect at = f ? inset(f->r, -8) : Rect{d.width * .5f, 0, 0, 0}; const bool above = at.y + at.h + 20 + h > d.height - 24;      // below the field, or above it when there is no room
    const f32 edge = std::max(40.f, std::min(100.f, (d.width - w) * .5f)), x = clampf(at.x + at.w * .5f - w * .5f, edge, d.width - edge - w), y = above ? std::max(20.f, at.y - 20 - h) : at.y + at.h + 20;
    const Color night = rgba(0x000000, .62f * a); for (Rect r : {Rect{-2, -2, d.width + 4, at.y + 2}, Rect{-2, at.y + at.h, d.width + 4, d.height - at.y - at.h + 2}, Rect{-2, at.y, at.x + 2, at.h}, Rect{at.x + at.w, at.y, d.width - at.x - at.w + 2, at.h}}) if (r.w > 0 && r.h > 0) ui_rect(d, r, night);
    Group all(d); const Rect p{x, y, w, h}; soft_box(d, {p.x + 10, p.y + 18, p.w - 20, p.h - 10}, 60, rgba(0x000000, .7f)); ui_round(d, p, 8, rgba(0x15181A, .98f)); frame(d, p, 8, 1, rgba(0xffffff, .20f)); ui_rect(d, {p.x + 8, p.y, p.w - 16, 3}, pal::blood);
    if (writing.id == k.field) text_mid(d, line_style(Font::Bold, 27), {p.x + EDGE, p.y + 36}, writing.what);
    { f32 r = p.x + p.w - EDGE; const TextStyle t = line_style(Font::Medium, 21, pal::soft, 1); for (auto [key, what] : {std::pair{"Esc", "Close"}, std::pair{"Enter", "Type"}}) { text_mid(d, t, {r, p.y + 36}, what); r -= text_w(t, what) + 10; const f32 c = hint_cap(nullptr, {}, key, 27); hint_cap(&d, {r - c, p.y + 36}, key, 27); r -= c + 28; } }
    const f32 x0 = p.x + EDGE, y0 = p.y + TOP; auto key = [&](Rect r, bool on, bool lit) { if (on) soft_box(d, r, 16, rgba(0xF6CE46, .35f)); ui_round(d, on ? inset(r, -3) : r, 6, on ? pal::amber : lit ? rgba(0xF6CE46, .30f) : rgba(0xffffff, .10f)); };
    for (int j = 0; j < 4; j++) for (int i = 0; i < COLS; i++) { const Rect r{x0 + (f32)i * (KW + GAP), y0 + (f32)j * (KH + GAP), KW, KH}; const bool on = k.row == j && k.col == i; key(r, on, false); const char c = (k.caps ? BIG : SMALL)[j][(size_t)i]; text_mid(d, line_style(Font::Bold, 31, on ? pal::ink : pal::white, 0, on ? 0.f : .4f), mid(r), {&c, 1}); }
    for (int i = 0; i < 4; i++) {
        const auto& q = WIDE[i]; const Rect r{x0 + (f32)q.from * (KW + GAP), y0 + 4 * (KH + GAP), (f32)(q.to - q.from + 1) * (KW + GAP) - GAP, KH}; const bool on = k.row == 4 && wide_at(k.col) == i; key(r, on, i == CAPITALS && k.caps);
        const TextStyle t = line_style(Font::Medium, 23, on ? pal::ink : pal::white, -1, on ? 0.f : .4f); const std::string b = key_label(q.button); const f32 bw = key_cap_w(b, 27), all_w = bw + 10 + text_w(t, q.label), l = r.x + (r.w - all_w) * .5f, m = r.y + r.h * .5f; key_cap(d, {l + bw * .5f, m}, b, 27, on ? pal::ink : rgba(0xE9ECEA), on ? pal::amber : pal::ink); text_mid(d, t, {l + bw + 10, m}, q.label); }
    all.end({p.x + p.w * .5f, above ? p.y + p.h : p.y}, .97f + .03f * a, {0, (above ? -14.f : 14.f) * (1 - a)}, a);
}
} // namespace bf
