// For the passes that make reflections: which way a ray goes, and which pixel of the picture it belongs to.
#ifndef BF_LOBE_GLSL
#define BF_LOBE_GLSL
vec3 lobe(vec3 n, float a, vec2 x) {                        // a random microfacet: GGX distribution around n, without its far tails
    float t2 = a * a * x.x / (1.0 - x.x * 0.85), ct = inversesqrt(1.0 + t2), st = sqrt(max(1.0 - ct * ct, 0.0)), ph = x.y * 2.0 * PI; vec3 u = normalize(abs(n.y) < 0.9 ? cross(vec3(0, 1, 0), n) : vec3(1, 0, 0)), w = cross(n, u); u = cross(w, n); return normalize(u * (cos(ph) * st) + w * (sin(ph) * st) + n * ct);
}
// The images of the reflections are half as large as the picture, or just as large (RtMode::High).
#define REFL_BIG (p.size.x > G.res.x * 0.75)
ivec2 refl_pixel(ivec2 c) { return REFL_BIG ? min(c, ivec2(G.res) - 1) : HALF_TO_FULL(c); }
float refl_z(ivec2 c) { if (!REFL_BIG) return FETCH(G.tex_half_z, c).r; float d = FETCH(G.tex_depth, c).r; return LINEAR_Z(d); }
#endif
