// Black Friday - the match as a whole: set-up, players coming and going, the order of a tick, who gets hurt and who gets paid.
#include "game/rules.h"
#include "game/map_rules.h"
#include "game/falls.h"
namespace bf {

// ---- words: six at most, so that a line can be read at a glance in a fight ----
const char* deny_text(Deny d) {
    static const char* T[(int)Deny::COUNT] = {"", "Not enough money", "Too far away", "No power here", "Already full", "You already have it", "Not right now", "Nothing there", "Both slots are full", "That's your only gun", "Doesn't fit this gun", "None left", "The street power is cut", "No room here", "No open sky here"};
    return d < Deny::COUNT ? T[(int)d] : "";
}
const char* line_text(Line l) {
    static const char* T[(int)Line::COUNT] = {"", "Stock up. They're coming back.", "Here they come.", "Area clear.", "Only a few left.",
        "Lights failing: Electronics and Home.", "Lights failing: Toys and Auto Center.", "Lights failing: Grocery and Checkout.", "Lights failing: Garden and Pharmacy.",
        "Breaker tripped in the Loading Dock.", "Breaker tripped in the Auto Center.", "Breaker tripped in Grocery.", "Breaker tripped in the Garden.",
        "Blackout. Reset all four breakers.", "Power is back.", "Flash Sale: 25% off next break.",
        "Saboteur heading for the Loading Dock.", "Saboteur heading for the Auto Center.", "Saboteur heading for Grocery.", "Saboteur heading for the Garden.", "Saboteur down. The lights stay on.",
        "Helicopter above. Watch the skylights.", "Juggernaut in the store.", "Teammate down.", "Shift complete. You made it.", "Everyone is down.", "Bombs on the way. Get clear.", "Gunship on station.", "Street power cut. Hold out.", "Breakers work again. Follow the green.",
        "Attack helicopter. Shoot it down.", "Helicopters bring men. Shoot them down.", "Helicopter down.", "A tank in the parking lot.", "Tank destroyed.", "Sentry gun empty. Load it.", "Robot dog lost.", "Drone lost."};
    return l < Line::COUNT ? T[(int)l] : "";
}

// ---- small lookups ----
Enemy* enemy_by_id(Sim& s, u16 id) { for (Enemy& e : s.enemies) if (e.id == id && e.active()) return &e; return nullptr; }
const Enemy* enemy_by_id(const Sim& s, u16 id) { return enemy_by_id(const_cast<Sim&>(s), id); }
std::vector<OutRequest>& sim_outbox(Sim& s) { if (!s.priv) s.priv = std::make_shared<SimPriv>(); return s.priv->outbox; }
int player_count(const Sim& s) { int n = 0; for (auto& p : s.players) n += p.active; return n; }
int team_alive(const Sim& s) { int n = 0; for (auto& e : s.enemies) n += e.hostile(); return n; }
f32 nearest_player(const Sim& s, vec3 p, int* pid) { f32 best = 1e9f; if (pid) *pid = -1; for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].alive()) if (const f32 d = dist_xz(s.players[i].body.pos, p); d < best) { best = d; if (pid) *pid = i; } return best; }
void loadout_changed(Player& p) { p.loadout_seq++; }
void deny(Sim& s, int pid, Deny why) { SimEvent e{Ev::Denied, (i16)pid, (i16)why}; e.pos = s.players[pid].body.pos; s.emit(e); }
void announce(Sim& s, Line l) { s.emit({Ev::Announce, -1, -1, (u32)l}); }

