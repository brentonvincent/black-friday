// Black Friday - the menus and counters without a mouse: with a controller, and with the arrow keys.
// 1. From every button of every screen and every counter all four directions are pressed in the real interface. Every other button must be reachable that way, and something must be highlighted all the time.
// 2. Names and passwords are typed on our own keyboard. 3. The card "Controller found", the line when it goes missing, and that nobody with mouse and keyboard notices anything of it.
//   test_ui_pad                                        checks only
//   test_ui_pad <folder> [part of a name] [lines]      writes PNG pictures
#include "client/client.h"
#include "net/room.h"
#include "ui/news.h"
#include "ui/menu.h"
#include "ui/shop.h"
#include "ui_raster.h"
#include <ctime>
#include <filesystem>
#include <map>
#include <set>
#include <tuple>
using namespace bf; namespace fs = std::filesystem;

// ---- the few renderer functions the interface needs, on the CPU ----
static UiRaster R; static std::unordered_map<std::string, TexId> loaded; static const std::string ROOT = std::string(BF_DEV_DATA_DIR) + "/../"; static std::string loose(const std::string& n) { return ROOT + "art/out/tex/" + n + ".png"; }
namespace bf {
TexId gfx_upload_rgba8(const u8* px, int w, int h, bool) { Picture p(w, h); std::memcpy(p.px.data(), px, p.px.size()); return R.add(std::move(p)); }
TexId gfx_texture(std::string_view name) { std::string n(name); auto it = loaded.find(n); if (it != loaded.end()) return it->second; Picture p; TexId t = png_read(loose(n), p) ? R.add(std::move(p)) : 0; return loaded[n] = t; }
vec2 gfx_texture_size(TexId t) { return t && t < R.tex.size() ? vec2{(f32)R.tex[t].mip[0].w, (f32)R.tex[t].mip[0].h} : vec2{}; }
}
static int failed = 0, checks = 0, out_h = 1080; static std::string out_dir, filter; static f32 shape = 16.f / 9;
#define CHECK(x, ...) do { checks++; if (!(x)) { failed++; std::printf("FAILED line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

// ---- what a thing is called, for the messages ----
static std::string name_of(int id) {
    static std::unordered_map<int, std::string> all; if (all.empty()) for (const char* n : {"solo", "host", "join", "ad", "settings", "quit", "news", "resume", "controls", "speed", "leave", "again", "stay", "yes", "no", "main", "you", "hname", "private", "public", "hpass", "hshow", "new", "open", "back", "me", "recent", "forget", "undo", "jname", "jpass", "jshow", "paste", "copy", "mute", "kick", "start", "pass", "pshow", "tab", "reset", "usesize", "lookpic", "look", "hear",
            "mine", "part", "gun", "fill", "goods", "swap", "buy", "med", "srv", "tune", "call", "left", "right", "goes", "pull", "prev", "next", "crowd", "style", "flip", "moment", "info", "key", "window", "size", "cap", "vsync", "fov", "bright", "preset", "scale", "rt", "shadows", "beams", "textures", "effects", "motion", "grain", "master", "sfx", "music", "subtitles", "radio", "radioopen", "radiovol", "mic", "micgain", "sens", "ads", "invert", "holdads", "holdcrouch", "name", "hud", "cross", "hints", "fps", "torch"}) for (int i = 0; i < 80; i++) all.try_emplace(ID(n, i), i ? strf("%s %d", n, i) : std::string(n));
    auto it = all.find(id); return it == all.end() ? strf("#%d", id) : it->second;
}

