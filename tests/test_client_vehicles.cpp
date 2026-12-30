// The machines without a graphics card. The real rules fly the attack helicopter over the real store and src/client/world_vehicles.cpp draws it, together, as in the game; small stand-ins take the place of the renderer
// and look at what they are given. The tank and the sentry gun are moved by hand.
//   test_client_vehicles            every check, about ten seconds
// What it proves: every number can be drawn, whatever arrives late, twice or broken; what you see is where you hit it; men hang on their ropes; the wreck lies on the ground inside its solid boxes; the links of a
// track do not slip on the ground; a sentry gun stands on its feet while it unfolds; nothing is left over; and it takes next to no time.
#include "test_game_sim_kit.h"
#include "game/ai.h"
#include "asset/assets.h"
#include "asset/json.h"
#include "client/world_internal.h"
#include <limits>
#include <set>

namespace {
std::vector<std::string> atlas; std::set<std::string> missing; std::vector<MeshData> models(1); std::map<std::string, MeshId> ids; MapData store; int seed = 1;
MeshId model(const std::string& name) {
    auto [it, fresh] = ids.emplace(name, 0); if (!fresh) return it->second;
    std::vector<u8> d; MeshData m; std::string err; if (!vfs_read("mesh/" + name + ".bfm", d) || !mesh_read(d, m, err)) { missing.insert(name); return 0; }
    m.name = name; models.push_back(std::move(m)); return it->second = (MeshId)models.size() - 1;
}
}
namespace bf {
u16 fx_sprite(std::string_view n) { for (size_t i = 0; i < atlas.size(); i++) if (atlas[i] == n) return (u16)i; missing.insert(std::string(n)); return 0xffff; }
bool gfx_socket(MeshId m, std::string_view n, vec3& p, quat& q, i32*) { if (m < models.size()) for (const Socket& s : models[m].sockets) if (n == s.name) { p = {s.pos[0], s.pos[1], s.pos[2]}; q = {s.rot[0], s.rot[1], s.rot[2], s.rot[3]}; return true; } return false; }
bool world_under_sky(const Sim&, vec3 p) { return p.z > 33.f; }
namespace world {
MeshId mesh_or(const char* name, const char* spare) { const MeshId m = model(name); return m ? m : spare ? model(spare) : 0; }
void glow(Scene& out, vec3 pos, f32 size, vec3 color, f32 strength) { if (strength < .004f || size <= 0) return; Sprite p; p.pos = pos; p.size = size; p.color = {color.x * strength, color.y * strength, color.z * strength, 1}; p.tex = fx_sprite("glow"); p.flags = SPRITE_ADDITIVE; out.sprites.push_back(p); }
void point_light(Scene& out, vec3 pos, vec3 color, f32 intensity, f32 radius) { if (intensity < .01f) return; Light l; l.pos = pos; l.color = color; l.intensity = intensity; l.radius = radius; out.lights.push_back(l); }
}
}

namespace {
const char* name_of(const DrawItem& d) { return d.mesh < models.size() ? models[d.mesh].name.c_str() : "?"; }
bool sound(const Scene& o, const char* where) {
    int bad = 0; const char* what = ""; auto fine = [](f32 x) { return std::isfinite(x); }; auto no = [&](const char* w) { bad++; what = w; };
    for (const Sprite& q : o.sprites) if (!(finite(q.pos) && fine(q.size) && q.size > 0 && q.size < 40.f && fine(q.color.x + q.color.y + q.color.z + q.color.w) && q.color.x >= 0 && q.color.w >= 0 && fine(q.rot) && fine(q.heat) && q.heat >= 0 && finite(q.axis) && fine(q.stretch) && fine(q.frame) && q.frame >= 0 && q.tex < atlas.size())) no("a sprite");
    for (const Beam& b : o.beams) if (!(finite(b.a) && finite(b.b) && fine(b.width) && b.width > 0 && b.tex < atlas.size())) no("a tracer");
    for (const Light& l : o.lights) if (!(finite(l.pos) && finite(l.dir) && fine(l.intensity) && l.intensity >= 0 && l.intensity < 5000 && fine(l.radius) && l.radius > 0)) no("a light");
    std::set<u64> keys; for (const DrawItem& d : o.draws) { for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) if (!fine(d.xform.m[c][r])) { no(name_of(d)); c = r = 4; } if (!d.mesh || !keys.insert((u64)d.mesh << 32 | d.key).second) no("two things with one key"); }
    if (bad) std::printf("  %s: %d broken, the last one is %s\n", where, bad, what); return !bad;
}
struct Eyes {                                               // somebody who looks at it all, picture by picture
    Scene out; View v; f64 ms = 0, worst = 0; long pictures = 0; bool good = true;
    explicit Eyes(vec3 eye = {0, 1.65f, 26}) { v.eye = eye; v.rot = quat_yaw_pitch_roll(PI, .15f, 0); v.fov_y = 1.1f; world::vehicles_reset(); }
    void events(const Sim& s, const std::vector<SimEvent>& list) { for (const SimEvent& e : list) world::vehicles_event(e, s); }
    void look(const Sim& s, f32 dt = TICK, f32 alpha = 1) { out.begin(out.time + dt, dt); v.alpha = alpha; const f64 t = cpu_ms(); world::vehicles_draw(s, v, out); const f64 took = cpu_ms() - t; ms += took; worst = std::max(worst, took); pictures++; good &= sound(out, "a picture"); }
    const DrawItem* find(const char* mesh, u32 nth = 0) const { for (const DrawItem& d : out.draws) if (name_of(d) == std::string(mesh) && !nth--) return &d; return nullptr; }
    int count(const char* mesh) const { int n = 0; for (const DrawItem& d : out.draws) n += name_of(d) == std::string(mesh); return n; }
    int pictures_of(const char* sprite) const { int n = 0; for (const Sprite& q : out.sprites) n += q.tex < atlas.size() && atlas[q.tex] == sprite; return n; }
};
vec3 at(const mat4& m, vec3 p = {}) { return mul_point(m, p); }
f32 yaw_of(const mat4& m) { return yaw_from_dir(mul_dir(m, {0, 0, -1})); }
f32 to_segment(vec3 p, vec3 a, vec3 b) { const vec3 d = b - a; const f32 t = sat(dot(p - a, d) / std::max(1e-6f, length2(d))); return dist(p, a + d * t); }

