// The heat view of the holographic sight: its charge, and who glows in it. No window and no graphics card.
#include "client/client.h"
#include "client/heat_sight.h"
#include <cstdio>
using namespace bf;
static int failed = 0, checks = 0;
#define CHECK(x, ...) do { checks++; if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static void charge() {
    for (const int fps : {30, 60, 144, 300}) {
        const f32 dt = 1.f / (f32)fps; HeatSight h; auto run = [&](bool aims, f32 s) { for (int i = 0; i < (int)std::lround(s * (f32)fps); i++) h.step(aims, dt); }; auto until = [&](bool aims, auto done) { f32 t = 0; while (!done() && t < 60) { h.step(aims, dt); t += dt; } return t; };
        run(false, 2); CHECK(h.left == 1 && h.shown == 0 && !h.on && !h.started && !h.full, "at rest it is full and dark"); run(true, .3f); CHECK(h.on && h.shown == 1 && h.started == 1, "aiming brings it up"); const f32 t = until(true, [&] { return !h.on; }); CHECK(std::fabs(t + .3f - HEAT_LOOK_S) < .1f && h.tired && h.ended == 1, "%d fps: lasts %.2f s", fps, t + .3f);
        run(true, HEAT_AGAIN * HEAT_FILL_S - .3f); CHECK(!h.on && h.started == 1 && h.shown == 0, "run empty it stays dark although he still aims: %.2f", h.left); const f32 again = until(true, [&] { return h.on; }); CHECK(again < .8f && h.full == 1 && h.started == 2, "comes back by itself %.2f s later", again);
        run(false, 60); CHECK(h.left == 1 && h.shown == 0, "full again"); for (int k = 0; k < 3; k++) { run(true, 1); run(false, 1); } CHECK(h.left > .75f && h.started == 5 && h.ended == 1, "short looks hardly cost anything: %.2f, %u", h.left, h.started);
        const f32 before = h.left; run(true, 2); CHECK(std::fabs(before - h.left - 2 / HEAT_LOOK_S) < .02f, "two seconds cost %.3f", before - h.left);
    }
    std::printf("  a full charge shows heat for %.0f s and comes back in %.0f s; run empty it is ready again after %.0f s\n", HEAT_LOOK_S, HEAT_FILL_S, HEAT_AGAIN * HEAT_FILL_S);
}
static void who_glows() {
    auto s = std::make_unique<Sim>(); View v; v.me = 0; v.eye = {0, 1.6f, 0}; for (int i = 0; i < 2; i++) s->players[i].active = true; Scene out; std::vector<const char*> what; std::vector<int> want;      // want: 0 dark, 1 an enemy, 2 a friend
    auto thing = [&](u32 key, int bones, int w, const char* name) { DrawItem d; d.key = key; d.bones = bones; out.draws.push_back(d); what.push_back(name); want.push_back(w); };
    auto foe = [&](int i, EnemyType t, EState st, f32 far, int team = 0) { Enemy& e = s->enemies[i]; e.id = (u16)(i + 1); e.type = t; e.state = st; e.hp = e.hp_max = 100; e.pos = {0, 0, -far}; e.team = (u8)team; };
    foe(0, EnemyType::Assault, EState::Move, 10); foe(1, EnemyType::Heavy, EState::Move, 90); foe(2, EnemyType::Assault, EState::Dead, 5); foe(3, EnemyType::RoboDog, EState::Move, 10); foe(4, EnemyType::Drone, EState::Move, 12); foe(5, EnemyType::RoboDog, EState::Move, 6, 1); foe(6, EnemyType::Sentry, EState::Move, 9); foe(7, EnemyType::Dog, EState::Move, 9); foe(8, EnemyType::Dog, EState::Dying, 9);
    thing(scene_key(KeyKind::Enemy, 0, 0), 3, 1, "a soldier"); thing(scene_key(KeyKind::Enemy, 0, 5), -1, 0, "the gun in his hands"); thing(scene_key(KeyKind::Enemy, 1, 0), 9, 1, "a machine gunner 90 m away"); thing(scene_key(KeyKind::Enemy, 2, 0), 12, 0, "somebody dead"); thing(scene_key(KeyKind::Enemy, 3, 0), 15, 1, "a robot dog"); thing(scene_key(KeyKind::Enemy, 4, 0), -1, 1, "a drone");
    thing(scene_key(KeyKind::Enemy, 5, 0), 18, 2, "his own robot dog"); thing(scene_key(KeyKind::Enemy, 6, 0), -1, 1, "a sentry gun"); thing(scene_key(KeyKind::Enemy, 7, 0), 20, 1, "a dog"); thing(scene_key(KeyKind::Enemy, 8, 0), 22, 0, "a dying dog"); thing(scene_key(KeyKind::Enemy, 0x4001, 0), -1, 1, "a helicopter"); thing(scene_key(KeyKind::Player, 1, 0), 25, 2, "his friend"); thing(scene_key(KeyKind::Player, 0, 0), 28, 0, "himself"); thing(scene_key(KeyKind::Pickup, 1, 0), -1, 0, "a gun on the floor"); thing(0, -1, 0, "a shelf");
    heat_mark(*s, v, out); for (size_t i = 0; i < want.size(); i++) { const int h = out.draws[i].heat; CHECK(want[i] == 0 ? h == 0 : want[i] == 1 ? h > 40 && h < 128 : h > 168, "%s: %d", what[i], h); } CHECK(out.draws[0].heat > out.draws[2].heat && out.draws[0].heat > out.draws[4].heat, "near and warm is brighter than far or a machine: %d, %d, %d", out.draws[0].heat, out.draws[2].heat, out.draws[4].heat);
}
int main() { charge(); who_glows(); std::printf("heat view %s (%d checks)\n", failed ? "FAILED" : "ok", checks); return failed ? 1 : 0; }
