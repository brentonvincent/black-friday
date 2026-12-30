// Black Friday - effects: particles, muzzle flashes, tracers, casings, bullet hits, explosions, smoke, glass, water, dust in the light.
// Everything follows from the events and the state of Sim and never changes it. A guest gets events a little later, sometimes twice, sometimes not at all: no effect may wait for a second event.
// Units: meters, seconds. Colors are linear light; 1 = as bright as white paper under a store lamp, flashes and sparks are far above it. Lights are in the renderer's units (a high-bay lamp has about 85).
#include <array>
#include "client/fx_blow.h"
#include "client/fx_grate.h"
#include "client/characters_internal.h"
#include "client/fx_surface.h"
#include "client/fx_sway.h"
#include "game/rules.h"
#include "ui/ui.h"
namespace bf {
namespace {
// ---- pictures (data/fx_atlas.json, painted and simulated by art/fx) ----
enum Spr : u8 { S_SMOKE, S_DUST, S_HAZE, S_FIRE, S_MUZ_A, S_MUZ_B, S_MUZ_C, S_SPARK, S_GLOW, S_STREAK, S_BLOOD_PUFF, S_BLOOD_DROP, S_WATER_DROP, S_SPLASH, S_RIPPLE, S_RING, S_FEATHER, S_PAPER, S_WOOD, S_GLASS, S_ELECTRIC, S_SHELL_9, S_SHELL_R, S_SHELL_12,
    S_H_CONCRETE, S_H_METAL, S_H_WOOD, S_H_GLASS, S_H_CARD, S_H_PLASTIC, S_SPLAT_A, S_SPLAT_B, S_SCORCH, S_CRACK, S_TRACER, S_CHIP, S_STAR, S_TRICKLE, S_BURST, S_SPRAY, SPR_COUNT };
constexpr const char* SPR_NAME[SPR_COUNT] = {"smoke", "dust", "haze", "fire", "muzzle_a", "muzzle_b", "muzzle_c", "spark", "glow", "streak", "blood_puff", "blood_drop", "water_drop", "splash", "ripple", "ring", "feather", "paper_bit", "wood_bit", "glass_bit", "electric", "shell_9mm", "shell_rifle", "shell_12g",
    "bullet_concrete", "bullet_metal", "bullet_wood", "bullet_glass", "bullet_cardboard", "bullet_plastic", "blood_splat_a", "blood_splat_b", "scorch", "crack", "tracer", "chip", "star", "trickle", "burst", "spray"};
constexpr vec4 GLINT{34, 38, 40, 1};                         // a facet that throws the light of the lamps into the eye: so many times brighter than white paper in the same place
u16 spr[SPR_COUNT]; bool spr_known = false;
void know_sprites() { if (!spr_known) { spr_known = true; for (int i = 0; i < SPR_COUNT; i++) spr[i] = fx_sprite(SPR_NAME[i]); } }

// ---- how a kind of particle behaves over its life ----
enum Look : u8 { L_SMOKE, L_DUST, L_FIRE, L_BURST, L_SPARK, L_EMBER, L_GLOW, L_STAR, L_CHIP, L_WOOD, L_PAPER, L_GLASS, L_GLINT, L_FEATHER, L_BLOOD, L_BLOOD_DROP, L_WATER_DROP, L_SPLASH, L_RIPPLE, L_RING, L_TRICKLE, L_ELECTRIC, L_STREAK, L_FALL, L_SPRAY, L_THREAD, L_HAZE, L_TONGUE, LOOKS };
struct LookDef { Spr spr; u16 flags; f32 in, out, stretch; u8 grow; bool plays, cools; f32 heat; };       // in: share of its life until it is fully there; out: from this share on it fades; stretch > 0: drawn along its path, length = speed * stretch seconds; grow 0 even, 1 quick then slow, 2 very quick then slow; plays: runs through its pictures
constexpr u16 LIT = SPRITE_LIT | SPRITE_SOFT, ADD = SPRITE_ADDITIVE;
constexpr LookDef LOOK[LOOKS] = {
    {S_SMOKE, LIT, .06f, .45f, 0, 1, true, false, 0}, {S_DUST, LIT, .04f, .30f, 0, 2, true, false, 0}, {S_FIRE, LIT, .0f, .72f, 0, 2, true, false, 1}, {S_BURST, LIT | SPRITE_STRETCH, .0f, .35f, 0, 1, true, false, 0},
    {S_SPARK, ADD, 0, .55f, .020f, 0, false, true, 0}, {S_SPARK, ADD, 0, .70f, .012f, 0, false, true, 0}, {S_GLOW, ADD | SPRITE_SOFT, 0, 0, 0, 1, false, false, 1}, {S_STAR, ADD, 0, 0, 0, 1, false, false, 0},
    {S_CHIP, SPRITE_LIT, 0, .85f, 0, 0, false, false, 0}, {S_WOOD, SPRITE_LIT, 0, .85f, 0, 0, false, false, 0}, {S_PAPER, SPRITE_LIT, 0, .88f, 0, 0, false, false, 0}, {S_GLASS, SPRITE_LIT, 0, .85f, 0, 0, false, false, 0}, {S_STAR, ADD | SPRITE_LIT, .3f, .4f, 0, 0, false, false, 0}, {S_FEATHER, SPRITE_LIT, .02f, .85f, 0, 0, false, false, 0},
    {S_BLOOD_PUFF, LIT | SPRITE_STRETCH, 0, .55f, 0, 1, true, false, 0}, {S_BLOOD_DROP, SPRITE_LIT, 0, .8f, .012f, 0, false, false, 0}, {S_WATER_DROP, SPRITE_LIT, 0, .85f, .018f, 0, false, false, 0}, {S_SPLASH, SPRITE_LIT, 0, .9f, 0, 0, true, false, 0}, {S_RIPPLE, SPRITE_LIT | SPRITE_FLAT, .05f, .25f, 0, 1, false, false, 0}, {S_RING, ADD | SPRITE_FLAT, 0, 0, 0, 1, false, false, 0},
    {S_TRICKLE, LIT | SPRITE_STRETCH, 0, .6f, 0, 0, true, false, 0}, {S_ELECTRIC, ADD, 0, .3f, 0, 0, false, false, 0}, {S_STREAK, ADD, .25f, .5f, .05f, 0, false, false, 0}, {S_DUST, LIT, .10f, .55f, 0, 1, true, false, 0}, {S_SPRAY, SPRITE_LIT, 0, .75f, 0, 0, true, false, 0}, {S_STREAK, ADD | SPRITE_STRETCH, 0, .1f, 0, 0, false, false, 0}, {S_HAZE, LIT, .15f, .35f, 0, 1, false, false, 0}, {S_FIRE, LIT | SPRITE_STRETCH, 0, .60f, 0, 1, true, false, 1}};
static_assert(LOOK[L_SPARK].spr == S_SPARK && LOOK[L_FEATHER].spr == S_FEATHER && LOOK[L_TRICKLE].spr == S_TRICKLE && LOOK[L_HAZE].spr == S_HAZE && LOOK[L_TONGUE].spr == S_FIRE);       // the rows stand in the order of Look

// ---- the particles: one array per number, so that eight of them move at once ----
constexpr int MAX_P = 6000; enum Field { PX, PY, PZ, VX, VY, VZ, AGE, RATE, DRAG, GRAV, ROT, SPIN, FLOOR, BOUNCE, S0, S1, CR, CG, CB, CA, F0, F1, AX, AY, AZ, FIELDS };
struct P { Look look; vec3 pos, vel; f32 life = 1, s0 = .1f, s1 = .1f; vec4 col{1, 1, 1, 1}; f32 drag = 0, grav = 0, spin = 0, rot = 9, floor = -1e9f, bounce = 0, f0 = 0, f1 = 0, delay = 0; vec3 axis{0, 1, 0}; };     // rot 9 = any
struct Pool {
    int n = 0; alignas(32) f32 v[FIELDS][MAX_P + 8]; u8 look[MAX_P + 8];
    void drop(int i) { n--; for (auto& f : v) f[i] = f[n]; look[i] = look[n]; }
    void step(f32 dt) {
        for (int b = 0; b < n; b += 8) {
            f32 *px = v[PX] + b, *py = v[PY] + b, *pz = v[PZ] + b, *vx = v[VX] + b, *vy = v[VY] + b, *vz = v[VZ] + b, *age = v[AGE] + b, *rot = v[ROT] + b, *spin = v[SPIN] + b; const f32 *drag = v[DRAG] + b, *grav = v[GRAV] + b, *floor = v[FLOOR] + b, *bounce = v[BOUNCE] + b;
            for (int i = 0; i < 8; i++) {                   // a negative age is a particle that has not started yet
                age[i] += dt; const f32 g = age[i] <= 0 ? 0.f : age[i] < dt ? age[i] : dt, k = 1.f / (1.f + drag[i] * g); vx[i] *= k; vy[i] = (vy[i] - grav[i] * g) * k; vz[i] *= k; px[i] += vx[i] * g; py[i] += vy[i] * g; pz[i] += vz[i] * g; rot[i] += spin[i] * g;
                const bool low = py[i] < floor[i]; const f32 keep = low ? .35f + .6f * bounce[i] : 1.f; py[i] = low ? floor[i] : py[i]; vy[i] = low ? -vy[i] * bounce[i] : vy[i]; vx[i] *= keep; vz[i] *= keep; spin[i] *= keep;
            }
        }
        for (int i = 0; i < n;) if (v[AGE][i] * v[RATE][i] >= 1.f) drop(i); else i++;
    }
} pool;
Rng rng{5}; f32 density = 1; f32 clouds_shown = 1.1f; f64 clouds_at = 0;       // clouds_shown: how many of the big clouds are drawn, of 1 (fx_draw)
vec3 any_dir() { f32 z = rng.signed1(), a = rng.f01() * TAU, r = std::sqrt(std::max(0.f, 1 - z * z)); return {r * std::cos(a), z, r * std::sin(a)}; }
vec3 cone(vec3 d, f32 wide) { return normalize(d + any_dir() * wide); }
int many(f32 count) { return (int)(count * density + rng.f01()); }       // how many of something, by the quality setting
void emit(const P& p) {
    if (pool.n >= MAX_P) return;
    const int i = pool.n++; f32 (&v)[FIELDS][MAX_P + 8] = pool.v; v[PX][i] = p.pos.x; v[PY][i] = p.pos.y; v[PZ][i] = p.pos.z; v[VX][i] = p.vel.x; v[VY][i] = p.vel.y; v[VZ][i] = p.vel.z; v[AGE][i] = -p.delay; v[RATE][i] = 1.f / std::max(.01f, p.life); v[DRAG][i] = p.drag; v[GRAV][i] = p.grav;
    v[ROT][i] = p.rot == 9.f ? rng.f01() * TAU : p.rot; v[SPIN][i] = p.spin; v[FLOOR][i] = p.floor; v[BOUNCE][i] = p.bounce; v[S0][i] = p.s0; v[S1][i] = p.s1; v[CR][i] = p.col.x; v[CG][i] = p.col.y; v[CB][i] = p.col.z; v[CA][i] = p.col.w; v[F0][i] = p.f0; v[F1][i] = p.f1; v[AX][i] = p.axis.x; v[AY][i] = p.axis.y; v[AZ][i] = p.axis.z; pool.look[i] = p.look;
}

// ---- short lights, muzzle flashes, tracers, casings ----
struct Lamp { vec3 pos, color; f32 power = 0, radius = 0, age = 0, life = 0, ball = .1f; }; std::array<Lamp, 40> lamps; int lamp_next = 0;
void lamp(vec3 pos, vec3 color, f32 power, f32 radius, f32 life, f32 ball = .25f, f32 delay = 0) { lamps[(size_t)lamp_next] = {pos, color, power, radius, -delay, life, ball};       /* ball: closer than this it gets no brighter */ lamp_next = (lamp_next + 1) % (int)lamps.size(); }
// The Marksman means somebody: a red beam for 1.25 s, for the last .35 s it stands still while the light in his scope grows. It is the only warning before 48 damage.
struct Sight { int who = 0; vec3 from, to; f32 t = 0; }; std::array<Sight, 6> sights; int sight_n = 0;
enum : u8 { GLASS = 1, BLACK_POWDER = 2, BRAKE = 4, TWIN = 8, RAPID = 16 };      // what only some guns have: a scope that belongs to them, black powder, a brake on the muzzle that blows to both sides, two barrels, big loads four times a second (the one who fires it must see whom he hits)
struct GunFx { f32 star, jet, ball, power, smoke; u8 shell; bool late; u8 has = 0; f32 tracer = 340; };      // sizes in meters, brightness of the light, smoke 0..1, casing 0 none 1 pistol 2 rifle 3 shotgun, late: it flies when the bolt or pump is worked, speed of the tracer (m/s, as the eye wants it)
constexpr struct { std::string_view sound; GunFx fx; } GUNS[] = {       // found by the name of the sound set (defs.cpp), so the order of the guns does not matter and a new one has its fire as soon as it has an id
    {"pistol", {.17f, .16f, .11f, 5, .30f, 1, false}}, {"mpistol", {.16f, .15f, .10f, 4.5f, .22f, 1, false}}, {"revolver", {.21f, .20f, .13f, 9, .55f, 0, false}}, {"smg", {.18f, .18f, .11f, 5, .25f, 1, false}}, {"rifle", {.27f, .30f, .13f, 7, .32f, 2, false}}, {"hrifle", {.32f, .38f, .16f, 10, .45f, 2, false}},
    {"shotgun", {.42f, .50f, .26f, 14, 1.f, 3, true}}, {"lmg", {.31f, .38f, .16f, 9, .40f, 2, false}}, {"sniper", {.46f, .60f, .22f, 15, .80f, 2, true, GLASS, 520}}, {"blaster", {.26f, .20f, .22f, 7, .10f, 0, false}}, {"bazooka", {.60f, .95f, .40f, 20, 1.f, 0, false}}, {"launcher", {.38f, .52f, .25f, 12, .8f, 0, false}},
    {"double", {.52f, .62f, .32f, 17, 1.f, 0, false, TWIN}}, {"burst", {.17f, .16f, .11f, 5, .28f, 1, false}}, {"marksman", {.38f, .46f, .18f, 12, .55f, 2, false, GLASS, 430}}, {"autoshotgun", {.36f, .42f, .22f, 11, .7f, 3, false, RAPID}}, {"minigun", {.27f, .36f, .13f, 8, .16f, 2, false}},
    {"heavypistol", {.25f, .25f, .15f, 9, .50f, 1, false}}, {"carbine", {.24f, .26f, .12f, 6.5f, .28f, 2, false}}, {"lightmg", {.30f, .36f, .15f, 8.5f, .38f, 2, false}}, {"lever", {.32f, .32f, .26f, 11, 1.f, 2, true, BLACK_POWDER}}, {"heavysniper", {.56f, .72f, .30f, 20, 1.f, 2, true, GLASS | BRAKE, 560}}, {"quietpistol", {.05f, .05f, .04f, .7f, .34f, 1, false}},
    {"drumsmg", {.20f, .20f, .12f, 5.5f, .30f, 1, false}}, {"burstrifle", {.29f, .34f, .14f, 8, .30f, 2, false}}, {"hunting", {.38f, .50f, .19f, 13, .65f, 2, true, 0, 430}}, {"semisniper", {.44f, .56f, .22f, 15, .70f, 2, false, GLASS | BRAKE, 480}}, {"heavymg", {.44f, .54f, .23f, 14, .60f, 2, false}}, {"raygun", {.20f, 0, .10f, 9, 0, 0, false}}};
const GunFx& gun_fx(int id) {
    static const auto rows = [] { std::array<GunFx, (size_t)WeaponId::COUNT> r{}; for (size_t i = 0; i < r.size(); i++) for (const auto& q : GUNS) if (WEAPONS[i].sound && q.sound == WEAPONS[i].sound) r[i] = q.fx; return r; }();
    return rows[(size_t)std::clamp(id, 0, (int)WeaponId::COUNT - 1)];
}
struct Shot { bool foe = false, quiet = false; i16 who = -1; u8 gun = 0, pic = 0; f32 age = 9, turn = 0, size = 1, side = 0; vec3 pos, dir, rear; }; std::array<Shot, 32> shots; int shot_next = 0;
// rear: the way from the muzzle to the open back end of a launcher, 0 = the gun has none. side: so far right of the middle lies the barrel that fired (Two for One)
struct Trace { vec3 a, b; f32 age = 0, speed = 0, len = 0, width = 0; vec4 col; }; std::array<Trace, 160> traces; int trace_n = 0;
struct Ray { vec3 a, b, dir; int who = -1; f32 age = 9; bool hits = false; }; std::array<Ray, 24> rays; int ray_next = 0; constexpr f32 RAY_S = .19f;      // the beam of the laser gun: it stands for a moment, so that one held down is a line that never stops
struct Shell { ThrowBody body; quat rot; vec3 axis; f32 age = 0, rate = 0; u8 kind = 0; int bounces = 0; u32 key = 0; }; std::array<Shell, 56> shells; int shell_n = 0, shell_next = 0; u32 shell_key = 0;
struct Cloud { vec3 pos; f32 t = 0, life = 0, radius = 0; bool gas = false; }; std::array<Cloud, 12> clouds; int cloud_n = 0;                                                                                  // smoke that stands, copied from Sim::smokes
struct Pane { u32 spot = 0; int hits = 0; }; std::array<Pane, 48> panes; int pane_next = 0;                                                                                                                    // car windows that were hit
struct Wash { vec3 pos; f32 age = 0, life = 0, next = 0; }; std::array<Wash, 6> washes; int wash_n = 0;                                                                                                          // the wind of a helicopter on the floor
size_t told = 0; f32 told_t = 0;                             // how many panes the rules say are gone, and for how long we have known less
struct Leak { vec3 pos; f32 hx, hz, floor, next; }; std::vector<Leak> leaks; const MapData* leaks_of = nullptr;
struct Last { vec3 pos, dir; f32 t = 9; int hits = 0; }; std::array<Last, SIM_PLAYERS + 1> last;                                                                                                              // newest shot of every player (and of everybody else): an Impact does not say where the bullet came from
struct Seen { vec3 pos; u32 what = 0; f64 t = -9; }; std::array<Seen, 24> seen; int seen_next = 0; f64 now = 0; Blows blows; Met met;
bool twice(u32 what, vec3 pos, f64 within) { for (const Seen& q : seen) if (q.what == what && std::fabs(now - q.t) < within && length2(q.pos - pos) < .1f) return true; seen[(size_t)seen_next] = {pos, what, now}; seen_next = (seen_next + 1) % (int)seen.size(); return false; }
struct Dent { f32 x = 0, y = 0, size = 0, turn = 0, age = 0; Spr pic = S_H_METAL; u8 frame = 0; bool glass = false; }; struct Board { std::array<Dent, 14> dents; int n = 0, next = 0; f32 left = 0; f64 seen = -9; mat4 at; }; std::array<Board, SIM_PLAYERS> boards;                    // riot shields of the players: the marks on them, how much is left, where they were drawn last
f32 barrel[SIM_PLAYERS] = {}, since_shot[SIM_PLAYERS] = {}, wisp_t = 0, rain_t = 0, rush_t = 0, pipe_t = 0, litter_t = 0; u32 last_tick = 0; bool outside = false; f32 own_aim = 0, own_scope = 0, own_ads = 0; const CollisionWorld* world = nullptr; struct Fly { u16 id = 0; vec3 pos, tail; ProjKind kind = ProjKind::None; vec3 dir; TickTrack at; }; std::array<Fly, MAX_PROJECTILES> flies; u32 brass[SIM_PLAYERS] = {}; bool post_brass = false;

struct Drip { vec3 pos; f32 wait = -1, size = 0; }; std::array<Drip, 48> drips; int drip_next = 0;                        // blood on its way down through a grating: a spot appears where it lands
struct Bleed { vec3 spot[4]; f32 grate = 0, left = 0, next = 0; int n = 0; }; std::array<Bleed, 10> bleeds; int bleed_next = 0;      // somebody lies on a grating
struct Tread { u16 id = 0; vec3 at; f32 way = 0; }; std::array<Tread, MAX_ENEMIES + SIM_PLAYERS> treads;                 // who walks up there, and how far since dust last came down under him
f32 floor_below(const Sim& s, vec3 p, f32 far = 14.f) { RayHit h = s.world.ray(p + vec3{0, .03f, 0}, {0, -1, 0}, far, 0); return h.hit ? h.pos.y : p.y - far; }
// Where a piece of glass comes to rest: it slides off what is narrower than a hand (handrails, the cage of a ladder), and a small one falls through a grating.
f32 rests_on(const Sim& s, vec3 p, f32 size) {
    vec3 o = p + vec3{0, .03f, 0}; f32 far = 14.f;
    for (int i = 0; i < 8; i++) {
        const RayHit r = s.world.ray(o, {0, -1, 0}, far, 0); if (!r.hit) break; const Obb& b = s.world.box(r.index); const bool rail = !(r.flags & COL_BLOCKS_BULLETS) && std::min(b.half.x, b.half.z) < .09f;
        if (!rail && !(size < .06f && open_floor(r))) return r.pos.y;
        far -= r.t_exit + .002f; o.y -= r.t_exit + .002f;
    }
    return o.y - far;
}
f32 falls_to(const Sim& s, vec3 p) { return under_grate(s, p).floor; }       // small things: they fall through the gratings
bool wet_here(const Sim& s, vec3 p) { return s.rain > .08f && world_under_sky(s, p); }
// The own gun is drawn with a narrower view than the world. This is the place in the world that looks as if it were at the drawn place on the gun.
vec3 gun_to_world(f32 ads, const View& v, vec3 p) {
    vec3 q = rotate(conj(v.rot), p - v.eye); f32 fov = ui_env().gun_fov > 0 ? ui_env().gun_fov : lerpf(.93f, .72f, smooth01(ads)); f32 k = std::tan(v.fov_y * .5f) / std::tan(fov * .5f); return v.eye + rotate(v.rot, {q.x * k, q.y * k, q.z});
}
vec3 gun_to_world(const Sim& s, const View& v, vec3 p) { return gun_to_world(s.players[v.me].ads, v, p); }
bool mine(const View& v, bool foe, int who) { return !foe && who == v.me && !v.third_person; }
int enemy_index(const Sim& s, int id) { for (int i = 0; i < MAX_ENEMIES; i++) if (s.enemies[i].id == (u16)id && s.enemies[i].active()) return i; return -1; }
bool muzzle_of(const Sim& s, const View& v, bool foe, int who, vec3& pos, vec3& dir) {
    if (mine(v, foe, who)) { vec3 d; if (!viewmodel_muzzle(pos, d)) return false; dir = d; return true; }
    const int i = foe ? enemy_index(s, who) : who; return i >= 0 && i < (foe ? MAX_ENEMIES : SIM_PLAYERS) && characters_muzzle(foe, i, pos, dir);
}

// ---- building blocks ----
void dust_puff(vec3 p, vec3 vel, f32 s0, f32 s1, f32 life, vec3 col, f32 a, f32 delay = 0, f32 grav = .25f) { emit({.look = L_DUST, .pos = p, .vel = vel, .life = life, .s0 = s0, .s1 = s1, .col = {col.x, col.y, col.z, a}, .drag = 3.2f, .grav = grav, .spin = rng.signed1() * .35f, .f1 = 31, .delay = delay}); }
void smoke_puff(vec3 p, vec3 vel, f32 s0, f32 s1, f32 life, vec3 col, f32 a, f32 delay = 0, f32 rise = .5f) { emit({.look = L_SMOKE, .pos = p, .vel = vel, .life = life, .s0 = s0, .s1 = s1, .col = {col.x, col.y, col.z, a}, .drag = 1.6f, .grav = -rise, .spin = rng.signed1() * .22f, .f0 = 3, .f1 = 31, .delay = delay}); }
void sparks(vec3 p, vec3 dir, f32 wide, int n, f32 lo, f32 hi, f32 bright, f32 floor, f32 life = .45f, f32 size = .0095f) {
    for (int i = 0; i < n; i++) { f32 k = rng.f01(); k *= k; vec3 d = cone(dir, wide * (.3f + .9f * rng.f01())); emit({.look = L_SPARK, .pos = p, .vel = d * lerpf(lo, hi, k), .life = life * rng.range(.45f, 1.25f), .s0 = size * rng.range(.6f, 1.2f), .s1 = size * .35f, .col = {bright, bright * .74f, bright * .42f, 1}, .drag = 1.7f, .grav = 9.8f, .floor = floor, .bounce = .42f}); }
}
void bits(Look look, vec3 p, vec3 dir, f32 wide, int n, f32 lo, f32 hi, f32 small, f32 big, vec3 col, f32 floor, f32 life = 1.6f, f32 drag = .6f, f32 grav = 9.8f, f32 bounce = .28f) {
    for (int i = 0; i < n; i++) { f32 k = rng.f01(), sz = lerpf(small, big, k * k); f32 tone = rng.range(.75f, 1.1f); emit({.look = look, .pos = p, .vel = cone(dir, wide) * rng.range(lo, hi), .life = life * rng.range(.6f, 1.2f), .s0 = sz, .s1 = sz, .col = {col.x * tone, col.y * tone, col.z * tone, 1}, .drag = drag, .grav = grav, .spin = rng.signed1() * 16.f, .floor = floor + sz * .2f, .bounce = bounce, .f0 = (f32)rng.irange(0, 3)}); }
}
void glint(vec3 p, f32 size, f32 bright, f32 life) { emit({.look = L_STAR, .pos = p, .life = life, .s0 = size, .s1 = size * .6f, .col = {bright, bright * .86f, bright * .66f, 1}}); }
void decal(Spr k, vec3 pos, vec3 normal, f32 size, int looks, vec4 tint = {1, 1, 1, 1}, f32 rough = -1, f32 life = 70, f32 roll = 9, f32 deep = 0) {
    quat q = quat_from_to({0, 0, 1}, normal) * quat_axis({0, 0, 1}, roll == 9.f ? rng.f01() * TAU : roll); gfx_add_decal({.pos = pos, .rot = q, .size = {size, size, deep > 0 ? deep * 2 : std::max(.06f, size * .5f)}, .tex = spr[k], .tint = tint, .rough = rough, .life = life, .frame = (f32)rng.irange(0, looks - 1)});
}
// A mark that has a direction: `len` meters along the way `along`, `wide` across it
void long_mark(Spr k, vec3 pos, vec3 normal, vec3 along, f32 wide, f32 len, int looks, vec4 tint, f32 rough, f32 life, f32 deep) {
    const quat q = quat_from_to({0, 0, 1}, normal); const vec3 u = rotate(q, {0, 1, 0}), a = along - normal * dot(along, normal); if (length2(a) < 1e-4f) return;
    gfx_add_decal({.pos = pos, .rot = q * quat_axis({0, 0, 1}, std::atan2(dot(cross(u, a), normal), dot(u, a))), .size = {wide, len, deep * 2}, .tex = spr[k], .tint = tint, .rough = rough, .life = life, .frame = (f32)rng.irange(0, looks - 1)});
}
constexpr vec4 WET{2.6f, 2.7f, 2.8f, .85f};                 // drops and thin films of water show the lamps, not their own color
void drops(vec3 p, vec3 dir, f32 wide, int n, f32 lo, f32 hi, f32 floor, f32 size = .010f) {
    for (int i = 0; i < n; i++) emit({.look = L_WATER_DROP, .pos = p, .vel = cone(dir, wide) * rng.range(lo, hi), .life = rng.range(.3f, .6f) * (.7f + .1f * hi), .s0 = size * rng.range(.6f, 1.5f), .s1 = size * .5f, .col = WET, .drag = .6f, .grav = 9.8f, .floor = floor});
}
void spray(vec3 p, f32 high, f32 life, f32 bright, f32 a, f32 from = 0) { emit({.look = L_SPRAY, .pos = p + vec3{0, high * .485f, 0}, .life = life, .s0 = high, .s1 = high, .col = {bright, bright * 1.03f, bright * 1.06f, a}, .rot = 0, .f0 = from, .f1 = 9}); }
// Something small falls or steps into water: drops jump up, a ring runs out
void water_hit(vec3 p, f32 size, int n, f32 floor) {
    if (size > .24f) spray(p, size, .26f + .3f * size, 1.3f, .8f); else emit({.look = L_SPLASH, .pos = p + vec3{0, size * .6f, 0}, .life = .26f, .s0 = size * 2.f, .s1 = size * 2.f, .col = {1.5f, 1.55f, 1.6f, .85f}, .rot = 0, .f1 = 15});
    emit({.look = L_RIPPLE, .pos = p + vec3{0, .006f, 0}, .life = .55f, .s0 = size * .5f, .s1 = size * 2.6f, .col = {1, 1, 1, .5f}}); drops(p, {0, 1, 0}, .8f, n, 1.f, 2.9f, floor); }
// A bullet goes into a puddle or a wet road: a white jet as high as a knee that hangs for a moment and falls back
void water_jet(vec3 p, vec3 away, f32 k, f32 floor) {
    const f32 w = rng.range(.45f, .80f) * lerpf(.65f, 1.f, k); spray(p, w, rng.range(.40f, .50f), 1.25f, .78f); emit({.look = L_DUST, .pos = p + vec3{0, .08f, 0}, .vel = away * rng.range(.8f, 1.4f), .life = rng.range(.35f, .5f), .s0 = .08f, .s1 = .36f, .col = {.86f, .90f, .94f, .22f}, .drag = 4, .grav = 1.6f, .spin = rng.signed1(), .f0 = 3, .f1 = 28});
    emit({.look = L_RIPPLE, .pos = p + vec3{0, .006f, 0}, .life = .6f, .s0 = .12f, .s1 = .75f, .col = {1, 1, 1, .5f}}); drops(p, normalize(away + vec3{0, 1.6f, 0}), .45f, many(9 * k), 1.6f, 5.2f, floor, .011f);
}

void electric(vec3 p, f32 size, int arcs, f32 floor) { lamp(p, {.70f, .86f, 1.f}, 9 * size, 6, .10f); for (int i = 0; i < arcs; i++) emit({.look = L_ELECTRIC, .pos = p + any_dir() * (.15f * size), .life = rng.range(.03f, .07f), .s0 = rng.range(.12f, .42f) * size, .s1 = .25f * size, .col = {9, 11, 14, 1}, .f0 = (f32)rng.irange(0, 3), .delay = rng.f01() * .18f}); sparks(p, {0, .4f, 0}, 1.3f, many(14 * size), 1.5f, 6.5f, 20, floor, .6f); }

// ---- a bullet meets something ----
struct Stuff { vec3 dust; f32 puff, spark; Look bit; f32 bits, small, big; vec3 bit_col; Spr hole; f32 hole_size; u8 looks; vec4 tint; f32 deep; };       // deep: how far behind the place the mark may lie
constexpr Stuff STUFF[(int)Surface::COUNT] = {
    /* concrete  */ {{.74f, .71f, .66f}, 1.f, 2, L_CHIP, 8, .007f, .026f, {.60f, .57f, .53f}, S_H_CONCRETE, .17f, 4, {.95f, .94f, .92f, 1}, .06f},
    /* metal     */ {{.50f, .50f, .52f}, .30f, 15, L_CHIP, 0, .004f, .008f, {.3f, .3f, .3f}, S_H_METAL, .075f, 4, {1, 1, 1, 1}, .05f},
    /* wood      */ {{.66f, .54f, .40f}, .75f, 0, L_WOOD, 9, .016f, .075f, {1, 1, 1}, S_H_WOOD, .15f, 4, {1, 1, 1, 1}, .06f},
    /* glass     */ {{.86f, .92f, .92f}, .40f, 0, L_GLASS, 10, .008f, .030f, {1, 1, 1}, S_H_GLASS, .28f, 4, {1, 1, 1, .9f}, .05f},
    /* cloth     */ {{.70f, .68f, .65f}, .60f, 0, L_PAPER, 5, .006f, .020f, {.62f, .60f, .57f}, S_H_CARD, .055f, 2, {.42f, .40f, .38f, 1}, .08f},
    /* flesh     */ {{.30f, .05f, .04f}, .3f, 0, L_BLOOD_DROP, 3, .006f, .012f, {1, 1, 1}, S_SPLAT_A, .08f, 1, {1, 1, 1, .8f}, .06f},
    /* plastic   */ {{.74f, .74f, .74f}, .45f, 0, L_CHIP, 7, .006f, .022f, {.8f, .8f, .8f}, S_H_PLASTIC, .085f, 2, {1, 1, 1, 1}, .05f},
    /* cardboard */ {{.72f, .60f, .45f}, .80f, 0, L_PAPER, 8, .012f, .045f, {.66f, .52f, .36f}, S_H_CARD, .10f, 2, {1, 1, 1, 1}, .07f},
    /* water     */ {{.7f, .75f, .8f}, 0, 0, L_WATER_DROP, 0, .006f, .012f, {1, 1, 1}, S_H_CONCRETE, 0, 1, {1, 1, 1, 0}, .05f},
    /* dirt      */ {{.36f, .27f, .19f}, 1.2f, 0, L_CHIP, 9, .008f, .028f, {.26f, .19f, .13f}, S_H_CONCRETE, .16f, 4, {.34f, .25f, .17f, 1}, .07f},
    /* grate     */ {{.50f, .50f, .52f}, .20f, 15, L_CHIP, 0, .004f, .008f, {.3f, .3f, .3f}, S_H_METAL, 0, 4, {1, 1, 1, 0}, .05f}};
// A small cloud where the bullet went in: a fast dense one, a thin slow one that hangs for a second, and from the side the jet that shoots back out of the hole.
void hit_dust(const View& v, vec3 out, vec3 n, vec3 away, vec3 col, f32 a, f32 z) {
    if (std::fabs(dot(away, normalize(out - v.eye))) < .82f) { const f32 w = .62f * z; emit({.look = L_BURST, .pos = out + away * (w * .5f), .life = rng.range(.45f, .65f), .s0 = w, .s1 = w, .col = {col.x, col.y, col.z, .85f * std::min(1.f, a)}, .rot = 0, .f1 = 15, .axis = away}); }
    emit({.look = L_DUST, .pos = out + n * .05f, .vel = away * rng.range(1.f, 1.8f), .life = rng.range(.45f, .65f), .s0 = .13f * z, .s1 = .50f * z, .col = {col.x, col.y, col.z, std::min(1.f, .85f * a)}, .drag = 5, .grav = .3f, .spin = rng.signed1(), .f1 = 26});
    emit({.look = L_DUST, .pos = out + n * .09f, .vel = away * rng.range(.4f, .8f), .life = rng.range(1.1f, 1.7f), .s0 = .20f * z, .s1 = .85f * z, .col = {col.x, col.y, col.z, .32f * std::min(1.2f, a)}, .drag = 3, .grav = .16f, .spin = rng.signed1() * .4f, .f0 = 5, .f1 = 31, .delay = .02f});
}
void glass_bits(vec3 out, vec3 away, int n, f32 floor, f32 big = .030f) {
    bits(L_GLASS, out, away, .8f, n, .8f, 4.2f, .007f, big, {1, 1, 1}, floor, 1.6f, .4f); for (int i = n / 2; i > 0; i--) emit({.look = L_GLINT, .pos = out, .vel = cone(away, .8f) * rng.range(1.f, 3.4f), .life = rng.range(.2f, .5f), .s0 = .035f, .s1 = .02f, .col = GLINT, .drag = .5f, .grav = 9.8f, .delay = rng.f01() * .1f});
}
// The windows of a car: two shots leave holes with cracks, with the third the pane turns white all over and comes down in crumbs. The pane itself belongs to the car and stays in its frame.
void car_window(const View& v, const fx::Touch& t, vec3 away, f32 k, f32 floor) {
    Pane* p = nullptr; for (Pane& q : panes) if (q.hits && q.spot == t.spot) p = &q; if (!p) { p = &panes[(size_t)pane_next]; pane_next = (pane_next + 1) % (int)panes.size(); *p = {t.spot, 0}; }
    const vec3 out = t.pos + t.normal * .012f; p->hits++; hit_dust(v, out, t.normal, away, STUFF[(int)Surface::Glass].dust, .35f, .7f); glass_bits(out, away, many(8 * k), floor); if (p->hits < 7) decal(S_H_GLASS, t.pos, t.normal, rng.range(.24f, .34f), 4, {1, 1, 1, .95f}, .3f, 90, 9, .05f);
    if (p->hits != 3) return;
    vec3 side = cross(t.normal, {0, 1, 0}); side = length2(side) > .01f ? normalize(side) : vec3{1, 0, 0}; const vec3 up = cross(side, t.normal);
    decal(S_CRACK, t.pos, t.normal, 1.15f, 1, {3, 3.1f, 3.1f, 1}, .4f, 90, 9, .10f); decal(S_CRACK, t.pos + side * .12f, t.normal, .8f, 1, {3, 3.1f, 3.1f, 1}, .4f, 90, 9, .10f);
    for (int i = many(70); i > 0; i--) { const vec3 q = out + side * (rng.signed1() * .42f) + up * (rng.signed1() * .20f); const f32 sz = rng.range(.007f, .016f); emit({.look = i % 6 ? L_GLASS : L_GLINT, .pos = q, .vel = t.normal * rng.range(.2f, 1.2f) + any_dir() * .3f, .life = rng.range(.9f, 1.8f), .s0 = i % 6 ? sz : .03f, .s1 = i % 6 ? sz : .015f, .col = i % 6 ? vec4{1, 1, 1, 1} : GLINT, .drag = .2f, .grav = 9.8f, .spin = rng.signed1() * 9.f, .floor = floor + .004f, .bounce = .25f, .f0 = i % 6 ? (f32)rng.irange(0, 3) : 0.f, .delay = rng.f01() * .16f}); }
}
void bullet_hit(const Sim& s, const View& v, vec3 pos, vec3 n, Surface what, int who, f32 heavy = 1) {        // heavy: 1 = a rifle, 1.7 = a round of the helicopter
    if (what >= Surface::COUNT) what = Surface::Concrete;
    if (length2(n) < .5f) n = {0, 1, 0};
    Last& l = last[(size_t)(who >= 0 && who < SIM_PLAYERS ? who : SIM_PLAYERS)]; vec3 in = l.t < .25f && length2(l.dir) > .5f ? l.dir : normalize(pos - v.eye); if (dot(in, n) > -.05f) in = -n;
    fx::Touch t; const bool prop = what != Surface::Glass && fx::surface_find(pos, in, t); if (prop) { pos = t.pos; n = t.normal; if (what != Surface::Dirt) what = t.surface; }       // the thing itself instead of the box around it; a sack of soil spills soil, whatever it is sewn from
    const vec3 back = normalize(reflect(in, n)), out = pos + n * .012f, away = normalize(n + back * .45f); const f32 calm = 1.f / (1.f + .30f * (f32)std::min(l.hits++, 9)), far = clampf(1.35f - dist(pos, v.eye) / 38.f, .3f, 1.f), k = calm * far * heavy, z = lerpf(.75f, 1.f, calm) * heavy;
    const Stuff& m = STUFF[(int)what]; const f32 floor = falls_to(s, pos + n * .05f); const bool wet = wet_here(s, pos + n * .1f);
    if (t.part == fx::Part::Window) { car_window(v, t, away, k, floor); return; }
    if (who >= 0 && who < SIM_PLAYERS && wdef(s.players[who].held().id).beam() && what != Surface::Water) {      // light leaves no hole: a burnt spot that goes on glowing for a while, sparks and a thread of smoke
        decal(S_SCORCH, pos, n, .17f, 1, {1, 1, 1, .85f}, .8f, 40); sparks(out, away, .8f, many(8 * far), 2, 8, 16, floor, .30f, .010f); if (!twice(7000, pos, .22)) { emit({.look = L_GLOW, .pos = pos + n * .012f, .life = 1.5f, .s0 = .085f, .s1 = .030f, .col = {8.f, .85f, .20f, 1}}); smoke_puff(out, n * .3f + vec3{0, .5f, 0}, .04f, .30f, 1.1f, {.42f, .40f, .39f}, .20f); } return;
    }
    if (what == Surface::Water || (wet && n.y > .7f && !prop)) water_jet(pos, away, k, floor);
    else if (wet) drops(out, away, .9f, many(7 * k), 1.f, 3.4f, floor, .009f);
    if (t.part == fx::Part::Tire) {                         // rubber crumbs, and once per wheel the air hisses out
        bits(L_CHIP, out, away, .8f, many(5 * k), 1, 3.5f, .005f, .014f, {.035f, .035f, .037f}, floor); decal(S_H_PLASTIC, pos, n, .06f, 2, {.12f, .12f, .12f, 1}, .8f);
        if (!twice(5000 + t.spot, {}, 80)) for (int i = 0; i < 20; i++) { const f32 w = (f32)i * .085f, a = 1.f - (f32)i / 24.f; emit({.look = L_DUST, .pos = out, .vel = cone(n, .10f) * (3.4f * a), .life = rng.range(.35f, .55f), .s0 = .03f, .s1 = .42f * a + .07f, .col = {.80f, .81f, .83f, .50f * a}, .drag = 4, .grav = -.1f, .spin = rng.signed1(), .f0 = 3, .f1 = 28, .delay = w}); }
        return;
    }
    if (m.puff > 0) { const f32 a = m.puff * (wet ? .4f : 1.f) * lerpf(.5f, 1.f, calm); hit_dust(v, out, n, away, m.dust, a, z * (what == Surface::Metal ? .6f : 1.f)); if (what == Surface::Concrete && !wet && std::fabs(n.y) < .5f) dust_puff(out - vec3{0, .05f, 0}, n * .12f + vec3{0, -.5f, 0}, .08f, .34f, 1.2f, m.dust, .34f * k, .08f, 1.1f); }
    const bool light = what == Surface::Cardboard || what == Surface::Cloth;                                                    // light bits sail, heavy ones fly
    if (const int c = many(m.bits * k)) { if (m.bit == L_GLASS) glass_bits(out, away, c, floor); else bits(m.bit, out, away, .75f, c, 1.2f, light ? 3.2f : 4.8f, m.small, m.big, m.bit_col, floor, light ? 2.2f : 1.5f, light ? 2.6f : .5f, what == Surface::Cloth ? 2.6f : light ? 4.5f : 9.8f); }
    if (t.part == fx::Part::Paint) bits(L_CHIP, out, away, .8f, many(6 * k), 1, 4.f, .005f, .014f, t.paint, floor);
    if (t.part == fx::Part::Lamp) glass_bits(out, away, many(8 * k), floor);
    if (const int c = many(m.spark * k)) sparks(out, back, what == Surface::Metal ? .75f : .9f, c, 1.5f, what == Surface::Metal ? 12.f : 6.f, what == Surface::Metal ? 24.f : 14.f, floor, what == Surface::Metal ? .42f : .22f);
    if (what == Surface::Metal) { glint(out + n * .01f, rng.range(.16f, .28f), 14, .045f); lamp(out + n * .10f, {1, .72f, .42f}, 1.2f * k, 2.5f, .06f, .2f); }
    if (what == Surface::Cloth && rng.f01() < .35f) emit({.look = L_FEATHER, .pos = out, .vel = away * rng.range(.5f, 1.4f) + vec3{0, .5f, 0}, .life = rng.range(2.f, 3.4f), .s0 = .055f, .s1 = .055f, .drag = 2.8f, .grav = 1.5f, .spin = rng.signed1() * 2.5f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 1)});
    if (m.hole_size > 0) decal(m.hole, pos, n, m.hole_size * heavy * rng.range(.85f, 1.2f), m.looks, m.tint, what == Surface::Metal ? .35f : what == Surface::Glass ? .3f : .9f, 70, what == Surface::Wood ? rng.signed1() * .12f : 9.f, m.deep);
}

// ---- the open floors of the walkways ----
// A bullet clips a bar of the grating it goes through: sparks to the side it came from, a few go on with it, and the dust of years lets go around the place.
void bar_spark(const Sim& s, const View& v, const Barred& b, vec3 dir) {
    const f32 d = dist(b.pos, v.eye); if (d > 70.f) return;
    const f32 k = clampf(1.3f - d / 45.f, .4f, 1.f), low = falls_to(s, b.pos - vec3{0, .2f, 0}); const vec3 back = normalize(reflect(dir, b.normal) + b.normal * .35f);
    sparks(b.pos + b.normal * .02f, back, .62f, many(11 * k), 2.f, 10.f, 25, low, .42f); sparks(b.pos + dir * .05f, dir, .34f, many(5 * k), 3.f, 12.f, 22, low, .34f, .008f); glint(b.pos + b.normal * .02f, rng.range(.18f, .30f), 15, .05f); lamp(b.pos + b.normal * .12f, {1, .74f, .44f}, 1.5f * k, 3.f, .06f, .2f);
    if (d < 26.f) { dust_puff({b.pos.x, b.pos.y - .10f, b.pos.z}, {0, -.35f, 0}, .05f, .34f, .8f, {.50f, .48f, .45f}, .26f, .01f, .8f); bits(L_CHIP, b.pos - vec3{0, .05f, 0}, {0, -1, 0}, .6f, many(3 * k), .2f, 1.4f, .003f, .007f, {.34f, .34f, .35f}, low, 1.2f); }
}
// A thread of dust that runs out of a grating: thin, each one another length, gone before it is on the floor.
void runs_out(vec3 p, f32 floor, vec3 col, vec3 drift, f32 wait, f32 size, f32 thick = 1) {
    const f32 big = rng.f01(), len = std::min((p.y - floor) * .6f, lerpf(.22f, .95f, big * big) * size), w = lerpf(.022f, .070f, rng.f01() * big) * size; if (len < .05f) return;
    emit({.look = L_TRICKLE, .pos = p - vec3{0, len * .5f, 0}, .vel = drift + vec3{0, -rng.range(.45f, 1.1f), 0}, .life = rng.range(.45f, 1.1f), .s0 = w, .s1 = w * 1.9f, .col = {col.x, col.y, col.z, std::min(.85f, rng.range(.22f, .48f) * thick)}, .grav = .9f, .rot = 0, .f0 = rng.f01() * 2.5f, .f1 = 7, .delay = wait, .axis = {0, -len / w, 0}});
}
// Somebody runs over my head: what sticks to his boots and what lay on the bars comes down in short thin threads, and grains with it. heavy: 1 = a man
void tread_dust(const Sim& s, const View& v, vec3 feet, vec3 way, f32 heavy) {
    const Under u = under_grate(s, feet + vec3{0, .1f, 0}, 9.f); if (!u.open || std::fabs(u.grate - feet.y) > .35f || v.eye.y > u.grate) return;
    const f32 y = u.grate - .07f, high = y - u.floor; if (high < 1.2f) return;
    const vec3 side = cross(way, vec3{0, 1, 0}); const vec3 p = vec3{feet.x, y, feet.z} + side * (rng.signed1() * .16f); const vec3 bulb = fx::surface_lamp(p, 4.f); const f32 dim = bulb.x == p.x && bulb.z == p.z ? 1.f : lerpf(.45f, 1.f, sat(dist_xz(bulb, p) / 2.4f)); const vec3 dust = vec3{.50f, .47f, .43f} * dim;
    for (int i = many(5.f * heavy); i > 0; i--) runs_out(p + way * (rng.signed1() * .26f) + side * (rng.signed1() * .15f), u.floor, dust, way * .25f, rng.f01() * .16f, 1.f + .25f * heavy, 1.7f);
    dust_puff(p - vec3{0, .05f, 0}, way * .3f + vec3{0, -.55f, 0}, .10f, rng.range(.42f, .66f) * (.8f + .2f * heavy), rng.range(.9f, 1.5f), dust, .26f + .06f * heavy, .02f, .7f);
    for (int i = many(2.2f * heavy); i > 0; i--) { const f32 z = rng.range(.003f, .0075f); emit({.look = L_CHIP, .pos = p + way * (rng.signed1() * .15f) + side * (rng.signed1() * .10f), .vel = way * rng.range(0.f, .5f), .life = std::sqrt(high / 4.9f) + .5f, .s0 = z, .s1 = z, .col = {.42f * dim, .39f * dim, .35f * dim, 1}, .drag = .15f, .grav = 9.8f, .spin = rng.signed1() * 12.f, .floor = u.floor + .003f, .bounce = .25f, .f0 = (f32)rng.irange(0, 3), .delay = rng.f01() * .08f}); }
}
// A blast near a walkway: what has been lying on the bars and on the beams for years comes down over its whole width, and flakes of rust with it, the farther away the later.
void walkway_sheds(const Sim& s, const View& v, vec3 at, f32 r, vec3 only) {        // only: a claymore blows one way
    if (dist(at, v.eye) > 60.f) return;
    const bool up = at.y > 2.6f; const f32 reach = std::min(r * 1.05f, 7.5f); int left = many(26);
    for (int i = 0; i < (up ? 170 : 70) && left > 0; i++) {
        const f32 a = rng.f01() * TAU, w = reach * std::sqrt(rng.f01()); if (std::cos(a) * only.x + std::sin(a) * only.z < 0) continue;
        const vec3 q{at.x + std::cos(a) * w, up ? at.y + .3f : at.y + 4.4f, at.z + std::sin(a) * w}; const Under u = under_grate(s, q, 10.f); if (!u.open || u.grate - u.floor < 1.5f || u.grate < at.y - 1.5f) continue;
        const vec3 p{q.x, u.grate - .06f, q.z}; const f32 far = dist(p, at), k = sat(1.35f - far / reach), wait = far / 90.f + rng.f01() * rng.f01() * .9f; if (rng.f01() > k) continue; left--;
        for (int n = many(1.5f); n > 0; n--) runs_out(p + vec3{rng.signed1() * .2f, 0, rng.signed1() * .2f}, u.floor, {.48f, .45f, .41f}, {rng.signed1() * .15f, 0, rng.signed1() * .15f}, wait + rng.f01() * .12f, up ? 2.3f : 1.7f);
        if (left % 3 == 0) dust_puff(p - vec3{0, .08f, 0}, {0, -.5f, 0}, .10f, rng.range(.6f, 1.1f), rng.range(1.1f, 1.8f), {.48f, .45f, .41f}, .22f, wait, .6f);
        for (int n = many(1.4f); n > 0; n--) { const f32 z = rng.range(.004f, .011f); emit({.look = L_CHIP, .pos = p, .vel = {rng.signed1() * .9f, -rng.f01() * 1.5f, rng.signed1() * .9f}, .life = std::sqrt((p.y - u.floor) / 4.9f) + 1.2f, .s0 = z, .s1 = z, .col = {.40f, .25f, .15f, 1}, .drag = .2f, .grav = 9.8f, .spin = rng.signed1() * 14.f, .floor = u.floor + .004f, .bounce = .3f, .f0 = (f32)rng.irange(0, 3), .delay = wait}); }
    }
    if (up && length2(only) <= 0) for (int i = 0, n = many(16); i < 80 && n > 0; i++) {        // right under it the pressure throws the dust of years through the bars. It comes down as a veil and lights up in the fire above
        const f32 a = rng.f01() * TAU, w = 2.6f * std::sqrt(rng.f01()); const Under u = under_grate(s, {at.x + std::cos(a) * w, at.y + .3f, at.z + std::sin(a) * w}, 10.f); if (!u.open || u.grate - u.floor < 1.5f || u.grate < at.y - 1.5f) continue; n--;
        const vec3 p{at.x + std::cos(a) * w, u.grate - .10f, at.z + std::sin(a) * w}, col{.46f, .43f, .39f}, o = normalize(vec3{std::cos(a) * w * .22f, -1, std::sin(a) * w * .22f}); const f32 near = sat(1.25f - w / 2.6f);
        if (n % 2) { const f32 h = rng.range(.8f, 1.5f) * (.55f + .45f * near); emit({.look = L_BURST, .pos = p + o * (h * .62f), .vel = o * rng.range(3.f, 6.f), .life = rng.range(.34f, .60f), .s0 = h * .62f, .s1 = h * 1.25f, .col = {col.x, col.y, col.z, .62f * near + .12f}, .drag = 4.6f, .rot = 0, .f1 = 14, .delay = w * .02f, .axis = o * rng.range(1.4f, 2.1f)}); }        // jets first,
        dust_puff(p + o * .25f, o * rng.range(2.f, 5.5f), .55f, rng.range(1.3f, 2.2f), rng.range(1.6f, 2.8f), col, .26f, .05f + rng.f01() * .22f, .30f);          // what they carry stays in the air
    }
}
// One drop of blood falls through the bars; the spot it leaves comes when it is there.
void blood_falls(vec3 from, f32 floor, f32 size, f32 wait) {
    const f32 fall = std::sqrt(std::max(.02f, from.y - floor) / 4.9f), w = rng.range(.008f, .014f); emit({.look = L_BLOOD_DROP, .pos = from, .life = fall, .s0 = w, .s1 = w * .8f, .col = {1.2f, 1.1f, 1.1f, 1}, .grav = 9.8f, .f0 = (f32)rng.irange(0, 1), .delay = wait});
    for (int i = 0; i < 2; i++) emit({.look = L_BLOOD_DROP, .pos = {from.x, floor + .02f, from.z}, .vel = {rng.signed1() * .7f, rng.range(.6f, 1.2f), rng.signed1() * .7f}, .life = .2f, .s0 = .006f, .s1 = .004f, .col = {1.2f, 1.1f, 1.1f, 1}, .grav = 9.8f, .floor = floor, .delay = wait + fall});
    drips[(size_t)drip_next] = {{from.x, floor, from.z}, wait + fall, size}; drip_next = (drip_next + 1) % (int)drips.size();
}
void open_floors(const Sim& s, const View& v, f32 dt) {
    for (Drip& q : drips) if (q.wait >= 0 && (q.wait -= dt) < 0) { q.wait = -1; decal(S_SPLAT_A, q.pos, {0, 1, 0}, q.size, 1, {1, 1, 1, .9f}, .20f, 80); }
    for (Bleed& b : bleeds) if (b.left > 0) {               // he lies there: at first it runs, then it drips, always from the same three or four places
        b.left -= dt; if ((b.next -= dt) > 0) continue;
        const vec3 p = b.spot[rng.irange(0, 3)]; blood_falls({p.x + rng.signed1() * .012f, b.grate - .05f, p.z + rng.signed1() * .012f}, p.y, std::min(.30f, .10f + .018f * (f32)b.n++) * rng.range(.8f, 1.2f), 0); b.next = rng.range(.10f, .22f) + .055f * (f32)b.n;
    }
    for (int i = 0; i < MAX_ENEMIES + SIM_PLAYERS; i++) {
        Tread& t = treads[(size_t)i]; const bool foe = i < MAX_ENEMIES; const Enemy* e = foe ? &s.enemies[i] : nullptr; const Player* p = foe ? nullptr : &s.players[i - MAX_ENEMIES];
        if (foe ? !e->alive() || e->rope_y > .1f || e->type == EnemyType::Drone || e->type == EnemyType::Sentry || is_vehicle(e->type) : !p->active || !p->alive() || !p->body.grounded || (i - MAX_ENEMIES == v.me && !v.third_person)) { t.id = 0; continue; }
        const vec3 at = foe ? e->pos : p->body.pos; const u16 id = foe ? e->id : (u16)1; const vec3 step{at.x - t.at.x, 0, at.z - t.at.z}; const f32 moved = length(step); if (t.id != id || moved > 2.f) { t = {id, at, 0}; continue; }
        t.at = at; if (at.y < v.eye.y - .3f || at.y < 1.f || dt <= 0 || dist(at, v.eye) > 24.f) continue;
        const f32 heavy = !foe ? 1.f : e->type == EnemyType::Juggernaut ? 2.4f : e->type == EnemyType::Heavy ? 1.6f : e->type == EnemyType::Dog ? .5f : e->type == EnemyType::RoboDog ? .8f : 1.f, speed = moved / dt; if (speed > (heavy > 1.5f ? .5f : 2.1f)) t.way += moved; if (t.way < (heavy < .9f ? .8f : .55f)) continue;
        t.way = 0; tread_dust(s, v, at, normalize(step), heavy);
    }
}

// ---- glass that bursts out of its frame: the shards themselves on the floor are world_glass.cpp ----
// One piece on its way down. Big ones burst when they land.
void shard(const Sim& s, vec3 p, vec3 vel, f32 size, f32 floor, f32 wait) {
    const bool large = size > .085f; const f32 up = std::max(.05f, p.y - floor), fall = (vel.y + std::sqrt(vel.y * vel.y + 2.f * 9.8f * up)) / 9.8f;
    emit({.look = L_GLASS, .pos = p, .vel = vel, .life = large ? fall + .01f : fall + rng.range(.6f, 1.6f), .s0 = size, .s1 = size, .col = {1.3f, 1.35f, 1.4f, 1}, .drag = .03f, .grav = 9.8f, .spin = (rng.f01() < .5f ? -1.f : 1.f) * rng.range(large ? 2.f : 3.f, large ? 5.f : 10.f), .floor = floor + size * .1f, .bounce = .24f, .f0 = (f32)rng.irange(0, 3), .delay = wait});
    if (large) for (int k = 0; k < 6; k++) {
        const vec3 at{p.x + vel.x * fall * .96f, floor + .03f, p.z + vel.z * fall * .96f}, hop = cone({0, .8f, 0}, 1.1f) * rng.range(.8f, 3.4f); const f32 q = rng.range(.010f, .032f), under = floor > .3f ? std::min(floor, rests_on(s, at + vec3{hop.x, 0, hop.z} * (hop.y > 0 ? .23f * hop.y : -.035f * hop.y), q)) : floor;       // on a shelf or a roof some jump over the edge, and most of it falls through a grating
        emit({.look = k ? L_GLASS : L_GLINT, .pos = at, .vel = hop, .life = k ? rng.range(.9f, 1.7f) : .22f, .s0 = k ? q : .07f, .s1 = k ? q : .03f, .col = k ? vec4{1.2f, 1.2f, 1.25f, 1} : GLINT, .drag = .4f, .grav = 9.8f, .spin = rng.signed1() * 12.f, .floor = under + q * .2f, .bounce = .3f, .f0 = k ? (f32)rng.irange(0, 3) : 0.f, .delay = wait + fall});
    }
}
// The pane lets go where it was hit and a moment later everywhere. push: 1 for a bullet, more for a blast, along `away`
void pane_falls(const Sim& s, vec3 at, vec3 away, const aabb& box, bool cold, f32 push, f32 share) {
    const vec3 c = box.center(), h = (box.hi - box.lo) * .5f, n = h.x < h.z ? vec3{away.x < 0 ? -1.f : 1.f, 0, 0} : vec3{0, 0, away.z < 0 ? -1.f : 1.f}; const vec3 front = cold ? -n : n; const f32 floor = floor_below(s, c + front * (std::min(h.x, h.z) + .25f)), area = 4.f * std::max(h.x, h.z) * h.y; const int count = many(clampf(area * 44.f, 20, 190) * share);
    for (int i = 0; i < count; i++) {
        const vec3 p = c + vec3{h.x * rng.signed1(), h.y * rng.signed1(), h.z * rng.signed1()}; const f32 d = dist(p, at), side = rng.f01() < (cold ? .35f : push > 1 ? .92f : .72f) ? 1.f : -1.f, big = area > .8f && i % 9 == 0 ? rng.range(.09f, .20f) : rng.range(.010f, .055f);
        shard(s, p, n * (side * push * rng.range(.2f, 1.7f) / (1.f + d)) + any_dir() * .3f + vec3{0, -.1f, 0}, big, floor, d * (push > 1 ? .012f : .05f) + rng.f01() * rng.f01() * .22f);
    }
    for (int i = many((f32)count * .12f); i > 0; i--) emit({.look = L_GLINT, .pos = at + any_dir() * .1f, .vel = cone(n, .8f) * rng.range(1.f, 4.f), .life = rng.range(.2f, .5f), .s0 = .045f, .s1 = .025f, .col = GLINT, .drag = .3f, .grav = 9.8f, .delay = rng.f01() * .1f});
    dust_puff(at, n * .6f, .16f, .75f, .8f, {.8f, .86f, .88f}, .30f); for (int i = many(4.f * share); i > 0; i--) dust_puff({c.x + rng.signed1() * h.x, floor + .06f, c.z + rng.signed1() * h.z}, n * .3f + any_dir() * .3f, .15f, .6f, .9f, {.75f, .8f, .82f}, .16f, std::sqrt(std::max(0.f, 2.f * (c.y - floor) / 9.8f)));
    // the door of a fridge: cold air pours over the edge, sinks and creeps over the floor
    if (cold) for (int i = many(34); i > 0; i--) emit({.look = L_DUST, .pos = {c.x + h.x * rng.signed1() * .85f + front.x * .10f, box.lo.y + 2.f * h.y * rng.f01() * rng.f01(), c.z + h.z * rng.signed1() * .85f + front.z * .10f}, .vel = front * rng.range(.35f, .95f) + vec3{0, -.45f, 0}, .life = rng.range(1.8f, 3.2f), .s0 = .20f, .s1 = rng.range(.7f, 1.3f), .col = {.95f, 1.f, 1.05f, .58f}, .drag = 1.2f, .grav = 1.1f, .spin = rng.signed1() * .25f, .floor = floor + .12f, .f0 = 4, .f1 = 30, .delay = rng.f01() * 1.6f});
}

// ---- explosions ----
// One place under the roof lets go: a veil that sinks and gets thin, sometimes a thread of sand, some crumbs
void roof_lets_go(vec3 p, f32 floor, f32 wait, bool thread) {
    const f32 fall = std::sqrt(2.f * std::max(.1f, p.y - floor) / 6.f); const vec3 bulb = fx::surface_lamp(p, 4.f), dust = vec3{.36f, .34f, .31f} * (bulb.x == p.x && bulb.z == p.z ? 1.f : lerpf(.16f, 1.f, smooth01(sat(length(vec3{bulb.x - p.x, 0, bulb.z - p.z}) / 2.4f))));       // right beside a lamp it would flare up like a ball of cotton
    emit({.look = L_FALL, .pos = p, .vel = {0, -1.6f, 0}, .life = rng.range(2.2f, 3.6f), .s0 = .35f, .s1 = rng.range(1.4f, 2.6f), .col = {dust.x, dust.y, dust.z, .19f}, .drag = 1.0f, .grav = 3.2f, .spin = rng.signed1() * .2f, .floor = floor + .25f, .f0 = rng.range(12.f, 17.f), .f1 = 31, .delay = wait});
    if (thread) { const f32 len = std::min(rng.range(2.4f, 4.4f), .75f * (p.y - floor)), w = rng.range(.12f, .34f); emit({.look = L_TRICKLE, .pos = p - vec3{0, len * .5f - .05f, 0}, .vel = {0, -.08f, 0}, .life = rng.range(1.4f, 2.2f), .s0 = w, .s1 = w * 1.35f, .col = {dust.x * 1.2f, dust.y * 1.2f, dust.z * 1.2f, .58f}, .rot = 0, .f0 = rng.f01() * 1.5f, .f1 = 7, .delay = wait, .axis = {0, -len / w, 0}}); }
    for (int j = many(2.5f); j > 0; j--) emit({.look = L_CHIP, .pos = p + any_dir() * .2f, .life = fall + .8f, .s0 = rng.range(.008f, .022f), .s1 = .012f, .col = {.55f, .52f, .48f, 1}, .drag = .25f, .grav = 8, .spin = rng.signed1() * 9.f, .floor = floor + .004f, .bounce = .3f, .f0 = (f32)rng.irange(0, 3), .delay = wait + rng.f01() * .3f});
}
// Dust and crumbs trickle down from under the roof, `count` places inside a circle of `wide` meters. Nothing happens under the open sky.
void ceiling_falls(const Sim& s, vec3 c, f32 floor, f32 wide, f32 count) {
    if (RayHit h = s.world.ray(c + vec3{0, .3f, 0}, {0, 1, 0}, 11.f, 0); h.hit || !world_under_sky(s, c)) {
        const f32 top = h.hit ? std::min(h.pos.y - .08f, 8.4f) : 6.5f; if (top - floor > 2.f) for (int i = many(count); i > 0; i--) { const f32 a = rng.f01() * TAU, r = std::sqrt(rng.f01()) * wide; roof_lets_go({c.x + std::cos(a) * r, top, c.z + std::sin(a) * r}, floor, .12f + r * .035f + rng.f01() * .7f, i % 2 == 0); }
    }
}
// The whole building takes a big blow: lamps, signs and banners swing (fx_sway.cpp), and what has been lying on them for years comes down
void building_answers(const Sim& s, const View& v, vec3 at, f32 power) {
    std::array<vec3, 14> places; const int n = sway_push(at, power, v.eye, places); if (n <= 0 || power < .45f || twice(9999, {}, 1.2)) return;      // what falls down does not lie up there any more a moment later
    for (int i = 0; i < n; i++) {
        const vec3 p = places[(size_t)i]; const f32 floor = floor_below(s, p - vec3{0, .6f, 0}), wait = .06f + dist(p, at) / 150.f; if (p.y - floor <= 2.f) continue;
        const RayHit roof = s.world.ray(p + vec3{0, .15f, 0}, {0, 1, 0}, 5.f, 0); const f32 top = roof.hit ? std::min(roof.pos.y - .10f, 8.4f) : p.y + 1.4f;      // the veil comes off the lamp, the sand off the steel above and beside it
        for (int k = many(1.7f * power); k > 0; k--) { const bool sand = k % 2 == 1; const f32 a = rng.f01() * TAU, r = sand ? rng.range(1.3f, 3.2f) : rng.range(0.f, .8f); roof_lets_go({p.x + std::cos(a) * r, sand ? top : p.y - .12f, p.z + std::sin(a) * r}, floor, wait + rng.f01() * rng.f01() * 1.1f, sand); }
    }
}
// Pieces that fly far and draw a line behind them, of dust or of burning oil: the arms of a big blast. They are small and the lines are thin, so they cost next to nothing.
void arms(vec3 c, vec3 way, f32 wide, int n, f32 lo, f32 hi, f32 size, vec3 col, bool burns, f32 floor) {
    for (int i = 0; i < n; i++) {
        const vec3 go = cone(way, wide) * rng.range(lo, hi); const f32 z = size * rng.range(.7f, 1.25f); emit({.look = L_CHIP, .pos = c, .vel = go, .life = 2.4f, .s0 = z * .34f, .s1 = z * .34f, .col = burns ? vec4{.05f, .05f, .05f, 1} : vec4{col.x, col.y, col.z, 1}, .grav = 9.8f, .spin = rng.signed1() * 14.f, .floor = floor + .01f, .bounce = .3f, .f0 = (f32)rng.irange(0, 3)});
        vec3 was = c;
        for (int k = 1; k < 10; k++) {
            const f32 at = .030f * (f32)k * (1.f + .10f * (f32)k), thin = 1.f - (f32)k / 12.f; const vec3 p = c + go * at - vec3{0, 4.9f * at * at, 0}; if (p.y < floor + .04f) break; const vec3 drift = go * .10f + any_dir() * .25f, step = p - was, mid = was + step * .5f; const f32 len = length(step); was = p;
            if (burns) {                                    // one flame from here to there, so that the line hangs together; it goes out from behind, and thin smoke stays
                const f32 w = z * (.75f + .65f * thin); emit({.look = L_TONGUE, .pos = mid, .vel = drift * .35f + vec3{0, .35f, 0}, .life = rng.range(.26f, .40f) * (.55f + .45f * thin), .s0 = w, .s1 = w * .8f, .col = {.10f, .095f, .09f, .92f}, .drag = 3, .grav = -.8f, .rot = 0, .f0 = 4, .f1 = 44, .delay = at, .axis = step * (1.55f / w)});
                if (len > .12f) emit({.look = L_SMOKE, .pos = mid, .vel = drift, .life = rng.range(.8f, 1.5f), .s0 = z * .7f, .s1 = z * 2.4f, .col = {col.x, col.y, col.z, .34f * thin}, .drag = 2.4f, .grav = -.4f, .spin = rng.signed1() * .5f, .f0 = 3, .f1 = 31, .delay = at + .12f});
            } else emit({.look = L_DUST, .pos = p, .vel = drift, .life = rng.range(.6f, 1.05f), .s0 = z * .8f, .s1 = z * 2.7f * thin, .col = {col.x, col.y, col.z, .52f * thin}, .drag = 3, .grav = .35f, .spin = rng.signed1(), .f0 = 2, .f1 = 30, .delay = at});
        }
    }
}
void explosion(const Sim& s, const View& v, vec3 at, Boom kind, f32 radius) {
    const f32 d = dist(at, v.eye), far = clampf(1.4f - d / 70.f, .4f, 1.f); const f32 floor = floor_below(s, at + vec3{0, .2f, 0}); const bool on_floor = at.y - floor < 1.2f, wet = wet_here(s, at + vec3{0, .5f, 0}); vec3 c = on_floor ? vec3{at.x, std::max(at.y, floor + .25f), at.z} : at;
    if (kind == Boom::Dart || kind == Boom::Drone) {
        const bool dart = kind == Boom::Dart; const vec3 col = dart ? vec3{.35f, .95f, 1.f} : vec3{.75f, .88f, 1.f}; const f32 z = dart ? 1.f : .7f;
        lamp(c + vec3{0, .3f, 0}, col, 62 * z, 13, .30f, 1.4f); emit({.look = L_GLOW, .pos = c, .life = .13f, .s0 = .9f * z, .s1 = 1.3f * z, .col = {col.x * 16, col.y * 16, col.z * 16, 1}}); if (dart) emit({.look = L_RING, .pos = {c.x, floor + .04f, c.z}, .life = .30f, .s0 = .3f, .s1 = radius * 1.9f, .col = {col.x, col.y, col.z, .26f}});
        for (int i = many(8 * z); i > 0; i--) { vec3 q = c + any_dir() * rng.range(.2f, .9f); emit({.look = L_ELECTRIC, .pos = q, .life = rng.range(.06f, .13f), .s0 = rng.range(.5f, 1.2f), .s1 = .9f, .col = {col.x * 9, col.y * 9, col.z * 9, 1}, .f0 = (f32)rng.irange(0, 3), .delay = rng.f01() * .22f}); }
        for (int i = many(30 * z); i > 0; i--) emit({.look = L_SPARK, .pos = c, .vel = cone({0, .5f, 0}, 1.4f) * rng.range(2.f, 9.f), .life = rng.range(.25f, .7f), .s0 = .020f, .s1 = .008f, .col = {col.x * 18, col.y * 18, col.z * 18, 1}, .drag = 1.8f, .grav = 8, .floor = floor, .bounce = .45f});
        for (int i = 0; i < 4; i++) smoke_puff(c + any_dir() * .3f, any_dir() * .6f, .35f, 1.2f, rng.range(.7f, 1.2f), col * .35f + vec3{.25f, .25f, .25f}, .22f);
        if (on_floor) decal(S_SCORCH, {at.x, floor, at.z}, {0, 1, 0}, radius * .55f, 1, {1, 1, 1, .55f}, .8f, 60);
        camera_shake(clampf(.8f - d / (radius * 3.f + 4.f), 0, .8f) * z, .3f); return;
    }
    const f32 z = radius / 6.f, big = kind == Boom::Airstrike ? 2.3f : kind == Boom::Mortar ? 1.6f : kind == Boom::Bomber ? 1.35f : kind == Boom::Claymore ? .85f : 1.f;       // the size of what you see
    // 1. Light: blinding for a moment, then the fire keeps glowing
    lamp(c + vec3{0, .7f, 0}, {1, .80f, .55f}, 360 * big, 30, .11f, 2.5f); lamp(c + vec3{0, 1.0f, 0}, {1, .47f, .17f}, 112 * big, 24, .74f, 1.8f);
    emit({.look = L_GLOW, .pos = c + vec3{0, .3f, 0}, .life = .08f, .s0 = 1.3f * big, .s1 = 1.9f * big, .col = {10, 7.4f, 4.7f, 1}});               // small: the renderer makes the wide glow, the rim of a big soft picture would show in the dark
    // 2. The fireball: smoke that burns inside. Big slow lumps in the middle, small fast ones around them
    for (int i = 0; i < 4; i++) { vec3 o = i ? cone({0, .55f, 0}, 1.3f) * (.42f * big) : vec3{0, .15f, 0}; o.y = std::fabs(o.y); emit({.look = L_FIRE, .pos = c + o, .vel = o * 5.f + vec3{0, 1.4f, 0}, .life = rng.range(1.05f, 1.45f) * (i ? 1.f : 1.2f), .s0 = (i ? .55f : .9f) * big, .s1 = (i ? 2.1f : 3.0f) * big, .col = {.17f, .155f, .145f, .95f}, .drag = 3.6f, .grav = -1.1f, .spin = rng.signed1() * .5f, .f0 = 1, .f1 = 62}); }
    for (int i = many(5); i > 0; i--) { vec3 o = cone({0, .5f, 0}, 1.2f); o.y = std::fabs(o.y); emit({.look = L_FIRE, .pos = c + o * .3f, .vel = o * rng.range(4.f, 7.5f) * big, .life = rng.range(.35f, .6f), .s0 = .3f * big, .s1 = .95f * big, .col = {.15f, .14f, .13f, .85f}, .drag = 4.2f, .grav = -.6f, .spin = rng.signed1(), .f0 = 2, .f1 = 30}); }                // these go out while they still glow: burnt out they would stand as dark spots in front of the fire
    // 3. Dust that races over the floor, a pressure ring, and the smoke that is left: gray, rising, gone after four seconds
    const vec3 dust = wet ? vec3{.44f, .46f, .48f} : vec3{.34f, .315f, .29f};
    if (on_floor) {
        emit({.look = L_RING, .pos = {c.x, floor + .05f, c.z}, .life = .17f, .s0 = .6f, .s1 = radius * 2.0f, .col = {.9f, .8f, .7f, .13f}});
        for (int i = 0, m = many(13); i < m; i++) { f32 a = ((f32)i + rng.f01()) / (f32)m * TAU; vec3 o{std::cos(a), .10f, std::sin(a)}; dust_puff(vec3{c.x, floor + .22f, c.z} + o * .4f, o * rng.range(7.f, 12.f) * z, .4f, rng.range(1.3f, 2.1f) * z, rng.range(1.1f, 1.9f), dust, .42f, 0, .1f); }
        if (wet) drops(c, {0, 1, 0}, .9f, many(40), 3.f, 9.f, floor, .02f);
    }
    for (int i = many(9); i > 0; i--) smoke_puff(c + any_dir() * (.6f * big) + vec3{0, .5f + .25f * (f32)(i % 4), 0}, any_dir() * .7f + vec3{0, .7f, 0}, .9f * big, rng.range(2.4f, 3.7f) * big, rng.range(3.0f, 4.8f), {.235f, .225f, .215f}, .58f, rng.range(.08f, .40f), .26f);
    if (big > 1.3f) {                                      // bombs and shells: asphalt goes up in a fountain, then a column of smoke stands over the lot for some seconds
        for (int i = many(11); i > 0; i--) emit({.look = L_DUST, .pos = c + any_dir() * (.4f * big), .vel = cone({0, 1, 0}, .34f) * (rng.range(5.f, 11.f) * big), .life = rng.range(1.5f, 2.6f), .s0 = .5f * big, .s1 = rng.range(1.2f, 2.f) * big, .col = {.34f, .32f, .30f, .78f}, .drag = 2.2f, .grav = 4.5f, .spin = rng.signed1() * .4f, .floor = floor + .3f, .f0 = 1, .f1 = 29});
        for (int i = many(8); i > 0; i--) smoke_puff(c + vec3{rng.signed1() * .7f * big, (.4f + .42f * (f32)(i % 5)) * big, rng.signed1() * .7f * big}, {.35f, rng.range(1.2f, 2.6f), .15f}, 1.f * big, rng.range(2.3f, 3.4f) * big, rng.range(4.5f, 7.5f), {.24f, .235f, .23f}, .55f, rng.range(.15f, .7f), .45f);
        bits(L_CHIP, c, {0, 1, 0}, .7f, many(38 * far), 5, 15, .025f, .11f, {.13f, .13f, .135f}, floor, 3.4f, .15f, 9.8f, .3f);
    }
    // 4. Sparks, pieces, paper that sails down
    sparks(c, {0, .7f, 0}, 1.4f, many(52 * far), 4, 19, 26, floor, .75f, .018f); bits(L_CHIP, c, {0, 1, 0}, 1.1f, many(26 * far), 3, 11, .012f, .055f, {.30f, .28f, .26f}, floor, 2.4f, .35f, 9.8f, .35f);
    for (int i = many(9 * far); i > 0; i--) emit({.look = L_PAPER, .pos = c + any_dir() * .8f, .vel = cone({0, 1, 0}, .8f) * rng.range(3.f, 6.5f), .life = rng.range(3.f, 5.f), .s0 = rng.range(.03f, .08f), .s1 = .06f, .col = {.75f, .70f, .62f, 1}, .drag = 2.4f, .grav = 2.1f, .spin = rng.signed1() * 5.f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 3)});
    // 5. A moment later the ceiling answers: dust and crumbs trickle down
    ceiling_falls(s, c, floor, radius * .62f, 24 * far);
    if (on_floor) { decal(S_SCORCH, {at.x, floor, at.z}, {0, 1, 0}, radius * .62f * big, 1, {1, 1, 1, .92f}, .85f, 90); if (kind != Boom::Claymore) decal(S_CRACK, {at.x, floor, at.z}, {0, 1, 0}, 1.5f * big, 1, {1, 1, 1, .9f}, .9f, 90); }
    camera_shake(clampf(1.25f - d / (radius * 3.f + 4.f), 0, 1) * std::min(1.f, big), .55f);
}

