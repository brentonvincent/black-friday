#include "session/map_pack.h"
#include "asset/json.h"
#include "net/room.h"
#include "net/visit.h"
#include <cerrno>
#include <fcntl.h>
#include <filesystem>
#include <linux/fs.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>
namespace bf {
void (*map_step)(const char* where) = nullptr;
namespace {
void step(const char* where) { if (map_step) map_step(where); }
struct Fd { int n = -1; explicit Fd(int k = -1) : n(k) {} ~Fd() { if (n >= 0) ::close(n); } Fd(const Fd&) = delete; Fd& operator=(const Fd&) = delete; explicit operator bool() const { return n >= 0; } };
std::string home() { return user_dir() + "maps"; }          // without a slash at its end
constexpr u64 SPARE = 32ull << 20;                          // stays free on the disk
u64 free_at(const std::string& dir) { struct statvfs v{}; return statvfs(dir.c_str(), &v) ? ~0ull : (u64)v.f_bavail * v.f_frsize; }
bool sync_dir(const std::string& dir) { Fd d(::open(dir.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC)); return d && !fsync(d.n); }

// ---- which packs have been compared: "size time inode sum" in a line each. Whoever changes a pack changes its time, and it is read once more. This is no protection against somebody who can write in the player's own folders, only against damage
std::string stamp(const struct stat& st, const net::Key& sum) { return strf("%llu %lld.%09ld %llu ", (unsigned long long)st.st_size, (long long)st.st_mtim.tv_sec, st.st_mtim.tv_nsec, (unsigned long long)st.st_ino) + net::hex_of(sum); }
std::vector<std::string> notes() {
    std::vector<std::string> r; std::vector<u8> d; if (!file_read(home() + "/checked", d) || d.size() > 65536) return r;
    std::string_view t((const char*)d.data(), d.size()); while (!t.empty()) { const size_t e = std::min(t.find('\n'), t.size()); r.emplace_back(t.substr(0, e)); t.remove_prefix(std::min(e + 1, t.size())); } return r;
}
void note(const std::string& line) { std::vector<std::string> all = notes(); if (std::find(all.begin(), all.end(), line) != all.end()) return; all.push_back(line); if (all.size() > 32) all.erase(all.begin()); std::string t; for (const std::string& s : all) t += s + "\n"; file_write(home() + "/checked", t.data(), t.size()); }
bool fits(const std::string& path, const MapCard& c) {      // is this file the pack that the card means?
    Fd k(::open(path.c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)); struct stat st{}; if (!k || fstat(k.n, &st) || !S_ISREG(st.st_mode)) return false;
    if ((u64)st.st_size != c.pack_bytes) { LOGI("maps: %s is of another version of %s", path.c_str(), c.name.c_str()); return false; }
    const std::string line = stamp(st, c.pack_sum); { const auto all = notes(); if (std::find(all.begin(), all.end(), line) != all.end()) return true; }
    const f64 t = time_now(); net::Key sum{}; u64 size = 0; if (!file_sum(k.n, sum, size) || size != c.pack_bytes || sum != c.pack_sum) { LOGW("maps: %s is not the pack that belongs to %s", path.c_str(), c.name.c_str()); return false; }
    LOGI("maps: %s compared in %.1f s", path.c_str(), time_now() - t); note(line); return true;
}
bool second_name(const std::string& from, const std::string& to, const MapCard& c) {                        // out of the folder of the game, which an update throws away
    const std::string part = home() + "/." + c.id + ".new"; ::unlink(part.c_str()); std::error_code ec; std::filesystem::create_directories(home(), ec);
    if (::link(from.c_str(), part.c_str())) {               // another disk: a copy
        if (free_at(home()) < c.pack_bytes + SPARE) return false;
        Fd a(::open(from.c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)), b(::open(part.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0644)); if (!a || !b) return false;
        if (ioctl(b.n, FICLONE, a.n)) { std::vector<u8> d(1 << 20); for (;;) { const ssize_t n = ::read(a.n, d.data(), d.size()); if (n < 0 && errno == EINTR) continue; if (n < 0) return ::unlink(part.c_str()), false; if (!n) break; for (ssize_t at = 0; at < n;) { const ssize_t k = ::write(b.n, d.data() + at, (size_t)(n - at)); if (k < 0 && errno == EINTR) continue; if (k <= 0) return ::unlink(part.c_str()), false; at += k; } } }
        if (fsync(b.n)) return ::unlink(part.c_str()), false;
    }
    if (::rename(part.c_str(), to.c_str())) return ::unlink(part.c_str()), false;
    ::unlink(part.c_str()); return sync_dir(home());        // two names of one file: rename() does nothing then, and the first name would stay
}
std::vector<MapPack> g_packs;
bool use(const std::string& path, const MapCard& c) { if (!vfs_mount(path)) return false; std::erase_if(g_packs, [&](const MapPack& p) { return p.number == c.number; }); g_packs.push_back({c.number, c.id, path, c.pack_bytes, c.pack_sum}); LOGI("maps: %s, %s", c.name.c_str(), path.c_str()); return true; }

// ---- a pack on its way in. The network's thread brings pieces and never waits, another one writes them
class PackFile final : public net::HaulSink {
public:
    int number; std::string id, name; u64 bytes; net::Key sum;
    explicit PackFile(const MapCard& c) : number(c.number), id(c.id), name(c.name), bytes(c.pack_bytes), sum(c.pack_sum) {}
    ~PackFile() override { stop_writer(); if (fd >= 0) { ::close(fd); ::unlink(part().c_str()); } }
    bool is(const MapCard& c) const { return number == c.number && bytes == c.pack_bytes && sum == c.pack_sum; }
    std::string part() const { return home() + "/." + id + ".part"; }
    std::string open() {                                    // takes the room on the disk now, or finds what is here already
        std::error_code ec; std::filesystem::create_directories(home(), ec); { std::lock_guard lk(mu); bad.clear(); }
        if (fd < 0) {
            if (const u64 free = free_at(home()); free < bytes + SPARE) return disk_full(bytes + SPARE, free);
            ::unlink(part().c_str()); const int k = ::open(part().c_str(), O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600); if (k < 0) return from_disk(errno);
            fd = k; { std::lock_guard lk(mu); here.assign(pieces(), 0); } if (fallocate(k, 0, 0, (off_t)bytes) && (errno == ENOSPC || errno == EDQUOT || errno == EFBIG)) { const std::string t = from_disk(errno); drop(); return t; } if (ftruncate(k, (off_t)bytes)) { const std::string t = from_disk(errno); drop(); return t; }
        }
        if (!writer.joinable()) { { std::lock_guard lk(mu); closing = false; head = count = 0; ring.resize(SLOTS); } try { writer = std::thread([this] { write(); }); } catch (...) { return "The system is out of threads. Close some programs and try again."; } }
        step("part open"); return {};
    }
    std::vector<net::HaulIn::File> ask() {                  // what is still missing
        net::HaulIn::File f{net::MAP_FILE + number, bytes, {}}; std::lock_guard lk(mu); for (u32 i = 0; i < here.size();) { if (!here[i]) { i++; continue; } u32 n = 1; while (i + n < here.size() && here[i + n]) n++; f.here.push_back({i, n}); i += n; } return {f};
    }
    u64 have() { std::lock_guard lk(mu); u64 n = 0; for (u32 i = 0; i < here.size(); i++) if (here[i]) n += size_of(i); return n; }
    size_t room() override { std::lock_guard lk(mu); return bad.empty() && !closing ? SLOTS - count : 0; }
    bool put(int file, u32 piece, const u8* d, size_t n) override {
        if (file != net::MAP_FILE + number || piece >= pieces() || n != size_of(piece)) return false;
        { std::lock_guard lk(mu); if (count >= SLOTS || closing || !bad.empty() || ring.empty()) return false; Slot& s = ring[(head + count) % SLOTS]; s.piece = piece; s.n = (u16)n; std::memcpy(s.d, d, n); count++; }
        cv.notify_one(); return true;
    }
    std::string trouble() { std::lock_guard lk(mu); return bad; }
    std::string finish(const std::atomic<bool>& stop, const std::string& from) {           // "" = it lies in its place
        stop_writer(); if (!bad.empty()) return bad;
        step("all here"); if (fsync(fd)) return from_disk(errno);
        posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED); net::Key k{}; u64 size = 0, done = 0; if (!file_sum(fd, k, size, &stop, [&](size_t n) { done += n; checked = (f32)((f64)done / (f64)std::max<u64>(1, bytes)); })) return stop ? "-" : from_disk(EIO);           // read from the disk itself
        if (size != bytes || k != sum) { drop(); return "What came from " + from + " is not the map as the makers of the game have signed it, so it was thrown away. Try again."; }
        if (fchmod(fd, 0644) || fsync(fd)) return from_disk(errno);
        step("right"); struct stat st{}; if (::rename(part().c_str(), place().c_str()) || !sync_dir(home()) || fstat(fd, &st)) return from_disk(errno);
        note(stamp(st, sum)); ::close(fd); { std::lock_guard lk(mu); fd = -1; here.clear(); } step("in its place"); return {};
    }
    std::string place() const { return home() + "/" + id + ".pak"; }
    std::atomic<f32> checked{0};
private:
    static constexpr size_t SLOTS = 7168; struct Slot { u32 piece; u16 n; u8 d[net::PIECE]; };
    u32 pieces() const { return (u32)((bytes + net::PIECE - 1) / net::PIECE); } size_t size_of(u32 i) const { return (size_t)std::min<u64>(net::PIECE, bytes - (u64)i * net::PIECE); }
    void drop() { stop_writer(); if (fd >= 0) { ::close(fd); ::unlink(part().c_str()); } std::lock_guard lk(mu); fd = -1; here.clear(); }
    void stop_writer() { { std::lock_guard lk(mu); closing = true; } cv.notify_all(); if (writer.joinable()) writer.join(); }
    std::string from_disk(int e) const {
        LOGW("maps: %s: %s", part().c_str(), std::strerror(e)); if (e == ENOSPC || e == EDQUOT || e == EFBIG) return disk_full(bytes + SPARE, free_at(home()));
        return e == EACCES || e == EPERM || e == EROFS ? "The game is not allowed to write into " + home() + ". Make this folder yours, then try again." : std::string("The disk did not take the map (") + std::strerror(e) + "). Try again.";
    }
    void write() {
        std::unique_lock lk(mu); for (;;) {
            cv.wait(lk, [&] { return count || closing; }); if (!count) return;
            const size_t from = head, n = std::min({count, SLOTS - head, (size_t)256}); const bool skip = !bad.empty(); lk.unlock(); int e = 0; size_t good = 0;
            for (; good < n && !skip; good++) { const Slot& s = ring[from + good]; size_t at = 0; while (at < s.n && !e) { const ssize_t k = pwrite(fd, s.d + at, s.n - at, (off_t)s.piece * (off_t)net::PIECE + (off_t)at); if (k < 0 && errno == EINTR) continue; if (k <= 0) e = k ? errno : EIO; else at += (size_t)k; } if (e) break; }
            std::string t = e ? from_disk(e) : std::string(); lk.lock(); for (size_t i = 0; i < good; i++) here[ring[from + i].piece] = 1; head = (head + n) % SLOTS; count -= n; if (e && bad.empty()) bad = std::move(t);
        }
    }
    int fd = -1; std::vector<u8> here; std::vector<Slot> ring; size_t head = 0, count = 0; bool closing = false; std::string bad; std::mutex mu; std::condition_variable cv; std::thread writer;
};
struct Work {                                               // what may take a while: disk and check sums. One after the other: whoever is not needed any more is told to stop, and the next one waits for him in its own thread
    std::thread t; std::atomic<bool> done{false}, stop{false}; std::string says; std::shared_ptr<Work> before;
    ~Work() { stop = true; if (t.joinable()) t.join(); }
    Work(std::shared_ptr<Work> last, std::function<std::string(const std::atomic<bool>&)> f) : before(std::move(last)) { if (before) before->stop = true; try { t = std::thread([this, f = std::move(f)] { before.reset(); says = stop ? std::string("-") : f(stop); done = true; }); } catch (...) { says = "The system is out of threads. Close some programs and try again."; done = true; } }
};
struct Getter { MapView v; MapCard card; NetConfig cfg; NetOther from; std::shared_ptr<PackFile> file; f64 at = 0, told_at = 0, began = 0, again_at = 0; u64 before = 0; std::string list; bool asking = false, offered = false, working = false; std::shared_ptr<Work> work; };         // file: stays when the player changes his mind. before: so much was here when we asked. offered: he has said yes once
Getter& G() { static Getter g; return g; }
void work(std::function<std::string(const std::atomic<bool>&)> f) { Getter& g = G(); g.working = true; g.work = std::make_shared<Work>(std::move(g.work), std::move(f)); }
bool worked() { Getter& g = G(); if (!g.working || !g.work->done) return false; g.working = false; return true; }
void go(MapStep s) { Getter& g = G(); g.v.step = s; g.at = time_now(); g.v.since = 0; g.v.wait = false; }
void fail(std::string why, NoVisit reason = NoVisit::Other) {
    Getter& g = G(); const std::string them = net::who(g.from.host); LOGI("maps: %s", why.c_str()); net_visit_end(false);
    if (reason == NoVisit::NoWay) why = "The two routers let no direct line through, and a relay is too slow for a whole map. Ask " + them + " to send it to you another way."; else if (reason == NoVisit::Nothing) why = them + " cannot hand on this map. Ask them for the whole game with all of its maps.";
    g.v.why = std::move(why); g.v.quiet = false; go(MapStep::Failed);
}
// "1 286000000 <sum>": does the host have the pack that our card means?
bool has(const std::string& list, const MapCard& c) { return ("\n" + list).find(strf("\n%d %llu ", c.number, (unsigned long long)c.pack_bytes) + net::hex_of(c.pack_sum) + "\n") != std::string::npos; }
} // namespace

