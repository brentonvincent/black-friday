// Black Friday - widgets for menus and shop screens: focus, buttons, sliders, text fields, lists, and the drawn logos.
#include "ui/kit.h"
namespace bf {
void Gui::begin(UiDrawList& dl, const UiInput& input, f32 step) {
    d = &dl; dt = clampf(step, 0, .1f); time += dt; caret_t += dt; took = 0; in = active ? input : UiInput{}; if (!active) in.mouse = {-1e4f, -1e4f};
    last_items.swap(items); items.clear(); set_scale(dl);
    moved = last_mouse.x >= 0 && (std::fabs(in.mouse.x - last_mouse.x) > .5f || std::fabs(in.mouse.y - last_mouse.y) > .5f); last_mouse = in.mouse; if (moved || in.pressed) key_mode = false;
    if (bind_id && in.pressed) { bool on = false; for (auto& i : last_items) on |= i.id == bind_id && i.r.has(in.mouse); if (!on) bind_id = 0; }      // a place waits for its key, and he clicks beside it: he wants that other thing, not the left button of the mouse
    bool any = in.up || in.down_key || in.left || in.right; if (any || in.enter) key_mode = true;
    if (!active || typing()) return;
    vec2 dir{(f32)in.right - (f32)in.left, (f32)in.down_key - (f32)in.up}; const Item* cur = nullptr; for (auto& i : last_items) if (i.id == focus) cur = &i;
    if (!cur || !cur->enabled) { if (any || in.enter) { bool lost = !cur; for (auto& i : last_items) if (i.enabled) { focus = i.id; break; } if (lost) in.enter = false; } return; }        // nothing chosen yet: the first key press only shows the highlight
    if ((dir.x == 0 && dir.y == 0) || (dir.y == 0 && cur->sideways)) return;
    // nearest widget in that direction: distance along the way plus a penalty for being off to the side
    vec2 a = mid(cur->r); f32 best = 1e9f; int to = 0;
    for (auto& i : last_items) { if (i.id == focus || !i.enabled) continue; const Rect &p = cur->r, &q = i.r; vec2 b = mid(q); f32 along, side;
        if (dir.y != 0) { along = (b.y - a.y) * dir.y; side = std::max({0.f, q.x - (p.x + p.w), p.x - (q.x + q.w)}) + std::fabs(b.x - a.x) * .05f; if ((dir.y > 0 ? q.y - p.y - p.h * .5f : p.y - q.y - q.h * .5f) < -.01f) continue; }
        else { along = (b.x - a.x) * dir.x; const f32 gap = std::max({0.f, q.y - (p.y + p.h), p.y - (q.y + q.h)}); side = gap + std::fabs(b.y - a.y) * .05f; if (gap > 0) along += 4000;       /* left and right stay on the shelf as long as there is something on it, however wide the next one is */ if ((dir.x > 0 ? q.x - p.x - p.w * .5f : p.x - q.x - q.w * .5f) < -.01f) continue; if (side > 60) continue; }
        f32 cost = along + side * 3.f; if (along > .5f && cost < best) { best = cost; to = i.id; } }
    if (to) focus = to;
}
void Gui::end() { if (in.released) down_on = 0; if (took) ui_env().clicks++; if (focus != last_focus && focus && !took) ui_env().moves++; last_focus = focus; }
f32 Gui::soft(int id, f32 target, f32 speed) { auto [it, fresh] = smooth.try_emplace(id, target); if (!fresh) { it->second = damp(it->second, target, speed, dt); if (std::fabs(it->second - target) < .002f) it->second = target; } return it->second; }
Gui::Hit Gui::item(int id, Rect r, bool enabled) {
    items.push_back({id, r, enabled, false, within.w > 0, within.w > 0 && !within.has(mid(r))}); Hit h; h.hover = active && !key_mode && r.has(in.mouse) && !bind_id && (within.w <= 0 || within.has(in.mouse));
    if (h.hover && enabled && (moved || in.pressed)) focus = id;
    if (h.hover && in.pressed) down_on = id;
    h.held = down_on == id && in.down && h.hover; h.focus = focus == id && enabled && active && (key_mode || h.hover);
    if (enabled && active && !typing()) { if (in.released && h.hover && down_on == id) h.clicked = true; if (focus == id && in.enter) h.clicked = true; }
    if (h.clicked) took = id;
    h.heat = soft(id, h.focus ? 1.f : 0.f, 18); return h;
}

// ---- widgets ----
static TextStyle st(Font f, f32 size, Color c, int align = -1, f32 shadow = .5f) { TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return t; }
bool button(Gui& g, int id, Rect r, std::string_view label, Look look, bool enabled, std::string_view ico, f32 size) {
    auto h = g.item(id, r, enabled); UiDrawList& d = *g.d; f32 k = h.heat; if (h.held) r = inset(r, 1.f); if (size <= 0) size = std::min(30.f, r.h * .46f);
    Color ink = pal::white, base = rgba(0xffffff, .07f), edge = rgba(0xffffff, .20f);
    if (look == Look::Primary) { base = rgba(0xC41A1C, .92f); edge = rgba(0xFF6A5A, .55f); } else if (look == Look::Danger) { base = rgba(0x7A1513, .55f); edge = rgba(0xE5342B, .45f); } else if (look == Look::Quiet) { base = rgba(0xffffff, 0); edge = rgba(0xffffff, .10f); }
    if (!enabled) { base = rgba(0xffffff, .04f); edge = rgba(0xffffff, .10f); ink = pal::faint; }
    ui_round(d, r, 3, base); if (k > .01f) { ui_round(d, r, 3, look == Look::Primary ? rgba(0xFF4A3A, .55f * k) : rgba(0xF2F4F3, .92f * k)); if (look != Look::Primary) ink = mix(ink, pal::ink, k); }
    frame(d, r, 3, 1, mix(edge, rgba(0xffffff, .85f), k));
    TextStyle t = st(Font::Bold, size, ink, 0, look == Look::Primary || k < .5f ? .4f * (1 - k) : 0); vec2 c = mid(r); f32 w = text_w(t, label), iw = ico.empty() ? 0 : size * 1.05f + 10;
    if (!ico.empty()) icon(d, ico, around({c.x - (w + iw) * .5f + size * .52f, c.y}, size * 1.05f, size * 1.05f), ink);
    text_fit(d, t, {c.x + iw * .5f, c.y}, r.w - 16 - iw, label); return h.clicked;
}
// Settings rows: label on the left, control on the right 46 % of the row, a hairline between rows.
static Rect control_part(Rect row) { return {row.x + row.w * .54f, row.y, row.w * .46f, row.h}; }
static Gui::Hit row_base(Gui& g, int id, Rect row, std::string_view label, std::string_view note, bool enabled) {
    auto h = g.item(id, row, enabled); UiDrawList& d = *g.d; ui_rect(d, {row.x, row.y + row.h - px_size(), row.w, px_size()}, rgba(0xffffff, .09f));
    if (h.heat > .01f) { grad_h(d, row, rgba(0xffffff, .10f * h.heat), rgba(0xffffff, .03f * h.heat)); ui_rect(d, {row.x, row.y, 3, row.h}, fade(pal::amber, h.heat)); }
    Color c = enabled ? mix(pal::soft, pal::white, h.heat) : pal::faint; f32 y = row.y + row.h * .5f;
    if (note.empty()) text_fit(d, st(Font::Medium, 23, c), {row.x + 18, y}, row.w * .5f, label);
    else { text_fit(d, st(Font::Medium, 23, c), {row.x + 18, y - 10}, row.w * .5f, label); text_fit(d, st(Font::Regular, 16.5f, pal::dim), {row.x + 18, y + 13}, row.w * .5f, note); }
    return h;
}
bool toggle(Gui& g, int id, Rect row, std::string_view label, bool& v, std::string_view note) {
    auto h = row_base(g, id, row, label, note, true); UiDrawList& d = *g.d; bool ch = false; if (h.clicked || (h.focus && ((g.in.left && v) || (g.in.right && !v)))) { v = !v; ch = true; }
    f32 k = g.soft(id ^ 0x5bd1, v ? 1.f : 0.f, 20); Rect c = control_part(row), r{c.x + c.w - 18 - 62, row.y + row.h * .5f - 14, 62, 28};
    ui_round(d, r, 14, mix(rgba(0xffffff, .12f), fade(pal::amber, .95f), k)); frame(d, r, 14, 1, rgba(0xffffff, .25f)); vec2 o{r.x + 14 + 34 * k, r.y + 14}; ui_round(d, around(o, 20, 20), 10, mix(pal::soft, pal::ink, k));
    text_mid(d, st(Font::Medium, 21, v ? pal::white : pal::dim, 1), {r.x - 14, row.y + row.h * .5f}, v ? "On" : "Off"); return ch;
}
bool slider(Gui& g, int id, Rect row, std::string_view label, f32& v, f32 lo, f32 hi, f32 step, std::string_view shown, std::string_view note) {
    auto h = row_base(g, id, row, label, note, true); UiDrawList& d = *g.d; Rect c = control_part(row); f32 vw = 86, y = row.y + row.h * .5f; Rect t{c.x + 10, y - 3, c.w - vw - 38, 6}; f32 old = v;
    auto snap = [&](f32 x) { return clampf(lo + std::round((x - lo) / step) * step, lo, hi); };
    if (g.active && g.down_on == id && g.in.down && g.last_mouse.x > t.x - 40) v = snap(lo + (hi - lo) * sat((g.in.mouse.x - t.x) / t.w));
    if (h.focus && g.key_mode) { if (g.in.left) v = snap(v - step); if (g.in.right) v = snap(v + step); }
    f32 k = sat((v - lo) / (hi - lo)); ui_round(d, t, 3, rgba(0xffffff, .16f)); ui_round(d, {t.x, t.y, std::max(6.f, t.w * k), t.h}, 3, mix(pal::soft, pal::amber, .35f + .65f * h.heat)); vec2 o{t.x + t.w * k, y}; f32 r = 9 + 2 * h.heat;
    soft_dot(d, {o.x, o.y + 2}, r * 1.7f, rgba(0, .55f)); ui_round(d, around(o, r * 2, r * 2), r, pal::white); TextStyle n = st(Font::Medium, 21, pal::white, 1); n.tab = true; text_mid(d, n, {row.x + row.w - 18, y}, shown); return v != old;
}
bool choice(Gui& g, int id, Rect row, std::string_view label, int& v, std::span<const std::string> o, std::string_view note, bool enabled) {
    auto h = row_base(g, id, row, label, note, enabled); UiDrawList& d = *g.d; Rect c = control_part(row); int n = (int)o.size(), old = v; f32 y = row.y + row.h * .5f; if (!n) return false; v = std::clamp(v, 0, n - 1);
    Rect l{c.x + 4, row.y + 6, 34, row.h - 12}, r{c.x + c.w - 18 - 34, row.y + 6, 34, row.h - 12};
    if (h.clicked) { if (!g.key_mode && l.has(g.in.mouse)) v = std::max(0, v - 1); else if (!g.key_mode && r.has(g.in.mouse)) v = std::min(n - 1, v + 1); else v = (v + 1) % n; }
    if (h.focus && g.key_mode) { if (g.in.left) v = std::max(0, v - 1); if (g.in.right) v = std::min(n - 1, v + 1); }
    auto arrow = [&](Rect b, f32 s, bool on) { vec2 m = mid(b); bool hot = h.hover && b.has(g.in.mouse); Color k = !enabled || !on ? rgba(0xffffff, .14f) : hot ? pal::amber : mix(pal::dim, pal::white, h.heat); const vec2 p[3] = {{m.x + 5 * s, m.y - 8}, {m.x - 5 * s, m.y}, {m.x + 5 * s, m.y + 8}}; ui_line(d, p[0], p[1], 2.4f, k); ui_line(d, p[1], p[2], 2.4f, k); };
    arrow(l, 1, v > 0); arrow(r, -1, v < n - 1); f32 x = (l.x + l.w + r.x) * .5f; text_fit(d, st(Font::Medium, 22, enabled ? pal::white : pal::faint, 0), {x, n > 1 && n <= 12 ? y - 5 : y}, r.x - l.x - l.w - 8, o[(size_t)v]);
    if (n > 1 && n <= 12) { f32 w = std::min(22.f, (r.x - l.x - l.w - 20) / n - 4), tw = n * (w + 4) - 4; for (int i = 0; i < n; i++) ui_rect(d, {x - tw * .5f + i * (w + 4), y + 13, w, 2.5f}, i == v ? (enabled ? pal::amber : pal::faint) : rgba(0xffffff, .18f)); }
    return v != old;
}
bool text_field(Gui& g, int id, Rect r, std::string& v, size_t max_bytes, const TextStyle& t, std::string_view hint, bool (*allowed)(u32)) {
    auto h = g.item(id, r); UiDrawList& d = *g.d; bool mine = g.text_id == id, done = false;
    if (h.clicked && !mine) { g.text_id = id; g.caret_t = 0; mine = true; } else if (mine && g.in.pressed && !r.has(g.in.mouse)) { g.text_id = 0; mine = false; } else if (mine && g.active) {
        for (int k : g.in.keys_pressed) if (k == 42 && !v.empty()) { do v.pop_back(); while (!v.empty() && ((u8)v.back() & 0xC0) == 0x80); if (!v.empty() && (u8)v.back() >= 0xC0) v.pop_back(); g.caret_t = 0; }
        for (size_t i = 0; i < g.in.text.size();) { u8 c = (u8)g.in.text[i]; size_t n = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4; if (i + n > g.in.text.size()) break; if (c >= 32 && c != 127 && v.size() + n <= max_bytes && (!allowed || allowed(n == 1 ? c : 0x100))) v.append(g.in.text, i, n); i += n; g.caret_t = 0; }
        if (g.in.enter) { done = true; g.text_id = 0; g.took = id; } if (g.in.back) { g.text_id = 0; g.in.back = false; }
    }
    ui_round(d, r, 3, rgba(0x000000, .45f)); frame(d, r, 3, mine ? 2.f : 1.f, mine ? pal::amber : mix(rgba(0xffffff, .22f), rgba(0xffffff, .8f), h.heat));
    vec2 p{t.align == 0 ? r.x + r.w * .5f : r.x + 18, r.y + r.h * .5f}; f32 w = 0; { ClipTo c(d, inset(r, 6, 2)); if (v.empty() && !mine) text_mid(d, t.c(pal::faint), p, hint); else w = text_mid(d, t, p, v); }
    if (mine && std::fmod(g.caret_t, 1.1f) < .6f) { f32 x = t.align == 0 ? p.x + w * .5f + 4 : p.x + w + 3; ui_rect(d, {x, r.y + r.h * .5f - t.size * .42f, 2.5f, t.size * .84f}, pal::amber); }
    return done;
}
void scroll_update(Gui& g, Scroll& s, Rect view, f32 content) {
    s.view = view; s.content = content; f32 top = std::max(0.f, content - view.h); if (g.active && view.has(g.in.mouse) && g.in.wheel != 0 && !g.bind_id) s.want -= g.in.wheel * 96.f;
    Rect bar{view.x + view.w - 2, view.y, 18, view.h}; if (top > 0 && g.active && g.in.pressed && bar.has(g.in.mouse)) g.down_on = ID("scrollbar"); if (g.down_on == ID("scrollbar") && g.in.down) s.want = s.y = top * sat((g.in.mouse.y - view.y - 30) / std::max(1.f, view.h - 60));
    s.want = clampf(s.want, 0, top); s.y = damp(s.y, s.want, 20, g.dt); if (std::fabs(s.y - s.want) < .3f) s.y = s.want; s.y = clampf(s.y, 0, top);
}
void scroll_show(Scroll& s, f32 top, f32 bottom) { if (top < s.want + 30) s.want = std::max(0.f, top - 30); if (bottom > s.want + s.view.h - 30) s.want = std::min(std::max(0.f, s.content - s.view.h), bottom - s.view.h + 30); }
void scroll_bar(Gui& g, const Scroll& s) {
    if (s.content <= s.view.h + 1) return;
    Rect t{s.view.x + s.view.w + 5, s.view.y, 5, s.view.h}; f32 k = s.view.h / s.content, h = std::max(40.f, t.h * k), y = t.y + (t.h - h) * sat(s.y / (s.content - s.view.h)); ui_round(*g.d, t, 2.5f, rgba(0xffffff, .10f)); ui_round(*g.d, {t.x, y, t.w, h}, 2.5f, rgba(0xffffff, .55f));
}

// ---- logos and shared pieces ----
// Proportions of layout() in art/map/logo.py; one unit = height of the capitals, the tag is 1.581 units high.
f32 value_center_logo_w(f32 h) { return h / 1.5809f * 9.7342f; }
void value_center_logo(UiDrawList& d, vec2 p, f32 h, bool superstore, Color word, Color tag) {
    const f32 u = h / 1.5809f, base = p.y + .489f * u; icon(d, "vc_tag", {p.x, base - 1.2795f * u, 1.1481f * u, 1.5809f * u}, tag); icon(d, "vc_word", {p.x + 1.4481f * u, base - 1.0116f * u, 8.2861f * u, 1.0265f * u}, word);
    if (superstore) icon(d, "vc_super", {p.x + 4.2523f * u, base + .2323f * u, 2.6977f * u, .2412f * u}, word);
}
void barcode(UiDrawList& d, Rect r, Color c, u32 seed) { Rng rng(seed); f32 x = r.x, u = std::max(px_size(), r.w / 116.f); while (x < r.x + r.w - u) { f32 w = u * (f32)rng.irange(1, 3), g = u * (f32)rng.irange(1, 2); if (x + w > r.x + r.w) w = r.x + r.w - x; ui_rect(d, {x, r.y, w, r.h}, c); x += w + g; } }
void title_logo(UiDrawList& d, vec2 c, f32 w, f32 show) {
    if (show <= 0) return;
    Group g(d); TexId art = ui_tex("ui/logo_title");
    if (art) { vec2 s = gfx_texture_size(art); f32 h = s.x > 0 ? w * s.y / s.x : w * .5f; ui_image(d, art, {c.x - w * .5f, c.y - h * .5f, w, h}); }
    else {                                                  // our own letters, leaning, until the painted logo is there
        f32 q = w / 1000.f; TextStyle t; t.font = Font::Display; t.size = 238 * q; t.align = 0; t.slant = .24f; t.shadow = .8f; t.snap = false; t.track = -.012f; t.color = rgba(0xE9E6DF);
        soft_box(d, around({c.x, c.y}, 760 * q, 250 * q), 150 * q, rgba(0, .55f));
        vec2 e{c.x + 8 * q, c.y - 196 * q}; f32 R = 104 * q; ui_arc(d, e, R, 6 * q, -.42f * PI, .42f * PI, pal::blood); ui_line(d, {e.x, e.y - R * 1.38f}, {e.x, e.y - R * .74f}, 5 * q, pal::blood); ui_line(d, {e.x - R * 1.42f, e.y}, {e.x - R * .72f, e.y}, 5 * q, pal::blood); ui_line(d, {e.x + R * .72f, e.y}, {e.x + R * 1.42f, e.y}, 5 * q, pal::blood);
        icon(d, "cart", around({e.x - 4 * q, e.y - 2 * q}, 120 * q, 120 * q), pal::blood, .6f); text(d, t, {c.x + 14 * q, c.y - 112 * q}, "BLACK"); t.size = 262 * q; t.color = pal::blood; text(d, t, {c.x - 14 * q, c.y + 66 * q}, "FRIDAY"); barcode(d, {c.x - 116 * q, c.y + 268 * q, 232 * q, 34 * q}, rgba(0xD9D6CF, .85f), 1124);
    }
    g.end(c, 1.f + .05f * (1.f - ease_out(show)), {}, smooth01(show));
}
void dim_screen(UiDrawList& d, f32 k, bool blur) {
    Rect full{-2, -2, d.width + 4, d.height + 4};
    if (blur) { Group g(d); glass(d, full, 0, 0, 0); g.end({}, 1, {}, k); }
    ui_rect(d, full, rgba(0x060808, .58f * k)); grad_v(d, {0, 0, d.width, d.height * .35f}, rgba(0x000000, .45f * k), rgba(0x000000, 0)); grad_v(d, {0, d.height * .6f, d.width, d.height * .4f}, rgba(0x000000, 0), rgba(0x000000, .55f * k));
}
const char* tier_name(int t) { static const char* N[4] = {"", "I", "II", "III"}; return N[std::clamp(t, 0, 3)]; }
// Where the whole name is too long. There is only one kind of helicopter against us, and only one kind of dog that is no robot.
const char* brief_name(const WaveLine& l) { const bool one = l.n == 1; return l.what == WaveLine::Divers ? one ? "Kamikaze" : "Kamikazes" : l.what != WaveLine::All ? line_name(l) : l.t == EnemyType::AttackHeli ? one ? "Helicopter" : "Helicopters" : l.t == EnemyType::Dog ? one ? "Dog" : "Dogs" : enemy_name(l.t, l.n); }
const char* line_icon(const WaveLine& l) { return l.what == WaveLine::Divers ? "en_kamikaze" : l.what == WaveLine::Rushers ? "en_maniac" : l.what == WaveLine::Bombs ? "en_bomber" : enemy_icon(l.t); }
const char* enemy_icon(EnemyType t) { static const char* N[(int)EnemyType::COUNT] = {"en_looter", "en_assault", "en_specialist", "en_marksman", "en_riot", "en_heavy", "en_handler", "en_dog", "en_robodog", "en_drone", "en_para", "en_jugg", "icon_gunheli", "icon_tank", "icon_sentry"}; return N[std::clamp((int)t, 0, (int)EnemyType::COUNT - 1)]; }
} // namespace bf