// ---- lifecycle ----
static void build_interacts(Sim& s) {
    static const std::pair<const char*, Interact::Kind> KINDS[] = {{"gun_laptop", Interact::GunLaptop}, {"tech_laptop", Interact::TechLaptop}, {"armor_counter", Interact::ArmorCounter}, {"tuneup_bench", Interact::TuneUpBench}, {"atm", Interact::Atm}, {"claw_machine", Interact::Claw}, {"breaker", Interact::Breaker}, {"med_spawn", Interact::Medicine}, {"vending", Interact::Vending}, {"buy_station", Interact::ServiceDesk}};
    s.interacts.clear(); u32 used = 0;
    for (const Marker& m : s.map->markers) for (auto& [name, kind] : KINDS) if (m.kind == name) {
        Interact i{}; i.kind = kind; i.pos = m.pos; i.yaw = m.yaw; i.zone = (u8)s.map->zone_at(m.pos);
        if (kind == Interact::Breaker) {                                                    // `a` = circuit; if two panels claim the same one, the second gets whatever is still free
            int c = std::clamp((int)std::lround(m.a), 0, CIRCUITS - 1); for (int k = 0; k < CIRCUITS && (used >> c & 1); k++) c = (c + 1) % CIRCUITS;
            used |= 1u << c; i.circuit = (u8)c;
        } else if (kind != Interact::Medicine && kind != Interact::Vending) i.circuit = s.map->circuit_of((Zone)i.zone, m.pos.y);       // shelves and drink machines work in the dark
        if (s.interacts.size() < USE_CART) s.interacts.push_back(i);
    }
}
void sim_init(Sim& s, const MapData& map, u64 seed, bool host) {
    s = Sim{}; s.host = host; s.map = &map; s.world = map.world; s.world.dynamics.clear(); s.rng = Rng(seed); s.priv = std::make_shared<SimPriv>(); s.priv->seed = seed; if (map.card.weather == MapWeather::Dry) s.rain = 0;
    build_interacts(s); blocks_init(s); power_init(s); objects_init(s); doors_init(s); ladders_init(s);
    if (host) { s.nav = std::make_shared<NavGrid>(); s.nav->build(map); blocks_to_nav(s); waves_init(s); ai_init(s); vehicles_init(s); }
    carts_to_world(s);
}
static void starting_loadout(Player& p) {
    const u8 seq = p.loadout_seq; const u8 spawn = p.spawn_seq; const bool conn = p.connected; char name[sizeof p.name]; std::memcpy(name, p.name, sizeof name); const u8 skin = p.skin;
    p = Player{}; p.active = true; p.connected = conn; std::memcpy(p.name, name, sizeof name); p.skin = skin; p.loadout_seq = seq; p.spawn_seq = spawn;
    p.cur = 1; const WeaponDef& d = wdef(WeaponId::StockingStuffer); p.weapons[1] = {WeaponId::StockingStuffer, 0, 0, (u16)d.mag, (u16)d.reserve}; loadout_changed(p);      // slot 1 stays free for the first real gun
}
int sim_add_player(Sim& s, const char* name, int slot) {
    if (!s.host || !s.map) return -1;
    if (slot < 0) { slot = 0; while (slot < SIM_PLAYERS && s.players[slot].active) slot++; } if (slot >= SIM_PLAYERS || s.players[slot].active) return -1;
    Player& p = s.players[slot]; p = Player{}; p.connected = true; p.skin = (u8)slot; std::snprintf(p.name, sizeof p.name, "%s", name && *name ? name : "Player"); starting_loadout(p);
    pv(s).ph[slot] = PlayerHost{}; pv(s).local[slot] = PlayerLocal{};
    if (s.wave.phase != Phase::Lobby) p.money = std::max(std::min(4000, START_MONEY + 300 * std::max(0, s.wave.number - 1)), start_money(s.wave.number) / 2);                    // someone who joins late can still buy a proper gun
    vec3 at; f32 yaw; player_spawn_point(s, slot, at, yaw); place_player(s, slot, at, yaw); return slot;
}
f32 down_s(const Sim& s) { return s.down_pick ? clampf((f32)s.down_pick, 5.f, 240.f) : down_time(s.wave.number); }
void sim_remove_player(Sim& s, int pid) {
    if (!s.host || pid < 0 || pid >= SIM_PLAYERS || !s.players[pid].active) return;
    s.paused &= (u8)~(1 << pid); cart_release(s, pid); int heir = -1; for (int i = 0; i < SIM_PLAYERS; i++) if (i != pid && s.players[i].active) { heir = i; break; }
    for (Enemy& e : s.enemies) if (e.team == TEAM_PLAYERS && e.owner == pid) { if (heir >= 0) e.owner = (i8)heir; else e = Enemy{}; }
    for (Projectile& q : s.projectiles) if (q.owner == pid) q.owner = -1;
    for (Placed& q : s.placed) if (q.owner == pid) q.owner = (i8)heir;
    for (ActiveCallin& c : s.callins) if (c.owner == pid) c.owner = (i8)heir;
    s.players[pid] = Player{}; pv(s).ph[pid] = PlayerHost{}; pv(s).local[pid] = PlayerLocal{};
}
void sim_start(Sim& s) {
    if (!s.host || !s.map) return;
    s.paused = 0; s.back_in = 0;
    for (Enemy& e : s.enemies) e = Enemy{};
    for (Projectile& q : s.projectiles) q = Projectile{};
    for (Placed& q : s.placed) q = Placed{};
    for (Pickup& q : s.pickups) q = Pickup{};
    for (ActiveCallin& c : s.callins) c = ActiveCallin{};
    for (SmokeCloud& c : s.smokes) c = SmokeCloud{};
    for (Interact& i : s.interacts) i.cooldown = 0;
    for (auto& h : pv(s).eh) h = EnemyHost{};
    s.claims.clear(); pv(s).outbox.clear(); pv(s).glass_shot.clear(); s.skylights_broken.clear(); s.scan_t = 0; for (u32& w : s.map_state) w = 0; blocks_init(s); power_init(s); objects_init(s); doors_init(s);              // a second match in the same store starts from a tidy one
    for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) { starting_loadout(s.players[i]); pv(s).ph[i] = PlayerHost{}; vec3 at; f32 yaw; player_spawn_point(s, i, at, yaw); place_player(s, i, at, yaw); }
    s.wave = WaveState{}; if (const MapRules* r = map_rules(s.map->name); r && r->init) r->init(s);
    const int first = std::max(1, s.first_wave); for (Player& p : s.players) if (p.active) { p.money = start_money(first); if (first > 1) { p.plates = MAX_PLATES; p.plate_hp = PLATE_HP * MAX_PLATES; p.medkits = 2; } }      // who begins later has more to buy than time: the armor and the medkits are there already
    waves_begin_prep(s, first, first > 1 ? PREP_LATE_S : PREP_FIRST_S);
}

