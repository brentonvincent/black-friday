// Every type of enemy in the test arena, alone and in crowds: does he get to the player, does he keep the rules of a fair fight, and does he do what his type is known for? Then the two allies, and what it costs.
//   test_game_ai           everything, half a minute          test_game_ai <scene>     one scene, see SCENES at the end
#include "test_game_ai_kit.h"
using E = EnemyType; using ai::Job;
constexpr f32 NORTH = 0, SOUTH = PI, WEST = PI * .5f, EAST = -PI * .5f; constexpr vec3 LANE{-20, 0, 20.9f};      // the long corridor in the south: 45 m of open floor
static const char* name_of(E t) { return edef(t).name; }

// The arena in an endless break, so that only those are there whom the scene has asked for. The player gets his health back in every tick; what he lost is written down.
struct Scene : Match {
    Meter meter; f32 hurt = 0, most_still = 0; int bites = 0, rounds = 0, hits = 0, through = 0; std::map<int, vec3> was; std::map<int, f32> first_try; TestBot legs; size_t leg = 0; std::vector<vec3> round{{0, 0, 4.6f}, {10.2f, 0, 4.6f}, {10.4f, 0, -4.9f}, {-7.4f, 0, -5.2f}, {-7.9f, 0, 4.4f}}; bool strolls = false;
    explicit Scene(u64 seed, int wave = 9, const MapData& map = arena(), int players = 1) : Match(seed, players, map) { s.wave.timer = 1e6f; s.wave.number = wave; run(.3f); }
    Player& you() { return s.players[0]; }
    ai::Mind& mind(const Enemy& e) { return s.ai->minds[enemy_index(s, e)]; }
    // tough: nothing kills him, so that the scene can go on
    Enemy* add(E t, vec3 at, f32 yaw = 0, bool tough = true) { Enemy* e = foe(t, at, yaw); if (tough) e->hp = e->hp_max = 1e6f; return e; }
    Enemy* by_door(E t, int place) {                        // out in the corridor, sent to a door like everybody in a wave
        const std::vector<SpawnPoint>& all = pv(s).spawns; const u8 kind = t == E::Dog ? 1 : t == E::Drone ? 2 : 0; std::vector<const SpawnPoint*> fit; for (const SpawnPoint& q : all) if (q.kind == kind && (q.big || edef(t).radius < .41f)) fit.push_back(&q);
        const SpawnPoint& q = *fit[(size_t)place % fit.size()]; Enemy* e = add(t, q.pos + vec3{0, kind == 2 ? q.height : 0.f, 0}, q.yaw); e->door = (i8)choose_door(s, q, t); return e;
    }
    void step() {
        for (Player& p : s.players) if (p.active) { p.health = PLAYER_HP; p.plate_hp = 0; p.plates = 0; p.spawn_protect = 0; }
        for (f32& h : s.ai->hurt) h = 0;                    // every hit is the first one of the day: nobody goes easy on him
        if (strolls) { const Player& p = you(); PlayerCmd c; vec3 dir{}; if (legs.walk(s, p, round[leg], .7f, TICK, dir)) leg = (leg + 1) % round.size(); if (length2(dir) > .01f) { c.yaw = yaw_from_dir(dir); c.move_y = 1; } else c.yaw = p.yaw; cmd[0] = c; }
        tick(); meter.after(*this); most_still = std::max(most_still, meter.worst_still);
        for (const SimEvent& e : last) { if (e.type == Ev::PlayerHurt) { hurt += e.f; hits++; } else if (e.type == Ev::EnemyShot || e.type == Ev::DogBite) { rounds += e.type == Ev::EnemyShot; bites += e.type == Ev::DogBite; first_try.try_emplace(e.a, (f32)s.time); } }
        for (const Enemy& e : s.enemies) if (e.hostile()) {  // nobody walks or flies through anything
            const auto [it, fresh] = was.try_emplace(e.id, e.pos); const vec3 up{0, e.type == E::Drone ? .15f : .7f, 0}; if (!fresh) { through += dist_xz(it->second, e.pos) > .4f || s.world.blocked(it->second + up, e.pos + up, COL_BLOCKS_MOVE); it->second = e.pos; }
            if (e.type == E::Drone) CHECK(char_fits(s.world, e.pos, .18f, .37f), "a drone inside something at %.1f %.1f %.1f", e.pos.x, e.pos.y, e.pos.z);
        }
    }
    void play(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) step(); }
    template <class F> bool wait(F&& done, f32 limit) { for (int i = (int)(limit / TICK); i > 0; i--) { if (done()) return true; step(); } return done(); }
    void dark() { for (int c = 0; c < CIRCUITS; c++) power_off(s, c, false); play(2.5f); }
};

// ---- everybody finds his way in and fights ----
static void ways() {
    static const f32 LIMIT[] = {25, 25, 25, 32, 32, 38, 28, 35, 25, 20, 20, 49}; std::puts("ways: from the corridor to a player who strolls through the store, 8 times each\n   type          first attack after   latest   stuck at most   damage in 30 s");
    for (int k = 0; k <= (int)E::Juggernaut; k++) {
        const E t = (E)k; f32 sum = 0, latest = 0, still = 0, harm = 0; int n = 0; const bool rope = t == E::Paratrooper;
        for (int i = 0; i < 8; i++) {
            Scene m(40 + (u64)i, 9, arena_with_doors()); m.put(0, {0, 0, 4.6f}, SOUTH); m.strolls = true; const f64 t0 = m.s.time; Enemy* e;
            if (rope) { e = ai_spawn(m.s, t, {i & 1 ? 13.f : -1.2f, 6.6f, i & 1 ? 5.8f : -.6f}, 0, 9, true); e->hp = e->hp_max = 1e6f; m.s.wave.total++; m.s.wave.alive++; m.extras++; pv(m.s).eh[enemy_index(m.s, *e)] = EnemyHost{}; } else e = m.by_door(t, i * 5 + k);
            const u16 id = e->id; m.play(50); const auto it = m.first_try.find(id); CHECK(it != m.first_try.end(), "%s %d never attacks, at the end he is at %.1f %.1f, job %d", name_of(t), i, e->pos.x, e->pos.z, (int)m.mind(*e).job);
            if (it != m.first_try.end()) { const f32 at = it->second - (f32)t0; n++; sum += at; latest = std::max(latest, at); } still = std::max(still, m.most_still); harm += m.hurt; CHECK(!m.through, "%s went through something %d times", name_of(t), m.through);
        }
        std::printf("   %-12s %12.1f s %11.1f %11.1f s %14.0f\n", name_of(t), sum / (f32)std::max(1, n), latest, still, harm / 8.f * .6f); CHECK(latest <= LIMIT[k], "%s needs %.1f s", name_of(t), latest); CHECK(still <= 4.f, "%s stands still for %.1f s although he wants to walk", name_of(t), still);
    }
}

