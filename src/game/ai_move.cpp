// Black Friday - feet of the enemies: walking and making room, ways through the store, getting free again, and the places where one can hide.
#include "game/ai.h"
#include "game/falls.h"
namespace bf::ai {
constexpr f32 SQUARE = 4.f;                                  // spots are sorted into squares of this size
constexpr f32 EDGE_LOVE = 16.f;                             // so many meters of a way a bold one thinks an open edge is worth
constexpr f32 LEAN = .74f;                                   // one step out of a corner

vec3 lean_place(const Spot& c) { return c.low ? c.pos : c.pos + right_of(c.yaw) * ((f32)c.side * LEAN); }

// Once per match: where somebody can hide on this map, and which way he looks out from there.
void prepare(Sim& s) {
    AiWorld& w = *s.ai; w.ready = true; w.spots.clear(); w.lot.clear(); w.nests.clear(); if (!s.map || !s.nav) return;
    const NavGrid& n = *s.nav; std::vector<CoverPoint> all; find_cover(*s.map, n, all); w.spots.reserve(all.size());
    for (const CoverPoint& c : all) {
        Spot q; q.pos = c.pos; q.yaw = c.yaw; q.low = c.low; q.out = outdoors(s, c.pos);
        if (!c.low) {                                       // the side on which one step gives a view past the wall; the longer view wins
            f32 best = 2.5f; for (const f32 side : {-1.f, 1.f}) { const vec3 at = c.pos + right_of(c.yaw) * (side * LEAN); if (!n.walkable(at, .32f)) continue; const RayHit h = s.world.ray(at + vec3{0, 1.45f, 0}, forward_of(c.yaw), 30.f, COL_BLOCKS_SIGHT); const f32 view = h.hit ? h.t : 30.f; if (view > best) { best = view; q.side = side > 0 ? 1 : -1; } }
            if (!q.side) continue;                          // a hole with no view: good for nothing
        }
        w.spots.push_back(q);
    }
    w.posts.clear(); for (const Marker& k : s.map->markers) if (k.kind == "sniper_nest") { Spot q; q.pos = n.nearest(k.pos, .36f); q.yaw = k.yaw; q.low = true; q.out = outdoors(s, q.pos); if (dist_xz(q.pos, k.pos) < 1.5f) { w.posts.push_back((int)w.spots.size()); w.spots.push_back(q); } }
    w.rims = w.spots.size(); if (falls_on(s)) {              // bold places: right at the open edges, 1.3 m from each other
        vec3 at; f32 look; player_spawn_point(s, 0, at, look); NavGrid::Flow way; n.flow(n.nearest(at, .4f), way, .4f); const size_t first = w.spots.size();
        for (int c = 0; c < n.cells(); c++) if (n.height[(size_t)c] != NavGrid::NO_FLOOR && n.clearance[(size_t)c]) {
            vec3 p = n.middle(c); const f32 far = n.edge(p); if (far > .85f) continue; const vec3 in = n.inward(p); p += in * (.62f - far); if (length2(in) < .5f || !n.walkable(p, .4f) || std::fabs(n.edge(p) - .62f) > .12f || way_left(s, way, p) > 1e8f) continue;
            bool near = false; for (size_t i = first; i < w.spots.size() && !near; i++) near = dist(w.spots[i].pos, p) < 1.3f; if (near) continue;
            Spot q; q.pos = {p.x, n.floor_y(p), p.z}; q.yaw = yaw_from_dir(in); q.low = q.rim = true; q.out = outdoors(s, p); w.spots.push_back(q);
        }
    }
    w.glo = n.origin; w.gw = (int)std::ceil(n.w * n.cell / SQUARE) + 1; w.gh = (int)std::ceil(n.h * n.cell / SQUARE) + 1; w.cell_at.assign((size_t)(w.gw * w.gh) + 1, 0); w.cell_items.resize(w.spots.size());
    auto square = [&](vec3 p) { return std::clamp((int)((p.z - w.glo.z) / SQUARE), 0, w.gh - 1) * w.gw + std::clamp((int)((p.x - w.glo.x) / SQUARE), 0, w.gw - 1); };
    for (const Spot& q : w.spots) w.cell_at[(size_t)square(q.pos) + 1]++;
    for (size_t i = 1; i < w.cell_at.size(); i++) w.cell_at[i] += w.cell_at[i - 1];
    std::vector<int> fill(w.cell_at.begin(), w.cell_at.end() - 1); for (size_t i = 0; i < w.spots.size(); i++) w.cell_items[(size_t)fill[(size_t)square(w.spots[i].pos)]++] = (int)i;
    for (size_t i = 0; i < w.spots.size(); i++) if (w.spots[i].out) w.lot.push_back((int)i);
    // The squares once more, for those who search: the free place nearest to the middle of each that can be reached on foot.
    vec3 home; f32 yaw; player_spawn_point(s, 0, home, yaw); NavGrid::Flow from; n.flow(n.nearest(home, .4f), from, .4f); const int floors = (int)n.storeys.size(), each = w.gw * w.gh; w.stand.assign((size_t)(each * floors), vec3{0, -99, 0}); w.air.assign(w.stand.size(), 0); w.looked.assign(w.stand.size(), -1e3);
    for (int l = 0; l < floors; l++) for (int z = 0; z < w.gh; z++) for (int x = 0; x < w.gw; x++) {
        const vec3 mid = w.glo + vec3{((f32)x + .5f) * SQUARE, 0, ((f32)z + .5f) * SQUARE}; f32 best = 9; const size_t i = (size_t)(l * each + z * w.gw + x); vec3& at = w.stand[i];
        for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
            vec3 p = mid + vec3{(f32)a, 0, (f32)b} * 1.3f; const f32 k = dist_xz(p, mid); if (k >= best) continue;
            if (l) { const int c = n.cell_in(l, (int)std::floor((p.x - n.origin.x) / n.cell), (int)std::floor((p.z - n.origin.z) / n.cell)); if (c < 0 || n.height[(size_t)c] == NavGrid::NO_FLOOR) continue; p.y = n.height[(size_t)c]; }
            if (n.walkable(p, .5f) && way_left(s, from, p) < 1e8f) { best = k; at = {p.x, n.floor_y(p), p.z}; }
        }
        if (best < 9) w.air[i] = outdoors(s, at);
    }
    for (int i = 0; i < s.door_count; i++) { const DoorState& d = s.doors[i]; const vec3 f = forward_of(d.yaw); const bool a = outdoors(s, d.pos + f * 1.2f), b = outdoors(s, d.pos - f * 1.2f); w.out_side[i] = b && !a ? -1.f : 1.f; }
    // Long views for marksmen: from here he sees far in at least one direction.
    for (size_t i = 0; i < w.spots.size(); i++) {
        const Spot& q = w.spots[i]; const vec3 eye = lean_place(q) + vec3{0, 1.5f, 0}; f32 view = 0; for (const f32 a : {-.5f, -.2f, .1f, .4f}) { const RayHit h = s.world.ray(eye, forward_of(q.yaw + a), 60.f, COL_BLOCKS_SIGHT); view = std::max(view, h.hit ? h.t : 60.f); }
        if (view > 24.f) w.nests.push_back((int)i);
    }
}

