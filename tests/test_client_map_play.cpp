// Two scripted players fight through the waves of a map, as fast as the computer can (docs/briefs/maps_engine.md, section 11, part 4): does every wave end, does anybody stand still for 20 seconds, where do people fall, how hard is it.
//   test_client_map_play <map> [waves = 10] [seed = 5] [first wave = 1]        tools/check_map.sh calls it. No graphics card, about a second for a minute of play
#include "client/bot.h"
#include "game/rules.h"
#include "game/map.h"
#include <cstdio>
#include <cstdlib>
#include <map>
using namespace bf;
struct Trace { u16 id = 0; vec3 at; f32 still = 0; bool saw = false, told = false; };      // still: seconds without a step. saw: he had somebody in sight meanwhile, so he had a reason
static f64 cpu() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec + (f64)t.tv_nsec * 1e-9; }
int main(int argc, char** argv) {
    const char* name = argc > 1 ? argv[1] : "store"; const int waves = argc > 2 ? std::atoi(argv[2]) : 10, first = argc > 4 ? std::atoi(argv[4]) : 1; const u64 seed = argc > 3 ? (u64)std::atoll(argv[3]) : 5; const char* root = std::getenv("BF_ROOT");
    jobs_init(3); if (!vfs_init(root ? (std::string(root) + "/data").c_str() : BF_DEV_DATA_DIR, nullptr)) return 2;
    MapData m; if (!map_load(name, m)) return 2;
    Sim s; sim_init(s, m, seed, true); Bot bot[2]; PlayerCmd cmd[SIM_PLAYERS]; Trace who[MAX_ENEMIES], mine[2]; int fail = 0; std::map<std::string, int> places, fell; f64 worst_ms = 0, sum_ms = 0; long steps = 0;
    for (int i = 0; i < 2; i++) sim_add_player(s, i ? "B" : "A"), bot[i].mode = Bot::Fight, bot[i].rng = Rng(seed * 10 + (u64)i);
    sim_start(s); if (first > 1) waves_begin_prep(s, first, 8.f); for (int i = 0; i < 2; i++) s.players[i].money = first > 1 ? 1500 * first : s.players[i].money;
    auto place = [&](vec3 p) { return strf("%s %.0f, %.0f, %.0f", s.map->area_name(s.map->zone_at(p + vec3{0, .1f, 0}), p.y), p.x, p.y, p.z); };
    int wave = 0, downs = 0, falls = 0, kills = 0, dropped = 0, stuck = 0, me_stuck = 0; f32 began = 0, prep = 0; std::string bad; f32 second = 0; int over = 0; f32 shots = 0;
    while (s.wave.number <= first + waves - 1 || s.wave.phase == Phase::Prep) {
        if (s.wave.phase == Phase::Prep && s.wave.number >= first + waves) break;
        if (s.wave.phase == Phase::Victory || s.wave.phase == Phase::Defeat) { over = 1; break; }
        if (s.time - began > 420 && s.wave.phase == Phase::Fight) { bad += strf("; wave %d does not end: %d alive, %d to come", s.wave.number, s.wave.alive, s.wave.to_spawn); fail++; int n = 0; for (const Enemy& e : s.enemies) if (e.hostile() && n++ < 6) bad += strf(", %s in state %d at %s", edef(e.type).name, (int)e.state, place(e.pos).c_str());
            for (int i = 0; i < 2; i++) { const Player& p = s.players[i]; bad += strf("; player %d at %.1f, %.1f, %.1f (%s), stance %d, %.0f health, act %d", i, p.body.pos.x, p.body.pos.y, p.body.pos.z, place(p.body.pos).c_str(), (int)p.stance, p.health, (int)p.act); } break; }
        for (int i = 0; i < 2; i++) { Player& p = s.players[i]; if (p.stance == Stance::Downed && p.bleed < 14.f) player_get_up(s, i, -1); cmd[i] = bot_think(bot[i], s, i, TICK); for (const Request& r : bot[i].wants) sim_request(s, i, r); bot[i].wants.clear(); }
        const f64 t0 = cpu(); for (int i = 0; i < 2; i++) player_tick(s, i, cmd[i], TICK);
        std::vector<HitClaim> c; c.swap(s.claims); sim_apply_claims(s, c); std::vector<OutRequest> o; o.swap(sim_outbox(s)); for (auto& q : o) sim_request(s, q.pid, q.r);
        sim_tick(s, TICK); const f64 ms = (cpu() - t0) * 1000; worst_ms = std::max(worst_ms, ms); sum_ms += ms; steps++;
        for (const SimEvent& e : s.events) {
            if (e.type == Ev::Kill) kills++; else if (e.type == Ev::PlayerDown) downs++; else if (e.type == Ev::EnemyShot) shots++;
            else if (e.type == Ev::PlayerHurt && e.b == -1 && e.f == 60.f && e.dir.y < -.9f) falls++, fell[place(s.players[std::clamp((int)e.a, 0, 3)].body.pos)]++;
            else if (e.type == Ev::WaveStart) { wave = e.a; began = s.time; downs = falls = kills = dropped = stuck = 0; shots = 0; prep = 0; for (Trace& q : who) q = {}; }
            else if (e.type == Ev::WaveClear) std::printf("  wave %2d: %3.0f s, %3d kills, %d times somebody lay on the floor, %d falls of players, %d of enemies, %d stood still, %.0f shots of enemies\n", wave, s.time - began, kills, downs, falls, dropped, stuck, shots);
        }
        s.events.clear(); second += TICK; if (second < 1) continue; second = 0;
        for (int i = 0; i < 2; i++) { const Player& p = s.players[i]; Trace& q = mine[i]; if (dist(p.body.pos, q.at) > .5f || s.wave.phase != Phase::Fight || !p.can_fight()) q = {0, p.body.pos}; else if ((q.still += 1) >= 20 && !q.told) { bool sees = false; for (const Enemy& e : s.enemies) sees |= e.hostile() && sim_sight(s, p.eye_pos(), e.pos + vec3{0, 1.2f, 0}); if (!sees) q.told = true, me_stuck++, places["player at " + place(p.body.pos)]++; } }
        for (int i = 0; i < MAX_ENEMIES; i++) {
            const Enemy& e = s.enemies[i]; Trace& q = who[i]; if (!e.hostile() || is_vehicle(e.type) || e.type == EnemyType::Drone || e.rope_y > 0) { q = {}; continue; }
            if (m.card.falls() && e.pos.y < m.card.lost_y) dropped++;
            if (q.id != e.id || dist(e.pos, q.at) > .5f) { q = {e.id, e.pos}; continue; }
            q.still += 1; for (int k = 0; k < 2; k++) if (s.players[k].alive() && sim_sight(s, e.pos + vec3{0, 1.6f, 0}, s.players[k].eye_pos())) q.saw = true;
            if (q.still >= 20 && !q.saw && !q.told && e.type != EnemyType::Marksman) { q.told = true; stuck++; places[strf("%s at ", edef(e.type).name) + place(e.pos)]++; }
        }
        prep += s.wave.phase == Phase::Prep;
    }
    int all = 0; for (auto& [k, n] : places) all += n;
    std::printf("  %s: %ld steps, %.2f ms each on average, %.1f ms the worst\n", name, steps, sum_ms / (f64)std::max(1l, steps), worst_ms); if (over && s.wave.number < first + waves - 1) std::printf("  the match was over in wave %d\n", s.wave.number);
    for (auto& [k, n] : fell) std::printf("  fell and came back at %s, %d times\n", k.c_str(), n);
    for (auto& [k, n] : places) std::printf("  20 s without a step and nobody in sight: %s, %d times\n", k.c_str(), n);
    if (me_stuck) fail++; if (all > waves * 2) fail++;
    std::printf("  %s play                   every wave %s%s%s\n", fail ? "FAIL" : "ok  ", bad.empty() ? "ends" : "should end", bad.c_str(), me_stuck ? strf(", a player stood still %d times", me_stuck).c_str() : ""); jobs_shutdown(); return fail != 0;
}
