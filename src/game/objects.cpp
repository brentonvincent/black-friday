// Black Friday - things that fly, roll, lie around and blow up: frags, bolts, shells, shopping carts, claymores, loot, smoke. Host only, except carts_to_world() and the set-up.
#include "game/rules.h"
#include "game/falls.h"
#include "phys/accel.h"
namespace bf {
namespace {
constexpr f32 PICK_RADIUS = 1.1f, CLAY_REACH = 4.f /* it goes off when somebody comes this close in front of it; its blast goes on to CLAY_REACH_M */, SMOKE_S = 16.f, SMOKE_R = 4.2f;
f32 floor_below(const Sim& s, vec3 p, f32 far = 12.f) { const RayHit h = s.world.ray(p, {0, -1, 0}, far, COL_BLOCKS_MOVE); return h.hit ? h.pos.y : p.y; }
int fresh_id(Sim& s) { if (!s.next_id) s.next_id = 1; return s.next_id++; }
bool light_enemy(EnemyType t) { return t != EnemyType::Heavy && t != EnemyType::Riot && t != EnemyType::Juggernaut && t != EnemyType::RoboDog && t != EnemyType::Sentry && !is_vehicle(t); }
void drop_projectile(Sim& s, int i) { s.projectiles[i] = Projectile{}; pv(s).stuck_off[i] = {}; }
}
f32 blast_damage(const Sim& s, Boom k) { return BLASTS[(int)k].damage * std::max(1.f, std::pow(enemy_hp_scale(std::max(1, s.wave.number), std::max(1, player_count(s))), .7f)); }      // explosives keep up with the enemies, but not all the way

// ---- set-up ----
void objects_init(Sim& s) {
    SimPriv& v = pv(s); v.spots.clear(); int n = 0;
    for (const Marker* m : s.map->find("cart_spawn")) if (n < MAX_CARTS) {
        Cart& c = s.carts[n]; c = Cart{}; c.active = true; c.body.pos = m->pos; c.body.yaw = m->yaw; c.body.user = cart_tag(n); c.cargo = (u8)(mix_hash((u32)v.seed, (u32)n) % 6); v.ch[n] = {}; v.ch[n].home = m->pos; v.ch[n].home_yaw = m->yaw; n++;
    }
    for (const char* kind : {"drink_spawn", "battery_spawn"}) for (const Marker* m : s.map->find(kind)) v.spots.push_back({PickupKind::Drink, m->pos, 0, 0});     // flashlights need no batteries, so those places hold drinks too
}
void objects_prep(Sim& s) {                                                                 // between waves the store is tidied up a little: wrecked carts and used-up drinks come back
    SimPriv& v = pv(s);
    for (int i = 0; i < MAX_CARTS; i++) if (auto& h = v.ch[i]; !s.carts[i].active && h.gone_t > 0) { Cart& c = s.carts[i]; c = Cart{}; c.active = true; c.body.pos = h.home; c.body.yaw = h.home_yaw; c.body.user = cart_tag(i); c.cargo = (u8)s.rng.irange(0, 5); h.gone_t = 0; }
    for (Spot& q : v.spots) q.t = 0;
}
void carts_to_world(Sim& s) {                                                               // everything solid that moves: carts and closed doors
    s.world.dynamics.clear(); for (int i = 0; i < MAX_CARTS; i++) if (s.carts[i].active) { s.carts[i].body.user = cart_tag(i); s.world.dynamics.push_back(cart_box(s.carts[i].body)); }
    doors_to_world(s); wrecks_to_world(s);
}

// ---- explosions ----
// Damage falls off with distance and with what stands in between. The thrower takes a share, teammates never do. `way`: a claymore blows forward only, CLAY_WEDGE to each side; behind it nothing happens beyond an arm's length.
void sim_explode(Sim& s, vec3 pos, f32 radius, f32 damage, int pid, u8 kind, vec3 way) {
    if (!s.host || !finite(pos) || !(radius > 0)) return;
    const bool wedge = length2(way) > .01f; const vec3 ahead = wedge ? normalize(flat(way)) : vec3{}; auto spared = [&](vec3 p) { const vec3 d = flat(p - pos); const f32 l = length(d); return wedge && l > .8f && dot(d, ahead) < l * std::cos(CLAY_WEDGE); };
    const bool bomb = kind == (u8)Boom::Bomber || kind == (u8)Boom::Dive, all = pid < 0 || bomb; s.emit({Ev::Explosion, (i16)(bomb ? -1 : pid), -1, kind, pos, ahead, radius});      // all: it is not aimed by one of us and spares nobody. Of a Bomber's charge pid is only paid for it
    const BlastDef& b = BLASTS[std::min<int>(kind, (int)std::size(BLASTS) - 1)];
    const vec3 from = pos + vec3{0, .12f, 0}; auto falloff = [&](f32 d) { return d >= radius ? 0.f : 1.f - .88f * std::pow(sat((d - .6f) / std::max(.1f, radius - .6f)), .85f); };
    auto exposed = [&](vec3 feet, f32 h) { f32 open = 0; for (const f32 k : {.25f, .55f, .9f}) { const vec3 to = feet + vec3{0, h * k, 0}, d = to - from; const f32 l = length(d); if (l < .3f) { open += 1; continue; } const RayHit r = s.world.ray(from, d / l, l - .02f, COL_BLOCKS_BULLETS); open += !r.hit ? 1.f : (r.flags & COL_THIN) ? .45f : 0.f; } return open / 3.f; };
    for (Enemy& e : s.enemies) {
        if (!e.alive() || e.state == EState::Knocked || (e.team == TEAM_PLAYERS && !all && (e.type != EnemyType::RoboDog || kind == (u8)Boom::Sentry)) || spared(e.pos)) continue;
        const EnemyDef& d = edef(e.type); const vec3 feet = e.pos + vec3{0, e.rope_y, 0}, c = feet + vec3{0, d.height * .5f, 0}; const f32 l = e.type == EnemyType::Tank ? tank_far(e, from) : std::max(0.f, dist(c, from) - d.radius), k = falloff(l); if (k <= 0) continue;
        const bool ours = bomb && e.team == TEAM_PLAYERS; const f32 open = exposed(feet, d.height); f32 dmg = (ours ? b.damage * b.self * (e.type == EnemyType::RoboDog ? .55f : 1.f) /* a blast counts three times for a dog */ : damage) * k * open; const vec3 dir = normalize(c - from); if ((e.flags & EF_SHIELD_UP) && dot(forward_of(e.yaw), flat(dir)) < -.4f) dmg *= .45f;       // hiding behind the shield helps
        if (open > 0) shove_enemy(s, e, normalize(flat(l > .05f ? dir : e.pos - pos)) * (7.f * std::sqrt(k) * open), pid);      // on maps with edges a blast throws him off his feet
        if (dmg > 1.f) hurt_enemy(s, e, dmg, HIT_BODY, c, dir, ours ? -1 : pid, WeaponId::None, Hurt::Blast, false);
    }
    for (int i = 0; i < SIM_PLAYERS; i++) { const Player& p = s.players[i]; if (!p.alive() || (!all && pid != i) || spared(p.body.pos)) continue; const f32 k = falloff(std::max(0.f, dist(p.body.pos + vec3{0, p.body.height * .5f, 0}, from) - .3f)), dmg = (pid >= 0 || bomb ? b.damage * b.self : damage) * k; if (dmg > 0) if (const f32 hit = dmg * exposed(p.body.pos, p.body.height); hit > 1.f) sim_hurt_player(s, i, hit, pos, -1); }
    for (int i = 0; i < MAX_CARTS; i++) if (Cart& c = s.carts[i]; c.active && !spared(c.body.pos)) if (const f32 k = falloff(dist(c.body.pos + vec3{0, .5f, 0}, from)); k > 0) {
        cart_impulse(c.body, c.body.pos + vec3{s.rng.range(-.2f, .2f), 0, s.rng.range(-.2f, .2f)}, normalize(flat(c.body.pos - pos)) * (230.f * k)); c.hp -= damage * k * .22f;
        if (c.hp <= 0) { for (Placed& q : s.placed) if (q.active && q.cart == i) q.arm = -1; if (c.pushed_by >= 0) cart_release(s, c.pushed_by); c.active = false; pv(s).ch[i].gone_t = 1; }
    }
    for (Placed& q : s.placed) if (q.active && dist(q.pos, pos) < radius * .7f) q.arm = -1;  // one claymore sets off the next
    // The panes around it burst, eight at most
    const f32 reach = radius * .6f; std::vector<i32> boxes; s.world.overlap({pos - vec3{reach, reach, reach}, pos + vec3{reach, reach, reach}}, boxes); int burst = 0;
    for (const i32 i : boxes) if (i < (i32)s.world.statics.size() && s.world.statics[i].surface == Surface::Glass && burst < 8) {
        const Obb& g = s.world.statics[i]; const vec3 r = right_of(g.yaw), f = forward_of(g.yaw), d = pos - g.center, at = g.center + r * clampf(dot(d, r), -g.half.x, g.half.x) + vec3{0, clampf(d.y, -g.half.y, g.half.y), 0} + f * clampf(dot(d, f), -g.half.z, g.half.z);
        if (const f32 l = dist(at, pos); l < reach) { break_pane(s, -1, i, at, l > .01f ? (pos - at) / l : f); burst++; }
    }
    sim_noise(s, pos, 45.f, bomb ? -1 : pid); car_alarm(s, pos, reach, bomb ? -1 : pid);
}

// ---- projectiles ----
int sim_throw(Sim& s, ProjKind k, vec3 pos, vec3 vel, int owner, f32 fuse, f32 damage) {
    int slot = -1; f32 least = 1e9f; for (int i = 0; i < MAX_PROJECTILES; i++) { if (s.projectiles[i].kind == ProjKind::None) { slot = i; break; } if (s.projectiles[i].kind == ProjKind::Bolt && s.projectiles[i].fuse < least) { least = s.projectiles[i].fuse; slot = i; } }
    if (slot < 0 || !finite(pos) || !finite(vel)) return -1;
    drop_projectile(s, slot); Projectile& q = s.projectiles[slot]; q.kind = k; q.owner = (i8)owner; q.body.pos = pos; q.body.vel = vel; q.body.radius = k == ProjKind::SmokeCan || k == ProjKind::SmallRocket ? .035f : k == ProjKind::Frag || k == ProjKind::Rocket ? .045f : .02f; q.body.bounce = k == ProjKind::Frag ? .36f : .3f; q.fuse = fuse; q.damage = damage; q.id = (u16)fresh_id(s); return slot;
}
// Our grenades stick to the first thing they touch: a wall, a shelf, the floor, or whoever stands in their way. On him they ride along; when he falls they fall with him, and when what they stuck to is gone, so are they.
bool frag_step(const Sim& s, Projectile& q, vec3& off, u32& on, f32 dt) {
    if (q.stuck && q.stuck_to >= 0) {
        const Enemy& e = s.enemies[q.stuck_to]; if (!e.active()) { q.stuck = false; q.stuck_to = -1; q.body.vel = {}; }
        else { if (!e.alive()) off = {off.x, damp(off.y, .14f, 6.f, dt), off.z}; q.body.vel = {}; q.body.pos = e.pos + right_of(e.yaw) * off.x + vec3{0, e.rope_y + off.y, 0} + forward_of(e.yaw) * off.z; return false; }
    } else if (q.stuck) { if (s.world.ray(q.body.pos, -q.body.last_normal, .16f, 0).hit) return false; q.stuck = false; q.body.vel = {}; }
    q.body.resting = false; q.body.vel.y -= GRAVITY * dt; const vec3 d = q.body.vel * dt; const f32 len = length(d); if (len < 1e-6f || !finite(q.body.pos)) return false;
    const vec3 way = d / len; const RayHit h = cast_solid_ball(s.world, q.body.pos, q.body.radius, way, len); f32 t; HitPart part = HIT_BODY; const f32 far = h.hit ? h.t : len; const int who = ray_enemies(s, q.body.pos, way, far, t, part, 0, q.body.radius + .06f);
    if (who < 0 && !h.hit) { q.body.pos += d; return false; }
    q.stuck = true; q.stuck_to = (i16)who; q.fuse = std::min(q.fuse, FRAG_STUCK_S); q.body.vel = {};
    if (who < 0) { q.body.pos += way * std::max(0.f, h.t - .002f); q.body.last_normal = h.normal; on = (u32)h.surface; return true; }
    const Enemy& e = s.enemies[who]; q.body.pos += way * (t + .05f); q.body.last_normal = -way; const vec3 o = q.body.pos - e.pos - vec3{0, e.rope_y, 0}; off = {dot(o, right_of(e.yaw)), o.y, dot(o, forward_of(e.yaw))}; on = (u32)(part == HIT_SHIELD || is_machine(e.type) ? Surface::Metal : Surface::Flesh); return true;
}
static void projectile_tick(Sim& s, int i, f32 dt) {
    SimPriv& v = pv(s); Projectile& q = s.projectiles[i]; q.fuse -= dt; const f32 deep = falls_on(s) ? lost_height(s) : -30.f; if (deep > -30.f && !q.stuck && q.body.pos.y < deep) { drop_projectile(s, i); return; }      // over the edge: gone, without a bang
    if (q.kind == ProjKind::Frag) {
        const f32 before = length(q.body.vel); u32 on = 0; if (frag_step(s, q, v.stuck_off[i], on, dt)) s.emit({Ev::Bounce, (i16)q.id, (i16)q.kind, on, q.body.pos, q.body.last_normal, before}); if (q.fuse > 0 && q.body.pos.y > -30.f) return;
        const vec3 at = q.body.pos; const int who = q.owner; const f32 dmg = q.damage; drop_projectile(s, i); sim_explode(s, at, BLASTS[(int)Boom::Frag].radius, dmg, who, (u8)Boom::Frag); return;
    }
    if (q.stuck) {
        if (q.stuck_to >= 0) {                                                              // rides along in whoever was hit
            const Enemy& e = s.enemies[q.stuck_to]; if (!e.active() || (q.kind == ProjKind::Bolt && e.state == EState::Dead)) { if (q.kind == ProjKind::Bolt) sim_drop_pickup(s, PickupKind::Bolt, q.body.pos, 1); else if (q.fuse > 0) q.fuse = 0; if (q.kind == ProjKind::Bolt) { drop_projectile(s, i); return; } }
            const vec3 o = v.stuck_off[i], f = forward_of(e.yaw), r = right_of(e.yaw); if (e.active()) q.body.pos = e.pos + r * o.x + vec3{0, e.rope_y + o.y, 0} + f * o.z;
        }
        if (q.kind == ProjKind::Dart && q.fuse <= 0) { const vec3 at = q.body.pos; const int who = q.owner; const f32 dmg = q.damage; drop_projectile(s, i); sim_explode(s, at, BLASTS[(int)Boom::Dart].radius, dmg, who, (u8)Boom::Dart); }
        else if (q.kind == ProjKind::Bolt && q.stuck_to < 0) { const vec3 at = q.body.pos; drop_projectile(s, i); sim_drop_pickup(s, PickupKind::Bolt, at, 1); }
        else if (q.fuse < -30.f) drop_projectile(s, i);
        return;
    }
    switch (q.kind) {
    case ProjKind::SmokeCan: {
        const f32 before = length(q.body.vel);
        if (throw_step(q.body, s.world, dt)) { const RayHit h = s.world.ray(q.body.pos, -q.body.last_normal, .25f, COL_BLOCKS_MOVE); s.emit({Ev::Bounce, (i16)q.id, (i16)q.kind, (u32)(h.hit ? h.surface : Surface::Concrete), q.body.pos, q.body.last_normal, before}); }
        if (q.fuse > 0 && (q.body.pos.y > -30.f || falls_on(s))) return;
        const vec3 at = q.body.pos; drop_projectile(s, i);
        { SmokeCloud* c = &s.smokes[0]; for (SmokeCloud& m : s.smokes) { if (m.radius <= 0) { c = &m; break; } if (m.t > c->t) c = &m; } *c = {at + vec3{0, 1.1f, 0}, 0, SMOKE_S, SMOKE_R, false}; s.emit({Ev::SmokePop, -1, -1, 0, at, {}, SMOKE_R}); }
        return; }
    case ProjKind::Bolt: case ProjKind::Dart: {                                              // what it hits is decided on the shooter's machine; here it only flies, sticks and can be picked up
        const vec3 d = q.body.vel * dt; const f32 len = length(d); const RayHit h = len > 1e-5f ? s.world.ray(q.body.pos, d / len, len, COL_BLOCKS_BULLETS) : RayHit{}; q.body.vel.y -= (q.kind == ProjKind::Dart ? DART_GRAVITY : BOLT_GRAVITY) * dt;
        if (h.hit) { q.body.pos = h.pos + h.normal * .03f; q.body.last_normal = h.normal; q.stuck = true; q.stuck_to = -1; q.fuse = q.kind == ProjKind::Dart ? DART_FUSE_S : 0; } else { q.body.pos += d; if (q.fuse <= 0) drop_projectile(s, i); }
        return; }
    case ProjKind::MortarShell: case ProjKind::Bomb: {                                       // falls through the roof onto the spot that was marked (its floor height is kept in stuck_off)
        q.body.vel.y -= GRAVITY * dt; q.body.pos += q.body.vel * dt; const Boom b = q.kind == ProjKind::MortarShell ? Boom::Mortar : Boom::Airstrike; if (q.body.pos.y > v.stuck_off[i].y + .1f && q.fuse > 0) return;
        if (falls_on(s)) { const vec3 to{q.body.pos.x, v.stuck_off[i].y, q.body.pos.z}; const RayHit h = s.world.ray(to + vec3{0, .6f, 0}, {0, -1, 0}, 60.f, COL_BLOCKS_MOVE); if (!h.hit || h.pos.y < deep) { v.stuck_off[i].y = deep - 9.f; q.fuse = 9.f; return; } if (h.pos.y < to.y - .8f) { v.stuck_off[i].y = h.pos.y; q.fuse = 9.f; return; } }      // no floor where it was meant to hit: it goes on to the one below, or out of the map
        const vec3 at{q.body.pos.x, v.stuck_off[i].y + .1f, q.body.pos.z}; const int who = q.owner; const f32 dmg = q.damage; drop_projectile(s, i); sim_explode(s, at, BLASTS[(int)b].radius, dmg, who, (u8)b); return; }
    case ProjKind::Rocket: case ProjKind::SmallRocket: {                                    // straight ahead until it meets a wall or comes close to somebody
        const vec3 d = q.body.vel * dt; const f32 len = std::max(length(d), 1e-5f); const vec3 way = d / len; const RayHit h = s.world.ray(q.body.pos, way, len, COL_BLOCKS_BULLETS); f32 t; HitPart part; const bool met = ray_enemies(s, q.body.pos, way, h.hit ? h.t : len, t, part, 0, .12f) >= 0;
        q.body.pos = met ? q.body.pos + way * t : h.hit ? h.pos + h.normal * .1f : q.body.pos + d; if (!met && !h.hit && q.fuse > 0) return;
        const vec3 at = q.body.pos; const int who = q.owner; const f32 dmg = q.damage; const Boom b = q.kind == ProjKind::Rocket ? Boom::Rocket : Boom::SmallRocket; drop_projectile(s, i); sim_explode(s, at, BLASTS[(int)b].radius, dmg, who, (u8)b); return; }
    default: drop_projectile(s, i); return;
    }
}
void bolt_claimed(Sim& s, int pid, const Enemy& e, vec3 pos) {
    int best = -1; f32 d = 1e9f; for (int i = 0; i < MAX_PROJECTILES; i++) { const Projectile& q = s.projectiles[i]; if ((q.kind != ProjKind::Bolt && q.kind != ProjKind::Dart) || q.owner != pid || q.stuck_to >= 0) continue; if (const f32 k = dist(q.body.pos, pos); k < d) { d = k; best = i; } }
    if (best < 0) return;
    Projectile& q = s.projectiles[best]; q.body.pos = pos; q.stuck = true; q.stuck_to = (i16)enemy_index(s, e); q.fuse = q.kind == ProjKind::Dart ? DART_FUSE_S : 60.f; const vec3 o = pos - e.pos - vec3{0, e.rope_y, 0}; pv(s).stuck_off[best] = {dot(o, right_of(e.yaw)), o.y, dot(o, forward_of(e.yaw))};
}

// ---- requests ----
bool req_frag(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; const bool dropped = r.arg == 1; if (!p.alive() || (!dropped && !p.can_fight()) || dist(r.pos, p.eye_pos()) > 2.6f || h.last_throw < .45f) return false;
    if (!p.frags) { deny(s, pid, Deny::Empty); return false; }
    p.frags--; h.last_throw = 0; const vec3 look = length2(r.dir) > .01f ? normalize(r.dir) : p.look(); const f32 cooked = clampf(r.f, 0, FRAG_FUSE_S);
    const vec3 vel = dropped ? look * 1.2f + vec3{0, .4f, 0} : normalize(look + vec3{0, .10f, 0}) * FRAG_SPEED + flat(p.body.vel) * .6f;                                     // a little lift, so that it lands where the crosshair is at medium range
    vec3 from = r.pos; if (s.world.blocked(p.eye_pos(), from, COL_BLOCKS_MOVE)) from = p.eye_pos();
    sim_throw(s, ProjKind::Frag, from, vel, pid, std::max(.02f, FRAG_FUSE_S - cooked), blast_damage(s, Boom::Frag)); return true;
}
vec3 smoke_vel(const Player& p, vec3 dir) { const vec3 look = length2(dir) > .01f ? normalize(dir) : p.look(); return normalize(look + vec3{0, .10f, 0}) * SMOKE_SPEED + flat(p.body.vel) * .6f; }
bool req_smoke(Sim& s, int pid, const Request& r) {         // the same can that the Specialists throw. It rolls, and nobody looks through what comes out of it: not they, not we
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; if (!p.can_fight() || dist(r.pos, p.eye_pos()) > 2.6f || h.last_throw < .45f) return false;
    if (!p.smokes) { deny(s, pid, Deny::Empty); return false; }
    p.smokes--; h.last_throw = 0; vec3 from = r.pos; if (s.world.blocked(p.eye_pos(), from, COL_BLOCKS_MOVE)) from = p.eye_pos();
    sim_throw(s, ProjKind::SmokeCan, from, smoke_vel(p, r.dir), pid, SMOKE_FUSE_S, 0); return true;
}
bool req_claymore(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; if (!p.can_fight() || h.last_place < .5f) return false;
    if (!p.claymores) { deny(s, pid, Deny::Empty); return false; }
    int cart = r.target; vec3 pos = r.pos; if (cart >= MAX_CARTS || (cart >= 0 && (!s.carts[cart].active || s.carts[cart].claymores >= 3 || dist_xz(s.carts[cart].body.pos, p.body.pos) > REACH_CART + .4f + REACH_SLACK || std::fabs(s.carts[cart].body.pos.y - p.body.pos.y) > 1.6f))) cart = -1;
    if (cart < 0) {
        if (dist(pos, p.body.pos) > 3.4f + REACH_SLACK) { deny(s, pid, Deny::TooFar); return false; }
        const RayHit g = s.world.ray(pos + vec3{0, .3f, 0}, {0, -1, 0}, 2.f, COL_BLOCKS_MOVE); if (!g.hit) { deny(s, pid, Deny::NoTarget); return false; } pos = g.pos;
    }
    Placed* q = nullptr; for (Placed& k : s.placed) if (!k.active) { q = &k; break; }
    if (!q) { deny(s, pid, Deny::Full); return false; }
    *q = Placed{}; q->active = true; q->id = (u16)fresh_id(s); q->owner = (i8)pid; q->pos = pos; q->yaw = std::isfinite(r.f) ? wrap_pi(r.f) : p.yaw; q->cart = (i8)cart; q->arm = CLAYMORE_ARM_S; if (cart >= 0) s.carts[cart].claymores++;
    p.claymores--; h.last_place = 0; return true;
}
bool req_bolt(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; const WeaponId id = (WeaponId)(r.arg & 255); if (!p.alive() || id >= WeaponId::COUNT || wdef(id).projectile_speed <= 0 || (p.weapons[0].id != id && p.weapons[1].id != id) || h.last_bolt < 30.f / wdef(id).rpm || dist(r.pos, p.eye_pos()) > 2.6f || length2(r.dir) < .01f) return false;
    h.last_bolt = 0; const u8 tier = p.weapons[0].id == id ? p.weapons[0].tier : p.weapons[1].tier; const vec3 dir = normalize(r.dir); const bool dart = id == WeaponId::DartBlaster; const f32 work = weapon_damage({id, tier}, 0) / wdef(id).damage;
    if (wdef(id).cls == WeaponClass::Launcher) { const bool big = id == WeaponId::Clearance; sim_throw(s, big ? ProjKind::Rocket : ProjKind::SmallRocket, r.pos, dir * wdef(id).projectile_speed, pid, 4.f, blast_damage(s, big ? Boom::Rocket : Boom::SmallRocket) * work); return true; }
    sim_throw(s, dart ? ProjKind::Dart : ProjKind::Bolt, r.pos, dir * wdef(id).projectile_speed, pid, 4.f, dart ? blast_damage(s, Boom::Dart) * work : 0.f); return true;
}

// ---- shopping carts ----
void cart_release(Sim& s, int pid) { Player& p = s.players[pid]; if (p.cart >= 0 && p.cart < MAX_CARTS) s.carts[p.cart].pushed_by = -1; p.cart = -1; }
bool req_cart(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid];
    if (r.kind == Request::GrabCart) {
        const int i = r.target; if (!p.can_fight() || p.cart >= 0 || i < 0 || i >= MAX_CARTS || !s.carts[i].active || s.carts[i].pushed_by >= 0) return false;
        if (!use_in_reach(s, pid, USE_CART + i, REACH_SLACK)) { deny(s, pid, Deny::TooFar); return false; }
        s.carts[i].pushed_by = (i8)pid; p.cart = (i8)i; pv(s).ch[i].by = (i8)pid; pv(s).ch[i].apart = 0; s.emit({Ev::CartGrab, (i16)pid, (i16)i, 0, s.carts[i].body.pos}); return true;
    }
    const int i = p.cart; if (i < 0 || i >= MAX_CARTS) return false;
    cart_release(s, pid); if (r.kind != Request::ShoveCart) return true;
    const vec3 dir = length2(flat(r.dir)) > .01f ? normalize(flat(r.dir)) : forward_of(p.yaw); CartBody& c = s.carts[i].body; const f32 v = SHOVE_SPEED + clampf(r.f, 0.f, 8.f) * .72f; c.vel.x = dir.x * v; c.vel.z = dir.z * v; c.yaw_vel *= .3f; pv(s).ch[i].by = (i8)pid;
    SimEvent e{Ev::CartGrab, (i16)pid, (i16)i, 1, c.pos, dir, v}; s.emit(e); return true;
}
void carts_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s);
    for (int i = 0; i < MAX_CARTS; i++) {
        Cart& c = s.carts[i]; auto& h = v.ch[i]; if (!c.active) continue;
        CartBody& b = c.body; b.user = cart_tag(i); h.hit_t = std::max(0.f, h.hit_t - dt); const vec3 before = b.vel; const int pid = c.pushed_by;
        if (pid >= 0) {
            Player& p = s.players[pid]; if (!p.can_fight() || p.cart != i) { c.pushed_by = -1; if (p.cart == i) p.cart = -1; }
            else {                                                                          // the hands steer: the cart is pulled to its place in front of the player and turns with them
                const vec3 want = p.body.pos + forward_of(p.yaw) * CART_REACH, off = flat(want - b.pos); const vec3 go = approach(flat(b.vel), flat(p.body.vel) + off * 11.f, 70.f * dt); b.vel.x = go.x; b.vel.z = go.z; if (const f32 l = length(flat(b.vel)); l > 8.f) { b.vel.x *= 8.f / l; b.vel.z *= 8.f / l; }
                b.yaw_vel = clampf(wrap_pi(p.yaw - b.yaw) * 13.f, -9.f, 9.f); h.apart = length(off) > 1.1f ? h.apart + dt : 0; if (h.apart > .5f || (b.pos.y < p.body.pos.y - .6f && falls_on(s))) cart_release(s, pid);      // caught behind something, or over the edge: the hands slip off
            }
        } else {
            for (const Player& p : s.players) if (p.alive()) cart_push(b, p.body, dt);
            for (const Enemy& e : s.enemies) if (e.alive() && e.rope_y < .5f && e.type != EnemyType::Drone && !is_vehicle(e.type) && dist_xz(e.pos, b.pos) < 1.4f && std::fabs(e.pos.y - b.pos.y) < 1.6f) { CharBody w; w.pos = e.pos; w.vel = e.vel; w.radius = edef(e.type).radius; w.height = edef(e.type).height; if (length(flat(b.vel)) < 2.f) cart_push(b, w, dt); }
        }
        const CartImpact hit = cart_step(b, s.world, dt); const f32 speed = length(flat(b.vel));
        if (!finite(b.pos) || b.pos.y < s.world.bounds.lo.y - 10.f || lost(s, b.pos, 0)) { if (c.pushed_by >= 0) cart_release(s, c.pushed_by); for (Placed& q : s.placed) if (q.active && q.cart == i) q = Placed{}; c = Cart{}; h.gone_t = 1; continue; }
        if (hit.hit && hit.speed > 1.3f && h.hit_t <= 0) { h.hit_t = .25f; s.emit({Ev::CartHit, h.by, (i16)i, 0, hit.pos, hit.normal, hit.speed}); sim_noise(s, b.pos, 8.f + hit.speed * 2.f, h.by); }
        if ((h.squeak -= dt) <= 0 && speed > 1.f) { h.squeak = .7f; sim_noise(s, b.pos, 9.f, h.by); }
        // Anyone in front of a fast cart gets run over. Speed before the step counts: the crash itself already slowed it down.
        if (const f32 fast = std::max(speed, length(flat(before))); fast > 2.8f) for (Enemy& e : s.enemies) {
            if (!e.hostile() || e.rope_y > .6f || e.type == EnemyType::Drone || is_vehicle(e.type)) continue;
            const EnemyDef& d = edef(e.type); EnemyHost& eh = v.eh[enemy_index(s, e)]; const vec3 rel = flat(e.pos - b.pos); const f32 x = std::fabs(dot(rel, right_of(b.yaw))) - b.half.x, z = std::fabs(dot(rel, forward_of(b.yaw))) - b.half.z, ox = std::max(x, 0.f), oz = std::max(z, 0.f);
            if (ox * ox + oz * oz > (d.radius + .12f) * (d.radius + .12f) || s.time - eh.cart_hit < .7 || dot(rel, before) < 0) continue;
            eh.cart_hit = s.time; const vec3 dir = normalize(flat(before)); const bool light = light_enemy(e.type); s.emit({Ev::CartHit, h.by, (i16)i, 1, e.pos + vec3{0, .8f, 0}, dir, fast});
            hurt_enemy(s, e, (fast - 1.5f) * (light ? 22.f : 12.f), HIT_LIMB, e.pos + vec3{0, .8f, 0}, dir, h.by, WeaponId::None, Hurt::Cart, false); if (e.alive() && light && e.state != EState::Rappel && !lame(e)) { e.state = EState::Stagger; e.state_t = -.5f; if (!falls_on(s)) e.vel = dir * fast * .6f; }
            shove_enemy(s, e, dir * 3.f, h.by);
            const f32 keep = light ? .72f : .25f; b.vel.x *= keep; b.vel.z *= keep;
        }
    }
}

