// Black Friday - shared by the menu files: menu.cpp (flow and most screens), menu_settings.cpp, weekly_ad.cpp. Private to src/ui.
#pragma once
#include "ui/kit.h"
#include "ui/steer.h"
namespace bf {
constexpr int ASK_PAD = 3;                                  // the question whether to use a controller that was found (menu_pad.cpp)
constexpr int ASK_ROOMS = 10; struct RoomsState;            // questions from here on belong to menu_rooms.cpp, and what its screens remember
enum SettingsTab : int { TAB_PICTURE, TAB_SOUND, TAB_CONTROLS, TAB_CONTROLLER, TAB_DISPLAY, TAB_GAME };      // MenuState::tab: the pages of the settings in the order in which they stand there
// A made-up moment of a match that shows a HUD style over a picture of the store (hud_demo.cpp).
enum DemoScene { DEMO_FIGHT, DEMO_REVIVE, DEMO_BREAK, DEMO_SCENES }; struct HudDemo; struct HudDemoDeleter { void operator()(HudDemo*) const; }; using HudDemoPtr = std::unique_ptr<HudDemo, HudDemoDeleter>;
HudDemoPtr hud_demo_create(); void hud_demo_draw(HudDemo& m, int scene, int style, const Settings& cfg, Rect box, f32 dt, UiDrawList& d); f32 hud_demo_play(HudDemo& m, const MapData& map, int scene, int style, const Settings& cfg, Rect box, f32 zoom, f32 dt, UiDrawList& d);
struct MenuState {
    Screen now = Screen::Title, from = Screen::Main; Gui g, dlg; f64 time = 0; f32 age = 0; MenuResult out;      // from: where Settings and the Weekly Ad go back to. age: seconds since this screen opened
    int me = 0;                                             // the player at this PC
    int news[12] = {}, news_n = 0;                          // the lines on the card "New in ..." (NEWS_MOST in news.h)
    int ask = 0;                                            // open question: 1 quit, 2 leave the match (alone), 3 use the controller, 4 reset settings, from ASK_ROOMS on: menu_rooms.cpp
    ScreenKeys keys; int drawn = -1, left_at = 0;           // our own keyboard. drawn: which page was drawn last. left_at: what was highlighted when Settings or the Weekly Ad was opened: with the controller the highlight comes back to it
    bool pad_was = false, pad_no = false, pad_want = false; f32 pad_lost = 99;       // the controller: it was there a moment ago | he does not want it as long as it stays connected | ask as soon as a page with a menu is open | seconds since it went missing
    f32 copied = 9;                                         // seconds since something was put on the clipboard
    int tab = 0; Scroll list; GfxSettings before; bool have_before = false; int pick_mode = -1; std::string moved_note; f32 moved_t = 9; bool dirty = false;      // settings
    int pad_pick = 0, pad_from = 0, pad_last = 0; f32 pad_try = 0; std::unordered_map<std::string, int> own_pads; bool own_swap = false; f32 part_y[3] = {}; std::shared_ptr<Settings> undo;      // pages CONTROLS and CONTROLLER (menu_controls.cpp). pad_pick: the button of the controller that gets another action, 0 = none; pad_from: what was highlighted before. own_pads: his own layout while he looks at the ready ones. part_y: where the three parts of CONTROLS begin. undo: the settings before "Back to the usual keys"
    int maps_for = 0; Screen maps_from = Screen::Main;     // the page of the maps: MAPS_SOLO ..., and where Esc leads
    int start_for = 0; Screen start_from = Screen::Main; std::string start_map = "store";      // the page of the first wave (menu_start.cpp): START_SOLO ..., where Esc leads, and for which map
    bool look = false; int look_scene = 0, look_x = 0, look_y = 0; f32 look_t = 0; HudDemoPtr demo;             // the HUD styles at full size (menu_styles.cpp); look_x, look_y: arrow keys of this frame
    int page = -1, crowd = 0; f32 page_x = 0;               // Weekly Ad
    f32 progress = 0, shown = 0; std::string what; int tip = 0; f32 tip_t = 0;                                   // loading
    std::shared_ptr<RoomsState> rooms;
    int best_seen = -1; bool new_best = false; const void* stats_for = nullptr;                                  // end screens
};
enum : int { MAPS_SOLO, MAPS_HOST, MAPS_LOBBY }; enum : int { START_SOLO, START_LOBBY, START_AGAIN };
inline TextStyle mt(Font f, f32 size, Color c = pal::white, int align = -1, f32 shadow = .55f) { TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return t; }
inline TextStyle num_style(TextStyle t) { t.tab = true; return t; }
void menu_go(MenuState& m, Screen s);
void pad_watch(MenuState& m, Settings& cfg, UiInput& in); void pad_question(MenuState& m, Settings& cfg, const UiInput& in, f32 dt, UiDrawList& d); void pad_lost_line(MenuState& m, UiDrawList& d);      // menu_pad.cpp: "Controller found. Use it?", and the line when it goes missing
void head(MenuState& m, UiDrawList& d, std::string_view title, std::string_view sub = {});                       // big slanted title with a red line, store logo on the right
bool foot(MenuState& m, UiDrawList& d, f32& x, const char* id, std::string_view key, std::string_view label);    // small button in the bottom line, x moves on
void band(UiDrawList& d, f32 cx, f32 cy, f32 w, f32 h, f32 dark);                                                // dark strip that fades out at both ends
void spinner(UiDrawList& d, vec2 c, f32 r, f64 time, Color k);
void settings_page(MenuState& m, const Sim* s, Settings& cfg, const UiInput& in, UiDrawList& d);
void styles_page(MenuState& m, const Sim* s, Settings& cfg, const UiInput& in, UiDrawList& d); void styles_box(MenuState& m, Settings& cfg, Rect r, UiDrawList& d); void styles_open(MenuState& m);      // menu_styles.cpp: all HUD styles at full size, and the small preview beside the settings
void weekly_ad(MenuState& m, const Sim* s, const Settings& cfg, const UiInput& in, UiDrawList& d);
// menu_rooms.cpp: Host a room, Join a room, Lobby, their questions and messages, room and password on the pause screen, recent rooms in settings.txt
void host_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d); void join_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d); void lobby_page(MenuState& m, const Sim* s, int me, Settings& cfg, const UiInput& in, UiDrawList& d);
void rooms_moved(MenuState& m, Screen from, Screen to); void rooms_input(MenuState& m, UiInput& in); void rooms_question(MenuState& m, const UiInput& in, f32 dt, UiDrawList& d);      // called by menu_go(), before Gui::begin(), and when ask >= ASK_ROOMS
bool rooms_can_kick(const Sim* s, int me); void rooms_pause(MenuState& m, const Sim* s, int me, UiDrawList& d, Rect panel); void rooms_leave_match(MenuState& m, const Sim* s, int me);
Rect message_card(UiDrawList& d, f32 w, f32 below, std::string_view title, std::string_view name, std::string_view text, bool warn = false); size_t first_sentence(std::string_view s); void update_question(MenuState& m, bool back, UiDrawList& d);      // a small window in the middle; where the first sentence of a message ends; menu_update.cpp: a newer version from the host
// menu_maps.cpp: which map? One page for PLAY SOLO, HOST CO-OP and the host in the lobby
bool maps_offer(); void maps_open(MenuState& m, int what, Settings& cfg); void maps_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d); const UiMap* map_by_id(std::string_view id); const UiMap* map_by_number(int n); std::string_view map_name(int n); void map_scene(UiDrawList& d, Rect r, const UiMap* q, f32 zoom = 1, Color tint = {}); void rooms_back(MenuState& m, const char* entry);
// menu_start.cpp: with which wave does the match begin?
void start_page_open(MenuState& m, int what, std::string_view map, Settings& cfg); void start_page(MenuState& m, const Sim* s, Settings& cfg, const UiInput& in, UiDrawList& d);
bool rooms_load(Settings& s, std::string_view key, std::string_view value); void rooms_save(const Settings& s, std::string& out);
} // namespace bf
