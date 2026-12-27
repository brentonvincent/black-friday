// Black Friday - shared by menu_settings.cpp (the frame around all pages, PICTURE, SOUND, DISPLAY, GAME) and menu_controls.cpp (CONTROLS, CONTROLLER). Private to src/ui.
#pragma once
#include "ui/menu.h"
namespace bf {
constexpr int TABS = TAB_GAME + 1;
// One page while it is drawn: rows from top to bottom in a scrolled list, and the words about the highlighted one for the panel beside it.
struct Page {
    MenuState& m; Settings& cfg; const UiInput& in; UiDrawList& d; Gui& g; Rect inner; f32 y0, y; std::string title, info; bool changed = false, sliding = false, choosing = false; int marked = 0;      // choosing: the list of actions for a button was open already when this frame began. marked: the button of the controller that is highlighted. inner: where the rows stand, y0: top of the first one with the scrolling in it, y: top of the next one
    Rect next(f32 h = 56) { const Rect r{inner.x, y, inner.w, h}; y += h; return r; }
    void group(std::string_view t) { y += y == y0 ? 6.f : 20.f; text_mid(d, mt(Font::Medium, 18.5f, pal::amber), {inner.x + 18, y + 12}, t); y += 32; }
    void tell(int id, Rect r, std::string_view head, std::string_view text) { if (g.focus != id || m.pad_try > 0) return; title = head; info = text; if (g.key_mode) scroll_show(m.list, r.y - y0, r.y + r.h - y0); }
    void show(Rect r) { if (g.key_mode) scroll_show(m.list, r.y - y0, r.y + r.h - y0); }
    void flag(const char* id, const char* label, bool& v, std::string_view text) { const Rect r = next(); if (toggle(g, ID(id), r, label, v)) changed = true; g.keep_sideways(); tell(ID(id), r, label, text); }
    void slide(const char* id, const char* label, f32& v, f32 lo, f32 hi, f32 step, std::string_view shown, std::string_view text, bool on = true, std::string_view note = {}) { const Rect r = next(); Group part(d); if (slider(g, ID(id), r, label, v, lo, hi, step, shown, note)) changed = true; g.keep_sideways(); part.end({}, 1, {}, on ? 1.f : .38f); if (g.down_on == ID(id)) sliding = true; tell(ID(id), r, label, text); }
    int pick(const char* id, const char* label, int v, std::span<const std::string> o, std::string_view text, bool on = true) { const Rect r = next(); const int old = v; choice(g, ID(id), r, label, v, o, {}, on); g.keep_sideways(); tell(ID(id), r, label, text); if (v != old) changed = true; return v; }
    Rect own(int id, const char* label, std::string_view text) { const Rect r = next(); ui_rect(d, {r.x, r.y + r.h - px_size(), r.w, px_size()}, rgba(0xffffff, .09f)); text_mid(d, mt(Font::Medium, 23, g.focus == id ? pal::white : pal::soft), {r.x + 18, r.y + 28}, label); tell(id, r, label, text); return {r.x + r.w * .54f, r.y + 7, r.w * .46f - 18, 42}; }      // a row with something of its own on the right: the place for it
};
void controls_page(Page& p); void controls_parts(Page& p, Rect view); void controls_back(MenuState& m, Settings& cfg);      // parts: the three words above the list, view = the whole box. back: only this page as it came
void controller_page(Page& p); void controller_side(Page& p, Rect r); void controller_back(MenuState& m, Settings& cfg);      // side: the lower part of the panel beside it, the live sticks or the list of actions for one button
} // namespace bf
