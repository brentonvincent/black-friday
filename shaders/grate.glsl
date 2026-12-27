// Floors of steel bars under an open sky. A picture with holes is fine close by; from about five meters on its bars are finer than the pixels, and over a bright sea they crawl and flicker with every step.
// So the holes close slowly while the bars get as narrow as three pixels, starting at the bars. What fills them is the color one would see through them on average: the sides of the bars, and the sea where one looks along the bars.
// The numbers are those of the picture arch_grating_a (art/map/textures.py): per unit of uv 16 bearing bars along u, 27 mm deep, and 5 rods along v.
#ifndef BF_GRATE_GLSL
#define BF_GRATE_GLSL
const vec2 GRATE_WIDE = vec2(0.086, 0.31);                  // share of a period that a rod and a bar cover
struct Grate { float cover, fill, gap; };                   // share of this pixel that is steel seen from above; how far the holes are closed; how far away the nearest steel is (0 at a bar, 1 in the middle of a hole)
float bars_in(float x, float wide, float size) { float a = x - 0.5 * size, b = x + 0.5 * size, k = 0.5 - 0.5 * wide; return ((floor(b) + clamp((fract(b) - k) / wide, 0.0, 1.0)) - (floor(a) + clamp((fract(a) - k) / wide, 0.0, 1.0))) * wide / size; }      // average over a pixel of this size
Grate grate_at(vec2 uv) {
    vec2 x = uv * vec2(5.0, 16.0), s = max(fwidth(x), vec2(1e-4)), d = abs(fract(x) - 0.5) * 2.0; Grate g; g.cover = 1.0 - (1.0 - bars_in(x.x, GRATE_WIDE.x, s.x)) * (1.0 - bars_in(x.y, GRATE_WIDE.y, s.y));
    g.fill = smoothstep(0.16, 0.36, s.y); g.gap = min(sat((d.x - GRATE_WIDE.x) / (1.0 - GRATE_WIDE.x)) * 3.2, sat((d.y - GRATE_WIDE.y) / (1.0 - GRATE_WIDE.y))); return g;
}
bool grate_hole(vec2 uv) { Grate g = grate_at(uv); return g.gap > g.fill && g.fill < 1.0; }
// steel: color of the bars from above; across: the direction in the plane of the floor from bar to bar; d: view ray; behind: what lies below
vec3 grate_tone(vec2 uv, vec3 steel, vec3 across, vec3 n, vec3 d, vec3 behind) {
    Grate g = grate_at(uv); float shift = 0.027 * abs(dot(d, across)) / max(abs(dot(d, n)), 1e-3), open = sat(1.0 - shift / (0.03125 * (1.0 - GRATE_WIDE.y))) * (1.0 - GRATE_WIDE.x);
    return mix(steel, mix(mix(steel * 0.42, behind, open), steel, g.cover), smoothstep(0.0, 0.5, g.fill));
}
#endif
