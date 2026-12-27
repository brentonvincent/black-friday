// Shared by the steps of the anti-aliasing: a small memory per pixel of the render size. Values are brightness as the eye sees it (0..1).
#ifndef BF_TAA_GLSL
#define BF_TAA_GLSL
#include "common.glsl"
#include "fx_shared.h"
layout(set = 0, binding = 0) uniform utexture2D tu2d[];
layout(set = 0, binding = 2) writeonly uniform uimage2D iu2d[];
PUSH(PushTaa)
struct Seen { float dark, bright, z, age; bool mover; };    // dark, bright: a line thinner than a pixel was seen here lately, and how dark or bright it was (1 and 0 = none); z: distance; age: for how many frames this place has been in view (up to 40 while nothing moves, so a strip that only one frame in twelve hits does not pulse); mover: something that moves by itself
float tone(float l) { l *= G.exposure.e.value; return sqrt(l / (1.0 + l)); }
// A remembered color after the light has changed. l: what taa_light.comp has written. The shift keeps the brightness: what red and blue gain, green loses.
vec3 relight(vec3 c, vec4 l) { return max(c * exp2(l.x) + vec3(l.y, -(0.2126 * l.y + 0.0722 * l.z) / 0.7152, l.z) / G.exposure.e.value, vec3(0.0)); }
uint pack_seen(Seen s) { uvec3 q = uvec3(clamp(vec3(floor(s.dark * 255.0), ceil(s.bright * 255.0), round((log2(clamp(s.z, 0.25, 127.0)) + 2.0) * (255.0 / 9.0))), 0.0, 255.0)); return q.x | q.y << 8 | q.z << 16 | uint(clamp(s.age, 0.0, 63.0)) << 24 | uint(s.mover) << 30; }
Seen unpack_seen(uint v) { return Seen(float(v & 255u) / 255.0, float(v >> 8 & 255u) / 255.0, exp2(float(v >> 16 & 255u) * (9.0 / 255.0) - 2.0), float(v >> 24 & 63u), (v >> 30 & 1u) != 0u); }
// For B10G11R11 images that are averaged over many frames: rounds up or down at random (u = 0..1) to a value the format holds exactly. The card would always cut off, and after 18 frames everything would be 11 % too dark.
vec3 round_hdr(vec3 v, float u) { v = max(v, vec3(1e-6)); vec3 st = exp2(floor(log2(v)) - vec3(6.0, 6.0, 5.0)); return floor(v / st + u) * st; }
#endif
