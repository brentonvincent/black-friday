// Turns a material + instance + interpolated vertex into a shaded surface. Used by the prepass (cheap = true: only normal and roughness) and by the color passes.
#ifndef BF_MATERIAL_GLSL
#define BF_MATERIAL_GLSL
#include "brdf.glsl"
#include "rain_rings.glsl"
// Widens the highlight where the normal changes quickly between pixels, so bumpy wet floors shimmer less (Tokuyoshi & Kaplanyan 2019).
float filter_alpha(float a, vec3 n) { vec3 dx = dFdx(n), dy = dFdy(n); float k = min(0.25 * 2.0 * (dot(dx, dx) + dot(dy, dy)), 0.18); return sqrt(sat(a * a + k)); }
struct Surf { vec3 albedo; float alpha; vec3 n, ng; float rough, metal, ao; vec3 glow; float coat, coat_rough, sheen, water; };   // water 0..1 = standing water on top
struct VtxIn { vec3 wpos, n; vec4 t; vec2 uv; vec4 col; float front, px; };          // px: how many metres of this surface one pixel covers (in a ray hit: the width of the ray)
float fbm_noise(uint tex, vec2 uv) { return TEXL(tex, SMP_REPEAT_LINEAR, uv, 0.0).r; }

Surf eval_surface(GpuMaterial m, uint inst_flags, vec4 inst_tint, float inst_emissive, float inst_wet, VtxIn v, uint tex_noise, float wetness, float time, float rain, float mip_bias, bool cheap) {
    Surf s; vec2 uv = v.uv * m.uv_scale;
    s.ng = normalize(v.n) * v.front; vec3 t = v.t.xyz - s.ng * dot(s.ng, v.t.xyz); float tl = length(t); vec3 b;
    if (tl > 1e-4) { t /= tl; b = cross(s.ng, t) * v.t.w * v.front; } else { t = normalize(abs(s.ng.y) < 0.9 ? cross(vec3(0, 1, 0), s.ng) : vec3(1, 0, 0)); b = cross(s.ng, t); }

    vec4 alb = vec4(1.0); if (!cheap && m.albedo != 0u) alb = TEXB(m.albedo, SMP_REPEAT, uv, mip_bias);
    vec3 orm = m.orm != 0u ? TEXB(m.orm, SMP_REPEAT, uv, mip_bias).rgb : vec3(1.0);
    s.ao = orm.r * v.col.r; s.rough = clamp(orm.g * m.rough, 0.03, 1.0); s.metal = sat(orm.b * m.metal);
    vec3 nt = vec3(0, 0, 1); if (m.normal != 0u) { vec2 n2 = (TEXB(m.normal, SMP_REPEAT, uv, mip_bias).rg * 2.0 - 1.0) * m.normal_scale; nt = vec3(n2, sqrt(max(1.0 - dot(n2, n2), 0.04))); }
    if (m.detail != 0u) { vec2 d2 = TEXB(m.detail, SMP_REPEAT, uv * m.detail_scale, mip_bias).rg * 2.0 - 1.0; nt = vec3(nt.xy + d2 * m.normal_scale, nt.z); }

    s.alpha = 1.0; s.coat = m.clearcoat; s.coat_rough = 0.08; s.sheen = m.sheen; s.water = 0.0; s.glow = vec3(0.0); s.albedo = m.tint * alb.rgb;
    float dirt = v.col.g, cavity = 1.0, puddle = 0.0;
    if (m.macro != 0u) {                                    // building-scale stains, control joints and puddles, laid over the tiling image in world space
        vec2 mu = (abs(s.ng.y) > 0.5 ? v.wpos.xz : vec2(v.wpos.x + v.wpos.z, v.wpos.y)) * m.macro_scale; vec4 k = TEXB(m.macro, SMP_REPEAT, mu, mip_bias);
        s.albedo *= k.r * 2.0; s.rough = clamp(s.rough + k.g - 0.5, 0.03, 1.0); cavity = k.a; s.ao *= k.a;
        puddle = smoothstep(0.0, 0.2, k.b - (1.0 - wetness)) * m.wet;
    } else if (m.wet > 0.0 && m.clearcoat < 0.3 && s.ng.y > 0.7) {      // no painted mask: gentle procedural puddles so wet floors still break up (water does not stand on car paint)
        float n = fbm_noise(tex_noise, v.wpos.xz * 0.043) * 0.65 + fbm_noise(tex_noise, v.wpos.zx * 0.171 + 0.37) * 0.35; puddle = smoothstep(0.0, 0.16, n - (1.04 - wetness * 0.75)) * m.wet;
    }
    puddle *= smoothstep(0.75, 0.97, s.ng.y);

    if (!cheap) {
        if ((m.flags & MF_TINT_OFF) == 0u) { float k = (m.flags & MF_TINT_VERTEX) != 0u ? v.col.b : (m.flags & MF_TINT_ALPHA) != 0u ? alb.a : 1.0; s.albedo *= mix(vec3(1.0), inst_tint.rgb, k); }
        s.albedo = mix(s.albedo, s.albedo * 0.45 + vec3(0.021, 0.018, 0.014), dirt * 0.75) * mix(0.55, 1.0, cavity);
        if ((m.flags & (MF_MASK | MF_SEE_THROUGH)) != 0u) s.alpha = alb.a;
        if (inst_emissive > 0.0) s.glow = m.glow * inst_emissive * (m.emissive != 0u ? TEXB(m.emissive, SMP_REPEAT, uv, mip_bias).rgb : vec3(1.0));
    }
    s.rough = clamp(s.rough + dirt * 0.22 * (1.0 - s.metal * 0.5), 0.03, 1.0); s.metal *= 1.0 - 0.5 * dirt;      // dust and grease are no metal: they stay visible where bare metal only mirrors the dark

    // Water: a thin film darkens porous things and smooths them; a puddle is a flat mirror on top.
    float film = max(sat(inst_wet), (v.col.b * step(float(m.flags & (MF_TINT_VERTEX)), 0.0) * m.wet + m.wet * 0.45 * smoothstep(0.2, 0.8, s.ng.y)) * wetness);
    if (film + puddle > 0.0) {
        float porous = sat((s.rough - 0.35) * 1.6) * (1.0 - s.metal); s.albedo *= mix(1.0, 0.52, max(film * 0.9, puddle) * porous);
        s.rough = mix(s.rough, max(0.1, s.rough * 0.42), film * 0.75); nt = normalize(vec3(nt.xy * (1.0 - 0.35 * film) * (1.0 - puddle * 0.96), nt.z));
        s.rough = mix(s.rough, 0.035, puddle); s.water = puddle; s.coat = mix(s.coat, 0.0, puddle);
        if (puddle > 0.02 && rain > 0.0) { float blur; nt.xy += rain_rings(v.wpos.xz, time, rain, v.px, blur) * puddle; s.rough = max(s.rough, blur * puddle); }
    }
    s.n = normalize(t * nt.x + b * nt.y + s.ng * nt.z);
    if ((m.flags & MF_ERROR) != 0u) { vec3 q = floor(v.wpos * 4.0 + 0.01); float c = mod(q.x + q.y + q.z, 2.0); s.albedo = mix(vec3(0.02), vec3(1.0, 0.0, 1.0), c); s.glow = s.albedo * 0.25; s.rough = 0.8; s.metal = 0.0; }
    return s;
}
#endif
