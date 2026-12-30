// Black Friday - the program itself: command line, states (title, menus, lobby, match), and the one frame function that real play, scripts,
// pictures and benchmarks all share. If something works in a script it works for a player.
#include "client/harness.h"
#include "client/names.h"
#include "game/replication.h"
#include "session/session.h"
#include "session/map_pack.h"
#include "session/update.h"
#include "voice/voice.h"
#include "ui/news.h"
#include "ui/words.h"
#include <SDL3/SDL_scancode.h>
#include <cstdlib>
#include <filesystem>
#include <malloc.h>
#include <unistd.h>
using namespace bf;
namespace bf { extern const char fallback_viewmodel[] __attribute__((weak)), fallback_characters[] __attribute__((weak)), fallback_fx[] __attribute__((weak)), fallback_soundscape[] __attribute__((weak)); }
namespace {
constexpr const char* VERSION = "2.1";
constexpr const char* USAGE = R"(Black Friday

  blackfriday [options]

Play
  --windowed               start in a window instead of full screen
  --size 1920x1080         window or picture size
  --monitor 0              which screen
  --name Sam               your name for this run
  --host ["Sam's store"]   open a room at once; without a name the one you opened last
  --join "Sam's store"     join a friend's room at once
  --password mop-bucket-27 the password of that room
  --public                 the room is open to everybody, there is no password
  --demo                   the game plays by itself, for watching and for measuring
  --set key=value          change a setting for this run (preset, rt, fov, sens ...), may be repeated
  --log file               also write the log to a file
  --version, --help

Development (never opens a window, plays no sound)
  --headless               needed for everything below
  --map store              which map: store or test
  --shot out.png           take a picture; a folder name together with several markers
  --marker hero            camera spot of the map: one name, a,b,c or all
  --cam x,y,z,yaw,pitch[,fov]   free camera, degrees
  --time 3                 seconds of play before the picture
  --script file.txt        scripted play, see tests/scripts/README.md. Uses the graphics card only when it takes pictures; - reads from the keyboard or a pipe
  --bench 20               seconds of fighting, prints milliseconds per pass
  --bake store             ray-traced lighting (--samples n, --bounces n, --preview)
  --validation             check the graphics calls
  --seed 1                 same game every time
  --net key=value          a network for tests, may be repeated: broker=host:port,host:port stun=host:port port=27500 delay=40 (ms, one way) jitter=5 (ms) loss=3 (percent) relay=off
                           internet=off (or on). Without these a run without a window stays inside the home network. tools/two.sh plays with several copies on one PC
  --data dir, --pak file   where the game files are
)";
struct Options {
    bool rejoin = false, put_back = false; std::vector<std::string> again;                     // hidden, for updates (src/session/update.h): --rejoin goes back to the room of before, --put-back is what play.sh says to the old version when the new one does not start. again: the command line for the restart
    bool headless = false, validation = false, host = false, open_to_all = false, windowed = false, demo = false, preview = false; std::string map = "store", shot, marker, script, room, join, password, name, data, pak, log, bake; std::vector<std::pair<std::string, std::string>> sets; NetConfig net;
    int width = 0, height = 0, monitor = 0, samples = 0, bounces = 0, internet = -1;   // internet: -1 = nothing said
    f32 time = 0, bench = 0; std::vector<f32> cam; u64 seed = 0;
};
struct App {                                                // blind: rules only, no graphics card, nothing is shown (scripts without pictures)
    Options opt; Settings cfg; GfxSettings live; InputFrame in; Session ses; MapData map; Controls ctl; Bot bot; Scene scene; View view; Sim stage; std::string stage_name; Diary diary;
    PadFeel feel; vec2 shake; bool had_pad = false; HudState* hud = nullptr; MenuState* menu = nullptr; ShopState* shop = nullptr; std::vector<SimEvent> events; std::array<u32, 128> counts{}; std::array<bool, 128> watch{};
    u32 show_cut = 0; int frames = 0; f64 first_at = 0; bool restart = false; bool quit = false, playing = false, god = false, freeze = false, cut = true, hud_on = true, outlines = false, fixed_cam = false, saw_end = false, saw_win = false, loaded = false, blind = false, card_hung = false; vec2 stick; std::string clip;
    vec3 cam_pos; quat cam_rot; f32 cam_fov = 0; f64 clock = 0; f32 fade = 1, hurt = 0, flash = 0, drops = 0, focus = 5, exposure = 1, rain = -1, unseen = 0; f32 sim_ms = 0, scene_ms = 0; f64 fps_t = 0; int fps_n = 0;
    SessionMode was = SessionMode::None; bool here = false, god_all = false, listing = false, find_rooms = false; f64 real_at = 0, owed = 0, news_at = 0, pause_asked = 0; std::string news;      // news: what the HUD says about the others. was: the session's mode in the last frame. here: our player has arrived in a joined game. listing: the list of open rooms is being kept up to date; find_rooms: a script wants it. real_at, owed: clock of scripts with other players
    std::vector<std::string> quiet; std::string names[SIM_PLAYERS], talk_said; f64 talk_at = 0; bool talk_ready = false;            // the walkie-talkie: whom I have muted in this room, by name, so that leaving and coming back does not help; who sat where in the last frame; what was wrong with the microphone, and when I read that; its thread runs
};