// ---- somebody on the sofa ----
enum : int { A = PAD_OK, B = PAD_NO, X = PAD_THIRD, Y = PAD_FOURTH, START = PAD_START, LB = PAD_PREV, RB = PAD_NEXT, UP = CODE_PAD + 11, DOWN, LEFT, RIGHT };
static bool with_pad = true;                                // false: the same with the arrow keys, Enter and Esc
static UiInput thumb(int code) {                            // what controls_ui() makes of one press
    UiInput in; in.mouse = {-1e4f, -1e4f}; in.pad = with_pad; if (!code) return in; static constexpr int KEY[] = {40, 41, 0, 0}; const int d = code - UP; static constexpr int ARROW[] = {82, 81, 80, 79};
    if (with_pad) in.keys_pressed = {code}; else if (d >= 0 && d < 4) in.keys_pressed = {ARROW[d]}; else if (code <= B) in.keys_pressed = {KEY[code - A]};
    in.enter = code == A; in.back = code == B; in.up = code == UP; in.down_key = code == DOWN; in.left = code == LEFT; in.right = code == RIGHT; if (with_pad) { in.prev = code == LB; in.next = code == RB; } return in;
}
struct Sofa {                                              // one screen or one counter in one state
    UiDrawList d; Settings cfg; Sofa() { ui_env() = {}; ui_env().version = "1.6"; ui_env().pad = ui_env().pad_found = with_pad; ui_env().pad_backs = with_pad ? 3 : 0; ui_env().pad_name = "Test Controller"; ui_env().modes = {{1280, 720}, {1920, 1080}, {2560, 1440}}; settings_preset(cfg.gfx, cfg.preset); cfg.player_name = "Marcus"; cfg.pad = with_pad; cfg.best_wave = 14; d.height = 1080; d.width = 1080 * shape; d.px = out_h / 1080.f; }
    virtual ~Sofa() = default; virtual Gui& gui() = 0; virtual void step(const UiInput& in, f32 dt) = 0; virtual int mode() { return 0; } virtual void set_mode(int) {} int lost = 0, row = 0; bool settled = false;
    void frame(const UiInput& in, f32 dt = 1 / 60.f) { d.clear(); step(in, dt); if (settled && with_pad && !gui().typing() && !gui().items.empty()) { const Gui& g = gui(); row = std::none_of(g.items.begin(), g.items.end(), [&](auto& q) { return q.id == g.focus && q.enabled; }) ? row + 1 : 0; lost += row > 2; } }      // the two pictures in which one page goes and the next one comes do not count
    void run(int n = 3) { while (n--) frame(thumb(0)); } void press(int code, int rest = 2) { frame(thumb(code)); run(rest); }
    const Gui::Item* find(int id) { for (auto& q : gui().items) if (q.id == id) return &q; return nullptr; } const Gui::Item* find(std::string_view n, int i = 0) { return find(ID(n, i)); }
    void on(int id) { gui().focus = id; gui().text_id = 0; gui().key_mode = true; for (int i = 0; i < 8; i++) frame(thumb(0), .1f); } void on(std::string_view n, int i = 0) { on(ID(n, i)); } bool is_on(std::string_view n, int i = 0) { return gui().focus == ID(n, i); }
};
struct Menu : Sofa {
    MenuState* m = menu_create(); std::shared_ptr<Sim> sim; int me = 0, saves = 0; std::vector<MenuResult> sent; std::function<void(const MenuResult&)> app; ~Menu() override { menu_destroy(m); }
    Gui& gui() override { return m->ask ? m->dlg : m->g; }
    void step(const UiInput& in, f32 dt) override { MenuResult r = menu_draw(m, sim.get(), me, cfg, in, dt, d); saves += r.save; if (r.act != MenuAct::None) { sent.push_back(r); if (app) app(r); } }
    void open(Screen s) { menu_open(m, s); run(4); }
};
static MapData MAP;
struct Kept { std::shared_ptr<Sim> sim; std::array<Player, SIM_PLAYERS> players; WaveState wave; }; static bool keep = false;       // keep: directions change nothing in a match, so the same one serves every button of a screen, only put back to how it was
static std::shared_ptr<Sim> new_match(int players, int wave, Phase phase);
static std::shared_ptr<Sim> match(int players, int wave = 5, Phase phase = Phase::Prep) {
    if (!keep) return new_match(players, wave, phase); static std::map<std::tuple<int, int, int>, Kept> all; Kept& k = all[{players, wave, (int)phase}]; if (!k.sim) { k.sim = new_match(players, wave, phase); for (int i = 0; i < SIM_PLAYERS; i++) k.players[(size_t)i] = k.sim->players[i]; k.wave = k.sim->wave; } for (int i = 0; i < SIM_PLAYERS; i++) k.sim->players[i] = k.players[(size_t)i]; k.sim->wave = k.wave; return k.sim;
}
static std::shared_ptr<Sim> new_match(int players, int wave, Phase phase) {
    auto s = std::make_shared<Sim>(); sim_init(*s, MAP, 7, true); static const char* N[4] = {"Marcus", "Dana", "Sam", "Alex"}; for (int i = 0; i < players; i++) sim_add_player(*s, N[i]); if (phase != Phase::Lobby) sim_start(*s); s->events.clear(); if (phase != Phase::Lobby) { s->wave.phase = phase; s->wave.number = wave; s->wave.timer = 28; } return s;
}
struct Counter : Sofa {
    std::shared_ptr<Sim> s; ShopState* st = shop_create(); std::vector<Request> sent; bool answers = true; explicit Counter(ShopKind k, int players = 1) : s(match(players)) { gun(0, WeaponId::AssemblyRequired); gun(1, WeaponId::StockingStuffer); p().money = 5400; p().frags = 1; p().claymores = 1; open(k); } ~Counter() override { shop_destroy(st); }
    Player& p() { return s->players[0]; } void gun(int i, WeaponId id, int mag = 3, int reserve = 8) { WeaponSlot w{id}; w.mag = (u16)mag; w.reserve = (u16)reserve; p().weapons[i] = w; }
    void open(ShopKind k) { int at = -1; for (size_t i = 0; i < s->interacts.size() && at < 0; i++) { ShopKind q; if (interact_shop(s->interacts[i], q) && q == k) at = (int)i; } CHECK(at >= 0, "the map has no counter of kind %d", (int)k); if (at >= 0) { const Interact& i = s->interacts[(size_t)at]; p().body.pos = vec3{i.pos.x, 0, i.pos.z} + vec3{-std::sin(i.yaw), 0, -std::cos(i.yaw)} * 1.1f; } shop_open(st, k, at); }
    Gui& gui() override { return st->g; }
    void step(const UiInput& in, f32 dt) override { Request r; if (shop_draw(st, *s, 0, in, dt, d, r, &cfg)) { sent.push_back(r); if (answers) sim_request(*s, 0, r); } for (const SimEvent& e : std::exchange(s->events, {})) shop_event(st, e, 0); }
    bool is_open() const { return shop_is_open(st); } int mode() override { return st->slot; } void set_mode(int i) override { st->slot = i; }
};
using Make = std::function<std::unique_ptr<Sofa>()>;

