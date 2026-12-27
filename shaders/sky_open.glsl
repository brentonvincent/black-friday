// An open sky over an endless sea, calculated from an hour of the map's card (struct Sky in src/gfx/gfx.h). Everything here is the light that comes from one direction; nothing looks at the level.
// The clouds are our own picture (art/sky/clouds.cpp): it says how thick they are and how much sun they catch, the colors come from the hour. So one picture serves morning, dusk and night.
#ifndef BF_SKY_OPEN_GLSL
#define BF_SKY_OPEN_GLSL
// Eyes that have got used to a dark hall would bleach the evening sky to white. What is outside gets darker as they open, so it stays the evening it is.
float sky_eye() { float e = G.exposure.e.value; return e > 1.85 ? pow(1.85 / e, 1.1) : 1.0; }
float sun_side(vec3 d) { vec2 b = G.sky.sun_at.xz; return dot(d.xz, b) * inversesqrt(max(dot(d.xz, d.xz) * dot(b, b), 1e-9)); }      // 1 = toward the sun, -1 = away from it
// Clear air. Low down it glows in the color of the horizon, most of all on the side of the sun; on the other side it is dim and violet. Below the horizon: the haze that the sea fades into.
vec3 open_air(vec3 d) {
    float up = max(d.y, 0.0), m = max(dot(d, G.sky.sun_at), 0.0), side = smoothstep(-1.0, 1.0, mix(sun_side(d), 0.4, min(G.sky.stars, 0.85))); vec3 h = G.sky.horizon, z = G.sky.zenith;
    vec3 low = mix(h * vec3(0.24, 0.29, 0.44) + z * 0.6, h, side * side), c = mix(low, z, 1.0 - exp(-up * 3.6) * (1.0 - 0.25 * up)); float band = exp(-up * 15.0);
    c += h * (band * side * side * 0.35 + pow(m, 7.0) * exp(-up * 5.0) * 0.30);                                                      // the bright band right above the sea
    return c + G.sky.sun * (pow(m, 60.0) * 0.030 + pow(m, 900.0) * 0.16);                                                         // the air around the sun
}
// Stars: at most one in every cell of a grid on a cube around the eye. They are never smaller than a pixel, so they do not flicker when the head turns.
vec3 open_stars(vec3 d, float px) {
    vec3 a = abs(d); vec2 q; uint face; if (a.x > max(a.y, a.z)) { q = d.yz / a.x; face = d.x > 0.0 ? 0u : 1u; } else if (a.y > a.z) { q = d.xz / a.y; face = d.y > 0.0 ? 2u : 3u; } else { q = d.xy / a.z; face = d.z > 0.0 ? 4u : 5u; }
    const float N = 64.0; vec2 g = (q + 1.0) * N; uvec2 c = uvec2(g); float r = hash_f(c, face * 7u + 11u), much = pow(r, 9.0); if (r < 0.45) return vec3(0.0);
    vec2 at = 0.25 + 0.5 * vec2(hash_f(c, face * 7u + 12u), hash_f(c, face * 7u + 13u)); float wide = max(px * 0.85, 0.0007), away = length(fract(g) - at) / N * inversesqrt(1.0 + dot(q, q)), warm = hash_f(c, face * 7u + 14u);
    return mix(vec3(0.72, 0.84, 1.0), vec3(1.0, 0.86, 0.68), warm * warm) * (exp(-sq(away / wide) * 1.4) * (0.05 + 1.2 * much) * min(1.0, sq(0.0011 / wide) + 0.25));
}
// What the clouds hide (a) and send to the eye (rgb).
vec4 open_clouds(vec3 d, vec3 air) {
    if (d.y <= 0.004 || G.sky.clouds <= 0.0) return vec4(0.0); vec2 s = G.sky.sun_to.xz, e = normalize(d.xz + 1e-6); float turn = atan(s.x * e.y - s.y * e.x, dot(s, e)) / (2.0 * PI) + 0.010 * sin(G.time * (2.0 * PI / 3600.0)), v = 1.0 - asin(min(d.y, 1.0)) / (0.5 * PI);
    vec4 t = TEXL(G.sky.tex_clouds, SMP_REPEAT_LINEAR, vec2(turn, clamp(v, 0.0006, 0.9994)), 0.0); float side = sun_side(d) * 0.5 + 0.5, few = 1.0 - G.sky.clouds, keep = smoothstep(few - 0.20, few + 0.12, t.a * 0.9 + 0.1), low = smoothstep(0.004, 0.045, d.y), ice = t.b * smoothstep(0.0, 0.7, G.sky.clouds) * low * 0.75, thick = t.r * keep * low;
    vec3 h = G.sky.horizon, shine = G.sky.sun * 0.30 + h * (0.55 * (0.25 + 0.75 * side)), shade = mix(G.sky.zenith * 0.9, h, 0.16 + 0.20 * side); float lit = t.g * t.g * 3.2;      // after sunset the glow of the horizon still reaches them from below
    vec3 c = shine * (lit * keep * low * 0.85) + shade * (thick * 0.80); c = mix(c, air * thick, exp(-d.y * 11.0) * 0.72);      // far ones fade into the air
    vec3 threads = G.sky.sun * 0.11 + h * (0.20 + 0.55 * side) + G.sky.zenith * 0.6; return vec4(c + threads * ice * (1.0 - thick), 1.0 - (1.0 - thick) * (1.0 - ice * 0.7));
}
vec3 open_disc(vec3 d) {                                    // sun, or the moon while the stars are out. Drawn larger than in truth, as one remembers it
    if (max3(G.sky.sun) <= 0.0) return vec3(0.0); float m = dot(d, G.sky.sun_at), night = smoothstep(0.3, 0.6, G.sky.stars), size = mix(0.0148, 0.0215, night); if (m < cos(size * 1.1)) return vec3(0.0);
    vec3 a = normalize(cross(vec3(0, 1, 0), G.sky.sun_at)), b = cross(G.sky.sun_at, a); vec2 q = vec2(dot(d, a), dot(d, b)) / size; float r = length(q), edge = 1.0 - smoothstep(0.965, 1.0, r);
    float mare = smoothstep(0.40, 0.62, TEXL(G.tex_noise, SMP_REPEAT_LINEAR, q * 0.13 + vec2(0.37, 0.81), 0.0).r); return G.sky.sun * edge * mix(11.0 * (1.0 - 0.35 * r * r), 15.0 * (1.0 - 0.45 * mare) * (1.0 - 0.22 * r * r), night);
}
// ---- the sea, 600 m below. t = how far it is along the view ray (meters), px = how large a pixel is there across the ray
float sea_hit(vec3 from, vec3 d) { return d.y < -1e-5 ? (from.y - G.sky.sea_y) / -d.y : 1e9; }
float far_haze(float t, float dy) { float thin = 1.0 / (1.0 + 2.2 * abs(dy)); return 1.0 - exp(-t * mix(0.00004, 0.00030, G.sky.haze) * thin - sq(t * (1.0 / 42000.0))); }      // how much of a far thing has faded into the haze. At the horizon all of it: the sea has no edge
vec3 open_sea(vec3 d, float t, float px) {
    vec2 w = G.cam.xz + d.xz * t; float grazing = max(-d.y, 1e-4); vec2 along = d.xz * (t * px / grazing) / max(length(d.xz), 1e-4), across = vec2(-d.z, d.x) * (t * px) / max(length(d.xz), 1e-4); vec2 drift = vec2(G.time * 2.1, G.time * 0.8);
    #define SEA(tile, move) textureGrad(sampler2D(t2d[nonuniformEXT(G.sky.tex_sea)], smp[SMP_REPEAT]), (w + drift * (move)) / (tile), along / (tile), across / (tile))
    vec4 big = SEA(2900.0, 1.0), mid = SEA(430.0, -1.3), fine = SEA(97.0, 1.9); vec2 slope = ((big.xy - 0.5) * 0.030 + (mid.xy - 0.5) * 0.115 + (fine.xy - 0.5) * 0.20) * 1.6; float gust = SEA(11000.0, 0.7).b * 0.6 + big.b * 0.4;
    float blur = smoothstep(200.0, 9000.0, t), rough = mix(0.0035, 0.018, blur) * mix(0.6, 1.3, gust); vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y)); float c = max(dot(n, -d), 0.0), cm = max(c, mix(0.03, 0.12, blur)), f = 0.02 + 0.98 * pow(1.0 - cm, 5.0) * mix(1.0, 0.62, blur);
    vec3 r = reflect(d, n); r.y = abs(r.y) + mix(0.02, 0.16, blur); r = normalize(r); vec3 sky = open_air(r), deep = vec3(0.012, 0.040, 0.046) * (G.sky.zenith * 2.6 + G.sky.horizon * 0.5 + G.sky.sun * (0.32 * max(G.sky.sun_at.y, 0.0) + 0.006)) * PI * mix(1.25, 0.8, gust);
    vec3 col = mix(deep, sky, f * mix(1.0, 0.86, gust * blur));
    if (max3(G.sky.sun) > 0.0) { vec3 hv = normalize(G.sky.sun_at - d); vec2 s = hv.xz / max(hv.y, 1e-3) + slope * vec2(1.0, 1.0); float var = rough + 0.004, p = exp(-dot(s, s) / (2.0 * var)) / (2.0 * PI * var), fh = 0.02 + 0.98 * pow(1.0 - sat(dot(hv, -d)), 5.0); col += G.sky.sun * min(p * fh / (4.0 * max(grazing, 0.05) * sq(sq(hv.y))), 5.0) * smoothstep(-0.01, 0.02, G.sky.sun_at.y); }      // the path of light toward the sun
    return col;
}
// Shreds of cloud 330 m below the deck, between the eye and the sea or the island. Then the haze of the distance.
vec3 open_far(vec3 c, vec3 d, float t, float px) {
    float s = (G.cam.y - (G.sky.sea_y + 270.0)) / max(-d.y, 1e-5); vec3 air = open_air(vec3(d.x, 0.0, d.z));
    if (d.y < -0.004 && s < t && G.sky.clouds > 0.0) {
        vec2 w = G.cam.xz + d.xz * s; float l = max(length(d.xz), 1e-4); vec2 along = d.xz * (s * px / -d.y) / l, across = vec2(-d.z, d.x) * (s * px) / l, move = vec2(G.time * 5.0, G.time * 1.6);
        w += move; float k = textureGrad(sampler2D(t2d[nonuniformEXT(G.sky.tex_sea)], smp[SMP_REPEAT]), w / 6100.0, along / 6100.0, across / 6100.0).a * 0.75 + textureGrad(sampler2D(t2d[nonuniformEXT(G.sky.tex_sea)], smp[SMP_REPEAT]), w.yx / 2300.0 + 0.37, along.yx / 2300.0, across.yx / 2300.0).a * 0.35;
        float a = sat(k * 1.1) * (0.35 + 0.75 * G.sky.clouds) * smoothstep(0.004, 0.05, -d.y); vec3 lit = G.sky.zenith * 0.95 + G.sky.horizon * (0.30 + 0.30 * sun_side(d)) + G.sky.sun * 0.05; c = mix(c, lit, a * 0.85);
    }
    return mix(c, air, far_haze(t, d.y));
}
// Land far below or at the horizon (IF_FAR): the light of the sky and the sun falls on it, the sea cuts it off, the distance takes its colors. w: place in the world, px: size of a pixel as an angle.
vec3 far_land(vec3 albedo, vec3 n, vec3 ng, vec3 w, float px) {
    vec3 d = w - G.cam; float t = length(d), high = w.y - G.sky.sea_y; d /= t; vec3 to = normalize(vec3(G.sky.sun_at.x, max(G.sky.sun_at.y, 0.10), G.sky.sun_at.z)); n = normalize(mix(ng, n, 0.55 - 0.40 * smoothstep(0.12, 0.35, lum(albedo))));      // crowns of trees throw small shadows, sand does not
    float toward = dot(n, normalize(vec3(to.x, 0.0, to.z))) * 0.5 + 0.5, soft = max(1.2, t * px * 2.5), shore = smoothstep(0.0, soft, high);
    vec3 e = G.sky.zenith * (0.50 + 0.45 * n.y) + G.sky.horizon * (0.06 + 0.34 * toward * (1.0 - 0.55 * n.y)) + G.sky.sun * (0.55 * max(dot(n, to), 0.0) / PI * smoothstep(-0.02, 0.02, G.sky.sun_at.y)), c = albedo * e;      // the low sun has lost half of its light by the time it gets down there
    if (shore < 1.0) {                                      // the model goes on under water for a while: shallow water is green, and the waves break on the sand
        vec3 sea = open_sea(d, min(sea_hit(G.cam, d), t * 1.05), px), bottom = vec3(0.045, 0.160, 0.150) * (G.sky.zenith * 0.9 + G.sky.horizon * 0.22 + G.sky.sun * 0.02); sea += bottom * sq(smoothstep(-22.0, -1.0, high)); c = mix(sea, c, shore);
        c = mix(c, G.sky.zenith * 0.8 + G.sky.horizon * 0.35, 0.45 * smoothstep(-0.6 * soft, 0.1 * soft, high) * (1.0 - shore));
    }
    c = open_far(c, d, t, px); return mix(c, open_air(vec3(d.x, 0.0, d.z)), 0.16 * (1.0 - exp(-t / 500.0)) * (0.4 + G.sky.haze) * smoothstep(-20.0, 0.0, high)) * sky_eye();      // so much air between us and the trees that one feels how far down it is
}
// Everything around the level. px: size of a pixel as an angle.
vec3 open_sky(vec3 d, float px) {
    if (d.y < 0.0) { float t = sea_hit(G.cam, d); vec3 air = open_air(vec3(d.x, 0.0, d.z)); return (t > 260000.0 ? air : open_far(open_sea(d, t, px), d, t, px)) * sky_eye(); }
    vec3 c = open_air(d); vec4 k = open_clouds(d, c); vec3 behind = open_disc(d); if (G.sky.stars > 0.0) behind += open_stars(d, px) * (G.sky.stars * smoothstep(0.02, 0.22, d.y) * 0.30);
    return (c * (1.0 - k.a) + k.rgb + behind * sq(1.0 - k.a)) * sky_eye();
}
// The cheap version, for mirrors and for the dull shine on things outside: no stars, no disc; rough = 1: only the large areas of light.
vec3 open_sky_soft(vec3 d, float rough) {
    vec3 c = open_air(normalize(vec3(d.x, max(d.y, 0.0) + 0.10 * rough, d.z))); if (d.y >= 0.0) { if (rough < 0.35) { vec4 k = open_clouds(d, c); c = c * (1.0 - k.a) + k.rgb; } return c * sky_eye(); }
    vec3 deep = vec3(0.012, 0.040, 0.046) * (G.sky.zenith * 2.6 + G.sky.horizon * 0.5) * PI; float f = 0.02 + 0.6 * pow(1.0 - min(-d.y, 1.0), 5.0); return mix(mix(deep, c, f), open_air(vec3(d.x, 0.0, d.z)), far_haze(600.0 / max(-d.y, 1e-3), d.y)) * sky_eye();
}
#endif
