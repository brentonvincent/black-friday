// Black Friday - the F key: what is in reach, what the prompt says, and what happens once the key has been held long enough.
#include "game/rules.h"
namespace bf {
static const char* PANEL[CIRCUITS] = {"Loading Dock", "Auto Center", "Grocery", "Garden"};
static const char* TIER[4] = {"", " I", " II", " III"};                                       // as in the shop and beside the gun
static std::string small(std::string s) { if (!s.empty()) s[0] = (char)std::tolower((unsigned char)s[0]); return s; }      // "Heavy rifle" in the middle of a sentence
static vec3 use_point(const Interact& i) { return i.pos + forward_of(i.yaw) * .35f + vec3{0, i.pos.y < .4f ? 1.2f : .15f, 0}; }

bool interact_shop(const Interact& i, ShopKind& out) {
    switch (i.kind) {
    case Interact::GunLaptop: out = ShopKind::Gun; return true; case Interact::TechLaptop: out = ShopKind::Tech; return true; case Interact::ArmorCounter: out = ShopKind::Armor; return true; case Interact::TuneUpBench: out = ShopKind::TuneUp; return true;
    case Interact::Atm: out = ShopKind::Atm; return true; case Interact::Claw: out = ShopKind::Claw; return true; case Interact::ServiceDesk: out = ShopKind::Service; return true; default: return false;
    }
}
f32 use_hold_time(const Sim& s, int t) {
    if (t >= USE_PICKUP && t < USE_PICKUP + MAX_PICKUPS && (s.pickups[t - USE_PICKUP].kind == PickupKind::Gun || s.pickups[t - USE_PICKUP].kind == PickupKind::Shield)) return TAKE_GUN_S;
    if (t < 0 || t >= USE_PICKUP) return 0;
    if (t >= USE_ENEMY) return t - USE_ENEMY < MAX_ENEMIES && s.enemies[t - USE_ENEMY].state == EState::Knocked ? REBOOT_S : t - USE_ENEMY < MAX_ENEMIES && s.enemies[t - USE_ENEMY].type == EnemyType::Sentry ? SENTRY_LOAD_S : 1.f;
    if (t >= USE_PLAYER) return t - USE_PLAYER < SIM_PLAYERS && s.players[t - USE_PLAYER].stance == Stance::Downed ? REVIVE_S : 0.f;
    if (t >= USE_CART || t >= (int)s.interacts.size()) return 0;
    switch (s.interacts[t].kind) { case Interact::Breaker: return BREAKER_S; case Interact::Medicine: return .8f; case Interact::Vending: return .5f; default: return 0; }
}
bool use_in_reach(const Sim& s, int pid, int t, f32 slack) {
    const Player& p = s.players[pid]; vec3 at; f32 reach;
    if (t >= USE_DOOR) return t - USE_DOOR < s.door_count && s.doors[t - USE_DOOR].kind == DOOR_STEEL && !s.doors[t - USE_DOOR].want_open && door_reach(s, pid, t - USE_DOOR, slack);
    if (t >= USE_PICKUP) { const int i = t - USE_PICKUP; if (i >= MAX_PICKUPS || s.pickups[i].kind == PickupKind::None) return false; at = s.pickups[i].pos; reach = REACH_ITEM; }
    else if (t >= USE_ENEMY) { const int i = t - USE_ENEMY; if (i >= MAX_ENEMIES || !s.enemies[i].alive()) return false; at = s.enemies[i].pos; reach = REACH_ITEM; }
    else if (t >= USE_PLAYER) { const int i = t - USE_PLAYER; if (i >= SIM_PLAYERS || s.players[i].stance != Stance::Downed || !s.players[i].active) return false; if (i == pid) return p.second_wind; at = s.players[i].body.pos; reach = REACH_REVIVE; }
    else if (t >= USE_CART) { const int i = t - USE_CART; if (i >= MAX_CARTS || !s.carts[i].active) return false; at = s.carts[i].body.pos; reach = REACH_CART; }
    else if (t >= 0 && t < (int)s.interacts.size()) { at = s.interacts[t].pos; reach = REACH_USE; } else return false;
    return dist_xz(p.body.pos, at) <= reach + slack && at.y - p.body.pos.y < 2.4f && at.y - p.body.pos.y > -1.4f;      // not through the floor
}
// Why F would do nothing here right now; None = it works.
Deny use_check(const Sim& s, int pid, int t) {
    const Player& p = s.players[pid];
    if (t >= USE_PICKUP) return Deny::None;
    if (t >= USE_ENEMY) { const Enemy& e = s.enemies[t - USE_ENEMY]; if (e.state == EState::Knocked) return Deny::None; if (e.type == EnemyType::Sentry) return sentry_use(s, pid, e); return e.team == TEAM_PLAYERS && e.type == EnemyType::RoboDog && e.owner == pid ? (p.held().id == WeaponId::None || p.held().id == WeaponId::DartBlaster || wdef(p.held().id).projectile_speed > 0 ? Deny::WrongGun : Deny::None) : Deny::NoTarget; }
    if (t >= USE_PLAYER) return Deny::None;
    if (t >= USE_CART) return s.carts[t - USE_CART].pushed_by >= 0 ? Deny::NotNow : Deny::None;
    if (t < 0) return Deny::NoTarget;
    const Interact& i = s.interacts[t];
    switch (i.kind) {
    case Interact::Breaker: return i.circuit >= CIRCUITS || s.circuits[i.circuit].state == CircuitState::On ? Deny::NotNow : sim_power_cut(s) ? Deny::Locked : Deny::None;
    case Interact::Medicine: return i.cooldown > 0 ? Deny::Empty : p.health >= PLAYER_HP ? Deny::Full : Deny::None;
    case Interact::Vending: return i.cooldown > 0 ? Deny::Empty : Deny::None;
    default: return i.available ? Deny::None : Deny::NoPower;
    }
}

int sim_use_target(const Sim& s, int pid, std::string* prompt) {
    if (prompt) prompt->clear();
    if (pid < 0 || pid >= SIM_PLAYERS || !s.priv || !s.players[pid].alive()) return -1;
    const Player& p = s.players[pid]; auto say = [&](std::string t) { if (prompt) *prompt = std::move(t); };
    if (p.stance == Stance::Downed) { if (!p.second_wind) return -1; say("Hold F to get back up"); return USE_PLAYER + pid; }
    if (const int c = held_cart(s, pid); c >= 0) { say("Press fire to shove the cart"); return USE_CART + c; }
    const vec3 eye = p.eye_pos(), look = p.look(); int best = -1; f32 score = 0;
    // Whatever the player looks at wins; being close helps. Things behind a wall are out of reach even when they are near. The last half meter does not count: a machine must not hide its own front.
    auto offer = [&](int code, vec3 at, f32 reach, f32 bonus) {
        if (!use_in_reach(s, pid, code, 0)) return;
        const vec3 v = at - eye; const f32 l = std::max(length(v), .01f), facing = dot(v, look) / l;
        if (l > reach + 1.3f || facing < (l < 1.1f ? .15f : .55f)) return;
        const f32 k = facing - l * .1f + bonus; if (k <= score) return;
        if (l > .5f && s.world.ray(eye, v / l, l - .5f, COL_BLOCKS_SIGHT).hit) return;
        score = k; best = code;
    };
    for (int i = 0; i < SIM_PLAYERS; i++) if (i != pid && s.players[i].active && s.players[i].stance == Stance::Downed) offer(USE_PLAYER + i, s.players[i].body.pos + vec3{0, .5f, 0}, REACH_REVIVE, 2.f);     // a friend on the floor comes before everything else
    for (int i = 0; i < (int)s.interacts.size(); i++) if (const Deny why = use_check(s, pid, i); why != Deny::NotNow) offer(i, use_point(s.interacts[i]), REACH_USE, why == Deny::Empty ? -.3f : .15f + (s.interacts[i].kind == Interact::Breaker ? .3f : 0.f));      // a machine that is sold out steps back: it must not hide what lies in front of it
    for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& e = s.enemies[i]; if (e.type == EnemyType::RoboDog && (e.state == EState::Knocked || (e.alive() && e.team == TEAM_PLAYERS && e.owner == pid))) offer(USE_ENEMY + i, e.pos + vec3{0, .5f, 0}, REACH_ITEM, e.state == EState::Knocked ? .1f : -.1f); }
    for (int i = 0; i < MAX_ENEMIES; i++) if (s.enemies[i].type == EnemyType::Sentry && sentry_use(s, pid, s.enemies[i]) != Deny::NotNow) offer(USE_ENEMY + i, s.enemies[i].pos + vec3{0, .65f, 0}, REACH_ITEM, -.02f);
    for (int i = 0; i < MAX_PICKUPS; i++) if (s.pickups[i].kind == PickupKind::Drink) offer(USE_PICKUP + i, s.pickups[i].pos + vec3{0, .15f, 0}, REACH_ITEM, .1f);
    for (int i = 0; i < MAX_PICKUPS; i++) if (const Pickup& q = s.pickups[i]; q.kind == PickupKind::Gun && std::all_of(std::begin(p.weapons), std::end(p.weapons), [&](const WeaponSlot& w) { return w.id != q.gun.id || sim_gun_is_worth(q.gun, w) || sim_gun_rounds(q.gun, w) > 0; })) { const vec3 v = q.pos - eye; const f32 at = dot(v, look) / std::max(length(v), .01f); if (at > .9f) offer(USE_PICKUP + i, q.pos + vec3{0, .06f, 0}, REACH_ITEM, at > .985f ? .13f : -.12f); }      /* looked straight at, it comes before a machine behind it. Otherwise the machine wins: guns lie everywhere */       // after a fight they lie everywhere: only the one he looks straight at, and only if nothing else is there
    for (int i = 0; i < MAX_PICKUPS; i++) if (const Pickup& q = s.pickups[i]; q.kind == PickupKind::Shield && (f32)q.amount > p.shield + 1.f) { const vec3 v = q.pos - eye; if (dot(v, look) > .8f * length(v)) offer(USE_PICKUP + i, q.pos + vec3{0, .1f, 0}, REACH_ITEM, -.04f); }
    for (int i = 0; i < s.door_count; i++) if (s.doors[i].kind == DOOR_STEEL && !s.doors[i].want_open) offer(USE_DOOR + i, s.doors[i].pos + vec3{0, 1.15f, 0}, REACH_USE, -.05f);
    for (int i = 0; i < MAX_CARTS; i++) if (s.carts[i].active && s.carts[i].pushed_by < 0) offer(USE_CART + i, s.carts[i].body.pos + vec3{0, .9f, 0}, REACH_CART, 0);
    if (best < 0 || !prompt) return best;

