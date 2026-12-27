#pragma once
// How heavy one trigger pull lands on one enemy. The rules mark at most five of a shotgun's places, each with the damage of its own share of the shot: only together they are the blow. For effects and sounds.
#include "game/rules.h"
#include <algorithm>
namespace bf {
struct Blows {
    struct One { i16 enemy = -1; u32 who = ~0u; f64 at = -9; int marks = 0; } one[6]; int next = 0;
    // Takes every BloodHit and ArmorHit. Returns the damage of the whole blow, once for each pull and enemy, and 0 for a head (it has a look and a sound of its own), a knife, and the other marks of a shotgun.
    f32 add(const Sim& s, const SimEvent& e, f64 now) {
        const Player* p = e.c < (u32)SIM_PLAYERS ? &s.players[e.c] : nullptr; if (p && p->act == Act::Melee) return 0;
        const WeaponSlot* w = p ? &p->held() : nullptr; if (!w || wdef(w->id).cls != WeaponClass::Shotgun) return e.b == HIT_HEAD ? 0.f : e.f;
        One* o = nullptr; for (One& q : one) if (q.enemy == e.a && q.who == e.c && now - q.at < .045 && now >= q.at) o = &q;
        if (!o) { o = &one[next]; next = (next + 1) % (int)std::size(one); *o = {e.a, e.c, now, 0}; }
        if (++o->marks != 2) return 0;                                                      // two of the first five, all from the middle of the circle: he has most of it
        const f32 d = length(e.pos - p->eye_pos()); return weapon_damage(*w, d) * (f32)wdef(w->id).pellets * std::clamp(5.5f / std::max(d, 1.f), .15f, 1.f);
    }
};
// What a knife met. The rules send the hit first (BloodHit, ArmorHit or ShieldHit) and at the same place the thrust (Melee). Where it skids off nothing bleeds, however near somebody stands who could.
struct Met {
    Ev how = Ev::None; EnemyType who = EnemyType::Looter; vec3 pos; f64 at = -9;
    void add(const Sim& s, const SimEvent& e, f64 now) { how = e.type; who = EnemyType::Looter; pos = e.pos; at = now; for (const Enemy& q : s.enemies) if (q.active() && (int)q.id == e.a) who = q.type; }
    bool skids(const SimEvent& thrust, f64 now) const { return now >= at && now - at < .5 && length(thrust.pos - pos) < .05f && (how == Ev::ShieldHit || is_machine(who) || (how == Ev::ArmorHit && who == EnemyType::Juggernaut)); }
};
} // namespace bf
