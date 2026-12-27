// bfcook: turns PNG images into the game's texture files (.bft) with all smaller sizes and block compression.
//   bfcook art/out/tex data/tex            everything that changed
//   bfcook art/out/tex data/tex cart_ ui/  only names that contain one of these words
//   --force  cook again even when up to date     --fast  half the time, a little less quality     --check  decode again and print the error     --jobs n
// What an image is follows from the end of its name: _a color (alpha = mask), _n normal map, _orm occlusion/roughness/metal, _e glow, _m building-scale masks,
// ui/* interface (kept as stored). Anything else with one gray channel becomes a one-channel mask, with colors a color image.
#include <png.h>
#include <atomic>
#include <filesystem>
#include <mutex>
#include <set>
#include <thread>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "asset/formats.h"
#include "asset/json.h"
#include "../src/asset/json.cpp"      // the tool links only the core library
#include "bcn.h"
using namespace bf; namespace fs = std::filesystem;

struct Pic { int w = 0, h = 0, channels = 0; std::vector<u8> px; };                      // RGBA8 as stored, channels = what the file really had
static bool read_png(const std::string& path, Pic& o, std::string& err) {
    FILE* f = std::fopen(path.c_str(), "rb"); if (!f) { err = "cannot open"; return false; }
    png_structp p = png_create_read_struct(PNG_LIBPNG_VER_STRING, nullptr, nullptr, [](png_structp, png_const_charp) {}); png_infop i = p ? png_create_info_struct(p) : nullptr;
    if (!i || setjmp(png_jmpbuf(p))) { png_destroy_read_struct(&p, &i, nullptr); std::fclose(f); err = "damaged PNG (or still being written)"; return false; }
    png_init_io(p, f); png_read_info(p, i); int ct = png_get_color_type(p, i); o.w = (int)png_get_image_width(p, i); o.h = (int)png_get_image_height(p, i); o.channels = (ct & PNG_COLOR_MASK_COLOR ? 3 : 1) + ((ct & PNG_COLOR_MASK_ALPHA) || png_get_valid(p, i, PNG_INFO_tRNS) ? 1 : 0);
    png_set_expand(p); png_set_scale_16(p); png_set_gray_to_rgb(p); png_set_add_alpha(p, 255, PNG_FILLER_AFTER); int passes = png_set_interlace_handling(p); png_read_update_info(p, i);      // no gamma handling: numbers stay as painted
    o.px.resize((size_t)o.w * (size_t)o.h * 4); for (int k = 0; k < passes; k++) for (int y = 0; y < o.h; y++) png_read_row(p, &o.px[(size_t)y * (size_t)o.w * 4], nullptr);
    png_read_end(p, nullptr); png_destroy_read_struct(&p, &i, nullptr); std::fclose(f); return true;
}