// ---- the enemies' bodies and what the map shows of them ----
// Whoever wore a bomb is dead, and it counts down. Then it goes off, for everybody: his own people, us, and our machines. Whoever shot him is paid for those it takes along. The charge of a kamikaze goes off at once.
bool bomber_upkeep(Sim& s, Enemy& e, f32 dt) {
    if (!(e.flags & EF_BOMB) || (e.state != EState::Dying && e.state != EState::Dead)) return false;
    EnemyHost& h = pv(s).eh[enemy_index(s, e)]; const bool dive = dives(e); const Boom k = dive ? Boom::Dive : Boom::Bomber; e.state_t += dt; h.corpse_t += dt; e.vel = {}; if (e.rope_y > 0) { h.fall_v += GRAVITY * dt; e.rope_y = std::max(0.f, e.rope_y - h.fall_v * dt); }      // shot off the rope
    if (e.state == EState::Dying && !dive && e.state_t < BOMB_BEEP_S) e.rounds = (u16)std::max(1, (int)std::ceil((BOMB_BEEP_S - e.state_t) * 60.f));
    else if (e.state == EState::Dying) { e.state = EState::Dead; e.state_t = 0; e.rounds = 0; sim_explode(s, e.pos + vec3{0, e.rope_y + (dive ? .15f : .35f), 0}, BLASTS[(int)k].radius, blast_damage(s, k), h.shot_by, (u8)k); }
    else if (e.state_t > 1.f) { h = EnemyHost{}; e = Enemy{}; }      // nothing is left of him. The second is for those who watch over the network
    return true;
}
// The map of the players shows whoever one of them sees, whoever fires, whoever was hit a moment ago, and whoever makes a noise near one of them: boots, paws, engines. Who stands still or creeps along bent down is not on it until somebody sees him.
constexpr f32 HEARD_M = 45.f, HEARD_SPEED = .8f;
static void enemies_upkeep(Sim& s, f32 dt) {
    SimPriv& v = pv(s); const int left = s.wave.alive + s.wave.to_spawn; const bool mop_up = s.wave.phase == Phase::Fight && left <= 3;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        Enemy& e = s.enemies[i]; EnemyHost& h = v.eh[i]; if (!e.active() || vehicle_upkeep(s, e, dt) || sentry_upkeep(s, e, dt) || bomber_upkeep(s, e, dt)) continue;
        if (e.state == EState::Dying || e.state == EState::Dead) {
            e.state_t += dt; h.corpse_t += dt; e.vel = {};
            if (falls_corpse(s, e, dt)) { if (!e.active()) continue; }                       // on a map with a depth the dead slide and fall, too
            else if (e.rope_y > 0 || e.type == EnemyType::Drone) {                          // shot off the rope, or out of the air
                h.fall_v += GRAVITY * dt; const f32 floor_y = e.type == EnemyType::Drone ? s.world.ray(e.pos + vec3{0, .1f, 0}, {0, -1, 0}, 30.f, COL_BLOCKS_MOVE).pos.y : 0, before = e.type == EnemyType::Drone ? e.pos.y - floor_y : e.rope_y, after = std::max(0.f, before - h.fall_v * dt);
                if (e.type == EnemyType::Drone) e.pos.y = floor_y + after; else e.rope_y = after;
                if (before > 0 && after <= 0 && e.type == EnemyType::Drone) s.emit({Ev::Impact, -1, -1, (u32)Surface::Metal, e.pos, {0, 1, 0}, 0});
            }
            if (e.state == EState::Dying && e.state_t > 1.3f) { e.state = EState::Dead; e.state_t = 0; } else if (e.state == EState::Dead && e.state_t > 5.f) { e = Enemy{}; h = EnemyHost{}; }
            continue;
        }
        if (e.state == EState::Knocked) { falls_corpse(s, e, dt); if (!e.active()) continue; e.state_t += dt; if ((h.knocked_t -= dt) <= 0) { e.state = EState::Dead; e.state_t = 0; if (e.team == TEAM_PLAYERS) announce(s, Line::DogLost); } continue; }
        if (e.team == TEAM_PLAYERS) { e.flags |= EF_SEEN; if (e.type != EnemyType::Sentry && e.state == EState::Booting && e.state_t > 1.6f) { e.state = EState::Move; e.state_t = 0; } continue; }
        if (e.state == EState::Fire) h.seen_t = std::max(h.seen_t, 1.5f); else h.seen_t = std::max(0.f, h.seen_t - dt);
        if ((s.tick + (u32)i) % 10 == 0) for (const Player& p : s.players) if (p.alive()) {      // whoever lies on the floor still has eyes and ears
            const vec3 d = enemy_center(e) - p.eye_pos(); const f32 l = length(d); if (l < HEARD_M && !(e.flags & EF_CROUCH) && e.vel.x * e.vel.x + e.vel.z * e.vel.z > HEARD_SPEED * HEARD_SPEED) h.seen_t = std::max(h.seen_t, .6f);
            if (l < 70.f && dot(d, p.look()) > l * .45f && sim_sight(s, p.eye_pos(), enemy_center(e))) { h.seen_t = std::max(h.seen_t, 2.5f); break; }
        }
        const bool seen = h.seen_t > 0 || s.scan_t > 0 || mop_up || (e.flags & EF_SABOTEUR); e.flags = (u8)(seen ? e.flags | EF_SEEN : e.flags & ~EF_SEEN);
    }
}

