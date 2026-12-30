// Black Friday - guns in the hand: triggers, reloads, recoil, spread, bullets, bolts, the knife, and everything else hands do.
// Runs on the shooter's machine. Hits become HitClaims that the host checks and applies (sim_apply_claims).
#include "game/rules.h"
namespace bf {

// ---- numbers other modules ask for ----
f32 weapon_zoom(const WeaponSlot& w) { return (w.attach & ATT_SCOPE) ? 4.f : (w.attach & (ATT_REDDOT | ATT_HOLO)) ? std::max(1.35f, wdef(w.id).ads_fov) : wdef(w.id).ads_fov; }
f32 player_zoom(const Player& p) { return lerpf(1.f, weapon_zoom(p.held()), smooth01(sat((p.ads - .30f) / .70f))); }        // the first third of the way only braces the gun: whoever clicks twice for the knife sees no zoom
f32 player_spread(const Player& p) {
    const WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id); if (d.cls == WeaponClass::Melee) return 0;
    const f32 aim = smooth01(p.ads), move = sat(length(flat(p.body.vel)) / SPEED_WALK); const bool low = p.stance == Stance::Crouch;
    f32 r = lerpf(d.spread_hip * ((w.attach & ATT_LASER) ? .65f : 1.f) * (low ? .8f : 1.f), d.spread_ads * (low ? .85f : 1.f), aim);
    r += d.spread_move * move * lerpf(1.f, .18f, aim); if (!p.body.grounded && p.stance != Stance::Mantle) r += lerpf(2.5f, 1.4f, aim); if (p.stance == Stance::Slide) r += 1.f;
    return (r + p.bloom * lerpf(1.f, .5f, aim)) * (p.stance == Stance::Downed ? 1.25f : 1.f);
}
f32 part_factor(HitPart part, const WeaponDef& d) { return part == HIT_HEAD ? d.headshot : part == HIT_LEG ? .67f : part == HIT_LIMB ? .8f : part == HIT_WEAK ? 1.6f : 1.f; }

// Sideways recoil, one row per weapon class, one value per shot, repeating after the first four: the same gun always walks the same way, so it can be learned and countered.
static const f32 SWAY[(int)WeaponClass::Launcher + 1][12] = {
    {},
    {.2f, -.3f, .4f, -.2f, .5f, -.5f, .3f, -.4f, .5f, -.3f, .4f, -.5f},                      // pistols: left and right in turn
    {.1f, .5f, .9f, 1.f, .7f, .1f, -.5f, -1.f, -1.f, -.6f, 0, .6f},                          // machine pistol: wide swings
    {0, .3f, .6f, .8f, .5f, .1f, -.4f, -.7f, -.8f, -.5f, -.1f, .3f},                         // SMG
    {0, .2f, .5f, .8f, .9f, .6f, .1f, -.4f, -.8f, -.9f, -.6f, -.1f},                         // rifles: up and right, then back over to the left
    {.6f, -.6f, .6f, -.6f, .6f, -.6f, .6f, -.6f, .6f, -.6f, .6f, -.6f},                      // shotgun
    {.3f, .7f, 1.f, .8f, .3f, -.2f, .2f, .7f, .9f, .4f, -.3f, -.7f},                         // LMG: leans right
    {.5f, -.4f, .5f, -.4f, .5f, -.4f, .5f, -.4f, .5f, -.4f, .5f, -.4f}, {.3f, -.3f, .3f, -.3f, .3f, -.3f, .3f, -.3f, .3f, -.3f, .3f, -.3f}, {.4f, -.4f, .4f, -.4f, .4f, -.4f, .4f, -.4f, .4f, -.4f, .4f, -.4f}, {.5f, -.3f, .5f, -.3f, .5f, -.3f, .5f, -.3f, .5f, -.3f, .5f, -.3f}};

// ---- where the gun points ----
// The view is the mouse angle plus an offset. Shots push the offset up (`kick`), and it settles back to `rest`. When the player pulls the mouse down against the climb, `rest` rises by the same amount:
// so the view stays where they put it afterwards instead of sinking below it. What is left of `rest` is bled away once the gun is quiet, a few percent of whatever the mouse moves, which nobody can see.
void aim_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; const WeaponDef& d = wdef(p.held().id);
    const f32 dy = wrap_pi(c.yaw - l.cmd_yaw), dp = c.pitch - l.cmd_pitch, moved = std::sqrt(dy * dy + dp * dp); l.cmd_yaw = c.yaw; l.cmd_pitch = c.pitch;
    auto axis = [&](f32& kick, f32& rest, f32& shown, f32 mouse) {
        const f32 open = kick - rest; if (open * mouse < 0) rest += std::copysign(std::min(std::fabs(open), std::fabs(mouse)), open);
        const f32 bleed = std::copysign(std::min(std::fabs(rest), l.since_shot > .3f ? moved * .07f : 0.f), rest); rest -= bleed; kick -= bleed; shown -= bleed;
        kick = rest + (kick - rest) * std::exp(-d.recover * (l.since_shot < std::min(.2f, 72.f / std::max(60.f, d.rpm)) ? .34f : 1.f) * dt);     // hangs for a moment after every shot, then comes back
        shown += (kick - shown) * (1.f - std::exp(-38.f * dt));                            // the push takes three frames: weight, not a jump cut
    };
    axis(l.kick_p, l.rest_p, p.recoil_p, dp); axis(l.kick_y, l.rest_y, p.recoil_y, dy);
    p.yaw = wrap_pi(c.yaw + p.recoil_y); p.pitch = clampf(c.pitch + p.recoil_p, -89 * DEG, 89 * DEG);
}
static void kick(Player& p, PlayerLocal& l, const WeaponSlot& w, u32 h) {
    const WeaponDef& d = wdef(w.id); const int i = l.spray++; const f32 hold = ((w.attach & ATT_GRIP) ? .72f : 1.f) * (p.stance == Stance::Crouch ? .85f : p.stance == Stance::Downed ? 1.2f : 1.f) * lerpf(1.12f, 1.f, p.ads);
    const f32 climb = i == 0 ? 1.f : i < 4 ? 1.12f : std::max(.72f, 1.12f - .05f * (i - 3)), side = SWAY[(int)d.cls][i < 12 ? i : 4 + (i - 4) % 8];
    l.kick_p += d.kick_pitch * DEG * hold * climb * (.94f + .12f * hash01(h)); l.kick_y -= d.kick_yaw * DEG * hold * (side + .3f * (hash01(h ^ 0x51u) * 2.f - 1.f));
    p.bloom = std::min(p.bloom + d.bloom, d.bloom * 7.f);
}

