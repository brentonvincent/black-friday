// Black Friday - keys, mouse and controller to player commands. Works the same for real ones and for a script that presses keys.
#pragma once
#include "client/pad.h"
namespace bf {
constexpr f32 LOOK_PER_COUNT = .044f * DEG;                 // mouse at sensitivity 1: a full turn in 26 cm at 800 dpi
struct Controls {                                           // what the local player's hands are doing, kept between frames
    f32 yaw = 0, pitch = 0;                                 // where the mouse points; recoil comes on top from the rules
    bool aim_on = false, crouch_on = false;                 // for "press to toggle" settings
    int lean_on = 0;                                        // the controller: leaning to this side until the next press
    bool slid = false;                                      // he was sliding in the last frame
    bool run = false; f32 run_slack = 0;                    // one press of sprint runs until he stops (Settings::hold_sprint off)
    f32 since_aim = 9; bool aim_was = false, thrust = false;                                // two quick presses of the aim button are the knife. aim_was: what aim_on was before the first one. thrust: the second press is still held, it does not aim
    bool hints = false, score = false;                      // F1 and Tab, for hud_keys()
    f32 wheel[2] = {9, 9};                                  // seconds since the last notch up and down: one turn of the wheel is one press, however many notches it has
    PadHands pad;                                           // the controller
    struct { bool dark = false, mine = false; f32 t = 0, wait = 0; } torch;                     // automatic flashlight. mine: the player pressed the key himself, his choice stands until dark and light change again
};
// Once a frame, first of all: what the buttons of the controller mean right now. hands: he plays, no menu and no counter is open.
void controls_begin(Controls& c, const InputFrame& in, const Settings& cfg, const Sim& s, int me, bool hands, f32 dt);
PlayerCmd controls_read(Controls& c, const InputFrame& in, const Settings& cfg, const Player& p, f32 dt, const Sim* s = nullptr, int me = 0);      // s: for the aim help of the controller, without it there is none
void controls_auto_light(Controls& c, const Sim& s, const Player& p, PlayerCmd& cmd, f32 dt);   // Settings::auto_light: presses the flashlight key in the dark and again in the light
void controls_look_at(Controls& c, const Player& p);        // take over the direction the rules gave us (spawn, teleport)
bool controls_hit(const InputFrame& in, const Settings& cfg, std::string_view action);          // one of the two keys of that action went down this frame
bool controls_held(const InputFrame& in, const Settings& cfg, std::string_view action);         // one of them is down
bool controls_hit(const Controls& c, const InputFrame& in, const Settings& cfg, std::string_view action); bool controls_held(const Controls& c, const InputFrame& in, const Settings& cfg, std::string_view action);      // the same with the button of the controller, which counts only while he plays
// The same frame seen by menus: mouse in points, arrows, enter, escape, text. On the controller the d-pad and the left stick are the arrows, A is enter, B is escape, LB and RB change the page, the right stick scrolls.
// While the controller is not in use (InputFrame::pad.on) none of this happens, but UiInput::keys_pressed still holds the codes of its buttons, so that a menu can ask whether he wants to use it.
UiInput controls_ui(const InputFrame& in, bool mouse_free, f32 dt = TICK);
} // namespace bf
