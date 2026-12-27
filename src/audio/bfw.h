// Black Friday - sound file format data/snd/<name>.bfw and its codec. Writer: audio_src/bfw.py (keep both in step). Mono or stereo, 48 kHz, or 24 kHz for dark music and far rumbles.
// Little-endian: BfwHeader (64 bytes), then the samples.
//   codec 0: interleaved signed 16-bit PCM.
//   codec 1: 4-bit ADPCM in independent pages of 512 frames, so a player can start or loop anywhere. A page holds one 276-byte block per channel:
//            i16 h1, i16 h2 = the two samples before the page, then 16 groups of 32 samples: u8 head (high nibble = predictor, low nibble = step), 16 bytes
//            of signed nibbles, low nibble first. sample = clamp16(((C1*h1 + C2*h2 + 1024) >> 11) + nibble * STEP). The last page is padded with silence.
#pragma once
#include "core/core.h"
namespace bf {
constexpr u32 BFW_MAGIC = 0x31574642;                      // "BFW1"
enum BfwFlags : u8 { BFW_LOOP = 1, BFW_STREAM = 2 };       // STREAM: stays compressed in memory and is decoded while it plays (music, long beds)
#pragma pack(push, 1)
struct BfwHeader {
    u32 magic; u8 codec, channels, flags, priority;         // priority: default importance 0..255, used when PlayParams::priority is 0
    u32 rate, frames, loop_start, loop_end;                 // rate: 48000 or 24000; the others in frames of that rate, loop_end is one past the last looped frame
    f32 gain;                                               // play level chosen by the sound designer, linear; the samples themselves are stored near full scale
    f32 pitch_var, gain_var_db;                             // random change per play: 0.03 = up to 3% higher or lower; decibels up or down
    f32 loudness, peak;                                     // for people and tools: LUFS and sample peak in the store's units, measured before `gain`
    u32 data_bytes, data_hash;                              // fnv1a of the sample bytes
    u8 reserved[12];
};
#pragma pack(pop)
static_assert(sizeof(BfwHeader) == 64);

constexpr int ADPCM_FRAMES = 512, ADPCM_GROUP = 32, ADPCM_BLOCK = 4 + (ADPCM_FRAMES / ADPCM_GROUP) * (1 + ADPCM_GROUP / 2);
// Two-pole predictors (Q11) picked by clustering our own sounds, and step sizes about 4.7 dB apart.
constexpr i16 ADPCM_COEF[16][2] = {{0, 0}, {1024, 0}, {1741, 0}, {2007, 0}, {2150, -594}, {2703, -983}, {3113, -1311}, {3461, -1556}, {3707, -1741}, {3871, -1880}, {3973, -1966}, {4035, -2003}, {4067, -2023}, {1802, -1106}, {983, -1024}, {-922, -512}};
constexpr i16 ADPCM_STEP[16] = {1, 2, 3, 5, 9, 15, 26, 45, 77, 132, 227, 390, 670, 1152, 1981, 3407};
inline void adpcm_decode(const u8* src, i16* out, int stride) {     // one block of one channel -> ADPCM_FRAMES samples
    int h1 = (i16)(src[0] | src[1] << 8), h2 = (i16)(src[2] | src[3] << 8); src += 4;
    for (int g = 0; g < ADPCM_FRAMES / ADPCM_GROUP; g++) {
        const int c1 = ADPCM_COEF[*src >> 4][0], c2 = ADPCM_COEF[*src >> 4][1], step = ADPCM_STEP[*src & 15]; src++;
        for (int i = 0; i < ADPCM_GROUP; i++) {
            int q = (i & 1) ? *src++ >> 4 : *src & 15; q = (q ^ 8) - 8;
            int s = ((c1 * h1 + c2 * h2 + 1024) >> 11) + q * step; s = s < -32768 ? -32768 : (s > 32767 ? 32767 : s);
            *out = (i16)s; out += stride; h2 = h1; h1 = s;
        }
    }
}
} // namespace bf
