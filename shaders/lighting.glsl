// All light arriving at a surface: baked lightmaps, probe volume, clustered lamps, flashlight shadows, reflections, haze.
// Units: radiance out of the shader is linear; a white wall under irradiance E looks E / PI bright. Lamp intensity is W/sr: E = intensity * cos / distance^2.
#ifndef BF_LIGHTING_GLSL
#define BF_LIGHTING_GLSL
#include "sky.glsl"
#include "black.glsl"
#include "lamps.glsl"
#include "haze.glsl"
#include "sun.glsl"

// ---- probe volume. Per color channel: irradiance E(n) = c.x + dot(c.yzw, n), already multiplied by the light groups -------------
struct Probe { vec4 r, g, b; };
// A wall between two probes must not mix what is on its two sides, or the lamps outside light up the room behind it. grid_walls() in map.cpp notes for every cell and axis where a wall
// runs through it. Then only the probes on this side of the wall count. The image holds the walls across x, y and z one behind the other: r = how much of the cell is closed, g = where the wall stands.
// The card blends r and g between neighbouring cells, so next to a door the light changes gradually and not at the border of a cell; along the wall's own axis the lookup stays in its cell.
vec3 probe_uvw(vec3 wpos) {
    vec3 n = G.probe_n, g = clamp((wpos - G.probe_lo) * G.probe_scale, vec3(0.0), max(n - 1.001, vec3(0.0))), c = floor(g), f = g - c, r;
    for (int a = 0; a < 3; a++) {
        vec3 q = g; q[a] = c[a] + 0.5; vec2 w = TEX3(G.tex_probe_walls, SMP_CLAMP, vec3(q.xy, clamp(q.z, 0.5, n.z - 0.5) + float(a) * n.z) / vec3(n.xy, 3.0 * n.z)).rg;
        float soft = max(min(min(w.g, 1.0 - w.g), 0.4) * sat(2.0 - 2.0 * w.r), 1e-3); r[a] = mix(f[a], smoothstep(w.g - soft, w.g + soft, f[a]), w.r);      // where somebody can walk through the wall's plane (a door), one side turns into the other gradually
    }
    return (c + r + 0.5) / n;
}
Probe probe_at(vec3 wpos) {
    vec3 uvw = probe_uvw(wpos); Probe q;
    q.r = TEX3(G.tex_probe_r, SMP_CLAMP, uvw); q.g = TEX3(G.tex_probe_g, SMP_CLAMP, uvw); q.b = TEX3(G.tex_probe_b, SMP_CLAMP, uvw); return q;
}
float sh_irradiance(vec4 c, vec3 n) {                       // non-linear L1 fit: keeps contrast between the lit and the dark side without going negative
    float r1 = length(c.yzw) * 0.5; if (r1 < 1e-6 || c.x <= 0.0) return max(c.x, 0.0);
    float k = min(r1 / c.x, 1.0), q = 0.5 * (1.0 + dot(c.yzw, n) / (2.0 * r1)), pw = 1.0 + 2.0 * k, a = (1.0 - k) / (1.0 + k); return c.x * (a + (1.0 - a) * (pw + 1.0) * pow(max(q, 0.0), pw));
}
vec3 probe_irradiance(Probe q, vec3 n) { return vec3(sh_irradiance(q.r, n), sh_irradiance(q.g, n), sh_irradiance(q.b, n)); }
vec4 probe_main_light(Probe q) { vec3 d = q.r.yzw * 0.35 + q.g.yzw * 0.5 + q.b.yzw * 0.15; float l = length(d); return vec4(l > 1e-6 ? d / l : vec3(0, 1, 0), l); }     // strongest direction, and how strong