// ---- a tick, in this order. Everything a player's machine asked for is done first, so a button press takes effect in the tick it was made ----
void sim_tick(Sim& s, f32 dt) {
    if (!s.host || !s.map || !s.priv || !(dt > 0)) return;
    if (s.events.size() > 20000) s.events.clear();                                          // nobody is listening
    if (!s.claims.empty()) { std::vector<HitClaim> c; c.swap(s.claims); sim_apply_claims(s, c); }
    if (auto& box = pv(s).outbox; !box.empty()) { std::vector<OutRequest> o; o.swap(box); for (auto& q : o) sim_request(s, q.pid, q.r); }
    s.tick++; if (s.paused || s.back_in > 0) { s.back_in = !s.paused ? std::max(0.f, s.back_in - dt) : player_count(s) > 1 ? BACK_IN_S : 0.f; s.wave.alive = team_alive(s); return; }       // the network lives by the tick, the world by the time: so the line stays alive while everything stands still. A shot that was still on its way may have hit somebody: counted anew
    s.time += dt;
    if (s.wave.phase == Phase::Lobby) { power_tick(s, dt); return; }
    players_host_tick(s, dt);
    waves_tick(s, dt);
    power_tick(s, dt);
    ai_tick(s, dt);
    vehicles_tick(s, dt);
    doors_tick(s, dt);
    objects_tick(s, dt);
    callins_tick(s, dt);
    shop_tick(s, dt);
    enemies_upkeep(s, dt);
    if (const MapRules* r = map_rules(s.map->name); r && r->tick) r->tick(s, dt);
    carts_to_world(s);
    s.wave.alive = team_alive(s);
}

