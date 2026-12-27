// Black Friday - a small MQTT 3.1.1 client: connect, listen on one or two topics, publish. No accounts, nothing kept at the broker.
// The brokers are public meeting points; everything we publish is sealed before it gets here.
#pragma once
#include "net/os.h"
namespace bf::net {
class Mqtt {
public:
    enum class State : u8 { Off, Opening, Greeting, Joining, Ready, Lost };
    void open(Io& io, const Addr& to, std::string client_id, std::string topic, std::string second = {}); void close(Io& io, bool polite = true);
    void step(Io& io); void check(f64 now); void leave_second();                          // check: make sure soon that the line still works. leave_second: stop listening on the second topic
    bool publish(Io& io, std::string_view topic, const u8* d, size_t n);                     // false when not ready or the line is too slow to take more
    State state = State::Off; std::vector<std::vector<u8>> inbox; bool reached = false; f64 since = 0, heard = 0; f32 ping_ms = 0; u64 bytes_in = 0, bytes_out = 0; int second_in = 0;         // reached: this time somebody has picked up. second_in: messages on the second topic, whoever wants to count them sets it back
    size_t feed(const u8* d, size_t n);                     // parses the broker's side of the stream, returns bytes used; public for the fuzz tests
private:
    void send(Io& io); int sock = -1; std::string id, listen, listen2; std::vector<u8> in, out; f64 last_out = 0, ping_at = 0;
};
struct Broker {                                             // one public meeting point: its name, its addresses, the connection, and trying again when it went away
    std::string host; u16 port = 0; Mqtt m; bool ready = false; f64 ready_at = 0;             // what came in waits in m.inbox
    int step(Io& io, f64 now, const std::string& topic, const std::string& second = {});     // 1 = ready just now, -1 = lost just now, 0 = no news. The topics count when a connection is opened
    void hurry(f64 now) { if (!m.reached) retry_at = std::min(retry_at, now + 4); }           // nobody picked up, and it seems to be our own line
    f64 tell_at = 1e30, told_at = -1e9; int told = 0;       // for whoever tells this broker something again and again: when next, when last, how often
private:
    int ticket = -1; std::vector<Addr> addrs; size_t turn = 0; f64 retry_at = 0, check_at = 0, count_at = 0; int fails = 0;
};
std::vector<std::pair<std::string, u16>> server_list(std::string_view text);                  // "host:port,host:port"; what is not like that is left out
void brokers_wake(std::vector<Broker>& l, f64 now);         // after every round: when not a single one answers, our own line is dead. Then all of them are tried every few seconds, so that we are back soon after the line is
std::vector<Broker> broker_list(const NetConfig& c);        // the three of the game or the ones of override_broker; none when the internet is not allowed
} // namespace bf::net
