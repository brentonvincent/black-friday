// Black Friday - the flow of a shift: break, wave, bonus, break. What comes and when is read from wave_def() and is the same in every game;
// only the entrances, the breaker panels a wave goes for, and where people stand are left to chance.
#include "game/rules.h"
#include "game/falls.h"
#include "game/map_rules.h"
namespace bf {
namespace {
constexpr f32 BROWNOUT_FIRST = 20, BROWNOUT_GAP = 42, SABOTEUR_FIRST = 15, SABOTEUR_GAP = 35;   // seconds into the wave
// A helicopter is heard and seen 7 s before its ropes fall, 3.6 s when it only flies on to the next skylight; .7 s later the first boots are on them. It is called 3.4 s before its time in the wave table.
constexpr f32 HELI_LEAD = 7.f, HELI_AGAIN = 3.6f, HELI_EARLY = 3.4f, BOOTS = .7f;

// Would a player see a body that stands here? A quick look at three points sorts the places; with `shoulders` (half the width) a thorough one from head to foot decides about a single place.
bool in_view(const Sim& s, vec3 feet, f32 height, f32 shoulders = 0) {
    for (const Player& p : s.players) if (p.alive()) {
        const vec3 eye = p.eye_pos(); auto seen = [&](f32 side, f32 h) { const vec3 to = normalize(flat(feet - eye)); return !s.world.blocked(eye, feet + vec3{-to.z * side, h, to.x * side}, COL_BLOCKS_SIGHT); };
        for (const f32 h : {std::min(.3f, height * .15f), height * .55f, height * .95f}) if (seen(0, h)) return true;
        if (shoulders > 0) for (const f32 h : {.2f, .28f, .35f, .45f, .65f, .75f, .85f}) if (seen(0, height * h)) return true;
        if (shoulders > 0) for (const f32 h : {.3f, .7f}) if (seen(shoulders, height * h) || seen(-shoulders, height * h)) return true;
    }
    return false;
}

static f32 stands_on(const Sim& s, vec3 p) { return s.map->card.tall() ? p.y : 0.f; }
// A room of the store: inside a department, with a ceiling above. The garden yard is open to the sky, and what is lower than 2.9 m is the inside of a trailer or van that stands at the dock.
bool in_a_room(const Sim& s, vec3 p) {
    const bool room = std::any_of(s.map->zones.begin(), s.map->zones.end(), [&](const ZoneBox& z) { const f32 x = p.x - z.center.x, k = p.z - z.center.z, c = std::cos(z.yaw), n = std::sin(z.yaw); return z.zone != Zone::Outside && std::fabs(x * c - k * n) < z.hx && std::fabs(x * n + k * c) < z.hz; });
    if (!room) return false;
    const RayHit up = s.world.ray(p + vec3{0, .3f, 0}, {0, 1, 0}, 16.f, 0); return up.hit && up.pos.y - stands_on(s, p) > 2.9f;
}

void queue_wave(Sim& s) {
    SimPriv& v = pv(s); v.def = wave_def(s.wave.number, std::max(1, player_count(s))); v.queue.clear(); v.ropes.clear(); v.brownouts.clear(); v.saboteurs.clear();
    for (size_t g = 0; g < v.def.spawns.size(); g++) for (int i = 0; i < v.def.spawns[g].count; i++) v.queue.push_back({v.def.spawns[g].start_s + v.def.spawns[g].gap_s * i - (v.def.spawns[g].type == EnemyType::Paratrooper ? HELI_EARLY : 0.f), v.def.spawns[g].type, (u8)g, v.def.spawns[g].hp, carries(v.def.spawns[g], i)});
    std::stable_sort(v.queue.begin(), v.queue.end(), [](const SpawnEntry& a, const SpawnEntry& b) { return a.t < b.t; });
    for (int i = 0; i < v.def.brownouts; i++) v.brownouts.push_back({BROWNOUT_FIRST + BROWNOUT_GAP * i});
    for (int i = 0; i < v.def.saboteurs; i++) v.saboteurs.push_back({SABOTEUR_FIRST + SABOTEUR_GAP * i});
    v.blackout_at = v.def.blackout ? BLACKOUT_AT_S : -1; v.ahead = 0; v.clear_t = 0; v.end_t = 0; v.spawn_wait = 0; v.dry = 0; doors_wave(s); v.few_told = false; v.next = 0; std::fill(std::begin(v.came), std::end(v.came), 0);
    s.wave.total = s.wave.to_spawn = (int)v.queue.size() + v.def.saboteurs; s.wave.killed = 0;
}
void start_wave(Sim& s) {
    s.wave.phase = Phase::Fight; s.wave.elapsed = 0; s.wave.timer = 0; s.wave.votes_stay = s.wave.votes_leave = 0; s.wave.flash_sale = false; s.wave.blackout = false; s.wave.blackout_t = 0; pv(s).hold_t = 0;
    for (Player& p : s.players) p.ready = false;
    vehicles_age(s); queue_wave(s); s.emit({Ev::WaveStart, (i16)s.wave.number, -1, (u32)s.wave.total}); announce(s, Line::WaveStart);
}
void everyone_up(Sim& s) {                                                                   // the break heals the team: the fallen come back, the wounded get to their feet
    for (int i = 0; i < SIM_PLAYERS; i++) {
        Player& p = s.players[i]; if (!p.active) continue;
        if (p.stance == Stance::Dead) {
            p.health = PLAYER_HP; p.bleed = 0; p.plate_hp = 0; p.plates = 0; p.shield = 0; p.revive_t = 0; player_sync_life(p); vec3 at; f32 yaw; player_spawn_point(s, i, at, yaw); place_player(s, i, at, yaw);
            for (WeaponSlot& w : p.weapons) if (w.id != WeaponId::None && w.mag + w.reserve < weapon_mag_size(w)) { w.reserve = (u16)weapon_mag_size(w); loadout_changed(p); }        // nobody returns empty-handed
        } else if (p.bleed > 0) player_get_up(s, i, -1);
    }
}
void tell_map(Sim& s, Enemy& e) { if (const MapRules* r = map_rules(s.map->name); r && r->spawned) r->spawned(s, e); }
// Someone arrives outside: in the lot, the alley, the yards. From there they walk in through a real door. `hp` = share of the usual health.
Enemy* enter(Sim& s, EnemyType t, u8 flags = 0, f32 hp = 1.f) {
    SimPriv& v = pv(s); vec3 at; f32 yaw; int point = -1; if (!pick_spawn(s, t, at, yaw, &point)) return nullptr;
    Enemy* e = ai_spawn(s, t, at, yaw, s.wave.number); if (!e) return nullptr; if (t == EnemyType::Juggernaut) hp *= 1.f + .35f * (f32)(std::max(1, player_count(s)) - 1);      // the more shoot at him, the more he takes
    e->gun = enemy_gun(t, s.wave.number, v.came[(int)t]++); e->flags |= flags; if (rushes(*e)) make_maniac(s, *e); e->hp *= hp; e->hp_max *= hp; e->armor *= hp; e->door = (i8)choose_door(s, v.spawns[(size_t)point], t); v.eh[enemy_index(s, *e)] = EnemyHost{}; v.eh[enemy_index(s, *e)].last_pos = e->pos; v.eh[enemy_index(s, *e)].spawn = point; v.spawns_made++; v.closest_spawn = std::min(v.closest_spawn, from_players(s, at)); s.wave.to_spawn--;
    if (t == EnemyType::Drone && !v.air_ways.empty()) air_start(s, *e);
    if (t == EnemyType::Juggernaut) announce(s, Line::Juggernaut);
    tell_map(s, *e); return e;
}

// ---- through the roof ----
bool ropes_free(const Sim& s, int skylight) { bool any = false; for (const SpawnPoint& q : pv(s).spawns) if (q.kind == 3 && q.skylight == skylight) { any = true; if (from_players(s, q.pos) < SPAWN_MIN_DIST) return false; } return any; }
bool choose_skylight(Sim& s, RopeTeam& t) {
    SimPriv& v = pv(s); int found[16], n = 0; for (int k = 0; k < 16; k++) if (ropes_free(s, k)) found[n++] = k;
    if (!n) return false;
    f32 weight[16], sum = 0; for (int i = 0; i < n; i++) { f32 used = -99; for (const SpawnPoint& q : v.spawns) if (q.kind == 3 && q.skylight == found[i]) used = std::max(used, q.used); weight[i] = .15f + sat((v.clock - used) / 40.f); sum += weight[i]; }
    f32 r = s.rng.f01() * sum; int k = 0; while (k < n - 1 && (r -= weight[k]) > 0) k++;
    t.ropes.clear(); for (int i = 0; i < (int)v.spawns.size(); i++) if (v.spawns[i].kind == 3 && v.spawns[i].skylight == found[k]) { t.ropes.push_back(i); v.spawns[i].used = v.clock; }
    t.turn = 0; t.t = 0; t.glass = t.ropes_down = false; return true;
}
vec3 skylight_center(const Sim& s, const RopeTeam& t) { vec3 c{}; for (int i : t.ropes) c += pv(s).spawns[i].pos + vec3{0, pv(s).spawns[i].height, 0}; return c / (f32)std::max<size_t>(1, t.ropes.size()); }
void rope_tick(Sim& s, RopeTeam& t, bool room, f32 dt) {
    SimPriv& v = pv(s);
    if (t.ropes.empty()) {                                                                  // waiting for a skylight nobody stands under; if there is none, they use the doors like everyone else
        t.t += dt; if (choose_skylight(s, t)) { t.lead = t.moves ? HELI_AGAIN : HELI_LEAD; s.emit({Ev::Heli, -1, -1, 0, skylight_center(s, t) + vec3{0, 6, 0}, {}, t.lead}); if (!t.moves) announce(s, Line::Helicopter); }
        else if (t.t > 5.f && room && (t.next -= dt) <= 0) { if (enter(s, EnemyType::Paratrooper, carries(v.def.spawns[(size_t)t.group], t.out) ? (u8)EF_BOMB : (u8)0)) { t.next = t.gap; t.left--; t.out++; } else t.next = .3f; }
        return;
    }
    t.t += dt; const SpawnPoint& first = v.spawns[t.ropes[0]];
    if (!t.glass && t.t >= t.lead - .4f) {
        if (t.moves < 2 && std::none_of(t.ropes.begin(), t.ropes.end(), [&](int i) { return from_players(s, v.spawns[i].pos) >= SPAWN_MIN_DIST; })) { t.moves++; t.ropes.clear(); t.t = 0; return; }       // by now somebody stands under every rope: on to another skylight, this one stays whole
        t.glass = true; break_skylight(s, first.skylight);
    }
    if (!t.ropes_down && t.t >= t.lead) {
        t.ropes_down = true; int marker = 0; while (v.spawns[marker].kind != 3) marker++;     // ropes keep the order of their markers in the map
        for (int i : t.ropes) s.emit({Ev::RopeDrop, (i16)(i - marker), (i16)v.spawns[i].skylight, 0, v.spawns[i].pos + vec3{0, v.spawns[i].height, 0}, {}, v.spawns[i].height});
    }
    if (t.t < t.lead + BOOTS || (t.next -= dt) > 0 || !room) return;
    for (size_t k = 0; k < t.ropes.size(); k++) {
        SpawnPoint& q = v.spawns[t.ropes[t.turn++ % t.ropes.size()]]; if (from_players(s, q.pos) < SPAWN_MIN_DIST) continue;
        bool busy = false; for (const Enemy& e : s.enemies) busy |= e.active() && e.rope_y > q.height - 2.6f && dist_xz(e.pos, q.pos) < .6f; if (busy) continue;
        Enemy* e = ai_spawn(s, EnemyType::Paratrooper, q.pos + vec3{0, q.height, 0}, q.yaw + s.rng.range(-PI, PI), s.wave.number, true); if (!e) return;
        if (carries(v.def.spawns[(size_t)t.group], t.out++)) e->flags |= EF_BOMB;
        v.eh[enemy_index(s, *e)] = EnemyHost{}; v.eh[enemy_index(s, *e)].last_pos = e->pos; v.spawns_made++; v.closest_spawn = std::min(v.closest_spawn, from_players(s, q.pos)); s.wave.to_spawn--; t.left--; t.next = t.gap; q.used = v.clock; tell_map(s, *e); return;
    }
    if (from_players(s, first.pos) < SPAWN_MIN_DIST && t.moves < 2) { t.moves++; t.ropes.clear(); t.t = 0; } else if (t.moves >= 2 && t.t > t.lead + BOOTS + 12.f) { t.ropes.clear(); t.t = 0; } else t.next = .25f;      // somebody ran underneath: the helicopter tries another skylight
}

// Whole floors over each other: he goes for a switch on a floor where nobody of us is, if there is one that still works. So somebody has to go there.
int other_deck(const Sim& s, int* live, int n) {
    int k = 0; for (int i = 0; i < n; i++) { bool ours = false; const vec3 at = panel_pos(s, live[i]); for (const Player& p : s.players) ours |= p.alive() && std::fabs(p.body.pos.y - (at.y - 1.2f)) < 3.f; if (!ours) std::swap(live[k++], live[i]); }
    return k ? k : n;
}
void saboteur_enters(Sim& s) {
    int target = -1; { int live[CIRCUITS], n = 0; for (int c = 0; c < CIRCUITS; c++) { bool taken = s.circuits[c].state != CircuitState::On; for (const Enemy& e : s.enemies) taken |= e.hostile() && (e.flags & EF_SABOTEUR) && e.goal == c; if (!taken) live[n++] = c; } if (s.map->card.tall()) n = other_deck(s, live, n); if (n) target = live[s.rng.irange(0, n - 1)]; }
    Enemy* e = enter(s, EnemyType::Specialist, target >= 0 ? EF_SABOTEUR : 0); if (!e) return;
    pv(s).saboteurs_in++; e->goal = (i8)target; if (target < 0) return;                      // everything is dark already: it fights like the others
    s.emit({Ev::SaboteurSpotted, (i16)e->id, (i16)target, 0, e->pos}); announce(s, (Line)((int)Line::Saboteur0 + target));
}

// An enemy that got stuck, fell out of the world or hides forever would hold up the whole wave. Out of sight it simply comes in again somewhere else. On a map where one can fall to his death
// whoever fell is dead (game/falls.h sees to that and knows who pushed him).
void rescue_stragglers(Sim& s, f32 dt) {
    SimPriv& v = pv(s); if ((v.straggle_t -= dt) > 0) return; v.straggle_t = .5f; const f32 floor_y = s.map->bounds.valid() ? s.map->bounds.lo.y - 6.f : -20.f; const bool falls = falls_on(s);
    for (int i = 0; i < MAX_ENEMIES; i++) {
        Enemy& e = s.enemies[i]; EnemyHost& h = v.eh[i]; if (!e.hostile() || e.state == EState::Rappel || is_vehicle(e.type)) continue;
        const bool lost = !finite(e.pos) || (e.pos.y < floor_y && !falls); if (dist_xz(e.pos, h.last_pos) > 1.8f || e.state == EState::Fire) { h.last_pos = e.pos; h.still_t = 0; } else h.still_t += .5f;
        const f32 patience = e.type == EnemyType::Marksman ? 60.f : (e.flags & EF_SABOTEUR) ? 30.f : s.wave.to_spawn + s.wave.alive <= 5 ? 12.f : 25.f;
        if (!lost && (h.still_t < patience || from_players(s, e.pos) < 9.f || in_view(s, e.pos, edef(e.type).height, edef(e.type).radius))) continue;
        vec3 at; f32 yaw; int point = -1; if (!pick_spawn(s, e.type, at, yaw, &point)) continue;
        const EnemyType t = e.type; const f32 hp = e.hp, most = e.hp_max, armor = e.armor; const u8 flags = e.flags; const i8 goal = e.goal; const WeaponId gun = e.gun; const EnemyHost keep = h; e = Enemy{}; Enemy* n = ai_spawn(s, t, at, yaw, s.wave.number); if (!n) continue;
        n->hp = hp; n->hp_max = most; n->armor = armor; n->gun = gun; n->door = (i8)choose_door(s, v.spawns[(size_t)point], t); n->flags |= flags & (EF_SABOTEUR | EF_SEEN | EF_BOMB); n->goal = goal; EnemyHost& m = v.eh[enemy_index(s, *n)]; m = keep; m.last_pos = at; m.still_t = 0; m.fall_v = 0; v.rescued++;
    }
}

// A tank shoots the lights out one by one, but never the last ones. The failure that belongs to its wave must not do that either: a dark store is a wave of its own.
static bool last_light(const Sim& s) { int live = 0; for (const Circuit& c : s.circuits) live += c.state != CircuitState::Off; return live < 2 && std::any_of(std::begin(s.enemies), std::end(s.enemies), [](const Enemy& e) { return e.type == EnemyType::Tank && e.hostile(); }); }
void fight_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s); WaveState& w = s.wave; w.elapsed += dt; const f32 now = w.elapsed;
    // ---- what the wave does to the lights
    if (v.blackout_at >= 0 && now >= v.blackout_at) { v.blackout_at = -1; power_blackout(s, v.def.no_power_s); }
    for (TimedEvent& e : v.brownouts) if (!e.done && now + v.ahead >= e.t) { e.done = true; if (const int c = last_light(s) ? -1 : power_random_live(s); c >= 0) power_fail(s, c); }
    // ---- who comes in
    const int cap = wave_alive_cap(v.def, player_count(s)); int alive = team_alive(s) - vehicles_left(s);
    const bool held = v.def.no_power_s > 0 && now < BLACKOUT_AT_S + v.def.no_power_s;            // the breakers are dead: the wave lasts at least until they work again, so nobody comes early
    if (alive == 0 && now > 4.f && !held) {                                                 // the floor is empty: no need to stand around, whoever is next comes 2 s from now, a helicopter sets out at once
        f32 next = 1e9f; if (v.next < v.queue.size()) next = v.queue[v.next].t - (v.queue[v.next].type == EnemyType::Paratrooper ? 0.f : 2.f); for (const TimedEvent& e : v.saboteurs) if (!e.done) next = std::min(next, e.t - 2.f);
        const bool on_ropes = std::any_of(v.ropes.begin(), v.ropes.end(), [](const RopeTeam& t) { return t.left > 0; }); if (!on_ropes && next < 1e8f) v.ahead = std::max(v.ahead, next - now);
    }
    v.spawn_wait -= dt; auto no_room = [&] { v.spawn_wait = .2f; v.dry += .2f; };                 // every free spot is in view or too close: look again in a moment
    for (TimedEvent& e : v.saboteurs) if (!e.done && now + v.ahead >= e.t && alive < cap && v.spawn_wait <= 0) { const int before = v.saboteurs_in; saboteur_enters(s); if (v.saboteurs_in > before) { e.done = true; alive++; v.dry = 0; } else no_room(); }
    while (v.next < v.queue.size() && v.queue[v.next].t <= now + v.ahead) {
        const SpawnEntry q = v.queue[v.next];
        if (q.type == EnemyType::Paratrooper) {                                             // a whole group arrives with one helicopter
            RopeTeam* t = nullptr; for (RopeTeam& r : v.ropes) if (r.group == q.group) t = &r;
            if (!t) { v.ropes.push_back({}); t = &v.ropes.back(); t->group = q.group; t->active = true; t->gap = std::max(.35f, v.def.spawns[q.group].gap_s * .8f); }
            t->left++; v.next++; continue;
        }
        if (is_vehicle(q.type)) { Enemy* m = vehicle_enter(s, q.type, q.hp); if (!m) { v.queue[v.next].type = EnemyType::Heavy; v.queue[v.next].hp = 1; continue; } tell_map(s, *m); s.wave.to_spawn--; v.next++; continue; }       // no room in the sky (a map with a low roof everywhere): a Heavy comes instead
        if (alive >= cap || v.spawn_wait > 0) break;
        if (!enter(s, q.type, q.bomb ? (u8)EF_BOMB : (u8)0, q.hp)) { no_room(); break; }
        v.next++; alive++; v.dry = 0;
    }
    for (RopeTeam& t : v.ropes) if (t.left > 0) { const int before = t.left; rope_tick(s, t, alive < cap, dt); alive += before - t.left; }
    rescue_stragglers(s, dt);
    // ---- is it over?
    w.alive = team_alive(s); const int left = w.alive + w.to_spawn; if (left <= 3 && left > 0 && !v.few_told && w.total > 6 && !w.to_spawn && !vehicles_left(s)) { v.few_told = true; announce(s, Line::FewLeft); }
    if (left > 0) { v.clear_t = 0; return; }
    if ((v.clear_t += dt) < 1.f) return;
    const bool shift_won = w.number % WAVES_PER_SHIFT == 0; const int bonus = v.def.clear_bonus; for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) sim_money(s, i, bonus, (int)(shift_won ? Pay::ShiftBonus : Pay::WaveBonus));
    s.emit({Ev::WaveClear, (i16)w.number, (i16)shift_won, (u32)bonus}); const bool cut = sim_power_cut(s); w.blackout = false; w.blackout_t = 0; if (cut) for (int c = 0; c < CIRCUITS; c++) power_on(s, c, -1);      // the break belongs to the players: every panel works again
    if (!shift_won) { announce(s, Line::WaveClear); const bool dark = v.def.blackout && std::any_of(std::begin(s.circuits), std::end(s.circuits), [](const Circuit& c) { return c.state != CircuitState::On; }); waves_begin_prep(s, w.number + 1, (w.number < EARLY_WAVES ? PREP_EARLY_S : PREP_S) + (dark ? PREP_DARK_S : 0.f)); return; }
    announce(s, Line::Victory); w.phase = Phase::Victory; w.elapsed = 0; w.timer = VICTORY_S; w.votes_stay = w.votes_leave = 0; w.flash_sale = w.flash_sale_next; w.flash_sale_next = false; for (i8& q : v.vote) q = 0;
    everyone_up(s); objects_prep(s);
}
} // namespace

