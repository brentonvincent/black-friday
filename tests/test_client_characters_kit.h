// What the character tests share: a stage with people who do what a small script says, without the rules, the network or a window.
#pragma once
#include "client/characters_internal.h"
#include "client/names.h"
#include "game/map.h"
#include <chrono>
#include <cstdlib>
#include <ctime>
#include <functional>
using namespace bf; using namespace bf::people;
inline int g_fail = 0, g_checks = 0;
#define CHECK(x, ...) do { g_checks++; if (!(x)) { static int told = 0; g_fail++; if (told++ < 3) { std::printf("FAIL %s:%d %s  ", __FILE_NAME__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)

// Time this thread has really worked: other programs on the machine do not count.
inline f64 work_ms() {
#if defined(__linux__)
    timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec * 1e3 + (f64)t.tv_nsec * 1e-6;
#else
    return std::chrono::duration<f64, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();
#endif
}
struct Stage {
    MapData map; Sim s; View v; bf::Scene out; f64 time = 0; f32 acc = 0; u16 ids = 1; std::function<void(Stage&)> script; f32 t = 0; f64 ms = 0; bool follow = true;      // t: seconds since the start, in ticks. ms: what the last characters_draw cost. follow: the camera stays close to the first one there (whoever is far away or behind it gets fewer poses)
    void open(const char* name = "test") { if (!(std::string(name) == "test" ? map_make_test(map) : map_load(name, map))) { std::puts("no map"); std::exit(1); } map.name = name; begin(); }
    void begin() { sim_init(s, map, 1, true); s.wave.phase = Phase::Prep; s.wave.timer = 99; characters_reset(); time = 100; acc = 0; t = 0; ids = 1; script = nullptr; follow = true; out = bf::Scene{}; v = View{}; v.third_person = true; v.me = 0; }
    Enemy& foe(int slot, EnemyType type, vec3 at, f32 yaw, int look = 0, WeaponId gun = WeaponId::COUNT) {
        Enemy& e = s.enemies[slot]; e = Enemy{}; e.id = ids++; e.type = type; e.look = (u8)look; e.state = EState::Idle; e.pos = at; e.yaw = e.aim_yaw = yaw; e.hp = e.hp_max = edef(type).hp; e.gun = gun == WeaponId::COUNT ? edef(type).gun : gun; e.flags = type == EnemyType::Riot ? EF_SHIELD_UP : 0; return e;
    }
    Player& mate(int slot, vec3 at, f32 yaw, WeaponId gun = WeaponId::Doorbuster) { Player& p = s.players[slot]; p = Player{}; p.active = p.connected = true; p.skin = (u8)slot; p.body.pos = at; p.body.grounded = true; p.yaw = yaw; p.weapons[0].id = gun; p.weapons[0].mag = 20; p.eye = 1.66f; return p; }
    static void go(Enemy& e, vec3 vel) { e.vel = vel; e.pos += vel * TICK; e.state = EState::Move; e.state_t += TICK; }
    static void go(Player& p, vec3 vel) { p.body.vel = vel; p.body.pos += vel * TICK; const f32 v = std::sqrt(vel.x * vel.x + vel.z * vel.z); if (v > .3f && p.body.grounded) p.step_phase = std::fmod(p.step_phase + v * TICK / (.62f + .19f * v), 2.f); }      // the step cycle as in game/player.cpp
    void tick() { s.tick++; s.time += TICK; t += TICK; if (script) script(*this); }
    void near_him() { for (const Enemy& e : s.enemies) if (e.active()) { v.eye = e.pos + vec3{0, 1.6f, 3.5f}; v.rot = {}; return; } for (int i = 1; i < SIM_PLAYERS; i++) if (s.players[i].active) { v.eye = s.players[i].body.pos + vec3{0, 1.6f, 3.5f}; v.rot = {}; return; } }
    // One picture `dt` later: as many ticks as fit in, then everybody is posed.
    void frame(f32 dt) { time += dt; acc += dt; while (acc >= TICK - 1e-6f) { acc -= TICK; tick(); } v.alpha = sat(acc / TICK); if (follow) near_him(); out.begin(time, dt); const f64 began = work_ms(); characters_draw(s, v, out); ms = work_ms() - began; }
};
// The eight staircases of the store (art/map/upper.py, STAIRS): the edge at the top and the way down. A step is .29 m deep and .19 m high.
struct Stairway { const char* name; f32 x, z, dx, dz, top; }; inline constexpr Stairway FLIGHTS[8] = {{"toys", -18.3f, -11.95f, 1, 0, 3.2f}, {"middle, west", -17.5f, 11.4f, 0, 1, 3.2f}, {"clothes", 18.7f, -11.95f, -1, 0, 3.2f}, {"middle, east", 17.9f, 11.4f, 0, 1, 3.2f}, {"office", 10, 31.2f, 1, 0, 3.2f}, {"loft", 31.1f, 26.4f, 0, -1, 3.2f}, {"dock, west", -19.25f, -34.1f, 0, -1, 2.9f}, {"dock, east", 21.25f, -34.1f, 0, -1, 2.9f}};
// Somebody goes up or down one of them the way the rules let him: a body with a width that is lifted from step to step.
struct OnStairs {
    vec3 down, top, low, from, way; f32 all = 0; CharBody body;
    void start(const Stairway& f, bool up, f32 radius, f32 height, f32 before = 1.2f) { down = {f.dx, 0, f.dz}; top = {f.x, f.top, f.z}; low = top + down * (f.top / .19f * .29f) - vec3{0, f.top, 0}; from = up ? low + down * before : top - down * .8f; way = up ? -down : down; all = dist_xz(low, top) + (up ? before + .8f : .8f + before); body = {}; body.pos = from; body.grounded = true; body.radius = radius; body.height = height; }
    f32 gone() const { const vec3 d = body.pos - from; return d.x * way.x + d.z * way.z; }
    void go(const CollisionWorld& w, f32 speed) { body.vel = {way.x * speed, body.grounded ? 0 : body.vel.y - 18 * TICK, way.z * speed}; char_move(body, w, TICK); }
};
inline void start_data() { const char* d = std::getenv("BF_DATA"); if (!vfs_init(d ? d : BF_DEV_DATA_DIR, std::getenv("BF_PAK"))) { std::puts("no data folder"); std::exit(1); } log_set_level(LogLevel::Warn); }
