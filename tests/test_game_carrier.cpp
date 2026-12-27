// The floating base (data/map/carrier.bfmap) as the rules see it: the way grid over both decks, open edges, ways in, a wave fought to its end, falling, blocks, helicopters, drones and the tank.
//   test_game_carrier                     everything, about a minute
//   test_game_carrier grid|edges|walk|falls|blocks|sky|machines|tank      one part.  fight [wave] [seed] [players]: that wave
#include "test_game_sim_kit.h"
#include "game/ai.h"
#include "game/falls.h"
#include "game/blocks.h"
#include "game/map_rules.h"
#include <cstring>
#include <set>
static MapData g_map; static bool g_there = false;
static bool on_main(const NavGrid& n, vec3 p, f32 r) { const vec3 q = n.nearest(p, r); return dist_xz(q, p) < .8f && std::fabs(q.y - p.y) < .9f; }
static f32 way_length(const NavGrid& n, vec3 a, vec3 b, f32 r = .4f) { std::vector<vec3> way; if (!n.path(a, b, r, way) || way.empty()) return -1; f32 l = 0; vec3 q = a; for (const vec3& w : way) { l += dist(q, w); q = w; } return dist_xz(q, b) < 1.f && std::fabs(q.y - b.y) < 1.f ? l : -1; }
static vec3 marker_at(const char* kind, int skip = 0) { for (const Marker& k : g_map.markers) if (k.kind == kind && skip-- == 0) return k.pos; return {}; }
static std::vector<vec3> places(const NavGrid& n, int count, u64 seed) { std::vector<vec3> all; Rng r(seed); while ((int)all.size() < count) { const int c = r.irange(0, n.cells() - 1); if (n.height[(size_t)c] == NavGrid::NO_FLOOR || !n.clearance[(size_t)c]) continue; const vec3 p = n.middle(c); if (on_main(n, p, .4f)) all.push_back(n.nearest(p, .4f)); } return all; }

// ---- the way grid ----
static void grid() {
    NavGrid n; const f64 t0 = cpu_ms(); n.build(g_map); const f64 build = cpu_ms() - t0; int cells = 0, used = 0; for (int i = 0; i < n.cells(); i++) { cells += n.height[(size_t)i] != NavGrid::NO_FLOOR; used += n.clearance[(size_t)i] > 0; }
    std::printf("grid: %d x %d, %d storeys, %d cells with a floor, %d to stand on, %.1f MB, built in %.0f ms on one thread\n", n.w, n.h, (int)n.storeys.size(), cells, used, (f64)n.bytes() / 1048576., build);
    CHECK(n.storeys.size() >= 2 && n.storeys.size() < 8, "%d storeys", (int)n.storeys.size()); CHECK(n.bytes() < 12u << 20, "%zu bytes", n.bytes());
    const vec3 start = n.nearest(marker_at("player_spawn"), .4f); int bad = 0; for (const char* kind : {"enemy_spawn", "dog_spawn", "player_spawn", "patrol", "breaker", "gun_laptop", "service_desk", "armor_counter", "tech_laptop", "tune_up_bench", "atm"}) for (const Marker& k : g_map.markers) if (k.kind == kind) {
        const bool stands = std::strcmp(kind, "enemy_spawn") == 0 || std::strcmp(kind, "dog_spawn") == 0 || std::strcmp(kind, "player_spawn") == 0 || std::strcmp(kind, "patrol") == 0; const vec3 at = stands ? k.pos : k.pos + forward_of(k.yaw) * .95f - vec3{0, stands ? 0.f : 1.f, 0}; const f32 l = way_length(n, start, n.nearest({at.x, stands ? at.y : n.floor_y(k.pos), at.z}, .4f)); if (l < 0) { bad++; std::printf("  no way from the start to %s %s at %.1f %.1f %.1f\n", kind, k.name.c_str(), k.pos.x, k.pos.y, k.pos.z); }
        if (std::strcmp(kind, "enemy_spawn") == 0) { CHECK(on_main(n, k.pos, .4f), "%s at %.1f %.1f %.1f is not on the grid", k.name.c_str(), k.pos.x, k.pos.y, k.pos.z); CHECK(way_length(n, n.nearest(k.pos, .53f), start, .53f) > 0, "the giants do not get from %s at %.1f %.1f %.1f to the start", k.name.c_str(), k.pos.x, k.pos.y, k.pos.z); }
    }
    CHECK(bad == 0, "%d places cannot be reached", bad);
    const std::vector<vec3> all = places(n, 400, 5); std::vector<vec3> way; f64 sum = 0, worst = 0; int none = 0; for (size_t i = 0; i + 1 < all.size(); i += 2) { const f64 a = cpu_ms(); const bool ok = n.path(all[i], all[i + 1], .4f, way); const f64 d = cpu_ms() - a; sum += d; worst = std::max(worst, d); none += !ok; }
    NavGrid::Flow f; f64 a = cpu_ms(); for (int i = 0; i < 10; i++) n.flow(all[(size_t)i], f); const f64 flow = (cpu_ms() - a) / 10; a = cpu_ms(); int c = 0; for (int k = 0; k < 500; k++) for (const vec3& p : all) c += n.cell_at(p); const f64 at = (cpu_ms() - a) * 1e6 / (500. * (f64)all.size()); a = cpu_ms(); f32 e = 0; for (int k = 0; k < 50; k++) for (const vec3& p : all) e += n.edge(p); const f64 edge = (cpu_ms() - a) * 1e6 / (50. * (f64)all.size());
    std::printf("ways: %.2f ms on average, %.1f ms at most, %d of 200 without a way; flow field %.2f ms; cell_at %.0f ns, edge %.0f ns (%d %.0f)\n", sum / 200, worst, none, flow, at, edge, c & 1, e * 0); CHECK(none == 0, "%d without a way", none);
}

