// The effects without a graphics card: small stand-ins take the place of the renderer and count what they are given.
//   test_client_fx            every check, a few seconds
//   test_client_fx gratings   only this part of them
// What it proves: every event, also a broken, repeated or late one, gives finite pictures that exist in the atlas; nothing is left over; panes, cars and lamps are found where they are; standing smoke
// hides what is behind it; the particle list has an end; six thousand particles stay inside the time they may take.
#include "test_game_sim_kit.h"
#include "asset/json.h"
#include "client/characters_internal.h"
#include "client/client.h"
#include "client/fx_grate.h"
#include "client/fx_surface.h"
#include "client/fx_sway.h"
#include "game/replication_rows.h"
#include "ui/ui.h"
#include <algorithm>
#include <chrono>
#include <limits>
#include <set>
#include <string>

// ---- stand-ins for the renderer and for the parts of the game that need it ----
namespace {
struct Cell { std::string name; int frames = 1; }; std::vector<Cell> atlas; std::set<std::string> missing; std::vector<Decal> marks; f32 shake = 0; bool gun_drawn = true, board_drawn = false; vec3 gun_at{0, 1.5f, -.6f}, gun_way{0, 0, -1}; mat4 board; people::Person friend_shown; GfxSettings settings; f32 wet_from_z = 1e9f;
void atlas_read() { Json j; if (!json_load("fx_atlas.json", j)) return; for (const Json& s : j["sprites"].a) atlas.push_back({s["name"].str(), std::max(1, (int)s["frames"].num(1))}); }
}
namespace bf {
UiEnv& ui_env() { static UiEnv e; return e; }
const GfxSettings& gfx_settings() { return settings; }
u16 fx_sprite(std::string_view name) { for (size_t i = 0; i < atlas.size(); i++) if (atlas[i].name == name) return (u16)i; missing.insert(std::string(name)); return 0xffff; }
void gfx_add_decal(const Decal& d) { marks.push_back(d); }
void gfx_clear_decals() { marks.clear(); }
std::vector<MeshInfo> meshes(1); std::map<std::string, MeshId, std::less<>> mesh_ids;
MeshId gfx_mesh(std::string_view name) {                    // the real size of the mesh stands at the beginning of its file
    if (auto it = mesh_ids.find(name); it != mesh_ids.end()) return it->second;
    MeshInfo q; q.bounds.lo = {-.65f, -.4f, -.18f}; q.bounds.hi = {.65f, 1.f, .18f}; if (std::vector<u8> d; vfs_read(strf("mesh/%.*s.bfm", (int)name.size(), name.data()), d) && d.size() > 60) { f32 b[6]; std::memcpy(b, d.data() + 28, sizeof b); q.bounds.lo = {b[0], b[1], b[2]}; q.bounds.hi = {b[3], b[4], b[5]}; }
    meshes.push_back(q); return mesh_ids[std::string(name)] = (MeshId)(meshes.size() - 1);
}
bool gfx_socket(MeshId, std::string_view, vec3&, quat&, i32*) { return false; }
const MeshInfo& gfx_mesh_info(MeshId id) { return meshes[(size_t)id < meshes.size() ? (size_t)id : 0]; }
namespace world { f32 lamp_level(int) { return 1.f; } }
void camera_shake(f32 amount, f32) { shake = std::max(shake, amount); }
bool viewmodel_muzzle(vec3& pos, vec3& dir) { pos = gun_at; dir = gun_way; return gun_drawn; }
bool machine_here(EnemyType t) { return is_machine(t); }
bool characters_muzzle(bool, int, vec3&, vec3&) { return false; }
bool viewmodel_shield(mat4& at) { at = board; return board_drawn; }
namespace people { const Person* person_shown(bool foe, int i) { return !foe && i == 1 ? &friend_shown : nullptr; } }
bool world_under_sky(const Sim&, vec3 p) { return p.z > 33.f || p.z > wet_from_z; }
}

namespace {
constexpr f32 DT = 1.f / 60.f; const MapData& store() { static MapData m; static bool ok = map_load("store", m); if (!ok) { std::puts("the store is missing"); std::exit(1); } return m; }
struct Bench {                                              // a match in the store that stands still, with one pair of eyes
    Sim s; View v; Scene out; f64 update_ms = 0, draw_ms = 0;
    explicit Bench(vec3 eye = {-3.4f, 1.6f, 6.5f}, f32 yaw = PI) { log_set_level(LogLevel::Error); sim_init(s, store(), 1, true); sim_add_player(s, "eyes", 0); sim_start(s); s.events.clear(); s.rain = 0; look(eye, yaw); fx_reset(); marks.clear(); shake = 0; step(1); }
    void look(vec3 eye, f32 yaw, f32 pitch = 0) { v.eye = eye; v.rot = quat_yaw_pitch_roll(yaw, pitch, 0); v.fov_y = 1.05f; s.players[0].body.pos = eye - vec3{0, 1.6f, 0}; }
    void event(const SimEvent& e) { fx_event(e, s, v); }
    void step(int n, f32 dt = DT) { for (int i = 0; i < n; i++) { s.time += dt; s.tick++; const f64 a = cpu_ms(); fx_update(s, v, dt); const f64 b = cpu_ms(); out.sprites.clear(); out.beams.clear(); out.lights.clear(); out.draws.clear(); out.hidden.clear(); fx_draw(v, out); update_ms = b - a; draw_ms = cpu_ms() - b; } }
    int count(const char* name) const { int n = 0; for (const Sprite& q : out.sprites) n += q.tex < atlas.size() && atlas[q.tex].name == name; return n; }
    int big() const { int n = 0; for (const Sprite& q : out.sprites) n += q.size > .02f && !(q.size < .06f && q.flags == SPRITE_LIT); return n; }                    // without the specks of dust that always float in the store
};
// Everything handed to the renderer must be a number it can draw, and a picture that exists.
bool sound(const Scene& o, const char* where) {
    int bad = 0; auto fine = [](f32 x) { return std::isfinite(x); };
    for (const Sprite& q : o.sprites) { const bool ok = finite(q.pos) && fine(q.size) && q.size > 0 && q.size < 40.f && fine(q.color.x + q.color.y + q.color.z + q.color.w) && q.color.w >= 0 && q.color.x >= 0 && fine(q.rot) && fine(q.heat) && q.heat >= 0 && finite(q.axis) && fine(q.stretch) && q.tex < atlas.size() && q.frame >= 0 && q.frame <= (f32)atlas[std::min<size_t>(q.tex, atlas.size() - 1)].frames - 1.f + 1e-3f; if (!ok && bad++ == 0) std::printf("  %s: sprite %s at %.2f %.2f %.2f size %.3f frame %.2f color %.2f %.2f %.2f %.2f\n", where, q.tex < atlas.size() ? atlas[q.tex].name.c_str() : "?", q.pos.x, q.pos.y, q.pos.z, q.size, q.frame, q.color.x, q.color.y, q.color.z, q.color.w); }
    for (const Beam& b : o.beams) if (!(finite(b.a) && finite(b.b) && fine(b.width) && b.width > 0 && b.tex < atlas.size())) bad++;
    for (const Light& l : o.lights) if (!(finite(l.pos) && fine(l.intensity) && l.intensity >= 0 && l.radius > 0 && fine(l.radius))) bad++;
    for (const DrawItem& d : o.draws) for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) if (!fine(d.xform.m[c][r])) { bad++; c = r = 4; }
    return bad == 0;
}
bool sound_marks() { for (const Decal& d : marks) if (!(finite(d.pos) && finite(d.size) && std::isfinite(d.rot.x + d.rot.y + d.rot.z + d.rot.w) && d.size.x > 0 && d.size.x < 30 && d.life > 0 && d.tex < atlas.size() && d.frame >= 0 && d.frame < (f32)atlas[d.tex].frames)) return false; return true; }

