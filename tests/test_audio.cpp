// The mixer and the sound files, measured. No sound device is opened: audio_mix() is called here and its output is examined.
// The mixer checks run on exact test tones that this program writes into a temporary folder; the library checks run on the real data/snd.
//   test_audio            everything, about 20 seconds
//   test_audio library    only the real files      test_audio stress    only the two threads (for a build with -fsanitize=thread)
#include "audio/audio.h"
#include "audio/bank.h"
#include <atomic>
#include <chrono>
#include <cmath>
#include <ctime>
#include <filesystem>
#include <map>
#include <set>
#include <thread>
#include <unistd.h>
using namespace bf;
namespace fs = std::filesystem;
static int g_checks = 0, g_fail = 0;
__attribute__((format(printf, 1, 2))) static void say(const char* f = nullptr, ...) { if (f) { va_list a; va_start(a, f); std::vprintf(f, a); va_end(a); } std::printf("\n"); }
#define CHECK(x, ...) do { g_checks++; if (!(x)) { g_fail++; std::printf("FAIL test_audio.cpp:%d %s  ", __LINE__, #x); say(__VA_ARGS__); } } while (0)
constexpr f32 FS = 48000.f;
static f32 db(f64 x) { return (f32)(20.0 * std::log10(std::max(x, 1e-9))); }
static f64 cpu_ms() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return t.tv_sec * 1e3 + t.tv_nsec * 1e-6; }

// ---- test tones ----
static fs::path g_dir;
static void make_sound(const std::string& name, int ch, u32 rate, const std::vector<f32>& x, bool loop, u8 prio = 100, f32 gain = 1, f32 pitch_var = 0) {
    std::vector<i16> s(x.size()); for (size_t i = 0; i < x.size(); i++) s[i] = (i16)std::lround(clampf(x[i], -1, 1) * 32767.f);
    BfwHeader h{}; h.magic = BFW_MAGIC; h.codec = 0; h.channels = (u8)ch; h.flags = loop ? BFW_LOOP : 0; h.priority = prio; h.rate = rate; h.frames = (u32)(x.size() / ch); h.loop_end = h.frames; h.gain = gain; h.pitch_var = pitch_var; h.data_bytes = (u32)s.size() * 2; h.data_hash = fnv1a({(const char*)s.data(), s.size() * 2});
    std::vector<u8> f(sizeof h + s.size() * 2); std::memcpy(f.data(), &h, sizeof h); std::memcpy(f.data() + sizeof h, s.data(), s.size() * 2); file_write((g_dir / "snd" / (name + ".bfw")).string(), f.data(), f.size());
}
constexpr f32 A = .1f;                                     // strength of the test tones: quiet enough to leave the compressor alone
static std::vector<f32> sine(f32 hz, f32 seconds, f32 amp = A, u32 rate = 48000) { std::vector<f32> v((size_t)(seconds * rate)); for (size_t i = 0; i < v.size(); i++) v[i] = amp * (f32)std::sin(TAU * (f64)hz * (f64)i / rate); return v; }
static void make_tones() {
    fs::create_directories(g_dir / "snd"); Rng r{7};
    make_sound("t200", 1, 48000, sine(200, 1), true); make_sound("t500", 1, 48000, sine(500, 1), true); make_sound("t500half", 1, 24000, sine(500, 1, A, 24000), true); make_sound("t1000", 1, 48000, sine(1000, 1), true); make_sound("t6000", 1, 48000, sine(6000, 1), true);
    std::vector<f32> st; const auto a = sine(500, 1), b = sine(700, 1); for (size_t i = 0; i < a.size(); i++) { st.push_back(a[i]); st.push_back(b[i]); } make_sound("stereo", 2, 48000, st, true); make_sound("shot", 1, 48000, sine(1000, .5f), false);
    std::vector<f32> n(48000); for (f32& q : n) q = .5f * r.signed1(); make_sound("noise", 1, 48000, n, true); std::vector<f32> c(4800); c[0] = .9f; make_sound("click", 1, 48000, c, false);
    std::vector<f32> sq(24000); for (size_t i = 0; i < sq.size(); i++) sq[i] = (i / 60) % 2 ? .95f : -.95f; make_sound("loud", 1, 48000, sq, false); make_sound("var_0", 1, 48000, sine(400, .05f), false); make_sound("var_1", 1, 48000, sine(800, .05f), false); make_sound("var_2", 1, 48000, sine(1600, .05f), false);
    for (int i = 0; i < 60; i++) make_sound(strf("many%d", i + 100), 1, 48000, sine(300.f + 50.f * i, 1, .02f), true, i == 7 || i == 33 ? 250 : 60);          // no underscore before the number: 60 sounds, not 60 variants of one
}

