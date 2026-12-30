#version 460
// How warm a body is for the heat view of the holographic sight: hot in its middle, cooler towards its edge. Red: enemies, green: friends and what fights for you.
#include "common.glsl"
PUSH(PushDraw)
layout(location = 6) flat in uvec2 v_id; layout(location = 0) in vec3 v_wpos; layout(location = 1) in vec3 v_n; layout(location = 0) out vec4 o_color;
void main() {
    uint h = G.inst.v[v_id.x].flags >> IF_HEAT_SHIFT; float facing = abs(dot(normalize(v_n), normalize(G.cam - v_wpos))), k = float(h & 127u) / 127.0 * mix(0.34, 1.0, facing * facing);
    o_color = (h & 128u) != 0u ? vec4(0.0, k, 0.0, 1.0) : vec4(k, 0.0, 0.0, 1.0);
}
