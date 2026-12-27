#version 460
#include "common.glsl"
#include "mask.glsl"
PUSH(PushDraw)
layout(location = 0) in vec2 v_uv; layout(location = 1) flat in uint v_mat;
void main() { GpuMaterial m = G.mats.v[v_mat]; if (OPEN_SKY && (m.flags & MF_GRATE) != 0u && p.view >= uint(MAX_SHADOWS)) return;      // the sun picture is as coarse as the bars: a floor of bars throws a whole shadow there
    if (m.albedo != 0u && mask_hole(m.albedo, v_uv * m.uv_scale, m.cutoff, 0.0, gl_FragCoord.xy)) discard; }