// ---- measuring ----
using Sound = std::vector<f32>;
static bool g_bad = false; static f32 g_peak = 0;
static Sound roll(f32 seconds, int chunk = 512) { Sound v((size_t)std::lround(seconds * FS) * 2); const int n = (int)v.size() / 2; for (int at = 0; at < n; at += chunk) audio_mix(v.data() + 2 * at, std::min(chunk, n - at)); for (f32 x : v) { if (!std::isfinite(x)) g_bad = true; g_peak = std::max(g_peak, std::fabs(x)); } return v; }
static f32 level(const Sound& v, int ch, f32 from = 0, f32 to = 1e9f) { f64 q = 0; size_t n = 0; for (size_t i = (size_t)(from * FS); i < std::min(v.size() / 2, (size_t)std::min(to * FS, 4e9f)); i++, n++) q += (f64)v[2 * i + ch] * v[2 * i + ch]; return db(std::sqrt(q / std::max<size_t>(n, 1)) * 1.41421356); }        // dB of a sine with the same power
// strength in dB of one pitch, whatever else is playing (Hann window)
static f32 pitch_level(const Sound& v, int ch, f32 hz, f32 from = 0, f32 to = 1e9f) {
    const size_t a = (size_t)(from * FS), b = std::min(v.size() / 2, (size_t)std::min(to * FS, 4e9f)); if (b <= a) return -180; f64 re = 0, im = 0, w = 0;
    for (size_t i = a; i < b; i++) { const f64 h = .5 - .5 * std::cos(2 * M_PI * (f64)(i - a) / (f64)(b - a)), p = 2 * M_PI * hz * (f64)i / FS; re += h * v[2 * i + ch] * std::cos(p); im += h * v[2 * i + ch] * std::sin(p); w += h; }
    return db(2 * std::sqrt(re * re + im * im) / w);
}
static f32 best_pitch(const Sound& v, int ch, f32 lo, f32 hi, f32 from, f32 to) { f32 best = lo, top = -999; for (f32 step = (hi - lo) / 60.f; step > .02f; step /= 8.f) { const f32 a = best - (top < -900 ? 0 : step * 8), b = top < -900 ? hi : best + step * 8; for (f32 f = a; f <= b; f += step) if (const f32 l = pitch_level(v, ch, f, from, to); l > top) { top = l; best = f; } } return best; }
// loudest thing above 8 kHz: a click in a low tone shows up here, a clean one stays below -70 dB
static f32 dirt(const Sound& v, f32 from = 0, f32 to = 1e9f) {
    f64 top = 0; for (int ch = 0; ch < 2; ch++) { f64 s[3][4] = {}; const size_t a = (size_t)(from * FS), b = std::min(v.size() / 2, (size_t)std::min(to * FS, 4e9f)); const f64 k = std::tan(M_PI * 8000 / 48000), q = .7071, n = 1 / (1 + k / q + k * k), a1 = 2 * (k * k - 1) * n, a2 = (1 - k / q + k * k) * n;
        for (size_t i = a; i < b; i++) { f64 x = v[2 * i + ch]; for (auto& z : s) { const f64 y = n * (x - 2 * z[0] + z[1]) - a1 * z[2] - a2 * z[3]; z[1] = z[0]; z[0] = x; z[3] = z[2]; z[2] = y; x = y; } if (i > a + 200) top = std::max(top, std::fabs(x)); } }
    return db(top);
}
static int onset(const Sound& v, int ch, f32 share = .5f) { f32 top = 0; for (size_t i = ch; i < v.size(); i += 2) top = std::max(top, std::fabs(v[i])); for (size_t i = ch; i < v.size(); i += 2) if (std::fabs(v[i]) > share * top) return (int)(i / 2); return -1; }
static VoiceId play(const char* name, vec3 pos, bool loop = true, f32 gain = 1, f32 near_m = 2, f32 far_m = 1000, f32 reverb = 0) { return audio_play(audio_find(name), {.pos = pos, .gain = gain, .near_m = near_m, .far_m = far_m, .reverb = reverb, .loop = loop}); }
static VoiceId flat(const char* name, bool loop = true, f32 gain = 1, Bus bus = Bus::Sfx) { return audio_play(audio_find(name), {.spatial = false, .gain = gain, .reverb = 0, .bus = bus, .loop = loop}); }
static void clear() { audio_stop_all(0); roll(.02f); audio_listener({}, {}, {}); audio_master(1); for (int b = 0; b < (int)Bus::COUNT; b++) audio_bus_gain((Bus)b, 1); audio_room(80, .5f, .6f); roll(.3f); for (int i = 0; i < 80 && level(roll(.1f), 0) > -110; i++) {} }