void face(Turn& t, Enemy& e, vec3 dir, f32 speed) { if (length2(flat(dir)) > .01f) turn_to(e, yaw_from_dir(dir), speed, t.dt); }

// He wanted to walk and did not get anywhere: aside for half a second, wherever there is room, then a new way. When that did not help, he goes back the way he came: the hole he wants to get through is too narrow for him.
static void unstick(Turn& t, const Enemy& e, Mind& m, vec3 dir) {
    Sim& s = t.s; const NavGrid& n = *s.nav; const f32 r = body_radius(e.type), a0 = s.rng.range(0, PI * .25f); f32 best = -9; vec3 way{};
    for (int i = 0; i < 8; i++) {
        const f32 a = a0 + (f32)i * PI * .25f; const vec3 d{std::cos(a), 0, std::sin(a)}, at = e.pos + d * .8f; if (!n.walkable(at, r - .02f)) continue;
        f32 k = (m.stuck <= 1 ? dot(d, dir) * .5f : dot(d, m.free_dir) * -1.1f) + s.rng.range(0, .9f); for (const Enemy& q : s.enemies) if (&q != &e && solid(q) && apart(q.pos, at) < r + edef(q.type).radius + .1f) k -= .9f;
        if (k > best) { best = k; way = d; }
    }
    if (best <= -9) { const vec3 out = n.nearest(e.pos, r) - e.pos; way = length2(flat(out)) > .01f ? normalize(flat(out)) : -dir; }     // pressed into a corner: back to where the floor is free
    m.free_dir = way; m.free_t = s.rng.range(.3f, .6f); m.path.clear(); m.leg = 0; m.path_t = 0;
}

// Is it one of his own who keeps him from getting there?
static bool behind_somebody(const Sim& s, const Enemy& e, vec3 n) {
    for (const Enemy& q : s.enemies) { if (&q == &e || !solid(q) || !level(q.pos, e.pos)) continue; const vec3 to = flat(q.pos - e.pos); const f32 l = length(to); if (l < body_radius(e.type) + body_radius(q.type) + .4f && dot(to, n) > l * .25f) return true; }
    return false;
}

