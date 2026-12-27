// The store must not change while the engine learns other maps: no card entry and no marker means today's path through the code. Six fixed games in the store (waves 1, 3, 5, 8, 10 and 15, two scripted
// players, a check sum every 600 steps) and the parts everything stands on (grid, ways, entrances, sky, lamps) are compared with the recording in tests/store_same.txt.
//   test_game_store_same              half a minute; says which part or which game differs first, and where the two players were
//   test_game_store_same --record     writes the recording anew. Only for a change of the store's rules that is wanted, and only by the lead, who says so in docs/changes/lead.md
//   test_game_store_same --trace 5 1200 1800      one line per step of the game of wave 5: run it with the old and the new program, and the first line that differs is the step in which something went another way
#include "store_same_players.h"
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <thread>
static MapData store;
struct Hash {
    u64 h = 1469598103934665603ull;
    void raw(const void* p, size_t n) { for (size_t i = 0; i < n; i++) h = (h ^ ((const u8*)p)[i]) * 1099511628211ull; }
    Hash& operator<<(f32 x) { x += 0.f; raw(&x, 4); return *this; }                          // + 0: minus zero is zero
    Hash& operator<<(vec3 p) { return *this << p.x << p.y << p.z; }
    Hash& operator<<(i64 x) { raw(&x, 8); return *this; } Hash& operator<<(int x) { return *this << (i64)x; } Hash& operator<<(u32 x) { return *this << (i64)x; } Hash& operator<<(bool x) { return *this << (i64)x; } Hash& operator<<(u64 x) { raw(&x, 8); return *this; }
    Hash& operator<<(f64 x) { raw(&x, 8); return *this; }
    Hash& operator<<(const char* t) { raw(t, std::strlen(t)); return *this; } Hash& operator<<(const std::string& t) { raw(t.data(), t.size()); return *this; }
};
static void add(Hash& h, const WeaponSlot& w) { h << (int)w.id << (int)w.tier << (int)w.attach << (int)w.mag << (int)w.reserve; }

