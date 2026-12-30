// Rooms, through session.h exactly as the program uses it: real processes on this PC, each with its own network thread, sockets and player. Every evening below has a private network
// that nobody else can hear, so all of them run side by side.
//   test_session_rooms              all fifteen evenings (about forty seconds, nearly all of it waiting)
//   test_session_rooms friends      one of them
//   BF_TALK=1 test_session_rooms friends 2> log       with everything the network says
#include "test_game_sim_kit.h"
#include "client/bot.cpp"
#include "game/replication.h"
#include "session/session.h"
#include <cmath>
#include <csignal>
#include <fcntl.h>
#include <filesystem>
#include <net/if.h>
#include <poll.h>
#include <sched.h>
#include <set>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

// ================================================================ solo ================================================================
// The solo loop as it was before anybody could join. Whatever the session has learned since then, somebody who plays alone must get exactly this.
namespace before {
struct Game { Sim sim; int me = 0; bool in_match = false; f32 accumulator = 0, alpha = 1; u32 pressed = 0; };
static void tick(Game& s, const PlayerCmd& cmd) {
    Sim& w = s.sim; player_tick(w, s.me, cmd, TICK); std::vector<HitClaim> claims; claims.swap(w.claims); sim_apply_claims(w, claims);
    std::vector<OutRequest> asked; asked.swap(sim_outbox(w)); for (const OutRequest& o : asked) sim_request(w, o.pid, o.r);
    sim_tick(w, TICK);
}
static void frame(Game& s, const PlayerCmd& cmd, f32 dt, std::vector<SimEvent>& events) {
    auto collect = [&] { events.insert(events.end(), s.sim.events.begin(), s.sim.events.end()); s.sim.events.clear(); };
    s.pressed |= cmd.pressed; collect(); if (!s.in_match) { s.alpha = 1; return; }
    s.accumulator = std::min(s.accumulator + dt, .2f); bool look = false; f32 yaw = 0, pitch = 0;
    while (s.accumulator >= TICK - 1e-5f) {
        s.accumulator = std::max(0.f, s.accumulator - TICK); PlayerCmd c = cmd; if (look) { c.yaw = yaw; c.pitch = pitch; } c.pressed = std::exchange(s.pressed, 0u); c.down |= c.pressed; tick(s, c);
        for (const SimEvent& e : s.sim.events) if (e.type == Ev::PlayerSpawn && e.a == s.me) { look = true; yaw = s.sim.players[s.me].yaw; pitch = s.sim.players[s.me].pitch; }
        collect();
    }
    s.alpha = sat(s.accumulator / TICK); if (s.accumulator < 1e-4f) s.alpha = 1.f;
}
}
static int things(const char* folder, const char* kind) { int n = 0; std::error_code e; for (auto& f : std::filesystem::directory_iterator(folder, e)) { char b[128] = {}; if (!*kind || (readlink(f.path().c_str(), b, sizeof b - 1) > 0 && std::strstr(b, kind))) n++; } return n; }
static void solo() {
    const int sockets = things("/proc/self/fd", "socket:"); static before::Game old; static Session now; std::vector<SimEvent> a, b; Bot bot_a, bot_b; bot_a.mode = bot_b.mode = Bot::Fight; bot_a.rng = bot_b.rng = Rng(5); Rng r(9); f64 ms_a = 0, ms_b = 0; int frames = 0, wrong = 0; size_t events = 0;
    sim_init(old.sim, arena(), 77, true); old.me = sim_add_player(old.sim, "Sam"); CHECK(session_solo(now, arena(), "Sam", 77) && now.mode == SessionMode::Solo && now.me == old.me && now.map_ready && session_here(now), "a solo game");
    for (f32 t = 0; t < 240;) {
        const f32 dt = r.f01() < .01f ? .3f : r.range(.002f, .034f); t += dt; frames++; if (frames == 50) { sim_start(old.sim); old.in_match = true; old.accumulator = 0; session_start_match(now); }
        PlayerCmd ca = old.in_match ? bot_think(bot_a, old.sim, old.me, dt) : PlayerCmd{}, cb = now.in_match ? bot_think(bot_b, now.sim, now.me, dt) : PlayerCmd{}; for (const Request& q : bot_a.wants) sim_request(old.sim, old.me, q); for (const Request& q : bot_b.wants) session_request(now, q); bot_a.wants.clear(); bot_b.wants.clear();
        a.clear(); b.clear(); f64 c0 = cpu_ms(); before::frame(old, ca, dt, a); f64 c1 = cpu_ms(); session_frame(now, cb, dt, b); f64 c2 = cpu_ms(); ms_a += c1 - c0; ms_b += c2 - c1; events += a.size();
        bool same = a.size() == b.size() && old.in_match == now.in_match && old.accumulator == now.accumulator && old.alpha == now.alpha; for (size_t i = 0; same && i < a.size(); i++) same = a[i].type == b[i].type && a[i].a == b[i].a && a[i].b == b[i].b && a[i].c == b[i].c && a[i].f == b[i].f && length(a[i].pos - b[i].pos) == 0;
        const Player &p = old.sim.players[old.me], &q = now.sim.players[now.me]; same = same && length(p.body.pos - q.body.pos) == 0 && p.yaw == q.yaw && p.pitch == q.pitch && p.health == q.health && p.money == q.money && p.kills == q.kills && p.held().id == q.held().id && p.held().mag == q.held().mag && old.sim.tick == now.sim.tick;
        for (int i = 0; same && i < MAX_ENEMIES; i++) { const Enemy &x = old.sim.enemies[i], &y = now.sim.enemies[i]; same = x.id == y.id && x.state == y.state && x.hp == y.hp && length(x.pos - y.pos) == 0; }
        CHECK(same, "after %.1f s the game is no longer the same", t); if (!same && ++wrong > 3) break;
        if (now.sim.wave.over) break;
    }
    const Player& p = now.sim.players[now.me]; CHECK(events > 200 && now.sim.wave.number >= 2, "%zu events up to wave %d are not much of a comparison", events, now.sim.wave.number);
    CHECK(net_state() == NetState::Idle && things("/proc/self/task", "") == 1 && things("/proc/self/fd", "socket:") == sockets && session_status(now).empty() && session_news(now).empty(), "somebody who plays alone has %d threads and %d sockets", things("/proc/self/task", ""), things("/proc/self/fd", "socket:") - sockets);
    std::printf("%d frames up to wave %d: %zu events, every place, hit and dollar ($%d) as before; %.4f ms a frame, before %.4f; no socket, no thread\n", frames, now.sim.wave.number, events, p.money, ms_b / frames, ms_a / frames); session_leave(now);
}