// Shopping carts and comrades who stand and shoot: the ways know nothing about them. Round the nearer side of it, where there is floor that goes on behind it, and on that side until he is past it. Between two walls he pushes the cart along instead.
static vec3 round_things(const Sim& s, const Enemy& e, Mind& m, vec3 n, f32 r, f32 dt) {
    const vec3 side{-n.z, 0, n.x}; vec3 way = n;
    auto past = [&](vec3 at, f32 wide) {
        const vec3 to = flat(at - e.pos); const f32 ahead = dot(to, n), off = dot(to, side), room = r + wide; if (ahead < -.1f || ahead > 1.8f || std::fabs(off) > room || !level(at, e.pos)) return false;
        if (!m.round) { const int end = off > 0 ? -1 : 1; auto floor_at = [&](int w) { const vec3 beside = at + side * ((f32)w * (room + .05f)); return s.nav->walkable(beside, r - .02f) && s.nav->straight(beside, beside + n * .6f, r - .02f); }; m.round = (i8)(floor_at(end) ? end : floor_at(-end) ? -end : 0); if (!m.round) return false; }
        const f32 w = m.round; m.round_t = .9f; way = normalize(n * std::max(.15f, (ahead - .4f) * .8f) + side * (w * (off * w > 0 ? 1.f : 1.25f - std::fabs(off) / room))); return true;
    };
    for (const Cart& c : s.carts) if (c.active && past(c.body.pos, .60f)) return way;
    if (m.job != Job::Stack && m.job != Job::Kick) for (const Enemy& q : s.enemies) if (&q != &e && q.alive() && q.rope_y < .6f && q.type != E::Drone && length2(flat(q.vel)) < .4f && past(q.pos, body_radius(q.type) + .16f)) return way;
    if ((m.round_t -= dt) <= 0) m.round = 0;
    return n;
}

// One tick of walking with collisions. `dir` may be zero. The velocity lives in the Enemy, so a cart or a blast can push it.
void walk(Turn& t, Enemy& e, Mind& m, vec3 dir, f32 speed) {
    Sim& s = t.s; const f32 r = body_radius(e.type); dir = flat(dir); m.walked = true; m.jam_t -= t.dt; if (m.hold_t > 0) { m.hold_t -= t.dt; dir = {}; }
    if (m.free_t > 0) { m.free_t -= t.dt; dir = m.free_dir; speed = std::max(speed, edef(e.type).speed_walk); }
    if (lame(e)) speed = std::min(speed, LAME_SPEED);
    const bool deep = falls_on(s), thrown = deep && shoved(s, e); if (thrown) dir = {};      // on a map with edges: pushed, he finds no hold for a moment
    const bool go = length2(dir) > 1e-4f && speed > .05f; vec3 want{};
    if (go) { m.dir = damp(m.dir, normalize(dir), 12.f, t.dt); want = length2(m.dir) > .04f ? normalize(m.dir) : normalize(dir); if (m.free_t <= 0) want = round_things(s, e, m, want, r, t.dt); want *= speed; } else m.dir = {};
    // Room for each other: a hard push when they touch, a soft one within arm's reach while they walk, so that nobody steps on somebody's heels.
    const f32 slack = m.corner_t > 0 || m.job == Job::Stack || m.job == Job::Kick ? .15f : .8f;
    for (const Enemy& q : s.enemies) {
        if (&q == &e || !solid(q) || !level(q.pos, e.pos)) continue;
        vec3 a = flat(e.pos - q.pos); if (length2(a) < 1e-6f) a = vec3{std::cos((f32)e.id * 2.4f), 0, std::sin((f32)e.id * 2.4f)} * .01f;      // exactly in the same place: each goes his own way
        const f32 touch = r + body_radius(q.type) + .14f, soft = touch + (go ? slack : 0.f), l2 = length2(a); if (l2 > soft * soft) continue;
        const f32 l = std::sqrt(l2); if (l < touch) want += a * ((touch - l) * 7.f / l); else want += a * ((soft - l) / (soft - touch) / l * std::min(1.1f, speed * .4f));
    }
    for (const Player& p : s.players) if (p.alive() && level(p.body.pos, e.pos)) { const vec3 a = flat(e.pos - p.body.pos); const f32 touch = r + p.body.radius + .16f, l2 = length2(a); if (l2 < touch * touch && l2 > 1e-6f) { const f32 l = std::sqrt(l2); want += a * ((touch - l) * 6.f / l); } }
    m.body.pos = e.pos; m.body.vel = e.vel; if (thrown && e.vel.y > .5f) m.body.grounded = false;
    if (thrown) { const vec3 v = m.body.grounded ? approach(flat(e.vel), {}, 2.5f * t.dt) : flat(e.vel); m.body.vel.x = v.x; m.body.vel.z = v.z; }
    else { const f32 grip = m.body.grounded ? 11.f : 2.f; m.body.vel.x = damp(e.vel.x, want.x, grip, t.dt); m.body.vel.z = damp(e.vel.z, want.z, grip, t.dt); }
    if (!m.body.grounded) m.body.vel.y -= GRAVITY * t.dt; else m.body.vel.y = 0;
    if (deep && !thrown && m.body.grounded) keep_off_edges(s, m.body.pos, m.body.vel, t.dt);
    char_move(m.body, s.world, t.dt); e.pos = m.body.pos; e.vel = m.body.vel;
    // Does he get anywhere?
    if (m.hold_t > 0) { m.mark = e.pos; m.mark_t = 0; return; }
    if (!go || e.state != EState::Move) { m.long_at = e.pos; m.long_t = 0; }
    if (!go) { m.mark = e.pos; m.mark_t = 0; m.stuck = 0; return; }
    if ((m.long_t += t.dt) > 1.7f) { if (dist_xz(e.pos, m.long_at) < .5f && m.free_t <= 0) { m.stuck = std::max(m.stuck, 2); m.round = (i8)-m.round; unstick(t, e, m, normalize(dir)); m.free_t += .35f; } m.long_at = e.pos; m.long_t = 0; }      // back and forth in front of something counts, too
    m.mark_t += t.dt; if (m.mark_t < .55f) return;
    if (dist_xz(e.pos, m.mark) >= speed * m.mark_t * .22f) m.stuck = 0;
    else if (m.free_t <= 0) {                               // behind one of his own he waits first and looks for a way round them; when that does not help, he makes room himself
        if (++m.stuck % 2 && behind_somebody(s, e, normalize(dir))) { m.hold_t = s.rng.range(.35f, .8f); m.jam_t = 8.f; m.path_t = 0; } else unstick(t, e, m, normalize(dir));
    }
    m.mark = e.pos; m.mark_t = 0;
}