// ================================================================ words ================================================================
UpdateText map_text(const MapView& v) {
    UpdateText t; const std::string them = net::who(v.host), lacks = "This room plays " + v.map + ". You do not have this map yet."; auto part = [&] { const f64 a = (f64)v.got / 1e6, b = (f64)v.bytes / 1e6; return v.bytes >= 995000000 ? strf("%.1f of %.1f GB", a / 1000, b / 1000) : b >= 9.95 ? strf("%.0f of %.0f MB", a, b) : strf("%.1f of %.1f MB", a, b); };
    switch (v.step) {
        case MapStep::None: break;
        case MapStep::Look: t.title = lacks; t.line = v.wait ? "Two others are getting it right now. You are next..." : "Asking " + them + " for it..."; t.busy = true; t.no = "Not now"; break;
        case MapStep::Offer: t.title = lacks; t.text = "Get it from " + them + "? " + size_text(v.bytes - v.got) + ", about " + time_text(v.seconds) + ". Then you join right away."; t.yes = "Get it"; t.no = "Not now"; break;
        case MapStep::Get: t.title = "Getting " + v.map + " from " + them; t.bar = v.part; t.no = "Cancel"; t.busy = v.quiet || v.wait; t.line = v.wait ? std::string("Two others are getting it right now. You are next...") : v.quiet ? "The connection is gone. Looking for " + them + "..." : part() + (v.got && v.seconds > 0 ? v.seconds < 3 ? std::string(", almost done") : ", about " + time_text(v.seconds) + " left" : std::string()); break;
        case MapStep::Check: t.title = v.map + " is here"; t.bar = v.part; t.line = "Checking it..."; t.no = "Cancel"; break;
        case MapStep::Ready: t.title = v.map + " is here"; t.bar = 1; t.line = "Loading it..."; break;
        case MapStep::Failed: t.title = v.why; t.warn = true; t.yes = "Try again"; t.no = "Close"; break;
    }
    return t;
}