// ---- open edges: the grid's answer against a slow look with many rays ----
// Somebody walks straight on until he falls: how far he came until there was no floor below him any more. Whoever is stopped by a wall or a handrail did not find an edge there, and nobody falls into a crack.
static f32 walk_off(const CollisionWorld& w, vec3 p, vec3 d, f32 most) {
    CharBody b; b.pos = p + vec3{0, .02f, 0}; b.grounded = true; f32 floor = p.y, end = -1; for (int i = 0; i < 150; i++) {
        const vec3 was = b.pos; const f32 r = dot(flat(b.pos - p), d); if (end < 0 && r >= most) break; if (const RayHit h = w.ray(b.pos + vec3{0, .4f, 0}, {0, -1, 0}, 1.7f, COL_BLOCKS_MOVE); h.hit) { floor = h.pos.y; end = -1; } else if (end < 0) end = r;
        if (b.pos.y < floor - 1.1f) return end; b.vel = d * 2.4f + vec3{0, b.grounded ? -.5f : b.vel.y - GRAVITY * TICK, 0}; char_move(b, w, TICK); if (b.grounded && dot(flat(b.pos - was), d) < .02f) break; }
    return most;
}
static f32 slow_edge(const CollisionWorld& w, vec3 p) { f32 best = 3.f; for (int k = 0; k < 32; k++) best = std::min(best, walk_off(w, p, forward_of((f32)k * TAU / 32.f), best)); return best; }
// What is around one place: per direction where the floor ends, what stands in between, and what the grid thinks.
static void look(vec3 p) {
    NavGrid n; n.build(g_map); const CollisionWorld& w = g_map.world; vec3 back = n.inward(p); std::printf("%.2f %.2f %.2f: edge %.2f, real %.2f, inward %.2f %.2f, cell %d, floor %.2f\n", p.x, p.y, p.z, n.edge(p), slow_edge(w, p), back.x, back.z, n.cell_at(p), n.floor_y(p));
    for (int k = 0; k < 16; k++) { const vec3 d = forward_of((f32)k * TAU / 16.f); f32 end = 9; for (f32 r = .02f; r < 3.f; r += .04f) if (const vec3 q = p + d * r; !w.ray({q.x, p.y + .5f, q.z}, {0, -1, 0}, 1.7f, COL_BLOCKS_MOVE).hit) { end = r; break; } const RayHit a = w.ray(p + vec3{0, .3f, 0}, d, 3.f, COL_BLOCKS_MOVE), b = w.ray(p + vec3{0, .6f, 0}, d, 3.f, COL_BLOCKS_MOVE), c = w.ray(p + vec3{0, 1.f, 0}, d, 3.f, COL_BLOCKS_MOVE); const vec3 q = p + d * std::min(end + .1f, 3.f); const RayHit f = w.ray({q.x, p.y + .5f, q.z}, {0, -1, 0}, 40.f, COL_BLOCKS_MOVE);
        std::printf("   %5.2f %5.2f: floor ends at %.2f, below it %.2f; in the way at .3 %.2f, .6 %.2f, 1.0 %.2f\n", d.x, d.z, end, f.hit ? f.pos.y : -99.f, a.hit ? a.t : 9.f, b.hit ? b.t : 9.f, c.hit ? c.t : 9.f); }
    if (const f32 e = n.edge(p); e < 3.f) { const vec3 at = p - back * e; std::printf("the grid's edge: %.2f %.2f %.2f\n", at.x, at.y, at.z); for (int k = 0; k < 16; k++) { const vec3 q = p - back * ((f32)k * .2f); const RayHit f = w.ray({q.x, p.y + .5f, q.z}, {0, -1, 0}, 40.f, COL_BLOCKS_MOVE); std::printf("   %.2f %.2f: floor %.2f, body fits %d\n", q.x, q.z, f.hit ? f.pos.y : -99.f, char_fits(w, {q.x, p.y + .05f, q.z}, .3f, 1.7f)); } for (int i = 0; i < (int)w.statics.size(); i++) if (const Obb& o = w.statics[(size_t)i]; dist_xz(o.center, at) < std::max(o.half.x, o.half.z) + .3f && std::fabs(o.center.y - p.y) < 1.5f + o.half.y) std::printf("   box %d at %.2f %.2f %.2f, half %.2f %.2f %.2f, turned %.2f\n", i, o.center.x, o.center.y, o.center.z, o.half.x, o.half.y, o.half.z, o.yaw); }
    for (int z = -4; z <= 4; z++) { std::printf("   "); for (int x = -4; x <= 4; x++) { const vec3 q = p + vec3{(f32)x * n.cell, 0, (f32)z * n.cell}; const int c = n.cell_at(q); std::printf("%6.2f/%d", c < 0 || n.height[(size_t)c] == NavGrid::NO_FLOOR ? -99.f : n.height[(size_t)c], c < 0 ? 0 : n.clearance[(size_t)c]); } std::printf("\n"); }
}
static void edges() {
    NavGrid n; n.build(g_map); const CollisionWorld& w = g_map.world; int near = 0, missed = 0, made_up = 0, wrong_way = 0, looked = 0, narrow = 0; f64 sum = 0; int right = 0; for (const vec3& p : places(n, 6000, 9)) {
        const f32 e = std::min(n.edge(p), 3.f); looked++; if (e > 2.9f && looked % 6) continue;
        const f32 real = slow_edge(w, p); if (real > 2.6f && e > 2.6f) continue;
        near++; if (std::fabs(real - e) <= .3f) { sum += std::fabs(real - e); right++; }
        else if (e > real) { if (missed++ < 5) std::printf("  at %.2f %.2f %.2f the edge is %.2f away, the grid says %.2f\n", p.x, p.y, p.z, real, e); }
        else { const vec3 in = n.inward(p), at = p - in * e; narrow++; bool falls = false; for (int k = 0; k < 16 && !falls; k++) for (const f32 back : {.45f, .8f}) if (const vec3 from = at + forward_of((f32)k * TAU / 16.f) * back; char_fits(w, from + vec3{0, .03f, 0}, .3f, 1.7f) && w.ray(from + vec3{0, .4f, 0}, {0, -1, 0}, .8f, COL_BLOCKS_MOVE).hit) for (int q = 0; q < 16 && !falls; q++) falls = walk_off(w, from, forward_of((f32)q * TAU / 16.f), .9f) < .85f; if (!falls) if (made_up++ < 5) std::printf("  at %.2f %.2f %.2f the grid sees an edge %.2f away, but nobody falls there\n", p.x, p.y, p.z, e); }      // the walker passes a narrow gap: is there an edge where the grid says?
        if (e < 1.f && real < 1.f) { const vec3 in = n.inward(p); if (slow_edge(w, p + in * .3f) < real + .1f && slow_edge(w, p + in * .6f) < real + .2f) wrong_way++; }
    }
    std::printf("edges: %d places near one, %d right (%.0f cm off on average), %d through a gap the walker did not find, %d missed, %d where nobody falls, %d where inward() leads nowhere\n", near, right, 100. * sum / std::max(right, 1), narrow - made_up, missed, made_up, wrong_way); CHECK(near > 60, "only %d places near an edge", near); CHECK(missed <= near / 50, "%d of %d missed", missed, near); CHECK(made_up <= near / 25, "%d of %d made up", made_up, near); CHECK(wrong_way <= near / 50, "%d of %d", wrong_way, near);
}

