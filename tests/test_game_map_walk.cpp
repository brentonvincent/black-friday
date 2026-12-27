// Walks a map with real bodies (docs/briefs/maps_engine.md, section 11): four people run errands all over it, over stairs and ladders, alone in a break; then somebody runs and jumps over every edge one can fall off and has to come back.
//   test_game_map_walk <map> [seconds = 600] [seed = 1]        tools/check_map.sh calls it. Without a renderer, a few seconds
#include "game/climber.h"
#include "game/falls.h"
#include "game/map.h"
#include "game/rules.h"
#include <cstdio>
#include <cstdlib>
#include <map>
using namespace bf;
static int g_fail = 0;
static void say(bool ok, const char* what, const std::string& text) { g_fail += !ok; std::printf("  %s %-22s %s\n", ok ? "ok  " : "FAIL", what, text.c_str()); }
struct Match {
    Sim s; PlayerCmd cmd[SIM_PLAYERS];
    Match(const MapData& m, u64 seed, int players) { sim_init(s, m, seed, true); for (int i = 0; i < players; i++) sim_add_player(s, "ABCD" + i); sim_start(s); }
    void tick() {
        s.wave.phase = Phase::Prep; s.wave.timer = 1e4f; for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) player_tick(s, i, cmd[i], TICK);
        std::vector<HitClaim> c; c.swap(s.claims); sim_apply_claims(s, c); std::vector<OutRequest> o; o.swap(sim_outbox(s)); for (auto& q : o) sim_request(s, q.pid, q.r);
        sim_tick(s, TICK); s.events.clear(); for (auto& k : cmd) k.pressed = 0;
    }
    void put(int i, vec3 p, f32 yaw) { Player& q = s.players[i]; q.body.pos = p; q.body.vel = {}; q.yaw = yaw; cmd[i].yaw = yaw; }
};
struct Walker {                                             // somebody who knows the way and is in no hurry to look around
    vec3 goal; std::vector<vec3> way; size_t k = 0; f32 fresh = 0, t = 0, yaw = 0; Climber climb; bool sprint = true;
    void think(Match& g, int i, Rng& r) {
        Sim& s = g.s; const Player& p = s.players[i]; PlayerCmd& c = g.cmd[i]; c.move_x = c.move_y = 0; c.down = 0; const vec3 at = p.body.pos; vec3 to = goal; t += TICK; fresh -= TICK;
        if (climb.busy() && climb.go(s, p, yaw, TICK)) {
            if (climb.act == Climber::Stick) { turn(climb.look, 6); c.move_y = climb.stick; c.down |= climb.keys; c.yaw = yaw; c.pitch = climb.tilt; return; }
            if (climb.act == Climber::Push) { turn(climb.look, 6); steer(c, climb.push, .9f); c.yaw = yaw; c.pitch = 0; return; }
            to = climb.goal;
        }
        if (fresh <= 0) { fresh = .5f; way.clear(); k = 0; s.nav->path(at, to, .42f, way); if (!climb.busy()) { f32 l = 0; for (size_t q = 1; q < way.size(); q++) l += dist(way[q - 1], way[q]); climb.choose(s, p, goal, way.empty() ? 1e4f : l, r); } }
        while (k + 1 < way.size() && dist_xz(way[k], at) < .5f) k++;
        if (way.empty()) return; const vec3 d = way[k] - at; if (len_xz(d) < .05f) return; turn(d, 9); steer(c, normalize(vec3{d.x, 0, d.z}), 1); c.yaw = yaw; c.pitch = 0; if (sprint && std::fabs(std::remainder(yaw_from_dir(d) - yaw, TAU)) < .5f && len_xz(way.back() - at) > 3) c.down |= BTN_SPRINT;
    }
    static f32 len_xz(vec3 v) { return std::sqrt(v.x * v.x + v.z * v.z); }
    void turn(vec3 d, f32 speed) { yaw += clampf(std::remainder(yaw_from_dir(d) - yaw, TAU), -speed * TICK, speed * TICK); }
    void steer(PlayerCmd& c, vec3 dir, f32 k) const { const f32 a = std::remainder(yaw_from_dir(dir) - yaw, TAU); c.move_x = -std::sin(a) * k; c.move_y = std::cos(a) * k; }
};
int main(int argc, char** argv) {
    const char* name = argc > 1 ? argv[1] : "carrier"; const f32 seconds = argc > 2 ? (f32)std::atof(argv[2]) : 600.f; const u64 seed = argc > 3 ? (u64)std::atoll(argv[3]) : 1; const char* root = std::getenv("BF_ROOT");
    jobs_init(3); if (!vfs_init(root ? (std::string(root) + "/data").c_str() : BF_DEV_DATA_DIR, nullptr)) return 2;
    MapData m; if (!map_load(name, m)) return 2;
    Match g(m, seed, 4); Sim& s = g.s; const NavGrid& n = *s.nav; Rng r(seed * 77); auto place = [&](vec3 p) { return strf("%.1f, %.1f, %.1f (%s)", p.x, p.y, p.z, m.area_name(m.zone_at(p + vec3{0, .1f, 0}), p.y)); };
    NavGrid::Flow home; n.flow(n.nearest(m.find("player_spawn")[0]->pos, .42f), home, .42f); std::map<Zone, std::vector<vec3>> of; std::vector<vec3> rims;
    for (int c = 0; c < n.cells(); c++) if (n.height[(size_t)c] != NavGrid::NO_FLOOR && home.dist[(size_t)c] != 65535) { const vec3 p = n.middle(c); if (n.walkable(p, .42f) && (m.zone_at(p + vec3{0, .1f, 0}) != Zone::Outside || m.has_field())) of[m.zone_at(p + vec3{0, .1f, 0})].push_back(p); }
    for (const Marker& k : m.markers) for (const char* w : {"buy_station", "gun_laptop", "tech_laptop", "armor_counter", "tuneup_bench", "breaker", "atm", "vending"}) if (k.kind == w) if (const vec3 p = n.nearest(k.pos + dir_from_yaw_pitch(k.yaw, 0) * 1.1f, .42f); std::fabs(p.y - k.pos.y) < 2.2f) for (int q = 0; q < 40; q++) of[m.zone_at(p + vec3{0, .1f, 0})].push_back(p);

    // Errands: every area as often as every other one, whatever its size
    { Walker w[4]; int done = 0, climbs = 0, fell = 0; f32 all = 0, most = 0; std::string stuck; int stuck_n = 0; Stance was[4] = {}; bool gone[4] = {}; std::map<int, int> ladders; std::vector<Zone> zones; for (auto& [z, L] : of) zones.push_back(z);
      auto next = [&](int i) { const auto& L = of[zones[(size_t)r.irange(0, (int)zones.size() - 1)]]; w[i].goal = L[(size_t)r.irange(0, (int)L.size() - 1)]; w[i].fresh = 0; w[i].t = 0; w[i].climb = {}; w[i].sprint = r.chance(.7f); };
      for (int i = 0; i < 4; i++) next(i);
      for (f32 t = 0; t < seconds; t += TICK) {
          for (int i = 0; i < 4; i++) { Player& p = s.players[i]; p.health = PLAYER_HP; if (p.stance == Stance::Climb && was[i] != Stance::Climb) climbs++, ladders[sim_ladder_of(s, p)]++; was[i] = p.stance; const bool out = fall_gone(s, i) > 0; if (out && !gone[i]) fell++, w[i].climb = {}; gone[i] = out; if (out) { g.cmd[i] = {}; w[i].t = 0; continue; }
              for (int j = 0; j < 4; j++) if (j != i && w[i].climb.busy() && w[j].climb.busy() && w[i].climb.ladder == w[j].climb.ladder && w[i].climb.up != w[j].climb.up && p.stance != Stance::Climb) w[i].climb = {};          // two who want the same ladder, one up and one down: the one who is not on it yet takes the stairs
              w[i].think(g, i, r); if (p.stance != Stance::Climb && dist_xz(p.body.pos, w[i].goal) < .7f && std::fabs(p.body.pos.y - w[i].goal.y) < 1.f) { done++; all += w[i].t; most = std::max(most, w[i].t); next(i); continue; }
              if (w[i].t > 75) { stuck_n++; if (stuck_n <= 5) stuck += "; " + place(p.body.pos) + " to " + place(w[i].goal); next(i); g.put(i, n.nearest(s.map->find("player_spawn")[0]->pos, .42f), 0); } }
          g.tick(); }
      say(!stuck_n && done > seconds / 10, "errands", strf("%d in %zu areas, %.0f s each, %.0f s the longest; %d climbs on %zu of %zu ladders; %d times somebody stepped over an edge by himself%s", done, zones.size(), all / (f32)std::max(1, done), most, climbs, ladders.size(), s.ladders.size(), fell, stuck_n ? strf("; %d times no way on%s", stuck_n, stuck.c_str()).c_str() : "")); }

    // Over the edge: from every place where nothing is in front of the feet but air
    if (falls_on(s)) {
        struct Rim { vec3 at; f32 yaw; }; std::vector<Rim> over; const f32 deep = s.map->card.lost_y;
        for (auto& [z, L] : of) for (const vec3 p : L) for (int d = 0; d < 4; d++) { const f32 yaw = (f32)d * PI * .5f; const vec3 f = dir_from_yaw_pitch(yaw, 0); const vec3 q = p + f * 1.7f;
            if (m.world.blocked(p + vec3{0, .45f, 0}, q + vec3{0, .45f, 0}, COL_BLOCKS_MOVE) || m.world.blocked(p + vec3{0, 1.4f, 0}, q + vec3{0, 1.4f, 0}, COL_BLOCKS_MOVE) || m.world.blocked(q + vec3{0, .45f, 0}, vec3{q.x, deep, q.z}, COL_BLOCKS_MOVE) || m.world.blocked(p + f * .9f + vec3{0, .45f, 0}, vec3{q.x, p.y - 2.f, q.z}, COL_BLOCKS_MOVE)) continue;
            bool known = false; for (const Rim& k : over) if (k.yaw == yaw && dist(k.at, p) < 1.3f) known = true; if (!known) over.push_back({p, yaw}); }
        int back = 0, no_fall = 0, bad = 0; std::string text; f32 longest = 0; std::map<std::string, int> areas;
        auto calm = [&](vec3 p) { const f32 y = n.floor_y(p); for (int d = 0; d < 16; d++) for (const f32 l : {.4f, .8f, 1.2f}) { vec3 q = p + dir_from_yaw_pitch((f32)d * TAU / 16, 0) * l; q.y = y + .1f; if (n.cell_at(q) < 0 || std::fabs(n.floor_y(q) - y) > .4f || n.floor_y(q) == q.y) return false; } return true; }; std::vector<vec3> rest; for (auto& [z, L] : of) for (size_t q = 0; q < L.size(); q += 3) if (dist_xz(n.nearest(L[q], .36f), L[q]) < .05f && n.edge(L[q]) >= 1.f /* the game's own rule for a safe place */ && calm(L[q])) rest.push_back(L[q]);
        for (const Rim& k : over) {
            Match h(m, seed, 1); Player& p = h.s.players[0]; const vec3 fwd = dir_from_yaw_pitch(k.yaw, 0); vec3 home_spot = k.at; f32 best = 99; for (const vec3 q : rest) if (const f32 d = dist(q, k.at); d < best) { best = d; home_spot = q; }
            h.put(0, home_spot, k.yaw); for (int q = 0; q < 40; q++) h.tick();                                             // he comes from a place where he could stand
            vec3 from = k.at; for (f32 b = .4f; b < 1.8f; b += .4f) { if (!h.s.nav->walkable(k.at - fwd * b, .36f)) break; from = k.at - fwd * b; } h.put(0, from, k.yaw); h.cmd[0] = {}; h.cmd[0].yaw = k.yaw; for (int q = 0; q < 3; q++) h.tick();
            f32 t = 0, gone = -1; vec3 left = from /* where he last stood: he may have climbed somewhere before he fell */; p.health = PLAYER_HP; const bool jumps = (back + no_fall) % 2;
            for (; t < 13; t += TICK) {      // a belt can carry him a long way before he falls
               
                h.cmd[0].move_y = gone < 0 && t < 2.2f ? 1.f : 0.f; h.cmd[0].yaw = k.yaw; h.cmd[0].down = gone < 0 ? (u32)BTN_SPRINT : 0u; if (jumps && gone < 0 && dist_xz(p.body.pos, from) > .7f) h.cmd[0].pressed |= BTN_JUMP;
                h.tick(); if (fall_gone(h.s, 0) > 0) { if (gone < 0) gone = t; } else if (gone >= 0) break; else if (p.body.grounded) left = p.body.pos; }
            if (gone < 0) { if (++no_fall <= 8 && std::getenv("BF_SHOW")) std::printf("    no fall at %s, yaw %.0f%s: he is at %s\n", place(k.at).c_str(), k.yaw / DEG, jumps ? ", with a jump" : "", place(p.body.pos).c_str()); continue; }      // he got hold of something, or landed on something
            for (int q = 0; q < 30; q++) h.tick();
            const vec3 at = p.body.pos; longest = std::max(longest, t - gone); areas[m.area_name(m.zone_at(k.at + vec3{0, .1f, 0}), k.at.y)]++;
            const bool good = t < 13 && p.body.grounded && h.s.nav->walkable(at, .36f) && (dist(at, home_spot) < 6 || dist(at, left) < 6) && p.health > 0 && !lost(h.s, at, 0); if (good) back++; else if (++bad <= 5) text += strf("; over the edge at %s back at %s after %.1f s with %.0f health", place(k.at).c_str(), place(at).c_str(), t - gone, p.health);
        }
        std::string list; for (auto& [a, c] : areas) list += strf("%s%s %d", list.empty() ? "" : ", ", a.c_str(), c);
        say(!bad && back > 0, "over the edge", strf("%zu places to fall from: %d times gone and back again within %.1f s (%s), %d times he landed on something or held on%s", over.size(), back, longest, list.c_str(), no_fall, text.c_str())); }
    jobs_shutdown(); return g_fail != 0;
}
