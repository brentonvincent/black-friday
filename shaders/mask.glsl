#ifndef BF_MASK_GLSL
#define BF_MASK_GLSL
// Cut-out things (wire, leaves, paper): true = this pixel is a hole. Near the edge is crisp. Far away, where one pixel holds several wires and several holes, a hard cut can only make lace out of them; there a pixel is
// filled in as many frames as the wires cover of it (the small sizes of a cooked mask hold the covered share), and the averaging over frames turns that into an even veil. Fragment shaders only; bias = G.mip_bias, px = gl_FragCoord.xy.
bool mask_hole(uint tex, vec2 uv, float cutoff, float bias, vec2 px) {
    vec2 size = vec2(textureSize(t2d[nonuniformEXT(tex)], 0)), dx = dFdx(uv) * size, dy = dFdy(uv) * size; float a = TEXB(tex, SMP_REPEAT, uv, bias).a, lod = 0.5 * log2(max(max(dot(dx, dx), dot(dy, dy)), 1e-8)) + bias, soft = max(smoothstep(-0.5, 1.0, lod), 1e-3);
    return (a - cutoff) / soft + mix(0.5, cutoff, soft) <= ign(px, G.frame);
}
#endif
