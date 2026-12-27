// Renderer viewer: turns meshes, materials or a map into PNG files without opening a window. Run without arguments it is a self-test.
// Examples are at the top of src/gfx/README.md, all options in usage().
#include "gfx/internal.h"
#include <cstdlib>
using namespace bf;
static void usage() {
    std::puts("Pictures of game assets, drawn by the game's own renderer. No window is opened.\n"
        "  --mesh a,b,c       meshes from data/mesh, side by side            --mat a,b,c | all   a ball and a box of each material\n"
        "  --map store        a level, with --marker <camera>[,<camera>...] | all, or --cam x,y,z,yaw,pitch (degrees, yaw 0 looks along -Z, left is positive);\n"
        "                     several cameras: --out store.png becomes store_hero.png, store_toys.png ...\n"
        "  --tex name         one texture from data/tex, flat\n"
        "  --anim run_f       pose for animated meshes (clip of their skeleton), --at 0.35 = seconds into the clip\n"
        "  --gun wpn_ar,att_holo@optic   first-person view of a weapon, more parts on its sockets, with --gunpos x,y,z (meters right, up, forward; default 0.14,-0.13,0.34)\n"
        "  --outline r,g,b    outline around the meshes        --post damage=1,blur=0.5,...   any field of PostParams        --hide 3,17   hide map instances\n"
        "  --out file.png     default shot.png                               --size 1600x900\n"
        "  --yaw d --pitch d  walk around the object (0 = its front)         --dist m   --fov deg   --turn n   n sides in one picture\n"
        "  --light store|studio|flash|dark|darkflash (map: all circuits off)  --wet 0..1   --tint r,g,b   --floor material|none\n"
        "  --hour 4.5         the sky of this wave, on maps whose card has hours (default 1)\n"
        "  --groups 12,15     only the lamps of these light groups (0 sky, 1-11 departments, 12 red lamps, 13 props, 14 TV wall, 15 lot)\n"
        "  --black x,z,r      a patch of that radius where the store's own light is gone (several with ;)\n"
        "  --place chr_dog@4,1,30;cart@6   things in the level, standing in front of the camera and looking at it: meters away, to the right, degrees turned (poses with --anim)\n"
        "  --decal scorch@.5,.8,1.2;bullet_concrete@.6,.4   marks where the camera sees the place (0..1 from the left and from the top), meters wide; the picture's own number behind that\n"
        "  --sprite smoke@.5,.5,4,1.5,8;glow@.3,.5,6,.4,0,8   particles: place in the picture, meters away, meters wide, frame, strength (above 0: a glow that adds light)\n"
        "  --film 16          writes the last 16 frames one by one (a_00.png ...): what flickers, what smears (with --move)\n"
        "  --scale .67        draw smaller and let the anti-aliasing bring it to full size\n"
        "  --rt off|medium|high   ray tracing, otherwise as in the quality preset\n"
        "  --view albedo|normal|rough|metal|ao|diffuse|specular|reflection|lights|lod|motion|uv|lightmap|flat      one ingredient of the picture\n"
        "  --lod n            force a detail level                           --quality low|medium|high|ultra\n"
        "  --frames n         frames drawn before the picture (default 24)   --time s   --lightning 0..1   --rain 0..1\n"
        "  --move x,y,z,yaw,pitch   the picture is taken at the end of this camera movement (meters per second right, up, forward; degrees per second)\n"
        "  --bench seconds    print times per pass                           --validation   Vulkan checks");
}
static std::vector<std::string> split(const std::string& s, char c) { std::vector<std::string> v; size_t a = 0; while (a <= s.size()) { size_t b = s.find(c, a); if (b == std::string::npos) b = s.size(); if (b > a) v.push_back(s.substr(a, b - a)); a = b + 1; } return v; }
static u32 view_id(const std::string& s) { const char* n[] = {"final", "albedo", "normal", "rough", "metal", "ao", "diffuse", "specular", "reflection", "lights", "lod", "motion", "uv", "lightmap", "flat"}; for (u32 i = 0; i < std::size(n); i++) if (s == n[i]) return i; std::fprintf(stderr, "unknown --view %s\n", s.c_str()); return 0; }

