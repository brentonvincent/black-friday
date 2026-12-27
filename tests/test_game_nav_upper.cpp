// The second level of the real store: people and big ones reach every floor by the stairs, real bodies arrive, a crowd follows a field up and down, and what it costs.
//   test_game_nav_upper [picture folder]
#include "game/map.h"
#include "test_phys_canvas.h"
#include <ctime>
using namespace bf;
static int g_fail = 0; static long g_checks = 0;
#define CHECK(x, ...) do { g_checks++; if (!(x)) { if (g_fail++ < 40) { std::printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
static f32 length_of(vec3 a, const std::vector<vec3>& p) { f32 l = 0; for (const vec3 q : p) { l += dist_xz(a, q); a = q; } return l; }
// A real body along a path: the time it needs, or -1 when it gets stuck.
static f32 walk(const MapData& m, const std::vector<vec3>& path, vec3 from, f32 radius, f32 speed, vec3& end) {
    CharBody b; b.pos = from + vec3{0, .01f, 0}; b.radius = radius; b.height = radius > .45f ? 2.05f : 1.8f; size_t k = 0; f32 best = 1e9f, since = 0, t = 0;
    for (; t < 200 && k < path.size(); t += 1.f / 60) {
        vec3 d = path[k] - b.pos; const f32 dy = std::fabs(d.y); d.y = 0; const f32 l = length(d); if (l < (k + 1 < path.size() ? .25f : .35f) && dy < .6f) { k++; best = 1e9f; since = 0; continue; }
        if (l < best - .02f) { best = l; since = 0; } else if ((since += 1.f / 60) > 2.f) break;
        const vec3 want = l > 1e-3f ? d / l * speed : vec3{}, dv{want.x - b.vel.x, 0, want.z - b.vel.z}; const f32 dl = length(dv); b.vel += dv * std::min(1.f, 40.f / 60 / std::max(dl, 1e-4f)); if (!b.grounded) b.vel.y -= 18.f / 60;
        char_move(b, m.world, 1.f / 60);
    }
    end = b.pos; return k >= path.size() ? t : -1;
}
static vec3 level(f32 y) { return lerp(Canvas::rgb(0x274a5a), Canvas::rgb(0xe8a14a), sat(y / 3.2f)); }
int main(int argc, char** argv) {
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(4); MapData m; if (!vfs_exists("map/store.bfmap") || !map_load("store", m)) { std::puts("no store map"); return 0; }
    NavGrid g; f64 t = time_now(); g.build(m); const f64 ms = (time_now() - t) * 1000; if (m.find("ladder").empty()) { std::puts("this store has one level only"); return 0; }
    const vec3 home = m.find("player_spawn")[0]->pos; std::vector<vec3> p; NavGrid::Flow f[2]; for (int c = 0; c < 2; c++) { t = cpu(); for (int i = 0; i < 10; i++) g.flow(home, f[c], c ? .52f : .4f); std::printf("  field for %s: %.2f ms\n", c ? "big ones" : "people", (cpu() - t) * 100); }
    std::printf("store: %zu storeys, %d cells, %zu colliders, built in %.1f ms\n", g.storeys.size(), g.cells(), m.world.statics.size(), ms); CHECK(g.storeys.size() >= 2, "no upper floor");
    for (size_t s = 0; s < g.storeys.size(); s++) { int open[2] = {}, reach[2] = {}; for (int i = g.storeys[s].first; i < g.storeys[s].first + g.storeys[s].rows * g.w; i++) for (int c = 0; c < 2; c++) { const bool fits = g.clearance[(size_t)i] > 0 && g.walkable(g.middle(i), c ? .52f : .34f); open[c] += fits; reach[c] += fits && f[c].dist[(size_t)i] != 65535; }
        std::printf("  storey %zu: floors %.2f to %.2f m, people %d of %d free cells reached, big ones %d of %d\n", s, g.storeys[s].lo, g.storeys[s].hi, reach[0], open[0], reach[1], open[1]); }
    // Every named place upstairs, from the middle of the store and back, with a real body.
    for (const Marker& k : m.markers) if (k.pos.y > 1.5f && (k.kind == "patrol" || k.kind == "drink_spawn")) for (const f32 radius : {.34f, .52f}) {
        const bool ok = g.path(home, k.pos, radius, p) && !p.empty() && std::fabs(p.back().y - k.pos.y) < .1f && dist_xz(p.back(), k.pos) < 1.2f; CHECK(ok, "%s \"%s\" at %.1f %.1f %.1f is not reached (radius %.2f), the way ends at %.1f %.1f %.1f", k.kind.c_str(), k.name.c_str(), k.pos.x, k.pos.y, k.pos.z, radius, p.empty() ? 0 : p.back().x, p.empty() ? 0 : p.back().y, p.empty() ? 0 : p.back().z); if (!ok) continue;
        vec3 end; const f32 took = walk(m, p, home, radius, 4.f, end); CHECK(took > 0, "radius %.2f gets stuck on the way to %.1f %.1f %.1f at %.1f %.1f %.1f", radius, k.pos.x, k.pos.y, k.pos.z, end.x, end.y, end.z); const vec3 there = p.back(); CHECK(g.path(there, home, radius, p) && walk(m, p, there, radius, 4.f, end) > 0, "no way back from %.1f %.1f %.1f, stuck at %.1f %.1f %.1f", there.x, there.y, there.z, end.x, end.y, end.z);
        if (radius < .4f && k.kind == "patrol") std::printf("  %5.1f %4.1f %6.1f: %3.0f m from the middle of the store, %.0f s\n", k.pos.x, k.pos.y, k.pos.z, length_of(home, p), took);
    }
    // Random journeys over both levels.
    Rng r(7); std::vector<vec3> up, low; for (int n = 0; n < 4000000 && (up.size() < 250 || low.size() < 250); n++) { const int i = r.irange(0, g.cells() - 1); if (g.height[(size_t)i] == NavGrid::NO_FLOOR || f[1].dist[(size_t)i] == 65535) continue; const vec3 q = g.middle(i); if (!g.walkable(q, .45f)) continue; auto& l = q.y > 1.f ? up : low; if (l.size() < 250) l.push_back(q); }
    CHECK(up.size() == 250 && low.size() == 250, "%zu places upstairs, %zu downstairs", up.size(), low.size()); f64 sum = 0, worst = 0; int stuck = 0; const int N = 300; for (int i = 0; i < N && !up.empty() && !low.empty(); i++) {
        const vec3 a = (i & 1 ? up : low)[(size_t)r.irange(0, 249)], b = (i & 2 ? up : low)[(size_t)r.irange(0, 249)]; const f32 radius = i % 5 == 4 ? .52f : .34f; f64 best = 1e9; bool ok = false; for (int k = 0; k < 3; k++) { t = cpu(); ok = g.path(a, b, radius, p); best = std::min(best, (cpu() - t) * 1000); } sum += best; worst = std::max(worst, best);
        CHECK(ok && !p.empty() && dist(p.back(), b) < (radius > .45f ? 2.f : .8f), "no way from %.1f %.1f %.1f to %.1f %.1f %.1f", a.x, a.y, a.z, b.x, b.y, b.z); if (!ok || p.empty()) continue; vec3 end;
        if (walk(m, p, a, radius, r.range(2, 6.f), end) < 0) { stuck++; std::printf("  radius %.2f stuck at %.1f %.1f %.1f on the way from %.1f %.1f %.1f to %.1f %.1f %.1f\n", radius, end.x, end.y, end.z, a.x, a.y, a.z, b.x, b.y, b.z); }
    }
    std::printf("  %d journeys: %.3f ms on average, the slowest %.2f ms, %d stuck\n", N, sum / N, worst, stuck); CHECK(!stuck && worst < 4, "journeys");
    // A crowd follows a field to somebody upstairs.
    int lost = 0, sent = 0; f32 last = 0; for (const vec3 goal : {vec3{0, 3.2f, 29.3f}, vec3{-19.1f, 3.2f, -20}, vec3{12, 2.9f, -33.2f}, vec3{38.6f, 3.2f, 24.6f}, home}) for (const f32 radius : {.4f, .52f}) {
        NavGrid::Flow w; g.flow(goal, w, radius); for (size_t i = 0; i < 250; i += 9) for (const std::vector<vec3>* from : {&low, &up}) {
            const vec3 q = (*from)[i]; CharBody b; b.pos = q; b.radius = radius > .45f ? .52f : .34f; b.height = radius > .45f ? 2.05f : 1.8f; b.grounded = true; f32 s = 0; sent++;
            for (; s < 90 && !(dist_xz(b.pos, goal) < .8f && std::fabs(b.pos.y - goal.y) < .6f); s += 1.f / 60) { const vec3 d = g.flow_dir(w, b.pos) * 4.f; b.vel.x = damp(b.vel.x, d.x, 11.f, 1.f / 60); b.vel.z = damp(b.vel.z, d.z, 11.f, 1.f / 60); if (!b.grounded) b.vel.y -= 18.f / 60; char_move(b, m.world, 1.f / 60); }
            if (s >= 90) { if (lost++ < 8) std::printf("  the field to %.0f %.1f %.0f loses somebody (%.2f) from %.1f %.1f %.1f at %.1f %.1f %.1f\n", goal.x, goal.y, goal.z, radius, q.x, q.y, q.z, b.pos.x, b.pos.y, b.pos.z); } else last = std::max(last, s);
        }
    }
    std::printf("  %d walkers followed a field, %d lost, the last one arrived after %.0f s\n", sent, lost, last); CHECK(!lost, "%d walkers do not arrive", lost);
    std::vector<CoverPoint> cover; find_cover(m, g, cover); int above = 0; for (const CoverPoint& c : cover) above += c.pos.y > 1; std::printf("  %zu places to hide, %d of them upstairs\n", cover.size(), above); CHECK(above >= 6, "hardly any cover upstairs");
    if (argc > 1) {
        const f32 scale = 16.f; Canvas c((int)(g.w * g.cell * scale), (int)(g.h * g.cell * scale), Canvas::rgb(0x0c0e12)); c.scale = scale; c.at = {g.origin.x, g.origin.z}; auto cellbox = [&](vec3 q, vec3 col, f32 a) { const vec2 o = c.to(q.x - g.cell * .5f, q.z - g.cell * .5f); for (int y = 0; y < (int)(g.cell * scale + .5f); y++) for (int x = 0; x < (int)(g.cell * scale + .5f); x++) c.blend((int)o.x + x, (int)o.y + y, col, a); };
        for (int i = 0; i < g.w * g.h; i++) if (g.height[(size_t)i] != NavGrid::NO_FLOOR) cellbox(g.middle(i), g.clearance[(size_t)i] ? level(g.height[(size_t)i]) * .55f : Canvas::rgb(0x1c1a1c), 1);
        for (int i = g.w * g.h; i < g.cells(); i++) if (g.height[(size_t)i] != NavGrid::NO_FLOOR) cellbox(g.middle(i), g.clearance[(size_t)i] ? (f[1].dist[(size_t)i] != 65535 ? level(g.height[(size_t)i]) : f[0].dist[(size_t)i] != 65535 ? Canvas::rgb(0xe8e04a) : Canvas::rgb(0xd03a3a)) : level(g.height[(size_t)i]) * .4f, 1);
        for (const Obb& o : m.world.statics) if (o.flags == COL_BLOCKS_MOVE && o.half.y > .2f && o.center.y > 2.f) c.turned_box(o.center.x, o.center.z, std::max(o.half.x, .05f), std::max(o.half.z, .05f), o.yaw, Canvas::rgb(0xffffff), 1, 0);
        for (const Marker* k : m.find("ladder")) c.disc(c.to(k->pos.x, k->pos.z), 7, Canvas::rgb(0x7dff8a)); for (const Marker* k : m.find("rope_spawn")) c.disc(c.to(k->pos.x, k->pos.z), 5, Canvas::rgb(0x9ad0ff)); for (const Marker& k : m.markers) if (k.pos.y > 1.5f && k.kind == "patrol") c.disc(c.to(k.pos.x, k.pos.z), 4, Canvas::rgb(0xff6ad0));
        c.cut({-50, -48}, {50, 34}).save(std::string(argv[1]) + "/upper.ppm");
    }
    jobs_shutdown(); std::printf("%s\n%ld checks, %d failed\n", g_fail ? "FAILED" : "upper floors ok", g_checks, g_fail); return g_fail != 0;
}