// The claymore blows one way: a fan of fire, steel and dust in front of it, and hardly anything behind. Where the balls strike they leave marks: whoever looks at the wall afterwards sees the fan on it.
void claymore_blast(const Sim& s, const View& v, vec3 at, vec3 way, f32 radius) {
    way = normalize(vec3{way.x, 0, way.z}); const vec3 side{-way.z, 0, way.x}; const f32 d = dist(at, v.eye), far = clampf(1.4f - d / 60.f, .4f, 1.f), floor = floor_below(s, at + vec3{0, .2f, 0}), high = at.y - floor; const bool low = high < 1.3f, wet = wet_here(s, at + vec3{0, .5f, 0}); const vec3 c{at.x, std::max(at.y, floor + .16f), at.z};
    auto fan = [&](f32 share, f32 lo, f32 hi) { const f32 a = rng.signed1() * CLAY_WEDGE * share; return normalize(way * std::cos(a) + side * std::sin(a) + vec3{0, rng.range(lo, hi), 0}); };           // a way inside the wedge, rising between lo and hi
    // 1. Light: a white crack in front of the mine, then the fire for a moment
    lamp(c + way * .7f + vec3{0, .75f, 0}, {1, .82f, .58f}, 270, 28, .085f, 2.4f); lamp(c + way * 1.3f + vec3{0, .7f, 0}, {1, .47f, .17f}, 84, 19, .41f, 1.6f); emit({.look = L_GLOW, .pos = c + way * .30f, .life = .06f, .s0 = .9f, .s1 = 1.5f, .col = {10, 7.6f, 4.9f, 1}});
    // 2. Fire: a fan of tongues over the floor, gone in a quarter of a second, and one ball that stays a little longer
    for (int i = 0, m = std::max(5, many(8)); i < m; i++) { const f32 a = (((f32)i + .5f + rng.signed1() * .3f) / (f32)m * 2.f - 1.f) * CLAY_WEDGE * .88f, len = rng.range(1.1f, 1.7f) * (1.f - .3f * std::fabs(a) / CLAY_WEDGE), w = rng.range(.55f, .80f); const vec3 o = normalize(way * std::cos(a) + side * std::sin(a) + vec3{0, rng.range(.05f, .24f), 0});
        emit({.look = L_TONGUE, .pos = c + o * (len * .55f), .vel = o * rng.range(5.f, 8.f), .life = rng.range(.22f, .32f), .s0 = w * .7f, .s1 = w * 1.35f, .col = {.16f, .15f, .14f, .92f}, .drag = 4.5f, .grav = -.8f, .rot = 0, .f0 = 1, .f1 = 26, .axis = o * (len / w)}); }
    for (int i = 0; i < 3; i++) { const vec3 o = fan(.35f, .15f, .5f); emit({.look = L_FIRE, .pos = c + o * (.35f + .30f * (f32)i), .vel = o * (3.2f + 1.6f * (f32)i), .life = rng.range(.44f, .60f), .s0 = .55f, .s1 = rng.range(1.2f, 1.7f), .col = {.17f, .155f, .145f, .92f}, .drag = 4.f, .grav = -1.6f, .spin = rng.signed1() * .7f, .f0 = 1, .f1 = 50}); }
    // 3. The steel balls: bright lines from the mine to what they strike, and the marks there
    constexpr int RAYS = 22; for (int i = 0; i < RAYS; i++) {
        const f32 a = (((f32)i + .5f + rng.signed1() * .4f) / (f32)RAYS * 2.f - 1.f) * CLAY_WEDGE, rise = i % 3 == 0 ? rng.range(.10f, .22f) : i % 3 == 1 ? rng.range(.0f, .09f) : -.16f / rng.range(1.2f, 4.5f); const vec3 o = normalize(way * std::cos(a) + side * std::sin(a) + vec3{0, rise, 0}); const RayHit h = s.world.ray(c, o, radius, COL_BLOCKS_BULLETS); const vec3 end = h.hit ? h.pos : c + o * radius;
        if (trace_n < (int)traces.size()) traces[(size_t)trace_n++] = {c + o * .5f, end, rng.f01() * .006f, 170, 2.4f, .020f, {10.f, 7.2f, 4.0f, 1}};
        if (!h.hit || h.surface == Surface::Glass) continue;
        if (h.normal.y > .7f && dot(o, h.normal) > -.35f) { const f32 len = rng.range(.22f, .60f); long_mark(S_H_CONCRETE, h.pos + o * (len * .3f), h.normal, o, rng.range(.045f, .08f), len, 4, {.95f, .94f, .92f, 1}, .9f, 90, .06f); if (wet) drops(h.pos, normalize(o + vec3{0, .6f, 0}), .4f, many(3), 2.f, 6.f, floor, .010f); else dust_puff(h.pos + vec3{0, .05f, 0}, o * rng.range(3.f, 6.f) + vec3{0, .5f, 0}, .10f, .6f, rng.range(.6f, 1.f), {.62f, .59f, .55f}, .34f); sparks(h.pos + vec3{0, .01f, 0}, normalize(o + vec3{0, .25f, 0}), .25f, many(2), 5, 12, 20, floor, .22f); }        // it glances off the floor and leaves a groove
        else { last[SIM_PLAYERS] = {c, o, 0, 1}; bullet_hit(s, v, h.pos, h.normal, h.surface, -1, h.surface == Surface::Metal ? 1.f : 1.15f); }
    }
    // Most of the balls nobody sees fly: they leave a small hole and nothing else, and the wall tells afterwards which way the mine looked
    for (int i = 0; i < 56; i++) {
        const f32 a = rng.signed1() * CLAY_WEDGE * .96f, rise = i % 3 ? rng.range(-.01f, .20f) : -.16f / rng.range(1.5f, 6.5f); const vec3 o = normalize(way * std::cos(a) + side * std::sin(a) + vec3{0, rise, 0}); const RayHit h = s.world.ray(c, o, radius, COL_BLOCKS_BULLETS); if (!h.hit || h.surface == Surface::Glass) continue;
        vec3 p = h.pos, n = h.normal; Surface what = h.surface; fx::Touch t; if (fx::surface_find(p, o, t)) { if (t.part != fx::Part::Plain && t.part != fx::Part::Paint) continue; p = t.pos; n = t.normal; what = t.surface; if (dist(p, c) > radius + .3f) continue; }
        const Stuff& m = STUFF[(int)(what < Surface::COUNT ? what : Surface::Concrete)]; if (n.y > .7f && dot(o, n) > -.35f) long_mark(S_H_CONCRETE, p, n, o, rng.range(.02f, .035f), rng.range(.08f, .24f), 4, {.95f, .94f, .92f, 1}, .9f, 90, .05f); else if (m.hole_size > 0) decal(m.hole, p, n, m.hole_size * rng.range(.42f, .72f), m.looks, m.tint, what == Surface::Metal ? .35f : .9f, 80, what == Surface::Wood ? rng.signed1() * .12f : 9.f, m.deep);
    }
    sparks(c + way * .2f, normalize(way + vec3{0, .10f, 0}), .75f, many(46 * far), 10, 34, 27, floor, .34f, .014f);
    // 4. The dust of the floor races away inside the wedge: hard spikes first, then a wall of it that rolls out, thins and lets you see through after a second. Behind the mine only a kick
    const vec3 dust = wet ? vec3{.52f, .55f, .58f} : vec3{.56f, .525f, .48f};
    for (int i = many(8); i > 0; i--) { const vec3 o = fan(1.f, .04f, .26f); const f32 w = rng.range(1.f, 1.7f); emit({.look = L_BURST, .pos = c + o * (w * .8f), .vel = o * rng.range(7.f, 12.f), .life = rng.range(.26f, .42f), .s0 = w * .7f, .s1 = w * 1.6f, .col = {dust.x, dust.y, dust.z, .90f}, .drag = 5.f, .rot = 0, .f1 = 13, .axis = o * rng.range(1.3f, 1.9f)}); }
    for (int i = 0, m = many(low ? 13.f : 8.f); i < m; i++) { const f32 a = (((f32)i + rng.f01()) / (f32)m * 2.f - 1.f) * CLAY_WEDGE, k = rng.f01(); const vec3 o = way * std::cos(a) + side * std::sin(a); smoke_puff(vec3{c.x, c.y + .12f, c.z} + o * (.5f + .9f * k), o * rng.range(5.5f, 10.5f) + vec3{0, rng.range(.2f, .9f), 0}, .45f, rng.range(1.5f, 2.4f), rng.range(1.2f, 2.3f), dust, .62f, .01f + .05f * k, .22f); }
    if (low) {
        for (int i = many(16); i > 0; i--) { const f32 k = rng.f01(); const vec3 o = fan(1.f, .01f, .07f); dust_puff(vec3{c.x, floor + .20f, c.z} + o * (.4f + 2.2f * k), o * rng.range(8.f, 17.f), .32f, rng.range(1.f, 1.8f), rng.range(.8f, 1.6f), dust, .58f, k * .05f, .06f); }
        for (int i = many(3); i > 0; i--) dust_puff(vec3{c.x, floor + .12f, c.z} - way * .15f + side * (rng.signed1() * .2f), way * -rng.range(.7f, 1.5f) + side * (rng.signed1() * .6f), .12f, .5f, rng.range(.6f, .9f), dust, .30f);
        if (wet) drops(c + way * .4f, normalize(way + vec3{0, .5f, 0}), .7f, many(36), 4.f, 11.f, floor, .018f);
    }
    // 5. What lay in front of it: crumbs, splinters, paper
    bits(L_CHIP, c + way * .3f, normalize(way + vec3{0, .35f, 0}), .6f, many(24 * far), 4, 14, .008f, .040f, {.30f, .28f, .26f}, floor, 2.2f, .35f, 9.8f, .35f);
    for (int i = many(8 * far); i > 0; i--) emit({.look = L_PAPER, .pos = c + way * rng.range(.4f, 1.6f) + side * (rng.signed1() * .6f), .vel = fan(1.f, .2f, .9f) * rng.range(4.f, 9.f), .life = rng.range(2.4f, 4.2f), .s0 = rng.range(.03f, .08f), .s1 = .06f, .col = {.75f, .70f, .62f, 1}, .drag = 2.2f, .grav = 2.1f, .spin = rng.signed1() * 6.f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 3)});
    ceiling_falls(s, c + way * 2.6f, floor, 3.2f, 10 * far);
    // 6. Black on the floor, in front of where it stood
    if (low) { long_mark(S_SCORCH, vec3{at.x, floor, at.z} + way * 1.05f, {0, 1, 0}, way, 2.5f, 2.9f, 1, {1, 1, 1, .85f}, .85f, 90, .3f); long_mark(S_SCORCH, vec3{at.x, floor, at.z} + way * .30f, {0, 1, 0}, side, .8f, 1.1f, 1, {1, 1, 1, .9f}, .85f, 90, .3f); }
    const vec3 to = v.eye - c; const f32 before = length2(to) > .04f ? .72f + .28f * dot(normalize(vec3{to.x, 0, to.z}), way) : 1.f; camera_shake(clampf(1.25f * before - d / (radius * 2.2f + 4.f), 0, 1), .45f);
}

