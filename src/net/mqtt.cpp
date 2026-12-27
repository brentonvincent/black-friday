#include "net/mqtt.h"
namespace bf::net {
constexpr size_t BIGGEST = 4096;                            // nothing we listen to is longer; a broker that sends more is not talking to us
constexpr f64 KEEPALIVE = 50;
constexpr int CROWD = 400;                                  // messages in ten seconds on the second topic, which everybody knows, before we stop listening to it: a flood there must not eat the line of somebody who is playing
static void length(std::vector<u8>& b, size_t n) { do { u8 v = n & 127; n >>= 7; b.push_back((u8)(v | (n ? 128 : 0))); } while (n); }
static void text(std::vector<u8>& b, std::string_view s) { b.push_back((u8)(s.size() >> 8)); b.push_back((u8)s.size()); b.insert(b.end(), s.begin(), s.end()); }
void Mqtt::open(Io& io, const Addr& to, std::string client_id, std::string topic, std::string second) {
    close(io, false); id = std::move(client_id); listen = std::move(topic); listen2 = std::move(second); in.clear(); out.clear(); inbox.clear(); ping_at = 0; reached = false; since = heard = last_out = io.now();
    sock = io.tcp_open(to); state = sock < 0 ? State::Lost : State::Opening;
}
void Mqtt::close(Io& io, bool polite) {
    if (sock >= 0) { if (polite && state >= State::Greeting && state <= State::Ready) { out.push_back(0xE0); out.push_back(0); send(io); } io.close(sock); }       // 0xE0: goodbye
    sock = -1; state = State::Off;
}
void Mqtt::send(Io& io) { while (!out.empty() && sock >= 0) { const int k = io.tcp_send(sock, out.data(), out.size()); if (k < 0) { state = State::Lost; return; } if (!k) return; bytes_out += (u64)k; last_out = io.now(); out.erase(out.begin(), out.begin() + k); } }
void Mqtt::leave_second() { if (state != State::Ready || listen2.empty()) return; std::vector<u8> b; b.push_back(0); b.push_back(2); text(b, listen2); out.push_back(0xA2); length(out, b.size()); out.insert(out.end(), b.begin(), b.end()); listen2.clear(); }
void Mqtt::check(f64 now) { if (state == State::Ready && !ping_at) { out.push_back(0xC0); out.push_back(0); ping_at = now; } }
void Mqtt::step(Io& io) {
    if (sock < 0 || state == State::Off || state == State::Lost) return;
    const f64 now = io.now(); const TcpState t = io.tcp_state(sock);
    if (state == State::Opening) {
        if (t == TcpState::Closed || now - since > 6) { state = State::Lost; return; }
        if (t != TcpState::Open) return;
        reached = true;
        std::vector<u8> b; text(b, "MQTT"); b.push_back(4); b.push_back(2 /* clean session */); b.push_back(0); b.push_back((u8)KEEPALIVE); text(b, id); out.push_back(0x10); length(out, b.size()); out.insert(out.end(), b.begin(), b.end()); state = State::Greeting;
    }
    u8 buf[4096];
    for (int i = 0; i < 64; i++) {
        const int k = io.tcp_recv(sock, buf, sizeof buf); if (k < 0) { state = State::Lost; return; } if (!k) break;
        bytes_in += (u64)k; heard = now; in.insert(in.end(), buf, buf + k); const State before = state; const size_t used = feed(in.data(), in.size()); in.erase(in.begin(), in.begin() + (std::ptrdiff_t)std::min(used, in.size()));
        if (state == State::Lost) return;
        if (before == State::Greeting && state == State::Joining) { std::vector<u8> b; b.push_back(0); b.push_back(1); text(b, listen); b.push_back(0); if (!listen2.empty()) { text(b, listen2); b.push_back(0); } out.push_back(0x82); length(out, b.size()); out.insert(out.end(), b.begin(), b.end()); }
    }
    if (ping_at && heard >= ping_at) { ping_ms = (f32)((heard - ping_at) * 1000); ping_at = 0; }
    if (state != State::Ready && now - since > 12) state = State::Lost;
    if (state == State::Ready && now - last_out > KEEPALIVE * .6) check(now);
    if (ping_at && now - ping_at > 5) { state = State::Lost; return; }
    send(io);
}
size_t Mqtt::feed(const u8* d, size_t n) {
    size_t at = 0;
    while (n - at >= 2) {
        size_t len = 0, i = 1; int shift = 0; bool more = true; while (more) { if (at + i >= n) return at; const u8 b = d[at + i++]; len |= (size_t)(b & 127) << shift; shift += 7; more = b & 128; if (more && shift > 21) { state = State::Lost; return n; } }
        if (len > BIGGEST) { state = State::Lost; return n; }
        if (n - at - i < len) return at;
        const u8 head = d[at], *b = d + at + i; at += i + len;
        switch (head >> 4) {
            case 2: if (len != 2 || b[1] != 0 || state != State::Greeting) { state = State::Lost; return n; } state = State::Joining; break;               // connection accepted?
            case 9: if (len != (listen2.empty() ? 3 : 4) || b[2] > 2 || (len == 4 && b[3] > 2) || state != State::Joining) { state = State::Lost; return n; } state = State::Ready; break;       // listening, on every topic?
            case 3: {
                const size_t topic = len >= 2 ? (size_t)b[0] << 8 | b[1] : len; const u8 qos = (head >> 1) & 3; const size_t skip = 2 + topic + (qos ? 2 : 0); if (len < 2 || skip > len || qos > 2) { state = State::Lost; return n; }
                const std::string_view t((const char*)b + 2, topic); const bool other = !listen2.empty() && t == listen2; second_in += other; if ((t == listen || other) && inbox.size() < 512) inbox.emplace_back(b + skip, b + len);
                break; }
            case 11: case 13: break;                        // no longer listening on the second topic; still there
            default: state = State::Lost; return n;         // nothing else is ever sent to a client like us
        }
    }
    return at;
}
bool Mqtt::publish(Io& io, std::string_view topic, const u8* d, size_t n) {
    if (state != State::Ready || out.size() > 6000) return false;
    out.push_back(0x30); length(out, 2 + topic.size() + n); text(out, topic); out.insert(out.end(), d, d + n); send(io); return state == State::Ready;
}

// ---- meeting points ----
constexpr const char* BROKERS = "broker.hivemq.com:1883,broker.emqx.io:1883,test.mosquitto.org:1883";
std::vector<std::pair<std::string, u16>> server_list(std::string_view s) {
    std::vector<std::pair<std::string, u16>> r;
    while (!s.empty()) { const size_t e = std::min(s.find(','), s.size()); std::string_view one = s.substr(0, e); s.remove_prefix(std::min(e + 1, s.size())); const size_t c = one.rfind(':'); if (c == std::string_view::npos || c == 0) continue; int port = 0; for (char ch : one.substr(c + 1)) port = ch >= '0' && ch <= '9' && port < 100000 ? port * 10 + ch - '0' : 1000000; if (port > 0 && port < 65536) r.emplace_back(std::string(one.substr(0, c)), (u16)port); }
    return r;
}
std::vector<Broker> broker_list(const NetConfig& c) {
    std::vector<Broker> r; if (c.allow_internet) for (auto& [h, p] : server_list(c.override_broker.empty() ? BROKERS : c.override_broker)) if (r.size() < 7) { Broker b; b.host = h; b.port = p; r.push_back(std::move(b)); }
    return r;
}
void brokers_wake(std::vector<Broker>& l, f64 now) { for (const Broker& b : l) if (b.ready) return; for (Broker& b : l) b.hurry(now); }
int Broker::step(Io& io, f64 now, const std::string& topic, const std::string& second) {
    if (addrs.empty()) {
        if (now < retry_at) return 0;
        if (ticket < 0) { Addr a; if (addr_parse(host, a)) addrs.push_back(with_port(a, port)); else ticket = io.lookup(host); return 0; }
        const int r = io.lookup_done(ticket, addrs); if (!r) return 0;
        ticket = -1; for (Addr& a : addrs) a.port = port;
        if (r < 0) { addrs.clear(); retry_at = now + std::min(20., 2. * ++fails); }
        return 0;
    }
    int news = 0;
    if (m.state == Mqtt::State::Off || m.state == Mqtt::State::Lost) {
        if (m.state == Mqtt::State::Lost) { news = ready ? -1 : 0; m.close(io, false); fails = ready ? 1 : fails + 1; ready = false; turn++; retry_at = now + std::min(30., .5 * (1 << std::min(fails, 6))); if (fails >= 4) { addrs.clear(); return news; } }
        if (now < retry_at) return news;
        std::string client; { u8 r[10]; io.random(r, sizeof r); for (u8 x : r) client += "abcdefghijklmnopqrstuvwxyz234567"[x & 31]; }
        m.open(io, addrs[turn % addrs.size()], client, topic, second);
    }
    m.step(io);
    if (m.state == Mqtt::State::Ready && !ready) { ready = true; news = 1; fails = 0; ready_at = now; check_at = now + .1; }
    if (now - count_at > 10) { count_at = now; m.second_in = 0; }
    if (m.second_in > CROWD) { m.second_in = 0; m.leave_second(); }
    if (ready && now >= check_at) { check_at = now + 25; m.check(now); }
    return news;
}
} // namespace bf::net
