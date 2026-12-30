// What every game has in common and what the host does not believe: wave N is wave N everywhere, the same input gives the same match, and nonsense from a player's machine changes nothing.
#include "test_game_sim_kit.h"
static constexpr f32 EAST = -PI * .5f, WEST = PI * .5f, SOUTH = PI; static const vec3 LANE{-20, 0, 20.9f};

// ---- wave N is always the same wave N ----
struct Arrival { EnemyType type; f32 at; vec3 place; };
struct Record { std::vector<Arrival> who; std::vector<std::pair<Ev, f32>> lights; int total = 0; f32 nearest = 1e9f, length = 0; int in_view = 0; std::string title; };
static Record watch(int wave, u64 seed, int players, const MapData& map = arena()) {        // nobody plays: people stand still and cannot be hurt, every enemy falls six seconds after it came in
    Match m(seed, players, map); m.strict = false; Record r; Sim& s = m.s; s.wave.number = wave; for (Player& p : s.players) p.spawn_protect = 1e6f; m.to_fight(); m.strict = true; r.total = s.wave.total; r.title = wave_def(wave, players).title; std::map<u16, f32> born; u32 seen = 0;
    while (s.wave.phase == Phase::Fight && s.wave.elapsed < 400) {
        for (Player& p : s.players) p.spawn_protect = 1e6f;
        m.tick();
        for (Enemy& e : s.enemies) if (e.hostile()) { if (e.id > seen) { seen = e.id; r.who.push_back({e.type, s.wave.elapsed, e.pos}); born[e.id] = s.wave.elapsed; } else if (s.wave.elapsed - born[e.id] > 6 && e.rope_y <= 0) sim_hurt_enemy(s, e, 1e7f, HIT_BODY, e.pos, {}, 0, WeaponId::PriceCheck, 0); }
        for (auto& e : m.last) if (e.type == Ev::CircuitFailing || e.type == Ev::Blackout || e.type == Ev::SaboteurSpotted) r.lights.push_back({e.type, s.wave.elapsed});
    }
    CHECK(s.wave.phase != Phase::Fight, "wave %d never ends", wave); r.nearest = m.nearest_spawn; r.in_view = m.spawns_in_view; r.length = (f32)s.time; return r;
}
static void same_waves() {
    for (int wave = 1; wave <= 60; wave++) for (int p = 1; p <= 4; p++) { const WaveDef a = wave_def(wave, p), b = wave_def(wave, p); bool same = a.spawns.size() == b.spawns.size() && std::string(a.title) == b.title && a.blackout == b.blackout && a.brownouts == b.brownouts && a.saboteurs == b.saboteurs && a.clear_bonus == b.clear_bonus && a.alive_cap == b.alive_cap && a.skill == b.skill; for (size_t i = 0; same && i < a.spawns.size(); i++) same = a.spawns[i].type == b.spawns[i].type && a.spawns[i].count == b.spawns[i].count && a.spawns[i].start_s == b.spawns[i].start_s && a.spawns[i].gap_s == b.spawns[i].gap_s && a.spawns[i].hp == b.spawns[i].hp; CHECK(same, "wave_def(%d, %d) is not constant", wave, p); }
    for (const int wave : {1, 4, 7, 8, 9, 10, 18, 27, 32}) {
        std::vector<Record> r; for (u64 seed : {101, 202, 303, 404}) r.push_back(watch(wave, seed, 1)); int others = 0, far_apart = 0; f32 late = 0;
        for (size_t k = 0; k < r.size(); k++) {
            CHECK((int)r[k].who.size() == r[0].total && r[k].total == r[0].total, "wave %d: %zu came, %d were announced", wave, r[k].who.size(), r[k].total); CHECK(r[k].nearest >= SPAWN_MIN_DIST - .05f, "wave %d: somebody appeared %.1f m away", wave, r[k].nearest); CHECK(r[k].in_view == 0, "wave %d: %d appeared in plain view", wave, r[k].in_view);
            CHECK(r[k].lights.size() == r[0].lights.size(), "wave %d: lights", wave); for (size_t i = 0; i < std::min(r[k].lights.size(), r[0].lights.size()); i++) CHECK(r[k].lights[i].first == r[0].lights[i].first && std::fabs(r[k].lights[i].second - r[0].lights[i].second) < 1.5f, "wave %d: light event %zu at %.1f and %.1f s", wave, i, r[k].lights[i].second, r[0].lights[i].second);
            // n-th of its kind arrives at the same moment, whatever the entrance
            for (int t = 0; t < (int)EnemyType::COUNT; t++) { std::vector<Arrival> a, b; for (auto& q : r[k].who) if ((int)q.type == t) a.push_back(q); for (auto& q : r[0].who) if ((int)q.type == t) b.push_back(q); CHECK(a.size() == b.size(), "wave %d: %zu and %zu of %s", wave, a.size(), b.size(), edef((EnemyType)t).name); for (size_t i = 0; i < std::min(a.size(), b.size()); i++) { late = std::max(late, std::fabs(a[i].at - b[i].at)); if (k) { others++; far_apart += dist(a[i].place, b[i].place) > 4; } } }
        }
        CHECK(late < (wave == 7 || wave == 27 ? 6.f : 3.f), "wave %d: up to %.1f s between two games", wave, late); CHECK(others == 0 || far_apart > others / 2, "wave %d: only %d of %d came in somewhere else", wave, far_apart, others);
        std::printf("  wave %2d %-20s %3d enemies in all four games, same order, arrival times within %.1f s, %2.0f%% came in at another place, nearest %.1f m\n", wave, r[0].title.c_str(), r[0].total, late, 100.f * far_apart / std::max(1, others), std::min({r[0].nearest, r[1].nearest, r[2].nearest, r[3].nearest}));
    }
}

