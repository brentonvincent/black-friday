// A visit to a host with a newer version: one Node in visiting mode on a thread of its own, and another one when the line breaks, for as long as there is hope. What has arrived so far
// outlives them all.
#include "net/visit.h"
#include "net/node.h"
#include <atomic>
#include <mutex>
#include <thread>
namespace bf {
namespace {
struct Visitor {
    net::RealIo io; NetConfig cfg; NetOther to; u64 install = 0; std::thread thread; std::atomic<bool> stop{false}, have{false}, over{false};
    net::HaulIn in; std::mutex mu; NetVisit seen; std::vector<net::HaulIn::File> files; std::shared_ptr<net::HaulSink> into; std::string list; bool asked = false, looking = false; u32 order = 0, in_order = 0;       // files, into: what was asked for last; asked: the thread has not passed it on yet. order: how often something was asked for; in_order: which of them `in` is about
    void run();
};
std::shared_ptr<Visitor> g_visit; std::vector<std::shared_ptr<Visitor>> g_left;                    // the second: on their way out
constexpr f64 HOPE = 180;                                   // seconds without a single piece until we stop looking for the host

void Visitor::run() {
    std::shared_ptr<net::HaulSink> sink, next; std::vector<net::HaulIn::File> want; std::string expect; f64 good = time_now(); bool ever = false, look = false; u32 number = 0; u64 before = 0;             // good: when something came last. sink: where the pieces go, until something else is asked for
    while (!stop) {
        net::Node node(io, cfg, install); node.visit(to.room, to.at, &in); bool closing = false, passed = want.empty(), changed = false;
        for (;;) {
            if (stop && !closing) { closing = true; if (have) { node.have_it(); node.step(); } node.shut(); }
            { std::lock_guard lk(mu); if (asked) { asked = false; want = files; next = into; expect = list; look = looking; number = order; passed = false; } }
            if (!passed && !closing && !want.empty() && !node.gift_list.empty()) { if (node.gift_list == expect) { passed = true; node.want(want, next.get(), look); sink = next; in_order = number; } else changed = true; }
            node.step(); node.events.clear(); const u64 got = in.got();
            {
                std::lock_guard lk(mu); if (got != before || (node.state == NetState::Connected && (!in.wanting() || in.complete()))) good = time_now();
                before = got; if (in_order == order) { seen.got = got; seen.total = in.total(); } seen.measured = in.measured(); seen.line = in.line(); seen.pace = in.pace(); seen.speed = in.speed(); if (!node.gift_list.empty()) seen.list = node.gift_list;
                if (node.state == NetState::Connected) { ever = true; seen.state = NetState::Connected; seen.quiet = time_now() - in.heard > 4 && in.wanting() && !in.complete(); } else if (node.state != NetState::Failed && !closing) { seen.state = ever ? NetState::Connected : NetState::Finding; seen.quiet = ever; }
            }
            if (changed && !closing) { node.shut(); std::lock_guard lk(mu); seen.state = NetState::Failed; seen.changed = true; seen.quiet = false; seen.why = net::who(to.host) + " has another version by now. Try again."; closing = true; stop = true; }
            if ((closing && node.finished()) || (!closing && node.state == NetState::Failed)) break;
            io.wait(std::min(.1, node.wake_at() - time_now()));
        }
        if (stop) break;
        if (!ever || node.final || time_now() - good > HOPE) { std::lock_guard lk(mu); seen.state = NetState::Failed; seen.quiet = false; seen.why = node.status; seen.reason = node.status == net::BUSY ? NoVisit::Busy : node.status == net::NO_WAY ? NoVisit::NoWay : node.status == net::NOT_GIVING ? NoVisit::Nothing : NoVisit::Other; break; }                     // they have said why, or were never there
        LOGI("net: the line to the host broke (%s), looking for them again", node.status.c_str()); { std::lock_guard lk(mu); seen.quiet = true; }
        for (int k = 0; k < 10 && !stop; k++) io.wait(.1);
    }
    over = true;
}
} // namespace
bool net_visit(const NetConfig& c, const NetOther& host) {
    std::shared_ptr<Visitor> old = std::move(g_visit); g_visit.reset(); auto v = std::make_shared<Visitor>(); v->cfg = c; v->to = host; v->install = c.install ? c.install : net::stored_install();
    if (old) { old->stop = true; old->io.wake(); if (old->thread.joinable()) old->thread.join(); if (old->to.room.name == host.room.name && old->to.version == host.version) { v->in = std::move(old->in); v->files = old->files; v->into = old->into; v->list = old->list; v->looking = old->looking; v->order = old->order; v->in_order = old->in_order; v->asked = !v->files.empty(); } }       // the same host once more: what is here is here
    static bool registered = false; if (!registered) { registered = true; std::atexit([] { net_visit_end(false, true); }); }
    v->seen.state = NetState::Finding; try { v->thread = std::thread([p = v.get()] { p->run(); }); } catch (...) { v->seen.state = NetState::Failed; v->seen.why = "The system is out of threads. Close some programs and try again."; v->over = true; }
    g_visit = std::move(v); return true;
}
void net_visit_want(std::vector<net::HaulIn::File> files, std::shared_ptr<net::HaulSink> into, std::string list, bool before_the_click) {
    if (!g_visit) return;
    Visitor& v = *g_visit; { std::lock_guard lk(v.mu); v.files = std::move(files); v.into = std::move(into); v.list = std::move(list); v.looking = before_the_click; v.asked = true; v.order++; v.seen.got = v.seen.total = 0; v.seen.speed = 0; } v.io.wake();
}
NetVisit net_visiting() { if (!g_visit) return {}; std::lock_guard lk(g_visit->mu); return g_visit->seen; }
void net_visit_end(bool have_it, bool wait) {
    if (g_visit) { g_visit->have = have_it; g_visit->stop = true; g_visit->io.wake(); g_left.push_back(std::move(g_visit)); g_visit.reset(); }
    std::erase_if(g_left, [&](const std::shared_ptr<Visitor>& v) { if (!wait && !v->over) return false; if (v->thread.joinable()) v->thread.join(); return true; });
}
} // namespace bf
