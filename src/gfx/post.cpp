// From the lit scene to the finished picture: anti-aliasing and upscaling, glow, eye adaptation, film look.
#include "gfx/fx.h"
namespace bf {
constexpr VkPipelineStageFlags2 S_COMP = VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, S_FRAG = VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT; constexpr VkAccessFlags2 A_R = VK_ACCESS_2_SHADER_READ_BIT, A_W = VK_ACCESS_2_SHADER_WRITE_BIT;
static Pipe g_look, g_small, g_light, g_up; static Image g_seen[2], g_motion[2], g_coarse[2], g_mean[2], g_change[2], g_glow; static u32 g_cur = 0; static bool g_seen_ok = false;
constexpr f32 WIDER = .8f;                                 // share of every smaller copy of the picture in the glow, compared with the one before it
static PushImage level_push(const Image& i, u32 m) { PushImage p{}; const u32 w = std::max(1u, i.w >> m), h = std::max(1u, i.h_ >> m); p.dst = i.mip_img[m]; p.size = {(f32)w, (f32)h}; p.inv_size = {1.f / (f32)w, 1.f / (f32)h}; return p; }
static f32 share_from(u32 m, u32 n) { f32 s = 0, w = 1; for (u32 i = 0; i < n; i++, w *= WIDER) if (i >= m) s += w; return s; }      // of the copies m, m + 1 ... n - 1 together

// Steps 0 and 1 at the size the scene was drawn in, step 2 at the size of the window. Returns the image the rest of the picture passes read.
static Image* smooth(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; const bool history = f.history && g_seen_ok; const u32 o = g_cur ^ 1; Image &now = R.taa[R.taa_cur], &old = R.taa[R.taa_cur ^ 1];
    PassScope ps(c, "anti-aliasing"); Barriers(c).add(R.hdr, use::sample).add(g_seen[g_cur], use::storage, true).add(g_motion[g_cur], use::storage, true).add(g_coarse[g_cur], use::storage, true).add(g_mean[g_cur], use::storage, true).add(g_change[0], use::storage, true).add(g_change[1], use::storage, true); if (history) Barriers(c).add(old, use::sample).add(g_seen[o], use::comp).add(g_motion[o], use::sample).add(g_coarse[o], use::comp).add(g_mean[o], use::comp);
    PushTaa p{}; p.hdr = R.hdr.tex; p.old = history ? old.tex : R.hdr.tex; p.dst = now.img; p.seen = g_seen[g_cur].tex; p.seen_old = g_seen[o].tex; p.seen_dst = g_seen[g_cur].img; p.motion = g_motion[g_cur].tex; p.motion_old = g_motion[o].tex; p.motion_dst = g_motion[g_cur].img;
    p.small = g_coarse[g_cur].tex; p.small_old = g_coarse[o].tex; p.small_dst = g_coarse[g_cur].img; p.mean_old = g_mean[o].tex; p.mean_dst = g_mean[g_cur].img; p.ratio = g_change[0].tex; p.ratio_dst = g_change[0].img; p.light = g_change[1].tex; p.light_dst = g_change[1].img; p.fresh = fx_fresh(); p.first = !history;
    bind(c, g_small); push(c, p); dispatch_px(c, g_coarse[0].w, g_coarse[0].h_); Barriers(c).add(g_coarse[g_cur], use::comp).add(g_change[0], use::comp);
    bind(c, g_light); push(c, p); dispatch_px(c, g_change[0].w, g_change[0].h_); Barriers(c).add(g_change[1], use::comp);
    bind(c, g_look); push(c, p); dispatch_px(c, g_seen[0].w, g_seen[0].h_); Barriers(c).add(g_seen[g_cur], use::comp).add(g_motion[g_cur], use::sample).add(now, use::storage, true);
    bind(c, R.pipe.taa); push(c, p); dispatch_px(c, now.w, now.h_); Barriers(c).add(now, use::sample);
    R.taa_cur ^= 1; g_cur ^= 1; g_seen_ok = true; return &now;
}
void pass_post(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; Image* src = &R.hdr;
    if (!R.freeze_jitter) src = smooth(f); else { Barriers(c).add(R.hdr, use::sample); g_seen_ok = false; }
    {   PassScope ps(c, "glow"); Barriers(c).add(R.bloom, use::storage, true); bind(c, R.pipe.bloom_down);
        const u32 n = R.bloom.mips; auto wait = [&] { Barriers(c).buffers(S_COMP, A_W, S_COMP, A_R); };
        for (u32 m = 0; m < n; m++) { PushImage p = level_push(R.bloom, m); p.src = m ? R.bloom.mip_tex[m - 1] : src->tex; p.u0 = m == 0; push(c, p); dispatch_px(c, (u32)p.size.x, (u32)p.size.y); wait(); }
        Barriers(c).buffers(S_COMP, A_W, S_FRAG | S_COMP, A_R).add(R.bloom, use::sample).add(g_glow, use::storage, true); bind(c, g_up);      // the glow: level k of g_glow = all copies from k + 1 on together
        for (u32 k = g_glow.mips; k-- > 0;) {
            if (k == 0) { PushImage e = level_push(R.bloom, 0); e.src = R.bloom.mip_tex[std::min(2u, R.bloom.mips - 1)]; e.p0 = .085f; e.p1 = .55f; e.p2 = 4.f; e.u0 = !f.history; e.u1 = R.map.loaded && R.map.probe_n[0] > 1; bind(c, R.pipe.exposure); push(c, e); vk.CmdDispatch(c, 1, 1, 1); bind(c, g_up); }      // the eyes: one long thread, beside the largest step of the glow it costs nothing
            PushImage p = level_push(g_glow, k); p.src = k + 2 < n && k + 1 < g_glow.mips ? g_glow.mip_tex[k + 1] : R.bloom.mip_tex[std::min(k + 2, n - 1)]; p.src2 = R.bloom.mip_tex[std::min(k + 1, n - 1)]; p.p0 = share_from(k + 2, n) / std::max(share_from(k + 1, n), 1e-3f); push(c, p); dispatch_px(c, (u32)p.size.x, (u32)p.size.y); wait(); }
        Barriers(c).add(g_glow, use::sample);
    }
    PassScope ps(c, "tone + grade"); Barriers(c).add(R.final, use::color, true); Attach col[1] = {{R.final.view, VK_ATTACHMENT_LOAD_OP_DONT_CARE, {}}}; begin_draw(c, R.final.w, R.final.h_, col); const LensImages front = lens_images();
    PushTone p{}; p.src = src->tex; p.copies = R.bloom.tex; p.glow = g_glow.tex; p.drops = front.drops; p.near = front.near; p.debug = f.g->debug != DBG_OFF; p.copy_count = (f32)R.bloom.mips; p.core = 1.f / share_from(0, R.bloom.mips); if (R.set.motion_blur && f.history && src != &R.hdr) { p.motion = g_motion[g_cur ^ 1].tex; p.shutter = std::min(1.f, 1.f / 150.f / std::max(f.g->dt, 1e-3f)); }      // the shutter is open for a 150th of a second, however many pictures there are in it
    bind(c, R.pipe.tonemap); push(c, p); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); vk.CmdDraw(c, 3, 1, 0, 0); end_draw(c);
}

