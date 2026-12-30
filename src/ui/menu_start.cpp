// Black Friday - with which wave does the match begin? PLAY SOLO, the host in the lobby and whoever has just lost open the same page: the waves to choose from, what everybody has in his pocket then, and what comes first.
// Which ones are open: start_open() in game/defs.h. The choice stays in settings.txt (start_wave).
#include "ui/menu.h"
#include "game/defs.h"
namespace bf {
int start_chosen(const Settings& cfg, std::string_view map) { const int best = best_on(cfg, map); int w = 1; for (int k = 1; k <= cfg.start_wave; k += START_STEP) if (start_open(k, best)) w = k; return w; }
// After a match that ended in `wave`: not where that one began, but as near as possible to where it ended. Nobody wants to go through everything again.
int start_again(const Settings& cfg, std::string_view map, int wave) { const int best = best_on(cfg, map); int w = start_chosen(cfg, map); for (int k = w; k <= wave; k += START_STEP) if (start_open(k, best)) w = k; return w; }
void start_page_open(MenuState& m, int what, std::string_view map, Settings& cfg) {
    m.start_for = what; m.start_map = map; if (m.now != Screen::Start) m.start_from = m.now == Screen::Title ? Screen::Main : m.now; cfg.start_wave = start_chosen(cfg, map); menu_go(m, Screen::Start); m.g.focus_on(ID("go"));
}
static bool wave_chip(MenuState& m, Rect r, int w, bool on, bool open) {
    Gui& g = m.g; UiDrawList& d = *g.d; const auto h = g.item(ID("wave", w), r, open); const f32 k = h.heat; ui_round(d, r, 4, on ? mix(pal::amber, pal::white, .18f * k) : rgba(0xffffff, open ? .075f + .10f * k : .03f)); frame(d, r, 4, on || k > .5f ? 2.f : 1.f, on ? pal::amber : rgba(0xffffff, open ? .20f + .5f * k : .08f));
    const f32 size = std::min(42.f, r.h * .52f); if (open) text_mid(d, num_style(mt(Font::Bold, size, on ? pal::ink : pal::white, 0, on ? 0.f : .55f)), {r.x + r.w * .5f, r.y + r.h * .5f}, Str("%d", w));
    else { icon(d, "lock", around({r.x + r.w * .5f - size * .72f, r.y + r.h * .5f}, size * .62f, size * .62f), pal::faint); text_mid(d, num_style(mt(Font::Bold, size * .8f, pal::faint, 0, 0)), {r.x + r.w * .5f + size * .38f, r.y + r.h * .5f}, Str("%d", w)); }
    return h.clicked;
}
void start_page(MenuState& m, const Sim* s, Settings& cfg, const UiInput& in, UiDrawList& d) {
    const bool lobby = m.start_for == START_LOBBY; const UiMap* map = map_by_id(m.start_map); const int best = best_on(cfg, m.start_map), last = start_last(best); int& pick = cfg.start_wave; pick = start_chosen(cfg, m.start_map); dim_screen(d, 1); head(m, d, lobby ? "CO-OP LOBBY" : m.start_for == START_AGAIN ? "PLAY AGAIN" : "PLAY SOLO", "Where do you want to begin?");
    constexpr f32 TOP = 186, H = 676, GAP = 28; const f32 W = std::min(d.width - 200, 1640.f), x0 = (d.width - W) * .5f, pw = std::min(W * .40f, 660.f); const Rect P{x0, TOP, pw, H}, R{x0 + pw + GAP, TOP, W - pw - GAP, H}; const f32 show = ease_out(m.age / .3f); Group all(d);
    {   // the place: its picture, its name, how far this player has come there
        soft_box(d, P, 18, rgba(0x000000, .55f)); map_scene(d, P, map, 1.02f, {205, 205, 205, 255}); const f32 pad = 30, w = P.w - 2 * pad; const TextStyle line = mt(Font::Medium, 22, rgba(0xE4E8E6), -1, .9f); auto rows = text_wrap(line, w, map ? map->line : ""); if (rows.size() > 3) rows.resize(3);
        const f32 text_h = 54 + rows.size() * 30.f + 14 + 30, from = P.y + P.h - pad - text_h; grad_v(d, {P.x, from - 100, P.w, 120}, rgba(0x040506, 0), rgba(0x040506, .80f)); ui_rect(d, {P.x, from + 20, P.w, P.y + P.h - from - 20}, rgba(0x040506, .80f)); f32 y = from + 24; text_fit(d, mt(Font::Bold, 42, pal::white, -1, .9f), {P.x + pad, y}, w, map ? std::string_view(map->name) : std::string_view("Value Center")); y += 48;
        for (auto& q : rows) { text_mid(d, line, {P.x + pad, y}, q); y += 30; } y += 14; if (best > 0) { icon(d, "star", around({P.x + pad + 11, y - 1}, 22, 22), pal::amber); text_mid(d, mt(Font::Medium, 23, pal::amber, -1, .9f), {P.x + pad + 34, y}, Str("Best wave: %d", best)); } else text_mid(d, mt(Font::Medium, 23, pal::soft, -1, .9f), {P.x + pad, y}, "Not played yet"); frame(d, P, 0, 1, rgba(0xffffff, .28f));
    }
    glass(d, R, 5, .66f, .14f); const f32 x = R.x + 36, w = R.w - 72; text_mid(d, mt(Font::Medium, 22, pal::soft), {x, R.y + 42}, "FIRST WAVE");
    std::vector<int> waves; for (int k = 1; k <= last + START_STEP; k += START_STEP) waves.push_back(k); const int n = (int)waves.size(), cols = n <= 12 ? 6 : n <= 24 ? 8 : 10, rows = std::max(2, (n + cols - 1) / cols); constexpr f32 G = 12, AREA = 214; const f32 cw = (w - (cols - 1) * G) / cols, ch = std::min(94.f, (AREA - (rows - 1) * G) / rows);
    for (int i = 0; i < n; i++) if (const Rect r{x + (i % cols) * (cw + G), R.y + 74 + (i / cols) * (ch + G), cw, ch}; wave_chip(m, r, waves[(size_t)i], waves[(size_t)i] == pick, waves[(size_t)i] <= last)) { pick = waves[(size_t)i]; m.out.save = true; }
    f32 y = R.y + 74 + AREA + 26; text_fit(d, mt(Font::Regular, 21, pal::dim), {x, y}, w, Str("Get to wave %d once and you can begin at %d, too.", last + START_STEP - 1, last + START_STEP)); y += 28; ui_rect(d, {x, y, w, 1}, rgba(0xffffff, .14f)); y += 36;
    const int players = s ? std::max(1, player_count(*s)) : 1; const WaveDef def = wave_def(pick, players); text_fit(d, mt(Font::Bold, 33), {x, y}, w, Str("Wave %d: %s", pick, def.title)); y += 40; text_fit(d, mt(Font::Regular, 24, pal::soft), {x, y}, w, def.hint); y += 50;
    auto fact = [&](const char* ico, Color c, std::string_view t) { icon(d, ico, around({x + 14, y}, 27, 27), c); text_fit(d, mt(Font::Medium, 25), {x + 44, y}, w - 44, t); y += 38; };
    if (pick > 1) { fact("cart", pal::money, Str(players > 1 || lobby ? "Everybody starts with %s, full armor and two medkits." : "You start with %s, full armor and two medkits.", money_text(start_money(pick)).c_str())); fact("person", pal::soft, Str("%s to shop. Hold %s to begin sooner.", PREP_LATE_S >= 119.f ? "Two minutes" : strf("%.0f seconds", (f64)PREP_LATE_S).c_str(), key_label(key_for(cfg, "ready")).c_str())); }
    else { fact("cart", pal::money, Str("%s and a pistol.", money_text(START_MONEY).c_str())); fact("person", pal::soft, Str("The first enemies come after %.0f seconds.", (f64)PREP_FIRST_S)); }
    const bool go = button(m.g, ID("go"), {x, R.y + R.h - 30 - 84, w, 84}, lobby ? "Take this one" : "Start", Look::Primary, true, {}, 34); all.end({d.width * .5f, 540}, 1, {0, 14 * (1 - show)}, show);
    f32 fx = 112; const bool back = foot(m, d, fx, "back", "Esc", "Back") || in.back;
    if (go) { m.out.save = true; if (lobby) menu_go(m, m.start_from); else if (m.start_for == START_AGAIN) m.out.act = s && player_count(*s) > 1 ? MenuAct::StartMatch : MenuAct::Retry; else { m.out.act = MenuAct::Solo; m.out.map = m.start_map; } }
    else if (back) menu_go(m, m.start_from);
}
} // namespace bf