// ---- settings by name (--set, script "set") ----
bool parse_flag(const std::string& v, bool& out) { if (v == "1" || v == "on" || v == "true" || v == "yes") out = true; else if (v == "0" || v == "off" || v == "false" || v == "no") out = false; else return false; return true; }
bool parse_f32(const std::string& v, f32& out) { char* e = nullptr; f32 x = std::strtof(v.c_str(), &e); if (v.empty() || *e || x != x) return false; out = x; return true; }
int word_index(const std::string& v, std::initializer_list<const char*> words) { int i = 0; for (auto w : words) { if (v == w) return i; i++; } f32 n; return parse_f32(v, n) && n >= 0 && n < (f32)words.size() ? (int)n : -1; }
void apply_video(App& a) {
    a.live = a.cfg.gfx; gfx_apply_settings(a.cfg.gfx);
}
bool set_value(App& a, const std::string& key, const std::string& v, std::string& why) {
    GfxSettings& g = a.cfg.gfx; Settings& c = a.cfg; bool ok = true, video = true; f32 n = 0; auto num = [&](f32 lo, f32 hi, auto& out) { ok = parse_f32(v, n) && n >= lo && n <= hi; if (ok) out = (std::remove_reference_t<decltype(out)>)n; }; auto flag = [&](bool& out) { ok = parse_flag(v, out); };
    if (key == "preset") { int i = word_index(v, {"low", "medium", "high", "ultra"}); ok = i >= 0; if (ok) { settings_preset(g, i); c.preset = (u8)i; } }
    else if (key == "rt") { int i = word_index(v, {"off", "medium", "high"}); ok = i >= 0; if (ok) g.rt = (RtMode)i; }
    else if (key == "scale") num(.5f, 1, g.render_scale); else if (key == "shadows") num(0, 3, g.shadows); else if (key == "volumetrics") num(0, 3, g.volumetrics); else if (key == "textures") num(0, 3, g.textures); else if (key == "effects") num(0, 3, g.effects);
    else if (key == "motion_blur") flag(g.motion_blur); else if (key == "grain") flag(g.film_grain); else if (key == "vsync") flag(g.vsync); else if (key == "brightness") num(.3f, 3, g.brightness); else if (key == "fov") num(60, 110, g.fov_deg); else if (key == "fps_cap") num(0, 1000, g.fps_cap);
    else {
        video = false; if (key == "sens") num(.05f, 10, c.sens); else if (key == "ads_sens") num(.05f, 3, c.ads_sens); else if (key == "invert_y") flag(c.invert_y); else if (key == "hold_ads") flag(c.hold_ads); else if (key == "hold_crouch") flag(c.hold_crouch); else if (key == "auto_light") flag(c.auto_light); else if (key == "hud_style") { int i = v == "full" ? HUD_FULL : v == "calm" ? 0 : word_index(v, {"corners", "line", "gun", "crosshair", "tags", "corner", "everything"}); ok = i >= 0; if (ok) c.hud_style = (u8)i; } else if (key == "hud_scale") num(.6f, 1.6f, c.hud_scale);
        else if (key == "hints") { const int i = v == "on" ? 1 : word_index(v, {"off", "help", "always"}); ok = i >= 0; if (ok) c.show_hints = (u8)i; } else if (key == "show_fps") flag(c.show_fps); else if (key == "subtitles") flag(c.subtitles); else if (key == "crosshair") num(0, 8, c.crosshair); else if (key == "master") num(0, 1, c.master); else if (key == "music") num(0, 1, c.music); else if (key == "sfx") num(0, 1, c.sfx); else if (key == "name") session_rename(a.ses, c.player_name = v);
        else if (key == "aim_twice") flag(c.aim_twice); else if (key == "hold_sprint") flag(c.hold_sprint); else if (key == "map_range") num(0, 2, c.map_range); else if (key == "two_kills") flag(c.two_kills); else if (key == "start_wave") num(1, 9999, c.start_wave); else if (key == "best_wave") num(0, 9999, c.best_wave); else if (key == "down_time") num(0, 240, c.down_pick); else if (key == "drone_time") num(0, 15, c.helper[0].minutes); else if (key == "drone_tough") num(0, 3, c.helper[0].tough); else if (key == "drone_power") num(0, 3, c.helper[0].power); else if (key == "dog_time") num(0, 15, c.helper[1].minutes); else if (key == "dog_tough") num(0, 3, c.helper[1].tough); else if (key == "dog_power") num(0, 3, c.helper[1].power); else if (key == "drone_aim") num(0, 3, c.helper[0].aim); else if (key == "dog_aim") num(0, 3, c.helper[1].aim); else if (key == "sentry_tough") num(0, 3, c.helper[2].tough); else if (key == "sentry_aim") num(0, 3, c.helper[2].aim); else if (key == "sentry_power") num(0, 3, c.helper[2].power); else if (key == "most_turrets") num(1, CAP_MOST[0], c.caps.n[0]); else if (key == "most_drones") num(1, CAP_MOST[1], c.caps.n[1]); else if (key == "most_dogs") num(1, CAP_MOST[2], c.caps.n[2]); else if (key == "most_grenades") num(1, CAP_MOST[3], c.caps.n[3]); else if (key == "most_smokes") num(1, CAP_MOST[4], c.caps.n[4]); else if (key == "most_claymores") num(1, CAP_MOST[5], c.caps.n[5]); else if (key == "hud_info") num(0, 1, c.hud_info); else if (key == "pad") flag(c.pad); else if (key == "pad_sens") num(.1f, 4, c.pad_sens); else if (key == "pad_sens_up") num(.1f, 4, c.pad_sens_up); else if (key == "pad_ads") num(.1f, 3, c.pad_ads); else if (key == "pad_dead") num(0, .5f, c.pad_dead); else if (key == "pad_rumble") num(0, 1, c.pad_rumble); else if (key == "pad_invert") flag(c.pad_invert); else if (key == "pad_swap") flag(c.pad_swap); else if (key == "pad_layout") { int i = 0; num(0, (int)pad_layouts().size() - 1, i); if (ok) pad_layout_set(c, i); } else if (key == "pad_help") { const int i = word_index(v, {"off", "light", "strong"}); ok = i >= 0; if (ok) c.pad_help = (u8)i; }
        else if (key == "radio") flag(c.radio); else if (key == "radio_open") flag(c.radio_open); else if (key == "radio_volume") num(0, 1.5f, c.radio_volume); else if (key == "mic_gain") num(.25f, 4, c.mic_gain); else if (key == "mic") c.mic = v;
        else if (key == "news") { if (!a.opt.headless) { why = "for scripts only"; return false; } c.news = v; ui_env().version = NEWS_VERSION; }      // the main menu as it looks after an update from that version
        else if (key == "pretend") { if (!a.opt.headless) { why = "a made-up microphone is for scripts only"; return false; } voice_ears(false); voice_start(voice_pretend(v), net_voice); a.talk_ready = true; }          // never a real one: scripts have no way to it
        else if (key == "radio_test") flag(ui_env().radio.test); else if (key == "radio_mics") flag(ui_env().radio.ask_mics); else if (key == "mute" || key == "unmute") { int i = 0; num(0, SIM_PLAYERS - 1, i); if (ok) { u8& m = ui_env().radio.muted; m = (u8)(key == "mute" ? m | 1 << i : m & ~(1 << i)); } }
        else if (key == "hud") flag(a.hud_on); else if (key == "outlines") flag(a.outlines); else if (key == "exposure") num(.05f, 20, a.exposure); else if (key == "rain") num(-1, 1, a.rain);
        else { why = "there is no setting '" + key + "'"; return false; }
    }
    if (!ok) { why = "'" + v + "' does not fit " + key; return false; }
    if (video && a.loaded) apply_video(a);
    return true;
}
void apply_sound(const Settings& c) { audio_master(c.master); audio_bus_gain(Bus::Music, c.music); for (Bus b : {Bus::Sfx, Bus::Weapons, Bus::Voice, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, c.sfx); }

// ---- match and menu states ----
void set_stage(App& a, const char* name) { if (a.stage_name == name) return; a.stage_name = name; a.stage = Sim{}; a.stage.map = &a.map; if (a.blind) return;
    fx_reset(); characters_reset(); world_stage(name, a.stage); a.cut = true; }
void fresh_presentation(App& a) {
    camera_reset(); shop_close(a.shop); if (!a.blind) { viewmodel_reset(); characters_reset(); fx_reset(); world_reset(a.map); sound_reset(); hud_destroy(a.hud); a.hud = hud_create(); }
    a.counts.fill(0); a.hurt = a.flash = a.drops = 0; a.cut = true; a.fade = 1; a.saw_end = a.saw_win = false; a.ctl = Controls{}; a.scene.past.clear();
}
void enter_match(App& a) {                                  // the rules are running: show them
    a.stage_name.clear(); if (!a.blind) world_stage("", a.stage);
    fresh_presentation(a); a.playing = true; controls_look_at(a.ctl, a.ses.sim.players[a.ses.me]); a.bot.yaw = a.ctl.yaw; a.bot.pitch = a.ctl.pitch; menu_open(a.menu, Screen::None); sound_menu(false);
    LOGI("match started: %s, %d player(s)", a.map.name.c_str(), player_count(a.ses.sim)); plat_crash_note("state", "match");
}
void to_menu(App& a, Screen s) {
    session_leave(a.ses); a.was = SessionMode::None; a.here = false; a.playing = false; a.fixed_cam = false; fresh_presentation(a); a.stage_name = "-"; set_stage(a, "title"); menu_open(a.menu, s); sound_menu(true); plat_crash_note("state", "menu");
}
u32 match_number() { const u32 n = (rep_layout() ^ fnv1a(VERSION)) * 16777619u; return n ? n : 1; }       // two copies play together only when their messages and their VERSION are the same: the rules differ from version to version even when rep_layout() does not. 0 would mean "do not compare"
NetConfig net_config(const App& a) {                        // tests never talk to the internet by accident: a run without a window needs stand-in servers for that, or --net internet=on. In a window --net internet=off keeps the game in the home network
    NetConfig n = a.opt.net; n.player_name = a.cfg.player_name; n.build = match_number(); n.version = VERSION; n.takes = update_takes(); const bool stand_ins = !n.override_broker.empty() || !n.override_stun.empty(); if (a.opt.internet == 0 || (a.opt.headless && a.opt.internet < 0 && !stand_ins)) n.allow_internet = false; return n;
}
NetRoom option_room(const App& a) {                         // what --host opens: the room of the command line, else the last one, else a new one
    NetRoom r = a.opt.room.empty() ? a.cfg.room : NetRoom{a.opt.room, a.opt.password, a.opt.open_to_all}; if (r.name.empty()) r.name = a.cfg.player_name + "'s store"; if (!a.opt.password.empty()) r.password = a.opt.password; r.open_to_all |= a.opt.open_to_all; if (r.password.empty() && !r.open_to_all) r.password = net_password_make(); return r;
}
f64 ram_mb() {                                              // what the program holds in main memory, without the pages of files that the system could take back at any time
    FILE* f = std::fopen("/proc/self/status", "r"); if (!f) return -1; char t[256]; f64 mb = -1; while (mb < 0 && std::fgets(t, sizeof t, f)) if (!std::strncmp(t, "RssAnon:", 8)) mb = std::atof(t + 8) / 1024; std::fclose(f); return mb;
}
bool load_map(App& a, const std::string& name, bool go_on = false); void loading_frame(App& a, f32 done, const char* what); bool change_map(App& a, const MapCard& card);
void show_maps() { auto& all = ui_env().maps; all.clear(); for (const MapCard& c : cards()) all.push_back({c.id, c.name, c.line, c.picture, c.number, map_here(c), c.mode == MapMode::Climb}); }
const MapCard* card_by_id(std::string_view id) { for (const MapCard& c : cards()) if (c.id == id) return &c; return nullptr; }
bool pick_map(App& a, const std::string& id) {             // the player has chosen it on the page of the maps, before a game begins. Empty: the one that is loaded
    if (id.empty() || a.map.name == id) return !a.map.name.empty();
    const MapCard* c = card_by_id(id); if (c && map_here(*c) && change_map(a, *c)) return true;
    if (a.map.name.empty()) load_map(a, "store");
    menu_open(a.menu, Screen::Main); ui_env().error = !c || !map_here(*c) ? std::string("This map is not on this computer.") : "The files of " + c->name + " are damaged."; return false;
}
void start_match(App& a) { if (a.ses.mode != SessionMode::Client) a.ses.sim.first_wave = start_chosen(a.cfg, a.map.name); session_start_match(a.ses); }      // with the wave this player has chosen
bool start_solo(App& a, u64 seed) { if (!session_solo(a.ses, a.map, a.cfg.player_name, seed)) return false; start_match(a); enter_match(a); return true; }
void apply_settings(App& a) {
    const GfxSettings &g = a.cfg.gfx, &o = a.live; bool window = g.width != o.width || g.height != o.height || g.fullscreen != o.fullscreen;
    if (!a.opt.headless) { if (window) plat_set_window(g.width, g.height, g.fullscreen, a.opt.monitor); settings_save(a.cfg); }
    apply_video(a); apply_sound(a.cfg); session_rename(a.ses, a.cfg.player_name);
}
// Two different versions: when the host has the newer one and can hand it on, the question comes instead of a message (empty). Otherwise: which one is newer, and what to do about it.
std::string why_over(const App& a, const std::string& why) { const NetOther o = net_other(); if (update_can(o)) { update_look(net_config(a), o); return {}; } std::string t = version_text(o, VERSION, update_gives()); return t.empty() ? why : t; }
void menu_action(App& a, const MenuResult& r) {
    if (r.save && !a.opt.headless) settings_save(a.cfg);
    auto online = [&](bool ok) { a.here = false; a.was = a.ses.mode; /* it can be over again before the next frame, and the reason must not get lost */ ui_env().no_retry = false; ui_env().error = ok ? std::string{} : why_over(a, a.ses.error); return ok; };       // while a joined game is on the way the Join screen stays and shows how it goes; follow_session() does the rest
    switch (r.act) {
        case MenuAct::None: break;
        case MenuAct::Retry: if (a.ses.mode == SessionMode::Host) { start_match(a); break; } start_solo(a, a.opt.seed); break;                      // alone in his own room: the room stays open
        case MenuAct::Solo: if (pick_map(a, r.map)) start_solo(a, a.opt.seed); break;
        case MenuAct::SetMap: if (const MapCard* c = card_by_id(r.map); c && map_here(*c)) change_map(a, *c); break;
        case MenuAct::HostRoom: if (pick_map(a, r.map) && online(session_host(a.ses, a.map, net_config(a), r.room, a.opt.seed))) menu_open(a.menu, Screen::Lobby); break;
        case MenuAct::JoinRoom: online(session_join(a.ses, a.map, net_config(a), r.room)); break;
        case MenuAct::JoinListed: online(session_join(a.ses, a.map, net_config(a), r.id, r.text)); break;
        case MenuAct::JoinAddress: online(session_join_address(a.ses, a.map, net_config(a), r.text, r.room.password)); break;
        case MenuAct::KickPlayer: session_kick(a.ses, r.player); break;
        case MenuAct::StartMatch: start_match(a); break;
        case MenuAct::Resume: if (menu_screen(a.menu) == Screen::Victory) { Request q; q.kind = Request::Ready; q.arg = 1; session_request(a.ses, q); } menu_open(a.menu, Screen::None); break;
        case MenuAct::Leave: if (const Screen at = menu_screen(a.menu); at == Screen::Join || at == Screen::Host) { session_leave(a.ses); a.was = SessionMode::None; break; }        // Cancel while we are still on the way
            if (a.playing && menu_screen(a.menu) == Screen::Victory && !a.ses.sim.wave.over) { Request q; q.kind = Request::Ready; q.arg = 2; session_request(a.ses, q); menu_open(a.menu, Screen::None); } else to_menu(a, Screen::Main); break;
        case MenuAct::Quit: a.quit = true; break;
        case MenuAct::Apply: apply_settings(a); break;
        case MenuAct::CopyRoom: if (!a.opt.headless) plat_set_clipboard(r.text); break;
        case MenuAct::PasteRoom: if (!a.opt.headless) a.clip = plat_clipboard(); break;
        case MenuAct::UpdateYes: if (map_frame().step != MapStep::None) map_yes(); else update_yes(); break;
        case MenuAct::UpdateNo: if (map_frame().step == MapStep::None) { update_no(); break; }
            map_no(); if (a.ses.mode == SessionMode::Client) { session_leave(a.ses); a.was = SessionMode::None; a.here = false; } ui_env().error.clear(); break;                       // no map, no game: the place in the room is free again
    }
}
// The game has just become a newer one and has started again: back to the room it came from.
bool go_back(App& a) {
    const Rejoin back = update_rejoin(); if (!back.yes) return false;
    menu_open(a.menu, Screen::Join); a.fade = 0; if (!back.trouble.empty()) { ui_env().error = back.trouble; ui_env().no_retry = true; return true; }
    MenuResult r; r.act = back.at.empty() ? MenuAct::JoinRoom : MenuAct::JoinAddress; r.room = back.room; r.text = back.at; menu_action(a, r); return true;
}
const char* screen_name(Screen s) { static const char* N[] = {"title", "main", "join", "lobby", "settings", "loading", "pause", "gameover", "victory", "none", "weeklyad", "host", "maps", "start"}; return N[(int)s]; }

// ---- one event, shown everywhere ----
void present(App& a, const SimEvent& e) {
    const Sim& s = a.ses.sim; int me = a.ses.me; if ((size_t)e.type < a.counts.size()) a.counts[(size_t)e.type]++;
    if (a.watch[(size_t)e.type & 127]) LOGI("  event %s a %d b %d c %u f %.2f at %.2f %.2f %.2f dir %.2f %.2f %.2f, tick %u", std::string(enum_name<Ev>(e.type)).c_str(), e.a, e.b, e.c, e.f, e.pos.x, e.pos.y, e.pos.z, e.dir.x, e.dir.y, e.dir.z, s.tick);
    if (!a.blind) { camera_event(e, s, me); viewmodel_event(e, s, me); characters_event(e, s); fx_event(e, s, a.view); world_event(e, s); sound_event(e, s, a.view); hud_event(a.hud, e, s, me); shop_event(a.shop, e, me); }
    if (e.type == Ev::PlayerSpawn && e.a == me) { controls_look_at(a.ctl, s.players[me]); a.ctl.crouch_on = a.ctl.aim_on = false; a.bot.yaw = a.ctl.yaw; a.bot.pitch = a.ctl.pitch; a.cut = true; }
    if (a.in.pad.on && a.in.pad.last) pad_feel(a.feel, e, s, me); if (e.type == Ev::PlayerHurt && e.a == me) a.hurt = std::min(1.f, a.hurt + .12f + e.f / 55.f);
    if (e.type == Ev::Explosion) { f32 d = dist(e.pos, a.view.eye); a.flash = std::max(a.flash, .55f * sat(1.f - d / (std::max(1.f, e.f) * 1.6f))); }
}

// ---- playing with others ----
// A hosted or joined game that has begun or ended since the last frame: the right screen, and the reason in plain words.
void follow_session(App& a) {
    const SessionMode was = std::exchange(a.was, a.ses.mode); UiEnv& env = ui_env(); std::string n = session_news(a.ses); if (n.empty()) n = update_giving(); if (n != a.news && !update_counts(a.news, n)) { a.news = std::move(n); a.news_at = a.clock; }
    if (a.ses.mode == SessionMode::Client && !a.here && session_here(a.ses)) { a.here = true; rooms_remember(a.cfg, net_room()); if (!a.opt.headless) settings_save(a.cfg); env.error.clear(); if (!a.ses.in_match) menu_open(a.menu, Screen::Lobby); }        // we are in
    if (a.ses.mode == SessionMode::Host && player_count(a.ses.sim) > 1 && rooms_visited(a.cfg, env.room) && !a.opt.headless) settings_save(a.cfg);        // a friend finds this room again by its name, so it stays
    if (a.ses.mode != SessionMode::None || (was != SessionMode::Host && was != SessionMode::Client)) return;
    const std::string why = why_over(a, a.ses.error); const bool final = a.ses.no_retry; const Screen next = was == SessionMode::Client ? Screen::Join : Screen::Main; a.here = false;                    // a guest gets the Join screen with "Join again"
    if (a.playing) to_menu(a, next); else if (menu_screen(a.menu) != next) menu_open(a.menu, next); env.error = why; env.no_retry = final;
}
// What the menus and the HUD show about the network.
void follow_network(App& a) {
    UiEnv& env = ui_env(); env.map = a.map.name.empty() ? nullptr : &a.map; const bool host = a.ses.mode == SessionMode::Host, guest = a.ses.mode == SessionMode::Client; if (host || guest) a.find_rooms = false; const bool list = a.find_rooms || menu_screen(a.menu) == Screen::Join;
    env.room = net_room(); env.taken = net_room_taken(); env.status = session_status(a.ses); env.giving = update_giving(); env.busy = guest && !a.here; if (list || a.listing) net_rooms_watch(list, net_config(a)); a.listing = list; if (list) { env.rooms = net_rooms(); env.rooms_text = net_rooms_text(); }
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const NetPeerInfo n = host ? net_peer(i) : guest && i == a.ses.me ? net_peer(0) : NetPeerInfo{}; env.ping_ms[i] = n.connected && n.rtt_ms > 0 ? n.rtt_ms : -1.f; env.coming[i] = session_coming(a.ses, i);
        env.path[i] = n.path == NetPath::Direct ? "Direct" : n.path == NetPath::Relay ? "Relay" : n.path == NetPath::Lan || n.path == NetPath::Local ? "Same network" : nullptr;
    }
}
// The map changes and the others stay: the host has picked another one in the lobby, or we have joined somebody who plays another one.
bool change_map(App& a, const MapCard& card) {
    const bool guest = a.ses.mode == SessionMode::Client, alone = a.ses.mode != SessionMode::Host && !guest; ui_env().opening = card.id; theme_use(card.id); if (a.playing) { a.playing = false; a.fixed_cam = false; fresh_presentation(a); } sound_menu(true);
    if (!a.opt.headless) { menu_open(a.menu, Screen::Loading); loading_frame(a, .3f, card.name.c_str()); if (a.quit) return false; } a.here = false; const bool ok = load_map(a, card.id, !alone); a.stage_name = "-"; set_stage(a, "title"); a.fade = 1; a.real_at = 0; a.owed = 0; ui_env().opening.clear(); theme_use(a.map.name);
    if (ok) menu_open(a.menu, guest ? Screen::Join : alone ? Screen::Main : Screen::Lobby);      // a guest: follow_session() opens the lobby as soon as the first state is here
    return ok;
}
// A guest whose room plays another map than the one that is loaded. When it is here it is loaded; otherwise the host gives it (session/map_pack.h), and the guest keeps his place in the room meanwhile.
void outside(App& a) {                                      // where he waits: the Join screen. The session goes on
    if (a.playing) { a.playing = false; a.fixed_cam = false; fresh_presentation(a); } a.here = false; a.stage_name = "-"; set_stage(a, "title"); sound_menu(true); if (menu_screen(a.menu) != Screen::Join) menu_open(a.menu, Screen::Join);
}
void follow_map(App& a) {
    const MapView& v = map_frame(); const bool guest = a.ses.mode == SessionMode::Client; const int wants = guest ? a.ses.wants_map : -1;
    if (v.step != MapStep::None && guest && wants != v.number) { LOGI("the host has gone on to another map"); map_no(); }
    if (v.step == MapStep::Ready) {
        const NetOther from = map_from(); map_no(); show_maps();
        if (!guest) { MenuResult r; r.act = from.at.empty() ? MenuAct::JoinRoom : MenuAct::JoinAddress; r.room = from.room; r.text = from.at; return menu_action(a, r); }        // the line of the player broke meanwhile: once more
    }
    if (wants < 0 || v.step != MapStep::None) return;
    const MapCard* card = card_by_number(wants); const NetOther from = net_here(); std::string why;
    if (!card) why = "This room plays a map that this version of the game does not know.";
    else if (map_here(*card)) { if (change_map(a, *card)) return; why = "The files of " + card->name + " are damaged."; }
    else if (!card->pack_bytes) why = "This room plays " + card->name + ". Your copy of the game does not have this map. Get the whole game once more.";
    else if (!from.room.open_to_all && from.room.password.empty()) why = "This room plays " + card->name + ". You do not have this map yet. Join with the name and the password of the room to get it.";
    else { outside(a); return map_look(net_config(a), from, *card); }
    session_leave(a.ses); a.was = SessionMode::None; a.here = false; if (a.map.name.empty()) load_map(a, "store"); to_menu(a, Screen::Join); ui_env().error = why; ui_env().no_retry = true;
}
// A newer version of the game: handing ours on while we have a room, and getting one from a host (src/session/update.h).
void follow_update(App& a) {
    update_offer(a.ses.mode == SessionMode::Host && !ui_env().room.name.empty()); const UpdateView& v = update_frame(); const MapView& m = map_frame(); UiUpdate& u = ui_env().update; u.on = v.step != UpdateStep::None || m.step != MapStep::None; if (!u.on) return;
    UpdateText t = v.step != UpdateStep::None ? update_text(v) : map_text(m); u = {true, std::move(t.title), std::move(t.text), std::move(t.line), t.bar, t.busy, t.warn, t.yes, t.no};
    if (v.step == UpdateStep::Ready && v.since > 1.2 && !a.opt.headless) a.restart = a.quit = true;                       // long enough to be read. run_window() does the rest
}
// The walkie-talkie (src/voice/voice.h): key, settings and room go there, what comes back is shown by the interface.
void follow_radio(App& a, f32 dt) {
    UiEnv& env = ui_env(); UiRadio& r = env.radio; const Settings& c = a.cfg; const Screen screen = menu_screen(a.menu); VoiceWant w; w.on = c.radio; w.me = a.ses.me; w.room = a.ses.mode == SessionMode::Host || (a.ses.mode == SessionMode::Client && a.here);
    if (!w.room) { a.quiet.clear(); r.muted = 0; }
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = a.ses.sim.players[i]; const bool there = w.room && i != w.me && p.active; const std::string name = there ? p.name : ""; w.others = w.others || there; const u8 bit = (u8)(1 << i); auto known = std::find(a.quiet.begin(), a.quiet.end(), name);
        if (name != a.names[i]) { a.names[i] = name; voice_forget(i); r.muted = (u8)(there && known != a.quiet.end() ? r.muted | bit : r.muted & ~bit); }            // somebody else sits here now
        else if (there && !!(r.muted & bit) != (known != a.quiet.end())) { if (r.muted & bit) a.quiet.push_back(name); else a.quiet.erase(known); }
    }
    if (screen != Screen::Settings) r.test = r.ask_mics = false;
    if (!(env.typing && screen != Screen::None)) { w.key = controls_held(a.ctl, a.in, c, "radio"); w.hit = controls_hit(a.ctl, a.in, c, "radio"); } w.hold = a.in.pad.on && a.in.pad.last && ((pad_for(c, "radio") & PAD_LONG) || screen != Screen::None);                                   // while somebody writes a name, B is a letter
    w.always = c.radio_open; w.test = r.test; w.list = r.ask_mics && r.mics.empty(); w.muted = r.muted; w.volume = c.radio_volume; w.gain = c.mic_gain; w.mic = c.mic; w.ears = audio_stats().loud;
    if (a.opt.headless && !a.talk_ready) { if (!w.room) return; voice_ears(false); voice_start(voice_pretend("none"), net_voice); a.talk_ready = true; }
    const VoiceNow v = voice_frame(w, dt); r.here = w.on && w.room && w.others; r.mine = v.mine; r.open = v.open; r.talking = v.talking; const bool news = !r.trouble; r.trouble = v.trouble; for (int i = 0; i < SIM_PLAYERS; i++) r.level[i] = v.level[i];
    if (r.trouble && (w.hit || news)) {                      // the HUD says once what is wrong with the microphone. Whoever presses the key again later wants to know it again
        if (a.talk_said == r.trouble && a.clock - a.talk_at > 3 && a.playing) { const std::string_view t = r.trouble; hud_say(a.hud, t.ends_with('.') ? t.substr(0, t.size() - 1) : t); } a.talk_said = r.trouble; a.talk_at = a.clock;
    }
    if (r.ask_mics) r.mics = voice_mics(); else r.mics.clear();
}
struct RealMic final : MicSource {                          // the only way from a real microphone into the game, and only run_window() makes one: scripts and tests cannot reach a device. When it may be opened: voice_frame()
    bool open(const std::string& name, std::string& why) override { return plat_mic_open(name, why); }
    int read(f32* mono, int most) override { return plat_mic_read(mono, most); }
    void close() override { plat_mic_close(); }
    std::vector<std::string> names() override { return plat_mics(); }
};