enum class Kind { Color, Glow, Normal, Orm, Data, Mask, Ui };
struct Level { int w = 0, h = 0; std::vector<f32> px; };                                  // four floats per texel: linear light, plain data, or a vector
static f32 g_to_linear[256]; static u8 to_srgb8(f32 v) { v = clampf(v, 0, 1); f32 s = v <= .0031308f ? v * 12.92f : 1.055f * std::pow(v, 1.f / 2.4f) - .055f; return (u8)(s * 255.f + .5f); }
// Halves an image. Odd sizes use three texels with partial weights, so nothing shifts. by_alpha: hidden texels do not leak their color into visible ones.
static Level halve(const Level& s, bool by_alpha) {
    Level d; d.w = std::max(1, s.w / 2); d.h = std::max(1, s.h / 2); d.px.resize((size_t)d.w * (size_t)d.h * 4); f32 rx = (f32)s.w / (f32)d.w, ry = (f32)s.h / (f32)d.h;
    parallel_for(d.h, 16, [&](int y0, int y1) { for (int y = y0; y < y1; y++) for (int x = 0; x < d.w; x++) {
        f32 ax = (f32)x * rx, bx = ax + rx, ay = (f32)y * ry, by = ay + ry, c[4] = {}, plain[3] = {}, wa = 0, ws = 0; for (int v = (int)ay; v < std::min(s.h, (int)std::ceil(by - 1e-4f)); v++) for (int u = (int)ax; u < std::min(s.w, (int)std::ceil(bx - 1e-4f)); u++) {
            f32 w = (std::min((f32)u + 1, bx) - std::max((f32)u, ax)) * (std::min((f32)v + 1, by) - std::max((f32)v, ay)); const f32* p = &s.px[((size_t)v * (size_t)s.w + (size_t)u) * 4]; f32 k = by_alpha ? w * p[3] : w; for (int q = 0; q < 3; q++) { c[q] += p[q] * k; plain[q] += p[q] * w; } c[3] += p[3] * w; wa += k; ws += w; }
        f32* o = &d.px[((size_t)y * (size_t)d.w + (size_t)x) * 4]; for (int q = 0; q < 3; q++) o[q] = wa > 1e-5f ? c[q] / wa : plain[q] / ws;
        o[3] = c[3] / ws; } });
    return d;
}
// Cut-outs: how much of the picture is filled. The full size is cut hard at `cut`, in the smaller sizes alpha says how much of a texel is filled (mask_hole() in shaders/common.glsl draws it that way).
static f32 filled(const Level& l, f32 cut) { size_t n = 0, t = l.px.size() / 4; for (size_t i = 0; i < t; i++) n += l.px[i * 4 + 3] >= cut; return (f32)n / (f32)t; }
static f32 share(const Level& l, f32 k) { f64 n = 0; size_t t = l.px.size() / 4; for (size_t i = 0; i < t; i++) n += std::min(1.f, l.px[i * 4 + 3] * k); return (f32)(n / (f64)t); }

