// The riot shield that a player took from a Riot, as he sees it himself. He crouches, it comes up from the left and stands on the floor in front of him: its right edge ends just left of the crosshair, so gun and aim stay free,
// and the left part of the view is the shield with its window. He stands up, it tips away.
// Every hit rocks it on its lower edge, away from where the shot came from. At 60 and at 25 percent the window cracks, in the end it falls apart into four pieces that stay on the floor for a while.
// It belongs to the world (feet and heading of the player, it does not nod with the view) but is drawn together with the gun: so it never sinks into the wall he hides at, and his own flashlight does not blind him with it.
#include "client/viewmodel_internal.h"
namespace bf::fp {
namespace {
// Seen from the feet: right, up, back in meters. Turned to the left, so that the frame beside the window is thin, whatever the field of view is. The lower edge is a hand under the floor: like this the window sits at the height of the eyes, and nobody sees the difference.
const Xf STANDS{{-.262f, .545f, -.505f}, quat_deg({38, 5, 1.5f})}, LOW{{-.70f, -.16f, -.24f}, quat_deg({70, -10, 62})};
constexpr f32 FOOT = .545f;                                 // from the middle of the shield down to the edge it stands on
constexpr f32 BEHIND = 1.3f;                                // drawn this many times farther away and larger by the same amount: the same picture, but always behind the gun and the hands
struct Bit { vec3 p, v, w; quat q; f32 t = -1; };            // a piece of the broken shield, in the world. t: how long it has been one, -1 = not at all
constexpr int BITS = 4; constexpr f32 BIT_S = 7.f, BIT_GOES_S = .7f;
struct State { Spring up; Layer jolt{38.f, .36f}, rock{13.f, .50f}; bool landed = false, stands = false; f32 stir = 0, yaw = 0, light = 0; int step = 0; mat4 world; u32 dice = 11; Bit bit[BITS]; } h;
f32 roll_dice() { h.dice = h.dice * 1664525u + 1013904223u; return (f32)(h.dice >> 8) / 8388608.f - 1.f; }
quat turned(vec3 w) { const f32 a = length(w); return a > 1e-6f ? quat_axis(w / a, a) : quat{}; }
// How the pieces fly: in the axes of the shield, meters and radians per second. The upper ones are thrown off to the sides, the lower ones fall over, away from him: the view ahead is free at once.
struct Throw { vec3 v, w; };
constexpr Throw THROWN[BITS] = {{{-1.5f, 1.0f, -.7f}, {-3.5f, 1.5f, 6.5f}}, {{.35f, .5f, -1.9f}, {-7.5f, -2.f, -2.5f}}, {{-.35f, .1f, -1.0f}, {-3.6f, .6f, .9f}}, {{.1f, 0, -.45f}, {-2.1f, -.3f, -.4f}}};
MeshId piece(int i) { static const MeshId M[BITS] = {vfs_exists("mesh/fp_shield_bit1.bfm") ? gfx_mesh("fp_shield_bit1") : 0, vfs_exists("mesh/fp_shield_bit2.bfm") ? gfx_mesh("fp_shield_bit2") : 0, vfs_exists("mesh/fp_shield_bit3.bfm") ? gfx_mesh("fp_shield_bit3") : 0, vfs_exists("mesh/fp_shield_bit4.bfm") ? gfx_mesh("fp_shield_bit4") : 0}; return M[i]; }
void burst() {
    const quat r = quat_from_mat(h.world);
    for (int i = 0; i < BITS; i++) { vec3 home; quat q; if (!piece(i) || !gfx_socket(piece(i), "home", home, q)) continue; const Throw& f = THROWN[i]; h.bit[i] = {mul_point(h.world, home), rotate(r, f.v * (1 + .2f * roll_dice())), rotate(r, f.w * (1 + .25f * roll_dice())), r, 0}; }
}
void bits_draw(const ShieldScene& c, Scene& out) {
    const f32 floor = c.floor, dt = c.dt;
    for (int i = 0; i < BITS; i++) {
        Bit& b = h.bit[i]; if (b.t < 0) continue;
        b.t += dt; if (b.t > BIT_S) { b.t = -1; continue; }
        const aabb box = gfx_mesh_info(piece(i)).bounds; const vec3 half = (box.hi - box.lo) * .5f; auto low = [&] { return b.p.y - std::fabs(rotate(b.q, {half.x, 0, 0}).y) - std::fabs(rotate(b.q, {0, half.y, 0}).y) - std::fabs(rotate(b.q, {0, 0, half.z}).y); };
        // What stands at the height of the piece or of a knee is a wall for it: it loses its speed there and drops in front of it. (Nothing comes to lie on a counter: the box of a till is as high as its monitor.)
        if (vec3 side{b.v.x, 0, b.v.z}; c.world && b.t < 2.5f) if (const f32 fast = length(side); fast > .02f) {
            side = side / fast; const f32 reach = .8f * (std::fabs(dot(rotate(b.q, {half.x, 0, 0}), side)) + std::fabs(dot(rotate(b.q, {0, half.y, 0}), side)) + std::fabs(dot(rotate(b.q, {0, 0, half.z}), side)));
            for (const f32 y : {b.p.y, floor + .35f}) if (const RayHit w = c.world->ray({b.p.x, y, b.p.z}, side, reach + fast * dt, 0); w.hit) {
                const vec3 n{w.normal.x, 0, w.normal.z}; if (const f32 into = -dot(b.v, n); into > 0) { b.v += n * (into * 1.25f); b.w *= .5f; } b.p -= side * std::clamp(reach - w.t, 0.f, 1.5f * dt); break;
            }
        }
        for (f32 left = std::min(dt, .1f); left > 1e-5f; left -= 1 / 120.f) {
            const f32 d = std::min(left, 1 / 120.f); b.v.y -= 9.8f * d; b.p += b.v * d; b.q = normalize(turned(b.w * d) * b.q);
            if (const f32 in = floor - low(); in > 0) {                                      // the lowest corner is on the floor: it slides to a stop there and the piece falls flat round it
                b.p.y += in; b.v = {b.v.x * std::exp(-7.f * d), b.v.y < -1.2f ? -b.v.y * .22f : std::max(0.f, b.v.y), b.v.z * std::exp(-7.f * d)}; b.w *= std::exp(-9.f * d);
                const vec3 n = rotate(b.q, {0, 0, 1}), up{0, n.y < 0 ? -1.f : 1.f, 0}; const vec3 axis = cross(n, up); const f32 s = length(axis); if (s > 1e-4f) b.q = normalize(quat_axis(axis / s, std::min(std::asin(std::min(s, 1.f)), (1.6f + 7.f * (1 - s)) * d)) * b.q);
            }
        }
        const f32 gone = sat((b.t - (BIT_S - BIT_GOES_S)) / BIT_GOES_S); out.moving(piece(i), mat_trs(b.p - vec3{0, .16f * gone * gone, 0}, b.q), scene_key(KeyKind::Viewmodel, 2, (u32)i));
    }
}
} // namespace

void shield_reset() { const u32 dice = h.dice; h = State{}; h.dice = dice; }
void shield_dice_are(u32 seed) { h.dice = seed; }
bool shield_stands(mat4& at) { at = h.world; return h.stands; }
int shield_cracks(f32 left) { return left <= SHIELD_HP * .25f ? 2 : left <= SHIELD_HP * .60f ? 1 : 0; }

f32 shield_event(const SimEvent& e) {
    if (e.type == Ev::ShieldBreak) { if (h.stands) burst(); h.up = {}; h.landed = h.stands = false; h.step = 0; return 1.8f; }
    if (e.type != Ev::ShieldBlock) return 0;
    const int step = shield_cracks((f32)e.c * .01f * SHIELD_HP); const bool cracks = step > h.step; h.step = step; const f32 k = std::max(e.b < 0 ? 1.9f : clampf(.62f + e.f / 40.f, .75f, 1.6f), cracks ? 1.6f : 0.f);
    // from where: away from the shot, and round the place on the panel that it struck. The lower edge stays where it is, so a hit up at the window tips the upper half towards him
    const vec3 from = length2(e.dir) > .25f ? rotate(quat_yaw(-h.yaw), normalize(e.dir)) : vec3{0, 0, -1}; const f32 x = roll_dice(), y = .5f + .5f * roll_dice();
    const vec3 turn = vec3{1.2f + 2.0f * y, -1.7f * x - 1.2f * from.x, .9f * roll_dice() - .8f * from.x} * (k * DEG), push = vec3{-.016f * from.x, .003f, .020f} * k;
    h.jolt.push(push * .7f, turn * .62f); h.rock.push(push * .4f, turn * .48f); return k;
}

f32 shield_draw(const ShieldScene& c, Scene& out) {
    static const MeshId MESH = vfs_exists("mesh/shield_riot.bfm") ? gfx_mesh("shield_riot") : 0; const Player& p = *c.p; const bool want = shield_up(p); f32 thud = 0; h.yaw = c.yaw; if (c.fresh) { shield_reset(); if (want) { h.up.x = 1; h.landed = true; } }
    const f32 w = want ? 25.f : 15.f; h.up.step(want ? 1.f : 0.f, w * w, 2 * w * (want ? .74f : 1.f), c.dt); h.jolt.step(c.dt); h.rock.step(c.dt); h.stir = damp(h.stir, c.walk, 9.f, c.dt); h.light = c.fresh ? c.light : damp(h.light, c.light, 6.f, c.dt); const f32 s = h.up.x; h.stands = MESH && s > .55f;
    if (!want) h.landed = false; else if (!h.landed && s > .97f) { h.landed = true; thud = 1; h.jolt.push({0, -.010f, 0}, vec3{-.6f, .5f, 1.0f} * DEG); }
    bits_draw(c, out); if (p.shield <= 0) h.step = 0;
    if (!MESH || (!want && s < .01f)) { h.up = {}; h.stands = false; return thud; }
    // carried along in steps, a little behind every turn, but never into the line of fire
    Xf at{lerp(LOW.p, STANDS.p, s), normalize(slerp(LOW.r, STANDS.r, s))}; const f32 way = 4 * sat(s) * (1 - sat(s)); at.p += vec3{-.07f, .05f, .03f} * way; at.p.y += h.stir * (.010f + .010f * std::fabs(std::sin(c.phase))); at.p.x -= c.scope ? .34f * c.aim : 0.f;
    const quat rocks = turned(h.jolt.r.x + h.rock.r.x + vec3{0, 0, .012f * h.stir * std::sin(c.phase)}); const vec3 foot = at.p - vec3{0, FOOT, 0}; at = Xf{foot + rotate(rocks, at.p - foot) + h.jolt.p.x + h.rock.p.x, normalize(rocks * at.r)};
    const Xf stand = Xf{{c.eye.x, c.floor, c.eye.z}, quat_yaw(c.yaw + clampf(c.lag * .30f, -.010f, .09f))} * at, eye{c.eye, c.rot}; h.world = mat(stand); if (!c.visible) return thud;
    const mat4 x = mat(eye) * mat_scale({c.squeeze * BEHIND, c.squeeze * BEHIND, BEHIND}) * mat(inverse(eye) * stand); out.moving(MESH, x, scene_key(KeyKind::Viewmodel, 1, 0), c.flags).wet = c.wet;
    static const MeshId INNER = vfs_exists("mesh/fp_shield.bfm") ? gfx_mesh("fp_shield") : 0; if (INNER) out.moving(INNER, x, scene_key(KeyKind::Viewmodel, 1, 3), c.flags).wet = c.wet;        // its lining, seen only from here
    static const MeshId CRACK[2] = {vfs_exists("mesh/fp_shield_crack1.bfm") ? gfx_mesh("fp_shield_crack1") : 0, vfs_exists("mesh/fp_shield_crack2.bfm") ? gfx_mesh("fp_shield_crack2") : 0};
    if (const int step = shield_cracks(p.shield); step && CRACK[step - 1]) out.moving(CRACK[step - 1], x, scene_key(KeyKind::Viewmodel, 1, (u32)step), c.flags).emissive = h.light * h.light;        // broken glass shines with the light from the other side; in a blackout there is next to none
    return thud;
}
} // namespace bf::fp
namespace bf { bool viewmodel_shield(mat4& at) { return fp::shield_stands(at); } }
