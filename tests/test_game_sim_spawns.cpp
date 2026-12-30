// Who comes, when and from where: the table of the first shift, how the waves after it grow, and that nobody ever appears inside the store, in view or close by.
#include "test_game_sim_kit.h"
#include "asset/assets.h"
using E = EnemyType;
struct Easy { const char *title, *hint; std::vector<WaveSpawn> who; int cap, brownouts = 0, saboteurs = 0; bool blackout = false; };
// The table in docs/DESIGN.md, counts for one player. If this test fails, either the design changed or somebody broke the wave the players have learned.
constexpr f32 LONG = 54.f / 35.f;                           // the dark wave is stretched until the breakers work again
static const Easy FIRST_SHIFT[10] = {
    {"Early Birds", "Looters. They have to find you first.", {{E::Looter, 8, .5f, 1.f}}, 8},
    {"Doorbusters", "Twice as many. Watch the side door, too.", {{E::Looter, 15, 1, 1.1f}, {E::Assault, 6, 5, 2.6f}}, 11},
    {"Limited Quantities", "Dogs. They always know where you are.", {{E::Looter, 14, 1, 1.1f}, {E::Assault, 9, 4, 2.2f}, {E::Dog, 4, 14, 3}}, 13},
    {"While Supplies Last", "Machine gunners, shields, and one area goes dark.", {{E::Looter, 12, 1, 1.2f}, {E::Assault, 10, 4, 1.9f}, {E::Riot, 3, 5, 4}, {E::Dog, 2, 10, 4}, {E::Heavy, 2, 12, 12}}, 13, 1},
    {"Manager's Special", "An attack helicopter. Go out and shoot it down.", {{E::Looter, 6, 1, 1.5f}, {E::Assault, 10, 4, 2.2f}, {E::AttackHeli, 1, 8, 1, .6f}}, 12},
    {"Price Match", "Some of them wear a bomb. When a body beeps, run.", {{E::Assault, 10, 1, 2.1f}, {E::Assault, 3, 4, 7, 1, 3}, {E::Looter, 6, 2, 2}, {E::Riot, 4, 10, 4, 1, 1}, {E::Drone, 6, 16, 2}, {E::Heavy, 1, 24, 5}}, 13},
    {"Skylight Sale", "Through the roof, three times. And drones that dive at you.", {{E::Assault, 7, 1, 2.6f}, {E::Assault, 2, 6, 8, 1, 2}, {E::Drone, 3, 21, 6, 1, 3}, {E::Paratrooper, 3, 10, 1.4f, 1, 1}, {E::Paratrooper, 3, 32, 1.4f}, {E::Paratrooper, 4, 54, 1.4f, 1, 1}, {E::Heavy, 1, 24, 8}}, 13},
    {"Lights Out", "A long BLACKOUT. Hold out until the breakers turn green.", {{E::Looter, 8, 1, 1.6f * LONG}, {E::Assault, 6, 1 + 7 * LONG, 3.6f * LONG}, {E::Assault, 2, 1 + 11 * LONG, 12 * LONG, 1, 2}, {E::Dog, 5, 1 + 13 * LONG, 3 * LONG, 1, 1}, {E::Specialist, 4, 1 + 17 * LONG, 4 * LONG, 1, 1}, {E::RoboDog, 2, 1 + 27 * LONG, 8 * LONG, 1, 1}}, 13, 0, 0, true},
    {"Final Markdown", "Marksmen outside, a saboteur inside.", {{E::Assault, 9, 1, 2.4f}, {E::Assault, 3, 6, 7, 1, 3}, {E::Drone, 3, 17, 7, 1, 3}, {E::Marksman, 3, 8, 5, 1, 1}, {E::Riot, 4, 14, 4, 1, 1}, {E::Specialist, 4, 20, 4, 1, 1}, {E::Heavy, 2, 24, 8, 1, 1}}, 14, 1, 1},
    {"Everything Must Go", "Two helicopters bring men until you shoot them down. And the Juggernaut.", {{E::Assault, 5, 1, 2.6f}, {E::Assault, 2, 20, 16, 1, 2}, {E::Looter, 8, 2, 2}, {E::AttackHeli, 2, 5, 3, .5f}, {E::Juggernaut, 1, 65, 1, .55f, 1}}, 13},
};
static int heads(const WaveDef& d) { int n = d.saboteurs; for (auto& q : d.spawns) n += q.count; return n; }
// While the breakers are dead somebody keeps coming, so that the wave is not over before they work again, and nobody waits in the dark for long.
static void long_blackouts() {
    int n = 0; for (int w = 1; w <= 100; w++) for (int p = 1; p <= 4; p++) {
        const WaveDef d = wave_def(w, p); if (d.no_power_s <= 0) continue; n++; CHECK(d.blackout, "wave %d", w); std::vector<f32> at; for (auto& q : d.spawns) for (int i = 0; i < q.count; i++) at.push_back(q.start_s + q.gap_s * i); std::sort(at.begin(), at.end()); f32 wait = 0; for (size_t i = 1; i < at.size(); i++) wait = std::max(wait, at[i] - at[i - 1]);
        CHECK(at.back() >= BLACKOUT_AT_S + d.no_power_s, "wave %d with %d players: the last one comes after %.0f s, the breakers work again after %.0f s", w, p, at.back(), BLACKOUT_AT_S + d.no_power_s); CHECK(wait <= 10.f, "wave %d with %d players: nobody comes for %.1f s", w, p, wait);
    }
    CHECK(n > 20, "only %d waves with dead breakers", n);
    // the best team there is: whoever sets foot on the lot falls at once. Even so the breakers turn green first, the voice says so once, and there is more time to switch the lights on.
    for (const int players : {1, 3}) for (const int wave : {8, 18}) {
        Match m(70 + wave + players, players); m.strict = false; Sim& s = m.s; waves_begin_prep(s, wave, 0); m.tick(); int ready = 0; f32 ready_at = 0, over_at = 0;
        while (s.wave.phase == Phase::Fight && s.wave.elapsed < 400) { over_at = s.wave.elapsed; for (Player& p : s.players) p.spawn_protect = 9; for (Enemy& e : s.enemies) if (e.hostile()) sim_hurt_enemy(s, e, 1e6f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0); m.tick(); for (auto& e : m.last) if (e.type == Ev::PowerReady) { ready++; ready_at = s.wave.elapsed; } }
        CHECK(s.wave.phase == Phase::Prep && ready == 1 && ready_at > BLACKOUT_AT_S + 40 && over_at > ready_at, "wave %d with %d players: breakers ready %d time(s), after %.1f s; over after %.1f s", wave, players, ready, ready_at, over_at); CHECK(s.wave.timer > PREP_S + PREP_DARK_S - 1, "%.0f s for the break in a dark store", s.wave.timer);
    }
}
static void table() {
    for (int w = 1; w <= 10; w++) {
        const Easy& e = FIRST_SHIFT[w - 1]; const WaveDef d = wave_def(w, 1); CHECK(std::string(d.title) == e.title && std::string(d.hint) == e.hint, "wave %d: \"%s\", \"%s\"", w, d.title, d.hint); CHECK(d.spawns.size() == e.who.size(), "wave %d has %zu groups", w, d.spawns.size());
        for (size_t i = 0; i < std::min(d.spawns.size(), e.who.size()); i++) { const WaveSpawn &a = d.spawns[i], &b = e.who[i]; CHECK(a.type == b.type && a.count == b.count && std::fabs(a.start_s - b.start_s) < .01f && std::fabs(a.gap_s - b.gap_s) < .01f && a.hp == b.hp && a.bombs == b.bombs, "wave %d, group %zu: %d %s from second %.2f on, every %.2f s, health %.2f", w, i, a.count, edef(a.type).name, a.start_s, a.gap_s, a.hp); }
        CHECK(d.alive_cap == e.cap && d.brownouts == e.brownouts && d.saboteurs == e.saboteurs && d.blackout == e.blackout, "wave %d: at most %d at once, %d brownouts, %d saboteurs, blackout %d", w, d.alive_cap, d.brownouts, d.saboteurs, d.blackout); CHECK(std::fabs(d.skill - (w == 1 ? .55f : std::min(1.f, .6f + .1f * (w - 1)))) < 1e-4f && d.heli_drops == (w == 10), "wave %d: skill %.2f", w, d.skill); CHECK(d.clear_bonus == 400 + 60 * w + (w == 10 ? 1000 : 0), "wave %d pays %d", w, d.clear_bonus);
        CHECK(enemy_hp_scale(w, 1) <= 1 && (w == 1 || (enemy_hp_scale(w, 1) > enemy_hp_scale(w - 1, 1) && enemy_aim(w) > enemy_aim(w - 1) && enemy_aim(w) - enemy_aim(w - 1) < .12f)), "wave %d: health %.2f and aim %.2f grow a little with every wave", w, enemy_hp_scale(w, 1), enemy_aim(w)); for (int p = 1; p <= 4; p++) { const WaveDef q = wave_def(w, p); CHECK(wave_alive_cap(q, p) == std::min(p >= 3 ? 30 : 24, (int)std::lround(e.cap * (p == 1 ? 1.f : 1.65f + .45f * (p - 2)))), "wave %d with %d players: %d at once", w, p, wave_alive_cap(q, p)); CHECK(heads(q) >= heads(d) && (p == 1 || heads(q) > heads(wave_def(w, p - 1))), "more people, more enemies"); }
    }
    auto at_once = [](int w) { int n = wave_alive_cap(wave_def(w, 1), 1); for (auto& q : wave_def(w, 1).spawns) if (is_vehicle(q.type)) n += 2 * q.count; return n; };      // a helicopter counts for two
    for (int w = 2; w <= 10; w++) if (w != 6 && w != 8) CHECK(at_once(w) >= at_once(w - 1), "wave %d has fewer at once than the one before", w);      // but for the dark one
    // from wave 11 on: ordinary soldiers instead of looters, full skill, the usual cap, and every shift is harder than the one before at the same place
    for (int w = 11; w <= 60; w++) { const WaveDef d = wave_def(w, 1); const int k = (w - 1) % 10 + 1; CHECK(d.skill == 1 && d.alive_cap == 0 && wave_alive_cap(d, 1) == ALIVE_CAP && wave_alive_cap(d, 4) == ALIVE_CAP_CROWD, "wave %d", w); CHECK(d.blackout == (k == 8), "wave %d: blackout %d", w, d.blackout); if (w <= 20) CHECK(d.spawns[0].type != E::Looter, "wave %d starts with looters", w); if (w > 20) { CHECK(heads(d) > heads(wave_def(w - 10, 1)), "wave %d: %d enemies, %d ten waves earlier", w, heads(d), heads(wave_def(w - 10, 1))); CHECK(enemy_hp_scale(w, 1) == enemy_hp_scale(20, 1), "ordinary ones do not get tougher after wave 20, there are more of them"); } bool boss = false; for (auto& q : d.spawns) boss |= q.type == E::Juggernaut; CHECK(boss == (k == 10), "wave %d: Juggernaut %d", w, boss); CHECK(heads(d) < 200, "wave %d has %d", w, heads(d)); }
    CHECK(heads(wave_def(11, 1)) < heads(wave_def(20, 1)) + 10 && wave_def(20, 1).heli_drops && enemy_hp_scale(11, 1) > 1 && enemy_hp_scale(11, 1) < 1.06f && enemy_hp_scale(12, 1) > enemy_hp_scale(11, 1), "the second shift starts where the first one left off");
    // the hint in the break must be true for every size of a team
    for (int w = 1; w <= 100; w++) for (int p = 1; p <= 4; p++) {
        const WaveDef d = wave_def(w, p); const std::string h = d.hint; auto says = [&](const char* q) { return h.find(q) != std::string::npos; }; auto n = [&](E t) { int c = 0; for (auto& q : d.spawns) if (q.type == t) c += q.count; return c; }; auto fits = [&](bool said, bool so) { CHECK(!said || so, "wave %d with %d players: \"%s\" is not true", w, p, d.hint); };
        fits(says("A shield"), n(E::Riot) == 1); fits(says("shields"), n(E::Riot) > 1); int worn = 0, divers = 0, rushers = 0; for (const WaveLine& l : wave_lines(d)) (l.what == WaveLine::Bombs ? worn : l.what == WaveLine::Rushers ? rushers : divers) += l.what == WaveLine::All ? 0 : l.n; fits(says("a Maniac"), rushers == 1); fits(says("Maniacs"), rushers > 1); if (w == 13) CHECK(says("Maniac"), "wave 13 tells about him"); fits(says("wear a bomb"), worn > 1); fits(says("dive at you"), divers > 1); fits(says("two drones"), n(E::Drone) == 2); fits(says("three drones"), n(E::Drone) == 3); fits(says("rones"), n(E::Drone) > 1); fits(says("A marksman"), n(E::Marksman) == 1); fits(says("Marksmen"), n(E::Marksman) > 1); fits(says("Juggernaut.") || says("Juggernaut is"), n(E::Juggernaut) == 1); fits(says("Juggernauts"), n(E::Juggernaut) > 1); fits(says("wo Juggernauts"), n(E::Juggernaut) == 2);
        fits(says("A Heavy"), n(E::Heavy) == 1); fits(says("Heavies") || says("machine gunners"), n(E::Heavy) > 1); fits(says("ogs"), n(E::Dog) + n(E::RoboDog) > 1); fits(says("Robot dogs"), n(E::RoboDog) > 1); fits(says("roof"), n(E::Paratrooper) > 1); fits(says("smoke"), n(E::Specialist) > 1); fits(says("looters"), n(E::Looter) > 1); fits(says("saboteur"), d.saboteurs == 1); fits(says("goes dark"), d.brownouts == 1); fits(says("rush through the front"), d.front > .7f); CHECK(says("BLACKOUT") == d.blackout, "wave %d: \"%s\"", w, d.hint);
    }
}

