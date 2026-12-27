// The real public helpers of the game (two address servers, three meeting points), for a few seconds. Run it by hand and seldom: they belong to somebody else.
// Without an argument it does nothing and touches no network.
//   test_net_public meet      a host and a joiner on this PC know nothing of each other and meet through the public helpers only
//   test_net_public relay     the same, and every direct way is blocked: ten seconds of match traffic through the meeting points
//   test_net_public list      the host opens a public room, the joiner finds it in the list, joins by a click, and sees it disappear afterwards
// Both sides see the network through the class below: no search in the home network, no request to the router, and made-up home addresses in the sealed notes.
#include "net/node.h"
using namespace bf; using namespace bf::net;
namespace {
struct Outside final : Io {
    RealIo real; u8 number; bool blocked; u64 udp = 0, tcp = 0; explicit Outside(u8 n, bool b) : number(n), blocked(b) {}
    f64 now() override { return real.now(); } void random(void* out, size_t n) override { real.random(out, n); }
    int udp_open(int fam, u16, bool shared) override { return fam == 4 && !shared ? real.udp_open(4, 0, false) : -1; } u16 udp_port(int s) override { return real.udp_port(s); } bool udp_join(int, const Addr&, int) override { return false; }
    bool udp_send(int s, const Addr& to, const void* d, size_t n, int iface) override { const bool helper = to.port == 19302 || to.port == 3478; if (addr_reach(to) != Reach::Global || (blocked && !helper)) return true; udp += n + 28; return real.udp_send(s, to, d, n, iface); }
    int udp_recv(int& s, Addr& from, u8* d, size_t cap) override { return real.udp_recv(s, from, d, cap); }
    int tcp_open(const Addr& to) override { return real.tcp_open(to); } TcpState tcp_state(int s) override { return real.tcp_state(s); } int tcp_send(int s, const void* d, size_t n) override { const int k = real.tcp_send(s, d, n); if (k > 0) tcp += (u64)k; return k; } int tcp_recv(int s, u8* d, size_t cap) override { return real.tcp_recv(s, d, cap); } void close(int s) override { real.close(s); }
    int lookup(const std::string& h) override { return real.lookup(h); } int lookup_done(int t, std::vector<Addr>& out) override { const int r = real.lookup_done(t, out); std::erase_if(out, [](const Addr& a) { return a.fam != 4; }); return r == 1 && out.empty() ? -1 : r; }
    void interfaces(std::vector<Iface>& out) override { out.clear(); Iface i; i.name = "home"; i.index = 2; i.addr = addr4(192, 168, 77, number, 0); i.prefix = 24; out.push_back(i); } bool gateway(Addr&) override { return false; } bool source_for(const Addr& to, Addr& out) override { if (to.fam != 4) return false; out = addr4(192, 168, 77, number, 0); return true; }
    void derive(const std::string& c) override { real.derive(c); } int derive_done(Secrets& out) override { return real.derive_done(out); }
};
const char* PATHS[] = {"no way", "on this PC", "in the home network", "directly", "by relay"};
int meet(bool relay, bool list) {
    Outside a(20, relay), b(21, relay); NetConfig c; c.player_name = "Player 1"; Node host(a, c, 1); c.player_name = "Player 2"; Node guest(b, c, 2); NetRoom room{"Test " + net_password_make().substr(0, 18), net_password_make(), list}; std::string said[2]; Outside eye(22, relay); std::unique_ptr<RoomWatch> watch; ListedRoom seen; const f64 t0 = time_now(); f64 met = 0;
    auto step = [&] { host.step(); guest.step(); int i = 0; for (const Node* n : {&host, &guest}) { if (n->status != said[i]) { said[i] = n->status; std::printf("  %5.1f s  %s  %s\n", time_now() - t0, i ? "joiner" : "host  ", said[i].c_str()); } i++; } a.real.wait(.0005); b.real.wait(.0005); if (watch) { watch->read(); watch->step(); } };
    host.host(room); while (time_now() < t0 + 5) step();
    if (list) {
        const f64 t = time_now(); watch = std::make_unique<RoomWatch>(eye, c, true); auto find = [&] { for (const ListedRoom& r : watch->rooms) if (r.note.name == room.name) { seen = r; return true; } return false; }; while (time_now() < t + 20 && !find()) step();
        if (!find()) { std::printf("  the room did not come up in the list: %s\n", watch->text().c_str()); host.shut(); return 1; }
        std::printf("  %5.1f s  in the list after %.1f s, among %zu rooms: \"%s\" of %s\n", time_now() - t0, time_now() - t, watch->rooms.size(), seen.note.name.c_str(), seen.note.host.c_str());
    }
    if (list) guest.join_listed(seen, ""); else guest.join(room);
    const f64 t1 = time_now(); while (time_now() < t1 + 30 && !met && guest.state != NetState::Failed) { step(); if (guest.state == NetState::Connected && host.info(1).connected) met = time_now() - t1; }
    std::printf("  host:   %s\n  joiner: %s\n", host.diagnosis().c_str(), guest.diagnosis().c_str()); if (!met) { std::puts("  they did not meet"); host.shut(); guest.shut(); return 1; }
    std::printf("  met after %.1f s, %s\n", met, PATHS[(int)guest.info(0).path]); host.events.clear(); guest.events.clear(); const f64 t2 = time_now(); f64 next = t2; int sent = 0, got[2] = {}; f64 sum[2] = {}, worst[2] = {};
    while (time_now() < t2 + (relay ? 11 : 4)) {
        if (time_now() >= next && time_now() < t2 + (relay ? 10 : 3)) { next += .1; sent++; std::vector<u8> d(500); const f64 t = time_now(); std::memcpy(d.data(), &t, 8); host.send(1, NetChannel::Unreliable, d.data(), 500, 0); guest.send(0, NetChannel::Unreliable, d.data(), 100, 1); }
        step(); int i = 0; for (Node* n : {&host, &guest}) { for (const NetEvent& e : n->events) if (e.type == NetEvent::Message) { f64 t; std::memcpy(&t, e.data.data(), 8); const f64 late = e.time - t; got[i]++; sum[i] += late; worst[i] = std::max(worst[i], late); } n->events.clear(); i++; }
    }
    for (int i = 0; i < 2; i++) std::printf("  to the %s %d of %d messages, %.0f ms on average, %.0f ms at worst\n", i ? "joiner" : "host  ", got[i], sent, sum[i] / std::max(1, got[i]) * 1e3, worst[i] * 1e3);
    const NetPeerInfo p = guest.info(0); std::printf("  way there and back %.0f ms, %.1f %% lost, now %s\n", p.rtt_ms, p.loss * 100, PATHS[(int)p.path]);
    guest.shut(); const f64 t3 = time_now(); while (time_now() < t3 + 2 && !guest.finished()) step(); host.shut(); while (time_now() < t3 + 4 && !host.finished()) step();
    if (list) { auto there = [&] { for (const ListedRoom& r : watch->rooms) if (r.note.id == seen.note.id) return true; return false; }; const f64 t = time_now(); while (time_now() < t + 5 && there()) step(); std::printf("  closed: %s\n", there() ? "still in the list, the goodbye got lost" : strf("gone from the list after %.1f s", time_now() - t).c_str()); }
    std::printf("  sent in all: %.0f KB by UDP, %.0f KB to the meeting points\n", (f64)(a.udp + b.udp) / 1e3, (f64)(a.tcp + b.tcp) / 1e3); return 0;
}
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Info); const std::string what = argc > 1 ? argv[1] : ""; if (what == "meet" || what == "relay" || what == "list") return meet(what == "relay", what == "list");
    std::puts("test_net_public meet|relay|list: a few seconds against the real public helpers of the game. Nothing was done."); return 0;
}
