#version 460
#include "common.glsl"
PUSH(PushUi)
// UiVertex: pos, uv, rgba8 color, p0..p3 = 9 words
layout(location = 0) out vec2 o_uv; layout(location = 1) out vec4 o_col; layout(location = 2) flat out vec4 o_par;
void main() { uint a = uint(gl_VertexIndex) * 9u; vec2 pos = uintBitsToFloat(uvec2(p.verts.v[a], p.verts.v[a + 1u])); o_uv = uintBitsToFloat(uvec2(p.verts.v[a + 2u], p.verts.v[a + 3u])); o_col = unpackUnorm4x8(p.verts.v[a + 4u]);
    o_par = uintBitsToFloat(uvec4(p.verts.v[a + 5u], p.verts.v[a + 6u], p.verts.v[a + 7u], p.verts.v[a + 8u])); gl_Position = vec4(pos * p.scale - 1.0, 0.0, 1.0); }
