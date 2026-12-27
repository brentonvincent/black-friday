// Dog, robot dog and drone. One clip at a time, each growing out of the motion of the last one, played at the speed the animal really runs; body, neck, turret and rotors move on top of that.
#include "client/characters_internal.h"
#include "ui/words.h"
namespace bf::people {
namespace {
struct Kind { const Skeleton* sk = nullptr; MeshId mesh = 0; explicit operator bool() const { return sk && mesh; } };
Kind kind(const char* skeleton, const char* mesh) { Kind k; if (vfs_exists(std::string("mesh/") + mesh + ".bfm")) { k.sk = skeleton_get(skeleton); k.mesh = gfx_mesh(mesh); } return k; }
// The same animal, but the way this map has it (data/map/<id>_theme.json, "models"): another skin on the same bones. Looked up once per map.
struct Here { Kind k; u32 turn = 0; const Kind& operator()(const char* skeleton, const char* mesh) { if (turn != theme_turn()) { turn = theme_turn(); const std::string_view o = theme().model(mesh); k = o == mesh ? Kind{} : kind(skeleton, std::string(o).c_str()); if (!k) k = kind(skeleton, mesh); } return k; } };
const Kind& dogs() { static Here k; return k("dog", "chr_dog"); }
Pose pose, extra; std::vector<mat4> skin;

// at >= 0: this moment of the clip. Gaits keep their step when one follows the other.
void play(const Skeleton& sk, Beast& b, const char* name, f32 rate, f32 at, f32 dt, f32 blend) {
    const i32 c = std::max(0, sk.find_clip(name)); if (c >= (i32)sk.clips.size()) { pose_bind(sk, pose); return; }
    if (b.clip != c) { f32 step = 0; if (b.clip >= 0) { const Clip& o = sk.clips[(size_t)b.clip]; if (o.stride > 0 && sk.clips[(size_t)c].stride > 0 && o.duration() > 0) step = std::fmod(b.t, o.duration()) / o.duration(); b.flow.change(blend); } b.clip = c; b.t = step * sk.clips[(size_t)c].duration(); }
    b.t = at >= 0 ? at : b.t + dt * rate; pose_sample(sk, c, b.t, pose); b.flow.apply(pose, dt);
}
void add(const Skeleton& sk, const char* name, f32 t) { const i32 c = sk.find_clip(name); if (c < 0 || t >= sk.clips[(size_t)c].duration()) return; pose_sample(sk, c, t, extra); pose_add(pose, extra, 1.f); }
void flinch(const Skeleton& sk, f32 t, f32 most) { const i32 c = t < .40f ? sk.find_clip("hit") : -1; if (c < 0) return; pose_sample(sk, c, t, extra); pose_blend(pose, extra, most * smooth01(t / .05f) * (1 - smooth01((t - .12f) / .28f))); }      // a hit goes through the body while the legs run on
f32 pace(const Skeleton& sk, const char* name, f32 speed) { const i32 c = sk.find_clip(name); if (c < 0 || sk.clips[(size_t)c].stride < .1f || sk.clips[(size_t)c].duration() < .05f) return 1; return clampf(speed * sk.clips[(size_t)c].duration() / sk.clips[(size_t)c].stride, .4f, 2.2f); }
void moves(Beast& b, const Moving& m, f32 dt) {
    b.vel = b.fresh ? m.vel : damp(b.vel, m.vel, 14.f, dt); b.shot += dt; b.hurt += dt; b.bite += dt;
}
// On stairs the body leans along them, and every paw stands on a step of its own. One that swings goes over the edges in between. hang: how high the joint `tip` is over the floor when the paw stands.
struct Paw { i32 upper, mid, end, tip; f32 hang; };
void on_ground(const Skeleton& sk, Beast& b, const Moving& m, const Paw (&paws)[4], f32 roll, f32 dt) {
    const vec3 to = m.pos + b.vel * .12f; bool ahead = false; if (m.world && !m.dead) { const RayHit h = m.world->ray({to.x, to.y + .6f, to.z}, {0, -1, 0}, 1.2f, COL_BLOCKS_MOVE); ahead = h.hit && std::fabs(h.pos.y - m.pos.y) > .05f; }
    b.feel(m.world, m.pos, {b.vel.x, 0, b.vel.z}, ahead, b.fresh, !m.world, dt); const vec3 f = dir_from_yaw_pitch(m.yaw, 0), base = m.pos + vec3{0, b.off, 0};
    const f32 nose = std::atan(b.hill.x * f.x + b.hill.z * f.z) * b.incline, side = std::atan(b.hill.x * -f.z + b.hill.z * f.x) * b.incline * .6f; b.x = mat_trs(base, quat_yaw(m.yaw) * quat_axis({1, 0, 0}, nose) * quat_axis({0, 0, 1}, side - roll));
    if (b.incline <= .01f || !m.world) { for (f32& i : b.paw) i = 0; return; }
    const quat q = quat_from_mat(b.x); for (int i = 0; i < 4; i++) {
        const Paw& w = paws[i]; if (w.upper < 0 || w.mid < 0 || w.end < 0 || w.tip < 0) continue;
        const vec3 tip = mul_point(b.x, b.model[(size_t)w.tip].pos()); const f32 plane = base.y + b.hill.x * (tip.x - base.x) + b.hill.z * (tip.z - base.z), up = tip.y - plane - w.hang; const RayHit h = m.world->ray({tip.x, plane + .45f, tip.z}, {0, -1, 0}, .9f, COL_BLOCKS_MOVE);
        const f32 stands = h.hit && std::fabs(h.pos.y - plane) < .25f ? h.pos.y - plane : 0.f, want = lerpf(stands, .115f, smooth01((up - .012f) / .05f)) * b.incline; b.paw[i] = b.fresh ? want : damp(b.paw[i], want, want > b.paw[i] ? 45.f : 26.f, dt); if (std::fabs(b.paw[i]) < .004f) continue;
        const mat4 e = b.model[(size_t)w.end]; const quat r = quat_from_mat(e); ik_two_bone(sk, pose, b.model, w.upper, w.mid, w.end, e.pos() + rotate(conj(q), vec3{0, b.paw[i], 0}), b.model[(size_t)w.mid].pos(), 1.f, &r);
    }
}
}
const Skeleton* dog_skeleton() { return dogs().sk; } MeshId dog_mesh() { return dogs() ? dogs().mesh : 0; }

// A dead dog stops snarling: jaw, lips, tongue and ears have no bodies of their own in the ragdoll, so they sink into the last key of `death`. w = 0..1.
void dog_slack(const Skeleton& sk, std::vector<mat4>& model, f32 w) {
    static const i32 head = sk.find_bone("head"), clip = sk.find_clip("death"); if (head < 0 || clip < 0 || model.size() != sk.bones.size() || w <= 0) return;
    static const Pose end = [&] { Pose p; pose_sample(sk, clip, 1e3f, p); return p; }(); static std::vector<mat4> was; was = model; static std::vector<u8> face; face.assign(model.size(), 0);
    for (size_t i = (size_t)head + 1; i < model.size(); i++) if (const i32 up = sk.bones[i].parent; up == head || (up > head && face[(size_t)up])) {
        const mat4 now = inverse_affine(was[(size_t)up]) * was[i]; face[i] = 1; model[i] = model[(size_t)up] * mat_trs(lerp(now.pos(), end[i].t, w), nlerp(quat_from_mat(now), end[i].r, w));
    }
}

// A dog that dies on its feet sinks onto its folded legs and would stay there as if it were alive. So for a moment its weight rolls it onto its side: to the right (way = 1) or to the left (-1), quickly while its back is up, slower the closer it gets.
void dog_tips(Ragdoll& r, f32 way, f32 dt) {
    constexpr f32 PULL = 300, GAIN = 80, UNTIL = 1.2f;    // N, N per rad/s, s. Of 480 dogs shot while standing, trotting, running and leaping 90 stayed on the belly without it, with it none
    if (r.asleep || r.age > UNTIL || r.parts.size() < 2 || dt <= 0) return;
    const f32 fade = smooth01((UNTIL - r.age) * 5);
    for (int i = 0; i < 2; i++) {                           // hips and chest
        const auto& p = r.parts[(size_t)i]; const vec3 up = rotate(p.q, {0, 1, 0}), side = rotate(p.q, {way, 0, 0}); const f32 rolls = dot(p.w, cross(up, side)), want = clampf(up.y * 8, -3.f, 5.f);
        const vec3 push = side * (clampf((want - rolls) * GAIN, -PULL, PULL) * .5f * fade * std::min(dt, .05f)); ragdoll_push(r, p.x + up * .10f, push, .06f); ragdoll_push(r, p.x - up * .10f, push * -1.f, .06f);
    }
}

bool dog_pose(const Skeleton& sk, Beast& b, const Enemy& e, const Moving& m, f32 dt, f64) {
    moves(b, m, dt); const f32 speed = std::sqrt(b.vel.x * b.vel.x + b.vel.z * b.vel.z), turn = b.fresh || dt <= 0 ? b.bank : wrap_pi(m.yaw - b.wag) / dt; b.bank = damp(b.bank, clampf(turn, -6.f, 6.f), 9.f, dt); b.wag = m.yaw;
    const char* c; f32 at = -1, blend = .20f; const bool running = b.clip >= 0 && sk.clips[(size_t)b.clip].name == "run", trotting = b.clip >= 0 && sk.clips[(size_t)b.clip].name == "trot";
    if (e.state == EState::Leap) { c = "leap"; at = std::min(.75f, e.state_t); blend = .08f; } else if (e.state == EState::Aim) { c = "leap_windup"; at = std::min(.30f, e.state_t); blend = .12f; }
    else if (b.bite < .95f) { c = "bite"; at = b.bite; blend = .10f; }
    else if (speed > (running ? 3.9f : 4.6f)) c = "run"; else if (speed > (trotting || running ? 1.4f : 1.8f)) c = "trot"; else if (speed > .2f) c = "walk"; else if (e.state == EState::Idle || m.near > 9.f) c = "idle"; else { c = "bark"; }
    if (m.near < 1.7f && speed < 1.2f && e.state != EState::Leap && e.state != EState::Aim && e.state != EState::Idle && b.bite > 1.3f) { b.bite = 0; c = "bite"; at = 0; blend = .12f; }
    play(sk, b, c, pace(sk, c, speed), at, dt, blend); if (e.state != EState::Leap) flinch(sk, b.hurt, .55f);
    // The body bends into a turn, and the head stays on whoever he is after.
    static const i32 spine[3] = {sk.find_bone("spine_01"), sk.find_bone("spine_02"), sk.find_bone("spine_03")}, neck[3] = {sk.find_bone("neck"), sk.find_bone("neck_02"), sk.find_bone("head")}; pose_to_model(sk, pose, b.model);
    const f32 bend = clampf(b.bank * .07f, -.38f, .38f); if (std::fabs(bend) > .01f) aim_chain(sk, pose, b.model, spine, {0, 0, -1}, dir_from_yaw_pitch(bend, 0), 1.f);
    b.lean.x = b.fresh ? 0.f : damp(b.lean.x, clampf(wrap_pi(m.aim - m.yaw) - bend, -.9f, .9f), 7.f, dt); if (std::fabs(b.lean.x) > .01f && b.bite > .95f) aim_chain(sk, pose, b.model, neck, {0, 0, -1}, dir_from_yaw_pitch(b.lean.x, 0), 1.f);
    const f32 roll = clampf(-b.bank * speed * .010f, -.22f, .22f); static const Paw paws[4] = {{sk.find_bone("upperarm_l"), sk.find_bone("forearm_l"), sk.find_bone("hand_l"), sk.find_bone("fingers_l"), .02f}, {sk.find_bone("upperarm_r"), sk.find_bone("forearm_r"), sk.find_bone("hand_r"), sk.find_bone("fingers_r"), .02f}, {sk.find_bone("thigh_l"), sk.find_bone("calf_l"), sk.find_bone("foot_l"), sk.find_bone("toe_l"), .02f}, {sk.find_bone("thigh_r"), sk.find_bone("calf_r"), sk.find_bone("foot_r"), sk.find_bone("toe_r"), .02f}};
    on_ground(sk, b, m, paws, roll, dt); b.fresh = false; return true;
}

void robodog_draw(Scene& out, Beast& b, u32 id, const Enemy& e, const Moving& m) {
    static Here foe_, ally_; const Kind &foe = foe_("robodog", "chr_robodog"), &ally = ally_("robodog", "chr_robodog_ally"); const Kind& h = e.team == TEAM_PLAYERS && ally ? ally : foe; if (!h.sk) return;
    const Skeleton& sk = *h.sk; moves(b, m, out.dt); const f32 speed = std::sqrt(b.vel.x * b.vel.x + b.vel.z * b.vel.z), dt = out.dt; const bool off = m.dead || e.state == EState::Knocked, boot = e.state == EState::Booting; b.wag = off || boot || speed > .12f || e.team != TEAM_PLAYERS || e.state != EState::Idle ? 0 : b.wag + dt;
    const bool running = b.clip >= 0 && sk.clips[(size_t)b.clip].name == "run"; const char* c = off ? "shutdown" : boot ? "boot" : speed > (running ? 2.7f : 3.4f) ? "run" : speed > .12f ? "walk" : b.wag > 3.f && sk.find_clip("sit") >= 0 ? "sit" : "idle";
    play(sk, b, c, pace(sk, c, speed), e.state == EState::Dead ? 1e3f : off ? e.state_t : boot ? e.state_t * 1.62f : -1.f, dt, b.wag > 3.f ? .6f : .22f); if (!off && !boot) add(sk, "fire", b.shot);
    if (!off && !boot) flinch(sk, b.hurt, .8f);
    static const i32 gy = sk.find_bone("gun_yaw"), gp = sk.find_bone("gun_pitch"); b.lean = b.fresh ? vec3{} : damp(b.lean, off || boot ? vec3{} : vec3{wrap_pi(m.aim - m.yaw), m.pitch, 0}, 14.f, dt); if (gy >= 0 && gp >= 0) { pose[(size_t)gy].r = pose[(size_t)gy].r * quat_axis({0, 1, 0}, b.lean.x); pose[(size_t)gp].r = pose[(size_t)gp].r * quat_axis({1, 0, 0}, clampf(b.lean.y, -.7f, 1.f)); }
    pose_to_model(sk, pose, b.model); static const Paw paws[4] = {{sk.find_bone("thigh_fl"), sk.find_bone("shank_fl"), sk.find_bone("foot_fl"), sk.find_bone("foot_fl"), .03f}, {sk.find_bone("thigh_fr"), sk.find_bone("shank_fr"), sk.find_bone("foot_fr"), sk.find_bone("foot_fr"), .03f}, {sk.find_bone("thigh_rl"), sk.find_bone("shank_rl"), sk.find_bone("meta_rl"), sk.find_bone("foot_rl"), .03f}, {sk.find_bone("thigh_rr"), sk.find_bone("shank_rr"), sk.find_bone("meta_rr"), sk.find_bone("foot_rr"), .03f}};
    on_ground(sk, b, m, paws, 0, dt); skin.resize(sk.bones.size()); model_to_skin(sk, b.model, skin.data());
    b.fresh = false; if (!h.mesh) return;                   // rules and tests run without a renderer: he moves all the same
    Scene::Past& past = out.past[(u64)h.mesh << 32 | id]; const mat4 prev = past.frame + 1 == out.frame_no ? past.x : b.x; past.frame = out.frame_no; past.x = b.x; DrawItem& d = out.skinned(h.mesh, b.x, prev, skin, id); d.emissive = off ? std::max(0.f, 1.f - e.state_t * .9f) : boot ? sat(e.state_t * 1.2f - .2f) : 1.f;
    vec3 p; quat r; i32 bone = -1; if (const Gun& g = gun_of(e.gun); g && gfx_socket(h.mesh, "gun", p, r, &bone) && bone >= 0) gun_draw(out, b.x * b.model[(size_t)bone] * mat_trs(p, r), e.gun, 0, id + 1, 0, 0, 0, nullptr);
    b.fresh = false;
}

// The red lamp of a bomb: on a body that beeps, and on a kamikaze.
void red_lamp(Scene& out, vec3 at, f32 power, f32 size) {
    Light l; l.pos = at; l.color = {1.f, .055f, .03f}; l.intensity = 4.2f * power; l.radius = 6.5f; l.source_radius = .10f; out.lights.push_back(l);
    static const u16 tex = fx_sprite("glow"); Sprite g; g.pos = at; g.size = size; g.color = {1.6f, .09f, .05f, 1.f}; g.tex = tex; g.flags = SPRITE_ADDITIVE | SPRITE_SOFT; out.sprites.push_back(g);
}
static const mat4 CHARGE = mat_trs({0, .050f, -.03f}, quat_axis({1, 0, 0}, -.10f), {1.15f, 1.15f, 1.15f});      // how the warhead hangs under it
void drone_draw(Scene& out, Beast& b, u32 id, const Enemy& e, const Moving& mo) {
    const MeshId foe = thing("drone"), ally = thing("drone_ally"), blade = thing("drone_rotor"), blur = thing("drone_rotor_blur"); const MeshId m = e.team == TEAM_PLAYERS && ally ? ally : foe; const f32 dt = out.dt;
    moves(b, mo, dt); const vec3 v = rotate(quat_yaw(-mo.yaw), b.vel); b.lean = b.fresh ? vec3{} : damp(b.lean, vec3{clampf(v.z * .055f, -.42f, .42f), 0, clampf(-v.x * .055f, -.42f, .42f)}, 6.f, dt);
    const bool bomb = dives(e), leaps = bomb && e.state == EState::Leap; if (leaps && length2(mo.vel) > 1.f) b.lean = damp(b.lean, vec3{clampf(std::asin(clampf(normalize(mo.vel).y, -1.f, 1.f)) * .9f - .30f, -1.3f, .5f), 0, b.lean.z}, 9.f, dt);      // nose first
    const f32 fall = e.state == EState::Dead ? 1.2f : mo.dead ? std::min(e.state_t, 1.2f) : 0, wobble = b.hurt < .6f && !mo.dead ? std::sin(b.hurt * 34.f) * .22f * (1.f - b.hurt / .6f) : 0; b.spin = std::fmod(b.spin + dt * 95.f * std::max(0.f, 1.f - fall), TAU * 8.f);
    const f32 bob = mo.dead ? 0 : .02f * std::sin((f32)out.time * 2.3f + (f32)(id % 13)), kick = b.shot < .1f ? .05f * (1.f - b.shot * 10.f) : 0; const mat4 x = mat_trs(mo.pos + vec3{0, .15f + bob, 0}, quat_yaw(mo.yaw) * quat_axis({1, 0, 0}, b.lean.x + fall * 2.45f + kick) * quat_axis({0, 0, 1}, b.lean.z + fall * .16f + wobble)) * mat_trs({0, -.15f, 0}, {});
    b.x = x; b.fresh = false; if (!m) return;
    out.moving(m, x, id).emissive = 1.f - std::min(1.f, fall); static const char* spot[4] = {"rotor_0", "rotor_1", "rotor_2", "rotor_3"};
    for (int i = 0; i < 4; i++) { vec3 p; quat r; if (!gfx_socket(m, spot[i], p, r)) continue; if (blade) out.moving(blade, x * mat_trs(p, r * quat_yaw(i & 1 ? b.spin : -b.spin)), id + 1 + (u32)i, DRAW_NO_SHADOW); if (blur && fall < .15f) out.moving(blur, x * mat_trs(p, r * quat_yaw(i & 1 ? b.spin * .13f : -b.spin * .13f)), id + 1 + (u32)i, DRAW_NO_SHADOW); }
    if (bomb) {                                             // a kamikaze: the warhead under its belly, and a lamp that blinks faster the closer it is
        static const MeshId charge = thing("eq_rocket_small"); if (charge) out.moving(charge, x * CHARGE, id + 6); b.wag = std::fmod(b.wag + dt * dive_rate(e.state, mo.near), 64.f);
        if (b.wag - std::floor(b.wag) < .5f) red_lamp(out, mul_point(x, {0, .02f, -.13f}), e.state == EState::Aim || leaps ? .8f : .35f, e.state == EState::Aim || leaps ? .52f : .30f);
    }
    b.fresh = false;
}
} // namespace bf::people
namespace bf {
bool machine_here(EnemyType t) { return is_machine(t) || (t < EnemyType::COUNT && !theme().machines.empty() && theme().machine(edef(t).name)); }
} // namespace bf
