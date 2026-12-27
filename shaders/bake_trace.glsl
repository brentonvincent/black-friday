// Rays through the finished level for the light baker, and what light comes back from the place they hit.
#ifndef BF_BAKE_TRACE_GLSL
#define BF_BAKE_TRACE_GLSL
#extension GL_EXT_ray_query : require
#include "common.glsl"
#include "bake_shared.h"
PUSH(PushBake)
#define W p.world.w
struct Hit { float t; uint inst, sub, prim; vec2 bary; bool front; };
rayQueryEXT rq;
uvec3 corners(uint sub, uint prim) { GpuSub s = W.subs.v[sub]; uint a = s.first_index + prim * 3u; return uvec3(W.index.v[a], W.index.v[a + 1u], W.index.v[a + 2u]) + uint(s.vertex_offset); }
bool solid_candidate() {                                    // leaves, wire and nets let light through their holes
    uint inst = rayQueryGetIntersectionInstanceCustomIndexEXT(rq, false), sub = W.inst.v[inst].first_sub + rayQueryGetIntersectionGeometryIndexEXT(rq, false); GpuMaterial m = W.mats.v[W.subs.v[sub].material]; if (m.albedo == 0u) return true;
    uvec3 k = corners(sub, rayQueryGetIntersectionPrimitiveIndexEXT(rq, false)); vec2 b = rayQueryGetIntersectionBarycentricsEXT(rq, false);
    vec2 uv = W.attr.v[k.x].uv0 * (1.0 - b.x - b.y) + W.attr.v[k.y].uv0 * b.x + W.attr.v[k.z].uv0 * b.y; return TEXL(m.albedo, SMP_REPEAT, uv * m.uv_scale, 1.0).a >= m.cutoff;
}
#define WALK for (int n_ = 0; n_ < 512 && rayQueryProceedEXT(rq); n_++) if (rayQueryGetIntersectionTypeEXT(rq, false) == gl_RayQueryCandidateIntersectionTriangleEXT && solid_candidate()) rayQueryConfirmIntersectionEXT(rq);
#define SEE_ALL 3u            // instance masks: 1 = the building and big things, 2 = goods, racks and furniture that get their light from the probes
#define SEE_BIG 1u
bool blocked(vec3 o, vec3 d, float near, float far, uint what) {
    if (far <= near) return false;
    rayQueryInitializeEXT(rq, accelerationStructureEXT(uint64_t(W.tlas)), gl_RayFlagsTerminateOnFirstHitEXT, what, o, near, d, far); WALK return rayQueryGetIntersectionTypeEXT(rq, true) != gl_RayQueryCommittedIntersectionNoneEXT;
}
bool trace(vec3 o, vec3 d, float near, float far, uint what, out Hit h) {
    rayQueryInitializeEXT(rq, accelerationStructureEXT(uint64_t(W.tlas)), gl_RayFlagsNoneEXT, what, o, near, d, far); WALK if (rayQueryGetIntersectionTypeEXT(rq, true) == gl_RayQueryCommittedIntersectionNoneEXT) return false;
    h.t = rayQueryGetIntersectionTEXT(rq, true); h.inst = rayQueryGetIntersectionInstanceCustomIndexEXT(rq, true); h.sub = W.inst.v[h.inst].first_sub + rayQueryGetIntersectionGeometryIndexEXT(rq, true); h.prim = rayQueryGetIntersectionPrimitiveIndexEXT(rq, true);
    h.bary = rayQueryGetIntersectionBarycentricsEXT(rq, true); h.front = rayQueryGetIntersectionFrontFaceEXT(rq, true); return true;
}
// Random numbers: every texel walks through the same even sequence from its own starting point.
vec2 r2(uint i, vec2 start) { return fract(start + float(i) * vec2(0.7548776662466927, 0.5698402909980532)); }
vec2 seed2(uvec2 c, uint salt) { return vec2(hash_f(c, salt), hash_f(c, salt + 77u)); }
void basis(vec3 n, out vec3 a, out vec3 b) { float s = n.z >= 0.0 ? 1.0 : -1.0, k = -1.0 / (s + n.z), m = n.x * n.y * k; a = vec3(1.0 + s * n.x * n.x * k, s * m, -s * n.x); b = vec3(m, s + n.y * n.y * k, -n.y); }
vec3 inst_normal(BakeInst i, vec3 n) { return vec3(dot(cross(i.r1.xyz, i.r2.xyz), n), dot(cross(i.r2.xyz, i.r0.xyz), n), dot(cross(i.r0.xyz, i.r1.xyz), n)); }      // also right for uneven scale and mirrored things

struct Groups { vec4 g[4]; };
void add_group(inout Groups e, uint g, float v) { e.g[g >> 2][g & 3u] += v; }
float weigh(Groups e) { float s = 0.0; for (int k = 0; k < 4; k++) s += dot(e.g[k], vec4(W.weight[k * 4], W.weight[k * 4 + 1], W.weight[k * 4 + 2], W.weight[k * 4 + 3])); return s; }