// ---- the checks ----
void every_event() {
    Bench b; const vec3 at{-3.4f, 1.1f, 11.f};              // what each event shows is judged in the game; here nothing may break, whatever the numbers are
    for (int t = 1; t <= (int)rep::last_of<Ev>(); t++) for (int k = 0; k < 6; k++) {
        SimEvent e; e.type = (Ev)t; e.pos = at; e.dir = {0, 0, k & 1 ? 1.f : -1.f}; e.f = 5; if (k == 1) { e.a = 0; e.b = 6; e.c = 1; } if (k == 2) { e.a = 32767; e.b = 32767; e.c = 0xffffffffu; e.f = 1e9f; } if (k == 3) { e.a = -32768; e.b = -32768; e.c = 0x7f; e.dir = {}; e.f = -1; } if (k == 4) { e.a = 1; e.b = 2; e.c = 2; e.f = 0; e.dir = {0, 1e-9f, 0}; } if (k == 5) { e.a = 0; e.b = 12; e.c = 3; e.pos = {500, -80, 900}; }
        b.event(e); b.step(3); CHECK(sound(b.out, "every event"), "event %d, numbers %d", t, k);
    }
    CHECK(sound_marks(), "a mark with a broken number"); b.step(60 * 9); CHECK(b.big() == 0 && b.out.beams.empty() && b.out.lights.empty(), "%d pictures, %zu lights still there nine seconds later", b.big(), b.out.lights.size());
    CHECK(missing.empty(), "%s and %zu more are not in the atlas", missing.begin()->c_str(), missing.size() - 1);
}
void explosions() {
    int flashes = 0;
    for (int k = 0; k <= (int)rep::last_of<Boom>(); k++) {
        Bench b; SimEvent e; e.type = Ev::Explosion; e.c = (u32)k; e.f = BLASTS[k].radius; e.pos = {-3.4f, .1f, 13.5f}; b.event(e); b.step(2); f32 light = 0; for (const Light& l : b.out.lights) light += l.intensity; CHECK(light > 30, "boom %d is dark: %.0f", k, light); CHECK(shake > .1f, "boom %d does not shake the camera", k);
        for (const Sprite& q : b.out.sprites) if (atlas[q.tex].name == "glow" && q.size > .5f) { flashes++; CHECK((q.flags & SPRITE_SOFT) && q.heat > 0, "the floor cuts the flash of boom %d off along a straight line (fx_sprite.vert)", k); }
        const int once = b.big(); const size_t scars = marks.size(); b.event(e); b.step(1); CHECK(marks.size() == scars && b.big() <= once + 40, "the same explosion counted twice: %d, then %d pictures", once, b.big()); CHECK(once > 20, "boom %d has %d pictures", k, once);
        b.step(18); light = 0; for (const Light& l : b.out.lights) light += l.intensity; CHECK(light < 200, "boom %d still lights the room after a third of a second", k); const int full = b.big(); b.step(60 * 9); CHECK(b.big() == 0, "boom %d leaves %d pictures", k, b.big()); if (k == 0) std::printf("a hand grenade: %d pictures after .3 s\n", full);
    }
    CHECK(flashes >= 8, "only %d of the blasts begin with a flash", flashes); std::printf("%d kinds of blast, %d flashes with a soft edge\n", (int)rep::last_of<Boom>() + 1, flashes);
    // one fire, one clock: at any moment every flame is as hot as the others, or a small one stands as a dark spot in front of a big one; after a second it is out
    Bench f; SimEvent g; g.type = Ev::Explosion; g.f = 6; g.pos = {-3.4f, .1f, 13.5f}; f.event(g); f.step(15); auto heat = [&](f32& lo, f32& hi) { int n = 0; lo = 1e9f; hi = 0; for (const Sprite& q : f.out.sprites) if (atlas[q.tex].name == "fire") { lo = std::min(lo, q.heat); hi = std::max(hi, q.heat); n++; } return n; };
    f32 lo, hi; const int flames = heat(lo, hi); CHECK(flames >= 4 && hi > 1.f && lo > hi * .98f, "%d flames between %.2f and %.2f", flames, lo, hi); f.step(45); heat(lo, hi); CHECK(hi < .2f, "still burning after a second: %.2f", hi);
    // dust falls from the ceiling, but not from the sky
    Bench in; SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {-3.4f, .1f, 13.5f}; in.event(e); in.step(50); int high = 0; for (const Sprite& q : in.out.sprites) high += q.size > .05f && q.pos.y > 5.f; CHECK(high >= 4, "no dust under the ceiling: %d", high);
    Bench out({0, 1.5f, 40}, PI); e.pos = {0, 0, 47}; out.event(e); out.step(50); high = 0; for (const Sprite& q : out.out.sprites) high += q.size > .05f && q.pos.y > 6.5f; CHECK(high == 0, "%d clouds fall from the open sky", high);
}
// A claymore blows one way. Everything it throws and every mark it leaves lies in front of it; what stands behind it gets nothing but a little dust.
void claymore_goes_forward() {
    for (int turn = 0; turn < 4; turn++) {
        const vec3 at{-3.4f, .12f, 10.f}, way = dir_from_yaw_pitch((f32)turn * PI * .5f, 0); Bench b; SimEvent e; e.type = Ev::Explosion; e.a = 0; e.c = (u32)Boom::Claymore; e.f = CLAY_REACH_M; e.pos = at; e.dir = way; const auto t0 = std::chrono::steady_clock::now(); b.event(e); const f64 ms = std::chrono::duration<f64, std::milli>(std::chrono::steady_clock::now() - t0).count(); b.step(1); CHECK(sound(b.out, "a claymore") && sound_marks(), "a claymore with a broken number");
        int front = 0, back = 0; f32 worst = 0, reach = 0; auto ahead = [&](vec3 p) { return dot(vec3{p.x - at.x, 0, p.z - at.z}, way); };
        int balls = 0; for (const Beam& q : b.out.beams) { balls++; reach = std::max(reach, ahead(q.b)); CHECK(ahead(q.b) > 0, "a steel ball flies backwards"); } b.step(10);
        for (const Sprite& q : b.out.sprites) if (q.size > .02f && !(q.size < .06f && q.flags == SPRITE_LIT) && q.pos.y < 3.5f) { const f32 x = ahead(q.pos); (x > 0 ? front : back)++; worst = std::min(worst, x - q.size * .25f); }
        CHECK(balls >= 10, "%d steel balls are seen", balls); CHECK(front > 60 && back < front / 6, "turn %d: %d pictures in front, %d behind", turn, front, back); CHECK(worst > -1.3f, "turn %d: dust %.1f m behind the mine", turn, -worst);
        int marked = 0; for (const Decal& d : marks) { const vec3 o{d.pos.x - at.x, 0, d.pos.z - at.z}; if (length(o) < .3f || d.pos.y > 6) continue; marked++; const f32 a = std::acos(clampf(dot(normalize(o), way), -1, 1)); CHECK(a < CLAY_WEDGE + .12f && length(o) < CLAY_REACH_M + .5f, "turn %d: a mark %.0f degrees beside the middle, %.1f m away", turn, a * 180 / PI, length(o)); }
        CHECK(marked >= 24 && ms < 2, "turn %d: only %d marks, %.2f ms", turn, marked, ms); std::printf("a claymore: %d steel balls, %d marks, %d pictures in front and %d behind it, %.2f ms for all of it\n", balls, marked, front, back, ms); b.step(60 * 9); CHECK(b.big() == 0, "a claymore leaves %d pictures", b.big());
    }
    // whoever stands in front of it feels it more than whoever stands behind it
    f32 felt[2]; for (int k = 0; k < 2; k++) { Bench b; SimEvent e; e.type = Ev::Explosion; e.c = (u32)Boom::Claymore; e.f = CLAY_REACH_M; e.pos = {-3.4f, .12f, 11.f}; e.dir = {0, 0, k ? 1.f : -1.f}; b.event(e); felt[k] = shake; } CHECK(felt[0] > felt[1] * 1.3f && felt[1] > .1f, "in front %.2f, behind %.2f", felt[0], felt[1]);
}
// The attack helicopter: every round it sends is seen where it lands, also the ones the rules do not tell of, and none of them twice.
void helicopter_rounds() {
    Bench b; Enemy& h = b.s.enemies[4]; h = {}; h.id = 9; h.type = EnemyType::AttackHeli; h.state = EState::Fire; h.hp = 900; h.pos = {-3.4f, 6.5f, 22}; const vec3 gun = h.pos + vec3{1.25f, -.4f, -1.3f}, aim = normalize(vec3{-3.4f, 0, 15.f} - gun); const RayHit r = b.s.world.ray(gun, aim, 60, COL_BLOCKS_BULLETS); CHECK(r.hit && r.normal.y > .9f && r.surface != Surface::Metal, "the floor is not free there: surface %d at %.1f %.1f %.1f", (int)r.surface, r.pos.x, r.pos.y, r.pos.z);
    SimEvent e; e.type = Ev::EnemyShot; e.a = 9; e.b = (i16)WeaponId::SpinCycle; e.pos = gun; e.dir = aim; e.f = r.t; b.event(e); const size_t one = marks.size(); CHECK(one >= 1 && dist(marks[0].pos, r.pos) < .05f, "%zu marks where the round lands", one);
    SimEvent i; i.type = Ev::Impact; i.a = -1; i.b = -1; i.c = (u32)r.surface; i.pos = r.pos; i.dir = r.normal; b.event(i); CHECK(marks.size() == one, "the same round leaves a second mark"); b.step(5); CHECK(marks.size() > one, "the round between two others is not seen"); CHECK(sound(b.out, "a heavy round") && b.count("burst") >= 1, "no jet of dust");
    i.pos = r.pos + vec3{3, 0, 0}; const size_t two = marks.size(); b.event(i); CHECK(marks.size() > two, "a stray bullet somewhere else is swallowed");
    // somebody stands in the way: nothing jumps up behind him
    b.step(60); const size_t three = marks.size(); e.f = r.t * .5f; b.event(e); b.step(5); CHECK(marks.size() == three, "a round that hit a man goes on to the floor");
    // two and a half seconds of fire: a line of marks, and the list of casings stays in its bounds
    marks.clear(); size_t most = 0; f64 slow = 0; for (int k = 0; k < 150; k++) { if (k % 6 == 0) { const vec3 to{-3.4f, 0, 17.f - (f32)k * .05f}; e.dir = normalize(to - gun); const RayHit q = b.s.world.ray(gun, e.dir, 60, COL_BLOCKS_BULLETS); e.f = q.hit ? q.t : 60; b.event(e); } b.step(1); most = std::max(most, b.out.sprites.size()); slow = std::max(slow, b.update_ms + b.draw_ms); }
    CHECK(marks.size() > 40 && sound_marks() && sound(b.out, "a burst"), "%zu marks of a burst", marks.size()); CHECK(b.out.draws.size() <= 56, "%zu casings", b.out.draws.size()); std::printf("a burst of the helicopter: %zu marks, at most %zu pictures, slowest picture %.3f ms\n", marks.size(), most, slow);
    // its skin and its engine
    SimEvent a; a.type = Ev::ArmorHit; a.a = 9; a.b = HIT_BODY; a.c = 0; a.pos = h.pos; a.dir = {0, .3f, 1}; a.f = 20; b.step(60 * 9); const size_t before = marks.size(); b.event(a); b.step(1); const int hull = b.big(); b.step(60 * 9); a.b = HIT_WEAK; b.event(a); b.step(1); CHECK(b.big() > hull * 1.4f && b.count("fire") >= 1, "%d pictures on its skin, %d on its engine", hull, b.big()); CHECK(marks.size() == before, "a mark hangs in the air where the helicopter was hit"); h = {};
}
// A shell of the tank: everything that hangs from the ceiling swings, on its own hook, and hangs still again a few seconds later. While it swings the map must not show it a second time.
void building_answers() {
    auto blast = [](Bench& b, Boom k, vec3 at) { SimEvent e; e.type = Ev::Explosion; e.c = (u32)k; e.f = BLASTS[(int)k].radius; e.pos = at; b.event(e); }; const vec3 at{-3.4f, .1f, 13.5f};
    Bench b; const SwayNow rest = sway_now(); CHECK(rest.things > 90 && rest.moving == 0 && b.out.hidden.empty(), "%d things hang from the ceiling, %d of them move", rest.things, rest.moving); blast(b, Boom::TankShell, at); int most = 0, dust = 0, rods = 0; f32 widest = 0, bent = 0, gap = 0; f64 slow = 0; const MeshId low = gfx_mesh("fx_rod_low");
    for (int i = 0; i < 60 * 4; i++) {
        b.step(1); const SwayNow q = sway_now(); most = std::max(most, q.moving); widest = std::max(widest, q.widest); rods = std::max(rods, q.rods); bent = std::max(bent, q.bent); for (size_t k = 1; k < b.out.draws.size(); k++) if (b.out.draws[k].mesh == low) gap = std::max(gap, dist(mul_point(b.out.draws[k].xform, {0, 1.71f, 0}), mul_point(b.out.draws[k - 1].xform, {0, 1.71f, 0}))); slow = std::max(slow, b.update_ms + b.draw_ms); std::set<u32> once(b.out.hidden.begin(), b.out.hidden.end()); CHECK(once.size() == b.out.hidden.size() && b.out.draws.size() == b.out.hidden.size() + (size_t)q.rods && (int)once.size() >= q.moving, "picture %d: %zu copies hidden, %zu different, %zu drawn", i, b.out.hidden.size(), once.size(), b.out.draws.size());
        if (i == 80) for (const Sprite& w : b.out.sprites) dust += w.size > .05f && w.pos.y > 3.5f && w.pos.y < 6.6f;
        if (i % 40 == 0) CHECK(sound(b.out, "the lamps swing"), "picture %d", i);
    }
    std::printf("a tank shell: %d of %d things swing, at most %.1f degrees, %d clouds of dust below them, slowest picture %.3f ms\n", most, rest.things, widest / DEG, dust, slow); CHECK(most > 40 && widest > 6 * DEG && widest < 16 * DEG, "%d swing, %.1f degrees", most, widest / DEG); CHECK(dust > 8, "%d clouds of dust under the lamps", dust);
    std::printf("the rods of the walkways: %d bend, the turnbuckle goes out %.1f cm at most, its two halves stay together within %.1f mm\n", rods, bent * 100, gap * 1000); CHECK(rods > 10 && bent > .02f && bent < .09f && gap < .003f, "%d rods, %.3f m, gap %.4f m", rods, bent, gap);
    b.step(60 * 6); CHECK(sway_now().moving == 0 && b.out.hidden.empty() && b.out.draws.empty(), "%d still swing after ten seconds", sway_now().moving);
    // one after the other they do not turn over, a small charge only stirs what hangs above it, and far away outside nothing moves
    for (int i = 0; i < 12; i++) { blast(b, Boom::TankShell, at + vec3{.5f * (f32)i, 0, 0}); b.step(20); CHECK(sway_now().widest < 30 * DEG, "%.0f degrees after %d shells", sway_now().widest / DEG, i + 1); } fx_reset(); CHECK(sway_now().moving == 0, "it still swings in the next match"); b.step(1); CHECK(b.out.hidden.empty(), "a lamp is hidden in the next match");
    blast(b, Boom::Frag, at); CHECK(sway_now().moving == 0, "a hand grenade moves %d lamps", sway_now().moving); b.step(30); blast(b, Boom::Claymore, at); const int few = sway_now().moving; CHECK(few > 0 && few < most / 3, "a claymore moves %d of %d", few, most); sway_still(); blast(b, Boom::TankShell, {0, .1f, 95}); CHECK(sway_now().moving == 0, "%d move although the shell burst on the road", sway_now().moving);
}
// Our own sentry gun fires like any other gun, the tank and the helicopter draw their fire themselves
void sentry_and_dog() {
    Bench b; Enemy& g = b.s.enemies[4]; auto shoot = [&](EnemyType t) { g = {}; g.id = 9; g.type = t; g.state = EState::Fire; g.hp = 300; g.pos = {-3.4f, 0, 11}; SimEvent e; e.type = Ev::EnemyShot; e.a = 9; e.b = (i16)WeaponId::BulkBuy; e.pos = g.pos + vec3{0, .75f, .61f}; e.dir = {0, 0, 1}; e.f = 9; b.event(e); b.event(e); b.step(1); };
    shoot(EnemyType::Sentry); CHECK(b.count("muzzle_a") == 2 && b.out.beams.size() == 2 && b.out.draws.size() == 1, "a sentry gun: %d flames, %zu tracers, %zu casings for two rounds", b.count("muzzle_a"), b.out.beams.size(), b.out.draws.size()); if (!b.out.beams.empty()) { const vec4 c = b.out.beams[0].color; CHECK(c.y > c.x * .7f, "its tracers look like those of an enemy"); }
    fx_reset(); shoot(EnemyType::Tank); CHECK(b.count("muzzle_a") == 0 && b.out.beams.empty(), "the fire of the tank is drawn twice"); fx_reset();
    auto fall = [&](EState st) { g = {}; g.id = 9; g.type = EnemyType::RoboDog; g.state = st; g.hp = 1; g.pos = {-3.4f, 0, 11}; SimEvent e; e.type = Ev::RoboKnocked; e.a = 9; e.pos = g.pos; b.event(e); b.event(e); int n = 0; for (int k = 0; k < 8; k++) { b.step(3); n = std::max(n, b.big()); } /* its sparks flicker, one single moment says little */ CHECK(sound(b.out, "a robot dog"), "a robot dog"); b.step(60 * 9); CHECK(b.big() == 0, "%d pictures of the dog are left", b.big()); return n; };
    const int sleeps = fall(EState::Knocked), lost = fall(EState::Dead); CHECK(sleeps > 1 && lost > sleeps * 1.5f, "%d pictures when it can be switched on again, %d when it is lost", sleeps, lost); g = {};
}
// Every gun that fires has a flame, a light and a tracer; a double shows which barrel it was; forty rounds a second stay inside every list
void every_gun() {
    const vec3 at_was = gun_at, way_was = gun_way; gun_at = {-3.5f, 1.48f, 7.2f}; gun_way = {0, 0, 1};
    for (int id = (int)WeaponId::StockingStuffer; id < (int)WeaponId::COUNT; id++) {
        Bench b; Player& p = b.s.players[0]; p.weapons[0] = {(WeaponId)id, 1, 0, 1, 50}; p.cur = 0; const WeaponDef& w = wdef((WeaponId)id); if (w.cls == WeaponClass::Crossbow || w.cls == WeaponClass::Wonder) continue; auto shot = [&] { SimEvent e; e.type = Ev::PlayerShot; e.a = 0; e.b = (i16)id; e.pos = {-3.4f, 1.5f, 7}; e.dir = {0, 0, 1}; e.f = 20; b.event(e); };
        shot(); b.step(1); f32 light = 0; for (const Light& l : b.out.lights) light += l.intensity; const bool line = !b.out.beams.empty(); CHECK(b.count("muzzle_a") == 1 && light > (id == (int)WeaponId::SelfCheckout ? .1f /* its silencer hides nearly all of it */ : .3f) && sound(b.out, w.name), "%s: %d flames, %.2f of light", w.name, b.count("muzzle_a"), light); CHECK(line == (w.projectile_speed <= 0), "%s: %zu tracers", w.name, b.out.beams.size());
        if (id == (int)WeaponId::TwoForOne) { auto at = [&] { for (const Sprite& q : b.out.sprites) if (q.tex < atlas.size() && atlas[q.tex].name == "muzzle_a") return dot(q.pos, rotate(b.v.rot, {1, 0, 0})); return 9.f; }; const f32 left = at(); b.step(30); p.weapons[0].mag = 0; shot(); b.step(1); CHECK(at() - left > .015f && at() - left < .05f, "both barrels fire from the same place: %.3f", at() - left); }
        size_t most = 0, brass = 0; f64 slow = 0; const int every = std::max(1, (int)std::lround(3600.f / w.rpm)); for (int i = 0; i < 240; i++) { if (i % std::max(1, every) == 0) for (int k = 0; k < (w.rpm > 3600 ? 2 : 1); k++) shot(); b.step(1); most = std::max(most, b.out.sprites.size()); brass = std::max(brass, b.out.draws.size()); slow = std::max(slow, b.update_ms + b.draw_ms); }
        CHECK(sound(b.out, w.name) && brass <= 72 && most < 1400, "%s for four seconds: %zu pictures, %zu casings", w.name, most, brass); if (id >= (int)WeaponId::TwoForOne) std::printf("%s for four seconds: at most %zu pictures, %zu casings, slowest picture %.3f ms\n", w.name, most, brass, slow);
    }
    gun_at = at_was; gun_way = way_was;
}
void hits_differ() {                                        // head, body, leg and a shotgun up close can be told apart
    auto count = [&](HitPart part, f32 damage, int& star, int& drop, int& feather) { Bench b; Enemy& e = b.s.enemies[3]; e = {}; e.id = 7; e.type = EnemyType::Looter; e.hp = 60; e.pos = {-3.4f, 0, 11}; star = drop = feather = 0; int all = 0; b.step(1); const int idle = (int)b.out.sprites.size(); for (int k = 0; k < 20; k++) { SimEvent h; h.type = Ev::BloodHit; h.a = 7; h.b = (i16)part; h.c = 0; h.pos = {-3.4f, part == HIT_LEG ? .4f : part == HIT_HEAD ? 1.65f : 1.2f, 10.8f}; h.dir = {0, 0, 1}; h.f = damage; b.event(h); b.step(1); CHECK(sound(b.out, "a hit"), "a hit"); star += b.count("star"); drop += b.count("blood_drop"); feather += b.count("feather"); all += (int)b.out.sprites.size() - idle; b.step(60 * 5); } return all / 20; };
    int star[4], drop[4], feather[4]; const int head = count(HIT_HEAD, 60, star[0], drop[0], feather[0]), body = count(HIT_BODY, 30, star[1], drop[1], feather[1]), leg = count(HIT_LEG, 20, star[2], drop[2], feather[2]), slam = count(HIT_BODY, 240, star[3], drop[3], feather[3]);
    std::printf("pictures of a hit: head %d, body %d, leg %d, shotgun up close %d\n", head, body, leg, slam); CHECK(star[0] >= 20 && star[1] == 0 && star[2] == 0, "only a head hit has a spark of white"); CHECK(head > body * 1.6f && leg < head && slam > body * 1.8f, "head %d, body %d, leg %d, shotgun %d", head, body, leg, slam); CHECK(drop[2] < drop[1] && drop[1] < drop[3], "drops: leg %d, body %d, shotgun %d", drop[2], drop[1], drop[3]);
    // the rules mark up to five places of one shot of a shotgun, each with its own small damage: together they are one heavy blow, a single one at the edge of the circle is not
    auto shot = [&](int marks) { Bench b; Player& p = b.s.players[0]; p.weapons[0] = {WeaponId::Doorbuster, 1, 0, 8, 50}; p.cur = 0; p.body.pos = {-3.4f, 0, 8}; b.step(1); for (int i = 0; i < marks; i++) { SimEvent h; h.type = Ev::BloodHit; h.a = 7; h.b = HIT_BODY; h.c = 0; h.pos = {-3.4f + .05f * (f32)i, 1.2f, 10.8f}; h.dir = {0, 0, 1}; h.f = 20; b.event(h); } b.step(3); return b.count("dust"); };
    const int one = shot(1), five = shot(5), ten = shot(10); CHECK(five >= one + 3 && ten < five * 2 + 3, "clouds of dust: %d from one mark, %d from five, %d from ten", one, five, ten);
}
void knife() {                                              // blood only out of somebody who bleeds, whatever stands near: the hit right before the thrust says what the blade met
    struct Case { EnemyType who; Ev hit; HitPart part; f32 beside; bool bleeds; const char* name; }; const Case C[] = {{EnemyType::Looter, Ev::BloodHit, HIT_BODY, 0, true, "a looter"}, {EnemyType::Assault, Ev::ArmorHit, HIT_BODY, 0, true, "a vest"}, {EnemyType::Riot, Ev::ShieldHit, HIT_SHIELD, 0, false, "a raised shield"}, {EnemyType::Juggernaut, Ev::ArmorHit, HIT_BODY, 0, false, "the plates of a Juggernaut"}, {EnemyType::RoboDog, Ev::ArmorHit, HIT_BODY, 0, false, "a robot dog"}, {EnemyType::Tank, Ev::ArmorHit, HIT_BODY, 3.2f, false, "the tail of a tank"}};
    for (const Case& c : C) {
        Bench b; Enemy& e = b.s.enemies[3]; e = {}; e.id = 7; e.type = c.who; e.state = EState::Move; e.hp = 60; e.pos = {-3.4f + c.beside, 0, 11}; b.step(1); int red = 0, steel = 0; const vec3 at{-3.4f, 1.2f, 10.6f};
        for (int k = 0; k < 4; k++) { b.event({c.hit, 7, (i16)c.part, 0, at, {0, 0, 1}, 320}); b.event({Ev::Melee, 0, 1, 0, at, {0, 0, 1}, 0}); b.step(2); CHECK(sound(b.out, "a thrust"), "%s", c.name); red += b.count("blood_puff") + b.count("blood_drop"); steel += b.count("spark"); b.step(60 * 4); }
        std::printf("the knife meets %s: %d drops and clouds of blood, %d sparks\n", c.name, red, steel); CHECK(c.bleeds ? red > 20 : red == 0 && steel > 40, "%s: %d drops and clouds of blood, %d sparks", c.name, red, steel);
    }
}
void shields() {                                            // a mark for every bullet on the riot shield, on my own and on a friend's; they are gone when it breaks
    Bench b; sim_add_player(b.s, "friend", 1); auto marks_on = [&] { return b.count("bullet_metal") + b.count("bullet_glass") + b.count("crack"); };
    for (const int who : {0, 1}) {
        fx_reset(); Player& p = b.s.players[who]; p.shield = SHIELD_HP; p.stance = Stance::Crouch; p.eye = 1.05f; if (who) p.body.pos = {-3.4f, 0, 10}; p.yaw = who ? 0.f : PI; b.v.eye = who ? vec3{-3.4f, 1.6f, 6.5f} : p.eye_pos();
        const mat4 at = mat_trs(p.body.pos + dir_from_yaw_pitch(p.yaw, 0) * .6f + vec3{0, .6f, 0}, quat_yaw(p.yaw)); board = at; board_drawn = who == 0; friend_shown.has_shield = who == 1; friend_shown.shield = at; b.step(2); CHECK(marks_on() == 0, "%d marks on a new shield", marks_on());
        SimEvent e; e.type = Ev::ShieldBlock; e.a = (i16)who; e.b = 5; e.f = 20; e.pos = p.eye_pos() + dir_from_yaw_pitch(p.yaw, 0) * 6.f; e.dir = normalize(e.pos - p.eye_pos()); int most = 0;
        for (int i = 0; i < 20; i++) { p.shield -= SHIELD_HP * .045f; e.c = (u32)(100.f * p.shield / SHIELD_HP); b.event(e); b.step(1); CHECK(sound(b.out, "a hit on the shield"), "hit %d", i); most = std::max(most, b.big()); if (i == 0) CHECK(marks_on() == 1, "%d marks after one bullet", marks_on()); }
        b.step(90); CHECK(marks_on() == 14, "%d marks after twenty bullets", marks_on());
        for (const Sprite& q : b.out.sprites) if (q.tex < atlas.size() && (atlas[q.tex].name == "bullet_metal" || atlas[q.tex].name == "bullet_glass")) { const vec3 l = mul_point(inverse_affine(at), q.pos); if (who) CHECK(std::fabs(l.x) < .32f && l.y > -.62f && l.y < .70f && l.z < -.02f && l.z > -.16f, "a mark beside the board: %.2f %.2f %.2f", l.x, l.y, l.z); }
        SimEvent k; k.type = Ev::ShieldBreak; k.a = (i16)who; k.pos = p.eye_pos() + dir_from_yaw_pitch(p.yaw, 0) * .5f; p.shield = 0; shake = 0; b.event(k); board_drawn = friend_shown.has_shield = false; b.step(1); const int bits = b.big(); CHECK(marks_on() == 0 && bits > 28 && sound(b.out, "it breaks"), "%d marks, %d pictures when it breaks", marks_on(), bits); CHECK((shake > .3f) == (who == 0), "the view of %d shakes by %.2f", who, shake);
        std::printf("a shield (%s): at most %d pictures while it is hit, %d when it breaks\n", who ? "a friend's" : "my own", most, bits); b.step(60 * 5); CHECK(b.big() < 12, "%d pictures are left over", b.big());
    }
    b.s.players[1] = Player{};
}
void pool_has_an_end() {
    Bench b; SimEvent e; e.type = Ev::Explosion; e.c = (u32)Boom::Airstrike; e.f = 7.5f; for (int i = 0; i < 200; i++) { e.pos = {-20.f + (f32)(i % 20) * 2.f, .1f, 14.f + (f32)(i / 20)}; b.event(e); } b.step(12); CHECK(sound(b.out, "200 bombs"), "200 bombs at once"); CHECK(b.out.sprites.size() > 2500 && b.out.sprites.size() < 8192, "%zu pictures", b.out.sprites.size());
    SimEvent h; h.type = Ev::PlayerShot; h.a = 0; h.b = (i16)WeaponId::BulkBuy; h.pos = {-3.4f, 1.5f, 7}; h.dir = {0, 0, 1}; h.f = 20; for (int i = 0; i < 3000; i++) b.event(h); b.step(1); CHECK(b.out.beams.size() <= 160 && sound(b.out, "3000 shots"), "%zu tracers", b.out.beams.size()); sway_still(); b.step(1); CHECK(b.out.draws.size() <= 72, "%zu casings", b.out.draws.size());
    b.step(60 * 30); CHECK(b.big() == 0 && b.out.draws.empty(), "%d pictures and %zu casings are left after half a minute", b.big(), b.out.draws.size()); fx_reset();
}
void time_it_takes() {
    Bench b; for (int run = 0; run < 2; run++) {            // full list twice: the first time the memory is touched for the first time
        for (int k = 0; k < 40; k++) { SimEvent e; e.type = Ev::Explosion; e.c = (u32)Boom::Mortar; e.f = 6.5f; e.pos = {-14.f + (f32)(k % 8) * 3.f, .1f, 9.f + (f32)(k / 8) * 2.f}; b.event(e); }
        std::vector<f64> u, d; size_t most = 0; for (int i = 0; i < 30; i++) { b.step(1); u.push_back(b.update_ms); d.push_back(b.draw_ms); most = std::max(most, b.out.sprites.size()); } std::sort(u.begin(), u.end()); std::sort(d.begin(), d.end()); const f64 all = u[15] + d[15];
        if (run) { std::printf("%zu pictures at once: moving %.3f ms, drawing %.3f ms, slowest %.3f ms\n", most, u[15], d[15], u[29] + d[29]); CHECK(most > 3500, "only %zu pictures", most); CHECK(all < 1.5, "%.2f ms for a full list (.5 is the aim on this PC)", all); } b.step(60 * 9);
    }
    Bench f; std::vector<f64> t; Rng r{3}; int peak = 0; for (int i = 0; i < 600; i++) {                                 // a normal fight: two brothers and eight enemies shoot, ten hits a second leave marks
        for (int g = 0; g < 2; g++) if (i % 6 == g * 3) { SimEvent e; e.type = Ev::PlayerShot; e.a = (i16)g; e.b = (i16)WeaponId::AssemblyRequired; e.pos = f.v.eye + vec3{.2f, -.2f, .5f}; e.dir = normalize(vec3{r.signed1() * .2f, 0, 1}); e.f = 8; f.event(e); SimEvent h; h.type = Ev::Impact; h.a = (i16)g; h.c = (u32)r.irange(0, 9); h.pos = e.pos + e.dir * 8.f; h.dir = {0, 0, -1}; f.event(h); }
        if (i % 10 == 0) { SimEvent e; e.type = Ev::EnemyShot; e.a = 20; e.b = (i16)WeaponId::ImpulseBuy; e.pos = {r.signed1() * 8.f, 1.4f, 18}; e.dir = normalize(f.v.eye - e.pos); e.f = 11; f.event(e); }
        if (i % 200 == 60) { SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {r.signed1() * 5.f, .1f, 15}; f.event(e); }
        f.step(1); t.push_back(f.update_ms + f.draw_ms); peak = std::max(peak, (int)f.out.sprites.size()); }
    std::sort(t.begin(), t.end()); std::printf("a normal fight: up to %d pictures, %.3f ms in the middle, 95 %% below %.3f ms\n", peak, t[300], t[570]); CHECK(t[300] < .6, "%.2f ms", t[300]);
}
void glass() {
    Bench b({2.f, 1.6f, 29.2f}, PI); auto panes = fx::surface_panes(); CHECK(panes.size() > 40, "%zu panes in the store", panes.size()); const fx::Pane* w = nullptr; for (const fx::Pane& p : panes) if (!p.cold && p.box.center().z > 31.5f && p.box.center().z < 33 && std::fabs(p.box.center().x) < 8) w = &p; CHECK(w, "no front window"); if (!w) return;
    SimEvent e; e.type = Ev::Impact; e.a = 0; e.c = (u32)Surface::Glass; e.pos = w->box.center(); e.pos.z = w->box.lo.z; e.dir = {0, 0, -1}; b.event(e); b.step(24); const int first = b.count("glass_bit"); CHECK(first > 40, "a front window gives %d shards", first); CHECK(marks.empty(), "%zu holes hang in the air", marks.size());
    SimEvent g = e; g.type = Ev::GlassBreak; g.a = -1; g.c = (u32)w->solid; b.event(g); b.event(e); b.event(e); b.step(1); CHECK(b.count("glass_bit") <= first, "a pane that is gone breaks again: %d, then %d", first, b.count("glass_bit")); CHECK(marks.empty(), "a mark on a pane that is gone");
    b.step(60 * 5); const int left = b.count("glass_bit") + b.count("star") + b.count("dust"); CHECK(left == 0, "%d shards never stop", left);
    // a blast blows windows in that stand near, and leaves others alone
    fx_reset(); int gone = 0; for (const fx::Pane& p : panes) gone += p.gone; CHECK(gone == 0, "a new match starts with %d broken panes", gone); e = {}; e.type = Ev::Explosion; e.f = 6; e.pos = w->box.center() - vec3{0, 1, 1.5f}; b.event(e); int in = 0, far = 0; for (const fx::Pane& p : panes) if (p.gone) (dist(vmin(vmax(e.pos, p.box.lo), p.box.hi), e.pos) < 3.7f ? in : far)++; CHECK(in > 0 && far == 0, "%d near and %d far panes burst", in, far); fx_reset();
}
void skylights() {                                          // the whole field of glass comes down, and every piece lies on what is below it: floor, shelf, the roof of the service desk
    int found = 0, on_roofs = 0; f64 slowest = 0; for (int k = 0; k < 16; k++) {
        vec3 lo{1e9f, 0, 1e9f}, hi{-1e9f, 0, -1e9f}; for (const Marker& m : store().markers) if (m.kind == "rope_spawn" && (int)std::lround(m.b) == k) { lo = vmin(lo, m.pos); hi = vmax(hi, m.pos); } if (lo.x > hi.x) continue;
        found++; SimEvent e; e.type = Ev::SkylightBreak; e.a = (i16)k; e.pos = {(lo.x + hi.x) * .5f, 8.6f, (lo.z + hi.z) * .5f}; Bench b({e.pos.x, 1.6f, e.pos.z + 9.f}, 0); const f64 t0 = cpu_ms(); b.event(e); slowest = std::max(slowest, cpu_ms() - t0); b.event(e); b.step(30);
        vec3 a{1e9f, 0, 1e9f}, z{-1e9f, 0, -1e9f}; int n = 0; for (const Sprite& q : b.out.sprites) if (atlas[q.tex].name == "glass_bit") { a = vmin(a, q.pos); z = vmax(z, q.pos); n++; } const vec3 field = hi - lo + vec3{2.8f, 0, 2.8f};
        CHECK(sound(b.out, "a skylight") && n > 150 && n < 2600, "skylight %d: %d pieces", k, n); CHECK(z.x - a.x > field.x * .85f && z.z - a.z > field.z * .85f, "skylight %d: glass falls from %.1f x %.1f m of %.1f x %.1f", k, z.x - a.x, z.z - a.z, field.x, field.z);
        CHECK(z.x - a.x < field.x + 3.f && z.z - a.z < field.z + 3.f, "skylight %d: glass flies %.1f x %.1f m wide", k, z.x - a.x, z.z - a.z); int hang = 0; for (int at = 0; at < 6; at++) {          // whatever lies still must lie on something
            b.step(19); std::vector<vec3> was; for (const Sprite& q : b.out.sprites) if (atlas[q.tex].name == "glass_bit") was.push_back(q.pos); b.step(1);
            for (const Sprite& q : b.out.sprites) if (atlas[q.tex].name == "glass_bit" && std::any_of(was.begin(), was.end(), [&](vec3 p) { return dist(p, q.pos) < 1e-3f; })) { const RayHit h = b.s.world.ray(q.pos + vec3{0, .3f, 0}, {0, -1, 0}, 12.f, 0); hang += !h.hit || q.pos.y - h.pos.y > .5f; on_roofs += q.pos.y > 1.2f; } }
        CHECK(hang < 24, "skylight %d: %d pieces hang in the air", k, hang); b.step(60 * 9); CHECK(b.big() == 0, "skylight %d: %d pictures are left", k, b.big()); }
    std::printf("%d skylights, %d pieces lie higher than 1.2 m, breaking one takes at most %.2f ms\n", found, on_roofs, slowest); CHECK(slowest < 4, "%.2f ms in one picture", slowest); CHECK(found >= 5 && on_roofs > 20, "%d skylights, %d pieces on roofs and shelves", found, on_roofs);
}
void things_are_found() {
    Bench b; int paint = 0, window = 0, tire = 0, miss = 0; f32 worst = 0;
    // bullets fly at the side of the parked sedan (9.9, 50.5) from the west, at every height: paint, rubber and glass must be there, and never far behind the box that the rules know
    for (int i = 0; i < 40; i++) for (int k = 0; k < 24; k++) { const vec3 from{4.f, .05f + 1.4f * (f32)k / 23.f, 48.2f + 4.6f * (f32)i / 39.f}, dir{1, 0, 0}; RayHit h = b.s.world.ray(from, dir, 12.f, COL_BLOCKS_BULLETS); if (!h.hit || h.surface != Surface::Metal) continue; fx::Touch t; if (!fx::surface_find(h.pos, dir, t)) { miss++; continue; } worst = std::max(worst, dist(t.pos, h.pos)); paint += t.part == fx::Part::Paint; window += t.part == fx::Part::Window; tire += t.part == fx::Part::Tire; CHECK(finite(t.pos) && std::fabs(length(t.normal) - 1.f) < .01f && dot(t.normal, dir) < .75f, "a hit with a broken direction %.2f %.2f %.2f", t.normal.x, t.normal.y, t.normal.z); }
    std::printf("the parked car: %d x paint, %d x window, %d x rubber, %d x between the parts, at most %.2f m behind the box\n", paint, window, tire, miss, worst); CHECK(paint > 100 && window > 40 && tire > 8, "a car has paint, windows and tires"); CHECK(worst < 1.9f, "%.2f m behind the box: farther than the car is wide", worst);
    int lit = 0, dark = 0; for (const Marker& m : store().markers) if (m.kind == "light_zone" || m.kind == "breaker") { const vec3 p = m.pos + vec3{0, 5, 0}; const vec3 l = fx::surface_lamp(p, 14.f); bool real = false; for (const MapLight& q : store().lights) real |= dist(vec3{q.pos[0], q.pos[1], q.pos[2]}, l) < .01f; (real ? lit : dark)++; } CHECK(lit > 0 && dark == 0, "%d of %d places have no lamp near", dark, lit + dark);
    std::printf("props: %.1f MB\n", (f64)fx::surface_bytes() / 1048576.0); CHECK(fx::surface_bytes() < 24u << 20, "too much memory"); CHECK(fx::surface_exhausts().size() >= 2, "no car runs its engine");
}
// How much of the light from behind comes through the smoke along a line: every picture takes away what its color says, less toward its rim.
f32 see_through(const Bench& b, vec3 from, vec3 to) {        // how much of what stands behind the smoke can be seen; the curves are the opacity of the two pictures from the middle to the edge, measured in art/fx/frames
    constexpr f32 COVER[2][11] = {{.90f, .85f, .77f, .61f, .39f, .20f, .09f, .04f, .01f, 0, 0}, {.86f, .84f, .80f, .74f, .60f, .37f, .16f, .04f, 0, 0, 0}}; f32 k = 1; const vec3 d = normalize(to - from); const f32 len = dist(from, to);
    for (const Sprite& q : b.out.sprites) if (q.size > 1.f) { const f32 t = dot(q.pos - from, d); if (t < 0 || t > len) continue; const f32 r = length(q.pos - from - d * t) / (q.size * .5f) * 10.f; if (r < 10) { const f32* c = COVER[atlas[q.tex].name == "haze"]; k *= 1.f - q.color.w * lerpf(c[(int)r], c[(int)r + 1], r - std::floor(r)); } }
    return k;
}
void standing_smoke() {
    const vec3 can{-3.4f, 1.1f, 13.f}; Bench b; SmokeCloud& c = b.s.smokes[0]; c = {can, 0, 16.f, 4.2f, false}; std::vector<f32> through;
    for (int i = 0; i < 16 * 60; i++) { c.t += DT; if (c.t > c.life) c.radius = 0; b.step(1); if (c.t > 2.5f && c.t < 12.5f && i % 30 == 0) for (int k = 0; k < 54; k++) through.push_back(see_through(b, b.v.eye, {-3.4f + ((f32)(k % 9) - 4.f) * .5f, .3f + .3f * (f32)(k / 9), 19.f})); }
    std::sort(through.begin(), through.end()); f32 mean = 0; for (f32 f : through) mean += f / (f32)through.size(); const f32 worst = through[through.size() * 9 / 10];
    std::printf("standing smoke lets %.1f %% of a person through, %.1f %% at the thinnest tenth\n", mean * 100, worst * 100); CHECK(mean < .05f && worst < .13f, "%.3f and %.3f", mean, worst); c.radius = 0; b.step(2); CHECK(b.big() == 0, "smoke stays after its time: %d", b.big());
    c = {can, 6.f, 16.f, 4.2f, false}; b.look(can + vec3{0, .4f, 0}, 0); b.step(1); for (const Sprite& q : b.out.sprites) if (q.size > 1.f) CHECK(dist(q.pos, b.v.eye) > q.size * .25f || q.color.w < .1f, "a wall of smoke stands in the eye");
    f32 room = 0, step = 1; for (int k = 0; k < 24; k++) { const f32 a = (f32)k * TAU / 24.f; b.look(can + vec3{0, .5f, 0}, a); b.step(1); const vec3 d = rotate(b.v.rot, {0, -.06f, -1}); room += see_through(b, b.v.eye, b.v.eye + d * 6.f) / 24.f; step = std::min(step, see_through(b, b.v.eye, b.v.eye + d * 1.2f)); }
    std::printf("in the middle of it %.0f %% of the room is seen and %.0f %% of the next step\n", room * 100, step * 100); CHECK(room < .18f && step > .8f, "%.2f of the room, %.2f of the next step", room, step); c = {};
}
void smoke_in_a_torch() {                                   // held back in the beam, or it would be a flat white wall; beside the beam and without a lamp nothing changes
    Bench b; SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {-3.4f, .1f, 13.5f}; b.event(e); b.step(40);
    auto bright = [&](f32 power, vec3 dir) { Scene o; Light l; l.type = LightType::Spot; l.flags = LIGHT_SOFT_NEAR; l.pos = b.v.eye; l.dir = dir; l.intensity = power; l.radius = 40; l.cos_inner = .99f; l.cos_outer = .85f; if (power > 0) o.lights.push_back(l); fx_draw(b.v, o); CHECK(sound(o, "smoke in a torch"), "smoke in a torch"); f32 sum = 0; for (const Sprite& q : o.sprites) if (q.size > 1.f) sum += q.color.x * q.color.w; return sum; };
    const f32 none = bright(0, {0, 0, 1}), own = bright(1300, {0, 0, 1}), foe = bright(240, {0, 0, 1}), beside = bright(1300, {0, 0, -1}); CHECK(none > .5f && own < none * .55f && own > none * .25f, "%.2f without, %.2f with a torch", none, own); CHECK(foe < none * .95f && foe > own, "an enemy's weaker lamp: %.2f", foe); CHECK(std::fabs(beside - none) < 1e-3f * none, "a lamp that shines the other way changes it: %.2f, %.2f", beside, none);
}
void marksman() {                                           // his red beam: there while he aims, ends at the man he means and not behind him, gone with the aim
    Bench b; Enemy& e = b.s.enemies[3]; e = {}; e.id = 7; e.type = EnemyType::Marksman; e.state = EState::Aim; e.hp = 100; e.pos = {-3.4f, 0, 11.5f}; e.aim_pitch = -.09f; e.flags = EF_LASER; e.state_t = .4f; b.step(1); CHECK(sound(b.out, "the beam") && b.out.beams.size() >= 4, "%zu pieces of a beam", b.out.beams.size());
    f32 first = -1e9f, last = 1e9f; for (const Beam& q : b.out.beams) { first = std::max({first, q.a.z, q.b.z}); last = std::min({last, q.a.z, q.b.z}); CHECK(q.width < .04f, "a beam %.3f m thick", q.width); } CHECK(first > 11.f && last > 6.3f && last < 7.3f, "it goes from z %.2f to %.2f, he stands at 11.5 and the player at 6.5", first, last);
    e.state_t = 1.2f; b.step(1); f32 light = 0; for (const Sprite& q : b.out.sprites) if (q.tex < atlas.size() && atlas[q.tex].name == "star") light = std::max(light, q.color.x); CHECK(light > 6.f, "the light in his scope does not grow before the shot: %.1f", light);
    e.flags = 0; b.step(1); CHECK(b.out.beams.empty(), "the beam stays"); e.flags = EF_LASER; e.state = EState::Dead; b.step(1); CHECK(b.out.beams.empty(), "a dead man aims"); e = {};
}
void any_frame_rate() {                                     // the same second looks the same at 30 and at 240 pictures per second
    constexpr int TIMES = 16;      // how long a puff lives is chance: one explosion says little, sixteen say it well
    int n[2] = {}, shells[2] = {}; const f32 rate[2] = {1.f / 30, 1.f / 240}; for (int k = 0; k < 2; k++) for (int again = 0; again < TIMES; again++) { Bench b; SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {-3.4f, .1f, 13.5f}; b.event(e); SimEvent s; s.type = Ev::PlayerShot; s.a = 0; s.b = (i16)WeaponId::AssemblyRequired; s.pos = b.v.eye; s.dir = {0, 0, 1}; s.f = 9; b.event(s); b.step((int)std::lround(1.f / rate[k]), rate[k]); n[k] += b.big(); for (const DrawItem& d : b.out.draws) shells[k] += d.xform.m[3][1] < .4f; } n[0] /= TIMES; n[1] /= TIMES; std::printf("one second after an explosion: %d puffs at 30, %d at 240 pictures per second\n", n[0], n[1]);
    CHECK(std::abs(n[0] - n[1]) < std::max(8, n[0] / 8), "%d pictures at 30, %d at 240 per second", n[0], n[1]); CHECK(shells[0] == shells[1], "a casing falls differently");
    Bench b; b.step(4, 0.f); b.step(1, 5.f); b.step(2, std::numeric_limits<f32>::min()); CHECK(sound(b.out, "strange steps"), "a frame that takes no time or five seconds");
}
void rain() {
    Bench b({4, 1.5f, 44}, PI); b.s.rain = .8f; b.step(120); const int near = b.count("splash"); CHECK(near > 25 && near < 400, "%d splashes", near); for (const Sprite& q : b.out.sprites) if (q.tex < atlas.size() && atlas[q.tex].name == "splash") CHECK(q.pos.y > -.3f, "a splash under the ground"); b.s.rain = 0; b.step(30); CHECK(b.count("splash") == 0, "it still rains");
    Bench in; in.s.rain = .8f; in.step(120); CHECK(in.count("splash") == 0, "it rains inside the store: %d", in.count("splash"));
}
// Two shells of a tank burst two and three meters before the eyes: the big clouds may cover the picture only so many times (that is what they cost), the wall of dust is still there, and nothing jumps in or out while it thins.
void two_shells() {
    Bench b({-6.4f, 1.6f, 13.5f}, -PI * .5f); auto look = [&](f32& cover, f32& hidden) { cover = 0; f32 clear = 1; const vec3 fwd = rotate(b.v.rot, {0, 0, -1}), r = rotate(b.v.rot, {1, 0, 0}), u = rotate(b.v.rot, {0, 1, 0}); const f32 tall = 1.f / std::tan(b.v.fov_y * .5f);
        for (const Sprite& q : b.out.sprites) if (q.size > .45f && (q.flags & (SPRITE_LIT | SPRITE_FLAT | SPRITE_ADDITIVE)) == SPRITE_LIT) { const vec3 to = q.pos - b.v.eye; const f32 k = tall / std::max(.35f, dot(to, fwd)), z = q.size * .5f * k * std::sqrt(std::max(1.f, q.stretch)), x = dot(to, r) * k, y = dot(to, u) * k; cover += std::max(0.f, std::min(x + z, 1.78f) - std::max(x - z, -1.78f)) * std::max(0.f, std::min(y + z, 1.f) - std::max(y - z, -1.f)) / 7.12f; const f32 mid = std::clamp(1.4f - 1.4f * std::max(std::fabs(x), std::fabs(y)) / z, 0.f, 1.f); clear *= 1.f - .6f * mid * std::min(1.f, q.color.w); }
        hidden = 1.f - clear; };
    for (const vec3 at : {vec3{-3.4f, .3f, 13.5f}, vec3{-4.4f, .3f, 14.f}}) { SimEvent e; e.type = Ev::Explosion; e.c = (u32)Boom::TankShell; e.f = 6; e.pos = at; b.event(e); }
    f32 most = 0, thick = 0, jump = 0, was = -1; for (int i = 0; i < 200; i++) { b.step(1); f32 c, h; look(c, h); if (i > 8) most = std::max(most, c); if (i > 10 && i < 40) thick = std::max(thick, h); if (i > 30 && was >= 0) jump = std::max(jump, std::fabs(h - was)); was = h; }
    std::printf("two tank shells before the eyes: the clouds cover the picture %.1f times at most, hide up to %.0f %% of its middle, largest change from one picture to the next %.1f %%\n", most, thick * 100, jump * 100); CHECK(most < 10.5f && thick > .85f && jump < .12f, "%.1f times, %.2f, %.3f", most, thick, jump); b.step(60 * 6);
}
// The gratings of the walkways: a bullet that meets a bar gives sparks there and nowhere else (soundscape.cpp asks the same question, so it is heard, too), dust comes down under somebody who runs but not
// under somebody who walks, blood ends up on the floor below, casings slip through now and then, and a blast shakes the dust of years out of them.
void open_floors() {
    const vec3 eye{2.2f, 1.6f, 19.f}; constexpr f32 WAY = 3.2f; int bars = 0, lit = 0, false_ones = 0;
    { Bench b(eye, .9f); sim_add_player(b.s, "friend", 1);
      for (int i = 0; i < 120; i++) {
        SimEvent e; e.type = i % 3 ? Ev::PlayerShot : Ev::EnemyShot; e.a = 1; e.b = (i16)(i % 5 ? WeaponId::PriceCheck : WeaponId::Doorbuster); e.pos = {.012f * (f32)(i % 50) - .3f, 1.5f, 21.f}; const vec3 to{.011f * (f32)(i % 37) - .2f, 4.6f, 15.f + .031f * (f32)(i % 60)}; e.dir = normalize(to - e.pos); e.f = 9;
        Barred at; const bool hit = grate_struck(b.s, e, at); fx_reset(); b.event(e); b.step(1); const vec3 cross = e.pos + e.dir * ((WAY - .06f - e.pos.y) / e.dir.y); int near = 0; for (const Sprite& q : b.out.sprites) near += q.tex < atlas.size() && atlas[q.tex].name == "spark" && dist(q.pos, cross) < .7f;
        if (hit) { bars++; lit += near >= 3; CHECK(dist(at.pos, cross) < .35f, "the bar is %.2f m beside the way of the bullet", dist(at.pos, cross)); } else false_ones += near > 0; CHECK(sound(b.out, "a bullet through a grating"), "shot %d", i);
      }
      std::printf("120 shots through a walkway: %d meet a bar\n", bars); CHECK(bars > 18 && bars < 80 && lit == bars && !false_ones, "%d meet a bar, %d of them give sparks, %d sparks without a bar", bars, lit, false_ones); }
    auto walk = [&](EnemyType t, f32 speed, f32 y) { Bench b(eye, .9f); Enemy& e = b.s.enemies[3]; e = {}; e.id = 7; e.type = t; e.state = EState::Move; e.hp = 100; e.pos = {0, y, 22}; int most = 0; f32 low = 9, high = 0; for (int i = 0; i < 84; i++) { e.pos.z -= speed * DT; b.step(1); most = std::max(most, b.count("trickle")); for (const Sprite& q : b.out.sprites) if (q.tex < atlas.size() && atlas[q.tex].name == "trickle") { low = std::min(low, q.pos.y); high = std::max(high, q.pos.y); } } CHECK(sound(b.out, "somebody walks up there"), "walking"); if (most) CHECK(high < WAY && low > .2f, "dust between %.2f and %.2f m", low, high); e = {}; b.step(150); CHECK(b.big() == 0, "%d pictures hang in the air", b.big()); return most; };
    const int runs = walk(EnemyType::Assault, 4.2f, WAY), walks = walk(EnemyType::Assault, 1.5f, WAY), ground = walk(EnemyType::Assault, 4.2f, 0), heavy = walk(EnemyType::Heavy, 1.4f, WAY), jug = walk(EnemyType::Juggernaut, 1.5f, WAY), dog = walk(EnemyType::Dog, 6.f, WAY);
    std::printf("threads of dust under a walkway: a soldier runs %d, walks %d, runs below %d, Heavy %d, Juggernaut %d, dog %d\n", runs, walks, ground, heavy, jug, dog); CHECK(runs > 5 && runs < 60 && walks == 0 && ground == 0 && heavy > 3 && jug > heavy && dog > 2, "%d %d %d %d %d %d", runs, walks, ground, heavy, jug, dog);
    { Bench above({2.f, 4.8f, 17}, 0); Enemy& e = above.s.enemies[3]; e = {}; e.id = 7; e.type = EnemyType::Assault; e.state = EState::Move; e.hp = 100; e.pos = {0, WAY, 22}; int n = 0; for (int i = 0; i < 60; i++) { e.pos.z -= 4 * DT; above.step(1); n += above.count("trickle"); } CHECK(n == 0, "%d threads although I look down on them", n); }
    { Bench b(eye, .9f); Enemy& e = b.s.enemies[3]; e = {}; e.id = 7; e.type = EnemyType::Assault; e.hp = 60; e.pos = {0, WAY, 17}; for (int k = 0; k < 4; k++) { b.event({Ev::BloodHit, 7, HIT_BODY, 0, {.1f * (f32)k, 4.4f, 17}, normalize(vec3{0, .3f, -1}), 60}); b.step(2); } b.step(100);
      auto low = [&] { int n = 0; for (const Decal& d : marks) { n += d.pos.y < .3f; CHECK(d.pos.y > .3f || dist_xz(d.pos, {0, 0, 17}) < 3.2f, "a drop %.1f m away", dist_xz(d.pos, {0, 0, 17})); } return n; }; const int hit = low(); CHECK(hit >= 8 && sound_marks(), "%d drops on the floor below", hit);
      e.state = EState::Dying; b.event({Ev::Kill, 0, 7, (u32)EnemyType::Assault | (u32)HIT_BODY << 8 | (u32)WeaponId::PriceCheck << 16, e.pos, {0, 0, -1}, 0}); b.step(60 * 4); const int four = low(); b.step(60 * 8); const int all = low(); std::printf("blood through a grating: %d spots after four hits, %d more in the four seconds after his death, %d in all\n", hit, four - hit, all); CHECK(four > hit + 5 && all >= four && all < 90, "%d, %d, %d", hit, four, all); b.step(60 * 6); CHECK(low() == all && b.big() == 0, "it never stops dripping: %d, %d, %d pictures", all, low(), b.big()); }
    { const vec3 was = gun_at, way = gun_way; gun_at = {-.62f, 4.6f, 17}; gun_way = {0, 0, -1}; Bench b({-.6f, 4.8f, 17.6f}, 0); Player& p = b.s.players[0]; p.body.pos = {-.6f, WAY, 17.6f}; p.weapons[0] = {WeaponId::ExpressLane, 1, 0, 30, 50}; p.cur = 0; int up = 0, down = 0; for (int i = 0; i < 48; i++) { b.event({Ev::PlayerShot, 0, (i16)WeaponId::ExpressLane, 0, {-.6f, 4.7f, 17}, {0, 0, -1}, 20}); b.step(6); } b.step(150); for (const DrawItem& d : b.out.draws) (d.xform.pos().y > 2.f ? up : down)++; std::printf("48 casings on a walkway: %d lie up there, %d fell through or over the edge\n", up, down); CHECK(up > 8 && down > 4, "%d above, %d below", up, down); gun_at = was; gun_way = way; }
    { Bench b(eye, .9f); const f64 t0 = cpu_ms(); b.event({Ev::Explosion, 0, 0, (u32)Boom::Frag, {0, WAY + .05f, 17}, {}, BLASTS[(int)Boom::Frag].radius}); const f64 ms = cpu_ms() - t0; const int move = sway_now().moving; b.step(36); int threads = 0; for (const Sprite& q : b.out.sprites) threads += q.tex < atlas.size() && atlas[q.tex].name == "trickle" && q.pos.y < WAY; std::printf("a hand grenade on a walkway: %d threads of dust below it, %d lamps and rods move, %.2f ms\n", threads, move, ms); CHECK(threads > 8 && move > 0 && ms < 2 && sound(b.out, "a grenade on a walkway"), "%d threads, %d move, %.2f ms", threads, move, ms); b.step(60 * 9); CHECK(b.big() == 0 && sway_now().moving == 0, "%d pictures, %d things still move", b.big(), sway_now().moving); }
}
void next_match() {                                         // a new match starts its clock at zero, and its first events come before the first step: they must not count as repeats for as long as the last match took
    Bench b; b.s.time = 900; b.step(1); SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {-3.4f, .1f, 13.5f}; fx_reset(); b.s.time = 0; b.event(e); b.step(60 * 6); b.event(e); b.step(2); CHECK(b.big() > 20, "the second explosion of a new match shows %d pictures", b.big()); fx_reset();
}
void other_map() { Bench b; b.s = Sim{}; sim_init(b.s, arena(), 1, true); sim_add_player(b.s, "eyes", 0); sim_start(b.s); fx_reset(); b.look({0, 1.6f, 0}, 0); b.step(30); SimEvent e; e.type = Ev::Explosion; e.f = 6; e.pos = {0, .1f, -5}; b.event(e); b.step(30); CHECK(sound(b.out, "arena"), "the test arena"); fx_reset(); Bench again; again.step(5); CHECK(fx::surface_panes().size() > 40, "back in the store the windows are missing"); }
}
int main(int argc, char** argv) {
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(0); log_set_level(LogLevel::Error); atlas_read(); CHECK(atlas.size() >= 38, "%zu pictures in the atlas", atlas.size()); if (atlas.empty()) return 1;
    const auto t0 = std::chrono::steady_clock::now(); fx::surface_load(store()); std::printf("map and props read in %.0f ms\n", std::chrono::duration<f64, std::milli>(std::chrono::steady_clock::now() - t0).count()); struct { const char* name; void (*run)(); } all[] = {{"events", every_event}, {"explosions", explosions}, {"claymore", claymore_goes_forward}, {"helicopter", helicopter_rounds}, {"building", building_answers}, {"sentry gun and dog", sentry_and_dog}, {"guns", every_gun}, {"hits", hits_differ}, {"knife", knife}, {"shields", shields}, {"pool", pool_has_an_end}, {"glass", glass}, {"skylights", skylights}, {"gratings", open_floors}, {"two shells", two_shells}, {"things", things_are_found}, {"smoke", standing_smoke}, {"torch", smoke_in_a_torch}, {"marksman", marksman}, {"frame rate", any_frame_rate}, {"rain", rain}, {"next match", next_match}, {"maps", other_map}, {"time", time_it_takes}};
    for (auto& a : all) { if (argc > 1 && std::none_of(argv + 1, argv + argc, [&](const char* w) { return std::string_view(a.name) == w; })) continue; const int before = g_fail; a.run(); if (g_fail != before) std::printf("  ^ %s\n", a.name); } jobs_shutdown(); if (g_fail) std::printf("%d of %d checks failed\n", g_fail, g_checks); else std::printf("all good, %d checks\n", g_checks); return g_fail != 0;
}
