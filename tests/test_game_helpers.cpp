// Our own drone and our own robot dog: what they do in whole waves, how long they last, and what the host can choose about them.
//   test_game_helpers                    the rules, and a short match with each of them
//   test_game_helpers <matches> [last wave] [first wave]      what a helper does in every wave, next to a match without one
#include "test_game_ai_kit.h"
using E = EnemyType;
static MapData store;
struct Day { f32 seconds = 0, by_him = 0, by_us = 0, hurt = 0, lasted = 0; int his = 0, ours = 0, lost = 0, bought = 0, downs = 0; };
struct Result { int fails = 0, checks = 0; Day day[41]; };
static Enemy* call_in(Sim& s, int pid, CallinId id) {
    Player& p = s.players[pid]; const CallinId was = p.callins[0]; p.callins[0] = id; Request r; r.arg = 0; const bool ok = callin_start(s, pid, r); p.callins[0] = was; if (!ok) return nullptr;
    Enemy* e = nullptr; for (Enemy& q : s.enemies) if (q.alive() && q.team == TEAM_PLAYERS && q.owner == pid && q.type == (id == CallinId::Drone ? E::Drone : E::RoboDog)) e = &q; return e;
}
// One player with one helper, which he buys anew at the beginning of every wave when he has lost it.
static Result whole_shift(int skill, CallinId with, u64 seed, int first, int last) {
    Match m(seed, 1, store); Result r; Sim& s = m.s; Person who; who.skill = (Skill)skill; if (first > 1) { s.wave.number = first; Player& p = s.players[0]; p.money = 700 * first; p.weapons[1] = {WeaponId::AssemblyRequired, 0, 0, 30, 180}; p.cur = 1; }
    int id = -1, tried = 0; bool shot = false; f32 born = 0;
    for (long t = 0; t < 60l * 60 * 60; t++) {
        who.play(m, 0); m.tick(); const int n = std::clamp(s.wave.number, 0, 40); Day& d = r.day[n]; const bool fight = s.wave.phase == Phase::Fight; if (fight) d.seconds += TICK;
        if (with != CallinId::None && fight && id < 0 && tried != n && s.wave.elapsed > 1 && s.players[0].can_fight()) if (Enemy* e = call_in(s, 0, with)) { id = e->id; tried = n; d.bought++; born = (f32)s.time; }
        for (const SimEvent& e : m.last) {
            if (e.type == Ev::EnemyShot) shot = id >= 0 && e.a == (i16)id;
            if ((e.type == Ev::BloodHit || e.type == Ev::ArmorHit) && e.c == 0) (shot ? d.by_him : d.by_us) += e.f;
            if (e.type == Ev::Kill && e.a == 0) (shot ? d.his : d.ours)++;
            if (e.type == Ev::PlayerHurt) d.hurt += e.f; if (e.type == Ev::PlayerDown) d.downs++; if (e.type == Ev::PlayerShot || e.type == Ev::Explosion) shot = false;
        }
        shot = false; if (id >= 0) { const Enemy* e = enemy_by_id(s, (u16)id); if (!e || !e->alive() || e->state == EState::Knocked) { d.lost++; d.lasted += (f32)s.time - born; id = -1; } }
        if ((n >= last && s.wave.phase != Phase::Fight && d.seconds > 0) || n > last || s.wave.phase == Phase::Defeat) break;
        if (fight && s.wave.elapsed > 600) break;
    }
    return r;
}
static void table(int each, int last, int first, int skill) {
    static const CallinId KIND[] = {CallinId::None, CallinId::Drone, CallinId::RoboDog}; static const char* NAME[] = {"nobody", "drone", "robot dog"}; const auto all = side_by_side<Result>(each * 3, 4, [&](int i) { return whole_shift(skill, KIND[i % 3], 501 + (u64)(i / 3), first, last); });
    std::printf("%s, 1 player. In every wave with nobody | with a drone | with a robot dog: seconds, health lost; what the helper did: damage, kills, share of all damage, lost after\n", SKILL[skill]);
    for (int w = first; w <= last; w++) {
        std::printf("  %3d", w);
        for (int k = 0; k < 3; k++) { Day d; int n = 0; for (int i = k; i < each * 3; i += 3) if (const Day& q = all[(size_t)i].day[w]; q.seconds > 0) { n++; d.seconds += q.seconds; d.by_him += q.by_him; d.by_us += q.by_us; d.hurt += q.hurt; d.his += q.his; d.ours += q.ours; d.lost += q.lost; d.lasted += q.lasted; } if (!n) { std::printf(" |"); continue; }
            const f32 f = 1.f / (f32)n; std::printf(" | %4.0fs %5.0f", d.seconds * f, d.hurt * f); if (k) { std::printf("  %5.0f %4.1f %3.0f%%", d.by_him * f, (f32)d.his * f, 100.f * d.by_him / std::max(1.f, d.by_him + d.by_us)); if (d.lost) std::printf(" lost %d/%d %3.0fs", d.lost, n, d.lasted / (f32)d.lost); else std::printf("              "); } }
        std::printf("\n");
    }
    for (int k = 1; k < 3; k++) { f32 a = 0, b = 0; int c = 0, o = 0; for (int i = k; i < each * 3; i += 3) for (int w = first; w <= last; w++) { const Day& q = all[(size_t)i].day[w]; a += q.by_him; b += q.by_us; c += q.his; o += q.ours; } std::printf("  %s: %.0f %% of the damage, %.0f %% of the kills\n", NAME[k], 100.f * a / std::max(1.f, a + b), 100.f * (f32)c / (f32)std::max(1, c + o)); }
}
// ---- the rules ----
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 6) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); m.s.players[0].spawn_protect = 0; }
static f32 bite(Sim& s, Enemy& e, f32 damage, int by, Hurt kind) { const f32 was = e.hp + e.armor; sim_hurt_enemy(s, e, damage, HIT_BODY, e.pos, {0, 0, -1}, by, by >= 0 ? WeaponId::AssemblyRequired : WeaponId::ExpressLane, (u8)kind); return was - e.hp - e.armor; }
static void toughness() {
    Match m(31); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* d = call_in(s, 0, CallinId::Drone); Enemy* r = call_in(s, 0, CallinId::RoboDog); CHECK(d && r, "both came"); if (!d || !r) return; CHECK(d->hp == DRONE_HP && r->hp == DOG_HP && r->armor == DOG_ARMOR, "health %.0f, %.0f + %.0f", d->hp, r->hp, r->armor);
    f32 lost[2][4]; for (int k = 0; k < 2; k++) for (int t = 0; t < 4; t++) { Enemy& e = k ? *r : *d; s.helper[k].tough = (u8)t; e.hp = e.hp_max; e.armor = k ? DOG_ARMOR : 0; lost[k][t] = bite(s, e, 20, -1, Hurt::Bullet); }
    for (int k = 0; k < 2; k++) CHECK(std::fabs(lost[k][0] - 2 * lost[k][1]) < .1f && std::fabs(lost[k][2] * 2 - lost[k][1]) < .1f && lost[k][3] == 0, "%s: %.1f %.1f %.1f %.1f lost by the same bullet", k ? "dog" : "drone", lost[k][0], lost[k][1], lost[k][2], lost[k][3]);
    s.helper[0] = s.helper[1] = {}; d->hp = DRONE_HP; CHECK(bite(s, *d, 50, 0, Hurt::Bullet) == 0 && bite(s, *d, 50, 0, Hurt::Blast) == 0, "our own shots never hurt our drone"); s.helper[1].tough = 3; CHECK(bite(s, *r, 500, -1, Hurt::Blast) == 0 && r->alive(), "an unbreakable dog survives a tank shell");
    s.helper[1].tough = 1; bite(s, *d, 5000, -1, Hurt::Bullet); m.tick(); const SimEvent* v = m.find(Ev::DroneDown); CHECK(!d->alive() && v, "the drone can be shot down"); std::printf("one bullet of 20 costs a drone %.1f of %.0f, a dog %.1f of %.0f\n", lost[0][1], DRONE_HP, lost[1][1], DOG_HP + DOG_ARMOR);
}
static void clocks() {
    Match m(32); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); s.helper[0] = {1, 1, 1}; s.helper[1] = {2, 1, 1}; Enemy* d = call_in(s, 0, CallinId::Drone); Enemy* r = call_in(s, 0, CallinId::RoboDog); if (!d || !r) { CHECK(false, "both came"); return; } const u16 di = d->id, ri = r->id;
    CHECK(s.wave.phase == Phase::Prep, "it begins in a break"); m.run(5); const int a = d->rounds; CHECK(a == 60 && r->rounds == 120, "in a break the clock stands: %d and %d s", a, r->rounds);
    s.wave.phase = Phase::Fight; s.wave.to_spawn = s.wave.total = 1; s.wave.killed = s.wave.alive = 0; const auto keep = [&] { s.wave.phase = Phase::Fight; s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; }; for (int i = 0; i < 60 * 30; i++) { keep(); m.tick(); } CHECK(std::abs(d->rounds - 30) <= 1 && std::abs(r->rounds - 90) <= 1, "after 30 s: %d and %d s left", d->rounds, r->rounds);
    s.helper[0].minutes = 0; keep(); m.tick(); CHECK(d->rounds == 0 && d->alive(), "the host can take the clock away again"); s.helper[0].minutes = 1; bool said = false; for (int i = 0; i < 60 * 32; i++) { keep(); m.tick(); for (const SimEvent& e : m.last) said |= e.type == Ev::Announce && e.c == (u32)Line::DroneLost; } const Enemy* q = enemy_by_id(s, di); CHECK((!q || !q->alive()) && said, "after a minute of fighting the drone is gone, and somebody says so");
    // a repaired dog does not start its clock again, and one whose time is over cannot be started again
    r = enemy_by_id(s, ri); CHECK(r && r->alive() && r->rounds > 20, "the dog has two minutes"); if (!r) return; const int before = r->rounds; bite(s, *r, 5000, -1, Hurt::Bullet); CHECK(r->state == EState::Knocked, "knocked out"); const f32 age = pv(s).eh[enemy_index(s, *r)].age; CHECK(age > 50, "its clock is remembered: %.0f s", age);
    m.put(0, r->pos + vec3{0, 0, 1.f}, NORTH); m.look_at(0, r->pos + vec3{0, .4f, 0}); m.press(0, BTN_USE); for (int i = 0; i < 60 * 6 && r->state == EState::Knocked; i++) { keep(); m.tick(); } m.cmd[0].down = 0; for (int i = 0; i < 60 * 3; i++) { keep(); m.tick(); } CHECK(r->alive() && r->state != EState::Knocked && r->rounds > 0 && r->rounds <= before, "repaired, %d s of %d left", r->rounds, before);
    for (int i = 0; i < 60 * 70; i++) { keep(); m.tick(); if (!enemy_by_id(s, ri) || !r->alive()) break; } CHECK(!enemy_by_id(s, ri) || r->state == EState::Dying || r->state == EState::Dead, "its time is over for good, state %d", (int)r->state);
}
static void started_again() {      // a dog of theirs that is started again counts like a bought one: as many as the host allows, no more
    for (const int most : {1, 2, 3}) for (int had = 0; had < 4; had++) {
        Match m(35); m.strict = false; quiet(m); Sim& s = m.s; s.caps.n[(int)Cap::Dogs] = 4; m.put(0, SPOT, NORTH); int n = 0; for (int i = 0; i < had; i++) n += ai_spawn_ally(s, E::RoboDog, SPOT + vec3{-3.f + 1.5f * (f32)i, 0, 3.f}, 0, WeaponId::ExpressLane) != nullptr; s.caps.n[(int)Cap::Dogs] = (u8)most;
        Enemy* e = m.foe(E::RoboDog, SPOT + vec3{0, 0, -1.1f}, 0); CHECK(e && n == had, "they stand there"); if (!e) continue; sim_hurt_enemy(s, *e, 1e5f, HIT_BODY, e->pos, {}, 0, WeaponId::AssemblyRequired, 0); CHECK(e->state == EState::Knocked, "it lies there"); const u16 id = e->id; m.look_at(0, e->pos + vec3{0, .4f, 0}); m.press(0, BTN_USE); for (int i = 0; i < 60 * 7; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; m.tick(); } m.cmd[0].down = 0;
        const Enemy* q = enemy_by_id(s, id); const bool ours = q && q->team == TEAM_PLAYERS; CHECK(ours == (had < most), "%d of %d there already: %s", had, most, ours ? "started" : "refused");
    }
}
static void eyes_and_power() {
    f32 dealt[4] = {}; int marked = 0, tries = 0; for (int p = 0; p < 4; p++) for (u64 seed = 41; seed < 45; seed++) {
        Match m(seed); quiet(m); Sim& s = m.s; s.helper[0].power = (u8)p; m.put(0, SPOT, NORTH); Enemy* d = call_in(s, 0, CallinId::Drone); if (!d) { CHECK(false, "a drone came"); continue; } Enemy* f = m.foe(E::Looter, SPOT + vec3{0, 0, -9}, 0); f->hp = f->hp_max = 1e6f; const u16 id = f->id; m.s.players[0].yaw = PI;
        for (int i = 0; i < 60 * 12; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; s.players[0].yaw = PI; s.players[0].weapons[s.players[0].cur].mag = 0; m.tick(); if (i > 60) { tries++; const Enemy* q = enemy_by_id(s, id); marked += q && q->flags & EF_SEEN; } for (const SimEvent& e : m.last) if ((e.type == Ev::BloodHit || e.type == Ev::ArmorHit) && e.a == (i16)id && e.c == 0) dealt[p] += e.f / 48.f; } }
    std::printf("a drone shoots %.0f, %.0f, %.0f or %.0f health a second off a man 9 m away; he was on the map %.0f %% of the time\n", dealt[0], dealt[1], dealt[2], dealt[3], 100.f * (f32)marked / (f32)std::max(1, tries)); CHECK(dealt[1] > 1.6f * dealt[0] && dealt[2] > 1.4f * dealt[1] && dealt[3] > 1.4f * dealt[2] && dealt[1] > 20, "each step counts"); CHECK(marked > tries * .9f, "it marks whom it sees");
}
static void aiming() {      // drone, robot dog and sentry gun shoot at a man 13 m away who does not move: how many of their rounds hit, with each of the four settings?
    static constexpr vec3 HALL{0, 0, 21.f};      // the wide hall behind the front doors: nothing stands between them
    static constexpr const char* WHO[] = {"drone", "robot dog", "sentry gun"}; f32 share[3][4] = {}, dealt[4] = {};
    for (int k = 0; k < 3; k++) for (int a = 0; a < 4; a++) {
        int shots = 0, hits = 0; for (u64 seed = 51; seed < 54; seed++) {
            Match m(seed); quiet(m); Sim& s = m.s; s.helper[k].aim = (u8)a; m.put(0, HALL, PI); Enemy* d = k < 2 ? call_in(s, 0, k ? CallinId::RoboDog : CallinId::Drone) : ai_spawn_ally(s, E::Sentry, HALL + vec3{0, 0, -1.6f}, 0, edef(E::Sentry).gun); if (!d) { CHECK(false, "no %s came", WHO[k]); continue; }
            if (k) { d->state = EState::Idle; d->state_t = 0; d->yaw = d->aim_yaw = 0; } /* it has started up already */ if (k == 2) d->rounds = 250; const u16 me = d->id; f32 x = 0; if (k == 1) for (const f32 way : {0.f, 1.5f, 3.f, -1.5f, -3.f, 4.5f, -4.5f}) if (sim_sight(s, HALL + vec3{1.1f, .55f, -1.1f}, HALL + vec3{way, 1, -13})) { x = way; break; }      /* its eyes are low: something may stand in the way */ Enemy* f = m.foe(E::Looter, HALL + vec3{x, 0, -13}, 0); f->hp = f->hp_max = 1e6f; const u16 id = f->id; const vec3 there = f->pos;
            for (int i = 0; i < 60 * 9; i++) { s.wave.timer = 1e6f; Player& p = s.players[0]; p.health = PLAYER_HP; p.yaw = PI; p.weapons[p.cur].mag = 0; f->pos = there; f->vel = {}; f->state = EState::Stagger; f->state_t = -.5f; m.tick(); for (const SimEvent& e : m.last) { shots += e.type == Ev::EnemyShot && e.a == (i16)me; hits += (e.type == Ev::BloodHit || e.type == Ev::ArmorHit) && e.a == (i16)id; } }
        } share[k][a] = (f32)hits / (f32)std::max(1, shots); CHECK(shots > 40, "%s: %d shots", WHO[k], shots);
    }
    for (int k = 0; k < 3; k++) { std::printf("%s, 13 m away: %.0f, %.0f, %.0f or %.0f %% of its rounds hit\n", WHO[k], 100 * share[k][0], 100 * share[k][1], 100 * share[k][2], 100 * share[k][3]); CHECK(share[k][0] < share[k][1] * .75f && share[k][2] > share[k][1] * 1.12f && share[k][3] > .97f, "%s: each step counts", WHO[k]); }
    CHECK(std::fabs(share[0][1] - (.80f - 13 * .012f)) < .08f, "a drone aims as before: %.2f", share[0][1]);
    f32 lost[4] = {}; for (int a = 0; a < 4; a++) { Match m(55); quiet(m); Sim& s = m.s; s.helper[2].power = s.helper[2].tough = (u8)a; s.helper[2].aim = 3; m.put(0, SPOT, NORTH); Enemy* d = ai_spawn_ally(s, E::Sentry, SPOT + vec3{0, 0, -1.6f}, 0, edef(E::Sentry).gun); Enemy* f = m.foe(E::Looter, SPOT + vec3{0, 0, -8}, 0); if (!d || !f) { CHECK(false, "both came"); continue; }
        lost[a] = bite(s, *d, 20, -1, Hurt::Bullet); d->state = EState::Idle; d->rounds = 250; d->yaw = d->aim_yaw = PI; f->hp = f->hp_max = 1e6f; const vec3 there = f->pos; for (int i = 0; i < 60 * 4; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; s.players[0].weapons[s.players[0].cur].mag = 0; f->pos = there; f->vel = {}; f->state = EState::Stagger; f->state_t = -.5f; m.tick(); } dealt[a] = 1e6f - f->hp; }
    std::printf("a sentry gun deals %.0f, %.0f, %.0f or %.0f in four seconds and loses %.0f, %.0f, %.0f or %.0f to a bullet of 20\n", dealt[0], dealt[1], dealt[2], dealt[3], lost[0], lost[1], lost[2], lost[3]); for (int a = 0; a < 4; a++) CHECK(std::fabs(dealt[a] / std::max(1.f, dealt[1]) - HELPER_POWER[a]) < .12f, "step %d: %.2f times", a, dealt[a] / std::max(1.f, dealt[1])); CHECK(lost[0] > lost[1] * 1.9f && lost[1] > lost[2] * 1.9f && lost[3] == 0, "and each step of toughness");
}
static void shot_down() {      // by whom, and does everybody shoot at it?
    int fell = 0, at_it = 0, at_him = 0; f32 when = 0; for (u64 seed = 61; seed < 69; seed++) {
        Match m(seed); quiet(m, 8); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* d = call_in(s, 0, CallinId::Drone); if (!d) continue; const u16 id = d->id; for (int i = 0; i < 6; i++) { Enemy* f = m.foe(E::Assault, SPOT + vec3{(f32)(i % 3 - 1) * 2.2f, 0, -9.f - 2.f * (f32)(i / 3)}, PI); f->hp = f->hp_max = 1e6f; } const f64 t0 = s.time; bool gone = false;
        for (int i = 0; i < 60 * 60 && !gone; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; s.players[0].weapons[s.players[0].cur].mag = 0; m.tick(); for (const SimEvent& e : m.last) if (e.type == Ev::EnemyShot && e.a != (i16)id) (e.dir.y > -.02f && dist(e.pos + e.dir * dist(e.pos, d->pos), d->pos) < 1.2f ? at_it : at_him)++; const Enemy* q = enemy_by_id(s, id); gone = !q || !q->alive(); } fell += gone; when += (f32)(s.time - t0) / 8.f; }
    std::printf("six soldiers in the open bring a drone down %d of 8 times, after %.0f s; %d shots at it, %d elsewhere\n", fell, when, at_it, at_him); CHECK(fell >= 7, "only %d of 8", fell); CHECK(at_it > 0 && at_him > at_it, "most of them still shoot at him: %d and %d", at_it, at_him);
}
int main(int argc, char** argv) {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    if (argc > 1) { const int each = std::max(1, atoi(argv[1])), last = std::min(40, argc > 2 ? atoi(argv[2]) : 10), first = argc > 3 ? atoi(argv[3]) : 1; table(each, last, first, AVERAGE); return finish("test_game_helpers"); }
    toughness(); clocks(); eyes_and_power(); aiming(); started_again(); shot_down(); return finish("test_game_helpers");
}
