// One real player process on top of net.h.
//   test_net_peer                 self-test: a host and a joiner process on this PC, inside a private network without any cable (needs no rights, touches nothing).
//                                 Then both press every button in any order. test_net_peer chaos: only that
//   test_net_peer host|join ...   one side with the traffic of a match, for tests/net/lab.py; prints one JSON line at the end
#include "net/net.h"
#include <csignal>
#include <ctime>
#include <net/if.h>
#include <sched.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
using namespace bf;
namespace {
f64 clock_all() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (f64)t.tv_sec + t.tv_nsec * 1e-9; }        // the same clock in every process of this PC, so delays can be measured one way
#if defined(__SANITIZE_ADDRESS__) || defined(__SANITIZE_THREAD__)
constexpr f64 SLOW = 5;                                     // the keys of a room alone take many seconds there
#else
constexpr f64 SLOW = 1;
#endif
bool never(f64 seconds, const std::function<bool()>& bad) { const f64 end = time_now() + seconds; while (time_now() < end) { if (bad()) return false; sleep_seconds(.002); } return true; }
bool wait_for(f64 seconds, const std::function<bool()>& ok) { const f64 end = time_now() + seconds * SLOW; while (time_now() < end) { if (ok()) return true; sleep_seconds(.002); } return ok(); }
const char* PATHS[] = {"none", "same_pc", "home", "direct", "relay"}, *STATES[] = {"idle", "starting", "hosting", "finding", "punching", "connected", "failed"};
long memory_kb() { rusage r; getrusage(RUSAGE_SELF, &r); return r.ru_maxrss; }
std::string quoted(const std::string& s) { std::string r = "\""; for (char c : s) { if (c == '"' || c == '\\') r += '\\'; if ((u8)c >= ' ') r += c; } return r + "\""; }

