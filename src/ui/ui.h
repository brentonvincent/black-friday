// Black Friday - HUD, menus, shop terminals. Draws through UiDrawList only.
#pragma once
#include "ui/draw.h"
#include "game/sim.h"
#include "net/net.h"
#include "gfx/gfx.h"
#include <map>
namespace bf {
struct View;                                                // client/client.h
enum class PadKind : u8;                                    // platform/platform.h: Xbox, PlayStation, Switch
enum class Font : u8 { Regular, Medium, Bold, Mono, Display };        // condensed HUD family + wide display face
struct UiInput { vec2 mouse; bool down = false, pressed = false, released = false; f32 wheel = 0; std::vector<int> keys_pressed; std::string text; bool back = false, enter = false, up = false, down_key = false, left = false, right = false, prev = false, next = false, pad = false; int again = 0; };   // mouse in UI points. again: so many at the end of keys_pressed come only because a key is held down
// Settings::hud_style: 0 Four corners (default), 1 One line, 2 Nothing but the gun, 3 Around the crosshair, 4 Price tags, 5 One corner, 6 Everything (all panels all the time). auto_light: the flashlight comes on by itself in the dark (the app presses the key).
struct RecentRoom { NetRoom room; i64 when = 0; };         // when: last played, seconds since 1970
// The keys the display reminds of in a fight, but only while the player does not know them: Settings::used counts how often he used each one without being told, after HINT_ENOUGH times it is never mentioned in a fight again.
enum class KeyHint : u8 { Light, Knife, Grenade, Shield, Heal, Help, Aim, Sprint, Ladder, Lean, COUNT }; constexpr int HINT_ENOUGH = 5;
struct Settings { int start_wave = 1; /* a match begins with this wave, see start_chosen() */ GfxSettings gfx; f32 sens = 1.f, ads_sens = .8f, master = .9f, music = .6f, sfx = 1.f; bool invert_y = false, hold_ads = true, hold_crouch = false, show_fps = false; u8 show_hints = 1, used[(int)KeyHint::COUNT] = {}; f32 hud_scale = 1.f; std::string player_name = "Player"; std::unordered_map<std::string, int> keys, keys2, pads; bool subtitles = true; u8 crosshair = 0, preset = 1; int best_wave = 0; u8 hud_style = 0; bool auto_light = true; NetRoom room = {}; std::vector<RecentRoom> recent = {}; bool room_follow = false; u8 down_pick = 0; bool two_kills = true; HelperRule helper[3] = {HELPER_USUAL[0], HELPER_USUAL[1], HELPER_USUAL[2]}; Caps caps;
    bool aim_twice = true, hold_sprint = true;              // aim_twice: two quick presses of the aim button are the knife (never on a controller). hold_sprint: false = one press sprints until he stops
    bool pad = false; f32 pad_sens = 1, pad_sens_up = 1, pad_ads = 1, pad_dead = .12f, pad_rumble = 1; bool pad_invert = false, pad_swap = false; u8 pad_help = 1;
    bool pad_run = true; std::array<std::string, 4> pad_back = {"sprint", "radio", "", ""};      // pad_run: the button for Use, held while he walks ahead and there is nothing to use, makes him run, too. pad_back: what the buttons on the back do beside the button their action has anyway (CODE_PAD + 16 to 19: right, left, right, left), empty = nothing
    //                                                       the controller. pad: he wants to use it. Speed of the view sideways, up and down, and while aiming; dead zone of the sticks 0..1; strength of the rumble 0..1. pad_swap: the left stick looks, the right one walks. pad_help: aim help 0 off, 1 light, 2 strong
    u8 hud_info = 1;                                        // 1 every display style shows all information, 0 calm
    u8 map_range = 1;                                       // how much the small map shows: 0 close, 1 wide, 2 the whole store
    bool radio = true, radio_open = false; f32 radio_volume = 1.f, mic_gain = 1.f; std::string mic = {}, news = {}; std::map<std::string, int> best = {}; std::string map = {}; };      // the walkie-talkie: on at all | the line is always open, no key needed | how loud the others are | how much louder the own microphone is made | its name, empty = the one the system uses. news: the last version whose news were seen (news.h), empty = this PC has never played before   // keys: first key of an action, keys2: its second key, both SDL scancode or mouse button (>=1000), pads: its button on the controller (platform.h, PAD_LONG added = a long press). Only what differs from the usual keys stands in there, 0 = the slot is empty. preset 0 low, 1 medium, 2 high, 3 ultra, 4 custom; best_wave = highest wave reached, for the Weekly Ad. room = the one hosted last, recent = up to five rooms joined, newest first; room_follow = its name is made of player_name and changes with it, until a friend has been in it: their game finds it again by that name
int start_chosen(const Settings& cfg, std::string_view map); int start_again(const Settings& cfg, std::string_view map, int wave);      // the first wave this player has chosen, as far as it is open to them; after a match that ended in `wave`: the open one nearest to where it ended
int best_on(const Settings& s, std::string_view map); bool best_reached(Settings& s, std::string_view map, int wave); int best_anywhere(const Settings& s);       // the highest wave (or level) of this player on one map, 0 = never played there. best_reached: true when it is a new one. The store's is best_wave, all others stand in `best`; `map`: the one he chose last
void settings_load(Settings& s); void settings_save(const Settings& s); void settings_preset(GfxSettings& g, int preset);   /* fills the quality fields for 0 low .. 3 ultra */ std::string key_label(int code); std::string with_keys(const char* text, const Settings& cfg); /* "Press {frag}": the name of the key he has chosen */
int key_for(const Settings& s, std::string_view action);    // for hints and texts: the controller's button while UiEnv::pad is set, else the first key (the second one when the first slot is empty). To find out what somebody presses use the next four
int key1_for(const Settings& s, std::string_view action); int key2_for(const Settings& s, std::string_view action); int pad_for(const Settings& s, std::string_view action);      // what is in the slot, 0 = nothing. pad_for: PAD_LONG added = a long press, a short one is another action
bool key_is(const Settings& s, std::string_view action, int code);      // does this key, mouse button or controller button belong to the action? One of the three slots is enough, short or long does not matter. For menus and counters

// Every rebindable action in menu order. Ids are what Settings::keys stores; key = default (SDL scancode, or KEY_MOUSE + SDL button number, or the wheel codes); button = Buttons bit it sets, 0 for movement and interface keys.
constexpr int KEY_MOUSE = 1000, KEY_WHEEL_UP = 1010, KEY_WHEEL_DOWN = 1011;                          // 1001 left, 1002 middle, 1003 right, 1004 and 1005 side buttons
constexpr int PAD_LONG = 4096;                              // added to a button of the controller: a long press of it
struct KeyAction { const char *id, *label, *group; int key; u32 button; int key2 = 0; int pad = 0; }; std::span<const KeyAction> key_actions();      // key2: a second key it comes with. pad: its button on a controller
struct PadLayout { const char *name, *text; }; std::span<const PadLayout> pad_layouts(); void pad_layout_set(Settings& s, int i); int pad_layout_of(const Settings& s);      // ready-made layouts for the controller: 0 the usual one, 1 left-handed, 2 shoulder buttons. pad_layout_of: -1 = his own
constexpr f32 TURN_PER_COUNT = .044f;                      // degrees the view turns for one count of the mouse when Settings::sens is 1
f32 mouse_turn_cm(f32 sens);                                // how far an 800 dpi mouse moves for a full turn: 26 cm at 1.00
f32 mouse_speed(f32 now, int steps);                        // Settings::sens one or more steps faster or slower, about 10 % each. For the keys "mouse_slower" and "mouse_faster" and for the buttons in the menu
// Facts the app keeps up to date for the interface (all optional, safe defaults). Nothing in src/ui calls the network, window or clipboard itself.
// A match that plays by itself behind a menu (Settings, the HUD styles at full size). While sim is set, the app draws this instead of its menu scene, gun included, and passes the events on to guns, people and effects, but not to the sound.
struct UiStage { const Sim* sim = nullptr; const View* view = nullptr; std::span<const SimEvent> events; f32 wide = 1; u32 cut = 0; };      // wide: `view` sees that much more than a player would (tangent of half the angle), the gun's own angle needs the same factor after viewmodel_draw(). cut: goes up when the scene starts over: forget the last picture
// The walkie-talkie. The app fills this in every frame (src/voice), the interface draws it. Written by the interface: muted, test, ask_mics.
struct UiRadio {
    bool here = false, mine = false, open = false; u8 talking = 0; f32 level[SIM_PLAYERS] = {};                                              // here: there is somebody to talk to. mine: my voice is going out. open: a short tap on the key has opened the line until the next tap. talking: one bit per player, me included. level 0..1: how loud each of them is right now
    const char* trouble = nullptr; std::vector<std::string> mics;                                                                           // trouble: "No microphone found" or another short plain sentence. mics: the names to choose from, filled while ask_mics is set
    u8 muted = 0; bool test = false, ask_mics = false;                                                                                      // muted: one bit per player I do not want to hear. test: play my own microphone back to me, level[me] shows how loud it is
};
// A newer version of the game on its way from the host of a room (session/update.h). The app writes every word, the card on the Join screen shows them (menu_update.cpp).
struct UiUpdate { bool on = false; std::string title, text, line; f32 bar = -1; bool busy = false, warn = false; const char *yes = nullptr, *no = nullptr; };      // text: under the title. bar: 0..1, below 0 = none. line: under the bar, busy: something turns beside it. warn: title is a whole message, its first sentence becomes the title. yes, no: the buttons, nullptr = none
// The maps to choose from (menu_maps.cpp): what their cards say. here: it can be played on this PC; the others come from a friend's room. Up to one of them the menus say nothing about maps.
struct UiMap { std::string id, name, line, picture; int number = 0; bool here = true, climb = false; };
struct UiEnv {
    std::vector<UiMap> maps; std::string opening, coming[SIM_PLAYERS];      // maps: by number. opening: id of the map that is being loaded, its picture stands on the loading screen; empty = the scene does. coming: who is connected but still loads the map, by place
    NetRoom room; std::vector<NetRoomInfo> rooms; std::string rooms_text; bool taken = false, no_retry = false;      // rooms (menu_rooms.cpp): net_room(), net_room_taken(), and while the Join screen is open net_rooms() and net_rooms_text(): why the list may still miss something, empty = complete. no_retry: `error` is final, asking again will not help (removed by the host, another version)
    std::string status, error, giving; bool busy = false; f32 ping_ms[SIM_PLAYERS] = {-1, -1, -1, -1}; const char* path[SIM_PLAYERS] = {};   // net_status_text(), why joining failed; path = "Direct", "Relay", "Same network". giving: update_giving(), for the pause screen of the host
    std::vector<std::pair<int, int>> modes; std::string gpu, version; bool rt_supported = true; f32 fps = 0;                               // modes: screen sizes offered in Settings
    u32 clicks = 0, moves = 0, backs = 0;                   // written by the interface: count up when something is chosen or highlighted, or a screen is left (backs), so the sound side can play a click
    mat4 gun_at; f32 gun_fov = -1; WeaponId gun_id = WeaponId::None;                                                                        // the gun in the player's hands, written by viewmodel_draw() every frame it draws one: matrix of the gun's mesh in the world and FrameInput::cam.viewmodel_fov_y. The style "Nothing but the gun" lays the ammo counter onto it. hud_draw() sets gun_fov back to 0 = no gun to see; -1 = nobody fills this in, then a fixed place at the hip is used
    UiUpdate update; UiRadio radio; bool typing = false;                     // typing: written by menu_draw(): letters go into a text field or a key is being chosen, so B does not mean the walkie-talkie
    bool pad = false, pad_found = false; PadKind pad_kind = {}; std::string pad_name;      // the controller, written by the app every frame. pad: hints show its buttons now, because it was the last thing touched. pad_found: one is connected. Then what the page CONTROLLER shows:
    vec2 pad_left, pad_right; f32 pad_lt = 0, pad_rt = 0; int pad_battery = -1; u64 pad_down = 0; u8 pad_backs = 0;                                          // sticks and triggers as the hardware says, before the dead zone (y up); battery in percent, -1 unknown; bit i: CODE_PAD + i is held right now
    f32 pad_shake = 0;                                      // written by the interface: rumble this strong for .4 s, the app does it and sets it back to 0
    const MapData* map = nullptr; UiStage stage;            // map: the loaded map, set by an app that can draw `stage`; without it the settings show pictures. stage: written by menu_draw(), empty most of the time
};
UiEnv& ui_env();

bool ui_init();                                             // builds the font atlas; call after gfx_load_assets()
f32 ui_text(UiDrawList& d, Font f, f32 size, vec2 pos, std::string_view text, Color c, int align = 0, f32 shadow = .6f);   // align -1 left, 0 center, 1 right; returns width. pos.y = top of the capital letters, which are .70 * size tall
f32 ui_text_width(Font f, f32 size, std::string_view text);
void ui_rect(UiDrawList& d, Rect r, Color c); void ui_round(UiDrawList& d, Rect r, f32 radius, Color fill, f32 border = 0, Color edge = {}); void ui_panel(UiDrawList& d, Rect r, f32 radius = 4, f32 dark = .55f);   // panel = blurred glass
void ui_image(UiDrawList& d, TexId t, Rect r, Color tint = {}, Rect uv = {0, 0, 1, 1}); void ui_line(UiDrawList& d, vec2 a, vec2 b, f32 w, Color c); void ui_arc(UiDrawList& d, vec2 c, f32 r, f32 w, f32 a0, f32 a1, Color col);

constexpr int HUD_STYLES = 7, HUD_FULL = 6; const char* hud_style_name(int style); const char* hud_style_text(int style);            // for the settings and for scripts
f32 hud_size_most(int style, f32 width);                    // how large "Size of the HUD" can get: what this style has room for on a screen this many points wide
struct HudState;                                            // smoothing, hit markers, kill feed, money pops, damage arrows
HudState* hud_create(); void hud_destroy(HudState*); void hud_event(HudState* h, const SimEvent& e, const Sim& s, int me); void hud_draw(HudState* h, const Sim& s, int me, const View* view, const Settings& cfg, f32 dt, UiDrawList& d);
void hud_keys(HudState* h, bool scoreboard_held, bool hints_held, bool light_held = false);          // call every frame before hud_draw with the state of the "scoreboard", "hints" and "light" keys
bool hud_learned(HudState* h, Settings& cfg);               // moves what the player has learned into Settings::used. True: the settings are worth saving (not in the middle of a fight, please)
const char* fired_by(const SimEvent& e, const Sim& s, int who);      // for BloodHit, ArmorHit, ShieldHit and Kill in the name of player `who`: the picture of his robot dog, drone, sentry gun or gunship when that has fired, null when he did it himself
void hud_say(HudState* h, std::string_view text);           // one line where the HUD shows its own messages, e.g. that somebody joined. It stays for as long as this is called, and two seconds more
// Menus return what the player asked for; app.cpp acts on it.
enum class MenuAct : u8 { None, Solo, StartMatch, Resume, Leave, Quit, Apply, Retry, HostRoom, JoinRoom, JoinListed, JoinAddress, CopyRoom, PasteRoom, KickPlayer, UpdateYes, UpdateNo, SetMap };   // SetMap: MenuResult::map, in the lobby or after the end of a match. Solo and HostRoom name their map there, too. CopyRoom: put MenuResult::text on the clipboard. PasteRoom: hand the clipboard to the next menu_draw through UiInput::text. Victory: Resume = stay for the next shift, Leave = leave victorious
// HostRoom, JoinRoom: MenuResult::room. JoinListed: id from net_rooms(), text = password. JoinAddress: text = address, room.password. KickPlayer: player = slot 1..3. save: Settings changed, write them to disk (comes with any act, also with None)
struct MenuResult { MenuAct act = MenuAct::None; std::string text, map = {}; NetRoom room = {}; u64 id = 0; int player = -1; bool save = false; };
enum class Screen : u8 { Title, Main, Join, Lobby, Settings, Loading, Pause, GameOver, Victory, None, WeeklyAd, Host, Maps, Start };
struct MenuState; MenuState* menu_create(); void menu_destroy(MenuState*); void menu_open(MenuState*, Screen s); Screen menu_screen(const MenuState*);
void pause_sign(const Sim& s, int me, UiDrawList& d);        // over the picture while another player has the menu open, and for the seconds before it goes on
MenuResult menu_draw(MenuState* m, const Sim* s, int me, Settings& cfg, const UiInput& in, f32 dt, UiDrawList& d); void menu_progress(MenuState*, f32 p, const char* what, bool at_once = false);      // at_once: the line does not run up to p, it stands there. p below 0: only what never changes on the loading screen, for its photo (src/gfx/boot.cpp)
void rooms_remember(Settings& s, const NetRoom& r);         // a join has worked: this room goes to the top of Settings::recent. The app calls it with net_room() and saves the settings
bool rooms_visited(Settings& s, const NetRoom& r);          // somebody has come into our own room. True when the settings have changed by that and want to be saved
// Laptop / ATM / bench / claw screens. Returns true and fills `out` when the player buys something. cfg: the keys of the player, they are shown and work in here, too (1 and 2 choose a gun, R fills all ammo).
struct ShopState; ShopState* shop_create(); void shop_destroy(ShopState*); void shop_open(ShopState*, ShopKind k, int interact_index); void shop_close(ShopState*); bool shop_is_open(const ShopState*);
bool shop_draw(ShopState* st, const Sim& s, int me, const UiInput& in, f32 dt, UiDrawList& d, Request& out, const Settings* cfg = nullptr); void shop_event(ShopState*, const SimEvent& e, int me);
} // namespace bf