// ---- 1. every button from every other button ----
static int screens = 0, buttons = 0, presses = 0;
static void reach(const std::string& name, const Make& make, std::string_view twice = {}) {       // twice: a button that does the same as pressing the thing it is about, so nobody has to get there
    if (!filter.empty() && name.find(filter) == std::string::npos) return; const f64 began = time_now();
    // A place is a button together with what else is chosen (which of the two guns, which page): the way on depends on both. Places are found by walking, from the ones that can be seen at the start.
    struct Node { int id = 0, mode = 0, via = -1; int to[4] = {-1, -1, -1, -1}; }; std::vector<Node> all;
    auto node = [&](int id, int mode, int via) { for (size_t i = 0; i < all.size(); i++) if (all[i].id == id && all[i].mode == mode) return (int)i; all.push_back({id, mode, via}); return (int)all.size() - 1; };
    { auto s = make(); s->run(3); for (auto& q : s->gui().items) if (q.enabled) node(q.id, s->mode(), -1); CHECK(!all.empty(), "%s: nothing to press", name.c_str()); if (with_pad) CHECK(s->find(s->gui().focus) && s->find(s->gui().focus)->enabled, "%s: nothing is highlighted at the start", name.c_str()); }
    for (size_t i = 0; i < all.size() && all.size() < 400; i++) for (int k = 0; k < 4; k++) {
        auto s = make(); s->run(2); s->set_mode(all[i].mode); std::vector<int> way; for (int at = (int)i; at >= 0; at = all[(size_t)at].via) way.push_back(all[(size_t)at].id); const int from = all[i].id;
        for (size_t w = way.size(); w-- > 0;) s->on(way[w]); if (s->gui().focus != from) { CHECK(false, "%s: %s does not keep the highlight", name.c_str(), name_of(from).c_str()); break; }
        if (k == 0) for (auto& q : s->gui().items) if (q.enabled) node(q.id, s->mode(), (int)i);      // some buttons only show while another thing is highlighted: "Buy" beside the gun it is about
        s->settled = true; s->press(UP + k); presses++; const int to = s->gui().focus; const Gui::Item* q = s->find(to); if (with_pad || q) CHECK(q && q->enabled, "%s: from %s press %d the highlight is lost (%s)", name.c_str(), name_of(from).c_str(), k, name_of(to).c_str());
        CHECK(!s->lost, "%s: nothing highlighted for %d frames after %s, press %d", name.c_str(), s->lost, name_of(from).c_str(), k); if (to != from && q) { const int n = node(to, s->mode(), (int)i); all[i].to[k] = n; } }
    const size_t n = all.size(); int bad = 0, worst = 0; std::string told; std::set<int> ids; for (auto& q : all) ids.insert(q.id); std::map<int, int> gone; for (size_t a = 0; a < n; a++) {
        std::vector<int> far(n, -1); std::vector<size_t> line{a}; far[a] = 0; for (size_t i = 0; i < line.size(); i++) for (int t : all[line[i]].to) if (t >= 0 && far[(size_t)t] < 0) { far[(size_t)t] = far[line[i]] + 1; line.push_back((size_t)t); }
        std::map<int, int> best; for (size_t b = 0; b < n; b++) if (far[b] >= 0) { auto [it, first] = best.try_emplace(all[b].id, far[b]); if (!first) it->second = std::min(it->second, far[b]); } for (int id : ids) if (auto it = best.find(id); it == best.end()) { if (!twice.empty() && id == ID(twice)) continue; bad++; gone[id]++; } else worst = std::max(worst, it->second); }
    for (auto& [id, times] : gone) told += (told.empty() ? "" : ", ") + name_of(id) + strf(" (from %d)", times); screens++; buttons += (int)ids.size(); CHECK(!bad, "%s: %d ways do not exist, not everywhere reachable: %s", name.c_str(), bad, told.c_str());
    if (std::getenv("SHOW")) { std::printf("%-26s %3d buttons, at most %d presses from one to another, %.0f ms\n", name.c_str(), (int)ids.size(), worst, (time_now() - began) * 1000);
        if (std::string(std::getenv("SHOW")) == "2") { auto w = [&](int t) { return t < 0 ? std::string("-") : name_of(all[(size_t)t].id); }; for (auto& q : all) std::printf("    %d %-12s up %-12s down %-12s left %-12s right %s\n", q.mode, name_of(q.id).c_str(), w(q.to[0]).c_str(), w(q.to[1]).c_str(), w(q.to[2]).c_str(), w(q.to[3]).c_str()); } }
}
static NetRoomInfo info(u64 id, std::string name, std::string host, int players, int wave, bool home = false, bool locked = false) { NetRoomInfo q; q.id = id; q.name = std::move(name); q.host = std::move(host); q.players = players; q.full = players >= 4; q.wave = wave; q.home = home; q.locked = locked; q.ping_ms = 30; return q; }
static std::vector<NetRoomInfo> some_rooms() { return {info(11, "Sam's store", "Sam", 1, 0, true, true), info(12, "Alex's store", "Alex", 2, 4), info(13, "Night shift", "Kim", 1, 0), info(14, "Doorbusters only", "Robin", 3, 12), info(15, "Aisle nine", "Jo", 4, 7)}; }
static std::vector<RecentRoom> recents(int n) { const i64 now = (i64)std::time(nullptr); std::vector<RecentRoom> v{{{"Sam's store", "mop-bucket-27", false}, now - 86400}, {{"Dana's store", "oak-lamp-58", false}, now - 4 * 86400}, {{"Night shift", "", true}, now - 9 * 86400}, {{"Alex's store", "red-cart-31", false}, now - 25 * 86400}, {{"Robin's store", "fig-tape-90", false}, now - 400 * 86400}}; v.resize((size_t)n); return v; }
static void air() { UiRadio& r = ui_env().radio; r.here = true; }
static Make menu(Screen s, const std::function<void(Menu&)>& set = {}, const std::function<void(Menu&)>& then = {}) { return [=] { auto k = std::make_unique<Menu>(); if (set) set(*k); menu_open(k->m, s); k->run(2); if (then) { then(*k); k->run(2); } return std::unique_ptr<Sofa>(std::move(k)); }; }
static Make counter(ShopKind kind, int players = 1, const std::function<void(Counter&)>& set = {}, const std::function<void(Counter&)>& then = {}) { return [=] { auto k = std::make_unique<Counter>(kind, players); if (set) set(*k); k->run(2); if (then) { then(*k); k->run(2); } return std::unique_ptr<Sofa>(std::move(k)); }; }
static int pages() { Menu k; k.open(Screen::Settings); int n = 0; while (k.find("tab", n)) n++; return n; }      // how many pages the settings have
static void every_button() {
    auto room = [](Menu& k) { ui_env().room = {"Marcus's store", "mop-bucket-27", false}; (void)k; };
    // the menus
    reach("main", menu(Screen::Main)); reach("main_news", menu(Screen::Main, [](Menu& k) { k.cfg.news = "0.5"; })); reach("main_error", menu(Screen::Main, [](Menu&) { ui_env().error = "The host closed the room."; }));
    reach("host_private", menu(Screen::Host, [](Menu& k) { k.cfg.room = {"Marcus's store", "mop-bucket-27", false}; })); reach("host_public", menu(Screen::Host, [](Menu& k) { k.cfg.room = {"Marcus's store", "", true}; })); reach("host_first_evening", menu(Screen::Host, [](Menu& k) { k.cfg.player_name = Settings{}.player_name; }));
    reach("join_empty", menu(Screen::Join)); reach("join_first_evening", menu(Screen::Join, [](Menu& k) { k.cfg.player_name = Settings{}.player_name; ui_env().rooms = some_rooms(); })); reach("join_rooms", menu(Screen::Join, [](Menu&) { ui_env().rooms = some_rooms(); }));
    for (int n : {1, 3, 5}) reach(strf("join_recent_%d", n), menu(Screen::Join, [n](Menu& k) { k.cfg.recent = recents(n); ui_env().rooms = some_rooms(); })); reach("join_recent_alone", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(2); }));
    reach("join_undo", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(3); ui_env().rooms = some_rooms(); }, [](Menu& k) { k.on("recent", 1); if (with_pad) k.press(X); else { UiInput in = thumb(0); in.keys_pressed = {76}; k.frame(in); } }));
    reach("join_typed", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(2); }, [](Menu& k) { UiInput in = thumb(0); in.text = "Room Aisle nine\nPassword oak-lamp-58"; k.frame(in); }));
    for (int n : {1, 2, 4}) for (int me : {0, 1}) if (me < n) reach(strf("lobby_%d_%s", n, me ? "guest" : "host"), menu(Screen::Lobby, [=](Menu& k) { room(k); air(); k.sim = match(n, 0, Phase::Lobby); k.me = me; }));
    reach("ad_first", menu(Screen::WeeklyAd, [](Menu& k) { k.cfg.best_wave = 0; })); reach("ad_shift_2", menu(Screen::WeeklyAd, [](Menu& k) { k.cfg.best_wave = 24; }, [](Menu& k) { k.m->page = 1; })); reach("ad_last", menu(Screen::WeeklyAd, [](Menu& k) { k.cfg.best_wave = 24; })); reach("ad_match", menu(Screen::WeeklyAd, [](Menu& k) { k.sim = match(1, 12); }));
    reach("pause_solo", menu(Screen::Pause, [](Menu& k) { k.sim = match(1); })); for (int me : {0, 1}) reach(me ? "pause_guest" : "pause_host", menu(Screen::Pause, [=](Menu& k) { room(k); air(); k.sim = match(4); k.me = me; }));
    for (int n : {1, 3}) for (int me : {0, 1}) if (me < n) { reach(strf("over_%d_%d", n, me), menu(Screen::GameOver, [=](Menu& k) { k.sim = match(n, 7, Phase::Defeat); k.sim->wave.over = true; k.me = me; })); reach(strf("victory_%d_%d", n, me), menu(Screen::Victory, [=](Menu& k) { k.sim = match(n, 10); k.me = me; })); reach(strf("won_%d_%d", n, me), menu(Screen::Victory, [=](Menu& k) { k.sim = match(n, 10); k.sim->wave.over = true; k.me = me; })); }
    for (int tab = 0; tab < pages(); tab++) { reach(strf("settings_%d", tab), menu(Screen::Settings, {}, [tab](Menu& k) { k.m->tab = tab; k.gui().focus = 0; k.run(3); })); } reach("settings_new_size", menu(Screen::Settings, {}, [](Menu& k) { k.m->tab = 0; k.run(2); k.on("size"); k.press(RIGHT); }), "usesize");
    // the questions
    reach("ask_quit", menu(Screen::Main, {}, [](Menu& k) { k.on("quit"); k.press(A); })); reach("ask_reset", menu(Screen::Settings, {}, [](Menu& k) { k.on("reset"); k.press(A); })); reach("ask_leave_solo", menu(Screen::Pause, [](Menu& k) { k.sim = match(1); }, [](Menu& k) { k.on("leave"); k.press(A); }));
    reach("ask_leave_match", menu(Screen::Pause, [=](Menu& k) { room(k); k.sim = match(2); }, [](Menu& k) { k.on("leave"); k.press(A); })); reach("ask_kick", menu(Screen::Pause, [=](Menu& k) { room(k); k.sim = match(3); }, [](Menu& k) { k.on("kick", 1); k.press(A); }));
    reach("ask_close_room", menu(Screen::Lobby, [=](Menu& k) { room(k); k.sim = match(2, 0, Phase::Lobby); }, [](Menu& k) { k.press(B); })); reach("ask_taken", menu(Screen::Lobby, [=](Menu& k) { room(k); ui_env().taken = true; k.sim = match(1, 0, Phase::Lobby); }));
    reach("ask_joining", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(1); }, [](Menu& k) { ui_env().busy = true; k.on("recent", 0); k.press(A); })); reach("ask_join_error", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(1); }, [](Menu& k) { k.on("recent", 0); k.press(A); ui_env().error = "Nobody answers. Ask your friend whether the room is still open."; k.run(3); }));
    reach("ask_password", menu(Screen::Join, [](Menu& k) { k.cfg.recent = {}; ui_env().rooms = some_rooms(); }, [](Menu& k) { for (auto& q : k.m->g.items) if (q.enabled && name_of(q.id)[0] == '#') { k.on(q.id); break; } k.press(A); if (with_pad) k.press(B); else k.m->dlg.text_id = 0; }));
    reach("ask_update", menu(Screen::Join, [](Menu&) { UiUpdate& u = ui_env().update; u.on = true; u.title = "A newer version is there."; u.yes = "Get it"; u.no = "Not now"; }));
    // the counters
    reach("gun_two", counter(ShopKind::Gun)); reach("gun_poor", counter(ShopKind::Gun, 1, [](Counter& k) { k.p().money = 60; }), "buy"); reach("gun_one", counter(ShopKind::Gun, 1, [](Counter& k) { k.p().weapons[1] = {}; k.p().cur = 0; })); reach("gun_none", counter(ShopKind::Gun, 1, [](Counter& k) { k.p().weapons[0] = k.p().weapons[1] = {}; })); reach("gun_late", counter(ShopKind::Gun, 1, [](Counter& k) { k.s->wave.number = 30; k.p().money = 60000; }));
    reach("tech", counter(ShopKind::Tech)); reach("tech_full", counter(ShopKind::Tech, 1, [](Counter& k) { k.p().callins[0] = k.p().callins[1] = CallinId::Scan; })); reach("armor", counter(ShopKind::Armor)); reach("service", counter(ShopKind::Service)); reach("service_no_gun", counter(ShopKind::Service, 1, [](Counter& k) { k.p().weapons[0] = k.p().weapons[1] = {}; }));
    reach("bench", counter(ShopKind::TuneUp)); reach("claw", counter(ShopKind::Claw)); reach("atm_solo", counter(ShopKind::Atm)); reach("atm_four", counter(ShopKind::Atm, 4)); reach("atm_sending", counter(ShopKind::Atm, 4, {}, [](Counter& k) { k.on("right", 0); k.press(A); }));
}

