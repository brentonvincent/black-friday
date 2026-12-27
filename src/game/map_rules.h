// Black Friday - what only one map has: a file of its own per map (fun_rules.cpp of the carnival, climb.cpp of the silo) and one line in map_rules.cpp. Runs on the host only; what the others must know goes into Sim::map_state.
#pragma once
#include "game/sim.h"
namespace bf {
struct MapRules { void (*init)(Sim&) = nullptr; void (*tick)(Sim&, f32 dt) = nullptr; void (*spawned)(Sim&, Enemy&) = nullptr; };       // init: when a match starts (sim_start), after everything else is in its place and before the first break. tick: at the end of sim_tick, not in the lobby. spawned: an enemy has just come in, by foot, rope or air. Each may be nullptr
const MapRules* map_rules(std::string_view id);              // nullptr = this map has no rules of its own (the store, the carrier)
// Sim::map_state: 0 to 7 blocks (blocks.h) | 8 to 11 rides and lifts | 12 to 15 the map's own rules
constexpr int STATE_RIDES = 8, STATE_RULES = 12;
// The big lighter that brings the tank to a deck in the air (tank.cpp). Marker `tank_ship`: the middle of the edge on which its ramp comes down, yaw = the way the tank rolls off. It is worked out from two numbers of map_state
// (12: the tick at which it sets out, 13: the tick at which its ramp goes up again) and the clock, so it is right on every machine and nothing else has to travel. Without that marker there is none and the tank comes in at its first `tank_way`.
struct TankShip { bool here = false, docked = false; vec3 pos; f32 yaw = 0, ramp = 0; };       // pos: the origin of its model, which is the point that touches the edge of the deck when it is there; the hull stands behind it, 3.5 to 17.5 m. docked: it lies there. ramp: 0 shut, 1 lies on the deck
constexpr f32 SHIP_COME = 13.f, SHIP_RAMP = 3.f, SHIP_SHUT = 2.f, SHIP_GO = 11.f, SHIP_HINGE = 3.5f, SHIP_END = 17.5f;       // seconds: it comes, the ramp goes down, up again, it flies off. Meters behind that point: the hinge of the ramp, the back of the hull
TankShip tank_ship(const Sim& s, f32 more = 0);              // more: seconds since the last tick, for a smooth picture
} // namespace bf
