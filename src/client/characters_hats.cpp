// A shot in the head that kills takes something off it: helmet, cap, gas mask or paper bag fly away, tumble to the floor and stay there for a while.
// An outfit is one mesh. So the piece that flies is that whole mesh with every bone but the head drawn together into one point. Below a helmet nobody modelled a skull, so the body that stays behind has its head drawn together in the neck and wears another one: the closed dark hood of the looter with the paper bag.
#include "client/characters_internal.h"
#include <memory>
namespace bf::people {
namespace {
constexpr int HATS = 12;                                    // that many lie around; the oldest one nobody looks at goes first
enum How : u8 { HELMET, CAP, BAG, MASK };                   // HELMET: another head. CAP: his own hood stays and is closed on top. BAG: his own head is complete. MASK: the hood over it stays
struct Kind { const char* mesh; How how; const char* words[2]; vec3 lo, hi; f32 hard; };      // words: the parts that fly (HELMET: everything on the head). lo, hi: how big that is, on the person in the rest pose. hard: 1 steel, 0 wool and paper
const Kind KINDS[] = {{"fit_assault", HELMET, {}, {-.133f, 1.560f, -.144f}, {.133f, 1.822f, .136f}, 1}, {"fit_paratrooper", HELMET, {}, {-.113f, 1.640f, -.125f}, {.113f, 1.816f, .147f}, 1}, {"fit_riot", HELMET, {}, {-.139f, 1.548f, -.179f}, {.139f, 1.836f, .162f}, 1},
    {"fit_handler", HELMET, {}, {-.110f, 1.650f, -.165f}, {.110f, 1.830f, .120f}, .35f}, {"fit_heavy", HELMET, {}, {-.138f, 1.500f, -.176f}, {.138f, 1.858f, .152f}, 1}, {"fit_juggernaut", HELMET, {}, {-.154f, 1.560f, -.219f}, {.154f, 1.866f, .182f}, 1}, {"fit_specialist", MASK, {"hard_specialist", "mask"}, {-.120f, 1.553f, -.137f}, {.120f, 1.700f, .010f}, .5f},
    {"fit_looter_b", CAP, {"beanie", "goggles"}, {-.105f, 1.650f, -.120f}, {.105f, 1.816f, .130f}, .1f}, {"fit_looter_d", CAP, {"beanie"}, {-.095f, 1.664f, -.097f}, {.095f, 1.816f, .129f}, 0}, {"fit_looter_f", CAP, {"beanie"}, {-.095f, 1.664f, -.097f}, {.095f, 1.816f, .129f}, 0},
    {"fit_looter_c", BAG, {"ga_bag"}, {-.150f, 1.504f, -.127f}, {.150f, 1.853f, .140f}, 0}, {"fit_looter_h", BAG, {"ga_bag"}, {-.150f, 1.504f, -.127f}, {.150f, 1.853f, .140f}, 0}, {"fit_looter_g", MASK, {"goggles"}, {-.113f, 1.645f, -.125f}, {.113f, 1.729f, -.016f}, .3f}};
struct Hat : Tumble { MeshId mesh = 0; u64 mask = 0; vec4 tint; u32 key = 0; mat4 head; vec3 from; std::vector<mat4> bones; };      // head: the matrix of his head bone when it came off, from: its middle at that moment
std::vector<std::unique_ptr<Hat>> hats; u32 made = 0;
f32 dice(u32& n) { n = n * 1664525u + 1013904223u; return (f32)(n >> 8) / 16777216.f; }
mat4 point_at(vec3 p) { mat4 m = mat_zero(); m.m[3][0] = p.x; m.m[3][1] = p.y; m.m[3][2] = p.z; m.m[3][3] = 1; return m; }
// One rigid piece with fourteen points on its hull: they push it off the floor and hold on to it, so it bounces, rolls and rocks to rest on whichever side it comes down.
void step(Tumble& h, const CollisionWorld& w, f32 dt) {
    const f32 inertia = (h.half.x * h.half.x + h.half.y * h.half.y + h.half.z * h.half.z) * .30f; h.vel.y -= 9.81f * dt; if (h.hard < .2f) { h.vel *= std::exp(-1.3f * dt); h.spin *= std::exp(-1.5f * dt); }      // wool and paper: the air slows them
    vec3 go = h.vel * dt; if (const f32 l = length(go); l > 1e-5f) if (const RayHit q = w.ray(h.at, go / l, l + h.half.z * .8f, COL_BLOCKS_MOVE); q.hit && std::fabs(q.normal.y) < .5f) { if (dot(h.vel, q.normal) < 0) h.vel = reflect(h.vel, q.normal) * (.15f + .3f * h.hard); go.x = go.z = 0; }
    h.at += go; if (const f32 s = length(h.spin); s > 1e-3f) h.turn = normalize(quat_axis(h.spin / s, s * dt) * h.turn);
    const RayHit g = w.ray(h.at + vec3{0, .25f, 0}, {0, -1, 0}, 5.f, COL_BLOCKS_MOVE); h.floor = g.hit ? g.pos.y : h.at.y - 1; f32 deep = 0; int touch = 0; const f32 back = .12f + .30f * h.hard, grip = .75f - .25f * h.hard;
    for (int i = 0; i < 14; i++) {
        const f32 c = h.corner; const vec3 p = i < 8 ? vec3{i & 1 ? c : -c, i & 2 ? c : -c, i & 4 ? c : -c} : i < 10 ? vec3{i & 1 ? 1.f : -1.f, 0, 0} : i < 12 ? vec3{0, i & 1 ? 1.f : -1.f, 0} : vec3{0, 0, i & 1 ? 1.f : -1.f}, r = rotate(h.turn, p * h.half); const f32 low = h.floor + .004f - (h.at.y + r.y); if (low <= 0) continue;
        deep = std::max(deep, low); touch++; const vec3 v = h.vel + cross(h.spin, r); if (v.y >= 0) continue;
        const vec3 rn = cross(r, {0, 1, 0}); const f32 j = -(1 + (v.y < -.7f ? back : 0.f)) * v.y / (1 + length2(rn) / inertia); h.vel.y += j; h.spin += rn * (j / inertia);
        vec3 t{v.x, 0, v.z}; if (const f32 s = length(t); s > 1e-4f) { t = t / s; const vec3 rt = cross(r, t); const f32 f = std::min(grip * j, s / (1 + length2(rt) / inertia)); h.vel -= t * f; h.spin -= rt * (f / inertia); }
    }
    h.at.y += deep; if (!touch) { h.still = 0; return; }
    const f32 slow = std::exp(-(1.6f + 5.f * (1 - h.hard)) * dt); h.vel.x *= slow; h.vel.z *= slow; h.spin *= std::exp(-(2.2f + 6.f * (1 - h.hard)) * dt); h.still = length2(h.vel) < .02f && length2(h.spin) < .35f ? h.still + dt : 0; h.rests = h.still > .22f;
}
const Kind* kind_of(const std::string& mesh) { for (const Kind& k : KINDS) if (mesh.starts_with(k.mesh)) return &k; return nullptr; }
u64 parts(const std::vector<std::string>& names, std::initializer_list<const char*> words) { u64 m = 0; for (size_t i = 0; i < names.size() && i < 64; i++) for (const char* w : words) if (w && names[i].find(w) != std::string::npos) m |= 1ull << i; return m; }
}

void tumble(Tumble& h, const CollisionWorld& w, f32 dt) { if (!h.rests && dt > 0) for (int n = std::clamp((int)std::ceil(dt * 240 - .01f), 1, 12), i = 0; i < n && !h.rests; i++) step(h, w, dt / (f32)n); }
// x, model: where he is and how he stands. from: the way of the bullet, hard: how hard it hits (1 = a rifle). What stays behind on his shoulders is returned, for bare_draw().
Bare hat_off(const Outfit& o, const mat4& x, const std::vector<mat4>& model, vec4 tint, vec3 vel, vec3 from, f32 hard, u32 seed) {
    Bare b; const Rig* r = rig(); if (!r || !o.mesh || model.size() != r->sk.bones.size()) return b;
    const MeshInfo& m = gfx_mesh_info(o.mesh); const Kind* k = kind_of(m.name); if (!k) return b;
    const u64 all = m.submeshes.size() >= 64 ? ~0ull : (1ull << m.submeshes.size()) - 1, own = parts(m.submeshes, {"balaclava", "chr_skin", "_led"}) & ~parts(m.submeshes, {"_led_case"}), flies = k->how == HELMET ? all & ~own : parts(m.submeshes, {k->words[0], k->words[1]}); if (!flies) return b;
    b.how = (u8)(k->how + 1); if (k->how == HELMET) b.gone = own; else if (k->how != MASK) b.gone = flies; else { b.shell = parts(m.submeshes, {"hard_specialist"}); b.gone = flies & ~b.shell; }
    auto one = std::make_unique<Hat>(); Hat& h = *one; h.mesh = o.mesh; h.mask = flies; h.tint = tint; h.key = scene_key(KeyKind::Debris, 50000 + made++ % 5000); h.hard = k->hard; u32 luck = seed * 2654435761u + made * 97u + 13u;
    std::vector<mat4> skin(model.size()); model_to_skin(r->sk, model, skin.data()); h.head = x * skin[(size_t)r->b[HEAD]]; const f32 size = length(x.col3(0)); h.from = h.at = mul_point(h.head, (k->lo + k->hi) * .5f); h.half = (k->hi - k->lo) * (.5f * size); h.bones.resize(model.size());
    // It is thrown up and away from the shot, its front goes over backward. A soft one only comes off.
    const vec3 way = normalize(vec3{from.x, 0, from.z}), side{-way.z, 0, way.x}; const f32 go = (.75f + .25f * hard) * lerpf(.8f, 1.25f, dice(luck)); h.turn = {}; h.vel = vel * .7f + way * (1.9f * go) + vec3{0, lerpf(2.0f, 3.1f, dice(luck)) * go, 0} + side * ((dice(luck) - .5f) * 1.6f);
    h.spin = cross(vec3{0, 1, 0}, way) * (lerpf(7.f, 14.f, dice(luck)) * go) + vec3{0, (dice(luck) - .5f) * 10.f, 0} + way * ((dice(luck) - .5f) * 5.f); hats.push_back(std::move(one)); return b;
}
// The body it came off. skin: all his bones, ready to draw. neck: where his head sits on it, in his own space.
void bare_draw(Scene& out, const Bare& b, MeshId mesh, const mat4& x, const std::vector<mat4>& skin, vec3 neck, u32 key, vec4 tint, u64 gone) {
    static std::vector<mat4> own; const Rig* r = rig(); if (!r || skin.size() != r->sk.bones.size()) return;
    const size_t head = (size_t)r->b[HEAD]; own = skin; own[head] = point_at(neck); auto draw = [&](MeshId m, u32 part, u64 mask, vec4 color) { if (!m || !mask) return; DrawItem& d = out.skinned(m, x, x, own, key + part, 0); d.tint = color; d.submesh_mask = mask; };
    if (b.how == HELMET + 1) draw(mesh, 0, ~(gone | b.gone), tint); else if (b.shell) draw(mesh, 2, b.shell, tint);
    if (b.how != HELMET + 1 && b.how != CAP + 1) return;
    static MeshId hood = 0; static u64 mask = 0; if (!hood) { hood = gfx_mesh("fit_looter_c"); mask = parts(gfx_mesh_info(hood).submeshes, {"balaclava", "chr_skin"}); }
    own = skin; if (b.how == CAP + 1) { for (mat4& m : own) m = point_at(neck); const vec3 mid{0, 1.70f, 0}; own[head] = skin[head] * mat_translate(mid) * mat_scale({.982f, .982f, .982f}) * mat_translate(-mid); }      // it closes his own hood from inside
    draw(hood, 3, mask, {1, 1, 1, 1});
}
void hats_draw(const Sim& s, const View& v, Scene& out) {
    const f32 dt = std::min(out.dt, .05f); const Rig* r = rig(); if (!r) return;
    for (auto& q : hats) {
        Hat& h = *q; tumble(h, s.world, dt);
        for (mat4& m : h.bones) m = point_at(h.at);
        h.bones[(size_t)r->b[HEAD]] = mat_trs(h.at, h.turn) * mat_translate(-h.from) * h.head; DrawItem& d = out.skinned(h.mesh, mat4{}, mat4{}, h.bones, h.key, 0); d.tint = h.tint; d.submesh_mask = h.mask;
    }
    if ((int)hats.size() <= HATS) return;
    size_t go = hats.size(); for (size_t i = 0; i < hats.size() && go == hats.size(); i++) if (!in_view(s, v, hats[i]->at)) go = i;
    if (go == hats.size() && (int)hats.size() > HATS * 2) go = 0;
    if (go < hats.size()) hats.erase(hats.begin() + (std::ptrdiff_t)go);
}
void hats_clear() { hats.clear(); }
int hats_lying(f32* lowest, bool* all_rest) { if (all_rest) *all_rest = true; for (auto& h : hats) { if (lowest) *lowest = std::min(*lowest, h->at.y - h->floor); if (all_rest) *all_rest = *all_rest && h->rests; } return (int)hats.size(); }
} // namespace bf::people
