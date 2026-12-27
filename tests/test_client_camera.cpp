// What the player's eye does: it glides over steps, follows the mouse at once, and moves the same at every frame rate. No graphics card needed.
#include "client/client.h"
#include "game/map.h"
#include <cstdio>
using namespace bf;
namespace bf { const GfxSettings& gfx_settings() { static GfxSettings g; return g; } vec3 viewmodel_bend(const Player&, f32) { return {}; } vec4 viewmodel_climb(const Sim&, const Player&, f32, f32) { return {}; } }      // the renderer and the hands are not started here
static int failed = 0;
#define CHECK(x, ...) do { if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
constexpr f32 DT = 1.f / 60.f;

static MapData hall() {                                     // the built-in arena with a podium in its south corridor: three steps up
    MapData m; map_make_test(m); auto step = [&](f32 x0, f32 x1, f32 top) { m.world.statics.push_back({{(x0 + x1) * .5f, top * .5f, 19}, {(x1 - x0) * .5f, top * .5f, 1.4f}, 0, Surface::Concrete, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE, 0}); };
    step(-4, 4, .15f); step(-3, 4, .30f); step(-2, 4, .60f); m.world.build(); return m;
}
struct Walk { f32 up = 0, down = 0, height = 0; };          // largest change of the eye's height within 1/60 s, upward and downward; and the way it climbed in all
static Walk walk(const MapData& m, f32 yaw, f32 x, f32 floor, int fps) {
    static Sim s; s = Sim{}; sim_init(s, m, 1, true); sim_add_player(s, "walker", 0); sim_start(s); Player& p = s.players[0]; for (int i = 0; i < 20; i++) player_tick(s, 0, {}, DT);
    p.body.pos = {x, floor + .02f, 19}; p.body.vel = {}; p.body.smooth_y = 0; p.yaw = yaw; p.spawn_seq++; View v; v.me = 0; camera_reset(); Walk w; f64 rules = 0; f32 from = 0, old = 0; std::vector<f32> path;
    for (int f = 0; f < fps * 29 / 10; f++) {            // one second standing, then walking until the top is reached
        rules += 1.0 / fps; while (rules >= DT) { rules -= DT; PlayerCmd c; c.yaw = yaw; c.move_y = f > fps ? 1.f : 0.f; player_tick(s, 0, c, DT); s.tick++; s.events.clear(); }
        v.alpha = (f32)(rules / DT); camera_update(s, v, 1.f / (f32)fps); path.push_back(v.eye.y); if (f == fps - 1) from = v.eye.y;
    }
    int n = std::max(1, (int)std::lround(fps * DT)); for (size_t i = (size_t)fps; i < path.size(); i++) { old = path[i - (size_t)n]; w.up = std::max(w.up, path[i] - old); w.down = std::max(w.down, old - path[i]); }
    w.height = path.back() - from; return w;
}
int main() {
    MapData m = hall();
    for (int fps : {30, 60, 144, 300}) {
        Walk a = walk(m, -PI * .5f, -6.f, 0, fps);          // up the three steps of 15, 15 and 30 cm
        std::printf("%3d fps: up %.0f mm, down %.0f mm at most in 1/60 s, climbed %.0f mm\n", fps, a.up * 1000, a.down * 1000, a.height * 1000);
        f32 most = fps == 30 ? .13f : .075f; CHECK(a.up < most, "the eye jumps up %.0f mm", a.up * 1000); CHECK(a.down < (fps == 30 ? .04f : .02f), "the eye drops %.0f mm while climbing", a.down * 1000); CHECK(std::fabs(a.height - .60f) < .03f, "climbed %.0f mm", a.height * 1000);
    }
    {   // the mouse turns the view in the same frame, whatever the rules are doing
        static Sim s; s = Sim{}; sim_init(s, m, 1, true); sim_add_player(s, "looker", 0); sim_start(s); player_tick(s, 0, {}, DT); View v; v.me = 0; camera_reset(); camera_update(s, v, .004f);
        for (int i = 1; i < 40; i++) { f32 yaw = .05f * i, pitch = .4f * std::sin(i * .3f); camera_aim(yaw, pitch); camera_update(s, v, .004f); f32 off = std::acos(clampf(dot(rotate(v.rot, {0, 0, -1}), dir_from_yaw_pitch(yaw, pitch)), -1, 1)); CHECK(off < .2f * DEG, "the view is %.2f degrees behind the mouse", off / DEG); }
    }
    std::printf(failed ? "%d checks failed\n" : "all good\n", failed); return failed != 0;
}
