// A match between two real programs on this PC, each with its own clock, uneven frames, network thread, sockets and encryption, 80 ms and 3 % loss between them.
// This is also the shortest complete example of how to drive net.h and replication.h together.
//   test_session_pair                 one wave; the guest leaves in the middle and comes back (about a minute)
//   test_session_pair <waves> <from>  that many waves, starting with wave <from>; "3 1" is the long run (about four minutes)
#include "test_game_sim_kit.h"
#include "asset/assets.h"
#include "client/bot.cpp"
#include "game/replication_rows.h"
#include "net/net.h"
#include <malloc.h>
#include <net/if.h>
#include <poll.h>
#include <sched.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
using namespace bf::rep;

// Everything both machines must agree on when nobody has moved for a moment: a name, a number, how far the two may be apart, and the seconds until it goes away by itself.
static void facts(const Sim& s, int when) {
    auto f = [&](const std::string& name, f64 v, f64 by = 0, f64 left = 1e9) { std::printf("F %d.%s %.4f %.4f %.3f\n", when, name.c_str(), v, by, left); };
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; const std::string n = strf("player%d.", i); f(n + "there", p.active); if (!p.active) continue;
        f(n + "money", p.money); f(n + "earned", p.earned); f(n + "kills", p.kills); f(n + "headshots", p.headshots); f(n + "downs", p.downs); f(n + "revives", p.revives); f(n + "frags", p.frags); f(n + "claymores", p.claymores); f(n + "medkits", p.medkits); f(n + "second_wind", p.second_wind); f(n + "health", p.health, 2.6); f(n + "plates", p.plate_hp, .51); f(n + "stance", (int)p.stance); f(n + "callin1", (int)p.callins[0]); f(n + "callin2", (int)p.callins[1]); f(n + "hand", p.cur); f(n + "x", p.body.pos.x, .06); f(n + "y", p.body.pos.y, .06); f(n + "z", p.body.pos.z, .06);
        for (int k = 0; k < 2; k++) { const WeaponSlot& w = p.weapons[k]; const std::string g = n + strf("gun%d.", k); f(g + "id", (int)w.id); f(g + "tier", w.tier); f(g + "parts", w.attach); f(g + "magazine", w.mag); f(g + "reserve", w.reserve); }
    }
    const WaveState& w = s.wave; f("wave", w.number); f("phase", (int)w.phase); f("killed", w.killed); f("total", w.total); f("alive", w.alive); for (int i = 0; i < CIRCUITS; i++) f(strf("circuit%d", i), (int)s.circuits[i].state);
    int doors = 0; for (int i = 0; i < s.door_count; i++) { doors += s.doors[i].want_open ? 1 + i * 7 : 0; if (s.doors[i].ring > 0) f(strf("door%d.rings", i), 1, 0, s.doors[i].ring); } f("doors_open", doors); int carts = 0; for (const Cart& c : s.carts) carts += c.active; f("carts", carts);
    for (int i = 0; i < MAX_PICKUPS; i++) if (s.pickups[i].kind != PickupKind::None) f(strf("pickup%d", i), (int)s.pickups[i].kind, 0, s.pickups[i].ttl);
    for (int i = 0; i < MAX_PLACED; i++) if (s.placed[i].active) f(strf("claymore%d", i), s.placed[i].owner);
    int open = 0; for (size_t i = 0; i < s.interacts.size(); i++) open += s.interacts[i].available ? 1 + (int)i * 3 : 0; f("shops_open", open);
    for (int i = 0; i < MAX_ENEMIES; i++) if (s.enemies[i].alive()) f(strf("enemy%d", i), s.enemies[i].id);
}
struct Fact { f64 v = 0, by = 0, left = 1e9; }; using Facts = std::map<std::string, Fact>;
// What the host ([0]) and the guest ([1]) do not agree on, one line each. A dropped gun or a bell goes away by itself: the guest takes it away up to a tenth of a second before the host does, and the two do not
// write their lists down at exactly the same moment. So one of them may miss what had less than .3 s left ("going"). Anything else must be there on both sides.
static std::vector<std::string> differences(const Facts (&of)[2], int& same, int& going) {
    std::vector<std::string> wrong; same = going = 0;
    for (int i : {0, 1}) for (const auto& [name, n] : of[i]) {
        const char* here = i ? "guest" : "host"; const auto g = of[1 - i].find(name);
        if (g == of[1 - i].end()) { if (n.left < .3) going++; else wrong.push_back(strf("%s is %g on the %s%s, the %s does not know it", name.c_str(), n.v, here, n.left < 1e6 ? strf(" with %.1f s left", n.left).c_str() : "", i ? "host" : "guest")); continue; }
        if (i) continue;
        same++; if (std::fabs(n.v - g->second.v) > n.by + 1e-9) wrong.push_back(strf("%s is %g on the host and %g on the guest", name.c_str(), n.v, g->second.v));
    }
    return wrong;
}
static void check_differences() {                           // it forgives that one thing and nothing else
    int same = 0, going = 0; auto wrong = [&](Facts a, Facts b) { const Facts of[2] = {std::move(a), std::move(b)}; return (int)differences(of, same, going).size(); };
    CHECK(wrong({{"gun", {8, 0, 12}}, {"money", {500}}}, {{"gun", {8, 0, 11.9}}, {"money", {500}}}) == 0 && same == 2 && !going, "the same on both sides"); CHECK(wrong({{"x", {1, .06}}}, {{"x", {1.05, .06}}}) == 0 && wrong({{"x", {1, .06}}}, {{"x", {1.07, .06}}}) == 1, "as far apart as allowed, and further");
    CHECK(wrong({{"gun", {8, 0, .1}}}, {}) == 0 && going == 1 && wrong({}, {{"gun", {8, 0, .1}}}) == 0 && going == 1, "a gun in its last moment may be gone for the other one"); CHECK(wrong({{"gun", {8, 0, .4}}}, {}) == 1 && wrong({}, {{"gun", {8, 0, 12}}}) == 1 && !going, "with more time it may not"); CHECK(wrong({{"money", {500}}}, {}) == 1 && wrong({}, {{"money", {500}}}) == 1 && wrong({{"gun", {8, 0, .1}}}, {{"gun", {7, 0, .1}}}) == 1, "nor anything that stays, nor another gun");
}
static int side(bool host, int waves, int from, bool again) {
    static MapData map; vfs_init(BF_DEV_DATA_DIR, nullptr); if (!vfs_exists("map/store.bfmap") || !map_load("store", map)) map = arena();
    NetConfig c; c.player_name = host ? "Sam" : "Alex"; c.install = host ? 1 : 2; c.allow_internet = false; c.sim_loss = .03f; c.sim_latency_ms = 38; c.sim_jitter_ms = 4; const NetRoom room{host ? "Sam's store" : "sams STORE", host ? "mop-bucket-27" : "Mop Bucket 27"};
    static Sim s; RepHost rh; RepClient rc; Bot bot; bot.mode = Bot::Fight; bot.rng = Rng(host ? 3 : 4); PlayerCmd cmd; auto nav = std::make_shared<NavGrid>(); if (!host) nav->build(map); Rng r(host ? 1 : 2);
    const RepSend out = [](int to, int slot, const std::vector<u8>& d) { if (slot >= 0) net_send_latest(to, slot, d.data(), d.size()); else net_send(to, slot == REP_RELIABLE ? NetChannel::Reliable : NetChannel::Unreliable, d.data(), d.size()); };
    if (host) { sim_init(s, map, 7, true); sim_add_player(s, "Sam", 0); rh.begin(); rh.send = out; } else { rc.begin(); rc.send = out; }
    if (!(host ? net_host(c, room) : net_join(c, room))) return 3;
    std::vector<NetEvent> ev; const f64 began = time_now(), end = began + 40 + waves * 260.; f64 last = began, acc = 0, ready_at = 0, still = 0, write_at = 0, leave_at = 0, back_at = 0, done_at = 0, drop_at = 0, in_play = 0; int cleared = 0, ticks = 0, hitches = 0; bool started = false, counting = false, over = false, returned = false; u32 refused = 0, jerks = 0; std::map<int, int> count; f64 busy_ms = 0, late = 0; u64 late_n = 0; std::string memory; f32 kin = 0, kout = 0; NetPeerInfo line; u16 was_id[MAX_ENEMIES] = {}; vec3 was[MAX_ENEMIES];
    while (!over && time_now() < end) {
        ev.clear(); net_pump(ev); const f64 now = time_now();
        for (NetEvent& e : ev) {
            if (e.type == NetEvent::PeerJoined && host) { const NetPeerInfo p = net_peer(e.peer); rh.join(s, e.peer, p.name, p.install, p.path == NetPath::Relay); }
            if (e.type == NetEvent::PeerLeft) { if (host && again) std::printf("L %d %d\n", s.players[e.peer].money, (int)s.players[e.peer].held().id); if (host) rh.leave(s, e.peer); else if (!back_at) over = true; }      // the host writes it down: the guest's screen is a tenth of a second old, and an assist may just have been paid
            if (e.type == NetEvent::Message) refused += !(host ? rh.take(s, e.peer, e.data.data(), e.data.size(), e.time) : rc.take(s, map, e.data.data(), e.data.size(), e.time));
        }
        if (net_state() == NetState::Failed) { if (!counting) std::printf("%s\n", net_status_text().c_str()); break; }
        if (host && !started && rh.ready(1)) { if (!ready_at) ready_at = now; if (now > ready_at + 1) { rh.start(s); started = true; if (from > 1) { s.wave.number = from; for (Player& p : s.players) if (p.active) { give_weapon(s, (int)(&p - s.players), WeaponSlot{WeaponId::AssemblyRequired, 1, 0, 30, 180}); p.money = 900 * from; p.frags = 3; loadout_changed(p); } } s.wave.timer = 5; } }
        if (!host && again && leave_at > 0 && now > leave_at) { net_close(); leave_at = 0; back_at = now + 1.5; }
        if (back_at > 0 && now > back_at) { back_at = 0; rc.begin(); rc.send = out; net_join(c, room); returned = true; std::fill(std::begin(was_id), std::end(was_id), (u16)0); }
        acc += now - last; last = now; if (!host && (back_at || !rc.ready())) acc = 0; if (acc > .2) { acc = .2; hitches++; }
        for (; acc >= TICK && !back_at; acc -= TICK) {
            const f64 t = time_now(); const int me = host ? 0 : rc.me(); if (!host && !s.nav) s.nav = nav;                       // only for the scripted player, who has to find his way
            if (s.wave.phase == Phase::Lobby || t < still || !s.players[me].active) { const PlayerCmd o = cmd; cmd = {}; cmd.yaw = o.yaw; cmd.pitch = o.pitch; } else { cmd = bot_think(bot, s, me, TICK); for (const Request& q : bot.wants) if (host) rh.request(s, 0, q); else rc.request(q); bot.wants.clear(); }
            const f64 t1 = cpu_ms(); if (host) rh.tick(s, 0, cmd, t); else rc.tick(s, cmd, t); busy_ms += cpu_ms() - t1; ticks++; in_play += s.wave.phase == Phase::Fight ? TICK : 0;
            if (host) for (Player& p : s.players) if (p.active && p.can_fight() && p.health < 30) p.health = 55;                                // scripted players are no heroes
            for (const SimEvent& e : s.events) {
                if (e.type == Ev::WaveStart) { if (!counting) { counting = true; count.clear(); if (again && !host && !returned) leave_at = t + 14; } }
                if (e.type == Ev::PlayerSpawn && !host && returned && e.a == me) std::printf("B %d %d\n", s.players[me].money, (int)s.players[me].held().id);
                if (counting && event_matters(e) && e.type != Ev::Money && e.type != Ev::Denied && e.type != Ev::PlayerSpawn) count[(int)e.type]++;
                if (e.type == Ev::WaveClear) { still = t + 4; write_at = t + 2.8; if (host) { s.wave.timer = 60; drop_at = t + 1.3; } }
            }
            s.events.clear();
            if (drop_at > 0 && t > drop_at) { drop_at = 0; for (int i = 0; i < 14; i++) { const int k = sim_drop_gun(s, {WeaponId::Doorbuster, 0, 0, 4, 8}, s.players[0].body.pos + vec3{7.f + i, 0, 0}); if (k >= 0) s.pickups[k].ttl = (f32)(write_at - t) - .3f + i * .05f; } }        // guns that run out one after the other, just while the two write down what they see
            for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& e = s.enemies[i]; if (e.alive()) { if (was_id[i] == e.id && dist(was[i], e.pos) > .30f) jerks++; was_id[i] = e.id; was[i] = e.pos; } else was_id[i] = 0; }
            if (!host) { late += rc.clock().delay; late_n++; }
            if (write_at > 0 && t > write_at) { write_at = 0; facts(s, ++cleared); memory += strf("%.1f ", mallinfo2().uordblks / 1e6); if (host) s.wave.timer = 5; if (host && cleared == waves) done_at = t + 1.5; }
            if (ticks % 60 == 0 && s.wave.phase == Phase::Fight) { const NetPeerInfo p = net_peer(host ? 1 : 0); if (p.connected) line = p; kin = std::max(kin, p.kbps_in); kout = std::max(kout, p.kbps_out); }
        }
        if (done_at > 0 && time_now() > done_at) over = true;
        sleep_seconds(r.range(.001f, .015f));                                                  // frames of uneven length, as with a real picture
    }
    if (!again) for (const auto& [type, n] : count) std::printf("F events.%d %d 0\n", type, n);
    std::printf("R %s: %d waves, %.0f s of fighting, %d ticks of %.3f ms, %d long pauses, way there and back %.0f ms, %.1f %% lost, up to %.1f KB/s in and %.1f KB/s out, %u messages refused, %u jerks, memory after each wave: %sMB", host ? "host " : "guest", cleared, in_play, ticks, busy_ms / std::max(1, ticks), hitches, line.rtt_ms, line.loss * 100, kin / 8, kout / 8, refused, jerks, memory.c_str());
    if (host) { const auto& st = rh.snaps(1).stats; std::printf("; %u snapshots, %.0f bytes on average, %u at most\n", st.count, (f64)st.bytes / std::max(1u, st.count), st.largest); } else std::printf("; shown %.0f ms after it came from the host, %u damaged states\n", late / (f64)std::max<u64>(1, late_n) * 1e3, rc.received().broken);
    net_shutdown(); return refused || cleared != waves || (host && rh.nonsense) || (!host && rc.nonsense) ? 1 : 0;
}
static int both(int waves, int from, bool again) {
    if (unshare(CLONE_NEWUSER | CLONE_NEWNET) != 0) { std::puts("this system does not allow a private network for tests; skipped"); return 77; }                      // nothing leaves this PC
    const int k = socket(AF_INET, SOCK_DGRAM, 0); ifreq q{}; std::memcpy(q.ifr_name, "lo", 3); BF_ASSERT(ioctl(k, SIOCGIFFLAGS, &q) == 0); q.ifr_flags |= IFF_UP | IFF_RUNNING; BF_ASSERT(ioctl(k, SIOCSIFFLAGS, &q) == 0); ::close(k);
    std::printf("two programs, 80 ms and 3 %% loss between them, %d wave%s from wave %d on%s\n", waves, waves == 1 ? "" : "s", from, again ? ", the guest leaves and comes back" : ""); std::fflush(stdout);
    int fd[2] = {}; pid_t child[2]; std::string text[2]; const std::string a = strf("%d", waves), b = strf("%d", from);
    for (int i = 0; i < 2; i++) { int p[2]; BF_ASSERT(pipe(p) == 0); child[i] = fork(); if (!child[i]) { prctl(PR_SET_PDEATHSIG, SIGKILL); dup2(p[1], 1); ::close(p[0]); ::close(p[1]); execl("/proc/self/exe", "pair", i ? "guest" : "host", a.c_str(), b.c_str(), again ? "again" : "", nullptr); _exit(9); } ::close(p[1]); fd[i] = p[0]; }
    for (int open = 2; open;) { pollfd p[2] = {{fd[0], POLLIN, 0}, {fd[1], POLLIN, 0}}; poll(p, 2, 1000); for (int i = 0; i < 2; i++) if (fd[i] >= 0 && p[i].revents) { char buf[4096]; const ssize_t n = read(fd[i], buf, sizeof buf); if (n <= 0) { ::close(fd[i]); fd[i] = -1; open--; } else text[i].append(buf, (size_t)n); } }
    int code[2] = {-1, -1}; for (int i = 0; i < 2; i++) { int st = 0; waitpid(child[i], &st, 0); code[i] = WIFEXITED(st) ? WEXITSTATUS(st) : 100 + WTERMSIG(st); CHECK(code[i] == 0, "the %s ended with %d", i ? "guest" : "host", code[i]); }
    check_differences(); Facts of[2]; std::string left, back;
    for (int i = 0; i < 2; i++) { size_t at = 0; while (at < text[i].size()) { const size_t e = std::min(text[i].find('\n', at), text[i].size()); const std::string l = text[i].substr(at, e - at); at = e + 1; char name[96]; Fact n; if (std::sscanf(l.c_str(), "F %95s %lf %lf %lf", name, &n.v, &n.by, &n.left) >= 3) of[i][name] = n; else if (l[0] == 'R') std::printf("  %s\n", l.c_str() + 2); else if (l[0] == 'L') left = l.substr(2); else if (l[0] == 'B') back = l.substr(2); else if (!l.empty()) std::printf("  %s: %s\n", i ? "guest" : "host", l.c_str()); } }
    int same = 0, going = 0, last_moment = 0; for (const std::string& w : differences(of, same, going)) CHECK(false, "%s", w.c_str()); for (const Facts& f : of) for (const auto& [name, n] : f) last_moment += n.left < .3;
    CHECK(same > 80 * waves, "only %d numbers compared", same); CHECK(last_moment >= waves, "guns should have been running out while the two compared, only %d were", last_moment); if (again) CHECK(!left.empty() && left == back, "he left with \"%s\" (money, gun) and came back with \"%s\"", left.c_str(), back.c_str()); if (again) std::printf("  he left with $%s (money, gun) and came back with $%s\n", left.c_str(), back.c_str()); std::printf("  %d numbers compared after the waves; %d times a gun was in its last .3 s, %d of them were already gone on one side\n", same, last_moment, going); return finish("pair");
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); const std::string a = argc > 1 ? argv[1] : "";
    if ((a == "host" || a == "guest") && argc > 4) return side(a == "host", atoi(argv[2]), atoi(argv[3]), std::string(argv[4]) == "again");
    return argc > 2 ? both(std::max(1, atoi(argv[1])), std::max(1, atoi(argv[2])), false) : both(1, 4, true);
}