// ---- the attack helicopter under the real rules ----
struct Sky : Match {
    Eyes eyes; explicit Sky(int wave, int players = 1) : Match((u64)seed++, players, store) { strict = false; s.wave.number = wave; empty_fight(s); pv(s).def = wave_def(wave, players); pv(s).def.spawns.clear(); put(0, {0, 0, 21}, PI); }
    Enemy* heli(f32 share = 1) { Enemy* e = vehicle_enter(s, EnemyType::AttackHeli, share); if (e) { s.wave.total++; s.wave.alive++; extras++; } return e; }
    void step() { for (Player& p : s.players) if (p.active) { p.health = PLAYER_HP; p.spawn_protect = 0; } tick(); eyes.events(s, last); eyes.look(s); }
    void play(f32 sec) { for (int i = (int)std::lround(sec / TICK); i > 0; i--) step(); }
    void shoot_down(Enemy& e) { for (int i = 0; i < 400 && e.alive(); i++) sim_hurt_enemy(s, e, 400, HIT_BODY, enemy_center(e), {0, 0, -1}, 0, WeaponId::Layaway, (u8)Hurt::Bullet); }
};
void flight() {                                             // one that attacks: does it hang where the rules have it, and do both guns fire?
    Sky m(5); Enemy* e = m.heli(); CHECK(e, "no helicopter"); if (!e) return; f32 cabin = 0, tail = 0, gun = 0; int shots = 0, parts = 99, left = 0, right = 0, quiet = 0; bool lit = false;
    for (int k = 0; k < 60 * 40; k++) {
        m.step(); const DrawItem* b = m.eyes.find("veh_gunheli"); CHECK(b, "it is not drawn"); if (!b) return; parts = std::min(parts, (int)m.eyes.out.draws.size()); const mat4 rule = mat_trs(e->pos, quat_yaw(e->yaw));
        if (k > 30) { cabin = std::max(cabin, dist(at(b->xform, {0, 1.45f, -.6f}), at(rule, {0, 1.45f, -.6f}))); tail = std::max(tail, dist(at(b->xform, {0, 2.9f, 7.1f}), at(rule, {0, 2.9f, 7.1f}))); }
        shots += m.events(Ev::EnemyShot); for (const Beam& q : m.eyes.out.beams) { const f32 x = dot(q.a - e->pos, right_of(e->yaw)); if (dist(q.a, e->pos) < 3.2f) (x > 0 ? right : left)++; } if (e->state == EState::Fire && e->state_t > .3f && !m.eyes.pictures_of("muzzle_a")) quiet++; lit |= !m.eyes.out.lights.empty();
        if (e->state == EState::Fire) if (const DrawItem* g = m.eyes.find("veh_gunheli_mount")) gun = std::max(gun, std::acos(clampf(dot(normalize(mul_dir(g->xform, {0, 0, -1})), dir_from_yaw_pitch(e->aim_yaw, e->aim_pitch)), -1, 1)));
    }
    CHECK(m.eyes.good, "a broken picture in flight"); CHECK(parts == 7, "%d parts", parts); CHECK(lit, "no searchlight"); CHECK(cabin < .55f && tail < 1.25f, "drawn %.2f m from where it is hit, its tail %.2f m", cabin, tail);
    CHECK(shots > 60 && left > 20 && right > 20, "%d events, %d tracers left, %d right", shots, left, right); CHECK(quiet < 6, "%d pictures of a gun that fires without a flame", quiet); CHECK(gun < 16 * DEG, "its guns point %.0f degrees beside what they shoot at", gun / DEG);
    std::printf("flight: drawn at most %.2f m from where the rules have it (tail %.2f m), guns at most %.0f degrees off, %d tracers left and %d right\n", cabin, tail, gun / DEG, left, right);
}
void men() {                                                // two that bring men: both ropes hang as long as they stand there with somebody in them, and every man holds one
    Sky m(10); Enemy* h[2] = {m.heli(), m.heli()}; CHECK(h[0] && h[1], "no helicopters"); if (!h[0] || !h[1]) return; int hung = 0, stood = 0, bare = 0, seen = 0; f32 off = 0; std::map<int, bool> known; f32 still[2] = {0, 0};
    for (int k = 0; k < 60 * 55; k++) {
        m.step(); struct Rope { vec3 a, b; }; std::vector<Rope> ropes; for (const DrawItem& d : m.eyes.out.draws) if (name_of(d) == std::string("rope")) ropes.push_back({at(d.xform), at(d.xform, {0, -12, 0})});
        for (int i = 0; i < 2; i++) { still[i] = length(h[i]->vel) < .3f && h[i]->rounds > 0 ? still[i] + TICK : 0; if (still[i] > 1.5f) { stood++; int n = 0; for (const Rope& r : ropes) n += dist_xz(r.a, h[i]->pos) < 2.4f; hung += n >= 4; } }
        for (Enemy& q : m.s.enemies) if (q.alive() && q.type == EnemyType::Paratrooper) {
            if (q.state == EState::Rappel && q.rope_y > .3f) { seen += !known[q.id]; known[q.id] = true; f32 best = 9; for (const Rope& r : ropes) best = std::min(best, to_segment(q.pos + vec3{0, q.rope_y + 1.5f, 0}, r.a, r.b)); off = std::max(off, best < 3 ? best : 0.f); bare += best >= .45f; }
            else if (q.state != EState::Rappel) { q.hp = 0; q.state = EState::Dying; q.state_t = 0; m.s.wave.killed++; }
        }
    }
    CHECK(m.eyes.good, "a broken picture with ropes"); CHECK(seen >= 6, "only %d men came", seen); CHECK(stood > 600 && hung > stood * 95 / 100, "both ropes hang in %d of %d pictures", hung, stood); CHECK(bare < seen * 3, "men without a rope in %d pictures, up to %.2f m beside it", bare, off);
    std::printf("ropes: %d men, both ropes hang in %.1f %% of the pictures in which it stands there, a man's hands at most %.2f m from his rope\n", seen, 100.f * (f32)hung / (f32)std::max(1, stood), off);
    m.shoot_down(*h[0]); m.play(1.9f); int left = 0; for (const DrawItem& d : m.eyes.out.draws) left += name_of(d) == std::string("rope") && dist_xz(at(d.xform), h[0]->pos) < 3.f; CHECK(!left, "%d ropes still hang from one that was shot down", left);
}
f32 worst_stuck = 0, far_rotor = 0, near_rotor = 1e9f;
void wrecks() {                                             // it falls, lies on the ground where it is solid, burns, and is gone when the next wave starts
    for (int i = 0; i < 8; i++) {
        Sky m(5, 1 + i % 2); Enemy* e = m.heli(); if (!e) { CHECK(false, "no helicopter"); return; } m.play(8.f + 3.3f * (f32)i); m.shoot_down(*e); CHECK(e->state == EState::Dying, "it does not fall"); int smoke = 0; while (e->state == EState::Dying) { m.step(); smoke = std::max(smoke, m.eyes.pictures_of("smoke") + m.eyes.pictures_of("fire")); } m.play(.7f);
        const DrawItem* w = m.eyes.find("veh_gunheli_wreck"); CHECK(w && !m.eyes.find("veh_gunheli"), "no wreck"); if (!w) return; CHECK(smoke > 60, "it falls without smoke: %d", smoke);
        const vec3 p = at(w->xform); CHECK(dist(p, e->pos) < .03f && std::fabs(wrap_pi(yaw_of(w->xform) - e->yaw)) < .01f, "the wreck is drawn %.2f m from where it lies, %.2f m too high", dist(p, e->pos), p.y - e->pos.y);
        std::vector<Obb> box; for (const Obb& b : m.s.world.dynamics) if (dist_xz(b.center, e->pos) < 6 && b.surface == Surface::Metal && b.user >= 3000u && b.user < 3000u + 2u * MAX_ENEMIES) box.push_back(b); CHECK(box.size() == 2, "%zu solid boxes", box.size());
        int all = 0, out = 0, slice[5] = {}; for (const Vertex& q : models[w->mesh].verts) {      // between the knee and the chest: what somebody would walk into
            const vec3 a = at(w->xform, {q.pos[0], q.pos[1], q.pos[2]}); if (a.y < e->pos.y + .5f || a.y > e->pos.y + 1.5f) continue; all++; f32 far = 9; for (const Obb& b : box) { const vec3 d = a - b.center; far = std::min(far, std::max({0.f, std::fabs(dot(d, right_of(b.yaw))) - b.half.x, std::fabs(dot(d, forward_of(b.yaw))) - b.half.z})); } out += far > .8f;
            if (box.size() == 2) { const Obb& t = box[0].half.x < box[1].half.x ? box[0] : box[1]; const vec3 d = a - t.center; const f32 z = dot(d, forward_of(t.yaw)) / t.half.z; if (std::fabs(z) < 1 && std::fabs(dot(d, right_of(t.yaw))) < .7f) slice[(int)((z + 1) * 2.499f)]++; } }
        CHECK(out * 100 < all * 6, "%d of %d points of the wreck stick far out of its solid boxes", out, all); CHECK(*std::min_element(slice, slice + 5) > 15, "nothing to see where the tail is solid: %d %d %d %d %d", slice[0], slice[1], slice[2], slice[3], slice[4]);
        m.play(5); CHECK(!m.eyes.find("heli_rotor"), "the whole rotor lies there, with the disc that stands for fast blades"); const DrawItem* r = m.eyes.find("veh_gunheli_rotor"); CHECK(r, "where is the broken rotor?"); if (!r) return;
        // It lies flat where there is room for it, and its two torn blades point to the wreck
        const vec3 hub = at(r->xform), short_side = normalize(mul_dir(r->xform, {-1, 0, 1})); const f32 y = hub.y - e->pos.y, off = std::acos(clampf(dot(short_side, normalize(vec3{e->pos.x - hub.x, 0, e->pos.z - hub.z})), -1, 1)); CHECK(y > .1f && y < .6f, "the rotor lies %.2f m above the ground", y); CHECK(off < .6f, "its long blades reach into the wreck: %.0f degrees off", off / DEG);
        std::vector<Obb> near; for (const auto* list : {&m.s.world.statics, &m.s.world.dynamics}) for (const Obb& b : *list) if (dist_xz(b.center, hub) < 7.f + std::hypot(b.half.x, b.half.z) && b.center.y + b.half.y > e->pos.y + .15f && b.center.y - b.half.y < e->pos.y + 1.f) near.push_back(b);
        int parts = 0, stuck = 0; for (size_t k = 0; k < models[r->mesh].verts.size(); k += 11) { const Vertex& q = models[r->mesh].verts[k]; const vec3 a = at(r->xform, {q.pos[0], q.pos[1], q.pos[2]}); parts++; for (const Obb& b : near) { const vec3 d = a - b.center; if (std::fabs(d.y) < b.half.y && std::fabs(dot(d, right_of(b.yaw))) < b.half.x && std::fabs(dot(d, forward_of(b.yaw))) < b.half.z) { stuck++; break; } } }
        CHECK(stuck * 100 < parts * 12, "%d of %d points of the rotor are inside of something", stuck, parts); worst_stuck = std::max(worst_stuck, 100.f * (f32)stuck / (f32)parts); far_rotor = std::max(far_rotor, dist_xz(hub, e->pos)); near_rotor = std::min(near_rotor, dist_xz(hub, e->pos));
        CHECK(m.eyes.pictures_of("fire") > 10 && m.eyes.good, "it does not burn");
        // The next wave takes it away. Whoever is looking at it keeps it until he looks elsewhere, or until its smoke hides it
        const vec3 lay = e->pos; View& v = m.eyes.v; v.eye = lay + vec3{0, 9, 13}; v.rot = quat_yaw_pitch_roll(0, -.55f, 0); auto there = [&] { return m.eyes.count("veh_gunheli_wreck"); }; m.step(); vehicles_clear(m.s); m.step(); CHECK(there() == 1, "it vanishes before somebody's eyes"); m.play(5); CHECK(there() == 1, "it vanishes before somebody's eyes after a while");
        if (i & 1) { v.rot = quat_yaw(PI); m.step(); CHECK(!there(), "it is still there when nobody looks"); } else { m.play(15.5f); CHECK(there() == 1, "it goes too early"); m.play(1.6f); CHECK(there() == 1 && m.eyes.pictures_of("smoke") > 60, "no smoke hides it: %d", m.eyes.pictures_of("smoke")); m.play(.6f); CHECK(!there(), "it stays for good"); }
        m.play(9); CHECK(m.eyes.out.sprites.empty() && m.eyes.out.lights.empty() && m.eyes.out.beams.empty(), "%zu pictures and %zu lights stay behind", m.eyes.out.sprites.size(), m.eyes.out.lights.size());
    }
    std::printf("rotor: %.0f to %.0f m from its wreck, at most %.1f %% of it inside of something\n", near_rotor, far_rotor, worst_stuck);
}

