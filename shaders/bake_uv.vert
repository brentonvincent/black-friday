#version 460
// Draws the level's surfaces into the lightmap instead of onto the screen: every texel learns which point of the world it belongs to.
#include "common.glsl"
#include "bake_shared.h"
PUSH(PushBake)
#define W p.world.w
layout(location = 0) out vec3 o_wpos; layout(location = 1) out vec3 o_n;
void main() {
    BakeInst i = W.inst.v[p.inst]; uint v = uint(gl_VertexIndex); vec3 n = oct_decode(unpackSnorm2x16(W.nt.v[v].x)); o_wpos = xf_point(i.r0, i.r1, i.r2, W.pos.v[v]);
    o_n = vec3(dot(cross(i.r1.xyz, i.r2.xyz), n), dot(cross(i.r2.xyz, i.r0.xyz), n), dot(cross(i.r0.xyz, i.r1.xyz), n)); o_n /= max(length(o_n), 1e-20);
    vec2 uv = unpackUnorm2x16(W.attr.v[v].uv1) * i.lm.xy + i.lm.zw; gl_Position = vec4((uv + p.shift / float(W.atlas)) * 2.0 - 1.0, 0.5, 1.0);
}