// ---- a side with match traffic ----
struct Delay { std::vector<f32> ms; void add(f64 s) { ms.push_back((f32)(s * 1000)); } f32 at(f64 q) { if (ms.empty()) return 0; std::sort(ms.begin(), ms.end()); return ms[std::min(ms.size() - 1, (size_t)(q * (f64)ms.size()))]; } };
int play(int argc, char** argv) {
    const bool host = std::string(argv[1]) == "host"; NetConfig c; c.player_name = host ? "Sam" : "Alex"; c.install = os_random_u64() | 1; std::string where; NetRoom room{"Sam's store", "mop-bucket-27"}; f64 seconds = 5, wait = 60; int big = 0; bool list = false;
    for (int i = 2; i < argc; i++) {
        const std::string a = argv[i]; auto v = [&] { return std::string(i + 1 < argc ? argv[++i] : ""); };
        if (a == "--room") room.name = v(); else if (a == "--password") room.password = v(); else if (a == "--public") room.open_to_all = true; else if (a == "--list") list = true; else if (a == "--address") where = v(); else if (a == "--name") c.player_name = v(); else if (a == "--brokers") c.override_broker = v(); else if (a == "--stuns") c.override_stun = v(); else if (a == "--seconds") seconds = atof(v().c_str()); else if (a == "--wait") wait = atof(v().c_str());
        else if (a == "--offline") c.allow_internet = false; else if (a == "--no-relay") c.allow_relay = false; else if (a == "--loss") c.sim_loss = (f32)atof(v().c_str()); else if (a == "--latency") c.sim_latency_ms = (f32)atof(v().c_str()); else if (a == "--jitter") c.sim_jitter_ms = (f32)atof(v().c_str()); else if (a == "--big") big = atoi(v().c_str()); else { fprintf(stderr, "unknown option %s\n", a.c_str()); return 2; }
    }
    const f64 t0 = time_now(); f64 listed = -1; u64 id = 0; std::vector<NetEvent> ev; std::string last;
    if (list) {                                             // like the Join screen: watch the list, then click on the room
        auto look = [&] { net_rooms_watch(true, c); for (const NetRoomInfo& r : net_rooms()) if (r.name == room.name && r.locked != room.open_to_all) id = r.id; return id != 0; }; if (!wait_for(wait, look)) { printf("{\"role\":\"join\",\"state\":\"not in the list\",\"joined\":false,\"status\":%s}\n", quoted(net_rooms_text()).c_str()); net_shutdown(); return 1; }
        listed = time_now() - t0; net_rooms_watch(false);
    }
    if (!(host ? net_host(c, room) : !where.empty() ? net_join_address(c, where, room.password) : list ? net_join(c, id, room.password) : net_join(c, room))) return 3;
    bool joined = false, left = false; f64 joined_at = 0; std::vector<std::string> texts; u32 loose_out = 0, loose_in = 0, loose_top = 0, rel_out = 0, rel_in = 0; bool order = true; Delay loose_delay, rel_delay; f64 next_loose = 0, next_rel = 0, next_big = 0; f32 kbps = 0, peak = 0; NetPath first_path = NetPath::None;
    auto message = [&](u8 kind, u32 number, size_t n) { ByteWriter w; w.u8_(kind); w.u32_(number); w.raw(clock_all()); while (w.buf.size() < n) w.u8_((u8)(w.buf.size() * 7 + number)); return w.buf; };
    Rng r(os_random_u64()); f64 end = time_now() + wait; std::string left_text;
    while (time_now() < end) {
        ev.clear(); net_pump(ev); const std::string s = net_status_text(); if (s != last) { texts.push_back(strf("%.1f ", time_now() - t0) + s); fprintf(stderr, "%s %5.1f  %s\n", host ? "host  " : "joiner", time_now() - t0, s.c_str()); last = s; }
        const int peer = host ? 1 : 0; const f64 now = time_now();
        for (NetEvent& e : ev) {
            if (e.type == NetEvent::PeerJoined && !joined) { joined = true; joined_at = now; end = now + seconds + (host ? 1.5 : 0); first_path = net_peer(peer).path; } if (e.type == NetEvent::PeerLeft) { left = true; left_text = e.text; if (host) end = std::min(end, now + .3); }
            if (e.type != NetEvent::Message) continue;
            ByteReader b(e.data.data(), e.data.size()); const u8 kind = b.u8_(); const u32 number = b.u32_(); const f64 sent = b.raw<f64>(); bool good = b.ok; for (size_t i = 13; i < e.data.size(); i++) good = good && e.data[i] == (u8)(i * 7 + number); if (!good) { fprintf(stderr, "a damaged message\n"); return 4; }
            if (kind == 1) { loose_in++; loose_top = std::max(loose_top, number + 1); loose_delay.add(clock_all() - sent); } else { if (number != rel_in) order = false; rel_in++; if (kind == 2) rel_delay.add(clock_all() - sent); }
        }
        if (joined && !left && now < joined_at + seconds - .8) {
            if (now >= next_loose) { next_loose = std::max(now - .02, next_loose) + (host ? .04 : 1. / 30); const auto m = message(1, loose_out++, host ? (size_t)r.irange(500, 1150) : 64); net_send_latest(peer, 1, m.data(), m.size()); }
            if (now >= next_rel) { next_rel = now + (host ? .1 : .15); const auto m = message(2, rel_out++, 40); net_send(peer, NetChannel::Reliable, m.data(), m.size()); }
            if (big && now >= next_big) { next_big = now + 5; const auto m = message(3, rel_out++, (size_t)big); net_send(peer, NetChannel::Reliable, m.data(), m.size()); }
            if (now > joined_at + 1.5) { const f32 k = net_peer(peer).kbps_out; kbps = kbps > 0 ? kbps * .99f + k * .01f : k; peak = std::max(peak, k); }
        }
        if (net_state() == NetState::Failed) break;
        sleep_seconds(.002);
    }
    const NetPeerInfo p = net_peer(host ? 1 : 0); const std::string status = net_status_text(), state = STATES[(int)net_state()], facts = net_diagnosis(); const int slot = net_my_slot(); if (!host) net_close(); net_shutdown();
    std::string t = "["; for (size_t i = 0; i < texts.size(); i++) t += (i ? "," : "") + quoted(texts[i]);
    printf("{\"role\":\"%s\",\"state\":\"%s\",\"joined\":%s,\"seconds\":%.2f,\"listed\":%.2f,\"first_path\":\"%s\",\"path\":\"%s\",\"slot\":%d,\"rtt_ms\":%.1f,\"loss\":%.3f,\"kbps_out\":%.0f,\"kbps_peak\":%.0f,\"loose_out\":%u,\"loose_in\":%u,\"loose_top\":%u,\"loose_ms\":[%.1f,%.1f,%.1f],\"rel_out\":%u,\"rel_in\":%u,\"rel_ms\":[%.1f,%.1f,%.1f],\"in_order\":%s,\"left\":%s,\"left_text\":%s,\"memory_mb\":%ld,\"status\":%s,\"facts\":%s,\"texts\":%s]}\n",
        host ? "host" : "join", state.c_str(), joined ? "true" : "false", joined ? joined_at - t0 : -1., listed, PATHS[(int)first_path], PATHS[(int)p.path], slot, p.rtt_ms, p.loss, kbps, peak, loose_out, loose_in, loose_top, loose_delay.at(.5), loose_delay.at(.95), loose_delay.at(1), rel_out, rel_in, rel_delay.at(.5), rel_delay.at(.95), rel_delay.at(1), order ? "true" : "false", left ? "true" : "false", quoted(left_text).c_str(), memory_kb() / 1024, quoted(status).c_str(), quoted(facts).c_str(), t.c_str());
    return joined ? 0 : 1;
}

