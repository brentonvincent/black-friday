#include "core/core.h"
#include "core/math.h"
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdlib>
#include <deque>
#include <filesystem>
#include <mutex>
#include <shared_mutex>
#include <random>
#include <thread>

namespace bf {
namespace fs = std::filesystem;

// ---- logging ----
static LogLevel g_min_level = LogLevel::Info;
static FILE* g_log_file = nullptr;
static std::mutex g_log_mutex;
void log_set_level(LogLevel l) { g_min_level = l; }
void log_set_file(const char* path) {
    std::lock_guard lk(g_log_mutex);
    if (g_log_file) std::fclose(g_log_file);
    g_log_file = path ? std::fopen(path, "w") : nullptr;
}
static void log_v(LogLevel lv, const char* fmt, va_list ap) {
    static const char* tag[] = {"debug", "info ", "WARN ", "ERROR"};
    char line[4096];
    int n = std::snprintf(line, sizeof line, "[%8.3f] %s ", time_now(), tag[(int)lv]);
    std::vsnprintf(line + n, sizeof line - n, fmt, ap);
    std::lock_guard lk(g_log_mutex);
    std::fprintf(stderr, "%s\n", line);
    if (g_log_file) { std::fprintf(g_log_file, "%s\n", line); std::fflush(g_log_file); }
}
void log_write(LogLevel lv, const char* fmt, ...) {
    if (lv < g_min_level) return;
    va_list ap; va_start(ap, fmt); log_v(lv, fmt, ap); va_end(ap);
}
void fatal(const char* fmt, ...) {
    va_list ap; va_start(ap, fmt); log_v(LogLevel::Error, fmt, ap); va_end(ap);
    std::abort();
}
std::string strf(const char* fmt, ...) {
    va_list ap; va_start(ap, fmt); va_list ap2; va_copy(ap2, ap);
    int n = std::vsnprintf(nullptr, 0, fmt, ap); va_end(ap);
    std::string s(n > 0 ? (size_t)n : 0, '\0');
    if (n > 0) std::vsnprintf(s.data(), (size_t)n + 1, fmt, ap2);
    va_end(ap2); return s;
}

// ---- time ----
f64 time_now() {
    static const auto t0 = std::chrono::steady_clock::now();
    return std::chrono::duration<f64>(std::chrono::steady_clock::now() - t0).count();
}
void sleep_seconds(f64 s) { if (s > 0) std::this_thread::sleep_for(std::chrono::duration<f64>(s)); }

// ---- files ----
bool file_read(const std::string& path, std::vector<u8>& out) {
    FILE* f = std::fopen(path.c_str(), "rb"); if (!f) return false;
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
    if (n < 0) { std::fclose(f); return false; }
    out.resize((size_t)n); size_t got = n ? std::fread(out.data(), 1, (size_t)n, f) : 0;
    std::fclose(f); return got == (size_t)n;
}
bool file_write(const std::string& path, const void* data, size_t size) {   // write to a temporary name first so a crash never leaves half a file
    std::string tmp = path + ".tmp"; FILE* f = std::fopen(tmp.c_str(), "wb"); if (!f) return false;
    bool ok = std::fwrite(data, 1, size, f) == size; ok = std::fclose(f) == 0 && ok;
    std::error_code ec; if (ok) fs::rename(tmp, path, ec); else fs::remove(tmp, ec);
    return ok && !ec;
}
std::string user_dir() {
    const char* x = std::getenv("XDG_DATA_HOME"); const char* h = std::getenv("HOME");
    std::string d = (x && *x) ? std::string(x) : std::string(h ? h : ".") + "/.local/share"; d += "/blackfriday/";
    std::error_code ec; fs::create_directories(d, ec); return d;
}

// Pak: "BFPK", u32 count, then per file: u16 name length, name, u64 offset, u64 size; then the raw bytes.
// An update is a small second pak next to the first (blackfriday.pak -> blackfriday_update.pak) with only what has changed since. Its first entry has the name ":for " + eight hex digits, the
// fingerprint of the pak it belongs to (FNV-1a over that pak's list of files), so that it never gets mixed with another one. A file of size ~0 is gone.
// ":sums" (since 1.5) is no file of the game either: the SHA-256 of every entry that has bytes in this pak, in the order of the list. Whoever gets a newer version from the host sees there what he has already (session/install.h).
struct PakEntry { u64 offset, size; int pak; };
static std::string g_data_dir; static std::vector<std::string> g_pak_path(2);         // 0: the game, 1: the update, from 2 on: maps
static std::unordered_map<std::string, PakEntry> g_pak; static std::shared_mutex g_pak_mu;           // a map may be added while other threads still read
static bool safe_path(std::string_view p) { return !p.empty() && p[0] != '/' && p.find("..") == std::string_view::npos; }
static bool pak_open(int which, u32& print) {                // 0: the game, fills in its fingerprint. 1: the update, which must have been made for that one. From 2 on: a map, which only adds
    const std::string& path = g_pak_path[(size_t)which]; FILE* f = std::fopen(path.c_str(), "rb"); if (!f) return false;
    std::error_code ec; const u64 total = fs::file_size(path, ec); char mg[4]; u32 n = 0, sum = 2166136261u; auto mix = [&](const void* p, size_t k) { for (size_t i = 0; i < k; i++) { sum ^= ((const u8*)p)[i]; sum *= 16777619u; } };
    bool ok = !ec && std::fread(mg, 1, 4, f) == 4 && !std::memcmp(mg, "BFPK", 4) && std::fread(&n, 4, 1, f) == 1 && n < 1000000, mine = which != 1;
    for (u32 i = 0; ok && i < n; i++) {
        u16 l = 0; u64 at[2] = {}; ok = std::fread(&l, 2, 1, f) == 1 && l < 512; if (!ok) break;
        std::string name(l, '\0'); ok = std::fread(name.data(), 1, l, f) == l && std::fread(at, 16, 1, f) == 1; if (!ok) break;
        if (which == 1 && name.starts_with(":for ")) { char want[16]; std::snprintf(want, sizeof want, "%08x", print); mine = name.substr(5) == want; ok = mine; continue; }
        if (which == 1 && at[1] == ~0ull) { g_pak.erase(name); continue; }
        ok = at[0] <= total && at[1] <= total - at[0]; if (ok && which >= 2) { if (name[0] != ':') g_pak.try_emplace(std::move(name), PakEntry{at[0], at[1], which}); continue; }
        if (ok) { mix(name.data(), name.size()); mix(at, 16); g_pak[std::move(name)] = {at[0], at[1], which}; }
    }
    std::fclose(f); if (which == 0) print = sum; if (!ok && which == 0) LOGE("data file %s is damaged", path.c_str()); return ok && mine;
}
bool vfs_init(const char* dir, const char* pak) {
    std::unique_lock lk(g_pak_mu);
    g_data_dir = dir ? dir : ""; g_pak.clear(); g_pak_path.assign(2, {}); g_pak_path[0] = pak ? pak : "";
    if (!g_data_dir.empty() && g_data_dir.back() != '/') g_data_dir += '/';
    if (!g_data_dir.empty() && !fs::is_directory(g_data_dir)) g_data_dir.clear();
    if (g_pak_path[0].empty()) return !g_data_dir.empty();
    u32 print = 0; if (!pak_open(0, print)) { g_pak.clear(); return !g_data_dir.empty(); }
    std::string up = g_pak_path[0]; if (up.ends_with(".pak")) up.resize(up.size() - 4); up += "_update.pak"; std::error_code ec; if (!fs::exists(up, ec)) return true;
    g_pak_path[1] = up; if (pak_open(1, print)) return true;
    LOGE("the update %s does not belong to this copy of the game, or it is damaged", up.c_str()); g_pak.clear(); return !g_data_dir.empty();
}
static void unmount(const std::string& pak) { for (size_t i = 2; i < g_pak_path.size(); i++) if (g_pak_path[i] == pak) { std::erase_if(g_pak, [&](const auto& e) { return e.second.pak == (int)i; }); g_pak_path[i].clear(); } }
void vfs_unmount(const std::string& pak) { std::unique_lock lk(g_pak_mu); unmount(pak); }
bool vfs_mount(const std::string& pak) {
    if (pak.empty()) return false;
    std::unique_lock lk(g_pak_mu);
    size_t i = 2; for (; i < g_pak_path.size(); i++) if (g_pak_path[i] == pak) return true;
    for (i = 2; i < g_pak_path.size() && !g_pak_path[i].empty(); i++) {}
    if (i == g_pak_path.size()) g_pak_path.emplace_back();
    g_pak_path[i] = pak; u32 print = 0; if (pak_open((int)i, print)) return true;
    LOGE("the map file %s is missing or damaged", pak.c_str()); unmount(pak); return false;
}
// Where a file of the data folder really is. Developer builds take the shaders from their own build folder (see CMakeLists.txt); everything else is shared.
static std::string on_disk(const std::string& s) {
#if defined(BF_DEV_SHADER_DIR) && !defined(BF_RELEASE)
    if (s.starts_with("shaders/")) return BF_DEV_SHADER_DIR + s.substr(7);
#endif
    return g_data_dir + s;
}
std::string vfs_real_path(std::string_view p) { return g_data_dir.empty() || !safe_path(p) ? std::string() : on_disk(std::string(p)); }
bool vfs_exists(std::string_view p) { if (!safe_path(p)) return false; std::string s(p); if (!g_data_dir.empty() && fs::exists(on_disk(s))) return true; std::shared_lock lk(g_pak_mu); return g_pak.count(s); }
bool vfs_read(std::string_view p, std::vector<u8>& out) {
    if (!safe_path(p)) return false;
    std::string s(p); if (!g_data_dir.empty() && file_read(on_disk(s), out)) return true;
    PakEntry e; std::string pak; { std::shared_lock lk(g_pak_mu); auto it = g_pak.find(s); if (it == g_pak.end()) return false; e = it->second; pak = g_pak_path[(size_t)e.pak]; }
    FILE* f = std::fopen(pak.c_str(), "rb"); if (!f) return false;
    out.resize(e.size); bool ok = fseeko(f, (off_t)e.offset, SEEK_SET) == 0 && std::fread(out.data(), 1, out.size(), f) == out.size();
    std::fclose(f); return ok;
}
std::vector<std::string> vfs_list(std::string_view dir, std::string_view suffix) {
    std::vector<std::string> r; std::error_code ec;
    if (!g_data_dir.empty() && fs::is_directory(g_data_dir + std::string(dir), ec))
        for (auto it = fs::recursive_directory_iterator(g_data_dir + std::string(dir), ec); !ec && it != fs::recursive_directory_iterator(); it.increment(ec))
            if (it->is_regular_file()) { std::string q = it->path().lexically_relative(g_data_dir).generic_string(); if (q.ends_with(suffix)) r.push_back(q); }
    std::vector<std::pair<int, std::string>> maps; { std::shared_lock lk(g_pak_mu); for (auto& [n, e] : g_pak) if (n.starts_with(dir) && n.ends_with(suffix)) { if (e.pak < 2) r.push_back(n); else maps.push_back({e.pak, n}); } }
    std::sort(r.begin(), r.end()); r.erase(std::unique(r.begin(), r.end()), r.end());
    std::sort(maps.begin(), maps.end()); const size_t own = r.size(); for (auto& [k, n] : maps) if (!std::binary_search(r.begin(), r.begin() + (ptrdiff_t)own, n)) r.push_back(n);         // the files of a map come last, map by map: whoever counts files (gfx/assets.cpp) must not count anew when one is added
    return r;
}
u64 os_random_u64() { std::random_device rd; return ((u64)rd() << 32) ^ rd(); }

// ---- jobs: a small pool; the calling thread helps, so nested use cannot deadlock ----
struct Batch { const std::function<void(int, int)>* fn; std::atomic<int> next{0}, done{0}; int count, grain; std::mutex m; std::condition_variable cv; };
// Never destroyed: threads may still wait here when the program ends, and tearing it down under them would hang or crash it.
static auto &g_threads = *new std::vector<std::thread>; static auto &g_queue = *new std::deque<std::shared_ptr<Batch>>; static auto &g_q_mutex = *new std::mutex; static auto &g_q_cv = *new std::condition_variable; static bool g_quit = false;
static void run_batch(Batch& b) {
    for (;;) {
        int a = b.next.fetch_add(b.grain); if (a >= b.count) return;
        int e = std::min(a + b.grain, b.count); (*b.fn)(a, e);
        if (b.done.fetch_add(e - a) + (e - a) == b.count) { std::lock_guard lk(b.m); b.cv.notify_all(); }
    }
}
void jobs_init(int n) {
    if (!g_threads.empty()) return;
    static const int at_exit = std::atexit(jobs_shutdown); (void)at_exit;   // also after an early return from main() or an exit() anywhere: running jobs end before anything else is torn down
    if (n <= 0) n = std::max(1, (int)std::thread::hardware_concurrency() - 2);
    g_quit = false;
    for (int i = 0; i < n; i++) g_threads.emplace_back([] {
        for (;;) {
            std::shared_ptr<Batch> b;
            { std::unique_lock lk(g_q_mutex); g_q_cv.wait(lk, [] { return g_quit || !g_queue.empty(); }); if (g_quit) return;
              b = g_queue.front(); if (b->next.load() >= b->count) { g_queue.pop_front(); continue; } }
            run_batch(*b);
        }
    });
}
void jobs_shutdown() { { std::lock_guard lk(g_q_mutex); g_quit = true; } g_q_cv.notify_all(); for (auto& t : g_threads) if (t.get_id() == std::this_thread::get_id()) t.detach(); else t.join(); g_threads.clear(); g_queue.clear(); }   // a job can be the one that calls exit()
void parallel_for(int count, int grain, const std::function<void(int, int)>& fn) {
    if (count <= 0) return;
    grain = std::max(1, grain); if (g_threads.empty() || count <= grain) { fn(0, count); return; }
    auto b = std::make_shared<Batch>(); b->fn = &fn; b->count = count; b->grain = grain;
    { std::lock_guard lk(g_q_mutex); g_queue.push_back(b); } g_q_cv.notify_all();
    run_batch(*b);
    { std::unique_lock lk(b->m); b->cv.wait(lk, [&] { return b->done.load() >= b->count; }); }
    { std::lock_guard lk(g_q_mutex); std::erase(g_queue, b); }
}

// ---- math ----
mat4 inverse(const mat4& a) {
    const f32* m = &a.m[0][0]; f32 r[16];
    f32 s0 = m[0] * m[5] - m[4] * m[1], s1 = m[0] * m[6] - m[4] * m[2], s2 = m[0] * m[7] - m[4] * m[3], s3 = m[1] * m[6] - m[5] * m[2], s4 = m[1] * m[7] - m[5] * m[3], s5 = m[2] * m[7] - m[6] * m[3];
    f32 c5 = m[10] * m[15] - m[14] * m[11], c4 = m[9] * m[15] - m[13] * m[11], c3 = m[9] * m[14] - m[13] * m[10], c2 = m[8] * m[15] - m[12] * m[11], c1 = m[8] * m[14] - m[12] * m[10], c0 = m[8] * m[13] - m[12] * m[9];
    f32 d = s0 * c5 - s1 * c4 + s2 * c3 + s3 * c2 - s4 * c1 + s5 * c0; d = std::fabs(d) > 1e-30f ? 1.f / d : 0.f;
    r[0] = (m[5] * c5 - m[6] * c4 + m[7] * c3) * d;   r[1] = (-m[1] * c5 + m[2] * c4 - m[3] * c3) * d;  r[2] = (m[13] * s5 - m[14] * s4 + m[15] * s3) * d;   r[3] = (-m[9] * s5 + m[10] * s4 - m[11] * s3) * d;
    r[4] = (-m[4] * c5 + m[6] * c2 - m[7] * c1) * d;  r[5] = (m[0] * c5 - m[2] * c2 + m[3] * c1) * d;   r[6] = (-m[12] * s5 + m[14] * s2 - m[15] * s1) * d;  r[7] = (m[8] * s5 - m[10] * s2 + m[11] * s1) * d;
    r[8] = (m[4] * c4 - m[5] * c2 + m[7] * c0) * d;   r[9] = (-m[0] * c4 + m[1] * c2 - m[3] * c0) * d;  r[10] = (m[12] * s4 - m[13] * s2 + m[15] * s0) * d;  r[11] = (-m[8] * s4 + m[9] * s2 - m[11] * s0) * d;
    r[12] = (-m[4] * c3 + m[5] * c1 - m[6] * c0) * d; r[13] = (m[0] * c3 - m[1] * c1 + m[2] * c0) * d;  r[14] = (-m[12] * s3 + m[13] * s1 - m[14] * s0) * d; r[15] = (m[8] * s3 - m[9] * s1 + m[10] * s0) * d;
    mat4 o; std::memcpy(&o.m[0][0], r, sizeof r); return o;
}
} // namespace bf
