// Everybody you can see: enemies, friends, your own body in mirrors and shadows, dogs, machines, and those who lie on the floor.
// This file reads the game state and says what each of them should be doing (`Ask`); how a person does it is in characters_rig.cpp. Only replicated state is used, so a guest sees the same as the host. Events make a hit or a death a little better, but nothing depends on them.
#include "client/characters_internal.h"
#include "ui/ui.h"
#include <chrono>
#include <memory>
namespace bf {
using namespace people;
namespace {
constexpr int FLOOR_MAX = 28;                               // bodies that may lie around. The oldest one nobody looks at goes first
constexpr f32 SCREEN = .105f, BOUNCE = .22f, TOGETHER = .60f, SEEN = 1.05f, ROPE_AHEAD = .23f;      // revive clips: the two stand (well, kneel and lie) this far apart. SEEN: the same for the eyes of the one who is helped, so that he has a face and two hands in front of him and not a black jacket (busy_at() in viewmodel.cpp reaches for that hand: change both). Rappel clip: the rope hangs that far in front of him

// ---- smooth place and direction between ticks and snapshots ----
struct Track {
    TickTrack move, aims; u32 tick = 0; f32 y = 0, step = 0, was_yaw = 0, was_aim = 0, late_yaw = 0, late_aim = 0; vec3 was, late, pos, vel; f32 yaw = 0, aim = 0, pitch = 0; bool fresh = true;
    // Corrections from the network and steps of the rules (onto a curb in one tick) are taken over at once but shown over a tenth of a second.
    void follow(u32 now, f32 alpha, vec3 at, f32 face, f32 look, f32 up, bool walks, vec3 sim_vel, f32 dt) {
        if (now != tick) { const f32 rise = y - at.y; if (!fresh && walks && std::fabs(rise) > .05f && std::fabs(rise) < .62f) step += rise; step *= std::exp(-12.f * TICK * (f32)std::min(now - tick, 60u)); y = at.y; tick = now; }
        move.push(now, at + vec3{0, step, 0}, face); aims.push(now, {up, 0, 0}, look); const vec3 p = move.pos(alpha); const f32 f = move.angle(alpha), l = aims.angle(alpha); pitch = aims.pos(alpha).x;
        if (fresh) { was = pos = p; vel = sim_vel; was_yaw = yaw = f; was_aim = aim = l; late = {}; late_yaw = late_aim = 0; fresh = false; return; }
        if (dt <= 0) { was = p; pos = p + late; was_yaw = f; was_aim = l; yaw = f + late_yaw; aim = l + late_aim; return; }
        const vec3 d = p - was; const f32 flat = std::sqrt(d.x * d.x + d.z * d.z), most = 13.f * dt + .035f; const bool elsewhere = length2(d) > 9.f; if (elsewhere) late = {}; else if (flat > most) { const f32 k = 1 - most / flat; late -= vec3{d.x * k, 0, d.z * k}; }
        was = p; late *= std::exp(-10.f * dt); const vec3 before = pos; pos = p + late; vel = elsewhere ? vec3{} : (pos - before) / dt; if (const f32 v = length(vel); v > 16.f) vel *= 16.f / v;
        auto turn = [&](f32 now_a, f32& old, f32& lag) { const f32 a = wrap_pi(now_a - old), lim = 15.f * dt + .02f; old = now_a; if (std::fabs(a) > lim) lag = wrap_pi(lag - (a - (a > 0 ? lim : -lim))); lag *= std::exp(-15.f * dt); return wrap_pi(now_a + lag); };
        yaw = turn(f, was_yaw, late_yaw); aim = turn(l, was_aim, late_aim);
    }
};
// The clock of an action runs on between two ticks; what the network says a little later or earlier makes it a little faster or slower.
struct Clock { f32 t = 0; int what = -1; f32 follow(int now, f32 told, f32 dt, f32 most = .4f) { if (const f32 miss = told - t - dt; now != what || std::fabs(miss) > .10f) { what = now; t = told; } else t += dt + clampf(miss, -most * dt, most * dt); return t; } };
struct Body {
    u32 owner = 0, seen = 0; bool fallen = false, fresh = true; Track at; Person man; Beast beast; u16 shots = 0; u8 hits = 0; const Outfit* wear = nullptr; f32 size = 1; vec4 tint{1, 1, 1, 1};
    std::vector<mat4> before; mat4 before_x; f32 before_dt = 0;        // the frame before the last living one: gives the ragdoll the swing of arms and legs
    Clock clock; f32 late = 0, rise = 9, crawl = 0, up = 9, air = 0, blinks = 0; Stance stance = Stance::Stand; vec3 shift, pull; TickTrack cart; f32 lamp = 0, help = 0, bounce = 0; vec3 bounce_at, lamp_at; bool lamp_known = false, drops = false, spares = false, slack = false, helped = false, roped = false, crawls = false, backs = false; mat4 lay_at; bool let_go = false; f32 talk = 0; i8 leg = 0, falls = -1; u32 leg_tick = 0; f32 gave = -1; f32 armor = 0; int plates = 3; f32 whirl = 0, whirls = 0; f32 slung = 0; mat4 slung_from; i8 puts = 0; bool stands = false; vec3 spot; f32 spot_yaw = 0, lets_go = 0, scan = 9;       // scan: how long ago his scanner found somebody. puts: he sets something down (1 on the floor, 2 into a cart), it will stand at spot; lets_go: from then on it is on its way there, stands: the rules have already put it there. whirl: how far the barrels of his Spin Cycle have turned (radians), whirls: how fast (0..1). slung: his big gun on the way to his back when he goes down (0..1), seen from the chest. let_go: the shield this Riot had has become the one on the floor. leg: the one hit last (0 right, 1 left) and when; falls: the one that has just given way under him, -1 none; gave: how long ago. slack: the string of his crossbow, from the shot until he draws it
};
// Something heavy that he held: it tips over and lies flat, or it drops and stands.
struct Loose { MeshId mesh = 0; vec3 at, low; quat turn, held; f32 fall = 0, tilt = 0, swing = 0, high = 1, wide = .3f, floor = 0, thick = .02f, t = 9; bool tips = false, rests = false; };      // low: middle of its lower edge as seen from its origin, at: the same in the world. held: how it was in his hand beyond that, gone after a moment
struct Fallen { u32 id = 0; i8 player = -1; u8 what = 0; Ragdoll fall; const Skeleton* sk = nullptr; MeshId mesh = 0; mat4 x; f32 age = 0, led = 1, tips = 1, tipping = 0; vec3 over; u64 led_part = 0, gone = 0; std::vector<mat4> model, skin; vec4 tint; u32 key = 0; bool still = false, limp = false, bomb = false; Loose thing; Bare bare; };      // what: 0 person, 1 dog. limp: hit in the head, his muscles let go at once. bare: what is left on his head
u64 broken_off(const Body& b) { u64 m = 0; for (int i = b.plates; i < 3 && b.wear; i++) m |= b.wear->plate[2 - i]; return m; }
std::unique_ptr<Body> enemy[MAX_ENEMIES], friend_[SIM_PLAYERS]; std::vector<std::unique_ptr<Fallen>> on_floor; u32 floor_key = 0; f64 spent = 0;
struct Blast { vec3 pos; f32 radius = 0; u32 tick = 0; } blasts[6]; int blast_at = 0;
struct Shot { u32 id = 0; vec3 dir; u8 part = 0; WeaponId gun = WeaponId::None; } kills[16]; int kill_at = 0;
int looks = -1;                                             // through whose eyes the last picture was seen, -1 = nobody's
std::vector<mat4> skin;

bool one_hand(WeaponId g) { return g != WeaponId::None && !wdef(g).two_handed; }
mat4 last_place(Scene& out, MeshId m, u32 key, const mat4& x) { Scene::Past& p = out.past[(u64)m << 32 | key]; const mat4 prev = p.frame + 1 == out.frame_no ? p.x : x; p.frame = out.frame_no; p.x = x; return prev; }
// Glass that glows only while the lamp is on, and the small lamps that go out with their owner, are parts of the same mesh: drawn once more by themselves with their own brightness.
void draw_skinned(Scene& out, MeshId m, const mat4& x, std::span<const mat4> bones, u32 key, vec4 tint, u32 flags, u64 apart, f32 glow, u64 gone = 0) {
    const mat4 prev = last_place(out, m, key, x); { DrawItem& d = out.skinned(m, x, prev, bones, key, flags); d.tint = tint; d.submesh_mask = ~(apart | gone); } if (apart) { DrawItem& d = out.skinned(m, x, prev, bones, key, flags); d.tint = tint; d.submesh_mask = apart; d.emissive = glow; }
}

// ---- the dead ----
vec3 push_of(const Sim& s, vec3 at, vec3 dir, u32 id, u8 part, vec3& where, f32 height, bool& blown) {      // blown: it was no bullet, a blast throws him
    blown = false; f32 power = 45.f; f32 up = part == HIT_HEAD ? .93f : part == HIT_LEG ? .28f : part == HIT_LIMB ? .60f : .70f; for (const Shot& k : kills) if (k.id == id && id) { dir = k.dir; const WeaponClass c = k.gun == WeaponId::None ? WeaponClass::Rifle : wdef(k.gun).cls; power = c == WeaponClass::Pistol ? 26.f : c == WeaponClass::MachinePistol || c == WeaponClass::Smg ? 32.f : c == WeaponClass::Shotgun ? 150.f : c == WeaponClass::Sniper || c == WeaponClass::Crossbow ? 95.f : c == WeaponClass::Melee ? 40.f : 50.f; up = k.part == HIT_HEAD ? .93f : k.part == HIT_LEG ? .28f : k.part == HIT_LIMB ? .60f : .70f; }
    where = at + vec3{0, height * up, 0}; vec3 push = normalize(dir) * power;
    for (const Blast& b : blasts) if (vec3 d = where - b.pos; b.radius > 0 && s.tick - b.tick < 12 && length(d) < b.radius) { const f32 near = 1 - length(d) / b.radius; push = normalize(d + vec3{0, .6f, 0}) * lerpf(150.f, 400.f, near); where = at + vec3{0, height * .5f, 0}; blown = true; }
    return push;
}
Fallen& drop_body(const Skeleton* sk, MeshId mesh, u32 id, int player, u8 what) {
    auto f = std::make_unique<Fallen>(); f->id = id; f->player = (i8)player; f->what = what; f->sk = sk; f->mesh = mesh; f->key = scene_key(KeyKind::Enemy, 512 + floor_key++ % 40000); on_floor.push_back(std::move(f)); return *on_floor.back();
}
void fall(const Sim& s, Body& b, const Skeleton& sk, MeshId mesh, const std::vector<mat4>& pose, const mat4& x, u32 id, int player, u8 what, vec3 dir, u8 part, f32 girth, f32 height) {
    Fallen& f = drop_body(&sk, mesh, id, player, what); f.x = x; f.tint = b.tint; f.model = pose; f.fall.girth = girth; vec3 where; bool blown; const vec3 push = push_of(s, b.at.pos, dir, id, part, where, height, blown); const bool swing = b.before.size() == pose.size() && b.before_dt > 1e-4f && b.before_dt < .1f;
    ragdoll_start(f.fall, sk, pose, x, swing ? vec3{} : b.at.vel, where, push); if (swing) ragdoll_motion(f.fall, sk, b.before, b.before_x, b.before_dt);
    { const vec3 side = mul_dir(x, {1, 0, 0}); const f32 across = dot(push, side); f.tips = std::fabs(across) > length(push) * .15f ? (across > 0 ? 1.f : -1.f) : id & 1 ? 1.f : -1.f; }
    if (b.wear) { f.led_part = b.wear->led | b.wear->lens; f.gone = broken_off(b); } b.fallen = true; if (what || blown || !f.fall.active) return;
    const Rig& r = *rig(); auto place = [&](Bn n) { return mul_point(x, pose[(size_t)r.b[n]].pos()); };
    if (part == HIT_HEAD) {                                 // the head snaps back before the rest of him knows about it, whatever he wore on it flies off, and he goes down like a sack
        const vec3 way = normalize(vec3{push.x, 0, push.z}); ragdoll_push(f.fall, place(HEAD) + vec3{0, .17f * length(x.col3(0)), 0}, way * 27.f + vec3{0, 8.f, 0}, .03f); f.limp = true;
        if (b.wear && player < 0) f.bare = hat_off(*b.wear, x, pose, b.tint, b.at.vel, way, clampf(length(push) / 50.f, .6f, 1.7f), id);
    } else if (part == HIT_LEG && b.falls >= 0) {           // the leg is gone from under him: he falls ahead and over it
        const vec3 ahead = normalize(mul_dir(x, {0, 0, -1})), aside = normalize(mul_dir(x, {b.falls ? -1.f : 1.f, 0, 0})); ragdoll_push(f.fall, place(PELVIS), ahead * 70.f + aside * 22.f, .06f); ragdoll_push(f.fall, place(NECK), ahead * 58.f + aside * 60.f, .12f); f.tips = b.falls ? -1.f : 1.f;
    }
}
}
bool people::in_view(const Sim& s, const View& v, vec3 at) {
    const vec3 d = at - v.eye; const f32 l = length(d); if (l < 3.f) return true; if (l > 70.f || dot(d / l, rotate(v.rot, {0, 0, -1})) < .55f) return false; return !s.world.blocked(v.eye, at + vec3{0, .35f, 0}, COL_BLOCKS_SIGHT);
}
namespace {
// A standing plank goes over slowly, then ever faster, hits the floor and gives one short bounce.
void let_go(const Sim& s, Loose& l, MeshId mesh, const mat4& held, bool tips) {
    const aabb& b = gfx_mesh_info(mesh).bounds; l = Loose{}; l.mesh = mesh; l.low = {(b.lo.x + b.hi.x) * .5f, b.lo.y, (b.lo.z + b.hi.z) * .5f}; l.high = std::max(.1f, b.hi.y - b.lo.y); l.wide = (b.hi.x - b.lo.x) * .5f; l.thick = (b.hi.z - b.lo.z) * .5f; l.tips = tips; l.t = 0; l.turn = quat_yaw(yaw_from_dir(mul_dir(held, {0, 0, -1}))); l.at = mul_point(held, l.low); const RayHit h = s.world.ray(l.at + vec3{0, .4f, 0}, {0, -1, 0}, 3.f, COL_BLOCKS_MOVE); l.floor = h.hit ? h.pos.y : l.at.y; l.swing = 1.6f; l.at.y = std::max(l.at.y, l.floor);
    if (tips && s.world.ray(l.at + vec3{0, .25f, 0}, rotate(l.turn, {0, 0, -1}), l.high, COL_BLOCKS_MOVE).hit) l.turn = l.turn * quat_yaw(PI);      // no room that way: it falls the other way
    if (tips) { const vec3 up = rotate(conj(l.turn), mul_dir(held, {0, 1, 0})); l.tilt = clampf(std::atan2(-up.z, up.y), 0.f, 1.2f); } l.held = quat_axis({1, 0, 0}, l.tilt) * conj(l.turn) * quat_from_mat(held);
}
mat4 loose_place(const Loose& l) { return mat_trs(l.at + vec3{0, l.tips ? l.thick * std::sin(l.tilt) : 0.f, 0}, l.turn * quat_axis({1, 0, 0}, -l.tilt) * nlerp(l.held, quat{}, smooth01(l.t / .30f))) * mat_translate(-l.low); }
// Whoever falls the way his shield falls comes down on it: he is behind it all the time and presses it down, it never stands in him.
void press_down(Loose& l, const Ragdoll& r, f32 dt) {
    if (!l.tips || l.rests || r.parts.size() != 15 || dt <= 0) return;
    const quat back = conj(l.turn); f32 want = 0;
    for (const auto& b : r.balls) { const vec3 d = rotate(back, r.parts[b.part].x + rotate(r.parts[b.part].q, b.at) - l.at); const f32 far = std::sqrt(d.y * d.y + d.z * d.z); if (std::fabs(d.x) < l.wide + b.r && d.y > 0 && far > b.r && far < l.high + b.r) want = std::max(want, std::atan2(-d.z, d.y) + std::asin(b.r / far)); }
    if (want = std::min(want, PI * .5f); want > l.tilt) { const f32 to = std::min(want, l.tilt + 11.f * dt); l.swing = std::max(l.swing, std::min(6.f, (to - l.tilt) / dt)); l.tilt = to; }
}
void draw_loose(Scene& out, Loose& l, u32 key, f32 dt) {
    l.t += dt; if (!l.rests) {
        l.fall += 9.81f * dt; l.at.y -= l.fall * dt; if (l.at.y <= l.floor) { l.at.y = l.floor; l.fall = l.fall > 1.f ? -l.fall * .16f : 0; }
        if (l.tips) { l.swing += 14.7f / l.high * std::sin(l.tilt + .05f) * dt; l.tilt += l.swing * dt; if (l.tilt > PI * .5f) { l.tilt = PI * .5f; l.swing = l.swing > 1.2f ? -l.swing * .16f : 0; } }
        l.rests = l.at.y <= l.floor && std::fabs(l.fall) < .3f && (!l.tips || (l.tilt > PI * .5f - .002f && std::fabs(l.swing) < .3f));
    }
    out.moving(l.mesh, loose_place(l), key);
}
// What a body has from being high up and from moving, in joules.
f32 body_energy(const Ragdoll& r, f32& moving) {
    f32 high = 0; moving = 0; for (const auto& p : r.parts) { const f32 around = dot(p.w, rotate(p.q, p.axis)); high += p.x.y * 14.f / p.im; moving += .5f * (length2(p.v) / p.im + std::max(0.f, length2(p.w) - around * around) / p.it + around * around / p.ia); } return high + moving;      // 14: the gravity of ragdoll.cpp
}
// One step of a fall. Folded up on his heels a body has all its joints at their stops at once, and the solver made up to 1300 J out of that: one in three hundred sprang up again, by half a meter and with a leg in the air. Nothing but a push gives the dead more energy than they have, so what is too much goes. 300 W stay free: without them the little that the solver always adds would hold him in the air. (A cart or a door may push.)
void fall_on(Ragdoll& r, const CollisionWorld& w, f32 dt) {
    f32 moving; const bool asleep = r.asleep; const f32 had = asleep ? 0 : body_energy(r, moving); ragdoll_step(r, w, dt); if (asleep || r.asleep || r.nears) return;
    if (const f32 more = body_energy(r, moving) - had - 300 * std::min(dt, .1f); more > 0 && moving > 0) { const f32 k = std::sqrt(std::max(0.f, 1 - more / moving)); for (auto& p : r.parts) { p.v *= k; p.w *= k; } }
}
// Whoever dies on his feet often sinks to his knees, folds over and would stay like that, hips up and face on the floor: one in ten did. Nobody who is dead keeps his balance: when the fall is nearly over, his weight takes him slowly to the side he leans to already, or away from the shot.
void man_tips(Fallen& f, f32 dt) {
    constexpr f32 LONG = 1.2f, SPEED = 1.1f, PULL = 20;      // s, m/s, m/s2 on hips and chest (37 of 85 kg): enough to get over the outer knee, the rest is gravity
    Ragdoll& r = f.fall; if (r.asleep || f.tipping > LONG * 2 || r.parts.size() != 15 || dt <= 0) return;
    const auto &hips = r.parts[0], &chest = r.parts[1]; f32 low = 1e9f; for (const auto& b : r.balls) low = std::min(low, r.parts[b.part].x.y + rotate(r.parts[b.part].q, b.at).y - b.r);
    const f32 up = std::max(hips.x.y - low - .25f * r.size, chest.x.y - low - .40f * r.size); auto knee = [&](size_t thigh) { const auto& p = r.parts[thigh]; return p.x + rotate(p.q, p.b); }; const vec3 a = knee(6), b = knee(12), mid = (a + b) * .5f;
    if (up <= 0) { if (f.tipping > 0) f.tipping = 99; return; }      // he lies, and that is that
    if (std::min(a.y, b.y) - low > .17f * r.size) return;            // he hangs over something
    if (f.tipping <= 0) {
        if (r.busy > 1.4f) return;      // still falling: a push now would throw him over his own leg
        vec3 ahead = chest.x - mid; ahead.y = 0; if (length2(ahead) < .01f) { ahead = rotate(hips.q, {0, 0, -1}); ahead.y = 0; } if (length2(ahead) < 1e-4f) return;
        const vec3 side = normalize(cross(ahead, {0, 1, 0})); const f32 lean = dot(hips.x - mid, side), low_knee = dot(a.y < b.y ? a - b : b - a, side);
        f.over = side * (std::fabs(a.y - b.y) > .12f * r.size ? (low_knee > 0 ? 1.f : -1.f) : std::fabs(lean) > .025f ? (lean > 0 ? 1.f : -1.f) : f.tips);      // never over a knee that stands up
    }
    if (f.tipping <= LONG && f.tipping + dt > LONG) f.over = -f.over;      // something is in the way there: the other side
    f.tipping += dt; const f32 w = sat(up * 14) * smooth01(f.tipping / .25f) * (1 - sat(chest.v.y * 5));      // and it never lifts him
    for (const auto* p : {&hips, &chest}) if (const f32 dv = std::clamp(SPEED - dot(p->v, f.over), 0.f, PULL * std::min(dt, .05f)) * w; dv > 0) ragdoll_push(r, p->x, f.over * (dv / p->im), .05f);
}
// Whoever wore a bomb is dead: a red lamp on him blinks with the beeps, and its light runs over the floor around him, so that one sees it from behind a shelf, too.
void bomb_lamp(const Sim& s, const Fallen& f, Scene& out, f32& led) {
    const Enemy* e = nullptr; for (const Enemy& q : s.enemies) if (q.active() && q.id == f.id) e = &q; led = e && bomb_lit(*e) ? 1.f : 0.f; if (led <= 0 || f.model.empty()) return;
    const i32 bone = f.what == 1 ? f.sk->find_bone("spine_03") : (i32)rig()->b[CHEST]; if (bone < 0 || (size_t)bone >= f.model.size()) return;
    red_lamp(out, mul_point(f.x, f.model[(size_t)bone].pos()) + vec3{0, f.what == 1 ? .24f : .34f, 0}, .75f + .5f * bomb_age(*e) / BOMB_BEEP_S, .55f);
}
void draw_floor(const Sim& s, const View& v, Scene& out) {
    for (auto& p : on_floor) {
        Fallen& f = *p; f.age += out.dt; if (f.bomb) bomb_lamp(s, f, out, f.led); else f.led = f.age > .9f ? 0.f : f.age > .3f && std::fmod(f.age, .13f) > .06f ? .15f : 1.f;
        if (f.fall.active) { if (f.what == 1) dog_tips(f.fall, f.tips, out.dt); else man_tips(f, out.dt);
            fall_on(f.fall, s.world, out.dt); if (f.limp) { f.limp = false; f.fall.age += .24f; } if (!f.fall.asleep || !f.still) { ragdoll_pose(f.fall, *f.sk, f.x, f.model); if (f.what == 1) dog_slack(*f.sk, f.model, smooth01(f.age / .4f)); f.still = f.fall.asleep; f.skin.resize(f.sk->bones.size()); model_to_skin(*f.sk, f.model, f.skin.data()); } }
        else if (f.skin.empty()) { f.skin.resize(f.sk->bones.size()); model_to_skin(*f.sk, f.model, f.skin.data()); }
        if (f.bare.how) bare_draw(out, f.bare, f.mesh, f.x, f.skin, f.model[(size_t)rig()->b[HEAD]].pos(), f.key, f.tint, f.gone);
        if (f.bare.how != 1) draw_skinned(out, f.mesh, f.x, f.skin, f.key, f.tint, 0, f.led_part, f.led, f.gone | f.bare.gone | f.bare.shell);
        if (f.thing.mesh) { if (f.fall.active) press_down(f.thing, f.fall, out.dt); draw_loose(out, f.thing, f.key + 1, out.dt); }
    }
    // One look per frame is enough: too many of them, and the oldest that nobody sees goes. Only far above the limit somebody has to go in plain sight, and then the farthest.
    if ((int)on_floor.size() > FLOOR_MAX) {
        size_t go = on_floor.size(); for (size_t i = 0; i < on_floor.size() && go == on_floor.size(); i++) if (!in_view(s, v, on_floor[i]->fall.active ? on_floor[i]->fall.center() : on_floor[i]->x.pos())) go = i;
        if (go == on_floor.size() && (int)on_floor.size() > FLOOR_MAX * 3 / 2) { f32 far = 0; go = 0; for (size_t i = 0; i + 1 < on_floor.size(); i++) if (const f32 d = dist(on_floor[i]->fall.center(), v.eye); d > far) { far = d; go = i; } }
        if (go < on_floor.size()) on_floor.erase(on_floor.begin() + (std::ptrdiff_t)go);
    }
}

// ---- what somebody is doing ----
void clip_on(Ask& k, int clip, f32 at, bool whole = false) {
    k.act = clip; k.act_at = at; k.whole = whole;
    if (whole) switch (clip) { case STAGGER: case VAULT: case CLIMB: case RAPPEL: case GO_DOWN: case DOWNED_IDLE: case DOWNED_CRAWL: case REVIVE_HELPER: case REVIVE_FRIEND: k.left_free = true; break; case REVIVE_RISE: k.left_free = at < .80f; break; case FALL_LEG_R: case FALL_LEG_L: k.left_free = at > .04f && at < 1.98f; break; default: break; }      // here the left hand has something else to do than to hold the gun
}
f32 warp(f32 t, std::initializer_list<vec2> keys) { vec2 a{0, 0}; for (vec2 b : keys) { if (t <= b.x) return lerpf(a.y, b.y, b.x > a.x ? (t - a.x) / (b.x - a.x) : 1.f); a = b; } return a.y; }      // moments of the rules -> moments of a clip
// Setting something down: he is done a little before the rules are, because on the host's screen the thing of a guest stands there up to 80 ms before his last movement arrives.
constexpr f32 PUTS_DOWN = PLACE_HIT - .07f, PUTS_REACH = .67f, PUTS_STEP = .55f;      // when it is down; how far ahead of his own place the two clips set things down; the longest step he takes for it
f32 puts_at(f32 since) { return std::min(1.f, warp(since, {{PLACE_READY, PLACE_READY}, {PUTS_DOWN, PLACE_HIT}, {PLACE_LEN, PLACE_LEN}}) / PLACE_LEN); }

// What a reload opens: the machine gun's cover (before the hand takes the box; shut again before it pulls the bolt), the revolver's cylinder. A crossbow has one bolt: after the shot its string is slack until his hand draws it.
// A bolt with its handle on the left is pulled by that hand once the magazine sits. Barrels that break open have his hand on them until they hang, and again to shut them.
void lids(Ask& k, bool slack) {
    const Gun& g = gun_of(k.gun); const f32 t = k.act_at; const bool big = loads_big(k.act);
    if (k.gun == WeaponId::RainCheck) k.lid = !slack ? 0.f : big ? 1 - smooth01((t - 1.68f) / .16f) : k.work >= 0 ? 1 - smooth01((k.work - .12f) / .22f) : 1.f;
    else k.lid = big ? smooth01((t - .14f) / .16f) * (1 - smooth01((t - 1.61f) / .14f)) : k.act == RELOAD_PISTOL ? smooth01((t - .09f) / .10f) * (1 - smooth01((t - 1.10f) / .10f)) : 0.f;
    if (big && g.knob.x != 0) { k.pull = smooth01((t - 1.60f) / .11f) * (1 - smooth01((t - 1.87f) / .05f)); k.rack = smooth01((t - 1.73f) / .12f) * (1 - smooth01((t - 1.87f) / .05f)); }
    if (big && g.breaks != 0 && (t < .26f || t > 1.57f)) k.left_free = false;      // that hand opens and shuts it by the fore-end
    k.touch = big && g.covered && ((t > .05f && t < .30f) || (t > 1.55f && t < 1.77f)) ? 1.f : 0.f;
}
// A leg gives way under him (EState::Fallen, or dead from a hit in the leg).
constexpr f32 FOLDS_S = .24f;      // so long a dead man still follows the clip: his knee is on the floor by then
void leg_gives(Ask& k, const Body& b, f32 since) {
    const Rig& r = *rig(); const bool left = b.falls > 0; const int clip = k.hold == Hold::Shield ? (left ? FALL_SHIELD_L : FALL_SHIELD_R) : left ? FALL_LEG_L : FALL_LEG_R; clip_on(k, r.clip[clip] >= 0 ? clip : (int)STAGGER, since, true);
}
constexpr f32 SCAN_S = 1.75f;
bool works(WeaponId id) { const Gun& g = gun_of(id); return g.bolts || g.pump || g.lever != 0; }      // by hand after every shot
Ask ask_enemy(const Sim& s, const Enemy& e, Body& b, f32 since) {      // since: how long he has been doing this
    const Rig& r = *rig(); const Track& t = b.at; Ask k; k.pos = t.pos; k.vel = t.vel; k.face = t.yaw; k.aim = t.aim; k.pitch = t.pitch; k.gun = e.gun; k.size = b.size; k.crouch = e.flags & EF_CROUCH; k.big = e.type == EnemyType::Heavy || e.type == EnemyType::Juggernaut;
    const bool pistol = one_hand(e.gun); k.hold = e.type == EnemyType::Riot ? Hold::Shield : e.gun == WeaponId::None ? Hold::Empty : k.big ? Hold::Hip : pistol ? Hold::Pistol : Hold::Rifle; const f32 speed = std::sqrt(t.vel.x * t.vel.x + t.vel.z * t.vel.z);
    k.head = edef(e.type).height - .13f; k.head_low = edef(e.type).height * .70f - .13f;
    if (lame(e) && e.alive() && e.state != EState::Fallen) {      // on the floor for good, like a friend who waits for help: on his side, one hand on the floor, the pistol in the other
        const bool crawls = speed > (b.crawls ? .10f : .20f); b.crawls = crawls; k.hold = e.gun == WeaponId::None ? Hold::Empty : Hold::Pistol; k.crouch = k.ready = false; k.feed = k.work = -1; k.turn = 2.6f; k.open = 1.f;
        clip_on(k, crawls ? DOWNED_CRAWL : DOWNED_IDLE, b.crawl, true); k.aim_keep = crawls || e.state == EState::Reload ? 0.f : 1.f; if (crawls) k.face = yaw_from_dir({t.vel.x, 0, t.vel.z}); lids(k, false); return k;
    }
    switch (e.state) {
        case EState::Aim: case EState::Fire: k.aims = true; break;
        case EState::Move: case EState::Cover: case EState::Idle: k.aims = b.man.shot < (gun_of(e.gun).bolts ? .95f : works(e.gun) ? .68f : .55f); if (e.state == EState::Cover && !k.aims && !k.crouch && speed < .5f && k.hold == Hold::Rifle) { clip_on(k, COVER, b.man.clock); k.act_fade = .25f; } break;        // after a burst the gun stays up for a moment
        case EState::Reload: {
            const WeaponClass c = wdef(e.gun).cls; const f32 len = c == WeaponClass::Lmg ? 4.6f : pistol ? 1.7f : c == WeaponClass::Shotgun || c == WeaponClass::Sniper ? 2.8f : 2.4f;      // as in game/ai_guns.cpp
            if (since < len) { const f32 u = since / len; clip_on(k, pistol ? RELOAD_PISTOL : RELOAD_RIFLE, k.hold == Hold::Shield && pistol ? lerpf(.24f, 1.30f, u) : u * r.secs(pistol ? RELOAD_PISTOL : RELOAD_RIFLE)); k.left_free = true; } } break;      // behind his shield: not the moments at both ends, where the clip has the arm stretched out
        case EState::Throw: clip_on(k, e.type == EnemyType::Handler ? POINT : THROW, since); k.left_free = true; break;
        case EState::Melee: if (e.type == EnemyType::Riot) { clip_on(k, r.clip[BASH] >= 0 ? BASH : SHIELD_IDLE, since); k.act_fade = .08f; } else if (r.clip[KICK] >= 0) { clip_on(k, KICK, since, true); } else { clip_on(k, MELEE, since); k.left_free = true; } break;
        case EState::Stagger: if (k.big && e.hit_part == HIT_LEG && r.clip[FALL_LEG_R] >= 0) { clip_on(k, b.leg ? FALL_LEG_L : FALL_LEG_R, .20f * smooth01(since / .15f) * (1 - smooth01((since - .22f) / .40f)), true); k.act_fade = .06f; } else clip_on(k, k.hold == Hold::Shield && r.clip[STAGGER_SHIELD] >= 0 ? STAGGER_SHIELD : STAGGER, since, true); break;      // the giants do not go down from it: the knee gives and catches itself
        case EState::Fallen: leg_gives(k, b, since); break;
        case EState::Vault: clip_on(k, VAULT, since, true); break;
        case EState::Rappel: clip_on(k, RAPPEL, b.crawl, true); k.left_free = true; break;
        default: break;
    }
    if (e.goal >= 0 && e.goal < CIRCUITS && !k.whole && (e.flags & EF_SABOTEUR) && s.circuits[(size_t)e.goal].cut > 0 && speed < .4f && e.state != EState::Fire && e.state != EState::Aim) { clip_on(k, SABOTAGE, b.man.clock); k.left_free = true; k.act_fade = .3f; }
    if (b.scan < SCAN_S && (k.act < 0 || k.act == COVER) && !k.aims && !k.whole && r.clip[PHONE] >= 0) { clip_on(k, PHONE, warp(b.scan, {{.30f, .30f}, {1.50f, .74f}, {SCAN_S, 1.f}})); k.left_free = true; }      // a specialist looks at his scanner while he walks on; whoever sees somebody has his gun up at once
    if (k.whole && b.man.shot < .9f) b.man.shot = 9;        // whatever throws him off his feet: he does not go on with the bolt afterwards
    if (works(e.gun) && !k.whole && k.act < 0) { const bool bolt = gun_of(e.gun).bolts; const f32 q = (b.man.shot - (bolt ? .22f : .12f)) / (bolt ? .64f : .47f); if (q > 0 && q < 1) k.work = q; }        // bolt, pump and lever are worked after every shot, in step with the sound (`rack` in soundscape.cpp)
    k.toolbox = (e.flags & EF_SABOTEUR) && k.act != SABOTAGE; k.open = e.flags & EF_SHIELD_UP ? 0.f : 1.f; lids(k, false); return k;
}

// The ladder he is on, also on the last bit, when the rules call it a mantle: over the edge and between the two tubes. By his place, so it is right for everybody and at any moment.
const Ladder* ladder_with(const Sim& s, const Player& p) {
    if (const int i = sim_ladder_of(s, p); i >= 0) return &s.ladders[(size_t)i];
    if (p.stance == Stance::Mantle) for (const Ladder& q : s.ladders) { const vec3 v = p.body.pos - q.foot, d = forward_of(q.yaw), r = right_of(q.yaw); if (std::fabs(dot(v, r)) < q.width * .5f + .1f && dot(v, d) > -p.body.radius - CLIMB_GAP - .06f && dot(v, d) < p.body.radius + .32f && v.y > q.height - 1.15f && v.y < q.height + .15f) return &q; }
    return nullptr;
}
Ask ask_player(const Sim& s, int i, Body& b, f32 since, f32 alpha, f32 dt) {
    const Rig& r = *rig(); const Player& p = s.players[i]; const Track& t = b.at; Ask k; k.player = true; k.pos = t.pos; k.vel = t.vel; k.face = k.aim = t.yaw; k.pitch = t.pitch; k.gun = p.held().id; k.attach = p.held().attach; k.size = b.size; k.ads = p.ads; k.lean = p.lean; k.step = p.step_phase * .5f;
    const bool pistol = one_hand(k.gun), tube = k.gun != WeaponId::None && wdef(k.gun).cls == WeaponClass::Launcher, spin = k.gun != WeaponId::None && wdef(k.gun).spin_s > 0; k.hold = k.gun == WeaponId::None ? Hold::Empty : tube ? Hold::Tube : spin ? Hold::Spin : pistol ? Hold::Pistol : Hold::Rifle; k.rounds = p.held().mag; k.crouch = p.stance == Stance::Crouch; const f32 speed = std::sqrt(t.vel.x * t.vel.x + t.vel.z * t.vel.z), along = dot(t.vel, dir_from_yaw_pitch(t.yaw, 0));
    k.head = EYE_STAND + .015f; k.head_low = EYE_CROUCH + .015f;
    { constexpr f32 BACK[4] = {.165f, .165f, .195f, .335f}; k.shield = p.stance == Stance::Dead ? 0.f : sat(p.shield / SHIELD_HP); k.guard = shield_up(p) ? 1.f : 0.f; k.back = BACK[p.skin & 3]; }      // BACK: measured on the four outfits, the last one carries a pack
    k.slot = p.cur & 1; if (const WeaponSlot& other = p.weapons[1 - k.slot]; p.stance != Stance::Dead) { k.spare = other.id; k.spare_attach = other.attach; }
    const bool sprints = speed > 5.1f && along > speed * .6f && p.stance == Stance::Stand; k.ready = k.gun != WeaponId::None && !sprints; b.air = !p.body.grounded && (p.stance == Stance::Stand || p.stance == Stance::Crouch) ? b.air + dt : 0.f; k.air = b.air > .06f;
    if (p.stance != b.stance) { if (b.stance == Stance::Downed && p.can_fight()) b.rise = 0; if (p.stance == Stance::Downed) b.drops = !p.body.grounded; if (b.stance == Stance::Climb && !p.body.grounded) b.air = std::max(b.air, .07f); b.up = 0; b.stance = p.stance; } else b.up += dt;
    b.rise += dt;
    // How far an action of the rules is: `act_t` (here `since`) counts on every machine, `act_len` says how long it takes.
    const f32 len = std::max(.05f, p.act_len), q = sat(since / len);
    switch (p.act) {
        case Act::Reload: case Act::ReloadEmpty: {
            const bool empty = p.act == Act::ReloadEmpty; if (!empty && q > .80f && k.gun != WeaponId::RainCheck && !tube && !spin) break;                 // nothing in the chamber to rack: the hand goes back to the gun once the magazine sits
            if (pistol) clip_on(k, RELOAD_PISTOL, warp(q, {{MAG_OUT_AT, .22f}, {MAG_IN_AT, 1.08f}, {BOLT_AT, 1.26f}, {1.f, 1.7f}})); else clip_on(k, tube && r.clip[TUBE_LOAD] >= 0 ? TUBE_LOAD : spin && r.clip[SPIN_LOAD] >= 0 ? SPIN_LOAD : RELOAD_RIFLE, warp(q, {{MAG_OUT_AT, .42f}, {MAG_IN_AT, 1.52f}, {BOLT_AT, 1.86f}, {1.f, 2.4f}})); k.left_free = true; } break;
        case Act::Throw: case Act::ThrowSmoke: clip_on(k, THROW, warp(since, {{THROW_READY, .44f}, {THROW_LEAVE, .65f}, {THROW_LEN, 1.3f}})); k.left_free = true; k.act_fade = .10f; break;
        case Act::Melee: {      // a big gun stays in the left hand and the right one stabs, with a small gun the left one does. The box cutter in his hand needs no other one. The clips run three times slower than the game
            const bool own = k.gun == WeaponId::BoxCutter; const int clip = own ? THRUST_KNIFE : pistol ? THRUST_PISTOL : THRUST_RIFLE; if (r.clip[clip] < 0) { clip_on(k, MELEE, warp(since, {{MELEE_HIT, .34f}, {MELEE_LEN, .9f}})); k.left_free = true; k.act_fade = .07f; break; }
            if (spin && since > .335f) { k.act_fade = .16f; break; }      // the clip ends with a rifle at the shoulder: the Spin Cycle goes straight back to the hip
            clip_on(k, clip, since * 3); k.left_free = pistol; k.act_fade = .05f; k.stab_left = clip == THRUST_PISTOL; k.stab = smooth01(since / .045f) * (1 - smooth01((since - .335f) / .095f)); } break;
        case Act::Place: k.head = 0; clip_on(k, r.clip[PLACE] >= 0 ? PLACE : USE, r.clip[PLACE] >= 0 ? puts_at(since) * r.secs(PLACE) : b.man.clock); k.left_free = true; break;
        case Act::PlaceSentry: k.head = 0; if (r.clip[PLACE_TALL] >= 0) clip_on(k, PLACE_TALL, puts_at(since) * r.secs(PLACE_TALL)); else clip_on(k, USE, b.man.clock); k.left_free = true; break;      // head: he bows as deep as the clip has it, so the thing really comes down to the floor
        case Act::UseCallin: clip_on(k, r.clip[PHONE] >= 0 ? PHONE : USE, r.clip[PHONE] >= 0 ? q * r.secs(PHONE) : b.man.clock); k.left_free = true; break;
        case Act::Medkit: clip_on(k, r.clip[MEDKIT] >= 0 ? MEDKIT : USE, r.clip[MEDKIT] >= 0 ? q * r.secs(MEDKIT) : b.man.clock); k.left_free = true; break;
        case Act::ShellIn: k.feed = q; k.left_free = true; break;
        case Act::Cycle: k.work = q; break;
        case Act::Use: if (p.use_target >= USE_ENEMY && p.use_target < USE_PICKUP) { clip_on(k, REVIVE_HELPER, b.man.clock, true); } else if (p.use_target >= 0 && p.use_target < (int)s.interacts.size() && s.interacts[(size_t)p.use_target].kind == Interact::Breaker) clip_on(k, SABOTAGE, b.man.clock); else clip_on(k, USE, b.man.clock); k.left_free = true; break;
        case Act::Holster: k.ready = false; k.ads = 0; k.stow = q < .75f ? .72f * q / .75f : .72f + .28f * (q - .75f) / .25f; break;      // the one in his hands goes to its hook, his hand lets go of it there and reaches for the other one
        case Act::Draw: k.ready = q > .35f; k.ads = 0; k.stow = q < .18f ? 1 - .28f * q / .18f : .72f * (1 - sat((q - .18f) / .42f)); break;
        default: break;
    }
    if ((tube || spin) && k.act >= 0 && !loads_big(k.act)) k.aim_keep = 1;      // so big a thing keeps pointing ahead while the left hand does something else
    if (k.ads < .5f && (k.feed >= 0 || k.work >= 0)) k.ads = 0;
    if (p.marking && k.act < 0) { clip_on(k, r.clip[PHONE] >= 0 ? PHONE : USE, r.clip[PHONE] >= 0 ? r.secs(PHONE) * .5f : b.man.clock); k.left_free = true; }
    if (p.cart >= 0 && p.cart < MAX_CARTS && s.carts[p.cart].active) { const CartBody& c = s.carts[p.cart].body; b.cart.push(s.tick, c.pos, c.yaw); k.cart = true; k.cart_at = b.cart.pos(alpha); k.cart_yaw = b.cart.angle(alpha); k.ready = false; k.left_free = true; } else b.cart.any = false;
    switch (p.stance) {
        case Stance::Slide: if (r.clip[SLIDE] >= 0) { clip_on(k, SLIDE, b.up, true); if (speed > 1.f) k.face = yaw_from_dir({t.vel.x, 0, t.vel.z}); k.aim_keep = 1; } else k.crouch = true; break;
        case Stance::Climb: case Stance::Mantle: if (const Ladder* l = ladder_with(s, p)) { clip_on(k, CLIMB, 0, true); k.climbs = true; k.rungs = *l; k.face = l->yaw; k.turn = 20; k.feed = k.work = -1; k.ready = false; break; }
            if (p.stance == Stance::Climb) { k.air = true; break; }
            clip_on(k, r.clip[CLIMB] >= 0 ? CLIMB : VAULT, b.up * (r.clip[CLIMB] >= 0 ? 1.f : 1.2f), true); break;
        case Stance::Downed: {
            if (b.drops) { if (!p.body.grounded) { b.up = 0; k.air = true; k.ready = k.crouch = false; k.feed = k.work = -1; k.left_free = true; break; } b.drops = false; b.up = 0; }      // shot from the ladder or in a jump: his knees give way when there is a floor under them
            const bool crawls = speed > (b.crawls ? .10f : .24f), self = p.act == Act::Use && p.use_target >= USE_PLAYER; b.crawls = crawls; b.crawl += crawls ? dt * std::min(1.9f, speed / .40f) : dt; k.ready = k.crouch = false; k.feed = k.work = -1; k.turn = 2.6f;
            if (b.up < r.secs(GO_DOWN)) { b.crawl = 0; clip_on(k, GO_DOWN, b.up, true); break; }      // his knees give way
            clip_on(k, self ? REVIVE_FRIEND : crawls ? DOWNED_CRAWL : DOWNED_IDLE, b.crawl, true); k.aim_keep = self || crawls ? 0.f : 1.f; if (crawls) { const f32 go = yaw_from_dir({t.vel.x, 0, t.vel.z}); b.backs = std::fabs(wrap_pi(go - t.yaw)) > (b.backs ? 1.5f : 2.0f); if (!b.backs) k.face = go; else { k.face = wrap_pi(go + PI); k.act_at = 100.f - b.crawl; } } } break;
        default: break;
    }
    if (b.rise < r.secs(REVIVE_RISE) && r.clip[REVIVE_RISE] >= 0 && !(b.rise > .55f && speed > 1.f)) { clip_on(k, REVIVE_RISE, b.rise, true); k.ready = false; } else b.rise = std::max(b.rise, 5.f);
    lids(k, b.slack); return k;
}

// Helper and friend: both turn to each other and the helper goes down exactly where the two clips fit together, even when F was pressed from two steps away. Both use the helper's clock.
int partner(const Sim& s, int i, bool& helps) {
    const Player& p = s.players[i]; if (p.reviving >= 0 && p.reviving < SIM_PLAYERS && p.reviving != i && p.can_fight() && s.players[p.reviving].active && s.players[p.reviving].stance == Stance::Downed) { helps = true; return p.reviving; }
    helps = false; if (p.stance == Stance::Downed) for (int n = 0; n < SIM_PLAYERS; n++) if (n != i && s.players[n].active && s.players[n].reviving == i && s.players[n].can_fight()) return n;
    return -1;
}
void together(const Sim& s, const View& v, int i, Ask& k, Body& b, f32 dt) {
    const Player& p = s.players[i]; bool helps = false; const int other = partner(s, i, helps); const bool in = other >= 0; const vec3 real = k.vel; vec3 shift; const f32 apart = other == v.me && !v.third_person ? SEEN : TOGETHER;
    if (in) {
        const Player &q = s.players[other], &h = helps ? p : q; vec3 to = q.body.pos - p.body.pos; to.y = 0; const f32 d = length(to); const vec3 dir = d > .05f ? to / d : dir_from_yaw_pitch(h.yaw, 0) * (helps ? 1.f : -1.f); if (helps) shift = dir * (d - apart);
        const f32 told = h.act == Act::Revive ? h.act_t : h.revive_t * REVIVE_S; b.help = !b.helped || std::fabs(b.help - told) > .35f ? told : b.help + dt + clampf(told - b.help, -.3f, .3f) * std::min(1.f, 3.f * dt);
        if (!helps || b.fresh || b.help > 1 || length(shift - b.shift) < .5f) clip_on(k, helps ? REVIVE_HELPER : REVIVE_FRIEND, b.help, true);      // the last steps to his friend he runs
        k.face = yaw_from_dir(dir); k.vel = {}; k.ready = k.aims = k.cart = k.crouch = k.air = false; k.aim_keep = 0; k.feed = k.work = -1;      // both hands on the friend, the gun hangs on his back
        if (helps && !b.helped && !b.fresh) { b.pull = b.man.vel - real; if (const f32 l = length(b.pull); l > 5) b.pull *= 5 / l; }                               // he arrives with the speed he had
    }
    // What he sets down will stand farther away than he can reach. Standing he takes a long step for it, and at the end it leaves his hand and goes the rest of the way by itself; whoever walks tosses it ahead a little earlier. It waits there until the rules have put it there, so nothing jumps. (Into a cart in front of him he only has to lay it.)
    const bool sets = !in && (p.act == Act::PlaceSentry || p.act == Act::Place); bool steps = false; if (!sets) { b.puts = 0; b.stands = false; b.lets_go = 0; }
    else {
        const f32 on_foot = sat(length(real) / 1.2f); if (p.act_t < PLACE_HIT) { int cart = -1; b.puts = sim_place_spot(s, i, b.spot, b.spot_yaw, cart) ? cart >= 0 && cart < MAX_CARTS ? 2 : 1 : 0; if (b.puts == 2) { b.spot_yaw = s.carts[cart].body.yaw; b.spot += rotate(quat_yaw(b.spot_yaw), {0, .62f, -.40f}); } }
        if (b.lets_go <= 0 && b.clock.t >= PUTS_DOWN - lerpf(.10f, .20f, on_foot)) b.lets_go = b.clock.t;
        if (vec3 to = b.spot - p.body.pos; b.puts == 1 && b.clock.t > PLACE_READY && b.clock.t < PLACE_HIT + .06f) { to.y = 0; if (const f32 d = length(to); d > .1f) { steps = true; shift = to * (clampf(d - PUTS_REACH, 0.f, PUTS_STEP) * (1 - on_foot) / d); } }
        if (b.puts == 1 && !b.stands && b.lets_go > 0) { if (p.act == Act::Place) for (const Placed& c : s.placed) b.stands |= c.active && c.owner == i && c.cart < 0 && c.arm > .3f && dist(c.pos, b.spot) < .4f; else for (const Enemy& e : s.enemies) b.stands |= e.type == EnemyType::Sentry && e.state == EState::Booting && e.owner == i && dist(e.pos, b.spot) < .4f; }
    }
    // He goes there and back on his own feet: in a hurry on the way to his friend, in a few calm steps on the way back. In small steps of time, or he would run past his friend when pictures come slowly.
    if (b.fresh || dist(shift, b.shift) > 3) { b.shift = shift; b.pull = {}; } else for (int n = std::clamp((int)std::ceil(dt * 60), 1, 30), step = 0; step < n; step++) {
        const f32 h = dt / (f32)n, left = dist(shift, b.shift), most = std::min(in || steps ? 4.4f : 1.05f + .5f * length(real), std::sqrt((steps ? 50.f : in ? 36.f : 18.f) * left)); if (left < .005f && length(b.pull) < .3f) { b.shift = shift; b.pull = {}; break; }
        vec3 turn = (left > .001f ? (shift - b.shift) * (most / left) : vec3{}) - b.pull; const f32 rate = (steps ? 36.f : in ? 26.f : dot(turn, b.pull) < 0 ? 14.f : 5.f) * h; if (const f32 l = length(turn); l > rate) turn *= rate / l;
        b.pull += turn; b.shift += b.pull * h;
    }
    b.helped = in; k.pos += b.shift; k.vel = sets ? real : real + b.pull; if (length2(b.pull) > .01f && length2(real) < .4f) k.step = -1;      // nobody hears these few steps: they are as long as he would take them, not as the rules count them
}

// ---- drawing ----
// The barrels of the Spin Cycle. How fast they turn the rules say (Player::spin), where they have it; without it one can only go by the shots. When they run out they stop where they look as they did before.
template <class P> f32 spin_of(const P* p, f32 had, f32 since, f32 up_s, f32 dt) { if constexpr (requires { p->spin; }) { if (p) return clampf((f32)p->spin, 0.f, 1.f); } return clampf(had + (since < .15f ? dt / up_s : -dt / (up_s * 1.6f)), 0.f, 1.f); }
void whirl_on(Body& b, const Ask& k, const Player* p, f32 dt) {
    constexpr f32 FULL = 1300 * DEG, SAME = 120 * DEG; const f32 was = b.whirls; b.whirls = spin_of(p, b.whirls, b.man.shot, std::max(.05f, wdef(k.gun).spin_s), dt); b.whirl = std::fmod(b.whirl + FULL * b.whirls * dt, SAME);
    if (b.whirls < .06f && b.whirls <= was && b.whirl > 0) { b.whirl += FULL * .06f * dt; if (b.whirl >= SAME) b.whirl = b.whirls = 0; }
}
void show_person(Scene& out, Body& b, const Ask& k, u32 id, u32 flags, f32 lamp, const Player* p, const Enemy* e) {
    const Rig& r = *rig(); Person& m = b.man; const Outfit& o = *b.wear; skin.resize(r.sk.bones.size()); model_to_skin(r.sk, m.model, skin.data()); draw_skinned(out, o.mesh, m.x, skin, id, b.tint, flags, o.lens, lamp, broken_off(b));
    if (o.lamp_bone >= 0) { b.lamp_at = mul_point(m.model[(size_t)o.lamp_bone], o.lamp_at); b.lamp_known = true; }
    auto hand = [&](Bn bone) { const mat4 w = m.x * m.model[(size_t)r.b[bone]]; return mat_trs(w.pos(), ry_free(m.root) * quat_from_mat(m.model[(size_t)r.b[bone]])); };
    if (m.has_gun) {
        // While the magazine is out it is in his hand; the rest of the time the gun is one piece.
        const Gun& g = gun_of(k.gun); mat4 mag = mat_zero(); const mat4* loose = nullptr; const f32 t = k.act_at; f32 slide = m.slide; mag.m[3][3] = 1; int rounds = k.rounds; const bool loads = loads_big(k.act); if (g.spins) whirl_on(b, k, p, out.dt);
        const bool bow = (k.gun == WeaponId::RainCheck && b.slack) || (k.gun == WeaponId::Clearance && k.rounds == 0);      // the bolt or the rocket he has shot is gone, there is nothing to take out
        auto in_hand = [&](f32 sits) { const mat4 h = hand(PROP_L) * inverse_affine(grip_of(g, m.dock)); mag = mat_trs(lerp(h.pos(), mul_point(m.gun, g.well), sits), slerp(quat_from_mat(h), quat_from_mat(m.gun) * g.mag_rot, sits)); };      // sits: the last bit it glides into the gun
        if (loads && t > 1.f) rounds = std::max<int>(rounds, wdef(k.gun).mag);      // what he brings is full
        if (loads && t > (bow ? 0.f : .40f) && t < 1.54f) { if ((g.mag != 0 && !bow) || t > 1.f) in_hand(std::max(bow ? 0.f : 1 - smooth01((t - .40f) / .08f), smooth01((t - 1.44f) / .09f))); loose = &mag; } else if (bow && !loads) loose = &mag;
        if (k.act == RELOAD_PISTOL && t > .22f && t < 1.09f) { if (t > .60f) in_hand(smooth01((t - 1.01f) / .07f)); loose = &mag; }
        if (g.knob.x != 0) slide = std::max(slide, k.rack); else if (!g.bolts && ((loads && t > 1.66f && t < 2.03f) || (k.act == RELOAD_PISTOL && t > 1.10f && t < 1.36f))) { const f32 mid = !loads ? 1.23f : g.covered ? 1.88f : 1.82f; slide = 1 - sat(std::fabs(t - mid) / .14f); }
        if (loose && ((!g.mag && !g.loader) || (e && e->type == EnemyType::Riot))) loose = nullptr;      // behind his shield nobody sees it
        gun_draw(out, m.gun, k.gun, k.attach, id + 1, flags, k.far ? 0.f : slide, k.far ? 0.f : m.turn, k.far ? nullptr : loose, k.far ? 0.f : m.lid, k.far ? 0.f : b.whirl, k.far ? -1 : rounds);
        if (p && b.slung > 0) { const WeaponSlot& big = p->weapons[p->cur]; const f32 u = smooth01(b.slung); const mat4 chest = hand(CHEST), from = chest * b.slung_from, to = slung_gun(r, chest, gun_of(big.id).muzzle, k.pos.y, gun_of(big.id).thick + std::max(0.f, k.back - .165f), p->cur & 1); gun_draw(out, mat_trs(lerp(from.pos(), to.pos(), u) + mul_dir(chest, {1.1f * u * (1 - u), 0, 0}), slerp(quat_from_mat(from), quat_from_mat(to), u)), big.id, big.attach, id + 3, flags, 0, 0, nullptr); }
    }
    if (p && m.has_spare) gun_draw(out, m.spare, k.spare, k.spare_attach, id + 9, flags, 0, 0, nullptr);
    auto held = [&](const char* name, Bn bone, vec3 at, quat q) { if (const MeshId t = thing(name)) { vec3 g; quat gr; gfx_socket(t, "grip", g, gr); out.moving(t, hand(bone) * mat_trs(at, q) * mat_translate(-g), id + 2, flags); } };
    if (e) {
        if (const MeshId shield = e->type == EnemyType::Riot && !b.let_go && (!lame(*e) || e->state == EState::Fallen) ? thing("shield_riot") : 0) out.moving(shield, hand(PROP_L), id + 3, flags);
        if (const MeshId box = e->flags & EF_SABOTEUR ? thing("eq_toolbox") : 0) {              // in his hand, or open... beside him on the floor while he works
            vec3 g; quat gr; gfx_socket(box, "grip", g, gr); const quat turn = quat_yaw(m.root), aside = turn * quat_yaw(PI * .5f); const mat4 h = hand(HAND_L); const vec3 stands = k.pos + rotate(turn, {-.42f, 0, -.16f}), hangs = mul_point(h, FIST_L + vec3{-.004f, 0, -.014f}) - rotate(aside, g); const f32 c = b.fresh ? (k.toolbox ? 1.f : 0.f) : m.carry;
            b.lay_at = mat_trs(lerp(stands, hangs, smooth01(c)), slerp(turn * quat_yaw(.35f), aside, smooth01(c))); out.moving(box, b.lay_at, id + 3, flags);
        }
        if (k.act == THROW && k.act_at < .68f && k.act_at > .12f) held("eq_smoke", PROP_L, {}, {});
        if (k.act == PHONE && k.act_at > .08f && k.act_at < .90f) {      // the scanner: its screen lights up his mask in the color of the sign on the screen of the one it has found, brightest with the ping
            held("eq_phone", PROP_L, {}, {}); const mat4 x = hand(PROP_L); Light l; l.pos = x.pos() + mul_dir(x, {0, .19f, -.03f}); l.color = {1.f, .45f, .10f}; l.intensity = SCREEN * (.55f + 1.1f * std::exp(-b.scan * 2.2f)) * smooth01((k.act_at - .08f) / .16f) * smooth01((.90f - k.act_at) / .14f); l.radius = 1.7f; l.source_radius = .05f; out.lights.push_back(l);
        }
    }
    if (p) {
        if ((k.act == THRUST_RIFLE || k.act == THRUST_PISTOL) && k.act_at > .07f && k.act_at < .96f) if (const MeshId t = thing("wpn_boxcutter_world")) {      // the knife of the thrust: held like a gun, in the left hand as in a mirror
            const BoneXf g = r.in_hand[0]; const bool l = k.stab_left; out.moving(t, hand(l ? HAND_L : HAND_R) * mat_trs({l ? -g.t.x : g.t.x, g.t.y, g.t.z}, l ? quat{g.r.x, -g.r.y, -g.r.z, g.r.w} : g.r), id + 2, flags);
        }
        if (k.feed > .22f && k.feed < .62f) if (const MeshId t = thing(k.gun == WeaponId::OldStock ? "wpn_lever_shell" : "wpn_shotgun_shell")) {        // it lies on his fingers, turns into the direction of the gun and goes in
            const mat4 h = hand(HAND_L); const quat ahead = quat_axis({1, 0, 0}, k.gun == WeaponId::OldStock ? PI * .5f : -PI * .5f);
            out.moving(t, mat_trs(lerp(mul_point(h, FIST_L), mul_point(m.gun, gun_of(k.gun).mag_at + vec3{0, -.004f, -.02f}), smooth01((k.feed - .53f) / .09f)), slerp(quat_from_mat(h), quat_from_mat(m.gun), smooth01((k.feed - .40f) / .14f)) * ahead), id + 2, flags);
        }
        if ((p->act == Act::Throw || p->act == Act::ThrowSmoke) && p->act_t < THROW_LEAVE && p->act_t > .06f) held(p->act == Act::ThrowSmoke ? p->act_t > THROW_READY * .8f ? "eq_smoke_live" : "eq_smoke" : p->cook > 0 ? "eq_frag_live" : "eq_frag", PROP_L, {}, {}); else if (k.act == PHONE && k.act_at > .08f && k.act_at < .90f) held("eq_phone", PROP_L, {}, {}); else if (k.act == MEDKIT && k.act_at > .16f && k.act_at < 1.80f) held("eq_medkit", PROP_L, {}, {}); else if ((p->act == Act::Place || (p->act == Act::PlaceSentry && k.act == PLACE_TALL)) && p->act_t < (b.puts == 1 ? PLACE_HIT + .22f : PLACE_HIT) && p->act_t > .08f) if (const MeshId t = thing(p->act == Act::Place ? "eq_claymore" : "eq_sentry")) {
            vec3 g; quat gr; gfx_socket(t, "grip", g, gr); mat4 x = hand(PROP_L) * mat_translate(-g); if (const f32 u = b.puts && b.lets_go > 0 ? sat((b.clock.t - b.lets_go) / std::max(.03f, PUTS_DOWN - b.lets_go)) : 0.f; u > 0) { vec3 at = lerp(x.pos(), b.spot, smooth01(u)); at.y = lerpf(x.pos().y, b.spot.y, u * u); x = mat_trs(at, slerp(quat_from_mat(x), quat_yaw(b.spot_yaw), std::min(1.f, u * 1.6f))); }
            if (!b.stands) out.moving(t, x, id + 2, flags);
        }
    }
}
// The walkie-talkie stands in the left pouch on his chest, there his arms do not hide it while he aims. Its lamp says who is talking.
void radio_draw(Scene& out, Body& b, int player, u32 key, u32 flags) {
    const Rig* r = rig(); const MeshId m = thing("eq_radio"); if (!m || !r || b.man.model.empty()) return;
    static MeshId known = 0; static u64 lamp = 0; if (known != m) { known = m; lamp = 0; const auto& n = gfx_mesh_info(m).submeshes; for (size_t i = 0; i < n.size() && i < 64; i++) if (n[i].find("lamp") != std::string::npos) lamp |= 1ull << i; }
    const UiRadio& air = ui_env().radio; const bool talks = air.talking >> player & 1; b.talk = out.dt > 0 ? damp(b.talk, talks ? 1.f : 0.f, talks ? 40.f : 14.f, out.dt) : (talks ? 1.f : 0.f); constexpr vec3 POUCH{-.082f, 1.298f, -.136f};      // in the rest pose of the four outfits
    const mat4 x = b.man.x * b.man.model[(size_t)r->b[CHEST]] * r->sk.bones[(size_t)r->b[CHEST]].inv_bind * mat_translate(POUCH); out.moving(m, x, key, flags).submesh_mask = ~lamp; if (!lamp) return;
    DrawItem& d = out.moving(m, x, key + 1, flags); d.submesh_mask = lamp; d.emissive = lerpf(air.here ? .8f : .12f, 2.6f + 1.4f * sat(air.level[player]), b.talk);
}
// Less work for those who are small in the picture (a scope makes them big again) or behind the camera, where only a shadow or a mirror can show them.
int detail(const View& v, vec3 at) { const vec3 d = at + vec3{0, .9f, 0} - v.eye; const f32 l = length(d); if (l < 4.f) return 0; if (l > 9.f && dot(d, rotate(v.rot, {0, 0, -1})) < l * .2f) return 2; return l * std::tan(v.fov_y * .5f) > 42.f * .5625f ? 1 : 0; }
// They get a new pose in every second or fourth picture only; their place moves in every one.
void pose(Body& b, const Ask& k, const CollisionWorld& w, u32 turn, f32 dt) {
    Person& m = b.man; b.late += dt; if (k.far && !b.fresh && !m.model.empty() && turn % (k.far > 1 ? 4u : 2u)) { const vec3 way = k.pos - m.at; m.at = k.pos; for (mat4* x : {&m.x, &m.gun, &m.shield}) { x->m[3][0] += way.x; x->m[3][1] += way.y; x->m[3][2] += way.z; } return; }
    person_pose(*rig(), m, k, &w, b.late); b.late = 0;
}
void remember(Body& b, const std::vector<mat4>& model, const mat4& x, f32 dt) { b.before = model; b.before_x = x; b.before_dt = dt; }
}

void characters_reset() {
    if (gfx_mesh_info(2).tris > 0 && rig()) gear_load();    // as soon as the renderer has its meshes, while nobody plays: looking everything up at the first enemy would show as a hitch
    on_floor.clear(); plates_clear(); hats_clear(); shields_clear(); enemies_unshown(); for (auto& b : enemy) b.reset();
    for (auto& b : friend_) b.reset();
    for (Blast& b : blasts) b = Blast{};
    for (Shot& k : kills) k = Shot{};
}
void characters_event(const SimEvent& e, const Sim& s) {
    if (e.type == Ev::Explosion) { blasts[blast_at++ % 6] = {e.pos, e.f, s.tick}; for (auto& f : on_floor) if (f->fall.active) { const vec3 c = f->fall.center(), d = c - e.pos; const f32 l = length(d); if (l < e.f) ragdoll_push(f->fall, c, normalize(d + vec3{0, .8f, 0}) * lerpf(60.f, 260.f, 1 - l / std::max(.1f, e.f)), .9f); } }
    else if (e.type == Ev::Kill && e.b >= 0) kills[kill_at++ % 16] = {(u32)(u16)e.b, e.dir, (u8)(e.c >> 8 & 0xff), (WeaponId)std::min<u32>(e.c >> 16, (u32)WeaponId::COUNT - 1)};
    else if ((e.type == Ev::BloodHit || e.type == Ev::ArmorHit) && e.b == HIT_LEG && rig()) {      // which of his legs it was: the one that is drawn nearest to the hit
        for (auto& b : enemy) if (b && (i16)b->owner == e.a && !b->fallen && !b->man.model.empty()) { f32 far[2]; for (int f = 0; f < 2; f++) { const vec3 c = mul_point(b->man.x, b->man.model[(size_t)rig()->b[f ? CALF_L : CALF_R]].pos()), a = mul_point(b->man.x, b->man.model[(size_t)rig()->b[f ? FOOT_L : FOOT_R]].pos()); far[f] = length2(e.pos - lerp(c, a, sat(dot(e.pos - c, a - c) / std::max(length2(a - c), 1e-6f)))); } b->leg = far[1] < far[0]; b->leg_tick = s.tick; }
    } else if (e.type == Ev::PlayerHurt && e.a >= 0 && e.a < SIM_PLAYERS && friend_[e.a]) person_hit(friend_[e.a]->man, -e.dir, HIT_BODY, friend_[e.a]->man.root, s.tick, false);
    else if (e.type == Ev::Tracked) { for (auto& b : enemy) if (b && (i16)b->owner == e.a) b->scan = 0; }
    else if (e.type == Ev::ShieldBlock && e.a >= 0 && e.a < SIM_PLAYERS && friend_[e.a]) shield_hit(friend_[e.a]->man, e.dir, e.f);
    else if (e.type == Ev::ShieldBreak && e.a >= 0 && e.a < SIM_PLAYERS && friend_[e.a] && friend_[e.a]->man.has_shield && (e.a != looks || friend_[e.a]->man.guard < .5f)) shield_breaks(friend_[e.a]->man.shield, s.players[e.a].body.vel, s.tick);      // the one in front of my own eyes: viewmodel_shield.cpp
    else if (e.type == Ev::PlayerShot && e.a >= 0) {        // a bullet that goes into somebody on the floor
        for (auto& f : on_floor) if (f->fall.active) for (const Ragdoll::Node& n : f->fall.nodes) if (f32 t; ray_sphere(e.pos, e.dir, n.p, n.radius, e.f + .5f, t)) { ragdoll_push(f->fall, n.p, e.dir * 22.f, .25f); break; }
    }
}
namespace {
// A row of the state that makes no sense is not drawn (it cannot come from the rules, only from a damaged file or a bad line).
bool sane(vec3 p, vec3 v, f32 a, f32 b, f32 c, f32 t) { const f32 all = std::fabs(p.x) + std::fabs(p.y) + std::fabs(p.z) + std::fabs(v.x) + std::fabs(v.y) + std::fabs(v.z) + std::fabs(a) + std::fabs(b) + std::fabs(c); return all < 1e4f && std::fabs(t) < 1e6f; }
void draw_enemy(const Sim& s, const View& v, Scene& out, int i) {
    const Enemy& e = s.enemies[i]; const f32 dt = out.dt; std::unique_ptr<Body>& slot = enemy[i]; if (!e.active() || is_vehicle(e.type) || e.type == EnemyType::Sentry) { slot.reset(); return; }      // vehicles and sentry guns: world_vehicles.cpp
    if ((int)e.type >= (int)EnemyType::COUNT || (int)e.gun >= (int)WeaponId::COUNT || !sane(e.pos, e.vel, e.yaw, e.aim_yaw, e.aim_pitch, e.state_t + e.rope_y)) return;
    const bool dead = e.state == EState::Dying || e.state == EState::Dead; if (slot && slot->fallen && slot->owner == e.id && !dead) { std::erase_if(on_floor, [&](auto& f) { return f->id == e.id && f->player == -1; }); slot.reset(); }      // the host says he lives after all
    if (!slot || slot->owner != e.id) { slot = std::make_unique<Body>(); slot->owner = e.id; }
    Body& b = *slot; const u32 id = scene_key(KeyKind::Enemy, (u32)i); const bool rope = e.state == EState::Rappel || e.rope_y > 0;
    if (wears_bomb(e) && e.state == EState::Dead) { std::erase_if(on_floor, [&](auto& f) { return f->id == e.id && f->player == -1; }); b.fallen = true; return; }      // it has gone off: nothing is left of him
    b.at.follow(s.tick, v.alpha, e.pos + vec3{0, e.rope_y, 0}, e.yaw, e.aim_yaw, e.aim_pitch, e.type != EnemyType::Drone && e.alive() && !rope && e.state != EState::Leap, e.vel, dt);
    if (b.fresh) { b.shots = e.shot_seq; b.hits = e.hit_seq; }
    const bool shot = b.shots != e.shot_seq, hit = b.hits != e.hit_seq; b.shots = e.shot_seq; b.hits = e.hit_seq; b.crawl += lame(e) && b.crawls ? dt * std::min(1.9f, length(b.at.vel) / .40f) : dt; b.scan += dt;
    struct Seen { bool& f; ~Seen() { f = false; } } seen{b.fresh};
    if (e.type == EnemyType::Drone || e.type == EnemyType::RoboDog || e.type == EnemyType::Dog) {
        Moving m; m.pos = b.at.pos; m.vel = b.at.vel; m.yaw = b.at.yaw; m.aim = b.at.aim; m.pitch = b.at.pitch; m.dead = dead; for (const Player& p : s.players) if (p.alive()) m.near = std::min(m.near, dist_xz(p.body.pos, e.pos));
        if (length2(e.pos - v.eye) < 45.f * 45.f && !rope && e.state != EState::Leap) m.world = &s.world;
        if (shot) b.beast.shot = 0;
        if (hit) b.beast.hurt = 0;
        if (dives(e) && dead) return;                       // it burst
        if (e.type == EnemyType::Drone) { drone_draw(out, b.beast, id, e, m); if (!dead) show_shapes(e, b.beast); return; }
        if (e.type == EnemyType::RoboDog) { robodog_draw(out, b.beast, id, e, m); if (!dead) show_shapes(e, b.beast); else if (bomb_lit(e)) red_lamp(out, b.at.pos + vec3{0, .46f, 0}, .75f + .5f * bomb_age(e) / BOMB_BEEP_S, .55f); return; }
        const Skeleton* sk = dog_skeleton(); if (!sk || b.fallen) return;
        if (!dead && !b.beast.model.empty()) remember(b, b.beast.model, b.beast.x, dt);
        if (!dead || b.beast.model.empty()) dog_pose(*sk, b.beast, e, m, dt, out.time);
        if (dead) { fall(s, b, *sk, dog_mesh(), b.beast.model, b.beast.x, e.id, -1, 1, e.hit_dir, e.hit_part, 1.f, .55f); on_floor.back()->bomb = wears_bomb(e); return; }
        skin.resize(sk->bones.size()); model_to_skin(*sk, b.beast.model, skin.data()); draw_skinned(out, dog_mesh(), b.beast.x, skin, id, {1, 1, 1, 1}, 0, 0, 1); show_shapes(e, b.beast); return;
    }
    const Rig* r = rig(); if (!r) return;
    // The stance behind the gun, legs apart and leaning in, costs height, most of all for the two giants. They grow by that much, so that the head is where the rules look for it.
    if (!b.wear) { b.wear = &outfit_enemy(e.type, e.look, wears_bomb(e)); b.size = outfit_scale(*b.wear, e.look) * (e.type == EnemyType::Juggernaut ? 1.06f : e.type == EnemyType::Heavy ? 1.05f : 1.02f); b.tint = outfit_tint(*b.wear, e.look); }
    if (b.fallen) return;
    if (e.type == EnemyType::Juggernaut) {                  // a layer of his armor breaks: the plates fall off him
        const int left = plates_left(e, b.armor); if (b.fresh || b.man.model.empty()) b.plates = left;
        while (b.plates > left) { b.plates--; plates_fall(*b.wear, 2 - b.plates, b.man.x, b.man.model, b.tint, b.at.vel, normalize(e.hit_dir), e.id * 7u + (u32)b.plates); }
    }
    // A hit in the leg: the event says where it was. When that is lost on the way, or comes after the news that he falls, a leg is picked, and it stays that one until he is up again.
    const int leg = s.tick - b.leg_tick < 24 && b.leg_tick ? b.leg : (int)((e.hit_seq + e.id) & 1); const bool by_leg = dead && e.hit_part == HIT_LEG && !rope && !b.man.model.empty();
    const f32 since = b.clock.follow((int)e.state, std::max(0.f, e.state_t - (1 - v.alpha) * TICK), dt); if (e.state == EState::Fallen) b.gave = since; else if (by_leg) b.gave = b.gave < 0 ? 0 : b.gave + dt; else b.gave = -1;
    if (b.gave < 0) b.falls = -1; else if (b.falls < 0) b.falls = (i8)leg;
    Ask k = ask_enemy(s, e, b, since); const bool folds = by_leg && b.gave < FOLDS_S; if (folds) leg_gives(k, b, b.gave);      // killed by it: the leg folds first, then the rest of him falls over it
    b.shift = b.fresh ? (rope ? dir_from_yaw_pitch(b.at.yaw, 0) * -ROPE_AHEAD : vec3{}) : damp(b.shift, rope ? dir_from_yaw_pitch(b.at.yaw, 0) * -ROPE_AHEAD : vec3{}, 6.f, dt); k.pos += b.shift; if (b.roped && !rope) b.man.dip.v -= 3.4f;      // he lands with bent knees
    b.roped = rope;
    if (dead && !folds) {
        const bool seen = !b.man.model.empty(); if (!seen) { static const int how[3] = {DEATH_F, DEATH_B, DEATH_SIDE}; clip_on(k, how[e.id % 3], e.state == EState::Dead ? 9.f : e.state_t, true); person_pose(*r, b.man, k, &s.world, dt); }        // he was dead before we came: the end of a clip shows how he lies there
        const mat4 left = b.man.x * b.man.model[(size_t)r->b[PROP_L]]; fall(s, b, r->sk, b.wear->mesh, b.man.model, b.man.x, e.id, -1, 0, e.hit_dir, e.hit_part, b.wear->girth, 1.8f * b.size); on_floor.back()->bomb = wears_bomb(e); Loose& l = on_floor.back()->thing;
        if (e.type == EnemyType::Riot) { if (const MeshId m = seen && !b.let_go ? thing("shield_riot") : 0) let_go(s, l, m, mat_trs(left.pos(), quat_from_mat(left)), true); } else if (e.flags & EF_SABOTEUR) { if (const MeshId m = thing("eq_toolbox")) let_go(s, l, m, b.lay_at, false); }
        if (l.mesh && e.state == EState::Dead) { l.tilt = l.tips ? PI * .5f : 0; l.at.y = l.floor; l.rests = true; } return;
    }
    k.far = detail(v, k.pos); if (!b.man.model.empty()) remember(b, b.man.model, b.man.x, dt);
    if (shot) person_shot(b.man, e.gun, k.big);
    if (hit) person_hit(b.man, e.hit_dir, e.hit_part, b.man.root, e.hit_part == HIT_LEG ? (u32)leg : (u32)e.hit_seq + e.id, k.big || e.type == EnemyType::Riot);
    f32 lamp = wears_bomb(e) && e.type == EnemyType::Assault ? 0.f : 1.f; if (rushes(e)) { f32 near = 99; for (const Player& q : s.players) if (q.alive()) near = std::min(near, dist(q.body.pos, e.pos)); b.blinks += dt * maniac_rate(e.state, near); lamp = e.state == EState::Throw || b.blinks - std::floor(b.blinks) < .5f ? 1.f : 0.f; }
    pose(b, k, s.world, (u32)out.frame_no + (u32)i, dt); show_person(out, b, k, id, 0, lamp, nullptr, &e);
    if (rushes(e) && lamp > 0 && !dead && !b.man.model.empty()) red_lamp(out, mul_point(b.man.x, b.man.model[(size_t)r->b[CHEST]].pos()) + forward_of(b.at.yaw) * .46f + vec3{0, .06f, 0}, e.state == EState::Throw ? .62f : .40f, .46f);      /* its light falls on him and on whatever he runs past */ if (!dead) show_shapes(e, b.man, *b.wear, !b.let_go);
}
// Nobody holds his gun in the face of a friend who stands within reach of it, least of all of the one he has just helped up. It counts where the two are drawn.
bool friend_ahead(const Sim& s, int i, const Ask& k, bool spared) {
    if (std::fabs(k.pitch) > 1.2f) return false;
    const vec3 way = dir_from_yaw_pitch(k.aim, 0), side{-way.z, 0, way.x}; for (int n = 0; n < SIM_PLAYERS; n++) if (const Player& q = s.players[n]; n != i && q.active && q.stance != Stance::Dead) {
        const vec3 at = friend_[n] && !friend_[n]->fresh ? friend_[n]->at.pos + friend_[n]->shift : q.body.pos, d = at - k.pos; if (const f32 l = dot(d, way); l > 0 && l < (spared ? 1.75f : 1.5f) && std::fabs(dot(d, side)) < (spared ? .55f : .42f) && std::fabs(d.y) < 1.2f) return true;
    }
    return false;
}
bool real_guns(const Player& p) { for (const WeaponSlot* w : {&p.weapons[0], &p.weapons[1], &p.backup}) if ((int)w->id >= (int)WeaponId::COUNT) return false; return p.cur < std::size(p.weapons); }      // before anybody asks for held(), which looks them up
void draw_player(const Sim& s, const View& v, Scene& out, int i) {
    const Player& p = s.players[i]; const f32 dt = out.dt; std::unique_ptr<Body>& slot = friend_[i]; if (!p.active) { slot.reset(); return; }
    if (!real_guns(p) || !sane(p.body.pos, p.body.vel, p.yaw, p.pitch, p.ads, p.act_t + p.act_len + p.revive_t)) return;
    const bool own = i == v.me && !v.third_person, dead = p.stance == Stance::Dead; if (slot && slot->fallen && !dead) { for (auto& f : on_floor) if (f->player == i) f->player = -2; slot.reset(); }      // back in the game; whoever lay there stays there
    if (!slot) { slot = std::make_unique<Body>(); }
    Body& b = *slot; const u32 id = scene_key(KeyKind::Player, (u32)i); b.at.follow(s.tick, v.alpha, p.body.pos - vec3{0, fall_shown(s, i), 0}, p.yaw, p.yaw, p.pitch, p.body.grounded, p.body.vel, dt);
    if (b.fresh) { b.shots = p.shot_seq; b.stance = p.stance; b.up = 9; }
    struct Seen { bool& f; ~Seen() { f = false; } } seen{b.fresh}; const Rig* r = rig();
    if (!b.wear) { b.wear = &outfit_player(p.skin); b.size = outfit_scale(*b.wear, 0); b.tint = outfit_tint(*b.wear, 0); }
    if (b.fallen || !r) return;
    const f32 was = b.clock.t; const bool throws = p.act == Act::Throw || p.act == Act::ThrowSmoke, holds = throws || p.act == Act::Place || p.act == Act::PlaceSentry; const f32 waits = throws ? THROW_READY : PLACE_READY; const bool glides = holds && b.clock.what == (int)p.act && p.act_t > waits - .02f && was > waits && was < waits + .5f; b.clock.follow((int)p.act, std::max(0.f, p.act_t - (1 - v.alpha) * TICK), dt, throws ? .12f : .4f);
    if (holds && p.act_t < waits + (throws ? .04f : .02f) && (glides || b.clock.t > waits)) b.clock.t = std::max(waits, (glides ? was : std::min(was, b.clock.t)) - 1.5f * dt);      /* glides: after a gap in the line the arm is far ahead of him, it glides back and does not jump */      // he holds the grenade, or looks for a place for the claymore: the rules stop their clock there, and the arm waits as well
    Ask k = ask_player(s, i, b, b.clock.t, v.alpha, dt);
    if (dead) {
        if (b.man.model.empty()) { clip_on(k, DEATH_B, 9.f, true); person_pose(*r, b.man, k, &s.world, dt); }
        fall(s, b, r->sk, b.wear->mesh, b.man.model, b.man.x, 0, i, 0, dir_from_yaw_pitch(b.at.yaw, 0) * -.4f, HIT_BODY, b.wear->girth, 1.8f); return;
    }
    together(s, v, i, k, b, dt); k.far = own ? 0 : detail(v, k.pos); if (!b.man.model.empty()) remember(b, b.man.model, b.man.x, dt);
    if (b.shots != p.shot_seq) { b.shots = p.shot_seq; person_shot(b.man, k.gun, false); b.slack = true; }
    if (k.gun != WeaponId::RainCheck || (k.act == RELOAD_RIFLE && k.act_at > 1.88f) || k.work > .5f) b.slack = false;
    b.spares = !own && b.man.shot > .7f && p.ads < .3f && (b.man.sling > .25f || friend_ahead(s, i, k, b.spares)); if (b.spares) { k.ready = k.aims = false; k.low = true; }      // until he shoots
    if (!p.last_stand() || p.weapons[p.cur].id == WeaponId::None) b.slung = 0;      // on the floor he shoots with the pistol. His big gun swings around his right side onto his back while his knees give way
    else { const Person& m = b.man; if (b.slung <= 0) b.slung_from = b.fresh || m.model.empty() ? r->on_back : inverse_affine(mat_trs((m.x * m.model[(size_t)r->b[CHEST]]).pos(), ry_free(m.root) * quat_from_mat(m.model[(size_t)r->b[CHEST]]))) * m.gun; b.slung = b.fresh ? 1.f : std::min(1.f, b.slung + .001f + dt / .4f); }
    pose(b, k, s.world, (u32)out.frame_no + (u32)i, dt); b.lamp = b.fresh ? (f32)p.flashlight : damp(b.lamp, p.flashlight ? 1.f : 0.f, 30.f, dt); const u32 flags = (own ? (u32)DRAW_ONLY_REFLECT_SHADOW : 0u) | (u32)DRAW_HELD_BY << i; show_person(out, b, k, id, flags, b.lamp, &p, nullptr);
    if (b.man.has_shield) shield_draw(s, v, out, b.man.shield, p.shield, id + 4, flags);
    radio_draw(out, b, i, id + 7, flags);
    // Two people half a meter apart cover each other's lamps, and in a blackout nobody would see the revive. In reality chest and hands throw that light back at both faces; the renderer does it for walls and floors only.
    bool helps = false; const int other = partner(s, i, helps); const Body* f = helps ? friend_[other].get() : nullptr; const bool close = f && !f->man.model.empty() && b.help > .35f; const f32 back = close ? std::max(b.lamp, f->lamp) : 0; b.bounce = dt > 0 ? damp(b.bounce, back, 7.f, dt) : back;
    if (close) b.bounce_at = (mul_point(b.man.x, b.man.model[(size_t)r->b[NECK]].pos()) + mul_point(f->man.x, f->man.model[(size_t)r->b[NECK]].pos())) * .5f - vec3{0, .10f, 0};
    if (b.bounce > .02f) { Light l; l.pos = b.bounce_at; l.color = {.96f, .97f, 1.f}; l.intensity = BOUNCE * b.bounce; l.radius = 2.6f; l.source_radius = .22f; out.lights.push_back(l); }
}
}
// The shield he drops is something to take, and the rules say where it lies (characters_shield.cpp draws it). It gets there out of his hand: in the picture before he falls, or, when the news comes later, from wherever it is by then.
bool people::shield_from_hand(const Sim& s, vec3 at, mat4& x) {
    const Rig* r = rig(); const MeshId m = thing("shield_riot"); if (!r || !m) return false;
    for (auto& f : on_floor) if (f->thing.mesh == m && f->age < 1.5f && dist_xz(f->thing.at, at) < 1.8f) { x = loose_place(f->thing); f->thing.mesh = 0; return true; }
    for (int i = 0; i < MAX_ENEMIES; i++) if (Body* b = enemy[i].get(); b && !b->fallen && !b->let_go && b->owner == s.enemies[i].id && s.enemies[i].type == EnemyType::Riot && (!s.enemies[i].alive() || lame(s.enemies[i])) && !b->man.model.empty() && dist_xz(b->at.pos, at) < 1.2f) { const mat4 h = b->man.x * b->man.model[(size_t)r->b[PROP_L]]; x = mat_trs(h.pos(), quat_from_mat(h)); b->let_go = true; return true; }
    return false;
}
void characters_draw(const Sim& s, const View& v, Scene& out) {
    const auto began = std::chrono::steady_clock::now(); for (int i = 0; i < MAX_ENEMIES; i++) draw_enemy(s, v, out, i);
    for (int i = 0; i < SIM_PLAYERS; i++) draw_player(s, v, out, i);
    draw_floor(s, v, out); plates_draw(s, v, out); hats_draw(s, v, out); shield_bits_draw(s, out); looks = v.third_person ? -1 : v.me; spent = std::chrono::duration<f64, std::milli>(std::chrono::steady_clock::now() - began).count();
}
// Where the lamp on a friend's shoulder strap is in this frame. world_draw() asks before the bodies are drawn, so the strap may be one frame old, but never his place.
bool characters_lamp(const Sim& s, const View& v, int player, vec3& pos, vec3* dir) {
    if (player < 0 || player >= SIM_PLAYERS || !friend_[player]) return false;
    const Body& b = *friend_[player]; if (!b.lamp_known || b.fallen || b.at.fresh || b.man.model.empty()) return false;
    TickTrack t = b.at.move; t.push(s.tick, s.players[player].body.pos + vec3{0, b.at.step, 0}, s.players[player].yaw); const vec3 moved = t.pos(v.alpha) + b.at.late - b.at.pos; pos = mul_point(b.man.x, b.lamp_at) + (length2(moved) < 1.f ? moved : vec3{});
    // The rules let him look steeply down at his friend from above, so his lamp would light a belly. Kneeling he holds it on the friend's chest and face, and in the dark everybody sees what he does. (Not into the eyes of the one he helps.)
    if (bool helps = false; dir && b.helped && b.help > .35f && rig()) if (const int other = partner(s, player, helps); helps && (other != v.me || v.third_person) && friend_[other] && !friend_[other]->man.model.empty()) { const Person& f = friend_[other]->man; const vec3 to = mul_point(f.x, f.model[(size_t)rig()->b[NECK]].pos()) - vec3{0, .06f, 0} - pos; if (length2(to) > .01f) *dir = normalize(to); }
    return true;
}
bool characters_muzzle(bool foe, int index, vec3& pos, vec3& dir) {
    const std::unique_ptr<Body>* b = foe ? (index >= 0 && index < MAX_ENEMIES ? &enemy[index] : nullptr) : (index >= 0 && index < SIM_PLAYERS ? &friend_[index] : nullptr); if (!b || !*b || !(*b)->man.has_gun || (*b)->fallen || (*b)->man.model.empty()) return false;
    const mat4& g = (*b)->man.gun; pos = mul_point(g, (*b)->man.muzzle); dir = normalize(mul_dir(g, {0, 0, -1})); return true;
}
namespace people {
const Beast* beast_shown(int i) { return i >= 0 && i < MAX_ENEMIES && enemy[i] && !enemy[i]->fallen && !enemy[i]->beast.fresh ? &enemy[i]->beast : nullptr; }
const Person* person_shown(bool foe, int i) { if (i < 0 || i >= (foe ? MAX_ENEMIES : SIM_PLAYERS)) return nullptr; const auto& b = foe ? enemy[i] : friend_[i]; return b && !b->fallen && !b->man.model.empty() ? &b->man : nullptr; }
int bodies_on_floor() { return (int)on_floor.size(); } bool body_lies(int i, vec3& at, vec3* up) { if (i < 0 || i >= (int)on_floor.size()) return false; const Fallen& f = *on_floor[(size_t)i]; at = f.fall.active ? f.fall.center() : f.x.pos(); if (up) *up = f.fall.parts.empty() ? vec3{0, 1, 0} : rotate(f.fall.parts[0].q, {0, 1, 0}); return true; } const Ragdoll* body_fall(int i) { return i >= 0 && i < (int)on_floor.size() ? &on_floor[(size_t)i]->fall : nullptr; } f64 cpu_ms() { return spent; }
}
} // namespace bf
