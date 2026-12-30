// Black Friday - the machines, as you see them: attack helicopters, the tank, and the sentry guns from the gun counter.
// The rules (game/vehicles.cpp) say where a machine is, where it aims and what is left of it. Here it gets weight: it leans into its turns, its barrels spin up before they fire, it rocks when it shoots,
// it smokes, burns, falls out of the sky and lies in the lot as a wreck.
// Everything comes from Sim::enemies. Events make a shot exact, but nothing waits for one: a guest may get them late, twice or never.
#include "client/world_internal.h"
#include "game/rules.h"
namespace bf::world {
namespace {
constexpr vec3 WIND{.75f, 0, .28f};                         // what smoke drifts with, the same way the rain falls
Rng dice{77};
vec3 any_dir() { const f32 y = dice.signed1(), a = dice.f01() * TAU, r = std::sqrt(std::max(0.f, 1 - y * y)); return {r * std::cos(a), y, r * std::sin(a)}; }
// The ground is what the map has there. The world of the rules also holds what can move, and with it the solid hulls of these very machines: a ray that starts in one of them would find its roof.
const CollisionWorld& ground(const Sim& s) { return s.map ? s.map->world : s.world; }
f32 ground_below(const Sim& s, vec3 p, f32 far = 40.f) { const RayHit h = ground(s).ray(p + vec3{0, .5f, 0}, {0, -1, 0}, far, 0); return h.hit ? h.pos.y : 0.f; }

void fire_light(Scene& out, vec3 pos, f32 power, f32 radius, f32 red = 0) { Light l; l.pos = pos; l.color = {1.f, .50f - .10f * red, .20f - .07f * red}; l.intensity = power; l.radius = radius; l.source_radius = 1.3f; out.lights.push_back(l); }       // a fire is no point: the smoke right beside it must not turn white

// ---- smoke, fire, sparks and spray that belong to a machine ----
enum Look : u8 { SMOKE, FIRE, SPARK, MIST };
struct Bit { Look look = SMOKE; vec3 pos, vel; vec4 col{1, 1, 1, 1}; f32 life = 1, s0 = .5f, s1 = 1, drag = 1, rise = 0, spin = 0, f0 = 3, f1 = 31, heat = 0, floor = -1e9f, rot = 0, age = 0, reach = 0; };      // rise: meters per second squared upwards. reach: the least length of a flame along its way, in meters
constexpr int BITS = 640; std::array<Bit, BITS> bits; int bit_n = 0;
void add(Bit b) { if (bit_n >= BITS) return; b.rot = dice.f01() * TAU; bits[(size_t)bit_n++] = b; }
void bits_move(f32 dt) {
    for (int i = 0; i < bit_n;) {
        Bit& b = bits[(size_t)i]; b.age += dt; if (b.age >= b.life) { b = bits[(size_t)--bit_n]; continue; } i++;
        const f32 k = 1.f - std::exp(-b.drag * dt); b.vel += ((b.look == SPARK ? vec3{} : WIND) - b.vel) * k; b.vel.y += b.rise * dt; b.pos += b.vel * dt; b.rot += b.spin * dt;
        if (b.pos.y < b.floor) { b.pos.y = b.floor; b.vel = {b.vel.x * .5f, -b.vel.y * .3f, b.vel.z * .5f}; }
    }
}
void bits_draw(const View& v, Scene& out) {
    static const u16 smoke = fx_sprite("smoke"), fire = fx_sprite("fire"), dust = fx_sprite("dust"), spark = fx_sprite("spark"); const vec3 ahead = rotate(v.rot, {0, 0, -1}); const f32 pixel = 2.f * std::tan(v.fov_y * .5f) / 1080.f;
    for (int i = 0; i < bit_n; i++) {
        const Bit& b = bits[(size_t)i]; const f32 t = b.age / b.life, e = 1.f - t, z = dot(b.pos - v.eye, ahead); if (z < -b.s1) continue;
        Sprite p; p.pos = b.pos; p.rot = b.rot; p.color = b.col;
        if (b.look == SPARK) {
            const f32 speed = length(b.vel); p.tex = spark; p.flags = SPRITE_ADDITIVE | SPRITE_STRETCH; p.size = std::max(b.s0, 2.2f * pixel * z); p.axis = speed > .01f ? b.vel / speed : vec3{0, 1, 0}; p.stretch = std::max(1.f, speed * .030f / p.size); p.rot = 0; p.color = {b.col.x * e, b.col.y * e * (.35f + .65f * e), b.col.z * e * e, 1};
        } else {
            const f32 in = b.reach > 0 ? 1.f : std::min(1.f, t * (b.look == FIRE ? 9.f : 7.f)), gone = 1.f - smooth01((t - (b.look == FIRE ? .22f : .38f)) / (b.look == FIRE ? .70f : .62f)); p.size = lerpf(b.s0, b.s1, 1.f - e * e); p.color.w *= in * gone; if (p.color.w < .006f) continue;
            p.tex = b.look == FIRE ? fire : b.look == MIST ? dust : smoke; p.flags = SPRITE_LIT | SPRITE_SOFT; p.frame = lerpf(b.f0, b.f1, t); p.heat = b.heat * (b.reach > 0 ? .10f + .90f * e * e : .25f + .75f * e);
            if (b.look == FIRE) if (const f32 speed = length(b.vel); speed > .5f) { p.flags |= SPRITE_STRETCH; p.axis = b.vel * ((b.reach > 0 && b.rot > PI ? -1.f : 1.f) / speed); p.stretch = std::max(1.25f + std::min(1.3f, speed * .17f), b.reach / p.size); p.rot = 0; }                               // tongues that lick the way they fly
            if (const f32 near = length(b.pos - v.eye); near < p.size) p.color.w *= sat(near / p.size * 1.6f - .6f);                               // nobody gets a wall of smoke right before his eyes
        }
        out.sprites.push_back(p);
    }
}
// One tongue of fire: it is widest where it starts, climbs, tears off and goes out while it still glows. big: its width in meters.
void flame(vec3 at, vec3 vel, f32 big) { const f32 w = big * dice.range(.75f, 1.15f); add({.look = FIRE, .pos = at + any_dir() * (.20f * big), .vel = vel + any_dir() * (.55f * std::sqrt(big)) + vec3{0, 1.3f + 1.2f * std::sqrt(big), 0}, .col = {.10f, .09f, .085f, .88f}, .life = dice.range(.32f, .60f) * std::sqrt(clampf(big, .35f, 2.5f)), .s0 = w, .s1 = w * dice.range(.30f, .55f), .drag = .9f, .rise = 4.f, .f0 = dice.range(1.f, 5.f), .f1 = dice.range(8.f, 13.f), .heat = dice.range(3.2f, 5.5f)}); }
// The fire out of a big gun: thrown far, stopped by the air and gone within a quarter of a second, before it could climb.
void jet(vec3 at, vec3 vel, f32 big) { const f32 w = big * dice.range(.75f, 1.2f); add({.look = FIRE, .pos = at + any_dir() * (.12f * big), .vel = vel + any_dir() * (.8f * big), .col = {.10f, .09f, .085f, .88f}, .life = dice.range(.10f, .24f), .s0 = w * .6f, .s1 = w, .drag = 6.f, .rise = 1.f, .f0 = dice.range(1.f, 4.f), .f1 = dice.range(9.f, 13.f), .heat = dice.range(3.4f, 5.5f)}); }
void puff(vec3 at, vec3 vel, f32 big, f32 life, f32 dark, f32 thick) { const f32 g = dark * dice.range(.85f, 1.15f); add({.look = SMOKE, .pos = at + any_dir() * (.12f * big), .vel = vel + any_dir() * (.18f * big), .col = {g * .86f, g * .98f, g * 1.22f, thick}, .life = life * dice.range(.8f, 1.2f), .s0 = .34f * big, .s1 = big * dice.range(.85f, 1.2f), .drag = .9f, .rise = .55f, .spin = dice.signed1() * .5f, .f0 = dice.range(2.f, 7.f), .f1 = 31}); }
void sparks(vec3 at, vec3 dir, f32 wide, int count, f32 fast, f32 floor) { for (int i = 0; i < count; i++) add({.look = SPARK, .pos = at, .vel = normalize(dir + any_dir() * wide) * (fast * dice.range(.35f, 1.f)), .col = {22, 13, 6, 1}, .life = dice.range(.25f, .8f), .s0 = dice.range(.012f, .022f), .drag = .8f, .rise = -9.8f, .floor = floor}); }
// Things thrown out of an explosion that burn on their way: a fire with a tail of smoke behind it.
struct Comet { vec3 pos, vel; f32 left = 0, floor = 0, wait = 0; }; std::array<Comet, 10> comets;
void comets_move(f32 dt, Scene& out) {
    for (Comet& c : comets) if (c.left > 0) {
        c.left -= dt; c.vel.y -= 9.8f * dt; c.vel *= std::exp(-.25f * dt); c.pos += c.vel * dt; if (c.pos.y < c.floor + .1f) { c.pos.y = c.floor + .1f; c.vel = {c.vel.x * .45f, std::fabs(c.vel.y) * .25f, c.vel.z * .45f}; }
        const f32 k = sat(c.left * .8f), fast = length(c.vel);
        for (c.wait -= dt; c.wait <= 0;) {                  // tongues of all lengths that overlap: white hot in front, red and thin behind, and no pattern
            const f32 step = dice.range(.010f, .030f), w = (.30f + .30f * k) * dice.range(.55f, 1.25f), f0 = dice.range(3.f, 18.f);
            add({.look = FIRE, .pos = c.pos + c.vel * (c.wait - .012f) + any_dir() * (.12f * w), .vel = c.vel * dice.range(.10f, .34f) + any_dir() * .5f + vec3{0, .5f, 0}, .col = {.10f, .09f, .085f, .82f}, .life = dice.range(.18f, .52f), .s0 = w, .s1 = w * .42f, .drag = 2.f, .rise = 1.8f, .f0 = f0, .f1 = f0 + dice.range(8.f, 14.f), .heat = dice.range(3.6f, 6.5f), .reach = std::max(w * 1.4f, fast * dice.range(.035f, .075f))});
            if (dice.chance(.45f)) puff(c.pos, c.vel * .12f + vec3{0, .5f, 0}, 1.0f, 1.9f, .05f, .50f * k); c.wait += step;
        }
        fire_light(out, c.pos + vec3{0, .3f, 0}, 10.f * k, 7.f);
    }
}

// What you see is what you hit: the capsules in which bullets look for a machine, measured on its model, laid where it has just been drawn (enemy_shown, game/ai_shapes.cpp). tests/test_client_vehicles.cpp holds them against the triangles.
struct Shape { vec3 a, b; f32 r; HitPart part; };
struct Shapes { HitShape s[BODY_SHAPES]; int n = 0; void put(const mat4& x, const Shape& q) { if (n < BODY_SHAPES) s[n++] = {mul_point(x, q.a), mul_point(x, q.b), q.r, q.part}; } template <size_t N> void put(const mat4& x, const Shape (&q)[N]) { for (const Shape& k : q) put(x, k); } void show(const Enemy& e) const { enemy_shown(e, {s, (size_t)n}); } };
// Cabin, nose, tail, the open engine on its back, the tail rotor, then what sticks out: skids, stabilizer, stub wing, mast. Its guns turn, so they are laid along their barrels.
constexpr Shape CRAFT[] = {
    {{0, 1.43f, -1.28f}, {0, 1.53f, 1.38f}, 1.00f, HIT_BODY}, {{0, 1.18f, -2.57f}, {0, 1.19f, -1.88f}, .69f, HIT_BODY}, {{0, 1.98f, 2.43f}, {0, 2.33f, 4.76f}, .32f, HIT_BODY}, {{0, 2.55f, -.67f}, {0, 2.64f, 1.69f}, .57f, HIT_WEAK}, {{0, 2.62f, 7.30f}, {0, 3.25f, 7.05f}, .65f, HIT_WEAK},
    {{0, 2.28f, 4.97f}, {0, 2.50f, 7.00f}, .23f, HIT_BODY}, {{0, 2.10f, -1.29f}, {0, 2.09f, 1.67f}, .66f, HIT_BODY}, {{0, 1.68f, .83f}, {0, 2.11f, 2.69f}, .44f, HIT_BODY}, {{-1.04f, .06f, -2.05f}, {-1.04f, .05f, 1.86f}, .06f, HIT_LIMB}, {{1.04f, .06f, -2.05f}, {1.04f, .05f, 1.86f}, .06f, HIT_LIMB},
    {{-1.f, 2.36f, 5.67f}, {1.f, 2.36f, 5.67f}, .12f, HIT_LIMB}, {{-1.53f, 1.33f, -.73f}, {1.53f, 1.33f, -.73f}, .18f, HIT_LIMB}, {{0, 3.10f, 0}, {0, 3.55f, .06f}, .09f, HIT_BODY}};
// The hull over its tracks, and at the back the two grills of the engine. The turret is measured around the middle of its ring.
constexpr Shape HULL[] = {
    {{-1.26f, .58f, -2.42f}, {-1.11f, .90f, 2.49f}, .72f, HIT_BODY}, {{1.26f, .58f, -2.42f}, {1.11f, .90f, 2.49f}, .72f, HIT_BODY}, {{0, .88f, -2.70f}, {0, 1.20f, .02f}, .52f, HIT_BODY}, {{-.80f, 1.36f, 2.65f}, {-.18f, 1.29f, 2.12f}, .40f, HIT_WEAK}, {{.80f, 1.36f, 2.65f}, {.18f, 1.29f, 2.12f}, .40f, HIT_WEAK},
    {{0, .60f, -1.12f}, {0, .82f, 2.83f}, .44f, HIT_BODY}, {{-1.06f, 1.29f, -2.36f}, {1.06f, 1.29f, -2.36f}, .25f, HIT_BODY}};
constexpr Shape TURRET{{0, .05f, .04f}, {0, -.17f, .89f}, 1.08f, HIT_BODY}, BARREL{{0, 0, .20f}, {0, 0, -4.20f}, .115f, HIT_LIMB};

// ---- tracers and the fire of their guns ----
struct Tracer { vec3 a, b; f32 age = 0; bool on = false; }; std::array<Tracer, 64> tracers; int tracer_next = 0;
void tracer(vec3 a, vec3 b) { if (dist(a, b) > 2.f) tracers[(size_t)tracer_next] = {a, b, .004f, true}; tracer_next = (tracer_next + 1) % (int)tracers.size(); }
void tracers_draw(const View& v, Scene& out, f32 dt) {
    static const u16 tex = fx_sprite("tracer"); constexpr f32 SPEED = 330.f, LENGTH = 9.f; const vec3 ahead = rotate(v.rot, {0, 0, -1}); const f32 pixel = 2.f * std::tan(v.fov_y * .5f) / 1080.f;
    for (Tracer& t : tracers) if (t.on) {
        const vec3 d = t.b - t.a; const f32 len = length(d), head = std::min(len, t.age * SPEED), tail = std::max(0.f, t.age * SPEED - LENGTH); t.age += dt; if (tail >= len) { t.on = false; continue; } if (head - tail < .05f) continue;
        Beam b; b.a = t.a + d * (tail / len); b.b = t.a + d * (head / len); b.width = std::max(.048f, 1.9f * pixel * std::max(1.f, dot(b.b - v.eye, ahead))); b.color = {9.5f, 5.0f, 2.2f, 1}; b.tex = tex; out.beams.push_back(b);
    }
}
// The shell of the tank: slow enough to be seen coming (90 meters a second, game/vehicles.cpp), a white-hot dot with a red glow around it and a thread of smoke behind it. The rules send the explosion at its end.
struct Shell { vec3 at, dir; f32 left = 0, gone = 0, wait = 0; }; std::array<Shell, 4> shells; constexpr f32 SHELL_SPEED = 90.f;
void shell_out(vec3 from, vec3 to) { Shell* q = &shells[0]; for (Shell& k : shells) if (k.left < q->left) q = &k; if (const f32 far = dist(from, to); far > 1.f) *q = {from, (to - from) / far, far, 0, 0}; }
void shells_move(const View& v, Scene& out, f32 dt) {
    static const u16 tex = fx_sprite("tracer"); const vec3 ahead = rotate(v.rot, {0, 0, -1}); const f32 pixel = 2.f * std::tan(v.fov_y * .5f) / 1080.f;
    for (Shell& q : shells) if (q.left > 0) {
        const f32 step = std::min(q.left, SHELL_SPEED * dt); q.at += q.dir * step; q.left -= step; q.gone += step; for (q.wait -= step; q.wait <= 0; q.wait += 1.1f) puff(q.at + q.dir * q.wait, any_dir() * .25f + vec3{0, .25f, 0}, .62f, 1.1f, .26f, .20f);
        const f32 z = std::max(1.f, dot(q.at - v.eye, ahead)), at_me = std::pow(sat(dot(q.dir, normalize(v.eye - q.at))), 24.f); const f32 size = std::max(.30f, 5.f * pixel * z);
        Beam b; b.a = q.at - q.dir * std::min(q.gone, 4.5f); b.b = q.at + q.dir * .25f; b.width = std::max(.12f, 2.6f * pixel * z); b.color = {13.f, 5.2f, 1.5f, 1}; b.tex = tex; out.beams.push_back(b);
        glow(out, q.at, size, {1.f, .80f, .52f}, 9.f); glow(out, q.at, size * 3.6f, {1.f, .42f, .13f}, 1.3f + 2.2f * at_me); point_light(out, q.at, {1.f, .55f, .24f}, 34.f, 13.f);
    }
}
// The mouth of a gun that fires twenty times a second is a flame that dances, not single stars. big = 1 for a helicopter's gun.
void gun_flame(vec3 at, vec3 dir, f32 big, u32 seed, f32 strength, const View& v, Scene& out) {
    static const u16 star = fx_sprite("muzzle_a"), jet = fx_sprite("muzzle_b"), ball = fx_sprite("muzzle_c"); const u32 pic = (u32)(out.time * 43.) + seed * 7u; const f32 beat = .72f + .38f * std::fabs(hash1(pic * 31u + seed)), z = big * beat, b = 12.f * strength * beat, along = std::fabs(dot(dir, normalize(at - v.eye)));
    auto sprite = [&](vec3 p, f32 size, u16 tex, u16 more, f32 stretch, f32 k) { Sprite q; q.pos = p; q.size = size; q.color = {b * k, b * k * .82f, b * k * .58f, 1}; q.tex = tex; q.flags = (u16)(SPRITE_ADDITIVE | more); q.frame = (f32)(pic % 4u); q.rot = more ? 0.f : (f32)pic * 1.9f; q.axis = dir; q.stretch = stretch; out.sprites.push_back(q); };
    if (along < .95f) sprite(at + dir * (.52f * z), 1.05f * z, jet, SPRITE_STRETCH, 1.25f, 1.f);
    sprite(at + dir * (.05f * z), .62f * z, star, 0, 0, 1.f); sprite(at + dir * (.03f * z), .46f * z, ball, 0, 0, 1.f);
    if (const f32 at_me = std::pow(sat(dot(dir, normalize(v.eye - at))), 60.f); at_me > .02f) glow(out, at, 1.5f * big, {1.f, .72f, .42f}, 5.f * strength * beat * at_me);       // into the barrels
    point_light(out, at + dir * (.5f * big), {1.f, .66f, .34f}, 34.f * big * strength * beat, 17.f * big);
}

// ---- a value that follows another one like something heavy on a spring ----
struct Sway { f32 x = 0, v = 0; void to(f32 want, f32 quick, f32 calm, f32 dt) { for (int n = std::clamp((int)std::ceil(dt / .012f), 1, 16), i = 0; i < n; i++) { const f32 h = dt / (f32)n; v += ((want - x) * quick * quick - 2.f * calm * quick * v) * h; x += v * h; } } };

struct Machine {                                            // what all of them have: where it is, smoothed, and since when it does what it does
    u32 id = 0; int slot = -1; bool seen = false, fresh = true; TickTrack move, aims; vec3 pos, was, late, vel, acc; f32 yaw = 0, was_yaw = 0, turning = 0, aim_yaw = 0, aim_pitch = 0; Sway pitch, roll;
    f32 since = 0, last_shot = 9, health = 1, smoke_t = 0, fire_t = 0, spray_t = 0, floor = 0, floor_t = 0; EState state = EState::None; vec3 rest;
    Enemy last; bool left = false, hidden = false; f32 alone = 0, embers = 1;      // a wreck the rules have taken away already (stays): as it was, since when, and how much of its fire still glows
};
struct Craft : Machine {                                    // an attack helicopter
    f32 rotor = 0, power = 1, whirl = 0; struct Gun { f32 turn = 0, fire = 0; vec3 mouth, dir; } gun[2]; struct Shot { vec3 to; int side = 0; f32 wait = 0; }; std::array<Shot, 6> next; int next_n = 0; vec3 tail; f32 tail_way = 0; bool tail_burns = false;      // tail: where its stump was in the last picture
    struct Line { bool out = false; f32 t = 0, idle = 0, gone = -1; vec3 top, foot; } line[2]; f32 hangs = 0;      // the ropes men come down on, left and right. gone: since when they fall. hangs: how long it has been standing still in the air
};
struct Tank : Machine {
    f32 run[2] = {0, 0}, fan = 0, tilt = 0, bank = 0, lift = 0, tilt_to = 0, bank_to = 0, lift_to = -1e9f, load = 0, fired = 9, puff_t[2] = {0, 0}, wisp_t = 0, mg_yaw = 0, mg_pitch = 0, mg_fire = 0; Sway sink, shove; bool bang = false; vec3 shell_to; vec3 mg_aim, mg_to; bool mg_shot = false;      // run: how far each track has rolled. fired: seconds since the big gun. mg: the machine gun on its roof
};
struct Guard : Machine {                                    // a sentry gun
    f32 open = 0, kick = 9, still = 0, search = 0, seen_yaw = 0; bool first = true;
};
std::vector<std::unique_ptr<Craft>> crafts; std::vector<std::unique_ptr<Tank>> tanks; std::vector<std::unique_ptr<Guard>> guards;
struct Loose { MeshId mesh = 0; vec3 pos, vel, axis; quat rot; f32 rate = 0, floor = 0, age = 0; u32 owner = 0, key = 0; bool rests = false; }; std::vector<Loose> loose;      // the rotor that breaks off

// Where it is and how it hangs in the air. What the network corrects in one step is shown over a moment; everything that leans is worked out from the way it really moves on the screen.
void follow(Machine& c, const Enemy& e, const Sim& s, const View& v, f32 dt, f32 fastest, f32 quick) {      // fastest: meters per second; what is faster than that is a correction. quick: how closely the guns follow their orders
    c.move.push(s.tick, e.pos, e.yaw); c.aims.push(s.tick, {e.aim_pitch, 0, 0}, e.aim_yaw); const vec3 p = c.move.pos(v.alpha); const f32 y = c.move.angle(v.alpha), ay = c.aims.angle(v.alpha), ap = c.aims.pos(v.alpha).x;
    if (c.fresh) { c.pos = c.was = p; c.yaw = c.was_yaw = y; c.aim_yaw = ay; c.aim_pitch = ap; c.fresh = false; }
    if (dt <= 0) return;
    const vec3 d = p - c.was, before = c.pos; const f32 way = length(d), most = fastest * dt + .04f; if (way > 12.f) c.late = {}; else if (way > most) c.late -= d * (1.f - most / way);
    c.was = p; c.late *= std::exp(-6.f * dt); c.pos = p + c.late; const vec3 old = c.vel; if (way <= 12.f) c.vel = damp(c.vel, (c.pos - before) / dt, 9.f, dt); vec3 a = (c.vel - old) / dt; if (const f32 l = length(a); l > 28.f) a *= 28.f / l; c.acc = damp(c.acc, a, 6.f, dt);
    c.turning = damp(c.turning, clampf(wrap_pi(y - c.was_yaw) / dt, -6.f, 6.f), 7.f, dt); c.was_yaw = y; c.yaw = y;
    c.aim_yaw = wrap_pi(c.aim_yaw + wrap_pi(ay - c.aim_yaw) * (1.f - std::exp(-quick * dt))); c.aim_pitch = damp(c.aim_pitch, ap, quick, dt);
}
void lean(Craft& c, const Enemy& e, f32 dt) {
    const vec3 ahead = dir_from_yaw_pitch(c.yaw, 0), right{-ahead.z, 0, ahead.x}; const f32 va = dot(c.vel, ahead), vr = dot(c.vel, right), aa = dot(c.acc, ahead), ar = dot(c.acc, right);
    if (e.state == EState::Dying) {                         // the tail is gone: it wallows around its mast, worse and worse
        const f32 k = smooth01(c.since / 1.3f), t = c.since; c.pitch.to(-.10f - k * (.13f + .10f * std::sin(t * 2.4f)), 3.2f, .5f, dt); c.roll.to(k * (.18f * (c.id & 1 ? 1.f : -1.f) + .20f * std::sin(t * 3.1f + (f32)c.id)), 3.2f, .5f, dt); return;
    }
    // The hit shapes stand level (game/ai_shapes.cpp), so the long tail may not swing far: little nose, more roll. Whoever aims at the tail rotor hits it.
    c.pitch.to(clampf(-aa * .026f - va * .0055f, -.105f, .085f), 2.6f, .62f, dt); c.roll.to(clampf(-ar * .042f - vr * .008f - c.turning * .06f, -.27f, .27f), 2.6f, .60f, dt);
}
void burst(vec3 at, vec3 vel, f32 big) { for (int i = 0; i < 6; i++) flame(at + any_dir() * (.3f * big), vel * .4f + any_dir() * (2.6f * big), big * dice.range(.8f, 1.5f)); for (int i = 0; i < 5; i++) puff(at, vel * .3f + any_dir() * (1.4f * big), 2.2f * big, 2.6f, .12f, .6f); }
// The end of a big one. The rules send the explosion (fx.cpp); here is what flies away from it: burning pieces, sparks, fire that rolls up.
void blow_up(vec3 at, f32 floor) {
    for (int i = 0; i < 9; i++) flame(at + any_dir() * 1.1f, any_dir() * 3.f + vec3{0, 2.5f, 0}, dice.range(1.8f, 3.4f)); for (int i = 0; i < 10; i++) puff(at + any_dir() * 1.5f, any_dir() * 2.2f + vec3{0, 2.2f, 0}, dice.range(3.5f, 5.5f), 5.f, .09f, .72f);
    int n = 0; for (Comet& q : comets) if (q.left <= 0 && n < 7) { const f32 a = ((f32)n + dice.f01()) / 7.f * TAU; q = {at, vec3{std::cos(a), 0, std::sin(a)} * dice.range(5.f, 12.f) + vec3{0, dice.range(6.f, 11.f), 0}, dice.range(1.6f, 3.0f), floor, 0}; n++; }
    sparks(at, {0, 1, 0}, 1.1f, 60, 17.f, floor + .02f);
}
bool loose_step(Loose& l, f32 dt) {                         // a broken part on its way, true when it hits the ground hard
    l.vel.y -= 9.8f * dt; l.pos += l.vel * dt; l.rot = normalize(quat_axis(l.axis, l.rate * dt) * l.rot); l.rate *= std::exp(-.35f * dt); if (l.pos.y >= l.floor + .24f) return false;
    const bool hard = std::fabs(l.vel.y) > 2.5f; l.pos.y = l.floor + .24f; l.vel = {l.vel.x * .5f, std::fabs(l.vel.y) * .24f, l.vel.z * .5f}; l.rate *= .4f; const vec3 up = rotate(l.rot, {0, 1, 0}); l.rot = normalize(nlerp(l.rot, quat_from_to(up, up.y < 0 ? vec3{0, -1, 0} : vec3{0, 1, 0}) * l.rot, .8f)); if (l.vel.y < .5f && std::fabs(l.rate) < .4f) l.rests = true; return hard;
}
void crash(Craft& c, const Sim& s) {                        // it hits the ground, and its rotor flies on
    const f32 floor = c.floor; const vec3 at = c.rest + vec3{0, 1.1f, 0}; blow_up(at, floor); std::erase_if(loose, [&](const Loose& l) { return l.owner == c.id; });
    const MeshId broken = mesh_or("veh_gunheli_rotor"), m = broken ? broken : mesh_or("heli_rotor"); if (!m) return;
    // It leaves over the free lot, away from the store, for a place where nothing stands: not into a car, a wall or a flower bed.
    vec3 out = c.vel; out.y = 0; if (s.map && s.map->bounds.valid()) out += normalize(vec3{0, 0, c.rest.z >= 0 ? 1.f : -1.f}) * 4.f; out = length2(out) > .1f ? normalize(out) : vec3{0, 0, 1};
    Loose l{m, at + vec3{0, 2.4f, 0}, {1.f, 7.5f, 0}, normalize(vec3{.25f * dice.signed1(), 1, .25f * dice.signed1()}), quat_yaw(c.rotor), 15.f, floor, 0, c.id, c.id & 0xffu, false};
    const auto end = [&] { Loose t = l; for (int i = 0; i < 480 && !t.rests; i++) loose_step(t, 1.f / 60.f); return t; }; const f32 carries = std::max(.5f, end().pos.x - l.pos.x); vec3 to = c.rest + out * 9.f; f32 best = 1e9f;
    for (int a = 0; a < 9; a++) for (f32 far = 7.f; far < 16.f; far += 2.f) {
        const f32 turn = (f32)((a + 1) / 2) * (a & 1 ? .36f : -.36f); const vec3 d = rotate(quat_yaw(turn), out), p = c.rest + d * far; f32 cost = std::fabs(turn) * .7f + std::fabs(far - 9.f) * .1f; if (cost >= best) continue;
        const RayHit below = s.world.ray({p.x, floor + 3.f, p.z}, {0, -1, 0}, 4.f, 0); if (!below.hit || std::fabs(below.pos.y - floor) > .12f) cost += 8.f; if (s.world.ray(at + vec3{0, 1.6f, 0}, d, far, 0).hit) cost += 5.f;
        for (int k = 0; k < 12 && cost < best; k++) { const f32 w = (f32)k / 12.f * TAU; if (const RayHit h = s.world.ray({p.x, floor + .4f, p.z}, {std::cos(w), 0, std::sin(w)}, 5.5f, 0); h.hit) cost += .25f + 1.4f * (1.f - h.t / 5.5f); }
        if (cost < best) { best = cost; to = p; }
    }
    l.vel = {(to.x - l.pos.x) / carries, 7.5f, (to.z - l.pos.z) / carries};
    // Two of its blades are torn off, and this side ends up towards the wreck: the flight is played through ahead, and it starts turned by what was missing. It spins, nobody sees where it begins.
    if (broken) for (int k = 0; k < 3; k++) { const Loose t = end(); const vec3 is = rotate(t.rot, {-1, 0, 1}), want = c.rest - t.pos; if (length2(vec3{want.x, 0, want.z}) > .5f) l.rot = normalize(quat_yaw(wrap_pi(std::atan2(-want.x, -want.z) - std::atan2(-is.x, -is.z))) * l.rot); }
    loose.push_back(l);
}
void loose_draw(Scene& out, f32 dt) {
    for (Loose& l : loose) {
        l.age += dt; if (!l.rests && loose_step(l, dt)) sparks(l.pos, {0, 1, 0}, 1.3f, 22, 12.f, l.floor + .02f);
        DrawItem& d = out.moving(l.mesh, mat_trs(l.pos, l.rot), scene_key(KeyKind::Debris, 0x7000u | l.key, 1)); d.tint = {.46f, .43f, .41f, 1}; d.emissive = 0;
    }
}
// Fire and smoke of something that lies there and burns. fresh: 1 right after the crash, less later.
void burning(Machine& c, vec3 at, f32 big, f32 dt, f32 share) {
    if (share <= 0) return;
    for (c.fire_t -= dt; c.fire_t <= 0; c.fire_t += .020f / share) flame(at + vec3{dice.signed1() * .75f * big, dice.f01() * .3f, dice.signed1() * .75f * big}, {}, dice.range(.7f, 1.6f) * big);
    for (c.smoke_t -= dt; c.smoke_t <= 0; c.smoke_t += .13f / share) { puff(at + vec3{dice.signed1() * .4f, 1.7f * big, dice.signed1() * .4f}, {0, 2.9f, 0}, 3.9f * big, 6.f, .028f, .78f); if (dice.chance(.5f)) add({.look = SPARK, .pos = at + any_dir() * .6f, .vel = {dice.signed1() * .8f, dice.range(1.8f, 4.f), dice.signed1() * .8f}, .col = {14, 7, 2.6f, 1}, .life = dice.range(.9f, 2.2f), .s0 = .014f, .drag = .7f, .rise = .8f}); }
}
// A wreck lies where the rules say, on their floor: it is solid, so a ray down to the ground would only find its own roof. A guest sees the last bit of the fall after the news of it.
void lies(Machine& c, const Enemy& e, f32 dt) { if (dt <= 0 || dist(c.rest, e.pos) < .01f || dist(c.rest, e.pos) > 6.f) c.rest = e.pos; else c.rest = damp(c.rest, e.pos, 14.f, dt); c.floor = e.pos.y; }
// The rules take a wreck away the moment the next wave begins. Nobody should see that: it goes as soon as he looks elsewhere, after 20 s at the latest, and then behind smoke. The light of its fire fades.
bool in_sight(const Sim& s, const View& v, const Machine& c, f32 big) {      // big: half its length
    const vec3 d = c.rest + vec3{0, 1.f, 0} - v.eye; const f32 far = length(d), half = std::atan(2.6f * std::tan(v.fov_y * .5f)) + std::asin(std::min(1.f, big / std::max(far, .1f)));
    if (far < std::min(2.6f, big) || far > 150.f || dot(d / far, rotate(v.rot, {0, 0, -1})) < std::cos(std::min(half, PI))) return false;
    for (const f32 z : {.4f, -.3f, -.9f}) for (const f32 y : {.10f, .36f}) if (!ground(s).blocked(v.eye, c.rest + dir_from_yaw_pitch(c.yaw, 0) * (z * big) + vec3{0, y * big, 0}, COL_BLOCKS_SIGHT)) return true;
    return false;
}
bool stays(Machine& c, const Sim& s, const View& v, f32 dt, f32 big) {
    if (!c.left) { if (c.state != EState::Dead || c.last.state != EState::Dead) return false; c.left = true; c.slot += MAX_ENEMIES; } c.alone += dt;
    if (!c.hidden) { if (c.alone > 20.f && dice.chance(dt * 48.f)) puff(c.rest + dir_from_yaw_pitch(c.yaw, 0) * ((dice.signed1() * .9f - .2f) * big) + vec3{0, dice.range(.05f, .25f) * big, 0}, {0, 1.f, 0}, .8f * big, 3.4f, .06f, .92f); c.hidden = c.alone > 22.4f || !in_sight(s, v, c, big); }
    if (c.hidden) c.embers -= dt / 1.2f; return c.embers > 0;
}
// Damage shows: gray smoke from the engine below half, black smoke and fire below a quarter, and everybody sees how far you are.
void wounds(Machine& c, vec3 engine, vec3 back, vec3 wash, vec3 lick, bool lost, const View& v, Scene& out) {      // wash: where its smoke goes. lick: where the flames go
    const f32 dt = out.dt, hurt = lost ? 1.f : c.health < .5f ? lerpf(.35f, 1.f, sat((.5f - c.health) * 4.f)) : 0.f, burns = lost ? 1.f : c.health < .25f ? lerpf(.5f, 1.f, sat((.25f - c.health) * 5.f)) : 0.f, far = clampf(1.4f - dist(c.pos, v.eye) / 110.f, .4f, 1.f);
    if (hurt > 0) for (c.smoke_t -= dt; c.smoke_t <= 0; c.smoke_t += 1.f / (lerpf(11.f, 26.f, std::max(hurt * .7f, burns)) * far)) puff(engine + back * dice.range(.2f, .8f) + vec3{0, .25f, 0}, wash, lerpf(2.0f, 3.4f, std::max(hurt * .5f, burns)), lerpf(2.2f, 3.6f, std::max(hurt * .5f, burns)), burns > 0 ? .035f : lerpf(.42f, .20f, hurt), lerpf(.50f, .78f, std::max(hurt * .6f, burns)));
    if (burns <= 0) return;
    for (c.fire_t -= dt; c.fire_t <= 0; c.fire_t += .016f / (far * (lost ? 1.5f : 1.f))) { flame(engine + back * dice.range(-.2f, .5f), lick, lerpf(.50f, .95f, burns) * (lost ? 1.35f : 1.f)); if (dice.chance(.05f)) sparks(engine, {0, .2f, 0}, 1.f, 3, 7.f, -1e9f); }
    fire_light(out, engine + back * .5f + vec3{0, .25f, 0}, (13.f + 19.f * burns) * (.82f + .24f * noise(out.time * 13., c.id)), 15.f);      // low in the flames: above them the smoke stays dark
}
void draw_rope(Scene& out, vec3 top, vec3 bottom, u32 key) {       // the mesh is 12 m long and hangs down from its origin
    const MeshId m = mesh_or("rope"); const vec3 d = bottom - top; const f32 len = length(d); if (m && len > .05f) out.moving(m, mat_trs(top, quat_from_to({0, -1, 0}, d / len), {1, len / 12.f, 1}), key);
}
// A machine that brings men (Enemy::rounds = how many still sit in it) hangs both ropes out as soon as it stands still in the air. A man holds on to his, so it runs from the boom to him and then straight down.
// They stay for the next ones and are let go when nobody comes any more, when the machine flies on, or when it is hit.
void ropes(Craft& c, const Enemy& e, const Sim& s, Scene& out, const vec3 (&boom)[2], f32 dt) {
    const vec3 ahead = dir_from_yaw_pitch(c.yaw, 0), right{-ahead.z, 0, ahead.x}; bool busy[2] = {false, false}; f32 hands[2] = {-1e9f, -1e9f};
    c.hangs = length(c.vel) < .8f && std::fabs(c.turning) < .15f ? c.hangs + dt : length(c.vel) > 1.6f ? 0.f : c.hangs; const bool brings = e.rounds > 0 && e.state != EState::Dying && e.state != EState::Dead, stands = brings && c.hangs > .3f && c.pos.y - c.floor < 14.f;
    if (stands) for (int k = 0; k < 2; k++) if (Craft::Line& l = c.line[k]; !l.out) { l = {}; l.out = true; l.t = -.25f * (f32)k; l.foot = {boom[k].x, ground_below(s, boom[k]), boom[k].z}; }
    if (e.state != EState::Dying && e.state != EState::Dead) for (const Enemy& q : s.enemies) if (q.alive() && q.state == EState::Rappel && q.rope_y > .05f && dist_xz(q.pos, c.pos) < 3.f && q.pos.y + q.rope_y < c.pos.y + 4.f) {
        const int k = dot(q.pos - c.pos, right) > 0; Craft::Line& l = c.line[k]; if (!l.out) { l = {}; l.out = true; l.foot = q.pos; } busy[k] = true; l.foot = damp(l.foot, q.pos, 14.f, dt); hands[k] = std::max(hands[k], q.pos.y + q.rope_y + 1.9f);
    }
    for (int k = 0; k < 2; k++) {
        Craft::Line& l = c.line[k]; if (!l.out) continue; l.t += dt; l.idle = busy[k] || (stands && l.gone < 0) ? 0.f : l.idle + dt; if (!busy[k] && l.gone < 0) { l.foot.x = damp(l.foot.x, boom[k].x, 1.4f, dt); l.foot.z = damp(l.foot.z, boom[k].z, 1.4f, dt); } if (l.gone < 0 && !busy[k] && (l.idle > 7.f || e.state == EState::Dying || dist_xz(l.foot, boom[k]) > 2.6f)) l.gone = 0;
        if (l.gone < 0) l.top = boom[k]; else l.gone += dt; const f32 fall = l.gone > 0 ? 4.9f * l.gone * l.gone : 0.f, roll = sat(l.t / .45f); const vec3 top = l.top - vec3{0, fall, 0}, sway{.07f * noise(out.time * 1.3, c.id * 5 + (u32)k), 0, .07f * noise(out.time * 1.1, c.id * 5 + 9 + (u32)k)};
        if (top.y < l.foot.y + .3f || e.state == EState::Dead) { l.out = false; continue; }
        const vec3 bend{l.foot.x, std::max(l.foot.y + .2f, std::min(top.y - .35f, busy[k] ? std::max(hands[k], top.y - 2.2f) : top.y - .9f)), l.foot.z}, foot = l.foot + sway + vec3{0, .02f, 0}; draw_rope(out, top, bend, scene_key(KeyKind::Rope, 0x4000u | (u32)c.slot, (u32)k * 2)); draw_rope(out, bend, bend + (foot - bend) * (roll * roll), scene_key(KeyKind::Rope, 0x4000u | (u32)c.slot, (u32)k * 2 + 1));
    }
}
void draw_craft(Craft& c, const Enemy& e, const Sim& s, const View& v, Scene& out, int rank) {
    const f32 dt = out.dt; const bool dead = e.state == EState::Dead, falls = e.state == EState::Dying; const u32 slot = 0x4000u | (u32)c.slot; auto key = [&](u32 part) { return scene_key(KeyKind::Enemy, slot, part); };
    if (e.state != c.state) { const bool first = c.state == EState::None; if (falls && !first) { burst(c.gun[0].mouth * .5f + c.gun[1].mouth * .5f + vec3{0, 2.f, 0}, c.vel, 1.5f); sparks(c.pos + vec3{0, 2.6f, 0}, {0, .3f, 0}, 1.2f, 34, 13.f, -1e9f); } c.state = e.state; c.since = first ? e.state_t : 0.f; if (dead) { lies(c, e, 0); if (!first) crash(c, s); c.fire_t = c.smoke_t = 0; } } else c.since += dt; if (dead) lies(c, e, dt);
    c.health = damp(c.health, sat(e.hp / std::max(1.f, e.hp_max)), 6.f, dt); if ((c.floor_t -= dt) <= 0 && !dead) { c.floor_t = .25f; c.floor = ground_below(s, c.pos); }
    const MeshId own = mesh_or("veh_gunheli"), body = own ? own : mesh_or("heli"), wreck = mesh_or("veh_gunheli_wreck"); static const f32 lamps = vfs_exists("tex/heli_e.bft") ? 1.f : 0.f;

    if (dead) {
        const MeshId m = wreck ? wreck : body; const f32 side = c.id & 1 ? 1.f : -1.f; const mat4 x = wreck ? mat_trs(c.rest, quat_yaw(c.yaw)) : mat_trs(c.rest + vec3{0, .02f, 0}, quat_yaw_pitch_roll(c.yaw, -.05f, .47f * side)); if (m && !c.hidden) { DrawItem& d = out.moving(m, x, key(1)); if (!wreck) { d.tint = {.17f, .155f, .15f, 1}; d.emissive = 0; } }
        vec3 a{0, 2.0f, .7f}, b{0, 1.5f, -2.6f}; quat q; if (wreck) { gfx_socket(wreck, "fire_a", a, q); gfx_socket(wreck, "fire_b", b, q); } a = mul_point(x, a); b = mul_point(x, b);
        const f32 k = lerpf(1.f, .55f, smooth01((c.since - 14.f) / 30.f)) * std::max(0.f, c.embers), far = dist(c.rest, v.eye), share = c.hidden ? 0.f : k * clampf(1.5f - far / 90.f, .45f, 1.f), dance = .80f + .20f * noise(out.time * 9., c.id) + .14f * noise(out.time * 23., c.id + 5);
        burning(c, dice.chance(.62f) ? a : b, lerpf(.8f, 1.25f, k), dt, share); const f32 up = lerpf(.35f, 1.f, smooth01(c.since / 4.f)); fire_light(out, a - vec3{0, .5f, 0}, 74.f * k * dance * up, 24.f); fire_light(out, b - vec3{0, .1f, 0}, 30.f * k * (1.6f - dance) * up, 13.f, 1.f); return;      // low in the flames: higher up they would color the smoke, which is black
    }

    lean(c, e, dt); const f32 calm = falls ? 0.f : 1.f; const vec3 wind = vec3{.17f * noise(out.time * .41, c.id * 3), .13f * noise(out.time * .57, c.id * 3 + 1), .17f * noise(out.time * .37, c.id * 3 + 2)} * calm;
    c.power = damp(c.power, falls ? .55f : 1.f, .8f, dt); c.rotor += dt * 38.f * c.power; if (c.rotor > TAU * 1000.f) c.rotor -= TAU * 1000.f;
    // The machine turns around a point under its mast, about where its cabin is: there the lean moves nothing.
    constexpr vec3 HEART{0, 1.5f, 0}; const mat4 x = mat_trs(c.pos + wind + HEART, quat_yaw_pitch_roll(c.yaw, c.pitch.x + .012f * noise(out.time * .8, c.id + 9), c.roll.x + .020f * noise(out.time * .7, c.id + 8))) * mat_translate(-HEART);
    auto at = [&](const char* socket, vec3 def) { quat r; gfx_socket(body, socket, def, r); return mul_point(x, def); }; vec3 p; quat q;
    if (body) out.moving(body, x, key(1)).emissive = own ? 1.f : lamps;
    Shapes hit; hit.put(x, CRAFT);
    if (const MeshId r = mesh_or("heli_rotor"); r && body && gfx_socket(body, "rotor", p, q)) out.moving(r, x * mat_trs(p, quat_yaw(c.rotor)), key(2)).emissive = lamps;
    if (const MeshId t = mesh_or("heli_tailrotor"); t && body && gfx_socket(body, "tailrotor", p, q)) out.moving(t, x * mat_trs(p, quat_axis({1, 0, 0}, c.rotor * (falls ? 1.1f : 2.7f))), key(3)).emissive = lamps;

    { const vec3 boom[2] = {at("rope_l", {-1.15f, 2.45f, -.9f}), at("rope_r", {1.15f, 2.45f, -.9f})}; ropes(c, e, s, out, boom, dt); }

    // Two guns. They point where the rules aim, as far as their mounts let them; the barrels need .8 s before the first shot leaves them.
    const bool fires = e.state == EState::Fire, ready = fires || e.state == EState::Aim; c.whirl = approach(c.whirl, ready ? 1.f : 0.f, dt * (ready ? 1.35f : .55f)); c.last_shot += dt;
    const vec3 aim = dir_from_yaw_pitch(c.aim_yaw, c.aim_pitch), local = rotate(conj(quat_from_mat(x)), aim); const f32 ly = clampf(yaw_from_dir(local), -1.9f, 1.9f), lp = clampf(pitch_from_dir(local), -1.35f, .45f); const quat turn = quat_yaw_pitch_roll(ly, lp, 0); const MeshId barrels = mesh_or("veh_gunheli_gun"), mount = mesh_or("veh_gunheli_mount");
    for (int k = 0; k < 2; k++) {
        Craft::Gun& g = c.gun[k]; vec3 seat{k ? 1.25f : -1.25f, .75f, -.45f}, mouth{0, 0, -.85f}; quat r; if (own) gfx_socket(body, k ? "gun_r" : "gun_l", seat, r); const mat4 at_gun = x * mat_trs(seat, turn); hit.put(at_gun, Shape{{0, 0, .30f}, {0, 0, -.80f}, .17f, HIT_LIMB}); if (barrels) gfx_socket(barrels, "muzzle", mouth, r);
        g.turn += dt * c.whirl * (k ? 58.f : -58.f); if (std::fabs(g.turn) > TAU * 1000.f) g.turn = 0; if (mount) out.moving(mount, at_gun, key(4 + (u32)k)); if (barrels) { DrawItem& d = out.moving(barrels, at_gun * mat_from_quat(quat_axis({0, 0, 1}, g.turn)), key(6 + (u32)k)); d.emissive = 0; }
        g.mouth = mul_point(at_gun, mouth); g.dir = normalize(mul_dir(at_gun, {0, 0, -1})); g.fire = std::max(0.f, g.fire - dt);
    }
    hit.show(e);
    // Every event is one round of the stream, two or three times as many are in the air.
    for (int i = 0; i < c.next_n;) { Craft::Shot& n = c.next[(size_t)i]; if ((n.wait -= dt) > 0) { i++; continue; } Craft::Gun& g = c.gun[n.side]; g.fire = .07f; tracer(g.mouth, n.to); n = c.next[(size_t)--c.next_n]; }
    if (fires && (c.last_shot < .40f || c.since < .25f)) for (int k = 0; k < 2; k++) { gun_flame(c.gun[k].mouth, c.gun[k].dir, 1.f, c.id * 2u + (u32)k, c.gun[k].fire > 0 ? 1.f : .62f, v, out); if (dice.chance(dt * 14.f)) puff(c.gun[k].mouth, c.gun[k].dir * 2.f + c.vel * .5f, .8f, .8f, .42f, .12f); }

    // Lamps: red, green and white, a red one that blinks, and the searchlight on whatever it is after
    const f32 blink = std::fmod(out.time * 1.1 + (f64)c.id * .3, 1.0) < .12 ? 1.f : 0.f, power = falls ? (std::fmod(out.time * 7. + (f64)c.id, 1.0) < .45 ? .25f : 1.f) : 1.f; glow(out, at("nav_l", {-1.08f, 1.4f, -1}), .35f, {1, .1f, .06f}, .9f * power); glow(out, at("nav_r", {1.08f, 1.4f, -1}), .35f, {.1f, 1, .3f}, .9f * power); glow(out, at("nav_tail", {0, 3, 6.75f}), .30f, {1, 1, 1}, .7f * power); if (blink > 0) glow(out, at("beacon", {0, 3.35f, 1.2f}), 1.1f, {1, .08f, .04f}, 2.4f);
    if (const f32 lamp = falls ? sat(1.f - c.since * .8f) * power : 1.f; lamp > .01f) {
        const vec3 from = at("searchlight", {.35f, .82f, -4.7f}); const f32 idle = ready ? 0.f : .05f, sy = c.aim_yaw + idle * noise(out.time * .5, c.id + 31), sp = std::min(c.aim_pitch + idle * noise(out.time * .43, c.id + 32), -.10f); const vec3 d = dir_from_yaw_pitch(sy, sp); const f32 chop = 1.f + .035f * std::sin(c.rotor * 2.f);
        Light l; l.type = LightType::Spot; l.flags = rank < 2 ? LIGHT_SHADOW | LIGHT_VOLUMETRIC : 0; l.pos = from; l.dir = d; l.color = {.88f, .94f, 1.f}; l.intensity = 2400.f * chop * lamp; l.radius = 75.f; l.cos_inner = std::cos(3.6f * DEG); l.cos_outer = std::cos(7.f * DEG); l.source_radius = .16f; out.lights.push_back(l);
        const vec3 to_eye = normalize(v.eye - from); const f32 face = std::max(0.f, dot(to_eye, d)), into = std::pow(face, 24.f); const vec3 glare = from + to_eye * (.42f * smooth01(face * 1.6f));      // whoever looks into it sees no lamp, only light: the glare lies before its housing
        glow(out, glare, .7f + 1.1f * into, {.88f, .95f, 1.f}, (.9f + 2.4f * std::pow(face, 10.f)) * lamp); if (into > .02f) glow(out, glare, 2.f + 5.f * into, {.70f, .82f, 1.f}, .30f * into * lamp);
        if (own && rank < 2 && dist(c.pos, v.eye) < 90.f) {      // at night a dark machine is a hole in the sky. What its own lamps throw back at it shows what it is: cold light on the chin, a warm work lamp over each door
            point_light(out, from + rotate(quat_yaw(c.yaw), {0, -.15f, -.75f}), {.80f, .90f, 1.f}, 9.f * lamp, 5.5f); if (into < .3f) glow(out, mul_point(x, {0, 1.165f, -3.45f}), .55f, {.85f, .93f, 1.f}, .8f * lamp * std::max(0.f, dot(normalize(v.eye - from), rotate(quat_yaw(c.yaw), {0, 0, -1.f}))));
            for (f32 k : {-1.f, 1.f}) {
                const vec3 w = mul_point(x, {1.40f * k, 2.36f, .10f}); Light d; d.type = LightType::Spot; d.pos = w; d.dir = normalize(mul_dir(x, {-.22f * k, -.86f, .46f})); d.color = {1.f, .74f, .46f}; d.intensity = 11.f * power; d.radius = 5.f; d.cos_inner = std::cos(38.f * DEG); d.cos_outer = std::cos(74.f * DEG); d.source_radius = .06f; out.lights.push_back(d); glow(out, w, .16f, {1.f, .78f, .5f}, .9f * power);
            }
        }
    }

    const vec3 back = rotate(quat_yaw(c.yaw), {0, 0, 1.f}); wounds(c, at("engine", {0, 2.95f, 1.35f}), back, c.vel * .5f + back * 2.4f + vec3{0, .5f, 0}, c.vel * .85f + back * 2.2f - vec3{0, .8f, 0}, falls, v, out);     if (const vec3 end = at("tail", {0, 2.4f, 5.9f}); falls && dt > 0) {        // the stump swings around faster than flames are born: they are laid along the way it took, short ones that touch each other, and behind them its smoke draws a spiral
        const f32 way = c.tail_burns ? dist(end, c.tail) : 0.f; const bool jump = !c.tail_burns || way > 6.f; const int n = jump ? 1 : std::clamp((int)std::ceil(way / .22f), 1, 9);
        for (int i = 0; i < n; i++) if (way > .1f || dice.chance(dt * 45.f)) { const f32 w = dice.range(.55f, .95f); add({.look = FIRE, .pos = lerp(c.tail, end, jump ? 1.f : ((f32)i + dice.f01()) / (f32)n) + any_dir() * .10f, .vel = c.vel * .7f + (jump ? vec3{} : (end - c.tail) * (.16f / dt)) + any_dir() * .5f + vec3{0, 1.6f, 0}, .col = {.10f, .09f, .085f, .85f}, .life = dice.range(.13f, .30f), .s0 = w, .s1 = w * .72f, .drag = 2.f, .rise = 3.f, .f0 = dice.range(2.f, 6.f), .f1 = dice.range(9.f, 13.f), .heat = dice.range(3.2f, 5.2f)}); }
        if ((c.tail_way += way) > .8f && !jump) { c.tail_way = 0; puff(end, c.vel * .3f + any_dir() * .3f, 1.3f, 2.1f, .05f, .42f); } c.tail = end; c.tail_burns = true;
    }
    // The wind of its rotor on the wet lot
    if (const f32 high = c.pos.y - c.floor; high < 19.f && c.floor < 1.5f && dist(c.pos, v.eye) < 70.f && (c.spray_t -= dt) <= 0) { c.spray_t = .045f; const f32 a = dice.f01() * TAU, k = sat(1.4f - high / 19.f) * std::max(.35f, s.rain); const vec3 o{std::cos(a), 0, std::sin(a)}, foot{c.pos.x, c.floor, c.pos.z}; if (world_under_sky(s, foot + vec3{0, .5f, 0})) add({.look = MIST, .pos = foot + o * dice.range(2.5f, 5.5f) + vec3{0, .3f, 0}, .vel = o * dice.range(6.f, 11.f) + vec3{0, .3f, 0}, .col = {.62f, .66f, .72f, .17f * k}, .life = dice.range(.9f, 1.7f), .s0 = .7f, .s1 = dice.range(2.2f, 3.8f), .drag = 1.6f, .rise = .1f, .spin = dice.signed1() * .5f, .f0 = dice.range(4.f, 10.f), .f1 = 31}); }
}
// ---- the tank ----
// The track runs over the same curve as in art/vehicles/vkit.py: down around the idler in front, back under the road wheels, up around the sprocket, and forward again on top, where it sags a little.
constexpr int LINKS = 72; constexpr f32 TRACK_X = 1.27f, WHEEL_UP = .382f, WHEEL_R = .340f, WHEEL_AT[6] = {2.02f, 1.21f, .40f, -.41f, -1.22f, -2.03f}; constexpr vec3 IDLER{2.665f, .690f, .300f}, SPROCKET{-2.665f, .700f, .300f};      // forward, up, radius
struct Track {
    static constexpr int N = 432; std::array<vec2, N + 1> at; f32 length = 0;                // points at even distances, x forward, y up
    Track() {
        std::vector<vec2> p; const vec2 i{IDLER.x, IDLER.y}, k{SPROCKET.x, SPROCKET.y}, w0{WHEEL_AT[0], WHEEL_UP}, w1{WHEEL_AT[5], WHEEL_UP}, top0{k.x, k.y + SPROCKET.z}, top1{i.x, i.y + IDLER.z}; vec2 a0, a1, b0, b1;
        auto tangent = [](vec2 c0, f32 r0, vec2 c1, f32 r1, vec2& a, vec2& b) { vec2 d = c1 - c0; const f32 l = bf::length(d); d = d * (1.f / l); const f32 c = (r0 - r1) / l; const vec2 w = d * c + vec2{-d.y, d.x} * std::sqrt(std::max(0.f, 1 - c * c)); a = c0 + w * r0; b = c1 + w * r1; };
        auto arc = [&](vec2 c, f32 r, vec2 from, vec2 to) { const f32 t0 = std::atan2(from.y - c.y, from.x - c.x); f32 t1 = std::atan2(to.y - c.y, to.x - c.x); if (t1 > t0) t1 -= TAU; for (int n = 0; n < 40; n++) { const f32 t = lerpf(t0, t1, (f32)n / 39.f); p.push_back({c.x + r * std::cos(t), c.y + r * std::sin(t)}); } };
        tangent(i, IDLER.z, w0, WHEEL_R, a0, a1); tangent(w1, WHEEL_R, k, SPROCKET.z, b0, b1); arc(i, IDLER.z, top1, a0); arc(w0, WHEEL_R, a1, {w0.x, w0.y - WHEEL_R}); arc(w1, WHEEL_R, {w1.x, w1.y - WHEEL_R}, b0); arc(k, SPROCKET.z, b1, top0);
        for (int n = 1; n < 59; n++) { const f32 u = (f32)n / 59.f, wave = std::sin(3 * PI * u); p.push_back({lerpf(k.x, i.x, u), lerpf(top0.y, top1.y, u) - .040f * wave * wave}); }
        p.push_back(p[0]); std::vector<f32> l(p.size(), 0.f); for (size_t n = 1; n < p.size(); n++) l[n] = l[n - 1] + bf::length(p[n] - p[n - 1]); length = l.back(); size_t j = 1;
        for (int n = 0; n <= N; n++) { const f32 want = length * (f32)n / (f32)N; while (j + 1 < p.size() && l[j] < want) j++; const f32 gap = l[j] - l[j - 1], u = gap > 1e-6f ? sat((want - l[j - 1]) / gap) : 0.f; at[(size_t)n] = p[j - 1] + (p[j] - p[j - 1]) * u; }
    }
    vec2 point(f32 s) const { f32 u = s / length; u = (u - std::floor(u)) * (f32)N; const int n = std::min((int)u, N - 1); return at[(size_t)n] + (at[(size_t)n + 1] - at[(size_t)n]) * (u - (f32)n); }
};
constexpr vec3 AXLES{0, .55f, 0};                           // the hull rocks around this, the running gear stays on the ground
void tank_fires(Tank& c, vec3 mouth, vec3 dir, const Sim& s, Scene& out) {      // the moment of the shot: a ball of fire, two jets out of the brake at the muzzle, smoke, and the water that jumps off the lot
    const vec3 side = normalize(cross(dir, vec3{0, 1, 0})), up{0, 1, 0}; const f32 floor = ground_below(s, mouth, 8.f);
    for (int i = 0; i < 14; i++) jet(mouth + dir * dice.range(.2f, 2.4f), dir * dice.range(9.f, 27.f), dice.range(1.1f, 2.4f)); for (f32 k : {-1.f, 1.f}) for (int i = 0; i < 6; i++) jet(mouth - dir * .2f, side * (k * dice.range(6.f, 16.f)) - dir * 1.5f, dice.range(.7f, 1.4f));
    for (int i = 0; i < 16; i++) puff(mouth + dir * dice.range(.3f, 3.6f), dir * dice.range(2.f, 12.f) + any_dir() * .9f + up * .5f, dice.range(2.4f, 5.0f), 3.8f, .22f, .22f); for (f32 k : {-1.f, 1.f}) for (int i = 0; i < 8; i++) puff(mouth, side * (k * dice.range(2.f, 9.f)) + any_dir() * .7f + up * .4f, dice.range(1.6f, 3.2f), 2.7f, .24f, .20f);
    sparks(mouth, dir, .35f, 34, 26.f, floor + .02f);
    if (mouth.y - floor < 4.f) for (int i = 0; i < 26; i++) { const f32 a = dice.f01() * TAU; const vec3 o{std::cos(a), 0, std::sin(a)}; add({.look = MIST, .pos = vec3{mouth.x, floor + .25f, mouth.z} + o * dice.range(.6f, 2.6f), .vel = o * dice.range(4.f, 11.f) + dir * 2.f + up * .5f, .col = {.40f, .42f, .46f, .17f}, .life = dice.range(.8f, 1.7f), .s0 = .8f, .s1 = dice.range(2.6f, 4.4f), .drag = 2.2f, .rise = .15f, .spin = dice.signed1() * .6f, .f0 = dice.range(3.f, 9.f), .f1 = 31}); }
    const vec3 ahead = dir_from_yaw_pitch(c.yaw, 0), right{-ahead.z, 0, ahead.x}; c.pitch.v += .36f * dot(dir, ahead); c.roll.v += .30f * dot(dir, right); c.sink.v -= .30f; c.shove.v -= .75f; c.wisp_t = 0; (void)out;
}
// How far the machine gun on the roof may look down (radians) before its barrel goes into the turret: measured on the meshes every 15 degrees, from straight back over the right side to the front and on over the left side.
f32 roof_free(f32 yaw) {
    static constexpr f32 DOWN[24] = {12, 13, 13, 7, 5, 6, 10, 11, 13, 14, 17, 19, 20, 23, 27, 25, 26, 28, 32, 31, 28, 23, 16, 9}; const f32 at = (wrap_pi(yaw) + PI) / TAU * 24.f; const int i = (int)std::floor(at);
    return -lerpf(DOWN[(i % 24 + 24) % 24], DOWN[((i + 1) % 24 + 24) % 24], at - (f32)i) * DEG;
}
void draw_tank(Tank& c, const Enemy& e, const Sim& s, const View& v, Scene& out, int rank) {
    static const Track track; const f32 dt = out.dt; const bool dead = e.state == EState::Dead, lost = e.state == EState::Dying; const u32 slot = 0x4000u | (u32)c.slot; auto key = [&](u32 part) { return scene_key(KeyKind::Enemy, slot, part); }; const vec3 ahead = dir_from_yaw_pitch(c.yaw, 0), right{-ahead.z, 0, ahead.x};
    if (e.state != c.state) {
        const bool first = c.state == EState::None; c.state = e.state; c.since = first ? e.state_t : 0.f; if (lost && !first) { burst(c.pos + vec3{0, 2.2f, 0}, {}, 1.6f); sparks(c.pos + vec3{0, 2.2f, 0}, {0, 1, 0}, .8f, 40, 14.f, c.pos.y + .02f); c.pitch.v += .25f; }
        if (dead) { lies(c, e, 0); if (!first) { blow_up(c.rest + vec3{0, 1.6f, 0}, c.floor); sparks(c.rest + vec3{0, 2.f, 0}, {0, 1, 0}, .5f, 50, 22.f, c.floor + .02f); } c.fire_t = c.smoke_t = 0; }
    } else c.since += dt;
    if (dead) lies(c, e, dt);
    c.health = damp(c.health, sat(e.hp / std::max(1.f, e.hp_max)), 6.f, dt); const MeshId hull = mesh_or("veh_tank_hull"), wreck = mesh_or("veh_tank_wreck"); if (!hull) return;
    if (dead) {
        const mat4 x = mat_trs(c.rest, quat_yaw(c.yaw)); if (c.hidden) {} else if (wreck) out.moving(wreck, x, key(1)); else { DrawItem& d = out.moving(hull, x, key(1)); d.tint = {.2f, .18f, .17f, 1}; d.emissive = 0; }
        vec3 a{0, 1.6f, 2.35f}, b{-.4f, 1.6f, -.35f}; quat q; if (wreck) { gfx_socket(wreck, "fire_a", a, q); gfx_socket(wreck, "fire_b", b, q); } a = mul_point(x, a); b = mul_point(x, b);
        const f32 k = lerpf(1.f, .55f, smooth01((c.since - 14.f) / 30.f)) * std::max(0.f, c.embers), far = dist(c.rest, v.eye), share = c.hidden ? 0.f : k * clampf(1.5f - far / 90.f, .45f, 1.f), dance = .80f + .20f * noise(out.time * 9., c.id) + .14f * noise(out.time * 23., c.id + 5);
        burning(c, dice.chance(.60f) ? a : b, lerpf(.8f, 1.2f, k), dt, share); const f32 up = lerpf(.35f, 1.f, smooth01(c.since / 4.f)); fire_light(out, a - vec3{0, .2f, 0}, 78.f * k * dance * up, 24.f); fire_light(out, b, 33.f * k * (1.6f - dance) * up, 13.f, 1.f); return;
    }

    // What lies under its tracks, felt at four points: over a curb it climbs, it does not hop. lift is the height of the ground between its tracks
    if ((c.floor_t -= dt) <= 0) {
        c.floor_t = .12f; f32 h[4]; for (int i = 0; i < 4; i++) { const vec3 p = c.pos + ahead * (i & 2 ? 2.1f : -2.1f) + right * (i & 1 ? TRACK_X : -TRACK_X); const RayHit r = ground(s).ray(p + vec3{0, .4f, 0}, {0, -1, 0}, .8f, 0); h[i] = r.hit ? r.pos.y : c.pos.y; }
        c.tilt_to = std::atan2((h[2] + h[3] - h[0] - h[1]) * .5f, 4.2f); c.bank_to = std::atan2((h[1] + h[3] - h[0] - h[2]) * .5f, 2.f * TRACK_X); const bool first = c.lift_to < -1e8f; c.lift_to = (h[0] + h[1] + h[2] + h[3]) * .25f; c.floor = c.pos.y; if (first) { c.lift = c.lift_to; c.tilt = c.tilt_to; c.bank = c.bank_to; }
    }
    c.tilt = damp(c.tilt, c.tilt_to, 5.f, dt); c.bank = damp(c.bank, c.bank_to, 5.f, dt); c.lift = damp(c.lift, c.lift_to, 5.f, dt);
    const f32 go = dot(c.vel, ahead), push = dot(c.acc, ahead); c.load = damp(c.load, lost ? 0.f : sat(std::fabs(push) * .30f + std::fabs(go) * .10f + std::fabs(c.turning) * .7f), 4.f, dt);
    c.pitch.to(clampf(push * .016f, -.055f, .055f), 5.2f, .22f, dt); c.roll.to(clampf(-c.turning * go * .012f, -.03f, .03f), 4.6f, .24f, dt); c.sink.to(0, 7.f, .3f, dt); c.shove.to(0, 6.5f, .5f, dt); for (Sway* w : {&c.pitch, &c.roll}) w->x = clampf(w->x, -.11f, .11f);
    for (int k = 0; k < 2; k++) { c.run[k] += (go + (k ? 1.f : -1.f) * c.turning * TRACK_X) * dt; if (std::fabs(c.run[k]) > track.length * 64.f) c.run[k] = std::fmod(c.run[k], track.length); }
    if (c.bang) { c.bang = false; c.fired = 0; } else c.fired += dt;
    const f32 shiver = lost ? 0.f : .0011f + .0012f * c.load; const mat4 base = mat_trs({c.pos.x, clampf(c.lift, c.pos.y - .4f, c.pos.y + .4f), c.pos.z}, quat_yaw_pitch_roll(c.yaw, c.tilt, c.bank)); const vec3 aim = dir_from_yaw_pitch(c.aim_yaw, c.aim_pitch), slip = rotate(conj(quat_yaw(c.yaw)), vec3{aim.x, 0, aim.z}) * c.shove.x;
    const mat4 x = base * mat_trs(AXLES + slip + vec3{0, c.sink.x + shiver * noise(out.time * 31., c.id), 0}, quat_yaw_pitch_roll(0, c.pitch.x + shiver * noise(out.time * 27., c.id + 3), c.roll.x + shiver * noise(out.time * 29., c.id + 5))) * mat_translate(-AXLES);
    auto at = [&](MeshId m, const mat4& t, const char* socket, vec3 def) { quat r; gfx_socket(m, socket, def, r); return mul_point(t, def); }; vec3 p; quat q; const f32 far = dist(c.pos, v.eye);
    out.moving(hull, x, key(1)).emissive = lost ? 0.f : 1.f;

    // Running gear: links, road wheels, idler and sprocket. They roll exactly as far as the ground passes under them.
    const MeshId link = mesh_or("veh_tank_track"), wheel = mesh_or("veh_tank_wheel"), cog = mesh_or("veh_tank_sprocket"), fan = mesh_or("veh_tank_fan");
    for (int k = 0; k < 2; k++) {
        const f32 sx = k ? TRACK_X : -TRACK_X, step = track.length / (f32)LINKS; const quat out_side = k ? quat{} : quat_yaw(PI);
        if (wheel) for (int i = 0; i < 6; i++) out.moving(wheel, base * mat_trs({sx, WHEEL_UP, -WHEEL_AT[i]}, quat_axis({1, 0, 0}, -std::fmod(c.run[k] / WHEEL_R, TAU) + .3f * (f32)i) * out_side), key(10 + (u32)(k * 8 + i)));
        if (wheel) out.moving(wheel, base * mat_trs({sx, IDLER.y, -IDLER.x}, quat_axis({1, 0, 0}, -std::fmod(c.run[k] / IDLER.z, TAU)) * out_side, {1, .84f, .84f}), key(16 + (u32)(k * 8))); if (cog) out.moving(cog, base * mat_trs({sx, SPROCKET.y, -SPROCKET.x}, quat_axis({1, 0, 0}, -std::fmod(c.run[k] / SPROCKET.z, TAU)) * out_side, {1, .84f, .84f}), key(17 + (u32)(k * 8)));
        if (link && far < 220.f) for (int i = 0; i < LINKS; i++) { const f32 a = (f32)i * step + c.run[k]; const vec2 f = track.point(a - step * .5f), g = track.point(a + step * .5f), m = (f + g) * .5f, d = g - f; out.moving(link, base * mat_trs({sx, m.y, -m.x}, quat_axis({1, 0, 0}, std::atan2(d.y, d.x))), key(40 + (u32)(k * LINKS + i))); }
    }
    // A link that comes around the end of the row takes over the key of the one before it, so nothing smears: `run` never wraps while you look.
    c.fan += dt * (lost ? 0.f : 13.f + 16.f * c.load); if (c.fan > TAU * 100.f) c.fan -= TAU * 100.f; if (fan) for (int k = 0; k < 2; k++) if (gfx_socket(hull, k ? "fan_r" : "fan_l", p, q)) out.moving(fan, x * mat_trs(p, quat_yaw(k ? c.fan : -c.fan)), key(30 + (u32)k));

    // Turret and gun: held on their target by the drive, whatever the hull does under them, as far as they can turn
    const MeshId turret = mesh_or("veh_tank_turret"), mantlet = mesh_or("veh_tank_mantlet"), gun = mesh_or("veh_tank_gun"), mg = mesh_or("veh_tank_mg"); p = {0, 1.53f, 0}; gfx_socket(hull, "turret", p, q); const vec3 local = rotate(conj(quat_from_mat(x)), aim); const f32 ty = yaw_from_dir(local), tp = clampf(pitch_from_dir(local), -.16f, .42f);
    const mat4 xt = x * mat_trs(p, quat_yaw(ty)); if (turret) out.moving(turret, xt, key(2)).emissive = lost ? 0.f : 1.f; p = {0, .395f, -.74f}; if (turret) gfx_socket(turret, "gun", p, q); const mat4 xg = xt * mat_trs(p, quat_axis({1, 0, 0}, tp)); if (mantlet) out.moving(mantlet, xg, key(3));
    const f32 slide = .42f * (c.fired < .05f ? c.fired / .05f : 1.f - smooth01((c.fired - .09f) / .95f)); const mat4 xb = xg * mat_translate({0, 0, slide}); { Shapes hit; hit.put(x, HULL); hit.put(xt, TURRET); hit.put(xb, BARREL); hit.show(e); } if (gun) out.moving(gun, xb, key(4)); const vec3 mouth = at(gun, xb, "muzzle", {0, 0, -4.24f}), bore = normalize(mul_dir(xg, {0, 0, -1}));
    if (c.fired == 0) { tank_fires(c, mouth, bore, s, out); shell_out(mouth, c.shell_to); }
    if (c.fired < .11f) { const f32 k = 1.f - c.fired / .11f; gun_flame(mouth, bore, 3.8f, c.id, .55f + 1.1f * k, v, out); const vec3 side = normalize(cross(bore, vec3{0, 1, 0})); for (f32 z : {-1.f, 1.f}) gun_flame(mouth - bore * .25f, side * z, 1.7f, c.id + 3, .8f * k, v, out); }
    if (c.fired < .35f) { const f32 k = std::exp(-c.fired / .07f); point_light(out, mouth + bore * 2.2f, {1.f, .66f, .36f}, 620.f * k, 44.f); }
    if (c.fired < 3.2f) for (c.wisp_t -= dt; c.wisp_t <= 0; c.wisp_t += .055f + .04f * c.fired) puff(mouth, bore * .8f + vec3{0, .35f, 0}, .75f, 1.7f, .46f, .26f * (1.f - c.fired / 3.4f));

    // The machine gun on the roof turns to whom it shoots at, and looks around when there is nobody
    c.last_shot += dt; c.mg_fire = std::max(0.f, c.mg_fire - dt); p = {-.36f, .965f, -.06f}; if (turret) gfx_socket(turret, "mg", p, q); const mat4 xr = xt * mat_translate(p); const vec3 idle = dir_from_yaw_pitch(c.aim_yaw + .7f * noise(out.time * .23, c.id + 17), -.04f), want = rotate(conj(quat_from_mat(xr)), c.last_shot < 1.6f ? c.mg_aim : idle);
    c.mg_yaw = wrap_pi(c.mg_yaw + wrap_pi(yaw_from_dir(want) - c.mg_yaw) * (1.f - std::exp(-(c.last_shot < 1.6f ? 18.f : 2.5f) * dt))); c.mg_pitch = std::max(roof_free(c.mg_yaw), damp(c.mg_pitch, std::min(pitch_from_dir(want), .7f), c.last_shot < 1.6f ? 18.f : 2.5f, dt)); const mat4 xm = xr * mat_trs({0, 0, c.mg_fire > 0 ? .02f : 0.f}, quat_yaw_pitch_roll(c.mg_yaw, c.mg_pitch, 0)); if (mg) out.moving(mg, xm, key(5));
    const vec3 lip = at(mg, xm, "muzzle", {0, .068f, -1.01f}); if (c.mg_shot) { c.mg_shot = false; c.mg_fire = .055f; tracer(lip, c.mg_to); } if (c.mg_fire > 0) gun_flame(lip, normalize(mul_dir(xm, {0, 0, -1})), .62f, c.id + 11, 1.f, v, out);

    // Lamps: two at the front, red ones at the back, and the big one beside the gun that looks where the gun looks
    if (const f32 lamp = lost ? 0.f : 1.f; lamp > 0) {
        for (int k = 0; k < 2; k++) { const vec3 w = at(hull, x, k ? "lamp_r" : "lamp_l", {k ? 1.22f : -1.22f, 1.42f, -2.5f}), d = normalize(ahead + vec3{0, -.13f, 0} + right * (k ? .05f : -.05f)); Light l; l.type = LightType::Spot; l.pos = w + d * .12f; l.dir = d; l.color = {1.f, .90f, .74f}; l.intensity = 420.f; l.radius = 34.f; l.cos_inner = std::cos(11.f * DEG); l.cos_outer = std::cos(26.f * DEG); l.source_radius = .10f; out.lights.push_back(l); const f32 face = std::max(0.f, dot(normalize(v.eye - w), d)); glow(out, w, .45f + .9f * std::pow(face, 12.f), {1.f, .90f, .72f}, .25f + 2.2f * std::pow(face, 6.f)); glow(out, at(hull, x, k ? "tail_r" : "tail_l", {k ? .86f : -.86f, 1.1f, 3.2f}), .30f, {1.f, .07f, .03f}, .9f); }
        const vec3 w = at(turret, xt, "searchlight", {.52f, .66f, -1.05f}), d = dir_from_yaw_pitch(c.aim_yaw + .015f * noise(out.time * .6, c.id + 41), std::min(c.aim_pitch, .25f) - .012f); Light l; l.type = LightType::Spot; l.flags = rank < 1 ? LIGHT_SHADOW | LIGHT_VOLUMETRIC : 0; l.pos = w + d * .25f; l.dir = d; l.color = {.88f, .94f, 1.f}; l.intensity = 2200.f; l.radius = 75.f; l.cos_inner = std::cos(4.2f * DEG); l.cos_outer = std::cos(8.5f * DEG); l.source_radius = .16f; out.lights.push_back(l);
        const vec3 to_eye = normalize(v.eye - w); const f32 face = std::max(0.f, dot(to_eye, d)), into = std::pow(face, 24.f); glow(out, w, .5f + .3f * into, {.88f, .95f, 1.f}, .5f + 2.2f * std::pow(face, 10.f)); if (into > .02f) glow(out, w - to_eye * 3.2f, 2.f + 3.6f * into, {.70f, .82f, 1.f}, .26f * into);      // the wide glare lies behind the turret: whoever looks into the lamp sees its outline, not a white cloud
        if (far < 90.f) {      // what its own lamps throw back at it: from the road onto its nose, from the rain onto turret and gun. A warm work lamp under each edge of the roof shows its sides
            point_light(out, c.pos + ahead * 4.9f + vec3{0, .45f, 0}, {.95f, .92f, .86f}, 11.f, 6.5f); point_light(out, mul_point(xt, {-.55f, 1.15f, -3.3f}), {.80f, .90f, 1.f}, 12.f, 5.2f);
            for (f32 k : {-1.f, 1.f}) { const vec3 u = mul_point(xt, {1.10f * k, .90f, .15f}); Light b; b.type = LightType::Spot; b.pos = u; b.dir = normalize(mul_dir(xt, {.42f * k, -.90f, -.10f})); b.color = {1.f, .74f, .46f}; b.intensity = 16.f; b.radius = 5.5f; b.cos_inner = std::cos(40.f * DEG); b.cos_outer = std::cos(76.f * DEG); b.source_radius = .06f; out.lights.push_back(b); glow(out, u, .15f, {1.f, .78f, .5f}, .9f * std::max(0.f, dot(normalize(v.eye - u), normalize(mul_dir(xt, {k, -.1f, 0}))))); }
            const vec3 g = at(hull, x, "grill", {0, 1.5f, 2.52f}); point_light(out, g + vec3{0, .75f, 0}, {1.f, .42f, .12f}, (3.5f + 3.f * c.load) * (.92f + .08f * std::sin(c.fan * 2.f)) * (1.f - .85f * sat((.55f - c.health) * 10.f)), 3.4f); }      // the glow of its engine: there it is weak. When smoke comes out of it, that shows the place, and it should be gray
    }

    // Exhaust, damage, spray from the tracks
    if (!lost) for (int k = 0; k < 2; k++) if ((c.puff_t[k] -= dt) <= 0) { c.puff_t[k] = dice.range(.7f, 1.3f) / lerpf(5.f, 22.f, c.load); const vec3 w = at(hull, x, k ? "exhaust_r" : "exhaust_l", {k ? 1.24f : -1.24f, 1.77f, 3.31f}); if (far < 90.f) puff(w, vec3{0, 1.6f + 2.2f * c.load, 0} - ahead * .5f + c.vel * .5f, lerpf(.8f, 1.7f, c.load), lerpf(1.2f, 2.0f, c.load), lerpf(.20f, .07f, c.load), lerpf(.20f, .50f, c.load)); }
    wounds(c, at(hull, x, "grill", {0, 1.5f, 2.52f}) + vec3{0, .2f, 0}, -ahead, -ahead * .7f + vec3{0, 1.6f, 0} + c.vel * .4f, c.vel * .6f + vec3{0, .4f, 0}, lost, v, out); if (lost) { const vec3 hatch = at(turret, xt, "hatch", {.30f, .93f, .30f}); const f32 k = smooth01(c.since / 1.2f); if (dice.chance(dt * 60.f)) flame(hatch, vec3{0, 5.f + 8.f * k, 0}, .5f + .7f * k); fire_light(out, hatch + vec3{0, .8f, 0}, 50.f * k * (.8f + .2f * noise(out.time * 17., c.id + 2)), 16.f); }
    if (const f32 fast = std::max(std::fabs(go), std::fabs(c.turning) * TRACK_X); fast > .5f && far < 70.f && (c.spray_t -= dt) <= 0) { c.spray_t = .05f; for (f32 k : {-1.f, 1.f}) add({.look = MIST, .pos = c.pos + right * (k * TRACK_X) + ahead * (go >= 0 ? -2.9f : 2.9f) + any_dir() * .2f + vec3{0, .25f, 0}, .vel = -ahead * (go * .35f) + any_dir() * .5f + vec3{0, .5f, 0}, .col = {.52f, .54f, .57f, .20f * sat(fast * .3f)}, .life = dice.range(.7f, 1.4f), .s0 = .35f, .s1 = dice.range(1.1f, 1.9f), .drag = 1.8f, .rise = -.2f, .spin = dice.signed1() * .6f, .f0 = dice.range(4.f, 10.f), .f1 = 31}); }
}

// ---- sentry guns ----
// Column on the ground, three legs that swing out and slide long, a fork that turns, the gun that nods in it, a barrel that slides back, a lamp in three colors: the same pieces and numbers as in art/vehicles/sentry_export.py.
constexpr f32 GUARD_OPEN = 38.f * DEG, GUARD_SHUT = 3.5f * DEG, GUARD_BOOT_S = 1.2f;
void draw_guard(Guard& c, const Enemy& e, const View& v, Scene& out) {
    const f32 dt = out.dt; const bool dead = e.state == EState::Dead, lost = e.state == EState::Dying; const u32 slot = 0x4000u | (u32)c.slot; auto key = [&](u32 part) { return scene_key(KeyKind::Enemy, slot, part); };
    if (e.state != c.state) { const bool first = c.state == EState::None; c.state = e.state; c.since = first ? e.state_t : 0.f; if (first && e.state != EState::Booting) c.open = 1; if (dead) { lies(c, e, 0); if (!first) sparks(c.rest + vec3{0, .5f, 0}, {0, 1, 0}, 1.f, 26, 11.f, c.floor + .02f); } } else c.since += dt; if (dead) lies(c, e, dt);
    const MeshId column = mesh_or("veh_sentry_legs"), leg = mesh_or("veh_sentry_leg"), foot = mesh_or("veh_sentry_foot"), yoke = mesh_or("veh_sentry_yoke"), head = mesh_or("veh_sentry_head"), barrel = mesh_or("veh_sentry_barrel"); if (!column || !head) return;
    c.open = e.state == EState::Booting ? std::max(c.open, sat((e.state_t + v.alpha * TICK) / GUARD_BOOT_S)) : approach(c.open, 1.f, dt * 2.5f); auto part = [&](f32 a, f32 b) { return smooth01((c.open - a) / (b - a)); };
    auto legs = [&](const mat4& root, f32 open, f32 slid, int count, vec4 tint) {
        out.moving(column, root, key(1)).tint = tint; for (int i = 0; i < count; i++) { char name[8] = "leg_0"; name[4] = (char)('0' + i); vec3 p{0, .47f, 0}; quat q; gfx_socket(column, name, p, q); const mat4 l = root * mat_trs(p, q * quat_axis({1, 0, 0}, open)); if (leg) out.moving(leg, l, key(2 + (u32)i)).tint = tint; if (foot) out.moving(foot, l * mat_translate({0, -slid, 0}), key(5 + (u32)i)).tint = tint; }
    };
    if (dead) {                                             // what is left: a bent stand and the burnt gun beside it
        if (c.hidden) return; const vec4 soot{.20f, .18f, .17f, 1}; const vec3 f = dir_from_yaw_pitch(c.yaw + 1.1f, 0); legs(mat_trs(c.rest + vec3{0, .03f, 0}, quat_axis({f.x, 0, f.z}, .55f) * quat_yaw(c.yaw)), GUARD_OPEN * .8f, .19f, 2, soot); DrawItem& d = out.moving(head, mat_trs(c.rest + f * .75f + vec3{0, .075f, 0}, quat_yaw_pitch_roll(c.yaw + 2.2f, 0, 1.45f)), key(9)); d.tint = soot; d.emissive = 0;
        const f32 k = 1.f - sat((c.since - 1.5f) / 5.f); if (k > 0) { if (dice.chance(dt * 26.f * k)) flame(c.rest + f * .75f + vec3{0, .12f, 0}, {}, .28f + .2f * k); fire_light(out, c.rest + f * .6f + vec3{0, .5f, 0}, 9.f * k * (.8f + .2f * noise(out.time * 15., c.id)), 6.f); } if (c.since < 14.f && dice.chance(dt * 7.f)) puff(c.rest + f * .5f + vec3{0, .25f, 0}, {0, .8f, 0}, .9f, 2.4f, .10f, .40f); return;
    }
    // Out of the hand: the legs swing open and slide long, the gun rises, the barrel comes out, it nods awake
    const f32 swing = part(0, .36f), open = lerpf(GUARD_SHUT, GUARD_OPEN, swing + .07f * std::sin(PI * sat((c.open - .30f) / .22f))), slid = lerpf(.095f, .270f, part(.20f, .56f)), drop = .112f * (1.f - part(.46f, .70f)), hang = 1.f - part(.60f, .92f);
    // It turns where the rules aim. While they give it nothing to do, it looks around by itself.
    c.last_shot += dt; c.kick += dt; const bool fires = e.state == EState::Fire && e.rounds > 0; if (std::fabs(wrap_pi(e.aim_yaw - c.seen_yaw)) > .002f || fires || c.open < 1) c.still = 0; else c.still += dt; c.seen_yaw = e.aim_yaw; c.search = approach(c.search, c.still > 1.2f && !lost ? 1.f : 0.f, dt * (c.still > 1.2f ? .8f : 5.f));
    if (fires && c.last_shot > .25f && c.kick > .1f) c.kick = 0;                          // rounds whose events never came still move the barrel
    const f32 rel = c.aim_yaw - c.yaw + c.search * .62f * std::sin((f32)out.time * .9f + (f32)c.id), droop = lost ? smooth01(c.since / .35f) : 0.f, nod = clampf(c.aim_pitch, -.92f, 1.13f) * (1 - hang) * (1 - droop) - .42f * hang - .38f * droop + c.search * .05f * noise(out.time * .7, c.id + 3) + .012f * std::exp(-c.kick * 30.f);
    const mat4 root = mat_trs(c.pos + vec3{0, (slid + .326f) * std::cos(open) - .470f, 0}, quat_yaw(c.yaw)); legs(root, open, slid, 3, {1, 1, 1, 1}); vec3 p{0, .75f, 0}; quat q; gfx_socket(column, "head", p, q); const mat4 fork = root * mat_trs(p - vec3{0, drop, 0}, quat_yaw(rel)), gun = fork * mat_from_quat(quat_axis({1, 0, 0}, nod));
    if (yoke) out.moving(yoke, fork, key(8)); const f32 back = .34f * (1.f - part(.62f, .86f)) + .045f * std::pow(1.f - sat(c.kick / .075f), 2.f); out.moving(head, gun, key(9)).emissive = lost ? .15f : c.open < .6f ? 0.f : 1.f; if (barrel) out.moving(barrel, gun * mat_translate({0, 0, back}), key(10));
    // The lamp tells from across the store how many rounds are left: green, amber below 200, red below 80, and a slow red blink when it is empty. Shot to pieces it blinks faster and faster, then it blows up.
    const int color = lost || e.rounds < 80 ? 2 : e.rounds < 200 ? 1 : 0; static const char* const LAMP[3] = {"veh_sentry_lamp_green", "veh_sentry_lamp_amber", "veh_sentry_lamp_red"}; static constexpr vec3 HUE[3] = {{.16f, 1.f, .30f}, {1.f, .43f, .04f}, {1.f, .06f, .04f}};
    const f32 beat = lost ? 4.f * c.since + 3.3f * c.since * c.since : 0.f, on = c.open < .75f ? 0.f : lost ? (beat - std::floor(beat) < .5f ? 1.6f : .06f) : color == 2 ? (std::fmod(out.time * (e.rounds ? 2.6 : .8), 1.0) < (e.rounds ? .55 : .3) ? 1.1f : .12f) : color == 1 ? .72f + .28f * std::sin((f32)out.time * 5.f) : .80f + .08f * std::sin((f32)out.time * 2.f);
    p = {0, .108f, .165f}; gfx_socket(head, "lamp", p, q); if (const MeshId m = mesh_or(LAMP[color])) out.moving(m, gun * mat_translate(p), key(11 + (u32)color)).emissive = on; const vec3 lamp = mul_point(gun, p + vec3{0, .02f, 0}); if (on > .1f) { static constexpr f32 SHINE[3] = {.34f, .60f, 1.1f}; glow(out, lamp, (lost ? .16f : .12f) + .08f * on, HUE[color], (lost ? .95f : .75f) * on); point_light(out, lamp + vec3{0, .14f, 0}, HUE[color], (lost ? 5.f : SHINE[color]) * on, lost ? 6.f : 2.3f); }      // green is only a point with a small pool of light. The less it has left, the more it paints around it
    p = {0, .104f, -.194f}; gfx_socket(head, "eye", p, q); if (c.open > .9f && !lost) { const vec3 eye = mul_point(gun, p), look = normalize(mul_dir(gun, {0, 0, -1})); glow(out, eye, .05f + .16f * std::pow(std::max(0.f, dot(normalize(v.eye - eye), look)), 12.f), {.10f, .95f, .80f}, .8f); }
    if (lost && dice.chance(dt * 16.f)) puff(mul_point(gun, {0, .02f, -.45f}), {0, .7f, 0}, .5f, 1.1f, .40f, .30f); else if (c.health < .35f && dice.chance(dt * 5.f)) { puff(mul_point(gun, {0, .06f, .05f}), {0, .6f, 0}, .5f, 1.3f, .14f, .35f); if (dice.chance(.2f)) sparks(mul_point(gun, {0, .05f, 0}), {0, 1, 0}, 1.f, 4, 4.f, c.pos.y + .01f); } c.health = damp(c.health, sat(e.hp / std::max(1.f, e.hp_max)), 6.f, dt);
}
}

void vehicles_reset() { crafts.clear(); tanks.clear(); guards.clear(); loose.clear(); bit_n = 0; for (Comet& c : comets) c.left = 0; for (Tracer& t : tracers) t.on = false; for (Shell& q : shells) q.left = 0; }
void vehicles_event(const SimEvent& e, const Sim&) {
    if (e.type == Ev::Explosion) { if (e.c == (u32)Boom::TankShell && finite(e.pos)) for (Shell& q : shells) if (q.left > 0 && dist(q.at + q.dir * q.left, e.pos) < 8.f) q.left = 0; return; }
    if (e.type == Ev::TankShot) {                           // it needs seconds to load, so a second one right behind the first is the same news again
        if (!finite(e.pos) || !(length2(e.dir) > .5f && length2(e.dir) < 4.f)) return; const vec3 to = e.pos + normalize(e.dir) * (e.f > 1.f ? std::min(e.f, 160.f) : 60.f); bool known = false;
        for (auto& c : tanks) if ((i32)c->id == e.a) { known = true; if (!c->bang && c->fired > .8f) { c->bang = true; c->shell_to = to; } } if (!known) shell_out(e.pos, to); return;
    }
    if (e.type != Ev::EnemyShot || e.a < 0 || !(length2(e.dir) > .5f && length2(e.dir) < 4.f) || !finite(e.pos)) return; const vec3 d = normalize(e.dir); const f32 far = e.f > 0 ? std::min(e.f, 130.f) : 60.f;
    for (auto& c : crafts) if (c->id == (u32)e.a) {
        const vec3 ahead = dir_from_yaw_pitch(c->yaw, 0); const f32 gap = std::min(c->last_shot, .15f); c->last_shot = 0; const int side = dot(e.pos - c->pos, vec3{-ahead.z, 0, ahead.x}) > 0;
        // Its round, and the one between it and the next event out of the other gun: as far apart as the last two events were, at most .06 s. The line ends where the rules say it lands.
        for (int k = 0; k < 2 && c->next_n < (int)c->next.size(); k++) c->next[(size_t)c->next_n++] = {e.pos + (k ? normalize(d + any_dir() * .010f) : d) * far, side ^ k, k ? clampf(gap * .5f, .03f, .06f) : 0.f};
    }
    for (auto& c : tanks) if (c->id == (u32)e.a) { c->last_shot = 0; c->mg_shot = true; c->mg_to = e.pos + d * far; c->mg_aim = d; }
    for (auto& c : guards) if (c->id == (u32)e.a) c->last_shot = c->kick = 0;
}
void vehicles_draw(const Sim& s, const View& v, Scene& out) {
    auto find = [&](auto& list, int i) -> Machine& {        // the one that belongs to this enemy, a new one if it has just come
        using M = typename std::remove_reference_t<decltype(list)>::value_type::element_type; const Enemy& e = s.enemies[i]; M* c = nullptr; for (auto& k : list) if (k->id == e.id) c = k.get();
        if (!c) { list.push_back(std::make_unique<M>()); c = list.back().get(); c->id = e.id; } c->slot = i; c->seen = true; if (e.state == EState::Dead) c->last = e; if (c->left) { c->left = c->hidden = false; c->alone = 0; c->embers = 1; } return *c;
    };
    auto each = [](auto f) { f(crafts); f(tanks); f(guards); }; each([](auto& l) { for (auto& c : l) c->seen = false; });
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; if (!e.active()) continue;
        if (e.type == EnemyType::AttackHeli) follow(find(crafts, i), e, s, v, out.dt, 34.f, 16.f); else if (e.type == EnemyType::Tank) follow(find(tanks, i), e, s, v, out.dt, 14.f, 12.f); else if (e.type == EnemyType::Sentry) follow(find(guards, i), e, s, v, out.dt, 6.f, 22.f);
    }
    for (auto& c : crafts) c->seen = c->seen || stays(*c, s, v, out.dt, 7.f); for (auto& c : tanks) c->seen = c->seen || stays(*c, s, v, out.dt, 4.5f); for (auto& c : guards) c->seen = c->seen || stays(*c, s, v, out.dt, .8f);
    each([](auto& l) { std::erase_if(l, [](auto& c) { return !c->seen; }); }); std::erase_if(loose, [](const Loose& l) { return std::none_of(crafts.begin(), crafts.end(), [&](auto& c) { return c->id == l.owner && !c->hidden; }); });
    auto rank = [&](auto& list, const Machine& c) { int n = 0; for (auto& o : list) n += o.get() != &c && !o->left && dist(o->pos, v.eye) < dist(c.pos, v.eye); return n; };        // how many of its kind are nearer: only the nearest get lamps with shadows
    auto who = [&](const Machine& c) -> const Enemy& { return c.left ? c.last : s.enemies[c.slot]; };
    for (auto& c : crafts) draw_craft(*c, who(*c), s, v, out, rank(crafts, *c)); for (auto& c : tanks) draw_tank(*c, who(*c), s, v, out, rank(tanks, *c)); for (auto& c : guards) draw_guard(*c, who(*c), v, out);
    bits_move(out.dt); comets_move(out.dt, out); shells_move(v, out, out.dt); loose_draw(out, out.dt); bits_draw(v, out); tracers_draw(v, out, out.dt);
}
} // namespace bf::world