// ---- requests ----
bool sim_request(Sim& s, int pid, const Request& r) {
    if (!s.host || !s.priv || pid < 0 || pid >= SIM_PLAYERS || !s.players[pid].active || !finite(r.pos) || !finite(r.dir) || !std::isfinite(r.f) || s.wave.over) return false;
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; auto no = [&](Deny why) { deny(s, pid, why); return false; };
    switch (r.kind) {
    case Request::Buy: return shop_buy(s, pid, r);
    case Request::Pause: if (r.arg && (s.wave.phase == Phase::Lobby || (pid != 0 && !s.guests_pause))) return false; s.paused = (u8)(r.arg ? s.paused | 1 << pid : s.paused & ~(1 << pid)); return true;
    case Request::StartUse: if (r.target >= USE_PICKUP && r.target < USE_PICKUP + MAX_PICKUPS && r.arg && s.pickups[r.target - USE_PICKUP].id != r.arg) { h.use_target = -1; return no(Deny::NoTarget); } use_host_start(s, pid, r.target); return true;
    case Request::StopUse: h.use_target = -1; h.use_t = 0; return true;
    case Request::CallIn: return callin_start(s, pid, r);
    case Request::Ready: return waves_vote(s, pid, r.arg);
    case Request::SkipPrep: return waves_vote(s, pid, 1);
    case Request::ThrowFrag: return req_frag(s, pid, r); case Request::ThrowSmoke: return req_smoke(s, pid, r);
    case Request::PlaceClaymore: return req_claymore(s, pid, r);
    case Request::PlaceSentry: return req_sentry(s, pid, r);
    case Request::FireBolt: return req_bolt(s, pid, r);
    case Request::GrabCart: case Request::DropCart: case Request::ShoveCart: return req_cart(s, pid, r);
    case Request::ReviveTick:
        if (!p.can_fight() || r.target < 0 || r.target >= SIM_PLAYERS || r.target == pid || !use_in_reach(s, pid, USE_PLAYER + r.target, REACH_SLACK)) return false;
        pv(s).ph[r.target].revive_by = pid; pv(s).ph[r.target].revive_seen = 0; return true;
    case Request::SecondWind:
        if (p.stance != Stance::Downed || p.bleed <= 0) return false;
        if (!p.second_wind) return no(Deny::Empty);
        if (h.down_t < SECOND_WIND_S - .2f) return no(Deny::NotNow);                        // it cannot have been held long enough
        p.second_wind = false; player_get_up(s, pid, -1); return true;
    case Request::UseMedkit:
        if (!p.can_fight()) return false;
        if (!p.medkits) return no(Deny::Empty);
        if (p.health >= PLAYER_HP) return no(Deny::Full);
        p.medkits--; p.health = PLAYER_HP; s.emit({Ev::Medkit, (i16)pid, 0, 0, p.body.pos}); return true;
    case Request::SwapGunToDog: use_host_start(s, pid, r.target); return true;
    case Request::OpenDoor: return door_request(s, pid, r.target);
    case Request::HitCar: return p.alive() && dist(r.pos, p.body.pos) < 135.f && car_alarm(s, r.pos, .6f, pid);
    case Request::BreakSkylight: { const int n = p.alive() && dist(r.pos, p.body.pos) < 130.f ? skylight_near(s, r.pos) : -1; if (n >= 0) break_skylight(s, n); return n >= 0; }
    case Request::Ping: {
        if (!p.alive() || dist(r.pos, p.body.pos) > 130.f || s.time - h.last_ping < .25) return false;
        h.last_ping = s.time; Enemy* e = r.target >= 0 ? enemy_by_id(s, (u16)r.target) : nullptr; if (e && !e->hostile()) e = nullptr;
        if (e) pv(s).eh[enemy_index(s, *e)].seen_t = 6.f;
        s.emit({Ev::Ping, (i16)pid, (i16)(e ? e->id : -1), 0, r.pos}); return true; }
    default: return false;
    }
}

// ---- hits reported by the players' machines ----
void sim_apply_claims(Sim& s, std::span<const HitClaim> claims) {
    if (!s.host || !s.priv) return;
    for (const HitClaim& c : claims) {
        if (c.player >= SIM_PLAYERS || !finite(c.pos) || !finite(c.dir) || !(c.damage > 0) || !std::isfinite(c.damage) || c.weapon == WeaponId::None || c.weapon >= WeaponId::COUNT || c.part > HIT_LEG) continue;
        Player& p = s.players[c.player]; PlayerHost& h = pv(s).ph[c.player]; if (!p.alive()) continue;
        Enemy* e = enemy_by_id(s, c.enemy); if (!e || (!e->hostile() && !own_dog(*e))) continue;      // somebody else got there first
        const Hurt kind = c.kind <= (u8)Hurt::Bolt ? (Hurt)c.kind : Hurt::Bullet; const WeaponDef& d = wdef(c.weapon); WeaponSlot slot{c.weapon};
        bool carried = false; for (const WeaponSlot* w : {&p.weapons[0], &p.weapons[1], &p.backup}) if (w->id == c.weapon && (w != &p.backup || p.stance == Stance::Downed)) { carried = true; slot.tier = std::max(slot.tier, w->tier); }
        if (kind == Hurt::Melee) carried = c.weapon == WeaponId::BoxCutter && dist(p.body.pos, e->pos) < MELEE_REACH + 2.5f;
        else if (kind == Hurt::Bolt) carried = d.projectile_speed > 0 && h.last_bolt < 5.f;  // it may have been put away while the bolt was in the air
        if (!carried) continue;
        const f32 full = weapon_damage(slot, 0) * std::max(1.f, part_factor(c.part, d)), shot = full * std::max(1, d.pellets), damage = std::min(c.damage, shot * 1.01f), cost = damage / shot;
        if (dist(c.pos, enemy_center(*e)) > (is_vehicle(e->type) ? shape_reach(e->type) + 2.f : 3.6f) || h.damage_room < cost) continue;           // half a second of lag and a fast dog fit in here; nothing else should
        h.damage_room -= cost; hurt_enemy(s, *e, damage, c.part, c.pos, c.dir, c.player, c.weapon, kind, true);
        if (kind == Hurt::Bolt) bolt_claimed(s, c.player, *e, c.pos);
    }
}