// ---- lightmap ---------------------------------------------------------------------------------------------------------------------
struct Baked { vec3 e; vec3 dir; float focus; };             // irradiance on the bumpy surface; main direction; 0 = from everywhere, 1 = one lamp
vec3 thin_light(vec2 uv, uint iflags) {                     // of a BLT3 file: only the layers this thing has light in, and only those that shine
    vec3 e = vec3(0.0); for (uint want = iflags >> IF_LAYERS_SHIFT & G.light_layers; want != 0u; want &= want - 1u) { int k = findLSB(want); vec2 q = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, k)).rg; q *= q; e += G.light_a[k].rgb * q.x + G.light_b[k].rgb * q.y; }
    return e * 4.0;
}
Baked lightmap_at(vec2 uv, vec3 n, vec3 ng, uint iflags) {
    Baked b; if (THIN_LIGHT) { vec4 w = TEXL(G.tex_light_way, SMP_CLAMP, uv, 0.0); vec3 v = w.xyz * 2.0 - 1.0; float len = length(v); b.dir = len > 0.05 ? v / len : ng; b.focus = len > 0.05 ? w.a : 0.0; b.e = thin_light(uv, iflags) * clamp(1.0 - b.focus + b.focus * sat(dot(n, b.dir)) / max(dot(ng, b.dir), 0.12), 0.0, 3.0); return b; }
    vec4 g0 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 0)), g1 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 1)), g2 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 2)), g3 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 3)), d = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 4));
    g0 *= g0; g1 *= g1; g2 *= g2; g3 *= g3;
    b.e = 4.0 * vec3(dot(g0, G.group_r[0]) + dot(g1, G.group_r[1]) + dot(g2, G.group_r[2]) + dot(g3, G.group_r[3]), dot(g0, G.group_g[0]) + dot(g1, G.group_g[1]) + dot(g2, G.group_g[2]) + dot(g3, G.group_g[3]), dot(g0, G.group_b[0]) + dot(g1, G.group_b[1]) + dot(g2, G.group_b[2]) + dot(g3, G.group_b[3]));
    vec3 dv = d.xyz * 2.0 - 1.0; float l = length(dv); b.dir = l > 0.05 ? dv / l : ng; b.focus = l > 0.05 ? d.a : 0.0;
    b.e *= clamp(1.0 - b.focus + b.focus * sat(dot(n, b.dir)) / max(dot(ng, b.dir), 0.12), 0.0, 3.0); return b;
}

vec3 lightmap_flat(vec2 uv, uint iflags) {                  // only how much light arrives, for places that are seen in a reflection
    if (THIN_LIGHT) return thin_light(uv, iflags);
    vec4 g0 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 0)), g1 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 1)), g2 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 2)), g3 = TEXA(G.tex_lightmap, SMP_CLAMP, vec3(uv, 3)); g0 *= g0; g1 *= g1; g2 *= g2; g3 *= g3;
    return 4.0 * vec3(dot(g0, G.group_r[0]) + dot(g1, G.group_r[1]) + dot(g2, G.group_r[2]) + dot(g3, G.group_r[3]), dot(g0, G.group_g[0]) + dot(g1, G.group_g[1]) + dot(g2, G.group_g[2]) + dot(g3, G.group_g[3]), dot(g0, G.group_b[0]) + dot(g1, G.group_b[1]) + dot(g2, G.group_b[2]) + dot(g3, G.group_b[3]));
}

// ---- flashlight shadows: soft edges that widen with distance from the thing that casts them ---------------------------------------------
float shadow_at(int k, vec3 wpos, vec3 ng, vec3 l, vec2 px) {
    vec4 h0 = G.shadow_vp[k] * vec4(wpos, 1.0); float texel = G.shadow_texel * h0.w;                  // size of one shadow pixel at this distance (m, for a cone about 53 degrees wide)
    vec4 h = G.shadow_vp[k] * vec4(wpos + ng * texel * (1.2 + 2.5 * (1.0 - sat(dot(ng, l)))), 1.0); if (h.w <= 0.0) return 1.0;
    vec3 q = vec3(h.xy / h.w * 0.5 + 0.5, h.z / h.w); float size = float(textureSize(t2da[G.tex_shadow], 0).x), rot = ign(px, G.frame) * 2.0 * PI; vec2 cs = vec2(cos(rot), sin(rot)); mat2 rm = mat2(cs.x, cs.y, -cs.y, cs.x);
    float r = 1.6 / size;
    if (G.shadow_soft > 0.0) {                              // blocker search
        float sum = 0.0, cnt = 0.0; for (int i = 0; i < 6; i++) { float a = float(i) * 2.399963, rr = sqrt((float(i) + 0.5) / 6.0); vec2 o = rm * vec2(cos(a), sin(a)) * rr * G.shadow_soft * 2.2 / size; float d = textureLod(sampler2DArray(t2da[G.tex_shadow], smp[SMP_POINT]), vec3(q.xy + o, k), 0.0).r; if (d > q.z * 1.004) { sum += d; cnt += 1.0; } }
        if (cnt < 0.5) return 1.0;
        float blocker = sum / cnt; r = clamp((blocker / max(q.z, 1e-6) - 1.0) * G.shadow_soft, 1.4, G.shadow_soft * 2.2) / size;       // reversed Z: depth ~ 1 / distance
    }
    const int N = 10; float lit = 0.0; for (int i = 0; i < N; i++) { float a = float(i) * 2.399963, rr = sqrt((float(i) + 0.5) / float(N)); vec2 o = rm * vec2(cos(a), sin(a)) * rr * r; lit += texture(sampler2DArrayShadow(t2da[G.tex_shadow], smp_cmp[SMP_SHADOW]), vec4(q.xy + o, k, q.z)); }
    return lit / float(N);
}
float beam_pattern(float c, float cos_outer) {              // what a real LED torch throws: hot spot, even spill, a faint ring at the edge
    float r = sqrt(max(1.0 - c * c, 0.0) / max(1.0 - cos_outer * cos_outer, 1e-4)); return (0.24 + 0.76 * smoothstep(0.46, 0.08, r) + 0.07 * smoothstep(0.09, 0.0, abs(r - 0.86))) * smoothstep(1.0, 0.93, r);
}

