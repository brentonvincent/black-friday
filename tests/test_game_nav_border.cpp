// Black Friday - nobody may leave the map, and nobody may find a spot where no one on the ground can shoot at him.
//   Starts from the whole floor and tries everything a body can do, again from every spot it gets to: walk through gaps, jump, slide and jump, climb, climb from a shopping cart.
#include "game/map.h"
#include "core/core.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <mutex>
#include <unordered_set>
using namespace bf;
static int g_fail = 0;
#define CHECK(c, ...) do { if (!(c)) { g_fail++; std::printf("FAIL %d: %s  ", __LINE__, #c); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
constexpr f32 STAND = 1.8f, CROUCH = 1.15f, DUCK = 1.f, JUMP = 6.1482f, CLIMB = 1.3f, DT = 1.f / 60, CART_TOP = 1.f;        // game/rules.h; a slide with an energy drink is the fastest start for a jump: 9.4 m/s
enum How : u8 { START, WALK, SHORT_JUMP, JUMP_UP, LONG_JUMP, CLIMB_UP, FROM_CART };
static const char* HOW[] = {"start", "walk", "short jump", "jump", "slide and jump", "climb", "climb from a cart"};
struct Spot { vec3 p; int from; How how; };

// The open floor in connected parts, by its own flood fill, so it does not repeat a mistake of the grid.
struct Floor {
    const NavGrid& g; std::vector<int> part; std::vector<int> size; int main = -1;
    int cell(vec3 p) const { return g.cell_at(p); } vec3 middle(int c) const { return g.middle(c); }      // upper floors have cells of their own
    Floor(const MapData& m, const NavGrid& grid) : g(grid), part((size_t)grid.cells(), -1) {
        std::vector<u8> open(part.size()); for (int c = 0; c < (int)part.size(); c++) open[c] = g.clearance[c] && g.height[c] != NavGrid::NO_FLOOR && g.walkable(middle(c), .4f);
        std::vector<int> todo; for (int c = 0; c < (int)part.size(); c++) if (open[c] && part[c] < 0) {
            part[c] = (int)size.size(); size.push_back(0); todo.push_back(c);
            while (!todo.empty()) { const int a = todo.back(); todo.pop_back(); size.back()++; const vec3 at = middle(a); const int x0 = (int)((at.x - g.origin.x) / g.cell), z0 = (int)((at.z - g.origin.z) / g.cell); for (int k = 0; k < 4; k++) for (int s = 0; s < (int)g.storeys.size(); s++) { const int x = x0 + (k == 0) - (k == 1), z = z0 + (k == 2) - (k == 3), b = x < 0 || z < 0 || x >= g.w || z >= g.h ? -1 : g.cell_in(s, x, z); if (b < 0 || !open[b] || part[b] >= 0 || std::fabs(g.height[b] - g.height[a]) > .45f || !g.straight(at, middle(b), .4f)) continue; part[b] = part[a]; todo.push_back(b); } }
        }
        for (const Marker* k : m.find("player_spawn")) if (const int c = cell(k->pos); c >= 0 && part[c] >= 0) main = part[c];
    }
    // Which part of the floor somebody stands on; right beside a wall the closest part he can see counts. -1 = on top of something, or in a gap that is too narrow for the grid
    int at(vec3 p, const CollisionWorld& w) const {
        const int c = cell(p); if (c < 0) return -2; if (part[c] >= 0 && std::fabs(g.height[c] - p.y) < .3f) return part[c];
        f32 best = 1.3f; int r = -1; for (int a = -3; a <= 3; a++) for (int b = -3; b <= 3; b++) { const int q = cell(p + vec3{(f32)a * g.cell, 0, (f32)b * g.cell}); if (q < 0 || part[q] < 0 || std::fabs(g.height[q] - p.y) > .3f) continue; const vec3 o = middle(q); if (const f32 d = dist_xz(o, p); d < best && !w.blocked(p + vec3{0, .5f, 0}, {o.x, p.y + .5f, o.z}, COL_BLOCKS_MOVE)) { best = d; r = part[q]; } }
        return r;
    }
    bool outside(vec3 p, const CollisionWorld& w) const { const int r = at(p, w); return r == -2 || (r >= 0 && r != main && size[r] > 100); }
};

