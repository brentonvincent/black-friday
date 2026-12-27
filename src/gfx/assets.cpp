// Meshes, materials and textures: files -> one geometry pool, one material table, bindless images. Also the lookups of gfx.h.
#include "gfx/internal.h"
#include <atomic>
#include <chrono>
#include <future>
namespace bf {
Renderer R;
void complain_once(const std::string& what) { if (R.complained.emplace(what, true).second) LOGW("%s", what.c_str()); }

// ---- textures ------------------------------------------------------------------------------------------------------------------
static VkFormat vk_format(TexFormat f) {
    switch (f) {
        case TexFormat::RGBA8_SRGB: return VK_FORMAT_R8G8B8A8_SRGB; case TexFormat::RGBA8: return VK_FORMAT_R8G8B8A8_UNORM; case TexFormat::BC7_SRGB: return VK_FORMAT_BC7_SRGB_BLOCK; case TexFormat::BC7: return VK_FORMAT_BC7_UNORM_BLOCK;
        case TexFormat::BC5: return VK_FORMAT_BC5_UNORM_BLOCK; case TexFormat::BC4: return VK_FORMAT_BC4_UNORM_BLOCK; case TexFormat::BC6H: return VK_FORMAT_BC6H_UFLOAT_BLOCK; case TexFormat::RGBA16F: return VK_FORMAT_R16G16B16A16_SFLOAT; case TexFormat::R8: return VK_FORMAT_R8_UNORM; case TexFormat::BC1_SRGB: return VK_FORMAT_BC1_RGB_SRGB_BLOCK;
    }
    return VK_FORMAT_UNDEFINED;
}
static bool is_ui(std::string_view n) { return n.starts_with("ui/"); }
static VkFormat not_srgb(VkFormat f) { return f == VK_FORMAT_R8G8B8A8_SRGB ? VK_FORMAT_R8G8B8A8_UNORM : f == VK_FORMAT_BC7_SRGB_BLOCK ? VK_FORMAT_BC7_UNORM_BLOCK : f == VK_FORMAT_BC1_RGB_SRGB_BLOCK ? VK_FORMAT_BC1_RGB_UNORM_BLOCK : f; }
static u32 tex_limit(u32 less = R.tex_less) { u32 q = R.set.textures; return (q >= 2 ? 4096u : q == 1 ? 1024u : 512u) >> less; }
// Images that rest. A gun, a helicopter, a dog: each brings images of 2048, 16 to 21 MB, and there are more and more of them, but only what fills a good part of the picture needs that many dots. Images whose names start like
// this come in small and stay so until something that wears them is drawn larger than WAKE_PIXELS, or is in your own hands. Then a thread reads the full ones, and they take the place of the small ones between two pictures (textures_rest, below).
// They stay, also when the thing is gone, until REST_ROOM is full (a fifth more is allowed when all of them were just seen): then those that have not been large for the longest time become small again. With thirty guns the game needs no more memory than with fifteen.
constexpr std::string_view RESTING[] = {"wpn_", "att_", "eq_", "gunheli_", "tank_", "sentry_", "heli_", "robodog_", "dog_"}; constexpr u32 REST_SIZE = 512; constexpr f32 WAKE_PIXELS = 300; constexpr u64 REST_ROOM = 200ull << 20, REST_LEAST = 64ull << 20;      // REST_LEAST: also on a full card, so that the gun in your hands is never the one that has to stay small
struct RestGroup { std::string name; std::vector<std::string> images; f64 seen = -1e9; f32 size = 0; bool awake = false; };      // seen: when it was last large. size: how large it is in this picture, in pixels
static std::vector<RestGroup> g_rest; static std::unordered_map<std::string, u32> g_rest_of;
static std::string rest_name(std::string_view n) { for (auto p : RESTING) if (n.starts_with(p)) return std::string(n.substr(0, n.rfind('_'))); return {}; }      // "wpn_rifle_orm" -> "wpn_rifle"
static bool rests(std::string_view n) { const std::string g = rest_name(n); if (g.empty()) return false; auto it = g_rest_of.find(g); return it == g_rest_of.end() || !g_rest[it->second].awake; }
static u32 mips_to_skip(u32 w, u32 h, u32 mips, std::string_view name, u32 less) {      // texture quality: the biggest images lose their top level first, atlases keep one more because they hold many small pictures
    if (is_ui(name)) return 0;
    u32 big = std::max(w, h), cap = tex_limit(less); if (cap < 4096 && name.find("atlas") != std::string_view::npos) cap *= 2; if (cap > REST_SIZE && rests(name)) cap = REST_SIZE;
    u32 n = 0; while (n + 1 < mips && (big >> n) > cap && (std::min(w, h) >> n) > 4) n++; return n;
}
static std::string clean_tex_name(std::string_view n) { if (n.starts_with("tex/")) n.remove_prefix(4); if (n.ends_with(".bft")) n.remove_suffix(4); return std::string(n); }
struct LoadedTex { std::string name; TexData data; bool ok = false; std::string err; };
static void read_tex(LoadedTex& t) { std::vector<u8> d; if (!vfs_read("tex/" + t.name + ".bft", d)) { t.err = "not found"; return; } t.ok = tex_read(std::move(d), t.data, t.err); }
static vec3 bc7_or_rgba_average(const TexData& t); static void less_texture();      // below
static std::vector<std::string> g_again; static f64 g_ask_at = 0;      // for gfx_sharpen: textures that still have to come again, and when to look at the memory next
static u32 upload_tex(LoadedTex& t, u32 slot) {             // slot: replace this texture (quality change), 0 = new
    const TexHeader& h = t.data.head; u32 skip = mips_to_skip(h.width, h.height, h.mips, t.name, R.tex_less); VkFormat f = vk_format(h.format); if (is_ui(t.name)) f = not_srgb(f);      // interface images are blended as they are stored
    ImageDesc d{f, std::max(1u, h.width >> skip), std::max(1u, h.height >> skip)}; d.mips = h.mips - skip; d.layers = h.layers; d.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = t.name.c_str();
    TextureRec r; r.name = t.name; r.size = {(f32)h.width, (f32)h.height}; r.average = bc7_or_rgba_average(t.data); r.img = img_create(d); std::vector<UploadRegion> reg; for (auto& l : t.data.levels) if (l.mip >= skip) reg.push_back({l.mip - skip, l.layer, l.w, l.h, 1, t.data.bytes.data() + l.off, l.size});
    upload_image(r.img, reg); R.tex_info[r.img.tex] = {r.size.x, r.size.y, f != not_srgb(f) ? 1.f : 0.f};
    if (slot) {                                             // same bindless slot as before, so materials and everyone holding a TexId keep working
        Image& old = R.textures[slot].img; rebind_texture(old.tex, r.img.view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL); R.tex_info[old.tex] = R.tex_info[r.img.tex]; R.tex_info.erase(r.img.tex); std::swap(old.tex, r.img.tex); if (old) img_destroy(old); else unbind_texture(old.tex); r.asked = R.textures[slot].asked; R.textures[slot] = std::move(r); return slot;
    }
    R.textures.push_back(std::move(r)); u32 i = (u32)R.textures.size() - 1; R.tex_by_name[t.name] = i; return i;
}
u32 texture_load(const std::string& raw) {
    if (raw.empty()) return 0;
    std::string n = clean_tex_name(raw); auto it = R.tex_by_name.find(n); if (it != R.tex_by_name.end() && (!it->second || R.textures[it->second].img)) return it->second;
    const u32 slot = it != R.tex_by_name.end() ? it->second : 0; LoadedTex t; t.name = n; read_tex(t); if (!t.ok) { complain_once("texture tex/" + n + ".bft: " + t.err); if (!slot) R.tex_by_name[n] = 0; return 0; }
    return upload_tex(t, slot);
}
u32 texture_ask(const std::string& name) { const u32 i = texture_load(name); if (i) R.textures[i].asked = true; return i; }
// Another map is coming: an image that nothing there wears leaves the card. Its place in the table stays, so whoever holds its TexId sees plain white until somebody needs it again.
static void tex_drop(TextureRec& t) { if (!t.img) return; Image gone = t.img; const u32 place = gone.tex; gone.tex = 0; rebind_texture(place, R.white.view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL); img_destroy(gone); t.img = {}; t.img.tex = place; }
constexpr u64 KEEP_FREE = 600ull << 20;                     // for what comes after the textures: models, the level's light, ray tracing, effects
constexpr u32 LESS_MAX = 3;
static bool short_of_memory() { u64 used, budget; gpu_memory_stats(used, budget); return used + KEEP_FREE > budget + gpu_memory_gaps(); }
static void load_textures(const std::vector<std::string>& names, bool replace, const std::function<void(f32)>& progress) {      // in batches, so memory use stays flat
    constexpr size_t BATCH = 24; std::string missing; size_t n_missing = 0;
    for (size_t at = 0; at < names.size(); at += BATCH) {
        size_t n = std::min(BATCH, names.size() - at); std::vector<LoadedTex> b(n); for (size_t i = 0; i < n; i++) b[i].name = names[at + i];
        parallel_for((int)n, 1, [&](int s, int e) { for (int i = s; i < e; i++) read_tex(b[(size_t)i]); });
        for (auto& t : b) { auto it = R.tex_by_name.find(t.name); if (!t.ok) { if (t.err != "not found") LOGE("texture tex/%s.bft: %s", t.name.c_str(), t.err.c_str()); else if (n_missing++ < 12) missing += (missing.empty() ? "" : ", ") + t.name; if (it == R.tex_by_name.end()) R.tex_by_name[t.name] = 0; continue; } if (replace && it != R.tex_by_name.end() && it->second) upload_tex(t, it->second); else if (it == R.tex_by_name.end()) upload_tex(t, 0); else if (it->second && !R.textures[it->second].img) upload_tex(t, it->second); t.data = {}; }
        if ((!replace || at + n == names.size()) && R.tex_less < LESS_MAX && short_of_memory()) less_texture();      // loads the ones that are there again, smaller, and the rest follows in that size
        progress((f32)(at + n) / (f32)names.size());
    }
    if (n_missing) LOGW("%zu textures are not in data/tex yet, plain colors are used instead: %s%s", n_missing, missing.c_str(), n_missing > 12 ? ", ..." : "");
}
// Average color of the smallest useful mip: used for bounced light and as a stand-in when a ray hits something far away. BC7 mode 5/6 endpoints would need a decoder, so the cooker stores a 1x1 last mip and we read its single block.
static u32 bits(const u8* b, u32& at, u32 n) { u32 v = 0; for (u32 i = 0; i < n; i++, at++) v |= (u32)(b[at >> 3] >> (at & 7) & 1) << i; return v; }
static vec3 bc7_or_rgba_average(const TexData& t) {
    const TexLevel& l = t.levels.back(); const u8* p = t.bytes.data() + l.off; f32 c[3] = {.5f, .5f, .5f}; bool srgb = t.head.format == TexFormat::BC7_SRGB || t.head.format == TexFormat::RGBA8_SRGB;
    if (t.head.format == TexFormat::RGBA8 || t.head.format == TexFormat::RGBA8_SRGB) for (int i = 0; i < 3; i++) c[i] = p[i] / 255.f;
    else if (t.head.format == TexFormat::BC7 || t.head.format == TexFormat::BC7_SRGB) {
        u32 mode = 0; while (mode < 8 && !(p[0] >> mode & 1)) mode++;
        if (mode == 6) { u32 at = 7, e[3][2]; for (auto& k : e) { k[0] = bits(p, at, 7); k[1] = bits(p, at, 7); } at += 14; u32 p0 = bits(p, at, 1), p1 = bits(p, at, 1); for (int i = 0; i < 3; i++) c[i] = ((e[i][0] << 1 | p0) + (e[i][1] << 1 | p1)) / 510.f; }
        else if (mode == 5) { u32 at = 6, rot = bits(p, at, 2), e[3][2]; for (auto& k : e) { k[0] = bits(p, at, 7); k[1] = bits(p, at, 7); } if (!rot) for (int i = 0; i < 3; i++) c[i] = (f32)(e[i][0] + e[i][1]) / 254.f; }
    }
    if (srgb) for (f32& v : c) v = v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f);
    return {c[0], c[1], c[2]};
}
static void less_texture() { upload_flush(); u64 used, budget; gpu_memory_stats(used, budget); R.tex_less++; LOGW("video memory is short (%llu of %llu MB in use): no texture is larger than %u now", (unsigned long long)(used >> 20), (unsigned long long)(budget >> 20), tex_limit()); textures_reload(); upload_flush(); }
// Creates something big. If it did not fit on the card, the textures shrink until it does.
void make_room(const std::function<void()>& create) { create(); while (gpu_memory_spilled() && R.tex_less < LESS_MAX && !R.textures.empty()) { less_texture(); create(); } }
static void rest_stop();                                    // below
void textures_reload() { rest_stop(); g_again.clear(); std::vector<std::string> n; for (size_t i = 1; i < R.textures.size(); i++) if (R.textures[i].img && !R.textures[i].name.empty() && R.textures[i].name[0] != '*' && !is_ui(R.textures[i].name)) n.push_back(R.textures[i].name); load_textures(n, true, [](f32) {}); }