// ---- hit tests ----
int ray_enemies(const Sim& s, vec3 o, vec3 d, f32 tmax, f32& t, HitPart& part, u64 skip, f32 grow, bool ours) {
    int best = -1; t = tmax;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; if ((!e.hostile() && !(ours && own_dog(e))) || (skip >> i & 1)) continue;
        const f32 h = edef(e.type).height, reach = shape_reach(e.type) + grow; const vec3 m = e.pos + vec3{0, e.rope_y + h * .5f, 0} - o; const f32 along = clampf(dot(m, d), 0.f, tmax);
        if (length2(m - d * along) > reach * reach) continue;
        HitShape sh[BODY_SHAPES]; const int n = enemy_body(e, sh, o, d, tmax, grow); f32 at[BODY_SHAPES]; int near = -1;
        for (int k = 0; k < n; k++) { if (!ray_capsule(o, d, sh[k].a, sh[k].b, sh[k].r + grow, tmax, at[k])) at[k] = 1e9f; else if (at[k] < t && (near < 0 || at[k] < at[near] || (at[k] == at[near] && sh[k].part == HIT_HEAD))) near = k; }
        if (near < 0) continue;
        t = at[near]; best = i; part = sh[near].part;
        // An arm held in front of the chest or the face does not protect it: what lies right behind on the same line counts.
        if (part == HIT_LIMB) for (int k = 0; k < n; k++) if (at[k] < t + .55f && sh[k].part != HIT_LIMB && sh[k].part != HIT_SHIELD && (part == HIT_LIMB || sh[k].part == HIT_HEAD)) part = sh[k].part;
    }
    return best;
}
bool bolt_step(const Sim& s, vec3& pos, vec3& vel, f32 g, f32 dt, int& enemy, HitPart& part, RayHit& wall) {
    const vec3 v0 = vel; vel.y -= g * dt; const vec3 d = (v0 + vel) * (.5f * dt); const f32 len = length(d); enemy = -1; wall = {}; if (len < 1e-6f) return false;
    const vec3 dir = d / len; wall = s.world.ray(pos, dir, len, COL_BLOCKS_BULLETS); f32 t; enemy = ray_enemies(s, pos, dir, wall.hit ? wall.t : len, t, part, 0, .10f);
    if (enemy >= 0) { pos += dir * t; return true; } if (wall.hit) { pos = wall.pos; return true; }
    pos += d; return false;
}

namespace {
struct Tally { int enemy; HitPart part; f32 damage; vec3 pos, dir; int ring = 0; };
struct Volley { Tally hit[24]; int n = 0; int marks = 0, ring = 0; };                                 // one trigger pull: pellets on the same body part become one claim

void hit_event(Sim& s, const Enemy& e, HitPart part, vec3 pos, vec3 dir, int pid, f32 damage) {
    const bool machine = is_machine(e.type);
    SimEvent v{part == HIT_SHIELD ? Ev::ShieldHit : machine || (e.armor > 0 && (part == HIT_BODY || (part == HIT_HEAD && e.type == EnemyType::Juggernaut))) ? Ev::ArmorHit : Ev::BloodHit, (i16)e.id, (i16)part, e.team == TEAM_PLAYERS ? NOBODY : (u32)pid, pos, dir, damage}; s.emit(v);      // no hit marker for shooting a friend
}
// The gap between the piece of the bullet's way from o to o + d * len and the line a-b. t = where on the way it is smallest, q = the point of a-b that is nearest there.
f32 line_gap(vec3 o, vec3 d, f32 len, vec3 a, vec3 b, f32& t, vec3& q) {
    const vec3 ab = b - a, r = o - a; const f32 e = length2(ab), c = dot(d, r), f = dot(ab, r), m = dot(d, ab), den = e - m * m; f32 u = 0; t = den > 1e-6f ? clampf((m * f - c * e) / den, 0.f, len) : 0.f;
    if (e > 1e-6f) u = sat((m * t + f) / e);
    q = a + ab * u; t = clampf(dot(q - o, d), 0.f, len); return dist(o + d * t, q);
}
// A bullet that misses somebody by a hand's width still hurts him: `share` of the damage, all of it right at the skin, .4 at the edge of the margin. The margin grows with the distance (10 cm up close, 22 cm at 20 m, never
// more than `most`) and shrinks with the magnification. It never counts as a hit in the head, and a raised shield covers from the front. The bullet itself flies on.
struct Graze { int enemy = -1; f32 share = 0, t = 0; vec3 at; };
Graze near_miss(const Sim& s, vec3 o, vec3 d, f32 len, f32 gone, f32 zoom, f32 most, u64 skip) {
    Graze g;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; if (!e.hostile() || is_vehicle(e.type) || (skip >> i & 1)) continue;
        const f32 h = edef(e.type).height, reach = shape_reach(e.type) + most; const vec3 m = e.pos + vec3{0, e.rope_y + h * .5f, 0} - o; const f32 along = clampf(dot(m, d), 0.f, len);
        if (length2(m - d * along) > reach * reach || ((e.flags & EF_SHIELD_UP) && dot(forward_of(e.yaw), normalize(flat(o - e.pos))) > .35f)) continue;
        HitShape sh[BODY_SHAPES]; const int n = enemy_body(e, sh, o, d, len, most);
        for (int k = 0; k < n; k++) if (sh[k].part != HIT_SHIELD) {
            f32 t; vec3 q; const f32 gap = std::max(0.f, line_gap(o, d, len, sh[k].a, sh[k].b, t, q) - sh[k].r), margin = std::min(1.f, (.10f + .006f * (gone + t) / std::max(1.f, zoom)) / .30f) * most; if (gap > margin) continue;
            const f32 share = lerpf(1.f, .4f, gap / margin); if (share <= g.share) continue;
            const vec3 at = q + normalize(o + d * t - q) * sh[k].r; if (!s.world.blocked(o, at, COL_BLOCKS_BULLETS)) g = {i, share, t, at};
        }
    }
    return g;
}
// One bullet, or `share` bullets' worth of shot: through people when the round is heavy, through shelves and boxes when it still has something left. Returns the distance to the first thing it hit.
constexpr f32 HELI_NEAR = .6f;       // a helicopter is always far away: bullets lose less on the way to it, or everything but a machine gun would be a toy
f32 trace(Sim& s, int pid, vec3 o, vec3 d, const WeaponSlot& w, Volley& v, f32 share) {
    const WeaponDef& def = wdef(w.id); constexpr f32 RANGE = 130.f; f32 gone = 0, keep = 1.f, first = RANGE; u64 skip = 0; bool grazed = def.pellets > 1; const f32 zoom = player_zoom(s.players[pid]), most = .30f;      // a shotgun needs no near misses: its circle is full of shot
    auto count = [&](int i, HitPart part, f32 dmg, vec3 at) {
        int k = 0; while (k < v.n && !(v.hit[k].enemy == i && v.hit[k].part == part)) k++;
        if (k < v.n) { v.hit[k].damage += dmg; v.hit[k].ring = std::min(v.hit[k].ring, v.ring); } else if (v.n < (int)std::size(v.hit)) v.hit[v.n++] = {i, part, dmg, at, d, v.ring};
        if (v.marks++ < 5) hit_event(s, s.enemies[i], part, at, d, pid, dmg);
    };
    for (int step = 0; step < 7 && keep > .12f && gone < RANGE; step++) {
        const RayHit wall = s.world.ray(o, d, RANGE - gone); f32 t; HitPart part = HIT_BODY; const int i = ray_enemies(s, o, d, wall.hit ? wall.t : RANGE - gone, t, part, skip, 0, true);
        if (i < 0 && !grazed) if (const Graze g = near_miss(s, o, d, wall.hit ? wall.t : RANGE - gone, gone, zoom, most, skip); g.enemy >= 0) { grazed = true; skip |= 1ull << g.enemy; count(g.enemy, HIT_BODY, weapon_damage(w, gone + g.t) * g.share * keep, g.at); }
        if (i >= 0) {
            skip |= 1ull << i; count(i, part, weapon_damage(w, (gone + t) * (s.enemies[i].type == EnemyType::AttackHeli ? HELI_NEAR : 1.f)) * share * part_factor(part, def) * keep, o + d * t); if (s.enemies[i].team == TEAM_PLAYERS) continue;      // our own robot dog ran into it: it takes its share, the bullet flies on
            first = std::min(first, gone + t);
            if (part == HIT_SHIELD ? def.penetration < 2.f : def.penetration < .45f) break;   // handgun and buckshot rounds stay in the body
            keep *= sat(.3f + .22f * def.penetration); continue;                             // same ray from the same origin, now ignoring this body
        }
        if (!wall.hit) break;
        first = std::min(first, gone + wall.t); if (v.marks++ < 10) s.emit({Ev::Impact, (i16)pid, -1, (u32)wall.surface, wall.pos, wall.normal, 0});
        if (wall.surface == Surface::Glass) break_pane(s, pid, wall.index, wall.pos, wall.normal);
        if (wall.surface == Surface::Metal && pv(s).local[pid].car_wait <= 0 && is_car(s, wall.index)) { pv(s).local[pid].car_wait = 1; Request r{Request::HitCar}; r.pos = wall.pos; ask(s, pid, r); }
        if (!(wall.flags & COL_THIN)) break;
        keep *= sat(def.penetration / (def.penetration + (wall.t_exit - wall.t))); o += d * (wall.t_exit + .002f); gone += wall.t_exit + .002f;
    }
    return first;
}
void claim(Sim& s, int pid, const Enemy& e, HitPart part, WeaponId w, f32 damage, vec3 pos, vec3 dir, Hurt kind) { s.claims.push_back({(u8)pid, e.id, part, w, damage, pos, dir, (u8)kind}); }

