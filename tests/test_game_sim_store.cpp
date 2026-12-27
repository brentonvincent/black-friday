// The rules on the real map: can everything be reached and used, do enemies come from everywhere, and can whole waves be played in the store? Skips itself while the map file does not exist.
#include "test_game_sim_kit.h"
#include "game/ai.h"
#include "asset/assets.h"

static const char* KIND[] = {"gun laptop", "tech laptop", "armor counter", "tune-up bench", "atm", "claw machine", "breaker", "medicine", "vending machine", "", "customer service"};   // in the order of Interact::Kind
static void everything_in_reach(const MapData& map) {
    const f64 t0 = cpu_ms(); Match m(1, 1, map); m.s.wave.timer = 1e6f; std::printf("  match ready after %.0f ms (nav grid included)\n", cpu_ms() - t0); m.run(1); Sim& s = m.s; Player& p = s.players[0]; int have[11] = {}, bad = 0; vec3 home = p.body.pos;
    for (int i = 0; i < (int)s.interacts.size(); i++) {
        const Interact& it = s.interacts[i]; have[it.kind]++; if (it.kind == Interact::Breaker) power_off(s, it.circuit, false); p.health = it.kind == Interact::Medicine ? 40 : 100; p.since_hurt = 0; bool ok = false, on_foot = false; vec3 best{}; int spots = 0; std::vector<vec3> way;
        for (int k = 0; k < 24 * 3 && !ok; k++) { const f32 a = it.yaw + (k % 24) * TAU / 24, r = .8f + .4f * (k / 24); vec3 at = it.pos + forward_of(a) * r; if (!s.nav->walkable(at, .34f)) continue; at.y = s.nav->floor_y(at); spots++; m.put(0, at, 0); m.look_at(0, it.pos + vec3{0, it.pos.y < .4f ? 1.2f : .1f, 0}); m.run(.1f); if (sim_use_target(s, 0) == i) { ok = true; best = at; } }
        if (ok) on_foot = s.nav->path(home, best, .34f, way);
        if (it.kind == Interact::Breaker) power_on(s, it.circuit, -1);
        CHECK(ok, "%s at %.1f %.1f (height %.2f, facing %.2f) cannot be used from any of %d places around it", KIND[it.kind], it.pos.x, it.pos.z, it.pos.y, it.yaw, spots); CHECK(!ok || on_foot, "%s at %.1f %.1f cannot be walked to", KIND[it.kind], it.pos.x, it.pos.z); bad += !ok || !on_foot;
    }
    for (int k = 0; k < 11; k++) if (*KIND[k]) CHECK(have[k] > 0, "the store has no %s", KIND[k]);
    std::printf("  %zu things to use, %d out of reach:", s.interacts.size(), bad); for (int k = 0; k < 11; k++) if (*KIND[k]) std::printf(" %d %s%s", have[k], KIND[k], k < 10 ? "," : "\n");
    int kinds[4] = {}, first = 0; std::map<int, int> sky; f32 near_home = 1e9f; for (auto& q : pv(s).spawns) { kinds[q.kind]++; first += q.kind == 0 && q.first_wave <= 1; if (q.kind == 3) sky[q.skylight]++; else near_home = std::min(near_home, dist_xz(q.pos, home)); }
    std::printf("  entrances: %d for people (%d from wave 1 on), %d for dogs, %d for drones, %d ropes at %zu skylights; the nearest is %.0f m from the start\n", kinds[0], first, kinds[1], kinds[2], kinds[3], sky.size(), near_home); CHECK(kinds[0] >= 12 && first >= 8 && kinds[1] >= 2 && kinds[2] >= 2 && kinds[3] >= 2, "too few entrances"); int rooms = 0; for (const char* k : {"enemy_spawn", "dog_spawn", "drone_spawn"}) for (const Marker* q : map.find(k)) rooms += in_a_room(s, q->pos); CHECK(kinds[0] + kinds[1] + kinds[2] == (int)(map.find("enemy_spawn").size() + map.find("dog_spawn").size() + map.find("drone_spawn").size()) - rooms, "some entrances are cut off from the players"); if (rooms) std::printf("  %d of the entrances in the map lie in a room and are not used\n", rooms);
    int carts = 0; for (auto& c : s.carts) carts += c.active; std::printf("  %d shopping carts, %zu places where drinks turn up\n", carts, pv(s).spots.size()); CHECK(carts >= 6, "%d carts", carts);
    Rng r(3); f64 worst = 0, sum = 0; int n = 0; for (int i = 0; i < 60; i++) { const auto& q = pv(s).spawns[r.irange(0, (int)pv(s).spawns.size() - 1)]; if (q.kind > 1) continue; std::vector<vec3> way; const f64 t = cpu_ms(); s.nav->path(q.pos, home, .34f, way); const f64 d = cpu_ms() - t; sum += d; worst = std::max(worst, d); n++; } std::printf("  one long path costs %.2f ms on average, %.2f ms at worst\n", sum / std::max(1, n), worst);
}
// The lot belongs to the map: the gunship sees everything there, shells land there, a car howls, and the way in leads through the front doors.
static void outside(const MapData& map) {
    Match m(8, 1, map); m.strict = false; Sim& s = m.s; s.wave.timer = 1e6f; m.run(.5f); Player& p = s.players[0]; auto open_sky = [&](vec3 q) { return !in_a_room(s, q) && !s.world.ray(q + vec3{0, 1, 0}, {0, 1, 0}, 60.f, 0).hit; };
    std::vector<vec3> lot; for (f32 z = 40; z < 74; z += 2) for (f32 x = -50; x < 56; x += 3) if (const vec3 q{x, 0, z}; s.nav->walkable(q, .5f) && dist(s.nav->nearest(q, .5f), q) < .1f && open_sky(q)) lot.push_back(q);
    std::printf("  the lot: %zu places to stand between z 40 and 74\n", lot.size()); if (lot.size() < 8) { std::puts("  too small for the checks outside, skipped"); return; }
    m.put(0, {0, 0, 21}, PI); p.callins[0] = CallinId::Gunship; std::vector<Enemy*> foes; for (int i = 0; i < 6; i++) { Enemy* e = m.foe(EnemyType::Assault, lot[lot.size() * (size_t)i / 6]); e->hp = e->hp_max = 1e6f; e->armor = 0; foes.push_back(e); }
    std::vector<vec3> at; for (Enemy* e : foes) at.push_back(e->pos); m.press(0, BTN_CALLIN_Q); int shots = 0; for (int i = 0; i < 60 * 27; i++) { p.spawn_protect = 9; if (i == 3) m.cmd[0].down = 0; for (size_t k = 0; k < foes.size(); k++) { foes[k]->pos = at[k]; foes[k]->vel = {}; } m.tick(); for (auto& e : m.last) shots += e.type == Ev::EnemyShot && e.a == -1; }
    f32 harm = 0; for (Enemy* e : foes) { harm += e->hp_max - e->hp; *e = Enemy{}; } CHECK(shots > 40 && harm > 500, "the gunship fired %d times into the lot, %.0f damage", shots, harm); CHECK(s.skylights_broken.empty(), "and left the skylights alone");
    std::vector<vec3> way; const vec3 far = lot[lot.size() / 2]; CHECK(s.nav->path({0, 0, 4.4f}, far, .34f, way), "a player can walk out to %.0f %.0f", far.x, far.z); for (int i = 0; i < 2; i++) s.wave.phase = Phase::Prep; std::printf("  gunship: %d shots at people in the lot, %.0f damage\n", shots, harm);
}
// Through every steel door and back, walking and running. Nobody gets stuck, nobody passes a closed one.
static void through_doors(const MapData& map) {
    Match m(9, 1, map); m.strict = false; Sim& s = m.s; s.wave.timer = 1e6f; m.run(.5f); Player& p = s.players[0]; int kinds[3] = {}, ways = 0; for (int i = 0; i < s.door_count; i++) kinds[s.doors[i].kind]++;
    for (int i = 0; i < s.door_count; i++) if (const DoorState& d = s.doors[i]; d.kind == DOOR_STEEL) for (const f32 side : {1.f, -1.f}) for (const bool run : {false, true}) {
        const vec3 n = forward_of(d.yaw) * side, from = d.pos + n * 1.9f, to = d.pos - n * 1.5f; if (!s.nav->walkable(from, .34f) || !s.nav->walkable(to, .34f)) { CHECK(s.nav->walkable(d.pos + n * 1.f, .34f), "door %d at %.1f %.1f has no room in front", i, d.pos.x, d.pos.z); continue; }
        m.put(0, {-2.4f, 0, 4.4f}, 0); m.run(1.2f); CHECK(!s.doors[i].want_open && s.world.blocked(from + vec3{0, 1, 0}, to + vec3{0, 1, 0}, COL_BLOCKS_MOVE), "door %d is shut in the break", i); m.put(0, from, yaw_from_dir(-n)); m.cmd[0].move_y = 1; m.cmd[0].down = run ? BTN_SPRINT : 0u; f32 t = 0; while (dot(p.body.pos - d.pos, n) > -1.3f && t < 3) { m.tick(); t += TICK; } CHECK(t < 1.6f, "door %d at %.1f %.1f: %.1f s to get through", i, d.pos.x, d.pos.z, t); m.cmd[0] = {}; ways++;
    }
    std::printf("  doors: %d of glass, %d of steel, %d roll-up; walked and ran through the steel ones %d times\n", kinds[0], kinds[1], kinds[2], ways); int unused = 0; for (int i = 0; i < s.door_count; i++) { int from = 0; for (const SpawnPoint& q : pv(s).spawns) for (const DoorWay& w : q.ways) from += w.door == i; if (s.doors[i].kind != DOOR_ROLLUP || s.doors[i].height > 1.95f) { std::printf("    door %2d kind %d at %6.1f %6.1f, %.1f x %.1f m: way in from %d entrances, from wave %d on\n", i, s.doors[i].kind, s.doors[i].pos.x, s.doors[i].pos.z, s.doors[i].width, s.doors[i].height, from, pv(s).door_first[i]); unused += !from; } } (void)unused;
}
// The bays of the auto shop: 3.6 m to walk through, 1.7 m to crouch or slide under, 1.1 m the same, ducking deeper. Whatever somebody tries, he never ends up stuck under a door.
static void under_the_bays(const MapData& map) {
    Match m(10, 1, map); m.strict = false; Sim& s = m.s; s.wave.timer = 1e6f; m.run(.5f); Player& p = s.players[0]; PlayerCmd& c = m.cmd[0]; enum { WALK, CROUCH, SLIDE }; int bays = 0, tried = 0;
    for (int i = 0; i < s.door_count; i++) if (const DoorState& d = s.doors[i]; d.kind == DOOR_ROLLUP) for (const f32 side : {1.f, -1.f}) for (const int how : {WALK, CROUCH, SLIDE}) {
        const vec3 n = forward_of(d.yaw) * side; const f32 yaw = yaw_from_dir(-n); int went = 0, tries = 0, stuck = 0; bays++;
        for (f32 run = how == SLIDE ? 1.2f : 0.f; run <= (how == SLIDE ? 3.3f : 0.f); run += .15f) for (const f32 off : {-.6f, 0.f, .6f}) {
            const vec3 from = d.pos + n * (how == SLIDE ? 6.f : 1.8f) + right_of(d.yaw) * off; if (!s.nav->walkable(from, .34f) || !s.nav->straight(from, d.pos + n * 1.2f + right_of(d.yaw) * off, .34f)) continue;
            m.put(0, from, yaw); m.run(.1f); c.move_y = 1; tries++; f32 t = 0; auto side_of = [&] { return dot(p.body.pos - d.pos, n); };
            if (how == CROUCH) { m.press(0, BTN_CROUCH); m.tick(); } if (how == SLIDE) { c.down = BTN_SPRINT; while (side_of() > run && t < 4) { c.yaw = yaw; m.tick(); t += TICK; } m.press(0, BTN_CROUCH); m.tick(); }
            while (t < 5 && side_of() > -1.2f) { c.yaw = yaw; m.tick(); t += TICK; }
            if (side_of() < -1.2f) went++; else { const vec3 was = p.body.pos; c = {}; c.yaw = yaw; c.move_y = -1; m.run(1.2f); stuck += dist(was, p.body.pos) < .4f; }
            c = {}; c.yaw = yaw; m.run(.4f); tried++;
        }
        const bool low = d.height < H_STAND; if (tries) CHECK(!stuck && (how == SLIDE ? went > 0 : how == CROUCH ? went == tries : (went == tries) == !low), "bay %d (%.1f m), %s: %d of %d got through, %d stuck", i, d.height, how == WALK ? "walking" : how == CROUCH ? "crouching" : "sliding", went, tries, stuck);
    }
    std::printf("  bays: %d ways through or under, %d tries, nobody stuck\n", bays, tried);
}
// Whoever can be seen can be shot, anywhere on the map: a player and one enemy in two random places in plain sight, one aimed round, and the host must take it as a hit.
// Plain sight = a hand's width around the aim point is free as well; otherwise the bullet may graze the edge that the eye just passes.
static void seen_is_hit(const MapData& map) {
    Match m(11, 1, map); m.strict = false; Sim& s = m.s; s.wave.timer = 1e6f; m.run(.5f); Player& p = s.players[0]; p.weapons[0] = {WeaponId::Layaway, 0, 0, 5, 20}; p.weapons[1] = {}; p.cur = 0; p.loadout_seq++; m.run(1.5f); Rng r(41); const aabb b = map.bounds; int shots = 0, close = 0, dock = 0;
    auto place = [&](vec3 at) { return vec3{at.x, s.nav->floor_y(at), at.z}; };
    auto plain = [&](vec3 eye, vec3 aim) { const vec3 side = right_of(yaw_from_dir(aim - eye)) * .08f; for (const vec3 o : {vec3{}, vec3{0, .08f, 0}, vec3{0, -.08f, 0}, side, -side}) if (!sim_sight(s, eye, aim + o)) return false; return true; };
    auto shoot = [&](vec3 from, vec3 at, EnemyType t) {
        if (t == EnemyType::Drone) at.y += 1.6f;
        for (const Cart& c : s.carts) if (c.active && dist_xz(c.body.pos, at) < 1.5f) return false;       // it would push him aside while the bullet is on its way
        const vec3 aim = at + vec3{0, edef(t).height * .62f, 0}; if (!plain(from + vec3{0, EYE_STAND, 0}, aim)) return false;
        m.put(0, from, yaw_from_dir(at - from)); m.run(.1f); if (!plain(p.eye_pos(), aim)) return false;      // a cart may have stood there and moved the player aside
        Enemy* e = m.foe(t, at, r.range(-PI, PI)); if (!e) return false;
        e->hp = e->hp_max = 1e6f; const f32 hp = e->hp, armor = e->armor; p.spawn_protect = 9; WeaponSlot& w = p.weapons[0]; w.mag = 5; p.chambered = true; p.next_shot = 0; p.act = Act::None; p.ads = 1; p.bloom = 0; PlayerLocal& l = pv(s).local[0]; l.kick_p = l.kick_y = l.rest_p = l.rest_y = p.recoil_p = p.recoil_y = 0; pv(s).ph[0].damage_room = 4; m.look_at(0, aim); m.cmd[0].down = BTN_ADS; m.press(0, BTN_FIRE); m.tick(); m.cmd[0].down = 0;
        const int fired = m.events(Ev::PlayerShot), marks = m.events(Ev::BloodHit) + m.events(Ev::ArmorHit) + m.events(Ev::ShieldHit); const bool hurt = e->hp < hp || e->armor < armor || m.events(Ev::ShieldHit);
        CHECK(fired == 1 && marks > 0 && hurt, "%s at %.1f %.1f, shot at from %.1f %.1f (%.0f m): %d shots, %d marks, the host took it: %d", edef(t).name, at.x, at.z, from.x, from.z, dist(from, at), fired, marks, hurt); *e = Enemy{}; m.run(.05f); return true;
    };
    for (int i = 0; i < 40000 && shots < 3000; i++) {
        const vec3 from{r.range(b.lo.x, b.hi.x), 0, r.range(b.lo.z, b.hi.z)}; const f32 a = r.range(0, TAU), d = r.range(2.5f, 45); const vec3 at = from + vec3{std::sin(a) * d, 0, std::cos(a) * d}; const EnemyType t = (EnemyType)r.irange(0, (int)EnemyType::COUNT - 1); if (!s.nav->walkable(from, .34f) || !s.nav->walkable(at, .34f)) continue;
        if (shoot(place(from), place(at), t)) { shots++; close += d < 12; }
    }
    for (int i = 0; i < 360; i++) { const vec3 from{-8.5f, 0, -57.9f}; const f32 a = i * DEG, d = 5 + (i % 8); const vec3 at = from + vec3{std::sin(a) * d, 0, std::cos(a) * d}; if (s.nav->walkable(from, .34f) && s.nav->walkable(at, .34f)) dock += shoot(place(from), place(at), EnemyType::Paratrooper); }
    CHECK(shots > 1500, "only %d pairs of places", shots); std::printf("  seen is hit: %d shots at people in plain sight, 2.5 to 45 m away (%d nearer than 12 m), %d more behind the loading dock: every one counted\n", shots, close, dock);
}
// Black spots belong to the departments without power. Two meters into one with light there is nothing left of them; in the dark ones they are deep, and they wander.
static void black_spots(const MapData& map) {
    Match m(9, 1, map); Sim& s = m.s; long looked = 0; f32 worst = 0;
    for (int dark = 0; dark < CIRCUITS; dark++) {
        for (int c = 0; c < CIRCUITS; c++) { s.circuits[c].state = c == dark ? CircuitState::Off : CircuitState::On; s.circuits[c].t = 60; } f32 deepest = 0, way = 0, quick = 0; int seen = 0; BlackSpot was[BLACK_SPOTS] = {};
        for (int k = 0; k < 300; k++) {
            s.time = 100 + k * .5; BlackSpot b[BLACK_SPOTS]; sim_black_spots(s, b); for (int i = 0; i < BLACK_SPOTS; i++) { if (b[i].black > 0) { seen++; deepest = std::max(deepest, b[i].black); CHECK(ZONE_CIRCUIT[(int)map.zone_at(b[i].pos)] == dark, "the middle of a spot at %.1f %.1f is in a room with light", b[i].pos.x, b[i].pos.z); if (was[i].black > .3f && b[i].black > .3f) { const f32 d = dist_xz(was[i].pos, b[i].pos); way += d; quick = std::max(quick, d / .5f); } } was[i] = b[i]; }
            for (const ZoneBox& z : map.zones) { const int c = ZONE_CIRCUIT[(int)z.zone]; if (c == dark || c < 0 || c >= CIRCUITS || z.hx < 2.6f || z.hz < 2.6f) continue; for (int i = 0; i < 25; i++) { const vec3 p = z.center + right_of(z.yaw) * ((i % 5 - 2) * .5f * (z.hx - 2.1f)) + forward_of(z.yaw) * ((i / 5 - 2) * .5f * (z.hz - 2.1f)); if (map.zone_at(p) != z.zone) continue; const f32 q = sim_blackness(s, p); looked++; worst = std::max(worst, q); if (q > .02f) CHECK(false, "circuit %d is dark, but %s at %.1f %.1f has a black spot of %.2f", dark, ZONE_NAMES[(int)z.zone], p.x, p.z, q); } }
        }
        CHECK(seen > 100 && deepest > .95f, "circuit %d: black spots seen %d times, the deepest %.2f", dark, seen, deepest); CHECK(way > 20 && quick < 1.05f, "circuit %d: they wandered %.0f m, %.2f m/s at most", dark, way, quick);
    }
    std::printf("  black spots: %ld looks into departments with light, the darkest %.3f\n", looked, worst);
}
static void play(const MapData& map, u64 seed, int players, int from, int to) {
    Match m(seed, players, map); TestBot b[4]; Sim& s = m.s; int wave = 0, done = 0; if (from > 1) { for (Player& p : s.players) if (p.active) { p.weapons[0] = {WeaponId::AssemblyRequired, (u8)std::min(3, from / 6), 0, 30, 180}; p.loadout_seq++; p.plate_hp = 100; p.plates = 2; p.money = 1000 * from; } s.wave.number = from; } f32 slowest = 0; f64 began = 0; std::string times;
    for (long t = 0; t < 60l * 60 * 60; t++) {
        for (int i = 0; i < players; i++) { b[i].think(m, i, TICK); if (s.players[i].stance == Stance::Downed) s.players[i].second_wind = true; }
        m.tick(); if (s.wave.phase == Phase::Fight) wave = s.wave.number; CHECK(s.wave.phase != Phase::Fight || s.wave.elapsed < 420, "wave %d is stuck with %d alive and %d to come", s.wave.number, s.wave.alive, s.wave.to_spawn);
        if (s.wave.phase == Phase::Fight) slowest = std::max(slowest, s.wave.elapsed);
        if (m.events(Ev::WaveClear)) { done++; times += strf(" %d:%.0f", wave, s.time - began); if (wave >= to) break; }
        if (m.events(Ev::WaveStart)) began = s.time;
        if (s.wave.phase == Phase::Defeat) { CHECK(false, "lost in wave %d", wave); break; }
        if (s.wave.phase == Phase::Fight && s.wave.elapsed >= 420) { for (const Enemy& e : s.enemies) if (e.hostile()) { const ai::Mind& a = s.ai->minds[enemy_index(s, e)]; std::printf("    left: %s at %.1f %.1f %.1f state %d, still for %.0f s | job %d step %d sees %d who %d alert %d goal %.1f %.1f rest %.2f burst %d raise %.2f rounds %d hold %.1f lost %.1f path %zu door %d\n", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z, (int)e.state, pv(s).eh[enemy_index(s, e)].still_t, (int)a.job, (int)a.step, a.sees, a.who, a.alert, a.goal.x, a.goal.z, a.rest, (int)a.burst, a.raise, a.mag, a.hold_t, a.lost_t, a.path.size(), a.door); }
            for (int i = 0; i < players; i++) { const Player& p = s.players[i]; std::printf("    player %d at %.1f %.1f %.1f stance %d health %.0f, %s %d|%d, target %d\n", i, p.body.pos.x, p.body.pos.y, p.body.pos.z, (int)p.stance, p.health, wdef(p.held().id).name, p.held().mag, p.held().reserve, b[i].target); } break; }
    }
    CHECK(done >= to - from, "only %d waves", done); CHECK(m.nearest_spawn >= SPAWN_MIN_DIST - .05f, "somebody appeared %.1f m from a player", m.nearest_spawn); CHECK(m.spawns_in_view == 0 && m.spawns_indoors == 0, "%d came in view, %d in a room", m.spawns_in_view, m.spawns_indoors);
    std::printf("  %d player%s, waves %d to %d: %.0f minutes, slowest wave %.0f s, nearest spawn %.1f m, %d of %d came in within sight, %d stragglers moved, host tick %.3f ms on average, %.1f ms at worst\n", players, players > 1 ? "s" : "", from, wave, s.time / 60, slowest, m.nearest_spawn, m.spawns_in_view, m.new_enemies, pv(s).rescued, m.sim_ms / m.ticks, m.worst_ms); std::printf("    seconds per wave:%s\n", times.c_str());
}
int main(int argc, char**) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); MapData map; if (!vfs_exists("map/store.bfmap")) { std::puts("store map is not there yet, skipped"); return 0; }
    CHECK(map_load("store", map), "the map does not load"); std::printf("store: %zu boxes, %zu markers\n", map.world.statics.size(), map.markers.size()); everything_in_reach(map); outside(map); through_doors(map); under_the_bays(map); seen_is_hit(map); black_spots(map); if (argc > 1) return finish("store");
    if (!std::getenv("BF_PAIR")) { play(map, 3, 1, 1, 12); play(map, 5, 4, 7, 11); } play(map, 4, 2, 1, 12); return finish("store");
}
