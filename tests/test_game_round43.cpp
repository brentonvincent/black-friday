// What somebody who had played alone to wave 43 asked for: guns that still do something there, a shotgun that reaches, people who stay down when a leg is gone, a second chance that gets dearer, and a match that begins later than at wave 1.
#include "test_game_sim_kit.h"
static const vec3 LANE{-20, 0, 20.9f}; constexpr f32 EAST = -PI * .5f, WEST = PI * .5f;      // 40 m with nothing in the way
static void quiet(Match& m) { m.to_fight(); for (Enemy& e : m.s.enemies) e = Enemy{}; empty_fight(m.s); m.s.wave.alive = 0; }
static void arm(Player& p, WeaponId id, u8 tier = 0) { WeaponSlot w{id, tier, 0}; w.mag = (u16)weapon_mag_size(w); w.reserve = (u16)weapon_reserve_max(w); p.weapons[p.cur] = w; loadout_changed(p); }
// Fires at the chest until the first one is dead. beside: somebody else stands so far next to him. Returns the shots; harm: what the first one did to him, side: and to the other one
static int shots_for(WeaponId id, EnemyType t, int wave, f32 range, bool sights, u8 tier, f32* harm = nullptr, f32 beside = 0, f32* side = nullptr) {
    Match m(5); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); arm(p, id, tier); m.run(1.2f); Enemy *e = m.foe(t, LANE + vec3{range, 0, 0}, WEST), *q = beside > 0 ? m.foe(t, LANE + vec3{range, 0, beside}, WEST) : nullptr; if (!e) return -1;
    const f32 k = enemy_hp_scale(t, wave, 1); e->hp = e->hp_max = edef(t).hp * k; e->armor = edef(t).armor * std::sqrt(k); if (q) q->hp = q->hp_max = 1e6f; const f32 full = e->hp + e->armor; int shots = 0; bool first = true;
    for (int i = 0; i < 60 * 60 && e->alive() && e->state != EState::Knocked; i++) {      /* a robot dog that has been knocked out lies there and can be won over: that is the end of it as an enemy */
        for (Enemy* x : {e, q}) if (x) { x->pos = LANE + vec3{range, 0, x == q ? beside : 0.f}; x->vel = {}; x->yaw = WEST; x->state = EState::Idle; x->flags = 0; } p.spawn_protect = 1; m.look_at(0, e->pos + vec3{0, edef(t).height * .68f, 0}); if (p.held().mag == 0) p.held().mag = (u16)weapon_mag_size(p.held()), p.chambered = true;
        m.cmd[0].down = sights ? BTN_ADS : 0u; if (i > 45 && i % 3 == 0 && std::fabs(p.recoil_p) < .5f * DEG) {      /* he waits until the gun has come down again */ m.cmd[0].pressed |= BTN_FIRE; m.cmd[0].down |= BTN_FIRE; } const u16 was = p.shot_seq; const f32 had = e->hp + e->armor, other = q ? q->hp + q->armor : 0; m.tick(); if (p.shot_seq != was) { shots++; if (first) { first = false; if (harm) *harm = had - std::max(0.f, e->hp) - e->armor; if (side && q) *side = other - q->hp - q->armor; } }
    }
    (void)full; return e->alive() && e->state != EState::Knocked ? 999 : shots;
}
static void health() {
    for (int w = 20; w < 100; w++) for (int t = 0; t < (int)EnemyType::COUNT; t++) { const f32 a = enemy_hp_scale((EnemyType)t, w, 1); CHECK(a <= 1.8001f && a >= 1.2999f, "wave %d, %s: %.2f", w, edef((EnemyType)t).name, a); if (w >= 30) CHECK(a == enemy_hp_scale((EnemyType)t, 30, 1), "nobody gets tougher after wave 30"); }
    for (int w = 1; w < 60; w++) for (int t = 0; t < (int)EnemyType::COUNT; t++) CHECK(enemy_hp_scale((EnemyType)t, w + 1, 1) >= enemy_hp_scale((EnemyType)t, w, 1) - 1e-5f, "never easier than the wave before");
    std::printf("  body shots at 12 m:           "); for (EnemyType t : {EnemyType::Assault, EnemyType::Specialist, EnemyType::Heavy}) std::printf("  %-24s", edef(t).name); std::printf("\n");
    for (WeaponId id : {WeaponId::ExpressLane, WeaponId::AssemblyRequired, WeaponId::BulkBuy, WeaponId::NightShift, WeaponId::OldStock, WeaponId::Layaway}) {
        std::printf("  %-28s", weapon_kind(id)); int n[3][3]; int k = 0; for (EnemyType t : {EnemyType::Assault, EnemyType::Specialist, EnemyType::Heavy}) { n[k][0] = shots_for(id, t, 10, 12, true, 0); n[k][1] = shots_for(id, t, 43, 12, true, 0); n[k][2] = shots_for(id, t, 43, 12, true, 2); std::printf("  w10 %2d w43 %2d tuned %2d  ", n[k][0], n[k][1], n[k][2]); k++; } std::printf("\n");
        CHECK(n[0][1] <= n[0][0] + 2 && n[1][1] <= (n[1][0] * 14 + 9) / 10, "%s: a soldier takes about as many in wave 43 as in wave 10 (%d, %d)", weapon_kind(id), n[0][0], n[0][1]); CHECK(n[0][2] < n[0][0] || n[0][0] == 1, "%s: a tune-up is felt", weapon_kind(id)); CHECK(n[2][1] <= n[2][0] * 2, "%s: a machine gunner %d, %d", weapon_kind(id), n[2][0], n[2][1]);
    }
}
static void shotgun() {
    std::printf("  shells for a soldier in wave 43:"); for (int d : {5, 10, 15, 20, 30, 38}) std::printf("  %6d m", d); std::printf("\n");
    for (WeaponId id : {WeaponId::Doorbuster, WeaponId::TwoForOne, WeaponId::Stampede}) for (const bool sights : {true, false}) {
        std::printf("  %-22s %-8s", weapon_kind(id), sights ? "sights" : "hip"); int n[6], k = 0; f32 harm[6]; for (int d : {5, 10, 15, 20, 30, 38}) { n[k] = shots_for(id, EnemyType::Assault, 43, (f32)d, sights, 0, &harm[k]); std::printf("  %2d (%3.0f)", n[k], harm[k]); k++; } std::printf("\n");
        CHECK(n[0] == 1, "%s: one shell at 5 m, %d", weapon_kind(id), n[0]); CHECK(n[1] <= (sights ? 2 : 3), "%s at 10 m: %d", weapon_kind(id), n[1]); CHECK(n[3] <= 4, "%s at 20 m: %d", weapon_kind(id), n[3]); CHECK(n[4] <= 6, "%s at 30 m: %d", weapon_kind(id), n[4]); CHECK(n[5] < 12, "%s at 38 m: %d", weapon_kind(id), n[5]); for (int i = 1; i < 6; i++) CHECK(harm[i] <= harm[i - 1] + 6.f, "%s: weaker the farther away (%.0f after %.0f)", weapon_kind(id), harm[i], harm[i - 1]);
    }
    for (const f32 d : {6.f, 10.f, 15.f, 20.f}) { f32 one = 0, two = 0; shots_for(WeaponId::Doorbuster, EnemyType::Assault, 43, d, false, 0, &one, .8f, &two); std::printf("  one shell from the hip at %2.0f m: %.0f to the man in the middle, %.0f to the one beside him\n", d, one, two); CHECK(d < 8 || two > 25, "the man beside him gets %.0f at %.0f m", two, d); }
}
// One of them at 9 m from somebody who stands still for `seconds`: rounds fired and health lost, on his feet or with a leg gone
static void duel(EnemyType t, bool legless, int wave, f32 seconds, int& rounds, f32& lost) {
    Match m(21); quiet(m); m.strict = false; Sim& s = m.s; s.wave.number = wave; s.wave.to_spawn = 9; Player& p = s.players[0]; m.put(0, LANE, EAST); Enemy* e = m.foe(t, LANE + vec3{9, 0, 0}, WEST); m.run(.3f); if (legless) sim_hurt_enemy(s, *e, e->hp_max * .3f, HIT_LEG, e->pos + vec3{0, .4f, 0}, {1, 0, 0}, 0, WeaponId::AssemblyRequired, 0);
    const u16 shots = e->shot_seq; lost = 0; for (int k = 0; k < (int)(60 * seconds) && e->alive(); k++) { p.spawn_protect = 0; const f32 h = p.health; m.tick(); lost += std::max(0.f, h - p.health); p.health = PLAYER_HP; p.body.pos = LANE; p.body.vel = {}; } rounds = e->shot_seq - shots;
}
static void leg() {
    for (const int w : {4, 12, 40}) for (const EnemyType t : {EnemyType::Looter, EnemyType::Assault, EnemyType::Marksman}) { int a, b; f32 x, y; duel(t, false, w, 24, a, x); duel(t, true, w, 24, b, y); std::printf("  wave %2d, %-9s 24 s at 9 m: on his feet %3d rounds, %4.0f health; from the floor %3d rounds, %4.0f health\n", w, edef(t).name, a, x, b, y); CHECK(b > 8 && y > 0, "%s is still dangerous from the floor", edef(t).name); }
    for (const EnemyType t : {EnemyType::Looter, EnemyType::Assault, EnemyType::Riot, EnemyType::Marksman, EnemyType::Paratrooper}) {
        Match m(8); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); Enemy* e = m.foe(t, LANE + vec3{9, 0, 0}, WEST); m.run(.3f); const WeaponId had = e->gun; const int i = enemy_index(s, *e); const u16 id = e->id;
        sim_hurt_enemy(s, *e, e->hp_max * .3f, HIT_LEG, e->pos + vec3{0, .4f, 0}, {1, 0, 0}, 0, WeaponId::AssemblyRequired, 0); CHECK(e->state == EState::Fallen && lame(*e), "%s goes down", edef(t).name); m.run(LAME_AT_S + .2f); CHECK(e->alive() && lame(*e) && e->gun == WeaponId::StockingStuffer && e->state != EState::Fallen, "%s has his pistol out: %s", edef(t).name, wdef(e->gun).name);
        int guns = 0, shields = 0; for (const Pickup& q : s.pickups) { guns += q.kind == PickupKind::Gun; shields += q.kind == PickupKind::Shield; } CHECK(guns == 1 && shields == (t == EnemyType::Riot), "%s let go of what he carried: %d guns, %d shields (%s)", edef(t).name, guns, shields, wdef(had).name);
        const int kills = p.kills; const u16 shots = e->shot_seq; f32 low = 99, fast = 0, lost = 0; for (int k = 0; k < 60 * 14 && s.enemies[i].id == id && e->alive(); k++) { p.spawn_protect = 0; const f32 h = p.health; m.tick(); lost += std::max(0.f, h - p.health); p.health = PLAYER_HP; HitShape b[BODY_SHAPES]; const int n = enemy_body(*e, b); f32 top = 0; for (int q = 0; q < n; q++) top = std::max({top, b[q].a.y, b[q].b.y}); low = std::min(low, top); fast = std::max(fast, length(flat(e->vel))); CHECK(top < 1.f && e->state != EState::Stagger, "%s stays on the floor (%.2f m, state %d)", edef(t).name, top, (int)e->state); if (k == 200) sim_hurt_enemy(s, *e, e->hp_max * .05f, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, 0); }
        CHECK(e->shot_seq != shots, "%s shoots from there", edef(t).name); std::printf("  %-12s on the floor: %d rounds in 14 s, %.0f health lost by the player, %.2f m/s at most\n", edef(t).name, e->shot_seq - shots, lost, fast); CHECK(fast < 1.4f, "%s only crawls", edef(t).name);
        p.spawn_protect = 99; m.until([&] { return s.enemies[i].id != id || !e->alive(); }, 40); CHECK(p.kills == kills + 1, "%s bleeds to death, and it counts for whoever shot him", edef(t).name);
    }
    {   // somebody nobody sees: he drags himself along, slowly
        Match m(9); quiet(m); m.strict = false; Sim& s = m.s; m.put(0, LANE, EAST); Enemy* e = m.foe(EnemyType::Assault, LANE + vec3{17, 0, 0}, EAST); m.run(.2f); sim_hurt_enemy(s, *e, e->hp_max * .3f, HIT_LEG, e->pos, {1, 0, 0}, 0, WeaponId::AssemblyRequired, 0); m.run(1.5f); m.s.players[0].spawn_protect = 99; m.put(0, LANE + vec3{0, 0, -6.f}, EAST); const vec3 from = e->pos; m.run(5); CHECK(dist_xz(e->pos, from) < 3.2f, "crawled %.1f m in 5 s", dist_xz(e->pos, from));
    }
    for (const f32 view : {0.f, -.5f, -.9f}) {              // the knife reaches a man on the floor, whether one looks straight ahead or down at him
        Match m(11); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); Enemy* e = m.foe(EnemyType::Assault, LANE + vec3{6, 0, 0}, WEST); m.run(.2f); sim_hurt_enemy(s, *e, e->hp_max * .3f, HIT_LEG, e->pos + vec3{0, .4f, 0}, {1, 0, 0}, 0, WeaponId::AssemblyRequired, 0); m.run(LAME_AT_S + .3f); CHECK(e->alive() && lame(*e), "he lies there"); p.spawn_protect = 99;
        const f32 hp = e->hp; const u16 id = e->id; const int i = enemy_index(s, *e); m.put(0, e->pos - vec3{1.35f, 0, 0}, EAST); m.cmd[0].pitch = view; m.run(.1f); m.press(0, BTN_MELEE); m.run(.1f); m.cmd[0].down = 0; m.run(.9f); const bool gone = s.enemies[i].id != id || !e->alive(); CHECK(gone || e->hp < hp - 60, "the knife with the view %.1f down: %.0f of %.0f health left", (f64)view, (f64)e->hp, (f64)hp); std::printf("  the knife on a man on the floor, view %.1f: %s\n", (f64)view, gone ? "dead" : "hurt");
    }
    {   // the giants only stumble
        Match m(10); quiet(m); m.strict = false; Sim& s = m.s; m.put(0, LANE, EAST); Enemy* e = m.foe(EnemyType::Heavy, LANE + vec3{9, 0, 0}, WEST); m.run(.3f); sim_hurt_enemy(s, *e, e->hp_max * .3f, HIT_LEG, e->pos, {1, 0, 0}, 0, WeaponId::Layaway, 0); m.run(1); CHECK(e->alive() && !lame(*e), "a machine gunner stays on his feet");
    }
}
// Out in the lot with a helicopter over it: how long somebody has to fire at it who hardly ever misses, reloading included. Then the same in words for one who hits half of the time
static MapData store; static bool store_here() { static const bool ok = (vfs_init(BF_DEV_DATA_DIR, nullptr), map_load("store", store)); return ok; }
static f32 bring_down(WeaponId id, u8 tier, int wave, f32& hp, int& rounds, f32& away) {
    Match m(3, 1, store); quiet(m); m.strict = false; Sim& s = m.s; s.wave.number = wave; pv(s).def = wave_def(wave, 1); pv(s).def.spawns.clear(); Player& p = s.players[0]; m.put(0, {2.f, 0, 47.f}, 0); arm(p, id, tier); Enemy* e = vehicle_enter(s, EnemyType::AttackHeli, 1); if (!e) return -1; s.wave.total++; s.wave.alive++; hp = e->hp; rounds = 0; f32 t = 0, far = 0; int n = 0; bool began = false;
    for (int k = 0; k < 60 * 240 && e->alive(); k++) {
        p.health = PLAYER_HP; p.spawn_protect = 1; p.body.pos = {2.f, 0, 47.f}; p.body.vel = {}; const vec3 at = e->pos + vec3{0, 1.2f, 0}; m.look_at(0, at); m.cmd[0].pitch -= p.recoil_p; m.cmd[0].yaw -= p.recoil_y; const f32 d = dist(p.eye_pos(), at); const bool sees = d < 60 && sim_sight(s, p.eye_pos(), at); m.cmd[0].down = BTN_ADS; p.held().reserve = (u16)weapon_reserve_max(p.held());
        if (sees && k > 60 && (wdef(id).mode == FireMode::Auto || k % 3 == 0)) { m.cmd[0].pressed |= BTN_FIRE; m.cmd[0].down |= BTN_FIRE; } if (p.held().mag == 0) m.cmd[0].pressed |= BTN_RELOAD; const u16 was = p.shot_seq; m.tick(); if (p.shot_seq != was) { rounds++; began = true; far += d; n++; } if (began && sees) t += TICK;
    }
    away = n ? far / (f32)n : 0; return e->alive() ? 999 : t;
}
static void helicopter() {
    if (!store_here()) { std::puts("  no store here"); return; }
    for (const int w : {5, 20, 43}) for (const WeaponId id : {WeaponId::AssemblyRequired, WeaponId::BulkBuy, WeaponId::NightShift, WeaponId::Doorbuster, WeaponId::Layaway}) {
        f32 hp = 0, away = 0, t[2]; int n[2]; for (int k = 0; k < 2; k++) t[k] = bring_down(id, (u8)(k * 2), w, hp, n[k], away); std::printf("  wave %2d (%5.0f), %-14s from %2.0f m: %4.0f s and %3d rounds; with Tune-Up II %4.0f s and %3d rounds\n", w, hp, weapon_kind(id), away, t[0], n[0], t[1], n[1]);
        const bool main_gun = id == WeaponId::BulkBuy || id == WeaponId::NightShift; CHECK(t[1] < (main_gun ? 22 : 60) && t[1] < t[0], "wave %d, %s: %.0f s, tuned %.0f s", w, weapon_kind(id), t[0], t[1]); CHECK(n[1] < weapon_reserve_max({id}) + weapon_mag_size({id}), "wave %d, %s: %d rounds, he carries %d", w, weapon_kind(id), n[1], weapon_reserve_max({id}) + weapon_mag_size({id})); if (id == WeaponId::BulkBuy) CHECK(t[0] > 5.f, "not a toy: %.0f s", t[0]);
    }
}
// The one gun people save up for: what it does to everybody in wave 43, to a whole row at once and to a helicopter, and what it costs
static void raygun() {
    const WeaponDef& d = wdef(WeaponId::RayGun); CHECK(d.price == 30000 && d.beam(), "$%d", d.price); std::printf("  shots at 12 m in wave 43:"); for (const EnemyType t : {EnemyType::Looter, EnemyType::Assault, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Riot, EnemyType::Heavy, EnemyType::RoboDog, EnemyType::Juggernaut}) {
        const int n = shots_for(WeaponId::RayGun, t, 43, 12, true, 0), best = shots_for(WeaponId::Layaway, t, 43, 12, true, 0); std::printf("  %s %d (sniper rifle %d)", edef(t).name, n, best); CHECK(n > 0 && n <= (t == EnemyType::Juggernaut ? 40 : t == EnemyType::Heavy ? 8 : t == EnemyType::Riot || t == EnemyType::RoboDog ? 4 : 1), "%s: %d", edef(t).name, n); } std::printf("\n");
    {   // six in a row: one flash goes through all of them, a rifle's round does not
        for (const WeaponId id : {WeaponId::RayGun, WeaponId::AssemblyRequired}) { Match m(6); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); arm(p, id); m.run(1.2f); std::vector<Enemy*> row; for (int i = 0; i < 6; i++) row.push_back(m.foe(EnemyType::Assault, LANE + vec3{8.f + 3.f * (f32)i, 0, 0}, WEST)); for (Enemy* e : row) { const f32 k = enemy_hp_scale(e->type, 43, 1); e->hp = e->hp_max = edef(e->type).hp * k; }
            for (int i = 0; i < 90; i++) { int k = 0; for (Enemy* e : row) if (e->alive()) { e->pos = LANE + vec3{8.f + 3.f * (f32)k, 0, 0}; e->vel = {}; e->state = EState::Idle; k++; } else k++; p.spawn_protect = 1; m.look_at(0, LANE + vec3{23, 1.2f, 0}); m.cmd[0].down = BTN_ADS; if (i == 60) { m.cmd[0].pressed |= BTN_FIRE; m.cmd[0].down |= BTN_FIRE; } m.tick(); }
            int down = 0, hurt = 0; for (Enemy* e : row) { down += !e->alive(); hurt += !e->alive() || e->hp < e->hp_max; } std::printf("  one shot along a row of six: %s hits %d and kills %d\n", weapon_kind(id), hurt, down); if (id == WeaponId::RayGun) CHECK(down == 6, "only %d of six", down); else CHECK(down < 3, "a rifle kills %d", down); } }
    {   // rounds from the floor do not fit
        Match m(7); quiet(m); Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); arm(p, WeaponId::RayGun); p.weapons[1 - p.cur] = {}; p.held().reserve = 10; sim_drop_pickup(s, PickupKind::Ammo, LANE, 100); m.run(1.f); CHECK(p.held().reserve == 10, "ammo from the floor fills it: %d", p.held().reserve); }
    {   // the counter: it stands there from the first wave on, so that everybody knows what he saves for, and it is the dearest thing in the store
        const WeaponSlot g[2] = {{WeaponId::ImpulseBuy}, {}}; int seen = 0, most = 0; for (const ShopItem& q : shop_items(ShopKind::Gun, g, 0, 1)) { if (q.kind == ItemKind::Weapon && q.arg == (u16)WeaponId::RayGun) { seen = q.price; continue; } most = std::max(most, q.price); } CHECK(seen == 30000 && most < seen / 2, "$%d, the next one $%d", seen, most);
        for (int w = 1; w < 60; w++) if (start_money(w) >= d.price) { std::printf("  whoever begins in wave %d can buy it at once\n", w); break; } }
    if (!store_here()) return; f32 hp = 0, away = 0; int n = 0; const f32 t = bring_down(WeaponId::RayGun, 0, 43, hp, n, away); std::printf("  the helicopter in wave 43: %.0f s and %d rounds from %.0f m\n", t, n, away); CHECK(t < 12 && n <= d.mag + d.reserve, "%.0f s, %d rounds", t, n);
}
static void again() {
    CHECK(stand_kills(0) == 2 && stand_kills(1) == 2 && stand_kills(2) == 3 && stand_kills(3) == 4 && stand_kills(4) == 5 && stand_kills(9) == 5, "two the first time, then one more each time");
    Match m(11); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); m.foe(EnemyType::Heavy, LANE + vec3{16, 0, 0}, EAST);
    for (int time = 1; time <= 3; time++) {
        p.spawn_protect = 0; p.plate_hp = 0; p.plates = 0; sim_hurt_player(s, 0, 500, LANE + vec3{3, 0, 0}, 0); m.tick(); CHECK(p.stance == Stance::Downed && p.falls == time, "down for the %d. time: %d", time, p.falls); const int need = stand_kills(time); CHECK(need == time + 1, "%d kills", need);
        for (int k = 1; k <= need; k++) { Enemy* e = m.foe(EnemyType::Looter, LANE + vec3{5, 0, 0}, EAST); m.tick(); CHECK(p.stance == Stance::Downed, "not yet, after %d of %d", k - 1, need); sim_hurt_enemy(s, *e, 1e5f, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, 0); m.run(.2f); } CHECK(p.can_fight(), "up again after %d kills", need); m.run(1);
    }
    waves_begin_prep(s, 12, 20); CHECK(p.falls == 0, "a new wave, a new chance"); for (int w : {1, 10, 20, 43}) { const WeaponSlot g = stand_gun(w); CHECK(g.tier <= 1, "wave %d: the pistol on the floor is no better than one from the counter", w); const f32 one = weapon_damage(g, 8), life = edef(EnemyType::Assault).hp * enemy_hp_scale(w, 1); CHECK(life / one < 3.6f, "wave %d: %.1f hits", w, life / one); }
}
// On the floor with `left` seconds on the clock. Whoever has the medicine out, or a friend's hand on his shoulder, cannot run out of time any more.
static Player& on_the_floor(Match& m, f32 left, bool medicine) {
    quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE, EAST); m.foe(EnemyType::Heavy, LANE + vec3{16, 0, 0}, EAST); p.plate_hp = 0; p.plates = 0; p.spawn_protect = 0; sim_hurt_player(s, 0, 500, LANE + vec3{3, 0, 0}, 0); m.run(.5f); p.second_wind = medicine; p.bleed = left; CHECK(p.stance == Stance::Downed, "he lies on the floor"); return p;
}
static void medicine() {
    for (const f32 left : {4.f, 1.f, .05f}) {
        Match m(31); Player& p = on_the_floor(m, left, true); m.press(0, BTN_USE); f32 t = 0, low = left; while (p.stance == Stance::Downed && t < 6) { low = std::min(low, p.bleed); m.tick(); t += TICK; } CHECK(p.can_fight() && !p.second_wind, "with %.2f s left he gets up", left); CHECK(std::fabs(t - SECOND_WIND_S) < .15f, "after %.2f s", t); CHECK(low > left - .06f, "the clock stood still: %.2f of %.2f", low, left);
        std::printf("  %.2f s left, medicine out: up again after %.2f s, the clock stood at %.2f\n", left, t, low);
    }
    {   // he lets go half-way: the clock goes on from where it was, and the next try begins from the front
        Match m(32); Player& p = on_the_floor(m, 2.f, true); m.press(0, BTN_USE); m.run(1.5f); CHECK(p.bleed > 1.9f, "stands still: %.2f", p.bleed); m.cmd[0].down = 0; m.run(1.f); CHECK(p.bleed > .9f && p.bleed < 1.1f && p.stance == Stance::Downed, "goes on after he let go: %.2f", p.bleed); m.press(0, BTN_USE); m.run(SECOND_WIND_S - .2f); CHECK(p.stance == Stance::Downed && p.bleed > .85f, "from the front: %.2f", p.bleed); m.run(.4f); CHECK(p.can_fight(), "and up");
    }
    {   // without medicine the key does nothing, and at the end he is gone
        Match m(33); Player& p = on_the_floor(m, 1.f, false); m.press(0, BTN_USE); m.run(1.1f); CHECK(p.stance == Stance::Downed, "a last breath"); m.run(LAST_BREATH_S + .1f); CHECK(p.stance == Stance::Dead, "nothing stops the clock without it"); }
    {   // somebody on another PC who says for ever that he is at it
        Match m(34); Player& p = on_the_floor(m, 1.f, true); m.press(0, BTN_USE); int n = 0; for (; n < 60 * 9 && p.stance == Stance::Downed; n++) { m.tick(); p.use_t = .1f; } CHECK(p.stance == Stance::Dead && n > 60 * 4 && n < 60 * 7, "pretending helps for a moment only: %.1f s", n / 60.f); }
    {   // a friend
        Match m(35, 2); Player& p = on_the_floor(m, .05f, false); m.put(1, LANE + vec3{1.2f, 0, 0}, WEST, -.8f); p.bleed = .05f; pv(m.s).ph[0].over_t = 0; m.press(1, BTN_USE); f32 t = 0; while (p.stance == Stance::Downed && t < 6) { m.tick(); t += TICK; } CHECK(p.can_fight() && std::fabs(t - REVIVE_S) < .2f, "a friend gets him up in %.2f s with .05 s left", t); }
}
static void later() {
    CHECK(start_open(1, 0) && start_open(6, 0) && start_open(11, 0) && !start_open(16, 0) && !start_open(5, 90) && !start_open(12, 90) && start_open(16, 15) && start_open(41, 40) && !start_open(46, 40) && !start_open(0, 9) && !start_open(-4, 9), "which waves"); CHECK(start_last(0) == 11 && start_last(14) == 11 && start_last(15) == 16 && start_last(40) == 41 && start_last(43) == 41 && start_last(45) == 46, "the latest one: %d %d %d", start_last(0), start_last(40), start_last(45));
    int before = 0; for (int w = 1; w <= 61; w += START_STEP) { i64 earned = 0; for (int k = 1; k < w; k++) { const WaveDef d = wave_def(k, 1); earned += d.clear_bonus; for (const WaveSpawn& q : d.spawns) earned += q.count * edef(q.type).reward_body; } const int have = start_money(w); std::printf("  wave %2d: $%6d in his pocket, $%6lld would have been earned on the way\n", w, have, (long long)earned); CHECK(have > before && (w == 1 ? have == START_MONEY : have < earned * 7 / 10 && have > earned / 6), "wave %d: %d of %lld", w, have, (long long)earned); before = have; }
    for (const int w : {1, 6, 21, 41}) { Match m(12, 2, arena(), false); m.s.first_wave = w; sim_start(m.s); CHECK(m.s.wave.number == w && m.s.wave.phase == Phase::Prep, "begins with wave %d: %d", w, m.s.wave.number); CHECK(std::fabs(m.s.wave.timer - (w == 1 ? PREP_FIRST_S : PREP_LATE_S)) < .1f, "%.0f s to shop", m.s.wave.timer); for (int i = 0; i < 2; i++) CHECK(m.s.players[i].money == start_money(w), "player %d has $%d", i, m.s.players[i].money); m.run(1); m.to_fight(); CHECK(m.s.wave.phase == Phase::Fight && m.s.wave.total > 0, "and it starts"); const int late = sim_add_player(m.s, "Late"); CHECK(m.s.players[late].money >= start_money(w) / 2, "somebody who comes later has $%d", m.s.players[late].money); }
}
// Who is on the map of the players: whoever is in sight or makes a noise nearby, wherever they look. Who waits without a sound behind their back is not.
static void heard() {
    struct { const char* what; EnemyType t; f32 behind, speed; u8 flags; bool shown; } T[] = {{"runs, 25 m behind", EnemyType::Assault, 25, 4, 0, true}, {"walks, 38 m behind", EnemyType::Looter, 38, 1.4f, 0, true}, {"stands, 25 m behind", EnemyType::Assault, 25, 0, 0, false}, {"a robot dog, 30 m behind", EnemyType::RoboDog, 30, 6, 0, true}, {"stands in sight, 25 m ahead", EnemyType::Marksman, -14, 0, 0, true}};
    for (const auto& q : T) for (const bool floor : {false, true}) {
        Match m(41); quiet(m); m.strict = false; Sim& s = m.s; Player& p = s.players[0]; m.put(0, LANE + vec3{q.behind > 0 ? 39.5f : 0.f, 0, 0}, EAST); if (floor) { p.plate_hp = 0; p.plates = 0; p.spawn_protect = 0; sim_hurt_player(s, 0, 500, LANE, 0); m.run(.2f); } const vec3 at = p.body.pos - vec3{q.behind, 0, 0}; Enemy* e = m.foe(q.t, at, WEST); std::vector<Enemy*> rest; for (int i = 0; i < 5; i++) rest.push_back(m.foe(EnemyType::Looter, LANE + vec3{2.f * (f32)i, 0, 0}, WEST));      /* the last three of a wave are always on the map */ if (!e) { CHECK(false, "no room"); continue; } const u16 id = e->id; int on = 0;
        for (int i = 0; i < 90; i++) { p.spawn_protect = 1; p.bleed = 40; if (!floor) p.health = PLAYER_HP; m.tick(); if (e->id != id) break; for (Enemy* r : rest) if (r) { r->state = EState::Idle; r->vel = {}; } e->pos = at; e->state = EState::Idle; e->vel = {0, 0, q.speed}; e->flags = (u8)((e->flags & EF_SEEN) | q.flags); on += (e->flags & EF_SEEN) != 0; if (i == 30) on = 0; }
        CHECK(q.shown ? on > 50 : on == 0, "%s%s: on the map for %d of 59 ticks", q.what, floor ? ", you on the floor" : "", on); if (!floor) std::printf("  %-30s %s\n", q.what, on > 30 ? "on the map" : "not on the map");
    }
}
int main(int argc, char** argv) {
    struct { const char* name; void (*run)(); } T[] = {{"heard", heard}, {"health", health}, {"shotgun", shotgun}, {"leg", leg}, {"helicopter", helicopter}, {"raygun", raygun}, {"again", again}, {"medicine", medicine}, {"later", later}};
    for (auto& t : T) if (argc < 2 || !std::strcmp(argv[1], t.name)) { std::printf("%s\n", t.name); t.run(); }
    return finish("round 43");
}