// ---- 2. our own keyboard ----
// Finds a letter the way a thumb does: up and down to its row, then left or right, whichever is shorter.
static bool hunt(Menu& k, int row, int col, int& used) { ScreenKeys& q = k.m->keys; for (int i = 0; i < 12 && q.row != row; i++, used++) k.press((row - q.row + 5) % 5 <= 2 ? DOWN : UP, 1); for (int i = 0; i < 12 && q.col != col; i++, used++) k.press((col - q.col + 10) % 10 <= 5 ? RIGHT : LEFT, 1); return q.row == row && q.col == col; }
static int typed(Menu& k, std::string_view s) {             // returns how many presses it took, -1 when a letter is not there
    static constexpr std::string_view SMALL[4] = {"1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm.-:"}, BIG[4] = {"1234567890", "QWERTYUIOP", "ASDFGHJKL&", "ZXCVBNM,_!"}; int used = 0;
    for (char c : s) { if (c == ' ') { k.press(Y, 1); used++; continue; } int row = -1, col = 0; bool big = false; for (int j = 0; j < 4; j++) { if (const size_t a = SMALL[j].find(c); a != SMALL[j].npos) row = j, col = (int)a; else if (const size_t b = BIG[j].find(c); b != BIG[j].npos) row = j, col = (int)b, big = true; }
        if (row < 0) return -1; if (row > 0 && big != (k.m->keys.caps != 0)) { k.press(LB, 1); used++; } if (!hunt(k, row, col, used)) return -1; k.press(A, 1); used++; } return used;
}
static void hold_x(Menu& k, f32 seconds) { for (int i = 0; i < (int)(seconds * 60); i++) { UiInput in = thumb(i ? 0 : X); ui_env().pad_down = 1ull << (X - A); k.frame(in); } ui_env().pad_down = 0; k.run(2); }
static bool go(Menu& k, std::string_view id, int i = 0) {   // to that button by directions alone: tries the four of them in every state, like somebody who looks at the screen
    const Gui::Item* to = k.find(id, i); if (!to) return false; for (int n = 0; n < 40 && k.gui().focus != to->id; n++) { to = k.find(id, i); const Gui::Item* at = k.find(k.gui().focus); if (!to || !at) return false; const vec2 way = mid(to->r) - mid(at->r); const int was = at->id;
        const bool down_first = std::fabs(way.y) > 20; k.press(down_first ? way.y > 0 ? DOWN : UP : way.x > 0 ? RIGHT : LEFT); if (k.gui().focus == was) k.press(way.x > 0 ? RIGHT : LEFT); } return k.is_on(id, i);
}
static void keyboard() {
    if (!filter.empty() && filter != "keyboard") return; with_pad = true;
    {   // the picture beside the display settings does what "Look at all of them" does: from there one step to the right leads to it
        for (const f32 wide : {16.f / 9, 4.f / 3}) { shape = wide; Menu k; menu_open(k.m, Screen::Settings); k.m->tab = TAB_DISPLAY; k.run(4); k.on("look"); const Gui::Item* q = k.find("look"); CHECK(q, "no such button"); k.press(RIGHT); CHECK(k.is_on("lookpic"), "one step to the right of it is %s, sideways %d", name_of(k.gui().focus).c_str(), q ? q->sideways : -1); } shape = 16.f / 9; }
    {   // the first question for a password brings our keyboard at once; after a wrong one it stays away, because it would cover the reason
        Menu k; k.cfg.recent = recents(1); ui_env().rooms = some_rooms(); menu_open(k.m, Screen::Join); k.run(4); k.on("recent", 0); k.press(A); ui_env().error = "That password does not open \u201CSam's store\u201D. Check it with the host."; k.run(12);
        CHECK(k.m->ask && !k.m->keys.field && !k.m->dlg.typing(), "after a wrong password the reason can be read: no keyboard in front of it"); CHECK(k.is_on("pass"), "the highlight is on the password"); k.press(A); CHECK(k.m->keys.field == ID("pass"), "A brings the keyboard");
    }
    {   Menu k; k.open(Screen::Main); k.settled = true; CHECK(k.is_on("solo"), "the main menu starts on PLAY SOLO"); k.press(RIGHT); CHECK(k.is_on("host"), "one step to the right is HOST CO-OP"); k.press(A); CHECK(menu_screen(k.m) == Screen::Host && k.is_on("open"), "A opens it, the big button is ready");
        const std::string first = "Marcus's store"; CHECK(go(k, "hname"), "to the name of the room"); CHECK(!k.m->g.typing() && !k.m->keys.field, "stepping on a field opens nothing"); k.press(A); CHECK(k.m->keys.field == ID("hname"), "A opens the keyboard"); k.run(12);
        hold_x(k, 1.8f); CHECK(k.m->keys.field, "still open"); const int n = typed(k, "Couch & sofa 27"); CHECK(n > 0, "every letter is on the keyboard"); std::printf("\"Couch & sofa 27\" with the controller: %d presses\n", n); k.press(START); CHECK(!k.m->keys.field && menu_screen(k.m) == Screen::Host && k.sent.empty(), "Done closes the keyboard and nothing else"); CHECK(k.is_on("hname"), "the highlight is where it was");
        CHECK(go(k, "hpass"), "to the password"); k.press(A); k.run(4); CHECK(k.m->keys.field == ID("hpass"), "the keyboard for the password"); CHECK(k.m->keys.caps == 0, "a password begins small"); hold_x(k, 2.4f); CHECK(typed(k, "pizza-42") > 0, "typed"); int used = 0; hunt(k, 4, 8, used); k.press(A); CHECK(!k.m->keys.field, "the key Done does it, too");
        CHECK(go(k, "open"), "to the big button"); k.press(A); CHECK(k.sent.size() == 1 && k.sent[0].act == MenuAct::HostRoom && k.sent[0].room.name == "Couch & sofa 27" && k.sent[0].room.password == "pizza-42", "the room has the name and the password that were typed: \"%s\" \"%s\"", k.sent.empty() ? "" : k.sent[0].room.name.c_str(), k.sent.empty() ? "" : k.sent[0].room.password.c_str()); CHECK(!k.lost, "%d frames without a highlight", k.lost); }
    {   Menu k; k.cfg.recent = {}; k.open(Screen::Main); k.on("join"); k.press(A); CHECK(menu_screen(k.m) == Screen::Join && k.is_on("jname") && !k.m->keys.field, "Join starts at the name of the room, the keyboard waits for A"); k.press(A); CHECK(typed(k, "Sofa") > 0, "typed"); k.press(START); CHECK(k.m->keys.field == ID("jpass"), "after the name comes the password"); CHECK(typed(k, "pizza-42") > 0, "typed"); k.press(START);
        CHECK(!k.sent.empty() && k.sent.back().act == MenuAct::JoinRoom && k.sent.back().room.name == "Sofa" && k.sent.back().room.password == "pizza-42", "Done after the password joins"); }
    {   Menu k; ui_env().rooms = some_rooms(); k.open(Screen::Join); k.run(3); for (auto& q : k.m->g.items) if (q.enabled && name_of(q.id)[0] == '#') { k.on(q.id); break; } k.press(A); k.run(3); CHECK(k.m->ask && k.m->keys.field == ID("pass"), "a room with a password asks for it, the keyboard is there at once"); CHECK(typed(k, "mop") > 0, "typed"); k.press(B); CHECK(k.m->ask && !k.m->keys.field, "B closes the keyboard only"); CHECK(go(k, "main"), "to Join"); k.press(A); CHECK(!k.sent.empty() && k.sent.back().act == MenuAct::JoinListed && k.sent.back().text == "mop", "what was typed is still there and goes along"); }
    {   Menu k; k.cfg.recent = {{{"Sam's store", "mop-bucket-27", false}, 1700000000}}; ui_env().rooms = some_rooms(); k.open(Screen::Join); for (auto& q : k.m->g.items) if (q.enabled && name_of(q.id)[0] == '#') { k.on(q.id); break; } k.press(A); CHECK(k.m->ask && !k.m->keys.field && k.is_on("main"), "a password from last time: the keyboard stays away, one press joins"); k.press(A); CHECK(!k.sent.empty() && k.sent.back().text == "mop-bucket-27", "with the password we knew"); }
    {   Menu k; k.open(Screen::Host); k.on("hname"); k.press(A); CHECK(k.m->keys.field, "open"); ui_env().pad = false; UiInput in = thumb(0); in.pad = false; in.text = "x"; k.frame(in); CHECK(!k.m->keys.field && k.m->g.text_id == ID("hname"), "a real key: our keyboard goes, the caret stays in the field"); in = thumb(0); in.keys_pressed = {42}; k.frame(in); CHECK(k.m->g.text_id == ID("hname"), "and goes on"); }
}

