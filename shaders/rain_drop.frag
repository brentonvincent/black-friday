#version 460
// Premultiplied like the particles. The second image tells the anti-aliasing where something new covers the picture.
#include "common.glsl"
#include "haze.glsl"
layout(early_fragment_tests) in;
layout(location = 0) in vec2 v_q; layout(location = 1) flat in vec4 v_color; layout(location = 2) flat in vec4 v_look; layout(location = 3) in vec3 v_wpos;
layout(location = 0) out vec4 o_color; layout(location = 1) out vec4 o_fresh;
void main() {
    float a;
    if (v_look.z <= 0.0) a = (1.0 - v_q.x * v_q.x) * smoothstep(-1.0, -0.6, v_q.y) * (1.0 - smoothstep(0.1, 1.0, v_q.y));
    else {                                                  // a splash. Near: a thin torn cup of water that opens and sinks, a few droplets fly off it, no two alike. Far: a fleck of light just above the ground
        float f = v_look.x, soft = v_look.z, seed = v_look.y, own = fract(seed * 17.31), turn = fract(seed * 5.77) * 6.283, flat_ = max(v_look.w, 0.12), tall = sqrt(max(1.0 - v_look.w * v_look.w, 0.0)); vec2 q = vec2(v_q.x, v_q.y + 0.62);      // flat_: how far a circle on the ground looks open from here, tall: how much of the height is seen
        float fine = 1.0 - smoothstep(0.09, 0.26, soft), rise = sin(PI * min(f * 1.15, 1.0)), jet = tall * (0.15 + 0.5 * own) * rise; vec2 e = vec2(q.x / (0.13 + 0.20 * f + soft), (q.y - 0.05 - 0.5 * jet) / (0.07 + 0.5 * jet + soft)); a = 0.62 * exp(-2.0 * dot(e, e)) * (1.0 - fine);
        if (fine > 0.0) {
            float wide = (0.16 + 0.42 * sqrt(f)) * (0.75 + 0.5 * own), high = tall * (0.05 + (0.15 + 0.55 * own * own) * rise); vec2 r = vec2(q.x, (q.y - high) / flat_); float way = atan(r.y, r.x);
            float torn = sat(0.45 + 0.50 * sin(way * 2.0 + turn) + 0.45 * sin(way * 5.0 - turn * 3.0) * own + 0.25 * sin(way * 9.0 + turn * 7.0)), up = sat(q.y / max(high, 0.02)), side = abs(q.x) / mix(0.15 + 0.25 * f, wide, up);
            float b = 0.13 * step(0.0, q.y) * (1.0 - smoothstep(high - 0.15 - soft, high + soft, q.y)) * (1.0 - smoothstep(1.0 - soft, 1.0 + soft, side)) * (0.3 + 0.7 * smoothstep(0.45, 1.0, side));
            b = max(b, 0.50 * torn * (1.0 - smoothstep(0.01, 0.07 + 1.5 * soft, abs(length(r) - wide * (0.92 + 0.16 * torn)) * mix(1.0, flat_, 0.5)))); b = max(b, 0.12 * (1.0 - smoothstep(0.02, 0.09 + 1.5 * soft, abs(length(vec2(q.x, (q.y - 0.02) / flat_)) - 0.95 * f) * mix(1.0, flat_, 0.5))));
            for (int k = 0; k < 5; k++) { float h = fract(seed * 31.7 + float(k) * 0.618), o = fract(seed * 53.3 + float(k) * 0.381), t = turn + float(k) * 1.2566 + (o - 0.5) * 2.0; if (h > 0.35 + 0.5 * own) continue; vec2 at = vec2(cos(t) * wide * (0.6 + 1.3 * f * (0.4 + o)), high + flat_ * wide * sin(t) + tall * (0.5 + 1.6 * o) * f * (1.2 - f)); b = max(b, 0.8 * (1.0 - smoothstep(0.008, 0.022 + 0.022 * h + 1.2 * soft, length(q - at)))); }
            a = max(a, b * fine);
        }
        a *= 1.0 - f * f;
    }
    a *= v_color.a; if (a < 0.003) discard;
    o_color = vec4(haze_over(v_color.rgb * a, a, v_wpos), a); o_fresh = vec4(sat(a * 2.5));
}
