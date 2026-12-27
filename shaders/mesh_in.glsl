// Fragment inputs of mesh.vert and the shared front half of every mesh fragment shader.
#include "common.glsl"
#include "material.glsl"
PUSH(PushDraw)
#include "black.glsl"
#include "rain.glsl"
#include "rain_beads.glsl"
layout(location = 0) in vec3 v_wpos; layout(location = 1) in vec3 v_n; layout(location = 2) in vec4 v_t; layout(location = 3) in vec4 v_uv; layout(location = 4) in vec4 v_col; layout(location = 5) in vec3 v_prev; layout(location = 6) flat in uvec2 v_id;
float leak_at(vec2 xz) {                                     // how wet the floor inside is here because it rains in through the roof: the water spreads from the middle to a good meter beyond the hole, with an uneven edge
    float wet = 0.0;
    for (uint k = 0u; k < G.leak_count; k++) {
        float soak = G.leak_wet[k >> 2][k & 3u]; vec2 d = abs(xz - G.leak[k].xy) - G.leak[k].zw; float away = length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0); if (away > 3.0) continue;
        away += (fbm_noise(G.tex_noise, xz * 0.11) - 0.5) * 2.6; float edge = mix(-1.6, 1.3, soak); wet = max(wet, smoothstep(edge + 0.7, edge - 0.9, away) * sat(soak * 4.0));
    }
    return wet;
}
Surf mesh_surface(GpuInst i, GpuMaterial m, bool cheap) {
    VtxIn v; v.wpos = v_wpos; v.n = v_n; v.t = v_t; v.uv = v_uv.xy; v.col = v_col; v.front = (gl_FrontFacing != ((i.flags & IF_MIRRORED) != 0u)) ? 1.0 : -1.0; v.px = max(length(dFdx(v_wpos)), length(dFdy(v_wpos)));
    float wetness = G.wetness, rain = 0.0, leak = 0.0;
    if ((i.flags & IF_EXTERIOR) != 0u) {                    // ground under the open sky is soaked after a few minutes, also in light rain; under a canopy it is only a little damp. Water runs under a parked car, too: nothing lower than two meters keeps the ground dry
        float sky = G.rain > 0.0 ? open_sky(v_wpos, 0.3, 1.0) : 0.0, flat_ = smoothstep(0.3, 0.8, abs(v_n.y)); rain = sky * G.rain;
        wetness = max(G.wetness, G.rain); if (G.rain > 0.0) wetness = mix(wetness, mix(G.wetness * 0.6, 0.74 + 0.26 * G.rain, open_sky(v_wpos, 2.0, 6.0)), flat_);
    }
    else if (G.leak_count > 0u && (i.flags & (IF_DYNAMIC | IF_VIEWMODEL)) == 0u && v_n.y > 0.7 && v_wpos.y < 0.5) {      // the floor under a skylight that leaks or is broken
        leak = leak_at(v_wpos.xz); if (leak > 0.01) { m.wet = max(m.wet, leak); wetness = mix(wetness, 1.12, leak); rain = G.rain * max(open_sky(v_wpos, 0.3, 1.0), 0.35 * leak); }
    }
    float glow = i.emissive * (i.group < GROUPS ? G.group_light[i.group].w * ((i.flags & IF_EXTERIOR) != 0u || i.group >= 12u ? 1.0 : store_light(i.center)) : 1.0);      // lamps of the map go dark together with their light group; groups 12 and up run without the circuits (emergency lamps, exit signs, fridges, screens), no black spot swallows them
    Surf s = eval_surface(m, i.flags, i.tint, glow, i.wet, v, G.tex_noise, wetness, G.time, rain, G.mip_bias, cheap); if (THIN_LIGHT && i.group < GROUPS) s.glow *= G.group_tone[i.group].rgb; s.albedo *= 1.0 - 0.50 * leak * max(s.water, 0.5);      // soaked concrete is clearly darker, polished or not
    bool gun = (i.flags & (IF_VIEWMODEL | IF_HANDS)) != 0u, coated = m.clearcoat > 0.3, tight = m.surface == 1u || m.surface == 3u || m.surface == 6u; float wet = gun ? i.wet : tight && (coated || (m.flags & MF_GLASS) != 0u) ? sat(rain * 1.4) : 0.0;      // metal, glass and plastic: water stays on top in beads
    if (wet > 0.04 && tight && s.water < 0.5 && (m.flags & MF_OPTIC) == 0u) {
        vec4 b; if (gun) { vec3 x = vec3(i.r0.x, i.r1.x, i.r2.x), y = vec3(i.r0.y, i.r1.y, i.r2.y), z = vec3(i.r0.z, i.r1.z, i.r2.z), w = v_wpos - vec3(i.r0.w, i.r1.w, i.r2.w); b = water_beads(vec3(dot(x, w), dot(y, w), dot(z, w)), normalize(vec3(dot(x, s.ng), dot(y, s.ng), dot(z, s.ng))), 0.0085, wet, G.time, v.px, true); b.xyz = x * b.x + y * b.y + z * b.z; }
        else b = water_beads(v_wpos, s.ng, 0.020, wet, G.time, v.px, coated);
        s.n = normalize(s.n + b.xyz * 1.15); s.rough = mix(s.rough, 0.05, b.w); s.coat = mix(s.coat, 1.0, b.w); s.coat_rough = mix(s.coat_rough, 0.04, b.w); s.albedo *= 1.0 - 0.22 * b.w;
    }
    return s;
}
vec2 motion_vector() { vec2 cur = (gl_FragCoord.xy - G.jitter) * G.inv_res, old = v_prev.xy / v_prev.z * 0.5 + 0.5; return cur - old; }     // where this point came from: old_uv = uv - motion