// ---- a game: everything other machines get to see, and the random numbers ----
static u64 digest(const Sim& s) {
    Hash h; h << s.tick << (int)s.wave.phase << s.wave.number << s.wave.timer << s.wave.elapsed << s.wave.in_store << s.wave.to_spawn << s.wave.alive << s.wave.killed << s.wave.total << s.wave.blackout << s.wave.blackout_t << s.wave.flash_sale << s.wave.flash_sale_next << s.wave.over << s.scan_t << s.rain << (int)s.next_id;
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.active) {
        h << i << p.body.pos << p.body.vel << p.body.height << p.body.grounded << p.yaw << p.pitch << (int)p.stance << p.eye << p.health << p.plate_hp << p.stamina << p.bleed << p.since_hurt << (int)p.plates << p.second_wind << (int)p.medkits << (int)p.cur << p.ads << (int)p.act << p.act_t << p.next_shot << p.bloom << p.recoil_p << p.recoil_y << (int)p.shot_seq << p.chambered;
        h << (int)p.frags << (int)p.claymores << p.cook << (int)p.callins[0] << (int)p.callins[1] << p.money << p.earned << (int)p.kills << (int)p.headshots << (int)p.downs << (int)p.revives << p.flashlight << p.drink_t << (int)p.cart << (int)p.reviving << p.revive_t << p.use_t << (int)p.use_target << p.ready << p.spawn_protect << p.redeem << p.shield << (int)p.sentries; for (const WeaponSlot& w : p.weapons) add(h, w); add(h, p.backup);
    }
    for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& e = s.enemies[i]; e.active()) h << i << (int)e.id << (int)e.type << (int)e.team << (int)e.look << (int)e.state << e.state_t << e.pos << e.vel << e.yaw << e.aim_yaw << e.aim_pitch << e.hp << e.hp_max << e.armor << (int)e.flags << (int)e.gun << (int)e.owner << (int)e.shot_seq << (int)e.hit_seq << e.rope_y << (int)e.goal << (int)e.door << (int)e.rounds;
    for (int i = 0; i < MAX_PROJECTILES; i++) if (const Projectile& q = s.projectiles[i]; q.kind != ProjKind::None) h << i << (int)q.kind << (int)q.owner << q.body.pos << q.body.vel << q.fuse << (int)q.id;
    for (int i = 0; i < MAX_PICKUPS; i++) if (const Pickup& q = s.pickups[i]; q.kind != PickupKind::None) { h << i << (int)q.kind << q.pos << (int)q.amount << q.ttl << (int)q.id; add(h, q.gun); }
    for (int i = 0; i < MAX_CARTS; i++) if (const Cart& c = s.carts[i]; c.active) h << i << c.body.pos << c.body.vel << c.body.yaw << (int)c.pushed_by << (int)c.claymores << c.hp;
    for (int i = 0; i < MAX_PLACED; i++) if (const Placed& q = s.placed[i]; q.active) h << i << (int)q.id << q.pos << q.yaw << (int)q.cart << q.arm;
    h << s.door_count; for (int i = 0; i < s.door_count; i++) { const DoorState& d = s.doors[i]; h << d.pos << d.yaw << d.width << d.height << (int)d.kind << d.want_open << d.open << d.ring << d.inward; }
    for (const Interact& i : s.interacts) h << (int)i.kind << i.pos << i.yaw << (int)i.zone << (int)i.circuit << i.available << i.cooldown;
    for (const ZoneLight& z : s.zones) h << z.level << z.target << (int)z.mode << z.mode_t;
    for (const Circuit& c : s.circuits) h << (int)c.state << c.t << c.cut;
    for (const ActiveCallin& c : s.callins) if (c.id != CallinId::None) h << (int)c.id << (int)c.owner << c.pos << c.yaw << c.t << (int)c.step;
    for (const SmokeCloud& c : s.smokes) if (c.radius > 0) h << c.pos << c.t << c.life << c.radius << c.gas;
    for (const u8 n : s.skylights_broken) h << (int)n;
    for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) h << sim_exposure(s, i) << zone_light_level(s, s.players[i].body.pos);
    if (s.nav) h.raw(s.nav->cost.data(), s.nav->cost.size());                                // wrecks and tanks make the floor dearer
    const Objective o = sim_objective(s); h << (o.text ? o.text : "-") << (o.why ? o.why : "-") << o.left << o.count << o.go; return h.h;
}
struct Plan { int wave; u64 seed; int steps, money; };
static const Plan PLANS[] = {{1, 7, 7200, 500}, {3, 11, 7200, 2200}, {5, 23, 7800, 6000}, {8, 41, 7800, 9000}, {10, 59, 9000, 12000}, {15, 83, 9000, 20000}};
struct Look { int wave = 0, step = 0; u64 state = 0, events = 0, dice = 0; std::string text; };

