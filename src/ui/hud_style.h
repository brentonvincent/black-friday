// Black Friday - the six calm HUD styles a player can pick from. hud_calm.cpp draws everything that comes and goes (news, messages, prompts, pockets);
// a style only draws what is always there: health, ammo, money, the wave, friends who are down, the hand that helps them up, and where shots come from.
// hud_styles.cpp: the list, the facts and the shapes they share, and the styles Four corners, One line and One corner. hud_styles_more.cpp: the other three.
#pragma once
#include "ui/hud.h"
namespace bf {
// Red means two things only: somebody shoots at you, or a friend is down (and on the map a breaker that is locked, red like the lamp on its panel). Green is money, amber the wave, enemies on the map and "running low". Everything else is white.
namespace ink { constexpr Color red = rgba(0xFF4136), green = rgba(0xA6E85B), amber = rgba(0xF2D16B), white = rgba(0xFFFFFF), dark = rgba(0x12171A); }
constexpr f32 FAINT = .6f;                                  // how strong something is that nobody needs this second

struct Fallen { int i = 0; std::string_view name; vec3 at; f32 left = 0, v = 0, help = 0, far = 0, turn = 0, a = 0, rise = 0; };      // a friend on the floor: seconds left, share of the time left, how far a helper has come (0 = nobody there), meters, direction (0 ahead, clockwise), how visible; rise: 1 = on the floor above me, -1 = below me
struct Shot { f32 dir = 0, hard = 0, a = 0; u32 seed = 1; };              // where a hit came from (0 ahead, clockwise), 0..1 how hard, how visible it still is; seed: stays the same while it is shown
struct Now {                                                // the facts of this frame, smoothed
    bool fight = false, hot = false; f32 rest = 0, busy = 0, up = 0, gun = 0, plates = 0, bar = 0;       // rest: between waves; busy: helping somebody up; up: on your feet; gun: holding something with a magazine; plates: wearing any; bar: the bars say something (they are gone in a break when all is full)
    int hp = 0, mag = 0, size = 0, reserve = 0, rockets = 0; f32 life = 0, lost = 0, plate = 0, guard = 0, ammo = 0, reload = -1; Color hp_ink, mag_ink;                 // life, lost (still shown in red for a moment), ammo: 0..1; plate: 0..2; guard: how visible the riot shield is; reload: 0..1, -1 = not reloading; rockets: how many a launcher holds, 0 = it is not one
    std::string money, gain, wave, info; f32 gain_a = 0, clock = 0; std::string key;                    // info: "14 left" in a fight, "in 0:24" in a break; key = what "use" is bound to
    Fallen down[SIM_PLAYERS]; int downs = 0; std::string help; f32 help_t = 0; vec3 help_at; Shot shot[2]; int shots = 0;                        // down: most urgent first; help: who you are helping up
    bool goes_dark = false; std::string dark_for; f32 dark_a = 0;          // the wave that is next brings a blackout; dark_for: how long the breakers stay locked then, "1:15", or empty when they work at once; dark_a: how visible the small sign is, the card tells it first
};
constexpr f32 MAP_R = 107;                                  // the round map in the upper left corner: as wide as the column under it
struct Layout {                                             // where the shared parts stand in this style, in points
    vec2 lamps, place, calls, extras, sale, voices{40, 440}; int extras_to = -1, sale_to = 1; f32 news = 36, ready = 12, slots = 84, say = 206, mine = 158; bool clock = true, wave = true, dot_busy = true; f32 dot = 3; bool all = false, title = true; f32 wide = 0, left = 0;     // left: "All information", how far from the left edge the column of this style reaches, nothing that comes and goes lies over it; all: "All information", the next wave and the blackout stay as long as they last; title: the name of the next wave stands over its enemies, false where the style has it already; wide: how wide the row of the next wave may get, 0 = as always. extras_to -1: grows to the right, 1: to the left; news: upper edge; ready: how far below it "1 of 2 ready" stands once the card is gone; voices: who is talking on the walkie-talkie; slots, say, mine: distance from the lower edge (mine: my own line); clock: large clock at the top in the last ten seconds of a break; wave: news of a wave start with its number, false where the number already stands right above them; dot: radius of the dot that is left of the crosshair, over 4 = there is never more than the dot, 0 = the crosshair itself stays, only weaker; dot_busy: it is there while you help somebody up, too
};
struct Info; struct HudStyle { const char *name, *text; Layout (*layout)(const Ctx&); void (*world)(Ctx&, const Now&); void (*panel)(Ctx&, const Now&); Layout (*all_layout)(const Ctx&); void (*all)(Ctx&, const Now&, const Info&); };      // world: around the crosshair and pinned to people; panel: at the edges
constexpr int HUD_CALM = 6; extern const HudStyle HUD_STYLE[HUD_CALM];
void hud_now(Ctx& c, Now& n);
bool ammo_on_gun(WeaponId id);                              // "Nothing but the gun" knows where the display sits on this gun; without a place the rounds stand beside it
void corners(Ctx& c, const Now& n, bool map);               // Four corners; every style shows it while Tab is held

// ---- text on a baseline ----
inline f32 put(UiDrawList& d, const TextStyle& t, f32 x, f32 base, std::string_view s) { return text(d, t, {x, base - CAP * t.size}, s); }
f32 dark_sign(UiDrawList* d, f32 x, f32 base, const TextStyle& t, const Now& n, f32 a);          // beside the next wave for the rest of the break: the bolt, and "Long blackout" when the breakers stay locked (no time: next to "Wave 8 in 0:21" it would look like a second countdown). Returns its width, 0 = nothing. Without a list it only measures
inline TextStyle bold(f32 size, Color c = ink::white, int align = -1) { return tx(Font::Bold, size, c, align, .75f); }
inline TextStyle med(f32 size, Color c = ink::white, int align = -1) { return tx(Font::Medium, size, c, align, .75f); }
inline TextStyle reg(f32 size, Color c = ink::white, int align = -1) { return tx(Font::Regular, size, c, align, .75f); }
// Rounds in the gun: a number, and for a launcher the rockets themselves, one big or four small. An outline stands where one is missing.
struct Rockets { f32 side, step, w; Rockets(int n, f32 cap) : side(cap * (n > 1 ? 1.24f : 1.34f)), step(side * .52f), w(side * .50f + step * (f32)(n - 1)) {} };
inline f32 rounds_w(const TextStyle& t, const Now& n, std::string_view wide) { return n.rockets ? Rockets(n.rockets, t.size * CAP).w : text_w(num(t), wide); }
void put_rounds(UiDrawList& d, const TextStyle& t, f32 x, f32 base, const Now& n);                    // like put(): x = the left edge, or the right one when the type stands on the right
struct Bit { TextStyle t; std::string_view s; f32 gap = 0; };                                    // gap: room before it, not counted for the first
f32 row_w(std::span<const Bit> b); f32 row(UiDrawList& d, f32 x, f32 base, int align, std::initializer_list<Bit> b);          // several styles on one line; returns the width

// ---- shapes ----
void corner_shade(UiDrawList& d, vec2 corner, f32 w, f32 h, f32 k);                               // soft darkness that fills one corner of the screen
void shot_mark(UiDrawList& d, vec2 m, f32 dir, f32 r, f32 half, f32 thin, f32 thick, f32 power, std::span<const vec2> fade, f32 glow, f32 a);       // red crescent around m: inner edge on the circle r, swelling toward the shooter; fade: (share of the way to the middle, how solid)
void time_ring(UiDrawList& d, vec2 at, f32 r, f32 w, f32 v, Color c, f32 a);                      // what is left of a friend's time: runs out clockwise
void tip(UiDrawList& d, vec2 at, f32 dist, f32 turn, f32 w, f32 h, Color c);                      // small arrow head outside a ring, turn 0 = above it
void plate_icons(UiDrawList& d, f32 x, f32 y, f32 h, f32 step, f32 plate, Color c, f32 a);        // the two armor plates, filled as far as they still hold
void cross_icon(UiDrawList& d, f32 x, f32 mid_y, f32 size, Color c);                              // health cross, x = left edge
void keep_free(HudState& h, Rect r);                                                              // signs that come later stay out of this area
vec2 make_room(Ctx& c, const Fallen& f, Rect box, f32 top, f32 gap = 6);                         // how far the sign of a friend moves to the nearest place where it covers nothing that was placed before. It leaves that place only for a clearly better one with room to spare, so a kicking gun does not throw it to and fro. It glides
inline f32 sign_hold(const HudState& h, const Fallen& f) { return !h.sign_set[f.i] || f.a < .3f ? 0.f : h.sign_turn[f.i] ? 45.f : -45.f; }      // points by which the border moves away, so the name does not change sides again and again
inline f32 edge_hold(const HudState& h, const Fallen& f) { return h.sign_set[f.i] && f.a >= .3f && h.sign_edge[f.i] ? 45.f : 0.f; }      // the same for a friend at the border of the view
void at_edge(HudState& h, const Fallen& f, vec2 own, bool edge);                                  // own: where the sign would stand if nothing were in the way. When it leaves the border, or goes there, it glides
inline bool covers(const Rect& q, const Rect& r) { return q.w > 0 && q.x < r.x + r.w && q.x + q.w > r.x && q.y < r.y + r.h && q.y + q.h > r.y; }
inline f32 under_list(const Ctx& c, const Rect& r) { return covers(c.h.list_at, r) ? 1 - c.h.hints_k : 1.f; }                   // the list of all keys lies over it
inline f32 under_prompt(const Ctx& c, const Rect& r) { return covers(c.h.prompt_box, r) ? 1 - c.h.vis[HudState::Prompt] : 1.f; }       // a long prompt lies over something at large sizes: the prompt is more important
inline f32 settled(const HudState& h, const Fallen& f) { return 1 - .85f * sat((h.sign_far[f.i] - 14) / 40); }       // signs are faint while they cross the screen to another place
void leader(UiDrawList& d, vec2 from, vec2 to, Color c, f32 a, bool cut = false);                                   // thin line from a sign that had to move to the place it means
enum class SignLook : u8 { Corner, Dial, Bare }; void friend_sign(Ctx& c, const Fallen& f, SignLook look);          // the ring over a friend who is down
void help_ring(Ctx& c, const Now& n, vec2 at, f32 r, f32 key);                                    // your hands on a friend: the ring fills around the key you hold
vec2 body_spot(Ctx& c, vec3 at, Rect keep);                                                       // where somebody lies on the screen, held inside `keep`
bool pole_end(const HudState& h, int n, f32 top, vec2& to);                                        // the pole from a sign (its lower edge: top) down to the friend at `to` stops above the first of the n areas that stay free (crosshair, numbers, your own ring, another sign). True: it was shortened
// ---- "All information" (Settings::hud_info 1): every style shows everything all the time, in its own language. What there is to show is worked out once per frame here (hud_info.cpp), each style draws it with the pieces below ----
enum class Fact : u8 { Health, Plates, Shield, Medkit, Gun, Rounds, Other, Frags, Smokes, Claymores, Sentries, CallQ, CallE, Money, Wave, Left, Clock, Map, Place, Power, Friends, ALWAYS, Drink = ALWAYS, Wind, Light, Running, Income, Feed, COUNT };      // up to ALWAYS: never missing (Friends: when there are any)
constexpr int BAG[5] = {0, 4, 1, 2, 3};                       // the order in which the pockets stand on the screen: grenades, smoke, claymores, sentry guns, medkits
struct Pocket { Fact what; const char *icon, *act; int n; bool on; };      // on: in his hand right now
struct Mate { int i = 0; const Player* p = nullptr; f32 hp = 0, left = 0, v = 0; bool down = false, out = false, away = false, helped = false; };      // left: seconds on the floor, v: share of them
std::string left_text(f32 seconds);                        // "28 s", from a hundred seconds on "4:32"
struct Running { const char* icon; f32 left, v; int owner; f32 a; };       // a call-in at work. owner -1: the whole team
struct Info {
    const WeaponSlot* other = nullptr; int other_at = 1; std::string gun, place, clock, wave, title, left, word, rounds, spare; bool fight = false, counts = false;      // other: the gun on his back, in slot other_at; left and word: "30" "left", in a break "0:24" "until it starts"; clock: how long the wave has been going on; counts: the clock runs down
    Pocket pocket[5]; CallinId call[2] = {CallinId::None, CallinId::None}; int medkits = 0; f32 self = 1, guard = 0, drink = 0, drink_k = 0, wind = 0, light = 0, breath = 0; Mate mate[SIM_PLAYERS]; int mates = 0; Running run[4]; int runs = 0;      // self: how strong his own things stand there, weaker while he is on the floor and gone while he is out; guard: 0..1, 0 = no shield; breath: how visible the bar for it is
};
void hud_info(Ctx& c, const Now& n, Info& q);
void fact(Ctx& c, Fact f, Rect r);                          // this is where it stands
struct Fit { Ctx& c; Group g; int from; explicit Fit(Ctx& c) : c(c), g(c.d), from(c.h.shown_n) {} void end(vec2 anchor, f32 k, f32 a = 1, vec2 move = {}); };      // like Group, and the facts shown in it move along
constexpr f32 NONE = .3f;                                   // how strong something is that he does not have
Color share(Color k, f32 a);                                // the same color, a times as strong
void cap(Ctx& c, vec2 middle, const char* act, f32 h, f32 a);      // the key for it, quieter than the caps of a prompt. On the controller its button
f32 cap_w(const Ctx& c, const char* act, f32 h);
void things(Ctx& c, const Info& q, int i, vec2 at, f32 s, f32 key, Color k, f32 a, f32 under);       // one of the pockets (3: the medkits): picture, number at its lower right, the key `under` points below
void medkit_sign(Ctx& c, const Info& q, vec2 left, f32 s, f32 key, Color k, f32 a); f32 medkit_w(const Ctx& c, f32 s, f32 key);      // picture, number, key in one line
void call_sign(Ctx& c, const Info& q, int i, vec2 at, f32 s, f32 key, Color k, f32 a, f32 under);
void other_gun(Ctx& c, const Info& q, Rect r, f32 size, f32 key, Color k, f32 a);                    // key, picture, rounds and reserve of the gun on his back, over the whole width of r
void lamp_words(Ctx& c, vec2 at, f32 size, f32 gap, f32 a, bool grid = false, f32 col = 0); f32 lamp_words_w(const Sim& s, f32 size, f32 gap); void lamp_row(Ctx& c, vec2 at, f32 size, f32 wide, f32 over = 0);      // the four circuits: a light tube, its name below. grid: two by two, the lamp before the name, columns col wide
void place_name(Ctx& c, const Info& q, vec2 left, const TextStyle& t, f32 most);
void incomes(Ctx& c, vec2 at, int align, f32 step, int most, f32 size, f32 a = 1);                   // what came in and for what, the latest first
void feed(Ctx& c, vec2 at, int align, f32 step, int most, f32 size, bool pictures, f32 wide, f32 a = 1);       // who killed whom, the latest at `at`; pictures: the enemy as a picture; wide: no line gets wider
void mate_bar(Ctx& c, const Mate& m, Rect r, Color k, Color back, f32 a);                            // his health and his plates in one bar, or what is left of his time
std::string mate_word(const Mate& m, bool brief = false); Color mate_ink(const Mate& m);             // "$1,250", "Down 31 s" (brief: "31 s"), "Out", "Away"
void mate_line(Ctx& c, const Mate& m, Rect r, f32 size, f32 a);                                      // name, walkie-talkie while he talks, money or how long he has left; below it the bar
void mate_lines(Ctx& c, const Info& q, vec2 at, f32 w, f32 h, vec2 step, f32 size, f32 a = 1);       // all friends, one every `step`
void wave_words(Ctx& c, const Now& n, const Info& q, f32 x, f32 base, int align, f32 size, f32 gap, f32 a = 1, bool titled = false); f32 wave_words_w(const Info& q, f32 size, f32 gap, bool titled = false);      // "Wave 5 / 10  30 left  1:24", in a break "Wave 6 / 10  in 0:24"; titled: with the name of the next wave in between
void run_signs(Ctx& c, const Info& q, vec2 at, int to, f32 step, f32 size, f32 a = 1);               // call-ins at work, the time runs out as a ring; step.x != 0: side by side
void drink_sign(Ctx& c, const Info& q, vec2 left, f32 s, f32 a); f32 drink_w(f32 s);
f32 shield_sign(Ctx& c, const Info& q, vec2 left, f32 s, f32 size, Color k, f32 a);                  // the shield, filled as far as it holds, and how much that is. Faint without one. left: middle of its left edge; returns the width it always takes
// ---- hud_styles_more.cpp ----
Layout bare_info_layout(const Ctx& c), scope_info_layout(const Ctx& c), tags_info_layout(const Ctx& c); void bare_info(Ctx& c, const Now& n, const Info& q), scope_info(Ctx& c, const Now& n, const Info& q), tags_info(Ctx& c, const Now& n, const Info& q);
Layout bare_layout(const Ctx& c), scope_layout(const Ctx& c), tags_layout(const Ctx& c); void bare_world(Ctx& c, const Now& n), bare_panel(Ctx& c, const Now& n), scope_world(Ctx& c, const Now& n), scope_panel(Ctx& c, const Now& n), tags_world(Ctx& c, const Now& n), tags_panel(Ctx& c, const Now& n);
} // namespace bf