// ---- ways ----
// Whoever gets a way warms up the floor along it for a few seconds: the next one finds that aisle longer and takes the one beside it.
static void warm(Turn& t, vec3 from, const std::vector<vec3>& path) {
    NavGrid& n = *t.s.nav; AiWorld& w = t.w; vec3 a = from; int last = -1, room = 160;
    for (const vec3 b : path) { const f32 l = dist_xz(a, b); for (f32 d = 0; d < l && room > 0; d += n.cell * .9f) { const vec3 p = lerp(a, b, d / l); for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++) { const int c = n.cell_at(p + vec3{(f32)dx * n.cell, 0, (f32)dz * n.cell}); if (c < 0 || c == last || n.cost[(size_t)c] > 36) continue; n.cost[(size_t)c] = (u8)(n.cost[(size_t)c] + 4); w.heat.push_back({c, 4, t.now + 7.}); if (!dx && !dz) last = c; } room--; } a = b; }
}
void cool(Sim& s) {                                         // and it cools down again, exactly as much as it was warmed
    AiWorld& w = *s.ai; NavGrid& n = *s.nav; while (w.heat_at < w.heat.size() && w.heat[w.heat_at].until <= s.time) { const auto& h = w.heat[w.heat_at++]; n.cost[(size_t)h.cell] = (u8)(n.cost[(size_t)h.cell] - h.extra); }
    if (w.heat_at > 4096) { w.heat.erase(w.heat.begin(), w.heat.begin() + (std::ptrdiff_t)w.heat_at); w.heat_at = 0; }
}
// A saboteur sneaks: he takes ways that lead round the players. Whoever tries to come from the side keeps out of the direction in which his man looks. sign -1 takes the extra effort away again.
static void shun(Turn& t, const Enemy& e, const Mind& m, int sign) {
    NavGrid& n = *t.s.nav; const bool sneaks = e.flags & EF_SABOTEUR; const f32 reach = sneaks ? 18.f : 15.f; const int r = (int)(reach / n.cell);
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = t.s.players[i]; if (!p.can_fight() || !(sneaks || i == m.who)) continue;
        const vec3 f = forward_of(p.yaw); const int x0 = (int)std::floor((p.body.pos.x - n.origin.x) / n.cell), z0 = (int)std::floor((p.body.pos.z - n.origin.z) / n.cell);
        for (int z = std::max(0, z0 - r); z <= std::min(n.h - 1, z0 + r); z++) for (int x = std::max(0, x0 - r); x <= std::min(n.w - 1, x0 + r); x++) {
            const f32 dx = (f32)(x - x0) * n.cell, dz = (f32)(z - z0) * n.cell, l2 = dx * dx + dz * dz, a = dx * f.x + dz * f.z; if (l2 > reach * reach) continue;
            const int more = a > 0 && a * a > l2 * .3f ? 14 : l2 < 49.f ? (sneaks ? 12 : 5) : 0; if (more) for (int l = 0; l < (int)n.storeys.size(); l++) if (const int at = n.cell_in(l, x, z); at >= 0) { u8& c = n.cost[(size_t)at]; c = (u8)(c + sign * more); }
        }
    }
}
// And whoever got stuck behind his comrades finds the floor under their feet expensive: up to ten meters more are worth it to get round them.
struct Crowd { int cell[120]; int n = 0; };
static void crowd(Turn& t, const Enemy& e, Crowd& c) {
    NavGrid& n = *t.s.nav; for (const Enemy& q : t.s.enemies) {
        if (&q == &e || !solid(q) || apart(q.pos, e.pos) > 7.f || length2(flat(q.vel)) > .4f) continue;
        for (int k = -1; k <= 1; k++) for (int i = -1; i <= 1; i++) { const int a = n.cell_at(q.pos + vec3{(f32)i * n.cell, 0, (f32)k * n.cell}); if (a >= 0 && c.n < 120 && n.cost[(size_t)a] < NAV_CLOSED && std::find(c.cell, c.cell + c.n, a) == c.cell + c.n) { c.cell[c.n++] = a; n.cost[(size_t)a] = (u8)(n.cost[(size_t)a] + 90); } }
    }
}
static void disperse(NavGrid& n, const Crowd& c) { for (int i = 0; i < c.n; i++) n.cost[(size_t)c.cell[i]] = (u8)(n.cost[(size_t)c.cell[i]] - 90); }
f32 way_left(const Sim& s, const NavGrid::Flow& f, vec3 p) {
    const NavGrid& n = *s.nav; const int c = n.cell_at(p); if (c < 0 || c >= (int)f.dist.size()) return 1e9f;
    const u16 d = f.dist[(size_t)c]; return d == 65535 ? 1e9f : (f32)d * .1f * n.cell;
}
f32 way_to_player(Turn& t, int pid, vec3 p) { Field& f = t.w.field[pid][0]; f.used = 0; return f.ok ? way_left(t.s, f.flow, p) : dist_xz(p, t.s.players[pid].body.pos); }
// The next step of a flow field, a little to his own side where there is room for it: a group fills the width of an aisle instead of walking in a row.
vec3 along(Turn& t, const Enemy& e, const Mind& m, const NavGrid::Flow& f) {
    const NavGrid& n = *t.s.nav; const vec3 d = n.flow_dir(f, feet(e)); if (length2(d) < .01f) return d;
    const int c = n.cell_at(feet(e)); if (c < 0) return d;
    const f32 room = (f32)n.clearance[(size_t)c] * n.cell; return d + vec3{-d.z, 0, d.x} * (m.lane * .55f * sat((room - .8f) / 1.2f));
}
vec3 toward(Turn& t, Enemy& e, Mind& m, int pid) {
    if (vec3 dir; m.jam_t > 0 && apart(t.s.players[pid].body.pos, e.pos) > 1.8f && !go(t, e, m, t.s.players[pid].body.pos, .8f, dir)) return dir;
    Field& f = t.w.field[pid][edef(e.type).radius > .41f]; f.used = 0; const vec3 to = flat(t.s.players[pid].body.pos - e.pos); if (!f.ok || (length2(to) < 1.4f && std::fabs(t.floor[pid] - stands_on(t.s, e)) < 1.3f)) return to;
    const vec3 d = along(t, e, m, f.flow); return length2(d) > .01f ? d : to;
}
static bool over_wreck(const NavGrid& n, vec3 a, vec3 b) { return n.dearest(a, b) >= WRECK_COST; }
bool go(Turn& t, Enemy& e, Mind& m, vec3 goal, f32 near, vec3& dir) {
    const NavGrid& n = *t.s.nav; const f32 far = apart(e.pos, goal), r = body_radius(e.type); dir = {}; if (far < near) { m.path.clear(); m.leg = 0; m.goal = goal; return true; }
    m.path_t -= t.dt; const bool other = apart(goal, m.goal) > std::max(.5f, far * .15f);
    if ((other || m.path_t <= 0 || m.leg >= m.path.size()) && (t.paths > 0 || other)) {
        const vec3 end = n.nearest(goal, r);                // a car behind the fence, a guess inside a wall: the closest place that can be walked to
        if (far < 7.f && m.jam_t <= 0 && n.straight(e.pos, end, r) && !over_wreck(n, e.pos, end)) { m.path.assign(1, end); m.leg = 0; m.goal = goal; m.path_t = t.s.rng.range(1.5f, 2.5f); }
        else if (t.paths > 0) { t.paths--; m.path.clear(); m.leg = 0; m.goal = goal; m.path_t = t.s.rng.range(2.5f, 4.f); const bool shy = m.flanks || (e.flags & EF_SABOTEUR); Crowd c; if (m.jam_t > 0) crowd(t, e, c); if (shy) shun(t, e, m, 1); const bool ok = n.path(e.pos, end, r, m.path) && !m.path.empty(); if (shy) shun(t, e, m, -1); if (c.n) disperse(*t.s.nav, c); if (!ok) m.path.assign(1, end); else if (far > 8.f) warm(t, e.pos, m.path); }
        else if (m.leg >= m.path.size()) { dir = goal - e.pos; return false; }              // the others ask first: a moment in the rough direction
    }
    while (m.leg + 1 < m.path.size() && apart(e.pos, m.path[m.leg]) < .38f) m.leg++;
    if (m.leg + 1 >= m.path.size() && !m.path.empty() && apart(m.path.back(), goal) > near && apart(e.pos, m.path.back()) < std::max(near, .4f)) return true;      // as close as one can get
    dir = (m.leg < m.path.size() ? m.path[m.leg] : goal) - e.pos; return false;
}

