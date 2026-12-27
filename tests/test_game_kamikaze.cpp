// Kamikaze drones: they find somebody, hang still and whine up, dive, and burst on him or on whatever stands in between. One bullet is enough for them.
#include "test_game_ai_kit.h"
#include "game/replication_rows.h"
using E = EnemyType;
static MapData store;
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 9) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); for (Player& p : m.s.players) p.spawn_protect = 0; }
static const SimEvent* boom(const Match& m) { for (const SimEvent& e : m.last) if (e.type == Ev::Explosion && e.c == (u32)Boom::Dive) return &e; return nullptr; }
static Enemy* diver(Match& m, vec3 at) { Enemy* e = m.foe(E::Drone, at, PI); if (e) { e->pos.y = at.y; e->flags |= EF_BOMB; } return e; }
struct Attack { bool came = false, went = false; f32 lock = 0, dive = 0, fast = 0, lost = 0; vec3 at; };
// how: 0 he stands there, 1 he runs to the side as soon as it is 7 m away, 2 he shoots it when it starts to dive
static Attack one(u64 seed, int how, vec3 from) {
    Attack f; Match m(seed); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = diver(m, from); if (!e) return f; f.came = true; const u16 id = e->id; Player& p = s.players[0]; f32 side = seed & 1 ? 1.f : -1.f; bool runs = false;
    for (int i = 0; i < 60 * 12 && !f.went; i++) {
        s.wave.timer = 1e6f; if (Enemy* q = enemy_by_id(s, id); q && q->alive()) { f.lock += q->state == EState::Aim ? TICK : 0; f.dive += q->state == EState::Leap ? TICK : 0; f.fast = std::max(f.fast, length(q->vel)); if (q->state == EState::Leap && dist(q->pos, p.eye_pos()) < 7.f) runs = true; if (how == 2 && q->state == EState::Leap && q->state_t > .05f) sim_hurt_enemy(s, *q, 5, HIT_BODY, q->pos, {0, 0, -1}, 0, WeaponId::PriceCheck, 0); }
        if (how == 1 && runs) p.body.pos.x += side * 5.6f * TICK;
        m.tick(); if (const SimEvent* b = boom(m)) { f.went = true; f.at = b->pos; }
    }
    m.run(.2f); f.lost = PLAYER_HP - p.health; return f;
}
static void flights() {
    f32 stand = 0, step = 0, lock = 9, dive = 0, most = 0; int n = 0; for (u64 seed = 1; seed <= 8; seed++) { const vec3 from = SPOT + vec3{(f32)(seed % 3) - 1.f, 2.6f, -14.f - (f32)(seed % 4)}; const Attack a = one(seed, 0, from), b = one(seed, 1, from), c = one(seed, 2, from);
        CHECK(a.came && a.went && b.went && c.went, "seed %d: it goes off: %d %d %d", (int)seed, a.went, b.went, c.went); CHECK(a.lock >= LOCK_S - .05f && a.fast < 12.6f, "it whines up for %.2f s and flies %.1f m/s", a.lock, a.fast); CHECK(a.lost > 40 && a.lost < 85, "standing still costs %.0f health", a.lost); CHECK(c.lost < 1.f && dist(c.at, SPOT) > 5.f, "shot down %.1f m away it costs %.0f", dist(c.at, SPOT), c.lost); stand += a.lost; step += b.lost; lock = std::min(lock, a.lock); dive += a.dive; most = std::max(most, a.fast); n++; }
    std::printf("standing still costs %.0f health, jumping aside %.0f; it whines for %.2f s, then flies for %.2f s, %.1f m/s at most\n", stand / n, step / n, lock, dive / n, most); CHECK(step < stand * .72f, "jumping aside helps: %.0f instead of %.0f", step / n, stand / n);
}
static void more() {
    { Match m(31); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = diver(m, SPOT + vec3{0, 2.6f, -9}); if (!e) { CHECK(false, "it came"); return; } const int money = s.players[0].money, kills = s.players[0].kills; const u16 id = e->id; sim_hurt_enemy(s, *e, 1, HIT_BODY, e->pos, {0, 0, -1}, 0, WeaponId::PriceCheck, 0); bool b = false; for (int i = 0; i < 3; i++) { m.tick(); b |= boom(m) != nullptr; } CHECK(b, "one bullet, and it bursts where it is"); CHECK(s.players[0].kills == kills + 1 && s.players[0].money > money, "it is paid like the others"); m.run(1.2f); CHECK(!enemy_by_id(s, id), "nothing falls down"); }
    { Match m(32); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* q = m.foe(E::Assault, SPOT + vec3{0, 0, -12}, PI); Enemy* e = diver(m, SPOT + vec3{0, 1.6f, -11.6f}); if (!q || !e) { CHECK(false, "they came"); return; } const u16 qi = q->id; q->hp = q->hp_max = 90; q->armor = 0; sim_hurt_enemy(s, *e, 1, HIT_BODY, e->pos, {0, 0, -1}, 0, WeaponId::PriceCheck, 0); m.run(.1f); const Enemy* x = enemy_by_id(s, qi); CHECK(!x || !x->alive(), "it takes its own people along"); CHECK(s.players[0].kills == 2, "and they count for whoever shot it: %d", s.players[0].kills); }
    // two at once: one after the other
    { Match m(33); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); diver(m, SPOT + vec3{-2, 2.6f, -13}); diver(m, SPOT + vec3{2, 2.6f, -14}); diver(m, SPOT + vec3{0, 2.6f, -16}); int busy = 0, booms = 0; f32 last = -9, gap = 99; for (int i = 0; i < 60 * 20 && booms < 3; i++) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; s.players[0].stance = Stance::Stand; m.tick(); int n = 0; for (const Enemy& q : s.enemies) n += q.alive() && dives(q) && (q.state == EState::Aim || q.state == EState::Leap); busy = std::max(busy, n); if (boom(m)) { booms++; const f32 now = i * TICK; gap = std::min(gap, now - last); last = now; } } CHECK(booms == 3 && busy == 1, "three of them: %d went off, at most %d at once", booms, busy); CHECK(gap > LOCK_S, "at least %.1f s between two", gap); std::printf("three at once: at least %.1f s between two blasts\n", gap); }
    // everybody is down while it dives: it flies on and bursts
    { Match m(35); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = diver(m, SPOT + vec3{0, 2.6f, -13}); if (!e) return; bool b = false; for (int i = 0; i < 60 * 10 && !b; i++) { s.wave.timer = 1e6f; if (e->state == EState::Leap) { s.players[0].stance = Stance::Dead; s.players[0].health = 0; } m.tick(); b |= boom(m) != nullptr; if (s.wave.phase == Phase::Defeat) break; } CHECK(b || s.wave.phase == Phase::Defeat, "it does not hang in the air for ever"); }
    // our machines are in its way, too
    { Match m(36); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; p.callins[0] = CallinId::RoboDog; Request r; callin_start(s, 0, r); Enemy* dog = nullptr; for (Enemy& q : s.enemies) if (q.alive() && q.type == E::RoboDog && q.team == TEAM_PLAYERS) dog = &q; if (!dog) { CHECK(false, "the dog came"); return; } dog->pos = SPOT + vec3{0, 0, -6}; Enemy* e = diver(m, SPOT + vec3{0, .5f, -8.5f}); if (!e) return; e->state = EState::Leap; e->state_t = 0; e->vel = {0, 0, 9}; const f32 had = dog->hp + dog->armor; bool b = false; for (int i = 0; i < 90 && !b; i++) { m.tick(); b |= boom(m) != nullptr; } CHECK(b && had - dog->hp - dog->armor > 40, "it bursts on our dog, which loses %.0f of %.0f", had - dog->hp - dog->armor, had); }
    // a guest sees the same
    { Match m(37, 2); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); m.put(1, SPOT + vec3{1.5f, 0, 1}, NORTH); Enemy* e = diver(m, SPOT + vec3{0, 2.6f, -14}); if (!e) return; const int k = enemy_index(s, *e); int other = 0, locks = 0, leaps = 0; for (int i = 0; i < 60 * 6 && e->active(); i++) { m.tick(); WorldState now; world_pack(s, 1, nullptr, now); Enemy q; rep::enemy_from(now.row(RK_ENEMY, k), s.tick, q); if (!e->active()) break; other += q.state != e->state || dives(q) != dives(*e) || dist(q.pos, e->pos) > .1f; locks += q.state == EState::Aim; leaps += q.state == EState::Leap; } CHECK(!other && locks > 40 && leaps > 20, "%d pictures differ, %d of it whining, %d of it diving", other, locks, leaps); }
}
int main() {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    flights(); more(); return finish("kamikaze drones");
}
