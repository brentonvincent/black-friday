// A small internet inside one process, in virtual time: homes with every kind of router, PCs with Omarchy's firewall, STUN servers, MQTT brokers,
// names. Lets the connection code play a minute of trouble in a few milliseconds, the same way every time.
#pragma once
#include "net/node.h"
#include <map>
#include <queue>
#include <set>
namespace simnet {
using namespace bf; using namespace bf::net;
enum class Ports : u8 { Keep, Count, Random }; enum class Filter : u8 { None, Address, Port };
struct RouterKind { const char* name; bool per_target; Ports ports; Filter filter; bool upnp = false, pmp = false, hairpin = false; };       // per_target: a new outside port for every destination ("symmetric")
struct World; struct Machine;
inline Secrets quick_keys(const std::string& text) { Secrets s; const Key t = sha256(("t" + text).data(), text.size() + 1); for (int i = 0; i < 16; i++) s.topic += strf("%02x", t[(size_t)i]); s.signal = sha256(("s" + text).data(), text.size() + 1); s.psk = sha256(("p" + text).data(), text.size() + 1); return s; }        // instead of the real, slow ones
struct Router {
    RouterKind k; Addr inside, outside; Router* up = nullptr; int lan = 0; f64 delay = .012, loss = 0, jitter = 0; bool dead = false, v6_firewall = true, swallow = false;       // swallow: like some Wi-Fi, nothing that is meant for everybody at home gets through
    f64 out_rate = 0, in_rate = 0, keeps = 250000, out_busy = 0, in_busy = 0; u64 full = 0;            // bytes a second this line carries, 0 = no limit. keeps: bytes that wait in front of it before the rest is thrown away; full: how many packets that were
    bool pass(f64& at, f64 rate, f64& busy, size_t n) { if (rate <= 0) return true; busy = std::max(busy, at); if ((busy - at) * rate > keeps) { full++; return false; } busy += (f64)(n + 46) / rate; at = busy; return true; }
    struct Entry { Addr in, target; u16 port; f64 used; std::vector<std::pair<Addr, f64>> sent; }; std::vector<Entry> table; std::map<u16, Addr> forwards; std::map<std::string, u16> answered; u16 counter = 40000; std::set<std::string> blocked;       // blocked: ip addresses this home cannot reach
    std::map<std::pair<std::string, std::string>, f64> v6; bool refuse_lease = false, strict = false; int silent = 0, added = 0, removed = 0;
};
struct Tcp { Machine* m; Addr to; f64 opened; bool up = false, gone = false; std::string to_client; std::string at_server; Router* http = nullptr; int broker = -1; std::vector<std::string> subs; bool greeted = false; std::vector<std::pair<f64, std::string>> down, upw; };
struct BrokerSim { Addr addr; bool down = false, deaf = false, mute = false; f64 delay = .02, drop = 0; u64 published = 0, bytes = 0; std::vector<std::pair<std::string, std::string>> tape; std::vector<f64> tape_at; };       // deaf: takes the connection, never answers. mute: answers politely, but passes nothing on. drop: this share of the messages gets lost
struct StunSim { Addr addr; bool down = false; };
struct Fly { f64 at; u64 order; int kind; Machine* m = nullptr; Addr from, to; std::vector<u8> d; bool operator<(const Fly& o) const { return at != o.at ? at > o.at : order > o.order; } };
struct World {
    f64 t = 1000; Rng rng; u64 order = 0; std::vector<std::unique_ptr<Router>> routers; std::vector<std::unique_ptr<Machine>> machines; std::vector<BrokerSim> brokers; std::vector<StunSim> stuns; std::map<std::string, Addr> names; std::priority_queue<Fly> sky; u64 udp_sent = 0, udp_dropped = 0; bool internet = true;
    explicit World(u64 seed = 1) : rng(seed) {
        for (int i = 0; i < 3; i++) { BrokerSim b; b.addr = addr4(198, 51, 100, (u8)(10 + i), 1883); b.delay = .01 + .015 * i; brokers.push_back(b); names[strf("broker%d.test", i)] = with_port(b.addr, 0); }
        for (int i = 0; i < 2; i++) { StunSim s; s.addr = addr4(198, 51, 100, (u8)(30 + i), 3478); stuns.push_back(s); names[strf("stun%d.test", i)] = with_port(s.addr, 0); }
    }
    ~World();
    Router& home(const RouterKind& k, int lan, Router* up = nullptr) { auto r = std::make_unique<Router>(); r->k = k; r->lan = lan; r->inside = addr4(192, 168, 1, 1, 0); r->up = up; const u8 n = (u8)(routers.size() + 1); r->outside = up ? (up->inside.ip[0] == 100 ? addr4(100, 64, 7, (u8)(10 + n), 0) : addr4(192, 168, 1, (u8)(100 + n), 0)) : addr4(203, 0, 113, n, 0); routers.push_back(std::move(r)); return *routers.back(); }
    Machine& pc(Router* r, u8 host, bool firewall = true); void run(f64 seconds, const std::function<bool()>& until = {});
    void udp(Machine& m, const Addr& from, const Addr& to, const u8* d, size_t n, int iface); void outward(Router* r, Addr from, Addr to, std::vector<u8> d, f64 at, int hops); void inward(Router* r, Addr from, Addr to, std::vector<u8> d, f64 at, int hops); void arrive(Machine* m, Addr from, Addr to, std::vector<u8> d, f64 at); void service(Machine* back, Router* via, Addr from, Addr to, const std::vector<u8>& d, f64 at);
    Machine* at_lan(int lan, const Addr& a); void tcp_step(Tcp& c); static std::string igd(Router& r, Tcp& c); std::string cfg_brokers() const { return "broker0.test:1883,broker1.test:1883,broker2.test:1883"; } std::string cfg_stuns() const { return "stun0.test:3478,stun1.test:3478"; }
};
struct Machine final : Io {
    World& w; Router* r = nullptr; Addr ip4, ip6; bool firewall = true; std::unique_ptr<Node> node; std::vector<NetEvent> got; f64 next_step = 0; Secrets derived; f64 derived_at = 1e30; bool unplugged = false, mute = false; std::function<void(const Addr& to, const u8* d, size_t n)> tap; f64 clock = 0;         // tap: hears every datagram that leaves here. clock: how far our time is ahead of the world's; every PC counts its own seconds
    std::unique_ptr<RoomWatch> watch; f64 next_look = 0; std::set<std::string> talked; int calls = 0;                    // watch: the list on the Join screen, with sockets of its own (class Screen). talked: every address we sent a datagram to; calls: connections opened
    struct Sock { u16 port; int fam; bool shared; std::set<int> groups; bool screen = false; }; std::map<int, Sock> socks; std::deque<std::pair<int, std::pair<Addr, std::vector<u8>>>> in, in_screen; std::map<int, std::shared_ptr<Tcp>> tcps; std::map<std::string, f64> flows; int next_fd = 3; std::vector<std::pair<f64, std::string>> asked;
    explicit Machine(World& ww) : w(ww) {}
    ~Machine() override { node.reset(); watch.reset(); }    // they close their sockets on the way out, so those must still be there
    f64 now() override { return w.t + clock; }
    void random(void* out, size_t n) override { for (size_t i = 0; i < n; i++) ((u8*)out)[i] = (u8)(w.rng.next() >> 7); }
    int udp_open(int fam, u16 port, bool shared) override { if (fam == 6 && !ip6) return -1; if (!port) do port = (u16)(32768 + w.rng.next() % 28000); while (taken(fam, port)); else if (taken(fam, port) && !shared) return -1; if (socks.size() > 900) return -1; socks[next_fd] = {port, fam, shared, {}, false}; return next_fd++; }
    bool taken(int fam, u16 port) const { for (auto& [k, s] : socks) if (s.port == port && s.fam == fam && !s.shared) return true; return false; }
    u16 udp_port(int s) override { auto i = socks.find(s); return i == socks.end() ? (u16)0 : i->second.port; }
    bool udp_join(int s, const Addr&, int iface) override { socks[s].groups.insert(iface); return true; }
    bool udp_send(int s, const Addr& to, const void* d, size_t n, int iface) override { auto i = socks.find(s); if (i == socks.end() || n > 1472 || unplugged) return false; if (to.fam == 6 ? !ip6 || i->second.fam != 6 : i->second.fam != 4) return false; talked.insert(addr_text(to)); if (mute) return true; if (tap) tap(to, (const u8*)d, n); w.udp(*this, with_port(to.fam == 6 ? ip6 : ip4, i->second.port), to, (const u8*)d, n, iface); return true; }
    int udp_recv(int& s, Addr& from, u8* d, size_t cap) override { return next_of(in, s, from, d, cap); }
    int next_of(std::deque<std::pair<int, std::pair<Addr, std::vector<u8>>>>& q, int& s, Addr& from, u8* d, size_t cap) { while (!q.empty()) { auto p = std::move(q.front()); q.pop_front(); if (!socks.count(p.first) || p.second.second.size() > cap) continue; s = p.first; from = p.second.first; std::memcpy(d, p.second.second.data(), p.second.second.size()); return (int)p.second.second.size(); } return -1; }
    int tcp_open(const Addr& to) override { calls++; auto c = std::make_shared<Tcp>(); c->m = this; c->to = to; c->opened = w.t; tcps[next_fd] = c; return next_fd++; }
    TcpState tcp_state(int s) override { auto i = tcps.find(s); if (i == tcps.end()) return TcpState::Closed; w.tcp_step(*i->second); return i->second->gone && i->second->to_client.empty() ? TcpState::Closed : i->second->up ? TcpState::Open : TcpState::Connecting; }
    int tcp_send(int s, const void* d, size_t n) override { auto i = tcps.find(s); if (i == tcps.end() || i->second->gone) return -1; if (!i->second->up) return 0; if (mute) return (int)n; i->second->upw.emplace_back(w.t + .02, std::string((const char*)d, n)); return (int)n; }
    int tcp_recv(int s, u8* d, size_t cap) override { auto i = tcps.find(s); if (i == tcps.end()) return -1; Tcp& c = *i->second; w.tcp_step(c); if (c.to_client.empty()) return c.gone ? -1 : 0; const size_t k = std::min(cap, c.to_client.size()); std::memcpy(d, c.to_client.data(), k); c.to_client.erase(0, k); return (int)k; }
    void close(int s) override { socks.erase(s); tcps.erase(s); }
    int lookup(const std::string& h) override { asked.emplace_back(w.t + .03, h); return (int)asked.size() - 1; }
    int lookup_done(int t, std::vector<Addr>& out) override { auto& a = asked[(size_t)t]; if (w.t < a.first) return 0; auto i = w.names.find(a.second); if (!w.internet || unplugged) return w.t > a.first + 5 ? -1 : 0; if (i == w.names.end()) return -1; out = {i->second}; return 1; }
    void interfaces(std::vector<Iface>& out) override { out.clear(); Iface lo; lo.name = "lo"; lo.index = 1; lo.addr = addr4(127, 0, 0, 1, 0); lo.prefix = 8; lo.loopback = true; out.push_back(lo); Iface dock = lo; dock.name = "docker0"; dock.index = 9; dock.addr = addr4(172, 17, 0, 1, 0); dock.prefix = 16; dock.loopback = false; dock.multicast = dock.container = true; out.push_back(dock); if (unplugged) return; Iface e; e.name = "enp1s0"; e.index = 2; e.addr = ip4; e.prefix = 24; e.multicast = true; out.push_back(e); if (ip6) { e.addr = ip6; e.prefix = 64; out.push_back(e); } }
    bool gateway(Addr& out) override { if (!r || unplugged) return false; out = r->inside; return true; }
    bool source_for(const Addr& to, Addr& out) override { if (unplugged || !(to.fam == 6 ? ip6 : ip4)) return false; out = to.fam == 6 ? ip6 : ip4; return true; }
    void derive(const std::string& text) override { derived = quick_keys(text); derived_at = w.t + .3; }        // the real one takes that long too, but its memory
    int derive_done(Secrets& out) override { if (w.t < derived_at) return 0; out = derived; return 1; }
    bool sent_to(const Addr& local, const Addr& remote, bool touch) { const std::string k = addr_text(local) + ">" + addr_text(remote); auto i = flows.find(k); if (touch) { if (i == flows.end() || i->second < w.t + 30) flows[k] = w.t + 30; return true; } if (i == flows.end() || i->second < w.t) return false; i->second = w.t + 120; return true; }
    void step() {
        if (watch && w.t >= next_look) { watch->read(); watch->step(); next_look = std::max(watch->wake_at() - clock, w.t + .0005); }
        if (!node || w.t < next_step) return;
        node->step(); for (NetEvent& e : node->events) got.push_back(std::move(e)); node->events.clear(); next_step = in.empty() ? std::max(node->wake_at() - clock, w.t + .0005) : w.t;
    }
    void look(const NetConfig& c); void look_away() { watch.reset(); }                       // the Join screen opens and closes
    int connections() const { int n = 0; for (auto& [fd, c] : tcps) n += !c->gone; return n; }
    std::unique_ptr<Io> screen;
};
struct Screen final : Io {                                  // the same PC, seen by a second part of the program with its own sockets
    Machine& m; explicit Screen(Machine& mm) : m(mm) {}
    f64 now() override { return m.now(); } void random(void* o, size_t n) override { m.random(o, n); } u16 udp_port(int s) override { return m.udp_port(s); } bool udp_join(int s, const Addr& g, int i) override { return m.udp_join(s, g, i); } bool udp_send(int s, const Addr& to, const void* d, size_t n, int i) override { return m.udp_send(s, to, d, n, i); }
    int udp_open(int fam, u16 port, bool shared) override { const int s = m.udp_open(fam, port, shared); if (s >= 0) m.socks[s].screen = true; return s; } int udp_recv(int& s, Addr& from, u8* d, size_t cap) override { return m.next_of(m.in_screen, s, from, d, cap); }
    int tcp_open(const Addr& to) override { return m.tcp_open(to); } TcpState tcp_state(int s) override { return m.tcp_state(s); } int tcp_send(int s, const void* d, size_t n) override { return m.tcp_send(s, d, n); } int tcp_recv(int s, u8* d, size_t cap) override { return m.tcp_recv(s, d, cap); } void close(int s) override { m.close(s); }
    int lookup(const std::string& h) override { return m.lookup(h); } int lookup_done(int t, std::vector<Addr>& o) override { return m.lookup_done(t, o); } void interfaces(std::vector<Iface>& o) override { m.interfaces(o); } bool gateway(Addr& o) override { return m.gateway(o); } bool source_for(const Addr& to, Addr& o) override { return m.source_for(to, o); } void derive(const std::string& t) override { m.derive(t); } int derive_done(Secrets& o) override { return m.derive_done(o); }
};
inline void Machine::look(const NetConfig& c) { watch.reset(); in_screen.clear(); screen = std::make_unique<Screen>(*this); watch = std::make_unique<RoomWatch>(*screen, c, c.allow_internet); next_look = 0; }
inline World::~World() { for (auto& m : machines) { m->node.reset(); m->watch.reset(); } machines.clear(); }                // they still send on their way out
inline Machine& World::pc(Router* r, u8 host, bool firewall) { machines.push_back(std::make_unique<Machine>(*this)); Machine& m = *machines.back(); m.clock = rng.range(-900, 200000); m.r = r; m.firewall = firewall; m.ip4 = r ? addr4(192, 168, 1, host, 0) : addr4(203, 0, 113, (u8)(100 + host), 0); return m; }
inline Machine* World::at_lan(int lan, const Addr& a) { for (auto& m : machines) if (m->r && m->r->lan == lan && !m->unplugged && (addr_same_ip(m->ip4, a) || (m->ip6 && addr_same_ip(m->ip6, a)))) return m.get(); return nullptr; }
inline void World::arrive(Machine* m, Addr from, Addr to, std::vector<u8> d, f64 at) { Fly f{at, order++, 1, m, from, to, std::move(d)}; sky.push(std::move(f)); }
inline void World::udp(Machine& m, const Addr& from, const Addr& to, const u8* d, size_t n, int iface) {
    udp_sent++; std::vector<u8> v(d, d + n); (void)iface; const Reach q = addr_reach(to); m.sent_to(from, to, true);
    if (q == Reach::Bad) { if (m.r) { for (auto& o : machines) if (o->r && o->r->lan == m.r->lan && !o->unplugged && (!m.r->swallow || o.get() == &m)) arrive(o.get(), from, to, v, t + .0006); if (to.port == 1900) for (auto& r : routers) if (r.get() == m.r) service(&m, r.get(), from, to, v, t + .001); } else arrive(&m, from, to, v, t + .0001); return; }        // multicast and broadcast stay at home
    if (q == Reach::Loopback) { arrive(&m, with_port(addr4(127, 0, 0, 1, 0), from.port), to, v, t + .0001); return; }
    if (addr_same_ip(to, m.ip4) || (m.ip6 && addr_same_ip(to, m.ip6))) { arrive(&m, from, to, v, t + .0001); return; }
    if (m.r && to.fam == 4 && to.ip[0] == 192 && to.ip[1] == 168 && to.ip[2] == 1) { if (Machine* o = at_lan(m.r->lan, to)) arrive(o, from, to, v, t + .0006); else if (addr_same_ip(to, m.r->inside)) service(&m, m.r, from, to, v, t + .001); return; }
    if (m.r && to.fam == 6) { if (Machine* o = at_lan(m.r->lan, to)) { arrive(o, from, to, v, t + .0006); return; } m.r->v6[{addr_text(from), addr_text(to)}] = t + 60; for (auto& o : machines) if (o->ip6 && addr_same_ip(o->ip6, to) && internet && !m.r->dead && !o->r->dead) { if (o->r->v6_firewall) { Machine* oo = o.get(); const f64 at = t + m.r->delay + oo->r->delay; Fly f{at, order++, 2, oo, from, to, v}; sky.push(std::move(f)); } else arrive(o.get(), from, to, v, t + m.r->delay + o->r->delay); } return; }
    if (m.r) outward(m.r, from, to, std::move(v), t + .0005, 0); else inward(nullptr, from, to, std::move(v), t + .008, 0);
}
inline void World::outward(Router* r, Addr from, Addr to, std::vector<u8> d, f64 at, int hops) {
    if (hops > 6 || r->dead || r->blocked.count(addr_text(to, false)) || !internet) { udp_dropped++; return; }
    if (rng.chance((f32)r->loss)) { udp_dropped++; return; }
    const bool forwarded = [&] { for (auto& [port, in] : r->forwards) if (addr_same_ip(in, from) && in.port == from.port && !r->k.per_target) return true; return false; }();
    Router::Entry* e = nullptr; std::erase_if(r->table, [&](const Router::Entry& x) { return x.used + 60 < at; });
    for (auto& x : r->table) if (x.in == from && (!r->k.per_target || x.target == to)) e = &x;
    if (!e) {
        auto busy = [&](u16 p) { for (auto& x : r->table) if (x.port == p) return true; return false; }; u16 p = from.port; if (r->k.ports == Ports::Count) { do p = r->counter = (u16)(r->counter >= 65500 ? 20000 : r->counter + 1); while (busy(p)); } else if (r->k.ports == Ports::Random) { do p = (u16)(1024 + rng.next() % 64512); while (busy(p)); } else while (busy(p) && !forwarded) p = (u16)(1024 + rng.next() % 64512);
        r->table.push_back({from, to, p, at, {}}); e = &r->table.back();
    }
    e->used = at; bool known = false; for (auto& s : e->sent) if (s.first == to) { s.second = at; known = true; } if (!known) e->sent.push_back({to, at});
    const auto back = r->answered.find(addr_text(from) + ">" + addr_text(to));               // the answer to something that came in through an opened port leaves by the same port
    const Addr src = with_port(r->outside, back != r->answered.end() ? back->second : e->port); if (!r->pass(at, r->out_rate, r->out_busy, d.size())) { udp_dropped++; return; } at += r->delay + (r->jitter > 0 ? rng.f01() * r->jitter : 0);
    if (addr_same_ip(to, r->outside)) { if (r->k.hairpin) inward(r, src, to, std::move(d), at, hops + 1); else udp_dropped++; return; }
    if (r->up) { for (auto& o : routers) if (o->up == r->up && addr_same_ip(o->outside, to)) { inward(o.get(), src, to, std::move(d), at, hops + 1); return; } if (addr_same_ip(to, r->up->inside)) return; outward(r->up, src, to, std::move(d), at, hops + 1); return; }
    inward(nullptr, src, to, std::move(d), at, hops + 1);
}
inline void World::inward(Router* r, Addr from, Addr to, std::vector<u8> d, f64 at, int hops) {
    if (hops > 6 || !internet) return;
    if (!r) {                                               // out on the internet: whose address is it?
        for (StunSim& s : stuns) if (s.addr == to) { if (!s.down) service(nullptr, nullptr, from, to, d, at + .01); return; }
        for (auto& o : routers) if (!o->up && addr_same_ip(o->outside, to)) { inward(o.get(), from, to, std::move(d), at + o->delay, hops + 1); return; }
        for (auto& m : machines) if (!m->r && addr_same_ip(m->ip4, to)) { arrive(m.get(), from, to, std::move(d), at + .008); return; }
        return;
    }
    if (r->dead || rng.chance((f32)r->loss)) { udp_dropped++; return; }
    Addr in; if (auto i = r->forwards.find(to.port); i != r->forwards.end()) { in = i->second; r->answered[addr_text(in) + ">" + addr_text(from)] = to.port; }
    else for (auto& e : r->table) if (e.port == to.port && e.used + 60 > at) { bool ok = r->k.filter == Filter::None; for (auto& s : e.sent) ok = ok || (r->k.filter == Filter::Address ? addr_same_ip(s.first, from) : s.first == from); if (ok) { in = e.in; e.used = at; break; } }
    if (!in || !r->pass(at, r->in_rate, r->in_busy, d.size())) { udp_dropped++; return; }
    for (auto& o : routers) if (o->up == r && addr_same_ip(o->outside, in)) { inward(o.get(), from, in, std::move(d), at + .001, hops + 1); return; }
    if (Machine* m = at_lan(r->lan, in)) arrive(m, from, in, std::move(d), at + .0005);
}
inline void World::service(Machine* back, Router* via, Addr from, Addr to, const std::vector<u8>& d, f64 at) {
    if (!via) { if (d.size() != STUN_REQUEST) return; std::vector<u8> a(d); a.resize(32); a[0] = 1; a[1] = 1; a[3] = 12; const u8 h[8] = {0, 0x20, 0, 8, 0, 1, (u8)((from.port >> 8) ^ 0x21), (u8)(from.port ^ 0x12)}; std::memcpy(&a[20], h, 8); for (size_t i = 0; i < 4; i++) a[28 + i] = from.ip[i] ^ d[4 + i]; inward(nullptr, to, from, a, at, 1); return; }
    const std::string s((const char*)d.data(), d.size()); auto reply = [&](u16 port, const std::string& x) { arrive(back, with_port(via->inside, port), from, std::vector<u8>(x.begin(), x.end()), at + .002); };
    if (to.port == 1900 && via->k.upnp && s.starts_with("M-SEARCH")) reply(1900, "HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=120\r\nST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\nLOCATION: http://" + addr_text(via->inside, false) + ":5000/desc.xml\r\nSERVER: test\r\n\r\n");
    if (to.port == 5351 && via->k.pmp && d.size() >= 2 && d[0] == 0) {
        if (d[1] == 0) { std::string x("\0\x80\0\0\0\0\0\1", 8); x.append((const char*)via->outside.ip.data(), 4); reply(5351, x); }
        else if (d[1] == 1 && d.size() >= 12) { const u16 in = (u16)(d[4] << 8 | d[5]), out = (u16)(d[6] << 8 | d[7]); const u32 life = (u32)d[8] << 24 | (u32)d[9] << 16 | (u32)d[10] << 8 | d[11]; if (life) { via->forwards[out] = with_port(from, in); via->added++; } else { std::erase_if(via->forwards, [&](auto& f) { return f.second == with_port(from, in); }); via->removed++; } std::string x("\0\x81\0\0\0\0\0\1", 8); for (u16 v : {in, out}) { x += (char)(v >> 8); x += (char)v; } x.append((const char*)&d[8], 4); reply(5351, x); }
    }
}
inline std::string World::igd(Router& r, Tcp& c) {
    const std::string& q = c.at_server; const size_t e = q.find("\r\n\r\n"); if (e == std::string::npos) return {};
    auto answer = [](int code, const std::string& b, bool chunked = false) { return strf("HTTP/1.1 %d X\r\nContent-Type: text/xml\r\n", code) + (chunked ? strf("Transfer-Encoding: chunked\r\n\r\n%zx\r\n", b.size()) + b + "\r\n0\r\n\r\n" : strf("Content-Length: %zu\r\n\r\n", b.size()) + b); };
    if (q.starts_with("GET /desc.xml")) return answer(200, "<?xml version=\"1.0\"?><root><device><serviceList><service><serviceType>urn:schemas-upnp-org:service:Layer3Forwarding:1</serviceType><controlURL>/l3f</controlURL></service></serviceList><deviceList><device><serviceList><service><serviceType>urn:schemas-upnp-org:service:WANIPConnection:1</serviceType><controlURL>/ctl/IPConn</controlURL></service></serviceList></device></deviceList></device></root>", true);
    const size_t l = q.find("Content-Length: "); if (l == std::string::npos || q.size() < e + 4 + (size_t)atoi(q.c_str() + l + 16)) return {};
    const std::string b = q.substr(e + 4); if (!q.starts_with("POST /ctl/IPConn")) return answer(404, "");
    if (b.find("GetExternalIPAddress") != std::string::npos) return answer(200, "<e><NewExternalIPAddress>" + addr_text(r.outside, false) + "</NewExternalIPAddress></e>");
    const u16 ext = (u16)atoi(xml_value(b, "NewExternalPort").c_str());
    if (b.find("AddPortMapping") != std::string::npos) { if (r.refuse_lease && xml_value(b, "NewLeaseDuration") != "0") return answer(500, "<errorCode>725</errorCode>"); Addr in; if (!addr_parse(xml_value(b, "NewInternalClient"), in)) return answer(500, ""); if (auto o = r.forwards.find(ext); o != r.forwards.end() && (r.strict || o->second != with_port(in, (u16)atoi(xml_value(b, "NewInternalPort").c_str())))) return answer(500, "<errorCode>718</errorCode>"); r.forwards[ext] = with_port(in, (u16)atoi(xml_value(b, "NewInternalPort").c_str())); r.added++; return answer(200, "<ok/>"); }
    if (b.find("GetSpecificPortMappingEntry") != std::string::npos) { const auto o = r.forwards.find(ext); return o == r.forwards.end() ? answer(500, "<errorCode>714</errorCode>") : answer(200, strf("<e><NewInternalPort>%d</NewInternalPort><NewInternalClient>%s</NewInternalClient></e>", o->second.port, addr_text(o->second, false).c_str())); }
    if (b.find("DeletePortMapping") != std::string::npos) { r.forwards.erase(ext); r.removed++; return answer(200, "<ok/>"); }
    return answer(500, "");
}
inline void World::tcp_step(Tcp& c) {
    if (c.gone) return;
    Router* r = c.m->r; const bool local = r && addr_same_ip(c.to, r->inside); const bool cut = c.m->unplugged || (!local && (!internet || (r && (r->dead || r->blocked.count(addr_text(c.to, false)))))); if (cut) { if (c.up && t - c.opened > 30) c.gone = true; return; }
    if (!c.up) { if (local) { if (!r->k.upnp || c.to.port != 5000) { c.gone = true; return; } c.http = r; } else { for (size_t i = 0; i < brokers.size(); i++) if (brokers[i].addr == c.to) c.broker = (int)i; if (c.broker < 0) return; if (brokers[(size_t)c.broker].down) { if (t - c.opened > .1) c.gone = true; return; } } if (t - c.opened > .05) c.up = true; else return; }
    std::erase_if(c.down, [&](auto& x) { if (x.first > t) return false; c.to_client += x.second; return true; });
    for (auto it = c.upw.begin(); it != c.upw.end();) if (it->first <= t) { c.at_server += it->second; it = c.upw.erase(it); } else ++it;
    if (c.http) { if (const std::string a = igd(*c.http, c); !a.empty()) { const bool add = c.at_server.find("AddPortMapping") != std::string::npos; c.at_server.clear(); if (add && c.http->silent > 0) { c.http->silent--; return; } c.to_client += a; c.gone = true; } return; }
    BrokerSim& b = brokers[(size_t)c.broker]; if (b.down) { c.gone = true; return; } if (b.deaf) return;
    for (;;) {
        const std::string& q = c.at_server; if (q.size() < 2) return;
        size_t len = 0, i = 1; int sh = 0; for (;; i++) { if (i >= q.size()) return; len |= (size_t)((u8)q[i] & 127) << sh; sh += 7; if (!((u8)q[i] & 128)) break; } i++; if (q.size() < i + len) return;
        const u8 head = (u8)q[0]; const std::string p = q.substr(i, len); c.at_server.erase(0, i + len); const f64 back = t + b.delay + (r ? r->delay : .005);
        if (head == 0x10) { BF_ASSERT(p.substr(0, 7) == std::string("\0\4MQTT\4", 7)); c.greeted = true; c.down.emplace_back(back, std::string("\x20\2\0\0", 4)); }
        else if (!c.greeted) { c.gone = true; return; }
        else if (head == 0x82) { std::string codes; for (size_t k = 2; k + 2 < p.size();) { const size_t l = (size_t)(u8)p[k] << 8 | (u8)p[k + 1]; c.subs.push_back(p.substr(k + 2, l)); codes += '\0'; k += 3 + l; } BF_ASSERT(!codes.empty()); std::string a("\x90"); a += (char)(2 + codes.size()); c.down.emplace_back(back, a + p.substr(0, 2) + codes); }
        else if (head == 0xA2) { for (size_t k = 2; k + 2 < p.size();) { const size_t l = (size_t)(u8)p[k] << 8 | (u8)p[k + 1]; std::erase(c.subs, p.substr(k + 2, l)); k += 2 + l; } c.down.emplace_back(back, std::string("\xB0\2", 2) + p.substr(0, 2)); }
        else if (head == 0xC0) c.down.emplace_back(back, std::string("\xD0\0", 2));
        else if (head == 0xE0) { c.gone = true; return; }
        else if (head == 0x30) { const size_t l = (size_t)(u8)p[0] << 8 | (u8)p[1]; const std::string topic = p.substr(2, l), body = p.substr(2 + l); b.published++; b.bytes += body.size(); if (b.tape.size() < 20000) { b.tape.emplace_back(topic, body); b.tape_at.push_back(t); } if (!b.mute) for (auto& m : machines) for (auto& [fd, o] : m->tcps) if (o->broker == c.broker && std::find(o->subs.begin(), o->subs.end(), topic) != o->subs.end() && !o->gone && !(b.drop > 0 && rng.chance((f32)b.drop))) { std::string f("\x30"); size_t n = p.size(); do { u8 v = n & 127; n >>= 7; f += (char)(v | (n ? 128 : 0)); } while (n); o->down.emplace_back(back + (m->r ? m->r->delay : .005), f + p); } }
        else BF_ASSERT(false && "the client sent something MQTT does not know");
    }
}
inline void World::run(f64 seconds, const std::function<bool()>& until) {
    const f64 end = t + seconds;
    while (t < end) {
        for (auto& m : machines) for (auto& [fd, c] : m->tcps) tcp_step(*c);
        for (auto& m : machines) m->step();
        if (until && until()) return;
        f64 next = std::min(end, t + .004); if (!sky.empty()) next = std::min(next, sky.top().at); for (auto& m : machines) { if (m->node) next = std::min(next, m->next_step); if (m->watch) next = std::min(next, m->next_look); } t = std::max(next, t + .0002);
        while (!sky.empty() && sky.top().at <= t) {
            Fly f = sky.top(); sky.pop(); Machine& m = *f.m; if (m.unplugged) continue;
            if (f.kind == 2) { auto i = m.r->v6.find({addr_text(f.to), addr_text(f.from)}); if (i == m.r->v6.end() || i->second < t) { udp_dropped++; continue; } }
            const bool self = addr_same_ip(f.from, m.ip4) || addr_reach(f.from) == Reach::Loopback || (m.ip6 && addr_same_ip(f.from, m.ip6)), upnp_group = f.to.ip[0] == 239 && f.to.port == 1900; const Addr local = with_port(f.to.fam == 6 ? m.ip6 : m.ip4, f.to.port);
            if (m.firewall && !self && !upnp_group && !m.sent_to(local, f.from, false)) { udp_dropped++; continue; }              // ufw: only answers come in, and the UPnP group
            for (auto& [fd, s] : m.socks) if (s.port == f.to.port && s.fam == f.to.fam && (f.to.ip[0] != 239 || !s.groups.empty())) { (s.screen ? m.in_screen : m.in).push_back({fd, {f.from, f.d}}); (s.screen ? m.next_look : m.next_step) = t; if (addr_reach(f.to) != Reach::Bad) break; }
        }
    }
}

// ================================================================ what the tests share ================================================================
inline const RouterKind KEEP{"normal router", false, Ports::Keep, Filter::Port}, FULL{"open router", false, Ports::Random, Filter::None}, RESTRICTED{"address filter", false, Ports::Random, Filter::Address}, COUNT{"difficult, counting", true, Ports::Count, Filter::Port}, RANDOM{"difficult, random", true, Ports::Random, Filter::Port}, CGN{"provider's router", true, Ports::Random, Filter::Port}, EASY_CGN{"easy provider's router", false, Ports::Random, Filter::Port}, UPNP{"normal, UPnP", false, Ports::Keep, Filter::Port, true}, PMP{"normal, NAT-PMP", false, Ports::Random, Filter::Port, false, true}, RANDOM_UPNP{"difficult, UPnP", true, Ports::Random, Filter::Port, true};
inline const NetRoom STORE{"Sam's store", "mop-bucket-27", false}, TYPED{"SAMS-STORE", "Mop Bucket 27", false}, OPEN{"Sam's store", "", true};         // the second: the same room, the way people type it
inline const char* PATHS[] = {"none", "same PC", "home network", "direct", "relay"};
inline NetConfig config(World& w, const char* name) { NetConfig c; c.player_name = name; c.override_broker = w.cfg_brokers(); c.override_stun = w.cfg_stuns(); return c; }
inline bool ended(const Machine& m) { return m.node->state == NetState::Connected || m.node->state == NetState::Failed; }
inline int count(const Machine& m, NetEvent::Type t) { int n = 0; for (auto& e : m.got) n += e.type == t; return n; }
inline void vanish(Machine& m) { m.node.reset(); m.watch.reset(); m.socks.clear(); m.tcps.clear(); m.in.clear(); m.in_screen.clear(); }       // the program dies without a word
struct Stranger {                                           // somebody with a program of his own, who may write anything under any topic of a broker, and send it to any address
    Machine& m; int line = -1, sock = -1;
    explicit Stranger(World& w, u8 number = 9, size_t broker = 0) : m(w.pc(nullptr, number, false)) { sock = m.udp_open(4, 0, false); line = m.tcp_open(w.brokers[broker].addr); w.run(.2); m.tcp_state(line); put(std::string("\x10\x0d\0\4MQTT\4\2\0\x3c\0\1x", 15)); w.run(.2); }
    void put(const std::string& s) { m.tcp_send(line, s.data(), s.size()); }
    void publish(const std::string& topic, std::string_view body) { std::string p; p += (char)(topic.size() >> 8); p += (char)topic.size(); p += topic; p += body; std::string f("\x30"); size_t n = p.size(); do { u8 v = n & 127; n >>= 7; f += (char)(v | (n ? 128 : 0)); } while (n); put(f + p); }
    void publish(const std::string& topic, const std::vector<u8>& body) { publish(topic, std::string_view((const char*)body.data(), body.size())); }
    void send(const Addr& to, const std::vector<u8>& d) { m.udp_send(sock, to, d.data(), d.size(), 0); }
};
} // namespace simnet
