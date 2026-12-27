// Decals (gfx_add_decal): bullet holes, splashes, scorch marks. After the prepass they are projected onto everything solid that does not move; the shading pass then treats them as part of the surface, so they are lit, reflect and get wet like it.
#include "gfx/fx.h"
namespace bf {
constexpr size_t MAX_DECALS = 1024;
static Pipe g_pipe; static Image g_color, g_normal; static std::vector<f64> g_born; static u32 g_count = 0; static VkDeviceAddress g_list = 0;
void gfx_add_decal(const Decal& d) {
    if (d.tex >= fx_atlas().cells.size() || !(d.size.x > 0 && d.size.y > 0 && d.size.z > 0)) return;
    if (R.decals.size() >= MAX_DECALS) { constexpr size_t N = MAX_DECALS / 8; R.decals.erase(R.decals.begin(), R.decals.begin() + N); g_born.erase(g_born.begin(), g_born.begin() + N); }
    R.decals.push_back(d); g_born.push_back(fx_now());
}
void gfx_clear_decals() { R.decals.clear(); g_born.clear(); }
static f32 fade_of(size_t i) { const f32 life = std::max(R.decals[i].life, .01f), age = (f32)(fx_now() - g_born[i]); return age < 0 ? 1.f : sat((life - age) / std::min(life * .25f, 6.f)); }
static vec2 frame_at(const FxAtlas::Cell& c, f32 frame) { const u32 n = (u32)std::max(0.f, frame) % c.frames, cols = (u32)c.gpu.cols; return {c.gpu.at.x + (f32)(n % cols) * c.gpu.size.x, c.gpu.at.y + (f32)(n / cols) * c.gpu.size.y}; }
void fx_pane_decals(std::vector<GpuSprite>& out, vec3 cam, vec3 fwd, std::vector<std::pair<f32, u32>>& order) {
    for (size_t i = 0; i < R.decals.size(); i++) {
        const Decal& d = R.decals[i]; const FxAtlas& a = fx_atlas(); if (d.tex >= a.cells.size() || !a.cells[d.tex].pane) continue;
        const f32 k = fade_of(i); if (k <= 0 || dist(d.pos, cam) > 40.f) continue;
        const vec3 z = rotate(d.rot, {0, 0, 1}), y = rotate(d.rot, {0, 1, 0}), r = normalize(cross(std::fabs(z.y) < .9f ? vec3{0, 1, 0} : vec3{0, 0, -1}, z)), u = cross(z, r); GpuSprite s{}; s.pos = d.pos + z * .003f; s.flags = FX_LIT | FX_FLAT | (u32)d.tex << FX_CELL_SHIFT; s.axis = z; s.size = std::max(d.size.x, d.size.y); s.rot = std::atan2(-dot(y, r), dot(y, u)); s.frame = std::floor(std::max(0.f, d.frame));
        s.color_rg = half_of(d.tint.x) | (u32)half_of(d.tint.y) << 16; s.color_ba = half_of(d.tint.z) | (u32)half_of(d.tint.w * k) << 16; order.emplace_back(dot(d.pos - cam, fwd), (u32)out.size()); out.push_back(s);
    }
}
static void frame(FrameCtx& f) {
    g_count = 0; const FxAtlas& a = fx_atlas(); if (!a.tex || R.decals.empty()) return;
    for (size_t i = R.decals.size(); i-- > 0;) if (fade_of(i) <= 0) { R.decals.erase(R.decals.begin() + (ptrdiff_t)i); g_born.erase(g_born.begin() + (ptrdiff_t)i); }
    static std::vector<GpuDecal> list; list.clear(); const vec3 cam = f.in->cam.pos; const f32 pixel = 2.f / (f.g->proj_y * (f32)R.h);
    for (size_t i = 0; i < R.decals.size(); i++) {
        const Decal& d = R.decals[i]; if (d.tex >= a.cells.size() || a.cells[d.tex].pane) continue;
        const f32 radius = length(d.size) * .5f, away = dist(d.pos, cam); if (radius < away * pixel * .6f || !sphere_in(f.planes, 5, d.pos, radius)) continue;      // smaller than a pixel or out of sight
        const FxAtlas::Cell& c = a.cells[d.tex]; GpuDecal g{}; const vec3 x = rotate(d.rot, {1, 0, 0}), y = rotate(d.rot, {0, 1, 0}), z = rotate(d.rot, {0, 0, 1}); auto row = [&](vec3 v, f32 s) { v = v * (1.f / s); return vec4{v, -dot(v, d.pos)}; };
        g.r0 = row(x, d.size.x); g.r1 = row(y, d.size.y); g.r2 = row(z, d.size.z); g.x = x * d.size.x; g.y = y * d.size.y; g.z = z * d.size.z; g.at = frame_at(c, d.frame); g.size = c.gpu.size; g.texels = c.gpu.texels; g.tint = d.tint; g.rough = d.rough; g.fade = fade_of(i); list.push_back(g);
    }
    if (list.empty()) return;
    GpuDecal* p = frame_alloc_t<GpuDecal>(list.size(), g_list); if (!p) return;
    std::memcpy(p, list.data(), list.size() * sizeof(GpuDecal)); g_count = (u32)list.size(); f.g->tex_decal = g_color.tex;
}
static void pass(FrameCtx& f, Stage s) {
    if (s != Stage::Depth || !g_count) return;
    VkCommandBuffer c = f.cmd; PassScope ps(c, "decals"); Barriers(c).add(R.nr, use::copy_src).add(g_normal, use::copy_dst, true); VkImageCopy r{}; r.srcSubresource = r.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1}; r.extent = {R.nr.w, R.nr.h_, 1};
    vk.CmdCopyImage(c, R.nr.h, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, g_normal.h, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &r); Barriers(c).add(R.nr, use::color).add(g_normal, use::frag).add(g_color, use::color, true).add(R.depth, use::depth_read);
    Attach col[2] = {{g_color.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {}}, {R.nr.view, VK_ATTACHMENT_LOAD_OP_LOAD, {}}}; begin_draw(c, (u32)R.w, (u32)R.h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_LOAD, false); set_depth(c, true, false, VK_COMPARE_OP_LESS_OR_EQUAL, VK_CULL_MODE_FRONT_BIT); bind(c, g_pipe);
    PushDecals p{}; p.decals = g_list; p.tex = fx_atlas().tex; p.tex_m = fx_atlas().tex_m; p.tex_nr = g_normal.tex; push(c, p); vk.CmdDraw(c, 36, g_count, 0, 0); end_draw(c); Barriers(c).add(R.nr, use::sample).add(g_color, use::sample);
}
static bool start() { GfxPipeDesc d{"decal_box.vert", "decal_box.frag", {VK_FORMAT_R8G8B8A8_SRGB, FMT_NR}, FMT_DEPTH, Blend::Premul, "decals"}; d.blend_all = true; d.keep_alpha = 2; g_pipe = pipe_graphics(d); return g_pipe.h != VK_NULL_HANDLE; }
static void size(bool create) {
    for (Image* i : {&g_color, &g_normal}) if (*i) img_destroy(*i);
    if (!create) return;
    ImageDesc d{VK_FORMAT_R8G8B8A8_SRGB, (u32)R.w, (u32)R.h}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT; d.name = "decal color"; g_color = img_create(d); d.fmt = FMT_NR; d.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = "normals before decals"; g_normal = img_create(d);
}
const Part part_decals{"decals", start, gfx_clear_decals, size, nullptr, nullptr, frame, pass};
} // namespace bf
