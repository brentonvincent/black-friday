#version 460
// Last image pass: sharpen, glow, what lies in front of the eye (gun close by, drops on the lens, a scope), exposure, film curve, color grade, screen effects, grain. Writes sRGB-encoded values into a plain 8-bit image.
#include "common.glsl"
#include "fx_shared.h"
#include "post_reticle.glsl"
PUSH(PushTone)
layout(location = 0) in vec2 v_uv; layout(location = 0) out vec4 o_color;

vec3 scene(vec2 uv) {
    vec2 ip = 1.0 / vec2(textureSize(t2d[p.src], 0)); if (p.debug != 0u) return TEXL(p.src, SMP_CLAMP, uv, 0.0).rgb;
    vec3 c = TEXL(p.src, SMP_CLAMP, uv, 0.0).rgb; if (G.post.sharpen <= 0.0) return c;                                   // contrast-adaptive sharpening: only as strong as the neighbourhood allows
    vec3 a = TEXL(p.src, SMP_CLAMP, uv + vec2(0, -ip.y), 0.0).rgb, b = TEXL(p.src, SMP_CLAMP, uv + vec2(-ip.x, 0), 0.0).rgb, d = TEXL(p.src, SMP_CLAMP, uv + vec2(ip.x, 0), 0.0).rgb, e = TEXL(p.src, SMP_CLAMP, uv + vec2(0, ip.y), 0.0).rgb;
    float la = lum(a), lb = lum(b), lc = lum(c), ld = lum(d), le = lum(e), mn = min(lc, min(min(la, lb), min(ld, le))), mx = max(lc, max(max(la, lb), max(ld, le))), k = sqrt(sat(min(mn, 0.6 * mx) / max(mx, 1e-5))) * -G.post.sharpen;
    return max((c + (a + b + d + e) * k) / (1.0 + 4.0 * k), vec3(0.0));
}
// Motion blur (a choice in the settings): looks along the way that this place has moved while the shutter of a film camera would have been open. The gun goes along with the head: it stays sharp and leaves no trace on what is behind it.
vec3 moving(vec2 uv) {
    vec3 c = scene(uv); if (p.shutter <= 0.0) return c;
    vec2 v = FETCH(p.motion, ivec2(uv * G.res)).rg * p.shutter; float l = length(v * G.out_res); if (l < 1.0 || depth_is_vm(FETCH(G.tex_depth, ivec2(uv * G.res)).r)) return c; v *= min(1.0, 0.022 * G.out_res.x / l);
    float at = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), ws = 1.0;
    for (int i = 0; i < 8; i++) { vec2 q = clamp(uv + v * ((float(i) + at) / 8.0 - 0.5), vec2(0.0), vec2(0.9999)); if (!depth_is_vm(FETCH(G.tex_depth, ivec2(q * G.res)).r)) { c += TEXL(p.src, SMP_CLAMP, q, 0.0).rgb; ws += 1.0; } }
    return c / ws;
}
// The picture out of focus, from the smaller copies: m = 0 half size, 1 a quarter ... Four taps hide their pixels.
vec3 soft(vec2 uv, float m) {
    vec2 o = exp2(m) / vec2(textureSize(t2d[p.copies], 0)) * 0.6; return (TEXL(p.copies, SMP_CLAMP, uv + o, m).rgb + TEXL(p.copies, SMP_CLAMP, uv - o, m).rgb + TEXL(p.copies, SMP_CLAMP, uv + vec2(o.x, -o.y), m).rgb + TEXL(p.copies, SMP_CLAMP, uv + vec2(-o.x, o.y), m).rgb) * 0.25;
}
vec3 film(vec3 x) {                                         // our own film stock: channels leak a little into each other before the curve, so bright colored lamps burn out to white instead of to a flat neon color
    const mat3 IN = mat3(0.870, 0.068, 0.045, 0.085, 0.870, 0.085, 0.045, 0.062, 0.870), OUT = mat3(1.140, -0.068, -0.045, -0.095, 1.130, -0.085, -0.045, -0.062, 1.130);
    x = max(IN * x, vec3(1e-6)) * 1.19; const float A = 1.65, D = 0.92, MI = 0.18, MO = 0.175, HM = 30.0;
    float pm = pow(MI, A), ph = pow(HM, A), pmd = pow(MI, A * D), phd = pow(HM, A * D), b = (-pm + ph * MO) / ((phd - pmd) * MO), c = (phd * pm - ph * pmd * MO) / ((phd - pmd) * MO);
    x = min(x, vec3(HM)); vec3 y = pow(x, vec3(A)) / (pow(x, vec3(A * D)) * b + c); return sat(OUT * y);
}
vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c)); }
void main() {
    GpuPost q = G.post; vec2 uv = v_uv, cc = uv - 0.5, wide = vec2(2.0 * G.out_res.x / G.out_res.y, 2.0), h = cc * wide; float r2 = dot(cc, cc), px = 2.0 / G.out_res.y;

    // Through a scope: the eye is behind the rear lens. The picture in it is sharp and bends a little at the edge, round it stands the black tube, and what is beside the scope is far out of focus.
    float seen = 1.0, tube = 0.0, edge = 0.0, radius = 0.0; vec2 middle = vec2(q.scope_at.x, -q.scope_at.y), to = uv;
    if (q.scope > 0.0) {
        radius = mix(0.43, 0.86, q.scope); float r = length(h - middle), open = q.scope;
        seen = mix(1.0, 1.0 - smoothstep(radius - px, radius + px, r), open); edge = open * smoothstep(0.80, 1.0, r / radius) * seen; to = uv - (h - middle) / wide * edge * edge * 0.035;
        tube = open * smoothstep(radius - px, radius + px, r);
    }
    vec3 c = moving(to);
    if (edge > 0.0) { vec2 f = (h - middle) / wide * edge * 0.0045; c.r = mix(c.r, TEXL(p.src, SMP_CLAMP, to + f, 0.0).r, edge); c.b = mix(c.b, TEXL(p.src, SMP_CLAMP, to - f, 0.0).b, edge); }      // glass bends blue more than red
    c = mix(c, mix(TEXL(p.glow, SMP_CLAMP, uv, 0.0).rgb, TEXL(p.copies, SMP_CLAMP, uv, 0.0).rgb, p.core), q.bloom);      // tight core plus wide halo

    if (p.near != 0u) { float k = TEXL(p.near, SMP_CLAMP, uv, 0.0).r * q.dof_viewmodel; if (k > 0.004) c = mix(c, soft(uv, k * 2.4), smoothstep(0.0, 0.30, k)); }
    if (p.drops != 0u) {                                    // each drop is a small lens: it shows the whole store upside down, darker at the rim, with the brightest light as a spark
        vec4 d = TEXL(p.drops, SMP_CLAMP, uv, 0.0); if (d.b > 0.004) { vec2 n = d.rg * 2.0 - 1.0; float rim = dot(n, n); vec3 w = TEXL(p.copies, SMP_CLAMP, uv - n * vec2(0.13 * G.out_res.y / G.out_res.x, 0.13), 1.5).rgb; c = mix(c, w * (1.10 - 0.42 * rim * rim) + TEXL(p.glow, SMP_CLAMP, uv, 2.0).rgb * 0.55 * sat(dot(n, vec2(-0.40, -0.80)) - 0.30), d.b * 0.92); }
    }
    if (tube > 0.0) {
        float r = length(h - middle) - radius; vec3 beside = TEXL(p.glow, SMP_CLAMP, 0.5 + cc * 0.94, 1.0).rgb * 0.42 * smoothstep(0.05, 0.42, r), glint = TEXL(p.glow, SMP_CLAMP, uv, 3.0).rgb * 0.10 * (1.0 - smoothstep(0.0, 0.045, abs(r - 0.020))) * (0.55 - 0.45 * (h.y - middle.y) / radius);
        c = mix(c, beside + glint, tube);
    }
    if (q.blur > 0.0) c = mix(c, soft(uv, min(2.0 + q.blur * 1.6, p.copy_count - 1.0)), sat(q.blur * 1.4));

    c *= G.exposure.e.value * q.exposure * q.brightness * q.tint * (1.0 + 7.0 * sat(q.flash));                          // an explosion close by burns the picture out for a moment
    c *= 1.0 - q.vignette * smoothstep(0.08, 0.62, r2) * 1.15;
    if (q.scope > 0.0) c *= mix(1.0, (1.0 - smoothstep(0.84, 1.0, length(h - middle) / radius)) * (1.0 - smoothstep(0.80, 1.03, length(h - middle * 2.6) / radius)), q.scope * seen);      // the shadow at the rim, and the dark crescent when the eye is not quite behind the scope
    c = film(c);
    float l = lum(c); c = max(mix(vec3(l), c, 1.03), vec3(0.0));
    c *= mix(vec3(0.965, 1.0, 1.05), vec3(1.03, 1.0, 0.965), smoothstep(0.01, 0.35, l));                                 // cool shadows, warm lamps
    c = mix(c, vec3(lum(c)), sat(q.desaturate + q.low_health * 0.65));
    float rim = smoothstep(0.10, 0.52, r2); float beat = 0.75 + 0.25 * sin(G.time * 7.5);
    c = mix(c, c * vec3(0.55, 0.05, 0.04) + vec3(0.075, 0.002, 0.0), sat(rim * (q.damage * 1.1 + q.low_health * 0.55 * beat))); c = mix(c, vec3(1.0, 0.985, 0.95), smoothstep(0.3, 0.95, q.flash)); c *= 1.0 - sat(q.fade_black);
    c = srgb(sat(c)); if (p.debug != 0u) c = srgb(sat(scene(uv)));                   // debug views are shown as they are
    if (q.scope > 0.0) { vec4 t = scope_lines(vec2(h.x, -h.y), px, radius, q.scope_power > 6.0, 1.0 - smoothstep(0.02, 0.20, l)) * smoothstep(0.35, 1.0, q.scope) * seen; c = c * (1.0 - t.a) + t.rgb; }
    if (G.tex_outline != 0u) {                                       // outline: strongest neighbour minus the pixel itself
        vec2 o = max(2.2 * G.out_res.y / 1080.0, 1.3) / G.out_res; vec4 me = TEXL(G.tex_outline, SMP_CLAMP, uv, 0.0), m = vec4(0.0); for (int k = 0; k < 8; k++) { float a = float(k) * 0.785398; vec4 t = TEXL(G.tex_outline, SMP_CLAMP, uv + vec2(cos(a), sin(a)) * o, 0.0); if (t.a > m.a) m = t; }
        c = mix(c, m.rgb / max(m.a, 0.01) * min(m.a, 1.0) , sat(m.a - me.a * 1.4) * 0.9); c += me.rgb * (0.05 * me.a);                // the inside glows a little, too
    }
    float n = hash_f(uvec2(gl_FragCoord.xy), G.frame) + hash_f(uvec2(gl_FragCoord.xy), G.frame + 977u) - 1.0; c += n * (1.0 / 255.0 + q.grain * 0.021 * (1.0 - 0.6 * sqrt(sat(lum(c)))));           // dither always, film grain when switched on
    o_color = vec4(sat(c), 1.0);
}
