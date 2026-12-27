#version 460
// 2D interface. The exact math of every mode is written down in src/ui/draw.h. Values are sRGB with straight alpha, blended as they are.
#include "common.glsl"
PUSH(PushUi)
layout(location = 0) in vec2 v_uv; layout(location = 1) in vec4 v_col; layout(location = 2) flat in vec4 v_par; layout(location = 0) out vec4 o_color;
float rounded(vec2 q, vec2 h, float r) { r = min(r, min(h.x, h.y)); vec2 d = abs(q) - h + r; return min(max(d.x, d.y), 0.0) + length(max(d, vec2(0.0))) - r; }
float box_coverage(bool ring) { vec2 fx = vec2(dFdx(v_uv.x), dFdy(v_uv.x)), fy = vec2(dFdx(v_uv.y), dFdy(v_uv.y)); float fw = max(0.5 * (length(fx) + length(fy)), 1e-5), d = rounded(v_uv, v_par.xy, v_par.z), a = sat(0.5 - d / fw); if (ring && v_par.w > 0.0) a *= sat(0.5 + (d + v_par.w) / fw); return a; }
void main() {
    vec4 c = v_col;
    switch (p.mode) {
        case 1u: { vec4 t = TEXB(p.tex, SMP_CLAMP, v_uv, -0.35); if (p.decoded != 0u) t.rgb = mix(1.055 * pow(max(t.rgb, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055, t.rgb * 12.92, lessThanEqual(t.rgb, vec3(0.0031308))); c *= t; break; }
        case 2u: { float t = TEXL(p.tex, SMP_CLAMP, v_uv, 0.0).r; vec2 fw = max(fwidth(v_uv) * p.tex_size, vec2(1e-6)); float ppt = 0.5 * (1.0 / fw.x + 1.0 / fw.y), w = v_par.z > 0.0 ? 1.0 / max(v_par.z * ppt, 1e-4) : fwidth(t), h = max(0.5 * w + v_par.x, 1e-5), a = sat((t - (0.5 - v_par.y)) / (2.0 * h) + 0.5); if (v_par.x > 0.0) a = a * a * (3.0 - 2.0 * a); c.a *= a; break; }
        case 3u: { vec3 b = TEXL(p.blur_tex, SMP_CLAMP, gl_FragCoord.xy / G.out_res, 0.0).rgb; c.rgb *= b; if (v_par.x > 0.0) c.a *= box_coverage(false); break; }
        case 4u: c.a *= box_coverage(true); break;
    }
    if (c.a <= 0.0) discard; o_color = c;
}
