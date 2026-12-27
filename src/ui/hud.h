// Black Friday - what the HUD files share: hud.cpp (corner panels, center, banners) and minimap.cpp (map picture, markers, scoreboard).
#pragma once
#include "client/client.h"
#include "ui/kit.h"
#include "ui/places.h"
namespace bf {
struct Json;
// The levels of a map (floors.cpp), 0 = the lowest. In the store the upper one is made of single walkways over the ground: the office, the gallery in the dock and the loft (decks, in meters). Elsewhere every level is a whole floor and only its height counts (floors, from the card of the map).
struct FloorPlan {
    struct Deck { f32 x0 = 0, x1 = 0, z0 = 0, z1 = 0, y = 0; }; struct Stair { vec3 top; vec2 down; f32 width = 0, run = 0; }; std::vector<Deck> decks; std::vector<Stair> stairs; Deck hatch; std::vector<f32> floors; std::vector<std::string> names;      // a stair: middle of its upper edge, the way down (x, z), how wide and how long it is. names: what the floors are called, "Upper deck"
    int count() const { return !floors.empty() ? (int)floors.size() : decks.empty() ? 1 : 2; } bool whole() const { return floors.size() > 1; }      // whole: every level has a picture of its own
    bool read(const Json& j); int at(vec3 p, f32 lean = 0) const; int keep(vec3 p, int was) const;       // at: the level of somebody whose feet are at p, lean is added to his height. keep: the same, but halfway up the stairs he stays where he was, so nothing flickers
};
struct MapPicture { TexId tex = 0, up = 0; Rect up_at; std::vector<TexId> floor; u8 level[(int)Zone::COUNT] = {}; std::string called[(int)Zone::COUNT]; FloorPlan plan; const MapData* map = nullptr; std::string name; f32 x0 = 0, z0 = 0, x1 = 1, z1 = 1, px = 0; Rect play; bool painted = false; vec3 label[(int)Zone::COUNT]; f32 room[(int)Zone::COUNT] = {}; bool has_label[(int)Zone::COUNT] = {}, by_hand[(int)Zone::COUNT] = {}; };      // top-down picture and the world rectangle it covers; up: the upper level alone, up_at: its rectangle (x, z); play: the part of the world where something happens; by_hand: the name of this area has its place from the file; floor: one picture for each whole floor, all of the same size (then tex is the lowest); level: the floor an area lies on; called: its name
struct HudState {
    f64 time = 0; bool tab = false, hints = false; f32 tab_k = 0, hints_k = 0; Rect list_at; u32 last_tick = 0; int match_wave = -1;
    // smoothed numbers
    f32 money = -1, money_w = 100, hp = 100, hp_lag = 100, plate = 0, slot[8] = {}, stamina_k = 0, battery_k = 0, drink_k = 0, cross_k = 1, spread = 2, prep_k = 0, dark_k = 0, sale_k = 0, prompt_k = 0, down_k = 0, dead_k = 0, fell_k = 0, joke_t = 0, reload_k = 0, medkit_k = 0, wave_h = 60, scan_k = 0, mark_k = 0; f32 seen[MAX_ENEMIES] = {}; f32 mate_k[SIM_PLAYERS] = {}, mate_hp[SIM_PLAYERS] = {}, lamp[CIRCUITS] = {}, chip[6] = {}; std::string prompt;
    // things that happened
    struct Pop { i32 amount; u8 why; f32 t; }; std::vector<Pop> pops;
    struct Feed { i8 killer; EnemyType type; WeaponId gun; u8 part; f32 t, y; const char* by; bool diver = false, rusher = false; const char* name() const; const char* picture() const; }; std::vector<Feed> feed;
    struct Hurt { vec3 from; f32 amount, t; }; std::vector<Hurt> hurt;
    struct Mark { vec3 pos; i8 player; i16 enemy; f32 t; }; std::vector<Mark> marks;
    struct Note { std::string text; Color color; f32 t; const char* icon; }; std::vector<Note> notes;
    // hit_on: whom I hit last with my own hands, hit_t ago
    f32 hit_t = 9, kill_t = 9, plate_break_t = 9, guard = 0, guard_up = 0, guard_t = 99, guard_hit_t = 9, guard_break_t = 9, knife_t = 9, money_t = 9, name_t = 9; enum Hit : u8 { Stopped, Leg, Plated, Body, Head }; u8 hit_kind = Body; int hit_on = -1; bool kill_head = false, knife_hit = false; WeaponId last_gun = WeaponId::None; int last_slot = -1;
    Line line = Line::None; f32 line_t = 99; int wave_title = 0; f32 wave_t = 99, prep_t = 0, ready_t = 99; int ready_n = 0; bool wave_clear = false; int bonus = 0; f32 sale_t = 99;
    // calm style: how visible each part is right now, one message at a time, and what the player had a moment ago
    enum Part { Health, Armor, Breath, Medkit, Drink, Light, Gun, Bars, Rest, Busy, Purse, Hurting, Slots, Callins, Card, Clock, Ready, Cleared, Begins, Dark, Won, Sale, Lamps, Place, Prompt, Reload, Vital, Count, Plate, Spare, Goals, Why, GoalText, Guard, More, Kind, PARTS }; f32 vis[PARTS] = {};
    struct Msg { std::string text; const char* icon; Color color; int rank; f32 wait; }; std::vector<Msg> queue; Msg msg{}; f32 msg_t = 99; i32 gain = 0; f32 gain_t = 99, light_t = 99, slots_t = 99, callin_t = 99, start_t = 0, zone_t = 99, still_t = 0; int zone = -2, zone_new = -2; bool light = false, has_last = false;
    struct Had { WeaponId gun[2]; u8 tier[2], cur, frags, claymores, sentries, smokes; CallinId call[2]; } had{}; int groups = 0, words = 0; f32 tag_k[SIM_PLAYERS] = {}, gun_k[MAX_ENEMIES] = {}, plain[MAX_ENEMIES] = {};      // gun_k: how clearly the sign over a sentry gun shows; plain: 1 = a helicopter or a tank stands so close before him that its mark steps back
    f32 mate_left[SIM_PLAYERS] = {}; std::string help; f32 help_t = 0; vec3 help_at; f32 left_t = 99, full_t = 0, rows = 0, slide[4] = {-1, -1, -1, -1}, edge_k[SIM_PLAYERS] = {}, sign_far[SIM_PLAYERS] = {}, armor = -1, armor_t = 99, fold[2] = {1, 1}; int left = -1, dark_was = -1, next_wave = -1, style_was = -1, info_was = -1; f32 dark_t = 99, next_dark = -1; i32 purse = -1;      // seconds a friend on the floor had last, who is being helped up, and when money or the number of enemies last changed
    std::string prompt_more; bool drank = false, msg_high = false; Rect prompt_box, said_box; f32 prompt_top = 0, reload_y = 76, reload_top = 0;                              // where the prompt and the message stand right now: the signs of friends make room
    Rect down_box;                                          // where the sign "You're down" stands, other signs make room
    bool told = false;                                      // the prompt at a locked breaker says how long it takes, so the clock does not
    vec2 sign_to[SIM_PLAYERS] = {}, sign_at[SIM_PLAYERS] = {}; vec2 sign_own[SIM_PLAYERS] = {}; bool mate_fell[SIM_PLAYERS] = {}, sign_set[SIM_PLAYERS] = {}, sign_turn[SIM_PLAYERS] = {}, sign_edge[SIM_PLAYERS] = {};       // how far the sign of a friend who is down has to stand from its own place, and where it is now; sign_far: points it still has to glide; sign_turn: the name stands on the left of the sign; sign_edge: it sticks to the border, because the friend is out of view
    f32 voice[SIM_PLAYERS] = {}, voice_k[SIM_PLAYERS] = {}, voice_t[SIM_PLAYERS] = {9, 9, 9, 9}, line_k = 0; std::string trouble;      // walkie-talkie: how loud each player is, how clearly the mark shows, seconds since the last word; line_k: my own line is open
    static constexpr int KEY_ROWS = 16; struct Key { f32 k = 0, y = 0, lit = 0, fit = 9, seen = 0, rest = 0; bool on = false, was = false; } key[KEY_ROWS]; u8 fresh[(int)KeyHint::COUNT] = {};       // keys on the screen (hud_keys.cpp). k: how visible the line is, y: where, lit: how much it helps right now, fit: seconds since it last would have helped, seen: how long it is shown, rest: seconds until it may come again. fresh: used without being told, not yet in the settings
    f32 front_t = 99, bite_t = 99, dark_s = 0, key_x = 0; bool listing = false, light_key = false; Rect keys_box;       // seconds since a shot came from the front, since a dog bit, how long he has been standing in the dark; listing: the whole list, not single hints
    struct Goal { u16 id = 0; EnemyType type = EnemyType::AttackHeli; f32 k = 0, hp = 1, lag = 1, still = 9; bool here = false; } goal[4]; std::string goal_text, goal_why; int goal_left = 0; f32 goal_t = 0, goal_on = 0; Rect goal_box; vec3 ping_from; f32 ping_t = 99, ping_said = 99, alone_t = 0;      // the machines everybody has to destroy (hud_calm.cpp), each keeps its place in the row. k: how visible, lag: the health it had a moment ago, still: seconds since the last hit; goal_t: seconds since the line stands there, goal_on: since the task began. goal_box: where it stands, marks keep below it. ping: a scanner has just found him, from there, ping_said: since the words for it were on the screen
    struct Reach { vec3 at; f32 r = 0, k = 0, close = 0, edge[48] = {}; u8 turn = 0; Rect said; } reach;      // the ring on the floor that shows how far the blast of a rocket goes: its middle, radius, how visible it is, how much the shooter stands in it himself, how freely each piece of it can be seen
    bool breaker_known[CIRCUITS] = {}; f32 zone_quiet[(int)Zone::COUNT] = {}; u8 map_side[SIM_PLAYERS] = {};       // map_side: where the name of a player stands on the big map, 0 above him, 1 below, 2 right, 3 left, then the corners
    Rect placed[96]; int placed_n = 0, floor_n = 0; bool full = false;      /* full: so many words that everything that can wait does. floor_n: friends who are down. From two on the signs say only what differs: name, time, distance */ std::vector<Rect> fixed, fixed_was, hung; struct Faint { u32 key; f32 k; bool used; }; std::vector<Faint> faint;      // fixed: where the texts with a place of their own stand, fixed_was: and stood in the frame before, hung: the words that hang in the world in this frame, faint: how clearly each of those shows (room_for() in minimap.cpp)
    f32 floor_k = 0, mate_floor[SIM_PLAYERS] = {}, foe_floor[MAX_ENEMIES] = {}, ladder_t = 0; int level = 0; bool floor_set = false, climbs = false, ladder_told = false;      // which level I am on, and everybody else, gliding (floors.cpp); level: mine as a whole number. ladder_t: how long he has been standing at a ladder; climbs: he hangs on one; ladder_told: this time the keys for it are shown
    struct Shown { u8 what; Rect at; } shown[64]; int shown_n = 0; int kept_words = 0; f32 shield_t = 99, shield_ok = 99, shield_k = 0; bool shield_had = false, shield_ask = false; Rect shield_box;      // shown: where every fact of "All information" stands in this frame (hud_info.cpp), for the tests and for signs that make room; kept_words: words of the parts that never change place. shield_*: he has a shield and has never raised it: the key for it, and one word when he does
    TickTrack mates[SIM_PLAYERS]; MapPicture map;
};
struct Lens {                                               // world to screen, in HUD points
    vec3 eye; quat inv; f32 t = .5f, asp = 16.f / 9.f, W = 1920, H = 1080; bool on = false;
    bool at(vec3 p, vec2& o) const { vec3 c = rotate(inv, p - eye); f32 z = -c.z; if (!on || z < .05f) return false; o = {W * .5f + c.x / (z * t * asp) * W * .5f, H * .5f - c.y / (z * t) * H * .5f}; return true; }
    bool seen(vec3 p, vec2& o) const { return at(p, o) && o.x > 0 && o.y > 0 && o.x < W && o.y < H; }
    vec2 held(vec3 p, bool& edge, f32 mx = 170, f32 my = 190, f32 in = 0) const;            // like at(), but things outside the view stick to an ellipse near the border and point the way. in: points farther inside they must be to count as seen
    f32 dist(vec3 p) const { return length(p - eye); }
};
struct Ctx { HudState& h; UiDrawList& d; const Sim& s; int me; const Player& p; const View* view; const Settings& cfg; f32 dt, W, H; Lens lens; int wave_now; };
inline TextStyle tx(Font f, f32 size, Color c = pal::white, int align = -1, f32 shadow = .6f) { TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return t; }
inline TextStyle num(TextStyle t) { t.tab = true; return t; }
inline f32 from_middle(const Ctx& c, f32 y) { return c.H * .5f + (y - 540) * std::min(1.f, c.H / 1080); }      // the full display: a height on the screen of 1080 points, for one that has fewer or more of them because the player made everything bigger or smaller
inline f32 clear_of_gun(f32 middle, f32 w) { return middle - 56 - w * .5f; }                                // what stands under the crosshair for a moment ends 56 points left of it, always at the same place. In front of a wall, a counter or a breaker the guns turn in, and gun and hands then begin up to 49 points left of the crosshair at that height (Doorbuster; measured in pictures of the game with and without the gun, all eleven guns). Only the bow of Rain Check reaches further. Returns the middle
void down_sign(Ctx& c, f32 a, f32 left = 0);                                                                    // you are down: the time that is left, who helps you, what you can do
int watched_player(const Ctx& c);                           // whom a dead player is looking at, -1 = nobody (hud_calm.cpp)
inline void plate_back(UiDrawList& d, Rect r, f32 k = .50f) { ui_round(d, r, 3, rgba(0x080A0A, k)); }     // quiet dark backing behind text
// hud.cpp
void hit_marker(Ctx& c); void scanned(Ctx& c); void knife_sign(Ctx& c, vec2 at); void crosshair(Ctx& c, f32 strength = 1); f32 cross_radius(const Ctx& c, f32 share); void key_list(Ctx& c); void follow_vitals(Ctx& c); inline bool guard_shows(const Ctx& c) { return c.p.can_fight() && (c.p.shield > 0 || c.h.guard_break_t < .55f); } void fps_line(Ctx& c);
std::string prompt_note(const Ctx& c, int target);           // the small line under a prompt: "Your shotgun stays here", what the drink does; "" = nothing to add (hud_calm.cpp)
struct Crowd { std::vector<WaveLine> l; int count; bool brief = false; explicit Crowd(const WaveDef& w) : l(wave_lines(w)), count((int)l.size()) {} const char* name(int i) const { return brief ? brief_name(l[i]) : line_name(l[i]); } };      // who is coming, added up per class, kamikaze drones and bombs on their own
// The row of a preview: every column as wide as the name in it, so that long names fit and the gaps are even. When the row gets too long, the short names stand there, and if that is not enough all get smaller together (name and q change). at: the middle of each one, seen from the middle of the row; a blackout is the last one.
struct CrowdRow { f32 at[(int)EnemyType::COUNT + 3], w[(int)EnemyType::COUNT + 3], all = 0; CrowdRow(Crowd& q, bool dark, TextStyle& name, f32 least, f32 most); };
// hud_calm.cpp
void hud_announce(HudState& h, const std::string& line);     // what the announcer adds in a break (words.h, Theme::lines)
void calm_event(HudState& h, const SimEvent& e, const Sim& s, int me); void calm_draw(Ctx& c); void info_draw(Ctx& c); void dark_edges(UiDrawList& d, size_t from);              // "All information": letters and signs drawn since then stand out from a white wall as well
void age_news(HudState& h, f32 dt); std::string rounds_text(const SimEvent& e, const Sim& s, int me);       // "+5 rounds", with the name of the gun when it is not the one in your hands
f32 show(Ctx& c, HudState::Part p, bool want, f32 in = 13, f32 out = 6);                    // fades a part in or out, returns 0..1
void group(Ctx& c, f32 k); void shade(UiDrawList& d, Rect r, f32 k, f32 spread = 58);       // counts a visible group for the calm limits; soft darkness behind text
void voices(Ctx& c, vec2 at, f32 mine, bool names = true);                                                     // walkie-talkie: who is talking (from `at` downward), and my own line (mine: points above the lower edge). names: false = the style shows in its list of friends who talks
void shield_hint(Ctx& c);                                   // he has picked up a shield: the key that raises it stands near the middle until he has done it once, then one word that it works (hud_info.cpp)
struct Pouch { const char *act, *icon; int n; bool on; }; std::array<Pouch, 4> bag_of(const Player& p);      // what he can throw or put down, in the order in which it stands on the screen; on: in his hand right now. The last one, the sentry gun, is only shown when he has one
void keys(Ctx& c, bool prompt); void keys_event(HudState& h, const SimEvent& e, const Sim& s, int me); bool key_helps(const Ctx& c, KeyHint k);       // hud_keys.cpp: the list in a break, the key that helps in a fight; key_helps: may the display still name this key (not switched off, not learned, not just used)?
void guard_icon(UiDrawList& d, const HudState& h, f32 x, f32 y, f32 s, Color c, f32 a);      // the riot shield he carries, s points high and .56 s wide, x y: upper left corner. Filled as far as it still holds, faint on his back, bright and larger while it is raised; a hit shakes it, and when it breaks the halves fall apart (hud_styles.cpp)
void goals(Ctx& c, f32 y, bool panel);                                                      // "Shoot down the helicopters  2 left" and a thin bar for each of them, centered below y; panel: on dark glass
void extras(Ctx& c, vec2 at, int to);                                                       // medkit, energy drink and flashlight, only while they matter
// floors.cpp
void follow_floors(Ctx& c);                                 // who is on which level, once per frame
f32 rise_of(const Ctx& c, vec3 at); f32 rise_of(const Ctx& c, const Enemy& e); f32 mate_rise(const Ctx& c, int player);      // its level minus mine: 1 = on the floor above me, -1 = below me, 0 = here, or it flies
bool in_the_air(const Ctx& c, const Enemy& e);              // a drone, a man on a rope, somebody on a roof
const std::vector<vec3>& machine_spots(const Sim& s, const FloorPlan& plan, f32 px_per_m, f32 icon, f32 lower, int only = -1);      // only: those of one floor. where the pictures of all s.interacts stand on a map of that scale, so that none covers another one, a ladder or the stairs
f32 rise_k(f32 rise);                                       // how clearly the arrow for that shows, 0..1
void floor_arrow(UiDrawList& d, vec2 at, f32 size, f32 rise, Color k, bool edge = false);      // the small arrow, up or down, beside everything that is on the other floor; edge: with a dark outline, for the maps
std::string ladder_prompt(Ctx& c, bool busy);               // "^ Climb" at the foot of a ladder, "^ Climb down" at its upper end (^ = the key for forward), "" = nothing; busy: something more important stands there. Call it in every frame
// minimap.cpp
void minimap_round(Ctx& c, vec2 at, f32 r, f32 px_per_m, f32 a, bool cone, f32 rim); void markers_calm(Ctx& c); void minimap_box(Ctx& c, Rect r, f32 px_per_m, bool frame); void hang_words(HudState& h); void follow_enemies(Ctx& c);      // rim: width of the line around it, 0 = none; follow_enemies: how clearly each enemy shows on the maps right now, once per frame
const MapPicture& store_map(const Sim& s, f32 px); void map_prepare(HudState& h, const Sim& s, f32 px); void minimap(Ctx& c, Rect r); void power_lamps(Ctx& c, Rect r); void world_markers(Ctx& c); void sentry_signs(Ctx& c); void scoreboard(Ctx& c);
f32 scoreboard_voice_x(f32 w);                              // where the walkie-talkies stand in a table of this width
void scoreboard_table(UiDrawList& d, const Sim& s, int me, Rect r);                         // also used by the end screens
const char* interact_icon(Interact::Kind k);
} // namespace bf