// ---- damage to enemies ----
static void pay_kill(Sim& s, Enemy& e, HitPart part, int pid, Hurt kind) {
    const EnemyDef& d = edef(e.type); EnemyHost& h = pv(s).eh[enemy_index(s, e)];
    if (pid >= 0 && pid < SIM_PLAYERS && s.players[pid].active) {
        Player& p = s.players[pid]; p.kills++; if (p.stance == Stance::Downed && !pv(s).helper && s.two_kills) p.redeem = std::min(1.f, p.redeem + 1.f / (f32)stand_kills(p.falls)); const bool head = part == HIT_HEAD && (kind == Hurt::Bullet || kind == Hurt::Bolt || kind == Hurt::Melee); if (head) p.headshots++;
        sim_money(s, pid, rushes(e) ? head ? MANIAC_PAY_HEAD : MANIAC_PAY : head ? d.reward_head : d.reward_body, (int)(head ? Pay::Headshot : Pay::Kill)); if (kind == Hurt::Melee) sim_money(s, pid, 50, (int)Pay::Knife);
    }
    for (int i = 0; i < SIM_PLAYERS; i++) if (i != pid && s.players[i].active && h.hurt_by[i] > e.hp_max * .15f) sim_money(s, i, is_vehicle(e.type) ? d.reward_body * 6 / 10 : 25, (int)Pay::Assist);
}
static void kill_enemy(Sim& s, Enemy& e, f32 damage, HitPart part, vec3 pos, vec3 dir, int pid, WeaponId weapon, Hurt kind) {
    EnemyHost& h = pv(s).eh[enemy_index(s, e)]; e.hp = 0; const bool hostile = e.team == TEAM_LIQUIDATORS; h.fall_v = 0;
    if (hostile) {
        pay_kill(s, e, part, pid, kind); s.wave.killed++;
        s.emit({Ev::Kill, (i16)pid, (i16)e.id, (u32)e.type | (u32)part << 8 | (u32)weapon << 16, pos, dir, damage}); if (is_vehicle(e.type)) { vehicle_down(s, e, pid); return; } if (!dives(e) && !rushes(e)) drop_loot(s, e, pid);
        if (e.flags & EF_SABOTEUR) { bool more = false; for (const Enemy& q : s.enemies) more |= &q != &e && q.hostile() && (q.flags & EF_SABOTEUR); if (!more && e.goal >= 0 && e.goal < CIRCUITS && s.circuits[e.goal].state == CircuitState::On) announce(s, Line::SaboteurDown); }
    }
    if (e.type == EnemyType::RoboDog && !(e.flags & (EF_MENDED | EF_BOMB))) { e.state = EState::Knocked; e.state_t = 0; e.vel = {}; h.knocked_t = 45.f; s.emit({Ev::RoboKnocked, (i16)e.id, -1, 0, e.pos}); return; }       // stays where it fell: one of theirs can be turned around, ours repaired. Either works once in the life of a dog
    if (e.type == EnemyType::RoboDog) { s.emit({Ev::RoboKnocked, (i16)e.id, -1, 0, e.pos}); if (!hostile) announce(s, Line::DogLost); }      // one of theirs with a bomb on its back beeps: nobody turns it around any more
    if (e.type == EnemyType::Drone && !hostile) announce(s, Line::DroneLost);
    if (e.type == EnemyType::Drone) s.emit({Ev::DroneDown, (i16)e.id, -1, 0, e.pos}); else if (e.type != EnemyType::Dog && !is_machine(e.type) && !(part == HIT_HEAD)) s.emit({Ev::EnemyVoice, (i16)e.id, (i16)Voice::Death, 0, e.pos + vec3{0, e.rope_y + 1.6f, 0}});
    e.state = EState::Dying; e.state_t = e.type == EnemyType::Sentry ? SENTRY_BEEP_S - .35f : rushes(e) && kind == Hurt::Fall ? BOMB_BEEP_S /* he has pulled the cord himself */ : rushes(e) && kind != Hurt::Blast ? BOMB_BEEP_S - MANIAC_LATE_S : wears_bomb(e) && kind == Hurt::Blast ? BOMB_BEEP_S - .30f : 0.f /* shot to pieces, or a blast has set the charge off: it blows up at once */; if (e.flags & EF_BOMB) { h.shot_by = (i8)pid; e.rounds = 0; } e.flags &= (u8)~(EF_LASER | EF_SHIELD_UP | EF_SABOTEUR | EF_SEEN);
}
void dive_ends(Sim& s, Enemy& e) { kill_enemy(s, e, 0, HIT_BODY, e.pos, length2(e.vel) > .01f ? normalize(e.vel) : vec3{0, -1, 0}, -1, WeaponId::None, Hurt::Fall); }      // it has hit somebody, or something
void helper_spent(Sim& s, Enemy& e) { e.flags |= EF_MENDED; kill_enemy(s, e, 0, HIT_BODY, e.pos, {0, -1, 0}, -1, WeaponId::None, Hurt::Fall); }      // nobody can start a dog again whose time is over
void hurt_enemy(Sim& s, Enemy& e, f32 damage, HitPart part, vec3 pos, vec3 dir, int pid, WeaponId weapon, Hurt kind, bool quiet) {
    if (!s.host || !e.alive() || e.state == EState::Knocked || !(damage > 0) || !std::isfinite(damage)) return;
    if (e.team == TEAM_PLAYERS) {                                                            // our robot dog can be shot by accident, and an explosion is the end of it. Everything else that is ours is safe from us
        if (pid >= 0 && (e.type != EnemyType::RoboDog || kind == Hurt::Melee)) return;
        if (e.type == EnemyType::RoboDog) damage *= kind == Hurt::Blast ? 3.f : pid >= 0 ? .5f : 2.f; else if (e.type == EnemyType::Drone && kind != Hurt::Blast) damage *= DRONE_HURT; else if (e.type == EnemyType::Sentry && kind == Hurt::Blast) damage *= .5f;
        const f32 k = HELPER_TOUGH[std::min<int>(helper_rule(s, e).tough, 3)]; damage = k > 0 ? damage / k : 0.f;
    }
    EnemyHost& h = pv(s).eh[enemy_index(s, e)]; const f32 before = e.hp, armor = e.armor; e.hit_seq++;
    if (part == HIT_SHIELD && kind == Hurt::Melee && s.time > h.braced) { e.flags &= (u8)~EF_SHIELD_UP; e.state = EState::Stagger; e.state_t = -.55f; e.vel = flat(dir) * 2.2f; h.braced = s.time + 5.; }      // a blow against the shield: he stumbles back and stands open for a moment. The next ones he takes standing, and hits back
    e.hit_part = (u8)part; e.hit_dir = dir; falls_hit(s, e, dir, pid, weapon, (u8)kind);
    if (kind == Hurt::Bullet && is_machine(e.type)) damage *= wdef(weapon).machines;
    if (part == HIT_SHIELD) damage *= wdef(weapon).penetration >= 2.f && kind == Hurt::Bullet ? .4f : 0.f;      // only the round of a real sniper rifle goes through
    else if (e.type == EnemyType::Juggernaut && part == HIT_HEAD) damage *= .42f;            // the slit is small and the plate behind it thick; a head hit still counts for a bit more than a body hit
    if (e.type == EnemyType::AttackHeli && kind == Hurt::Bullet && weapon != WeaponId::None) damage *= lerpf(.55f, 1.f, wdef(weapon).pierce);      // its hull stops most of what small guns shoot at it
    if (e.type == EnemyType::AttackHeli && kind == Hurt::Blast) damage *= 2.8f;             // three big rockets bring the usual one down
    const f32 raw = damage; if (e.type == EnemyType::Tank) damage *= pv(s).mh[enemy_index(s, e)].aboard && damage < 1e5f ? 0.f : tank_takes(weapon, part, kind == Hurt::Blast);
    if (kind == Hurt::Bullet && is_vehicle(e.type)) damage = std::min(damage, e.hp_max * (e.type == EnemyType::AttackHeli && wdef(weapon).machines > 1.f ? .5f : .25f));      // four of the heaviest rounds, never one lucky shot. Two are enough for a helicopter when the gun is made for machines
    // Armor covers the body, and the legs only on the two giants. `pierce` is the share of a bullet that goes straight through it: that is what separates a heavy rifle from a shotgun.
    const bool big = e.type == EnemyType::Heavy || e.type == EnemyType::Juggernaut;
    if (part != HIT_HEAD && part != HIT_SHIELD && (part != HIT_LEG || big) && e.armor > 0) { const f32 take = std::min(e.armor, damage * (kind == Hurt::Blast ? .45f : weapon == WeaponId::None ? .6f : 1.f - wdef(weapon).pierce)); e.armor -= take; damage -= take; }
    e.hp -= damage; if (pid >= 0 && pid < SIM_PLAYERS) h.hurt_by[pid] += before - std::max(0.f, e.hp);
    if (pid >= 0 && pid < SIM_PLAYERS && s.players[pid].stance == Stance::Downed && !pv(s).helper && s.two_kills && edef(e.type).hp >= 300 && e.hp > 0) {      // nobody kills a Juggernaut with a pistol from the floor: hurting one of the big ones counts, too
        Player& p = s.players[pid]; p.redeem = std::min(1.f, p.redeem + (e.type == EnemyType::Tank ? raw /* its hull stops a pistol, but the will counts: it may be the only one left to shoot at */ : before - e.hp + armor - e.armor) / (STAND_HURT * std::max(1.f, enemy_hp_scale(e.type, std::max(1, s.wave.number), player_count(s))) * (f32)stand_kills(p.falls))); }
    if (!quiet) { const bool machine = is_machine(e.type); s.emit({part == HIT_SHIELD ? Ev::ShieldHit : machine || armor > 0 ? Ev::ArmorHit : Ev::BloodHit, (i16)e.id, (i16)part, pid >= 0 ? (u32)pid : NOBODY, pos, dir, damage}); }
    if (e.hp <= 0) kill_enemy(s, e, damage, part, pos, dir, pid, weapon, kind);
    else if (e.team == TEAM_LIQUIDATORS) { h.seen_t = std::max(h.seen_t, 2.f); if (is_vehicle(e.type)) vehicle_hurt(s, e, pid); else ai_on_hurt(s, e, pid, damage * (weapon == WeaponId::None ? 1.f : 1.f + .5f * wdef(weapon).push)); }      // a heavy round throws him back more than its damage says
}
void sim_hurt_enemy(Sim& s, Enemy& e, f32 damage, HitPart part, vec3 pos, vec3 dir, int pid, WeaponId weapon, u8 kind) { hurt_enemy(s, e, damage, part, pos, dir, pid, weapon, (Hurt)std::min<u8>(kind, (u8)Hurt::Fall), false); }

