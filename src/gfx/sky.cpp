// The sky of maps that are not the store, as numbers: from one hour to the next, and what it gives to the level. The picture itself is made in shaders/sky.glsl.
#include "gfx/internal.h"
namespace bf {
Sky sky_blend(const Sky& a, const Sky& b, f32 k) {
    k = sat(k); if (k <= 0 || a.kind != b.kind) return k < .5f ? a : b;
    const auto lit = [](const Sky& q) { return std::max({q.sun.x, q.sun.y, q.sun.z}) > 0; };
    Sky s = b; const f32 turn = std::remainder(b.sun_side - a.sun_side, 360.f); s.sun_high = lerpf(a.sun_high, b.sun_high, k); s.sun_side = a.sun_side + turn * k; if (std::fabs(turn) > 5.f && lit(a) != lit(b)) { const Sky& one = lit(a) ? a : b; s.sun_high = one.sun_high; s.sun_side = one.sun_side; }      // the moon does not race across the sky: it comes out where it stands, and fades there again
    s.zenith = lerp(a.zenith, b.zenith, k); s.horizon = lerp(a.horizon, b.horizon, k); s.sun = lerp(a.sun, b.sun, k);
    s.stars = lerpf(a.stars, b.stars, k); s.haze = lerpf(a.haze, b.haze, k); s.clouds = lerpf(a.clouds, b.clouds, k); return s;
}
// The baker lights the level with a sky whose average brightness is SKY_RADIANCE, and with a sun that gives 1 to a wall that faces it.
void sky_light(const Sky& s, std::array<vec3, LIGHT_GROUPS>& group_light) {
    if (!s.kind) return;
    group_light[LIGHT_SKY] = (s.zenith * .8f + s.horizon * .2f) * (1.f / SKY_RADIANCE);      // the glow of the horizon is a narrow band: see open_air() in shaders/sky_open.glsl
    // This group also holds the glow of the sky around the sun, a twelfth of the light of the sun itself. When the sun is down, only the glow is left.
    const f32 up = std::max({s.sun.x, s.sun.y, s.sun.z}), left = 1.f - sat(up); const vec3 glow{std::max(s.horizon.x - s.zenith.x, 0.f), std::max(s.horizon.y - s.zenith.y, 0.f), std::max(s.horizon.z - s.zenith.z, 0.f)};
    group_light[LIGHT_SUN] = s.sun + glow * (.8f * left);
}
} // namespace bf
