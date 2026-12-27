// One-way ways down (marker `drop`): enemies jump from the gallery at the marked place, nobody finds a way up there, and nobody jumps anywhere else.
//   test_game_nav_drop
#include "test_game_sim_kit.h"
#include "test_game_house.h"
#include "game/ai.h"
struct Jump : House {          // the house with a gap of two meters in the handrail of the west gallery
    explicit Jump(bool marked, bool deadly = false, f32 yaw = yaw_from_dir({1, 0, 0})) {
        m.name = "jump"; m.card.number = 9; m.card.floors = {0, UP, UP2}; if (deadly) m.card.lost_y = -14;
        std::erase_if(m.world.statics, [](const Obb& o) { return std::fabs(o.center.x + 8) < .01f && o.half.z > 5 && o.center.y > UP && o.half.y < .6f && o.center.z > -5 && o.center.z < 5; }); rail(-8, -8, UP, -13.4f, 2); rail(-8, -8, UP, 4, 9);
        if (marked) { mark("drop", -8, UP, 3); m.markers.back().yaw = yaw; } m.world.build(); g = NavGrid{}; g.build(m);
    }
};
static f32 length_of(vec3 a, const std::vector<vec3>& p) { f32 l = 0; for (const vec3 q : p) { l += dist_xz(a, q); a = q; } return l; }
int main() {
    const vec3 high{-9.5f, UP, 3}, low{-5, 0, 3}; std::vector<vec3> p;
    for (const bool marked : {false, true}) for (const f32 r : {.34f, .52f}) {
        const Jump h(marked); CHECK(h.g.path(high, low, r, p) && std::fabs(p.back().y) < .05f, "no way down"); const f32 down = length_of(high, p); CHECK(h.g.path(low, high, r, p) && std::fabs(p.back().y - UP) < .05f, "no way up"); const f32 up = length_of(low, p);
        std::printf("%s, radius %.2f: %.1f m down, %.1f m up\n", marked ? "marked" : "not marked", r, down, up); CHECK(marked ? down < 6 : down > 14, "%.1f m down", down); CHECK(up > 14, "%.1f m up: nobody can jump up there", up);
        NavGrid::Flow f; h.g.flow(low, f, r > .4f ? .52f : .4f); const vec3 to = h.g.flow_dir(f, high); CHECK(!marked || to.x > .7f, "the field does not lead over the edge: %.2f %.2f", to.x, to.z); const u16 below = f.dist[(size_t)h.g.cell_at(high)];
        h.g.flow(high, f, r > .4f ? .52f : .4f); const u16 above = f.dist[(size_t)h.g.cell_at(low)]; CHECK(above > 300 && (!marked || below < 250), "the field: %d from above, %d from below", (int)below, (int)above);
        CHECK(!h.g.straight(high, low, r) && !h.g.straight(low, high, r), "a straight line leads over the edge");
    }
    { const Jump h(true, false, yaw_from_dir({-1, 0, 0})); CHECK(h.g.path(high, low, .34f, p) && length_of(high, p) > 14, "a marker that looks the wrong way opens a way"); }
    // On a map where one can fall to his death everybody keeps away from an edge, but not from this one.
    { const Jump a(false, true), b(true, true); const vec3 at{-8.5f, UP, 3}; std::printf("the edge is %.2f away without the marker, %.2f with it\n", a.g.edge(at), b.g.edge(at)); CHECK(a.g.edge(at) < .6f && b.g.edge(at) > .9f, "%.2f %.2f", a.g.edge(at), b.g.edge(at)); }
    // The real ones: from the gallery to somebody who stands below, over the edge. And up to somebody on the gallery by the stairs.
    using E = EnemyType; for (const bool deadly : {false, true}) for (const E k : {E::Looter, E::Assault, E::Riot, E::Dog, E::Heavy}) {
        const Jump h(true, deadly); int jumped = 0, came = 0, up = 0; f32 worst = 0; for (int seed = 1; seed <= 4; seed++) for (const bool down : {true, false}) {
            Match m((u64)seed, 1, h.m); m.strict = false; Sim& s = m.s; empty_fight(s); for (Enemy& e : s.enemies) e = Enemy{}; s.wave.number = 8; m.put(0, down ? vec3{2, 0, 3} : vec3{-13, UP, 4}, 0); Enemy* e = m.foe(k, s.nav->nearest(down ? vec3{-12.f, UP, 1.f + (f32)seed} : vec3{-1.f + (f32)seed, 0, 4}, edef(k).radius)); if (!e) { CHECK(false, "no room"); continue; }
            const int id = e->id; vec3 was = e->pos; bool over = false; f32 t = 0; for (; t < 25; t += TICK) { s.players[0].health = PLAYER_HP; s.players[0].spawn_protect = 0; m.tick(); const Enemy* q = enemy_by_id(s, id); if (!q || !q->alive()) break; over |= was.x < -7.7f && q->pos.x >= -7.7f && q->pos.y > .6f && std::fabs(q->pos.z - 3) < 1.6f; was = q->pos; if (down ? q->pos.y < .1f : q->pos.y > UP - .1f) break; }
            const Enemy* q = enemy_by_id(s, id); CHECK(q && q->alive(), "%s dead", edef(k).name); if (down) { came += t < 25; jumped += over; worst = std::max(worst, t); } else { up += t < 25; CHECK(!over, "somebody went the wrong way over the edge"); }
        }
        std::printf("%-10s%s: %d of 4 come down (%d over the edge, the slowest after %.1f s), %d of 4 come up\n", edef(k).name, deadly ? ", deadly map" : "", came, jumped, worst, up); if (k == E::Assault) continue;      // he shoots from where he is
        CHECK(came >= 3 && jumped >= 3, "%s: %d down, %d over the edge", edef(k).name, came, jumped); CHECK(up >= 3, "%s: %d of 4 come up", edef(k).name, up);
    }
    return finish("nav_drop");
}
