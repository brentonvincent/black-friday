// Map loading and navigation on the built-in arena and, when it exists, the real store: everything reachable, bodies really arrive when they follow a path, speed, and pictures.
//   test_game_nav [picture folder]
#include "game/map.h"
#include "test_phys_canvas.h"
#include <ctime>
#include <filesystem>
#include <set>
using namespace bf;
static int g_fail = 0;
#define CHECK(x, ...) do { if (!(x)) { if (g_fail++ < 30) { std::printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)

static const char* KINDS[] = {"player_spawn", "enemy_spawn", "rope_spawn", "dog_spawn", "drone_spawn", "breaker", "zone", "buy_station", "gun_laptop", "tech_laptop", "atm", "armor_counter", "tuneup_bench", "claw_machine", "med_spawn", "drink_spawn", "battery_spawn", "cart_spawn", "cover", "sniper_nest", "door", "vending", "patrol", "camera"};

static vec3 color_for(f32 top) { return top > 3.f ? Canvas::rgb(0xd8d2c4) : top > 1.5f ? Canvas::rgb(0x8f8a80) : top > .5f ? Canvas::rgb(0x6d6154) : Canvas::rgb(0x4b4844); }
static Canvas floor_plan(const MapData& m, const NavGrid& g, f32 scale, bool shade_clearance) {
    Canvas c((int)(g.w * g.cell * scale), (int)(g.h * g.cell * scale), Canvas::rgb(0x0c0e12)); c.scale = scale; c.at = {g.origin.x, g.origin.z};
    for (int i = 0; i < g.w * g.h; i++) if (g.height[i] != NavGrid::NO_FLOOR) {
        const f32 k = shade_clearance ? sat(g.clearance[i] / 8.f) : .5f; const vec3 col = g.clearance[i] ? lerp(Canvas::rgb(0x2a2320), Canvas::rgb(0x1f3a46), k) : Canvas::rgb(0x231518); const f32 x = (i % g.w) * g.cell * scale, z = (i / g.w) * g.cell * scale;
        for (int b = (int)z; b < (int)(z + g.cell * scale + .5f); b++) for (int a = (int)x; a < (int)(x + g.cell * scale + .5f); a++) c.blend(a, b, col, 1);
    }
    std::vector<const Obb*> order; for (auto& o : m.world.statics) if (o.center.y - o.half.y < 2.f && o.center.y + o.half.y > .05f) order.push_back(&o);
    std::sort(order.begin(), order.end(), [](auto a, auto b) { return a->center.y + a->half.y < b->center.y + b->half.y; });
    for (auto* o : order) { const vec3 col = color_for(o->center.y + o->half.y); c.turned_box(o->center.x, o->center.z, o->half.x, o->half.z, o->yaw, col * .55f, 1, .02f); c.turned_box(o->center.x, o->center.z, o->half.x, o->half.z, o->yaw, col, 1, -.06f); }
    return c;
}
static void draw_path(Canvas& c, vec3 from, const std::vector<vec3>& p, vec3 col, f32 width) { vec2 a = c.to(from.x, from.z); for (f32 pass : {width * 2.2f, width}) { vec2 q = a; for (auto& k : p) { const vec2 b = c.to(k.x, k.z); c.line(q, b, pass, pass > width ? col * .25f : col, pass > width ? .6f : 1); q = b; } } for (auto& k : p) c.disc(c.to(k.x, k.z), width * .9f, col); c.disc(a, width * 1.6f, {1, 1, 1}); }