bool sim_lost(const Sim& s) { bool any = false; for (const Player& p : s.players) if (p.active) { any = true; if (p.alive()) return false; } return any; }

// ---- holes in roofs and floors: marker `opening`, the middle in the height of the roof or the floor, a, b = half its width and depth, c = 1: a pane closes it ----
static void openings_init(Sim& s) {
    SimPriv& v = pv(s); v.openings.clear(); u64 taken = 0; for (const SpawnPoint& q : v.spawns) if (q.kind == 3) taken |= 1ull << (q.skylight & 63);
    for (const Marker* m : s.map->find("opening")) {
        Opening o; o.at = m->pos; o.hx = std::max(.3f, m->a); o.hz = std::max(.3f, m->b); o.yaw = m->yaw; o.glass = m->c > .5f; const vec3 r = right_of(o.yaw), f = forward_of(o.yaw);
        for (const SpawnPoint& q : v.spawns) if (q.kind == 3) if (const vec3 d = q.pos - o.at; std::fabs(dot(d, r)) < o.hx + 1.5f && std::fabs(dot(d, f)) < o.hz + 1.5f && q.pos.y < o.at.y + .5f && q.pos.y + q.height > o.at.y - 1.f) o.number = q.skylight;
        o.sky = !s.world.blocked(o.at + vec3{0, 1.2f, 0}, o.at + vec3{0, 60.f, 0}, COL_BLOCKS_BULLETS);
        if (o.glass && o.number < 0) { int k = 16; while (k < 63 && (taken >> k & 1)) k++; o.number = k; taken |= 1ull << k; }      // a pane without ropes has a number as well: 16 and up
        v.openings.push_back(o);
    }
}
const Opening* opening_near(const Sim& s, vec3 p, f32 reach, bool sky) {
    const Opening* best = nullptr; f32 d = reach; for (const Opening& o : pv(s).openings) if ((!sky || o.sky) && o.at.y > p.y + 1.f) { const vec3 r = p - o.at; const f32 x = std::max(0.f, std::fabs(dot(r, right_of(o.yaw))) - o.hx), z = std::max(0.f, std::fabs(dot(r, forward_of(o.yaw))) - o.hz); if (const f32 k = std::sqrt(x * x + z * z); k <= d) { d = k; best = &o; } }
    return best;
}
bool from_above(const Sim& s, vec3 p) { return s.map->card.number == 0 || !s.world.blocked(p + vec3{0, .5f, 0}, p + vec3{0, 60.f, 0}, COL_BLOCKS_BULLETS) || opening_near(s, p, 12.f, true); }
int skylight_near(const Sim& s, vec3 p) {
    if (!pv(s).openings.empty()) { const Opening* o = opening_near(s, p - vec3{0, 2.f, 0}, 1.5f, false); return o && o->glass && std::fabs(o->at.y - p.y) < 1.5f ? o->number : -1; }
    int best = -1; f32 d = 9.f; for (const SpawnPoint& q : pv(s).spawns) if (q.kind == 3) if (const f32 k = dist_xz(q.pos, p); k < d) { d = k; best = q.skylight; } return best; }
