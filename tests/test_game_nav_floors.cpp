// Way-finding in a house with several floors: two galleries over the ground floor, a closed and an open staircase, a catwalk between them, and a gallery that only a ladder leads to.
//   test_game_nav_floors
#include "test_game_house.h"
#include <ctime>
static int g_fail = 0; static long g_checks = 0;
#define CHECK(x, ...) do { g_checks++; if (!(x)) { if (g_fail++ < 30) { std::printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
// Drives a real body along a path. Returns the time needed, or -1 when it got stuck.
static f32 walk(const House& h, const std::vector<vec3>& path, vec3 from, f32 radius, f32 speed, vec3* end = nullptr) {
    CharBody b; b.pos = from + vec3{0, .01f, 0}; b.radius = radius; b.height = radius > .45f ? 2.05f : 1.8f; size_t k = 0; f32 best = 1e9f, since = 0, t = 0;
    for (; t < 120 && k < path.size(); t += 1.f / 60) {
        vec3 d = path[k] - b.pos; const f32 dy = std::fabs(d.y); d.y = 0; const f32 l = length(d); if (l < (k + 1 < path.size() ? .25f : .35f) && dy < .6f) { k++; best = 1e9f; since = 0; continue; }
        if (l < best - .02f) { best = l; since = 0; } else if ((since += 1.f / 60) > 2.f) break;
        const vec3 want = l > 1e-3f ? d / l * speed : vec3{}, dv{want.x - b.vel.x, 0, want.z - b.vel.z}; const f32 dl = length(dv); b.vel += dv * std::min(1.f, 40.f / 60 / std::max(dl, 1e-4f)); if (!b.grounded) b.vel.y -= 18.f / 60;
        char_move(b, h.m.world, 1.f / 60);
    }
    if (end) *end = b.pos;
    return k >= path.size() ? t : -1;
}
static f32 length_of(vec3 a, const std::vector<vec3>& p) { f32 l = 0; for (const vec3 q : p) { l += dist_xz(a, q); a = q; } return l; }
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }

int main() {
    const f64 t0 = time_now(); House h; const NavGrid& g = h.g; std::vector<vec3> p; const f64 ms = (time_now() - t0) * 1000;
    int open[4] = {}; for (size_t s = 0; s < g.storeys.size() && s < 4; s++) for (int i = g.storeys[s].first; i < g.storeys[s].first + g.storeys[s].rows * g.w; i++) open[s] += g.clearance[(size_t)i] > 0;
    std::printf("house: %zu storeys, open cells %d %d %d %d, %d cells in all, built in %.1f ms\n", g.storeys.size(), open[0], open[1], open[2], open[3], g.cells(), ms);
    CHECK(g.storeys.size() == 3, "%zu storeys instead of 3", g.storeys.size()); CHECK(open[0] > 6000 && open[1] > 2000 && open[2] > 150, "the floors are too small");
    // What lies where: the ground under the gallery, the gallery, the third floor.
    CHECK(g.floor_y({-14, 0, 5}) == 0 && g.floor_y({-14, 1.7f, 5}) == 0 && std::fabs(g.floor_y({-14, UP, 5}) - UP) < .01f && std::fabs(g.floor_y({-14, UP + 1.5f, 5}) - UP) < .01f, "floors over (-14, 5): %.2f %.2f", g.floor_y({-14, 0, 5}), g.floor_y({-14, UP, 5}));
    CHECK(std::fabs(g.floor_y({-18, 7.5f, -14}) - UP2) < .01f && std::fabs(g.floor_y({-18, UP + .1f, -14}) - UP) < .01f && g.floor_y({-18, .1f, -14}) == 0, "three floors over (-18, -14)");
    CHECK(std::fabs(g.floor_y({0, 8.f, -14.2f}) - UP) < .01f, "a rope over the catwalk ends on it"); CHECK(g.floor_y({0, 0, -14.2f}) == 0 && g.walkable({0, 0, -14.2f}, .4f) && g.walkable({0, UP, -14.2f}, .4f), "under and on the catwalk one can walk");
    for (int i = 0; i < g.cells(); i++) if (g.height[(size_t)i] != NavGrid::NO_FLOOR) { const vec3 c = g.middle(i); CHECK(g.cell_at(c) == i, "cell %d at %.1f %.1f %.1f is not found again: %d", i, c.x, c.y, c.z, g.cell_at(c)); }
    // Straight lines never lead through a floor or over a railing.
    CHECK(g.straight({-11, UP, 8}, {-11, UP, -9}, .4f) && g.straight({-14, 0, 8}, {-14, 0, -9}, .4f), "free lines on both floors"); CHECK(!g.straight({-14, UP, 8}, {-14, UP, -9}, .4f), "a line leads through the counter upstairs"); CHECK(g.straight({-1.5f, 0, 9.8f}, {-9, UP, 9.8f}, .4f) && g.straight({-9, UP, 9.8f}, {-1.5f, 0, 9.8f}, .52f) && g.straight({12.8f, 0, -1}, {12.8f, UP, -9}, .52f), "the stairs are a straight way"); CHECK(!g.straight({-14, 0, 8}, {-14, UP, 8.5f}, .4f) && !g.straight({-14, UP, 8}, {-14, 0, -9}, .4f), "a line leads through the ceiling");
    CHECK(!g.straight({-10, UP, 0}, {-5, 0, 0}, .4f) && !g.straight({-10, UP, 0}, {-5, UP, 0}, .4f), "a line leads over the railing");
    // From right below to right above: up the stairs, and down again.
    const vec3 low{-14, 0, 12}, high{-14, UP, 12}; CHECK(g.path(low, high, .34f, p) && !p.empty() && std::fabs(p.back().y - UP) < .05f && dist_xz(p.back(), high) < .3f, "no way up"); const f32 up = length_of(low, p); vec3 end; const f32 took = walk(h, p, low, .34f, 4.f, &end);
    std::printf("  from below to above: %.1f m, %zu corners, a body needs %.1f s and ends at %.2f %.2f %.2f\n", up, p.size(), took, end.x, end.y, end.z); CHECK(up > 18 && up < 34 && took > 0 && std::fabs(end.y - UP) < .05f, "the way up is %.1f m and takes %.1f s", up, took);
    CHECK(g.path(high, low, .34f, p) && std::fabs(length_of(high, p) - up) < 2.f && walk(h, p, high, .34f, 4.f, &end) > 0 && std::fabs(end.y) < .05f, "no way down");
    CHECK(g.path({-14, 0, 12}, {-18, UP2, -12}, .52f, p) && std::fabs(p.back().y - UP2) < .05f && walk(h, p, {-14, 0, 12}, .52f, 3.f, &end) > 0 && std::fabs(end.y - UP2) < .05f, "a big one does not get to the third floor");
    // Somebody on the gallery without stairs, on the counter or on the shelf downstairs: as close as one can get, on the floor from which he can be reached.
    CHECK(g.path({5, 0, 12}, {15, UP, 12}, .34f, p) && p.back().y < .1f && dist_xz(p.back(), {15, UP, 12}) < 1.f, "the way to a gallery without stairs ends at %.1f %.1f %.1f", p.empty() ? 0 : p.back().x, p.empty() ? 0 : p.back().y, p.empty() ? 0 : p.back().z);
    CHECK(g.path({5, 0, 12}, {-1, 1.1f, 1}, .34f, p) && p.back().y < .1f && dist_xz(p.back(), {-1, 0, 1}) < 1.9f, "the way to somebody on a counter"); CHECK(g.path({5, 0, 12}, {-14.5f, UP + 1.1f, .5f}, .34f, p) && std::fabs(p.back().y - UP) < .05f, "the way to somebody on the counter upstairs");
    CHECK(g.nearest({15, 0, 12}, .34f).y == 0 && std::fabs(g.nearest({-14, UP, 5}, .34f).y - UP) < .01f, "nearest stays on its floor");
    // Random journeys over all floors, people and big ones.
    Rng r(5); std::vector<vec3> spots; while (spots.size() < 500) { const f32 y = r.irange(0, 3) == 0 ? 0.f : r.chance(.75f) ? UP : UP2; const vec3 q{r.range(-19.5f, 19.5f), y, r.range(-19.5f, 19.5f)}; if (std::fabs(g.floor_y(q) - y) > .05f || !g.walkable(q, .45f) || dist(g.nearest(q, .4f), q) > .05f || dist(g.nearest(q, .52f), q) > .05f) continue; spots.push_back(q); }
    f64 sum = 0, worst = 0; int stuck = 0, storeys = 0; for (int i = 0; i < 400; i++) {
        const vec3 a = spots[(size_t)r.irange(0, 499)], b = spots[(size_t)r.irange(0, 499)]; const f32 radius = i % 5 == 4 ? .52f : .34f; f64 best = 1e9; bool ok = false; for (int k = 0; k < 3; k++) { const f64 t = cpu(); ok = g.path(a, b, radius, p); best = std::min(best, (cpu() - t) * 1000); } sum += best; worst = std::max(worst, best);
        CHECK(ok && !p.empty() && dist(p.back(), b) < .6f, "no way from %.1f %.1f %.1f to %.1f %.1f %.1f", a.x, a.y, a.z, b.x, b.y, b.z); if (!ok || p.empty()) continue;
        storeys += std::fabs(a.y - b.y) > 1; for (const vec3 q : p) CHECK(std::fabs(g.floor_y(q) - q.y) < .3f && g.walkable(q, radius - .01f), "a corner in the air or in a wall: %.2f %.2f %.2f", q.x, q.y, q.z);
        if (walk(h, p, a, radius, r.range(2, 6.f), &end) < 0 || dist(end, b) > 1.f) { stuck++; std::printf("  radius %.2f stuck at %.1f %.1f %.1f on the way from %.1f %.1f %.1f to %.1f %.1f %.1f\n", radius, end.x, end.y, end.z, a.x, a.y, a.z, b.x, b.y, b.z); }
    }
    std::printf("  400 journeys, %d to another floor: %.3f ms on average, the slowest %.2f ms, %d stuck\n", storeys, sum / 400, worst, stuck); CHECK(!stuck && storeys > 100 && worst < 3, "journeys");
    // A crowd follows a flow field up the stairs: everybody arrives, from every floor, and nobody stops under the goal.
    int lost = 0; for (const vec3 goal : {vec3{-14, UP, 5}, vec3{-18, UP2, -14}, vec3{5, 0, 12}, vec3{0, UP, -14.2f}}) for (const f32 radius : {.4f, .52f}) {
        NavGrid::Flow f; g.flow(goal, f, radius); for (size_t i = 0; i < spots.size(); i += 5) {
            vec3 q = spots[i]; CharBody b; b.pos = q; b.radius = radius > .45f ? .52f : .34f; b.height = radius > .45f ? 2.05f : 1.8f; b.grounded = true; f32 t = 0; for (; t < 60 && !(dist_xz(b.pos, goal) < .7f && std::fabs(b.pos.y - goal.y) < .6f); t += 1.f / 60) { const vec3 d = g.flow_dir(f, b.pos) * 4.f; b.vel.x = damp(b.vel.x, d.x, 11.f, 1.f / 60); b.vel.z = damp(b.vel.z, d.z, 11.f, 1.f / 60); if (!b.grounded) b.vel.y -= .3f; char_move(b, h.m.world, 1.f / 60); }
            if (t >= 60) { if (lost++ < 6) std::printf("  the field to %.0f %.1f %.0f loses somebody (%.2f) from %.1f %.1f %.1f at %.1f %.1f %.1f\n", goal.x, goal.y, goal.z, radius, q.x, q.y, q.z, b.pos.x, b.pos.y, b.pos.z); }
        }
    }
    CHECK(!lost, "%d of 800 walkers do not arrive", lost);
    std::vector<CoverPoint> cover; find_cover(h.m, g, cover); int above = 0; for (const CoverPoint& c : cover) above += c.pos.y > 1; CHECK(above >= 3 && (int)cover.size() - above >= 6, "%zu places to hide, %d of them upstairs", cover.size(), above);
    std::printf("  %zu places to hide, %d upstairs\n%s\n", cover.size(), above, g_fail ? "FAILED" : "floors ok"); std::printf("%ld checks, %d failed\n", g_checks, g_fail); return g_fail != 0;
}
