// What gives off heat, for the glass of the holographic sight: everything with DrawItem::heat is drawn here once more into a half-size picture, without asking what stands in front of it. post_optic.frag shows it, and only in the glass.
#include "gfx/fx.h"
namespace bf {
static Pipe g_pipe; static Image g_heat; static u32 g_now = 0;
u32 heat_image() { return g_now; }
static bool start() { g_pipe = pipe_graphics({"mesh.vert", "heat.frag", {VK_FORMAT_R8G8_UNORM}, VK_FORMAT_UNDEFINED, Blend::Max, "heat"}); return g_pipe.h != VK_NULL_HANDLE; }
static void size(bool create) {
    if (g_heat) img_destroy(g_heat);
    if (create) { ImageDesc d{VK_FORMAT_R8G8_UNORM, (u32)(R.out_w + 1) / 2, (u32)(R.out_h + 1) / 2}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT; d.name = "heat"; g_heat = img_create(d); }
}
static void frame(FrameCtx& f) { g_now = f.in->post.heat > 0 ? g_heat.tex : 0; }
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::Picture || !g_now) return;
    VkCommandBuffer c = f.cmd; PassScope ps(c, "heat"); Barriers(c).add(g_heat, use::color, true);
    Attach col[1] = {{g_heat.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {}}}; begin_draw(c, g_heat.w, g_heat.h_, col); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); bind(c, g_pipe);
    for (u32 i = 0; i < f.dyn.size(); i++) {
        const GpuInst& o = f.dyn[i]; if (!(o.flags >> IF_HEAT_SHIFT) || (o.flags & (IF_LIGHTMAP | IF_VIEWMODEL))) continue;
        const MeshLodRec& l = R.meshes[o.mesh].lods[o.lod == NONE ? 0 : o.lod]; for (u32 k = 0; k < l.sub_count; k++) { const GpuSub& b = R.subs[l.first_sub + k]; if ((b.mask_bit < 32 ? o.sub_mask_lo >> b.mask_bit : o.sub_mask_hi >> (b.mask_bit - 32)) & 1) draw_one(f, {0, R.map_count + i, l.first_sub + k, 0, false}); }
    }
    end_draw(c); Barriers(c).add(g_heat, use::frag);
}
const Part part_heat{"heat", start, nullptr, size, nullptr, nullptr, frame, pass};
} // namespace bf
