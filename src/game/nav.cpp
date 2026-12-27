// Navigation on a 0.4 m grid. Walls are tested exactly (upright cylinders against the collision boxes), so doors and thin walls between cell centers are never misjudged:
//   floor per cell -> distance to walls -> best standing spot inside each cell -> which neighbours a body of each size class can really step to -> A* and flow fields over those links.
// Several floors in the same place (a gallery with a staircase) lie in several storeys of cells. Inside a storey the links are bits, as on a map with one floor; the few steps from one storey into the next are "gates".
// A gate can lead one way only: over the edge at a marker `drop`, down to the floor below. Where one can fall to his death the grid also knows every open edge, see edge().
#include "game/map.h"
#include "game/blocks.h"
#include "phys/accel.h"
#include <map>
#include <queue>
namespace bf {
namespace {
constexpr f32 STEP = .42f, HEAD = 1.95f, FAR = 3.2f;        // step a body climbs, room it needs above the floor, and how far wall distances are measured
constexpr f32 CLASS_RADIUS[2] = {.40f, .53f};               // people, dogs and robot dogs | Heavy and Juggernaut
constexpr int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DZ[8] = {0, 1, 1, 1, 0, -1, -1, -1};      // link bit i goes to this neighbour; bit (i + 4) % 8 comes back
constexpr u16 NO_REGION = 0xFFFF;
constexpr f32 EDGE_DEEP = 1.2f, DROP_MOST = 4.5f;           // from here on a step down is an edge one falls over, and so deep somebody jumps where the map says so
constexpr u32 GATE = 12, DROP = 30;                         // what the step into another storey costs, and the jump down
constexpr u8 GATE_SHUT = 4;                                 // Gate::way: a block stands in it
int class_for(f32 radius) { return radius <= CLASS_RADIUS[0] + .005f ? 0 : 1; }
}
struct NavGrid::Detail {
    struct Gate { int from, to; u8 way = 0; };                                               // a step to the neighbouring cell of another storey. Sorted by `from`, and the way back is always there as well. way: 0 both, 1 only from here to there, 2 only from there to here
    struct Class { std::vector<u8> links; std::vector<u16> region; u16 main = NO_REGION; std::vector<Gate> gates; std::vector<u8> bare; } cls[2];      // bare: so many rings around a square of the ground plan hold nothing one can walk on
    CollisionWorld walls; std::vector<f32> dist, fit; std::vector<vec2> spot;                 // dist at the cell center, fit at the best spot inside the cell
    std::vector<u32> col; std::vector<int> cells; std::vector<f32> tops;                      // the cells with a floor in every square of the ground plan, lowest first: cells[col[i]] to cells[col[i + 1] - 1], and how high they lie
    struct Rim { vec3 at; vec2 out; }; std::vector<Rim> rim; std::vector<u16> by_rim;          // open edges, one piece per side of a cell: its middle, and the way over it. by_rim: for every entry of `cells` the number + 1 of the piece next to it, 0 = none within EDGE_FAR
    std::vector<Rim> jumps;                                                                   // where the map lets people jump down (marker `drop`): nobody keeps away from the edge there, or in the air below it
    bool may_jump(vec3 p) const { for (const Rim& q : jumps) { const vec3 d = p - q.at; const f32 along = d.x * q.out.x + d.z * q.out.y; if (along > -1.3f && along < 2.8f && std::fabs(d.x * q.out.y - d.z * q.out.x) < 1.f && d.y < 1.5f && d.y > -DROP_MOST) return true; } return false; }
    std::span<const int> stack(int i) const { return {cells.data() + col[(size_t)i], col[(size_t)i + 1] - col[(size_t)i]}; }
    bool tall = false;                                                                        // whole floors over each other: the search also counts height
    struct Cut { int cell; f32 dist; u8 links[2]; }; struct Block { Obb box; i32 wall = -1; bool shut = false; std::vector<Cut> cuts; std::vector<int> gates[2]; }; std::vector<Block> blocks;      // what a block takes away while it is shut: link bits, room to the next wall, gates
    struct Base { int cell; f32 dist; u8 clear, links[2]; }; std::vector<Base> base;          // the same cells without any block
    std::vector<u8> gated;                                                                    // bit c: gates of class c lead away from this cell. Empty on a map with one storey
    template <class F> void gates(int c, int i, F&& f) const {                                // f(number of the gate at this cell, cell behind it, which way it leads)
        if (gated.empty() || !(gated[(size_t)i] >> c & 1)) return;
        const auto& g = cls[c].gates; auto q = std::lower_bound(g.begin(), g.end(), i, [](const Gate& a, int b) { return a.from < b; }); for (int k = 0; q != g.end() && q->from == i; ++q, k++) if (!(q->way & GATE_SHUT)) f(k, q->to, q->way);
    }
    int gate(int c, int i, int k) const { const auto& g = cls[c].gates; return (std::lower_bound(g.begin(), g.end(), i, [](const Gate& a, int b) { return a.from < b; }) + k)->to; }
};
// Where a cell lies, whichever storey it belongs to.
static void split(const NavGrid& g, int i, int& x, int& z) { int first = 0, row = 0; if (i >= g.w * g.h) for (size_t s = g.storeys.size(); s-- > 1;) if (i >= g.storeys[s].first) { first = g.storeys[s].first; row = g.storeys[s].row; break; } x = (i - first) % g.w; z = row + (i - first) / g.w; }
// The cell at (x, z) whose floor is within one step of height y, first looked for in storey `s`. -1 = none.
static int beside(const NavGrid& g, int x, int z, f32 y, int s = 0) {
    if (x < 0 || z < 0 || x >= g.w || z >= g.h) return -1;
    if (const int c = g.cell_in(s, x, z); c >= 0 && g.height[(size_t)c] != NavGrid::NO_FLOOR && std::fabs(g.height[(size_t)c] - y) <= STEP) return c;
    if (g.storeys.size() > 1) { const auto& d = *g.detail; const size_t i = (size_t)(z * g.w + x); for (u32 k = d.col[i]; k < d.col[i + 1]; k++) if (std::fabs(d.tops[k] - y) <= STEP) return d.cells[k]; }      // two floors are never so close to each other that both would do
    return -1;
}
static int storey_of(const NavGrid& g, int i) { size_t s = g.storeys.size() - 1; while (s && i < g.storeys[s].first) s--; return (int)s; }

// ---- building ----
void NavGrid::build(const MapData& m) {
    auto d = std::make_shared<Detail>(); w = h = 0; clearance.clear(); cost.clear(); height.clear(); storeys.clear(); detail = d;
    for (const Obb& o : m.world.statics) if ((o.flags & COL_BLOCKS_MOVE) && finite3(o.center) && finite3(o.half)) d->walls.statics.push_back(o);
    if (d->walls.statics.empty()) return;
    d->walls.build();
    static const char* ON_FLOOR[] = {"player_spawn", "enemy_spawn", "dog_spawn", "rope_spawn", "patrol", "cart_spawn", "cover", "breaker"}; std::vector<const Marker*> seeds; aabb area;
    for (const Marker& k : m.markers) {
        for (const char* n : ON_FLOOR) if (k.kind == n) { seeds.push_back(&k); area.add(k.pos - vec3{4, 0, 4}); area.add(k.pos + vec3{4, 0, 4}); }
        if (k.kind == "zone") { area.add(k.pos - vec3{std::fabs(k.a) + 1, 0, std::fabs(k.b) + 1}); area.add(k.pos + vec3{std::fabs(k.a) + 1, 0, std::fabs(k.b) + 1}); }
    }
    const aabb all = d->walls.bounds; if (!area.valid()) area = all;
    area.lo = vmax(area.lo, all.lo); area.hi = vmin(area.hi, all.hi); if (!(area.hi.x > area.lo.x) || !(area.hi.z > area.lo.z)) return;
    cell = .4f; while ((area.hi.x - area.lo.x) * (area.hi.z - area.lo.z) / (cell * cell) > 1.5e6f) cell *= 1.25f;       // an absurdly large map gets coarser cells, not gigabytes
    origin = {std::floor(area.lo.x / cell) * cell, 0, std::floor(area.lo.z / cell) * cell}; w = (int)std::ceil((area.hi.x - origin.x) / cell); h = (int)std::ceil((area.hi.z - origin.z) / cell);
    const int ground = w * h; auto column = [&](int i) { return vec3{origin.x + ((i % w) + .5f) * cell, 0, origin.z + ((i / w) + .5f) * cell}; };

    // What covers each cell center, as height ranges.
    struct Slab { f32 y0, y1; }; std::vector<u32> first(ground + 1); std::vector<Slab> slabs;
    auto covered = [&](auto&& fn) {
        for (const Obb& o : d->walls.statics) {
            const aabb b = obb_bounds(o); const f32 c = std::cos(o.yaw), s = std::sin(o.yaw);
            const int x0 = std::max(0, (int)std::floor((b.lo.x - origin.x) / cell - .5f)), x1 = std::min(w - 1, (int)std::ceil((b.hi.x - origin.x) / cell)), z0 = std::max(0, (int)std::floor((b.lo.z - origin.z) / cell - .5f)), z1 = std::min(h - 1, (int)std::ceil((b.hi.z - origin.z) / cell));
            for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) { const vec3 p = column(z * w + x); f32 lx, lz; to_box(c, s, p.x - o.center.x, p.z - o.center.z, lx, lz); if (std::fabs(lx) <= o.half.x + .02f && std::fabs(lz) <= o.half.z + .02f) fn(z * w + x, o); }
        }
    };
    covered([&](int i, const Obb&) { first[i + 1]++; }); for (int i = 0; i < ground; i++) first[i + 1] += first[i];
    slabs.resize(first[ground]); { std::vector<u32> at(first.begin(), first.end() - 1); covered([&](int i, const Obb& o) { slabs[at[i]++] = {o.center.y - o.half.y, o.center.y + o.half.y}; }); }
    // The floor spreads from the markers, always from the lowest place that is still open: each step goes to the highest surface that a body can step onto and stand on. Whatever lies over a floor that is known already
    // begins a storey of its own and stays in it as long as it can, so a gallery is one piece and only its staircase leads through two storeys.
    auto surface = [&](int i, f32 from, f32 up, f32 down) {
        f32 best = NO_FLOOR; for (u32 a = first[i]; a < first[i + 1]; a++) {
            const f32 y = slabs[a].y1; if (y > from + up || y < from - down || y <= best) continue;
            bool room = true; for (u32 b = first[i]; b < first[i + 1]; b++) room &= !(slabs[b].y0 < y + HEAD && slabs[b].y1 > y + .002f);
            if (room) best = y;
        }
        return best;
    };
    constexpr size_t MOST = 96; std::vector<std::vector<f32>> floors(1); floors[0].assign((size_t)ground, NO_FLOOR); int left_out = 0;
    std::vector<std::vector<f32>> found((size_t)ground);    // the floors of each square that are known already
    struct Open { f32 y; int i, s; bool operator<(const Open& o) const { return y != o.y ? y > o.y : i > o.i; } }; std::priority_queue<Open> open;
    auto known = [&](int i, f32 y) { for (const f32 f : found[(size_t)i]) if (std::fabs(f - y) < HEAD * .5f) return true; return false; };
    auto reach = [&](int i, f32 y, f32 up, f32 down, int s) { if (const f32 f = floors[(size_t)s][(size_t)i]; f != NO_FLOOR && f <= y + up && f >= y - down) return; const f32 f = surface(i, y, up, down); if (f != NO_FLOOR && !known(i, f)) open.push({f, i, s}); };
    auto spread_out = [&] {
        while (!open.empty()) {
            const Open o = open.top(); open.pop(); if (known(o.i, o.y)) continue;
            size_t s = (size_t)o.s; if (floors[s][(size_t)o.i] != NO_FLOOR) { s = 0; while (s < floors.size() && floors[s][(size_t)o.i] != NO_FLOOR) s++; if (s == floors.size()) { if (s == MOST) { left_out++; continue; } floors.emplace_back((size_t)ground, NO_FLOOR); } }
            floors[s][(size_t)o.i] = o.y; found[(size_t)o.i].push_back(o.y); const int x = o.i % w, z = o.i / w; for (int k = 0; k < 8; k += 2) { const int a = x + DX[k], b = z + DZ[k]; if (a >= 0 && b >= 0 && a < w && b < h) reach(b * w + a, o.y, STEP, STEP, (int)s); }
        }
    };
    for (const Marker* k : seeds) { const int x = (int)std::floor((k->pos.x - origin.x) / cell), z = (int)std::floor((k->pos.z - origin.z) / cell); for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) if (x + b >= 0 && z + a >= 0 && x + b < w && z + a < h) reach((z + a) * w + x + b, k->pos.y, .3f, 1.f, 0); }
    if (open.empty()) for (int i = 0; i < ground; i++) reach(i, 0.f, .3f, .3f, 0);           // no markers: take whatever lies at height zero
    spread_out(); if (left_out) LOGE("map %s: more than %d floors over each other, %d squares have no ways", m.name.c_str(), (int)MOST, left_out);
    std::vector<std::vector<f32>>().swap(found);
    for (size_t s = 0; s < floors.size(); s++) {                                             // the ground floor keeps all its rows, the others only those in which there is something
        int a = 0, b = h; if (s) { auto empty = [&](int z) { for (int x = 0; x < w; x++) if (floors[s][(size_t)(z * w + x)] != NO_FLOOR) return false; return true; }; while (a < b && empty(a)) a++; while (b > a && empty(b - 1)) b--; }
        Storey q; q.first = (int)height.size(); q.row = a; q.rows = b - a; q.lo = 1e30f; q.hi = -1e30f; height.insert(height.end(), floors[s].begin() + (long)a * w, floors[s].begin() + (long)b * w);
        for (size_t i = (size_t)q.first; i < height.size(); i++) if (height[i] != NO_FLOOR) { q.lo = std::min(q.lo, height[i]); q.hi = std::max(q.hi, height[i]); } storeys.push_back(q);
    }
    d->col.assign((size_t)ground + 1, 0); for (const Storey& q : storeys) for (int i = 0; i < q.rows * w; i++) if (height[(size_t)(q.first + i)] != NO_FLOOR) d->col[(size_t)(q.row * w + i) + 1]++;
    for (int i = 0; i < ground; i++) d->col[(size_t)i + 1] += d->col[(size_t)i];
    d->cells.resize(d->col[(size_t)ground]); { std::vector<u32> at(d->col.begin(), d->col.end() - 1); for (const Storey& q : storeys) for (int i = 0; i < q.rows * w; i++) if (height[(size_t)(q.first + i)] != NO_FLOOR) d->cells[at[(size_t)(q.row * w + i)]++] = q.first + i; }
    if (storeys.size() > 1) for (int i = 0; i < ground; i++) if (d->col[(size_t)i + 1] - d->col[(size_t)i] > 1) std::sort(d->cells.begin() + d->col[(size_t)i], d->cells.begin() + d->col[(size_t)i + 1], [&](int a, int b) { return height[(size_t)a] < height[(size_t)b]; });
    d->tops.resize(d->cells.size()); for (size_t k = 0; k < d->cells.size(); k++) d->tops[k] = height[(size_t)d->cells[k]];
    const int n = (int)height.size(), rows = n / w; auto center = [&](int i) { int x, z; split(*this, i, x, z); return vec3{origin.x + (x + .5f) * cell, 0, origin.z + (z + .5f) * cell}; };

    // Distance from every cell center to the nearest wall (exact), and to the nearest drop.
    d->dist.assign((size_t)n, FAR); std::vector<f32> drop((size_t)n, FAR);
    auto is_wall = [](const Obb& o, f32 floor) { return o.center.y + o.half.y > floor + STEP && o.center.y - o.half.y < floor + HEAD; };
    for (const Obb& o : d->walls.statics) for (const Storey& q : storeys) {
        if (!(o.center.y + o.half.y > q.lo + STEP && o.center.y - o.half.y < q.hi + HEAD)) continue;      // floor and roof slabs, and all that stands on other floors
        const aabb b = obb_bounds(o); const f32 c = std::cos(o.yaw), s = std::sin(o.yaw), hh[2] = {o.half.x, o.half.z};
        const int x0 = std::max(0, (int)std::floor((b.lo.x - FAR - origin.x) / cell)), x1 = std::min(w - 1, (int)std::ceil((b.hi.x + FAR - origin.x) / cell)), z0 = std::max(q.row, (int)std::floor((b.lo.z - FAR - origin.z) / cell)), z1 = std::min(q.row + q.rows - 1, (int)std::ceil((b.hi.z + FAR - origin.z) / cell));
        for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) {
            const int i = q.first + (z - q.row) * w + x; if (height[i] == NO_FLOOR || !is_wall(o, height[i])) continue;
            const f32 px = origin.x + (x + .5f) * cell, pz = origin.z + (z + .5f) * cell; f32 l[2]; to_box(c, s, px - o.center.x, pz - o.center.z, l[0], l[1]);
            const f32 gx = std::max(std::fabs(l[0]) - hh[0], 0.f), gz = std::max(std::fabs(l[1]) - hh[1], 0.f); d->dist[i] = std::min(d->dist[i], std::sqrt(gx * gx + gz * gz));
        }
    }
    for (int i = 0; i < n; i++) {
        if (height[i] == NO_FLOOR) continue;
        int x, z; split(*this, i, x, z); const int s = storey_of(*this, i); for (int k = 0; k < 8; k++) {      // a neighbour with no floor at all, or a floor out of step reach, is an edge to stay away from
            const int a = x + DX[k], b = z + DZ[k]; const bool off = a < 0 || b < 0 || a >= w || b >= h; const int j = b * w + a;
            if (!off) { if (beside(*this, a, b, height[i], s) >= 0) continue; bool floor = false; for (u32 q = d->col[(size_t)j]; q < d->col[(size_t)j + 1]; q++) floor |= std::fabs(d->tops[q] - height[i]) < HEAD;
                if (!floor && [&] { for (u32 q = first[j]; q < first[j + 1]; q++) if (slabs[q].y1 > height[i] + STEP && slabs[q].y0 < height[i] + HEAD) return true; return false; }()) continue; }
            for (int zz = std::max(0, z - 1); zz <= std::min(h - 1, z + 1); zz++) for (int xx = std::max(0, x - 1); xx <= std::min(w - 1, x + 1); xx++) if (const int e = beside(*this, xx, zz, height[i], s); e >= 0) { const f32 gx = std::max(std::abs(xx - a) - .5f, 0.f), gz = std::max(std::abs(zz - b) - .5f, 0.f); drop[e] = std::min(drop[e], std::sqrt(gx * gx + gz * gz) * cell); }
        }
    }
    // The roomiest spot inside each cell, so that a gap narrower than the grid is still found.
    d->fit.assign((size_t)n, 0); d->spot.assign((size_t)n, {}); const f32 side = cell * .4f, need = CLASS_RADIUS[0];
    parallel_for(rows, 8, [&](int ka, int kb) {
        std::vector<Wall> near;
        for (int i = ka * w; i < kb * w; i++) {
            if (height[i] == NO_FLOOR) continue;
            const f32 c = std::min(d->dist[i], drop[i]); d->fit[i] = c; if (c >= .62f || c + side * 1.42f < need || drop[i] < .5f) continue;
            const vec3 p = center(i); gather_walls(d->walls, {p + vec3{-1, height[i] + STEP, -1}, p + vec3{1, height[i] + HEAD, 1}}, COL_BLOCKS_MOVE, 0, false, near); f32 best = c;
            for (int a = -2; a <= 2; a++) for (int b = -2; b <= 2; b++) {
                const vec2 o{a * side * .5f, b * side * .5f}; f32 q = .62f, nx, nz; for (const Wall& k : near) if (k.y1 > height[i] + STEP && k.y0 < height[i] + HEAD) q = std::min(q, wall_distance(k, p.x + o.x, p.z + o.y, nx, nz));
                if (q - .12f * length(o) > best) { best = q - .12f * length(o); d->fit[i] = q; d->spot[i] = o; }                   // prefer the middle when it makes little difference
            }
        }
    });
    auto spot = [&](int i) { const vec3 p = center(i); return vec3{p.x + d->spot[i].x, height[i], p.z + d->spot[i].y}; };
    // Links: can a body of this class really go from spot to spot?
    const bool tall = storeys.size() > 1; if (tall) d->gated.assign((size_t)n, 0); { f32 lo = 1e30f, hi = -1e30f; for (const Storey& q : storeys) { lo = std::min(lo, q.lo); hi = std::max(hi, q.hi); } d->tall = tall && m.card.number && hi - lo > 4.5f; }
    for (int c = 0; c < 2; c++) {
        auto& cl = d->cls[c]; const f32 r = CLASS_RADIUS[c]; cl.links.assign((size_t)n, 0); std::vector<u8> half((size_t)n, 0); std::vector<std::vector<Detail::Gate>> steps((size_t)rows);
        parallel_for(rows, 8, [&](int ka, int kb) {
            for (int i = ka * w; i < kb * w; i++) {
                if (height[i] == NO_FLOOR || d->fit[i] < r) continue;
                int x, z; split(*this, i, x, z); const int s = storey_of(*this, i); for (int k = 0; k < 4; k++) {
                    const int a = x + DX[k], b = z + DZ[k], j = beside(*this, a, b, height[i], s); if (j < 0 || d->fit[j] < r) continue;
                    if ((k & 1) && (beside(*this, a, z, height[i], s) < 0 || beside(*this, x, b, height[i], s) < 0) && std::min(drop[i], drop[j]) < .9f) continue;      // no cutting across the corner of a drop
                    if (!(std::max(d->dist[i], d->dist[j]) > r + cell * 2.2f || cylinder_clear(d->walls, spot(i), spot(j), r, std::max(height[i], height[j]) + STEP, std::min(height[i], height[j]) + HEAD, COL_BLOCKS_MOVE))) continue;
                    if (!tall || storey_of(*this, j) == s) half[i] |= (u8)(1 << k); else steps[(size_t)(i / w)].push_back({i, j});
                }
            }
        });
        for (int i = 0; i < n; i++) for (int k = 0; k < 4; k++) if (half[i] >> k & 1) { cl.links[i] |= (u8)(1 << k); cl.links[i + DZ[k] * w + DX[k]] |= (u8)(1 << (k + 4)); }
        for (const auto& v : steps) for (const Detail::Gate& g : v) { cl.gates.push_back(g); cl.gates.push_back({g.to, g.from}); d->gated[(size_t)g.from] |= (u8)(1 << c); d->gated[(size_t)g.to] |= (u8)(1 << c); }
        if (tall) for (const Marker& q : m.markers) if (q.kind == "drop") {                    // over the edge: from the last place where he can stand to the first one on the floor below that is free to land on
            const vec3 way = dir_from_yaw_pitch(q.yaw, 0); auto stands = [&](vec3 p, f32 lo, f32 hi) { const int x = (int)std::floor((p.x - origin.x) / cell), z = (int)std::floor((p.z - origin.z) / cell); if (x < 0 || z < 0 || x >= w || z >= h) return -1; const std::span<const int> all = d->stack(z * w + x); for (size_t k = all.size(); k-- > 0;) if (const f32 y = height[(size_t)all[k]]; y <= hi) return y >= lo && cl.links[(size_t)all[k]] ? all[k] : -1; return -1; };
            int top = -1, low = -1; for (f32 t = .1f; t < 2.f && top < 0; t += .2f) top = stands(q.pos - way * t, q.pos.y - STEP, q.pos.y + STEP);
            for (f32 t = r + .1f; t < 2.6f && top >= 0 && low < 0; t += .2f) if (const int i = stands(q.pos + way * t, q.pos.y - DROP_MOST, q.pos.y - STEP * 2.f); i >= 0) if (const vec3 a = spot(top), b = spot(i); cylinder_clear(d->walls, a, b, r, a.y + STEP, a.y + HEAD, COL_BLOCKS_MOVE) && cylinder_clear(d->walls, b, b, r, b.y + STEP, a.y + HEAD, COL_BLOCKS_MOVE)) low = i;
            if (top < 0 || low < 0) { if (!c) LOGW("map %s: nobody can jump down at %.1f %.1f %.1f", m.name.c_str(), q.pos.x, q.pos.y, q.pos.z); continue; }
            if (std::none_of(cl.gates.begin(), cl.gates.end(), [&](const Detail::Gate& g) { return g.from == top && g.to == low; })) { cl.gates.push_back({top, low, 1}); cl.gates.push_back({low, top, 2}); d->gated[(size_t)top] |= (u8)(1 << c); d->gated[(size_t)low] |= (u8)(1 << c); }
        }
        std::sort(cl.gates.begin(), cl.gates.end(), [](const Detail::Gate& p, const Detail::Gate& q) { return p.from != q.from ? p.from < q.from : p.to < q.to; });
        // Connected regions. The main one holds most of the markers.
        cl.region.assign((size_t)n, NO_REGION); u16 next = 0; std::vector<u32> size; std::vector<int> stack;
        for (int i = 0; i < n; i++) {
            if (!cl.links[i] || cl.region[i] != NO_REGION || next == NO_REGION - 1) continue;
            size.push_back(0); stack.push_back(i); cl.region[i] = next; auto enter = [&](int j) { if (cl.region[j] == NO_REGION) { cl.region[j] = next; stack.push_back(j); } };
            while (!stack.empty()) { const int q = stack.back(); stack.pop_back(); size[next]++; for (int k = 0; k < 8; k++) if (cl.links[q] >> k & 1) enter(q + DZ[k] * w + DX[k]); d->gates(c, q, [&](int, int j, u8 way) { if (!way) enter(j); }); }
            next++;
        }
        cl.bare.assign((size_t)(w * h), 255); for (int z = 0; z < h; z++) for (int x = 0; x < w; x++) for (const int i : d->stack(z * w + x)) if (cl.links[(size_t)i]) cl.bare[(size_t)(z * w + x)] = 0;
        for (const int way : {1, -1}) for (int k = 0; k < w * h; k++) { const int at = way > 0 ? k : w * h - 1 - k, x = at % w, z = at / w; u8& b = cl.bare[(size_t)at]; auto from = [&](int a, int e) { if (a >= 0 && e >= 0 && a < w && e < h) b = (u8)std::min<int>(b, cl.bare[(size_t)(e * w + a)] + 1); }; from(x - way, z); for (int a = -1; a <= 1; a++) from(x + a, z - way); }
        u64 best = 0; for (u16 q = 0; q < next; q++) {
            u64 score = size[q]; for (const Marker* k : seeds) if (const int i = cell_at(k->pos); i >= 0 && cl.region[i] == q) score += 2000;
            if (score > best) { best = score; cl.main = q; }
        }
    }
    // Open edges, where one can fall to his death: the floor ends, it goes down deeper than a step, and neither a wall nor a handrail stands before it. Where exactly it ends the boxes say, not the squares.
    if (m.card.falls()) {
        const f32 deep = EDGE_DEEP; auto floor_there = [&](vec3 p) { return d->walls.blocked(p, p - vec3{0, .35f + STEP + .05f, 0}, COL_BLOCKS_MOVE); };      // p: .35 m over the height in question
        d->by_rim.assign(d->cells.size(), 0); std::vector<u32> front; std::vector<u32> place((size_t)n, 0); for (u32 k = 0; k < (u32)d->cells.size(); k++) place[(size_t)d->cells[k]] = k;
        auto away = [&](vec3 p, u16 r) { const Detail::Rim& q = d->rim[(size_t)r - 1]; const f32 along = clampf((p.x - q.at.x) * -q.out.y + (p.z - q.at.z) * q.out.x, -cell * .5f, cell * .5f); return length(vec3{p.x - q.at.x + q.out.y * along, 0, p.z - q.at.z - q.out.x * along}); };
        for (const Marker& q : m.markers) if (q.kind == "drop") { const vec3 way = dir_from_yaw_pitch(q.yaw, 0); d->jumps.push_back({q.pos, {way.x, way.z}}); }
        // A strip of floor beyond a handrail does not count: somebody must be able to stand on it or right beside it.
        auto open_step = [&](int i, int j) { return !d->walls.blocked(center(i) + vec3{0, height[(size_t)i] + .6f, 0}, center(j) + vec3{0, height[(size_t)j] + .6f, 0}, COL_BLOCKS_MOVE); };
        auto near_feet = [&](int i, int left, auto&& self) -> bool { if (d->cls[0].links[(size_t)i]) return true; if (!left) return false; int x, z; split(*this, i, x, z); const int s = storey_of(*this, i); for (int k = 0; k < 8; k++) if (const int j = beside(*this, x + DX[k], z + DZ[k], height[(size_t)i], s); j >= 0 && open_step(i, j) && self(j, left - 1, self)) return true; return false; };
        for (int i = 0; i < n; i++) if (height[(size_t)i] != NO_FLOOR) {
            int x, z; split(*this, i, x, z); const int s = storey_of(*this, i); const f32 y = height[(size_t)i]; int feet = -1; for (int k = 0; k < 8 && d->rim.size() < 65000; k += 2) {
                const int a = x + DX[k], b = z + DZ[k]; if (a >= 0 && b >= 0 && a < w && b < h) {
                    if (beside(*this, a, b, y, s) >= 0) continue;
                    const size_t j = (size_t)(b * w + a); f32 under = -1e9f; bool wall = false; for (u32 q = first[j]; q < first[j + 1]; q++) { wall |= slabs[q].y1 > y + STEP && slabs[q].y0 < y + HEAD; if (slabs[q].y1 <= y + STEP) under = std::max(under, slabs[q].y1); } if (wall || under > y - deep) continue;
                }
                if (feet < 0) feet = near_feet(i, 2, near_feet); if (!feet) break;
                const vec3 p = center(i) + vec3{0, y + .35f, 0}, out{(f32)DX[k], 0, (f32)DZ[k]}; if (floor_there(p + out * cell) || !cylinder_clear(d->walls, p, p + out * (cell * 1.4f), .25f, y + STEP, y + 1.3f, COL_BLOCKS_MOVE) || d->may_jump(p + out * .3f)) continue;      // a gap between two handrails counts when a body fits through
                f32 on = 0, off = cell; for (int t = 0; t < 7; t++) { const f32 mid = (on + off) * .5f; (floor_there(p + out * mid) ? on : off) = mid; }
                d->rim.push_back({{p.x + out.x * on, y, p.z + out.z * on}, {out.x, out.z}}); const u16 r = (u16)d->rim.size(); u16& mine = d->by_rim[place[(size_t)i]]; if (!mine || away(p, r) < away(p, mine)) mine = r; front.push_back(place[(size_t)i]);
            }
        }
        for (size_t at = 0; at < front.size(); at++) {      // and every square of the floor learns which piece is nearest, but not through walls
            const u32 me = front[at]; const int i = d->cells[me]; const u16 r = d->by_rim[me]; int x, z; split(*this, i, x, z); const int s = storey_of(*this, i); const f32 y = height[(size_t)i];
            for (int k = 0; k < 8; k++) if (const int j = beside(*this, x + DX[k], z + DZ[k], y, s); j >= 0) { const u32 q = place[(size_t)j]; const vec3 p = center(j); const f32 far = away(p, r); if (far > EDGE_FAR + cell || (d->by_rim[q] && away(p, d->by_rim[q]) <= far)) continue; const vec3 to = d->rim[(size_t)r - 1].at; if (d->walls.blocked(p + vec3{0, height[(size_t)j] + .6f, 0}, to + vec3{0, .6f, 0}, COL_BLOCKS_MOVE)) continue; d->by_rim[q] = r; front.push_back(q); }
        }
    }
    clearance.assign((size_t)n, 0); cost.assign((size_t)n, 0);
    for (int i = 0; i < n; i++) if (d->cls[0].links[i]) { const f32 q = std::min(d->dist[i], drop[i]); clearance[i] = (u8)clampf(std::floor(q / cell + .5f), 1.f, 255.f); cost[i] = d->fit[i] < .5f ? 9 : q < .6f ? 6 : q < .9f ? 2 : 0; }
}

