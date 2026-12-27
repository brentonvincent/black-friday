#version 460
// Color pass for solid things. Runs once per visible pixel: depth was laid down by the prepass and is compared for equality.
#include "mesh_in.glsl"
#include "lighting.glsl"
#include "debug.glsl"
#include "decal.glsl"
#include "grate.glsl"
layout(early_fragment_tests) in;
layout(location = 0) out vec4 o_color;
void main() {
    GpuInst i = G.inst.v[v_id.x]; GpuMaterial m = G.mats.v[v_id.y]; Surf s = mesh_surface(i, m, false); vec3 v = normalize(G.cam - v_wpos); if (G.tex_decal != 0u && (i.flags & IF_VIEWMODEL) == 0u) decal_over(s, gl_FragCoord.xy);
    float z = 1.0 / gl_FragCoord.w;
    if (OPEN_SKY && (i.flags & IF_FAR) != 0u) { vec3 c = far_land(s.albedo, s.n, s.ng, v_wpos, 2.0 * G.inv_res.y / G.proj_y); if (G.tex_haze != 0u) { vec4 a = air_between(gl_FragCoord.xy * G.inv_res, z, gl_FragCoord.xy * G.inv_res); c = c * a.a + a.rgb; } o_color = vec4(min(c, vec3(3000.0)), 1.0); return; }
    vec2 half_uv = half_size_uv(gl_FragCoord.xy, z, fwidth(z)); Shaded o = shade(s, v_wpos, v, i.flags, v_uv.zw, gl_FragCoord.xy, half_uv, true);
    vec3 c = o.diffuse + o.specular + s.glow;
    if (OPEN_SKY && (m.flags & MF_GRATE) != 0u) { vec3 along = normalize(v_t.xyz - s.ng * dot(s.ng, v_t.xyz)); c = grate_tone(v_uv.xy * m.uv_scale, c, cross(s.ng, along), s.ng, -v, v.y > 0.0 ? sky_picture(-v, 2.0 * G.inv_res.y / G.proj_y) : c * 0.42); }
    if (G.debug != DBG_OFF) c = debug_view(s, o, i, m, v_wpos, v_uv, motion_vector()); else if ((i.flags & IF_VIEWMODEL) == 0u) { if (G.tex_haze == 0u) c = apply_haze(c, v_wpos, o.air); else { vec4 a = air_between(gl_FragCoord.xy * G.inv_res, z, half_uv); c = c * a.a + a.rgb; } }
    o_color = vec4(min(c, vec3(3000.0)), 1.0);
}
