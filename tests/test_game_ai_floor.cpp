// Down, and nobody there to help: can people really get back to their feet with two kills? In the middle of a fight in the real store somebody is knocked down and goes on with the pistol.
//   test_game_ai_floor [fights per kind] [one wave]
#include "test_game_ai_kit.h"
struct Fight { int fails = 0, checks = 0; int skill = 0, wave = 0, end = 0; f32 took = 0, had = 0, one = 0, quiet = 0, hurt = 0, near_at = 0; int alive = 0, shots = 0, hits = 0, kills = 0; };      // end: 0 back up by two kills, 1 out, 2 the wave was over first
static MapData store;
static Fight fight(int skill, int wave, u64 seed) {
    Match m(seed, 1, store); Sim& s = m.s; Person who; who.skill = (Skill)skill; who.floor = true; Player& p = s.players[0]; Fight r; r.skill = skill; r.wave = wave;
    if (wave > 4) { p.weapons[1] = {WeaponId::AssemblyRequired, 0, 0, 30, 180}; p.cur = 1; loadout_changed(p); } waves_begin_prep(s, wave, 0); m.tick(); f32 busy = 0;
    for (int i = 0; i < 60 * 200 && s.wave.phase == Phase::Fight; i++) {                    // until somebody shoots at him and there are a few more about
        who.play(m, 0); if (p.health < 60) p.health = 60; m.tick(); bool seen = false; for (int k = 0; k < MAX_ENEMIES; k++) seen |= s.enemies[k].hostile() && s.ai->minds[k].sees; busy = seen ? busy + TICK : 0; if (busy > .5f + .3f * (f32)(seed % 7) && s.wave.elapsed > 14.f && s.wave.alive >= 2 && p.can_fight()) break;
    }
    if (s.wave.phase != Phase::Fight) { r.end = 2; return r; }
    int by = -1; f32 near = 1e9f; for (const Enemy& e : s.enemies) if (e.hostile() && dist(e.pos, p.body.pos) < near) { near = dist(e.pos, p.body.pos); by = e.id; } p.spawn_protect = 0; p.shield = 0; p.plate_hp = 0; p.plates = 0; r.near_at = near; r.alive = s.wave.alive; const int kills = p.kills, shots = who.shots, hits = who.hits; sim_hurt_player(s, 0, 1e5f, p.eye_pos() + vec3{0, 0, -3}, by); r.had = p.bleed;
    CHECK(p.stance == Stance::Downed && std::fabs(p.bleed - down_time(wave)) < .01f && p.redeem == 0, "wave %d: on the floor with %.1f s", wave, p.bleed); f32 gap = 0;
    while (p.stance == Stance::Downed && r.took < 70) {
        who.play(m, 0); m.tick(); who.count(m, 0); r.took += TICK; bool seen = false; for (const Enemy& e : s.enemies) seen |= e.hostile() && sim_sight(s, p.eye_pos(), TestBot::chest(e)) && who.bot.clear(s, p.eye_pos(), TestBot::chest(e)); gap = seen ? 0 : gap + TICK; r.quiet = std::max(r.quiet, gap); if (p.redeem > .4f && !r.one) r.one = r.took;
        for (const SimEvent& e : m.last) if (e.type == Ev::PlayerHurt && e.a == 0) r.hurt += e.f; if (s.wave.phase != Phase::Fight && p.stance == Stance::Downed) { r.end = 2; break; }
    }
    r.kills = p.kills - kills; r.shots = who.shots - shots; r.hits = who.hits - hits; if (p.stance != Stance::Dead && s.wave.phase != Phase::Fight && r.kills < STAND_KILLS) r.end = 2; if (r.end != 2) r.end = p.stance == Stance::Dead ? 1 : 0;
    if (r.end == 0) { CHECK(p.can_fight() && p.health == REVIVE_HP && p.bleed == 0 && p.spawn_protect > 1, "up with %.0f health after %d kills", p.health, r.kills); CHECK(s.wave.phase == Phase::Fight || s.wave.phase == Phase::Prep, "the match goes on"); }
    if (r.end == 1) CHECK(std::fabs(r.took - down_time(wave)) < .2f, "wave %d: out after %.1f s instead of %.0f", wave, r.took, down_time(wave)); return r;
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    const int each = argc > 1 ? std::max(1, atoi(argv[1])) : 8; std::vector<int> waves{2, 5, 7, 8, 10, 13, 16, 20}; if (argc > 2) waves = {atoi(argv[2])};
    const auto all = side_by_side<Fight>((int)waves.size() * 3 * each, 4, [&](int i) { return fight(i % 3, waves[(size_t)(i / 3) / (size_t)each], 300 + (u64)i); });
    std::puts("  wave            time   back up by two kills   seconds to the first and the second   nobody in sight for   shots, hits   enemies about, the nearest"); int up_first = 0, n_first = 0;
    for (const int w : waves) for (int k = 0; k < 3; k++) {
        int n = 0, up = 0, over = 0, shots = 0, hits = 0; f32 one = 0, two = 0, quiet = 0, alive = 0, near = 0; for (const Fight& f : all) if (f.wave == w && f.skill == k) { if (f.end == 2) { over++; continue; } n++; up += f.end == 0; quiet += f.quiet; shots += f.shots; hits += f.hits; alive += (f32)f.alive; near += f.near_at; if (f.end == 0) one += f.one, two += f.took; }
        if (!n) continue; std::printf("  %4d %8s %5.0f s   %2d of %2d%s   %21.0f %5.0f   %28.0f s   %8d %5d   %10.1f %8.1f m\n", w, SKILL[k], down_time(w), up, n, over ? strf(", %d over", over).c_str() : "        ", one / (f32)std::max(1, up), two / (f32)std::max(1, up), quiet / (f32)n, shots / n, hits / n, alive / (f32)n, near / (f32)n); if (w <= 10 && k > 0) { up_first += up; n_first += n; }
    }
    if (n_first > 20) CHECK(up_first * 10 >= n_first * 6, "average and good people get up in only %d of %d fights of the first shift", up_first, n_first); return finish("floor");
}
