// The walkie-talkie on the network, in the simulated internet: everybody hears everybody else exactly once and under the right name, nobody can speak as somebody else or flood the others, voices never stand in the way of the match, and a relay carries one thin voice.
#include "net/simnet.h"
using namespace simnet;
namespace {
constexpr size_t COPY = 36, MAIN = 88, FULL_SIZE = 4 + COPY + MAIN;                           // as src/voice/sender.h makes them, 25 a second
u8 byte_of(int who, u16 no, size_t i) { u32 h = (u32)(who * 7919 + no * 131 + (int)i * 17 + 5); h ^= h >> 7; return (u8)(h * 73); }
std::vector<u8> packet(int who, u16 no, int claims = 0) { std::vector<u8> d(FULL_SIZE); d[0] = (u8)(claims << 3 | (no == 0 ? 32 : 0)); d[1] = (u8)no; d[2] = (u8)(no >> 8); d[3] = (u8)(COPY | 1 << 6); for (size_t i = 4; i < d.size(); i++) d[i] = byte_of(who, no, i); return d; }
struct Table {                                              // a room with some players, all in homes of their own
    World w; std::vector<Machine*> m; std::vector<int> slot;
    Table(int players, const RouterKind& k, u64 seed = 1, f64 loss = 0, f64 jitter = .002) : w(seed) {
        for (int i = 0; i < players; i++) { Router& r = w.home(k, i + 1); r.loss = loss; r.jitter = jitter; m.push_back(&w.pc(&r, (u8)(20 + i))); }
        m[0]->node = std::make_unique<Node>(*m[0], config(w, "Sam"), 11); m[0]->node->host(STORE); w.run(5);
        for (int i = 1; i < players; i++) { m[(size_t)i]->node = std::make_unique<Node>(*m[(size_t)i], config(w, i == 1 ? "Alex" : i == 2 ? "Kim" : "Lee"), 21 + (u64)i); m[(size_t)i]->node->join(TYPED); w.run(45, [&] { return ended(*m[(size_t)i]); }); BF_ASSERT(m[(size_t)i]->node->state == NetState::Connected); w.run(1); }
        for (auto* x : m) { x->node->voice_on = true; x->got.clear(); x->node->voices.clear(); slot.push_back(x->node->my_slot()); } w.run(3);
    }
};
struct Heard { int packets[4] = {}, wrong = 0, twice = 0, own = 0; size_t bytes[4] = {}, most = 0; f64 late = 0, worst = 0; int timed = 0; std::set<int> seen; };
struct Match { std::vector<Heard> ear; std::vector<f64> state_late; int states = 0; };          // state_late: how old the host's snapshots are when they come
Match play(Table& t, f64 seconds, const std::vector<int>& talkers, bool game, int times = 1, int flooder = -1, bool lies = false, size_t state = 1055) {
    Match r; r.ear.resize(t.m.size()); std::map<std::pair<int, int>, f64> said; const f64 t0 = t.w.t; int tick = 0; for (auto* m : t.m) { m->got.clear(); m->node->voices.clear(); } std::vector<f64> sent_at;
    for (; t.w.t < t0 + seconds + .6; tick++) {
        const bool live = t.w.t < t0 + seconds;
        if (live && tick % 4 == 0) for (int who : talkers) for (int k = 0; k < (who == flooder ? times : 1); k++) { const u16 no = (u16)(who == flooder ? tick / 4 * times + k : tick / 4); const auto d = packet(who, no, lies ? (who + 1) % 4 : 0); t.m[(size_t)who]->node->talk(d.data(), d.size()); said[{who, no}] = t.w.t; }
        if (live && game && tick % 4 == 1) { u8 s[1055] = {1}; const u32 n = (u32)sent_at.size(); std::memcpy(s + 1, &n, 4); sent_at.push_back(t.w.t); for (size_t i = 1; i < t.m.size(); i++) t.m[0]->node->send((int)i, NetChannel::Unreliable, s, state, 0); }
        if (live && game && tick % 3 == 0) for (size_t i = 1; i < t.m.size(); i++) { u8 s[70] = {2}; t.m[i]->node->send(0, NetChannel::Unreliable, s, sizeof s, 0); }
        t.w.run(.01);
        for (size_t i = 0; i < t.m.size(); i++) {
            Heard& h = r.ear[i]; for (const Node::Voice& v : t.m[i]->node->voices) {
                int who = -1; for (size_t k = 0; k < t.slot.size(); k++) if (t.slot[k] == v.player) who = (int)k; const u16 no = (u16)(v.data[1] | v.data[2] << 8); if (who < 0 || (v.data[0] >> 3 & 3) != v.player) { h.wrong++; continue; } const size_t copy = v.data[3] & 63, skip = copy ? 0 : COPY; bool same = true; for (size_t b = 4; b < v.data.size(); b++) same = same && v.data[b] == byte_of(who, no, b + skip);
                h.wrong += !same; h.own += who == (int)i; h.twice += !h.seen.insert(who << 16 | no).second; h.packets[who]++; h.bytes[who] += v.data.size(); h.most = std::max(h.most, v.data.size()); if (auto s = said.find({who, no}); s != said.end()) { const f64 l = t.w.t - s->second; h.late += l; h.timed++; h.worst = std::max(h.worst, l); } }
            t.m[i]->node->voices.clear();
            if (i) for (auto& e : t.m[i]->got) if (e.type == NetEvent::Message && e.data.size() == state && e.data[0] == 1) { u32 n; std::memcpy(&n, &e.data[1], 4); r.state_late.push_back(t.w.t - sent_at[n]); r.states++; }
            t.m[i]->got.clear();
        }
    }
    for (Heard& h : r.ear) h.late /= std::max(1, h.timed); std::sort(r.state_late.begin(), r.state_late.end()); return r;
}
f64 mean(const std::vector<f64>& v) { f64 s = 0; for (f64 x : v) s += x; return v.empty() ? 0 : s / (f64)v.size(); }
void everybody() {
    puts("four players in four homes, all four talk at once for ten seconds, no game beside it:"); Table t(4, KEEP); const Match r = play(t, 10, {0, 1, 2, 3}, false); for (size_t i = 0; i < 4; i++) { const Heard& h = r.ear[i]; printf("  at player %zu: %d %d %d %d packets of 250, on average %.0f ms on the way, at most %.0f\n", i + 1, h.packets[0], h.packets[1], h.packets[2], h.packets[3], h.late * 1000, h.worst * 1000); BF_ASSERT(!h.wrong && !h.twice && !h.own); for (size_t k = 0; k < 4; k++) BF_ASSERT(k == i ? h.packets[k] == 0 : h.packets[k] == 250); BF_ASSERT(h.most == FULL_SIZE && h.worst < .15); }
    const Match l = play(t, 2, {1, 2}, false, 1, -1, true); BF_ASSERT(l.ear[0].packets[1] == 50 && l.ear[0].packets[2] == 50 && l.ear[3].packets[1] == 50 && l.ear[3].packets[2] == 50 && !l.ear[0].wrong && !l.ear[3].wrong && !l.ear[1].own && !l.ear[2].own); puts("  somebody who writes another player's number on his packets is still heard as himself ok");
    const Match f = play(t, 8, {1, 2}, false, 12, 1); printf("  one of them sends twelve times as much (%.0f KB/s): the others get %.1f KB/s of it, and all %d of 200 packets of the third\n", 12 * FULL_SIZE * 25 / 1000., (f64)f.ear[3].bytes[1] / 8000, f.ear[3].packets[2]); BF_ASSERT(f.ear[3].bytes[1] < 4000 * 8 + 2000 && f.ear[0].bytes[1] < 4000 * 8 + 2000 && f.ear[3].packets[2] >= 198);
    t.m[2]->node->shut(); t.w.run(3); const Match g = play(t, 2, {0, 1, 3}, false); BF_ASSERT(g.ear[0].packets[1] == 50 && g.ear[0].packets[3] == 50 && g.ear[3].packets[0] == 50 && g.ear[0].packets[2] == 0); puts("  one has left, the other three go on ok");
}
void beside_the_match() {
    puts("beside the match, 25 states of 1055 bytes a second to every guest and 30 reports a second back:"); struct Case { const char* name; f64 loss, jitter; }; for (const Case& c : {Case{"good line", 0, .002}, Case{"5 % lost, +- 20 ms", .025, .01}}) {
        Table a(4, KEEP, 5, c.loss, c.jitter), b(4, KEEP, 5, c.loss, c.jitter); const Match quiet = play(a, 12, {}, true), loud = play(b, 12, {0, 1, 2, 3}, true); int voices = 0; for (size_t i = 0; i < 4; i++) for (size_t k = 0; k < 4; k++) voices += loud.ear[i].packets[k];
        const f64 q = mean(quiet.state_late), l = mean(loud.state_late), q99 = quiet.state_late[quiet.state_late.size() * 99 / 100], l99 = loud.state_late[loud.state_late.size() * 99 / 100]; printf("  %-22s states %d, %.0f ms old, 99 of 100 at most %.0f; with four voices %d, %.0f and %.0f ms; %.1f %% of the voice packets arrive, %.0f ms on the way\n", c.name, quiet.states, q * 1000, q99 * 1000, loud.states, l * 1000, l99 * 1000, voices / 36., loud.ear[3].late * 1000);
        BF_ASSERT(loud.states >= quiet.states * .97 && l < q + .006 && l99 < q99 + .025 && voices > (c.loss > 0 ? 3200 : 3590)); }
}
void through_a_relay() {
    puts("through a relay (two difficult routers), the match beside it, as many bytes a state as RepHost puts in there:"); Table t(2, RANDOM, 3); BF_ASSERT(t.m[1]->node->info(0).path == NetPath::Relay); const Match q = play(t, 10, {}, true, 1, -1, false, 965); const Match r = play(t, 10, {0}, true, 1, -1, false, 965); const Heard& h = r.ear[1]; printf("  states %d without, %d with a voice, %.0f and %.0f ms old; %d of 250 packets of the voice, %zu bytes instead of %zu, %.0f ms on the way\n", q.states, r.states, mean(q.state_late) * 1000, mean(r.state_late) * 1000, h.packets[0], h.most, FULL_SIZE, h.late * 1000);
    BF_ASSERT(!h.wrong && !h.twice && h.packets[0] > 235 && h.most == 4 + 52); BF_ASSERT(r.states >= q.states * .93 && mean(r.state_late) < mean(q.state_late) + .06);
}
void small_print() {
    Table t(2, KEEP); u8 d[300] = {}; for (size_t n : {(size_t)0, (size_t)3, (size_t)141, (size_t)300}) t.m[1]->node->talk(d, n); d[0] = 1; t.m[1]->node->talk(d, 50); t.w.run(.5); BF_ASSERT(t.m[0]->node->voices.empty()); d[0] = 0; t.m[0]->node->voice_on = false; t.m[0]->got.clear(); t.m[1]->node->talk(d, 50); t.w.run(.5); BF_ASSERT(t.m[0]->node->voices.empty() && count(*t.m[0], NetEvent::Message) == 1); puts("too long, too short and other packets do not go out; a version without a walkie-talkie sees only a message it does not know ok");
}
}
int main() { setvbuf(stdout, nullptr, _IONBF, 0); log_set_level(LogLevel::Warn); everybody(); beside_the_match(); through_a_relay(); small_print(); puts("net voice ok"); }
