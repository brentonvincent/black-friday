#include "net/os.h"
#include <arpa/inet.h>
#include <bit>
#include <atomic>
#include <cerrno>
#include <fcntl.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <mutex>
#include <thread>
#include <unistd.h>
namespace bf::net {
// ---- addresses ----
Addr addr4(u8 a, u8 b, u8 c, u8 d, u16 port) { Addr r; r.fam = 4; r.ip[0] = a; r.ip[1] = b; r.ip[2] = c; r.ip[3] = d; r.port = port; return r; }
Addr with_port(Addr a, u16 port) { a.port = port; return a; }
bool addr_same_ip(const Addr& a, const Addr& b) { return a.fam == b.fam && a.ip == b.ip; }
bool addr_near(Reach r) { return r == Reach::Loopback || r == Reach::LinkLocal || r == Reach::Private || r == Reach::Shared; }
Reach addr_reach(const Addr& a) {
    const auto& b = a.ip;
    if (a.fam == 4) {
        if (b[0] == 0 || b[0] >= 224) return Reach::Bad;
        if (b[0] == 127) return Reach::Loopback;
        if (b[0] == 169 && b[1] == 254) return Reach::LinkLocal;
        if (b[0] == 10 || (b[0] == 172 && (b[1] & 0xF0) == 16) || (b[0] == 192 && b[1] == 168)) return Reach::Private;
        if (b[0] == 100 && (b[1] & 0xC0) == 64) return Reach::Shared;
        return Reach::Global;
    }
    if (a.fam == 6) {
        bool zero = true; for (int i = 0; i < 15; i++) zero = zero && b[(size_t)i] == 0;
        if (zero) return b[15] == 1 ? Reach::Loopback : Reach::Bad;
        if (b[0] == 0xFF) return Reach::Bad;
        if (b[0] == 0xFE && (b[1] & 0xC0) == 0x80) return Reach::LinkLocal;
        if ((b[0] & 0xFE) == 0xFC) return Reach::Private;
        return (b[0] & 0xE0) == 0x20 ? Reach::Global : Reach::Bad;
    }
    return Reach::Bad;
}
bool addr_parse(std::string_view t, Addr& out) {
    while (!t.empty() && (t.front() == ' ' || t.front() == '\t')) t.remove_prefix(1);
    while (!t.empty() && (t.back() == ' ' || t.back() == '\t' || t.back() == '\n' || t.back() == '\r')) t.remove_suffix(1);
    std::string_view host = t, port; const size_t colon = t.rfind(':');
    if (!t.empty() && t[0] == '[') { const size_t e = t.find(']'); if (e == std::string_view::npos) return false; host = t.substr(1, e - 1); std::string_view rest = t.substr(e + 1); if (!rest.empty()) { if (rest[0] != ':') return false; port = rest.substr(1); if (port.empty()) return false; } }
    else if (colon != std::string_view::npos && t.find(':') == colon) { host = t.substr(0, colon); port = t.substr(colon + 1); if (port.empty()) return false; }
    u32 p = 0; for (char c : port) { if (c < '0' || c > '9') return false; p = p * 10 + (u32)(c - '0'); if (p > 65535) return false; } if (!port.empty() && !p) return false;
    std::string scope; if (const size_t pc = host.find('%'); pc != std::string_view::npos) { scope = std::string(host.substr(pc + 1)); host = host.substr(0, pc); }
    Addr a; a.port = (u16)p; const std::string h(host); if (h.empty() || h.size() > 45) return false;
    if (in_addr v4; inet_pton(AF_INET, h.c_str(), &v4) == 1) { a.fam = 4; std::memcpy(a.ip.data(), &v4, 4); }
    else if (in6_addr v6; inet_pton(AF_INET6, h.c_str(), &v6) == 1) { a.fam = 6; std::memcpy(a.ip.data(), &v6, 16); if (!scope.empty()) a.scope = if_nametoindex(scope.c_str()); }
    else return false;
    out = a; return true;
}
std::string addr_text(const Addr& a, bool port) {
    char b[INET6_ADDRSTRLEN] = "?"; if (a.fam == 4) inet_ntop(AF_INET, a.ip.data(), b, sizeof b); else if (a.fam == 6) inet_ntop(AF_INET6, a.ip.data(), b, sizeof b); else return "none";
    if (!port) return b;
    return a.fam == 6 ? strf("[%s]:%u", b, a.port) : strf("%s:%u", b, a.port);
}
static socklen_t to_os(const Addr& a, sockaddr_storage& s) {
    std::memset(&s, 0, sizeof s);
    if (a.fam == 4) { sockaddr_in* p = (sockaddr_in*)&s; p->sin_family = AF_INET; p->sin_port = htons(a.port); std::memcpy(&p->sin_addr, a.ip.data(), 4); return sizeof *p; }
    sockaddr_in6* p = (sockaddr_in6*)&s; p->sin6_family = AF_INET6; p->sin6_port = htons(a.port); std::memcpy(&p->sin6_addr, a.ip.data(), 16); p->sin6_scope_id = a.scope; return sizeof *p;
}
static Addr from_os(const sockaddr* s) {
    Addr a;
    if (s->sa_family == AF_INET) { const sockaddr_in* p = (const sockaddr_in*)s; a.fam = 4; a.port = ntohs(p->sin_port); std::memcpy(a.ip.data(), &p->sin_addr, 4); }
    else if (s->sa_family == AF_INET6) { const sockaddr_in6* p = (const sockaddr_in6*)s; a.fam = 6; a.port = ntohs(p->sin6_port); std::memcpy(a.ip.data(), &p->sin6_addr, 16); if (addr_reach(a) == Reach::LinkLocal) a.scope = p->sin6_scope_id; }
    return a;
}

// ---- sockets ----
struct Lookup { std::atomic<int> state{0}; std::vector<Addr> found; };
struct Derive { std::atomic<int> state{0}; Secrets out; };
struct RealIo::Impl {
    struct Sock { int fd; bool tcp, readable, writable; TcpState st; };
    std::vector<Sock> socks; std::vector<pollfd> polls; int wake_r = -1, wake_w = -1; std::vector<std::shared_ptr<Lookup>> lookups; std::shared_ptr<Derive> derive; size_t turn = 0;
    Sock* find(int fd) { for (Sock& s : socks) if (s.fd == fd) return &s; return nullptr; }
};
RealIo::RealIo() : m(new Impl) { int p[2] = {-1, -1}; if (pipe2(p, O_NONBLOCK | O_CLOEXEC) == 0) { m->wake_r = p[0]; m->wake_w = p[1]; } }
RealIo::~RealIo() { for (auto& s : m->socks) ::close(s.fd); if (m->wake_r >= 0) ::close(m->wake_r); if (m->wake_w >= 0) ::close(m->wake_w); }
f64 RealIo::now() { return time_now(); }
void RealIo::random(void* out, size_t n) {
    u8* p = (u8*)out; while (n) { const ssize_t got = getrandom(p, n, 0); if (got < 0) { if (errno == EINTR) continue; fatal("the system gives no random numbers"); } p += got; n -= (size_t)got; }
}
void RealIo::wake() { const u8 b = 1; if (m->wake_w >= 0) (void)!::write(m->wake_w, &b, 1); }
void RealIo::wait(f64 seconds) {
    auto& ps = m->polls; ps.clear(); ps.push_back({m->wake_r, POLLIN, 0});
    for (auto& s : m->socks) ps.push_back({s.fd, (short)(s.tcp && s.st == TcpState::Connecting ? POLLOUT : s.tcp && !s.writable ? POLLIN | POLLOUT : POLLIN), 0});
    const timespec ts{(time_t)std::max(0., seconds), (long)((std::max(0., seconds) - (f64)(time_t)std::max(0., seconds)) * 1e9)};
    if (ppoll(ps.data(), ps.size(), &ts, nullptr) <= 0) return;
    if (ps[0].revents) { u8 b[256]; while (::read(m->wake_r, b, sizeof b) == (ssize_t)sizeof b) {} }
    for (size_t i = 1; i < ps.size(); i++) {
        auto& s = m->socks[i - 1]; const short e = ps[i].revents; if (!e) continue;
        if (s.tcp && s.st == TcpState::Connecting) { int err = 0; socklen_t l = sizeof err; getsockopt(s.fd, SOL_SOCKET, SO_ERROR, &err, &l); if (err || (e & (POLLERR | POLLNVAL))) s.st = TcpState::Closed; else if (e & POLLOUT) { s.st = TcpState::Open; s.writable = true; } }
        if (e & (POLLIN | POLLHUP | POLLERR)) s.readable = true;
        if (e & POLLOUT) s.writable = true;
    }
}
int RealIo::udp_open(int fam, u16 port, bool shared) {
    const int fd = ::socket(fam == 6 ? AF_INET6 : AF_INET, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0); if (fd < 0) return -1;
    const int on = 1, buf = 1 << 19, frag = IP_PMTUDISC_DONT; const u8 ttl = 1;
    setsockopt(fd, SOL_SOCKET, SO_RCVBUF, &buf, sizeof buf); setsockopt(fd, SOL_SOCKET, SO_SNDBUF, &buf, sizeof buf); if (shared) setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (fam == 6) setsockopt(fd, IPPROTO_IPV6, IPV6_V6ONLY, &on, sizeof on);                   // IPv4 has its own socket
    else { setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &on, sizeof on); setsockopt(fd, IPPROTO_IP, IP_MULTICAST_TTL, &ttl, sizeof ttl); setsockopt(fd, IPPROTO_IP, IP_MTU_DISCOVER, &frag, sizeof frag); }   // our packets fit every normal line; on an odd one a router may split them
    Addr any; any.fam = (u8)(fam == 6 ? 6 : 4); any.port = port; sockaddr_storage ss; const socklen_t l = to_os(any, ss);
    if (::bind(fd, (sockaddr*)&ss, l) != 0) { ::close(fd); return -1; }
    m->socks.push_back({fd, false, true, true, TcpState::Open}); return fd;
}
u16 RealIo::udp_port(int s) { sockaddr_storage ss; socklen_t l = sizeof ss; return getsockname(s, (sockaddr*)&ss, &l) == 0 ? from_os((sockaddr*)&ss).port : (u16)0; }
bool RealIo::udp_join(int s, const Addr& group, int iface) { ip_mreqn r{}; std::memcpy(&r.imr_multiaddr, group.ip.data(), 4); r.imr_ifindex = iface; return setsockopt(s, IPPROTO_IP, IP_ADD_MEMBERSHIP, &r, sizeof r) == 0; }
bool RealIo::udp_send(int s, const Addr& to, const void* d, size_t n, int iface) {
    sockaddr_storage ss; const socklen_t l = to_os(to, ss); if (!iface) return ::sendto(s, d, n, MSG_NOSIGNAL, (sockaddr*)&ss, l) == (ssize_t)n;
    iovec v{(void*)d, n}; alignas(cmsghdr) char ctl[CMSG_SPACE(sizeof(in_pktinfo))] = {}; msghdr h{}; h.msg_name = &ss; h.msg_namelen = l; h.msg_iov = &v; h.msg_iovlen = 1; h.msg_control = ctl; h.msg_controllen = sizeof ctl;
    cmsghdr* c = CMSG_FIRSTHDR(&h); c->cmsg_level = IPPROTO_IP; c->cmsg_type = IP_PKTINFO; c->cmsg_len = CMSG_LEN(sizeof(in_pktinfo)); in_pktinfo pi{}; pi.ipi_ifindex = iface; std::memcpy(CMSG_DATA(c), &pi, sizeof pi);
    return ::sendmsg(s, &h, MSG_NOSIGNAL) == (ssize_t)n;
}
int RealIo::udp_recv(int& s, Addr& from, u8* d, size_t cap) {
    const size_t n = m->socks.size();
    for (size_t k = 0; k < n; k++) {                        // one datagram per socket in turn, so a flood on one cannot starve the others
        auto& q = m->socks[(m->turn + k) % n]; if (q.tcp || !q.readable) continue;
        for (int tries = 0; tries < 8; tries++) {
            sockaddr_storage ss; socklen_t l = sizeof ss; const ssize_t got = ::recvfrom(q.fd, d, cap, MSG_TRUNC, (sockaddr*)&ss, &l);
            if (got >= 0) { if ((size_t)got > cap) continue; s = q.fd; from = from_os((sockaddr*)&ss); m->turn = (m->turn + k + 1) % n; return (int)got; }
            if (errno == EAGAIN || errno == EWOULDBLOCK) { q.readable = false; break; }        // other errors are old news about an earlier packet: read on
        }
    }
    return -1;
}
int RealIo::tcp_open(const Addr& to) {
    const int fd = ::socket(to.fam == 6 ? AF_INET6 : AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0); if (fd < 0) return -1;
    const int on = 1; setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &on, sizeof on); sockaddr_storage ss; const socklen_t l = to_os(to, ss);
    if (::connect(fd, (sockaddr*)&ss, l) != 0 && errno != EINPROGRESS) { ::close(fd); return -1; }
    m->socks.push_back({fd, true, false, false, TcpState::Connecting}); return fd;
}
TcpState RealIo::tcp_state(int s) { auto* q = m->find(s); return q ? q->st : TcpState::Closed; }
int RealIo::tcp_send(int s, const void* d, size_t n) {
    auto* q = m->find(s); if (!q || q->st == TcpState::Closed) return -1;
    if (q->st == TcpState::Connecting || !n) return 0;
    const ssize_t k = ::send(s, d, n, MSG_NOSIGNAL); if (k >= 0) { if ((size_t)k < n) q->writable = false; return (int)k; }
    if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR) { q->writable = false; return 0; }
    q->st = TcpState::Closed; return -1;
}
int RealIo::tcp_recv(int s, u8* d, size_t cap) {
    auto* q = m->find(s); if (!q) return -1;
    if (q->st == TcpState::Connecting) return 0;
    const ssize_t k = ::recv(s, d, cap, 0); if (k > 0) return (int)k;
    if (k < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) { q->readable = false; return q->st == TcpState::Closed ? -1 : 0; }
    q->st = TcpState::Closed; return -1;
}
void RealIo::close(int s) { for (size_t i = 0; i < m->socks.size(); i++) if (m->socks[i].fd == s) { ::close(s); m->socks.erase(m->socks.begin() + (std::ptrdiff_t)i); return; } }

