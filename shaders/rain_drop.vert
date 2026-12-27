#version 460
// One quad per falling drop or splash.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushRainDraw)
layout(location = 0) out vec2 v_q; layout(location = 1) flat out vec4 v_color; layout(location = 2) flat out vec4 v_look; layout(location = 3) out vec3 v_wpos;
vec3 unpack_shared(uint c) { return vec3(c & 511u, c >> 9 & 511u, c >> 18 & 511u) * exp2(float(c >> 27) - 24.0); }
void main() {
    GpuRain d = p.list.v[gl_InstanceIndex]; const uint CORNER[6] = uint[6](0u, 1u, 2u, 2u, 1u, 3u); uint k = CORNER[gl_VertexIndex]; vec2 q = vec2(k & 1u, k >> 1) * 2.0 - 1.0; vec3 w; float px = 2.0 * max(dot(d.pos - G.cam, G.cam_fwd), 0.05) / (G.proj_y * G.res.y);
    if (d.kind == RAIN_STREAK) {                            // never thinner than a pixel, but fainter
        vec3 a = d.pos, b = d.pos + d.axis, eye = normalize(G.cam - a), side = cross(eye, d.axis); float l = length(side); side = l > 1e-6 ? side / l : vec3(G.view[0][0], G.view[1][0], G.view[2][0]);
        float wide = max(d.size, 1.25 * px); w = mix(a, b, q.y * 0.5 + 0.5) + side * (q.x * 0.5 * wide); d.cover *= d.size / wide; v_look = vec4(0.0);
    } else {
        vec3 eye = normalize(G.cam - d.pos), side = normalize(vec3(eye.z, 0.0, -eye.x) + 1e-5), up = cross(eye, side); w = d.pos + eye * 0.03 + (side * q.x + up * (q.y + 0.62)) * (0.5 * d.size); v_look = vec4(d.age, d.seed, 2.0 * px / d.size, abs(eye.y));
    }
    v_q = q; v_color = vec4(unpack_shared(d.color), d.cover); v_wpos = w; gl_Position = G.vp * vec4(w, 1.0);
}
