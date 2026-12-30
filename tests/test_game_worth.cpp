// Is it worth the money? A good player alone in the real store, holding a place near the checkouts, with a tuned rifle and what one can buy to help: how many does it bring down in a wave, what does it pay back, and does it live to see the next one?
//   test_game_worth                   waves 12, 22 and 42, each kind of helper, three matches each: about a minute
//   test_game_worth <matches> <wave>  more of one wave
#include "test_game_ai_kit.h"
static MapData store;
struct Worth { int fails = 0, checks = 0, kills = 0, all = 0, pays = 0, lost = 0, gone = 0, rounds = 0; f32 lived = 0, seconds = 0, hurt = 0; };
enum Kind { ALONE, SENTRIES, DOG, DRONE, KINDS }; static const char* NAME[KINDS] = {"nobody", "two sentry guns", "a robot dog", "a patrol drone"}; static const WeaponId GUN[KINDS] = {WeaponId::None, WeaponId::BulkBuy, WeaponId::ExpressLane, WeaponId::ImpulseBuy};
static Worth one(int kind, int wave, u64 seed) {
    Match m(seed, 1, store, false); m.strict = false; Sim& s = m.s; for (int i = 0; i < 3; i++) s.helper[i] = HELPER_USUAL[i]; s.first_wave = wave; sim_start(s); Player& p = s.players[0]; Person who; who.skill = GOOD; Worth w;
    p.weapons[0] = {WeaponId::StockingStuffer, 1, 0, 15, 60}; p.weapons[1] = {WeaponId::AssemblyRequired, 2, 0, 30, 300}; p.cur = 1; p.loadout_seq++; p.money = 0; const vec3 post = s.nav->nearest({-4.f, 0, 22.f}, .5f); who.bot.camps = true; who.bot.post = post; who.bot.leash = 9; m.put(0, post, 0);
    std::vector<u16> ours; auto place = [&](Enemy* e) { if (e) { e->flags |= EF_SEEN; ours.push_back(e->id); } };
    if (kind == SENTRIES) for (int i = 0; i < 2; i++) { p.sentries = 1; Request r{Request::PlaceSentry}; const f32 yaw = i ? PI : 0.f; r.pos = s.nav->nearest(post + vec3{i ? 1.6f : -1.6f, 0, i ? .8f : -.8f}, .4f); r.f = yaw; pv(s).ph[0].last_place = 9; sim_request(s, 0, r); for (Enemy& e : s.enemies) if (e.alive() && e.type == EnemyType::Sentry && std::find(ours.begin(), ours.end(), e.id) == ours.end()) place(&e); }
    if (kind == DOG) { place(ai_spawn_ally(s, EnemyType::RoboDog, s.nav->nearest(post + vec3{1.5f, 0, 1.5f}, .5f), 0, GUN[DOG])); for (Enemy& e : s.enemies) if (e.alive() && e.type == EnemyType::RoboDog && e.team == TEAM_PLAYERS) pv(s).eh[enemy_index(s, e)].gun = WeaponSlot{GUN[DOG], 0, 0, (u16)wdef(GUN[DOG]).mag, (u16)wdef(GUN[DOG]).mag}; }
    if (kind == DRONE) place(ai_spawn_ally(s, EnemyType::Drone, post + vec3{0, 0, 1.f}, 0, GUN[DRONE]));
    CHECK(kind == ALONE || (int)ours.size() == (kind == SENTRIES ? 2 : 1), "%s: %zu stand there", NAME[kind], ours.size()); m.run(2); s.wave.timer = 0; m.tick();
    auto alive = [&] { int n = 0; for (const Enemy& e : s.enemies) if (e.alive() && e.state != EState::Knocked && e.team == TEAM_PLAYERS && std::find(ours.begin(), ours.end(), e.id) != ours.end()) n++; return n; };
    const char* why = std::getenv("BF_WHY"); std::map<u16, f32> had; f32 lasted = 0;      // BF_WHY=1: every hit of more than 60 health on what stands there for us
    while (s.wave.phase == Phase::Fight && s.wave.elapsed < 300) { who.play(m, 0); m.tick(); if (s.wave.phase == Phase::Fight) lasted = s.wave.elapsed; if (why) for (const Enemy& e : s.enemies) if (e.team == TEAM_PLAYERS && e.active()) { f32& h = had.try_emplace(e.id, e.hp).first->second; if (h - e.hp > 60) { int boom = -1; for (const SimEvent& v : m.last) if (v.type == Ev::Explosion) boom = (int)v.c; std::printf("    wave %d seed %d, %.0f s: %s loses %.0f of %.0f, explosion %d\n", wave, (int)seed, s.wave.elapsed, edef(e.type).name, h - e.hp, h, boom); } h = e.hp; } if (alive()) w.lived = lasted; for (const SimEvent& e : m.last) if (e.type == Ev::Kill) { w.all++; if ((WeaponId)(e.c >> 16 & 0xff) == GUN[kind] && kind) { w.kills++; w.pays += edef((EnemyType)(e.c & 0xff)).reward_body; } } else if (e.type == Ev::PlayerHurt) w.hurt += e.f; else if (e.type == Ev::PlayerDown) w.lost++; }
    w.seconds = lasted; w.gone = (int)ours.size() - alive(); for (const Enemy& e : s.enemies) if (e.alive() && e.type == EnemyType::Sentry) w.rounds += e.rounds; return w;
}
int main(int argc, char** argv) {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    const int each = argc > 1 ? std::max(1, atoi(argv[1])) : 3; std::vector<int> waves{12, 22, 42}; if (argc > 2) waves = {atoi(argv[2])}; const int n = (int)waves.size() * KINDS * each;
    const auto all = side_by_side<Worth>(n, 8, [&](int i) { return one(i / each % KINDS, waves[(size_t)(i / (each * KINDS))], 501 + (u64)(i % each)); });
    std::printf("  wave  helper             kills of all    pays   lives for   gone  rounds left | the player: damage  falls  the wave takes\n");
    for (size_t v = 0; v < waves.size(); v++) for (int k = 0; k < KINDS; k++) { Worth t; for (int i = 0; i < each; i++) { const Worth& q = all[v * KINDS * (size_t)each + (size_t)(k * each + i)]; t.kills += q.kills; t.all += q.all; t.pays += q.pays; t.lost += q.lost; t.gone += q.gone; t.rounds += q.rounds; t.lived += q.lived; t.seconds += q.seconds; t.hurt += q.hurt; }
        const f32 f = 1.f / (f32)each; std::printf("  %4d  %-17s %6.1f %6.1f %7.0f $ %8.0f s %6.1f %8.0f     | %18.0f %6.1f %10.0f s\n", waves[v], NAME[k], t.kills * f, t.all * f, t.pays * f, t.lived * f, t.gone * f, t.rounds * f, t.hurt * f, t.lost * f, t.seconds * f); }
    return finish("worth");
}