// What the two would not do by themselves, at fixed steps, so that every rule takes part: call-ins, a windscreen, a skylight, somebody who falls out of the world, a sentry gun, a claymore, a shield.
static void extras(StoreGame& g, int wave, int step) {
    Sim& s = g.s; for (int i = 0; i < 2; i++) if (Player& p = s.players[i]; p.stance == Stance::Downed && p.bleed < 14.f) player_get_up(s, i, -1);                     // nobody dies: the game goes on to its last step
    auto near = [&](int pid) { const Player& p = s.players[pid]; vec3 at = p.body.pos + forward_of(p.yaw) * 14.f; f32 d = 60.f; for (const Enemy& e : s.enemies) if (e.hostile() && !is_vehicle(e.type)) if (const f32 k = dist(e.pos, p.body.pos); k < d) { d = k; at = e.pos; } return at; };
    auto call = [&](int pid, CallinId id) { Player& p = s.players[pid]; if (!p.can_fight()) return; p.callins[1] = id; Request q; q.kind = Request::CallIn; q.arg = 1; q.pos = near(pid); q.dir = forward_of(p.yaw); sim_request(s, pid, q); };
    auto tap = [&](int pid, u32 b) { g.cmd[pid].pressed |= b; g.cmd[pid].down |= b; };
    auto is = [&](int w, int at) { return wave == w && step == at; };
    if (is(1, 900) && !pv(s).cars.empty()) { Request q; q.kind = Request::HitCar; q.pos = s.world.statics[(size_t)pv(s).cars[0]].center; sim_request(s, 0, q); }
    if (is(1, 1500)) s.players[1].body.pos.y = -60.f;
    if (is(1, 3000)) if (const auto r = store.find("rope_spawn"); !r.empty()) { Request q; q.kind = Request::BreakSkylight; q.pos = r[0]->pos + vec3{0, r[0]->a, 0}; sim_request(s, 0, q); }
    if (is(3, 1800)) call(0, CallinId::Gunship);
    if (is(3, 2700)) call(1, CallinId::Scan);
    if (is(3, 3600)) s.players[1].shield = SHIELD_HP;
    if (is(5, 1500)) call(1, CallinId::Airstrike);
    if (is(5, 2400)) call(0, CallinId::RoboDog);
    if (is(5, 3600)) call(1, CallinId::Drone);
    if (is(8, 1800)) call(0, CallinId::Mortar);
    if (is(8, 3300)) call(1, CallinId::Gunship);
    if (is(10, 1200)) s.players[0].sentries = 2;
    if (is(10, 1500) || is(10, 4500)) tap(0, BTN_SENTRY);
    if (is(10, 2100)) { s.players[1].claymores = 2; tap(1, BTN_CLAYMORE); }
    if (is(15, 1200)) for (int i = 0; i < 2; i++) s.players[i].frags = MAX_FRAGS;
    if (is(15, 2400)) call(0, CallinId::Airstrike);
    if (is(15, 4200)) call(1, CallinId::Gunship);
}
static std::string where(const Sim& s) {
    std::string t = strf("phase %d wave %d, %d to come, %d alive, %d down;", (int)s.wave.phase, s.wave.number, s.wave.to_spawn, s.wave.alive, s.wave.killed);
    for (int i = 0; i < 2; i++) { const Player& p = s.players[i]; t += strf(" %c at %.2f %.2f %.2f, %.0f health, $%d, %d kills;", 'A' + i, p.body.pos.x, p.body.pos.y, p.body.pos.z, p.health, p.money, p.kills); }
    for (int c = 0; c < CIRCUITS; c++) if (s.circuits[c].state != CircuitState::On) t += strf(" circuit %d off", c);
    return t;
}
static std::vector<Look> play(const Plan& q, int trace_from = -1, int trace_to = -1) {
    StoreGame g; Sim& s = g.s; sim_init(s, store, q.seed, true); sim_add_player(s, "A"); sim_add_player(s, "B"); sim_start(s); waves_begin_prep(s, q.wave, q.wave < 5 ? 12.f : 20.f); StoreBot bot[2]; std::vector<Look> out; Hash ev;
    for (int i = 0; i < 2; i++) { bot[i].r = Rng((u64)(100 + i)); s.players[i].money = q.money; } if (q.wave == 15) give_weapon(s, 1, {WeaponId::Clearance, 0, 0, (u16)wdef(WeaponId::Clearance).mag, (u16)wdef(WeaponId::Clearance).reserve}, 0);
    for (int step = 1; step <= q.steps; step++) {
        for (int i = 0; i < 2; i++) bot[i].think(g, i, TICK);
        extras(g, q.wave, step); g.tick();
        for (const SimEvent& e : s.events) ev << (int)e.type << (int)e.a << (int)e.b << e.c << e.pos << e.dir << e.f;
        s.events.clear();
        if (step >= trace_from && step <= trace_to) std::printf("%d %016llx %016llx %016llx %s\n", step, (unsigned long long)digest(s), (unsigned long long)ev.h, (unsigned long long)s.rng.state, where(s).c_str());
        if (step % 600 == 0) out.push_back({q.wave, step, digest(s), ev.h, s.rng.state, where(s)});
        if (trace_to >= 0 && step >= trace_to) break;
    }
    return out;
}