// ---- places to hide and to fight from ----
static bool taken(const Turn& t, const Spot& c, int index, const Enemy& e) { return c.by && c.by != e.id && t.s.enemies[c.slot].id == c.by && t.s.enemies[c.slot].alive() && t.w.minds[c.slot].spot == index; }
void take_spot(Turn& t, Enemy& e, Mind& m, int spot) { leave_spot(t, m); m.spot = spot; if (spot < 0) return; Spot& c = t.w.spots[(size_t)spot]; c.by = e.id; c.slot = (u8)enemy_index(t.s, e); m.step = Step::Run; m.step_t = 0; m.turns = 0; m.salvo = 0; m.wait = 0; }
void leave_spot(Turn& t, Mind& m) { if (m.spot >= 0) { Spot& c = t.w.spots[(size_t)m.spot]; if (c.by == m.id) c.by = 0; } m.spot = -1; }

int pick_spot(Turn& t, const Enemy& e, const Mind& m, const Want& q) {
    Sim& s = t.s; AiWorld& w = t.w; if (w.spots.empty()) return -1;
    Top<7> top; const int x0 = std::max(0, (int)((e.pos.x - q.reach - w.glo.x) / SQUARE)), x1 = std::min(w.gw - 1, (int)((e.pos.x + q.reach - w.glo.x) / SQUARE)), z0 = std::max(0, (int)((e.pos.z - q.reach - w.glo.z) / SQUARE)), z1 = std::min(w.gh - 1, (int)((e.pos.z + q.reach - w.glo.z) / SQUARE));
    const f32 now_far = dist_xz(e.pos, q.target); const bool gloom = t.dark, bold = likes_edges(s, e);
    for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) for (int a = w.cell_at[(size_t)(z * w.gw + x)]; a < w.cell_at[(size_t)(z * w.gw + x) + 1]; a++) {
        const int i = w.cell_items[(size_t)a]; const Spot& c = w.spots[(size_t)i]; if (c.out != q.out || i == m.spot || c.bad > t.now || (c.rim && !q.shoot)) continue;
        const f32 run = apart(c.pos, e.pos), far = dist_xz(c.pos, q.target); if (run > q.reach || far < q.near_m || far > q.far_m || taken(t, c, i, e)) continue;
        const f32 side = yaw_from_dir(c.pos - q.target), wall = std::fabs(wrap_pi(yaw_from_dir(q.target - c.pos) - c.yaw)); if (wall > (c.rim ? 1.4f : c.low ? 1.05f : .85f)) continue;       // the wall must be between them
        f32 k = run + std::fabs(far - q.best_m) * .6f + wall * 2.f + s.rng.range(0, 2.5f); if (q.ring < 90.f) k += std::fabs(wrap_pi(side - q.ring)) * 5.f;
        if (run > now_far) k += 6.f;                        // right past the player
        if (c.rim) k += bold ? -EDGE_LOVE : 4.f;
        for (int o = 0; o < MAX_ENEMIES; o++) { const Enemy& f = s.enemies[o]; if (!f.hostile() || &f == &e) continue; const Mind& b = w.minds[o]; const vec3 at = b.spot >= 0 ? w.spots[(size_t)b.spot].pos : f.pos; if (const f32 d = apart(at, c.pos); d < 3.f) k += (3.f - d) * 3.f; if (b.who == m.who && std::fabs(wrap_pi(yaw_from_dir(at - q.target) - side)) < .45f) k += 2.f; }      // not all from the same side
        if (gloom && !q.out) k -= sim_blackness(s, c.pos) * 5.f;                            // a pitch black corner is a good corner
        top.offer(k, i);
    }
    for (int j = 0; j < top.n; j++) {
        const Spot& c = w.spots[(size_t)top.a[j].i]; if (!q.out && m.who >= 0 && way_to_player(t, m.who, c.pos) > dist_xz(c.pos, s.players[m.who].body.pos) * 2.5f + 12.f) continue;       // on the wrong side of a long wall
        const vec3 eyes = q.target + vec3{0, .25f, 0}; if (q.shoot ? sim_sight(s, lean_place(c) + vec3{0, 1.5f, 0}, eyes) : !sim_sight(s, c.pos + vec3{0, c.low ? .8f : 1.3f, 0}, eyes)) return top.a[j].i;
        w.spots[(size_t)top.a[j].i].bad = t.now + 3.;
    }
    return -1;
}