// ---- self-test ----
std::string text_of(const NetEvent& e) { return {e.data.begin(), e.data.end()}; }
int echo_host() {                    // sends everything back, and does what it is told
    NetConfig c; c.player_name = "Sam"; c.allow_internet = false; c.install = 1; BF_ASSERT(net_host(c, {" Sam's  store ", "mop-bucket-27"})); BF_ASSERT(net_room().name == "Sam's store" && net_room().password == "mop-bucket-27" && !net_room().open_to_all); std::vector<NetEvent> ev; int joins = 0; const f64 end = time_now() + 90;
    while (time_now() < end) {
        ev.clear(); net_pump(ev);
        for (NetEvent& e : ev) {
            if (e.type == NetEvent::PeerJoined) { joins++; BF_ASSERT(e.peer == 1 && e.text == "Alex"); }
            if (e.type != NetEvent::Message) continue;
            const std::string t = text_of(e);
            if (t == "kick me") net_kick(1, joins < 4 ? "Go and see the other game." : ""); else if (t == "wave 3") net_room_note(2, 3);
            else if (t == "open to all") { net_close(); BF_ASSERT(net_room().name.empty() && net_host(c, {"Open house", "is ignored", true})); BF_ASSERT(net_room().open_to_all && net_room().password.empty()); }
            else if (t == "quit") { net_close(); BF_ASSERT(net_state() == NetState::Idle && !net_room_taken()); net_shutdown(); if (joins != 7) printf("  %d joins instead of 7\n", joins); return joins == 7 ? 0 : 1; }
            else if (e.channel == NetChannel::Reliable) net_broadcast(NetChannel::Reliable, e.data.data(), e.data.size()); else net_send_latest(1, 7, e.data.data(), e.data.size());
        }
        sleep_seconds(.001);
    }
    return 2;
}
int test_joiner() {
    NetConfig c; c.player_name = "Alex"; c.allow_internet = false; c.install = 2; std::vector<NetEvent> ev; std::vector<std::string> back; auto pump = [&] { ev.clear(); net_pump(ev); for (NetEvent& e : ev) if (e.type == NetEvent::Message) back.push_back(text_of(e)); };
    auto say = [](const char* s) { net_send(0, NetChannel::Reliable, s, std::strlen(s)); }; auto over = [&](f64 s) { return wait_for(s, [&] { pump(); return net_state() == NetState::Connected || net_state() == NetState::Failed; }); };
    auto in = [&](const char* how, f64 t) { BF_ASSERT(net_state() != NetState::Idle && over(20)); wait_for(1, [&] { return net_peer(0).path != NetPath::None; }); printf("  %-32s %.2f s, slot %d, \"%s\": %s\n", how, time_now() - t, net_my_slot(), net_room().name.c_str(), net_status_text().c_str()); BF_ASSERT(net_state() == NetState::Connected && net_my_slot() == 1 && net_peer(0).connected && net_peer(0).name == "Sam" && net_peer(0).path == NetPath::Local); };
    NetRoomInfo seen; auto listed = [&](const char* name) { net_rooms_watch(true, c); for (const NetRoomInfo& r : net_rooms()) if (r.name == name) { seen = r; return true; } return false; };
    // The list: the room of the other program is there, with a lock. The wrong password, then the right one.
    f64 t = time_now(); BF_ASSERT(net_rooms().empty() && wait_for(10, [&] { return listed("Sam's store") && seen.ping_ms >= 0; })); printf("  in the list after %.2f s: \"%s\" of %s, %d of %d players, %.1f ms\n", time_now() - t, seen.name.c_str(), seen.host.c_str(), seen.players, seen.places, seen.ping_ms); BF_ASSERT(seen.host == "Sam" && seen.locked && seen.home && !seen.full && !seen.other_version && seen.players == 1 && seen.places == 4 && seen.wave == 0 && net_rooms_text().empty() && net_rooms().size() == 1);
    BF_ASSERT(!net_join(c, seen.id) && net_status_text() == "This room has a password. Ask the host for it." && net_room().name == "Sam's store" && !net_join(c, seen.id ^ 2) && net_status_text() == "This room is not open any more.");
    t = time_now(); BF_ASSERT(net_join(c, seen.id, "mop-bucket-28")); net_rooms_watch(false); BF_ASSERT(over(30) && net_state() == NetState::Failed); printf("  wrong password, after %.1f s: %s\n", time_now() - t, net_status_text().c_str()); BF_ASSERT(net_status_text().find("does not open \u201cSam's store\u201d") != std::string::npos);
    t = time_now(); BF_ASSERT(net_join(c, seen.id, "Mop Bucket 27")); in("from the list", t); net_close();                       // the list is closed already, what it showed is still good
    // Typed name and password.
    const NetRoom typed{"sams store", "MOP BUCKET 27"}; t = time_now(); BF_ASSERT(net_join(c, typed)); in("typed name and password", t); BF_ASSERT(net_room().name == "Sam's store" && net_room().password == "mop-bucket-27");       // the way the host writes them
    std::string big; for (int i = 0; i < 65536; i++) big += (char)(i * 31 >> 3); back.clear(); net_send(0, NetChannel::Reliable, big.data(), big.size()); t = time_now(); BF_ASSERT(wait_for(20, [&] { pump(); return !back.empty(); }) && back[0] == big); printf("  64 KB there and back in %.1f s\n", time_now() - t); back.clear();
    f64 sum = 0, worst = 0; for (int i = 0; i < 100; i++) { const std::string m = strf("ping %d", i); const f64 s = time_now(); if (i & 1) net_send(0, NetChannel::Reliable, m.data(), m.size()); else net_send_latest(0, 3, m.data(), m.size()); BF_ASSERT(wait_for(3, [&] { pump(); return !back.empty(); }) && back.back() == m); back.clear(); const f64 d = time_now() - s; sum += d; worst = std::max(worst, d); } printf("  small messages there and back: %.1f ms on average, %.1f ms at most (both programs look every millisecond)\n", sum * 10, worst * 1000); BF_ASSERT(sum / 100 < .05);
    // Removed by the host: this copy of the game stays out, another one may come.
    say("kick me"); BF_ASSERT(wait_for(3, [&] { pump(); return net_state() == NetState::Failed; }) && net_status_text() == "\u201cSam\u201d says: \u201cGo and see the other game.\u201d"); printf("  sent away, the player reads: %s\n", net_status_text().c_str());
    BF_ASSERT(net_join(c, net_room()) && over(20) && net_state() == NetState::Failed && net_status_text() == "The host removed you from this room." && net_room().password == "mop-bucket-27"); printf("  tries again: %s\n", net_status_text().c_str());
    c.install = 3; t = time_now(); BF_ASSERT(net_join(c, {"127.0.0.1", "mop bucket 27"})); in("typed address and password", t); BF_ASSERT(net_room().name == "Sam's store" && !net_room().open_to_all); net_close(); BF_ASSERT(net_state() == NetState::Idle && net_status_text() == "Offline" && !net_peer(0).connected && net_room().name.empty());
    BF_ASSERT(net_join_address(c, "127.0.0.1") && over(20) && net_state() == NetState::Failed); printf("  the address alone: %s\n", net_status_text().c_str()); BF_ASSERT(net_status_text().find("has a password") != std::string::npos);
    BF_ASSERT(net_join(c, typed) && over(20) && net_state() == NetState::Connected); back.clear(); say("again"); BF_ASSERT(wait_for(3, [&] { pump(); return !back.empty(); }) && back[0] == "again");
    // The host closes this room and opens a public one: the first leaves the list at once, the second comes, and shows what the host tells about it.
    BF_ASSERT(wait_for(10, [&] { return listed("Sam's store"); }) && never(1, [&] { return !listed("Sam's store"); })); say("open to all"); BF_ASSERT(wait_for(3, [&] { pump(); return net_state() == NetState::Failed; }) && net_status_text() == "\u201cSam\u201d ended the game."); t = time_now(); BF_ASSERT(wait_for(10, [&] { return listed("Open house"); })); printf("  the host closes and opens a public room, in the list after %.2f s, the old one is %s\n", time_now() - t, listed("Sam's store") ? "still there" : "gone"); BF_ASSERT(!listed("Sam's store") && listed("Open house") && !seen.locked && seen.home && seen.wave == 0);
    t = time_now(); BF_ASSERT(net_join(c, seen.id)); in("public, from the list", t); BF_ASSERT(net_room().open_to_all && net_room().name == "Open house"); say("wave 3"); BF_ASSERT(wait_for(6, [&] { pump(); return listed("Open house") && seen.wave == 3 && seen.players == 2; })); puts("  the list shows two players and wave 3"); net_close();
    t = time_now(); BF_ASSERT(net_join(c, {"open HOUSE", "", true})); in("public, by its name", t); say("kick me"); BF_ASSERT(wait_for(3, [&] { pump(); return net_state() == NetState::Failed; }) && net_status_text() == "The host removed you from this room."); c.install = 4;
    // Our own room is not in our list. Then the host ends.
    BF_ASSERT(net_host(c, {"Mine", "", true}) && wait_for(5, [&] { return net_state() == NetState::Hosting; }) && never(3, [&] { return listed("Mine"); }) && listed("Open house")); puts("  our own room does not come up in our own list"); net_close();
    BF_ASSERT(net_join_address(c, "127.0.0.1:27500") && over(20)); printf("  %s\n", net_status_text().c_str()); BF_ASSERT(net_state() == NetState::Connected); say("quit"); BF_ASSERT(wait_for(3, [&] { pump(); return net_state() == NetState::Failed; }) && net_status_text() == "\u201cSam\u201d ended the game."); printf("  the host quits, the player reads: %s\n", net_status_text().c_str());
    BF_ASSERT(wait_for(3, [&] { return !listed("Open house"); }) && net_rooms().empty()); BF_ASSERT(!net_join(c, {"", "x"}) && net_state() == NetState::Failed); net_rooms_watch(false); BF_ASSERT(net_rooms().empty()); net_shutdown(); return 0;
}
int chaos(u64 seed) {                 // presses every button in any order. Nothing may crash, hang, or make a frame of the game wait
    Rng r(seed); std::vector<NetEvent> ev; int asked = 0, joins = 0, messages = 0; f64 slowest = 0; const char* slow = ""; const f64 end = time_now() + 30; const NetRoom rooms[] = {{"One", "mop-bucket-27"}, {"Two", "", true}, {"One", "wrong-one"}, {"", "x"}, {"127.0.0.1", "mop-bucket-27"}}; auto timed = [&](const char* what, auto&& f) { const f64 t = time_now(); f(); const f64 d = time_now() - t; if (d > slowest) { slowest = d; slow = what; } asked++; };
    while (time_now() < end) {
        NetConfig c; c.player_name = seed & 1 ? "Kim" : "Alex"; c.install = seed + (u64)r.irange(0, 1); c.allow_internet = r.chance(.3f); c.override_broker = "127.0.0.1:1,nowhere.invalid:1883"; c.override_stun = "127.0.0.1:2"; c.build = r.chance(.1f) ? 1 : 2;
        const int k = (int)(r.next() % 12); const bool calm = k < 7 && r.chance(.35f); if (calm) c.build = 2;              // calm: long enough to get in, and to play a little
        switch (k < 4 && (calm || r.chance(.6f)) ? (seed & 1 ? 0 : 2) : k) {          // one rather opens rooms, the other rather joins
            case 0: case 1: timed("host", [&] { net_host(c, rooms[calm ? r.next() % 2 : r.next() % 4]); }); break;
            case 2: case 3: timed("join", [&] { net_join(c, rooms[calm ? r.next() % 2 : r.next() % 5]); }); break;
            case 4: timed("join address", [&] { net_join_address(c, r.chance(.7f) ? "127.0.0.1" : "nobody.invalid", "mop bucket 27"); }); break;
            case 5: case 6: { std::vector<NetRoomInfo> l; timed("rooms", [&] { l = net_rooms(); }); if (!l.empty()) timed("join listed", [&] { net_join(c, l[r.next() % l.size()].id, "mop-bucket-27"); }); break; }
            case 7: timed("close", [] { net_close(); }); break;
            case 8: case 9: timed("watch", [&] { net_rooms_watch(r.chance(.7f), c); }); break;
            case 10: timed("kick", [&] { net_kick(r.irange(-1, 4), "bye"); }); break;
            default: timed("shutdown", [] {}); if (r.chance(.05f)) net_shutdown(); break;
        }
        const f64 until = time_now() + (calm ? 5 + r.f01() * 4 : r.chance(.5f) ? 0 : r.chance(.6f) ? r.f01() * .05 : r.chance(.5f) ? r.f01() : r.f01() * 6); std::string big((size_t)r.irange(0, 3000), 'x');
        do {
            timed("pump", [&] { ev.clear(); net_pump(ev); }); for (NetEvent& e : ev) { joins += e.type == NetEvent::PeerJoined; messages += e.type == NetEvent::Message; }
            timed("send", [&] { net_broadcast(r.chance(.5f) ? NetChannel::Reliable : NetChannel::Unreliable, big.data(), big.size()); net_send_latest(r.irange(-1, 4), r.irange(0, 255), big.data(), big.size()); net_room_note(r.irange(-5, 9), r.irange(-5, 99999)); });
            if (r.chance(.03f)) { const std::string names[] = {"Kim", "", "\xff\xfe\x80", "Sam\nleft", big}; timed("rename", [&] { net_rename(r.irange(-1, 4), names[r.next() % 5]); }); }
            timed("ask", [&] { net_state(); net_status_text(); net_rooms_text(); net_diagnosis(); net_lan_address(); net_my_slot(); net_room(); net_room_taken(); for (int i = -1; i < 5; i++) net_peer(i); }); sleep_seconds(.001);
        } while (time_now() < until);
    }
    const f64 t = time_now(); net_shutdown(); printf("  %s pressed %d buttons: %d players came, %d messages; the slowest call took %.1f ms (%s), the end %.2f s, %ld MB of memory at most\n", seed & 1 ? "one" : "the other", asked, joins, messages, slowest * 1000, slow, time_now() - t, memory_kb() / 1024); BF_ASSERT(time_now() - t < 15 && net_state() == NetState::Idle && net_rooms().empty()); return 0;
}
int self_test(const char* me, bool only_chaos) {
    if (unshare(CLONE_NEWUSER | CLONE_NEWNET) != 0) { puts("this system does not allow a private network for tests; skipped"); return 77; }
    const int s = socket(AF_INET, SOCK_DGRAM, 0); ifreq q{}; std::memcpy(q.ifr_name, "lo", 3); BF_ASSERT(ioctl(s, SIOCGIFFLAGS, &q) == 0); q.ifr_flags |= IFF_UP | IFF_RUNNING; BF_ASSERT(ioctl(s, SIOCSIFFLAGS, &q) == 0); ::close(s);
    fflush(stdout); auto start = [&](const char* role) { const pid_t p = fork(); if (!p) { prctl(PR_SET_PDEATHSIG, SIGKILL); execl(me, me, role, nullptr); _exit(9); } return p; };
    auto both = [&](const char* one, const char* two) { const pid_t h = start(one); usleep(300000); const pid_t j = start(two); int a = -1, b = -1; waitpid(j, &b, 0); waitpid(h, &a, 0); BF_ASSERT(WIFEXITED(a) && WEXITSTATUS(a) == 0 && WIFEXITED(b) && WEXITSTATUS(b) == 0); };
    if (!only_chaos) { both("self-host", "self-join"); puts("two processes ok"); }
    both("self-chaos1", "self-chaos2"); puts("any order of buttons ok"); return 0;
}
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); const std::string role = argc > 1 ? argv[1] : ""; if (role == "host" || role == "join") return play(argc, argv);
    if (role == "self-host") return echo_host();
    if (role == "self-join") return test_joiner();
    if (role.starts_with("self-chaos")) return chaos((u64)atoi(role.c_str() + 10) + os_random_u64() % 1000 * 2);
    return self_test("/proc/self/exe", role == "chaos");
}
