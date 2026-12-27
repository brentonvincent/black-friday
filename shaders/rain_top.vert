#version 460
// The level seen from straight above, once: every place keeps the height of the first thing under the sky. Rain ends there.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushRainTop)
void main() {
    GpuInst i = p.inst.v[gl_InstanceIndex]; vec3 w = xf_point(i.r0, i.r1, i.r2, p.pos.v[gl_VertexIndex]); vec2 uv = (w.xz - p.map.xy) * p.map.zw;
    gl_Position = vec4(uv * 2.0 - 1.0, clamp((w.y - RAIN_LOW) / RAIN_SPAN, 0.0, 1.0), 1.0);
}
