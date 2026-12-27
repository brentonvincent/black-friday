// What one sees is what one hits: from the bones that were just drawn come the capsules in which bullets look for him (enemy_shown in game/ai_shapes.cpp). Checked against the real meshes, in every pose, by tests/test_client_hitboxes.cpp.
#include "client/characters_internal.h"
namespace bf::people {
namespace {
struct Build { f32 head, trunk, arm, hand, thigh, calf, foot, back; };      // how thick he is in his clothes, in meters, and how far the middle of his trunk lies behind the bones because of what he carries there
Build build_of(EnemyType t) {
    switch (t) {
        case EnemyType::Looter: return {.138f, .190f, .082f, .072f, .106f, .090f, .072f, 0};
        case EnemyType::Specialist: return {.140f, .195f, .085f, .072f, .108f, .090f, .072f, -.012f};
        case EnemyType::Handler: return {.140f, .197f, .085f, .072f, .108f, .090f, .072f, .018f};
        case EnemyType::Marksman: return {.150f, .210f, .095f, .085f, .115f, .100f, .075f, 0};
        case EnemyType::Riot: return {.145f, .205f, .090f, .075f, .115f, .100f, .075f, 0};
        case EnemyType::Heavy: return {.155f, .230f, .105f, .090f, .140f, .115f, .080f, 0};
        case EnemyType::Juggernaut: return {.175f, .245f, .115f, .100f, .150f, .125f, .085f, 0};
        default: return {.140f, .197f, .085f, .072f, .108f, .090f, .072f, .03f};
    }
}
struct Shapes { HitShape s[BODY_SHAPES]; int n = 0; void put(vec3 a, vec3 b, f32 r, HitPart part) { if (n < BODY_SHAPES) s[n++] = {a, b, r, part}; } };
// A point of an animal or a machine: its place in the rest pose, and the bone that moves it.
struct Spots { const Skeleton* sk; const Beast& b; vec3 operator()(const char* bone, vec3 rest) const { const i32 i = sk->find_bone(bone); return i < 0 ? mul_point(b.x, rest) : mul_point(b.x, mul_point(b.model[(size_t)i], mul_point(sk->bones[(size_t)i].inv_bind, rest))); } };
}
// The most important ones come first: whoever asks for only eight gets head, trunk, legs and forearms.
void show_shapes(const Enemy& e, const Person& p, const Outfit& w, bool shield) {
    const Rig& r = *rig(); if (p.model.size() != r.sk.bones.size()) return;
    auto at = [&](Bn b) { return mul_point(p.x, p.model[(size_t)r.b[b]].pos()); }; auto off = [&](Bn b, vec3 v) { return mul_point(p.x, mul_point(p.model[(size_t)r.b[b]], rotate(conj(r.rest[b]), v))); };      // v: from the joint, in the axes of the body in the rest pose
    const Build k = build_of(e.type);
    const f32 s = length(p.x.col3(0)); Shapes o;
    o.put(off(HEAD, {0, .100f, -.015f}), off(HEAD, {0, .045f, -.020f}), k.head * w.head * s, HIT_HEAD); o.put(off(PELVIS, {0, .02f, k.back}), off(CHEST, {0, .265f - k.trunk, k.back}), k.trunk * s, HIT_BODY);      // its upper end stays below the collar, however thick he is
    for (const bool l : {false, true}) { const vec3 knee = at(l ? CALF_L : CALF_R); o.put(at(l ? THIGH_L : THIGH_R), knee, k.thigh * s, HIT_LEG); o.put(knee, off(l ? FOOT_L : FOOT_R, {0, 0, .02f}), k.calf * s, HIT_LEG); }
    if (e.type == EnemyType::Riot && shield) {              // eight thin bars side by side follow the bend of the plate: thick ones would cover his head wherever one sees past its edge. It is drawn at its true size, whoever holds it
        const mat4 x = mat_trs(at(PROP_L), ry_free(p.root) * quat_from_mat(p.model[(size_t)r.b[PROP_L]])); for (const f32 a : {-.116f, .116f, -.267f, .267f, -.039f, .039f, -.193f, .193f}) { const f32 bend = -.102f + .66f * a * a; o.put(mul_point(x, {a, -.565f, bend}), mul_point(x, {a, .645f, bend}), .042f, HIT_SHIELD); }
    }
    if (e.type == EnemyType::Heavy) for (const f32 a : {-.065f, .150f}) o.put(off(CHEST, {a, -.290f, .215f}), off(CHEST, {a, .015f, .215f}), .135f * s, HIT_WEAK);                 // the drum his belt comes out of
    if (e.type == EnemyType::Juggernaut) o.put(off(CHEST, {0, -.14f, .150f}), off(CHEST, {0, .11f, .150f}), .130f * s, HIT_WEAK);                   // the pack on his back
    for (const bool l : {false, true}) o.put(at(l ? FORE_L : FORE_R), at(l ? FINGERS_L : FINGERS_R), k.hand * s, HIT_LIMB);
    for (const bool l : {false, true}) o.put(at(l ? ARM_L : ARM_R), at(l ? FORE_L : FORE_R), k.arm * s, HIT_LIMB);
    for (const bool l : {false, true}) o.put(off(l ? FOOT_L : FOOT_R, {0, -.045f, .03f}), off(l ? TOE_L : TOE_R, {0, .02f, -.055f}), k.foot * s, HIT_LEG);
    enemy_shown(e, {o.s, (size_t)o.n});
}
void show_shapes(const Enemy& e, const Beast& b) {
    Shapes o;
    if (e.type == EnemyType::Drone) {                       // the body in the middle, the skids, and the guards around the four rotors
        o.put(mul_point(b.x, {0, .15f, -.075f}), mul_point(b.x, {0, .18f, .060f}), .130f, HIT_BODY); for (const f32 x : {-.11f, .11f}) o.put(mul_point(b.x, {x, .035f, -.105f}), mul_point(b.x, {x, .035f, .105f}), .055f, HIT_BODY); for (const f32 x : {-1.f, 1.f}) for (const f32 z : {-1.f, 1.f}) o.put(mul_point(b.x, {.12f * x, .225f, .12f * z}), mul_point(b.x, {.210f * x, .225f, .210f * z}), .125f, HIT_BODY);
        enemy_shown(e, {o.s, (size_t)o.n}); return;
    }
    const Skeleton* sk = skeleton_get(e.type == EnemyType::Dog ? "dog" : "robodog"); if (!sk || b.model.size() != sk->bones.size()) return;
    const Spots at{sk, b};
    if (e.type == EnemyType::Dog) {
        o.put(at("head", {0, .715f, -.375f}), at("head", {0, .645f, -.485f}), .095f, HIT_HEAD); o.put(at("spine_03", {0, .515f, -.130f}), at("spine_01", {0, .540f, .210f}), .170f, HIT_BODY); o.put(at("neck", {0, .550f, -.250f}), at("neck_02", {0, .650f, -.325f}), .110f, HIT_BODY);
        for (const f32 x : {-1.f, 1.f}) { const bool l = x < 0; o.put(at(l ? "forearm_l" : "forearm_r", {.084f * x, .318f, -.150f}), at(l ? "fingers_l" : "fingers_r", {.078f * x, .045f, -.210f}), .055f, HIT_LIMB); o.put(at(l ? "calf_l" : "calf_r", {.084f * x, .300f, .184f}), at(l ? "foot_l" : "foot_r", {.074f * x, .152f, .322f}), .055f, HIT_LIMB); }
        o.put(at("tail_01", {0, .548f, .340f}), at("tail_05", {0, .220f, .460f}), .080f, HIT_LIMB);
        for (const f32 x : {-1.f, 1.f}) { const bool l = x < 0; o.put(at(l ? "upperarm_l" : "upperarm_r", {.082f * x, .436f, -.262f}), at(l ? "forearm_l" : "forearm_r", {.084f * x, .318f, -.150f}), .082f, HIT_LIMB); o.put(at(l ? "thigh_l" : "thigh_r", {.056f * x, .470f, .262f}), at(l ? "calf_l" : "calf_r", {.080f * x, .310f, .190f}), .085f, HIT_LIMB); o.put(at(l ? "foot_l" : "foot_r", {.074f * x, .152f, .322f}), at(l ? "toe_l" : "toe_r", {.074f * x, .030f, .285f}), .050f, HIT_LIMB); }
    } else {
        o.put(at("head", {-.070f, .715f, -.505f}), at("head", {.070f, .715f, -.505f}), .105f, HIT_HEAD); o.put(at("body", {0, .650f, -.300f}), at("rear", {0, .650f, .290f}), .135f, HIT_BODY); o.put(at("rear", {0, .660f, .390f}), at("rear", {0, .660f, .440f}), .115f, HIT_WEAK); o.put(at("gun_yaw", {0, .790f, -.020f}), at("gun_pitch", {0, .850f, -.015f}), .100f, HIT_BODY);
        for (const f32 x : {-1.f, 1.f}) {
            const bool l = x < 0; o.put(at(l ? "thigh_fl" : "thigh_fr", {.190f * x, .600f, -.245f}), at(l ? "shank_fl" : "shank_fr", {.204f * x, .372f, -.128f}), .065f, HIT_LIMB); o.put(at(l ? "shank_fl" : "shank_fr", {.204f * x, .372f, -.128f}), at(l ? "foot_fl" : "foot_fr", {.206f * x, .040f, -.258f}), .055f, HIT_LIMB);
            o.put(at(l ? "thigh_rl" : "thigh_rr", {.184f * x, .600f, .330f}), at(l ? "shank_rl" : "shank_rr", {.196f * x, .404f, .214f}), .065f, HIT_LIMB); o.put(at(l ? "shank_rl" : "shank_rr", {.196f * x, .404f, .214f}), at(l ? "meta_rl" : "meta_rr", {.200f * x, .236f, .418f}), .055f, HIT_LIMB); o.put(at(l ? "meta_rl" : "meta_rr", {.200f * x, .236f, .418f}), at(l ? "foot_rl" : "foot_rr", {.202f * x, .040f, .335f}), .055f, HIT_LIMB);
        }
    }
    enemy_shown(e, {o.s, (size_t)o.n});
}
} // namespace bf::people
