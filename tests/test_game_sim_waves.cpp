// Whole shifts played by scripted people: every tick is checked, and wave N must be the same wave N in every game.
#include "test_game_sim_kit.h"
#include "asset/assets.h"

struct Result { int reached = 0, downs = 0, kills = 0, rescued = 0; f32 minutes = 0; bool lost = false; };
static Result play(u64 seed, int players, int last_wave, bool helped, bool talk) {
    Match m(seed, players); TestBot bot[SIM_PLAYERS]; Result r; int wave = 0, enemies = 0, most = 0; f32 wave_began = 0; f64 worst = 0;
    for (long t = 0; t < 60l * 60 * 90; t++) {
        for (int i = 0; i < players; i++) bot[i].think(m, i, TICK);
        m.tick(); Sim& s = m.s; worst = std::max(worst, m.worst_ms);
        if (s.wave.phase == Phase::Fight && s.wave.elapsed > 120) for (Enemy& e : s.enemies) if (e.alive() && e.type == EnemyType::AttackHeli) sim_hurt_enemy(s, e, 1e6f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0);      // the test hall has no lot: a helicopter can only hang over a skylight, where these players never look
        if (helped) for (int i = 0; i < players; i++) if (s.players[i].stance == Stance::Downed && !s.players[i].second_wind) { s.players[i].second_wind = true; r.downs++; }       // keeps going so that later waves are reached too
        if (s.wave.phase == Phase::Fight && s.wave.number != wave) { wave = s.wave.number; wave_began = (f32)s.time; enemies = s.wave.total; most = 0; }
        most = std::max(most, s.wave.alive);
        if (m.events(Ev::WaveClear)) {
            r.reached = wave; if (talk) { const Player& p = s.players[0]; std::printf("  wave %2d %-22s %3d enemies in %4.0f s | alive at most %d | bot: $%d, %s T%d %d|%d, %d kills, %d downs, plates %.0f\n", wave, wave_def(wave, players).title, enemies, s.time - wave_began, most, p.money, wdef(p.held().id).name, p.held().tier, p.held().mag, p.held().reserve, p.kills, p.downs, p.plate_hp); }
            if (wave >= last_wave) break;
        }
        CHECK(s.wave.phase != Phase::Fight || s.wave.elapsed < 420.f, "wave %d is stuck: %d alive, %d to come", s.wave.number, s.wave.alive, s.wave.to_spawn);
        if (s.wave.phase == Phase::Fight && s.wave.elapsed >= 420.f) { for (const Enemy& e : s.enemies) if (e.hostile()) std::printf("    left: %s at %.1f %.1f state %d still %.0f\n", edef(e.type).name, e.pos.x, e.pos.z, (int)e.state, pv(s).eh[enemy_index(s, e)].still_t); break; }
        if (s.wave.phase == Phase::Defeat) { r.lost = true; break; }
    }
    CHECK(m.nearest_spawn >= SPAWN_MIN_DIST - .05f, "somebody appeared %.1f m from a player", m.nearest_spawn); CHECK(m.spawns_in_view == 0 && m.spawns_indoors == 0, "%d came in view, %d in a room", m.spawns_in_view, m.spawns_indoors);
    r.kills = m.s.players[0].kills; r.minutes = (f32)m.s.time / 60; r.rescued = pv(m.s).rescued;
    std::printf("seed %llu, %d player%s%s: wave %d%s after %.1f minutes, %d kills, %d downs, nearest spawn %.1f m, %d of %d spawns in view, %d stragglers moved | host tick %.3f ms average, %.2f ms worst, player tick %.3f ms\n", (unsigned long long)seed, players, players > 1 ? "s" : "", helped ? " (picked up when down)" : "", r.reached, r.lost ? " then lost" : "", r.minutes, r.kills, helped ? r.downs : m.s.players[0].downs, m.nearest_spawn, m.spawns_in_view, m.new_enemies, r.rescued, m.sim_ms / m.ticks, m.worst_ms, m.player_ms / m.ticks);
    return r;
}
// The list in docs/changes/game.md: who comes in waves 1 to 30, an estimate of the money, and what a scripted player really earned on the store (average of those of four matches that got through the wave).
static void table() {
    log_set_level(LogLevel::Error); vfs_init(BF_DEV_DATA_DIR, nullptr); static MapData map; const bool store = map_load("store", map); f64 earned[31] = {}, money = START_MONEY; int games[31] = {};
    for (u64 seed = 41; seed < 45; seed++) {
        Match m(seed, 1, store ? map : arena()); m.strict = false; TestBot b; Sim& s = m.s;
        for (long t = 0; t < 60l * 60 * 60 && s.wave.phase != Phase::Defeat; t++) {
            b.think(m, 0, TICK); if (s.players[0].stance == Stance::Downed) s.players[0].second_wind = true;
            m.tick(); if (const SimEvent* e = m.find(Ev::WaveClear)) { if (e->a <= 30) { earned[e->a] += s.players[0].earned; games[e->a]++; } if (e->a >= 30) break; }
        }
    }
    std::puts("| wave | title | who, for one player (first second, gap) | total | at once | skill | health | lights | bonus | money, estimate | money, test player |\n|---|---|---|---|---|---|---|---|---|---|---|");
    for (int w = 1; w <= 30; w++) {
        const WaveDef d = wave_def(w, 1); int n = d.saboteurs; std::string who, lights = d.blackout ? "blackout" : ""; auto add = [](std::string& to, const std::string& t) { to += (to.empty() ? "" : ", ") + t; }; auto pay = [&](EnemyType t, int count) { money += count * (.7 * edef(t).reward_body + .3 * edef(t).reward_head); };
        for (const WaveSpawn& q : d.spawns) { add(who, strf("%d %s%s (%g, %.2g)", q.count, edef(q.type).name, q.hp < 1 ? strf(" at %.0f %% health", q.hp * 100).c_str() : "", q.start_s, q.gap_s)); n += q.count; pay(q.type, q.count); }
        if (d.brownouts) add(lights, strf("%d brownout%s", d.brownouts, d.brownouts > 1 ? "s" : ""));
        if (d.saboteurs) add(lights, strf("%d saboteur%s", d.saboteurs, d.saboteurs > 1 ? "s" : ""));
        pay(EnemyType::Specialist, d.saboteurs); money += d.clear_bonus + 300 * (d.brownouts + (d.blackout ? CIRCUITS : 0));
        std::printf("| %d | %s | %s | %d | %d | %.2f | x%.2f | %s | $%d | $%.0f | %s |\n", w, d.title, who.c_str(), n, wave_alive_cap(d, 1), d.skill, enemy_hp_scale(w, 1), lights.empty() ? "-" : lights.c_str(), d.clear_bonus, std::round(money / 10) * 10, games[w] ? strf("$%.0f", std::round(earned[w] / games[w] / 10) * 10 + START_MONEY).c_str() : "-");
    }
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); if (argc > 1 && std::string(argv[1]) == "table") { table(); return 0; }
    const int last = argc > 1 ? std::atoi(argv[1]) : 12;
    play(1, 1, last, true, true); play(2, 2, last, true, true);
    int sum = 0; for (u64 seed = 11; seed < 15; seed++) sum += play(seed, 1, last, false, false).reached;
    std::printf("a bot without help gets to wave %.1f on average\n", sum / 4.f);
    return finish("waves");
}
