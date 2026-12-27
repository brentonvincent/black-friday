// Black Friday - the world as whole numbers: packing and unpacking, the difference between two states, and every small message. How a match is run
// with these parts is in replication_match.cpp. Everything that is read here came over the internet: nothing is believed before it was checked.
#include "game/replication.h"
#include "game/replication_rows.h"
namespace bf {
using namespace rep;

// ---- bits ----
void BitOut::put(u32 v, int n) { if (n < 32) v &= (1u << n) - 1; acc |= (u64)v << held; held += n; while (held >= 8) { to.push_back((u8)acc); acc >>= 8; held -= 8; } }
void BitOut::end() { if (held > 0) to.push_back((u8)acc); acc = 0; held = 0; }
u32 BitIn::get(int n) {
    if (n <= 0) return 0;
    if (at + (size_t)n > bits) { ok = false; at = bits; return 0; }
    u64 v = 0; const size_t first = at >> 3, last = (at + (size_t)n - 1) >> 3; for (size_t i = first; i <= last; i++) v |= (u64)p[i] << (8 * (i - first));
    v >>= at & 7; at += (size_t)n; return (u32)(n < 32 ? v & ((1ull << n) - 1) : v);
}

// ---- one value ----
// Most values move a little: a short form for small steps, a longer one, and the full number. A step of zero never happens here, only changed columns are written.
struct BitCount { u32 bits = 0; void put(u32, int n) { bits += (u32)n; } bool flag(bool b) { bits++; return b; } };
static u32 fold(i64 d) { return (u32)(d > 0 ? 2 * d - 1 : -2 * d) - 1; }                    // 1 -1 2 -2 ... -> 0 1 2 3 ...
static i64 unfold(u32 u) { const i64 k = (i64)u + 1; return k & 1 ? (k + 1) / 2 : -(k / 2); }
static i64 step_of(const Col& c, i32 is, i32 was) {
    if (c.type == RING) { const i32 size = 1 << c.n; i32 d = (is - was) & (size - 1); return d > size / 2 ? d - size : d; }
    return c.type == CLOCK ? (i64)(i32)((u32)is - (u32)was) : (i64)is - was;
}
template <class Out> static void put_value(Out& o, const Col& c, i32 is, i32 was, u32 tick) {
    if (c.type == BIT) return;                                                              // it changed, so now it is the other one
    if (c.type == RAW) { o.put((u32)is, c.n); return; }
    if (const u32 u = fold(step_of(c, is, was)); u < (1u << c.a)) { o.put(0, 1); o.put(u, c.a); return; } else if (c.type != CLOCK && u < (1u << c.b)) { o.put(1, 2); o.put(u, c.b); return; }
    if (c.type == CLOCK) { const i64 half = 1ll << (c.b - 1), d = (i64)(i32)((u32)is - tick); if (!is || (d > -half && d < half)) { o.put(1, 2); o.put(is ? (u32)(d + half) : 0u, c.b); return; } }    // timers: so many ticks from now, 0 = off
    o.put(3, 2); o.put((u32)is, c.n);
}
static bool get_value(BitIn& in, const Col& c, i32 was, u32 tick, i32& out) {
    if (c.type == BIT) { out = !was; return in.ok; }
    if (c.type == RAW) { const u32 v = in.get(c.n); out = (i32)v; return in.ok && v <= c.max; }
    i64 v;
    if (!in.flag()) v = was + unfold(in.get(c.a)); else if (!in.flag()) { const u32 u = in.get(c.b); v = c.type != CLOCK ? was + unfold(u) : u ? (i64)(i32)(tick + u - (1u << (c.b - 1))) : 0; } else { const u32 raw = in.get(c.n); v = c.type == NUM && c.n < 32 ? (i32)(raw << (32 - c.n)) >> (32 - c.n) : (i32)raw; }
    if (c.type == RING) v &= (1 << c.n) - 1; else if (c.type == CLOCK) v = (i32)(u32)v; else if (const i64 lim = (i64)1 << (c.n - 1); v < -lim || v >= lim) return false;
    out = (i32)v; return in.ok;
}
static bool differs(const Col& c, i32 is, i32 was) { return is != was && !(c.slack && is && was && std::llabs(step_of(c, is, was)) <= c.slack); }

// ---- one row ----
template <class Out> static void put_row(Out& o, const Kind& k, const i32* is, const i32* was, u32 tick) {
    for (int g = 0; g < k.groups; g++) {
        bool any = false; for (int i = 0; i < k.n; i++) any |= k.cols[i].group == g && is[i] != was[i];
        if (k.groups > 1 && !o.flag(any)) continue;
        for (int i = 0; i < k.n; i++) if (k.cols[i].group == g && o.flag(is[i] != was[i])) put_value(o, k.cols[i], is[i], was[i], tick);
    }
}
static bool get_row(BitIn& in, const Kind& k, i32* v, u32 tick) {
    for (int g = 0; g < k.groups; g++) {
        if (k.groups > 1 && !in.flag()) continue;
        for (int i = 0; i < k.n; i++) if (k.cols[i].group == g && in.flag() && !get_value(in, k.cols[i], v[i], tick, v[i])) return false;
    }
    return in.ok;
}
// Which rows: a bit per row, but blocks of eight in which nothing happened cost a single bit.
template <class Out, class F> static void put_set(Out& o, int count, F&& in_set) {
    bool any = false; for (int i = 0; i < count && !any; i++) any = in_set(i);
    if (!o.flag(any)) return;
    for (int b = 0; b < count; b += 8) { const int e = std::min(b + 8, count); if (count > 8) { bool some = false; for (int i = b; i < e; i++) some |= in_set(i); if (!o.flag(some)) continue; } for (int i = b; i < e; i++) o.flag(in_set(i)); }
}
template <class F> static bool get_set(BitIn& in, int count, F&& each) {
    if (!in.flag()) return in.ok;
    for (int b = 0; b < count; b += 8) { const int e = std::min(b + 8, count); if (count > 8 && !in.flag()) continue; for (int i = b; i < e; i++) if (in.flag() && !each(i)) return false; }
    return in.ok;
}

// ---- the whole state ----
const i32* WorldState::row(RowKind k, int i) const { const Kind& q = KINDS[k]; return &v[(size_t)(q.at + i * q.n)]; }
u32 WorldState::age_of(RowKind k, int i) const { return as_of[(size_t)(KINDS[k].first + i)]; }
static u16 check_of(const WorldState& s) { u64 h = 0xcbf29ce484222325ull ^ s.tick ^ (u64)s.seq << 32; for (const i32 x : s.v) { h = (h ^ (u32)x) * 0x9E3779B97F4A7C15ull; h ^= h >> 29; } return (u16)(h ^ (h >> 16) ^ (h >> 32) ^ (h >> 48)); }    // both sides must arrive at the same state; if a mistake ever creeps in, it is noticed at once
enum How : u8 { SAME, UPDATE, GONE, FRESH, LEFT };                                           // LEFT: changed, but there was no room for it this time
static How compare(const Kind& k, const i32* is, const i32* was) {
    if (k.exists >= 0) { const bool a = is[k.exists], b = was[k.exists]; if (!a) return b ? GONE : SAME; if (!b || (k.id >= 0 && is[k.id] != was[k.id])) return FRESH; }
    for (int i = 0; i < k.n; i++) if (differs(k.cols[i], is[i], was[i])) return UPDATE;
    return SAME;
}
static const std::array<i32, MAX_COLS> NOTHING{};
static void take_row(const Kind& k, const i32* is, i32* v, How how) {                       // v: the older row, becomes the newer one. Columns that differ too little keep the older value
    if (how == GONE) { std::fill_n(v, k.n, 0); return; } if (how == FRESH) { std::copy_n(is, k.n, v); return; }
    if (how == UPDATE) for (int i = 0; i < k.n; i++) if (differs(k.cols[i], is[i], v[i])) v[i] = is[i];
}

void SnapSender::reset() { *this = SnapSender{}; }
const WorldState* SnapSender::sent(u16 seq) const { return ring.empty() || ring[seq % KEEP].seq != seq || ring[seq % KEEP].v.empty() ? nullptr : &ring[seq % KEEP]; }
void SnapSender::ack(u16 seq) {
    if ((u16)(next - seq) == 0 || (u16)(next - seq) >= KEEP || !sent(seq)) return;          // never sent, or long forgotten
    if (!have || (i16)(seq - known) > 0) { known = seq; have = true; full_wait = .3f; }
}
// How much a row matters to this player right now. Rows that had to wait gain weight, so everybody's turn comes.
static f32 weight(RowKind kind, How how, const i32* is, const i32* was, vec3 eye, vec3 look) {
    const i32* r = how == GONE ? was : is; f32 k = 1; int x = -1, z = -1;
    switch (kind) {
    case RK_ENEMY: x = E_X; z = E_Z; if (how == FRESH || is[E_STATE] != was[E_STATE]) k = 3; else if (is[E_HIT] != was[E_HIT] || is[E_SHOTS] != was[E_SHOTS]) k = 1.5f; break;
    case RK_SHOT: x = S_X; z = S_Z; k = how == UPDATE ? 1.4f : 4; break; case RK_CART: x = C_X; z = C_Z; k = .6f; break; case RK_PLACED: x = M_X; z = M_Z; k = .8f; break; case RK_PICKUP: x = K_X; z = K_Z; k = .5f; break; case RK_SMOKE: k = 3; break; default: return .4f;
    }
    if (how == GONE) k *= 2.f;
    if (x < 0) return k;
    const vec3 d{r[x] / POS - eye.x, 0, r[z] / POS - eye.z}; const f32 far = length(d); return k * (far > 3.f && dot(d, look) < .3f * far ? .6f : 1.f) * 12.f / (6.f + far);
}
bool SnapSender::write(const WorldState& now, vec3 eye, vec3 look, size_t budget, f64 time, ByteWriter& w) {
    if (ring.empty()) { ring.resize(KEEP); waiting.assign(ROWS, 0); chosen.assign(ROWS, SAME); }
    const WorldState* base = have && (u16)(next - known) < KEEP - 2 && now.tick - ring[known % KEEP].tick < 4096 ? &ring[known % KEEP] : nullptr;
    if (!base) { have = false; if (time - full_at < full_wait) return false; full_wait = full_at < -1e29 ? .3f : std::min(full_wait * 2.f, 2.f); full_at = time; }    // the first state is big: give it time to arrive before trying again
    WorldState& out = ring[next % KEEP]; if (base) out = *base; else { out.v.assign(VALUES, 0); out.as_of.assign(ROWS, now.tick); } out.seq = next; out.tick = now.tick;

    // ---- what is different, and what of it fits
    picks.clear(); u32 used = 80; const u32 limit = base ? (u32)budget * 8 : ~0u; std::fill(chosen.begin(), chosen.end(), (u8)SAME); size_t optional = 0;
    for (int k = 0; k < RK_COUNT; k++) for (int i = 0; i < KINDS[k].count; i++) {
        const Kind& q = KINDS[k]; const int row = q.first + i; const i32 *is = &now.v[(size_t)(q.at + i * q.n)]; i32* v = &out.v[(size_t)(q.at + i * q.n)]; const How how = compare(q, is, v);
        if (how == SAME) { waiting[(size_t)row] = 0; out.as_of[(size_t)row] = now.tick; continue; }
        BitCount c; if (how == GONE) c.bits = 2; else { std::array<i32, MAX_COLS> to; std::copy_n(v, q.n, to.data()); take_row(q, is, to.data(), how); put_row(c, q, to.data(), how == FRESH ? NOTHING.data() : v, now.tick); c.bits += 2; }
        const bool must = k <= RK_CALLIN; if (must || !base) used += c.bits; else optional += c.bits;
        chosen[(size_t)row] = how; picks.push_back({(u16)row, (u8)k, (u8)how, (u16)std::min<u32>(c.bits, 65535), must || !base ? 1e9f : weight((RowKind)k, how, is, v, eye, look) * (1.f + waiting[(size_t)row])});
    }
    // Saying which rows are in it, and which have to wait, takes room as well.
    const auto marks = [&] { BitCount c; for (int k = 0; k < RK_COUNT; k++) for (const bool wait : {false, true}) put_set(c, KINDS[k].count, [&](int i) { const u8 h = chosen[(size_t)(KINDS[k].first + i)]; return h != SAME && (h == LEFT) == wait; }); return c.bits; };
    const bool tight = base && used + optional + marks() > limit; if (tight) std::sort(picks.begin(), picks.end(), [](const Pick& a, const Pick& b) { return a.score != b.score ? a.score > b.score : a.row < b.row; });
    u32 left = 0; for (const Pick& p : picks) { chosen[p.row] = p.how; if (tight && p.score < 1e9f) { if (used + p.bits > limit) { chosen[p.row] = LEFT; left++; } else used += p.bits; } }
    if (tight) for (size_t n = picks.size(); n--;) {                                        // what is still too much with the marks waits too, the least important first
        if (used + marks() <= limit) break;
        while (n && (chosen[picks[n].row] == LEFT || picks[n].score >= 1e9f)) n--;
        if (chosen[picks[n].row] == LEFT || picks[n].score >= 1e9f) break;
        chosen[picks[n].row] = LEFT; left++; used -= picks[n].bits;
    }
    for (const Pick& p : picks) {
        const Kind& q = KINDS[p.kind]; const int i = p.row - q.first; if (chosen[p.row] == LEFT) { waiting[p.row]++; continue; }
        take_row(q, &now.v[(size_t)(q.at + i * q.n)], &out.v[(size_t)(q.at + i * q.n)], (How)p.how); out.as_of[p.row] = now.tick; waiting[p.row] = 0; kind_bits[p.kind] += p.bits;
    }
    // ---- write it
    const size_t start = w.buf.size(); BitOut o(w.buf); o.put(next, 16); if (o.flag(base)) { o.put((u16)(next - known), 6); o.put(now.tick - base->tick, 12); } else o.put(now.tick, 32); o.put(check_of(out), 16); o.flag(left > 0);
    for (int k = 0; k < RK_COUNT; k++) {
        const Kind& q = KINDS[k]; const auto how = [&](int i) { return (How)chosen[(size_t)(q.first + i)]; };
        put_set(o, q.count, [&](int i) { return how(i) != SAME && (u8)how(i) != LEFT; });
        for (int i = 0; i < q.count; i++) if (const How h = how(i); h != SAME && (u8)h != LEFT) {
            const size_t at = (size_t)(q.at + i * q.n); if (q.exists >= 0 && o.flag(h != UPDATE)) o.flag(h == FRESH);
            if (h != GONE) put_row(o, q, &out.v[at], h == FRESH || !base ? NOTHING.data() : &base->v[at], now.tick);
        }
        if (left) put_set(o, q.count, [&](int i) { return (u8)how(i) == LEFT; });
    }
    o.end(); const u32 size = (u32)(w.buf.size() - start); stats.count++; stats.full += !base; stats.partial += left > 0; stats.left_out += left; stats.bytes += size; if (base) stats.largest = std::max(stats.largest, size); next++; return true;
}

void SnapReceiver::reset() { *this = SnapReceiver{}; }
bool SnapReceiver::read(ByteReader& r) {
    if (ring.empty()) ring.resize(KEEP);
    BitIn in(r.p + r.at, r.left()); const u16 seq = (u16)in.get(16); const WorldState* base = nullptr; u32 tick;
    if (in.flag()) {
        const u16 back = (u16)in.get(6); if (!in.ok || !back) { broken++; return false; }
        const WorldState& b = ring[(u16)(seq - back) % KEEP]; if (b.v.empty() || b.seq != (u16)(seq - back)) { unknown_base++; return false; } base = &b; tick = b.tick + in.get(12);
    } else tick = in.get(32);
    if (!in.ok) { broken++; return false; }
    if (have && (i16)(seq - top) <= -(KEEP - 4) && base) return true;                       // much too late to be of any use
    if (const WorldState& there = ring[seq % KEEP]; base && !there.v.empty() && there.seq == seq) return true;                                                     // a repeat
    if (base) work = *base; else { work.v.assign(VALUES, 0); work.as_of.assign(ROWS, tick); }
    work.seq = seq; work.tick = tick; const u16 check = (u16)in.get(16); const bool some_left = in.flag(); if (base) for (u32& a : work.as_of) a = tick;
    std::array<u8, 128> marks; bool ok = in.ok;
    for (int k = 0; k < RK_COUNT && ok; k++) {
        const Kind& q = KINDS[k]; marks.fill(0); static_assert(MAX_ROWS <= 128);
        ok = get_set(in, q.count, [&](int i) { marks[(size_t)i] = 1; return true; });
        for (int i = 0; i < q.count && ok; i++) if (marks[(size_t)i]) {
            i32* v = &work.v[(size_t)(q.at + i * q.n)]; const bool special = q.exists >= 0 && in.flag(), fresh = special && in.flag(); if (special) std::fill_n(v, q.n, 0);
            if (!special || fresh) ok = get_row(in, q, v, tick) && (q.exists < 0 || v[q.exists]);
        }
        if (some_left && ok) ok = get_set(in, q.count, [&](int i) { const size_t row = (size_t)(q.first + i); work.as_of[row] = base ? base->as_of[row] : tick; return !marks[(size_t)i]; });
    }
    if (!ok || !in.ok || check_of(work) != check) { broken++; return false; }
    if (!base && have && (i16)(seq - top) < 0 && (u16)(top - seq) < KEEP) { r.at += in.bytes_used(); return true; }                                               // an old first state that was overtaken
    if (!base && have && (u16)(seq - top) >= KEEP) for (WorldState& s : ring) s.v.clear();  // a new beginning
    std::swap(ring[seq % KEEP], work); if (!have || (i16)(seq - top) > 0 || !base) top = seq; have = true; taken++; r.at += in.bytes_used(); return true;
}
// Rows that had to wait carry older values than others, so each row is looked up by its own age. From the newest state backwards; it ends as soon as nothing older can be better.
const i32* SnapReceiver::known(RowKind k, int i, f64 tick, u32* as_of) const {
    const WorldState *best = nullptr, *early = nullptr; u32 when = 0, first = ~0u;
    if (have) for (u16 back = 0; back < KEEP; back++) {
        const u16 seq = (u16)(top - back); const WorldState& s = ring[seq % KEEP]; if (s.v.empty() || s.seq != seq) continue;
        if (best && when >= s.tick) break;
        const u32 a = s.age_of(k, i); if ((f64)a > tick) { if (a < first) { first = a; early = &s; } } else if (!best || a > when) { best = &s; when = a; }
    }
    if (!best) { best = early; when = first; }
    if (as_of) *as_of = when;
    return best ? best->row(k, i) : nullptr;
}
const i32* SnapReceiver::next_known(RowKind k, int i, u32 after, u32* as_of) const {
    const WorldState* best = nullptr; u32 when = ~0u;
    if (have) for (u16 back = 0; back < KEEP; back++) { const u16 seq = (u16)(top - back); const WorldState& s = ring[seq % KEEP]; if (s.v.empty() || s.seq != seq) continue; if (s.tick <= after) break; if (const u32 a = s.age_of(k, i); a > after && a < when) { best = &s; when = a; } }
    if (as_of) *as_of = when;
    return best ? best->row(k, i) : nullptr;
}

u32 rep_layout() {
    u32 h = 2166136261u; auto mix = [&](u64 v) { for (int i = 0; i < 8; i++) { h ^= (u8)(v >> (8 * i)); h *= 16777619u; } }; auto real = [&](f32 f) { u32 u; std::memcpy(&u, &f, 4); mix(u); };
    for (const Kind& k : KINDS) { mix((u64)k.count << 32 | (u32)k.n); for (int i = 0; i < k.n; i++) { const Col& c = k.cols[i]; mix(c.type | c.group << 8 | c.a << 16 | (u32)c.b << 24); mix((u64)c.n << 40 | (u64)c.slack << 32 | c.max); } }
    mix((u64)LAST_EVENT); mix((u64)LAST_REQUEST); mix(4);                                  // 4: raise it whenever the messages change in a way that the tables above do not show (2: the check sum counts the number of the snapshot too; 3: a guest can ask for another name; 4: the welcome names the map)
    for (const WeaponDef& d : WEAPONS) { mix(fnv1a(d.name)); for (f32 f : {d.damage, d.headshot, d.rpm, d.reload_s, d.reload_empty_s, d.range_near, d.range_far, d.falloff, d.penetration, d.projectile_speed}) real(f); mix((u64)d.mag << 32 | (u32)d.reserve); mix((u64)d.pellets << 32 | (u32)d.burst); }
    for (const EnemyDef& d : ENEMIES) { mix(fnv1a(d.name)); for (f32 f : {d.hp, d.armor, d.radius, d.height}) real(f); }
    return h;
}

// ================================================================ small messages ================================================================
static u16 half_of(f32 v) {
    if (!(v == v)) return 0;
    v = clampf(v, -65000.f, 65000.f); const u16 sign = v < 0 ? 0x8000 : 0; v = std::fabs(v); if (v < 6.2e-5f) return (u16)(sign | (u16)std::lround(v * 16777216.f));
    int e; const f32 m = std::frexp(v, &e); i32 q = (i32)std::lround(m * 2048.f); if (q == 2048) { q = 1024; e++; } return (u16)(sign | (u16)(((e + 14) << 10) + (q - 1024)));
}
static f32 from_half(u16 h) { const int e = h >> 10 & 31, m = h & 1023; const f32 v = e == 0 ? std::ldexp((f32)m, -24) : e == 31 ? 0.f : std::ldexp((f32)(1024 + m), e - 25); return h & 0x8000 ? -v : v; }
static void put_pos(BitOut& o, vec3 p) { for (int i = 0; i < 3; i++) o.put((u32)whole(p[i], POS, POS_BITS), POS_BITS); }
static vec3 get_pos(BitIn& in) { vec3 p; for (int i = 0; i < 3; i++) p[i] = (f32)((i32)(in.get(POS_BITS) << (32 - POS_BITS)) >> (32 - POS_BITS)) / POS; return p; }
static void put_dir(BitOut& o, vec3 d) { if (o.flag(length2(d) > 1e-8f && std::isfinite(length2(d)))) o.put((u32)dir_code(d, 11), 22); }
static vec3 get_dir(BitIn& in) { return in.flag() ? dir_from((i32)in.get(22), 11) : vec3{}; }
static void put_small(BitOut& o, i32 v) { if (v >= -1 && v < 7) { o.put(0, 1); o.put((u32)(v + 1), 3); } else if (v >= 0 && v < 256) { o.put(1, 2); o.put((u32)v, 8); } else { o.put(3, 2); o.put((u32)v, 16); } }
static i16 get_small(BitIn& in) { return !in.flag() ? (i16)((i32)in.get(3) - 1) : !in.flag() ? (i16)in.get(8) : (i16)in.get(16); }
static void put_int(BitOut& o, u32 raw) { const u32 v = raw << 1 ^ (u32)((i32)raw >> 31); if (!v) o.put(0, 2); else if (v < 32) { o.put(1, 2); o.put(v, 5); } else if (v < 4096) { o.put(2, 2); o.put(v, 12); } else { o.put(3, 2); o.put(v, 32); } }
static u32 get_int(BitIn& in) { const u32 k = in.get(2), v = k == 0 ? 0 : in.get(k == 1 ? 5 : k == 2 ? 12 : 32); return v >> 1 ^ (0u - (v & 1)); }
template <class E> static void put_enum(BitOut& o, E v, int last) { o.put((u32)std::min((int)v, last), bits_for((u32)last)); }
template <class E> static bool get_enum(BitIn& in, E& v, int last) { const u32 k = in.get(bits_for((u32)last)); if (!in.ok || k > (u32)last) return in.ok = false; v = (E)k; return true; }

// ---- events ----
int rep_event_count() { return LAST_EVENT + 1; }
bool event_matters(const SimEvent& e) {
    switch (e.type) {
    case Ev::PlayerShot: case Ev::EnemyShot: case Ev::Impact: case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: case Ev::Reload: case Ev::Melee: case Ev::Throw: case Ev::Bounce: case Ev::LightPop: case Ev::CartHit:
    case Ev::DogBark: case Ev::Footstep: case Ev::Land: case Ev::Slide: case Ev::EnemyVoice: case Ev::Lightning: case Ev::DryFire: case Ev::ShieldBlock: return false;
    default: return true;
    }
}
bool event_from_guest(const SimEvent& e, int pid) {
    switch (e.type) {
    case Ev::PlayerShot: case Ev::Impact: case Ev::GlassBreak: case Ev::DryFire: case Ev::Reload: case Ev::Melee: case Ev::Throw: case Ev::Footstep: case Ev::Land: case Ev::Slide: return e.a == pid;
    case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: return e.c == (u32)pid;
    default: return false;
    }
}
bool event_at_once(const SimEvent& e, int me) {
    switch (e.type) {
    case Ev::Money: case Ev::PickupTaken: case Ev::Purchase: case Ev::Denied: case Ev::Sold: case Ev::Tuned: case Ev::ClawResult: case Ev::VendorUse: case Ev::Drink: case Ev::Medkit: case Ev::CallinStart: case Ev::CartGrab: case Ev::Kill: case Ev::Ping: case Ev::Vote: case Ev::RoboBoot: return e.a == me;
    case Ev::CircuitOn: return e.b == me; case Ev::DoorOpen: return true; case Ev::Explosion: case Ev::ClaymoreBoom: return e.a == me; case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: return e.c == (u32)me;       // doors: Sim::doors changes at once as well
    default: return false;
    }
}
// Numbers in an event are used as places in tables by whoever draws and plays it, so each must be inside.
static bool event_ok(const SimEvent& e) {
    constexpr int P = SIM_PLAYERS - 1, GUN = (int)WeaponId::COUNT - 1; const int a = e.a, b = e.b; const u32 c = e.c; auto in = [](int v, int lo, int hi) { return v >= lo && v <= hi; };
    const bool who = in(a, 0, P), any = in(a, -1, P), gun_b = in(b, 0, GUN), gun_c = c <= (u32)GUN, ground = c < (u32)Surface::COUNT, hitter = c <= (u32)P || c == NOBODY;
    switch (e.type) {
    case Ev::None: return false;
    case Ev::PlayerShot: case Ev::DryFire: case Ev::Sold: case Ev::Tuned: case Ev::ClawResult: return who && gun_b; case Ev::EnemyShot: return gun_b;
    case Ev::Impact: return any && ground; case Ev::GlassBreak: return any && c < 1u << 20; case Ev::Reload: return who && in(b, 0, 4) && gun_c; case Ev::Melee: return who && in(b, 0, 2); case Ev::Throw: return any && in(b, 0, last_of<ProjKind>()); case Ev::Bounce: return in(b, 0, last_of<ProjKind>()) && ground;
    case Ev::Explosion: return any && c <= (u32)last_of<Boom>(); case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: return in(b, 0, last_of<HitPart>()) && hitter;
    case Ev::Kill: return any && (c & 255) < (u32)EnemyType::COUNT && (c >> 8 & 255) <= (u32)last_of<HitPart>() && (c >> 16) <= (u32)GUN;
    case Ev::PlayerHurt: case Ev::PlateBreak: case Ev::PlayerDown: case Ev::PlayerDead: case Ev::PlayerSpawn: case Ev::Slide: case Ev::Drink: case Ev::Medkit: case Ev::Ping: case Ev::Vote: return who; case Ev::PlayerRevived: return who && in(b, -1, P); case Ev::VehicleDown: return in(b, 0, (int)EnemyType::COUNT - 1); case Ev::Tracked: return in(b, 0, P); case Ev::ShieldBreak: return who; case Ev::ShieldBlock: return who && c <= 100;
    case Ev::Footstep: case Ev::Land: return who && ground; case Ev::Money: return who && in(b, 0, last_of<Pay>()); case Ev::PickupTaken: return who && in(b, 0, last_of<PickupKind>()); case Ev::Purchase: return who && in(b, 0, last_of<ItemKind>()); case Ev::Denied: return who && in(b, 0, (int)Deny::COUNT - 1); case Ev::VendorUse: return who && in(b, 0, KINDS[RK_INTERACT].count - 1);
    case Ev::Announce: return c < (u32)Line::COUNT; case Ev::FlashSale: case Ev::CarAlarm: return any; case Ev::EnemyVoice: return in(b, 0, last_of<Voice>()); case Ev::DogBite: return in(b, -1, P);
    case Ev::CircuitFailing: case Ev::CircuitOff: return in(a, 0, CIRCUITS - 1); case Ev::CircuitOn: return in(a, 0, CIRCUITS - 1) && in(b, -1, P); case Ev::SaboteurSpotted: return in(b, -1, CIRCUITS - 1); case Ev::LightPop: return in(a, 0, (int)Zone::COUNT - 1); case Ev::SkylightBreak: return in(a, 0, 255); case Ev::DoorOpen: return in(a, 0, MAX_DOORS - 1);
    case Ev::CallinStart: return who && in(b, 0, (int)CallinId::COUNT - 1); case Ev::MortarFall: return any && in(b, 0, last_of<ProjKind>()); case Ev::RoboBoot: return who; case Ev::CartGrab: return who && in(b, 0, MAX_CARTS - 1); case Ev::CartHit: return any && in(b, 0, MAX_CARTS - 1); case Ev::ClaymoreArm: case Ev::ClaymoreBoom: return any && in(b, -1, MAX_CARTS - 1);
    default: return true;                                                                   // waves, weather, ropes: nothing in them points into a table
    }
}
namespace rep {
void event_put(BitOut& o, const SimEvent& e) { put_enum(o, e.type, LAST_EVENT); put_small(o, e.a); put_small(o, e.b); put_int(o, e.c); if (o.flag(length2(e.pos) > 0)) put_pos(o, e.pos); put_dir(o, e.dir); if (o.flag(e.f != 0)) o.put(half_of(e.f), 16); }
bool event_get(BitIn& in, SimEvent& e) { e = SimEvent{}; if (!get_enum(in, e.type, LAST_EVENT)) return false; e.a = get_small(in); e.b = get_small(in); e.c = get_int(in); if (in.flag()) e.pos = get_pos(in); e.dir = get_dir(in); if (in.flag()) e.f = from_half((u16)in.get(16)); return in.ok && event_ok(e); }
}
void events_write(std::span<const SimEvent> e, ByteWriter& w) { const size_t n = std::min<size_t>(e.size(), 65535); w.u16_((u16)n); BitOut o(w.buf); for (size_t i = 0; i < n; i++) event_put(o, e[i]); o.end(); }
bool events_read(std::vector<SimEvent>& e, ByteReader& r) { const u16 n = r.u16_(); if (!r.ok || (size_t)n * 17 > r.left() * 8 + 16) return r.ok = false; BitIn in(r.p + r.at, r.left()); const size_t before = e.size(); for (u16 i = 0; i < n; i++) { SimEvent q; if (!event_get(in, q)) { e.resize(before); return r.ok = false; } e.push_back(q); } r.at += in.bytes_used(); return true; }
void happened_write(std::span<const Happened> e, ByteWriter& w) {                              // each with how long ago it was, in ticks
    const size_t n = std::min<size_t>(e.size(), 255); u32 newest = 0; for (size_t i = 0; i < n; i++) newest = std::max(newest, e[i].tick);
    w.u32_(newest); w.u8_((u8)n); BitOut o(w.buf); for (size_t i = 0; i < n; i++) { const u32 ago = std::min(newest - e[i].tick, 255u); if (o.flag(ago > 3)) o.put(ago, 8); else o.put(ago, 2); event_put(o, e[i].e); } o.end();
}
bool happened_read(std::vector<Happened>& e, ByteReader& r) {
    const u32 newest = r.u32_(); const u8 n = r.u8_(); if (!r.ok) return false;
    BitIn in(r.p + r.at, r.left()); const size_t before = e.size(); for (u8 i = 0; i < n; i++) { Happened h; h.tick = newest - in.get(in.flag() ? 8 : 2); if (!event_get(in, h.e)) { e.resize(before); return r.ok = false; } e.push_back(h); } r.at += in.bytes_used(); return true;
}

// ---- hits ----
void claims_write(std::span<const HitClaim> c, ByteWriter& w) {
    const size_t n = std::min<size_t>(c.size(), 255); w.u8_((u8)n); BitOut o(w.buf);
    for (size_t i = 0; i < n; i++) { const HitClaim& q = c[i]; o.put(q.player, 2); o.put(q.enemy, 16); put_enum(o, q.part, last_of<HitPart>()); put_enum(o, q.weapon, (int)WeaponId::COUNT - 1); o.put(half_of(q.damage), 16); put_pos(o, q.pos); put_dir(o, q.dir); put_enum(o, q.kind, last_of<Hurt>()); }
    o.end();
}
bool claims_read(std::vector<HitClaim>& c, ByteReader& r) {
    const u8 n = r.u8_(); BitIn in(r.p + r.at, r.left()); const size_t before = c.size();
    for (u8 i = 0; i < n && in.ok; i++) { HitClaim q; q.player = (u8)in.get(2); q.enemy = (u16)in.get(16); if (!get_enum(in, q.part, last_of<HitPart>()) || !get_enum(in, q.weapon, (int)WeaponId::COUNT - 1)) break; q.damage = from_half((u16)in.get(16)); q.pos = get_pos(in); q.dir = get_dir(in); if (!get_enum(in, q.kind, last_of<Hurt>()) || !(q.damage >= 0)) { in.ok = false; break; } c.push_back(q); }
    if (!r.ok || !in.ok || c.size() != before + n) { c.resize(before); return r.ok = false; }
    r.at += in.bytes_used(); return true;
}

// ---- requests ----
void request_write(const Request& q, ByteWriter& w) {
    BitOut o(w.buf); put_enum(o, q.kind, LAST_REQUEST); if (o.flag(q.shop || q.item_kind)) { put_enum(o, (ShopKind)q.shop, last_of<ShopKind>()); put_enum(o, (ItemKind)q.item_kind, last_of<ItemKind>()); } o.put(std::min<u32>(q.slot, 2), 2); put_int(o, q.arg); put_small(o, q.target); if (o.flag(length2(q.pos) > 0)) put_pos(o, q.pos); put_dir(o, q.dir); if (o.flag(q.f != 0)) o.put(half_of(q.f), 16); o.end();
}
bool request_read(Request& q, ByteReader& r) {
    q = Request{}; BitIn in(r.p + r.at, r.left()); ShopKind shop{}; ItemKind item{}; if (!get_enum(in, q.kind, LAST_REQUEST)) return r.ok = false;
    if (in.flag()) { if (!get_enum(in, shop, last_of<ShopKind>()) || !get_enum(in, item, last_of<ItemKind>())) return r.ok = false; q.shop = (u8)shop; q.item_kind = (u8)item; }
    q.slot = (u8)in.get(2); const u32 arg = get_int(in); q.arg = (u16)arg; q.target = get_small(in); if (in.flag()) q.pos = get_pos(in); q.dir = get_dir(in); if (in.flag()) q.f = from_half((u16)in.get(16));
    if (!in.ok || arg > 65535 || q.slot > 2 || q.kind == Request::None) return r.ok = false;
    r.at += in.bytes_used(); return true;
}

// ---- a player's report about himself ----
void player_state_write(const Player& p, ByteWriter& w) {
    BitOut o(w.buf); auto num = [&](f32 v, f32 scale, int n) { o.put((u32)whole(v, scale, n), n); }; auto part = [&](f32 v, int n) { o.put((u32)std::lround(sat(v) * (f32)((1 << n) - 1)), n); }; auto time = [&](f32 v, int n) { o.put((u32)std::clamp((i32)std::lround(clampf(v, 0, 1000) * 100.f), 0, (1 << n) - 1), n); };
    for (int i = 0; i < 3; i++) num(p.body.pos[i], 256, 18);
    if (o.flag(length2(p.body.vel) > 1e-6f)) for (int i = 0; i < 3; i++) num(p.body.vel[i], 48, 12);
    o.put((u32)turn(p.yaw, 13), 13); num(p.pitch, 1200, 13); time(p.eye, 8); put_enum(o, p.stance, last_of<Stance>()); o.flag(p.body.grounded); put_enum(o, p.body.ground, (int)Surface::COUNT - 1); num(p.lean, 31, 6); part(p.ads, 6); o.put((u32)turn(p.step_phase * PI, 8), 8);
    if (put_enum(o, p.act, last_of<Act>()); p.act != Act::None) { time(p.act_t, 11); time(p.act_len, 11); }
    o.put(p.shot_seq, 16); o.put(p.cur, 1); o.flag(p.chambered); if (o.flag(p.spin > 0)) part(p.spin, 5); o.flag(p.flashlight); if (o.flag(p.marking)) put_pos(o, p.mark_pos); if (o.flag(p.cook > 0)) time(p.cook, 9);
    if (o.flag(p.recoil_p != 0 || p.recoil_y != 0 || p.bloom > 0)) { num(p.recoil_p, 1024, 11); num(p.recoil_y, 1024, 11); o.put((u32)std::clamp((i32)std::lround(clampf(p.bloom, 0, 100) * 16.f), 0, 255), 8); }
    for (const WeaponSlot& g : p.weapons) { put_enum(o, g.id, (int)WeaponId::COUNT - 1); if (g.id != WeaponId::None) { o.put(std::min<u32>(g.mag, 511), 9); o.put(std::min<u32>(g.reserve, 2047), 11); } }
    if (o.flag(p.stance == Stance::Downed)) { o.put(std::min<u32>(p.backup.mag, 63), 6); o.put(std::min<u32>(p.backup.reserve, 127), 7); }
    if (o.flag(p.reviving >= 0)) { o.put((u32)p.reviving, 2); part(p.revive_t, 7); } if (o.flag(p.use_target >= 0)) { put_small(o, p.use_target); part(p.use_t, 7); }
    o.end();
}
bool player_state_read(Player& p, ByteReader& r) {
    BitIn in(r.p + r.at, r.left()); auto num = [&](f32 scale, int n) { return (f32)((i32)(in.get(n) << (32 - n)) >> (32 - n)) / scale; }; auto part = [&](int n) { return (f32)in.get(n) / (f32)((1 << n) - 1); }; auto time = [&](int n) { return (f32)in.get(n) / 100.f; };
    Player q = p; for (int i = 0; i < 3; i++) q.body.pos[i] = num(256, 18);
    q.body.vel = {}; if (in.flag()) for (int i = 0; i < 3; i++) q.body.vel[i] = num(48, 12);
    q.yaw = unturn((i32)in.get(13), 13); q.pitch = clampf(num(1200, 13), -PI * .5f, PI * .5f); q.eye = time(8); if (!get_enum(in, q.stance, last_of<Stance>())) return r.ok = false; q.body.grounded = in.flag(); if (!get_enum(in, q.body.ground, (int)Surface::COUNT - 1)) return r.ok = false; q.lean = clampf(num(31, 6), -1.f, 1.f); q.ads = part(6); q.step_phase = std::fmod(unturn((i32)in.get(8), 8) / PI + 2.f, 2.f);
    if (!get_enum(in, q.act, last_of<Act>())) return r.ok = false;
    q.act_t = q.act_len = 0; if (q.act != Act::None) { q.act_t = time(11); q.act_len = time(11); }
    q.shot_seq = (u16)in.get(16); q.cur = (u8)in.get(1); q.chambered = in.flag(); q.spin = in.flag() ? part(5) : 0.f; q.flashlight = in.flag(); q.marking = in.flag(); if (q.marking) q.mark_pos = get_pos(in); q.cook = in.flag() ? time(9) : 0.f;
    q.recoil_p = q.recoil_y = q.bloom = 0; if (in.flag()) { q.recoil_p = num(1024, 11); q.recoil_y = num(1024, 11); q.bloom = (f32)in.get(8) / 16.f; }
    for (WeaponSlot& g : q.weapons) { WeaponId id; if (!get_enum(in, id, (int)WeaponId::COUNT - 1)) return r.ok = false; const u8 tier = g.id == id ? g.tier : (u8)0; const u16 attach = g.id == id ? g.attach : (u16)0; g = {id, tier, attach, 0, 0}; if (id != WeaponId::None) { g.mag = (u16)in.get(9); g.reserve = (u16)in.get(11); } }
    if (in.flag()) { q.backup.mag = (u16)in.get(6); q.backup.reserve = (u16)in.get(7); } q.reviving = -1; if (in.flag()) { q.reviving = (i8)in.get(2); q.revive_t = part(7); } q.use_target = -1; q.use_t = 0; if (in.flag()) { q.use_target = std::max<i16>(get_small(in), -1); q.use_t = part(7); }
    if (!in.ok) return r.ok = false;
    q.body.height = height_of(q.stance); p = q; r.at += in.bytes_used(); return true;
}
void owner_write(const OwnerState& o, ByteWriter& w) { w.u32_(o.stamp); w.u16_(o.seen); w.u8_(o.loadout); w.u8_(o.spawn); player_state_write(o.p, w); }
bool owner_read(OwnerState& o, ByteReader& r) { o.stamp = r.u32_(); o.seen = r.u16_(); o.loadout = r.u8_(); o.spawn = r.u8_(); return r.ok && player_state_read(o.p, r); }
void speed_write(const SpeedNote& s, ByteWriter& w) {
    w.str(std::string_view(s.card).substr(0, 60)); for (const u16 v : {s.width, s.height, s.window, s.wave, s.phase, s.seconds, s.pictures, s.half, s.most, s.worst, s.worst_at, s.late, s.gpu, s.cpu, s.used, s.budget}) w.u16_(v);
}
bool speed_read(SpeedNote& s, ByteReader& r) {
    s.card.clear(); for (const char c : r.str()) if (c && s.card.size() < 60 && (std::isalnum((unsigned char)c) || std::strchr(" .-()/", c))) s.card += c;       // it ends up in a log file: nothing but a name
    for (u16* v : {&s.width, &s.height, &s.window, &s.wave, &s.phase, &s.seconds, &s.pictures, &s.half, &s.most, &s.worst, &s.worst_at, &s.late, &s.gpu, &s.cpu, &s.used, &s.budget}) *v = r.u16_();
    return r.ok;
}
std::string SpeedNote::line() const {
    return strf("%s wave %d, %dx%d %s: %d s, %d pictures a second, half of them within %.1f ms, 99%% within %.1f ms, the slowest %.0f ms (after %d s), %d over 33 ms; card %.1f ms, processor %.1f ms, video memory %d of %d MB%s%s",
        phase == (u16)Phase::Fight ? "during" : phase == (u16)Phase::Prep ? "before" : "after", wave, width, height, window ? "in a window" : "full screen", seconds, pictures, half / 10., most / 10., worst / 10., worst_at, late, gpu / 10., cpu / 10., used, budget, card.empty() ? "" : ", ", card.c_str());
}

// ---- the whole world in one piece: a first state, tests, anything that has no history ----
void snap_write(const Sim& s, int for_player, ByteWriter& w) { WorldState now; world_pack(s, for_player, nullptr, now); SnapSender one; const vec3 eye{}; one.write(now, eye, eye, 0, 0, w); }
bool snap_read(Sim& mirror, int me, ByteReader& r) {
    SnapReceiver one; if (!one.read(r)) return r.ok = false;
    const WorldState& a = *one.latest(); const f64 t = a.tick; const bool first = mirror.tick == 0; world_show(mirror, [&](RowKind k, int i) { return a.row(k, i); }, t);
    u32 any[4] = {~0u, ~0u, ~0u, ~0u}; panes_from(a.row(RK_WORLD, 0), any, mirror); for (int i = 0; i < MAX_ENEMIES; i++) enemy_from(a.row(RK_ENEMY, i), t, mirror.enemies[i]);
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const i32* q = a.row(RK_PLAYER, i); Player& p = mirror.players[i]; if (i != me) { player_from(q, t, p); continue; }
        const u8 guns = p.loadout_seq, place = p.spawn_seq; const bool was = p.active; own_from(q, q, t, p); if (!was || guns != (u8)q[P_LOADOUT]) { guns_from(q, p.weapons); p.cur = (u8)q[P_CUR]; } if (!was || place != (u8)q[P_SPAWN]) place_from(q, p); p.loadout_seq = (u8)q[P_LOADOUT]; p.spawn_seq = (u8)q[P_SPAWN];
    }
    if (first) for (DoorState& d : mirror.doors) d.open = d.want_open;
    mirror.tick = a.tick; mirror.time = a.tick * (f64)TICK; return true;
}
} // namespace bf
