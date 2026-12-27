// The walkie-talkie in the mixer, measured without a sound device: how far the store and the music step back for a voice, how much louder the voice gets in a fight, and that everything is as before when nobody talks any more.
#include "audio/audio.h"
#include "core/core.h"
using namespace bf;
static int g_n = 0, g_fail = 0;
#define CHECK(c, ...) do { g_n++; if (!(c)) { g_fail++; std::printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #c); std::printf(__VA_ARGS__); std::putchar('\n'); } } while (0)
constexpr f32 TONE_HZ = 503, TONE = .07f; static f32 g_back = 0, g_tone = 0; static f64 g_phase = 0;         // back: how far the game shall step back for somebody who talks; tone: a voice that is easy to measure
static f32 friend_talks(f32* m, int n) { for (int i = 0; i < n; i++) { m[i] = g_tone * (f32)std::sin(g_phase); g_phase += 2 * 3.14159265358979 * TONE_HZ / 48000; } return g_back; }
static std::vector<f32> mix(f32 seconds) { std::vector<f32> x((size_t)(seconds * 100) * 960); for (size_t i = 0; i + 960 <= x.size(); i += 960) audio_mix(&x[i], 480); return x; }
static f32 db(f64 v) { return (f32)(20 * std::log10(std::max(v, 1e-9))); }
static f32 level(const std::vector<f32>& x) { f64 s = 0; for (f32 v : x) s += v * v; return db(std::sqrt(s / (f64)std::max<size_t>(1, x.size()))); }
static f32 tone(const std::vector<f32>& x, int ear) { f64 a = 0, b = 0; const size_t n = x.size() / 2; for (size_t i = 0; i < n; i++) { const f64 p = 2 * 3.14159265358979 * TONE_HZ * (f64)i / 48000, w = .5 - .5 * std::cos(2 * 3.14159265358979 * (f64)i / (f64)n); a += w * x[2 * i + (size_t)ear] * std::sin(p); b += w * x[2 * i + (size_t)ear] * std::cos(p); } return db(4 * std::sqrt(a * a + b * b) / (f64)n / TONE); }       // how loud the voice comes out, compared with how it went in
static void quiet() { audio_stop_all(.02f); g_back = g_tone = 0; mix(6); }
static void steady(const char* sound, f32 gain, Bus bus) { PlayParams p; p.spatial = false; p.reverb = 0; p.loop = true; p.gain = gain; p.bus = bus; const SoundId s = audio_find(sound); CHECK(s != 0, "%s is missing", sound); audio_play(s, p); mix(3); }

int main() {
    log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); if (!audio_init(false)) { std::puts("no mixer"); return 1; } audio_master(1);
    quiet(); steady("fridge_loop", .1f, Bus::Sfx); const f32 plain = level(mix(2)); audio_radio(friend_talks); const f32 silent = level(mix(2)); CHECK(std::fabs(silent - plain) < .3f, "a friend who says nothing changes the store by %.1f dB", silent - plain);
    struct Case { const char *what, *sound; f32 gain; Bus bus; f32 less, by; }; for (const Case& c : {Case{"a quiet store", "fridge_loop", .1f, Bus::Sfx, 4, .6f}, {"a fight", "car_alarm_loop", 1.f, Bus::Sfx, 7, .9f}, {"quiet music", "music_calm", .25f, Bus::Music, 9, 1.f}}) {
        quiet(); steady(c.sound, c.gain, c.bus); const f32 before = level(mix(4)); g_back = 1; mix(.5f); const f32 during = level(mix(4)); g_back = 0; mix(3); const f32 after = level(mix(4)); std::printf("  %-14s %6.1f dB, while a friend talks %5.1f dB less, afterwards %+4.1f\n", c.what, before, before - during, after - before);
        CHECK(std::fabs(before - during - c.less) < c.by, "%s steps back by %.1f dB, not %.0f", c.what, before - during, c.less); CHECK(std::fabs(after - before) < .8f, "%s is %.1f dB louder afterwards", c.what, after - before);
    }
    quiet(); g_back = 1; g_tone = TONE; mix(1); const auto a = mix(2); const f32 alone = tone(a, 0), right = tone(a, 1); g_back = g_tone = 0; quiet(); steady("car_alarm_loop", 1, Bus::Sfx); g_back = 1; g_tone = TONE; mix(2); const f32 fight = tone(mix(2), 0); audio_stop_all(.02f); mix(8); const f32 later = tone(mix(2), 0);
    std::printf("  the voice in a quiet store %+.1f dB (other ear %+.1f), in a fight %+.1f, when it is quiet again %+.1f\n", alone, right, fight, later); CHECK(std::fabs(alone - right) < .1f, "both ears"); CHECK(fight - alone > 4.5f && fight - alone < 7.5f, "%.1f dB louder in a fight", fight - alone); CHECK(std::fabs(later - alone) < .5f, "it stays loud: %.1f dB", later - alone);           // 6 dB, and a little of the alarm itself has the same pitch
    quiet(); steady("car_alarm_loop", 1, Bus::Sfx); f32 loud = 0; for (int i = 0; i < 100; i++) { mix(.01f); loud = std::max(loud, audio_stats().loud); } audio_stop_all(.005f); mix(.12f); const f32 left = audio_stats().loud; std::printf("  how loud our loudspeakers are (AudioStats::loud): %.1f dB, .12 s after the last sound %.1f\n", db(loud), db(left)); CHECK(db(loud) > -35 && db(left) < db(loud) - 15, "%.1f dB, then %.1f", db(loud), db(left));            // the open line waits for that
    audio_radio(nullptr); audio_shutdown(); std::printf("the walkie-talkie in the mixer: %s (%d failed of %d checks)\n", g_fail ? "FAILED" : "ok", g_fail, g_n); return g_fail != 0;
}