// ---- sharper again ----
// While the game started, another program may have held the memory of the card, so the textures came in small. When there is room again the full ones take their place, a few megabytes per picture: the player only sees that everything gets sharper.
static bool from_file(const TextureRec& t) { return t.img && !t.name.empty() && t.name[0] != '*' && !is_ui(t.name); }
static u64 with_mips(const TextureRec& t, u64 w, u64 h) { bool packed = false; const u64 b = format_block_bytes(t.img.fmt, packed); return w * h * t.img.layers * b * 4 / (packed ? 48 : 3); }
static u64 takes(const TextureRec& t) { return from_file(t) ? with_mips(t, t.img.w, t.img.h_) : 0; }      // bytes on the card now
static u64 takes(const TextureRec& t, u32 less) {           // and when the limit has been halved `less` times
    if (!from_file(t)) return 0;
    const u32 w = (u32)t.size.x, h = (u32)t.size.y, n = mips_to_skip(w, h, 32, t.name, less); return with_mips(t, std::max(1u, w >> n), std::max(1u, h >> n));
}
bool gfx_sharpen(u64 budget) {
    if (!R.ready || (g_again.empty() && (!R.tex_less || time_now() < g_ask_at))) return false;
    if (g_again.empty()) {                                  // the largest size that leaves enough free for everything else
        g_ask_at = time_now() + 2; u64 used, all, now = 0; gpu_memory_stats(used, all); for (auto& t : R.textures) now += takes(t);
        u32 less = 0; for (; less < R.tex_less; less++) { u64 want = 0; for (auto& t : R.textures) want += std::max(takes(t), takes(t, less)); if (used - std::min(used, now) + want + KEEP_FREE <= all) break; }
        if (less == R.tex_less) return false;
        for (auto& t : R.textures) if (takes(t, less) > takes(t)) g_again.push_back(t.name);
        R.tex_less = less; LOGI("video memory is free again (%llu of %llu MB in use): textures up to %u, %zu of them come again", (unsigned long long)(used >> 20), (unsigned long long)(all >> 20), tex_limit(), g_again.size());
    }
    gpu_wait_idle(); const u64 slow = gpu_memory_spilled();
    for (u64 done = 0; !g_again.empty() && done < budget && gpu_memory_spilled() <= slow;) {
        LoadedTex t; t.name = std::move(g_again.back()); g_again.pop_back(); auto it = R.tex_by_name.find(t.name); if (it == R.tex_by_name.end() || !it->second) continue;
        read_tex(t); if (t.ok) { upload_tex(t, it->second); done += takes(R.textures[it->second]); }
    }
    if (gpu_memory_spilled() > slow) { g_again.clear(); R.tex_less = std::min(R.tex_less + 1, LESS_MAX); g_ask_at = time_now() + 60; }      // somebody else took the room meanwhile: stay with what there is
    upload_flush(); return true;
}

