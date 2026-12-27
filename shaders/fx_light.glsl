// Light at one place in the air, for things without a surface (particles, rain): the store's own light from the probe volume, torches with their shadows, muzzle flashes and fires.
#ifndef BF_FX_LIGHT_GLSL
#define BF_FX_LIGHT_GLSL
#include "common.glsl"
#define dFdx(v) ((v) * 0.0)             // there are no neighbouring pixels here; material.glsl asks for them in a function that these shaders do not use
#define dFdy(v) ((v) * 0.0)
#include "material.glsl"
#include "lighting.glsl"
#include "fx_shared.h"
struct AirLight { vec3 around, main, dir; };                // light from everywhere, light from the strongest side, where that side is
float shadow_once(int k, vec3 wpos) { vec4 h = G.shadow_vp[k] * vec4(wpos, 1.0); if (h.w <= 0.0) return 1.0; return textureGrad(sampler2DArrayShadow(t2da[G.tex_shadow], smp_cmp[SMP_SHADOW]), vec4(h.xy / h.w * 0.5 + 0.5, k, h.z / h.w * 1.002), vec2(0.0), vec2(0.0)); }
AirLight light_in_air(vec3 pos) {
    vec3 toward = vec3(0.0); Probe q = probe_at(pos); float keep = store_light(pos); vec4 md = probe_main_light(q);
    vec3 e = max(vec3(q.r.x, q.g.x, q.b.x), 0.0) * keep, up = vec3(sh_irradiance(q.r, md.xyz), sh_irradiance(q.g, md.xyz), sh_irradiance(q.b, md.xyz)) * keep; toward = md.xyz * max(lum(up) - lum(e), 0.0); vec3 main = max(up - e, 0.0);
    uint cell = cluster_index(pos), moving = min(G.moving_lights, uint(MAX_LIGHTS));
    for (uint base = 0u; base < moving; base += 32u) {
        uint bits = G.clusters.v[cell].mask[base >> 5]; if (moving - base < 32u) bits &= (1u << (moving - base)) - 1u;
        while (bits != 0u) {
            int bit = findLSB(bits); bits &= bits - 1u; GpuLight L = G.lights.v[base + bit]; LightHit h; if (!light_hit(L, pos, vec3(0, 1, 0), 1.0, h)) continue;
            if (L.shadow >= 0) { float sh = shadow_once(L.shadow, pos); if (sh <= 0.0) continue; h.e *= sh; }
            main += h.e; toward += h.l * lum(h.e);
        }
    }
    float l = length(toward), k = sat(l / max(lum(main), 1e-6)); return AirLight((e + main * (1.0 - k) * 0.5) / PI, main * k / PI, l > 1e-6 ? toward / l : vec3(0, 1, 0));
}
uint pack_shared(vec3 c) { float m = max(max3(c), 1e-6); int e = clamp(int(floor(log2(m))) + 1, -15, 16); uvec3 q = uvec3(clamp(round(c * exp2(9.0 - float(e))), 0.0, 511.0)); return q.x | q.y << 9 | q.z << 18 | uint(e + 15) << 27; }
#endif
