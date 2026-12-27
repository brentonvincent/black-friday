// Water on things that do not soak it up: beads that sit still, and drops that gather, run down and leave a wet trail. Guns carry them along in their own coordinates, cars stand still in the world.
#ifndef BF_RAIN_BEADS_GLSL
#define BF_RAIN_BEADS_GLSL
#include "common.glsl"
vec3 hash3(ivec3 c, uint s) { uint h = hash_u(uint(c.x) + hash_u(uint(c.y) + hash_u(uint(c.z) + s * 0x9e3779b9u))); return vec3(h & 1023u, h >> 10 & 1023u, h >> 20 & 1023u) / 1023.0; }
// p: place on the thing in metres, n: its normal there, both with y up. size: width of the largest drops' cells (m), px: metres per pixel. Returns the slope of the water (same coordinates) and how much of the place it covers.
vec4 water_beads(vec3 p, vec3 n, float size, float wet, float time, float px, bool still) {
    vec3 slope = vec3(0.0); float cover = 0.0, cell = size;
    if (still) for (int k = 0; k < 2; k++, cell *= 0.5) {
        float seen = 1.0 - smoothstep(0.14, 0.40, px / cell); if (seen <= 0.0) break;
        vec3 q = p / cell + float(k) * vec3(3.7, 1.9, 7.3), c = floor(q), a = hash3(ivec3(c), uint(k)); if (a.x > 0.25 + 0.65 * wet) continue;
        vec3 b = hash3(ivec3(c), uint(k) + 9u); float r = mix(0.17, 0.42, a.y * a.y) * mix(0.75, 1.0, wet); vec3 d = q - c - r - b * (1.0 - 2.0 * r); float high = dot(d, n), wide = r * r - high * high; if (wide <= 0.0) continue;
        d -= n * high; wide = sqrt(wide); float s = length(d) / wide; if (s >= 1.0) continue; float in_ = (1.0 - smoothstep(0.88, 1.0, s)) * seen; slope += d / max(length(d), 1e-4) * (s * (0.55 + 0.75 * s) * in_); cover = max(cover, in_);
    }
    float steep = smoothstep(0.35, 0.75, sqrt(max(1.0 - n.y * n.y, 0.0))), wide = size * 1.5, seen = steep * (1.0 - smoothstep(0.05, 0.16, px / wide));
    if (seen > 0.0) {                                       // running drops: lanes side by side, in every lane one after the other
        bool along_z = abs(n.x) > abs(n.z); float u = (along_z ? p.z : p.x) / wide, lane = floor(u); vec3 a = hash3(ivec3(int(lane), along_z ? 1 : 2, 5), 21u); float len = size * mix(14.0, 26.0, a.x), v = p.y / len + a.y * 9.0, row = floor(v); vec3 b = hash3(ivec3(int(lane), int(row), along_z ? 3 : 4), 33u);
        if (b.x < 0.15 + 0.6 * wet) {
            float t = fract(time / mix(2.2, 6.5, b.y) + b.z), y = (v - row) * len, head = (1.0 - (t + 0.035 * sin(t * 37.0 + a.z * 6.0) + 0.02 * sin(t * 71.0))) * len, away = y - head;      // runs, stops, runs on
            float mid = 0.5 + 0.16 * sin(y / size * 0.9 + b.x * 40.0) + 0.07 * sin(y / size * 2.3 + a.z * 50.0), du = (u - lane - mid) * wide, r = size * 0.17, end = smoothstep(0.0, 0.06, t) * (1.0 - smoothstep(0.86, 0.96, t));
            vec2 q = vec2(du, away > 0.0 ? away * 0.62 : away) / r; float s = length(q), drop = (1.0 - smoothstep(0.85, 1.0, s)) * seen * end; vec3 side = along_z ? vec3(0, 0, 1) : vec3(1, 0, 0);
            float w = du / (r * 0.62), trail = away > 0.0 ? (1.0 - smoothstep(0.7, 1.0, abs(w))) * (1.0 - smoothstep(0.25, 1.0, away / (len * 0.7))) * seen * end : 0.0;
            vec3 fall = side * (w * 0.55 * trail * (1.0 - drop)) + (side * q.x + vec3(0, 1, 0) * q.y) * (0.9 * s * drop); slope = mix(slope, fall, max(drop, trail)); cover = max(cover * (1.0 - trail), max(drop, 0.8 * trail));
        }
    }
    slope -= n * dot(slope, n); return vec4(slope, cover);
}
#endif