// Poses for animated meshes: a tiny reader for anim/<skeleton>.bfs/.bfa (the game itself uses src/anim).
struct Rig { std::vector<BoneRecord> bones; std::vector<ClipRecord> clips; std::vector<BoneKey> keys; };
static bool rig_load(const std::string& n, Rig& r) {
    std::vector<u8> s, a; if (!vfs_read("anim/" + n + ".bfs", s) || s.size() < 8) return false;
    SkeletonHeader h; std::memcpy(&h, s.data(), 8); if (h.magic != BFS_MAGIC || s.size() < 8 + h.bone_count * sizeof(BoneRecord)) return false;
    r.bones.resize(h.bone_count); std::memcpy(r.bones.data(), s.data() + 8, h.bone_count * sizeof(BoneRecord)); if (!vfs_read("anim/" + n + ".bfa", a) || a.size() < 12) return true;
    ClipFileHeader c; std::memcpy(&c, a.data(), 12); size_t at = 12 + c.clip_count * sizeof(ClipRecord); if (c.magic != BFA_MAGIC || c.bone_count != h.bone_count || a.size() < at) return true;
    r.clips.resize(c.clip_count); std::memcpy(r.clips.data(), a.data() + 12, c.clip_count * sizeof(ClipRecord)); r.keys.resize((a.size() - at) / sizeof(BoneKey)); std::memcpy(r.keys.data(), a.data() + at, r.keys.size() * sizeof(BoneKey)); return true;
}
static void rig_pose(const Rig& r, const std::string& clip, f32 t, std::vector<mat4>& out) {
    const ClipRecord* c = nullptr; for (auto& k : r.clips) if (clip == k.name) c = &k;
    static bool told = false; if (!c && !clip.empty() && !told) { told = true; std::fprintf(stderr, "no clip \"%s\"; there are:", clip.c_str()); for (auto& k : r.clips) std::fprintf(stderr, " %s", k.name); std::fprintf(stderr, "\n"); }
    size_t n = r.bones.size(), base = out.size(); std::vector<mat4> model(n); f32 f = c ? t * c->fps : 0; u32 a = 0, b = 0; if (c && c->frame_count) { f = c->flags & CLIP_LOOP ? std::fmod(f, (f32)std::max(1u, c->frame_count - 1)) : std::min(f, (f32)(c->frame_count - 1)); a = (u32)f; b = std::min(a + 1, c->frame_count - 1); }
    for (size_t i = 0; i < n; i++) {
        const BoneRecord& q = r.bones[i]; quat rot{q.bind_r[0], q.bind_r[1], q.bind_r[2], q.bind_r[3]}; vec3 pos{q.bind_t[0], q.bind_t[1], q.bind_t[2]};
        if (c && c->frame_count && ((size_t)c->first_frame + b + 1) * n <= r.keys.size()) { auto key = [&](u32 k, quat& kr, vec3& kp) { const BoneKey& x = r.keys[((size_t)c->first_frame + k) * n + i]; kr = normalize(quat{x.r[0] / 32767.f, x.r[1] / 32767.f, x.r[2] / 32767.f, x.r[3] / 32767.f}); kp = {x.t[0], x.t[1], x.t[2]}; }; quat r0, r1; vec3 p0, p1; key(a, r0, p0); key(b, r1, p1); f32 w = f - (f32)a; rot = slerp(r0, r1, w); pos = lerp(p0, p1, w); }
        mat4 l = mat_trs(pos, rot, {1, 1, 1}); model[i] = q.parent >= 0 && (size_t)q.parent < i ? model[(size_t)q.parent] * l : l; mat4 inv; std::memcpy(&inv.m[0][0], q.inv_bind, 64); out.push_back(model[i] * inv);
    }
    (void)base;
}

// The sky of a wave from the card of the map. The game does it with card_hour() of game/map_card.h.
static Sky hour_of(const std::string& map, f32 wave) {
    const std::string path = "map/" + map + "_card.json"; Json j; Sky last; f32 at = 0; if (map == "store" || !vfs_exists(path) || !json_load(path, j)) return last;
    for (size_t i = 0; i < j["hours"].size(); i++) { const Json& q = j["hours"][i]; const f32 w = q["wave"].num((f32)i + 1); const Sky s{1, q["sun_high"].num(), q["sun_side"].num(), q["zenith"].v3(), q["horizon"].v3(), q["sun"].v3(), q["stars"].num(), q["haze"].num(), q["clouds"].num()}; if (w >= wave) return i ? sky_blend(last, s, (wave - at) / std::max(w - at, .01f)) : s; last = s; at = w; }
    return last;
}

