#version 460
// Particles, glows and beams: one quad per entry of the list, already sorted far to near.
#include "common.glsl"
#include "fx_shared.h"
PUSH(PushSprites)
layout(location = 0) out vec2 v_q; layout(location = 1) flat out vec4 v_at; layout(location = 2) flat out vec3 v_size; layout(location = 3) flat out vec4 v_color; layout(location = 4) flat out vec3 v_around; layout(location = 5) flat out vec3 v_main; layout(location = 6) flat out vec4 v_dir; layout(location = 7) out vec3 v_wpos; layout(location = 8) flat out vec2 v_soft; layout(location = 9) flat out uint v_flags; layout(location = 10) flat out vec4 v_film; layout(location = 11) flat out vec2 v_big;      // the same two pictures in the large film; how much of it is used, width of one of its pictures
vec3 unpack_shared(uint c) { return vec3(c & 511u, c >> 9 & 511u, c >> 18 & 511u) * exp2(float(c >> 27) - 24.0); }
void main() {
    GpuSprite s = p.sprites.v[p.first + gl_InstanceIndex]; GpuFxCell c = p.cells.v[s.flags >> FX_CELL_SHIFT]; const uint CORNER[6] = uint[6](0u, 1u, 2u, 2u, 1u, 3u); uint k = CORNER[gl_VertexIndex]; vec2 q = vec2(k & 1u, k >> 1);
    vec3 w, r, u, f; vec4 col = vec4(unpackHalf2x16(s.color_rg), unpackHalf2x16(s.color_ba)); float fade = 1.0;
    if ((s.flags & FX_LINE) != 0u) {                        // from one end to the other, turned toward the eye
        vec3 a = s.pos, b = s.pos + s.axis, m = a + s.axis * 0.5, eye = G.cam - m; float away = max(length(eye), 1e-3); f = eye / away; vec3 d = s.axis - f * dot(s.axis, f); float len = length(d); r = len > 1e-4 ? d / len : normalize(cross(vec3(G.view[0][1], G.view[1][1], G.view[2][1]), f));
        if (len < s.size) { a -= r * (s.size - len) * 0.5; b += r * (s.size - len) * 0.5; }                    // seen from the front a spark is a dot, not a line without width
        w = q.x < 0.5 ? a : b; vec3 side = cross(normalize(G.cam - w), normalize(b - a)); float sl = length(side); u = sl > 1e-4 ? side / sl : cross(f, r);
        float px = 2.0 * max(dot(w - G.cam, G.cam_fwd), 0.05) / (G.proj_y * G.res.y), wide = max(s.size, 1.6 * px); fade = max(s.size / wide, 0.3); w += u * (q.y - 0.5) * wide;      // a laser line stays at least a pixel and a half wide and gets fainter instead
    } else {
        if ((s.flags & FX_FLAT) != 0u) { f = normalize(s.axis); r = normalize(cross(abs(f.y) < 0.9 ? vec3(0, 1, 0) : vec3(0, 0, -1), f)); u = cross(f, r); }
        else { vec3 up = vec3(G.view[0][1], G.view[1][1], G.view[2][1]); f = G.cam - s.pos; f /= max(length(f), 1e-4); r = normalize(cross(up, f)); u = cross(f, r); }
        float cs = cos(s.rot), sn = sin(s.rot); vec3 r2 = r * cs + u * sn; u = u * cs - r * sn; r = r2; w = s.pos + (r * (q.x - 0.5) + u * (q.y - 0.5)) * (s.size * ((s.flags & FX_GLOW) != 0u ? GLOW_WIDE : 1.0));
    }
    float n = max(c.frames, 1.0), fr = mod(s.frame, n), fa = floor(fr), fb = mod(fa + 1.0, n); vec2 ca = vec2(mod(fa, c.cols), floor(fa / c.cols)), cb = vec2(mod(fb, c.cols), floor(fb / c.cols));
    v_at = vec4(c.at + ca * c.size, c.at + cb * c.size); v_size = vec3(c.size, fr - fa); v_q = vec2((s.flags & FX_EVEN) != 0u ? 0.5 : q.x, 1.0 - q.y); v_wpos = w; v_flags = s.flags; v_soft = vec2(clamp(s.size * 0.3, 0.02, 0.7), s.reach);
    v_film = vec4(0.0); v_big = vec2(0.0);
    if (p.film_glow != 0u && (s.flags >> FX_CELL_SHIFT) == p.film_cell) {      // the film ends when the last flame is out; what is left then is smoke, and that is large enough in the atlas
        float last = p.film_frames - 1.0, f0 = min(fa, last), f1 = min(fb < fa ? last : fb, last); vec2 one = 1.0 / vec2(p.film_cols, ceil(p.film_frames / p.film_cols));
        v_film = vec4(mod(f0, p.film_cols), floor(f0 / p.film_cols), mod(f1, p.film_cols), floor(f1 / p.film_cols)) * one.xyxy; v_big = vec2(1.0 - smoothstep(last - 5.0, last - 0.5, fr), one.x);
    }
    if ((s.flags & FX_GLOW) != 0u) fade = inversesqrt(1.0 + sq(max3(col.rgb) * col.a * G.exposure.e.value / 1.6));      // in the dark the pupils are wide open: without this every lamp would be a flat white disc
    v_color = vec4(col.rgb * col.a * fade, (s.flags & FX_ADDITIVE) != 0u ? 0.0 : col.a * fade); v_around = v_main = vec3(1.0); v_dir = vec4(0, 0, 1, s.heat);
    if ((s.flags & FX_LIT) != 0u) { GpuSpriteLight l = p.light.v[p.first + gl_InstanceIndex]; v_around = unpack_shared(l.around); v_main = unpack_shared(l.main); vec3 d = oct_decode(unpackSnorm2x16(l.dir)); v_dir.xyz = vec3(dot(d, r), dot(d, u), dot(d, f)); }
    if ((s.flags & FX_VIEWMODEL) != 0u) { gl_Position = G.vm_vp * vec4(w, 1.0); gl_Position.z = gl_Position.z * (1.0 - VM_DEPTH) + VM_DEPTH * gl_Position.w; } else gl_Position = G.vp * vec4(w, 1.0);      // the gun has the nearest tenth of the depth range for itself
    if ((s.flags & (FX_SOFT | FX_VIEWMODEL | FX_LINE | FX_FLAT)) == FX_SOFT && ((s.flags & FX_ADDITIVE) == 0u || s.heat > 0.0)) {      // floors and walls hide a cloud or the flash of a blast from its near side on, not from its middle: from there the fragment shader lets it fade. Tested at its middle, the floor cuts it off along a straight line. The glow of a lamp (no heat) stays behind whatever stands before the lamp
        float near = min(s.reach, 0.5 * max(dot(w - G.cam, G.cam_fwd) - 0.1, 0.0)); if (near > 0.0) { vec4 n = G.vp * vec4(w - G.cam_fwd * near, 1.0); gl_Position.z = n.z / n.w * gl_Position.w; }
    }
}
