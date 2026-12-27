// Do bullets hit what one sees? Every kind of enemy in every pose: the real mesh on the drawn bones is looked at from 2 to 25 m away, and every point of that picture is a bullet that flies through ray_enemies(), as in the game.
// A bullet through the drawn body has to hit him, and in the part that is drawn there. A bullet that passes more than 10 cm beside him has to miss. The gun in his hands is neither: what is behind it counts.
//   test_client_hitboxes [part of a name] [-v: every pose, and which bones are missed] [-pix <folder>: pictures]      green = hit, red = drawn but missed, yellow = the wrong part, gray = leaves only, blue = nothing there but hit, white = the same more than 10 cm beside him
#include "test_client_characters_kit.h"
#include "asset/assets.h"
#include "asset/json.h"
#include <map>

enum Drawn : u8 { D_BODY, D_HEAD, D_ARM, D_LEG, D_SHIELD, D_WEAK, D_PARTS }; static const char* const DRAWN[D_PARTS] = {"body", "head", "arm", "leg", "shield", "weak"};
constexpr f32 PX = .02f, SIDE = .10f, HALF = 1.40f; constexpr int N = (int)(2 * HALF / PX);      // a picture covers 2.8 m, 2 cm to a point

// ---- the mesh somebody wears ----
struct Shell { std::vector<vec3> at; std::vector<VertexSkin> skin; std::vector<u32> tri; std::vector<u8> bone, soft; };      // bone: the one that moves most of that triangle. soft: leaves and netting with holes in it, a bullet through them alone may do as it likes
static const Shell* shell(const std::string& name) {
    static std::map<std::string, Shell> all; auto [it, fresh] = all.try_emplace(name); Shell& s = it->second; if (!fresh) return s.tri.empty() ? nullptr : &s;
    std::vector<u8> d; MeshData m; std::string err; if (!vfs_read("mesh/" + name + ".bfm", d) || !mesh_read(d, m, err) || m.lods.empty()) return nullptr;
    for (const Vertex& v : m.verts) s.at.push_back({v.pos[0], v.pos[1], v.pos[2]});
    s.skin = m.skin; const MeshLod& l = m.lods[std::min<size_t>(1, m.lods.size() - 1)];
    for (u32 k = 0; k < l.submesh_count; k++) { const SubMesh& q = m.subs[l.first_submesh + k]; s.tri.insert(s.tri.end(), m.indices.begin() + q.first_index, m.indices.begin() + q.first_index + q.index_count); const std::string_view n = q.material; s.soft.resize(s.tri.size() / 3, n.find("leaf") != n.npos || n.find("_net") != n.npos || n.find("veil") != n.npos); }
    for (size_t t = 0; t + 2 < s.tri.size(); t += 3) { int w[256] = {}, best = 0; if (!s.skin.empty()) for (size_t k = 0; k < 3; k++) for (int j = 0; j < 4; j++) { const VertexSkin& q = s.skin[s.tri[t + k]]; w[q.joint[j]] += q.weight[j]; } for (int j = 0; j < 256; j++) if (w[j] > w[best]) best = j; s.bone.push_back((u8)best); }
    return &s;
}
static const std::string& mesh_of(EnemyType t, int look) {      // the same table the drawing reads
    static std::map<int, std::vector<std::string>> all; auto& v = all[(int)t];
    if (v.empty()) { static const char* const NAME[] = {"looter", "assault", "specialist", "marksman", "riot", "heavy", "handler", "", "", "", "paratrooper", "juggernaut"}; Json j; json_load("outfits.json", j); for (const Json& e : j["looks"][NAME[(int)t]].a) v.push_back(e["mesh"].str()); if (v.empty()) v.push_back("chr_base_tac"); }
    return v[(size_t)look % v.size()];
}
static int looks(EnemyType t) { mesh_of(t, 0); int n = 1; while (n < 12 && mesh_of(t, n) != mesh_of(t, 0)) n++; return n; }