// Somewhere on a ring around `center`, rather where few others come from, and rather on his own side of it. Remembers the side, so that the next one chooses another.
bool likes_edges(const Sim& s, const Enemy& e) { return falls_on(s) && human(e.type) && ((u32)e.id * 2246822519u) >> 29 != 0; }
bool likes_heights(const Enemy& e) { return (e.type == E::Assault || e.type == E::Specialist || e.type == E::Paratrooper) && ((u32)e.id * 2654435761u) >> 30 == 1; }
bool perch_point(Turn& t, const Enemy& e, Mind& m, vec3 center, vec3& out) {
    constexpr int MOST = 3;                                 // so many at once: more would only stand in each other's way up there
    Sim& s = t.s; const NavGrid& n = *s.nav; if (n.storeys.size() < 2 || s.wave.number < 4 || outdoors(s, center)) return false;
    f32 above = n.storeys[1].hi; if (falls_on(s)) { above = -1e9f; for (const f32 y : s.map->card.floors) if (y > center.y + 1.5f) { above = y; break; } if (above < -1e8f) return false; } else if (n.storey_at(center) != 0) return false;      // the next floor above him
    int up = 0; for (int o = 0; o < MAX_ENEMIES; o++) { const Enemy& q = s.enemies[o]; if (&q != &e && q.hostile() && likes_heights(q) && (q.pos.y - center.y > 1.5f || t.w.minds[o].look_at.y - center.y > 1.5f)) up++; } if (up >= MOST) return false;
    const f32 r = body_radius(e.type), a0 = s.rng.range(0, TAU / 10.f); bool found = false; Top<6> top; vec3 at[20]; int k = 0;
    for (const f32 far : {7.f, 13.f}) for (int i = 0; i < 10; i++) {
        const vec3 p = n.nearest(center + forward_of(a0 + (f32)i * TAU / 10.f) * far + vec3{0, above - center.y + .1f, 0}, r); const f32 d = dist_xz(p, center); if (p.y - center.y < 1.5f || d < 4.f || d > 18.f) continue;
        at[k] = p; top.offer(apart(e.pos, p) * .6f + std::fabs(d - 10.f) + s.rng.range(0, 6.f), k); k++;
    }
    for (int j = 0; j < top.n; j++) { const vec3 p = at[top.a[j].i]; if (sim_sight(s, p + vec3{0, 1.5f, 0}, center + vec3{0, 1.2f, 0})) { out = p; found = true; m.ring = yaw_from_dir(p - center); break; } }
    return found;
}
bool rim_point(Turn& t, const Enemy& e, Mind& m, vec3 center, vec3& out) {
    Sim& s = t.s; const AiWorld& w = t.w; const Habit& h = habit(e); Top<5> top;
    for (size_t i = w.rims; i < w.spots.size(); i++) {
        const Spot& q = w.spots[i]; if (!q.rim) break; const f32 far = dist_xz(q.pos, center), run = apart(q.pos, e.pos); if (far < h.near_m + 1.f || far > std::min(h.far_m, 22.f) || run > 30.f || q.bad > t.now || taken(t, q, (int)i, e)) continue;
        top.offer(run * .5f + std::fabs(far - h.best_m) * .4f + (std::fabs(wrap_pi(yaw_from_dir(center - q.pos) - q.yaw)) > 1.3f ? 8.f : 0.f) + s.rng.range(0, 6.f), (int)i);
    }
    for (int j = 0; j < top.n; j++) { const Spot& q = w.spots[(size_t)top.a[j].i]; if (!sim_sight(s, q.pos + vec3{0, 1.5f, 0}, center + vec3{0, 1.2f, 0})) continue; out = q.pos; m.ring = yaw_from_dir(q.pos - center); return true; }
    return false;
}
bool approach_point(Turn& t, const Enemy& e, Mind& m, vec3 center, f32 radius, vec3& out) {
    Sim& s = t.s; const NavGrid& n = *s.nav; const f32 r = body_radius(e.type), a0 = s.rng.range(0, TAU / 12.f); f32 best = 1e9f; bool found = false;
    for (int i = 0; i < 12; i++) {
        const f32 a = a0 + (f32)i * TAU / 12.f; const vec3 at = center + forward_of(a) * radius, p = n.nearest(at, r); if (dist_xz(p, at) > 3.f || outdoors(s, p) != outdoors(s, center)) continue;
        f32 k = apart(e.pos, p) * (m.flanks ? .55f : 1.f) + s.rng.range(0, 5.f); if (m.who >= 0) { const f32 w = way_to_player(t, m.who, p); if (w > radius * 2.4f + 10.f) k += 12.f; }
        const f32 side = yaw_from_dir(p - center); for (int o = 0; o < MAX_ENEMIES; o++) { const Enemy& q = s.enemies[o]; const Mind& b = t.w.minds[o]; if (!q.hostile() || &q == &e || b.who != m.who || b.ring > 90.f) continue; const f32 d = std::fabs(wrap_pi(b.ring - side)); if (d < .9f) k += (.9f - d) * 8.f; }
        if (m.flanks && m.who >= 0) { const f32 d = std::fabs(wrap_pi(s.players[m.who].yaw - side)); k += (1.f - sat(d / 2.f)) * 14.f; }      // where he does not look
        if (k < best) { best = k; out = p; m.ring = side; found = true; }
    }
    return found;
}

