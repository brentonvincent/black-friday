#include "session/update.h"
#include "net/room.h"
#include "net/visit.h"
#include "session/install.h"
#include "session/map_pack.h"
#include <cerrno>
#include <cmath>
#include <csignal>
#include <cstdlib>
#include <fcntl.h>
#include <linux/close_range.h>
#include <sys/stat.h>
#include <unistd.h>
namespace bf {
namespace {
std::atomic<int> g_runs{0};
// One update from the question to the finished folder. Its slow work (check sums, disk) has a thread of its own, and the network keeps a reference while it delivers, so a click on Cancel never waits for either.
struct Run {
    GameCopy mine; UpdatePlan plan; std::shared_ptr<PackHeads> heads; std::unique_ptr<NewFolder> folder; std::thread t; std::atomic<bool> done{false}, stop{false}; std::string says; bool on = false;
    Run() { g_runs++; }
    ~Run() { stop = true; if (t.joinable()) { if (t.get_id() == std::this_thread::get_id()) t.detach(); else t.join(); } folder.reset(); g_runs--; }
    void start(std::function<std::string()> f) { if (t.joinable()) t.join(); done = false; on = true; says.clear(); try { t = std::thread([this, f = std::move(f)] { says = f(); done = true; }); } catch (...) { says = "The system is out of threads. Close some programs and try again."; done = true; } }
    bool ready() { if (!on || !done) return false; if (t.joinable()) t.join(); on = false; return true; }
};
struct Broom { std::thread t; ~Broom() { if (t.joinable()) t.join(); } };
struct Updater { GameCopy mine; bool started = false; UpdateView v; NetConfig cfg; NetOther from; std::shared_ptr<Run> run; f64 at = 0, told_at = 0, began = 0, looked_at = 0, own = 0; f32 pace = 0; bool planned = false, asking = false; Broom broom; };
Updater& U() { static Updater u; return u; }
constexpr const char* REJOIN = "rejoin";

void go(UpdateStep s) { Updater& u = U(); u.v.step = s; u.at = time_now(); u.v.since = 0; }
void drop_run() {                                           // in the background: a disk may still be busy with it
    Updater& u = U(); if (!u.run) return; u.run->stop = true; if (u.broom.t.joinable()) u.broom.t.join();
    try { u.broom.t = std::thread([r = std::move(u.run)]() mutable { r.reset(); }); } catch (...) {}
    u.run.reset(); u.planned = false;
}
void fail(std::string why, bool keep) {                     // keep: what has arrived stays, "Try again" goes on from there
    Updater& u = U(); LOGI("update: %s", why.c_str()); if (!keep) { net_visit_end(false); drop_run(); } u.v.why = std::move(why); u.v.quiet = false; go(UpdateStep::Failed);
}
void want() { Updater& u = U(); net_visit_want(u.run->plan.ask, std::shared_ptr<net::HaulSink>(u.run, u.run->folder.get()), u.run->plan.text); }
// Most of a new pack stands in our own packs already. The question names what really has to travel, so we look at the tables of contents of the new packs first: a moment longer, in memory only, and without them simply everything travels. true: known
bool compared(const NetVisit& n, f64 now) {
    Updater& u = U(); Run& r = *u.run; auto look = [&] { std::vector<net::HaulIn::File> f = r.heads->ask(); if (f.empty()) return false; net_visit_want(std::move(f), r.heads, r.plan.text, true); return true; };
    if (!r.heads) { r.heads = std::make_shared<PackHeads>(r.plan); u.looked_at = now; u.pace = n.pace; return !look(); }
    if (now - u.looked_at > 10) return true;
    return n.total && n.got == n.total && (r.heads->read(r.plan) || !look());
}
std::string one_line(std::string s) { for (char& c : s) if ((u8)c < ' ') c = ' '; return s; }
} // namespace

// ================================================================ words ================================================================
std::string size_text(u64 b) { const f64 m = (f64)b / 1e6; return b >= 995000000 ? strf("%.1f GB", m / 1000) : m >= 9.95 ? strf("%.0f MB", m) : b >= 100000 ? strf("%.1f MB", m) : strf("%llu KB", (unsigned long long)std::max<u64>(1, (b + 999) / 1000)); }
static std::string part_text(u64 got, u64 all) { const f64 a = (f64)got / 1e6, b = (f64)all / 1e6; return all >= 995000000 ? strf("%.1f of %.1f GB", a / 1000, b / 1000) : b >= 9.95 ? strf("%.0f of %.0f MB", a, b) : b >= .1 ? strf("%.1f of %.1f MB", a, b) : size_text(all); }
std::string time_text(f64 s) {
    auto n = [](int k, const char* what) { return strf("%d %s%s", k, what, k == 1 ? "" : "s"); };
    if (s < 55) { const int k = s <= 5 ? 5 : ((int)s + 4) / 5 * 5; return n(k, "second"); }
    if (s < 3300) return n(std::max(1, (int)(s / 60 + .5)), "minute");
    const int q = std::max(2, (int)(s / 1800 + .5)); return q % 2 ? strf("%d and a half hours", q / 2) : n(q / 2, "hour");
}
std::string version_text(const NetOther& o, const std::string& mine, bool gives) {
    if (!o.yes || (!o.newer && !o.older)) return {};
    const std::string both = " version of the game (" + o.version + ", yours is " + mine + "). ", them = net::who(o.host);
    /* A newer one is only spoken of here when the host's copy cannot hand itself on: otherwise there is a question instead (update_can). */
    if (o.newer) return o.room.open_to_all ? "This room has a newer" + both + "Look for it at " + HOME_PAGE + ", then join again." : them + " has a newer" + both + "Ask them for it, or look at " + HOME_PAGE + ".";
    if (o.room.open_to_all) return "This room has an older" + both + "Look for another room, or open one yourself.";
    return them + " has an older" + both + (o.takes && gives ? "Open a room yourself: then " + them + " can get your version there." : "Give them yours, then play together.");
}
UpdateText update_text(const UpdateView& v) {
    UpdateText t; const std::string them = net::who(v.host), newer = them + " has a newer version of the game (" + v.theirs + ", yours is " + v.mine + ").";
    switch (v.step) {
        case UpdateStep::None: break;
        case UpdateStep::Look: t.title = newer; t.line = "Looking at what you need of it..."; t.busy = true; t.no = "Not now"; break;
        case UpdateStep::Offer: t.title = newer; t.text = "Get it from them? " + size_text(v.bytes) + ", about " + time_text(v.seconds) + ". Then the game starts again and goes back to the room."; t.yes = "Get it"; t.no = "Not now"; break;
        case UpdateStep::Get: t.title = "Getting version " + v.theirs + " from " + them; t.bar = v.part; t.no = "Cancel"; t.busy = v.quiet; t.line = v.quiet ? "The connection is gone. Looking for " + them + "..." : v.got && v.seconds > 0 ? part_text(v.got, v.bytes) + (v.seconds < 3 ? ", almost done" : ", about " + time_text(v.seconds) + " left") : part_text(v.got, v.bytes); break;
        case UpdateStep::Check: t.title = "Version " + v.theirs + " is here"; t.bar = v.part; t.line = "Checking it and putting it together..."; t.no = "Cancel"; break;
        case UpdateStep::Ready: t.title = "Version " + v.theirs + " is ready"; t.bar = 1; t.line = "The game starts again now..."; break;
        case UpdateStep::Failed: t.title = v.why; t.warn = true; t.yes = "Try again"; t.no = "Close"; break;
    }
    return t;
}

// ================================================================ one step after the other ================================================================
void update_start(const std::string& version) {
    Updater& u = U(); if (u.started) return; u.started = true; u.mine = game_copy(version); update_tidy(u.mine);
    LOGI("update: this copy %s take a newer version and %s hand itself on%s%s", u.mine.takes ? "can" : "cannot", u.mine.gives ? "can" : "cannot", u.mine.why.empty() ? "" : ": ", u.mine.why.c_str());
}
bool update_gives() { return U().mine.gives; }
bool update_takes() { return U().mine.takes; }
bool update_can(const NetOther& o) { return o.yes && o.newer && o.gives && update_takes(); }          // from a public room, too: what arrives is only taken with the maker's signature, so it does not matter whose computer it comes from
void update_look(const NetConfig& c, const NetOther& o) {
    Updater& u = U(); update_no(); u.cfg = c; u.from = o; u.v = {}; u.v.host = o.host; u.v.mine = u.mine.version; u.v.theirs = o.version; u.run = std::make_shared<Run>(); u.run->mine = u.mine; u.own = 0; go(UpdateStep::Look); net_visit(c, o);
}
void update_yes() {
    Updater& u = U(); if (u.v.step != UpdateStep::Offer && u.v.step != UpdateStep::Failed) return;
    if (!u.planned || !u.run) { const NetOther o = u.from; const NetConfig c = u.cfg; return update_look(c, o); }                      // "Try again" from the beginning: the question comes once more
    if (net_visiting().state != NetState::Connected) net_visit(u.cfg, u.from);                                                        // they had to wait for the click for a long time and let us go, or the line broke
    u.v.why.clear(); u.v.quiet = false; u.v.seconds = 0; u.asking = false; u.began = time_now(); go(UpdateStep::Get); if (u.run->folder) return;
    u.run->start([r = u.run.get()]() -> std::string { for (int k = 0; g_runs > 1 && k < 3000; k++) { if (r->stop) return "-"; sleep_seconds(.01); } r->folder = std::make_unique<NewFolder>(); return r->folder->open(r->mine, r->plan); });       // an update that was cancelled a moment ago may still be cleaning up
}
void update_no() { Updater& u = U(); net_visit_end(false); drop_run(); u.v = {}; }
const UpdateView& update_frame() {
    Updater& u = U(); UpdateView& v = u.v; const f64 now = time_now(); v.since = now - u.at; if (v.step == UpdateStep::None || v.step == UpdateStep::Ready || v.step == UpdateStep::Failed) return v;
    const NetVisit n = net_visiting(); const std::string them = net::who(u.from.host); Run& r = *u.run;
    if (v.step == UpdateStep::Look) {
        if (n.state == NetState::Failed) { fail(n.why, false); return v; }
        if (!u.planned && !r.on && !n.list.empty()) { u.planned = true; r.start([&r, text = n.list] { std::string t = update_plan(r.mine, text, maker_key(), r.stop, r.plan); return t.empty() ? update_room(r.mine, r.plan) : t; }); }
        if (r.on && r.ready() && !r.says.empty()) { fail(r.says, false); return v; }
        if (r.on) u.own = v.since;                          // reading two gigabytes of our own takes a slow disk a minute: that is not a host who does not answer
        if (u.planned && !r.on && (n.measured || v.since > 12) && compared(n, now)) {
            v.theirs = r.plan.list.version; v.bytes = r.plan.travel; v.here = r.plan.bytes - r.plan.travel; v.seconds = (f64)v.bytes / std::max(20000.f, u.pace) + (f64)r.plan.bytes / 200e6 + 1; go(UpdateStep::Offer);
            LOGI("update: version %s, %s in %zu files, about %s%s", v.theirs.c_str(), size_text(v.bytes).c_str(), r.plan.fetch.size(), time_text(v.seconds).c_str(), v.here ? ("; " + size_text(v.here) + " more are here already").c_str() : "");
        } else if (v.since - u.own > 60) fail(them + " does not answer any more. Try again.", false);
    } else if (v.step == UpdateStep::Get) {
        if (r.on) { if (!r.ready()) return v; if (!r.says.empty()) { fail(r.says, false); return v; } }
        if (!u.asking) { u.asking = true; want(); return v; }
        if (std::string t = r.folder->trouble(); !t.empty()) { fail(std::move(t), false); return v; }
        if (n.state == NetState::Failed) { fail(n.why, !n.changed); return v; }
        v.quiet = n.quiet; if (n.total) { v.got = n.got; v.part = (f32)((f64)n.got / (f64)n.total); }
        if (n.speed > 1000 && now - u.told_at > .5) { u.told_at = now; const f64 left = (f64)(n.total - n.got) / n.speed; v.seconds = v.seconds <= 0 ? left : v.seconds + (left - v.seconds) * .3; v.speed = n.speed; }
        if (n.total && n.got == n.total) { v.part = 0; LOGI("update: %s here after %.1f s", size_text(n.got).c_str(), now - u.began); go(UpdateStep::Check); r.start([&r, them] { return r.folder->finish(r.stop, them); }); }
    } else if (v.step == UpdateStep::Check) {
        v.part = r.folder->checked(); if (!r.ready()) return v;
        if (!r.says.empty() && r.folder->again(r.plan)) {   // our own packs did not have what the table of contents says
            LOGW("update: what this computer had of it does not fit, getting that, too: %s", size_text(r.plan.travel).c_str()); u.asking = false; v.bytes = r.plan.travel; v.got = v.here = 0; v.part = 0; v.seconds = 0; go(UpdateStep::Get); return v;
        }
        if (!r.says.empty()) { fail(r.says, false); return v; }
        net_visit_end(true); LOGI("update: version %s lies ready beside the game, %.1f s after the click", v.theirs.c_str(), now - u.began); go(UpdateStep::Ready);
    }
    return v;
}
void update_shown() { static bool once = false; if (!once) { once = true; update_proven(U().mine); } }
std::string update_giving() { return net_giving(); }
bool update_counts(std::string_view before, std::string_view now) {
    auto who_and_quarter = [](std::string_view s) { const size_t c = s.rfind(", "); int n = 0; if (c == s.npos || !s.ends_with(" %.")) return std::pair{std::string_view{}, 0}; for (const char d : s.substr(c + 2)) if (d >= '0' && d <= '9') n = n * 10 + (d - '0'); else break; return std::pair{s.substr(0, c), n / 25}; };
    const auto a = who_and_quarter(before), b = who_and_quarter(now); return !a.first.empty() && a == b;
}
void update_offer(bool on) { static bool is = false; if (on == is) return; is = on; net_give(on ? game_shelf(U().mine, maps_packed()) : nullptr); }

// ================================================================ the restart ================================================================
static bool note_way(const Rejoin& r) {                     // the password never stands on a command line, where every program on this computer could read it
    const std::string path = user_dir() + REJOIN; unlink(path.c_str()); const int k = open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600); if (k < 0) return false;
    const std::string t = "room=" + one_line(r.room.name) + "\npassword=" + one_line(r.room.password) + "\nat=" + one_line(r.at) + "\nhost=" + one_line(r.host) + "\ntrouble=" + one_line(r.trouble) + "\n"; const bool ok = write(k, t.data(), t.size()) == (ssize_t)t.size(); close(k); return ok;
}
Rejoin update_rejoin() {
    Rejoin r; const std::string path = user_dir() + REJOIN; const int k = open(path.c_str(), O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC); if (k < 0) return r;
    struct stat st{}; char b[4096]; const ssize_t n = fstat(k, &st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() || st.st_mode & 077 ? 0 : read(k, b, sizeof b); close(k); unlink(path.c_str()); if (n <= 0 || std::fabs(difftime(time(nullptr), st.st_mtime)) > 600) return r;                  // an old one: the player has done something else since
    std::string_view t(b, (size_t)n); while (!t.empty()) { const size_t e = std::min(t.find('\n'), t.size()), q = t.find('='); const std::string_view key = t.substr(0, std::min(q, e)); std::string val(q < e ? t.substr(q + 1, e - q - 1) : ""); if (key == "room") r.room.name = val; else if (key == "password") r.room.password = val; else if (key == "at") r.at = val; else if (key == "host") r.host = val; else if (key == "trouble") r.trouble = val; t.remove_prefix(std::min(e + 1, t.size())); }
    r.room.open_to_all = !r.room.name.empty() && r.room.password.empty() && r.at.empty();      /* a room without a password is a public one */
    r.yes = !r.room.name.empty() || !r.at.empty() || !r.trouble.empty(); return r;
}
void update_restart(const std::vector<std::string>& args) {
    Updater& u = U(); Rejoin r; r.yes = true; r.room = u.from.room; r.at = u.from.at; r.host = u.from.host; r.trouble = update_swap(u.mine); const std::string start = u.mine.folder + "/play.sh";                 // nothing has happened yet when that fails: the same version starts again, and says so
    if (!note_way(r)) LOGW("update: the way back to the room could not be written down");
    LOGI("update: %s", r.trouble.empty() ? ("version " + u.v.theirs + " is in its place, starting it").c_str() : r.trouble.c_str()); log_set_file(nullptr);
    std::vector<std::string> a{start}; a.insert(a.end(), args.begin(), args.end()); a.push_back("--rejoin"); std::vector<char*> p; for (std::string& s : a) p.push_back(s.data()); p.push_back(nullptr);
    if (chdir(u.mine.folder.c_str())) {} for (int s = 1; s < 32; s++) signal(s, SIG_DFL);
    sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, nullptr); close_range(3, ~0u, CLOSE_RANGE_CLOEXEC); execv(start.c_str(), p.data());
    std::fprintf(stderr, "Black Friday could not start again by itself (%s). Start it once more.\n", std::strerror(errno)); _exit(1);
}
} // namespace bf
