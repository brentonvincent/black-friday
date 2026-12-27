// A desktop as it really is: no microphone, a headset that is plugged in or pulled out in the middle of a match, a device that is busy, one that hangs, one that is switched off.
// The real src/platform/mic.cpp and the real walkie-talkie run here on an SDL that is made up in this file, so there is no device anywhere near this program.
#define SDL_h_
#include "voice/voice.h"
#include "voice_kit.h"
#include <mutex>
using namespace bf; using namespace kit;

// ---- as much of SDL as mic.cpp needs ----
using SDL_AudioDeviceID = u32; enum SDL_AudioFormat { SDL_AUDIO_F32 }; struct SDL_AudioSpec { SDL_AudioFormat format; int channels, freq; };
struct Plug { SDL_AudioDeviceID id; std::string name; bool busy = false, dead = false, off = false; };       // busy: cannot be opened; dead: never delivers anything; off: its switch is off, it delivers silence
struct SDL_AudioStream { SDL_AudioDeviceID id; bool usual, runs = false; f64 at = 0; size_t pos = 0; };
constexpr SDL_AudioDeviceID SDL_AUDIO_DEVICE_DEFAULT_RECORDING = 0xFFFFFFFEu; constexpr u32 SDL_INIT_AUDIO = 0x10;
static std::mutex g_mu; static std::vector<Plug> g_plugs; static bool g_sound = true; static int g_open = 0, g_opens = 0; static u32 g_last = 0; static SDL_AudioDeviceID g_next = 10; static V g_voice; static std::string g_heard;       // heard: the device the last sound came from. The usual one is the first in the list, and whoever opened that follows it
static u32 SDL_WasInit(u32) { return g_sound ? SDL_INIT_AUDIO : 0; }
static void SDL_free(void* p) { free(p); }
static SDL_AudioDeviceID* SDL_GetAudioRecordingDevices(int* n) { std::lock_guard lk(g_mu); auto* r = (SDL_AudioDeviceID*)malloc(sizeof(u32) * (g_plugs.size() + 1)); *n = (int)g_plugs.size(); for (size_t i = 0; i < g_plugs.size(); i++) r[i] = g_plugs[i].id; return r; }
static const char* SDL_GetAudioDeviceName(SDL_AudioDeviceID id) { static thread_local std::string s; std::lock_guard lk(g_mu); for (auto& p : g_plugs) if (p.id == id) { s = p.name; return s.c_str(); } return nullptr; }
static SDL_AudioStream* SDL_OpenAudioDeviceStream(SDL_AudioDeviceID id, const SDL_AudioSpec* s, void*, void*) {
    std::lock_guard lk(g_mu); g_opens++; g_last = id; if (s->channels != 1 || s->freq != 48000) return nullptr; const bool usual = id == SDL_AUDIO_DEVICE_DEFAULT_RECORDING; for (auto& p : g_plugs) if ((usual || p.id == id)) { if (p.busy) return nullptr; g_open++; return new SDL_AudioStream{p.id, usual}; } return nullptr;
}
static bool SDL_ResumeAudioStreamDevice(SDL_AudioStream* s) { s->runs = true; s->at = time_now(); return true; }
static int SDL_GetAudioStreamData(SDL_AudioStream* s, void* to, int bytes) {
    std::lock_guard lk(g_mu); const Plug* p = nullptr; for (auto& q : g_plugs) if (s->usual || q.id == s->id) { p = &q; break; } const int due = (int)((time_now() - s->at) * 48000), n = std::min(due, bytes / 4); if (!s->runs || n <= 0 || (p && p->dead)) return 0; s->at += n / 48000.;
    f32* f = (f32*)to; for (int i = 0; i < n; i++) f[i] = p && !p->off && !g_voice.empty() ? g_voice[s->pos++ % g_voice.size()] : 0.f; if (p && !p->off) g_heard = p->name; return n * 4;                         // a device that is gone: SDL goes on with silence
}
static void SDL_DestroyAudioStream(SDL_AudioStream* s) { std::lock_guard lk(g_mu); g_open--; delete s; }
#include "platform/mic.cpp"