// ---- a wave with two scripted players ----
static struct { std::map<int, int> killed, stood; } g_where;      // by area: how many of them were killed there, how many seconds one of us stood there
static void say_where() {
    auto line = [](const char* what, const std::map<int, int>& m) { int all = 0; for (auto& [z, n] : m) all += n; std::printf("%s", what); std::vector<std::pair<int, int>> v(m.begin(), m.end()); std::sort(v.begin(), v.end(), [](auto& a, auto& b) { return a.second > b.second; }); int below = 0, deck = 0; for (auto& [z, n] : v) { std::printf(" %s %.0f %%,", z < 0 ? "fell" : g_map.area_name((Zone)z), 100. * n / std::max(1, all)); if (z >= 5 && z != 11) below += n; if (z == 4) deck += n; } std::printf(" below %.0f %%, Landing Deck %.0f %%\n", 100. * below / std::max(1, all), 100. * deck / std::max(1, all)); };
    line("killed:", g_where.killed); line("players:", g_where.stood);
}
static void fight(int wave, u64 seed, int players, bool quiet) {
    Match m(seed, players, g_map); m.strict = false; Sim& s = m.s; std::vector<TestBot> bot((size_t)players); for (TestBot& b : bot) b.shopping = false;
    if (wave > 1) { s.wave.number = wave; waves_begin_prep(s, wave, 5.f); } for (int i = 0; i < players; i++) { Player& p = s.players[i]; p.money = 6000; if (wave > 3) { p.weapons[0] = {WeaponId::AssemblyRequired, 1, 0, 30, 240}; p.loadout_seq++; p.plate_hp = 100; p.plates = 2; } }
    const f64 slow = std::getenv("BF_SLOW") ? std::atof(std::getenv("BF_SLOW")) : 0; f64 worst = 0;      // BF_SLOW=2: name every tick that takes longer than two milliseconds, with the numbers of its events
    m.to_fight(); int downs = 0, falls = 0, foes_fell = 0, killed = 0; std::map<int, vec3> last; std::map<int, f32> still; f32 hung = 0; std::set<int> decks; f32 took = 0; vec3 hung_at; std::map<int, bool> gone; int total = 0, done = 0;
    const f64 t0 = cpu_ms(); for (int i = 0; i < 60 * 420 && s.wave.phase == Phase::Fight && s.wave.number == wave; i++) {
        for (int k = 0; k < players; k++) bot[(size_t)k].think(m, k, TICK);
        const f64 t1 = cpu_ms(); m.tick(); took += TICK; const f64 one = cpu_ms() - t1; worst = std::max(worst, one);
        if (slow > 0 && one > slow) { std::printf("   %.1f ms at %.2f s, %d alive:", one, took, s.wave.alive); for (const SimEvent& e : m.last) std::printf(" %d", (int)e.type); std::puts(""); }
        for (const SimEvent& e : m.last) { downs += e.type == Ev::PlayerDown; if (e.type == Ev::Kill) for (const Enemy& q : s.enemies) if (q.id == (u16)e.b && q.team == TEAM_LIQUIDATORS) { killed++; foes_fell += q.pos.y < g_map.card.lost_y; g_where.killed[q.pos.y < g_map.card.lost_y ? -1 : (int)g_map.zone_at(q.pos)]++; } }
        if (i % 60 == 0) for (int k = 0; k < players; k++) if (s.players[k].can_fight()) g_where.stood[(int)g_map.zone_at(s.players[k].body.pos)]++;
        for (int k = 0; k < players; k++) { const bool g = fall_gone(s, k) > 0; if (g && !gone[k]) falls++; gone[k] = g; if (s.players[k].alive()) decks.insert(s.players[k].body.pos.y < -3 ? 0 : 1); }
        total = std::max(total, s.wave.total); if (s.wave.phase == Phase::Fight) done = s.wave.killed; if (i % 30 == 0) for (const Enemy& e : s.enemies) if (e.hostile() && !is_vehicle(e.type) && e.state != EState::Fire && e.state != EState::Aim) { f32& t = still[e.id]; t = dist(last[e.id], e.pos) < .4f ? t + .5f : 0; last[e.id] = e.pos; if (t > hung) { hung = t; hung_at = e.pos; } }
    }
    const bool won = s.wave.phase != Phase::Fight && s.wave.phase != Phase::Defeat;
    if (!quiet || !won) std::printf("wave %2d seed %llu: %s after %.0f s, %d of %d down (%d of them fell), %d times a player on the floor, %d falls of players, decks used %d, longest wait of an enemy %.0f s at %.0f %.0f %.0f, %d brought in again, nearest entry %.0f m, %.2f ms a tick, %.1f at worst\n", wave, (unsigned long long)seed, won ? "won" : s.wave.phase == Phase::Defeat ? "LOST" : "NOT OVER", took, done, total, foes_fell, downs, falls, (int)decks.size(), hung, hung_at.x, hung_at.y, hung_at.z, pv(s).rescued, pv(s).closest_spawn, (cpu_ms() - t0) / (took / TICK), worst);
    if (!won && s.wave.phase == Phase::Fight) for (const Enemy& e : s.enemies) if (e.hostile()) std::printf("   still there: %s at %.1f %.1f %.1f state %d hp %.0f\n", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z, (int)e.state, e.hp);
    CHECK(won || wave > 3, "wave %d", wave); (void)killed;
}
// ---- both decks on foot ----
// Somebody who only walks: along the way the grid knows, with the legs of a real player.
struct Walker {
    std::vector<vec3> way; f32 t = 0, stuck = 0; vec3 before;
    bool step(Match& m, int me, vec3 to) {
        Sim& s = m.s; const Player& p = s.players[me]; PlayerCmd c; if (dist_xz(p.body.pos, to) < .45f && std::fabs(p.body.pos.y - to.y) < 1.f) { way.clear(); t = 0; m.cmd[me] = PlayerCmd{}; m.cmd[me].yaw = p.yaw; return true; }
        if ((t -= TICK) <= 0) { t = .7f; way.clear(); s.nav->path(p.body.pos, to, .4f, way); } while (!way.empty() && dist_xz(p.body.pos, way.front()) < .3f) way.erase(way.begin());
        const vec3 at = way.empty() ? to : way.front(), d = normalize(flat(at - p.body.pos)); c.yaw = yaw_from_dir(d); c.move_y = 1; c.down = BTN_SPRINT; if (stuck = dist_xz(before, p.body.pos) < .01f ? stuck + TICK : 0.f; stuck > .5f) { c.pressed = c.down = BTN_JUMP; stuck = 0; t = 0; } before = p.body.pos; m.cmd[me] = c; return false;
    }
};
static void walk() {
    Match m(3, 1, g_map); m.strict = false; Sim& s = m.s; Walker w; std::vector<std::pair<std::string, vec3>> goals; f32 took = 0, most = 0; int fell = 0, there = 0; std::set<int> areas;
    for (int deck = 0; deck < 2; deck++) { int n = 0; for (const Marker& k : g_map.markers) if ((k.kind == "patrol" && n++ % 2 == 0) || k.kind == "breaker" || k.kind == "enemy_spawn") { const vec3 at = s.nav->nearest(k.kind == "breaker" ? k.pos + forward_of(k.yaw) * .95f - vec3{0, 1.2f, 0} : k.pos, .4f); if ((at.y < -3.f) == (deck == 0)) goals.push_back({k.kind + " " + k.name, at}); } }
    s.wave.timer = 1e6f; for (const auto& [name, at] : goals) {
        w = Walker{}; const f32 l = way_length(*s.nav, s.nav->nearest(s.players[0].body.pos, .4f), at); const f32 limit = l / SPEED_SPRINT * 1.6f + 6.f; f32 t = 0; bool ok = false; while (t < limit && !ok) { ok = w.step(m, 0, at); m.tick(); s.wave.timer = 1e6f; s.players[0].stamina = 1; t += TICK; if (fall_gone(s, 0) > 0) { fell++; m.until([&] { return fall_gone(s, 0) <= 0; }, 5.f); s.players[0].health = 100; break; } areas.insert((int)g_map.zone_at(s.players[0].body.pos)); }
        CHECK(ok, "%s at %.1f %.1f %.1f: not there after %.0f s, stands at %.1f %.1f %.1f", name.c_str(), at.x, at.y, at.z, t, s.players[0].body.pos.x, s.players[0].body.pos.y, s.players[0].body.pos.z); there += ok; took += t; most = std::max(most, t); if (!ok) m.put(0, at + vec3{0, .02f, 0}, 0);
    }
    std::printf("walk: %d of %d places reached on foot in %.0f s, the longest way %.0f s, fell %d times, %d areas seen\n", there, (int)goals.size(), took, most, fell, (int)areas.size()); CHECK(fell == 0, "fell %d times", fell); CHECK(areas.size() >= 10, "only %d areas", (int)areas.size());
}