// ---- so many may shoot at one player at once, and not one more ----
static void limits() {
    static const E CREW[] = {E::Assault, E::Looter, E::Specialist, E::Assault, E::Handler, E::Heavy, E::Assault, E::Riot, E::Paratrooper, E::Assault, E::Looter, E::RoboDog, E::Drone, E::Marksman};
    std::printf("limits: 14 against one who stands in the open, or against two; how many shoot at the same one within half a second\n  ");
    for (const auto& [wave, most] : {std::pair{1, 2}, {4, 4}, {5, 4}, {8, 4}, {10, 5}, {11, 5}, {15, 5}, {25, 6}}) for (int players = 1; players <= 2; players++) {
        Scene m(60 + (u64)wave, wave, arena(), players); m.put(0, {0, 0, 4.6f}, SOUTH); if (players > 1) m.put(1, {9.8f, 0, -4.9f}, WEST); for (int i = 0; i < 14; i++) m.by_door(CREW[i], i * 3 + 1);
        m.play(50); const int seen = m.meter.wave[wave].shooters; std::printf(" wave %d, %d player%s: %d%s", wave, players, players > 1 ? "s" : "", seen, wave == 25 && players == 2 ? "\n" : ","); CHECK(seen <= most, "wave %d, %d players: %d shot at one player at once, %d are allowed", wave, players, seen, most); CHECK(seen >= most - (players > 1), "wave %d, %d players: never more than %d at once", wave, players, seen); CHECK(m.most_still <= 4.f && !m.through, "stuck %.1f s (%s), through walls %d", m.most_still, m.meter.stuck_at.c_str(), m.through);
    }
}

// ---- the gun comes up before the first round, eyes need a moment, the first burst is a warning ----
static void fair() {
    std::puts("fair: from first sight to the first round, how long the gun was up before it, and hits of the first burst and of the later ones, standing player 10 m away (Marksman 34 m)\n   type          sight to shot   gun up   first burst   later");
    for (const E t : {E::Looter, E::Assault, E::Specialist, E::Marksman, E::Riot, E::Heavy, E::Handler, E::RoboDog, E::Drone, E::Paratrooper, E::Juggernaut}) {
        f32 react = 99, up = 99; int shots[2] = {}, hits[2] = {}; const f32 far = t == E::Marksman ? 34.f : 9.5f;
        for (int i = 0; i < 14; i++) {
            Scene m(200 + (u64)i, 9); m.put(0, LANE, EAST); Enemy* e = m.add(t, LANE + vec3{far, t == E::Drone ? 2.4f : 0.f, 0}, EAST); e->state = EState::Move; f32 seen = -1, raised = 0; int bursts = 0; EState before = EState::Move; bool first = true;       // he looks the other way
            for (int k = 0; k < 60 * 14; k++) {
                m.step(); const ai::Mind& a = m.mind(*e); if (a.sees && seen < 0) seen = (f32)m.s.time; if (e->state == EState::Aim) raised += TICK; else if (e->state != EState::Fire) raised = 0; if (e->state == EState::Fire && before != EState::Fire) bursts++;
                const int n = m.events(Ev::EnemyShot), h = m.events(Ev::PlayerHurt); if (n) { if (first) { first = false; react = std::min(react, (f32)m.s.time - seen); up = std::min(up, raised); } shots[bursts > 1] += n; hits[bursts > 1] += h; } before = e->state; if (std::getenv("BF_SHOW") && t == E::Marksman && i < 2 && k % 60 == 30) std::printf("      %2d s: at %.1f %.1f state %d job %d step %d sees %d spot %d burst %d raise %.2f rest %.2f lost %d vain %.1f stage %.1f known %.1f s ago\n", k / 60, e->pos.x, e->pos.z, (int)e->state, (int)a.job, (int)a.step, a.sees, a.spot, a.burst, a.raise, a.rest, a.lost, a.vain, a.stage_t, m.s.time - a.known_at);
            }
        }
        const f32 a = 100.f * (f32)hits[0] / (f32)std::max(1, shots[0]), b = 100.f * (f32)hits[1] / (f32)std::max(1, shots[1]); std::printf("   %-12s %10.2f s %9.2f s %9.0f %% %9.0f %%\n", name_of(t), react, up, a, b); const bool sniper = t == E::Marksman;
        CHECK(shots[0] + shots[1] >= (sniper ? 7 : 24), "%s: only %d rounds", name_of(t), shots[0] + shots[1]); CHECK(react >= edef(t).reaction_s * .85f, "%s shoots %.2f s after he saw him", name_of(t), react); CHECK(up >= (sniper ? 1.2f : .35f), "%s: gun up only %.2f s before the first round", name_of(t), up); CHECK(sniper || a < b * .75f, "%s: the first burst hits with %.0f %%, later ones with %.0f %%", name_of(t), a, b);
    }
}