// The flashlight in the player's hand, with the numbers of src/client/world_lights.cpp: it dims when a wall is right in front of it, and the lit spot lights up the room around it.
static void hand_lamp(std::vector<Light>& out, const Camera& c, const BoxWorld& walls) {
    const vec3 right = rotate(c.rot, {1, 0, 0}), d = rotate(c.rot, {0, 0, -1}), at = c.pos + right * .17f - vec3{0, .15f, 0} + d * .10f; f32 t = 34.f; vec3 n{0, 1, 0}; bool hit = walls.ray(at, d, 34.f, t, n); if (!hit) t = 34.f;
    if (d.y < 0 && at.y > 0 && at.y / -d.y < t) { t = at.y / -d.y; n = {0, 1, 0}; hit = true; }                                                       // the ground is not a box
    const f32 power = 1300.f * lerpf(.6f, 1.f, smooth01((t - 1.f) / 11.f));
    Light l; l.type = LightType::Spot; l.flags = LIGHT_VOLUMETRIC | LIGHT_SOFT_NEAR | LIGHT_SHADOW; l.pos = at; l.dir = d; l.color = {.96f, .98f, 1.f}; l.intensity = power; l.radius = 40.f; l.cos_inner = std::cos(6.5f * DEG); l.cos_outer = std::cos(32.f * DEG); l.source_radius = .025f; out.push_back(l);
    if (hit) { Light b; b.type = LightType::Point; b.pos = at + d * (t - std::min(1.6f, .4f * t)) + n * .15f; b.color = {1.f, .96f, .90f}; b.intensity = power * .012f * sat(1.2f - t / 34.f); b.radius = 13.f; b.source_radius = 1.2f; out.push_back(b); }
}
struct Scene { std::vector<mat4> bones, old_bones; std::vector<DrawItem> draws; std::vector<Light> lights; std::vector<Sprite> sprites; FrameInput in; UiDrawList ui; };
static void item(Scene& s, const char* mesh, vec3 pos, f32 yaw = 0, vec3 scale = {1, 1, 1}, vec4 tint = {1, 1, 1, 1}) { DrawItem d; d.mesh = gfx_mesh(mesh); d.xform = d.prev_xform = mat_trs(pos, quat_yaw(yaw), scale); d.tint = tint; d.key = (u32)s.draws.size() + 1; s.draws.push_back(d); }
static void lamp(Scene& s, vec3 at, vec3 to, vec3 color, f32 intensity, f32 half_deg, bool shadow, f32 size) { Light l; l.type = LightType::Spot; l.flags = shadow ? LIGHT_SHADOW : 0; l.pos = at; l.dir = normalize(to - at); l.color = color; l.intensity = intensity; l.radius = 30; l.cos_outer = std::cos(half_deg * DEG); l.cos_inner = std::cos(half_deg * .55f * DEG); l.source_radius = size; s.lights.push_back(l); }
static void light_rig(Scene& s, const std::string& kind, const aabb& b, const Camera& cam) {
    vec3 c = b.center(); f32 r = std::max(1.f, length(b.half())), h = b.hi.y + 2.4f + r * .6f; vec3 warm{1.f, .76f, .5f}, cool{.62f, .76f, 1.f}, fwd = rotate(cam.rot, {0, 0, -1}), right = rotate(cam.rot, {1, 0, 0}); vec3 f2 = normalize(vec3{fwd.x, 0, fwd.z}); f32 k = h * h * .55f;
    if (kind == "studio") { s.in.group_light[0] = {.62f, .64f, .68f}; lamp(s, c - f2 * r * 1.6f + right * r * 1.4f + vec3{0, h, 0}, c, {1, .97f, .92f}, k * 7.f, 60, true, .5f); lamp(s, c - f2 * r * 1.4f - right * r * 2.f + vec3{0, h * .6f, 0}, c, {.9f, .95f, 1.f}, k * 2.4f, 65, false, .5f); lamp(s, c + f2 * r * 2.2f + vec3{0, h, 0}, c, {1, 1, 1}, k * 4.f, 60, true, .4f); return; }
    if (kind == "flash" || kind == "dark") s.in.group_light[0] = cool * .06f; else { s.in.group_light[0] = cool * .16f; lamp(s, {c.x + right.x * r * .9f - f2.x * r * .6f, h, c.z + right.z * r * .9f - f2.z * r * .6f}, {c.x + right.x * r * .5f, 0, c.z + right.z * r * .5f}, warm, k * 4.6f, 64, true, .35f); lamp(s, {c.x + f2.x * (r * 1.7f + 1.5f) - right.x * r, h + .6f, c.z + f2.z * (r * 1.7f + 1.5f) - right.z * r}, {c.x, 0, c.z}, warm, k * 5.2f, 66, true, .35f); lamp(s, {c.x - right.x * (r * 2.5f + 2.f), h, c.z - right.z * (r * 2.5f + 2.f)}, {c.x - right.x * r, 0, c.z - right.z * r}, cool, k * 1.7f, 66, false, .5f); }
    if (kind == "flash") lamp(s, cam.pos + right * .22f + rotate(cam.rot, {0, -.16f, 0}), cam.pos + fwd * 6.f, {1.f, .96f, .88f}, 420.f, 21, true, .03f);
}
static void frame_mesh(Camera& cam, const aabb& b, f32 yaw, f32 pitch, f32 dist_m, f32 fov, f32 aspect) {
    vec3 c = b.center(); cam.fov_y = fov * DEG; vec3 d = dir_from_yaw_pitch(yaw * DEG, pitch * DEG); cam.rot = quat_yaw_pitch_roll(yaw * DEG + PI, -pitch * DEG, 0);
    if (dist_m <= 0) { vec3 r = rotate(cam.rot, {1, 0, 0}), u = rotate(cam.rot, {0, 1, 0}), h = b.half(); f32 ty = std::tan(cam.fov_y * .5f), tx = ty * aspect; dist_m = 0; for (int k = 0; k < 8; k++) { vec3 q{k & 1 ? h.x : -h.x, k & 2 ? h.y : -h.y, k & 4 ? h.z : -h.z}; f32 toward = dot(q, d); dist_m = std::max({dist_m, toward + std::fabs(dot(q, r)) / tx, toward + std::fabs(dot(q, u)) / ty}); } dist_m *= 1.12f; }
    cam.pos = c + d * std::max(dist_m, .05f); cam.znear = std::min(.05f, dist_m * .1f); if (cam.pos.y < .03f) cam.pos.y = .03f;
}
static vec3 view_ray(const Camera& c, f32 x, f32 y, f32 aspect) { const f32 t = std::tan(c.fov_y * .5f); return normalize(rotate(c.rot, {(x * 2.f - 1.f) * t * aspect, (1.f - y * 2.f) * t, -1.f})); }      // x, y: 0..1 from the left and from the top
// --decal and --sprite
static void put_marks(Scene& s, const std::string& decal, const std::string& sprite, const BoxWorld& walls, f32 aspect) {
    const Camera& c = s.in.cam; gfx_clear_decals(); s.sprites.clear();
    for (const std::string& p : split(decal, ';')) {
        size_t at = p.find('@'); f32 x = .5f, y = .5f, w = .15f, frame = 0; if (at != std::string::npos) std::sscanf(p.c_str() + at + 1, "%f,%f,%f,%f", &x, &y, &w, &frame);
        const vec3 d = view_ray(c, x, y, aspect); vec3 n{0, 1, 0}; f32 t = 60; bool hit = walls.ray(c.pos, d, 60, t, n); if (d.y < 0 && c.pos.y / -d.y < (hit ? t : 1e9f)) { t = c.pos.y / -d.y; n = {0, 1, 0}; hit = true; }
        if (!hit) { std::fprintf(stderr, "decal %s: nothing there\n", p.c_str()); continue; }
        Decal q; q.pos = c.pos + d * t; const vec3 up = std::fabs(n.y) > .9f ? vec3{0, 0, -1} : vec3{0, 1, 0}, r = normalize(cross(up, n)), u = cross(n, r); mat4 m; for (int k = 0; k < 3; k++) { m.m[0][k] = (&r.x)[k]; m.m[1][k] = (&u.x)[k]; m.m[2][k] = (&n.x)[k]; } q.rot = quat_from_mat(m); q.size = {w, w, std::max(.12f, w * .4f)}; q.tex = fx_sprite(p.substr(0, at)); q.frame = frame; q.rough = p.starts_with("blood") ? .12f : -1.f; q.life = 1e6f; gfx_add_decal(q);
    }
    for (const std::string& p : split(sprite, ';')) {
        size_t at = p.find('@'); f32 x = .5f, y = .5f, away = 4, w = 1, frame = 0, power = 0; if (at != std::string::npos) std::sscanf(p.c_str() + at + 1, "%f,%f,%f,%f,%f,%f", &x, &y, &away, &w, &frame, &power);
        Sprite q; q.pos = c.pos + view_ray(c, x, y, aspect) * away; q.size = w; q.frame = frame; q.tex = fx_sprite(p.substr(0, at)); q.flags = power > 0 ? SPRITE_ADDITIVE | SPRITE_SOFT : SPRITE_LIT | SPRITE_SOFT; if (power > 0) q.color = {power, power, power, 1}; s.sprites.push_back(q);
    }
    s.in.sprites = s.sprites;
}
struct Placed { size_t draw = 0; f32 away = 3, right = 0, turn = 0; };      // --place
struct Bright { f64 mean = 0, middle = 0, tenth = 0, black = 0; };      // the same four numbers as tools/brightness.py
static Bright brightness(const std::vector<u8>& p) { Bright b; size_t n = p.size() / 4; if (!n) return b; std::vector<u32> h(256, 0); for (size_t i = 0; i < n; i++) { f64 v = .2126 * p[i * 4] + .7152 * p[i * 4 + 1] + .0722 * p[i * 4 + 2]; b.mean += v; h[(size_t)v]++; } b.mean /= (f64)n; auto q = [&](f64 t) { size_t s = 0; for (int i = 0; i < 256; i++) if ((s += h[(size_t)i]) >= (size_t)(t * (f64)n)) return (f64)i; return 255.; }; b.middle = q(.5); b.tenth = q(.1); size_t k = 0; for (int i = 0; i < 16; i++) k += h[(size_t)i]; b.black = 100. * (f64)k / (f64)n; return b; }
static f64 mean_brightness(f64* spread = nullptr) { std::vector<u8> p; if (!img_read(R.final, 0, p)) return -1; f64 s = 0, q = 0; size_t n = p.size() / 4; for (size_t i = 0; i < n; i++) { f64 v = (p[i * 4] + p[i * 4 + 1] + p[i * 4 + 2]) / 765.0; s += v; q += v * v; } s /= (f64)n; if (spread) *spread = std::sqrt(std::max(0.0, q / (f64)n - s * s)); return s; }

