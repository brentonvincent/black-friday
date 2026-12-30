// Black Friday - menu flow and screens: title, main, loading, pause, defeat, victory. Hosting, joining and the lobby are in menu_rooms.cpp.
// Nothing here touches the network, the window or the clipboard; the app reads MenuResult and fills UiEnv.
#include "ui/menu.h"
#include "ui/hud.h"
#include "ui/news.h"
#include "ui/words.h"
namespace bf {
void scoreboard_table(UiDrawList& d, const Sim& s, int me, Rect r);
constexpr f32 LEFT = 100, LOGO_Y = 335, LOGO_W = 780, BAR_Y = 936;        // title and main menu: the logo stands in the sky above the store, the menu is a bar on the wet asphalt

MenuState* menu_create() { return new MenuState; }
void menu_destroy(MenuState* m) { delete m; }
Screen menu_screen(const MenuState* m) { return m ? m->now : Screen::None; }
void menu_open(MenuState* m, Screen s) { if (m) menu_go(*m, s); }
void menu_progress(MenuState* m, f32 p, const char* what, bool at_once) { if (!m) return; m->progress = p < 0 ? -1.f : sat(p); if (at_once) m->shown = m->progress; if (what) m->what = what; }
void menu_go(MenuState& m, Screen s) {
    bool side = s == Screen::Settings || s == Screen::WeeklyAd; if (side && m.now != Screen::Settings && m.now != Screen::WeeklyAd) { m.from = m.now == Screen::None || m.now == Screen::Title || m.now == Screen::Loading ? Screen::Main : m.now; m.left_at = m.g.focus; }
    if (s == m.now && s != Screen::Loading) return;
    ui_env().radio.test = ui_env().radio.ask_mics = false;  // the microphone test ends with its page
    if ((m.now == Screen::Settings || m.now == Screen::WeeklyAd || m.now == Screen::Join || m.now == Screen::Host) && s == (m.now == Screen::Join || m.now == Screen::Host ? Screen::Main : m.from)) ui_env().backs++;      // going back has its own sound
    if (m.now == Screen::Maps && s == m.maps_from && m.out.act == MenuAct::None) ui_env().backs++;
    if (m.now == Screen::Start && s == m.start_from && !m.out.save) ui_env().backs++;
    const Screen was = m.now; m.now = s; m.age = 0; m.look = false; ui_env().stage = {}; m.ask = 0; m.list = {}; m.g.text_id = m.g.bind_id = m.g.down_on = 0; m.page = -1; m.pick_mode = -1; m.have_before = false; m.moved_t = 9;
    if (s == Screen::Loading) { m.progress = m.shown = 0; m.tip = (int)(time_now() * 1000) & 0xffff; m.tip_t = 0; }
    if (s == Screen::GameOver || s == Screen::Victory) m.stats_for = nullptr;
    static constexpr struct { Screen s; std::string_view id; } FIRST[] = {{Screen::Main, "solo"}, {Screen::Pause, "resume"}, {Screen::GameOver, "again"}, {Screen::Victory, "stay"}}; m.g.focus = 0; for (auto& f : FIRST) if (f.s == s) m.g.focus_on(ID(f.id));
    rooms_moved(m, was, s);
    if (ui_env().pad && (was == Screen::Settings || was == Screen::WeeklyAd) && s == m.from && m.left_at) m.g.focus_on(m.left_at);
}

// ---- pieces ----
void band(UiDrawList& d, f32 cx, f32 cy, f32 w, f32 h, f32 dark) { f32 e = w * .22f; Color k = rgba(0x050606, dark), z = rgba(0x050606, 0); grad_h(d, {cx - w * .5f, cy - h * .5f, e, h}, z, k); ui_rect(d, {cx - w * .5f + e, cy - h * .5f, w - 2 * e, h}, k); grad_h(d, {cx + w * .5f - e, cy - h * .5f, e, h}, k, z); }
void spinner(UiDrawList& d, vec2 c, f32 r, f64 time, Color k) { f32 a = (f32)std::fmod(time * .9, 1.0) * TAU; ui_arc(d, c, r, r * .24f, 0, TAU, fade(k, .18f)); ui_arc(d, c, r, r * .24f, a, a + 1.7f, k); }
void head(MenuState& m, UiDrawList& d, std::string_view title, std::string_view sub) {
    f32 k = ease_out(m.age / .28f); TextStyle t = mt(Font::Display, 58, rgba(0xF0EDE6), -1, .7f); t.slant = .16f; f32 x = 100 - 18 * (1 - k), w = text(d, t, {x, 62}, title); ui_rect(d, {100, 118, w * k, 4}, pal::blood); if (!sub.empty()) text_mid(d, mt(Font::Medium, 24, pal::soft), {100 + w + 30, 84}, sub);
    f32 h = 50; value_center_logo(d, {d.width - 100 - value_center_logo_w(h), 88}, h, false, pal::paper);
}
bool foot(MenuState& m, UiDrawList& d, f32& x, const char* id, std::string_view key, std::string_view label) {
    TextStyle t = mt(Font::Medium, 23); f32 kw = key.empty() ? 0 : hint_cap(nullptr, {}, key) + 12, w = kw + text_w(t, label), y = d.height - 62; auto h = m.g.item(ID(id), {x - 12, y - 24, w + 24, 48}); if (h.heat > .01f) ui_round(d, {x - 12, y - 24, w + 24, 48}, 3, rgba(0xffffff, .12f * h.heat));
    if (!key.empty()) hint_cap(&d, {x, y}, key);
    text_mid(d, t.c(mix(pal::soft, pal::white, h.heat)), {x + kw, y}, label); x += w + 46; return h.clicked;
}
static void notice(UiDrawList& d, vec2 c, std::string_view s, bool bad, f32 a = 1) { TextStyle t = mt(Font::Medium, 23, fade(pal::white, a)); auto rows = text_wrap(t, 760, s); f32 w = 0, lh = 31; for (auto& r : rows) w = std::max(w, text_w(t, r)); f32 h = rows.size() * lh + 26; Rect r = around(c, w + 92, h); ui_round(d, r, 3, rgba(0x0A0C0C, .82f * a)); ui_rect(d, {r.x, r.y, 4, r.h}, fade(bad ? pal::red : pal::good, a)); icon(d, bad ? "warning" : "check", around({r.x + 34, c.y}, 27, 27), fade(bad ? pal::red : pal::good, a)); for (size_t i = 0; i < rows.size(); i++) text_mid(d, t, {r.x + 62, r.y + 13 + lh * (i + .5f)}, rows[i]); }
static void stat(UiDrawList& d, vec2 c, std::string_view value, std::string_view label, Color k = pal::white) { text_mid(d, num_style(mt(Font::Bold, 52, k, 0)), c, value); text_mid(d, mt(Font::Regular, 20, pal::dim, 0), {c.x, c.y + 40}, label); }

// ---- title and main ----
static void side_shade(UiDrawList& d, f32 k) { grad_h(d, {-2, -2, 1120, d.height + 4}, rgba(0x040506, .86f * k), rgba(0x040506, 0)); soft_dot(d, {LEFT + 213, 230}, 400, rgba(0x040506, .5f * k)); }
// The dark band that carries the menu. Its ends fade out, and the ground below it gets darker so that no bright puddle fights with the words.
static void ground_bar(UiDrawList& d, f32 half, f32 h, f32 a) {
    const f32 x = d.width * .5f, y = BAR_Y - h * .5f, end = 190; half = std::min(half, d.width * .5f); grad_v(d, {-2, 770, d.width + 4, d.height - 768}, rgba(0x040506, 0), rgba(0x040506, .62f * a));
    for (int i = 0; i < 3; i++) { Rect r = i == 0 ? Rect{x - half, y, 2 * half, h} : Rect{x - half, i == 1 ? y : y + h - 1, 2 * half, 1}; Color k = i ? rgba(0xffffff, .20f * a) : rgba(0x050607, .74f * a), z = fade(k, 0); grad_h(d, {r.x - end, r.y, end, r.h}, z, k); ui_rect(d, r, k); grad_h(d, {r.x + r.w, r.y, end, r.h}, k, z); }
}
static void title(MenuState& m, const UiInput& in, UiDrawList& d) {
    const f32 x = d.width * .5f, show = sat(((f32)m.time - .2f) / 1.3f), a = smooth01(((f32)m.time - 1.4f) / .6f); title_logo(d, {x, LOGO_Y}, LOGO_W, show);
    if (a > 0) { ground_bar(d, 130, 76, a); TextStyle t = mt(Font::Bold, 33, fade(pal::white, a * lerpf(.72f, 1.f, pulse(m.time, .55f))), 0); t.track = .03f; text_mid(d, t, {x, BAR_Y}, ui_env().pad ? "PRESS ANY BUTTON" : "PRESS ANY KEY"); }
    if (m.age > .3f && (!in.keys_pressed.empty() || in.pressed || in.enter || in.back)) { m.time = std::max(m.time, 3.0); menu_go(m, Screen::Main); }
}
// What is new, beside the menu. It goes with "Got it" or as soon as a game begins, and nobody sees it who plays for the first time: to them everything is new.
static int version_rank(std::string_view v) { int n[3] = {}, i = 0; for (char c : v) if (c >= '0' && c <= '9') n[i] = std::min(n[i] * 10 + c - '0', 99); else if (c == '.' && i < 2) i++; else break; return n[0] * 10000 + n[1] * 100 + n[2]; }
static_assert(NEWS_MOST <= (int)(sizeof(MenuState::news) / sizeof(int)));
int news_lines(const Settings& cfg, const NewsLine* out[NEWS_MOST]) { const int now = version_rank(ui_env().version), seen = version_rank(cfg.news); int n = 0; if (!cfg.news.empty()) for (auto& q : NEWS) if (const int v = version_rank(q.since); v > seen && v <= now && n < NEWS_MOST && (!q.ready || q.ready())) out[n++] = &q; return n; }
static void news_card(MenuState& m, Settings& cfg, UiDrawList& d) {
    Gui& g = m.g; const NewsLine* line[NEWS_MOST]; int n = news_lines(cfg, line); const bool open = n > 0; const std::string& error = ui_env().error; if (!open) { if (g.soft(ID("news k"), 0, 9) < .02f) return; for (n = 0; n < m.news_n; n++) line[n] = &NEWS[m.news[n]]; } else { m.news_n = n; for (int i = 0; i < n; i++) m.news[i] = (int)(line[i] - NEWS); }      // while it goes it still says what it said
    constexpr f32 ROW = 40, TOP = 74, CAP = 28; f32 caps = 76, wide = 0; const TextStyle t = mt(Font::Medium, 23, rgba(0xE4E8E6)); for (int i = 0; i < n; i++) { if (line[i]->keys) caps = std::max(caps, key_row(nullptr, {}, line[i]->keys, cfg, CAP)); wide = std::max(wide, text_w(t, line[i]->text)); }      // a long key name makes the card wider, not the words smaller
    const f32 w = std::min(26 + caps + 20 + wide + 28, d.width - 120), h = TOP + n * ROW + 14; const Rect r{d.width - 60 - w, 874 - h, w, h};
    const bool room = error.empty() || d.width * .5f + std::min(text_w(mt(Font::Medium, 23), error), 760.f) * .5f + 60 < r.x; const f32 k = g.soft(ID("news k"), open && room ? 1.f : 0.f, 9) * ease_out(m.age / .5f); if (k < .02f) return;      // a long message in the middle needs the place: the news come back after it
    Group all(d); glass(d, r, 5, .66f, .14f); ui_rect(d, {r.x, r.y, r.w, 3}, pal::amber); text_mid(d, mt(Font::Bold, 31), {r.x + 26, r.y + 40}, Str("New in %s", n ? line[0]->since : ""));
    if (open && room && button(g, ID("news"), {r.x + r.w - 20 - 118, r.y + 17, 118, 46}, "Got it", Look::Plain, true, {}, 23)) { cfg.news = ui_env().version; m.out.save = true; g.focus_on(ID("solo")); }
    for (int i = 0; i < n; i++) { const f32 y = r.y + TOP + (i + .5f) * ROW, x = r.x + 26; if (line[i]->keys) key_row(&d, {x + (caps - key_row(nullptr, {}, line[i]->keys, cfg, CAP)) * .5f, y}, line[i]->keys, cfg, CAP); else icon(d, line[i]->picture, around({x + caps * .5f, y}, 32, 32), pal::white, .6f); text_fit(d, t, {x + caps + 20, y}, r.x + r.w - 20 - x - caps - 20, line[i]->text); }
    all.end(mid(r), 1, {24 * (1 - k), 0}, k);
}
static void main_menu(MenuState& m, Settings& cfg, UiDrawList& d) {
    static constexpr struct { const char *id, *label, *help; } IT[] = {{"solo", "PLAY SOLO", "Hold the store on your own."}, {"host", "HOST CO-OP", "Open a room for up to four players."}, {"join", "JOIN CO-OP", "Go to a friend's room, or to one that is open to everybody."}, {"ad", "WEEKLY AD", "Which wave brings what. It is the same in every game."}, {"settings", "SETTINGS", "Picture, sound, mouse and keys."}, {"quit", "QUIT", "Back to the desktop."}};
    const f32 x = d.width * .5f, k = ease_out(m.age / .35f), h = 76, y = BAR_Y; f32 gap = 78, all = -gap, w[6]; TextStyle t = mt(Font::Bold, 32); t.track = .03f; for (int i = 0; i < 6; i++) all += (w[i] = text_w(t, IT[i].label)) + gap; const f32 fit = std::min(1.f, (d.width - 130) / all); t.size *= fit; gap *= fit; all *= fit;
    title_logo(d, {x, LOGO_Y}, LOGO_W); ground_bar(d, lerpf(130.f, all * .5f + 40, k), h, 1); int hot = -1; Group g(d); f32 l = x - all * .5f;
    for (int i = 0; i < 6; i++) {
        const Rect r{l - gap * .5f, y - h * .5f, w[i] * fit + gap, h}; auto q = m.g.item(ID(IT[i].id), r); if (q.heat > .01f) { grad_v(d, r, rgba(0xD8161B, .10f * q.heat), rgba(0xD8161B, .62f * q.heat)); ui_rect(d, {r.x, r.y + r.h - 4, r.w, 4}, fade(pal::blood, q.heat)); }
        TextStyle s = t; s.color = mix(rgba(0xD5DAD8), rgba(0xFFFFFF), q.heat); text_mid(d, s, {l, y}, IT[i].label); if (i) ui_rect(d, {r.x - .5f, y - 13, 1, 26}, rgba(0xffffff, .26f)); if (q.focus) hot = i; l += w[i] * fit + gap;
        if (!q.clicked) continue;
        ui_env().error.clear(); switch (i) { case 0: maps_open(m, MAPS_SOLO, cfg); break; case 1: maps_open(m, MAPS_HOST, cfg); break; case 2: menu_go(m, Screen::Join); break; case 3: menu_go(m, Screen::WeeklyAd); break; case 4: menu_go(m, Screen::Settings); break; default: m.ask = 1; m.dlg.focus = ID("no"); }
    }
    if (hot >= 0) text_mid(d, mt(Font::Medium, 23, pal::soft, 0, .9f), {x, y + 68}, IT[hot].help);
    g.end({x, y}, 1, {}, k); news_card(m, cfg, d); const UiEnv& e = ui_env(); if (!e.error.empty()) notice(d, {x, y - 92}, e.error, true);
    text_mid(d, mt(Font::Regular, 17, rgba(0xffffff, .42f)), {28, d.height - 24}, Str("%s", e.version.empty() ? "" : ("Version " + e.version).c_str())); if (const int best = best_anywhere(cfg); best > 0) text_mid(d, mt(Font::Regular, 19, rgba(0xffffff, .62f), 1), {d.width - 28, d.height - 24}, Str("%s   Best wave: %d", cfg.player_name.c_str(), best));
}

// ---- loading ----
// {id} becomes the key the player has bound to that action.
static const char* TIPS[] = {"Hold {use} at a dark breaker panel for three seconds. Its part of the store comes back and you get $300.", "Switch all four breakers back on within 1:40 of a blackout and everything is 25% off in the next break.", "Put a claymore in a shopping cart, sprint and let go. The cart does the rest.", "Stay out of the fire for five seconds and your health comes back by itself. {medkit} heals you right away when you carry a medkit.", "Every wave is the same in every game. Read the Weekly Ad and plan ahead.",
    "An Aisle Scan shows every enemy on the map for a while, and finds dark breaker panels too.", "Slide: press {crouch} while you sprint.", "Your flashlight never runs out, but enemies see its beam, too. {light} switches it on and off.", "When a bell rings, somebody came in through that door. It blinks red on your map.", "You can go outside. The cars in the parking lot are good cover, but some have alarms.", "A friend on the floor? Hold {use} next to them for three seconds. Kills bring them back up, too, and you as well.", "Robot dogs that were knocked out can be restarted. Hold {use} and they fight for you.", "Crossbow bolts can be picked up and shot again.", "Short on money? The cash machine by the front doors buys your gun, and sends cash to a teammate.",
    "With a Rush Hour from a vending machine you run faster and jump twice as high.", "Hold {frag} to cook a grenade. Let go before the ring runs out.", "Give your robot dog a better gun: hold the gun and hold {use} next to the dog.", "A robot dog can be repaired once: hold {use} next to it. The second time it is gone.", "Shops without power stay closed until their breaker is back on.", "Press {aim} twice for the knife. Knife kills pay $50 extra.", "A suppressor keeps your shots from calling the whole store.",
    "Most of them have to look for you. Dogs and drones always know where you are.", "Specialists carry a scanner. When it finds you, everybody near them knows it. Shoot them first.", "An attack helicopter's bullets start beside you and come closer. Run sideways, or get behind something.", "Shoot an attack helicopter in the engine or in the tail. That hurts it most.", "A shot in the leg brings them down for good. But they crawl after you and keep shooting.", "Every gun is much stronger up close.", "Soup up your guns at the gun counter. Nothing else makes them that much stronger.", "A sentry gun without ammo? Hold {use} next to it. In the break you take it along, loaded and repaired.", "Aim through a holo sight and you see warm bodies behind walls. It needs a rest now and then.", "A claymore only blows forward. Its red lines show you where.",
    "Pick up a riot shield with {use} and crouch to raise it.", "Not enough money for all your ammo? You still get as much as you can pay for.", "Hold {radio} to talk to everybody in your room.",
    "Stairs and ladders lead to the upper level. Walk into a ladder and you climb it.", "On a ladder you can't shoot. Hold {crouch} to slide down, or press {jump} to let go.",
    "Nobody follows you up a ladder. Dogs and soldiers have to take the stairs.", "A small arrow beside a mark means it is above you or below you."};
static void loading(MenuState& m, const Settings& cfg, UiDrawList& d) {
    if (const UiMap* q = map_by_id(ui_env().opening); q && !ui_env().opening.empty()) map_scene(d, {-2, -2, d.width + 4, d.height + 4}, q, 1.02f + .004f * m.age);        // another map: its picture hides that the one before is going
    const f32 y = 938, bw = d.width - 2 * LEFT; ui_rect(d, {-2, -2, d.width + 4, d.height + 4}, rgba(0x040506, .10f)); side_shade(d, .72f); grad_v(d, {-2, d.height * .52f, d.width + 4, d.height * .48f + 2}, rgba(0x040506, 0), rgba(0x040506, .82f)); title_logo(d, {LEFT + 213, 200}, 480, 1);
    if (m.progress < 0) { ui_rect(d, {LEFT, y, bw, 5}, rgba(0xffffff, .18f)); return; }
    m.shown = std::max(m.shown, damp(m.shown, m.progress, 9, m.g.dt)); if (m.progress >= .999f) m.shown = 1;
    m.tip_t += m.g.dt; if (m.tip_t > 7) { m.tip_t = 0; m.tip++; }
    f32 a = smooth01(m.tip_t / .35f) * (1 - smooth01((m.tip_t - 6.65f) / .35f)); TextStyle t = mt(Font::Medium, 28, fade(pal::white, a), -1, .9f); const auto& own = theme().tips; const char* say = own.empty() ? TIPS[(u32)m.tip % (sizeof TIPS / sizeof *TIPS)] : own[(u32)m.tip % own.size()].c_str(); if (std::strstr(say, "{aim} twice") && (ui_env().pad || !cfg.aim_twice)) say = "Press {melee} for the knife. Knife kills pay $50 extra."; std::string tip = with_keys(say, cfg); auto rows = text_wrap(t, 980, tip); for (f32 q = 960; rows.size() > 1 && q > 400; q -= 20) { auto even = text_wrap(t, q, tip); if (even.size() > rows.size()) break; rows = std::move(even); } f32 ty = 868 - (rows.size() - 1) * 38.f; text_mid(d, mt(Font::Bold, 19, fade(pal::amber, a), -1, .9f), {LEFT, ty - 40}, "GOOD TO KNOW"); for (auto& r : rows) { text_mid(d, t, {LEFT, ty}, r); ty += 38; }
    ui_rect(d, {LEFT, y, bw, 5}, rgba(0xffffff, .18f)); ui_rect(d, {LEFT, y, bw * m.shown, 5}, pal::blood); soft_dot(d, {LEFT + bw * m.shown, y + 2.5f}, 16, rgba(0xFF4A3A, .5f)); text_mid(d, mt(Font::Medium, 21, pal::soft), {LEFT, y + 32}, m.what.empty() ? "Opening the store" : std::string_view(m.what)); text_mid(d, num_style(mt(Font::Medium, 21, pal::soft, 1)), {LEFT + bw, y + 32}, Str("%d %%", (int)(m.shown * 100 + .5f)));
}

// ---- pause and end of the match ----
// The speed of the mouse, right where he is when it feels wrong: a track between the two keys that do the same in the middle of the game. One key press, one click on a key and one arrow key are the same step.
static void mouse_box(MenuState& m, Rect r, Settings& cfg, const UiInput& in, UiDrawList& d) {
    Gui& g = m.g; const int id = ID("speed"); const auto h = g.item(id, r); g.keep_sideways(); ui_round(d, r, 3, rgba(0xffffff, .07f + .05f * h.heat)); frame(d, r, 3, 1, mix(rgba(0xffffff, .20f), rgba(0xffffff, .85f), h.heat));
    const f32 was = cfg.sens, y = r.y + 78, pad = 20; const std::string slow = key_label(key_for(cfg, "mouse_slower")), fast = key_label(key_for(cfg, "mouse_faster")); const f32 kh = 32, a = key_cap_w(slow, kh), b = key_cap_w(fast, kh); const Rect less{r.x + pad, y - kh * .5f, a, kh}, more{r.x + r.w - pad - b, y - kh * .5f, b, kh}, t{less.x + a + 24, y - 3, more.x - less.x - a - 48, 6};
    auto step = [&](int n) { cfg.sens = mouse_speed(cfg.sens, n); }; const vec2 at = g.in.mouse; const bool on_less = h.hover && at.x < t.x - 12, on_more = h.hover && at.x > t.x + t.w + 12;
    if (h.clicked && !g.key_mode && (on_less || on_more)) step(on_more ? 1 : -1);
    if (g.active && g.in.pressed && h.hover && !on_less && !on_more) g.down_on = ID("speed track"); const bool drag = g.active && g.down_on == ID("speed track") && g.in.down; constexpr f32 LO = .1f, HI = 4.f; if (drag) cfg.sens = clampf(std::round(LO * std::pow(HI / LO, sat((at.x - t.x) / t.w)) * 20) / 20, LO, HI);
    if (h.focus && g.key_mode) { if (g.in.left) step(-1); if (g.in.right) step(1); } if (g.active) for (int k : in.keys_pressed) { if (key_is(cfg, "mouse_slower", k)) step(-1); if (key_is(cfg, "mouse_faster", k)) step(1); }
    text_mid(d, mt(Font::Medium, 24, mix(pal::soft, pal::white, h.heat)), {r.x + pad, r.y + 32}, "Mouse speed"); text_mid(d, num_style(mt(Font::Bold, 27, pal::white, 1)), {r.x + r.w - pad, r.y + 32}, Str("%.2f", (f64)cfg.sens));
    const f32 k = sat(std::log(clampf(cfg.sens, LO, HI) / LO) / std::log(HI / LO)); ui_round(d, t, 3, rgba(0xffffff, .16f)); ui_round(d, {t.x, t.y, std::max(6.f, t.w * k), t.h}, 3, mix(pal::soft, pal::amber, .35f + .65f * h.heat)); const vec2 o{t.x + t.w * k, y}; const f32 q = 9 + 2 * h.heat; soft_dot(d, {o.x, o.y + 2}, q * 1.7f, rgba(0, .55f)); ui_round(d, around(o, q * 2, q * 2), q, pal::white);
    key_cap(d, mid(less), slow, kh, on_less ? pal::white : rgba(0xE9ECEA, .92f)); key_cap(d, mid(more), fast, kh, on_more ? pal::white : rgba(0xE9ECEA, .92f)); text_fit(d, mt(Font::Regular, 19, pal::dim), {r.x + pad, r.y + r.h - 26}, r.w - 2 * pad, "These two keys work while you play, too.");
    if (cfg.sens != was) m.dirty = true; if (m.dirty && !drag) { m.dirty = false; m.out.save = true; }
}
// The same place when he plays with the controller: how fast the stick turns the view.
static void stick_box(MenuState& m, Rect r, Settings& cfg, UiDrawList& d) {
    Gui& g = m.g; const auto h = g.item(ID("speed"), r); g.keep_sideways(); ui_round(d, r, 3, rgba(0xffffff, .07f + .05f * h.heat)); frame(d, r, 3, 1, mix(rgba(0xffffff, .20f), rgba(0xffffff, .85f), h.heat));
    constexpr f32 LO = .1f, HI = 4.f, pad = 20, kh = 32; const f32 was = cfg.pad_sens, y = r.y + 73, a = hint_cap(nullptr, {}, "Left", kh), b = hint_cap(nullptr, {}, "Right", kh); const Rect t{r.x + pad + a + 24, y - 3, r.w - 2 * pad - a - b - 48, 6};
    if (h.focus && (g.in.left || g.in.right)) cfg.pad_sens = clampf(mouse_speed(cfg.pad_sens, g.in.right ? 1 : -1), LO, HI);
    text_mid(d, mt(Font::Medium, 24, mix(pal::soft, pal::white, h.heat)), {r.x + pad, r.y + 32}, "Turning speed"); text_mid(d, num_style(mt(Font::Bold, 27, pal::white, 1)), {r.x + r.w - pad, r.y + 32}, Str("%.2f", (f64)cfg.pad_sens));
    const f32 k = sat(std::log(clampf(cfg.pad_sens, LO, HI) / LO) / std::log(HI / LO)); ui_round(d, t, 3, rgba(0xffffff, .16f)); ui_round(d, {t.x, t.y, std::max(6.f, t.w * k), t.h}, 3, mix(pal::soft, pal::amber, .35f + .65f * h.heat)); const vec2 o{t.x + t.w * k, y}; const f32 q = 9 + 2 * h.heat; soft_dot(d, {o.x, o.y + 2}, q * 1.7f, rgba(0, .55f)); ui_round(d, around(o, q * 2, q * 2), q, pal::white);
    hint_cap(&d, {r.x + pad, y}, "Left", kh); hint_cap(&d, {r.x + r.w - pad - b, y}, "Right", kh); text_fit(d, mt(Font::Regular, 19, pal::dim), {r.x + pad, r.y + r.h - 22}, r.w - 2 * pad, cfg.pad_swap ? "How fast the left stick turns you." : "How fast the right stick turns you.");
    if (cfg.pad_sens != was) m.dirty = true; if (m.dirty && !g.in.left && !g.in.right) { m.dirty = false; m.out.save = true; }
}
// Over the picture of everybody else while one of them has the menu open, and for the three seconds before it goes on.
void pause_sign(const Sim& s, int me, UiDrawList& d) {
    dim_screen(d, .5f, false); std::string who; int n = 0; for (int i = 0; i < SIM_PLAYERS; i++) if (s.paused >> i & 1 && i != me) { who += (n ? " and " : "") + std::string(s.players[i].name); n++; }
    const vec2 at{d.width * .5f, d.height * .38f}; text_mid(d, mt(Font::Medium, 72, pal::white, 0), at, s.paused ? std::string("PAUSED") : strf("%d", std::max(1, (int)std::ceil(s.back_in - .01f))));
    text_mid(d, mt(Font::Medium, 30, pal::soft, 0), {at.x, at.y + 64}, n ? who + (n > 1 ? " have the menu open" : " has the menu open") : s.paused ? "One moment" : "Get ready");
}
static void pause(MenuState& m, const Sim* s, int me, Settings& cfg, const UiInput& in, UiDrawList& d) {
    const bool solo = !s || (player_count(*s) <= 1 && ui_env().room.name.empty()); const bool stops = !s || solo || me == 0 || s->guests_pause; dim_screen(d, 1); head(m, d, stops ? "PAUSED" : "MENU", solo ? "" : stops ? "The game waits for everybody until you are back." : "The match keeps running. In a public room only the host can pause."); f32 x = 100, y = 190, w = 400, h = 70; auto row = [&](const char* id, const char* label, Look l) { Rect r{x, y, w, h}; y += h + 12; return button(m.g, ID(id), r, label, l, true, {}, 27); };
    if (row("resume", "Back to the game", Look::Primary) || (in.back && m.age > .05f)) { m.out.act = MenuAct::Resume; ui_env().backs++; }
    if (row("settings", "Settings", Look::Plain)) menu_go(m, Screen::Settings);
    if (row("controls", "Controls", Look::Plain)) { m.tab = ui_env().pad ? TAB_CONTROLLER : TAB_CONTROLS; menu_go(m, Screen::Settings); }
    if (ui_env().pad) stick_box(m, {x, y, w, 134}, cfg, d); else mouse_box(m, {x, y, w, 134}, cfg, in, d); y += 134 + 12;
    if (row("ad", "Weekly Ad", Look::Plain)) menu_go(m, Screen::WeeklyAd);
    if (row("leave", "Leave the match", Look::Danger)) { if (solo) { m.ask = 2; m.dlg.focus = ID("no"); } else rooms_leave_match(m, s, me); }
    if (!s) return;
    Rect p{x + w + 60, 190, std::min(900.f, d.width - x - w - 160), 480}; glass(d, p, 5, .60f, .13f); WaveDef def = wave_def(std::max(1, s->wave.number), player_count(*s)); text_mid(d, mt(Font::Medium, 26, pal::wave), {p.x + 32, p.y + 42}, Str("Wave %d / %d", std::max(1, s->wave.number), shift_end(s->wave.number))); text_mid(d, mt(Font::Medium, 24, pal::soft, 1), {p.x + p.w - 32, p.y + 42}, def.title); scoreboard_table(d, *s, me, {p.x + 16, p.y + 78, p.w - (rooms_can_kick(s, me) ? 80 : 32), 270}); rooms_pause(m, s, me, d, p);
}
// Seconds since this match began. WaveState::in_store is the same on every PC (docs/changes/rooms_session.md); as long as the rules do not count it yet, the age of the session has to do
static f32 in_store(const auto& w, u32 tick) { if constexpr (requires { w.in_store; }) return std::floor(w.in_store); else return (f32)(tick / 60); }
static void ending(MenuState& m, const Sim* s, int me, Settings& cfg, UiDrawList& d, bool won) {
    dim_screen(d, 1); f32 x = d.width * .5f, k = ease_out(m.age / .5f); bool over = !s || s->wave.over || !won; int n = s ? player_count(*s) : 1, wave = s ? std::max(1, s->wave.number) : 1; if (m.stats_for != s) { m.stats_for = s; m.new_best = m.best_seen >= 0 && best_on(cfg, s && s->map ? std::string_view(s->map->card.id) : "store") > m.best_seen; }
    TextStyle t = mt(Font::Display, 104, won ? rgba(0xF0EDE6) : rgba(0xF0EDE6), 0, .8f); t.slant = .16f; t.snap = false; { Group g(d); f32 w = text_mid(d, t, {x, 178}, won ? (over ? "YOU MADE IT" : "SHIFT COMPLETE") : "OVERRUN"); ui_rect(d, {x - w * .5f, 232, w, 5}, won ? pal::good : pal::blood); g.end({x, 178}, 1.f + .12f * (1 - k), {}, k); }
    Str sub(won ? (over ? "You left the store as winners after wave %d." : "All waves up to %d are done. The shops stay open for a while.") : "The Liquidators took the store in wave %d.", wave); text_mid(d, mt(Font::Medium, 27, pal::soft, 0, .8f), {x, 272}, sub); if (m.new_best) { TextStyle b = mt(Font::Bold, 23, pal::ink, 0, 0); f32 w = text_w(b, "NEW BEST") + 32; ui_round(d, around({x, 318}, w, 36), 3, pal::amber); text_mid(d, b, {x, 318}, "NEW BEST"); }
    if (s) {
        Group g(d); int kills = 0, heads = 0; i64 earned = 0; for (auto& p : s->players) if (p.active) { kills += p.kills; heads += p.headshots; earned += p.earned; } Rect p{x - 520, 356, 1040, 130}; glass(d, p, 5, .62f, .13f); const f32 q = p.w / 4; stat(d, {p.x + q * .5f, p.y + 50}, Str("%d", wave), won ? "Last wave" : "Wave reached"); stat(d, {p.x + q * 1.5f, p.y + 50}, clock_text(in_store(s->wave, s->tick)), "Time in the store"); stat(d, {p.x + q * 2.5f, p.y + 50}, Str("%d", kills), kills ? (std::string_view)Str("Kills, %d%% headshots", heads * 100 / kills) : "Kills"); stat(d, {p.x + q * 3.5f, p.y + 50}, money_text(earned), "Earned", pal::money); for (int i = 1; i < 4; i++) ui_rect(d, {p.x + q * i, p.y + 24, 1, p.h - 48}, rgba(0xffffff, .14f));
        Rect b{x - 520, 506, 1040, 52 + n * 57.f + 14}; glass(d, b, 5, .62f, .13f); scoreboard_table(d, *s, me, {b.x + 14, b.y + 10, b.w - 28, b.h}); f32 a = smooth01((m.age - .25f) / .4f); g.end({x, 600}, 1, {0, 24 * (1 - a)}, a);
    }
    f32 y = 868, a = smooth01((m.age - .5f) / .3f); Group g(d); bool host = me == 0;
    if (won && !over) { if (button(m.g, ID("stay"), {x - 390, y, 380, 76}, Str("Stay for shift %d", shift_of(wave) + 2), Look::Primary, true, {}, 29)) m.out.act = MenuAct::Resume; if (button(m.g, ID("leave"), {x + 10, y, 380, 76}, "Leave as winners", Look::Plain, true, {}, 29)) m.out.act = MenuAct::Leave; std::string next = strf("The next shift starts in %s.", clock_text(s->wave.timer).c_str()); if (n > 1) next = (s->wave.votes_leave ? strf("%d of %d want to stay, %d to leave. ", s->wave.votes_stay, n, s->wave.votes_leave) : strf("%d of %d want to stay. ", s->wave.votes_stay, n)) + next; text_mid(d, mt(Font::Medium, 24, pal::soft, 0, .8f), {x, y + 112}, next); }
    else {
        const bool guest = !host && n > 1, maps = !guest && maps_offer(), waves = !guest && !(s && s->map && s->map->card.mode == MapMode::Climb); const std::string map = s && s->map && !s->map->card.id.empty() ? s->map->card.id : "store"; const int from = waves ? start_again(cfg, map, wave) : 1;
        // Nobody has to begin at the bottom again: the big button goes back to about where it ended, the one beside it asks
        const f32 big = guest ? 0.f : from > 1 ? 430.f : 300.f, w = 280, gap = 20, sum = guest ? 380.f : big + gap + (waves ? w + gap : 0.f) + (maps ? w + gap : 0.f) + w; f32 bx = x - sum * .5f; auto next = [&](f32 wide) { const Rect r{bx, y, wide, 76}; bx += wide + gap; return r; };
        if (!guest && button(m.g, ID("again"), next(big), from > 1 ? (std::string_view)Str("Play again from wave %d", from) : "Play again", Look::Primary, true, {}, 29)) { cfg.start_wave = from; m.out.save = true; m.out.act = n > 1 ? MenuAct::StartMatch : MenuAct::Retry; }
        if (waves && button(m.g, ID("wave"), next(w), "Choose a wave", Look::Plain, true, {}, 29)) { cfg.start_wave = from; start_page_open(m, START_AGAIN, map, cfg); }
        if (maps && button(m.g, ID("maps"), next(w), "Change map", Look::Plain, true, {}, 29)) maps_open(m, ui_env().room.name.empty() ? MAPS_SOLO : MAPS_LOBBY, cfg);
        if (button(m.g, ID("leave"), next(guest ? sum : w), "Main menu", Look::Plain, true, {}, 29)) m.out.act = MenuAct::Leave; if (guest) text_mid(d, mt(Font::Medium, 22, pal::soft, 0, .8f), {x, y + 108}, "The host can start another match."); }
    g.end({x, y}, 1, {}, a);
}

// ---- questions ----
static void question(MenuState& m, const UiInput& in, f32 dt, UiDrawList& d, Settings& cfg) {
    static constexpr struct { const char *title, *text, *yes; } Q[] = {{}, {"Quit the game?", "", "Quit"}, {"Leave the match?", "Your progress in this match is lost.", "Leave"}, {}, {"Reset all settings?", "Picture, sound, mouse and keys go back to how they came.", "Reset"}}; auto& q = Q[std::clamp(m.ask, 1, 4)];
    ui_rect(d, {-2, -2, d.width + 4, d.height + 4}, rgba(0x000000, .55f)); gui_begin(m.dlg, d, in, dt); Rect r = around({d.width * .5f, d.height * .5f}, *q.text ? 700 : 620, *q.text ? 250 : 210); const f32 bw = (r.w - 80) * .5f; glass(d, r, 6, .80f, .2f); ui_rect(d, {r.x, r.y, r.w, 3}, pal::blood); text_mid(d, mt(Font::Bold, 34, pal::white, 0), {r.x + r.w * .5f, r.y + 56}, q.title); if (*q.text) text_mid(d, mt(Font::Regular, 23, pal::soft, 0), {r.x + r.w * .5f, r.y + 104}, q.text);
    f32 y = r.y + r.h - 92; bool yes = button(m.dlg, ID("yes"), {r.x + 30, y, bw, 64}, q.yes, Look::Primary), no = button(m.dlg, ID("no"), {r.x + 50 + bw, y, bw, 64}, "Cancel") || in.back; gui_ring(m.dlg); m.dlg.end(); int ask = m.ask;
    if (no) { m.ask = 0; ui_env().backs++; } else if (yes) { m.ask = 0; if (ask == 1) m.out.act = MenuAct::Quit; else if (ask == 4) { Settings z; z.player_name = cfg.player_name; z.best_wave = cfg.best_wave; z.gfx.width = cfg.gfx.width; z.gfx.height = cfg.gfx.height; z.gfx.fullscreen = cfg.gfx.fullscreen; z.room = cfg.room; z.room_follow = cfg.room_follow; z.recent = cfg.recent; z.news = cfg.news; z.pad = cfg.pad; z.best = cfg.best; z.map = cfg.map; settings_preset(z.gfx, z.preset); cfg = z; m.have_before = false; m.out.act = MenuAct::Apply; } else m.out.act = MenuAct::Leave; }
}

MenuResult menu_draw(MenuState* mp, const Sim* s, int me, Settings& cfg, const UiInput& input, f32 dt, UiDrawList& d) {
    if (!mp || mp->now == Screen::None) { ui_env().typing = false; return {}; }
    MenuState& m = *mp; dt = clampf(dt, 0, .1f); m.time += dt; m.age += dt; m.out = {}; me = std::clamp(me, 0, SIM_PLAYERS - 1); set_scale(d); UiInput all = input; pad_watch(m, cfg, all); screen_keys(m.keys, m.ask ? m.dlg : m.g, all, dt);
    UiInput in = all; bool asked = m.ask != 0; m.g.active = !asked; if (asked) in = {}; if (asked) in.mouse = {-1e4f, -1e4f}; if (const int page = (int)m.now * 2 + m.look; page != m.drawn) { m.drawn = page; gui_fresh(m.g); } if (m.now == Screen::Main) {
        if (news_waiting(cfg) && !asked && (in.up || in.down_key || in.left || in.right)) { m.g.key_mode = true; if (m.g.focus == ID("news")) { if (in.down_key || in.left || in.right) { m.g.focus_on(ID("solo")); in.down_key = in.left = in.right = false; } in.up = false; } else if (in.up) { m.g.focus_on(ID("news")); in.up = false; } }      // the card lies above the row
        in.right |= in.down_key; in.left |= in.up; in.down_key = in.up = false; }
    m.look_x = m.look_y = 0; if (m.look) { m.look_x = (int)in.right - (int)in.left; m.look_y = (int)in.down_key - (int)in.up; in.left = in.right = in.up = in.down_key = false; } ui_env().stage = {}; m.me = me; if (m.now != Screen::Settings || m.tab != 1) ui_env().radio.test = ui_env().radio.ask_mics = false; rooms_input(m, in); gui_begin(m.g, d, in, dt, m.now == Screen::Settings);      // the main menu is one row: up and down walk along it, too
    if (s && s->map) store_map(*s, d.px);                    // the lobby is the moment to paint the store map, not the first second of the match
    if (m.now == Screen::Main || m.now == Screen::Lobby || (m.now == Screen::Start && m.start_for == START_SOLO)) m.best_seen = best_on(cfg, s && s->map ? std::string_view(s->map->card.id) : "store");                  // to notice a new record when the match is over
    switch (m.now) {
    case Screen::Title: title(m, in, d); break; case Screen::Main: main_menu(m, cfg, d); break; case Screen::Host: host_page(m, cfg, in, d); break; case Screen::Maps: maps_page(m, cfg, in, d); break; case Screen::Start: start_page(m, s, cfg, in, d); break; case Screen::Join: join_page(m, cfg, in, d); break; case Screen::Lobby: lobby_page(m, s, me, cfg, in, d); break;
    case Screen::Settings: if (m.look) styles_page(m, s, cfg, in, d); else settings_page(m, s, cfg, in, d); break; case Screen::WeeklyAd: weekly_ad(m, s, cfg, in, d); break; case Screen::Loading: loading(m, cfg, d); break; case Screen::Pause: pause(m, s, me, cfg, in, d); break;
    case Screen::GameOver: ending(m, s, me, cfg, d, false); break; case Screen::Victory: ending(m, s, me, cfg, d, true); break; case Screen::None: break;
    }
    if (const MenuAct a = m.out.act; news_waiting(cfg) && (a == MenuAct::Solo || a == MenuAct::HostRoom || a == MenuAct::JoinRoom || a == MenuAct::JoinListed || a == MenuAct::JoinAddress)) { cfg.news = ui_env().version; m.out.save = true; }
    if (m.now != Screen::Main && !m.look) gui_ring(m.g, m.now == Screen::Settings ? m.list.view : Rect{});      // the entries of the main menu and the display styles show it in their own way
    m.g.end(); ui_env().typing = m.g.typing() || (asked && m.dlg.typing()); if (asked) { if (m.ask >= ASK_ROOMS) rooms_question(m, all, dt, d); else if (m.ask == ASK_PAD) pad_question(m, cfg, all, dt, d); else if (m.ask) question(m, all, dt, d, cfg); }
    screen_keys_draw(m.keys, m.ask ? m.dlg : m.g, d); pad_lost_line(m, d);
    if (s) ui_cover = smooth01(m.age / .15f);              // the match behind a menu shows no HUD
    return m.out;
}
} // namespace bf
