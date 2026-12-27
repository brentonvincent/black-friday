// Black spots of a blackout: how much of the store's own light (lightmaps, probes, lamps of the map) is left at a place. 1 = all of it, 0 = pitch black.
// Whoever reads baked light or map lamps multiplies with this, except outside the building. Torches, muzzle flashes, fires and guns are never touched: they are what makes these places playable.
#ifndef BF_BLACK_GLSL
#define BF_BLACK_GLSL
float store_light(vec3 w) {                                 // b.z is 1 / radius^2. The same curve as sim_blackness() in game/power.cpp
    float k = 1.0; for (uint n = 0u; n < G.black_count; n++) { if (THIN_LIGHT && (w.y < G.black_tall[n].x || w.y > G.black_tall[n].y)) continue; vec4 b = G.black_spot[n]; vec2 d = w.xz - b.xy; float x = sat((dot(d, d) * b.z - 0.25) * (1.0 / 0.75)); k *= 1.0 - b.w * (1.0 - x * x * (3.0 - 2.0 * x)); } return k;
}
#endif
