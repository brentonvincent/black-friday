// Black Friday - a scripted person for tests: the bot decides what to do, and a human hand does it, on a mouse or on the sticks of a controller. Only scripts and tests use it.
// The hand sees with a delay, guesses where a moving target will be, moves with limited speed, misses by a little and corrects. Both hands belong to the same person: only the last step from the wish to the device differs,
// so what they reach can be compared (tests/test_client_pad.cpp measures how quickly they point at things, which is known for real people).
#pragma once
#include "client/bot.h"
#include "client/controls.h"
namespace bf {
struct Hand {
    enum Kind : u8 { Off, Mouse, Stick } kind = Off; Bot bot; Rng rng{5}; f32 delay = .25f;        // delay: how old the picture is that he acts on, seconds
    struct Glance { f32 t = -9; vec3 at; vec2 view, own; int id = -1; };                             // what the eyes saw: when, the place of the target, his view, and how far his own hand had turned it until then (yaw, pitch)
    std::array<Glance, 96> seen{}; int count = 0; f32 now = 0; vec2 own, last_view, judge; bool started = false;
    vec2 error; f32 off = 9; int id = -1; vec3 speed; vec2 goes;      // what he believes: how far he is off, for which target, how fast it moves, and how fast it crosses his view while both of them move
    // mouse: one quick movement after the other
    vec2 way; f32 move_t = 0, move_s = 0, rest = 0; bool moving = false; vec2 shiver;
    // stick
    vec2 thumb, wobble, slip; f32 walk_x = 0, walk_y = 0;
    // fingers
    struct Finger { f32 until = 0, free = 0; bool down = false; } finger[64]; u32 before = 0; f32 trigger_t = 0, knife_t = 0;
    // what it brought, for measurements: seconds with an enemy in sight, seconds of them with the crosshair on him, and how long it took to get there for the first time
    struct Tally { f32 sight = 0, onto = 0; std::vector<f32> first; int kills = 0; } tally; u16 last = 0; f32 since = 0; bool there = false; int kills = -1, wave = 0;
    std::string report();                                   // one line about everything since the last report
};
// One frame: reads the game, moves the device in `in`. Call it before the frame and, for the stick, before InputFrame::pad_codes(). What he wants to buy waits in h.bot.wants.
void hand_play(Hand& h, InputFrame& in, const Settings& cfg, const Controls& c, const Sim& s, int me, bool plays, f32 dt);
// Only the looking: turns towards a place. id: which target it is, -1 = none; wide: how exact it has to be, radians.
void hand_look(Hand& h, InputFrame& in, const Settings& cfg, const Controls& c, const Player& p, vec3 at, int id, f32 wide, f32 dt);
} // namespace bf
