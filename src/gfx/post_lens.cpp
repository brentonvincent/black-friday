// What lies between the eye and the picture: the mark in the glass of a sight, drops of rain on the lens, and the soft look of the parts of the gun right in front of the eye.
#include "gfx/fx.h"
namespace bf {
static Pipe g_optic, g_drop, g_near; static Image g_water, g_soft[2]; static LensImages g_now; static VkDeviceAddress g_list = 0; static u32 g_count = 0;
LensImages lens_images() { return g_now; }

// ---- drops of rain. They land, grow when they touch, run down when they are heavy enough and leave small beads behind. Under a roof the last ones run off within three seconds.
struct Drop { vec2 at; f32 size, speed, limit, seed, age, next; bool bead; };      // at and size in heights of the picture; limit: from this size on it runs; next: way to the next bead it leaves
static std::vector<Drop> g_drops; static Rng g_rng(0x5eedd309u); static f32 g_due = 0, g_last = 0;
constexpr size_t MAX_DROPS = 160; constexpr f32 GONE = .0011f;
static void drops_step(f32 want, f32 dt, f32 aspect) {
    const bool rain = want > .03f && want >= g_last * .9995f; g_last = want; if (!rain) want = 0; auto rnd = [](f32 a, f32 b) { return lerpf(a, b, g_rng.f01()); };
    for (g_due += dt * want * 18.f; g_due >= 1; g_due -= 1) if (g_drops.size() < MAX_DROPS) { const f32 k = g_rng.f01(); g_drops.push_back({{rnd(0, aspect), rnd(-.02f, 1.f)}, lerpf(.0036f, .0195f, k * k), 0, rnd(.0145f, .0210f), rnd(0, 6.28f), 0, 0, false}); }
    static std::vector<Drop> beads; beads.clear();
    for (Drop& d : g_drops) {
        d.age += dt; if (d.bead) { d.size -= dt * (rain ? .0011f : .0024f); continue; }
        if (!rain) { d.limit = std::max(.0020f, d.limit - dt * .0120f); d.size -= dt * .0028f; }                        // nothing holds them for long once the rain has stopped
        const f32 pull = sat((d.size / d.limit - .92f) * 2.2f), stick = .35f + .65f * sat(.5f + std::sin(d.at.y * 61.f + d.seed) + .6f * std::sin(d.at.y * 23.f + d.seed * 3.f)), to = pull * stick * (.26f + 17.f * d.size); d.speed += (to - d.speed) * (1.f - std::exp(-dt * (to > d.speed ? 5.f : 14.f)));
        const f32 way = d.speed * dt; d.at.y += way; d.at.x += way * .16f * std::sin(d.at.y * 34.f + d.seed); d.next -= way; if (d.next <= 0 && d.speed > .05f) { d.next = d.size * rnd(1.5f, 3.6f); d.size *= .985f; beads.push_back({{d.at.x + d.size * rnd(-.25f, .25f), d.at.y - d.size * 1.5f}, d.size * rnd(.16f, .34f), 0, 1, rnd(0, 6.28f), 0, 0, true}); }
    }
    for (const Drop& b : beads) if (g_drops.size() < MAX_DROPS) g_drops.push_back(b);
    for (size_t i = 0; i < g_drops.size(); i++) for (size_t k = i + 1; k < g_drops.size(); k++) {          // two that touch become one
        Drop &a = g_drops[i], &b = g_drops[k]; if (a.size < GONE || b.size < GONE || (a.bead && b.bead) || (a.bead && a.age < .3f) || (b.bead && b.age < .3f)) continue;
        const vec2 v = a.at - b.at; const f32 reach = (a.size + b.size) * .85f; if (v.x * v.x + v.y * v.y > reach * reach) continue;
        const bool first = !a.bead && (b.bead || a.size > b.size); Drop &big = first ? a : b, &small = first ? b : a; big.size = std::min(.0230f, std::cbrt(big.size * big.size * big.size + small.size * small.size * small.size)); small.size = 0;
    }
    std::erase_if(g_drops, [](const Drop& d) { return d.size < GONE || d.at.y > 1.05f; });
}
static void frame(FrameCtx& f) {
    g_now = {}; g_count = 0; const PostParams& q = f.in->post; if (f.in->camera_cut) { g_drops.clear(); g_due = 0; }
    if (q.dof_viewmodel > .01f && !f.vm.empty() && q.scope < 1.f) g_now.near = g_soft[1].tex;
    const f32 aspect = (f32)R.out_w / (f32)R.out_h; drops_step(sat(q.droplets), clampf(f.in->dt, 0.f, .1f), aspect); if (g_drops.empty()) return;
    GpuDrop* p = frame_alloc_t<GpuDrop>(g_drops.size(), g_list); if (!p) return;
    for (const Drop& d : g_drops) p[g_count++] = {d.at, d.size, sat(d.speed * 2.6f), d.seed, smooth01(sat(d.age * 12.f)) * sat((d.size - GONE) / .0016f)};
    g_now.drops = g_water.tex;
}

// ---- dot and ring in the glass ----
static u32 kind_of(const std::string& mesh) { return mesh.starts_with("att_reddot") ? 1u : mesh == "att_holo" ? 2u : 0u; }
static void optics(FrameCtx& f) {
    bool any = false; for (const CpuDraw& d : f.blend) {
        if (!d.viewmodel || !(R.mats[R.subs[d.sub].material].gpu.flags & MF_OPTIC)) continue;
        const GpuInst& i = f.dyn[d.inst - R.map_count]; const u32 kind = kind_of(R.meshes[i.mesh].info.name); if (!kind) continue;
        if (!any) { any = true; Barriers(f.cmd).add(R.final, use::color).add(R.depth, use::sample); Attach col[1] = {{R.final.view, VK_ATTACHMENT_LOAD_OP_LOAD, {}}}; begin_draw(f.cmd, R.final.w, R.final.h_, col); set_depth(f.cmd, false, false, VK_COMPARE_OP_ALWAYS); bind(f.cmd, g_optic); }
        const PostParams& q = f.in->post; const GpuSub& s = R.subs[d.sub]; PushOptic p{d.inst, kind, (1.f - sat(q.fade_black)) * (1.f - sat(q.flash)) * (1.f - sat(q.blur * 1.4f)), kind == 2u ? smooth01(sat(q.heat)) : 0.f, kind == 2u ? sat(q.heat_left) : 1.f, heat_image()}; push(f.cmd, p); vk.CmdDrawIndexed(f.cmd, s.index_count, 1, s.first_index, s.vertex_offset + i.skin_delta, 0);
    }
    if (any) end_draw(f.cmd);
}
static void pass(FrameCtx& f, Stage s) {
    VkCommandBuffer c = f.cmd;
    if (s == Stage::Final) optics(f);
    if (s != Stage::Picture) return;
    if (g_now.near) {
        PassScope ps(c, "gun close by"); Barriers(c).add(R.depth, use::sample).add(g_soft[0], use::storage, true); PushImage p{}; p.size = {(f32)g_soft[0].w, (f32)g_soft[0].h_}; p.inv_size = {1.f / p.size.x, 1.f / p.size.y}; p.dst = g_soft[0].img; p.p0 = .20f; p.p1 = .06f; p.p2 = smooth01(sat((f.g->post.dof_focus - 2.5f) / 3.5f)); bind(c, g_near); push(c, p); dispatch_px(c, g_soft[0].w, g_soft[0].h_);
        Barriers(c).add(g_soft[0], use::comp).add(g_soft[1], use::storage, true); p.src = g_soft[0].tex; p.dst = g_soft[1].img; p.u0 = 1; push(c, p); dispatch_px(c, g_soft[0].w, g_soft[0].h_); Barriers(c).add(g_soft[1], use::sample);
    }
    if (g_now.drops) {
        PassScope ps(c, "drops on the lens"); Barriers(c).add(g_water, use::color, true); Attach col[1] = {{g_water.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {{.5f, .5f, 0, 0}}}}; begin_draw(c, g_water.w, g_water.h_, col); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); bind(c, g_drop);
        PushDrops p{}; p.drops = g_list; p.shape = (f32)R.out_h / (f32)R.out_w; push(c, p); vk.CmdDraw(c, 6, g_count, 0, 0); end_draw(c); Barriers(c).add(g_water, use::sample);
    }
}
static bool start() { g_optic = pipe_graphics({"post_optic.vert", "post_optic.frag", {FMT_FINAL}, VK_FORMAT_UNDEFINED, Blend::Premul, "sights"}); g_drop = pipe_graphics({"post_drop.vert", "post_drop.frag", {VK_FORMAT_R8G8B8A8_UNORM}, VK_FORMAT_UNDEFINED, Blend::Premul, "drops on the lens"}); g_near = pipe_compute("post_near.comp"); return g_optic.h != VK_NULL_HANDLE && g_drop.h != VK_NULL_HANDLE && g_near.h != VK_NULL_HANDLE; }
static void size(bool create) {
    for (Image* i : {&g_water, &g_soft[0], &g_soft[1]}) if (*i) img_destroy(*i);
    g_now = {}; if (!create) return;
    ImageDesc d{VK_FORMAT_R8G8B8A8_UNORM, (u32)std::max(1, R.out_w / 2), (u32)std::max(1, R.out_h / 2)}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT; d.name = "drops on the lens"; g_water = img_create(d);
    d.fmt = VK_FORMAT_R8_UNORM; d.w = (u32)(R.w + 7) / 8; d.h = (u32)(R.h + 7) / 8; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "gun close by"; for (Image& i : g_soft) i = img_create(d);
}
const Part part_lens{"lens", start, nullptr, size, nullptr, nullptr, frame, pass};
} // namespace bf
