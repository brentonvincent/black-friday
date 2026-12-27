// How many turrets, drones, dogs, grenades, smoke bombs and claymores each player may have: the host chooses, the shop, the call-ins and the guests keep to it.
#include "test_game_ai_kit.h"
#include "game/replication_rows.h"
#include <chrono>
#include <cstring>
using E = EnemyType;
static MapData store;
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 8) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); for (Player& p : m.s.players) p.spawn_protect = 0; }
static int mine(const Sim& s, int pid, E t) { int n = 0; for (const Enemy& e : s.enemies) n += e.alive() && e.team == TEAM_PLAYERS && e.owner == pid && e.type == t; return n; }
static bool call(Sim& s, int pid, CallinId id) { Player& p = s.players[pid]; p.callins[0] = id; Request r; r.arg = 0; const bool ok = callin_start(s, pid, r); p.callins[0] = CallinId::None; return ok; }
static bool stand(Match& m, int pid, vec3 at) { Player& p = m.s.players[pid]; p.sentries = std::max<u8>(p.sentries, 1); pv(m.s).ph[pid].last_place = 9; Request r; r.pos = at; r.f = 0; return req_sentry(m.s, pid, r); }
static int buys(Sim& s, int pid, ItemKind k) {       // as many as the shop sells him
    Player& p = s.players[pid]; int term = -1, arg = 0; ShopKind shop{}; for (size_t i = 0; i < s.interacts.size() && term < 0; i++) if (ShopKind q; interact_shop(s.interacts[i], q)) for (const ShopItem& it : shop_items(q, p.weapons, 0, s.wave.number)) if (it.kind == k) { term = (int)i; shop = q; arg = it.arg; } if (term < 0) return -1;
    s.interacts[(size_t)term].available = true; int n = 0; for (; n < 40; n++) { p.money = 90000; p.body.pos = s.interacts[(size_t)term].pos; p.body.pos.y = 0; Request r; r.shop = (u8)shop; r.target = (i16)term; r.item_kind = (u8)k; r.arg = (i16)arg; if (!shop_buy(s, pid, r)) break; } return n;
}
static void as_always() {
    const Caps c; CHECK(c.of(Cap::Turrets) == 2 && c.of(Cap::Drones) == 1 && c.of(Cap::Dogs) == 2 && c.of(Cap::Frags) == 4 && c.of(Cap::Smokes) == 3 && c.of(Cap::Claymores) == 3, "nobody has touched the settings: everything as before");
    Match m(1); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); CHECK(call(s, 0, CallinId::Drone) && !call(s, 0, CallinId::Drone), "one drone"); CHECK(call(s, 0, CallinId::RoboDog) && call(s, 0, CallinId::RoboDog) && !call(s, 0, CallinId::RoboDog), "two dogs"); CHECK(mine(s, 0, E::Drone) == 1 && mine(s, 0, E::RoboDog) == 2, "they are there");
}
static void more_of_them() {
    for (const int n : {1, 3, 4}) { Match m(10 + n); quiet(m); Sim& s = m.s; s.caps = {{(u8)n, (u8)n, (u8)n, 9, 9, 9}}; m.put(0, SPOT, NORTH); int drones = 0, dogs = 0, guns = 0; for (int i = 0; i < 6; i++) { drones += call(s, 0, CallinId::Drone); dogs += call(s, 0, CallinId::RoboDog); guns += stand(m, 0, SPOT + vec3{-2.5f + (f32)i, 0, -1.6f}); }
        CHECK(drones == n && dogs == n && guns == n, "%d allowed: %d drones, %d dogs, %d turrets", n, drones, dogs, guns); CHECK(mine(s, 0, E::Drone) == n && mine(s, 0, E::RoboDog) == n && mine(s, 0, E::Sentry) == n, "and they stand there"); m.run(6);
        // they keep apart: no two of them in the same place, all of them near him
        f32 near = 99, far = 0; for (const E t : {E::Drone, E::RoboDog}) for (const Enemy& a : s.enemies) if (a.alive() && a.type == t && a.owner == 0 && a.team == TEAM_PLAYERS) { far = std::max(far, dist_xz(a.pos, s.players[0].body.pos)); for (const Enemy& b : s.enemies) if (&a != &b && b.alive() && b.type == t && b.owner == 0 && b.team == TEAM_PLAYERS) near = std::min(near, dist(a.pos, b.pos)); }
        CHECK(near > .55f && far < 6.f, "%d of each: at least %.2f m apart, at most %.1f m from him", n, near, far); std::printf("%d of each: %.2f m apart, at most %.1f m from him\n", n, near, far); }
    // one of them is lost: he may have another one
    Match m(20); quiet(m); Sim& s = m.s; s.caps.n[(int)Cap::Drones] = 2; m.put(0, SPOT, NORTH); call(s, 0, CallinId::Drone); call(s, 0, CallinId::Drone); CHECK(!call(s, 0, CallinId::Drone), "two, not three"); for (Enemy& e : s.enemies) if (e.type == E::Drone && e.alive()) { sim_hurt_enemy(s, e, 1e6f, HIT_BODY, e.pos, {0, -1, 0}, -1, WeaponId::None, (u8)Hurt::Bullet); break; } CHECK(mine(s, 0, E::Drone) == 1 && call(s, 0, CallinId::Drone), "one was shot down: a new one comes");
}
static void bags() {
    for (const int n : {1, 2, 9}) { Match m(30 + n); quiet(m); Sim& s = m.s; s.caps = {{(u8)std::min(n, 6), 1, 2, (u8)n, (u8)n, (u8)n}}; Player& p = s.players[0]; p.frags = p.smokes = p.claymores = p.sentries = 0; const int f = buys(s, 0, ItemKind::Frag), k = buys(s, 0, ItemKind::Smoke), c = buys(s, 0, ItemKind::Claymore), g = buys(s, 0, ItemKind::Sentry);
        CHECK(f == n && p.frags == n && k == n && p.smokes == n && c == n && p.claymores == n && g == std::min(n, 6) && p.sentries == g, "%d allowed, bought: %d grenades, %d smoke bombs, %d claymores, %d turrets", n, f, k, c, g); }
    // the host allows less than somebody has in his bag: he keeps them, but gets no more
    Match m(40); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; s.caps.n[(int)Cap::Frags] = 9; p.frags = 9; s.caps.n[(int)Cap::Frags] = 2; CHECK(buys(s, 0, ItemKind::Frag) == 0 && p.frags == 9, "he keeps his %d", p.frags); p.frags = 1; CHECK(buys(s, 0, ItemKind::Frag) == 1, "and gets one when there is room again");
}
static void all_together() {     // four players take everything they can: the enemies still find a place, and nobody hears a lie
    Match m(50, 4); quiet(m, 14); Sim& s = m.s; s.caps = {{6, 4, 4, 9, 9, 9}}; int got = 0; for (int round = 0; round < 6; round++) for (int i = 0; i < 4; i++) { m.put(i, SPOT + vec3{-6.f + 4.f * i, 0, 0}, NORTH); got += call(s, i, CallinId::Drone); got += call(s, i, CallinId::RoboDog); got += stand(m, i, SPOT + vec3{-7.2f + 4.f * i + .5f * round, 0, -1.4f}); }
    CHECK(got == MAX_HELPERS && helpers_there(s) == MAX_HELPERS, "together: %d", got); int foes = 0; for (int i = 0; i < ALIVE_CAP_CROWD; i++) foes += m.foe(E::Assault, SPOT + vec3{-9.f + (f32)(i % 10) * 2.f, 0, -13.f - (f32)(i / 10) * 1.6f}, PI) != nullptr; CHECK(foes == ALIVE_CAP_CROWD, "%d of %d enemies found a place", foes, ALIVE_CAP_CROWD);
    const auto t0 = std::chrono::steady_clock::now(); m.run(5); const f64 ms = std::chrono::duration<f64, std::milli>(std::chrono::steady_clock::now() - t0).count() / 300; std::printf("28 helpers against 30 enemies: %.2f ms per step of the rules\n", ms); CHECK(ms < 6, "that is too slow: %.2f ms", ms);
}
static void guests() {
    Match m(60, 2); quiet(m); m.strict = false; Sim& s = m.s; Sim g; sim_init(g, *s.map, 60, false); for (int k = 0; k < 40; k++) { for (int i = 0; i < (int)Cap::COUNT; i++) s.caps.n[i] = (u8)s.rng.irange(1, CAP_MOST[i]); Player& p = s.players[1]; p.frags = (u8)s.rng.irange(0, 9); p.smokes = (u8)s.rng.irange(0, 9); p.claymores = (u8)s.rng.irange(0, 9); p.sentries = (u8)s.rng.irange(0, 6); m.tick();
        WorldState w; world_pack(s, 1, nullptr, w); rep::world_from(w.row(RK_WORLD, 0), s.tick, g); Player q; rep::own_from(w.row(RK_PLAYER, 1), w.row(RK_PLAYER, 1), s.tick, q); CHECK(!std::memcmp(g.caps.n, s.caps.n, sizeof g.caps.n), "the guest knows the host's numbers"); CHECK(q.frags == p.frags && q.smokes == p.smokes && q.claymores == p.claymores && q.sentries == p.sentries, "and his own bag: %d %d %d %d", q.frags, q.smokes, q.claymores, q.sentries); }
}
int main() {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store yet, nothing to check"); return 0; }
    as_always(); more_of_them(); bags(); all_together(); guests(); return finish("how many each one may have");
}
