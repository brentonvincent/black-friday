// Black Friday - the controller in the hands of the player: what its buttons mean, how its sticks move and look, the help while aiming, and what he feels.
// Everything works on InputFrame, so a made-up controller of a script goes exactly the same way as a real one.
#pragma once
#include "game/sim.h"
#include "platform/platform.h"
#include "ui/ui.h"
namespace bf {
constexpr f32 PAD_LONG_S = .22f;                            // held longer than this it is the long press
struct PadHands {                                           // kept between frames, part of Controls
    // buttons
    struct Button { bool on = false, spent = false, waits = false, late = false; f32 t = 0, tap = 0; } button[CODE_PAD_END - CODE_PAD];      // on: it is down. spent: it went down in a menu, it counts again after he has let go. waits: short or long is not decided yet. late: the long one is on. tap: seconds the short one still counts as held
    u64 held = 0, hit = 0;                                  // one bit for every action in key_actions(): held now, went down this frame
    f32 talk_t = 0;                                         // in a menu: how long the button for the walkie-talkie has been down
    bool run = false; f32 slack = 0;                        // the left stick was pressed: he runs until he stops. slack: how long the stick has not pointed ahead
    // the view
    f32 edge = 0;                                           // how long the stick has been at its edge: the longer, the faster he turns
    struct { u16 id = 0; f32 grip = 0, pull = 0; vec3 at; vec2 was; bool aimed = false; } help;      // the aim help (pad_aim.cpp). id: the enemy it is about, grip: how firmly it holds 0..1, at: the point on him, was: where that point was in the last frame (yaw, pitch), pull: seconds left of the turn towards him when he takes aim
};
// Which actions the buttons mean right now. hands: he plays; in a menu the buttons belong to the menu. s may be null (tests): then nothing is in reach.
void pad_buttons(PadHands& h, const InputFrame& in, const Settings& cfg, const Sim* s, int me, bool hands, f32 dt);
bool pad_action(const PadHands& h, std::string_view action, bool went);            // is it held, or did it go down this frame
vec2 pad_walk(const InputFrame& in, const Settings& cfg);                           // the stick for walking, -1..1, y ahead
vec2 pad_turn(PadHands& h, const InputFrame& in, const Settings& cfg, const Player& p, f32 dt);      // the stick for looking: how far the view turns in this frame (yaw, pitch), radians, without any help
vec2 pad_help(PadHands& h, const InputFrame& in, const Settings& cfg, const Sim& s, int me, f32 yaw, f32 pitch, vec2 turn, bool aims, f32 dt);     // the same with the aim help: slower near an enemy he can see, follows him a little (pad_aim.cpp)
constexpr f32 PAD_YAW = 240 * DEG, PAD_PITCH = 150 * DEG;   // at speed 1, from the hip, with the stick at its edge
f32 pad_curve(f32 r);                                       // how far the stick is pushed (0..1 behind the dead zone) -> share of the full speed
// What he feels. Events of the match go in, both motors come out: x the heavy one, y the light one, 0..1, already sent to the controller.
struct PadFeel { struct One { f32 low = 0, high = 0, t = 0, len = 0; } on[8]; vec2 sent; f32 sent_t = 0; };
void pad_feel_add(PadFeel& f, f32 low, f32 high, f32 seconds); void pad_feel(PadFeel& f, const SimEvent& e, const Sim& s, int me);
vec2 pad_feel_frame(PadFeel& f, const Settings& cfg, bool feels, f32 dt);           // once a frame. feels: false while the game stands still or he does not use the controller
} // namespace bf