// ---- 3. the card, the line, and nobody else notices ----
static void card() {
    if (!filter.empty() && filter != "card") return; with_pad = true; auto off = [](Menu& k) { k.cfg.pad = false; ui_env().pad = false; };
    {   Menu k; off(k); k.open(Screen::Title); k.run(200); UiInput in = thumb(0); in.pad = false; in.keys_pressed = {A}; k.frame(in); k.run(3); CHECK(menu_screen(k.m) == Screen::Main && k.m->ask == ASK_PAD, "any button on the title: the main menu, and the card is there"); in = thumb(0); in.pad = false; in.keys_pressed = {A}; const int saves = k.saves; k.frame(in); CHECK(k.cfg.pad && !k.m->ask && k.saves == saves + 1, "A says yes, and it is saved"); }
    {   Menu k; off(k); k.open(Screen::Main); k.run(200); UiInput in = thumb(0); in.pad = false; in.keys_pressed = {Y}; k.frame(in); k.run(2); CHECK(k.m->ask == ASK_PAD && k.sent.empty(), "a button in the main menu opens the card and presses nothing"); in = thumb(0); in.keys_pressed = {RIGHT}; k.frame(in); CHECK(k.is_on("no"), "right goes to Not now"); in = thumb(0); in.keys_pressed = {A}; k.frame(in); CHECK(!k.cfg.pad && !k.m->ask, "Not now");
        for (int i = 0; i < 5; i++) { in = thumb(0); in.keys_pressed = {A}; k.frame(in); k.run(2); } CHECK(!k.m->ask && menu_screen(k.m) == Screen::Main && k.sent.empty(), "it asks once and moves nothing after that"); ui_env().pad_found = false; k.run(3); ui_env().pad_found = true; k.run(3); CHECK(k.m->ask == ASK_PAD, "gone and found anew: it asks again"); in = thumb(0); in.keys_pressed = {B}; k.frame(in); CHECK(!k.m->ask, "B is no"); }
    {   Menu k; off(k); ui_env().pad_found = false; k.open(Screen::Host); k.run(200); k.m->g.focus = k.m->g.text_id = ID("hname"); UiInput in = thumb(0); in.text = "abc"; ui_env().pad_found = true; k.frame(in); k.run(3); CHECK(!k.m->ask && k.m->g.text_id == ID("hname"), "nobody is interrupted while typing"); in = thumb(0); in.back = true; k.m->g.text_id = 0; k.run(3); CHECK(k.m->ask == ASK_PAD, "afterwards it asks"); }
    {   Menu k; k.open(Screen::Pause); k.run(10); ui_env().pad_found = ui_env().pad = false; k.run(30); std::vector<UiText> texts; ui_texts = &texts; k.run(1); ui_texts = nullptr; const bool told = std::any_of(texts.begin(), texts.end(), [](auto& t) { return t.s == "Controller lost. Keyboard and mouse work."; }); CHECK(told, "the line when it goes missing"); k.run(330); texts.clear(); ui_texts = &texts; k.run(1); ui_texts = nullptr; CHECK(std::none_of(texts.begin(), texts.end(), [](auto& t) { return t.s.starts_with("Controller"); }), "after five seconds it goes"); }
    // Mouse and keyboard with a controller in the drawer: every screen is the same to the last corner.
    int same = 0; for (const Screen s : {Screen::Title, Screen::Main, Screen::Host, Screen::Join, Screen::Settings, Screen::WeeklyAd, Screen::Pause}) { std::vector<UiVertex> v[2]; for (int found = 0; found < 2; found++) { Menu k; off(k); ui_env().pad_found = found; k.sim = s == Screen::Pause ? match(1) : nullptr; k.cfg.room = {"Marcus's store", "mop-bucket-27", false}; k.open(s); k.run(60); UiInput in = thumb(0); in.pad = false; in.mouse = {700, 420}; k.frame(in); in.mouse = {701, 420}; k.frame(in); k.run(30); v[found].assign(k.d.verts.begin(), k.d.verts.end()); } const bool eq = v[0].size() == v[1].size() && !std::memcmp(v[0].data(), v[1].data(), v[0].size() * sizeof(UiVertex)); same += eq; if (!eq) { std::printf("screen %d: %zu and %zu corners", (int)s, v[0].size(), v[1].size()); for (size_t i = 0; i < std::min(v[0].size(), v[1].size()); i++) if (std::memcmp(&v[0][i], &v[1][i], sizeof(UiVertex))) { std::printf(", the first other one is %zu at %.0f %.0f", i, (f64)v[0][i].pos.x, (f64)v[0][i].pos.y); break; } std::printf("\n"); } CHECK(eq || s == Screen::Settings, "screen %d looks different when a controller lies in the drawer", (int)s); } std::printf("%d of 7 screens are the same to the last corner with a controller in the drawer\n", same);
}