// ---- small queries ----
int NavGrid::cell_at(vec3 p) const {
    if (!finite3(p) || !w) return -1;
    const f32 fx = (p.x - origin.x) / cell, fz = (p.z - origin.z) / cell; if (!(fx >= 0 && fz >= 0 && fx < (f32)w && fz < (f32)h)) return -1;
    const int x = (int)fx, z = (int)fz; int best = z * w + x; if (storeys.size() < 2) return best;
    const auto& d = *detail; const f32 top = p.y + .9f;       // a little above is allowed: the feet may be in a step, or p was only written down roughly
    for (u32 k = d.col[(size_t)best + 1], a = d.col[(size_t)best]; k-- > a;) if (d.tops[k] <= top) return d.cells[k];
    return best;                                            // nothing at his feet or below them: the ground floor's cell, which says so. Never the gallery over his head
}
vec3 NavGrid::middle(int c) const { int x, z; split(*this, c, x, z); return {origin.x + ((f32)x + .5f) * cell, height[(size_t)c], origin.z + ((f32)z + .5f) * cell}; }
static int cell_of(const NavGrid& g, vec3 p) { return g.cell_at(p); }
static vec3 spot_of(const NavGrid& g, int i) { const vec2 s = g.detail->spot[i]; int x, z; split(g, i, x, z); return {g.origin.x + (x + .5f) * g.cell + s.x, g.height[i], g.origin.z + (z + .5f) * g.cell + s.y}; }
std::span<const int> NavGrid::column(vec3 p) const {
    if (!finite3(p) || !w || detail->col.empty()) return {};
    const f32 fx = (p.x - origin.x) / cell, fz = (p.z - origin.z) / cell; if (!(fx >= 0 && fz >= 0 && fx < (f32)w && fz < (f32)h)) return {};
    return detail->stack((int)fz * w + (int)fx);
}
// How far it is to the open edge, and the way back from it. 0: he is beyond it already, or over nothing at all.
static f32 rim_off(const NavGrid& g, vec3 p, vec3& back) {
    back = {}; const auto& d = *g.detail; if (!g.w || d.rim.empty() || !finite3(p) || d.may_jump(p)) return NavGrid::EDGE_FAR;
    const int px = (int)std::floor((p.x - g.origin.x) / g.cell), pz = (int)std::floor((p.z - g.origin.z) / g.cell), c = g.cell_at(p); const bool over = c >= 0 && g.height[(size_t)c] != NavGrid::NO_FLOOR && p.y - g.height[(size_t)c] < 2.6f; const f32 y = over ? g.height[(size_t)c] : p.y;      // over a floor: also at the top of a jump
    f32 best = 1e9f; const NavGrid::Detail::Rim* by = nullptr; vec3 foot; const int r = over ? 1 : 3;
    for (int z = std::max(0, pz - r); z <= std::min(g.h - 1, pz + r); z++) for (int x = std::max(0, px - r); x <= std::min(g.w - 1, px + r); x++) for (u32 k = d.col[(size_t)(z * g.w + x)]; k < d.col[(size_t)(z * g.w + x) + 1]; k++) if (d.by_rim[k] && std::fabs(d.tops[k] - y) <= (over ? STEP : 1.5f)) {
        const auto& q = d.rim[(size_t)d.by_rim[k] - 1]; const f32 along = clampf((p.x - q.at.x) * -q.out.y + (p.z - q.at.z) * q.out.x, -g.cell * .5f, g.cell * .5f); const vec3 f{q.at.x - q.out.y * along, q.at.y, q.at.z + q.out.x * along}; if (const f32 l = dist_xz(f, p); l < best) { best = l; by = &q; foot = f; } }
    if (!by) return over ? NavGrid::EDGE_FAR : 0.f;          // in the middle of a floor, or far out in the air
    const vec3 out{by->out.x, 0, by->out.y}, off = vec3{p.x - foot.x, 0, p.z - foot.z}; const f32 h = by->at.y + .35f;
    if ((best < .8f || !over) && !d.walls.blocked({p.x, h, p.z}, {p.x, h - .35f - STEP - .05f, p.z}, COL_BLOCKS_MOVE)) { back = best > .05f ? off * (-1.f / best) : -out; return 0.f; }
    if (best < NavGrid::EDGE_FAR) back = best > .05f ? off * (1.f / best) : -out;
    return std::min(best, NavGrid::EDGE_FAR);
}
f32 NavGrid::edge(vec3 p) const { vec3 back; return detail ? rim_off(*this, p, back) : EDGE_FAR; }
vec3 NavGrid::inward(vec3 p) const { vec3 back; if (detail) rim_off(*this, p, back); return back; }
size_t NavGrid::bytes() const {
    size_t n = 0; auto add = [&](const auto& v) { n += v.size() * sizeof(v[0]); }; add(height); add(clearance); add(cost); if (!detail) return n;
    add(detail->dist); add(detail->fit); add(detail->spot); add(detail->col); add(detail->cells); add(detail->tops); add(detail->rim); add(detail->by_rim); add(detail->gated); for (const auto& c : detail->cls) { add(c.links); add(c.region); add(c.gates); add(c.bare); } return n;
}
// ---- things that stand in the way for a while ----
void NavGrid::blocks(const std::vector<Obb>& boxes) {
    if (!detail || !w) return; Detail& d = *detail; for (const Detail::Block& b : d.blocks) if (b.shut) { LOGE("the way grid already has its blocks"); return; }
    d.blocks.clear(); d.base.clear(); const f32 reach = CLASS_RADIUS[1] + cell * 1.5f; std::vector<u8> seen(height.size(), 0);
    for (const Obb& o : boxes) {
        Detail::Block b; b.box = o; const bool solid = o.flags & COL_BLOCKS_MOVE; b.wall = (i32)d.walls.statics.size(); d.walls.statics.push_back(o); CollisionWorld one; one.statics.push_back(o); one.statics[0].flags = COL_BLOCKS_MOVE; const aabb r = obb_bounds(o);
        const int x0 = std::max(0, (int)std::floor((r.lo.x - reach - origin.x) / cell)), x1 = std::min(w - 1, (int)std::floor((r.hi.x + reach - origin.x) / cell)), z0 = std::max(0, (int)std::floor((r.lo.z - reach - origin.z) / cell)), z1 = std::min(h - 1, (int)std::floor((r.hi.z + reach - origin.z) / cell));
        for (int z = z0; z <= z1 && solid; z++) for (int x = x0; x <= x1; x++) for (const int i : d.stack(z * w + x)) {
            const f32 y = height[(size_t)i]; if (r.hi.y <= y + STEP || r.lo.y >= y + HEAD) continue;
            const vec3 m = middle(i); f32 l[2]; to_box(std::cos(o.yaw), std::sin(o.yaw), m.x - o.center.x, m.z - o.center.z, l[0], l[1]); const f32 gx = std::max(std::fabs(l[0]) - o.half.x, 0.f), gz = std::max(std::fabs(l[1]) - o.half.z, 0.f);
            Detail::Cut q{i, std::sqrt(gx * gx + gz * gz), {0, 0}}; const vec3 from = spot_of(*this, i); for (int c = 0; c < 2; c++) {
                auto cut = [&](int j) { const vec3 to = spot_of(*this, j); return !cylinder_clear(one, from, to, CLASS_RADIUS[c], std::max(from.y, to.y) + STEP, std::min(from.y, to.y) + HEAD, COL_BLOCKS_MOVE); };
                for (u32 k = d.cls[c].links[(size_t)i]; k; k &= k - 1) if (const int bit = __builtin_ctz(k); cut(i + DZ[bit] * w + DX[bit])) q.links[c] |= (u8)(1 << bit);
                auto& g = d.cls[c].gates; if (!d.gated.empty() && d.gated[(size_t)i] >> c & 1) for (auto a = std::lower_bound(g.begin(), g.end(), i, [](const Detail::Gate& p, int n) { return p.from < n; }); a != g.end() && a->from == i; ++a) if (cut(a->to)) b.gates[c].push_back((int)(a - g.begin()));
            }
            b.cuts.push_back(q); if (!seen[(size_t)i]) { seen[(size_t)i] = 1; d.base.push_back({i, d.dist[(size_t)i], clearance[(size_t)i], {d.cls[0].links[(size_t)i], d.cls[1].links[(size_t)i]}}); }
        }
        d.blocks.push_back(std::move(b));
    }
    d.walls.build(); for (const Detail::Block& b : d.blocks) wall_put(d.walls, b.wall, b.box, false);
}
void NavGrid::block(int i, bool shut) {
    if (!detail || i < 0 || i >= (int)detail->blocks.size() || detail->blocks[(size_t)i].shut == shut) return;
    Detail& d = *detail; Detail::Block& me = d.blocks[(size_t)i]; me.shut = shut; wall_put(d.walls, me.wall, me.box, shut);
    for (const Detail::Base& b : d.base) { d.dist[(size_t)b.cell] = b.dist; clearance[(size_t)b.cell] = b.clear; for (int c = 0; c < 2; c++) d.cls[c].links[(size_t)b.cell] = b.links[c]; }
    for (const Detail::Block& b : d.blocks) for (int c = 0; c < 2; c++) for (const int g : b.gates[c]) d.cls[c].gates[(size_t)g].way &= (u8)~GATE_SHUT;
    for (const Detail::Block& b : d.blocks) if (b.shut) {
        for (const Detail::Cut& q : b.cuts) { d.dist[(size_t)q.cell] = std::min(d.dist[(size_t)q.cell], q.dist); for (int c = 0; c < 2; c++) d.cls[c].links[(size_t)q.cell] &= (u8)~q.links[c]; if (!d.cls[0].links[(size_t)q.cell]) clearance[(size_t)q.cell] = 0; }
        for (int c = 0; c < 2; c++) for (const int g : b.gates[c]) d.cls[c].gates[(size_t)g].way |= GATE_SHUT;
    }
}
f32 NavGrid::floor_y(vec3 p) const { const int i = cell_of(*this, p); return i >= 0 && height[i] != NO_FLOOR ? height[i] : p.y; }