// ---- same seed, same input, same match ----
static u64 digest(const Sim& s) {
    u64 h = 1469598103934665603ull; auto mix = [&](const void* p, size_t n) { for (size_t i = 0; i < n; i++) h = (h ^ ((const u8*)p)[i]) * 1099511628211ull; }; auto f = [&](f32 x) { mix(&x, 4); }; auto v = [&](vec3 p) { f(p.x); f(p.y); f(p.z); }; auto n = [&](i64 x) { mix(&x, 8); };
    for (const Player& p : s.players) if (p.active) { v(p.body.pos); v(p.body.vel); f(p.yaw); f(p.pitch); f(p.health); f(p.stamina); n(p.money); n(p.kills); n(p.shot_seq); for (auto& w : p.weapons) { n((int)w.id); n(w.mag); n(w.reserve); } }
    for (const Enemy& e : s.enemies) if (e.active()) { n(e.id); n((int)e.type); v(e.pos); f(e.hp); n((int)e.state); }
    for (const Cart& c : s.carts) if (c.active) { v(c.body.pos); f(c.body.yaw); }
    for (const Pickup& q : s.pickups) { n((int)q.kind); v(q.pos); } n(s.wave.number); f(s.wave.elapsed); n(s.tick); return h;
}
static void deterministic() {
    auto run = [](u64 seed) { Match m(seed, 2); TestBot b[2]; std::vector<u64> h; for (int i = 0; i < 60 * 200; i++) { for (int k = 0; k < 2; k++) { b[k].think(m, k, TICK); Player& p = m.s.players[k]; if (p.stance == Stance::Downed) p.second_wind = true; } m.tick(); if (i % 600 == 0) h.push_back(digest(m.s)); } h.push_back(digest(m.s)); return h; };
    const auto a = run(77), b = run(77), c = run(78); CHECK(a == b, "two runs with the same seed drift apart"); CHECK(a.back() != c.back(), "another seed must give another match");
}

