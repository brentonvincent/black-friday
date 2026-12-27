// Black Friday - private toolbox of the interface: text styles, shapes, icons, groups that fade and move, buttons and other widgets.
// Only src/ui and tests include this. The public contract is ui/ui.h.
#pragma once
#include "ui/ui.h"
namespace bf {

// ---- palette (docs/DESIGN.md) ----
namespace pal {
constexpr Color white = rgba(0xF2F4F3), soft = rgba(0xC9CECC), dim = rgba(0x8D9492), faint = rgba(0x5C6361), black = rgba(0x000000), ink = rgba(0x101312);
constexpr Color money = rgba(0xA5E64B), amber = rgba(0xF6CE46), wave = rgba(0xF1E08A), orange = rgba(0xF2762E), red = rgba(0xE5342B), blood = rgba(0xD8161B), blue = rgba(0x7DB8E8), good = rgba(0x7ED36A);
constexpr Color evergreen = rgba(0x0E5A4A), paper = rgba(0xF3EEE2), rust = rgba(0x8C2F1B), patch = rgba(0x7E1517);
constexpr Color player[SIM_PLAYERS] = {rgba(0xF6CE46), rgba(0x64B5F0), rgba(0x86DB74), rgba(0xE58BC4)};      // map arrows and name tags, by slot
}
inline Color mix(Color a, Color b, f32 t) { t = sat(t); auto m = [&](u8 x, u8 y) { return (u8)(x + (y - x) * t + .5f); }; return {m(a.r, b.r), m(a.g, b.g), m(a.b, b.b), m(a.a, b.a)}; }
inline Rect inset(Rect r, f32 k) { return {r.x + k, r.y + k, r.w - 2 * k, r.h - 2 * k}; }
inline Rect inset(Rect r, f32 x, f32 y) { return {r.x + x, r.y + y, r.w - 2 * x, r.h - 2 * y}; }
inline vec2 between(vec2 a, vec2 b, f32 t) { return a + (b - a) * t; } inline vec2 unit(vec2 v) { const f32 l = length(v); return l > 1e-5f ? v * (1 / l) : vec2{0, 1}; }
inline vec2 mid(Rect r) { return {r.x + r.w * .5f, r.y + r.h * .5f}; }
inline Rect around(vec2 c, f32 w, f32 h) { return {c.x - w * .5f, c.y - h * .5f, w, h}; }
constexpr f32 CAP = .70f;                                   // height of capitals per unit of font size
struct Str { char b[192]; int n = 0; explicit Str(const char* f, ...) __attribute__((format(printf, 2, 3))); operator std::string_view() const { return {b, (size_t)n}; } };        // formatted text without a heap allocation

// ---- text ----
struct TextStyle {
    Font font = Font::Medium; f32 size = 20; Color color = pal::white; int align = -1;      // align -1 left, 0 center, 1 right
    f32 shadow = .6f, track = 0, slant = 0, bold = 0;       // track: extra letter spacing in em; slant: horizontal lean per unit of height; bold: grows the strokes, in em
    bool tab = false, snap = true;                          // tab: figures keep one width (timers, counters); snap: align to whole pixels, turn off while a text is being scaled
    f32 glow = 0; Color glow_color = {};                    // soft halo, 0..1
    TextStyle c(Color k) const { TextStyle t = *this; t.color = k; return t; } TextStyle a(int k) const { TextStyle t = *this; t.align = k; return t; } TextStyle s(f32 k) const { TextStyle t = *this; t.size = k; return t; } TextStyle sh(f32 k) const { TextStyle t = *this; t.shadow = k; return t; }
};
f32 text(UiDrawList& d, const TextStyle& t, vec2 pos, std::string_view s);                 // pos.y = top of the capitals; returns the width of the ink
f32 text_mid(UiDrawList& d, const TextStyle& t, vec2 pos, std::string_view s);             // pos.y = middle of the capitals
f32 text_w(const TextStyle& t, std::string_view s);
f32 text_fit(UiDrawList& d, TextStyle t, vec2 pos, f32 max_w, std::string_view s);         // like text_mid; first shrinks a little, then cuts with an ellipsis
std::vector<std::string> text_wrap(const TextStyle& t, f32 max_w, std::string_view s);
f32 text_block(UiDrawList& d, const TextStyle& t, vec2 pos, f32 max_w, std::string_view s, f32 line = 1.32f);        // wrapped paragraph; returns its height
extern f32 ui_cover;                                       // 0..1: how much a terminal or menu hides the HUD. Set whenever one is drawn, used up by the next hud_draw
struct UiText { const UiDrawList* d; u32 v0, v1; Rect clip; std::string s; }; extern std::vector<Rect>* ui_ink;       // while it points at a list, every text adds the place where its letters stand
extern std::vector<UiText>* ui_texts;       // null in the game. A test puts a list here and gets the letters of every text (corners v0 to v1), so it can find two texts on one spot
extern int ui_words;                                       // counts every readable word that text() draws; the test uses it to keep the calm HUD calm
std::string upper(std::string_view s);                      // Latin-1 aware
std::string money_text(i64 v);                              // "$1,234,560", "-$250"
f32 key_text_w(const TextStyle& t, std::string_view s, const Settings& cfg);                      // how wide key_text() will be
f32 key_text(UiDrawList& d, const TextStyle& t, vec2 center, std::string_view s, const Settings& cfg, f32 hold = -1);   // "Hold F to ..." centered, with F (use), N (ready) or ^ (forward) drawn as the key cap the player has bound; hold 0..1 draws a progress ring around it
std::string clock_text(f32 seconds, bool tenths = false);   // "0:35", "0:35.2"

// ---- shapes ----
void set_scale(const UiDrawList& d);                        // call first in every public draw function
f32 px_size();                                              // one output pixel in points
void poly(UiDrawList& d, std::span<const vec2> convex, Color c);                           // smooth edges
void strip(UiDrawList& d, std::span<const vec2> a, std::span<const vec2> b, std::span<const Color> ca, std::span<const Color> cb);      // band between two lines of equal length, colors blend across it
void blur_strip(UiDrawList& d, std::span<const vec2> a, std::span<const vec2> b, std::span<const Color> ca, std::span<const Color> cb);      // the same, filled with the blurred picture behind the interface
void grad_v(UiDrawList& d, Rect r, Color top, Color bottom); void grad_h(UiDrawList& d, Rect r, Color left, Color right);
void frame(UiDrawList& d, Rect r, f32 radius, f32 w, Color c);                             // outline only
void round_v(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom);                  // rounded box, the color runs from top to bottom
void paper(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom);                    // the same with the fine grain of printed paper, up to 384 x 192 points
void curve(UiDrawList& d, std::span<const vec2> p, f32 w, Color c);                        // smooth line through up to 64 points
void soft_box(UiDrawList& d, Rect r, f32 spread, Color c);                                 // blurred box, for shadows and glows
void soft_dot(UiDrawList& d, vec2 c, f32 radius, Color col); void soft_oval(UiDrawList& d, vec2 c, f32 rx, f32 ry, Color col);         // round glow
void image_quad(UiDrawList& d, TexId t, const vec2 p[4], const vec2 uv[4], Color tint);    // corners clockwise from top left
void glass(UiDrawList& d, Rect r, f32 radius = 4, f32 dark = .62f, f32 edge = .16f);       // blurred, darkened background with a hairline edge
bool icon(UiDrawList& d, std::string_view name, Rect box, Color c, f32 shadow = 0, f32 turn = 0);                       // fitted into the box; turn in radians
f32 icon_aspect(std::string_view name);                     // width / height, 0 when there is no such icon
bool weapon_icon(UiDrawList& d, WeaponId id, Rect box, Color c, f32 shadow = .5f);         // the gun artists' picture when it exists, else our silhouette
TexId ui_tex(std::string_view name);                        // "ui/logo_title"; 0 when the file is missing (no error)
extern std::vector<std::string> ui_cut;                    // texts that did not fit in their place and lost their end: only names people type themselves may be in here, the tests look
extern std::vector<std::string> ui_no_picture;             // names icon() was asked for and nobody has drawn: nothing shows then. The tests want this to stay empty
extern bool (*ui_tex_exists)(const std::string& name);      // tests replace this to read loose PNG files
f32 key_cap(UiDrawList& d, vec2 center, std::string_view label, f32 h = 27, Color face = rgba(0xE9ECEA), Color ink = pal::ink);        // light key cap; returns its width
f32 key_cap_w(std::string_view label, f32 h = 27);
f32 key_row(UiDrawList* d, vec2 left, std::string_view actions, const Settings& cfg, f32 h = 25, f32 a = 1);       // the caps of one line, side by side from the left: "melee", "weapon1 weapon2", "aim*2" = press it twice, "" = Esc. Returns the width; without d it only measures
void radio_icon(UiDrawList& d, vec2 center, f32 h, Color k, bool off = false, f32 shadow = .6f);     // our walkie-talkie; off: crossed out
f32 voice_bars(UiDrawList& d, vec2 left, f32 h, f32 level, f64 time, Color k);              // four bars that follow a voice, dots while it is silent. Returns the width
void voice_mark(UiDrawList& d, vec2 center, int player, int me, f32 heat = 0, f32 h = 30);     // the walkie-talkie of one player in a list: quiet, lit with bars around it while he talks, crossed out when he is muted
// The buttons of a controller are characters of their own, so they stand in any text like a letter: PAD_CHAR + 64 * PadKind + (code - CODE_PAD), PAD_HOLD in front = hold it. ui_init() draws them into the font (draw_pad.cpp), key_cap() shows them without a key around them.
constexpr u32 PAD_CHAR = 0xE100, PAD_HOLD = 0xE1C0; std::string pad_char(u32 code); bool pad_label(std::string_view s);      // pad_label: is this the label of a controller button?
constexpr u32 PAD_FULL = 0x200, PAD_BODY = 0xE1C8, PAD_PICTURE = 0xE1CA, PAD_STICK = 40; void pad_shape(UiDrawList& d, u32 code, vec2 mid, f32 em, Color c, f32 grow = 0, f32 soft = 0);      // one of these signs on its own, its middle at mid. PAD_FULL added: only its outline, filled. PAD_BODY: our controller from the front, without its buttons, 5.4 em wide. PAD_PICTURE: the pictures "controller" and "keys" for icon(). PAD_STICK: added to PAD_CHAR, a whole stick, left and right. grow, soft: as in UiVertex
struct KeyLine { const char *act, *label; };
inline constexpr KeyLine KEY_LINES[32] = {                 // every key of the game in eight groups of four: the list on F1 and the one under the map
    {"forward left back right", "Move"}, {"sprint", "Sprint"}, {"jump", "Jump / Climb over"}, {"crouch", "Crouch / Slide"},
    {"forward", "Climb a ladder"}, {"crouch jump", "Slide down / Let go"}, {"crouch", "Raise your shield"}, {"callin_q callin_e", "Lean while you aim"},
    {"fire", "Fire"}, {"aim", "Aim"}, {"reload", "Reload"}, {"weapon1 weapon2", "Switch guns"},
    {"aim*2 melee", "Knife"}, {"frag", "Grenade"}, {"smoke", "Smoke bomb"}, {"claymore", "Claymore"},
    {"sentry", "Sentry gun"}, {"callin_q callin_e", "Call-ins"}, {"medkit", "Medkit"}, {"light", "Flashlight"},
    {"use", "Use / Pick up"}, {"use", "Hold: help up"}, {"radio", "Talk"}, {"ping", "Ping"},
    {"ready", "Ready"}, {"scoreboard", "Map and score"}, {"inspect", "Look at your gun"}, {"info", "More or less shown"},
    {"mouse_slower mouse_faster", "Mouse speed"}, {"hints", "All keys"}, {"", "Menu"}, {"", "Change keys"}};
KeyLine key_line(int i);                                    // the lists take their lines from here: some are different on a controller
void meter(UiDrawList& d, Rect r, f32 v, Color fill, Color back = rgba(0xffffff, .16f));   // plain bar
void ring(UiDrawList& d, vec2 c, f32 r, f32 w, f32 v, Color fill, Color back);              // progress ring from 12 o'clock
void hatch(UiDrawList& d, Rect r, f32 step, f32 w, Color c);                               // diagonal stripes, clipped to r

struct Unclipped { Rect old; Unclipped(); ~Unclipped(); };                                        // while it lives, nothing is cut: for drawing into a second list
void append(UiDrawList& d, const UiDrawList& from, vec2 at, f32 scale, Rect clip);          // puts a finished list into another one, smaller or bigger, cut to clip. Glass in it stays plain
void append_quad(UiDrawList& d, const UiDrawList& from, vec2 size, const vec2 corner[4]);     // lays a finished list of this size onto four points of the screen, in perspective. Corners clockwise from top left
struct ClipTo { UiDrawList& d; Rect old; ClipTo(UiDrawList& d, Rect r); ~ClipTo(); };             // everything drawn while it lives is cut to r (and to the outer clip)
// Everything drawn between construction and end() is scaled about `anchor`, moved and faded as one piece.
struct Group { UiDrawList& d; u32 v0, c0; std::vector<Rect>* ink; size_t i0; explicit Group(UiDrawList& d); void end(vec2 anchor, f32 scale, vec2 move = {}, f32 alpha = 1.f); };

// ---- small animation helpers ----
inline f32 ease_out(f32 t) { t = sat(t); return 1.f - (1.f - t) * (1.f - t) * (1.f - t); }
inline f32 ease_back(f32 t) { t = sat(t) - 1.f; return 1.f + t * t * (2.4f * t + 1.4f); }  // overshoots a little
inline f32 pulse(f64 time, f32 hz) { return .5f + .5f * std::sin((f32)std::fmod(time * hz, 1.0) * TAU); }

// ---- widgets for menus and shop screens ----
// One Gui per screen owner. Widgets are identified by a number that stays the same from frame to frame (use ID("name") or ID("row", i)).
// Mouse and keyboard share one highlight: moving the mouse picks what is under it, arrow keys walk to the nearest widget in that direction.
constexpr int ID(std::string_view s, int i = 0) { return (int)((fnv1a(s) + (u32)i * 2654435761u) | 1u); }
struct Gui {
    UiDrawList* d = nullptr; UiInput in; f32 dt = 0; f64 time = 0; bool active = true;          // active = false: draws, but ignores input (behind a dialog)
    int focus = 0, down_on = 0, text_id = 0, bind_id = 0; bool key_mode = false, moved = false; vec2 last_mouse{-1, -1}; f32 caret_t = 0; int took = 0, last_focus = 0; Rect within;      // took: what was clicked this frame; within: set while drawing a scrolled list, the mouse only counts inside it
    struct Item { int id; Rect r; bool enabled; bool sideways = false, listed = false, away = false; };      /* listed: a line of a list that rolls. away: it has rolled out of sight */ std::vector<Item> items, last_items; std::unordered_map<int, f32> smooth;
    struct Hit { bool clicked = false, hover = false, held = false, focus = false; f32 heat = 0; };     // heat: smoothed highlight 0..1
    void begin(UiDrawList& dl, const UiInput& input, f32 dt); void end();
    Hit item(int id, Rect r, bool enabled = true);
    void keep_sideways() { items.back().sideways = true; }  // right after item(): the left and right arrow keys belong to this widget and do not lead away from it
    void focus_on(int id) { focus = id; } bool typing() const { return text_id != 0 || bind_id != 0; }
    f32 soft(int id, f32 target, f32 speed = 14);           // smoothed value kept per id
};
enum class Look : u8 { Plain, Primary, Danger, Quiet };
bool button(Gui& g, int id, Rect r, std::string_view label, Look look = Look::Plain, bool enabled = true, std::string_view ico = {}, f32 size = 0);
bool toggle(Gui& g, int id, Rect row, std::string_view label, bool& v, std::string_view note = {});
bool slider(Gui& g, int id, Rect row, std::string_view label, f32& v, f32 lo, f32 hi, f32 step, std::string_view shown, std::string_view note = {});
bool choice(Gui& g, int id, Rect row, std::string_view label, int& v, std::span<const std::string> options, std::string_view note = {}, bool enabled = true);
bool text_field(Gui& g, int id, Rect r, std::string& v, size_t max_bytes, const TextStyle& t, std::string_view hint = {}, bool (*allowed)(u32) = nullptr);    // true when Enter is pressed
std::string clean_name(std::string_view raw);               // cut to what fits Player::name
struct Scroll { f32 y = 0, want = 0; Rect view; f32 content = 0; };                       // y = smoothed offset
void scroll_update(Gui& g, Scroll& s, Rect view, f32 content); void scroll_bar(Gui& g, const Scroll& s); void scroll_show(Scroll& s, f32 top, f32 bottom);

// ---- pieces shared by screens ----
void value_center_logo(UiDrawList& d, vec2 left_mid, f32 h, bool superstore = false, Color word = pal::paper, Color tag = pal::orange); f32 value_center_logo_w(f32 h);      // the official shapes; h = height of the tag
void title_logo(UiDrawList& d, vec2 center, f32 w, f32 show = 1.f);                        // BLACK FRIDAY; show 0..1 = how far it has faded in
void barcode(UiDrawList& d, Rect r, Color c, u32 seed);
void dim_screen(UiDrawList& d, f32 k, bool blur = true);    // darkens everything behind a menu
const char* tier_name(int tier);                            // "", "I", "II", "III"
const char* enemy_icon(EnemyType t); const char* line_icon(const WaveLine& l); const char* brief_name(const WaveLine& l);
} // namespace bf
