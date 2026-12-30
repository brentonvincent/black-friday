// Black Friday - Settings, the HUD styles at full size: a match that plays by itself in a frame with the proportions of the screen, the HUD in front of it exactly as in a game, only smaller.
// Left and right flip through the styles, up and down through three moments, I or X shows all of it or only what is needed. Whatever is on the screen is the choice, there is nothing to confirm.
#include "ui/menu.h"
namespace bf {
static constexpr f32 SHARE = .8f; static constexpr const char* MOMENT[DEMO_SCENES] = {"In a fight", "Helping a friend", "Between two waves"};
static void chevron(UiDrawList& d, vec2 c, f32 dir, f32 heat) {
    const Color k = mix(rgba(0xffffff, .62f), pal::white, heat); const f32 h = 22 + 3 * heat, w = 11 + 2 * heat; if (heat > .01f) soft_dot(d, c, 62, rgba(0xffffff, .10f * heat)); ui_line(d, {c.x - w * .5f * dir, c.y - h}, {c.x + w * .5f * dir, c.y}, 4, k); ui_line(d, {c.x + w * .5f * dir, c.y}, {c.x - w * .5f * dir, c.y + h}, 4, k);
}
static void key_hint(UiDrawList& d, f32& right, f32 y, std::string_view what, std::initializer_list<const char*> keys) {        // from right to left: label, then its keys in front of it
    const TextStyle t = mt(Font::Medium, 21, pal::soft, 1); text_mid(d, t, {right, y}, what); right -= text_w(t, what) + 12; for (auto k = keys.end(); k != keys.begin();) { --k; const f32 w = hint_cap(nullptr, {}, *k); hint_cap(&d, {right - w, y}, *k); right -= w + 5; } right -= 30;
}
void styles_page(MenuState& m, const Sim* s, Settings& cfg, const UiInput& in, UiDrawList& d) {
    Gui& g = m.g; const f32 W = d.width, H = d.height, x = W * .5f, out = (1 - SHARE) * .5f; const Rect box{W * out, H * out, W * SHARE, H * SHARE}; m.look_t += g.dt; if (!m.demo) m.demo = hud_demo_create(); const int was = cfg.hud_style, scene_was = m.look_scene;
    int style = std::min<int>(cfg.hud_style, HUD_STYLES - 1); style = (style + m.look_x + HUD_STYLES) % HUD_STYLES; m.look_scene = (m.look_scene + m.look_y + DEMO_SCENES) % DEMO_SCENES;
    // around the box
    const MapData* map = s && s->wave.phase != Phase::Lobby ? nullptr : ui_env().map; const Color night = rgba(0x050708, map ? .80f : .93f); for (Rect r : {Rect{-2, -2, W + 4, box.y + 2}, Rect{-2, box.y + box.h, W + 4, H - box.y - box.h + 2}, Rect{-2, box.y, box.x + 2, box.h}, Rect{box.x + box.w, box.y, W - box.x - box.w + 2, box.h}}) ui_rect(d, r, night);
    // the names of all of them; what you see is what you have chosen
    TextStyle t = mt(Font::Medium, 25); f32 all = 0, gap = 44; f32 w[HUD_STYLES]; for (int i = 0; i < HUD_STYLES; i++) all += (w[i] = text_w(t, hud_style_name(i))) + gap; const f32 fit = std::min(1.f, (W - 90) / all); t.size *= fit; f32 l = x - (all * fit - gap * fit) * .5f; const f32 ny = box.y * .5f;
    for (int i = 0; i < HUD_STYLES; i++) { const f32 iw = w[i] * fit, pad = gap * fit * .5f; auto h = g.item(ID("style", i), {l - pad, ny - 30, iw + 2 * pad, 60}); if (h.clicked) style = i; const f32 on = g.soft(ID("on", i), style == i ? 1.f : 0.f, 16); TextStyle n = t; n.color = mix(mix(rgba(0x9BA3A0), pal::white, h.heat), pal::white, on); text_mid(d, n, {l, ny}, hud_style_name(i)); if (on > .01f) ui_rect(d, {l + iw * .5f * (1 - on), ny + 25, iw * on, 3}, fade(pal::blood, on)); l += iw + gap * fit; }
    for (int i = 0; i < 2; i++) { const f32 side = i ? 1.f : -1.f; const vec2 c{i ? W - box.x * .5f : box.x * .5f, H * .5f}; auto h = g.item(ID("flip", i), around(c, box.x * .84f, 220)); if (h.clicked) style = (style + (i ? 1 : HUD_STYLES - 1)) % HUD_STYLES; chevron(d, c, side, h.heat); }
    // under it: what this style is about, and which moment runs
    const f32 y = box.y + box.h, foot_y = H - 34; text_mid(d, mt(Font::Regular, 23, pal::white, 0), {x, y + 30}, hud_style_text(style));
    TextStyle q = mt(Font::Medium, 21); f32 mw = 0; for (auto* n : MOMENT) mw += text_w(q, n) + 40; f32 mx = x - mw * .5f + 20; for (int i = 0; i < DEMO_SCENES; i++) { const f32 iw = text_w(q, MOMENT[i]); auto h = g.item(ID("moment", i), {mx - 20, foot_y - 20, iw + 40, 40}); if (h.clicked) m.look_scene = i; const bool on = m.look_scene == i; text_mid(d, q.c(on ? pal::amber : mix(pal::dim, pal::white, h.heat)), {mx, foot_y}, MOMENT[i]); mx += iw + 40; }
    // all of it, or only what you need: the same choice as in the settings, for the style in the picture. "Everything" always shows all
    { static constexpr const char* WHAT[2] = {"All of it", "Only what you need"}; const bool fixed = style == HUD_FULL, calm = !fixed && !cfg.hud_info; const std::string key = key_label(ui_env().pad ? PAD_THIRD : key1_for(cfg, "info")); bool flip = false; for (int k : g.in.keys_pressed) flip |= ui_env().pad ? k == PAD_THIRD : key_is(cfg, "info", k);
      const f32 cap = key.empty() || fixed ? 0.f : key_cap_w(key, 28) + 14, w0 = text_w(q, WHAT[0]), whole = cap + w0 + 40 + text_w(q, WHAT[1]); f32 ix = W > 1500 ? 60 + hint_cap(nullptr, {}, "Esc") + 12 + text_w(mt(Font::Medium, 23), "Back") + 60 : W - 60 - whole; if (cap > 0) key_cap(d, {ix + (cap - 14) * .5f, foot_y}, key, 28); ix += cap;
      for (int i = 0; i < 2; i++) { const f32 iw = text_w(q, WHAT[i]); auto h = g.item(ID("shown", i), {ix - 14, foot_y - 20, iw + 28, 40}, !fixed); flip |= h.clicked && calm != (i == 1); text_mid(d, q.c(calm == (i == 1) ? fixed ? pal::soft : pal::amber : fixed ? pal::faint : mix(pal::dim, pal::white, h.heat)), {ix, foot_y}, WHAT[i]); ix += iw + 40; }
      if (flip && !fixed) { cfg.hud_info = !cfg.hud_info; m.dirty = true; ui_env().moves++; } }
    if (W > 1500) { f32 right = W - 60; key_hint(d, right, foot_y, "Moment", {"Up", "Down"}); key_hint(d, right, foot_y, "Style", {"Left", "Right"}); }
    bool leave = in.enter; { TextStyle b = mt(Font::Medium, 23); const f32 kw = hint_cap(nullptr, {}, "Esc") + 12, bw = kw + text_w(b, "Back"); auto h = g.item(ID("back"), {48, foot_y - 24, bw + 24, 48}); if (h.heat > .01f) ui_round(d, {48, foot_y - 24, bw + 24, 48}, 3, rgba(0xffffff, .12f * h.heat)); hint_cap(&d, {60, foot_y}, "Esc"); text_mid(d, b.c(mix(pal::soft, pal::white, h.heat)), {60 + kw, foot_y}, "Back"); leave |= h.clicked; }
    // the match itself, or a picture when there is no 3D scene to be had (in the middle of a match, or no map)
    f32 dark = 0; { ClipTo clip(d, box); if (map) dark = hud_demo_play(*m.demo, *map, m.look_scene, style, cfg, box, SHARE, g.dt, d); else { hud_demo_draw(*m.demo, m.look_scene, style, cfg, box, g.dt, d); dark = 1 - smooth01(m.look_t / .2f); } } if (dark > 0) ui_rect(d, box, rgba(0x050708, dark)); frame(d, {box.x - 1, box.y - 1, box.w + 2, box.h + 2}, 0, 1.5f, rgba(0xffffff, .34f));
    if (style != was) { cfg.hud_style = (u8)style; m.dirty = true; } if (style != was || m.look_scene != scene_was) ui_env().moves++;
    if (m.dirty && m.out.act == MenuAct::None) { m.dirty = false; m.out.act = MenuAct::Apply; }
    if (leave || (in.back && g.in.back)) { m.look = false; m.demo.reset(); ui_env().stage = {}; ui_env().backs++; g.focus_on(ID("look")); }
}
void styles_box(MenuState& m, Settings& cfg, Rect r, UiDrawList& d) {
    if (!m.demo) m.demo = hud_demo_create();
    if (m.g.key_mode && m.g.in.right && m.g.last_focus == ID("look")) m.g.focus_on(ID("lookpic"));      /* the way over there with keys or a controller: from the button that does the same */
    auto h = m.g.item(ID("lookpic"), r); { ClipTo clip(d, r); hud_demo_draw(*m.demo, DEMO_FIGHT, std::min<int>(cfg.hud_style, HUD_STYLES - 1), cfg, r, m.g.dt, d); } frame(d, r, 0, 1, mix(rgba(0xffffff, .30f), rgba(0xffffff, .9f), h.heat));
    if (h.clicked) styles_open(m);
}
void styles_open(MenuState& m) { m.look = true; m.look_t = 0; m.look_scene = 0; m.g.focus = 0; m.demo = hud_demo_create(); }
} // namespace bf