int main(int argc, char** argv) {
    std::string mesh, mat, map, marker, cam_s, out = "shot.png", light = "store", view, tex, floor_mat = "concrete_polished", quality = "high"; std::string anim, gun, gunpos, outline, post, hide, move, black, groups, place, decal, sprite, rt; f32 scale = 0; int film = 0; f32 at = 0; int w = 1600, h = 900, turn = 1, frames = 24, lod = -1; f32 yaw = 32, pitch = 14, dist_m = 0, fov = 34, wet = .35f, bench = 0, time_s = 10, flash = 0, rain = 0, hour = 1; vec4 tint{1, 1, 1, 1}; bool validation = false, selftest = argc == 1;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i]; auto next = [&]() -> std::string { if (i + 1 >= argc) { std::fprintf(stderr, "%s needs a value\n", a.c_str()); std::exit(2); } return argv[++i]; }; auto num = [&] { return (f32)std::atof(next().c_str()); };
        if (a == "--mesh") mesh = next(); else if (a == "--mat") mat = next(); else if (a == "--map") map = next(); else if (a == "--marker") marker = next(); else if (a == "--cam") cam_s = next(); else if (a == "--out") out = next(); else if (a == "--light") light = next(); else if (a == "--view") view = next(); else if (a == "--tex") tex = next(); else if (a == "--floor") floor_mat = next(); else if (a == "--quality") quality = next();
        else if (a == "--size") { std::string s = next(); std::sscanf(s.c_str(), "%dx%d", &w, &h); } else if (a == "--turn") turn = std::max(1, (int)num()); else if (a == "--frames") frames = std::max(1, (int)num()); else if (a == "--lod") lod = (int)num(); else if (a == "--hour") hour = num(); else if (a == "--yaw") yaw = num(); else if (a == "--pitch") pitch = num(); else if (a == "--dist") dist_m = num(); else if (a == "--fov") fov = num(); else if (a == "--wet") wet = num(); else if (a == "--bench") bench = num(); else if (a == "--time") time_s = num(); else if (a == "--lightning") flash = num(); else if (a == "--rain") rain = num();
        else if (a == "--anim") anim = next(); else if (a == "--at") at = num(); else if (a == "--gun") gun = next(); else if (a == "--gunpos") gunpos = next(); else if (a == "--outline") outline = next(); else if (a == "--post") post = next(); else if (a == "--hide") hide = next(); else if (a == "--move") move = next(); else if (a == "--black") black = next(); else if (a == "--groups") groups = next(); else if (a == "--place") place = next(); else if (a == "--decal") decal = next(); else if (a == "--sprite") sprite = next(); else if (a == "--scale") scale = num(); else if (a == "--rt") rt = next(); else if (a == "--film") film = (int)num();
        else if (a == "--tint") { std::string s = next(); std::sscanf(s.c_str(), "%f,%f,%f", &tint.x, &tint.y, &tint.z); } else if (a == "--validation") validation = true; else if (a == "--help" || a == "-h") { usage(); return 0; } else { std::fprintf(stderr, "unknown option %s\n\n", a.c_str()); usage(); return 2; }
    }
    if (!selftest && mesh.empty() && mat.empty() && map.empty() && tex.empty()) { usage(); return 2; }
    const char* data = std::getenv("BF_DATA"); if (!vfs_init(data ? data : BF_DEV_DATA_DIR, std::getenv("BF_PAK"))) { std::fprintf(stderr, "no data folder\n"); return 1; }
    jobs_init(0); GfxInit gi; gi.headless = true; gi.width = w; gi.height = h; gi.validation = validation; gi.settings.film_grain = false; int q = quality == "low" ? 0 : quality == "medium" ? 1 : quality == "ultra" ? 3 : 2;
    static const struct { f32 scale; RtMode rt; u8 shadows, volumetrics, textures, effects; } PRESET[4] = {{.67f, RtMode::Off, 0, 0, 1, 0}, {.85f, RtMode::Medium, 1, 1, 2, 1}, {1.f, RtMode::Medium, 2, 2, 2, 2}, {1.f, RtMode::High, 3, 3, 3, 3}};      // the same table as apply_preset() in src/main.cpp
    const auto& ps = PRESET[q]; gi.settings.render_scale = scale > 0 ? scale : ps.scale; gi.settings.rt = rt == "off" ? RtMode::Off : rt == "medium" ? RtMode::Medium : rt == "high" ? RtMode::High : ps.rt; gi.settings.shadows = ps.shadows; gi.settings.volumetrics = ps.volumetrics; gi.settings.textures = ps.textures; gi.settings.effects = ps.effects;
    if (selftest) { gi.width = w = 640; gi.height = h = 360; frames = 4; mesh = "*box,*ball"; }
    f64 t0 = time_now(); auto give_up = [](const char* why) { std::fprintf(stderr, "%s\n", why); gfx_shutdown(); jobs_shutdown(); return 1; }; if (!gfx_init(gi)) return give_up("the renderer did not start");
    R.material_samples = !mat.empty() || floor_mat != "concrete_polished"; if (!gfx_load_assets({}, map.empty() ? "store" : map.c_str())) return give_up("the meshes and materials could not be loaded");
    R.force_lod = lod; if (!view.empty()) R.debug = view_id(view);
    Scene s; std::vector<std::string> shots; std::vector<Camera> cams; std::vector<Placed> placed; s.in.weather.wetness = wet; s.in.weather.rain = rain; s.in.weather.lightning = flash; s.in.time = time_s; f32 aspect = (f32)w / (f32)h; aabb all; BoxWorld walls;
    if (mat == "all") { mat.clear(); for (size_t i = 1; i < R.mats.size(); i++) mat += R.mats[i].desc.name + ","; }
    if (!map.empty()) {
        if (!gfx_load_map(map.c_str())) return give_up("the map could not be loaded");
        for (int g = 0; g < LIGHT_GROUPS; g++) s.in.group_light[(size_t)g] = R.map.group_known[g] ? R.map.group_color[g] : vec3{1, 1, 1};
        if (!R.map.group_known[0]) s.in.group_light[0] = {.52f, .68f, 1.f};
        if (!R.map.group_known[12]) s.in.group_light[12] = {1.f, .10f, .05f};
        const bool off = light == "dark" || light == "darkflash"; for (size_t g = 1; g <= 11 && off; g++) s.in.group_light[g] = {0, 0, 0};
        s.in.group_light[0] *= off ? .55f : 1.f; s.in.group_light[12] *= off ? 1.8f : .34f;                         // MOON_AT_NIGHT and RED_AT_NIGHT of src/client/world_lights.cpp, and its red lamps while there is power
        if (s.in.sky = hour_of(map, hour); s.in.sky.kind) { sky_light(s.in.sky, s.in.group_light); if (off) { const vec3 c = R.map.group_color[LIGHT_OUT]; const f32 low = .70f * (1.f + .32f * std::sin(std::max(time_s, 0.f) * TAU / 7.f)); s.in.group_light[LIGHT_OUT] = {c.x * low, c.y * low * .28f, c.z * low * .12f}; } }
        if (!groups.empty()) { std::array<bool, LIGHT_GROUPS> keep{}; for (const std::string& g : split(groups, ',')) if (int i = std::atoi(g.c_str()); i >= 0 && i < LIGHT_GROUPS) keep[(size_t)i] = true; for (size_t g = 0; g < keep.size(); g++) if (!keep[g]) s.in.group_light[g] = {0, 0, 0}; }
        for (const MapCollider& c : R.map.file.colliders) walls.boxes.push_back({{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, std::cos(c.yaw), std::sin(c.yaw)});
        walls.build(); size_t spot = 0; for (const std::string& b : split(black, ';')) if (spot < s.in.black_spots.size()) { vec4 v{0, 0, 3, .97f}; std::sscanf(b.c_str(), "%f,%f,%f", &v.x, &v.y, &v.z); s.in.black_spots[spot++] = v; }
        if (marker == "all") { marker.clear(); for (const MapMarker& m : R.map.file.markers) if (!std::strcmp(m.kind, "camera")) marker += std::string(m.name) + ","; }
        for (const std::string& p : split(place, ';')) { size_t c = p.find('@'); Placed q; q.draw = s.draws.size(); if (c != std::string::npos) std::sscanf(p.c_str() + c + 1, "%f,%f,%f", &q.away, &q.right, &q.turn); item(s, p.substr(0, c).c_str(), {}, 0, {1, 1, 1}, tint); placed.push_back(q); }
        shots = split(marker, ','); if (shots.empty()) shots.push_back("");
        s.in.cam.pos = {0, 1.7f, 0}; s.in.cam.fov_y = .96f; for (const std::string& want : shots) { Camera c = s.in.cam; bool found = want.empty(); for (const MapMarker& m : R.map.file.markers) if (!std::strcmp(m.kind, "camera") && want == m.name) { c.pos = {m.pos[0], m.pos[1], m.pos[2]}; c.rot = quat_yaw_pitch_roll(m.yaw, m.a, 0); if (m.b > .1f) c.fov_y = m.b; found = true; }
        if (!found) { std::fprintf(stderr, "no camera \"%s\"; there are:", want.c_str()); for (const MapMarker& m : R.map.file.markers) if (!std::strcmp(m.kind, "camera")) std::fprintf(stderr, " %s", m.name); std::fprintf(stderr, "\n"); return give_up(""); } cams.push_back(c); }
        if (!cam_s.empty()) { f32 y = 0, p = 0; Camera& c = cams[0]; std::sscanf(cam_s.c_str(), "%f,%f,%f,%f,%f", &c.pos.x, &c.pos.y, &c.pos.z, &y, &p); c.rot = quat_yaw_pitch_roll(y * DEG, p * DEG, 0); }
    } else if (!tex.empty()) {
        TexId t = gfx_texture(tex); vec2 z = gfx_texture_size(t); f32 k = std::min(1920.f / z.x, 1080.f / z.y); s.ui.width = 1080.f * aspect; k = std::min(s.ui.width / z.x, 1080.f / z.y); vec2 a{(s.ui.width - z.x * k) * .5f, (1080.f - z.y * k) * .5f}, b{a.x + z.x * k, a.y + z.y * k};
        s.ui.verts = {{a, {0, 0}, {}}, {{b.x, a.y}, {1, 0}, {}}, {b, {1, 1}, {}}, {{a.x, b.y}, {0, 1}, {}}}; s.ui.indices = {0, 1, 2, 0, 2, 3}; s.ui.cmds.push_back({0, 6, t, UiMode::Image, {}}); s.in.ui = &s.ui; s.in.post.fade_black = 1; std::printf("%s: %.0f x %.0f\n", tex.c_str(), z.x, z.y);
    } else {
        if (!mat.empty()) { auto v = split(mat, ','); int cols = (int)std::ceil(std::sqrt((f32)v.size() * aspect * .55f)); for (size_t i = 0; i < v.size(); i++) { vec3 p{-(f32)((int)i % cols) * 1.5f, 0, (f32)((int)i / cols) * 1.5f}; item(s, ("*ball:" + v[i]).c_str(), p, 0, {1, 1, 1}, tint); if (v.size() <= 6) item(s, ("*box:" + v[i]).c_str(), p + vec3{0, 0, -1.35f}, .5f, {.7f, .7f, .7f}, tint); all.add(p + vec3{.6f, 1.f, .6f}); all.add(p + vec3{-.6f, 0, v.size() <= 6 ? -1.8f : -.6f}); } if (pitch == 14) pitch = v.size() > 6 ? 48.f : 20.f; if (yaw == 32) yaw = v.size() > 6 ? 0.f : 18.f; }
        f32 x = 0;
        for (const std::string& n : split(mesh, ',')) { const aabb& b = gfx_mesh_info(gfx_mesh(n)).bounds; vec3 p{x - b.hi.x, std::max(0.f, -b.lo.y), 0}; item(s, n.c_str(), p, 0, {1, 1, 1}, tint); all.add(b.lo + p); all.add(b.hi + p); x -= (b.hi.x - b.lo.x) + std::max(.15f, (b.hi.x - b.lo.x) * .12f); }
        if (floor_mat != "none") item(s, floor_mat == "concrete_polished" ? "*floor" : ("*floor:" + floor_mat).c_str(), {all.center().x, 0, all.center().z});
    }
    if (!outline.empty()) for (DrawItem& d : s.draws) if (gfx_mesh_info(d.mesh).name[0] != '*') { d.flags |= DRAW_OUTLINE; std::sscanf(outline.c_str(), "%f,%f,%f", &d.outline.x, &d.outline.y, &d.outline.z); }
    std::vector<u32> hidden; for (const std::string& n : split(hide, ',')) hidden.push_back((u32)std::atoi(n.c_str())); s.in.hidden_instances = hidden;
    for (const std::string& n : split(post, ',')) { size_t e = n.find('='); std::string k = n.substr(0, e); f32 v = e == std::string::npos ? 1.f : (f32)std::atof(n.c_str() + e + 1); PostParams& p = s.in.post; struct { const char* n; f32* v; } f[] = {{"exposure", &p.exposure}, {"damage", &p.damage}, {"low_health", &p.low_health}, {"flash", &p.flash}, {"blur", &p.blur}, {"desaturate", &p.desaturate}, {"droplets", &p.droplets}, {"dof_viewmodel", &p.dof_viewmodel}, {"dof_focus", &p.dof_focus}, {"vignette", &p.vignette}, {"fade_black", &p.fade_black}}; bool ok = false; for (auto& q : f) if (k == q.n) { *q.v = v; ok = true; } if (!ok) std::fprintf(stderr, "unknown --post %s\n", k.c_str()); }
    std::unordered_map<std::string, Rig> rigs; auto pose_all = [&](f32 t, std::vector<mat4>& out) {
        out.clear(); for (DrawItem& d : s.draws) { const MeshInfo& m = gfx_mesh_info(d.mesh); if (!m.skinned) continue; auto it = rigs.find(m.skeleton); if (it == rigs.end()) { it = rigs.emplace(m.skeleton, Rig{}).first; if (!rig_load(m.skeleton, it->second)) std::fprintf(stderr, "no skeleton anim/%s.bfs\n", m.skeleton.c_str()); } if (it->second.bones.empty()) continue; d.bones = d.prev_bones = (i32)out.size(); rig_pose(it->second, anim, t, out); } };
    size_t world_draws = s.draws.size(); vec3 gp{.14f, -.13f, .34f}; if (!gunpos.empty()) std::sscanf(gunpos.c_str(), "%f,%f,%f", &gp.x, &gp.y, &gp.z);
    if (cams.empty()) { cams.push_back(s.in.cam); shots.push_back(""); }
    std::vector<std::string> moves = split(move, ';'); if (moves.size() > 1) { auto c0 = cams; auto n0 = shots; std::vector<std::string> m0 = moves; cams.clear(); shots.clear(); moves.clear(); for (size_t i = 0; i < c0.size(); i++) for (size_t k = 0; k < m0.size(); k++) { cams.push_back(c0[i]); shots.push_back(n0[i] + (n0[i].empty() ? "" : "_") + strf("%zu", k)); moves.push_back(m0[k]); } }      // every camera with every movement
 int code = 0; size_t dot_at = out.rfind('.'); if (dot_at == std::string::npos) dot_at = out.size();
    for (size_t shot = 0; shot < cams.size(); shot++) {
    s.in.cam = cams[shot]; if (moves.size() > 1) move = moves[shot]; std::string file = cams.size() > 1 ? out.substr(0, dot_at) + "_" + shots[shot] + out.substr(dot_at) : out; f64 t1 = time_now();
    for (const Placed& q : placed) {                        // on the floor in front of this camera, looking at it
        const vec3 f = rotate(s.in.cam.rot, {0, 0, -1}); const f32 turn_to = std::atan2(-f.x, -f.z); vec3 p = s.in.cam.pos + rotate(quat_yaw(turn_to), {q.right, 0, -q.away}), n; f32 down = 0; p.y = walls.ray(p, {0, -1, 0}, 8, down, n) ? p.y - down : 0.f;
        DrawItem& d = s.draws[q.draw]; d.xform = d.prev_xform = mat_trs(p, quat_yaw(turn_to + PI + q.turn * DEG), {1, 1, 1}); }
    if (!map.empty()) { s.lights.clear(); if (light == "flash" || light == "darkflash") hand_lamp(s.lights, s.in.cam, walls); if (!decal.empty() || !sprite.empty()) put_marks(s, decal, sprite, walls, aspect); }
    std::vector<u8> sheet; int cols = (int)std::ceil(std::sqrt((f32)turn)), rows = (turn + cols - 1) / cols; if (turn > 1) sheet.resize((size_t)(w * cols) * (size_t)(h * rows) * 4, 16);
    int count = bench > 0 ? 1 << 30 : frames;
    std::vector<std::pair<std::string, std::vector<f32>>> sum; f64 cpu = 0, gpu_ms = 0, bench_end = 0; int counted = 0;
    for (int t = 0; t < turn; t++) {
        if (map.empty() && tex.empty()) { frame_mesh(s.in.cam, all, yaw + 360.f * (f32)t / (f32)turn, pitch, dist_m, fov, aspect); s.lights.clear(); light_rig(s, light, all, s.in.cam); }
        s.draws.resize(world_draws); auto parts = split(gun, ','); for (size_t i = 0; i < parts.size(); i++) {      // the first part is the weapon, the rest sits on its sockets of the same name (att_holo -> "optic") or at its origin
            DrawItem d; d.mesh = gfx_mesh(parts[i]); d.flags = DRAW_VIEWMODEL; d.key = 900 + (u32)i; mat4 base = mat_trs(s.in.cam.pos + rotate(s.in.cam.rot, {gp.x, gp.y, -gp.z}), s.in.cam.rot, {1, 1, 1}); if (i) { size_t c = parts[i].find('@'); vec3 p; quat q; if (c != std::string::npos) { d.mesh = gfx_mesh(parts[i].substr(0, c)); if (gfx_socket(gfx_mesh(parts[0]), parts[i].substr(c + 1), p, q)) base = base * mat_trs(p, q, {1, 1, 1}); else std::fprintf(stderr, "%s has no socket %s\n", parts[0].c_str(), parts[i].substr(c + 1).c_str()); } } d.xform = d.prev_xform = base; s.draws.push_back(d); }
        const Camera goal = s.in.cam; vec3 go; f32 go_yaw = 0, go_pitch = 0; if (!move.empty()) std::sscanf(move.c_str(), "%f,%f,%f,%f,%f", &go.x, &go.y, &go.z, &go_yaw, &go_pitch);
        for (int f = 0; f < count; f++) {
            if (!move.empty() && bench <= 0) { f32 left = (f32)(count - 1 - f) / 60.f; s.in.cam.pos = goal.pos - rotate(goal.rot, {go.x, go.y, -go.z}) * left; s.in.cam.rot = quat_yaw(-go_yaw * DEG * left) * goal.rot * quat_yaw_pitch_roll(0, -go_pitch * DEG * left, 0); }
            if (rigs.empty() || !anim.empty()) { s.old_bones = s.bones; pose_all(at + (bench > 0 ? (f32)s.in.time : 0.f), s.bones); if (s.old_bones.size() != s.bones.size()) s.old_bones = s.bones; s.in.bones = s.bones; s.in.prev_bones = s.old_bones; }
            s.in.draws = s.draws; s.in.lights = s.lights; s.in.camera_cut = f == 0; s.in.dt = 1.f / 60.f; gfx_render(s.in); s.in.time += 1. / 60.; if (film > 0 && bench <= 0 && f >= count - film) { const std::string base = file.ends_with(".png") ? file.substr(0, file.size() - 4) : file; gfx_save_png(strf("%s_%02d.png", base.c_str(), f - (count - film)).c_str()); }
            if (bench > 0) { if (f == 60) bench_end = time_now() + bench; if (f > 60) { GfxStats g = gfx_stats(); cpu += g.cpu_ms; gpu_ms += g.gpu_ms; counted++; for (auto& [n, ms] : g.passes) { auto it = std::find_if(sum.begin(), sum.end(), [&](auto& e) { return e.first == n; }); if (it == sum.end()) sum.push_back({n, {ms}}); else it->second.push_back(ms); } if (time_now() > bench_end) break; } }
        }
        if (turn > 1) { std::vector<u8> px; if (!img_read(R.final, 0, px)) return 1; for (int y = 0; y < h; y++) std::memcpy(&sheet[((size_t)(t / cols * h + y) * (size_t)(w * cols) + (size_t)(t % cols * w)) * 4], &px[(size_t)y * (size_t)w * 4], (size_t)w * 4); }
    }
    GfxStats g = gfx_stats();
    if (selftest) { f64 sp = 0, m = mean_brightness(&sp); bool ok = m > .02 && m < .95 && sp > .01 && g.draws >= 3; std::printf("self-test: brightness %.3f, spread %.3f, %u draws: %s\n", m, sp, g.draws, ok ? "ok" : "FAILED"); code = ok ? 0 : 1; }
    else if (bench > 0) {     // "undisturbed": the fastest tenth of the frames, pass by pass. Other programs that use the same card make some frames longer, never shorter.
        f64 quiet_sum = 0; std::vector<std::array<f64, 2>> rows; for (auto& [n, v] : sum) { std::sort(v.begin(), v.end()); f64 all = 0, few = 0; size_t k = std::max<size_t>(v.size() / 10, 1); for (size_t i = 0; i < v.size(); i++) { all += v[i]; if (i < k) few += v[i]; } rows.push_back({all / counted, few / (f64)k}); quiet_sum += few / (f64)k; }
        std::printf("%s %dx%d %s %s, %d frames: GPU %.2f ms undisturbed (%.2f ms on average), CPU %.2f ms, %u draws, %u triangles, %.0f MB video memory\n", g.gpu.c_str(), w, h, quality.c_str(), shots[shot].c_str(), counted, quiet_sum, gpu_ms / counted, cpu / counted, g.draws, g.tris, (f64)g.vram_used / 1048576.);
        for (size_t i = 0; i < sum.size(); i++) std::printf("  %-18s %6.3f ms   (%.3f)\n", sum[i].first.c_str(), rows[i][1], rows[i][0]); }
    else { std::vector<u8> px; if (turn <= 1) img_read(R.final, 0, px); Bright b = brightness(turn > 1 ? sheet : px); bool ok = turn > 1 ? png_write(file.c_str(), sheet.data(), w * cols, h * rows, false) : gfx_save_png(file.c_str());
        std::printf("%s %s  brightness %.0f, middle %.0f, dark tenth %.0f, nearly black %.0f %%, exposure %.2f at %.4f  (%.1f s, GPU %.2f ms, %u draws, %u triangles, %.0f MB)\n", ok ? "wrote" : "COULD NOT WRITE", file.c_str(), b.mean, b.middle, b.tenth, b.black, g.exposure, g.scene_luminance, time_now() - (shot ? t1 : t0), g.gpu_ms, g.draws, g.tris, (f64)g.vram_used / 1048576.); if (!ok) code = 1; }
    std::fflush(stdout); }
    u32 bad = gpu.validation_errors; gfx_shutdown(); jobs_shutdown(); if (validation) std::printf("validation errors: %u\n", bad); return bad ? 3 : code;
}