// Light that one lamp sends to a point. l: towards the lamp, e: how much arrives on a surface that faces it. One point of the lamp's surface per call.
bool lamp_sample(BakeLamp L, vec3 at, vec2 u, out vec3 l, out float e, out float dist) {
    vec3 q = L.pos; e = 0.0; if (L.type == 2u) q += L.right * (L.half_w * (u.x * 2.0 - 1.0)) + L.up * (L.half_h * (u.y * 2.0 - 1.0));
    else if (L.size > 0.0) { vec3 f = normalize(at - L.pos), a, b; basis(f, a, b); float r = L.size * sqrt(u.x), t = u.y * 2.0 * PI; q += a * (r * cos(t)) + b * (r * sin(t)); }
    vec3 d = q - at; float d2 = dot(d, d); dist = sqrt(d2); l = d / max(dist, 1e-4); if (d2 >= L.radius * L.radius) return false;
    float k = L.power * sq(1.0 - sq(d2 / sq(L.radius))) / max(d2, 0.02), c = -dot(l, L.dir); if (L.type == 1u) k *= sq(sat((c - L.cos_outer) * L.cos_scale)); if (L.type == 2u) k *= c > 0.0 ? c : -c * L.over * smoothstep(0.25, 0.9, dot(d, L.dir)); e = k; return k > 1e-6;      // over: hanging lamps are open at the top, a little of their light goes to the roof
}
float lamp_gap(float dist) { return dist - min(0.30, dist * 0.25); }      // a lamp's own housing throws no shadow
float ambient(float t) { return W.ambient * smoothstep(0.0, 4.0, t); }
float sky_light(vec3 d) { return W.sky * mix(1.45, 0.78, smoothstep(0.0, 0.32, d.y)) * smoothstep(-0.05, 0.02, d.y); }      // average of sky.glsl by height

void add_sky(inout Groups e, vec3 d, float k) {             // a ray that left the level
    if (W.open == 0u) { e.g[0].x += sky_light(d) * k; return; }
    e.g[0].x += W.sky * (d.y > 0.0 ? mix(1.35, 0.85, smoothstep(0.0, 0.5, d.y)) : mix(1.05, 0.35, smoothstep(0.0, 0.35, -d.y))) * k;      // brightest at the horizon, darkest straight down in the water
    float c = max(dot(d, W.sun_to), 0.0); c *= c * c; e.g[3].z += 0.12 * c * c * k;                                                      // the glow around the sun, compared with the sun's own light: see open_air() in sky_open.glsl
}

// Light that a hit surface sends back, as irradiance x albedo (radiance x PI).
float hit_albedo(Hit h) { GpuMaterial m = W.mats.v[W.subs.v[h.sub].material]; vec3 a = m.avg_albedo * ((m.flags & MF_TINT_OFF) != 0u ? vec3(1.0) : mix(vec3(1.0), W.inst.v[h.inst].tint, (m.flags & (MF_TINT_VERTEX | MF_TINT_ALPHA)) != 0u ? 0.5 : 1.0)); return clamp(lum(a) * (1.0 - 0.4 * m.metal) + 0.05, 0.05, 0.85); }      // + what a smooth surface mirrors
Groups probe_light(vec3 at, vec3 n, vec3 rnd) {              // one of the eight probes around, picked by chance with the weights of a smooth blend: right on average and cheap
    Groups e; vec3 g = (at - W.probe_lo) / W.probe_step; vec3 top = vec3(W.probe_n[0], W.probe_n[1], W.probe_n[2]) - 1.0; uint at_ = 0u; bool ok = false;
    for (int t = 0; t < 4 && !ok; t++) { vec3 c = clamp(floor(g + fract(rnd + float(t) * vec3(0.618, 0.414, 0.732))), vec3(0.0), top); at_ = (uint(c.z) * W.probe_n[1] + uint(c.y)) * W.probe_n[0] + uint(c.x); ok = W.probe_bad.v[at_] < 250u; }
    for (uint k = 0u; k < 4u; k++) for (uint j = 0u; j < 4u; j++) { vec4 c = ok ? W.probes.v[at_ * 16u + k * 4u + j] : vec4(0.0); e.g[k][j] = max(c.x + dot(c.yzw, n), 0.0); }
    return e;
}
bool hit_light(Hit h, vec3 o, vec3 d, vec3 rnd, out Groups e) {      // false: the ray looks at the back of something solid, so it starts inside of it
    BakeInst i = W.inst.v[h.inst]; GpuMaterial m = W.mats.v[W.subs.v[h.sub].material]; if (!h.front && (m.flags & (MF_TWO_SIDED | MF_MASK)) == 0u) return false;
    uvec3 k = corners(h.sub, h.prim); vec3 b = vec3(1.0 - h.bary.x - h.bary.y, h.bary);
    if (i.lm.x > 0.0) { vec2 uv = (unpackUnorm2x16(W.attr.v[k.x].uv1) * b.x + unpackUnorm2x16(W.attr.v[k.y].uv1) * b.y + unpackUnorm2x16(W.attr.v[k.z].uv1) * b.z) * i.lm.xy + i.lm.zw; for (int j = 0; j < 4; j++) e.g[j] = TEXL(W.cur_tex[j], SMP_CLAMP, uv, 0.0); }
    else { vec3 n = normalize(inst_normal(i, oct_decode(unpackSnorm2x16(W.nt.v[k.x].x)) * b.x + oct_decode(unpackSnorm2x16(W.nt.v[k.y].x)) * b.y + oct_decode(unpackSnorm2x16(W.nt.v[k.z].x)) * b.z)); if (dot(n, d) > 0.0) n = -n; e = probe_light(o + d * h.t + n * 0.25, n, rnd); }
    if (W.open != 0u) {                                     // is this place in the sun?
        vec3 n = normalize(inst_normal(i, oct_decode(unpackSnorm2x16(W.nt.v[k.x].x)) * b.x + oct_decode(unpackSnorm2x16(W.nt.v[k.y].x)) * b.y + oct_decode(unpackSnorm2x16(W.nt.v[k.z].x)) * b.z)); if (dot(n, d) > 0.0) n = -n;
        float c = dot(n, W.sun_to); if (c > 0.0 && !blocked(o + d * h.t + n * 0.01, W.sun_to, 0.0, 300.0, SEE_ALL)) e.g[3].z += c;
    }
    float a = hit_albedo(h); for (int j = 0; j < 4; j++) e.g[j] = min(e.g[j], vec4(8.0)) * a; return true;
}
#endif