bool NavGrid::walkable(vec3 p, f32 radius) const {
    const int i = cell_of(*this, p); if (i < 0 || height[i] == NO_FLOOR) return false;
    const f32 half = cell * .7072f; if (detail->dist[i] >= radius + half) return true;
    if (detail->dist[i] + half < radius) return false;
    static thread_local std::vector<Wall> near; const f32 y0 = height[i] + STEP, y1 = height[i] + HEAD; gather_walls(detail->walls, {{p.x - radius, y0, p.z - radius}, {p.x + radius, y1, p.z + radius}}, COL_BLOCKS_MOVE, 0, false, near);
    for (const Wall& q : near) { f32 nx, nz; if (q.y1 > y0 && q.y0 < y1 && wall_distance(q, p.x, p.z, nx, nz) < radius) return false; }
    return true;
}
bool NavGrid::straight(vec3 a, vec3 b, f32 radius) const {
    int i = cell_of(*this, a); const int e = cell_of(*this, b); if (i < 0 || e < 0 || height[i] == NO_FLOOR || height[e] == NO_FLOOR) return false;
    // Floor along the line, cell by cell: no holes, no steps higher than a body can climb.
    f32 lo = height[i], hi = height[i], last = height[i]; const f32 dx = b.x - a.x, dz = b.z - a.z; int x, z, ex, ez; split(*this, i, x, z); split(*this, e, ex, ez); const int sx = dx > 0 ? 1 : -1, sz = dz > 0 ? 1 : -1; int s = storey_of(*this, i);
    const f32 stepx = std::fabs(dx) > 1e-6f ? cell / std::fabs(dx) : 1e30f, stepz = std::fabs(dz) > 1e-6f ? cell / std::fabs(dz) : 1e30f;
    f32 tx = std::fabs(dx) > 1e-6f ? (origin.x + (x + (sx > 0)) * cell - a.x) / dx : 1e30f, tz = std::fabs(dz) > 1e-6f ? (origin.z + (z + (sz > 0)) * cell - a.z) / dz : 1e30f;
    struct Part { f32 t, y; }; static thread_local std::vector<Part> parts; parts.assign(1, {0.f, last});      // where the line enters each cell, and the floor there
    for (int guard = w + h + 4; (x != ex || z != ez) && guard > 0; guard--) {
        const f32 at = std::min(tx, tz); if (tx < tz) { x += sx; tx += stepx; } else { z += sz; tz += stepz; }
        if (x < 0 || z < 0 || x >= w || z >= h || std::min(tx - stepx, tz - stepz) > 1.f) break;
        i = beside(*this, x, z, last, s); if (i < 0) return false;
        const f32 y = height[(size_t)i]; if (storeys.size() > 1) s = storey_of(*this, i); last = y; lo = std::min(lo, y); hi = std::max(hi, y); parts.push_back({sat(at), y});
    }
    if (std::fabs(last - height[(size_t)e]) > STEP) return false;                       // b lies on the floor above or below
    if (hi - lo < 1.f && cylinder_clear(detail->walls, a, b, radius, hi + STEP, lo + HEAD, COL_BLOCKS_MOVE) && (hi - lo < .01f || cylinder_clear(detail->walls, a, b, radius, lo + STEP, hi + STEP + .01f, COL_BLOCKS_MOVE))) return true;
    if (hi - lo < .15f) return false;
    // A staircase: seen from its foot the upper steps are a wall, but from every step the next one is only a step. So piece by piece, each with the floor it has.
    for (size_t k = 0; k < parts.size(); k++) {
        const f32 t0 = parts[k].t, t1 = k + 1 < parts.size() ? parts[k + 1].t : 1.f, y0 = parts[k ? k - 1 : k].y, y1 = parts[k].y, y2 = parts[std::min(k + 1, parts.size() - 1)].y;
        if (!cylinder_clear(detail->walls, lerp(a, b, t0), lerp(a, b, t1), radius, std::max({y0, y1, y2}) + STEP, std::min({y0, y1, y2}) + HEAD, COL_BLOCKS_MOVE)) return false;
    }
    return true;
}
// The linked cell closest to p, searched in growing rings. region = only cells of that region (NO_REGION = any). A cell on the other side of a wall counts as farther away.
static int snap(const NavGrid& g, vec3 p, int c, u16 region, f32 max_d) {
    if (!g.w || !finite3(p)) return -1;
    const auto& cl = g.detail->cls[c]; const int px = std::clamp((int)std::floor((p.x - g.origin.x) / g.cell), 0, g.w - 1), pz = std::clamp((int)std::floor((p.z - g.origin.z) / g.cell), 0, g.h - 1), rings = (int)std::ceil(max_d / g.cell) + 1;
    if (!g.detail->rim.empty()) { f32 low = 1e30f; for (const NavGrid::Storey& q : g.storeys) low = std::min(low, q.lo); p.y = std::max(p.y, low); }      // somebody who fell out of the map is looked for from the lowest floor
    int best = -1; f32 best_d = max_d;
    auto look = [&](int x, int z) {
        const f32 ax = (f32)(x - px) * g.cell, az = (f32)(z - pz) * g.cell, m = best_d + g.cell * 1.5f; if (ax * ax + az * az > m * m) return;      // the corner of a ring: too far in any case
        for (u32 q = g.detail->col[(size_t)(z * g.w + x)]; q < g.detail->col[(size_t)(z * g.w + x) + 1]; q++) {
            const int i = g.detail->cells[q]; if (std::fabs(g.detail->tops[q] - p.y) * .5f > best_d + 1.f || !cl.links[i] || (region != NO_REGION && cl.region[i] != region)) continue;
            const vec3 s = spot_of(g, i); f32 d = dist_xz(s, p) + (s.y > p.y ? 1.5f : .5f) * std::max(0.f, std::fabs(s.y - p.y) - STEP); if (d >= best_d) continue;      // whoever stands on a shelf is reached from below, not from the gallery over his head
            if (d > .3f && !cylinder_clear(g.detail->walls, p, s, .05f, s.y + 1.2f, s.y + 1.5f, COL_BLOCKS_MOVE)) d += 2.f;
            if (d < best_d) { best_d = d; best = i; }
        }
    };
    // Squares without a floor are jumped over: `bare` says how many there are at least, whichever way one goes. Beside a deck, over the sea, that is nearly all of them.
    const u8* bare = cl.bare.data(); auto none = [&](int x, int z) { return x < 0 || x >= g.w ? 1 << 20 : (int)bare[z * g.w + x]; };
    for (int r = bare[pz * g.w + px]; r <= rings; r++) {
        if ((r - 1.5f) * g.cell > best_d) break;
        auto row = [&](int z) { if (z >= 0 && z < g.h) for (int x = std::max(0, px - r), e = std::min(g.w - 1, px + r); x <= e;) { const int k = bare[z * g.w + x]; if (!k) look(x, z); x += std::max(1, k); } };
        row(pz - r); if (!r) continue;
        for (int z = std::max(0, pz - r + 1), e = std::min(g.h - 1, pz + r - 1); z <= e;) { const int k = none(px - r, z), q = none(px + r, z); if (!k) look(px - r, z); if (!q) look(px + r, z); z += std::max(1, std::min(k, q)); }
        row(pz + r);
    }
    return best;
}
vec3 NavGrid::nearest(vec3 p, f32 radius) const {
    if (!w) return p;
    const int c = class_for(radius), i = cell_of(*this, p); const auto& cl = detail->cls[c];
    if (i >= 0 && cl.links[i] && cl.region[i] == cl.main && walkable(p, radius)) return {p.x, height[i], p.z};
    int s = snap(*this, p, c, cl.main, 12.f); if (s < 0) s = snap(*this, p, c, cl.main, 200.f);
    return s < 0 ? p : spot_of(*this, s);
}