// ---- images that rest (the rule stands at mips_to_skip) ----
static std::vector<std::vector<u32>> g_mesh_rest;           // for every mesh the groups its materials wear
static std::future<std::vector<LoadedTex>> g_rest_read; static std::vector<std::pair<u32, bool>> g_rest_turn;      // what the thread is reading, and for whom: true = wakes up, false = goes to sleep
static std::vector<LoadedTex> g_rest_got;                  // read, and now on their way to the card: one image per picture. All at once took 32 to 52 ms when a tank came
static void rest_stop() { if (g_rest_read.valid()) g_rest_read.wait(); g_rest_read = {}; g_rest_turn.clear(); g_rest_got.clear(); }
static u64 rest_bytes(const RestGroup& g) { u64 sum = 0; for (auto& n : g.images) { const auto it = R.tex_by_name.find(n); if (it == R.tex_by_name.end() || !it->second) continue; const TextureRec& t = R.textures[it->second]; u32 w = (u32)t.size.x, h = (u32)t.size.y; while (std::max(w, h) > tex_limit()) { w = std::max(1u, w / 2); h = std::max(1u, h / 2); } sum += with_mips(t, w, h); } return sum; }      // awake
static void rest_build() {                                  // after the models: who wears what
    rest_stop(); for (auto& g : g_rest) g.images.clear();
    for (auto& t : R.textures) if (std::string n = from_file(t) ? rest_name(t.name) : ""; !n.empty()) { auto [it, fresh] = g_rest_of.emplace(n, (u32)g_rest.size()); if (fresh) { g_rest.push_back({}); g_rest.back().name = n; } g_rest[it->second].images.push_back(t.name); }
    g_mesh_rest.assign(R.meshes.size(), {});
    for (size_t i = 0; i < R.meshes.size(); i++) for (const MeshLodRec& l : R.meshes[i].lods) for (u32 k = 0; k < l.sub_count; k++) { const MaterialDesc& d = R.mats[R.subs[l.first_sub + k].material].desc; for (const std::string* s : {&d.albedo, &d.normal, &d.orm, &d.emissive}) if (auto it = g_rest_of.find(rest_name(clean_tex_name(*s))); it != g_rest_of.end() && std::find(g_mesh_rest[i].begin(), g_mesh_rest[i].end(), it->second) == g_mesh_rest[i].end()) g_mesh_rest[i].push_back(it->second); }
}
static std::vector<u32> g_rest_spots;                       // things that stand in the level and wear such images: indices into R.map.inst
void textures_rest_map() { g_rest_spots.clear(); for (size_t i = 0; i < R.map.inst.size(); i++) if (const u32 m = R.map.inst[i].mesh; m < g_mesh_rest.size() && !g_mesh_rest[m].empty()) g_rest_spots.push_back((u32)i); }
void textures_rest(const FrameInput& in) {                  // before every picture
    if (g_rest.empty()) return;
    const f64 now = time_now(); const f32 per_meter = (f32)R.h / (2.f * std::tan(clampf(in.cam.fov_y, .05f, 3.f) * .5f)); const vec3 ahead = rotate(in.cam.rot, {0, 0, -1}); for (auto& g : g_rest) g.size = 0;
    auto look = [&](u32 mesh, vec3 center, f32 r, bool in_hands) {
        const vec3 to = center - in.cam.pos; if (!std::isfinite(to.x + to.y + to.z + r) || dot(to, ahead) < -r) return;
        const f32 px = 2.f * r * per_meter / std::max(.05f, length(to) - r * .5f) + (in_hands ? WAKE_PIXELS + 1 : 0); for (u32 g : g_mesh_rest[mesh]) g_rest[g].size = std::max(g_rest[g].size, px);
    };
    for (const DrawItem& d : in.draws) if (d.mesh < g_mesh_rest.size() && !g_mesh_rest[d.mesh].empty()) { const aabb& b = R.meshes[d.mesh].info.bounds; look(d.mesh, mul_point(d.xform, b.center()), length(b.half()) * length(mul_dir(d.xform, {0, 1, 0})), d.flags & DRAW_VIEWMODEL); }
    for (u32 i : g_rest_spots) if (i < R.map.inst.size()) look(R.map.inst[i].mesh, R.map.inst[i].center, R.map.inst[i].radius, false);
    for (auto& g : g_rest) if (g.size > WAKE_PIXELS) g.seen = now;
    for (const bool at_once = R.headless && !R.rest_by_thread;;) {      // pictures without a window (tests, tools, films) show the full images from the first one on
        if (g_rest_got.empty() && !g_rest_read.valid()) {
            int best = -1; for (size_t i = 0; i < g_rest.size(); i++) if (!g_rest[i].awake && g_rest[i].size > WAKE_PIXELS && !g_rest[i].images.empty() && (best < 0 || g_rest[i].size > g_rest[(size_t)best].size)) best = (int)i;
            if (best < 0) return;
            u64 used, all, sum = 0; gpu_memory_stats(used, all); for (auto& g : g_rest) if (g.awake) sum += rest_bytes(g); constexpr u64 AIR = 96ull << 20; const u64 room = std::clamp(sum + (all > used + AIR ? all - used - AIR : 0), REST_LEAST, REST_ROOM); sum += rest_bytes(g_rest[(size_t)best]); g_rest_turn = {{(u32)best, true}};
            while (sum > room) {                            // somebody has to make room: whoever has not been large for the longest time, but nobody of the last few seconds
                int old = -1; for (size_t i = 0; i < g_rest.size(); i++) if (g_rest[i].awake && now - g_rest[i].seen > 8 && (old < 0 || g_rest[i].seen < g_rest[(size_t)old].seen) && std::find(g_rest_turn.begin(), g_rest_turn.end(), std::pair<u32, bool>{(u32)i, false}) == g_rest_turn.end()) old = (int)i;
                if (old < 0) break;
                sum -= std::min(sum, rest_bytes(g_rest[(size_t)old])); g_rest_turn.push_back({(u32)old, false});
            }
            if (sum > room + room / 5) { g_rest_turn.clear(); return; }      // everything that is awake is being looked at: it stays small for now
            std::vector<std::string> names; for (auto& [i, up] : g_rest_turn) names.insert(names.end(), g_rest[i].images.begin(), g_rest[i].images.end());
            auto read = [names] { std::vector<LoadedTex> t(names.size()); for (size_t i = 0; i < names.size(); i++) { t[i].name = names[i]; read_tex(t[i]); } return t; };
            if (!at_once) try { g_rest_read = std::async(std::launch::async, read); } catch (...) {}      // no thread left: read it here
            if (!g_rest_read.valid()) g_rest_read = std::async(std::launch::deferred, read);
        }
        if (g_rest_got.empty()) {
            if (g_rest_read.wait_for(std::chrono::seconds(0)) == std::future_status::timeout) return;
            try { g_rest_got = g_rest_read.get(); } catch (...) { complain_once("no memory to read larger images"); }
            for (auto& [i, up] : g_rest_turn) g_rest[i].awake = up; g_rest_turn.clear(); g_rest_read = {};
        }
        gpu_wait_idle(); while (!g_rest_got.empty()) { LoadedTex t = std::move(g_rest_got.back()); g_rest_got.pop_back(); if (auto it = R.tex_by_name.find(t.name); t.ok && it != R.tex_by_name.end() && it->second) { upload_tex(t, it->second); if (!at_once) break; } }      // from the back: whoever makes room comes first
        upload_flush(); if (!at_once) return;
    }
}

