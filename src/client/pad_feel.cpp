// What the hands feel: shots by the weight of the gun, hits taken, blasts by their distance, a dog on you, landing. Never longer than the thing itself.
#include "client/pad.h"
#include "game/rules.h"
namespace bf {
void pad_feel_add(PadFeel& f, f32 low, f32 high, f32 seconds) {      // the weakest one makes room
    PadFeel::One* to = &f.on[0]; for (PadFeel::One& o : f.on) { if (o.t >= o.len) { to = &o; break; } if (o.low + o.high < to->low + to->high) to = &o; } *to = {sat(low), sat(high), 0, seconds};
}
void pad_feel(PadFeel& f, const SimEvent& e, const Sim& s, int me) {
    const Player& p = s.players[me];
    if (e.type == Ev::PlayerShot && e.a == me) {             // the big motor for the push into the shoulder, the small one for the crack. A fast gun gets short ones, so that single shots can still be told apart
        const WeaponDef& d = wdef((WeaponId)e.b); const f32 kick = sat(d.kick_pitch / 4.5f), gap = 60.f / std::max(60.f, d.rpm); pad_feel_add(f, lerpf(.18f, 1.f, kick), lerpf(.30f, .85f, kick), std::min(lerpf(.05f, .16f, kick), gap * .7f)); }
    if (e.type == Ev::PlayerHurt && e.a == me) { const f32 k = sat(e.f / 45.f); pad_feel_add(f, lerpf(.35f, 1.f, k), lerpf(.25f, .7f, k), lerpf(.10f, .22f, k)); }
    if (e.type == Ev::Explosion) { const f32 near = sat(1.f - dist(e.pos, p.body.pos) / (std::max(1.f, e.f) * 3.2f)); if (near > .02f && p.alive()) pad_feel_add(f, near, near * near * .8f, lerpf(.15f, .45f, near)); }
    if (e.type == Ev::DogBite && e.b == me) pad_feel_add(f, .9f, .9f, .28f);
    if (e.type == Ev::Land && e.a == me && e.f > 3.5f) { const f32 k = sat((e.f - 3.5f) / 9.f); pad_feel_add(f, lerpf(.15f, 1.f, k), .1f * k, lerpf(.05f, .16f, k)); }
    if (e.type == Ev::Melee && e.a == me) pad_feel_add(f, .12f, .35f, .06f);
    if (e.type == Ev::PlayerDown && e.a == me) pad_feel_add(f, 1, .4f, .5f);
}
vec2 pad_feel_frame(PadFeel& f, const Settings& cfg, bool feels, f32 dt) {
    f32 low = 0, high = 0, left = 0; if (!feels) f = PadFeel{.sent = f.sent, .sent_t = f.sent_t};
    for (PadFeel::One& o : f.on) if (o.t < o.len) { const f32 k = 1.f - .55f * o.t / o.len; low = std::max(low, o.low * k) + .25f * std::min(low, o.low * k); high = std::max(high, o.high * k) + .25f * std::min(high, o.high * k); left = std::max(left, o.len - o.t); o.t += dt; }
    const f32 part = sat(cfg.pad_rumble); const vec2 now{sat(low) * part, sat(high) * part}; f.sent_t += dt;
    if (const bool quiet = now.x + now.y < .01f; quiet ? f.sent.x + f.sent.y > 0 : std::max(std::fabs(now.x - f.sent.x), std::fabs(now.y - f.sent.y)) > .06f || f.sent_t > .1f) { plat_rumble(quiet ? 0 : now.x, quiet ? 0 : now.y, quiet ? 0 : std::min(left, .25f)); f.sent = quiet ? vec2{} : now; f.sent_t = 0; }      // a controller on Bluetooth does not want a new value in every frame
    return now;
}
} // namespace bf
