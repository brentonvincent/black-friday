// Where the player's eye is and what small motions it makes. All offsets are deliberately tiny: body weight should be felt, never seen as swimming.
// Rule: nothing here may turn the view away from where the bullets go for longer than a blink. Walking, breathing and leaning therefore only move or roll
// the eye; turning offsets come from impacts (landing, hits, explosions) and die within a third of a second.
#include "client/client.h"
#include "game/falls.h"
namespace bf {
namespace {
struct Kick { f32 x = 0, v = 0; void step(f32 stiff, f32 damp_, f32 dt) { for (f32 left = dt; left > 0; left -= .004f) { f32 h = std::min(left, .004f); v += (-stiff * x - damp_ * v) * h; x += v * h; } } };   // small fixed steps: same motion at 30 and 300 fps
struct State {
    TickTrack eye[SIM_PLAYERS], recoil[SIM_PLAYERS], look[SIM_PLAYERS], gait;                               // look: x = pitch, angle = yaw
    bool aim_live = false; f32 aim_yaw = 0, aim_pitch = 0; Kick dip, dip_pitch, hurt_pitch, hurt_roll, push, shot_roll, fov_kick;
    f32 bob = 0, sprint = 0, slide = 0, lean = 0, peek = 0, down_roll = 0, shake = 0, shake_len = .3f; f64 t = 0; u32 rng = 1;
    f32 dead_t = -1; vec3 dead_eye; f32 dead_yaw = 0; int watch = -1, watch_dir = 1; vec3 follow; bool follow_ok = false;
    std::string marker; f64 marker_t = 0; f64 fell_at[SIM_PLAYERS] = {-1, -1, -1, -1};      // fell_at: when he left the map
};
State g;
f32 hash1(u32 n) { n = (n << 13) ^ n; n = n * (n * n * 15731u + 789221u) + 1376312589u; return 1.f - (f32)(n & 0x7fffffffu) / 1073741824.f; }
f32 noise(f64 t, u32 seed) { f64 fl = std::floor(t); u32 i = (u32)(i64)fl; f32 f = smooth01((f32)(t - fl)); return lerpf(hash1(i * 7919u + seed), hash1((i + 1) * 7919u + seed), f); }   // -1..1, smooth
f32 rnd() { g.rng = g.rng * 1664525u + 1013904223u; return (f32)(g.rng >> 8) / 8388608.f - 1.f; }
bool someone(const Sim& s, int i) { return i >= 0 && i < SIM_PLAYERS && s.players[i].active && s.players[i].stance != Stance::Dead; }
}

f32 fov_y_from_deg(f32 deg) { return 2.f * std::atan(std::tan(clampf(deg, 40.f, 130.f) * DEG * .5f) * 9.f / 16.f); }
f32 fall_shown(const Sim& s, int i, f32 alpha) {
    if (i < 0 || i >= SIM_PLAYERS) return 0; const f32 gone = fall_gone(s, i); f64& at = g.fell_at[i]; if (gone <= 0) { at = -1; return 0; }
    if (at < 0 || at > s.time) at = s.time - gone; const f32 t = std::min((f32)(s.time - at) + alpha * TICK, 6.f); return 13.f * t + 4.9f * t * t;
}
f32 camera_zoom(const Player& p) { return std::max(1.f, player_zoom(p)); }
void camera_reset() { std::string m = g.marker; g = State{}; g.marker = m; }
void camera_aim(f32 yaw, f32 pitch) { g.aim_live = true; g.aim_yaw = yaw; g.aim_pitch = pitch; }
void camera_shake(f32 amount, f32 seconds) { amount = sat(amount); if (amount >= g.shake) { g.shake = amount; g.shake_len = clampf(seconds, .08f, 2.f); } else g.shake = std::min(1.f, g.shake + amount * .35f); }
void camera_spectate(int step) { g.watch_dir = step < 0 ? -1 : 1; g.watch = g.watch < 0 ? 0 : g.watch + (step < 0 ? SIM_PLAYERS - 1 : 1); g.follow_ok = false; }

bool camera_marker(const MapData& m, std::string_view name, vec3& pos, quat& rot, f32& fov_y) {
    for (auto& k : m.markers) if (k.kind == "camera" && k.name == name) { pos = k.pos; rot = quat_yaw_pitch_roll(k.yaw, k.a, 0); fov_y = k.b > .05f ? k.b : fov_y_from_deg(gfx_settings().fov_deg); return true; }
    return false;
}
void camera_menu(const MapData& m, std::string_view marker, View& v, f32 dt) {
    if (g.marker != marker) { g.marker = marker; g.marker_t = 0; }
    g.marker_t += dt; vec3 p{0, 1.7f, 8}; quat r; f32 fov = fov_y_from_deg(gfx_settings().fov_deg);
    camera_marker(m, marker, p, r, fov); f32 t = (f32)g.marker_t; vec3 right = rotate(r, {1, 0, 0});
    // A camera on a slow slider with a hint of hand: 12 cm sideways, 4 cm up and down, under one degree of turn.
    v.eye = p + right * (.12f * std::sin(t * .21f)) + vec3{0, .04f * std::sin(t * .33f + 1.f) + .004f * noise(t * .8, 11), 0};
    v.rot = normalize(r * quat_yaw_pitch_roll((.7f * std::sin(t * .17f + 2.f) + .06f * noise(t * .7, 3)) * DEG, (.25f * std::sin(t * .26f) + .05f * noise(t * .9, 5)) * DEG, .04f * DEG * noise(t * .6, 7)));
    v.fov_y = fov; v.alpha = 1; v.third_person = false;
}

void camera_event(const SimEvent& e, const Sim& s, int me) {
    if (me < 0 || me >= SIM_PLAYERS) return;
    const Player& p = s.players[me];
    switch (e.type) {
        case Ev::PlayerShot: if (e.a == me && e.b > 0 && e.b < (int)WeaponId::COUNT) {
            const WeaponDef& w = wdef((WeaponId)e.b); f32 k = clampf(w.kick_back / .02f, .4f, 3.5f) * lerpf(1.f, .55f, p.ads);
            g.push.v += .11f * k; g.shot_roll.v += rnd() * .055f * k; g.fov_kick.v += .10f * k; } break;
        case Ev::Land: if (e.a == me) { f32 k = clampf((e.f - 1.5f) / 7.f, 0, 1.4f); g.dip.v -= 1.15f * k; g.dip_pitch.v -= .30f * k; g.shot_roll.v += rnd() * .08f * k; } break;
        case Ev::PlayerHurt: if (e.a == me) {
            vec3 to = normalize(vec3{e.dir.x, 0, e.dir.z}); f32 side = dot(to, vec3{std::cos(p.yaw), 0, -std::sin(p.yaw)}), front = dot(to, vec3{-std::sin(p.yaw), 0, -std::cos(p.yaw)}), k = clampf(e.f / 22.f, .25f, 1.6f);
            g.hurt_roll.v += side * .62f * k; g.hurt_pitch.v += front * .42f * k; camera_shake(.10f + .10f * k, .18f); } break;
        case Ev::DogBite: if (e.b == me) { g.hurt_roll.v += rnd() * .9f; camera_shake(.32f, .35f); } break;
        case Ev::Melee: if (e.a == me && e.b > 0) g.push.v += .16f; break;
        case Ev::CartHit: if (e.a == me) camera_shake(.10f + .02f * e.f, .2f); break;
        case Ev::PlayerSpawn: if (e.a == me) { std::string m = g.marker; g = State{}; g.marker = m; } break;
        case Ev::PlayerRevived: if (e.a == me) g.push.v += .1f; break;
        default: break;
    }
}

// Third-person view of a teammate, or of the place where we fell when nobody is left.
static void watch_view(const Sim& s, View& v, f32 dt) {
    int found = -1; if (g.watch < 0) g.watch = 0;
    for (int i = 0; i < SIM_PLAYERS; i++) { int k = (g.watch + (g.watch_dir > 0 ? i : SIM_PLAYERS - i)) % SIM_PLAYERS; if (k != v.me && someone(s, k)) { found = k; break; } }
    vec3 at, want; f32 yaw, pitch; f32 fov = fov_y_from_deg(gfx_settings().fov_deg);
    if (found >= 0) {
        g.watch = found; at = g.eye[found].pos(v.alpha) + vec3{0, .12f, 0}; yaw = g.look[found].angle(v.alpha); pitch = clampf(g.look[found].pos(v.alpha).x, -.9f, .7f);
        vec3 fwd = dir_from_yaw_pitch(yaw, pitch), right{std::cos(yaw), 0, -std::sin(yaw)}; want = at + right * .45f - fwd * 2.5f;
    } else {
        yaw = g.dead_yaw + (f32)g.t * .10f; pitch = -.42f; at = g.dead_eye; at.y = std::max(at.y - .9f, .4f); want = at - dir_from_yaw_pitch(yaw, pitch) * 3.4f;
    }
    vec3 d = want - at; f32 len = length(d); RayHit h = len > .01f ? s.world.sphere_cast(at, .18f, d / len, len, COL_BLOCKS_SIGHT) : RayHit{}; if (h.hit) want = at + d * (std::max(.25f, h.t - .05f) / len);
    if (!g.follow_ok || dist(g.follow, want) > 6.f) { g.follow = want; g.follow_ok = true; } else g.follow = damp(g.follow, want, 16.f, dt);
    v.eye = g.follow; v.rot = quat_yaw_pitch_roll(yaw, pitch, 0); v.fov_y = fov; v.third_person = true;
}

void camera_update(const Sim& s, View& v, f32 dt) {
    dt = clampf(dt, 0, .1f); g.t += dt; if (v.me < 0 || v.me >= SIM_PLAYERS) v.me = 0;
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& q = s.players[i]; q.active) { g.eye[i].push(s.tick, q.eye_pos());       /* q.eye already glides over steps */ g.look[i].push(s.tick, {q.pitch, 0, 0}, q.yaw); g.recoil[i].push(s.tick, {q.recoil_p, q.recoil_y, 0}); }
    const Player& p = s.players[v.me]; bool live = std::exchange(g.aim_live, false);
    if (!p.active) { v.eye = {0, 1.7f, 8}; v.rot = {}; v.fov_y = fov_y_from_deg(gfx_settings().fov_deg); v.third_person = false; return; }

