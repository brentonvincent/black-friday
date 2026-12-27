// Particles, glows and beams (FrameInput::sprites and beams) and the picture atlas they come from. The game decides where they are; here they are sorted, lit once per particle and drawn as soft quads.
#include "gfx/fx.h"
#include <algorithm>
namespace bf {
constexpr u32 MAX_SPRITES = 8192;
static Pipe g_draw, g_light; static FxAtlas g_atlas; static bool g_atlas_read = false; static Buffer g_light_buf; static f64 g_now = 0; static u32 g_count = 0; static bool g_lit = false; static VkDeviceAddress g_list = 0; static Image g_fresh; static bool g_fresh_used = false;
const FxAtlas& fx_atlas() { return g_atlas; }
f64 fx_now() { return g_now; }
u32 fx_fresh() { return g_fresh_used ? g_fresh.tex : 0; }

// ---- the atlas ----
static void atlas_read() {
    g_atlas_read = true; Json j; if (!json_load("fx_atlas.json", j)) return;
    const f32 size = std::max(1.f, j["size"].num(2048)); g_atlas.cells.clear();
    for (const Json& s : j["sprites"].a) {
        FxAtlas::Cell c; c.name = s["name"].str(); const Json& r = s["rect"]; const f32 cols = std::max(1.f, s["cols"].num(1)), rows = std::max(1.f, s["rows"].num(1)); vec2 one{r[2].num(size) / cols, r[3].num(size) / rows}; c.frames = (u32)std::max(1.f, s["frames"].num(cols * rows));
        c.gpu.at = {r[0].num() / size, r[1].num() / size}; c.gpu.size = {one.x / size, one.y / size}; c.gpu.cols = cols; c.gpu.frames = (f32)c.frames; c.gpu.texels = one; c.round = c.name == "glow"; c.pane = c.name == "bullet_glass" || c.name == "crack"; g_atlas.cells.push_back(std::move(c));
    }
}
u16 fx_sprite(std::string_view name) {                      // position in the list of data/fx_atlas.json
    if (!g_atlas_read) atlas_read();
    for (size_t i = 0; i < g_atlas.cells.size(); i++) if (g_atlas.cells[i].name == name) return (u16)i;
    complain_once(strf("effect sprite \"%.*s\" is not in fx_atlas.json", (int)name.size(), name.data())); return NO_SPRITE;
}
static struct { u32 glow = 0, cover = 0, cell = 0; f32 cols = 1, frames = 1; } g_film;      // the fireball once more, large: "film" in fx_atlas.json
static void assets() {
    if (g_atlas.buf) buf_destroy(g_atlas.buf);
    atlas_read(); Json j; g_atlas.tex = g_atlas.tex_m = 0; if (g_atlas.cells.empty() || !json_load("fx_atlas.json", j)) return;
    if (u32 i = texture_ask(j["texture"].str("fx_atlas_a"))) g_atlas.tex = R.textures[i].img.tex;
    if (u32 i = texture_ask(j["normal"].str("fx_atlas_m"))) g_atlas.tex_m = R.textures[i].img.tex;
    g_film = {}; if (const Json& q = j["film"]; j.has("film")) if (const u16 cell = fx_sprite(q["of"].str()); cell != NO_SPRITE) if (const u32 a = texture_ask(q["glow"].str()), b = texture_ask(q["cover"].str()); a && b) g_film = {R.textures[a].img.tex, R.textures[b].img.tex, cell, std::max(1.f, q["cols"].num(1)), std::max(1.f, q["frames"].num(1))};
    std::vector<GpuFxCell> t; for (const FxAtlas::Cell& c : g_atlas.cells) t.push_back(c.gpu);
    g_atlas.buf = buf_create(t.size() * sizeof(GpuFxCell), Mem::Gpu, "effect pictures"); upload_buffer(g_atlas.buf, 0, t.data(), t.size() * sizeof(GpuFxCell)); upload_flush();
}

// ---- the list of this frame ----
static u32 halves(f32 a, f32 b) { return half_of(a) | (u32)half_of(b) << 16; }
static void frame(FrameCtx& f) {
    const FrameInput& in = *f.in; g_now = in.time; g_count = 0; g_lit = false; if (!g_atlas.tex || !g_atlas.buf) return;
    static std::vector<GpuSprite> list; static std::vector<std::pair<f32, u32>> order; list.clear(); order.clear(); const vec3 cam = in.cam.pos, fwd = rotate(in.cam.rot, {0, 0, -1}); const u32 cells = (u32)g_atlas.cells.size();
    auto put = [&](GpuSprite& s, vec4 color, vec3 middle, f32 radius) {
        const bool gun = s.flags & FX_VIEWMODEL; if (!(color.w > .002f) || !(radius > 0) || !std::isfinite(radius + middle.x + middle.y + middle.z + color.x + color.y + color.z) || (!gun && !sphere_in(f.planes, 5, middle, radius))) return;
        s.color_rg = halves(std::max(0.f, color.x), std::max(0.f, color.y)); s.color_ba = halves(std::max(0.f, color.z), std::min(color.w, 1.f)); if (color.w > 1.f && s.flags & FX_ADDITIVE) { s.color_rg = halves(color.x * color.w, color.y * color.w); s.color_ba = halves(color.z * color.w, 1.f); }
        order.emplace_back(gun ? -100.f - (f32)list.size() * .001f : dot(middle - cam, fwd), (u32)list.size()); list.push_back(s); g_lit |= (s.flags & FX_LIT) != 0; };
    for (const Sprite& q : in.sprites) {
        if (q.tex >= cells || q.size <= 0) continue;
        GpuSprite s{}; s.pos = q.pos; s.flags = (q.flags & 63u) | (u32)q.tex << FX_CELL_SHIFT; s.axis = q.axis; s.size = q.size; s.rot = q.rot; s.frame = std::max(0.f, q.frame); s.heat = q.heat; s.reach = q.flags & SPRITE_ADDITIVE && q.heat <= 0 ? q.size * .30f : std::min(q.size * .12f, .12f); f32 radius = q.size * .75f; if (q.flags & SPRITE_ADDITIVE && !(q.flags & (SPRITE_STRETCH | SPRITE_FLAT | SPRITE_LIT)) && g_atlas.cells[q.tex].round) { s.flags |= FX_GLOW; radius *= (f32)GLOW_WIDE; }
        if (q.flags & SPRITE_STRETCH) { const f32 l = length(q.axis), len = q.size * std::max(q.stretch, .01f); if (l < 1e-6f) continue; const vec3 d = q.axis * (len / l); s.pos = q.pos - d * .5f; s.axis = d; s.flags |= FX_LINE; radius = (len + q.size) * .5f; } else if (q.flags & SPRITE_FLAT && length2(q.axis) < 1e-10f) s.axis = {0, 1, 0};
        put(s, q.color, q.pos, radius);
    }
    for (const Beam& b : in.beams) {
        if (b.tex >= cells) continue;
        const vec3 d = b.b - b.a; const f32 len = length(d); if (len < 1e-4f) continue;
        GpuSprite s{}; s.pos = b.a; s.flags = (b.flags & 63u & ~(u32)(SPRITE_STRETCH | SPRITE_FLAT)) | FX_LINE | (g_atlas.cells[b.tex].round ? FX_EVEN : 0u) | (u32)b.tex << FX_CELL_SHIFT; s.axis = d; s.size = b.width; s.reach = b.width * .3f; put(s, b.color, b.a + d * .5f, (len + b.width) * .5f);
    }
    fx_pane_decals(list, cam, fwd, order); if (list.empty()) return;
    std::stable_sort(order.begin(), order.end(), [](const auto& a, const auto& b) { return a.first > b.first; }); const size_t skip = order.size() > MAX_SPRITES ? order.size() - MAX_SPRITES : 0;      // too many: the farthest ones are left out
    GpuSprite* out = frame_alloc_t<GpuSprite>(order.size() - skip, g_list); if (!out) return;
    for (size_t i = skip; i < order.size(); i++) *out++ = list[order[i].second];
    g_count = (u32)(order.size() - skip);
}
static void pass(FrameCtx& f, Stage s) {
    VkCommandBuffer c = f.cmd; constexpr VkPipelineStageFlags2 COMP = VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, VERT = VK_PIPELINE_STAGE_2_VERTEX_SHADER_BIT;
    if (s == Stage::ScreenLight && g_count && g_lit) {      // shadow maps and the light grid are ready
        PassScope ps(c, "particle light"); PushSpriteLight p{}; p.sprites = g_list; p.light = g_light_buf.addr; p.count = g_count; Barriers(c).buffers(VERT, VK_ACCESS_2_SHADER_READ_BIT, COMP, VK_ACCESS_2_SHADER_WRITE_BIT); bind(c, g_light); push(c, p); vk.CmdDispatch(c, (g_count + 63) / 64, 1, 1);
        Barriers(c).buffers(COMP, VK_ACCESS_2_SHADER_WRITE_BIT, VERT, VK_ACCESS_2_SHADER_READ_BIT);
    }
    if (s != Stage::Picture) return;
    g_fresh_used = g_count > 0 || rain_here(); if (!g_fresh_used) return;
    PassScope ps(c, "particles"); Barriers(c).add(R.hdr, use::color).add(g_fresh, use::color, true); Attach col[2] = {{R.hdr.view, VK_ATTACHMENT_LOAD_OP_LOAD, {}}, {g_fresh.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {}}};
    begin_draw(c, (u32)R.w, (u32)R.h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_LOAD, false); set_depth(c, true, false, VK_COMPARE_OP_GREATER_OR_EQUAL, VK_CULL_MODE_NONE); rain_draw(f);
    if (g_count) { bind(c, g_draw); PushSprites p{}; p.sprites = g_list; p.cells = g_atlas.buf.addr; p.light = g_light_buf.addr; p.tex = g_atlas.tex; p.tex_m = g_atlas.tex_m; p.count = g_count; p.film_glow = g_film.glow; p.film_cover = g_film.cover; p.film_cell = g_film.cell; p.film_cols = g_film.cols; p.film_frames = g_film.frames; push(c, p); vk.CmdDraw(c, 6, g_count, 0, 0); }
    end_draw(c); Barriers(c).add(g_fresh, use::sample);
}
static bool start() {
    GfxPipeDesc d{"fx_sprite.vert", "fx_sprite.frag", {FMT_HDR, VK_FORMAT_R8_UNORM}, FMT_DEPTH, Blend::Premul, "particles"}; d.blend_all = true; g_draw = pipe_graphics(d); g_light = pipe_compute("fx_light.comp"); g_light_buf = buf_create(MAX_SPRITES * sizeof(GpuSpriteLight), Mem::Gpu, "particle light"); return g_draw.h && g_light.h;
}
static void stop() { buf_destroy(g_light_buf); buf_destroy(g_atlas.buf); g_atlas = {}; g_atlas_read = false; g_count = 0; }
static void size(bool create) {
    if (g_fresh) img_destroy(g_fresh);
    g_fresh_used = false; if (create) { ImageDesc d{VK_FORMAT_R8_UNORM, (u32)R.w, (u32)R.h}; d.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT; d.name = "new in the picture"; g_fresh = img_create(d); }
}
const Part part_sprites{"particles", start, stop, size, assets, nullptr, frame, pass};
} // namespace bf
