#include "net/haul.h"
#include <cmath>
namespace bf::net {
// ================================================================ the seal ================================================================
static Key haul_key(const Key& k) { Key o{}; hkdf_expand(hkdf_extract("haul", 4, k.data(), k.size()), "haul v1", o.data(), o.size()); return o; }       // its own keys, so that its packet numbers never meet those of the link
static std::array<u8, 12> nonce_of(u32 number) { std::array<u8, 12> n{}; std::memcpy(n.data() + 4, &number, 4); return n; }
void HaulLine::start(const LinkKeys& k) { *this = {}; tx = haul_key(k.tx); rx = haul_key(k.rx); id_tx = k.id_tx; id_rx = k.id_rx; on = true; }
size_t HaulLine::seal(u8* p, size_t plain) {
    if (!on || next == 0xFFFFFFFFu || plain > HAUL_PLAIN) return 0;
    const u32 number = next++; p[0] = PK_HAUL; std::memcpy(p + 1, &id_tx, 4); std::memcpy(p + 5, &number, 4); aead_seal(tx, nonce_of(number).data(), p, HAUL_HEAD, p + HAUL_HEAD, plain, p + HAUL_HEAD); return HAUL_HEAD + plain + TAG;
}
int HaulLine::open(const u8* d, size_t n, u8* plain) {
    if (!on || n < HAUL_HEAD + TAG + 1 || n > PACKET_MAX || d[0] != PK_HAUL) return -1;
    u32 id, number; std::memcpy(&id, d + 1, 4); std::memcpy(&number, d + 5, 4); if (id != id_rx || !number || (number <= top && top - number >= WINDOW)) return -1;
    if (number <= top && (seen[number % WINDOW / 64] >> (number % 64) & 1)) return -1;       // it came once more
    if (!aead_open(rx, nonce_of(number).data(), d, HAUL_HEAD, d + HAUL_HEAD, n - HAUL_HEAD, plain)) return -1;
    if (number > top) { if (number - top >= WINDOW) seen.fill(0); else for (u32 k = top + 1; k <= number; k++) seen[k % WINDOW / 64] &= ~(1ull << (k % 64)); top = number; }
    seen[number % WINDOW / 64] |= 1ull << (number % 64); return (int)(n - HAUL_HEAD - TAG);
}

// ================================================================ the host's side ================================================================
constexpr u32 QUEUE_MOST = 16384; constexpr size_t RANGES = 256;           // pieces (19 MB) and ranges that a visitor can have waiting here: more than a fast line can have on the way
bool HaulOut::ask(f64 now, const u8* d, size_t n) {
    ByteReader r(d, n); if (r.u8_() != HAUL_ASK) return true;                // something of a later version
    const u8 far = r.u8_(); const u16 question = r.u16_(); const u32 speed = r.u32_(); const u8 count = r.u8_(); if (!r.ok || r.left() < (size_t)count * 7) return false;
    percent = far <= 100 ? std::max(percent, (int)far) : percent; asked_at = now; pace = std::clamp<f64>(speed, 8000, HAUL_PACE);
    for (u8 i = 0; i < count; i++) { Range q; q.file = r.u8_(); q.first = r.u32_(); q.n = r.u16_(); q.question = question; q.at = now; if (!q.n || line.size() >= RANGES || queued + q.n > QUEUE_MOST) continue; queued += q.n; line.push_back(q); }
    return true;
}
size_t HaulOut::next(f64 now, HaulSource& from, bool match, u8* o) {
    const f64 speed = std::min(pace, limit); room = std::min(room + std::max(0., now - room_at) * speed, std::max(4. * PIECE, speed * .004)); room_at = now; dry = false;
    while (!line.empty()) {
        Range& q = line.front(); if (now - q.at > 5) { queued -= q.n; line.pop_front(); continue; }                                              // nobody is waiting for this any more
        if (room < (f64)PIECE) return 0;
        int n = (int)PIECE; if (q.file == JUNK_FILE) for (size_t i = 0; i < PIECE; i++) o[PIECE_HEAD + i] = (u8)(q.first * 31 + i); else n = from.read(q.file, q.first, o + PIECE_HEAD);
        if (n == 0) { dry = true; dry_at = now; return 0; }                 // the disk has not brought it yet
        const Range had = q; queued--; q.first++; if (!--q.n) line.pop_front();
        if (n < 0) continue;
        o[0] = HAUL_PIECE; o[1] = match ? 1 : 0; o[2] = had.file; std::memcpy(o + 3, &had.first, 4); std::memcpy(o + 7, &had.question, 2);
        const u32 left = (u32)(u64)(now * 1e6); const u16 waited = (u16)std::clamp((now - had.at) * 1e4, 0., 65535.); std::memcpy(o + 9, &left, 4); std::memcpy(o + 13, &waited, 2);
        room -= n; bytes += (u64)n; return PIECE_HEAD + (size_t)n;
    }
    return 0;
}
f64 HaulOut::wake_at(f64 now) const { return line.empty() ? now + 1 : dry ? now + .0015 : now + std::max(0., ((f64)PIECE - room) / std::max(1., std::min(pace, limit))); }

// ================================================================ the guest's side ================================================================
constexpr f64 AHEAD = .030;                                  // we ask for what is to leave in the next 30 ms, so that the host never runs dry between two questions
void HaulIn::begin(f64 now, f32 first_rate) { starting = true; rate = std::clamp(first_rate, SLOWEST, (f32)HAUL_PACE); probing = weak = blinds = 0; hold = 0; turn(now); }
void HaulIn::turn(f64 now) { blind = false; turn_at = now; t_at.clear(); t_lost = 0; t_low = 1e9; t_late = 0; }
void HaulIn::new_line(f64 now) {
    for (Air& a : air) if (!a.done) { if (!(a.id & JUNK)) { mark[a.id] = WANTED; again.push_back(a.id); } a.done = true; }
    air_from += (u32)air.size(); air.clear(); trail.clear(); flying = 0; laps[0] = laps[1] = base[0] = base[1] = 1e9; have_ref = false; jit = 0; jit_n = 0; late_was = -1; lap = .1; lap_turn = base_turn = now; silent = 0; heard = nudged = now; crowded = false; s_at = now; s_bytes = 0; pace_seen = 0; said_at = 0; for (Question& q : questions) q.at = -1;
    if (junk) { junk_from = air_from; junk_next = 0; junk_until = now + 2.5; }
    begin(now, top > 0 ? std::max(top * .25f, 16 * PIECE / .05f) : 16 * PIECE / .05f);
}
void HaulIn::measure(f64 now) { files.clear(); pieces = next = 0; again.clear(); have = all = 0; known = false; top = 0; junk = true; new_line(now); }
void HaulIn::want(const std::vector<File>& f, f64 now, bool before_the_click) {
    looking = before_the_click;
    if (junk) { junk = false; for (Air& a : air) if (a.id & JUNK && !a.done) { a.done = true; flying--; } }
    if (rate <= 0) new_line(now);
    if (f == files) return;
    files = f; first.clear(); pieces = next = 0; all = have = 0; again.clear(); for (size_t i = 0; i < files.size(); i++) { first.push_back(pieces); pieces += count_of(i); all += files[i].size; }
    mark.assign(pieces, WANTED); asked.assign(pieces, 0); for (Air& a : air) if (!a.done) { a.done = true; flying--; }
    for (size_t i = 0; i < files.size(); i++) for (auto [a, n] : files[i].here) for (u32 k = a; k < count_of(i) && k - a < n; k++) if (u8& m = mark[first[i] + k]; m != HERE) { m = HERE; all -= size_of(i, k); }
    s_at = now; s_bytes = 0; pace_seen = 0;
}
void HaulIn::settle(u32 serial) { if (serial - air_from >= air.size()) return; Air& a = air[serial - air_from]; if (!a.done) { a.done = true; flying--; } }
void HaulIn::lose(Air& a) { a.done = true; flying--; lost_n++; if (a.at >= turn_at) { if (const Question& q = questions[a.question % questions.size()]; q.number == a.question && !q.came) blind = true; else t_lost++; } if (!(a.id & JUNK)) { mark[a.id] = WANTED; again.push_back(a.id); } }
void HaulIn::sweep(f64 now) {                               // whoever is not here although pieces that were asked for later have been here for a while, is lost
    const f64 wait = std::max(patience, 3 * jit + .004); while (trail.size() > 1 && now - trail[1].second > wait) trail.pop_front();
    if (!trail.empty() && now - trail.front().second > wait) for (size_t i = 0; i < air.size() && (i32)(air_from + (u32)i - trail.front().first) < 0; i++) if (!air[i].done) lose(air[i]);
    while (!air.empty() && air.front().done) { air.pop_front(); air_from++; }
}
void HaulIn::silence(f64 now) {                             // not a word for a while: ask for everything once more, slowly at first
    if (!flying) return;
    f64 oldest = now; for (const Air& a : air) if (!a.done) { oldest = a.at; break; }
    const bool tail = !more(); const f64 since = now - std::max({heard, nudged, oldest}), limit = tail ? lap + .080 + 2 * patience : std::max(.5, lap * 4) * (1 << std::min(silent, 2)); if (since < limit) return;
    for (Air& a : air) if (!a.done) lose(a);
    if (!tail || silent) begin(now, std::max(std::min(top > 0 ? top : 1e5f, 1e5f), (starting ? rate : top) * .3f));
    silent++; nudged = now;                                 // the end of a file: only the last few got lost, that says nothing about the line
}
bool HaulIn::take(f64 now, const u8* d, size_t n, HaulSink* sink) {
    if (!n || d[0] != HAUL_PIECE) return n > 0;
    if (n < PIECE_HEAD + 1) return false;
    const u8 file = d[2]; u32 piece, left; u16 number, waited; std::memcpy(&piece, d + 3, 4); std::memcpy(&number, d + 7, 2); std::memcpy(&left, d + 9, 4); std::memcpy(&waited, d + 13, 2); const size_t len = n - PIECE_HEAD;
    Question& q = questions[number % questions.size()]; if (q.at < 0 || q.number != number) return true;                                 // an answer to something we have not asked on this line
    q.came++; heard = now; silent = 0; crowded = d[1] & 1; u32 serial = 0; bool counts = false;
    if (file == JUNK_FILE) { if (!junk || piece >= junk_next) return true; serial = junk_from + piece; counts = serial - air_from < air.size() && !air[serial - air_from].done; }
    else {
        size_t f = 0; while (f < files.size() && files[f].index != file) f++;
        if (f == files.size()) return true;
        if (piece >= count_of(f) || len != size_of(f, piece)) return false;
        const u32 id = first[f] + piece; if (mark[id] == HERE) { twice_n++; return true; }
        if (mark[id] == WANTED && !asked[id]) return false;                 // nobody has asked for it
        if (!sink || !sink->put(file, piece, d + PIECE_HEAD, len)) return true;        // no room: it counts as lost and is asked for once more
        if (mark[id] == WANTED) { std::erase(again, id); lost_n--; patience = std::min(.150, patience * 1.5 + .002); }                       // only late, not lost: be more patient from now on
        mark[id] = HERE; have += len; serial = asked[id]; counts = serial - air_from < air.size() && !air[serial - air_from].done && air[serial - air_from].at == q.at;
    }
    if (counts || file != JUNK_FILE) settle(serial);
    if (counts && (trail.empty() || (i32)(serial - trail.back().first) > 0)) trail.push_back({serial, now});
    // ---- how it travels
    s_bytes += len; const f64 trip = now - q.at - waited * 1e-4;            // there and back without the waiting at the host's
    if (trip > 0) { if (now - lap_turn > 10) { laps[1] = laps[0]; laps[0] = 1e9; lap_turn = now; } laps[0] = std::min(laps[0], trip); lap = std::clamp(std::min(laps[0], laps[1]), .0005, 2.); }
    if (!have_ref) { have_ref = true; stamp_ref = left; }
    const f64 way = now - (f64)(i32)(left - stamp_ref) * 1e-6; if (now - base_turn > 10) { base[1] = base[0]; base[0] = 1e9; base_turn = now; } base[0] = std::min(base[0], way); const f64 late = way - std::min(base[0], base[1]); queue_most = std::max(queue_most, late); if (late_was >= 0) jit += (std::min(.05, std::fabs(late - late_was)) - jit) / std::min(++jit_n, 32); late_was = late;
    if (q.at >= turn_at) { t_at.push_back(now); t_low = std::min(t_low, late); t_late += (late - t_late) * (t_at.size() == 1 ? 1. : .1); }
    return true;
}
void HaulIn::steer(f64 now) {                               // once per turn: is this the right speed?
    if (now - s_at > .25) { const f32 r = (f32)(s_bytes / (now - s_at)); pace_seen = pace_seen <= 0 ? r : pace_seen + (r - pace_seen) * .3f; s_bytes = 0; s_at = now; }
    if (hold > now) return;
    if (now - turn_at < turn_len()) return;
    const size_t t_n = t_at.size(), q1 = t_n / 4, q3 = t_n * 3 / 4; const f64 span = t_n < (starting ? 16 : 8) ? 0 : t_at[q3] - t_at[q1];                       // the middle half: what comes first and last says more about the detours of single pieces than about the line
    if (span < .006) { if (now - turn_at > turn_len() + std::max(.25, 40. * PIECE / rate)) turn(now); return; }                                                               // too little to say anything
    const f32 came = (f32)((f64)(q3 - q1) * PIECE / span), lost = (f32)t_lost / (f32)(t_n + (size_t)t_lost); const f64 waits = std::max(0., t_late - 1.5 * jit); const bool behind = came < rate * .85f, queue = waits > .008 + lap * .15 && came < rate * .97f;
    // a line that is full shows it: what does not fit through waits longer and longer, or gets lost. When less has come and neither of it is to be seen, it was chance, or a question of ours that did not arrive: the same speed once more
    const f64 gap = 1 - came / rate; if ((starting || probing) && (blind || (behind && !queue && lost < gap * .5 && waits < gap * (now - turn_at - lap) * .4)) && ++blinds < 3) return turn(now);
    blinds = 0;
    auto full = [&](f32 c, bool sure = true) { top = std::max(c, SLOWEST); known = known || sure || !junk; starting = false; probing = 0; rate = std::min((f32)HAUL_PACE, top) * share(); hold = now + std::min(.5, waits * 1.2); probe_at = now + (sure ? probe_gap : 0); turn(std::max(now, hold)); };
    if (starting) {
        if (behind || queue) return full(came, false);
        if (rate >= (f32)HAUL_PACE * .99f) return full((f32)HAUL_PACE);
        rate = std::min((f32)HAUL_PACE, std::max(rate, came) * 2); return turn(now);
    }
    if (probing) {                                          // a moment at a higher speed: does more arrive?
        if (came > top * 1.05f) { top = std::min((f32)HAUL_PACE, came); if (!behind && top < (f32)HAUL_PACE * .98f) { probing++; rate = std::min((f32)HAUL_PACE, top * 1.5f); return turn(now); } probe_gap = 1.5; } else probe_gap = std::min(8., probe_gap * 1.5);
        return full(top);
    }
    if (came < rate * .8f || t_low > .015 + lap * .25 || lost > .2f) { if (++weak >= 2) { weak = 0; return full(std::clamp(came / share(), top * .6f, top)); } } else weak = 0;               // the line has become slower, or somebody else needs it: two turns in a row, one alone is only a hiccup
    rate = std::min((f32)HAUL_PACE, top) * share(); if (now >= probe_at) { probing = 1; rate = std::min((f32)HAUL_PACE, top * (crowded ? 1.1f : 1.25f)); }
    turn(now);
}
size_t HaulIn::ask(f64 now, HaulSink* sink, u8* o) {
    if (junk && (now >= junk_until || known)) { if (!known) { known = true; top = std::max({top, pace_seen, SLOWEST}); rate = std::min((f32)HAUL_PACE, top) * share(); } junk = false; for (Air& a : air) if (!a.done) { a.done = true; flying--; } }
    sweep(now); while (next < pieces && mark[next] != WANTED) next++;           // over whatever need not travel
    silence(now); if (!more()) return 0;
    steer(now); if (hold > now) return 0;
    const f64 pieces_ahead = rate * (lap + AHEAD) / PIECE + 4; i64 can = (i64)pieces_ahead - flying; if (!junk) can = std::min<i64>(can, sink ? (i64)sink->room() - flying : 0);
    if (can < 1 || (can < 12 && now - said_at < .008)) return 0;            // not a question for every single piece
    can = std::min<i64>(can, 2048); said_at = now; if (!++question) question = 1;
    questions[question % questions.size()] = {question, now}; const u32 speed = (u32)std::min<f64>(HAUL_PACE, rate * 1.02 + 1000); const u8 far = junk || looking ? 255 : (u8)percent();
    o[0] = HAUL_ASK; o[1] = far; std::memcpy(o + 2, &question, 2); std::memcpy(o + 4, &speed, 4); u8 count = 0; size_t at = ASK_HEAD; u8 l_file = 0; u32 l_first = 0; u16 l_n = 0;
    auto put = [&] { if (!l_n) return; o[at] = l_file; std::memcpy(o + at + 1, &l_first, 4); std::memcpy(o + at + 5, &l_n, 2); at += 7; count++; l_n = 0; };
    size_t f = 0; while (can > 0 && count < 150) {
        u32 id; if (junk) id = JUNK | junk_next++; else if (!again.empty()) { id = again.front(); again.pop_front(); if (mark[id] != WANTED) continue; } else { while (next < pieces && mark[next] != WANTED) next++; if (next >= pieces) break; id = next++; }
        u8 file = JUNK_FILE; u32 piece = id & ~JUNK; if (!junk) { while (f + 1 < files.size() && id >= first[f + 1]) f++; while (id < first[f]) f--; file = (u8)files[f].index; piece = id - first[f]; mark[id] = AIR; asked[id] = air_from + (u32)air.size(); }
        if (l_n && (file != l_file || piece != l_first + l_n || l_n == 65535)) put();
        if (!l_n) { l_file = file; l_first = piece; }
        l_n++; air.push_back({id, now, false, question}); flying++; can--;
    }
    put(); o[8] = count; return count ? at : 0;
}
f64 HaulIn::wake_at(f64 now) const { if (!more() && !flying) return now + 1; return hold > now ? std::min(hold, now + .02) : now + .003; }
} // namespace bf::net