// ---- one light ---------------------------------------------------------------------------------------------------------------------
struct LightHit { vec3 l; vec3 e; vec3 spec_l; float widen, dist, spread; };     // direction, light arriving (without n.l), direction for the highlight, how much the lamp's size blurs it, distance, what is left of the highlight when a long lamp spreads it over its length
// Point of the lamp that is closest to the mirror direction, and how much the lamp's size blurs the highlight.
// On a floor a highlight is drawn out towards the viewer, 1 / nv times as long as it is wide. "Closest" has to be measured with that, or a lamp shows a cross: long streaks at its corners only. shade() sets the two directions across the
// mirror direction for it, side: sideways, deep: towards the viewer, shortened by nv. Both zero: measured plainly.
vec3 mirror_side = vec3(0.0), mirror_deep = vec3(0.0);
void shape_rect(vec3 dir, vec3 right, float hw, float hh, vec3 d, float dist, vec3 r, float a, inout LightHit h) {
    vec3 up = cross(dir, right); float dn = dot(r, dir); vec3 q3; if (dn < -1e-3) q3 = r * (dot(d, dir) / dn) - d; else q3 = r * dist - d;
    vec2 q = vec2(dot(q3, right), dot(q3, up)), half_ = vec2(hw, hh), c = clamp(q, -half_, half_);
    if (c != q) {
        vec2 x = vec2(dot(right, mirror_side), dot(right, mirror_deep)), y = vec2(dot(up, mirror_side), dot(up, mirror_deep)); float A = dot(x, x), B = dot(x, y), C = dot(y, y);
        if (min(A, C) > 1e-6) { vec2 p1 = vec2(c.x, clamp(q.y - B / C * (c.x - q.x), -hh, hh)), p2 = vec2(clamp(q.x - B / A * (c.y - q.y), -hw, hw), c.y), u1 = p1 - q, u2 = p2 - q;
            c = A * u1.x * u1.x + 2.0 * B * u1.x * u1.y + C * u1.y * u1.y < A * u2.x * u2.x + 2.0 * B * u2.x * u2.y + C * u2.y * u2.y ? p1 : p2; }
    }
    h.spec_l = normalize(d + right * c.x + up * c.y); h.widen = sat(a + min(hw, hh) / (2.0 * dist)); h.spread = h.widen / (a + max(hw, hh) / (2.0 * dist));
}
void shape_ball(float size, vec3 d, float dist, vec3 r, float a, inout LightHit h) { vec3 c2r = dot(d, r) * r - d; h.spec_l = normalize(d + c2r * sat(size / max(length(c2r), 1e-4))); h.widen = sat(a + size / (2.0 * dist)); h.spread = 1.0; }
float light_cone(GpuLight L, vec3 l) {                      // how much of the lamp's light leaves in this direction
    float k = 1.0; if ((L.flags & LF_SPOT) != 0u) { float c = dot(-l, L.dir); k = sq(sat((c - L.cos_outer) * L.cos_scale)); if ((L.flags & LF_COOKIE) != 0u) k *= beam_pattern(c, L.cos_outer); }
    if ((L.flags & LF_RECT) != 0u) k *= sat(dot(-l, L.dir)); return k;
}
// Two rules for a lamp in the hand (LF_SOFT_NEAR). It shines at most as bright as the eye bears at the moment: in a blackout the pupils are wide open, and at full strength everything in the beam would burn out to white. The outer beam keeps its strength; only where white walls all around throw the light back (then the pupils have closed) all of it is a little weaker.
float bearable(vec3 e) { float x = lum(e) * G.exposure.e.value / 9.0; return pow(1.0 + x * x * x, -1.0 / 3.0) * clamp(pow(G.exposure.e.value / 2.6, 0.38), 0.6, 1.0); }
// And it sits right beside the eye, so every satin surface that faces you mirrors it, as strong as the ink on a poster. That pale veil is taken down; sharp glints and metal keep everything.
float hand_veil(Surf s) { return 1.0 - 0.65 * smoothstep(0.2, 0.4, s.rough) * (1.0 - s.metal); }
bool light_hit(GpuLight L, vec3 wpos, vec3 r, float a, out LightHit h) {
    vec3 d = L.pos - wpos; float d2 = dot(d, d), dist = sqrt(d2); h.l = d / dist; h.dist = dist; bool soft = (L.flags & LF_SOFT_NEAR) != 0u; float att = reach_window(d2, L.radius) * (soft ? 1.62 / (d2 + 200.0) : 1.0 / max(d2, 0.01 + sq(L.source_radius))); if (att <= 0.0) return false;      // soft: a lamp in the hand, nearly even up to 12 m, so that nobody close by turns white and a small white room does not glare (measured with tests/scripts/tour.sh)
    att *= light_cone(L, h.l); if (att * max3(L.color) < 1e-5) return false; h.e = L.color * att; if (soft) h.e *= bearable(h.e); if ((L.flags & LF_RECT) != 0u) shape_rect(L.dir, L.right, L.half_w, L.half_h, d, dist, r, a, h); else shape_ball(L.source_radius, d, dist, r, a, h); return true;
}
bool lamp_hit(Lamp L, vec3 wpos, vec3 r, vec3 rf, float reach, float range, float level, float a, out LightHit h) {
    vec3 d = L.pos - wpos; float dist = max(length(d), 1e-3), att = lamp_arrives(L, d, dist, r, rf, reach, range, level); h.l = d / dist; h.dist = dist; if (att * max3(L.color) < 1e-5) return false;
    h.e = L.color * att; if ((L.flags & LF_RECT) != 0u) shape_rect(L.dir, L.right, L.half_w, L.half_h, d, dist, r, a, h); else shape_ball(L.half_w, d, dist, r, a, h); return true;
}