// ---- marksman ----
static void marksman() {
    f32 least = 99, wander = 0; int shots = 0, places = 0, stood[2] = {}, moved[2] = {}; bool dark = false;
    for (int i = 0; i < 16; i++) for (int walks = 0; walks < 2; walks++) {
        Scene m(300 + (u64)i, 9); m.put(0, LANE + vec3{1.5f, 0, 0}, EAST); Enemy* e = m.add(E::Marksman, {20.f, 0, 20.4f}, WEST); f32 beam = 0; std::vector<std::pair<f32, f32>> aim; std::set<int> spots; f32 side = 1;
        for (int k = 0; k < 60 * 45; k++) {
            if (walks) { const Player& p = m.you(); PlayerCmd c; c.yaw = EAST; if (p.body.pos.z > 21.3f) side = -1; if (p.body.pos.z < 17.4f) side = 1; c.move_x = side; m.cmd[0] = c; }
            const f32 lit = beam; m.step(); beam = e->flags & EF_LASER ? beam + TICK : 0; aim.push_back({e->aim_yaw, e->aim_pitch}); const ai::Mind& a = m.mind(*e); if (a.spot >= 0 && a.step != ai::Step::Run) spots.insert(a.spot);
            if (beam > 0 && beam < TICK * 1.5f) dark = dark || e->state != EState::Aim;
            if (m.events(Ev::EnemyShot)) { shots++; (walks ? moved : stood)[0]++; (walks ? moved : stood)[1] += m.events(Ev::PlayerHurt); least = std::min(least, lit); for (size_t j = aim.size() - 18; j + 2 < aim.size(); j++) wander = std::max(wander, std::fabs(wrap_pi(aim[j].first - aim[aim.size() - 2].first)) + std::fabs(aim[j].second - aim[aim.size() - 2].second)); }
        }
        places += (int)spots.size();
    }
    const f32 a = 100.f * (f32)stood[1] / (f32)std::max(1, stood[0]), b = 100.f * (f32)moved[1] / (f32)std::max(1, moved[0]);
    std::printf("marksman: %d shots, the beam was on for %.2f s at least before each and stood still at the end (moved %.4f rad); hits %.0f %% of those who stand, %.0f %% of those who walk sideways; %.1f places in 45 s\n", shots, least, wander, a, b, (f32)places / 32.f);
    CHECK(shots > 60, "only %d shots", shots); CHECK(least > 1.f, "beam only %.2f s before a shot", least); CHECK(wander < .002f, "the beam moves by %.4f rad right before the shot", wander); CHECK(a > 40 && b < a * .4f, "standing %.0f %%, walking %.0f %%", a, b); CHECK(!dark, "beam on without a raised gun"); CHECK(places >= 32, "he never moves to another place: %d in 32 matches", places);
}

// ---- riot shield ----
static void riot() {
    int opened = 0, soon = 0, walk_open = 0, body = 0, shield = 0, legs = 0; f32 turn = 0, arrive = 0; int strikes = 0;
    for (int i = 0; i < 12; i++) {
        Scene m(400 + (u64)i, 9); m.put(0, LANE, EAST); Enemy* e = m.add(E::Riot, LANE + vec3{15.f, 0, 0}, WEST); f32 open = 0; bool firing = false; const f64 t0 = m.s.time;
        for (int k = 0; k < 60 * 16; k++) {
            m.step(); const bool up = e->flags & EF_SHIELD_UP; open = up ? 0 : open + TICK; const f32 range = dist_xz(e->pos, m.you().body.pos); if (e->state == EState::Move && !up) walk_open++;
            if (e->state == EState::Fire && !firing) { opened++; soon += open < .2f; } firing = e->state == EState::Fire; if (range < 3.f && arrive < 1) arrive = std::max(arrive, (f32)(m.s.time - t0)); strikes += e->state == EState::Melee && e->state_t < TICK * 1.5f;
            if (up && e->state == EState::Move && range > 5.f && k % 20 == 0) { const vec3 eye = m.you().eye_pos(); for (const f32 y : {1.25f, .20f}) { const vec3 d = normalize(e->pos + right_of(e->yaw) * (y < 1 ? .12f : 0.f) + vec3{0, y, 0} - eye); f32 t; HitPart part; if (ray_enemies(m.s, eye, d, 40.f, t, part) >= 0) { if (y > 1) (part == HIT_SHIELD ? shield : body)++; else legs += part == HIT_LEG; } } }
        }
        // the player is suddenly behind him: that is how a flank feels to somebody with 20 kg on his arm
        e->state = EState::Move; e->pos = LANE + vec3{8, 0, 0}; e->yaw = e->aim_yaw = WEST; m.put(0, LANE + vec3{13.f, 0, 0}, WEST); m.hurt = 0; const f64 t1 = m.s.time; m.wait([&] { return std::fabs(wrap_pi(yaw_from_dir(m.you().body.pos - e->pos) - e->yaw)) < .5f; }, 6); turn += (f32)(m.s.time - t1) / 12.f;
    }
    std::printf("riot: %d bursts, %d of them less than .2 s after the shield opened; walking with an open shield %.1f s in 192; from the front %d of %d chest shots hit the shield, %d hit the legs below it; %.1f s until he has turned round; %d strikes\n", opened, soon, (f32)walk_open * TICK, shield, shield + body, legs, turn, strikes);
    CHECK(opened > 20 && !soon, "%d bursts, %d without warning", opened, soon); CHECK(walk_open < 60 * 6, "walks around with an open shield: %.1f s", (f32)walk_open * TICK); CHECK(shield > 20 && !body, "%d shield, %d body", shield, body); CHECK(legs > 10, "legs are covered, too: %d", legs); CHECK(turn > .8f && turn < 3.f, "turns round in %.1f s", turn); CHECK(strikes >= 6, "only %d strikes at somebody who lets him come", strikes);
}

