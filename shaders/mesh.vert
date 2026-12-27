#version 460
// One vertex shader for the prepass, the color pass and see-through things. Vertices are pulled from the geometry pool; skinned ones were written there by skin.comp.
#include "common.glsl"
PUSH(PushDraw)
layout(location = 0) out vec3 o_wpos; layout(location = 1) out vec3 o_n; layout(location = 2) out vec4 o_t; layout(location = 3) out vec4 o_uv; layout(location = 4) out vec4 o_col; layout(location = 5) out vec3 o_prev; layout(location = 6) flat out uvec2 o_id;
invariant gl_Position;
void main() {
    GpuDraw d; if (p.inst == NONE) d = G.draws.v[gl_InstanceIndex]; else { d.inst = p.inst; d.material = p.material; }
    GpuInst i = G.inst.v[d.inst]; uint vi = uint(gl_VertexIndex); vec3 lp = G.pos.v[vi]; uvec2 nt = G.nt.v[vi]; GpuAttr a = G.attr.v[uint(int(vi) - i.skin_delta)];
    vec3 w = xf_point(i.r0, i.r1, i.r2, lp); vec4 col = unpackUnorm4x8(a.color);
    vec3 s2 = vec3(dot(vec3(i.r0.x, i.r1.x, i.r2.x), vec3(i.r0.x, i.r1.x, i.r2.x)), dot(vec3(i.r0.y, i.r1.y, i.r2.y), vec3(i.r0.y, i.r1.y, i.r2.y)), dot(vec3(i.r0.z, i.r1.z, i.r2.z), vec3(i.r0.z, i.r1.z, i.r2.z)));
    o_n = normalize(xf_dir(i.r0, i.r1, i.r2, oct_decode(unpackSnorm2x16(nt.x)) / max(s2, vec3(1e-12))));      // right for rotation + non-uniform scale
    o_t = vec4(normalize(xf_dir(i.r0, i.r1, i.r2, oct_decode(unpackSnorm2x16(nt.y)))), (col.a >= 0.5 ? 1.0 : -1.0) * ((i.flags & IF_MIRRORED) != 0u ? -1.0 : 1.0));
    o_wpos = w; o_uv = vec4(a.uv0, unpackUnorm2x16(a.uv1) * i.lm.xy + i.lm.zw); o_col = col; o_id = uvec2(d.inst, d.material);
    vec3 pw = w; if (i.prev != NONE) { vec3 pl = i.skin_delta != 0 ? G.prev_pos.v[vi - G.skin_base] : lp; GpuXf x = G.prev_xf.v[i.prev]; pw = xf_point(x.r0, x.r1, x.r2, pl); }
    bool vm = (i.flags & IF_VIEWMODEL) != 0u; vec4 pc = (vm ? G.vm_prev_vp_nj : G.prev_vp_nj) * vec4(pw, 1.0); o_prev = pc.xyw;
    gl_Position = (vm ? G.vm_vp : G.vp) * vec4(w, 1.0);
}
