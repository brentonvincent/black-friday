// How a newer version gets into the folder of the game (session/install.h, tools/release/play.sh), played through with made-up games on the real disk. Their program is a copy of this test: it says a version,
// shows a "title screen" or refuses to start, depending on what stands behind the end of its file. The rule under test: whatever stops the update at whatever moment, afterwards the folder holds the
// whole old game or the whole new one, the next start tidies up, and nothing outside of the folder has changed.
//   test_session_install [part]        texts, copies, lists, whole, parts, traps, stops, kills, power, full, starts, way
#include "session/install.h"
#include "session/update.h"
#include <csignal>
#include <cstdarg>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <map>
#include <mutex>
#include <set>
#include <sys/mount.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
using namespace bf; namespace fs = std::filesystem;
// ---- a disk that keeps nothing it was not told to keep ----
// A program that is killed loses nothing, a PC whose power goes out does: what was written, but not flushed (fsync), may be gone, and nobody promises which part of it. So every call that changes a name or flushes something comes through
// here (a program's own functions go before those of the C library). After each of them we write down what the disk could hold if the power went out right now: every folder as it was flushed last or as it is now, every file as it was
// flushed last, or empty when it never was. A file that moves from one folder to another is in one of them, never in both or in none: all file systems with a journal promise that much. power() starts the game from every one of these states.
struct Disk {
    using State = std::map<std::string, std::string>; struct Folder { std::map<std::string, u64> safe, now; int safe_at = 0; }; struct Move { int at; u64 from, to; };
    std::recursive_mutex mu; bool on = false; fs::path side, store; int at = 0, copies = 0; std::map<u64, Folder> folders; std::map<u64, fs::path> kept; std::vector<Move> moves; std::map<State, std::string> states;
    static u64 number(const fs::path& p, bool* folder = nullptr) { struct stat st{}; if (lstat(p.c_str(), &st)) return 0; if (folder) *folder = S_ISDIR(st.st_mode); return st.st_ino; }
    static u64 number(int fd) { struct stat st{}; return fstat(fd, &st) ? 0 : (u64)st.st_ino; }
    void keep(u64 n, const fs::path& p) { const fs::path to = store / strf("%05d", copies++); if (p.string().starts_with("/proc")) fs::copy_file(p, to); else fs::copy(p, to, fs::copy_options::recursive | fs::copy_options::copy_symlinks); kept[n] = to; }        // its content as it is now is safe
    std::map<std::string, u64> names(const fs::path& p) { std::map<std::string, u64> r; for (auto& e : fs::directory_iterator(p)) r[e.path().filename().string()] = number(e.path()); return r; }
    void look() { folders[number(side)].now = names(side); for (auto& e : fs::directory_iterator(side)) folders[number(e.path())].now = names(e.path()); }
    void begin(const fs::path& s, const fs::path& st) { side = s; store = st; fs::create_directories(store); look(); for (auto& [n, f] : folders) f.safe = f.now; for (auto& d : fs::directory_iterator(side)) for (auto& e : fs::directory_iterator(d.path())) keep(number(e.path()), e.path()); on = true; }
    void write_down(const std::string& what) {
        const u64 top = number(side); const Folder& s = folders[top];
        for (int which = 0; which < 2; which++) {           // the names beside the game as flushed, or as they are now
            const auto& up = which ? s.now : s.safe; std::vector<std::pair<std::string, u64>> in(up.begin(), up.end());
            for (int bits = 0; bits < 1 << in.size(); bits++) {
                auto has = [&](u64 n, int t) { for (size_t i = 0; i < in.size(); i++) if (in[i].second == n) return (bits >> i & 1) || t <= folders[n].safe_at; return true; }; State st; bool can = true; for (const Move& m : moves) can = can && has(m.from, m.at) == has(m.to, m.at);
                if (!can) continue;
                for (size_t i = 0; i < in.size(); i++) { const Folder& f = folders[in[i].second]; st[in[i].first + "/"] = "folder"; for (auto& [n, k] : bits >> i & 1 ? f.now : f.safe) st[in[i].first + "/" + n] = folders.count(k) ? "folder" : kept.count(k) ? kept[k].string() : "lost"; }
                states.try_emplace(std::move(st), what);
            }
        }
    }
    template <class F> void did(const char* what, const char* name, F f) { std::lock_guard lk(mu); if (!on) return; on = false; at++; f(); look(); write_down(strf("%s %s, call %d", what, name, at)); on = true; }
    void lay(const fs::path& to) {                          // every state as a folder of its own
        int k = 0; for (auto& [st, what] : states) { const fs::path d = to / strf("%04d", k++); fs::create_directories(d); for (auto& [n, from] : st) if (from == "folder") fs::create_directories(d / n); else if (from == "lost") put_empty(d / n); else if (fs::is_regular_file(fs::symlink_status(from)) && fs::file_size(from) > 100000) fs::create_hard_link(from, d / n); else fs::copy(from, d / n, fs::copy_options::recursive | fs::copy_options::copy_symlinks);
            std::ofstream(to / strf("%04d.txt", k - 1)) << what; }
    }
    static void put_empty(const fs::path& p) { std::ofstream f(p); }
} g_disk;
extern "C" {
int fsync(int fd) { const int r = (int)syscall(SYS_fsync, fd); if (!r) g_disk.did("flushed", "", [&] { const u64 n = Disk::number(fd); struct stat st{}; fstat(fd, &st); if (S_ISDIR(st.st_mode)) { g_disk.look(); if (auto f = g_disk.folders.find(n); f != g_disk.folders.end()) { f->second.safe = f->second.now; f->second.safe_at = g_disk.at; } } else g_disk.keep(n, strf("/proc/self/fd/%d", fd).c_str()); }); return r; }
int openat(int d, const char* p, int flags, ...) { mode_t m = 0; if (flags & O_CREAT) { va_list a; va_start(a, flags); m = va_arg(a, mode_t); va_end(a); } const int r = (int)syscall(SYS_openat, d, p, flags, m); if (r >= 0 && (flags & O_CREAT)) g_disk.did("made", p, [&] { if (flags & O_EXCL) g_disk.kept.erase(Disk::number(r)); }); return r; }
int mkdirat(int d, const char* p, mode_t m) noexcept { const int r = (int)syscall(SYS_mkdirat, d, p, m); if (!r) g_disk.did("made", p, [&] { struct stat st{}; if (!fstatat(d, p, &st, AT_SYMLINK_NOFOLLOW)) g_disk.folders[st.st_ino] = {}; }); return r; }
int linkat(int d, const char* p, int e, const char* q, int flags) noexcept { const int r = (int)syscall(SYS_linkat, d, p, e, q, flags); if (!r) g_disk.did("linked", q, [] {}); return r; }
int unlinkat(int d, const char* p, int flags) noexcept { const int r = (int)syscall(SYS_unlinkat, d, p, flags); if (!r) g_disk.did("removed", p, [] {}); return r; }
int renameat2(int d, const char* p, int e, const char* q, unsigned flags) noexcept { const int r = (int)syscall(SYS_renameat2, d, p, e, q, flags); if (!r) g_disk.did("renamed", p, [&] { if (const u64 a = Disk::number(d), b = Disk::number(e); a != b) g_disk.moves.push_back({g_disk.at, a, b}); }); return r; }
int renameat(int d, const char* p, int e, const char* q) noexcept { return renameat2(d, p, e, q, 0); }
}
namespace {
const u8* const SEED = (const u8*)"only for tests, never for users!"; int checks = 0, failed = 0; std::string part_name;
void ok(bool good, const std::string& what) { checks++; if (!good) { failed++; std::printf("FAILED in %s: %s\n", part_name.c_str(), what.c_str()); std::fflush(stdout); } }
std::string get(const fs::path& p) { std::vector<u8> d; return fs::is_regular_file(fs::symlink_status(p)) && file_read(p.string(), d) ? std::string(d.begin(), d.end()) : std::string("?"); }
void put(const fs::path& p, const std::string& t, int mode = 0644) { fs::remove(p); FILE* f = std::fopen(p.c_str(), "wb"); BF_ASSERT(f); BF_ASSERT(std::fwrite(t.data(), 1, t.size(), f) == t.size()); std::fclose(f); chmod(p.c_str(), (mode_t)mode); }
std::string noise(size_t n, u64 seed) { Rng r(seed); std::string s(n, 0); for (size_t i = 0; i + 4 <= n; i += 4) { const u32 v = r.next(); std::memcpy(&s[i], &v, 4); } return s; }
const fs::path SCRIPT = fs::path(__FILE__).parent_path() / "../tools/release/play.sh"; fs::path ROOT, HOME; std::string SELF;                      // where everything happens; this program without its debug information
using Files = std::map<std::string, std::string>; std::map<std::string, Files> ALL;            // version -> its files, the list among them

struct Thing { std::string name, bytes; }; using Things = std::vector<Thing>;                     // what is in a pack
Things things(const std::string& version) {                 // half of it is the same in every version
    Things r{{"tex/same.bft", noise(410000, 71)}, {"tex/new.bft", noise(700000 + version.size() * 4, fnv1a(version))}, {"mesh/same.bfm", noise(300007, 72)}, {"snd/new.bfw", noise(5000, fnv1a(version) + 1)}}; for (int k = 0; k < 20; k++) r.push_back({strf("snd/same_%d.bfw", k), noise(3000 + (size_t)k * 4, 80 + (u64)k)}); return r;
}
constexpr size_t FIRST_ROW = 8 + 18 + 13;                   // where the row of ":sums" begins
std::string pack(const Things& in, const Things& says, bool sums = true) {      // like those of tools/bfpack.py. says: the things whose check sums stand in the table
    u64 at = FIRST_ROW + (sums ? 23 + 32 * says.size() : 0); for (const Thing& t : in) at += 18 + t.name.size(); const u64 at_sums = at - 32 * says.size(); std::string h = "BFPK", body; auto raw = [&](auto v) { h.append((const char*)&v, sizeof v); }; auto row = [&](const std::string& n, u64 a, u64 s) { raw((u16)n.size()); h += n; raw(a); raw(s); };
    raw((u32)(in.size() + 1 + sums)); row(":for 12345678", 0, 0); if (sums) row(":sums", at_sums, 32 * says.size()); std::vector<u64> where; for (const Thing& t : in) { at = (at + 4095) / 4096 * 4096; where.push_back(at); row(t.name, at, t.bytes.size()); at += t.bytes.size(); }
    if (sums) for (const Thing& t : says) { const net::Key k = net::sha256(t.bytes.data(), t.bytes.size()); h.append((const char*)k.data(), k.size()); }
    for (size_t i = 0; i < in.size(); i++) { h.resize((size_t)where[i], 0); h += in[i].bytes; } return h;
}
Files with_list(Files f, const std::string& version, const u8* seed = SEED) {
    net::GameList l; l.version = version; for (const char* n : {"blackfriday", "blackfriday.pak", "blackfriday_update.pak", "play.sh", "blackfriday.png", "blackfriday.desktop", "README.txt", "LICENSES.txt"}) if (f.count(n)) l.files.push_back({n, f[n].size(), net::sha256(f[n].data(), f[n].size())});
    f[net::LIST_NAME] = net::game_list_write(l, seed); return f;
}
// how: "" answers and shows its title, "liar" says another version, "dumb" does not answer, "broken" answers but cannot be played
Files game(const std::string& version, const std::string& how = "", u64 big = 1, const u8* seed = SEED) {
    Files f; f["blackfriday"] = SELF + "\nVERSION " + version + " " + how + "\n"; f["blackfriday.pak"] = pack({{"map/store.bfmap", noise(400001, big)}}, {}, false); f["blackfriday_update.pak"] = pack(things(version), things(version)); f["play.sh"] = get(SCRIPT); f["blackfriday.png"] = noise(4000, 5); f["blackfriday.desktop"] = "[Desktop Entry]\n"; f["README.txt"] = "Black Friday " + version + "\n"; f["LICENSES.txt"] = "Licenses\n"; return with_list(std::move(f), version, seed);
}
void lay(const fs::path& to, const Files& f) { fs::create_directories(to); for (auto& [n, t] : f) put(to / n, t, n == "blackfriday" || n == "play.sh" ? 0755 : 0644); }
std::string whole(const fs::path& at) {                     // which version lies here, complete and with the right rights? "" = none
    for (auto& [v, f] : ALL) { bool same = true; for (auto& [n, t] : f) { struct stat st{}; same = same && !lstat((at / n).c_str(), &st) && S_ISREG(st.st_mode) && (st.st_mode & 0777) == (n == "blackfriday" || n == "play.sh" ? 0755u : 0644u) && (size_t)st.st_size == t.size() && get(at / n) == t; } if (same) return v; }
    return {};
}
std::string beside(const fs::path& game) { std::string r; for (auto& e : fs::directory_iterator(game.parent_path())) if (e.path().filename() != game.filename()) r += e.path().filename().string() + " "; return r; }
fs::path place(const std::string& name, const std::string& version) { const fs::path p = ROOT / name / "Black Friday"; fs::remove_all(ROOT / name); lay(p, ALL[version]); put(p / "my notes.txt", "mine\n"); fs::create_directories(p / "pictures"); put(p / "pictures/one.png", "one"); fs::create_symlink("/etc/hostname", p / "a link"); return p; }
bool mine_there(const fs::path& p) { return get(p / "my notes.txt") == "mine\n" && get(p / "pictures/one.png") == "one" && fs::is_symlink(fs::symlink_status(p / "a link")); }

// What the game does between the click and the restart, without the network. "" or the sentence for the player.
int hurry = 0;                                              // microseconds between two hundred pieces
struct { u64 bytes = 0, travel = 0; int again = 0, heads = 0; } last;       // of the last take(): how much was new, how much travelled, how often finish() wanted the rest, too, and how often the tables of contents were asked for
struct Bit { int file; u32 piece; };
std::vector<Bit> bits(const std::vector<net::HaulIn::File>& ask) { std::vector<Bit> r; for (const net::HaulIn::File& f : ask) { std::vector<u8> here((size_t)((f.size + net::PIECE - 1) / net::PIECE), 0); for (auto [a, n] : f.here) for (u32 k = a; k < here.size() && k - a < n; k++) here[k] = 1; for (u32 k = 0; k < here.size(); k++) if (!here[k]) r.push_back({f.index, k}); } return r; }
size_t piece_of(const std::string& f, u32 piece, u8* b) { const size_t at = (size_t)piece * net::PIECE, k = std::min(net::PIECE, f.size() - at); std::memcpy(b, &f[at], k); return k; }
void compare(UpdatePlan& p, const Files& from) {            // the tables of contents of the new packs
    PackHeads h(p); last.heads = 0; for (std::vector<net::HaulIn::File> ask; !(ask = h.ask()).empty();) { last.heads++; for (const Bit& b : bits(ask)) { u8 d[net::PIECE]; const size_t k = piece_of(from.at(p.list.files[(size_t)b.file].name), b.piece, d); h.put(b.file, b.piece, d, k); } if (h.read(p)) return; }
}
std::string take(const fs::path& game, const Files& from, int spoil = -1, bool swap = true) {
    const GameCopy mine = game_copy(game.string(), whole(game)); std::atomic<bool> stop{false}; UpdatePlan p; std::string t = update_plan(mine, from.at(net::LIST_NAME), maker_key(), stop, p); if (!t.empty()) return t;
    compare(p, from); last.bytes = p.bytes; last.travel = 0; last.again = 0; NewFolder n; if (t = n.open(mine, p); !t.empty()) return t;
    for (;;) {
        std::vector<Bit> all = bits(p.ask); u64 travel = 0; Rng r(9); for (size_t i = all.size(); i > 1; i--) std::swap(all[i - 1], all[(size_t)r.irange(0, (int)i - 1)]);
        for (size_t i = 0; i < all.size(); i++) {
            u8 b[net::PIECE]; const size_t k = piece_of(from.at(p.list.files[(size_t)all[i].file].name), all[i].piece, b); travel += k; if ((int)i == spoil && !last.again) b[k / 2] ^= 1;
            while (!n.room()) { if (t = n.trouble(); !t.empty()) return t; usleep(200); }
            n.put(all[i].file, all[i].piece, b, k); if (hurry && i % 200 == 0) usleep((useconds_t)hurry);
        }
        ok(travel == p.travel, strf("%llu bytes were announced, %llu travelled", (unsigned long long)p.travel, (unsigned long long)travel)); last.travel += travel;
        if (t = n.finish(stop, "\u201CSam\u201D"); t.empty()) break;
        if (!n.again(p)) return t;
        last.again++;
    }
    return swap ? update_swap(mine) : "";
}
int in_child(const std::function<int()>& f, int kill_after_us = 0) {              // the exit code, or -signal
    std::fflush(nullptr); const pid_t p = fork(); if (!p) { const int r = f(); std::fflush(nullptr); std::_Exit(r); }
    if (kill_after_us) { usleep((useconds_t)kill_after_us); kill(p, SIGKILL); }
    int st = 0; waitpid(p, &st, 0); return WIFEXITED(st) ? WEXITSTATUS(st) : -WTERMSIG(st);
}
int start(const fs::path& exe, std::vector<std::string> args, int kill_after_us = 0) {      // a program of the made-up game, or its play.sh
    return in_child([&]() -> int { std::vector<char*> a{const_cast<char*>(exe.c_str())}; for (auto& s : args) a.push_back(s.data()); a.push_back(nullptr); if (const int k = open("/dev/null", O_RDWR); k >= 0) { dup2(k, 0); dup2(k, 1); dup2(open((ROOT / "said").c_str(), O_WRONLY | O_CREAT | O_APPEND, 0644), 2); } execv(exe.c_str(), a.data()); return 127; }, kill_after_us);
}
std::string played() { const fs::path p = HOME / "played"; const std::string t = get(p); fs::remove(p); return t; }       // what the started programs have written down
void after(const fs::path& g, const std::string& what, const std::string& may = "1.2 1.3") {          // the next start after something has stopped the update. may: which versions can lie here now
    const std::string v = whole(g); ok(!v.empty() && (" " + may + " ").find(" " + v + " ") != may.npos, what + ": a whole game lies in the folder, not '" + v + "', beside it " + beside(g)); for (const char* own : {"my notes.txt", "pictures/one.png", "a link"}) { int n = 0; for (const fs::path& at : {g, g.parent_path() / ".Black Friday.old", g.parent_path() / ".Black Friday.new"}) n += fs::exists(fs::symlink_status(at / own)); ok(n == 1, what + ": the player's " + own + strf(" is there %d times", n)); }
    const bool breaks = v == "bad"; const std::string then = breaks ? "1.2" : v;      // one that does not start makes room for the one before it
    played(); ok(start(g / "play.sh", {"--windowed"}) == 0, what + ": it starts"); ok(played() == (breaks ? "broken 1.3 --windowed\n" : "") + ("title " + then) + " --windowed\n", what + ": the title screen of " + then); ok(whole(g) == then && mine_there(g), what + ": still whole, with the player's files"); ok(beside(g).empty(), what + ": nothing is left beside it, but " + beside(g)); ok(!fs::exists(g / ".first_start") && !fs::exists(g / ".replaced"), what + ": no marks are left");
}

// ---- the parts ----
void texts() {
    ok(size_text(38000000) == "38 MB" && size_text(1566536352) == "1.6 GB" && size_text(4100000) == "4.1 MB" && size_text(900) == "1 KB" && size_text(0) == "1 KB", "sizes"); ok(time_text(2) == "5 seconds" && time_text(8.2) == "10 seconds" && time_text(54) == "55 seconds" && time_text(70) == "1 minute" && time_text(130) == "2 minutes" && time_text(3600) == "1 hour" && time_text(9000) == "2 and a half hours", "times");
    NetOther o; o.yes = o.newer = o.gives = true; o.host = "Sam"; o.version = "1.3"; o.room = {"Open house", "", true}; ok(version_text(o, "1.2").starts_with("This room has a newer version of the game (1.3, yours is 1.2).") && version_text(o, "1.2").find(HOME_PAGE) != std::string::npos, "a public room whose host has nothing to give: where to look"); o.room = {"Sam's store", "mop", false}; ok(version_text({}, "1.2").empty() && version_text(o, "1.2").starts_with("\u201CSam\u201D has a newer version of the game (1.3, yours is 1.2)."), "newer"); o.newer = false; o.older = o.takes = true; o.version = "1.1";
    ok(version_text(o, "1.2", true) == "\u201CSam\u201D has an older version of the game (1.1, yours is 1.2). Open a room yourself: then \u201CSam\u201D can get your version there.", "older, and it can be handed on"); ok(version_text(o, "1.2", false).ends_with("Give them yours, then play together."), "older, but this copy has nothing to give"); o.room.open_to_all = true; ok(version_text(o, "1.2", true).starts_with("This room has an older") && version_text(o, "1.2", true).find("Sam") == std::string::npos, "strangers are not named");
    UpdateView v; v.host = "Sam"; v.mine = "1.2"; v.theirs = "1.3"; v.bytes = 38000000; v.seconds = 9; v.step = UpdateStep::Offer; UpdateText t = update_text(v); ok(t.title == "\u201CSam\u201D has a newer version of the game (1.3, yours is 1.2)." && t.text.starts_with("Get it from them? 38 MB, about 10 seconds.") && t.yes && t.no && t.bar < 0, "the question: " + t.text);
    v.step = UpdateStep::Look; t = update_text(v); ok(!t.yes && t.no && t.busy, "looking has one button"); v.step = UpdateStep::Get; v.got = 15200000; v.part = .4f; t = update_text(v); ok(t.line == "15 of 38 MB, about 10 seconds left" && t.bar == .4f && !t.yes && t.no, "on its way: " + t.line); v.quiet = true; ok(update_text(v).line == "The connection is gone. Looking for \u201CSam\u201D...", "quiet"); v.quiet = false; v.seconds = 1; ok(update_text(v).line == "15 of 38 MB, almost done", "almost done");
    v.step = UpdateStep::Ready; t = update_text(v); ok(!t.yes && !t.no, "nothing to click any more"); v.step = UpdateStep::Failed; v.why = "No."; t = update_text(v); ok(t.warn && t.yes && t.no && t.title == "No.", "a message"); v.step = UpdateStep::None; ok(update_text(v).title.empty(), "nothing");
    const std::string s = "\u201CSam, 7 %.\u201D is getting your version, "; ok(update_counts(s + "0 %.", s + "24 %.") && update_counts(s + "50 %.", s + "51 %.") && !update_counts(s + "24 %.", s + "25 %.") && !update_counts(s + "99 %.", s + "100 %.") && !update_counts("", s + "0 %.") && !update_counts(s + "3 %.", "\u201CLee\u201D is getting your version, 4 %.") && !update_counts(s + "80 %.", "\u201CSam, 7 %.\u201D has your version now.") && !update_counts("\u201CLee\u201D joined.", "\u201CLee\u201D left.") && !update_counts("", ""), "the host's line in a fight: at the start, at every quarter, at the end");
}
void copies() {
    const fs::path g = place("copies", "1.2"); GameCopy c = game_copy(g.string(), "1.2"); ok(c.takes && c.gives && c.why.empty() && c.text == ALL["1.2"][net::LIST_NAME], "a finished game takes and gives: " + c.why); c = game_copy(g.string(), "1.3"); ok(c.takes && !c.gives, "a list of another version is nothing to hand on");
    unsetenv("BF_UPDATE_TEST"); c = game_copy("1.2"); ok(!c.takes && !c.gives && c.folder.empty(), "a development copy neither takes nor gives"); ok(maker_key() == net::MAKER_KEY, "without the word of the tests only the maker counts"); ok(!game_copy(g.string(), "1.2").gives, "and a list signed with the key of the tests is worth nothing"); setenv("BF_UPDATE_TEST", "1", 1); ok(!game_copy("1.2").takes, "a program with another name neither");
    auto with = [&](const char* what, const std::function<void()>& f, bool takes, bool gives) { place("copies", "1.2"); f(); const GameCopy q = game_copy(g.string(), "1.2"); ok(q.takes == takes && q.gives == gives, strf("%s: takes %d, gives %d (%s)", what, q.takes, q.gives, q.why.c_str())); ok(gives == (game_shelf(q) != nullptr), std::string(what) + ": the shelf"); };
    with("no list", [&] { fs::remove(g / net::LIST_NAME); }, true, false); with("a list of 5 KB", [&] { put(g / net::LIST_NAME, std::string(5000, 'x')); }, true, false); with("one byte of the list", [&] { std::string t = get(g / net::LIST_NAME); t[40] ^= 1; put(g / net::LIST_NAME, t); }, true, false); with("a file is longer", [&] { put(g / "README.txt", "something else entirely"); }, true, false);
    with("a file is gone", [&] { fs::remove(g / "README.txt"); }, true, false); with("no start script", [&] { fs::remove(g / "play.sh"); }, false, false); with("no pack", [&] { fs::remove(g / "blackfriday.pak"); }, false, false); with("the pack is a link", [&] { fs::rename(g / "blackfriday.pak", g / "x"); fs::create_symlink("x", g / "blackfriday.pak"); }, false, false);
    const fs::path hidden = g.parent_path() / ".Black Friday.old"; fs::rename(g, hidden); ok(!game_copy(hidden.string(), "1.2").takes, "the copy that was put aside takes nothing");
}
void lists() {
    const fs::path g = place("lists", "1.2"); const GameCopy m = game_copy(g.string(), "1.2"); std::atomic<bool> stop{false}; UpdatePlan p; const std::string good = ALL["1.3"][net::LIST_NAME]; auto names = [&] { std::string s; for (int i : p.fetch) s += p.list.files[(size_t)i].name + " "; return s; };
    ok(update_plan(m, good, maker_key(), stop, p).empty() && names() == "blackfriday blackfriday_update.pak README.txt ", "only what is new: " + names()); ok(p.bytes == ALL["1.3"]["blackfriday"].size() + ALL["1.3"]["blackfriday_update.pak"].size() + ALL["1.3"]["README.txt"].size(), "and how much that is");
    auto no = [&](const std::string& what, const std::string& text, const char* says, const net::Key& key = maker_key()) { const std::string t = update_plan(m, text, key, stop, p); ok(t.find(says) != t.npos && p.fetch.empty() && !p.bytes && p.list.files.empty(), what + ": '" + t + "'"); ok(whole(g) == "1.2" && beside(g).empty(), what + ": nothing has changed"); };
    for (size_t i = 0; i < good.size(); i += 7) { std::string t = good; t[i] ^= 1; no(strf("byte %zu changed", i), t, "not signed by the makers"); } for (const char* t : {"", "x", "Black Friday files 1\n"}) no("no list", t, "not signed by the makers"); no("cut short", good.substr(0, good.size() - 1), "not signed by the makers"); no("a line more", good + "\n", "not signed by the makers");
    no("signed by somebody else", game("1.3", "", 1, (const u8*)"only for somebody else, not ours")[net::LIST_NAME], "not signed by the makers"); no("signed for the tests, asked by a player's copy", good, "not signed by the makers", net::MAKER_KEY); no("the same version", ALL["1.2"][net::LIST_NAME], "is not newer than yours"); no("an older one", game("1.1.9")[net::LIST_NAME], "is not newer than yours");
    std::string big = get(g / "blackfriday.pak"); big[200000] ^= 1; put(g / "blackfriday.pak", big); ok(update_plan(m, good, maker_key(), stop, p).empty() && names() == "blackfriday blackfriday.pak blackfriday_update.pak README.txt ", "one's own damaged pack comes along: " + names()); stop = true; ok(update_plan(m, good, maker_key(), stop, p) == "-", "Cancel while looking");
}
void traps() {                                              // what a folder can look like that somebody has prepared
    const fs::path g = place("traps", "1.2"), side = g.parent_path(), safe = ROOT / "safe"; fs::create_directories(safe); put(safe / "blackfriday", "precious"); put(safe / "blackfriday.pak", "precious");
    auto still = [&](const std::string& what) { ok(get(safe / "blackfriday") == "precious" && get(safe / "blackfriday.pak") == "precious", what + ": files somewhere else are as they were"); ok(whole(g) == "1.2" && mine_there(g), what + ": the game, too"); };
    fs::create_directory_symlink(safe, side / ".Black Friday.new"); std::string t = take(g, ALL["1.3"]); ok(t.starts_with("Something lies in the place"), "a link instead of the new folder: " + t); still("a link"); fs::remove(side / ".Black Friday.new");
    put(side / ".Black Friday.old", "a file"); t = take(g, ALL["1.3"]); ok(t.starts_with("Something lies in the place"), "a file instead of the old folder: " + t); still("a file"); ok(get(side / ".Black Friday.old") == "a file", "it is still there"); fs::remove(side / ".Black Friday.old");
    fs::create_directories(side / ".Black Friday.new"); put(side / ".Black Friday.new/letters.txt", "private"); t = take(g, ALL["1.3"]); ok(t.starts_with("Something lies in the place") && get(side / ".Black Friday.new/letters.txt") == "private", "somebody's folder: " + t); still("somebody's folder");
    // another tool has laid a version ready there: starting the game must not touch it, only a click on "Get it" may
    fs::remove_all(side / ".Black Friday.new"); lay(side / ".Black Friday.new", ALL["1.4"]); ok(start(g / "blackfriday", {}) == 0 && played() == "title 1.2\n" && whole(side / ".Black Friday.new") == "1.4", "a version that lies ready stays"); lay(side / ".Black Friday.old", ALL["1.2"]); ok(start(g / "blackfriday", {}) == 0 && whole(side / ".Black Friday.old") == "1.2", "and an old one that is not ours"); played();
    ok(take(g, ALL["1.3"]).empty() && whole(g) == "1.3", "the click takes the place"); ok(start(g / "play.sh", {}) == 0 && whole(g) == "1.3" && beside(g).empty() && mine_there(g), "and tidies up"); played();
    // inside of our own folder: a link with the name of a game file
    place("traps", "1.2"); fs::create_directories(side / ".Black Friday.new"); put(side / ".Black Friday.new/.first_start", "1.1\n"); fs::create_symlink(safe / "blackfriday", side / ".Black Friday.new/blackfriday"); fs::create_symlink(safe, side / ".Black Friday.new/blackfriday.pak"); ok(take(g, ALL["1.3"]).empty() && whole(g) == "1.3", "links in there are only removed"); ok(get(safe / "blackfriday") == "precious" && get(safe / "blackfriday.pak") == "precious", "not followed");
    // not allowed to write
    place("traps", "1.2"); chmod(side.c_str(), 0555); t = take(g, ALL["1.3"]); chmod(side.c_str(), 0755); ok(t.starts_with("The game is not allowed to change its own folder. Move "), "beside the folder: " + t); still("no rights"); chmod(g.c_str(), 0555); t = take(g, ALL["1.3"]); chmod(g.c_str(), 0755); ok(t.starts_with("The game is not allowed"), "in the folder: " + t); still("no rights in it"); ok(beside(g).empty(), "nothing left beside it");
    // open twice
    const pid_t other = fork(); if (!other) { execl((g / "blackfriday").c_str(), "blackfriday", "--sleep", nullptr); _exit(1); }
    for (int k = 0; k < 200; k++) { char b[4096]; const ssize_t n = readlink(strf("/proc/%d/exe", (int)other).c_str(), b, sizeof b); if (n > 0 && std::string(b, (size_t)n) == (g / "blackfriday").string()) break; usleep(5000); }
    t = take(g, ALL["1.3"]); ok(t.starts_with("The game is open twice"), "a second copy: " + t); kill(other, SIGKILL); waitpid(other, nullptr, 0); still("open twice");
}
void whole_way() {
    fs::path g = place("way", "1.2"); std::string t = take(g, ALL["1.3"]); ok(t.empty(), "the usual way: " + t); ok(whole(g) == "1.3" && fs::exists(g / ".first_start"), "the new one is in its place"); ok(whole(g.parent_path() / ".Black Friday.old") == "1.2" && fs::exists(g.parent_path() / ".Black Friday.old/.replaced"), "the old one waits beside it");
    { struct stat a{}, b{}; stat((g / "blackfriday.pak").c_str(), &a); stat((g.parent_path() / ".Black Friday.old/blackfriday.pak").c_str(), &b); ok(a.st_ino == b.st_ino, "the big file was not copied"); }
    ok(update_room(game_copy(g.string(), "1.3"), {}).empty() && update_fresh(game_copy(g.string(), "1.3")), "its first start"); after(g, "the usual way"); ok(whole(g) == "1.3" && game_copy(g.string(), "1.3").gives, "it can hand itself on");
    ok(take(g, ALL["1.4"]).empty(), "the next one comes"); after(g, "the next one", "1.4"); ok(whole(g) == "1.4", "1.4");
    for (int i : {0, 700, 1300}) { g = place("way", "1.2"); t = take(g, ALL["1.3"], i); ok(t.find("is not what the makers of the game have signed") != t.npos, "one wrong bit: " + t); ok(whole(g) == "1.2" && beside(g).empty() && mine_there(g), "one wrong bit: nothing has changed"); }
    for (const char* how : {"liar", "dumb"}) { g = place("way", "1.2"); t = take(g, game("1.3", how)); ok(t.starts_with("The new version does not start on this computer, so nothing was changed."), std::string(how) + ": " + t); ok(whole(g) == "1.2" && beside(g).empty(), std::string(how) + ": nothing has changed"); }
    g = place("way", "1.2"); { const GameCopy m = game_copy(g.string(), "1.2"); std::atomic<bool> stop{false}; UpdatePlan p; ok(update_plan(m, ALL["1.3"][net::LIST_NAME], maker_key(), stop, p).empty(), "a plan"); { NewFolder n; ok(n.open(m, p).empty(), "a folder"); u8 b[net::PIECE] = {}; ok(!n.put(1, 0, b, 100) && !n.put(0, 1u << 30, b, 100) && !n.put(-1, 0, b, 1) && !n.put(99, 0, b, 1) && !n.put(0, (u32)(p.list.files[0].size / net::PIECE), b, net::PIECE), "nothing goes where nothing was asked for"); ok(beside(g) == ".Black Friday.new ", "it lies beside the game"); { NewFolder two; ok(two.open(m, p).starts_with("Something lies"), "a second update at the same time has no place"); } ok(fs::exists(g.parent_path() / ".Black Friday.new/.first_start"), "and does not take the first one away"); } ok(beside(g).empty() && whole(g) == "1.2", "Cancel takes it away"); }
    // the shelf gives exactly these files, also when the folder has been replaced meanwhile
    const GameCopy m = game_copy(g.string(), "1.2"); auto shelf = game_shelf(m); ok(shelf && shelf->list() == m.text, "a shelf"); ok(take(g, ALL["1.3"]).empty(), "replaced while it hands itself on"); u8 b[net::PIECE]; const f64 t0 = time_now(); u64 bytes = 0;
    for (int f = -1; f < 9; f++) { const u64 size = f >= 0 && f < 8 ? m.list.files[(size_t)f].size : 0; ok(shelf->read(f, (u32)((size + net::PIECE - 1) / net::PIECE), b) == -1 && shelf->read(f, ~0u, b) == -1, strf("file %d has an end", f)); std::string all; for (u32 k = 0; (u64)k * net::PIECE < size;) { const int n = shelf->read(f, k, b); if (n < 0) break; if (!n) { usleep(50); continue; } all.append((char*)b, (size_t)n); k++; } bytes += all.size(); if (size) ok(all == ALL["1.2"][m.list.files[(size_t)f].name], "the shelf gives " + m.list.files[(size_t)f].name); }
    std::printf("  the shelf: %.0f MB/s\n", (f64)bytes / 1e6 / (time_now() - t0));
}
void parts() {                                              // most of a new pack stands in our own already, and only the rest travels. Whatever is wrong with that: a whole game at the end
    u64 same = 0; for (const Thing& t : things("1.3")) if (t.name.find("same") != t.name.npos) same += t.bytes.size();
    fs::path g = place("parts", "1.2"); auto came = [&](const std::string& what, bool saves, int again = 0) {
        ok(whole(g) == "1.3", what + ": the new one is in its place"); ok(last.again == again, what + strf(": the rest was asked for %d times", last.again)); const u64 saved = last.bytes - last.travel; ok(again || (saves ? saved > same * 98 / 100 && saved < same + 30 * 4096 : !saved), what + strf(": %llu of %llu bytes travelled, %llu are the same", (unsigned long long)last.travel, (unsigned long long)last.bytes, (unsigned long long)same));
        ok(again ? last.travel == last.bytes : true, what + ": nothing travelled twice"); after(g, what); };
    ok(take(g, ALL["1.3"]).empty(), "the usual way"); came("the usual way", true); std::printf("  %.0f of %.0f KB travel, %.0f KB are the same in both packs\n", last.travel / 1e3, last.bytes / 1e3, same / 1e3);
    ok(start(g / "blackfriday", {"--check-files"}) == 0, "the check before a release finds nothing wrong with it");
    // a pack as tools/bfpack.py wrote it when this began, with 1.5. Every later version has to read it like this, or everything travels whole again
    { static constexpr char HEAD[] =
            "4246504b050000000d003a666f72203030303030303261000000000000000000000000000000000c007465782f676f6e652e6266740000000000000000ffffffffffffffff05003a73756d7392000000"
            "00000000400000000000000009007465782f782e6266740010000000000000881300000000000009007465782f792e6266740030000000000000b80b000000000000c59d3c0480cc2d71d8f646e735e9"
            "2da65450311eec46e81a5db8c7e6e8a92054024c9d5c1b45947d2211841d875e995c65891259f4c29218396bd814baf8e5a5";
      std::string fresh; for (size_t i = 0; i + 1 < sizeof HEAD; i += 2) fresh += (char)std::stoi(std::string(HEAD + i, 2), nullptr, 16);
      fresh.resize(4096, 0); fresh += std::string(5000, 'x'); fresh.resize(12288, 0); fresh += std::string(3000, 'y'); const Files before = ALL["1.2"], good = ALL["1.3"]; Files a = before, b = good; a["blackfriday_update.pak"] = pack({{"tex/under_another_name.bft", std::string(5000, 'x')}}, {}, false); b["blackfriday_update.pak"] = fresh; ALL["1.2"] = with_list(std::move(a), "1.2"); ALL["1.3"] = b = with_list(std::move(b), "1.3");
      g = place("parts", "1.2"); const std::string t = take(g, b); ok(t.empty() && whole(g) == "1.3" && !last.again && last.bytes - last.travel == 6 * net::PIECE, "the pack that is written down here: " + t + strf(", %llu of %llu bytes travelled", (unsigned long long)last.travel, (unsigned long long)last.bytes)); ok(start(g / "blackfriday", {"--check-files"}) == 0, "the pack that is written down here is a good one"); ALL["1.2"] = before; ALL["1.3"] = good; g = place("parts", "1.2"); ok(take(g, ALL["1.3"]).empty(), "as before"); }
    // our own pack
    auto spoil = [](const fs::path& game, size_t at) { std::string s = get(game / "blackfriday_update.pak"); s[at] ^= 4; put(game / "blackfriday_update.pak", s); }; const size_t in_same = ALL["1.2"]["blackfriday_update.pak"].find(things("1.2")[2].bytes) + 1000;
    g = place("parts", "1.2"); spoil(g, in_same); { Files f = ALL["1.2"]; f["blackfriday_update.pak"] = get(g / "blackfriday_update.pak"); ALL["1.2 "] = f; } { const GameCopy m = game_copy(g.string(), "1.2"); std::atomic<bool> stop{false}; UpdatePlan p; ok(update_plan(m, ALL["1.3"][net::LIST_NAME], maker_key(), stop, p).empty(), "a plan"); compare(p, ALL["1.3"]); ok(p.parts.size() == 21, strf("the damaged one of 22 is not taken: %zu", p.parts.size())); } ALL.erase("1.2 ");
    for (int how = 0; how < 3; how++) {                     // it changes after we have looked at it: another bit, cut short, gone
        g = place("parts", "1.2"); static fs::path own; static int what, times; own = g / "blackfriday_update.pak"; what = how; times = 0; static size_t bit; bit = in_same; update_step = [](const char* w) { if (std::string(w) == "everything here" && !times++) { std::string s = get(own); if (what == 0) s[bit] ^= 4; else s.resize(500000); if (what == 2) fs::remove(own); else put(own, s); } };
        const std::string t = take(g, ALL["1.3"]); update_step = nullptr; ok(t.empty(), "our pack changes meanwhile: " + t); came(strf("our pack changes meanwhile, %d", how), true, 1);
    }
    // a table of contents that says something else than what is in the pack, in a game that we have signed all the same
    const Files good = ALL["1.3"]; auto sent = [&](const std::string& p) { Files f = good; f["blackfriday_update.pak"] = p; f = with_list(std::move(f), "1.3"); ALL["1.3"] = f; g = place("parts", "1.2"); return take(g, f); }; const Things now = things("1.3"); std::string p = good.at("blackfriday_update.pak");
    std::string t = sent(pack(now, things("1.2"))); ok(t.empty(), "it says that nothing is new: " + t); came("it says that nothing is new", true, 1); ok(start(g / "blackfriday", {"--check-files"}) == 1, "the check before a release sees that");
    Things other = now; other[0] = now[2]; t = sent(pack(now, other)); ok(t.empty(), "a sum of another size: " + t); ok(whole(g) == "1.3" && !last.again, "is taken for what it is"); after(g, "a sum of another size"); { std::string gap = p; const size_t end = gap.find(now[0].bytes) + now[0].bytes.size(); gap[end + 5] = 1; t = sent(gap); ok(t.empty(), "something else than zeros between two files: " + t); came("between two files", true, 1); }
    auto edit = [&](size_t at, const auto& v) { std::string s = p; std::memcpy(&s[at], &v, sizeof v); return s; }; const size_t row = FIRST_ROW + 7, second = FIRST_ROW + 23 + 2 + now[0].name.size(); const struct { const char* what; std::string p; int check; } WRONG[] = {{"no check sums, as before 1.5", pack(now, {}, false), 0}, {"one check sum is missing", edit(row + 8, (u64)(32 * now.size() - 32)), 1}, {"half a check sum too much", edit(row + 8, (u64)(32 * now.size() + 16)), 1}, {"the check sums lie behind the end", edit(row, (u64)p.size()), 1}, {"a place that is far too large", edit(row, ~0ull - 100), 1},
        {"a file reaches past the end", edit(second + 8, (u64)p.size()), 1}, {"two files on top of each other", edit(second + 8, (u64)(now[0].bytes.size() + 5000)), 1}, {"four billion files", edit(4, ~0u), 1}, {"more files than there are", edit(4, (u32)(now.size() + 40)), 1}, {"a very long name", edit(FIRST_ROW, (u16)65535), 1}, {"no pack at all", noise(p.size(), 4), 1}, {"ten bytes", "BFPK\1\0\0\0\5\0", 1}, {"an empty file", "x", 1}};
    for (auto& w : WRONG) { t = sent(w.p); ok(t.empty(), std::string(w.what) + ": " + t); came(w.what, false); ok(start(g / "blackfriday", {"--check-files"}) == w.check, std::string(w.what) + ": the check before a release"); }
    ALL["1.3"] = good;
    // a new big file that holds everything, and no update beside it any more: what stands in both of ours is used
    { const Files before = ALL["1.2"]; const Things base{{"map/store.bfmap", noise(90000, 5)}, {"tex/old.bft", noise(250000, 6)}}; Files a = before, b = good; a["blackfriday.pak"] = pack(base, base); Things all = base; for (const Thing& x : now) all.push_back(x); b["blackfriday.pak"] = pack(all, all); b.erase("blackfriday_update.pak"); ALL["1.2"] = a = with_list(std::move(a), "1.2"); ALL["1.3"] = b = with_list(std::move(b), "1.3");
      g = place("parts", "1.2"); t = take(g, b); ok(t.empty(), "one big file instead of two: " + t); const u64 kept = same; same += 340000; came("one big file instead of two", true); same = kept; ALL["1.2"] = before; ALL["1.3"] = good; }
    // a table that is longer than what we ask for first
    { Things many = now; for (int k = 0; k < 2500; k++) many.push_back({strf("tex/a_rather_long_name_for_something_small_%04d.bft", k), noise(40 + (size_t)k % 9 * 4, 1000 + (u64)k)}); const std::string old = pack(many, many); many[1].bytes[7] ^= 1; const std::string fresh = pack(many, many); const Files before = ALL["1.2"]; Files a = before; a["blackfriday_update.pak"] = old; ALL["1.2"] = with_list(std::move(a), "1.2"); t = sent(fresh); const int heads = last.heads; const u64 program = good.at("blackfriday").size();      // the program is new in any case, and big when the sanitizers are in it
      ok(t.empty() && whole(g) == "1.3" && !last.again && last.travel > program && last.travel - program < (last.bytes - program) / 5, "a long table: " + t + strf(", %.0f of %.0f KB travelled", last.travel / 1e3, last.bytes / 1e3)); ok(heads > 1 && heads < 5, strf("a long table is asked for %d times", heads)); after(g, "a long table"); ALL["1.2"] = before; ALL["1.3"] = good; }
    // and anything at all in the table
    g = place("parts", "1.2"); const GameCopy m = game_copy(g.string(), "1.2"); std::atomic<bool> stop{false}; UpdatePlan plan; ok(update_plan(m, good.at(net::LIST_NAME), maker_key(), stop, plan).empty(), "a plan"); Rng r(77); const size_t table = p.find(now[0].bytes); int understood = 0, most = 0; constexpr int N = 4000; bool sane = true;
    for (int i = 0; i < N; i++) {
        Files f = good; std::string& s = f["blackfriday_update.pak"]; for (int k = 1 + (int)(r.next() % 6); k--;) { const size_t at = r.next() % table; if (r.chance(.4f)) s[at] = (char)r.next(); else if (r.chance(.5f)) s[at] ^= (char)(1 << r.next() % 8); else { const u64 v = r.chance(.5f) ? r.next() : ~0ull - r.next() % 9000; std::memcpy(&s[at], &v, std::min<size_t>(8, table - at)); } }
        UpdatePlan q = plan; compare(q, f); most = std::max(most, last.heads); understood += !q.parts.empty(); u64 to = 0, travel = 0; std::vector<std::pair<u64, u64>> ours; int at = -1;
        for (const UpdatePlan::Part& x : q.parts) { const u64 size = q.list.files[(size_t)x.file].size; sane &= x.pack == 1 && x.size && x.to >= to && x.to + x.size <= size && x.from + x.size <= ALL["1.2"]["blackfriday_update.pak"].size(); at = x.file; if (!ours.empty() && x.to - to < 4096) ours.back().second = x.to + x.size; else ours.push_back({x.to, x.to + x.size}); to = x.to + x.size; }
        for (const net::HaulIn::File& x : q.ask) { for (auto [a, n] : x.here) { const u64 b = (u64)a * net::PIECE, e = std::min(x.size, (u64)(a + n) * net::PIECE); sane &= n && x.index == at && b < e; bool in = false; for (auto& o : ours) in |= b >= o.first && e <= (o.second + 4095 < x.size ? o.second + 4095 : x.size); sane &= in; } }
        for (const Bit& b : bits(q.ask)) travel += std::min<u64>(net::PIECE, q.list.files[(size_t)b.file].size - (u64)b.piece * net::PIECE);
        sane &= travel == q.travel && q.bytes == plan.bytes && q.fetch == plan.fetch;
    }
    ok(sane, "whatever the table says, only our own bytes go into the new pack, inside of it, and the rest is asked for"); ok(most < 12, strf("it is asked for %d times at most", most)); ok(understood > N / 20, strf("%d of %d damaged tables still make sense", understood, N)); std::printf("  %d damaged tables of contents: %d still make sense, asked for %d times at most\n", N, understood, most);
}
int STOP_AT = -1, STEPS = 0; std::vector<std::string> WHERE;
void stops() {                                              // the power goes out at every single step
    update_step = [](const char* w) { if (STEPS++ == STOP_AT) kill(getpid(), SIGKILL); WHERE.push_back(w); };
    fs::path g = place("stops", "1.2"); STEPS = 0; ok(take(g, ALL["1.3"]).empty(), "counting the steps"); const std::vector<std::string> names = WHERE; const int n = STEPS; ok(n >= 9, strf("%d steps", n)); int old = 0;
    for (int i = 0; i < n; i++) {
        g = place("stops", "1.2"); STEPS = 0; STOP_AT = i; const std::string what = strf("stopped at step %d (%s)", i, names[(size_t)i].c_str()); ok(in_child([&] { return take(g, ALL["1.3"]).empty() ? 0 : 1; }) == -SIGKILL, what); STOP_AT = -1; const std::string v = whole(g); old += v == "1.2";
        const fs::path copy = ROOT / "stops2"; fs::remove_all(copy); fs::copy(g.parent_path(), copy, fs::copy_options::recursive | fs::copy_options::copy_symlinks); after(g, what);
        ok(take(copy / "Black Friday", ALL["1.4"]).empty() && whole(copy / "Black Friday") == "1.4", what + ": the next try works at once"); after(copy / "Black Friday", what + ", tried again", "1.4"); }
    ok(old > 5 && old < n, strf("the old one was left %d of %d times", old, n));
    // and while the old one is being taken away
    for (int i = 0; i < 12; i++) { g = place("stops", "1.2"); ok(take(g, ALL["1.3"]).empty(), "in place"); STEPS = 0; STOP_AT = i; const int r = in_child([&] { const GameCopy m = game_copy(g.string(), "1.3"); update_proven(m); usleep(300000); return 0; }); STOP_AT = -1; ok(whole(g) == "1.3", strf("tidying up stopped at step %d (%d)", i, r)); after(g, strf("tidying up stopped at step %d", i)); }
    update_step = nullptr;
}
void kills() {                                              // and at any moment
    fs::path g = place("kills", "1.2"); hurry = 3000; f64 t = time_now(); ok(take(g, ALL["1.3"]).empty(), "how long it takes"); const f64 usual = time_now() - t; Rng r((u64)time(nullptr)); int fresh = 0, done = 0; constexpr int N = 40;
    for (int i = 0; i < N; i++) { g = place("kills", "1.2"); const int us = 1000 + (int)(r.range(0, 1.05f) * (f32)usual * 1e6f); const int rc = in_child([&] { return take(g, ALL["1.3"]).empty() ? 0 : 1; }, us); done += rc == 0; fresh += whole(g) == "1.3"; after(g, strf("killed after %.0f ms of %.0f", us / 1e3, usual * 1e3)); }
    hurry = 0; std::printf("  killed %d times within %.2f s: %d times the old one was left, %d times the new one\n", N - done, usual, N - fresh, fresh);
}
void power() {                                              // the power goes out, and the disk forgets what was not flushed
    const fs::path images = ROOT / "images"; auto play_all = [&](const char* when, const char* may, size_t least) {
        std::vector<fs::path> all; for (auto& e : fs::directory_iterator(images)) if (e.is_directory()) all.push_back(e.path()); std::sort(all.begin(), all.end()); ok(all.size() >= least, strf("%s: %zu states", when, all.size())); int n[3] = {};
        for (const fs::path& p : all) { const std::string v = whole(p / "Black Friday"); n[v == "1.2" ? 0 : !v.empty() ? 1 : 2]++;
            for (const char* side : {".Black Friday.old", ".Black Friday.new"}) if (fs::exists(p / "Black Friday/.first_start") && fs::exists(p / side / ".replaced")) ok(!whole(p / side).empty(), strf("%s, power out after: %s: as long as the way back is open, it leads to a whole game", when, get(p.string() + ".txt").c_str()));
            after(p / "Black Friday", strf("%s, power out after: %s", when, get(p.string() + ".txt").c_str()), may); }
        std::printf("  %s: %zu different states of the disk, the old version whole in %d, the new one in %d, none in %d\n", when, all.size(), n[0], n[1], n[2]); fs::remove_all(images); fs::create_directories(images); };
    fs::create_directories(images); fs::path g = place("power", "1.2"); g_disk.begin(g.parent_path(), ROOT / "store"); ok(take(g, ALL["1.3"]).empty(), "from the click to the exchange"); g_disk.on = false; g_disk.lay(images); g_disk.states.clear(); play_all("before the restart", "1.2 1.3", 20);
    g_disk.on = true; { const GameCopy m = game_copy(g.string(), "1.3"); update_tidy(m); update_proven(m); } for (int k = 0; k < 400 && !beside(g).empty(); k++) usleep(5000); usleep(20000); g_disk.on = false; ok(beside(g).empty() && mine_there(g), "the old one is gone"); g_disk.lay(images); play_all("after the title screen", "1.3", 10);
    g = place("power", "1.2"); ALL["bad"] = game("1.3", "broken"); ok(take(g, ALL["bad"]).empty(), "one that does not start"); setenv("BF_POWER", images.c_str(), 1); played(); ok(start(g / "play.sh", {}) == 0 && whole(g) == "1.2", "the old one is back"); unsetenv("BF_POWER"); played(); play_all("on the way back", "1.2 bad", 5); ALL.erase("bad");
}
void inside(const fs::path& small) {                        // on a disk of 60 MB of our own (a namespace that ends with us)
    ROOT = small; HOME = small / "home"; fs::create_directories(HOME); setenv("XDG_DATA_HOME", HOME.c_str(), 1); const fs::path g = place("full", "1.2"); const std::string fill = "filler";
    auto left = [&](u64 free_mb) { fs::remove(small / fill); const int k = open((small / fill).c_str(), O_CREAT | O_WRONLY, 0600); const u64 free = fs::space(small).available; BF_ASSERT(!posix_fallocate(k, 0, (off_t)(free - (free_mb << 20)))); close(k); };
    std::string t = take(g, ALL["1.3"], -1, false); ok(t.empty(), "enough room: " + t); fs::remove_all(g.parent_path() / ".Black Friday.new");
    left(20); t = take(g, ALL["1.3"]); ok(t.starts_with("There is not enough room on the disk: this needs ") && t.ends_with(" MB are free. Make some room, then try again."), "too little room: " + t); ok(whole(g) == "1.2" && beside(g).empty(), "nothing has changed"); fs::remove(small / fill);
    update_step = [](const char* w) { if (std::string(w) == "files made") { const int k = open((ROOT / "filler").c_str(), O_CREAT | O_WRONLY, 0600); std::string mb(1 << 20, 'x'); while (write(k, mb.data(), mb.size()) > 0) {} for (char c = 'x'; write(k, &c, 1) == 1;) {} close(k); } };
    t = take(g, ALL["1.3"]); update_step = nullptr; ok(t.empty() || t.starts_with("There is not enough room on the disk"), "somebody else fills the disk in the middle: " + t); fs::remove(small / fill); if (t.empty()) ok(whole(g) == "1.3", "the room had been taken before"); else ok(whole(g) == "1.2" && beside(g).empty(), "nothing has changed");
    const fs::path h = place("mount", "1.2"); const fs::path m = small / "mount/other"; fs::create_directories(m); ok(!mount("none", m.c_str(), "tmpfs", 0, "size=50m"), "a disk of its own"); lay(m, ALL["1.2"]); t = take(m, ALL["1.3"]); ok(t.starts_with("The game is not allowed to change its own folder"), "the folder is the beginning of a disk: " + t); ok(whole(m) == "1.2", "nothing has changed"); (void)h;
}
void full_disk() {
    const fs::path at = ROOT / "small"; fs::create_directories(at); char me[4096]; const ssize_t n = readlink("/proc/self/exe", me, sizeof me - 1); me[n > 0 ? n : 0] = 0;
    const int r = in_child([&] { execlp("unshare", "unshare", "-Urm", "sh", "-c", "mount -t tmpfs -o size=60m none \"$2\" && exec \"$1\" --inside \"$2\"", "sh", me, at.c_str(), nullptr); return 127; }); ok(r == 0, strf("on a small disk (%d)", r));
    // a disk that cannot promise the room beforehand: the writing itself fails
    const fs::path g = place("limit", "1.2"); std::string said; const int k = in_child([&] { signal(SIGXFSZ, SIG_IGN); update_step = [](const char* w) { if (std::string(w) == "files made") { const rlimit l{300000, 300000}; setrlimit(RLIMIT_FSIZE, &l); } }; const std::string t = take(g, ALL["1.3"]); return t.starts_with("There is not enough room on the disk") ? 0 : 1; }); ok(k == 0, "the disk refuses in the middle"); ok(whole(g) == "1.2" && beside(g).empty() && mine_there(g), "nothing has changed"); after(g, "a disk that refuses", "1.2");
}
void starts() {                                             // play.sh: a new version that does not get as far as its title screen
    for (const char* sh : {"/bin/sh", "/bin/bash", "/bin/dash", "/bin/busybox"}) if (fs::exists(sh)) ok(start(sh, std::string(sh).ends_with("busybox") ? std::vector<std::string>{"sh", "-n", SCRIPT.string()} : std::vector<std::string>{"-n", SCRIPT.string()}) == 0, std::string("play.sh is right for ") + sh);
    ok(start(place("starts", "1.2") / "play.sh", {"--check"}) == 0, "play.sh finds everything it needs on this computer");
    Files bad = game("1.3", "broken"); ALL["bad"] = bad; const fs::path bin = ROOT / "bin"; fs::create_directories(bin); put(bin / "notify-send", "#!/bin/sh\nprintf '%s|' \"$@\" >> \"$(dirname \"$0\")/shown\"\n", 0755); const std::string path = getenv("PATH"); setenv("PATH", (bin.string() + ":" + path).c_str(), 1); auto shown = [&] { const std::string t = get(bin / "shown"); fs::remove(bin / "shown"); return t; };
    fs::path g = place("starts", "1.2"); ok(take(g, bad).empty() && whole(g) == "bad", "it answers, so it gets its place"); played(); shown(); ok(start(g / "play.sh", {"--windowed", "--rejoin", "--set", "a b=c d"}) == 0, "started"); ok(played() == "broken 1.3 --windowed --rejoin --set a b=c d\ntitle 1.2 --windowed --set a b=c d\n", "the new one breaks, the old one is back");
    std::string t = shown(); ok(t == "-a|Black Friday|-u|critical|Black Friday|The new version does not start on this computer. The one before it is back in its place.|", "and says so: " + t); ok(whole(g) == "1.2" && mine_there(g) && beside(g).empty(), "all as before, beside it " + beside(g)); ok(!fs::exists(g / ".replaced") && !fs::exists(g / ".first_start"), "no marks");
    g = place("starts", "1.2"); ok(take(g, ALL["1.3"]).empty(), "a good one"); played(); ok(start(g / "play.sh", {"--rejoin"}) == 0 && played() == "title 1.3 --rejoin\n" && shown() == "?", "a good one starts and stays"); after(g, "a good one");
    // stopped between the two steps of the exchange, and the new one does not work
    g = place("starts", "1.2"); ok(take(g, bad).empty(), "once more"); fs::rename(g.parent_path() / ".Black Friday.old", g.parent_path() / ".Black Friday.new"); played(); ok(start(g / "play.sh", {}) == 0 && played() == "broken 1.3\ntitle 1.2\n" && whole(g) == "1.2" && beside(g).empty(), "also from the other name"); shown();
    // it takes the whole computer down with it, twice
    Files hang = game("1.3", "hang"); ALL["hang"] = hang; g = place("starts", "1.2"); ok(take(g, hang).empty(), "in place"); played();
    for (int i = 0; i < 2; i++) { const pid_t p = fork(); if (!p) { setpgid(0, 0); execl((g / "play.sh").c_str(), "play.sh", nullptr); _exit(127); } setpgid(p, p); for (int k = 0; k < 600 && !fs::exists(HOME / "played"); k++) usleep(5000); ok(played() == "hang 1.3\n", "it hangs"); kill(-p, SIGKILL); waitpid(p, nullptr, 0); ok(whole(g) == "hang", "still the new one"); }
    ok(start(g / "play.sh", {}) == 0 && played() == "title 1.2\n" && whole(g) == "1.2", "the third start brings the old one back"); shown(); ALL.erase("hang"); ALL.erase("bad");
    // asked for without reason
    g = place("starts", "1.2"); ok(start(g / "blackfriday", {"--put-back"}) != 0 && whole(g) == "1.2", "nothing to put back"); ok(take(g, ALL["1.3"]).empty() && start(g / "play.sh", {}) == 0, "a good one"); lay(g.parent_path() / ".Black Friday.old", ALL["1.2"]); ok(start(g.parent_path() / ".Black Friday.old/blackfriday", {"--put-back"}) != 0 && whole(g) == "1.3", "a version that works is not taken back"); setenv("PATH", path.c_str(), 1);
}
void way_back() {                                           // the file that leads back to the room
    const std::string f = user_dir() + "rejoin"; auto lay_file = [&](const std::string& t, int mode = 0600) { put(f, t, mode); }; lay_file("room=Sam's = store\npassword=mop bucket=27\nat=\nhost=Sam\ntrouble=\n"); Rejoin r = update_rejoin(); ok(r.yes && r.room.name == "Sam's = store" && r.room.password == "mop bucket=27" && !r.room.open_to_all && r.host == "Sam" && r.at.empty() && r.trouble.empty(), "the way back"); ok(!fs::exists(f), "read once"); ok(!update_rejoin().yes, "and gone"); lay_file("room=Open house\npassword=\nat=\nhost=Sam\ntrouble=\n"); r = update_rejoin(); ok(r.yes && r.room.open_to_all && r.room.name == "Open house", "the way back into a public room"); lay_file("room=\npassword=\nat=192.168.1.20:27500\nhost=Sam\ntrouble=\n"); r = update_rejoin(); ok(r.yes && !r.room.open_to_all && r.at == "192.168.1.20:27500", "the way back to an address");
    lay_file("room=x\npassword=y\n", 0644); ok(!update_rejoin().yes && !fs::exists(f), "readable by others: not used, and gone"); lay_file("room=x\npassword=y\n"); const timespec old[2] = {{time(nullptr) - 3600, 0}, {time(nullptr) - 3600, 0}}; utimensat(AT_FDCWD, f.c_str(), old, 0); ok(!update_rejoin().yes && !fs::exists(f), "an hour old"); fs::create_symlink("/etc/hostname", f); ok(!update_rejoin().yes, "a link"); fs::remove(f);
    for (const std::string& t : {std::string(), std::string("\n\n\n"), std::string("===="), std::string(100000, 'x'), std::string("room"), noise(3000, 4)}) { lay_file(t); ok(!update_rejoin().yes && !fs::exists(f), "nonsense"); } lay_file("at=192.168.1.5:27500\npassword=y"); r = update_rejoin(); ok(r.yes && r.at == "192.168.1.5:27500" && r.room.password == "y", "an address");
}
// ---- the program of the made-up games ----
int play(int argc, char** argv, const std::string& version, const std::string& how) {
    const std::string first = argc > 1 ? argv[1] : ""; if (first == "--version") { if (how == "dumb") return 1; std::printf("Black Friday %s\n", how == "liar" ? "9.9" : version.c_str()); return 0; }
    if (first == "--put-back") { const char* to = getenv("BF_POWER"); if (!to) return update_put_back(version); char b[4096]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); g_disk.begin(fs::path(std::string(b, (size_t)n)).parent_path().parent_path(), fs::path(to).parent_path() / "store2"); const int r = update_put_back(version); g_disk.on = false; g_disk.lay(to); return r; }
    if (first == "--sleep") { sleep(60); return 0; }
    if (first == "--check-files") { log_set_level(LogLevel::Error); return update_check_files(version); }
    std::string t = (how.empty() ? "title" : how) + " " + version; for (int i = 1; i < argc; i++) t += std::string(" ") + argv[i]; { const int k = open((user_dir() + "../played").c_str(), O_WRONLY | O_CREAT | O_APPEND, 0644); t += "\n"; if (write(k, t.data(), t.size())) {} close(k); }
    if (how == "broken") return 134;
    if (how == "hang") { sleep(60); return 0; }
    log_set_level(LogLevel::Error); update_start(version); update_shown(); return 0;
}
} // namespace
int main(int argc, char** argv) {
    { std::vector<u8> d; file_read("/proc/self/exe", d); if (d.empty()) { char b[4096]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); if (n > 0) file_read(std::string(b, (size_t)n), d); } const std::string_view all((const char*)d.data(), d.size()); const size_t tail = all.rfind("\nVERSION "); if (tail != all.npos && all.size() - tail < 60) { std::string t(all.substr(tail + 9)); const size_t s = t.find(' '); return play(argc, argv, t.substr(0, s), t.substr(s + 1, t.size() - s - 2)); } }
    log_set_level(LogLevel::Error); setenv("BF_UPDATE_TEST", "1", 1); signal(SIGPIPE, SIG_IGN); const bool in = argc > 2 && std::string(argv[1]) == "--inside"; const char* tmp = getenv("TMPDIR"); std::string dir = std::string(tmp && *tmp ? tmp : "/var/tmp") + "/bf_install.XXXXXX"; if (!in) BF_ASSERT(mkdtemp(dir.data())); ROOT = in ? fs::path(argv[2]) : fs::path(dir); HOME = ROOT / "home"; fs::create_directories(HOME); setenv("XDG_DATA_HOME", HOME.c_str(), 1);
    { const fs::path s = ROOT / "self"; char b[4096]; const ssize_t n = readlink("/proc/self/exe", b, sizeof b); BF_ASSERT(n > 0); const std::string me(b, (size_t)n); if (in_child([&] { execlp("strip", "strip", "-o", s.c_str(), me.c_str(), nullptr); return 1; }) || !fs::exists(s)) { fs::remove(s); fs::copy_file(me, s); } SELF = get(s); fs::remove(s); }
    BF_ASSERT(get(SCRIPT).size() > 1000); for (const char* v : {"1.2", "1.3", "1.4"}) ALL[v] = game(v);
    if (in) { part_name = "full"; inside(argv[2]); std::printf("%s", failed ? "" : "  a small disk: all right\n"); return failed ? 1 : 0; }
    const std::string only = argc > 1 ? argv[1] : ""; const struct { const char* name; void (*f)(); } PARTS[] = {{"texts", texts}, {"copies", copies}, {"lists", lists}, {"whole", whole_way}, {"parts", parts}, {"traps", traps}, {"stops", stops}, {"kills", kills}, {"power", power}, {"full", full_disk}, {"starts", starts}, {"way", way_back}};
    for (auto& p : PARTS) if (only.empty() || only == p.name) { part_name = p.name; const int c = checks, b = failed; const f64 t = time_now(); p.f(); std::printf("%-7s %4d checks, %d failed, %.1f s\n", p.name, checks - c, failed - b, time_now() - t); std::fflush(stdout); }
    if (failed) std::printf("what the started programs said (the end of it):\n%s\n", [] { const std::string t = get(ROOT / "said"); return t.substr(t.size() > 3000 ? t.size() - 3000 : 0); }().c_str());
    fs::remove_all(ROOT); std::printf("install %s: %d checks, %d failed\n", failed ? "FAILED" : "ok", checks, failed); return failed ? 1 : 0;
}