// ---- materials --------------------------------------------------------------------------------------------------------------------
static bool g_only_there = false;                           // for materials that nothing on this map wears: they take the images that are here already and ask for no other
static u32 tex_there(const std::string& n) { const auto it = R.tex_by_name.find(clean_tex_name(n)); return it != R.tex_by_name.end() && R.textures[it->second].img ? it->second : 0; }
static u32 tex_slot(const std::string& n, vec3* avg = nullptr) { u32 i = g_only_there ? tex_there(n) : texture_load(n); if (!i) return 0; if (avg) *avg = R.textures[i].average; return R.textures[i].img.tex; }
static u32 material_flags(const MaterialDesc& d) { return (d.mode == MatMode::Mask ? MF_MASK : d.mode == MatMode::Blend ? MF_BLEND : d.mode == MatMode::Glass ? MF_GLASS : 0u) | (d.name == "optic_glass" ? MF_OPTIC : d.name == "arch_grating" ? MF_GRATE : 0u) | (d.two_sided ? MF_TWO_SIDED : 0u) | (d.tint_from == TintFrom::Vertex ? MF_TINT_VERTEX : d.tint_from == TintFrom::Alpha ? MF_TINT_ALPHA : d.tint_from == TintFrom::Off ? MF_TINT_OFF : 0u); }
static void material_to_gpu(MaterialRec& m) {
    const MaterialDesc& d = m.desc; GpuMaterial& g = m.gpu; g = {}; vec3 aa{1, 1, 1}, ao{1, 1, 1}; g.albedo = tex_slot(d.albedo, &aa); g.normal = tex_slot(d.normal); g.orm = tex_slot(d.orm, &ao); g.emissive = tex_slot(d.emissive); g.detail = tex_slot(d.detail); g.macro = tex_slot(d.macro);
    g.flags = material_flags(d);
    g.surface = (u32)d.surface; g.tint = !d.albedo.empty() && !g.albedo ? d.tint * .35f : d.tint; g.rough = d.rough; g.glow = d.emissive_color * d.emissive_scale; g.metal = d.metal; if (!d.orm.empty() && !g.orm) { g.rough = std::min(d.rough, 1.f) * .6f; g.metal = 0; }      // the _orm image is not there yet: plain, but not mirror-like
    g.normal_scale = d.normal_scale; g.uv_scale = d.uv_scale; g.clearcoat = d.clearcoat; g.sheen = d.sheen; g.wet = d.wet; g.macro_scale = 1.f / d.macro_m; g.cutoff = d.cutoff; g.detail_scale = d.detail_scale; g.avg_albedo = d.tint * aa; g.avg_rough = sat(d.rough * ao.y);
}
static MaterialRec error_material() { MaterialRec e; e.desc.name = "*error"; material_to_gpu(e); e.gpu.flags = MF_ERROR; return e; }
u32 material_find(std::string_view name) {
    if (auto it = R.mat_by_name.find(std::string(name)); it != R.mat_by_name.end()) return it->second;
    complain_once(strf("material \"%.*s\" is not in any data/materials/*.json", (int)name.size(), name.data())); return 0;
}

