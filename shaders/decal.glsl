// Lays the decals over a shaded surface. decal_box.frag has put their color into tex_decal and their bumps and gloss into tex_nr.
void decal_over(inout Surf s, vec2 px) {
    vec4 d = FETCH(G.tex_decal, px); if (d.a <= 0.002) return;
    vec4 nr = FETCH(G.tex_nr, px); float keep = 1.0 - d.a; s.albedo = s.albedo * keep + d.rgb; s.n = unpack_normal(nr); s.rough = nr.b; s.metal *= 1.0 - d.a * (1.0 - smoothstep(0.2, 0.45, min(d.r, min(d.g, d.b)) / d.a));      // bright scratches in metal stay metal, everything else covers it
    s.coat *= keep; s.water *= keep; s.sheen *= keep; s.glow *= keep;
}