    if (best >= USE_DOOR) say("Press F to open the door");
    else if (best >= USE_PICKUP) { const Pickup& q = s.pickups[best - USE_PICKUP]; const bool same = p.weapons[0].id == q.gun.id || p.weapons[1].id == q.gun.id, room = !same && (p.weapons[0].id == WeaponId::None || p.weapons[1].id == WeaponId::None), empty_it = q.kind == PickupKind::Gun && std::any_of(std::begin(p.weapons), std::end(p.weapons), [&](const WeaponSlot& w) { return w.id == q.gun.id && sim_gun_rounds(q.gun, w) > 0; }); say(empty_it ? std::string("Hold F to take its rounds") : q.kind == PickupKind::Shield ? std::string(p.shield > 0 ? "Hold F for a better shield" : "Hold F to take the riot shield") : q.kind != PickupKind::Gun ? std::string("Press F for a Rush Hour") : strf(room ? "Hold F to take the %s%s" : "Hold F to swap for the %s%s", small(weapon_kind(q.gun.id)).c_str(), TIER[std::min<int>(q.gun.tier, 3)])); }
    else if (best >= USE_ENEMY && s.enemies[best - USE_ENEMY].type == EnemyType::Sentry) { const Deny why = use_check(s, pid, best); say(s.wave.phase != Phase::Fight ? std::string(why == Deny::Full ? "You carry as many sentry guns as you can" : "Hold F to fold up the sentry gun") : why == Deny::Money ? strf("Loading the sentry gun costs $%d", SENTRY_LOAD) : strf("Hold F to load and repair it: $%d", SENTRY_LOAD)); }
    else if (best >= USE_ENEMY) { const Enemy& e = s.enemies[best - USE_ENEMY]; say(e.state == EState::Knocked ? std::string(e.team == TEAM_PLAYERS ? "Hold F to repair the robot dog" : "Hold F to reboot the dog") : use_check(s, pid, best) != Deny::None ? std::string("The robot dog can't use this") : std::string("Hold F to swap guns")); }
    else if (best >= USE_PLAYER) say(strf("Hold F to help %s up", s.players[best - USE_PLAYER].name));
    else if (best >= USE_CART) say("Hold F to push the cart");
    else {
        const Interact& i = s.interacts[best]; const Deny why = use_check(s, pid, best);
        if (why == Deny::NoPower) { say(i.circuit < CIRCUITS ? strf("No power. Breaker: %s", PANEL[i.circuit]) : std::string("No power")); return best; }
        switch (i.kind) {
        case Interact::GunLaptop: say("Press F to buy guns"); break; case Interact::TechLaptop: say("Press F to buy call-ins"); break; case Interact::ArmorCounter: say("Press F to buy armor"); break; case Interact::ServiceDesk: say("Press F to buy supplies"); break;
        case Interact::TuneUpBench: say("Press F to tune your gun"); break; case Interact::Atm: say("Press F to use the ATM"); break; case Interact::Claw: say("Press F for the Prize Claw"); break;
        case Interact::Breaker: say(why == Deny::Locked ? strf("No power yet. Try again in %d s", (int)std::ceil(-s.wave.blackout_t)) : s.circuits[i.circuit].state == CircuitState::Failing ? std::string("Hold F to steady the breaker") : std::string("Hold F to restore power")); break;
        case Interact::Medicine: say(why == Deny::Empty ? strf("Empty. More in %d s", (int)std::ceil(i.cooldown)) : why == Deny::Full ? std::string("You're at full health") : std::string("Hold F to take medicine")); break;
        case Interact::Vending: say(why == Deny::Empty ? strf("Sold out. More in %d s", (int)std::ceil(i.cooldown)) : std::string("Hold F for a Rush Hour")); break;
        default: break;
        }
    }
    return best;
}

