// Black Friday - the card on the Join screen that brings a newer version of the game from the host. Every word comes from the app (session/update.cpp); this draws it and says which button was clicked.
#include "ui/menu.h"
namespace bf {
void update_question(MenuState& m, bool back, UiDrawList& d) {         // called by rooms_question() between begin() and end() of m.dlg
    UiEnv& e = ui_env(); const UiUpdate& u = e.update; Gui& g = m.dlg; const f32 W = 900; const TextStyle s = num_style(mt(Font::Medium, 24, pal::soft)); std::string title = u.title, text = u.text;
    if (u.warn) { const size_t cut = first_sentence(title); text = title.substr(std::min(cut + 1, title.size())); title.resize(cut); }                 // a message: what has happened is the title, what to do stands below
    const bool bar = u.bar >= 0, buttons = u.yes || u.no; const f32 line_h = u.line.empty() ? 0 : 46, bar_h = bar ? 44 : 0; const Rect b = message_card(d, W, line_h + bar_h + (buttons ? 66 + (line_h + bar_h > 0 ? 20 : 0) : 0), title, {}, text, u.warn); f32 y = b.y;
    if (bar) {
        const Rect r{b.x + 30, y + 6, b.w - 60, 14}; const f32 k = g.soft(ID("bar"), sat(u.bar), 9); ui_round(d, r, 7, rgba(0x000000, .55f)); frame(d, r, 7, 1, rgba(0xffffff, .22f));
        if (k > .004f) ui_round(d, {r.x, r.y, std::max(r.h, r.w * k), r.h}, 7, pal::amber);
        y += bar_h;
    }
    if (!u.line.empty()) { const f32 turn = u.busy ? 44 : 0, w = std::min(text_w(s, u.line), b.w - 60 - turn), x = b.x + (b.w - w - turn) * .5f; if (u.busy) spinner(d, {x + 14, y + 18}, 14, m.time, pal::amber); text_fit(d, s, {x + turn, y + 18}, w + 1, u.line); }
    const f32 by = b.y + b.h - 66; bool yes = false, no = back && u.no;
    if (u.yes && u.no) { const f32 w = (b.w - 20) * .5f; yes = button(g, ID("main"), {b.x, by, w, 66}, u.yes, Look::Primary, true, {}, 27); no |= button(g, ID("no"), {b.x + w + 20, by, w, 66}, u.no, Look::Plain, true, {}, 27); }
    else if (u.no) no |= button(g, ID("no"), {b.x + b.w * .5f - 150, by, 300, 66}, u.no, Look::Plain, true, {}, 27);
    if (yes) m.out.act = MenuAct::UpdateYes; else if (no) { m.out.act = MenuAct::UpdateNo; e.backs++; }
}
} // namespace bf
