#version 460
// One box per decal; only its far side is drawn, so a decal is also seen while the eye is inside its box.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushDecals)
layout(location = 0) flat out uint v_id;
void main() {
    const uint C[36] = uint[36](0u,2u,1u, 1u,2u,3u, 4u,5u,6u, 6u,5u,7u, 0u,1u,4u, 4u,1u,5u, 2u,6u,3u, 3u,6u,7u, 0u,4u,2u, 2u,4u,6u, 1u,3u,5u, 5u,3u,7u); uint k = C[gl_VertexIndex]; GpuDecal d = p.decals.v[gl_InstanceIndex]; v_id = gl_InstanceIndex;
    vec3 q = vec3(k & 1u, k >> 1 & 1u, k >> 2) - 0.5, c = -(d.x * d.r0.w + d.y * d.r1.w + d.z * d.r2.w); gl_Position = G.vp * vec4(c + d.x * q.x + d.y * q.y + d.z * q.z, 1.0);      // x, y, z: full edges of the box
}