// A shotgun fills its whole sight circle, the one the HUD draws. Its shot is spread over 37 fixed places in there, most of it near the middle: whoever stands in the circle is always hit, and the closer to the middle the harder.
// The circle grows on the way and a man does not, so from afar only a few of the places meet him. Whoever is touched at all takes at least this much of the whole shell, by the innermost ring that touches him: that is what makes it good against several at once, and still worth a shot down an aisle.
constexpr f32 SHOT_LEAST[4] = {.30f, .26f, .20f, .15f};
struct ShotRing { int n; f32 r, weight; }; constexpr ShotRing RINGS[4] = {{1, 0.f, 1.f}, {6, .33f, .90f}, {12, .66f, .70f}, {18, .97f, .50f}}; constexpr int SPOTS = 37; constexpr f32 SPOTS_SUM = 1.f + 6 * .90f + 12 * .70f + 18 * .50f;

void fire_shot(Sim& s, int pid) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id);
    if (l.since_shot > std::max(.28f, 105.f / d.rpm)) l.spray = 0;
    // The first bullet after a short pause goes where the sights point, and from the hip close to it: whoever aims and clicks once hits. Shotguns always spread.
    const f32 calm = d.pellets <= 1 && l.since_shot > std::max(.30f, 96.f / d.rpm) && p.body.grounded && p.stance != Stance::Slide ? lerpf(.35f, 0.f, smooth01(p.ads)) : 1.f;
    w.mag--; p.shot_seq++; const u32 h = mix_hash(mix_hash((u32)pv(s).seed, (u32)pid * 7919u + p.shot_seq), 0x5A17u);
    const vec3 eye = p.eye_pos(), fwd = p.look(), right = right_of(p.yaw), up = cross(right, fwd), muzzle = eye + fwd * .55f + right * (.11f * (1.f - p.ads)) - up * .09f; const f32 cone = std::tan(player_spread(p) * DEG) * calm;
    auto aim = [&](f32 angle, f32 r) { return normalize(fwd + right * (std::cos(angle) * r) + up * (std::sin(angle) * r)); };
    SimEvent e{Ev::PlayerShot, (i16)pid, (i16)w.id, (u32)w.attach | (u32)w.tier << 16, muzzle, fwd, 0};
    if (d.cls == WeaponClass::Launcher) {                                                  // a rocket belongs to the host from the start: it leaves the tube on the shoulder and flies to what is under the crosshair
        const vec3 dir = aim(hash01(h) * TAU, cone * std::sqrt(hash01(h ^ 0x9Bu))), tube = eye + fwd * .9f + right * .16f - up * .08f, from = s.world.blocked(eye, tube, COL_BLOCKS_BULLETS) ? eye : tube; const RayHit wall = s.world.ray(eye, dir, 130.f, COL_BLOCKS_BULLETS);
        f32 far; HitPart part; const f32 end = wall.hit ? wall.t : 130.f; if (ray_enemies(s, eye, dir, end, far, part) < 0) far = end;
        Request r{Request::FireBolt}; r.arg = (u16)((u16)w.id | w.tier << 8); r.pos = from; r.dir = far > 2.5f ? normalize(eye + dir * far - from) : dir; ask(s, pid, r); e.pos = from; e.dir = r.dir; e.f = far; s.emit(e);
    } else if (d.projectile_speed > 0) {                                                   // bolts and darts fly; the host shows them to everyone, our own copy decides what they hit
        const vec3 dir = aim(hash01(h) * TAU, cone * std::sqrt(hash01(h ^ 0x9Bu))); Flight* f = &l.bolts[0]; for (Flight& q : l.bolts) if (!q.on) { f = &q; break; } else if (q.t > f->t) f = &q;
        *f = {true, eye, dir * d.projectile_speed, 0, 0, w}; Request r{Request::FireBolt}; r.arg = (u16)((u16)w.id | w.tier << 8); r.pos = eye; r.dir = dir; ask(s, pid, r); e.dir = dir; s.emit(e);
    } else {
        Volley v; f32 far = 130.f; const size_t slot = s.events.size(); s.emit(e);
        if (d.pellets <= 1) { const vec3 dir = aim(hash01(h) * TAU, cone * std::pow(hash01(h ^ 0x77u), .65f)); far = trace(s, pid, eye, dir, w, v, 1.f); s.events[slot].dir = dir; }
        else for (int k = 0; k < SPOTS; k++) {
            int i = k * 14 % SPOTS, ring = 0; while (i >= RINGS[ring].n) i -= RINGS[ring++].n;      // 14: the few of them that leave a visible mark come from all over the circle
            const ShotRing& q = RINGS[ring]; v.ring = ring; const f32 turn = hash01(h ^ (0xF1u + (u32)ring * 77u)), t = trace(s, pid, eye, aim(((f32)i + turn) / (f32)q.n * TAU, cone * q.r), w, v, (f32)d.pellets * q.weight / SPOTS_SUM); if (k == 0) far = t;
        }
        if (d.pellets > 1) for (int i = 0; i < v.n; i++) {
            const int who = v.hit[i].enemy; bool first = true; for (int k = 0; k < i; k++) first &= v.hit[k].enemy != who; if (!first || v.hit[i].part == HIT_SHIELD) continue;
            f32 sum = 0; int ring = 3; for (int k = i; k < v.n; k++) if (v.hit[k].enemy == who) { sum += v.hit[k].damage; ring = std::min(ring, v.hit[k].ring); }
            if (const f32 least = weapon_damage(w, dist(eye, v.hit[i].pos)) * (f32)d.pellets * SHOT_LEAST[ring]; sum > 0 && sum < least) for (int k = i; k < v.n; k++) if (v.hit[k].enemy == who) v.hit[k].damage *= least / sum;
        }
        std::sort(v.hit, v.hit + v.n, [](const Tally& a, const Tally& b) { return a.damage > b.damage; });      // the part that took the most decides how he falls
        s.events[slot].f = far; for (int i = 0; i < v.n; i++) claim(s, pid, s.enemies[v.hit[i].enemy], v.hit[i].part, w.id, v.hit[i].damage, v.hit[i].pos, v.hit[i].dir, Hurt::Bullet);
    }
    kick(p, l, w, h); l.since_shot = 0;
    if (w.mag == 0 && d.mode != FireMode::Pump && d.mode != FireMode::Bolt) p.chambered = false;  // slide or bolt stays open
    if (d.mode == FireMode::Pump || d.mode == FireMode::Bolt) p.chambered = false;
    act_start(p, l, Act::Fire, std::min(.13f, 60.f / d.rpm));
}

