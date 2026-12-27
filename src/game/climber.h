// Black Friday - how a scripted player goes over a ladder (client/bot.cpp and the one in tests/test_game_sim_kit.h). He takes one when it saves him the way over the stairs:
// walks up to it, gets on, climbs up, or comes down in one of four ways. choose() while he is on his way to another floor, go() every tick as long as busy().
#pragma once
#include "game/map.h"
#include "game/sim.h"
namespace bf {
struct Climber {
    enum Do : u8 { Walk, Push, Stick } act = Walk;          // Walk: on foot over the map to `goal`. Push: straight on along `push`. Stick: he is on the ladder and holds `stick`
    enum Way : u8 { Backwards, Slides, LooksOut, LetsGo } way = Backwards;      // how he comes down
    int ladder = -1, stage = 0; bool up = false, was_on = false; f32 t = 0, still = 0; vec3 goal, push, look; f32 stick = 0, tilt = 0; u32 keys = 0;
    bool busy() const { return ladder >= 0; }
    bool on(const Player& p) const { return p.stance == Stance::Climb || (was_on && p.stance == Stance::Mantle); }
    static vec3 below(const Ladder& q) { return q.foot - dir_from_yaw_pitch(q.yaw, 0) * .95f; }
    static vec3 above(const Ladder& q) { return q.foot + dir_from_yaw_pitch(q.yaw, 0) * .75f + vec3{0, q.height, 0}; }
    // stairs: how long his way over the stairs would be.
    void choose(const Sim& s, const Player& p, vec3 to, f32 stairs, Rng& r) {
        if (busy() || std::fabs(to.y - p.body.pos.y) < 1.5f) return;
        const bool rise = to.y > p.body.pos.y; f32 best = stairs - 2.f; int pick = -1;
        for (int i = 0; i < (int)s.ladders.size(); i++) {
            const Ladder& q = s.ladders[(size_t)i]; const vec3 a = rise ? below(q) : above(q), b = rise ? above(q) : below(q); if (std::fabs(a.y - p.body.pos.y) > 1.2f || std::fabs(b.y - to.y) > 1.6f) continue;
            if (const f32 l = 1.2f * (dist_xz(p.body.pos, a) + dist_xz(b, to)) + 1.5f * q.height; l < best) { best = l; pick = i; }
        }
        if (pick >= 0) { ladder = pick; up = rise; way = (Way)r.irange(0, 3); stage = 0; t = still = 0; was_on = false; }
    }
    // view: where he looks now. false: he has done it, or it does not work.
    bool go(const Sim& s, const Player& p, f32 view, f32 dt) {
        if (!busy() || ladder >= (int)s.ladders.size() || p.stance == Stance::Downed || !p.alive() || (was_on && !on(p))) { ladder = -1; return false; }
        const Ladder& q = s.ladders[(size_t)ladder]; const vec3 dir = dir_from_yaw_pitch(q.yaw, 0); const f32 faces = dot(dir_from_yaw_pitch(view, 0), dir), h = p.body.pos.y - q.foot.y; t += dt; keys = 0; stick = tilt = 0; push = {};
        if (p.stance == Stance::Climb) {
            if (!was_on) { was_on = true; t = still = 0; } act = Stick; still = std::fabs(p.body.vel.y) < .1f ? still + dt : 0.f; if (still > 4.f || t > 15.f) { keys = BTN_JUMP; return true; }      // somebody else is in the way
            const bool out = !up && way == LooksOut; look = out ? dir * -1.f : dir; tilt = up ? .3f : -.25f;
            if (up) { stick = faces > .2f ? 1.f : 0.f; if (way == Slides) keys |= BTN_SPRINT; }
            else if (way == Slides) keys |= BTN_CROUCH; else if (out) stick = faces < -.3f ? 1.f : 0.f; else { stick = faces > .2f ? -1.f : 0.f; if (way == LetsGo && h < 1.5f) keys |= BTN_JUMP; }
            return true;
        }
        if (was_on) { act = Stick; look = dir; return true; }                                   // over the edge
        const vec3 at = up ? below(q) : above(q); look = up ? dir : dir * -1.f; if (t > 30.f || std::fabs(p.body.pos.y - at.y) > 1.6f) { ladder = -1; return false; }
        if (stage == 0) { act = Walk; goal = at; if (dist_xz(p.body.pos, at) < .9f) { stage = 1; t = 0; } return true; }
        act = Push; if (stage == 1) { push = normalize(vec3{at.x - p.body.pos.x, 0, at.z - p.body.pos.z}); if (dist_xz(p.body.pos, at) < .14f) { stage = 2; t = 0; } }
        if (stage == 2 && dot(dir_from_yaw_pitch(view, 0), look) > .93f) push = look;
        if (t > 2.6f) { ladder = -1; return false; }
        return true;
    }
};
} // namespace bf
