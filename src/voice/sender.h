// Black Friday - our own voice on its way out: what the microphone hears becomes packets for the network (what is in one: talker.h). No thread and no clock of its own, so tests can run it in made-up time.
#pragma once
#include "voice/capture.h"
#include "voice/talker.h"
namespace bf::voice {
constexpr int MAIN = 88, COPY = 36;                         // bytes: a packet's own speech, and the beginning of the packet before it once more
class Sender {
public:
    struct Packet { u8 d[HEAD + MOST]; u8 n; };
    std::vector<Packet> out;                                // finished packets, whoever feeds takes them away
    Capture cap;
    void feed(const f32* x, int n, Capture::Mode mode, f32 gain, int me, f64 now);              // n = 0: nothing new, only time has passed. That is needed, too: the end is said three times
    void cut();                                             // the microphone is closed: that was the end
    bool busy() const { return ends > 0; }
private:
    void add(u8 flags, int copy_n, const u8* d, int n, int me);
    Encoder codec; u8 last[COPY] = {}; int last_n = 0; u16 number = (u16)os_random_u64(); int ends = 0; f64 end_at = 0;
};
} // namespace bf::voice