// ---- everything of him that is drawn right now, as triangles in the world ----
struct Soup { std::vector<vec3> at; std::vector<u32> tri; std::vector<u8> part, bone, soft; vec3 neck, hip[2], shoulder[2]; bool person = false; f32 size = 1; };
static void put(Soup& o, const Shell& s, const mat4& x, const std::vector<mat4>* bones, const std::function<u8(u8 bone, vec3 mid)>& part) {
    const u32 base = (u32)o.at.size(); static std::vector<mat4> all; if (bones) { all.resize(bones->size()); for (size_t i = 0; i < all.size(); i++) all[i] = x * (*bones)[i]; }
    for (size_t i = 0; i < s.at.size(); i++) if (!bones || s.skin.empty()) o.at.push_back(mul_point(x, s.at[i])); else { vec3 p; for (int j = 0; j < 4; j++) if (s.skin[i].weight[j]) p += mul_point(all[s.skin[i].joint[j]], s.at[i]) * (s.skin[i].weight[j] / 255.f); o.at.push_back(p); }
    for (size_t t = 0; t < s.bone.size(); t++) if (const u8 d = part(s.bone[t], (s.at[s.tri[t * 3]] + s.at[s.tri[t * 3 + 1]] + s.at[s.tri[t * 3 + 2]]) / 3.f); d < D_PARTS) { for (size_t k = 0; k < 3; k++) o.tri.push_back(base + s.tri[t * 3 + k]); o.part.push_back(d); o.bone.push_back(s.bone[t]); o.soft.push_back(s.soft[t]); }      // part says D_PARTS: not a part of him
}
static bool soup_of(const Enemy& e, Soup& o) {
    o = Soup{}; std::vector<mat4> skin;
    if (e.type == EnemyType::Dog || e.type == EnemyType::RoboDog || e.type == EnemyType::Drone) {
        const Beast* b = beast_shown(0); const Shell* s = shell(e.type == EnemyType::Dog ? "chr_dog" : e.type == EnemyType::RoboDog ? "chr_robodog" : "drone"); if (!b || !s) return false;
        if (e.type == EnemyType::Drone) { put(o, *s, b->x, nullptr, [](u8, vec3) { return (u8)D_BODY; }); return true; }
        const Skeleton* sk = skeleton_get(e.type == EnemyType::Dog ? "dog" : "robodog"); if (!sk || b->model.size() != sk->bones.size()) return false;
        std::vector<u8> of(sk->bones.size(), D_BODY); const bool machine = e.type == EnemyType::RoboDog;
        for (size_t i = 0; i < of.size(); i++) { const std::string& n = sk->bones[i].name; const i32 up = sk->bones[i].parent; auto has = [&](const char* w) { return n.find(w) != std::string::npos; }; if (up >= 0 && of[(size_t)up] != D_BODY) of[i] = of[(size_t)up]; else if (has("head") || (machine && has("neck"))) of[i] = D_HEAD; else if (has("thigh") || has("upperarm") || has("leg") || has("arm") || has("calf") || has("hip") || has("shoulder") || has("scapula") || has("clav")) of[i] = D_LEG; }
        skin.resize(sk->bones.size()); model_to_skin(*sk, b->model, skin.data()); put(o, *s, b->x, &skin, [&](u8 k, vec3) { return k < of.size() ? of[k] : (u8)D_BODY; }); const i32 neck = sk->find_bone(machine ? "head" : "neck_02"); o.neck = mul_point(b->x, b->model[(size_t)std::max(0, neck)].pos()); return true;
    }
    const Person* p = person_shown(true, 0); const Rig* r = rig(); const Shell* s = shell(mesh_of(e.type, e.look)); if (!p || !r || !s || p->model.size() != r->sk.bones.size()) return false;
    std::vector<u8> of(r->sk.bones.size(), D_BODY); for (int i = 0; i < BONES; i++) of[(size_t)r->b[i]] = i == HEAD ? D_HEAD : (i >= ARM_L && i <= THUMB_L) || (i >= ARM_R && i <= THUMB_R) ? D_ARM : i >= THIGH_L && i <= TOE_R ? D_LEG : i == WEAPON || i == PROP_L ? D_PARTS : D_BODY;      // the belt that hangs on his gun belongs to the gun
    const f32 back = e.type == EnemyType::Juggernaut ? .24f : e.type == EnemyType::Heavy ? .20f : 9.f;      // what he carries behind his back, in the rest pose
    skin.resize(p->model.size()); model_to_skin(r->sk, p->model, skin.data()); put(o, *s, p->x, &skin, [&](u8 k, vec3 mid) { const u8 d = k < of.size() ? of[k] : (u8)D_BODY; return d == D_BODY && mid.z > back ? (u8)D_WEAK : d; });
    auto joint = [&](Bn b) { return mul_point(p->x, p->model[(size_t)r->b[b]].pos()); }; o.person = true; o.neck = joint(NECK); o.hip[0] = joint(THIGH_L); o.hip[1] = joint(THIGH_R); o.shoulder[0] = joint(ARM_L); o.shoulder[1] = joint(ARM_R); o.size = length(p->x.col3(0));
    if (e.type == EnemyType::Riot) if (const Shell* q = shell("shield_riot")) { const mat4& h = p->model[(size_t)r->b[PROP_L]]; put(o, *q, mat_trs(mul_point(p->x, h.pos()), ry_free(p->root) * quat_from_mat(h)), nullptr, [](u8, vec3) { return (u8)D_SHIELD; }); }
    return true;
}