// ---- 4. where the highlight starts, and that it comes back ----
static void comes_back() {
    if (!filter.empty() && filter != "back") return; with_pad = true;
    {   Menu k; k.open(Screen::Main); k.settled = true; for (const char* id : {"settings", "ad", "host", "join"}) { CHECK(go(k, id), "to %s", id); k.press(A); CHECK(menu_screen(k.m) != Screen::Main, "%s opens", id); k.run(3); k.press(B); CHECK(menu_screen(k.m) == Screen::Main && k.is_on(id), "back from %s the highlight stands on it again, not on %s", id, name_of(k.gui().focus).c_str()); } CHECK(!k.lost, "%d frames without a highlight", k.lost); }
    {   Menu k; k.sim = match(1); k.open(Screen::Pause); k.settled = true; CHECK(k.is_on("resume"), "pause starts on Back to the game"); for (const char* id : {"settings", "controls", "ad"}) { k.on(id); k.press(A); k.run(3); if (std::string_view(id) == "controls") CHECK(k.m->tab == TAB_CONTROLLER, "Controls leads to the page of the controller"); k.press(B); CHECK(menu_screen(k.m) == Screen::Pause && k.is_on(id), "back from %s", id); }
        k.on("speed"); const f32 was = k.cfg.pad_sens, mouse = k.cfg.sens; const int saves = k.saves; k.press(RIGHT); CHECK(k.cfg.pad_sens > was && k.cfg.sens == mouse && k.saves > saves, "the box in the pause menu changes the speed of the stick: %.2f to %.2f", (f64)was, (f64)k.cfg.pad_sens); }
    {   Menu k; ui_env().room = {"Marcus's store", "mop-bucket-27", false}; k.sim = match(3, 0, Phase::Lobby); k.open(Screen::Lobby); CHECK(k.is_on("start"), "the host can start at once"); k.on("settings"); k.press(A); k.press(B); CHECK(menu_screen(k.m) == Screen::Lobby && k.is_on("settings"), "back in the lobby"); k.me = 1; k.open(Screen::Main); k.open(Screen::Lobby); CHECK(k.find(k.gui().focus), "a guest has something highlighted, too"); }
    {   Counter k(ShopKind::Gun); k.run(3); k.settled = true; CHECK(k.is_on("fill"), "the gun counter starts on the ammo"); k.press(A); CHECK(k.sent.size() == 1 && (ItemKind)k.sent[0].item_kind == ItemKind::AmmoAll, "A fills it up"); k.run(30); const int slot = k.st->slot; k.press(Y); CHECK(k.st->slot == (slot ^ 1), "Y takes the other gun"); k.press(RB); k.run(30); CHECK(k.sent.size() == 2 && (ItemKind)k.sent[1].item_kind == ItemKind::Frag, "the grenade button buys a grenade"); k.press(LB); k.run(30); CHECK(k.sent.size() == 3 && (ItemKind)k.sent[2].item_kind == ItemKind::Claymore, "the claymore button a claymore");
        k.on("gun", (int)WeaponId::TwoForOne); k.press(A); k.run(30); CHECK(k.sent.size() == 3, "with two guns the first press only asks"); k.press(A); k.run(60); CHECK(k.sent.size() == 4 && (ItemKind)k.sent[3].item_kind == ItemKind::Weapon, "the second one buys"); k.on("gun", (int)WeaponId::OldStock); if (k.find("buy")) { k.on("buy"); k.press(A); k.run(60); CHECK(k.is_on("gun", (int)WeaponId::OldStock), "after Buy the highlight is on the gun, not on %s", name_of(k.gui().focus).c_str()); } k.p().money = 0; k.run(3); CHECK(!k.lost, "%d frames without a highlight", k.lost); k.press(B); CHECK(!k.is_open(), "B closes the counter"); }
    {   Counter k(ShopKind::Atm, 4); k.run(3); k.settled = true; k.on("right", 0); k.press(A); CHECK(k.st->sending, "Send money"); k.press(B); CHECK(k.is_open() && !k.st->sending, "B goes one step back"); k.press(B); CHECK(!k.is_open(), "and then out"); CHECK(!k.lost, "%d frames without a highlight", k.lost); }
    {   Menu k; k.open(Screen::Settings); styles_open(*k.m); k.run(3); std::set<int> styles, moments; for (int i = 0; i < HUD_STYLES; i++) { k.press(RIGHT); styles.insert(k.cfg.hud_style); } for (int i = 0; i < DEMO_SCENES; i++) { k.press(DOWN); moments.insert(k.m->look_scene); } CHECK((int)styles.size() == HUD_STYLES && (int)moments.size() == DEMO_SCENES, "every style and every moment by directions: %zu, %zu", styles.size(), moments.size());
        k.cfg.hud_style = 0; const int was = k.cfg.hud_info; k.press(X); CHECK(k.cfg.hud_info == !was, "X shows more or less"); k.press(X); CHECK(k.cfg.hud_info == was, "and back"); k.cfg.hud_style = HUD_FULL; k.press(X); CHECK(k.cfg.hud_info == was, "Everything always shows all"); k.press(B); CHECK(!k.m->look && menu_screen(k.m) == Screen::Settings && k.gui().focus, "B leads back to the settings"); }
    {   Menu k; k.open(Screen::Settings); k.on("size"); const int was = k.cfg.gfx.width; k.press(RIGHT); CHECK(k.m->pick_mode >= 0 && k.find("usesize") && k.cfg.gfx.width == was, "another screen size waits until somebody takes it"); k.press(A); CHECK(k.m->pick_mode < 0 && k.cfg.gfx.width != was && !k.sent.empty() && k.sent.back().act == MenuAct::Apply && k.is_on("size"), "A on the line takes it"); k.press(RB); CHECK(k.m->tab == 1, "RB the next page"); k.press(LB); k.press(LB); CHECK(k.m->tab == 0, "LB back, and it ends there"); }
    {   Menu k; k.cfg.best_wave = 24; k.open(Screen::WeeklyAd); k.run(3); CHECK(k.m->page == 2, "the Weekly Ad opens at the shift reached"); k.press(LB); CHECK(k.m->page == 1, "LB one shift back"); k.press(RB); k.press(RB); CHECK(k.m->page == 2, "RB forward, and it ends there"); }
}

