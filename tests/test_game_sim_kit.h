// What the game rule tests share: a match on the test arena that is checked after every tick, and a scripted player good enough to survive in it.
#pragma once
#include "game/sim.h"
#include "game/rules.h"
#include "game/climber.h"
#include "game/falls.h"
#include <cstdlib>
#include <ctime>
#include <map>
#include <algorithm>
using namespace bf;
inline int g_fail = 0, g_checks = 0;
// Every line that fails speaks up twice at most, so that one broken thing does not bury the others.
#define CHECK(x, ...) do { g_checks++; if (!(x)) { static int told = 0; g_fail++; if (told++ < 2) { std::printf("FAIL %s:%d %s  ", __FILE_NAME__, __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } } while (0)
inline f64 cpu_ms() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return t.tv_sec * 1e3 + t.tv_nsec * 1e-6; }                       // time this thread really worked: other programs on the PC do not count
inline const MapData& arena() { static MapData m; static bool ok = map_make_test(m); if (!ok) { std::puts("no test map"); std::exit(1); } return m; }
// The same arena with steel doors in the side walls and two parked cars in the corridor, one in the north and one in the west.
inline const MapData& arena_with_doors() {
    static MapData m; static bool once = false; if (once) return m;
    once = true; map_make_test(m); for (Marker& k : m.markers) if (k.kind == "door" && std::fabs(k.pos.x) > 21.f && std::fabs(k.pos.x) < 23.f) { k.a = 2.4f; k.b = 2.2f; k.c = 1; k.yaw = k.pos.x > 0 ? -PI * .5f : PI * .5f; }      // they look out of the building, as on the real map
    for (const vec3 at : {vec3{13.f, 0, -20.6f}, vec3{-26.7f, 0, 11.f}}) { Obb b; b.center = at + vec3{0, .72f, 0}; b.half = {2.2f, .7f, .85f}; b.yaw = at.x < -20 ? PI * .5f : 0; b.surface = Surface::Metal; m.world.statics.push_back(b); }
    m.world.build(); return m;
}

// A room of the store: inside a department, with a ceiling above (lower than 2.9 m: a trailer or van at the dock). Nobody may appear there, except on a rope.
inline bool in_a_room(const Sim& s, vec3 p) {
    for (const ZoneBox& z : s.map->zones) { const f32 x = p.x - z.center.x, k = p.z - z.center.z, c = std::cos(z.yaw), n = std::sin(z.yaw); if (z.zone != Zone::Outside && std::fabs(x * c - k * n) < z.hx && std::fabs(x * n + k * c) < z.hz) { const RayHit up = s.world.ray(p + vec3{0, .3f, 0}, {0, 1, 0}, 16.f, 0); return up.hit && up.pos.y > 2.9f; } }
    return false;
}

// A fight in which nobody comes and which does not end by itself: for scenes in which somebody lies on the floor. In a break he would simply get up again.
inline void empty_fight(Sim& s) { SimPriv& v = pv(s); s.wave.phase = Phase::Fight; s.wave.elapsed = 5; s.wave.timer = 0; s.wave.total = s.wave.to_spawn = 1; s.wave.alive = s.wave.killed = 0; v.queue.clear(); v.next = 0; v.saboteurs.clear(); v.brownouts.clear(); v.blackout_at = -1; v.def.no_power_s = 0; v.end_t = 0; }