// ---- meshes -----------------------------------------------------------------------------------------------------------------------------
static std::vector<vec3> g_pos; static std::vector<std::array<u32, 2>> g_nt; static std::vector<GpuAttr> g_attr; static std::vector<u32> g_index; static std::vector<VertexSkin> g_skin; static std::vector<GpuMesh> g_gmesh; static std::vector<GpuLod> g_glod;      // CPU side of the pool, freed after upload
u32 mesh_add(const MeshData& m) {
    MeshRec r; r.info.name = m.name; r.info.skeleton = std::string(m.head.skeleton); r.info.skinned = m.head.flags & MESH_SKINNED; r.info.sockets = m.sockets; r.vertex_base = (u32)g_pos.size(); r.lightmap_uv = m.head.flags & MESH_LIGHTMAP_UV; r.area = m.head.surface_area_m2;
    for (int i = 0; i < 3; i++) { r.info.bounds.lo[i] = m.head.lo[i]; r.info.bounds.hi[i] = m.head.hi[i]; }
    u32 index_base = (u32)g_index.size(), first_lod = (u32)g_glod.size(); std::vector<std::string> names;      // bit k of submesh_mask = k-th material of the most detailed LOD
    for (u32 s = 0; s < m.lods[0].submesh_count; s++) names.emplace_back(m.subs[m.lods[0].first_submesh + s].material);
    r.info.submeshes = names;
    for (size_t li = 0; li < std::min<size_t>(m.lods.size(), MAX_LODS); li++) {
        const MeshLod& l = m.lods[li]; MeshLodRec lr{(u32)R.subs.size(), 0, 0, 0, l.max_distance}; u32 lo = ~0u, hi = 0;
        for (u32 s = 0; s < l.submesh_count; s++) {
            const SubMesh& sm = m.subs[l.first_submesh + s]; if (!sm.index_count) continue;
            if (lr.sub_count >= MAX_SUBS) { complain_once("mesh " + m.name + " has more than 256 materials, the rest is left out"); break; }
            u32 bit = s; for (u32 k = 0; li && k < names.size(); k++) if (names[k] == sm.material) bit = k;
            u32 mat = material_find(sm.material); R.subs.push_back({index_base + sm.first_index, sm.index_count, (i32)r.vertex_base, mat, std::min(bit, 63u)}); lr.sub_count++; if (li == 0) r.info.tris += sm.index_count / 3; if (R.mats[mat].gpu.flags & MF_SEE_THROUGH) r.see_through = true;
            for (u32 k = 0; k < sm.index_count; k++) { u32 v = m.indices[sm.first_index + k]; lo = std::min(lo, v); hi = std::max(hi, v); }
        }
        if (!lr.sub_count) continue;
        lr.first_vertex = r.vertex_base + lo; lr.vertex_count = hi - lo + 1; r.lods.push_back(lr); g_glod.push_back({lr.first_sub, lr.sub_count, li + 1 == std::min<size_t>(m.lods.size(), MAX_LODS) ? 1e9f : lr.max_dist, lr.first_vertex, lr.vertex_count});
    }
    for (const Vertex& v : m.verts) { g_pos.push_back({v.pos[0], v.pos[1], v.pos[2]}); std::array<u32, 2> nt; std::memcpy(&nt[0], v.normal_oct, 4); std::memcpy(&nt[1], v.tangent_oct, 4); g_nt.push_back(nt); GpuAttr a; a.uv0 = {v.uv0[0], v.uv0[1]}; std::memcpy(&a.uv1, v.uv1, 4); a.color = 0; g_attr.push_back(a); }
    for (size_t i = 0; i < m.extra.size(); i++) std::memcpy(&g_attr[r.vertex_base + i].color, m.extra[i].color, 4);
    if (r.info.skinned) { r.skin_base = (u32)g_skin.size(); g_skin.insert(g_skin.end(), m.skin.begin(), m.skin.end()); for (size_t v = 0; v < m.skin.size(); v++) for (int k = 0; k < 4; k++) if (m.skin[v].weight[k]) { u32 j = m.skin[v].joint[k]; r.bones = std::max(r.bones, j + 1); if (r.bone_box.size() <= j) r.bone_box.resize(j + 1); r.bone_box[j].add(vec3{m.verts[v].pos[0], m.verts[v].pos[1], m.verts[v].pos[2]}); } }
    g_index.insert(g_index.end(), m.indices.begin(), m.indices.end()); g_gmesh.push_back({r.info.bounds.lo, first_lod, r.info.bounds.hi, (u32)r.lods.size()});
    u32 id = (u32)R.meshes.size(); if (R.mesh_by_name.count(m.name)) LOGW("mesh %s exists twice", m.name.c_str()); R.mesh_by_name[m.name] = id; R.meshes.push_back(std::move(r)); return id;
}
static void mesh_absent(const std::string& name) { MeshRec r; r.info.name = name; r.info.bounds = {{0, 0, 0}, {0, 0, 0}}; r.absent = !name.empty(); g_gmesh.push_back({{0, 0, 0}, 0, {0, 0, 0}, 0}); if (!name.empty()) R.mesh_by_name[name] = (u32)R.meshes.size(); R.meshes.push_back(std::move(r)); }      // keeps its number, so a MeshId means the same thing on every map
static void add_quad(MeshData& m, vec3 c, vec3 u, vec3 v, f32 uv_u, f32 uv_v) {      // u x v = outside
    u32 b = (u32)m.verts.size(); vec3 n = normalize(cross(u, v)), t = normalize(u);
    for (int k = 0; k < 4; k++) { f32 a = k == 1 || k == 2 ? 1.f : -1.f, d = k >= 2 ? 1.f : -1.f; Vertex x{}; vec3 p = c + u * a + v * d; x.pos[0] = p.x; x.pos[1] = p.y; x.pos[2] = p.z; oct_encode(n, x.normal_oct); oct_encode(t, x.tangent_oct); x.uv0[0] = (a * .5f + .5f) * uv_u; x.uv0[1] = (1 - (d * .5f + .5f)) * uv_v; x.uv1[0] = (u16)((a * .5f + .5f) * 65535); x.uv1[1] = (u16)((d * .5f + .5f) * 65535); m.verts.push_back(x); m.extra.push_back({{255, 0, 0, 255}}); }
    for (u32 i : {0u, 1u, 2u, 0u, 2u, 3u}) m.indices.push_back(b + i);
}
static void finish_mesh(MeshData& m, const char* material) {
    aabb b; for (auto& v : m.verts) b.add(vec3{v.pos[0], v.pos[1], v.pos[2]}); for (int i = 0; i < 3; i++) { m.head.lo[i] = b.lo[i]; m.head.hi[i] = b.hi[i]; }
    m.head.magic = BFM_MAGIC; m.head.flags |= MESH_VERTEX_COLOR; SubMesh s{0, (u32)m.indices.size(), {}}; std::snprintf(s.material, sizeof s.material, "%s", material); m.subs = {s}; m.lods = {{0, 1, 1e9f}};
}
static void add_builtin_meshes() {                          // "*error" is id 1 on purpose; the others are handy for tests and tools: 1 m box and ball (origin at the bottom center) and an 80 m floor with UVs in meters
    auto box = [](const char* name, const char* mat) { MeshData m; m.name = name; for (int a = 0; a < 3; a++) for (f32 s : {-1.f, 1.f}) { vec3 n, u, v; n[a] = s; u[(a + 1) % 3] = .5f; v[(a + 2) % 3] = .5f * s; if (a == 0) std::swap(u, v), u = u * s, v = v * s; add_quad(m, vec3{0, .5f, 0} + n * .5f, u, v, 1, 1); } finish_mesh(m, mat); return m; };
    mesh_add(box("*error", "*error")); mesh_add(box("*box", "plastic_tint")); if (R.material_samples) for (size_t i = 1; i < R.mats.size(); i++) { std::string n = R.mats[i].desc.name; mesh_add(box(("*box:" + n).c_str(), n.c_str())); }
    MeshData b; b.name = "*ball"; const int U = 48, V = 24; for (int y = 0; y <= V; y++) for (int x = 0; x <= U; x++) { f32 a = (f32)x / U * TAU, e = (f32)y / V * PI; vec3 n{std::sin(e) * std::cos(a), std::cos(e), -std::sin(e) * std::sin(a)}; Vertex q{}; vec3 p = n * .5f + vec3{0, .5f, 0}; q.pos[0] = p.x; q.pos[1] = p.y; q.pos[2] = p.z; oct_encode(n, q.normal_oct); oct_encode({-std::sin(a), 0, -std::cos(a)}, q.tangent_oct); q.uv0[0] = (f32)x / U * 3; q.uv0[1] = (f32)y / V * 1.5f; b.verts.push_back(q); b.extra.push_back({{255, 0, 0, 255}}); }
    for (u32 y = 0; y < (u32)V; y++) for (u32 x = 0; x < (u32)U; x++) { u32 i = y * (U + 1) + x, w = U + 1; for (u32 k : {i, i + w, i + w + 1, i, i + w + 1, i + 1}) b.indices.push_back(k); }
    finish_mesh(b, "plastic_tint"); mesh_add(b); if (R.material_samples) for (size_t i = 1; i < R.mats.size(); i++) { MeshData q = b; q.name = "*ball:" + R.mats[i].desc.name; finish_mesh(q, R.mats[i].desc.name.c_str()); mesh_add(q); }
    MeshData f; f.name = "*floor"; add_quad(f, {0, 0, 0}, {40, 0, 0}, {0, 0, -40}, 80, 80); finish_mesh(f, "concrete_polished"); mesh_add(f); if (R.material_samples) for (size_t i = 1; i < R.mats.size(); i++) { MeshData q = f; q.name = "*floor:" + R.mats[i].desc.name; finish_mesh(q, R.mats[i].desc.name.c_str()); mesh_add(q); }
}