// ---- heavy and Juggernaut ----
// ---- a machine gun keeps their heads down ----
static void pressed() {
    f32 cost[2] = {}; int rounds[2] = {}, ducks[2] = {};
    for (int kind = 0; kind < 2; kind++) for (int i = 0; i < 8; i++) {      // the same fight, once with a pistol and once with the machine gun, both fired a hand's width past them
        Scene m(740 + (u64)i, 12); m.put(0, LANE, EAST); Player& p = m.you(); p.weapons[0] = {kind ? WeaponId::BulkBuy : WeaponId::StockingStuffer}; p.cur = 0; std::vector<Enemy*> men; for (int k = 0; k < 4; k++) men.push_back(m.add(k & 1 ? E::Assault : E::Looter, LANE + vec3{15.f + 2.f * (f32)k, 0, k & 1 ? .8f : -.8f}, WEST));
        for (int k = 0; k < 60 * 20; k++) {
            const Enemy& e = *men[(size_t)(k / 45) % men.size()]; const vec3 at = enemy_center(e) + right_of(e.yaw) * .75f - p.eye_pos(); PlayerCmd c; c.yaw = yaw_from_dir(at); c.pitch = pitch_from_dir(at); c.down = kind || k % 14 < 7 ? BTN_FIRE : 0; c.pressed = kind || k % 14 ? 0 : BTN_FIRE; p.weapons[0].mag = (u16)weapon_mag_size(p.weapons[0]); m.cmd[0] = c; m.step();
            for (const Enemy* q : men) ducks[kind] += (q->flags & EF_CROUCH) != 0;
        }
        cost[kind] += m.hurt / 8; rounds[kind] += m.rounds;
    }
    std::printf("pressed: 20 s against four men at 15 to 21 m, every round goes past them: with a pistol he loses %.0f health (%d rounds at him, heads down %.0f %% of the time), with the machine gun %.0f (%d rounds, %.0f %%)\n", cost[0], rounds[0] / 8, (f32)ducks[0] / (8 * 1200 * 4) * 100, cost[1], rounds[1] / 8, (f32)ducks[1] / (8 * 1200 * 4) * 100);
    CHECK(cost[1] < cost[0] * .7f, "a machine gun does not keep their heads down: %.0f against %.0f", cost[1], cost[0]); CHECK(cost[1] > cost[0] * .12f, "a machine gun stops them completely: %.0f against %.0f", cost[1], cost[0]);
}

// ---- a wall of shields: somebody without a single round stabs at them, for ever if they let him ----
static const MapData& aisle(bool dead_end) {                // a passage 1.5 m wide along the south wall, open at both ends or only at one
    static MapData maps[2]; static bool once[2] = {}; MapData& m = maps[dead_end]; if (once[dead_end]) return m;
    once[dead_end] = true; map_make_test(m); auto wall = [&](vec3 at, vec3 half) { Obb b; b.center = at; b.half = half; b.yaw = 0; b.surface = Surface::Metal; m.world.statics.push_back(b); };
    wall({-15.5f, 1.2f, 20.25f}, {6.f, 1.2f, .1f}); if (dead_end) wall({-21.4f, 1.2f, 21.f}, {.1f, 1.2f, .8f}); m.world.build(); return m;
}
static void wall() {
    for (int kind = 0; kind < 2; kind++) {
        f32 hurt = 0, first = 0, from_behind = 0; int blows = 0, stuns = 0, shots = 0, round_it = 0; constexpr int N = 6;
        for (int i = 0; i < N; i++) {
            const vec3 at{-19.6f, 0, 21.1f}; Scene m(700 + (u64)i, 12, aisle(kind)); m.put(0, at, EAST); m.you().weapons[0] = m.you().weapons[1] = {}; const Enemy* front[3]; for (int k = 0; k < 3; k++) front[k] = m.add(E::Riot, at + vec3{3.f + .9f * (f32)k, 0, k & 1 ? .15f : -.15f}, WEST);
            std::vector<u16> back; for (int k = 0; k < 3; k++) back.push_back(m.add(k == 1 ? E::Looter : E::Assault, at + vec3{7.f + 1.2f * (f32)k, 0, k & 1 ? -.15f : .15f}, WEST)->id);
            const f64 t0 = m.s.time; f32 one = 40; bool behind = false;
            for (int k = 0; k < 60 * 40; k++) {
                const Player& p = m.you(); const Enemy* near = nullptr; for (const Enemy& e : m.s.enemies) if (e.hostile() && (!near || dist_xz(e.pos, p.body.pos) < dist_xz(near->pos, p.body.pos))) near = &e;
                PlayerCmd c; const vec3 to = near ? near->pos - p.body.pos : vec3{1, 0, 0}; c.yaw = yaw_from_dir(to); if (length(flat(to)) < 1.8f && k % 34 == 0) c.pressed = c.down = BTN_MELEE; m.cmd[0] = c; m.step();
                for (const SimEvent& e : m.last) {
                    blows += e.type == Ev::ShieldHit; if (e.type == Ev::PlayerHurt) { hurt += e.f / N; if (std::find(back.begin(), back.end(), (u16)e.b) != back.end()) from_behind += e.f / N; } if (e.type == Ev::EnemyShot && std::find(back.begin(), back.end(), (u16)e.a) != back.end()) { shots++; one = std::min(one, (f32)(m.s.time - t0)); }
                }
                for (const Enemy* w : front) stuns += w->state == EState::Stagger && w->state_t < TICK * 1.5f;
                for (const Enemy& e : m.s.enemies) behind |= e.hostile() && e.type != E::Riot && e.pos.x < at.x - 1.f;
            }
            first += one / N; round_it += behind;
        }
        std::printf("wall, %s: 40 s with a knife against three shields and three men behind them: %d blows against a shield, %d times somebody stumbles; he loses %.0f health, %.0f of it from the men behind, who fire %d rounds, the first one after %.1f s; somebody came round the back in %d of %d\n", kind ? "a dead end" : "an aisle", blows / N, stuns / N, hurt, from_behind, shots / N, first, round_it, N);
        CHECK(hurt > 250, "a knife holds three shields off: only %.0f health in 40 s", hurt); if (!kind) CHECK(first < 14.f && from_behind > 60 && round_it >= 3, "the men behind the shields: first round after %.1f s, %.0f health in 40 s, %d of %d came round", first, from_behind, round_it, N);
    }
}

