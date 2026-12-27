// Slow swirls that keep the haze from looking like a flat veil: around 1, never far from it.
float drift(vec3 w) {
    vec2 wind = vec2(G.wind_x, G.wind_z) * 0.05 * G.time; vec3 q = w + vec3(wind.x, G.time * 0.03, wind.y) + 40.0;
    float a = TEXL(G.tex_noise, SMP_REPEAT_LINEAR, vec2(q.x + q.y * 0.6, q.z - q.y * 0.45) * 0.031, 0.0).r, b = TEXL(G.tex_noise, SMP_REPEAT_LINEAR, vec2(q.x * 0.6 - q.z * 0.7, q.y * 1.3 + q.z * 0.25) * 0.052, 0.0).r; return clamp(0.25 + 1.5 * (a * 0.6 + b * 0.4), 0.35, 1.9);
}
