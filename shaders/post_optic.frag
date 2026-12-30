#version 460
// Dot and ring of a sight: light that seems to come from far away along the axis of the sight, seen only through its glass. Drawn into the finished picture, so it stays sharp and clear in every light.
#include "common.glsl"
#include "fx_shared.h"
#include "post_reticle.glsl"
PUSH(PushOptic)
// The heat view: the world behind the glass goes dark and blue, whoever is warm glows in it, walls or not. Under the ring a thin bar: how much charge is left.
vec3 warmth(float t) { return mix(mix(vec3(0.20, 0.02, 0.36), vec3(0.93, 0.15, 0.07), smoothstep(0.08, 0.42, t)), mix(vec3(1.0, 0.62, 0.10), vec3(1.0, 0.97, 0.86), smoothstep(0.70, 0.98, t)), smoothstep(0.36, 0.74, t)); }
vec4 heat_view() {
    vec2 uv = gl_FragCoord.xy / G.out_res, o = 1.6 / G.out_res, h = vec2(0.0); for (int k = 0; k < 9; k++) h += TEXL(p.tex_heat, SMP_CLAMP, uv + o * vec2(k % 3 - 1, k / 3 - 1), 0.0).rg / 9.0;
    float row = 0.94 + 0.06 * sin(gl_FragCoord.y * 2.4), foe = smoothstep(0.02, 0.22, h.r), friend = smoothstep(0.02, 0.22, h.g) * (1.0 - foe); vec4 c = vec4(vec3(0.012, 0.030, 0.085) * 0.66, 0.66);
    c = mix(c, vec4(mix(vec3(0.02, 0.22, 0.34), vec3(0.45, 0.95, 0.90), smoothstep(0.2, 0.95, h.g)), 1.0), 0.80 * friend); c = mix(c, vec4(warmth(h.r), 1.0), 0.97 * foe); return vec4(c.rgb * row, c.a);
}
layout(location = 0) in vec3 v_wpos; layout(location = 0) out vec4 o_color;
void main() {
    GpuInst i = G.inst.v[p.inst]; vec3 d = v_wpos - G.cam, x = normalize(vec3(i.r0.x, i.r1.x, i.r2.x)), y = normalize(vec3(i.r0.y, i.r1.y, i.r2.y)), z = -normalize(vec3(i.r0.z, i.r1.z, i.r2.z)); float along = dot(d, z);
    vec2 q = vec2(dot(d, x), dot(d, y)) / max(along, 1e-4); float px = max(length(dFdx(q)), length(dFdy(q)));
    if (along <= 0.0 || LINEAR_Z(FETCH(G.tex_depth, gl_FragCoord.xy * G.res / G.out_res).r) < dot(d, G.cam_fwd) - 0.004) discard;            // behind a hand or a part of the gun
    vec4 s = p.kind == 2u ? sight_ring(q, px) : sight_dot(q, px);
    if (p.kind == 2u && (p.heat > 0.0 || p.charge < 0.999)) {
        float w = 0.0150, at = q.x / w * 0.5 + 0.5, on = span(q.x, -w, w, px) * span(q.y, -0.0246, -0.0228, px); vec3 ink = p.heat > 0.0 ? vec3(1.0, 0.72, 0.30) : vec3(0.55, 0.62, 0.70);      // full: no bar. Amber while it is used, grey while it fills up
        vec4 bar = at < p.charge ? vec4(ink, 1.0) * on * 0.92 : vec4(ink * 0.25, 0.45) * on; s = s + bar * (1.0 - s.a);
    }
    if (p.heat > 0.0 && p.tex_heat != 0u) { vec4 h = heat_view() * p.heat; s = s + h * (1.0 - s.a); }
    o_color = s * p.light;
}
