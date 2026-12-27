// Bombs: from wave 6 on some of every class wear one, only the looters never do. They fight like the others; once such a one is dead it beeps for five and a half seconds and blows up.
#include "test_game_ai_kit.h"
#include "game/replication_rows.h"
using E = EnemyType;
static MapData store;
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 8) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); for (Player& p : m.s.players) p.spawn_protect = 0; }
static void kill(Sim& s, Enemy& e, int by, Hurt kind = Hurt::Bullet) { sim_hurt_enemy(s, e, 5000, HIT_BODY, e.pos + vec3{0, 1.2f, 0}, {0, 0, -1}, by, WeaponId::AssemblyRequired, (u8)kind); }
static const SimEvent* boom(const Match& m) { for (const SimEvent& e : m.last) if (e.type == Ev::Explosion && e.c == (u32)Boom::Bomber) return &e; return nullptr; }

static Enemy* bomber(Match& m, vec3 at, f32 yaw, E type = E::Assault) { Enemy* e = m.foe(type, at, yaw); if (e) e->flags |= EF_BOMB; return e; }
static void like_the_others() {
    // as long as he lives nothing gives him away: no lamp, no beep
    for (u64 seed = 1; seed < 5; seed++) { Match m(seed); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = bomber(m, SPOT + vec3{0, 0, -10}, PI); if (!e) { CHECK(false, "he came"); continue; } const u16 id = e->id; int shots = 0; bool lit = false, went = false;
        for (int i = 0; i < 60 * 15; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; m.tick(); const Enemy* q = enemy_by_id(s, id); lit |= !q || bomb_lit(*q) || q->rounds; went |= boom(m) != nullptr; for (const SimEvent& v : m.last) shots += v.type == Ev::EnemyShot && v.a == (i16)id; }
        CHECK(!lit && !went, "alive he neither beeps nor blows up"); CHECK(shots > 5, "he shoots like the others: %d shots in 15 s", shots); }
}
static void beeps() {
    f32 was = 0, last = 0, gap = 9; int n = 0; for (int i = 0; i <= (int)(BOMB_BEEP_S * 1000); i++) { const f32 t = i * .001f, k = bomb_beeps(t); CHECK(k >= was, "the beeps run on"); if ((int)k > (int)was) { CHECK(t - last <= gap + .002f, "they get faster: %.3f after %.3f s", t - last, gap); gap = t - last; last = t; n++; } was = k; }
    std::printf("%d beeps, the last two %.0f ms apart\n", n + 1, gap * 1000); CHECK(n + 1 >= 22 && n + 1 <= 32 && gap > .07f && gap < .12f, "%d beeps, %.3f s", n + 1, gap);
}
static void after_his_death() {
    Match m(11, 2); quiet(m); Sim& s = m.s; const vec3 at = SPOT + vec3{0, 0, -8}; m.put(0, SPOT + vec3{0, 0, 3}, NORTH); m.put(1, at + vec3{3.f, 0, 0}, NORTH); Enemy* e = bomber(m, at, PI); Enemy* f = m.foe(E::Assault, at + vec3{-3.f, 0, 0}, PI); Enemy* far = m.foe(E::Assault, at + vec3{0, 0, -12}, PI); if (!e || !f || !far) { CHECK(false, "they came"); return; }
    const u16 id = e->id, fi = f->id, ri = far->id; f->hp = f->hp_max = 140; const auto hold = [&] { s.wave.timer = 1e6f; for (int i = 0; i < 2; i++) if (s.players[i].health > 0 && !boom(m)) s.players[i].health = PLAYER_HP; for (u16 q : {fi, ri}) if (Enemy* x = enemy_by_id(s, q); x && x->alive()) { x->pos = q == fi ? at + vec3{-3.f, 0, 0} : at + vec3{0, 0, -12}; pv(s).mh[enemy_index(s, *x)] = MachineHost{}; } s.players[1].body.pos = at + vec3{3.f, 0, 0}; };
    const int money = s.players[0].money, kills = s.players[0].kills; kill(s, *e, 0); CHECK(e->state == EState::Dying && s.players[0].kills == kills + 1 && s.players[0].money > money, "he is dead and paid for"); CHECK(bomb_lit(*e), "the lamp is lit at once"); int ticks = 0, lit = 0, dark = 0; u16 least = 999;
    const SimEvent* b = nullptr; while (!(b = boom(m)) && ticks < 600) { hold(); m.tick(); ticks++; if (const Enemy* q = enemy_by_id(s, id); q && q->state == EState::Dying) { (bomb_lit(*q) ? lit : dark)++; CHECK(q->rounds > 0 && q->rounds <= least, "the clock runs down: %d after %d", q->rounds, least); least = q->rounds; } }
    CHECK(b && std::abs(ticks - (int)(BOMB_BEEP_S * 60)) <= 2, "it goes off after %.2f s", ticks / 60.f); CHECK(lit > 100 && dark > 100, "the lamp blinks: %d ticks lit, %d dark", lit, dark); if (!b) return; CHECK(dist_xz(b->pos, at) < .5f && b->a == -1, "where he lies, and nobody's: %d", b->a);
    const Enemy* x = enemy_by_id(s, fi); CHECK(!x || !x->alive(), "his own people die, too"); CHECK(s.players[0].kills == kills + 2, "whoever shot him is paid for them: %d kills", s.players[0].kills - kills); const Enemy* y = enemy_by_id(s, ri); CHECK(y && y->alive(), "far away nothing happens");
    const f32 hurt = PLAYER_HP - s.players[1].health; std::printf("it went off after %.2f s and took %.0f health from a player 3 m away\n", ticks / 60.f, hurt); CHECK(hurt > 40 && hurt < 100, "a friend 3 m away loses %.0f", hurt); CHECK(s.players[0].health > 95, "11 m away it does nothing"); m.run(1.2f); CHECK(!enemy_by_id(s, id), "nothing is left of him");
}
static void chain() {      // a blast sets it off at once; our own dog takes no more than we do; the one who shot him is not spared; nobody dies of it at the edge
    { Match m(12); quiet(m); m.put(0, SPOT + vec3{0, 0, 6}, NORTH); Enemy* e = bomber(m, SPOT + vec3{0, 0, -8}, PI); if (e) kill(m.s, *e, 0, Hurt::Blast); int t = 0; while (!boom(m) && t < 600) { m.tick(); t++; } CHECK(t <= 21, "killed by a blast he goes off after %d ticks", t); }
    { Match m(13); quiet(m); Sim& s = m.s; const vec3 at = SPOT + vec3{0, 0, -8}, me = at + vec3{-4.f, 0, 0}; m.put(0, me, NORTH); Player& p = s.players[0]; p.callins[0] = CallinId::RoboDog; Request r; callin_start(s, 0, r); Enemy* dog = nullptr; for (Enemy& q : s.enemies) if (q.alive() && q.type == E::RoboDog && q.team == TEAM_PLAYERS) dog = &q; Enemy* e = bomber(m, at, PI); if (!dog || !e) { CHECK(false, "the dog came"); return; }
      const u16 di = dog->id; const f32 had = dog->hp + dog->armor; kill(s, *e, 0); int t = 0; while (!boom(m) && t < 600) { s.wave.timer = 1e6f; p.health = PLAYER_HP; p.body.pos = me; if (Enemy* q = enemy_by_id(s, di)) q->pos = at + vec3{2.f, 0, 0}; m.tick(); t++; } const Enemy* q = enemy_by_id(s, di);
      CHECK(q && q->alive() && had - q->hp - q->armor > 30 && had - q->hp - q->armor < 230, "our dog 2 m away loses %.0f of %.0f", q ? had - q->hp - q->armor : -1, had); CHECK(p.health < 80 && p.health > 20, "whoever shot him is not spared, 4 m away: %.0f left", p.health); }
    { Match m(14); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = bomber(m, SPOT + vec3{0, 0, -20}, PI); if (!e) return; kill(s, *e, 0); m.run(2); const u16 at = e->rounds; s.paused = 1; m.run(3); CHECK(e->state == EState::Dying && e->rounds == at, "in a pause the clock stands: %d and %d", at, e->rounds); s.paused = 0; m.run(.1f); int t = 0; while (!boom(m) && t < 600) { m.tick(); t++; } CHECK(t < 60 * 7, "afterwards it goes on"); }
}
// Every class can wear one, and with each of them it goes off the same way. A robot dog does not lie there waiting for somebody to turn it around.
static void every_class() {
    for (const E type : {E::Assault, E::Specialist, E::Marksman, E::Riot, E::Heavy, E::Handler, E::Dog, E::RoboDog, E::Paratrooper, E::Juggernaut}) for (const Hurt how : {Hurt::Bullet, Hurt::Blast}) {
        Match m(20 + (u64)type); quiet(m); Sim& s = m.s; m.put(0, SPOT + vec3{0, 0, 8}, NORTH); Enemy* e = bomber(m, SPOT + vec3{0, 0, -8}, PI, type); if (!e) { CHECK(false, "%s came", edef(type).name); continue; } const u16 id = e->id; m.run(.3f); const int kills = s.players[0].kills; const vec3 at = e->pos;
        for (int i = 0; i < 9 && e->alive(); i++) sim_hurt_enemy(s, *e, 50000, HIT_BODY, e->pos + vec3{0, .4f, 0}, {0, 0, -1}, 0, WeaponId::AssemblyRequired, (u8)how);
        CHECK(e->state == EState::Dying && s.players[0].kills == kills + 1, "%s is dead: state %d", edef(type).name, (int)e->state); int t = 0, booms = 0, first = 0; bool lines = false, odd = false; while (t < 60 * 8) { s.wave.timer = 1e6f; m.tick(); t++; if (boom(m)) { if (!booms++) first = t; } const Enemy* q = enemy_by_id(s, id); odd |= q && q->state != EState::Dying && q->state != EState::Dead; for (const SimEvent& v : m.last) lines |= v.type == Ev::Announce && v.a == (i16)Line::DogLost; }
        CHECK(booms == 1 && std::abs(first - (how == Hurt::Blast ? 19 : (int)(BOMB_BEEP_S * 60))) <= 3, "%s goes off %d time(s), after %.2f s", edef(type).name, booms, first / 60.f); CHECK(!odd && !lines, "%s: nobody can start it again, and nobody mourns it", edef(type).name); CHECK(!enemy_by_id(s, id), "nothing is left"); (void)at;
    }
    // shot off the rope he falls, and beeps on the floor
    Match m(41); quiet(m); Sim& s = m.s; m.put(0, SPOT + vec3{0, 0, 8}, NORTH); Enemy* e = nullptr; for (int k = 0; k < 40 && !e; k++) { e = ai_spawn(s, E::Paratrooper, SPOT + vec3{(f32)(k % 8) * 1.5f - 5.f, 0, -8.f - (f32)(k / 8) * 1.5f}, PI, 8, true); if (e && (e->rope_y < 4.f || e->pos.y > .3f)) { *e = Enemy{}; e = nullptr; } } if (!e) { CHECK(false, "no place for a rope"); return; } e->flags |= EF_BOMB; const u16 id = e->id; m.run(.2f); CHECK(e->rope_y > 2, "he hangs %.1f m high", e->rope_y); kill(s, *e, 0); const f32 high = e->rope_y; m.run(1.5f); const Enemy* q = enemy_by_id(s, id); CHECK(q && q->rope_y == 0 && q->state == EState::Dying, "from %.1f m he has fallen to %.1f m", high, q ? q->rope_y : -1.f);
    const SimEvent* b = nullptr; for (int t = 0; t < 60 * 6 && !b; t++) { m.tick(); b = boom(m); } CHECK(b && b->pos.y < 1.f, "and goes off on the floor: %.2f m", b ? b->pos.y : -1.f);
}
static void waves() {
    int all = 0, by[(int)E::COUNT] = {}, of[(int)E::COUNT] = {};
    for (int w = 1; w <= 40; w++) for (int players = 1; players <= 4; players++) {
        const WaveDef d = wave_def(w, players), again = wave_def(w, players); int worn = 0, who = 0, divers = 0, drones = 0, rushers = 0; CHECK(d.spawns.size() == again.spawns.size(), "wave %d is always the same", w);
        for (size_t g = 0; g < d.spawns.size(); g++) { const WaveSpawn& q = d.spawns[g]; int n = 0; for (int i = 0; i < q.count; i++) n += carries(q, i); CHECK(n == q.bombs && q.bombs == again.spawns[g].bombs, "wave %d, group %zu: %d of %d", w, g, n, q.bombs); if (q.type == E::Drone) { (q.bombs ? divers : drones) += q.count; CHECK(!q.bombs || q.bombs == q.count, "all or none"); continue; } if (q.type == E::Looter && q.bombs) { CHECK(q.bombs == q.count, "all or none"); rushers += q.count; continue; } worn += q.bombs; who += q.count; if (w >= 6) { by[(int)q.type] += q.bombs; of[(int)q.type] += q.count; } CHECK(q.type != E::Looter || !q.bombs, "no looter wears one"); }
        if (w < 6) CHECK(!worn && !divers, "none in wave %d", w); else CHECK(worn >= 2 && worn * 100 <= who * 36, "wave %d with %d players: %d of %d wear a bomb", w, players, worn, who); if (players == 1) all += worn;
        int l_worn = 0, l_div = 0, l_rush = 0, l_all = 0; for (const WaveLine& l : wave_lines(d)) (l.what == WaveLine::Bombs ? l_worn : l.what == WaveLine::Divers ? l_div : l.what == WaveLine::Rushers ? l_rush : l_all) += l.n; CHECK(l_worn == worn && l_div == divers && l_rush == rushers && l_all == who + drones, "the list of wave %d says %d, %d and %d", w, l_worn, l_div, l_all);
    }
    std::printf("%d in 40 waves for one player. Share:", all); for (const E t : {E::Assault, E::Specialist, E::Marksman, E::Riot, E::Heavy, E::Handler, E::Dog, E::RoboDog, E::Paratrooper, E::Juggernaut}) { std::printf(" %s %d%%", edef(t).name, by[(int)t] * 100 / std::max(1, of[(int)t])); CHECK(by[(int)t] * 100 >= of[(int)t] * 12 && by[(int)t] * 100 <= of[(int)t] * 70, "%s: %d of %d", edef(t).name, by[(int)t], of[(int)t]); } std::puts("");
    // and they really come like that: everybody who sets foot on the lot falls at once
    for (const int wave : {7, 8, 10}) { const WaveDef d = wave_def(wave, 2); int want = 0, divers = 0; for (const WaveSpawn& q : d.spawns) (q.type == E::Drone ? divers : want) += q.bombs; Match m(300 + wave, 2); m.strict = false; Sim& s = m.s; waves_begin_prep(s, wave, 0); m.tick(); std::map<u16, bool> seen; int got = 0, dive = 0, looters = 0;
        while (s.wave.phase == Phase::Fight && s.wave.elapsed < 400) { for (Player& p : s.players) { p.spawn_protect = 9; p.health = PLAYER_HP; } for (Enemy& e : s.enemies) if (e.hostile()) { if (!seen[e.id]) { seen[e.id] = true; got += wears_bomb(e); dive += dives(e); looters += e.type == E::Looter && (e.flags & EF_BOMB); } sim_hurt_enemy(s, e, 1e6f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0); } m.tick(); }
        std::string rest; for (const Enemy& e : s.enemies) if (e.active()) rest += strf(" %s(%d, %.0f)", edef(e.type).name, (int)e.state, e.hp); CHECK(s.wave.phase == Phase::Prep || s.wave.phase == Phase::Victory, "wave %d ends: phase %d after %.0f s, %d to come:%s", wave, (int)s.wave.phase, s.wave.elapsed, s.wave.to_spawn, rest.c_str()); CHECK(got == want && dive == divers && !looters, "wave %d: %d bombs came (%d), %d kamikazes (%d)", wave, got, want, dive, divers); }
}
static void a_guest_sees_the_same() {
    Match m(15, 2); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); m.put(1, SPOT + vec3{2, 0, 0}, NORTH); Enemy* e = bomber(m, SPOT + vec3{0, 0, -14}, PI); if (!e) { CHECK(false, "he came"); return; } const int k = enemy_index(s, *e); kill(s, *e, 0); Sim g; sim_init(g, *s.map, 15, false); int other = 0;
    for (int i = 0; i < 300; i++) { m.tick(); WorldState now; world_pack(s, 1, nullptr, now); Enemy q; rep::enemy_from(now.row(RK_ENEMY, k), s.tick, q); other += !wears_bomb(q) || q.state != EState::Dying || q.rounds != e->rounds || bomb_lit(q) != bomb_lit(*e); } CHECK(!other, "%d of 300 pictures differ", other);
}
int main() {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    like_the_others(); beeps(); after_his_death(); chain(); every_class(); waves(); a_guest_sees_the_same(); return finish("test_game_bomber");
}