// The two rockets. What a player needs after the bang is to see who still stands: so the flash is short, the fire climbs and tears open at once, the smoke goes up under the roof, and low over the floor only thin dust stays for a moment.
// The big one clears an aisle. The small one is over before the next one arrives: more edge, less belly.
void rocket_blast(const Sim& s, const View& v, vec3 at, bool big, f32 radius) {
    const f32 d = dist(at, v.eye), far = clampf(1.4f - d / 75.f, .4f, 1.f), z = big ? 1.45f * radius / 6.5f : .78f * radius / 4.2f, floor = floor_below(s, at + vec3{0, .1f, 0}), high = at.y - floor; const bool wet = wet_here(s, at + vec3{0, .5f, 0}), low = high < 2.6f, roof = !world_under_sky(s, at + vec3{0, .2f, 0});
    // Most of them burst on a wall, a shelf or a car. The nearest hard thing gets the black mark, and the fire leans away from it.
    vec3 wall, out; f32 best = big ? .9f : .6f; bool hard = false; for (const vec3 q : {vec3{1, 0, 0}, vec3{-1, 0, 0}, vec3{0, 0, 1}, vec3{0, 0, -1}, vec3{0, 1, 0}}) if (const RayHit h = s.world.ray(at, q, best, COL_BLOCKS_BULLETS); h.hit && h.t > 0) { best = h.t; wall = h.pos; out = h.normal; hard = true; }
    const vec3 lean = out * .55f, c = {at.x, std::max(at.y, floor + .35f * z), at.z}; auto away = [&](f32 up) { vec3 o = any_dir() + lean; o.y = low ? std::fabs(o.y) + up : o.y + up; return normalize(o); };
    // 1. Light: a short crack of white, then the fire keeps the shelves glowing
    lamp(c + lean * z + vec3{0, .5f, 0}, {1, .82f, .58f}, big ? 520.f : 270.f, big ? 34.f : 25.f, big ? .10f : .065f, 2.6f); lamp(c + lean * z + vec3{0, .9f * z, 0}, {1, .47f, .17f}, big ? 165.f : 76.f, big ? 27.f : 17.f, big ? .67f : .35f, 1.8f);
    emit({.look = L_GLOW, .pos = c, .life = big ? .075f : .05f, .s0 = 1.3f * z, .s1 = 1.9f * z, .col = {10, 7.6f, 4.9f, 1}});
    // 2. Fire. It burns out within a second (the small one in half of that), and it goes up meanwhile
    for (int i = 0, m = big ? 6 : 3; i < m; i++) { const vec3 o = i ? away(.35f) : vec3{0, .25f, 0}; emit({.look = L_FIRE, .pos = c + o * (.38f * z), .vel = o * ((i ? 5.2f : 1.f) * z) + vec3{0, big ? 1.9f : 1.2f, 0}, .life = (i ? rng.range(.72f, 1.02f) : 1.08f) * (big ? 1.f : .56f), .s0 = (i ? .55f : .95f) * z, .s1 = (i ? rng.range(1.7f, 2.2f) : 2.7f) * z, .col = {.17f, .155f, .145f, .93f}, .drag = 3.4f, .grav = big ? -2.4f : -1.6f, .spin = rng.signed1() * .7f, .f0 = 1, .f1 = 60}); }
    for (int i = many(big ? 9.f : 6.f); i > 0; i--) { const vec3 o = away(.15f); emit({.look = L_FIRE, .pos = c + o * (.3f * z), .vel = o * rng.range(5.f, 10.f) * z, .life = rng.range(.26f, .48f) * (big ? 1.f : .7f), .s0 = .26f * z, .s1 = .85f * z, .col = {.15f, .14f, .13f, .85f}, .drag = 4.4f, .grav = -.6f, .spin = rng.signed1(), .f0 = 2, .f1 = 28}); }
    // 3. Spikes of torn smoke, thrown out in all directions: they draw the star that makes it look hard
    const vec3 dust = wet ? vec3{.44f, .46f, .48f} : vec3{.36f, .335f, .31f};
    for (int i = many(7); i > 0; i--) { const vec3 o = away(.05f); const f32 w = rng.range(.85f, 1.5f) * z; emit({.look = L_BURST, .pos = c + o * (w * .75f), .vel = o * rng.range(5.f, 9.f) * z, .life = rng.range(.26f, .42f), .s0 = w * .7f, .s1 = w * 1.3f, .col = {dust.x, dust.y, dust.z, .80f}, .drag = 5.5f, .rot = 0, .f1 = 13, .axis = o * rng.range(1.2f, 1.7f)}); }
    // 4. The pressure sweeps the floor
    if (low) {
        const f32 wait = high * .012f, k = 1.f - .22f * high; emit({.look = L_RING, .pos = {c.x, floor + .05f, c.z}, .life = big ? .19f : .12f, .s0 = .5f, .s1 = radius * 2.f, .col = {.9f, .8f, .7f, big ? .15f : .12f}, .delay = wait});
        for (int i = 0, m = many(big ? 17.f : 9.f); i < m; i++) { const f32 a = ((f32)i + rng.f01()) / (f32)m * TAU; const vec3 o{std::cos(a), .09f, std::sin(a)}; dust_puff(vec3{c.x, floor + .20f, c.z} + o * .5f, o * rng.range(7.f, 12.f) * z, .4f, rng.range(1.f, 1.6f) * z, rng.range(.8f, 1.35f) * (big ? 1.15f : .8f), dust, .40f * k, wait, .08f); }
        if (wet) drops(c, {0, 1, 0}, .9f, many(big ? 60.f : 26.f), 3.f, 10.f, floor, .02f);
    }
    // 5. Smoke that takes the way up. Under the roof it spreads out, far above everybody's head
    for (int i = many(big ? 8.f : 4.f); i > 0; i--) smoke_puff(c + away(.4f) * (.6f * z), away(.2f) * .8f + vec3{0, rng.range(1.3f, 2.8f), 0}, .8f * z, rng.range(1.6f, 2.5f) * z, rng.range(1.5f, 2.5f) * (big ? 1.f : .62f), {.235f, .225f, .215f}, big ? .52f : .42f, rng.range(.05f, .26f), 1.5f);
    if (big && roof) if (const RayHit h = s.world.ray(c + vec3{0, .3f, 0}, {0, 1, 0}, 9.f, 0); !h.hit || h.t > 2.8f) { const f32 top = h.hit ? h.pos.y - .7f : floor + 6.4f; for (int i = many(6); i > 0; i--) { const f32 a = rng.f01() * TAU; const vec3 o{std::cos(a), 0, std::sin(a)}; smoke_puff(vec3{c.x, top - rng.f01() * .8f, c.z} + o * rng.range(.3f, 1.6f), o * rng.range(.9f, 2.2f), 1.1f, rng.range(2.8f, 4.2f), rng.range(3.2f, 5.f), {.27f, .26f, .25f}, .24f, .45f + rng.f01() * .5f, .02f); } }
    // 6. Sparks, crumbs, the goods of the shelf
    const vec3 up = normalize(vec3{0, .75f, 0} + lean); sparks(c, up, 1.4f, many((big ? 82.f : 50.f) * far), big ? 5.f : 9.f, big ? 25.f : 32.f, 27, floor, big ? .85f : .42f, big ? .019f : .015f); bits(L_CHIP, c, up, 1.1f, many((big ? 36.f : 14.f) * far), 3, big ? 13.f : 10.f, .012f, big ? .07f : .04f, {.30f, .28f, .26f}, floor, 2.4f, .35f, 9.8f, .35f);
    if (big) for (int i = many(16 * far); i > 0; i--) emit({.look = L_EMBER, .pos = c + away(.3f) * (.5f * z), .vel = away(.5f) * rng.range(2.f, 8.f), .life = rng.range(.9f, 2.1f), .s0 = rng.range(.014f, .026f), .s1 = .007f, .col = {17, 9.5f, 4.2f, 1}, .drag = 1.6f, .grav = 3.2f, .floor = floor, .bounce = .3f});
    for (int i = many((big ? 16.f : 5.f) * far); i > 0; i--) emit({.look = L_PAPER, .pos = c + any_dir() * (.8f * z), .vel = away(.7f) * rng.range(3.f, big ? 9.f : 6.f), .life = rng.range(2.6f, 4.8f), .s0 = rng.range(.03f, .10f), .s1 = .07f, .col = {.75f, .70f, .62f, 1}, .drag = 2.2f, .grav = 2.1f, .spin = rng.signed1() * 6.f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 3)});
    // 7. The roof lets go: dust everywhere, and after the big one pieces of it
    ceiling_falls(s, c, floor, radius * (big ? .85f : .55f), (big ? 34.f : 9.f) * far);
    if (big && roof) for (int i = many(9 * far); i > 0; i--) { const f32 a = rng.f01() * TAU, r = std::sqrt(rng.f01()) * radius * .7f, sz = rng.range(.035f, .11f); emit({.look = L_CHIP, .pos = {c.x + std::cos(a) * r, floor + rng.range(5.f, 6.6f), c.z + std::sin(a) * r}, .vel = {rng.signed1() * .5f, -.6f, rng.signed1() * .5f}, .life = rng.range(2.4f, 3.4f), .s0 = sz, .s1 = sz, .col = {.62f, .60f, .56f, 1}, .drag = .25f, .grav = 8.5f, .spin = rng.signed1() * 7.f, .floor = floor + .01f, .bounce = .22f, .f0 = (f32)rng.irange(0, 3), .delay = .15f + r * .05f + rng.f01() * .6f}); }
    // 8. Marks, and the ground under your feet
    if (hard) { decal(S_SCORCH, wall, out, radius * (big ? .42f : .38f), 1, {1, 1, 1, .92f}, .85f, 90, 9, .5f); decal(S_CRACK, wall, out, big ? 1.7f : .9f, 1, {1, 1, 1, .85f}, .9f, 90, 9, .25f); }
    if (high < 1.6f) decal(S_SCORCH, {at.x, floor, at.z}, {0, 1, 0}, radius * (big ? .72f : .60f), 1, {1, 1, 1, .95f - .4f * high}, .85f, 90);
    if (big && high < .7f) decal(S_CRACK, {at.x, floor, at.z}, {0, 1, 0}, 2.1f, 1, {1, 1, 1, .9f}, .9f, 90);
    if (big) camera_shake(clampf(1.35f - d / (radius * 3.f + 5.f), 0, 1), .62f); else camera_shake(clampf(.95f - d / (radius * 2.6f + 3.f), 0, .85f), .28f);
}