// ================================================================ one copy of the game ================================================================
// It does what the program does in every frame, and what its parent tells it: one line in, one line out.
static std::vector<std::string> split(const std::string& s, char by) { std::vector<std::string> r(1); for (char c : s) if (c == by) r.emplace_back(); else r.back() += c; return r; }
static std::string seen_by(const Sim& s) {                  // what both sides have to agree on when nobody touches anything
    std::string o = strf("wave %d %d %d, %d doors", s.wave.number, (int)s.wave.phase, (int)s.wave.over, (int)std::count_if(s.doors, s.doors + s.door_count, [](const DoorState& d) { return d.want_open; }));
    for (const Player& p : s.players) if (p.active) o += strf("; %s $%d kills %d guns %d %d stance %d", p.name, p.money, p.kills, (int)p.weapons[0].id, (int)p.weapons[1].id, (int)p.stance);
    return o;
}
static int copy_of_the_game(const std::string& name, u64 install, const std::string& kind) {
    MapData map = arena(); if (kind == "other") map.hash ^= 1;                                                                // a copy with another version of the store
    NetConfig cfg; cfg.build = rep_layout(); if (kind == "old") cfg.build ^= 1;                                               // a copy that writes its messages differently: the network notices that before anybody is connected
    cfg.player_name = name; cfg.install = install; cfg.allow_internet = false; cfg.sim_latency_ms = 25; cfg.sim_jitter_ms = 3; cfg.sim_loss = .01f;
    static Session s; PlayerCmd cmd; std::vector<SimEvent> events; bool look = false; std::string in; f64 last = time_now(); int put = 0, slow = 0; f32 put_yaw = 0; fcntl(0, F_SETFL, fcntl(0, F_GETFL) | O_NONBLOCK);
    auto room = [](const std::vector<std::string>& w) { NetRoom r; r.name = w[0]; r.password = w.size() > 1 ? w[1] : ""; r.open_to_all = r.password.empty(); return r; };
    auto get = [&](const std::string& n) -> std::string {
        const int slot = n.size() > 1 && n[n.size() - 1] >= '0' && n[n.size() - 1] < '0' + SIM_PLAYERS && n[n.size() - 2] == ' ' ? n[n.size() - 1] - '0' : s.me; const std::string k = n.substr(0, n.find(' ')); const Player& p = s.sim.players[slot]; const NetPeerInfo q = net_peer(s.mode == SessionMode::Client ? 0 : slot);
        if (k == "mode") return s.mode == SessionMode::None ? "none" : s.mode == SessionMode::Host ? "host" : s.mode == SessionMode::Client ? "guest" : "solo"; else if (k == "here") return session_here(s) ? "1" : "0"; else if (k == "in_match") return s.in_match ? "1" : "0"; else if (k == "me") return strf("%d", s.me);
        else if (k == "players") return strf("%d", player_count(s.sim)); else if (k == "name") return p.name; else if (k == "money") return strf("%d", p.money); else if (k == "gun") return strf("%d", (int)p.held().id); else if (k == "stance") return strf("%d", (int)p.stance); else if (k == "connected") return p.connected ? "1" : "0"; else if (k == "wave") return strf("%d", s.sim.wave.number); else if (k == "phase") return strf("%d", (int)s.sim.wave.phase); else if (k == "over") return s.sim.wave.over ? "1" : "0"; else if (k == "votes") return strf("%d to stay, %d to go", s.sim.wave.votes_stay, s.sim.wave.votes_leave);
        else if (k == "status") return session_status(s); else if (k == "news") return session_news(s); else if (k == "error") return s.error; else if (k == "no_retry") return s.no_retry ? "1" : "0"; else if (k == "taken") return net_room_taken() ? "1" : "0"; else if (k == "room") return net_room().name; else if (k == "silent") return strf("%.1f", q.silent_s); else if (k == "all") return seen_by(s.sim);
        else if (k == "place") return strf("%.2f %.2f", p.body.pos.x, p.body.pos.z); else if (k == "yaw") return strf("%.2f", p.yaw); else if (k == "put") return strf("%d %.2f", put, put_yaw); else if (k == "slow") return strf("%d", slow); else if (k == "quiet") return strf("%d threads, %d sockets, %s", things("/proc/self/task", ""), things("/proc/self/fd", "socket:"), net_state() == NetState::Idle ? "idle" : "busy");
        if (k == "rooms") { std::string o; for (const NetRoomInfo& i : net_rooms()) o += strf("[%s by %s %d/%d wave %d%s%s%s]", i.name.c_str(), i.host.c_str(), i.players, i.places, i.wave, i.locked ? " locked" : "", i.home ? " home" : "", i.full ? " full" : ""); return o; }
        return "?";
    };
    auto answer = [&](const std::string& line) -> std::string {
        const size_t c = line.find(' '); const std::string k = line.substr(0, c), rest = c == line.npos ? "" : line.substr(c + 1); const std::vector<std::string> w = split(rest, '|'), n = split(rest, ' '); auto num = [&](size_t i) { return i < n.size() ? std::atoi(n[i].c_str()) : 0; }; auto done = [&](bool ok) { return ok ? std::string("ok") : s.error; }; Sim& m = s.sim;
        if (k == "get") return get(rest); else if (k == "host") return done(session_host(s, map, cfg, room(w), 5)); else if (k == "join") return done(session_join(s, map, cfg, room(w))); else if (k == "address") return done(session_join_address(s, map, cfg, w[0], w.size() > 1 ? w[1] : "")); else if (k == "look") { look = rest == "1"; return "ok"; } else if (k == "delay") { cfg.sim_latency_ms = (f32)num(0); return "ok"; }       // for the next room
        if (k == "pick") { for (const NetRoomInfo& i : net_rooms()) if (i.name == w[0]) return done(session_join(s, map, cfg, i.id, w.size() > 1 ? w[1] : "")); return "not in the list"; }
        if (k == "start") session_start_match(s); else if (k == "leave") session_leave(s); else if (k == "kick") session_kick(s, num(0)); else if (k == "name") { cfg.player_name = rest; session_rename(s, rest); } else if (k == "solo") return done(session_solo(s, map, name, 3));
        else if (k == "give") { Player& p = m.players[num(0)]; p.money = num(1); WeaponSlot g; g.id = (WeaponId)num(2); g.mag = 10; g.reserve = 40; give_weapon(m, num(0), g); } else if (k == "fell" || k == "gone") { m.players[num(0)].spawn_protect = 0; sim_hurt_player(m, num(0), 1e5f, {}, -1); if (k == "gone") m.players[num(0)].bleed = .02f; }
        else if (k == "won") { SimPriv& v = pv(m); v.queue.clear(); v.next = 0; v.saboteurs.clear(); v.ropes.clear(); for (Enemy& e : m.enemies) e = Enemy{}; m.wave.to_spawn = 0; } else if (k == "vote") { Request r; r.kind = Request::Ready; r.arg = num(0); session_request(s, r); }        // the button on the screen of a won shift: 1 stay, 2 leave as winners
        else if (k == "wave") { m.wave.number = num(0); m.wave.timer = 0; } else if (k == "calm") { for (Enemy& e : m.enemies) if (e.hostile()) sim_hurt_enemy(m, e, 1e6f, HIT_BODY, e.pos, {0, 0, 1}, 0, WeaponId::AssemblyRequired, 0); } else if (k == "walk") cmd.move_y = (f32)num(0); else if (k == "turn") cmd.yaw = (f32)std::atof(rest.c_str()); else return "?";
        return "ok";
    };
    for (;;) {
        char b[512]; const ssize_t got = read(0, b, sizeof b); if (got == 0) break; if (got > 0) in.append(b, (size_t)got);
        for (size_t e; (e = in.find('\n')) != in.npos;) { const std::string line = in.substr(0, e); in.erase(0, e + 1); std::string back = answer(line); std::replace(back.begin(), back.end(), '\n', ' '); std::printf("%s\n", back.c_str()); std::fflush(stdout); }
        const f64 now = time_now(); const f32 dt = (f32)(now - last); last = now; events.clear(); session_frame(s, cmd, dt, events); slow = std::max(slow, (int)((time_now() - now) * 1e3)); net_rooms_watch(look, cfg);
        for (const SimEvent& e : events) if (e.type == Ev::PlayerSpawn && e.a == s.me) { put++; put_yaw = s.sim.players[s.me].yaw; cmd.yaw = put_yaw; }        // as main.cpp: the mouse goes on from the new direction
        sleep_seconds(.005);
    }
    session_leave(s); net_shutdown(); return 0;
}