// ---- the checks ----
static void basics() {
    clear(); const Sound none = roll(.5f); f32 top = 0; for (f32 x : none) top = std::max(top, std::fabs(x)); CHECK(top < 1e-6f, "silence is not silent: %g", top);
    flat("shot", false); Sound v = roll(.7f); const f32 l = pitch_level(v, 0, 1000, .05f, .45f); CHECK(std::fabs(l - db(A * .70711)) < .1f, "a plain sound plays at %.2f dB", l); CHECK(level(v, 0, .62f) < -100, "a one-shot does not end: %.1f", level(v, 0, .62f)); CHECK(onset(v, 0, .02f) < 110, "it starts %d samples late", onset(v, 0, .02f)); std::printf("  delay through the limiter %.1f ms\n", onset(v, 0, .02f) / 48.f);
    const VoiceId s = flat("stereo"); v = roll(1); CHECK(std::fabs(pitch_level(v, 0, 500, .1f) - db(A)) < .1f && pitch_level(v, 0, 700, .1f) < -80 && std::fabs(pitch_level(v, 1, 700, .1f) - db(A)) < .1f, "stereo sides are mixed up"); CHECK(audio_playing(s)); audio_stop(s, .02f); roll(.1f); CHECK(!audio_playing(s));
    // files at half the sample rate, pitch, and the loop point: 20 rounds without a click
    clear(); flat("t500half"); v = roll(2); CHECK(std::fabs(pitch_level(v, 0, 500, .1f) - db(A * .70711)) < .1f, "24 kHz file at %.2f", pitch_level(v, 0, 500, .1f)); CHECK(pitch_level(v, 0, 23500, .1f) < -70, "mirror tone at %.1f", pitch_level(v, 0, 23500, .1f));
    clear(); VoiceId t = audio_play(audio_find("t1000"), {.spatial = false, .pitch = 1.5f, .reverb = 0, .loop = true}); v = roll(4); const f32 hz = best_pitch(v, 0, 1200, 1800, .2f, 3.8f); CHECK(std::fabs(hz - 1500) < .5f, "1.5 times the pitch gives %.1f Hz", hz); audio_stop(t);
    clear(); flat("t200"); v = roll(20.5f); CHECK(dirt(v, .1f) < -75, "clicks at the loop point: %.1f dB", dirt(v, .1f)); std::printf("  twenty loop points: nothing above %.0f dB over 8 kHz\n", dirt(v, .1f));
    // variants: all of them, never the same twice in a row
    clear(); int last = -1, used = 0; for (int i = 0; i < 40; i++) { flat("var", false); const Sound q = roll(.07f); const f32 f[3] = {pitch_level(q, 0, 400, 0, .05f), pitch_level(q, 0, 800, 0, .05f), pitch_level(q, 0, 1600, 0, .05f)}; const int k = (int)(std::max_element(f, f + 3) - f); CHECK(k != last, "variant %d twice in a row", k); last = k; used |= 1 << k; } CHECK(used == 7, "not every variant is used");
    CHECK(std::fabs(audio_length(audio_find("shot")) - .5f) < .001f); CHECK(audio_find("no_such_sound") == 0 && audio_play(0, {}) == 0);
}
static void fades() {
    clear(); VoiceId v = audio_play(audio_find("t200"), {.spatial = false, .reverb = 0, .loop = true, .fade_in = .5f}); Sound a = roll(1); const f32 half = pitch_level(a, 0, 200, .20f, .30f), full = pitch_level(a, 0, 200, .7f, 1); CHECK(std::fabs(full - half - 6) < .7f, "half way in: %.1f dB below", full - half); audio_stop(v, .5f); Sound b = roll(.7f); CHECK(std::fabs(full - pitch_level(b, 0, 200, .2f, .3f) - 6) < .7f, "half way out"); CHECK(!audio_playing(v)); CHECK(dirt(a, .01f) < -70 && dirt(b, 0) < -70, "fades click: %.1f %.1f", dirt(a, .01f), dirt(b, 0));
    // everything that can change while a sound runs, changed in steps: no clicks
    clear(); audio_room(80, .5f, .6f); v = play("t200", {3, 0, -3}, true, 1, 2, 300, 1); roll(.3f); Rng r{3}; Sound all; for (int i = 0; i < 120; i++) { audio_update(v, {r.range(-9, 9), r.range(-1, 3), r.range(-9, 9)}, r.range(.1f, 1.2f), 1, r.f01()); if (i % 10 == 0) audio_listener({r.signed1(), 0, r.signed1()}, quat_yaw_pitch_roll(r.range(-3, 3), 0, 0), {}); if (i % 30 == 29) audio_room(r.range(5, 100), r.f01(), r.f01()); if (i % 25 == 24) audio_bus_gain(Bus::Sfx, r.range(.2f, 1)); const Sound q = roll(.05f); all.insert(all.end(), q.begin(), q.end()); }
    CHECK(dirt(all, .01f) < -52, "jumps in place, level, wall, head and room click: %.1f dB", dirt(all, .01f)); std::printf("  120 sudden changes of place, level, wall, head and room: nothing above %.0f dB over 8 kHz\n", dirt(all, .01f)); audio_stop(v, 0); CHECK(dirt(roll(.3f)) < -45, "a hard stop clicks");
}
static void space() {
    // left and right: level, delay, head shadow; the same power all around
    clear(); f32 lo[2][2], hi[2][2]; for (int s = 0; s < 2; s++) { const vec3 at{s ? 4.f : -4.f, 0, 0}; VoiceId a = play("t200", at), b = play("t6000", at); const Sound v = roll(.6f); for (int e = 0; e < 2; e++) { lo[s][e] = pitch_level(v, e, 200, .1f); hi[s][e] = pitch_level(v, e, 6000, .1f); } audio_stop(a, 0); audio_stop(b, 0); roll(.1f); }
    CHECK(std::fabs(lo[0][0] - lo[1][1]) < .1f && std::fabs(hi[0][1] - hi[1][0]) < .1f, "left and right are not mirror images"); CHECK(lo[1][1] - lo[1][0] > 9 && hi[1][1] - hi[1][0] > 17, "a sound from the right: %.1f dB louder there in the lows, %.1f in the highs", lo[1][1] - lo[1][0], hi[1][1] - hi[1][0]);
    std::printf("  from the side: %.1f dB difference between the ears at 200 Hz, %.1f dB at 6 kHz\n", lo[1][1] - lo[1][0], hi[1][1] - hi[1][0]);
    f32 mn = 99, mx = -99, front = 0, back = 0; for (int i = 0; i < 16; i++) { const f32 a = i * TAU / 16; VoiceId q = play("t200", {4 * std::sin(a), 0, -4 * std::cos(a)}), h = play("t6000", {4 * std::sin(a), 0, -4 * std::cos(a)}); const Sound v = roll(.4f); f64 p = 0, ph = 0; for (int e = 0; e < 2; e++) { p += std::pow(10., pitch_level(v, e, 200, .1f) / 10); ph += std::pow(10., pitch_level(v, e, 6000, .1f) / 10); } mn = std::min(mn, (f32)(10 * std::log10(p))); mx = std::max(mx, (f32)(10 * std::log10(p))); if (i == 0) front = (f32)(10 * std::log10(ph)); if (i == 8) back = (f32)(10 * std::log10(ph)); audio_stop(q, 0); audio_stop(h, 0); roll(.05f); }
    CHECK(mx - mn < .3f, "power around the head varies by %.2f dB", mx - mn); CHECK(front - back > 3, "a sound behind is only %.1f dB duller", front - back);
    int d[2]; for (int s = 0; s < 2; s++) { clear(); audio_play(audio_find("click"), {.pos = {s ? 5.f : -5.f, 0, 0}, .near_m = 5, .far_m = 1000, .reverb = 0}); const Sound v = roll(.1f); d[s] = onset(v, 1) - onset(v, 0); } CHECK(d[0] >= 26 && d[0] <= 36 && d[1] == -d[0], "delay between the ears %d and %d samples", d[0], d[1]); std::printf("  delay between the ears %.2f ms\n", d[0] / 48.f);
    // distance: 6 dB for every doubling, dull far away, nothing beyond the limit
    clear(); f32 l[5]; for (int i = 0; i < 5; i++) { VoiceId q = play("t500", {0, 0, -2.f * (f32)(1 << i)}); const Sound v = roll(.4f); l[i] = pitch_level(v, 0, 500, .1f); audio_stop(q, 0); roll(.05f); } for (int i = 1; i < 5; i++) CHECK(std::fabs(l[i - 1] - l[i] - 6.02f) < .35f, "%d m to %d m: %.2f dB", 1 << i, 2 << i, l[i - 1] - l[i]);
    f32 tilt[2]; for (int i = 0; i < 2; i++) { const f32 far = i ? 90.f : 3.f; VoiceId a = play("t200", {0, 0, -far}), b = play("t6000", {0, 0, -far}); const Sound v = roll(.4f); tilt[i] = pitch_level(v, 0, 200, .1f) - pitch_level(v, 0, 6000, .1f); audio_stop(a, 0); audio_stop(b, 0); roll(.05f); } CHECK(tilt[1] - tilt[0] > 6 && tilt[1] - tilt[0] < 20, "90 m of air take %.1f dB off the highs", tilt[1] - tilt[0]);
    CHECK(audio_play(audio_find("shot"), {.pos = {0, 0, -61}, .far_m = 60}) == 0, "started although too far away"); CHECK(audio_play(audio_find("shot"), {.pos = {0, 0, -55}, .far_m = 60}) != 0); clear(); VoiceId q = play("t500", {0, 0, -200}, true, 1, 2, 60); CHECK(q != 0, "a loop must always get its place"); CHECK(level(roll(.3f), 0) < -120, "audible beyond its range"); audio_update(q, {0, 0, -4}, 1, 1); roll(.2f); CHECK(level(roll(.3f), 0) > -36, "does not come back");
    // walls: quieter and much duller
    clear(); f32 w[3][2]; for (int i = 0; i < 3; i++) { VoiceId a = audio_play(audio_find("t200"), {.pos = {0, 0, -3}, .near_m = 3, .far_m = 500, .occlusion = .5f * i, .reverb = 0, .loop = true}), b = audio_play(audio_find("t6000"), {.pos = {0, 0, -3}, .near_m = 3, .far_m = 500, .occlusion = .5f * i, .reverb = 0, .loop = true}); const Sound v = roll(.5f); w[i][0] = pitch_level(v, 0, 200, .2f); w[i][1] = pitch_level(v, 0, 6000, .2f); audio_stop(a, 0); audio_stop(b, 0); roll(.05f); }
    std::printf("  behind a wall: lows %.1f dB, highs %.1f dB; half covered %.1f and %.1f\n", w[2][0] - w[0][0], w[2][1] - w[0][1], w[1][0] - w[0][0], w[1][1] - w[0][1]); CHECK(w[0][0] - w[2][0] > 8 && w[0][0] - w[2][0] < 14 && w[0][1] - w[2][1] > 35 && w[0][1] - w[1][1] > 8, "walls");
    // something fast comes and goes at 40 m/s
    clear(); q = audio_play(audio_find("t1000"), {.pos = {-80, 0, -6}, .near_m = 20, .far_m = 800, .reverb = 0, .loop = true, .doppler = 1}); Sound v; for (int i = 0; i < 240; i++) { audio_update(q, {-80 + 40.f * i / 60.f, 0, -6}, 1, 1); const Sound c = roll(1 / 60.f, 800); v.insert(v.end(), c.begin(), c.end()); } const f32 in = best_pitch(v, 0, 850, 1200, .5f, 1.2f), out = best_pitch(v, 1, 850, 1200, 2.8f, 3.6f);
    CHECK(std::fabs(in - 1132) < 6 && std::fabs(out - 895.6f) < 6, "doppler %.1f and %.1f Hz", in, out); std::printf("  1000 Hz passing at 40 m/s: %.0f Hz coming, %.0f Hz going (physics: 1132 and 896); nothing above %.0f dB over 8 kHz\n", in, out, dirt(v, .1f)); CHECK(dirt(v, .1f) < -58, "the moving tone is rough: %.1f", dirt(v, .1f));
}
static void crowded() {
    clear(); std::vector<VoiceId> ids; for (int i = 0; i < 60; i++) ids.push_back(flat(strf("many%d", i + 100).c_str(), true, i == 7 || i == 33 ? .25f : .5f + .01f * i)); Sound v = roll(.6f); AudioStats a = audio_stats(); CHECK(a.voices == 48 && a.waiting == 12, "%d voices, %d waiting", a.voices, a.waiting);
    for (int i : {7, 33}) CHECK(pitch_level(v, 0, 300.f + 50.f * i, .1f) > db(.02 * .25 * .7071) - .5f, "important sound %d was dropped", i);
    for (int i = 59; i >= 40; i--) audio_stop(ids[i], .05f);
    v = roll(.5f); a = audio_stats(); CHECK(a.voices == 40 && a.waiting == 0, "%d voices, %d waiting after some have ended", a.voices, a.waiting); CHECK(pitch_level(v, 0, 300, .2f) > db(.02 * .5 * .7071) - .5f, "a waiting sound does not come back"); CHECK(dirt(v, .01f) < -62, "voices click when they swap: %.1f", dirt(v, .01f));
    // the table: 224 places; loops always keep theirs, a small sound makes room for an important one
    clear(); int got = 0; for (int i = 0; i < 230; i++)
        got += audio_play(audio_find("shot"), {.spatial = false, .gain = .01f, .reverb = 0, .priority = 20}) != 0;
    CHECK(got == 224, "%d places", got); const VoiceId first = audio_play(audio_find("shot"), {.spatial = false, .gain = 1, .reverb = 0, .priority = 200}); roll(.01f); const VoiceId second = audio_play(audio_find("shot"), {.spatial = false, .gain = 1, .reverb = 0, .priority = 200}); CHECK(first == 0 && second != 0, "no room was made"); v = roll(.2f); CHECK(pitch_level(v, 0, 1000, .05f) > -24, "and it is not heard: %.1f", pitch_level(v, 0, 1000, .05f));
    // layers that must stay together
    clear(); const VoiceId m = flat("t500", true, .5f, Bus::Music); roll(.313f); audio_play(audio_find("t500half"), {.spatial = false, .gain = .5f, .reverb = 0, .bus = Bus::Music, .loop = true, .sync = m}); v = roll(6); const f32 both = pitch_level(v, 0, 500, 4, 6); CHECK(std::fabs(both - db(A * .70711)) < .03f, "two equal layers add up to %.2f dB", both); std::printf("  a layer added later is in step: %.3f dB off after 6 s\n", both - db(A * .70711));
    // identifiers of sounds that are over do nothing to the next one in the same place
    clear(); std::set<VoiceId> seen; const VoiceId old = flat("var", false); roll(.2f); CHECK(!audio_playing(old)); for (int i = 0; i < 500; i++) { const VoiceId n = flat("var", false, .05f); CHECK(n && n != old && !seen.count(n), "identifier used twice"); seen.insert(n); audio_stop(old, 0); audio_update(old, {}, 9, 9); if (i % 40 == 39) roll(.12f); }
}
static void levels() {
    // volume sliders
    clear(); flat("t500", true, 1, Bus::Music); flat("t1000", true, 1, Bus::Weapons); roll(.2f); audio_bus_gain(Bus::Music, 0); roll(.4f); Sound v = roll(.4f); CHECK(pitch_level(v, 0, 500) < -100 && pitch_level(v, 0, 1000) > -24, "the music slider: %.1f and %.1f", pitch_level(v, 0, 500), pitch_level(v, 0, 1000)); audio_master(0); v = roll(.5f); CHECK(level(v, 0, .4f) < -90, "the main slider"); CHECK(dirt(v, .01f) < -60, "it clicks: %.1f", dirt(v, .01f));
    // an explosion nearby: the world gets quiet and dull, the interface does not, and it comes back
    clear(); flat("t500", true, .3f); flat("t6000", true, .3f); flat("t1000", true, .3f, Bus::Ui); roll(.3f); const Sound a = roll(.3f); audio_duck(1, 2); v = roll(4.5f); const f32 low = pitch_level(v, 0, 500, .2f, .5f) - pitch_level(a, 0, 500), high = pitch_level(v, 0, 6000, .2f, .5f) - pitch_level(a, 0, 6000), ui = pitch_level(v, 0, 1000, .2f, .5f) - pitch_level(a, 0, 1000), over = pitch_level(v, 0, 6000, 3.6f, 4.5f) - pitch_level(a, 0, 6000);
    std::printf("  a blast next to you: lows %.1f dB, highs %.1f, interface %.1f, ringing at %.0f dB; after 4 s %.1f\n", low, high, ui, pitch_level(v, 0, 5150, .3f, .7f), over); CHECK(low < -9 && high < -30 && std::fabs(ui) < .2f && std::fabs(over) < .3f, "duck"); CHECK(pitch_level(v, 0, 5150, .3f, .7f) > -52 && pitch_level(v, 0, 5150, .3f, .7f) < -34 && pitch_level(v, 0, 5150, 4, 4.5f) < -70, "ringing"); CHECK(dirt(v, 0, .3f) < pitch_level(a, 0, 6000) - 20, "the muffling clicks");
    clear(); flat("t500", true, .3f); roll(.3f); audio_duck(.3f, .5f); v = roll(.6f); CHECK(pitch_level(v, 0, 5150, .1f, .5f) < -80, "a near miss must not ring");
    // far too loud: never over the limit, never broken, and back to normal afterwards
    clear(); g_peak = 0; flat("t500", true, .1f, Bus::Ui); roll(.3f); const f32 before = pitch_level(roll(.3f), 0, 500); for (int i = 0; i < 48; i++) flat("loud", false, 2); v = roll(.5f); const AudioStats s = audio_stats(); roll(1.2f); const f32 after = pitch_level(roll(.3f), 0, 500); std::printf("  48 square waves at full scale: peak %.2f dB, held down by %.0f dB, afterwards %.2f dB off\n", db(g_peak), -s.reduction_db, after - before); CHECK(g_peak <= .8915f, "peak %.4f", g_peak); CHECK(level(v, 0, .1f, .4f) > -6, "and still loud"); CHECK(std::fabs(after - before) < .5f, "the limiter does not let go: %.2f", after - before);
    clear(); g_peak = 0; for (int i = 0; i < 30; i++) { flat("click", false, 8); roll(.021f, 77); } CHECK(g_peak <= .8915f, "sharp peaks reach %.4f", g_peak);
}
// The program sets the saved volumes first and starts the sound afterwards.
static void early() {
    audio_shutdown(); audio_master(.5f); audio_bus_gain(Bus::Music, .25f); audio_init(false); const VoiceId m = flat("t500", true, 1, Bus::Music); const f32 music = pitch_level(roll(.5f), 0, 500, .1f) - db(A * .70711); audio_stop(m, .01f); roll(.1f); flat("t1000"); const f32 rest = pitch_level(roll(.5f), 0, 1000, .1f) - db(A * .70711);
    std::printf("  volumes set before the start: main one half, music a quarter -> music %.1f dB, the rest %.1f dB\n", music, rest); CHECK(std::fabs(music + 18.06f) < .1f && std::fabs(rest + 6.02f) < .1f, "the saved volumes are lost: %.2f and %.2f", music, rest);
}
static void rooms() {
    struct { const char* name; f32 size, wet, damp, lo, hi; } R[] = {{"store hall", 92, .52f, .60f, 1.8f, 3.2f}, {"dock", 44, .56f, .36f, 1.3f, 2.8f}, {"workshop", 25, .52f, .30f, .9f, 2.2f}, {"small office", 6, .35f, .5f, .4f, 1.1f}, {"parking lot", 135, .17f, .88f, 0, 9}}; f32 wet[5];      // the first three and the last are what the soundscape uses
    for (int k = 0; k < 5; k++) {
        clear(); audio_room(R[k].size, R[k].wet, R[k].damp); roll(.2f); for (int i = 0; i < 40; i++) roll(.1f); audio_play(audio_find("click"), {.pos = {0, 0, -3}, .near_m = 3, .far_m = 500, .reverb = 1}); const Sound v = roll(6); std::vector<f64> e(v.size() / 2 + 1, 0); for (i64 i = (i64)v.size() / 2 - 1; i >= 0; i--) e[i] = e[i + 1] + v[2 * i] * v[2 * i] + v[2 * i + 1] * v[2 * i + 1];
        const size_t s = 1500; auto when = [&](f64 d) { for (size_t i = s; i < e.size(); i++) if (e[i] < e[s] * std::pow(10., -d / 10)) return (f64)(i - s) / FS; return 9.; }; const f64 t = 2 * (when(35) - when(5)); wet[k] = (f32)(10 * std::log10(e[s] / (e[0] - e[s])));
        // a tail that sings has a strong echo of itself at some short distance
        f64 e0 = 0, worst = 0; const size_t a = 48000 / 2, n = 12000; for (size_t i = a; i < a + n; i++) e0 += v[2 * i] * v[2 * i]; for (int lag = 60; lag < 3000; lag++) { f64 c = 0; for (size_t i = a; i < a + n; i++) c += v[2 * i] * v[2 * (i + lag)]; worst = std::max(worst, std::fabs(c) / std::max(e0, 1e-20)); }
        std::printf("  %-12s dies away in %.2f s (60 dB), room %.1f dB against the direct sound, strongest repetition %.2f\n", R[k].name, t, wet[k], worst); CHECK(t > R[k].lo && t < R[k].hi, "%s: %.2f s", R[k].name, t); CHECK(worst < .35, "%s: the tail sings: %.2f", R[k].name, worst); CHECK(level(v, 0, 5.8f) < -80, "%s never gets quiet", R[k].name);
    }
    CHECK(wet[0] - wet[4] > 8, "outside is only %.1f dB drier than the hall", wet[0] - wet[4]);
    // from the hall through a door: the old tail rings out, nothing pops
    clear(); audio_room(90, .55f, .55f); VoiceId v = play("t200", {0, 0, -3}, true, .6f, 3, 500, 1); roll(1.5f); audio_stop(v, .05f); roll(.1f); const f32 a = level(roll(.05f), 0); audio_room(8, .3f, .7f); const Sound b = roll(.6f); CHECK(level(b, 0, 0, .05f) > a - 4, "the hall is cut off: %.1f then %.1f", a, level(b, 0, 0, .05f)); CHECK(dirt(b) < -60, "changing rooms pops: %.1f", dirt(b));
}
static void nonsense() {
    clear(); const f32 nan = std::nanf(""), inf = INFINITY; const SoundId t = audio_find("t500"); for (f32 x : {nan, inf, -inf}) { CHECK(!audio_play(t, {.pos = {x, 0, 0}}) && !audio_play(t, {.gain = x}) && !audio_play(t, {.pitch = x}) && !audio_play(t, {.near_m = x}), "broken numbers were accepted"); }
    const VoiceId v = play("t500", {0, 0, -2}); for (f32 x : {nan, inf}) { audio_update(v, {x, x, x}, x, x, x); audio_listener({x, x, x}, {x, x, x, x}, {}); audio_room(x, x, x); audio_master(x); audio_bus_gain(Bus::Sfx, x); audio_duck(x, x); } audio_update(v, {0, 0, 0}, 1e30f, 1e30f, 50); audio_play(t, {.pos = {}, .gain = 1e20f, .pitch = 1e9f, .near_m = 0, .far_m = 0, .reverb = 1e9f}); audio_room(-5, -5, -5); audio_room(1e9f, 1e9f, 1e9f); g_bad = false; roll(1); CHECK(!g_bad, "broken numbers come out");
    clear(); play("t500", {0, 0, -2}); CHECK(std::fabs(pitch_level(roll(.5f), 0, 500, .1f) - db(A * .70711)) < .3f, "the mixer has not recovered: %.1f", pitch_level(roll(.5f), 0, 500, .1f));
    // odd block sizes give the same sound as even ones
    clear(); play("t500", {2, 0, -2}); Sound a = roll(.4f, 7), b = roll(.4f, 4096); CHECK(std::fabs(level(a, 0, .1f) - level(b, 0, .1f)) < .05f && dirt(a, .05f) < -70, "blocks of 7: %.2f and %.2f, dirt %.1f", level(a, 0, .1f), level(b, 0, .1f), dirt(a, .05f)); audio_mix(nullptr, 0);
}
// The game thread and the sound thread at full speed, then starting and stopping the whole mixer under a running sound thread.
static void stress(f32 seconds) {
    std::atomic<bool> stop{false}; std::atomic<bool> bad{false}; std::atomic<i64> frames{0}; std::thread mixer([&] { std::vector<f32> b(2048); Rng r{5}; while (!stop) { const int n = r.irange(1, 1024); audio_mix(b.data(), n); for (int i = 0; i < 2 * n; i++) if (!std::isfinite(b[i]) || std::fabs(b[i]) > .9f) bad = true; frames += n; } });
    Rng r{9}; const char* names[] = {"t200", "t500half", "noise", "shot", "click", "var", "loud", "stereo"}; std::vector<VoiceId> ids; const auto t0 = std::chrono::steady_clock::now(); i64 calls = 0;
    while (std::chrono::duration<f32>(std::chrono::steady_clock::now() - t0).count() < seconds) {
        for (int i = 0; i < 60; i++, calls++) { const vec3 p{r.range(-50, 50), r.range(-2, 8), r.range(-50, 50)}; switch (r.irange(0, 9)) {
            case 0: case 1: case 2: { const VoiceId v = audio_play(audio_find(names[r.irange(0, 7)]), {.pos = p, .spatial = r.chance(.8f), .gain = r.f01(), .pitch = r.range(.4f, 2), .occlusion = r.f01(), .loop = r.chance(.3f), .doppler = r.f01(), .fade_in = r.chance(.2f) ? .05f : 0, .sync = ids.empty() ? 0 : ids[r.irange(0, (i32)ids.size() - 1)]}); if (v) ids.push_back(v); } break;
            case 3: case 4: case 5: if (!ids.empty()) audio_update(ids[r.irange(0, (i32)ids.size() - 1)], p, r.f01(), r.range(.5f, 2), r.f01()); break;
            case 6: if (!ids.empty()) { const int k = r.irange(0, (i32)ids.size() - 1); audio_stop(ids[k], r.f01() * .1f); ids[k] = ids.back(); ids.pop_back(); } break;
            case 7: audio_listener(p, quat_yaw_pitch_roll(r.range(-3, 3), r.signed1(), 0), {}); break; case 8: if (r.chance(.1f)) audio_room(r.range(4, 120), r.f01(), r.f01()); if (r.chance(.05f)) audio_duck(r.f01(), r.f01()); break; default: (void)audio_stats(); if (r.chance(.01f)) audio_stop_all(.01f); } }
        if (ids.size() > 400) ids.erase(ids.begin(), ids.begin() + 200);
        std::this_thread::sleep_for(std::chrono::microseconds(200));
    }
    int restarts = 0; for (; restarts < 12; restarts++) { audio_shutdown(); audio_init(false); audio_play(audio_find("t500"), {.spatial = false, .loop = true}); std::this_thread::sleep_for(std::chrono::milliseconds(3)); }
    stop = true; mixer.join(); CHECK(!bad, "broken sound under load"); std::printf("  two threads: %lld calls against %.0f s of sound, %d restarts under a running sound thread\n", (long long)calls, (f64)frames / 48000., restarts);
}
static void cost() {
    clear(); audio_room(90, .55f, .55f); Rng r{4}; const char* names[] = {"noise", "t500half", "t1000", "t6000", "stereo"}; std::vector<VoiceId> v; std::vector<vec3> p; for (int i = 0; i < 80; i++) { p.push_back({r.range(-20, 20), 0, r.range(-20, 20)}); v.push_back(audio_play(audio_find(names[i % 5]), {.pos = p.back(), .gain = .2f, .pitch = r.range(.9f, 1.1f), .near_m = 4, .far_m = 200, .occlusion = i % 3 * .3f, .loop = true, .doppler = 1})); }
    f64 best = 1e9; for (int k = 0; k < 8; k++) { if (k % 2) audio_room(20, .4f, .4f); else audio_room(90, .55f, .55f); f64 used = 0; for (int i = 0; i < 60; i++) { for (size_t q = 0; q < v.size(); q++) { p[q].x += r.signed1() * .2f; audio_update(v[q], p[q], .2f, 1, .3f); } std::vector<f32> out(1600); const f64 t = cpu_ms(); audio_mix(out.data(), 800); used += cpu_ms() - t; } best = std::min(best, used); }
    const AudioStats a = audio_stats(); std::printf("  48 moving voices and two rooms: %.2f %% of one core (%d mixed, %d waiting)\n", best / 10, a.voices, a.waiting); CHECK(a.voices == 48); CHECK(best < 30, "%.1f ms for a second of sound", best);
}
// The real files: complete, undamaged, small enough, loops closed.
static void library() {
    vfs_init(BF_DEV_DATA_DIR, nullptr); const auto files = vfs_list("snd", ".bfw"); u64 bytes = 0; std::map<std::string, int> names; f64 seconds = 0; f32 worst_seam = 0, hot = -99; std::string seam_name, hot_name; int loops = 0, streams = 0;
    for (const std::string& f : files) {
        std::vector<u8> raw; SoundData d; if (!vfs_read(f, raw) || !sound_parse(raw, d)) { CHECK(false, "%s is damaged", f.c_str()); continue; }
        BfwHeader h; std::memcpy(&h, raw.data(), sizeof h); bytes += raw.size(); seconds += d.seconds(); streams += d.stream; std::string n = f.substr(4, f.size() - 8); std::vector<i16> x(d.frames * d.channels);
        if (d.stream) { for (i64 pg = 0; pg * ADPCM_FRAMES < d.frames; pg++) for (int c = 0; c < d.channels; c++) { i16 t[ADPCM_FRAMES]; adpcm_decode(d.packed.data() + (pg * d.channels + c) * ADPCM_BLOCK, t, 1); for (i64 i = 0; i < std::min<i64>(ADPCM_FRAMES, d.frames - pg * ADPCM_FRAMES); i++) x[(pg * ADPCM_FRAMES + i) * d.channels + c] = t[i]; } } else std::memcpy(x.data(), d.at(0), x.size() * 2);
        int top = 0; for (i16 q : x) top = std::max(top, std::abs((int)q)); CHECK(std::fabs(db(top / 32768.) - db(h.peak)) < (h.codec ? 2.6f : .1f), "%s: decoded peak %.2f dB, the file says %.2f", n.c_str(), db(top / 32768.), db(h.peak)); if (db(h.peak * h.gain) > hot) { hot = db(h.peak * h.gain); hot_name = n; } CHECK(d.loop == (n.find("_loop") != n.npos || n.rfind("music_", 0) == 0), "%s: loop flag", n.c_str());
        if (d.loop) {                                       // the step over the seam against the biggest steps elsewhere
            loops++; const int ch = d.channels; f32 seam = 0; for (int c = 0; c < ch; c++) { std::vector<int> s; for (i64 i = d.loop_start + 1; i < d.loop_end; i++) s.push_back(std::abs(x[i * ch + c] - x[(i - 1) * ch + c])); const size_t k = s.size() - s.size() / 1000 - 1; std::nth_element(s.begin(), s.begin() + (i64)k, s.end()); seam = std::max(seam, std::abs(x[d.loop_start * ch + c] - x[(d.loop_end - 1) * ch + c]) / (f32)std::max(s[k], 1)); } if (seam > worst_seam) { worst_seam = seam; seam_name = n; } CHECK(seam < 1.5f, "%s jumps at the loop point (%.2f of its usual largest step)", n.c_str(), seam);
        }
        const size_t u = n.rfind('_'); if (u != n.npos && u + 1 < n.size() && std::all_of(n.begin() + (i64)u + 1, n.end(), [](char c) { return c >= '0' && c <= '9'; })) n.resize(u); names[n]++;
    }
    std::printf("  %zu files, %zu names, %.0f s, %.1f MB, %d loops, %d streamed; largest step at a loop point %.2f (%s)\n", files.size(), names.size(), seconds, bytes / 1e6, loops, streams, worst_seam, seam_name.c_str()); std::printf("  loudest sample at play level %.1f dB (%s); the ears' pan law takes 3 dB off, the limiter the rest\n", hot, hot_name.c_str()); CHECK(hot < 6.5f, "%s reaches %.1f dB", hot_name.c_str(), hot);
    CHECK(files.size() > 1000 && bytes < 80'000'000, "%.1f MB", bytes / 1e6);      // 60 MB was enough for eleven guns, 72 for 29 of them, every map brings a few of its own
    // every name the asset list asks for
    std::vector<u8> doc; if (file_read(std::string(BF_DEV_DATA_DIR) + "/../docs/ASSETS.md", doc)) {
        std::string t((const char*)doc.data(), doc.size()); const size_t a = t.find("\n## Sounds"); size_t b = t.find("\n## ", a + 5); if (b == t.npos) b = t.size(); int asked = 0; std::string w; const char* guns[] = {"pistol", "mpistol", "revolver", "smg", "rifle", "hrifle", "shotgun", "lmg", "sniper", "crossbow", "blaster", "double", "burst", "marksman", "autoshotgun", "minigun", "heavypistol", "carbine", "lightmg", "lever", "heavysniper", "quietpistol", "drumsmg", "burstrifle", "hunting", "semisniper", "heavymg"}; std::set<std::string> missing; const std::set<std::string> loud{"double", "autoshotgun", "minigun", "heavypistol", "lever", "heavysniper", "quietpistol", "semisniper", "heavymg"};      // no silencer fits on these
        for (size_t i = t.find('\n', a + 1); a != t.npos && i < b; i++) { const char c = t[i]; if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_') { w += c; continue; } if (w.find('_') != w.npos && w[0] != '_') { asked++; if (!names.count(w)) missing.insert(w); } else if (w.size() > 3 && w[0] == '_' && !(w[1] >= '0' && w[1] <= '9')) for (const char* g : guns) { if (w == "_fire_sup" && loud.count(g)) continue; asked++; if (!names.count(g + w)) missing.insert(g + w); } w.clear(); }
        std::string all; for (const std::string& m : missing) all += m + " "; std::printf("  the asset list asks for %d names, missing: %s\n", asked, all.empty() ? "none" : all.c_str()); CHECK(asked > 120 && missing.empty(), "%s", all.c_str());
    }
}
// Files with flipped bytes and cut ends must be refused or harmless.
static void damaged() {
    vfs_init(BF_DEV_DATA_DIR, nullptr); Rng r{77}; int refused = 0, taken = 0; for (const char* n : {"snd/drip_0.bfw", "snd/buzz_loop.bfw", "snd/ui_tick.bfw"}) { std::vector<u8> good; if (!vfs_read(n, good) || good.size() < 100 || good.size() > 60000) continue;
        for (int i = 0; i < 6000; i++) { std::vector<u8> f = good; const int k = r.irange(1, 4); for (int j = 0; j < k; j++) f[r.chance(.8f) ? (size_t)r.irange(0, 63) : r.next() % f.size()] = (u8)r.next(); if (r.chance(.2f)) f.resize(r.next() % f.size()); SoundData d; if (!sound_parse(f, d)) { refused++; continue; } taken++;
            CHECK(d.frames > 0 && d.loop_end > d.loop_start && d.loop_end <= d.frames && std::isfinite(d.gain) && d.gain <= 16 && (d.stream ? d.packed.size() >= (size_t)((d.frames + 511) / 512) * d.channels * ADPCM_BLOCK : d.pcm.size() == (size_t)(d.frames + 16) * d.channels), "a damaged file was believed"); } }
    std::printf("  damaged files: %d refused, %d with harmless changes\n", refused, taken); CHECK(refused > 1000);
}

int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Error); const std::string only = argc > 1 ? argv[1] : ""; const auto want = [&](const char* n) { return only.empty() || only == n; };
    const char* base = std::getenv("BF_AUDIO_TMP"); g_dir = fs::path(base ? base : fs::temp_directory_path().string()) / strf("bf_test_audio_%d", (int)getpid()); make_tones(); if (!vfs_init(g_dir.string().c_str(), nullptr) || !audio_init(false)) { std::printf("cannot start\n"); return 1; }
    const struct { const char* name; void (*run)(); } T[] = {{"basics", basics}, {"fades", fades}, {"space", space}, {"crowded", crowded}, {"levels", levels}, {"early", early}, {"rooms", rooms}, {"nonsense", nonsense}, {"cost", cost}}; for (auto& t : T) if (want(t.name)) { std::printf("%s\n", t.name); t.run(); CHECK(!g_bad, "broken numbers in the sound"); }
    if (want("stress")) { std::printf("stress\n"); stress(1.5f); } audio_shutdown(); { f32 b[8] = {1, 1, 1, 1, 1, 1, 1, 1}; audio_mix(b, 4); CHECK(b[0] == 0 && b[7] == 0, "without a mixer there must be silence"); }
    std::error_code ec; fs::remove_all(g_dir, ec); if (want("library")) { std::printf("library\n"); library(); } if (want("damaged")) { std::printf("damaged\n"); damaged(); }
    std::printf(g_fail ? "%d of %d checks failed\n" : "audio ok (%d failed of %d checks)\n", g_fail, g_checks); return g_fail ? 1 : 0;
}