// One try: from `start` in one direction. False when it leads nowhere
static bool go(const CollisionWorld& w, vec3 start, vec3 dir, How how, bool stands, vec3& end) {
    CharBody b; b.pos = start; b.grounded = true; b.height = char_fits(w, start, b.radius - .01f, CROUCH) ? CROUCH : DUCK; vec3 top;
    if (how == FROM_CART) { b.pos.y += CART_TOP; if (!char_fits(w, b.pos, b.radius - .01f, b.height)) return false; }
    if (how >= CLIMB_UP) { if (!find_mantle(w, b, dir, CLIMB, top) || top.y - b.pos.y < .25f) return false; end = top; return true; }
    if (how == WALK) b.height = DUCK; else if (!stands) return false;       // you cannot jump where you cannot stand (game/player.cpp)
    const f32 v = how == WALK ? 4.2f : how == SHORT_JUMP ? 2.f : how == JUMP_UP ? 5.f : 9.4f; b.vel = dir * v; if (how != WALK) { b.vel.y = JUMP; b.grounded = false; }
    for (int t = 0; t < 240; t++) {
        if (how == WALK && t == 8) b.vel.x = b.vel.z = 0;
        if (how != WALK && b.vel.y < 3.f && find_mantle(w, b, dir, CLIMB, top) && top.y - b.pos.y >= .25f) { end = top; return true; }
        if (how != WALK) { const vec3 want = dir * v, off{want.x - b.vel.x, 0, want.z - b.vel.z}; const f32 l = length(off), s = l > 12.f * DT ? 12.f * DT / l : 1.f; b.vel.x += off.x * s; b.vel.z += off.z * s; }     // keeps pushing while in the air
        const bool flying = !b.grounded; if (flying) b.vel.y -= 9.f * DT;
        char_move(b, w, DT); if (!b.grounded) b.vel.y = std::max(b.vel.y - (flying ? 9.f : 18.f) * DT, -40.f);
        if (b.grounded && (how != WALK || t >= 8)) { end = b.pos; return true; }
    }
    return false;
}

