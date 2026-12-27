#include "voice/sender.h"
namespace bf::voice {
void Sender::add(u8 flags, int copy_n, const u8* d, int n, int me) {
    Packet p; p.d[0] = (u8)(flags | (me & 3) << 3); p.d[1] = (u8)number; p.d[2] = (u8)(number >> 8); p.d[3] = (u8)(copy_n | VERSION << 6); if (copy_n) std::memcpy(p.d + HEAD, last, (size_t)copy_n);
    if (n) std::memcpy(p.d + HEAD + copy_n, d, (size_t)n);
    p.n = (u8)(HEAD + (size_t)(copy_n + n)); out.push_back(p);
}
void Sender::feed(const f32* x, int n, Capture::Mode mode, f32 gain, int me, f64 now) {
    if (n) cap.feed(x, n, mode, gain, now);
    int packs = 0; for (const auto& p : cap.out) packs += !p.empty;
    for (const auto& p : cap.out) {
        if (p.empty) { ends = 3; end_at = 0; last_n = 0; continue; }
        if (ends) { number++; ends = 0; }
        if (p.first) { codec.reset(); last_n = 0; }
        u8 d[MAIN]; const int k = codec.encode(p.pcm, d, MAIN); add((u8)((p.first ? FIRST : 0) | (--packs > 0 ? EARLY : 0)), last_n, d, k, me); last_n = std::min(k, COPY); std::memcpy(last, d, (size_t)last_n); number++;            // several at once: the first ones have waited
    }
    cap.out.clear();
    if (ends && now >= end_at) { add(LAST, 0, nullptr, 0, me); end_at = now + .06; if (!--ends) number++; }             // that it is over is said three times: only a few bytes, and without them the others wait for more
}
void Sender::cut() { if (cap.sending()) { ends = 3; end_at = 0; last_n = 0; } cap.reset(); }
} // namespace bf::voice