// Drives a real body along a path the way the AI will: steer at the next corner, accelerate, let char_move handle the walls. Returns the time needed, or -1 when it got stuck.
static f32 walk(const MapData& m, const std::vector<vec3>& path, vec3 from, f32 radius, f32 height, f32 speed, std::vector<vec3>* trail = nullptr) {
    CharBody b; b.pos = from + vec3{0, .01f, 0}; b.radius = radius; b.height = height; size_t k = 0; f32 best = 1e9f, since = 0; f32 t = 0;
    for (; t < 240 && k < path.size(); t += 1.f / 60) {
        vec3 d = path[k] - b.pos; d.y = 0; const f32 l = length(d); if (l < (k + 1 < path.size() ? .25f : .35f)) { k++; best = 1e9f; since = 0; continue; }
        if (l < best - .02f) { best = l; since = 0; } else if ((since += 1.f / 60) > 2.f) return -1;
        const vec3 want = d / l * speed, dv{want.x - b.vel.x, 0, want.z - b.vel.z}; const f32 dl = length(dv); b.vel += dv * std::min(1.f, 40.f / 60 / std::max(dl, 1e-4f)); if (!b.grounded) b.vel.y -= 18.f / 60;
        char_move(b, m.world, 1.f / 60); if (trail) trail->push_back(b.pos); if (b.pos.y < -3) return -1;
    }
    return k >= path.size() ? t : -1;
}

