// Included first by every shader: bindless arrays, sampling macros, frame access, small helpers.
#ifndef BF_COMMON_GLSL
#define BF_COMMON_GLSL
#extension GL_EXT_nonuniform_qualifier : require
#extension GL_EXT_samplerless_texture_functions : require
#extension GL_EXT_shader_image_load_formatted : require
#include "shared.h"
layout(set = 0, binding = 0) uniform texture2D t2d[];
layout(set = 0, binding = 0) uniform texture2DArray t2da[];
layout(set = 0, binding = 0) uniform texture3D t3d[];
layout(set = 0, binding = 1) uniform sampler smp[SMP_COUNT];
layout(set = 0, binding = 1) uniform samplerShadow smp_cmp[SMP_COUNT];
layout(set = 0, binding = 2) uniform image2D i2d[];
layout(set = 0, binding = 2) uniform image3D i3d[];
layout(constant_id = 0) const uint MAP_KIND = 0u;           // what the level has that the store does not. The card builds a shader that asks for it once for every kind of level (pipes_kind in src/gfx/vk_frame.cpp), so the store pays nothing for the others
#define OPEN_SKY ((MAP_KIND & 1u) != 0u)                    // an open sky with a sun: sky_open.glsl, sun.glsl
#define THIN_LIGHT ((MAP_KIND & 2u) != 0u)                  // its baked light is a BLT3 file: two light groups in every layer
#define PUSH(T) layout(push_constant, scalar) uniform PushBlock { T p; };
layout(set = 1, binding = 0, scalar) uniform FrameBlock { Globals g; } frame_block;
#define G frame_block.g                                     // the frame: G.cam, G.time, ...
#define TEX(i, s, uv) texture(sampler2D(t2d[nonuniformEXT(i)], smp[s]), uv)
#define TEXB(i, s, uv, b) texture(sampler2D(t2d[nonuniformEXT(i)], smp[s]), uv, b)
#define TEXL(i, s, uv, l) textureLod(sampler2D(t2d[nonuniformEXT(i)], smp[s]), uv, l)
#define TEXA(i, s, uvl) textureLod(sampler2DArray(t2da[nonuniformEXT(i)], smp[s]), uvl, 0.0)
#define TEX3(i, s, uvw) textureLod(sampler3D(t3d[nonuniformEXT(i)], smp[s]), uvw, 0.0)
#define FETCH(i, xy) texelFetch(t2d[nonuniformEXT(i)], ivec2(xy), 0)
#define FETCH3(i, xyz) texelFetch(t3d[nonuniformEXT(i)], ivec3(xyz), 0)

const float PI = 3.14159265359;
float sat(float x) { return clamp(x, 0.0, 1.0); }
vec2 sat(vec2 x) { return clamp(x, 0.0, 1.0); }
vec3 sat(vec3 x) { return clamp(x, 0.0, 1.0); }
float sq(float x) { return x * x; }
float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float max3(vec3 v) { return max(v.x, max(v.y, v.z)); }

vec3 oct_decode(vec2 e) { vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y)); float t = max(-n.z, 0.0); n.x += n.x >= 0.0 ? -t : t; n.y += n.y >= 0.0 ? -t : t; return normalize(n); }
vec2 oct_encode(vec3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 e = n.xy; if (n.z < 0.0) e = (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0); return e; }
// Prepass target: normal in rg (10 bit octahedral), roughness in b, a = 1 for things that move on their own.
vec4 pack_nr(vec3 n, float rough, float moving) { return vec4(oct_encode(n) * 0.5 + 0.5, rough, moving); }
vec3 unpack_normal(vec4 t) { return oct_decode(t.xy * 2.0 - 1.0); }

float ign(vec2 px, uint frame) { px += 5.588238 * float(frame % 64u); return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715)))); }   // interleaved gradient noise, new pattern every frame
// Three numbers for one ray per pixel and frame. Over time every pixel walks evenly through the whole cube (R3 sequence), neighbours start at different places. Do not combine several ign() for that:
// for one pixel they are the same sequence with a fixed difference, so the rays would lie on a line, and averaging frames would keep the pattern.
vec3 ray_noise(ivec2 c) { return fract(vec3(ign(vec2(c), 0u), ign(vec2(c.yx) + 31.7, 0u), ign(vec2(c.x, -c.y) + 77.1, 0u)) + float(G.frame & 1023u) * vec3(0.8191725134, 0.6710436067, 0.5497004779)); }
uint hash_u(uint x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
float hash_f(uvec2 v, uint s) { return float(hash_u(v.x + hash_u(v.y + hash_u(s))) >> 8) / 16777216.0; }

vec3 xf_point(vec4 r0, vec4 r1, vec4 r2, vec3 v) { vec4 h = vec4(v, 1.0); return vec3(dot(r0, h), dot(r1, h), dot(r2, h)); }
vec3 xf_dir(vec4 r0, vec4 r1, vec4 r2, vec3 v) { return vec3(dot(r0.xyz, v), dot(r1.xyz, v), dot(r2.xyz, v)); }

// The first-person gun and arms are drawn into the front tenth of the depth range (0.9 .. 1) with their own projection, so they never poke into walls.
const float VM_DEPTH = 0.9, VM_ZNEAR = 0.01;
bool depth_is_vm(float d) { return d > VM_DEPTH; }
float depth_raw(float d) { return d > VM_DEPTH ? (d - VM_DEPTH) / (1.0 - VM_DEPTH) : d; }
#define LINEAR_Z(d) ((depth_is_vm(d) ? VM_ZNEAR : G.znear) / max(depth_raw(d), 1e-7))         // meters in front of the camera
vec3 world_from_depth_(mat4 inv_vp, mat4 vm_inv_vp, vec2 uv, float d) { vec4 h = depth_is_vm(d) ? vm_inv_vp * vec4(uv * 2.0 - 1.0, depth_raw(d), 1.0) : inv_vp * vec4(uv * 2.0 - 1.0, max(d, 1e-7), 1.0); return h.xyz / h.w; }
#define WORLD_FROM_DEPTH(uv, d) world_from_depth_(G.inv_vp, G.vm_inv_vp, uv, d)
// Half-size images: which full-size pixel a half-size pixel stands for in this frame.
#define HALF_SHIFT ivec2(G.half_shift & 1u, G.half_shift >> 1)
#define HALF_TO_FULL(c) min((c) * 2 + HALF_SHIFT, ivec2(G.res) - 1)
#endif
