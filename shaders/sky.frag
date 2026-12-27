#version 460
#include "common.glsl"
PUSH(PushDraw)
#include "sky.glsl"
#include "haze.glsl"
layout(location = 0) in vec2 v_uv; layout(location = 0) out vec4 o_color;
vec2 half_far(vec2 px) {                                    // the half-size pixel next to this one that shows the sky too
    vec2 size = vec2(textureSize(t2d[G.tex_half_z], 0)), h = clamp((px - 0.5 - vec2(HALF_SHIFT)) * 0.5, vec2(0.0), size - 1.0), uv = (h + 0.5) / size; vec4 d = textureGather(sampler2D(t2d[G.tex_half_z], smp[SMP_POINT]), uv); float m = max(max(d.x, d.y), max(d.z, d.w));
    if (min(min(d.x, d.y), min(d.z, d.w)) > 0.7 * m) return uv; return (floor(h) + 0.5 + (m == d.w ? vec2(0, 0) : m == d.z ? vec2(1, 0) : m == d.x ? vec2(0, 1) : vec2(1, 1))) / size;
}
void main() {
    vec4 h = G.inv_vp * vec4(v_uv * 2.0 - 1.0, 0.5, 1.0); vec3 d = normalize(h.xyz / h.w - G.cam), c = sky_picture(d, 2.0 * G.inv_res.y / G.proj_y);
    if (G.tex_haze != 0u) { vec4 a = air_between(v_uv, AIR_FAR, half_far(gl_FragCoord.xy)); c = c * a.a + a.rgb; } o_color = vec4(c, 1.0);
}
