// The walkie-talkie in made-up time, for its tests: a microphone, the whole way of a voice, a bad line and an ear; and two complete radios with the air between them (two houses, or both players in one room, with headphones or loudspeakers).
#pragma once
#include "voice_kit.h"
#include "voice/sender.h"
#include <queue>
namespace kit {
struct Line { f32 delay = .03f, jitter = .004f, loss = .01f; u64 seed = 1; int burst = 1; int number = -1; bool twice = false; };      // jitter: evenly between - and + that much; burst: so many packets in a row get lost; number: the first packet has this one (a real sender begins anywhere); twice: everything comes two times
struct Key { f32 from, to; voice::Capture::Mode mode = voice::Capture::Key; };                // when the key is down, seconds
struct Way { V y48, y12; voice::Heard facts; std::vector<Lag> lag; Score raw; f32 late = 0, sent_s = 0; int packets = 0; size_t bytes = 0; bool still = false; };         // late: from mouth to ear, the mean; sent_s: how long the line was open; still: somebody is still heard at the end
struct Fly { f64 at; int n, to; voice::Sender::Packet p; bool operator<(const Fly& o) const { return at != o.at ? at > o.at : n > o.n; } };
inline Way talk(const V& x48, const std::vector<Key>& keys, const Line& line, bool measure = true, f32 after = 1.f) {
    auto s = std::make_unique<voice::Sender>(); auto t = std::make_unique<voice::Talker>(); std::priority_queue<Fly> fly; Rng r(line.seed); Way h; const f64 T0 = 100; int number = 0, lose = 0, shift = 0; size_t at = 0; V in = x48; in.resize(x48.size() + (size_t)(after * 48000)); f32 f[480];
    for (int k = 0; (size_t)(k * 480) < in.size(); k++) {                                    // ten milliseconds at a time
        const f64 now = T0 + (k + 1) * .01; voice::Capture::Mode m = voice::Capture::Off; const f32 sec = (f32)(k + 1) * .01f; for (const Key& q : keys) if (sec >= q.from && sec < q.to) m = q.mode;
        const size_t n = std::min<size_t>(480, in.size() - at); s->feed(&in[at], (int)n, m, 1, 0, now); at += n; h.sent_s += s->cap.sending() ? .01f : 0.f;
        for (auto& p : s->out) {
            const int real = p.d[1] | p.d[2] << 8; if (!h.packets++ && line.number >= 0) shift = line.number - real; h.bytes += p.n; const u16 no = (u16)(real + shift); p.d[1] = (u8)no; p.d[2] = (u8)(no >> 8);
            for (int c = 0; c < (line.twice ? 2 : 1); c++) { if (lose > 0) { lose--; continue; } if (r.f01() < line.loss / (f32)line.burst) { lose = line.burst - 1; continue; } fly.push({now + line.delay + r.signed1() * line.jitter, number++, 0, p}); }
        }
        s->out.clear(); std::memset(f, 0, sizeof f);
        for (int part = 0; part < 4; part++) { const f64 then = now + part * .0025; while (!fly.empty() && fly.top().at <= then) { t->take(fly.top().p.d, fly.top().p.n, fly.top().at); fly.pop(); } t->play(f + part * 120, 120, then, 1); }
        h.y48.insert(h.y48.end(), f, f + 480);
    }
    // sample i of y48 is heard at T0 + .01 + i / 48000, sample i of x48 was spoken at T0 + i / 48000
    V y(480, 0.f); y.insert(y.end(), h.y48.begin(), h.y48.end()); h.y12 = down(y); h.facts = t->heard(); h.still = t->talking();
    if (measure) { const V ref = down(in); h.lag = lags(ref, h.y12); f32 s_ = 0; for (auto& l : h.lag) s_ += l.s; h.late = h.lag.empty() ? 9.f : s_ / (f32)h.lag.size(); h.raw = score(ref, follow(h.y12, h.lag, ref.size())); }
    return h;
}

// ---- two players ----
// dB: how loud he is at his own microphone, how loud the other one is there; from the digital sound to the microphone: his own loudspeakers and the other's. across and far_spk count only in the same room.
struct Seat { V voice, game; std::vector<Key> keys; bool speakers = true; f32 own = -38, across = -45, near_spk = -16, far_spk = -26, noise = -75; };
inline Seat headset(Seat s = {}) { s.speakers = false; s.own = -26; s.across = -57; s.near_spk = -60; s.far_spk = -38; return s; }
struct Duo { V heard[2]; std::vector<u8> on[2]; f32 leak[2] = {}; };                          // heard: only the radio, without the game, 48 kHz. on: per 10 ms, whether he was sending
inline f32 lin(f32 d) { return d < -90 ? 0.f : std::pow(10.f, d / 20); }
inline Duo duo(const Seat* seat, bool same_room, const Line& line, f32 seconds, f32 device_ms = 30) {
    std::unique_ptr<voice::Sender> s[2]; std::unique_ptr<voice::Talker> t[2]; std::priority_queue<Fly> fly; Rng r(line.seed), nz(77); Duo d; auto notes = std::make_unique<voice::Before[]>(2); const size_t late = (size_t)(device_ms * 48); const f64 T0 = 100; int number = 0; V out[2]; f32 loud[2] = {}, low[2][2] = {}, top[2] = {};
    for (int i = 0; i < 2; i++) { s[i] = std::make_unique<voice::Sender>(); t[i] = std::make_unique<voice::Talker>(); s[i]->cap.note = &notes[(size_t)i]; t[i]->note = &notes[(size_t)i]; out[i].assign(late, 0.f); }      // out: what comes out of the loudspeakers, a device later
    for (int k = 0; k < (int)(seconds * 100); k++) {
        const f64 now = T0 + (k + 1) * .01; const f32 sec = (f32)(k + 1) * .01f; f32 m[2][480];
        for (int i = 0; i < 2; i++) for (int j = 0; j < 480; j++) {
            const size_t at = (size_t)(k * 480 + j); auto v = [&](const V& x, size_t back = 0) { return at >= back && at - back < x.size() ? x[at - back] : 0.f; }; const Seat &me = seat[i], &he = seat[1 - i];
            f32 x = v(me.voice) * lin(me.own + 20) + nz.signed1() * 1.73f * lin(me.noise); if (me.speakers) x += .7f * lin(me.near_spk) * (v(out[i], 96) + .4f * v(out[i], 700));                      // voices are made at -20 dB
            if (same_room) { x += v(he.voice, 280) * lin(me.across + 20); if (he.speakers) x += .7f * lin(me.far_spk) * (v(out[1 - i], 280) + .5f * v(out[1 - i], 1300) + .3f * v(out[1 - i], 2600)); }        // two meters, and the walls
            m[i][j] = clampf(x, -1, 1);
        }
        for (int i = 0; i < 2; i++) {
            voice::Capture::Mode q = voice::Capture::Off; for (const Key& c : seat[i].keys) if (sec >= c.from && sec < c.to) q = c.mode;
            s[i]->cap.ears = loud[i]; s[i]->cap.across = t[i]->across(); t[i]->aloud = s[i]->cap.leak_db() > -32; s[i]->feed(m[i], 480, q, 1, i, now); d.on[i].push_back(s[i]->cap.sending());
            for (auto& p : s[i]->out) if (r.f01() >= line.loss) fly.push({now + line.delay + r.signed1() * line.jitter, number++, 1 - i, p});
            s[i]->out.clear();
        }
        f32 f[2][480] = {}; for (int part = 0; part < 4; part++) { const f64 then = now + part * .0025; while (!fly.empty() && fly.top().at <= then) { t[fly.top().to]->take(fly.top().p.d, fly.top().p.n, fly.top().at); fly.pop(); } for (int i = 0; i < 2; i++) t[i]->play(f[i] + part * 120, 120, then, 1); }
        for (int i = 0; i < 2; i++) {                                                          // the loudspeakers play the game and the voice; how loud they are is measured as the mixer does it (AudioStats::loud)
            d.heard[i].insert(d.heard[i].end(), f[i], f[i] + 480); f32 e = 0; const f32 step_back = t[i]->talking() || s[i]->cap.sending() ? .63f : 1.f;
            for (int j = 0; j < 480; j++) { const size_t at = (size_t)(k * 480 + j); f32 q = f[i][j] + (at < seat[i].game.size() ? seat[i].game[at] * step_back : 0.f); out[i].push_back(q); for (f32& l : low[i]) { l += .0322f * (q - l); q -= l; } top[i] += .37f * (q - top[i]); e += top[i] * top[i]; }
            loud[i] = std::max(std::sqrt(e / 480), loud[i] * .72f);
        }
    }
    for (int i = 0; i < 2; i++) d.leak[i] = s[i]->cap.leak_db();
    return d;
}
inline f32 level(const V& x, f32 a, f32 b) { const size_t i = (size_t)(a * 48000), j = std::min(x.size(), (size_t)(b * 48000)); return i < j ? db(rms(&x[i], j - i)) : -99; }
inline f32 share(const std::vector<u8>& on, f32 a, f32 b) { int n = 0, m = 0; for (size_t i = (size_t)(a * 100); i < std::min(on.size(), (size_t)(b * 100)); i++) { n += on[i]; m++; } return m ? (f32)n / (f32)m : 0; }
inline f32 understood(const V& said48, const V& heard48, f32 from, f32 to) {                  // how well what was said between these moments is heard, 0 to 1 (clear() above)
    const V a = down(said48), b = down(heard48); const auto p = (size_t)(from * 12000), q = std::min(a.size(), (size_t)(to * 12000)); const V ref(a.begin() + (long)p, a.begin() + (long)q), got(b.begin() + (long)std::min(p, b.size()), b.begin() + (long)std::min(b.size(), q + 9600)); return clear(ref, follow(got, lags(ref, got), ref.size()));
}
} // namespace kit
