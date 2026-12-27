// Black Friday - menus and counters without a mouse: a highlight that is always there, the buttons in hints, and our own keyboard on the screen for names and passwords.
// Shared by the menu files and the shop files, private to src/ui. Everything here follows UiEnv::pad: as long as nobody touches a controller, menus and counters are what they have always been.
#pragma once
#include "platform/platform.h"
#include "ui/kit.h"
namespace bf {
// Buttons that mean the same in every menu and at every counter, whatever the player has put on them for the game. Named by their letters on an Xbox controller.
constexpr int PAD_OK = CODE_PAD, PAD_NO = CODE_PAD + 1, PAD_THIRD = CODE_PAD + 2, PAD_FOURTH = CODE_PAD + 3, PAD_START = CODE_PAD + 6, PAD_PREV = CODE_PAD + 9, PAD_NEXT = CODE_PAD + 10;      // A, B, X, Y, Menu, LB, RB
inline bool came(const UiInput& in, int code) { return std::find(in.keys_pressed.begin(), in.keys_pressed.end(), code) != in.keys_pressed.end(); }      // this key or button went down in this frame
// The cap of a hint, its left edge at left.x. key is what a keyboard would press ("Esc", "Enter", "Arrows", "Del", "Up" ...) or any other label: with the controller in use the button that does the same is drawn. Returns the width; without d it only measures.
f32 hint_cap(UiDrawList* d, vec2 left, std::string_view key, f32 h = 28, Color face = rgba(0xE9ECEA));

// Gui::begin() for a screen that somebody may use without a mouse. The arrow keys find what lies to the side even when it does not stand on the same shelf. With the controller something is always highlighted, and when that thing goes away, the highlight goes to the next one beside it.
// rows: the wide rows of a settings page keep left and right for their value.
void gui_begin(Gui& g, UiDrawList& d, const UiInput& in, f32 dt, bool rows = false);
void gui_fresh(Gui& g);                                     // another screen: forget where everything was
void gui_ring(Gui& g, Rect clip = {});                      // the frame around the highlighted thing, to be seen from the sofa. After the last item; draws nothing without a controller

// Our own keyboard. It turns the buttons of the controller into what a real keyboard would have sent, so the text fields know nothing about it.
struct ScreenKeys { int field = 0, row = 1, col = 4, caps = 0; f32 age = 0, held = 0; };      // field: the text field it writes into, 0 = closed. caps: 0 small letters, 1 one capital, 2 capitals. held: how long the button that deletes has been down
bool screen_keys(ScreenKeys& k, Gui& g, UiInput& in, f32 dt);        // before the page looks at `in`: moves on the keyboard and puts letters into in.text. True while it is open
void screen_keys_draw(ScreenKeys& k, const Gui& g, UiDrawList& d);   // after the page, on top of it, close to the field
void writing_in(int id, std::string_view what, bool secret, bool empty);       // a text field says so while somebody writes in it: what stands above the keyboard, and a name begins with a capital, a password does not
void write_in(Gui& g, int id);                              // the page wants this field filled in: with a real keyboard the caret stands in it at once, with the controller it is only highlighted
} // namespace bf