static void heavies() {
    for (const E t : {E::Heavy, E::Juggernaut}) {
        f32 spin = 99, walked = 0, fired = 0, rest = 0; int bursts = 0, rounds = 0, falls = 0; f32 down = 0;
        for (int i = 0; i < 8; i++) {
            Scene m(500 + (u64)i, t == E::Heavy ? 14 : 10); m.put(0, LANE, EAST); Enemy* e = m.add(t, LANE + vec3{24.f, 0, 0}, WEST); e->armor = edef(t).armor; f32 up = 0; EState before = EState::Move; vec3 at = e->pos;
            for (int k = 0; k < 60 * 30; k++) {
                m.step(); if (e->state == EState::Aim) up += TICK; else if (e->state != EState::Fire) up = 0;
                if (k == 60) { int& mag = m.s.ai->minds[enemy_index(m.s, *e)].mag; mag = std::min(mag, 30); }      // the end of a belt: he has to change it once in these 30 s
                if (e->state == EState::Fire) { if (before != EState::Fire) { bursts++; if (bursts == 1 || before == EState::Aim) spin = std::min(spin, up); } fired += TICK; walked += dist_xz(at, e->pos); rounds += m.events(Ev::EnemyShot); } else if (e->state == EState::Reload) rest += TICK;
                at = e->pos; before = e->state;
            }
            if (t == E::Juggernaut) for (int layer = 0; layer < 3; layer++) { e->hp = e->hp_max; const f32 want = e->armor - edef(t).armor / 3.f - 2.f; int guard = 0; m.wait([&] { return e->state != EState::Stagger; }, 3); while (e->armor > std::max(0.f, want) && guard++ < 400) { sim_hurt_enemy(m.s, *e, 20.f, HIT_BODY, enemy_center(*e), {1, 0, 0}, 0, WeaponId::AssemblyRequired, (u8)Hurt::Bullet); m.step(); } const f64 t0 = m.s.time; if (e->state == EState::Stagger) falls++; m.wait([&] { return e->state != EState::Stagger; }, 3); down += (f32)(m.s.time - t0) / 24.f; }
        }
        std::printf("%s: spins up for %.2f s at least, %d rounds in one go, walks %.1f m/s while he fires, %.1f s to change the belt", name_of(t), spin, rounds / std::max(1, bursts), walked / std::max(.1f, fired), rest / 8.f); if (t == E::Juggernaut) std::printf("; on one knee %d of 24 times when a layer broke, for %.1f s", falls, down); std::puts("");
        CHECK(spin >= (t == E::Heavy ? .4f : .35f), "spin %.2f", spin); CHECK(rounds / std::max(1, bursts) >= (t == E::Heavy ? 10 : 25), "%d rounds in one go", rounds / std::max(1, bursts)); CHECK(walked / std::max(.1f, fired) > .3f, "he stands while he fires"); CHECK(rest > 8 * 2.5f, "changes the belt in %.1f s", rest / 8.f); if (t == E::Juggernaut) CHECK(falls >= 22 && down > .7f, "falls to his knee %d of 24 times for %.1f s", falls, down);
    }
}

// ---- dogs ----
static void dogs() {
    int leaps[2] = {}, bites[2] = {}, both = 0, sudden = 0, calm = 0, wild = 0; f32 nearest = 99;
    for (int i = 0; i < 12; i++) for (int dodges = 0; dodges < 2; dodges++) {
        Scene m(600 + (u64)i, 13); m.put(0, {0, 0, 4.6f}, SOUTH); std::vector<Enemy*> pack; Enemy* boss = m.add(E::Handler, {-19.f, 0, 19.f}, NORTH); for (int k = 0; k < 4; k++) pack.push_back(m.by_door(E::Dog, k)); std::map<int, f32> low; std::map<int, EState> before; f32 side = 1, hold = 0;
        auto watch = [&] {
            int air = 0; for (Enemy* d : pack) { air += d->state == EState::Leap; if (d->state == EState::Aim) low[d->id] += TICK; if (d->state == EState::Leap && before[d->id] != EState::Leap) { leaps[dodges]++; sudden += low[d->id] < .28f; } if (d->state != EState::Aim) low[d->id] = 0; before[d->id] = d->state; if (d->state == EState::Leap && d->state_t > .3f) nearest = std::min(nearest, dist_xz(d->pos, m.you().body.pos)); } both = std::max(both, air); bites[dodges] += m.events(Ev::DogBite);
        };
        for (int k = 0; k < 60 * 24; k++) {
            if (dodges) {                                   // a person who watches the dogs steps aside when one lies down for the leap
                const Player& p = m.you(); PlayerCmd c; const Enemy* d = nullptr; for (Enemy* q : pack) if ((q->state == EState::Aim && q->state_t > .16f) || (q->state == EState::Leap && q->state_t < .3f)) d = q; if (d) { c.yaw = yaw_from_dir(d->pos - p.body.pos); if (hold <= 0) { side = -side; hold = .5f; } if (!m.s.nav->walkable(p.body.pos + right_of(c.yaw) * (side * 1.2f), .36f)) side = -side; c.move_x = side; } else c.yaw = p.yaw; hold -= TICK; m.cmd[0] = c;
            }
            m.step(); watch();
        }
        if (dodges) continue;
        boss->state = EState::Dying; boss->state_t = 0; m.s.wave.alive = team_alive(m.s); m.step(); watch(); const int had = leaps[0]; for (int k = 0; k < 60 * 3; k++) { m.step(); watch(); } calm += leaps[0] - had; for (int k = 0; k < 60 * 15; k++) { m.step(); watch(); } wild += leaps[0] > had;
    }
    const f32 a = 100.f * (f32)bites[0] / (f32)std::max(1, leaps[0]), b = 100.f * (f32)bites[1] / (f32)std::max(1, leaps[1]);
    std::printf("dogs: %d leaps, %.0f %% bite somebody who stands, %.0f %% somebody who steps aside; %d at once at most; %d leaps without lying low first; %d leaps in the 3 s after their handler fell, %d of 12 packs find back to it\n", leaps[0] + leaps[1], a, b, both, sudden, calm, wild);
    CHECK(leaps[0] > 60 && a > 55, "%d leaps, %.0f %% bite", leaps[0], a); CHECK(b < a * .55f, "stepping aside does not help: %.0f %% and %.0f %%", a, b); CHECK(both <= 2, "%d in the air at once", both); CHECK(!sudden, "%d leaps out of nothing", sudden); CHECK(calm <= 8 && wild >= 10, "without a handler: %d, %d", calm, wild);
}

