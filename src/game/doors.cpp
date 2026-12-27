// Black Friday - doors, the ground outside them, and the cars there: steel doors that swing open and ring, glass doors that slide, which door a crowd takes, alarms of cars that were hit.
#include "game/rules.h"
namespace bf {
namespace {
constexpr f32 SWING_S = .25f, CLOSE_S = .55f, SLIDE_S = .7f, PASSABLE = .6f;                // how long leaves take, and how far open a steel door must be before somebody fits through
constexpr f32 BELL_S = 6.f, CLEAR_M = 3.f, GLASS_M = 3.6f, HALF_THICK = .06f;
constexpr f32 ALARM_S = 8.f, ALARM_GAP_S = 20.f, ALARM_CALM_S = 60.f, ALARM_M = 25.f;       // a player can set off the next car after 20 s; a stray bullet of the enemies only after a quiet minute
struct Local { f32 along, across, up; };                                                    // a place as seen from a door: along its width, in front (+) or behind (-), above the sill
Local seen_from(const DoorState& d, vec3 p) { const vec3 v = p - d.pos; return {dot(v, right_of(d.yaw)), dot(v, forward_of(d.yaw)), v.y}; }
bool within(const DoorState& d, const Local& l, f32 side, f32 deep) { return std::fabs(l.along) < d.width * .5f + side && std::fabs(l.across) < deep && l.up > -1.f && l.up < d.height + .6f; }
// Somebody who walks along the wall does not open anything; somebody who walks into it does. `soon` = how early the push comes.
bool pushes(const DoorState& d, vec3 pos, vec3 want, f32 radius, f32 soon) {
    const Local l = seen_from(d, pos); if (!within(d, l, .15f, radius + HALF_THICK + .2f + soon)) return false;
    const f32 in = dot(want, forward_of(d.yaw)); return (l.across > 0 ? -in : in) > .2f;
}
void swing(DoorState& d, f32 dt) { const f32 s = d.kind == DOOR_GLASS ? SLIDE_S : d.want_open ? SWING_S : CLOSE_S; d.open = d.kind == DOOR_ROLLUP ? 1.f : sat(d.open + (d.want_open ? dt : -dt) / s); }
int cell_of(const NavGrid& n, vec3 p) { const int i = (int)std::floor((p.x - n.origin.x) / n.cell), k = (int)std::floor((p.z - n.origin.z) / n.cell); return i < 0 || k < 0 || i >= n.w || k >= n.h ? -1 : k * n.w + i; }
bool car_shape(const Obb& b) { const f32 l = std::max(b.half.x, b.half.z), w = std::min(b.half.x, b.half.z); return b.surface == Surface::Metal && l > 1.7f && l < 3.8f && w > .7f && w < 1.35f && b.center.y - b.half.y < .7f; }        // the body of a car, van or box truck; skips and trailers have other sizes
} // namespace

// ---- set-up, the same on every machine: door i is the same door everywhere ----
void doors_init(Sim& s) {
    SimPriv& v = pv(s); s.door_count = 0; for (DoorState& d : s.doors) d = DoorState{}; for (bool& r : v.door_rung) r = false;
    v.alarm_t = 0; v.alarm_wait = -ALARM_CALM_S; const auto list = s.map->find("door"); if (list.size() > MAX_DOORS) LOGW("map %s has %d doors, only the first %d work", s.map->name.c_str(), (int)list.size(), MAX_DOORS);
    for (const Marker* m : list) if (s.door_count < MAX_DOORS) {
        DoorState& d = s.doors[s.door_count++]; d.pos = m->pos; d.yaw = m->yaw; d.width = m->a > .3f ? m->a : 1.f; d.height = m->b > .3f ? m->b : 2.2f; d.kind = (u8)std::clamp((int)std::lround(m->c), 0, 2); d.want_open = d.kind == DOOR_ROLLUP; d.open = d.want_open ? 1.f : 0.f;
    }
    v.cars.clear(); for (i32 i = 0; i < (i32)s.world.statics.size(); i++) if (const Obb& b = s.world.statics[i]; car_shape(b) && s.map->field(s.map->zone_at(b.center))) v.cars.push_back(i);
}
void doors_to_world(Sim& s) {                                                               // a closed steel door is a wall
    for (int i = 0; i < s.door_count; i++) if (const DoorState& d = s.doors[i]; d.kind == DOOR_STEEL && d.open < PASSABLE) {
        Obb b; b.center = d.pos + vec3{0, d.height * .5f, 0}; b.half = {d.width * .5f, d.height * .5f, HALF_THICK}; b.yaw = d.yaw; b.surface = Surface::Metal; b.flags = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT; b.user = door_tag(i); s.world.dynamics.push_back(b);
    }
}
// Steel leaves fly away from whoever opens them: into the store when somebody comes from outside. Each machine sees that for itself in the tick in which the door starts to move.
static bool comes_from_outside(const Sim& s, const DoorState& d) {
    f32 best = 1e9f; bool out = false; auto look = [&](vec3 p) { if (const f32 m = dist(p, d.pos); m < best) { best = m; out = seen_from(d, p).across > 0; } };
    for (const Player& p : s.players) if (p.alive()) look(p.body.pos);
    for (const Enemy& e : s.enemies) if (e.alive() && e.state != EState::Rappel) look(e.pos);
    for (const Cart& c : s.carts) if (c.active) look(c.body.pos);
    return out;
}
void doors_swing(Sim& s, f32 dt) { for (int i = 0; i < s.door_count; i++) { DoorState& d = s.doors[i]; if (d.kind == DOOR_STEEL && d.want_open && d.open <= 0) d.inward = comes_from_outside(s, d); swing(d, dt); } }

// ---- the ground outside: every place an enemy can reach without going through a door ----
bool outdoors(const Sim& s, vec3 p) { const auto& v = pv(s); if (!s.nav || v.outside.empty()) return false; const int c = cell_of(*s.nav, p); return c >= 0 && v.outside[(size_t)c]; }
const NavGrid::Flow* sim_door_flow(Sim& s, int door) {
    if (!s.nav || door < 0 || door >= s.door_count) return nullptr;
    auto& f = pv(s).door_flow[door]; if (!f.dist.empty()) return &f;
    // Going through another door on the way counts as a long detour, so the field leads around the building instead of through it.
    NavGrid& n = *s.nav; const auto& in = pv(s).doorway; std::vector<std::pair<size_t, u8>> old; if (in.size() <= n.cost.size()) for (size_t c = 0; c < in.size(); c++) if (in[c] && in[c] != door + 1) { old.push_back({c, n.cost[c]}); n.cost[c] = 255; }
    n.flow(n.nearest(s.doors[door].pos, .4f), f, .4f); for (const auto& [c, cost] : old) n.cost[c] = cost;
    return f.dist.empty() ? nullptr : &f;
}
void outside_init(Sim& s) {
    SimPriv& v = pv(s); const NavGrid& n = *s.nav; const size_t cells = (size_t)n.w * (size_t)n.h; v.outside.assign(cells, 0); v.doorway.clear(); for (auto& f : v.door_flow) f = {}; for (int& w : v.door_first) w = 1; for (SpawnPoint& q : v.spawns) q.ways.clear();
    if (!s.door_count || n.clearance.size() < cells || !s.map->has_field()) return;         // no lot before the doors: whoever comes in is inside at once
    auto& shut = v.doorway; shut.assign(cells, 0); for (int i = 0; i < s.door_count; i++) { const DoorState& d = s.doors[i]; const int r = (int)std::ceil((d.width * .5f + 1.5f) / n.cell); const int c = cell_of(n, d.pos); if (c < 0) continue; for (int k = -r; k <= r; k++) for (int j = -r; j <= r; j++) { const int x = c % n.w + j, z = c / n.w + k; if (x < 0 || z < 0 || x >= n.w || z >= n.h) continue; const Local l = seen_from(d, n.origin + vec3{(x + .5f) * n.cell, 0, (z + .5f) * n.cell}); if (std::fabs(l.along) < d.width * .5f + .7f && std::fabs(l.across) < .42f) shut[(size_t)(z * n.w + x)] = (u8)(i + 1); } }
    vec3 home; f32 yaw; player_spawn_point(s, 0, home, yaw); const int inside = cell_of(n, n.nearest(home, .4f)); std::vector<u8> seen(cells, 0); std::vector<int> reach;
    for (const SpawnPoint& q : v.spawns) if (q.kind < 2) {
        const int start = cell_of(n, q.pos); if (start < 0 || seen[(size_t)start]) continue;
        reach.assign(1, start); seen[(size_t)start] = 1; bool open = false;
        for (size_t at = 0; at < reach.size(); at++) {
            const int c = reach[at], x = c % n.w, z = c / n.w; open |= c == inside;
            for (const auto [dx, dz] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) { const int a = x + dx, b = z + dz; if (a < 0 || b < 0 || a >= n.w || b >= n.h) continue; const size_t k = (size_t)(b * n.w + a); if (seen[k] || shut[k] || !n.clearance[k] || (!n.height.empty() && std::fabs(n.height[k] - n.height[(size_t)c]) > .45f)) continue; seen[k] = 1; reach.push_back((int)k); }
        }
        if (!open) for (int c : reach) v.outside[(size_t)c] = 1;                            // an entrance without a door: from there the whole store lies open, and the straight way is the right one
    }
    // Which doors lead in from here? Those that can be reached without going through another one first.
    for (SpawnPoint& q : v.spawns) if (q.kind < 3) {
        const vec3 from = q.kind == 2 ? n.nearest(q.pos, .4f) : q.pos; if (!outdoors(s, from)) continue;
        for (int i = 0; i < s.door_count; i++) if (s.doors[i].height > 1.95f) {          // a roll-up door that hangs lower is no way in for people who walk upright
            const NavGrid::Flow* f = sim_door_flow(s, i); const int c = cell_of(n, from); if (!f || f->dist[(size_t)c] == 65535) continue;
            vec3 p = from; bool clean = true, there = false; for (int k = 0; k < 1500 && clean && !there; k++) { const vec3 dir = n.flow_dir(*f, p); if (length2(dir) < .01f) break; p += dir * .3f; there = within(s.doors[i], seen_from(s.doors[i], {p.x, s.doors[i].pos.y, p.z}), .3f, 1.f); for (int o = 0; o < s.door_count && clean && !there; o++) clean = o == i || !within(s.doors[o], seen_from(s.doors[o], {p.x, s.doors[o].pos.y, p.z}), .3f, .4f); }
            if (clean && (there || dist_xz(p, s.doors[i].pos) < 1.2f)) q.ways.push_back({(i8)i, f->dist[(size_t)c] * .1f * n.cell});
        }
    }
    // A door belongs to the entrance next to it and is used from the same wave on: the lot sends nobody to the side doors before the side has had its first wave.
    for (int i = 0; i < s.door_count; i++) { f32 near = 1e9f; for (const SpawnPoint& q : v.spawns) if (q.kind < 2) for (const DoorWay& w : q.ways) if (w.door == i && w.dist < near) { near = w.dist; v.door_first[i] = std::max(1, q.first_wave); } }
}
// A crowd at the front does not queue at one opening: each picks a door that is about as short as the best one, and rather one where few are heading already.
int choose_door(Sim& s, const SpawnPoint& q, EnemyType t) {
    int pid; nearest_player(s, q.pos, &pid); if (pid < 0 || q.ways.empty() || t == EnemyType::Marksman) return -1;
    const vec3 goal = s.players[pid].body.pos; if (outdoors(s, goal)) return -1;
    int heading[MAX_DOORS] = {}; for (const Enemy& e : s.enemies) if (e.hostile() && e.door >= 0) heading[e.door]++;
    const int wave = std::max(1, s.wave.number); auto far = [&](const DoorWay& w) { return pv(s).door_first[w.door] > wave || s.doors[w.door].width < edef(t).radius * 2.f + .25f ? 1e9f : w.dist + 1.2f * dist_xz(s.doors[w.door].pos, goal); };
    f32 best = 1e9f, sum = 0; for (const DoorWay& w : q.ways) best = std::min(best, far(w));
    if (best > 1e8f) return -1;
    auto weight = [&](const DoorWay& w) { const f32 extra = far(w) - best; return extra > 18.f ? 0.f : std::exp(-extra / 9.f) / (1.f + 1.4f * (f32)heading[w.door]); }; for (const DoorWay& w : q.ways) sum += weight(w);
    f32 r = s.rng.f01() * sum; for (const DoorWay& w : q.ways) if (const f32 k = weight(w); k > 0 && (r -= k) <= 0) return w.door;
    for (const DoorWay& w : q.ways) if (far(w) <= best) return w.door;
    return -1;
}

// ---- opening ----
static void open_door(Sim& s, int i, bool enemy, int pid) {
    DoorState& d = s.doors[i]; const bool now = !d.want_open, first = enemy && !pv(s).door_rung[i]; if (!now && !first) return;
    d.want_open = true; if (enemy) pv(s).door_rung[i] = true;
    const bool bell = first && d.kind == DOOR_STEEL; if (bell) d.ring = BELL_S;
    s.emit({Ev::DoorOpen, (i16)i, (i16)enemy, bell, d.pos + vec3{0, d.height * .5f, 0}, forward_of(d.yaw), now ? 1.f : 0.f}); if (!enemy && now) sim_noise(s, d.pos, 9.f, pid);
}
bool door_reach(const Sim& s, int pid, int i, f32 slack) { if (i < 0 || i >= s.door_count) return false; const DoorState& d = s.doors[i]; const Local l = seen_from(d, s.players[pid].body.pos); return within(d, l, .5f + slack, 1.9f + slack); }
bool door_request(Sim& s, int pid, int i) {                                                 // F, or walking into it
    if (i < 0 || i >= s.door_count || s.doors[i].kind != DOOR_STEEL || !s.players[pid].alive() || !door_reach(s, pid, i, REACH_SLACK)) return false;
    if (!s.doors[i].want_open) open_door(s, i, false, pid);
    return true;
}
// On the owner's machine: does this player walk against a closed door? A runner pushes a little earlier, so the door is out of the way in time and nobody bounces off it.
int door_pushed(const Sim& s, const Player& p, vec3 wish, bool cart) {
    if (length2(wish) < .01f || !p.can_fight()) return -1;
    const vec3 dir = normalize(wish); const f32 v = std::max(0.f, dot(flat(p.body.vel), dir));
    for (int i = 0; i < s.door_count; i++) if (const DoorState& d = s.doors[i]; d.kind == DOOR_STEEL && !d.want_open && pushes(d, p.body.pos, dir, p.body.radius, .05f + v * .17f + (cart ? 1.35f : 0.f))) return i;
    return -1;
}
void doors_wave(Sim& s) { for (bool& r : pv(s).door_rung) r = false; }                      // a new wave: every bell may ring once more

void doors_tick(Sim& s, f32 dt) {
    SimPriv& v = pv(s); const bool rest = s.wave.phase == Phase::Prep || s.wave.phase == Phase::Victory;
    for (int i = 0; i < s.door_count; i++) {
        DoorState& d = s.doors[i]; d.ring = std::max(0.f, d.ring - dt); const f32 near_m = d.kind == DOOR_GLASS ? GLASS_M : CLEAR_M; bool close_by = false;
        auto other_floor = [&](vec3 p) { return std::fabs(p.y - d.pos.y) > 2.85f; };      // whoever walks in the office or the loft does not open the doors below
        for (const Player& p : s.players) if (p.alive() && !other_floor(p.body.pos)) close_by |= dist(p.body.pos, d.pos) < near_m;
        for (Enemy& e : s.enemies) {
            if (!e.alive() || e.state == EState::Rappel || std::fabs(e.pos.x - d.pos.x) > 6.f || std::fabs(e.pos.z - d.pos.z) > 6.f || other_floor(e.pos)) continue;
            close_by |= dist_xz(e.pos, d.pos) < near_m; const Local l = seen_from(d, {e.pos.x, std::min(e.pos.y, d.pos.y + d.height), e.pos.z}); const f32 r = std::min(edef(e.type).radius, .5f);
            if (e.door == i && within(d, l, .3f, 1.f)) e.door = -1;                          // through: from here it finds its own way
            if (d.kind == DOOR_GLASS || !e.hostile()) { if (d.kind == DOOR_STEEL && !d.want_open && pushes(d, e.pos, e.vel, r, .25f)) open_door(s, i, false, e.owner); continue; }
            if (d.want_open ? within(d, l, .1f, .45f) : pushes(d, {e.pos.x, d.pos.y, e.pos.z}, e.vel, r, .3f) || within(d, l, 0.f, r + HALF_THICK + .08f)) open_door(s, i, true, -1);
        }
        if (d.kind == DOOR_STEEL) for (const Cart& c : s.carts) if (c.active && dist_xz(c.body.pos, d.pos) < 2.2f && !(s.map->card.tall() && other_floor(c.body.pos))) { if (d.want_open) close_by |= within(d, seen_from(d, c.body.pos), .6f, 1.f); else if (length2(flat(c.body.vel)) > .3f && pushes(d, c.body.pos, c.body.vel, .5f, .1f)) open_door(s, i, false, c.pushed_by); }
        if (d.kind == DOOR_GLASS) d.want_open = close_by; else if (d.kind == DOOR_STEEL && rest && !close_by) d.want_open = false;
    }
    doors_swing(s, dt);
    for (int i = 0; i < MAX_ENEMIES; i++) if (Enemy& e = s.enemies[i]; e.door >= 0 && (s.tick + (u32)i) % 20 == 0) { int pid; nearest_player(s, e.pos, &pid); if (!e.hostile() || !outdoors(s, e.pos) || (pid >= 0 && outdoors(s, s.players[pid].body.pos))) e.door = -1; }       // got in another way, or the fight moved outside
    // ---- a howling car: whoever is near keeps looking at it
    v.alarm_wait = std::max(-ALARM_CALM_S, v.alarm_wait - dt); if (v.alarm_t > 0) { const f32 before = v.alarm_t; v.alarm_t = std::max(0.f, v.alarm_t - dt); if (std::ceil(before) != std::ceil(v.alarm_t) || before >= ALARM_S) sim_noise(s, v.alarm_pos, ALARM_M, -1); }
}

// ---- cars ----
bool is_car(const Sim& s, i32 box) { const auto& c = pv(s).cars; return box >= 0 && std::find(c.begin(), c.end(), box) != c.end(); }
bool car_alarm(Sim& s, vec3 at, f32 reach, int pid) {                                        // the nearest car within reach of a bullet hole or a blast goes off, unless one did a moment ago
    SimPriv& v = pv(s); if (v.alarm_wait > (pid >= 0 ? 0.f : ALARM_GAP_S - ALARM_CALM_S) || s.wave.phase == Phase::Lobby) return false;
    i32 best = -1; f32 near = 1e9f; for (i32 i : v.cars) { const Obb& b = s.world.statics[i]; const vec3 r = at - b.center; const f32 x = std::max(0.f, std::fabs(dot(r, right_of(b.yaw))) - b.half.x), z = std::max(0.f, std::fabs(dot(r, forward_of(b.yaw))) - b.half.z), y = std::max(0.f, std::fabs(r.y) - b.half.y - .8f), d = std::sqrt(x * x + y * y + z * z); if (d < near) { near = d; best = i; } }
    if (best < 0 || near > reach) return false;
    v.alarm_wait = ALARM_GAP_S; v.alarm_t = ALARM_S; v.alarm_pos = s.world.statics[best].center; s.emit({Ev::CarAlarm, (i16)pid, -1, 0, v.alarm_pos}); return true;
}
} // namespace bf
