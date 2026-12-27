#version 460
// Bullet holes, scorch marks and splashes on solid things: writes their color into an image that the shading pass lays over the material, and their bumps and gloss into the normals of the picture.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushDecals)
layout(location = 0) flat in uint v_id; layout(location = 0) out vec4 o_color; layout(location = 1) out vec4 o_nr;
vec3 on_plane(vec2 uv, vec3 n, float d0) { vec4 h = G.inv_vp * vec4(uv * 2.0 - 1.0, 0.5, 1.0); vec3 dir = h.xyz / h.w - G.cam; float t = dot(dir, n); return G.cam + dir * (d0 / (abs(t) > 1e-5 ? t : 1e-5)); }      // where the neighbouring pixel's view ray meets the plane of this surface
void main() {
    GpuDecal d = p.decals.v[v_id]; float z = FETCH(G.tex_depth, gl_FragCoord.xy).r; if (z <= 0.0 || depth_is_vm(z)) discard;
    vec2 uv = gl_FragCoord.xy * G.inv_res; vec3 w = WORLD_FROM_DEPTH(uv, z); vec4 h = vec4(w, 1.0); vec3 b = vec3(dot(d.r0, h), dot(d.r1, h), dot(d.r2, h)); if (any(greaterThan(abs(b), vec3(0.5)))) discard;
    vec4 nr = FETCH(p.tex_nr, gl_FragCoord.xy); if (nr.a > 0.5) discard;                       // doors, carts and people walk out of their decals
    vec3 n = unpack_normal(nr), ax = normalize(d.x), ay = normalize(d.y), az = normalize(d.z); float facing = smoothstep(0.25, 0.6, dot(n, az)); if (facing <= 0.0) discard;
    float d0 = dot(w - G.cam, n); vec3 wx = on_plane(uv + vec2(G.inv_res.x, 0.0), n, d0) - w, wy = on_plane(uv + vec2(0.0, G.inv_res.y), n, d0) - w; vec2 q = vec2(b.x + 0.5, 0.5 - b.y), gx = vec2(dot(d.r0.xyz, wx), -dot(d.r1.xyz, wx)) * d.size, gy = vec2(dot(d.r0.xyz, wy), -dot(d.r1.xyz, wy)) * d.size;
    vec2 texel = d.size / d.texels, edge = min(max(texel * 0.5, 0.5 * max(abs(gx), abs(gy))), d.size * 0.45), at = d.at + clamp(q * d.size, edge, d.size - edge);
    float k = facing * d.fade * (1.0 - smoothstep(0.35, 0.5, abs(b.z))); vec4 t = textureGrad(sampler2D(t2d[p.tex], smp[SMP_CLAMP_ANISO]), at, gx, gy), c = vec4(t.rgb * d.tint.rgb, t.a) * (d.tint.a * k); if (c.a + max3(c.rgb) < 0.003) discard;
    vec2 n2 = p.tex_m != 0u ? textureGrad(sampler2D(t2d[p.tex_m], smp[SMP_CLAMP_ANISO]), at, gx, gy).rg * 2.0 - 1.0 : vec2(0.0); vec3 m = normalize(n * sqrt(max(1.0 - dot(n2, n2), 0.1)) + ax * n2.x + ay * n2.y);
    o_color = c; o_nr = vec4(vec3(oct_encode(m) * 0.5 + 0.5, d.rough >= 0.0 ? clamp(d.rough, 0.03, 1.0) : nr.b) * c.a, c.a);
}