// ---- names, interfaces, router ----
int RealIo::lookup(const std::string& host) {                // the system resolver blocks, sometimes for many seconds, so it gets a thread it can take its time on
    auto l = std::make_shared<Lookup>(); m->lookups.push_back(l);
    std::thread([l, host] {
        addrinfo hint{}, *r = nullptr; hint.ai_socktype = SOCK_STREAM; hint.ai_family = AF_UNSPEC;
        if (getaddrinfo(host.c_str(), nullptr, &hint, &r) != 0 || !r) { l->state.store(-1, std::memory_order_release); return; }
        for (int want : {AF_INET, AF_INET6}) for (addrinfo* a = r; a && l->found.size() < 8; a = a->ai_next) if (a->ai_family == want) l->found.push_back(from_os(a->ai_addr));
        freeaddrinfo(r); l->state.store(l->found.empty() ? -1 : 1, std::memory_order_release);
    }).detach();
    return (int)m->lookups.size() - 1;
}
int RealIo::lookup_done(int t, std::vector<Addr>& out) { if (t < 0 || t >= (int)m->lookups.size()) return -1; Lookup& l = *m->lookups[(size_t)t]; const int st = l.state.load(std::memory_order_acquire); if (st == 1) out = l.found; return st; }
void RealIo::interfaces(std::vector<Iface>& out) {
    out.clear(); ifaddrs* list = nullptr; if (getifaddrs(&list) != 0) return;
    for (ifaddrs* i = list; i; i = i->ifa_next) {
        if (!i->ifa_addr || !(i->ifa_flags & IFF_UP) || !(i->ifa_flags & IFF_RUNNING) || (i->ifa_addr->sa_family != AF_INET && i->ifa_addr->sa_family != AF_INET6)) continue;
        Iface f; f.name = i->ifa_name; f.index = (int)if_nametoindex(i->ifa_name); f.addr = from_os(i->ifa_addr); f.loopback = i->ifa_flags & IFF_LOOPBACK; f.multicast = i->ifa_flags & IFF_MULTICAST;
        if (i->ifa_netmask) { const u8* b = i->ifa_netmask->sa_family == AF_INET ? (const u8*)&((sockaddr_in*)i->ifa_netmask)->sin_addr : (const u8*)&((sockaddr_in6*)i->ifa_netmask)->sin6_addr; for (int k = 0; k < (f.addr.fam == 4 ? 4 : 16); k++) f.prefix = (u8)(f.prefix + std::popcount(b[k])); }
        for (const char* p : {"docker", "br-", "veth", "virbr", "lxc", "lxd", "podman", "cni", "vnet"}) if (f.name.starts_with(p)) f.container = true;
        out.push_back(std::move(f));
    }
    freeifaddrs(list);
}
bool RealIo::gateway(Addr& out) {
    FILE* f = std::fopen("/proc/net/route", "r"); if (!f) return false;
    char line[512], name[64]; unsigned dst, gw, flags, metric, best = ~0u; bool found = false;
    while (std::fgets(line, sizeof line, f)) if (std::sscanf(line, "%63s %x %x %x %*s %*s %u", name, &dst, &gw, &flags, &metric) == 5 && dst == 0 && (flags & 2) && metric < best) { best = metric; found = true; out = Addr{}; out.fam = 4; std::memcpy(out.ip.data(), &gw, 4); }
    std::fclose(f); return found;
}
bool RealIo::source_for(const Addr& to, Addr& out) {
    const int fd = ::socket(to.fam == 6 ? AF_INET6 : AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0); if (fd < 0) return false;
    sockaddr_storage ss; socklen_t l = to_os(to, ss); bool ok = ::connect(fd, (sockaddr*)&ss, l) == 0; l = sizeof ss; ok = ok && getsockname(fd, (sockaddr*)&ss, &l) == 0;
    if (ok) { out = from_os((sockaddr*)&ss); out.port = 0; }
    ::close(fd); return ok;
}
void RealIo::derive(const std::string& text) {
    struct Last { std::mutex mu; std::string text; Secrets keys; }; static Last& last = *new Last;                          // for "Join again". Never destroyed: a thread may still be busy when the program ends
    auto d = std::make_shared<Derive>(); m->derive = d;
    std::thread([d, text] {
        std::lock_guard lk(last.mu); if (d.use_count() == 1) return;                         // one at a time, each needs 128 MB; and whoever wanted this one has given up meanwhile
        if (last.text != text) { Secrets s; if (!secrets_from_text(text, s)) { d->state.store(-1, std::memory_order_release); return; } last.keys = s; last.text = text; }
        d->out = last.keys; d->state.store(1, std::memory_order_release);
    }).detach();
}
int RealIo::derive_done(Secrets& out) { if (!m->derive) return -1; const int st = m->derive->state.load(std::memory_order_acquire); if (st == 1) out = m->derive->out; return st; }

