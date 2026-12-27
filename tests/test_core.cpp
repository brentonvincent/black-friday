#include "core/math.h"
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <sys/wait.h>
#include <thread>
using namespace bf;
// Leaves the program in every way that forgets jobs_shutdown(). A thread that still waits would keep it alive for ever, and with it a place at the graphics card.
static int leave(std::string_view how) {
    jobs_init(6); std::atomic<int> n{0}; parallel_for(100, 1, [&](int a, int b) { n += b - a; }); if (n != 100) return 1;
    if (how == "exit") std::exit(7);
    if (how == "twice") { jobs_shutdown(); jobs_init(3); jobs_shutdown(); jobs_shutdown(); jobs_init(2); }
    if (how == "job") { const auto me = std::this_thread::get_id(); parallel_for(2000, 1, [&](int, int) { if (std::this_thread::get_id() != me) { static std::atomic_flag once; if (!once.test_and_set()) std::exit(7); } std::this_thread::sleep_for(std::chrono::microseconds(50)); }); }
    return 7;
}
int main(int argc, char** argv) {
    if (argc > 1) return leave(argv[1]);
    for (const char* how : {"return", "exit", "twice", "job"}) for (int k = 0; k < 20; k++) { int r = std::system(strf("timeout -s KILL 10 '%s' %s", argv[0], how).c_str()); if (!WIFEXITED(r) || WEXITSTATUS(r) != 7) { std::printf("leaving by '%s' hangs or fails (%d)\n", how, r); return 1; } }
    jobs_init(0); std::atomic<long> sum{0};
    for (int k = 0; k < 200; k++) { sum = 0; parallel_for(10000, 37, [&](int a, int b) { long s = 0; for (int i = a; i < b; i++) s += i; sum += s; }); BF_ASSERT(sum == 49995000L); }
    sum = 0; parallel_for(64, 1, [&](int a, int b) { for (int i = a; i < b; i++) parallel_for(100, 7, [&](int c, int d) { sum += d - c; }); }); BF_ASSERT(sum == 6400);
    mat4 p = perspective_vk_far(1.f, 1.6f, .1f, 100.f) * view_from({1, 2, 3}, quat_yaw_pitch_roll(.4f, .2f, .1f)); mat4 i = p * inverse(p);
    for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) BF_ASSERT(std::fabs(i.m[c][r] - (c == r)) < 1e-3f);
    ByteWriter w; w.u8_(7); w.f32_(1.5f); w.str("hello"); w.q16(.25f, 0, 1); ByteReader r(w.buf.data(), w.buf.size()); BF_ASSERT(r.u8_() == 7 && r.f32_() == 1.5f && r.str() == "hello" && std::fabs(r.q16(0, 1) - .25f) < 1e-4f && r.ok); r.u32_(); BF_ASSERT(!r.ok);
    BF_ASSERT(!vfs_exists("../secret") && !vfs_exists("/etc/passwd"));
    {   // the game's data file, and a small update next to it with a changed, a new and a removed file. An update made for another copy is refused
        using Files = std::vector<std::pair<std::string, std::string>>; const std::string dir = user_dir(), base = dir + "t.pak", up = dir + "t_update.pak"; u32 print = 2166136261u;
        auto put = [&](const std::string& path, const Files& files, const std::string& made_for) {
            std::string w = "BFPK"; auto raw = [&](const void* p, size_t k) { w.append((const char*)p, k); }; const u32 n = (u32)files.size() + !made_for.empty(); raw(&n, 4); u64 at = 8; for (auto& [name, text] : files) at += 18 + name.size(); if (!made_for.empty()) at += 18 + made_for.size(); print = 2166136261u;
            auto row = [&](const std::string& name, u64 offset, u64 size) { const u16 l = (u16)name.size(); raw(&l, 2); raw(name.data(), l); raw(&offset, 8); raw(&size, 8); std::string all = name; all.append((const char*)&offset, 8); all.append((const char*)&size, 8); for (char c : all) { print ^= (u8)c; print *= 16777619u; } };
            if (!made_for.empty()) row(made_for, 0, 0); for (auto& [name, text] : files) { if (text == "-") row(name, 0, ~0ull); else { row(name, at, text.size()); at += text.size(); } } for (auto& [name, text] : files) if (text != "-") raw(text.data(), text.size()); BF_ASSERT(file_write(path, w.data(), w.size()));
        };
        auto text = [](const char* name) { std::vector<u8> d; return vfs_read(name, d) ? std::string(d.begin(), d.end()) : std::string("nothing"); };
        std::remove(up.c_str()); put(base, {{"a/one.txt", "first"}, {"a/two.txt", "second"}, {"a/three.txt", "third"}}, ""); const std::string right = strf(":for %08x", print); BF_ASSERT(vfs_init(nullptr, base.c_str()) && text("a/one.txt") == "first" && vfs_list("a/", ".txt").size() == 3);
        put(up, {{"a/two.txt", "a longer second"}, {"a/three.txt", "-"}, {"a/four.txt", "fourth"}}, right); BF_ASSERT(vfs_init(nullptr, base.c_str()) && text("a/one.txt") == "first" && text("a/two.txt") == "a longer second" && text("a/three.txt") == "nothing" && !vfs_exists("a/three.txt") && text("a/four.txt") == "fourth" && vfs_list("a/", ".txt").size() == 3);
        log_set_level(LogLevel::Error); put(up, {{"a/two.txt", "x"}}, ":for 00000001"); BF_ASSERT(!vfs_init(nullptr, base.c_str()) && !vfs_exists("a/one.txt")); put(up, {{"a/two.txt", "x"}}, ""); BF_ASSERT(!vfs_init(nullptr, base.c_str())); std::remove(up.c_str()); BF_ASSERT(vfs_init(nullptr, base.c_str()) && text("a/two.txt") == "second"); std::remove(base.c_str());
    }
    {   // the pack of a map behind the others: it adds its files and replaces none, a damaged one adds nothing, and it can go away again
        const std::string dir = user_dir(), base = dir + "m.pak", one = dir + "one.pak", two = dir + "two.pak"; log_set_level(LogLevel::Error);
        auto put = [&](const std::string& path, std::vector<std::pair<std::string, std::string>> files, size_t cut = 0) { std::string w = "BFPK"; auto raw = [&](const void* p, size_t k) { w.append((const char*)p, k); }; const u32 n = (u32)files.size(); raw(&n, 4); u64 at = 8; for (auto& [name, t] : files) at += 18 + name.size(); for (auto& [name, t] : files) { const u16 l = (u16)name.size(); const u64 size = t.size(); raw(&l, 2); raw(name.data(), l); raw(&at, 8); raw(&size, 8); at += size; } for (auto& [name, t] : files) w += t; w.resize(w.size() - cut); BF_ASSERT(file_write(path, w.data(), w.size())); };
        auto text = [](const char* name) { std::vector<u8> d; return vfs_read(name, d) ? std::string(d.begin(), d.end()) : std::string("nothing"); };
        put(base, {{"mesh/a.bfm", "store a"}, {"map/store.bfmap", "store"}}); put(one, {{"map/one.bfmap", "one"}, {"mesh/a.bfm", "another a"}, {":sums", "xx"}}); put(two, {{"map/two.bfmap", "two"}, {"map/one.bfmap", "false one"}, {"mesh/b.bfm", "b"}}); BF_ASSERT(vfs_init(nullptr, base.c_str()) && !vfs_exists("map/one.bfmap"));
        BF_ASSERT(vfs_mount(one) && vfs_mount(one) && text("map/one.bfmap") == "one" && text("mesh/a.bfm") == "store a" && !vfs_exists(":sums") && vfs_list("map/", ".bfmap").size() == 2); BF_ASSERT(vfs_mount(two) && text("map/two.bfmap") == "two" && text("map/one.bfmap") == "one" && text("mesh/b.bfm") == "b");
        vfs_unmount(one); BF_ASSERT(!vfs_exists("map/one.bfmap") && text("map/two.bfmap") == "two" && text("mesh/a.bfm") == "store a"); vfs_unmount(one); vfs_unmount(two); BF_ASSERT(!vfs_exists("mesh/b.bfm") && vfs_list("map/", ".bfmap").size() == 1);
        for (int i = 0; i < 50; i++) { BF_ASSERT(vfs_mount(i & 1 ? one : two) && text(i & 1 ? "map/one.bfmap" : "map/two.bfmap").size() == 3); vfs_unmount(i & 1 ? one : two); }
        put(two, {{"map/two.bfmap", "two"}, {"mesh/0.bfm", "0"}, {"mesh/b.bfm", "b"}}, 0); put(one, {{"map/one.bfmap", "one"}, {"mesh/a.bfm", "not this"}, {"mesh/1.bfm", "1"}}, 0);           // whoever has counted the files of the game finds every one of them under its old number when maps are added
        BF_ASSERT(vfs_mount(one) && vfs_mount(two) && vfs_list("mesh/", ".bfm") == std::vector<std::string>({"mesh/a.bfm", "mesh/1.bfm", "mesh/0.bfm", "mesh/b.bfm"})); vfs_unmount(one); vfs_unmount(two);
        put(two, {{"map/two.bfmap", "two"}, {"mesh/b.bfm", "b"}}, 2); BF_ASSERT(!vfs_mount(two) && !vfs_exists("map/two.bfmap") && !vfs_mount(dir + "nobody.pak") && !vfs_mount("") && text("map/store.bfmap") == "store"); BF_ASSERT(file_write(two, "BFPK\xff\xff\xff\x7f", 8) && !vfs_mount(two));
        for (const std::string& p : {base, one, two}) std::remove(p.c_str());
    }
    jobs_shutdown(); puts("core ok");
}