    if (p.stance == Stance::Dead) {                         // sink to the floor, then watch the others
        if (g.dead_t < 0) { g.dead_t = 0; g.dead_eye = v.eye; g.dead_yaw = p.yaw; g.watch = -1; g.follow_ok = false; }
        g.dead_t += dt; f32 k = smooth01(g.dead_t / .9f);
        if (g.dead_t > 2.6f) { watch_view(s, v, dt); return; }
        vec3 eye = g.dead_eye; f32 floor = p.body.pos.y + .24f; eye.y = lerpf(eye.y, std::min(eye.y, floor), k * k);
        v.eye = eye; v.rot = quat_yaw_pitch_roll(g.dead_yaw, lerpf(p.pitch, .10f, k), .62f * k); v.fov_y = fov_y_from_deg(gfx_settings().fov_deg); v.third_person = false; return;
    }
    g.dead_t = -1; v.third_person = false;

    vec3 eye = g.eye[v.me].pos(v.alpha), vel = p.body.vel; f32 speed = std::sqrt(vel.x * vel.x + vel.z * vel.z);
    vec3 rec = g.recoil[v.me].pos(v.alpha); f32 yaw = live ? g.aim_yaw + rec.y : g.look[v.me].angle(v.alpha), pitch = live ? g.aim_pitch + rec.x : g.look[v.me].pos(v.alpha).x;
    vec3 right{std::cos(yaw), 0, -std::sin(yaw)}; f32 aim = smooth01(p.ads), steady = 1.f - .85f * aim; bool on_foot = p.body.grounded && (p.stance == Stance::Stand || p.stance == Stance::Crouch);