// ---- over the edge and back ----
static vec3 at_edge(const NavGrid& n, f32 y, vec3& out, u64 seed) { vec3 best{}; for (const vec3& p : places(n, 4000, seed)) if (std::fabs(p.y - y) < .5f) if (const f32 e = n.edge(p); e > .5f && e < 1.f && length2(n.inward(p)) > .5f && walk_off(g_map.world, p + n.inward(p) * 1.6f, n.inward(p) * -1.f, 4.f) < 3.5f) { best = p; out = n.inward(p) * -1.f; break; } return best; }
static void falls() {
    int back = 0, dead = 0, across = 0; for (int k = 0; k < 6; k++) {
        Match m(20 + k, 2, g_map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); vec3 out; const vec3 at = at_edge(*s.nav, k % 2 ? -6.f : 0.f, out, 40 + k); if (length2(out) < .5f) { CHECK(false, "no edge on deck %d", k % 2); continue; }
        Player& p = s.players[0]; m.put(1, s.nav->nearest(marker_at("player_spawn"), .4f), 0); m.put(0, at - out * 1.6f, yaw_from_dir(out)); m.run(1.2f); p.health = 100; p.spawn_protect = 0; const int money = p.money;
        m.cmd[0].move_y = 1; m.cmd[0].down = BTN_SPRINT; const bool over = m.until([&] { return fall_gone(s, 0) > 0; }, 6.f); const f32 low = p.body.pos.y; m.cmd[0] = PlayerCmd{}; f32 gone = 0; while (fall_gone(s, 0) > 0 && gone < 6.f) { m.tick(); gone += TICK; } m.run(.3f);
        CHECK(over && low < g_map.card.lost_y, "run over the edge at %.1f %.1f %.1f: %d, down to %.1f", at.x, at.y, at.z, over, low); CHECK(std::fabs(gone - 2.5f) < .3f, "back after %.2f s", gone); CHECK(p.alive() && p.health > 30.f && p.health < 60.f && p.money == money, "health %.0f, money %d of %d", p.health, p.money, money); CHECK(s.nav->edge(p.body.pos) > .8f && dist_xz(p.body.pos, at) < 12.f && on_main(*s.nav, p.body.pos, .4f), "back at %.1f %.1f %.1f, fell at %.1f %.1f %.1f", p.body.pos.x, p.body.pos.y, p.body.pos.z, at.x, at.y, at.z); back += p.alive();
        p.health = 40; p.spawn_protect = 0; p.body.pos = at + out * 2.f; p.body.pos.y = g_map.card.lost_y - .5f; p.body.grounded = false; m.tick(); m.run(3.f); CHECK(p.stance == Stance::Downed, "with 40 health a fall puts him on the floor: %.0f, stance %d", p.health, (int)p.stance);
        // An enemy at an edge, a hard push
        Enemy* e = m.foe(EnemyType::Assault, at, yaw_from_dir(out)); if (!e) { CHECK(false, "no enemy"); continue; } const u16 id = e->id; const int kills = (int)s.players[1].kills, had = s.wave.killed; m.run(.2f); if (Enemy* q = enemy_by_id(s, id)) shove_enemy(s, *q, out * 8.f, 1);
        const bool died = m.until([&] { const Enemy* q = enemy_by_id(s, id); return !q || !q->alive(); }, 5.f); if (const Enemy* q = enemy_by_id(s, id); !died && q && dist(q->pos, at) > 1.8f && on_main(*s.nav, q->pos, .4f)) { across++; continue; }      // he flew over a gap and landed on the next tray
        CHECK(died && s.wave.killed == had + 1 && (int)s.players[1].kills == kills + 1, "pushed over the edge at %.1f %.1f %.1f: dead %d, counted %d, kills %d", at.x, at.y, at.z, died, s.wave.killed - had, (int)s.players[1].kills - kills); dead += died;
        for (const Pickup& c : s.pickups) if (c.kind == PickupKind::Cash) CHECK(on_main(*s.nav, c.pos, .4f) && dist_xz(c.pos, at) < 5.f, "his money lies at %.1f %.1f %.1f", c.pos.x, c.pos.y, c.pos.z);
    }
    std::printf("falls: %d of 6 players came back, %d of 6 enemies pushed over the edge died and counted, %d flew across a gap\n", back, dead, across); CHECK(dead >= 4, "only %d", dead);
}