// ---- claims: the host checks what a player's machine says it hit ----
static void claims() {
    Match m(5, 2); m.s.wave.timer = 1e6f; m.run(1); Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); Enemy* e = m.foe(EnemyType::Assault, LANE + vec3{10, 0, 0}, WEST); e->hp = e->hp_max = 4000; e->armor = 0; const vec3 c = enemy_center(*e);
    auto claim = [&](HitClaim q, int n = 1) { const f32 before = e->hp; std::vector<HitClaim> v(n, q); sim_apply_claims(s, v); return before - e->hp; }; auto rest = [&] { for (int i = 0; i < 150; i++) { e->pos = LANE + vec3{10, 0, 0}; m.tick(); } }; HitClaim ok{0, e->id, HIT_BODY, WeaponId::StockingStuffer, 32, c, {1, 0, 0}, (u8)Hurt::Bullet};
    rest(); CHECK(std::fabs(claim(ok) - 32) < .1f, "an honest hit counts: %.1f", 4000 - e->hp); HitClaim q = ok; q.damage = 1e9f; rest(); CHECK(claim(q) <= 32 * 2.5f, "a pistol cannot do more than a pistol: %.0f", 4000 - e->hp); q = ok; q.weapon = WeaponId::Layaway; q.damage = 260; CHECK(claim(q) == 0, "a gun nobody carries"); q = ok; q.pos = c + vec3{0, 0, 9}; CHECK(claim(q) == 0, "hit nine meters beside the enemy"); q = ok; q.enemy = 9999; CHECK(claim(q) == 0, "unknown enemy"); q = ok; q.player = 200; CHECK(claim(q) == 0, "unknown player"); q = ok; q.player = 3; CHECK(claim(q) == 0, "empty seat"); q = ok; q.damage = NAN; CHECK(claim(q) == 0, "not a number"); q.damage = -50; CHECK(claim(q) == 0, "healing"); q = ok; q.pos.x = INFINITY; CHECK(claim(q) == 0, "infinite place"); q = ok; q.weapon = (WeaponId)77; CHECK(claim(q) == 0, "unknown gun"); q = ok; q.part = (HitPart)99; CHECK(claim(q) == 0, "unknown body part"); q = ok; q.kind = (u8)Hurt::Blast; rest(); CHECK(claim(q) <= 32.1f, "blasts are the host's business");
    rest(); const f32 flood = claim(ok, 500); CHECK(flood > 32 && flood < 32 * 12 * wdef(WeaponId::StockingStuffer).close, "500 hits in one packet: %.0f damage", flood); f32 cheat = 0; for (int i = 0; i < 600; i++) { cheat += claim(ok, 20); e->pos = LANE + vec3{10, 0, 0}; if (i % 60 == 0) e->hp = 4000; m.tick(); } CHECK(cheat < 32 * 7.f * 1.6f * 10 * 1.4f * wdef(WeaponId::StockingStuffer).close, "a faster trigger than the gun has: %.0f damage a second", cheat / 10); p.health = 0; p.bleed = 0; player_sync_life(p); CHECK(claim(ok) == 0, "the dead do not shoot");
}
// ---- requests: whatever arrives, the match goes on and nobody gets rich ----
static void nonsense() {
    Match m(6, 3); Sim& s = m.s; Rng r(9); TestBot b[3]; long yes = 0, asked = 0; i32 most = 0;
    for (int i = 0; i < 60 * 240; i++) {
        for (int k = 0; k < 3; k++) b[k].think(m, k, TICK);
        for (int k = 0; k < 4; k++) {
            Request q; q.kind = (Request::Kind)r.irange(0, 24); q.shop = (u8)r.irange(0, r.chance(.9f) ? 7 : 255); q.item_kind = (u8)r.irange(0, r.chance(.9f) ? 14 : 255); q.arg = (u16)(r.chance(.8f) ? r.irange(0, 70) : r.irange(0, 65535)); q.target = (i16)(r.chance(.5f) ? r.irange(-3, 60) : r.irange(-32768, 32767)); const int who = r.irange(-2, 5); const vec3 near = who >= 0 && who < 3 ? s.players[who].body.pos : vec3{};
            q.pos = near + vec3{r.range(-4, 4), r.range(-1, 3), r.range(-4, 4)}; q.dir = {r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)}; q.f = r.range(-5, 9); if (r.chance(.05f)) q.pos.x = NAN; if (r.chance(.05f)) q.dir.y = INFINITY; if (r.chance(.05f)) q.f = NAN; if (r.chance(.02f)) q.pos = {1e20f, -1e20f, 1e20f};
            if (q.kind == Request::Buy && q.item_kind == (u8)ItemKind::SendCash && r.chance(.5f)) q.target = (i16)r.irange(0, 3);
            i32 before = 0, after = 0; for (auto& p : s.players) before += p.money; yes += sim_request(s, who, q); asked++; for (auto& p : s.players) after += p.money; CHECK(after <= before || q.kind == Request::Buy, "request %d made money", (int)q.kind); if (q.kind == Request::Buy && q.item_kind == (u8)ItemKind::SendCash) CHECK(after == before, "sending cash changed the sum");
        }
        if (r.chance(.2f)) { std::vector<HitClaim> v(3); for (HitClaim& c : v) { c.player = (u8)r.irange(0, 5); c.enemy = (u16)r.irange(0, 400); c.part = (HitPart)r.irange(0, 9); c.weapon = (WeaponId)r.irange(0, 20); c.damage = r.range(-100, 1e6f); c.pos = {r.range(-28, 28), 1, r.range(-22, 22)}; c.dir = {1, 0, 0}; c.kind = (u8)r.irange(0, 20); } sim_apply_claims(s, v); }
        if (s.paused && r.chance(.2f)) { s.paused = 0; s.back_in = 0; }          // among the nonsense are menus that nobody closes again
        m.tick(); for (Player& p : s.players) { if (p.stance == Stance::Downed) p.second_wind = true; most = std::max(most, p.money); }
    }
    std::printf("  %ld random requests, %ld of them allowed, three players still standing in wave %d\n", asked, yes, s.wave.number); CHECK(s.wave.number >= 2 && s.wave.phase != Phase::Lobby, "the match went on");
}
// ---- four people mashing every key ----
static void mashing() {
    Match m(8, 4); m.strict = true; Rng r(4); Sim& s = m.s; for (int i = 0; i < 60 * 240; i++) { for (int k = 0; k < 4; k++) { PlayerCmd& c = m.cmd[k]; if (r.chance(.08f)) { const u32 bit = 1u << r.irange(0, 19); if (c.down & bit) c.down &= ~bit; else { c.down |= bit; c.pressed |= bit; } } if (r.chance(.03f)) { c.move_x = r.range(-1, 1); c.move_y = r.range(-1, 1); } c.yaw = wrap_pi(c.yaw + r.range(-.2f, .2f)); c.pitch = clampf(c.pitch + r.range(-.1f, .1f), -1.5f, 1.5f); if (r.chance(.0005f)) c.pitch = 1e9f; Player& p = s.players[k]; if (p.stance == Stance::Downed) p.second_wind = true; if (r.chance(.002f)) p.money += 2000, p.frags = 4, p.claymores = 3, p.medkits = 2, p.callins[0] = (CallinId)r.irange(1, 6); if (r.chance(.001f)) { p.weapons[r.irange(0, 1)] = {(WeaponId)r.irange(2, 12), 0, 0, 1, 20}; p.loadout_seq++; } } m.tick(); }
    std::printf("  four players on random keys for four minutes: wave %d, %d explosions, %d cart hits, %d shots\n", s.wave.number, m.count[(int)Ev::Explosion], m.count[(int)Ev::CartHit], m.count[(int)Ev::PlayerShot]);
}
// ---- coming and going ----
static void seats() {
    Match m(11, 1); Sim& s = m.s; m.run(1); m.to_fight(); m.run(3); CHECK(sim_add_player(s, "Late") == 1 && s.players[1].alive() && s.players[1].money == START_MONEY, "joins a running wave"); CHECK(sim_add_player(s, "") == 2 && std::string(s.players[2].name) == "Player" && sim_add_player(s, nullptr) == 3 && sim_add_player(s, "Fifth") == -1, "four seats"); s.wave.number = 8; sim_remove_player(s, 3); CHECK(sim_add_player(s, "A name that is much longer than the field for it") == 3 && s.players[3].money == std::max(START_MONEY + 300 * 7, start_money(8) / 2), "late joiners get a purse of %d", s.players[3].money); m.run(1);
    Cart& c = s.carts[1]; c.body.pos = LANE + vec3{1.3f, 0, 0}; c.body.vel = {}; m.put(1, LANE, EAST, -.3f); m.press(1, BTN_USE); m.run(.3f); CHECK(c.pushed_by == 1, "holds a cart"); ai_spawn_ally(s, EnemyType::RoboDog, LANE + vec3{2, 0, -2}, 1, WeaponId::None); s.placed[0].active = true; s.placed[0].owner = 1; s.placed[0].pos = LANE; sim_remove_player(s, 1); CHECK(c.pushed_by == -1 && !s.players[1].active && s.placed[0].owner == 0, "leaves the cart behind"); int dogs = 0; for (auto& e : s.enemies) dogs += e.team == TEAM_PLAYERS && e.owner == 0; CHECK(dogs == 1, "the dog finds a new owner"); m.cmd[1] = {}; m.run(2);
    sim_remove_player(s, 0); sim_remove_player(s, 2); sim_remove_player(s, 3); sim_remove_player(s, 3); sim_remove_player(s, -4); m.run(2); CHECK(s.wave.phase != Phase::Defeat, "an empty store is not a defeat");
    // the same Sim used for a second match: nothing is left over
    Match a(21, 2); TestBot b[2]; for (int i = 0; i < 60 * 80; i++) { for (int k = 0; k < 2; k++) b[k].think(a, k, TICK); a.tick(); } sim_start(a.s); a.seen_id = 0; for (auto& e : a.s.enemies) a.seen_id = std::max<u32>(a.seen_id, e.id); a.run(.1f); CHECK(a.s.wave.number == 1 && a.s.wave.phase == Phase::Prep && a.s.players[0].money == START_MONEY && a.s.players[0].kills == 0 && team_alive(a.s) == 0, "a fresh start");
    // a mirror on another machine: only its own player moves, nothing is decided there
    Sim c2; sim_init(c2, arena(), 21, false); c2.players[0] = a.s.players[0]; c2.wave = a.s.wave; PlayerCmd k; k.move_y = 1; k.yaw = 0; const vec3 at = c2.players[0].body.pos; for (int i = 0; i < 60; i++) { player_tick(c2, 0, k, TICK); sim_tick(c2, TICK); sim_lights_tick(c2, TICK); } CHECK(dist(at, c2.players[0].body.pos) > 1 && c2.tick == 0, "a client moves its own player and leaves the rest alone"); CHECK(!sim_request(c2, 0, {Request::Ready}) && sim_add_player(c2, "x") == -1, "and does not play host");
}
// ---- a full house on a boss wave ----
static void crowd(int wave, int want_bosses) {
    Match m(31 + (u64)wave, 4); TestBot b[4]; for (Player& p : m.s.players) { p.weapons[0] = {WeaponId::AssemblyRequired, 2, 0, 30, 234}; p.loadout_seq++; p.plate_hp = 100; p.plates = 2; p.money = 6000; } m.s.wave.number = wave; m.to_fight(); int most = 0, bosses = 0; const int total = m.s.wave.total; std::map<int, bool> seen; long n = 0; const int cap = wave_alive_cap(wave_def(wave, 4), 4);
    for (int i = 0; i < 60 * 400 && m.s.wave.phase == Phase::Fight; i++, n++) { for (int k = 0; k < 4; k++) { b[k].think(m, k, TICK); if (m.s.players[k].stance == Stance::Downed) m.s.players[k].second_wind = true; } m.tick(); most = std::max(most, team_alive(m.s)); for (auto& e : m.s.enemies) if (e.active() && e.type == EnemyType::Juggernaut && !seen[e.id]) { seen[e.id] = true; bosses++; } }
    if (m.s.wave.phase == Phase::Fight) { for (const Enemy& e : m.s.enemies) if (e.hostile()) std::printf("    left: %s at %.1f %.1f %.1f state %d, place in the air %d of %zu\n", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z, (int)e.state, pv(m.s).mh[enemy_index(m.s, e)].spot, pv(m.s).air.size()); for (int k = 0; k < 4; k++) { const Player& p = m.s.players[k]; std::printf("    player %d at %.1f %.1f %.1f stance %d, target %d, going to %.1f %.1f\n", k, p.body.pos.x, p.body.pos.y, p.body.pos.z, (int)p.stance, b[k].target, b[k].view.x, b[k].view.z); } }
    CHECK(m.s.wave.phase == Phase::Victory, "phase %d with %d alive", (int)m.s.wave.phase, m.s.wave.alive); CHECK(bosses == want_bosses && most <= cap + 2, "%d bosses, %d at once, %d allowed", bosses, most, cap); std::printf("  wave %d with four players: %d enemies, at most %d at once, won after %.0f s, host tick %.3f ms on average, %.2f ms at worst\n", wave, total, most, n * TICK, m.sim_ms / m.ticks, m.worst_ms);
}

int main() {
    setvbuf(stdout, nullptr, _IOLBF, 0);
    log_set_level(LogLevel::Warn); static const std::pair<const char*, void (*)()> ALL[] = {{"wave N is wave N", same_waves}, {"deterministic", deterministic}, {"claims", claims}, {"nonsense requests", nonsense}, {"random keys", mashing}, {"joining and leaving", seats}, {"full house", [] { crowd(10, 2); crowd(20, 2); }}};
    for (auto& [name, fn] : ALL) { const int before = g_fail; const f64 t = time_now(); fn(); std::printf("%-20s %s  %.2f s\n", name, g_fail == before ? "ok" : "FAILED", time_now() - t); }
    return finish("host");
}
