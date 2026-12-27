// Black Friday - asks the home router to forward one UDP port to this machine, over NAT-PMP (RFC 6886) and UPnP IGD, whichever answers first.
// Talks only to the router inside the home network. The entry has a limited life and is removed when the game closes.
#pragma once
#include "net/os.h"
namespace bf::net {
class PortMapper {
public:
    void start(Io& io, u16 inside_port); void step(Io& io); f64 stop(Io& io); void again(Io& io);        // again: the router may have restarted or have a new address, ask him once more. stop: asks for the entry to be removed and returns how long to keep calling step() for that, in seconds. Called once more it closes everything, answer or not
    bool take(int sock, const Addr& from, const u8* d, size_t n, Io& io);             // a datagram for one of our sockets
    bool running() const { return on; } bool open() const { return mapped; } bool finished() const { return !on || (closing && at == Step::Idle); }
    Addr outside; const char* how = ""; bool behind_another = false;                  // outside: public address and port that lead here; behind_another: the router itself sits behind a second one, so a forwarded port does not help
private:
    enum class Step : u8 { Idle, Describe, Address, Map, Whose, Unmap };
    struct Http { int sock = -1; std::string send, got; size_t sent = 0; f64 since = 0; bool done = false, failed = false; int status = 0; std::string body; };
    void drop(Io& io); void forget(Io& io); void upnp_ask(Io& io, Step s, const char* action); void request(Io& io, const Addr& to, const std::string& method, const std::string& path, const std::string& action, const std::string& body); void http_step(Io& io); void soap(Io& io, const char* action, const std::string& args); void upnp_next(Io& io); void upnp_result(Io& io); void upnp_map(Io& io); void other_port(Io& io); void search(Io& io); void pmp_ask(Io& io); void got_it(Io& io, const Addr& ip, u16 port, const char* by);
    bool on = false, mapped = false, closing = false, had = false; u16 inside = 0, want = 0, entry = 0; f64 began = 0, renew_at = 1e30;
    Addr router; int pmp = -1, ssdp = -1; f64 pmp_at = 0, search_at = 0; int pmp_tries = 0, searches = 0; Addr pmp_ip; bool pmp_ok = false; u32 pmp_life = 0;
    std::vector<std::pair<Addr, std::string>> found; size_t next = 0; Step at = Step::Idle; Http http; Addr control; std::string control_path, service; Addr upnp_ip; bool upnp_ok = false; u32 lease = 3600; int conflicts = 0; Addr me;
    // What the router has under the number "entry" (UPnP). ours: an entry that leads to us. unsure: he did not answer, or something is in the way, so he has to be asked before anything is removed. replaced: we had an old one of ours removed already.
    bool ours = false, unsure = false, replaced = false;
};
// Parsers, public for the fuzz tests.
bool ssdp_location(std::string_view reply, const Addr& from, Addr& host, std::string& path);           // only accepts a device that points at itself
bool http_parse(const std::string& got, bool closed, int& status, std::string& body);                   // false: not complete yet; status -1: nonsense
bool igd_service(std::string_view xml, std::string& type, std::string& control_url);
std::string xml_value(std::string_view xml, std::string_view tag);
} // namespace bf::net
