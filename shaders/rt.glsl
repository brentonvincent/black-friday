// Rays through the level while playing. Two structures: the building with everything that stands still, and the things that move.
#ifndef BF_RT_GLSL
#define BF_RT_GLSL
#extension GL_EXT_ray_query : require
#include "rt_shared.h"
PUSH(PushRt)
#define W p.world.w
struct Hit { float t; uint inst, sub, prim; vec2 bary; bool moving, front; };      // inst: number in G.inst, or in W.things when moving
rayQueryEXT rq;
GpuInst hit_inst(uint inst, bool moving) { if (moving) return W.things.v[inst]; return G.inst.v[inst]; }
uvec3 hit_corners(uint sub, uint prim) { GpuSub s = G.subs.v[sub]; uint a = s.first_index + prim * 3u; return uvec3(W.index.v[a], W.index.v[a + 1u], W.index.v[a + 2u]) + uint(s.vertex_offset); }      // of the mesh at rest; add GpuInst::skin_delta for the place of a corner of a body
bool rt_solid(bool moving) {                                // things with holes (wire, leaves, nets), and moving things that hide some of their parts
    uint sub = rayQueryGetIntersectionInstanceShaderBindingTableRecordOffsetEXT(rq, false) + rayQueryGetIntersectionGeometryIndexEXT(rq, false); GpuSub s = G.subs.v[sub]; GpuMaterial m = G.mats.v[s.material];
    if (moving) { uint k = rayQueryGetIntersectionInstanceCustomIndexEXT(rq, false), bits = s.mask_bit < 32u ? W.things.v[k].sub_mask_lo : W.things.v[k].sub_mask_hi; if ((bits >> (s.mask_bit & 31u) & 1u) == 0u) return false; }
    if ((m.flags & MF_MASK) == 0u || m.albedo == 0u) return true;
    uvec3 k = hit_corners(sub, rayQueryGetIntersectionPrimitiveIndexEXT(rq, false)); vec2 b = rayQueryGetIntersectionBarycentricsEXT(rq, false);
    vec2 uv = G.attr.v[k.x].uv0 * (1.0 - b.x - b.y) + G.attr.v[k.y].uv0 * b.x + G.attr.v[k.z].uv0 * b.y; return TEXL(m.albedo, SMP_REPEAT_LINEAR, uv * m.uv_scale, 1.0).a >= m.cutoff;
}
#define RT_WALK(moving_) for (int n_ = 0; n_ < 64 && rayQueryProceedEXT(rq); n_++) if (rayQueryGetIntersectionTypeEXT(rq, false) == gl_RayQueryCandidateIntersectionTriangleEXT && rt_solid(moving_)) rayQueryConfirmIntersectionEXT(rq);
bool rt_trace(bool moving, vec3 o, vec3 d, float near, float far, uint mask, inout Hit h) {      // the closest thing; h stays as it is when there is none
    rayQueryInitializeEXT(rq, accelerationStructureEXT(uint64_t(moving ? W.moving : W.still)), gl_RayFlagsNoneEXT, mask, o, near, d, far); RT_WALK(moving) if (rayQueryGetIntersectionTypeEXT(rq, true) == gl_RayQueryCommittedIntersectionNoneEXT) return false;
    h.t = rayQueryGetIntersectionTEXT(rq, true); h.inst = rayQueryGetIntersectionInstanceCustomIndexEXT(rq, true); h.sub = rayQueryGetIntersectionInstanceShaderBindingTableRecordOffsetEXT(rq, true) + rayQueryGetIntersectionGeometryIndexEXT(rq, true); h.prim = rayQueryGetIntersectionPrimitiveIndexEXT(rq, true);
    h.bary = rayQueryGetIntersectionBarycentricsEXT(rq, true); h.front = rayQueryGetIntersectionFrontFaceEXT(rq, true); h.moving = moving; return true;
}
bool rt_blocked(bool moving, vec3 o, vec3 d, float near, float far, uint mask) {
    rayQueryInitializeEXT(rq, accelerationStructureEXT(uint64_t(moving ? W.moving : W.still)), gl_RayFlagsTerminateOnFirstHitEXT, mask, o, near, d, far); RT_WALK(moving) return rayQueryGetIntersectionTypeEXT(rq, true) != gl_RayQueryCommittedIntersectionNoneEXT;
}
#endif