// ================================================================ what is here ================================================================
void maps_start(const std::string& folder) {
    g_packs.clear(); std::error_code ec;
    for (const char* gone : {"carrier"}) if (std::none_of(cards().begin(), cards().end(), [&](const MapCard& c) { return c.id == gone; })) std::filesystem::remove(home() + "/" + gone + ".pak", ec);      // the base in the sky was taken out with 2.1: its file would only lie around
    if (std::none_of(cards().begin(), cards().end(), [](const MapCard& c) { return c.pack_bytes; })) return;
    std::filesystem::create_directories(home(), ec); if (std::filesystem::is_directory(home(), ec)) for (const auto& f : std::filesystem::directory_iterator(home(), ec)) if (const std::string n = f.path().filename().string(); n.size() > 1 && n[0] == '.' && (n.ends_with(".part") || n.ends_with(".new"))) { Fd k(::open(f.path().c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC)); struct stat st{}; if (k && !fstat(k.n, &st) && std::difftime(std::time(nullptr), st.st_mtime) > 600) ::unlink(f.path().c_str()); }       // left behind by a game that was switched off. Ten minutes: a second game may be at it right now
    for (const MapCard& c : cards()) if (c.pack_bytes && c.number > 0) {
        const std::string mine = home() + "/" + c.id + ".pak", theirs = folder.empty() ? "" : folder + "/maps/" + c.id + ".pak";
        if (fits(mine, c) && use(mine, c)) continue;
        if (theirs.empty() || !fits(theirs, c)) continue;
        if (second_name(theirs, mine, c) && fits(mine, c) && use(mine, c)) continue;
        LOGW("maps: %s has no second name in %s, so an update would take it away", theirs.c_str(), home().c_str()); use(theirs, c);
    }
}
bool map_ready(const MapCard& c) { if (!c.number) return true; Json j; const std::string file = "map/" + c.id + "_card.json"; return vfs_exists(file) && json_load(file, j) && j["ready"].boolean(false); }
const std::vector<MapPack>& maps_packed() { return g_packs; }

