// Controllers from SDL's library to our InputFrame, with virtual gamepads that live only inside this program. A real controller on this PC is never opened, and there is no window.
#include "platform/pad.h"
#include <cstdio>
using namespace bf;
static int failed = 0, checks = 0;
#define CHECK(x, ...) do { checks++; if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

// ---- a gamepad that does not exist ----
struct Shake { int calls = 0; Uint16 low = 0, high = 0; };
static bool SDLCALL on_rumble(void* user, Uint16 low, Uint16 high) { Shake& s = *(Shake*)user; s.calls++; s.low = low; s.high = high; return true; }
struct Fake { SDL_JoystickID id = 0; SDL_Joystick* joy = nullptr; Shake shake;
    void plug(const char* name, Uint16 vendor, Uint16 product, bool gamepad = true, int buttons = 15, Uint32 named = 0x7fff) {
        SDL_VirtualJoystickDesc d; SDL_INIT_INTERFACE(&d); d.type = gamepad ? SDL_JOYSTICK_TYPE_GAMEPAD : SDL_JOYSTICK_TYPE_UNKNOWN; d.vendor_id = vendor; d.product_id = product; d.naxes = gamepad ? SDL_GAMEPAD_AXIS_COUNT : 2; d.nbuttons = (Uint16)(gamepad ? buttons : 4); d.button_mask = gamepad ? named : 0; d.axis_mask = gamepad ? 0x3f : 0; d.name = name; d.userdata = &shake; d.Rumble = on_rumble;
        id = SDL_AttachVirtualJoystick(&d); joy = id ? SDL_OpenJoystick(id) : nullptr; if (joy) for (int a : {4, 5}) SDL_SetJoystickVirtualAxis(joy, a, -32768); }                      // triggers rest at one end of their way
    void pull() { if (joy) SDL_CloseJoystick(joy); if (id) SDL_DetachVirtualJoystick(id); joy = nullptr; id = 0; }
    void button(int b, bool on) { SDL_SetJoystickVirtualButton(joy, b, on); }
    void axis(int a, f32 v) { SDL_SetJoystickVirtualAxis(joy, a, (Sint16)std::lround(clampf(v, -1, 1) * 32767)); }
    void trigger(int a, f32 v) { axis(a, v * 2 - 1); }
};
static InputFrame in; static bool focus = true;
static void frame(int n = 1) { while (n--) { in.begin(); SDL_PumpEvents(); for (SDL_Event e; SDL_PollEvent(&e);) pad_event(e, in); pad_frame(in, focus); SDL_Delay(4); } }
static bool went(int code) { return in.hit(code); }