// ---- loading everything ------------------------------------------------------------------------------------------------------------------------
bool assets_init() {
    R.textures.clear(); R.textures.push_back({}); u32 px = 0xffffffff; ImageDesc d{VK_FORMAT_R8G8B8A8_UNORM, 1, 1}; d.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = "white"; R.white = img_create(d);      // must be the first image ever made: slot 0 means "no texture" and has to be white
    BF_ASSERT(R.white.tex == 0); UploadRegion r{0, 0, 1, 1, 1, &px, 4}; upload_image(R.white, {&r, 1}); px = 0xff000000; d.name = "black"; R.black = img_create(d); upload_image(R.black, {&r, 1}); upload_flush(); return true;
}
template <class T> static void to_gpu(Buffer& b, const std::vector<T>& v, const char* name, u64 extra = 0) { b = buf_create(v.size() * sizeof(T) + extra, Mem::Gpu, name); if (!v.empty()) upload_buffer(b, 0, v.data(), v.size() * sizeof(T)); }
bool assets_fit(const char* map) { return R.pos && R.asset_map == LoadList::name_of(map); }
bool assets_load(const std::function<void(f32, const char*)>& progress, const char* map) {
    f64 t0 = time_now(); auto say = [&](f32 p, const char* w) { if (progress) progress(p, w); }; say(0, "materials"); const LoadList list(map); R.asset_map = list.map;
    if (R.pos) { map_unload(); for (Buffer* b : {&R.pos, &R.nt, &R.attr, &R.index, &R.skin, &R.prev_pos, &R.meshes_buf, &R.lods_buf, &R.subs_buf, &R.mats_buf}) buf_destroy(*b); for (auto it = R.tex_by_name.begin(); it != R.tex_by_name.end();) it = it->second ? std::next(it) : R.tex_by_name.erase(it); }      // loading again: look for files that were missing
    std::vector<MaterialDesc> desc; materials_read_all(desc); R.mats.clear(); R.mat_by_name.clear(); R.mats.push_back(error_material()); R.mat_by_name["*error"] = 0;
    // Models of the map, in the order of their names. What it does not need keeps its place in the table without a shape. take(name, shape): without a shape it is not needed here, and without a name it is damaged.
    const std::vector<std::string> files = vfs_list("mesh", ".bfm"); auto name_of = [&](size_t i) { return files[i].substr(5, files[i].size() - 9); };
    auto each_model = [&](f32 from, f32 to, const std::function<void(const std::string&, MeshData*)>& take) {
        constexpr size_t BATCH = 32; for (size_t at = 0; at < files.size(); at += BATCH) {
            size_t n = std::min(BATCH, files.size() - at); std::vector<MeshData> b(n); std::vector<std::string> err(n); std::vector<u8> here(n, 0); for (size_t i = 0; i < n; i++) here[i] = list.mesh(name_of(at + i));
            parallel_for((int)n, 1, [&](int s, int e) { for (int i = s; i < e; i++) if (here[(size_t)i]) { std::vector<u8> d; const std::string& f = files[at + (size_t)i]; if (!vfs_read(f, d)) err[(size_t)i] = "cannot be read"; else mesh_read(d, b[(size_t)i], err[(size_t)i]); } });
            for (size_t i = 0; i < n; i++) { if (!err[i].empty()) { LOGE("%s: %s", files[at + i].c_str(), err[i].c_str()); take("", nullptr); continue; } b[i].name = name_of(at + i); take(b[i].name, here[i] ? &b[i] : nullptr); b[i] = {}; }
            say(from + (to - from) * (f32)(at + n) / (f32)files.size(), "models");
        }
    };
    // The store wears every material that is not another map's own. Any other map only those of its models, so they are read first.
    std::vector<MeshData> read; std::vector<std::string> all; std::unordered_map<std::string, bool> worn;
    if (list.store) for (auto& d : desc) worn[d.name] = !list.foreign(d.name);
    else { for (const char* n : {"plastic_tint", "concrete_polished"}) worn[n] = true; each_model(.05f, .35f, [&](const std::string& n, MeshData* m) { all.push_back(n); if (!m) return; for (const SubMesh& s : m->subs) worn[s.material] = true; read.push_back(std::move(*m)); }); }
    std::vector<std::string> need; std::unordered_map<std::string, bool> seen; auto want = [&](const std::string& n) { std::string c = clean_tex_name(n); if (c.empty() || seen.count(c)) return; seen[c] = true; const auto it = R.tex_by_name.find(c); if (it == R.tex_by_name.end() || (it->second && !R.textures[it->second].img)) need.push_back(c); };
    for (auto& d : desc) if (worn[d.name]) for (const std::string* s : {&d.albedo, &d.normal, &d.orm, &d.emissive, &d.detail, &d.macro}) want(*s);
    for (const std::string& p : vfs_list("tex/ui", ".bft")) want(p);
    if (R.textures.size() > 1) { rest_stop(); g_again.clear(); size_t gone = 0; for (TextureRec& t : R.textures) if (from_file(t) && !t.asked && !seen.count(t.name)) { tex_drop(t); gone++; } if (gone) LOGI("%zu images of the last map left the card", gone); }
    load_textures(need, false, [&](f32 p) { say((list.store ? .05f : .35f) + .6f * p, "textures"); });
    for (auto& d : desc) { MaterialRec m; g_only_there = !worn[d.name]; m.desc = std::move(d); material_to_gpu(m); R.mat_by_name[m.desc.name] = (u32)R.mats.size(); R.mats.push_back(std::move(m)); } g_only_there = false;
    R.meshes.clear(); R.mesh_by_name.clear(); R.subs.clear(); R.meshes.push_back({}); R.meshes[0].info.name = ""; g_gmesh.push_back({}); add_builtin_meshes();
    if (list.store) { say(.65f, "models"); each_model(.65f, .95f, [](const std::string& n, MeshData* m) { if (m) mesh_add(*m); else mesh_absent(n); }); }
    else { size_t k = 0; for (const std::string& n : all) if (k < read.size() && read[k].name == n) { mesh_add(read[k]); read[k++] = {}; } else mesh_absent(n); }
    R.static_verts = (u32)g_pos.size(); to_gpu(R.pos, g_pos, "positions", MAX_SKINNED_VERTS * 12ull); to_gpu(R.nt, g_nt, "normals", MAX_SKINNED_VERTS * 8ull); to_gpu(R.attr, g_attr, "vertex attributes"); to_gpu(R.index, g_index, "indices"); to_gpu(R.skin, g_skin, "skin weights"); R.prev_pos = buf_create(MAX_SKINNED_VERTS * 12ull, Mem::Gpu, "previous positions");
    to_gpu(R.meshes_buf, g_gmesh, "meshes"); to_gpu(R.lods_buf, g_glod, "lods"); to_gpu(R.subs_buf, R.subs, "submeshes"); std::vector<GpuMaterial> gm; for (auto& m : R.mats) gm.push_back(m.gpu); to_gpu(R.mats_buf, gm, "materials"); upload_flush();
    size_t tris = g_index.size() / 3; g_pos = {}; g_nt = {}; g_attr = {}; g_index = {}; g_skin = {}; g_gmesh = {}; g_glod = {}; rest_build(); textures_rest_map();
    say(1, "ready"); size_t models = 0, images = 0; for (const MeshRec& m : R.meshes) models += !m.lods.empty(); for (const TextureRec& t : R.textures) images += (bool)t.img;
    LOGI("assets for %s: %zu meshes (%zu triangles), %zu materials, %zu textures in %.2f s", R.asset_map.c_str(), models, tris, R.mats.size() - 1, images, time_now() - t0); return true;
}
void assets_shutdown() { rest_stop(); g_rest.clear(); g_rest_of.clear(); g_mesh_rest.clear(); g_rest_spots.clear(); g_again.clear(); g_ask_at = 0;
    for (auto& t : R.textures) img_destroy(t.img);
    img_destroy(R.white); img_destroy(R.black);
    for (Buffer* b : {&R.pos, &R.nt, &R.attr, &R.index, &R.skin, &R.prev_pos, &R.meshes_buf, &R.lods_buf, &R.subs_buf, &R.mats_buf}) buf_destroy(*b);
}