// The controller: whether he uses it, and what the interface shows about it. The switch in the settings is all there is to it, on this frame already.
void follow_pad(App& a, bool hands, f32 dt) {
    PadState& p = a.in.pad; p.on = a.cfg.pad; UiEnv& e = ui_env(); e.pad_found = p.found; e.pad = p.found && p.on && p.last; e.pad_kind = p.kind; e.pad_name = p.name; e.pad_left = p.left; e.pad_right = p.right; e.pad_lt = p.lt; e.pad_rt = p.rt; e.pad_battery = p.battery; e.pad_backs = p.backs;
    e.pad_down = 0; for (int i = 0; i < CODE_PAD_END - CODE_PAD; i++) if (a.in.held(CODE_PAD + i)) e.pad_down |= 1ull << i;
    if (std::exchange(a.had_pad, p.found) && !p.found && p.on && a.playing && menu_screen(a.menu) == Screen::None) hud_say(a.hud, "Controller lost. Keyboard and mouse work.");      // in the menus they say it themselves
    controls_begin(a.ctl, a.in, a.cfg, a.ses.sim, a.ses.me, hands, dt); if (a.opt.headless) return;
    plat_pad(p.on); plat_show_mouse(hands || !e.pad);
}

// ---- the frame ----
void app_frame(App& a, f32 dt, bool draw) {
    plat_alive("a frame");
    f64 t0 = time_now(); Sim& s = a.ses.sim; Settings& cfg = a.cfg; UiEnv& env = ui_env();
    if (a.ses.in_match && !a.playing) enter_match(a);       // the host pressed start
    const bool net = a.ses.mode == SessionMode::Host || a.ses.mode == SessionMode::Client; int me = a.ses.me; Player& p = s.players[me]; Screen screen = menu_screen(a.menu); bool shop = shop_is_open(a.shop);
    bool pad_menu = a.cfg.pad && a.in.hit(CODE_PAD + 6); bool pressed_escape = a.in.hit(SDL_SCANCODE_ESCAPE) || pad_menu, hands = a.playing && screen == Screen::None && !shop;
    if (hands && (pressed_escape || (!a.opt.headless && !a.in.focused && (a.ses.mode == SessionMode::Solo || (s.guests_pause && !s.wave.over))))) {      /* whoever switches to another window is not shot meanwhile; not in a public room, there it would stop strangers */ menu_open(a.menu, Screen::Pause); screen = Screen::Pause; hands = false; pressed_escape = pad_menu = false; a.feel = PadFeel{.sent = a.feel.sent}; std::erase(a.in.pressed, (int)SDL_SCANCODE_ESCAPE); std::erase(a.in.pressed, CODE_PAD + 6); }
    follow_pad(a, hands, dt);
    const bool menu_up = a.playing && (screen == Screen::Pause || screen == Screen::Settings || screen == Screen::WeeklyAd), still = net && a.playing && a.ses.in_match && s.still(); if (still) hands = false;
    if (net && a.playing && a.ses.in_match && !s.wave.over) if (const bool want = menu_up && (me == 0 || s.guests_pause); want != (bool)(s.paused >> me & 1) && t0 - a.pause_asked > .4) { Request r; r.kind = Request::Pause; r.arg = want; session_request(a.ses, r); a.pause_asked = t0; }      // whoever opens the menu stops the game for everybody; asked again as long as it has not worked
    if (a.ses.mode != SessionMode::Client) { s.down_pick = cfg.down_pick; s.two_kills = cfg.two_kills; for (int i = 0; i < 3; i++) s.helper[i] = cfg.helper[i]; s.caps = cfg.caps; s.guests_pause = a.ses.mode == SessionMode::Solo || !cfg.room.open_to_all; }
    bool paused = (a.freeze && !net) || (menu_up && a.ses.mode == SessionMode::Solo) || still; f32 world_dt = paused ? 0.f : dt; a.clock += world_dt;

    // 1. what the player wants
    PlayerCmd cmd; cmd.yaw = a.ctl.yaw; cmd.pitch = a.ctl.pitch; if (a.ctl.crouch_on) cmd.down |= BTN_CROUCH;
    if (hands && a.bot.mode != Bot::Off) { if (!paused) { cmd = bot_think(a.bot, s, me, dt); a.ctl.yaw = cmd.yaw; a.ctl.pitch = cmd.pitch; } for (const Request& r : std::exchange(a.bot.wants, {})) session_request(a.ses, r); }
    else if (hands) {
        cmd = controls_read(a.ctl, a.in, cfg, p, dt, &s, me); if (length2(vec3{a.stick.x, a.stick.y, 0}) > 0) { cmd.move_x = a.stick.x; cmd.move_y = a.stick.y; }
        if (p.stance == Stance::Dead) { if (cmd.pressed & BTN_FIRE) camera_spectate(1); if (cmd.pressed & BTN_ADS) camera_spectate(-1); }
        if (cmd.pressed & BTN_USE && p.can_fight()) { int t = sim_use_target(s, me); ShopKind kind; if (t >= 0 && t < (int)s.interacts.size() && interact_shop(s.interacts[t], kind) && s.interacts[t].available) shop_open(a.shop, kind, t); }
    } else a.ctl.score = a.ctl.hints = false;
    if (hands && !paused && cfg.auto_light) controls_auto_light(a.ctl, s, p, cmd, dt);
    if (hands && controls_hit(a.ctl, a.in, cfg, "info")) { if (cfg.hud_style >= HUD_FULL) hud_say(a.hud, "This display always shows everything. Others: Settings, Display."); else { cfg.hud_info = !cfg.hud_info; hud_say(a.hud, cfg.hud_info ? "The display shows everything" : "The display shows only what you need"); if (!a.opt.headless) settings_save(cfg); } }
    if (hands) if (const int step = (int)controls_hit(a.in, cfg, "mouse_faster") - (int)controls_hit(a.in, cfg, "mouse_slower")) { cfg.sens = mouse_speed(cfg.sens, step); hud_say(a.hud, strf("Mouse speed %.2f", (f64)cfg.sens)); if (!a.opt.headless) settings_save(cfg); }
    if (shop && !p.can_fight()) shop_close(a.shop);

    // 2. rules, then everything that reacts to what happened
    if (a.god && a.playing && a.ses.mode != SessionMode::Client) for (Player& q : s.players) if (q.active && (&q == &p || (a.god_all && q.can_fight()))) { q.health = PLAYER_HP; q.spawn_protect = std::max(q.spawn_protect, .5f); }
    a.events.clear(); if (a.ses.mode != SessionMode::None && (!paused || net)) session_frame(a.ses, cmd, dt, a.events);
    follow_session(a); follow_map(a); follow_network(a); follow_update(a); follow_radio(a, dt); if (a.ses.in_match && (!a.playing || (a.saw_end && !s.wave.over))) enter_match(a);                 // the host has pressed Start or Play again
    if (a.playing) for (const SimEvent& e : a.events) present(a, e);
    if (a.ses.in_match && a.ses.mode != SessionMode::Client) if (const std::string t = a.diary.after(s, a.events); !t.empty()) LOGI("%s", t.c_str());
    if (a.ses.me != me) return app_frame(a, 0, draw);       // a joined game has told us our place, or it is over: once more through the right eyes
    if (a.playing && a.rain >= 0) s.rain = a.rain;
    if (a.playing && !a.fixed_cam) {                        // the big moments open their own screen once
        if (s.wave.phase == Phase::Fight && s.wave.number > 1 && best_reached(a.cfg, a.map.name, s.wave.number) && !a.opt.headless) settings_save(a.cfg);      // at once, not only when the match is over: whoever leaves through the menu has got there all the same
        if (s.wave.over && !a.saw_end) { a.saw_end = true; best_reached(a.cfg, a.map.name, s.wave.number); if (!a.opt.headless) settings_save(a.cfg); shop_close(a.shop); menu_open(a.menu, s.wave.phase == Phase::Defeat ? Screen::GameOver : Screen::Victory); }
        else if (s.wave.phase == Phase::Victory && !a.saw_win) { a.saw_win = true; best_reached(a.cfg, a.map.name, s.wave.number); shop_close(a.shop); menu_open(a.menu, Screen::Victory); }
        else if (s.wave.phase == Phase::Prep && a.saw_win) { a.saw_win = false; if (menu_screen(a.menu) == Screen::Victory) menu_open(a.menu, Screen::None); }
    }
    if (!a.first_at) a.first_at = t0;
    if (++a.frames > 90 && t0 - a.first_at > 2) update_shown();                                                              // everything has worked for a moment: a new version may stay
    a.shake = pad_feel_frame(a.feel, cfg, a.in.pad.on && a.in.pad.found, dt);
    a.sim_ms = (f32)((time_now() - t0) * 1e3); if (a.blind) return;
    f64 t1 = time_now();

    // 3. eyes
    const UiStage show = a.playing ? UiStage{} : env.stage;                                 // the settings let a match play behind the HUD styles
    if (show.cut != a.show_cut) { a.show_cut = show.cut; viewmodel_reset(); characters_reset(); fx_reset(); a.cut = true; if (show.sim) world_stage("", a.stage); else if (!a.playing) { const std::string was = std::exchange(a.stage_name, "-"); set_stage(a, was == "loading" ? "loading" : "title"); } }
    for (const SimEvent& e : show.events) { viewmodel_event(e, *show.sim, 0); characters_event(e, *show.sim); fx_event(e, *show.sim, *show.view); }
    const Sim& shown = a.playing ? s : show.sim ? *show.sim : a.stage; View& v = a.view; v.me = me; v.alpha = a.playing ? a.ses.alpha : 1.f;
    if (a.playing) { if (hands && p.alive()) camera_aim(a.ctl.yaw, a.ctl.pitch); camera_update(s, v, world_dt); } else if (show.view) v = *show.view; else camera_menu(a.map, a.stage_name.empty() ? "title" : a.stage_name, v, dt);
    if (a.fixed_cam) { v.eye = a.cam_pos; v.rot = a.cam_rot; v.fov_y = a.cam_fov > .05f ? a.cam_fov : fov_y_from_deg(cfg.gfx.fov_deg); v.third_person = true; }
    fx_update(shown, v, world_dt); sound_update(a.playing ? s : a.stage, v, dt);

    // 4. picture
    Scene& out = a.scene; out.begin(a.clock, world_dt); out.ui.height = 1080; out.ui.width = 1080.f * (f32)a.in.width / (f32)std::max(1, a.in.height); out.ui.px = (f32)a.in.height / 1080.f;
    FrameInput& f = out.frame; f.camera_cut = std::exchange(a.cut, false); f.cam.pos = v.eye; f.cam.rot = v.rot; f.cam.fov_y = v.fov_y; f.cam.viewmodel_fov_y = lerpf(.93f, .72f, smooth01(p.ads));
    if (shown.map) { world_draw(shown, v, out); characters_draw(shown, v, out); if ((a.playing || show.sim) && !v.third_person) viewmodel_draw(shown, v, out); if (show.sim) env.gun_fov = f.cam.viewmodel_fov_y = 2 * std::atan(std::tan(f.cam.viewmodel_fov_y * .5f) * show.wide); fx_draw(v, out); }
    PostParams& post = f.post; post.exposure = a.exposure; post.fade_black = smooth01(a.fade); a.fade = std::max(0.f, a.fade - dt / .9f);
    if (a.playing && !a.fixed_cam) {
        a.hurt = std::max(0.f, a.hurt - dt * 1.5f); a.flash = std::max(0.f, a.flash - dt * 3.2f); bool wet = world_under_sky(shown, v.eye); a.drops = damp(a.drops, wet ? .55f * s.rain : 0.f, wet ? 1.2f : .5f, world_dt);
        f32 low = p.stance == Stance::Downed ? 1.f : p.alive() ? sat((40.f - p.health) / 40.f) : 0.f; post.damage = a.hurt; post.low_health = low; post.flash = a.flash; post.droplets = a.drops; post.desaturate = p.stance == Stance::Downed ? .45f : p.stance == Stance::Dead ? .6f : .35f * low;
        post.dof_viewmodel = .7f * smooth01(p.ads); if (p.ads > .05f) { RayHit h = s.world.ray(v.eye, rotate(v.rot, {0, 0, -1}), 60.f); a.focus = damp(a.focus, h.hit ? std::max(1.f, h.t) : 60.f, 9.f, dt); } post.dof_focus = a.focus; post.vignette = .30f + .12f * p.ads;
    }
    Screen now = menu_screen(a.menu); if (a.playing && now != Screen::None) { post.blur = now == Screen::Victory ? .35f : .7f; if (now == Screen::GameOver) post.desaturate = .6f; }

    // 5. interface on top
    if (a.outlines) out.outlines();
    if (a.playing && a.hud_on && !a.fixed_cam && now != Screen::GameOver) { if (a.clock - a.news_at < 1.5 || a.news.ends_with("...")) hud_say(a.hud, a.news); hud_keys(a.hud, a.ctl.score, a.ctl.hints, controls_held(a.ctl, a.in, cfg, "light")); hud_draw(a.hud, s, me, &v, cfg, world_dt, out.ui); if (s.wave.phase != Phase::Fight && hud_learned(a.hud, a.cfg) && !a.opt.headless) settings_save(a.cfg); }
    if (!hands && !a.opt.headless && (a.in.held(SDL_SCANCODE_LCTRL) || a.in.held(SDL_SCANCODE_RCTRL)) && a.in.hit(SDL_SCANCODE_V)) a.clip = plat_clipboard();
    if (const f32 k = std::exchange(env.pad_shake, 0.f); k > 0) { a.feel = {}; pad_feel_add(a.feel, k, k, .4f); }          // the page CONTROLLER lets him feel how strong it is
    UiInput ui = controls_ui(a.in, !hands, dt); if (pad_menu && (shop || now == Screen::Pause)) ui.back = true; if (!a.clip.empty()) { ui.text += a.clip; a.clip.clear(); } if (!pressed_escape && a.in.hit(SDL_SCANCODE_ESCAPE)) ui.back = false; if (!hands && pad_action(a.ctl.pad, "radio", false)) ui.up = ui.down_key = ui.left = ui.right = false;      /* while he talks with the d-pad nothing moves in the menu */
    if (shop_is_open(a.shop) && !hands) {
        Request r; if (shop_draw(a.shop, s, me, ui, dt, out.ui, r, &cfg)) session_request(a.ses, r);
        if (shop && controls_hit(a.in, cfg, "use") && shop_is_open(a.shop)) shop_close(a.shop);      // Esc and B belong to the counter itself: they may only lead one step back
    } else if (now != Screen::None) menu_action(a, menu_draw(a.menu, a.ses.mode == SessionMode::None ? nullptr : &a.ses.sim, me, cfg, ui, dt, out.ui));
    if (still && !menu_up && a.hud_on) pause_sign(s, me, out.ui);
    out.finish(); a.scene_ms = (f32)((time_now() - t1) * 1e3); if (draw && a.loaded) { if (!a.playing || s.wave.phase == Phase::Prep) gfx_sharpen(); gfx_render(f); }
    a.fps_n++; if (f64 w = time_now() - a.fps_t; w > .5) { env.fps = (f32)(a.fps_n / w); a.fps_n = 0; a.fps_t = time_now(); }
}

