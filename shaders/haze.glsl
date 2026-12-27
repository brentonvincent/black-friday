// Haze between the eye and a thing. Whoever writes color into the scene picture goes through here. The light in the air comes from vol_air.comp (everything soft) and vol_beams.comp (cones and moonlight).
#ifndef BF_HAZE_GLSL
#define BF_HAZE_GLSL
#ifndef AIR_NEAR
#include "fx_shared.h"
#endif
const float AIR_GLOW = 0.46;                                // share of the light taken by the haze that it gives back on the way to the eye: far things get softer, but black stays black and the store does not turn milky
float hazy(vec3 wpos) {                                      // an open sky begins where the level ends, and it has its own haze (open_far() in sky_open.glsl): 1 inside, 0 outside
    if (!OPEN_SKY) return 1.0; vec3 e = min(wpos - G.probe_lo, G.probe_lo + (G.probe_n - 1.0) / G.probe_scale - wpos); return sat(min(e.x, min(e.y, e.z)) * 0.2);
}
float haze_at(vec3 wpos) { return G.fog_density * hazy(wpos) * (0.35 + 0.65 * exp(-max(wpos.y - G.haze_y, 0.0) / G.fog_height)); }      // part of the light that is lost per meter: denser near the floor
float haze_clear(vec3 wpos) {                               // how much light gets through from there to the eye
    if (G.fog_density <= 0.0) return 1.0;
    vec3 d = wpos - G.cam; float dist = length(d), hf = G.fog_height; float y0 = max(G.cam.y - G.haze_y, 0.0) / hf, dy = d.y / hf, k = abs(dy) > 1e-3 ? (1.0 - exp(-dy)) / dy : 1.0;
    return exp(-G.fog_density * dist * (0.35 + 0.65 * exp(-y0) * k));
}
vec3 apply_haze(vec3 color, vec3 wpos, vec3 air) { float t = haze_clear(wpos); return color * t + G.fog_color * air * (AIR_GLOW * (1.0 - t)); }      // simple version for places without a pixel of their own (reflections): air = average light near the surface
vec3 haze_over(vec3 color, float a, vec3 wpos) { return color * haze_clear(wpos); }      // for see-through things with premultiplied alpha: the haze in front of them is already part of what is behind
// The full version for the solid pixels of the picture. z: meters in front of the camera; half_uv: where to read half-size images, see half_size_uv(). Returns light added by the air (rgb) and what is left of the light behind it (a).
vec4 air_between(vec2 uv, float z, vec2 half_uv) {
    vec4 a = vec4(0.0, 0.0, 0.0, 1.0); if (G.tex_haze != 0u) { float n = float(textureSize(t3d[G.tex_haze], 0).z); a = TEX3(G.tex_haze, SMP_CLAMP, vec3(uv, log(max(z, 1e-3) / AIR_NEAR) / log(AIR_FAR / AIR_NEAR) - 0.5 / n)); }
    if (G.tex_air != 0u) a.rgb += TEXL(G.tex_air, SMP_CLAMP, half_uv, 0.0).rgb;
    return a;
}
#endif