// ---- lookups --------------------------------------------------------------------------------------------------------------------------------------
MeshId gfx_mesh(std::string_view name) {
    if (name.empty()) return 0;
    if (auto it = R.mesh_by_name.find(std::string(name)); it != R.mesh_by_name.end()) return it->second;
    complain_once(strf("mesh \"%.*s\" not found, showing a magenta box", (int)name.size(), name.data())); return R.meshes.size() > 1 ? 1 : 0;
}
const MeshInfo& gfx_mesh_info(MeshId id) { static const MeshInfo none; return id < R.meshes.size() ? R.meshes[id].info : none; }
bool gfx_socket(MeshId id, std::string_view name, vec3& pos, quat& rot, i32* bone) {
    if (id < R.meshes.size()) for (const Socket& s : R.meshes[id].info.sockets) if (name == s.name) { pos = {s.pos[0], s.pos[1], s.pos[2]}; rot = {s.rot[0], s.rot[1], s.rot[2], s.rot[3]}; if (bone) *bone = s.bone; return true; }
    return false;
}
TexId gfx_texture(std::string_view name) { u32 i = texture_ask(std::string(name)); if (!i) return 0; upload_flush(); return R.textures[i].img.tex; }
vec2 gfx_texture_size(TexId t) { auto it = R.tex_info.find(t); return it != R.tex_info.end() ? vec2{it->second.x, it->second.y} : vec2{1, 1}; }
TexId gfx_upload_rgba8(const u8* px, int w, int h, bool srgb) {
    if (!px || w <= 0 || h <= 0 || w > 16384 || h > 16384) return 0;
    ImageDesc d{srgb ? VK_FORMAT_R8G8B8A8_SRGB : VK_FORMAT_R8G8B8A8_UNORM, (u32)w, (u32)h}; d.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; d.name = "runtime image"; TextureRec r; r.name = strf("*runtime%zu", R.textures.size()); r.size = {(f32)w, (f32)h}; r.img = img_create(d);
    UploadRegion u{0, 0, (u32)w, (u32)h, 1, px, (u64)w * (u64)h * 4}; upload_image(r.img, {&u, 1}); upload_flush(); R.tex_info[r.img.tex] = {r.size.x, r.size.y, srgb ? 1.f : 0.f}; TexId id = r.img.tex; R.textures.push_back(std::move(r)); return id;
}
} // namespace bf
