// Checks a map the way its players will use it (docs/briefs/maps_engine.md, section 11, parts 1 and 2): can everybody get everywhere, by two ways, is there cover, how far does one look, do the entrances lie out of sight, is the way grid quick.
//   test_game_map_check [map ...]     without a name: every map of this computer. tools/check_map.sh calls it. The numbers of the store are only shown, not judged: it was here before these rules.
#include "game/map.h"
#include "core/core.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <malloc.h>
#include <map>
#include <set>
using namespace bf;
static int g_fail = 0; static bool g_judge = true;
static void say(bool ok, const char* what, const std::string& text) { if (!ok && g_judge) g_fail++; std::printf("  %s %-22s %s\n", ok ? "ok  " : g_judge ? "FAIL" : "note", what, text.c_str()); }
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
struct Cells {                                              // the open cells of the way grid and who borders on whom
    const NavGrid& g; std::vector<int> open, where; std::vector<std::array<int, 4>> next;
    explicit Cells(const NavGrid& grid) : g(grid), where((size_t)grid.cells(), -1) {
        for (int c = 0; c < g.cells(); c++) if (g.height[(size_t)c] != NavGrid::NO_FLOOR && g.clearance[(size_t)c]) where[(size_t)c] = (int)open.size(), open.push_back(c);
        next.assign(open.size(), {-1, -1, -1, -1}); static constexpr int DI[4] = {1, 0, -1, 0}, DK[4] = {0, 1, 0, -1};
        for (size_t n = 0; n < open.size(); n++) {
            const int c = open[n]; size_t st = 0; while (st + 1 < g.storeys.size() && c >= g.storeys[st + 1].first) st++;
            const int i = (c - g.storeys[st].first) % g.w, k = g.storeys[st].row + (c - g.storeys[st].first) / g.w; const f32 h = g.height[(size_t)c];
            for (int d = 0; d < 4; d++) { f32 best = .46f; for (size_t s = 0; s < g.storeys.size(); s++) { const int q = g.cell_in((int)s, i + DI[d], k + DK[d]); if (q < 0 || where[(size_t)q] < 0) continue; const f32 dh = std::fabs(g.height[(size_t)q] - h); if (dh < best) best = dh, next[n][(size_t)d] = where[(size_t)q]; } }
        }
    }
    void flood(int from, const std::vector<u8>& shut, std::vector<u8>& seen, std::vector<int>& queue) const {
        std::fill(seen.begin(), seen.end(), 0); queue.clear(); if (from < 0 || shut[(size_t)from]) return; seen[(size_t)from] = 1; queue.push_back(from);
        for (size_t q = 0; q < queue.size(); q++) for (int n : next[(size_t)queue[q]]) if (n >= 0 && !seen[(size_t)n] && !shut[(size_t)n]) seen[(size_t)n] = 1, queue.push_back(n);
    }
    vec3 at(size_t n) const { return g.middle(open[n]); }
};
static std::string spot(const MapData& m, vec3 p) { return strf("%.0f, %.0f, %.0f (%s)", p.x, p.y, p.z, m.area_name(m.zone_at(p + vec3{0, .1f, 0}), p.y)); }
static void check(const char* name) {
    MapData m; if (!map_load(name, m)) { say(false, "map", strf("%s cannot be loaded", name)); return; }
    if (!m.blocks.empty()) { for (const MapBlock& b : m.blocks) m.world.statics.push_back(b.box); m.world.accel.reset(); m.world.build(); }          // as the game begins: every block in its place
    const bool store = m.name == "store"; g_judge = !store; std::printf("%s: %zu boxes, %zu markers, %zu lamps, bounds %.0f x %.0f x %.0f m\n", name, m.world.statics.size(), m.markers.size(), m.lights.size(), m.bounds.hi.x - m.bounds.lo.x, m.bounds.hi.y - m.bounds.lo.y, m.bounds.hi.z - m.bounds.lo.z);
    const size_t before = mallinfo2().uordblks; NavGrid g; f64 t = cpu(); const f64 wall = time_now(); g.build(m); const size_t bytes = mallinfo2().uordblks - before; const f64 build_ms = (time_now() - wall) * 1000; (void)t;
    const auto starts = m.find("player_spawn"); if (starts.size() < 4) { say(false, "player_spawn", strf("%zu, four are needed", starts.size())); return; } const vec3 home = starts[0]->pos;
    const Cells cells(g); const size_t N = cells.open.size(); NavGrid::Flow small, big; g.flow(home, small, .34f); g.flow(home, big, .52f);
    std::vector<Zone> zone(N); std::vector<u8> dock(N); for (size_t n = 0; n < N; n++) { const vec3 p = cells.at(n); zone[n] = m.zone_at(p + vec3{0, .1f, 0}); dock[n] = zone[n] == Zone::Outside && !m.open(Zone::Outside); }      // docks: closed rooms where only the enemies come from
    const f32 cell_m2 = g.cell * g.cell; const auto slot_name = [&](Zone z, f32 y) { return std::string(m.area_name(z, y)); };

    // How many there are
    std::map<std::string, int> count; for (auto& k : m.markers) count[k.kind]++;
    { int terminals = 0; for (const char* k : {"breaker", "buy_station", "gun_laptop", "tech_laptop", "atm", "armor_counter", "tuneup_bench", "claw_machine", "med_spawn", "vending"}) terminals += count[k]; say(count["door"] <= 32 && terminals <= 128 && (int)m.blocks.size() <= MAX_BLOCKS, "numbers", strf("%d doors (32), %d things to use (128), %zu blocks (%d), %d entrances, %d ropes, %d drones", count["door"], terminals, m.blocks.size(), MAX_BLOCKS, count["enemy_spawn"], count["rope_spawn"], count["drone_spawn"])); }

    // Who gets where. Cells that no soldier reaches are floor that was made for nothing
    { size_t a = 0, b = 0; std::map<Zone, std::array<size_t, 3>> per; for (size_t n = 0; n < N; n++) { const size_t c = (size_t)cells.open[n]; const bool s = small.dist[c] != 65535, j = big.dist[c] != 65535; a += s; b += j; auto& q = per[zone[n]]; q[0]++; q[1] += s; q[2] += j; }
      std::string worst; for (auto& [z, q] : per) if (q[1] * 100 < q[0] * 85) worst += strf("%s%s %.0f %%", worst.empty() ? "" : ", ", m.area_name(z), 100.0 * (f64)q[1] / (f64)q[0]);
      say(a * 100 >= N * 85, "floor reached", strf("%.1f %% by soldiers, %.1f %% by a Juggernaut, of %.0f m2%s%s", 100.0 * (f64)a / (f64)N, 100.0 * (f64)b / (f64)N, (f64)N * cell_m2, worst.empty() ? "" : "; less than 85 % in: ", worst.c_str())); }
    { std::string bad; int places = 0, wrong = 0; static const std::set<std::string> STAND = {"player_spawn", "enemy_spawn", "dog_spawn", "rope_spawn", "patrol", "cart_spawn", "drop", "sniper_nest"}, USE = {"breaker", "buy_station", "gun_laptop", "tech_laptop", "atm", "armor_counter", "tuneup_bench", "claw_machine", "med_spawn", "vending", "drink_spawn"};
      for (auto& k : m.markers) { const bool stand = STAND.count(k.kind) > 0; if (!stand && !USE.count(k.kind)) continue; places++; f32 near[2] = {99, 99}; const f32 far = stand ? .8f : 1.8f; const f32 drop = k.kind == "rope_spawn" ? 1.5f : 2.2f;
          for (size_t n = 0; n < N; n++) { const vec3 p = cells.at(n); if (std::fabs(p.x - k.pos.x) > far || std::fabs(p.z - k.pos.z) > far || p.y > k.pos.y + .6f || p.y < k.pos.y - drop) continue; const f32 d = dist_xz(p, k.pos); const size_t c = (size_t)cells.open[n]; if (small.dist[c] != 65535) near[0] = std::min(near[0], d); if (big.dist[c] != 65535) near[1] = std::min(near[1], d); }
          const bool only_small = k.kind == "sniper_nest" || !stand || k.kind == "player_spawn" || k.kind == "drink_spawn"; if (near[0] > far + .3f || (!only_small && near[1] > far + .5f)) { wrong++; if (wrong <= 6) bad += strf("%s%s \"%s\" at %.1f, %.1f, %.1f%s", bad.empty() ? ": " : "; ", k.kind.c_str(), k.name.c_str(), k.pos.x, k.pos.y, k.pos.z, near[0] > far + .3f ? "" : " (Juggernaut)"); } }
      say(!wrong, "markers in reach", strf("%d places, %d out of reach%s", places, wrong, bad.c_str())); }

    // Ladders: somebody can walk up to the foot, and away from the edge above
    { std::string bad; int n = 0; NavGrid::Flow walk; g.flow(home, walk, .42f); for (const Marker* q : m.find("ladder")) { n++; const vec3 dir = dir_from_yaw_pitch(q->yaw, 0); const vec3 ends[2] = {q->pos - dir * .95f, q->pos + dir * .75f + vec3{0, q->a, 0}};
          for (int e = 0; e < 2; e++) { bool ok = false; for (size_t c = 0; c < N && !ok; c++) if (const vec3 p = cells.at(c); dist_xz(p, ends[e]) < .5f && std::fabs(p.y - ends[e].y) < .6f) ok = walk.dist[(size_t)cells.open[c]] != 65535; if (!ok) bad += strf("%s%s of \"%s\"", bad.empty() ? "; no way to the " : ", the ", e ? "top" : "foot", q->name.c_str()); } }
      if (n) say(bad.empty(), "ladders", strf("%d%s", n, bad.c_str())); }

    // Two ways. A disk of 1.7 m is laid on every place in turn, as if three enemies stood there: what is cut off then has one narrow way in
    std::vector<u8> shut(N), seen(N), all(N); std::vector<int> queue; int start = -1; { const int c = g.cell_at(g.nearest(home, .34f)); if (c >= 0) start = cells.where[(size_t)c]; } cells.flood(start, shut, all, queue);
    { std::map<Zone, size_t> total; for (size_t n = 0; n < N; n++) if (all[n]) total[zone[n]]++; struct Pocket { f32 m2; vec3 mid; Zone z; f32 share; }; std::vector<Pocket> found; std::map<Zone, f32> cut;
      for (size_t n = 0; n < N; n++) { const vec3 p = cells.at(n); const int i = (int)((p.x - g.origin.x) / g.cell), k = (int)((p.z - g.origin.z) / g.cell); if (!all[n] || i % 3 || k % 3 || dist_xz(p, home) < 2.4f) continue;
          std::vector<size_t> disk; for (size_t q = 0; q < N; q++) if (const vec3 v = cells.at(q); std::fabs(v.x - p.x) < 1.7f && std::fabs(v.z - p.z) < 1.7f && dist_xz(v, p) < 1.7f && std::fabs(v.y - p.y) < 1.2f) shut[q] = 1, disk.push_back(q);
          cells.flood(start, shut, seen, queue); size_t lost = 0; vec3 sum; std::map<Zone, size_t> of; for (size_t q = 0; q < N; q++) if (all[q] && !seen[q] && !shut[q] && !dock[q]) lost++, sum += cells.at(q), of[zone[q]]++; for (size_t q : disk) shut[q] = 0;
          if ((f32)lost * cell_m2 > 14) { const vec3 mid = sum / (f32)lost; Zone top = of.begin()->first; for (auto& [z, c] : of) { if (c > of[top]) top = z; cut[z] = std::max(cut[z], (f32)c / (f32)total[z]); } bool known = false; for (auto& q : found) if (dist(q.mid, mid) < 6) { known = true; if ((f32)lost * cell_m2 > q.m2) q = {(f32)lost * cell_m2, mid, top, 0}; } if (!known) found.push_back({(f32)lost * cell_m2, mid, top, 0}); } }
      std::sort(found.begin(), found.end(), [](auto& a, auto& b) { return a.m2 > b.m2; }); std::string text, one; for (size_t q = 0; q < found.size() && q < 6; q++) text += strf("%s%.0f m2 at %s", q ? "; " : "", found[q].m2, spot(m, found[q].mid).c_str()); for (auto& [z, c] : cut) if (c > .6f) one += (one.empty() ? "" : ", ") + slot_name(z, 0);
      say(one.empty(), "areas by two ways", one.empty() ? "all of them" : "only one way into: " + one); say(found.empty() || found[0].m2 < 32, "no dead ends", found.empty() ? "none" : strf("%zu places with one narrow way in, the largest: ", found.size()) + text); }

    // Cover: how far it is from anywhere to something that stops bullets at the height of the chest of somebody who ducks
    const auto on_floor = [&](f32 y) { if (m.card.floors.size() < 2) return true; for (f32 f : m.card.floors) if (std::fabs(y - f) < 1.2f) return true; return false; };      // not halfway up a stair
    std::vector<size_t> pick; for (size_t n = 0; n < N; n++) { const vec3 p = cells.at(n); const int i = (int)((p.x - g.origin.x) / g.cell), k = (int)((p.z - g.origin.z) / g.cell); if (all[n] && !dock[n] && i % 3 == 1 && k % 3 == 1) pick.push_back(n); }
    { struct Far { f32 d; vec3 p; }; std::vector<Far> d; for (size_t n : pick) { const vec3 p = cells.at(n); if (!on_floor(p.y)) continue; f32 best = 12; for (int a = 0; a < 24; a++) { const f32 w = (f32)a * TAU / 24; const RayHit h = m.world.ray(p + vec3{0, .97f, 0}, {std::cos(w), 0, std::sin(w)}, best, COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE); if (h.hit) best = std::min(best, h.t); } d.push_back({best, p}); }
      std::sort(d.begin(), d.end(), [](auto& a, auto& b) { return a.d < b.d; }); if (!d.empty()) { const Far& w = d.back(); say(d[d.size() * 9 / 10].d <= 3.5f && w.d <= 7, "cover", strf("%.1f m in the middle, nine of ten places within %.1f m, the worst %.1f m at %s", d[d.size() / 2].d, d[d.size() * 9 / 10].d, w.d, spot(m, w.p).c_str())); } }

    // Looks: from a floor to the farthest floor of the same height that one sees
    { size_t looks = 0, far = 0; struct Look { f32 d; vec3 a, b; }; std::vector<Look> most; for (size_t n : pick) { const vec3 p = cells.at(n); Look best{0, p, p}; for (int a = 0; a < 72; a++) { const f32 w = (f32)a * TAU / 72; const vec3 dir{std::cos(w), 0, std::sin(w)}; const RayHit h = m.world.ray(p + vec3{0, 1.65f, 0}, dir, 95, COL_BLOCKS_SIGHT); f32 d = h.hit ? h.t : 95; for (; d > .5f; d -= .4f) { const vec3 q = p + dir * d; const int c = g.cell_at(q + vec3{0, .5f, 0}); if (c >= 0 && cells.where[(size_t)c] >= 0 && std::fabs(g.height[(size_t)c] - p.y) < 1.2f && !dock[(size_t)cells.where[(size_t)c]]) break; }
              looks++; far += d > 45; if (d > best.d) best = {d, p, p + dir * d}; } most.push_back(best); }
      std::sort(most.begin(), most.end(), [](auto& a, auto& b) { return a.d > b.d; }); if (!most.empty()) say(far * 50 <= looks, "looks", strf("%.2f %% of %zu go beyond 45 m; the longest %.0f m from %s to %.0f, %.0f; half of all places see at most %.0f m", 100.0 * (f64)far / (f64)std::max<size_t>(1, looks), looks, most[0].d, spot(m, most[0].a).c_str(), most[0].b.x, most[0].b.z, most[most.size() / 2].d)); }

    // Entrances: with a way in, out of sight, and always one that is far enough away
    { std::map<std::string, std::vector<const Marker*>> in; for (const char* k : {"enemy_spawn", "dog_spawn"}) for (const Marker* q : m.find(k)) in[q->name].push_back(q); std::string seen_at, no_way; std::vector<vec3> way; int watched = 0;
      for (auto& [what, L] : in) { for (const Marker* q : L) if (!g.path(q->pos, home, q->kind == "dog_spawn" ? .3f : .34f, way) || way.empty() || dist_xz(way.back(), home) > 1.5f) { no_way += (no_way.empty() ? "" : ", ") + what; break; }
          size_t eyes = 0; f32 near = 999; for (size_t n : pick) { const vec3 p = cells.at(n) + vec3{0, 1.65f, 0}; for (const Marker* q : L) if (dist(p, q->pos) < 70 && !m.world.blocked(p, q->pos + vec3{0, 1.2f, 0})) { eyes++; near = std::min(near, dist(p, q->pos)); break; } }
          if (eyes * 50 > pick.size()) { watched++; seen_at += strf("%s%s from %.0f %% of all places, %.0f m and more away", seen_at.empty() ? "" : "; ", what.c_str(), 100.0 * (f64)eyes / (f64)pick.size(), near); } }
      say(no_way.empty(), "a way in", no_way.empty() ? strf("from all %zu entrances", in.size()) : "none from: " + no_way); say(!watched, "hidden entrances", watched ? seen_at : strf("all %zu, seen from less than 2 %% of all places", in.size()));
      size_t few = 999, first = 999; vec3 at_few, at_first; for (size_t n : pick) { const vec3 p = cells.at(n); size_t k = 0, k1 = 0; for (auto& [what, L] : in) { f32 d = 999; f32 w = 99; for (const Marker* q : L) d = std::min(d, dist(p, q->pos)), w = std::min(w, q->a); k += d >= 20; k1 += d >= 20 && w <= 1; } if (k < few) few = k, at_few = p; if (k1 < first) first = k1, at_first = p; }
      say(first >= 1 && few >= 3, "20 m away", strf("wherever a player stands at least %zu of %zu entrances (%s), in wave 1 at least %zu (%s)", few, in.size(), spot(m, at_few).c_str(), first, spot(m, at_first).c_str())); }

    // Where men land, and where somebody comes back who fell
    { std::string bad; int ropes = 0; for (const Marker* q : m.find("rope_spawn")) { ropes++; const vec3 p = q->pos; const f32 up = q->a > 1 ? q->a - .6f : 4.f; const bool stand = g.walkable(p, .34f), air = !m.world.blocked(p + vec3{0, .4f, 0}, p + vec3{0, up - .6f, 0}, COL_BLOCKS_MOVE); if (!stand || !air) bad += strf("%s%s at %.1f, %.1f (%s)", bad.empty() ? ": " : "; ", q->name.c_str(), p.x, p.z, stand ? "something hangs in the way" : "nobody can stand there"); }
      say(bad.empty(), "ropes", strf("%d%s", ropes, bad.c_str()));
      if (m.card.falls()) { size_t rims = 0, lost = 0; vec3 where; for (size_t n : pick) { const vec3 p = cells.at(n); if (g.edge(p) > 1) continue; rims++; bool safe = false; for (size_t q : pick) if (const vec3 v = cells.at(q); std::fabs(v.x - p.x) < 8 && std::fabs(v.z - p.z) < 8 && std::fabs(v.y - p.y) < 1 && g.edge(v) >= 1 && g.walkable(v, .34f)) { safe = true; break; } if (!safe) lost++, where = p; }
          say(!lost && rims, "back after a fall", rims ? strf("%zu places at a drop, %zu without a safe spot within 8 m%s", rims, lost, lost ? (", as at " + spot(m, where)).c_str() : "") : "the grid knows no drops yet"); } }

    // Switches. On a map with several floors the switch of a room hangs on another floor
    { std::set<int> circuits; std::string same; const auto& f = m.card.floors; auto level = [&](f32 y) { int best = 0; for (int i = 1; i < (int)f.size(); i++) if (std::fabs(f[(size_t)i] - y) < std::fabs(f[(size_t)best] - y)) best = i; return best; };
      std::map<Zone, std::array<f32, 2>> lies; if (f.size() == 2) for (auto& z : m.zones) lies[z.zone][(size_t)level(z.center.y)] += z.hx * z.hz;      // a balcony does not count
      for (const Marker* b : m.find("breaker")) { circuits.insert((int)b->a); for (auto& [z, a] : lies) if (m.circuit_of(z, f[a[1] > a[0]]) == (int)b->a && (a[1] > a[0]) == (level(b->pos.y) == 1)) same += strf("%s%s", same.empty() ? "" : ", ", m.area_name(z)); }
      say(circuits == std::set<int>{0, 1, 2, 3}, "switches", strf("%zu circuits", circuits.size())); if (f.size() == 2) say(same.empty(), "switch on other deck", same.empty() ? "every one of them" : "on their own deck: " + same); }

    // Speed and memory of the grid
    { Rng r{77}; std::vector<vec3> way; f64 sum = 0, worst = 0; int n = 0; for (int i = 0; i < 400 && !pick.empty(); i++) { const vec3 a = cells.at(pick[r.next() % pick.size()]), b = cells.at(pick[r.next() % pick.size()]); const f64 q = cpu(); g.path(a, b, .34f, way); const f64 ms = (cpu() - q) * 1000; sum += ms; worst = std::max(worst, ms); n++; }
      say(n && sum / n < 2 && bytes < (12u << 20), "grid", strf("%.2f ms for a way on average, %.1f ms the worst; %.1f MB, %zu open cells on %zu storeys, built in %.0f ms", sum / std::max(1, n), worst, (f64)bytes / 1048576, N, g.storeys.size(), build_ms)); }
}
int main(int argc, char** argv) {
    const char* root = std::getenv("BF_ROOT"); jobs_init(4); if (!vfs_init(root ? (std::string(root) + "/data").c_str() : BF_DEV_DATA_DIR, nullptr)) return 2;
    if (argc > 1) for (int i = 1; i < argc; i++) check(argv[i]); else for (const MapCard& c : cards()) if (map_here(c)) check(c.id.c_str());
    jobs_shutdown(); std::printf(g_fail ? "%d things are wrong\n" : "all good\n", g_fail); return g_fail != 0;
}