// ---- one picture of him, and one bullet for each point of it ----
struct Count {
    i64 seen = 0, miss = 0, air = 0, far = 0; f32 most = 0, reach = 0; i64 drawn[D_PARTS] = {}, right[D_PARTS] = {}, got[D_PARTS][6] = {}; std::map<int, i64> lost; std::map<int, i64> loose;      // reach: how far from his middle the farthest shape goes. seen: through him, miss: through him without a hit. air: beside him and a hit, far: more than SIDE beside him, most: the farthest one. lost: by bone, loose: by shape
    void add(const Count& c) { seen += c.seen; miss += c.miss; air += c.air; far += c.far; most = std::max(most, c.most); reach = std::max(reach, c.reach); for (int i = 0; i < D_PARTS; i++) { drawn[i] += c.drawn[i]; right[i] += c.right[i]; for (int k = 0; k < 6; k++) got[i][k] += c.got[i][k]; } for (auto [k, n] : c.lost) lost[k] += n; for (auto [k, n] : c.loose) loose[k] += n; }
    f64 hit() const { return seen ? 1 - (f64)miss / (f64)seen : 1; }
};
static bool fits(int d, HitPart h, const Soup& o, vec3 at, bool skirt) {      // skirt: what hangs from his belt, over his thighs
    auto near = [&](vec3 q, f32 r) { return dist(q, at) < r * o.size; };
    switch (d) {
        case D_HEAD: return h == HIT_HEAD || (h == HIT_BODY && near(o.neck, .15f));
        case D_BODY: return h == HIT_BODY || h == HIT_WEAK || (h == HIT_HEAD && near(o.neck, .16f)) || (h == HIT_LEG && (skirt || near(o.hip[0], .20f) || near(o.hip[1], .20f))) || (h == HIT_LIMB && (!o.person || near(o.shoulder[0], .17f) || near(o.shoulder[1], .17f)));      // a dog has its legs right under its ribs
        case D_ARM: return h != HIT_SHIELD;                 // an arm lets the bullet through to whatever is right behind it
        case D_LEG: return h == HIT_LEG || (!o.person && h == HIT_LIMB) || ((h == HIT_BODY || !o.person) && (near(o.hip[0], .20f) || near(o.hip[1], .20f) || !o.person));
        case D_SHIELD: return h == HIT_SHIELD;
        default: return h == HIT_WEAK;
    }
}
static std::string g_pix; static bool g_all = false, g_blind = false;
static void look_at(Sim& s, const Soup& o, vec3 eye, vec3 mid, Count& c, const std::string& pix) {
    const vec3 F = normalize(mid - eye), R = normalize(cross(F, vec3{0, 1, 0})), U = cross(R, F); const f32 D = dist(mid, eye); static std::vector<f32> depth; static std::vector<i32> tri; static std::vector<u8> leaf; depth.assign(N * N, 0.f); tri.assign(N * N, -1); leaf.assign(N * N, 0);
    static std::vector<vec3> q; q.resize(o.at.size()); for (size_t i = 0; i < q.size(); i++) { const vec3 d = o.at[i] - eye; const f32 z = dot(d, F); q[i] = z > .05f ? vec3{(dot(d, R) * D / z + HALF) / PX - .5f, (dot(d, U) * D / z + HALF) / PX - .5f, 1 / z} : vec3{0, 0, -1}; }
    for (size_t t = 0; t < o.part.size(); t++) {
        const vec3 a = q[o.tri[t * 3]], b = q[o.tri[t * 3 + 1]], e = q[o.tri[t * 3 + 2]]; if (a.z < 0 || b.z < 0 || e.z < 0) continue;
        const f32 area = (b.x - a.x) * (e.y - a.y) - (b.y - a.y) * (e.x - a.x); if (std::fabs(area) < 1e-7f) continue;
        const int x0 = std::max(0, (int)std::ceil(std::min({a.x, b.x, e.x}))), x1 = std::min(N - 1, (int)std::floor(std::max({a.x, b.x, e.x}))), y0 = std::max(0, (int)std::ceil(std::min({a.y, b.y, e.y}))), y1 = std::min(N - 1, (int)std::floor(std::max({a.y, b.y, e.y})));
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            const f32 fx = (f32)x, fy = (f32)y, w0 = ((b.x - fx) * (e.y - fy) - (b.y - fy) * (e.x - fx)) / area, w1 = ((e.x - fx) * (a.y - fy) - (e.y - fy) * (a.x - fx)) / area, w2 = 1 - w0 - w1; if (w0 < 0 || w1 < 0 || w2 < 0) continue;
            const f32 iz = w0 * a.z + w1 * b.z + w2 * e.z; if (o.soft[t]) leaf[(size_t)(y * N + x)] = 1; else if (const int i = y * N + x; iz > depth[(size_t)i]) { depth[(size_t)i] = iz; tri[(size_t)i] = (i32)t; }
        }
    }
    std::vector<u8> img; if (!pix.empty()) img.assign((size_t)N * N * 3, 24);
    int bx0 = N, bx1 = -1, by0 = N, by1 = -1; for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) if (tri[(size_t)(y * N + x)] >= 0 || leaf[(size_t)(y * N + x)]) { bx0 = std::min(bx0, x); bx1 = std::max(bx1, x); by0 = std::min(by0, y); by1 = std::max(by1, y); }
    const int far = (int)std::ceil((SIDE + .30f) / PX), near = (int)std::ceil((SIDE + PX) / PX);
    for (int y = std::max(0, by0 - far); y <= std::min(N - 1, by1 + far); y++) for (int x = std::max(0, bx0 - far); x <= std::min(N - 1, bx1 + far); x++) {
        const vec3 ray = F * D + R * (((f32)x + .5f) * PX - HALF) + U * (((f32)y + .5f) * PX - HALF), d = normalize(ray); f32 t = 0; HitPart part = HIT_BODY; const bool hit = ray_enemies(s, eye, d, 60.f, t, part) >= 0; const i32 k = tri[(size_t)(y * N + x)]; u8 rgb[3] = {24, 24, 28};
        if (k >= 0) {
            const int p = o.part[(size_t)k]; const vec3 at = eye + ray * (1 / depth[(size_t)(y * N + x)] / D); c.seen++; const u8 dim = p == D_HEAD ? 235 : p == D_BODY ? 150 : p == D_ARM ? 190 : p == D_LEG ? 110 : 80;
            if (!hit) { c.miss++; c.lost[o.bone[(size_t)k] + (p == D_SHIELD ? 1000 : 0)]++; rgb[0] = 230; rgb[1] = rgb[2] = 30; } else { const bool ok = fits(p, part, o, at, o.person && o.bone[(size_t)k] == rig()->b[PELVIS]); c.drawn[p]++; c.right[p] += ok; c.got[p][std::min(5, (int)part)]++; rgb[0] = ok ? 30 : 235; rgb[1] = ok ? dim : 200; rgb[2] = 30; }
        } else if (leaf[(size_t)(y * N + x)]) { rgb[0] = hit ? 90 : 60; rgb[1] = hit ? 110 : 60; rgb[2] = 60;
        } else if (hit) {
            c.air++; int best = near * near + 1; for (int j = -near; j <= near; j++) for (int i = -near; i <= near; i++) if (const int xx = x + i, yy = y + j; xx >= 0 && yy >= 0 && xx < N && yy < N && i * i + j * j < best && (tri[(size_t)(yy * N + xx)] >= 0 || leaf[(size_t)(yy * N + xx)])) best = i * i + j * j;
            const f32 off = std::sqrt((f32)best) * PX; c.most = std::max(c.most, off); if (off > SIDE + PX * .75f) { c.far++; c.loose[part]++; rgb[0] = rgb[1] = rgb[2] = 235; } else { rgb[0] = 40; rgb[1] = 60; rgb[2] = 150; }      // the edge of the drawing is up to half a point farther out than the middle of its last point
        }
        if (!img.empty()) std::memcpy(&img[(size_t)((N - 1 - y) * N + x) * 3], rgb, 3);
    }
    if (!img.empty()) if (FILE* f = std::fopen(pix.c_str(), "wb")) { std::fprintf(f, "P6 %d %d 255\n", N, N); std::fwrite(img.data(), 1, img.size(), f); std::fclose(f); }
}

