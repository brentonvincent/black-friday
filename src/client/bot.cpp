#include "client/bot.h"
#include "game/falls.h"
namespace bf {
static bool shielded(const Enemy& e, vec3 from) { return (e.flags & EF_SHIELD_UP) && dot(dir_from_yaw_pitch(e.yaw, 0), normalize(vec3{from.x - e.pos.x, 0, from.z - e.pos.z})) > .3f; }     // a riot shield leaves only the feet open
static bool behind(const Enemy& e, vec3 at) { return dot(normalize(vec3{at.x - e.pos.x, 0, at.z - e.pos.z}), dir_from_yaw_pitch(e.yaw, 0)) < -.45f; }
// The nearest place on foot from where the grill of a tank can be hit.
static vec3 back_of(const Sim& s, const Player& p, const Enemy& e) {
    vec3 best = e.pos; f32 least = 1e9f; if (!s.nav) return best;
    for (int k = 0; k < 60; k++) {
        const f32 a = e.yaw + ((f32)(k % 12) - 5.5f) * .17f, r = 5.5f + 2.f * (f32)(k / 12); const vec3 q = vec3{e.pos.x, 0, e.pos.z} + vec3{std::sin(a), 0, std::cos(a)} * r; if (!behind(e, q) || !s.nav->walkable(q, .4f)) continue;
        if (const f32 cost = dist_xz(q, p.body.pos) + .5f * std::fabs(r - 8.f); cost < least) { least = cost; best = q; }
    }
    return best;
}
static vec3 chest(const Enemy& e) { if (e.type == EnemyType::Tank) return e.pos + vec3{0, 1.25f, 0} - dir_from_yaw_pitch(e.yaw, 0) * 2.8f; return e.pos + vec3{0, edef(e.type).height * (e.type == EnemyType::Dog || is_machine(e.type) ? .55f : .70f), 0}; }
static bool aim_at(Bot& b, vec3 eye, vec3 at, f32 speed, f32 dt, f32& error) {
    b.at = at; b.looks = true;
    vec3 d = at - eye; f32 wy = wrap_pi(yaw_from_dir(d) - b.yaw), wp = pitch_from_dir(d) - b.pitch; error = std::sqrt(wy * wy + wp * wp); f32 step = speed * dt, take = std::min(1.f, 14.f * dt);
    b.yaw = wrap_pi(b.yaw + clampf(wy * take, -step, step)); b.pitch = clampf(b.pitch + clampf(wp * take, -step, step), -1.4f, 1.4f); return error < .02f;
}
// Walks along a nav path toward `to`. Returns true when close enough.
static bool walk_to(Bot& b, const Sim& s, const Player& p, vec3 to, f32 near_m, f32 dt, vec3& move) {
    if (dist_xz(p.body.pos, to) < near_m && std::fabs(p.body.pos.y - to.y) < 1.5f) { b.path.clear(); return true; }
    b.path_t -= dt; if (b.path_t <= 0 || b.path.empty()) {
        b.path_t = 1.2f; b.path.clear(); if (s.nav) { vec3 goal = s.nav->nearest(to, .4f), from = s.nav->nearest(p.body.pos, .3f); s.nav->path(from, goal, .4f, b.path); }
        f32 l = 0; vec3 q = p.body.pos; for (const vec3& w : b.path) { l += dist(q, w); q = w; } b.climb.choose(s, p, to, b.path.empty() ? 60.f : l, b.rng);
    }
    while (!b.path.empty() && dist_xz(p.body.pos, b.path.front()) < .45f) b.path.erase(b.path.begin());
    vec3 next = b.path.empty() ? to : b.path.front(); move = normalize(vec3{next.x - p.body.pos.x, 0, next.z - p.body.pos.z}); return false;
}

PlayerCmd bot_think(Bot& b, const Sim& s, int me, f32 dt) {
    PlayerCmd c; const Player& p = s.players[me]; if (!p.alive()) return c;
    if (fall_gone(s, me) > 0) { b.path.clear(); b.path_t = 0; b.climb.ladder = -1; b.held = 0; c.yaw = b.yaw; c.pitch = b.pitch; return c; }      // he falls: nothing to do
    vec3 eye = p.eye_pos(), move{}; f32 best = 1e9f, error = 9; const Enemy* seen = nullptr; const Enemy* nearest = nullptr; f32 near_d = 1e9f;
    const Enemy* tank = nullptr; int others = 0; for (const Enemy& e : s.enemies) if (e.hostile()) { if (e.type == EnemyType::Tank) tank = &e; else others++; }
    for (const Enemy& e : s.enemies) if (e.hostile()) {
        f32 d = dist(e.pos, p.body.pos); if (d < near_d) { near_d = d; nearest = &e; } if (e.type == EnemyType::Tank && p.stance != Stance::Downed && !behind(e, p.body.pos)) continue;
        f32 score = d - (e.id == b.target ? 4.f : 0.f); if (d < 75.f && score < best && sim_sight(s, eye, chest(e))) { best = score; seen = &e; }
    }
    auto press = [&](u32 button) { c.down |= button; c.pressed |= button; };
    if (seen && seen->id != b.target) { b.target = seen->id; b.see_t = 0; } if (!seen) b.target = 0;
    const WeaponSlot& gun = p.held(); const WeaponDef& w = wdef(gun.id); bool ready = p.act == Act::None || p.act == Act::Fire;
    b.strafe_t -= dt; if (b.strafe_t <= 0) { b.strafe_t = b.rng.range(.5f, 1.6f); b.strafe = b.rng.chance(.5f) ? 1.f : -1.f; }
    if (b.climb.busy() && ((seen && !b.climb.on(p)) || b.mode != Bot::Fight)) b.climb.ladder = -1;            // somebody is there: first the fight
    const bool climbs = b.climb.busy(); if (b.climb.go(s, p, b.yaw, dt)) {      // over a ladder
        c.down |= b.climb.keys; c.pressed |= b.climb.keys & ~b.held; if (b.climb.act == Climber::Walk) { walk_to(b, s, p, b.climb.goal, .5f, dt, move); aim_at(b, eye, eye + move * 4.f, 5.f, dt, error); } else { move = b.climb.push; aim_at(b, eye, eye + b.climb.look * 4.f + vec3{0, b.climb.tilt * 4.f, 0}, 7.f, dt, error); }
        if (b.climb.act == Climber::Stick) c.move_y = b.climb.stick; else if (length2(move) > .01f) { const vec3 f = dir_from_yaw_pitch(b.yaw, 0); move = normalize(move); c.move_x = dot(move, vec3{-f.z, 0, f.x}); c.move_y = dot(move, f); }
        b.held = c.down; b.last_pos = p.body.pos; b.trigger = false; c.yaw = b.yaw; c.pitch = b.pitch; return c;
    }
    b.held = 0; if (climbs) { b.path.clear(); b.path_t = 0; }                // the old way ended at the ladder

    // Errands: a dead breaker first, then what the shopping list says. Everything goes through the same shop lists a person sees.
    const bool dry = gun.mag == 0 && gun.reserve == 0 && (p.weapons[p.cur ^ 1].id == WeaponId::None || p.weapons[p.cur ^ 1].mag + p.weapons[p.cur ^ 1].reserve == 0), prep = s.wave.phase == Phase::Prep && s.wave.timer > 3.f;
    b.dry_t = dry ? b.dry_t + dt : 0; bool big = false; if (prep) for (const WaveSpawn& q : wave_def(s.wave.number, 1).spawns) big |= is_vehicle(q.type);
    const Interact* job = nullptr; ShopItem deal{}; ShopKind deal_shop{}; f32 job_d = 1e9f; b.wait_t = std::max(0.f, b.wait_t - dt);
    if (b.mode == Bot::Fight && p.stance != Stance::Downed) for (const Interact& i : s.interacts) {
        f32 d = dist_xz(i.pos, p.body.pos); ShopKind k; if (i.kind == Interact::Breaker) { if (i.circuit < CIRCUITS && !(tank && others < 3) /* it would put the lights out again */ && !sim_power_cut(s) && s.circuits[i.circuit].state == CircuitState::Off && d - 100.f < job_d) { job_d = d - 100.f; job = &i; } continue; }
        if (!i.available || b.wait_t > 0 || !(prep || dry) || !interact_shop(i, k)) continue;
        for (const ShopItem& q : shop_items(k, p.weapons, p.cur, s.wave.number, s.wave.flash_sale)) {
            f32 worth = 0; bool rifle = false; for (auto& x : p.weapons) rifle |= x.id == WeaponId::AssemblyRequired || x.id == WeaponId::NightShift || x.id == WeaponId::BulkBuy; if (q.price > p.money || q.price <= 0) continue;
            if (q.kind == ItemKind::AmmoAll && gun.reserve < weapon_reserve_max(gun) * 2 / 5) worth = 90; else if (!prep) continue;
            else if (q.kind == ItemKind::Weapon && !rifle && q.arg == (u16)WeaponId::AssemblyRequired) worth = 70; else if (q.kind == ItemKind::Plate && p.plate_hp < PLATE_HP * 1.5f) worth = 45; else if (q.kind == ItemKind::Frag && p.frags < std::min(big ? MAX_FRAGS : 2, s.caps.of(Cap::Frags))) worth = 30; else if (q.kind == ItemKind::Medkit && !p.medkits && p.money > 2 * q.price) worth = 28; else if (q.kind == ItemKind::TuneUp && rifle && p.money > 2 * q.price) worth = 35;
            if (worth > 0 && d - worth < job_d) { job_d = d - worth; job = &i; deal = q; deal_shop = k; }
        }
    }
    auto useful = [&](PickupKind k) { switch (k) { case PickupKind::Ammo: return dry || gun.reserve < weapon_reserve_max(gun); case PickupKind::Cash: return !dry; case PickupKind::Plate: return !dry && p.plate_hp < PLATE_HP * MAX_PLATES; case PickupKind::Medicine: return p.health < 60.f; default: return false; } };
    auto feeds = [&](const WeaponSlot& g) { for (const WeaponSlot& w : p.weapons) if (w.id == g.id) return sim_gun_is_ammo(g) && w.reserve < weapon_reserve_max(w); return false; };        // the same gun as one of mine: ammo
    const Pickup* loot = nullptr; f32 loot_d = 14.f; for (const Pickup& q : s.pickups) if ((useful(q.kind) || (q.kind == PickupKind::Gun && feeds(q.gun))) && q.id != b.skip) if (f32 d = dist_xz(q.pos, p.body.pos) + (std::fabs(q.pos.y - p.body.pos.y) > 1.5f ? 9.f : 0.f); d < loot_d) { loot_d = d; loot = &q; }
    b.loot_t = loot && loot->id == b.loot ? b.loot_t + dt : 0; if (loot) { b.loot = loot->id; if (b.loot_t > 9.f) { b.skip = loot->id; loot = nullptr; } }                 // out of reach: leave it
    auto errand = [&] {                                     // walk to the job and do it
        if (!walk_to(b, s, p, job->pos + dir_from_yaw_pitch(job->yaw, 0) * .9f, .7f, dt, move)) { aim_at(b, eye, eye + move * 4.f, 5.f, dt, error); return; }
        aim_at(b, eye, job->pos + vec3{0, job->pos.y > .5f ? 0.f : 1.1f, 0}, 7.f, dt, error); if (job->kind == Interact::Breaker) { if (p.use_target < 0 && p.act == Act::None) press(BTN_USE); else c.down |= BTN_USE; return; }
        if (error < .2f) { Request r; r.kind = Request::Buy; r.shop = (u8)deal_shop; r.item_kind = (u8)deal.kind; r.arg = deal.arg; r.target = (i16)(job - s.interacts.data()); b.wants.push_back(r); b.wait_t = .5f; }
    };
    if (p.stance == Stance::Downed && sim_use_target(s, me) == 2000 + me) c.down |= BTN_USE;                  // Second Wind

    if (seen) {                                             // fight: turn, wait for the sights to settle, short bursts
        b.see_t += dt; f32 d = dist(seen->pos, p.body.pos); const bool low = shielded(*seen, eye) && !dry; aim_at(b, eye, low ? seen->pos + vec3{0, .22f, 0} : chest(*seen), 9.f, dt, error);
        if (d > 7.f && w.mode != FireMode::Melee) c.down |= BTN_ADS;
        f32 allow = std::max(.012f, (low ? .15f : seen == tank ? .5f : edef(seen->type).radius * .8f) / std::max(1.f, d)); b.burst_t -= dt; if (b.burst_t < -.25f) b.burst_t = b.rng.range(.25f, .6f);
        if (b.see_t > .16f && error < allow && ready && gun.mag > 0) {
            if (w.mode == FireMode::Auto) { if (b.burst_t > 0 || d < 9.f) c.down |= BTN_FIRE; } else if (p.next_shot <= 0 && !b.trigger) { press(BTN_FIRE); }
        }
        if (w.mode == FireMode::Melee && d < 1.6f) press(BTN_MELEE);
        int crowd = 0; for (const Enemy& e : s.enemies) crowd += e.hostile() && dist(e.pos, seen->pos) < 4.f; if (b.frag_t > 0) { b.frag_t -= dt; if (b.frag_t > 0) c.down |= BTN_FRAG; } else if ((crowd > 2 || seen == tank || (low && crowd > 1)) && p.frags && d > 8.f && d < 20.f && error < .1f && p.act == Act::None) { b.frag_t = .7f; press(BTN_FRAG); }
        vec3 to = normalize(vec3{seen->pos.x - p.body.pos.x, 0, seen->pos.z - p.body.pos.z}), side{-to.z, 0, to.x}; const bool knife = dry && !seen->rope_y;
        if (b.mode == Bot::Fight && knife && loot) walk_to(b, s, p, loot->pos, .2f, dt, move);                       // no rounds left: run for some, buy some, or use the knife
        else if (b.mode == Bot::Fight && knife && job && b.dry_t < 45.f) errand();
        else if (b.mode == Bot::Fight && knife) { if (d < 1.9f) { if (error < .4f && p.act == Act::None) press(BTN_MELEE); } else walk_to(b, s, p, seen->pos, 1.2f, dt, move); }
        else if (b.mode == Bot::Fight) { move = side * (b.strafe * .8f) + to * (d < 6.f ? -1.f : d > 22.f ? .8f : 0.f); vec3 probe = p.body.pos + normalize(move) * .9f; if (s.nav && (!s.nav->walkable(probe, .3f) || std::fabs(s.nav->floor_y(probe) - p.body.pos.y) > 1.f)) { b.strafe = -b.strafe; move = side * (b.strafe * .8f); } }
    } else if (b.mode == Bot::Fight) {
        b.frag_t = 0;
        if (job && !(loot && job->kind != Interact::Breaker && loot_d < 6.f)) errand();
        else if (loot) { walk_to(b, s, p, loot->pos, .2f, dt, move); aim_at(b, eye, eye + move * 4.f, 5.f, dt, error); }
        else if (nearest && s.wave.phase == Phase::Fight && !walk_to(b, s, p, tank && others < 3 ? back_of(s, p, *tank) : nearest->pos, tank && others < 3 ? .8f : dry ? 1.2f : 3.f, dt, move)) aim_at(b, eye, eye + move * 5.f + vec3{0, .1f, 0}, 5.f, dt, error);
    }
    if (gun.reserve > 0 && w.mag > 0 && ready && (gun.mag == 0 || (!seen && gun.mag < weapon_mag_size(gun) * .6f))) press(BTN_RELOAD);
    if (gun.mag == 0 && gun.reserve == 0 && p.stance != Stance::Downed && p.act == Act::None && p.weapons[p.cur ^ 1].id != WeaponId::None && p.weapons[p.cur ^ 1].mag + p.weapons[p.cur ^ 1].reserve > 0) press(p.cur ? BTN_WEAPON_1 : BTN_WEAPON_2);
    if (p.health < 40.f && p.medkits > 0 && p.act == Act::None && !seen) press(BTN_MEDKIT);

    if (length2(move) > .01f) {                             // world direction -> stick, jump when something low is in the way
        vec3 f{-std::sin(b.yaw), 0, -std::cos(b.yaw)}, r{std::cos(b.yaw), 0, -std::sin(b.yaw)}; move = normalize(move); c.move_x = dot(move, r); c.move_y = dot(move, f);
        if (!seen && c.move_y > .85f) c.down |= BTN_SPRINT;
        b.stuck_t = dist_xz(p.body.pos, b.last_pos) < 1.2f * dt ? b.stuck_t + dt : 0; if (b.stuck_t > .4f) { if (falls_on(s) ? drop_ahead(s, p.body.pos, move, 2.2f) >= 2.2f : p.body.pos.y < 2.5f || b.strafe > 0) press(BTN_JUMP); b.stuck_t = 0; b.path_t = 0; b.strafe = -b.strafe; }
    }
    b.last_pos = p.body.pos; b.trigger = (c.down & BTN_FIRE) != 0; c.yaw = b.yaw; c.pitch = b.pitch; return c;
}
} // namespace bf
