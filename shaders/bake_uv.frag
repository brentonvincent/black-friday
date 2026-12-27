#version 460
#include "common.glsl"
#include "bake_shared.h"
PUSH(PushBake)
layout(location = 0) in vec3 v_wpos; layout(location = 1) in vec3 v_n;
layout(location = 0) out vec4 o_pos; layout(location = 1) out vec4 o_nrm;      // position + number of the thing + 1; smooth and flat normal
void main() { vec3 n = normalize(v_n), f = cross(dFdx(v_wpos), dFdy(v_wpos)); float l = length(f); f = l > 1e-12 ? f / l : n; if (dot(f, n) < 0.0) f = -f; o_pos = vec4(v_wpos, float(p.inst) + 1.0); o_nrm = vec4(oct_encode(n), oct_encode(f)); }
