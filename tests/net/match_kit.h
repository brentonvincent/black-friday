// A whole match on several machines inside one process and in virtual time: the host, up to three guests, and between them the real encrypted link on
// lines that lose and delay. Every machine has its own clock. After each tick of a guest its picture is compared with what the host had at that moment.
#pragma once
#include "../test_game_sim_kit.h"
#include "client/bot.cpp"                                   // the scripted player of the game itself; it only knows game/sim.h
#include "game/replication_rows.h"
#include "net/link.h"
#include <malloc.h>
#include <queue>
using namespace bf::rep;

struct Wire { const char* name = "good"; f64 loss = 0, delay = .02, jitter = .002; bool relay = false; };
struct Cable {
    struct Packet { f64 at; u64 order; std::vector<u8> d; bool operator<(const Packet& o) const { return at != o.at ? at > o.at : order > o.order; } };
    net::Link host, guest; std::priority_queue<Packet> to_host, to_guest; Rng r; Wire line; u64 order = 0, down = 0, up = 0; bool cut = false;
    Cable(u64 seed, const Wire& l, f64 now) : r(seed), line(l) {
        net::Key sa{}, sb{}, pa, pb, psk{}; for (u8& x : sa) x = (u8)r.next(); for (u8& x : sb) x = (u8)r.next(); net::x25519_public(pa.data(), sa.data()); net::x25519_public(pb.data(), sb.data());
        net::LinkKeys ka, kb; BF_ASSERT(net::link_keys(true, psk, sa, pa, pb, 1, 2, ka) && net::link_keys(false, psk, sb, pb, pa, 1, 2, kb)); host.start(ka, now); guest.start(kb, now); if (l.relay) { host.set_pace(12000, .1f); guest.set_pace(12000, .1f); }
    }
    void say(int number, size_t bytes) { std::vector<u8> d(std::max<size_t>(bytes, 5), 0x55); d[0] = 0; std::memcpy(&d[1], &number, 4); host.talk(d.data(), d.size()); }      // a piece of a voice for this guest, beside the match
    void step(f64 now) {
        u8 b[net::PACKET_MAX]; size_t n; auto carry = [&](std::priority_queue<Packet>& q) { if (!cut && !r.chance((f32)line.loss)) q.push({now + line.delay + std::fabs(r.signed1()) * line.jitter, order++, std::vector<u8>(b, b + n)}); };
        while (!to_host.empty() && to_host.top().at <= now) { host.take(now, to_host.top().d.data(), to_host.top().d.size()); to_host.pop(); } while (!to_guest.empty() && to_guest.top().at <= now) { guest.take(now, to_guest.top().d.data(), to_guest.top().d.size()); to_guest.pop(); }
        while ((n = host.build(now, b))) { down += n + 28; carry(to_guest); } while ((n = guest.build(now, b))) { up += n + 28; carry(to_host); }
    }
};
static constexpr f64 HITCH = .2;                            // after a hang a machine makes up for this much, and lets the rest be: the same as in session_frame()
struct Stat { f64 sum = 0; f32 most = 0; u64 n = 0; void add(f32 v) { sum += v; most = std::max(most, v); n++; } f64 mean() const { return sum / (f64)std::max<u64>(1, n); } };
struct Pose { u32 stamp = 0; vec3 pos; f32 yaw = 0, eye = 0; u8 spawn = 0; };

struct Party; struct Seat {                                 // a guest's machine
    Sim m; RepClient rep; Cable wire; Bot bot; PlayerCmd cmd; std::function<void(Seat&)> script; f64 acc, offset, drift, clock = 0; int slot; u64 install; std::string name; u32 stall = 0; bool shops = true; std::vector<std::pair<f64, int>> voices;                          // stall: ticks for which this machine hangs. Its network goes on, that is another thread. voices: what the host said with Cable::say(), when it came in and which one it was
   
