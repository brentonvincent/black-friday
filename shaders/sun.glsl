// Direct light of the sun or the moon of an open sky. Two shadow pictures look along its direction: the level, and everything that moves (src/gfx/sun.cpp). Before anything else ask sun_shines().
#ifndef BF_SUN_GLSL
#define BF_SUN_GLSL
bool sun_shines() { return OPEN_SKY && G.sky.tex_sun != 0u; }
vec3 sun_place(vec3 w) { vec4 h = G.sky.sun_vp * vec4(w, 1.0); return vec3(h.xy * 0.5 + 0.5, h.z); }
float sun_open(vec2 uv, float layer, float z) { return texture(sampler2DArrayShadow(t2da[G.sky.tex_sun], smp_cmp[SMP_SHADOW]), vec4(uv, layer, z)); }
// One look, for places that nobody examines: the air, and what is seen in a mirror.
float sun_quick(vec3 w) { vec3 q = sun_place(w); q.z += 0.03 / length(G.sky.sun_away); return min(sun_open(q.xy, 0.0, q.z), sun_open(q.xy, 1.0, q.z)); }
// How much of the sun reaches a place on a surface, 0 to 1. The farther away the thing that throws the shadow, the softer its edge. own: the first-person gun, which must not stand in the shadow of its owner's own body.
float sun_seen(vec3 w, vec3 ng, vec2 px, bool own) {
    vec3 q = sun_place(w + ng * 0.012); if (any(lessThan(q.xy, vec2(0.0))) || any(greaterThan(q.xy, vec2(1.0)))) return 1.0;
    float range = length(G.sky.sun_away), wide = length(G.sky.sun_across), facing = max(dot(ng, G.sky.sun_away) / range, 0.035); vec2 tilt = -vec2(dot(ng, G.sky.sun_across), dot(ng, G.sky.sun_up)) / (facing * range), lim = vec2(0.6 / range);      // tilt: how the depth of a flat surface changes across the shadow picture, so that a wide look does not hit the surface itself
    float turn = ign(px, G.frame) * 2.0 * PI, eps = 0.012 / range, reach = 1.6 * G.sky.sun_texel; vec2 cs = vec2(cos(turn), sin(turn)), shape = vec2(1.0, 2.0); mat2 rm = mat2(cs.x, cs.y, -cs.y, cs.x);      // the picture is twice as wide as high: shape makes circles of the ellipses
    if (G.sky.sun_soft > 0.0) {
        float sum = 0.0, cnt = 0.0; for (int i = 0; i < 5; i++) { float a = float(i) * 2.399963; vec2 o = rm * vec2(cos(a), sin(a)) * (sqrt((float(i) + 0.5) / 5.0) * 0.13 / wide) * shape; float d = textureLod(sampler2DArray(t2da[G.sky.tex_sun], smp[SMP_POINT]), vec3(q.xy + o, 0.0), 0.0).r; if (!own) d = max(d, textureLod(sampler2DArray(t2da[G.sky.tex_sun], smp[SMP_POINT]), vec3(q.xy + o, 1.0), 0.0).r); if (d > q.z + clamp(dot(tilt, o), -lim.x, lim.x) + eps) { sum += d; cnt += 1.0; } }
        if (cnt < 0.5) return 1.0; reach = clamp((sum / cnt - q.z) * range * 0.0085, 0.030, 0.13) / wide;
    }
    const int N = 7; float lit = 0.0; for (int i = 0; i < N; i++) { float a = float(i) * 2.399963; vec2 o = rm * vec2(cos(a), sin(a)) * (sqrt((float(i) + 0.5) / float(N)) * reach) * shape; float z = q.z + clamp(dot(tilt, o), -lim.x, lim.x) + eps; lit += own ? sun_open(q.xy + o, 0.0, z) : min(sun_open(q.xy + o, 0.0, z), sun_open(q.xy + o, 1.0, z)); }
    return lit / float(N);
}
#endif