// ---- what they do ----
struct Doing { const char* name; EState state; u8 flags = 0; f32 speed = 0, way = 0, aim = 0, pitch = 0; f32 from = .8f, to = 2.6f; int part = HIT_BODY, seq = 0; f32 rope = 0; int stairs = 0; };      // speed in m/s: < 0 = that share of his running speed. way: where he goes, aim: where he looks, both from where his body points. from, to: which seconds are looked at. For what has a beginning, state_t starts at .8 s. stairs: 1 up, 2 down the stairs of the store, looked at from the first step to the last
static bool begins(EState s) { return s == EState::Fallen || s == EState::Throw || s == EState::Melee || s == EState::Stagger || s == EState::Reload || s == EState::Leap; }
static Count g_total; static f64 g_worst = 1; static std::string g_worst_name; static f64 g_part_worst = 1; static std::string g_part_name; static std::map<std::string, Count> g_type;
static void run(Stage& st, EnemyType type, Doing p, const char* only) {
    const std::string name = std::string(edef(type).name) + " " + p.name; if (only && name.find(only) == std::string::npos) return;
    Count c; const bool beast = type == EnemyType::Dog || type == EnemyType::RoboDog || type == EnemyType::Drone; const int kinds = beast ? 1 : looks(type), shots = kinds > 2 ? 4 : 6; u32 dice = 77; auto roll = [&] { dice = dice * 1664525u + 1013904223u; return (f32)(dice >> 8) / 16777216.f; };
    const f32 v = p.speed < 0 ? edef(type).speed_run * -p.speed : p.speed;
    static OnStairs way; f32 yaw = 0; if (p.stairs) { way.start(FLIGHTS[((int)type + p.stairs) % 8], p.stairs == 1, edef(type).radius, edef(type).height); yaw = yaw_from_dir(way.way); p.from = 1.7f / v; p.to = (way.all - 1.7f) / v; }
    for (int look = 0; look < std::max(kinds, 2); look++) {
        st.begin(); if (p.stairs) way.start(FLIGHTS[((int)type + p.stairs) % 8], p.stairs == 1, edef(type).radius, edef(type).height); Enemy& e0 = st.foe(0, type, p.stairs ? way.from : vec3{}, yaw, look); e0.rope_y = p.rope; Enemy was = e0; const vec3 go = rotate(quat_yaw(p.way), vec3{0, 0, -v});
        st.script = [&](Stage& q) {
            Enemy& e = q.s.enemies[0]; was = e; e.flags = p.flags; e.vel = go; e.pos += go * TICK; if (p.stairs) { way.go(q.s.world, v); e.pos = way.body.pos; e.vel = way.body.vel; } e.aim_yaw = yaw + p.aim; e.aim_pitch = p.pitch; if (p.rope > 0) e.rope_y = std::max(0.f, p.rope - 1.2f * q.t);
            const f32 t = q.t - .8f; EState now = p.state; if (begins(p.state) && t < 0) now = EState::Move; if (now != e.state) { e.state = now; e.state_t = 0; if (now == EState::Fallen || now == EState::Stagger) { e.hit_seq = (u8)(e.hit_seq + 1 + p.seq); e.hit_part = (u8)p.part; e.hit_dir = {0, 0, 1}; } } else e.state_t += TICK;
            if (now == EState::Fire && q.s.tick % 6 == 0) e.shot_seq++;
        };
        for (int k = 0; k < shots; k++) {
            const f32 when = lerpf(p.from, p.to, ((f32)k + .15f + .7f * roll()) / (f32)shots); while (st.t < when) st.frame(TICK);
            Soup o; if (!soup_of(st.s.enemies[0], o)) { CHECK(false, "%s: nothing is drawn", name.c_str()); return; }
            { HitShape all[BODY_SHAPES]; const Enemy& e = st.s.enemies[0]; const int n = enemy_body(e, all); const vec3 m = e.pos + vec3{0, e.rope_y + edef(type).height * .5f, 0}; for (int i = 0; i < n; i++) c.reach = std::max(c.reach, std::max(dist(all[i].a, m), dist(all[i].b, m)) + all[i].r); }
            // Pictures lie between two ticks: this one shows exactly the state before the last one.
            const Enemy now = st.s.enemies[0]; if (g_blind) { enemies_unshown(); st.s.enemies[0] = was; } st.s.enemies[0].hp = 100; const vec3 mid = was.pos + vec3{0, was.rope_y + (beast ? .45f * edef(type).height : .92f), 0};
            for (int n = 0; n < 3; n++) {
                static const f32 FAR[] = {2.f, 3.f, 5.f, 8.f, 14.f, 25.f}; const f32 d = FAR[(int)(roll() * 5.99f)], a = roll() * TAU, up = n == 2 ? lerpf(.2f, 3.2f, roll()) : 1.66f; const vec3 eye = was.pos + vec3{std::cos(a) * d, up, std::sin(a) * d};
                std::string pix; if (!g_pix.empty()) { static int count = 0; char f[300]; std::snprintf(f, sizeof f, "%s/%03d_%s.ppm", g_pix.c_str(), count++, name.c_str()); for (char* z = f + g_pix.size() + 1; *z; z++) if (*z == ' ') *z = '_'; pix = f; }
                look_at(st.s, o, eye, mid, c, pix);
            }
            st.s.enemies[0] = now;
        }
    }
    f64 part = 1; int which = 0; for (int i = 0; i < D_PARTS; i++) if (c.drawn[i] > c.seen / 60) { const f64 r = (f64)c.right[i] / (f64)c.drawn[i]; if (r < part) { part = r; which = i; } }
    if (c.hit() < g_worst) { g_worst = c.hit(); g_worst_name = name; }
    if (part < g_part_worst) { g_part_worst = part; g_part_name = name + ": " + DRAWN[which]; }
    if (g_all) {
        std::printf("  %-34s hit %5.1f%%   too far beside %4.1f%% (%2.0f cm)   right part %5.1f%% (%s)", name.c_str(), c.hit() * 100, 100. * (f64)c.far / (f64)std::max<i64>(1, c.seen), c.most * 100, part * 100, DRAWN[which]);
        if (c.miss * 50 > c.seen) { std::vector<std::pair<i64, int>> v2; for (auto [k, n] : c.lost) v2.push_back({n, k}); std::sort(v2.rbegin(), v2.rend()); std::printf("   missed:"); const Skeleton* sk = type == EnemyType::Dog ? skeleton_get("dog") : type == EnemyType::RoboDog ? skeleton_get("robodog") : &rig()->sk; for (size_t i = 0; i < std::min<size_t>(4, v2.size()); i++) std::printf(" %s %.1f%%", v2[i].second >= 1000 ? "shield" : v2[i].second < (int)sk->bones.size() ? sk->bones[(size_t)v2[i].second].name.c_str() : "?", 100. * (f64)v2[i].first / (f64)c.seen); }
        if (c.far * 200 > c.seen) { static const char* const H[] = {"body", "head", "arm", "shield", "weak", "leg"}; std::printf("   loose:"); for (auto [k, n] : c.loose) if (n * 500 > c.seen) std::printf(" %s %.1f%%", H[k], 100. * (f64)n / (f64)c.seen); }
        std::puts("");
    }
    CHECK(c.reach <= shape_reach(type), "%s: he reaches %.2f m from his middle, bullets look for him only within %.2f m", name.c_str(), c.reach, shape_reach(type)); CHECK(c.hit() >= .97, "%s: %.1f%% of the bullets through him hit", name.c_str(), c.hit() * 100); CHECK(c.far * 500 <= c.seen, "%s: bullets up to %.0f cm beside him hit (%.1f%%)", name.c_str(), c.most * 100, 100. * (f64)c.far / (f64)c.seen); CHECK(part >= (type == EnemyType::Riot ? p.stairs ? .84 : .88 : which == D_WEAK ? .80 : .90), "%s: only %.0f%% of the hits on the %s count as that", name.c_str(), part * 100, DRAWN[which]);      // the edge of a shield close to his face covers a little more than the drawn plate
    g_total.add(c); g_type[edef(type).name].add(c);
}