// ---- claymores ----
static void claymores_tick(Sim& s, f32 dt) {
    for (Placed& q : s.placed) if (q.active) {
        const bool rides = q.cart >= 0 && q.cart < MAX_CARTS && s.carts[q.cart].active; if (rides) { const CartBody& c = s.carts[q.cart].body; q.pos = c.pos + vec3{0, .55f, 0}; q.yaw = c.yaw; } else if (q.cart >= 0) q.cart = -1;
        bool boom = q.arm < 0;                                                              // set off by another explosion
        if (!boom && q.arm > 0) { q.arm = std::max(0.f, q.arm - dt); if (q.arm <= 0) s.emit({Ev::ClaymoreArm, q.owner, q.cart, 0, q.pos}); continue; }
        if (!boom) for (const Enemy& e : s.enemies) {
            if (!e.hostile() || e.rope_y > 1.f || e.type == EnemyType::AttackHeli || (e.type == EnemyType::Drone && !rides)) continue;
            const bool tank = e.type == EnemyType::Tank; const vec3 body = tank ? tank_near(e, q.pos) : enemy_center(e), v = tank ? flat(body - q.pos) : flat(e.pos - q.pos); const f32 l = length(v) - (tank ? 0.f : edef(e.type).radius), ahead = dot(normalize(v), forward_of(q.yaw)); if (std::fabs(e.pos.y - q.pos.y) > 1.8f || l > (rides ? CLAY_REACH - .3f : CLAY_REACH) || (ahead < std::cos(CLAY_WEDGE) && !(rides && l < .75f) && !(tank && l < .3f))) continue;      // a tank rolls right over it
            const vec3 a = q.pos + vec3{0, rides ? .25f : .2f, 0}; const RayHit h = s.world.ray(a, normalize(body - a), dist(a, body), COL_BLOCKS_BULLETS, rides ? cart_tag(q.cart) : 0); if (h.hit && !(h.flags & COL_THIN)) continue;
            boom = true; break;
        }
        if (!boom) continue;
        const Placed was = q; q = Placed{}; s.emit({Ev::ClaymoreBoom, was.owner, was.cart, 0, was.pos}); if (rides) { Cart& c = s.carts[was.cart]; if (c.claymores) c.claymores--; c.hp = 0; }
        sim_explode(s, was.pos + vec3{0, .2f, 0} + forward_of(was.yaw) * .3f, BLASTS[(int)Boom::Claymore].radius, blast_damage(s, Boom::Claymore), was.owner, (u8)Boom::Claymore, forward_of(was.yaw));
    }
}

