// What a player hears, from the real rules through the real soundscape and mixer, without a sound device.
//   test_client_audio                 every check, about a minute
//   BF_AUDIO_TMP=<folder> test_client_audio [scene ...]     also writes <scene>.wav there, to look at with audio_src/analyze.py
#include "test_game_sim_kit.h"
#include "client/bot.h"
#include "client/client.h"
#include "client/fx_grate.h"
#include "client/names.h"
#include "game/replication.h"
#include "ui/ui.h"
#include "ui/words.h"
#include "game/falls.h"
#include <functional>

static const char* out_dir() { return std::getenv("BF_AUDIO_TMP"); }
static f32 db(f32 x) { return 20.f * std::log10(std::max(x, 1e-7f)); }

// Nothing of the last scene may still ring in the room when the next one starts.
static void silence() { audio_stop_all(0); std::vector<f32> b(96000); for (int i = 0; i < 4; i++) audio_mix(b.data(), 48000); }
// Records what audio_mix gives out, and measures it.
struct Tape {
    std::vector<f32> v; f32 peak = 0, cpu_max = 0, squash = 0; f64 squash_sum = 0; f64 cpu = 0; int cpu_n = 0, most = 0, waiting = 0; bool bad = false;
    void roll(int frames) {
        const size_t at = v.size(); v.resize(at + (size_t)frames * 2); const f64 t = cpu_ms(); audio_mix(v.data() + at, frames); const f64 used = cpu_ms() - t; cpu += used; cpu_n += frames; cpu_max = std::max(cpu_max, (f32)(used / (frames / 48000.0)));
        for (size_t i = at; i < v.size(); i++) { if (!std::isfinite(v[i])) bad = true; peak = std::max(peak, std::fabs(v[i])); }
        const AudioStats a = audio_stats(); most = std::max(most, a.voices); waiting = std::max(waiting, a.waiting); squash = std::min(squash, a.reduction_db); squash_sum += a.reduction_db * frames;
    }
    f32 seconds() const { return (f32)v.size() / 96000.f; }
    f32 load() const { return cpu_n ? (f32)(cpu / (cpu_n / 48000.0)) / 10.f : 0.f; }                                    // percent of one core
    f32 rms(f32 from, f32 to) const { const size_t a = std::min(v.size(), (size_t)(from * 48000.f) * 2), b = std::min(v.size(), (size_t)(to * 48000.f) * 2); f64 q = 0; for (size_t i = a; i < b; i++) q += (f64)v[i] * v[i]; return b > a ? (f32)std::sqrt(q / (f64)(b - a)) : 0.f; }
    // how strong the lowest octaves are at one moment (two low-passes at 90 Hz), for heartbeats and other thumps
    std::vector<f32> thump(f32 from, f32 to, f32 step) const { std::vector<f32> o; f64 a = 0, b = 0, q = 0; const size_t s = (size_t)(from * 48000.f), e = std::min(v.size() / 2, (size_t)(to * 48000.f)), n = (size_t)(step * 48000.f); for (size_t i = s; i < e; i++) { a += .0117 * (.5 * (v[2 * i] + v[2 * i + 1]) - a); b += .0117 * (a - b); q += b * b; if ((i - s) % n == n - 1) { o.push_back((f32)std::sqrt(q / (f64)n)); q = 0; } } return o; }
    // loudness as people hear it: K weighting as in ITU-R BS.1770, over the whole stretch without gates
    f32 loud(f32 from, f32 to) const {
        const size_t a = std::min(v.size() / 2, (size_t)(from * 48000.f)), b = std::min(v.size() / 2, (size_t)(to * 48000.f)); if (b <= a) return -99; f64 sum = 0;
        for (int c = 0; c < 2; c++) { f64 x1 = 0, x2 = 0, y1 = 0, y2 = 0, u1 = 0, u2 = 0, w1 = 0, w2 = 0; for (size_t i = a; i < b; i++) { const f64 x = v[i * 2 + c], y = 1.53512485958697 * x - 2.69169618940638 * x1 + 1.19839281085285 * x2 + 1.69065929318241 * y1 - .73248077421585 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; const f64 w = y - 2 * u1 + u2 + 1.99004745483398 * w1 - .99007225036621 * w2; u2 = u1; u1 = y; w2 = w1; w1 = w; sum += w * w; } }
        return (f32)(-.691 + 10 * std::log10(sum / (f64)(b - a) + 1e-12));
    }
    void save(const std::string& name) const {
        if (!out_dir()) return;
        std::vector<u8> f(44 + v.size() * 2); auto put = [&](size_t at, u32 x, int n) { for (int i = 0; i < n; i++) f[at + i] = (u8)(x >> (8 * i)); };
        std::memcpy(f.data(), "RIFF", 4); put(4, (u32)f.size() - 8, 4); std::memcpy(f.data() + 8, "WAVEfmt ", 8); put(16, 16, 4); put(20, 1, 2); put(22, 2, 2); put(24, 48000, 4); put(28, 192000, 4); put(32, 4, 2); put(34, 16, 2); std::memcpy(f.data() + 36, "data", 4); put(40, (u32)v.size() * 2, 4);
        for (size_t i = 0; i < v.size(); i++) put(44 + i * 2, (u32)(u16)(i16)std::lround(clampf(v[i], -1, 1) * 32767.f), 2);
        file_write(std::string(out_dir()) + "/" + name + ".wav", f.data(), f.size());
    }
};

// A match with one pair of ears in it, played in step with the sound: 800 frames for every tick.
struct Stage {
    Match m; Tape tape; View v; int me = 0; f64 think = 0; f32 think_max = 0; int frames = 0; std::function<void(Stage&)> each, after; f32 music = .6f; std::vector<std::pair<f32, SimEvent>> heard;
    Stage(const MapData& map, u64 seed = 1, int players = 1) : m(seed, players, map) { m.strict = false; silence(); audio_master(.9f); audio_bus_gain(Bus::Music, music); for (Bus b : {Bus::Sfx, Bus::Weapons, Bus::Voice, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, 1); sound_menu(false); sound_reset(); look(); }
    void look() { const Player& p = m.s.players[me]; v.me = me; v.eye = p.eye_pos(); v.rot = quat_yaw_pitch_roll(p.yaw, p.pitch, 0); v.fov_y = 1; v.third_person = false; }
    void tick() {
        if (each) each(*this);
        m.tick(); if (after) after(*this); const f64 t = cpu_ms(); for (const SimEvent& e : m.last) { sound_event(e, m.s, v); heard.push_back({tape.seconds(), e}); }
        look(); sound_update(m.s, v, TICK); const f64 used = cpu_ms() - t; think += used; think_max = std::max(think_max, (f32)used); frames++; tape.roll(800);
    }
    void run(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) tick(); }
    void send(SimEvent e) { sound_event(e, m.s, v); }
    f32 when(Ev t) const { for (auto& [at, e] : heard) if (e.type == t) return at; return -1; }
    void report(const char* name) {
        std::printf("  %-10s %5.1f s  loudness %6.1f  peak %5.1f dB  voices up to %d, waiting up to %d  mixer %.2f %% of a core, worst block %.2f %%\n             game thread %.3f ms a frame, worst %.2f; held down by compressor and limiter: %.1f dB on average, %.1f at most\n", name, tape.seconds(), tape.loud(0, tape.seconds()), db(tape.peak), tape.most, tape.waiting, tape.load(), tape.cpu_max / 10.f, think / std::max(1, frames), think_max, -tape.squash_sum / std::max(1, tape.cpu_n), -tape.squash); tape.save(name); CHECK(think / std::max(1, frames) < .25, "%s: the soundscape takes %.2f ms a frame", name, think / std::max(1, frames));
        if (out_dir()) { std::string t; for (auto& [at, e] : heard) t += strf("%.3f %s %d %d %u\n", at, std::string(enum_name<Ev>(e.type)).c_str(), e.a, e.b, e.c); file_write(std::string(out_dir()) + "/" + name + ".txt", t.data(), t.size()); }
        CHECK(!tape.bad, "%s: broken numbers in the sound", name); CHECK(tape.peak <= .895f, "%s: peak %.3f", name, tape.peak); CHECK(tape.most <= 48, "%s: %d voices", name, tape.most);
    }
};
static const MapData& store() { static MapData m; static const bool ok = map_load("store", m) || map_make_test(m); (void)ok; return m; }

// ---- a wave as it is really played ----
static void wave(int number, f32 seconds, const char* name, WeaponId gun = WeaponId::AssemblyRequired) {
    Stage g(store(), 11 + (u64)number); Sim& s = g.m.s; TestBot bot; Player& p = s.players[0]; p.weapons[0] = {gun, 1, 0, 30, 240}; p.loadout_seq++; p.plate_hp = 100; p.plates = 2; p.money = 200; s.wave.number = number; s.wave.timer = 9; bot.shopping = false;
    g.each = [&](Stage& q) { bot.think(q.m, 0, TICK); q.m.cmd[0].pressed &= ~(u32)BTN_READY; q.m.cmd[0].down &= ~(u32)BTN_READY; }; g.run(seconds); g.report(name);
    std::map<int, int> n; for (auto& [at, e] : g.heard) n[(int)e.type]++; std::printf("             shots %d, enemy shots %d, impacts %d, kills %d, explosions %d, steps %d, voices %d, hurt %d; alive %d, health %.0f\n", n[(int)Ev::PlayerShot], n[(int)Ev::EnemyShot], n[(int)Ev::Impact], n[(int)Ev::Kill], n[(int)Ev::Explosion], n[(int)Ev::Footstep], n[(int)Ev::EnemyVoice], n[(int)Ev::PlayerHurt], s.wave.alive, p.health);
}

// ---- single things, one after the other, in a store that stands still ----
struct Still : Stage {                                      // no waves, no music, dry weather unless told otherwise
    f32 rain = 0; vec3 at; f32 yaw = 0;
    explicit Still(vec3 where, f32 facing = 0, int players = 1) : Still(store(), where, facing, players) {}
    Still(const MapData& map, vec3 where, f32 facing, int players) : Stage(map, 5, players), at(where), yaw(facing) {
        audio_bus_gain(Bus::Music, 0); m.s.wave.timer = 1e6f; each = [this](Stage& q) { pv(q.m.s).next_lightning = 99; q.m.s.rain = rain; q.m.s.wave.timer = 1e6f; q.m.cmd[0].yaw = yaw; }; place(at);
    }
    void alone() { audio_bus_gain(Bus::Voice, 0); audio_bus_gain(Bus::Ambience, 0); }                                 // no announcer, no weather: only what the scene does
    void place(vec3 p) { Player& q = m.s.players[0]; at = p; q.body.pos = p; q.body.vel = {}; m.cmd[0].yaw = yaw; tick(); }
    f32 now() const { return tape.seconds(); }
    f32 of(std::function<void()> f, f32 seconds) { const f32 a = now(); f(); run(seconds); return tape.loud(a, now()); }   // loudness of what f starts, over that time
};
static vec3 plaza() { for (const Marker& k : store().markers) if (k.kind == "player_spawn") return k.pos; return {}; }
static SimEvent shot(int who, WeaponId w, bool quiet, vec3 from, vec3 dir) { SimEvent e{who >= 100 ? Ev::EnemyShot : Ev::PlayerShot, (i16)who, (i16)w, quiet ? (u32)ATT_SUPPRESSOR : 0u, from, dir, 30}; return e; }

