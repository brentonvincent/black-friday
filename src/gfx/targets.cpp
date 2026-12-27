// Images whose size follows the picture, the shadow maps and the tables computed once at start-up.
#include "gfx/internal.h"
namespace bf {
constexpr VkImageUsageFlags U_COLOR = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT, U_STORAGE = VK_IMAGE_USAGE_STORAGE_BIT, U_DEPTH = VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT;
static Image target(VkFormat f, u32 w, u32 h, VkImageUsageFlags u, const char* name, u32 mips = 1, bool per_mip = false) { ImageDesc d{f, std::max(1u, w), std::max(1u, h)}; d.usage = u; d.mips = mips; d.per_mip = per_mip; d.name = name; return img_create(d); }
static u32 pow2_below(u32 v) { u32 p = 1; while (p * 2 <= v) p *= 2; return p; }
static u32 log2_of(u32 v) { u32 n = 0; while (v >>= 1) n++; return n; }
void targets_destroy() {
    for (Image* i : {&R.depth, &R.nr, &R.motion, &R.hdr, &R.taa[0], &R.taa[1], &R.hzb, &R.bloom, &R.final, &R.ui_blur, &R.ao[0], &R.ao[1], &R.half_z, &R.refl[0], &R.refl[1], &R.refl[2], &R.refl_info[0], &R.refl_info[1], &R.refl_info[2]}) if (*i) img_destroy(*i);
    if (R.tiles) buf_destroy(R.tiles);
    parts_size(false);
}
void targets_create() {
    f32 s = clampf(R.set.render_scale, .5f, 1.f); R.w = std::max(64, (int)std::lround((f32)R.out_w * s)); R.h = std::max(36, (int)std::lround((f32)R.out_h * s)); u32 w = (u32)R.w, h = (u32)R.h, hw = (w + 1) / 2, hh = (h + 1) / 2, ow = (u32)R.out_w, oh = (u32)R.out_h;
    R.depth = target(FMT_DEPTH, w, h, U_DEPTH, "depth"); R.nr = target(FMT_NR, w, h, U_COLOR | VK_IMAGE_USAGE_TRANSFER_SRC_BIT, "normal + roughness"); R.motion = target(FMT_MOTION, w, h, U_COLOR, "motion"); R.hdr = target(FMT_HDR, w, h, U_COLOR | U_STORAGE, "scene color");
    for (Image& i : R.taa) i = target(FMT_HDR, ow, oh, U_STORAGE, "history");      // as large as the window: the anti-aliasing brings the picture to full size
    u32 pw = pow2_below(w), ph = pow2_below(h); R.hzb = target(VK_FORMAT_R32_SFLOAT, pw, ph, U_STORAGE, "depth pyramid", log2_of(std::max(pw, ph)) + 1, true);
    R.bloom = target(FMT_HDR, hw, hh, U_STORAGE, "glow", std::clamp(log2_of(std::min(hw, hh)), 1u, 7u), true); R.final = target(FMT_FINAL, ow, oh, U_COLOR | VK_IMAGE_USAGE_TRANSFER_SRC_BIT, "final picture"); R.ui_blur = target(FMT_FINAL, (ow + 3) / 4, (oh + 3) / 4, U_STORAGE, "menu blur", std::min(4u, log2_of(std::max((ow + 3) / 4, (oh + 3) / 4)) + 1), true);
    for (Image& i : R.ao) i = target(VK_FORMAT_R8_UNORM, hw, hh, U_STORAGE | VK_IMAGE_USAGE_TRANSFER_DST_BIT, "ambient occlusion");
    R.half_z = target(VK_FORMAT_R16_SFLOAT, hw, hh, U_STORAGE, "half-size depth");
    for (Image& i : R.refl) i = target(FMT_HDR, hw, hh, U_STORAGE, "reflections");      // half size
    for (Image& i : R.refl_info) i = target(&i == R.refl_info ? VK_FORMAT_R8G8_UNORM : VK_FORMAT_R8G8B8A8_UNORM, hw, hh, U_STORAGE, "reflection distance");      // how much of the reflection is known, how far away the reflected things are, and (not in the raw one) how much that varies
    R.tiles = buf_create((u64)((w + TILE - 1) / TILE) * ((h + TILE - 1) / TILE) * 8, Mem::Gpu, "lamp tiles"); buf_clear(R.tiles); upload_flush(); R.history_ok = R.refl_ok = false; R.have_prev = false; parts_size(true);
}
void shadow_create() {
    for (VkImageView& v : R.shadow_layer) { if (v) vk.DestroyImageView(gpu.dev, v, nullptr); v = VK_NULL_HANDLE; }
    if (R.shadow) img_destroy(R.shadow);
    R.shadow_size = R.set.shadows >= 2 ? 2048 : 1024; ImageDesc d{FMT_DEPTH, R.shadow_size, R.shadow_size}; d.layers = MAX_SHADOWS; d.usage = U_DEPTH; d.name = "flashlight shadows"; R.shadow = img_create(d);
    for (u32 i = 0; i < MAX_SHADOWS; i++) R.shadow_layer[i] = view_create(R.shadow.h, FMT_DEPTH, VK_IMAGE_VIEW_TYPE_2D, VK_IMAGE_ASPECT_DEPTH_BIT, 0, 1, i, 1);
    gpu_once([](VkCommandBuffer c) { Barriers(c).add(R.shadow, use::depth_read, true); });
}
void luts_create() {
    ImageDesc d{VK_FORMAT_R16G16_SFLOAT, 128, 128}; d.usage = U_STORAGE; d.name = "reflection table"; R.lut_brdf = img_create(d); d = {VK_FORMAT_R8G8B8A8_UNORM, 512, 512}; d.usage = U_STORAGE; d.name = "noise"; R.noise = img_create(d);
    gpu_once([](VkCommandBuffer c) {
        vk.CmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_COMPUTE, g_layout, 0, 1, &g_bindless, 0, nullptr); Barriers(c).add(R.lut_brdf, use::storage, true).add(R.noise, use::storage, true);
        for (auto [img, pipe] : {std::pair{&R.lut_brdf, &R.pipe.lut_brdf}, std::pair{&R.noise, &R.pipe.lut_noise}}) { PushImage p{}; p.dst = img->img; p.size = {(f32)img->w, (f32)img->h_}; p.inv_size = {1.f / (f32)img->w, 1.f / (f32)img->h_}; bind(c, *pipe); push(c, p); dispatch_px(c, img->w, img->h_); }
        Barriers(c).add(R.lut_brdf, use::sample).add(R.noise, use::sample);
    });
}