// ---- money, noise, sight ----
void sim_money(Sim& s, int pid, int amount, int reason) {
    if (!s.host || pid < 0 || pid >= SIM_PLAYERS || !s.players[pid].active || amount == 0) return;
    Player& p = s.players[pid]; const i32 before = p.money; p.money = std::clamp(p.money + amount, 0, 999990); if (amount > 0 && reason != (int)Pay::Gift && reason != (int)Pay::Sale) p.earned += amount;
    SimEvent e{Ev::Money, (i16)pid, (i16)reason, (u32)(p.money - before)}; e.pos = p.body.pos; s.emit(e);
}
void sim_noise(Sim& s, vec3 pos, f32 radius, int pid) { if (s.host && radius > 0) ai_noise(s, pos, radius, pid); }
bool sim_sight(const Sim& s, vec3 a, vec3 b) {
    // Counters and pallets are marked as low cover, not as sight blockers, because people look over them. A line that goes through one is still blocked: whoever crouches behind a counter is hidden.
    if (s.world.blocked(a, b, COL_BLOCKS_SIGHT) || s.world.blocked(a, b, COL_LOW_COVER)) return false;
    const vec3 ab = b - a; const f32 l2 = length2(ab); if (l2 < 3.f) return true;            // face to face: smoke hides nothing
    for (const SmokeCloud& c : s.smokes) if (c.radius > 0 && c.t > .5f && c.t < c.life - 2.f) { const f32 t = sat(dot(c.pos - a, ab) / l2); if (length2(a + ab * t - c.pos) < c.radius * c.radius * .6f) return false; }
    return true;
}
} // namespace bf
