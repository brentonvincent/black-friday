// Collects one frame's draw items. Remembers last frame's transforms and bones per key, which the renderer needs for motion vectors.
#include "client/client.h"
namespace bf {
void Scene::begin(f64 t, f32 d) {
    draws.clear(); bones.clear(); prev_bones.clear(); lights.clear(); sprites.clear(); beams.clear(); hidden.clear(); ui.clear(); dt = d; time = t; frame_no++;
    // Bone buffers are reused, never freed while an object stays visible. An empty list means "not drawn in that frame".
    last_bones.swap(this_bones);
    std::erase_if(last_bones, [](auto& e) { return e.second.empty(); }); std::erase_if(this_bones, [&](auto& e) { return !last_bones.count(e.first); });
    for (auto& e : this_bones) e.second.clear();
    if (frame_no % 512 == 0) std::erase_if(past, [&](auto& e) { return frame_no - e.second.frame > 256; });
    UiDrawList keep = std::move(ui); f32 w = keep.width, h = keep.height, px = keep.px; ui = std::move(keep); frame = FrameInput{}; ui.width = w; ui.height = h; ui.px = px;
    frame.time = t; frame.dt = d;
}
void Scene::finish() {
    frame.draws = draws; frame.bones = bones; frame.prev_bones = prev_bones; frame.lights = lights; frame.sprites = sprites; frame.beams = beams; frame.hidden_instances = hidden; frame.ui = &ui;
}
DrawItem& Scene::rigid(MeshId m, const mat4& x, const mat4& prev, u32 key, u32 flags) {
    DrawItem d; d.mesh = m; d.xform = x; d.prev_xform = prev; d.key = key; d.flags = flags; draws.push_back(d); return draws.back();
}
DrawItem& Scene::moving(MeshId m, const mat4& x, u32 key, u32 flags) {
    Past& p = past[(u64)m << 32 | key]; mat4 prev = p.frame + 1 == frame_no ? p.x : x; p.frame = frame_no; p.x = x; return rigid(m, x, prev, key, flags);
}
DrawItem& Scene::skinned(MeshId m, const mat4& x, const mat4& prev, std::span<const mat4> skin, u32 key, u32 flags) {
    // Several meshes of one person (body, vest, helmet) share the key and the pose: store the bones once.
    std::vector<mat4>& now = this_bones[key]; auto old = last_bones.find(key); i32 at = (i32)bones.size();
    bones.insert(bones.end(), skin.begin(), skin.end());
    if (old != last_bones.end() && old->second.size() == skin.size()) prev_bones.insert(prev_bones.end(), old->second.begin(), old->second.end()); else prev_bones.insert(prev_bones.end(), skin.begin(), skin.end());
    now.assign(skin.begin(), skin.end()); DrawItem& d = rigid(m, x, prev, key, flags); d.bones = d.prev_bones = at; return d;
}
void Scene::outlines() {
    const Camera& c = frame.cam; const f32 focal = ui.height * .5f / std::tan(c.fov_y * .5f); const vec3 right = rotate(c.rot, {1, 0, 0}), up = rotate(c.rot, {0, 1, 0}), ahead = rotate(c.rot, {0, 0, -1});
    UiCmd cmd; cmd.first_index = (u32)ui.indices.size();
    auto line = [&](vec3 a, vec3 b, vec4 k, f32 w) {        // camera space in, clipped at the eye
        constexpr f32 NEAR = .1f; if (a.z < NEAR && b.z < NEAR) return; if (a.z < NEAR) a = lerp(a, b, (NEAR - a.z) / (b.z - a.z)); if (b.z < NEAR) b = lerp(b, a, (NEAR - b.z) / (a.z - b.z));
        vec2 p{ui.width * .5f + a.x / a.z * focal, ui.height * .5f - a.y / a.z * focal}, q{ui.width * .5f + b.x / b.z * focal, ui.height * .5f - b.y / b.z * focal}, d = q - p; const f32 l = std::sqrt(d.x * d.x + d.y * d.y); if (l < .01f) return;
        const vec2 n{-d.y / l * w, d.x / l * w}; const f32 m = std::max({k.x, k.y, k.z, .001f}); const Color col{(u8)(k.x / m * 255.f), (u8)(k.y / m * 255.f), (u8)(k.z / m * 255.f), 235}; const u32 at = (u32)ui.verts.size();
        for (vec2 v : {p + n, q + n, q - n, p - n}) { UiVertex x; x.pos = v; x.color = col; ui.verts.push_back(x); } for (u32 i : {0u, 1u, 2u, 0u, 2u, 3u}) ui.indices.push_back(at + i);
    };
    auto see = [&](vec3 p) { p = p - c.pos; return vec3{dot(p, right), dot(p, up), dot(p, ahead)}; };
    auto circle = [&](vec3 mid, f32 r, vec4 k, f32 w) { vec3 m = see(mid), last = m + vec3{r, 0, 0}; for (int i = 1; i <= 20; i++) { const f32 a = (f32)i * TAU / 20.f; vec3 now = m + vec3{std::cos(a) * r, std::sin(a) * r, 0}; line(last, now, k, w); last = now; } };
    for (const Sprite& q : sprites) circle(q.pos, q.size * .5f, q.color, .8f);
    for (const Beam& b : beams) line(see(b.a), see(b.b), b.color, std::max(.8f, b.width * focal / std::max(.5f, see(b.a).z) * .5f));
    for (const Light& l : lights) { const vec4 k{l.color.x, l.color.y, l.color.z, 1}; const vec3 m = see(l.pos); for (vec3 o : {vec3{.12f, 0, 0}, vec3{0, .12f, 0}}) line(m - o, m + o, k, 1.2f); if (l.type == LightType::Spot) line(m, see(l.pos + l.dir * 1.5f), k, 1.f); }
    cmd.index_count = (u32)ui.indices.size() - cmd.first_index; if (cmd.index_count) ui.cmds.push_back(cmd);
}
} // namespace bf
