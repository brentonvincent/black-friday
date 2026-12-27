// Debug pictures, chosen with Globals.debug (viewer: --view normal and so on).
#ifndef BF_DEBUG_GLSL
#define BF_DEBUG_GLSL
vec3 heat(float t) { return sat(vec3(1.5) - abs(4.0 * sat(t) - vec3(3.0, 2.0, 1.0))); }
vec3 debug_view(Surf s, Shaded o, GpuInst i, GpuMaterial m, vec3 wpos, vec4 uv, vec2 motion) {
    switch (G.debug) {
        case DBG_ALBEDO: return s.albedo; case DBG_NORMAL: return s.n * 0.5 + 0.5; case DBG_ROUGH: return vec3(s.rough); case DBG_METAL: return vec3(s.metal);
        case DBG_AO: return vec3(min(s.ao, TEXL(G.tex_ao, SMP_CLAMP, gl_FragCoord.xy * G.inv_res, 0.0).r)); case DBG_DIFFUSE: return o.diffuse / max(s.albedo * (1.0 - s.metal), vec3(0.01)) * 0.5 * G.exposure.e.value; case DBG_SPECULAR: return o.specular * G.exposure.e.value;
        case DBG_REFLECTION: { if ((G.flags & FF_REFLECTIONS) == 0u) return vec3(0.0); vec2 uv = gl_FragCoord.xy * G.inv_res; return TEXL(G.tex_refl, SMP_CLAMP, uv, 0.0).rgb * G.exposure.e.value; }
        case DBG_LIGHTS: return heat(o.lights / 24.0) * (0.3 + s.n.y * 0.2 + 0.2); case DBG_LOD: return heat(fract(float(i.mesh) * 0.137)) * (0.6 + 0.4 * s.n.y);
        case DBG_VELOCITY: return vec3(abs(motion) * 40.0, 0.0); case DBG_UV: { vec2 c = floor(uv.xy * 8.0); return mix(vec3(fract(uv.xy), 0.3), vec3(1.0), 0.35 * mod(c.x + c.y, 2.0)); }
        case DBG_LIGHTMAP: { vec2 c = floor(uv.zw * 4096.0); return vec3(uv.zw, 0.2) * (0.7 + 0.3 * mod(c.x + c.y, 2.0)); } case DBG_FULLBRIGHT: return s.albedo * (0.55 + 0.45 * s.n.y) + s.glow;
    }
    return vec3(0.0);
}
#endif