// ================================================================ one step after the other ================================================================
void map_look(const NetConfig& c, const NetOther& host, const MapCard& card) {
    Getter& g = G(); map_no(); g.cfg = c; g.from = host; g.card = card; g.v = {}; g.v.number = card.number; g.v.map = card.name; g.v.host = host.host; g.v.bytes = card.pack_bytes; g.list.clear(); g.offered = false; if (g.file && !g.file->is(card)) g.file.reset(); if (g.file) g.v.got = g.file->have(); go(MapStep::Look);
    if (!card.pack_bytes) return fail("This room plays " + card.name + ". Your copy of the game does not have this map. Get the whole game once more.");
    net_visit(c, host);
}
void map_yes() {
    Getter& g = G(); if (g.v.step != MapStep::Offer && g.v.step != MapStep::Failed) return;
    if (g.v.step == MapStep::Failed && !g.offered) { const NetOther o = g.from; const NetConfig c = g.cfg; const MapCard card = g.card; return map_look(c, o, card); }                       // the question first
    g.offered = true; if (net_visiting().state != NetState::Connected) net_visit(g.cfg, g.from);
    if (!g.file) g.file = std::make_shared<PackFile>(g.card);
    g.v.why.clear(); g.v.quiet = false; g.v.seconds = 0; g.asking = false; g.again_at = 0; g.began = time_now(); g.v.part = (f32)((f64)g.v.got / (f64)std::max<u64>(1, g.v.bytes)); go(MapStep::Get); work([f = g.file](const std::atomic<bool>&) { return f->open(); });
}
void map_no() { Getter& g = G(); if (g.v.step != MapStep::None) net_visit_end(false); g.working = false; if (g.work) g.work->stop = true; g.v = {}; }
const NetOther& map_from() { return G().from; }
const MapView& map_frame() {
    Getter& g = G(); MapView& v = g.v; const f64 now = time_now(); v.since = now - g.at; if (v.step == MapStep::None || v.step == MapStep::Offer || v.step == MapStep::Ready || v.step == MapStep::Failed) return v;
    if (v.step == MapStep::Check) {
        v.part = g.file->checked; if (!worked()) return v;
        if (!g.work->says.empty()) { fail(g.work->says); v.got = 0; return v; }
        const std::string at = g.file->place(); g.file.reset(); if (!use(at, g.card)) { fail("The disk did not keep the map. Try again."); return v; }
        net_visit_end(true); LOGI("maps: %s is here, %.1f s after the click", v.map.c_str(), now - g.began); go(MapStep::Ready); return v;
    }
    if (g.again_at) { if (now < g.again_at) return v; g.again_at = 0; g.at = now; net_visit(g.cfg, g.from); }
    const NetVisit n = net_visiting(); if (n.state == NetState::Failed && n.reason == NoVisit::Busy) { net_visit_end(false); g.again_at = now + 2; v.wait = true; g.asking = false; return v; }
    if (v.step == MapStep::Look) {
        if (n.state == NetState::Failed) { fail(n.why, n.reason); return v; }
        if (n.state == NetState::Connected) v.wait = false;
        if (!n.list.empty() && !has(n.list, g.card)) { fail(net::who(g.from.host) + " has another version of this map. Give both players the same copy of the game."); return v; }
        if (!n.list.empty() && (n.measured || v.since > 12)) {
            g.list = n.list; const u64 rest = v.bytes - v.got; if (const u64 free = free_at(user_dir()); !v.got && free < v.bytes + SPARE) { fail(disk_full(v.bytes + SPARE, free)); return v; }
            v.seconds = (f64)rest / std::max(20000.f, n.pace) + (f64)v.bytes / 300e6 + 1; go(MapStep::Offer); LOGI("maps: %s, %s, about %s", v.map.c_str(), size_text(rest).c_str(), time_text(v.seconds).c_str());
        } else if (v.since > 60) fail(net::who(g.from.host) + " does not answer any more. Try again.");
        return v;
    }
    if (g.working) { if (!worked()) return v; if (!g.work->says.empty()) { fail(g.work->says); return v; } }
    if (!g.asking) { g.asking = true; g.before = g.file->have(); net_visit_want(g.file->ask(), g.file, g.list); return v; }
    if (std::string t = g.file->trouble(); !t.empty()) { v.got = g.file->have(); fail(std::move(t)); return v; }
    if (n.state == NetState::Failed) { v.got = g.file->have(); fail(n.why, n.reason); return v; }
    if (n.state == NetState::Connected) v.wait = false;
    v.quiet = n.quiet; if (n.total || g.before == v.bytes) { v.got = std::min(v.bytes, v.bytes - n.total + n.got); v.part = (f32)((f64)v.got / (f64)std::max<u64>(1, v.bytes)); }
    if (n.speed > 1000 && now - g.told_at > .5) { g.told_at = now; const f64 left = (f64)(v.bytes - v.got) / n.speed; v.seconds = v.seconds <= 0 ? left : v.seconds + (left - v.seconds) * .3; v.speed = n.speed; }
    if (g.before == v.bytes || (n.total && n.got == n.total)) { v.part = 0; LOGI("maps: %s here after %.1f s", size_text(v.bytes).c_str(), now - g.began); g.file->checked = 0; go(MapStep::Check); work([f = g.file, them = net::who(g.from.host)](const std::atomic<bool>& stop) { return f->finish(stop, them); }); }
    return v;
}
void maps_stop() { map_no(); G().work.reset(); G().file.reset(); }
} // namespace bf
