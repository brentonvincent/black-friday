// The walkie-talkie, measured. No sound device is opened here, no microphone and no loudspeaker: everybody who talks is made up (src/voice/pretend.h), rooms and lines are made up too, and time runs as fast as the processor can.
//   test_voice                                        everything, about a minute
//   test_voice private sources hints codec mic line rooms damage cost      only these parts
// private and sources guard the first rule of this module: nobody's microphone is ever opened before he presses the key himself, with somebody else in the room, and nothing is kept.
#include "voice/voice.h"
#include "voice_sim.h"
#include <algorithm>
#include <ctime>
#include <deque>
#include <filesystem>
#include <new>
using namespace bf; using namespace kit; namespace fs = std::filesystem;
static int g_checks = 0, g_fail = 0;
__attribute__((format(printf, 1, 2))) static void say(const char* f, ...) { va_list a; va_start(a, f); std::vprintf(f, a); va_end(a); std::printf("\n"); std::fflush(stdout); }
#define CHECK(x, ...) do { g_checks++; if (!(x)) { g_fail++; std::printf("FAIL test_voice.cpp:%d %s  ", __LINE__, #x); say(__VA_ARGS__); } } while (0)
static f64 cpu_ms() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return (f64)t.tv_sec * 1e3 + (f64)t.tv_nsec * 1e-6; }

