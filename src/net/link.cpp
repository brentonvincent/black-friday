#include "net/link.h"
#include <bit>
#include <cmath>
namespace bf::net {
constexpr size_t HEAD = 9, ACKS = 13, BODY = PACKET_MAX - HEAD - ACKS - TAG, PIECE = BODY - 7, PART = BODY - 7;       // PIECE / PART: payload of one reliable or unreliable slice
constexpr size_t WIRE = 28;                                 // IP and UDP headers, counted against the pace as well
constexpr size_t REL_LIMIT = 4u << 20;                      // more than this waiting means the other side has stopped listening
static void put16(u8* p, u16 v) { std::memcpy(p, &v, 2); } static void put32(u8* p, u32 v) { std::memcpy(p, &v, 4); } static void put64(u8* p, u64 v) { std::memcpy(p, &v, 8); }
static u32 get32(const u8* p) { u32 v; std::memcpy(&v, p, 4); return v; }
static void nonce_of(u32 number, u8 n[12]) { std::memset(n, 0, 12); put32(n + 4, number); }

bool link_keys(bool host, const Key& psk, const Key& my_secret, const Key& my_public, const Key& their_public, u64 host_id, u64 joiner_id, LinkKeys& out, const Key* mark) {
    u8 shared[64]; x25519(shared, my_secret.data(), their_public.data()); static constexpr u8 zero[32] = {}; if (same_bytes(shared, zero, 32)) return false;      // a made-up public key that would give everyone the same secret
    // The code's key goes in as salt and both public keys as context: without the code nobody can stand in the middle.
    if (mark) { x25519(shared + 32, host ? my_secret.data() : mark->data(), host ? mark->data() : their_public.data()); if (same_bytes(shared + 32, zero, 32)) return false; }
    const Key prk = hkdf_extract(psk.data(), 32, shared, mark ? 64 : 32); wipe(shared, sizeof shared);
    std::string info = "link"; auto add = [&](const void* p, size_t n) { info.append((const char*)p, n); }; add(&host_id, 8); add(&joiner_id, 8); const Key &hp = host ? my_public : their_public, &jp = host ? their_public : my_public; add(hp.data(), 32); add(jp.data(), 32);
    u8 all[4 * 32 + 8]; if (!hkdf_expand(prk, info, all, sizeof all)) return false;
    Key k[4]; for (size_t i = 0; i < 4; i++) std::memcpy(k[i].data(), all + 32 * i, 32);
    const u32 a = get32(all + 128), b = get32(all + 132); wipe(all, sizeof all);
    out.tx = k[host ? 0 : 1]; out.rx = k[host ? 1 : 0]; out.probe_tx = k[host ? 2 : 3]; out.probe_rx = k[host ? 3 : 2]; out.id_tx = host ? a : b; out.id_rx = host ? b : a; return true;
}

void Link::start(const LinkKeys& k, f64 now) { *this = Link{}; key = k; on = true; sent.resize(HISTORY); early.resize(AHEAD); early_flags.assign(AHEAD, 0xFF); last_in = last_ack = room_at = meter_at = floor_at = now; last_out = now - 10 /* say hello at the first chance */; room = pace_max * .15; }
void Link::set_pace(f32 bytes_per_s, f32 min_gap_s) { if (pace_max == bytes_per_s && gap == min_gap_s) return; pace_max = pace_now = bytes_per_s; gap = min_gap_s; room = std::min<f64>(room, pace_max * .15); rtt_floor = 1e9f; }

// ================================================================ sending ================================================================
bool Link::queue(NetChannel ch, const void* data, size_t n, int slot) {
    if (!on || broken || n > MESSAGE_MAX) return false;
    const u8* d = (const u8*)data;
    if (ch == NetChannel::Reliable) {
        for (size_t at = 0; at == 0 || at < n;) {
            const size_t c = std::min(PIECE, n - at); Piece p; p.seq = next_seq++; p.flags = (u8)((at == 0 ? 1 : 0) | (at + c >= n ? 2 : 0)); p.data.assign(d + at, d + at + c); rel.push_back(std::move(p)); rel_bytes += c + 7; at += c; if (!c) break;
        }
        if (rel_bytes > REL_LIMIT) broken = true;
        return !broken;
    }
    if (slot >= 0) std::erase_if(loose, [&](const Loose& l) { return l.slot == slot; });
    const f64 born = -1; const f32 keep = .25f + gap + (f32)n / pace_max * 1.5f;            // born is stamped by the next build(), which knows the time
    if (n + 3 <= BODY) { Loose l{{}, born, slot, keep}; l.frame.resize(n + 3); l.frame[0] = 0x20; put16(&l.frame[1], (u16)n); if (n) std::memcpy(&l.frame[3], d, n); loose.push_back(std::move(l)); }
    else {
        const u8 count = (u8)((n + PART - 1) / PART); const u16 id = next_part++;
        for (u8 i = 0; i < count; i++) { const size_t at = i * PART, c = std::min(PART, n - at); Loose l{{}, born, slot, keep}; l.frame.resize(c + 7); l.frame[0] = 0x21; put16(&l.frame[1], id); l.frame[3] = i; l.frame[4] = count; put16(&l.frame[5], (u16)c); std::memcpy(&l.frame[7], d + at, c); loose.push_back(std::move(l)); }
    }
    while (loose.size() > 256) loose.pop_front();
    return true;
}

void Link::talk(const void* d, size_t n) {
    if (!on || broken || !n || n > 200) return;
    Loose l{{}, -1, -1, .12f + gap * 1.5f}; l.frame.resize(n + 3); l.frame[0] = 0x20; put16(&l.frame[1], (u16)n); std::memcpy(&l.frame[3], d, n); voices.push_back(std::move(l)); while (voices.size() > 24) voices.pop_front();
}

size_t Link::seal(f64 now, u8* out, size_t n) {
    out[0] = PK_DATA; put32(out + 1, key.id_tx); put32(out + 5, next_number); u8* a = out + HEAD; put32(a, top); u64 bits = 0;
    if (top) for (u32 i = 0; i < 64 && i + 1 < top; i++) { const u32 k = top - 1 - i; if (seen[(k / 64) % seen.size()] >> (k % 64) & 1) bits |= 1ull << i; }
    put64(a + 4, bits); a[12] = (u8)std::min(255., std::max(0., (now - top_at) * 1000. + .5));
    u8 nonce[12]; nonce_of(next_number, nonce); aead_seal(key.tx, nonce, out, HEAD, out + HEAD, ACKS + n, out + HEAD);
    const size_t total = HEAD + ACKS + n + TAG; next_number++; packets_out++; sum_out += total + WIRE; room -= (f64)(total + WIRE); last_out = now; next_slot = now + gap; unanswered = 0; ack_by = 1e30; return total;
}

size_t Link::build(f64 now, u8 out[PACKET_MAX]) {
    if (!on || broken) return 0;
    meter(now); room = std::min<f64>(room + (now - room_at) * pace_now, std::max<f64>(pace_now * .15, 2 * PACKET_MAX)); room_at = now;
    for (Loose& l : loose) if (l.born < 0) l.born = now;
    for (Loose& l : voices) if (l.born < 0) l.born = now;
    while (!voices.empty() && now - voices.front().born > voices.front().keep) voices.pop_front();
    if (now < next_slot) return 0;
    while (!loose.empty() && now - loose.front().born > loose.front().keep) loose.pop_front();          // late news is no news; the next one is already on its way

    // A reliable piece that has been out for clearly longer than a round trip without any word is sent again even when nothing newer was acknowledged.
    const f64 patience = std::max(.06, (f64)srtt * 1.25 + 4. * rttvar + .03 + gap) * (1 << std::min(backoff, 4)); bool timed_out = false;
    for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (Piece& p = rel[i]; p.flying && !p.done && now - p.at > patience) { p.flying = false; timed_out = true; }
    if (timed_out) backoff++;

    bool fresh = false, bulk = false; for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (const Piece& p = rel[i]; !p.done && !p.flying) { (p.data.size() > 400 && p.sends == 0 ? bulk : fresh) = true; if (fresh) break; }
    const f64 full = std::max<f64>(pace_now * .15, 2 * PACKET_MAX); const bool allowed = room > 0, spare = room > full * .5, chat = !voices.empty() && room > full * .25, ack_due = unanswered && (now >= ack_by || unanswered >= 8), quiet = now - last_out > (gap > 0 ? 1. : .25);
    const bool data = allowed && (fresh || !loose.empty() || (bulk && spare) || chat); if (!data && !ack_due && !quiet) return 0;

    u8* body = out + HEAD + ACKS; size_t n = 0; Sent& rec = sent[next_number % HISTORY]; if (rec.state == 1) give_up(rec);
    rec.pieces.clear(); bool asks = false;
    auto put_piece = [&](Piece& p) { u8* f = body + n; f[0] = (u8)(0x10 | p.flags); put32(f + 1, p.seq); put16(f + 5, (u16)p.data.size()); if (!p.data.empty()) std::memcpy(f + 7, p.data.data(), p.data.size()); n += 7 + p.data.size(); if (p.sends) resent++; p.sends++; p.flying = true; p.at = now; rec.pieces.push_back(p.seq); asks = true; };
    auto fits = [&](const Piece& p) { return n + 7 + p.data.size() <= BODY; };
    if (allowed) {
        for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (Piece& p = rel[i]; !p.done && !p.flying && (p.data.size() <= 400 || p.sends) && fits(p)) put_piece(p);     // small news and lost pieces first
        for (auto it = loose.begin(); it != loose.end();) if (n + it->frame.size() <= BODY) { std::memcpy(body + n, it->frame.data(), it->frame.size()); n += it->frame.size(); it = loose.erase(it); asks = true; } else ++it;
        if (spare) for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (Piece& p = rel[i]; !p.done && !p.flying && fits(p)) put_piece(p);
        for (auto it = voices.begin(); it != voices.end();) if (n + it->frame.size() <= BODY) { std::memcpy(body + n, it->frame.data(), it->frame.size()); n += it->frame.size(); it = voices.erase(it); asks = true; } else ++it;            // what is left of the packet
        // Repeat small news once in a packet that leaves anyway: a lost one then costs a few milliseconds instead of a whole round trip.
        if (n && spare && loose.empty()) { size_t extra = 0; for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (Piece& p = rel[i]; !p.done && p.flying && p.sends == 1 && p.data.size() <= 200 && now - p.at > .03 && extra + p.data.size() <= 300 && fits(p)) { extra += p.data.size() + 7; put_piece(p); } }
    }
    if (!asks && quiet && n < BODY) { body[n++] = 0x40; asks = true; }
    rec.number = next_number; rec.at = now; rec.state = 1; return seal(now, out, n);
}
size_t Link::build_bye(f64 now, std::string_view text, u8 out[PACKET_MAX]) {
    if (!on) return 0;
    text = text.substr(0, 200); u8* b = out + HEAD + ACKS; b[0] = 0x30; b[1] = (u8)text.size(); std::memcpy(b + 2, text.data(), text.size()); sent[next_number % HISTORY].state = 0; return seal(now, out, 2 + text.size());
}
f64 Link::wake_at(f64 now) const {
    if (!on || broken) return now + 1;
    f64 t = last_out + (gap > 0 ? 1. : .25) + .001; if (unanswered) t = std::min(t, ack_by);
    const f64 have = room + (now - room_at) * pace_now, half = std::max<f64>(pace_now * .15, 2 * PACKET_MAX) * .5;
    auto at_least = [&](f64 want_room) { t = std::min(t, now + (have > want_room ? 0. : (want_room - have) / pace_now + .001)); };
    if (!loose.empty()) at_least(0); else if (!voices.empty()) at_least(half * .5);
    for (size_t i = 0; i < rel.size() && i < IN_FLIGHT; i++) if (const Piece& p = rel[i]; !p.done) { if (p.flying) t = std::min(t, now + .03); else if (p.data.size() > 400 && !p.sends) at_least(half); else { at_least(0); break; } }
    return std::max(t, next_slot);
}

// ================================================================ what the other side tells us about our packets ================================================================
void Link::arrived(f64 now, Sent& s) {
    const bool was_lost = s.state == 3; s.state = 2; last_ack = now; span_ok++;
    if (s.number >= way_from) { way_ok++; if (was_lost) way_lost = std::max(0.f, way_lost - 1); if (way_packets() >= 100) { way_ok *= .5f; way_lost *= .5f; } }
    if (was_lost) { loss_avg = std::max(0.f, loss_avg - 1.f / (f32)std::min(outcomes, 200u)); span_lost--; packets_lost--; } else { outcomes++; loss_avg += (0.f - loss_avg) / (f32)std::min(outcomes, 200u); }      // only late, not lost
    if (!rel.empty()) for (u32 q : s.pieces) { const u32 i = q - rel.front().seq; if (q >= rel.front().seq && i < rel.size() && !rel[i].done) { rel[i].done = true; backoff = 0; } }
    while (!rel.empty() && rel.front().done) { rel_bytes -= rel.front().data.size() + 7; rel.pop_front(); }
}
void Link::give_up(Sent& s) {
    s.state = 3; outcomes++; loss_avg += (1.f - loss_avg) / (f32)std::min(outcomes, 200u); span_lost++; packets_lost++; if (s.number >= way_from) way_lost++; if (rel.empty()) return;
    for (u32 q : s.pieces) { const u32 i = q - rel.front().seq; if (q >= rel.front().seq && i < rel.size() && !rel[i].done && rel[i].at <= s.at) rel[i].flying = false; }      // unless it was repeated since
}
void Link::acknowledge(f64 now, u32 newest, u64 bits, u8 delay_ms) {
    if (!newest || newest >= next_number) return;           // nothing yet, or a number we never used
    Sent& n = sent[newest % HISTORY];
    if (n.number == newest && (n.state == 1 || n.state == 3)) {
        if (newest > newest_ack && delay_ms < 255) {
            const f32 t = std::max(.0002f, (f32)(now - n.at) - delay_ms * .001f); if (srtt <= 0) { srtt = t; rttvar = t * .5f; } else { rttvar += (std::fabs(srtt - t) - rttvar) * .25f; srtt += (t - srtt) * .125f; }
            if (t < rtt_floor || now - floor_at > 20) { rtt_floor = t; floor_at = now; }
        }
        arrived(now, n);
    }
    newest_ack = std::max(newest_ack, newest);
    for (u32 i = 0; i < 64 && i + 1 < newest; i++) if (bits >> i & 1) { Sent& s = sent[(newest - 1 - i) % HISTORY]; if (s.number == newest - 1 - i && (s.state == 1 || s.state == 3)) arrived(now, s); }
    // Packets that several later ones overtook, or that are overdue while later ones arrived, are lost.
    const u32 lo = std::max(resolved + 1, newest_ack > HISTORY - 1 ? newest_ack - (HISTORY - 1) : 1u); bool gapless = true;
    for (u32 k = lo; k < newest_ack; k++) {
        Sent& s = sent[k % HISTORY]; if (s.number != k || s.state != 1) { if (gapless) resolved = k; continue; }
        if ((newest_ack - k >= 4 && now - s.at > srtt * .9f) || now - s.at > srtt * 1.25f + .02f) { give_up(s); if (gapless) resolved = k; } else gapless = false;
    }
}
void Link::meter(f64 now) {
    const f64 dt = now - meter_at; if (dt < .5) return;
    meter_at = now; const f32 w = dt > 2 ? 1.f : .5f; rate_in += ((f32)(sum_in / dt) - rate_in) * w; rate_out += ((f32)(sum_out / dt) - rate_out) * w; sum_in = sum_out = 0;
    // Slow down when our own traffic seems to be what clogs the line, then feel the way back up.
    const int all = span_ok + span_lost; const bool clogged = (all >= 8 && span_lost > all * .2f) || (srtt > rtt_floor + .25f && rtt_floor < 1e8f);
    pace_now = clogged ? std::max(pace_now * .75f, std::min(8000.f, pace_max)) : std::min(pace_now + pace_max * .05f, pace_max); span_ok = span_lost = 0;
}

// ================================================================ receiving ================================================================
bool Link::take(f64 now, const u8* d, size_t n) {
    if (!on || n < HEAD + ACKS + TAG || n > PACKET_MAX || d[0] != PK_DATA || get32(d + 1) != key.id_rx) return false;
    const u32 number = get32(d + 5); if (!number) return false;
    if (number <= top && (top - number >= WINDOW - 64 || (seen[(number / 64) % seen.size()] >> (number % 64) & 1))) return false;   // too old, or a repeat. One word less than we store: the oldest one is shared with the newest numbers
    u8 nonce[12], plain[PACKET_MAX]; nonce_of(number, nonce); if (!aead_open(key.rx, nonce, d, HEAD, d + HEAD, n - HEAD, plain)) return false;
    if (number > top) {                                     // move the window: words that come into it start empty
        const u32 from = top / 64, to = number / 64; if (to - from >= seen.size()) seen.fill(0); else for (u32 w = from + 1; w <= to; w++) seen[w % seen.size()] = 0;
        top = number; top_at = now;
    }
    seen[(number / 64) % seen.size()] |= 1ull << (number % 64); last_in = now; packets_in++; sum_in += n + WIRE;
    if (!take_plain(now, plain, n - HEAD - TAG) && ++nonsense > 8) broken = true;
    return true;
}
bool Link::take_plain(f64 now, const u8* d, size_t n) {
    ByteReader r(d, n); const u32 newest = r.u32_(); const u64 bits = r.u64_(); const u8 delay = r.u8_(); if (!r.ok) return false;
    acknowledge(now, newest, bits, delay); bool asks = false;
    while (r.left()) {
        const u8 kind = r.u8_(); asks = true;
        if (kind >= 0x10 && kind <= 0x13) { const u32 seq = r.u32_(); const u16 len = r.u16_(); if (!r.ok || len > PIECE || len > r.left() || !take_reliable(now, kind & 3, seq, r.p + r.at, len)) return false; r.at += len; }
        else if (kind == 0x20) { const u16 len = r.u16_(); if (!r.ok || len > r.left()) return false; if (inbox.size() < 4096) inbox.push_back({NetChannel::Unreliable, std::vector<u8>(r.p + r.at, r.p + r.at + len), now}); r.at += len; }
        else if (kind == 0x21) { const u16 id = r.u16_(); const u8 index = r.u8_(), count = r.u8_(); const u16 len = r.u16_(); if (!r.ok || len > r.left() || !take_part(now, id, index, count, r.p + r.at, len)) return false; r.at += len; }
        else if (kind == 0x30) { bye_text = r.str(); if (!r.ok) return false; said_bye = true; }
        else if (kind != 0x40) return false;
    }
    if (asks) { if (!unanswered) ack_by = now + .025; unanswered++; }
    return true;
}
bool Link::take_reliable(f64 now, u8 flags, u32 seq, const u8* d, size_t n) {
    if (seq < want) return true;                            // had it already
    if (seq - want >= AHEAD) return false;                  // our side never lets that many be under way
    const size_t at = seq % AHEAD; if (early_flags[at] == 0xFF) { early[at].assign(d, d + n); early_flags[at] = flags; }
    for (size_t k = want % AHEAD; early_flags[k] != 0xFF; k = want % AHEAD) {
        const u8 f = early_flags[k]; early_flags[k] = 0xFF; want++; if ((f & 1) == (in_message ? 1 : 0)) return false;      // a message must start before it goes on
        in_message = true; if (building.size() + early[k].size() > MESSAGE_MAX) return false;
        building.insert(building.end(), early[k].begin(), early[k].end()); if (f & 2) { inbox.push_back({NetChannel::Reliable, std::move(building), now}); building = {}; in_message = false; }
    }
    return true;
}
bool Link::take_part(f64 now, u16 id, u8 index, u8 count, const u8* d, size_t n) {
    if (count < 2 || index >= count || (count - 1) * PART >= MESSAGE_MAX || n > PART || !n || (index + 1 < count && n != PART) || (size_t)index * PART + n > MESSAGE_MAX) return false;
    Partial* p = nullptr; for (Partial& q : partial) if (q.on && q.id == id) p = &q;
    if (!p) { p = &partial[0]; for (Partial& q : partial) if (!q.on) { p = &q; break; } else if (q.age < p->age) p = &q; p->on = true; p->id = id; p->count = count; p->got = 0; p->size = 0; p->age = ++part_clock; p->data.resize(count * PART); }
    if (p->count != count) return false;
    if (p->got >> index & 1) return true;
    std::memcpy(&p->data[index * PART], d, n); p->got |= 1ull << index; if (index + 1 == count) p->size = index * PART + n;
    if (std::popcount(p->got) == count) { p->data.resize(p->size); if (inbox.size() < 4096) inbox.push_back({NetChannel::Unreliable, std::move(p->data), now}); p->data = {}; p->on = false; }
    return true;
}
} // namespace bf::net