// ---- pallets and pods ----
// As long as the map has no blocks: its pallets and pods on the upper deck, which stand there as fixed boxes, become some here.
static MapData with_blocks() {
    MapData d = g_map; if (!d.blocks.empty()) return d;
    std::vector<Obb> rest; auto is = [](const Obb& b, f32 w, f32 h, f32 l) { return std::fabs(b.half.x * 2 - w) < .06f && std::fabs(b.half.y * 2 - h) < .06f && std::fabs(b.half.z * 2 - l) < .06f && std::fabs(b.center.y - b.half.y) < .1f && b.center.z > 12.f; };
    for (const Obb& o : d.world.statics) { const char* kind = is(o, 1.2f, 1.25f, 1.f) ? "pallet" : is(o, 1.2f, 1.9f, 1.f) ? "pallet_high" : is(o, 2.2f, 1.5f, 1.3f) ? "pod" : nullptr; if (!kind) { rest.push_back(o); continue; } MapBlock b; b.name = kind; b.box = o; b.box.surface = Surface::Cardboard; d.blocks.push_back(b); }
    d.world.statics.swap(rest); d.world.accel.reset(); d.world.build(); return d;
}
static void blocks() {
    const MapData map = with_blocks(); Match m(5, 1, map); m.strict = false; Sim& s = m.s; const NavGrid& n = *s.nav; Sim guest; sim_init(guest, map, 5, false); int over = 0, shut_way = 0; f64 ms = 0; int turned = 0;
    CHECK(map.world.statics.size() + map.blocks.size() == s.world.statics.size(), "%zu fixed boxes in the match, %zu in the map, %zu blocks", s.world.statics.size(), map.world.statics.size(), map.blocks.size());
    for (int i = 0; i < (int)map.blocks.size(); i++) {
        const Obb b = map.blocks[(size_t)i].box; const vec3 top{b.center.x, b.center.y + b.half.y + 1.f, b.center.z}; const vec3 side = right_of(b.yaw) * (b.half.x + .6f), from = b.center + side - vec3{0, b.half.y - .5f, 0}, to = b.center - side - vec3{0, b.half.y - .5f, 0}; const bool lone = !map.world.ray(from, normalize(to - from), dist(from, to), COL_BLOCKS_MOVE).hit;
        auto hit = [&](const Sim& w) { return w.world.ray(from, normalize(to - from), dist(from, to), COL_BLOCKS_MOVE).hit; }; auto stands = [&] { return n.walkable({b.center.x, b.center.y - b.half.y + .05f, b.center.z}, .3f); };
        CHECK(block_state(s, i) == BLOCK_SHUT && hit(s) && hit(guest) && s.world.ray(top, {0, -1, 0}, 1.5f, 0).hit, "block %d is there", i); CHECK(!stands(), "block %d: one can walk through it", i); const int cell = n.cell_at({b.center.x, b.center.y - b.half.y + .1f, b.center.z}); shut_way += cell >= 0;
        const f64 t0 = cpu_ms(); const bool did = block_set(s, i, BLOCK_OPEN); ms += cpu_ms() - t0; turned++; CHECK(did && block_state(s, i) == BLOCK_OPEN, "block %d flat", i); if (lone) CHECK(!hit(s), "block %d is still in the way of a ray", i); if (cell >= 0 && lone) CHECK(stands(), "block %d is flat, but nobody may walk there", i); over += stands();
        for (int k = 0; k < 16; k++) guest.map_state[k] = s.map_state[k]; blocks_tick(guest); if (lone) CHECK(!hit(guest), "block %d on the guest's machine", i);
    }
    // Back again, in any order: the grid must be the one from before
    NavGrid fresh; { Match k(5, 1, map); fresh = *k.s.nav; } for (int i = (int)map.blocks.size() - 1; i >= 0; i -= 2) CHECK(block_set(s, i, BLOCK_SHUT), "block %d up again", i); for (int i = (int)map.blocks.size() - 2; i >= 0; i -= 2) CHECK(block_set(s, i, BLOCK_SHUT), "block %d up again", i);
    int differs = 0; for (int c = 0; c < n.cells(); c++) differs += n.clearance[(size_t)c] != fresh.clearance[(size_t)c]; CHECK(differs == 0, "%d cells differ after all blocks went and came back", differs);
    const vec3 in{map.blocks[0].box.center.x, map.blocks[0].box.center.y - map.blocks[0].box.half.y, map.blocks[0].box.center.z}; block_set(s, 0, BLOCK_OPEN); m.put(0, in + vec3{0, .02f, 0}, 0); CHECK(!block_set(s, 0, BLOCK_SHUT), "it closed around a player"); m.put(0, s.nav->nearest(marker_at("player_spawn"), .4f), 0); CHECK(block_set(s, 0, BLOCK_SHUT), "it closes when he is gone");
    std::printf("blocks: %d of them (%s), %d with a floor of the grid under them, %d free to walk when flat, %.0f microseconds for one\n", (int)map.blocks.size(), g_map.blocks.empty() ? "made for the test" : "of the map", shut_way, over, ms * 1000. / std::max(turned, 1));
}