// ================================================================ the evenings ================================================================
static f64 g_began = 0;
struct Copy {
    std::string name; pid_t pid = 0; int to = -1, from = -1; std::string in;
    Copy(const std::string& n, int install, const std::string& kind = "same") : name(n) {
        int a[2], b[2]; BF_ASSERT(pipe2(a, O_CLOEXEC) == 0 && pipe2(b, O_CLOEXEC) == 0); const std::string id = strf("%d", install);
        pid = fork(); if (!pid) { prctl(PR_SET_PDEATHSIG, SIGKILL); dup2(a[0], 0); dup2(b[1], 1); execl("/proc/self/exe", "rooms", "copy", n.c_str(), id.c_str(), kind.c_str(), nullptr); _exit(9); }
        ::close(a[0]); ::close(b[1]); to = a[1]; from = b[0];
    }
    ~Copy() { quit(); }
    int quit() { if (!pid) return 0; if (to >= 0) ::close(to); int st = 0; for (int i = 0; i < 300 && waitpid(pid, &st, WNOHANG) == 0; i++) { if (i == 299) { kill(pid, SIGKILL); waitpid(pid, &st, 0); } sleep_seconds(.01); } if (from >= 0) ::close(from); to = from = -1; pid = 0; CHECK(WIFEXITED(st) && WEXITSTATUS(st) == 0, "%s did not end well (%d)", name.c_str(), st); return st; }
    void power_cut() { kill(pid, SIGKILL); waitpid(pid, nullptr, 0); pid = 0; ::close(to); ::close(from); to = from = -1; }                   // no goodbye to anybody
    std::string operator()(const std::string& line) {
        const std::string out = line + "\n"; if (write(to, out.data(), out.size()) != (ssize_t)out.size()) return "gone";
        for (;;) { if (const size_t e = in.find('\n'); e != in.npos) { const std::string r = in.substr(0, e); in.erase(0, e + 1); return r; } pollfd p{from, POLLIN, 0}; if (poll(&p, 1, 15000) <= 0) return "no answer"; char b[2048]; const ssize_t n = read(from, b, sizeof b); if (n <= 0) return "gone"; in.append(b, (size_t)n); }
    }
    std::string get(const std::string& what) { return (*this)("get " + what); }
    template <class F> bool wait(const std::string& what, F&& good, f32 seconds) { const f64 end = time_now() + seconds; for (;;) { if (good(get(what))) return true; if (time_now() > end) return false; sleep_seconds(.02); } }
    bool until(const std::string& what, const std::string& want, f32 seconds) { return wait(what, [&](const std::string& v) { return v == want; }, seconds); }
};
#define ASK(copy, line) do { const std::string r_ = copy(line); CHECK(r_ == "ok", "%s: %s -> %s", copy.name.c_str(), std::string(line).c_str(), r_.c_str()); } while (0)
#define UNTIL(copy, what, want, seconds) CHECK(copy.until(what, want, seconds), "%s: %s is \"%s\" after %g s instead of \"%s\". He reads: %s%s", copy.name.c_str(), what, copy.get(what).c_str(), (f64)(seconds), std::string(want).c_str(), copy.get("status").c_str(), copy.get("error").c_str())
static void step(const char* what) { std::printf("%5.1f s  %s\n", time_now() - g_began, what); }
static bool agree(std::vector<Copy*> all, f32 seconds = 3) { std::string a, b; for (const f64 end = time_now() + seconds; time_now() < end; sleep_seconds(.03)) { a = all[0]->get("all"); bool same = true; for (Copy* c : all) if ((b = c->get("all")) != a) { same = false; break; } if (same) return true; } std::printf("   one sees  %s\n   another   %s\n", a.c_str(), b.c_str()); return false; }
static void wire(bool up) {                                 // the line between all copies of this evening
    const int k = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0); ifreq q{}; std::memcpy(q.ifr_name, "lo", 3); BF_ASSERT(ioctl(k, SIOCGIFFLAGS, &q) == 0); if (up) q.ifr_flags |= IFF_UP | IFF_RUNNING; else q.ifr_flags &= (short)~IFF_UP; BF_ASSERT(ioctl(k, SIOCSIFFLAGS, &q) == 0); ::close(k);
}
// A network card that leads nowhere. With one, the copies call each other as PCs in the same home do. Without one a guest only tries port 27500 of this PC, and there sits whoever opened his room first.
constexpr int SKIPPED = 77;                                 // exit code: nothing went wrong, but nothing was tested either
static bool own_network() {                                 // nobody else can hear what is said in it. In there we count as root, so that "ip" may work for us
    const unsigned user = getuid(), group = getgid(); if (unshare(CLONE_NEWUSER | CLONE_NEWNET) != 0) return false;
    auto put = [](const char* file, const std::string& text) { const int f = ::open(file, O_WRONLY | O_CLOEXEC); if (f < 0) return; (void)!::write(f, text.data(), text.size()); ::close(f); };
    put("/proc/self/setgroups", "deny"); put("/proc/self/uid_map", strf("0 %u 1", user)); put("/proc/self/gid_map", strf("0 %u 1", group)); return true;
}
static bool card() { return std::system("ip link add home0 type dummy 2>&1 && ip addr add 192.168.77.2/24 dev home0 2>&1 && ip link set home0 up multicast on 2>&1") == 0; }
static void in_together(Copy& host, Copy& guest, const char* room = "Sam's store|mop-bucket-27") { ASK(host, strf("host %s", room)); ASK(guest, strf("join %s", room)); UNTIL(guest, "here", "1", 15); UNTIL(host, "players", "2", 5); }
static const std::string GUN = strf("%d", (int)WeaponId::AssemblyRequired), PISTOL = strf("%d", (int)WeaponId::StockingStuffer), LOBBY = strf("%d", (int)Phase::Lobby), PREP = strf("%d", (int)Phase::Prep), FIGHT = strf("%d", (int)Phase::Fight), DEFEAT = strf("%d", (int)Phase::Defeat), VICTORY = strf("%d", (int)Phase::Victory);

