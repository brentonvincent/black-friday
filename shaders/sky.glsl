// Night sky over the parking lot: a torn storm deck lit by the moon behind it, city glow on the horizon, lightning inside the clouds.
#ifndef BF_SKY_GLSL
#define BF_SKY_GLSL
// The clouds are a flat layer: uv = where the view ray meets it. detail = 0 is the cheap version for reflections.
float cloud_at(uint noise, vec2 uv, vec2 w, float detail) {
    float c = TEXL(noise, SMP_REPEAT_LINEAR, uv + w, 0.0).r; if (detail <= 0.0) return c * 0.62 + 0.19;
    return c * 0.60 + TEXL(noise, SMP_REPEAT_LINEAR, uv * 3.1 - w * 1.7 + c * 0.09, 0.0).r * 0.27 + TEXL(noise, SMP_REPEAT_LINEAR, uv * 2.6 + w * 2.6, 0.0).a * 0.13;
}
vec3 sky_radiance_(vec3 d, float time, uint noise, vec3 moon_dir, vec3 moon_color, vec3 ambient, float lightning, float detail) {
    float up = max(d.y, 0.0), m = max(dot(d, moon_dir), 0.0), low = smoothstep(0.0, -0.05, d.y); vec3 base = ambient * mix(vec3(1.9, 1.5, 1.28), vec3(0.62, 0.76, 1.0), smoothstep(0.0, 0.32, up));      // sodium-lit haze low down, cold blue above
    vec2 uv = d.xz / (up + 0.13) * 0.155, to_moon = moon_dir.xz / (moon_dir.y + 0.13) * 0.155 - uv, w = vec2(time * 0.0021, time * 0.0008);
    float mass = TEXL(noise, SMP_REPEAT_LINEAR, uv * 0.27 + w * 0.5 + 0.21, 0.0).r - 0.5, c = cloud_at(noise, uv, w, detail), hole = pow(m, 26.0) * 0.11, thick = smoothstep(0.36, 0.70, c + 0.045 + mass * 0.55 - hole), relief = 0.5;      // mass: heavy and light parts of the deck; it is torn open around the moon
    if (detail > 0.0) relief = sat(0.5 + (c - cloud_at(noise, uv + to_moon * inversesqrt(dot(to_moon, to_moon) + 0.01) * 0.020, w, 1.0)) * 4.0);      // edges that face the moon catch its light
    vec3 cloud = mix(base, vec3(lum(base)), 0.35) * (0.55 + 1.05 * relief) * mix(1.4, 0.58, thick * thick), col = mix(base * 0.42, cloud, smoothstep(0.0, 0.35, thick));
    float veil = thick * exp(-2.6 * thick) * 2.83;          // thin cloud in front of the moon glows, thick cloud swallows the light
    col += moon_color * (veil * (pow(m, 14.0) * 0.10 + pow(m, 90.0) * 0.42) * (0.5 + relief) + (pow(m, 40.0) * 0.035 + pow(m, 420.0) * 0.45) * exp(-2.0 * thick));
    float disc = smoothstep(0.99962, 0.99971, m); if (disc > 0.0 && detail > 0.0) { vec3 a = normalize(cross(vec3(0, 1, 0), moon_dir)), b = cross(moon_dir, a); vec2 q = vec2(dot(d, a), dot(d, b)) / 0.0276; float mare = smoothstep(0.40, 0.62, TEXL(noise, SMP_REPEAT_LINEAR, q * 0.13 + vec2(0.37, 0.81), 0.0).r); col += moon_color * disc * 5.0 * (1.0 - 0.42 * mare) * (1.0 - 0.25 * dot(q, q)) * exp(-3.4 * thick); }
    if (lightning > 0.0) { float a = hash_f(uvec2(uint(time * 0.35), 5u), 3u) * 2.0 * PI, near = 0.5 + 0.5 * dot(d.xz / (length(d.xz) + 0.05), vec2(cos(a), sin(a))); col += lightning * vec3(0.62, 0.74, 1.0) * (0.25 + 1.25 * thick) * (0.55 + 0.9 * relief) * (0.45 + 1.7 * near * near * near) * (0.5 + 0.5 * smoothstep(-0.1, 0.5, up)); }      // strongest around the bolt, which nobody sees
    vec3 haze = (ambient * vec3(1.15, 1.0, 0.95) * 1.3 + lightning * vec3(0.16, 0.19, 0.26)) * mix(1.0, 0.45, low);
    return mix(col, haze, mix(exp(-up * 24.0) * 0.85, 1.0, low));                      // distance haze hides the edge of the world; below it is only dark ground
}
#include "sky_open.glsl"
vec3 sky_picture(vec3 d, float px) { return OPEN_SKY && G.sky.kind != 0u ? open_sky(d, px) : sky_radiance_(d, G.time, G.tex_noise, G.moon_dir, G.moon_color, G.sky_color, G.lightning, 1.0); }      // what one sees. px: size of a pixel as an angle
vec3 sky_reflection(vec3 d, float rough) { if (OPEN_SKY && G.sky.kind != 0u) return open_sky_soft(d, rough); return sky_radiance_(normalize(d + vec3(0, 0.12 * rough, 0)), G.time, G.tex_noise, G.moon_dir, G.moon_color * (1.0 - 0.8 * rough), G.sky_color, G.lightning, 0.0); }
#endif
