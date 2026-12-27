// Drops falling into standing water: every drop makes a small train of waves that runs outward and dies away. Returns the slope of the water.
#ifndef BF_RAIN_RINGS_GLSL
#define BF_RAIN_RINGS_GLSL
#include "common.glsl"
vec2 rain_rings(vec2 xz, float time, float rain, float px, out float blur) {      // px: metres of water per pixel. blur: how rough the waves make the mirror image where they are finer than the pixels
    vec2 slope = vec2(0.0); float cell = 0.42, unseen = 0.0;
    for (int k = 0; k < 3; k++, cell *= 0.68) {
        vec2 q = xz / cell + float(k) * vec2(3.71, 9.13), c = floor(q), f = q - c; uvec2 id = uvec2(ivec2(c) + 32768); float h = hash_f(id, uint(k)), wait = 0.75 + 0.6 * h, u = time / wait + h * 7.0, turn = floor(u), age = (u - turn) * wait; uint s = uint(k) * 16u + uint(int(turn)) * 64u;
        if (hash_f(id, s + 1u) > 0.25 + 0.75 * rain) continue;
        vec2 to = f - 0.32 - 0.36 * vec2(hash_f(id, s + 2u), hash_f(id, s + 3u)); float d = length(to) * cell, wave = 0.022 + 0.030 * age, w = d - 0.015 - 0.20 * age, seen = 1.0 - smoothstep(0.30, 0.65, px / wave);
        float out_ = 1.0 - smoothstep(0.18, 0.32, d / cell), fade = out_ / (1.0 + 9.0 * age) * (1.0 - smoothstep(0.5 * wait, wait, age)); unseen += (1.0 - seen) * 0.045;
        slope += to / max(length(to), 1e-3) * (cos(w * 6.2832 / wave) * exp(-sq((w + wave * 0.5) / (wave * 1.1))) * fade * seen * 0.34);
    }
    blur = unseen * rain; return slope;
}
#endif