// ---- the shell of a tank ----
// Little fire, much stone: a white crack, spikes of dust as long as a man, pieces of the wall that draw lines behind them, then a gray wave that runs along the aisles and is thin again after two seconds. Nobody stands blind in it for longer than that.
void tank_blast(const Sim& s, const View& v, vec3 at, f32 radius) {
    const f32 d = dist(at, v.eye), far = clampf(1.4f - d / 85.f, .45f, 1.f), z = radius / 6.f, floor = floor_below(s, at + vec3{0, .1f, 0}), high = at.y - floor; const bool wet = wet_here(s, at + vec3{0, .5f, 0}), low = high < 3.2f;
    vec3 wall, out; f32 best = 1.3f; bool hard = false; for (const vec3 q : {vec3{1, 0, 0}, vec3{-1, 0, 0}, vec3{0, 0, 1}, vec3{0, 0, -1}, vec3{0, 1, 0}}) if (const RayHit h = s.world.ray(at, q, best, COL_BLOCKS_BULLETS); h.hit && h.t > 0) { best = h.t; wall = h.pos; out = h.normal; hard = true; }
    const vec3 lean = out * .85f, c = vec3{at.x, std::max(at.y, floor + .3f), at.z} + out * .12f, stone = wet ? vec3{.42f, .44f, .46f} : vec3{.46f, .435f, .405f}; auto away = [&](f32 up) { vec3 o = any_dir() + lean; o.y = low ? std::fabs(o.y) + up : o.y + up; return normalize(o); };
    lamp(c + lean + vec3{0, .5f, 0}, {1, .88f, .70f}, 620, 42, .10f, 2.8f); lamp(c + lean + vec3{0, .9f, 0}, {1, .50f, .20f}, 175, 27, .43f, 1.8f); emit({.look = L_GLOW, .pos = c, .life = .065f, .s0 = 1.5f * z, .s1 = 2.1f * z, .col = {11, 8.8f, 6.2f, 1}});
    for (int i = 0; i < 6; i++) { const vec3 o = i ? away(.25f) : vec3{0, .3f, 0} + lean * .3f; emit({.look = L_FIRE, .pos = c + o * (.35f * z), .vel = o * ((i ? 7.f : 1.5f) * z), .life = rng.range(.42f, .66f), .s0 = (i ? .5f : .9f) * z, .s1 = (i ? rng.range(1.4f, 1.9f) : 2.5f) * z, .col = {.21f, .195f, .18f, .92f}, .drag = 4.4f, .grav = -1.2f, .spin = rng.signed1() * .8f, .f0 = 2, .f1 = 52}); }
    for (int i = many(14); i > 0; i--) { const vec3 o = away(.05f); const f32 w = rng.range(1.3f, 2.7f) * z; emit({.look = L_BURST, .pos = c + o * (w * .75f), .vel = o * rng.range(7.f, 12.f) * z, .life = rng.range(.34f, .60f), .s0 = w * .7f, .s1 = w * 1.35f, .col = {stone.x, stone.y, stone.z, .88f}, .drag = 5.2f, .rot = 0, .f1 = 13, .axis = o * rng.range(1.2f, 1.8f)}); }
    const vec3 up = normalize(vec3{0, .75f, 0} + lean); arms(c, up, 1.05f, many(7 * far), 6, 14, .28f * z, stone, false, floor);
    bits(L_CHIP, c, up, 1.15f, many(58 * far), 3, 15, .014f, .125f, {.50f, .48f, .45f}, floor, 3.f, .25f, 9.8f, .28f); sparks(c, up, 1.3f, many(56 * far), 5, 27, 27, floor, .55f, .016f);
    if (low) {
        const f32 k = 1.f - .18f * high; emit({.look = L_RING, .pos = {c.x, floor + .05f, c.z}, .life = .18f, .s0 = .6f, .s1 = radius * 2.3f, .col = {.9f, .84f, .78f, .15f}, .delay = high * .012f});
        for (int i = 0, m = many(9); i < m; i++) { const f32 a = ((f32)i + rng.f01()) / (f32)m * TAU, w = rng.range(1.5f, 2.6f) * z; const vec3 o{std::cos(a), .05f, std::sin(a)}; emit({.look = L_BURST, .pos = vec3{c.x, floor + .16f, c.z} + o * (w * .8f), .vel = o * rng.range(7.f, 12.f) * z + lean * 2.f, .life = rng.range(.30f, .46f), .s0 = w * .6f, .s1 = w, .col = {stone.x, stone.y, stone.z, .62f * k}, .drag = 5.f, .rot = 0, .f1 = 14, .delay = high * .012f, .axis = o * rng.range(1.6f, 2.3f)}); }      // flat jets first ...
        for (int i = 0, m = many(24); i < m; i++) { const f32 a = ((f32)i + rng.f01()) / (f32)m * TAU, fast = .22f + .78f * std::sqrt(rng.f01()); const vec3 o{std::cos(a), .10f, std::sin(a)}; dust_puff(vec3{c.x, floor + .24f, c.z} + o * (.5f + .9f * fast), o * (15.f * fast * z) + lean * 2.f, .85f, rng.range(1.9f, 3.2f) * z, rng.range(1.4f, 2.6f), stone, .40f * k, high * .012f + rng.range(0, .05f), .10f); }      // ... then the dust they leave: a carpet over the whole place, not a ring of balls
        for (int i = many(9); i > 0; i--) emit({.look = L_DUST, .pos = c + any_dir() * (.4f * z), .vel = (cone({0, 1, 0}, .55f) + lean * .8f) * (rng.range(4.f, 9.5f) * z), .life = rng.range(1.5f, 2.7f), .s0 = .6f * z, .s1 = rng.range(1.9f, 3.0f) * z, .col = {stone.x, stone.y, stone.z, .78f}, .drag = 2.5f, .grav = 3.2f, .spin = rng.signed1() * .4f, .floor = floor + .3f, .f0 = 1, .f1 = 30});      // what the shell tore out of the floor goes up and comes down again
        if (wet) drops(c, {0, 1, 0}, .9f, many(60), 3.f, 11.f, floor, .02f);
    }
    for (int i = many(10); i > 0; i--) smoke_puff(c + away(.3f) * (.8f * z), away(.2f) * rng.range(.9f, 2.2f) + vec3{0, .5f, 0}, 1.0f * z, rng.range(2.6f, 4.0f) * z, rng.range(2.2f, 3.9f), stone * rng.range(.58f, .84f), .54f, rng.range(.04f, .30f), .30f);
    for (int i = many(13 * far); i > 0; i--) emit({.look = L_PAPER, .pos = c + any_dir() * (.8f * z), .vel = away(.7f) * rng.range(3.f, 9.f), .life = rng.range(2.6f, 4.8f), .s0 = rng.range(.03f, .10f), .s1 = .07f, .col = {.75f, .70f, .62f, 1}, .drag = 2.2f, .grav = 2.1f, .spin = rng.signed1() * 6.f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 3)});
    ceiling_falls(s, c, floor, radius * .8f, 26 * far);
    if (hard) { decal(S_SCORCH, wall, out, radius * .46f, 1, {1, 1, 1, .90f}, .85f, 90, 9, .6f); decal(S_CRACK, wall, out, 2.6f, 1, {1, 1, 1, .95f}, .9f, 90, 9, .35f); }
    if (high < 1.8f) { decal(S_SCORCH, {at.x, floor, at.z}, {0, 1, 0}, radius * .66f, 1, {1, 1, 1, .92f - .3f * high}, .85f, 90); decal(S_CRACK, {at.x, floor, at.z}, {0, 1, 0}, 2.7f, 1, {1, 1, 1, .9f - .3f * high}, .9f, 90); }
    camera_shake(clampf(1.5f - d / 30.f, 0, 1), .75f);
}
// ---- a sentry gun that has emptied itself ----
// A small hard bang: its rounds are gone, but its battery is not. Panels in its own paint, a net of blue arcs, a few burning cells that hop away.
void sentry_blast(const Sim& s, const View& v, vec3 at, f32 radius) {
    const f32 floor = floor_below(s, at + vec3{0, .2f, 0}); const vec3 c{at.x, std::max(at.y, floor + .62f), at.z}, up{0, 1, 0}; rocket_blast(s, v, c, false, radius * .80f);
    electric(c, 1.7f, 9, floor); lamp(c + vec3{0, .3f, 0}, {.62f, .82f, 1.f}, 60, 12, .16f, 1.f);
    bits(L_CHIP, c, up, 1.1f, many(20), 2.5f, 8.5f, .020f, .115f, {.40f, .38f, .33f}, floor, 3.4f, .2f, 9.8f, .3f); bits(L_CHIP, c, up, 1.2f, many(14), 3.f, 10.f, .010f, .050f, {.05f, .05f, .055f}, floor, 3.f, .3f, 9.8f, .3f); arms(c, up, .85f, 4, 4.5f, 8.f, .10f, {.16f, .16f, .16f}, true, floor);
    for (int i = 0; i < 5; i++) emit({.look = L_ELECTRIC, .pos = {c.x + rng.signed1() * .5f, floor + rng.range(.1f, .5f), c.z + rng.signed1() * .5f}, .life = rng.range(.04f, .08f), .s0 = rng.range(.20f, .45f), .s1 = .3f, .col = {9, 11, 14, 1}, .f0 = (f32)rng.irange(0, 3), .delay = .25f + rng.f01() * 1.2f});
    for (int i = 0; i < 6; i++) smoke_puff({c.x, floor + .25f, c.z}, {rng.signed1() * .12f, .75f, rng.signed1() * .12f}, .12f, rng.range(.6f, 1.0f), rng.range(1.4f, 2.3f), {.10f, .10f, .105f}, .36f, .3f + (f32)i * .28f);      // what is left of it smolders on
}
// A robot dog gets up again when somebody pulls the plug and puts it back: then it only sparks and smokes. When it is lost, its panels fly off and the battery burns out.
void dog_down(const Sim& s, vec3 at, bool lost) {
    const vec3 p = at + vec3{0, .35f, 0}; const f32 floor = floor_below(s, p); electric(p, lost ? 1.4f : 1.1f, lost ? 9 : 5, floor); bits(L_CHIP, p, {0, 1, 0}, 1.1f, many(lost ? 17.f : 6.f), 1.5f, lost ? 5.5f : 3.5f, .010f, lost ? .080f : .030f, {.15f, .155f, .165f}, floor, 3.2f, .3f, 9.8f, .3f);
    if (!lost) { smoke_puff(p, {0, .6f, 0}, .15f, .8f, 1.8f, {.2f, .2f, .21f}, .35f); return; }
    glint(p, .5f, 15, .06f); lamp(p + vec3{0, .2f, 0}, {.75f, .88f, 1.f}, 34, 9, .14f, .5f); arms(p, {0, 1, 0}, .8f, 3, 3.f, 5.5f, .07f, {.2f, .2f, .2f}, true, floor); decal(S_SCORCH, {p.x, floor, p.z}, {0, 1, 0}, .9f, 1, {1, 1, 1, .75f}, .85f, 60);
    for (int i = 0; i < 4; i++) emit({.look = L_ELECTRIC, .pos = p + any_dir() * .2f, .life = rng.range(.04f, .07f), .s0 = rng.range(.15f, .4f), .s1 = .2f, .col = {9, 11, 14, 1}, .f0 = (f32)rng.irange(0, 3), .delay = .35f + rng.f01() * 1.4f});
    for (int i = many(16); i > 0; i--) emit({.look = L_EMBER, .pos = p, .vel = cone({0, 1, 0}, .5f) * rng.range(1.f, 3.4f), .life = rng.range(.4f, 1.0f), .s0 = .014f, .s1 = .006f, .col = {16, 14, 12, 1}, .drag = 1.2f, .grav = 7.f, .floor = floor, .bounce = .3f, .delay = rng.f01() * 1.3f});
    // Once it lies there the battery burns out through a crack in its back: a hissing jet as long as a forearm that flutters, gets short and goes out, and white smoke
    const vec3 crack{p.x + .06f, floor + .23f, p.z}; const vec3 lean = normalize(vec3{rng.signed1() * .35f, 1, rng.signed1() * .35f});
    for (int i = 0; i < 26; i++) { const f32 k = (f32)i / 26.f, w = rng.range(.075f, .11f) * (1.15f - .6f * k), len = rng.range(.30f, .52f) * (1.f - .65f * k); const vec3 o = normalize(lean + any_dir() * .10f); emit({.look = L_TONGUE, .pos = crack + o * (len * .5f), .vel = o * .8f, .life = rng.range(.12f, .19f), .s0 = w, .s1 = w * 1.3f, .col = {.95f, .93f, .90f, .95f}, .rot = 0, .f0 = 2, .f1 = 24, .delay = .50f + 1.9f * k, .axis = o * (len / w)}); }
    for (int k = 0; k < 7; k++) lamp(crack + lean * .35f, {1, .80f, .58f}, 8.f - .8f * (f32)k, 4.f, .42f, .5f, .50f + (f32)k * .27f);
    for (int i = 0; i < 10; i++) smoke_puff(crack + lean * .4f, lean * rng.range(.9f, 1.4f), .10f, rng.range(.6f, 1.05f), rng.range(1.5f, 2.6f), i % 3 ? vec3{.52f, .52f, .53f} : vec3{.22f, .22f, .23f}, .44f, .50f + (f32)i * .23f);
}

// ---- launchers ----
// The tube is open at both ends. What pushes the rocket forward leaves at the back: a flame, hot smoke, and the dust of the whole aisle behind. Friends see why nobody should stand there; whoever fired sees the light of it on the shelves and the dust that rolls past his boots.
void launch(const Sim& s, const View& v, bool own, int who, bool big, vec3 muzzle, vec3 dir, vec3 rear) {
    const f32 z = big ? 1.f : .58f, room = 4.4f * z; const vec3 vent = muzzle + rear, back = -dir; vec3 side = cross(dir, vec3{0, 1, 0}); side = length2(side) > .01f ? normalize(side) : vec3{1, 0, 0}; const RayHit w = s.world.ray(vent, back, room, COL_BLOCKS_BULLETS); const f32 reach = w.hit ? std::max(.3f, w.t) : room, floor = floor_below(s, vent);
    const bool wet = wet_here(s, vent), low = vent.y - floor < 2.2f; const vec3 dust = wet ? vec3{.62f, .65f, .68f} : vec3{.46f, .44f, .41f}, gas{.46f, .445f, .43f};
    lamp(muzzle + dir * .5f, {1, .74f, .44f}, big ? 115.f : 46.f, big ? 20.f : 13.f, big ? .13f : .08f, 1.8f); lamp(vent + back * (.8f * z), {1, .58f, .26f}, big ? 170.f : 58.f, big ? 21.f : 13.f, big ? .24f : .12f, 1.6f);
    // the flame, and the smoke it turns into
    for (int i = many(big ? 7.f : 4.f); i > 0; i--) { const f32 k = rng.f01(); emit({.look = L_FIRE, .pos = vent + back * ((.10f + .40f * k) * z), .vel = cone(back, .13f) * (lerpf(7.f, 15.f, k) * z), .life = rng.range(.20f, .36f), .s0 = .14f * z, .s1 = rng.range(.55f, .95f) * z, .col = {.22f, .20f, .185f, .9f}, .drag = 6.f, .grav = -.5f, .spin = rng.signed1() * 2.f, .f0 = 2, .f1 = 30}); }
    for (int i = many(big ? 11.f : 5.f); i > 0; i--) { const f32 k = rng.f01(); smoke_puff(vent + back * (.15f + k * reach * .55f), cone(back, .30f) * (rng.range(2.f, 6.5f) * z), .16f * z, rng.range(.75f, 1.35f) * z, rng.range(.9f, 1.8f) * (big ? 1.f : .7f), gas, .40f, k * .05f, .35f); }
    sparks(vent, back, .34f, many(26 * z), 6, 21, 22, floor, .34f, .012f); sparks(muzzle, dir, .18f, many(8 * z), 4, 11, 18, floor, .16f, .009f);
    if (w.hit) { for (int i = many(big ? 8.f : 4.f); i > 0; i--) { vec3 o = any_dir(); o = normalize(o - w.normal * dot(o, w.normal) + w.normal * .22f); dust_puff(w.pos + w.normal * .08f, o * rng.range(2.f, 6.f) * z, .2f, rng.range(.7f, 1.2f) * z, rng.range(.7f, 1.2f), dust, .34f, w.t * .03f, .1f); } decal(S_SCORCH, w.pos, w.normal, (big ? 1.5f : .8f), 1, {1, 1, 1, .6f}, .85f, 60, 9, .3f); }
    if (low) {
        for (int i = many(big ? 11.f : 5.f); i > 0; i--) { const f32 k = rng.f01(); dust_puff(vec3{vent.x, floor + .10f, vent.z} + vec3{back.x, 0, back.z} * (.4f + k * reach * .8f) + side * (rng.signed1() * (.25f + .5f * k) * z), vec3{back.x, .10f, back.z} * (rng.range(2.f, 5.5f) * z) + side * (rng.signed1() * 2.2f * z), .2f, rng.range(.8f, 1.5f) * z, rng.range(.9f, 1.7f), dust, .30f, .02f + k * .08f, .06f); }
        if (big) for (int i = many(4); i > 0; i--) emit({.look = L_PAPER, .pos = vec3{vent.x, floor + .05f, vent.z} + vec3{back.x, 0, back.z} * rng.range(.6f, 2.6f) + side * (rng.signed1() * .7f), .vel = vec3{back.x, 0, back.z} * rng.range(2.f, 5.f) + side * (rng.signed1() * 1.5f) + vec3{0, rng.range(1.6f, 3.6f), 0}, .life = rng.range(2.f, 3.4f), .s0 = rng.range(.05f, .14f), .s1 = .09f, .col = {.95f, .90f, .82f, 1}, .drag = 1.6f, .grav = 2.f, .spin = rng.signed1() * 7.f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 3), .delay = .03f});
        // a moment later it rolls past the feet and out in front: low, so that nothing stands before the eyes
        for (int i = many(big ? 6.f : 2.f); i > 0; i--) { const f32 k = i % 2 ? 1.f : -1.f; dust_puff(vec3{muzzle.x, floor + .07f, muzzle.z} + vec3{back.x, 0, back.z} * rng.range(.1f, .9f) + side * (k * rng.range(.45f, 1.1f)), vec3{dir.x, 0, dir.z} * rng.range(.7f, 2.f) + side * (k * rng.range(.3f, 1.1f)), .16f, rng.range(.6f, 1.f), rng.range(.9f, 1.5f), dust, .20f, .07f + rng.f01() * .16f, .04f); }
    }
    if (!own) smoke_puff(muzzle + dir * .15f, dir * 2.4f, .10f, .55f * z, .6f, gas, .26f, 0, .1f);
    if (who >= 0 && who < SIM_PLAYERS) { barrel[who] = big ? 1.6f : 1.1f; since_shot[who] = 0; }      // the tube goes on smoking
    if (const f32 near = own ? 1.f : sat(1.f - (dist(vent, v.eye) - 1.f) / 5.f); near > 0) camera_shake((big ? .50f : .20f) * near, big ? .30f : .14f);
}