static void one_controller() {
    Fake p; CHECK(!in.pad.found, "there is one already"); p.plug("Test Controller", 0x045e, 0x028e); CHECK(p.joy, "no virtual gamepad: %s", SDL_GetError()); frame(2);
    CHECK(in.pad.found && in.pad.kind == PadKind::Xbox, "found %d", in.pad.found); CHECK(!in.pad.name.empty(), "no name"); CHECK(!in.pad.on && !in.pad.last, "nobody has said yes yet, nobody has touched it"); std::printf("  it calls itself '%s'\n", in.pad.name.c_str());
    p.button(0, true); frame(); CHECK(went(CODE_PAD) && in.held(CODE_PAD) && in.pad.last, "button A"); frame(); CHECK(!went(CODE_PAD) && in.held(CODE_PAD), "A held"); p.button(0, false); frame(); CHECK(!in.held(CODE_PAD) && std::count(in.released.begin(), in.released.end(), CODE_PAD) == 1, "A released");
    for (int b = 0; b < 15; b++) { p.button(b, true); frame(); CHECK(went(CODE_PAD + b), "button %d", b); p.button(b, false); frame(b == 5 ? 80 : 1);     /* the library itself holds the guide button for a quarter of a second */ CHECK(!in.held(CODE_PAD + b), "button %d stays down", b); }
    // sticks: y up, a round picture, and as directions for menus
    p.axis(0, .5f); p.axis(1, -1); frame(); CHECK(std::fabs(in.pad.left.x - .5f) < .01f && std::fabs(in.pad.left.y - 1) < .01f, "left %.2f %.2f", in.pad.left.x, in.pad.left.y); CHECK(went(CODE_PAD_LS) && !in.held(CODE_PAD_LS + 3), "the left stick points up and nowhere else"); p.axis(0, 0); p.axis(1, 0); frame(); CHECK(!in.held(CODE_PAD_LS), "up stays");
    p.axis(2, -1); p.axis(3, .2f); frame(); CHECK(std::fabs(in.pad.right.x + 1) < .01f && std::fabs(in.pad.right.y + .2f) < .01f, "right %.2f %.2f", in.pad.right.x, in.pad.right.y); CHECK(went(CODE_PAD_RS + 2), "the right stick points left"); p.axis(2, 0); p.axis(3, 0); frame();
    // triggers: a button from a quarter of the way on, and a finger that trembles there does not make two presses
    p.trigger(5, .15f); frame(); CHECK(!in.held(CODE_PAD_RT) && std::fabs(in.pad.rt - .15f) < .02f, "rt %.2f", in.pad.rt); p.trigger(5, .30f); frame(); CHECK(went(CODE_PAD_RT), "right trigger"); int again = 0; for (int i = 0; i < 20; i++) { p.trigger(5, i & 1 ? .27f : .21f); frame(); again += went(CODE_PAD_RT); } CHECK(!again, "%d presses out of a trembling finger", again); p.trigger(5, 0); frame(); CHECK(!in.held(CODE_PAD_RT), "rt stays");
    p.trigger(4, 1); frame(); CHECK(went(CODE_PAD_LT) && in.pad.lt > .98f, "left trigger %.2f", in.pad.lt); p.trigger(4, 0); frame();
    // a held direction types again
    p.button(12, true); int typed = 0; const f64 t = time_now(); while (time_now() - t < 1.) { frame(); typed += (int)std::count(in.repeated.begin(), in.repeated.end(), CODE_PAD + 12); } CHECK(typed >= 4 && typed <= 7, "%d repeats in a second", typed); p.button(12, false); frame();
    // no focus: nothing arrives, and what was held is let go
    p.button(1, true); p.axis(1, -1); frame(2); CHECK(in.held(CODE_PAD + 1) && in.pad.left.y > .9f, "held before"); focus = false; frame(); CHECK(!in.held(CODE_PAD + 1) && in.pad.left.y == 0 && !in.held(CODE_PAD_LS), "without the window it is still held"); p.button(1, false); p.button(2, true); frame(2); CHECK(!in.held(CODE_PAD + 2) && !went(CODE_PAD + 2), "a button without the window"); p.button(2, false); p.axis(1, 0); frame(); focus = true; frame(2);
    p.pull(); frame(2); CHECK(!in.pad.found && !in.pad.last, "it is still there");
}
static void in_a_fight() {                                  // it goes to sleep with everything held, and it comes back
    Fake p; p.plug("Test Controller", 0x045e, 0x028e); frame(2); p.trigger(5, 1); p.axis(1, -1); p.button(9, true); frame(2); CHECK(in.held(CODE_PAD_RT) && in.held(CODE_PAD + 9) && in.pad.left.y > .9f, "held");
    p.pull(); frame(2); CHECK(!in.pad.found && !in.held(CODE_PAD_RT) && !in.held(CODE_PAD + 9) && !in.held(CODE_PAD_LS) && in.pad.left.y == 0 && in.pad.rt == 0, "he keeps firing with a controller that is gone"); bool any = false; for (bool d : in.down) any |= d; CHECK(!any, "something is still held");
    p.plug("Test Controller", 0x045e, 0x028e); frame(2); CHECK(in.pad.found, "it has not come back"); p.button(0, true); frame(); CHECK(went(CODE_PAD), "it is back but does nothing"); p.button(0, false); frame(); p.pull(); frame(2);
}
static void two_controllers() {                             // the one touched last counts
    Fake a, b; a.plug("Test Controller", 0x045e, 0x028e); b.plug("Test Controller Two", 0x054c, 0x0ce6); frame(3); CHECK(in.pad.found, "none of two");
    a.button(0, true); frame(); CHECK(in.pad.kind == PadKind::Xbox && went(CODE_PAD), "the first"); b.button(1, true); frame(); CHECK(in.pad.kind == PadKind::PlayStation && went(CODE_PAD + 1) && !in.held(CODE_PAD), "the second takes over, the first is let go"); a.button(0, false); b.button(1, false); frame(); a.axis(0, .3f); frame(2); CHECK(in.pad.kind == PadKind::PlayStation && in.pad.left.x == 0, "a stick that hangs a little takes over"); a.axis(0, .9f); frame(2); CHECK(in.pad.kind == PadKind::Xbox && in.pad.left.x > .8f, "a stick that is pushed does not");
    a.pull(); frame(2); CHECK(in.pad.found && in.pad.kind == PadKind::PlayStation && !in.pad.last, "the other one is still there"); b.pull(); frame(2); CHECK(!in.pad.found, "none is left");
    Fake s; s.plug("Test Controller", 0x057e, 0x2009); frame(2); CHECK(in.pad.kind == PadKind::Switch, "the third kind"); s.pull(); frame(2);
}
static void lamps() {                                       // the lamps of a mainboard call themselves a joystick. They are none
    Fake l; l.plug("LED Controller", 0x26ce, 0x01a2, false); frame(3); CHECK(!in.pad.found, "the lamps count as a controller"); if (l.joy) { l.button(0, true); l.axis(0, 1); frame(2); } CHECK(!in.pad.found && in.pressed.empty(), "the lamps press buttons"); l.pull();
    l.plug("Strange Stick", 0x1234, 0x0001, false); frame(3); CHECK(!in.pad.found, "a raw joystick counts as a controller"); if (l.joy) { l.button(0, true); frame(2); } CHECK(in.pressed.empty() && !in.pad.found, "a raw joystick presses buttons"); l.pull(); frame(2);
}
static void rumble() {
    Fake p; p.plug("Test Controller", 0x045e, 0x028e); frame(2); plat_rumble(1, 1, .2f); frame(); CHECK(p.shake.low == 0 && p.shake.high == 0, "it rumbles although nobody has said yes");
    plat_pad(true); frame(); CHECK(in.pad.on, "on"); plat_rumble(.5f, .25f, .10f); frame(); CHECK(std::abs(p.shake.low - 32768) < 40 && std::abs(p.shake.high - 16384) < 40, "strength %d %d", p.shake.low, p.shake.high); const f64 t = time_now(); while (p.shake.low && time_now() - t < 1) frame(); CHECK(time_now() - t < .16, "0.10 s last %.2f s", time_now() - t);
    plat_rumble(1, 1, 1); frame(); CHECK(p.shake.low == 65535, "full strength"); focus = false; frame(2); CHECK(p.shake.low == 0 && p.shake.high == 0, "it rumbles behind another window"); plat_rumble(1, 1, 1); frame(2); CHECK(p.shake.low == 0, "it starts behind another window"); focus = true; frame();
    plat_rumble(1, 1, 1); frame(); plat_pad(false); frame(); CHECK(p.shake.low == 0 && !in.pad.on, "it goes on after he has switched it off"); plat_pad(true); plat_rumble(1, 0, 1); frame(); plat_rumble(0, 0, 0); frame(); CHECK(p.shake.low == 0, "0 0 0 does not stop it"); plat_pad(false); p.pull(); frame(2);
}
static void codes() {                                       // the number space, without any library
    std::array<int, CODE_SLOTS> seen{}; for (int c = -5; c < 5000; c++) if (const int s = code_slot(c); s >= 0) { CHECK(s < CODE_SLOTS && slot_code(s) == c, "code %d, slot %d", c, s); seen[(size_t)s]++; } for (int s = 0; s < CODE_SLOTS; s++) CHECK(seen[(size_t)s] == 1, "slot %d belongs to %d codes", s, seen[(size_t)s]);
    InputFrame f; f.pad.found = true; f.pad.left = {.7f, .7f}; f.pad_codes(.016f); int n = 0; for (int i = 0; i < 4; i++) n += f.held(CODE_PAD_LS + i); CHECK(n == 1, "a diagonal is %d directions", n);
    const f32 dt = 1 / 60.f; int flips = 0, was = -1; for (int i = 0; i < 120; i++) { f.begin(); const f32 a = 45 * DEG + std::sin((f32)i * .9f) * 3 * DEG; f.pad.left = {std::cos(a), std::sin(a)}; f.pad_codes(dt); int now = -1; for (int k = 0; k < 4; k++) if (f.held(CODE_PAD_LS + k)) now = k; flips += was >= 0 && now != was; was = now; } CHECK(flips == 0, "a thumb that trembles on the diagonal changes its mind %d times", flips);
}
static void on_the_back() {
    constexpr int MR = CODE_PAD + 16, ML = CODE_PAD + 17; { Fake p; p.plug("Test Controller", 0x045e, 0x028e); frame(20); CHECK(in.pad.backs == 0, "none on the back: %d", in.pad.backs); p.pull(); frame(2); }
    {   Fake p; p.plug("Test Controller Four", 0x045e, 0x0b12, true, 20, 0xfffff);      /* another product: the library remembers by that which buttons have names */ frame(3); CHECK(in.pad.backs == 15, "four with a name: %d", in.pad.backs); for (int b = 16; b < 20; b++) { p.button(b, true); frame(); CHECK(went(CODE_PAD + b), "back button %d", b); p.button(b, false); frame(); CHECK(!in.held(CODE_PAD + b), "back button %d stays down", b); } p.pull(); frame(2); }
    {   // three buttons without a name: 15 repeats what the right trigger says, 16 hangs at first, 17 is a real one
        Fake p; p.plug("Test Controller", 0x045e, 0x028e, true, 18, 0x7fff); p.button(16, true); frame(40); CHECK(in.pad.backs == 0 && in.pressed.empty(), "one that hangs counts"); for (int k = 0; k < 3; k++) { p.trigger(5, 1); p.button(15, true); frame(30); CHECK(in.held(CODE_PAD_RT) && in.pad.backs == 0, "the twin of a trigger counts"); p.trigger(5, 0); p.button(15, false); frame(3); }
        p.button(16, false); frame(5); p.button(17, true); frame(2); CHECK(!in.pad.backs, "too early"); frame(40); CHECK(in.pad.backs == 2 && in.held(ML) && in.pad.last, "the first one that shows itself is the left one: %d", in.pad.backs); p.button(17, false); frame(2); CHECK(!in.held(ML), "let go");
        p.trigger(5, 1); p.button(15, true); p.button(17, true); frame(2); CHECK(in.held(ML) && in.held(CODE_PAD_RT), "from then on it works while he fires, too"); p.trigger(5, 0); p.button(15, false); p.button(17, false); frame(3);
        p.button(16, true); frame(40); CHECK(in.pad.backs == 3 && in.held(ML) && !in.held(MR), "a second one with a smaller number: that one is the left one now"); p.button(16, false); frame(2); p.button(17, true); frame(2); CHECK(in.held(MR) && !in.held(ML), "and the other one the right one"); p.button(17, false); frame(2); p.pull(); frame(2); CHECK(!in.pad.found, "gone"); }
}
int main() {
    SDL_SetHint(SDL_HINT_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT, "0x045e/0x028e,0x045e/0x0b12,0x054c/0x0ce6,0x057e/0x2009"); SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "0"); SDL_SetHint(SDL_HINT_JOYSTICK_LINUX_CLASSIC, "0"); SDL_SetHint(SDL_HINT_VIDEO_DRIVER, "dummy"); SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    codes(); const f64 t = time_now(); if (!SDL_InitSubSystem(SDL_INIT_EVENTS) || !pad_open()) { std::printf("no SDL: %s\n", SDL_GetError()); return 1; } std::printf("  ready after %.0f ms\n", (time_now() - t) * 1e3); frame(3);
    if (in.pad.found) { std::printf("a real controller is on this PC and answers: this test would touch it, so it stops\n"); pad_close(); return 1; }
    one_controller(); in_a_fight(); two_controllers(); lamps(); on_the_back(); rumble(); pad_close(); SDL_Quit();
    std::printf("controllers %s (%d checks)\n", failed ? "FAILED" : "ok", checks); return failed ? 1 : 0;
}
