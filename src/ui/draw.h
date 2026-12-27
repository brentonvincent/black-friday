// Black Friday - 2D draw list. UI code records shapes here; the renderer draws them last, after post effects.
// Coordinates are in "UI points": the screen is always 1080 points tall, width = 1080 * aspect. Colors are sRGB with straight alpha.
#pragma once
#include "core/math.h"
namespace bf {
using TexId = u32;                                         // 0 = none
struct Color { u8 r = 255, g = 255, b = 255, a = 255; };
constexpr Color rgba(u32 hex, f32 alpha = 1.f) { return {(u8)(hex >> 16), (u8)(hex >> 8), (u8)hex, (u8)(alpha * 255.f + .5f)}; }
inline Color fade(Color c, f32 k) { c.a = (u8)(c.a * sat(k)); return c; }
struct Rect { f32 x = 0, y = 0, w = 0, h = 0; bool has(vec2 p) const { return p.x >= x && p.y >= y && p.x < x + w && p.y < y + h; } };
enum class UiMode : u8 { Solid, Image, Sdf, BlurBehind, RoundRect };   // BlurBehind samples the blurred scene (glass panels)
struct UiVertex { vec2 pos, uv; Color color; f32 p0 = 0, p1 = 0, p2 = 0, p3 = 0; };   // RoundRect: p0,p1 = half size, p2 = radius, p3 = border (uv = local pos). Sdf: p0 = softness, p1 = outline
struct UiCmd { u32 first_index = 0, index_count = 0; TexId tex = 0; UiMode mode = UiMode::Solid; Rect clip; };   // clip in points; clip.w <= 0 = no clipping
struct UiDrawList {
    std::vector<UiVertex> verts; std::vector<u32> indices; std::vector<UiCmd> cmds; f32 width = 1920, height = 1080;
    f32 px = 1.f;                                          // output pixels per point (output height / 1080), set by whoever renders; keeps thin lines and edges one pixel sharp at 1440p and 4K
    void clear() { verts.clear(); indices.clear(); cmds.clear(); }
};
// What each mode does per pixel. Textures are sampled as stored (sRGB values, no conversion to linear), blending is straight alpha and happens in sRGB
// space (write to a UNORM view of the target), so dark glass and thin text look the same as in any image editor.
//   Solid       out = color
//   Image       out = texture(uv) * color
//   Sdf         t = texture(uv).r;  w = p2 > 0 ? 1 / (p2 * pixels_per_texel) : fwidth(t);  half = .5 * w + p0;  a = clamp((t - (.5 - p1)) / (2 * half) + .5, 0, 1), smoothstepped when p0 > 0;  out = color with a multiplied in
//               p0 = softness and p1 = outline in texture value units (0..1), p2 = texels covered by the 0..1 value range, pixels_per_texel = .5 * (1 / fwidth(uv.x * tex_w) + 1 / fwidth(uv.y * tex_h))
//   RoundRect   d = rounded box distance of uv (points, 0 at the center) with half size p0,p1 and radius p2;  a = clamp(.5 - d / fw, 0, 1), fw = fwidth of uv in points per pixel;  p3 > 0: only a ring of that width inside the edge, a *= clamp(.5 + (d + p3) / fw, 0, 1)
//   BlurBehind  out.rgb = heavily blurred scene at this screen position * color.rgb, out.a = color.a * the RoundRect coverage from p0..p2 (p0 = 0: plain quad)
} // namespace bf