// ---- start-up ----
bool load_map(App& a, const std::string& name, bool go_on) {              // go_on: the game with the others stays open and continues on this map (session_map)
    if (a.map.name == name && !a.map.name.empty()) return !go_on || session_map(a.ses, a.map);
    MapCard card; if (name != "test" && !card_read(name, card)) { std::string all; for (const MapCard& c : cards()) all += c.id + ", "; LOGE("there is no map called '%s'. There are: %stest", name.c_str(), all.c_str()); return false; }
    plat_alive("loading the map"); f64 t = time_now(); if (!go_on) { session_leave(a.ses); a.was = SessionMode::None; } a.stage = Sim{}; a.stage_name.clear(); a.playing = false; MapData m; if (!(name == "test" ? map_make_test(m) : map_load(name.c_str(), m))) { LOGE("map '%s' is missing or damaged", name.c_str()); return false; }
    a.map = std::move(m); a.map.name = name; theme_use(name); if (!a.blind && !gfx_load_map(name == "test" ? "" : name.c_str(), [&](f32, const char*) { plat_alive("loading the map"); if (!a.opt.headless) { a.in.begin(); plat_poll(a.in); a.quit |= a.in.quit; } })) LOGW("the renderer has no picture of map '%s'", name.c_str());
    if (!a.blind) { world_reset(a.map); fx_reset(); characters_reset(); }
    plat_crash_note("map", name.c_str()); LOGI("map %s ready in %.2f s: %zu boxes, %zu markers", name.c_str(), time_now() - t, a.map.world.statics.size(), a.map.markers.size());
    malloc_trim(0);                                         // the last map and the files of this one leave gaps: back to the system with them
    if (go_on && !session_map(a.ses, a.map)) LOGI("the others have gone on to yet another map");                             // only now: whoever answers has to be able to play at once
    return true;
}
// One picture of the loading screen. Only used while a window is open.
void loading_frame(App& a, f32 done, const char* what) {
    a.in.begin(); plat_poll(a.in); if (a.in.quit) a.quit = true; if (a.in.resized) gfx_resize(a.in.width, a.in.height); if (a.in.minimized) return;
    menu_progress(a.menu, done, what); Scene& out = a.scene; out.begin(time_now(), 1 / 60.f); out.ui.height = 1080; out.ui.width = 1080.f * (f32)a.in.width / (f32)std::max(1, a.in.height); out.ui.px = (f32)a.in.height / 1080.f;
    if (!a.map.name.empty()) { set_stage(a, "loading"); camera_menu(a.map, "loading", a.view, 1 / 60.f); out.frame.cam = {a.view.eye, a.view.rot, a.view.fov_y}; world_draw(a.stage, a.view, out); characters_draw(a.stage, a.view, out); }
    menu_draw(a.menu, nullptr, 0, a.cfg, UiInput{}, 1 / 60.f, out.ui); out.finish(); gfx_render(out.frame);
}
bool start_engine(App& a) {
    plat_alive("starting the graphics card");
    const Options& o = a.opt; GfxInit g; g.headless = o.headless; g.validation = o.validation; g.settings = a.cfg.gfx; f64 t = time_now();
    if (!o.headless) {
        WindowConfig w; w.width = a.cfg.gfx.width; w.height = a.cfg.gfx.height; w.monitor = o.monitor; w.fullscreen = a.cfg.gfx.fullscreen;
        if (!plat_open(w)) { LOGE("could not open a window: %s", plat_error().c_str()); return false; }
        plat_poll(a.in); g.sdl_window = plat_window(); ui_env().modes = plat_window_sizes(o.monitor);
    } else { a.in.width = a.cfg.gfx.width; a.in.height = a.cfg.gfx.height; }
    g.width = a.in.width; g.height = a.in.height;
    if (a.blind) { a.menu = menu_create(); a.shop = shop_create(); return true; }
    if (!o.headless) g.busy = [&a] { a.in.begin(); plat_poll(a.in); };
    if (!gfx_init(g)) { LOGE("the graphics card could not be started"); if (!o.headless) plat_message_box("Black Friday", "The graphics card could not be started. The game needs an NVIDIA RTX or AMD RX 6000 card (or newer) with an up to date Vulkan driver. Details are in " + user_dir() + "log.txt"); return false; }
    GfxStats gs = gfx_stats(); LOGI("graphics card: %s", gs.gpu.c_str()); plat_crash_note("gpu", gs.gpu.c_str()); ui_env().gpu = gs.gpu; ui_env().rt_supported = gs.rt_supported; ui_env().version = VERSION;
    if (!gfx_load_assets([&](f32 done, const char*) { if (!o.headless) { a.in.begin(); plat_poll(a.in); gfx_first_picture(.35f + .2f * done); } }, o.map == "test" ? "store" : o.map.c_str())) { LOGE("the game files could not be loaded"); return false; }
    if (!ui_init()) LOGE("the fonts could not be loaded");
    if (a.card_hung) ui_env().error = "The graphics card stopped responding last time. If it happens again, choose a lower quality in the settings.";
    a.menu = menu_create(); a.shop = shop_create(); a.hud = hud_create(); a.loaded = true; apply_sound(a.cfg); LOGI("graphics ready after %.1f s", time_now() - t);
    for (const char* w : {fallback_viewmodel, fallback_characters, fallback_fx, fallback_soundscape}) if (w) LOGW("still a simple stand-in: %s", w);
    return true;
}
void stop_engine(App& a) { plat_alive("shutting down"); if (!a.restart) update_no(); maps_stop(); voice_stop(); plat_audio_close(); session_leave(a.ses); net_shutdown(); hud_destroy(a.hud); menu_destroy(a.menu); shop_destroy(a.shop); audio_shutdown(); if (!a.blind) gfx_shutdown(); if (!a.opt.headless) plat_close(); jobs_shutdown(); }