void break_skylight(Sim& s, int n) {                                                         // the glass is gone for the rest of the match, and the rain comes in
    if (n < 0 || n > 255 || std::find(s.skylights_broken.begin(), s.skylights_broken.end(), (u8)n) != s.skylights_broken.end()) return;
    vec3 c{}; int k = 0; f32 foot = 0; for (const SpawnPoint& q : pv(s).spawns) if (q.kind == 3 && q.skylight == n) { c += q.pos + vec3{0, q.height, 0}; k++; }
    if (!pv(s).openings.empty()) { k = 0; for (const Opening& o : pv(s).openings) if (o.glass && o.number == n) { c = o.at; k = 1; foot = s.nav ? s.nav->floor_y(c - vec3{0, 1.f, 0}) : 0.f; } }      // the map says which holes have a pane: the ropes in the others fall through nothing
    if (!k) return;
    c = c / (f32)k; s.skylights_broken.push_back((u8)n); s.emit({Ev::SkylightBreak, (i16)n, -1, 0, c}); sim_noise(s, {c.x, foot, c.z}, 5.f, -1);
}
f32 spawn_gap(vec3 a, vec3 b) { const f32 up = std::fabs(a.y - b.y); return dist_xz(a, b) + (up < 5.f ? 0.f : up * 3.f); }
f32 from_players(const Sim& s, vec3 p) { if (!s.map->card.tall()) return nearest_player(s, p); f32 best = 1e9f; for (const Player& q : s.players) if (q.alive()) best = std::min(best, spawn_gap(q.body.pos, p)); return best; }
void waves_init(Sim& s) {
    SimPriv& v = pv(s); v.spawns.clear(); vec3 home; f32 yaw; player_spawn_point(s, 0, home, yaw); home = s.nav->nearest(home, .4f); std::vector<vec3> way; std::vector<std::string> groups; static const char* KIND[4] = {"enemy_spawn", "dog_spawn", "drone_spawn", "rope_spawn"};
    bool sides = false; for (const Marker* m : s.map->find("enemy_spawn")) sides |= m->b > .5f;
    const vec3 middle = s.map->bounds.valid() ? s.map->bounds.center() : vec3{}, half = s.map->bounds.valid() ? s.map->bounds.half() : vec3{1, 1, 1};
    int rooms = 0; auto collect = [&](bool anywhere) { for (int k = 0; k < 4; k++) for (const Marker* m : s.map->find(KIND[k])) {
        SpawnPoint q; q.pos = m->pos; q.yaw = m->yaw; q.kind = (u8)k; if (k != 3) q.first_wave = (int)m->a; else { q.height = m->a > 1.f ? m->a : 6.f; q.skylight = std::clamp((int)m->b, 0, 15); }
        const vec3 r{(m->pos.x - middle.x) / half.x, 0, (m->pos.z - middle.z) / half.z}; q.side = sides && k < 2 ? (u8)std::clamp((int)std::lround(m->b), 0, 3) : std::fabs(r.z) >= std::fabs(r.x) ? (r.z > 0 ? 0 : 2) : r.x > 0 ? 1 : 3;       // a map that does not say which side it is: worked out from the position
        q.straight = k < 2 && m->c > .5f; if (k < 3 && !anywhere && !q.straight && in_a_room(s, m->pos)) { rooms++; continue; }              // nobody appears inside the store, except on a rope, and where the map says that it is well hidden
        size_t g = 0; while (g < groups.size() && groups[g] != m->name) g++;
        if (g == groups.size()) groups.push_back(m->name);
        q.group = (u8)std::min<size_t>(g, 63); q.entry = (u8)s.map->zone_at(m->pos);
        if (k < 2) {                                                                        // must be able to walk to the players from here
            q.pos = s.nav->nearest(m->pos, .4f); if (!s.nav->path(q.pos, home, .34f, way)) { LOGW("map %s: %s at %.1f %.1f is cut off from the players", s.map->name.c_str(), KIND[k], m->pos.x, m->pos.z); continue; }
            vec3 at = q.pos; for (size_t i = 0; i < way.size() && q.entry == (u8)Zone::Outside; at = way[i++]) for (f32 f = 0; f <= 1.f && q.entry == (u8)Zone::Outside; f += .5f / std::max(.5f, dist(at, way[i]))) q.entry = (u8)s.map->zone_at(lerp(at, way[i], f));      // the first part of the store on the way in
            q.big = k == 0 && s.nav->walkable(q.pos, .53f) && s.nav->path(q.pos, home, .53f, way) && !way.empty() && dist_xz(way.back(), home) < 3.f;
        }
        v.spawns.push_back(q);
    } };
    auto nobody = [&] { return std::none_of(v.spawns.begin(), v.spawns.end(), [](const SpawnPoint& q) { return q.kind == 0 && q.first_wave <= 1; }); };
    collect(false); if (rooms) LOGI("map %s: %d entrances lie inside the store and are not used", s.map->name.c_str(), rooms);
    if (nobody() && rooms) { v.spawns.clear(); groups.clear(); collect(true); }
    if (nobody()) {       // a map without entrances: use corners far from the start
        LOGW("map %s has no enemy_spawn for wave 1", s.map->name.c_str()); const aabb b = s.map->bounds; for (int i = 0; i < 8 && b.valid(); i++) { SpawnPoint q; const vec3 h = b.half(); q.pos = s.nav->nearest(b.center() + vec3{std::sin(i * PI / 4) * h.x * .85f, -h.y, std::cos(i * PI / 4) * h.z * .85f}, .4f); q.side = (u8)(i / 2); v.spawns.push_back(q); }
    }
    openings_init(s); outside_init(s);
}
// Where does the next one arrive? First the side: a fixed share comes to the front (WaveDef::front, mostly half), the rest is shared by the sides that are open in this wave, and a side that was busy lately rests. Then a group of that side, then a free spot.
// At least 20 m from everybody and out of everybody's sight, without exception: if no spot is good, nobody comes for the moment. All spots are outside the store.
// When people stand where they can see every spot of the sides that are open so far, the others open early after five seconds, so that a wave cannot be held up.
bool pick_spawn(Sim& s, EnemyType t, vec3& pos, f32& yaw, int* point) {
    SimPriv& v = pv(s); const u8 kind = t == EnemyType::Dog ? 1 : t == EnemyType::Drone ? 2 : 0; const f32 height = edef(t).height, radius = std::min(edef(t).radius, .53f); const bool big = edef(t).radius > .41f;
    auto dark = [&](const SpawnPoint& q) { return s.zones[q.entry].target < .3f; }; auto good = [&](vec3 p, bool sure = false) { return from_players(s, p) >= SPAWN_MIN_DIST + .3f && !in_view(s, p, height, sure ? edef(t).radius : 0.f); };
    static thread_local std::vector<int> ok; ok.clear(); const int wave = v.dry > 5.f ? 9999 : std::max(1, s.wave.number); const bool any_big = big && std::any_of(v.spawns.begin(), v.spawns.end(), [&](const SpawnPoint& q) { return q.kind == 0 && q.big && q.first_wave <= wave; });
    for (int pass = 0; pass < 2 && ok.empty(); pass++) for (int i = 0; i < (int)v.spawns.size(); i++) if (const SpawnPoint& q = v.spawns[i]; q.kind == (pass ? 0 : kind) && q.first_wave <= wave && (!any_big || q.big) && good(q.pos)) ok.push_back(i);        // no place for dogs or drones left? then the normal ones
    if (ok.empty()) return false;
    auto roll = [&](const f32* w, int n) { f32 sum = 0; for (int i = 0; i < n; i++) sum += w[i]; f32 r = s.rng.f01() * sum; int last = -1; for (int i = 0; i < n; i++) if (w[i] > 0) { last = i; if ((r -= w[i]) <= 0) break; } return last; };
    f32 share[4] = {}, side[4] = {}, heat = 0; bool dim[4] = {}; int others = 0; for (int i : ok) { const SpawnPoint& q = v.spawns[i]; if (q.side && side[q.side] == 0) others++; side[q.side] = 1; dim[q.side] |= dark(q); }
    for (int k = 0; k < 4; k++) { heat += v.side_heat[k]; if (side[k] > 0) share[k] = !others ? 1.f : k ? (side[0] > 0 ? 1.f - v.def.front : 1.f) / (f32)others : v.def.front; }
    for (int k = 0; k < 4; k++) side[k] = share[k] <= 0 ? 0.f : share[k] * (heat > .3f ? clampf(1.f + 1.6f * (share[k] - v.side_heat[k] / heat) / share[k], .2f, 2.6f) : 1.f) * (dim[k] ? 1.5f : 1.f);
    const int on = roll(side, 4);
    f32 group[64] = {}; bool has[64] = {}; for (int i : ok) { const SpawnPoint& q = v.spawns[i]; if (q.side != on) continue; const f32 d = from_players(s, q.pos), w = (dark(q) ? 2.4f : 1.f) * (.15f + .85f * sat((v.clock - q.used) / 9.f)) * lerpf(.35f, 1.f, std::exp(-std::max(0.f, d - 34.f) * std::max(0.f, d - 34.f) / 1600.f)); group[q.group] = has[q.group] ? std::min(group[q.group], w) : w; has[q.group] = true; }        // the way should not be too long, and a group that was just used waits its turn
    const int from = roll(group, 64); int spot[32], n = 0; for (int i : ok) if (v.spawns[i].side == on && v.spawns[i].group == from && n < 32) spot[n++] = i;
    for (int k = n - 1; k > 0; k--) std::swap(spot[k], spot[s.rng.irange(0, k)]);
    auto free_at = [&](vec3 p) { for (const Enemy& e : s.enemies) if (e.alive() && dist_xz(e.pos, p) < edef(e.type).radius + edef(t).radius + .1f && (!s.map->card.tall() || std::fabs(e.pos.y - p.y) < 2.5f)) return false; return true; };
    for (int k = 0; k < n; k++) {
        SpawnPoint& q = v.spawns[spot[k]]; bool found = false;
        for (int i = 0; i < 5 && q.kind < 2 && !found; i++) { const vec3 p = q.pos + vec3{s.rng.range(-.9f, .9f), 0, s.rng.range(-.9f, .9f)}; if (free_at(p) && s.nav->walkable(p, radius) && !s.world.blocked(q.pos + vec3{0, .5f, 0}, p + vec3{0, .5f, 0}, COL_BLOCKS_MOVE) && good(p, true)) { pos = {p.x, s.nav->floor_y(p), p.z}; found = true; } }      // not everybody on the same square
        if (!found && free_at(q.pos) && good(q.pos, true)) { pos = q.pos; found = true; }
        if (!found) continue;
        yaw = q.yaw; q.used = v.clock; v.side_heat[q.side] += 1.f; if (point) *point = spot[k]; return true;
    }
    return false;
}