// ---- search ----
namespace {
// Priorities only ever grow by a bounded amount, so a ring of buckets gives the next cell without any sorting. Used entries are taken again at once: the queue stays as small as the front of the wave and never leaves the cache.
struct Queue {
    static constexpr int RING = 1024; struct Entry { int cell; u32 g; int next; };
    std::vector<Entry> pool; int head[RING], spare = -1, count = 0; u32 at = 0;
    void clear(u32 first) { pool.clear(); std::fill(head, head + RING, -1); spare = -1; count = 0; at = first; }
    void push(int cell, u32 cost, u32 priority) { int& b = head[priority % RING]; int i = spare; if (i >= 0) { spare = pool[(size_t)i].next; pool[(size_t)i] = {cell, cost, b}; } else { i = (int)pool.size(); pool.push_back({cell, cost, b}); } b = i; count++; }
    bool pop(Entry& e) { if (!count) return false; while (head[at % RING] < 0) at++; int& b = head[at % RING]; const int i = b; e = pool[(size_t)i]; b = e.next; pool[(size_t)i].next = spare; spare = i; count--; return true; }
};
struct Search : Queue { std::vector<u16> g; std::vector<u8> from; std::vector<int> touched; };
Search& search() { static thread_local Search s; return s; }

// The eight neighbors in the order they lie in memory: the row before, the left one, the row after, the right one. LINK = their link bits, OPEN = link bits of a cell as a mask over these lanes.
constexpr u8 LINK[8] = {5, 6, 7, 4, 3, 2, 1, 0};
struct Lanes { alignas(16) u16 of[256][8]; constexpr Lanes() : of{} { for (int m = 0; m < 256; m++) for (int k = 0; k < 8; k++) of[m][k] = m >> LINK[k] & 1 ? 0xFFFF : 0; } };
constexpr Lanes OPEN;
struct Around { int w, cells, side[8]; explicit Around(const NavGrid& n) : w(n.w), cells(n.cells()) { for (int k = 0; k < 8; k++) side[k] = DZ[LINK[k]] * w + DX[LINK[k]]; } };
// Calls reach(cell, link bit, effort) for every neighbor of cell i that is reached with less effort than d[] says when coming through i with effort g. Compares all eight at once: which of them improve is
// nothing a processor could guess, and guessing wrong would cost more than the work itself. `enter` = extra effort of the cells to be entered; flow fields run backwards and pass none.
template <class F> inline void spread(const Around& a, const u16* d, const u8* enter, int i, u32 links, u32 g, F&& reach) {
    const int w = a.w;
    if (i <= w || i + w + 3 > a.cells) { for (u32 m = links; m; m &= m - 1) { const int k = __builtin_ctz(m), j = i + DZ[k] * w + DX[k]; const u32 to = std::min(g + ((k & 1) ? 14u : 10u) + (enter ? (u32)nav_effort(enter[j]) : 0u), 65534u); if (to < d[j]) reach(j, k, to); } return; }
    const __m128i none = _mm_setzero_si128(), one = _mm_set1_epi16(1); __m128i to = _mm_adds_epu16(_mm_set1_epi16((i16)std::min(g, 65535u)), _mm_setr_epi16(14, 10, 14, 10, 14, 10, 14, 10));
    if (enter) { i32 before, after; std::memcpy(&before, enter + i - w - 1, 4); std::memcpy(&after, enter + i + w - 1, 4); const __m128i c = _mm_unpacklo_epi8(_mm_unpacklo_epi32(_mm_cvtsi32_si128(before), _mm_cvtsi32_si128(after)), none); const __m128i all = _mm_insert_epi16(_mm_insert_epi16(c, enter[i - 1], 3), enter[i + 1], 7); to = _mm_adds_epu16(to, _mm_add_epi16(all, _mm_and_si128(_mm_cmpgt_epi16(all, _mm_set1_epi16(NAV_CLOSED - 1)), _mm_set1_epi16(650)))); }
    to = _mm_sub_epi16(_mm_adds_epu16(to, one), one);       // 65535 is kept for "cannot be reached"
    __m128i now = _mm_unpacklo_epi64(_mm_loadl_epi64((const __m128i*)(d + i - w - 1)), _mm_loadl_epi64((const __m128i*)(d + i + w - 1))); now = _mm_insert_epi16(_mm_insert_epi16(now, d[i - 1], 3), d[i + 1], 7);
    const __m128i gain = _mm_and_si128(_mm_subs_epu16(now, to), _mm_load_si128((const __m128i*)OPEN.of[links]));
    u32 m = ~(u32)_mm_movemask_epi8(_mm_packs_epi16(_mm_cmpeq_epi16(gain, none), none)) & 0xFF; if (!m) return;
    alignas(16) u16 effort[8]; _mm_store_si128((__m128i*)effort, to); for (; m; m &= m - 1) { const int k = __builtin_ctz(m); reach(i + a.side[k], (int)LINK[k], (u32)effort[k]); }
}
}
bool NavGrid::path(vec3 from, vec3 to, f32 radius, std::vector<vec3>& out) const {
    out.clear(); if (!w || !finite3(from) || !finite3(to)) return false;
    const int c = class_for(radius); const auto& cl = detail->cls[c]; const f32 body = CLASS_RADIUS[c];
    int s = snap(*this, from, c, cl.main, 4.f); if (s < 0) s = snap(*this, from, c, NO_REGION, 12.f);
    if (s < 0) return false;
    const u16 region = cl.region[s]; const int e = snap(*this, to, c, region, 8.f); if (e < 0) return false;
    Search& q = search(); int ex, ez, sx0, sz0; split(*this, e, ex, ez); split(*this, s, sx0, sz0); const f32 ey = height[(size_t)e], up = detail->tall ? 23.f : 0.f;
    auto guess = [&](int x, int z, int j) { x = std::abs(x - ex); z = std::abs(z - ez); const u32 v = (u32)(10 * std::max(x, z) + 4 * std::min(x, z)); return up > 0 ? std::max(v, (u32)(up * std::max(0.f, ey - height[(size_t)j]))) : v; };      // whole floors over each other: a meter up takes more than two squares of stairs. Down he may jump
    if (q.g.size() < (size_t)cells()) { q.g.assign((size_t)cells(), 65535); q.from.assign((size_t)cells(), 0); }
    q.clear(guess(sx0, sz0, s)); q.g[s] = 0; q.from[s] = 8; q.touched.assign(1, s); q.push(s, 0, q.at); bool found = false; const Around around(*this);
    for (Queue::Entry n; q.pop(n);) {
        if (n.g != q.g[n.cell]) continue;
        if (n.cell == e) { found = true; break; }
        int x, z; split(*this, n.cell, x, z);
        spread(around, q.g.data(), cost.data(), n.cell, cl.links[n.cell], n.g, [&](int j, int k, u32 g) { if (q.g[j] == 65535) q.touched.push_back(j); q.g[j] = (u16)g; q.from[j] = (u8)k; q.push(j, g, std::max(q.at, g + guess(x + DX[k], z + DZ[k], j))); });
        detail->gates(c, n.cell, [&](int, int j, u8 way) {  // up or down into another storey. from = 9 + the number of the gate that leads back
            const u32 g = std::min(n.g + (way ? DROP : GATE) + cost[(size_t)j], 65534u); if (way == 2 || g >= q.g[j]) return;
            if (q.g[j] == 65535) q.touched.push_back(j); q.g[j] = (u16)g; detail->gates(c, j, [&](int k, int back, u8) { if (back == n.cell) q.from[j] = (u8)(9 + k); }); int gx, gz; split(*this, j, gx, gz); q.push(j, g, std::max(q.at, g + guess(gx, gz, j))); });
    }
    for (int i : q.touched) q.g[i] = 65535;                 // clean for the next search
    if (!found) return false;
    static thread_local std::vector<int> cells; static thread_local std::vector<vec3> raw; cells.clear(); raw.clear();
    for (int i = e;;) { cells.push_back(i); const int k = q.from[i]; if (k == 8) break; i = k > 8 ? detail->gate(c, i, k - 9) : i - (DZ[k] * w + DX[k]); }
    std::reverse(cells.begin(), cells.end());
    raw.push_back({from.x, height[s], from.z}); for (int i : cells) raw.push_back(spot_of(*this, i));
    const int ti = cell_of(*this, to); if (ti >= 0 && height[ti] != NO_FLOOR && std::fabs(height[ti] - to.y) < STEP + .1f && walkable(to, std::min(radius, body)) && straight(raw.back(), to, std::min(radius, body))) raw.push_back({to.x, height[ti], to.z});
    // Pull the string tight: from each corner go straight to the farthest point that can be reached. Keep as much distance from walls as the found route had.
    const int last = (int)raw.size() - 1; auto width = [&](int a, int b) { f32 r = body + .16f; for (int i = std::max(a, 1); i <= std::min(b, (int)cells.size()); i++) r = std::min(r, detail->fit[cells[i - 1]] - .01f); return std::max(r, body); };
    auto worst = [&](int a, int b) { int m = 12; for (int i = std::max(a, 1); i <= std::min(b, (int)cells.size()); i++) m = std::max<int>(m, cost[cells[i - 1]]); return m; };
    static thread_local std::vector<int> dear; dear.assign(1, 0); for (const int k : cells) dear.push_back(dear.back() + (cost[k] >= WRECK_COST ? nav_effort(cost[k]) : 0));      // up to each cell: what the way costs under and beside wrecks
    auto quiet = [&](int a, int b, int limit) {             // do not straighten a detour that was made because of expensive cells
        const int steps = (int)(dist_xz(raw[a], raw[b]) / cell) + 1; for (int i = 1; i < steps; i++) { const int k = cell_of(*this, lerp(raw[a], raw[b], (f32)i / steps)); if (k >= 0 && cost[k] > limit) return false; }
        return limit < WRECK_COST || strain(raw[a], raw[b]) <= (f32)(dear[std::min((size_t)b, cells.size())] - dear[std::max(a - 1, 0)]) * 1.42f;      // he may stand beside a wreck himself: then the sum decides, not the dearest cell
    };
    auto direct = [&](int a, int b) { return b == a + 1 || (quiet(a, b, worst(a, b)) && (straight(raw[a], raw[b], width(a, b)) || (a == 0 && straight(raw[a], raw[b], std::min(radius, body))))); };
    for (int i = 0; i < last;) {
        int good = i + 1, reach = 2; while (i + reach <= last && direct(i, i + reach)) { good = i + reach; reach *= 2; }
        int bad = std::min(i + reach, last + 1); while (bad - good > 1) { const int mid = (good + bad) / 2; if (direct(i, mid)) good = mid; else bad = mid; }
        out.push_back(raw[good]); i = good;
    }
    // Corners sit on grid spots; slide each toward the straight line between its neighbours while the way stays free.
    for (int pass = 0; pass < 2; pass++) for (size_t i = 0; i + 1 < out.size(); i++) {
        const vec3 a = i ? out[i - 1] : raw[0], b = out[i + 1], ab = b - a; const f32 l2 = ab.x * ab.x + ab.z * ab.z; if (l2 < 1e-4f) continue;
        const f32 t = clampf(((out[i].x - a.x) * ab.x + (out[i].z - a.z) * ab.z) / l2, 0.f, 1.f); const vec3 goal = a + ab * t; const int k0 = cell_of(*this, out[i]); if (k0 < 0) continue;
        for (f32 f : {.8f, .4f, .2f, .1f}) {
            vec3 p = lerp(out[i], goal, f); const int k = cell_of(*this, p); if (k < 0 || height[k] == NO_FLOOR || cost[k] > std::max<int>(12, cost[k0])) continue;
            p.y = height[k]; const f32 r = std::max(body, std::min(body + .16f, detail->fit[k0] - .01f)); if (straight(a, p, r) && straight(p, b, r)) { out[i] = p; break; }
        }
    }
    for (size_t i = 0; i + 1 < out.size();) { const vec3 a = i ? out[i - 1] : raw[0]; const f32 l = dist_xz(a, out[i + 1]); if (l < 1e-3f || dist_xz(a, out[i]) + dist_xz(out[i], out[i + 1]) - l < .004f) out.erase(out.begin() + (long)i); else i++; }     // corners that no longer turn
    return true;
}