void flights_tick(Sim& s, int pid, f32 dt) {
    for (Flight& f : pv(s).local[pid].bolts) if (f.on) {
        const vec3 from = f.pos; int e; HitPart part = HIT_BODY; RayHit wall; const bool dart = f.gun.id == WeaponId::DartBlaster, hit = bolt_step(s, f.pos, f.vel, dart ? DART_GRAVITY : BOLT_GRAVITY, dt, e, part, wall); f.t += dt; f.dist += dist(from, f.pos);
        if (!hit) { if (f.t > 4.f) f.on = false; continue; }
        f.on = false; const vec3 dir = normalize(f.vel);
        if (e >= 0) { const f32 dmg = weapon_damage(f.gun, f.dist) * part_factor(part, wdef(f.gun.id)); hit_event(s, s.enemies[e], part, f.pos, dir, pid, dmg); claim(s, pid, s.enemies[e], part, f.gun.id, dmg, f.pos, dir, Hurt::Bolt); }
        else s.emit({Ev::Impact, (i16)pid, -1, (u32)wall.surface, wall.pos, wall.normal, 0});
    }
}

// The knife is forgiving: whoever is in front and in reach is hit, the one nearest to the crosshair first. What stands right in front of us is hit wherever we look, up or down: a dog at the feet, a dog in the middle of its leap.
// Aiming at the head still pays. Against a raised shield it does nothing but knock the man off balance (hurt_enemy).
void knife(Sim& s, int pid) {
    Player& p = s.players[pid]; const vec3 o = p.eye_pos(), d = p.look(); const WeaponSlot k{WeaponId::BoxCutter}; int best = -1; f32 score = -1; vec3 at; HitPart part = HIT_BODY; SimEvent m{Ev::Melee, (i16)pid, 0, 0, o + d * .8f, d, 0};
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; if (!e.hostile() || e.rope_y > 1.f) continue; const EnemyDef& ed = edef(e.type);
        vec3 c = e.pos; c.y = clampf(o.y - .25f, e.pos.y + ed.height * .25f, e.pos.y + ed.height * .85f); const vec3 v = c - o, fv = flat(v); const f32 gap = length(v) - ed.radius, beside = length(fv) - ed.radius, front = length(fv) < .3f ? 1.f : dot(normalize(fv), forward_of(p.yaw)), facing = beside < 1.4f && std::fabs(v.y) < 1.7f ? front : dot(normalize(v), d);
        if (gap > MELEE_REACH - .35f || facing < (beside < .6f ? .15f : beside < 1.4f ? .5f : .72f) || s.world.blocked(o, c, COL_BLOCKS_BULLETS)) continue;
        if (facing - gap * .2f > score) { score = facing - gap * .2f; best = i; at = c - normalize(v) * ed.radius * .6f; }
    }
    if (best >= 0) {
        const Enemy& e = s.enemies[best]; f32 t; HitPart q; if (ray_enemies(s, o, d, MELEE_REACH, t, q, ~(1ull << best), .08f) == best) { part = q; at = o + d * t; }
        else if ((e.flags & EF_SHIELD_UP) && dot(forward_of(e.yaw), normalize(flat(o - e.pos))) > .35f) part = HIT_SHIELD;
        const f32 dmg = weapon_damage(k, 0) * part_factor(part, wdef(k.id)); hit_event(s, e, part, at, d, pid, dmg); claim(s, pid, e, part, k.id, dmg, at, d, Hurt::Melee); m.b = 1; m.pos = at;
    } else if (const RayHit h = s.world.ray(o, d, MELEE_REACH - .3f); h.hit) { m.b = 2; m.pos = h.pos; s.emit({Ev::Impact, (i16)pid, -1, (u32)h.surface, h.pos, h.normal, 0}); }
    s.emit(m);
}