// Time this thread really worked: many builders share the test machine, and a wall clock would also count the waits in between.
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
static void check_map(const MapData& m, bool arena, const std::string& pictures) {
    const std::string id = m.name; NavGrid g; f64 t = time_now(); g.build(m); const f64 build_ms = (time_now() - t) * 1000;     // wall clock: several threads work on it
    int open = 0; for (u8 c : g.clearance) open += c > 0;
    std::printf("%s: %zu colliders, grid %d x %d, %d open cells, built in %.1f ms\n", id.c_str(), m.world.statics.size(), g.w, g.h, open, build_ms);
    for (const char* k : KINDS) if (arena) CHECK(!m.find(k).empty(), "%s: no marker of kind %s", id.c_str(), k);
    const auto starts = m.find("player_spawn"); CHECK(starts.size() >= 4 && m.find("enemy_spawn").size() >= 10, "%s: too few spawns", id.c_str()); if (starts.empty()) return;
    std::set<int> circuits; for (auto* b : m.find("breaker")) circuits.insert((int)b->a); CHECK(circuits.size() == 4 && *circuits.begin() == 0 && *circuits.rbegin() == 3, "%s: breakers must cover circuits 0-3", id.c_str());

    // Every place someone has to get to can be reached, standing right in front of it, for people and for the big ones.
    int far = 0, places = 0; std::vector<vec3> p;
    for (auto& k : m.markers) {
        const bool stand = k.kind == "enemy_spawn" || k.kind == "dog_spawn" || k.kind == "player_spawn" || k.kind == "cart_spawn" || k.kind == "patrol" || k.kind == "cover" || k.kind == "rope_spawn", use = k.kind == "breaker" || k.kind == "gun_laptop" || k.kind == "tech_laptop" || k.kind == "atm" || k.kind == "armor_counter" || k.kind == "tuneup_bench" || k.kind == "claw_machine" || k.kind == "vending" || k.kind == "med_spawn" || k.kind == "battery_spawn" || k.kind == "drink_spawn";
        if (!stand && !use) continue;
        places++; const vec3 aim = use ? k.pos + dir_from_yaw_pitch(k.yaw, 0) * .7f : k.pos; const bool ok = g.path(starts[0]->pos, {aim.x, k.pos.y, aim.z}, .34f, p) && !p.empty(); const f32 miss = !ok ? 99.f : dist_xz(p.back(), k.pos) + (std::fabs(p.back().y - g.floor_y(aim + vec3{0, k.pos.y - aim.y, 0})) > .5f ? 9.f : 0.f);
        if (miss > (use ? 1.7f : .8f)) { far++; std::printf("  %s: %s \"%s\" at %.1f, %.1f: closest reachable spot is %.1f m away\n", id.c_str(), k.kind.c_str(), k.name.c_str(), k.pos.x, k.pos.z, miss); }
    }
    if (arena) CHECK(!far, "%d of %d places cannot be reached", far, places); else std::printf("  %d places, %d hard to reach\n", places, far);

    // Open means open: at every free spot there is room for the biggest body of that size class, from step height up to the head. And every doorway high enough to walk through leads through.
    int spots_seen = 0, tight = 0, doors = 0; for (const vec2 body : {vec2{.40f, 1.95f}, vec2{.52f, 2.05f}}) for (int i = 0; i < g.cells(); i += 2) {
        if (g.height[(size_t)i] == NavGrid::NO_FLOOR) continue;
        const vec3 c = g.middle(i), q = g.nearest(c, body.x); if (dist_xz(q, c) > g.cell * .7f || std::fabs(q.y - c.y) > .3f) continue;
        spots_seen++; if (!char_fits(m.world, q + vec3{0, .425f, 0}, body.x, body.y - .425f)) { if (tight++ < 6) std::printf("  too tight for %.2f x %.2f: %.2f %.2f %.2f\n", body.x, body.y, q.x, q.y, q.z); }
    }
    for (auto* d : m.find("door")) if (d->b >= 2.f) { doors++; const vec3 step = dir_from_yaw_pitch(d->yaw, 0) * .9f; CHECK(g.straight(d->pos - step, d->pos + step, .53f), "%s: door \"%s\" is not free for the big ones", id.c_str(), d->name.c_str()); }
    std::printf("  room for a whole body at %d of %d open spots, %d doorways free\n", spots_seen - tight, spots_seen, doors); CHECK(!tight && spots_seen > 1000, "%d spots are too tight", tight);

    // Random journeys: the path must exist, keep its distance, and a real body must arrive.
    Rng r(11); std::vector<vec3> spots; while (spots.size() < 400) { const vec3 q{g.origin.x + r.f01() * g.w * g.cell, 0, g.origin.z + r.f01() * g.h * g.cell}; if (g.walkable(q, .45f) && dist_xz(g.nearest(q, .4f), q) < .01f) spots.push_back({q.x, g.floor_y(q), q.z}); }
    if (g.storeys.size() > 1) for (size_t i = 0; i < 100;) { const vec3 q = g.middle(r.irange(g.storeys[1].first, g.cells() - 1)); if (q.y > 0 && g.walkable(q, .45f) && dist(g.nearest(q, .4f), q) < .01f) spots[i++] = q; }      // and a quarter of them upstairs
    std::vector<f64> times; f64 sum = 0; int count = 0, stuck = 0, corners = 0; f64 meters = 0, line = 0; std::vector<std::pair<vec3, std::vector<vec3>>> show;
    for (int i = 0; i < 300; i++) {
        const vec3 a = spots[(size_t)r.irange(0, 399)], b = spots[(size_t)r.irange(0, 399)]; const bool big = i % 5 == 4; const f32 radius = big ? .52f : .34f;
        bool ok = false; f64 ms = 1e9; for (int again = 0; again < 5; again++) { t = cpu(); ok = g.path(a, b, radius, p); ms = std::min(ms, (cpu() - t) * 1000); }
        if (i > 2) { times.push_back(ms); sum += ms; count++; }
        CHECK(ok, "%s: no path from %.1f,%.1f to %.1f,%.1f radius %.2f", id.c_str(), a.x, a.z, b.x, b.z, radius); if (!ok) continue;
        CHECK(dist(p.back(), b) < (big ? 2.f : .6f), "path ends %.2f m from the goal", dist(p.back(), b));
        vec3 q = a; for (auto& k : p) { meters += dist_xz(q, k); q = k; CHECK(g.walkable(k, radius - .01f), "corner %.2f,%.2f too close to a wall for radius %.2f", k.x, k.z, radius); } line += dist_xz(a, b); corners += (int)p.size();
        const f32 took = walk(m, p, a, radius, big ? 2.05f : 1.8f, r.range(2, 6.5f)); if (took < 0) { stuck++; std::printf("  %s: body of radius %.2f stuck between %.1f,%.1f and %.1f,%.1f\n", id.c_str(), radius, a.x, a.z, b.x, b.z); }
        if (show.size() < 9 && dist_xz(a, b) > 24) show.push_back({a, p});
    }
    CHECK(stuck == 0, "%s: %d bodies got stuck", id.c_str(), stuck);
    std::sort(times.begin(), times.end()); const f64 most = times[times.size() * 95 / 100], worst = times.back();
    std::printf("  300 paths: %.3f ms average, 95%% under %.2f, worst %.2f ms, %.1f corners, %.2f x the straight line; every body arrived: %s\n", sum / count, most, worst, corners / 300.0, meters / line, stuck ? "NO" : "yes");
    CHECK(most < 1.5 && worst < 4, "slow path search: %.2f ms, worst %.2f ms", most, worst);

    // Flow field: walking down it reaches the goal from everywhere.
    NavGrid::Flow f; const vec3 goal = starts[0]->pos; t = cpu(); for (int i = 0; i < 20; i++) g.flow(goal, f); const f64 flow_ms = (cpu() - t) * 50; int lost = 0; f64 steps = 0; t = cpu();
    for (auto& s : spots) { vec3 q = s; int k = 0; for (; k < 4000; k++) { if (dist(q, goal) < .6f) break; const vec3 d = g.flow_dir(f, q); if (length2(d) < .5f) break; vec3 n = q + d * .1f; n.y = g.floor_y(n); if (!g.walkable(n, .3f) || std::fabs(n.y - q.y) > .45f) { if (lost < 3000) std::printf("  lost at %.2f %.2f %.2f on the way from %.1f %.1f %.1f\n", n.x, n.y, n.z, s.x, s.y, s.z); lost += 1000; break; } q = n; } steps += k; if (dist(q, goal) > .7f) lost++; }
    std::printf("  flow field %.2f ms, following it %.2f us per step, %d of 400 lost\n", flow_ms, (cpu() - t) / steps * 1e6, lost); CHECK(!lost, "flow field loses people");
    { // The same field in slices: nobody ever sees an unfinished one, and the result is exactly the same.
        NavGrid::Flow part; NavGrid::FlowWork work; for (int round = 0; round < 3; round++) { const vec3 to = round & 1 ? spots[7] : goal; NavGrid::Flow whole; g.flow(to, whole); const std::vector<u16> old = part.dist; int slices = 0; f64 slowest = 0; bool done = false; while (!done && slices < 1000) { t = cpu(); done = g.flow_slice(to, part, work, .4f, 8000); slowest = std::max(slowest, (cpu() - t) * 1000); slices++; CHECK(done || part.dist == old, "an unfinished field is shown"); } CHECK(done && part.dist == whole.dist && dist(part.goal, whole.goal) < 1e-4f, "the sliced field differs"); if (round == 2) std::printf("  in slices of 8000 cells: %d slices, the slowest %.2f ms\n", slices, slowest); }
        MapData other; map_make_test(other); NavGrid small; small.build(other); g.flow_slice(goal, part, work, .4f, 10); for (int i = 0; i < 100 && !small.flow_slice({0, 0, 0}, part, work); i++) {} CHECK(part.dist.size() == (size_t)(small.w * small.h), "work begun on another grid is not dropped");
    }

    std::vector<CoverPoint> cover; t = cpu(); find_cover(m, g, cover); const f64 cover_ms = (cpu() - t) * 1000; int low = 0, exposed = 0;
    for (auto& c : cover) { low += c.low; const vec3 d = dir_from_yaw_pitch(c.yaw, 0), eye = c.pos + vec3{0, c.low ? .6f : 1.4f, 0}; CHECK(g.walkable(c.pos, .34f), "cover inside a wall"); if (!m.world.blocked(eye, eye + d * 1.f, COL_BLOCKS_BULLETS)) exposed++; }
    std::printf("  %zu cover points (%d low) in %.1f ms, %d without a wall in front\n", cover.size(), low, cover_ms, exposed); CHECK(cover.size() > 30 && exposed <= (int)cover.size() / 50 + 1, "cover points are poor");

    if (pictures.empty()) return;
    vec2 lo{1e9f, 1e9f}, hi{-1e9f, -1e9f}; for (int i = 0; i < g.w * g.h; i++) if (f.dist[i] != 65535) { const f32 x = g.origin.x + (f32)(i % g.w) * g.cell, z = g.origin.z + (f32)(i / g.w) * g.cell; lo = {std::min(lo.x, x), std::min(lo.y, z)}; hi = {std::max(hi.x, x), std::max(hi.y, z)}; }
    const vec2 edge{2, 2}; lo = lo - edge; hi = hi + edge; const f32 scale = arena ? 32.f : 20.f, fat = arena ? 1.f : 1.9f;       // pictures show the part of the map that can be reached
    Canvas c = floor_plan(m, g, scale, true);
    for (auto& k : cover) { const vec2 a = c.to(k.pos.x, k.pos.z); const vec3 d = dir_from_yaw_pitch(k.yaw, 0); const vec3 col = Canvas::rgb(k.low ? 0x5fd08a : 0x4aa3ff); c.disc(a, .13f * scale * fat, col); c.line(a, a + vec2{d.x, d.z} * (.34f * scale * fat), .07f * scale * fat, col); }
    for (auto& k : m.markers) { if (k.kind == "zone" || k.kind == "camera" || k.kind == "cover" || k.kind == "door" || k.kind == "patrol") continue; const vec3 col = k.kind == "player_spawn" ? Canvas::rgb(0xffffff) : k.kind.ends_with("_spawn") && (k.kind[0] == 'e' || k.kind[0] == 'd' || k.kind[0] == 'r') && k.kind != "drink_spawn" ? Canvas::rgb(0xe04030) : Canvas::rgb(0xf2a62e); const vec2 a = c.to(k.pos.x, k.pos.z); c.disc(a, .2f * scale, {0, 0, 0}, .7f); c.disc(a, .15f * scale, col); }
    c.cut(lo, hi).save(pictures + "/nav_" + id + "_cover.ppm");
    Canvas d = floor_plan(m, g, scale, false); static const u32 COL[] = {0xffb03a, 0x57c7ff, 0xff6a5e, 0x8fe388, 0xd9a0ff, 0xffe26b, 0x6be0d0, 0xff9ad0, 0xb9c6ff}; int k = 0; for (auto& [a, q] : show) draw_path(d, a, q, Canvas::rgb(COL[k++ % 9]), .12f * scale * fat); d.cut(lo, hi).save(pictures + "/nav_" + id + "_paths.ppm");
    Canvas e = floor_plan(m, g, scale, false); u16 top = 1; for (int i = 0; i < g.w * g.h; i++) if (f.dist[i] != 65535) top = std::max(top, f.dist[i]);
    for (int i = 0; i < g.w * g.h; i++) if (f.dist[i] != 65535) { const f32 v = f.dist[i] / (f32)top; const vec3 col = lerp(lerp(Canvas::rgb(0xffd36b), Canvas::rgb(0xc2452d), sat(v * 2)), Canvas::rgb(0x2b2350), sat(v * 2 - 1)); const vec2 o{((i % g.w) + .5f) * g.cell * scale, ((i / g.w) + .5f) * g.cell * scale}; const f32 band = .82f + .18f * std::fabs(std::fmod(f.dist[i] / 50.f, 2.f) - 1); const f32 s = g.cell * scale * .5f; const vec2 q[4] = {o + vec2{-s, -s}, o + vec2{s, -s}, o + vec2{s, s}, o + vec2{-s, s}}; e.poly(q, col * band, .85f); }
    for (int i = 0; i < 26; i++) { const vec3 a = spots[(size_t)i * 7]; vec3 q = a; for (int s = 0; s < 4000 && dist_xz(q, goal) > .5f; s++) { const vec3 n = q + g.flow_dir(f, q) * .1f; e.line(e.to(q.x, q.z), e.to(n.x, n.z), .06f * scale * fat, {1, 1, 1}, .8f); q = n; } } e.cut(lo, hi).save(pictures + "/nav_" + id + "_flow.ppm");
}