// ---- helpers shared by the passes ----
void begin_draw(VkCommandBuffer c, u32 w, u32 h, std::span<const Attach> color, VkImageView depth, VkAttachmentLoadOp depth_load, bool depth_write) {
    VkRenderingAttachmentInfo ca[4]{}; for (size_t i = 0; i < color.size(); i++) { ca[i].sType = VK_STRUCTURE_TYPE_RENDERING_ATTACHMENT_INFO; ca[i].imageView = color[i].view; ca[i].imageLayout = VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL; ca[i].loadOp = color[i].load; ca[i].storeOp = VK_ATTACHMENT_STORE_OP_STORE; ca[i].clearValue.color = color[i].clear; }
    VkRenderingAttachmentInfo da{VK_STRUCTURE_TYPE_RENDERING_ATTACHMENT_INFO}; da.imageView = depth; da.imageLayout = depth_write ? VK_IMAGE_LAYOUT_DEPTH_ATTACHMENT_OPTIMAL : VK_IMAGE_LAYOUT_DEPTH_READ_ONLY_OPTIMAL; da.loadOp = depth_load; da.storeOp = depth_write ? VK_ATTACHMENT_STORE_OP_STORE : VK_ATTACHMENT_STORE_OP_NONE; da.clearValue.depthStencil = {0.f, 0};      // reversed Z: 0 = infinitely far
    VkRenderingInfo ri{VK_STRUCTURE_TYPE_RENDERING_INFO}; ri.renderArea.extent = {w, h}; ri.layerCount = 1; ri.colorAttachmentCount = (u32)color.size(); ri.pColorAttachments = ca; ri.pDepthAttachment = depth ? &da : nullptr; vk.CmdBeginRendering(c, &ri);
    VkViewport vp{0, 0, (f32)w, (f32)h, 0, 1}; VkRect2D sc{{0, 0}, {w, h}}; vk.CmdSetViewport(c, 0, 1, &vp); vk.CmdSetScissor(c, 0, 1, &sc); vk.CmdSetDepthBiasEnable(c, VK_FALSE); vk.CmdSetDepthBias(c, 0, 0, 0);
}
void end_draw(VkCommandBuffer c) { vk.CmdEndRendering(c); }
void set_depth(VkCommandBuffer c, bool test, bool write, VkCompareOp op, VkCullModeFlags cull) { vk.CmdSetDepthTestEnable(c, test); vk.CmdSetDepthWriteEnable(c, write); vk.CmdSetDepthCompareOp(c, op); vk.CmdSetCullMode(c, cull); }
bool sphere_in(const vec4* p, int n, vec3 c, f32 r) { for (int i = 0; i < n; i++) if (dot(p[i].xyz(), c) + p[i].w <= -r) return false; return true; }
void frustum_planes(const mat4& m, vec4 out[6], bool) {     // left, right, top, bottom, near; the projection has no far end, so plane 5 always passes
    auto row = [&](int r) { return vec4{m.m[0][r], m.m[1][r], m.m[2][r], m.m[3][r]}; }; vec4 w = row(3), x = row(0), y = row(1), z = row(2); vec4 p[5] = {w + x, w + x * -1.f, w + y, w + y * -1.f, w + z * -1.f};
    for (int i = 0; i < 5; i++) { f32 l = length(p[i].xyz()); out[i] = l > 1e-9f ? p[i] * (1.f / l) : vec4{0, 0, 0, 1}; }
    out[5] = {0, 0, 0, 1};
}
} // namespace bf
