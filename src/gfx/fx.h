// What the effects files of the renderer (fx_*.cpp, volumetric.cpp, post*.cpp) share: the picture atlas and the tables of shaders/fx_shared.h.
#pragma once
#include "gfx/internal.h"
namespace bf { namespace gpu_t {
#include "../../shaders/fx_shared.h"
static_assert(sizeof(GpuSprite) == 56 && sizeof(GpuFxCell) == 32 && sizeof(PushSprites) <= 128);
}
// data/fx_atlas.json, made by the effects artist; the format is described in src/gfx/README.md.
constexpr u16 NO_SPRITE = 0xffff;
struct FxAtlas {
    struct Cell { std::string name; GpuFxCell gpu; u32 frames = 1; bool round = false, pane = false; };      // round: a soft dot, beams use only its cross-section; pane: a mark on window glass, drawn as a flat picture because glass has no depth
    std::vector<Cell> cells; u32 tex = 0, tex_m = 0; Buffer buf;
};
const FxAtlas& fx_atlas();
f64 fx_now();                                               // FrameInput::time of the last frame
bool rain_here(); void rain_draw(FrameCtx& f);              // fx_rain.cpp; it draws inside the pass of the particles
u32 fx_fresh();                                             // image that marks where particles are in this frame, 0 = none
struct LensImages { u32 drops = 0, near = 0; }; LensImages lens_images(); u32 heat_image();      // what post_lens.cpp put in front of the picture in this frame, 0 = nothing
void fx_pane_decals(std::vector<GpuSprite>& out, vec3 cam, vec3 fwd, std::vector<std::pair<f32, u32>>& order);      // marks on glass join the sorted sprites
} // namespace bf