// ---- headless jobs ----
HarnessHost harness_host(App& a) {
    HarnessHost h; h.sim = &a.ses.sim; h.me = &a.ses.me; h.map = nullptr; h.settings = &a.cfg; h.controls = &a.ctl; h.input = &a.in; h.bot = &a.bot; h.stick = &a.stick; h.pictures = !a.blind; h.god = &a.god; h.god_all = &a.god_all; h.freeze = &a.freeze; h.event_counts = a.counts.data(); h.event_watch = a.watch.data();
    h.request = [&a](int pid, const Request& r) { if (a.ses.mode == SessionMode::Solo || (a.ses.mode == SessionMode::Host && pid != a.ses.me)) return sim_request(a.ses.sim, pid, r); session_request(a.ses, r); return true; }; h.screen = [&a] { return shop_is_open(a.shop) ? std::string("shop") : std::string(screen_name(menu_screen(a.menu))); };
    h.set = [&a](const std::string& k, const std::string& v, std::string& why) {
        if (k == "size") { int w = 0, hh = 0; if (std::sscanf(v.c_str(), "%dx%d", &w, &hh) != 2 || w < 64 || hh < 64 || w > 7680 || hh > 4320) { why = "size needs the form 1920x1080"; return false; } a.in.width = a.cfg.gfx.width = w; a.in.height = a.cfg.gfx.height = hh; if (a.loaded) { gfx_resize(w, hh); apply_video(a); } return true; }
        if (k == "map") {                                   // the page of the maps: alone it is loaded, in our own room everybody moves to it
            const MapCard* card = nullptr; for (const MapCard& c : cards()) if (c.id == v) card = &c; if (!card || !map_here(*card)) { why = "there is no map '" + v + "' here"; return false; }
            if (a.ses.mode == SessionMode::Client || (a.ses.in_match && !a.ses.sim.wave.over)) { why = "only the host changes the map, and only between two matches"; return false; } return change_map(a, *card); }
        return set_value(a, k, v, why); };
    h.frame = [&a](bool picture) { if (picture && a.unseen > .3f) a.cut = true; a.unseen = picture ? 0.f : a.unseen + TICK;          // after time that nobody saw, the eyes start fresh
        static const bool copies = std::getenv("BF_COPIES");                                                                       // tools/two.sh: other copies are at work, so the clock is real in the menus, too
        if (!copies && a.ses.mode != SessionMode::Host && a.ses.mode != SessionMode::Client) { a.real_at = 0; app_frame(a, TICK, picture); return 1; }
        const f64 from = a.real_at > 0 ? a.real_at : time_now() - TICK; if (const f64 left = from + TICK - time_now(); left > 0) sleep_seconds(left);       // with other players the clock is real: a frame that takes longer moves the match on by more
        const f64 now = time_now(), dt = std::min(now - from, .2); a.real_at = now; app_frame(a, (f32)dt, picture); a.owed += dt * 60; const int n = (int)a.owed; a.owed -= n; return n; };
    h.save = [](const std::string& f) { std::error_code e; std::filesystem::path p(f); if (p.has_parent_path()) std::filesystem::create_directories(p.parent_path(), e); return gfx_save_png(f.c_str()); };
    h.camera = [&a](const vec3* p, f32 yaw, f32 pitch, f32 fov) { a.fixed_cam = p != nullptr; a.cut = true; if (p) { a.cam_pos = *p; a.cam_rot = quat_yaw_pitch_roll(yaw * DEG, pitch * DEG, 0); a.cam_fov = fov * DEG; } };
    h.start = [&a] { start_match(a); if (a.ses.in_match && !a.playing) enter_match(a); };
    // Rooms: exactly what the buttons in the menu do.
    h.host = [&a](const NetRoom& r) { a.fade = 0; MenuResult q; q.act = MenuAct::HostRoom; q.room = r; menu_action(a, q); if (a.ses.mode != SessionMode::Host) LOGE("%s", a.ses.error.c_str()); return a.ses.mode == SessionMode::Host; };
    h.join = [&a](const NetRoom& r, const std::string& how) {
        MenuResult q; q.act = MenuAct::JoinRoom; q.room = r; if (how == "address") { q.act = MenuAct::JoinAddress; q.text = r.name; }
        if (how == "listed") { q.act = MenuAct::None; for (const NetRoomInfo& i : ui_env().rooms) if (q.act == MenuAct::None && same_word(i.name, r.name)) { q.act = MenuAct::JoinListed; q.id = i.id; q.text = r.password; } if (q.act == MenuAct::None) return false; }
        a.fade = 0; if (menu_screen(a.menu) != Screen::Join) menu_open(a.menu, Screen::Join); if (how == "listed") ui_env().error.clear(); menu_action(a, q); return a.ses.mode == SessionMode::Client || (how == "listed" && (!ui_env().error.empty() || net_other().yes)); };       // the second: a click on a room of another version answers at once, with a sentence or, since 2.1, with a question
    h.kick = [&a](int slot) { MenuResult q; q.act = MenuAct::KickPlayer; q.player = slot; menu_action(a, q); };
    h.leave = [&a] { to_menu(a, Screen::Main); a.fade = 0; ui_env().error.clear(); };
    h.update = [&a](const std::string& what, const std::string& next, std::string& why) {                                      // the buttons of the card, the restart that run_window() does by itself, and the way back after it
        if (what == "breaks") { if (next == VERSION) { LOGI("version %s ends here, before anybody has seen its title screen", VERSION); std::fflush(nullptr); std::_Exit(3); } return true; }
        if (what == "yes") menu_action(a, {.act = MenuAct::UpdateYes}); else if (what == "no") menu_action(a, {.act = MenuAct::UpdateNo}); else if (what == "back") { if (!a.opt.rejoin || !go_back(a)) { why = "there is no way back written down"; return false; } }
        else if (what == "restart") { if (update_frame().step != UpdateStep::Ready) { why = "no new version lies ready"; return false; } a.restart = true; a.opt.again.push_back("--script"); a.opt.again.push_back(next); } else { why = "update yes, no, restart <script>, back or breaks <version>"; return false; }
        return true; };
    h.value = [&a](const std::string& n, f64& num, std::string& word) {
        const NetPeerInfo p = net_peer(a.ses.mode == SessionMode::Client ? 0 : 1); const UiEnv& e = ui_env(); static const char* STATES[] = {"idle", "starting", "hosting", "finding", "punching", "connected", "failed"}; static const char* PATHS[] = {"none", "local", "lan", "direct", "relay"};
        if (n == "net_state") word = STATES[(int)net_state()]; else if (n == "room") word = net_room().name; else if (n == "password") word = net_room().password; else if (n == "status") word = session_status(a.ses); else if (n == "news") word = session_news(a.ses); else if (n == "error") word = e.error; else if (n == "path") word = PATHS[(int)p.path];
        else if (n == "here") num = session_here(a.ses); else if (n == "no_retry") num = e.no_retry; else if (n == "taken") num = net_room_taken(); else if (n == "rooms") { a.find_rooms = true; num = (f64)e.rooms.size(); } else if (n == "ping") num = p.connected ? p.rtt_ms : -1; else if (n == "loss") num = p.loss * 100; else if (n == "silent") num = p.silent_s;
        else if (n == "talk_here") num = e.radio.here; else if (n == "talk_mine") num = e.radio.mine; else if (n == "talk_open") num = e.radio.open; else if (n == "talk_who") num = e.radio.talking; else if (n == "talk_muted") num = e.radio.muted; else if (n == "talk_trouble") word = e.radio.trouble ? e.radio.trouble : "none"; else if (n == "talk_mics") num = (f64)e.radio.mics.size(); else if (n == "mic_open") num = voice_mic_open(); else if (n == "mic_opened") num = voice_mic_opened(); else if (n == "talk_sent") num = voice_sent_bytes(); else if (n == "talk_packets") num = voice_sent_packets();
        else if (const size_t at = n.rfind('_'); n.starts_with("heard_") && at + 2 == n.size() && n[at + 1] >= '0' && n[at + 1] < '0' + SIM_PLAYERS) {                       // heard_pitch_2: what our ears get of player 2
            const int i = n[at + 1] - '0'; const VoiceFacts f = voice_facts(i); const std::string what = at > 6 ? n.substr(6, at - 6) : "";
            if (what.empty()) num = f.seconds; else if (what == "now") num = e.radio.talking >> i & 1; else if (what == "level") num = e.radio.level[i]; else if (what == "pitch") num = f.pitch; else if (what == "delay") num = f.delay_ms; else if (what == "loud") num = f.loud_db; else if (what == "sentences") num = f.sentences; else if (what == "packets") num = f.packets; else if (what == "lost") num = f.lost; else if (what == "mended") num = f.mended; else if (what == "late") num = f.late; else if (what == "wait") num = f.wait_ms; else return false;
        }
        else if (n == "version") word = VERSION; else if (n == "giving") word = update_giving(); else if (n.starts_with("update")) {
            static const char* STEPS[] = {"none", "look", "offer", "get", "check", "ready", "failed"}; const UpdateView& u = update_frame();
            if (n == "update") word = STEPS[(int)u.step]; else if (n == "update_got") num = (f64)u.got; else if (n == "update_bytes") num = (f64)u.bytes; else if (n == "update_here") num = (f64)u.here; else if (n == "update_title") word = e.update.title; else if (n == "update_text") word = e.update.text; else if (n == "update_line") word = e.update.line; else if (n == "update_quiet") num = u.quiet; else return false;
        }
        else if (n == "pad") num = a.cfg.pad; else if (n == "pad_found") num = a.in.pad.found; else if (n == "pad_used") num = a.in.pad.on && a.in.pad.last; else if (n == "rumble") num = std::max(a.shake.x, a.shake.y);
        else if (n == "map") word = a.map.name; else if (n == "map_step") { static const char* STEPS[] = {"none", "look", "offer", "get", "check", "ready", "failed"}; word = STEPS[(int)map_frame().step]; } else if (n == "map_got") num = (f64)map_frame().got; else if (n == "map_quiet") num = map_frame().quiet; else if (n == "map_wait") num = map_frame().wait; else if (n == "coming") { word.clear(); for (const std::string& t : e.coming) if (!t.empty()) word += (word.empty() ? "" : ", ") + t; if (word.empty()) word = "none"; } else if (n == "map_bytes") num = (f64)map_frame().bytes; else if (n == "ram_mb") num = ram_mb(); else if (n == "heap_mb") { const auto m = mallinfo2(); num = f64(m.uordblks + m.hblkhd) / 1048576; } else if (n == "map_number") num = a.map.card.number; else if (n == "wants_map") num = a.ses.wants_map;
        else if (n == "mode") word = a.ses.mode == SessionMode::Solo ? "solo" : a.ses.mode == SessionMode::Host ? "host" : a.ses.mode == SessionMode::Client ? "guest" : "none"; else return false;
        return true; };
    h.guest = [&a] { return a.ses.mode == SessionMode::Client; }; h.find_rooms = [&a](bool on) { a.find_rooms = on; };
    h.menu = [&a](const std::string& name) {
        if (name == "boot") { to_menu(a, Screen::Loading); set_stage(a, "loading"); menu_progress(a.menu, -1, ""); a.fade = 0; return true; }      // what the photos of src/gfx/boot.cpp show
        for (int i = 0; i <= (int)Screen::Start; i++) if (name == screen_name((Screen)i)) { Screen s = (Screen)i; bool over_match = s == Screen::Pause || s == Screen::GameOver || s == Screen::Victory || s == Screen::None || s == Screen::Settings; if (!over_match) { to_menu(a, s); set_stage(a, s == Screen::Loading ? "loading" : "title"); if (s == Screen::Loading) menu_progress(a.menu, .62f, "Loading the store"); } else menu_open(a.menu, s); a.fade = 0; return true; }
        return false; };
    return h;
}
bool harness_load(App& a, HarnessHost& h, const std::string& map, u64 seed) {
    h.map = nullptr; if (!load_map(a, map)) return false;
    a.was = SessionMode::None; a.here = false; if (!session_solo(a.ses, a.map, a.cfg.player_name, seed)) { LOGE("%s", a.ses.error.c_str()); return false; }
    a.playing = false; a.bot = Bot{}; a.stick = {}; a.god = a.god_all = a.freeze = a.fixed_cam = a.find_rooms = false; a.in.release_all(); fresh_presentation(a); a.fade = 0; h.map = &a.map; menu_open(a.menu, Screen::None);
    if (a.opt.host) { const NetRoom r = option_room(a); if (!h.host(r)) return false; LOGI("%s", net_room_text(r).c_str()); }                              // --host and --join work for scripts as well: every load opens that room, or joins it and waits until we are in
    if (!a.opt.join.empty()) { if (!h.join({a.opt.join, a.opt.password, a.opt.password.empty()}, "")) return false; for (int i = 0; i < 3600 && a.ses.mode == SessionMode::Client && !a.here;) i += h.frame(false); if (!a.here) { LOGE("could not join: %s", a.ses.error.c_str()); return false; } }
    return true;
}
int run_text(App& a, const std::string& text, const std::string& name) {
    HarnessHost h = harness_host(a); h.load = [&a, &h](const std::string& m, u64 seed) { return harness_load(a, h, m, seed); }; f64 t = time_now(); HarnessResult r = harness_run(h, text, name);
    LOGI("%s: %d checks, %d failed, %d pictures, %.1f s of play in %.1f s", name.c_str(), r.checks, r.failed, r.pictures, r.frames / 60.f, time_now() - t); return r.failed || r.aborted ? 1 : 0;
}
int run_shot(App& a) {                                      // --shot is a short script, so pictures and scripts can never disagree
    const Options& o = a.opt; if (!load_map(a, o.map)) return 1;
    std::vector<std::string> names; if (o.marker == "all") { for (auto* m : a.map.find("camera")) names.push_back(m->name); } else for (size_t i = 0; i < o.marker.size();) { size_t e = std::min(o.marker.find(',', i), o.marker.size()); if (e > i) names.push_back(o.marker.substr(i, e - i)); i = e + 1; }
    std::string script = strf("load %s %llu\nstart\n", o.map.c_str(), (unsigned long long)(o.seed ? o.seed : 1)), wait = strf("wait %.3f\n", std::max(.02f, o.time)); bool folder = names.size() > 1 || !o.shot.ends_with(".png");
    auto one = [&](const std::string& n) { script += "shot \"" + (folder ? o.shot + "/" + n + ".png" : o.shot) + "\"\n"; };
    if (!o.cam.empty()) { script += "cam"; for (f32 v : o.cam) script += strf(" %.5f", v); script += "\n" + wait; one("cam"); }
    else if (names.empty()) { script += wait; one("player"); }
    bool waited = false; for (auto& n : names) { if (n == "title" || n == "loading") continue; script += "cam " + n + "\n" + (waited ? "wait 0.05\n" : wait); waited = true; one(n); }
    for (auto& n : names) if (n == "title" || n == "loading") { script += "menu " + n + "\nset hud off\n" + wait; one(n); }                  // these two spots belong to the menus
    return run_text(a, script, "shot");
}
int run_bench(App& a) {                                     // a scripted player fights wave 16 (20 enemies, up to 24 at once); every frame is drawn
    std::string setup = strf("load %s %llu\nstart\ngive assembly_required reddot grip\ngive express_lane\ngod\nwave 16\nbot fight\nwait 6\n", a.opt.map.c_str(), (unsigned long long)(a.opt.seed ? a.opt.seed : 1)); if (run_text(a, setup, "bench")) return 1;
    for (int i = 0; i < 90; i++) { a.in.begin(); app_frame(a, TICK, true); }
    BenchResult b; f64 t0 = time_now(); int n = (int)(a.opt.bench * 60.f), most = 0; for (int i = 0; i < n; i++) {
        Player& p = a.ses.sim.players[a.ses.me]; if (i % 240 == 0) for (auto& w : p.weapons) if (w.id != WeaponId::None) w.reserve = (u16)weapon_reserve_max(w);
        if (a.ses.sim.wave.phase == Phase::Prep) a.ses.sim.wave.timer = std::min(a.ses.sim.wave.timer, .5f);
        f64 f = time_now(); a.in.begin(); app_frame(a, TICK, true); b.add(gfx_stats(), (f32)((time_now() - f) * 1e3), a.sim_ms, a.scene_ms); int e = 0; for (auto& x : a.ses.sim.enemies) e += x.alive(); most = std::max(most, e);
    }
    b.seconds = time_now() - t0; const GfxSettings& g = a.cfg.gfx; std::printf("%s%dx%d, %s, up to %d enemies alive, wave %d at the end\n", b.report().c_str(), a.in.width, a.in.height, a.cfg.preset < 4 ? (const char*[]){"low", "medium", "high", "ultra"}[a.cfg.preset] : "custom", most, a.ses.sim.wave.number); (void)g; return 0;
}
int run_headless(App& a) {
    const Options& o = a.opt; std::string text; if (o.script == "-") { char b[4096]; for (size_t n; (n = std::fread(b, 1, sizeof b, stdin)) > 0;) text.append(b, n); } else if (!o.script.empty()) { std::vector<u8> d; if (!file_read(o.script, d)) { LOGE("cannot read %s", o.script.c_str()); return 1; } text.assign(d.begin(), d.end()); }
    a.blind = !text.empty() && o.shot.empty() && o.bake.empty() && o.bench <= 0 && !harness_needs_pictures(text); if (a.blind) LOGI("no pictures wanted: running without the graphics card");
    if (!start_engine(a)) return 1;
    net_voice_sink(voice_take);
    int r = 0; if (!o.bake.empty()) { if (!load_map(a, o.bake)) return 1; BakeSettings b; if (o.samples) b.samples = o.samples; if (o.bounces) b.bounces = o.bounces; b.preview = o.preview; f64 t = time_now(); r = gfx_bake_lighting(o.bake.c_str(), b) ? 0 : 1; LOGI("lighting for %s %s after %.0f s", o.bake.c_str(), r ? "failed" : "written", time_now() - t); }
    if (!r && !text.empty()) r = run_text(a, text, std::filesystem::path(o.script).filename().string());
    if (!r && !o.shot.empty()) r = run_shot(a);
    if (!r && o.bench > 0) r = run_bench(a);
    stop_engine(a); if (!r && a.restart) update_restart(a.opt.again);
    return r;
}

