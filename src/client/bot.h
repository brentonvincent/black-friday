// Black Friday - a scripted player for tests, benchmarks and long soak runs. Produces the same commands a person would; never reads anything a player could not know, except where the enemies are.
#pragma once
#include "game/sim.h"
#include "game/climber.h"
namespace bf {
struct Bot {
    enum Mode : u8 { Off, Fight, Hold } mode = Off;         // Fight: hunts, resets breakers, shops, throws grenades, picks things up. Hold: stays put and shoots what it sees
    f32 yaw = 0, pitch = 0; u16 target = 0, loot = 0, skip = 0; f32 see_t = 0, burst_t = 0, strafe_t = 0, strafe = 1, path_t = 0, stuck_t = 0, frag_t = 0, wait_t = 0, dry_t = 0, loot_t = 0; bool trigger = false; u32 held = 0; vec3 last_pos; std::vector<vec3> path; Rng rng{11}; Climber climb;
    vec3 at; bool looks = false;                            // the point it wanted to look at last, for a hand that does the turning itself (pad_hand.h)
    std::vector<Request> wants;                             // purchases; the caller hands them to session_request() and clears the list
};
PlayerCmd bot_think(Bot& b, const Sim& s, int me, f32 dt);
} // namespace bf