void waves_begin_prep(Sim& s, int number, f32 seconds) {
    SimPriv& v = pv(s); WaveState& w = s.wave; const bool after_shift = w.phase == Phase::Victory; w.phase = Phase::Prep; w.number = std::max(1, number); w.timer = seconds; w.elapsed = 0; w.to_spawn = w.alive = w.killed = w.total = 0; w.votes_stay = w.votes_leave = 0; w.blackout = false; v.hold_t = 0; v.def = wave_def(w.number, std::max(1, player_count(s)));
    if (!after_shift) { w.flash_sale = w.flash_sale_next; w.flash_sale_next = false; objects_prep(s); }      // a sale earned in the last wave of a shift lasts through both breaks
    for (Player& p : s.players) { p.ready = false; p.falls = 0; }
    helpers_mend(s); everyone_up(s); if (number > 1) announce(s, Line::PrepStart);
}
// N held in a break: everyone ready = no more waiting. After a shift: stay or leave with the win.
bool waves_vote(Sim& s, int pid, int arg) {
    SimPriv& v = pv(s); Player& p = s.players[pid]; WaveState& w = s.wave;
    if (w.phase == Phase::Prep) { p.ready = arg != 0; return true; }
    if (w.phase != Phase::Victory) return false;
    const i8 vote = arg == 2 ? 2 : 1; if (v.vote[pid] == vote) return true;
    v.vote[pid] = vote; s.emit({Ev::Vote, (i16)pid, vote}); return true;
}
void waves_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s); WaveState& w = s.wave; v.clock += dt; if (w.phase != Phase::Lobby && !w.over) w.in_store += dt; for (f32& h : v.side_heat) h *= std::exp(-dt / 14.f);
    s.rain = s.map->card.weather == MapWeather::Dry ? 0.f : damp(s.rain, w.phase == Phase::Fight || w.phase == Phase::Prep ? v.def.rain : .3f, .15f, dt);
    if (w.phase == Phase::Prep) {
        w.elapsed += dt; w.timer -= dt; int ready = 0, all = 0; for (const Player& p : s.players) if (p.active) { all++; ready += p.ready; }
        v.hold_t = all && ready == all ? v.hold_t + dt : 0; if (w.timer <= 0 || v.hold_t > .7f) start_wave(s);
    } else if (w.phase == Phase::Fight) fight_tick(s, dt);
    else if (w.phase == Phase::Victory) {
        w.elapsed += dt; w.timer -= dt; int all = 0, stay = 0, leave = 0; for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) { all++; stay += v.vote[i] == 1; leave += v.vote[i] == 2; }
        w.votes_stay = (u8)stay; w.votes_leave = (u8)leave; const bool decided = all && stay + leave == all;
        if (w.timer <= 0 || decided) { if (leave > stay) { w.over = true; w.timer = 0; } else waves_begin_prep(s, w.number + 1, PREP_FIRST_S); }              // nobody said anything: the shift goes on
    }
    if (w.phase == Phase::Defeat) { w.elapsed += dt; if (w.elapsed > 4.f) w.over = true; }
    else if (w.phase != Phase::Lobby && !w.over) { v.end_t = sim_lost(s) ? v.end_t + dt : 0; if (v.end_t > 2.5f) { w.phase = Phase::Defeat; w.elapsed = 0; w.timer = 0; announce(s, Line::Defeat); } }
}
} // namespace bf