// ---- the test ----
static int g_fail = 0, g_n = 0; static std::atomic<int> g_sent{0};
#define CHECK(c, ...) do { g_n++; if (!(c)) { g_fail++; printf("FAIL %s:%d %s  ", __FILE__, __LINE__, #c); printf(__VA_ARGS__); putchar('\n'); fflush(stdout); } } while (0)
struct Real final : MicSource {                             // word for word what main.cpp has (RealMic)
    bool open(const std::string& name, std::string& why) override { return plat_mic_open(name, why); }
    int read(f32* mono, int most) override { return plat_mic_read(mono, most); }
    void close() override { plat_mic_close(); }
    std::vector<std::string> names() override { return plat_mics(); }
};
static void count_sent(const void*, size_t) { g_sent++; }
static SDL_AudioDeviceID plug(const char* name, bool busy = false, bool dead = false, bool off = false) { std::lock_guard lk(g_mu); g_plugs.push_back({++g_next, name, busy, dead, off}); return g_next; }
static void pull(const char* name) { std::lock_guard lk(g_mu); std::erase_if(g_plugs, [&](const Plug& p) { return p.name == name; }); }
static void mend(const char* name) { std::lock_guard lk(g_mu); for (auto& p : g_plugs) if (p.name == name) p.busy = p.dead = p.off = false; }
struct Game {                                               // somebody in a room with a friend, who presses the key and keeps it down
    VoiceWant w; VoiceNow r; std::string said; int sent0 = 0;                                      // said: every hint he has read, one after the other
    Game() { voice_ears(false); voice_start(std::make_unique<Real>(), count_sent); w.room = w.others = true; }
    ~Game() { voice_stop(); CHECK(g_open == 0, "%d microphones are still open", g_open); std::lock_guard lk(g_mu); g_plugs.clear(); }
    void go(f32 s) { sent0 = g_sent; for (const f64 end = time_now() + s; time_now() < end; sleep_seconds(.01)) { r = voice_frame(w, .01f); w.hit = false; const std::string t = r.trouble ? r.trouble : ""; if (!t.empty() && !said.ends_with(t)) said += (said.empty() ? "" : " | ") + t; } }
    void press() { w.key = w.hit = true; } void release() { w.key = false; }
    int sent() const { return g_sent - sent0; } std::string heard() const { std::lock_guard lk(g_mu); return g_heard; }
};
static void step(const char* what, const Game& g) { printf("  %-74s %3d packets, from \"%s\"%s%s\n", what, g.sent(), g.heard().c_str(), g.said.empty() ? "" : "; he read: ", g.said.c_str()); fflush(stdout); }