// ---- loot ----
int sim_drop_pickup(Sim& s, PickupKind k, vec3 pos, int amount) {
    if (!s.host || k == PickupKind::None || !finite(pos)) return -1;
    const bool deep = falls_on(s); if (deep && !thing_lands(s, pos, k == PickupKind::Cash)) return -1;      // dropped over the edge: gone, only money is not
    int slot = -1; f32 least = 1e9f; for (int i = 0; i < MAX_PICKUPS; i++) { if (s.pickups[i].kind == PickupKind::None) { slot = i; break; } if (s.pickups[i].ttl < least) { least = s.pickups[i].ttl; slot = i; } }
    if (slot < 0) return -1;
    pos.y = (deep ? pos.y : floor_below(s, pos + vec3{0, .4f, 0})) + .02f; s.pickups[slot] = {k, pos, (u16)std::clamp(amount, 0, 65535), k == PickupKind::Bolt ? 60.f : k == PickupKind::Shield ? 90.f : 30.f, (u16)fresh_id(s)}; return slot;
}
int sim_drop_gun(Sim& s, const WeaponSlot& w, vec3 pos) {
    const int i = w.id == WeaponId::None ? -1 : sim_drop_pickup(s, PickupKind::Gun, pos, 0); if (i >= 0) { s.pickups[i].gun = w; s.pickups[i].ttl = sim_gun_lies_for(w); } return i;
}
// What he had in his hands: when he dies, or when a leg gives way under him and he draws his pistol.
void drop_carried(Sim& s, const Enemy& e) {
    // Whoever carried a gun lets go of it: a quarter to half a magazine for those who have the same one, and a spare magazine for whoever picks it up.
    if (e.type != EnemyType::Dog && !is_machine(e.type) && e.gun != WeaponId::None) {
        const f32 a = s.rng.range(0, TAU), r = s.rng.range(.35f, .7f); const vec3 from = e.pos + vec3{0, .4f, 0}; vec3 q = from + vec3{std::cos(a) * r, 0, std::sin(a) * r}; if (s.world.blocked(from, q, COL_BLOCKS_MOVE)) q = from;
        const int mag = wdef(e.gun).mag; sim_drop_gun(s, {e.gun, 0, ATT_FOUND, (u16)std::max(1l, std::lround(mag * s.rng.range(.25f, .5f))), (u16)mag}, q);
    }
    if (e.type == EnemyType::Riot) { const vec3 at = e.pos + vec3{0, .2f, 0}; const f32 a = s.rng.range(0, TAU), r = s.rng.range(.1f, .45f); vec3 q = at + vec3{std::cos(a) * r, 0, std::sin(a) * r}; if (s.world.blocked(at, q, COL_BLOCKS_MOVE)) q = at; sim_drop_pickup(s, PickupKind::Shield, q, (int)SHIELD_HP); }      // it falls flat on the floor beside him; F takes it
}
void drop_loot(Sim& s, const Enemy& e, int pid) {
    if (e.type == EnemyType::Sentry) return;
    if (!lame(e) || e.state == EState::Fallen) drop_carried(s, e);      // somebody who lay on the floor has let go of it long ago
    const vec3 at = e.pos + vec3{0, .2f, 0}; auto toss = [&](PickupKind k, int n) { const f32 a = s.rng.range(0, TAU), r = s.rng.range(.1f, .45f); vec3 q = at + vec3{std::cos(a) * r, 0, std::sin(a) * r}; if (s.world.blocked(at, q, COL_BLOCKS_MOVE)) q = at; sim_drop_pickup(s, k, q, n); };
    if (is_vehicle(e.type)) { const PickupKind what[4] = {PickupKind::Ammo, PickupKind::Ammo, PickupKind::Plate, PickupKind::Cash}; for (int i = 0; i < 4; i++) for (int k = 0; k < 10; k++) { const f32 a = s.rng.range(0, TAU), far = s.rng.range(3.6f, 5.2f); const vec3 q = e.pos + vec3{std::cos(a) * far, 0, std::sin(a) * far}; if (!s.nav || !s.nav->walkable(q, .3f)) continue; sim_drop_pickup(s, what[i], {q.x, s.nav->floor_y(q) + .2f, q.z}, i < 2 ? 200 : i == 2 ? 1 : 300); break; } return; }
    if (e.type == EnemyType::Juggernaut) { toss(PickupKind::Cash, 500); toss(PickupKind::Plate, 1); toss(PickupKind::Drink, 1); toss(PickupKind::Ammo, 200); return; }
    // The more a player lacks something, the more likely it is to be on the next body. Machines carry ammo and scrap worth a few dollars, dogs carry nothing.
    if (e.type == EnemyType::Dog) return;
    const bool machine = is_machine(e.type), big = e.type == EnemyType::Heavy || e.type == EnemyType::RoboDog; const Player* p = pid >= 0 && pid < SIM_PLAYERS && s.players[pid].active ? &s.players[pid] : nullptr;
    if (!s.rng.chance(big ? .5f : .22f)) return;
    f32 thirst = .5f; if (p) { thirst = 0; for (const WeaponSlot& w : p->weapons) if (w.id != WeaponId::None && wdef(w.id).mag > 0) thirst = std::max(thirst, 1.f - (f32)w.reserve / std::max(1, weapon_reserve_max(w))); }
    const f32 w[4] = {.35f + 2.2f * thirst, machine ? .5f : 1.f, machine ? 0.f : .22f, p && p->plate_hp < 40 ? (big ? 1.4f : .35f) : .08f}; f32 sum = 0; for (f32 k : w) sum += k;
    f32 r = s.rng.f01() * sum; int k = 0; while (k < 3 && (r -= w[k]) > 0) k++;
    switch (k) { case 0: toss(PickupKind::Ammo, s.rng.irange(8, 14) * 10); break; case 1: toss(PickupKind::Cash, s.rng.irange(4, 12) * 10); break; case 2: toss(PickupKind::Drink, 1); break; default: toss(PickupKind::Plate, 1); }
}
static bool take_gun(Sim& s, int pid, Pickup& q, bool by_hand) {
    Player& p = s.players[pid]; const WeaponSlot gun = q.gun; const vec3 at = q.pos;
    for (WeaponSlot& w : p.weapons) if (w.id == gun.id) {                                   // he has the same one: only the rounds count
        if (by_hand && sim_gun_is_worth(gun, w)) { const WeaponSlot old = w; s.emit({Ev::PickupTaken, (i16)pid, (i16)PickupKind::Gun, (u32)gun.id, at}); q = Pickup{}; w = gun; loadout_changed(p); sim_drop_gun(s, old, at); return true; }     // unless somebody put work into it: then he may trade
        if (const int n = by_hand ? sim_gun_rounds(gun, w) : 0; n > 0) {                    // a friend's gun, no better than his own: he empties it, first the spare rounds
            const int spare = std::min(n, (int)gun.reserve); q.gun.reserve = (u16)(gun.reserve - spare); q.gun.mag = (u16)(gun.mag - (n - spare)); w.reserve = (u16)(w.reserve + n); loadout_changed(p); SimEvent e{Ev::PickupTaken, (i16)pid, (i16)PickupKind::Ammo, (u32)n, at}; e.f = (f32)w.id; s.emit(e); return true;
        }
        const int got = sim_gun_is_ammo(gun) ? std::min(weapon_reserve_max(w) - (int)w.reserve, (int)gun.mag) : 0; if (got <= 0) return false;
        w.reserve += (u16)got; loadout_changed(p); SimEvent e{Ev::PickupTaken, (i16)pid, (i16)PickupKind::Ammo, (u32)got, at}; e.f = (f32)w.id; s.emit(e); q = Pickup{}; return true;
    }
    if (!by_hand) return false;
    const WeaponSlot mine = p.weapons[0].id != WeaponId::None && p.weapons[1].id != WeaponId::None ? p.held() : WeaponSlot{};      // both hands full: the gun he holds stays here instead, with everything on and in it
    s.emit({Ev::PickupTaken, (i16)pid, (i16)PickupKind::Gun, (u32)gun.id, at}); q = Pickup{}; give_weapon(s, pid, gun); sim_drop_gun(s, mine, at); return true;
}
// Ammo: `amount` is a share of a magazine in percent, for the gun in the hands, or the other one when that is full.
bool take_pickup(Sim& s, int pid, int index, bool by_hand) {
    if (index < 0 || index >= MAX_PICKUPS) return false;
    Pickup& q = s.pickups[index]; Player& p = s.players[pid]; if (q.kind == PickupKind::None || !p.can_fight()) return false;
    if (q.kind == PickupKind::Gun) return take_gun(s, pid, q, by_hand);
    int got = 0, leaves = 0; WeaponId fed = WeaponId::None;
    switch (q.kind) {
    case PickupKind::Ammo: for (WeaponSlot* w : {&p.held(), &p.weapons[1 - p.cur]}) if (w->id != WeaponId::None && wdef(w->id).cls != WeaponClass::Wonder && wdef(w->id).cls != WeaponClass::Launcher && w->reserve < weapon_reserve_max(*w)) { got = std::min(weapon_reserve_max(*w) - (int)w->reserve, std::max(1, wdef(w->id).mag * q.amount / 100)); w->reserve += (u16)got; fed = w->id; loadout_changed(p); break; } break;
    case PickupKind::Cash: got = q.amount; sim_money(s, pid, got, (int)Pay::Pickup); break;
    case PickupKind::Drink: if (by_hand) { got = 1; p.drink_t = DRINK_S; s.emit({Ev::Drink, (i16)pid, 0, 0, p.eye_pos()}); } break;
    case PickupKind::Plate: if (p.plate_hp < PLATE_HP * MAX_PLATES - 5.f) { got = 1; p.plate_hp = std::min(p.plate_hp + PLATE_HP, PLATE_HP * MAX_PLATES); p.plates = (u8)std::ceil(p.plate_hp / PLATE_HP - 1e-4f); } break;
    case PickupKind::Medicine: if (p.health < PLAYER_HP) { got = (int)std::min((f32)q.amount, PLAYER_HP - p.health); p.health = std::min(PLAYER_HP, p.health + q.amount); } break;
    case PickupKind::Bolt: for (WeaponSlot& w : p.weapons) if (w.id == WeaponId::RainCheck && w.reserve < weapon_reserve_max(w)) { got = 1; w.reserve++; fed = w.id; loadout_changed(p); break; } break;
    case PickupKind::Shield: if (by_hand && (f32)q.amount > p.shield + 1.f) { got = q.amount; leaves = (int)p.shield; p.shield = std::min((f32)q.amount, SHIELD_HP); } break;
    default: break;
    }
    if (!got) return false;
    SimEvent e{Ev::PickupTaken, (i16)pid, (i16)q.kind, (u32)got, q.pos}; e.f = (f32)fed; s.emit(e); const vec3 here = q.pos; q = Pickup{}; if (leaves > 0) sim_drop_pickup(s, PickupKind::Shield, here, leaves); return true;      // the worse shield stays here
}
void pickups_tick(Sim& s, f32 dt) {
    for (int i = 0; i < MAX_PICKUPS; i++) {
        Pickup& q = s.pickups[i]; if (q.kind == PickupKind::None) continue;
        if ((q.ttl -= dt) <= 0) { q = Pickup{}; continue; }
        if (q.kind != PickupKind::Drink && q.kind != PickupKind::Shield) for (int p = 0; p < SIM_PLAYERS && q.kind != PickupKind::None; p++) if (s.players[p].can_fight() && dist_xz(s.players[p].body.pos, q.pos) < PICK_RADIUS && std::fabs(s.players[p].body.pos.y - q.pos.y) < 1.4f) take_pickup(s, p, i, false);
    }
    // Fixed places where a drink shows up again some time after the last one was taken.
    for (Spot& q : pv(s).spots) {
        if (q.item) { bool there = false; for (const Pickup& k : s.pickups) there |= k.kind == q.kind && k.id == q.item; if (there) continue; q.item = 0; q.t = VENDING_S; }
        if ((q.t -= dt) <= 0) { const int k = sim_drop_pickup(s, q.kind, q.pos, 1); if (k >= 0) { s.pickups[k].ttl = 1e6f; s.pickups[k].pos.y = q.pos.y > .3f ? q.pos.y : s.pickups[k].pos.y; q.item = s.pickups[k].id; } }
    }
}

void objects_tick(Sim& s, f32 dt) {
    for (int i = 0; i < MAX_PROJECTILES; i++) if (s.projectiles[i].kind != ProjKind::None) projectile_tick(s, i, dt);
    carts_tick(s, dt); claymores_tick(s, dt); pickups_tick(s, dt);
    for (SmokeCloud& c : s.smokes) if (c.radius > 0 && (c.t += dt) > c.life) c = SmokeCloud{};
    falls_tick(s, dt);
}
} // namespace bf
