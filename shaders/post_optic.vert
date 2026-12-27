#version 460
// The glass of a sight once more, at the size of the window and without the shaking of the anti-aliasing.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushOptic)
layout(location = 0) out vec3 v_wpos;
void main() { GpuInst i = G.inst.v[p.inst]; v_wpos = xf_point(i.r0, i.r1, i.r2, G.pos.v[gl_VertexIndex]); gl_Position = G.vm_vp_nj * vec4(v_wpos, 1.0); }