// Nobody has told him where the players are. So he goes through the store and looks into one part after the other: near ones first, those nobody has looked into for long, and not where a comrade is on his way already.
// When nobody has seen a player for a long time, all of them come closer step by step, or a wave might never end. slow and fast: his pace among the shelves and on the way to them.
void search(Turn& t, Enemy& e, Mind& m, f32 slow, f32 fast, f32 turn) {
    Sim& s = t.s; AiWorld& w = t.w; vec3 dir{}; m.goal_t -= t.dt; m.job_t += t.dt; const int each = w.gw * w.gh, x0 = std::clamp((int)((e.pos.x - w.glo.x) / SQUARE), 0, w.gw - 1), z0 = std::clamp((int)((e.pos.z - w.glo.z) / SQUARE), 0, w.gh - 1), here = s.nav->storey_at(e.pos) * each + z0 * w.gw + x0;
    if ((m.look_t -= t.dt) <= 0) {                          // what lies before his eyes has been searched
        m.look_t = .3f; const vec3 eye = eye_of(e), f = forward_of(e.aim_yaw); w.looked[(size_t)here] = t.now;
        for (int l = 0; l < (int)w.stand.size(); l += each) for (int z = std::max(0, z0 - 2); z <= std::min(w.gh - 1, z0 + 2); z++) for (int x = std::max(0, x0 - 2); x <= std::min(w.gw - 1, x0 + 2); x++) { const size_t i = (size_t)(l + z * w.gw + x); const vec3 to = flat(w.stand[i] - e.pos); const f32 l = length(to); if (w.stand[i].y < -50 || l > 10.f || t.now - w.looked[i] < 2. || dot(to, f) < l * .5f) continue; if (sim_sight(s, eye, w.stand[i] + vec3{0, 1.1f, 0})) w.looked[i] = t.now; }
    }
    if (m.wait > 0) { m.wait -= t.dt; set(e, EState::Idle); glance(t, e, m, 1.25f); if (std::fabs(m.glance) > .8f) turn_to(e, e.aim_yaw, 1.5f, t.dt); walk(t, e, m, {}, 0); return; }
    const bool seen = m.square >= 0 && t.now - w.looked[(size_t)m.square] < .5;
    if (m.square < 0 || seen || m.goal_t <= 0) {
        if (seen && s.rng.chance(.3f)) m.wait = s.rng.range(.3f, .9f);                      // stands for a moment and listens
        const Player* p = m.who >= 0 ? &s.players[m.who] : nullptr; if (m.lone < m.known_at) m.lone = t.now; const bool early = s.wave.number <= EARLY_WAVES; /* in the first waves they do not wander about for long: they come to where the players are */ const f32 pull = p ? early ? lerpf(.55f, 1.6f, sat(((f32)(t.now - w.rumor[m.who].seen) - 2.f) / 10.f)) : lerpf(.08f, 1.1f, sat(std::max(((f32)(t.now - w.rumor[m.who].seen) - 12.f) / 40.f, ((f32)(t.now - m.lone) - 25.f) / 60.f))) : 0.f;      /* nobody has seen the player for a while, or he himself has looked for one for too long */ const bool inside = !p || !t.out[m.who]; f32 best = 1e9f; int found = -1, others[MAX_ENEMIES], n = 0;
        for (int i = 0; i < MAX_ENEMIES; i++) if (&t.w.minds[i] != &m && s.enemies[i].hostile() && w.minds[i].square >= 0) others[n++] = w.minds[i].square;
        for (int i = 0; i < (int)w.stand.size(); i++) {
            const vec3 at = w.stand[(size_t)i]; if (at.y < -50 || i == here || i == m.square) continue;
            f32 k = apart(at, e.pos) - .55f * (f32)std::min(60., t.now - w.looked[(size_t)i]) + s.rng.range(0, 7.f) + (w.air[(size_t)i] ? (inside ? 60.f : 0.f) : inside ? 0.f : 25.f); if (p) k += pull * apart(at, {p->body.pos.x, t.floor[m.who], p->body.pos.z}); if (k >= best) continue;
            for (int j = 0; j < n; j++) if (others[j] / each == i / each && std::abs(others[j] % w.gw - i % w.gw) <= 1 && std::abs(others[j] / w.gw - i / w.gw) <= 1) k += 13.f;
            if (k < best) { best = k; found = i; }
        }
        m.square = found; if (found < 0) { set(e, EState::Idle); walk(t, e, m, {}, 0); return; }
        m.goal_t = 5.f + apart(w.stand[(size_t)found], e.pos) / std::max(.8f, slow) * 1.3f;
    }
    const vec3 to = w.stand[(size_t)m.square]; if (go(t, e, m, to, 1.f, dir)) { w.looked[(size_t)m.square] = t.now; dir = {}; }
    moves(e, m); face(t, e, dir, turn); glance(t, e, m, 1.15f); walk(t, e, m, dir, apart(to, e.pos) > 12.f ? fast : slow);
}

// Sideways around `to`, changing sides now and then or at a wall. away > 0 backs off, < 0 comes closer.
vec3 sidestep(Turn& t, const Enemy& e, Mind& m, vec3 to, f32 away) {
    const vec3 n = normalize(flat(to)), across{-n.z, 0, n.x}; const f32 r = body_radius(e.type); vec3 dir = across * m.side - n * away; if (length2(dir) < .01f) return {};
    dir = normalize(dir); if (t.s.nav->walkable(e.pos + dir * .8f, r)) return dir;
    m.side = -m.side; dir = normalize(across * m.side - n * away); return t.s.nav->walkable(e.pos + dir * .8f, r) ? dir : vec3{};
}
} // namespace bf::ai