// ---- soldiers use what stands around, come from several sides, throw smoke; looters lose their nerve ----
static void crews() {
    f32 hidden = 0, all = 0, low = 0, spread = 0; int sides = 0, lone = 0, ran = 0, kept = 0, cans = 0, rushed = 0;
    for (const E t : {E::Looter, E::Assault, E::Paratrooper}) { Scene m(5, 9); std::set<int> worn; for (int i = 0; i < 8; i++) worn.insert(m.add(t, LANE + vec3{2.f * (f32)i, 0, 0})->look % 8); CHECK(worn.size() == 8, "%s: twins among the first eight, only %d different outfits", name_of(t), (int)worn.size()); }
    for (int i = 0; i < 10; i++) {
        Scene m(700 + (u64)i, 9); m.put(0, {0, 0, 4.6f}, SOUTH); std::vector<Enemy*> crew; for (int k = 0; k < 6; k++) crew.push_back(m.by_door(E::Assault, k * 4 + i)); m.play(14); f32 wide = 0;
        for (int k = 0; k < 60 * 26; k++) { m.step(); for (Enemy* e : crew) { all += TICK; const bool in = e->state == EState::Cover || e->state == EState::Reload; hidden += in ? TICK : 0; low += in && (e->flags & EF_CROUCH) ? TICK : 0; } if (k % 30 == 0) { std::vector<f32> a; for (Enemy* e : crew) if (dist_xz(e->pos, m.you().body.pos) < 26) a.push_back(yaw_from_dir(e->pos - m.you().body.pos)); std::sort(a.begin(), a.end()); if (a.size() > 2) { f32 gap = a.front() + TAU - a.back(); for (size_t j = 1; j < a.size(); j++) gap = std::max(gap, a[j] - a[j - 1]); wide = std::max(wide, TAU - gap); } } }
        spread += wide / 10.f; sides += wide > 1.7f; CHECK(m.most_still <= 4.f && !m.through, "stuck %.1f s (%s)", m.most_still, m.meter.stuck_at.c_str());
        Scene q(720 + (u64)i, 9); q.put(0, {0, 0, 4.6f}, SOUTH); std::vector<Enemy*> two; for (int k = 0; k < 3; k++) two.push_back(q.by_door(E::Specialist, k * 4 + i)); bool out = false, in = false; for (int k = 0; k < 60 * 40; k++) { q.step(); if (q.events(Ev::SmokePop)) { cans++; out = true; } if (out) for (Enemy* e : two) in |= q.mind(*e).job == Job::Push && dist_xz(e->pos, q.you().body.pos) < 8.f; } rushed += in;
    }
    for (int i = 0; i < 30; i++) for (int alone = 0; alone < 2; alone++) {      // a looter who bleeds, with and without his friends around him
        Scene m(740 + (u64)i, 3); m.put(0, {0, 0, 4.6f}, SOUTH); Enemy* e = m.add(E::Looter, {0, 0, 13.6f}, NORTH, false); m.add(E::Marksman, {24.f, 0, -19.f}, EAST); if (!alone) for (const f32 x : {-2.f, 2.f}) m.add(E::Looter, {x, 0, 13.8f}, NORTH); m.wait([&] { return m.mind(*e).sees; }, 4); m.play(.4f); e->hp = e->hp_max * .3f; ai_on_hurt(m.s, *e, 0, 30.f); bool fled = false; for (int k = 0; k < 60 * 2; k++) { m.step(); fled |= m.mind(*e).job == Job::Flee; } if (alone) { lone++; ran += fled; } else kept += !fled;
    }
    std::printf("crews: six assaults spend %.0f %% of the time behind something (%.0f %% crouched) and stand around the player over %.0f degrees at best on average, %d of 10 crews over more than 100; specialists threw %d smoke cans in 10 fights and came through it in %d; %d of %d looters who bleed alone run away, %d of %d with friends stay\n", 100.f * hidden / all, 100.f * low / all, spread * 180.f / PI, sides, cans, rushed, ran, lone, kept, lone);
    CHECK(hidden > all * .15f, "hardly any use of cover: %.0f %%", 100.f * hidden / all); CHECK(sides >= 8, "they come from one side only in %d of 10", 10 - sides); CHECK(cans >= 8 && rushed >= 7, "%d cans, %d rushes", cans, rushed); CHECK(ran >= lone / 4 && ran < lone && kept == lone, "%d of %d ran, %d with friends stayed", ran, lone, kept);
}

// ---- the saboteur ----
static void saboteur() {
    int cut = 0, saved = 0, fought = 0; f32 longest = 0;
    for (int i = 0; i < 12; i++) {
        const int circuit = i % CIRCUITS; auto sneak = [&](Scene& m) { Enemy* e = m.by_door(E::Specialist, i * 3 + 2); e->hp = e->hp_max = 130; e->flags |= EF_SABOTEUR; e->goal = (i8)circuit; return e; };
        Scene m(800 + (u64)i, 6, arena_with_doors()); m.put(0, {0, 0, 4.6f}, SOUTH); m.strolls = true; sneak(m); const f64 t0 = m.s.time; if (m.wait([&] { return m.s.circuits[circuit].state != CircuitState::On; }, 80)) { cut++; longest = std::max(longest, (f32)(m.s.time - t0)); } CHECK(m.most_still < 4.f, "saboteur stuck for %.1f s: %s", m.most_still, m.meter.stuck_at.c_str());
        Scene q(800 + (u64)i, 6, arena_with_doors()); q.put(0, {0, 0, 4.6f}, SOUTH); Enemy* e = sneak(q); const u16 id = e->id; if (q.wait([&] { return q.s.circuits[circuit].cut > .5f; }, 80)) { sim_hurt_enemy(q.s, *e, 5000, HIT_BODY, enemy_center(*e), {1, 0, 0}, 0, WeaponId::AssemblyRequired, (u8)Hurt::Bullet); q.play(12); saved += q.s.circuits[circuit].state == CircuitState::On && q.s.circuits[circuit].cut < .05f; }
        Scene r(800 + (u64)i, 6, arena_with_doors()); r.put(0, {0, 0, 4.6f}, SOUTH); e = sneak(r); if (r.wait([&] { return r.s.circuits[circuit].cut > .1f; }, 80)) { r.put(0, r.s.nav->nearest(e->pos + normalize(flat(-e->pos)) * 5.f, .4f), 0); r.look_at(0, e->pos + vec3{0, 1.2f, 0}); e->hp = e->hp_max = 1e5f; for (int k = 0; k < 60 * 5; k++) { if (k % 30 == 0) sim_hurt_enemy(r.s, *e, 12, HIT_BODY, enemy_center(*e), {1, 0, 0}, 0, WeaponId::StockingStuffer, (u8)Hurt::Bullet); r.step(); } fought += r.rounds > 0; } (void)id;
    }
    std::printf("saboteur: nobody watches: %d of 12 circuits cut, after %.0f s at the latest; shot at the panel: %d of 12 circuits stay on; caught in the act: %d of 12 shoot back\n", cut, longest, saved, fought); CHECK(cut == 12, "%d of 12", cut); CHECK(saved == 12, "%d of 12 saved", saved); CHECK(fought >= 9, "%d of 12 fight", fought);
}

