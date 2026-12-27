// What is lit or etched inside the sights, our own designs: a dot, a ring of three arcs, and two scopes.
// q: how far from the aim point we look (y up), px: size of one pixel in the same unit. Returns light in rgb and in a how much of the picture behind it is hidden.
const vec3 SIGHT_RED = vec3(1.0, 0.17, 0.09);
float stroke(float d, float w, float px) { return sat((max(w, px) * 0.5 - abs(d)) / px + 0.5) * min(w / px, 1.0); }              // a line of width w; never thinner than a pixel, fainter instead
float span(float v, float a, float b, float px) { return sat((v - a) / px + 0.5) * sat((b - v) / px + 0.5); }                     // 1 between a and b
float three_arcs(vec2 q, float r, float radius, float w, float px) { float gap = abs(mod(atan(q.y, q.x) + 2.6179939, 2.0943951) - 1.0471976); return stroke(r - radius, w, px) * sat((1.0471976 - 0.17 - gap) * radius / px + 0.5); }      // open at the top and at the lower left and right
vec4 shine(float solid, float halo) { return vec4(mix(SIGHT_RED, vec3(1.0, 0.62, 0.50), 0.55 * solid * solid) * solid + SIGHT_RED * halo, solid); }

// Collimated sights: unit = tangent of the angle to the aim line.
vec4 sight_dot(vec2 q, float px) { float r = length(q); return shine(sat((0.0019 - r) / px + 0.5), 0.30 * exp(-sq(r / 0.0042)) + 0.045 * exp(-r / 0.010)); }
vec4 sight_ring(vec2 q, float px) {
    float r = length(q), solid = max(sat((0.0013 - r) / px + 0.5), three_arcs(q, r, 0.0150, 0.0013, px));
    return shine(solid, 0.22 * exp(-sq(r / 0.0032)) + 0.13 * exp(-sq((r - 0.0150) / 0.0024)));
}
// Scopes: unit = half the height of the screen; edge = radius of the picture; dark 0..1: the lines get a little light of their own when there is nothing bright behind them.
vec4 scope_lines(vec2 q, float px, float edge, bool strong, float dark) {
    float ax = abs(q.x), ay = abs(q.y), r = length(q), line = 0.0, solid;
    if (strong) {                                           // eight times: fine cross, a mark for every step, heavy ends
        line = max(stroke(q.y, 0.0021, px) * span(ax, 0.022, edge, px), stroke(q.x, 0.0021, px) * span(ay, 0.022, edge, px));
        for (int i = 1; i <= 6; i++) { float at = 0.075 * float(i), h = i % 2 == 0 ? 0.017 : 0.010; line = max(line, max(stroke(ax - at, 0.0021, px) * span(ay, -1.0, h, px), stroke(q.y + at, 0.0021, px) * span(ax, -1.0, h, px))); }
        line = max(line, max(stroke(q.y, 0.0105, px) * span(ax, 0.55, edge, px), q.y < 0.0 ? stroke(q.x, 0.0105, px) * span(ay, 0.55, edge, px) : 0.0)); solid = sat((0.0042 - r) / px + 0.5);
    } else {                                                // four times: the ring of three arcs, free view above
        line = max(stroke(q.y, 0.0026, px) * span(ax, 0.105, edge, px), q.y < 0.0 ? stroke(q.x, 0.0026, px) * span(ay, 0.105, edge, px) : 0.0);
        line = max(line, max(stroke(q.y, 0.0130, px) * span(ax, 0.50, edge, px), q.y < 0.0 ? stroke(q.x, 0.0130, px) * span(ay, 0.50, edge, px) : 0.0));
        for (int i = 0; i < 3; i++) line = max(line, stroke(q.y + 0.165 + 0.075 * float(i), 0.0026, px) * span(ax, -1.0, 0.030 - 0.007 * float(i), px));
        solid = max(sat((0.0050 - r) / px + 0.5), three_arcs(q, r, 0.060, 0.0042, px));
    }
    vec4 s = shine(solid, strong ? 0.22 * exp(-sq(r / 0.011)) : 0.22 * exp(-sq(r / 0.012)) + 0.12 * exp(-sq((r - 0.060) / 0.010)));
    return vec4(s.rgb + (1.0 - s.a) * line * SIGHT_RED * (0.16 * dark * sat(1.2 - 2.2 * r)), max(s.a, line * 0.94));
}