// ---- casings ----
void drop_shell(u8 kind, vec3 at, quat turn, vec3 vel) {
    Shell& c = shells[(size_t)shell_next]; shell_next = (shell_next + 1) % (int)shells.size(); shell_n = std::min(shell_n + 1, (int)shells.size()); c = {}; c.kind = kind; c.key = shell_key++ & 0xffff; c.body.pos = at; c.body.radius = kind == 3 ? .0108f : .0049f; c.body.bounce = .40f; c.body.friction = .70f; c.rot = turn * quat_axis({0, 1, 0}, rng.signed1() * .4f); c.axis = normalize(rotate(turn, {rng.signed1() * .5f, 1, rng.signed1() * .5f})); c.rate = rng.range(16.f, 38.f); c.body.vel = vel;
}
void eject(const Sim& s, const View& v, int who, WeaponId id, int twin = 0) {      // twin: -1 or 1 = the left or the right shell of a double that breaks open
    const GunFx& g = gun_fx((int)id); if ((!g.shell && !twin) || who < 0 || who >= SIM_PLAYERS) return;
    vec3 mz, dir; const bool own = mine(v, false, who); if (!muzzle_of(s, v, false, who, mz, dir)) { mz = s.players[who].eye_pos() + s.players[who].look() * .5f; dir = s.players[who].look(); }
    const MeshId m = gfx_mesh(wdef(id).mesh); vec3 a{.02f, .06f, -.04f}, b{0, .05f, -.45f}; quat q; gfx_socket(m, "eject", a, q); gfx_socket(m, "muzzle", b, q); const quat turn = own ? v.rot : quat_yaw_pitch_roll(yaw_from_dir(dir), pitch_from_dir(dir), 0); vec3 at = mz + rotate(turn, a - b); if (own) at = gun_to_world(s, v, at);
    if (dist(at, v.eye) > 16.f) return;
    if (twin) { drop_shell(3, at + rotate(turn, {.012f * (f32)twin, 0, 0}), turn, rotate(turn, {.25f * (f32)twin + rng.signed1() * .2f, rng.range(1.5f, 2.1f), rng.range(1.0f, 1.7f)}) + s.players[who].body.vel); return; }
    const vec3 vel = rotate(turn, {rng.range(1.5f, 2.4f), rng.range(1.2f, 2.1f), rng.range(-.1f, .7f)}) + s.players[who].body.vel; drop_shell(g.shell, at, turn, vel); if (g.smoke > .3f) emit({.look = L_SMOKE, .pos = at, .vel = vel * .35f, .life = .4f, .s0 = .03f, .s1 = .12f, .col = {.6f, .6f, .6f, .10f}, .drag = 3, .f0 = 4, .f1 = 31});
}
// Where it goes in: a small dark cloud. Where it comes out: the spray. A head bursts into a fine fast mist with a spark of white in it, so that it is seen across the store without looking at the display; a leg only gives a dull puff of cloth. From about a hundred points up (a shotgun up close) it tears through: twice the spray, cloth and down, and dust from the clothes.
// What a heavy blow throws off a man, whether his vest stopped it or not: the dust of his cloth and gear on both sides, shreds, the filling of the vest.
f32 slam_of(f32 damage) { return sat((damage - 95.f) / 110.f); }
// Dust knocked out of cloth: a crown of short jets around the place. The one who shot looks along `dir`, so they fly to the sides and not at him.
void beaten(vec3 p, vec3 dir, int jets, f32 w, vec3 col, f32 a) {
    const vec3 r = normalize(cross(dir, std::fabs(dir.y) < .9f ? vec3{0, 1, 0} : vec3{1, 0, 0})), u = cross(r, dir); const f32 turn = rng.range(0, TAU);
    for (int i = 0; i < jets; i++) { const f32 q = turn + TAU * ((f32)i + rng.signed1() * .28f) / (f32)jets, k = w * rng.range(.8f, 1.15f); const vec3 way = normalize(r * std::cos(q) + u * std::sin(q) - dir * .55f); emit({.look = L_BURST, .pos = p + way * (k * .46f), .life = rng.range(.36f, .52f), .s0 = k, .s1 = k * 1.1f, .col = {col.x, col.y, col.z, a}, .rot = 0, .f1 = 15, .axis = way}); }
}
void slam_off(vec3 pos, vec3 exit, vec3 dir, f32 slam, f32 floor) {
    if (slam <= 0) return;
    pos -= dir * .16f;                                                                      // the rules' capsules lie inside coat and vest: in front of them, or the cloth hides it all
    beaten(pos, dir, 3, .46f + .20f * slam, {.47f, .44f, .40f}, .34f + .22f * slam);
    dust_puff(pos - dir * .06f, dir * -1.5f + vec3{0, .1f, 0}, .10f, .52f, .50f, {.47f, .44f, .40f}, .40f * slam); dust_puff(exit + dir * .1f, dir * 3.4f, .16f, .95f, .80f, {.50f, .47f, .43f}, .50f * slam);
    bits(L_PAPER, pos - dir * .05f, normalize(-dir + vec3{0, .5f, 0}), .9f, many(9 * slam), 1.4f, 4.6f, .010f, .034f, {.12f, .12f, .13f}, floor, 1.8f, 2.4f, 4.f); for (int i = many(4 * slam); i > 0; i--) emit({.look = L_FEATHER, .pos = i % 2 ? exit : pos, .vel = cone(i % 2 ? dir : -dir, .8f) * rng.range(1.f, 3.f) + vec3{0, .7f, 0}, .life = rng.range(1.8f, 3.f), .s0 = .05f, .s1 = .05f, .drag = 2.8f, .grav = 1.5f, .spin = rng.signed1() * 2.5f, .floor = floor + .01f, .f0 = (f32)rng.irange(0, 1)});
}
void hurt_person(const Sim& s, const View& v, vec3 pos, vec3 dir, f32 damage, HitPart part, f32 slam = 0) {
    if (length2(dir) < .25f) dir = normalize(pos - v.eye);
    const bool head = part == HIT_HEAD, leg = part == HIT_LEG; const f32 z = clampf(.75f + damage * .006f, .75f, 1.25f) * (head ? 1.15f : leg ? .62f : 1.f + .35f * slam), thick = head ? .17f : leg ? .13f : .27f; const vec3 exit = pos + dir * thick; const Under under = under_grate(s, pos); const f32 floor = under.open ? under.grate : under.floor; auto drops_to = [&] { return under.open && rng.f01() < .7f ? under.floor : floor; };      // most of it goes through a grating
    if (under.open) for (int i = many(3.f + 5.f * slam); i > 0; i--) { const f32 far = rng.range(.05f, .7f); blood_falls({exit.x + dir.x * far + rng.signed1() * .15f, under.grate - .04f, exit.z + dir.z * far + rng.signed1() * .15f}, under.floor, rng.range(.07f, .19f), std::sqrt(std::max(.02f, pos.y - under.grate) / 4.9f) * rng.range(.8f, 1.5f)); }
    if (leg) {                                                                              // trouser dust to the front, where the one who shot sees it, and a short tear of cloth
        const vec3 side = normalize(cross(dir, vec3{0, 1, 0})); const vec3 front = pos - dir * .15f; beaten(front, dir, 2, .34f, {.70f, .65f, .58f}, .62f); dust_puff(front, dir * -1.2f + vec3{0, .15f, 0}, .07f, .40f, .55f, {.70f, .65f, .58f}, .70f); emit({.look = L_DUST, .pos = front, .vel = dir * -.9f + side * rng.signed1() * .5f, .life = .34f, .s0 = .05f, .s1 = .24f, .col = {.27f, .024f, .020f, .55f}, .drag = 5, .grav = 1.f, .spin = rng.signed1(), .f0 = 2, .f1 = 28});
        bits(L_PAPER, pos - dir * .04f, normalize(-dir + vec3{0, .35f, 0}), .8f, many(4), .8f, 2.6f, .008f, .022f, {.13f, .13f, .13f}, floor, 1.2f, 2.4f, 4.f);
    }
    else emit({.look = L_DUST, .pos = pos - dir * (head ? .09f : .19f), .vel = dir * -.7f + vec3{0, .1f, 0}, .life = .36f, .s0 = .09f * z, .s1 = .33f * z, .col = {.27f, .024f, .020f, .72f}, .drag = 5, .grav = .8f, .spin = rng.signed1(), .f0 = 2, .f1 = 28});
    { const f32 w = (head ? .60f : .46f) * z; emit({.look = L_BLOOD, .pos = exit + dir * (w * .22f), .vel = dir * (head ? 2.4f : 1.1f), .life = head ? .30f : .36f, .s0 = w * (head ? .6f : .8f), .s1 = w * 1.3f, .col = {1.15f, 1.1f, 1.05f, leg ? .70f : .92f}, .drag = 5, .rot = 0, .f1 = 15, .axis = dir}); }
    if (head) {
        glint(pos - dir * .08f, rng.range(.20f, .26f), 11, .045f); emit({.look = L_DUST, .pos = exit, .vel = dir * 1.6f + vec3{0, .35f, 0}, .life = rng.range(.5f, .7f), .s0 = .12f, .s1 = .62f, .col = {.34f, .030f, .026f, .46f}, .drag = 4, .grav = .5f, .spin = rng.signed1(), .f0 = 3, .f1 = 30});
        for (int i = many(10); i > 0; i--) emit({.look = L_BLOOD_DROP, .pos = exit, .vel = cone(dir, .42f) * rng.range(4.f, 9.f) + vec3{0, .8f, 0}, .life = rng.range(.25f, .5f), .s0 = rng.range(.007f, .013f), .s1 = .006f, .col = {1.2f, 1.1f, 1.1f, 1}, .drag = 1.6f, .grav = 9.8f, .floor = drops_to(), .f0 = (f32)rng.irange(0, 1)});
    }
    if (slam > 0) {
        for (int i = 0; i < 2; i++) { const vec3 o = cone(dir, .55f); const f32 w = .55f * z; emit({.look = L_BLOOD, .pos = exit + o * (w * .30f), .vel = o * 2.4f, .life = rng.range(.34f, .46f), .s0 = w * .7f, .s1 = w * 1.6f, .col = {1.05f, 1.f, .95f, .85f * slam}, .drag = 5, .rot = 0, .f1 = 15, .axis = o}); }
        slam_off(pos, exit, dir, slam, floor);
    }
    for (int i = many(head ? 7.f : leg ? 4.f : 6.f + 10.f * slam); i > 0; i--) emit({.look = L_BLOOD_DROP, .pos = i % 3 ? exit : pos - dir * .05f, .vel = cone(i % 3 ? dir : -dir, .7f) * (rng.range(1.f, 4.f) * (1.f + .7f * slam)) + vec3{0, .6f, 0}, .life = rng.range(.35f, .7f), .s0 = rng.range(.011f, .026f), .s1 = .010f, .col = {1.2f, 1.1f, 1.1f, 1}, .drag = .6f, .grav = 9.8f, .floor = drops_to(), .f0 = (f32)rng.irange(0, 1)});
    if (rng.f01() < (head || slam > .4f ? .85f : .35f)) if (RayHit h = s.world.ray(pos, normalize(dir + vec3{0, -.12f, 0}), 2.2f + slam, COL_BLOCKS_BULLETS); h.hit) decal(S_SPLAT_B, h.pos, h.normal, rng.range(.22f, .42f) * (1.f + .5f * slam), 1, {1, 1, 1, .88f}, .28f, 80, rng.signed1() * .5f);
    if (rng.f01() < (leg ? .55f : .30f + .5f * slam)) decal(S_SPLAT_A, {pos.x + dir.x * .35f + rng.signed1() * .2f, floor, pos.z + dir.z * .35f + rng.signed1() * .2f}, {0, 1, 0}, rng.range(.16f, .34f) * (1.f + .6f * slam), 1, {1, 1, 1, .88f}, .22f, 80);
}

// The knife goes in up to the guard. Steel has nothing to bleed: there it skids, throws sparks and tears flakes of black paint off.
void knife_lands(const Sim& s, const View& v, const SimEvent& e) {
    const vec3 dir = length2(e.dir) > .5f ? normalize(e.dir) : normalize(e.pos - v.eye); if (!met.skids(e, now)) { hurt_person(s, v, e.pos, dir, 85, HIT_BODY); return; }
    const f32 floor = floor_below(s, e.pos); const vec3 skid = normalize(cross(dir, vec3{0, 1, 0}) * .9f - dir * .6f + vec3{0, .25f, 0}); sparks(e.pos, skid, .55f, many(16), 1.5f, 7, 22, floor, .4f); glint(e.pos - dir * .02f, .22f, 14, .06f); bits(L_CHIP, e.pos, normalize(skid - dir), .8f, many(7), .8f, 3.2f, .005f, .015f, {.045f, .045f, .05f}, floor);
}
// ---- the riot shield of a player ----
// A bent board (mesh shield_riot, its outside looks along -Z): 62 cm wide, 1.30 m high, 1.7 cm thick, with a window in a steel frame. The numbers are measured on the mesh.
constexpr f32 BENT = .675f; bool in_window(f32 x, f32 y) { return std::fabs(x) < .155f && y > .43f && y < .59f; }
vec3 board_spot(const Dent& d, bool outside, f32 off) { return {d.x, d.y, (outside ? (d.glass ? -.103f : -.111f) - off : (d.glass ? -.100f : -.094f) + off) + BENT * d.x * d.x}; }
vec3 board_out(f32 x) { return normalize(vec3{2 * BENT * x, 0, -1}); }
// Where it stands: as it was drawn last, or, when nobody has drawn it yet, where it will be drawn.
mat4 board_of(const Sim& s, int who) {
    const Board& b = boards[(size_t)who]; if (now - b.seen < .4 && now >= b.seen) return b.at; const Player& p = s.players[who]; const vec3 f = dir_from_yaw_pitch(p.yaw, 0), r{std::cos(p.yaw), 0, -std::sin(p.yaw)};
    return p.stance == Stance::Crouch ? mat_trs(p.body.pos + f * .62f - r * .345f + vec3{0, .60f, 0}, quat_yaw(p.yaw) * quat_axis({1, 0, 0}, .13f)) : mat_trs(p.body.pos - f * .22f + vec3{0, 1.08f, 0}, quat_yaw(p.yaw + PI));
}
// Which place was hit nobody tells us: it is where the line from the gun to the man goes through the board.
Dent board_hit(const mat4& m, vec3 from, vec3 to) {
    const mat4 in = inverse_affine(m); const vec3 a = mul_point(in, from), b = mul_point(in, to + any_dir() * .22f); const f32 dz = b.z - a.z, k = std::fabs(dz) > .05f ? clampf((-.10f - a.z) / dz, 0, 1.3f) : .5f; Dent d; d.x = lerpf(a.x, b.x, k); d.y = lerpf(a.y, b.y, k);
    if (!(std::fabs(d.x) < .25f)) d.x = (d.x < 0 ? -1.f : 1.f) * rng.range(.02f, .25f);
    if (!(d.y > -.42f && d.y < .60f)) d.y = d.y < 0 ? rng.range(-.42f, .1f) : rng.range(.05f, .60f);
    d.glass = in_window(d.x, d.y); d.turn = rng.signed1() * PI; d.frame = (u8)rng.irange(0, 3); return d;
}
void board_mark(Board& b, const Dent& d) { b.dents[(size_t)b.next] = d; b.next = (b.next + 1) % (int)b.dents.size(); b.n = std::min(b.n + 1, (int)b.dents.size()); }
// Splinters of the board: dark flakes, straw-yellow threads from inside of it, glass where the window is.
void board_bits(const mat4& m, const Dent& d, vec3 vel, f32 wild, f32 floor, int flakes, f32 big, int threads, int glass) {
    const vec3 at = mul_point(m, board_spot(d, true, .01f)); auto one = [&](Look look, f32 lo, f32 hi, vec3 col, f32 life) { const f32 k = rng.f01(), sz = lerpf(lo, hi, k * k); emit({.look = look, .pos = at + any_dir() * .03f, .vel = vel + any_dir() * (wild * rng.range(.3f, 1.f)), .life = life * rng.range(.7f, 1.3f), .s0 = sz, .s1 = sz, .col = {col.x, col.y, col.z, 1}, .drag = .35f, .grav = 9.8f, .spin = rng.signed1() * 13.f, .floor = floor + sz * .2f, .bounce = .24f, .f0 = (f32)rng.irange(0, 3), .delay = rng.f01() * .03f}); };
    for (; flakes > 0; flakes--) one(L_CHIP, .008f, big, rng.f01() < .3f ? vec3{.20f, .21f, .22f} : vec3{.050f, .056f, .075f}, 2.6f);
    for (; threads > 0; threads--) one(L_WOOD, .014f, .3f * big + .02f, {1.15f, 1.12f, .72f}, 2.2f);
    for (; glass > 0; glass--) one(L_GLASS, .006f, .022f + .25f * big, {1.1f, 1.13f, 1.16f}, 2.2f);
}
void shield_block(const Sim& s, const View& v, const SimEvent& e) {
    Board& b = boards[(size_t)e.a]; const Player& p = s.players[e.a]; const bool own = mine(v, false, e.a), blast = e.b < 0; const mat4 m = board_of(s, e.a); const vec3 man = p.eye_pos() - vec3{0, .28f, 0}; const f32 k = clampf(.6f + e.f / 70.f, .6f, 1.4f), floor = floor_below(s, man);
    const f32 was = b.left * 100.f, is = (f32)std::min(e.c, 100u); const bool cracks = (was > 60.5f && is <= 60.5f) || (was > 25.5f && is <= 25.5f);
    for (int n = blast ? 5 : 1, i = 0; i < n; i++) {
        Dent d = board_hit(m, e.pos, man); d.pic = d.glass ? S_H_GLASS : S_H_METAL; d.size = (d.glass ? rng.range(.17f, .24f) : rng.range(.085f, .125f)) * (blast ? .6f : 1.f); board_mark(b, d); if (own && p.stance != Stance::Crouch) continue;      // it hangs on your own back: you hear it
        // What a bullet leaves of itself on a hard board sprays along it, not back to whoever fired: so you see it fly past the edge when you kneel behind it
        const vec3 out = normalize(mul_dir(m, board_out(d.x))), at = mul_point(m, board_spot(d, true, .012f)); const f32 share = blast ? .5f : 1.f;
        glint(at, rng.range(.12f, .18f) * k, 13.f, .05f); for (int j = many((blast ? 5.f : 11.f) * k); j > 0; j--) { vec3 o = any_dir(); o = normalize(o - out * dot(o, out) + out * rng.range(.08f, .5f)); const f32 q = rng.f01(); emit({.look = L_SPARK, .pos = at, .vel = o * lerpf(1.5f, 8.f, q * q), .life = rng.range(.10f, .30f), .s0 = .009f, .s1 = .003f, .col = {21, 15.5f, 8.8f, 1}, .drag = 1.7f, .grav = 9.8f, .floor = floor, .bounce = .42f}); }
        for (int j = many(3.f * share); j > 0; j--) { vec3 o = any_dir(); o = normalize(o - out * dot(o, out) + out * .35f); dust_puff(at, o * rng.range(.5f, 1.5f), .03f, rng.range(.16f, .30f) * k, rng.range(.35f, .55f), {.50f, .51f, .54f}, own ? .26f : .38f); }
        board_bits(m, d, out * .9f, 1.7f, floor, d.glass ? 0 : many(3 * share), .018f, 0, d.glass ? many(6 * share) : 0);
    }
    if (cracks) { Dent d; for (int i = 0; i < 3; i++) { d.x = rng.signed1() * .24f; d.y = rng.range(-.2f, .5f); board_bits(m, d, normalize(mul_dir(m, board_out(d.x))) * .8f, 1.8f, floor, many(5), .045f, many(3), 0); dust_puff(mul_point(m, board_spot(d, true, .03f)), any_dir() * .5f, .05f, .36f, .6f, {.46f, .47f, .50f}, own ? .22f : .34f); } }
    if (!(own && p.stance != Stance::Crouch)) lamp(mul_point(m, {0, .3f, -.28f}), {1, .84f, .62f}, (blast ? 3.f : 1.7f) * k, 3.2f, .06f);
}
// It breaks: for a moment the whole board hangs in the air in pieces, then they lie on the floor.
void shield_break(const Sim& s, const View& v, const SimEvent& e) {
    Board& b = boards[(size_t)e.a]; const mat4 m = board_of(s, e.a); const bool own = mine(v, false, e.a), behind = s.players[e.a].stance != Stance::Crouch; b.n = b.next = 0; b.left = 0; if (own && behind) return;
    const vec3 out = normalize(mul_dir(m, {0, 0, -1})); const f32 floor = floor_below(s, m.pos() + vec3{0, .2f, 0}); Dent d;
    for (int row = 0; row < 7; row++) for (int col = 0; col < 3; col++) {       // twenty-one places, so that no part of it just vanishes
        d.x = ((f32)col - 1.f + rng.signed1() * .4f) * .19f; d.y = -.50f + (f32)row * .175f + rng.signed1() * .07f; d.glass = in_window(d.x, d.y); const vec3 vel = out * rng.range(.1f, 1.5f) + mul_dir(m, {d.x * 3.2f, 0, 0}) + vec3{0, .5f + .9f * d.y, 0};
        board_bits(m, d, vel, 1.3f, floor, d.glass ? 1 : many(3.4f), d.glass ? .03f : .15f, d.glass ? 0 : many(1.1f), d.glass ? many(11) : 0);
    }
    for (int i = many(9); i > 0; i--) { d.x = rng.signed1() * .26f; d.y = rng.range(-.45f, .6f); dust_puff(mul_point(m, board_spot(d, true, .02f)), any_dir() * .6f + out * .6f, .10f, rng.range(.45f, .75f), rng.range(.6f, .9f), {.44f, .45f, .48f}, own ? .20f : .34f); }
    for (int i = 0; i < 4; i++) { d.x = rng.signed1() * .2f; d.y = rng.range(-.2f, .55f); glint(mul_point(m, board_spot(d, true, .03f)), rng.range(.14f, .30f), 14.f, .05f + .02f * (f32)i); } sparks(mul_point(m, {0, .3f, -.14f}), out, 1.3f, many(16), 1.5f, 8.f, 20.f, floor, .35f);
    lamp(mul_point(m, {0, .3f, -.35f}), {1, .86f, .66f}, 5.f, 4.5f, .09f); if (own) camera_shake(.42f, .28f);
}

// ---- the attack helicopter (the machine itself, its flames, tracers and smoke are world_vehicles.cpp) ----
// Forty rounds a second in two streams, each as thick as a thumb. Where one strikes, the floor jumps up as high as a man's hip, and the next one is already there: together they are the line that walks toward you.
struct Struck { vec3 pos; f64 t = -9; }; std::array<Struck, 12> struck; int struck_next = 0;          // where the newest ones came down: the Impact that the rules send for the same round shows nothing a second time
struct Late { vec3 from, dir; f32 reach = 0, wait = 0; }; std::array<Late, 6> late; int late_next = 0;                 // the rules tell of every second round; the one between follows a moment later, beside it
bool struck_here(vec3 pos) { for (const Struck& q : struck) if (std::fabs(now - q.t) < .3 && length2(q.pos - pos) < .36f) return true; return false; }
void heavy_round(const Sim& s, const View& v, vec3 from, vec3 dir, f32 reach, f32 loose) {
    RayHit h; f32 gone = 0; for (int i = 0; i < 4; i++) { h = s.world.ray(from + dir * gone, dir, reach + loose - gone, COL_BLOCKS_BULLETS); if (!h.hit) return; h.t += gone; if (h.t > reach - loose) break; gone = h.t + .2f; }       // the rules say how far it flew. Whatever is nearer let it pass (the frame of a skylight, a pane); where nothing is, somebody stood in the way
    if (h.t < reach - loose || h.surface == Surface::Glass || dist(h.pos, v.eye) > 75.f) return;
    struck[(size_t)struck_next] = {h.pos, now}; struck_next = (struck_next + 1) % (int)struck.size(); last[SIM_PLAYERS] = {from, dir, 0, 1}; bullet_hit(s, v, h.pos, h.normal, h.surface, -1, 1.7f);
    glint(h.pos + h.normal * .05f, rng.range(.34f, .50f), 17, .05f); lamp(h.pos + h.normal * .45f, {1, .72f, .42f}, 4.2f, 5.5f, .08f, .8f);                                                                                 // steel on stone at this speed is a flash of its own: it lights the dust it throws up, also in a dark store
    if (h.normal.y < .5f || h.surface == Surface::Metal || wet_here(s, h.pos + vec3{0, .1f, 0})) return;                                                                                                                 // sparks or water stand there already
    const Stuff& m = STUFF[(int)std::min<u32>((u32)h.surface, (u32)Surface::COUNT - 1)]; const vec3 up = normalize(vec3{-dir.x * .30f + rng.signed1() * .12f, 1, -dir.z * .30f + rng.signed1() * .12f}); const f32 w = rng.range(.95f, 1.55f);
    emit({.look = L_BURST, .pos = h.pos + up * (w * .72f), .vel = up * .8f, .life = rng.range(.34f, .50f), .s0 = w * .80f, .s1 = w * 1.15f, .col = {m.dust.x, m.dust.y, m.dust.z, .90f}, .drag = 3, .rot = 0, .f1 = 15, .axis = up * 1.75f});
    sparks(h.pos + vec3{0, .02f, 0}, up, .55f, many(5), 3, 11, 24, h.pos.y, .30f, .011f);
    bits(L_CHIP, h.pos + vec3{0, .03f, 0}, up, .42f, many(5), 3.2f, 8.f, .010f, .042f, m.bit_col, h.pos.y, 1.7f, .3f, 9.8f, .3f); if (rng.f01() < .34f) decal(S_CRACK, h.pos, h.normal, rng.range(.45f, .75f), 1, {1, 1, 1, .8f}, .9f, 70);
}
// Bullets on it. Its skin: sparks, a flake of paint. Its engine and its tail, where it hurts: a fan of sparks, a tongue of burning fuel, black smoke, a wink of light that tells you to go on shooting there.
void hull_hit(const SimEvent& e, const View& v, vec3 back, EnemyType t) {
    const f32 d = dist(e.pos, v.eye), z = clampf(d / 13.f, 1.f, 1.9f); if (d > 120.f) return; const bool weak = e.b == HIT_WEAK; constexpr f32 NO_FLOOR = -1e9f;                                                       // it hangs far away: what tells you something is drawn a little larger there
    sparks(e.pos, back, weak ? 1.f : .8f, many(weak ? 20.f : 8.f), 2.5f, weak ? 15.f : 9.f, weak ? 27.f : 22.f, NO_FLOOR, weak ? .60f : .32f, .011f * z); glint(e.pos + back * .05f, (weak ? rng.range(.42f, .56f) : rng.range(.18f, .26f)) * z, weak ? 17.f : 13.f, weak ? .07f : .045f);
    lamp(e.pos + back * .3f, weak ? vec3{1, .62f, .28f} : vec3{1, .84f, .62f}, weak ? 11.f : 2.f, weak ? 8.f : 4.f, weak ? .10f : .06f, .6f);
    const vec3 skin = t == EnemyType::Sentry ? vec3{.40f, .38f, .33f} : vec3{.13f, .14f, .14f}; bits(L_CHIP, e.pos, back, .9f, many(weak ? 6.f : 3.f), 1.5f, 6, .008f * z, .026f * z, skin, NO_FLOOR, 1.6f, .3f);
    if (!weak) { dust_puff(e.pos + back * .05f, back * .8f, .06f * z, .30f * z, .4f, {.40f, .40f, .41f}, .34f); return; }
    for (int i = 0; i < 2; i++) emit({.look = L_FIRE, .pos = e.pos + back * .1f, .vel = cone(back, .5f) * rng.range(1.5f, 4.f) + vec3{0, .8f, 0}, .life = rng.range(.24f, .40f), .s0 = .16f * z, .s1 = rng.range(.45f, .75f) * z, .col = {.12f, .11f, .10f, .9f}, .drag = 3, .grav = -2.f, .spin = rng.signed1() * 2.f, .f0 = 2, .f1 = 34});
    for (int i = 0; i < 2; i++) smoke_puff(e.pos + back * .15f, back * rng.range(.6f, 1.8f) + vec3{0, .9f, 0}, .22f * z, rng.range(.8f, 1.2f) * z, rng.range(.7f, 1.2f), {.085f, .082f, .08f}, .50f, .03f * (f32)i, .8f);
}