    // Walking: lowest when a foot lands, swaying toward the standing leg. step_phase comes from the rules, so sound and motion agree.
    g.gait.push(s.tick, {}, p.step_phase * PI); f32 phase = g.gait.angle(v.alpha), pace = on_foot ? clampf(speed / 4.2f, 0, 1.6f) : 0;
    g.bob = damp(g.bob, pace, on_foot ? 9.f : 5.f, dt); f32 b = g.bob * steady * (p.stance == Stance::Crouch ? .7f : 1.f);
    eye.y -= .0125f * b * std::cos(phase * 2.f); f32 sway = .0085f * b * std::sin(phase); f32 roll = .0030f * b * std::sin(phase);

    g.sprint = damp(g.sprint, on_foot && speed > 5.3f && aim < .2f ? 1.f : 0.f, 7.f, dt); g.slide = damp(g.slide, p.stance == Stance::Slide ? 1.f : 0.f, 11.f, dt);
    g.lean = damp(g.lean, p.stance == Stance::Downed ? 0.f : clampf(dot(vel, right) / 4.2f, -1.2f, 1.2f), 8.f, dt); roll -= g.lean * .0115f * (1.f - .6f * aim);   // under 0.8 degrees into the strafe
    g.peek = damp(g.peek, p.lean, 26.f, dt); roll -= g.peek * 7.5f * DEG;                          // round a corner his head really tips over
    roll += g.slide * .040f; roll += (p.stance == Stance::Mantle ? .03f : 0.f) * std::sin(PI * sat(p.act_t / std::max(.05f, p.act_len)));
    // Breathing only moves the eye, it never turns it, so an aimed shot still lands on the mark.
    f32 breath = lerpf(1.f, 2.2f, 1.f - sat(p.stamina)) * (1.f - .5f * aim); eye.y += .0026f * breath * std::sin((f32)g.t * lerpf(1.5f, 3.2f, 1.f - sat(p.stamina)));
    if (p.stance == Stance::Downed) { g.down_roll = damp(g.down_roll, .16f + .035f * std::sin((f32)g.t * .9f), 3.f, dt); } else g.down_roll = damp(g.down_roll, 0, 6.f, dt);
    roll += g.down_roll;