// ---- by hand: the tank, sentry guns, and everything that may go wrong on the way ----
struct Bench {
    Sim s; Eyes eyes; explicit Bench(vec3 eye = {0, 1.65f, 40}) : eyes(eye) { log_set_level(LogLevel::Error); sim_init(s, store, 1, true); sim_add_player(s, "eyes", 0); sim_start(s); s.events.clear(); }
    Enemy& put(int slot, EnemyType t, vec3 p, f32 yaw, u16 id = 0) { Enemy& e = s.enemies[slot]; e = Enemy{}; e.id = id ? id : (u16)(100 + slot); e.type = t; e.pos = p; e.yaw = e.aim_yaw = yaw; e.hp = e.hp_max = std::max(1.f, edef(t).hp); e.state = EState::Move; if (t == EnemyType::Sentry) { e.team = TEAM_PLAYERS; e.owner = 0; e.rounds = 250; } return e; }
    void step(f32 dt = TICK) { s.tick++; s.time += TICK; for (Enemy& e : s.enemies) if (e.active()) e.state_t += TICK; eyes.look(s, dt); }
    void run(f32 sec) { for (int i = (int)std::lround(sec / TICK); i > 0; i--) step(); }
    void event(Ev t, const Enemy& e, vec3 dir, f32 far = 30) { SimEvent q; q.type = t; q.a = (i16)e.id; q.b = (i16)WeaponId::BulkBuy; q.pos = e.pos + vec3{0, 1.9f, 0}; q.dir = dir; q.f = far; world::vehicles_event(q, s); }
};
constexpr vec3 LOT{0, 0, 52};
void tank() {
    Bench b; Enemy& e = b.put(0, EnemyType::Tank, LOT, 0); b.run(1); CHECK(b.eyes.count("veh_tank_track") == 144 && b.eyes.count("veh_tank_wheel") == 14 && b.eyes.count("veh_tank_sprocket") == 2 && b.eyes.count("veh_tank_hull") == 1, "%d links, %d wheels", b.eyes.count("veh_tank_track"), b.eyes.count("veh_tank_wheel"));
    // Its tracks lie on the ground and do not slip on it. Then it climbs the curb of the sidewalk, 12 cm high, on which the rules lift it in one step
    f32 low = 9, high = -9, slip = 0, hop = 0, edge = 9; int on_ground = 0; auto floor = [&](vec3 p) { const RayHit h = store.world.ray({p.x, e.pos.y + .9f, p.z}, {0, -1, 0}, 3, 0); return h.hit ? h.pos.y : -9.f; };
    auto hull = [&] { Obb o; o.center = e.pos + vec3{0, 1.05f, 0}; o.half = {1.62f, 1.05f, 3.3f}; o.yaw = e.yaw; o.surface = Surface::Metal; o.user = 3000u; b.s.world.dynamics.assign(1, o); };      // solid for whoever walks: the drawing must not take its roof for the ground
    auto links = [&](f32& down, f32& up, bool rolls) { for (const DrawItem& d : b.eyes.out.draws) if (name_of(d) == std::string("veh_tank_track")) { const vec3 p = at(d.xform), was = at(d.prev_xform); if (std::fabs(dot(p - e.pos, forward_of(e.yaw))) > 1.8f || p.y - e.pos.y > .3f || dist(p, was) > .5f) continue; const f32 gap = p.y - floor(p); down = std::min(down, gap); up = std::max(up, gap); if (rolls) { on_ground++; slip = std::max(slip, dist(p, was)); } } };
    auto lane = [&](f32 x) { for (f32 z = 35; z < 67; z += .5f) for (f32 w = -2; w <= 2; w += .5f) if (floor({x + w, 0, z}) > .01f) return false; return true; }; f32 way = -45; while (way < 45 && !lane(way)) way += 1.f; CHECK(way < 45, "no free lane over the lot");
    f32 speed = 0, was_y = 0; e = b.put(0, EnemyType::Tank, {way, 0, 64}, 0, 150); e.pos.y = floor(e.pos); b.run(.3f); for (int k = 0; k < 60 * 9; k++) { speed = approach(speed, 3.f, 1.5f * TICK); e.vel = dir_from_yaw_pitch(e.yaw, 0) * speed; e.pos += e.vel * TICK; e.pos.y = floor(e.pos); hull(); b.step(); const DrawItem* h = b.eyes.find("veh_tank_hull"); if (!h) break; const f32 y = at(h->xform).y; if (k > 5) hop = std::max(hop, std::fabs(y - was_y)); was_y = y; if (e.pos.z > 47.f) links(low, high, k > 150); else { f32 none = 0; links(edge, none, false); } }
    CHECK(on_ground > 1000 && slip < .012f, "links slip %.3f m in a picture on the ground (%d seen)", slip, on_ground); CHECK(low > .02f && high < .06f, "its links lie %.3f to %.3f m above the ground", low, high); CHECK(e.pos.y > -.01f && hop < .02f && edge > -.13f, "over the curb it hops %.3f m in one picture, its links are %.3f m deep in it", hop, -edge);
    for (int k = 0; k < 90; k++) { e.vel = {}; b.step(); } const DrawItem* still = b.eyes.find("veh_tank_track", 7); CHECK(still && dist(at(still->xform), at(still->prev_xform)) < .002f, "a track that moves while it stands");
    // the big gun: the barrel slides back once and comes forward again, also when the news of the shot comes twice
    e.state = EState::Fire; e.aim_yaw = 0; e.aim_pitch = .03f; b.run(.5f); auto slide = [&] { const DrawItem *g = b.eyes.find("veh_tank_gun"), *h = b.eyes.find("veh_tank_mantlet"); return g && h ? dist(at(g->xform), at(h->xform)) : 9.f; }; auto nose = [&] { const DrawItem* h = b.eyes.find("veh_tank_hull"); return h ? std::asin(clampf(mul_dir(h->xform, {0, 0, -1}).y, -1, 1)) : 9.f; };
    const f32 rest = slide(), level = nose(); auto shell = [&](f32& way) { for (const Beam& q : b.eyes.out.beams) if (q.color.x > 12.f) { way = dot(q.b - e.pos, vec3{0, 0, -1}); return true; } return false; }; f32 near = 0, far = 0; int flies = 0; b.event(Ev::TankShot, e, {0, 0, -1}, 60); b.event(Ev::TankShot, e, {0, 0, -1}, 60); f32 back = 0, rock = 0, light = 0; int again = 0; f32 last = 0; bool grows = false; for (int k = 0; k < 110; k++) { b.step(); if (f32 way = 0; shell(way)) { if (!flies++) near = way; far = way; } const f32 x = slide() - rest; if (x > last + .02f && !grows) { again++; grows = true; } if (x < last - .001f) grows = false; last = x; back = std::max(back, x); rock = std::max(rock, std::fabs(nose() - level)); for (const Light& l : b.eyes.out.lights) light = std::max(light, l.intensity); }
    CHECK(back > .34f && back < .44f && last < .01f && again == 1, "the barrel slides %.2f m back, %d times, %.2f m remain", back, again, last); CHECK(rock > .02f && rock < .13f, "it rocks %.1f degrees", rock / DEG); CHECK(light > 400, "a dark shot: %.0f", light); CHECK(near > 4.f && near < 8.f && std::fabs(far - 60.f) < 2.f && std::abs(flies - 37) < 4, "the shell flies from %.1f to %.1f m in %d pictures", near, far, flies);
    b.event(Ev::TankShot, e, {0, 0, -1}, 100); b.run(.4f); { f32 way = 0; CHECK(shell(way), "no second shell"); SimEvent q; q.type = Ev::Explosion; q.c = (u32)Boom::TankShell; q.pos = e.pos + vec3{0, 1.9f, -100}; world::vehicles_event(q, b.s); b.step(); CHECK(!shell(way), "the shell flies on after its explosion"); } b.run(1.5f);
    for (int k = 0; k < 60; k++) { if (k % 6 == 0) b.event(Ev::EnemyShot, e, normalize(vec3{.3f, -.05f, -1})); b.step(); } CHECK(!b.eyes.out.beams.empty(), "its machine gun shows no tracer");
    for (int k = 0; k < 120; k++) { e.aim_yaw = wrap_pi(e.aim_yaw + .4f * TICK); e.yaw = wrap_pi(e.yaw - .3f * TICK); b.step(); } const DrawItem* g = b.eyes.find("veh_tank_gun"); const f32 miss = g ? std::fabs(wrap_pi(yaw_of(g->xform) - e.aim_yaw)) : 9; CHECK(miss < 4 * DEG, "the gun points %.1f degrees beside its order", miss / DEG);
    e.hp = 0; e.state = EState::Dying; e.state_t = 0; b.run(1.2f); CHECK(b.eyes.pictures_of("fire") > 10, "it dies without fire"); e.state = EState::Dead; e.state_t = 0; b.run(1); const DrawItem* w = b.eyes.find("veh_tank_wreck"); CHECK(w && dist(at(w->xform), e.pos) < .02f && b.eyes.out.draws.size() == 1, "no wreck"); e = Enemy{}; b.s.world.dynamics.clear(); b.run(31); CHECK(b.eyes.out.draws.empty() && b.eyes.out.sprites.empty() && b.eyes.out.lights.empty(), "something of the tank stays"); CHECK(b.eyes.good, "a broken picture of the tank");
    std::printf("tank: links %.3f to %.3f m above the ground, slip at most %.4f m in a picture, over the curb %.3f m; barrel %.2f m back, rocks %.1f degrees\n", low, high, slip, hop, back, rock / DEG);
}
void sentry() {
    Bench b({0, 1.65f, 46}); Enemy& e = b.put(3, EnemyType::Sentry, LOT, 0); e.state = EState::Booting; e.state_t = 0; f32 low = 9, high = -9; auto feet = [&] { f32 y = 9; for (const DrawItem& d : b.eyes.out.draws) if (name_of(d) == std::string("veh_sentry_foot")) for (const Vertex& q : models[d.mesh].verts) y = std::min(y, at(d.xform, {q.pos[0], q.pos[1], q.pos[2]}).y - e.pos.y); return y; };
    for (int k = 0; k < 72; k++) { b.step(); const f32 y = feet(); low = std::min(low, y); high = std::max(high, y); } CHECK(low > -.02f && high < .025f, "its feet are between %.3f and %.3f m while it unfolds", low, high); e.state = EState::Aim; e.state_t = 0; b.run(.6f);
    const vec3 aim = dir_from_yaw_pitch(e.aim_yaw, 0); const DrawItem* t = b.eyes.find("veh_sentry_barrel"); vec3 p; quat q; const bool tip = t && gfx_socket(t->mesh, "muzzle", p, q); CHECK(tip && dist(at(t->xform, p), e.pos + vec3{0, .75f, 0} + aim * .61f) < .12f, "its muzzle is %.2f m from where the rules fire", tip ? dist(at(t->xform, p), e.pos + vec3{0, .75f, 0} + aim * .61f) : 9.f);
    auto lamp = [&] { return b.eyes.find("veh_sentry_lamp_green") ? 0 : b.eyes.find("veh_sentry_lamp_amber") ? 1 : b.eyes.find("veh_sentry_lamp_red") ? 2 : -1; }; struct { int rounds, color; } const want[] = {{600, 0}, {200, 0}, {199, 1}, {80, 1}, {79, 2}, {1, 2}}; for (auto& k : want) { e.rounds = (u16)k.rounds; b.step(); CHECK(lamp() == k.color, "with %d rounds its lamp shows color %d", k.rounds, lamp()); }
    e.rounds = 300; f32 swing = 0; for (int k = 0; k < 60 * 8; k++) { b.step(); if (const DrawItem* h = b.eyes.find("veh_sentry_head")) swing = std::max(swing, std::fabs(wrap_pi(yaw_of(h->xform) - e.aim_yaw))); } CHECK(swing > .3f && swing < .9f, "with nothing to do it looks around by %.0f degrees", swing / DEG);
    e.state = EState::Fire; e.aim_yaw = .8f; for (int k = 0; k < 60; k++) { if (k % 6 == 0) { e.rounds--; b.event(Ev::EnemyShot, e, dir_from_yaw_pitch(.8f, 0)); } b.step(); } if (const DrawItem* h = b.eyes.find("veh_sentry_head")) CHECK(std::fabs(wrap_pi(yaw_of(h->xform) - e.aim_yaw)) < 2 * DEG, "it shoots beside its order by %.1f degrees", std::fabs(wrap_pi(yaw_of(h->xform) - e.aim_yaw)) / DEG);
    e.rounds = 0; e.state = EState::Dying; e.state_t = 0; b.run(1.4f); CHECK(lamp() == 2, "an empty one shows color %d", lamp()); e.state = EState::Dead; e.state_t = 0; b.run(1); CHECK(b.eyes.count("veh_sentry_head") == 1, "nothing remains"); e = Enemy{}; b.run(31); CHECK(b.eyes.out.draws.empty() && b.eyes.out.sprites.empty() && b.eyes.out.lights.empty(), "something of it stays"); CHECK(b.eyes.good, "a broken picture of a sentry gun");
    std::printf("sentry gun: feet between %.3f and %.3f m while it unfolds, looks around by %.0f degrees\n", low, high, swing / DEG);
}
// ---- what you see is what you hit: lines from where players stand to everywhere on and around a machine, against the triangles that were drawn and against the capsules in which bullets look for it ----
struct Agree { int both = 0, only_seen = 0, only_hit = 0; f32 seen_and_hit() const { return 100.f * (f32)both / (f32)std::max(1, both + only_seen); } f32 hit_and_seen() const { return 100.f * (f32)both / (f32)std::max(1, both + only_hit); } };
Agree compare(const Scene& out, const Enemy& e, vec3 mid, vec3 half, f32 yaw, std::initializer_list<const char*> skip, const char* save = nullptr) {
    struct Tri { vec3 a, u, w; }; std::vector<Tri> tris; for (const DrawItem& d : out.draws) {
        if (name_of(d) == std::string("heli_tailrotor")) { for (int i = 0; i < 24; i++) { auto rim = [&](int q) { const f32 t = TAU * (f32)q / 24.f; return at(d.xform, {.07f, 1.05f * std::sin(t), 1.05f * std::cos(t)}); }; const vec3 m = at(d.xform, {.07f, 0, 0}); tris.push_back({m, rim(i) - m, rim(i + 1) - m}); } continue; }      // it turns: what you see is a disc
        if (std::any_of(skip.begin(), skip.end(), [&](const char* n) { return name_of(d) == std::string(n); })) continue; const MeshData& m = models[d.mesh]; const MeshLod& l = m.lods[0];
        for (u32 k = 0; k < l.submesh_count; k++) { const SubMesh& q = m.subs[l.first_submesh + k]; for (u32 i = q.first_index; i + 2 < q.first_index + q.index_count; i += 3) { vec3 p[3]; for (u32 j = 0; j < 3; j++) { const Vertex& w = m.verts[m.indices[i + j]]; p[j] = at(d.xform, {w.pos[0], w.pos[1], w.pos[2]}); } tris.push_back({p[0], p[1] - p[0], p[2] - p[0]}); } } }
    HitShape sh[BODY_SHAPES]; const int n = enemy_body(e, sh); Agree r; Rng g{11}; FILE* f = save ? std::fopen(save, "w") : nullptr;
    for (int i = 0; i < 3000; i++) {
        const f32 a = g.range(-PI, PI), up = g.range(-.62f, .30f); const vec3 from = mid + dir_from_yaw_pitch(a, up) * 26.f, aim = mid + rotate(quat_yaw(yaw), {half.x * g.signed1(), half.y * g.signed1(), half.z * g.signed1()}), d = normalize(aim - from); bool seen = false, hit = false;
        for (const Tri& t : tris) { const vec3 h = cross(d, t.w); const f32 det = dot(t.u, h); if (std::fabs(det) < 1e-9f) continue; const vec3 o = from - t.a; const f32 u = dot(o, h) / det; if (u < 0 || u > 1) continue; const vec3 q = cross(o, t.u); const f32 w = dot(d, q) / det; if (w < 0 || u + w > 1 || dot(t.w, q) / det < 0) continue; seen = true; break; }
        for (int k = 0; k < n && !hit; k++) { const vec3 u = d, w = sh[k].b - sh[k].a, o = from - sh[k].a; const f32 b = dot(u, w), c = dot(w, w), dd = dot(u, o), ee = dot(w, o), den = c - b * b; f32 y = den > 1e-6f ? sat((ee - b * dd) / den) : 0.f; f32 x = dot(sh[k].a + w * y - from, u); y = c > 1e-6f ? sat(dot(from + u * x - sh[k].a, w) / c) : 0.f; x = dot(sh[k].a + w * y - from, u); hit = dist(from + u * x, sh[k].a + w * y) < sh[k].r; }
        r.both += seen && hit; r.only_seen += seen && !hit; r.only_hit += hit && !seen; if (f && seen != hit) { const mat4 back = inverse(mat_trs(e.pos, quat_yaw(yaw))); const vec3 p = mul_point(back, from), q = mul_dir(back, d); std::fprintf(f, "%d %.3f %.3f %.3f %.4f %.4f %.4f\n", seen, p.x, p.y, p.z, q.x, q.y, q.z); }
    }
    if (f) std::fclose(f); return r;
}
void hits() {
    { Bench b; Enemy& e = b.put(0, EnemyType::AttackHeli, LOT + vec3{0, 6, 0}, .6f); for (int k = 0; k < 120; k++) { e.vel = {9, 0, 2}; e.pos += e.vel * TICK; e.yaw += .8f * TICK; b.step(); } const Agree now = compare(b.eyes.out, e, e.pos + vec3{0, 1.9f, 0} - forward_of(e.yaw) * 2.3f, {1.7f, 1.9f, 5.6f}, e.yaw, {"heli_rotor", "rope"}, std::getenv("HITS_HELI")); enemies_unshown(); const Agree rule = compare(b.eyes.out, e, e.pos + vec3{0, 1.9f, 0} - forward_of(e.yaw) * 2.3f, {1.7f, 1.9f, 5.6f}, e.yaw, {"heli_rotor", "rope"});
      std::printf("helicopter in a turn: %.1f %% of what you see is hit, %.1f %% of what you hit is seen (without the picture %.1f and %.1f)\n", now.seen_and_hit(), now.hit_and_seen(), rule.seen_and_hit(), rule.hit_and_seen()); CHECK(now.seen_and_hit() > 90 && now.hit_and_seen() > 87, "helicopter: %.1f %% and %.1f %%", now.seen_and_hit(), now.hit_and_seen()); }
    { Bench b; Enemy& e = b.put(0, EnemyType::Tank, LOT, .4f); e.aim_yaw = 1.5f; b.run(2); const Agree now = compare(b.eyes.out, e, e.pos + vec3{0, 1.35f, 0}, {2.6f, 1.5f, 4.4f}, e.yaw, {}, std::getenv("HITS_TANK")); enemies_unshown(); const Agree rule = compare(b.eyes.out, e, e.pos + vec3{0, 1.35f, 0}, {2.6f, 1.5f, 4.4f}, e.yaw, {});
      std::printf("tank: %.1f %% of what you see is hit, %.1f %% of what you hit is seen (without the picture %.1f and %.1f)\n", now.seen_and_hit(), now.hit_and_seen(), rule.seen_and_hit(), rule.hit_and_seen()); CHECK(now.seen_and_hit() > 92 && now.hit_and_seen() > 89, "tank: %.1f %% and %.1f %%", now.seen_and_hit(), now.hit_and_seen()); }
    { Bench b; Enemy& e = b.put(0, EnemyType::Sentry, LOT, .4f); e.state = EState::Aim; e.aim_yaw = 1.2f; b.run(2); const Agree now = compare(b.eyes.out, e, e.pos + vec3{0, .5f, 0}, {.5f, .55f, .5f}, e.yaw, {}); enemies_unshown(); const Agree rule = compare(b.eyes.out, e, e.pos + vec3{0, .5f, 0}, {.5f, .55f, .5f}, e.yaw, {});
      std::printf("sentry gun: %.1f %% of what you see is hit, %.1f %% of what you hit is seen (without the picture %.1f and %.1f)\n", now.seen_and_hit(), now.hit_and_seen(), rule.seen_and_hit(), rule.hit_and_seen()); }
}
void trouble() {
    const f32 nan = std::numeric_limits<f32>::quiet_NaN(), inf = std::numeric_limits<f32>::infinity(); const EnemyType kinds[3] = {EnemyType::AttackHeli, EnemyType::Tank, EnemyType::Sentry};
    for (EnemyType t : kinds) {
        // every state, in every order, also those it never has; steps of no time, of five seconds, of almost nothing
        Bench b; Enemy& e = b.put(1, t, LOT + vec3{0, t == EnemyType::AttackHeli ? 6.f : 0.f, 0}, 1.f); Rng r{5}; for (int k = 0; k < 400; k++) { e.state = (EState)r.irange(1, (int)EState::Dead); e.state_t = r.range(0, 3); e.hp = r.range(0, e.hp_max); e.rounds = (u16)r.irange(0, 300); e.yaw = r.range(-9, 9); e.aim_yaw = r.range(-9, 9); e.aim_pitch = r.range(-1.6f, 1.6f); if (k % 40 == 0) e.pos += vec3{r.range(-30, 30), 0, r.range(-9, 9)}; b.step(k % 50 == 7 ? 0.f : k % 50 == 9 ? 5.f : k % 50 == 11 ? std::numeric_limits<f32>::min() : r.range(.004f, .1f)); }
        CHECK(b.eyes.good, "%s in random states", edef(t).name);
        for (Ev ev : {Ev::EnemyShot, Ev::TankShot, Ev::SentryEmpty, Ev::VehicleDown}) for (int k = 0; k < 9; k++) { SimEvent q; q.type = ev; q.a = k < 6 ? (i16)e.id : k == 6 ? (i16)-1 : (i16)999; q.b = (i16)(k * 7); q.pos = k == 1 ? vec3{nan, 0, 0} : k == 2 ? vec3{inf, 0, 0} : e.pos; q.dir = k == 3 ? vec3{nan, 0, 1} : k == 4 ? vec3{} : k == 5 ? vec3{inf, 0, 0} : vec3{0, 0, 1}; q.f = k == 7 ? nan : k == 8 ? -5.f : 1e9f; world::vehicles_event(q, b.s); b.step(); } b.run(.3f); CHECK(b.eyes.good, "%s after broken events", edef(t).name);
        // the slot goes to another machine in the same moment, then to somebody else
        e.state = EState::Move; b.step(); for (EnemyType n : kinds) { b.put(1, n, LOT, 0, (u16)(300 + (int)n)); b.step(); CHECK(b.eyes.good && !b.eyes.out.draws.empty(), "the slot of %s taken by %s", edef(t).name, edef(n).name); } b.put(1, EnemyType::Looter, LOT, 0, 400); b.step(); CHECK(b.eyes.out.draws.empty(), "a looter drawn as a machine");
    }
    // somebody who joins late finds a wreck without a second crash; the news of the end comes before the position
    { Bench b; Enemy& e = b.put(0, EnemyType::AttackHeli, LOT, .4f); e.state = EState::Dead; e.state_t = 20; e.hp = 0; b.run(.5f); CHECK(b.eyes.find("veh_gunheli_wreck") && !b.eyes.find("heli_rotor"), "a wreck that was there before crashes again"); }
    { Bench b; Enemy& e = b.put(0, EnemyType::AttackHeli, LOT + vec3{0, 5, 0}, .4f); b.run(1); e.hp = 0; e.state = EState::Dying; e.state_t = 0; b.run(1); e.state = EState::Dead; e.state_t = 0; e.pos.y = 1.2f; b.step(); e.pos.y = 0; b.run(.6f); const DrawItem* w = b.eyes.find("veh_gunheli_wreck"); CHECK(w && std::fabs(at(w->xform).y) < .02f, "the wreck hangs in the air: %.2f m", w ? at(w->xform).y : 9.f); }
    // a guest's picture jumps by three meters and is smooth again within a second
    { Bench b; Enemy& e = b.put(0, EnemyType::AttackHeli, LOT + vec3{0, 6, 0}, 0); b.run(1); e.pos.x += 3; f32 most = 0; vec3 was = at(b.eyes.find("veh_gunheli")->xform); for (int k = 0; k < 90; k++) { b.step(); const vec3 p = at(b.eyes.find("veh_gunheli")->xform); most = std::max(most, dist(p, was)); was = p; } CHECK(most < .9f && dist_xz(was, e.pos) < .5f, "a jump of %.2f m in one picture, %.2f m off after a second and a half", most, dist_xz(was, e.pos)); }
}
void crowd() {                                              // the most there can be at once: two helicopters, a tank, four sentry guns, all of them busy. And the same at 30 and at 240 pictures per second
    Bench b; Enemy* h[3] = {&b.put(0, EnemyType::AttackHeli, LOT + vec3{-12, 6, 0}, PI), &b.put(1, EnemyType::AttackHeli, LOT + vec3{12, 6, 0}, PI), &b.put(2, EnemyType::Tank, LOT, PI)}; for (int i = 0; i < 4; i++) b.put(4 + i, EnemyType::Sentry, LOT + vec3{(f32)i * 2 - 3, 0, -9}, 0); size_t draws = 0, sprites = 0, lights = 0;
    for (int k = 0; k < 60 * 12; k++) { for (Enemy& e : b.s.enemies) if (e.active()) { e.state = EState::Fire; e.hp = e.hp_max * .2f; if (k % 6 == 0) { b.event(Ev::EnemyShot, e, {0, 0, -1}); if (e.rounds) e.rounds--; } } if (k % 480 == 100) b.event(Ev::TankShot, *h[2], {0, 0, -1}); b.step(); draws = std::max(draws, b.eyes.out.draws.size()); sprites = std::max(sprites, b.eyes.out.sprites.size()); lights = std::max(lights, b.eyes.out.lights.size()); }
    const f64 mean = b.eyes.ms / (f64)b.eyes.pictures; CHECK(b.eyes.good && draws < 600 && sprites < 900 && lights < 60, "%zu things, %zu sprites, %zu lights", draws, sprites, lights); CHECK(mean < 1.5, "%.2f ms in a picture", mean); std::printf("everything at once: %.3f ms of the processor in a picture, %.2f at worst; %zu things, %zu sprites, %zu lights\n", mean, b.eyes.worst, draws, sprites, lights);
    int n[2]; for (int i = 0; i < 2; i++) { Bench q; Enemy& e = q.put(0, EnemyType::AttackHeli, LOT + vec3{0, 6, 0}, PI); e.hp = e.hp_max * .1f; const int per = i ? 4 : 1; for (int k = 0; k < 60 * 6; k++) { q.s.tick++; q.s.time += TICK; if (i || k % 2) for (int j = 0; j < per; j++) q.eyes.look(q.s, i ? TICK / 4 : TICK * 2, i ? (f32)(j + 1) / 4 : 1.f); } n[i] = q.eyes.pictures_of("smoke") + q.eyes.pictures_of("fire"); CHECK(q.eyes.good, "a broken picture at another speed"); } CHECK(std::abs(n[0] - n[1]) < std::max(20, n[0] / 3), "smoke at 30 pictures per second %d, at 240 %d", n[0], n[1]);
}
}
int main() {
    vfs_init(BF_DEV_DATA_DIR, nullptr); log_set_level(LogLevel::Error); Json j; if (!json_load("fx_atlas.json", j) || !map_load("store", store)) { std::puts("the store or the pictures are missing"); return 1; } for (const Json& s : j["sprites"].a) atlas.push_back(s["name"].str());
    struct { const char* name; void (*run)(); } const all[] = {{"flight", flight}, {"men on ropes", men}, {"wrecks", wrecks}, {"tank", tank}, {"sentry gun", sentry}, {"hits", hits}, {"trouble", trouble}, {"a crowd", crowd}}; for (auto& a : all) { const int before = g_fail; a.run(); if (g_fail != before) std::printf("  ^ %s\n", a.name); }
    CHECK(missing.empty(), "%s and %zu more do not exist", missing.begin()->c_str(), missing.size() - 1); return finish("client vehicles");
}