void shot_fired(const SimEvent& e, const Sim& s, const View& v) {
    const bool foe = e.type == Ev::EnemyShot; const int id = e.b; if (id <= (int)WeaponId::BoxCutter || id >= (int)WeaponId::COUNT) return;
    const GunFx& g = gun_fx(id); const bool quiet = !foe && (e.c & ATT_SUPPRESSOR); const int tier = foe ? 0 : (int)(e.c >> 16 & 3); vec3 dir = normalize(e.dir), from = e.pos, d; if (length2(dir) < .5f) return;
    const bool own = mine(v, foe, e.a); muzzle_of(s, v, foe, e.a, from, d); const vec3 start = own ? gun_to_world(s, v, from) : from, hit = e.pos + dir * (e.f > 0 ? std::clamp(e.f - (foe ? 0 : .55f), .2f, 130.f) : 40.f);           // the rules measure a player's shot from the eye, .55 m behind the muzzle
    last[(size_t)(!foe && e.a >= 0 && e.a < SIM_PLAYERS ? e.a : SIM_PLAYERS)] = {e.pos, dir, 0, 0};
    if (foe) if (const int i = enemy_index(s, e.a); i >= 0 && is_vehicle(s.enemies[i].type)) {                                   // world_vehicles.cpp draws the fire of their guns, from the barrels as they are drawn
        if (id != (int)WeaponId::SpinCycle) return;
        if (Barred b; grate_struck(s, e, b)) bar_spark(s, v, b, dir);
        const f32 reach = e.f > 0 ? std::min(e.f, 130.f) : 60.f; heavy_round(s, v, e.pos, dir, reach, .9f); late[(size_t)late_next] = {e.pos, cone(dir, .030f), reach, .05f}; late_next = (late_next + 1) % (int)late.size();
        if (dist(e.pos, v.eye) < 13.f) for (int k = 0; k < 2; k++) { const quat turn = quat_yaw_pitch_roll(yaw_from_dir(dir), pitch_from_dir(dir), 0); drop_shell(2, e.pos - dir * rng.range(.5f, .8f) - vec3{0, .15f, 0}, turn, rotate(turn, {rng.signed1() * .9f, -rng.range(.6f, 1.8f), rng.range(.2f, 1.4f)}) + s.enemies[i].vel); }      // the brass rains down below it
        return;
    }
    const bool post = foe && [&] { const int i = enemy_index(s, e.a); return i >= 0 && s.enemies[i].type == EnemyType::Sentry; }(), stream = id == (int)WeaponId::SpinCycle;       // our own sentry gun: a short flame, the tracers of a friend
    if (g.star > 0) {
        const f32 side = g.has & TWIN && !foe && e.a >= 0 && e.a < SIM_PLAYERS ? (s.players[e.a].held().mag > 0 ? -.012f : .012f) : 0.f;       // the left barrel first
        shots[(size_t)shot_next] = {foe, quiet, e.a, (u8)id, (u8)rng.irange(0, 3), 0, rng.signed1() * PI, rng.range(.85f, 1.18f) * (post ? .62f : 1.f), side, from, dir}; shot_next = (shot_next + 1) % (int)shots.size();
        const f32 puff = g.smoke * (quiet ? 1.2f : 1.f); if (rng.f01() < .35f + puff) smoke_puff(start + dir * .12f, dir * rng.range(.8f, 2.2f) + vec3{0, .2f, 0}, .07f, .22f + .30f * puff, rng.range(.45f, .8f), {.52f, .51f, .50f}, (own ? .13f : .22f) * (.5f + .5f * puff), .02f);
        if (wdef((WeaponId)id).cls == WeaponClass::Shotgun && !quiet) { const bool clear = own && (g.has & RAPID); sparks(start, dir, .22f, many(clear ? 6 : 9), 5, 16, 20, -1e9f, .16f, .010f); smoke_puff(start + dir * .4f, dir * 3.f, .15f, clear ? .5f : .8f, clear ? .55f : .9f, {.5f, .49f, .48f}, clear ? .09f : .20f, .03f); } else if (!quiet && rng.f01() < .4f) sparks(start, dir, .3f, many(3), 4, 12, 18, -1e9f, .12f, .008f);
        // the blast in front of a long gun whirls up the dust when it is fired close over the floor
        if (g.has & BLACK_POWDER) for (int i = many(own ? 4.f : 6.f); i > 0; i--) smoke_puff(start + dir * rng.range(.15f, .8f), dir * rng.range(1.f, 4.5f) + any_dir() * .4f + vec3{0, .25f, 0}, .10f, rng.range(.55f, 1.05f), rng.range(1.0f, 1.9f), {.70f, .69f, .66f}, own ? .15f : .30f, .02f, .35f);      // a white cloud that hangs there for a moment, thin enough to shoot through
        if (g.has & BRAKE && !quiet) { vec3 r = cross(dir, vec3{0, 1, 0}); r = length2(r) > .01f ? normalize(r) : vec3{1, 0, 0}; const f32 fl = floor_below(s, start - dir * .2f, 1.75f), high = start.y - fl; for (int k = -1; k < 2; k += 2) { smoke_puff(start - dir * .08f + r * (.10f * (f32)k), r * (3.4f * (f32)k) - dir * .5f, .06f, .50f, .55f, {.5f, .49f, .48f}, own ? .12f : .24f, .02f); if (high < 1.7f && !wet_here(s, start)) for (int i = many(3); i > 0; i--) dust_puff(vec3{start.x, fl + .05f, start.z} + r * ((f32)k * rng.range(.35f, .9f)) - dir * rng.range(0.f, .4f), r * ((f32)k * rng.range(1.6f, 3.6f)), .12f, rng.range(.55f, .95f), rng.range(.8f, 1.4f), {.44f, .42f, .39f}, .26f * sat(1.9f - high)); } }
        if (g.power > 13 && !quiet) if (const f32 fl = floor_below(s, start + dir * .5f, .9f); start.y - fl < .85f && !wet_here(s, start)) for (int i = many(3); i > 0; i--) dust_puff({start.x + dir.x * .5f + rng.signed1() * .2f, fl + .05f, start.z + dir.z * .5f + rng.signed1() * .2f}, {dir.x * 1.5f + rng.signed1(), .15f, dir.z * 1.5f + rng.signed1()}, .12f, .7f, 1.f, {.44f, .42f, .39f}, .20f);
    }
    if (WEAPONS[id].cls == WeaponClass::Launcher) {
        const MeshId m = gfx_mesh(WEAPONS[id].mesh); const bool big = id == (int)WeaponId::Clearance; vec3 a{0, .12f, big ? .65f : .32f}, b{0, .12f, big ? -.40f : -.44f}; quat q; gfx_socket(m, "vent", a, q); gfx_socket(m, "muzzle", b, q);
        const vec3 rear = rotate(own ? v.rot : quat_yaw_pitch_roll(yaw_from_dir(dir), pitch_from_dir(dir), 0), a - b); shots[(size_t)((shot_next + (int)shots.size() - 1) % (int)shots.size())].rear = rear; launch(s, v, own, foe ? -1 : e.a, big, start, dir, rear); return;
    }
    if (WEAPONS[id].projectile_speed > 0) return;                                            // bolts and darts are things that fly, not lines
    if (WEAPONS[id].beam()) { rays[(size_t)ray_next] = {start, hit, dir, foe ? -1 : e.a, 0, e.f > 0 && e.f < 125.f}; ray_next = (ray_next + 1) % (int)rays.size(); return; }
    if (Barred b; grate_struck(s, e, b)) bar_spark(s, v, b, dir);
    if (const f32 len = dist(start, hit); len > 1.5f && trace_n < (int)traces.size()) {
        constexpr vec3 TIER[4] = {{1.f, .80f, .50f}, {.45f, .80f, 1.f}, {.80f, .50f, 1.f}, {1.f, .62f, .16f}}; const vec3 col = foe && !post ? vec3{1.f, .52f, .24f} : TIER[tier]; const f32 b = (post ? 5.2f : foe ? 7.5f : tier ? 6.5f : 4.2f) * (quiet ? .35f : 1.f);
        traces[(size_t)trace_n++] = {start + dir * (own ? .5f : .1f), hit, .004f, g.tracer, foe ? 6.5f : 5.f, foe ? .030f : own ? .018f : .024f, {col.x * b, col.y * b, col.z * b, 1}};
    }
    if (post && dist(e.pos, v.eye) < 13.f && (post_brass = !post_brass)) { const quat turn = quat_yaw_pitch_roll(yaw_from_dir(dir), pitch_from_dir(dir), 0); static const vec3 out = [] { const MeshId m = gfx_mesh("veh_sentry_head"); vec3 a{.09f, .04f, -.05f}, b{0, .03f, -.61f}; quat q; gfx_socket(m, "eject", a, q); gfx_socket(m, "muzzle", b, q); return a - b; }(); drop_shell(2, e.pos + rotate(turn, out), turn, rotate(turn, {(out.x < 0 ? -1.f : 1.f) * rng.range(1.2f, 2.f), rng.range(.6f, 1.4f), rng.range(-.2f, .5f)})); }
    if (!foe && e.a >= 0 && e.a < SIM_PLAYERS) {            // a gun that fires forty rounds a second gets hot slowly, and shows only some of its brass: all of it would push the oldest off the floor before it has come to rest
        barrel[e.a] = std::min(1.6f, barrel[e.a] + (stream ? .013f : .05f + g.smoke * .14f)); since_shot[e.a] = 0; if (g.shell && !g.late && (!stream || ++brass[e.a] % (own ? 2 : 3) == 0)) eject(s, v, e.a, (WeaponId)id); }
}
}

