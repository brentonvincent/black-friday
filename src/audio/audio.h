// Black Friday - audio. Own mixer: 3D panning, distance and wall muffling, big-room reverb. Sounds come from data/snd/*.bfw.
#pragma once
#include "core/math.h"
namespace bf {
using SoundId = u16; using VoiceId = u32;                   // 0 = none
enum class Bus : u8 { Sfx, Weapons, Voice, Ambience, Music, Ui, COUNT };
struct PlayParams { vec3 pos; bool spatial = true; f32 gain = 1.f, pitch = 1.f, near_m = 1.5f, far_m = 60.f, occlusion = 0.f, reverb = 1.f; Bus bus = Bus::Sfx; bool loop = false; f32 start = 0.f;
    u8 priority = 0;                                        // 0 = the sound's own; higher survives when more than 48 voices want to play. 64 steps weigh as much as 16 dB
    f32 doppler = 0.f, fade_in = 0.f;                       // doppler: 0 off, 1 = real strength; fade_in: seconds
    VoiceId sync = 0; };                                    // start at the same point as this playing voice (music layers of equal length stay locked together)
bool audio_init(bool open_device);                          // false: no device, use audio_mix() to pull samples (tests, headless)
void audio_shutdown();
SoundId audio_find(std::string_view name);                  // "ar_fire" -> picks among ar_fire_0..n at play time (round robin with slight pitch variation)
VoiceId audio_play(SoundId s, const PlayParams& p);
inline VoiceId audio_play_ui(SoundId s, f32 gain = 1.f) { PlayParams p; p.spatial = false; p.gain = gain; p.reverb = 0; p.bus = Bus::Ui; return audio_play(s, p); }
void audio_update(VoiceId v, vec3 pos, f32 gain, f32 pitch, f32 occlusion = 0.f);
void audio_stop(VoiceId v, f32 fade_s = .05f);
f32 audio_length(SoundId s);                                // seconds of its longest variant, 0 when unknown
void audio_stop_all(f32 fade_s = .05f);
bool audio_playing(VoiceId v);
void audio_listener(vec3 pos, quat rot, vec3 vel);
void audio_room(f32 size_m, f32 wetness, f32 damping);      // store hall, trailer, outside
void audio_bus_gain(Bus b, f32 gain); void audio_master(f32 gain);
void audio_duck(f32 amount, f32 seconds);                   // explosions and near misses: muffled hearing + tinnitus
void audio_mix(f32* stereo, int frames);                    // 48 kHz interleaved
void audio_radio(f32 (*fill)(f32* mono, int frames));       // the walkie-talkie: called on the sound thread for every block, 48 kHz. It fills all of `mono` and returns how far the game steps back for it, 0..1. In a fight the mixer raises it by up to 6 dB. No room, no walls, no deaf ears. nullptr = off
struct AudioStats { int voices = 0; f32 peak = 0, cpu_ms = 0; int waiting = 0; f32 reduction_db = 0, loud = 0; }; AudioStats audio_stats();   // voices = really mixed, waiting = kept silent for lack of room, cpu_ms = milliseconds of processor time per second of sound (10 = 1% of a core), loud = how loud the loudspeakers are right now in the range of a voice, 250 to 3500 Hz (root mean square of the last moments): so much can a microphone hear of them
} // namespace bf
