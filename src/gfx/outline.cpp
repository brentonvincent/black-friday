// Colored outline around marked objects (DRAW_OUTLINE): a half-size mask is drawn here, tonemap.frag finds its edge. Hidden parts are drawn dim, so that a downed friend can be found behind a shelf.
// Also the example for a part of the renderer in a file of its own: pipeline, image, numbers for the shaders and commands are all in here; the only other line is the one in PARTS (gfx.cpp).
#include "gfx/internal.h"
namespace bf {
static Pipe g_pipe; static Image g_mask;
static bool start() { g_pipe = pipe_graphics({"mesh.vert", "outline_mask.frag", {FMT_FINAL}, VK_FORMAT_UNDEFINED, Blend::Off, "outline mask"}); return g_pipe.h != VK_NULL_HANDLE; }
static void size(bool create) {
    if (g_mask) img_destroy(g_mask);
    if (create) { ImageDesc d{FMT_FINAL, (u32)(R.out_w + 1) / 2, (u32)(R.out_h + 1) / 2}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT; d.name = "outline mask"; g_mask = img_create(d); }
}
static void frame(FrameCtx& f) { f.g->tex_outline = f.outlines ? g_mask.tex : 0; }
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::Picture || !f.outlines) return;
    VkCommandBuffer c = f.cmd; PassScope ps(c, "outline"); Barriers(c).add(g_mask, use::color, true);
    Attach col[1] = {{g_mask.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {}}}; begin_draw(c, g_mask.w, g_mask.h_, col); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); bind(c, g_pipe);
    for (u32 i = 0; i < f.dyn.size(); i++) {
        const GpuInst& o = f.dyn[i]; if (!(o.flags & IF_OUTLINE)) continue;
        const MeshLodRec& l = R.meshes[o.mesh].lods[o.lod == NONE ? 0 : o.lod]; for (u32 k = 0; k < l.sub_count; k++) { const GpuSub& b = R.subs[l.first_sub + k]; if ((b.mask_bit < 32 ? o.sub_mask_lo >> b.mask_bit : o.sub_mask_hi >> (b.mask_bit - 32)) & 1) draw_one(f, {0, R.map_count + i, l.first_sub + k, 0, false}); }
    }
    end_draw(c); Barriers(c).add(g_mask, use::frag);
}
const Part part_outline{"outline", start, nullptr, size, nullptr, nullptr, frame, pass};
} // namespace bf
