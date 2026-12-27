// Black Friday - everything the connection code wants from the operating system, behind one interface.
// RealIo (os.cpp) talks to the machine. The tests plug in a simulated internet with routers, firewalls and brokers instead (tests/net/simnet.h).
#pragma once
#include "net/room.h"
namespace bf::net {
struct Addr { u8 fam = 0; std::array<u8, 16> ip{}; u16 port = 0; u32 scope = 0; bool operator==(const Addr&) const = default; explicit operator bool() const { return fam != 0; } };   // fam 4 or 6, 0 = none; scope: interface of a link-local IPv6 address
enum class Reach : u8 { Bad, Loopback, LinkLocal, Private, Shared, Global };                    // Shared: 100.64.0.0/10, used inside providers and by some VPNs
Reach addr_reach(const Addr& a); bool addr_same_ip(const Addr& a, const Addr& b); bool addr_near(Reach r);      // near: loopback, link-local, private or shared, so not across the open internet
bool addr_parse(std::string_view text, Addr& out);          // numbers only: "192.168.1.5:27500", "192.168.1.5", "[2001:db8::1]:27500", "2001:db8::1"; port stays 0 when missing
std::string addr_text(const Addr& a, bool with_port = true);
Addr addr4(u8 a, u8 b, u8 c, u8 d, u16 port);
Addr with_port(Addr a, u16 port);

struct Iface { std::string name; int index = 0; Addr addr; u8 prefix = 0; bool loopback = false, multicast = false, container = false; };   // container: a bridge of docker and friends, never the way to a friend
enum class TcpState : u8 { Connecting, Open, Closed };
struct Io {
    virtual ~Io() = default;
    virtual f64 now() = 0;                                  // seconds, only ever forward
    virtual void random(void* out, size_t n) = 0;           // unpredictable bytes, good enough for keys
    virtual int  udp_open(int fam, u16 port, bool shared) = 0;             // -1 when the port is taken or the family does not exist here. shared: other programs may listen on this port too (discovery)
    virtual u16  udp_port(int s) = 0;
    virtual bool udp_join(int s, const Addr& group, int iface) = 0;
    virtual bool udp_send(int s, const Addr& to, const void* d, size_t n, int iface = 0) = 0;   // iface picks the way out for multicast and broadcast
    virtual int  udp_recv(int& s, Addr& from, u8* d, size_t cap) = 0;      // next datagram of any socket: size, -1 when none is waiting
    virtual int  tcp_open(const Addr& to) = 0;
    virtual TcpState tcp_state(int s) = 0;
    virtual int  tcp_send(int s, const void* d, size_t n) = 0;             // bytes taken (0 = full for now), -1 = connection gone
    virtual int  tcp_recv(int s, u8* d, size_t cap) = 0;                   // bytes, 0 = nothing yet, -1 = connection gone
    virtual void close(int s) = 0;
    virtual int  lookup(const std::string& host) = 0;                      // name -> addresses, in the background; returns a ticket
    virtual int  lookup_done(int ticket, std::vector<Addr>& out) = 0;      // 0 still working, 1 done, -1 no such name or no internet
    virtual void interfaces(std::vector<Iface>& out) = 0;
    virtual bool gateway(Addr& out) = 0;                                   // the home router (IPv4)
    virtual bool source_for(const Addr& to, Addr& out) = 0;                // which of our addresses the system would use toward `to`; sends nothing
    virtual void derive(const std::string& text) = 0;                      // secrets_from_text in the background
    virtual int  derive_done(Secrets& out) = 0;                            // 0 still working, 1 done, -1 failed
};
struct RealIo final : Io {
    RealIo(); ~RealIo() override; RealIo(const RealIo&) = delete; RealIo& operator=(const RealIo&) = delete;
    void wait(f64 seconds);                                 // sleeps until something arrives, wake() is called, or the time is over
    void wake();                                            // from any thread
    f64 now() override; void random(void* out, size_t n) override;
    int udp_open(int fam, u16 port, bool shared) override; u16 udp_port(int s) override; bool udp_join(int s, const Addr& group, int iface) override; bool udp_send(int s, const Addr& to, const void* d, size_t n, int iface) override; int udp_recv(int& s, Addr& from, u8* d, size_t cap) override;
    int tcp_open(const Addr& to) override; TcpState tcp_state(int s) override; int tcp_send(int s, const void* d, size_t n) override; int tcp_recv(int s, u8* d, size_t cap) override; void close(int s) override;
    int lookup(const std::string& host) override; int lookup_done(int ticket, std::vector<Addr>& out) override; void interfaces(std::vector<Iface>& out) override; bool gateway(Addr& out) override; bool source_for(const Addr& to, Addr& out) override;
    void derive(const std::string& text) override; int derive_done(Secrets& out) override;
    struct Impl; private: std::unique_ptr<Impl> m;
};

constexpr u16 HOST_PORT = 27500;
struct HomeNet {                                            // the home network: calling to everybody in it, and hearing the others call
    int ear = -1; std::vector<Iface> ifaces;                // ear: hears the multicast group. ifaces: also the ones that lead elsewhere
    void open(Io& io); void look(Io& io); void close(Io& io);                    // look: again every few seconds, cables and Wi-Fi come and go
    void shout(Io& io, int sock, const std::vector<u8>& d, bool only_at_home = false) const;         // multicast and broadcast. only_at_home: not on a card that has a public address, its neighbours are strangers
private:
    std::vector<int> groups;
};
} // namespace bf::net