struct Job { std::string src, dst, name; Kind kind; f32 cutoff = 0; bool by_alpha = false; };
static int g_tries = 6; static bool g_check = false;
static bool cook(const Job& j, std::string& note) {
    Pic p; std::string err; if (!read_png(j.src, p, err)) { std::fprintf(stderr, "%s: %s\n", j.src.c_str(), err.c_str()); return false; }
    Kind kind = j.kind; const char* base = j.name.c_str(); if (p.w > 16384 || p.h > 16384) { std::fprintf(stderr, "%s: too large (%d x %d)\n", base, p.w, p.h); return false; }
    bool srgb = kind == Kind::Color || kind == Kind::Glow || kind == Kind::Ui, has_alpha = false; for (size_t i = 3; i < p.px.size() && !has_alpha; i += 4) has_alpha = p.px[i] != 255;
    TexFormat fmt = kind == Kind::Color || kind == Kind::Glow ? TexFormat::BC7_SRGB : kind == Kind::Normal ? TexFormat::BC5 : kind == Kind::Mask ? TexFormat::BC4 : TexFormat::BC7; if (kind == Kind::Ui && (p.w < 128 || p.h < 128)) fmt = TexFormat::RGBA8;      // small icons stay exact
    if (p.w < 16 || p.h < 16) fmt = srgb && kind != Kind::Ui ? TexFormat::RGBA8_SRGB : kind == Kind::Normal ? TexFormat::RGBA8 : fmt == TexFormat::BC4 ? TexFormat::R8 : TexFormat::RGBA8;      // tiny flat-color images
    Level cur; cur.w = p.w; cur.h = p.h; cur.px.resize(p.px.size()); parallel_for(p.h, 32, [&](int a, int b) { for (size_t i = (size_t)a * (size_t)p.w * 4; i < (size_t)b * (size_t)p.w * 4; i += 4) for (size_t c = 0; c < 4; c++) { u8 v = p.px[i + c]; cur.px[i + c] = kind == Kind::Normal && c < 3 ? (f32)v / 127.5f - 1.f : srgb && c < 3 ? g_to_linear[v] : (f32)v / 255.f; } });
    // Roughness follows the normal map: where a smaller size averages bumps away, the surface gets rougher instead of turning into a mirror that sparkles.
    std::vector<std::vector<f32>> bumps; if (kind == Kind::Orm) { std::string nn = j.src.substr(0, j.src.size() - 7) + "n.png"; Pic n; std::string e; if (fs::exists(nn) && read_png(nn, n, e) && n.w >= p.w && n.h >= p.h) { Level l; l.w = n.w; l.h = n.h; l.px.resize(n.px.size()); for (size_t i = 0; i < n.px.size(); i += 4) { vec3 v = normalize(vec3{(f32)n.px[i] / 127.5f - 1.f, (f32)n.px[i + 1] / 127.5f - 1.f, (f32)n.px[i + 2] / 127.5f - 1.f}); l.px[i] = v.x; l.px[i + 1] = v.y; l.px[i + 2] = v.z; } for (;;) { if (l.w <= p.w) { std::vector<f32> q(l.px.size() / 4); for (size_t i = 0; i < q.size(); i++) q[i] = std::min(1.f, length(vec3{l.px[i * 4], l.px[i * 4 + 1], l.px[i * 4 + 2]})); bumps.push_back(std::move(q)); } if (l.w == 1 && l.h == 1) break; l = halve(l, false); } } }
    f32 want = 0; if (j.cutoff > 0 && has_alpha) want = filled(cur, j.cutoff);
    int mips = 1; while ((std::max(p.w, p.h) >> mips) > 0) mips++;
    TexHeader h{BFT_MAGIC, fmt, (u32)p.w, (u32)p.h, (u32)mips, 1}; std::vector<u8> out((const u8*)&h, (const u8*)&h + sizeof h); f64 sq = 0; u64 cnt = 0;
    for (int m = 0; m < mips; m++) {
        if (m) cur = halve(cur, j.by_alpha && has_alpha);
        f32 k = 1; if (want > 0 && m) { f32 lo = .2f, hi = 6.f; for (int it = 0; it < 14; it++) { k = (lo + hi) * .5f; if (share(cur, k) < want) lo = k; else hi = k; } k = hi; }
        std::vector<u8> b((size_t)cur.w * (size_t)cur.h * 4); const std::vector<f32>* rough = m && (size_t)m < bumps.size() && bumps[(size_t)m].size() * 4 == cur.px.size() ? &bumps[(size_t)m] : nullptr;
        parallel_for(cur.h, 32, [&](int y0, int y1) { for (size_t i = (size_t)y0 * (size_t)cur.w; i < (size_t)y1 * (size_t)cur.w; i++) {
            const f32* s = &cur.px[i * 4]; u8* d = &b[i * 4]; f32 v[4] = {s[0], s[1], s[2], s[3]}; if (kind == Kind::Normal) { vec3 n = normalize(vec3{s[0], s[1], std::max(s[2], .02f)}); v[0] = n.x * .5f + .5f; v[1] = n.y * .5f + .5f; v[2] = n.z * .5f + .5f; v[3] = 1; }
            if (rough) { f32 l = clampf((*rough)[i], .3f, 1.f), a = v[1] * v[1]; v[1] = std::sqrt(std::sqrt(clampf(a * a + (1.f - l) / l, 0.f, 1.f))); }
            for (int c = 0; c < 3; c++) d[c] = m == 0 && !(kind == Kind::Normal) ? p.px[i * 4 + (size_t)c] : srgb ? to_srgb8(v[c]) : (u8)(clampf(v[c], 0, 1) * 255.f + .5f);
            d[3] = (u8)(clampf(v[3] * k, 0, 1) * 255.f + .5f); } });
        size_t at = out.size();
        if (fmt == TexFormat::RGBA8 || fmt == TexFormat::RGBA8_SRGB) out.insert(out.end(), b.begin(), b.end());
        else if (fmt == TexFormat::R8) for (size_t i = 0; i < b.size(); i += 4) out.push_back(b[i]);
        else {
            int bw = (cur.w + 3) / 4, bh = (cur.h + 3) / 4; size_t bs = fmt == TexFormat::BC4 ? 8 : 16; out.resize(at + (size_t)bw * (size_t)bh * bs); std::mutex mu;
            parallel_for(bh, 4, [&](int y0, int y1) { f64 e = 0; for (int y = y0; y < y1; y++) for (int x = 0; x < bw; x++) {
                u8 t[64], u[64]; for (int i = 0; i < 16; i++) std::memcpy(t + i * 4, &b[((size_t)std::min(y * 4 + i / 4, cur.h - 1) * (size_t)cur.w + (size_t)std::min(x * 4 + i % 4, cur.w - 1)) * 4], 4);
                u8* o = &out[at + ((size_t)y * (size_t)bw + (size_t)x) * bs]; if (fmt == TexFormat::BC4) bcn::bc4(t, 4, o); else if (fmt == TexFormat::BC5) { bcn::bc4(t, 4, o); bcn::bc4(t + 1, 4, o + 8); } else bcn::bc7(t, o, g_tries);
                if (g_check && m == 0) { std::memcpy(u, t, 64); if (fmt == TexFormat::BC4) bcn::bc4_decode(o, u, 4); else if (fmt == TexFormat::BC5) { bcn::bc4_decode(o, u, 4); bcn::bc4_decode(o + 8, u + 1, 4); } else if (!bcn::bc7_decode(o, u)) e += 1e12; for (int i = 0; i < 64; i++) { f64 q = (f64)t[i] - u[i]; e += q * q; } } }
                if (g_check) { std::lock_guard l(mu); sq += e; } });
            if (g_check && m == 0) cnt = (u64)bw * (u64)bh * 16 * (fmt == TexFormat::BC4 ? 1 : fmt == TexFormat::BC5 ? 2 : has_alpha ? 4 : 3);
        }
    }
    fs::create_directories(fs::path(j.dst).parent_path()); std::string tmp = j.dst + strf(".%d.tmp", (int)getpid()); if (!file_write(tmp, out.data(), out.size())) { std::fprintf(stderr, "cannot write %s\n", tmp.c_str()); return false; }
    struct stat st{}; stat(j.src.c_str(), &st); timespec ts[2] = {st.st_mtim, st.st_mtim}; utimensat(AT_FDCWD, tmp.c_str(), ts, 0); std::error_code ec; fs::rename(tmp, j.dst, ec); if (ec) return false;      // same time stamp as the source = up to date
    static const char* fn[] = {"rgba8 srgb", "rgba8", "bc7 srgb", "bc7", "bc5", "bc4", "bc6h", "rgba16f", "r8", "bc1"}; note = strf("%dx%d %s %.1f MB%s%s", p.w, p.h, fn[(int)fmt], (f64)out.size() / 1048576., want > 0 ? " cut-out" : has_alpha ? " alpha" : "", g_check && cnt ? strf(" %.1f dB", 10 * std::log10(65025.0 * (f64)cnt / std::max(sq, 1e-9))).c_str() : ""); return true;
}

