// Black Friday - the encrypted conversation between two machines. Knows nothing about addresses or sockets: it turns messages into packets of at
// most 1200 bytes and back. Whoever carries the packets (UDP, or a broker as relay) may lose, repeat, reorder and delay them.
//
// Packet:  0x51 | link number u32 | packet number u32 | sealed { newest packet seen u32, the 64 before it as bits, milliseconds since it came u8, frames... } | tag 16
// Frames:  0x10 + 1 first + 2 last: reliable piece  { number u32, length u16, bytes }      delivered in order, resent until acknowledged
//          0x20: unreliable message                 { length u16, bytes }
//          0x21: piece of a large unreliable one    { message u16, index u8, count u8, length u16, bytes }
//          0x30: goodbye                            { why, text }
//          0x40: please answer (keeps the round-trip time and the router mapping fresh)
#pragma once
#include "net/crypto.h"
#include "net/net.h"
#include <deque>
namespace bf::net {
constexpr size_t PACKET_MAX = 1200, MESSAGE_MAX = 65536;    // 1200 fits every home line, also inside tunnels and with IPv6
enum PacketKind : u8 { PK_DATA = 0x51, PK_PROBE = 0x52, PK_SIGNAL = 0x53, PK_LIST = 0x54 };

struct LinkKeys { Key tx{}, rx{}, probe_tx{}, probe_rx{}; u32 id_tx = 0, id_rx = 0; };           // id_rx: the link number on packets meant for us
bool link_keys(bool host, const Key& psk, const Key& my_secret, const Key& my_public, const Key& their_public, u64 host_id, u64 joiner_id, LinkKeys& out, const Key* mark = nullptr);      // mark: the guest's own secret one here, his public one at the host. Whoever only copies the public one gets other keys, so nobody can come in as somebody else

struct Message { NetChannel channel; std::vector<u8> data; f64 at = 0; };                        // at: when it came in
class Link {
public:
    void start(const LinkKeys& k, f64 now); bool started() const { return on; }
    const LinkKeys& keys() const { return key; }
    // ---- out
    bool queue(NetChannel ch, const void* d, size_t n, int slot = -1);      // slot >= 0: replaces an unreliable message of the same slot that has not left yet
    void talk(const void* d, size_t n);                     // a voice: rides along where there is room, travels alone only while the line has plenty to spare, and is thrown away when it cannot leave soon
    size_t build(f64 now, u8 out[PACKET_MAX]);              // the next packet, or 0 when nothing needs to be said right now; call until it returns 0
    size_t build_bye(f64 now, std::string_view text, u8 out[PACKET_MAX]);
    f64 wake_at(f64 now) const;                             // when build() should be asked again
    void set_pace(f32 bytes_per_s, f32 min_gap_s);          // what the way in use can carry; relays get few, well filled packets
    void new_way() { way_from = next_number; way_ok = way_lost = 0; }       // from now on the packets take another way: count anew what gets lost on it
    // ---- in
    bool take(f64 now, const u8* d, size_t n);              // a PK_DATA packet with our link number; false = not genuine, or a repeat
    bool take_plain(f64 now, const u8* d, size_t n);        // the part after decryption; public for the fuzz tests
    std::vector<Message> inbox; bool said_bye = false; std::string bye_text; bool broken = false;    // broken: the other side sent nonsense, or stopped taking what we have to say
    // ---- how it goes
    f32 rtt() const { return srtt; } f32 loss() const { return loss_avg; } f32 in_rate() const { return rate_in; } f32 out_rate() const { return rate_out; } f32 pace() const { return pace_now; }
    f32 way_packets() const { return way_ok + way_lost; } f32 way_loss() const { return way_lost / std::max(1.f, way_ok + way_lost); }      // of the last 50 to 100 packets on the way in use
    f64 heard() const { return last_in; } f64 acked() const { return last_ack; } size_t waiting() const { return rel_bytes; } bool idle() const { return rel.empty() && loose.empty(); }
    u32 packets_in = 0, packets_out = 0, packets_lost = 0, resent = 0;
private:
    struct Piece { u32 seq; u8 flags; bool flying = false, done = false; u16 sends = 0; f64 at = 0; std::vector<u8> data; };
    struct Loose { std::vector<u8> frame; f64 born; int slot; f32 keep; };  // frame: ready to copy into a packet; keep: seconds after which it is too old to send
    struct Sent { u32 number = 0; f64 at = 0; u8 state = 0; std::vector<u32> pieces; };            // state 0 empty, 1 on the way, 2 arrived, 3 given up
    struct Partial { bool on = false; u16 id = 0; u8 count = 0; u64 got = 0; size_t size = 0; u32 age = 0; std::vector<u8> data; };
    static constexpr u32 HISTORY = 1024, WINDOW = 2048, IN_FLIGHT = 48, AHEAD = 256;
    void acknowledge(f64 now, u32 newest, u64 bits, u8 delay_ms); void arrived(f64 now, Sent& s); void give_up(Sent& s); void meter(f64 now); size_t seal(f64 now, u8* out, size_t plain_n);
    bool take_reliable(f64 now, u8 flags, u32 seq, const u8* d, size_t n); bool take_part(f64 now, u16 id, u8 index, u8 count, const u8* d, size_t n);
    LinkKeys key; bool on = false;
    // out
    u32 next_number = 1, next_seq = 1; std::deque<Piece> rel; size_t rel_bytes = 0; std::deque<Loose> loose, voices; u16 next_part = 1; std::vector<Sent> sent; u32 resolved = 0, newest_ack = 0; f64 last_out = 0, last_ack = 0, next_slot = 0; int backoff = 0;
    f32 pace_max = 40000, pace_now = 40000, gap = 0; f64 room = 0, room_at = 0;
    // in
    u32 top = 0; std::array<u64, WINDOW / 64> seen{}; f64 top_at = 0, ack_by = 1e30, last_in = 0; int unanswered = 0; u32 want = 1; std::vector<std::vector<u8>> early; std::vector<u8> early_flags; std::vector<u8> building; bool in_message = false; Partial partial[4]; u32 part_clock = 0; int nonsense = 0;
    // meters
    f32 srtt = 0, rttvar = 0, loss_avg = 0; f32 rtt_floor = 1e9f; f64 floor_at = 0; u32 outcomes = 0; f64 meter_at = 0; u64 sum_in = 0, sum_out = 0; f32 rate_in = 0, rate_out = 0; int span_lost = 0, span_ok = 0; u32 way_from = 1; f32 way_ok = 0, way_lost = 0;
};
} // namespace bf::net
