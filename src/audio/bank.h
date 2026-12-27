// Black Friday - all loaded sounds. Read-only while the mixer runs.
#pragma once
#include "audio/bfw.h"
#include <string>
namespace bf {
struct SoundData {                                          // one file
    std::string name; int channels = 1; i64 frames = 0, loop_start = 0, loop_end = 0; bool loop = false, stream = false; u8 priority = 100;
    f32 gain = 1, pitch_var = 0, gain_var_db = 0; f64 rate = 48000;       // rate: samples per second in the file, 48000 or 24000
    f32 seconds() const { return (f32)((f64)frames / rate); }
    static constexpr int GUARD = 8;                         // extra frames on both sides so interpolation never needs a bounds check
    std::vector<i16> pcm; std::vector<u8> packed;           // pcm: GUARD + frames + GUARD, interleaved; packed: ADPCM blocks of streamed sounds
    const i16* at(i64 frame) const { return pcm.data() + (frame + GUARD) * channels; }
};
struct SoundGroup { std::string name; std::vector<int> files; f32 seconds = 0; u32 last = 0; };      // "step_wet" -> step_wet_0..n
struct SoundBank { std::vector<SoundData> data; std::vector<SoundGroup> groups; std::unordered_map<std::string, u16> index; u64 bytes = 0; };
bool sound_parse(const std::vector<u8>& file, SoundData& out);   // false on anything damaged; never reads out of bounds
void bank_load(SoundBank& b);                                    // every data/snd/*.bfw
} // namespace bf