// ---- playing for real ----
int run_window(App& a) {
    if (!start_engine(a)) return 1;
    menu_open(a.menu, Screen::Loading); if (gfx_first_picture(.6f)) menu_progress(a.menu, .6f, "Opening the store", true); else loading_frame(a, .6f, "Opening the store");
    if (!load_map(a, a.opt.map)) { plat_message_box("Black Friday", "The store files are missing or damaged. Please unpack the game again."); stop_engine(a); return 1; }
    loading_frame(a, .9f, "Turning on the lights");
    audio_radio(voice_mix); net_voice_sink(voice_take); voice_start(std::make_unique<RealMic>(), net_voice);
    if (audio_init(false) && !plat_audio_open(audio_mix)) { LOGW("no sound: %s", plat_error().c_str()); voice_ears(false); }             // nobody pulls the sound now, but who talks is still to be seen
    to_menu(a, Screen::Title); a.in.begin();
    if (a.opt.demo) { a.bot.mode = Bot::Fight; if (!a.opt.host && a.opt.join.empty()) start_solo(a, a.opt.seed ? a.opt.seed : (u64)(time_now() * 1e6)); }
    if (a.opt.host) { MenuResult r; r.act = MenuAct::HostRoom; r.room = option_room(a); menu_action(a, r); } else if (!a.opt.join.empty()) { MenuResult r; r.act = MenuAct::JoinRoom; r.room = {a.opt.join, a.opt.password, a.opt.password.empty()}; menu_open(a.menu, Screen::Join); menu_action(a, r); }
    if (a.opt.rejoin) go_back(a);
    FramePacer pace; f64 last = time_now(); bool captured = false, typing = false; Smoothness smooth; SpeedNote part; int settle = 0;
    auto how_smooth = [&](int wave, int phase) {
        if (wave == part.wave && phase == part.phase) return;
        if (SpeedNote n = smooth.take(); n.seconds) { n.wave = part.wave; n.phase = part.phase; n.width = (u16)a.in.width; n.height = (u16)a.in.height; n.window = a.opt.windowed; n.card = gfx_stats().gpu; LOGI("%s", n.line().c_str()); session_speed(a.ses, n); }
        part.wave = (u16)wave; part.phase = (u16)phase;
    };
    while (!a.quit) {
        a.in.begin(); plat_poll(a.in); if (a.in.quit) break;
        if (a.in.resized && !a.in.minimized) { gfx_resize(a.in.width, a.in.height); a.cut = true; }
        bool hands = a.playing && menu_screen(a.menu) == Screen::None && !shop_is_open(a.shop); if (hands != captured) { captured = hands; plat_capture_mouse(hands); a.in.look = {}; } if (hands == typing) { typing = !hands; plat_text_input(typing); }
        const f64 now = time_now(), took = now - last; const f32 dt = (f32)clampf((f32)took, .0002f, .1f); last = now; app_frame(a, dt, !a.in.minimized); const f32 own = (f32)((time_now() - now) * 1e3);
        const WaveState& w = a.ses.sim.wave; how_smooth(a.playing ? w.number : 0, a.playing ? (int)w.phase : 99);
        settle = hands && a.in.focused && !a.in.minimized && !a.in.resized ? settle + 1 : 0; if (settle > 60) smooth.add((f32)(took * 1e3), own, gfx_stats());       // the first second after a menu or a new window does not count
        const int cap = a.cfg.gfx.fps_cap; const f64 screen = plat_refresh(), most = cap >= FPS_FREE ? 0 : cap > 0 ? cap : screen; pace.wait(a.in.minimized ? 20 : !a.in.focused ? 30 : a.playing ? most : most > 0 ? std::min(most, 120.) : 120);     // menus need no more than 120 pictures a second
    }
    how_smooth(0, 98); LOGI("goodbye"); stop_engine(a); if (a.restart) update_restart(a.opt.again);
    return 0;
}
bool net_option(Options& o, const std::string& s) {          // one --net key=value
    const size_t e = s.find('='); if (e == s.npos) return false;
    const std::string k = s.substr(0, e), v = s.substr(e + 1); NetConfig& n = o.net; f32 x = 0; auto num = [&](f32 lo, f32 hi) { return parse_f32(v, x) && x >= lo && x <= hi; };
    if (k == "broker") n.override_broker = v; else if (k == "stun") n.override_stun = v; else if (k == "port") { if (!num(1, 65535)) return false; n.port = (u16)x; } else if (k == "delay") { if (!num(0, 5000)) return false; n.sim_latency_ms = x; } else if (k == "jitter") { if (!num(0, 5000)) return false; n.sim_jitter_ms = x; }
    else if (k == "loss") { if (!num(0, 100)) return false; n.sim_loss = x / 100; } else if (k == "relay") return parse_flag(v, n.allow_relay); else if (k == "internet") { bool on = false; if (!parse_flag(v, on)) return false; o.internet = on; } else return false;
    return true;
}
bool parse(int argc, char** argv, Options& o) {
    auto bad = [&](const std::string& s) { std::fprintf(stderr, "%s\nTry --help.\n", s.c_str()); return false; };
    for (int i = 1; i < argc; i++) {
        const int first = i; std::string k = argv[i], v; bool has = false; if (size_t e = k.find('='); k.starts_with("--") && e != k.npos && !k.starts_with("--set")) { v = k.substr(e + 1); k = k.substr(0, e); has = true; }
        auto val = [&] { if (has) return true; if (i + 1 >= argc) return false; v = argv[++i]; return true; }; auto need = [&](std::string& out) { if (!val()) return false; out = v; return true; }; f32 n = 0; auto num = [&](f32 lo, f32 hi) { return val() && parse_f32(v, n) && n >= lo && n <= hi; };
        bool ok = true; if (k == "--headless") o.headless = true; else if (k == "--validation") o.validation = true; else if (k == "--windowed") o.windowed = true; else if (k == "--public") o.open_to_all = true; else if (k == "--demo") o.demo = true; else if (k == "--preview") o.preview = true;
        else if (k == "--host") { o.host = true; if (has || (i + 1 < argc && std::strncmp(argv[i + 1], "--", 2))) ok = need(o.room); } else if (k == "--password") ok = need(o.password); else if (k == "--net" || k.starts_with("--net=")) { if (k.size() > 5) v = k.substr(6); else ok = val(); ok = ok && net_option(o, v); }
        else if (k == "--map") ok = need(o.map); else if (k == "--shot") ok = need(o.shot); else if (k == "--marker") ok = need(o.marker); else if (k == "--script") ok = need(o.script); else if (k == "--join") ok = need(o.join); else if (k == "--name") ok = need(o.name); else if (k == "--data") ok = need(o.data); else if (k == "--pak") ok = need(o.pak); else if (k == "--log") ok = need(o.log); else if (k == "--bake") ok = need(o.bake);
        else if (k == "--time") { ok = num(0, 3600); o.time = n; } else if (k == "--bench") { ok = num(1, 3600); o.bench = n; } else if (k == "--samples") { ok = num(1, 65536); o.samples = (int)n; } else if (k == "--bounces") { ok = num(0, 32); o.bounces = (int)n; } else if (k == "--monitor") { ok = num(0, 16); o.monitor = (int)n; } else if (k == "--seed") { ok = val(); o.seed = std::strtoull(v.c_str(), nullptr, 0); }
        else if (k == "--size") ok = val() && std::sscanf(v.c_str(), "%dx%d", &o.width, &o.height) == 2 && o.width >= 64 && o.height >= 64 && o.width <= 7680 && o.height <= 4320;
        else if (k == "--cam") { ok = val(); for (size_t at = 0; ok && at <= v.size();) { size_t e = std::min(v.find(',', at), v.size()); f32 x; ok = parse_f32(v.substr(at, e - at), x); o.cam.push_back(x); at = e + 1; } ok = ok && (o.cam.size() == 5 || o.cam.size() == 6); }
        else if (k == "--set" || k.starts_with("--set=")) { if (k.size() > 5) v = k.substr(6); else ok = val(); size_t e = v.find('='); ok = ok && e != v.npos && e > 0; if (ok) o.sets.push_back({v.substr(0, e), v.substr(e + 1)}); }
        else if (k == "--help" || k == "-h") { std::fputs(USAGE, stdout); std::exit(0); } else if (k == "--check-files") std::exit(update_check_files(VERSION));            /* tools/package.sh: are all files here the ones on the signed list? */
        else if (k == "--shown") {                              /* tools/bfpack.py: what this version keeps hidden stays out of the package */
            for (int w = 1; w < (int)WeaponId::COUNT; w++) if (weapon_ready((WeaponId)w)) std::printf("has %s\n", WEAPONS[w].mesh);
            if (!machine_ready(EnemyType::Tank)) std::puts("hid veh_tank tank"); if (!machine_ready(EnemyType::Sentry)) std::puts("hid veh_sentry sentry\nhid eq_sentry -"); if (!weapon_ready(WeaponId::Clearance)) std::puts("hid eq_rocket -");
            if (!o.data.empty() && vfs_init(o.data.c_str(), nullptr)) for (const MapCard& c : cards()) if (c.number) std::printf("%s %s\n", map_ready(c) ? "map" : "nomap", c.id.c_str());                  /* --data data --shown: the maps, too */
            std::exit(0); }
        else if (k == "--version") { std::printf("Black Friday %s\n", VERSION); std::exit(0); } else if (k == "--rejoin") o.rejoin = true; else if (k == "--put-back") o.put_back = true; else return bad("I do not know '" + k + "'.");
        if (!ok) return bad("The value for " + k + " is missing or not usable.");
        bool once = false; for (const char* x : {"--host", "--join", "--password", "--public", "--rejoin", "--script"}) once |= k == x;
        if (!once) for (int j = first; j <= i; j++) o.again.push_back(argv[j]);
    }
    if (!o.shot.empty() || !o.script.empty() || !o.bake.empty() || o.bench > 0) o.headless = true;                            // these never need a window
    if (o.put_back) return true;
    if (o.headless && o.shot.empty() && o.script.empty() && o.bake.empty() && o.bench <= 0) return bad("--headless needs something to do: --shot, --script, --bench or --bake.");
    return true;
}
// Development runs keep their files inside the project instead of the player's home folder. Must happen before the graphics driver loads.
void keep_house([[maybe_unused]] const Options& o) {
#if defined(BF_DEV_DATA_DIR) && !defined(BF_RELEASE)
    std::error_code e; if (o.validation) for (std::filesystem::path p = BF_DEV_DATA_DIR; p.has_relative_path(); p = p.parent_path()) if (std::filesystem::exists(p / "tools/vklayer", e)) { setenv("VK_ADD_LAYER_PATH", (p / "tools/vklayer").c_str(), 0); break; }        // also from a builder's own copy inside build/
    if (!o.headless) return;
    std::string root = std::filesystem::path(BF_DEV_DATA_DIR).parent_path().string() + "/build/userdata"; std::filesystem::create_directories(root + "/driver", e); const char *x = std::getenv("XDG_DATA_HOME"), *h = std::getenv("HOME"); const bool own = x && *x && !(h && std::string(x) == std::string(h) + "/.local/share");      // some desktops set it to the usual place: that is the player's, not a test's
    setenv("XDG_DATA_HOME", root.c_str(), own ? 0 : 1); setenv("__GL_SHADER_DISK_CACHE_PATH", (root + "/driver").c_str(), 0);
#endif
}
bool log_has(const std::string& log, const char* what) { std::vector<u8> d; return file_read(log, d) && std::string_view((const char*)d.data(), d.size()).find(what) != std::string_view::npos; }
bool card_hung(const std::string& log) {                     // did the last run end because the card stopped answering? Its log says so in the last lines (gpu_lost() in src/gfx)
    std::vector<u8> d; if (!std::filesystem::exists(log) || !file_read(log, d)) return false; std::string_view t((const char*)d.data(), d.size()); return t.substr(t.size() > 1200 ? t.size() - 1200 : 0).find("graphics card stopped responding") != t.npos;
}
bool find_data(const Options& o) {
    std::string exe = plat_exe_dir(), pak = !o.pak.empty() ? o.pak : exe + "blackfriday.pak", dir = o.data; std::error_code e; if (!std::filesystem::exists(pak, e)) pak.clear();
#if defined(BF_DEV_DATA_DIR) && !defined(BF_RELEASE)
    if (dir.empty() && pak.empty()) dir = BF_DEV_DATA_DIR;
#endif
    if (!vfs_init(dir.empty() ? nullptr : dir.c_str(), pak.empty() ? nullptr : pak.c_str())) return false;
    maps_start(std::filesystem::path(pak.empty() ? exe : pak).parent_path().string()); show_maps(); return true;
}
} // namespace

