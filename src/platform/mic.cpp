#include "platform/platform.h"
#include <SDL3/SDL.h>
namespace bf {
// The microphone. Nothing in here opens it by itself, nothing keeps what it hears, and neither its sound nor its name is ever written into the log.
static SDL_AudioStream* g_mic = nullptr; static SDL_AudioDeviceID g_mic_id = 0; static std::string g_mic_wish; static f64 g_mic_look = 0;            // id 0: the usual one, SDL follows the desktop's choice by itself. wish: the one from the settings
static std::vector<std::pair<SDL_AudioDeviceID, std::string>> mics() {
    std::vector<std::pair<SDL_AudioDeviceID, std::string>> r; if (!SDL_WasInit(SDL_INIT_AUDIO)) return r;
    int n = 0; SDL_AudioDeviceID* ids = SDL_GetAudioRecordingDevices(&n); for (int i = 0; ids && i < n; i++) if (const char* name = SDL_GetAudioDeviceName(ids[i]); name && *name) r.push_back({ids[i], name});
    SDL_free(ids); return r;
}
static SDL_AudioStream* listen(SDL_AudioDeviceID id) { const SDL_AudioSpec spec{SDL_AUDIO_F32, 1, 48000}; return SDL_OpenAudioDeviceStream(id ? id : SDL_AUDIO_DEVICE_DEFAULT_RECORDING, &spec, nullptr, nullptr); }
std::vector<std::string> plat_mics() { std::vector<std::string> r; for (auto& m : mics()) if (std::find(r.begin(), r.end(), m.second) == r.end()) r.push_back(m.second); return r; }
bool plat_mic_open(const std::string& name, std::string& why) {
    plat_mic_close(); if (!SDL_WasInit(SDL_INIT_AUDIO)) { why = "This computer has no sound."; return false; }
    const auto all = mics(); if (all.empty()) { why = "No microphone found."; return false; }
    g_mic_id = 0; g_mic_wish = name; for (auto& m : all) if (m.second == name) g_mic_id = m.first;             // one that is not plugged in: the usual one instead, until it comes back
    if (!(g_mic = listen(g_mic_id))) { why = "The microphone cannot be opened."; return false; }
    if (!SDL_ResumeAudioStreamDevice(g_mic)) { plat_mic_close(); why = "The microphone cannot be started."; return false; }
    g_mic_look = time_now(); return true;
}
int plat_mic_read(f32* mono, int most) {
    if (!g_mic) return -1;
    if (time_now() - g_mic_look > 1.5) {                                                                         // pulled out: SDL goes on with silence, so we have to look for ourselves
        g_mic_look = time_now(); const auto all = mics(); SDL_AudioDeviceID there = 0; for (auto& m : all) if (g_mic_id ? m.first == g_mic_id : m.second == g_mic_wish) there = m.first;
        if (all.empty() || (g_mic_id && !there)) return -1;
        if (!g_mic_id && there) { SDL_AudioStream* s = listen(there); if (s && SDL_ResumeAudioStreamDevice(s)) { SDL_DestroyAudioStream(g_mic); g_mic = s; g_mic_id = there; } else if (s) SDL_DestroyAudioStream(s); }       // plugged in (again): over to it, without a word
    }
    const int n = SDL_GetAudioStreamData(g_mic, mono, most * (int)sizeof(f32)); return n < 0 ? -1 : n / (int)sizeof(f32);
}
void plat_mic_close() { if (g_mic) SDL_DestroyAudioStream(g_mic); g_mic = nullptr; g_mic_id = 0; }
} // namespace bf