// ---- pictures ----
static const Picture& backdrop(const std::string& name) { static std::unordered_map<std::string, Picture> all; auto [it, fresh] = all.try_emplace(name); if (fresh && !png_read(ROOT + "art/ui/bg/" + name + ".png", it->second)) { Picture p(320, 180); for (u8& v : p.px) v = 24; it->second = p; } return it->second; }
static void picture(const std::string& name, const Make& make, const std::function<void(Sofa&)>& then = {}, const char* bg = "lot") {
    if (out_dir.empty() || (!filter.empty() && name.find(filter) == std::string::npos)) return;
    with_pad = true; auto s = make(); s->run(30); if (then) then(*s); s->run(40); const int w = (int)std::lround(out_h * shape); const Picture& b = backdrop(bg); Picture p = resize(b, w, out_h); R.draw(s->d, p); png_write(out_dir + "/pad_" + name + ".png", p); std::printf("pad_%s\n", name.c_str());
}
static void pictures() {
    auto room = [](Menu& k) { ui_env().room = {"Marcus's store", "mop-bucket-27", false}; (void)k; };
    picture("main", menu(Screen::Main), [](Sofa& s) { s.press(RIGHT); }); picture("host", menu(Screen::Host, [](Menu& k) { k.cfg.room = {"Marcus's store", "mop-bucket-27", false}; })); picture("host_name", menu(Screen::Host), [](Sofa& s) { s.on("hname"); s.press(A); s.run(3); s.press(DOWN); });
    picture("host_password", menu(Screen::Host), [](Sofa& s) { s.on("hpass"); s.press(A); }); picture("join", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(3); ui_env().rooms = some_rooms(); })); picture("join_room", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(3); ui_env().rooms = some_rooms(); }), [](Sofa& s) { s.press(DOWN); s.press(DOWN); }); picture("join_name", menu(Screen::Join, [](Menu& k) { k.cfg.recent = recents(3); ui_env().rooms = some_rooms(); }), [](Sofa& s) { s.on("jname"); s.press(A); s.press(A); s.press(RIGHT); s.press(A); });
    picture("ask_password", menu(Screen::Join, [](Menu&) { ui_env().rooms = some_rooms(); }), [](Sofa& s) { for (auto& q : s.gui().items) if (q.enabled && name_of(q.id)[0] == '#') { s.on(q.id); break; } s.press(A); s.run(3); s.press(A); s.press(A); });
    picture("lobby", menu(Screen::Lobby, [=](Menu& k) { room(k); air(); k.sim = match(3, 0, Phase::Lobby); }), [](Sofa& s) { s.on("mute", 1); }, "store"); picture("pause", menu(Screen::Pause, [=](Menu& k) { room(k); air(); k.sim = match(3); }), [](Sofa& s) { s.on("speed"); }, "store"); picture("pause_kick", menu(Screen::Pause, [=](Menu& k) { room(k); air(); k.sim = match(3); }), [](Sofa& s) { s.on("kick", 1); }, "store");
    picture("ad", menu(Screen::WeeklyAd, [](Menu& k) { k.cfg.best_wave = 24; }), [](Sofa& s) { s.on("prev"); }, "store"); picture("over", menu(Screen::GameOver, [](Menu& k) { k.sim = match(2, 7, Phase::Defeat); k.sim->wave.over = true; }), {}, "store"); picture("quit", menu(Screen::Main), [](Sofa& s) { s.on("quit"); s.press(A); });
    picture("card", menu(Screen::Main, [](Menu& k) { k.cfg.pad = false; ui_env().pad = false; }), [](Sofa& s) { UiInput in = thumb(0); in.keys_pressed = {A}; s.frame(in); }); picture("lost", menu(Screen::Pause, [](Menu& k) { k.sim = match(1); }), [](Sofa& s) { ui_env().pad = ui_env().pad_found = false; s.run(20); }, "store");
    picture("back_buttons", menu(Screen::Settings, {}, [](Menu& k) { k.m->tab = TAB_CONTROLLER; k.gui().focus = 0; }), [](Sofa& s) { ui_env().pad_backs = 3; s.run(5); s.on("backl"); s.run(20); }, "store");
    for (int t = 0; t < pages(); t++) picture(strf("settings_%d", t), menu(Screen::Settings, {}, [t](Menu& k) { k.m->tab = t; k.gui().focus = 0; }), [](Sofa& s) { s.press(DOWN); s.press(DOWN); }, "store"); picture("styles", menu(Screen::Settings, {}, [](Menu& k) { styles_open(*k.m); }), {}, "store");
    picture("gun", counter(ShopKind::Gun), {}, "store"); picture("gun_pick", counter(ShopKind::Gun), [](Sofa& s) { s.on("gun", (int)WeaponId::TwoForOne); s.press(A); }, "store"); picture("gun_mine", counter(ShopKind::Gun), [](Sofa& s) { s.on("mine", 1); }, "store"); picture("tech", counter(ShopKind::Tech), {}, "store"); picture("armor", counter(ShopKind::Armor), {}, "store"); picture("service", counter(ShopKind::Service), {}, "store"); picture("bench", counter(ShopKind::TuneUp), {}, "store"); picture("claw", counter(ShopKind::Claw), {}, "store"); picture("atm", counter(ShopKind::Atm, 4), {}, "store"); picture("atm_send", counter(ShopKind::Atm, 4), [](Sofa& s) { s.on("right", 0); s.press(A); }, "store");
}
int main(int argc, char** argv) {
    std::setvbuf(stdout, nullptr, _IOLBF, 1 << 14);
    jobs_init(2); log_set_level(LogLevel::Warn); CHECK(vfs_init(BF_DEV_DATA_DIR, nullptr), "no data folder"); if (argc > 1 && *argv[1]) { out_dir = argv[1]; fs::create_directories(out_dir); } if (argc > 2) filter = argv[2]; if (argc > 3) out_h = std::max(360, std::atoi(argv[3])); if (argc > 4) shape = (f32)std::atof(argv[4]);
    ui_tex_exists = [](const std::string& n) { return fs::exists(loose(n)) && n.find("minimap") == std::string::npos; }; CHECK(ui_init(), "font atlas"); if (!map_load("store", MAP) && !map_make_test(MAP)) CHECK(false, "no map");
    if (out_dir.empty()) { for (const bool pad : {true, false}) for (const f32 wide : {16.f / 9, 4.f / 3}) { with_pad = pad; shape = wide; screens = buttons = presses = 0; keep = true; every_button(); keep = false; std::printf("%s, screen %.2f: %d screens and counters, %d buttons, %d presses\n", pad ? "controller" : "arrow keys", (f64)wide, screens, buttons, presses); } shape = 16.f / 9; keyboard(); card(); comes_back(); } else pictures();
    std::printf("%d checks, %d failed\n", checks, failed); jobs_shutdown(); return failed ? 1 : 0;
}