struct NavGrid::FlowWork::Front : Queue {};
bool NavGrid::flow_slice(vec3 goal, Flow& out, FlowWork& work, f32 radius, int cells, f32 far) const {
    Flow& f = work.next; if (!work.front) work.front = std::make_shared<FlowWork::Front>();
    Queue& q = *work.front;
    if (!work.busy) {
        f.goal = goal; f.size_class = (u8)class_for(radius); f.dist.assign((size_t)this->cells(), 65535); const int s = w ? snap(*this, goal, f.size_class, detail->cls[f.size_class].main, 8.f) : -1;
        if (s < 0) { std::swap(f, out); return true; }
        if (dist_xz(goal, spot_of(*this, s)) > cell) f.goal = spot_of(*this, s); else f.goal.y = height[s];
        q.clear(0); f.dist[s] = 0; q.push(s, 0, 0); work.busy = true;
    }
    if (f.dist.size() != (size_t)this->cells()) { work.busy = false; return false; }         // the grid was built anew in between: start again next time
    const auto& links = detail->cls[f.size_class].links; const Around around(*this); u16* const d = f.dist.data(); const u32 end = far > 0 ? (u32)(far / cell * 10.f) : 65535u;
    for (Queue::Entry n; cells > 0 && q.pop(n);) {
        if (n.g != d[n.cell]) continue;
        if (n.g > end) { q.clear(0); break; }                // whatever is still in the queue lies even farther away
        cells--; spread(around, d, nullptr, n.cell, links[n.cell], n.g + (u32)nav_effort(cost[n.cell]), [&](int j, int, u32 g) { d[j] = (u16)g; q.push(j, g, g); });       // walking the other way: the effort of entering this cell
        detail->gates(f.size_class, n.cell, [&](int, int j, u8 way) { const u32 g = std::min(n.g + (way ? DROP : GATE) + (u32)nav_effort(cost[(size_t)n.cell]), 65534u); if (way != 1 && g < d[j]) { d[j] = (u16)g; q.push(j, g, g); } });
    }
    if (q.count) return false;
    work.busy = false; std::swap(f, out); return true;
}
void NavGrid::flow(vec3 goal, Flow& out, f32 radius) const { static thread_local FlowWork work; work.busy = false; flow_slice(goal, out, work, radius, cells() + 1); }
int NavGrid::dearest(vec3 a, vec3 b) const { const int steps = (int)(dist_xz(a, b) / (cell * .5f)) + 1; int most = 0; for (int i = 0; i <= steps; i++) if (const int c = cell_of(*this, lerp(a, b, (f32)i / (f32)steps)); c >= 0) most = std::max<int>(most, cost[c]); return most; }
f32 NavGrid::strain(vec3 a, vec3 b) const { const f32 far = dist_xz(a, b); const int steps = (int)(far / (cell * .5f)) + 1; f32 sum = 0; for (int i = 0; i < steps; i++) if (const int c = cell_of(*this, lerp(a, b, ((f32)i + .5f) / (f32)steps)); c >= 0 && cost[c] >= WRECK_COST) sum += (f32)nav_effort(cost[c]); return sum * far / (cell * (f32)steps); }
vec3 NavGrid::flow_dir(const Flow& f, vec3 p) const {
    if (!w || f.dist.size() != (size_t)cells() || f.size_class > 1) return {};
    const f32 r = CLASS_RADIUS[f.size_class]; const vec3 to_goal{f.goal.x - p.x, 0, f.goal.z - p.z}; const f32 gd = length(to_goal); if (gd < .15f && std::fabs(f.goal.y - p.y) < HEAD * .5f) return {};
    int i = cell_of(*this, p); if (i < 0 || f.dist[i] == 65535) {
        // Too close to a wall or a railing for the grid: on to the cell nearby with the shortest way left. Back to the closest one would send him to and fro at a corner.
        if (i >= 0 && height[(size_t)i] != NO_FLOOR) { int x, z, best = -1; split(*this, i, x, z); const f32 y = height[(size_t)i]; f32 low = 1e9f; for (int b = z - 2; b <= z + 2; b++) for (int a = x - 2; a <= x + 2; a++) for (int s = 0; s < (int)storeys.size(); s++) if (const int j = cell_in(s, a, b); j >= 0 && f.dist[(size_t)j] != 65535 && std::fabs(height[(size_t)j] - y) < STEP * 2.f) { const vec3 q = spot_of(*this, j); const f32 v = (f32)f.dist[(size_t)j] + dist_xz(q, p) / cell * 10.f; if (v < low && straight(p, q, r - .1f)) { low = v; best = j; } } if (best >= 0) return normalize(vec3{spot_of(*this, best).x - p.x, 0, spot_of(*this, best).z - p.z}); }
        i = snap(*this, p, f.size_class, detail->cls[f.size_class].main, 6.f); if (i < 0 || f.dist[i] == 65535) return {}; const vec3 s = spot_of(*this, i); if (dist_xz(s, p) > .1f) return normalize(vec3{s.x - p.x, 0, s.z - p.z}); }
    if (gd < 6.f && straight(p, f.goal, r - .05f) && dearest(p, f.goal) < WRECK_COST) return to_goal / gd;      // what the map does not know about, a wreck, only shows in the cost
    // Follow the field a few cells ahead and head for the farthest of them in plain reach: smooth curves instead of eight directions.
    int ahead[9], n = 0; ahead[n++] = i;
    while (n < 9) { int best = -1; u32 low = f.dist[i]; for (u32 m = detail->cls[f.size_class].links[i]; m; m &= m - 1) { const int k = __builtin_ctz(m), j = i + DZ[k] * w + DX[k]; const u32 v = f.dist[j] + ((k & 1) ? 4u : 0u); if (f.dist[j] < f.dist[i] && (best < 0 || v < low)) { low = v; best = j; } } detail->gates(f.size_class, i, [&](int, int j, u8 way) { if (way != 2 && f.dist[j] < f.dist[i] && (best < 0 || f.dist[j] < low)) { low = f.dist[j]; best = j; } }); if (best < 0) break; ahead[n++] = i = best; }
    int dear[9] = {}; for (int k = 1; k < n; k++) dear[k] = dear[k - 1] + (cost[ahead[k]] >= WRECK_COST ? nav_effort(cost[ahead[k]]) : 0);      // no short cut across a wreck which the way itself goes round
    for (int k = n - 1; k > 0; k = k > 3 ? k - 3 : k - 1) { const vec3 s = spot_of(*this, ahead[k]); if (dist_xz(s, p) > .12f && straight(p, s, r - .02f) && strain(p, s) <= (f32)dear[k] * 1.42f + (cost[ahead[0]] >= WRECK_COST ? .7f * (f32)nav_effort(cost[ahead[0]]) : 0.f)) return normalize(vec3{s.x - p.x, 0, s.z - p.z}); }
    // Squeezed against a corner: first to the free spot of this cell, from there the next cell is always reachable.
    const vec3 own = spot_of(*this, ahead[0]), next = n > 1 ? spot_of(*this, ahead[1]) : own; if (dist_xz(own, p) > .1f && !straight(p, next, r - .1f)) return normalize(vec3{own.x - p.x, 0, own.z - p.z});
    if (n > 1) return normalize(vec3{next.x - p.x, 0, next.z - p.z});
    return to_goal / gd;
}