    g.dip.step(230.f, 23.f, dt); g.dip_pitch.step(260.f, 26.f, dt); g.hurt_pitch.step(240.f, 24.f, dt); g.hurt_roll.step(200.f, 21.f, dt); g.push.step(420.f, 33.f, dt); g.shot_roll.step(380.f, 27.f, dt); g.fov_kick.step(520.f, 36.f, dt);
    eye += rotate(quat_yaw(yaw), viewmodel_bend(p, dt));      // he bends down to what he sets on the floor
    const vec4 climb = viewmodel_climb(s, p, eye.y - p.eye, dt); eye += vec3{climb.x, climb.y, climb.z}; roll += climb.w;          // a small pull with every arm on a ladder, a shiver on the way down
    eye.y += clampf(g.dip.x, -.11f, .05f); pitch += clampf(g.dip_pitch.x, -.035f, .02f) + clampf(g.hurt_pitch.x, -.03f, .03f); roll += clampf(g.hurt_roll.x, -.05f, .05f) + clampf(g.shot_roll.x, -.012f, .012f);

    vec3 jolt; if (g.shake > 0) {
        f32 a = g.shake * g.shake; f64 t = g.t * 24.0; yaw += a * .020f * noise(t, 101); pitch += a * .024f * noise(t, 211); roll += a * .034f * noise(t * .8, 307); jolt = vec3{noise(t, 401), noise(t, 503), noise(t, 601)} * (.022f * a);
        g.shake = std::max(0.f, g.shake - dt / g.shake_len); }
    pitch = clampf(pitch, -89.f * DEG, 89.f * DEG); quat look = quat_yaw_pitch_roll(yaw, pitch, 0);
    v.eye = eye + right * sway + rotate(look, {0, 0, clampf(g.push.x, -.01f, .03f)}) + jolt;
    if (const f32 deep = fall_shown(s, v.me, v.alpha); deep > 0) { v.eye.y -= deep; roll += .30f * sat(deep / 40.f) + .02f * noise(g.t * 3.0, 701); }      // over the edge: he goes on falling and begins to turn
    v.rot = quat_yaw_pitch_roll(yaw, pitch, roll);

    f32 base = gfx_settings().fov_deg, wide = base + 3.5f * g.sprint + 5.f * g.slide + (p.drink_t > 0 ? 2.5f * smooth01(p.drink_t) : 0.f) + clampf(g.fov_kick.x, -.2f, .35f) * 6.f * (1.f - aim);
    v.fov_y = 2.f * std::atan(std::tan(fov_y_from_deg(wide) * .5f) / camera_zoom(p));
}
} // namespace bf
