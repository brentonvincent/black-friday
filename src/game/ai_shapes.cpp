// Black Friday - where bullets hit: capsules for every type and pose, in the world. Works from the replicated fields only, so a guest's machine gets the same answer as the host.
#include "game/ai.h"
namespace bf {
using namespace ai;

f32 shape_reach(EnemyType t) { return t == E::AttackHeli ? 8.2f : t == E::Tank ? 4.6f : edef(t).height * .5f + .88f; }
// How far down somebody is whose leg gave way: 0 stands, 1 is on hands and knees. The drawn body keeps the same times.
static f32 fallen(const Enemy& e) { return e.state == EState::Fallen ? smooth01(sat(e.state_t / FALL_DOWN_S)) : 0.f; }

// ---- what the picture shows ----
// No formula knows where the legs of a running man are at this moment. So whoever draws the enemies hands in capsules along the bones he has just drawn, and what somebody sees is what he hits. They stay with him when he moves on before the next picture.
// Rules that run without a picture (tests, a host without a window) have the shapes further down, and so has everybody whose last picture is too long ago.
namespace {
struct Shown { const Enemy* who = nullptr; u16 id = 0; EState state = EState::None; f32 state_t = 0; vec3 pos, mid; f32 reach = 0; int n = 0; HitShape body[BODY_SHAPES]; }; constexpr size_t SHOWN = 256; constexpr f32 SHOWN_S = .25f; Shown g_shown[SHOWN];
Shown& shown_of(const Enemy& e) { return g_shown[reinterpret_cast<uintptr_t>(&e) / sizeof(Enemy) % SHOWN]; }      // the enemies of a match lie side by side in memory, so no two of them share a place
bool shown_now(const Shown& q, const Enemy& e) { return q.n && q.who == &e && q.id == e.id && (e.state == q.state && e.state_t >= q.state_t ? e.state_t - q.state_t : e.state_t) < SHOWN_S && length2(e.pos + vec3{0, e.rope_y, 0} - q.pos) < 2.25f; }
}
void enemy_shown(const Enemy& e, std::span<const HitShape> body) { Shown& q = shown_of(e); q.who = &e; q.id = e.id; q.state = e.state; q.state_t = e.state_t; q.pos = e.pos + vec3{0, e.rope_y, 0}; q.n = (int)std::min(body.size(), std::size(q.body)); std::copy_n(body.begin(), q.n, q.body);
    aabb box; for (int i = 0; i < q.n; i++) { box.add(q.body[i].a); box.add(q.body[i].b); }
    q.mid = box.center(); q.reach = 0; for (int i = 0; i < q.n; i++) q.reach = std::max(q.reach, std::sqrt(std::max(length2(q.body[i].a - q.mid), length2(q.body[i].b - q.mid))) + q.body[i].r);
}
void enemies_unshown() { for (Shown& q : g_shown) q = Shown{}; }

// Without a picture: at most 8, from the replicated fields alone.
static int body_by_rule(const Enemy& e, HitShape* out) {
    const EnemyDef& d = edef(e.type); const vec3 f = forward_of(e.yaw), r = right_of(e.yaw); vec3 p = e.pos + vec3{0, e.rope_y, 0}; int n = 0;
    if (e.type == E::Dog && e.state == EState::Leap) p.y += .34f * std::sin(PI * sat(e.state_t / .42f));                              // in the air
    auto at = [&](f32 right, f32 up, f32 fwd) { return p + r * right + vec3{0, up, 0} + f * fwd; };
    if (e.type == E::Drone) { out[n++] = {at(-.10f, .15f, 0), at(.10f, .15f, 0), .17f, HIT_BODY}; return n; }
    if (e.type == E::AttackHeli) {                          // pos is between the skids. Nose, cabin, tail; the engine on top and the rotor at the end of the tail are what brings it down
        out[n++] = {at(0, 1.35f, 2.1f), at(0, 1.55f, -.9f), .82f, HIT_BODY}; out[n++] = {at(0, 2.05f, -1.8f), at(0, 2.35f, -6.6f), .38f, HIT_BODY};
        out[n++] = {at(0, 2.75f, .1f), at(0, 2.7f, -1.5f), .55f, HIT_WEAK}; out[n++] = {at(0, 2.5f, -7.0f), at(0, 3.2f, -7.3f), .55f, HIT_WEAK};
        for (const f32 x : {-1.05f, 1.05f}) out[n++] = {at(x, .12f, 1.5f), at(x, .12f, -1.4f), .12f, HIT_LIMB};
        for (const f32 x : {-1.25f, 1.25f}) out[n++] = {at(x, .80f, 1.3f), at(x, .80f, -.1f), .20f, HIT_LIMB};      // the two guns
        return n;
    }
    if (e.type == E::Tank) {                                // yaw is the hull, aim_yaw the turret
        const vec3 tf = forward_of(e.aim_yaw); for (const f32 x : {-.95f, .95f}) out[n++] = {at(x, .85f, 2.5f), at(x, .85f, -2.5f), .80f, HIT_BODY};
        out[n++] = {at(0, 1.05f, 2.4f), at(0, 1.05f, -2.2f), .55f, HIT_BODY}; out[n++] = {p + vec3{0, 1.95f, 0} + tf * .8f, p + vec3{0, 1.95f, 0} - tf * 1.0f, .85f, HIT_BODY};
        for (const f32 x : {-.55f, .55f}) out[n++] = {at(x, 1.15f, -2.95f), at(x, 1.35f, -2.2f), .42f, HIT_WEAK};      // the grill of the engine, at the back
        return n;
    }
    if (e.type == E::Sentry) { out[n++] = {at(0, .25f, 0), at(0, .80f, 0), .22f, HIT_BODY}; return n; }
    if (e.type == E::Dog || e.type == E::RoboDog) {
        const bool m = e.type == E::RoboDog; const f32 y = d.height * .62f, k = m ? 1.15f : 1.f;
        out[n++] = {at(0, y + .16f * k, .46f * k), at(0, y + .14f * k, .60f * k), .105f * k, HIT_HEAD}; out[n++] = {at(0, y, .28f * k), at(0, y, -.28f * k), .165f * k, HIT_BODY};
        if (m) out[n++] = {at(0, y + .10f, -.40f), at(0, y + .05f, -.44f), .10f, HIT_WEAK};                                             // battery at the back
        for (const f32 z : {.27f * k, -.27f * k}) out[n++] = {at(0, .07f, z), at(0, y - .10f, z), .10f, HIT_LIMB};
        return n;
    }
    const f32 h = d.height * (e.flags & EF_CROUCH ? .70f : 1.f), k = d.radius / .34f; const bool up = e.state == EState::Aim || e.state == EState::Fire, rope = e.state == EState::Rappel;
    if (lame(e) && e.state != EState::Fallen) {             // on the floor for good: the places of his bones in the clip DOWNED_IDLE, chest and head up, the pistol in his right hand
        out[n++] = {at(.115f, .62f, .155f), at(.115f, .65f, .195f), .125f * std::min(1.2f, k), HIT_HEAD}; out[n++] = {at(.02f, .19f, -.34f), at(.09f, .39f, 0), .19f * k, HIT_BODY};
        out[n++] = {at(-.12f, .11f, -1.14f), at(-.07f, .12f, -.44f), .09f * k, HIT_LEG}; out[n++] = {at(.28f, .11f, -1.10f), at(.18f, .12f, -.46f), .10f * k, HIT_LEG};
        out[n++] = {at(.22f, .44f, .04f), at(.14f, .44f, .50f), .06f * k, HIT_LIMB}; out[n++] = {at(-.04f, .42f, .04f), at(-.15f, .06f, .36f), .06f * k, HIT_LIMB};
        return n;
    }
    if (const f32 low = fallen(e); low > .02f) {            // from standing to hands and knees
        auto mix = [&](f32 r0, f32 u0, f32 f0, f32 r1, f32 u1, f32 f1) { return at(lerpf(r0, r1, low), lerpf(u0, u1, low), lerpf(f0, f1, low)); };
        out[n++] = {mix(0, h - .15f, .03f, 0, .62f, .50f), mix(0, h - .11f, .03f, 0, .64f, .54f), .125f * std::min(1.2f, k), HIT_HEAD}; out[n++] = {mix(0, h * .56f, 0, 0, .46f, -.18f), mix(0, h * .78f, 0, 0, .56f, .28f), .20f * k, HIT_BODY};
        for (const f32 x : {-.10f * k, .10f * k}) out[n++] = {mix(x, .08f, 0, x, .09f, -.62f), mix(x, h * .46f, 0, x, .34f, -.18f), .09f * k, HIT_LEG};
        for (const f32 x : {-.21f * k, .21f * k}) out[n++] = {mix(x, h * .76f, .03f, x, .52f, .26f), mix(x * .5f, h * .60f, .28f, x * 1.1f, .06f, .38f), .06f * k, HIT_LIMB};
        return n;
    }
    out[n++] = {at(0, h - .15f, .03f), at(0, h - .11f, .03f), .115f * std::min(1.2f, k), HIT_HEAD}; out[n++] = {at(0, h * .56f, 0), at(0, h * .78f, 0), .19f * k, HIT_BODY};
    for (const f32 x : {-.10f * k, .10f * k}) out[n++] = {at(x, .08f, 0), at(x, h * .46f, 0), .085f * k, HIT_LEG};
    // arms: around the gun when it is up, at the belt when it is low, on the rope above him
    if (rope) for (const f32 x : {-.15f, .15f}) out[n++] = {at(x, h * .80f, .08f), at(x * .4f, h * .98f, .22f), .055f, HIT_LIMB};
    else { const f32 hand = up ? h * .76f : h * .60f; out[n++] = {at(-.21f * k, h * .76f, .04f), at(-.02f, hand, .36f), .06f * k, HIT_LIMB}; out[n++] = {at(.21f * k, h * .76f, .02f), at(.12f, hand - .02f, .20f), .06f * k, HIT_LIMB}; }
    if (e.type == E::Juggernaut) out[n++] = {at(0, h * .60f, -.42f), at(0, h * .74f, -.42f), .17f, HIT_WEAK};                          // the pack on his back
    if (e.type == E::Heavy) out[n++] = {at(0, h * .56f, -.36f), at(0, h * .70f, -.36f), .15f, HIT_WEAK};                               // the drum his belt comes out of
    if (e.type == E::Riot) {                                // up: in front of him from the knees to the helmet, the shins stay bare. Open, while he shoots: turned aside to his left
        if (e.flags & EF_SHIELD_UP) for (const f32 x : {-.16f, .16f}) out[n++] = {at(x, .62f, .46f), at(x, 1.54f, .46f), .17f, HIT_SHIELD};
        else out[n++] = {at(-.50f, .62f, .10f), at(-.50f, 1.54f, .10f), .17f, HIT_SHIELD};
    }
    return n;
}
int enemy_body(const Enemy& e, HitShape (&out)[BODY_SHAPES]) {
    const Shown& q = shown_of(e); if (!shown_now(q, e)) return body_by_rule(e, out);
    const vec3 on = e.pos + vec3{0, e.rope_y, 0} - q.pos; for (int i = 0; i < q.n; i++) out[i] = {q.body[i].a + on, q.body[i].b + on, q.body[i].r, q.body[i].part};
    return q.n;
}
int enemy_body(const Enemy& e, HitShape (&out)[BODY_SHAPES], vec3 o, vec3 d, f32 len, f32 grow) {
    if (const Shown& q = shown_of(e); shown_now(q, e)) { const vec3 m = q.mid + e.pos + vec3{0, e.rope_y, 0} - q.pos - o; if (length2(m - d * clampf(dot(m, d), 0.f, len)) > (q.reach + grow) * (q.reach + grow)) return 0; }
    return enemy_body(e, out);
}
int enemy_hit_shapes(const Enemy& e, HitShape out[8]) { HitShape all[BODY_SHAPES]; const int n = std::min(8, enemy_body(e, all)); std::copy_n(all, n, out); return n; }
} // namespace bf
