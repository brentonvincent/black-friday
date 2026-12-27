#include "voice/pretend.h"
#include "voice/voice.h"
#include <chrono>
namespace bf::voice {
f64 shared_now() { return std::chrono::duration<f64>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
f64 beat_of(int n) { return .25 * n; }
f32 pitch_of(int n) { static constexpr f32 HZ[] = {100, 132, 176, 236}; return HZ[(u32)n & 3]; }

void Babble::syllable(bool open) {                          // open: without a consonant, so that the beginning is sharp
    static constexpr int VOWELS = 9; const int v = r.irange(0, VOWELS - 1), c = open ? 9 : r.irange(0, 9); auto add = [&](f32 s, f32 vo, f32 hi, f32 po, f32 fc, f32 fb, bool nasal = false) { plan.push_back({s, vo, hi, po, fc, fb, v, nasal}); };
    if (c == 0) add(.10f, 0, .35f, 0, 5200, 1500); else if (c == 1) add(.10f, 0, .45f, 0, 2900, 900); else if (c == 2) add(.09f, 0, .12f, 0, 6500, 5000);                                       // s, sh, f
    else if (c == 3) { add(.07f, 0, 0, 0, 0, 0); add(.012f, 0, .5f, 1, 3800, 2500); add(.03f, 0, .15f, 0, 2500, 2500); } else if (c == 4) { add(.07f, 0, 0, 0, 0, 0); add(.015f, 0, .5f, 1, 1800, 1000); add(.04f, 0, .15f, 0, 1800, 1500); }           // t, k
    else if (c == 5) { add(.06f, .06f, 0, 0, 0, 0); add(.008f, .3f, .3f, .7f, 900, 900); } else if (c == 6) add(.07f, .5f, 0, 0, 0, 0, true); else if (c == 7) add(.06f, .45f, .12f, 0, 4500, 2000); else if (c == 8) add(.05f, .5f, 0, 0, 0, 0);           // b, m, z, l
    add(r.range(.09f, .19f), 1, .015f, 0, 3000, 3000);
}
void Babble::restart() { talking = true; phrase_t = 0; phrase = say_s; plan.clear(); at = 0; left = 0; syllable(true); voice = .6f; for (int i = 0; i < 4; i++) f[i] = goal[i]; }
f32 Babble::next() {
    static constexpr f32 V[][4] = {{730, 1090, 2440, 3400}, {530, 1840, 2480, 3450}, {300, 2250, 3010, 3600}, {570, 860, 2410, 3300}, {330, 920, 2240, 3200}, {490, 1350, 1700, 3200}, {500, 1500, 2500, 3500}, {640, 1190, 2390, 3350}, {400, 2000, 2550, 3500}}, WIDTH[4] = {80, 100, 150, 240};
    const f32 dt = 1 / hz; t += dt; phrase_t += dt; if (phrase_t > phrase) { talking = !talking; phrase_t = 0; phrase = (talking ? say_s : rest_s) * r.range(.6f, 1.4f); plan.clear(); at = 0; left = 0; }
    if (left <= 0) {
        if (at >= plan.size()) { plan.clear(); at = 0; if (talking) syllable(false); else plan.push_back({.05f, 0, 0, 0, 0, 0, 6, false}); }
        const Part& p = plan[at++]; left = p.s; for (int i = 0; i < 4; i++) goal[i] = V[p.vowel][i] / size; if (p.nasal) { goal[0] = 260; goal[1] = 1100; } if (p.fc > 0) for (Reso& q : teeth) q.set(std::min(p.fc, hz * .45f), p.fb, hz); if (p.pop > 0) pop = p.pop;
    }
    const Part& p = plan[at ? at - 1 : 0]; left -= dt; const f32 k = 1 - std::exp(-dt / .018f), k2 = 1 - std::exp(-dt / .006f); for (int i = 0; i < 4; i++) f[i] += (goal[i] - f[i]) * k; voice += (p.voice - voice) * k2; hiss += (p.hiss - hiss) * k2;
    const f32 u = sat(phrase_t / std::max(.3f, phrase)), f0 = base * (1.12f - .30f * u + .06f * std::sin(t * 9.f) + .012f * std::sin(t * 31.f)); phase += f0 * dt * wobble; if (phase >= 1) { phase -= 1; wobble = 1 + .012f * r.signed1(); strength = 1 + .08f * r.signed1(); }
    const f32 o = .58f, q = (f32)phase; const f32 g = q < o * .64f ? .5f * std::sin(PI * q / (o * .64f)) : q < o ? -.9f * std::sin(PI * (q - o * .64f) / (2 * o * .36f)) : 0.f;                 // how the airflow between the folds changes
    const f32 n = r.signed1(); f32 x = g * strength * voice + n * .06f * voice * (q < o ? 1.f : .4f); if ((count++ & 15) == 0) { for (int i = 0; i < 4; i++) mouth[i].set(std::min(f[i], hz * .45f), WIDTH[i], hz); mouth[4].set(4400 / size, 300, hz); }
    for (Reso& c : mouth) x = c.run(x);
    f32 h = teeth[0].run(n * hiss) * 2.f; h -= teeth[1].run(h) * .3f; pop *= std::exp(-dt / .002f); return x * .22f + h * .5f + n * pop * .05f;
}

void Meter::hear(const f32* x, int n, int rate, f64 when) {
    f32 e = 0; const int step = std::max(1, rate / 12000); for (int i = 0; i < n; i++) {
        env = std::max(std::fabs(x[i]), env * (1 - 60.f / (f32)rate)); e += x[i] * x[i]; const f64 at = when + (f64)i / rate; const bool now = env > .03f;
        if (now && !loud_now && at - quiet_since > .25) { const f32 d = (f32)std::fmod(at - beat_of(who) + BEAT_S * 8, BEAT_S); if (d < 1.3f) late[(size_t)(sentences++ % 7)] = d; }
        if (now) quiet_since = at;
        loud_now = now; sum += x[i]; if (++part == step) { last[(size_t)last_n++] = sum / (f32)step; sum = 0; part = 0; if (last_n == 512) { tone(); last_n = 0; } }
    }
    if (const f32 db = 10 * std::log10(e / (f32)std::max(1, n) + 1e-9f); db > -40) loud = loud < -80 ? db : loud + (db - loud) * .02f;
}
void Meter::tone() {                                        // the lag at which the sound repeats itself; the lengths of 512 samples at 12 kHz are enough for 70 Hz
    f32 e = 0; for (f32 v : last) e += v * v;
    if (e / 512 < 1e-4f) return;
    f32 best = 0; int lag = 0; for (int l = 30; l <= 171; l++) { f32 s = 0, a = 1e-9f, b = 1e-9f; for (size_t i = 0; i < 340; i++) { const f32 p = last[i], q = last[i + (size_t)l]; s += p * q; a += p * p; b += q * q; } if (const f32 c = s / std::sqrt(a * b); c > best * 1.06f) { best = c; lag = l; } }
    if (best > .7f) { for (f32& v : tall) v *= .97f; tall[(size_t)std::clamp((int)(std::log2(12000.f / (f32)lag / 70) * 19), 0, 47)] += 1; }
}
f32 Meter::delay_ms() const { const int n = std::min(sentences, 7); if (!n) return 0; std::vector<f32> a(late.begin(), late.begin() + n); std::sort(a.begin(), a.end()); return a[(size_t)((n - 1) / 2)] * 1000; }          // the middle one: the key may have gone down in the middle of a sentence
f32 Meter::pitch() const { f32 all = 0, sum = 0; for (f32 v : tall) all += v; if (all < 2) return 0; for (size_t i = 0; i < tall.size(); i++) if ((sum += tall[i]) > all / 2) return 70 * std::pow(2.f, ((f32)i + .5f) / 19); return 0; }

namespace {
struct Pretend final : MicSource {                          // delivers in pieces of ten milliseconds, as a real one does
    std::string what; std::unique_ptr<Babble> babble; Rng r{5}; f64 from = 0; u64 n = 0; f32 lp = 0; i64 beat = -1; int number = 0;
    explicit Pretend(std::string w) : what(std::move(w)) {}
    bool open(const std::string&, std::string& why) override {
        if (what == "none") { why = "No microphone found."; return false; }
        if (what == "slow") sleep_seconds(2);
        from = shared_now(); n = 0; beat = -1;
        if (what.starts_with("talker") || what == "slow" || what == "gone") { number = what.size() > 7 && what[7] >= '0' && what[7] < '9' ? what[7] - '0' : 0; babble = std::make_unique<Babble>(48000.f, pitch_of(number), 100 + number, number > 1 ? .86f : 1.f); babble->say_s = 9; }
        return true;
    }
    int read(f32* x, int most) override {
        const f64 now = shared_now(); if (what == "gone" && now - from > 3) return -1;
        const u64 due = (u64)std::max(0., (now - from) * 100) * 480; if (due > n + 48000) n = due - 48000;                    // nobody asked for a second
        const int c = (int)std::min<u64>(due - n, (u64)most / 480 * 480);
        for (int i = 0; i < c; i++, n++) {
            f32 v = r.signed1() * .0004f;
            if (babble) { const f64 t = from + (f64)n / 48000 - beat_of(number); const i64 b = (i64)std::floor(t / BEAT_S); const f64 in = t - (f64)b * BEAT_S; if (b != beat && in < .01) { beat = b; babble->restart(); } if (beat == b && in < SPEAK_S) v += babble->next() * .35f * (f32)std::min(1., (SPEAK_S - in) * 50); }
            else if (what == "fan") { lp += (r.signed1() - lp) * .08f; v += lp * .12f + .01f * (f32)std::sin((f64)n * TAU * 100 / 48000); }
            else if (what == "breath") { const f32 u = (f32)std::fmod((from + (f64)n / 48000) / 3, 1.); lp += (r.signed1() - lp) * .25f; v += lp * .15f * std::max(0.f, std::sin(TAU * u)); }
            else if (what == "keys") { const u64 k = n % 7200; if (k < 900) v += r.signed1() * .35f * std::exp(-(f32)k / 160) + .1f * std::sin((f32)k * .35f) * std::exp(-(f32)k / 200); }
            x[i] = v;
        }
        return c;
    }
    void close() override { babble.reset(); }
    std::vector<std::string> names() override { return what == "none" ? std::vector<std::string>{} : std::vector<std::string>{"Made-up microphone", "Another made-up one"}; }
};
}
} // namespace bf::voice
namespace bf { std::unique_ptr<MicSource> voice_pretend(const std::string& what) { return std::make_unique<voice::Pretend>(what); } }