static bool start() { g_look = pipe_compute("taa_look.comp"); g_small = pipe_compute("taa_small.comp"); g_light = pipe_compute("taa_light.comp"); g_up = pipe_compute("post_glow.comp"); return g_look.h != VK_NULL_HANDLE && g_small.h != VK_NULL_HANDLE && g_light.h != VK_NULL_HANDLE && g_up.h != VK_NULL_HANDLE; }
static void size(bool create) {
    for (Image* i : {&g_seen[0], &g_seen[1], &g_motion[0], &g_motion[1], &g_coarse[0], &g_coarse[1], &g_mean[0], &g_mean[1], &g_change[0], &g_change[1], &g_glow}) if (*i) img_destroy(*i);
    g_seen_ok = false; if (!create) return;
    ImageDesc d{VK_FORMAT_R32_UINT, (u32)R.w, (u32)R.h}; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "memory of the last frames"; for (Image& i : g_seen) i = img_create(d);
    d.fmt = VK_FORMAT_R16G16_SFLOAT; d.name = "motion of the nearest thing"; for (Image& i : g_motion) i = img_create(d);
    d.fmt = VK_FORMAT_R16G16B16A16_SFLOAT; d.w = (u32)(R.w + 7) / 8; d.h = (u32)(R.h + 7) / 8; d.name = "coarse picture"; for (Image& i : g_coarse) i = img_create(d); d.name = "average colors"; for (Image& i : g_mean) i = img_create(d); d.name = "change of the light"; for (Image& i : g_change) i = img_create(d);
    d.w = std::max(1u, R.bloom.w / 2); d.h = std::max(1u, R.bloom.h_ / 2); d.mips = std::max(2u, R.bloom.mips) - 1; d.per_mip = true; d.name = "wide glow"; g_glow = img_create(d);
}
const Part part_post{"picture", start, nullptr, size, nullptr, nullptr, nullptr, nullptr};
} // namespace bf
