#version 460
#include "common.glsl"
PUSH(PushDraw)
layout(location = 0) out vec2 o_uv; layout(location = 1) flat out uint o_mat;
void main() {
    GpuDraw d = G.draws.v[gl_InstanceIndex]; GpuInst i = G.inst.v[d.inst]; uint vi = uint(gl_VertexIndex); o_mat = d.material; o_uv = G.attr.v[uint(int(vi) - i.skin_delta)].uv0;
    gl_Position = G.shadow_vp[p.view] * vec4(xf_point(i.r0, i.r1, i.r2, G.pos.v[vi]), 1.0);
}