// ---- what every game stands on ----
struct Part { std::string name; u64 h = 0; std::string text; };
static std::vector<Part> parts() {
    std::vector<Part> out; auto put = [&](const char* name, const Hash& h, std::string text) { out.push_back({name, h.h, std::move(text)}); };
    { Hash h; h << store.hash; put("map", h, strf("%zu boxes, %zu markers", store.world.statics.size(), store.markers.size())); }
    Sim s; sim_init(s, store, 99, true); sim_add_player(s, "A"); const NavGrid& n = *s.nav; Rng r(5); const aabb b = store.bounds; auto somewhere = [&](f32 y0, f32 y1) { return vec3{r.range(b.lo.x, b.hi.x), r.range(y0, y1), r.range(b.lo.z, b.hi.z)}; };
    { Hash h; for (int i = 0; i < 20000; i++) h << (int)store.zone_at(somewhere(-1, 7)); for (const ZoneBox& z : store.zones) h << (int)z.zone << z.center << z.hx << z.hz << z.yaw; put("areas", h, strf("%zu boxes", store.zones.size())); }
    { Hash h; h << n.w << n.h << n.cell << n.origin << n.cells() << (int)n.storeys.size(); for (const f32 y : n.height) h << y; h.raw(n.clearance.data(), n.clearance.size()); h.raw(n.cost.data(), n.cost.size()); put("grid", h, strf("%d x %d, %zu storeys, %d cells", n.w, n.h, n.storeys.size(), n.cells())); }
    { Hash h; for (int i = 0; i < 6000; i++) { const vec3 p = somewhere(-.5f, 6), q = p + vec3{r.range(-9, 9), 0, r.range(-9, 9)}; const f32 rad = i % 3 ? .4f : .53f; h << n.cell_at(p) << n.floor_y(p) << n.walkable(p, rad) << n.straight(p, q, rad) << n.dearest(p, q) << n.strain(p, q); if (i % 4 == 0) h << n.nearest(p, rad); } put("places", h, "6000 places"); }
    { Hash h; std::vector<vec3> way; int found = 0; f32 all = 0; for (int i = 0; i < 400; i++) { const vec3 p = n.nearest(somewhere(0, 5), .4f), q = n.nearest(somewhere(0, 5), .4f); const bool ok = n.path(p, q, i % 3 ? .34f : .53f, way); h << ok << (int)way.size(); found += ok; for (const vec3 k : way) h << k; for (size_t k = 1; k < way.size(); k++) all += dist(way[k - 1], way[k]); } put("ways", h, strf("%d of 400 found, %.0f m", found, all)); }
    { Hash h; for (int i = 0; i < 6; i++) { NavGrid::Flow f; n.flow(n.nearest(somewhere(0, 5), .4f), f, i % 2 ? .53f : .4f); for (const u16 d : f.dist) h << (int)d; for (int k = 0; k < 800; k++) h << n.flow_dir(f, somewhere(0, 5)); } put("fields", h, "6 fields"); }
    { Hash h; std::vector<CoverPoint> c; find_cover(store, n, c); for (const CoverPoint& p : c) h << p.pos << p.yaw << p.low; put("cover", h, strf("%zu places", c.size())); }
    { Hash h; const SimPriv& v = pv(s); int ways = 0; for (const SpawnPoint& q : v.spawns) { h << q.pos << q.yaw << q.first_wave << (int)q.kind << q.height << q.skylight << (int)q.side << (int)q.group << (int)q.entry << q.big; for (const DoorWay& w : q.ways) { h << (int)w.door << w.dist; ways++; } } for (int i = 0; i < s.door_count; i++) h << v.door_first[i]; for (const u8 o : v.outside) h << (int)o; for (const u8 o : v.doorway) h << (int)o; for (const i32 c : v.cars) h << c;
      for (int k = 0; k < 4000; k++) { vec3 p = somewhere(0, 5); h << outdoors(s, p); } put("entrances", h, strf("%zu entrances, %d ways to %d doors, %zu cars", v.spawns.size(), ways, s.door_count, v.cars.size())); }
    { Hash h; const SimPriv& v = pv(s); for (const AirSpot& a : v.air) h << a.pos << a.skylight << a.view; for (const f32 t : v.air_top) h << t; for (const vec3 c : v.crash) h << c; for (const TankPost& t : v.tank.posts) { h << t.pos << t.look; for (const vec3 q : t.sees) h << q; } for (const vec3 q : v.tank.gates) h << q; for (const f32 k : v.tank.room) h << k; put("sky and lot", h, strf("%zu places in the air, %zu to crash, %zu for the tank, %zu ways in for it", v.air.size(), v.crash.size(), v.tank.posts.size(), v.tank.gates.size())); }
    { Hash h; for (const Interact& i : s.interacts) h << (int)i.kind << i.pos << i.yaw << (int)i.zone << (int)i.circuit; for (const Ladder& l : s.ladders) h << l.foot << l.yaw << l.height << l.width; put("machines", h, strf("%zu machines, %zu ladders", s.interacts.size(), s.ladders.size())); }
    { Hash h; for (int c = 0; c < CIRCUITS; c++) { power_init(s); s.time = 40 + c; for (int k = 0; k <= c; k++) power_off(s, (k * 3 + c) % CIRCUITS, false); for (int t = 0; t < 1500; t++) { s.time += TICK; power_tick(s, TICK); if (t % 60) continue; for (int k = 0; k < 60; k++) { const vec3 p = somewhere(0, 5); h << zone_light_level(s, p) << sim_blackness(s, p); } BlackSpot k[BLACK_SPOTS]; sim_black_spots(s, k); for (const BlackSpot& q : k) h << q.pos << q.radius << q.black; for (const ZoneLight& z : s.zones) h << z.level; } } put("lamps", h, "4 failures of 25 s"); }
    { Hash h; for (int w = 1; w <= 40; w++) for (int p = 1; p <= 4; p++) { const WaveDef d = wave_def(w, p); h << d.title << d.hint << d.brownouts << d.saboteurs << d.blackout << d.rain << d.clear_bonus << d.alive_cap << d.skill << d.front << d.no_power_s << d.heli_drops; for (const WaveSpawn& k : d.spawns) h << (int)k.type << k.count << k.start_s << k.gap_s << k.hp; } for (int t = 0; t < (int)EnemyType::COUNT; t++) { const EnemyDef& d = edef((EnemyType)t); h << d.name << d.hp << d.armor << d.speed_walk << d.speed_run << d.radius << d.height << d.sight_m << d.reaction_s << d.gun_damage << d.reward_body << d.reward_head; } put("waves", h, "waves 1 to 40"); }
    return out;
}
static std::string file_name() { const char* root = std::getenv("BF_ROOT"); return std::string(root ? root : BF_DEV_DATA_DIR "/..") + "/tests/store_same.txt"; }
int main(int argc, char** argv) {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!map_load("store", store)) { std::puts("no store, nothing to compare"); return 0; }
    const bool record = argc > 1 && std::string(argv[1]) == "--record"; const int only = std::getenv("BF_ONE") ? std::atoi(std::getenv("BF_ONE")) : 0;
    if (argc > 4 && std::string(argv[1]) == "--trace") { for (const Plan& q : PLANS) if (q.wave == std::atoi(argv[2])) play(q, std::atoi(argv[3]), std::atoi(argv[4])); return 0; }
    const std::vector<Part> now = parts(); std::vector<Look> games[std::size(PLANS)]; std::vector<std::thread> crew;       // two at a time: every game has a grid of its own
    for (int k = 0; k < 2; k++) crew.emplace_back([&, k] { for (size_t i = (size_t)k; i < std::size(PLANS); i += 2) if (!only || PLANS[i].wave == only) games[i] = play(PLANS[i]); });
    for (std::thread& t : crew) t.join();
    if (record) {
        FILE* f = std::fopen(file_name().c_str(), "w"); if (!f) { std::printf("%s cannot be written\n", file_name().c_str()); return 1; }
        std::fprintf(f, "# How the store plays: made by test_game_store_same --record, compared by test_game_store_same. Not to be edited. The numbers: state, events, random numbers.\n");
        for (const Part& p : now) std::fprintf(f, "part|%s|%016llx|%s\n", p.name.c_str(), (unsigned long long)p.h, p.text.c_str());
        for (const auto& g : games) for (const Look& l : g) std::fprintf(f, "game|%d|%d|%016llx|%016llx|%016llx|%s\n", l.wave, l.step, (unsigned long long)l.state, (unsigned long long)l.events, (unsigned long long)l.dice, l.text.c_str());
        std::fclose(f); std::printf("recorded: %s\n", file_name().c_str()); return 0;
    }
    std::map<std::string, std::vector<std::string>> old; { FILE* f = std::fopen(file_name().c_str(), "r"); if (!f) { std::printf("FAIL: %s is missing\n", file_name().c_str()); return 1; }
        char row[2048]; while (std::fgets(row, sizeof row, f)) { std::string t = row; while (!t.empty() && (t.back() == '\n' || t.back() == '\r')) t.pop_back(); std::vector<std::string> c; size_t a = 0; for (size_t i = 0; i <= t.size(); i++) if (i == t.size() || t[i] == '|') { c.push_back(t.substr(a, i - a)); a = i + 1; } if (c[0] == "part" && c.size() >= 4) old["part " + c[1]] = {c[2], c[3]}; if (c[0] == "game" && c.size() >= 7) old["game " + c[1] + " " + c[2]] = {c[3], c[4], c[5], c[6]}; } std::fclose(f); }
    auto hex = [](u64 h) { return strf("%016llx", (unsigned long long)h); }; int bad = 0, same = 0;
    for (const Part& p : now) { const auto q = old.find("part " + p.name); if (q == old.end() || q->second[0] != hex(p.h)) { bad++; std::printf("DIFFERENT %s: now %s, recorded %s%s\n", p.name.c_str(), p.text.c_str(), q == old.end() ? "nothing" : q->second[1].c_str(), p.name == "map" ? "  (another map file: if it is wanted, the lead records anew)" : ""); } else same++; }
    for (const auto& g : games) for (const Look& l : g) {
        const auto q = old.find(strf("game %d %d", l.wave, l.step)); const bool s = q != old.end() && q->second[0] == hex(l.state), e = q != old.end() && q->second[1] == hex(l.events), d = q != old.end() && q->second[2] == hex(l.dice); if (s && e && d) { same++; continue; }
        bad++; std::printf("DIFFERENT game of wave %d between step %d and %d:%s%s%s\n    now      %s\n    recorded %s\n", l.wave, l.step - 600, l.step, s ? "" : " state", e ? "" : " events", d ? "" : " random numbers", l.text.c_str(), q == old.end() ? "nothing" : q->second[3].c_str()); break;      // what comes after it is different anyway
    }
    if (bad) { std::printf("store_same: %d differences, %d equal. The store must play as it did (docs/briefs/maps_engine.md, rule 1): whoever changed it repairs it at once\n", bad, same); return 1; }
    std::printf("store_same ok (%d check sums)\n", same); return 0;
}