int main(int argc, char** argv) {
    std::vector<std::string> pos; bool force = false; int threads = std::max(2, (int)std::thread::hardware_concurrency() / 2);
    for (int i = 1; i < argc; i++) { std::string a = argv[i]; if (a == "--force") force = true; else if (a == "--fast") g_tries = 1; else if (a == "--check") g_check = true; else if (a == "--jobs" && i + 1 < argc) threads = std::max(1, std::atoi(argv[++i])); else if (a.starts_with("--")) { std::fprintf(stderr, "unknown option %s\n", a.c_str()); return 2; } else pos.push_back(a); }
    if (pos.size() < 2) { std::puts("usage: bfcook <folder with png> <folder for bft> [name part...] [--force] [--fast] [--check] [--jobs n]\nexample: bfcook art/out/tex data/tex"); return 2; }
    for (int i = 0; i < 256; i++) { f32 v = (f32)i / 255.f; g_to_linear[i] = v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f); }
    // Which color images are cut-outs or see-through is written in the materials, next to the texture folder (data/materials).
    std::unordered_map<std::string, f32> cut; std::set<std::string> blend; fs::path mats = fs::path(pos[1]).parent_path() / "materials"; if (!fs::is_directory(mats)) mats = fs::path(BF_DEV_DATA_DIR) / "materials"; std::error_code ec;
    for (auto& e : fs::directory_iterator(mats, ec)) { std::vector<u8> d; Json j; std::string er; if (e.path().extension() != ".json" || !file_read(e.path().string(), d)) continue; if (!json_parse({(const char*)d.data(), d.size()}, j, &er)) { std::fprintf(stderr, "%s: %s\n", e.path().c_str(), er.c_str()); continue; } for (auto& [n, v] : j.o) { std::string a = v["albedo"].str(), mode = v["mode"].str(); if (a.starts_with("tex/")) a.erase(0, 4); if (a.empty()) continue; if (mode == "mask") cut[a] = v["cutoff"].num(.5f); else if (mode == "blend") blend.insert(a); } }
    std::vector<Job> jobs; int fresh = 0, bad = 0; if (!fs::is_directory(pos[0])) { std::fprintf(stderr, "%s is not a folder\n", pos[0].c_str()); return 1; }
    for (auto& e : fs::recursive_directory_iterator(pos[0], ec)) {
        if (!e.is_regular_file() || e.path().extension() != ".png") continue;
        Job j; j.src = e.path().string(); j.name = fs::relative(e.path(), pos[0]).replace_extension().generic_string(); j.dst = (fs::path(pos[1]) / (j.name + ".bft")).string(); if (pos.size() > 2 && std::none_of(pos.begin() + 2, pos.end(), [&](const std::string& s) { return j.name.find(s) != std::string::npos; })) continue;
        struct stat a{}, b{}; if (!force && !stat(j.src.c_str(), &a) && !stat(j.dst.c_str(), &b) && a.st_mtim.tv_sec == b.st_mtim.tv_sec && a.st_mtim.tv_nsec == b.st_mtim.tv_nsec) { fresh++; continue; }
        const std::string& n = j.name; auto ends = [&](const char* s) { return n.ends_with(s); }; if (n.starts_with("ui/")) { j.kind = Kind::Ui; j.by_alpha = true; } else if (ends("_n")) j.kind = Kind::Normal; else if (ends("_orm")) j.kind = Kind::Orm; else if (ends("_e")) j.kind = Kind::Glow; else if (ends("_m")) j.kind = Kind::Data; else if (ends("_a")) j.kind = Kind::Color; else { FILE* f = std::fopen(j.src.c_str(), "rb"); u8 hd[26] = {}; if (f) { if (std::fread(hd, 1, 26, f) != 26) hd[25] = 2; std::fclose(f); } j.kind = hd[25] == 0 ? Kind::Mask : Kind::Color; j.by_alpha = true; }
        if (auto it = cut.find(n); it != cut.end()) { j.cutoff = clampf(it->second, .05f, .95f); j.by_alpha = true; }
        if (blend.count(n)) j.by_alpha = true;
        jobs.push_back(std::move(j));
    }
    std::sort(jobs.begin(), jobs.end(), [](const Job& a, const Job& b) { return a.name < b.name; }); jobs_init(threads); f64 t0 = time_now(); int done = 0;
    for (const Job& j : jobs) { f64 t = time_now(); std::string note; if (!cook(j, note)) { bad++; continue; } done++; std::printf("%-28s %s  %.2f s\n", j.name.c_str(), note.c_str(), time_now() - t); std::fflush(stdout); }
    jobs_shutdown(); std::printf("%d cooked, %d up to date, %d failed, %.1f s\n", done, fresh, bad, time_now() - t0); return bad ? 1 : 0;
}
