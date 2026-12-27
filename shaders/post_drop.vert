#version 460
// A drop of rain on the lens: one quad per drop, into the small image that tells tonemap.frag where to bend the picture.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushDrops)
layout(location = 0) out vec2 v_q; layout(location = 1) flat out vec3 v_look;
void main() {
    GpuDrop d = p.drops.v[gl_InstanceIndex]; const uint CORNER[6] = uint[6](0u, 1u, 2u, 2u, 1u, 3u); uint k = CORNER[gl_VertexIndex]; vec2 q = (vec2(k & 1u, k >> 1) * 2.0 - 1.0) * 1.12;
    v_q = q; v_look = vec3(d.tail, d.seed, d.power); vec2 at = d.at + q * vec2(d.size, d.size * (1.0 + 0.9 * d.tail)); gl_Position = vec4(at * vec2(2.0 * p.shape, 2.0) - 1.0, 0.0, 1.0);
}
