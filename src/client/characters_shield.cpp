// The riot shield a player took from a dead Riot. While he stands it hangs on his back, while he crouches it stands on the floor in front of him, a little to the left, so that his gun looks past its right edge.
// Between the two it swings around his left side with his left hand on its handle. And before anybody took it, it lies on the floor.
// It shows what it has been through: from 60 percent on its window has cracks, from 25 percent on it is crazed all over, and in the end it falls apart. The same steps and the same meshes as in the hands of its owner (viewmodel_shield.cpp).
// The mesh is the one the Riots carry: its origin is the handle, it looks along -Z, stands .609 m tall under the handle and .689 m above it, and is .309 m wide to each side.
#include "client/characters_internal.h"
namespace bf {
using namespace people;
namespace people {
namespace {
constexpr f32 WIDE = .309f, LOW = .609f, HIGH = .689f, TO_FRONT = .28f, TO_BACK = .42f;
constexpr f32 AHEAD = .62f, LEFT = .345f, LEAN = .13f;      // where it stands: this far in front of the middle of his body and to the left of it, its top leaning back to him by so much
quat about(vec3 v) { const f32 a = length(v); return a > 1e-6f ? quat_axis(v / a, a) : quat{}; }
f32 lowest(const mat4& x) { f32 y = 1e9f; for (const f32 side : {-WIDE, WIDE}) for (const f32 up : {-LOW, HIGH}) y = std::min(y, mul_point(x, {side, up, -.06f}).y); return y; }
}
void shield_place(const Rig& r, Person& p, const Ask& k, const mat4& chest, const CollisionWorld* w, f32 dt) {
    const bool fresh = p.fresh || !p.has_shield; p.has_shield = k.shield > 0; if (!p.has_shield) { p.grab = 0; p.guard = 0; p.bang = p.tip = {}; return; }
    const f32 way = k.guard - p.guard; p.guard = fresh ? k.guard : p.guard + clampf(way, -dt / TO_BACK, dt / TO_FRONT); p.bang.step({}, 300, 24, dt); p.tip.step({}, 240, 20, dt);
    const f32 u = smooth01(p.guard);
    // On his back: seen from the chest, outside of whatever he wears there. Its lower edge never goes into the floor.
    mat4 hangs = chest * inverse_affine(mat_trs(r.at[CHEST], r.rest[CHEST])) * mat_trs({0, 1.10f, k.back + p.room}, quat_yaw(PI) * quat_axis({0, 0, 1}, .10f)); hangs.m[3][1] += std::max(0.f, k.pos.y + .03f - lowest(hangs));
    // In front of him: it turns with his eyes, never with their pitch. Where a shelf or a wall is too close it stands closer to him, and it stands on the floor that is there.
    const quat look = quat_yaw(k.aim); const vec3 ahead = rotate(look, {0, 0, -1}), side = rotate(look, {1, 0, 0}); f32 room = AHEAD, floor = k.pos.y;
    if (w && !k.far && p.guard > 0) {
        for (const f32 x : {-.55f, -.08f}) if (const RayHit h = w->ray(k.pos + vec3{0, .5f, 0} + side * x, ahead, AHEAD + .16f, COL_BLOCKS_MOVE); h.hit) room = std::min(room, std::max(.38f, h.t - .16f));
        if (const RayHit h = w->ray(k.pos + vec3{0, .6f, 0} + ahead * room - side * LEFT, {0, -1, 0}, 1.1f, COL_BLOCKS_MOVE); h.hit) floor = h.pos.y;
    }
    p.apart = fresh || p.guard <= 0 ? room : damp(p.apart, room, 14.f, dt); p.stood = fresh || p.guard <= 0 ? floor - k.pos.y : damp(p.stood, floor - k.pos.y, 16.f, dt);
    const f32 step = p.phase * TAU, go = p.go;              // walking, he carries it a hand's width above the floor, and it swings with his steps
    const vec3 stands = k.pos + ahead * (p.apart + .05f * go) - side * (LEFT + .010f * go * std::sin(step)) + vec3{0, p.stood + LOW - .008f + go * (.055f + .012f * std::cos(2 * step)), 0}; const quat leans = quat_axis({1, 0, 0}, LEAN + go * .02f * std::cos(2 * step)) * quat_axis({0, 0, 1}, go * .022f * std::sin(step));
    // From one to the other, always around his left side.
    const vec3 b = hangs.pos() - k.pos, f = stands - k.pos; const quat qb = quat_from_mat(hangs); const f32 yb = yaw_from_dir(rotate(qb, {0, 0, -1})), off = wrap_pi(yb - k.aim - PI);
    const f32 ab = PI + wrap_pi(yaw_from_dir({b.x, 0, b.z}) - k.aim - PI), af = wrap_pi(yaw_from_dir({f.x, 0, f.z}) - k.aim), rb = std::sqrt(b.x * b.x + b.z * b.z), rf = std::sqrt(f.x * f.x + f.z * f.z), bulge = std::sin(PI * u);
    const vec3 out = dir_from_yaw_pitch(k.aim + lerpf(ab, af, u), 0); const quat q = quat_yaw(k.aim + (PI + off) * (1 - u)) * nlerp(conj(quat_yaw(yb)) * qb, leans, u);
    const f32 give = lerpf(.45f, 1.f, u); const vec3 bang = p.bang.x * give, tip = p.tip.x * give;      // hit: it is knocked back against him, standing it turns around its lower edge
    p.shield = mat_trs(k.pos + out * (lerpf(rb, rf, u) + .17f * bulge) + vec3{0, lerpf(b.y, f.y, u) + .06f * bulge, 0} + rotate(q, bang + vec3{-tip.z, 0, tip.x} * (LOW * u)), q * about(tip));
    p.grab = smooth01((p.guard - .10f) / .22f) * (1 - smooth01((p.guard - .74f) / .26f)) * (1 - p.act_w) * (1 - p.cart) * (k.left_free ? 0.f : 1.f);
}
void shield_hit(Person& p, vec3 from, f32 damage) {
    if (!p.has_shield) return;
    const vec3 d = rotate(conj(quat_from_mat(p.shield)), from); const f32 k = clampf(damage / 22.f, .5f, 2.2f); auto push = [](Spring3& s, vec3 v, f32 most) { s.v += v; if (const f32 l = length(s.v); l > most) s.v *= most / l; };
    push(p.bang, vec3{-d.x * .4f, 0, .9f} * k, 1.7f); push(p.tip, vec3{1.5f, d.x * 2.2f, -d.x * .7f} * k, 4.2f);      // -Z looks at whoever hit it
}
// ---- cracks, and the end of it ----
namespace {
struct Bit : Tumble { MeshId mesh = 0; f32 t = 0; }; constexpr int BITS = 4, SHIELDS = 3; constexpr f32 BIT_S = 12.f, BIT_GOES_S = .7f; Bit bits[BITS * SHIELDS]; int broken = 0;
struct Throw { vec3 v, w; }; constexpr Throw THROWN[BITS] = {{{-1.5f, 1.0f, -.7f}, {-3.5f, 1.5f, 6.5f}}, {{.35f, .5f, -1.9f}, {-7.5f, -2.f, -2.5f}}, {{-.35f, .1f, -1.0f}, {-3.6f, .6f, .9f}}, {{.1f, 0, -.45f}, {-2.1f, -.3f, -.4f}}};      // in the axes of the shield: the upper ones fly off to the sides, the lower ones fall over, away from him
void cracks_draw(const Sim& s, Scene& out, const mat4& x, f32 left, u32 key, u32 flags) {
    const int step = left <= 0 ? 0 : left <= SHIELD_HP * .25f ? 2 : left <= SHIELD_HP * .60f ? 1 : 0; if (!step) return;
    if (const MeshId m = thing(step == 2 ? "fp_shield_crack2" : "fp_shield_crack1")) { const f32 light = zone_light_level(s, x.pos()); out.moving(m, x, key, flags).emissive = light * light; }      // broken glass shines with the light behind it: in a blackout there is none
}
}
void shield_draw(const Sim& s, const View& v, Scene& out, const mat4& x, f32 left, u32 key, u32 flags) {
    const MeshId m = thing("shield_riot"); if (!m) return;
    out.moving(m, x, key, flags); const f32 far = dist(x.pos(), v.eye); if (far > 30.f) return;
    if (far < 14.f) if (const MeshId lining = thing("fp_shield")) out.moving(lining, x, key + 1, flags);
    cracks_draw(s, out, x, left, key + 2, flags);
}
void shield_breaks(const mat4& x, vec3 vel, u32 seed) {
    static const char* const NAME[BITS] = {"fp_shield_bit1", "fp_shield_bit2", "fp_shield_bit3", "fp_shield_bit4"}; const quat q = quat_from_mat(x); u32 n = seed * 2654435761u + 7; auto dice = [&] { n = n * 1664525u + 1013904223u; return (f32)(n >> 8) / 8388608.f - 1.f; }; const int at = broken++ % SHIELDS * BITS;
    for (int i = 0; i < BITS; i++) {
        Bit& b = bits[at + i]; b = Bit{}; vec3 home; quat turn; const MeshId m = thing(NAME[i]); if (!m || !gfx_socket(m, "home", home, turn)) continue;
        const aabb box = gfx_mesh_info(m).bounds; b.mesh = m; b.at = mul_point(x, home); b.turn = q; b.half = box.half(); b.corner = .92f; b.hard = .55f; b.vel = rotate(q, THROWN[i].v * (1 + .2f * dice())) + vel * .4f; b.spin = rotate(q, THROWN[i].w * (1 + .25f * dice()));
    }
}
void shield_bits_draw(const Sim& s, Scene& out) {
    for (int i = 0; i < BITS * SHIELDS; i++) {
        Bit& b = bits[i]; if (!b.mesh) continue;
        b.t += out.dt; if (b.t > BIT_S) { b.mesh = 0; continue; }
        tumble(b, s.world, std::min(out.dt, .05f)); const f32 gone = sat((b.t - (BIT_S - BIT_GOES_S)) / BIT_GOES_S); out.moving(b.mesh, mat_trs(b.at - vec3{0, .16f * gone * gone, 0}, b.turn), scene_key(KeyKind::Debris, 40000 + (u32)i));
    }
}
int shield_bits(bool* all_rest) { int n = 0; if (all_rest) *all_rest = true; for (const Bit& b : bits) if (b.mesh) { n++; if (all_rest) *all_rest = *all_rest && b.rests; } return n; }
}
// ---- on the floor ----
namespace {
struct Lying { u32 id = 0; f32 t = 0, turn = 0; bool falls = false; vec3 from; quat from_q; } lying[MAX_PICKUPS];
constexpr f32 FALL = .52f;
}
void people::shields_clear() { for (Lying& l : lying) l = Lying{}; for (Bit& b : bits) b = Bit{}; }
void characters_floor_shield(const Sim& s, const View& v, Scene& out, int slot) {
    const Pickup& p = s.pickups[slot]; const MeshId m = thing("shield_riot"); if (!m) return;
    Lying& l = lying[slot]; if (l.id != p.id) {             // new here: out of the hand of a Riot who has just died, or it lies there already (somebody left it, or we came later)
        l = Lying{}; l.id = p.id; l.t = 9; l.turn = (f32)p.id * 2.4f; mat4 x; if (shield_from_hand(s, p.pos, x)) { l.falls = true; l.t = 0; l.from = x.pos(); l.from_q = quat_from_mat(x); l.turn = yaw_from_dir(mul_dir(x, {0, 0, -1})) + ((p.id & 1) ? .5f : -.5f); }
    } else l.t += out.dt;
    // Flat, its outside up, it rests on its handle and one of its long edges. Whatever fell last still rocks a little.
    const f32 rock = l.falls && l.t > FALL ? .12f * std::exp(-6.5f * (l.t - FALL)) * std::sin(17.f * (l.t - FALL)) : 0.f; const quat flat = quat_yaw(l.turn) * quat_from_to({.166f, 0, .986f}, {0, -1, 0}) * quat_axis({0, 1, 0}, rock); const vec3 at = p.pos + vec3{0, -.003f + std::fabs(rock) * .2f, 0};
    mat4 x = mat_trs(at, flat); if (l.falls && l.t < FALL) { const f32 u = l.t / FALL, fell = u * u; const quat q = slerp(l.from_q, flat, lerpf(u, fell, .6f)); vec3 c = lerp(l.from, at, smooth01(u * .5f) * 2.f); c.y = lerpf(l.from.y, at.y, fell); x = mat_trs(c, q); x.m[3][1] += std::max(0.f, p.pos.y - .02f - lowest(x)); }
    cracks_draw(s, out, x, (f32)p.amount, scene_key(KeyKind::Pickup, (u32)slot, 1), 0); DrawItem& d = out.moving(m, x, scene_key(KeyKind::Pickup, (u32)slot)); const f32 far = dist(p.pos, v.eye), slow = std::sin((f32)out.time * 2.6f + (f32)p.id); if (far > 15.f || (l.falls && l.t < FALL)) return;
    // Something to take: a bright edge, and enough light on it to read what is painted on it, also in the dark.
    const f32 near = std::min(1.f, 1.6f * (1 - far / 15.f)); d.flags |= DRAW_OUTLINE | DRAW_OUTLINE_SEEN; d.outline = {.55f, .80f, 1.f}; d.outline_strength = near * (.80f + .15f * slow);
    Light c; c.pos = p.pos + vec3{0, .55f, 0}; c.color = {.62f, .82f, 1.f}; c.intensity = near * (.42f + .08f * slow); c.radius = 1.9f; c.source_radius = .45f; out.lights.push_back(c);
}
} // namespace bf