// What this costs: a full charge of shot into a crowd, with the shapes of the picture and with the ones the rules make up themselves.
static void cost(Stage& st) {
    st.begin(); u32 dice = 5; auto roll = [&] { dice = dice * 1664525u + 1013904223u; return (f32)(dice >> 8) / 16777216.f; }; static const EnemyType WHO[] = {EnemyType::Looter, EnemyType::Assault, EnemyType::Riot, EnemyType::Heavy, EnemyType::Dog, EnemyType::Juggernaut, EnemyType::RoboDog, EnemyType::Marksman};
    for (int i = 0; i < 40; i++) { const f32 a = (roll() - .5f) * 1.2f, d = 4 + 14 * roll(); st.foe(i, WHO[i % 8], vec3{std::sin(a) * d, 0, -std::cos(a) * d}, PI + a, i); } st.script = [](Stage& q) { for (Enemy& e : q.s.enemies) if (e.active()) { e.state = EState::Move; e.state_t += TICK; } };
    for (int i = 0; i < 40; i++) st.frame(TICK);
    f64 us[2] = {}; int hits[2] = {}; f64 one[2] = {};
    for (const int blind : {0, 1}) {
        if (blind) enemies_unshown();
        const f64 t0 = work_ms(); for (int i = 0; i < 40000; i++) { const f32 a = (roll() - .5f) * 1.1f, b = -.10f + .16f * roll(); f32 t; HitPart part; hits[blind] += ray_enemies(st.s, {0, 1.6f, 0}, normalize(vec3{std::sin(a), b, -std::cos(a)}), 60.f, t, part) >= 0; } us[blind] = (work_ms() - t0) / 40;
        HitShape all[BODY_SHAPES]; int n = 0; const f64 t1 = work_ms(); for (int i = 0; i < 400000; i++) n += enemy_body(st.s.enemies[i % 40], all); one[blind] = (work_ms() - t1) / .4; if (n < 0) std::puts("");
    }
    std::printf("cost: a bullet into a crowd of 40 takes %.2f us with the shapes of the picture, %.2f us with those of the rules alone (%d and %d of 40000 hit somebody); the shapes of one enemy %.0f and %.0f ns\n", us[0], us[1], hits[0], hits[1], one[0], one[1]); CHECK(us[0] < 12, "%.2f us", us[0]);
}