struct Match {
    Sim s; PlayerCmd cmd[SIM_PLAYERS]; std::vector<SimEvent> last, all; bool keep_all = false, strict = true; u32 seen_id = 0; f32 longest_phase = 0; std::map<int, int> count; int new_enemies = 0, extras = 0; f32 nearest_spawn = 1e9f; int spawns_in_view = 0, spawns_indoors = 0, on_ropes = 0; int most_allowed = 0; std::vector<vec3> spawn_places; f64 sim_ms = 0, player_ms = 0, worst_ms = 0; long ticks = 0;
    explicit Match(u64 seed = 1, int players = 1, const MapData& map = arena(), bool start = true) { log_set_level(LogLevel::Warn); sim_init(s, map, seed, true); for (int i = 0; i < players; i++) { char n[16]; std::snprintf(n, sizeof n, "Bot %d", i + 1); sim_add_player(s, n); } if (start) sim_start(s); }
    int players() const { return player_count(s); }
    // The same order a session uses: every player's own machine first, then the host.
    void tick() {
        std::vector<vec3> eyes; for (auto& p : s.players) if (p.alive()) eyes.push_back(p.eye_pos());
        const f64 t0 = cpu_ms(); for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) player_tick(s, i, cmd[i], TICK);
        const f64 t1 = cpu_ms(); std::vector<HitClaim> c; c.swap(s.claims); sim_apply_claims(s, c); std::vector<OutRequest> o; o.swap(sim_outbox(s)); for (auto& q : o) sim_request(s, q.pid, q.r);
        sim_tick(s, TICK); const f64 t2 = cpu_ms(); player_ms += t1 - t0; sim_ms += t2 - t1; worst_ms = std::max(worst_ms, t2 - t1); ticks++;
        for (auto& k : cmd) k.pressed = 0;
        last.swap(s.events); s.events.clear(); for (auto& e : last) count[(int)e.type]++; if (keep_all) all.insert(all.end(), last.begin(), last.end());
        if (strict) check();
    }
    void run(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) tick(); }
    template <class F> bool until(F&& done, f32 limit) { for (int i = (int)(limit / TICK); i > 0; i--) { if (done()) return true; tick(); } return done(); }
    void press(int pid, u32 b) { cmd[pid].pressed |= b; cmd[pid].down |= b; }
    void tap(int pid, u32 b) { press(pid, b); tick(); cmd[pid].down &= ~b; }
    void put(int pid, vec3 at, f32 yaw, f32 pitch = 0) { Player& p = s.players[pid]; p.body.pos = at; p.body.vel = {}; p.body.grounded = true; cmd[pid].yaw = yaw; cmd[pid].pitch = pitch; p.spawn_protect = 0; tick(); }
    void look_at(int pid, vec3 at) { const vec3 d = at - s.players[pid].eye_pos(); cmd[pid].yaw = yaw_from_dir(d); cmd[pid].pitch = pitch_from_dir(d); }
    int events(Ev t) const { int n = 0; for (auto& e : last) n += e.type == t; return n; }
    const SimEvent* find(Ev t) const { for (auto& e : last) if (e.type == t) return &e; return nullptr; }
    void to_fight() { s.wave.timer = 0; tick(); }
    Enemy* foe(EnemyType t, vec3 at, f32 yaw = 0) { Enemy* e = ai_spawn(s, t, at, yaw, WAVES_PER_SHIFT); if (e) { pv(s).eh[enemy_index(s, *e)] = EnemyHost{}; pv(s).eh[enemy_index(s, *e)].last_pos = at; pv(s).mh[enemy_index(s, *e)] = MachineHost{}; s.wave.total++; s.wave.alive++; extras++; seen_id = std::max<u32>(seen_id, e->id); } return e; }     // extra enemy for a scene, with the full health of its kind; the books stay balanced

    void check() {
        const WaveState& w = s.wave; const f32 now = (f32)s.time; (void)now;
        for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.active) {
            CHECK(finite(p.body.pos) && finite(p.body.vel) && std::isfinite(p.yaw) && std::isfinite(p.pitch) && std::isfinite(p.eye) && std::isfinite(p.bloom) && std::isfinite(p.recoil_p), "player %d has a broken number", i);
            CHECK(p.money >= 0 && p.earned >= 0, "player %d money %d", i, p.money); CHECK(p.health >= 0 && p.health <= PLAYER_HP && p.plate_hp >= 0 && p.plate_hp <= 100.f && p.plates == (int)std::ceil(p.plate_hp / 50.f - 1e-4f), "player %d health %.2f plates %.2f/%d", i, p.health, p.plate_hp, p.plates);
            CHECK(p.stamina >= 0 && p.stamina <= 1 && p.ads >= 0 && p.ads <= 1, "player %d gauges", i); CHECK(std::isfinite(p.lean) && std::fabs(p.lean) <= 1 && (p.lean == 0 || !s.world.blocked(p.body.pos + vec3{0, p.eye, 0}, p.eye_pos(), COL_BLOCKS_MOVE)), "player %d leans %.2f into a wall", i, p.lean); CHECK(p.frags <= s.caps.of(Cap::Frags) && p.claymores <= s.caps.of(Cap::Claymores) && p.smokes <= s.caps.of(Cap::Smokes) && p.sentries <= s.caps.of(Cap::Turrets) && p.medkits <= MAX_MEDKITS, "player %d carries too much", i);
            for (const WeaponSlot& g : p.weapons) CHECK(g.id == WeaponId::None ? g.mag == 0 : (g.mag <= weapon_mag_size(g) && g.reserve <= weapon_reserve_max(g)), "player %d %s %d|%d", i, wdef(g.id).name, g.mag, g.reserve);
            CHECK((p.stance == Stance::Dead) == (p.health <= 0 && p.bleed <= 0) && (p.stance == Stance::Downed) == (p.bleed > 0), "player %d stance %d health %.1f bleed %.1f", i, (int)p.stance, p.health, p.bleed);
            if (p.alive() && p.stance != Stance::Mantle) CHECK(char_fits(s.world, p.body.pos + vec3{0, .03f, 0}, p.body.radius - .04f, p.body.height - .06f, p.cart >= 0 ? cart_tag(p.cart) : 0) || on_cart(p.body.pos), "player %d stuck in something at %.2f %.2f %.2f stance %d", i, p.body.pos.x, p.body.pos.y, p.body.pos.z, (int)p.stance);
            CHECK(p.cart < 0 || (s.carts[p.cart].active && s.carts[p.cart].pushed_by == i), "player %d and cart %d disagree", i, p.cart);
        }
        const int alive = team_alive(s); CHECK(w.alive == alive, "alive says %d, counted %d", w.alive, alive);
        if (w.phase == Phase::Fight) { CHECK(w.to_spawn >= 0 && w.to_spawn + w.alive + w.killed == w.total, "wave %d: %d to come + %d alive + %d down != %d", w.number, w.to_spawn, w.alive, w.killed, w.total); const int cap = wave_alive_cap(pv(s).def, players()); const int walk = alive - vehicles_left(s); CHECK(walk <= std::max(cap, most_allowed) + extras, "%d alive, %d allowed", walk, cap); most_allowed = walk > cap ? walk : 0; }
        for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& e = s.enemies[i]; e.active()) {
            CHECK(finite(e.pos) && finite(e.vel) && std::isfinite(e.yaw) && std::isfinite(e.hp) && e.hp <= e.hp_max + .01f, "enemy %d broken", e.id);
            if (e.hostile() && e.type != EnemyType::Drone && !is_vehicle(e.type) && e.rope_y <= 0) CHECK(char_fits(s.world, e.pos + vec3{0, .05f, 0}, std::min(edef(e.type).radius, .5f) - .08f, .7f) || on_cart(e.pos), "enemy %d type %d inside a wall at %.2f %.2f %.2f", e.id, (int)e.type, e.pos.x, e.pos.y, e.pos.z);
            if (e.id > seen_id) {                                                           // just arrived
                if (e.team == TEAM_LIQUIDATORS) { new_enemies++; spawn_places.push_back(e.pos); f32 d = 1e9f; for (auto& p : s.players) if (p.alive()) d = std::min(d, dist_xz(p.body.pos, e.pos)); nearest_spawn = std::min(nearest_spawn, d); bool seen = false; if (e.rope_y <= 0) for (auto& p : s.players) if (p.alive() && !s.world.blocked(p.eye_pos(), e.pos + vec3{0, edef(e.type).height * .8f, 0}, COL_BLOCKS_SIGHT)) seen = true; seen &= !is_vehicle(e.type); spawns_in_view += seen; if (seen) std::printf("  came in view: %s at %.1f %.1f %.1f, state %d, wave %d, door %d; player 0 at %.1f %.1f\n", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z, (int)e.state, s.wave.number, e.door, s.players[0].body.pos.x, s.players[0].body.pos.z); if (e.rope_y > 0) on_ropes++; else spawns_indoors += in_a_room(s, e.pos); }
            }
        }
        for (const Enemy& e : s.enemies) if (e.active()) seen_id = std::max<u32>(seen_id, e.id);
        const bool deep = falls_on(s) && !s.map->card.floors.empty(); const f32 low = deep ? lost_height(s) - 1 : -1.f, high = deep ? s.map->card.floors.back() + 3 : 3.f;
        for (const Cart& c : s.carts) if (c.active) CHECK(finite(c.body.pos) && finite(c.body.vel) && c.body.pos.y > low && c.body.pos.y < high, "cart at %.2f %.2f %.2f", c.body.pos.x, c.body.pos.y, c.body.pos.z);
        for (const Projectile& q : s.projectiles) if (q.kind != ProjKind::None) CHECK(finite(q.body.pos), "projectile");
        for (const SimEvent& e : last) CHECK(e.type != Ev::None && finite(e.pos) && finite(e.dir) && std::isfinite(e.f), "event %d", (int)e.type);
    }
    bool on_cart(vec3 p) const { for (const Cart& c : s.carts) if (c.active && dist_xz(c.body.pos, p) < 1.f) return true; return false; }                                       // carts roll against people; an overlap for a tick is fine
};