// ---- the home network ----
static Addr group() { return addr4(239, 255, 255, 250, 1900); }                             // the one multicast address that Omarchy's firewall lets in (it is there for UPnP devices)
void HomeNet::open(Io& io) { ear = io.udp_open(4, 1900, true); groups.clear(); look(io); }
void HomeNet::look(Io& io) { io.interfaces(ifaces); if (ear >= 0) for (const Iface& f : ifaces) if (f.addr.fam == 4 && f.multicast && !f.container && std::find(groups.begin(), groups.end(), f.index) == groups.end() && io.udp_join(ear, group(), f.index)) groups.push_back(f.index); }
void HomeNet::close(Io& io) { if (ear >= 0) io.close(ear); ear = -1; groups.clear(); }
void HomeNet::shout(Io& io, int sock, const std::vector<u8>& d, bool only_at_home) const {
    if (sock < 0) return;
    bool any = false;
    for (const Iface& f : ifaces) if (f.addr.fam == 4 && f.multicast && !f.loopback && !f.container) {
        any = true; if (const Reach r = addr_reach(f.addr); only_at_home && r != Reach::Private && r != Reach::LinkLocal) continue;
        io.udp_send(sock, group(), d.data(), d.size(), f.index); io.udp_send(sock, addr4(255, 255, 255, 255, HOST_PORT), d.data(), d.size(), f.index);
    }
    if (!any) io.udp_send(sock, addr4(127, 0, 0, 1, HOST_PORT), d.data(), d.size());          // no network at all: two copies on this PC still find each other
}
} // namespace bf::net