int main(int argc, char** argv) {
    start_data(); if (!rig()) { std::puts("no person"); return 1; } static Stage st; st.open("test"); const char* only = nullptr; for (int i = 1; i < argc; i++) if (std::string(argv[i]) == "-v") g_all = true; else if (std::string(argv[i]) == "-blind") g_blind = true; else if (std::string(argv[i]) == "-pix" && i + 1 < argc) g_pix = argv[++i]; else only = argv[i];
    using S = EState; using T = EnemyType; constexpr u8 LOW = EF_CROUCH, UP = EF_SHIELD_UP;
    const std::vector<Doing> man = {{"stands", S::Idle}, {"looks aside", S::Idle, 0, 0, 0, 1.1f}, {"walks", S::Move, 0, 1.6f}, {"runs", S::Move, 0, -1}, {"runs and looks aside", S::Move, 0, -1, 0, 1.0f}, {"backs off", S::Move, 0, 1.6f, PI}, {"goes sideways", S::Move, 0, 1.6f, PI * .5f}, {"aims", S::Aim}, {"aims up", S::Aim, 0, 0, 0, 0, .45f}, {"aims down", S::Aim, 0, 0, 0, 0, -.45f}, {"shoots", S::Fire},
        {"walks and shoots", S::Fire, 0, 1.6f}, {"aims across", S::Aim, 0, 0, 0, .8f}, {"in cover", S::Cover}, {"crouches", S::Cover, LOW}, {"aims crouched", S::Aim, LOW}, {"walks crouched", S::Move, LOW, 1.3f}, {"reloads", S::Reload}, {"reloads crouched", S::Reload, LOW}, {"throws", S::Throw, 0, 0, 0, 0, 0, .8f, 1.7f}, {"kicks", S::Melee, 0, 0, 0, 0, 0, .8f, 1.8f}, {"staggers", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.2f},
        {"falls, right leg", S::Fallen, 0, 0, 0, 0, 0, .8f, 1.3f, HIT_LEG, 0}, {"falls, left leg", S::Fallen, 0, 0, 0, 0, 0, .8f, 1.3f, HIT_LEG, 1}, {"is down", S::Fallen, 0, 0, 0, 0, 0, 1.25f, 2.15f, HIT_LEG, 0}, {"is down, left leg", S::Fallen, 0, 0, 0, 0, 0, 1.25f, 2.15f, HIT_LEG, 1}, {"gets up", S::Fallen, 0, 0, 0, 0, 0, 2.15f, 3.1f, HIT_LEG, 0}, {"gets up, left leg", S::Fallen, 0, 0, 0, 0, 0, 2.15f, 3.1f, HIT_LEG, 1}};
    const std::vector<Doing> rope = {{"on the rope", S::Rappel, 0, 0, 0, 0, 0, .8f, 2.6f, 0, 0, 4.5f}};
    const std::vector<Doing> riot = {{"behind his shield", S::Idle, UP}, {"walks behind his shield", S::Move, UP, 1.5f}, {"hurries behind his shield", S::Move, UP, -1}, {"backs off behind his shield", S::Move, UP, 1.2f, PI}, {"looks aside", S::Move, UP, 0, 0, .5f}, {"shoots", S::Fire}, {"aims", S::Aim}, {"walks and shoots", S::Fire, 0, 1.4f}, {"rams", S::Melee, UP, 0, 0, 0, 0, .8f, 1.6f}, {"reloads", S::Reload, UP}, {"staggers", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.2f}, {"is torn open", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.72f},
        {"falls, right leg", S::Fallen, 0, 0, 0, 0, 0, .8f, 1.3f, HIT_LEG, 0}, {"falls, left leg", S::Fallen, 0, 0, 0, 0, 0, .8f, 1.3f, HIT_LEG, 1}, {"is down", S::Fallen, 0, 0, 0, 0, 0, 1.25f, 2.15f, HIT_LEG, 0}, {"is down, left leg", S::Fallen, 0, 0, 0, 0, 0, 1.25f, 2.15f, HIT_LEG, 1}, {"gets up", S::Fallen, 0, 0, 0, 0, 0, 2.15f, 3.1f, HIT_LEG, 0}, {"gets up, left leg", S::Fallen, 0, 0, 0, 0, 0, 2.15f, 3.1f, HIT_LEG, 1}};
    const std::vector<Doing> giant = {{"stands", S::Idle}, {"looks aside", S::Idle, 0, 0, 0, 1.1f}, {"walks", S::Move, 0, 1.2f}, {"hurries", S::Move, 0, -1}, {"backs off", S::Move, 0, 1.1f, PI}, {"aims", S::Aim}, {"aims down", S::Aim, 0, 0, 0, 0, -.35f}, {"shoots", S::Fire}, {"walks and shoots", S::Fire, 0, 1.2f}, {"reloads", S::Reload, 0, 0, 0, 0, 0, .8f, 5.0f}, {"staggers", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.2f}, {"his leg gives", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.2f, HIT_LEG}};
    const std::vector<Doing> dog = {{"stands", S::Idle}, {"walks", S::Move, 0, 1.2f}, {"trots", S::Move, 0, 3.0f}, {"runs", S::Move, 0, -1}, {"crouches to leap", S::Aim, 0, 0, 0, 0, 0, .8f, 1.1f}, {"leaps", S::Leap, 0, 6.5f, 0, 0, 0, .8f, 1.22f}, {"staggers", S::Stagger, 0, 0, 0, 0, 0, .8f, 1.2f}};
    const std::vector<Doing> robot = {{"stands", S::Idle}, {"walks", S::Move, 0, 1.6f}, {"runs", S::Move, 0, -1}, {"aims", S::Aim, 0, 0, 0, .5f}, {"shoots", S::Fire, 0, 1.0f, 0, .4f}};
    const std::vector<Doing> drone = {{"hovers", S::Idle}, {"flies", S::Move, 0, 5.f}, {"shoots", S::Fire, 0, 1.5f}};
    const f64 began = work_ms(); for (const T t : {T::Looter, T::Assault, T::Specialist, T::Marksman, T::Handler, T::Paratrooper}) for (const Doing& p : man) run(st, t, p, only);
    for (const Doing& p : rope) run(st, T::Paratrooper, p, only);
    for (const Doing& p : riot) run(st, T::Riot, p, only);
    for (const T t : {T::Heavy, T::Juggernaut}) for (const Doing& p : giant) run(st, t, p, only);
    for (const Doing& p : dog) run(st, T::Dog, p, only);
    for (const Doing& p : robot) run(st, T::RoboDog, p, only);
    for (const Doing& p : drone) run(st, T::Drone, p, only);
    if (vfs_exists("map/store.bfmap")) {                    // on the stairs of the store: the body goes up a ramp while the rules take him from step to step, the bullets have to follow what one sees
        static Stage store; store.open("store"); const Doing up{"up the stairs", S::Move, 0, 1.6f, 0, 0, 0, 0, 0, HIT_BODY, 0, 0, 1}, down{"down the stairs", S::Move, 0, 1.6f, 0, 0, 0, 0, 0, HIT_BODY, 0, 0, 2}, runs_up{"runs up the stairs", S::Move, 0, -1, 0, 0, 0, 0, 0, HIT_BODY, 0, 0, 1}, runs_down{"runs down the stairs", S::Move, 0, -1, 0, 0, 0, 0, 0, HIT_BODY, 0, 0, 2};
        for (const T t : {T::Looter, T::Assault, T::Riot, T::Heavy, T::Juggernaut, T::Dog, T::RoboDog}) for (Doing p : {up, down, runs_up, runs_down}) { if (t == T::Riot) p.flags = UP; run(store, t, p, only); }
    }
    if (!only || std::string(only) == "cost") cost(st);
    for (const auto& [n, c] : g_type) { std::printf("%-12s %5.1f%% of the bullets through him hit, %.2f%% hit although they pass more than 10 cm beside him (%.0f cm at most); reach %.2f m; the right part:", n.c_str(), c.hit() * 100, 100. * (f64)c.far / (f64)c.seen, c.most * 100, c.reach); for (int i = 0; i < D_PARTS; i++) if (c.drawn[i] * 500 > c.seen) std::printf(" %s %.0f%%", DRAWN[i], 100. * (f64)c.right[i] / (f64)c.drawn[i]); std::puts(""); }
    std::printf("all: %.1f%% hit, worst pose %.1f%% (%s), worst part %.0f%% (%s), %lld bullets, %.1f s\n", g_total.hit() * 100, g_worst * 100, g_worst_name.c_str(), g_part_worst * 100, g_part_name.c_str(), (long long)(g_total.seen + g_total.air), (work_ms() - began) / 1000);
    if (g_fail) { std::printf("test_client_hitboxes: %d of %d checks FAILED\n", g_fail, g_checks); return 1; } std::printf("test_client_hitboxes ok (%d checks)\n", g_checks); return 0;
}
