#include "voice/voice.h"
#include "voice/pretend.h"
#include "voice/sender.h"
#include <condition_variable>
#include <mutex>
#include <thread>
namespace bf {
using namespace voice;
namespace {
constexpr auto RLX = std::memory_order_relaxed;
constexpr f32 TAP_S = .25f;                                 // a shorter press switches the line on or off
enum State : int { Closed, Opening, Open, Failed };
struct Order {                                              // what the game wants from the voice thread
    bool open = false, test = false, list = false, quit = false; Capture::Mode mode = Capture::Off; f32 gain = 1; int me = 0; std::string mic;
    bool same(const Order& o) const { return open == o.open && test == o.test && !o.list && quit == o.quit && mode == o.mode && gain == o.gain && me == o.me && mic == o.mic; }
};
struct Set {
    std::unique_ptr<MicSource> mic; void (*send)(const void*, size_t) = nullptr; std::thread thread; std::atomic<bool> over{true}; std::mutex mu; std::condition_variable cv; Order order; bool news = false; std::vector<std::string> names;
    std::atomic<int> state{Closed}, opened{0}; std::atomic<const char*> trouble{nullptr}; std::atomic<bool> sending{false}, aloud{false}, device{true}; std::atomic<f32> mine{0}; std::atomic<u32> bytes{0}, packets{0};
    bool armed = false, down = false, open = false, mine_was = false; f32 held = 0;          // the game's own: the talk key
    Talker talker[VOICE_PLAYERS]; std::mutex in; std::atomic<u32> muted{0}, clicks{0}; std::atomic<f32> volume{1}, voices{0}, game{0};       // voices, game: how loud our loudspeakers are. note: what our own microphone has heard lately (again.h). aloud: we are talking, and our loudspeakers can be heard in our microphone
    Before note; Radio own; u32 click_seen = 0; f32 duck = 0; f64 clock = 0;                               // the sound thread's own
    std::mutex facts; Meter meter[VOICE_PLAYERS] = {Meter(0), Meter(1), Meter(2), Meter(3)};  // only without a sound device
};
Set& set() { static Set* s = new Set; return *s; }          // never taken down: the last packet or the last sound may still be on its way when the program ends
const char* sentence(const std::string& why) {              // these texts live as long as the program, so a picture can show one while the next is being made
    static std::mutex mu; static std::vector<std::unique_ptr<std::string>> all; std::lock_guard lk(mu); for (auto& t : all) if (*t == why) return t->c_str();
    all.push_back(std::make_unique<std::string>(why)); return all.back()->c_str();
}

void mix(Set& s, f32* mono, int n, f64 now, bool measure) {
    std::memset(mono, 0, sizeof(f32) * (size_t)n); const f32 dt = (f32)n / 48000, v = s.volume.load(RLX); f32 one[480], e = 0; bool any = false; static const f64 shared = shared_now() - time_now();
    for (int i = 0; i < VOICE_PLAYERS; i++) {
        std::memset(one, 0, sizeof(f32) * (size_t)n); s.talker[i].play(one, n, now, v); any = any || s.talker[i].talking(); for (int k = 0; k < n; k++) mono[k] += one[k];
        if (measure) { std::lock_guard lk(s.facts); s.meter[i].hear(one, n, 48000, now + shared); }
    }
    for (int i = 0; i < n; i++) e += mono[i] * mono[i];
    if (const u32 c = s.clicks.load(RLX); c != s.click_seen) { s.own.key((c & 1) != 0); s.click_seen = c; }
    if (const int k = s.own.tail(one, n); k) for (int i = 0; i < k; i++) mono[i] += one[i] * .5f * v;       // our own click
    s.voices.store(std::max(std::sqrt(e / (f32)n), s.voices.load(RLX) * (1 - dt / .1f)), RLX); s.duck = any || s.aloud.load(RLX) ? std::min(1.f, s.duck + dt / .06f) : std::max(0.f, s.duck - dt / .35f);
}

void work(Set& s) {
    auto out = std::make_unique<Sender>(); out->cap.note = &s.note; bool open = false, tested = false, loop = false, pressed = false; std::string name; f64 again_at = 0, heard_at = 0, open_at = 0, pulled = time_now(), last = pulled, room_told = 0; std::vector<f32> buf(4800); f32 peak = 0, no_voice = 0;       // loop: back into our own ears instead of out. peak: the loudest sample since it was opened. no_voice: seconds with the key down in which nobody spoke
    const char* wrong = nullptr;                             // what is the matter with the microphone, until it is mended
    const auto post = [&](int me) {
        for (const Sender::Packet& p : out->out) { if (p.d[0] & FIRST) loop = tested; if (loop) { std::lock_guard lk(s.in); s.talker[me].take(p.d, p.n, time_now()); } else { if (s.send) s.send(p.d, p.n); s.bytes.fetch_add(p.n, RLX); s.packets.fetch_add(1, RLX); } } out->out.clear();
    };
    const auto cut = [&] { out->cut(); s.sending = s.aloud = false; s.mine = 0; }; const auto shut = [&](State now) { if (open) s.mic->close(); open = false; cut(); s.state = now; };
    for (;;) {
        Order o; { std::unique_lock lk(s.mu); s.cv.wait_for(lk, std::chrono::milliseconds(open || out->busy() || !s.device ? 5 : 250), [&] { return s.news; }); s.news = false; o = s.order; s.order.list = false; }
        if (o.quit) break;
        if (o.list) { auto n = s.mic->names(); std::lock_guard lk(s.mu); s.names = std::move(n); }
        const bool want = o.open || o.test; const f64 now = time_now(); const f32 dt = (f32)std::min(now - last, .1); last = now; const char* hint = nullptr;
        if (open && (!want || o.mic != name)) shut(Closed);
        if (!want) { wrong = nullptr; again_at = 0; no_voice = 0; s.state = Closed; }
        if (o.test != tested) { cut(); out->feed(nullptr, 0, Capture::Off, 1, o.me, now); post(o.me); tested = o.test; }
        if (want && !open && now >= again_at) {
            s.state = Opening; std::string why; name = o.mic; if (s.mic->open(name, why)) { open = true; s.opened++; s.state = Open; wrong = nullptr; no_voice = 0; open_at = heard_at = time_now(); peak = 0; }
            else { s.state = Failed; wrong = sentence(why.empty() ? "The microphone cannot be opened." : why); again_at = time_now() + 3; }
        }
        if (open) {
            int n = 0; out->cap.ears = std::max(s.voices.load(RLX), s.game.load(RLX)); out->cap.across = -120; const bool heard = out->cap.leak_db() > -32; for (Talker& t : s.talker) { out->cap.across = std::max(out->cap.across, t.across()); t.aloud.store(heard, RLX); }
            while ((n = s.mic->read(buf.data(), 4800)) > 0) { heard_at = now; if (peak < 1e-5f) { for (int i = 0; i < n; i++) peak = std::max(peak, std::fabs(buf[(size_t)i])); if (peak >= 1e-5f) wrong = nullptr; } out->feed(buf.data(), n, o.test ? Capture::Gate : o.mode, o.gain, o.me, now); if (n < 4800) break; }
            s.sending.store(out->cap.sending(), RLX); s.aloud.store(out->cap.sending() && heard, RLX); s.mine.store(out->cap.level(), RLX);
            if (n < 0) { shut(Failed); wrong = "The microphone is gone."; again_at = now + 2; }
            else if (now - heard_at > 2.5) { wrong = "The microphone delivers no sound."; peak = 0; } else if (peak < 1e-5f && now - open_at > 2 && heard_at > open_at) wrong = "The microphone is silent. Is it switched off?";
            const bool down = o.mode == Capture::Key; if (down && !pressed) no_voice = 0; pressed = down; no_voice = out->cap.speech() ? 0.f : down ? no_voice + dt : no_voice;           // every press counts from the start; what he read stays until then
            if (no_voice > 4) hint = "The microphone hears no voice. Is it the right one?";
            if (o.mode == Capture::Gate && !room_told && (out->cap.across > -119 || out->cap.round().sure())) room_told = now + 6;
            if (now < room_told) hint = "An open line echoes in one room. Hold the key to talk.";
        }
        out->feed(nullptr, 0, Capture::Off, 1, o.me, now); post(o.me); s.trouble = wrong ? wrong : hint;
        if (!s.device) for (f32 b[480]; pulled < time_now(); pulled += .01) mix(s, b, 480, pulled, true); else pulled = time_now();
    }
    shut(Closed); out->feed(nullptr, 0, Capture::Off, 1, 0, time_now()); post(0); s.over = true;
}
void tell(Set& s, const Order& o) { { std::lock_guard lk(s.mu); if (s.order.same(o)) return; const bool list = s.order.list || o.list; s.order = o; s.order.list = list; s.news = true; } s.cv.notify_one(); }
}

void voice_start(std::unique_ptr<MicSource> mic, void (*send)(const void*, size_t)) {
    voice_stop(); Set& s = set(); s.mic = std::move(mic); s.send = send; Printer{}.next(nullptr); for (Talker& t : s.talker) { t.note = &s.note; t.hush(); } s.order = Order{}; s.armed = s.down = s.open = false; s.opened = 0; if (!s.mic) return;
    s.over = false; try { s.thread = std::thread([&s] { work(s); }); } catch (...) { s.over = true; LOGW("no thread left for the walkie-talkie"); }
}
void voice_stop() {
    Set& s = set(); if (!s.thread.joinable()) return;
    { std::lock_guard lk(s.mu); s.order.quit = true; s.news = true; } s.cv.notify_one(); for (int i = 0; i < 300 && !s.over; i++) sleep_seconds(.01);
    if (s.over) { s.thread.join(); s.mic.reset(); } else { s.thread.detach(); (void)s.mic.release(); }          // a sound system that hangs must not keep the game from ending
}

VoiceNow voice_frame(const VoiceWant& w, f32 dt) {
    Set& s = set(); VoiceNow r; if (!(w.on && w.room && w.others)) s.armed = s.down = s.open = false;
    else {
        if (w.hit) { s.down = true; s.held = 0; if (w.always && !s.armed) s.open = true; s.armed = true; }         // the one and only way to open the microphone in a game: the player's own finger on the key
        if (s.down) { s.held += dt; if (!w.key) { s.down = false; if (s.held < TAP_S && !w.always && (s.open || !w.hold)) s.open = !s.open; } }
    }
    Order o; o.open = s.armed; o.test = w.test; o.list = w.list; o.gain = w.gain; o.me = w.me & 3; o.mic = w.mic; o.mode = s.down && (s.held >= TAP_S || !s.open) ? Capture::Key : s.open ? Capture::Gate : Capture::Off; if (s.thread.joinable()) tell(s, o);
    const u32 mute = w.on ? w.muted : 15u, was = s.muted.exchange(mute, RLX); for (int i = 0; i < VOICE_PLAYERS; i++) if (mute >> i & 1 && !(was >> i & 1)) s.talker[i].hush();
    s.volume.store(clampf(w.volume, 0, 4), RLX); s.game.store(clampf(w.ears, 0, 4), RLX);
    r.open = s.open; r.mine = s.sending.load(RLX) && !w.test; r.trouble = s.armed || w.test ? s.trouble.load(RLX) : nullptr;
    const bool live = s.state == Open && (s.open || (r.mine && s.down)); if (live != s.mine_was) { s.mine_was = live; s.clicks.fetch_add((s.clicks.load(RLX) & 1) == (live ? 1u : 0u) ? 2 : 1, RLX); }       // our own click: the line is really there now, or it is closed again
    for (int i = 0; i < VOICE_PLAYERS; i++) { const bool on = i == o.me ? r.mine : w.room && s.talker[i].talking(); r.talking |= (u8)(on << i); r.level[i] = i == o.me ? (r.mine || w.test ? s.mine.load(RLX) : 0.f) : on ? s.talker[i].level() : 0.f; }
    return r;
}
std::vector<std::string> voice_mics() { Set& s = set(); std::lock_guard lk(s.mu); return s.names; }
void voice_take(int from, const u8* d, size_t n, f64 at) { Set& s = set(); if (from < 0 || from >= VOICE_PLAYERS || s.muted.load(RLX) >> from & 1) return; std::lock_guard lk(s.in); s.talker[from].take(d, n, at); }
void voice_forget(int p) { if (p >= 0 && p < VOICE_PLAYERS) set().talker[p].hush(); }
f32 voice_mix(f32* mono, int n) {                           // a sound device asks in bursts, the voices want an even clock
    Set& s = set(); const f32 dt = (f32)n / 48000; const f64 now = time_now(); s.clock += dt; s.clock = std::fabs(now - s.clock) > .2 ? now : s.clock + (now - s.clock) * .004; mix(s, mono, n, s.clock, false); return s.duck;
}
void voice_ears(bool device) { set().device = device; }
VoiceFacts voice_facts(int p) {
    VoiceFacts f; Set& s = set(); if (p < 0 || p >= VOICE_PLAYERS) return f;
    const Heard h = s.talker[p].heard(); f.packets = h.packets; f.lost = h.lost; f.mended = h.mended; f.late = h.late; f.wait_ms = h.wait_ms; f.cushion_ms = h.cushion_ms; f.seconds = h.seconds;
    std::lock_guard lk(s.facts); const Meter& m = s.meter[p]; f.pitch = m.pitch(); f.delay_ms = m.delay_ms(); f.loud_db = m.loud_db(); f.sentences = m.sentences; return f;
}
int voice_mic_opened() { return set().opened; } bool voice_mic_open() { return set().state == Open; } u32 voice_sent_bytes() { return set().bytes; } u32 voice_sent_packets() { return set().packets; }
} // namespace bf