int main() {
    time_now(); setvbuf(stdout, nullptr, _IOLBF, 0); g_voice = made_up(48000, 120, 5, 12);
    {   puts("nothing is plugged in; then a headset is, and later it is pulled out again");
        Game g; g.go(.6f); CHECK(!g_opens && g.said.empty(), "opened %d times before a key was pressed; he read \"%s\"", g_opens, g.said.c_str());
        g.press(); g.go(1.5f); step("the key, but no microphone:", g); CHECK(g.said == "No microphone found." && !g.sent() && !g_open, "%s", g.said.c_str());
        plug("Headset"); g.go(4.5f); step("plugged in, the key is still down:", g); CHECK(g.sent() > 30 && g.heard() == "Headset", "%d packets", g.sent()); CHECK(!g.r.trouble, "and still he reads \"%s\"", g.r.trouble);
        pull("Headset"); g.said.clear(); g.go(4.5f); step("pulled out:", g); CHECK(g.sent() < 45 && !g_open && g.said == "The microphone is gone. | No microphone found.", "%d packets, %d open, %s", g.sent(), g_open, g.said.c_str());
        plug("Another one"); g.go(5); step("another one plugged in:", g); CHECK(g.sent() > 40 && g.heard() == "Another one", "%d packets from %s", g.sent(), g.heard().c_str());
    }
    {   puts("the one chosen in the settings");
        plug("Webcam"); plug("Headset"); Game g; g.w.mic = "Headset"; g.press(); g.go(1.5f); step("both are there:", g); CHECK(g.heard() == "Headset" && g.sent() > 20 && g.said.empty(), "%s, %d, %s", g.heard().c_str(), g.sent(), g.said.c_str());
        pull("Headset"); g.go(5.5f); step("pulled out in the middle of a sentence:", g); CHECK(g.said == "The microphone is gone." && !g.r.trouble && g.heard() == "Webcam", "%s, now \"%s\", %s", g.said.c_str(), g.r.trouble ? g.r.trouble : "", g.heard().c_str()); g.go(1); CHECK(g.sent() > 15, "%d packets", g.sent());
        g.said.clear(); plug("Headset"); g.go(2.5f); step("plugged in again:", g); CHECK(g.heard() == "Headset" && g.said.empty() && g.sent() > 40 && g_open == 1, "%s, \"%s\", %d packets, %d open", g.heard().c_str(), g.said.c_str(), g.sent(), g_open);
        g.w.mic = "Webcam"; g.go(1.5f); step("the other one chosen in the settings while the key is down:", g); CHECK(g.heard() == "Webcam" && g.said.empty() && g_open == 1, "%s", g.heard().c_str());
        g.w.mic = "Not here any more"; g.go(1.5f); step("one that is not there at all:", g); CHECK(g.heard() == "Webcam" && g.sent() > 15 && g.said.empty(), "%s", g.heard().c_str());
        g.release(); g.w.list = true; g.go(.5f); const auto names = voice_mics(); CHECK(names.size() == 2 && names[0] == "Webcam" && names[1] == "Headset", "%zu names", names.size()); g.w.list = false; g.w.others = false; g.go(.3f); CHECK(!g_open && !g.sent(), "alone again, and the microphone is still open");
    }
    {   puts("a microphone that does not work, and is mended");
        plug("Headset", true); Game g; g.press(); g.go(1); step("another program has it:", g); CHECK(g.said == "The microphone cannot be opened.", "%s", g.said.c_str()); mend("Headset"); g.go(4); step("free again:", g); CHECK(g.sent() > 15 && !g.r.trouble, "%d packets, %s", g.sent(), g.r.trouble ? g.r.trouble : "");
        g.said.clear(); g.release(); g.w.others = false; g.go(.3f); g.w.others = true; { std::lock_guard lk(g_mu); g_plugs[0].dead = true; } g.press(); g.go(3.5f); step("it delivers nothing:", g); CHECK(g.said == "The microphone delivers no sound.", "%s", g.said.c_str()); mend("Headset"); g.go(1.5f); CHECK(g.sent() > 15 && !g.r.trouble, "%d packets, %s", g.sent(), g.r.trouble ? g.r.trouble : "");
        g.said.clear(); g.release(); g.w.others = false; g.go(.3f); g.w.others = true; { std::lock_guard lk(g_mu); g_plugs[0].off = true; } g.press(); g.go(3); step("the switch at its cable is off:", g); CHECK(g.said == "The microphone is silent. Is it switched off?", "%s", g.said.c_str()); mend("Headset"); g.go(1.5f); CHECK(g.sent() > 15 && !g.r.trouble, "%d packets, %s", g.sent(), g.r.trouble ? g.r.trouble : "");
    }
    {   puts("no sound on this computer at all"); g_sound = false; Game g; g.press(); g.go(.5f); step("the key:", g); CHECK(g.said == "This computer has no sound." && !g.sent(), "%s", g.said.c_str()); g_sound = true; }
    printf("desktop %s (%d failed of %d checks)\n", g_fail ? "FAILED" : "ok", g_fail, g_n); return g_fail != 0;
}