void fx_reset() { clouds_shown = 1.1f; clouds_at = 0;
    pool.n = 0; trace_n = shell_n = shell_next = wash_n = sight_n = 0; for (Shot& q : shots) q.age = 9; for (Ray& q : rays) q.age = 9; for (Lamp& l : lamps) l = {}; for (Last& l : last) l = {}; for (Seen& q : seen) q = {}; for (f32& b : barrel) b = 0; for (Pane& q : panes) q = {}; for (Struck& q : struck) q = {}; for (Late& q : late) q = {}; for (Drip& q : drips) q = {}; for (Bleed& q : bleeds) q = {}; for (Tread& q : treads) q = {}; blows = {}; sway_still(); for (fx::Pane& p : fx::surface_panes()) p.gone = false; told = 0; told_t = 0; cloud_n = 0; flies = {}; boards = {}; leaks.clear(); leaks_of = nullptr; world = nullptr; spr_known = false; gfx_clear_decals();
}
void fx_event(const SimEvent& e, const Sim& s, const View& v) {
    know_sprites(); constexpr f32 DEG_FLOOR = .02f;
    switch (e.type) {
        case Ev::PlayerShot: case Ev::EnemyShot: shot_fired(e, s, v); break;
        case Ev::Impact: if (e.c == (u32)Surface::Glass) if (fx::Pane* p = fx::surface_pane(e.pos)) { if (!p->gone) { p->gone = true; pane_falls(s, e.pos, -normalize(e.dir), p->box, p->cold, 1, 1); } break; }       // the rules go on reporting hits where a pane has been
            if (e.a < 0 && struck_here(e.pos)) break;
            if (dist(e.pos, v.eye) < 90.f) bullet_hit(s, v, e.pos, normalize(e.dir), (Surface)std::min<u32>(e.c, (u32)Surface::COUNT), e.a);
            break;
        case Ev::GlassBreak: if (fx::Pane* p = fx::surface_pane(e.pos, (i32)e.c); p && !p->gone) { p->gone = true; pane_falls(s, e.pos, -normalize(e.dir), p->box, p->cold, 1, 1); } break;       // usually the Impact just before it has done this already
        case Ev::Reload: if (e.c >= (u32)WeaponId::COUNT) break; if (e.b == 2 && gun_fx((int)e.c).late) eject(s, v, e.a, (WeaponId)e.c);
            if (e.b == 0 && gun_fx((int)e.c).has & TWIN && !mine(v, false, e.a)) for (int k = -1; k < 2; k += 2) eject(s, v, e.a, (WeaponId)e.c, k);      // a friend breaks his double open: both shells jump out over his shoulder. My own are drawn with my hands
            break;
        case Ev::Melee: if (e.b == 2) { sparks(e.pos, normalize(v.eye - e.pos), .9f, many(5), 1, 4, 14, floor_below(s, e.pos), .25f); dust_puff(e.pos, {}, .05f, .2f, .5f, {.5f, .48f, .45f}, .25f); } else if (e.b == 1) knife_lands(s, v, e); break;
        case Ev::Bounce: if (e.f > 1.2f) { const f32 k = std::min(1.f, e.f / 8.f); if (wet_here(s, e.pos + vec3{0, .2f, 0})) water_hit(e.pos, .14f * k + .05f, many(3), e.pos.y); else dust_puff(e.pos + normalize(e.dir) * DEG_FLOOR, normalize(e.dir) * .3f, .04f, .22f * k + .06f, .6f, {.5f, .48f, .45f}, .22f * k); if (e.c == (u32)Surface::Metal) sparks(e.pos, normalize(e.dir), .9f, many(3 * k), 1, 3, 10, e.pos.y, .2f); } break;
        case Ev::Explosion: if (!twice(1, e.pos, .3)) {
            if (e.c == (u32)Boom::Rocket || e.c == (u32)Boom::SmallRocket || e.c == (u32)Boom::Dive) rocket_blast(s, v, e.pos, e.c == (u32)Boom::Rocket, clampf(e.f, 1.f, 12.f)); else if (e.c == (u32)Boom::Claymore && finite(e.dir) && length2(vec3{e.dir.x, 0, e.dir.z}) > .05f) claymore_blast(s, v, e.pos, e.dir, clampf(e.f, 1.f, 12.f)); else if (e.c == (u32)Boom::TankShell) tank_blast(s, v, e.pos, clampf(e.f, 1.f, 12.f)); else if (e.c == (u32)Boom::Sentry) sentry_blast(s, v, e.pos, clampf(e.f, 1.f, 12.f)); else explosion(s, v, e.pos, e.c == (u32)Boom::Wreck ? Boom::Airstrike : e.c == (u32)Boom::Bomber ? Boom::Bomber : (Boom)std::min<u32>(e.c, (u32)Boom::Drone), clampf(e.f, 1.f, 12.f)); f32 share = 1;
            building_answers(s, v, e.pos, std::max(sways((Boom)std::min<u32>(e.c, (u32)Boom::Dive)), e.pos.y > 2.6f && (e.c == (u32)Boom::Frag || e.c == (u32)Boom::Claymore) ? .34f : 0.f));      // up there the lamps and rods are close: a hand grenade moves them, too
            if (e.c != (u32)Boom::Dart && e.c != (u32)Boom::Drone) walkway_sheds(s, v, e.pos, clampf(e.f, 1.f, 12.f), e.c == (u32)Boom::Claymore && finite(e.dir) ? e.dir : vec3{});
            for (fx::Pane& p : fx::surface_panes()) if (const vec3 near = vmin(vmax(e.pos, p.box.lo), p.box.hi); !p.gone && dist(near, e.pos) < e.f * .6f) { p.gone = true; if (share > .15f) pane_falls(s, near, length2(near - e.pos) > .01f ? normalize(near - e.pos) : vec3{0, 0, 1}, p.box, p.cold, 5, share); share *= .72f; } } break;
        case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: {
            const int i = enemy_index(s, e.a); const EnemyType t = i >= 0 ? s.enemies[i].type : EnemyType::Looter; const vec3 dir = length2(e.dir) > .5f ? normalize(e.dir) : normalize(e.pos - v.eye), back = -dir; const f32 floor = floor_below(s, e.pos); met.add(s, e, now);
            if (is_vehicle(t) || t == EnemyType::Sentry) hull_hit(e, v, back, t);
            else if (machine_here(t)) { if (!is_machine(t)) { bits(L_CHIP, e.pos, back, 1.1f, many(6), 1, 4.5f, .008f, .026f, {.52f, .39f, .25f}, floor); dust_puff(e.pos + back * .12f, back * .6f, .05f, .24f, .5f, {.56f, .47f, .36f}, .34f); }      /* cardboard */ sparks(e.pos, back, .8f, many(9), 1.5f, 8, 22, floor, .35f); glint(e.pos, .2f, 14, .05f); lamp(e.pos + back * .1f, {.85f, .9f, 1.f}, 1.5f, 3, .06f); bits(L_CHIP, e.pos, back, .8f, many(3), 1, 4, .005f, .016f, {.12f, .12f, .13f}, floor); }
            else if (e.type == Ev::BloodHit) hurt_person(s, v, e.pos, dir, e.f, (HitPart)std::clamp<int>(e.b, 0, (int)HIT_LEG), slam_of(blows.add(s, e, now)) * (e.b == HIT_LEG ? .5f : 1.f));
            else if (e.type == Ev::ArmorHit) { const f32 slam = slam_of(blows.add(s, e, now)); slam_off(e.pos, e.pos + dir * .3f, dir, slam, floor); if (slam > 0) bits(L_CHIP, e.pos, back, 1.1f, many(8 * slam), 1.5f, 6.f, .006f, .018f, {.20f, .20f, .21f}, floor); sparks(e.pos, back, .8f, many(6), 1.5f, 7, 20, floor, .28f, .010f); glint(e.pos + back * .12f, rng.range(.13f, .2f), 13, .05f); dust_puff(e.pos + back * .17f, back * .7f, .06f, .26f, .5f, {.60f, .58f, .55f}, .42f); bits(L_CHIP, e.pos, back, .8f, many(2), 1, 3.5f, .005f, .013f, {.35f, .35f, .36f}, floor); }
            else { sparks(e.pos, normalize(back + any_dir() * .3f), .9f, many(8), 2, 9, 22, floor, .3f); glint(e.pos + back * .02f, rng.range(.16f, .26f), 15, .05f); lamp(e.pos + back * .1f, {1, .8f, .55f}, 1.2f, 2.5f, .05f); bits(L_GLASS, e.pos, back, .8f, many(4), 1, 3.5f, .005f, .014f, {1, 1, 1}, floor); }
            break; }
        case Ev::Kill: {
            const EnemyType t = (EnemyType)(e.c & 255); const f32 floor = floor_below(s, e.pos);
            if (machine_here(t)) { if (!is_machine(t)) bits(L_CHIP, e.pos, {0, 1, 0}, 1.6f, many(22), 1.2f, 5.f, .012f, .045f, {.52f, .39f, .25f}, floor); electric(e.pos, 1.2f, 4, floor); smoke_puff(e.pos, {0, .5f, 0}, .2f, .9f, 1.6f, {.16f, .16f, .17f}, .40f); }
            else if (const Under u = under_grate(s, e.pos); u.open && u.grate > floor - .3f) {      // he falls on a grating: dust comes down below him, and what runs out of him
                Bleed& b = bleeds[(size_t)bleed_next]; bleed_next = (bleed_next + 1) % (int)bleeds.size(); b = {}; b.grate = u.grate; b.left = t == EnemyType::Dog ? 5.f : 9.f; b.next = .9f; const vec3 fall = normalize(vec3{e.dir.x, 0, e.dir.z} + vec3{0, 0, 1e-4f}); for (vec3& q : b.spot) { q = {e.pos.x + fall.x * rng.range(.1f, .8f) + rng.signed1() * .18f, 0, e.pos.z + fall.z * rng.range(.1f, .8f) + rng.signed1() * .18f}; q.y = falls_to(s, {q.x, u.grate + .1f, q.z}); }
                for (int i = many(16); i > 0; i--) runs_out({e.pos.x + fall.x * rng.range(-.3f, 1.3f) + rng.signed1() * .32f, u.grate - .07f, e.pos.z + fall.z * rng.range(-.3f, 1.3f) + rng.signed1() * .32f}, u.floor, {.46f, .43f, .40f}, {}, .50f + rng.f01() * .35f, 1.15f);
            }
            else if (t != EnemyType::Dog && !wet_here(s, e.pos)) for (int i = 0; i < 4; i++) dust_puff({e.pos.x + rng.signed1() * .35f, floor + .05f, e.pos.z + rng.signed1() * .35f}, {rng.signed1() * .6f, .08f, rng.signed1() * .6f}, .12f, .55f, .9f, {.44f, .42f, .39f}, .17f, .55f + rng.f01() * .25f);       // a body and a gun come down
            break; }
        case Ev::PlayerHurt: if (e.a != v.me && e.a >= 0 && e.a < SIM_PLAYERS) hurt_person(s, v, s.players[e.a].body.pos + vec3{0, 1.2f, 0}, -normalize(e.dir), 20, HIT_BODY); break;
        case Ev::DogBite: hurt_person(s, v, e.pos, {0, .6f, 0}, 10, HIT_BODY); break;
        case Ev::ShieldBlock: if (e.a >= 0 && e.a < SIM_PLAYERS) shield_block(s, v, e); break;
        case Ev::ShieldBreak: if (e.a >= 0 && e.a < SIM_PLAYERS && !twice(7000 + (u32)e.a, e.pos, 1)) shield_break(s, v, e); break;
        case Ev::PlateBreak: if (e.a >= 0 && e.a < SIM_PLAYERS && e.a != v.me) { vec3 p = s.players[e.a].body.pos + vec3{0, 1.2f, 0}; dust_puff(p, {}, .15f, .6f, .7f, {.55f, .55f, .56f}, .4f); bits(L_CHIP, p, {0, .5f, 0}, 1.2f, many(7), 1, 4, .008f, .024f, {.45f, .46f, .48f}, floor_below(s, p)); } break;
        case Ev::Footstep: if (e.f > .3f && (e.c == (u32)Surface::Water || wet_here(s, e.pos + vec3{0, .3f, 0}))) water_hit(e.pos + vec3{0, .01f, 0}, .10f + .12f * e.f, many(3 * e.f), e.pos.y); break;
        case Ev::Land: if (e.f > 2.5f && e.pos.y > 1.f) for (int i = 0; i < 3; i++) { const f32 a = rng.f01() * TAU; tread_dust(s, v, e.pos + vec3{std::cos(a) * .15f, 0, std::sin(a) * .15f}, {std::cos(a), 0, std::sin(a)}, 1.6f); }
            if (e.f > 3.5f) { const f32 k = std::min(1.f, e.f / 9.f); if (wet_here(s, e.pos + vec3{0, .3f, 0})) water_hit(e.pos, .35f * k + .1f, many(9 * k), e.pos.y); else for (int i = many(6 * k); i > 0; i--) { vec3 o = any_dir(); o.y = 0; dust_puff(e.pos + vec3{0, .05f, 0}, o * 1.4f, .1f, .5f, .8f, {.46f, .44f, .41f}, .16f * k); } } break;
        case Ev::Slide: { vec3 dir = normalize(vec3{e.dir.x, 0, e.dir.z}); const bool wet = wet_here(s, e.pos + vec3{0, .3f, 0}); for (int i = 0; i < 8; i++) { const f32 t = (f32)i * .07f; vec3 p = e.pos + dir * (t * 5.5f) + vec3{rng.signed1() * .15f, .05f, rng.signed1() * .15f}; if (wet) { for (int k = 0; k < 3; k++) emit({.look = L_WATER_DROP, .pos = p, .vel = cone(vec3{0, .8f, 0} + dir, .8f) * rng.range(1.f, 3.f), .life = .4f, .s0 = .012f, .s1 = .006f, .col = WET, .grav = 9.8f, .floor = e.pos.y, .delay = t}); dust_puff(p, dir * .8f, .08f, .4f, .5f, {.8f, .84f, .88f}, .22f, t, 1.5f); } else dust_puff(p, dir * .6f, .1f, .55f, .9f, {.46f, .44f, .41f}, .15f, t); } break; }
        case Ev::LightPop: { const vec3 at = fx::surface_lamp(e.pos, 14.f) - vec3{0, .06f, 0}; const f32 floor = floor_below(s, at - vec3{0, .2f, 0}); lamp(at - vec3{0, .3f, 0}, {.75f, .88f, 1.f}, 60, 14, .12f); glint(at, .9f, 12, .08f); sparks(at, {0, -.5f, 0}, 1.f, many(24), .6f, 4.2f, 24, floor, 1.5f, .012f); bits(L_GLASS, at, {0, -.4f, 0}, 1.1f, many(14), .5f, 2.2f, .008f, .03f, {1, 1, 1}, floor, 2.f, .1f); smoke_puff(at - vec3{0, .1f, 0}, {0, -.1f, 0}, .1f, .6f, 1.6f, {.45f, .45f, .46f}, .22f, .04f); break; }
        case Ev::SkylightBreak: if (!twice(2, e.pos, 2)) {
            // The whole field of glass comes down, first where the boots come through, a moment later everywhere. Its edge lies 1.4 m outside of the ropes.
            f32 hx = 1.5f, hz = 1.5f; if (s.map) for (const Marker& m : s.map->markers) if (m.kind == "rope_spawn" && (int)std::lround(m.b) == e.a) { hx = clampf(std::fabs(m.pos.x - e.pos.x) + 1.4f, hx, 6.f); hz = clampf(std::fabs(m.pos.z - e.pos.z) + 1.4f, hz, 6.f); }
            for (int i = many(150.f + 26.f * hx * hz); i > 0; i--) {                              // first a shower, then single pieces that hung on for a moment
                const vec3 p = e.pos + vec3{rng.signed1() * hx, rng.signed1() * .1f, rng.signed1() * hz}, vel{rng.signed1() * .8f, rng.range(-2.6f, 0.f), rng.signed1() * .8f}; const f32 size = i % 4 ? rng.range(.016f, .080f) : rng.range(.10f, .34f);
                // What lies where it comes to rest after a last hop: the floor, a shelf, the roof of a counter. Beside an edge the way down changes the place, so it is looked up twice and the lower one counts.
                auto rest = [&](f32 floor) { const f32 speed = std::sqrt(vel.y * vel.y + 19.6f * std::max(0.f, p.y - floor)), t = (vel.y + speed) / 9.8f + speed * .027f; const vec3 q = p + vec3{vel.x * t, -.5f, vel.z * t}; return std::min(rests_on(s, q, size), rests_on(s, q + vec3{vel.x, 0, vel.z} * .07f, size)); };
                const f32 first = rest(rests_on(s, p - vec3{0, .5f, 0}, size)), floor = std::min(first, rest(first));
                shard(s, p, vel, size, floor, dist(p, e.pos) * .06f + rng.f01() * rng.f01() * (i % 5 ? .35f : 1.3f));
                if (i % 26 == 0) dust_puff({p.x, floor + .1f, p.z}, any_dir() * 1.2f, .3f, 1.4f, 1.6f, {.6f, .62f, .64f}, .22f, std::sqrt(2.f * std::max(0.f, p.y - floor) / 9.8f) + rng.f01() * .3f);
            }
            camera_shake(clampf(.5f - dist(e.pos, v.eye) / 30.f, 0, .4f), .35f); } break;
        case Ev::RopeDrop: if (wash_n < (int)washes.size()) washes[(size_t)wash_n++] = {{e.pos.x, floor_below(s, e.pos - vec3{0, .5f, 0}), e.pos.z}, 0, 6.5f, .2f}; break;
        case Ev::DoorOpen: if (e.f > .5f && e.a >= 0 && e.a < s.door_count && !twice(3000 + (u32)e.a, e.pos, 1)) {
            const DoorState& d = s.doors[e.a]; const quat q = quat_yaw(d.yaw); if (d.kind != DOOR_STEEL) break;
            // years of dust let go of the frame: veils that run down in the opening, a haze that the leaves drag along with them, and what lay on the floor
            const vec3 side = rotate(q, {1, 0, 0}), in = normalize(rotate(q, {0, 0, e.b ? 1.f : -1.f}));
            for (int i = many(15); i > 0; i--) { const f32 len = rng.range(.5f, 1.7f), w = rng.range(.12f, .40f); emit({.look = L_TRICKLE, .pos = d.pos + side * (rng.signed1() * d.width * .47f) + vec3{0, d.height + .03f - len * .5f, 0} + in * rng.range(0.f, .08f), .vel = in * rng.range(0.f, .12f), .life = rng.range(.6f, 1.5f), .s0 = w, .s1 = w, .col = {.52f, .49f, .45f, rng.range(.16f, .38f)}, .rot = 0, .f0 = rng.f01() * 2.f, .f1 = 7, .delay = rng.f01() * rng.f01() * .5f, .axis = {0, -len / w, 0}}); }
            for (int i = many(12); i > 0; i--) emit({.look = L_HAZE, .pos = d.pos + side * (rng.signed1() * d.width * .45f) + vec3{0, d.height * rng.range(.35f, .95f), 0}, .vel = in * rng.range(.6f, 2.2f) + side * (rng.signed1() * .4f) - vec3{0, .35f, 0}, .life = rng.range(1.2f, 2.4f), .s0 = .45f, .s1 = rng.range(1.1f, 1.9f), .col = {.47f, .445f, .41f, rng.range(.08f, .16f)}, .drag = 1.7f, .grav = .12f, .spin = rng.signed1() * .3f, .delay = rng.f01() * .15f});
            for (int i = many(7); i > 0; i--) dust_puff(d.pos + side * (rng.signed1() * d.width * .5f) + vec3{0, .08f, 0}, in * rng.range(1.f, 3.f) + side * (rng.signed1() * .6f), .14f, rng.range(.5f, .9f), rng.range(.8f, 1.4f), {.46f, .44f, .41f}, .17f, rng.f01() * .1f, .02f);
            bits(L_CHIP, d.pos + vec3{0, d.height, 0}, {0, -1, 0}, 1.f, many(8), .3f, 1.5f, .004f, .013f, {.5f, .48f, .45f}, d.pos.y); if (const f32 k = 1.f - dist(d.pos, v.eye) / 9.f; k > 0) camera_shake(.28f * k, .25f); } break;
        case Ev::CartHit: if (e.f > 2.5f) { const f32 floor = floor_below(s, e.pos + vec3{0, .1f, 0}); if (e.c == 0) sparks(e.pos, {0, .6f, 0}, 1.1f, many(std::min(18.f, e.f * 2.2f)), 1, 5, 18, floor, .4f); dust_puff({e.pos.x, floor + .08f, e.pos.z}, normalize(e.dir) * .5f, .15f, .6f, .8f, {.46f, .44f, .41f}, .18f); } break;
        case Ev::TankShot: camera_shake(clampf(.72f - dist(e.pos, v.eye) / 60.f, 0, .6f), .38f); break;             // its fire and its smoke are world_vehicles.cpp; what you feel of it is here
        case Ev::RoboKnocked: { const int i = enemy_index(s, e.a); if (!twice(9000u + (u32)(u16)e.a, e.pos, 1)) dog_down(s, e.pos, i < 0 || s.enemies[i].state != EState::Knocked); break; }                       // an enemy's dog waits to be switched on again, ours is lost
        case Ev::DroneDown: electric(e.pos + vec3{0, .3f, 0}, 1.1f, 5, floor_below(s, e.pos + vec3{0, .3f, 0})); smoke_puff(e.pos + vec3{0, .3f, 0}, {0, .6f, 0}, .15f, .8f, 1.8f, {.2f, .2f, .21f}, .35f); break;
        case Ev::RoboBoot: if (e.c < 2) electric(e.pos + vec3{0, .4f, 0}, .5f, 2, floor_below(s, e.pos + vec3{0, .3f, 0})); break;
        case Ev::SmokePop: for (int i = 0; i < 10; i++) { vec3 o = any_dir(); o.y = std::fabs(o.y) * .5f; smoke_puff(e.pos + vec3{0, .15f, 0}, o * rng.range(2.f, 5.f), .25f, 1.6f, rng.range(.9f, 1.5f), {.55f, .56f, .57f}, .5f, rng.f01() * .12f, .1f); } lamp(e.pos + vec3{0, .3f, 0}, {1, .8f, .6f}, 14, 6, .08f); break;
        default: break;
    }
}
void fx_sparks(vec3 pos, vec3 dir, int count) {
    know_sprites(); if (count <= 0 || length2(dir) < 1e-6f) return;
    dir = normalize(dir); count = std::min(count, 80); const f32 floor = world ? [&] { RayHit h = world->ray(pos + dir * .1f, {0, -1, 0}, 9.f, 0); return h.hit ? h.pos.y : pos.y - 9.f; }() : pos.y - 1.3f;
    for (int i = many(2.2f * (f32)count); i > 0; i--) { const f32 k = rng.f01(); emit({.look = L_SPARK, .pos = pos, .vel = cone(dir, .85f) * (.6f + 6.5f * k * k) + vec3{0, .6f, 0}, .life = rng.range(.35f, 1.5f), .s0 = rng.range(.007f, .013f), .s1 = .005f, .col = {24, 18, 11, 1}, .drag = .9f, .grav = 9.8f, .floor = floor, .bounce = .45f, .delay = rng.f01() * .10f}); }
    if (count < 5) return;
    for (int i = many(1.f + (f32)count * .16f); i > 0; i--) emit({.look = L_EMBER, .pos = pos, .vel = cone(dir, .6f) * rng.range(.4f, 1.8f), .life = rng.range(.9f, 1.9f), .s0 = rng.range(.016f, .024f), .s1 = .009f, .col = {17, 11, 5.5f, 1}, .drag = .3f, .grav = 9.8f, .floor = floor, .bounce = .30f, .delay = rng.f01() * .12f});       // drops of molten copper
    for (int i = count >= 12 ? 3 : 1; i > 0; i--) emit({.look = L_ELECTRIC, .pos = pos + dir * .03f + any_dir() * .05f, .life = rng.range(.03f, .07f), .s0 = rng.range(.14f, .34f), .s1 = .2f, .col = {9, 11, 14, 1}, .f0 = (f32)rng.irange(0, 3), .delay = i > 1 ? rng.f01() * .16f : 0.f});
    glint(pos + dir * .02f, .3f, 9, .05f); if (count >= 12) for (int i = 0; i < 3; i++) smoke_puff(pos + vec3{0, .05f, 0}, dir * .2f + vec3{0, .1f, 0}, .08f, .55f, rng.range(1.2f, 2.2f), {.4f, .4f, .41f}, .24f, .05f + .2f * (f32)i);
}
// A pallet or a box under the tracks of a tank: dust from its whole width, splinters of wood and board that fly low and stay lying for a while.
void fx_dust(vec3 middle, vec3 half, f32 amount) {
    know_sprites(); const f32 size = std::max(.2f, length(half)); const f32 floor = middle.y - half.y + .004f; auto inside = [&] { return middle + vec3{rng.signed1() * half.x, rng.range(-.8f, .6f) * half.y, rng.signed1() * half.z}; };
    for (int i = many(9.f * size * amount); i > 0; i--) { const vec3 p = inside(), out = normalize(vec3{p.x - middle.x, .25f, p.z - middle.z} + vec3{0, .01f, 0}); smoke_puff(p, out * rng.range(.5f, 1.9f), .18f, rng.range(.8f, 1.5f), rng.range(1.2f, 2.6f), {.56f, .50f, .43f}, .30f, rng.f01() * .12f, .15f); }
    for (int i = many(26.f * size * amount); i > 0; i--) { const f32 z = rng.range(.012f, .05f); emit({.look = rng.chance(.6f) ? L_WOOD : L_CHIP, .pos = inside(), .vel = cone({0, 1, 0}, 1.35f) * rng.range(1.2f, 4.6f), .life = rng.range(2.f, 5.f), .s0 = z, .s1 = z, .col = {.50f, .38f, .25f, 1}, .drag = .5f, .grav = 9.8f, .spin = rng.signed1() * 12.f, .floor = floor, .bounce = .28f, .f0 = (f32)rng.irange(0, 3)}); }
}
void fx_update(const Sim& s, const View& v, f32 dt) {
    own_ads = v.me >= 0 && v.me < SIM_PLAYERS ? s.players[v.me].ads : 0;
    know_sprites(); now = s.time; world = &s.world; constexpr f32 AMOUNT[4] = {.45f, .7f, 1.f, 1.2f}; density = AMOUNT[std::min<int>(gfx_settings().effects, 3)]; dt = clampf(dt, 0, .1f);
    { const Player& p = s.players[v.me]; const WeaponSlot& w = p.held(); own_aim = smooth01(p.ads); own_scope = gun_fx((int)w.id).has & GLASS || (w.attach & ATT_SCOPE) ? own_aim : 0.f; } sway_step(s, dt);
    for (Late& q : late) if (q.wait > 0 && (q.wait -= dt) <= 0) heavy_round(s, v, q.from, q.dir, q.reach, 2.5f);
    pool.step(dt); for (Lamp& l : lamps) l.age += dt; for (Shot& q : shots) q.age += dt; for (Ray& q : rays) q.age += dt; for (Last& l : last) l.t += dt;
    for (int i = 0; i < trace_n;) { Trace& t = traces[(size_t)i]; t.age += dt; if (t.age * t.speed - t.len > dist(t.a, t.b)) t = traces[(size_t)--trace_n]; else i++; }
    for (int i = 0; i < shell_n; i++) { Shell& c = shells[(size_t)i]; c.age += dt; if (c.body.resting && c.bounces > 90) continue;
        if (!c.body.resting && throw_step(c.body, s.world, dt, 12.f)) { c.bounces++; c.rate *= rng.range(.45f, .9f); c.axis = c.bounces > 1 ? vec3{0, rng.f01() < .5f ? 1.f : -1.f, 0} : any_dir(); if (c.kind != 3 && c.body.pos.y > 1.f && rng.f01() < (c.bounces == 1 ? .26f : .05f)) if (const RayHit h = s.world.ray(c.body.pos + vec3{0, .1f, 0}, {0, -1, 0}, .25f, 0); open_floor(h)) { c.body.pos.y = h.pos.y - (h.t_exit - h.t) - .02f; c.body.vel = c.body.vel * .4f; c.body.vel.y = -.8f; c.bounces = 0; c.rate = rng.range(12.f, 24.f); }      /* a narrow one slips between two bars and falls on */ if (length2(c.body.vel) < .04f) c.body.resting = true; } if (c.age > 5.f) c.body.resting = true;
        c.rot = normalize(quat_axis(c.axis, (c.body.resting ? 0.f : c.rate) * dt) * c.rot); if (c.bounces > 1 || c.body.resting) { vec3 f = rotate(c.rot, {0, 0, -1}); f.y = 0; if (length2(f) < 1e-4f) f = {1, 0, 0}; c.rot = nlerp(c.rot, quat_from_to(rotate(c.rot, {0, 0, -1}), normalize(f)) * c.rot, sat(dt * 18.f)); if (c.body.resting) c.bounces += 8; } }       /* it ends lying on its side */
    open_floors(s, v, dt); const vec3 fwd = rotate(v.rot, {0, 0, -1}), right = rotate(v.rot, {1, 0, 0}), up = rotate(v.rot, {0, 1, 0}); const bool new_tick = s.tick != last_tick; last_tick = s.tick;
    // a hot barrel smokes once it is quiet
    wisp_t -= dt; const bool wisp = wisp_t <= 0; if (wisp) wisp_t = .055f;
    for (int i = 0; i < SIM_PLAYERS; i++) { since_shot[i] += dt; barrel[i] = std::max(0.f, barrel[i] - dt * (since_shot[i] > .3f ? .42f : .10f)); if (vec3 p, d; wisp && s.players[i].alive() && barrel[i] > .32f && since_shot[i] > .14f && muzzle_of(s, v, false, i, p, d)) { if (mine(v, false, i)) p = gun_to_world(s, v, p); const WeaponSlot& held = s.players[i].held(); if (held.id == WeaponId::SpinCycle) { static const vec3 back = [] { vec3 a, b; quat q; const MeshId m = gfx_mesh("wpn_minigun"); return gfx_socket(m, "hot", a, q) && gfx_socket(m, "muzzle", b, q) ? a - b : vec3{}; }(); const bool own = mine(v, false, i); for (int k = 0; k < 2; k++) smoke_puff(p + rotate(quat_yaw_pitch_roll(yaw_from_dir(d), pitch_from_dir(d), 0), back) * rng.f01() + vec3{0, .02f, 0}, {rng.signed1() * .06f, rng.range(.30f, .50f) * (own ? .6f : 1.f), rng.signed1() * .06f}, own ? .022f : .03f, rng.range(.24f, .40f) * (own ? .5f : 1.f), rng.range(.9f, 1.6f), own ? vec3{.85f, .85f, .86f} : vec3{.66f, .66f, .67f}, (own ? .42f : .22f) * std::min(1.f, barrel[i])); }       /* its whole bundle of barrels smokes; in one's own hands in small dense wisps, because a wide veil so close to the eye is not seen at all */ emit({.look = L_SMOKE, .pos = p + d * .02f, .vel = s.players[i].body.vel * .5f + vec3{rng.signed1() * .04f, .28f, rng.signed1() * .04f}, .life = rng.range(.7f, 1.1f), .s0 = .018f, .s1 = .15f, .col = {.55f, .55f, .55f, .11f * std::min(1.f, barrel[i])}, .drag = .6f, .grav = -.18f, .spin = rng.signed1(), .f0 = 6, .f1 = 31}); } }
    for (int i = 0; i < SIM_PLAYERS; i++) { const Player& p = s.players[i]; Board& b = boards[(size_t)i]; const f32 left = p.active && p.stance != Stance::Dead ? sat(p.shield / SHIELD_HP) : 0.f; if (left <= 0 || left > b.left + .02f) b.n = b.next = 0; b.left = left; for (Dent& d : b.dents) d.age += dt; }       // a new one has no marks
    // things that fly: smoke behind a rocket, a cyan thread behind a dart
    for (int i = 0; i < MAX_PROJECTILES; i++) {
        const Projectile& p = s.projectiles[i]; Fly& f = flies[(size_t)i]; f.tail = {}; if (p.kind == ProjKind::None) { f.id = 0; continue; }
        const bool rocket = p.kind == ProjKind::Rocket || p.kind == ProjKind::SmallRocket, big = p.kind == ProjKind::Rocket; if (p.kind == ProjKind::Dart && !p.stuck && length2(p.body.vel) > 1.f) f.tail = p.body.pos - normalize(p.body.vel) * .16f;
        if (f.id != p.id || dist(f.pos, p.body.pos) > 8.f) { f = {}; f.id = p.id; f.pos = p.body.pos; f.kind = p.kind; f.dir = normalize(p.body.vel); f.at.push(s.tick, p.body.pos); continue; } f.at.push(s.tick, p.body.pos); if (length2(p.body.vel) > 1.f) f.dir = normalize(p.body.vel);
        const f32 step = rocket ? (big ? .34f : .40f) : p.kind == ProjKind::Dart ? .40f : p.kind == ProjKind::SmokeCan ? .35f : p.kind == ProjKind::Frag ? .5f : 0.f; if (step <= 0 || p.stuck) { f.pos = p.body.pos; continue; }
        for (int k = 0; k < 24 && dist(f.pos, p.body.pos) > step; k++) { f.pos += normalize(p.body.pos - f.pos) * step;
            if (p.kind == ProjKind::Dart) { const vec3 d = normalize(p.body.vel); if (length2(d) > .5f) emit({.look = L_THREAD, .pos = f.pos - d * (step * .5f), .life = .34f, .s0 = .036f, .s1 = .018f, .col = {.55f, 2.3f, 2.6f, 1}, .rot = 0, .axis = d * (step * 1.9f / .036f)}); if (rng.f01() < .4f) emit({.look = L_EMBER, .pos = f.pos, .vel = any_dir() * .5f, .life = .5f, .s0 = .010f, .s1 = .003f, .col = {3, 11, 12, 1}, .drag = 2, .grav = 1.5f}); }
            else if (rocket) {                              // Smoke that opens like a cone. Whoever fired looks along it: close to him it is thin and small, so that it never hides what he shoots at
                const f32 d = dist(f.pos, v.eye), k = p.owner == v.me && !v.third_person ? sat((d - 1.8f) / 9.f) : 1.f; if (k <= 0) continue; vec3 o = any_dir(); o = o - f.dir * dot(o, f.dir);
                smoke_puff(f.pos - f.dir * (big ? .30f : .16f), o * (big ? .42f : .26f) + f.dir * 1.6f, big ? .09f : .05f, (big ? rng.range(.55f, .85f) : rng.range(.28f, .42f)) * (.45f + .55f * k), (big ? rng.range(1.3f, 2.1f) : rng.range(.7f, 1.1f)) * (.5f + .5f * k), {.50f, .49f, .475f}, (big ? .46f : .34f) * (.45f + .55f * k), 0, .16f);
                if (rng.f01() < (big ? .55f : .3f)) emit({.look = L_EMBER, .pos = f.pos - f.dir * .3f, .vel = o * 1.2f - f.dir * rng.range(1.f, 5.f), .life = rng.range(.18f, .5f), .s0 = big ? .014f : .010f, .s1 = .004f, .col = {18, 10, 4.5f, 1}, .drag = 2.f, .grav = 5.f});
            }
            else smoke_puff(f.pos, any_dir() * .1f, .03f, p.kind == ProjKind::Frag ? .12f : .4f, .5f, {.5f, .5f, .5f}, p.kind == ProjKind::Frag ? .10f : .3f); }
    }
    // rain: small crowns where drops hit the ground around you (the falling drops and the rings in the puddles are the renderer's)
    if (s.rain > .05f && (rain_t += dt * 900.f * s.rain * density) >= 1.f) for (int k = 0; rain_t >= 1.f; k++) {
        rain_t -= 1.f; if (k >= 40) continue;
        const f32 a = rng.f01() * TAU, r = std::pow(rng.f01(), .7f) * 9.f; vec3 p{v.eye.x + fwd.x * 3.f + std::cos(a) * r, v.eye.y + .3f, v.eye.z + fwd.z * 3.f + std::sin(a) * r}; if (!world_under_sky(s, p)) continue;
        if (RayHit h = s.world.ray(p + vec3{0, 3.f, 0}, {0, -1, 0}, 9.f, 0); h.hit) { const f32 w = rng.range(.06f, .14f); emit({.look = L_SPLASH, .pos = h.pos + vec3{0, w * .30f, 0}, .life = rng.range(.13f, .20f), .s0 = w, .s1 = w, .col = {1.2f, 1.25f, 1.3f, .62f}, .rot = 0, .f0 = 2.5f, .f1 = 15}); }
    }
    outside = world_under_sky(s, v.eye); cloud_n = 0; for (const SmokeCloud& c : s.smokes) if (c.radius > 0) clouds[(size_t)cloud_n++] = {c.pos, c.t, c.life, c.radius, c.gas};
    if (s.map) fx::surface_load(*s.map);
    if (const auto gone = sim_panes_gone(s); gone.size() == told) told_t = 0; else if ((told_t += dt) > .7f) {                      // joined late, or an event got lost: as in world_glass.cpp the pane at eye height is the one that is missing
        told = gone.size(); told_t = 0; for (const i32 b : gone) { fx::Pane* pick = nullptr; bool known = false; f32 best = 1e9f; const vec3 c = s.world.statics[(size_t)b].center, mid{c.x, 1.6f, c.z}; for (fx::Pane& p : fx::surface_panes()) if (p.solid == b) { known |= p.gone; if (const f32 d = dist(vmin(vmax(mid, p.box.lo), p.box.hi), mid); d < best) { best = d; pick = &p; } } if (!known && pick) pick->gone = true; }
    }
    if (s.map && leaks_of != s.map) { leaks_of = s.map; leaks.clear(); for (const Marker* m : s.map->find("leak")) leaks.push_back({m->pos, std::max(.1f, m->a), std::max(.1f, m->b), floor_below(s, m->pos - vec3{0, .3f, 0}), rng.f01()}); }
    for (Leak& l : leaks) if (s.rain > .05f && dist_xz(l.pos, v.eye) < 24.f && (l.next -= dt) <= 0) {
        l.next = rng.range(.010f, .060f) / (.4f + s.rain) / density; const int spot = rng.irange(0, 9); vec3 p{l.pos.x + rng.signed1() * l.hx, std::max(l.pos.y, l.floor + 2.5f), l.pos.z + rng.signed1() * l.hz};       // seven places at the edge of the frame where the water gathers and falls in chains, the rest comes from anywhere
        if (spot < 7) { const u32 h = (u32)(&l - leaks.data()) * 64u + (u32)spot * 4u; const f32 a = hash01(h + 1) * 2 - 1, side = hash01(h + 2) < .5f ? -1.f : 1.f; if (hash01(h + 3) < .5f) { p.x = l.pos.x + a * l.hx; p.z = l.pos.z + side * l.hz; } else { p.x = l.pos.x + side * l.hx; p.z = l.pos.z + a * l.hz; } p.x += rng.signed1() * .012f; p.z += rng.signed1() * .012f; }
        const f32 fall = std::sqrt(2.f * (p.y - l.floor) / 9.8f), w = rng.range(.008f, .013f); emit({.look = L_WATER_DROP, .pos = p, .life = fall, .s0 = w, .s1 = w, .col = {3.4f, 3.5f, 3.6f, .9f}, .grav = 9.8f}); emit({.look = L_SPLASH, .pos = {p.x, l.floor + .06f, p.z}, .life = .24f, .s0 = .20f, .s1 = .20f, .col = {2.f, 2.1f, 2.2f, .85f}, .rot = 0, .f1 = 15, .delay = fall});
    }
    // wind of a helicopter over an open skylight: dust rolls away from the middle, paper flies up
    for (int i = 0; i < wash_n;) {
        Wash& w = washes[(size_t)i]; w.age += dt; if (w.age > w.life) { w = washes[(size_t)--wash_n]; continue; } i++; if (dist(w.pos, v.eye) > 40.f || (w.next -= dt) > 0) continue;
        w.next = .030f / density; const f32 a = rng.f01() * TAU, k = sat(w.age / .8f) * sat((w.life - w.age) / 1.5f); const vec3 o{std::cos(a), 0, std::sin(a)}; const bool wet = wet_here(s, w.pos + vec3{0, .5f, 0});
        emit({.look = L_FALL, .pos = w.pos + o * rng.range(.5f, 1.6f) + vec3{0, .16f, 0}, .vel = o * rng.range(4.f, 8.5f) + vec3{0, .25f, 0}, .life = rng.range(1.f, 1.9f), .s0 = .35f, .s1 = rng.range(1.3f, 2.2f), .col = wet ? vec4{1.5f, 1.56f, 1.64f, .24f * k} : vec4{.90f, .86f, .79f, .36f * k}, .drag = 2.2f, .grav = -.10f, .spin = rng.signed1() * .6f, .floor = w.pos.y + .1f, .f0 = rng.range(4.f, 10.f), .f1 = 31});
        if (rng.f01() < .24f * k) emit({.look = L_PAPER, .pos = w.pos + o * rng.range(.5f, 2.5f) + vec3{0, .05f, 0}, .vel = o * rng.range(1.f, 3.4f) + vec3{0, rng.range(1.4f, 4.2f), 0}, .life = rng.range(2.f, 3.4f), .s0 = rng.range(.05f, .20f), .s1 = .12f, .col = {1.25f, 1.2f, 1.12f, 1}, .drag = 1.5f, .grav = 1.8f, .spin = rng.signed1() * 7.f, .floor = w.pos.y + .01f, .f0 = (f32)rng.irange(0, 3)});
    }
    if (new_tick && s.rain > .08f) for (int i = 0; i < MAX_ENEMIES; i++) {       // running through the rain: dogs throw up spray with every jump, people a little
        const Enemy& e = s.enemies[i]; if (!e.alive() || e.type == EnemyType::Drone || is_vehicle(e.type) || e.type == EnemyType::Sentry || dist(e.pos, v.eye) > 24.f) continue; const f32 sp = length(vec3{e.vel.x, 0, e.vel.z}); const bool dog = e.type == EnemyType::Dog || e.type == EnemyType::RoboDog; if (sp < 2.2f || (s.tick + (u32)i * 7) % (dog ? 13 : 21) || !world_under_sky(s, e.pos + vec3{0, .5f, 0})) continue;
        const vec3 back = normalize(-e.vel); water_hit(e.pos + vec3{rng.signed1() * .12f, .01f, rng.signed1() * .12f}, dog ? .17f : .14f, 1, e.pos.y); if (dog) { drops(e.pos + vec3{0, .05f, 0}, normalize(back + vec3{0, .7f, 0}), .5f, many(8), 1.5f, 4.2f, e.pos.y); dust_puff(e.pos + vec3{0, .12f, 0}, back * 1.2f + vec3{0, .5f, 0}, .12f, .55f, .55f, {.78f, .82f, .86f}, .20f, 0, 2.f); }
    }
    // the cars in the lot that never got away: their engines run, and it is a cold night
    if ((pipe_t += dt) > .12f) { pipe_t = 0; const auto pipes = fx::surface_exhausts(); for (size_t i = 0; i + 1 < pipes.size(); i += 2) if (dist(pipes[i], v.eye) < 36.f) emit({.look = L_SMOKE, .pos = pipes[i], .vel = pipes[i + 1] * rng.range(.5f, 1.f) + vec3{.12f, .05f, .04f}, .life = rng.range(1.3f, 2.4f), .s0 = .07f, .s1 = rng.range(.6f, .95f), .col = {.80f, .82f, .85f, .20f * rng.range(.5f, 1.f)}, .drag = 1.3f, .grav = -.32f, .spin = rng.signed1() * .3f, .f0 = 3, .f1 = 30}); }
    // a page of an ad blows across the lot now and then, unless the rain nails it down
    if (outside && s.rain < .3f && (litter_t -= dt) <= 0) {
        litter_t = rng.range(.7f, 2.2f); const f32 a = rng.f01() * TAU, r = rng.range(4.f, 13.f); vec3 p{v.eye.x + std::cos(a) * r - 3.f, v.eye.y + .5f, v.eye.z + std::sin(a) * r - 1.f}; if (world_under_sky(s, p)) if (RayHit h = s.world.ray(p, {0, -1, 0}, 6.f, 0); h.hit)
            emit({.look = L_PAPER, .pos = h.pos + vec3{0, .1f, 0}, .vel = {rng.range(1.4f, 2.6f), rng.range(.6f, 1.5f), rng.range(.3f, 1.f)}, .life = rng.range(4.f, 6.5f), .s0 = rng.range(.14f, .28f), .s1 = .20f, .col = {1.25f, 1.2f, 1.12f, 1}, .drag = .12f, .grav = 1.5f, .spin = rng.signed1() * 4.f, .floor = h.pos.y + .03f, .bounce = .75f, .f0 = (f32)rng.irange(0, 3)});
    }
    sight_n = 0; for (int i = 0; i < MAX_ENEMIES && sight_n < (int)sights.size(); i++) {
        const Enemy& e = s.enemies[i]; if (!e.alive() || !(e.flags & EF_LASER)) continue;
        const vec3 eye = e.pos + vec3{0, edef(e.type).height * (e.flags & EF_CROUCH ? .62f : .91f), 0}, dir = dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch); const RayHit h = s.world.ray(eye, dir, 120.f, COL_BLOCKS_BULLETS); f32 far = h.hit ? length(h.pos - eye) : 120.f;
        for (const Player& p : s.players) if (p.alive()) { const vec3 to = p.body.pos + vec3{0, p.eye * .74f, 0} - eye; const f32 l = dot(to, dir); if (l > 1.f && l - .2f < far && length(to - dir * l) < .32f) far = l - .2f; }
        sights[(size_t)sight_n++] = {i, eye, eye + dir * far, e.state_t};
    }
    // Rush Hour: the air streams past while you run
    if (const Player& p = s.players[v.me]; p.alive() && p.drink_t > 0 && !v.third_person) { const f32 sp = length(vec3{p.body.vel.x, 0, p.body.vel.z}); if (sp > 3.f && (rush_t += dt * 36.f * density) >= 1.f) { rush_t = 0; const f32 a = rng.f01() * TAU; const vec3 dir = normalize(vec3{p.body.vel.x, 0, p.body.vel.z}), o = right * std::cos(a) * 1.9f + up * std::sin(a) * 1.1f; emit({.look = L_STREAK, .pos = v.eye + fwd * rng.range(2.5f, 4.5f) + o, .vel = dir * -rng.range(6.f, 10.f), .life = .30f, .s0 = .011f, .s1 = .008f, .col = {1.0f, 1.2f, 1.45f, .60f}}); } }
}
// Clouds cost by the area they cover, one behind the other: two shells of a tank right before the eyes lay sixteen of them over the whole picture. When it gets too much, some of the big ones step back
// (always the same ones, softly) and the rest is a little thicker for it. One sees the same wall of dust, painted fewer times.
constexpr f32 COVER = 6.3f;                                 // so many pictures full of clouds may lie one behind the other
void fx_draw(const View& v, Scene& out) {
    know_sprites(); const vec3 fwd = rotate(v.rot, {0, 0, -1}); const Pool& p = pool; const size_t first = out.sprites.size(); out.sprites.resize(first + (size_t)p.n); Sprite* q = out.sprites.data() + first; const auto& f = p.v;
    const f32 pixel = 2.f * std::tan(v.fov_y * .5f) / 1080.f;                                   // how wide a pixel is one meter away
    // Smoke right in the beam of a torch would be a flat white wall. It is held back there, so that its billows stay visible, and the fire in it outshines it.
    struct Torch { vec3 at, dir; f32 power, outer, scale; }; std::array<Torch, 8> torches; size_t torch_n = 0; for (const Light& l : out.lights) if (l.type == LightType::Spot && (l.flags & LIGHT_SOFT_NEAR) && torch_n < torches.size()) torches[torch_n++] = {l.pos, l.dir, l.intensity, l.cos_outer, 1.f / std::max(.01f, l.cos_inner - l.cos_outer)};
    auto held_back = [&](vec3 at, f32 size) { f32 e = 0; for (size_t i = 0; i < torch_n; i++) { const Torch& t = torches[i]; const vec3 d = at - t.at; const f32 d2 = dot(d, d) + .01f, k = sat((dot(d, t.dir) / std::sqrt(d2) - t.outer) * t.scale); e += t.power * k * k / (d2 + 200.f); } return 1.f - .70f * sat(e * .5f) * sat((size - .35f) * 2.f); };
    static std::vector<std::pair<u32, f32>> big; big.clear(); f32 cover = 0; const vec3 sideways = rotate(v.rot, {1, 0, 0}), upward = rotate(v.rot, {0, 1, 0}); const f32 tall = 1.f / std::tan(v.fov_y * .5f);
    for (int i = 0; i < p.n; i++) {
        const f32 age = f[AGE][i]; if (age < 0) continue;
        const vec3 pos{f[PX][i], f[PY][i], f[PZ][i]}; if (dot(pos - v.eye, fwd) < -1.f - f[S1][i]) continue;
        const LookDef& L = LOOK[p.look[i]]; const f32 t = age * f[RATE][i]; f32 a = f[CA][i]; if (t < L.in) a *= t / L.in; if (t > L.out) a *= 1.f - smooth01((t - L.out) / (1.f - L.out)); if (a < .004f) continue;
        const f32 e = 1.f - t, g = L.grow == 0 ? t : L.grow == 1 ? 1.f - e * e : 1.f - e * e * e * e; Sprite& o = *q++; o = {}; o.pos = pos; o.size = lerpf(f[S0][i], f[S1][i], g); o.color = {f[CR][i], f[CG][i], f[CB][i], a}; o.rot = f[ROT][i]; o.frame = L.plays ? lerpf(f[F0][i], f[F1][i], t) : f[F0][i]; o.tex = spr[L.spr]; o.flags = L.flags;
        if (L.cools) { o.color.y *= .35f + .65f * e; o.color.z *= e * e; if (const f32 least = 3.2f * pixel * dot(pos - v.eye, fwd); o.size < least) { o.color.w *= std::sqrt(o.size / least); o.size = least; } }                                                                                                                                       // white-hot, orange, red
        if (L.stretch > 0) { const vec3 vel{f[VX][i], f[VY][i], f[VZ][i]}; const f32 sp = length(vel); o.flags |= SPRITE_STRETCH; o.axis = sp > .01f ? vel * (1.f / sp) : vec3{0, 1, 0}; o.stretch = std::max(1.f, sp * L.stretch / o.size); o.rot = 0; } else { o.axis = {f[AX][i], f[AY][i], f[AZ][i]}; o.stretch = length(o.axis); }                                                                                       // how long the axis is = how many times longer than wide
        if (o.size > .45f && (L.flags & (SPRITE_LIT | SPRITE_FLAT)) == SPRITE_LIT) if (const f32 gap = length(pos - v.eye) - o.size * .28f; gap < .9f) { o.color.w *= sat(gap / .9f); if (o.color.w < .01f) { q--; continue; } }                      // a cloud in your face hides everything and costs the most: it opens before it gets there
        if (p.look[i] >= L_CHIP && p.look[i] <= L_FEATHER) { const f32 near = length(pos - v.eye); if (near < .8f) o.color.w *= sat((near - .35f) * 2.3f); }                                                                      // nothing solid sails right past the eye
        if ((p.look[i] == L_CHIP || p.look[i] == L_GLASS || p.look[i] == L_WOOD) && f[S0][i] > .040f) {      // big pieces are flat: they turn over and over in the air and come to rest lying down
            const f32 rest = f[PY][i] - f[FLOOR][i] < .004f && std::fabs(f[VY][i]) < .8f ? 1.f : 0.f, turn = f[ROT][i] * .9f, a0 = f[S0][i] * 7919.f; const vec3 u{std::cos(a0), 0, std::sin(a0)}; o.flags |= SPRITE_FLAT; o.axis = rest > 0 ? vec3{0, 1, 0} : normalize(vec3{0, 1, 0} * std::cos(turn) + u * std::sin(turn)); if (rest > 0) o.pos.y -= o.size * .2f - .006f;
        }
        if (L.heat > 0) { const f32 hot = sat(1.f - age / 1.6f), h2 = hot * hot; o.heat = L.heat * 11.f * h2 * h2 * hot; }        // all of a fire cools by the same clock: a small flame with a short life would otherwise go dark in front of the big ones. It gets dimmer, not redder: the color sits in the picture
        if (torch_n && o.size > .35f && (L.flags & (SPRITE_LIT | SPRITE_ADDITIVE)) == SPRITE_LIT) { const f32 k = held_back(pos, o.size); o.color.x *= k; o.color.y *= k; o.color.z *= k; }
        if (o.size > .45f && (L.flags & (SPRITE_LIT | SPRITE_FLAT | SPRITE_ADDITIVE)) == SPRITE_LIT) {       // the part of the picture it covers
            const vec3 to = pos - v.eye; const f32 k = tall / std::max(.35f, dot(to, fwd)), r = o.size * .5f * k * std::sqrt(std::max(1.f, o.stretch)), x = dot(to, sideways) * k, y = dot(to, upward) * k; constexpr f32 WIDE = 1.78f;
            const f32 part = std::max(0.f, std::min(x + r, WIDE) - std::max(x - r, -WIDE)) * std::max(0.f, std::min(y + r, 1.f) - std::max(y - r, -1.f)) / (4.f * WIDE); if (part > .02f) { cover += part; const f32 key = f[S1][i] * 7919.f + f[RATE][i] * 104729.f; big.push_back({(u32)(&o - out.sprites.data()), key - std::floor(key)}); }
        }
    }
    out.sprites.resize((size_t)(q - out.sprites.data()));
    const f32 room = COVER * clampf(density, .55f, 1.f), shown = cover > room ? room / cover : 1.1f, passed = clampf((f32)(now - clouds_at), 0.f, .1f); clouds_at = now; clouds_shown = shown < clouds_shown ? std::max(shown, clouds_shown - 9.f * passed) : std::min(shown, clouds_shown + 1.2f * passed);
    if (clouds_shown < 1.06f) {
        for (const auto& [at, key] : big) { Sprite& o = out.sprites[at]; const f32 stays = sat((clouds_shown - key) / .12f + .5f); o.color.w = (1.f - std::pow(1.f - std::min(o.color.w, .98f), 1.f / std::max(.25f, std::min(1.f, clouds_shown)))) * stays; }
        std::erase_if(out.sprites, [](const Sprite& o) { return o.color.w <= 0; });
    }
    // Glass that tumbles: for a few hundredths of a second a face stands just right and throws the light of a lamp into the eye
    for (int i = 0; i < p.n; i++) if (p.look[i] == L_GLASS && f[AGE][i] > 0 && f[AGE][i] * f[RATE][i] < .85f && std::fabs(f[SPIN][i]) > .5f) {
        f32 k = std::cos(f[ROT][i] * 1.7f + f[S0][i] * 9000.f); if (k < .80f) continue; k = (k - .80f) * 5.f; const vec3 pos{f[PX][i], f[PY][i], f[PZ][i]}; const f32 z = dot(pos - v.eye, fwd); if (z < .4f) continue;
        Sprite o; o.pos = pos; o.size = std::max(.030f + std::min(f[S0][i], .05f) * .5f, 6.f * pixel * z); o.color = {GLINT.x * k, GLINT.y * k, GLINT.z * k, 1}; o.rot = .4f; o.tex = spr[S_STAR]; o.flags = SPRITE_ADDITIVE | SPRITE_LIT; out.sprites.push_back(o);
    }
    auto sprite = [&](vec3 pos, f32 size, vec4 col, Spr k, u16 flags, f32 frame = 0, f32 rot = 0, vec3 axis = {0, 1, 0}, f32 stretch = 1) { Sprite o; o.pos = pos; o.size = size; o.color = col; o.rot = rot; o.frame = frame; o.tex = spr[k]; o.flags = flags; o.axis = axis; o.stretch = stretch; out.sprites.push_back(o); };
    auto light = [&](vec3 pos, vec3 col, f32 power, f32 radius, f32 ball) { Light l; l.pos = pos; l.color = col; l.intensity = power; l.radius = radius; l.source_radius = ball; out.lights.push_back(l); };
    for (const Lamp& l : lamps) if (l.age >= 0 && l.age < l.life) { const f32 k = 1.f - l.age / l.life; light(l.pos, l.color, l.power * k * k, l.radius, l.ball); }
    // Smoke that stands: big soft puffs in a dome that swells for two seconds and turns slowly. Whoever stands in it sees his hands and the next step, not the room.
    for (int i = 0; i < cloud_n; i++) {
        const Cloud& c = clouds[(size_t)i]; const f32 grow = 1.f - std::pow(1.f - sat(c.t / 2.4f), 3.f), there = sat(c.t / .3f) * smooth01(sat((c.life - c.t) / 3.5f)); if (there <= 0) continue;
        const u32 seed = (u32)(std::fabs(c.pos.x) * 97.f + std::fabs(c.pos.z) * 31.f) * 64u; const vec3 col = c.gas ? vec3{.52f, .60f, .40f} : vec3{.62f, .63f, .65f}; const int count = (int)(13.f * clampf(density, .82f, 1.25f));      // spread evenly like the seeds of a sunflower, plain dense ones in the middle and billows around them: thirteen hide more than twenty-six thrown at random and fill half as much of the screen
        for (int j = 0; j < count; j++) {
            const u32 h = seed + (u32)j * 7u; const f32 k = hash01(h), high = std::pow(((f32)j + .5f) / (f32)count, 1.25f) * .98f, ring = std::sqrt(1.f - high * high), wide = ring * (j % 3 ? lerpf(.5f, 1.f, hash01(h + 3)) : .3f), a = hash01(seed) * TAU + (f32)j * 2.39996f + (f32)now * .03f + .16f * std::sin((f32)now * .3f + k * 40.f), size = c.radius * lerpf(.90f, 1.12f, hash01(h + 4)) * lerpf(.22f, 1.f, grow);
            const vec3 p = c.pos + vec3{std::cos(a) * wide * .78f * c.radius, -.55f + high * c.radius * .62f + .12f * std::sin((f32)now * .4f + k * 40.f), std::sin(a) * wide * .78f * c.radius} * grow; const f32 d = dist(p, v.eye), near = sat((d - size * .30f) / (size * .34f)); if (near <= 0 || dot(p - v.eye, fwd) < -size * .5f) continue;
            const f32 lit = held_back(p, size); sprite(p, size, {col.x * lit, col.y * lit, col.z * lit, .95f * there * near}, j % 3 ? S_SMOKE : S_HAZE, LIT, j % 3 ? 9.f + 4.f * std::sin((f32)now * .17f + k * 50.f) : 0.f, k * TAU + (f32)now * (k < .5f ? .056f : -.045f));
        }
        // the inside: puffs two steps around the eye, each as thick as the smoke is deep in that direction
        const f32 per = 1.f / std::max(c.radius * grow, .1f); const vec3 unit{per, per / .68f, per}, o = (v.eye - c.pos - vec3{0, .35f, 0}) * unit; const f32 in = there * smooth01(sat((1.f - length(o)) * 3.f)); if (in <= .01f) continue;
        for (int j = 0; j < 21; j++) {
            const f32 high = j < 9 ? .02f : j < 18 ? .68f : 1.3f, a = j < 9 ? (f32)j * TAU / 9.f : j < 18 ? ((f32)j + .5f) * TAU / 9.f : (f32)j * TAU / 3.f; const vec3 d{std::cos(a) * std::cos(high), std::sin(high), std::sin(a) * std::cos(high)}; if (dot(d, fwd) < .05f) continue;
            const vec3 q = d * unit; const f32 A = dot(q, q), B = dot(o, q), way = (std::sqrt(std::max(0.f, B * B - A * (dot(o, o) - 1.f))) - B) / A, k = hash01(seed + 900u + (u32)j), far = lerpf(2.1f, 2.9f, k);
            const f32 lit = held_back(v.eye + d * far, far); sprite(v.eye + d * far, far * 1.75f, {col.x * lit, col.y * lit, col.z * lit, .95f * in * (1.f - std::exp(-way / 1.2f))}, S_HAZE, LIT, 0, k * TAU + (f32)now * (k < .5f ? .05f : -.04f) + (v.eye.x + v.eye.z) * .1f);
        }
    }
    // Specks of dust float in the still air of the store and show only where light falls on them: under lamps, in a flashlight beam
    if (!outside) {
        constexpr vec3 BOX{8.f, 4.2f, 8.f}; const int count = (int)(230.f * density); const f32 t = (f32)std::fmod(now, 4000.);
        for (int j = 0; j < count; j++) {
            const u32 h = 90001u + (u32)j * 5u; const f32 k = hash01(h + 3); vec3 q{hash01(h) + (t * .020f * (k - .4f) - v.eye.x) / BOX.x, hash01(h + 1) + (-t * .012f * (.4f + k) - v.eye.y) / BOX.y, hash01(h + 2) + (t * .017f * (.6f - k) - v.eye.z) / BOX.z}; q = {q.x - std::floor(q.x) - .5f, q.y - std::floor(q.y) - .5f, q.z - std::floor(q.z) - .5f};
            const vec3 o = q * BOX + vec3{.03f * std::sin(t * .7f + k * 60.f), .02f * std::sin(t * .5f + k * 90.f), 0}; const f32 d = length(o); if (d < .5f || dot(o, fwd) < 0) continue; const f32 edge = sat((.5f - std::max({std::fabs(q.x), std::fabs(q.y), std::fabs(q.z)})) * 8.f), real = lerpf(.0035f, .0090f, k * k), size = std::max(real, 3.4f * pixel * d), thin = std::min(1.f, 1.6f * real / size);
            sprite(v.eye + o, size, {2.6f, 2.5f, 2.3f, thin * edge * sat((d - .5f) * 2.f)}, S_GLOW, SPRITE_LIT);
        }
    }
    // Marks on the shields of the players, where these are drawn in this very frame. Friends and enemies see bare metal, whoever kneels behind it sees the board turn white from inside; the window gets a star on both sides.
    for (int i = 0; i < SIM_PLAYERS; i++) {
        Board& b = boards[(size_t)i]; const bool own = mine(v, false, i); if (own) { if (mat4 m; viewmodel_shield(m)) { b.at = m; b.seen = now; } else continue; } else if (const people::Person* who = people::person_shown(false, i); who && who->has_shield) { b.at = who->shield; b.seen = now; } else continue;
        const f32 away = dist(b.at.pos(), v.eye); if (away > 22.f) continue; const f32 fov = ui_env().gun_fov > 0 ? ui_env().gun_fov : lerpf(.93f, .72f, own_aim), squeeze = std::tan(fov * .5f) / std::tan(v.fov_y * .5f);
        for (int j = 0; j < b.n; j++) {
            const Dent& d = b.dents[(size_t)j]; vec3 n = normalize(mul_dir(b.at, board_out(d.x))); const bool outside = !own && dot(n, v.eye - mul_point(b.at, board_spot(d, true, 0))) > 0; if (!outside) n = -n; vec3 at = mul_point(b.at, board_spot(d, outside, .002f + .0006f * away)); f32 size = d.size; u16 fl = SPRITE_LIT | SPRITE_FLAT;
            if (own) { constexpr f32 FAR = 1.29f; vec3 q = rotate(conj(v.rot), at - v.eye), w = rotate(conj(v.rot), n); at = v.eye + rotate(v.rot, vec3{q.x * squeeze, q.y * squeeze, q.z} * FAR); n = normalize(rotate(v.rot, {w.x / squeeze, w.y / squeeze, w.z})); size *= squeeze * FAR; fl |= SPRITE_VIEWMODEL; }       // drawn like the board itself, see viewmodel_shield.cpp
            const f32 fresh = 1.f + 1.6f * sat(1.f - d.age / .22f); if (outside || d.glass) sprite(at, size, {1.05f * fresh, 1.05f * fresh, 1.08f * fresh, .95f}, d.pic, fl, (f32)d.frame, d.turn, n); else sprite(at, size * 1.35f, {1.5f * fresh, 1.5f * fresh, 1.45f * fresh, .80f}, S_CRACK, fl, 0, d.turn, n);
        }
    }
    // Muzzle flashes stay on the muzzle as it is drawn in this very frame. Two or three frames: bright, larger and weaker, gone. No wide soft glow around them: the renderer makes one, and the rim of such a picture shows in the dark.
    for (Shot& h : shots) {
        constexpr f32 LIFE = .050f; if (h.age > LIFE) continue;
        const GunFx& g = gun_fx(h.gun); const bool own = mine(v, h.foe, h.who), cyan = h.gun == (u8)WeaponId::DartBlaster, red = h.gun == (u8)WeaponId::RayGun; vec3 p2 = h.pos, d2; bool ok = false; if (own) ok = viewmodel_muzzle(p2, d2); else if (!h.foe && h.who >= 0 && h.who < SIM_PLAYERS) ok = characters_muzzle(false, h.who, p2, d2);
        if (ok) { h.pos = p2; if (h.side != 0) { const vec3 r = own ? rotate(v.rot, {1, 0, 0}) : normalize(cross(h.dir, vec3{0, 1, 0})); h.pos += r * h.side; } }
        const f32 t = h.age / LIFE, k = (1.f - t) * (1.f - t), grow = 1.f + .45f * t, z = h.size * (h.quiet ? .38f : 1.f) * (own ? .85f * lerpf(1.f, .70f, own_aim) * (g.has & RAPID ? .60f : 1.f) : 1.f), b = (own ? (h.quiet ? 1.8f : 4.6f) * lerpf(1.f, .72f, own_aim) * lerpf(1.f, .025f, own_scope) : h.quiet ? 3.f : 13.f) * k;       /* your own: so close to the eye that more would lay a pale veil over whoever you shoot at; aiming: smaller and weaker still */ const vec3 col = cyan ? vec3{.30f, .95f, 1.f} : vec3{1, .92f, .82f}; const vec4 c{col.x * b, col.y * b, col.z * b, 1}; const u16 fl = (u16)(ADD | (own ? (u32)SPRITE_VIEWMODEL : 0u)); const f32 along = std::fabs(dot(h.dir, normalize(h.pos - v.eye)));
        if (red) { sprite(h.pos + h.dir * .04f, g.star * z * 1.6f * grow, {b * 1.2f, b * .10f, b * .05f, 1}, S_GLOW, fl); sprite(h.pos + h.dir * .04f, g.ball * z * grow, {b * 1.3f, b * .75f, b * .6f, 1}, S_GLOW, fl); light(h.pos + h.dir * .3f, {1.f, .12f, .06f}, g.power * k, 9.f, 1.3f); continue; }
        if (cyan) { sprite(h.pos + h.dir * .03f, g.star * z * 1.5f * grow, {c.x * .8f, c.y * .8f, c.z * .8f, 1}, S_ELECTRIC, fl, (f32)h.pic, h.turn); sprite(h.pos + h.dir * .03f, g.star * z * 1.7f * grow, {c.x * .5f, c.y * .5f, c.z * .5f, 1}, S_STAR, fl, 0, h.turn); light(h.pos + h.dir * .25f, {.35f, .95f, 1.f}, g.power * k, 9.f, 1.3f); continue; }
        sprite(h.pos + h.dir * (.03f * z), g.star * z * grow, c, S_MUZ_A, fl, (f32)h.pic, h.turn); sprite(h.pos + h.dir * (.02f * z), g.ball * z * 1.5f * grow, c, S_MUZ_C, fl, (f32)(h.pic ^ 1), h.turn + 1.f); if (along < .93f) sprite(h.pos + h.dir * (g.jet * z * grow * .46f), g.jet * z * grow, c, S_MUZ_B, (u16)(fl | SPRITE_STRETCH), (f32)h.pic, 0, h.dir, 1.f);
        if (g.has & BRAKE && !h.quiet && along > .25f) { const vec3 r = normalize(cross(h.dir, vec3{0, 1, 0})); for (int j = -1; j < 2; j += 2) { const f32 w = g.jet * z * grow * .62f; sprite(h.pos - h.dir * .07f + r * ((f32)j * w * .46f), w, {c.x * .8f, c.y * .8f, c.z * .8f, 1}, S_MUZ_B, (u16)(fl | SPRITE_STRETCH), (f32)((h.pic + j + 1) & 3), 0, r * (f32)j, 1.f); } }
        light(h.pos + h.dir * .25f, {1.f, .70f, .38f}, g.power * h.size * h.size * k * (h.quiet ? .10f : 1.f), 11.f, 1.3f);
        if (!own && length2(h.rear) > .01f) { const vec3 at = h.pos + h.rear, back = -h.dir; const f32 w = g.jet * z * grow * 1.7f; if (along < .96f) sprite(at + back * (w * .46f), w, c, S_MUZ_B, (u16)(fl | SPRITE_STRETCH), (f32)(h.pic ^ 2), 0, back, 1.25f); sprite(at + back * .05f, g.ball * z * 2.f * grow, c, S_MUZ_C, fl, (f32)h.pic, h.turn); }
    }
    // The fire of a rocket sits at its nozzle as it is drawn in this very frame. From behind it is a dancing point that you can follow, from the side a flame
    for (const Fly& f : flies) if (f.id && (f.kind == ProjKind::Rocket || f.kind == ProjKind::SmallRocket)) {
        const bool big = f.kind == ProjKind::Rocket; const f32 z = big ? 1.f : .56f, beat = .5f + .5f * std::sin((f32)std::fmod(now * 190., TAU) + (f32)f.id), dance = .82f + .30f * beat; const vec3 at = f.at.pos(v.alpha) - f.dir * (big ? .29f : .155f); const f32 d = dist(at, v.eye), near = sat((d - .7f) / 2.2f), w = .92f * z * dance, along = std::fabs(dot(f.dir, normalize(at - v.eye))), b = 11.f * near; const u32 pic = (u32)(now * 47.) + f.id;
        if (along < .97f) sprite(at - f.dir * (w * .44f), w, {b, b * .80f, b * .55f, 1}, S_MUZ_B, (u16)(ADD | SPRITE_STRETCH), (f32)(pic % 4), 0, -f.dir, 1.35f);
        sprite(at - f.dir * .06f, std::max(.34f * z * dance, 9.f * pixel * d), {b * 1.2f, b * .92f, b * .60f, 1}, S_MUZ_C, ADD, (f32)(pic % 4), (f32)pic * 1.3f); sprite(at - f.dir * .04f, std::max(.26f * z, 8.f * pixel * d), {b * 1.5f, b * 1.25f, b * .95f, 1}, S_GLOW, ADD);
        light(at - f.dir * (.35f * z), {1.f, .60f, .28f}, (big ? 40.f : 17.f) * (.8f + .35f * beat) * lerpf(.35f, 1.f, near), big ? 12.f : 8.f, .8f);
    }
    // The laser gun. A white-hot thread in a red beam, a wider haze around it that lights up in fog and smoke, and red light on everything beside it. It hangs on the gun as it is drawn in this very frame, so sweeping it draws a fan.
    for (Ray& q : rays) if (q.age < RAY_S) {
        const bool own = mine(v, false, q.who); vec3 from = q.a, d; if (own) { vec3 p, dd; if (viewmodel_muzzle(p, dd)) from = gun_to_world(own_ads, v, p); } else if (q.who >= 0 && q.who < SIM_PLAYERS && characters_muzzle(false, q.who, from, d)) {} const vec3 way = q.b - from; const f32 len = length(way), t = q.age / RAY_S, k = (1.f - t) * (1.f - t); if (len < .4f) continue; const vec3 u = way / len;
        constexpr int PARTS = 10; for (int i = 0; i < PARTS; i++) {      // in pieces that grow longer, so that it is never thinner than a pixel far away nor a wall of light up close
            const f32 x0 = std::pow((f32)i / PARTS, 2.f), x1 = std::pow((f32)(i + 1) / PARTS, 2.f); Beam b; b.a = from + way * x0; b.b = from + way * x1; const f32 z0 = std::max(.15f, dot(b.a - v.eye, fwd)), z1 = std::max(.15f, dot(b.b - v.eye, fwd)), near = std::min(z0, z1), thin = own ? sat(.35f + .65f * (len * x1) / 3.f) : 1.f; b.tex = spr[S_GLOW];
            b.width = std::max(.16f * thin, 9.f * pixel * near); b.color = {2.4f * k, .10f * k, .05f * k, .55f}; out.beams.push_back(b); b.width = std::max(.050f * thin, 4.2f * pixel * near); b.color = {16.f * k, .85f * k, .38f * k, 1}; out.beams.push_back(b); b.width = std::max(.016f * thin, 1.7f * pixel * near); b.color = {22.f * k, 11.f * k, 8.f * k, 1}; out.beams.push_back(b);
        }
        for (f32 x = 1.6f; x < std::min(len, 26.f); x += 4.2f) light(from + u * x, {1.f, .10f, .05f}, 3.4f * k, 5.5f, .5f);
        if (q.hits) { const vec3 at = q.b - u * .05f; const f32 far = std::max(.2f, dot(at - v.eye, fwd)); sprite(at, std::max(.34f, 11.f * pixel * far), {15.f * k, 1.2f * k, .5f * k, 1}, S_GLOW, ADD); sprite(at, std::max(.11f, 4.f * pixel * far), {24.f * k, 15.f * k, 11.f * k, 1}, S_GLOW, ADD); light(at - u * .2f, {1.f, .16f, .07f}, 11.f * k, 6.f, .5f); }
    }
    for (int i = 0; i < trace_n; i++) { const Trace& t = traces[(size_t)i]; const vec3 d = t.b - t.a; const f32 len = length(d), head = std::min(len, t.age * t.speed), tail = std::max(0.f, t.age * t.speed - t.len); if (len < .1f || head - tail < .02f) continue; Beam b; b.a = t.a + d * (tail / len); b.b = t.a + d * (head / len); b.width = t.width; b.color = t.col; b.tex = spr[S_TRACER]; out.beams.push_back(b); }
    for (int i = 0; i < sight_n; i++) {                     // in pieces, so that no part of the beam is thinner than a pixel and none of it thick
        const Sight& g = sights[(size_t)i]; vec3 a = g.from, d; if (!characters_muzzle(true, g.who, a, d)) a = g.from;
        const vec3 line = g.to - a; const f32 still = sat((g.t - .75f) / .45f), z = std::max(.1f, dot(a - v.eye, fwd)), end = std::max(.1f, dot(g.to - v.eye, fwd)); constexpr int PARTS = 8;
        for (int k = 0; k < PARTS; k++) { Beam b; b.a = a + line * ((f32)k / PARTS); b.b = a + line * ((f32)(k + 1) / PARTS); const f32 near = std::min(std::max(.1f, dot(b.a - v.eye, fwd)), std::max(.1f, dot(b.b - v.eye, fwd))); b.width = std::max(.010f, 2.2f * pixel * near); b.color = {2.6f, .10f, .07f, .26f + .30f * still}; b.tex = spr[S_GLOW]; out.beams.push_back(b); }
        sprite(g.to, std::max(.06f, 7.f * pixel * end), {9.f, .5f, .35f, 1}, S_GLOW, ADD);
        if (const f32 at_me = sat((dot(normalize(v.eye - a), normalize(line)) - .985f) / .013f); at_me > 0) {       // seen by the one he aims at and whoever stands next to him: red first, then the white flash of the lens
            const vec3 lens = a - normalize(line) * .55f + vec3{0, .06f, 0}; const f32 red = lerpf(16.f, 26.f, still) * at_me, white = lerpf(18.f, 92.f, still * still) * at_me;
            sprite(a, std::max(.10f, red * pixel * z), {7.f, .35f, .25f, 1}, S_GLOW, ADD); sprite(lens, std::max(.12f, white * pixel * z), {lerpf(1.5f, 13.f, still), lerpf(1.5f, 12.f, still), lerpf(1.4f, 10.5f, still), 1}, S_STAR, ADD, 0, .35f);
        }
    }
    sway_draw(v, out);
    for (const Fly& f : flies) if (f.id && length2(f.tail) > 0) sprite(f.tail, .09f, {3.f, 9.f, 10.f, 1}, S_GLOW, ADD);       // the glowing end of a dart
    static const char* SHELL[4] = {"", "fx_shell_9mm", "fx_shell_rifle", "fx_shell_12g"}; constexpr f32 STAY = 24.f; MeshId shell_mesh[4] = {0, gfx_mesh(SHELL[1]), gfx_mesh(SHELL[2]), gfx_mesh(SHELL[3])};
    for (int i = 0; i < shell_n; i++) { const Shell& c = shells[(size_t)i]; if (c.age > STAY || dist(c.body.pos, v.eye) > 14.f || !shell_mesh[c.kind]) continue; const f32 z = sat((STAY - c.age) * 3.f); out.moving(shell_mesh[c.kind], mat_trs(c.body.pos, c.rot, {z, z, z}), scene_key(KeyKind::Debris, c.key, 7), DRAW_NO_SHADOW); }
}
} // namespace bf
