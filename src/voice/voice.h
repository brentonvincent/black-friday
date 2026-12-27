// Black Friday - the walkie-talkie: from the microphone of one player to the loudspeakers of the others.
//
//   microphone -> capture.h (equally loud, clean, only speech) -> codec.h (3 KB a second) -> the network -> talker.h (even, no gaps, the sound of a radio) -> the mixer
//
// Private by design. The microphone is opened after the player has pressed the talk key himself, in a room with somebody else in it, and never before; it is closed
// when he leaves, when he is alone again, or when he switches the walkie-talkie off. Nothing is stored and nothing about it is written into the log.
//
// Threads: the game calls voice_frame() once per picture. A thread of our own opens the microphone and works on what it hears, so neither a slow device nor a slow picture is
// noticed anywhere else. voice_take() may come from the network's thread, voice_mix() from the sound device's. This module knows no SDL, no sockets and no game: main.cpp puts them together.
#pragma once
#include "core/core.h"
namespace bf {
constexpr int VOICE_PLAYERS = 4;
class MicSource {                                           // where our voice comes from. All of it is called on the voice thread, except names()
public:
    virtual ~MicSource() = default;
    virtual bool open(const std::string& name, std::string& why) = 0;             // name: empty = the usual one. why: a short sentence for the player
    virtual int read(f32* mono, int most) = 0;              // what has come since the last time, 48 kHz, one channel; -1 = the device is gone
    virtual void close() = 0;
    virtual std::vector<std::string> names() = 0;
};
struct VoiceWant {                                          // what the game tells every frame
    bool on = true, room = false, others = false;           // the setting; we are in a room; somebody else is in it
    bool key = false, hit = false, always = false;          // the talk key is down; it went down since the last frame; after the first press the line stays open (Settings::radio_open)
    bool hold = false;                                      // the button on the controller only counts after it has been held for a moment: letting go always ends it, it never leaves the line open by accident
    bool test = false, list = false;                        // the settings let the player hear himself (then nobody else does); they want the names of the microphones
    int me = 0; u8 muted = 0; f32 volume = 1, gain = 1; std::string mic; f32 ears = 0;             // ears: how loud our own loudspeakers are right now (AudioStats::loud). Without headphones the microphone hears them, too, and an open line must not send that back
};
struct VoiceNow { bool mine = false, open = false; u8 talking = 0; f32 level[VOICE_PLAYERS] = {}; const char* trouble = nullptr; };     // as UiRadio in ui/ui.h
void voice_start(std::unique_ptr<MicSource> mic, void (*send)(const void* d, size_t n));       // send: may be called from the voice thread
void voice_stop();                                          // closes the microphone and waits for it
VoiceNow voice_frame(const VoiceWant& w, f32 dt);
std::vector<std::string> voice_mics();                      // names of the microphones, as they were when VoiceWant::list was set last
void voice_take(int from, const u8* d, size_t n, f64 at);   // a voice packet of that player; at: when it came in, time_now()
f32 voice_mix(f32* mono, int frames);                       // for audio_radio() in audio/audio.h
void voice_forget(int player);                              // somebody else has this place now

// ---- for scripts and tests ----
std::unique_ptr<MicSource> voice_pretend(const std::string& what);                             // no device at all: "talker 2" (a made-up voice, another pitch for every number), "silence", "fan", "breath", "keys", "none" (no microphone there), "slow" (takes two seconds to open), "gone" (breaks after three seconds)
void voice_ears(bool device);                               // false: no sound device pulls voice_mix(), the voice thread does it, and what would be heard is measured
struct VoiceFacts { u32 packets = 0, lost = 0, mended = 0, late = 0; f32 wait_ms = 0, cushion_ms = 0, seconds = 0, pitch = 0, delay_ms = 0, loud_db = -90; int sentences = 0; };     // seconds: of voice heard. The rest is only measured without a sound device: how high the voice is, how loud, and with a made-up talker, whose sentences begin at known moments, how long from mouth to ear
VoiceFacts voice_facts(int player); int voice_mic_opened(); bool voice_mic_open(); u32 voice_sent_bytes(), voice_sent_packets();               // how often our source has been opened, whether it is open now
} // namespace bf