static void damaged_files(const char* program) {            // works in a folder of its own beside the test program
    // A good file, then the same with every kind of damage: it must be refused or read safely, never crash.
    std::vector<u8> good; MapHeader h{BFMAP_MAGIC, 1, 3, 1, 3, 1, {-5, -1, -5}, {5, 3, 5}}; auto put = [&](auto v) { const u8* q = (const u8*)&v; good.insert(good.end(), q, q + sizeof v); };
    put(h); MapMeshName mn{"box"}; put(mn); MapInstance in{}; in.lm_density = 8; put(in); MapCollider c{{0, -.5f, 0}, {5, .5f, 5}, 0, 0, 7, 0xFFFF}; put(c); c = {{2, .5f, 2}, {.5f, .5f, .5f}, 1, 200, 7, 0}; put(c); c = {{2, std::nanf(""), 2}, {.5f, .5f, .5f}, 1, 1, 7, 0}; put(c); MapLight l{}; l.radius = 5; put(l);
    MapMarker k{"player_spawn", "a", {0, 0, 0}, 0, 0, 0, 0}; put(k); k = {"zone", "Toys", {0, 0, 0}, 0, 2, 2, 0}; put(k); std::memset(k.kind, 'x', 24); put(k);
    const std::filesystem::path home = std::filesystem::absolute(program).parent_path() / "test_game_nav_files"; const std::string dir = home.string(); std::error_code ec; std::filesystem::create_directories(home / "map", ec); CHECK(!ec, "cannot write %s", dir.c_str()); if (ec) return;
    vfs_init(dir.c_str(), nullptr); log_set_level((LogLevel)4); MapData m;
    auto load = [&](const std::vector<u8>& f) { BF_ASSERT(file_write(dir + "/map/x.bfmap", f.data(), f.size())); return map_load("x", m); };
    CHECK(load(good) && m.world.statics.size() == 2 && m.markers.size() == 3 && m.lights.size() == 1 && m.world.statics[1].surface == Surface::Concrete && m.zone_at({1, 5, 1}) == Zone::Toys && m.markers[2].kind.size() == 24, "good file"); const u64 hash = m.hash; CHECK(hash == map_file_hash(good.data(), good.size()), "hash");
    int refused = 0; for (size_t n = 0; n < good.size(); n++) { auto f = good; f.resize(n); refused += !load(f); CHECK(m.world.statics.empty() || n == good.size(), "short file accepted"); } CHECK(refused == (int)good.size(), "short files");
    Rng r(3); for (int i = 0; i < 6000; i++) { auto f = good; for (int q = r.irange(1, 6); q > 0; q--) f[(size_t)r.irange(0, i % 3 ? (int)sizeof(MapHeader) : (int)f.size() - 1)] = (u8)r.next(); if (load(f)) { NavGrid g; if (i % 4 == 0) g.build(m); for (auto& o : m.world.statics) CHECK(std::isfinite(o.center.y) && o.half.x > 0, "bad box kept"); } }
    CHECK(!map_load("../x", m) && !map_load("", m) && !map_load(nullptr, m) && !map_load("nothing_here", m), "bad names"); log_set_level(LogLevel::Info); std::filesystem::remove_all(home, ec); std::printf("map files: damage is refused or skipped\n");
}
static void zones() {
    MapData m; map_make_test(m); for (int i = 0; i < (int)Zone::COUNT; i++) { Zone z = Zone::COUNT; CHECK(zone_from_name(ZONE_NAMES[i], z) && (int)z == i, "%s", ZONE_NAMES[i]); bool found = false; for (auto& b : m.zones) found |= (int)b.zone == i && m.zone_at(b.zone == Zone::Outside ? vec3{0, 0, -19} : b.center) == b.zone; CHECK(found, "zone %s", ZONE_NAMES[i]); }
    Zone z; CHECK(zone_from_name("entrance", z) && z == Zone::Checkout && zone_from_name("DOCK", z) && z == Zone::Dock && !zone_from_name("roof", z) && !zone_from_name("", z), "names"); f64 t = time_now(); int n = 0; for (int i = 0; i < 1000000; i++) n += (int)m.zone_at({(f32)(i % 40) - 20, 0, (f32)(i % 30) - 15}); std::printf("zone_at: %.0f ns (%d)\n", (time_now() - t) * 1000, n & 1);
}
int main(int argc, char** argv) {
    const std::string pictures = argc > 1 ? argv[1] : ""; damaged_files(argv[0]); zones(); jobs_init(4); vfs_init(BF_DEV_DATA_DIR, nullptr);
    MapData m; CHECK(map_make_test(m), "arena"); const u64 a = m.hash; map_make_test(m); CHECK(a == m.hash, "same arena every time"); check_map(m, true, pictures);
    MapData s; if (vfs_exists("map/store.bfmap") && map_load("store", s)) check_map(s, false, pictures);
    jobs_shutdown(); std::printf(g_fail ? "nav: %d checks failed\n" : "nav ok\n", g_fail); return g_fail != 0;
}