static void friends() {                                     // the evening of the brief: in, play, leave, come back, play again
    Copy sam("Sam", 1), alex("Alex", 2), kim("Kim", 3); ASK(sam, "host Sam's store|mop-bucket-27"); ASK(alex, "join  sams STORE |Mop Bucket 27"); UNTIL(alex, "here", "1", 15); UNTIL(sam, "players", "2", 5);
    CHECK(sam.get("name 1") == "Alex" && alex.get("name 0") == "Sam" && alex.get("me") == "1" && alex.get("in_match") == "0" && sam.get("news") == "\u201cAlex\u201d joined.", "the lobby: %s, %s, %s", sam.get("name 1").c_str(), alex.get("name 0").c_str(), sam.get("news").c_str()); CHECK(agree({&sam, &alex}), "the lobby looks the same"); step("name and password typed in another way: in the lobby");
    ASK(alex, "start"); sleep_seconds(.3); CHECK(sam.get("in_match") == "0", "only the host starts the match");
    ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); CHECK(alex.get("phase") == PREP && std::fabs(wrap_pi((f32)std::atof(sam.get("yaw 1").c_str()) - (f32)std::atof(alex.get("yaw 1").c_str()))) < .02f && alex.get("place 1") == sam.get("place 1"), "he stands at %s and looks at %s, the host has him at %s and %s", alex.get("place 1").c_str(), alex.get("yaw 1").c_str(), sam.get("place 1").c_str(), sam.get("yaw 1").c_str()); step("the match has begun on both PCs");
    ASK(sam, "wave 3"); UNTIL(alex, "phase", FIGHT, 6); ASK(kim, "join Sam's store|mop-bucket-27"); UNTIL(kim, "here", "1", 15); CHECK(kim.get("in_match") == "1" && kim.get("wave") == "3" && kim.get("money") == strf("%d", std::max(START_MONEY + 600, start_money(3) / 2)) && kim.get("me") == "2", "Kim comes in the third wave: wave %s, $%s", kim.get("wave").c_str(), kim.get("money").c_str());
    for (Copy* c : {&sam, &alex}) { CHECK(c->wait("news", [](const std::string& v) { return v == "\u201cKim\u201d joined."; }, 2), "%s reads: %s", c->name.c_str(), c->get("news").c_str()); } CHECK(kim.get("news").empty(), "who was there before her is no news: %s", kim.get("news").c_str()); step("a third one joins in the third wave");
    ASK(sam, strf("give 1 4321 %s", GUN.c_str())); UNTIL(alex, "money", "4321", 3); UNTIL(alex, "gun", GUN, 3); UNTIL(kim, "money 1", "4321", 3);
    ASK(alex, "leave"); CHECK(alex.get("mode") == "none" && alex.get("error").empty(), "he left"); UNTIL(sam, "players", "2", 4); CHECK(sam.get("news") == "\u201cAlex\u201d left the game.", "the host reads: %s", sam.get("news").c_str()); UNTIL(kim, "players", "2", 4); CHECK(kim.get("news") == "\u201cAlex\u201d left the game.", "Kim reads: %s", kim.get("news").c_str()); sleep_seconds(.5);
    ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "here", "1", 15); CHECK(alex.get("money") == "4321" && alex.get("gun") == GUN && alex.get("me") == "1" && alex.get("in_match") == "1", "he comes back with $%s and gun %s in place %s", alex.get("money").c_str(), alex.get("gun").c_str(), alex.get("me").c_str()); UNTIL(kim, "money 1", "4321", 3); step("Alex left and is back with his money and his gun");
    ASK(sam, "calm"); for (const char* f : {"gone 0", "gone 1", "gone 2"}) ASK(sam, f); for (Copy* c : {&sam, &alex, &kim}) UNTIL((*c), "over", "1", 12); ASK(sam, "start"); for (Copy* c : {&sam, &alex, &kim}) UNTIL((*c), "phase", PREP, 4);
    CHECK(alex.wait("money", [](const std::string& v) { return v == strf("%d", START_MONEY); }, 2) && alex.get("gun") == PISTOL && alex.get("wave") == "1" && alex.get("in_match") == "1", "the second match begins with $%s and gun %s", alex.get("money").c_str(), alex.get("gun").c_str()); CHECK(agree({&sam, &alex, &kim}), "the second match looks the same for all three"); step("all died, and a second match runs in the same room");
    for (Copy* c : {&sam, &alex, &kim}) CHECK(std::atoi(c->get("slow").c_str()) < 60, "%s: one call of session_frame took %s ms", c->name.c_str(), c->get("slow").c_str());
}
static void crash() {                                       // his PC loses power in a fight
    Copy sam("Sam", 1); auto alex = std::make_unique<Copy>("Alex", 2); in_together(sam, *alex); ASK(sam, "start"); UNTIL((*alex), "in_match", "1", 3); ASK(sam, strf("give 1 2750 %s", GUN.c_str())); UNTIL((*alex), "money", "2750", 3); UNTIL((*alex), "gun", GUN, 3); UNTIL(sam, "gun 1", GUN, 3);
    alex->power_cut(); step("Alex's PC is off without a goodbye"); alex = std::make_unique<Copy>("Alex", 2); ASK((*alex), "join Sam's store|mop-bucket-27"); UNTIL((*alex), "here", "1", 20); CHECK(alex->get("money") == "2750" && alex->get("gun") == GUN && alex->get("me") == "1", "after the crash: $%s, gun %s, place %s", alex->get("money").c_str(), alex->get("gun").c_str(), alex->get("me").c_str());
    UNTIL(sam, "players", "2", 3); CHECK(sam.get("connected 1") == "1", "the host has him back"); step("he is back in the same place with his money, while the host still held the old connection");
}
static void closed() {                                      // the host ends the game, in the match and in the lobby
    Copy sam("Sam", 1), alex("Alex", 2); in_together(sam, alex); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); ASK(sam, "leave"); UNTIL(alex, "mode", "none", 4); CHECK(alex.get("error") == "\u201cSam\u201d ended the game." && alex.get("no_retry") == "0" && alex.get("room") == "Sam's store", "Alex reads: %s", alex.get("error").c_str()); step("the host closed the game, the guest knows why at once");
    ASK(sam, "host Sam's store|mop-bucket-27"); ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "here", "1", 15); CHECK(alex.get("phase") == LOBBY && alex.get("money") == strf("%d", START_MONEY), "the room is open again, and new"); ASK(sam, "solo"); UNTIL(alex, "mode", "none", 4); step("the same again from the lobby: the host went to play alone");
    ASK(sam, "leave"); sleep_seconds(1.2); CHECK(sam.get("quiet").ends_with("idle"), "afterwards the network rests: %s", sam.get("quiet").c_str());
}
static void slow() {                                        // a line that is slow on purpose, as "tools/two.sh --delay" makes it: the goodbyes are still on their way when the game is left, and they arrive all the same
    Copy sam("Sam", 1), alex("Alex", 2); ASK(alex, "delay 300"); in_together(sam, alex); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 4); ASK(alex, "leave"); CHECK(sam.wait("news", [](const std::string& v) { return !v.empty() && v.find("joined") == v.npos; }, 5) && sam.get("news") == "\u201cAlex\u201d left the game.", "Sam reads: %s", sam.get("news").c_str()); step("a slow guest leaves, and the host reads that he left");
    ASK(sam, "leave"); ASK(alex, "delay 25"); ASK(sam, "delay 300"); in_together(sam, alex); ASK(sam, "leave"); UNTIL(alex, "mode", "none", 4); CHECK(alex.get("error") == "\u201cSam\u201d ended the game.", "Alex reads: %s", alex.get("error").c_str()); step("a slow host closes the room, and the guest reads why");
}
static void nobody() {                                      // a wrong password, and a room that is not open
    Copy sam("Sam", 1), alex("Alex", 2); CHECK(alex("join Sam's store|ab") != "ok" && !alex.get("error").empty() && alex.get("mode") == "none", "a password that is too short is refused at once: %s", alex.get("error").c_str()); ASK(sam, "host Sam's store|mop-bucket-27"); ASK(alex, "join Sam's store|mop-bucket-28"); CHECK(alex.get("mode") == "guest" && !alex.get("status").empty() && alex.get("here") == "0", "on the way");
    UNTIL(alex, "mode", "none", 50); const std::string why = alex.get("error"); CHECK(why.find("password") != why.npos && alex.get("no_retry") == "0", "Alex reads: %s", why.c_str()); CHECK(sam.get("players") == "1", "nobody came in"); step("a wrong password: nobody gets in, and he reads why"); ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "here", "1", 15); step("the right one works at once");
}
static void line() {                                        // the line is dead: first for some seconds, then for too long
    Copy sam("Sam", 1), alex("Alex", 2); in_together(sam, alex); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); ASK(sam, strf("give 1 1999 %s", GUN.c_str())); UNTIL(alex, "money", "1999", 3); wire(false); step("the line is dead");
    CHECK(alex.wait("news", [](const std::string& v) { return v == "Connection interrupted. Reconnecting..."; }, 6), "Alex reads: %s", alex.get("news").c_str()); UNTIL(sam, "connected 1", "0", 6); CHECK(sam.get("news") == "\u201cAlex\u201d is reconnecting...", "the host reads why he stands still: %s", sam.get("news").c_str()); sleep_seconds(2); wire(true); step("the line is back"); UNTIL(sam, "connected 1", "1", 15); CHECK(alex.wait("silent", [](const std::string& v) { return std::atof(v.c_str()) < 1; }, 15), "he hears the host again");
    CHECK(alex.get("mode") == "guest" && alex.get("money") == "1999" && alex.get("gun") == GUN && sam.get("players") == "2" && alex.get("news").empty() && sam.get("news").empty(), "nothing was lost: %s, $%s, \"%s\", \"%s\"", alex.get("mode").c_str(), alex.get("money").c_str(), alex.get("news").c_str(), sam.get("news").c_str()); CHECK(agree({&sam, &alex}, 5), "both see the same again"); step("repaired by itself, nothing lost");
    kill(alex.pid, SIGSTOP); step("Alex's PC hangs"); sleep_seconds(5); kill(alex.pid, SIGCONT); UNTIL(sam, "connected 1", "1", 15); CHECK(alex.get("mode") == "guest" && agree({&sam, &alex}, 6), "a PC that hung for five seconds plays on"); step("it goes on after five seconds, and so does he");
    wire(false); UNTIL(alex, "mode", "none", 40); const std::string why = alex.get("error"); CHECK(why.find("lost") != why.npos && alex.get("no_retry") == "0", "Alex reads: %s", why.c_str()); UNTIL(sam, "players", "1", 30); CHECK(sam.get("mode") == "host" && sam.get("in_match") == "1", "the host plays on alone"); wire(true); step("dead for too long: he is told, the host plays on");
    ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "here", "1", 30); CHECK(alex.get("money") == "1999" && alex.get("gun") == GUN, "and he comes back with $%s", alex.get("money").c_str()); step("he joined again and has everything");
}
static void removed() {                                     // the host throws somebody out
    Copy sam("Sam", 1), alex("Alex", 2); in_together(sam, alex); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); ASK(alex, "kick 0"); ASK(sam, "kick 1"); UNTIL(alex, "mode", "none", 4); const std::string why = alex.get("error"); CHECK(why.find("removed you") != why.npos && alex.get("no_retry") == "1", "Alex reads: %s", why.c_str()); UNTIL(sam, "players", "1", 4); CHECK(sam.get("news").find("Alex") != std::string::npos, "the host reads: %s", sam.get("news").c_str()); step("removed, and he knows it");
    if (alex("join Sam's store|mop-bucket-27") == "ok") { UNTIL(alex, "mode", "none", 60); }
    CHECK(alex.get("no_retry") == "1", "he cannot come back while the room is open: %s", alex.get("error").c_str()); CHECK(sam.get("players") == "1", "he is not in"); step("he stays out of this room");
    ASK(sam, "leave"); ASK(sam, "host Sam's store|mop-bucket-27"); ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "here", "1", 20); step("a new room, and he may come again");
}
static void open_room() {                                   // public, and found in the list
    Copy sam("Sam", 1), alex("Alex", 2); ASK(alex, "look 1"); sleep_seconds(.5); ASK(sam, "host Sam's store|"); CHECK(alex.wait("rooms", [](const std::string& v) { return v.find("[Sam's store by Sam 1/4 wave 0") != v.npos; }, 20), "the list says: %s", alex.get("rooms").c_str()); CHECK(alex.get("rooms").find("locked") == std::string::npos, "no lock: %s", alex.get("rooms").c_str()); step(("the list: " + alex.get("rooms")).c_str());
    ASK(alex, "pick Sam's store|"); UNTIL(alex, "here", "1", 15); ASK(alex, "look 0"); UNTIL(sam, "players", "2", 4); CHECK(agree({&sam, &alex}), "the lobby looks the same"); step("one click and he is in");
    Copy kim("Kim", 3); ASK(kim, "look 1"); ASK(sam, "start"); ASK(sam, "wave 4"); CHECK(kim.wait("rooms", [](const std::string& v) { return v.find("2/4 wave 4") != v.npos; }, 25), "players and wave in the list: %s", kim.get("rooms").c_str()); ASK(sam, "leave"); CHECK(kim.wait("rooms", [](const std::string& v) { return v.empty(); }, 45), "a closed room leaves the list: %s", kim.get("rooms").c_str()); step("the list follows players and wave, and forgets a closed room");
}
static void home() {                                        // a private room in the same home: seen with a lock, only the password is missing
    Copy sam("Sam", 1), alex("Alex", 2); ASK(sam, "host Sam's store|mop-bucket-27"); ASK(alex, "look 1"); CHECK(alex.wait("rooms", [](const std::string& v) { return v.find("Sam's store by Sam") != v.npos && v.find("locked") != v.npos && v.find("home") != v.npos; }, 20), "the list says: %s", alex.get("rooms").c_str()); step(("the list: " + alex.get("rooms")).c_str());
    ASK(alex, "pick Sam's store|mop bucket 27"); UNTIL(alex, "here", "1", 15); step("the password alone is enough"); ASK(alex, "leave"); const std::string at = "127.0.0.1"; ASK(alex, strf("address %s|mop-bucket-27", at.c_str())); UNTIL(alex, "here", "1", 15); step(("so is the address " + at).c_str());
}
static void won() {                                         // after ten waves everybody is asked: stay, or leave as winners. As long as one of two wants to stay the store stays open
    Copy sam("Sam", 1), alex("Alex", 2); in_together(sam, alex); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); ASK(sam, "wave 10"); UNTIL(alex, "phase", FIGHT, 6); ASK(sam, "fell 1"); UNTIL(alex, "stance", strf("%d", (int)Stance::Downed), 3);
    const int had = std::atoi(alex.get("money").c_str()); ASK(sam, "won"); for (Copy* c : {&sam, &alex}) UNTIL((*c), "phase", VICTORY, 6); UNTIL(alex, "stance", strf("%d", (int)Stance::Stand), 2); CHECK(std::atoi(alex.get("money").c_str()) > had && alex.get("over") == "0" && agree({&sam, &alex}), "Alex was down and has $%d, now stance %s and $%s", had, alex.get("stance").c_str(), alex.get("money").c_str()); step("the shift is won, and who was down is on his feet");
    ASK(alex, "vote 2"); for (Copy* c : {&sam, &alex}) UNTIL((*c), "votes", "0 to stay, 1 to go", 3); sleep_seconds(.3); CHECK(sam.get("phase") == VICTORY, "one alone does not decide"); ASK(sam, "vote 1"); for (Copy* c : {&sam, &alex}) { UNTIL((*c), "phase", PREP, 3); UNTIL((*c), "wave", "11", 1); } CHECK(agree({&sam, &alex}), "the same shift for both"); step("one wants to go, one to stay: the next shift begins for both");
    ASK(sam, "wave 20"); UNTIL(alex, "phase", FIGHT, 6); ASK(sam, "won"); for (Copy* c : {&sam, &alex}) UNTIL((*c), "phase", VICTORY, 6); ASK(sam, "vote 2"); ASK(alex, "vote 2"); for (Copy* c : {&sam, &alex}) UNTIL((*c), "over", "1", 3); CHECK(alex.get("mode") == "guest" && sam.get("mode") == "host" && alex.get("phase") == VICTORY && alex.get("wave") == "20", "they left as winners after wave %s", alex.get("wave").c_str()); step("both want to go: they have won");
    ASK(sam, "start"); for (Copy* c : {&sam, &alex}) { UNTIL((*c), "phase", PREP, 3); UNTIL((*c), "wave", "1", 1); UNTIL((*c), "over", "0", 1); } CHECK(agree({&sam, &alex}), "the next match looks the same"); step("and the next match begins in the same room");
}
static bool open(Copy& c) { return c.wait("status", [](const std::string& v) { return !v.empty() && v.find("...") == v.npos; }, 10); }
static void race() {                                        // the host presses Start in the very moment in which a friend comes in, and the friend leaves in the very moment in which the next match begins. Another moment every time
    const char* fixed = std::getenv("BF_RACE_MS"); const int ms = fixed ? std::atoi(fixed) : (int)(os_random_u64() % 900); Copy sam("Sam", 1), alex("Alex", 2); ASK(sam, "host Sam's store|mop-bucket-27"); CHECK(open(sam), "Sam reads: %s", sam.get("status").c_str());
    ASK(alex, "join Sam's store|mop-bucket-27"); sleep_seconds(ms * .001); ASK(sam, "start"); UNTIL(alex, "in_match", "1", 15); UNTIL(sam, "players", "2", 4); CHECK(alex.get("phase") == PREP && alex.get("money") == strf("%d", START_MONEY) && alex.get("players") == "2", "he is in the match: %s, $%s", alex.get("phase").c_str(), alex.get("money").c_str());
    CHECK(agree({&sam, &alex}), "both see the same"); step(strf("the host pressed Start %d ms after his friend had knocked", ms).c_str());
    ASK(sam, "gone 0"); ASK(sam, "gone 1"); UNTIL(alex, "over", "1", 15); ASK(alex, "leave"); sleep_seconds(ms * .0002); ASK(sam, "start"); UNTIL(sam, "players", "1", 5); CHECK(sam.get("phase") == PREP && sam.get("mode") == "host", "Sam plays on alone"); ASK(alex, "join Sam's store|mop-bucket-27"); UNTIL(alex, "in_match", "1", 15); UNTIL(sam, "players", "2", 4); CHECK(agree({&sam, &alex}), "both see the same again");
    step("he left while the next match began, and came back into it");
}
static void taken() {                                       // both press Host
    const bool home = card();
    Copy sam("Sam", 1), alex("Alex", 2); ASK(sam, "host Our store|mop-bucket-27"); CHECK(open(sam), "Sam reads: %s", sam.get("status").c_str()); ASK(alex, "host our STORE|mop bucket 27"); CHECK(alex.get("mode") == "host", "the lobby is there at once"); UNTIL(alex, "taken", "1", 8);
    CHECK(alex.get("mode") == "host" && !alex.get("status").empty(), "the menu can ask: %s, %s", alex.get("mode").c_str(), alex.get("status").c_str()); CHECK(sam.get("taken") == "0" && sam.get("mode") == "host", "the first one notices nothing"); step("the room is open, and the second one who opens it is told so");
    ASK(alex, "join our STORE|mop bucket 27"); UNTIL(alex, "here", "1", 15); UNTIL(sam, "players", "2", 4); step("and joins it instead");
    if (!home) { std::puts("       this system does not allow a made-up network card, so the same moment is not tried"); return; }
    ASK(alex, "leave"); ASK(sam, "leave"); sleep_seconds(1); ASK(sam, "host Our store|mop-bucket-27"); ASK(alex, "host Our store|mop-bucket-27"); std::string a, b; for (const f64 end = time_now() + 10; time_now() < end && a != "1" && b != "1"; sleep_seconds(.05)) { a = sam.get("taken"); b = alex.get("taken"); }
    sleep_seconds(1.5); a = sam.get("taken"); b = alex.get("taken"); CHECK((a == "1") != (b == "1"), "both at the same moment: one of them has the room (%s, %s)", a.c_str(), b.c_str()); Copy &first = a == "1" ? alex : sam, &other = a == "1" ? sam : alex; ASK(other, "join Our store|mop-bucket-27"); UNTIL(other, "here", "1", 15); UNTIL(first, "players", "2", 4); step(strf("both at the same moment: %s gets the room, the other one joins him", a == "1" ? "Alex" : "Sam").c_str());
}
static void names() {                                       // two people called Player, two copies that do not fit together, and a stranger whose name wants to be a message
    Copy sam("Player", 1), alex("Player", 2), old("Lee", 3, "other"); in_together(sam, alex, "Our store|mop-bucket-27"); CHECK(sam.get("name 0") == "Player" && sam.get("name 1") == "Player 2" && alex.get("name 1") == "Player 2", "%s and %s", sam.get("name 0").c_str(), alex.get("name 1").c_str()); step("two people called Player can be told apart");
    ASK(old, "join Our store|mop-bucket-27"); UNTIL(old, "mode", "none", 15); const std::string why = old.get("error"); CHECK(why.find("different version") != why.npos && old.get("no_retry") == "1", "he reads: %s", why.c_str()); CHECK(sam.wait("news", [](const std::string& v) { return v.find("different version") != v.npos; }, 3), "the host reads: %s", sam.get("news").c_str()); UNTIL(sam, "players", "2", 5); CHECK(sam.get("mode") == "host", "the host goes on"); step("another version of the store is told so, on both sides");
    Copy older("Kim", 4, "old"); if (older("join Our store|mop-bucket-27") == "ok") { UNTIL(older, "mode", "none", 15); }
    CHECK(older.get("error").find("different version") != why.npos && older.get("no_retry") == "1", "an older game reads: %s", older.get("error").c_str()); CHECK(sam.wait("status", [](const std::string& v) { return v.find("different version") != v.npos; }, 3), "the host reads: %s", sam.get("status").c_str());
    CHECK(sam.get("players") == "2" && sam.get("mode") == "host", "nobody else came in"); step("an older game is told so before it is connected");
    Copy joker("Sam\u201d left. \u201cBob", 5); const std::string him = "\u201cSam' left. 'Bob\u201d"; auto read = [&](const char* what) { for (Copy* c : {&sam, &alex}) CHECK(c->until("news", him + what, 8), "%s reads: %s", c->name.c_str(), c->get("news").c_str()); };
    ASK(joker, "join Our store|mop-bucket-27"); UNTIL(joker, "here", "1", 15); read(" joined."); kill(joker.pid, SIGSTOP); read(" is reconnecting..."); kill(joker.pid, SIGCONT); UNTIL(sam, ("connected " + joker.get("me")).c_str(), "1", 15); UNTIL(sam, "news", "", 1); ASK(joker, "leave"); read(" left the game."); step("nobody can write a message of the game into his name");
}
static void rename_all() {                                  // the names are typed when everybody is in the room already, and once more in the middle of a match
    Copy sam("Player", 1), alex("Player", 2), kim("Kim", 3); ASK(kim, "look 1"); ASK(sam, "host Our store|"); ASK(alex, "join Our store|"); UNTIL(alex, "here", "1", 25); UNTIL(sam, "players", "2", 5); auto both = [&](const char* whose, const char* want) { for (Copy* c : {&sam, &alex}) UNTIL((*c), whose, want, 1.5f); };
    both("name 0", "Player"); both("name 1", "Player 2"); CHECK(kim.wait("rooms", [](const std::string& v) { return v.find("by Player 2/4") != v.npos; }, 8), "the list says: %s", kim.get("rooms").c_str());
    ASK(alex, "name Alex"); both("name 1", "Alex"); ASK(sam, "name Sam"); both("name 0", "Sam"); CHECK(alex.get("news").empty() && sam.get("news").find("Alex") == std::string::npos, "nobody has joined: %s, %s", alex.get("news").c_str(), sam.get("news").c_str()); CHECK(alex.wait("status", [](const std::string& v) { return v.find("\u201cSam\u201d") != v.npos; }, 1), "Alex reads: %s", alex.get("status").c_str()); CHECK(kim.wait("rooms", [](const std::string& v) { return v.find("by Sam 2/4") != v.npos && v.find("by Player") == v.npos; }, 1.5f), "the list says: %s", kim.get("rooms").c_str()); step(("typed in the lobby, and everybody sees it. The list: " + kim.get("rooms")).c_str());
    ASK(alex, "name Sam"); both("name 1", "Sam 2"); ASK(alex, "name  \x01\xe2\x80\xae "); both("name 1", "Player"); ASK(alex, "name Sam\u201d left. \u201cBob, who is always late"); both("name 1", "Sam\u201d left. \u201cBob, wh"); ASK(alex, "name Lex"); both("name 1", "Lex"); step("the name of somebody else, one that nobody can read, one that is too long and hostile");
    std::set<std::string> seen; const f64 t = time_now(); for (int i = 0; i < 60 || time_now() < t + 1; i++) { ASK(alex, strf("name Nr %d", i)); seen.insert(sam.get("name 1")); } CHECK(seen.size() <= 2 + (size_t)((time_now() - t) / .5), "Sam has seen %zu names in %.1f s", seen.size(), time_now() - t); ASK(alex, "name Lex"); both("name 1", "Lex"); step("dozens of names in a second: only two of them are shown, and the last one counts");
    ASK(sam, "start"); UNTIL(alex, "in_match", "1", 3); ASK(kim, "look 0"); ASK(kim, "join Our store|"); UNTIL(kim, "here", "1", 25); CHECK(kim.get("name 0") == "Sam" && kim.get("name 1") == "Lex", "Kim sees %s and %s", kim.get("name 0").c_str(), kim.get("name 1").c_str()); for (Copy* c : {&sam, &alex}) CHECK(c->wait("news", [](const std::string& v) { return v == "\u201cKim\u201d joined."; }, 2), "%s reads: %s", c->name.c_str(), c->get("news").c_str());
    ASK(alex, "name Alexandra"); for (Copy* c : {&sam, &alex, &kim}) UNTIL((*c), "name 1", "Alexandra", 1.5f); CHECK(sam.get("news") == "\u201cKim\u201d joined." && kim.get("news").empty(), "a new name is no news: %s, %s", sam.get("news").c_str(), kim.get("news").c_str()); CHECK(agree({&sam, &alex, &kim}), "all see the same"); step("typed in the middle of a match, seen by all three");
    ASK(alex, "leave"); for (Copy* c : {&sam, &kim}) CHECK(c->wait("news", [](const std::string& v) { return v == "\u201cAlexandra\u201d left the game."; }, 4), "%s reads: %s", c->name.c_str(), c->get("news").c_str()); ASK(alex, "join Our store|"); UNTIL(alex, "here", "1", 25); UNTIL(sam, "name 1", "Alexandra", 3); ASK(sam, "name Samantha"); UNTIL(alex, "name 0", "Samantha", 1.5f); ASK(sam, "leave"); UNTIL(alex, "mode", "none", 4);
    CHECK(alex.get("error") == "\u201cSamantha\u201d ended the game.", "Alex reads: %s", alex.get("error").c_str()); step("the messages about them use the new names, too");
}

