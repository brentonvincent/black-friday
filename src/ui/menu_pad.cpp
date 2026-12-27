// Black Friday - the controller in the menus: the card that asks whether to use one that was found, and the line when it goes missing.
// Until somebody says yes on that card, or in Settings, a controller moves nothing at all: people who play with mouse and keyboard never notice that one lies in the drawer.
#include "ui/menu.h"
namespace bf {
static bool asks(const MenuState& m) { return m.now != Screen::Title && m.now != Screen::Loading && m.now != Screen::None && !m.ask && !m.look && !m.g.typing(); }      // never in the middle of a word somebody is typing
void pad_watch(MenuState& m, Settings& cfg, UiInput& in) {
    const UiEnv& e = ui_env(); m.pad_lost += m.g.dt;
    if (e.pad_found != m.pad_was) { m.pad_was = e.pad_found; if (e.pad_found) { m.pad_want = m.time > 2; m.pad_lost = 99; } else { m.pad_no = m.pad_want = false; if (cfg.pad) m.pad_lost = 0; if (m.ask == ASK_PAD) m.ask = 0; } }      // one that was connected all along is asked about when somebody presses a button on it
    if (cfg.pad || !e.pad_found) { m.pad_want = false; if (m.ask == ASK_PAD) m.ask = 0; return; }
    if (m.now == Screen::Settings && m.tab == TAB_CONTROLLER) { m.pad_want = false; return; }      // the switch is on that page already, and the buttons can be tried without it
    const bool touched = std::any_of(in.keys_pressed.begin(), in.keys_pressed.end(), [](int k) { return k >= CODE_PAD && k < CODE_PAD_LS; }); m.pad_want |= touched && !m.pad_no && m.ask != ASK_PAD;      // a button. A worn stick moves by itself and must not open the card
    if (m.pad_want && asks(m)) { m.pad_want = false; m.ask = ASK_PAD; m.dlg.items.clear(); m.dlg.focus = ID("yes"); m.dlg.text_id = m.dlg.down_on = 0; in = {}; in.mouse = {-1e4f, -1e4f}; }
}
void pad_question(MenuState& m, Settings& cfg, const UiInput& input, f32 dt, UiDrawList& d) {
    // The controller is not switched on yet, so its buttons are read here: it is the one thing they are good for.
    UiInput in = input; in.enter |= came(in, PAD_OK); in.back |= came(in, PAD_NO); in.left |= came(in, CODE_PAD + 13) || came(in, CODE_PAD_LS + 2); in.right |= came(in, CODE_PAD + 14) || came(in, CODE_PAD_LS + 3); if (came(in, PAD_OK) || in.left || in.right) m.dlg.key_mode = true;
    Gui& g = m.dlg; ui_rect(d, {-2, -2, d.width + 4, d.height + 4}, rgba(0x000000, .55f)); gui_begin(g, d, in, dt); const Rect b = message_card(d, 780, 66, "Controller found", ui_env().pad_name.empty() ? std::string_view("Controller") : std::string_view(ui_env().pad_name), "Use it? Mouse and keyboard keep working, you can change over at any time.");
    const f32 w = (b.w - 20) * .5f; const Rect y{b.x, b.y, w, 66}, n{b.x + w + 20, b.y, w, 66}; const bool yes = button(g, ID("yes"), y, "Use it", Look::Primary, true, {}, 27), no = button(g, ID("no"), n, "Not now", Look::Plain, true, {}, 27) || in.back;
    for (int i = 0; i < 2; i++) { const std::string k = key_label(i ? PAD_NO : PAD_OK); key_cap(d, {(i ? n : y).x + 22 + key_cap_w(k, 30) * .5f, y.y + 33}, k, 30); } g.end();
    if (yes) { m.ask = 0; cfg.pad = true; m.out.save = true; } else if (no) { m.ask = 0; m.pad_no = true; ui_env().backs++; }      // Settings has the switch, too
}
void pad_lost_line(MenuState& m, UiDrawList& d) {
    const f32 a = smooth01(m.pad_lost / .15f) * (1 - smooth01((m.pad_lost - 4.5f) / .5f)); if (a < .02f) return;
    const TextStyle t = mt(Font::Medium, 24, fade(pal::white, a)); const std::string_view s = "Controller lost. Keyboard and mouse work."; const f32 w = text_w(t, s) + 92; const Rect r{d.width * .5f - w * .5f, 26, w, 54}; ui_round(d, r, 3, rgba(0x0A0C0C, .88f * a)); ui_rect(d, {r.x, r.y, 4, r.h}, fade(pal::amber, a)); icon(d, "warning", around({r.x + 34, r.y + 27}, 26, 26), fade(pal::amber, a)); text_mid(d, t, {r.x + 62, r.y + 27}, s);
}
} // namespace bf
