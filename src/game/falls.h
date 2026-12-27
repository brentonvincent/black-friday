// Black Friday - falling out of the map: who is lost, what it costs him, what happens to things, and what pushes an enemy over an edge.
// Only a map whose card names a depth (MapCard::lost_y, fall_most) knows any of this. In the store every function here returns at once and nothing is stored.
// The host decides. The machine of a player who falls only stops his body and shows it; the host sees him below lost_y and puts him back.
#pragma once
#include "game/sim.h"
namespace bf {
constexpr f32 FALL_BACK_S = 2.5f, FALL_COSTS = 60.f;         // so long he is gone, and so much health it costs him. Whoever had less lies on the floor when he is back
constexpr f32 EDGE_KEEP = .45f, SHOVE_FREE_S = .5f;         // so far enemies stay away from every drop by themselves, and for so long after a push they cannot
bool falls_on(const Sim& s);                                 // can one fall out of this map at all? False in the store
bool lost(const Sim& s, vec3 feet, f32 fallen);              // below card.lost_y, or fell deeper than card.fall_most. fallen: meters below the last floor
f32  fall_gone(const Sim& s, int pid);                       // every machine: for so many seconds this player has been out of the map, 0 = he is not. For the dark picture, the wind and "You fell"; he comes back after about FALL_BACK_S
// ---- host ----
void falls_tick(Sim& s, f32 dt);                             // after everybody has moved (objects_tick calls it)
void shove_enemy(Sim& s, Enemy& e, vec3 push, int by);       // m/s. Never adds up: he gets as fast as the hardest push. Heavy and Juggernaut take a third of it. by: the player who gets the kill when he falls, -1 nobody
void falls_hit(Sim& s, Enemy& e, vec3 dir, int pid, WeaponId weapon, u8 kind);      // hurt_enemy() tells about every hit before it counts: who it was, and what a knife, a shield and a shotgun up close do besides
bool falls_corpse(Sim& s, Enemy& e, f32 dt);                 // enemies_upkeep(): true when the body of this one is moved here: it slides, falls over the edge and out of sight
bool shoved(Sim& s, Enemy& e);                               // he was pushed a moment ago and has no hold. Whoever has nothing under his middle any more cannot catch himself, he goes over
void keep_off_edges(const Sim& s, vec3 pos, vec3& vel, f32 dt);      // takes away what would lead him closer than EDGE_KEEP to a drop. Walls and handrails are no drops
bool thing_lands(const Sim& s, vec3& pos, bool money);       // where a thing comes to rest that is let go here. False: it is gone. Money never is: it lies at the nearest edge, 1 m inside
vec3 rope_foot(const Sim& s, vec3 from);                      // where somebody lands who comes down a rope here: the floor under it, or, when there is none or its edge is too close, the nearest good one
f32  lost_height(const Sim& s);                              // y below which everything is lost, -1e9 without a depth
f32  drop_ahead(const Sim& s, vec3 feet, vec3 dir, f32 far);  // meters from here in this level direction to a place where the floor ends (more than a meter down, no wall and no rail before it); `far` when there is none that close
} // namespace bf
