// Black Friday - core types, logging, files, time, rng, byte streams.
// Every module may include this. Keep it dependency-free (std only).
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdio>
#include <cstdarg>
#include <string>
#include <string_view>
#include <vector>
#include <span>
#include <array>
#include <memory>
#include <functional>
#include <unordered_map>
#include <algorithm>
#include <utility>

namespace bf {

using u8 = std::uint8_t;  using u16 = std::uint16_t; using u32 = std::uint32_t; using u64 = std::uint64_t;
using i8 = std::int8_t;   using i16 = std::int16_t;  using i32 = std::int32_t;  using i64 = std::int64_t;
using f32 = float;        using f64 = double;

// ---- logging -------------------------------------------------------------------------------
enum class LogLevel : u8 { Debug, Info, Warn, Error };
void log_set_level(LogLevel min_level);
void log_set_file(const char* path);                       // also mirror to a file (nullptr = off)
void log_write(LogLevel lv, const char* fmt, ...) __attribute__((format(printf, 2, 3)));
#define LOGD(...) ::bf::log_write(::bf::LogLevel::Debug, __VA_ARGS__)
#define LOGI(...) ::bf::log_write(::bf::LogLevel::Info,  __VA_ARGS__)
#define LOGW(...) ::bf::log_write(::bf::LogLevel::Warn,  __VA_ARGS__)
#define LOGE(...) ::bf::log_write(::bf::LogLevel::Error, __VA_ARGS__)
[[noreturn]] void fatal(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
#define BF_ASSERT(x) do { if (!(x)) ::bf::fatal("ASSERT %s (%s:%d)", #x, __FILE__, __LINE__); } while (0)

// ---- time ----------------------------------------------------------------------------------
f64 time_now();                                            // monotonic seconds since process start
void sleep_seconds(f64 s);

// ---- virtual file system -------------------------------------------------------------------
// Paths are relative to the data root, forward slashes, lower case: "mesh/ar.bfm".
// Looks in the loose data directory first (development), then in the update next to the .pak (blackfriday_update.pak, when there is one), then in the .pak (release).
bool vfs_init(const char* data_dir_or_null, const char* pak_path_or_null);
bool vfs_exists(std::string_view path);
bool vfs_read(std::string_view path, std::vector<u8>& out);
std::vector<std::string> vfs_list(std::string_view dir_prefix, std::string_view suffix);
std::string vfs_real_path(std::string_view path);           // where a loose file of the data folder is or would be on disk; "" when the program only has a .pak. For tools that write data
bool vfs_mount(const std::string& pak);                    // one more pack behind the others, with the files of a map: adds what they do not have and never replaces a file. False: missing or damaged, then nothing has been added. A second time is no harm
void vfs_unmount(const std::string& pak);                  // and its files are gone again. Not while somebody reads
// Raw OS files (saves, settings, screenshots).
bool file_read(const std::string& path, std::vector<u8>& out);
bool file_write(const std::string& path, const void* data, size_t size);
std::string user_dir();                                    // ~/.local/share/blackfriday/ (created on demand)

// ---- hashing / rng -------------------------------------------------------------------------
constexpr u32 fnv1a(std::string_view s) { u32 h = 2166136261u; for (char c : s) { h ^= (u8)c; h *= 16777619u; } return h; }
struct Rng {                                               // small deterministic PCG32
    u64 state = 0x853c49e6748fea9bULL, inc = 0xda3e39cb94b95bdbULL;
    Rng() = default;
    explicit Rng(u64 seed) { state = 0; inc = (seed << 1) | 1; next(); state += 0x9E3779B97F4A7C15ULL ^ seed; next(); }
    u32 next() { u64 o = state; state = o * 6364136223846793005ULL + inc; u32 x = (u32)(((o >> 18u) ^ o) >> 27u), r = (u32)(o >> 59u); return (x >> r) | (x << ((32 - r) & 31)); }
    f32 f01() { return (next() >> 8) * (1.0f / 16777216.0f); }
    f32 range(f32 a, f32 b) { return a + (b - a) * f01(); }
    f32 signed1() { return f01() * 2.f - 1.f; }
    i32 irange(i32 a, i32 b_inclusive) { return a + (i32)(next() % (u32)(b_inclusive - a + 1)); }
    bool chance(f32 p) { return f01() < p; }
};
u64 os_random_u64();                                       // from the OS entropy source

// ---- byte streams (network, saves) ---------------------------------------------------------
struct ByteWriter {
    std::vector<u8> buf;
    template <class T> void raw(const T& v) { size_t o = buf.size(); buf.resize(o + sizeof(T)); std::memcpy(&buf[o], &v, sizeof(T)); }
    void u8_(u8 v) { buf.push_back(v); }  void u16_(u16 v) { raw(v); }  void u32_(u32 v) { raw(v); }  void u64_(u64 v) { raw(v); }
    void i16_(i16 v) { raw(v); } void i32_(i32 v) { raw(v); }  void f32_(f32 v) { raw(v); }
    void q16(f32 v, f32 lo, f32 hi) { f32 t = (v - lo) / (hi - lo); t = t < 0 ? 0 : (t > 1 ? 1 : t); u16_((u16)(t * 65535.f + .5f)); }
    void q8(f32 v, f32 lo, f32 hi) { f32 t = (v - lo) / (hi - lo); t = t < 0 ? 0 : (t > 1 ? 1 : t); u8_((u8)(t * 255.f + .5f)); }
    void bytes(const void* p, size_t n) { size_t o = buf.size(); buf.resize(o + n); if (n) std::memcpy(&buf[o], p, n); }
    void str(std::string_view s) { u8_((u8)std::min<size_t>(s.size(), 255)); bytes(s.data(), std::min<size_t>(s.size(), 255)); }
};
struct ByteReader {                                        // never reads past the end; sets ok=false instead
    const u8* p = nullptr; size_t n = 0, at = 0; bool ok = true;
    ByteReader() = default;  ByteReader(const void* d, size_t sz) : p((const u8*)d), n(sz) {}
    size_t left() const { return n - at; }
    template <class T> T raw() { T v{}; if (at + sizeof(T) > n) { ok = false; at = n; return v; } std::memcpy(&v, p + at, sizeof(T)); at += sizeof(T); return v; }
    u8 u8_() { return raw<u8>(); } u16 u16_() { return raw<u16>(); } u32 u32_() { return raw<u32>(); } u64 u64_() { return raw<u64>(); }
    i16 i16_() { return raw<i16>(); } i32 i32_() { return raw<i32>(); }
    f32 f32_() { f32 v = raw<f32>(); if (!(v == v) || v > 1e9f || v < -1e9f) { ok = false; return 0; } return v; }
    f32 q16(f32 lo, f32 hi) { return lo + (hi - lo) * (u16_() / 65535.f); }
    f32 q8(f32 lo, f32 hi) { return lo + (hi - lo) * (u8_() / 255.f); }
    bool bytes(void* d, size_t c) { if (at + c > n) { ok = false; at = n; return false; } if (c) std::memcpy(d, p + at, c); at += c; return true; }
    std::string str() { u8 c = u8_(); if (at + c > n) { ok = false; at = n; return {}; } std::string s((const char*)p + at, c); at += c; return s; }
};

// ---- jobs ----------------------------------------------------------------------------------
void jobs_init(int threads_or_0_for_auto);
void jobs_shutdown();
void parallel_for(int count, int grain, const std::function<void(int begin, int end)>& fn);  // blocks until finished

std::string strf(const char* fmt, ...) __attribute__((format(printf, 1, 2)));

} // namespace bf
