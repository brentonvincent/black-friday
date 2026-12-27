// Black Friday - blocks: see blocks.h.
#include "game/blocks.h"
#include "game/rules.h"
#include "phys/accel.h"
namespace bf {
std::vector<MapBlock> blocks_read(const std::vector<Marker>& markers, const MapCard& card) {
    std::vector<MapBlock> r; int more = 0;
    for (const Marker& m : markers) {
        if (m.kind != "block") continue;
        if (r.size() >= (size_t)MAX_BLOCKS) { more++; continue; }
        MapBlock b; b.name = m.name; b.mesh = {m.name, m.name + "_cracked", m.name + "_open"}; b.box.half = vec3{std::max(m.a, .1f), std::max(m.c, .1f), std::max(m.b, .1f)} * .5f; b.box.center = m.pos + vec3{0, b.box.half.y, 0}; b.box.yaw = m.yaw; b.box.surface = Surface::Cardboard; b.box.flags = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT | COL_THIN;
        for (const BlockKind& k : card.blocks) if (k.name == m.name) { b.mesh = k.mesh; b.box.surface = k.surface; b.box.flags = (u8)(COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | (k.sight ? COL_BLOCKS_SIGHT : 0) | (k.thin ? COL_THIN : 0) | (k.low ? COL_LOW_COVER : 0)); }
        r.push_back(std::move(b));
    }
    if (more) LOGE("map: %d blocks too many, %d are allowed", more, MAX_BLOCKS);
    return r;
}
const std::vector<MapBlock>& blocks_of(const Sim& s) { static const std::vector<MapBlock> NONE; return s.map ? s.map->blocks : NONE; }
u8 block_state(const Sim& s, int i) { return i < 0 || i >= MAX_BLOCKS ? (u8)BLOCK_SHUT : (u8)std::min(s.map_state[i / 16] >> (i % 16 * 2) & 3u, (u32)BLOCK_OPEN); }
// Out of the way: far below everything, and nobody asks for it. The tree keeps the room it had, so that it can come back at any time.
void wall_put(CollisionWorld& w, i32 index, const Obb& box, bool there) {
    if (index < 0 || index >= (i32)w.statics.size()) return;
    Obb& o = w.statics[(size_t)index]; o = box; if (!there) { o.center.y -= 1e4f; o.flags = 0; } if (!w.accel) return;
    for (CollisionWorld::Accel::Leaf& l : w.accel->leaves) for (int k = 0; k < 4; k++) if (l.index[k] == index) { l.c[1][k] = o.center.y; l.flags[k] = o.flags; return; }
}
// The state in Sim::map_state is what counts. What stands in the world and in the way grid follows it here, on every machine.
static void follow(Sim& s, int i) {
    SimPriv& v = pv(s); const u8 now = block_state(s, i); if (v.block_now[(size_t)i] == now) return;
    const bool was = v.block_now[(size_t)i] != BLOCK_OPEN, is = now != BLOCK_OPEN; v.block_now[(size_t)i] = now; if (was == is) return;
    wall_put(s.world, v.block_first + i, blocks_of(s)[(size_t)i].box, is); if (s.nav) s.nav->block(i, is);
}
static bool somebody_in(const Sim& s, const Obb& b) {
    auto in = [&](vec3 feet, f32 r, f32 tall) { const vec3 d = feet - b.center; return std::fabs(dot(d, right_of(b.yaw))) < b.half.x + r && std::fabs(dot(d, forward_of(b.yaw))) < b.half.z + r && feet.y < b.center.y + b.half.y && feet.y + tall > b.center.y - b.half.y; };
    for (const Player& p : s.players) if (p.active && p.stance != Stance::Dead && in(p.body.pos, p.body.radius, p.body.height)) return true;
    for (const Enemy& e : s.enemies) if (e.alive() && !is_vehicle(e.type) && in(e.pos, edef(e.type).radius, edef(e.type).height)) return true;
    return false;
}
bool block_set(Sim& s, int i, u8 state) {
    if (i < 0 || i >= (int)std::min<size_t>(blocks_of(s).size(), MAX_BLOCKS) || state > BLOCK_OPEN) return false;
    if (state != BLOCK_OPEN && block_state(s, i) == BLOCK_OPEN && somebody_in(s, blocks_of(s)[(size_t)i].box)) return false;
    u32& w = s.map_state[i / 16]; w = (w & ~(3u << (i % 16 * 2))) | (u32)state << (i % 16 * 2); if (s.priv && pv(s).block_first >= 0) follow(s, i); return true;
}
void blocks_init(Sim& s) {
    for (int i = 0; i < BLOCK_WORDS; i++) s.map_state[i] = 0;
    const auto& all = blocks_of(s); if (all.empty() || !s.priv) return;
    SimPriv& v = pv(s); if (v.block_first < 0) { v.block_first = (i32)s.world.statics.size(); for (const MapBlock& b : all) s.world.statics.push_back(b.box); s.world.accel.reset(); s.world.build(); v.block_now.assign(all.size(), BLOCK_SHUT); }      // a tree of its own: the one of the map is shared by every match on it
    blocks_tick(s);
}
void blocks_to_nav(Sim& s) { const auto& all = blocks_of(s); if (all.empty() || !s.nav) return; std::vector<Obb> b; for (const MapBlock& q : all) b.push_back(q.box); s.nav->blocks(b); for (int i = 0; i < (int)all.size(); i++) if (block_state(s, i) != BLOCK_OPEN) s.nav->block(i, true); }
void blocks_tick(Sim& s) { if (!s.priv || pv(s).block_first < 0) return; for (int i = 0; i < (int)pv(s).block_now.size(); i++) follow(s, i); }
int block_near(const Sim& s, vec3 at, f32 reach) {
    int best = -1; const auto& all = blocks_of(s); for (int i = 0; i < (int)all.size(); i++) {
        if (block_state(s, i) == BLOCK_OPEN) continue;
        const Obb& b = all[(size_t)i].box; const f32 c = std::cos(b.yaw), n = std::sin(b.yaw), x = at.x - b.center.x, z = at.z - b.center.z, gx = std::max(std::fabs(x * c - z * n) - b.half.x, 0.f), gz = std::max(std::fabs(x * n + z * c) - b.half.z, 0.f), gy = std::max(std::fabs(at.y - b.center.y) - b.half.y, 0.f), d = std::sqrt(gx * gx + gy * gy + gz * gz);
        if (d < reach) { reach = d; best = i; }
    }
    return best;
}
} // namespace bf