// ---- eyes and ears ----
static void senses() {
    auto notices = [](f32 range, bool lamp, bool dark, bool smoke, f32 yaw, u64 seed) {       // within 2 s, by somebody who stands there and has no lamp on
        Scene m(seed, 9); if (dark) m.dark(); const vec3 at{-20.6f, 0, 5.6f}; m.put(0, at, EAST); m.you().flashlight = lamp; const vec3 there = at + vec3{range, 0, 0}; Enemy* e = m.add(E::Specialist, there, yaw); if (smoke) m.s.smokes[0] = {at + vec3{range * .5f, 1.f, 0}, 1.f, 20.f, 3.2f, false};
        for (int k = 0; k < 120; k++) { e->pos = there; e->vel = {}; e->yaw = e->aim_yaw = yaw; m.mind(*e).glance = 0; m.cmd[0].yaw = PI; m.cmd[0].pitch = -1.f; m.step(); if (m.mind(*e).sees) return true; } return false;
    };
    auto farthest = [&](bool lamp, bool dark, bool smoke, f32 yaw) { f32 best = 0; for (f32 r = 2.f; r < 40.f; r += 2.f) if (notices(r, lamp, dark, smoke, yaw, 900)) best = r; return best; };
    const f32 lit = farthest(false, false, false, WEST), off = farthest(false, true, false, WEST), on = farthest(true, true, false, WEST), smoke = farthest(false, false, true, WEST), back = farthest(false, false, false, EAST);
    std::printf("senses: a specialist (sight %.0f m) notices a player within 2 s from %.0f m under working lamps, in the dark from %.0f m, with the flashlight on from %.0f m, through smoke from %.0f m, with his back turned from %.0f m\n", edef(E::Specialist).sight_m, lit, off, on, smoke, back);
    CHECK(lit > 24, "%.0f m in the light", lit); CHECK(off < on * .6f && off > 6, "dark %.0f m, flashlight %.0f m", off, on); CHECK(smoke < 8, "sees through smoke from %.0f m", smoke); CHECK(back < 8, "has eyes in the back of his head: %.0f m", back);
    int heard = 0, told = 0, lamps = 0; for (int i = 0; i < 10; i++) {
        Scene m(910 + (u64)i, 9); m.put(0, {19.f, 0, -6.f}, 0); Enemy* e = m.add(E::Looter, {-19.f, 0, 9.4f}, WEST); m.play(.5f); m.mind(*e).known_at = -99; sim_noise(m.s, m.you().body.pos, 60, 0); m.step(); heard += dist_xz(m.mind(*e).known, m.you().body.pos) < 9.f && m.mind(*e).who == 0;
        Scene q(930 + (u64)i, 9); q.put(0, {0, 0, 4.6f}, SOUTH); Enemy* a = q.add(E::Assault, {0, 0, 13.4f}, NORTH); Enemy* b = q.add(E::Assault, {-16.f, 0, 13.6f}, WEST); (void)a; const bool saw = q.wait([&] { return q.mind(*a).sees; }, 5); const f64 t0 = q.s.time; const bool knows = saw && q.wait([&] { return q.mind(*b).known_at >= t0 && dist_xz(q.mind(*b).known, q.you().body.pos) < 5.f; }, 6); told += knows && q.s.time - t0 > .6;
        Scene d(950 + (u64)i, 9); d.dark(); d.put(0, {0, 0, 4.6f}, SOUTH); Enemy* c = d.by_door(E::Assault, i); d.play(12); lamps += (c->flags & EF_LIGHT_ON) != 0 || outdoors(d.s, c->pos);
    }
    std::printf("   10 of 10 times: hears a shot across the store and goes there %d, tells the next one after a moment %d, has his lamp on in the dark %d\n", heard, told, lamps); CHECK(heard == 10 && told >= 9 && lamps == 10, "%d %d %d", heard, told, lamps);
}