// ---- what comes from above, and the power ----
static void sky() {
    Match m(6, 1, g_map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); Player& p = s.players[0]; int yes = 0, no = 0; const std::pair<vec3, bool> spots[] = {{{0, 0, 30}, true}, {{0, -6, 10}, false}, {s.nav->nearest(marker_at("player_spawn"), .4f), false}};
    for (const auto& [at, open] : spots) for (const CallinId id : {CallinId::Mortar, CallinId::Airstrike, CallinId::Gunship}) {
        const vec3 q = s.nav->nearest(at, .4f); m.put(0, q + vec3{0, .02f, 0}, 0); s.wave.elapsed = 5; p.callins[0] = id; Request r; r.kind = Request::CallIn; r.arg = 0; r.pos = q; r.dir = {0, 0, 1}; const bool ok = sim_request(s, 0, r); (ok ? yes : no)++;
        CHECK(ok == open && (p.callins[0] == CallinId::None) == open, "%s at %.0f %.0f %.0f: %s, slot %s", CALLINS[(int)id].name, q.x, q.y, q.z, ok ? "comes" : "refused", p.callins[0] == CallinId::None ? "empty" : "kept"); for (int i = 0; i < 4; i++) s.callins[i] = ActiveCallin{}; s.events.clear();
    }
    std::printf("from above: %d allowed, %d refused and kept\n", yes, no);
    int all = 0; for (int c = 0; c < CIRCUITS; c++) {
        std::vector<vec3> lit; for (const Marker& k : g_map.markers) if (k.kind == "patrol" && g_map.circuit_of(g_map.zone_at(k.pos), k.pos.y) == c) lit.push_back(k.pos); all += (int)lit.size(); if (lit.empty()) continue;
        for (int i = 0; i < CIRCUITS; i++) if (s.circuits[i].state != CircuitState::On) power_on(s, i, -1); m.run(4.f); f32 on = 0, off = 0; for (const vec3 q : lit) on += zone_light_level(s, q); power_off(s, c, false); m.run(.2f); const f32 soon = power_level(s, c); m.run(5.f); for (const vec3 q : lit) off += zone_light_level(s, q);
        CHECK(on > off + .2f * (f32)lit.size(), "circuit %d: light %.2f with power, %.2f without", c, on / (f32)lit.size(), off / (f32)lit.size()); CHECK(power_level(s, c) < .01f && soon < 1.f, "circuit %d: %.2f after .2 s, %.2f after 5 s", c, soon, power_level(s, c));
        std::printf("circuit %d: light %.2f with power, %.2f without, %d places\n", c, on / (f32)lit.size(), off / (f32)lit.size(), (int)lit.size());
    }
    CHECK(all > 20, "%d places", all);
}

