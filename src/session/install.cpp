#include "session/install.h"
#include "session/update.h"
#include <cerrno>
#include <climits>
#include <cstdlib>
#include <dirent.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <map>
#include <poll.h>
#include <spawn.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/wait.h>
#include <unistd.h>
extern char** environ;
namespace bf {
void (*update_step)(const char*) = nullptr;
namespace {
constexpr const char* OURS[] = {"blackfriday", "blackfriday.pak", "blackfriday_update.pak", "play.sh", "blackfriday.png", "blackfriday.desktop", "README.txt", "LICENSES.txt"};      // files are only ever created and removed under these names, and the next ones
constexpr const char* PACKS[] = {OURS[1], OURS[2]}; constexpr u64 TABLE_MOST = 16 << 20, HEAD_FIRST = 128 * net::PIECE; constexpr u32 ENTRIES_MOST = 100000;            // of the table of contents of a pack: bytes at most; bytes that are asked for first; files at most
constexpr const char *MARK = ".first_start", *REPLACED = ".replaced", *TRY_A = ".try_a", *TRY_B = ".try_b";
constexpr const char *OPEN_TWICE = "The game is open twice on this computer. Close the other one, then try again.", *IN_THE_WAY = "Something lies in the place that an update needs. It does not belong to the game: ";
struct Fd { int n = -1; explicit Fd(int k = -1) : n(k) {} ~Fd() { if (n >= 0) ::close(n); } Fd(const Fd&) = delete; Fd& operator=(const Fd&) = delete; explicit operator bool() const { return n >= 0; } };
struct Place { std::string parent, base, neu, old; explicit Place(const std::string& folder) { const size_t cut = folder.rfind('/'); parent = cut == 0 ? "/" : folder.substr(0, cut); base = folder.substr(cut + 1); neu = "." + base + ".new"; old = "." + base + ".old"; } };
void step(const char* where) { if (update_step) update_step(where); }
const char* our_name(std::string_view n) { for (const char* o : OURS) if (n == o) return o; return nullptr; }
bool known(std::string_view n) { return our_name(n) || n == net::LIST_NAME; }
int open_dir(const std::string& p) { return ::open(p.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC); }
int open_side(int parent, const std::string& name) { return openat(parent, name.c_str(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC); }
bool there(int dir, const char* name) { struct stat st{}; return fstatat(dir, name, &st, AT_SYMLINK_NOFOLLOW) == 0; }
std::string shown(std::string p) { const char* h = std::getenv("HOME"); if (const std::string home = h ? h : ""; home.size() > 1 && p.starts_with(home + "/")) p = "~" + p.substr(home.size()); if (p.size() > 46) { size_t cut = p.size() - 43; while (cut < p.size() && ((u8)p[cut] & 0xC0) == 0x80) cut++; p = "..." + p.substr(cut); } return p; }      // a folder in a sentence
std::string cannot(const std::string& folder) { return "The game is not allowed to change its own folder. Move " + shown(folder) + " to a place that belongs to you, for example your home folder, then try again."; }
std::string full(u64 need, u64 free) { return "There is not enough room on the disk: this needs " + size_text(need) + ", and " + size_text(free) + " are free. Make some room, then try again."; }

// Takes away a folder that an update has left behind: our own files by their names, never anything through a link. Whatever else is in there belongs to the player and moves into the folder of the game (game < 0: it stays where it is).
// Only folders with one of our two marks, or with nothing in them. asked: the player wants an update now and the place is needed, so a folder with nothing but files of the game in it (or nothing at all) may go, too.
bool clear_side(int parent, const std::string& name, int game, bool asked) {
    { Fd d(open_side(parent, name)); if (!d) return errno == ENOENT;
      if (flock(d.n, LOCK_EX | LOCK_NB)) return false;                         // another copy is at work in there right now
      std::vector<std::string> in; if (DIR* l = fdopendir(dup(d.n))) { rewinddir(l); while (dirent* e = readdir(l)) if (std::string n = e->d_name; n != "." && n != "..") in.push_back(std::move(n)); closedir(l); }
      const bool ours = in.empty() || there(d.n, MARK) || there(d.n, REPLACED); if (!ours && !(asked && std::all_of(in.begin(), in.end(), [](const std::string& n) { return known(n); }))) return false;
      for (const std::string& n : in) if (known(n)) { unlinkat(d.n, n.c_str(), 0); step("one file away"); } else if (n == TRY_A || n == TRY_B) unlinkat(d.n, n.c_str(), AT_REMOVEDIR); else if (n != MARK && n != REPLACED && game >= 0) renameat2(d.n, n.c_str(), game, n.c_str(), RENAME_NOREPLACE);
      fsync(d.n); unlinkat(d.n, MARK, 0); unlinkat(d.n, REPLACED, 0); }                     // last, so that the next start goes on when this one stops in the middle
    return unlinkat(parent, name.c_str(), AT_REMOVEDIR) == 0;
}
bool second_copy(const std::string& folder) {               // does somebody play from this folder besides us? Their program would find other packs under its feet
    const std::string exe = folder + "/blackfriday"; bool r = false; DIR* l = opendir("/proc"); if (!l) return false;
    while (dirent* e = readdir(l)) { const int pid = std::atoi(e->d_name); if (pid <= 0 || pid == getpid()) continue; char b[PATH_MAX]; const ssize_t n = readlink(strf("/proc/%d/exe", pid).c_str(), b, sizeof b); if (n > 0 && std::string_view(b, (size_t)n) == exe) r = true; }
    closedir(l); return r;
}
bool sum_of(int fd, net::Key& sum, u64& size, const std::atomic<bool>* stop, const std::function<void(size_t)>& told = {}, u64 from = 0, u64 most = ~0ull) {          // from, most: only this part of the file
    net::Sha256 s; std::vector<u8> b((size_t)std::min<u64>(1 << 20, most)); size = 0;
    while (size < most) { if (stop && *stop) return false; const ssize_t n = pread(fd, b.data(), (size_t)std::min<u64>(b.size(), most - size), (off_t)(from + size)); if (n < 0) { if (errno == EINTR) continue; return false; } if (!n) break; s.add(b.data(), (size_t)n); size += (u64)n; if (told) told((size_t)n); }
    sum = s.done(); return true;
}
bool write_all(int fd, const void* d, size_t n, off_t at) { const u8* p = (const u8*)d; while (n) { const ssize_t k = pwrite(fd, p, n, at); if (k < 0) { if (errno == EINTR) continue; return false; } if (!k) { errno = EIO; return false; } p += k; n -= (size_t)k; at += k; } return true; }
u32 pieces_of(u64 bytes) { return (u32)((bytes + net::PIECE - 1) / net::PIECE); }
bool small_file(int dir, const char* name, const std::string& text) { Fd f(openat(dir, name, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0644)); return f && write_all(f.n, text.data(), text.size(), 0) && !fchmod(f.n, 0644) && !fsync(f.n); }
std::string first_line_of(const std::string& exe) {         // what does this program say to --version? Nobody waits for it longer than 20 seconds
    int p[2]; if (pipe2(p, O_CLOEXEC)) return {}; Fd in(p[0]); std::string out; pid_t pid = -1; int r = 0;
    { Fd w(p[1]); posix_spawn_file_actions_t a; posix_spawn_file_actions_init(&a); posix_spawn_file_actions_addopen(&a, 0, "/dev/null", O_RDONLY, 0); posix_spawn_file_actions_adddup2(&a, w.n, 1); posix_spawn_file_actions_addopen(&a, 2, "/dev/null", O_WRONLY, 0);
      char *args[] = {const_cast<char*>(exe.c_str()), const_cast<char*>("--version"), nullptr}; for (int k = 0; k < 40 && (r = posix_spawn(&pid, exe.c_str(), &a, nullptr, args, environ)) == ETXTBSY; k++) usleep(50000);
      posix_spawn_file_actions_destroy(&a); }
    if (r) { LOGW("update: the new program cannot be started: %s", std::strerror(r)); return {}; }
    const f64 end = time_now() + 20; int st = 0; bool open = true, gone = false;
    while (time_now() < end && !gone) { pollfd q{in.n, POLLIN, 0}; if (open && poll(&q, 1, 100) > 0) { char b[256]; const ssize_t n = read(in.n, b, sizeof b); if (n > 0) { if (out.size() < 400) out.append(b, (size_t)n); } else open = false; } else if (!open) usleep(20000); gone = waitpid(pid, &st, WNOHANG) == pid; }
    if (!gone) { kill(pid, SIGKILL); waitpid(pid, &st, 0); return {}; }
    if (open) { char b[256]; pollfd q{in.n, POLLIN, 0}; while (poll(&q, 1, 0) > 0) { const ssize_t n = read(in.n, b, sizeof b); if (n <= 0) break; if (out.size() < 400) out.append(b, (size_t)n); } }
    if (!WIFEXITED(st) || WEXITSTATUS(st)) return {};
    return out.substr(0, out.find('\n'));
}
std::thread g_broom; void sweep(const GameCopy& mine) {     // taking away 1.5 GB may need a moment: not on the frame
    if (g_broom.joinable()) g_broom.join(); else std::atexit([] { if (g_broom.joinable()) g_broom.join(); });
    try { g_broom = std::thread([folder = mine.folder] { const Place at(folder); Fd parent(open_dir(at.parent)), game(open_dir(folder)); if (!parent || !game) return; clear_side(parent.n, at.neu, game.n, false); clear_side(parent.n, at.old, game.n, false); }); } catch (...) {}
}
} // namespace

// ================================================================ what is in a pack ================================================================
// The table of contents at the beginning of a pack (core/core.cpp) and the check sums behind it (tools/bfpack.py). It may come from anybody. d, n: the beginning of the pack, as much of it as is here; size: the whole pack.
// Gives back how many bytes of the beginning this takes. More than n: get them, then once more. 0: no pack, one without check sums, or something in it makes no sense. What comes out lies inside of the pack, one after the other, nothing on top of anything else.
u64 PackHeads::table(const u8* d, size_t n, u64 size, bool sums, std::vector<Entry>& out) {
    out.clear(); const u64 most = std::min(size, TABLE_MOST), more = n < most ? std::min<u64>(most, (u64)n * 2 + 4096) : 0; ByteReader r(d, n); char magic[4]; if (r.bytes(magic, 4) && std::memcmp(magic, "BFPK", 4)) return 0;
    const u32 count = r.u32_(); if (!r.ok) return more; if (count > ENTRIES_MOST) return 0;
    u64 at_sums = 0, n_sums = 0; bool has = false;
    for (u32 i = 0; i < count; i++) {
        const u16 l = r.u16_(); if (!r.ok || r.left() < l + 16u) return more;
        const std::string_view name((const char*)d + r.at, l); r.at += l; const u64 at = r.u64_(), s = r.u64_(); if (name.starts_with(":for ") || s == ~0ull) continue;           // no bytes of its own
        if (at > size || s > size - at) return 0;
        if (name == ":sums") { has = true; at_sums = at; n_sums = s; } else out.push_back({at, s, {}});
    }
    if (sums) {
        if (!has || n_sums != out.size() * sizeof(net::Key) || at_sums + n_sums > most) return 0;
        if (at_sums + n_sums > n) return at_sums + n_sums;
        for (size_t i = 0; i < out.size(); i++) std::memcpy(out[i].sum.data(), d + at_sums + i * sizeof(net::Key), sizeof(net::Key));
    }
    std::sort(out.begin(), out.end(), [](const Entry& a, const Entry& b) { return a.at != b.at ? a.at < b.at : a.size < b.size; }); for (size_t i = 1; i < out.size(); i++) if (out[i].at - out[i - 1].at < out[i - 1].size) return 0;
    return n;
}
struct PackTables {                                         // of files on this computer
    static bool read(int fd, bool sums, std::vector<PackHeads::Entry>& out) {
        struct stat st{}; if (fstat(fd, &st) || !S_ISREG(st.st_mode)) return false;
        std::vector<u8> d; u64 need = std::min<u64>((u64)st.st_size, HEAD_FIRST);
        while (need > d.size()) { d.resize((size_t)need); for (size_t at = 0; at < d.size();) { const ssize_t n = pread(fd, &d[at], d.size() - at, (off_t)at); if (n < 0 && errno == EINTR) continue; if (n <= 0) return false; at += (size_t)n; } need = PackHeads::table(d.data(), d.size(), (u64)st.st_size, sums, out); }
        return need;
    }
    static void own(const GameCopy& mine, const std::atomic<bool>& stop, UpdatePlan& p) {          // what stands in our packs, as far as they do not stay
        for (int k = 0; k < 2; k++) {
            const net::GameFile* f = p.list.find(PACKS[k]); if (f && std::none_of(p.fetch.begin(), p.fetch.end(), [&](int i) { return &p.list.files[(size_t)i] == f; })) continue;
            Fd fd(::open((mine.folder + "/" + PACKS[k]).c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)); std::vector<PackHeads::Entry> in; if (!fd || !read(fd.n, false, in)) continue;
            for (const PackHeads::Entry& e : in) { UpdatePlan::Own o{{}, e.at, e.size, k}; u64 size = 0; if (stop) return; if (e.size && sum_of(fd.n, o.sum, size, &stop, {}, e.at, e.size) && size == e.size) p.own.push_back(o); }
        }
    }
    static std::string check(const std::string& path) {     // does the table say the truth? "" = yes, or it has no check sums, like those from before 1.5
        Fd fd(::open(path.c_str(), O_RDONLY | O_CLOEXEC)); std::vector<PackHeads::Entry> in; if (!fd || !read(fd.n, false, in)) return "cannot be read";
        if (!read(fd.n, true, in)) { char b[4096]; const ssize_t n = pread(fd.n, b, sizeof b, 0); return n > 0 && std::string_view(b, (size_t)n).find(":sums") != std::string_view::npos ? "has a wrong table of contents" : ""; }
        for (const PackHeads::Entry& e : in) { net::Key sum{}; u64 size = 0; if (!sum_of(fd.n, sum, size, nullptr, {}, e.at, e.size) || size != e.size || sum != e.sum) return "has a wrong check sum in its table of contents"; }
        return {};
    }
};
static void whole(UpdatePlan& p) { p.parts.clear(); p.ask.clear(); p.travel = p.bytes; for (int i : p.fetch) p.ask.push_back({i, p.list.files[(size_t)i].size}); }       // everything travels
static bool is_pack(const UpdatePlan& p, int file) { const std::string& n = p.list.files[(size_t)file].name; return n == PACKS[0] || n == PACKS[1]; }

PackHeads::PackHeads(const UpdatePlan& p) { if (!p.own.empty()) for (int i : p.fetch) if (is_pack(p, i)) { heads.push_back({i, p.list.files[(size_t)i].size}); heads.back().longer(HEAD_FIRST); } }
void PackHeads::Head::longer(u64 bytes) { d.resize((size_t)std::min<u64>(size, (u64)pieces_of(bytes) * net::PIECE)); }
std::vector<net::HaulIn::File> PackHeads::ask() const {
    std::vector<net::HaulIn::File> r; for (const Head& h : heads) if (!h.done) { net::HaulIn::File f{h.file, h.size}; const u32 a = pieces_of(h.d.size()), all = pieces_of(h.size); if (a < all) f.here.push_back({a, all - a}); r.push_back(std::move(f)); }
    return r;
}
bool PackHeads::put(int file, u32 piece, const u8* d, size_t n) { std::lock_guard lk(mu); const u64 at = (u64)piece * net::PIECE; for (Head& h : heads) if (h.file == file && at + n <= h.d.size()) std::memcpy(&h.d[(size_t)at], d, n); return true; }
bool PackHeads::read(UpdatePlan& p) {
    std::lock_guard lk(mu); bool all = true;
    for (Head& h : heads) if (!h.done) { const u64 need = table(h.d.data(), h.d.size(), h.size, true, h.in); if (need > h.d.size()) { h.longer(need); all = false; } else { h.done = true; if (!need) h.in.clear(); } }
    if (!all) return false;
    whole(p); std::map<net::Key, const UpdatePlan::Own*> have; for (const UpdatePlan::Own& o : p.own) have.emplace(o.sum, &o);
    for (const Head& h : heads) for (net::HaulIn::File& f : p.ask) {
        if (f.index != h.file) continue;
        u64 from = 0, to = 0; auto close = [&] { const u32 a = pieces_of(from), b = to == h.size ? pieces_of(to) : (u32)(to / net::PIECE); if (b > a) { f.here.push_back({a, b - a}); p.travel -= std::min(h.size, (u64)b * net::PIECE) - (u64)a * net::PIECE; } };         // from..to: bytes that we can fill in ourselves. A piece that is only partly ours has to travel
        for (size_t i = 0; i < h.in.size(); i++) {
            const Entry& e = h.in[i]; const auto o = have.find(e.sum); if (!e.size || o == have.end() || o->second->size != e.size) continue;
            p.parts.push_back({o->second->at, e.at, e.size, o->second->pack, h.file}); const u64 end = e.at + e.size, next = i + 1 < h.in.size() ? h.in[i + 1].at : h.size;
            if (e.at != to) { close(); from = e.at; }
            to = next - end < 4096 ? next : end;            // up to the next file, which begins at a 4 KB border, stand zeros
        }
        close();
    }
    return true;
}

const net::Key& maker_key() {
#if !defined(BF_RELEASE)
    static const net::Key test = [] { net::Key k{}; net::ed25519_public(k.data(), (const u8*)"only for tests, never for users!"); return k; }(); if (std::getenv("BF_UPDATE_TEST")) return test;
#endif
    return net::MAKER_KEY;
}
GameCopy game_copy(const std::string& version) {
    GameCopy c; c.version = version;
#if !defined(BF_RELEASE)
    if (!std::getenv("BF_UPDATE_TEST")) { c.why = "this is a development copy"; return c; }
#endif
    char b[PATH_MAX]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); const std::string exe(b, n > 0 ? (size_t)n : 0); const size_t cut = exe.rfind('/');
    if (cut == exe.npos || !cut || exe.substr(cut + 1) != "blackfriday") { c.why = "the program has another name, or its file has been replaced"; return c; }
    return game_copy(exe.substr(0, cut), version);
}
GameCopy game_copy(const std::string& folder, const std::string& version) {
    GameCopy c; c.version = version; struct stat st{}; const size_t cut = folder.rfind('/'); if (cut == folder.npos || cut + 1 >= folder.size() || folder[cut + 1] == '.') { c.why = "its folder is a hidden one"; return c; }
    for (const char* f : {"blackfriday", "blackfriday.pak", "play.sh"}) if (lstat((folder + "/" + f).c_str(), &st) || !S_ISREG(st.st_mode)) { c.why = std::string(f) + " is not in its folder"; return c; }
    c.folder = folder; c.takes = true; std::string t(net::LIST_MAX + 1, '\0');
    { Fd f(::open((folder + "/" + net::LIST_NAME).c_str(), O_RDONLY | O_CLOEXEC)); const ssize_t n = f ? read(f.n, t.data(), t.size()) : 0; t.resize(n > 0 ? (size_t)n : 0); }
    if (t.empty()) c.why = "it has no blackfriday.list"; else if (!net::game_list_read(t, c.list, maker_key())) c.why = "its blackfriday.list is not signed by us"; else if (net::version_order(c.list.version, version)) c.why = "its blackfriday.list belongs to version " + c.list.version;
    else for (const net::GameFile& f : c.list.files) if (lstat((folder + "/" + f.name).c_str(), &st) || !S_ISREG(st.st_mode) || (u64)st.st_size != f.size) { c.why = f.name + " is not the one of its blackfriday.list"; break; }
    if (c.why.empty()) { c.gives = true; c.text = std::move(t); } else c.list = {};
    return c;
}

// ================================================================ before the click ================================================================
std::string update_plan(const GameCopy& mine, std::string_view text, const net::Key& maker, const std::atomic<bool>& stop, UpdatePlan& out) {
    out = {}; net::GameList l; if (!net::game_list_read(text, l, maker)) return "Their version is not signed by the makers of the game, so nothing is taken from it.";
    if (net::version_order(l.version, mine.version) <= 0) return "Their version (" + l.version + ") is not newer than yours (" + mine.version + ").";
    for (size_t i = 0; i < l.files.size(); i++) {
        const net::GameFile& f = l.files[i]; if (!our_name(f.name)) return "Their version has files that this game does not know.";                    // game_list_read() has looked at that already
        Fd k(::open((mine.folder + "/" + f.name).c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)); struct stat st{}; net::Key sum{}; u64 size = 0;
        if (k && !fstat(k.n, &st) && S_ISREG(st.st_mode) && (u64)st.st_size == f.size && sum_of(k.n, sum, size, &stop) && sum == f.sum) continue;                 // this one is here already
        if (stop) return "-";
        out.fetch.push_back((int)i); out.bytes += f.size;
    }
    out.list = std::move(l); out.text = text; whole(out); if (std::any_of(out.fetch.begin(), out.fetch.end(), [&](int i) { return is_pack(out, i); })) PackTables::own(mine, stop, out);
    return stop ? "-" : "";
}
std::string update_room(const GameCopy& mine, const UpdatePlan& p) {
    const Place at(mine.folder); struct stat a{}, b{}; if (mine.folder.empty()) return "This copy of the game cannot be changed.";
    if (stat(at.parent.c_str(), &a) || lstat(mine.folder.c_str(), &b) || !S_ISDIR(b.st_mode) || a.st_dev != b.st_dev || b.st_uid != geteuid() || access(at.parent.c_str(), W_OK | X_OK) || access(mine.folder.c_str(), W_OK | X_OK)) return cannot(mine.folder);
    if (second_copy(mine.folder)) return OPEN_TWICE;
    struct statvfs v{}; const u64 need = p.bytes + (32ull << 20); if (!statvfs(at.parent.c_str(), &v)) if (const u64 free = (u64)v.f_bavail * v.f_frsize; free < need) return full(need, free);
    return {};
}

std::string disk_full(u64 need, u64 free) { return full(need, free); }
bool file_sum(int fd, net::Key& sum, u64& size, const std::atomic<bool>* stop, const std::function<void(size_t)>& told) { return sum_of(fd, sum, size, stop, told); }

// ================================================================ on its way in ================================================================
NewFolder::~NewFolder() {
    stop_writer(); for (int k : fd) if (k >= 0) ::close(k);
    if (dir >= 0) ::close(dir);                             // gives the lock back
    if (parent >= 0) { if (!ready && dir >= 0) clear_side(parent, Place(game.folder).neu, -1, false); ::close(parent); }
}
std::string NewFolder::from_disk(int e) const {
    LOGW("update: %s: %s", game.folder.c_str(), std::strerror(e)); struct statvfs v{}; const u64 free = !statvfs(Place(game.folder).parent.c_str(), &v) ? (u64)v.f_bavail * v.f_frsize : 0;
    if (e == ENOSPC || e == EDQUOT || e == EFBIG) return full(plan.bytes + (32ull << 20), free);
    if (e == EACCES || e == EPERM || e == EROFS) return cannot(game.folder);
    return std::string("The disk did not take the new version (") + std::strerror(e) + "). Your version is as it was.";
}
std::string NewFolder::open(const GameCopy& mine, const UpdatePlan& p) {
    game = mine; plan = p; const Place at(mine.folder); fd.assign(plan.list.files.size(), -1); if (std::string t = update_room(mine, p); !t.empty()) return t;
    parent = open_dir(at.parent); Fd own(open_dir(mine.folder)); if (parent < 0 || !own) return from_disk(errno);
    if (!clear_side(parent, at.old, own.n, true)) return IN_THE_WAY + shown(at.parent + "/" + at.old) + ". Move it away, then try again.";
    if (!clear_side(parent, at.neu, own.n, true)) return IN_THE_WAY + shown(at.parent + "/" + at.neu) + ". Move it away, then try again.";
    if (mkdirat(parent, at.neu.c_str(), 0700)) return from_disk(errno);
    dir = open_side(parent, at.neu); if (dir < 0 || flock(dir, LOCK_EX | LOCK_NB) || !small_file(dir, MARK, game.version + "\n")) return from_disk(errno);
    if (mkdirat(dir, TRY_A, 0700) || mkdirat(dir, TRY_B, 0700)) return from_disk(errno);
    const bool swaps = !renameat2(dir, TRY_A, dir, TRY_B, RENAME_EXCHANGE); unlinkat(dir, TRY_A, AT_REMOVEDIR); unlinkat(dir, TRY_B, AT_REMOVEDIR);
    if (!swaps) return "The disk with the game cannot swap two folders in one step, so an update would not be safe there. Move the game's folder to another disk, then try again.";
    u64 copies = 0; for (size_t i = 0; i < plan.list.files.size(); i++) {      // what stays the same: a second name for the same file, that needs neither time nor room
        const char* n = our_name(plan.list.files[i].name); if (!n) return from_disk(EINVAL); if (std::find(plan.fetch.begin(), plan.fetch.end(), (int)i) != plan.fetch.end()) continue;
        if (linkat(own.n, n, dir, n, 0)) copies += plan.list.files[i].size;
    }
    if (copies) { UpdatePlan q = plan; q.bytes += copies; if (std::string t = update_room(mine, q); !t.empty()) return t; }
    step("folder made");
    for (int i : plan.fetch) {
        const net::GameFile& f = plan.list.files[(size_t)i]; const char* n = our_name(f.name); const int k = openat(dir, n, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600); if (k < 0) return from_disk(errno); fd[(size_t)i] = k;
        if (f.size && fallocate(k, 0, 0, (off_t)f.size) && (errno == ENOSPC || errno == EDQUOT || errno == EFBIG)) return from_disk(errno);          // takes the room now. Some file systems cannot: then it shows while writing
        if (ftruncate(k, (off_t)f.size)) return from_disk(errno);
    }
    step("files made"); ring.resize(SLOTS); try { writer = std::thread([this] { write(); }); } catch (...) { return "The system is out of threads. Close some programs and try again."; }
    return {};
}
size_t NewFolder::room() { std::lock_guard lk(mu); return bad.empty() && !closing ? SLOTS - count : 0; }
bool NewFolder::put(int file, u32 piece, const u8* d, size_t n) {
    if (file < 0 || (size_t)file >= fd.size() || fd[(size_t)file] < 0 || n > net::PIECE || (u64)piece * net::PIECE + n > plan.list.files[(size_t)file].size) return false;          // cannot happen, HaulIn only passes on what was asked for
    { std::lock_guard lk(mu); if (count >= SLOTS || closing || !bad.empty()) return false; Slot& s = ring[(head + count) % SLOTS]; s.file = file; s.piece = piece; s.n = (u16)n; std::memcpy(s.d, d, n); count++; }
    cv.notify_one(); return true;
}
void NewFolder::write() {
    std::unique_lock lk(mu);
    for (;;) {
        cv.wait(lk, [&] { return count || closing; }); if (!count) return;
        const size_t from = head, n = std::min({count, SLOTS - head, (size_t)256}); const bool skip = !bad.empty(); lk.unlock(); int e = 0;
        for (size_t i = 0; i < n && !skip && !e; i++) { const Slot& s = ring[from + i]; if (!write_all(fd[(size_t)s.file], s.d, s.n, (off_t)s.piece * (off_t)net::PIECE)) e = errno ? errno : EIO; }
        std::string t = e ? from_disk(e) : std::string(); lk.lock(); head = (head + n) % SLOTS; count -= n; if (e && bad.empty()) bad = std::move(t);
    }
}
void NewFolder::stop_writer() { { std::lock_guard lk(mu); closing = true; } cv.notify_all(); if (writer.joinable()) writer.join(); }
std::string NewFolder::trouble() { std::lock_guard lk(mu); return bad; }
std::string NewFolder::finish(const std::atomic<bool>& stop, const std::string& from) {
    stop_writer(); if (!bad.empty()) return bad;
    step("everything here"); const Place at(game.folder); u64 done = 0, all = std::max<u64>(1, plan.bytes); for (const UpdatePlan::Part& p : plan.parts) all += p.size;
    const std::string wrong = "What came from " + from + " is not what the makers of the game have signed. Nothing was changed. Try again, or ask them for a new copy.";
    auto told = [&](size_t n) { done += n; part = std::min(1.f, (f32)done / (f32)all); };
    if (!plan.parts.empty()) {                              // what our own packs have
        Fd packs[2] = {Fd(::open((game.folder + "/" + PACKS[0]).c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)), Fd(::open((game.folder + "/" + PACKS[1]).c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC))}; std::vector<u8> b(1 << 20);
        for (const UpdatePlan::Part& p : plan.parts) for (u64 o = 0; o < p.size;) {
            if (stop) return "-";
            const ssize_t n = pread(packs[p.pack].n, b.data(), (size_t)std::min<u64>(b.size(), p.size - o), (off_t)(p.from + o)); if (n < 0 && errno == EINTR) continue; if (n <= 0) break;            // cannot be read any more: the check sum will not fit
            if (!write_all(fd[(size_t)p.file], b.data(), (size_t)n, (off_t)(p.to + o))) return from_disk(errno);
            o += (u64)n; told((size_t)n);
        }
        step("our parts in it");
    }
    for (int i : plan.fetch) {
        const net::GameFile& f = plan.list.files[(size_t)i]; int& k = fd[(size_t)i]; net::Key sum{}; u64 size = 0; if (k < 0) continue;         // this one was right the first time
        if (fsync(k)) return from_disk(errno);
        posix_fadvise(k, 0, 0, POSIX_FADV_DONTNEED); if (!sum_of(k, sum, size, &stop, told)) return stop ? "-" : from_disk(EIO);                    // read once more from the disk itself
        if (size != f.size || sum != f.sum) { LOGW("update: %s has the wrong check sum", f.name.c_str()); lacks = !plan.parts.empty(); return wrong; }
        if (fchmod(k, f.name == "blackfriday" || f.name == "play.sh" ? 0755 : 0644) || fsync(k)) return from_disk(errno);
        ::close(k); k = -1;
    }
    step("files right"); Fd own(open_dir(game.folder)); if (!own) return from_disk(errno);
    for (const net::GameFile& f : plan.list.files) {        // no second names on this disk: a real copy
        const char* n = our_name(f.name); if (there(dir, n)) { Fd k(openat(dir, n, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)); if (!k || fsync(k.n)) return from_disk(errno); continue; }          // a game that was unpacked a moment ago may still be on its way to the disk, too
        Fd a(openat(own.n, n, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)), b(openat(dir, n, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600)); if (!a || !b) return from_disk(errno);
        if (ioctl(b.n, FICLONE, a.n)) { std::vector<u8> buf(1 << 20); off_t o = 0; for (ssize_t r; (r = pread(a.n, buf.data(), buf.size(), o)) != 0; o += r) { if (stop) return "-"; if (r < 0 || !write_all(b.n, buf.data(), (size_t)r, o)) return from_disk(errno); } }
        net::Key sum{}; u64 size = 0; if (fsync(b.n) || !sum_of(b.n, sum, size, &stop)) return stop ? "-" : from_disk(errno); if (size != f.size || sum != f.sum) return "Your own copy of the game is damaged (" + f.name + "). Unpack the whole game again."; if (fchmod(b.n, f.name == "blackfriday" || f.name == "play.sh" ? 0755 : 0644)) return from_disk(errno);
    }
    if (!small_file(dir, net::LIST_NAME, plan.text)) return from_disk(errno);
    struct stat st{}; if (!fstat(own.n, &st)) fchmod(dir, st.st_mode & 0777);
    if (fsync(dir) || fsync(parent)) return from_disk(errno);
    step("folder complete"); const std::string says = first_line_of(at.parent + "/" + at.neu + "/blackfriday"); if (stop) return "-";
    if (says != "Black Friday " + plan.list.version) { LOGW("update: the new program says '%s'", says.c_str()); return "The new version does not start on this computer, so nothing was changed. Ask " + from + " to send it to you another way."; }
    step("ready"); ready = true; return {};
}

bool NewFolder::again(UpdatePlan& p) {
    if (!lacks) return false;
    lacks = false; part = 0; std::vector<net::HaulIn::File> rest; plan.travel = 0; plan.parts.clear();
    for (const net::HaulIn::File& f : plan.ask) if (fd[(size_t)f.index] >= 0 && !f.here.empty()) {          // the other way round: what we had left out
        net::HaulIn::File r{f.index, f.size}; u32 at = 0; for (auto [a, n] : f.here) { if (a > at) r.here.push_back({at, a - at}); at = a + n; plan.travel += std::min(f.size, (u64)at * net::PIECE) - (u64)a * net::PIECE; }
        if (at < pieces_of(f.size)) r.here.push_back({at, pieces_of(f.size) - at});
        rest.push_back(std::move(r));
    }
    if (rest.empty()) return false;
    plan.ask = std::move(rest); p = plan; { std::lock_guard lk(mu); closing = false; head = count = 0; } try { writer = std::thread([this] { write(); }); } catch (...) { return false; }
    return true;
}

// ================================================================ the exchange ================================================================
std::string update_swap(const GameCopy& mine) {
    const Place at(mine.folder); Fd parent(open_dir(at.parent)); if (mine.folder.empty() || !parent) return cannot(mine.folder); if (second_copy(mine.folder)) return OPEN_TWICE;
    { Fd d(open_side(parent.n, at.neu)); for (const char* f : {"blackfriday", "blackfriday.pak", "play.sh", net::LIST_NAME, MARK}) if (!d || !there(d.n, f)) return "The new version is not complete, so nothing was changed. Try again."; }
    Fd own(open_dir(mine.folder)); if (!own || (!there(own.n, REPLACED) && !small_file(own.n, REPLACED, mine.version + "\n")) || fsync(own.n)) return cannot(mine.folder);         // the mark of the old one, before it steps aside
    step("before the exchange"); if (renameat2(parent.n, at.neu.c_str(), parent.n, at.base.c_str(), RENAME_EXCHANGE)) { LOGW("update: the exchange failed: %s", std::strerror(errno)); unlinkat(own.n, REPLACED, 0); return cannot(mine.folder); }
    step("exchanged"); fsync(parent.n); renameat(parent.n, at.neu.c_str(), parent.n, at.old.c_str()); fsync(parent.n); step("old one named"); return {};         // from the exchange on the new version is the game, whatever happens to the rest
}
bool update_fresh(const GameCopy& mine) { return !mine.folder.empty() && !access((mine.folder + "/" + MARK).c_str(), F_OK); }
void update_tidy(const GameCopy& mine) {
    if (mine.folder.empty()) return;
    const Place at(mine.folder); Fd parent(open_dir(at.parent)); if (!parent) return;
    if (update_fresh(mine)) { Fd n(open_side(parent.n, at.neu)); if (n && there(n.n, REPLACED) && !there(parent.n, at.old.c_str())) renameat(parent.n, at.neu.c_str(), parent.n, at.old.c_str()); return; }               // it stopped between the two steps of update_swap()
    if (Fd own(open_dir(mine.folder)); own && there(own.n, REPLACED)) unlinkat(own.n, REPLACED, 0);                                    // it stopped right before the exchange: nobody has replaced this one
    if (there(parent.n, at.neu.c_str()) || there(parent.n, at.old.c_str())) sweep(mine);
}
void update_proven(const GameCopy& mine) {
    if (!update_fresh(mine)) return;
    { const Place at(mine.folder); Fd d(open_dir(mine.folder)), parent(open_dir(at.parent)); if (!d || !parent || fsync(parent.n) || unlinkat(d.n, MARK, 0) || fsync(d.n)) return; }           // nothing of the old one goes before all of this is safely on the disk
    LOGI("update: version %s has started well, the one before it can go", mine.version.c_str()); step("proven"); sweep(mine);
}
int update_check_files(const std::string& version) {
    char b[PATH_MAX]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); const std::string exe(b, n > 0 ? (size_t)n : 0); net::GameList l; std::string t = net::game_folder_check(exe.substr(0, std::min(exe.rfind('/'), exe.size())), l, maker_key());
    for (const char* n : PACKS) if (t.empty() && l.find(n)) if (const std::string w = PackTables::check(exe.substr(0, exe.rfind('/') + 1) + n); !w.empty()) t = std::string(n) + " " + w;
    if (t.empty() && l.version != version) t = strf("%s is for version %s, but the program is version %s", net::LIST_NAME, l.version.c_str(), version.c_str());
    if (t.empty()) t = strf("%zu files of version %s, %s, all as they were signed", l.files.size(), l.version.c_str(), size_text(l.bytes()).c_str()); else { std::printf("%s\n", t.c_str()); return 1; }
    std::printf("%s\n", t.c_str()); return 0;
}
int update_put_back(const std::string& version) {
    char b[PATH_MAX]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); std::string exe(b, n > 0 ? (size_t)n : 0), folder = exe.substr(0, std::min(exe.rfind('/'), exe.size())); const size_t cut = folder.rfind('/'); if (cut == folder.npos) return 1;
    const std::string name = folder.substr(cut + 1); if (name.size() < 6 || name[0] != '.' || !(name.ends_with(".old") || name.ends_with(".new"))) return 1;
    const std::string base = name.substr(1, name.size() - 5); Fd parent(open_dir(cut ? folder.substr(0, cut) : "/")); if (!parent) return 1;
    { Fd d(openat(parent.n, base.c_str(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)); if (!d || !there(d.n, MARK)) return 1; Fd own(open_side(parent.n, name)); if (!own || !there(own.n, REPLACED)) return 1; }        // only a version that has never shown its title screen, and only by the one it has replaced
    if (renameat2(parent.n, name.c_str(), parent.n, base.c_str(), RENAME_EXCHANGE)) return 1;
    const bool safe = !fsync(parent.n); Fd game(openat(parent.n, base.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC)); unlinkat(game.n, REPLACED, 0); if (safe) clear_side(parent.n, name, game.n, false); std::fprintf(stderr, "Black Friday %s is back in its place.\n", version.c_str()); return 0;
}
} // namespace bf
