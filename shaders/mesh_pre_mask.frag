#version 460
// Prepass, cut-out things (leaves, wire, paper): same as mesh_pre.frag plus the alpha test.
#include "mesh_in.glsl"
#include "mask.glsl"
#include "grate.glsl"
layout(location = 0) out vec4 o_nr; layout(location = 1) out vec2 o_motion;
void main() {
    GpuInst i = G.inst.v[v_id.x]; GpuMaterial m = G.mats.v[v_id.y]; if (OPEN_SKY && (m.flags & MF_GRATE) != 0u) { if (grate_hole(v_uv.xy * m.uv_scale)) discard; } else if (m.albedo != 0u && mask_hole(m.albedo, v_uv.xy * m.uv_scale, m.cutoff, G.mip_bias, gl_FragCoord.xy)) discard;
    Surf s = mesh_surface(i, m, true); float a = filter_alpha(sq(s.rough), s.n); o_nr = pack_nr(s.n, sqrt(a), (i.flags & IF_DYNAMIC) != 0u ? 1.0 : 0.0); o_motion = motion_vector();
}
