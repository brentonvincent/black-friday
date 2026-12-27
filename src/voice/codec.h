// Black Friday - our own speech codec for the walkie-talkie. 40 ms of speech become as many bytes as there is room for.
//
// What matters most stands in front: a packet may be cut off after any byte and is still the same speech, only rougher. So one packet serves three purposes:
// whole for a good line, its front half for a relay, and the first few bytes once more in the next packet, in case this one gets lost.
// Every packet stands on its own. Neighbours only share a seam of 5 ms, in which one flows into the other.
//
// How: the speech is cut into 1, 2, 4 or 8 blocks (long ones for vowels, short ones for "t" and "k"), each block becomes its frequencies (DCT-IV, with the
// seams folded so that nothing doubles), loud ones are squeezed (x^POWER), and then the bits are sent plane by plane, the biggest first, through a range
// coder that guesses each bit from what is already known around it.
#pragma once
#include "core/core.h"
namespace bf::voice {
constexpr int RATE = 12000, PACK = 480, EDGE = 60;          // samples a second; new samples in a packet (40 ms); samples that two packets share
constexpr f32 PACK_S = (f32)PACK / RATE;
class Encoder {
public:
    int encode(const f32* pcm, u8* out, int bytes);         // PACK samples in, at most that many bytes out; returns how many, silence needs very few. What comes out belongs to the sound up to EDGE samples ago
    void reset() { *this = Encoder{}; }
private:
    f32 keep[EDGE] = {};
};
class Decoder {                                             // turns packets back into sound, and makes something up when one is missing. Never allocates, never throws, whatever the bytes are
public:
    void decode(const u8* d, int n, f32* out);              // PACK samples come out
    void conceal(f32* out);                                 // nothing came: the last sound goes on and dies away
    void reset() { *this = Decoder{}; }
private:
    void join(const f32* fresh, f32* out);
    f32 seam[EDGE / 2] = {};                                // the folded end of the last packet, it needs the beginning of the next one
    f32 past[PACK + 240] = {};                              // what came out last, for making something up
    f32 lost = 0; int lag = 0; f32 voiced = 0; u32 dice = 1;
};
} // namespace bf::voice
