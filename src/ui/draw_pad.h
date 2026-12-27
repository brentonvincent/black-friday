// Black Friday - the buttons of a controller as characters for the font atlas (draw_pad.cpp). Only draw.cpp includes this.
#pragma once
#include "core/math.h"
#include <functional>
namespace bf {
constexpr f32 SIDE = .04f;                                  // room left and right of a button, in em
struct PadLetters { std::function<f32(u32 code, vec2 at)> at; std::function<f32(u32 code)> wide; };       // the bold letters of the font: how far a point (in em, from the pen, y down) lies inside of a letter, in em; and how wide it is
struct PadGlyph { u32 code = 0; int w = 0, h = 0; f32 ox = 0, oy = 0, adv = 0; std::vector<u8> px; };      // like a letter in ui.bfu: 128 = edge, brighter = inside
std::vector<PadGlyph> pad_glyphs(const PadLetters& letters, f32 em, f32 range);
} // namespace bf
