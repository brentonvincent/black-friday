// Black Friday - a made-up talker, for scripts and tests: nobody's microphone is needed to try the walkie-talkie. Random syllables from a small throat (pulses of the vocal folds, hiss,
// pops, five moving resonances): never a word, but everything about speech that is difficult for a codec, a gate and a level control.
#pragma once
#include "core/math.h"
namespace bf::voice {
constexpr f64 BEAT_S = 2., SPEAK_S = 1.35;                  // a made-up talker begins a sentence every two seconds, at a moment that every program on this PC knows, so how late it arrives can be measured
f64 shared_now(); f64 beat_of(int number);                  // seconds on a clock that all programs on this PC share; when talker n begins, within a beat
f32 pitch_of(int number);                                   // Hz: they are told apart by it
class Babble {
public:
    Babble(f32 rate, f32 pitch, u64 seed, f32 throat = 1) : hz(rate), base(pitch), size(throat), r(seed) {}
    f32 next(); void restart(); f32 say_s = 2.2f, rest_s = .5f;      // restart: a new sentence begins with this sample
private:
    struct Reso { f32 a = 0, b = 0, g = 1, y1 = 0, y2 = 0; void set(f32 f, f32 bw, f32 rate) { const f32 k = std::exp(-PI * bw / rate); b = -k * k; a = 2 * k * std::cos(TAU * f / rate); g = 1 - a - b; } f32 run(f32 x) { const f32 y = g * x + a * y1 + b * y2; y2 = y1; y1 = y; return y; } };
    struct Part { f32 s, voice, hiss, pop, fc, fb; int vowel; bool nasal; }; void syllable(bool open);
    f32 hz, base, size; Rng r; f64 phase = 0; Reso mouth[5], teeth[2]; f32 f[4] = {500, 1500, 2500, 3500}, goal[4] = {500, 1500, 2500, 3500}, wobble = 1, strength = 1, left = 0, voice = 0, hiss = 0, t = 0, pop = 0, phrase = 0, phrase_t = 0; std::vector<Part> plan; size_t at = 0; bool talking = false; u32 count = 0;
};
class Meter {                                               // listens to one player on the other side: when do his sentences begin, how high is his voice, how loud
public:
    explicit Meter(int number = 0) : who(number) {}
    void hear(const f32* x, int n, int rate, f64 when);     // when: of the first sample, on the shared clock
    f32 delay_ms() const; f32 pitch() const; f32 loud_db() const { return loud; } int sentences = 0;
private:
    void tone(); int who; std::array<f32, 7> late{}; f32 loud = -90, env = 0, sum = 0; f64 quiet_since = 0; bool loud_now = false; std::array<f32, 48> tall{}; std::array<f32, 512> last{}; int last_n = 0, part = 0;
};
} // namespace bf::voice
