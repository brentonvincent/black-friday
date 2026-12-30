// Black Friday - player settings on disk, the list of rebindable actions and the names of keys.
#include "ui/menu.h"
#include "ui/news.h"
#include "platform/platform.h"
#include <charconv>
#include <filesystem>
#include <fstream>
namespace bf {
// Key codes are USB HID usage numbers, which is what SDL calls scancodes: they name a place on the keyboard, not a letter, so WASD works on every layout.
// The buttons of a controller by their place (CODE_PAD + SDL_GamepadButton): what is written on them depends on who made it, see key_label().
constexpr int PAD_A = CODE_PAD, PAD_B = CODE_PAD + 1, PAD_X = CODE_PAD + 2, PAD_Y = CODE_PAD + 3, PAD_VIEW = CODE_PAD + 4, PAD_L3 = CODE_PAD + 7, PAD_R3 = CODE_PAD + 8, PAD_LB = CODE_PAD + 9, PAD_RB = CODE_PAD + 10, PAD_UP = CODE_PAD + 11, PAD_DOWN = CODE_PAD + 12, PAD_LEFT = CODE_PAD + 13, PAD_RIGHT = CODE_PAD + 14;
static const KeyAction ACTIONS[] = {                        // id, what the page says, group, key, button bit, second key, button of the controller
    {"forward", "Move forward", "Movement", 26, 0, 0, CODE_PAD_LS}, {"back", "Move back", "Movement", 22, 0, 0, CODE_PAD_LS + 1}, {"left", "Move left", "Movement", 4, 0, 0, CODE_PAD_LS + 2}, {"right", "Move right", "Movement", 7, 0, 0, CODE_PAD_LS + 3},
    {"sprint", "Sprint", "Movement", 225, BTN_SPRINT, 0, PAD_L3}, {"jump", "Jump / Climb", "Movement", 44, BTN_JUMP, 0, PAD_A}, {"crouch", "Crouch / Slide", "Movement", 6, BTN_CROUCH, 224, PAD_B},
    {"fire", "Fire", "Weapons", KEY_MOUSE + 1, BTN_FIRE, 0, CODE_PAD_RT}, {"aim", "Aim", "Weapons", KEY_MOUSE + 3, BTN_ADS, 0, CODE_PAD_LT}, {"reload", "Reload", "Weapons", 21, BTN_RELOAD, KEY_WHEEL_DOWN, PAD_X},
    {"weapon1", "First gun", "Weapons", 30, BTN_WEAPON_1}, {"weapon2", "Second gun", "Weapons", 31, BTN_WEAPON_2}, {"weapon_next", "Switch guns", "Weapons", KEY_WHEEL_UP, BTN_WEAPON_NEXT, 0, PAD_Y},
    {"melee", "Knife", "Weapons", 25, BTN_MELEE, 0, PAD_R3}, {"inspect", "Look at your gun", "Weapons", 28, BTN_INSPECT},
    {"frag", "Grenade (hold to cook)", "Gear", 32, BTN_FRAG, 10, PAD_RB}, {"smoke", "Smoke bomb", "Gear", 29, BTN_SMOKE, 35, PAD_DOWN + PAD_LONG}, {"claymore", "Claymore", "Gear", 33, BTN_CLAYMORE, 0, PAD_LB}, {"sentry", "Sentry gun", "Gear", 34, BTN_SENTRY, 0, PAD_LB + PAD_LONG}, {"medkit", "Use medkit", "Gear", 11, BTN_MEDKIT, 0, PAD_UP}, {"light", "Flashlight", "Gear", 23, BTN_LIGHT, 0, PAD_DOWN},
    {"callin_q", "First call-in", "Gear", 20, BTN_CALLIN_Q, 0, PAD_LEFT}, {"callin_e", "Second call-in", "Gear", 8, BTN_CALLIN_E, 0, PAD_RIGHT},
    {"use", "Use / Pick up / Revive", "Team", 9, BTN_USE, 0, PAD_X + PAD_LONG}, {"ping", "Ping", "Team", 27, BTN_PING, 0, PAD_VIEW}, {"ready", "Ready (skip the break)", "Team", 40, BTN_READY, 0, PAD_Y + PAD_LONG}, {"radio", "Walkie-talkie", "Team", 5, 0, 0, PAD_UP + PAD_LONG}, {"scoreboard", "Scoreboard and store map", "Team", 43, 0, 0, PAD_VIEW + PAD_LONG},
    {"hints", "Show all keys", "Screen", 58, 0}, {"info", "More or less on the screen", "Screen", 12, 0}, {"mouse_slower", "Mouse slower", "Screen", 45, 0}, {"mouse_faster", "Mouse faster", "Screen", 46, 0},
};
std::span<const KeyAction> key_actions() { static const std::vector<KeyAction> LIST = [] { std::vector<KeyAction> o; for (auto& a : ACTIONS) if (a.button != BTN_SENTRY || machine_ready(EnemyType::Sentry)) o.push_back(a); return o; }(); return LIST; }      // nobody sees a key for something that is not in the game yet
f32 mouse_speed(f32 now, int steps) { f32 v = clampf(now, .05f, 10.f); for (; steps; steps += steps > 0 ? -1 : 1) { const f32 k = steps > 0 ? v * 1.1f : v / 1.1f, r = std::round(k * 20.f) / 20.f; v = std::fabs(r - v) > .02f ? r : v + (steps > 0 ? .05f : -.05f); } return clampf(std::round(v * 20.f) / 20.f, .05f, 10.f); }
f32 mouse_turn_cm(f32 sens) { return 360.f / (TURN_PER_COUNT * std::max(.01f, sens)) / 800.f * 2.54f; }
static const KeyAction* action_of(std::string_view id) { for (auto& a : ACTIONS) if (id == a.id) return &a; return nullptr; }
static int slot_of(const std::unordered_map<std::string, int>& own, std::string_view id, int usual) { if (!own.empty()) if (auto it = own.find(std::string(id)); it != own.end()) return it->second; return usual; }
int key1_for(const Settings& s, std::string_view id) { const KeyAction* a = action_of(id); return slot_of(s.keys, id, a ? a->key : 0); }
int key2_for(const Settings& s, std::string_view id) { const KeyAction* a = action_of(id); return slot_of(s.keys2, id, a ? a->key2 : 0); }
int pad_for(const Settings& s, std::string_view id) {       // walking is always on a stick: which one says pad_swap
    const KeyAction* a = action_of(id); if (!a) return 0; if (a->pad >= CODE_PAD_LS && a->pad < CODE_PAD_RS) return a->pad + (s.pad_swap ? CODE_PAD_RS - CODE_PAD_LS : 0); return slot_of(s.pads, id, a->pad);
}
static bool pad_halves(const Settings& s, int code) { for (auto& a : ACTIONS) if (pad_for(s, a.id) == (code ^ PAD_LONG)) return true; return false; }      // does the other half of this button, short or long, do something as well? If not, it answers at once and nobody needs to hold it
int key_for(const Settings& s, std::string_view id) {
    if (ui_env().pad) {                                     // what has no button of its own shows the one that does the same; what only the keyboard can do shows its key
        int c = pad_for(s, id); if (!c && (id == "weapon1" || id == "weapon2")) c = pad_for(s, "weapon_next"); if (!c && id == "hints") c = pad_for(s, "scoreboard"); if (c) return c >= PAD_LONG && !pad_halves(s, c) ? c - PAD_LONG : c; }
    const int k = key1_for(s, id); return k ? k : key2_for(s, id);
}
bool key_is(const Settings& s, std::string_view id, int code) {
    if (code <= 0) return false; if (key1_for(s, id) == code || key2_for(s, id) == code) return true;
    const int c = pad_for(s, id); return c && (c == code || (c == code + PAD_LONG && !pad_halves(s, c)));
}
// The layouts one can choose. The first one is what the table above says.
static constexpr struct { const char* id; int pad[2]; } LAYOUT[] = {{"fire", {CODE_PAD_LT, PAD_RB}}, {"aim", {CODE_PAD_RT, PAD_LB}}, {"frag", {PAD_LB, CODE_PAD_RT}}, {"claymore", {PAD_RB, CODE_PAD_LT}}, {"sentry", {PAD_RB + PAD_LONG, CODE_PAD_LT + PAD_LONG}}, {"sprint", {PAD_R3, PAD_L3}}, {"melee", {PAD_L3, PAD_R3}}};
std::span<const PadLayout> pad_layouts() { static constexpr PadLayout L[] = {{"Standard", "Left stick to walk, right stick to look, fire and aim with the triggers."}, {"Left-handed", "The sticks change places, and so do fire and aim."}, {"Shoulder buttons", "Fire and aim with the shoulder buttons, grenade and claymore with the triggers."}}; return L; }
void pad_layout_set(Settings& s, int i) { s.pads.clear(); s.pad_swap = i == 1; if (i == 1 || i == 2) for (auto& q : LAYOUT) if (const KeyAction* a = action_of(q.id); a && a->pad != q.pad[i - 1]) s.pads[q.id] = q.pad[i - 1]; }
int pad_layout_of(const Settings& s) { for (int i = 0; i < 3; i++) { Settings t; pad_layout_set(t, i); bool same = t.pad_swap == s.pad_swap; for (auto& a : ACTIONS) same = same && pad_for(t, a.id) == pad_for(s, a.id); if (same) return i; } return -1; }
std::string key_label(int c) {
    if (c <= 0) return "-";
    if (c >= PAD_LONG) return pad_char(PAD_HOLD) + key_label(c - PAD_LONG); if (c >= CODE_PAD && c < CODE_PAD_END) return pad_char(PAD_CHAR + (u32)ui_env().pad_kind * 64 + (u32)(c - CODE_PAD));
    if (c >= KEY_MOUSE) { switch (c) { case 1001: return "Left mouse"; case 1002: return "Middle mouse"; case 1003: return "Right mouse"; case KEY_WHEEL_UP: return "Wheel Up"; case KEY_WHEEL_DOWN: return "Wheel Down"; default: return strf("Mouse %d", c - KEY_MOUSE); } }
    if (c >= 4 && c <= 29) return std::string(1, (char)('A' + c - 4));
    if (c >= 30 && c <= 38) return std::string(1, (char)('1' + c - 30));
    if (c >= 58 && c <= 69) return strf("F%d", c - 57);
    if (c >= 104 && c <= 115) return strf("F%d", c - 91);
    if (c >= 89 && c <= 97) return strf("Num %d", c - 88);
    static constexpr struct { int c; const char* n; } N[] = {{39, "0"}, {40, "Enter"}, {41, "Esc"}, {42, "Backspace"}, {43, "Tab"}, {44, "Space"}, {45, "-"}, {46, "="}, {47, "["}, {48, "]"}, {49, "\\"}, {50, "#"}, {51, ";"}, {52, "'"}, {53, "`"}, {54, ","}, {55, "."}, {56, "/"}, {57, "Caps"},
        {70, "Print"}, {71, "Scroll"}, {72, "Pause"}, {73, "Insert"}, {74, "Home"}, {75, "PgUp"}, {76, "Delete"}, {77, "End"}, {78, "PgDn"}, {79, "→"}, {80, "←"}, {81, "↓"}, {82, "↑"}, {83, "NumLk"}, {84, "Num /"}, {85, "Num *"}, {86, "Num -"}, {87, "Num +"}, {88, "Num Enter"}, {98, "Num 0"}, {99, "Num ."}, {100, "<"}, {101, "Menu"},
        {224, "Ctrl"}, {225, "Shift"}, {226, "Alt"}, {227, "Super"}, {228, "R Ctrl"}, {229, "R Shift"}, {230, "AltGr"}, {231, "R Super"}};
    for (auto& k : N) if (k.c == c) return k.n;
    return strf("Key %d", c);
}

// ---- file: one "name value" pair per line, so an older or newer game simply skips what it does not know ----
namespace {
std::string path() { return user_dir() + "settings.txt"; }
bool is_key(int c) { return c == 0 || (c > 3 && c < 512) || (c > KEY_MOUSE && c < KEY_MOUSE + 16); }                  // a keyboard key, a mouse button or a turn of the wheel; 0 = none
bool is_button(int c) { const int q = c >= PAD_LONG ? c - PAD_LONG : c; return c == 0 || (q >= CODE_PAD && q < CODE_PAD_LS); }        // a button of the controller that can carry an action, short or long
void own(std::unordered_map<std::string, int>& m, const char* id, int code, int usual) { if (code != usual) m[id] = code; else m.erase(id); }      // only what differs from the usual keys is kept
std::string second_name(std::string_view id) { return id == "crouch" || id == "reload" || id == "frag" ? std::string(id) + "2" : std::string(); }      // what the second key of these three was called up to 1.5, when it was an action of its own
template <class F> void fields(Settings& s, F&& f) {        // one list for reading and writing; the two numbers are the allowed range
    f("width", s.gfx.width, 640, 7680); f("height", s.gfx.height, 480, 4320); f("fullscreen", s.gfx.fullscreen, 0, 1); f("vsync", s.gfx.vsync, 0, 1); f("fps_cap", s.gfx.fps_cap, 0, 1000); f("render_scale", s.gfx.render_scale, .5f, 1.f); f("ray_tracing", s.gfx.rt, 0, 2);
    f("shadows", s.gfx.shadows, 0, 3); f("volumetrics", s.gfx.volumetrics, 0, 3); f("textures", s.gfx.textures, 0, 3); f("effects", s.gfx.effects, 0, 3); f("motion_blur", s.gfx.motion_blur, 0, 1); f("film_grain", s.gfx.film_grain, 0, 1); f("brightness", s.gfx.brightness, .5f, 2.f); f("fov", s.gfx.fov_deg, 60.f, 110.f);
    f("sensitivity", s.sens, .05f, 10.f); f("aim_sensitivity", s.ads_sens, .1f, 3.f); f("invert_y", s.invert_y, 0, 1); f("hold_aim", s.hold_ads, 0, 1); f("hold_crouch", s.hold_crouch, 0, 1); f("volume_master", s.master, 0.f, 1.f); f("volume_music", s.music, 0.f, 1.f); f("volume_effects", s.sfx, 0.f, 1.f);
    f("subtitles", s.subtitles, 0, 1); f("show_hints", s.show_hints, 0, 2); f("show_fps", s.show_fps, 0, 1); f("hud_scale", s.hud_scale, .75f, 1.3f); f("hud_look", s.hud_style, 0, HUD_STYLES - 1); f("auto_light", s.auto_light, 0, 1); f("crosshair", s.crosshair, 0, 3); f("preset", s.preset, 0, 4); f("best_wave", s.best_wave, 0, 9999); f("start_wave", s.start_wave, 1, 9999);
    static constexpr const char* USED[] = {"used_light", "used_knife", "used_grenade", "used_shield", "used_heal", "used_help", "used_aim", "used_sprint", "used_ladder", "used_lean"}; static_assert(std::size(USED) == (size_t)KeyHint::COUNT); for (int i = 0; i < (int)KeyHint::COUNT; i++) f(USED[i], s.used[i], 0, HINT_ENOUGH);
    f("hud_info", s.hud_info, 0, 1); f("map_range", s.map_range, 0, 2); f("aim_twice", s.aim_twice, 0, 1); f("hold_sprint", s.hold_sprint, 0, 1); f("pad", s.pad, 0, 1); f("pad_speed", s.pad_sens, .1f, 4.f); f("pad_speed_up", s.pad_sens_up, .1f, 4.f); f("pad_speed_aim", s.pad_ads, .1f, 3.f); f("pad_dead", s.pad_dead, 0.f, .5f); f("pad_rumble", s.pad_rumble, 0.f, 1.f); f("pad_invert", s.pad_invert, 0, 1); f("pad_swap", s.pad_swap, 0, 1); f("pad_help", s.pad_help, 0, 2); f("pad_run", s.pad_run, 0, 1);
    f("radio", s.radio, 0, 1); f("radio_open", s.radio_open, 0, 1); f("down_time", s.down_pick, 0, 240); f("two_kills", s.two_kills, 0, 1); f("drone_time", s.helper[0].minutes, 0, 15); f("drone_tough", s.helper[0].tough, 0, 3); f("drone_power", s.helper[0].power, 0, 3); f("dog_time", s.helper[1].minutes, 0, 15); f("dog_tough", s.helper[1].tough, 0, 3); f("dog_power", s.helper[1].power, 0, 3); f("drone_aim", s.helper[0].aim, 0, 3); f("dog_aim", s.helper[1].aim, 0, 3); f("sentry_tough", s.helper[2].tough, 0, 3); f("sentry_aim", s.helper[2].aim, 0, 3); f("sentry_power", s.helper[2].power, 0, 3); f("most_turrets", s.caps.n[0], 1, CAP_MOST[0]); f("most_drones", s.caps.n[1], 1, CAP_MOST[1]); f("most_dogs", s.caps.n[2], 1, CAP_MOST[2]); f("most_grenades", s.caps.n[3], 1, CAP_MOST[3]); f("most_smokes", s.caps.n[4], 1, CAP_MOST[4]); f("most_claymores", s.caps.n[5], 1, CAP_MOST[5]); f("radio_volume", s.radio_volume, 0.f, 1.5f); f("mic_gain", s.mic_gain, .25f, 4.f);
}
}
// The file holds the passwords of rooms, so nobody else on this PC may read it: a new, empty file is closed to others first and only then filled, and takes the place of the old one when it is complete.
static bool write_private(const std::string& path, const std::string& text) {
    namespace fs = std::filesystem; const std::string tmp = path + ".tmp"; std::error_code ec; fs::remove(tmp, ec); { std::ofstream f(tmp, std::ios::binary); if (!f) return false; }
    fs::permissions(tmp, fs::perms::owner_read | fs::perms::owner_write, ec); if (ec) { fs::remove(tmp, ec); return false; }
    std::ofstream f(tmp, std::ios::binary | std::ios::app); f.write(text.data(), (std::streamsize)text.size()); f.close(); const bool ok = !f.fail(); if (ok) fs::rename(tmp, path, ec); if (!ok || ec) { std::error_code gone; fs::remove(tmp, gone); return false; } return true;
}
std::string clean_name(std::string_view raw) {              // what fits Player::name: 23 bytes, whole characters, no control codes, no blank ends
    std::string o; for (size_t i = 0; i < raw.size();) { u8 c = (u8)raw[i]; size_t n = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4; if (i + n > raw.size() || o.size() + n > 23) break; if (c >= 32 && c != 127) o.append(raw.substr(i, n)); i += n; }
    while (!o.empty() && o.back() == ' ') o.pop_back();
    size_t a = o.find_first_not_of(' '); return a == std::string::npos ? std::string("Player") : o.substr(a);
}
void settings_preset(GfxSettings& g, int preset) {
    static constexpr struct { f32 scale; RtMode rt; u8 shadows, volumetrics, textures, effects; } P[4] = {{.67f, RtMode::Off, 0, 0, 1, 0}, {.85f, RtMode::Medium, 1, 1, 2, 1}, {1.f, RtMode::Medium, 2, 2, 2, 2}, {1.f, RtMode::High, 3, 3, 3, 3}};
    if (preset < 0 || preset > 3) return;
    auto& p = P[preset]; g.render_scale = p.scale; g.rt = p.rt; g.shadows = p.shadows; g.volumetrics = p.volumetrics; g.textures = p.textures; g.effects = p.effects;
}
static bool map_word(std::string_view v) { return !v.empty() && v.size() <= 24 && std::all_of(v.begin(), v.end(), [](char c) { return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_'; }); }        // the id of a map
int best_on(const Settings& s, std::string_view map) { if (map.empty() || map == "store") return s.best_wave; const auto it = s.best.find(std::string(map)); return it == s.best.end() ? 0 : it->second; }
bool best_reached(Settings& s, std::string_view map, int wave) { if (wave <= best_on(s, map) || (map != "store" && !map_word(map))) return false; if (map == "store") s.best_wave = wave; else s.best[std::string(map)] = wave; return true; }
int best_anywhere(const Settings& s) { int n = s.best_wave; for (auto& [id, k] : s.best) n = std::max(n, k); return n; }
void settings_load(Settings& s) {
    settings_preset(s.gfx, s.preset); std::vector<u8> file; if (!file_read(path(), file)) return;
    s.news = "1.0";                                         // a file without this line is from a version that had no news
    bool from21 = false;                                    // since 2.1 a file has the line start_wave. In an older one the numbers of the helpers that nobody had touched become the new usual ones
    std::string_view t((const char*)file.data(), file.size());
    while (!t.empty()) {
        size_t e = t.find('\n'); std::string_view l = t.substr(0, e); t = e == std::string_view::npos ? std::string_view{} : t.substr(e + 1); if (!l.empty() && l.back() == '\r') l.remove_suffix(1);
        size_t sp = l.find(' '); if (sp == std::string_view::npos) continue; std::string_view k = l.substr(0, sp), v = l.substr(sp + 1);
        if (k == "name") { s.player_name = clean_name(v); continue; } if (k == "mic") { s.mic = std::string(v.substr(0, 200)); continue; } if (k == "news") { s.news = std::string(v.substr(0, 20)); continue; } if (k == "map") { if (map_word(v)) s.map = std::string(v); continue; }
        if (k.size() == 9 && k.starts_with("pad_back")) { const int i = k[8] - '1'; if (i >= 0 && i < 4) { if (v == "none") s.pad_back[(size_t)i].clear(); else if (const KeyAction* a = action_of(v); a && !(a->pad >= CODE_PAD_LS && a->pad < CODE_PAD_END)) s.pad_back[(size_t)i] = a->id; } continue; }
        if (rooms_load(s, k, v)) continue; from21 |= k == "start_wave";
        f32 num = 0; if (auto r = std::from_chars(v.data(), v.data() + v.size(), num); r.ec != std::errc() || !std::isfinite(num)) continue;
        const int code = (int)clampf(num, -1, 9999); const bool key1 = k.starts_with("key."), key2 = k.starts_with("key2."); if (key1 || key2 || k.starts_with("pad.")) { const std::string_view id = k.substr(key2 ? 5 : 4);
            for (auto& a : ACTIONS) { if (id == a.id) { if (!key1 && !key2) { if (is_button(code) && !(a.pad >= CODE_PAD_LS && a.pad < CODE_PAD_END)) own(s.pads, a.id, code, a.pad); } else if (is_key(code)) own(key2 ? s.keys2 : s.keys, a.id, code, key2 ? a.key2 : a.key); } else if (key1 && is_key(code) && id == second_name(a.id)) own(s.keys2, a.id, code, a.key2); } continue; }
        fields(s, [&](const char* n, auto& x, auto lo, auto hi) { if (k == n) { f32 q = clampf(num, (f32)lo, (f32)hi); using T = std::decay_t<decltype(x)>; if constexpr (std::is_same_v<T, f32>) x = q; else if constexpr (std::is_same_v<T, bool>) x = q > .5f; else x = (T)(int)(q + .5f); } });
    }
    if (!from21) for (int i = 0; i < 3; i++) { const HelperRule was{}; HelperRule& h = s.helper[i]; const HelperRule& now = HELPER_USUAL[i]; if (h.tough == was.tough) h.tough = now.tough; if (h.power == was.power) h.power = now.power; if (h.aim == was.aim) h.aim = now.aim; }
    // An action that is new in this version may come with a key that he has already given to another one. His choice stays: the new one gets the first key that is free, a second key or a button of the controller it does without.
    auto taken = [&](int key, const KeyAction& by, bool second) { for (auto& a : ACTIONS) if ((&a != &by || second) && key1_for(s, a.id) == key) return true; else if ((&a != &by || !second) && key2_for(s, a.id) == key) return true; return false; };
    for (auto& a : ACTIONS) if (a.key2 && !s.keys2.count(a.id) && taken(a.key2, a, true)) s.keys2[a.id] = 0;
    for (auto& a : ACTIONS) if (a.key && !s.keys.count(a.id) && taken(a.key, a, false)) for (const int k : {35, 36, 37, 38, 39, 17, 16, 24, 13, 14, 15, 18, 12, 19, 47, 48, 51, 52, 54, 55}) if (!taken(k, a, false)) { s.keys[a.id] = k; break; }
    for (auto& a : ACTIONS) if (a.pad && !s.pads.count(a.id)) for (auto& b : ACTIONS) if (&a != &b && s.pads.count(b.id) && pad_for(s, b.id) == pad_for(s, a.id)) { s.pads[a.id] = 0; break; }
}
void settings_save(const Settings& c) {
    Settings s = c; std::string o = "name " + clean_name(s.player_name) + "\nnews " + (!s.news.empty() ? s.news : !ui_env().version.empty() ? ui_env().version : std::string(NEWS_VERSION)) + "\n"; if (std::string m = s.mic.substr(0, 200); !m.empty()) { for (char& x : m) if ((u8)x < 32) x = ' '; o += "mic " + m + "\n"; }
    fields(s, [&](const char* n, auto& x, auto, auto) { using T = std::decay_t<decltype(x)>; if constexpr (std::is_same_v<T, f32>) o += strf("%s %.4g\n", n, (f64)x); else o += strf("%s %d\n", n, (int)x); });
    for (auto& a : ACTIONS) {                               // the second keys of crouch, reload and grenade have the names they had before 1.6: an older game still finds them
        int one = key1_for(s, a.id), two = key2_for(s, a.id); if (!one && two) std::swap(one, two);      // up to 1.5 there was only the first key: it must not be the empty one
        const std::string old = second_name(a.id); if (one != a.key) o += strf("key.%s %d\n", a.id, one); if (const int k = two; k != a.key2) o += old.empty() ? strf("key2.%s %d\n", a.id, k) : strf("key.%s %d\n", old.c_str(), k);
        if (auto it = s.pads.find(a.id); it != s.pads.end() && it->second != a.pad) o += strf("pad.%s %d\n", a.id, it->second); }
    for (int i = 0; i < 4; i++) o += strf("pad_back%d %s\n", i + 1, s.pad_back[(size_t)i].empty() ? "none" : s.pad_back[(size_t)i].c_str());
    if (map_word(s.map)) o += "map " + s.map + "\n"; for (auto& [id, n] : s.best) if (map_word(id) && n > 0) o += "best." + id + strf(" %d\n", n);
    rooms_save(s, o); if (!write_private(path(), o)) LOGW("could not save the settings to %s", path().c_str());
}
} // namespace bf