// ---- cover ----
void find_cover(const MapData& m, const NavGrid& g, std::vector<CoverPoint>& out) {
    out.clear(); if (!g.w) return;
    CollisionWorld with; if (!m.blocks.empty()) { with.statics = m.world.statics; for (const MapBlock& b : m.blocks) with.statics.push_back(b.box); with.build(); } const CollisionWorld& world = m.blocks.empty() ? m.world : with;      // pallets are cover, too, until something rolls them flat
    constexpr f32 R = .36f, GAP = .1f, APART = .95f; const auto& cl = g.detail->cls[0]; std::map<std::pair<int, int>, std::vector<int>> grid;       // spots already taken, by 1 m square
    auto add = [&](vec3 p, f32 yaw, bool low) {
        const int i = g.cell_at(p); if (i < 0 || !g.walkable(p, R)) return;
        const vec3 chest = vec3{p.x, g.height[i] + .6f, p.z}; if (snap(g, p, 0, cl.main, .7f) < 0 || !world.blocked(chest, chest + dir_from_yaw_pitch(yaw, 0) * 1.3f, COL_BLOCKS_BULLETS)) return;
        const int x = (int)std::floor(p.x), z = (int)std::floor(p.z); for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) if (auto it = grid.find({x + a, z + b}); it != grid.end()) for (int k : it->second) if (dist_xz(out[k].pos, p) < APART && std::fabs(out[k].pos.y - g.height[i]) < 1.f && std::fabs(wrap_pi(out[k].yaw - yaw)) < 1.2f) return;
        grid[{x, z}].push_back((int)out.size()); out.push_back({{p.x, g.height[i], p.z}, wrap_pi(yaw), low});
    };
    for (const Marker& k : m.markers) if (k.kind == "cover") {      // hand-placed ones first. a = 1 low, 2 tall. The wall is looked for: toward yaw first, then to the sides
        const vec3 at{k.pos.x, g.floor_y(k.pos), k.pos.z}; auto wall = [&](f32 yaw, f32 y) { return world.blocked(at + vec3{0, y, 0}, at + vec3{0, y, 0} + dir_from_yaw_pitch(yaw, 0) * 1.3f, COL_BLOCKS_BULLETS); };
        for (f32 turn : {0.f, PI * .5f, -PI * .5f, PI}) if (wall(k.yaw + turn, .6f)) { add(k.pos, k.yaw + turn, !wall(k.yaw + turn, 1.45f)); break; }
    }
    for (const Obb& o : world.statics) {
        if ((o.flags & (COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE)) != (COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE) || std::max(o.half.x, o.half.z) > 30.f) continue;
        const f32 base = o.center.y - o.half.y, c = std::cos(o.yaw), s = std::sin(o.yaw);
        for (int side = 0; side < 4; side++) {
            const bool on_x = side < 2; const f32 sign = side & 1 ? -1.f : 1.f, len = on_x ? o.half.z : o.half.x, deep = on_x ? o.half.x : o.half.z; if (len < .28f) continue;
            vec3 n, u; from_box(c, s, on_x ? sign : 0, on_x ? 0 : sign, n.x, n.z); from_box(c, s, on_x ? 0 : 1, on_x ? 1 : 0, u.x, u.z);        // out of the wall, along the wall
            vec3 face = vec3{o.center.x, base, o.center.z} + n * (deep + R + GAP); const f32 yaw = yaw_from_dir(-n), floor = g.floor_y(face), top = o.center.y + o.half.y - floor; if (base > floor + .35f || top < .75f) continue;
            face.y = floor; const bool low = top < 1.5f || ((o.flags & COL_LOW_COVER) && top < 1.7f);
            if (low) {
                const int k = std::max(1, (int)(len * 2.f / 1.5f)); for (int i = 0; i < k; i++) {
                    const vec3 p = face + u * (k == 1 ? 0.f : -len + .45f + (len * 2.f - .9f) * i / (k - 1)); if (!world.blocked(p + vec3{0, top + .3f, 0}, p + vec3{0, top + .3f, 0} - n * 3.f, COL_BLOCKS_BULLETS)) add(p, yaw, true);     // can shoot over it
                }
            } else for (f32 e : {-1.f, 1.f}) {              // tall: only the corners are useful, where one step sideways gives a view past it
                const vec3 p = face + u * (e * std::max(0.f, len - .3f)), lean = face + u * (e * (len + .4f)) + vec3{0, 1.4f, 0}; if (!g.walkable(lean, .3f)) continue;
                if (!world.blocked(lean, lean - n * (deep * 2.f + 3.f), COL_BLOCKS_BULLETS)) add(p, yaw, false);
            }
        }
    }
}
} // namespace bf
