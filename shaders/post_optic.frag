#version 460
// Dot and ring of a sight: light that seems to come from far away along the axis of the sight, seen only through its glass. Drawn into the finished picture, so it stays sharp and clear in every light.
#include "common.glsl"
#include "fx_shared.h"
#include "post_reticle.glsl"
PUSH(PushOptic)
layout(location = 0) in vec3 v_wpos; layout(location = 0) out vec4 o_color;
void main() {
    GpuInst i = G.inst.v[p.inst]; vec3 d = v_wpos - G.cam, x = normalize(vec3(i.r0.x, i.r1.x, i.r2.x)), y = normalize(vec3(i.r0.y, i.r1.y, i.r2.y)), z = -normalize(vec3(i.r0.z, i.r1.z, i.r2.z)); float along = dot(d, z);
    vec2 q = vec2(dot(d, x), dot(d, y)) / max(along, 1e-4); float px = max(length(dFdx(q)), length(dFdy(q)));
    if (along <= 0.0 || LINEAR_Z(FETCH(G.tex_depth, gl_FragCoord.xy * G.res / G.out_res).r) < dot(d, G.cam_fwd) - 0.004) discard;            // behind a hand or a part of the gun
    vec4 s = p.kind == 2u ? sight_ring(q, px) : sight_dot(q, px); o_color = s * p.light;
}