// ---- helicopters, drones, the tank ----
static void machines() {
    for (int k = 0; k < 4; k++) {
        Match m(60 + k, 2, g_map); m.strict = false; Sim& s = m.s; s.wave.number = 9; m.to_fight(); empty_fight(s); s.wave.number = 9; const vec3 home = s.nav->nearest(k % 2 ? vec3{0, -6, 10} : marker_at("player_spawn"), .4f); m.put(0, home + vec3{0, .02f, 0}, 0); m.put(1, home + vec3{0, .02f, 0}, 0);
        for (Player& p : s.players) p.spawn_protect = 1e6f; Enemy* e = vehicle_enter(s, EnemyType::AttackHeli, 1.f); CHECK(e, "no helicopter comes"); if (!e) continue; const u16 id = e->id; f32 arrive = -1, t = 0, near = 1e9f; vec3 spot; int shots = 0; f32 inside = 0;
        for (; t < 45.f; t += TICK) { m.tick(); for (Player& p : s.players) { p.health = 100; } shots += m.events(Ev::EnemyShot); const Enemy* q = enemy_by_id(s, id); if (!q) break; for (const Marker& a : g_map.markers) if (a.kind == "air_spot") if (const f32 d = dist(a.pos, q->pos); d < near) { near = d; spot = a.pos; } if (near < 2.f && arrive < 0) arrive = t; if (s.world.ray(q->pos + vec3{0, .3f, 0}, {0, 1, 0}, 2.f, COL_BLOCKS_BULLETS).hit) inside += TICK; }
        Enemy* q = enemy_by_id(s, id); CHECK(q && arrive > 0, "it never got to a marked place, %.1f m was the nearest", near); if (!q) continue; std::printf("helicopter %d: at the place %.0f %.0f %.0f after %.0f s, %d shots in 45 s, %.1f s with something solid right over it\n", k, spot.x, spot.y, spot.z, arrive, shots, inside); CHECK(inside < 2.f, "%.1f s in a deck", inside);
        const int had = s.wave.killed; sim_hurt_enemy(s, *q, 1e6f, HIT_BODY, enemy_center(*q), {0, 0, 1}, 0, WeaponId::Clearance, (u8)Hurt::Blast); f32 low = 0, down = 0; bool scraped = false; for (; down < 40.f; down += TICK) { m.tick(); const Enemy* r = enemy_by_id(s, id); if (!r) break; low = std::min(low, r->pos.y); scraped |= s.world.ray(r->pos + vec3{0, 1.2f, 0}, {0, -1, 0}, 1.4f, COL_BLOCKS_BULLETS).hit; }
        int cash = 0; for (const Pickup& c : s.pickups) if (c.kind == PickupKind::Cash) { cash += c.amount; CHECK(dist_xz(s.nav->nearest(c.pos, .36f), c.pos) < 1.05f /* near enough to pick it up */ && std::fabs(s.nav->nearest(c.pos, .36f).y - c.pos.y) < .9f, "money at %.1f %.1f %.1f, the nearest place to stand is %.1f %.1f %.1f, he can stand there %d, floor of the grid %.2f", c.pos.x, c.pos.y, c.pos.z, s.nav->nearest(c.pos, .36f).x, s.nav->nearest(c.pos, .36f).y, s.nav->nearest(c.pos, .36f).z, (int)char_fits(s.world, c.pos + vec3{0, .05f, 0}, .32f, 1.8f), s.nav->floor_y(c.pos)); } CHECK(!enemy_by_id(s, id) && low < g_map.card.lost_y - 10.f && s.wave.killed == had + 1 && vehicles_left(s) == 0, "shot down: still there %d, lowest %.0f, counted %d", enemy_by_id(s, id) != nullptr, low, s.wave.killed - had); CHECK(cash > 0, "no money from it"); std::printf("   shot down: gone after %.0f s, lowest %.0f m, money %d, touched a deck on the way %s\n", down, low, cash, scraped ? "yes" : "no");
    }
    int came = 0, total = 0; f32 slow = 0; for (const Marker& k : g_map.markers) if (k.kind == "drone_spawn") {
        Match m(80 + total, 1, g_map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); const vec3 home = s.nav->nearest(marker_at("player_spawn"), .4f); m.put(0, home + vec3{0, .02f, 0}, 0); Enemy* e = m.foe(EnemyType::Drone, k.pos); if (!e) continue; air_start(s, *e); const u16 id = e->id; total++; f32 t = 0; bool there = false; int shots = 0; for (; t < 60.f && !there; t += TICK) { m.tick(); s.players[0].health = 100; shots += m.events(Ev::EnemyShot); const Enemy* q = enemy_by_id(s, id); if (!q) break; there = shots > 0 || (dist(q->pos, home) < 12.f && sim_sight(s, q->pos, home + vec3{0, 1.2f, 0})); }
        CHECK(there, "the drone from %.0f %.0f %.0f does not find the player in 60 s", k.pos.x, k.pos.y, k.pos.z); came += there; slow = std::max(slow, t);
    }
    std::printf("drones: %d of %d came to the player, the slowest after %.0f s\n", came, total, slow);
}
// The big lighter: it comes over the sea with the tank in it, lets the ramp down, waits until the tank is on the deck and flies off.
static void ship() {
    MapData map = with_blocks(); if (map.find("tank_ship").empty()) { Marker k; k.kind = "tank_ship"; k.name = "stern"; k.pos = {0, 0, 47}; k.yaw = 0; map.markers.push_back(k); } const vec3 dock = map.find("tank_ship")[0]->pos;
    for (int k = 0; k < 3; k++) {                           // 0: it rolls off. 1: it dies on the ramp. 2: a second one comes while the first lighter is still here
        Match m(200 + k, 2, map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); s.wave.number = 15; const vec3 home = s.nav->nearest(marker_at("player_spawn"), .4f); m.put(0, home + vec3{0, .02f, 0}, 0); m.put(1, home + vec3{0, .02f, 0}, 0);
        CHECK(!tank_ship(s).here, "a lighter without a tank"); Enemy* e = vehicle_enter(s, EnemyType::Tank, 1.f); CHECK(e, "no tank comes"); if (!e) return; const u16 id = e->id; const f32 hp = e->hp; f32 down = -1, off = -1, gone = -1, near = 1e9f, fast = 0, t = 0; int boxes = 0; bool early = false, seen = true; vec3 last = tank_ship(s).pos, was = e->pos; auto guest = std::make_unique<Sim>(); guest->map = s.map; bool same = true;
        for (; t < 60.f; t += TICK) {
            m.tick(); for (Player& p : s.players) { p.health = 100; p.spawn_protect = 1; } Enemy* q = enemy_by_id(s, id); const TankShip a = tank_ship(s); if (!q) break; if (k == 2 && t > 5.f && t < 5.f + TICK) { const Enemy* two = vehicle_enter(s, EnemyType::Tank, 1.f); CHECK(two && dist_xz(two->pos, dock) < 9.f, "the second tank does not come in on the deck"); }
            if (a.here) { fast = std::max(fast, dist(a.pos, last) / TICK); last = a.pos; near = std::min(near, dist(a.pos, dock)); boxes = std::max(boxes, (int)std::count_if(s.world.dynamics.begin(), s.world.dynamics.end(), [](const Obb& b) { return b.user == 3900u; })); }
            guest->tick = s.tick; std::copy(std::begin(s.map_state), std::end(s.map_state), std::begin(guest->map_state)); const TankShip g = tank_ship(*guest); same &= g.here == a.here && dist(g.pos, a.pos) < 1e-4f && g.ramp == a.ramp;      // a guest knows only the clock and these numbers
            if (a.ramp < 1.f && off < 0) { if (std::fabs(t - 6.f) < TICK * .5f || std::fabs(t - 14.5f) < TICK * .5f) { sim_explode(s, q->pos + vec3{0, 1.f, 0}, 6.f, 900.f, 0, (u8)Boom::Rocket); m.count.clear(); } early |= q->hp < hp || q->shot_seq != 0; } else if (down < 0) down = t;
            if (k == 1 && down > 0 && t > down + 1.f && q->alive()) { CHECK(q->pos.z > dock.z, "it is on the deck already"); sim_hurt_enemy(s, *q, 1e6f, HIT_BODY, enemy_center(*q), {0, 0, 1}, 0, WeaponId::Clearance, (u8)Hurt::Blast); }
            if (off < 0 && down > 0 && q->pos.z < dock.z - 3.75f) off = t; if (down > 0 && dist(q->pos, was) > 6.f * TICK) seen = false; was = q->pos; if (gone < 0 && t > 20.f && !a.here) gone = t; }
        CHECK(!early, "hurt or firing in the shut lighter"); CHECK(near < .01f && fast < 40.f && boxes >= 8, "lighter %d: comes to %.2f m, %.0f m/s, %d walls", k, near, fast, boxes); CHECK(seen, "the tank jumps"); CHECK(same, "a guest sees another lighter");
        std::printf("lighter %d: ramp down after %.1f s, tank on the deck after %.1f s, gone after %.1f s, %.0f m/s at most\n", k, down, off, gone, fast);
        if (k == 1) { CHECK(gone < 0 && tank_ship(s).docked, "it flies off with a wreck on it"); for (Enemy& w : s.enemies) if (w.type == EnemyType::Tank) w = Enemy{}; m.run(15.f); CHECK(!tank_ship(s).here && !s.map_state[12] && !s.map_state[13], "it stays without a wreck"); }
        else CHECK(down > 15.f && down < 17.5f && off > down && off < down + 12.f && gone > off && gone < off + 15.f && !s.map_state[12] && !s.map_state[13], "times of lighter %d", k);
    }
}
static void tank() {
    const MapData map = with_blocks(); for (int k = 0; k < 2; k++) {
        Match m(90 + k, 2, map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); s.wave.number = 15; const vec3 home = s.nav->nearest(marker_at("player_spawn"), .4f); m.put(0, home + vec3{0, .02f, 0}, 0); m.put(1, home + vec3{0, .02f, 0}, 0); std::printf("tank: %d stops, floor at %.1f, comes in at %.0f %.0f\n", (int)pv(s).tank.posts.size(), pv(s).tank.y, pv(s).tank.gates.empty() ? 0.f : pv(s).tank.gates[0].x, pv(s).tank.gates.empty() ? 0.f : pv(s).tank.gates[0].z);
        Enemy* e = vehicle_enter(s, EnemyType::Tank, 1.f); CHECK(e, "no tank comes"); if (!e) return; const u16 id = e->id; std::set<int> stops; f32 way = 0, off = 0; int shells = 0, flat_ = 0; vec3 last = e->pos; if (k == 1) for (int i = 0; i < 4; i++) m.foe(EnemyType::Assault, s.nav->nearest(e->pos + vec3{(f32)i - 1.5f, 0, -8.f}, .4f));
        f32 in_wall = 0; for (f32 t = 0; t < 120.f; t += TICK) { m.tick(); for (Player& p : s.players) { p.health = 100; p.spawn_protect = 1; } const Enemy* q = enemy_by_id(s, id); if (!q) break; { const TankShip in = tank_ship(s); if (in.here && q->pos.z > in.pos.z - 4.f) { last = q->pos; continue; } } /* still in the lighter that brings it: ship() looks at that */ way += dist(last, q->pos); last = q->pos; for (int i = 0; i < (int)pv(s).tank.posts.size(); i++) if (dist_xz(pv(s).tank.posts[(size_t)i].pos, q->pos) < 1.2f) stops.insert(i); const vec3 f = forward_of(q->yaw), r = right_of(q->yaw); bool solid = false; for (const f32 a : {-1.f, 1.f}) for (const f32 b : {-1.f, 0.f, 1.f}) { const vec3 c = q->pos + r * (a * 1.5f) + f * (b * 3.f); if (!s.world.ray(c + vec3{0, .8f, 0}, {0, -1, 0}, 1.4f, COL_BLOCKS_MOVE).hit) off += TICK / 6.f; solid |= s.world.blocked(q->pos + vec3{0, 1.2f, 0}, c + vec3{0, 1.2f, 0}, COL_BLOCKS_MOVE) && m.count[(int)Ev::Impact] >= 0; } in_wall += solid ? TICK : 0; }
        for (int i = 0; i < (int)map.blocks.size(); i++) flat_ += block_state(s, i) == BLOCK_OPEN; for (const auto& [ev, n] : m.count) if (ev == (int)Ev::Explosion) shells = n;
        const Enemy* q = enemy_by_id(s, id); CHECK(q, "it is gone"); std::printf("   in 120 s %.0f m driven, %d stops used, %d blocks rolled flat, %d explosions, %.1f s with a corner over nothing, %.1f s with something solid inside it\n", way, (int)stops.size(), flat_, shells, off, in_wall); CHECK(way > 15.f && stops.size() >= 2 && off < .5f && in_wall < 3.f, "tank run %d", k); if (!q) continue;
        const int had = s.wave.killed; sim_hurt_enemy(s, *enemy_by_id(s, id), 1e6f, HIT_BODY, enemy_center(*q), {0, 0, 1}, 0, WeaponId::Clearance, (u8)Hurt::Blast); m.run(8.f); CHECK(s.wave.killed == had + 1 && vehicles_left(s) == 0, "destroyed: counted %d", s.wave.killed - had);
    }
}
int main(int argc, char** argv) {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); g_there = map_load("carrier", g_map); if (!g_there) { std::puts("carrier: no map file, nothing to test"); return 0; }
    const std::string part = argc > 1 ? argv[1] : ""; auto on = [&](const char* n) { return part.empty() || part == n; };
    if (on("grid")) grid();
    if (on("edges")) edges();
    if (part == "look" && argc > 4) { look({(f32)std::atof(argv[2]), (f32)std::atof(argv[3]), (f32)std::atof(argv[4])}); return 0; }
    if (part == "views") {      // what one sees from the places of the helicopters
        Match m(1, 1, g_map); Sim& s = m.s; for (const AirSpot& a : pv(s).air) { int up = 0, low = 0, ups = 0, lows = 0; for (int c = 0; c < s.nav->cells(); c += 13) if (s.nav->clearance[(size_t)c] > 1) { const vec3 p = s.nav->middle(c); const bool see = dist(p, a.pos) < 60.f && sim_sight(s, a.pos + vec3{0, .8f, 0}, p + vec3{0, 1.1f, 0}); (p.y < -3 ? low : up) += see; (p.y < -3 ? lows : ups)++; } std::printf("%6.1f %5.1f %6.1f: view %.2f, men %d, sees %4.1f %% of the upper deck, %4.1f %% of the lower\n", a.pos.x, a.pos.y, a.pos.z, a.view, a.men, 100. * up / ups, 100. * low / lows); } return 0; }
    if (part == "lot") { static MapData with; with = with_blocks(); std::printf("%d blocks\n", (int)with.blocks.size()); Match m(1, 1, with); const TankLot& l = pv(m.s).tank; for (int z = argc > 2 ? std::atoi(argv[2]) : 8; z < 50; z++) { std::printf("%4d ", z); for (int x = -34; x < 34; x++) { const int c = ((int)std::floor((f32)z - l.lo.z)) * l.w + (int)std::floor((f32)x - l.lo.x); const f32 k = l.room[(size_t)c]; std::printf("%c", k <= 0 ? '#' : k < 1.f ? '1' : k < 1.8f ? '2' : k < 2.1f ? '3' : k < 3.6f ? '4' : '.'); } std::printf("\n"); } return 0; }
    if (part == "drone") { for (const Marker& k : g_map.markers) if (k.kind == "drone_spawn") { Match m(80, 1, g_map); m.strict = false; Sim& s = m.s; m.to_fight(); empty_fight(s); const vec3 home = s.nav->nearest(marker_at("player_spawn"), .4f); m.put(0, home + vec3{0, .02f, 0}, 0); Enemy* e = m.foe(EnemyType::Drone, k.pos); air_start(s, *e); const u16 id = e->id; std::printf("from %.0f %.0f %.0f, %d points\n", k.pos.x, k.pos.y, k.pos.z, (int)pv(s).mh[enemy_index(s, *e)].way.size()); for (int i = 0; i < 24; i++) { m.run(1.f); s.players[0].health = 100; const Enemy* q = enemy_by_id(s, id); if (!q) { std::printf("  gone\n"); break; } std::printf("  %2d s: %.1f %.1f %.1f step %d\n", i + 1, q->pos.x, q->pos.y, q->pos.z, pv(s).mh[enemy_index(s, *q)].step); } } return 0; }
    if (on("walk")) walk();
    if (on("falls")) falls();
    if (on("blocks")) blocks();
    if (on("sky")) sky();
    if (on("machines")) machines();
    if (on("tank")) tank();
    if (on("ship")) ship();
    if (part == "waves") { for (int w = 1; w <= 20; w++) fight(w, argc > 2 ? (u64)std::atoi(argv[2]) : 1, argc > 3 ? std::atoi(argv[3]) : 2, false); say_where(); }
    if (part == "fight") { fight(argc > 2 ? std::atoi(argv[2]) : 1, argc > 3 ? (u64)std::atoi(argv[3]) : 1, argc > 4 ? std::atoi(argv[4]) : 2, false); say_where(); } else if (part.empty()) for (u64 seed = 1; seed <= 2; seed++) fight(1, seed, 2, false);
    return finish("carrier");
}
