// Where rain can fall: the picture of the level from straight above.
#ifndef BF_RAIN_GLSL
#define BF_RAIN_GLSL
#ifndef RAIN_LOW
#include "fx_shared.h"
#endif
float first_under_sky(vec2 xz) {                            // height of the first thing a drop hits there
    vec2 uv = (xz - G.rain_map.xy) * G.rain_map.zw; if (G.tex_rain == 0u || min(uv.x, uv.y) < 0.0 || max(uv.x, uv.y) >= 1.0) return RAIN_LOW;
    return FETCH(G.tex_rain, uv * vec2(textureSize(t2d[G.tex_rain], 0))).r * RAIN_SPAN + RAIN_LOW;
}
bool under_sky(vec3 p, float slack) { return p.y > first_under_sky(p.xz) - slack; }
float open_sky(vec3 p, float slack, float wide) {           // the same as a share from 0 to 1, without stairs along the edge of a roof. wide: how many points of the picture the border takes (12 cm each on the store map)
    if (G.tex_rain == 0u) return 1.0;
    vec2 step_ = wide / (G.rain_map.zw * vec2(textureSize(t2d[G.tex_rain], 0))), q = (p.xz - G.rain_map.xy) / step_ - 0.5, f = fract(q); vec4 s;
    for (int k = 0; k < 4; k++) s[k] = p.y > first_under_sky((floor(q) + 0.5 + vec2(k & 1, k >> 1)) * step_ + G.rain_map.xy) - slack ? 1.0 : 0.0;
    return mix(mix(s.x, s.y, f.x), mix(s.z, s.w, f.x), f.y);
}
#endif
