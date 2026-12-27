// Shadows that people, dogs and carts throw in the light of the store's lamps. That light is baked and knows nothing of them, so this pass finds out how much of it they take away.
// One lamp per pixel, picked by chance with the weight it has at this place, then one look at one point of it: soft edges and many overlapping shadows cost the same as one. contact_filter.comp smooths the result.
// Result: sqrt(lost irradiance / 4), in the units of the lightmap. shade() takes it off the baked light.
// Whoever includes this says what "in the way" means: with rays (rt_contact.comp) or with balls and boxes in place of the bodies (contact.comp):
//   bool moving_between(vec3 o, vec3 d, float far, uint who, vec3 rnd, out float t)    a moving thing within `far` meters; t = how far away
//   bool level_between(vec3 o, vec3 d, float far)                             something of the level in front of the lamp: then there was no light to take away
#include "lamps.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
float lost_light(ivec2 c, vec3 w, vec3 n, float z, uint who) {
    uint block = cluster_index(w), moving = min(G.moving_lights, uint(MAX_LIGHTS)), words = min((G.light_count + 31u) >> 5, uint(LIGHT_WORDS)), pick = NONE; vec3 x = ray_noise(c); float sum = 0.0, u = x.z;
    for (uint k = moving >> 5; k < words; k++) {
        uint bits = G.clusters.v[block].mask[k]; if (k == moving >> 5) bits &= ~((1u << (moving & 31u)) - 1u);
        while (bits != 0u) {
            uint i = k * 32u + uint(findLSB(bits)) - moving; bits &= bits - 1u; GpuLamp q = G.lamps.v[i]; vec3 e = q.pos - w; float d2 = dot(e, e), r = unpackHalf2x16(q.misc).x, nl = dot(n, e); if (nl <= 0.0 || d2 >= r * r) continue;
            Lamp L = lamp_unpack(q); float dist = sqrt(d2), p = lum(L.color) * reach_window(d2, r) * lamp_emission(L, e / dist) * nl / (dist * max(d2, 0.05)); if (p <= 0.0) continue;
            sum += p; if (u * sum < p) { pick = i; u = u * sum / p; } else u = (u * sum - p) / max(sum - p, 1e-9);      // the same random number serves the whole list
        }
    }
    if (pick == NONE || sum < 0.004) return 0.0;
    Lamp L = lamp_unpack(G.lamps.v[pick]); vec3 to = L.pos - w; if ((L.flags & LF_RECT) != 0u) to += L.right * (L.half_w * (x.x * 2.0 - 1.0)) + cross(L.dir, L.right) * (L.half_h * (x.y * 2.0 - 1.0)); else { vec2 s = L.half_w * sqrt(x.x) * vec2(cos(x.y * 6.2832), sin(x.y * 6.2832)); vec3 f = normalize(to), a = normalize(abs(f.y) < 0.9 ? cross(vec3(0, 1, 0), f) : vec3(1, 0, 0)); to += a * s.x + cross(f, a) * s.y; }
    float dist = length(to), t; vec3 d = to / dist, o = w + n * (0.012 + 0.002 * z); if (dot(d, n) <= 0.0) return 0.0;
    if (!moving_between(o, d, min(dist - 0.1, SHADOW_REACH), who, x, t)) return 0.0;
    if (level_between(o, d, dist - min(0.35, dist * 0.25))) return 0.0;
    return sum * store_light(w) * smoothstep(SHADOW_REACH, SHADOW_REACH * 0.45, t);
}
void main() {
    ivec2 c = ivec2(gl_GlobalInvocationID.xy); if (any(greaterThanEqual(vec2(c), p.size))) return;
    ivec2 full = HALF_TO_FULL(c); float d = FETCH(G.tex_depth, full).r, lost = 0.0;
    if (d > 0.0 && !depth_is_vm(d)) {
        vec3 w = WORLD_FROM_DEPTH((vec2(full) + 0.5) * G.inv_res, d); ivec2 q = ivec2(floor(w.xz - W.cell_lo));
        if (all(greaterThanEqual(q, ivec2(0))) && all(lessThan(q, ivec2(CELLS)))) { uint who = W.cells.v[q.y * CELLS + q.x]; if (who != 0xffffffffu) lost = lost_light(c, w, unpack_normal(FETCH(G.tex_nr, full)), LINEAR_Z(d), who); }
    }
    imageStore(i2d[p.dst], c, vec4(sqrt(min(lost, 4.0) * 0.25)));
}