// Light that the bright patches in the beams of torches throw back (rt_bounce.comp), as irradiance on a surface that faces n. round: 0 = only what is in front of the surface, 1 = from everywhere (sleeves and gun right before the eye, they get light from all of the lit place).
#define GLOW 2.0                        // the light goes on from wall to wall: about twice what comes back at the first time
#define GLOW_ROOM 0.5                   // share of it that has gone around and comes from all sides: what the beam does not reach is dark, but never a black hole beside a bright shelf. A wide patch means a wide room, where it gets lost
#define HAND_SEEN 0.70                  // irradiance x exposure that your own arms and gun always get
#define GLOW_HAND 6.0                   // from the beam of your own torch your arms and gun get more than they would in truth, or they would be a black hole in the middle of the picture. From the beam of somebody else as much as everything else, or he paints them white
vec4 bounce_seen(vec3 uvw) { return G.bounce_count == 0u || G.tex_bounce_seen == 0u ? vec4(1.0) : TEX3(G.tex_bounce_seen, SMP_CLAMP, uvw); }      // which share of every patch can be seen from here. uvw: from probe_uvw(), which knows the walls
// Light on a surface that faces n, and what comes from the side of r (for the mirror image of dull things). round: 1 = the thing takes light from all sides, like a sleeve. own: how many times the beam of your own torch counts.
void torch_bounce(vec3 w, vec3 n, vec3 r, float round, float own, vec4 seen, out vec3 on, out vec3 mirror) {
    on = mirror = vec3(0.0); for (uint i = 0u; i < min(G.bounce_count, 2u * uint(MAX_SHADOWS)); i++) {      // two for every torch, the near and the far end of its beam
        float see = seen[i >> 1]; if (see < 0.004) continue;
        vec3 d = G.bounce.v[i].pos - w; float d2 = dot(d, d) + 1e-4, much = reach_window(d2, 26.0) * see; if (much <= 0.0) continue;
        d *= inversesqrt(d2); float spread = G.bounce.v[i].spread, there = much / (d2 + spread) * mix(0.25, max(-dot(d, G.bounce.v[i].n), 0.0), G.bounce.v[i].even), room = much * GLOW_ROOM / (d2 + 3.0 + 3.0 * spread); vec3 f = G.bounce.v[i].flux * (GLOW / PI); if (own != 1.0 && distance(G.bounce.v[i].torch, G.cam) < 1.2) f *= own;
        on += f * (there * mix(sat(dot(d, n) * 0.85 + 0.15), 0.5, round) + room); mirror += f * (there * mix(sat(dot(d, r) * 0.85 + 0.15), 0.5, 0.3) + room);
    }
}