// ---- who asks for memory? ----
static thread_local int t_asked = 0;
// noinline: the compiler must not see that these are malloc and free, or it warns about every vector
[[gnu::noinline]] void* operator new(size_t n) { t_asked++; if (void* p = std::malloc(n ? n : 1)) return p; throw std::bad_alloc(); }
[[gnu::noinline]] void operator delete(void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete(void* p, size_t) noexcept { std::free(p); }

// ---- people and noises ----
static const std::vector<std::pair<std::string, V>>& people() {        // about nine seconds of each, 48 kHz, at -20 dB
    static const auto all = [] { std::vector<std::pair<std::string, V>> r; const f32 P[] = {100, 132, 176, 236}, T[] = {1.06f, 1, .9f, .84f}; for (int i = 0; i < 4; i++) r.push_back({strf("made up, %.0f Hz", P[i]), made_up(48000, P[i], 40 + (u64)i, 9, T[i])}); if (const V& v = real_voice(); !v.empty()) r.push_back({"a real voice", v}); return r; }(); return all;
}
static V hiss(size_t n, f32 level_db, u64 seed = 9) { V x(n); Rng r(seed); const f32 g = lin(level_db) * 1.73f; for (f32& v : x) v = r.signed1() * g; return x; }
static V fan(size_t n, f32 level_db) {                      // a computer's fan: rushing, dull, with two hums in it
    V x(n); Rng r(4); f32 a = 0, b = 0; for (size_t i = 0; i < n; i++) { a += .07f * (r.signed1() - a); b += .3f * (r.signed1() - b); const f32 t = (f32)i / 48000; x[i] = a * 3 + b * .5f + .25f * std::sin(TAU * 118 * t) + .1f * std::sin(TAU * 590 * t); } const f32 g = lin(level_db) / rms(x.data(), n); for (f32& v : x) v *= g; return x;
}
static V breath(size_t n, f32 level_db) {                   // in and out, right into the microphone
    V x(n); Rng r(6); f32 a = 0, b = 0; for (size_t i = 0; i < n; i++) { const f32 t = std::fmod((f32)i / 48000, 3.2f), e = t < 1.1f ? std::sin(PI * t / 1.1f) : t > 1.5f && t < 2.9f ? .7f * std::sin(PI * (t - 1.5f) / 1.4f) : 0.f, w = r.signed1(); a += .25f * (w - a); b += .03f * (a - b); x[i] = (a - b) * e * e; } f32 top = 0; for (size_t i = 0; i + 4800 < n; i += 4800) top = std::max(top, rms(&x[i], 4800)); for (f32& v : x) v *= lin(level_db) / top; return x;
}
static V typing(size_t n, f32 level_db) {                   // a loud keyboard beside the microphone: eight strokes a second, each a knock and a rattle
    V x(n, 0.f); Rng r(12); for (size_t at = 4800; at + 4800 < n; at += (size_t)(48000 * (.06f + .13f * r.f01()))) { const f32 f = 180 + 260 * r.f01(), f2 = 1800 + 2600 * r.f01(), g = .5f + .5f * r.f01(); for (size_t k = 0; k < 4000; k++) { const f32 t = (f32)k / 48000; x[at + k] += g * (std::sin(TAU * f * t) * std::exp(-t * 90) + .8f * std::sin(TAU * f2 * t) * std::exp(-t * 160) + .7f * r.signed1() * std::exp(-t * 220)); } }
    f32 top = 0; for (f32 v : x) top = std::max(top, std::fabs(v)); for (f32& v : x) v *= lin(level_db) / top; return x;
}
static V plus(V a, const V& b) { a.resize(std::max(a.size(), b.size()), 0.f); for (size_t i = 0; i < b.size(); i++) a[i] += b[i]; return a; }
static V loudly(V a, f32 more_db) { for (f32& v : a) v = clampf(v * lin(more_db), -1, 1); return a; }
static f32 top_of(const V& x) { f32 t = 0; for (f32 v : x) t = std::max(t, std::isfinite(v) ? std::fabs(v) : 99.f); return t; }

// ---- 1. the microphone belongs to the player ----
struct Counting final : MicSource {                         // stands where the real one would be and counts
    struct Book { std::atomic<int> opened{0}, closed{0}, read{0}, asked{0}; std::atomic<bool> open{false}, broken{false}; }; Book& b; f64 from = 0; u64 n = 0; std::unique_ptr<voice::Babble> talker = std::make_unique<voice::Babble>(48000.f, 120.f, 7, 1.f);
    explicit Counting(Book& book) : b(book) {}
    bool open(const std::string&, std::string&) override { b.opened++; b.open = true; from = time_now(); n = 0; return true; }
    int read(f32* x, int most) override { b.read++; if (!b.open) b.broken = true; const u64 due = (u64)((time_now() - from) * 48000); const int c = (int)std::min<u64>(due > n ? due - n : 0, (u64)most); for (int i = 0; i < c; i++) x[i] = talker->next() * .4f; n += (u64)c; return c; }
    void close() override { b.closed++; if (!b.open) b.broken = true; b.open = false; }
    std::vector<std::string> names() override { b.asked++; return {"Desk", "Headset"}; }
};
static std::atomic<int> g_sent{0}; static void count_sent(const void*, size_t) { g_sent++; }
static void test_private() {
    Counting::Book b; voice_ears(false); voice_start(std::make_unique<Counting>(b), count_sent); VoiceWant w; w.me = 0; int before = 0;
    auto run = [&](f32 seconds) { VoiceNow r; for (f64 end = time_now() + seconds; time_now() < end;) { r = voice_frame(w, .005f); w.hit = false; sleep_seconds(.005); } return r; };
    auto press = [&](f32 seconds) { w.key = w.hit = true; const VoiceNow r = run(seconds); return r; }; auto let_go = [&](f32 seconds) { w.key = false; return run(seconds); };
    auto never = [&](const char* where) { CHECK(b.opened == before, "the microphone was opened %s", where); CHECK(!b.open, "%s", where); before = b.opened; };
    run(.2f); never("in the menu"); press(.4f); let_go(.1f); never("by the key in the menu, outside a room");
    w.room = true; run(.2f); press(.4f); let_go(.1f); never("by the key while alone in a room");
    w.key = w.hit = true; run(.1f); w.others = true; run(.4f); never("because somebody came in while the key was held down"); let_go(.05f);
    run(.5f); never("because somebody else is in the room"); w.always = true; run(.4f); never("because the open line is chosen in the settings"); w.always = false;
    w.list = true; run(.2f); w.list = false; run(.1f); never("to read the names of the microphones"); CHECK(voice_mics().size() == 2, "names of the microphones"); w.mic = "Headset"; run(.2f); never("by choosing another microphone"); w.gain = 2; w.volume = .5f; w.muted = 2; run(.1f); never("by the sliders or by muting"); w.muted = 0;
    { u8 junk[120]; Rng r(5); for (int i = 0; i < 200; i++) { for (u8& v : junk) v = (u8)r.next(); junk[0] &= ~7; voice_take(1, junk, 1 + r.next() % 119, time_now()); } run(.3f); never("by something that came over the network"); }
    w.on = false; press(.3f); let_go(.1f); never("by the key while the walkie-talkie is switched off"); w.on = true; run(.2f); never("by switching the walkie-talkie on"); CHECK(g_sent == 0, "%d packets went out although nobody talked", (int)g_sent);
    say("  nobody has pressed the key with somebody else in the room: opened %d times, read %d times, %d packets", (int)b.opened, (int)b.read, (int)g_sent); CHECK(b.read == 0, "it was read");

    VoiceNow r = press(.8f); CHECK(b.opened == 1 && b.open && r.mine, "his own key opens it once: opened %d, open %d, talking %d", (int)b.opened, (int)b.open, r.mine); CHECK(g_sent > 5, "and his voice goes out: %d packets", (int)g_sent);
    let_go(.6f); int sent = g_sent; r = run(.8f); CHECK(g_sent == sent && !r.mine, "nothing goes out after the key is up: %d packets more", g_sent - sent);
    press(.5f); let_go(.1f); CHECK(b.opened == 1 && b.open, "the second time it is ready at once");
    auto closed = [&](const char* why) { CHECK(!b.open && b.closed == b.opened, "the microphone stays open %s", why); before = b.opened; sent = g_sent; }; auto talk_again = [&] { press(.4f); CHECK(b.open && b.opened == before + 1, "it opens again"); };
    w.others = false; run(.3f); closed("although he is alone again"); w.others = true; run(.4f); never("because somebody came back"); talk_again();
    w.room = false; run(.3f); closed("although he has left the room"); w.room = true; run(.4f); never("in the next room"); CHECK(g_sent == sent, "packets in the next room"); let_go(.05f); talk_again();
    w.on = false; run(.3f); closed("although he has switched the walkie-talkie off"); w.on = true; run(.4f); never("by switching it on again, the key still down"); let_go(.05f);
    w.key = w.hit = true; run(.1f); r = let_go(.8f); CHECK(r.open && b.open && r.mine, "a short tap opens the line: open %d, talking %d", r.open, r.mine); w.others = false; r = run(.3f); CHECK(!r.open, "the line stays open for the next one who comes in"); closed("with the open line, although he is alone"); w.others = true; r = run(.4f); never("after a tap from before"); CHECK(!r.open, "nor the line");
    w.hold = w.key = w.hit = true; run(.1f); r = let_go(.8f); CHECK(!r.open && !r.mine, "with the button of the controller, let go early, no line stays open: open %d, talking %d", r.open, r.mine); w.hold = false; w.key = w.hit = true; run(.1f); r = let_go(.3f); CHECK(r.open, "the key still opens it"); w.hold = w.key = w.hit = true; run(.1f); r = let_go(.8f); CHECK(!r.open, "and the button closes it again"); w.hold = false;
    w.room = w.others = false; w.test = true; sent = g_sent; run(.8f); CHECK(b.open && b.opened == before + 1, "he may listen to himself in the settings"); CHECK(g_sent == sent, "but nobody else hears that: %d packets", g_sent - sent); w.test = false; run(.3f); closed("after the test in the settings");
    w.room = w.others = true; w.test = true; press(.8f); CHECK(g_sent == sent, "nobody else hears the test, also in a room with the key down: %d packets", g_sent - sent); let_go(.1f); w.test = false; run(.5f); CHECK(g_sent - sent <= 3, "the test is not sent afterwards either: %d packets", g_sent - sent);
    voice_stop(); CHECK(!b.open && b.closed == b.opened, "it stays open when the program ends: opened %d, closed %d", (int)b.opened, (int)b.closed); CHECK(!b.broken, "it was read while it was closed"); say("  opened %d times, always by a key, and closed %d times", (int)b.opened, (int)b.closed);
}

struct Nearby final : MicSource {                           // a microphone that hears exactly this, from that moment on
    const V& x; f64 from; u64 n = 0; explicit Nearby(const V& voice, f64 begin) : x(voice), from(begin) {}
    bool open(const std::string&, std::string&) override { n = (u64)((time_now() - from) * 48000); return true; } void close() override {} std::vector<std::string> names() override { return {}; }
    int read(f32* f, int most) override { const u64 due = (u64)((time_now() - from) * 48000); const int c = (int)std::min<u64>(due > n ? due - n : 0, (u64)most); for (int i = 0; i < c; i++, n++) f[i] = n < x.size() ? x[n] : 0.f; return c; }
};
static void test_hints() {                                  // what a player reads when his microphone does not do what he expects
    for (auto [what, text, after] : {std::tuple{"none", "No microphone", .5f}, {"silence", "hears no voice", 4.6f}, {"gone", "is gone", 3.6f}, {"talker 1", "", 4.6f}}) {
        voice_ears(false); voice_start(voice_pretend(what), count_sent); VoiceWant w; w.room = w.others = w.key = w.hit = true; VoiceNow r; for (f64 end = time_now() + after; time_now() < end;) { r = voice_frame(w, .01f); w.hit = false; sleep_seconds(.01); } const std::string got = r.trouble ? r.trouble : ""; CHECK(*text ? got.find(text) != std::string::npos : got.empty(), "microphone \"%s\": he reads \"%s\"", what, got.c_str()); say("  %-9s %s", what, got.empty() ? "(nothing, all is well)" : got.c_str()); voice_stop(); }
    { voice_start(voice_pretend("silence"), count_sent); VoiceWant w; w.room = w.others = true; VoiceNow r; const auto go = [&](bool key, f32 s) { w.hit = key && !w.key; w.key = key; for (const f64 end = time_now() + s; time_now() < end; sleep_seconds(.01)) { r = voice_frame(w, .01f); w.hit = false; } return r.trouble != nullptr; };
      const bool first = go(true, 4.6f), after = go(false, .5f), again = go(true, .3f); voice_stop(); CHECK(first && after && !again, "no voice while he pressed %d, he can still read it afterwards %d, a new press begins anew %d", first, after, !again); }
    // My friend sits beside me, both with headphones, and my line is open. I say something, then only he talks: my microphone hears him, too, 25 dB quieter than me, and the radio brings him once more.
    const V me = made_up(48000, 110, 5, 3), he = made_up(48000, 150, 9, 12); V x(4 * 48000), ear(16 * 48000); x.insert(x.end(), he.begin(), he.end()); for (size_t i = 0; i < ear.size(); i++) ear[i] = (i < me.size() ? me[i] * .5f : 0.f) + x[i] * .03f; const f64 begin = time_now(); voice_ears(false); voice_start(std::make_unique<Nearby>(ear, begin), count_sent); auto s = std::make_unique<voice::Sender>(); std::deque<std::pair<f64, voice::Sender::Packet>> way; size_t at = 0; VoiceWant w; w.room = w.others = w.key = w.hit = true; f64 told = 0; int said = 0, mine = 0, late = 0, said_me = 0; std::string text;
    for (f64 now = begin; now < begin + 15.5; sleep_seconds(.005), now = time_now()) {
        while ((f64)(at + 480) / 48000 < now - begin && at + 480 <= x.size()) { s->feed(&x[at], 480, voice::Capture::Key, 1, 1, now); at += 480; for (auto& p : s->out) way.push_back({now + .05, p}); s->out.clear(); } while (!way.empty() && way.front().first <= now) { voice_take(1, way.front().second.d, way.front().second.n, now); way.pop_front(); }
        w.key = now < begin + .1; const VoiceNow r = voice_frame(w, .005f); w.hit = false; if (r.trouble) { if (!said++) told = now - begin; text = r.trouble; } if (now > begin + 11) { late++; mine += r.mine; } said_me += now < begin + 3 && r.mine;
    }
    voice_stop(); say("  my friend sits beside me and my line is open: he begins to talk after 4 s, after %.1f s I read \"%s\"; from then on his voice goes back to him %.0f %% of the time", told, text.c_str(), mine * 100. / std::max(1, late)); CHECK(text.find("one room") != std::string::npos && told > 4 && told < 11 && said_me > 100, "\"%s\" after %.1f s", text.c_str(), told); CHECK(mine < late / 10, "his own voice comes back to him %.0f %% of the time", mine * 100. / std::max(1, late));
}
// The first rule once more, read out of the sources: who could open a device at all?
static std::string code_of(const fs::path& p) {             // without comments and the inside of strings
    std::vector<u8> d; file_read(p.string(), d); std::string r; char in = 0; for (size_t i = 0; i < d.size(); i++) { const char c = (char)d[i], e = i + 1 < d.size() ? (char)d[i + 1] : 0; if (in == '/') { if (c == '\n') { in = 0; r += c; } } else if (in == '*') { if (c == '*' && e == '/') { in = 0; i++; } } else if (in) { if (c == '\\') i++; else if (c == in) { in = 0; r += c; } } else if (c == '/' && e == '/') in = '/'; else if (c == '/' && e == '*') { in = '*'; i++; } else { if (c == '"' || (c == '\'' && !(i && std::isalnum((u8)d[i - 1])))) in = c; r += c; } } return r;
}
static int times(const std::string& s, const std::string& w) { int n = 0; for (size_t i = 0; (i = s.find(w, i)) != std::string::npos; i += w.size()) n++; return n; }
static void test_sources() {
    const fs::path src = fs::path(__FILE__).parent_path().parent_path() / "src"; if (!fs::exists(src / "voice")) { say("  the sources are not here, nothing to read"); return; }
    int files = 0; std::string opens, asks, makes, tells; for (auto& f : fs::recursive_directory_iterator(src)) {
        const std::string ext = f.path().extension().string(); if (ext != ".cpp" && ext != ".h") continue; files++; const std::string name = fs::relative(f.path(), src).string(), c = code_of(f.path()); auto add = [&](std::string& l, bool yes) { if (yes) l += name + " "; };
        add(opens, c.find("DEFAULT_RECORDING") != std::string::npos || c.find("SDL_GetAudioRecordingDevices") != std::string::npos || c.find("snd_pcm_open") != std::string::npos || c.find("pw_stream") != std::string::npos || c.find("pa_simple") != std::string::npos); add(asks, name != "platform/mic.cpp" && c.find("plat_mic_open") != std::string::npos); add(makes, c.find("RealMic") != std::string::npos);
        if (name.starts_with("voice/")) { for (const char* w : {"file_write", "fopen", "ofstream", "::open(", "fwrite", "LOGI", "LOGE", "mkstemp", "memfd"}) if (c.find(w) != std::string::npos) tells += name + ": " + w + "  "; if (const int n = times(c, "LOGW"); n > (name == "voice/voice.cpp")) tells += strf("%s: %d warnings  ", name.c_str(), n); }
    }
    CHECK(opens == "platform/mic.cpp ", "a recording device is opened in: %s", opens.c_str()); std::string rest = asks; for (const char* ok : {"platform/platform.h ", "main.cpp "}) if (const size_t i = rest.find(ok); i != std::string::npos) rest.erase(i, std::strlen(ok));
    CHECK(rest.empty(), "asks for the microphone: %s", asks.c_str()); CHECK(makes == "main.cpp ", "knows the real microphone: %s", makes.c_str()); CHECK(tells.empty(), "the walkie-talkie writes something down: %s", tells.c_str());
    const std::string m = code_of(src / "main.cpp"); const size_t made = m.find("make_unique<RealMic>"), win = m.find("run_window("), script = m.find("voice_pretend("); CHECK(times(m, "make_unique<RealMic>") == 1 && times(m, "RealMic") == 2, "the real microphone is made in %d places, named in %d", times(m, "make_unique<RealMic>"), times(m, "RealMic"));
    CHECK(win != std::string::npos && made != std::string::npos && made > win && m.find("\n}", win) > made, "and only in run_window(), the game with a window"); CHECK(script != std::string::npos, "scripts get a made-up one"); say("  %d source files: one place can open a recording device (%s), one asks for it (main.cpp, in run_window)", files, opens.c_str());
}

// ---- 2. the codec ----
static void test_codec() {
    for (auto& [name, x48] : people()) {
        const V x = down(x48); voice::Encoder e; std::vector<std::array<u8, voice::MAIN>> p; std::vector<int> size; for (size_t i = 0; i + voice::PACK <= x.size(); i += voice::PACK) { p.emplace_back(); size.push_back(e.encode(&x[i], p.back().data(), voice::MAIN)); CHECK(size.back() >= 0 && size.back() <= voice::MAIN, "%d bytes", size.back()); }
        std::string line; f32 last = 9; for (int bytes : {88, 52, 36, 20}) {
            voice::Decoder d; V y; for (size_t i = 0; i < p.size(); i++) { y.resize(y.size() + voice::PACK); d.decode(p[i].data(), std::min(bytes, size[i]), &y[y.size() - voice::PACK]); } y.erase(y.begin(), y.begin() + voice::EDGE); const f32 c = score(x, y).clear; line += strf("  %d bytes %.3f", bytes, c);
            CHECK(c > (bytes == 88 ? .90f : bytes == 52 ? .82f : bytes == 36 ? .74f : .55f), "%s with %d bytes: only %.3f is understood", name.c_str(), bytes, c); CHECK(c < last + .01f, "fewer bytes sound better"); last = c; CHECK(top_of(y) < 1.6f, "too loud: %.2f", top_of(y));
        }
        say("  %-18s understood (1 = all):%s", name.c_str(), line.c_str());
    }
    { voice::Encoder e; u8 d[voice::MAIN]; f32 z[voice::PACK] = {}; int n = 0; for (int i = 0; i < 5; i++) n = e.encode(z, d, voice::MAIN); CHECK(n <= 4, "silence costs %d bytes", n); }
    { // whatever the bytes are: sound comes out, and never a loud bang
        voice::Decoder d; Rng r(3); f32 y[voice::PACK], top = 0; bool fine = true; u8 b[140]; for (int i = 0; i < 60000; i++) { for (u8& v : b) v = (u8)r.next(); if (r.next() % 5 == 0) d.conceal(y); else d.decode(b, (int)(r.next() % 133), y); for (f32 v : y) { fine = fine && std::isfinite(v); top = std::max(top, std::fabs(v)); } }
        CHECK(fine, "not a number"); CHECK(top < 4, "random bytes: as loud as %.1f", top); say("  60000 packets of random bytes: never not a number, at most %.2f loud before the radio's own limiter", top);
    }
}

// ---- 3. the microphone: every level, noises, the first word ----
struct Ear { V y; f32 open = 0; f32 gain = 0; };             // y: what is sent, 12 kHz, silence where nothing is; open: share of the time
static Ear hear(const V& x, voice::Capture::Mode mode, int piece = 480) {
    auto c = std::make_unique<voice::Capture>(); Ear r; int on = 0, n = 0; for (size_t i = 0; i < x.size(); i += (size_t)piece) { const int m = (int)std::min<size_t>((size_t)piece, x.size() - i); c->feed(&x[i], m, mode, 1, 100 + (f64)(i + (size_t)m) / 48000); on += c->sending(); n++; for (auto& p : c->out) if (!p.empty) r.y.insert(r.y.end(), p.pcm, p.pcm + voice::PACK); c->out.clear(); } r.open = (f32)on / (f32)std::max(1, n); r.gain = c->gain_db(); return r;
}
static void test_mic() {
    std::string line; for (f32 at : {-70.f, -60.f, -50.f, -40.f, -30.f, -20.f, -12.f}) { f32 worst_open = 1, least = 0, most = -99; for (size_t who : {(size_t)0, (size_t)2, people().size() - 1}) {      // the hiss of the microphone lies 30 dB below the voice, as it does with a slider that is far down
            const V x = plus(loudly(people()[who].second, at + 20), hiss(people()[who].second.size(), at - 30)); const Ear e = hear(x, voice::Capture::Gate); const size_t skip = e.y.size() / 3; const f32 out = speech_db(V(e.y.begin() + (long)skip, e.y.end()), 12000); worst_open = std::min(worst_open, e.open); least = std::min(least, out); most = std::max(most, out); CHECK(top_of(e.y) <= .96f, "too loud"); }
        line += strf("  %.0f: %.1f to %.1f", at, least, most); CHECK(worst_open > .45f, "a voice at %.0f dB does not open the gate: %.0f %% of the time", at, worst_open * 100); CHECK(least > -26 && most < -16, "a voice at %.0f dB leaves with %.1f to %.1f dB", at, least, most); }
    say("  as loud as the voice comes in -> leaves (dB):%s", line.c_str());
    const size_t N = 48000 * 20; struct Noise { const char* name; V x; }; const Noise all[] = {{"hiss at -45 dB", hiss(N, -45)}, {"a fan at -40 dB", fan(N, -40)}, {"a fan at -25 dB", fan(N, -25)}, {"breath at -20 dB", plus(breath(N, -20), hiss(N, -75))}, {"a keyboard at -15 dB", plus(typing(N, -15), hiss(N, -70))}, {"a keyboard at -35 dB", plus(typing(N, -35), hiss(N, -70))}, {"nothing at all", V(N, 0.f)}}; line.clear();
    for (auto& n : all) { const Ear e = hear(n.x, voice::Capture::Gate); line += strf("  %s %.1f %%", n.name, e.open * 100); CHECK(e.open < .01f, "%s opens the gate %.1f %% of the time", n.name, e.open * 100); } say("  open line, nobody talks:%s", line.c_str());
    line.clear(); for (size_t who = 0; who < people().size(); who++) { const V& v = people()[who].second; const V x = plus(loudly(v, -10), fan(v.size(), -45)); const Way h = talk(x, {{.1f, 99, voice::Capture::Gate}}, {}); const f32 c = understood(v, [&] { V y(480, 0.f); y.insert(y.end(), h.y48.begin(), h.y48.end()); return y; }(), 0, (f32)v.size() / 48000); line += strf("  %.2f", c); CHECK(c > .70f, "%s over a fan: %.2f understood", people()[who].first.c_str(), c); } say("  a voice 15 dB above a fan, open line, understood:%s", line.c_str());
    for (auto mode : {voice::Capture::Gate, voice::Capture::Key}) { // the first word is whole: two seconds of nothing, then a word. In the first 150 ms of it as much arrives as in the original, compared with the rest
        line.clear(); for (size_t who = 0; who < 4; who++) { const V v = made_up(48000, 100 + 40.f * (f32)who, 90 + who, 1.2f); size_t a = 0; while (a < v.size() && std::fabs(v[a]) < .02f) a++; V x(96000, 0.f); x.insert(x.end(), v.begin() + (long)a, v.end()); x.resize(x.size() + 48000); x = plus(x, hiss(x.size(), -70)); const Way h = talk(x, {{mode == voice::Capture::Key ? 2.1f : .1f, 99, mode}}, {.03f, 0, 0}); const f32 l = h.late - .01f, in = level(x, 2, 2.15f) - level(x, 2, 3), out = level(h.y48, 2 + l, 2.15f + l) - level(h.y48, 2 + l, 3 + l); line += strf("  %+.1f", out - in); CHECK(out - in > -9, "the beginning of the first word is missing: %.1f dB quieter", in - out); }
        say("  the first 150 ms of a word, %s, dB against the original:%s", mode == voice::Capture::Gate ? "open line" : "key pressed .1 s too late", line.c_str());
    }
    { const V x = people()[1].second; const Ear a = hear(x, voice::Capture::Gate); for (int piece : {1, 7, 441, 4800, 48000}) { const Ear b2 = hear(x, voice::Capture::Gate, piece); const f32 d = std::fabs(speech_db(a.y, 12000) - speech_db(b2.y, 12000)); CHECK(d < .5f && std::llabs((long long)a.y.size() - (long long)b2.y.size()) <= 2 * voice::PACK, "in pieces of %d samples it sounds different: %.1f dB, %zu instead of %zu samples", piece, d, b2.y.size(), a.y.size()); } }
    { V x = people()[1].second; Rng r(2); for (int i = 0; i < 400; i++) x[r.next() % x.size()] = i % 3 == 0 ? NAN : i % 3 == 1 ? INFINITY : 1e30f; const Ear e = hear(x, voice::Capture::Key); CHECK(top_of(e.y) <= .96f, "a broken microphone gets through: %.1f", top_of(e.y)); CHECK(speech_db(e.y, 12000) > -30, "and the voice is gone afterwards: %.1f dB", speech_db(e.y, 12000)); }
}

// ---- 4. the whole way over a line ----
static void test_line() {
    struct L { const char* name; Line l; f32 clear, least; }; const L all[] = {{"at home: 5 ms", {.005f, .001f, 0, 1}, .84f, .80f}, {"30 ms, 1 % lost", {.03f, .004f, .01f, 2}, .82f, .78f}, {"150 ms +- 40, 5 % lost", {.15f, .04f, .05f, 3}, .78f, .74f}, {"150 ms +- 40, 15 % lost", {.15f, .04f, .15f, 4}, .70f, .64f}, {"60 ms +- 5, lost in threes, 6 %", {.06f, .005f, .06f, 5, 3}, .66f, .56f}, {"everything twice", {.03f, .02f, 0, 6, 1, 0, true}, .82f, .78f}, {"the numbers start again at 0", {.03f, .02f, .01f, 7, 1, 65476, false}, .82f, .78f}};
    for (const L& l : all) {
        f32 sum = 0, least = 1, late = 0, pace = 0; u32 lost = 0, mended = 0, came = 0; int n = 0; for (auto& [name, x] : people()) {
            const Way h = talk(x, {{.05f, (f32)x.size() / 48000}}, l.l); sum += h.raw.clear; least = std::min(least, h.raw.clear); late = std::max(late, h.late - l.l.delay); lost += h.facts.lost; mended += h.facts.mended; came += h.facts.packets; n++; pace = std::max(pace, (f32)h.bytes / h.sent_s * 8 / 1000);
            CHECK(h.late - l.l.delay < .2f, "%s, %s: %.0f ms later than the line itself", l.name, name.c_str(), (h.late - l.l.delay) * 1000); CHECK(!h.still, "%s: he is still talking a second after the key came up", l.name); CHECK(top_of(h.y48) < 1, "too loud: %.2f", top_of(h.y48));
        }
        CHECK(sum / (f32)n > l.clear && least > l.least, "%s: understood %.3f in the mean, %.3f at least", l.name, sum / (f32)n, least); CHECK(pace <= 32.5f, "%.1f kbit/s", pace); say("  %-32s understood %.3f (least %.3f), at most %3.0f ms later than the line, %u packets, %u mended, %u lost, %.1f kbit/s", l.name, sum / (f32)n, least, late * 1000, came, mended, lost, pace);
    }
}

// ---- 5. two players, two houses or one room ----
static void test_rooms() {
    constexpr f32 T = 6, END = T + 21; auto placed = [&](const std::vector<std::pair<f32, f32>>& when, f32 pitch, u64 seed, f32 throat) { V x((size_t)(END * 48000), 0.f); for (auto& w : when) { V a = made_up(48000, pitch, seed++, w.second - w.first, throat); for (size_t i = 0; i < a.size(); i++) x[(size_t)((T + w.first) * 48000) + i] = a[i]; } return x; };
    const V sam = placed({{1, 5}, {15, 19}}, 110, 3, 1), alex = placed({{8, 12}, {15, 19}}, 150, 30, .95f); using C = voice::Capture; const std::vector<Key> open{{T - 2, 99, C::Gate}}, keys[2] = {{{T + .8f, T + 7.8f, C::Key}, {T + 14.8f, T + 20, C::Key}}, {{T + 7.8f, T + 14, C::Key}, {T + 14.8f, T + 20, C::Key}}};
    V game = plus(fan((size_t)(END * 48000), -26), hiss((size_t)(END * 48000), -34)); for (size_t i = 0; i < game.size(); i++) { const f32 t = std::fmod((f32)i / 48000, .5f); game[i] *= .5f + 2.2f * std::exp(-t * 14); }              // a fight: a rushing store with two bangs a second
    struct Case { const char* name; bool same, speakers[2], keys; f32 louder; bool fight; f32 clear, back, echo_s; }; const Case all[] = {        // understood at least; how much of what Sam says goes back to him at most; for how many seconds something is heard when nobody talks: with keys the click of a key and the room behind it (it is down for longer than he talks), with the open line only what goes round
        {"two houses, headphones, open line", false, {false, false}, false, 0, false, .78f, .02f, 0}, {"two houses, loudspeakers, open line", false, {true, true}, false, 0, false, .78f, .02f, 0}, {"two houses, louder loudspeakers, open line", false, {true, true}, false, 10, false, .76f, .02f, 0}, {"two houses, loudspeakers, keys, a fight", false, {true, true}, true, 0, true, .60f, .02f, 2},
        {"two houses, headphones, open line, a fight", false, {false, false}, false, 0, true, .78f, .02f, 0}, {"one room, headphones, keys", true, {false, false}, true, 0, false, .76f, .02f, .2f}, {"one room, headphones, open line", true, {false, false}, false, 0, false, .50f, .80f, .6f},
        {"one room, loudspeakers, keys", true, {true, true}, true, 0, false, 0, .02f, .2f}, {"one room, loudspeakers, open line", true, {true, true}, false, 0, false, 0, .80f, 2.5f}, {"one room, louder loudspeakers, open line", true, {true, true}, false, 10, false, 0, .80f, 2.5f}};        // over loudspeakers in the same room a friend is hardly played at all, we hear him anyway
    for (const Case& c : all) {
        Seat s[2]; for (int i = 0; i < 2; i++) { if (!c.speakers[i]) s[i] = headset(); s[i].voice = i ? alex : sam; if (c.fight) s[i].game = game; s[i].keys = c.keys ? keys[i] : open; s[i].near_spk += c.louder; s[i].far_spk += c.louder; }
        const Duo d = duo(s, c.same, {.03f, .004f, .01f}, END); const f32 a = understood(sam, d.heard[1], T + 1, T + 5), b = understood(alex, d.heard[0], T + 8, T + 12), back = share(d.on[1], T + 1.3f, T + 5); f32 echo = 0, top = std::max(top_of(d.heard[0]), top_of(d.heard[1])); for (int i = 0; i < 2; i++) for (f32 t = 5.7f; t < 20.9f; t += .1f) if (t < 7.9f || (t > 12.7f && t < 14.9f) || t > 19.7f) echo += level(d.heard[i], T + t, T + t + .1f) > -40 ? .05f : 0.f;          // both together, half of it counts for each
        const f32 end = std::max(level(d.heard[0], END - .6f, END), level(d.heard[1], END - .6f, END)); say("  %-44s Alex understands %.2f, Sam %.2f; what Sam says goes back to him %3.0f %% of the time; %.1f s of sound when nobody talks, at the end %4.0f dB", c.name, a, b, back * 100, echo, end);
        CHECK(std::min(a, b) > c.clear, "%s: understood only %.2f and %.2f", c.name, a, b); CHECK(back <= c.back, "%s: his own voice comes back %.0f %% of the time", c.name, back * 100); CHECK(echo <= c.echo_s + .11f, "%s: it goes round and round, %.1f s when nobody talks", c.name, echo); CHECK(end < -30, "%s: and does not stop: %.0f dB", c.name, end); CHECK(top < .8f, "%s: too loud: %.2f", c.name, top);
    }
}

// ---- 6. damaged and hostile packets ----
static void test_damage() {
    auto s = std::make_unique<voice::Sender>(); std::vector<voice::Sender::Packet> good; { const V& x = people()[0].second; for (size_t i = 0; i + 480 <= x.size(); i += 480) { s->feed(&x[i], 480, voice::Capture::Key, 1, 1, 100 + (f64)i / 48000); good.insert(good.end(), s->out.begin(), s->out.end()); s->out.clear(); } }
    Rng r(11); f32 top = 0; bool fine = true; int n = 0, talking = 0, blocks = 0; f32 y[480]; const auto play = [&](voice::Talker& t, f64& now, int pieces) { for (int k = 0; k < pieces; k++) { std::memset(y, 0, sizeof y); t.play(y, 480, now, 1); now += .01; blocks++; talking += t.talking(); for (f32 v : y) { fine = fine && std::isfinite(v); top = std::max(top, std::fabs(v)); } } };
    for (int kind = 0; kind < 4; kind++) { auto t = std::make_unique<voice::Talker>(); f64 now = 1000; for (int i = 0; i < 9000; i++, n++) {
            u8 d[200]; size_t len; if (kind == 0) { len = r.next() % 200; for (u8& v : d) v = (u8)r.next(); if (r.next() & 1) { d[0] &= 0xF8; d[3] = (u8)((d[3] & 63) | voice::VERSION << 6); } } else { const auto& p = good[(size_t)i % good.size()]; std::memcpy(d, p.d, p.n); len = p.n; if (kind == 1) len = r.next() % (len + 1); if (kind == 2) for (int k = 0; k < 3; k++) d[r.next() % len] ^= (u8)(1u << r.next() % 8); if (kind == 3) { const u16 no = (u16)r.next(); d[1] = (u8)no; d[2] = (u8)(no >> 8); } }
            t->take(d, len, now + (r.next() % 50 == 0 ? r.signed1() * 1e6 : r.signed1() * .1)); if (i % 4 == 3) play(*t, now, 1 + (int)(r.next() % 20 == 0) * 30); }
        play(*t, now, 200); CHECK(!t->talking(), "after bad packets of kind %d somebody is still talking", kind); }
    CHECK(fine, "not a number"); CHECK(top < 1, "bad packets are as loud as %.2f", top); say("  %d damaged, cut-off, invented and wrongly numbered packets: no crash, never louder than %.2f, afterwards it is quiet", n, top);
    voice_ears(false); voice_start(voice_pretend("silence"), count_sent); VoiceWant w; w.room = w.others = true; for (int i = 0; i < 40000; i++) { u8 d[200]; for (int k = 0; k < 8; k++) d[k] = (u8)r.next(); voice_take((int)(r.next() % 9) - 3, d, r.next() % 200, time_now()); if (i % 400 == 0) { voice_frame(w, .01f); sleep_seconds(.001); } } voice_stop();
}

// ---- 7. what it costs ----
static void test_cost() {
    auto s = std::make_unique<voice::Sender>(); std::vector<voice::Sender::Packet> all; const V& x = people()[1].second; f64 t0 = cpu_ms(); int pieces = 0; for (size_t i = 0; i + 480 <= x.size(); i += 480, pieces++) { s->feed(&x[i], 480, voice::Capture::Key, 1, 1, 100 + (f64)i / 48000); all.insert(all.end(), s->out.begin(), s->out.end()); s->out.clear(); } const f64 mic = (cpu_ms() - t0) / pieces;
    int asked = 0; f64 best = 1e9, worst = 0; for (int run = 0; run < 3; run++) {           // the best of three: other programs work here, too
    std::unique_ptr<voice::Talker> t[3]; voice::Before note; voice::Printer{}.next(nullptr); for (auto& p : t) { p = std::make_unique<voice::Talker>(); p->note = &note; } f64 now = 100; size_t next = 0; f32 y[128]; int frames = 0; f64 sum = 0; Rng r(1); voice::Printer pr; f32 z[voice::STEP];
    for (; next < all.size(); frames++) { // one picture at 60 a second: six blocks of the sound device
        while (next < all.size() && 100 + (f64)next * .04 <= now) { for (auto& p : t) p->take(all[next].d, all[next].n, now); next++; } for (f32& v : z) v = r.signed1() * .1f; note.add(pr.next(z), now);
        const int before = t_asked; t0 = cpu_ms(); for (int b = 0; b < 6; b++) { std::memset(y, 0, sizeof y); for (auto& p : t) p->play(y, 128, now + b * 128 / 48000., 1); } const f64 c = cpu_ms() - t0; asked += t_asked - before; worst = std::max(worst, c); sum += c; now += 6 * 128 / 48000.;
    }
    best = std::min(best, sum / frames); }
    say("  three voices at once: %.3f ms of processor time per picture on the sound thread, %.3f ms in the worst one; own voice %.3f ms per 10 ms, on a thread of its own; memory asked for while playing: %d times", best, worst, mic, asked);
#if defined(__SANITIZE_ADDRESS__) || defined(__SANITIZE_THREAD__)
    say("  (with a sanitizer the times say nothing)");
#else
    CHECK(best < .3, "%.2f ms per picture", best); CHECK(mic < 1.5, "%.2f ms per 10 ms", mic);
#endif
    CHECK(asked == 0, "the sound thread asks for memory %d times", asked);
}

int main(int argc, char** argv) {
    struct Part { const char* name; void (*run)(); const char* what; }; const Part parts[] = {{"private", test_private, "the microphone opens only by the player's own key, with somebody else in the room"}, {"sources", test_sources, "and nothing in the sources could do otherwise"}, {"hints", test_hints, "what the player reads when something is wrong with the microphone"}, {"codec", test_codec, "the codec"}, {"mic", test_mic, "from the microphone to the packet"}, {"line", test_line, "over good and bad lines"}, {"rooms", test_rooms, "loudspeakers, and both players in one room"}, {"damage", test_damage, "damaged packets"}, {"cost", test_cost, "what it costs"}};
    for (const Part& p : parts) { bool want = argc < 2; for (int i = 1; i < argc; i++) want = want || std::string(argv[i]) == p.name; if (!want) continue; const f64 t = time_now(); say("%s: %s", p.name, p.what); p.run(); say("  (%.1f s)", time_now() - t); }
    say("voice %s (%d failed of %d checks)", g_fail ? "FAILED" : "ok", g_fail, g_checks); return g_fail != 0;
}
