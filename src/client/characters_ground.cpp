// Stairs are steps for feet and paws and a ramp for the body. The rules lift everybody from one step to the next; what one sees goes up evenly, along the line through the middles of the steps.
//   Where stairs begin and how steep they are is read from the floor itself, so nothing here knows the map: any stairs with steps about TREAD deep will do. The feet of people: characters_rig.cpp ("legs in the world").
#include "client/characters_internal.h"
namespace bf::people {
namespace { f32 floor_below(const CollisionWorld& w, vec3 at, f32 x, f32 z, bool& hit) { const RayHit h = w.ray({at.x + x, at.y + .85f, at.z + z}, {0, -1, 0}, 1.8f, COL_BLOCKS_MOVE); hit = h.hit && std::fabs(h.pos.y - at.y) < .84f; return h.pos.y; } }
bool stairs_at(const CollisionWorld& w, vec3 at, vec3& hill, f32& mid) {
    constexpr f32 A = TREAD * 1.5f; bool ok = false, l = false, r = false; mid = floor_below(w, at, 0, 0, ok); hill = {}; if (!ok) return false;      // three steps from end to end: always the same number of edges in between, wherever he is
    for (int i = 0; i < 2; i++) { const f32 x = i ? 0 : A, z = i ? A : 0, a = floor_below(w, at, -x, -z, l), b = floor_below(w, at, x, z, r); if (l && r && std::fabs((a + b) * .5f - mid) < .20f) (i ? hill.z : hill.x) = (b - a) / (2 * A); }
    const f32 g = length(hill); return g > .30f && g < 1.3f;
}
void Ground::feel(const CollisionWorld* w, vec3 pos, vec3 vel, bool ahead, bool fresh, bool lifted, f32 dt) {
    const f32 climbed = pos.y - last_y; last_y = pos.y; bool on = false; vec3 up; f32 mean = pos.y;
    if (w && !lifted && (fresh || ahead || incline > .001f || std::fabs(pos.y - level) > .012f)) {      // on a level floor nobody looks twice
        f32 mid; on = stairs_at(*w, pos, up, mid); if (on) { const vec3 d = up * (TREAD / 6 / length(up)); mean = 0; for (int i = 0; i < 6; i++) { bool hit; const f32 n = (f32)i - 2.5f, y = floor_below(*w, pos, d.x * n, d.z * n, hit); mean += (hit ? y : mid) / 6; } } else if (std::fabs(mid - pos.y) < .03f) level = pos.y;
        blind = on ? 0.f : blind + dt; if (!on && !fresh && incline > .3f && blind < .10f && std::fabs(mid - pos.y) > .03f) { on = true; up = hill; mean = pos.y + off; }      // a ray that falls through between two steps is not the end of the stairs
    }
    if (fresh) { incline = on ? 1.f : 0.f; hill = up; off = mean - pos.y; return; }
    if (on) { hill = incline < .02f ? up : damp(hill, up, 12.f, dt); off += (hill.x * vel.x + hill.z * vel.z) * dt - climbed; }
    off = clampf(damp(off, mean - pos.y, on ? 15.f : 11.f, dt), -.55f, .40f); incline = lifted ? 0.f : damp(incline, on ? 1.f : 0.f, 11.f, dt); if (!on && incline < .01f) incline = 0; if (!on && std::fabs(off) < .002f) off = 0;
}
} // namespace bf::people
