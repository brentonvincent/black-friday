// The mixer. Two threads touch it: the game calls audio_play/update/stop, the sound device's thread calls audio_mix.
// They share a table of slots and never wait for each other: the game claims a free slot, fills it and flips `state`; the mixer picks it up at the next
// block and flips it back to free when the sound is over. Position, level and pitch are plain atomics where the newest value wins, so nothing can overflow.
#include "audio/audio.h"
#include "audio/bank.h"
#include "audio/reverb.h"
#include <atomic>
#include <chrono>
#include <thread>
#if defined(__x86_64__) || defined(__i386__)
#include <xmmintrin.h>
#endif
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC optimize("O3")
#endif
namespace bf {
namespace {
constexpr f32 FS = 48000.f; constexpr int BLOCK = 128, SLOTS = 224, REAL = 48, EAR = 64 /* longest delay between the ears, in samples */, BUSES = (int)Bus::COUNT;
using af32 = std::atomic<f32>; constexpr auto RLX = std::memory_order_relaxed; constexpr auto ACQ = std::memory_order_acquire; constexpr auto REL = std::memory_order_release;
enum : u32 { FREE, STARTING, PLAYING };
struct Slot {
    std::atomic<u32> state{FREE}; std::atomic<u32> gen{0};
    af32 x{0}, y{0}, z{0}, gain{1}, pitch{1}, occlusion{0}, stop{-1};                        // stop >= 0: fade out over that many seconds
    int file = 0; PlayParams p; f32 var_gain = 1, var_pitch = 1; u8 priority = 100; int sync_slot = -1; u32 sync_gen = 0;    // written before `state`, read once by the mixer
    u8 g_priority = 0; bool g_loop = false;                                                  // the game thread's own notes
};
enum Group : u8 { WORLD, BED, CLEAN, GROUPS };               // WORLD goes deaf after an explosion, BED (music, rain) also dips under gunfire, CLEAN (interface) never changes
struct Voice {
    const SoundData* d = nullptr; f64 pos = 0; bool live = false, real = false, fresh = true, spatial = true, loop = false; Bus bus = Bus::Sfx; Group group = WORLD; f32 prio = 100;
    f32 near_m = 1, far_m = 60, reverb = 1, doppler = 0, var_gain = 1, var_pitch = 1, speed = 1;       // speed: file frames per output frame
    f32 gain = 1, pitch = 1, occlusion = 0, dist = 0, dist_v = 0; vec3 at;                    // smoothed
    f32 env = 1, env_step = 0; bool stopping = false;                                         // fade in and out
    f32 t_gl[2] = {}, t_gh[2] = {}, t_delay[2] = {}, t_send[2] = {}, t_lp = 1, rate = 1, level = 0, score = 0;               // where this block should end up
    f32 gl[2] = {}, gh[2] = {}, delay[2] = {}, send[2] = {}, lp_k = 1, lp1[2] = {}, lp2[2] = {};                              // where the last block ended
    f32 hist[EAR] = {}; i64 page = -1; i16 cache[ADPCM_FRAMES * 2];
};
struct Mixer {
    SoundBank bank; Slot slot[SLOTS]; Voice voice[SLOTS]; Reverb room[2]; int cur = 0; bool have_room = false;
    // game -> mixer
    std::atomic<u32> pose_seq{0}, room_seq{0}, duck_seq{0}, stop_all_seq{0}; af32 pose[7]; af32 room_p[3]; af32 duck_amount{0}, duck_s{0}, stop_all_s{.05f};
    // game thread only
    std::atomic_flag producer = ATOMIC_FLAG_INIT; Rng rng{0xB1ACF1}; int next_slot = 0; vec3 ear_pos; std::unordered_map<std::string, bool> missing;
    // mixer thread only
    vec3 lis_pos; quat lis_rot; u32 room_seen = 0, duck_seen = 0, stop_seen = 0; f32 bus_now[BUSES], master_now = 1; f32 wet_now = 0;
    f32 duck_to = 0, duck_hold = 0, duck_len = 1, duck_wait = 0, duck_now = 0, ring_amp = 0; f64 ring_phase[2] = {}; f32 duck_lp[2][GROUPS][2] = {}, duck_k = 1, duck_g[GROUPS] = {1, 1, 1};
    f32 side = 0, bed_dip[2] = {1, 1}, comp_env = 0, comp_g = 1, radio = 0 /* 0..1: how far the game steps back for it */, radio_up = 0 /* dB: so much louder is it in a fight */, around = 0 /* how loud the store has been lately */, ear_hp[2][2] = {}, ear_lp[2] = {}, dc_x[2] = {}, dc_y[2] = {};
    static constexpr int LOOK = 96; f32 la[2][LOOK] = {}, need[LOOK], hold[LOOK]; int la_at = 0; f32 lim_state = 1, hold_sum = LOOK;                 // limiter: 2 ms of warning
    std::atomic<int> st_voices{0}, st_wait{0}; af32 st_peak{0}, st_cpu{0}, st_red{0}, st_loud{0}; f32 peak = 0, cpu = 0, red = 0, loud = 0;
    f32 shade[GROUPS][2] = {}, win_min = 1; int order[SLOTS]; alignas(16) f32 work[REAL + 8][2][EAR + BLOCK];         // work: one row per mixed voice and channel, its recent past in front
};
Mixer* M = nullptr;                                         // game side; the mixer thread only follows it while `g_live` is set, see audio_mix and audio_shutdown
std::atomic<Mixer*> g_live{nullptr}; std::atomic<int> g_inside{0}; std::atomic<f32 (*)(f32*, int)> g_radio{nullptr};              // g_radio: the walkie-talkie fills a block of its own
af32 g_bus[] = {1, 1, 1, 1, 1, 1}, g_master{1};               // the volume sliders live outside the mixer: the program sets them before it starts the sound
static_assert(std::size(g_bus) == BUSES);
f32 db(f32 v) { return std::exp2(v * .166096405f); }
f32 to_db(f32 amp) { return 6.0205999f * std::log2(amp); }
f32 pole(f32 hz) { return hz >= 23000.f ? 1.f : 1.f - std::exp(-TAU * hz / FS); }
struct Lock { std::atomic_flag& f; explicit Lock(std::atomic_flag& x) : f(x) { while (f.test_and_set(ACQ)) std::this_thread::yield(); } ~Lock() { f.clear(REL); } };       // only between game-side threads, the mixer never takes it
int slot_of(VoiceId v) { const int i = (int)(v & 255) - 1; return M && v && i >= 0 && i < SLOTS && M->slot[i].gen.load(RLX) == v >> 8 && M->slot[i].state.load(ACQ) != FREE ? i : -1; }

// ---------------------------------------------------------------- reading samples
// Returns `count` frames starting at `first` (interleaved); past the end of a one-shot there is silence, past the end of a loop its beginning.
const i16* gather(Voice& v, i64 first, int count, i16* tmp) {
    const SoundData& d = *v.d; const int ch = d.channels; const i64 end = v.loop ? d.loop_end : d.frames;
    if (!d.stream && first >= -SoundData::GUARD && first + count <= end + SoundData::GUARD) return d.at(first);
    for (int i = 0; i < count;) {
        i64 f = first + i; if (v.loop && f >= end) f = d.loop_start + (f - end) % (end - d.loop_start);
        if (f < 0 || f >= d.frames) { const int n = f < 0 ? (int)std::min<i64>(count - i, -f) : count - i; std::memset(tmp + i * ch, 0, sizeof(i16) * n * ch); i += n; continue; }
        int n = (int)std::min<i64>(count - i, (v.loop ? std::max(end, f + 1) : d.frames) - f);
        if (d.stream) {
            const i64 page = f / ADPCM_FRAMES; const int off = (int)(f % ADPCM_FRAMES); n = std::min(n, ADPCM_FRAMES - off);
            if (page != v.page) { for (int c = 0; c < ch; c++) adpcm_decode(d.packed.data() + (page * ch + c) * ADPCM_BLOCK, v.cache + c, ch); v.page = page; }
            std::memcpy(tmp + i * ch, v.cache + off * ch, sizeof(i16) * n * ch);
        } else std::memcpy(tmp + i * ch, d.at(f), sizeof(i16) * n * ch);
        i += n;
    }
    return tmp;
}
void wrap(Voice& v) { if (v.loop) { const f64 end = (f64)v.d->loop_end, len = (f64)(v.d->loop_end - v.d->loop_start); if (v.pos >= end) v.pos = v.d->loop_start + std::fmod(v.pos - end, len); } }
using v4 = f32 __attribute__((vector_size(16))); using i4 = i32 __attribute__((vector_size(16)));
inline v4 all4(f32 x) { return v4{x, x, x, x}; }
inline void turn4(v4& a, v4& b, v4& c, v4& d) { const v4 p = __builtin_shufflevector(a, b, 0, 4, 1, 5), q = __builtin_shufflevector(c, d, 0, 4, 1, 5), r = __builtin_shufflevector(a, b, 2, 6, 3, 7), s = __builtin_shufflevector(c, d, 2, 6, 3, 7); a = __builtin_shufflevector(p, q, 0, 1, 4, 5); b = __builtin_shufflevector(p, q, 2, 3, 6, 7); c = __builtin_shufflevector(r, s, 0, 1, 4, 5); d = __builtin_shufflevector(r, s, 2, 3, 6, 7); }      // rows become columns
// Plays n frames at the voice's rate into out[0..channels). Cubic interpolation over four neighbours.
void resample(Voice& v, int n, f32* const out[2]) {
    const int ch = v.d->channels; constexpr f32 S = 1.f / 32768.f; i16 tmp[(BLOCK * 4 + 12) * 2]; const f64 rate = v.rate; const i64 ip = (i64)v.pos; const f64 fr = v.pos - (f64)ip;
    if (rate == 1.0 && fr == 0.0) { const i16* p = gather(v, ip, n, tmp); if (ch == 1) for (int i = 0; i < n; i++) out[0][i] = p[i] * S; else for (int i = 0; i < n; i++) { out[0][i] = p[2 * i] * S; out[1][i] = p[2 * i + 1] * S; } }
    else {
        const int need = (int)(fr + rate * (n - 1)) + 4; const i16* p = gather(v, ip - 1, need, tmp); const f32 r = (f32)rate; f32 src[BLOCK * 4 + 12];
        const auto cubic = [](auto a, auto b, auto e, auto g, auto f) { return b + .5f * f * (e - a + f * (2.f * a - 5.f * b + 4.f * e - g + f * (3.f * (b - e) + g - a))); };
        for (int c = 0; c < ch; c++) {
            if (ch == 1) for (int j = 0; j < need; j++) src[j] = p[j] * S; else for (int j = 0; j < need; j++) src[j] = p[2 * j + c] * S;
            f32* o = out[c]; int i = 0; v4 at{(f32)fr, (f32)fr + r, (f32)fr + 2 * r, (f32)fr + 3 * r};
            for (; i + 4 <= n; i += 4, at += 4 * r) {
                const i4 k = __builtin_convertvector(at, i4); v4 x[4]; for (int l = 0; l < 4; l++) std::memcpy(&x[l], src + k[l], 16);
                turn4(x[0], x[1], x[2], x[3]); const v4 y = cubic(x[0], x[1], x[2], x[3], at - __builtin_convertvector(k, v4)); std::memcpy(o + i, &y, 16);
            }
            for (; i < n; i++) { const f32 u = (f32)fr + r * i; const int k = (int)u; const f32* q = src + k; o[i] = cubic(q[0], q[1], q[2], q[3], u - k); }
        }
    }
    v.pos += rate * n; wrap(v);
}

// ---------------------------------------------------------------- where a voice sits: levels per ear, delay between the ears, muffling, reverb share
void place(Voice& v, f32 dt) {
    f32 direct = 1, send = v.reverb, fc = 24000.f;
    if (v.spatial) {
        const vec3 rel = rotate(conj(M->lis_rot), v.at - M->lis_pos); const f32 d = length(rel);
        if (v.fresh) { v.dist = d; v.dist_v = 0; }
        else { const f32 w = 22.f, a = w * w * (d - v.dist) - 2.f * w * v.dist_v; v.dist_v += a * dt; v.dist += v.dist_v * dt; }     // a critically damped follower turns 60 Hz position steps into a smooth speed
        const f32 near_m = std::max(.05f, v.near_m), att = near_m / std::max(d, near_m), u = d / std::max(v.far_m, near_m), fade = u >= 1.f ? 0.f : (1.f - u * u * u) * (1.f - u * u * u);
        direct = att * fade; send *= std::pow(std::max(att, 1e-6f), .45f) * fade * lerpf(1.f, .72f, v.occlusion); direct *= db(-9.f * v.occlusion);
        fc = d < 4.f ? 24000.f : 21000.f / (1.f + std::pow(d / 34.f, 1.25f)); if (v.occlusion > .001f) fc = std::min(fc, 21000.f) * std::pow(520.f / 21000.f, v.occlusion);
        const f32 close = sat(d / .6f), side = d > 1e-4f ? clampf(rel.x / d, -1.f, 1.f) * close : 0.f, back = d > 1e-4f ? sat(rel.z / d) * close : 0.f;
        const f32 amp[2] = {std::sqrt(.5f - .4345f * side), std::sqrt(.5f + .4345f * side)}, s1 = std::fabs(side), s2 = s1 * s1, itd = .0875f / 343.f * FS * (2.f * s1 + .5708f * s1 * s2 * s2);       // equal power; delay for a head 17.5 cm wide
        for (int e = 0; e < 2; e++) {
            const f32 away = e == 0 ? side : -side;                                           // > 0: this ear is in the shadow of the head
            v.t_gl[e] = direct * amp[e]; v.t_gh[e] = v.t_gl[e] * (away > 0 ? db(-9.f * away) : db(-1.5f * away)) * db(-4.5f * back); v.t_delay[e] = away > 0 ? itd : 0.f;
            v.t_send[e] = send * lerpf(.7071f, amp[e], .55f);
        }
    } else {
        direct = db(-9.f * v.occlusion); if (v.occlusion > .001f) fc = 21000.f * std::pow(520.f / 21000.f, v.occlusion);
        const f32 k = v.d->channels == 1 ? .7071f : 1.f; for (int e = 0; e < 2; e++) { v.t_gl[e] = v.t_gh[e] = direct * k; v.t_delay[e] = 0; v.t_send[e] = send * k; }
    }
    const f32 g = v.gain * v.var_gain * v.d->gain * M->bus_now[(int)v.bus]; for (int e = 0; e < 2; e++) { v.t_gl[e] *= g; v.t_gh[e] *= g; v.t_send[e] *= g; }
    v.t_lp = pole(fc); v.level = std::max({v.t_gl[0], v.t_gl[1], .5f * v.t_send[0], .5f * v.t_send[1]}) * (v.stopping ? v.env : 1.f);
    const f32 dop = v.spatial && v.doppler > 0 ? clampf(343.f / (343.f + clampf(v.dist_v, -150.f, 400.f) * v.doppler), .5f, 1.7f) : 1.f;
    const f32 want = clampf(v.pitch * v.var_pitch * dop, .1f, 3.9f) * v.speed; v.rate = v.fresh || std::fabs(want - v.rate) < 1e-5f ? want : v.rate + (want - v.rate) * .35f;
}
// Up to four voices go through their own two-stage low-pass side by side: x[] rows are filtered in place, k ramps from k0 to k1.
struct Dull { f32* x; f32 *s1, *s2; f32 k0, k1; };
void dull4(const Dull* w, int count, int n) {
    alignas(16) static thread_local f32 idle[BLOCK]; f32 z1 = 0, z2 = 0; Dull d[4]; for (int l = 0; l < 4; l++) d[l] = l < count ? w[l] : Dull{idle, &z1, &z2, 0, 0};
    v4 a{*d[0].s1, *d[1].s1, *d[2].s1, *d[3].s1}, b{*d[0].s2, *d[1].s2, *d[2].s2, *d[3].s2}, k{d[0].k0, d[1].k0, d[2].k0, d[3].k0}; const v4 dk = (v4{d[0].k1, d[1].k1, d[2].k1, d[3].k1} - k) * all4(1.f / n); int i = 0;
    for (; i + 4 <= n; i += 4) {
        v4 x[4]; for (int l = 0; l < 4; l++) std::memcpy(&x[l], d[l].x + i, 16);
        turn4(x[0], x[1], x[2], x[3]); for (v4& q : x) { k += dk; a += k * (q - a); b += k * (a - b); q = b; } turn4(x[0], x[1], x[2], x[3]);
        for (int l = 0; l < 4; l++) std::memcpy(d[l].x + i, &x[l], 16);
    }
    for (; i < n; i++) { k += dk; const v4 q{d[0].x[i], d[1].x[i], d[2].x[i], d[3].x[i]}; a += k * (q - a); b += k * (a - b); for (int l = 0; l < 4; l++) d[l].x[i] = b[l]; }
    for (int l = 0; l < 4; l++) { *d[l].s1 = a[l]; *d[l].s2 = b[l]; }
}
// First half of mixing a voice: its samples, faded and as one channel if it sits in the world, into its row.
void load_voice(Voice& v, int n, f32 row[2][EAR + BLOCK]) {
    f32* const in[2] = {row[0] + EAR, row[1] + EAR}; const bool stereo = v.d->channels == 2; resample(v, n, in);
    if (stereo && v.spatial) for (int i = 0; i < n; i++) in[0][i] = .7071f * (in[0][i] + in[1][i]);
    if (v.env != 1.f || v.env_step != 0.f) { f32 e = v.env; const int c = stereo && !v.spatial ? 2 : 1; for (int i = 0; i < n; i++) { e = clampf(e + v.env_step, 0.f, 1.f); for (int k = 0; k < c; k++) in[k][i] *= e; } v.env = e; if (e >= 1.f && v.env_step > 0) v.env_step = 0; }
    if (v.spatial) std::memcpy(row[0], v.hist, sizeof v.hist);
}
// Second half: into the two ears and the room. `shade` collects what the head keeps back; one filter per ear is enough for all voices together.
// t[i] runs from 1/n to 1; every level moves along it, so nothing ever jumps.
struct Buses { alignas(16) f32 dry[GROUPS][2][BLOCK], shade[GROUPS][2][BLOCK], send[2][BLOCK]; bool shaded[GROUPS]; };
void mix_voice(Voice& v, int n, f32 row[2][EAR + BLOCK], Buses& B, const f32* t, bool audible) {
    f32 gl[2], gh[2], sg[2]; for (int e = 0; e < 2; e++) { gl[e] = audible ? v.t_gl[e] : 0.f; gh[e] = audible ? v.t_gh[e] : 0.f; sg[e] = audible ? v.t_send[e] : 0.f; }
    if (v.fresh) for (int e = 0; e < 2; e++) { v.gl[e] = gl[e]; v.gh[e] = gh[e]; v.send[e] = sg[e]; v.delay[e] = v.t_delay[e]; }                 // a new sound starts at full strength, its attack is part of it
    const bool stereo = v.d->channels == 2;
    for (int e = 0; e < 2; e++) {
        const f32* x = row[!v.spatial && stereo ? e : 0] + EAR; f32 *__restrict o = B.dry[v.group][e], *__restrict s = B.send[e], *__restrict h = B.shade[v.group][e]; const f32 c = v.gh[e], dc = gh[e] - c, a = v.gl[e] - c, da = (gl[e] - gh[e]) - a, sn = v.send[e], ds = sg[e] - sn;
        if (sn != 0.f || ds != 0.f) for (int i = 0; i < n; i++) s[i] += x[i] * (sn + ds * t[i]);
        if (!v.spatial) { for (int i = 0; i < n; i++) o[i] += x[i] * (c + dc * t[i]); }
        else {
            const f32 d0 = v.delay[e], dd = clampf(v.t_delay[e] - d0, -6.f, 6.f), step = dd / n; const bool shade = a != 0.f || da != 0.f; B.shaded[v.group] |= shade;
            for (int i = 0; i < n;) {                       // the delay slides; between two whole numbers the taps stay the same
                const f32 dl = d0 + step * (i + 1); const int q = (int)dl; int end = n; if (step > 0) end = std::min(n, (int)((q + 1 - d0) / step)); else if (step < 0) end = std::min(n, (int)((d0 - q) / -step)); end = std::max(end, i + 1);
                const f32 *p = x - q, f0 = d0 - q; if (dd == 0.f && f0 == 0.f) for (int j = i; j < end; j++) o[j] += p[j] * (c + dc * t[j]); else for (int j = i; j < end; j++) o[j] += (p[j] + (p[j - 1] - p[j]) * (f0 + dd * t[j])) * (c + dc * t[j]);
                if (shade) for (int j = i; j < end; j++) h[j] += (p[j] + (p[j - 1] - p[j]) * (f0 + dd * t[j])) * (a + da * t[j]);
                i = end;
            }
            v.delay[e] = d0 + dd;
        }
        v.gl[e] = gl[e]; v.gh[e] = gh[e]; v.send[e] = sg[e];
    }
    if (v.spatial) std::memcpy(v.hist, row[0] + n, sizeof v.hist);
}

// ---------------------------------------------------------------- one block, at most BLOCK frames
void start_voices() {
    for (int pass = 0; pass < 2; pass++) for (int i = 0; i < SLOTS; i++) {                     // second pass: voices that follow another one, which must exist by then
        Slot& s = M->slot[i]; if (s.state.load(ACQ) != STARTING || (pass == 0) != (s.sync_slot < 0)) continue;
        Voice& v = M->voice[i]; const PlayParams& p = s.p; v.d = &M->bank.data[s.file]; v.live = true; v.real = false; v.fresh = true; v.spatial = p.spatial; v.loop = p.loop; v.bus = p.bus; v.prio = s.priority; v.page = -1;
        v.group = p.bus == Bus::Ui ? CLEAN : (p.bus == Bus::Music || p.bus == Bus::Ambience ? BED : WORLD); v.near_m = p.near_m; v.far_m = p.far_m; v.reverb = p.reverb; v.doppler = p.doppler; v.var_gain = s.var_gain; v.var_pitch = s.var_pitch; v.speed = (f32)(v.d->rate / 48000.0);
        v.pos = std::floor((f64)clampf(p.start, 0.f, 1e5f) * v.d->rate); if (s.sync_slot >= 0) { const Voice& m = M->voice[s.sync_slot]; if (m.live && M->slot[s.sync_slot].gen.load(RLX) == s.sync_gen) v.pos = m.pos * v.speed / m.speed; }
        if (v.loop) wrap(v);
        const f32 fade = p.fade_in > 0 ? p.fade_in : (v.pos > 0 ? .004f : 0.f); v.env = fade > 0 ? 0.f : 1.f; v.env_step = fade > 0 ? 1.f / (fade * FS) : 0.f; v.stopping = false;
        for (int e = 0; e < 2; e++) v.lp1[e] = v.lp2[e] = 0;
        std::memset(v.hist, 0, sizeof v.hist); s.state.store(PLAYING, REL);
    }
}
void free_voice(int i) { M->voice[i].live = false; M->slot[i].state.store(FREE, REL); }
void read_controls(f32 dt) {
    for (int tries = 0; tries < 4; tries++) { const u32 a = M->pose_seq.load(ACQ); if (a & 1) continue; f32 q[7]; for (int i = 0; i < 7; i++) q[i] = M->pose[i].load(RLX); std::atomic_thread_fence(ACQ); if (M->pose_seq.load(RLX) != a) continue; M->lis_pos = {q[0], q[1], q[2]}; M->lis_rot = {q[3], q[4], q[5], q[6]}; break; }
    const f32 k = 1.f - std::exp(-dt / .025f); for (int b = 0; b < BUSES; b++) M->bus_now[b] += (g_bus[b].load(RLX) - M->bus_now[b]) * k;
    if (const u32 r = M->room_seq.load(ACQ); r != M->room_seen) {
        M->room_seen = r; const RoomParams p{M->room_p[0].load(RLX), M->room_p[1].load(RLX), M->room_p[2].load(RLX)}; RoomParams& c = M->room[M->cur].room;
        if (!M->have_room) { M->room[M->cur].setup(p); M->have_room = true; }
        else if (std::fabs(p.size - c.size) > .12f * c.size || std::fabs(p.damp - c.damp) > .08f) { M->cur ^= 1; M->room[M->cur].setup(p); }                // the other one keeps ringing out
        else c.wet = p.wet;
    }
    if (const u32 q = M->duck_seq.load(ACQ); q != M->duck_seen) { M->duck_seen = q; const f32 a = sat(M->duck_amount.load(RLX)), s = clampf(M->duck_s.load(RLX), .05f, 12.f); if (a >= M->duck_now * .8f) { M->duck_to = a; M->duck_len = s; M->duck_hold = s * .3f; M->duck_wait = .035f; } }
    if (M->duck_wait > 0) M->duck_wait -= dt;                                                  // the blast itself is still heard sharply, then the ears close
    else if (M->duck_to > 0) { if (M->duck_now < M->duck_to) M->duck_now = std::min(M->duck_to, M->duck_now + dt / .06f); else if ((M->duck_hold -= dt) < 0) M->duck_to = 0; }
    else M->duck_now = std::max(0.f, M->duck_now - dt / std::max(.05f, M->duck_len * .7f));
}
void render(f32* out, int n) {
    const f32 dt = n / FS; read_controls(dt); start_voices();
    const u32 all = M->stop_all_seq.load(ACQ); const bool stop_all = all != M->stop_seen; M->stop_seen = all;
    // newest wishes of the game, distances, levels
    int count = 0; const f32 k = 1.f - std::exp(-dt / .018f);
    for (int i = 0; i < SLOTS; i++) {
        Voice& v = M->voice[i]; if (!v.live) continue;
        Slot& s = M->slot[i]; const vec3 to{s.x.load(RLX), s.y.load(RLX), s.z.load(RLX)}; const f32 kk = v.fresh ? 1.f : k; v.at = length2(to - v.at) > 100.f ? to : lerp(v.at, to, kk);
        v.gain += (s.gain.load(RLX) - v.gain) * kk; v.pitch += (s.pitch.load(RLX) - v.pitch) * kk; v.occlusion += (s.occlusion.load(RLX) - v.occlusion) * (v.fresh ? 1.f : kk * .35f);
        f32 stop = s.stop.load(RLX); if (stop_all && stop < 0) { stop = M->stop_all_s.load(RLX); s.stop.store(stop, RLX); }
        if (stop >= 0 && !v.stopping) { v.stopping = true; v.env_step = -1.f / std::max(48.f, stop * FS); }
        place(v, dt); v.score = v.level < 1e-5f ? -1000.f : v.prio * .25f + to_db(v.level) + (v.real ? 3.f : 0.f); M->order[count++] = i;
    }
    int wanted = std::min(count, REAL); if (count > REAL) std::partial_sort(M->order, M->order + REAL, M->order + count, [](int a, int b) { return M->voice[a].score > M->voice[b].score; });
    static thread_local Buses B; for (int g = 0; g < GROUPS; g++) { B.shaded[g] = false; for (int e = 0; e < 2; e++) std::memset(B.dry[g][e], 0, sizeof(f32) * n), std::memset(B.shade[g][e], 0, sizeof(f32) * n); } for (auto& s : B.send) std::memset(s, 0, sizeof(f32) * n);
    alignas(16) f32 ramp[BLOCK]; for (int i = 0; i < n; i++) ramp[i] = (f32)(i + 1) / n;
    auto& dry = B.dry; auto& send = B.send; int mixed = 0, waiting = 0, rows = 0, row_of[REAL + 8], row_voice[REAL + 8]; Dull dull[(REAL + 8) * 2]; int dulls = 0;
    const auto flush = [&] {                                // the rows that are ready: filter them four at a time, then into the ears
        for (int i = 0; i < dulls; i += 4) dull4(dull + i, std::min(4, dulls - i), n);
        for (int r = 0; r < rows; r++) { Voice& v = M->voice[row_voice[r]]; mix_voice(v, n, M->work[r], B, ramp, row_of[r] != 0); v.lp_k = v.t_lp; }
        rows = dulls = 0;
    };
    for (int o = 0; o < count; o++) {
        const int i = M->order[o]; Voice& v = M->voice[i]; const bool heard = o < wanted && v.score > -999.f;
        if (heard || v.real) {                              // a voice that lost its place fades out within this block
            if (!v.real && !v.fresh) for (int e = 0; e < 2; e++) { v.gl[e] = v.gh[e] = v.send[e] = 0; v.delay[e] = v.t_delay[e]; }
            if (rows == REAL + 8) flush();
            f32(*row)[EAR + BLOCK] = M->work[rows]; if (v.fresh) v.lp_k = v.t_lp;
            load_voice(v, n, row); for (int c = 0, m = v.d->channels == 2 && !v.spatial ? 2 : 1; c < m; c++) { if (v.lp_k >= 1.f && v.t_lp >= 1.f) v.lp1[c] = v.lp2[c] = row[c][EAR + n - 1]; else dull[dulls++] = {row[c] + EAR, &v.lp1[c], &v.lp2[c], v.lp_k, v.t_lp}; }
            row_voice[rows] = i; row_of[rows++] = heard; mixed += heard;
        } else { v.pos += (f64)v.rate * n; wrap(v); if (v.env_step != 0) v.env = clampf(v.env + v.env_step * n, 0.f, 1.f); waiting += v.score > -999.f; }
    }
    flush();
    for (int o = 0; o < count; o++) { const int i = M->order[o]; Voice& v = M->voice[i]; v.real = o < wanted && v.score > -999.f; v.fresh = false; if ((!v.loop && v.pos >= (f64)v.d->frames + EAR) || (v.stopping && v.env <= 0.f)) free_voice(i); }
    static const f32 SK = 1.f - std::exp(-TAU * 1300.f / FS);                                  // the head shades highs above about this pitch: only the lows of `shade` are added back
    for (int g = 0; g < GROUPS; g++) for (int e = 0; e < 2; e++) { f32 l = M->shade[g][e]; if (!B.shaded[g] && std::fabs(l) < 1e-9f) { M->shade[g][e] = 0; continue; } const f32* h = B.shade[g][e]; f32* o = dry[g][e]; for (int i = 0; i < n; i++) { l += SK * (h[i] - l); o[i] += l; } M->shade[g][e] = l; }
    // rooms
    for (int r = 0; r < 2; r++) { const bool on = r == M->cur; if (!M->have_room || (!on && M->room[r].silent())) continue; bool any = on; if (on && M->room[r].silent()) { any = false; for (int i = 0; i < n && !any; i++) any = send[0][i] != 0.f || send[1][i] != 0.f; } if (any || !M->room[r].silent()) M->room[r].add(send[0], send[1], dry[WORLD][0], dry[WORLD][1], n, on); }
    // deafened ears: everything but the interface turns dull and quiet, a faint ringing remains
    const f32 dk = M->duck_now, tk = dk > 0 ? pole(20000.f * std::pow(620.f / 20000.f, std::min(1.f, dk))) : 1.f;
    const f32 tg[GROUPS] = {db(-11.f * dk), db(-7.f * dk), 1.f};
    if (dk > 0 || M->duck_k < 1.f) {
        const f32 k0 = M->duck_k; M->duck_k = dk > 0 ? tk : (M->duck_k > .985f ? 1.f : M->duck_k + (1.f - M->duck_k) * .3f);
        for (int g = 0; g < CLEAN; g++) for (int e = 0; e < 2; e++) { f32 a = M->duck_lp[e][g][0], b = M->duck_lp[e][g][1], kk = k0, gg = M->duck_g[g]; const f32 ds = (M->duck_k - k0) / n, dg = (tg[g] - gg) / n; f32* x = dry[g][e]; for (int i = 0; i < n; i++) { kk += ds; gg += dg; a += kk * (x[i] - a); b += kk * (a - b); x[i] = b * gg; } M->duck_lp[e][g][0] = a; M->duck_lp[e][g][1] = b; }
        for (int g = 0; g < CLEAN; g++) M->duck_g[g] = tg[g];
    } else for (int g = 0; g < CLEAN; g++) for (int e = 0; e < 2; e++) M->duck_lp[e][g][0] = M->duck_lp[e][g][1] = dry[g][e][n - 1];
    const f32 ring_to = dk > .4f ? .011f * (dk - .4f) * (dk - .4f) / .36f : 0.f; M->ring_amp += (ring_to - M->ring_amp) * (1.f - std::exp(-dt / (ring_to > M->ring_amp ? .12f : .9f)));
    if (M->ring_amp > 1e-6f) for (int i = 0; i < n; i++) { const f32 a = (f32)std::sin(M->ring_phase[0]), b = (f32)std::sin(M->ring_phase[1]); M->ring_phase[0] += TAU * 5150.0 / 48000.0; M->ring_phase[1] += TAU * 5163.0 / 48000.0; dry[CLEAN][0][i] += M->ring_amp * (a + .5f * b); dry[CLEAN][1][i] += M->ring_amp * (b + .5f * a); }
    for (f64& p : M->ring_phase) if (p > 1e4) p = std::fmod(p, (f64)TAU);
    // gunfire pushes rain and music down for a moment, then a gentle compressor holds the fight together
    f32 e2 = 0; for (int i = 0; i < n; i++) e2 += dry[WORLD][0][i] * dry[WORLD][0][i] + dry[WORLD][1][i] * dry[WORLD][1][i]; e2 /= n;
    const f32 a_s = 1.f - std::exp(-dt / (e2 > M->side ? .012f : .38f)); M->side += (e2 - M->side) * a_s; const f32 side_db = 10.f * std::log10(M->side + 1e-9f), dip = db(-clampf((side_db + 27.f) * .42f, 0.f, 5.5f)), dip0 = M->bed_dip[0]; M->bed_dip[0] = dip;
    const f32 a_c = 1.f - std::exp(-dt / (e2 > M->comp_env ? .009f : .16f)); M->comp_env += (e2 - M->comp_env) * a_c; const f32 over = 10.f * std::log10(M->comp_env + 1e-9f) + 13.f, cg = over > 0 ? db(-over * .5f) : 1.f, cg0 = M->comp_g; M->comp_g = cg;
    const f32 m0 = M->master_now; M->master_now += (g_master.load(RLX) - m0) * (1.f - std::exp(-dt / .025f));
    // a friend on the walkie-talkie: his voice goes straight to both ears, the game steps back by 4 dB and the music by 9. The louder the store is, the louder is he, by up to 6 dB, and the game steps back a little further: he is understood in the middle of a fight and does not shout in a quiet break
    M->around += (e2 * cg * cg - M->around) * (1.f - std::exp(-dt / (e2 > M->around ? .35f : 1.8f))); const f32 up0 = M->radio_up, up = clampf((10.f * std::log10(M->around + 1e-9f) + 32.f) * .55f, 0.f, 6.f); M->radio_up = up;
    const f32 r0 = M->radio; if (const auto fill = g_radio.load(RLX)) { alignas(16) f32 talk[BLOCK]; M->radio = sat(fill(talk, n)); const f32 g0 = db(up0), g1 = db(up); for (int i = 0; i < n; i++) talk[i] *= lerpf(g0, g1, (f32)(i + 1) / n); for (int e = 0; e < 2; e++) for (int i = 0; i < n; i++) dry[CLEAN][e][i] += talk[i]; } else M->radio = 0;
    const f32 wg0 = cg0 * db(-(4.f + .5f * up0) * r0), wg = cg * db(-(4.f + .5f * up) * M->radio), bg0 = dip0 * db(-9.f * r0), bg = dip * db(-9.f * M->radio);
    // sum, subsonic cut, look-ahead limiter
    f32 pk = 0, power = 0; constexpr f32 CEIL = .891f; constexpr int L = Mixer::LOOK; f32 low = 1;
    for (int i = 0; i < n; i++) {
        const f32 t = (f32)(i + 1) / n, w = lerpf(wg0, wg, t), b = lerpf(bg0, bg, t), m = lerpf(m0, M->master_now, t); f32 x[2];
        for (int e = 0; e < 2; e++) { f32 v = (dry[WORLD][e][i] * w + dry[BED][e][i] * b + dry[CLEAN][e][i]) * m; if (!(v > -64.f && v < 64.f)) v = 0; const f32 y = v - M->dc_x[e] + .9974f * M->dc_y[e]; M->dc_x[e] = v; M->dc_y[e] = y; x[e] = y; }
        const f32 a = std::max(std::fabs(x[0]), std::fabs(x[1])), want = a > CEIL ? CEIL / a : 1.f; const int at = M->la_at;
        // smallest gain wanted in the next 2 ms, released slowly, then averaged over the same 2 ms: it arrives exactly in time and never jumps
        const f32 gone = M->need[at]; M->need[at] = want; if (want <= M->win_min) M->win_min = want; else if (gone <= M->win_min) { f32 mn = want; for (int j = 0; j < L; j++) mn = std::min(mn, M->need[j]); M->win_min = mn; }
        if (want <= M->lim_state) M->lim_state = want; else { const f32 mn = M->win_min; const f32 up = M->lim_state + (1.f - M->lim_state) * .00022f + 1e-6f; M->lim_state = std::min({mn, up, 1.f}); }
        M->hold_sum += M->lim_state - M->hold[at]; M->hold[at] = M->lim_state; const f32 g = std::min(1.f, M->hold_sum * (1.f / L)); low = std::min(low, g);
        for (int e = 0; e < 2; e++) { const f32 y = M->la[e][at] * g; M->la[e][at] = x[e]; out[2 * i + e] = clampf(y, -.98f, .98f); pk = std::max(pk, std::fabs(y)); f32 q = y; for (f32& l : M->ear_hp[e]) { l += .0322f * (q - l); q -= l; } M->ear_lp[e] += .37f * (q - M->ear_lp[e]); power += M->ear_lp[e] * M->ear_lp[e]; }
        if ((M->la_at = at + 1) == L) { M->la_at = 0; M->hold_sum = 0; for (f32 h : M->hold) M->hold_sum += h; }                                       // recount now and then, float sums drift
    }
    M->peak = std::max(pk, M->peak * std::exp(-dt / .6f)); M->red += (20.f * std::log10(low * cg) - M->red) * std::min(1.f, dt / .1f);
    M->st_voices.store(mixed, RLX); M->st_wait.store(waiting, RLX); M->st_peak.store(M->peak, RLX); M->st_red.store(M->red, RLX); M->loud = std::max(power / (f32)(2 * n), M->loud * std::exp(-dt / .015f)); M->st_loud.store(std::sqrt(M->loud), RLX);
}
} // namespace

// ---------------------------------------------------------------- public API
bool audio_init(bool) {                                     // the device itself belongs to src/platform, which pulls audio_mix()
    if (M) return true;
    Mixer* m = new Mixer(); bank_load(m->bank); for (auto& r : m->room) r.allocate();
    for (int b = 0; b < BUSES; b++) m->bus_now[b] = g_bus[b].load(RLX);
    m->master_now = g_master.load(RLX);
    m->pose[6] = 1.f; for (int i = 0; i < Mixer::LOOK; i++) m->need[i] = m->hold[i] = 1.f;
    M = m; audio_room(80, .5f, .6f); g_live.store(m);
    if (m->bank.groups.empty()) LOGW("no sounds found in snd/"); else LOGI("sound: %zu sounds in %zu files, %.1f MB", m->bank.groups.size(), m->bank.data.size(), m->bank.bytes / 1048576.0);
    return true;
}
void audio_shutdown() { if (!M) return; g_live.store(nullptr); while (g_inside.load() != 0) std::this_thread::yield(); delete M; M = nullptr; }
SoundId audio_find(std::string_view name) {
    if (!M || name.empty()) return 0;
    std::string n(name); auto it = M->bank.index.find(n); if (it != M->bank.index.end()) return it->second;
    Lock l(M->producer); if (M->missing.emplace(n, true).second) LOGW("no sound called %s", n.c_str());
    return 0;
}
f32 audio_length(SoundId s) { return M && s && s <= M->bank.groups.size() ? M->bank.groups[s - 1].seconds : 0.f; }
VoiceId audio_play(SoundId id, const PlayParams& p) {
    if (!M || !id || id > M->bank.groups.size() || !(p.gain > 0 || p.loop) || !std::isfinite(p.pos.x + p.pos.y + p.pos.z + p.gain + p.pitch + p.near_m + p.far_m + p.reverb + p.occlusion + p.start + p.fade_in + p.doppler)) return 0;
    Lock l(M->producer); SoundGroup& g = M->bank.groups[id - 1];
    if (p.spatial && !p.loop && length2(p.pos - M->ear_pos) > p.far_m * p.far_m) return 0;     // too far away to be heard at all
    const int nv = (int)g.files.size(); u32 pick = 0; if (nv > 1) { pick = (g.last + 1 + M->rng.next() % (nv - 1)) % nv; g.last = pick; } const int file = g.files[pick]; const SoundData& d = M->bank.data[file]; const u8 prio = p.priority ? p.priority : d.priority;
    int at = -1; for (int i = 0; i < SLOTS && at < 0; i++) { const int k = (M->next_slot + i) % SLOTS; if (M->slot[k].state.load(ACQ) == FREE) at = k; }
    if (at < 0) {                                           // table full: push out the least important one-shot so the next request finds room; loops always want their place
        int worst = -1; for (int i = 0; i < SLOTS; i++) { Slot& s = M->slot[i]; if (!s.g_loop && s.stop.load(RLX) < 0 && (worst < 0 || s.g_priority < M->slot[worst].g_priority)) worst = i; }
        if (worst >= 0 && M->slot[worst].g_priority <= prio) M->slot[worst].stop.store(.004f, RLX);
        return 0;
    }
    M->next_slot = (at + 1) % SLOTS; Slot& s = M->slot[at]; const u32 gen = (s.gen.load(RLX) + 1) & 0xffffff; s.gen.store(gen, RLX);
    s.file = file; s.p = p; s.p.reverb = clampf(p.reverb, 0.f, 4.f); s.p.near_m = clampf(p.near_m, .05f, 1e5f); s.p.doppler = clampf(p.doppler, 0.f, 4.f); s.priority = s.g_priority = prio; s.g_loop = p.loop; const bool vary = !p.loop && p.bus != Bus::Music; s.var_pitch = vary ? 1.f + d.pitch_var * M->rng.signed1() : 1.f; s.var_gain = vary ? db(d.gain_var_db * M->rng.signed1()) : 1.f;
    s.sync_slot = p.sync ? slot_of(p.sync) : -1; s.sync_gen = p.sync >> 8;
    s.x.store(p.pos.x, RLX); s.y.store(p.pos.y, RLX); s.z.store(p.pos.z, RLX); s.gain.store(clampf(p.gain, 0.f, 16.f), RLX); s.pitch.store(p.pitch, RLX); s.occlusion.store(sat(p.occlusion), RLX); s.stop.store(-1.f, RLX);
    s.state.store(STARTING, REL); return gen << 8 | (u32)(at + 1);
}
void audio_update(VoiceId v, vec3 pos, f32 gain, f32 pitch, f32 occlusion) {
    const int i = slot_of(v); if (i < 0 || !std::isfinite(pos.x + pos.y + pos.z + gain + pitch + occlusion)) return;
    Slot& s = M->slot[i]; s.x.store(pos.x, RLX); s.y.store(pos.y, RLX); s.z.store(pos.z, RLX); s.gain.store(clampf(gain, 0.f, 16.f), RLX); s.pitch.store(pitch, RLX); s.occlusion.store(sat(occlusion), RLX);
}
void audio_stop(VoiceId v, f32 fade_s) { if (const int i = slot_of(v); i >= 0) M->slot[i].stop.store(std::max(0.f, fade_s), RLX); }
void audio_stop_all(f32 fade_s) { if (!M) return; M->stop_all_s.store(std::max(0.f, fade_s), RLX); M->stop_all_seq.fetch_add(1, REL); }
bool audio_playing(VoiceId v) { return slot_of(v) >= 0; }
void audio_listener(vec3 pos, quat rot, vec3) {
    if (!M || !std::isfinite(pos.x + pos.y + pos.z + rot.x + rot.y + rot.z + rot.w)) return;
    M->ear_pos = pos; const f32 q[7] = {pos.x, pos.y, pos.z, rot.x, rot.y, rot.z, rot.w}; M->pose_seq.fetch_add(1, RLX); std::atomic_thread_fence(REL); for (int i = 0; i < 7; i++) M->pose[i].store(q[i], RLX); M->pose_seq.fetch_add(1, REL);
}
void audio_room(f32 size_m, f32 wetness, f32 damping) { if (!M || !std::isfinite(size_m + wetness + damping)) return; wetness = clampf(wetness, 0.f, 4.f); M->room_p[0].store(size_m, RLX); M->room_p[1].store(wetness, RLX); M->room_p[2].store(damping, RLX); M->room_seq.fetch_add(1, REL); }
void audio_bus_gain(Bus b, f32 gain) { if (b < Bus::COUNT && std::isfinite(gain)) g_bus[(int)b].store(clampf(gain, 0.f, 4.f), RLX); }
void audio_radio(f32 (*fill)(f32*, int)) { g_radio = fill; }
void audio_master(f32 gain) { if (std::isfinite(gain)) g_master.store(clampf(gain, 0.f, 2.f), RLX); }
void audio_duck(f32 amount, f32 seconds) { if (!M || !std::isfinite(amount + seconds)) return; M->duck_amount.store(amount, RLX); M->duck_s.store(seconds, RLX); M->duck_seq.fetch_add(1, REL); }
void audio_mix(f32* stereo, int frames) {
    if (frames <= 0) return;
    g_inside.fetch_add(1); Mixer* m = g_live.load();          // counted before looking, so audio_shutdown() cannot free it under our feet
    if (!m) { g_inside.fetch_sub(1); std::memset(stereo, 0, sizeof(f32) * 2 * frames); return; }
#if defined(__x86_64__) || defined(__i386__)
    const unsigned csr = _mm_getcsr(); _mm_setcsr(csr | 0x8040);                              // tiny numbers count as zero, otherwise fading filters get slow
#endif
    const auto t0 = std::chrono::steady_clock::now(); for (int at = 0; at < frames; at += BLOCK) render(stereo + 2 * at, std::min(BLOCK, frames - at));
    const f32 ms = std::chrono::duration<f32, std::milli>(std::chrono::steady_clock::now() - t0).count() * FS / frames; m->cpu += (ms - m->cpu) * std::min(1.f, frames / (FS * .5f)); m->st_cpu.store(m->cpu, RLX);
#if defined(__x86_64__) || defined(__i386__)
    _mm_setcsr(csr);
#endif
    g_inside.fetch_sub(1);
}
AudioStats audio_stats() { AudioStats s; if (M) { s.voices = M->st_voices.load(RLX); s.peak = M->st_peak.load(RLX); s.cpu_ms = M->st_cpu.load(RLX); s.waiting = M->st_wait.load(RLX); s.reduction_db = M->st_red.load(RLX); s.loud = M->st_loud.load(RLX); } return s; }
} // namespace bf