// ---- on our side ----
static void allies() {
    for (const E t : {E::RoboDog, E::Drone}) {
        f32 lag = 0, worst = 0, first = 0; int n = 0, killed = 0, wrong = 0, blocked = 0; f32 still = 0;
        for (int i = 0; i < 8; i++) {
            Scene m(1000 + (u64)i, 9); m.put(0, {0, 0, 4.6f}, SOUTH); m.strolls = true; Enemy* a = ai_spawn_ally(m.s, t, {1.4f, 0, 5.2f}, 0, i & 1 ? WeaponId::AssemblyRequired : WeaponId::ExpressLane); if (t == E::RoboDog) pv(m.s).eh[enemy_index(m.s, *a)].gun = {a->gun, 0, 0, 30, 90}; vec3 at = a->pos; f32 st = 0;
            for (int k = 0; k < 60 * 40; k++) { m.step(); const f32 d = dist_xz(a->pos, m.you().body.pos); lag += d; n++; if (k > 180) worst = std::max(worst, d); const vec3 f = forward_of(m.you().yaw), rel = flat(a->pos - m.you().body.pos); blocked += t == E::RoboDog && dot(rel, f) > .4f && dot(rel, f) < 3.f && std::fabs(dot(rel, right_of(m.you().yaw))) < .3f; if (a->state != EState::Move || dist_xz(at, a->pos) > .5f) { at = a->pos; st = 0; } else still = std::max(still, st += TICK); }
            m.strolls = false; m.cmd[0] = {}; const vec3 me = m.you().body.pos; Enemy* e = nullptr; for (f32 r = 0; r < TAU && !e; r += .3f) { const vec3 p = m.s.nav->nearest(me + forward_of(r) * 8.f, .4f); if (sim_sight(m.s, p + vec3{0, 1.2f, 0}, a->pos + vec3{0, .7f, 0}) && sim_sight(m.s, p + vec3{0, 1.2f, 0}, me + vec3{0, 1.4f, 0})) e = m.add(E::Looter, p, 0, false); }
            CHECK(e, "no room for a looter"); if (!e) continue; const f64 t0 = m.s.time; const u16 id = e->id; const bool ok = m.wait([&] { for (const SimEvent& v : m.last) if (v.type == Ev::EnemyShot && v.a == (i16)a->id) wrong += v.b != (i16)a->gun; const Enemy* q = enemy_by_id(m.s, id); return !q || !q->alive(); }, 15); killed += ok; first += (f32)(m.s.time - t0) / 8.f;
        }
        std::printf("our %s: %.1f m behind its owner on average, %.1f at most, in front of his gun %.0f %% of the time; shot %d of 8 looters, %.1f s each\n", name_of(t), lag / (f32)n, worst, 100.f * (f32)blocked / (f32)n, killed, first); CHECK(worst < 13.f && lag / (f32)n < 6.f, "loses its owner: %.1f m", worst); CHECK(killed >= 7 && !wrong, "%d of 8, %d shots with another gun", killed, wrong); CHECK(still < 4.f, "stands for %.1f s", still); CHECK(blocked < n / 12, "stands in the way: %.0f %%", 100.f * (f32)blocked / (f32)n);
    }
    // a hostile robot dog falls over, does nothing, and gets up on our side
    Scene m(1100, 9); m.put(0, LANE, EAST); Enemy* e = m.add(E::RoboDog, LANE + vec3{6, 0, 0}, WEST, false); m.wait([&] { return m.rounds > 0; }, 12); CHECK(m.rounds > 0, "a hostile robot dog does not shoot"); sim_hurt_enemy(m.s, *e, 5000, HIT_BODY, enemy_center(*e), {1, 0, 0}, 0, WeaponId::AssemblyRequired, (u8)Hurt::Bullet); const u16 seq = e->shot_seq; m.play(3); CHECK(e->state == EState::Knocked && e->shot_seq == seq, "knocked out: state %d", (int)e->state);
    m.put(0, e->pos + vec3{-1.2f, 0, 0}, EAST, -.7f); m.press(0, BTN_USE); m.play(REBOOT_S + .4f); m.cmd[0].down = 0; CHECK(e->state == EState::Booting && e->team == TEAM_PLAYERS, "rebooted: state %d team %d", (int)e->state, e->team); m.play(2); Enemy* t = m.add(E::Looter, LANE + vec3{12, 0, 0}, WEST, false); const u16 id = t->id; CHECK(m.wait([&] { const Enemy* q = enemy_by_id(m.s, id); return !q || !q->alive(); }, 12), "it does not fight for us");
}

// ---- what a full house costs ----
static void cost() {
    static MapData store; const bool real = map_load("store", store); static const E CROWD[] = {E::Assault, E::Assault, E::Looter, E::Specialist, E::Assault, E::Looter, E::Riot, E::Handler, E::Dog, E::Assault, E::Dog, E::Drone, E::Marksman, E::Paratrooper, E::Heavy};
    for (int big = 0; big <= (int)real; big++) for (int players = 1; players <= 4; players += 3) {
        Scene m(1200, 16, big ? store : arena(), players); Sim& s = m.s; m.strict = false; for (int i = 0; i < 30; i++) m.by_door(CROWD[i % 15], i * 7 + 3); std::vector<f32> ms; f64 sum = 0; if (big) m.round = {{0, 0, 20}, {20, 0, 6}, {12, 0, -18}, {-16, 0, -14}, {-24, 0, 12}};
        for (int k = 0; k < 60 * 50; k++) {                 // everything else runs as usual, the clock counts ai_tick alone
            for (Player& p : s.players) if (p.active) { p.health = PLAYER_HP; p.spawn_protect = 0; }
            const Player& p = m.you(); PlayerCmd c; vec3 dir{}; if (m.legs.walk(s, p, m.round[m.leg], .8f, TICK, dir)) m.leg = (m.leg + 1) % m.round.size(); if (length2(dir) > .01f) { c.yaw = yaw_from_dir(dir); c.move_y = 1; } player_tick(s, 0, c, TICK);
            s.tick++; s.time += TICK; const f64 t0 = cpu_ms(); ai_tick(s, TICK); const f64 t1 = cpu_ms(); doors_tick(s, TICK); s.events.clear(); s.claims.clear(); sim_outbox(s).clear(); if (k > 60) { ms.push_back((f32)(t1 - t0)); sum += t1 - t0; }
        }
        std::sort(ms.begin(), ms.end()); const f32 mean = (f32)(sum / (f64)ms.size()), high = ms[ms.size() * 99 / 100]; std::printf("cost: 30 enemies on the %s, %d player%s: ai_tick %.3f ms on average, 99 of 100 ticks under %.2f, worst %.2f\n", big ? "store" : "arena", players, players > 1 ? "s" : "", mean, high, ms.back()); CHECK(mean < 1.2f, "%.2f ms per tick", mean); CHECK(high < 4.f, "one tick in a hundred takes %.1f ms", high);
    }
}

struct Scene_ { const char* name; void (*play)(); }; static const Scene_ SCENES[] = {{"ways", ways}, {"fair", fair}, {"limits", limits}, {"crews", crews}, {"dogs", dogs}, {"marksman", marksman}, {"riot", riot}, {"wall", wall}, {"pressed", pressed}, {"heavies", heavies}, {"saboteur", saboteur}, {"senses", senses}, {"allies", allies}, {"cost", cost}};
int main(int argc, char** argv) {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); std::vector<Scene_> run; for (const Scene_& q : SCENES) if (argc < 2 || std::string(argv[1]) == q.name) run.push_back(q);
    struct R { int fails = 0, checks = 0; }; side_by_side<R>((int)run.size(), 4, [&](int i) { const f64 t0 = cpu_ms(); run[(size_t)i].play(); std::printf("   (%s: %.0f s)\n", run[(size_t)i].name, (cpu_ms() - t0) / 1000.); return R{}; }); return finish("test_game_ai");
}