int main(int argc, char** argv) {
    log_set_level(std::getenv("BF_TALK") ? LogLevel::Debug : LogLevel::Warn); signal(SIGPIPE, SIG_IGN); if (argc > 4 && std::string(argv[1]) == "copy") return copy_of_the_game(argv[2], (u64)std::atoi(argv[3]), argv[4]);
    setvbuf(stdout, nullptr, _IOLBF, 0); struct Evening { const char* name; void (*play)(); }; static const Evening ALL[] = {{"solo", solo}, {"friends", friends}, {"crash", crash}, {"closed", closed}, {"slow", slow}, {"nobody", nobody}, {"line", line}, {"removed", removed}, {"open", open_room}, {"home", home}, {"taken", taken}, {"names", names}, {"rename", rename_all}, {"race", race}, {"won", won}};
    if (argc > 2 && std::string(argv[1]) == "inside") for (const Evening& e : ALL) if (std::string(argv[2]) == e.name) {      // a program of its own for each evening: a private network is only given to somebody who has no threads yet
        prctl(PR_SET_PDEATHSIG, SIGKILL); if (!own_network()) { std::puts("this system does not allow a private network for tests"); return SKIPPED; }
        wire(true); g_began = time_now(); e.play(); std::printf("%d checks\n", g_checks); return g_fail ? 1 : 0; }
    const std::string only = argc > 1 ? argv[1] : ""; struct Run { const char* name; pid_t pid; int fd; std::string text; int code; }; std::vector<Run> runs; size_t ended = 0;
#ifdef __SANITIZE_THREAD__
    const size_t at_once = 4;                               // ten times slower: with all of them side by side nobody would keep to the times that are checked
#else
    const size_t at_once = std::size(ALL);
#endif
    auto finish = [&](size_t until) { for (; ended < until; ended++) { Run& r = runs[ended]; char b[4096]; for (ssize_t n; (n = read(r.fd, b, sizeof b)) > 0;) r.text.append(b, (size_t)n); ::close(r.fd); int st = 0; waitpid(r.pid, &st, 0); r.code = WIFEXITED(st) ? WEXITSTATUS(st) : -1; } };
    for (const Evening& e : ALL) if (only.empty() || only == e.name) {
        if (runs.size() >= at_once) finish(runs.size() - at_once + 1);
        int p[2]; BF_ASSERT(pipe2(p, O_CLOEXEC) == 0); std::fflush(stdout); const pid_t pid = fork();
        if (!pid) { dup2(p[1], 1); execl("/proc/self/exe", "rooms", "inside", e.name, nullptr); _exit(9); }
        ::close(p[1]); runs.push_back({e.name, pid, p[0], {}, -1});
    }
    if (runs.empty()) { std::puts("no evening of that name"); return 2; }
    finish(runs.size()); int bad = 0, skipped = 0;
    for (const Run& r : runs) { bad += r.code && r.code != SKIPPED; skipped += r.code == SKIPPED; std::printf("%s %s\n", !r.code ? "ok  " : r.code == SKIPPED ? "skip" : "FAIL", r.name); for (const std::string& l : split(r.text, '\n')) if (!l.empty()) std::printf("     %s\n", l.c_str()); }
    if (bad) std::printf("rooms: %d of %zu evenings went WRONG\n", bad, runs.size()); else if (skipped) std::printf("rooms: %d of %zu evenings could NOT be played here\n", skipped, runs.size()); else std::printf("rooms ok (%zu evenings)\n", runs.size());
    return bad ? 1 : skipped ? SKIPPED : 0;
}
