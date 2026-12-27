#version 460
// Marks the pixels of outlined objects. Alpha: full where the object is in view, weaker where something stands in front of it.
#include "common.glsl"
PUSH(PushDraw)
layout(location = 6) flat in uvec2 v_id; layout(location = 0) in vec3 v_wpos; layout(location = 0) out vec4 o_color;
void main() { GpuInst i = G.inst.v[v_id.x]; float d = TEXL(G.tex_depth, SMP_CLAMP, gl_FragCoord.xy * 2.0 / G.out_res, 0.0).r, mine = gl_FragCoord.z; float a = abs(i.lm.w) * (mine >= d * 0.985 ? 1.0 : i.lm.w < 0.0 ? 0.0 : 0.45); if (a <= 0.0) discard; o_color = vec4(i.lm.rgb, a); }
