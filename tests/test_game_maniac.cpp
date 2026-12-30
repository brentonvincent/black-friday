// The Maniac: no gun, faster than everybody else, runs at somebody and pulls the cord. Shot in time he goes off where he falls.
#include "test_game_ai_kit.h"
#include "game/replication_rows.h"
using E = EnemyType;
static MapData store;
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 13) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); for (Player& p : m.s.players) p.spawn_protect = 0; }
static const SimEvent* boom(const Match& m) { for (const SimEvent& e : m.last) if (e.type == Ev::Explosion && e.c == (u32)Boom::Bomber) return &e; return nullptr; }
static Enemy* maniac(Match& m, vec3 at) { Enemy* e = m.foe(E::Looter, at, PI); if (e) make_maniac(m.s, *e); return e; }
struct Run { bool came = false, went = false, down = false; f32 fast = 0, lost = 0, away = 0, cord = 0; vec3 at; int cries = 0; };
// how: 0 stands there, 1 steps back as soon as he pulls the cord, 2 sprints away from the start, 3 wears armor
static Run one(u64 seed, int how, vec3 from, f32 most = 12) {
    Run f; Match m(seed); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; if (how == 3) { p.plate_hp = PLATE_HP * MAX_PLATES; p.plates = MAX_PLATES; } const f32 had = p.health + p.plate_hp; Enemy* e = maniac(m, from); if (!e) return f; f.came = true; const u16 id = e->id;
    for (int i = 0; i < (int)(most * 60) && !f.went; i++) {
        s.wave.timer = 1e6f; if (Enemy* q = enemy_by_id(s, id); q && q->alive()) { f.fast = std::max(f.fast, length(flat(q->vel))); if (q->state == EState::Throw) { f.cord += TICK; if (how == 1) p.body.pos.z += 4.2f * TICK; } if (how == 2) p.body.pos.z = std::min(p.body.pos.z + 6.6f * TICK, 30.f); }
        m.tick(); for (const SimEvent& v : m.last) f.cries += v.type == Ev::EnemyVoice && v.a == (i16)id && v.b == (i16)Voice::Attack; if (const SimEvent* b = boom(m)) { f.went = true; f.at = b->pos; f.away = dist_xz(b->pos, p.body.pos); }
    }
    m.run(.2f); f.lost = had - p.health - p.plate_hp; f.down = p.stance == Stance::Downed || p.stance == Stance::Dead; return f;
}
static void runs() {
    f32 still = 0, back = 0, clad = 0, fast = 0; int n = 0, downs = 0, alive = 0; for (u64 seed = 1; seed <= 8; seed++) { const vec3 from = SPOT + vec3{(f32)(seed % 3) - 1.f, 0, -14.f - (f32)(seed % 4)}; const Run a = one(seed, 0, from), b = one(seed, 1, from), c = one(seed, 3, from);
        CHECK(a.came && a.went && b.went && c.went, "seed %d: he reaches somebody who stands there: %d %d %d", (int)seed, a.went, b.went, c.went); CHECK(a.away < CORD_M + .3f, "he goes off beside him: %.1f m", a.away); CHECK(a.cries >= 2, "he screams on his way: %d", a.cries); CHECK(a.cord >= CORD_S - .05f && a.cord < CORD_S + .1f, "the cord takes %.2f s", a.cord);
        still += a.lost; back += b.lost; clad += c.lost; fast = std::max(fast, a.fast); downs += a.down; alive += !c.down; n++; }
    std::printf("standing still costs %.0f health (down %d of %d), stepping back %.0f, with armor on he survives %d of %d; he runs %.1f m/s\n", still / n, downs, n, back / n, alive, n, fast); CHECK(downs == n, "he is deadly for somebody without armor"); CHECK(alive == n, "armor saves his life"); CHECK(back < still, "stepping back helps"); CHECK(fast > 5.6f && fast < 6.5f, "%.1f m/s", fast);
}
static void shot() {
    // from afar: he falls, beeps for a moment and takes the man beside him along. The money is paid once for each, and nothing lies there
    { Match m(21); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; Enemy* e = maniac(m, SPOT + vec3{0, 0, -14}); Enemy* q = m.foe(E::Assault, SPOT + vec3{1.6f, 0, -14.6f}, PI); if (!e || !q) { CHECK(false, "they came"); return; } q->hp = q->hp_max = 90; q->armor = 0; const u16 id = e->id, qi = q->id; const int money = p.money, kills = p.kills; 
      sim_hurt_enemy(s, *e, 1e5f, HIT_BODY, e->pos + vec3{0, 1.2f, 0}, {0, 0, -1}, 0, WeaponId::PriceCheck, (u8)Hurt::Bullet); CHECK(p.money == money + MANIAC_PAY && p.kills == kills + 1, "%d dollars", p.money - money); f32 t = 0; const SimEvent* b = nullptr; for (; t < 4 && !b; t += TICK) { m.tick(); b = boom(m); } CHECK(b && t > MANIAC_LATE_S - .1f && t < MANIAC_LATE_S + .2f, "he goes off after %.2f s", t);
      m.run(.1f); Enemy* o = enemy_by_id(s, qi); CHECK(!o || !o->alive(), "the man beside him is dead"); CHECK(p.kills == kills + 2, "and counts for whoever shot: %d", p.kills - kills); CHECK(p.health == PLAYER_HP, "14 m away nothing happens to him: %.0f", p.health); (void)id; }
    // in the head: more money. In the leg: he falls, gets up and runs on
    { Match m(22); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; Enemy* e = maniac(m, SPOT + vec3{0, 0, -14}); if (!e) return; const int money = p.money; sim_hurt_enemy(s, *e, 1e5f, HIT_HEAD, e->pos + vec3{0, 1.7f, 0}, {0, 0, -1}, 0, WeaponId::PriceCheck, (u8)Hurt::Bullet); CHECK(p.money == money + MANIAC_PAY_HEAD, "head: %d", p.money - money); }
    { Match m(23); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = maniac(m, SPOT + vec3{0, 0, -15}); if (!e) return; m.run(.5f); sim_hurt_enemy(s, *e, 40, HIT_LEG, e->pos + vec3{0, .5f, 0}, {0, 0, -1}, 0, WeaponId::PriceCheck, (u8)Hurt::Bullet); CHECK(e->state == EState::Fallen, "a leg gives way under him, too: %d", (int)e->state); bool b = false; f32 t = 0, near_m = 99; for (; t < 45 && !b; t += TICK) { s.wave.timer = 1e6f; if (e->alive()) near_m = std::min(near_m, dist_xz(e->pos, s.players[0].body.pos)); m.tick(); b = boom(m); } std::printf("hit in the leg he crawls on, up to %.1f m from me, and goes off after %.1f s\n", near_m, t); CHECK(b && t > 2.5f, "he crawls on and goes off in the end: %.1f s, %.1f m away", t, near_m); }
    // bullets do not stop him: two hits of a rifle
    { Match m(24); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = maniac(m, SPOT + vec3{0, 0, -15}); if (!e) return; m.run(.6f); for (int i = 0; i < 2; i++) { sim_hurt_enemy(s, *e, 45, HIT_BODY, e->pos + vec3{0, 1.2f, 0}, {0, 0, -1}, 0, WeaponId::PriceCheck, (u8)Hurt::Bullet); m.run(.1f); } CHECK(e->alive() && e->state == EState::Move, "he runs on: state %d, %.0f health", (int)e->state, e->hp); }
}
static void more() {
    // whoever sprints in time gets away
    { const Run a = one(41, 2, SPOT + vec3{0, 0, -9}, 2.4f); CHECK(a.came && !a.went && a.fast < 6.6f, "a sprinter is faster: %d, %.1f m/s", a.went, a.fast); }
    // somebody stands where he cannot get: he goes off as near as he comes
    { Match m(42); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; Enemy* e = maniac(m, SPOT + vec3{0, 0, -9}); if (!e) return; bool b = false; f32 t = 0, far = 0; for (; t < 15 && !b; t += TICK) { s.wave.timer = 1e6f; p.body.pos = SPOT + vec3{0, 2.2f, 0}; p.body.vel = {}; m.tick(); if (const SimEvent* q = boom(m)) { b = true; far = dist(q->pos, p.body.pos); } } CHECK(b && far < 5.5f, "up on something he is not safe: %d, %.1f m, %.1f s", b, far, t); }
    // a sentry gun in his way: he goes off beside it
    { Match m(43); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* g = ai_spawn_ally(s, E::Sentry, SPOT + vec3{0, 0, -5}, 0, WeaponId::None); Enemy* e = maniac(m, SPOT + vec3{0, 0, -15}); if (!g || !e) { CHECK(false, "they stand there"); return; } g->rounds = 0; g->state = EState::Idle; bool b = false; vec3 at; for (f32 t = 0; t < 12 && !b; t += TICK) { s.wave.timer = 1e6f; m.tick(); if (const SimEvent* q = boom(m)) { b = true; at = q->pos; } } CHECK(b, "he goes off"); std::printf("with a sentry gun in his way he goes off %.1f m from it and %.1f m from the player\n", dist_xz(at, g->pos), dist_xz(at, s.players[0].body.pos)); }
    // a guest sees the same
    { Match m(44, 2); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); m.put(1, SPOT + vec3{1.5f, 0, 1}, NORTH); Enemy* e = maniac(m, SPOT + vec3{0, 0, -14}); if (!e) return; const int k = enemy_index(s, *e); int other = 0, pulls = 0, i = 0; for (; i < 60 * 8 && e->active() && e->alive(); i++) { m.tick(); s.wave.timer = 1e6f; if (!e->active()) break; WorldState now; world_pack(s, 1, nullptr, now); Enemy q; rep::enemy_from(now.row(RK_ENEMY, k), s.tick, q); other += rushes(q) != rushes(*e) || q.state != e->state || q.gun != WeaponId::None; pulls += q.state == EState::Throw; } CHECK(!other && pulls > 10, "%d of %d pictures differ, %d with the cord in his hand", other, i, pulls); }
}
static void waves() {
    int first = 0, per[31] = {}; for (int w = 1; w <= 40; w++) for (int players = 1; players <= 4; players++) { const WaveDef d = wave_def(w, players); int n = 0, listed = 0; f32 last = -99, gap = 99, at = 0; for (const WaveSpawn& q : d.spawns) if (q.type == E::Looter && q.bombs) { CHECK(q.bombs == q.count, "wave %d: all of the group or none", w); n += q.count; at = q.start_s; gap = q.gap_s; (void)last; } for (const WaveLine& l : wave_lines(d)) if (l.what == WaveLine::Rushers) { listed = l.n; CHECK(std::string(line_name(l)) == (l.n == 1 ? "Maniac" : "Maniacs"), "his name in the list: %s", line_name(l)); }
        if (n && !first) first = w; if (w < 13) CHECK(!n, "none in wave %d", w); CHECK(n == listed && n <= 6 && (n < 2 || gap >= 9) && (!n || at >= 15), "wave %d with %d: %d, in the list %d, one every %.0f s, from second %.0f", w, players, n, listed, gap, at); if (players == 1 && w <= 30) per[w] = n; }
    CHECK(first == 13, "the first comes in wave %d", first); std::printf("Maniacs for one player:"); for (int w = 13; w <= 30; w++) if (per[w]) std::printf(" wave %d: %d", w, per[w]); std::puts("");
    // for real: wave 13 for one and for two, everybody else falls on the lot. He comes in by a door and finds somebody
    for (const int players : {1, 2}) { Match m(400 + players, players); m.strict = false; Sim& s = m.s; waves_begin_prep(s, 13, 0); m.tick(); int came = 0, booms = 0; std::map<u16, f32> born; f32 worst = 0; std::map<u16, bool> done;
        while (s.wave.phase == Phase::Fight && s.wave.elapsed < 400) { for (Player& p : s.players) { p.health = PLAYER_HP; p.spawn_protect = 0; if (p.active && p.stance != Stance::Stand) player_get_up(s, (int)(&p - s.players), -1); } for (Enemy& e : s.enemies) if (e.hostile()) { if (rushes(e)) { if (!born.count(e.id)) { born[e.id] = s.wave.elapsed; came++; } } else sim_hurt_enemy(s, e, 1e6f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0); }
            m.tick(); for (Enemy& e : s.enemies) if (rushes(e) && e.active() && !e.alive() && born.count(e.id) && !done[e.id]) { done[e.id] = true; booms++; worst = std::max(worst, s.wave.elapsed - born[e.id]); } }
        const int want = players == 1 ? 1 : 2; CHECK(came == want && booms == want && s.wave.phase != Phase::Fight, "wave 13 with %d: %d came, %d went off, the wave is over: %d", players, came, booms, s.wave.phase != Phase::Fight); CHECK(worst < 45, "from the lot to somebody in %.0f s", worst); std::printf("wave 13 with %d: %d came, the slowest needed %.0f s from the lot to a player\n", players, came, worst); }
}
int main() {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    runs(); shot(); more(); waves(); return finish("maniacs");
}
