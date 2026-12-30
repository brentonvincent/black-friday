// Black Friday - which map? PLAY SOLO, HOST CO-OP and the host in the lobby open the same page: a picture per map, its name, a line, and how far this player has come there.
// The app fills UiEnv::maps from the cards of the maps. As long as there is only one of them nobody is asked anything, and the menus look as they did when the store was all there was.
#include "ui/menu.h"
namespace bf {
bool maps_offer() { return ui_env().maps.size() > 1; }
const UiMap* map_by_id(std::string_view id) { for (auto& q : ui_env().maps) if (q.id == id) return &q; return nullptr; }
const UiMap* map_by_number(int n) { for (auto& q : ui_env().maps) if (q.number == n) return &q; return nullptr; }
std::string_view map_name(int n) { const UiMap* q = map_by_number(n); return q ? std::string_view(q->name) : "A newer map"; }
// The picture of a map, cut to the shape of its place. Without one: the night sky of the menus with the first letter of its name.
void map_scene(UiDrawList& d, Rect r, const UiMap* q, f32 zoom, Color tint) {
    TexId t = 0; if (q && !q->picture.empty()) { t = ui_tex("ui/" + q->picture); if (!t) t = ui_tex(q->picture); } if (!t && q) t = ui_tex("ui/map_" + q->id);
    if (!t) { grad_v(d, r, mix(rgba(0x1B2733), rgba(0x000000), 1 - tint.r / 255.f), mix(rgba(0x3A2B22), rgba(0x000000), 1 - tint.r / 255.f)); return; }
    const vec2 s = gfx_texture_size(t); const f32 have = s.y > 0 ? s.x / s.y : 16.f / 9, want = r.w / std::max(1.f, r.h); Rect uv{0, 0, 1 / zoom, 1 / zoom}; if (want < have) uv.w *= want / have; else uv.h *= have / want;
    uv.x = (1 - uv.w) * .5f; uv.y = (1 - uv.h) * .5f; ui_image(d, t, r, tint, uv);
}
void maps_open(MenuState& m, int what, Settings& cfg) {
    if (!maps_offer()) { if (what == MAPS_SOLO) start_page_open(m, START_SOLO, "store", cfg); else if (what == MAPS_HOST) menu_go(m, Screen::Host); return; }
    m.maps_for = what; m.maps_from = what == MAPS_LOBBY || m.now == Screen::GameOver || m.now == Screen::Victory ? m.now : Screen::Main; if (what != MAPS_LOBBY) rooms_back(m, what == MAPS_SOLO ? "solo" : "host");
    menu_go(m, Screen::Maps); const UiMap* q = map_by_id(cfg.map); if (!q || !q->here) q = &ui_env().maps[0]; m.g.focus_on(ID("map", q->number));
}
// How many cards stand side by side: as many as make them large, in the shape of a picture.
static int columns(int n, f32 w, f32 h, f32 gap, vec2& size) {
    int best = 1; f32 most = 0; for (int c = 1; c <= n; c++) { const int rows = (n + c - 1) / c; f32 cw = (w - gap * (c - 1)) / c, ch = (h - gap * (rows - 1)) / rows; cw = std::min(cw, ch * 1.62f); ch = std::min(ch, cw / .95f); if (cw * ch > most * 1.02f) { most = cw * ch; best = c; size = {cw, ch}; } } return best;
}
static bool map_card(MenuState& m, Rect r, const UiMap& q, int best, const char* tag, bool can) {
    Gui& g = m.g; UiDrawList& d = *g.d; const auto h = g.item(ID("map", q.number), r, can); const f32 k = h.heat, pad = std::clamp(r.w * .042f, 18.f, 34.f), w = r.w - 2 * pad; const u8 light = can ? (u8)(205 + 50 * k) : 95;
    soft_box(d, r, 18, rgba(0x000000, .55f)); map_scene(d, r, &q, 1 + .035f * k, {light, light, light, 255});
    const f32 name = std::clamp(r.w * .066f, 27.f, 46.f), small = std::clamp(r.w * .033f, 20.f, 25.f), row = small * 1.36f; const TextStyle line = mt(Font::Medium, small, can ? rgba(0xE4E8E6) : pal::dim, -1, .9f); auto rows = text_wrap(line, w, q.line); if (rows.size() > 3) rows.resize(3);
    const std::string foot = !q.here ? "Not on this PC yet. Join a friend who has it, then you can get it there." : best > 0 ? strf(q.climb ? "Best level: %d" : "Best wave: %d", best) : "Not played yet"; const TextStyle fs = mt(Font::Medium, small, !q.here ? pal::amber : best > 0 ? pal::amber : pal::soft, -1, .9f); auto foots = text_wrap(fs, w - (q.here && best > 0 ? small * 1.5f : 0), foot);
    const f32 text_h = name * 1.25f + rows.size() * row + 12 + foots.size() * row, from = r.y + r.h - pad - text_h; const f32 top = std::max(r.y, from - 110); grad_v(d, {r.x, top, r.w, from + 20 - top}, rgba(0x040506, 0), rgba(0x040506, .80f)); ui_rect(d, {r.x, from + 20, r.w, r.y + r.h - from - 20}, rgba(0x040506, .80f));
    f32 y = from + name * .5f; { TextStyle t = mt(Font::Bold, name, can ? pal::white : pal::soft, -1, .9f); if (const f32 full = text_w(t, q.name); full > w) t.size *= w / full * .985f; text_mid(d, t, {r.x + pad, y}, q.name); } y = from + name * 1.25f + row * .5f;
    for (auto& s : rows) { text_mid(d, line, {r.x + pad, y}, s); y += row; } y += 12; f32 x = r.x + pad; if (q.here && best > 0) { icon(d, "star", around({x + small * .5f, y - 1}, small, small), pal::amber); x += small * 1.5f; } for (auto& s : foots) { text_mid(d, fs, {x, y}, s); y += row; }
    if (tag) { const TextStyle t = mt(Font::Bold, 20, pal::ink, 0, 0); const f32 tw = text_w(t, tag) + 28; ui_rect(d, {r.x + pad, r.y + pad, tw, 34}, pal::amber); text_mid(d, t, {r.x + pad + tw * .5f, r.y + pad + 17}, tag); }
    frame(d, r, 0, 1 + 2 * k, mix(rgba(0xffffff, can ? .28f : .12f), pal::amber, k)); return h.clicked;
}
void maps_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d) {
    const auto& all = ui_env().maps; const bool lobby = m.maps_for == MAPS_LOBBY; dim_screen(d, 1); head(m, d, lobby ? "CHANGE MAP" : m.maps_for == MAPS_HOST ? "HOST CO-OP" : "PLAY SOLO", lobby ? "Everybody comes along." : "Choose a map.");
    constexpr f32 TOP = 186, GAP = 26; const f32 W = std::min(d.width - 200, 2320.f), H = 764; const int n = (int)all.size(); vec2 size{}; const int cols = columns(n, W, H, GAP, size), lines = (n + cols - 1) / std::max(1, cols); const f32 y0 = TOP + (H - lines * size.y - (lines - 1) * GAP) * .5f * .6f, show = ease_out(m.age / .3f);
    const UiMap* go = nullptr; Group g(d); for (int i = 0; i < n; i++) {
        const int line = i / cols, here = std::min(cols, n - line * cols); const f32 x0 = d.width * .5f - (here * size.x + (here - 1) * GAP) * .5f; const Rect r{x0 + (i % cols) * (size.x + GAP), y0 + line * (size.y + GAP), size.x, size.y};
        if (map_card(m, r, all[(size_t)i], best_on(cfg, all[(size_t)i].id), lobby && ui_env().map && ui_env().map->card.id == all[(size_t)i].id ? "THIS ONE" : nullptr, all[(size_t)i].here)) go = &all[(size_t)i];
    }
    g.end({d.width * .5f, 560}, 1, {0, 14 * (1 - show)}, show); f32 x = 112; const bool back = foot(m, d, x, "back", "Esc", "Back") || in.back;
    if (go) {
        const bool same = lobby && ui_env().map && ui_env().map->card.id == go->id; if (cfg.map != go->id) { cfg.map = go->id; m.out.save = true; }
        if (m.maps_for == MAPS_HOST) menu_go(m, Screen::Host); else if (same) menu_go(m, m.maps_from); else if (lobby || go->climb) { m.out.act = lobby ? MenuAct::SetMap : MenuAct::Solo; m.out.map = go->id; } else start_page_open(m, START_SOLO, go->id, cfg);
    } else if (back) menu_go(m, m.maps_from);
}
} // namespace bf
