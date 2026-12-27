#version 460
// See-through things, drawn back to front with premultiplied alpha: glass, shrink wrap, fading bodies.
#include "mesh_in.glsl"
#include "mask.glsl"
#include "lighting.glsl"
#include "debug.glsl"
layout(location = 0) out vec4 o_color;
void main() {
    GpuInst i = G.inst.v[v_id.x]; GpuMaterial m = G.mats.v[v_id.y]; Surf s = mesh_surface(i, m, false); vec3 v = normalize(G.cam - v_wpos); if (dot(s.n, v) < 0.0 && (m.flags & MF_SEE_THROUGH) != 0u) { s.n = -s.n; s.ng = -s.ng; }
    if ((m.flags & MF_MASK) != 0u && m.albedo != 0u && mask_hole(m.albedo, v_uv.xy * m.uv_scale, m.cutoff, G.mip_bias, gl_FragCoord.xy)) discard;
    bool glass = (m.flags & MF_GLASS) != 0u; vec3 tint = s.albedo; float a = ((m.flags & MF_SEE_THROUGH) != 0u && !glass ? (m.albedo != 0u ? s.alpha : 0.16) : 1.0) * (((i.flags & IF_BLEND) != 0u) ? i.tint.a : 1.0);
    if ((m.flags & MF_OPTIC) != 0u) tint = mix(vec3(1.0), tint, 0.22);                  // the panes of a sight are coated and nearly clear
    if (glass) s.albedo = vec3(0.45);                       // only the dirt on the pane scatters light
    Shaded o = shade(s, v_wpos, v, i.flags & ~IF_LIGHTMAP, v_uv.zw, gl_FragCoord.xy, vec2(0.0), false); vec3 c;
    if (glass) {
        float dirt = sat((s.rough - 0.05) * 1.1), f = f_schlick(0.04, sat(abs(dot(s.n, v))));
        c = o.diffuse * dirt + o.specular + s.glow * i.tint.rgb; a = sat(1.0 - (1.0 - f) * lum(tint) * (1.0 - dirt * 0.55)) * ((i.flags & IF_BLEND) != 0u ? i.tint.a : 1.0); if ((i.flags & IF_BLEND) != 0u) c *= i.tint.a;
    } else c = o.diffuse * a + o.specular * mix(a, 1.0, 0.65 * float((i.flags & IF_BLEND) == 0u)) + s.glow * a;
    if ((i.flags & IF_VIEWMODEL) == 0u) {                    // dimmed by the haze in front of it, and with as much of the light of that haze as it hides of what is behind (the rest is part of the background already)
        c = apply_haze(c, v_wpos, vec3(0.0)); if (G.tex_haze != 0u) { vec2 uv = gl_FragCoord.xy * G.inv_res; c += air_between(uv, LINEAR_Z(gl_FragCoord.z), uv).rgb * a; }
    }
    o_color = vec4(min(c, vec3(3000.0)), a);
}
