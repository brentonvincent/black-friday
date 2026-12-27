// The Juggernaut's armor breaks in three steps: arms, legs, chest (docs/changes/ai.md). The plates come off where they sit, each with the bone that carried it, tumble to the floor and stay there.
#include "client/characters_internal.h"
#include <memory>
namespace bf::people {
namespace {
constexpr int SETS = 6;                                     // layers that may lie around; the oldest one nobody looks at goes first
enum Limb : u8 { TORSO, SHOULDER_R, LOWER_R, SHOULDER_L, LOWER_L, UPLEG_R, SHIN_R, UPLEG_L, SHIN_L, PARTS };
struct Piece { vec3 from, at, vel, spin, outside; quat turn; f32 high = .06f, wide = .15f; bool used = false, rests = false; };      // from: its middle when it broke off, outside: where its painted side looked. high: middle above the floor when it lies on its rim, wide: half its size
// Where the plates sit on the person in the rest pose (right side, meters), measured on fit_juggernaut_a.
struct Spot { u8 layer; Limb right, left; u8 bone_r, bone_l; vec3 mid, outside; f32 high, wide; };
const Spot SPOTS[] = {{0, SHOULDER_R, SHOULDER_L, ARM_R, ARM_L, {.240f, 1.490f, .034f}, {.80f, .60f, 0}, .070f, .13f}, {0, LOWER_R, LOWER_L, FORE_R, FORE_L, {.535f, 1.212f, .003f}, {.72f, .69f, -.10f}, .043f, .10f},
    {1, UPLEG_R, UPLEG_L, THIGH_R, THIGH_L, {.119f, .745f, -.157f}, {.10f, 0, -1}, .060f, .13f}, {1, SHIN_R, SHIN_L, CALF_R, CALF_L, {.129f, .318f, -.090f}, {.05f, 0, -1}, .068f, .14f}, {1, TORSO, TORSO, PELVIS, PELVIS, {0, .954f, .200f}, {0, 0, 1}, .036f, .16f}, {2, TORSO, TORSO, CHEST, CHEST, {0, 1.259f, -.179f}, {0, 0, -1}, .065f, .24f}};
struct Layer { MeshId mesh = 0; u64 mask = 0; vec4 tint; u32 key = 0; f32 age = 0; Piece piece[PARTS]; std::vector<mat4> first, bones; bool rests = false; };
std::vector<std::unique_ptr<Layer>> layers; u32 made = 0;

Limb limb_of(int bone) {
    switch (bone) { case CLAV_R: case ARM_R: return SHOULDER_R; case CLAV_L: case ARM_L: return SHOULDER_L; case FORE_R: case HAND_R: case FINGERS_R: case THUMB_R: case WEAPON: return LOWER_R; case FORE_L: case HAND_L: case FINGERS_L: case THUMB_L: case PROP_L: return LOWER_L;
        case THIGH_R: return UPLEG_R; case CALF_R: case FOOT_R: case TOE_R: return SHIN_R; case THIGH_L: return UPLEG_L; case CALF_L: case FOOT_L: case TOE_L: return SHIN_L; default: return TORSO; }
}
f32 dice(u32& n) { n = n * 1664525u + 1013904223u; return (f32)(n >> 8) / 16777216.f; }
void step(Piece& p, const CollisionWorld& w, f32 dt) {
    p.vel.y -= 9.81f * dt; vec3 go = p.vel * dt; if (const f32 l = length(go); l > 1e-5f) if (const RayHit h = w.ray(p.at, go / l, l + .05f, COL_BLOCKS_MOVE); h.hit && std::fabs(h.normal.y) < .5f) { p.vel.x *= -.2f; p.vel.z *= -.2f; go.x = go.z = 0; }
    p.at += go; if (const f32 s = length(p.spin); s > 1e-3f) p.turn = normalize(quat_axis(p.spin / s, s * dt) * p.turn);
    const vec3 a = rotate(p.turn, p.outside); const f32 lies = a.y, stands = p.high * std::fabs(a.y) + p.wide * std::sqrt(std::max(0.f, 1 - a.y * a.y)); const RayHit h = w.ray(p.at + vec3{0, .5f, 0}, {0, -1, 0}, 4.f, COL_BLOCKS_MOVE); const f32 floor = h.hit ? h.pos.y : p.at.y - 1; if (p.at.y > floor + stands) return;
    p.at.y = floor + stands; if (p.vel.y < -.9f) { p.vel = {p.vel.x * .62f, p.vel.y * -.26f, p.vel.z * .62f}; p.spin *= .45f; return; }
    // On the floor it tips over until it lies on its rim, the painted side up: a plate has no inside to look at.
    p.vel = {p.vel.x * std::exp(-7.f * dt), 0, p.vel.z * std::exp(-7.f * dt)}; p.spin *= std::exp(-11.f * dt); p.turn = normalize(nlerp(quat{}, quat_from_to(a, {0, 1, 0}), 1 - std::exp(-(6.f + 8.f * std::max(0.f, lies)) * dt)) * p.turn); p.rests = lies > .9995f && length2(p.vel) < 4e-3f && length2(p.spin) < .05f;
}
}

// 3 = all of it, 0 = none. `full` is the most armor seen on him and stays with the caller, 0 in the beginning. Whoever joins late and finds him hurt already works out what he had.
int plates_left(const Enemy& e, f32& full) {
    if (e.type != EnemyType::Juggernaut || !(e.armor >= 0) || !(e.hp_max > 0)) return 3;
    if (const f32 usual = edef(e.type).armor * std::sqrt(e.hp_max / edef(e.type).hp); full <= 0 && e.hp < e.hp_max) full = usual;
    full = std::max(full, e.armor); return full > 0 ? std::clamp((int)std::ceil(e.armor / full * 3.f - .001f), 0, 3) : 3;
}
void plates_fall(const Outfit& o, int layer, const mat4& x, const std::vector<mat4>& model, vec4 tint, vec3 vel, vec3 push, u32 seed) {
    const Rig& r = *rig(); if (layer < 0 || layer > 2 || model.size() != r.sk.bones.size()) return;
    auto one = std::make_unique<Layer>(); Layer& l = *one; l.mesh = o.mesh; l.mask = o.plate[layer]; l.tint = tint; l.key = scene_key(KeyKind::Debris, 60000 + made % 5000); u32 luck = seed * 2654435761u + made++ * 97u + 13u;
    l.first.resize(model.size()); model_to_skin(r.sk, model, l.first.data()); for (mat4& m : l.first) m = x * m; l.bones = l.first;
    const f32 size = length(x.col3(0)); const vec3 middle = mul_point(x, model[(size_t)r.b[SPINE2]].pos());
    for (const Spot& q : SPOTS) if (q.layer == layer) for (int side = 0; side < (q.right == q.left ? 1 : 2); side++) {
        const mat4& b = l.first[(size_t)r.b[side ? q.bone_l : q.bone_r]]; auto mirror = [&](vec3 a) { return side ? vec3{-a.x, a.y, a.z} : a; }; Piece& p = l.piece[side ? q.left : q.right]; p.used = true; p.from = p.at = mul_point(b, mirror(q.mid)); p.outside = normalize(mul_dir(b, mirror(q.outside))); p.high = q.high * size; p.wide = q.wide * size;
        vec3 away{p.at.x - middle.x, 0, p.at.z - middle.z}; away = length2(away) > 1e-4f ? normalize(away) : vec3{0, 0, 1}; p.vel = vel * .6f + away * lerpf(.6f, 1.4f, dice(luck)) + push * .7f + vec3{0, lerpf(.2f, 1.2f, dice(luck)), 0};
        // It turns just so far that it comes down with the painted side up, and spins a little around the upright.
        const f32 rise = p.at.y - x.m[3][1], secs = (p.vel.y + std::sqrt(std::max(.1f, p.vel.y * p.vel.y + 19.6f * rise))) / 9.81f; const vec3 over = cross(p.outside, vec3{0, 1, 0}); const f32 sine = length(over); if (sine > .02f) p.spin = over * (std::atan2(sine, p.outside.y) / sine / secs * lerpf(.70f, 1.10f, dice(luck))); p.spin += vec3{0, (dice(luck) - .5f) * 9.f, 0};
    }
    layers.push_back(std::move(one));
}
void plates_draw(const Sim& s, const View& v, Scene& out) {
    const f32 dt = std::min(out.dt, .05f); const Rig* r = rig(); if (!r) return;
    for (auto& q : layers) {
        Layer& l = *q; l.age += out.dt;
        if (!l.rests && dt > 0) {
            l.rests = true; for (Piece& p : l.piece) if (p.used && !p.rests) { for (int n = dt > .02f ? 3 : 1, i = 0; i < n && !p.rests; i++) step(p, s.world, dt / (f32)n); l.rests = l.rests && p.rests; }
            mat4 go[PARTS]; for (int i = 0; i < PARTS; i++) { const Piece& p = l.piece[i]; if (p.used) go[i] = mat_trs(p.at, p.turn) * mat_translate(-p.from); } for (int b = 0; b < BONES; b++) { const Limb n = limb_of(b); if (l.piece[n].used) l.bones[(size_t)r->b[b]] = go[n] * l.first[(size_t)r->b[b]]; }
        }
        if (l.mesh && l.mask) { DrawItem& d = out.skinned(l.mesh, mat4{}, mat4{}, l.bones, l.key, 0); d.tint = l.tint; d.submesh_mask = l.mask; }
    }
    if ((int)layers.size() <= SETS) return;
    auto middle = [](const Layer& l) { vec3 m; int n = 0; for (const Piece& p : l.piece) if (p.used) { m += p.at; n++; } return n ? m / (f32)n : m; }; size_t go = layers.size(); for (size_t i = 0; i < layers.size() && go == layers.size(); i++) if (!in_view(s, v, middle(*layers[i]))) go = i;
    if (go == layers.size() && (int)layers.size() > SETS * 2) go = 0;
    if (go < layers.size()) layers.erase(layers.begin() + (std::ptrdiff_t)go);
}
void plates_clear() { layers.clear(); }
int plates_lying(f32* lowest, bool* all_rest) {
    int n = 0; if (all_rest) *all_rest = true; for (auto& l : layers) for (const Piece& p : l->piece) if (p.used) { n++; if (lowest) *lowest = std::min(*lowest, p.at.y); if (all_rest) *all_rest = *all_rest && p.rests; } return n;
}
} // namespace bf::people
