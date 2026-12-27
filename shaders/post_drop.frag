#version 460
// rg: which way the water is tilted (0.5 = flat), b: how much of the pixel is water. A drop that runs is round below and gets narrower above.
#include "common.glsl"
layout(location = 0) in vec2 v_q; layout(location = 1) flat in vec3 v_look; layout(location = 0) out vec4 o_drop;
void main() {
    vec2 e = v_q; e.x /= 1.0 - 0.62 * v_look.x * sat(-v_q.y); float a = atan(e.y, e.x), d = length(e) * (1.06 + 0.10 * sin(2.0 * a + v_look.y) + 0.07 * sin(3.0 * a + v_look.y * 2.7) + 0.03 * sin(5.0 * a + v_look.y * 4.1)); if (d >= 1.0) discard;
    float cover = (1.0 - smoothstep(0.55, 1.0, d)) * v_look.z; vec2 n = e / max(length(e), 1e-3) * pow(d, 1.25); o_drop = vec4((n * 0.5 + 0.5) * cover, cover, cover);
}
