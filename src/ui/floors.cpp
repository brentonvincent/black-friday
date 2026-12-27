// Black Friday - the levels of a map on the display: which one somebody is on, the small arrow beside everything that is on another one, stairs and ladders on the maps, and the words at a ladder.
// The heights of whole floors come from the card of the map. The plan of the store (walkways with their heights, stairs, the hatch) stands in data/map/<name>_minimap.json; art/map/minimap.py writes it together with the two pictures of the map. The host and his guests read the same file, so everybody sees the same.
#include "ui/hud.h"
#include "asset/json.h"
namespace bf {
bool FloorPlan::read(const Json& j) {
    decks.clear(); stairs.clear(); const Json& f = j["floors"]; for (size_t i = 0; i < f.size(); i++) if (const Json& q = f[i]; q.size() >= 5) decks.push_back({q[0].num(), q[1].num(), q[2].num(), q[3].num(), q[4].num()});
    const Json& s = j["stairs"]; for (size_t i = 0; i < s.size(); i++) if (const Json& q = s[i]; q.size() >= 7) stairs.push_back({{q[0].num(), q[5].num(), q[1].num()}, {q[2].num(), q[3].num()}, q[4].num(), q[6].num()});
    if (const Json& q = j["hatch"]; q.size() >= 4) hatch = {q[0].num(), q[1].num(), q[2].num(), q[3].num(), 0}; return !decks.empty();
}
int FloorPlan::at(vec3 p, f32 lean) const {
    const f32 y = p.y + lean; if (whole()) { int k = 0; for (int i = 1; i < (int)floors.size(); i++) if (y > lerpf(floors[(size_t)i], floors[(size_t)i - 1], .42f)) k = i; return k; }      // whole floors: on a crate he is still down there, and the upper part of the stairs belongs to the upper floor
    for (const Stair& q : stairs) { const vec2 v{p.x - q.top.x, p.z - q.top.z}; const f32 along = v.x * q.down.x + v.y * q.down.y, side = std::fabs(v.x * q.down.y - v.y * q.down.x); if (along > .05f && along < q.run + .4f && side < q.width * .5f + .2f) return y > q.top.y * .5f; }      // on the stairs the upper half belongs to the upper level
    for (const Deck& q : decks) if (p.x > q.x0 - .35f && p.x < q.x1 + .35f && p.z > q.z0 - .35f && p.z < q.z1 + .35f && y > q.y - .5f) return 1;      // on top of a shelf he is still on the ground, and beside a walkway he is not on it
    return 0;
}
int FloorPlan::keep(vec3 p, int was) const { return std::clamp(was, at(p, -.3f), at(p, .3f)); }
static bool flies(const Enemy& e) { return e.type == EnemyType::Drone || e.type == EnemyType::AttackHeli || e.rope_y > .4f; }      // belongs to no floor
void follow_floors(Ctx& c) {                                // once per frame: everybody glides from one floor to the other, so nothing jumps on the maps
    HudState& h = c.h; const FloorPlan& q = h.map.plan; if (q.count() < 2) { h.floor_k = 0; h.level = 0; h.floor_set = false; return; }
    const bool first = !std::exchange(h.floor_set, true); auto go = [&](f32& k, int to, bool now) { k = now ? (f32)to : damp(k, (f32)to, 11, c.dt); if (std::fabs(k - (f32)to) < .01f) k = (f32)to; }; auto near = [](f32 k) { return (int)std::lround(k); };
    h.level = q.keep(c.p.body.pos, h.level); go(h.floor_k, h.level, first);
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = c.s.players[i]; p.active) go(h.mate_floor[i], q.keep(p.body.pos, near(h.mate_floor[i])), first);
    for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& e = c.s.enemies[i]; e.state != EState::None) go(h.foe_floor[i], q.keep(e.pos, near(h.foe_floor[i])), first || h.seen[i] < .02f); else h.foe_floor[i] = 0;
}
f32 rise_of(const Ctx& c, vec3 at) { const FloorPlan& q = c.h.map.plan; return q.count() < 2 ? 0.f : (f32)q.at(at) - c.h.floor_k; }
f32 rise_of(const Ctx& c, const Enemy& e) { return c.h.map.plan.count() < 2 || flies(e) ? 0.f : c.h.foe_floor[&e - c.s.enemies] - c.h.floor_k; }
f32 mate_rise(const Ctx& c, int i) { return c.h.map.plan.count() < 2 ? 0.f : c.h.mate_floor[i] - c.h.floor_k; }
bool in_the_air(const Ctx& c, const Enemy& e) {
    const FloorPlan& q = c.h.map.plan; const f32 k = c.h.foe_floor[&e - c.s.enemies]; if (flies(e)) return true; if (q.whole()) return e.pos.y > q.floors[(size_t)std::clamp((int)std::lround(k), 0, q.count() - 1)] + 3.6f;
    return e.pos.y > c.p.body.pos.y + 2.6f && !(k > .5f);
}
f32 rise_k(f32 rise) { return smooth01((std::fabs(rise) - .35f) / .5f); }
void floor_arrow(UiDrawList& d, vec2 at, f32 s, f32 rise, Color k, bool edge) {
    const f32 a = rise_k(rise); if (a < .02f) return; const f32 turn = rise > 0 ? 0.f : PI; if (edge) icon(d, "floor_up", around(at, s + 4.6f, s + 4.6f), rgba(0x12171A, .85f * a * k.a / 255.f), 0, turn); icon(d, "floor_up", around(at, s, s), fade(k, a), edge ? 0.f : .75f, turn);
}

// ---- ladders ----
std::string ladder_prompt(Ctx& c, bool busy) {
    HudState& h = c.h; const vec3 v = c.p.body.vel; const f32 speed = std::sqrt(v.x * v.x + v.z * v.z); const bool knows = c.cfg.used[(int)KeyHint::Ladder] + h.fresh[(int)KeyHint::Ladder] >= HINT_ENOUGH && c.s.wave.phase == Phase::Fight;      // in a fight somebody who knows ladders sees it only when he stops at one
    const LadderNear q = busy ? LadderNear{} : sim_ladder_near(c.s, c.p); h.ladder_t = q.index >= 0 && speed < (knows ? 1.2f : 5.f) ? h.ladder_t + c.dt : 0; if (h.ladder_t < .12f) return {}; return q.above ? "^ Climb down" : "^ Climb";
}
} // namespace bf