int main(int argc, char** argv) {
    vfs_init(BF_DEV_DATA_DIR, nullptr); jobs_init(4); MapData m; if (!map_load(argc > 1 ? argv[1] : "store", m)) { std::printf("no map to test\n"); jobs_shutdown(); return 0; }
    NavGrid g; g.build(m); const Floor floor(m, g); const CollisionWorld& w = m.world; CHECK(floor.main >= 0, "no player spawn on open floor");
    std::vector<Spot> spots; auto key = [](vec3 p) { return ((u64)(u32)(int)std::floor(p.x / .5f + 1000) << 40) ^ ((u64)(u32)(int)std::floor(p.z / .5f + 1000) << 16) ^ (u64)(u32)(int)std::floor(p.y / .2f + 100); }; std::unordered_set<u64> seen;
    for (int c = 0; c < g.w * g.h; c++) if (floor.part[c] == floor.main && g.clearance[c] <= 4) spots.push_back({floor.middle(c), -1, START});      // far from everything there is nothing to climb
    const size_t ground = spots.size(); for (int c = g.w * g.h; c < g.cells(); c++) if (floor.part[c] == floor.main) spots.push_back({floor.middle(c), -1, START});      // from a gallery every jump counts
    const size_t upstairs = spots.size() - ground; std::map<std::pair<int, int>, std::vector<Spot>> exits; std::mutex lock;
    for (size_t done = 0; done < spots.size() && spots.size() < 400000;) {
        const size_t from = done, to = spots.size(); done = to; std::vector<Spot> found;
        parallel_for((int)(to - from), 64, [&](int a, int b) {
            std::vector<Spot> mine; for (int i = (int)from + a; i < (int)from + b; i++) {
                const vec3 p = spots[(size_t)i].p; const bool low = (size_t)i < ground, stands = char_fits(w, p, CharBody{}.radius - .01f, STAND); const int turns = low ? 8 : 16; const f32 phase = low ? (f32)(i % 7) * .11f : 0.f;
                for (int d = 0; d < turns; d++) for (How how : {WALK, SHORT_JUMP, JUMP_UP, LONG_JUMP, CLIMB_UP, FROM_CART}) if (vec3 end; (low ? how != SHORT_JUMP && how != LONG_JUMP : how != FROM_CART) && go(w, p, dir_from_yaw_pitch(phase + (f32)d * 2 * PI / (f32)turns, 0), how, stands, end)) mine.push_back({end, i, how});
            }
            std::lock_guard<std::mutex> hold(lock); found.insert(found.end(), mine.begin(), mine.end()); });
        std::sort(found.begin(), found.end(), [](const Spot& a, const Spot& b) { return a.from != b.from ? a.from < b.from : a.how < b.how; });     // the same result whatever the threads do
        for (const Spot& q : found) { const int r = floor.at(q.p, w); if (r == floor.main || !seen.insert(key(q.p)).second) continue; if (floor.outside(q.p, w)) { const vec3 a = spots[(size_t)q.from].p; exits[{(int)std::floor(a.x / 4), (int)std::floor(a.z / 4)}].push_back(q); } else spots.push_back(q); }
    }
    auto way = [&](Spot q) { std::vector<Spot> v{q}; while (v.back().from >= 0) v.push_back(spots[(size_t)v.back().from]); for (size_t i = std::min<size_t>(v.size(), 8); i-- > 0;) std::printf("      %-18s (%.1f, %.2f, %.1f)\n", HOW[v[i].how], v[i].p.x, v[i].p.y, v[i].p.z); };
    f32 top = 0; for (const Spot& q : spots) top = std::max(top, q.p.y); std::printf("%zu spots on the floor, %zu upstairs, %zu more on top of things and in gaps, highest %.2f m\n", ground, upstairs, spots.size() - ground - upstairs, top);
    int told = 0; for (auto& [at, list] : exits) if (told++ < 3) { std::printf("  a way out near (%d, %d), for example:\n", at.first * 4 + 2, at.second * 4 + 2); way(list[0]); } CHECK(exits.empty(), "a player can leave the map in %zu places", exits.size());

    // Spots above the floor or in gaps that nobody on the ground can shoot at. Looks for the chest of a crouching body from eye height, up to 24 m around.
    std::vector<u8> hidden(spots.size()); parallel_for((int)(spots.size() - ground), 64, [&](int a, int b) { for (int i = (int)ground + a; i < (int)ground + b; i++) {
        const vec3 p = spots[(size_t)i].p; bool hit = spots[(size_t)i].how == START; for (int k = 0; k < 1800 && !hit; k++) { const f32 an = (f32)(k / 2) * 2.39996f, r = .6f + 24.f * std::sqrt((f32)(k / 2) / 900.f); const int c = floor.cell({p.x + std::cos(an) * r, k & 1 ? p.y : 0, p.z + std::sin(an) * r}); if (c < 0 || floor.part[c] != floor.main) continue; const vec3 eye = floor.middle(c) + vec3{0, 1.5f, 0}; hit = !w.blocked(eye, p + vec3{0, .75f, 0}, COL_BLOCKS_BULLETS) || !w.blocked(eye, p + vec3{0, 1.05f, 0}, COL_BLOCKS_BULLETS); }
        hidden[(size_t)i] = !hit; } });
    std::map<std::pair<int, int>, std::vector<int>> nests; for (int i = (int)ground; i < (int)spots.size(); i++) if (hidden[(size_t)i]) nests[{(int)std::floor(spots[(size_t)i].p.x / 4), (int)std::floor(spots[(size_t)i].p.z / 4)}].push_back(i);
    told = 0; for (auto& [at, list] : nests) if (told++ < 3) { std::printf("  nobody can shoot at him near (%d, %d), %zu spots, for example:\n", at.first * 4 + 2, at.second * 4 + 2, list.size()); way(spots[(size_t)list[0]]); } CHECK(nests.empty(), "%zu places where nobody on the ground can shoot at a player", nests.size());
    jobs_shutdown(); std::printf(g_fail ? "border: %d checks failed\n" : "border ok\n", g_fail); return g_fail != 0;
}