// A person of medium skill: turns at a limited speed, waits for the sights, reloads behind the fight, keeps moving, fixes breakers, spends money between waves.
struct TestBot {
    f32 yaw = 0, pitch = 0, view_yaw = 0, view_pitch = 0;  // what the hand does, and where the gun points with its recoil, which is what the eyes see
    int target = -1; f32 seen_t = 0, burst = 0, rest = 0, side_t = 0, side = 1, path_t = 0, stuck = 0, wander = 0; bool click = false, shopping = true, fresh = true; vec3 before; std::vector<vec3> path; Rng r{7}; int bought = 0; f32 skill = 1, off = 0, may = 0; std::string log;
    // human: he sees what is in front of him and needs a moment to notice it. What is behind him he only finds by its shots or its steps.
    // camps: he holds one place, does not go more than `leash` meters away from it to fight, and comes back to it after every errand.
    bool camps = false; vec3 post; f32 leash = 4;
    static bool same_floor(const Sim& s, vec3 q, vec3 at, f32 r) { return s.nav->walkable({q.x, at.y + .1f, q.z}, r) && std::fabs(s.nav->floor_y({q.x, at.y + .1f, q.z}) - at.y) < .9f; }      // room to stand there, without stairs in between
    bool human = false; f32 aware[MAX_ENEMIES] = {}; u16 aware_id[MAX_ENEMIES] = {};
    bool notices(int i, const Enemy& e, vec3 eye, bool open, f32 dt) {
        if (!human) return open;
        if (aware_id[i] != e.id) { aware_id[i] = e.id; aware[i] = 0; }
        open = open || dist(chest(e), eye) < 1.7f;          // so close that he feels him, also through the strips of a curtain
        f32 way = -.35f; if (open) { const f32 far = dist(chest(e), eye), side = std::fabs(wrap_pi(yaw_from_dir(chest(e) - eye) - view_yaw)); const bool loud = e.state == EState::Fire || is_vehicle(e.type); way = (side < .35f ? 1.f / (.12f + .012f * far) : side < .85f ? 1.f / (.3f + .022f * far) : loud ? 1.3f : far < 5.f ? .9f : 0.f) * (.6f + .5f * skill); }
        aware[i] = clampf(aware[i] + way * dt, 0.f, 1.2f); return open && aware[i] >= 1.f;
    }
    // Hurt, he runs to the nearest place where the fewest can see him, and comes back when he feels better.
    bool hiding = false; f32 hide_t = 0, hide_for = 0; vec3 hide;
    void find_cover(const Sim& s, const Player& p) {
        f32 least = 1e9f; hide = p.body.pos; for (int k = 0; k < 49; k++) {
            const f32 a = (f32)(k % 16) * PI / 8.f, r = k == 48 ? 0.f : k < 16 ? 3.f : k < 32 ? 6.5f : 11.f; const vec3 q = p.body.pos + vec3{std::sin(a), 0, std::cos(a)} * r; if (!same_floor(s, q, p.body.pos, .4f) || (camps && dist_xz(q, post) > leash + 2.f)) continue;
            int seen = 0; for (const Enemy& e : s.enemies) if (e.hostile() && dist_xz(e.pos, q) < 45 && sim_sight(s, q + vec3{0, 1.5f, 0}, chest(e))) seen += is_vehicle(e.type) ? 3 : 1;
            if (const f32 cost = 3.f * (f32)seen + .2f * r; cost < least) { least = cost; hide = q; }
        }
    }
    int flick = 0;                                          // so many times a step to the side took the helicopter out of his sight again, in a doorway for example: then he stands still while he sees it, as anybody would
    f32 view_t = 0, unseen_t = 0, blank_t = 0 /* he stands where he should see the helicopter, but he does not: a step beside the gap */; vec3 view;
    static bool behind(const Enemy& e, vec3 at) { return dot(normalize(flat(at - e.pos)), forward_of(e.yaw)) < -.45f; }
    static vec3 view_of(const Sim& s, const Player& p, const Enemy& e, bool nearer = false) {      // the nearest place on foot from where a helicopter can be hit, or the grill of a tank
        if (s.map->card.tall() && e.type != EnemyType::Tank) {      // whole floors over each other: any place of any floor
            vec3 best = e.pos; f32 least = 1e9f; std::vector<vec3> way; for (int c = 0; c < s.nav->cells(); c += 11) if (s.nav->clearance[(size_t)c] > 1) { const vec3 q = s.nav->middle(c); const f32 far = dist(q, e.pos), cost = dist_xz(q, p.body.pos) + std::fabs(q.y - p.body.pos.y) * 3.f + .3f * std::fabs(far - 21.f); if (far > 42.f || cost >= least || !sim_sight(s, q + vec3{0, 1.6f, 0}, chest(e)) || !clear(s, q + vec3{0, 1.6f, 0}, chest(e))) continue; least = cost; best = q; } return best;
        }
        if (e.type == EnemyType::Tank) { vec3 best = p.body.pos; f32 least = 1e9f; for (int k = 0; k < 60; k++) { const f32 a = e.yaw + ((f32)(k % 12) - 5.5f) * .17f, r = 5.5f + 2.f * (f32)(k / 12); const vec3 q = vec3{e.pos.x, 0, e.pos.z} + vec3{std::sin(a), 0, std::cos(a)} * r; if (!behind(e, q) || !s.nav->walkable(q, .4f) || !clear(s, q + vec3{0, 1.6f, 0}, chest(e))) continue; if (const f32 cost = dist_xz(q, p.body.pos) + .5f * std::fabs(r - 8.f); cost < least) { least = cost; best = q; } } return best; }
        vec3 best = e.pos; best.y = 0; std::vector<std::pair<f32, vec3>> all; for (int k = 0; k < (nearer ? 32 : 64); k++) {
            const f32 a = (f32)(k % 16) * PI / 8.f, r = 9.f + 6.f * (f32)(k / 16); const vec3 q = vec3{e.pos.x, 0, e.pos.z} + vec3{std::sin(a), 0, std::cos(a)} * r; if (!s.nav->walkable(q, .4f) || !sim_sight(s, q + vec3{0, 1.6f, 0}, chest(e))) continue;
            all.push_back({dist_xz(q, p.body.pos) + .3f * std::fabs(r - 21.f), q});
        }
        // Only a place he can walk to: between two trailers behind the store there is room to stand, but no way in.
        std::sort(all.begin(), all.end(), [](auto& a, auto& b) { return a.first < b.first; }); std::vector<vec3> way; for (auto& [cost, q] : all) if (s.nav->path(p.body.pos, q, .4f, way) && !way.empty() && dist_xz(way.back(), q) < 1.f) return q;
        return best;
    }
    static vec3 chest(const Enemy& e) { const EnemyDef& d = edef(e.type); if (e.type == EnemyType::Tank) return e.pos + vec3{0, 1.25f, 0} - forward_of(e.yaw) * 2.8f; if (is_vehicle(e.type)) return enemy_center(e); return e.pos + vec3{0, e.rope_y + (e.type == EnemyType::Drone ? .15f : e.type == EnemyType::Dog || e.type == EnemyType::RoboDog ? d.height * .62f : d.height * .68f), 0}; }
    static vec3 head(const Enemy& e) { if (is_vehicle(e.type)) return enemy_center(e); const EnemyDef& d = edef(e.type); return e.pos + vec3{0, e.rope_y + d.height - .13f, 0}; }
    Climber climb;                                          // over a ladder when that is shorter than the stairs
    // On a map with a depth: he never walks over an edge that he sees. A person who fights does not look behind himself, and now and then he forgets the edge there (heedless), a clumsy one more often than a good one.
    bool heedless = false, keen = false; bool walks_over(const Sim& s, const Player& p, vec3 move) const { return human && heedless && dot(normalize(flat(move)), forward_of(view_yaw)) < .5f && drop_ahead(s, p.body.pos, move, 1.4f) < 1.4f; }
    bool walk(const Sim& s, const Player& p, vec3 to, f32 near, f32 dt, vec3& move) {
        if (dist_xz(p.body.pos, to) < near && std::fabs(p.body.pos.y - to.y) < 1.5f) { path.clear(); path_t = 0; return true; }
        path_t -= dt; if (path_t <= 0) { path_t = 1.f; path.clear(); s.nav->path(p.body.pos, to, .4f, path); f32 l = 0; vec3 q = p.body.pos; for (const vec3& w : path) { l += dist(q, w); q = w; } climb.choose(s, p, to, path.empty() ? 60.f : l, r); }
        while (!path.empty() && dist_xz(p.body.pos, path.front()) < .4f) path.erase(path.begin());
        const vec3 next = path.empty() ? to : path.front(); move = normalize(flat(next - p.body.pos)); return false;
    }
    void turn(vec3 eye, vec3 at, f32 speed, f32 dt, f32& error) { const vec3 d = at - eye; const f32 wy = wrap_pi(yaw_from_dir(d) - view_yaw), wp = pitch_from_dir(d) - view_pitch; error = std::sqrt(wy * wy + wp * wp); const f32 k = std::min(1.f, 13.f * dt), m = speed * dt; yaw = wrap_pi(yaw + clampf(wy * k, -m, m)); pitch = clampf(pitch + clampf(wp * k, -m, m), -1.4f, 1.4f); }
    void think(Match& m, int me, f32 dt) {
        Sim& s = m.s; const Player& p = s.players[me]; PlayerCmd c; const PlayerCmd old = m.cmd[me]; if (fresh) { fresh = false; yaw = p.yaw; before = p.body.pos; r = Rng(1000 + me); }
        view_yaw = p.yaw; view_pitch = p.pitch;
        auto press = [&](u32 b) { c.down |= b; if (!(old.down & b)) c.pressed |= b; };
        if (!p.alive()) { m.cmd[me] = c; m.cmd[me].yaw = yaw; return; }
        if (!human && p.stance != Stance::Downed && p.weapons[0].mag + p.weapons[0].reserve + p.weapons[1].mag + p.weapons[1].reserve < 8) for (WeaponSlot& w : s.players[me].weapons) if (w.id != WeaponId::None) { w.reserve = (u16)std::min(weapon_reserve_max(w), wdef(w.id).mag * 3); s.players[me].loadout_seq++; break; }      // a person would pick up a gun from the floor now
        const vec3 eye = p.eye_pos(); int best = -1, closest = -1; f32 score = 1e9f, close_d = 1e9f; const bool drops = pv(s).def.heli_drops && vehicles_left(s) > 0;      // men keep coming until it is down
        for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& e = s.enemies[i]; if (!e.hostile()) continue; const f32 d = dist(e.pos, p.body.pos); const f32 far = drops && is_vehicle(e.type) ? 0.f : d; if (far < close_d) { close_d = far; closest = i; } if (e.type == EnemyType::Tank && !behind(e, p.body.pos)) continue; const f32 k = d * (e.type == EnemyType::Dog ? .5f : e.type == EnemyType::Marksman ? .6f : 1.f) + (is_vehicle(e.type) ? (drops ? -24.f : 6.f) : 0.f) - (i == target ? 5.f : 0.f); if (d < 60 && (human || k < score) && notices(i, e, eye, shows(s, eye, chest(e)) || shows(s, eye, head(e)), dt) && k < score) { score = k; best = i; } }
        if (s.wave.phase != Phase::Fight) flick = 0; if (best < 0 && target >= 0 && seen_t < .6f && is_vehicle(s.enemies[target].type)) flick++;
        if (best != target) { target = best; seen_t = 0; if (falls_on(s)) keen = r.chance(clampf(.2f + .5f * skill, .2f, .8f)); } if (best >= 0) blank_t = 0;      // keen: he notices when an enemy stands with his back to an edge, and what that is good for
        const WeaponSlot& g = p.held(); const WeaponDef& d = wdef(g.id); vec3 move{}; f32 err = 9; bool run = false; side_t -= dt; if (side_t <= 0) { side_t = r.range(.5f, 1.6f); side = r.chance(.5f) ? 1.f : -1.f; if (falls_on(s)) heedless = r.chance(clampf(.55f - .36f * skill, .05f, .5f)); }
        if (fall_gone(s, me) > 0) { path.clear(); path_t = 0; climb.ladder = -1; m.cmd[me] = c; m.cmd[me].yaw = yaw; return; }      // he falls: nothing to do but look
        const Player* hurt = nullptr; int hurt_id = -1; for (int i = 0; i < SIM_PLAYERS; i++) if (i != me && s.players[i].active && s.players[i].stance == Stance::Downed) { hurt = &s.players[i]; hurt_id = i; }
        const Interact* job = nullptr; f32 job_d = 1e9f; auto want = [&](const Interact& i, f32 extra) { const f32 k = dist_xz(i.pos, p.body.pos) + extra; if (k < job_d) { job_d = k; job = &i; } }; const bool calm = s.wave.phase == Phase::Prep || s.wave.phase == Phase::Victory;
        const bool tank = vehicles_left(s) > 0 && s.wave.alive <= 3 && closest >= 0 && std::any_of(std::begin(s.enemies), std::end(s.enemies), [](const Enemy& e) { return e.hostile() && e.type == EnemyType::Tank; });      // it puts out the lights again and again: first the tank, then the breakers
        if (p.stance != Stance::Downed) for (const Interact& i : s.interacts) {
            if (i.kind == Interact::Breaker && s.circuits[i.circuit].state == CircuitState::Off && (me == 0 || calm) && !tank) want(i, 0);
            if (i.kind == Interact::Medicine && i.available && p.health < 50 && !p.medkits) want(i, 5);
            if (calm && shopping && s.wave.timer > 4 && i.available) {
                if (i.kind == Interact::GunLaptop && wants_gun(p) != WeaponId::None) want(i, 0);
                if (i.kind == Interact::ServiceDesk && ((p.plate_hp < 60 && p.money > 900) || (p.held().reserve < weapon_reserve_max(p.held()) / 2 && p.money > 800) || (p.medkits < 1 && p.money > 1500))) want(i, 8);
                if (i.kind == Interact::ArmorCounter && !p.second_wind && p.money > 4500) want(i, 10);
                if (i.kind == Interact::TuneUpBench && p.held().id == WeaponId::AssemblyRequired && p.held().tier < 3 && p.money > tuneup_price(p.held().tier) + 1200) want(i, 12);
                if (i.kind == Interact::TechLaptop && p.callins[0] == CallinId::None && p.money > 4200) want(i, 14);
            }
        }
        if (climb.busy() && best >= 0 && !climb.on(p)) climb.ladder = -1;                   // somebody is there: first the fight
        const bool climbs = climb.busy(); if (climb.go(s, p, view_yaw, dt)) {
            c.down |= climb.keys; c.pressed |= climb.keys & ~old.down; if (climb.act == Climber::Walk) { walk(s, p, climb.goal, .5f, dt, move); turn(eye, eye + move * 5, 7, dt, err); if (dist_xz(p.body.pos, climb.goal) > 2) c.down |= BTN_SPRINT; } else { move = climb.push; turn(eye, eye + climb.look * 5 + vec3{0, climb.tilt * 5, 0}, 9, dt, err); }
            if (climb.act == Climber::Stick) c.move_y = climb.stick; else if (length2(move) > .01f) { move = normalize(move); c.move_x = dot(move, right_of(yaw)); c.move_y = dot(move, forward_of(yaw)); stuck = dist_xz(p.body.pos, before) < .9f * dt ? stuck + dt : 0; if (stuck > .8f && climb.stage == 0) { press(BTN_JUMP); stuck = 0; path_t = 0; } }
            before = p.body.pos; click = false; c.yaw = yaw; c.pitch = pitch; m.cmd[me] = c; return;
        }
        if (climbs) { path.clear(); path_t = 0; }           // the old way ended at the ladder
        if (p.stance == Stance::Downed && p.second_wind) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; }
        if (best >= 0) {
            const Enemy& e = s.enemies[best]; const f32 far = dist(chest(e), eye); seen_t += dt; const bool shield = e.flags & EF_SHIELD_UP; const bool big = is_vehicle(e.type); vec3 at = (far < 16 && seen_t > .5f && !big && e.type != EnemyType::Drone && e.type != EnemyType::Dog && e.type != EnemyType::RoboDog) || shield || (!big && !shows(s, eye, chest(e))) ? head(e) : chest(e); at += (e.vel - p.body.vel) * .085f;
            turn(eye, at, 9.f * skill, dt, err); if (far > 6 && d.cls != WeaponClass::Melee) c.down |= BTN_ADS; const f32 ok = std::max(.012f, (big ? .8f : at.y > e.pos.y + e.rope_y + 1.5f ? .13f : .24f) / std::max(1.f, far)) * (e.type == EnemyType::Tank ? .45f : 1.f); if (const WeaponSlot& o = p.weapons[1 - p.cur]; big && far > 14 && d.pellets > 1 && o.id != WeaponId::None && o.mag + o.reserve > 0 && p.act == Act::None) press(BTN_WEAPON_NEXT); rest -= dt; off = err; may = ok;      // a shotgun does not reach that far
            if (seen_t > .2f / skill && err < ok && g.mag > 0) { if (d.mode == FireMode::Auto) { if (rest <= 0) { c.down |= BTN_FIRE; burst += dt; if (burst > (far < 8 ? .8f : .35f)) { burst = 0; rest = far < 8 ? .08f : .22f; } } } else if (!click) press(BTN_FIRE); }
            const vec3 to = normalize(flat(e.pos - p.body.pos)); move = vec3{to.z, 0, -to.x} * side; const f32 near = e.type == EnemyType::Riot || e.type == EnemyType::Juggernaut ? 12.f : 7.f; if (far < near) move += to * -1.2f; else if (far > 24) move += to * .8f;
            if (big && flick >= 3) move = {};
            if (camps && dist_xz(p.body.pos + normalize(move) * .8f, post) > leash) { side = -side; move = vec3{to.z, 0, -to.x} * side; if (dist_xz(p.body.pos + move * .8f, post) > leash) move = flat(post - p.body.pos); }
            if (!same_floor(s, p.body.pos + normalize(move) * .8f, p.body.pos, .34f) && !walks_over(s, p, move)) { side = -side; move = vec3{to.z, 0, -to.x} * side; if (!same_floor(s, p.body.pos + normalize(move) * .8f, p.body.pos, .34f)) move = {}; }
            if (big && human && (e.state == EState::Fire || (e.state == EState::Aim && e.state_t > .45f)) && pv(s).mh[best].who == me) { c.down &= ~(u32)(BTN_FIRE | BTN_ADS); c.pressed &= ~(u32)BTN_FIRE; click = false; vec3 way = vec3{to.z, 0, -to.x} * side; if (!same_floor(s, p.body.pos + way * 1.2f, p.body.pos, .34f)) { side = -side; way = way * -1.f; } move = way; turn(eye, eye + way * 5, 9, dt, err); run = true; }
            const f32 over = human && keen && falls_on(s) && !big && e.type != EnemyType::Drone && e.rope_y <= 0 && std::fabs(e.pos.y - p.body.pos.y) < 1.f ? drop_ahead(s, e.pos, e.pos - p.body.pos, 3.f) : 9.f;      // so far behind him the floor ends
            if (over < 1.2f && far < 4.f) { move = to; run = far > 2.f; if (const WeaponSlot& o = p.weapons[1 - p.cur]; far > 2.f && d.pellets <= 1 && wdef(o.id).pellets > 1 && o.mag > 0 && p.act == Act::None) press(BTN_WEAPON_NEXT); }      // the shotgun, or right up to him with the knife
            if (over < 2.4f && far > 6.f && far < 18.f && p.frags > 0 && p.act == Act::None) press(BTN_FRAG);
            if (far < 2.f) press(BTN_MELEE);
            if (p.frags > 0 && ((!big && far > 9 && far < 20 && closest_group(s, e) >= 3) || (e.type == EnemyType::Tank && far > 6 && far < 15)) && p.act == Act::None) press(BTN_FRAG);
            if (p.callins[0] != CallinId::None && s.wave.alive > 8 && !p.marking && p.act == Act::None) press(BTN_CALLIN_Q);
            if (p.marking && !click) press(BTN_FIRE);
        } else if (hurt && p.stance != Stance::Downed) {
            if (walk(s, p, hurt->body.pos, 1.3f, dt, move)) { turn(eye, hurt->body.pos + vec3{0, .4f, 0}, 9, dt, err); if (err < .3f || p.reviving == hurt_id) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; } } else { turn(eye, eye + move * 5, 7, dt, err); run = true; }
        } else if (job && p.stance != Stance::Downed) {
            if (walk(s, p, job->pos + forward_of(job->yaw) * .95f, .55f, dt, move)) {
                turn(eye, job->pos + vec3{0, job->pos.y > .4f ? .1f : 1.2f, 0}, 9, dt, err); if (job->kind == Interact::Breaker || job->kind == Interact::Medicine) { if (err < .3f) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; } } else if (err < .3f) shop(m, me, *job);
            } else { turn(eye, eye + move * 5 + vec3{0, -.2f, 0}, 7, dt, err); run = true; }
        } else if (camps && s.wave.phase == Phase::Fight && !(closest >= 0 && is_vehicle(s.enemies[closest].type) && s.wave.alive + s.wave.to_spawn <= vehicles_left(s))) {      // nobody in sight: back to his place, and there he looks around
            if (!walk(s, p, post, 1.f, dt, move)) { turn(eye, eye + move * 5, 7, dt, err); run = true; } else { wander += dt * .55f; turn(eye, eye + vec3{std::sin(wander), -.12f, std::cos(wander)} * 5.f, 2.2f, dt, err); }
        } else if (closest >= 0 && s.wave.phase == Phase::Fight) { const Enemy& e = s.enemies[closest]; const bool up = is_vehicle(e.type); if (up && (view_t -= dt) <= 0) { view_t = 1.5f; view = view_of(s, p, e, blank_t > 3.f); } unseen_t = !up && dist(e.pos, p.body.pos) < 5.f ? unseen_t + dt : 0; /* close to him for two seconds and still not seen: round the corner */ if (!walk(s, p, up ? view : e.pos, up ? 1.f : unseen_t > 2.f ? 1.2f : 4.f, dt, move)) turn(eye, eye + move * 5, 5, dt, err); else if (up) { blank_t += dt; turn(eye, chest(e), 7.f * skill, dt, err); } run = dist_xz(e.pos, p.body.pos) > 25; }
        else if (calm && s.wave.timer > 2 && p.health >= 45) press(BTN_READY);
        if (human && p.stance != Stance::Downed) {
            if (!hiding && p.health + p.plate_hp < 45 && s.wave.phase == Phase::Fight) { hiding = true; hide_t = hide_for = 0; }
            if (hiding) {
                hide_for += dt; if (p.health > 85 || hide_for > 15 || s.wave.phase != Phase::Fight) hiding = false; if ((hide_t -= dt) <= 0) { hide_t = .8f; find_cover(s, p); }
                if (dist_xz(p.body.pos, hide) > .7f) { path_t = std::min(path_t, .3f); walk(s, p, hide, .5f, dt, move); if (best < 0 || dist(s.enemies[best].pos, p.body.pos) > 7.f) { c.down &= ~(u32)(BTN_FIRE | BTN_ADS); c.pressed &= ~(u32)BTN_FIRE; turn(eye, eye + move * 5, 9, dt, err); run = true; } } else move = {};
            }
        }
        if (s.wave.phase == Phase::Fight) shopping = true;
        const bool idle = p.act == Act::None || p.act == Act::Fire; if (idle && g.reserve > 0 && d.mag > 0 && (g.mag == 0 || (best < 0 && g.mag < weapon_mag_size(g) * .6f))) press(BTN_RELOAD);
        if (idle && g.mag == 0 && g.reserve == 0 && p.weapons[1 - p.cur].id != WeaponId::None && p.weapons[1 - p.cur].mag + p.weapons[1 - p.cur].reserve > 0) press(BTN_WEAPON_NEXT); else if (idle && best < 0 && p.weapons[1 - p.cur].id != WeaponId::None && wdef(p.weapons[1 - p.cur].id).price > d.price && p.weapons[1 - p.cur].mag + p.weapons[1 - p.cur].reserve > 20) press(BTN_WEAPON_NEXT);
        if (idle && p.medkits && p.health < 40 && best < 0) press(BTN_MEDKIT);
        const bool dark = zone_light_level(s, p.body.pos) < .3f; if (dark != p.flashlight) press(BTN_LIGHT);
        if (length2(move) > .01f) {
            move = normalize(move); c.move_x = dot(move, right_of(yaw)); c.move_y = dot(move, forward_of(yaw)); if (run && c.move_y > .8f) c.down |= BTN_SPRINT; stuck = dist_xz(p.body.pos, before) < .9f * dt ? stuck + dt : 0; if (stuck > .35f) { if (!falls_on(s) || drop_ahead(s, p.body.pos, move, 2.2f) >= 2.2f) press(BTN_JUMP); stuck = 0; path_t = 0; side = -side; }
        }
        before = p.body.pos; click = c.down & BTN_FIRE; c.yaw = yaw; c.pitch = pitch; m.cmd[me] = c;
    }
    static bool shows(const Sim& s, vec3 eye, vec3 at) { return sim_sight(s, eye, at) && clear(s, eye, at); }
    static bool clear(const Sim& s, vec3 a, vec3 b) { const RayHit h = s.world.ray(a, normalize(b - a), dist(a, b) - .3f); return !h.hit || (h.flags & COL_THIN); }
    static int closest_group(const Sim& s, const Enemy& e) { int n = 0; for (auto& q : s.enemies) n += q.hostile() && dist(q.pos, e.pos) < 5; return n; }
    static WeaponId wants_gun(const Player& p) { bool rifle = false, smg = false; for (auto& w : p.weapons) { rifle |= w.id == WeaponId::AssemblyRequired; smg |= w.id == WeaponId::ExpressLane; } if (!rifle && p.money >= 2900) return WeaponId::AssemblyRequired; if (!rifle && !smg && p.money >= 1500) return WeaponId::ExpressLane; return WeaponId::None; }
    void shop(Match& m, int me, const Interact& i) {
        Sim& s = m.s; const Player& p = s.players[me]; ShopKind k; if (!interact_shop(i, k)) return; Request q{Request::Buy}; q.shop = (u8)k; q.target = (i16)(&i - s.interacts.data()); auto buy = [&](ItemKind item, int arg, int slot = 255) { q.slot = (u8)slot; q.item_kind = (u8)item; q.arg = (u16)arg; const bool ok = sim_request(s, me, q); bought += ok; if (ok) log += strf("%s ", item == ItemKind::Weapon ? wdef((WeaponId)arg).name : "item"); return ok; }; bool any = false;
        if (k == ShopKind::Gun) { if (const WeaponId g = wants_gun(p); g != WeaponId::None) any = buy(ItemKind::Weapon, (int)g); if (p.money > 1000 && p.frags < 2) any |= buy(ItemKind::Frag, 1); if (falls_on(s) && human && me % 2 == 0 && p.money > 2400) for (int i = 0; i < 2; i++) if (p.weapons[i].id == WeaponId::StockingStuffer && p.weapons[1 - i].id != WeaponId::Doorbuster) { any |= buy(ItemKind::Weapon, (int)WeaponId::Doorbuster, i); break; }      /* every other one likes a shotgun there */ if (human) any |= buy(ItemKind::AmmoAll, 0); } else if (k == ShopKind::Service) { if (p.plate_hp < 60) any = buy(ItemKind::Plate, 1); if (p.held().reserve < weapon_reserve_max(p.held()) / 2) any |= buy(ItemKind::Ammo, 0); if (p.medkits < 1 && p.money > 1500) any |= buy(ItemKind::Medkit, 1); }
        else if (k == ShopKind::Armor) any = buy(ItemKind::SelfRevive, 1); else if (k == ShopKind::TuneUp) any = buy(ItemKind::TuneUp, p.held().tier); else if (k == ShopKind::Tech) any = buy(ItemKind::Callin, r.chance(.5f) ? (int)CallinId::Mortar : (int)CallinId::Airstrike);
        if (!any) shopping = false;
    }
};
inline int finish(const char* name) { if (g_fail) { std::printf("%s: %d of %d checks FAILED\n", name, g_fail, g_checks); return 1; } std::printf("%s ok (%d checks)\n", name, g_checks); return 0; }
