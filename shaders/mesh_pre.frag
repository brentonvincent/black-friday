#version 460
// Prepass, solid things: normal + roughness, motion.
#include "mesh_in.glsl"
layout(location = 0) out vec4 o_nr; layout(location = 1) out vec2 o_motion;
layout(early_fragment_tests) in;
void main() { GpuInst i = G.inst.v[v_id.x]; Surf s = mesh_surface(i, G.mats.v[v_id.y], true); float a = filter_alpha(sq(s.rough), s.n); float rr = sqrt(a); if (s.coat > 0.25) rr = min(rr, s.coat_rough + 0.03);      // under a clear coat the coat is what mirrors
    o_nr = pack_nr(s.n, rr, (i.flags & IF_DYNAMIC) != 0u ? 1.0 : 0.0); o_motion = motion_vector(); }