// People are put down anywhere: in an aisle, behind the counter, between the cars. Whoever comes must come from outside, unseen, from at least 20 m away, or on a rope.
struct Tally { int waves = 0, came = 0, ropes = 0, rooms = 0, seen = 0, close = 0, outside = 0, side[4] = {}, all_sides = 0, rush = 0, rush_front = 0; f32 nearest = 1e9f, longest_dry = 0, longest = 0; };
static void anywhere(const MapData& map, int waves, int players, u64 seed, Tally& t) {
    Match m(seed, players, map); m.strict = false; Sim& s = m.s; Rng r(seed * 77 + 5); u32 seen_id = 0; std::map<u16, f32> born; f32 move_t[4] = {}; const aabb b = map.bounds;
    for (int n = 0; n < waves; n++) {
        const int wave = 1 + (n * 7 + (int)seed) % 34; waves_begin_prep(s, wave, 0); m.tick(); CHECK(s.wave.phase == Phase::Fight && s.wave.number == wave, "wave %d starts", wave); born.clear(); t.waves++;
        while (s.wave.phase == Phase::Fight && s.wave.elapsed < 600) {
            for (int i = 0; i < players; i++) { Player& p = s.players[i]; p.spawn_protect = 9; if ((move_t[i] -= TICK) <= 0) { move_t[i] = r.range(3, 11); vec3 at = s.nav->nearest({r.range(b.lo.x, b.hi.x), 0, r.range(b.lo.z, b.hi.z)}, .4f); place_player(s, i, at, r.range(-PI, PI)); m.cmd[i] = {}; m.cmd[i].yaw = p.yaw; t.outside += !in_a_room(s, at); } }
            m.tick(); t.longest_dry = std::max(t.longest_dry, pv(s).dry);
            for (Enemy& e : s.enemies) if (e.hostile()) {
                if (e.id > seen_id) {
                    seen_id = e.id; born[e.id] = s.wave.elapsed; f32 d = 1e9f; std::string view; const vec3 at = e.rope_y > 0 ? e.pos : pv(s).eh[enemy_index(s, e)].last_pos;      // where the rules put it, before its first step
                    for (const Player& p : s.players) if (p.alive()) { d = std::min(d, dist_xz(p.body.pos, at)); for (const f32 h : {.2f, .35f, .55f, .75f, .95f}) if (!s.world.blocked(p.eye_pos(), at + vec3{0, edef(e.type).height * h, 0}, COL_BLOCKS_SIGHT)) view += strf(" %.0f %%", h * 100); }
                    if (e.rope_y > 0) { t.ropes++; bool rope = false; for (const Marker* q : map.find("rope_spawn")) rope |= dist_xz(q->pos, e.pos) < .05f; CHECK(rope && d >= SPAWN_MIN_DIST, "a rope at %.1f %.1f, %.1f m away", e.pos.x, e.pos.z, d); continue; }
                    t.came++; t.nearest = std::min(t.nearest, d); const bool room = in_a_room(s, at); t.rooms += room; t.seen += !view.empty() && !is_vehicle(e.type); t.close += d < SPAWN_MIN_DIST; CHECK(!room, "wave %d: %s appeared in a room at %.1f %.1f", wave, edef(e.type).name, at.x, at.z); CHECK(view.empty() || is_vehicle(e.type), "wave %d: %s appeared in plain view at %.1f %.1f, seen at height%s, %.0f m away", wave, edef(e.type).name, at.x, at.z, view.c_str(), d); CHECK(d >= SPAWN_MIN_DIST, "wave %d: %s appeared %.1f m away", wave, edef(e.type).name, d);
                    if (const int q = pv(s).eh[enemy_index(s, e)].spawn; q >= 0 && wave >= 6 && e.type != E::Drone) { const int side = pv(s).spawns[(size_t)q].side; if (pv(s).def.front > .7f) { t.rush++; t.rush_front += side == 0; } else { t.side[side]++; t.all_sides++; } }
                } else if (s.wave.elapsed - born[e.id] > 1.2f && e.rope_y <= 0) sim_hurt_enemy(s, e, 1e7f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0);
            }
        }
        CHECK(s.wave.phase != Phase::Fight, "wave %d never ends: %d to come, %d alive", wave, s.wave.to_spawn, s.wave.alive); t.longest = std::max(t.longest, s.wave.phase == Phase::Fight ? 600.f : 0.f);
    }
}
static void report(const char* where, const Tally& t) {
    std::printf("  %s: %d waves, %d on foot (%d in a room, %d in view, %d closer than 20 m, nearest %.2f m), %d on ropes; people stood outside %d times; longest wait for a free place %.1f s; from wave 6 on front %.0f %%, east %.0f %%, back %.0f %%, west %.0f %%; of %d in a rush through the front %.0f %% came there\n", where, t.waves, t.came, t.rooms, t.seen, t.close, t.nearest, t.ropes, t.outside, t.longest_dry, 100.f * t.side[0] / std::max(1, t.all_sides), 100.f * t.side[1] / std::max(1, t.all_sides), 100.f * t.side[2] / std::max(1, t.all_sides), 100.f * t.side[3] / std::max(1, t.all_sides), t.rush, 100.f * t.rush_front / std::max(1, t.rush));
    CHECK(t.came > t.waves * 10 && t.ropes > 20 && t.outside > 20, "too little happened"); CHECK(t.longest_dry < 30, "a wave waited %.0f s for a free place", t.longest_dry); CHECK(t.rush < 60 || (f32)t.rush_front / t.rush > 1.3f * t.side[0] / std::max(1, t.all_sides), "a rush through the front: only %d of %d came there", t.rush_front, t.rush);      // compared with the other waves: in the small arena people often stand where they see the front places
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); const int waves = argc > 1 ? std::atoi(argv[1]) : 200; table(); std::printf("wave table %s\n", g_fail ? "FAILED" : "ok"); { const int before = g_fail; long_blackouts(); std::printf("long blackouts %s\n", g_fail > before ? "FAILED" : "ok"); }
    { Tally t; f64 t0 = cpu_ms(); for (int p = 1; p <= 4; p++) anywhere(arena_with_doors(), waves / 4, p, 10 + (u64)p, t); report("arena", t); std::printf("  %.1f s of work\n", (cpu_ms() - t0) * 1e-3); }
    vfs_init(BF_DEV_DATA_DIR, nullptr); MapData map; if (vfs_exists("map/store.bfmap") && map_load("store", map)) { Tally t; f64 t0 = cpu_ms(); for (int p = 1; p <= 4; p++) anywhere(map, waves / 4, p, 20 + (u64)p, t); report("store", t); std::printf("  %.1f s of work\n", (cpu_ms() - t0) * 1e-3); }
    return finish("spawns");
}