// Where a claymore would go: into the cart in front of us, else on the floor a step ahead.
bool claymore_spot(const Sim& s, const Player& p, vec3& pos, int& cart) {
    const vec3 o = p.eye_pos(), d = p.look(), f = forward_of(p.yaw); cart = -1; f32 best = REACH_CART + .3f;
    for (int i = 0; i < MAX_CARTS; i++) if (s.carts[i].active && std::fabs(s.carts[i].body.pos.y - p.body.pos.y) < 1.4f) { const vec3 v = flat(s.carts[i].body.pos - p.body.pos); const f32 l = length(v); if (l < best && dot(v / std::max(l, .01f), f) > .75f) { best = l; cart = i; } }      // not one that stands under the walkway
    if (cart >= 0) { pos = s.carts[cart].body.pos; return true; }
    const RayHit a = s.world.ray(o, d, 1.9f, COL_BLOCKS_MOVE); if (a.hit && a.normal.y > .7f) { pos = a.pos; return true; }
    const vec3 q = a.hit ? a.pos + a.normal * .14f : o + d * 1.5f; const RayHit g = s.world.ray(q, {0, -1, 0}, 2.6f, COL_BLOCKS_MOVE); if (!g.hit || g.pos.y < p.body.pos.y - 1.25f) return false;      // over the railing onto the top of a shelf: nobody gets it back from there
    pos = g.pos; return true;
}
} // namespace
bool sim_place_spot(const Sim& s, int pid, vec3& pos, f32& yaw, int& cart) {
    cart = -1; if (pid < 0 || pid >= SIM_PLAYERS || !s.priv) return false;
    const Player& p = s.players[pid]; yaw = p.yaw; return p.act == Act::PlaceSentry ? sentry_spot(s, p, pos) : claymore_spot(s, p, pos, cart);
}
namespace {
bool can_reload(const WeaponSlot& w) { return w.id != WeaponId::None && w.reserve > 0 && wdef(w.id).mag > 0 && (int)w.mag < weapon_mag_size(w); }
void start_reload(Player& p, PlayerLocal& l) {
    const WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id); p.marking = false;
    if (d.mode == FireMode::Pump) act_start(p, l, Act::ShellIn, w.mag == 0 ? d.reload_empty_s : d.reload_s);
    else act_start(p, l, w.mag == 0 ? Act::ReloadEmpty : Act::Reload, w.mag == 0 ? d.reload_empty_s : d.reload_s);
}
void draw_gun(Player& p, PlayerLocal& l, f32 k = 1.f) { act_start(p, l, Act::Draw, wdef(p.held().id).draw_s * k); p.ads = 0; p.bloom = 0; l.spray = l.burst_left = 0; l.fire_buf = 0; p.next_shot = 0; l.want_slot = -1; }
void swap_to(Player& p, PlayerLocal& l, int slot) { l.slot_chambered[p.cur] = p.chambered; p.cur = (u8)slot; p.chambered = l.slot_chambered[slot]; draw_gun(p, l); }

// The host changes what we carry (shops, the claw, the bench). Notice it here and bring the new thing up.
void watch_loadout(Player& p, PlayerLocal& l) {
    int go = -1; bool redraw = false;
    for (int i = 0; i < 2; i++) {
        WeaponSlot& w = p.weapons[i]; WeaponSlot& k = l.known[i];
        if (w.id != k.id) { l.slot_chambered[i] = w.mag > 0 || w.id == WeaponId::None; if (i == p.cur) { p.chambered = l.slot_chambered[i]; redraw = true; } else if (k.id == WeaponId::None) go = i; }
        else if (i == p.cur && (w.tier != k.tier || w.attach != k.attach)) redraw = true;
        k = w;
    }
    if (p.weapons[p.cur].id == WeaponId::None && p.weapons[1 - p.cur].id != WeaponId::None) go = 1 - p.cur;
    if (go >= 0 && go != p.cur) swap_to(p, l, go); else if (redraw) draw_gun(p, l);
    if (!p.chambered && p.held().mag > 0 && p.act == Act::None) act_start(p, l, Act::Cycle, wdef(p.held().id).cls == WeaponClass::Crossbow ? .9f : .4f);     // a gun that was put away half worked, or an empty one that a shop filled up
}
} // namespace

// Is this pane one of the windows in the roof? In the store that is all glass that lies flat above 4 m. Other maps say it: marker "opening" with c = 1, a and b = half sizes.
static bool in_the_roof(const Sim& s, vec3 pos, vec3 normal) {
    if (std::fabs(normal.y) < .7f || !s.map) return false;
    bool said = false; for (const Marker& k : s.map->markers) if (k.kind == "opening") { said = true; const vec3 d = pos - k.pos; const f32 c = std::cos(k.yaw), n = std::sin(k.yaw); if (k.c > .5f && std::fabs(d.y) < 1.f && std::fabs(d.x * c - d.z * n) < k.a + .3f && std::fabs(d.x * n + d.z * c) < k.b + .3f) return true; }
    return !said && pos.y >= 4.f;
}
// The first bullet through a pane of glass makes it burst. Skylights belong to the host: once shot out, the rain comes in for everybody. pid -1 = the host itself: an enemy's bullet or a blast.
void break_pane(Sim& s, int pid, i32 box, vec3 pos, vec3 normal) {
    auto& seen = pv(s).glass_shot; if (box < 0 || box >= (i32)s.world.statics.size() || std::find(seen.begin(), seen.end(), box) != seen.end()) return;
    seen.push_back(box); s.emit({Ev::GlassBreak, (i16)pid, -1, (u32)box, pos, normal}); if (!in_the_roof(s, pos, normal)) return;
    if (pid < 0) break_skylight(s, skylight_near(s, pos)); else { Request r{Request::BreakSkylight}; r.pos = pos; ask(s, pid, r); }
}
void sim_pane_gone(Sim& s, i32 box) { if (!s.priv) return; auto& seen = pv(s).glass_shot; if (box >= 0 && box < (i32)s.world.statics.size() && std::find(seen.begin(), seen.end(), box) == seen.end()) seen.push_back(box); }
std::span<const i32> sim_panes_gone(const Sim& s) { return s.priv ? std::span<const i32>(pv(s).glass_shot) : std::span<const i32>{}; }
f32 sim_stray_bullet(Sim& s, vec3 from, vec3 dir, f32 far) {
    if (!s.host || !finite(from) || !finite(dir) || !(length2(dir) > .01f) || !(far > 0)) return 0;
    dir = normalize(dir); f32 gone = 0; int left = 2;                                       // two shelves or boxes, then it is spent; windows do not count
    for (int step = 0; step < 6; step++) {
        const RayHit h = s.world.ray(from + dir * gone, dir, far - gone); if (!h.hit) return far;
        s.emit({Ev::Impact, -1, -1, (u32)h.surface, h.pos, h.normal}); if (h.surface == Surface::Metal && is_car(s, h.index)) car_alarm(s, h.pos, .3f, -1);
        if (h.surface == Surface::Glass) break_pane(s, -1, h.index, h.pos, h.normal); else left--;
        if (!(h.flags & COL_THIN) || left < 0) return gone + h.t;
        gone += h.t_exit + .002f; if (gone >= far) return far;
    }
    return gone;
}