    std::vector<Pose> mine = std::vector<Pose>(256); std::map<int, int> seen, due; std::vector<SimEvent> last; u16 was_id[MAX_ENEMIES] = {}; vec3 was[MAX_ENEMIES], my_last; bool had_me = false, spawned = false; f64 joined; u64 ticks = 0, missing = 0, phantom = 0, wrong_state = 0, looked = 0, jerks = 0, ran_dry = 0; Stat enemy_off, enemy_turn, mate_off, me_off, me_turn, behind; f64 ms = 0;
    Seat(u64 seed, const Wire& l, f64 now, int s, u64 id) : wire(seed, l, now), slot(s), install(id), name(strf("Guest %d", s)), joined(now) { Rng r(seed + 77); acc = r.f01() * TICK; offset = r.range(-5000, 5000); drift = r.range(-6e-5f, 6e-5f); bot.rng = Rng(seed + 5); bot.mode = Bot::Fight; }
    Player& me() { return m.players[slot]; }
    void press(u32 b) { cmd.pressed |= b; cmd.down |= b; } void look_at(vec3 at) { const vec3 d = at - me().eye_pos(); cmd.yaw = yaw_from_dir(d); cmd.pitch = pitch_from_dir(d); }
    int events(Ev t) const { int n = 0; for (auto& e : last) n += e.type == t; return n; } const SimEvent* find(Ev t) const { for (auto& e : last) if (e.type == t) return &e; return nullptr; }
    void tick(Party& t); void compare(Party& t);
};
struct Party {
    const MapData& map; Sim s; RepHost rep; Bot bot; PlayerCmd cmd; std::function<void(Party&)> script; f64 now = 100; std::array<std::unique_ptr<Seat>, SIM_PLAYERS> seat; std::vector<WorldState> past = std::vector<WorldState>(256); std::vector<SimEvent> last; u64 seeds, ticks = 0; f64 ms = 0, acc = 0; u32 stall = 0; std::map<int, int> count; bool shops = true, busy = true;            // stall: ticks for which this machine hangs
    Party(const MapData& mp, u64 seed) : map(mp), seeds(seed * 1000) {
        log_set_level(LogLevel::Warn); sim_init(s, map, seed, true); sim_add_player(s, "The host", 0); rep.begin(); bot.mode = Bot::Fight; bot.rng = Rng(seed);
        rep.send = [this](int to, int slot, const std::vector<u8>& d) { if (!seat[(size_t)to]) return; const bool ok = seat[(size_t)to]->wire.host.queue(slot == REP_RELIABLE ? NetChannel::Reliable : NetChannel::Unreliable, d.data(), d.size(), std::max(slot, -1)); CHECK(ok, "the link refused %zu bytes", d.size()); };
    }
    Seat& join(const Wire& l, u64 install = 0, int slot = -1) {
        if (slot < 0) for (slot = 1; seat[(size_t)slot]; slot++) {}
        ++seeds; seat[(size_t)slot] = std::make_unique<Seat>(seeds, l, now, slot, install ? install : seeds); Seat& q = *seat[(size_t)slot]; Cable* w = &q.wire;
        q.rep.send = [w](int, int how, const std::vector<u8>& d) { const bool ok = w->guest.queue(how == REP_RELIABLE ? NetChannel::Reliable : NetChannel::Unreliable, d.data(), d.size(), std::max(how, -1)); CHECK(ok, "the link refused %zu bytes from a guest", d.size()); };
        rep.join(s, slot, q.name, q.install, l.relay); return q;
    }
    void leave(int slot) { rep.leave(s, slot); seat[(size_t)slot].reset(); }
    void step() {
        for (int i = 0; i < 4; i++) { now += TICK / 4; for (auto& q : seat) if (q) q->wire.step(now); }
        last.clear(); acc += TICK; if (stall) stall--; else { std::vector<SimEvent> all; acc = std::min(acc, HITCH); while (acc >= TICK - 1e-9) { acc -= TICK; host_tick(); all.insert(all.end(), last.begin(), last.end()); } last.swap(all); }
        for (auto& q : seat) if (q) { q->acc += TICK * (1 + q->drift); if (q->stall) { q->stall--; continue; } q->acc = std::min(q->acc, HITCH + TICK); while (q->acc >= TICK) { q->acc -= TICK; q->tick(*this); } }
    }
    void host_tick() {
        for (auto& q : seat) if (q) { for (auto& m : q->wire.host.inbox) CHECK(rep.take(s, q->slot, m.data.data(), m.data.size(), m.at), "the host did not understand a message of type %d", m.data.empty() ? -1 : m.data[0] & 7); q->wire.host.inbox.clear(); }
        if (script) script(*this); else if (busy && s.wave.phase != Phase::Lobby) { cmd = bot_think(bot, s, 0, TICK); if (shops) for (const Request& r : bot.wants) rep.request(s, 0, r); bot.wants.clear(); } else cmd = still(cmd);
        const f64 t0 = cpu_ms(); rep.tick(s, 0, cmd, now); ms += cpu_ms() - t0; ticks++; cmd.pressed = 0; world_pack(s, -1, nullptr, past[s.tick & 255]); last.swap(s.events); s.events.clear();
        for (const SimEvent& e : last) { count[(int)e.type]++; for (auto& q : seat) if (q && rep.ready(q->slot) && !((e.type == Ev::Money || e.type == Ev::Denied || e.type == Ev::PlayerSpawn) && (e.type == Ev::PlayerSpawn ? e.a == q->slot : e.a != q->slot))) q->due[(int)e.type]++; }
        for (auto& q : seat) if (q && rep.ready(q->slot) && s.players[q->slot].alive()) if (const f64 v = rep.clock(q->slot).view * 60.; v > 1) {                    // where the host has him now, and where he says he was at that moment
            const u32 a = (u32)v; const Pose &x = q->mine[a & 255], &y = q->mine[(a + 1) & 255]; const Player& p = s.players[q->slot]; if (x.stamp == a && y.stamp == a + 1 && x.spawn == p.spawn_seq && y.spawn == p.spawn_seq) { const f32 k = (f32)(v - a); q->me_off.add(dist(p.body.pos, lerp(x.pos, y.pos, k))); q->me_turn.add(std::fabs(wrap_pi(p.yaw - (x.yaw + wrap_pi(y.yaw - x.yaw) * k)))); }
        }
    }
    static PlayerCmd still(PlayerCmd c) { PlayerCmd q; q.yaw = c.yaw; q.pitch = c.pitch; return q; }
    void run(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) step(); }
    template <class F> bool until(F&& done, f32 limit) { for (int i = (int)(limit / TICK); i > 0; i--) { if (done()) return true; step(); } return done(); }
    int agree(const char* when, bool quiet = false); std::vector<std::string> differences(bool quiet);
};
inline void Seat::tick(Party& t) {
    std::erase_if(wire.guest.inbox, [&](const net::Message& q) { if (q.data.size() < 5 || q.data[0] & 7) return false; int no; std::memcpy(&no, &q.data[1], 4); voices.push_back({q.at, no}); return true; });
    clock = t.now * (1 + drift) + offset; for (auto& q : wire.guest.inbox) CHECK(rep.take(m, t.map, q.data.data(), q.data.size(), q.at * (1 + drift) + offset), "a guest did not understand a message of type %d", q.data.empty() ? -1 : q.data[0] & 7); wire.guest.inbox.clear();
    if (!rep.ready()) return;
    if (!m.nav) m.nav = t.s.nav;                            // only for the scripted player, who has to find his way
    if (script) script(*this); else if (t.busy && m.wave.phase != Phase::Lobby) { cmd = bot_think(bot, m, slot, TICK); if (shops) for (const Request& r : bot.wants) rep.request(r); bot.wants.clear(); } else cmd = Party::still(cmd);
    const f64 t0 = cpu_ms(); rep.tick(m, cmd, clock); ms += cpu_ms() - t0; ticks++; cmd.pressed = 0; last.swap(m.events); m.events.clear(); for (const SimEvent& e : last) seen[(int)e.type]++;
    const Player& p = me(); mine[(m.tick - 1) & 255] = {m.tick - 1, p.body.pos, p.yaw, p.eye, p.spawn_seq}; const int put = events(Ev::PlayerSpawn); if (p.active) { if (had_me && !put) CHECK(dist(p.body.pos, my_last) < .45f, "%s jumped %.2f m", name.c_str(), dist(p.body.pos, my_last)); my_last = p.body.pos; had_me = true; }
    compare(t);
}
inline void Seat::compare(Party& t) {
    const f64 v = rep.view_tick(); if (v < 2) return;
    const u32 at = (u32)v; const f32 k = (f32)(v - at); behind.add((f32)(t.s.tick - v) * TICK); ran_dry += v > rep.received().latest()->tick;
    const WorldState &a = t.past[at & 255], &b = t.past[(at + 1) & 255], &z = t.past[(at - 16) & 255]; if (at < 20 || a.v.empty() || b.v.empty() || z.v.empty() || a.tick != at || b.tick != at + 1 || z.tick != at - 16) { std::fill(std::begin(was_id), std::end(was_id), (u16)0); return; }
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const i32 *x = a.row(RK_ENEMY, i), *y = b.row(RK_ENEMY, i), *o = z.row(RK_ENEMY, i); const Enemy& e = m.enemies[i]; const bool there = x[E_STATE] && y[E_STATE] && x[E_ID] == y[E_ID];
        if (there) looked++;
        if (there && e.active() && e.id == (u16)x[E_ID]) {
            const vec3 p = lerp(vec3{(f32)x[E_X], (f32)x[E_Y], (f32)x[E_Z]} / POS, vec3{(f32)y[E_X], (f32)y[E_Y], (f32)y[E_Z]} / POS, k); if (e.alive()) { enemy_off.add(dist(e.pos, p)); enemy_turn.add(std::fabs(wrap_pi(e.aim_yaw - unturn(x[E_AIM], 11)))); }
            if (e.state != (EState)x[E_STATE] && e.alive()) { bool near = false; for (u32 q = at - 8; q <= at + 1; q++) near |= t.past[q & 255].row(RK_ENEMY, i)[E_STATE] == (i32)e.state; wrong_state += !near; }
        } else if (there && o[E_STATE] && o[E_ID] == x[E_ID] && x[E_STATE] != (i32)EState::Dead) missing++;
        else if (e.active() && !(x[E_STATE] && (u16)x[E_ID] == e.id) && !(o[E_STATE] && (u16)o[E_ID] == e.id)) phantom++;
        if (e.alive()) { if (was_id[i] == e.id && dist(was[i], e.pos) > .30f) jerks++; was_id[i] = e.id; was[i] = e.pos; } else was_id[i] = 0;
    }
    for (int i = 0; i < SIM_PLAYERS; i++) if (i != slot) if (const i32 *x = a.row(RK_PLAYER, i), *y = b.row(RK_PLAYER, i); x[P_ACTIVE] && y[P_ACTIVE] && m.players[i].active) {
        const vec3 p = vec3{(f32)x[P_X], (f32)x[P_Y], (f32)x[P_Z]} / POS, q = vec3{(f32)y[P_X], (f32)y[P_Y], (f32)y[P_Z]} / POS; if (dist(p, q) < .5f && z.row(RK_PLAYER, i)[P_ACTIVE]) mate_off.add(dist(m.players[i].body.pos, lerp(p, q, k)));
    }
}
// Does everybody have the same numbers? Asked when nobody has touched anything for a moment.
inline std::vector<std::string> Party::differences(bool quiet) {
    std::vector<std::string> bad; auto differ = [&](const Seat& q, const char* what, f64 host, f64 guest) { bad.push_back(strf("%s: %s is %g on the host and %g here", q.name.c_str(), what, host, guest)); };
    for (auto& up : seat) if (up && up->rep.ready() && rep.ready(up->slot)) {
        const Seat& q = *up; const Sim& m = q.m; auto same = [&](const char* what, f64 a, f64 b, f64 by = 0) { if (std::fabs(a - b) > by) differ(q, what, a, b); };
        for (int i = 0; i < SIM_PLAYERS; i++) {
            const Player &a = s.players[i], &b = m.players[i]; same("player in the match", a.active, b.active); if (!a.active || !b.active) continue;
            same("name", std::strcmp(a.name, b.name), 0); same("money", a.money, b.money); same("earned", a.earned, b.earned); same("kills", a.kills, b.kills); same("headshots", a.headshots, b.headshots); same("downs", a.downs, b.downs); same("revives", a.revives, b.revives); same("frags", a.frags, b.frags); same("claymores", a.claymores, b.claymores); same("medkits", a.medkits, b.medkits); same("second wind", a.second_wind, b.second_wind);
            same("health", a.health, b.health, a.since_hurt > REGEN_WAIT_S && a.health < PLAYER_HP ? 7. : 2.6);      /* while it comes back it is half a second further on the host */ same("plates", a.plate_hp, b.plate_hp, .51); same("stance", (int)a.stance, (int)b.stance); same("call-in 1", (int)a.callins[0], (int)b.callins[0]); same("call-in 2", (int)a.callins[1], (int)b.callins[1]); same("cart", a.cart, b.cart);
            for (int k = 0; k < 2; k++) { same("gun", (int)a.weapons[k].id, (int)b.weapons[k].id); same("tier", a.weapons[k].tier, b.weapons[k].tier); same("parts", a.weapons[k].attach, b.weapons[k].attach); same("magazine", a.weapons[k].mag, b.weapons[k].mag); same("reserve", a.weapons[k].reserve, b.weapons[k].reserve); } same("slot in hand", a.cur, b.cur);
            if (length(a.body.vel) < .05f && length(b.body.vel) < .05f) same("place", dist(a.body.pos, b.body.pos), 0, .05);            // somebody may just be pushed aside
        }
        const WaveState &a = s.wave, &b = m.wave; same("phase", (int)a.phase, (int)b.phase); same("wave", a.number, b.number); same("total", a.total, b.total);
        const u32 at = (u32)q.rep.view_tick(); const WorldState& then = past[at & 255]; const bool known = then.tick == at && !then.v.empty();              // in a fight these change at any time, and a guest shows the match a moment late: ask for what the host had at the moment on the guest's screen
        same("killed", known ? then.row(RK_WORLD, 0)[W_KILLED] : a.killed, b.killed); same("alive", known ? then.row(RK_WORLD, 0)[W_ALIVE] : a.alive, b.alive); same("time left", a.timer, b.timer, .6);
        for (int i = 0; i < CIRCUITS; i++) same("circuit", (int)s.circuits[i].state, (int)m.circuits[i].state);
        if (s.wave.phase != Phase::Lobby) for (int i = 0; i < s.door_count; i++) { same("door", s.doors[i].want_open, m.doors[i].want_open); same("door leaf", s.doors[i].open, m.doors[i].open, .7); }
        for (int i = 0; i < MAX_CARTS; i++) { same("cart there", s.carts[i].active, m.carts[i].active); if (s.carts[i].active && length(s.carts[i].body.vel) < .05f) same("cart place", dist(s.carts[i].body.pos, m.carts[i].body.pos), 0, .08); }
        for (int i = 0; i < MAX_PICKUPS; i++) { if (known && then.row(RK_PICKUP, i)[K_KIND] == (i32)m.pickups[i].kind && s.pickups[i].kind != m.pickups[i].kind) continue; same("pickup", (int)s.pickups[i].kind, (int)m.pickups[i].kind); if (s.pickups[i].kind != PickupKind::None) same("pickup place", dist(s.pickups[i].pos, m.pickups[i].pos), 0, .05); }
        for (int i = 0; i < MAX_PLACED; i++) same("claymore", s.placed[i].active, m.placed[i].active);
        for (size_t i = 0; i < std::min(s.interacts.size(), m.interacts.size()); i++) same("shop open", s.interacts[i].available, m.interacts[i].available);
        for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy &a = s.enemies[i], &b = m.enemies[i]; if (!a.active() && b.state == EState::Dead) continue; if (s.wave.phase == Phase::Fight) continue; same("enemy", a.id * a.active(), b.id * b.active()); if (a.active() && length(a.vel) < .05f) same("enemy place", dist(s.enemies[i].pos, m.enemies[i].pos), 0, .06); }
        same("damaged states", q.rep.received().broken, 0); same("nonsense", q.rep.nonsense + rep.nonsense, 0); if (quiet) for (const auto& [type, n] : q.due) { SimEvent e; e.type = (Ev)type; const auto at = q.seen.find(type); const int got = at == q.seen.end() ? 0 : at->second; if (event_matters(e) && e.type != Ev::PlayerSpawn && got != n) bad.push_back(strf("%s: event %d happened %d times, shown %d times", q.name.c_str(), type, n, got)); }
    }
    return bad;
}
// The guest is a tenth of a second behind: what has just happened is not here yet. Only what is still different a moment later is wrong.
inline int Party::agree(const char* when, bool quiet) {
    std::vector<std::string> bad = differences(quiet); if (bad.empty()) return 0;
    run(.45f); const std::vector<std::string> later = differences(quiet); int n = 0; for (const std::string& d : later) { const std::string what = d.substr(0, d.find(" is ")); bool before = false; for (const std::string& q : bad) before |= q.substr(0, q.find(" is ")) == what; if (before) { n++; CHECK(false, "%s, %s", when, d.c_str()); } }
    return n;
}
