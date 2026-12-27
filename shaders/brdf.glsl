// Surface reflection model: GGX with height-correlated shadowing and multiple-scattering compensation, clear coat, cloth sheen.
#ifndef BF_BRDF_GLSL
#define BF_BRDF_GLSL
float d_ggx(float nh, float a) { float a2 = a * a, d = (nh * a2 - nh) * nh + 1.0; return a2 / (PI * d * d + 1e-9); }
float v_smith(float nv, float nl, float a) { float a2 = a * a; float gv = nl * sqrt(nv * nv * (1.0 - a2) + a2), gl = nv * sqrt(nl * nl * (1.0 - a2) + a2); return 0.5 / max(gv + gl, 1e-5); }
vec3 f_schlick(vec3 f0, float vh) { float f = pow(1.0 - vh, 5.0); return f0 + (clamp(50.0 * f0.g, 0.0, 1.0) - f0) * f; }        // very dark f0 (below 2 %) means "no reflection at all", used by occlusion
float f_schlick(float f0, float vh) { return f0 + (1.0 - f0) * pow(1.0 - vh, 5.0); }
float d_charlie(float nh, float r) { float inv = 1.0 / max(r, 0.05), s2 = max(1.0 - nh * nh, 0.0078125); return (2.0 + inv) * pow(s2, inv * 0.5) / (2.0 * PI); }
float v_cloth(float nv, float nl) { return 1.0 / (4.0 * (nl + nv - nl * nv) + 1e-4); }
#endif