void act_start(Player& p, PlayerLocal& l, Act a, f32 len) { p.act = a; p.act_t = 0; p.act_len = len; l.act_marks = 0; }
bool act_can_break(const Player& p, const PlayerLocal& l) {
    switch (p.act) {
    case Act::Throw: return p.cook <= 0 && (l.act_marks & 2); case Act::ThrowSmoke: return l.act_marks & 2; case Act::Melee: return p.act_t > MELEE_HIT + .12f; case Act::Use: case Act::Revive: return false;
    case Act::Place: case Act::PlaceSentry: return p.act_t > PLACE_HIT || p.act_t <= PLACE_READY; case Act::UseCallin: return p.act_t > CALLIN_HIT; default: return true;
    }
}

void weapons_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; l.car_wait -= dt; flights_tick(s, pid, dt); if (p.stance == Stance::Dead) return;
    auto say = [&](Ev t, int b, u32 cc) { s.emit({t, (i16)pid, (i16)b, cc, p.eye_pos(), p.look(), 0}); };
    // ---- falling down and getting up change the gun in the hand
    const bool downed = p.stance == Stance::Downed;
    if (downed != l.was_down) {
        if (downed && p.cook > 0) { Request r{Request::ThrowFrag}; r.pos = p.eye_pos(); r.dir = {0, -1, 0}; r.f = p.cook; r.arg = 1; ask(s, pid, r); }                    // the live frag rolls out of the hand
        p.cook = 0; p.marking = false; p.reviving = -1; p.use_target = -1; p.use_t = 0; if (downed && wdef(p.weapons[p.cur].id).two_handed && p.weapons[1 - p.cur].id != WeaponId::None && !wdef(p.weapons[1 - p.cur].id).two_handed) swap_to(p, l, 1 - p.cur);
        p.chambered = p.held().mag > 0; draw_gun(p, l, 1.3f); l.was_down = downed; l.was_last = p.last_stand();
    }
    if (downed && p.last_stand() != l.was_last) { l.was_last = p.last_stand(); p.chambered = p.held().mag > 0; draw_gun(p, l, 1.1f); }      // his own gun has nothing left: the pistol comes out
    if (!downed) watch_loadout(p, l);
    const f32 hands = p.drink_t > 0 ? DRINK_HANDS : 1.f; const bool busy = p.stance == Stance::Mantle || p.stance == Stance::Climb || held_cart(s, pid) >= 0;   // both hands are needed elsewhere
    l.since_shot += dt; p.next_shot -= dt; if (l.since_shot > .07f) p.bloom = std::max(0.f, p.bloom * std::exp(-7.f * dt) - .5f * dt);
    const bool raising = l.sprint_out > 0 || l.sprinting || p.act == Act::Draw || p.act == Act::Cycle;
    if (c.pressed & BTN_FIRE) l.fire_buf = .17f; else if (!raising) l.fire_buf = std::max(0.f, l.fire_buf - dt); else if (l.fire_buf > 0) l.fire_buf = std::max(l.fire_buf - dt * .4f, 0.f);   // a click while the gun is still coming up is remembered
    l.melee_buf = (c.pressed & BTN_MELEE) ? .2f : l.melee_buf - dt;
    // The reload key counts also when the hands are still busy: with the bolt or the pump after a shot, a gun that is just coming up, the knife, a throw. Whoever shoots or takes the other gun has changed his mind.
    // While one gun goes down it is about the one that comes up. A click after it only counts when a round really leaves: too early with the bolt still open it must not cost him the reload as well.
    if ((c.pressed & BTN_RELOAD) && can_reload(p.act == Act::Holster && l.want_slot >= 0 ? p.weapons[l.want_slot] : p.held()) && p.act != Act::Reload && p.act != Act::ReloadEmpty && p.act != Act::ShellIn) { l.reload_buf = .3f; l.fire_buf = 0; } else if (p.act == Act::None) l.reload_buf -= dt;
    if (downed || busy || (c.pressed & (BTN_WEAPON_1 | BTN_WEAPON_2 | BTN_WEAPON_NEXT))) l.reload_buf = 0;

    // ---- the action in progress
    auto at = [&](int bit, f32 t) { if (p.act_t < t || (l.act_marks >> bit & 1)) return false; l.act_marks |= (u8)(1u << bit); return true; };
    if (p.act != Act::None && p.act != Act::Throw && p.act != Act::ThrowSmoke) p.act_t += dt * (p.act == Act::Fire || p.act == Act::Use || p.act == Act::Revive || p.act == Act::Melee || p.act == Act::UseCallin ? 1.f : hands);
    switch (p.act) {
    case Act::Reload: case Act::ReloadEmpty: {
        WeaponSlot& w = p.held(); const f32 len = p.act_len;
        if (at(0, len * MAG_OUT_AT)) say(Ev::Reload, 0, (u32)w.id);
        if (at(1, len * MAG_IN_AT)) { const int take = std::min(weapon_mag_size(w) - (int)w.mag, (int)w.reserve); if (take > 0) { w.mag += (u16)take; w.reserve -= (u16)take; } say(Ev::Reload, 1, (u32)w.id); if (p.act == Act::Reload || wdef(w.id).cls == WeaponClass::Crossbow) p.chambered = w.mag > 0; }
        if (p.act == Act::ReloadEmpty && at(2, len * BOLT_AT)) { say(Ev::Reload, 2, (u32)w.id); p.chambered = w.mag > 0; }
        if (p.act_t >= len) act_start(p, l, Act::None, 0);
        break; }
    case Act::ShellIn: {                                                                    // one shell at a time; the trigger ends it early
        WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id); const bool stop = l.fire_buf > 0 && w.mag > 0;
        if (at(0, p.act_len * SHELL_IN_AT) && w.reserve > 0 && w.mag < weapon_mag_size(w)) { w.mag++; w.reserve--; say(Ev::Reload, 3, (u32)w.id); }
        if (stop && (p.chambered || (l.act_marks & 1))) { say(Ev::Reload, 4, (u32)w.id); if (p.chambered) act_start(p, l, Act::None, 0); else act_start(p, l, Act::Cycle, .42f); }
        else if (p.act_t >= p.act_len) { if (w.mag < weapon_mag_size(w) && w.reserve > 0) act_start(p, l, Act::ShellIn, d.reload_s); else if (!p.chambered) act_start(p, l, Act::Cycle, .45f); else act_start(p, l, Act::None, 0); }
        break; }
    case Act::Cycle: if (at(0, p.act_len * .3f)) say(Ev::Reload, 2, (u32)p.held().id); if (p.act_t >= p.act_len) { p.chambered = p.held().mag > 0; act_start(p, l, Act::None, 0); } break;
    case Act::Fire: if (p.act_t >= p.act_len) {
            const WeaponDef& d = wdef(p.held().id); const bool work = (d.mode == FireMode::Pump || (d.mode == FireMode::Bolt && d.cls != WeaponClass::Crossbow)) && p.held().mag > 0;
            if (work) act_start(p, l, Act::Cycle, 60.f / d.rpm - p.act_len); else act_start(p, l, Act::None, 0);
        } break;
    case Act::Holster: if (p.act_t >= p.act_len) { if (l.want_slot >= 0 && p.weapons[l.want_slot].id != WeaponId::None) swap_to(p, l, l.want_slot); else draw_gun(p, l); } break;
    case Act::Melee: if (at(0, MELEE_HIT)) knife(s, pid); if (p.act_t >= MELEE_LEN) act_start(p, l, Act::None, 0); break;
    case Act::Throw:                                                                        // marks: 1 arm swings, 2 frag has left
        if (!(l.act_marks & 1)) {
            p.act_t = std::min(p.act_t + dt * hands, THROW_READY); if (p.act_t > THROW_READY * .5f) p.cook += dt;
            if (p.cook >= FRAG_FUSE_S - .02f) { Request r{Request::ThrowFrag}; r.pos = p.eye_pos(); r.dir = p.look(); r.f = FRAG_FUSE_S; r.arg = 1; ask(s, pid, r); p.cook = 0; act_start(p, l, Act::None, 0); }   // held too long
            else if (!(c.down & BTN_FRAG) && p.act_t >= THROW_READY) l.act_marks |= 1;
        } else {
            p.act_t += dt * hands; if (p.cook > 0) p.cook += dt;
            if (at(1, THROW_LEAVE)) { Request r{Request::ThrowFrag}; r.pos = p.eye_pos() + p.look() * .3f; r.dir = p.look(); r.f = std::min(p.cook, FRAG_FUSE_S); ask(s, pid, r); p.cook = 0; say(Ev::Throw, (int)ProjKind::Frag, 0); }
            if (p.act_t >= THROW_LEN) act_start(p, l, Act::None, 0);
        } break;
    case Act::ThrowSmoke:                                                                   // the same swing. While he holds the key he waits with the can in his hand: nothing burns down
        if (!(l.act_marks & 1)) { p.act_t = std::min(p.act_t + dt * hands, THROW_READY); if (!(c.down & BTN_SMOKE) && p.act_t >= THROW_READY) l.act_marks |= 1; }
        else {
            p.act_t += dt * hands; if (at(1, THROW_LEAVE)) { Request r{Request::ThrowSmoke}; r.pos = p.eye_pos() + p.look() * .3f; r.dir = p.look(); ask(s, pid, r); say(Ev::Throw, (int)ProjKind::SmokeCan, 0); }
            if (p.act_t >= THROW_LEN) act_start(p, l, Act::None, 0);
        } break;
    case Act::Place:                                                                        // held: its lines show where it would point. Released: down it goes
        if (!(l.act_marks & 2)) { if (c.down & BTN_CLAYMORE) p.act_t = std::min(p.act_t, PLACE_READY); else l.act_marks |= 2; }
        if (at(0, PLACE_HIT)) { vec3 pos; int cart; if (claymore_spot(s, p, pos, cart)) { Request r{Request::PlaceClaymore}; r.pos = pos; r.f = p.yaw; r.target = (i16)cart; ask(s, pid, r); } else say(Ev::Denied, (int)Deny::NoRoom, 0); }
        if (p.act_t >= PLACE_LEN) act_start(p, l, Act::None, 0);
        break;
    case Act::PlaceSentry:                                                                  // the same with a sentry gun: held, it shows where it would stand
        if (!(l.act_marks & 2)) { if (c.down & BTN_SENTRY) p.act_t = std::min(p.act_t, PLACE_READY); else l.act_marks |= 2; }
        if (at(0, PLACE_HIT)) { vec3 pos; if (sentry_spot(s, p, pos)) { Request r{Request::PlaceSentry}; r.pos = pos; r.f = p.yaw; ask(s, pid, r); } else say(Ev::Denied, (int)Deny::NoRoom, 0); }
        if (p.act_t >= PLACE_LEN) act_start(p, l, Act::None, 0);
        break;
    case Act::UseCallin: if (at(0, CALLIN_HIT) && l.callin_slot >= 0) { Request r{Request::CallIn}; r.arg = (u16)l.callin_slot; r.pos = p.mark_pos; r.dir = forward_of(p.yaw); ask(s, pid, r); l.callin_slot = -1; }
        if (p.act_t >= CALLIN_LEN) act_start(p, l, Act::None, 0);
        break;
    case Act::Medkit: if (at(0, p.act_len * .8f)) ask(s, pid, {Request::UseMedkit}); if (p.act_t >= p.act_len) act_start(p, l, Act::None, 0); break;
    case Act::Draw: case Act::Inspect: if (p.act_t >= p.act_len) act_start(p, l, Act::None, 0); break;
    default: break;                                                                         // Use and Revive end in use_player_tick
    }

    // ---- new actions, the most urgent first. Starting one stops whatever may be stopped; a reload stopped after the magazine went in keeps its rounds.
    if (!busy && act_can_break(p, l)) {
        int want = -1; if (c.pressed & BTN_WEAPON_1) want = 0; if (c.pressed & BTN_WEAPON_2) want = 1; if (c.pressed & BTN_WEAPON_NEXT) want = 1 - p.cur;        // the many notches of one turn of the wheel arrive here as one press, see controls.cpp
        const bool reloading = p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn; auto begin = [&](Act a, f32 len) { if (reloading) say(Ev::Reload, 4, (u32)p.held().id); p.marking = p.marking && a == Act::UseCallin; act_start(p, l, a, len); };
        if (want >= 0 && !p.last_stand() && p.weapons[want].id != WeaponId::None && !(downed && wdef(p.weapons[want].id).two_handed)) {
            if (p.act == Act::Holster) l.want_slot = (i8)want; else if (want != p.cur) { l.want_slot = (i8)want; begin(Act::Holster, .08f + wdef(p.held().id).draw_s * .28f); }
        }
        const bool idle = p.act != Act::Holster && p.act != Act::Throw && p.act != Act::ThrowSmoke && p.act != Act::Melee;
        if (!downed && idle) {
            if (l.melee_buf > 0) { l.melee_buf = 0; begin(Act::Melee, MELEE_LEN); }
            else if ((c.pressed & BTN_FRAG)) { if (p.frags > 0) { begin(Act::Throw, THROW_LEN); p.cook = 0; } else say(Ev::Denied, (int)Deny::Empty, 0); }
            else if (c.pressed & BTN_SMOKE) { if (p.smokes > 0) begin(Act::ThrowSmoke, THROW_LEN); else say(Ev::Denied, (int)Deny::Empty, 0); }
            else if ((c.pressed & BTN_CLAYMORE)) { if (p.claymores > 0) begin(Act::Place, PLACE_LEN); else say(Ev::Denied, (int)Deny::Empty, 0); }
            else if (c.pressed & BTN_SENTRY) { if (p.sentries > 0) begin(Act::PlaceSentry, PLACE_LEN); else say(Ev::Denied, (int)Deny::Empty, 0); }
            else if ((c.pressed & BTN_MEDKIT)) { if (p.medkits > 0 && p.health < PLAYER_HP) begin(Act::Medkit, MEDKIT_S); else say(Ev::Denied, (int)(p.medkits ? Deny::Full : Deny::Empty), 0); }
            else if (c.pressed & (BTN_CALLIN_Q | BTN_CALLIN_E)) {
                const int slot = (c.pressed & BTN_CALLIN_Q) ? 0 : 1; const CallinId id = p.callins[slot];
                if (id == CallinId::None) say(Ev::Denied, (int)Deny::Empty, 0);
                else if (CALLINS[(int)id].needs_target && !(p.marking && l.callin_slot == slot)) { p.marking = true; l.callin_slot = (i8)slot; if (reloading) begin(Act::UseCallin, 0); act_start(p, l, Act::None, 0); }
                else { l.callin_slot = (i8)slot; p.marking = false; begin(Act::UseCallin, CALLIN_LEN); }
            }
        }
        if (p.act == Act::None || p.act == Act::Fire || p.act == Act::Inspect || (p.act == Act::Cycle && l.reload_buf > 0 && p.chambered)) {
            const WeaponSlot& w = p.held(); const bool empty = w.mag == 0 && l.since_shot > .16f, shoots = l.fire_buf > 0 && w.mag > 0 && p.chambered && !(c.pressed & BTN_RELOAD);      // shoots: he has clicked after the reload key, and the gun is ready for it now
            if (can_reload(w) && !p.marking && !shoots && ((c.pressed & BTN_RELOAD) || l.reload_buf > 0 || (empty && p.act == Act::None))) { l.reload_buf = 0; start_reload(p, l); }
            else if ((c.pressed & BTN_INSPECT) && p.act == Act::None && !downed) act_start(p, l, Act::Inspect, 2.8f);
        }
    }
    // ---- marking a place for shells or bombs: the spot follows the crosshair, fire confirms, aim cancels
    if (p.marking) {
        const vec3 o = p.eye_pos(), d = p.look(); RayHit h = s.world.ray(o, d, 60.f, COL_BLOCKS_MOVE); vec3 q = h.hit ? h.pos + h.normal * .2f : o + d * 60.f; const RayHit g = s.world.ray(q + vec3{0, .05f, 0}, {0, -1, 0}, 40.f, COL_BLOCKS_MOVE); p.mark_pos = g.hit ? g.pos : q;
        if (c.pressed & BTN_FIRE) { p.marking = false; l.fire_buf = 0; act_start(p, l, Act::UseCallin, CALLIN_LEN); } else if ((c.pressed & BTN_ADS) || downed || busy || p.callins[std::max<int>(0, l.callin_slot)] == CallinId::None) { p.marking = false; l.callin_slot = -1; }
        if (l.fire_buf > 0) l.fire_buf = 0;
    }

    // ---- aiming down the sights
    WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id);
    const bool may_aim = !busy && !p.marking && !l.sprinting && l.sprint_out <= .05f && d.cls != WeaponClass::Melee && (p.act == Act::None || p.act == Act::Fire || p.act == Act::Cycle || (p.act == Act::Draw && p.act_t > p.act_len * .55f) || ((p.act == Act::Reload || p.act == Act::ReloadEmpty) && p.act_t > p.act_len * RELOAD_FREE_AT) || p.act == Act::Inspect);
    const f32 ads_s = std::max(.05f, d.ads_s * ((w.attach & ATT_SCOPE) ? 1.25f : 1.f) / hands); const bool aim = may_aim && (c.down & BTN_ADS); if (aim && p.act == Act::Inspect) act_start(p, l, Act::None, 0);
    p.ads = aim ? std::min(1.f, p.ads + dt / ads_s) : std::max(0.f, p.ads - dt / (ads_s * .8f));

    // ---- the trigger
    const bool gun_up = !busy && !p.marking && !l.sprinting && l.sprint_out <= 0 && d.cls != WeaponClass::Melee && p.act != Act::Holster && p.act != Act::Melee && p.act != Act::Throw && p.act != Act::ThrowSmoke && p.act != Act::Place && p.act != Act::PlaceSentry && p.act != Act::UseCallin && p.act != Act::Medkit && p.act != Act::Revive && p.act != Act::Use && p.act != Act::ShellIn
        && !(p.act == Act::Draw && p.act_t < p.act_len * .8f) && !((p.act == Act::Reload || p.act == Act::ReloadEmpty) && p.act_t < p.act_len * RELOAD_FREE_AT);
    const bool automatic = d.mode == FireMode::Auto; bool pull = automatic ? (c.down & BTN_FIRE) || l.fire_buf > 0 : l.fire_buf > 0 || l.burst_left > 0;
    if (gun_up && pull && w.mag == 0) {
        l.burst_left = 0; if (w.reserve == 0 && (c.pressed & BTN_FIRE) && l.since_shot > .2f) { l.since_shot = 0; l.fire_buf = 0; say(Ev::DryFire, (int)w.id, 0); }
        pull = false;
    }
    if (d.spin_s > 0) { const bool turning = gun_up && (pull || (c.down & BTN_ADS)); l.spin = clampf(l.spin + (turning ? dt / d.spin_s : -dt / (d.spin_s * 1.6f)), 0.f, 1.f); if (l.spin < 1.f) pull = false; } else l.spin = 0; p.spin = l.spin;      // the barrels have to turn first. Whoever aims lets them turn, then the first round comes at once
    if (!gun_up) l.burst_left = 0;
    if (!w.mag || !gun_up) p.next_shot = std::max(p.next_shot, 0.f);
    if (gun_up && pull && p.chambered) {
        if (p.next_shot < -dt) p.next_shot = 0;                                             // the trigger was up: no saved-up shots
        for (int n = 0; n < 3 && p.next_shot <= 0 && w.mag > 0 && p.chambered; n++) {       // the rest of the interval carries over, so 980 rounds a minute are 980, not 900
            fire_shot(s, pid); l.reload_buf = 0; p.next_shot += d.mode == FireMode::Pump || d.mode == FireMode::Bolt ? .1f : 60.f / d.rpm; l.fire_buf = 0;
            if (!automatic) { if (d.burst > 1 && (l.burst_left = l.burst_left > 0 ? l.burst_left - 1 : d.burst - 1) == 0) p.next_shot += d.gap_s - 60.f / d.rpm; if (l.burst_left == 0) break; }      // a moment between two bursts
        }
    } else if (p.next_shot < -dt) p.next_shot = -dt;
}
} // namespace bf