// ---- everything together ----------------------------------------------------------------------------------------------------------------
vec3 light_highlight(Surf s, vec3 v, float nv, float nl, float nls, float a, float ca, vec3 f0, vec3 ms, float base_keep, LightHit h) {
    vec3 hv = normalize(v + h.spec_l); float nh = sat(dot(s.n, hv)), vh = sat(dot(v, hv)); vec3 sp = d_ggx(nh, h.widen) * sq(a / h.widen) * v_smith(nv, nls, h.widen) * f_schlick(f0, vh) * ms * nls * base_keep;
    if (s.coat > 0.0) { float cw = sat(ca + h.widen - a), cl = sat(dot(s.ng, h.spec_l)); sp += d_ggx(sat(dot(s.ng, hv)), cw) * sq(ca / cw) * v_smith(nv, cl, cw) * s.coat * f_schlick(0.04, vh) * cl; }
    if (s.sheen > 0.0) sp += s.sheen * d_charlie(nh, max(s.rough, 0.3)) * v_cloth(nv, nl) * nl * mix(vec3(0.6), s.albedo * 3.0, 0.5);
    return min(sp * h.spread, vec3(24.0));
}
// Where to read the half-size images for this pixel. Next to an edge in depth the four nearest half-size pixels belong to different things: then only the one that is on our own surface counts.
vec2 half_size_uv(vec2 px, float z, float slope) {
    vec2 size = vec2(textureSize(t2d[G.tex_half_z], 0)), h = clamp((px - 0.5 - vec2(HALF_SHIFT)) * 0.5, vec2(0.0), size - 1.0), uv = (h + 0.5) / size; vec4 d = abs(textureGather(sampler2D(t2d[G.tex_half_z], smp[SMP_POINT]), uv) - z);
    if (max(max(d.x, d.y), max(d.z, d.w)) < 0.03 * z + 0.02 + slope * 3.0) return uv;
    float m = min(min(d.x, d.y), min(d.z, d.w)); vec2 b = floor(h) + 0.5; return (b + (m == d.w ? vec2(0, 0) : m == d.z ? vec2(1, 0) : m == d.x ? vec2(0, 1) : vec2(1, 1))) / size;
}
struct Shaded { vec3 diffuse, specular; float lights; vec3 air; };
Shaded shade(Surf s, vec3 wpos, vec3 v, uint iflags, vec2 lm_uv, vec2 px, vec2 half_uv, bool screen_space) {        // half_uv: from half_size_uv(); screen_space = false for see-through things, which are not in the half-size images
    Shaded o; float nv = clamp(abs(dot(s.n, v)), 1e-3, 1.0), a = max(sq(s.rough), 0.0009); a = filter_alpha(a, s.n); vec3 f0 = mix(vec3(mix(0.04, 0.02, s.water)), s.albedo, s.metal), dif = s.albedo * (1.0 - s.metal);
    vec2 ab = TEXL(G.tex_brdf, SMP_CLAMP, vec2(nv, sqrt(a)), 0.0).rg; vec3 ess = f0 * ab.x + sat(50.0 * f0.g) * ab.y, ms = 1.0 + f0 * (1.0 / max(ab.x + ab.y, 0.05) - 1.0);       // ms: light that bounces more than once between the microfacets
    float ca = sq(s.coat_rough), coat_f = s.coat * f_schlick(0.04, nv); dif *= 1.0 - ess; float base_keep = 1.0 - coat_f;

    float ao = s.ao, lost = 0.0; if (screen_space) { vec2 q = TEXL(G.tex_ao, SMP_CLAMP, half_uv, 0.0).rg; ao = min(ao, q.r); lost = sq(q.g) * 4.0; }      // lost: baked light that people, dogs and carts keep away from here (contact.glsl)
    float so = sat(pow(nv + ao, exp2(-16.0 * a - 1.0)) - 1.0 + ao);
    vec3 r = reflect(-v, s.n), e, env; o.specular = vec3(0.0); o.lights = 0.0;
    float lamps = s.coat > 0.25 || s.water > 0.0 ? 1.0 : lamp_strength(s.rough);
    bool mapped = (iflags & IF_LIGHTMAP) != 0u && (G.flags & FF_LIGHTMAP) != 0u; Probe q = probe_at(wpos + s.ng * 0.25); float keep = (iflags & IF_EXTERIOR) != 0u ? 1.0 : store_light(wpos); q.r *= keep; q.g *= keep; q.b *= keep; o.air = max(vec3(q.r.x, q.g.x, q.b.x), 0.0) / PI;
    if (mapped) {
        Baked b = lightmap_at(lm_uv, s.n, s.ng, iflags); b.e *= keep; e = b.e; env = mix(probe_irradiance(q, r), b.e, 0.5) / PI;
        if (b.focus > 0.05) { vec3 hv = normalize(v + b.dir); float w = sat(a + 0.35); o.specular += b.e * b.focus * d_ggx(sat(dot(s.n, hv)), w) * v_smith(nv, sat(dot(s.n, b.dir)), w) * f_schlick(f0, sat(dot(v, hv))) * ms * so; }
    } else {
        e = probe_irradiance(q, s.n); env = probe_irradiance(q, r) / PI; vec4 md = probe_main_light(q);
        if (md.w > 1e-5) { float nl = sat(dot(s.n, md.xyz)), w = sat(a + 0.12); vec3 hv = normalize(v + md.xyz), c = max(vec3(dot(q.r.yzw, md.xyz), dot(q.g.yzw, md.xyz), dot(q.b.yzw, md.xyz)), 0.0) * 1.6;        // the volume's main direction acts as a big soft lamp: gives guns and carts their highlights
            o.specular += c * mix(1.0, 0.4, lamps) * nl * d_ggx(sat(dot(s.n, hv)), w) * v_smith(nv, nl, w) * f_schlick(f0, sat(dot(v, hv))) * ms * so; }
    }
    if (lost > 0.0) { float left = max(1.0 - lost / max(lum(e), 1e-4), 0.1); e *= left; o.specular *= left; env *= mix(1.0, left, 0.5); }      // never everything: some light always finds its way around
    const bool hand = (iflags & (IF_VIEWMODEL | IF_HANDS)) != 0u;
    if (G.bounce_count > 0u && G.tex_glow != 0u && screen_space && !hand) { vec3 glow = TEXL(G.tex_glow, SMP_CLAMP, half_uv, 0.0).rgb; e += glow; env += glow / PI; }      // from rt_glow.comp
    else if (G.bounce_count > 0u) { vec4 seen = bounce_seen(probe_uvw(wpos + s.ng * 0.25 + v * min(0.6, distance(wpos, G.cam) * 0.5)));      // the air between eye and thing is open, so there one asks on the right side of every wall and before the goods on a shelf
        vec3 on, mirror; torch_bounce(wpos, s.n, r, hand ? 0.4 : 0.0, hand ? GLOW_HAND / GLOW : 1.0, seen, on, mirror); e += on; env += mirror / PI; }
    if (hand) {        // never a black hole: next to the bright place in the beam the eye would lose dark sleeves and gloves. A weak light from above and ahead, as strong as the eye needs it (HAND_SEEN), only as far as the real light does not do it already
        vec3 from = normalize(G.cam_fwd * 0.6 + vec3(0.0, 1.0, 0.0)); float want = HAND_SEEN / max(G.exposure.e.value, 0.05), w = want * (0.25 + 0.75 * sq(dot(s.n, from) * 0.5 + 0.5)); e += vec3(0.92, 0.97, 1.0) * max(w - lum(e), 0.0);
        w = want / PI * (0.25 + 0.75 * sq(dot(r, from) * 0.5 + 0.5)); env += vec3(0.92, 0.97, 1.0) * max(w - lum(env), 0.0);
    }
    if ((iflags & IF_EXTERIOR) != 0u) { if ((G.flags & FF_LIGHTMAP) == 0u) e += G.sky_color * PI * (0.55 + 0.45 * s.n.y);       // a bake has the sky already, with everything that hides it
        env = mix(env + G.sky_color * 0.5, sky_reflection(r, s.rough), sat(r.y * 3.0 + 0.35)); }
    o.diffuse = e * dif * ao / PI;
    if (s.sheen > 0.0) o.specular += e / PI * s.sheen * 0.35 * pow(1.0 - nv, 2.5) * ao * mix(vec3(1.0), s.albedo * 3.0, 0.4);

    float known = 0.0; vec4 known4 = vec4(0.0), away4 = vec4(1.0), spread4 = vec4(0.0), part = vec4(0.25);           // of the four half-size pixels around: how sure, how far away the reflected things are and how much that varies, how much each pixel counts
    if (screen_space && (G.flags & FF_REFLECTIONS) != 0u) {
        // RtMode::High has reflections as large as the picture, everything else at half size. One ray per pixel is grainy: where the mirror is not sharp anyway, a pixel of High takes the four around one of its corners, another corner every frame
        vec2 size = vec2(textureSize(t2d[G.tex_refl_info], 0)); const bool big = size.x > G.res.x * 0.75; vec2 at = big ? (px + (vec2(G.frame & 1u, G.frame >> 1 & 1u) - 0.5) * smoothstep(0.08, 0.18, s.rough)) * G.inv_res : half_uv, corner = at * size - 0.5 + 1.0 / 512.0, hf = fract(corner); part = vec4((1.0 - hf.x) * hf.y, hf.x * hf.y, hf.x * (1.0 - hf.y), (1.0 - hf.x) * (1.0 - hf.y));
        known4 = textureGather(sampler2D(t2d[G.tex_refl_info], smp[SMP_CLAMP]), at, 0); away4 = textureGather(sampler2D(t2d[G.tex_refl_info], smp[SMP_CLAMP]), at, 1); spread4 = textureGather(sampler2D(t2d[G.tex_refl_info], smp[SMP_CLAMP]), at, 2);
        vec4 mirror = step(0.002, away4); vec3 image = TEXL(G.tex_refl, SMP_CLAMP, at, 0.0).rgb;
        if (max(max(away4.x, away4.y), max(away4.z, away4.w)) - min(min(away4.x, away4.y), min(away4.z, away4.w)) > 0.1) {      // either the reflected thing ends here or the mirror itself: only pixels of a surface that faces the same way count, otherwise the floor gets a bright rim along everything that stands on it
            image = vec3(0.0); for (int k = 0; k < 4; k++) { ivec2 q = clamp(ivec2(floor(corner)) + ivec2(k == 1 || k == 2, k < 2), ivec2(0), ivec2(size) - 1); mirror[k] *= 0.02 + smoothstep(0.85, 0.95, dot(s.n, unpack_normal(FETCH(G.tex_nr, big ? q : HALF_TO_FULL(q))))); image += FETCH(G.tex_refl, q).rgb * (part[k] * mirror[k]); }
        }
        float all = max(dot(part, mirror), 1e-3), rr = s.coat > 0.25 ? min(sqrt(a), s.coat_rough + 0.03) : sqrt(a), mine = smoothstep(0.70, 0.62, rr);      // dull things have no mirror image (distance 0, see ssr_filter.comp): they neither dim the one of the floor next to them nor take it over
        part *= mirror / all; known4 *= mine; away4 = mix(vec4(1.0), away4, mirror); known = dot(known4, part); env = env * (1.0 - known) + image * (mine / all);
    }
    o.specular += env * (ess * ms * base_keep + coat_f) * mix(so, 1.0, known);

    vec3 rl = s.coat > 0.0 ? reflect(-v, s.ng) : r, side = cross(s.ng, rl); float across = length(side); if (across > 0.03) { mirror_side = side / across; mirror_deep = cross(rl, mirror_side) * clamp(abs(dot(s.ng, v)), 0.03, 1.0); }      // where lamps are mirrored. A clear coat is smooth, whatever grain lies under it
    // Lights of the game: torches, muzzle flashes, explosions. Everything counts: diffuse, highlight, shadow.
    uint cell = cluster_index(wpos), moving = min(G.moving_lights, uint(MAX_LIGHTS));
    for (uint base = 0u; base < moving; base += 32u) { uint bits = G.clusters.v[cell].mask[base >> 5]; if (moving - base < 32u) bits &= (1u << (moving - base)) - 1u;
      while (bits != 0u) {
        int bit = findLSB(bits); bits &= bits - 1u; GpuLight L = G.lights.v[base + bit]; LightHit h; o.lights += 1.0; if ((iflags & (IF_VIEWMODEL | IF_HANDS)) != 0u && (L.flags & LF_COOKIE) != 0u && distance(L.pos, G.cam) < 1.2) continue;      // your own torch shines past your gun, not on it
        if ((L.flags & LF_WALL) != 0u) { float into = dot(wpos - L.pos, L.right); if ((iflags & IF_EXTERIOR) != 0u || into < -0.9 || (into < 1.2 && dot(s.ng, L.right) < -0.5 && distance(wpos, L.pos) > 1.6)) continue; }       // it hangs 0.75 m in front of a wall 0.3 m thick: nothing behind that, and no outer side of the next piece of wall
        if (!light_hit(L, wpos, rl, a, h)) continue; float nl = sat(dot(s.n, h.l)), nls = sat(dot(s.n, h.spec_l)), ngl = dot(s.ng, h.l); if (nl + nls <= 0.0 || ngl <= -0.35) continue;
        vec3 li = h.e * smoothstep(-0.35, 0.12, ngl);       // folds in the normal map still catch light where the coarse surface already turns away: fade there, a hard end draws straight dark edges across clothes
        if (L.shadow >= 0) { float sh = shadow_at(L.shadow, wpos, s.ng, h.l, px); if (sh <= 0.0) continue; li *= sh; }
        o.diffuse += li * nl * dif / PI; o.specular += li * light_highlight(s, v, nv, nl, nls, a, ca, f0, ms, (L.flags & LF_SOFT_NEAR) != 0u ? base_keep * hand_veil(s) : base_keep, h) * mix(1.0, so, 0.7);
    } }
    if (sun_shines()) {                                     // the sun of an open sky: its first hit comes from here, what it does after that is baked
        LightHit h; h.l = h.spec_l = G.sky.sun_to; h.dist = 1e3; h.spread = 1.0; h.widen = sat(a + 0.006); float nl = sat(dot(s.n, h.l)), ngl = dot(s.ng, h.l);
        if (nl > 0.0 && ngl > -0.1) { float seen = sun_seen(wpos, s.ng, px, (iflags & (IF_VIEWMODEL | IF_HANDS)) != 0u); if (seen > 0.0) { vec3 li = G.sky.sun * (seen * smoothstep(-0.1, 0.1, ngl)); o.diffuse += li * nl * dif / PI; o.specular += li * light_highlight(s, v, nv, nl, nl, a, ca, f0, ms, base_keep, h) * mix(1.0, so, 0.7); } }
    }
    // Lamps of the map: their diffuse light is baked, they only add highlights. Screens and shop windows are already in the reflected picture; small bright lamps are not, but may be hidden behind something.
    // The list comes from lamp_tiles.comp. See-through things and the first-person gun are not what the tiles looked at, they go through their block of the light grid instead.
    if (lamps > 0.0) {
        bool tiled = screen_space && (iflags & IF_VIEWMODEL) == 0u; vec3 rf = vec3(-v.x, v.y, -v.z); float occ = lamps * mix(1.0, so, 0.7), am = s.coat > 0.25 ? max(a, ca) : a, reach = lamp_reach(am), level = tiled ? lamp_level(s.ng.y, wpos.y) : 0.0, range = lamp_range(am);
        uint words = min((G.light_count + 31u) >> 5, uint(LIGHT_WORDS)), w = moving >> 5, bits = 0u; if (!tiled && w < words) bits = G.clusters.v[cell].mask[w] & ~((1u << (moving & 31u)) - 1u);
        do {
            uvec2 list = uvec2(0xffffffffu);
            if (tiled) { uvec2 t = uvec2(px) / TILE; uint at = (t.y * G.tiles_x + t.x) * 2u; list = uvec2(G.tiles.v[at], G.tiles.v[at + 1u]); w = words; }
            else for (int n = 0; n < 8;) {
                if (bits == 0u) { if (++w >= words) break; bits = G.clusters.v[cell].mask[w]; continue; }
                uint i = w * 32u + uint(findLSB(bits)) - moving; bits &= bits - 1u; if (i >= 255u) continue; vec3 d = G.lamps.v[i].pos - wpos; float c = dot(rl, d); if (c > 0.0 && c * c * (1.0 + sq(reach + 0.3)) > dot(d, d)) { int s8 = (n & 3) * 8; list[n >> 2] = list[n >> 2] & ~(255u << s8) | i << s8; n++; }
            }
            for (int k = 0; k < 8; k++) {
                uint i = list[k >> 2] >> ((k & 3) * 8) & 255u; if (i == 255u) break; Lamp L = lamp_unpack(G.lamps.v[i]); LightHit h; o.lights += 1.0;
                float seen = (L.flags & LF_BRIGHT) != 0u ? dot(part, mix(vec4(1.0), lamp_seen(away4, spread4, distance(L.pos, wpos)), known4)) : 1.0 - known; if (seen <= 0.0 || !lamp_hit(L, wpos, rl, rf, reach, range, level, a, h)) continue;
                float nl = sat(dot(s.n, h.l)), nls = sat(dot(s.n, h.spec_l)); if (nls <= 0.0 || dot(s.ng, h.l) <= -0.05) continue;
                o.specular += h.e * light_highlight(s, v, nv, nl, nls, a, ca, f0, ms, base_keep, h) * (seen * occ);
            }
        } while (w < words);
    }
    return o;
}
#endif