// Every gun in my own hands, one after the other in the quiet store: a single shot, then as fast as it can. audio_src/analyze.py apart guns.wav says how different they are from each other.
static void guns_apart() {
    Still g(plaza()); g.alone(); g.run(1.f); const Player& p = g.m.s.players[0]; std::map<int, std::array<f32, 4>> v; std::string rows;
    for (int id = (int)WeaponId::StockingStuffer; id < (int)WeaponId::COUNT; id++) {
        const WeaponDef& w = wdef((WeaponId)id); const f32 t0 = g.tape.seconds(); auto fire = [&] { g.send(shot(0, (WeaponId)id, false, p.eye_pos() + vec3{.2f, -.1f, -.6f}, {0, 0, -1})); }; fire(); g.run(1.9f); const f32 t1 = g.tape.seconds();
        const f32 gap = 60.f / w.rpm; int n = 0; for (f32 at = 0; at < 1.2f; at += TICK) { if (at >= (f32)n * gap - 1e-4f) { fire(); n++; } g.run(TICK); } g.run(1.6f); rows += strf("%.3f %.3f %.3f %s\n", t0, t1, (f64)gap, w.sound);
        const std::vector<f32> low = g.tape.thump(t0, t0 + .30f, .30f); v[id] = {g.tape.loud(t0, t0 + .06f), g.tape.loud(t0 + .06f, t0 + .20f), g.tape.loud(t0 + .25f, t0 + .8f), db(low.empty() ? 0 : low[0])}; std::printf("  %-10s edge %5.1f  body %5.1f  after it %5.1f  lowest octaves %5.1f | burst %5.1f\n", w.sound, v[id][0], v[id][1], v[id][2], v[id][3], g.tape.loud(t1, t1 + 1.2f));
    }
    if (out_dir()) file_write(std::string(out_dir()) + "/guns.rows", rows.data(), rows.size());
    g.report("guns");
    f32 least = 99; int la = 0, lb = 0; for (auto& [a, x] : v) for (auto& [b, y] : v) if (a < b) { f32 q = 0; for (int i = 0; i < 4; i++) q += (x[(size_t)i] - y[(size_t)i]) * (x[(size_t)i] - y[(size_t)i]); q = std::sqrt(q * .25f); if (q < least) { least = q; la = a; lb = b; } }
    std::printf("  the two most alike: %s and %s, %.1f dB apart\n", wdef((WeaponId)la).name, wdef((WeaponId)lb).name, least);
}
// The same shot four times: past him, into the leg, the body, the head, and the head that ends it. Each must be heard through the shot itself, and not be mistaken for another.
static void hits() {
    Still g(plaza()); g.alone(); g.run(1.f); const Player& p = g.m.s.players[0]; std::string rows; const vec3 at = p.eye_pos() + vec3{0, -.2f, -8};
    for (const auto& [id, damage] : {std::pair{WeaponId::StockingStuffer, 30.f}, {WeaponId::PriceCheck, 140.f}, {WeaponId::AssemblyRequired, 34.f}, {WeaponId::Doorbuster, 210.f}}) for (int k = 0; k < 5; k++) {
        const f32 t0 = g.tape.seconds(); g.send(shot(0, id, false, p.eye_pos() + vec3{.2f, -.1f, -.6f}, {0, 0, -1})); const int part = k == 1 ? HIT_LEG : k == 2 ? HIT_BODY : HIT_HEAD;
        if (k) g.send({Ev::BloodHit, 900, (i16)part, 0, at, {0, 0, -1}, damage * (k == 1 ? .67f : k > 2 ? 2.f : 1.f)});
        if (k == 4) g.send({Ev::Kill, 0, 900, 0u | (u32)HIT_HEAD << 8 | (u32)id << 16, at});
        g.run(2.2f); rows += strf("%.3f %s %s\n", t0, wdef(id).sound, std::array{"miss", "leg", "body", "head", "headkill"}[(size_t)k]);
    }
    // A man without a helmet and one with: his falls behind him .8 s later, softly, and is heard only close by.
    f32 fell[2][3]; for (int with = 0; with < 2; with++) for (int k = 0; k < 3; k++) { const vec3 there = p.eye_pos() + vec3{0, -.2f, k == 0 ? -4.f : k == 1 ? -10.f : -30.f}; const f32 t0 = g.tape.seconds(); g.send({Ev::Kill, 1, 900, (u32)(with ? EnemyType::Assault : EnemyType::Looter) | (u32)HIT_HEAD << 8, there, {0, 0, -1}}); g.run(3); fell[with][k] = g.tape.loud(t0 + .80f, t0 + 1.20f); }
    std::printf("  the helmet of a man shot in the head falls: %.1f at 4 m, %.1f at 10 m, %.1f at 30 m; without one %.1f, %.1f, %.1f\n", fell[1][0], fell[1][1], fell[1][2], fell[0][0], fell[0][1], fell[0][2]); CHECK(fell[1][0] > fell[0][0] + 1.5f && fell[1][0] < -26 && fell[1][2] < fell[1][0] - 6, "a falling helmet: %.1f and %.1f, without it %.1f", fell[1][0], fell[1][2], fell[0][0]);
    if (out_dir()) file_write(std::string(out_dir()) + "/hits.rows", rows.data(), rows.size());
    g.report("hits");
}
// Every gun, mine and another player's, with and without silencer, near and far.
static void silencer() {
    Still g(plaza()); g.alone(); g.run(.6f); const Player& p = g.m.s.players[0]; f32 worst = 99, quiet_far = -99, loud_far = 99; std::printf("  gun           mine  silenced   15 m  silenced   45 m  silenced\n"); g.v.rot = {};
    const f32 floor_ = g.of([] {}, 1);
    for (int w = (int)WeaponId::StockingStuffer; w < (int)WeaponId::COUNT; w++) {
        f32 l[6]; for (int k = 0; k < 6; k++) { const bool q = k & 1; const f32 d = k < 2 ? 0.f : k < 4 ? 15.f : 45.f; const vec3 from = d > 0 ? p.eye_pos() + vec3{0, 5, -d} : p.eye_pos() + vec3{.2f, -.1f, -.6f}; l[k] = g.of([&] { g.send(shot(d > 0 ? 1 : 0, (WeaponId)w, q, from, {0, 0, -1})); }, .40f); g.run(2.6f); }
        std::printf("  %-12s %5.1f %8.1f %7.1f %8.1f %7.1f %8.1f\n", wdef((WeaponId)w).sound, l[0], l[1], l[2], l[3], l[4], l[5]); if (wdef((WeaponId)w).allowed_attach & ATT_SUPPRESSOR) { worst = std::min({worst, l[0] - l[1], l[2] - l[3]}); quiet_far = std::max(quiet_far, l[5]); loud_far = std::min(loud_far, l[4]); }
    }
    std::printf("  a silencer takes away at least %.1f dB; at 45 m the loudest silenced gun is at %.1f, the quietest bare one at %.1f (empty store %.1f)\n", worst, quiet_far, loud_far, floor_); CHECK(worst > 10, "only %.1f dB", worst); CHECK(quiet_far < loud_far - 15, "%.1f against %.1f", quiet_far, loud_far); g.report("silencer");
}
// Lamps hum, a failing circuit flickers and buzzes, in a blackout everything electrical is silent, and it comes back.
static void blackout() {
    Still g(plaza()); Sim& s = g.m.s; for (vec3 c : {vec3{0, 0, 4}, vec3{-8, 0, 0}, vec3{8, 0, 4}}) if (s.nav->walkable(c, .4f)) { g.place(c); break; }
    g.run(6); const f32 lit = g.tape.loud(2, 6); const f32 t0 = g.now(); power_fail(s, 1); g.run(FAILING_S + 3); const f32 fail = g.tape.loud(t0 + 1, t0 + 7); const f32 t1 = g.now(); power_blackout(s); g.run(14); const f32 boom = g.tape.loud(t1, t1 + 2); f32 dark = 99; for (f32 q = t1 + 5; q <= t1 + 11.5f; q += .5f) dark = std::min(dark, g.tape.loud(q, q + 2.5f));      /* the quietest stretch: now and then the empty building creaks */ const f32 t2 = g.now(); for (int c = 0; c < CIRCUITS; c++) { power_on(s, c, 0); g.run(1.5f); } g.run(18); const f32 back = g.tape.loud(g.now() - 4, g.now());
    std::printf("  lamps on %.1f, failing %.1f, the blackout itself %.1f, dark %.1f, back on %.1f (loudness; first reset at %.0f s)\n", lit, fail, boom, dark, back, t2); CHECK(lit - dark > 14, "the dark is only %.1f dB quieter", lit - dark); CHECK(boom > lit + 14, "blackout at %.1f", boom); CHECK(std::fabs(back - lit) < 3, "%.1f after, %.1f before", back, lit); g.report("blackout");
}
// The rules announce a helicopter 7 s before its ropes; the sound has to come even earlier, and it may only get louder on its way in. When nobody is left alive the next group comes long before
// the time in the wave table. Everybody here stands silent and far away, and falls after a while: in wave 7 at 32 seconds, in wave 19 three seconds after he came, and once at the very moment he comes.
// And once the player waits under the ropes: the same machine flies on to another skylight, and the next one still announces itself.
static void helicopter() {
    struct Case { int wave; f32 stay, life, seconds; bool chase; struct { f32 early, loud; } drop[2]; const char* name; };
    for (const Case& c : {Case{7, 32, 0, 56, false, {{8, -33}, {6, -33}}, "helicopter7"}, Case{19, 0, 3, 46, false, {{7, -36}}, "helicopter19"}, Case{19, 0, 0, 40, false, {{6, -34}}, "helicopter19fast"}, Case{7, 32, 0, 62, true, {{8, -33}, {6, -33}}, "helicopter7on"}}) {
        Stage g(store(), 21); Sim& s = g.m.s; for (Bus b : {Bus::Music, Bus::Voice, Bus::Ambience, Bus::Weapons}) audio_bus_gain(b, 0);
        s.wave.number = c.wave; s.wave.timer = .5f; const vec3 away = store().bounds.lo + vec3{3, 30, 3}; vec3 under; bool wait = false; std::vector<f32> plan, ropes, calls, off; std::map<int, f32> came; for (const WaveSpawn& w : wave_def(c.wave, 1).spawns) if (w.type == EnemyType::Paratrooper) plan.push_back(w.start_s + 4.1f);
        g.each = [&](Stage& q) {
            pv(q.m.s).next_lightning = 99; q.m.s.rain = 0; Player& p = q.m.s.players[0]; p.health = 100; p.spawn_protect = 5; const f32 now = q.tape.seconds(); for (const SimEvent& e : q.m.last) if (e.type == Ev::Heli) { wait = c.chase && calls.empty(); under = {e.pos.x, p.body.pos.y, e.pos.z}; calls.push_back(now); } if (wait) { p.body.pos = under; p.body.vel = {}; }
            for (Enemy& e : q.m.s.enemies) if (e.hostile() && (e.type != EnemyType::Paratrooper || (e.rope_y <= 0 && e.state != EState::Rappel))) { const f32 since = came.try_emplace(e.id, now).first->second; if (now < std::max(c.stay, since + c.life)) { e.pos = away; e.vel = {}; } else e = Enemy{}; }
        };
        g.run(c.seconds); for (auto& [at, e] : g.heard) if (e.type == Ev::RopeDrop && (ropes.empty() || at - ropes.back() > 6)) { ropes.push_back(at); off.push_back(dist_xz(e.pos, s.players[0].body.pos)); }
        CHECK(!ropes.empty() && ropes.size() == plan.size() && calls.size() == plan.size() + c.chase, "wave %d: %zu drops, %zu calls, %zu planned", c.wave, ropes.size(), calls.size(), plan.size());
        for (size_t i = 0; i < std::min(ropes.size(), plan.size()); i++) {
            const f32 rope = ropes[i]; std::printf("  wave %2d%s, ropes at %.1f s (planned %.1f), %.0f m from me; loudness before that:", c.wave, c.chase && !i ? ", flies on" : "", rope, plan[i], off[i]); for (int k = 14; k >= -4; k -= 2) if (rope - k - 1 > 0) std::printf(" %+d s %.0f", -k, g.tape.loud(rope - k - 1, rope - k + 1)); std::puts("");
            const f32 early = c.drop[i & 1].early, at = g.tape.loud(rope - early - .5f, rope - early + .5f); CHECK(at > c.drop[i & 1].loud, "wave %d: %.0f seconds ahead the helicopter is only at %.1f", c.wave, early, at);
            auto dips = [&](f32 from) { f32 best = -99, dip = 0; for (f32 q = rope - from; q <= rope + .5f; q += .1f) { const f32 l = g.tape.loud(q, q + .8f); best = std::max(best, l); dip = std::max(dip, best - l); } return dip; }; const f32 far = dips(6.5f), near = dips(4.4f);
            std::printf("           on its way in it never gets more than %.1f dB quieter again (wind), in the last four seconds %.1f\n", far, near); CHECK(i >= 2 || (far < 6.5f && near < (c.chase && !i ? 6.5f : i ? 4.6f : 2.5f)), /* the second one comes while the first one is still leaving, the third one even sooner; the one that flies on was right over my head and goes away from me to another skylight, 77 m in this wave: there only the wider limit counts */                              /* the gusts in the recording itself are 4 to 5 dB strong, the rest is luck with the dice */ "wave %d: the helicopter fades %.1f and %.1f dB while it comes closer", c.wave, far, near);
        }
        g.report(c.name);
    }
}
// Doors: slam and bell, near, far, and behind a shut wall. The parking lot through a closed and an open door.
static void doors() {
    Still g(plaza()); Sim& s = g.m.s; int steel = -1, glass = -1; for (int i = 0; i < s.door_count; i++) { if (s.doors[i].kind == 1 && steel < 0) steel = i; if (s.doors[i].kind == 0 && glass < 0) glass = i; }
    std::printf("  the map has %d doors, first glass one %d, first steel one %d\n", s.door_count, glass, steel);
    if (steel < 0) { steel = std::min(s.door_count, MAX_DOORS - 1); DoorState d; d.pos = plaza() + vec3{0, 0, -10}; d.kind = 1; d.yaw = 0; s.doors[steel] = d; s.door_count = std::max(s.door_count, steel + 1); }
    DoorState& d = s.doors[steel]; vec3 in = d.pos + normalize(vec3{-d.pos.x, 0, -d.pos.z}) * 6.f; for (f32 k : {6.f, 5.f, -6.f, -5.f}) { const vec3 q = d.pos + dir_from_yaw_pitch(d.yaw, 0) * k; if (s.nav->walkable({q.x, 0, q.z}, .3f) && s.map->zone_at(q + vec3{0, 1, 0}) != Zone::Outside) { in = q; break; } }
    g.place({in.x, 0, in.z}); g.run(1); const f32 before = g.tape.loud(g.now() - .8f, g.now()); SimEvent e{Ev::DoorOpen, (i16)steel, 1, 1, d.pos, {}, 1}; d.ring = 6; d.want_open = true;
    const f32 bang = g.of([&] { g.send(e); }, .6f); g.each = [&g, steel](Stage& q) { q.m.s.wave.timer = 1e6f; q.m.s.rain = 0; q.m.cmd[0].yaw = g.yaw; q.m.s.doors[steel].want_open = true; q.m.s.doors[steel].open = 1; };
    const f32 bell = g.of([] {}, 4.8f); g.run(2.4f); const f32 after = g.tape.loud(g.now() - .8f, g.now()); std::printf("  %.0f m from a steel door: before %.1f, slam %.1f, bell %.1f, when it has stopped %.1f\n", dist_xz(in, d.pos), before, bang, bell, after); CHECK(bang > -26 && bell > -30, "slam %.1f bell %.1f", bang, bell); CHECK(after < bell - 9, "the bell does not stop: %.1f", after);
    g.alone(); if (glass >= 0) {
        s.doors[glass].want_open = true; g.run(1.5f); const vec3 q = s.doors[glass].pos, out = q + vec3{0, 0, 14}; g.place({q.x, 0, q.z - 8}); g.run(1.5f); f32 l[2]; for (int k = 0; k < 2; k++) { s.doors[glass].open = (f32)k; const f32 hold = (f32)k; g.each = [&g, glass, hold](Stage& z) { z.m.s.wave.timer = 1e6f; z.m.s.rain = 0; z.m.cmd[0].yaw = g.yaw; for (int i = 0; i < z.m.s.door_count; i++) z.m.s.doors[i].open = z.m.s.doors[i].kind == 0 ? hold : 0.f; z.m.s.doors[glass].want_open = hold > 0; }; g.run(.5f); l[k] = g.of([&] { g.send(shot(100, WeaponId::AssemblyRequired, false, {out.x, 1.5f, out.z}, {1, 0, 0})); }, .5f); g.run(2); }
        std::printf("  a rifle in the parking lot, heard inside: doors shut %.1f, doors open %.1f\n", l[0], l[1]); CHECK(l[1] > l[0] + 1.5f, "an open door makes no difference");
    }
    g.report("doors");
}
// Every breaker panel, dead: its buzz leads the way to it.
static void panels() {
    Still g(plaza()); Sim& s = g.m.s; for (int c = 0; c < CIRCUITS; c++) for (const Interact& k : s.interacts) if (k.kind == Interact::Breaker && k.circuit == c) {
        vec3 spot[2]; bool ok[2] = {}; for (int far = 0; far < 2; far++) for (int a = 0; a < 48 && !ok[far]; a++) { const f32 r = far ? 11.f : 2.f, t = a * TAU / 48; const vec3 q{k.pos.x + r * std::cos(t), 0, k.pos.z + r * std::sin(t)}; if (s.nav->walkable(q, .3f) && s.map->zone_at(q + vec3{0, 1, 0}) != Zone::Outside && (far || !s.world.blocked(k.pos + vec3{0, 1.4f, 0}, q + vec3{0, 1.65f, 0}))) { spot[far] = q; ok[far] = true; } }
        if (!ok[0]) { CHECK(false, "nobody can stand in front of panel %d at %.1f %.1f", c, k.pos.x, k.pos.z); continue; }
        if (!ok[1]) spot[1] = plaza();
        f32 l[2]; for (int far = 1; far >= 0; far--) { g.place(spot[far]); g.run(1.5f); g.m.s.circuits[c].state = CircuitState::Off; const f32 at = g.now(); g.run(2); l[far] = g.tape.loud(at + .5f, g.now()); }
        std::printf("  dead panel %d at %.0f %.0f: %.1f from 2 m, %.1f from %.0f m\n", c, k.pos.x, k.pos.z, l[0], l[1], dist_xz(spot[1], k.pos)); CHECK(l[0] > -33 && l[0] > l[1] + 4, "panel %d does not lead the way: %.1f near, %.1f far", c, l[0], l[1]);
    }
    g.report("panels");
}
// Rain on the roof inside, open rain in the lot, a car alarm.
static void lot() {
    Still g(plaza()); g.rain = .6f; g.run(6); const f32 inside = g.tape.loud(3, 6); vec3 out = store().bounds.center(); out.z = 45; out.x = 4; for (int k = 0; k < 40 && !g.m.s.nav->walkable(out, .4f); k++) out.x += .8f; g.place(out); g.run(6); const f32 outside = g.tape.loud(g.now() - 4, g.now());
    const f32 alarm = g.of([&] { SimEvent e{Ev::CarAlarm}; e.pos = out + vec3{8, 1, 3}; g.send(e); }, 7.5f); g.run(2.5f); const f32 over = g.tape.loud(g.now() - 1.5f, g.now()); std::printf("  rain inside %.1f, in the lot %.1f (at %.0f %.0f), car alarm 8 m away %.1f, afterwards %.1f\n", inside, outside, out.x, out.z, alarm, over); CHECK(outside > inside + 2, "the lot is not louder"); CHECK(alarm > outside + 5 && over < alarm - 5, "alarm %.1f, after %.1f", alarm, over); g.report("lot");
}
// Everything a pair of hands does, so that it can be looked at. Steps, reloads, drinks, grenades, doors, money.
static void hands() {
    Still g(plaza()); g.run(.5f); const Sim& s = g.m.s; const Player& p = s.players[0]; auto say = [&](Ev t, int a, int b, u32 c, f32 f, f32 wait) { SimEvent e{t, (i16)a, (i16)b, c, p.eye_pos(), p.look(), f}; if (t == Ev::Footstep || t == Ev::Land || t == Ev::Slide) e.pos = p.body.pos; g.send(e); g.heard.push_back({g.now(), e}); g.run(wait); };
    for (int k = 0; k < 6; k++) say(Ev::Footstep, 0, k & 1, (u32)Surface::Concrete, .5f, .42f);
    for (int k = 0; k < 6; k++) say(Ev::Footstep, 0, k & 1, (u32)Surface::Concrete, 1, .30f);
    say(Ev::Slide, 0, 0, 0, 0, 1); say(Ev::Land, 0, 0, (u32)Surface::Metal, 6, .8f); for (int b = 0; b < 3; b++) say(Ev::Reload, 0, b, (u32)WeaponId::AssemblyRequired, 0, .7f);
    for (int b = 0; b < 4; b++) say(Ev::Reload, 0, 3, (u32)WeaponId::Doorbuster, 0, .5f);
    say(Ev::Reload, 0, 2, (u32)WeaponId::Doorbuster, 0, .8f); say(Ev::Throw, 0, (int)ProjKind::Frag, 0, 0, .7f); say(Ev::Bounce, 1, (int)ProjKind::Frag, 0, 6, .4f); say(Ev::Bounce, 1, (int)ProjKind::Frag, 0, 3, 1.2f); say(Ev::Drink, 0, 0, 0, 0, 2.2f); say(Ev::Purchase, 0, (int)ItemKind::Ammo, 0, 0, 1.2f); say(Ev::Denied, 0, 1, 0, 0, .6f); say(Ev::PlateBreak, 0, 0, 0, 0, 1); say(Ev::PlayerHurt, 0, -1, 0, 20, 1); g.report("hands");
}
// Badly hurt: the heart beats. Then down, lost, and the music of that. A fight goes on around it.
static void dying() {
    Still g(plaza()); Sim& s = g.m.s; Player& p = s.players[0]; g.alone(); p.spawn_protect = 0; g.run(4); const f32 fine = g.tape.loud(2.5f, 4); p.health = 14; p.since_hurt = 0; auto beats = [&](f32 from, f32 to) { int n = 0; f32 last = -9; const auto e = g.tape.thump(from, to, .03f); for (size_t i = 0; i < e.size(); i++) if (e[i] > .012f && .03f * (f32)i - last > .45f) { n++; last = .03f * (f32)i; } return n; };
    const f32 a = g.now(); for (int i = 0; i < 6; i++) { p.health = 14; p.since_hurt = 0; g.run(1); } const int n = beats(a, g.now()), before = beats(1, 4); audio_bus_gain(Bus::Music, .6f); const f32 t = g.now(); const auto fight = g.each; g.each = [&](Stage& q) { fight(q); if (q.frames % 7 == 0) q.send(shot(100, WeaponId::AssemblyRequired, false, q.v.eye + vec3{4, 0, -9}, {0, 1, 0})); }; g.run(1); sim_hurt_player(s, 0, 300, p.eye_pos() + vec3{0, 0, -3}, -1); g.run(2); p.bleed = std::min(p.bleed, .05f); g.run(14);
    const f32 over = g.when(Ev::Announce) >= 0 ? [&] { for (auto& [at, e] : g.heard) if (e.type == Ev::Announce && e.c == (u32)Line::Defeat) return at; return -1.f; }() : -1.f; const f32 shooting = g.tape.loud(t, t + 1), after = g.tape.loud(over + 7, over + 9);
    std::printf("  healthy %.1f; at 14 health %d heartbeats in 6 s (%d before); down at %.1f s, lost at %.1f s; the fight %.1f, seven seconds after the end %.1f\n", fine, n, before, g.when(Ev::PlayerDown), over, shooting, after); CHECK(n >= 5 && n <= 9 && before == 0, "%d heartbeats", n); CHECK(over > 0 && after < shooting - 8, "the fight does not step back: %.1f and %.1f", shooting, after); g.report("dying");
}
// The flashlight: soft when it comes on by itself, a real click for the key.
static void torch() {
    Still g(plaza()); Sim& s = g.m.s; Player& p = s.players[0]; g.alone(); audio_bus_gain(Bus::Weapons, 0); p.flashlight = false; g.run(2); power_blackout(s); g.m.s.events.clear(); f32 t = 0; for (int i = 0; i < 1800 && t <= .4f; i++) { g.tick(); t = zone_light_level(s, p.body.pos) < .30f ? t + TICK : 0.f; } const f32 dark = zone_light_level(s, p.body.pos); auto click = [&] { p.flashlight = !p.flashlight; const f32 at = g.now(); g.run(.15f); return g.tape.loud(at, g.now()); };
    const f32 soft = click(); g.run(4); const f32 hard = click(); std::printf("  light level %.2f: by itself %.1f dB, by key %.1f dB\n", dark, soft, hard); CHECK(dark < .30f && hard > soft + 4 && hard < soft + 14, "%.1f and %.1f", soft, hard); g.report("torch");
}
// The second player's machine only has a mirror of the match, a tenth of a second late. The same fight is played twice: once he listens there, once with his
// ears on the host's machine, which knows everything. Both must sound alike.
static void guest() {
    struct Letter { f64 at; std::vector<u8> d; }; const char* const WHERE[2] = {"guest_ideal", "guest"}; Tape tape[2]; std::vector<std::pair<f32, SimEvent>> heard[2]; std::map<int, int> n[2]; f64 think = 0;
    for (int mirror = 0; mirror < 2; mirror++) {
        Sim s, m; RepHost host; RepClient rep; std::deque<Letter> down, up; f64 now = 100; PlayerCmd cmd; Bot bots[2]; View v; v.me = 1; for (int i = 0; i < 2; i++) { bots[i].mode = Bot::Fight; bots[i].rng = Rng(40 + (u64)i); }
        host.send = [&](int to, int, const std::vector<u8>& d) { if (to == 1) down.push_back({now + .03, d}); }; rep.send = [&](int, int, const std::vector<u8>& d) { up.push_back({now + .03, d}); };
        sim_init(s, store(), 31, true); sim_add_player(s, "Bot 1"); host.begin(); rep.begin(); host.join(s, 1, "Bot 2", 77);
        std::vector<SimEvent> at_host, at_guest; auto tick = [&] {
            now += TICK; for (; !up.empty() && up.front().at <= now; up.pop_front()) host.take(s, 1, up.front().d.data(), up.front().d.size(), up.front().at); for (; !down.empty() && down.front().at <= now; down.pop_front()) rep.take(m, store(), down.front().d.data(), down.front().d.size(), down.front().at);
            const bool on = s.wave.phase != Phase::Lobby; cmd = on ? bot_think(bots[0], s, 0, TICK) : PlayerCmd{}; bots[0].wants.clear(); host.tick(s, 0, cmd, now); at_host.clear(); at_host.swap(s.events); at_guest.clear();
            if (rep.ready()) { if (!m.nav) m.nav = s.nav; cmd = on ? bot_think(bots[1], m, 1, TICK) : PlayerCmd{}; bots[1].wants.clear(); rep.tick(m, cmd, now); at_guest.swap(m.events); }
        };
        for (int i = 0; i < 120; i++) tick();
        CHECK(rep.ready() && rep.me() == 1, "the second machine did not get into the match"); host.start(s); for (int i = 0; i < 20; i++) tick();
        s.wave.number = 10; s.wave.timer = 6; for (int i = 0; i < 2; i++) { s.players[i].weapons[0] = {WeaponId::AssemblyRequired, 1, 0, 30, 240}; s.players[i].loadout_seq++; s.players[i].plate_hp = 100; s.players[i].plates = 2; }
        silence(); audio_master(.9f); for (Bus b : {Bus::Sfx, Bus::Weapons, Bus::Voice, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, 1);
        audio_bus_gain(Bus::Music, 0); sound_menu(false); sound_reset(); Tape& t = tape[mirror]; const Sim& w = mirror ? m : s;
        auto look = [&] { const Player& p = w.players[1]; v.eye = p.eye_pos(); v.rot = quat_yaw_pitch_roll(p.yaw, p.pitch, 0); }; look();
        for (int i = 0; i < 60 * 60; i++) { tick(); const f64 a = cpu_ms(); for (const SimEvent& e : mirror ? at_guest : at_host) { sound_event(e, w, v); heard[mirror].push_back({t.seconds(), e}); n[mirror][(int)e.type]++; } look(); sound_update(w, v, TICK); if (mirror) think += cpu_ms() - a; t.roll(800); }
        t.save(WHERE[mirror]); if (out_dir()) { std::string q; for (auto& [at, e] : heard[mirror]) q += strf("%.3f %s %d %d %u\n", at, std::string(enum_name<Ev>(e.type)).c_str(), e.a, e.b, e.c); file_write(std::string(out_dir()) + "/" + WHERE[mirror] + ".txt", q.data(), q.size()); }
    }
    f32 most = 0; f64 sum = 0, lean = 0; int k = 0; std::printf("  loudness on his own machine minus on the host's, every two seconds:"); for (f32 a = 0; a + 2 <= tape[0].seconds(); a += 2, k++) { const f32 d = tape[1].loud(a, a + 2) - tape[0].loud(a, a + 2); std::printf(" %+.0f", d); most = std::max(most, std::fabs(d)); sum += std::fabs(d); lean += d; }
    std::printf("\n  in all %.1f against %.1f; %.1f dB apart on average, at most %.1f, leaning %+.1f\n  events there and here:", tape[1].loud(0, 60), tape[0].loud(0, 60), sum / k, most, lean / k); for (auto [type, c] : n[0]) if (c != n[1][type]) std::printf(" %s %d/%d", std::string(enum_name<Ev>((Ev)type)).c_str(), n[1][type], c); for (auto [type, c] : n[1]) if (!n[0].count(type)) std::printf(" %s %d/0", std::string(enum_name<Ev>((Ev)type)).c_str(), c); std::printf("\n");
    CHECK(std::fabs(tape[1].loud(0, 60) - tape[0].loud(0, 60)) < 1.5f && sum / k < 2.5, "the second player hears something else"); CHECK(!tape[1].bad && tape[1].peak <= .895f && tape[1].most <= 48, "peak %.3f, %d voices", tape[1].peak, tape[1].most); CHECK(think / 3600 < .25, "%.3f ms a frame", think / 3600);
}
// The title screen and a pause in a fight.
static void menu() {
    Sim idle; idle.map = &store(); idle.rain = .85f; View v; v.eye = {0, 1.7f, 50}; f32 part[2]; Tape t;
    for (int k = 0; k < 3; k++) {                           // the music alone, everything else alone, and both as it is
        silence(); audio_master(.9f); audio_bus_gain(Bus::Music, k == 1 ? 0.f : .6f); for (Bus b : {Bus::Sfx, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, k == 0 ? 0.f : 1.f);
        t = Tape{}; sound_menu(true); sound_reset(); for (int i = 0; i < 60 * 24; i++) { sound_update(idle, v, TICK); t.roll(800); if (i == 60 * 12) ui_env().moves++; if (i == 60 * 13) ui_env().clicks++; if (i == 60 * 14) { ui_env().clicks++; ui_env().backs++; } }
        if (k < 2) part[k] = t.loud(4, 24);
    }
    std::printf("  title screen %.1f loudness, peak %.1f dB; the music alone %.1f, rain and helicopter alone %.1f\n", t.loud(4, 24), db(t.peak), part[0], part[1]); CHECK(!t.bad && t.peak < .895f && t.loud(4, 24) > -32 && t.loud(4, 24) < -16, "title %.1f", t.loud(4, 24)); CHECK(part[0] > part[1] + 3, "the music drowns: %.1f against %.1f", part[0], part[1]); t.save("menu"); sound_menu(false);
    Stage g(store(), 8); g.m.s.rain = .6f; g.run(8); const f32 on = g.tape.loud(4, 8); for (int i = 0; i < 180; i++) { sound_update(g.m.s, g.v, TICK); g.tape.roll(800); } const f32 paused = g.tape.loud(g.tape.seconds() - 1, g.tape.seconds()); g.run(4); const f32 again = g.tape.loud(g.tape.seconds() - 1.5f, g.tape.seconds()); std::printf("  playing %.1f, paused %.1f, going on %.1f\n", on, paused, again); CHECK(paused < on - 6, "a paused game is as loud as before"); CHECK(std::fabs(again - on) < 6, "%.1f then %.1f", on, again);
}

// An attack helicopter from far away to its burning wreck, flown by hand: it comes, hangs there, warns, fires, is hit, falls. In the store under the roof, and once outside.
static void gunheli() {
    for (const bool lot : {false, true}) {
        vec3 where = plaza(); if (lot) { where.z += 24; for (f32 z = 30; z < 60; z += 2) if (store().zone_at({0, 1, z}) == Zone::Outside) { where = {0, 0, z + 6}; break; } }
        Still g(where); audio_bus_gain(Bus::Voice, 0); g.run(1.5f); const vec3 me = g.v.eye, over = me + vec3{7, 11, 15}, far = me + vec3{40, 20, 190}; Enemy h; h.id = 900; h.type = EnemyType::AttackHeli; h.gun = WeaponId::SpinCycle; h.hp = h.hp_max = 1800; h.pos = far; h.state = EState::Move; h.yaw = yaw_from_dir(vec3{me.x - over.x, 0, me.z - over.z});
        f32 at_state = 0; bool there = false; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.enemies[MAX_ENEMIES - 1] = Enemy{}; q.m.s.players[0].health = 100; };
        g.after = [&](Stage& q) { if (!there) return; h.state_t += TICK; q.m.s.enemies[MAX_ENEMIES - 1] = h; };
        auto state = [&](EState k) { h.state = k; h.state_t = 0; at_state = g.now(); }; auto fly = [&](vec3 to, f32 seconds) { const vec3 from = h.pos; const int n = (int)(seconds / TICK); for (int i = 1; i <= n; i++) { h.pos = lerp(from, to, smooth01((f32)i / (f32)n)); g.tick(); } };
        auto line = [&](const char* what, f32 a, f32 b) { std::printf("    %-22s %5.1f .. %5.1f s  loudness %6.1f\n", what, a, b, g.tape.loud(a, b)); return g.tape.loud(a, b); };
        there = true; const f32 t0 = g.now(); fly(over, 9); const f32 t1 = g.now(); g.run(9); const f32 t2 = g.now(); state(EState::Aim); g.run(.8f); const f32 t3 = g.now(); state(EState::Fire);
        for (int i = 0; i < 150; i++) { if (i % 3 == 0) { const vec3 gun = h.pos + vec3{0, .5f, 0}, aim = me + vec3{lerpf(6.f, -3.f, (f32)i / 150.f), -me.y, lerpf(4.f, -4.f, (f32)i / 150.f)}, d = normalize(aim - gun); g.send({Ev::EnemyShot, 900, (i16)WeaponId::SpinCycle, 0, gun, d, dist(aim, gun)}); g.send({Ev::Impact, -1, 0, (u32)Surface::Concrete, aim, {0, 1, 0}}); } g.tick(); }
        const f32 t4 = g.now(); state(EState::Move); g.run(3); const f32 t5 = g.now(); for (int i = 0; i < 10; i++) { g.send({Ev::ArmorHit, 900, (i16)(i % 3 == 2 ? HIT_WEAK : HIT_BODY), 0, h.pos + vec3{0, i % 3 == 2 ? 2.8f : 1.4f, 0}, {0, 1, 0}, 60}); g.run(.15f); }
        h.hp = 700; g.run(3); h.hp = 300; g.run(3); const f32 t6 = g.now(); h.hp = 0; state(EState::Dying); g.send({Ev::VehicleDown, 900, (i16)EnemyType::AttackHeli, 0, h.pos}); fly(vec3{over.x + 9, 0, over.z + 8}, 2.8f); const f32 t7 = g.now(); state(EState::Dead); g.send({Ev::Explosion, -1, 0, (u32)Boom::Wreck, h.pos, {}, 7}); g.run(9); const f32 t8 = g.now();
        std::printf("  %s\n", lot ? "in the lot" : "in the store, under the roof"); const f32 calm = line("before", 0, 1.4f), start = line("190 m away", t0 + .5f, t0 + 2.5f), come = line("arrives", t1 - 1, t1 + 1), hang = line("hangs there", t2 - 2, t2), warn = line("barrels spin up", t3 - .4f, t3), roar = line("fires", t3 + .3f, t4 - .1f); line("after that", t4 + 1.6f, t5); line("hits on it", t5, t5 + 1.5f); line("smokes and burns", t6 - 2, t6); const f32 fall = line("falls", t6 + .5f, t7), crash = line("the crash", t7, t7 + 1); const f32 fire = line("burns", t8 - 3, t8);
        CHECK(start > calm + 1.5f || calm > -40, "%.1f far away, %.1f without it", start, calm); CHECK(come > start + 6, "it arrives at %.1f, far away it was at %.1f", come, start); CHECK(hang < come - 2.5f, "it never steps back: %.1f after nine seconds, %.1f on arrival", hang, come); CHECK(warn > hang + 1.5f, "the whine of the barrels drowns: %.1f over %.1f", warn, hang); CHECK(roar > hang + 6, "its guns only at %.1f over %.1f", roar, hang); CHECK(crash > fall + 2.5f, "%.1f, falling %.1f", crash, fall); CHECK(fire < hang, "the fire is louder than the machine was: %.1f", fire);
        g.after = nullptr; g.report(lot ? "gunheli_lot" : "gunheli");
    }
}
// The same machine with its real rules: it flies in, looks for the player, warns, shoots, and is shot down. How loud is it for somebody who stands in the store?
static void gunship() {
    Still g(plaza()); audio_bus_gain(Bus::Voice, 0); Sim& s = g.m.s; s.wave.number = 5; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; q.m.s.players[0].act = Act::None; }; g.run(2);
    Enemy* h = vehicle_enter(s, EnemyType::AttackHeli, 1.f); CHECK(h, "no helicopter comes"); if (!h) return; const int id = h->id; const f32 quiet = g.tape.loud(.3f, 2); struct Part { EState k; f32 from; }; std::vector<Part> parts{{h->state, g.now()}}; f32 end = 60;
    for (f32 t = 0; t < end; t += TICK) {
        const Enemy* e = nullptr; for (const Enemy& q : s.enemies) if (q.id == id) e = &q; if (!e) break;
        if (e->state != parts.back().k) { parts.push_back({e->state, g.now()}); if (e->state == EState::Dead) end = t + 6; } if (t > 34 && e->hostile()) for (Enemy& q : s.enemies) if (q.id == id) { q.hp = 0; vehicle_down(s, q, 0); }
        g.tick();
    }
    parts.push_back({EState::Dead, g.now()}); f32 warn = 0, fire = -99, hang = -99; std::printf("  before it comes %.1f\n", quiet);
    for (size_t i = 0; i + 1 < parts.size(); i++) { const f32 a = parts[i].from, b = parts[i + 1].from, l = g.tape.loud(a, b); std::printf("  %-6s %5.1f .. %5.1f s  loudness %6.1f\n", std::string(enum_name<EState>(parts[i].k)).c_str(), a, b, l); if (parts[i].k == EState::Aim) warn = l; if (parts[i].k == EState::Fire) fire = std::max(fire, l); if (parts[i].k == EState::Move && b - a > 1.5f && i > 1) hang = l; }
    CHECK(fire > hang + 5 && warn > hang, "it hangs there at %.1f, warns at %.1f, shoots at %.1f", hang, warn, fire); g.report("gunship");
}
// A place `far` meters away on the floor that can be seen from `eye`, so that nothing stands in the way of the sound
static vec3 free_spot(const CollisionWorld& w, vec3 eye, f32 far) { for (int i = 0; i < 72; i++) { const vec3 p = vec3{eye.x, .35f, eye.z} + dir_from_yaw_pitch((f32)i * PI / 36.f, 0) * far; if (!w.blocked(eye, p, COL_BLOCKS_SIGHT) && !w.blocked(p + vec3{0, .4f, 0}, eye, COL_BLOCKS_SIGHT)) return p; } return vec3{eye.x, .35f, eye.z} + vec3{0, 0, -far}; }
// How hard the lowest octaves push, in decibels: that is where a blast is bigger than a gun, the ears close right after it
static f32 push(const Tape& t, f32 from, f32 to) { f32 most = 0; for (f32 x : t.thump(from, to, .05f)) most = std::max(most, x); return db(most); }
// the strongest hundredth of a second of what lies above three kilohertz (four poles): clicks and scrapes of steel
static f32 sharp(const Tape& t, f32 from, f32 to) {
    f64 x1[2] = {}, x2[2] = {}, y1[2] = {}, y2[2] = {}, q = 0, most = 0; int n = 0; const size_t a = (size_t)(std::max(0.f, from - .05f) * 48000.f), in = (size_t)(from * 48000.f), e = std::min(t.v.size() / 2, (size_t)(to * 48000.f));
    for (size_t i = a; i < e; i++) { f64 x = .5 * (t.v[2 * i] + t.v[2 * i + 1]); for (int k = 0; k < 2; k++) { const f64 y = .75707 * (x - 2 * x1[k] + x2[k]) + 1.45424 * y1[k] - .57406 * y2[k]; x2[k] = x1[k]; x1[k] = x; y2[k] = y1[k]; y1[k] = y; x = y; } if (i < in) continue; q += x * x; if (++n == 480) { most = std::max(most, q / 480); q = 0; n = 0; } }
    return db((f32)std::sqrt(most));
}
// Every kind of explosion at three distances: the bigger, the louder and the deeper
static void blasts() {
    f32 loud[(int)Boom::Wreck + 1][3], deep[(int)Boom::Wreck + 1][3], rifle = 0, kick = 0; const f32 FAR[3] = {6, 15, 24}; Still g(plaza()); g.run(1.5f); const vec3 me = g.v.eye; { const f32 a = g.now(); for (int i = 0; i < 5; i++) { g.send({Ev::PlayerShot, 0, (i16)WeaponId::AssemblyRequired, 0, me + vec3{0, 0, -.6f}, {0, 0, -1}, 12}); g.run(.1f); } rifle = g.tape.loud(a, a + .5f); kick = push(g.tape, a, a + .5f); g.run(2); }
    std::printf("    my own rifle, five rounds %.1f, lowest octaves %.1f\n    %-12s", rifle, kick, "loudness"); for (f32 d : FAR) std::printf("  %4.0f m: .3 s /   2 s /  low", d); std::printf("\n");
    for (int k = 0; k <= (int)Boom::Wreck; k++) { std::printf("    %-12s", std::string(enum_name<Boom>((Boom)k)).c_str()); for (int i = 0; i < 3; i++) { const vec3 at = free_spot(g.m.s.world, me, FAR[i]); const f32 late = FAR[i] > 8 ? FAR[i] / 343.f : 0.f; const int times = k == (int)Boom::Frag || k == (int)Boom::TankShell ? 4 : 1; f32 after = 0; loud[k][i] = deep[k][i] = 0;       // these two are compared, so their recordings count on average
            for (int n = 0; n < times; n++) { const f32 a = g.now(); g.send({Ev::Explosion, -1, 0, (u32)k, at, {0, 0, 1}, BLASTS[k].radius}); g.run(6); loud[k][i] += g.tape.loud(a + late, a + late + .3f) / (f32)times; deep[k][i] += push(g.tape, a + late, a + late + 1) / (f32)times; after += g.tape.loud(a + late, a + late + 2) / (f32)times; } std::printf("     %6.1f / %5.1f / %5.1f", loud[k][i], after, deep[k][i]); } std::printf("\n"); }
    const int shell = (int)Boom::TankShell, frag = (int)Boom::Frag; for (int i = 0; i < 3; i++) { CHECK(loud[shell][i] > loud[frag][i] + (i ? 1.f : .4f) && deep[shell][i] > deep[frag][i] - .5f, "%.0f m: the shell of the tank %.1f and %.1f, a hand grenade %.1f and %.1f", FAR[i], loud[shell][i], deep[shell][i], loud[frag][i], deep[frag][i]); for (int k : {frag, (int)Boom::Rocket, shell, (int)Boom::Airstrike}) CHECK(loud[k][i] > rifle - 6 && deep[k][i] > kick + 3, "%.0f m: explosion %d at %.1f, deep %.1f; my rifle at %.1f and %.1f", FAR[i], k, loud[k][i], deep[k][i], rifle, kick); }
    g.report("blasts");
}
// The tank, driven by hand: it rolls onto the lot, stops, its turret comes round, the bolt falls, it fires; the shell howls over, bursts near the player and the store answers. Then bullets on it, and its end. First for somebody in the store, then for somebody on the lot.
static void tank() {
    for (const bool lot : {false, true}) {
        const vec3 at = plaza(), where = lot ? vec3{-14, 0, 44} : at; Still g(where); audio_bus_gain(Bus::Voice, 0); g.run(1.5f); const vec3 me = g.v.eye, stand{lot ? 6.f : 0.f, 0, 60}, far = stand + vec3{0, 0, 34}; Enemy h; h.id = 901; h.type = EnemyType::Tank; h.gun = WeaponId::BulkBuy; h.hp = h.hp_max = 4000; h.pos = far; h.state = EState::Move;
        bool there = false; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.enemies[MAX_ENEMIES - 1] = Enemy{}; q.m.s.players[0].health = 100; }; g.after = [&](Stage& q) { if (!there) return; h.state_t += TICK; q.m.s.enemies[MAX_ENEMIES - 1] = h; };
        auto state = [&](EState k) { h.state = k; h.state_t = 0; }; auto line = [&](const char* what, f32 a, f32 b) { const f32 l = g.tape.loud(a, b); std::printf("    %-26s %5.1f .. %5.1f s  loudness %6.1f\n", what, a, b, l); return l; };
        there = true; const f32 t0 = g.now(); f32 v = 0; while (h.pos.z > stand.z) { v = approach(v, h.pos.z - stand.z < 1.5f ? .5f : 4.5f, 2.5f * TICK); h.pos.z -= v * TICK; g.tick(); } const f32 t1 = g.now(); g.run(8);
        const f32 t2 = g.now(); f32 shot = 0, burst = 0; const vec3 goal = free_spot(g.m.s.world, me, 9), to = goal - (h.pos + vec3{0, 1.95f, 0}); const f32 want = yaw_from_dir(to);
        state(EState::Aim); for (f32 t = 0; t < 1.8f; t += TICK) { h.aim_yaw = want + 1.0f * (1.f - smooth01(sat(t / 1.35f))); g.tick(); } h.aim_yaw = want; const f32 t3 = g.now(); shot = t3; const vec3 aim = normalize(to), mouth = h.pos + vec3{0, 1.95f, 0} + aim * 5.f; const f32 way = dist(mouth, goal); g.send({Ev::TankShot, 901, 0, 0, mouth, aim, way}); state(EState::Move); g.run(way / 90.f); burst = g.now(); g.send({Ev::Explosion, -1, 0, (u32)Boom::TankShell, goal, {}, 6}); g.run(6);
        const f32 t4 = g.now(); for (int i = 0; i < 14; i++) { const vec3 gun = h.pos + vec3{0, 2.55f, 0} + aim, d = normalize(me + vec3{2, -me.y, 1} - gun); g.send({Ev::EnemyShot, 901, (i16)WeaponId::BulkBuy, 0, gun, d, 40}); g.run(.1f); } g.run(1);
        const f32 t5 = g.now(); for (int i = 0; i < 10; i++) { g.send({Ev::ArmorHit, 901, (i16)(i % 3 == 2 ? HIT_WEAK : HIT_BODY), 0, h.pos + vec3{0, 1.4f, i % 3 == 2 ? 3.2f : -3.f}, {0, 1, 0}, 60}); g.run(.15f); } g.run(1);
        const f32 t6 = g.now(); h.hp = 0; state(EState::Dying); g.send({Ev::VehicleDown, 901, (i16)EnemyType::Tank, 0, h.pos}); g.run(2.2f); const f32 t7 = g.now(); state(EState::Dead); g.send({Ev::Explosion, -1, 0, (u32)Boom::Wreck, h.pos + vec3{0, .5f, 0}, {}, 8}); g.run(9); const f32 t8 = g.now();
        std::printf("  %s\n", lot ? "on the lot, 25 m away from it" : "in the store"); const f32 calm = line("before", 0, 1.4f), start = line("it rolls, far away", t0 + 1, t0 + 3), come = line("it rolls, near", t1 - 2.5f, t1 - .5f); line("it stops", t1 - .3f, t1 + 1.f); const f32 idle = line("it stands", t2 - 2, t2), turret = line("the turret comes round", t2 + .3f, t2 + 1.4f), bolt = line("the bolt falls", t2 + 1.4f, t3), gun = line("its gun", shot, std::max(shot + .3f, burst)), near = line("the shell bursts", burst + .02f, burst + .3f), shake = line("the store answers", burst + 1.2f, burst + 2.8f); line("silence again", t4 - 1.5f, t4); const f32 mg = line("its machine gun", t4, t4 + 1.4f); line("bullets on it", t5, t5 + 1.5f); const f32 burns = line("it burns", t6 + .2f, t7 - .2f), end = line("it blows up", t7 + (lot ? .07f : .15f), t7 + .8f); const f32 fire = line("the wreck", t8 - 3, t8);
        CHECK(come > start && come > calm + 1, "it rolls in at %.1f, far away %.1f, before %.1f", come, start, calm); CHECK(idle < come - 2, "%.1f standing, %.1f rolling", idle, come); CHECK(std::max(turret, bolt) > idle + 2.5f, "the turret drowns: %.1f and %.1f over %.1f", turret, bolt, idle); CHECK(gun > turret + 3 && near > gun - 4, "its gun at %.1f, the burst at %.1f, the turret at %.1f", gun, near, turret); CHECK(mg > idle + 3, "its machine gun only at %.1f", mg); if (!lot) CHECK(shake > idle + 6, "the store does not answer: %.1f over %.1f", shake, idle); CHECK(end > burns && end > idle + 8, "its end at %.1f, burning %.1f", end, burns); CHECK(fire < end - 8, "the wreck at %.1f", fire);
        g.after = nullptr; g.report(lot ? "tank_lot" : "tank");
    }
}
// Our own sentry gun, four meters away and then twenty-five: it unfolds, sees somebody, empties itself, beeps faster and faster, blows up. At the end a robot dog says goodbye.
static void sentry() {
    f32 loud[2], own = 0;
    for (const bool away : {false, true}) {
        Still g(plaza()); audio_bus_gain(Bus::Voice, 1); g.run(1); const vec3 me = g.v.eye; Enemy h; h.id = 902; h.type = EnemyType::Sentry; h.team = TEAM_PLAYERS; h.gun = WeaponId::BulkBuy; h.hp = h.hp_max = 300; h.rounds = 250; h.pos = free_spot(g.m.s.world, me, away ? 24.f : 4.f) * vec3{1, 0, 1}; h.state = EState::Booting; h.aim_yaw = 0;
        g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.enemies[MAX_ENEMIES - 1] = Enemy{}; }; bool there = false; g.after = [&](Stage& q) { if (!there) return; h.state_t += TICK; q.m.s.enemies[MAX_ENEMIES - 1] = h; }; auto state = [&](EState k) { h.state = k; h.state_t = 0; };
        auto line = [&](const char* what, f32 a, f32 b) { const f32 l = g.tape.loud(a, b); std::printf("    %-26s %5.1f .. %5.1f s  loudness %6.1f\n", what, a, b, l); return l; };
        if (!away) { for (int i = 0; i < 20; i++) { g.send({Ev::PlayerShot, 0, (i16)WeaponId::AssemblyRequired, 0, me + vec3{0, 0, -.6f}, {0, 0, -1}, 12}); g.run(.1f); } own = g.tape.loud(1.1f, 3); g.run(1.5f); }
        there = true; const f32 t0 = g.now(); g.run(1.2f); const f32 t1 = g.now(); state(EState::Move); for (int i = 0; i < 60; i++) { h.aim_yaw += .9f * TICK; g.tick(); } const f32 t2 = g.now(); state(EState::Aim); for (int i = 0; i < 15; i++) { h.aim_yaw += 2.6f * TICK; g.tick(); } const f32 t3 = g.now(); state(EState::Fire);
        for (int i = 0; i < 180; i++) { h.aim_yaw += .3f * TICK * std::sin((f32)i * .05f); if (i % 6 == 0) { const vec3 d = dir_from_yaw_pitch(h.aim_yaw, 0); g.send({Ev::EnemyShot, 902, (i16)WeaponId::BulkBuy, 0, h.pos + vec3{0, .75f, 0} + d * .61f, d, 14}); } g.tick(); } const f32 t4 = g.now(); g.run(.4f);
        h.rounds = 0; state(EState::Dying); const f32 t5 = g.now(); g.send({Ev::SentryEmpty, 902, 0, 0, h.pos}); g.run(1.5f); const f32 t6 = g.now(); there = false; g.send({Ev::Explosion, 0, 0, (u32)Boom::Sentry, h.pos, {}, 5}); g.run(3); const f32 t7 = g.now(); if (!away) { g.send({Ev::RoboKnocked, 77, -1, 0, h.pos}); g.send({Ev::Announce, 0, 0, (u32)Line::DogLost}); g.run(3); }
        std::printf("  %s\n", away ? "twenty-five meters away" : "four meters away, my own rifle first"); const f32 calm = line("before", t0 - .8f, t0); const f32 legs = line("it unfolds", t0, t1); line("it looks around", t1 + .1f, t2); line("it has seen somebody", t2, t3); loud[away] = line("it fires", t3 + .2f, t4); const f32 beep = line("empty: it beeps", t5 + .4f, t6), end = line("it blows up", t6, t6 + .3f); if (!away) { const f32 dog = line("a robot dog is lost", t7 + .9f, t7 + 2.2f); CHECK(dog > calm + 3, "nobody hears the dog: %.1f over %.1f", dog, calm); }
        if (!away) { std::printf("    my own rifle at the same rate %.1f\n", own); CHECK(legs > calm + 3, "it unfolds at %.1f over %.1f", legs, calm); CHECK(beep > calm + 7, "the warning drowns: %.1f over %.1f", beep, calm); CHECK(loud[0] < own - 1.5f, "it fires at %.1f, my own rifle at %.1f", loud[0], own); } const f32 low = push(g.tape, t6, t6 + 1); CHECK(end > beep - 1 && low > push(g.tape, t3, t4) + 3, "it blows up at %.1f, beeps at %.1f; its lowest octaves %.1f", end, beep, low); g.after = nullptr; g.report(away ? "sentry_far" : "sentry");
    }
    CHECK(loud[0] > loud[1] + 4, "near %.1f, far %.1f", loud[0], loud[1]);
}
// Both machines with their real rules, to see that what the two scenes above do by hand really happens like that. The tank rolls onto the lot, finds whoever stands there, fires three times and is shot to pieces; a sentry gun empties its belt at a robot dog that will not fall.
static void machines() {
    auto line = [](const Tape& t, const char* what, f32 a, f32 b) { const f32 l = t.loud(a, b); std::printf("    %-26s %5.1f .. %5.1f s  loudness %6.1f\n", what, a, b, l); return l; };
    {
        Still g({-4, 0, 48}, PI); audio_bus_gain(Bus::Voice, 0); Sim& s = g.m.s; s.wave.number = 15; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; }; g.run(2);
        Enemy* h = vehicle_enter(s, EnemyType::Tank, 1.f); CHECK(h, "no tank comes"); if (!h) return; const int id = h->id; const f32 t0 = g.now(); f32 down = 0, end = 120; auto count = [&](Ev k) { int n = 0; for (auto& [at, e] : g.heard) n += e.type == k; return n; };
        for (f32 t = 0; t < end; t += TICK) { if (!down && count(Ev::TankShot) >= 3 && g.now() > g.when(Ev::TankShot) + 24) { for (Enemy& q : s.enemies) if (q.id == id) { q.hp = 0; vehicle_down(s, q, 0); } down = g.now(); end = t + 9; } g.tick(); }
        std::printf("  the tank, 15 to 45 m away on the lot\n"); std::vector<f32> shots, bursts, rounds; f32 wreck = 0; for (auto& [at, e] : g.heard) { if (e.type == Ev::TankShot) { shots.push_back(at); bursts.push_back(at + e.f / 90.f); } if (e.type == Ev::EnemyShot && e.a == id) rounds.push_back(at); if (e.type == Ev::Explosion && e.c == (u32)Boom::Wreck) wreck = at; }
        CHECK(shots.size() >= 3 && wreck > down && down > 0, "%zu shots in two minutes, down at %.1f, wreck at %.1f", shots.size(), down, wreck); if (shots.size() < 3) return; const f32 calm = line(g.tape, "before", .8f, 1.9f), come = line(g.tape, "it rolls in", t0 + 1, t0 + 5);
        f32 hush = 0; for (size_t i = 0; i < 3; i++) { bool found = false; for (auto& [at, e] : g.heard) found |= e.type == Ev::Explosion && e.c == (u32)Boom::TankShell && std::fabs(at - bursts[i]) < .06f; CHECK(found, "shell %zu does not burst when its howl is over", i); const f32 turn = line(g.tape, "the turret comes round", shots[i] - 1.8f, shots[i] - 1.1f), hold = line(g.tape, "it holds its breath", shots[i] - .5f, shots[i] - .02f), gun = line(g.tape, "its gun", shots[i], shots[i] + .2f); line(g.tape, "the shell bursts", bursts[i] + .02f, bursts[i] + .32f); hush += hold / 3; CHECK(gun > hold + 4 && gun > turn + 1, "shot %zu: the turret %.1f, then %.1f, then the gun at %.1f", i, turn, hold, gun); }
        std::printf("    %zu rounds of its machine gun\n", rounds.size()); if (rounds.size() > 5) line(g.tape, "the first of them", rounds[0], rounds[0] + .8f); line(g.tape, "it burns", down + .2f, wreck - .2f); const f32 last = line(g.tape, "it blows up", wreck, wreck + .3f); CHECK(last > calm + 10 && come > calm && hush < -20, "its end at %.1f, its coming %.1f, before %.1f, before a shot %.1f", last, come, calm, hush); g.report("tank_real");
    }
    Still g(plaza()); audio_bus_gain(Bus::Voice, 0); Sim& s = g.m.s; s.wave.number = 12; g.run(1.5f); Player& p = s.players[0]; p.sentries = 1; vec3 at; const bool room = sentry_spot(s, p, at); CHECK(room, "no room for a sentry gun in front of the player"); if (!room) return;
    auto stands = [&] { for (const Enemy& e : s.enemies) if (e.active() && e.type == EnemyType::Sentry) return true; return false; };
    const f32 key = g.now(); g.m.press(0, BTN_SENTRY); g.run(.3f); g.m.cmd[0].down &= ~(u32)BTN_SENTRY; for (int i = 0; i < 90 && !stands(); i++) g.tick(); const f32 t0 = g.now(); CHECK(stands(), "the sentry gun is not put down"); if (!stands()) return;
    const f32 rest = g.tape.loud(key - .6f, key), grip = g.tape.loud(key, key + .4f); std::printf("  he takes the sentry gun off his back: %.1f, before %.1f\n", grip, rest); CHECK(grip > rest + 5, "the hands with the sentry gun are silent: %.1f, before %.1f", grip, rest); const vec3 there = free_spot(s.world, at + vec3{0, .75f, 0}, 9) * vec3{1, 0, 1}; Enemy* d = ai_spawn(s, EnemyType::RoboDog, there, 0, 12); CHECK(d, "no target"); if (!d) return; const int dog = d->id;
    bool over = false; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; for (Enemy& e : q.m.s.enemies) if (e.id == dog && g.when(Ev::SentryEmpty) >= 0) e = {}; else if (e.id == dog) { e.hp = 5000; e.pos = there; e.vel = {}; } else if (e.type == EnemyType::Sentry && !over) e.hp = e.hp_max; }; for (int i = 0; i < 60 * 110 && g.when(Ev::SentryEmpty) < 0; i++) g.tick(); g.run(5); const bool waits = stands(); over = true; const f32 hit = g.now(); for (Enemy& e : s.enemies) if (e.active() && e.type == EnemyType::Sentry) sim_hurt_enemy(s, e, 1e5f, HIT_BODY, e.pos, {0, 0, 1}, -1, WeaponId::None, (u8)Hurt::Bullet); g.run(5);
    std::vector<f32> rounds; f32 boom = -1; for (auto& [t, e] : g.heard) { if (e.type == Ev::EnemyShot && e.a != dog) rounds.push_back(t); if (e.type == Ev::Explosion && e.c == (u32)Boom::Sentry) boom = t; } const f32 empty = g.when(Ev::SentryEmpty); CHECK((int)rounds.size() == SENTRY_ROUNDS && empty > 0 && waits && boom > hit && boom < hit + 2.5f, "%zu rounds, empty at %.1f, %s then, hit at %.1f, gone at %.1f", rounds.size(), empty, waits ? "it waits" : "it is gone", hit, boom); if (rounds.size() < 100 || boom < 0) return;
    std::printf("  a sentry gun in front of my feet\n"); line(g.tape, "it unfolds", t0, t0 + 1.2f); const f32 fires = line(g.tape, "it fires", rounds[20], rounds[90]), beeps = line(g.tape, "hit: it beeps", hit + .3f, boom), end = line(g.tape, "it blows up", boom, boom + .3f); const f32 deep = push(g.tape, boom, boom + 1), before = push(g.tape, rounds[20], rounds[90]); CHECK(fires > beeps && deep > before + 3, "it fires at %.1f, beeps at %.1f, blows up at %.1f; lowest octaves %.1f, while it fired %.1f", fires, beeps, end, deep, before); g.report("sentry_real");
}
// A sentry gun, a robot dog and a drone hit in the name of their owner. The tick of a hit and the bell of a kill are only for what he did himself.
static void whose() {
    Still g(plaza()); g.alone(); Sim& s = g.m.s; g.run(1); Player& p = s.players[0]; p.sentries = 1; Request r; r.kind = Request::PlaceSentry; r.f = p.yaw; const bool stands = sentry_spot(s, p, r.pos) && req_sentry(s, 0, r); CHECK(stands, "the sentry gun is not put down"); if (!stands) return;
    g.each = [&, base = g.each](Stage& q) { if (base) base(q); for (Enemy& e : q.m.s.enemies) if (e.type == EnemyType::Sentry) { e.state = EState::Booting; e.state_t = 0; } }; g.run(3);          // it never gets ready: only what the scene sends is heard
    const vec3 post = r.pos + vec3{0, .75f, 0}, eye = p.eye_pos(), foe = eye + p.look() * 9.f + cross(p.look(), vec3{0, 1, 0}) * 4.f;
    auto strike = [&](bool kill, vec3 from, f32 wait) { SimEvent e; e.type = kill ? Ev::Kill : Ev::BloodHit; e.pos = foe; e.dir = normalize(foe - from); if (kill) { e.a = 0; e.b = 900; e.c = (u32)WeaponId::BulkBuy << 16; } else { e.a = 900; e.b = HIT_BODY; e.c = 0; e.f = 30; } const f32 l = g.of([&] { g.send(e); }, .3f); g.run(wait); return l; };
    const f32 its = strike(false, post, .6f), its_kill = strike(true, post, .6f), mine = strike(false, eye, .6f), my_kill = strike(true, eye, .6f); strike(false, eye, 0); const f32 together = strike(true, post, .6f);
    std::printf("  my sentry gun hits %.1f, kills %.1f; I hit %.1f, kill %.1f; I hit and it finishes him %.1f\n", its, its_kill, mine, my_kill, together); CHECK(mine > its + 2, "the hits of a sentry gun tick like my own: %.1f and %.1f", its, mine); CHECK(my_kill > its_kill + 6 && together > its_kill + 6, "the kills of a sentry gun ring like my own: %.1f, mine %.1f, together %.1f", its_kill, my_kill, together);
    // The scanner of a specialist pings only for the one it has found
    f32 ping[2]; for (int who = 0; who < 2; who++) { ping[who] = g.of([&] { g.send({Ev::Tracked, 900, (i16)who, 0, eye + p.look() * 12.f}); }, .5f); g.run(1.2f); } std::printf("  a scanner finds me %.1f, finds my friend %.1f\n", ping[0], ping[1]); CHECK(ping[0] > -30 && ping[0] > ping[1] + 15, "the scanner: %.1f for me, %.1f for my friend", ping[0], ping[1]); g.report("whose");
}
// Four thrusts with the knife (every sound has several forms) at everything it can meet, with the real rules: into somebody who bleeds goes a fist with a blade, off a raised shield, the plates of a Juggernaut and a tank it skids.
static void knife() {
    struct Case { EnemyType who; Ev hit; const char* name; }; const Case C[] = {{EnemyType::Looter, Ev::BloodHit, "a looter"}, {EnemyType::Riot, Ev::ShieldHit, "a raised shield"}, {EnemyType::Juggernaut, Ev::ArmorHit, "the plates of a Juggernaut"}, {EnemyType::Tank, Ev::ArmorHit, "the side of a tank"}}; f32 low[4] = {}, loud[4] = {};
    for (int k = 0; k < 4; k++) {
        Still g(plaza()); g.alone(); Sim& s = g.m.s; s.wave.number = 12; g.run(1); const Player& p = s.players[0]; const vec3 way = dir_from_yaw_pitch(p.yaw, 0), there = p.body.pos + way * (C[k].who == EnemyType::Tank ? 2.6f : 1.4f); const bool tank = C[k].who == EnemyType::Tank; Enemy* h = tank ? vehicle_enter(s, EnemyType::Tank, 1.f) : ai_spawn(s, C[k].who, there, p.yaw + PI, 12); CHECK(h, "%s does not come", C[k].name); if (!h) continue; const int id = h->id;
        g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; for (Enemy& e : q.m.s.enemies) if (e.id != id) e = {}; else { e.pos = there; e.vel = {}; e.yaw = tank ? p.yaw + PI * .5f : p.yaw + PI; e.hp = 9000; e.state = EState::Stagger; e.state_t = -.5f; if (C[k].who == EnemyType::Riot) e.flags |= EF_SHIELD_UP; } };
        g.run(.4f); const f32 calm = push(g.tape, g.now() - .3f, g.now()); for (int i = 0; i < 4; i++) { g.m.tap(0, BTN_MELEE); g.run(1); } std::vector<f32> met, at; for (auto& [t, e] : g.heard) { if (e.type == Ev::Melee && e.a == 0 && e.b == 1) at.push_back(t); if (e.type == C[k].hit && e.a == id) met.push_back(t); }
        CHECK(at.size() == 4 && met == at, "%s: %zu thrusts, %zu hits", C[k].name, at.size(), met.size()); if (at.empty()) continue; for (const f32 t : at) { low[k] += push(g.tape, t, t + .25f) / (f32)at.size(); loud[k] += g.tape.loud(t, t + .3f) / (f32)at.size(); } std::printf("  %-28s loudness %6.1f, lowest octaves %6.1f (before it %.1f)\n", C[k].name, loud[k], low[k], calm); g.report(strf("knife_%d", k).c_str());
    }
    for (int k = 1; k < 4; k++) CHECK((k == 3 /* the hull of a tank booms as low as a fist; what the blade does there is checked in test_client_fx, by the same rule */ || low[k] < low[0] - 3) && loud[k] > -28, "the knife goes into %s as into flesh: its lowest octaves %.1f and %.1f, loudness %.1f", C[k].name, low[k], low[0], loud[k]);
}
// Every gun the rules put into the hands of an enemy, eight and thirty meters away, at the pace he fires it. Whoever has to pump, to lever or to work a bolt after a shot is heard doing it, that is the moment to come out; a hit that throws him off his feet keeps him from it.
static void foes() {
    std::vector<std::pair<EnemyType, WeaponId>> rows; for (EnemyType t : {EnemyType::Looter, EnemyType::Assault, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Heavy, EnemyType::Paratrooper}) for (int w : {1, 20}) for (int n = 0; n < 12; n++) { const std::pair<EnemyType, WeaponId> x{t, enemy_gun(t, w, n)}; if (std::find(rows.begin(), rows.end(), x) == rows.end()) rows.push_back(x); }
    Still g(plaza()); g.alone(); Sim& s = g.m.s; g.run(1); const Player& p = s.players[0]; const vec3 way = dir_from_yaw_pitch(p.yaw, 0); std::vector<std::pair<WeaponId, f32>> seen; int id = 0; vec3 there; bool hurt = false;
    g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; for (Enemy& e : q.m.s.enemies) if (e.active() && e.id != id) e = {}; else if (e.active()) { e.pos = there; e.vel = {}; e.hp = 9000; e.state = EState::Stagger; e.state_t = -.5f; } };
    g.after = [&](Stage& q) { q.m.last.clear(); for (Enemy& e : q.m.s.enemies) if (e.active() && e.id == id) e.state = hurt ? EState::Stagger : EState::Move; };          // he does nothing by himself: only what the scene sends is heard
    for (const auto& [who, gun] : rows) {
        const WeaponDef& w = wdef(gun); const int burst = w.cls == WeaponClass::Shotgun ? 1 : edef(who).burst; const f32 gap = 60.f / clampf(w.rpm * .85f, 60.f, 800.f); f32 loud[2] = {}, racks[2] = {};
        for (int far = 0; far < 2; far++) {
            there = p.body.pos + way * (far ? 30.f : 8.f); Enemy* h = ai_spawn(s, who, there, p.yaw + PI, 12); CHECK(h, "%s does not come", edef(who).name); if (!h) return; id = h->id; h->gun = gun; g.run(.5f);
            auto fire = [&] { const vec3 from = there + vec3{0, 1.4f, 0} - way * .5f; g.send({Ev::EnemyShot, (i16)id, (i16)gun, 0, from, normalize(way * -1.f + cross(way, vec3{0, 1, 0}) * .15f), 30}); }; const f32 a = g.now(); int n = 0; for (f32 t = 0; n < burst; t += TICK) { if (t >= (f32)n * gap - 1e-4f) { fire(); n++; } g.run(TICK); } g.run(1.6f); loud[far] = g.tape.loud(a, a + .15f + std::max(.3f, gap * (f32)burst));
            if (!far && (w.mode == FireMode::Pump || w.mode == FireMode::Bolt)) for (int off = 0; off < 2; off++) { f32 q = 0; const f32 from = w.mode == FireMode::Bolt ? .40f : .25f; for (int i = 0; i < 4; i++) { const f32 t = g.now(); fire(); g.run(.1f); hurt = off; g.run(1.4f); hurt = false; g.run(.3f); q += sharp(g.tape, t + from + .04f, t + from + .60f) * .25f; } racks[off] = q; }
        }
        std::printf("  %-12s %-16s at 8 m %5.1f, at 30 m %5.1f", edef(who).name, w.name, loud[0], loud[1]); CHECK(loud[0] > -27 && loud[0] < -11 && loud[1] < loud[0] - 3 && loud[1] > -45, "%s with %s: %.1f near, %.1f far", edef(who).name, w.name, loud[0], loud[1]);
        if (racks[0] != 0) { std::printf(" | works it by hand: clicks %.1f, when he is hit %.1f", racks[0], racks[1]); CHECK(racks[0] > racks[1] + 6 && racks[0] > -42, "nobody hears %s work the %s: %.1f and %.1f", edef(who).name, w.name, racks[0], racks[1]); } std::printf("\n");
    }
    g.report("foes");
}
// The Maniac has to be heard long before he is there. He starts 26 m behind my back and runs at me: he screams all the way, beeps faster and faster, pulls the cord, blows up.
static void maniac() {
    Still g(plaza()); g.alone(); audio_bus_gain(Bus::Voice, 1); Sim& s = g.m.s; g.run(1.2f); const Player& p = s.players[0]; const vec3 way = dir_from_yaw_pitch(p.yaw + PI, 0); int id = 0; f32 far = 26, cord = -1, bang = -1, t20 = -1, t8 = -1; const f32 calm = g.tape.loud(.6f, 1.2f);
    g.each = [&, base = g.each](Stage& q) {
        if (base) base(q); Player& me = q.m.s.players[0]; me.health = 100; me.spawn_protect = 0;
        for (Enemy& e : q.m.s.enemies) if (e.active() && e.id != id) e = {}; else if (e.active() && e.alive()) { if (e.state != EState::Throw) { far = std::max(1.5f, far - MANIAC_RUN * TICK); e.pos = me.body.pos + way * far; } else if (cord < 0) cord = q.tape.seconds(); if (far < 20.f && t20 < 0) t20 = q.tape.seconds(); if (far < 8.f && t8 < 0) t8 = q.tape.seconds(); }
    };
    Enemy* h = ai_spawn(s, EnemyType::Looter, p.body.pos + way * far, p.yaw, 13); CHECK(h, "he does not come"); if (!h) return; id = h->id; make_maniac(s, *h); const f32 from = g.now();
    for (int i = 0; i < 480 && bang < 0; i++) { g.tick(); for (const SimEvent& e : g.m.last) if (e.type == Ev::Explosion) bang = g.now(); } g.run(1.5f);
    CHECK(t20 > 0 && t8 > 0 && cord > 0 && bang > cord, "20 m at %.1f, 8 m at %.1f, cord at %.1f, blast at %.1f", t20, t8, cord, bang); if (bang < 0 || cord < 0) return;
    const f32 a = g.tape.loud(from, t20 + .3f), b = g.tape.loud(t20 + .3f, t8), c = g.tape.loud(t8, cord), d = g.tape.loud(cord, bang - .02f), e = g.tape.loud(bang, bang + .5f);
    std::printf("  before %.1f | 26 to 18 m %.1f | 18 to 8 m %.1f | 8 m to the cord %.1f | with the cord (%.2f s) %.1f | blast %.1f\n", calm, a, b, c, bang - cord, d, e);
    CHECK(a > calm + 8 && a > -36, "nobody hears him coming: %.1f over %.1f", a, calm); CHECK(c > a + 5, "he does not get louder: %.1f far, %.1f near", a, c); CHECK(d > -26 && d < -14 && e > d - 6, "cord %.1f, blast %.1f", d, e); g.report("maniac");
}
// Guns whose sounds do not follow one shot after the other, with their real rules: Two for One goes off twice, falls open, is closed again; Spin Cycle has to turn first, roars, runs down and gets a full tub. Then somebody ten meters away does it.
static void newguns() {
    Still g(plaza(), 0, 2); g.alone(); Sim& s = g.m.s; g.m.put(1, plaza() + vec3{9, 0, -5}, 1.2f); g.run(1);
    auto hold = [&](int who, WeaponId id, int mag) { Player& p = s.players[who]; p.weapons[0] = {id, 0, 0, (u16)mag, 600}; p.cur = 0; p.loadout_seq++; p.chambered = mag > 0; p.act = Act::None; p.next_shot = 0; g.run(.4f); };
    auto pull = [&](int who, f32 seconds) { g.m.press(who, BTN_FIRE); g.run(seconds); g.m.cmd[who].down &= ~(u32)BTN_FIRE; }; auto part = [&](const char* what, f32 a, f32 b) { const f32 l = g.tape.loud(a, b); std::printf("    %-40s %5.1f .. %5.1f s  loudness %6.1f\n", what, a, b, l); return l; };
    auto reload = [&](int who) { const f32 a = g.now(); g.m.tap(who, BTN_RELOAD); g.run(.05f); f32 t = 0; while (s.players[who].act != Act::None && t < 9) { g.tick(); t += TICK; } return std::pair{a, g.now()}; };
    hold(0, WeaponId::TwoForOne, 2); f32 a = g.now(); pull(0, .1f); g.run(.3f); pull(0, .1f); g.run(1.4f); part("Two for One, both barrels", a, a + .7f); auto r = reload(0); part("opened, loaded, shut", r.first, r.second); g.run(.6f);
    for (int who = 0; who < 2; who++) {
        hold(who, WeaponId::SpinCycle, 150); a = g.now(); g.m.press(who, BTN_FIRE); f32 first = 0; for (f32 t = 0; t < 3; t += TICK) { g.tick(); if (first <= 0 && g.m.find(Ev::PlayerShot)) first = g.now(); } g.m.cmd[who].down &= ~(u32)BTN_FIRE; const f32 b = g.now(); g.run(2.6f);
        std::printf("  Spin Cycle, %s: its first round %.2f s after the trigger\n", who ? "of a friend ten meters away" : "my own", first - a); const f32 before = g.tape.loud(a - .3f, a), turn = part("the barrels start to turn", first - .45f, first - .05f), roar = part("it roars", first + .2f, b - .1f), down = part("the hall, the brass, the barrels run down", b + .15f, b + .9f), after = part("silence again", b + 2.2f, b + 2.6f);
        CHECK(roar > down + 6 && (roar > turn + 6) && down > after + 3, "Spin Cycle: %.1f before, %.1f turning, %.1f roaring, %.1f running down, %.1f after", before, turn, roar, down, after); if (!who) { r = reload(0); part("a full tub", r.first, r.second); g.run(.6f); }
    }
    g.report("newguns");
}
// ---- the second level ----
// how strong one band is, four poles on each side
static f32 band(const Tape& t, f32 from, f32 to, f32 low, f32 high) {
    struct Pole { f64 b0, b1, b2, a1, a2, x1 = 0, x2 = 0, y1 = 0, y2 = 0; f64 go(f64 x) { const f64 y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; return y; } };
    auto pole = [](f64 hz, bool up) { const f64 w = TAU * hz / 48000., c = std::cos(w), al = std::sin(w) / 1.41421356, a0 = 1 + al, k = up ? (1 + c) : (1 - c); return Pole{k * .5 / a0, (up ? -k : k) / a0, k * .5 / a0, -2 * c / a0, (1 - al) / a0}; };
    f64 q = 0; const size_t a = (size_t)(from * 48000.f), b = std::min(t.v.size() / 2, (size_t)(to * 48000.f)); for (int c = 0; c < 2; c++) { Pole p[4] = {pole(low, true), pole(low, true), pole(high, false), pole(high, false)}; for (size_t i = a; i < b; i++) { f64 x = t.v[2 * i + (size_t)c]; for (Pole& k : p) x = k.go(x); q += x * x; } }
    return db((f32)std::sqrt(q / std::max<f64>(1., 2. * (f64)(b - a))));
}
static f32 shine(const Tape& t, f32 from, f32 to) { return band(t, from, to, 6300, 10500) - band(t, from, to, 2300, 5000); }                    // sounds from above have more of the first than of the second: the ears themselves do that
struct Way { const char* name; vec3 a, b, below, beside; };                                 // from a to b on one of the floors up there, and where somebody stands who hears it from below, and from the same floor
static std::vector<Way> ways(const Sim& s) {
    std::vector<Way> w = {{"grating", {0, 3.2f, 14}, {0, 3.2f, 23}, {3.4f, 0, 18.5f}, {0, 3.2f, 26.3f}}, {"tear plate", {-5, 2.9f, -33.2f}, {4, 2.9f, -33.2f}, {0, 0, -28.6f}, {8.5f, 2.9f, -33.2f}}, {"tiles", {4.8f, 3.2f, 28.8f}, {8.4f, 3.2f, 28.8f}, {6.2f, 0, 25.2f}, {2.6f, 3.2f, 29.4f}}, {"plywood", {35, 3.2f, 29}, {44, 3.2f, 29}, {40, 0, 26}, {46.5f, 3.2f, 30}}};
    vec3 lo{0, 99, 0}, hi{0, -99, 0}; for (const Obb& b : s.world.statics) if (b.surface == Surface::Metal && b.flags == COL_BLOCKS_MOVE && b.half.y < .04f && dist_xz(b.center, {-17.5f, 0, 12.5f}) < 8 && std::min(b.half.x, b.half.z) > .1f) { if (b.center.y < lo.y) lo = b.center; if (b.center.y > hi.y) hi = b.center; }
    if (lo.y < 9) w.push_back({"stairs", lo + vec3{0, .03f, 0}, hi + vec3{0, .03f, 0}, vec3{(lo.x + hi.x) * .5f, 0, (lo.z + hi.z) * .5f} + normalize(cross(vec3{hi.x - lo.x, 0, hi.z - lo.z}, vec3{0, 1, 0})) * 3.4f, hi + normalize(vec3{hi.x - lo.x, 0, hi.z - lo.z}) * 2.f});
    return w;
}
// Six kinds of walkers on the five floors up there. Whoever stands below hears them about as well as if they walked on his own floor, every floor sounds different, and there is a shine in it that says: above you.
static void upstairs() {
    static const struct { EnemyType who; f32 speed; const char* name; } WHO[] = {{EnemyType::Looter, 3.2f, "looter"}, {EnemyType::Assault, 4.4f, "soldier"}, {EnemyType::Heavy, 2.6f, "Heavy"}, {EnemyType::Juggernaut, 1.9f, "Juggernaut"}, {EnemyType::Dog, 6.f, "dog"}, {EnemyType::RoboDog, 4.6f, "robot dog"}};
    Still g(plaza()); g.alone(); Sim& s = g.m.s; s.wave.number = 12; g.run(1); if (!s.nav || s.nav->storeys.size() < 2) { std::printf("  no second level in this map\n"); return; }
    int id = 0; vec3 there; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; for (Enemy& e : q.m.s.enemies) if (e.active() && e.id != id) e = {}; };
    g.after = [&](Stage& q) { q.m.last.clear(); for (DoorState& d : q.m.s.doors) { d.open = 0; d.want_open = false; } for (Enemy& e : q.m.s.enemies) if (e.active() && e.id == id) { e.pos = there; e.hp = 9000; e.state = EState::Move; } };      // the glass doors below the office stay shut, or their motor is all one hears
    auto floor = [&](vec3 p, f32 top) { const RayHit h = s.world.ray({p.x, top, p.z}, {0, -1, 0}, 6, COL_BLOCKS_MOVE); return h.hit ? h.pos.y : 0.f; };
    auto pass = [&](int k, vec3 a, vec3 b, bool stairs, f32& bright) { there = a; Enemy* h = ai_spawn(s, WHO[k].who, a, 0, 12); CHECK(h, "%s does not come", WHO[k].name); if (!h) return -99.f; id = h->id; const f32 len = dist(a, b); f32 at = 0; int back = 1; const f32 t0 = g.now(); for (f32 t = 0; t < (k == 5 ? 11.2f : 2.8f) /* its steps differ by a decibel from one to the next, its motors hardly: only the average of many tells something */; t += TICK) { at += WHO[k].speed * TICK * (f32)back; if (at > len || at < 0) { back = -back; at = clampf(at, 0, len); } there = lerp(a, b, at / len); if (stairs) there.y = floor(there, there.y + .5f); g.tick(); } const f32 t1 = g.now(); id = 0; g.run(.7f); const int parts = k == 5 ? 4 : 1; const f32 step = (t1 - t0 - .2f) / (f32)parts; bright = 0; for (int i = 0; i < parts; i++) bright += shine(g.tape, t0 + .2f + step * (f32)i, t0 + .2f + step * (f32)(i + 1)) / (f32)parts; return g.tape.loud(t0 + .2f, t1); };
    std::printf("  %-11s %-11s %23s %25s %27s\n", "", "", "below it (shine)", "on the same floor", "he walks on my ground floor"); f32 above[5][6] = {}, flat = 0; int row = 0;
    for (const Way& w : ways(s)) {
        const vec3 low = s.nav->nearest(w.below, .4f), high = s.nav->nearest(w.beside, .3f); for (int k = 0; k < 6; k++) {
            f32 s0 = 0, s1 = 0, s2 = 0; g.place(low); const f32 up = pass(k, w.a, w.b, row == 4, s0); vec3 ga = w.a, gb = w.b; ga.y = gb.y = 0; const f32 ground = pass(k, ga, gb, false, s2); g.place(high); const f32 same = pass(k, w.a, w.b, row == 4, s1);
            std::printf("  %-11s %-11s %12.1f (%5.1f) %16.1f (%5.1f) %18.1f (%5.1f)\n", k ? "" : w.name, WHO[k].name, up, s0, same, s1, ground, s2); above[row][k] = up; flat = std::max(flat, std::fabs(low.y));
            CHECK(up > ground - 7.f && up > -52, "%s, %s: heard below at %.1f, on my own floor %.1f", w.name, WHO[k].name, up, ground); CHECK(s0 > s2 + (k == 5 ? 1.5f : 2.f) && (row == 4 || k == 5 /* its motors sound the same everywhere: from beside it on the same floor as bright as from below, what counts is that it is brighter than on the ground */ || s0 > s1 + 1.f), "%s, %s: nothing says that he is above: %.1f, on my own floor %.1f, beside me %.1f", w.name, WHO[k].name, s0, s2, s1); }
        row++;
    }
    CHECK(row == 5 && flat < .3f, "%d floors, the ear stands at %.1f", row, flat); for (int k = 0; k < 6; k++) CHECK(above[0][3] > above[0][k] - .1f, "%s is louder than the Juggernaut", WHO[k].name); g.report("upstairs");
}
// A ladder, up and down again, with the real rules: my own hands, then those of a friend five meters away.
static void ladder() {
    for (int who = 0; who < 2; who++) {
        Still g(plaza(), 0, 2); g.alone(); Sim& s = g.m.s; if (s.ladders.empty()) { std::printf("  no ladder in this map\n"); return; }
        const Ladder q = s.ladders[1 % s.ladders.size()]; const vec3 dir = dir_from_yaw_pitch(q.yaw, 0), side = cross(dir, vec3{0, 1, 0}), foot = q.foot - dir * .95f; if (who) g.place(s.nav ? s.nav->nearest(foot - dir * 3.5f + side * 2.5f, .4f) : foot - dir * 4.f); const vec3 mine = s.players[0].body.pos;
        g.each = [&, base = g.each](Stage& t) { if (base) base(t); for (Player& p : t.m.s.players) p.health = 100; t.m.cmd[1].yaw = q.yaw; t.m.cmd[0].yaw = who ? t.m.cmd[0].yaw : q.yaw; }; g.m.put(who, foot, q.yaw); g.run(1); PlayerCmd& c = g.m.cmd[who]; Player& p = s.players[who];
        auto until = [&](auto&& ready, f32 most) { const f32 a = g.now(); while (g.now() - a < most && !ready()) g.tick(); return g.now(); }; const f32 t0 = g.now(); c.move_y = 1; const f32 on = until([&] { return p.stance == Stance::Climb; }, 2), top = until([&] { return p.stance != Stance::Climb; }, 6); g.run(.5f); c.move_y = 0; g.run(.9f);
        const f32 t1 = g.now(); c.move_y = -1; const f32 back = until([&] { return p.stance == Stance::Climb; }, 2); g.run(.46f); c.move_y = 0; c.down |= BTN_CROUCH; const f32 slides = g.now(), down = until([&] { return p.stance != Stance::Climb; }, 5); c.down &= ~(u32)BTN_CROUCH; g.run(1.4f);
        int rungs = 0, lands = 0; for (auto& [at, e] : g.heard) { rungs += e.type == Ev::Footstep && e.a == who && at > on && at < top; lands += e.type == Ev::Land && e.a == who; }
        std::printf("  %s, %.1f m from the ear: up in %.1f s with %d rungs, down in %.1f s\n", who ? "a friend" : "my own hands", dist(mine, foot), top - on, rungs, down - slides); auto line = [&](const char* n, f32 a, f32 b) { const f32 l = g.tape.loud(a, b); std::printf("    %-24s %5.1f .. %5.1f s  loudness %6.1f\n", n, a, b, l); return l; };
        const f32 rest = line("before", t0 - .5f, t0), grip = line("he takes hold", on, on + .3f), climb = line("rung by rung", on + .3f, top - .1f), over = line("over the edge", top, top + .45f), hiss = line("the rails hiss", slides + .12f, down), land = line("both feet", down, down + .3f); (void)t1; (void)back;
        CHECK(rungs >= 7 && lands == 1 && top > on && down > slides, "%d rungs, %d landings", rungs, lands); for (const f32 l : {grip, climb, over, hiss, land}) CHECK(l > rest + 12 && l > -46, "one part of it is silent: %.1f, before %.1f", l, rest); CHECK(land > climb + 1, "he lands at %.1f, a rung %.1f", land, climb); g.report(who ? "ladder_friend" : "ladder");
    }
}
// What falls on a grating rings, for whoever stands on it and for whoever stands below, and a bullet that meets a bar pings there
static void grates() {
    Still g(plaza()); g.alone(); Sim& s = g.m.s; g.run(1); if (!s.nav || s.nav->storeys.size() < 2) { std::printf("  no second level in this map\n"); return; }
    g.after = [&](Stage& q) { q.m.last.clear(); for (Enemy& e : q.m.s.enemies) e = {}; }; const vec3 deck{0, 3.2f, 19}, low = s.nav->nearest(vec3{3.4f, 0, 18.5f}, .4f), away{0, 0, 19}; u16 fresh = 900;
    auto gun = [&](vec3 at) { for (Pickup& q : s.pickups) q = {}; Pickup& q = s.pickups[7]; q.kind = PickupKind::Gun; q.id = fresh++; q.gun.id = WeaponId::AssemblyRequired; q.gun.attach = ATT_FOUND; q.gun.mag = 9; q.ttl = 9; q.pos = at + vec3{0, .02f, 0}; };
    const struct { const char* name; f32 wait, len; std::function<void(vec3)> play; } WHAT[] = {
        {"pistol case", .5f, .5f, [&](vec3 at) { g.send({Ev::PlayerShot, 1, (i16)WeaponId::StockingStuffer, 0, at + vec3{0, 1.45f, 0}, {0, 0, -1}, 1.f}); }}, {"rifle case", .5f, .5f, [&](vec3 at) { g.send({Ev::PlayerShot, 1, (i16)WeaponId::AssemblyRequired, 0, at + vec3{0, 1.45f, 0}, {0, 0, -1}, 1.f}); }}, {"shotgun hull", .7f, .5f, [&](vec3 at) { g.send({Ev::PlayerShot, 1, (i16)WeaponId::Doorbuster, 0, at + vec3{0, 1.45f, 0}, {0, 0, -1}, 1.f}); }},
        {"a gun", .3f, .7f, gun}, {"a hand grenade", 0, .5f, [&](vec3 at) { g.send({Ev::Bounce, 1, (i16)ProjKind::Frag, (u32)(at.y > 1 ? Surface::Grate : Surface::Concrete), at + vec3{0, .05f, 0}, {0, 1, 0}, 5.f}); }}, {"a claymore", 0, .7f, [&](vec3 at) { g.send({Ev::ClaymoreArm, 0, -1, 0, at + vec3{0, .05f, 0}}); }},
        {"a body", .35f, .8f, [&](vec3 at) { g.send({Ev::Kill, 1, 77, (u32)EnemyType::Assault, at + vec3{0, .8f, 0}, {0, 0, 1}}); }}, {"somebody lands", 0, .6f, [&](vec3 at) { g.send({Ev::Land, 1, 0, (u32)(at.y > 1 ? Surface::Grate : Surface::Concrete), at, {}, 6.f}); }}};
    audio_bus_gain(Bus::Weapons, 0); std::printf("  %-16s on the grating, beside me; seen from below; on concrete, as far away\n", "");
    for (const auto& w : WHAT) { f32 l[3] = {}; const vec3 ear[3] = {deck + vec3{0, 0, 2.5f}, low, low}, at[3] = {deck, deck, away}; for (int k = 0; k < 3; k++) for (int n = 0; n < 3; n++) { g.place(ear[k]); g.run(.15f); const f32 a = g.now(); w.play(at[k]); g.run(w.wait + w.len + .45f); l[k] += g.tape.loud(a + w.wait, a + w.wait + w.len) / 3.f; g.run(.5f); }
        std::printf("  %-16s %6.1f  %6.1f  %6.1f\n", w.name, l[0], l[1], l[2]); CHECK(l[0] > -50 && l[1] > -52, "%s on a grating: %.1f beside it, %.1f below", w.name, l[0], l[1]); }
    for (Pickup& q : s.pickups) q = {};
    g.place(low); g.run(2); int pings = 0; f32 quiet = 0, ring = 0; const vec3 from = s.players[0].eye_pos(); for (int i = 0; i < 60; i++) { const vec3 aim = normalize(vec3{-.6f + .02f * (f32)i, 3.2f, 14.f + .1f * (f32)i} - from), d = aim * 1.f; const SimEvent shot{Ev::PlayerShot, 0, (i16)WeaponId::PriceCheck /* it keeps its cases */, 0, from, d, 8.5f}; Barred b; const bool hits = grate_struck(s, shot, b); pings += hits; const f32 a = g.now(); g.send(shot); g.run(.3f); (hits ? ring : quiet) += std::pow(10.f, .1f * band(g.tape, a, a + .2f, 2200, 6000)); }
    ring = 10 * std::log10(ring / (f32)std::max(1, pings) + 1e-12f); quiet = 10 * std::log10(quiet / (f32)std::max(1, 60 - pings) + 1e-12f); std::printf("  60 rounds through the grating: %d meet a bar, %.1f against %.1f\n", pings, ring, quiet); CHECK(pings > 8 && pings < 40 && ring > quiet + 5, "%d pings at %.1f, the others %.1f", pings, ring, quiet);
    audio_bus_gain(Bus::Weapons, 1); g.run(1.5f); f32 blast[2]; g.place(s.nav->nearest(vec3{3.4f, 0, 6}, .4f)); for (int k = 0; k < 2; k++) { const f32 a = g.now(); g.send({Ev::Explosion, -1, 0, (u32)Boom::Frag, k ? vec3{0, 3.5f, 18} : vec3{s.players[0].body.pos.x, .3f, s.players[0].body.pos.z - 12.4f} /* no walkway within fifteen meters */, {0, 0, 1}, BLASTS[(int)Boom::Frag].radius}); g.run(4); blast[k] = band(g.tape, a + .7f, a + 2.2f, 600, 3600); } std::printf("  a second after a grenade, 600 to 3600 Hz: on the grating %.1f, elsewhere %.1f\n", blast[1], blast[0]); CHECK(blast[1] > blast[0] + 3, "the grating does not ring: %.1f, elsewhere %.1f", blast[1], blast[0]); g.report("grates");
}
// For the listening film (audio_src/listen_film.py): everything new of the second level as a player hears it, one thing after the other. listen.rows says where on the tape it lies: from, to, name. Checks nothing, runs only when asked for by name.
// The floating base: wind that grows toward an edge and dies in the hall, floors that swallow a shot and the Well that lets it through, bells that sink with the power, somebody who goes over the edge, and the parcel that beeps before it leaps.
static void aloft() {
    static MapData m; if (!vfs_exists("map/carrier.bfmap") || !map_load("carrier", m)) { std::printf("  the floating base is not here\n"); return; }
    theme_use("carrier"); struct Back { ~Back() { theme_use("store"); sound_reset(); } } back;
    Still g(m, vec3{0, 0, 9}, 0, 2); Sim& s = g.m.s; s.players[1].body.pos = {-20, 0, 0}; const vec3 hall = s.nav->nearest({0, 0, 9}, .4f); auto only = [&](Bus on) { for (Bus b : {Bus::Sfx, Bus::Weapons, Bus::Voice, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, b == on ? 1.f : 0.f); };
    vec3 deck = hall, rim = hall; f32 most = 0, least = 9; for (f32 x = -34; x < 34; x += .5f) for (f32 z = 8; z < 60; z += .5f) { const vec3 p = s.nav->nearest({x, 0, z}, .4f); if (dist_xz(p, {x, 0, z}) > .3f || std::fabs(p.y) > .3f || !m.under_sky(p + vec3{0, 1.6f, 0})) continue; const f32 e = s.nav->edge(p), mid = std::min(e, 3.2f) - .02f * dist_xz(p, {0, 0, 40}); if (mid > most) { most = mid; deck = p; } if (e < least) { least = e; rim = p; } }
    // the middle one of several looks, so that no gust, creak or cable spoils it
    only(Bus::Ambience); auto calm = [&](vec3 p) { g.place(p); g.run(5); f32 q[5]; for (f32& v : q) { const f32 a = g.now(); g.run(2.f); v = g.tape.loud(a, g.now()); } std::sort(q, q + 5); return q[2]; };
    const f32 in = calm(hall), out = calm(deck), edge = calm(rim); for (vec3 p : {hall, deck, rim}) { const Zone z = m.zone_at(p + vec3{0, 1.6f, 0}); std::printf("  (%.0f, %.0f, %.0f) is %s, room %d, %.1f m to the edge\n", p.x, p.y, p.z, m.area_name(z, p.y), (int)m.area(z, p.y).room, s.nav->edge(p)); } std::printf("  wind: in the hall %.1f, in the open at (%.0f, %.0f) %.1f, at the edge (%.0f, %.0f) %.1f\n", in, deck.x, deck.z, out, rim.x, rim.z, edge); CHECK(out > in + 5, "the hall is as windy as the deck: %.1f and %.1f", in, out); CHECK(edge > out + 2, "nobody hears the edge: %.1f there, %.1f in the middle", edge, out); CHECK(edge < -22 && in < -34, "the wind is too loud: %.1f and %.1f", edge, in);
    // the bells: stand where one of them is near, then take the power of the burners
    vec3 bell{}, by = hall; f32 near = 1e9f; for (const MapLight& l : m.lights) if (l.group == 15) for (f32 y : {-6.f, 0.f}) { const vec3 q{l.pos[0], l.pos[1], l.pos[2]}, p = s.nav->nearest({q.x, y, q.z}, .4f); if (s.nav->edge(p) < 3.f || m.area(m.zone_at(p + vec3{0, 1.6f, 0}), p.y).open) continue; bool airy = false; for (const Marker& k : m.markers) airy |= k.kind == "opening" && dist_xz(k.pos, p) < 15.f; if (airy) continue; if (const f32 d = dist(p + vec3{0, 1.6f, 0}, q); d < near) { near = d; bell = q; by = p; } }
    const f32 burns = calm(by); const f32 t0 = g.now(); power_fail(s, 2); g.run(FAILING_S + 1); const f32 dies = g.tape.loud(t0 + FAILING_S - 1, g.now()); g.run(9); const f32 sunk = calm(by); power_on(s, 2, 0); g.run(9); const f32 again = calm(by); std::printf("  bells: at (%.0f, %.0f, %.0f), %.1f m from the nearest flame %.1f, the moment it sinks %.1f, without gas %.1f, back on %.1f\n", by.x, by.y, by.z, near, burns, dies, sunk, again); CHECK(near < 40, "no bell anywhere near a floor"); CHECK(burns > sunk + 1.5f, "the flame does not sink: %.1f and %.1f", burns, sunk); CHECK(std::fabs(again - burns) < 2.5f, "it does not come back: %.1f, before %.1f", again, burns);
    // a shot on my deck, the same shot through the floor, and up through the Well
    only(Bus::Weapons); auto fired = [&](vec3 from) { g.run(1.2f); return g.of([&] { g.send(shot(1, WeaponId::AssemblyRequired, false, from, {0, 0, -1})); }, .5f); }; vec3 low{}; f32 best = 1e9f; for (f32 x = -26; x < 26; x += 1) for (f32 z = -26; z < 30; z += 1) { const vec3 p = s.nav->nearest({x, -6, z}, .4f), u = s.nav->nearest({x, 0, z}, .4f); if (std::fabs(p.y + 6) > .3f || std::fabs(u.y) > .3f || dist_xz(p, {x, 0, z}) > .2f || dist_xz(u, {x, 0, z}) > .2f || !s.world.blocked(u + vec3{0, .5f, 0}, u - vec3{0, 1.5f, 0}, COL_BLOCKS_SIGHT)) continue; f32 hole = 99; for (const Marker& k : m.markers) if (k.kind == "opening") hole = std::min(hole, dist_xz(k.pos, u)); if (hole > 8 && dist_xz(u, hall) < best) { best = dist_xz(u, hall); low = p; } }
    const vec3 over{low.x, 0, low.z}, side = normalize(vec3{hall.x - over.x + .01f, 0, hall.z - over.z}); g.place(s.nav->nearest(over, .4f)); const f32 same = fired(over + side * 6.f + vec3{0, 1.4f, 0}), below = fired(low + vec3{0, 1.4f, 0}); vec3 well{0, 0, -4}; for (const Marker& k : m.markers) if (k.kind == "opening" && k.name == "well") well = k.pos; vec3 brink = hall; for (f32 r = 5; r < 14; r += .5f) { const vec3 p = s.nav->nearest(well + vec3{0, 0, r}, .4f); if (std::fabs(p.y) < .3f && dist_xz(p, well + vec3{0, 0, r}) < .3f) { brink = p; break; } } g.place(brink); const vec3 down{brink.x, -4.6f, brink.z - 2.6f}; const f32 through = fired(down);
    std::printf("  a rifle: six meters beside me %.1f, right below me %.1f, below at the Well %.1f\n", same, below, through); CHECK(same > below + 5, "the floor swallows nothing: %.1f and %.1f", same, below); CHECK(through > below + 3, "the Well lets nothing through: %.1f, the floor %.1f", through, below);
    // the friend goes over the edge, then I do
    only(Bus::Voice); g.place(hall); g.run(2.5f); const vec3 off{rim.x + 30, 1, rim.z + 30}; vec3 gone = off; for (f32 r = 1; r < 40; r += 1) { bool found = false; for (int k = 0; k < 16 && !found; k++) { const vec3 p = rim + dir_from_yaw_pitch((f32)k * TAU / 16, 0) * r; const RayHit h = s.world.ray(p + vec3{0, .5f, 0}, {0, -1, 0}, 60, COL_BLOCKS_MOVE); if (!h.hit) { gone = p; found = true; } } if (found) break; }
    const f32 before = g.tape.loud(g.now() - 1, g.now()); f32 a = g.now(); s.players[1].body.pos = gone; s.players[1].body.vel = {}; g.run(2.6f); const f32 cry = g.tape.loud(a + .4f, a + 2.4f); std::printf("  a friend falls %.0f m away: voices %.1f, a moment before %.1f\n", dist(gone, hall), cry, before); CHECK(cry > -42 && cry > before + 12, "nobody hears that a friend falls: %.1f", cry);
    only(Bus::Sfx); g.run(3); a = g.now(); { Player& p = s.players[0]; p.body.pos = gone; p.body.vel = {}; } g.run(2.2f); const f32 start = g.tape.loud(a, a + .3f), rush = g.tape.loud(a + 1.1f, a + 2.1f); std::printf("  I fall: the wind %.1f in the first moment, %.1f after a second and a half\n", start, rush); CHECK(rush > start + 8 && rush > -30 && rush < -12, "the fall sounds like %.1f, at its start %.1f", rush, start); g.run(5); g.place(hall);
    // the parcel on four legs: it says when it is about to leap, and nothing of a dog is left in it
    only(Bus::Voice); g.run(2); Enemy* f = ai_spawn(s, EnemyType::Dog, s.nav->nearest(hall + vec3{4, 0, 0}, .4f), 0, 5); CHECK(f, "no Fetcher comes"); if (f) { const int id = f->id; EState does = EState::Move; g.after = [&](Stage& q) { q.m.last.clear(); for (Enemy& e : q.m.s.enemies) if (e.active() && e.id == id) { e.hp = 9000; e.vel = {}; e.state = does; } }; g.run(1.f); a = g.now(); does = EState::Aim; g.run(.36f); const f32 beep = g.tape.loud(a, g.now()), high = band(g.tape, a, g.now(), 900, 2200) - band(g.tape, a, g.now(), 60, 400); std::printf("  the Fetcher before it leaps: %.1f, %.0f dB more between 900 and 2200 Hz than below 400\n", beep, high); CHECK(beep > -30 && high > 6, "nobody hears the two beeps: %.1f (%.1f)", beep, high); }
    for (Bus b : {Bus::Sfx, Bus::Weapons, Bus::Voice, Bus::Ambience, Bus::Ui}) audio_bus_gain(b, 1); g.report("aloft");
}
static void listen() {
    static const struct { EnemyType who; f32 speed, len; const char* name; } WHO[] = {{EnemyType::Looter, 3.2f, .75f, "light"}, {EnemyType::COUNT, 0, .80f, "you"}, {EnemyType::Heavy, 2.6f, 1.05f, "heavy"}, {EnemyType::Juggernaut, 1.9f, 1.35f, "jug"}, {EnemyType::Dog, 6.f, .70f, "dog"}, {EnemyType::RoboDog, 4.6f, .75f, "robo"}, {EnemyType::Assault, 4.4f, 1.8f, "soldier"}};
    Still g(plaza()); g.alone(); Sim& s = g.m.s; s.wave.number = 12; g.run(1); if (!s.nav || s.nav->storeys.size() < 2 || s.ladders.empty()) { std::printf("  no second level in this map\n"); return; }
    std::string rows; auto keep = [&](f32 a, f32 b, const std::string& name) { rows += strf("%.3f %.3f %s\n", a, b, name.c_str()); std::printf("  %6.2f .. %6.2f  %-22s loudness %6.1f\n", a, b, name.c_str(), g.tape.loud(a, b)); };
    int id = 0; vec3 there; g.each = [&, base = g.each](Stage& q) { if (base) base(q); q.m.s.players[0].health = 100; for (Enemy& e : q.m.s.enemies) if (e.active() && e.id != id) e = {}; };
    g.after = [&](Stage& q) { q.m.last.clear(); for (DoorState& d : q.m.s.doors) { d.open = 0; d.want_open = false; } for (Enemy& e : q.m.s.enemies) if (e.active() && e.id == id) { e.pos = there; e.hp = 9000; e.state = EState::Move; } };
    auto pass = [&](int k, vec3 a, vec3 b, bool stairs, f32 len, const std::string& name) {
        there = a; Enemy* h = ai_spawn(s, WHO[k].who, a, 0, 12); if (!h) return; id = h->id; const f32 all = dist(a, b), t0 = g.now(); f32 at = 0; int back = 1;
        for (f32 t = 0; t < len + .9f; t += TICK) { at += WHO[k].speed * TICK * (f32)back; if (at > all || at < 0) { back = -back; at = clampf(at, 0, all); } there = lerp(a, b, at / all); if (stairs) { const RayHit r = s.world.ray(there + vec3{0, .5f, 0}, {0, -1, 0}, 6, COL_BLOCKS_MOVE); if (r.hit) there.y = r.pos.y; } g.tick(); }
        id = 0; g.run(.8f); keep(t0 + .35f, t0 + .35f + len, name); };
    const std::vector<Way> all = ways(s); auto floor_of = [&](const char* n) -> const Way& { for (const Way& w : all) if (std::string(w.name) == n) return w; return all[0]; };
    for (const char* n : {"grating", "tear plate", "stairs", "tiles", "plywood"}) {
        const Way& w = floor_of(n); const bool stairs = std::string(n) == "stairs"; const vec3 way = normalize(vec3{w.b.x - w.a.x, 0, w.b.z - w.a.z});
        for (int k = 0; k < 6; k++) {
            const std::string name = std::string(n == std::string("tear plate") ? "plate" : n) + "_" + WHO[k].name; if (k != 1) { g.yaw = 0; g.place(s.nav->nearest(w.beside, .3f)); pass(k, w.b, w.a, stairs, WHO[k].len, name); continue; }
            g.yaw = yaw_from_dir(way); g.place(w.a); auto feet = g.after; g.after = nullptr; g.m.cmd[0].move_y = 1; const f32 t0 = g.now(); g.run(.45f + WHO[k].len + .1f); g.m.cmd[0].move_y = 0; g.run(.8f); g.after = feet; keep(t0 + .45f, t0 + .45f + WHO[k].len, name); g.yaw = 0;
        }
    }
    const Way& grate = floor_of("grating"); g.place(s.nav->nearest(grate.below, .4f)); pass(6, grate.a, grate.b, false, 1.8f, "over_soldier"); pass(2, grate.a, grate.b, false, 2.2f, "over_heavy"); pass(3, grate.a + vec3{0, 0, 2.5f}, grate.b, false, 2.4f, "over_jug"); pass(4, grate.a, grate.b, false, 1.4f, "over_dog"); const Way& rug = floor_of("tiles"); g.place(s.nav->nearest(rug.below, .4f)); pass(6, rug.a, rug.b, false, 1.8f, "over_office");
    {   // up the ladder and down again
        const Ladder q = s.ladders[1 % s.ladders.size()]; const vec3 foot = q.foot - dir_from_yaw_pitch(q.yaw, 0) * .95f; g.after = nullptr; g.yaw = q.yaw; g.place(foot); g.run(.6f); PlayerCmd& c = g.m.cmd[0]; const Player& p = s.players[0]; auto until = [&](bool climbs, f32 most) { const f32 a = g.now(); while (g.now() - a < most && (p.stance == Stance::Climb) != climbs) g.tick(); return g.now(); };
        c.move_y = 1; until(true, 2); const f32 top = until(false, 6); g.run(.5f); c.move_y = 0; g.run(.9f); keep(top - 1.9f, top + .75f, "ladder_up"); c.move_y = -1; until(true, 2); g.run(.46f); c.move_y = 0; c.down |= BTN_CROUCH; const f32 slides = g.now(), down = until(false, 5); c.down &= ~(u32)BTN_CROUCH; g.run(1.2f); keep(slides - .12f, down + .75f, "ladder_down"); g.yaw = 0;
    }
    g.after = [&](Stage& q) { q.m.last.clear(); for (Enemy& e : q.m.s.enemies) e = {}; }; const vec3 deck{0, 3.2f, 19}, low = s.nav->nearest(vec3{3.4f, 0, 18.5f}, .4f); auto deck_shot = [&](WeaponId w) { g.send({Ev::PlayerShot, 1, (i16)w, 0, deck + vec3{0, 1.45f, 0}, {0, 0, -1}, 1.f}); };
    g.place(deck + vec3{0, 0, 2.5f}); g.run(.5f); audio_bus_gain(Bus::Weapons, 0); f32 a = g.now(); for (const WeaponId w : {WeaponId::StockingStuffer, WeaponId::AssemblyRequired, WeaponId::Doorbuster}) { deck_shot(w); g.run(.75f); } g.run(.8f); keep(a + .35f, a + 2.85f, "cases"); audio_bus_gain(Bus::Weapons, 1);
    a = g.now(); { for (Pickup& q : s.pickups) q = {}; Pickup& q = s.pickups[7]; q.kind = PickupKind::Gun; q.id = 990; q.gun.id = WeaponId::AssemblyRequired; q.gun.attach = ATT_FOUND; q.gun.mag = 9; q.ttl = 9; q.pos = deck + vec3{0, .02f, 0}; } g.run(1.6f); keep(a + .2f, a + 1.3f, "gun"); for (Pickup& q : s.pickups) q = {};
    a = g.now(); for (const auto& [v, wait] : {std::pair{5.f, .38f}, std::pair{2.6f, .24f}, std::pair{1.3f, 1.f}}) { g.send({Ev::Bounce, 1, (i16)ProjKind::Frag, (u32)Surface::Grate, deck + vec3{0, .05f, 0}, {0, 1, 0}, v}); g.run(wait); } keep(a - .04f, a + 1.25f, "frag");
    g.run(.5f); a = g.now(); g.send({Ev::ClaymoreArm, 0, -1, 0, deck + vec3{0, .05f, 0}}); g.run(1.6f); keep(a - .04f, a + 1.1f, "claymore"); a = g.now(); g.send({Ev::Land, 1, 0, (u32)Surface::Grate, deck, {}, 6.f}); g.run(1.4f); keep(a - .04f, a + .95f, "land"); a = g.now(); g.send({Ev::Kill, 1, 77, (u32)EnemyType::Assault, deck + vec3{0, .8f, 0}, {0, 0, 1}}); g.run(2.f); keep(a + .3f, a + 1.45f, "body");
    g.place(low); g.run(7); const vec3 from = s.players[0].eye_pos(); int n = 0; a = g.now(); for (int i = 0; i < 400 && n < 3; i++) { const vec3 d = normalize(vec3{-.7f + .0035f * (f32)i, 3.2f, 16.5f + .01f * (f32)i} - from); const SimEvent e{Ev::PlayerShot, 0, (i16)WeaponId::StockingStuffer, (u32)ATT_SUPPRESSOR, from + d * .55f, d, 8.5f}; Barred b; if (!grate_struck(s, e, b)) continue; g.send(e); g.run(.55f); n++; } g.run(.5f); keep(a - .04f, a + 1.95f, "ping");
    a = g.now(); g.send({Ev::Kill, 1, 77, (u32)EnemyType::Assault, vec3{low.x - 2.8f, 3.2f + .8f, low.z}, {0, 0, 1}}); g.run(7); keep(a, a + 6.5f, "blood"); g.place(s.nav->nearest(vec3{3.4f, 0, 6}, .4f)); g.run(1); a = g.now(); g.send({Ev::Explosion, -1, 0, (u32)Boom::Frag, vec3{0, 3.5f, 18}, {0, 0, 1}, BLASTS[(int)Boom::Frag].radius}); g.run(5); keep(a - .04f, a + 3.4f, "ring");
    if (out_dir()) file_write(std::string(out_dir()) + "/listen.rows", rows.data(), rows.size()); g.report("listen");
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); setenv("BF_ALL_GUNS", "1", 1); /* also what this version does not show yet */ log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); audio_init(false);
    const struct { const char* name; std::function<void()> play; bool usual; } SCENES[] = {
        {"guns", guns_apart, true}, {"hits", hits, true}, {"silencer", silencer, true}, {"blackout", blackout, true}, {"helicopter", helicopter, true}, {"doors", doors, true}, {"panels", panels, true}, {"lot", lot, true}, {"hands", hands, true}, {"newguns", newguns, true}, {"whose", whose, true}, {"knife", knife, true}, {"foes", foes, true}, {"maniac", maniac, true}, {"upstairs", upstairs, true}, {"ladder", ladder, true}, {"grates", grates, true}, {"aloft", aloft, true}, {"listen", listen, false}, {"dying", dying, true}, {"torch", torch, true}, {"gunheli", gunheli, true}, {"gunship", gunship, true}, {"blasts", blasts, true}, {"tank", tank, true}, {"sentry", sentry, true}, {"machines", machines, true}, {"guest", guest, true}, {"menu", menu, true},
        {"wave1", [] { wave(1, 45, "wave1", WeaponId::StockingStuffer); }, false}, {"wave3", [] { wave(3, 50, "wave3"); }, false}, {"wave7", [] { wave(7, 60, "wave7"); }, false}, {"wave8", [] { wave(8, 60, "wave8"); }, true}, {"wave10", [] { wave(10, 70, "wave10", WeaponId::BulkBuy); }, true}, {"wave19", [] { wave(19, 60, "wave19"); }, true},
    };
    for (const auto& q : SCENES) { bool on = argc < 2 && q.usual; for (int i = 1; i < argc; i++) on |= std::string(argv[i]) == q.name; if (on) { std::printf("%s\n", q.name); q.play(); } }
    audio_shutdown(); std::printf(g_fail ? "%d of %d checks failed\n" : "client audio ok (%d failed of %d checks)\n", g_fail, g_checks); return g_fail ? 1 : 0;
}