int main(int argc, char** argv) {
    static App a; Options& o = a.opt; if (!parse(argc, argv, o)) return 2;
    if (o.put_back) return update_put_back(VERSION);
    keep_house(o); std::string home = user_dir(); std::string log = !o.log.empty() ? o.log : o.headless ? strf("%slog_%d.txt", home.c_str(), (int)getpid()) : home + "log.txt"; a.card_hung = card_hung(log); log_set_file(log.c_str()); plat_crash_log(home + "crash.txt", VERSION);
    if (!find_data(o)) { LOGE("the game files (blackfriday.pak) were not found next to the program"); if (!o.headless) plat_message_box("Black Friday", "blackfriday.pak was not found next to the program. Please unpack the whole folder."); return 1; }
    update_start(VERSION); jobs_init(0); if (!o.headless) settings_load(a.cfg); if (!o.name.empty()) a.cfg.player_name = o.name; if (o.width) { a.cfg.gfx.width = o.width; a.cfg.gfx.height = o.height; } if (o.windowed) a.cfg.gfx.fullscreen = false;
    std::string why; for (auto& [k, v] : o.sets) if (!set_value(a, k, v, why)) { std::fprintf(stderr, "--set %s=%s: %s\n", k.c_str(), v.c_str(), why.c_str()); return 2; }
    if (const char* w = std::getenv("BF_WATCHDOG"); o.headless && o.bake.empty()) plat_watchdog(w ? std::atoi(w) : 180);
    int r = o.headless ? run_headless(a) : run_window(a); jobs_shutdown();                // also after an early exit: threads still waiting would hang the program
    if (o.headless) { std::vector<u8> d; int bad = 0; if (file_read(log, d)) { std::string_view t((const char*)d.data(), d.size()); for (size_t i = 0; (i = t.find("VUID-", i)) != t.npos; i++) bad++; } if (o.validation) { const bool blind = log_has(log, "validation was asked for but"); if (blind) std::puts("validation: NOT CHECKED, the layer is missing (tools/vklayer)"); else std::printf("validation: %d complaint%s\n", bad, bad == 1 ? "" : "s"); if (bad || blind) r = 1; } log_set_file(nullptr); if (o.log.empty()) std::remove(log.c_str()); }
    return r;
}
