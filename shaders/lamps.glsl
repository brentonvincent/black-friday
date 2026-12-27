// Lamps of the map in the shading pass. Their diffuse light is baked (lightmap, probes); here they add highlights on everything that is smooth enough.
// lamp_tiles.comp picks the few lamps that matter for each 8 x 8 pixel tile with the same rules that lamp_hit() uses to fade them out.
#ifndef BF_LAMPS_GLSL
#define BF_LAMPS_GLSL
struct Lamp { vec3 pos, color, dir, right; float radius, mirror, half_w, half_h, cos_outer, cos_scale; uint flags; };
Lamp lamp_unpack(GpuLamp g) {
    Lamp L; L.pos = g.pos; L.color = vec3(g.color & 511u, g.color >> 9 & 511u, g.color >> 18 & 511u) * exp2(float(g.color >> 27) - 24.0); L.dir = oct_decode(unpackSnorm2x16(g.dir)); vec2 e = unpackHalf2x16(g.size); L.half_w = e.x; L.half_h = e.y;
    L.flags = g.misc >> 24; L.mirror = float(g.misc >> 16 & 255u) / 255.0; L.radius = unpackHalf2x16(g.misc).x; L.right = vec3(0.0); L.cos_outer = -1.0; L.cos_scale = 1.0; if ((L.flags & LF_RECT) != 0u) L.right = oct_decode(unpackSnorm2x16(g.right)); else if ((L.flags & LF_SPOT) != 0u) { vec2 c = unpackHalf2x16(g.right); L.cos_outer = c.x; L.cos_scale = c.y; }
    return L;
}
uint cluster_index(vec3 wpos) {
    vec4 h = G.vp * vec4(wpos, 1.0); vec2 uv = clamp(h.xy / max(h.w, 1e-3) * 0.5 + 0.5, 0.0, 0.9999); float z = max(h.w, 0.0);
    float s = z <= CLUSTER_NEAR ? 0.0 : 1.0 + log(z / CLUSTER_NEAR) * (float(CLUSTER_Z - 1) / log(CLUSTER_FAR / CLUSTER_NEAR)); uvec3 c = uvec3(uv * vec2(CLUSTER_X, CLUSTER_Y), min(s, float(CLUSTER_Z - 1)));
    return (c.z * CLUSTER_Y + c.y) * CLUSTER_X + c.x;
}
float reach_window(float d2, float radius) { return d2 < radius * radius ? sq(1.0 - sq(d2 / sq(radius))) : 0.0; }
// A highlight fades to about 1 % of its middle where the lamp stands this far (tangent) beside the mirror direction, depending on roughness.
float lamp_reach(float a) { return min(6.0 * (a + 0.015) / max(1.0 - 9.0 * sq(a + 0.015), 0.1), 2.0); }
float lamp_range(float a) { return mix(MIRROR_RANGE, 42.0, smoothstep(0.015, 0.09, a)); }      // only smooth floors show the far end of the store, duller ones blur it away
float lamp_level(float up, float y) { return smoothstep(0.8, 0.95, up) * smoothstep(FLOOR_TOP, FLOOR_TOP - 0.2, y - G.floor_y) * step(-3.0, y - G.floor_y); }      // far lamps belong to level surfaces near the floor only, not to the floors below it
float lamp_strength(float rough) { return smoothstep(0.68, 0.52, rough); }                       // rough things show no separate highlight for every lamp of the store: the main direction of the baked light is enough for them
// Far lamps show in polished floors as an upright streak around rf, the direction in which a level floor mirrors the view.
float lamp_streak(vec3 rf, vec3 l, float dist, float range) { return smoothstep(MIRROR_COS, MIRROR_COS + 0.06, dot(rf, l)) * smoothstep(MIRROR_SIDE, MIRROR_SIDE * 0.5, abs(l.x * rf.z - l.z * rf.x) / max(length(rf.xz), 0.2)) * smoothstep(range, range * 0.65, dist); }
// Which share of a bright lamp at this distance shows in the mirror image. mean, spread: of sqrt(distance / REFL_RANGE) of the things that the rays around a pixel have met (tex_refl_info.gb). Chebyshev's rule is exact when some rays
// end at something near and all others come as far as the lamp; its lowest quarter is cut off, because it is too generous when things stand one behind the other. At REFL_RANGE the scale ends: such rays come as far as any lamp.
vec4 lamp_seen(vec4 mean, vec4 spread, float dist) { vec4 d = max(sqrt(min(dist / REFL_RANGE, 1.0)) * 0.95 - mean, vec4(0.0)), v = spread * spread + 4e-5; return clamp((v / (v + d * d) - 0.25) / 0.75, 0.0, 1.0); }
float lamp_emission(Lamp L, vec3 l) { float k = 1.0; if ((L.flags & LF_SPOT) != 0u) k = sq(sat((dot(-l, L.dir) - L.cos_outer) * L.cos_scale)); if ((L.flags & LF_RECT) != 0u) k = sat(dot(-l, L.dir)); return k; }
// How much of the lamp arrives here (0 = nothing), including the fade towards the edge of its highlight.
float lamp_arrives(Lamp L, vec3 d, float dist, vec3 r, vec3 rf, float reach, float range, float level) {
    vec3 l = d / dist; float d2 = dist * dist, win = reach_window(d2, L.radius); if (L.mirror * level > 0.0) win = max(win, L.mirror * level * lamp_streak(rf, l, dist, range)); if (win <= 0.0) return 0.0;
    float c = max(dot(r, d), 0.0), size = max(L.half_w, L.half_h), side = c * reach + size * 1.5; return win * smoothstep(1.0, 0.7, sqrt(max(d2 - c * c, 0.0)) / max(side, 1e-3)) * lamp_emission(L, l) / max(d2, 0.01 + size * size * 0.25);
}
#endif