// ---- host: the holding that counts ----
static u16 lies_there(const Sim& s, int t) { return t >= USE_PICKUP && t < USE_PICKUP + MAX_PICKUPS ? s.pickups[t - USE_PICKUP].id : (u16)0; }      // somebody quicker may take it and leave his own gun in the same slot
void use_host_start(Sim& s, int pid, int t) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; h.use_target = -1; h.use_t = 0;
    if (!p.can_fight() || t < 0 || (t >= USE_CART && t < USE_ENEMY)) return;
    if (!use_in_reach(s, pid, t, REACH_SLACK)) { deny(s, pid, Deny::TooFar); return; }
    if (const Deny why = use_check(s, pid, t); why != Deny::None) { deny(s, pid, why); return; }
    if (t >= USE_DOOR) { door_request(s, pid, t - USE_DOOR); return; }
    if (t >= USE_PICKUP && use_hold_time(s, t) <= 0) { take_pickup(s, pid, t - USE_PICKUP, true); return; }
    if (ShopKind k; t < USE_CART && interact_shop(s.interacts[t], k)) return;
    h.use_target = t; h.use_id = lies_there(s, t);
}
static void use_finish(Sim& s, int pid, int t) {
    Player& p = s.players[pid];
    if (t >= USE_PICKUP) { take_pickup(s, pid, t - USE_PICKUP, true); return; }
    if (t >= USE_ENEMY) {
        Enemy& e = s.enemies[t - USE_ENEMY]; EnemyHost& h = pv(s).eh[t - USE_ENEMY]; if (e.type == EnemyType::Sentry) { if (sentry_use(s, pid, e) == Deny::None) sentry_used(s, pid, e); return; }
        if (e.state == EState::Knocked) {
            const bool ours = e.team == TEAM_PLAYERS && e.owner >= 0 && e.owner < SIM_PLAYERS && s.players[e.owner].active; const int whose = ours ? e.owner : pid;      // a friend's dog stays his
            int mine = 0; for (const Enemy& q : s.enemies) mine += q.alive() && q.state != EState::Knocked && q.team == TEAM_PLAYERS && q.type == EnemyType::RoboDog && q.owner == whose; if (mine >= s.caps.of(Cap::Dogs) || (e.team != TEAM_PLAYERS && helpers_there(s) >= MAX_HELPERS)) { deny(s, pid, Deny::Full); return; }
            const WeaponSlot had = e.team == TEAM_PLAYERS ? h.gun : WeaponSlot{}; const f32 age = e.team == TEAM_PLAYERS ? h.age : 0.f; e.team = TEAM_PLAYERS; e.owner = (i8)whose; e.state = EState::Booting; e.state_t = 0; e.hp_max = e.hp = DOG_HP; e.armor = DOG_ARMOR; e.flags = EF_MENDED; e.goal = -1; h = EnemyHost{}; h.age = age; h.gun = had.id != WeaponId::None ? had : WeaponSlot{e.gun, 0, ATT_FOUND, (u16)wdef(e.gun).mag, (u16)wdef(e.gun).reserve};      // it keeps the gun somebody gave it
            s.emit({Ev::RoboBoot, (i16)pid, (i16)e.id, 0, e.pos});
        } else {                                                                            // trade guns with the dog
            WeaponSlot got = h.gun; if (got.id == WeaponId::None) got = {e.gun, 0, ATT_FOUND, (u16)wdef(e.gun).mag, (u16)wdef(e.gun).reserve};
            WeaponSlot& mine = p.held(); h.gun = mine; e.gun = mine.id; mine = got; loadout_changed(p); s.emit({Ev::RoboBoot, (i16)pid, (i16)e.id, 1, e.pos});
        }
        return;
    }
    Interact& i = s.interacts[t];
    if (i.kind == Interact::Breaker) power_on(s, i.circuit, pid);
    else if (i.kind == Interact::Medicine) { p.health = PLAYER_HP; i.cooldown = MEDICINE_S; i.available = false; s.emit({Ev::Medkit, (i16)pid, 1, 0, i.pos}); }
    else if (i.kind == Interact::Vending) { p.drink_t = DRINK_S; i.cooldown = VENDING_S; i.available = false; s.emit({Ev::VendorUse, (i16)pid, (i16)t, 0, i.pos}); s.emit({Ev::Drink, (i16)pid, 0, 0, p.eye_pos()}); }
}
void use_host_tick(Sim& s, int pid, f32 dt) {
    PlayerHost& h = pv(s).ph[pid]; const int t = h.use_target; if (t < 0) return;
    if (!s.players[pid].can_fight() || !use_in_reach(s, pid, t, REACH_SLACK) || use_check(s, pid, t) != Deny::None || lies_there(s, t) != h.use_id) { h.use_target = -1; h.use_t = 0; return; }
    h.use_t += dt; if (h.use_t < use_hold_time(s, t) - .07f) return;                         // a hair early, so that letting go right on time never loses the work
    h.use_target = -1; h.use_t = 0; use_finish(s, pid, t);
}
} // namespace bf
