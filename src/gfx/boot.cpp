// The first picture: the loading screen as a photo. It stands in the window as soon as the card answers, while the shaders are built and the files are read, so that nobody looks at an empty screen.
// No shader is ready at that time: photo and line are plain copies into the window. tools/boot_picture.sh takes the photos from the real loading screen, one per window shape, so that one takes over without a jump.
#include "gfx/internal.h"
#include "asset/assets.h"
namespace bf {
extern void* g_window;
static Image g_photo, g_red; static f64 g_next = 0; static f32 g_done = 0; static const char* g_name = "";
static const char* photo_for(f32 shape) {                   // the photo whose shape comes closest to the window
    static const struct { const char* name; f32 shape; } PHOTOS[] = {{"boot_16x10", 1.6f}, {"boot_16x9", 16.f / 9}, {"boot_21x9", 64.f / 27}};
    const char* name = ""; f32 best = 1e9f; for (auto& p : PHOTOS) if (const f32 o = std::abs(std::log(shape / p.shape)); o < best) { best = o; name = p.name; }
    return name;
}
static const ImageDesc copied(VkFormat f, u32 w, u32 h, const char* name) { ImageDesc d{f, w, h}; d.usage = VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = name; return d; }
static bool load_photo(const char* name) {
    std::vector<u8> d; TexData t; std::string err = "not found"; const std::string file = strf("tex/%s.bft", name);
    if (!vfs_read(file, d) || !tex_read(std::move(d), t, err) || (t.head.format != TexFormat::BC7 && t.head.format != TexFormat::BC7_SRGB)) { LOGW("no first picture: %s: %s", file.c_str(), err.c_str()); return false; }
    if (g_photo) { gpu_wait_idle(); img_destroy(g_photo); g_photo = {}; }
    const TexLevel& l = t.levels[0]; g_photo = img_create(copied(VK_FORMAT_BC7_UNORM_BLOCK, l.w, l.h, "first picture"));      // the bytes as they are: photo and window are both sRGB encoded
    const UploadRegion r{0, 0, l.w, l.h, 1, t.bytes.data() + l.off, l.size}; upload_image(g_photo, {&r, 1}, use::copy_src); upload_flush(); return true;
}
void boot_start() {
    if (R.headless || g_photo) return;
    int w = 0, h = 0; sdl_window_pixels(g_window, w, h); g_name = photo_for((f32)std::max(16, w) / (f32)std::max(16, h)); if (!load_photo(g_name)) return;
    static const u8 RED[4] = {0xD8, 0x16, 0x1B, 0xFF}; g_red = img_create(copied(VK_FORMAT_R8G8B8A8_UNORM, 1, 1, "loading line")); const UploadRegion r{0, 0, 1, 1, 1, RED, 4}; upload_image(g_red, {&r, 1}, use::copy_src);      // pal::blood in src/ui/kit.h
    upload_flush(); g_next = 0; g_done = 0; boot_frame(0);
}
bool boot_frame(f32 done) {
    if (!g_photo) return false;
    g_done = std::max(g_done, sat(done)); const f64 now = time_now(); if (now < g_next) return true;
    g_next = now + 1 / 60.; Frame& fr = frame_begin(); u32 image = 0; if (!swapchain_acquire(fr, image)) { frame_submit(fr, VK_NULL_HANDLE, VK_NULL_HANDLE); return true; }
    VkCommandBuffer c = fr.cmd; Image& s = swap.images[image]; const i32 W = (i32)s.w, H = (i32)s.h_; if (const char* n = photo_for((f32)W / (f32)H); n != g_name) { g_name = n; load_photo(n); }      // the desktop says how big the window really is only after a moment
    s.state = {VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, 0, VK_IMAGE_LAYOUT_UNDEFINED, false}; Barriers(c).add(s, use::copy_dst, true);
    auto copy = [&](Image& from, i32 x0, i32 y0, i32 x1, i32 y1, i32 tx0, i32 ty0, i32 tx1, i32 ty1, VkFilter f) {
        VkImageBlit b{}; b.srcSubresource = b.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1}; b.srcOffsets[0] = {x0, y0, 0}; b.srcOffsets[1] = {x1, y1, 1}; b.dstOffsets[0] = {tx0, ty0, 0}; b.dstOffsets[1] = {tx1, ty1, 1};
        vk.CmdBlitImage(c, from.h, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, s.h, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &b, f); };
    const f32 pw = (f32)g_photo.w, ph = (f32)g_photo.h_, k = std::max((f32)W / pw, (f32)H / ph); const i32 cw = std::min((i32)std::lround((f32)W / k), (i32)g_photo.w), ch = std::min((i32)std::lround((f32)H / k), (i32)g_photo.h_), x = ((i32)g_photo.w - cw) / 2, y = ((i32)g_photo.h_ - ch) / 2;      // fills the window, what is too much falls off on both sides
    copy(g_photo, x, y, x + cw, y + ch, 0, 0, W, H, VK_FILTER_LINEAR);
    const f32 px = (f32)H / 1080.f; const i32 lx = (i32)std::lround(100 * px), ly = (i32)std::lround(938 * px), lw = (i32)std::lround(((f32)W - 200 * px) * g_done);      // the line of the loading screen: loading() in src/ui/menu.cpp
    if (lw > 0) { Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT); copy(g_red, 0, 0, 1, 1, lx, ly, std::min(W, lx + lw), std::min(H, ly + std::max(2, (i32)std::lround(5 * px))), VK_FILTER_NEAREST); }
    Barriers(c).add(s, use::present); frame_submit(fr, fr.acquired, swap.done[image]); swapchain_present(image); return true;
}
void boot_stop() { if (!g_photo) return; gpu_wait_idle(); img_destroy(g_photo); img_destroy(g_red); g_photo = {}; g_red = {}; }
bool gfx_first_picture(f32 done) { return boot_frame(done); }
} // namespace bf
