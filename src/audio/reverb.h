// Black Friday - room sound: a handful of early echoes, then a 16-line feedback delay network. One object is one room; the mixer keeps two and
// feeds the new one while the old one rings out, so walking from the hall into a trailer never bends or cuts a tail.
#pragma once
#include "core/math.h"
namespace bf {
struct RoomParams { f32 size = 80, wet = .5f, damp = .6f; };    // longest wall in m; level; 0 = tiled and bright .. 1 = full of soft goods
class Reverb {
public:
    static constexpr int LINES = 16, RING = 8192, PRE = 16384, BLOCK = 128;                 // BLOCK: most frames per call
    void allocate(); void setup(const RoomParams& p);            // setup: silent start with new lengths
    void add(const f32* in_l, const f32* in_r, f32* out_l, f32* out_r, int n, bool feed);    // adds the wet signal to out; feed = false lets it ring out
    bool silent() const { return quiet_ > 48000 / 2; }           // half a second without a trace of sound
    RoomParams room; f32 seconds = 2;                            // seconds: decay time (60 dB) at 500 Hz
private:
    struct Allpass { std::vector<f32> m; int at = 0; };
    std::vector<f32> line_[LINES], pre_[2]; Allpass diff_[2][4];
    int len_[LINES] = {}, w_ = 0, pw_ = 0, predelay_ = 0, quiet_ = 1 << 20; f32 low_g_[LINES] = {}, high_g_[LINES] = {}, lp_[LINES] = {}, lp_k_ = .2f, hp_k_ = .01f, hp_[2] = {}, air_[2] = {}, air_k_ = .5f, out_lp_[2] = {}, out_k_ = .5f, lfo_ = 0;
    int tap_[2][12] = {}; f32 tap_g_[2][12] = {}; f32 er_ = 0, late_ = 0; f32 mod_[LINES] = {};
};
} // namespace bf
