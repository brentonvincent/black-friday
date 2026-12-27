#version 460
// Color with premultiplied alpha: 0 adds light, 1 covers. The second image tells the anti-aliasing where the picture of the last frames is no help.
#include "common.glsl"
#include "fx_shared.h"
#include "haze.glsl"
PUSH(PushSprites)
layout(early_fragment_tests) in;
layout(location = 0) in vec2 v_q; layout(location = 1) flat in vec4 v_at; layout(location = 2) flat in vec3 v_size; layout(location = 3) flat in vec4 v_color; layout(location = 4) flat in vec3 v_around; layout(location = 5) flat in vec3 v_main; layout(location = 6) flat in vec4 v_dir; layout(location = 7) in vec3 v_wpos; layout(location = 8) flat in vec2 v_soft; layout(location = 9) flat in uint v_flags; layout(location = 10) flat in vec4 v_film; layout(location = 11) flat in vec2 v_big;
layout(location = 0) out vec4 o_color; layout(location = 1) out vec4 o_fresh;
// Flames that fill the screen: four taps at the right places instead of one lay a smooth curve through the pixels of the film (cubic B-spline), so that nobody sees squares.
vec4 soft_tap(uint tex, vec2 uv, vec2 size) {
    vec2 x = uv * size - 0.5, f = fract(x), g = 1.0 - f; x -= f; vec2 w0 = g * g * g / 6.0, w1 = 2.0 / 3.0 - 0.5 * f * f * (2.0 - f), w3 = f * f * f / 6.0, w2 = 1.0 - w0 - w1 - w3, a = w0 + w1, b = w2 + w3, p0 = (x - 0.5 + w1 / a) / size, p1 = (x + 1.5 + w3 / b) / size;
    return (TEXL(tex, SMP_CLAMP, p0, 0.0) * a.x + TEXL(tex, SMP_CLAMP, vec2(p1.x, p0.y), 0.0) * b.x) * a.y + (TEXL(tex, SMP_CLAMP, vec2(p0.x, p1.y), 0.0) * a.x + TEXL(tex, SMP_CLAMP, p1, 0.0) * b.x) * b.y;
}
void main() {
    vec2 size = vec2(textureSize(t2d[p.tex], 0)), dx = dFdx(v_q) * v_size.xy, dy = dFdy(v_q) * v_size.xy; float raw = 0.5 * log2(max(dot(dx * size, dx * size), dot(dy * size, dy * size))), lod = max(raw, 0.0) + G.mip_bias * 0.5; bool big = v_big.x > 0.0, large = raw < -0.8 && !big && (v_flags & FX_LIT) != 0u;
    vec2 edge = min(0.5 * exp2(ceil(max(lod, 0.0))) / size, v_size.xy * 0.45), q = clamp(v_q * v_size.xy, edge, v_size.xy - edge); vec2 qa = v_at.xy + q, qb = v_at.zw + q;      // never reads into the picture next to it
    if ((v_flags & FX_LIT) != 0u && raw < 0.0 && TEXL(p.tex, SMP_CLAMP, qa, 2.0).a + (v_size.z > 0.0 ? TEXL(p.tex, SMP_CLAMP, qb, 2.0).a : 0.0) < 0.003) discard;      // three quarters of a cloud's square are empty: one look from afar saves the careful one
    if (large) { vec4 n = TEXL(G.tex_noise, SMP_REPEAT_LINEAR, v_q * 0.37, 0.0); q += (n.rg - 0.5 + (n.a - 0.5) * vec2(0.7, -0.6)) * (sat(-0.8 - raw) * 7.0) / size; q = clamp(q, edge, v_size.xy - edge); qa = v_at.xy + q; qb = v_at.zw + q; }      // drawn much larger than it is: between two of its pixels nothing is known, and a cloud is never smooth, so its edges get frayed
    vec4 t = TEXL(p.tex, SMP_CLAMP, qa, lod); if (v_size.z > 0.0) t = mix(t, TEXL(p.tex, SMP_CLAMP, qb, lod), v_size.z);
    float glow = -1.0;                                      // the fireball: glow and outline from the large film
    if (big) {
        vec2 film = vec2(textureSize(t2d[p.film_glow], 0)), qf = clamp(v_q, 0.006, 0.994) * v_big.y, d = vec2(length(dFdx(v_q) * v_big.y * film), length(dFdy(v_q) * v_big.y * film)); float wide = log2(max(max(d.x, d.y), 1e-4)), l = max(wide, 0.0) + G.mip_bias * 0.5, k = v_size.z; vec2 fa = v_film.xy + qf, fb = v_film.zw + qf;
        glow = wide < -1.0 ? mix(soft_tap(p.film_glow, fa, film).r, soft_tap(p.film_glow, fb, film).r, k) : mix(TEXL(p.film_glow, SMP_CLAMP, fa, l).r, TEXL(p.film_glow, SMP_CLAMP, fb, l).r, k);
        float cover = mix(t.a, mix(TEXL(p.film_cover, SMP_CLAMP, fa, l).r, TEXL(p.film_cover, SMP_CLAMP, fb, l).r, k), v_big.x); t = vec4(mix(vec3(0.95), t.rgb / max(t.a, 0.02), smoothstep(0.03, 0.16, t.a)) * cover, cover);
    }
    if ((v_flags & FX_GLOW) == 0u && max(max3(t.rgb), t.a) < 0.004) discard;                       // the empty rest of the square: not worth lighting
    vec4 c = t * v_color.rgba; c.rgb = t.rgb * v_color.rgb; float z = 1.0 / gl_FragCoord.w, k = 1.0;
    if ((v_flags & FX_GLOW) != 0u) { float r = length(v_q - 0.5) * 2.0 * GLOW_WIDE; c = vec4(v_color.rgb * (exp(-3.4 * r * r) + 0.075 * exp(-1.3 * r) * sq(sat(1.0 - r / GLOW_WIDE))), 0.0); }
    if ((v_flags & FX_SOFT) != 0u) { float behind = LINEAR_Z(FETCH(G.tex_depth, gl_FragCoord.xy).r) - z + v_soft.y; k = smoothstep(0.0, 1.0, behind / v_soft.x); if ((v_flags & FX_VIEWMODEL) == 0u) k *= smoothstep(0.15, 0.5, z); if (k <= 0.0) discard; }
    if ((v_flags & FX_LIT) != 0u) {
        vec4 m = p.tex_m != 0u ? TEXL(p.tex_m, SMP_CLAMP, qa, lod) : vec4(0.5, 0.5, 0.0, 0.5); if (v_size.z > 0.0 && p.tex_m != 0u) m = mix(m, TEXL(p.tex_m, SMP_CLAMP, qb, lod), v_size.z);
        if (glow >= 0.0) m.b = glow;
        vec2 n2 = m.rg * 2.0 - 1.0; vec3 n = vec3(n2, sqrt(max(1.0 - dot(n2, n2), 0.05))); float nl = dot(n, v_dir.xyz);
        c.rgb *= v_around + v_main * (sat((nl + 0.4) / 1.4) + 0.9 * m.a * sat(0.35 - 0.65 * nl)); c.rgb += v_dir.w * vec3(m.b, 0.50 * pow(m.b, 2.0), 0.15 * pow(m.b, 3.6)) * (t.a * v_color.a);
    }
    c *= k; if ((v_flags & FX_VIEWMODEL) == 0u) c.rgb = haze_over(c.rgb, c.a, v_wpos);
    o_color = vec4(min(c.rgb, vec3(3000.0)), c.a); float bright = max3(c.rgb) * G.exposure.e.value; o_fresh = vec4(sat(max(c.a * ((v_flags & FX_SOFT) != 0u ? 0.5 : 0.9), bright * 1.5)));
}
