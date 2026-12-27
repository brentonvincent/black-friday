// Random evenings in the made-up internet of simnet.h: a host and up to three guests in random homes behind random routers, on bad lines, with brokers that are
// broken. The host opens, closes and reopens rooms, removes people, his PC dies; guests come by every way there is, type wrong passwords, leave, crash, change
// their minds; cables are pulled and routers restarted. Nobody planned any of these evenings, so they find what the other tests did not think of.
//   usage: test_net_evenings [how many] [the first one] [say]          say: tell the story of each evening. A failure names the evening: "test_net_evenings 1 <number> say" plays it again
// What must always be true, however the evening goes:
//   - every attempt to join ends, with a connection or a sentence. If nothing got in its way it ends well, a wrong password ends with the right sentence
//   - whoever opens a private room that is open already is told so within seconds, and the first one keeps it
//   - what is sent reliably arrives once, in order, complete, on both sides, as long as the connection lives; short breaks do not end it
//   - host and guests agree about who is there. An open public room is in the list, a closed one is not, a private one is never seen outside the home
//   - when all is over, no socket, no connection and no open port in any router is left
#include "net/link.h"
#include "net/simnet.h"
#include <cstdarg>
using namespace simnet;
namespace {
bool g_say = false; int g_evening = 0; f64 g_start = 0; World* g_w = nullptr; std::string g_story;
void tell(const char* f, ...) { char b[600]; va_list a; va_start(a, f); std::vsnprintf(b, sizeof b, f, a); va_end(a); g_story += strf("  %6.1f  %s\n", g_w->t - g_start, b); if (g_say) printf("  %6.1f  %s\n", g_w->t - g_start, b); }
[[noreturn]] void wrong(const std::string& what) { printf("%sevening %d, after %.1f s: %s\n", g_say ? "" : g_story.c_str(), g_evening, g_w->t - g_start, what.c_str()); std::fflush(stdout); std::abort(); }

enum class Way : u8 { Password, Name, Click, Address, Wrong, Host }; const char* WAYS[] = {"name and password", "the name of the public room", "a click in the list", "a typed address", "a wrong password", "opening the same room himself"};
struct Guest {
    Machine* m = nullptr; const char* name = ""; u64 install = 0; enum { Out, Trying, In } at = Out; Way way = Way::Password; f64 since = 0, calm = 0, next = 0, looked = 0, dead_till = 0; bool banned = false;      // calm: since when nothing has got in his way
    u32 sent = 0, heard = 0, host_sent = 0, host_heard = 0; f64 host_heard_at = 0, heard_at = 0, in_at = 0;        // counters in both directions, new with every connection
};
struct Totals { int evenings = 0, tries = 0, in = 0, wrong_ones = 0, twice = 0, disturbed = 0, breaks = 0, survived = 0, relays = 0, lists = 0; f64 sum = 0, worst = 0, minutes = 0; std::map<std::string, int> texts; };

struct Evening {
    World w; Rng r; Totals& all; Machine* h = nullptr; std::vector<Guest> guests; NetRoom room; bool open = false, by_death = false; f64 opened = 0, closed = 0, host_calm = 0, host_next = 0; int rooms = 0; Router* home_of_host = nullptr; Guest* in_slot[MAX_PLAYERS] = {}; std::set<const Machine*> cut_off;       // in_slot: who sits where, as the host has heard it from the network. cut_off: could not tell his router that he has gone, so his entry there has to run out
    struct Trouble { Machine* m; Router* router; f64 till; }; std::vector<Trouble> troubles; f64 trouble_next = 0; bool lossy = false, brokers_fine = true, any_stun = false;
    Evening(int number, Totals& t) : w((u64)number * 7919 + 13), r((u64)number * 104729 + 7), all(t) { g_w = &w; g_start = w.t; }

    void build() {
        static const RouterKind* kinds[] = {&KEEP, &KEEP, &KEEP, &UPNP, &UPNP, &PMP, &FULL, &RESTRICTED, &COUNT, &RANDOM, &RANDOM, &RANDOM_UPNP};
        const int homes = r.irange(1, 4), pcs = r.irange(2, 4); lossy = r.chance(.5f); std::vector<Router*> rs; const bool six = r.chance(.3f); std::string s;
        for (int i = 0; i < homes; i++) {
            Router* up = nullptr; if (r.chance(.12f)) { up = &w.home(r.chance(.5f) ? CGN : EASY_CGN, 20 + i); up->inside = addr4(100, 64, 0, 1, 0); }
            Router& x = w.home(*kinds[r.next() % std::size(kinds)], i + 1, up); if (up) x.outside = addr4(100, 64, 7, (u8)(10 + i), 0);
            x.delay = r.range(.004f, .06f); x.loss = lossy ? r.range(0, .05f) : 0; x.jitter = r.chance(.5f) ? r.range(0, .02f) : 0; x.swallow = r.chance(.15f); x.refuse_lease = r.chance(.2f); x.strict = r.chance(.3f); rs.push_back(&x); s += strf("%s%s%s%s", i ? ", " : "", x.k.name, up ? " behind the provider's router" : "", x.swallow ? " that swallows multicast" : "");
        }
        const int good = r.irange(0, 2); for (int i = 0; i < 3; i++) { BrokerSim& b = w.brokers[(size_t)i]; b.delay = r.range(.005f, .12f); if (i == good) continue; if (r.chance(.2f)) b.down = true; else if (r.chance(.1f)) b.deaf = true; else if (r.chance(.1f)) b.mute = true; else if (r.chance(.2f)) b.drop = r.range(0, .4f); }
        for (StunSim& x : w.stuns) { x.down = r.chance(.12f); any_stun = any_stun || !x.down; }
        for (int i = 0; i < pcs; i++) {
            Router* at = rs[r.next() % rs.size()]; Machine& m = w.pc(at, (u8)(20 + i), r.chance(.85f)); if (six && r.chance(.7f)) { m.ip6 = Addr{6, {0x20, 1, 0xd, 0xb8, (u8)at->lan}, 0, 0}; m.ip6.ip[15] = (u8)(5 + i); }
            if (!i) { h = &m; home_of_host = at; } else { static const char* names[] = {"Alex", "Kim", "Lee"}; Guest g; g.m = &m; g.name = names[i - 1]; g.install = (u64)(22 * i); g.next = w.t + r.range(2, 12); guests.push_back(g); }
        }
        std::string b; for (const BrokerSim& x : w.brokers) b += x.down ? " down" : x.deaf ? " deaf" : x.mute ? " mute" : x.drop > 0 ? strf(" loses %.0f%%", x.drop * 100) : std::string(" fine"); tell("%d homes: %s;%s brokers:%s; %d guests, %d of them at the host's", homes, s.c_str(), lossy ? " bad lines;" : "", b.c_str(), (int)guests.size(), (int)std::count_if(guests.begin(), guests.end(), [&](const Guest& g) { return g.m->r == home_of_host; }));
        host_next = w.t + r.range(0, 4); trouble_next = w.t + r.range(20, 60);
    }
    bool at_home(const Guest& g) const { return g.m->r == home_of_host; }
    bool callable(const Guest& g) const { return at_home(g) && (!h->firewall || !home_of_host->swallow); }           // where the Wi-Fi swallows multicast, a firewall keeps out whoever types nothing but the address: nothing can be done about that
    bool busy(const Machine* m) const { for (const Trouble& t : troubles) if (t.m == m || t.router == m->r) return true; return false; }
    f64 calm(const Guest& g) const { return busy(h) || busy(g.m) ? 0 : w.t - std::max({g.calm, host_calm, g_start}); }           // for how long nothing has got in the way of these two

    // ---- the host ----
    void open_room() {
        rooms++; room = NetRoom{}; room.open_to_all = r.chance(.45f); room.name = r.chance(.8f) ? "Sam's store" : "The Other Place"; if (!room.open_to_all) room.password = r.chance(.7f) ? "mop-bucket-27" : "belt-tiger-51";
        NetConfig c = config(w, "Sam"); h->node = std::make_unique<Node>(*h, c, 11); h->got.clear(); h->next_step = 0; h->node->host(room); open = true; opened = host_calm = w.t; for (Guest*& g : in_slot) g = nullptr; host_next = w.t + r.range(15, 90); for (Guest& g : guests) { g.banned = false; g.host_sent = g.host_heard = 0; }
        tell("Sam opens \"%s\", %s", room.name.c_str(), room.open_to_all ? "public" : "with a password");
    }
    void host_step() {
        if (h->node) { for (NetEvent& e : h->got) host_hears(e); h->got.clear();
            if (open && h->node->state == NetState::Failed) {                                 // only if somebody opened the same room while Sam's line was dead, or before Sam did
                bool other = false; for (const Guest& g : guests) other = other || (g.at == Guest::Trying && g.way == Way::Host); if (!h->node->taken || !other) wrong("the host's room failed: " + h->node->status);
                tell("Sam reads: %s", h->node->status.c_str()); h->node->shut(); open = by_death = false; closed = host_calm = w.t; host_next = w.t + r.range(5, 20);
            } }
        if (h->node && !open && h->node->finished()) { const int left = h->connections() + (int)h->socks.size(); if (left) wrong(strf("%d sockets left after closing the room", left)); h->node.reset(); }
        if (w.t < host_next || busy(h)) return;
        if (!open) { if (!h->node) open_room(); return; }
        host_next = w.t + r.range(15, 90); const f32 k = r.f01();
        if (k < .35f) { h->node->shut(); if (busy(h)) cut_off.insert(h); open = by_death = false; closed = host_calm = w.t; host_next = w.t + (r.chance(.5f) ? .1 : r.range(1, 30)); tell("Sam closes the room"); }
        else if (k < .45f) { dies(*h); open = false; by_death = true; closed = host_calm = w.t; host_next = w.t + r.range(2, 40); tell("Sam's PC dies"); }
        else if (k < .6f) { for (Guest& g : guests) if (const int s = slot_of(g); s) { h->node->kick(s, r.chance(.3f) ? "Good night." : ""); g.banned = true; g.calm = w.t; tell("Sam removes %s", g.name); break; } }
    }
    int slot_of(const Guest& g) const { if (h->node && open) for (int s = 1; s < MAX_PLAYERS; s++) if (const NetPeerInfo i = h->node->info(s); i.connected && i.name == g.name) return s; return 0; }
    void host_hears(const NetEvent& e) {
        if (e.type == NetEvent::PeerJoined) { if (in_slot[e.peer]) wrong("two people have one place"); for (Guest& g : guests) if (e.text == g.name) { in_slot[e.peer] = &g; g.host_sent = g.host_heard = 0; g.host_heard_at = w.t; } }
        else if (e.type == NetEvent::PeerLeft) in_slot[e.peer] = nullptr;
        else if (e.type == NetEvent::Message) { Guest* g = in_slot[e.peer]; if (!g) wrong("a message from nobody"); const u32 n = number_in(e.data); if (n != g->host_heard + 1) wrong(strf("the host hears message %u of %s after %u", n, g->name, g->host_heard)); g->host_heard = n; g->host_heard_at = w.t; }
    }

    // ---- a guest ----
    void attempt(Guest& g) {
        const bool to_other = r.chance(.12f); NetRoom q = room; g.way = !room.open_to_all && open && w.t - opened > 5 && r.chance(.1f) ? Way::Host : to_other || (!room.open_to_all && r.chance(.12f)) ? Way::Wrong : !room.open_to_all ? (callable(g) && r.chance(.25f) ? Way::Address : Way::Password) : callable(g) && r.chance(.2f) ? Way::Address : r.chance(.35f) ? Way::Name : Way::Click;
        const ListedRoom* line = nullptr; if (g.m->watch) for (const ListedRoom& l : g.m->watch->rooms) if (!line || l.note.id == h_number()) line = &l;
        if (g.way == Way::Click && !line) { if (!g.m->watch) { g.m->look(config(w, "")); g.looked = w.t; tell("%s opens the list", g.name); } g.next = w.t + r.range(1, 20); return; }
        NetConfig c = config(w, g.name); const std::unique_ptr<RoomWatch> list = std::move(g.m->watch); g.m->node = std::make_unique<Node>(*g.m, c, g.install); g.m->got.clear(); g.m->next_step = 0; Node& n = *g.m->node; g.sent = g.heard = 0; g.since = w.t;
        if (r.chance(.4f)) { for (char& ch : q.name) ch = ch >= 'a' && ch <= 'z' ? (char)(ch - 32) : ch == ' ' ? '-' : ch; for (char& ch : q.password) if (ch == '-') ch = ' '; }                    // the way people type
        switch (g.way) {
            case Way::Password: case Way::Name: n.join(q); break;
            case Way::Wrong: q.open_to_all = false; q.password = "belt-tigre-15"; n.join(q); break;
            case Way::Click: n.join_listed(ListedRoom(*line), ""); break;
            case Way::Host: n.host(q); break;
            case Way::Address: n.join_address(addr_text(h->ip4, false) + (r.chance(.5f) ? ":27500" : ""), q.password); break;
        }
        g.at = Guest::Trying; all.tries++; tell("%s tries %s", g.name, WAYS[(int)g.way]);
    }
    u64 h_number() const { return h->node && open ? h->node->number : 0; }
    void guest_step(Guest& g) {
        Machine& m = *g.m; if (w.t < g.dead_till) return;
        if (m.node && g.at == Guest::Out && m.node->finished()) { const int left = m.connections() + (int)m.socks.size(); if (!m.watch && left) wrong(strf("%s has %d sockets left after leaving", g.name, left)); m.node.reset(); }
        if (g.at == Guest::Out) { if (!m.node && w.t >= g.next) { if (open || r.chance(.1f)) { if (rooms) attempt(g); } else g.next = w.t + r.range(1, 5); } return; }
        for (NetEvent& e : m.got) if (e.type == NetEvent::Message) { const u32 n = number_in(e.data); if (n != g.heard + 1) wrong(strf("%s hears message %u after %u", g.name, n, g.heard)); g.heard = n; g.heard_at = w.t; }
        m.got.clear(); const f64 took = w.t - g.since; const NetState st = m.node->state;
        if (g.at == Guest::Trying && g.way == Way::Host) {
            const bool undisturbed = open && calm(g) > took + 1;
            if (st == NetState::Failed) { tell("%s reads after %.1f s: %s", g.name, took, m.node->status.c_str()); if (undisturbed && !m.node->taken) wrong(std::string(g.name) + " opened the same room and reads: " + m.node->status); all.twice += m.node->taken; out(g, r.range(.2f, 3)); }
            else if (took > (lossy ? 15 : 8)) { if (undisturbed) wrong(std::string(g.name) + " has opened the same room as Sam, and nobody has noticed"); out(g, 1); }
            return;
        }
        if (g.at == Guest::Trying) {
            if (st == NetState::Connected && m.node->info(0).name != "Sam") { tell("%s is in the room of %s", g.name, m.node->info(0).name.c_str()); out(g, 2); return; }           // of somebody who has opened the same room while the line was dead
            if (st == NetState::Connected) {
                if (g.way == Way::Wrong) wrong(std::string(g.name) + " got in with a wrong password");
                if (g.banned && calm(g) > took) wrong(std::string(g.name) + " got in although he was removed");
                g.at = Guest::In; g.in_at = g.heard_at = w.t; g.next = w.t + r.range(5, 100); all.in++; if (calm(g) > took) { all.sum += took; all.worst = std::max(all.worst, took); } tell("%s is in after %.1f s: %s", g.name, took, m.node->status.c_str());
            } else if (st == NetState::Failed) {
                const std::string text = m.node->status; tell("%s reads after %.1f s: %s", g.name, took, text.c_str()); all.texts[text.substr(0, 46)]++; const bool fits = text.starts_with("That password does not open") || text.starts_with("No open room with this name and password");
                const bool undisturbed = open && w.t - opened > took + 4 && calm(g) > took + 1;                         // the room was open all the time, and nothing was in the way
                if (g.way == Way::Wrong) { if (!busy(g.m) && calm(g) > took && !fits) wrong(std::string(g.name) + ", wrong password, reads: " + text); all.wrong_ones++; }
                else if (undisturbed && !(g.banned && text == REMOVED)) wrong(std::string(g.name) + " could not get in by " + WAYS[(int)g.way] + ": " + text + " (" + m.node->diagnosis() + ")");
                else all.disturbed++;
                out(g, g.banned ? r.range(5, 60) : r.range(1, 15));
            } else if (took > 75) wrong(strf("%s is still trying after %.0f s: %s", g.name, took, m.node->status.c_str()));
            else if (r.chance(.0004f)) { tell("%s changes his mind", g.name); out(g, r.range(.1f, 10)); }
            return;
        }
        if (st == NetState::Failed) { const std::string text = m.node->status; tell("%s is out: %s", g.name, text.c_str()); all.texts[text.substr(0, 46)]++; if (calm(g) > 25) wrong(std::string(g.name) + " lost the connection for no reason: " + text); out(g, r.range(.1f, 12)); return; }
        if (w.t < g.next) return;
        g.next = w.t + r.range(5, 100); const f32 k = r.f01(); g.calm = w.t;
        if (k < .5f) { tell("%s leaves", g.name); out(g, r.range(.1f, 15)); }
        else if (k < .7f) { tell("%s's PC dies", g.name); dies(m); g.at = Guest::Out; g.dead_till = g.next = w.t + (r.chance(.5f) ? r.range(.5f, 5) : r.range(5, 40)); }
    }
    void dies(Machine& m) { vanish(m); for (auto& x : w.routers) std::erase_if(x->forwards, [&](const auto& f) { return addr_same_ip(f.second, m.ip4) && x.get() == m.r; }); }               // an entry in his router runs out some time later
    void out(Guest& g, f64 pause) { g.at = Guest::Out; g.m->node->shut(); if (busy(g.m)) cut_off.insert(g.m); g.next = w.t + pause; if (r.chance(.5f) && !g.m->watch) { g.m->look(config(w, "")); g.looked = w.t; } }

    // ---- cables and routers ----
    Machine* machine_behind(const Router* x) { for (auto& m : w.machines) if (m->r == x) return m.get(); return nullptr; }
    void tidying(const Machine& m) { for (auto& o : w.machines) if (o->r == m.r && o->node && (o->node->state == NetState::Idle || o->node->state == NetState::Failed)) cut_off.insert(o.get()); }        // a line dies or comes back while somebody in this home is just closing his port
    void trouble() {
        for (auto t = troubles.begin(); t != troubles.end();) {
            if (w.t < t->till) { ++t; continue; }
            tidying(*(t->m ? t->m : machine_behind(t->router)));
            if (t->m) { t->m->unplugged = false; tell("a cable is plugged in again"); } if (t->router) { t->router->dead = false; tell("a router is back"); }
            for (Guest& g : guests) if (t->m == g.m || t->router == g.m->r) g.calm = w.t;
            if (t->m == h || t->router == h->r) host_calm = w.t;
            t = troubles.erase(t);
        }
        if (w.t < trouble_next) return;
        trouble_next = w.t + r.range(20, 120); Machine& m = *w.machines[r.next() % w.machines.size()]; if (busy(&m)) return;
        tidying(m);
        all.breaks++; const f64 long_ = r.chance(.7f) ? r.range(.5f, 9) : r.range(9, 40);
        if (r.chance(.6f)) { m.unplugged = true; troubles.push_back({&m, nullptr, w.t + long_}); tell("%s's cable is pulled for %.1f s", &m == h ? "Sam" : name_of(m), long_); }
        else { Router& x = *m.r; x.dead = true; x.table.clear(); x.forwards.clear(); x.answered.clear(); if (!x.up && r.chance(.5f)) x.outside.ip[3] = (u8)(x.outside.ip[3] + 60 > 250 ? x.outside.ip[3] - 100 : x.outside.ip[3] + 60); troubles.push_back({nullptr, &x, w.t + long_}); tell("the router of %s restarts, %.1f s", &m == h ? "Sam" : name_of(m), long_); }
    }
    const char* name_of(const Machine& m) const { for (const Guest& g : guests) if (g.m == &m) return g.name; return "?"; }

    // ---- what has to be true ----
    std::vector<u8> message(u32 n) { std::vector<u8> b(4 + (r.chance(.85f) ? 0 : r.chance(.9f) ? r.next() % 1500 : r.next() % 20000)); std::memcpy(b.data(), &n, 4); for (size_t i = 4; i < b.size(); i++) b[i] = (u8)(n * 7 + i * 13); return b; }
    static u32 number_in(const std::vector<u8>& b) { if (b.size() < 4) wrong("half a message"); u32 n; std::memcpy(&n, b.data(), 4); for (size_t i = 4; i < b.size(); i++) if (b[i] != (u8)(n * 7 + i * 13)) wrong("a message has changed on the way"); return n; }
    void talk() {                                           // twice a second everybody says the next number
        for (Guest& g : guests) {
            if (g.at == Guest::In && g.m->node && g.m->node->state == NetState::Connected) { const auto b = message(++g.sent); g.m->node->send(0, NetChannel::Reliable, b.data(), b.size()); }
            if (const int s = slot_of(g); s) { const auto b = message(++g.host_sent); h->node->send(s, NetChannel::Reliable, b.data(), b.size()); }
        }
    }
    void check() {
        for (Guest& g : guests) {
            const f64 quiet = calm(g); const int s = slot_of(g); if (!open) continue;
            if (g.at == Guest::In && quiet > 30 && w.t - g.in_at > 10) {
                if (!s) wrong(std::string(g.name) + " is in, but the host does not know him");
                if (g.m->node->silent_for(0) > 4 || h->node->silent_for(s) > 4) wrong(strf("%s and the host have not heard each other for %.1f and %.1f s: %s / %s", g.name, g.m->node->silent_for(0), h->node->silent_for(s), g.m->node->status.c_str(), h->node->status.c_str()));
                if (w.t - g.heard_at > 20 || w.t - g.host_heard_at > 20) wrong(strf("no message has got through to %s for %.1f s, or to the host for %.1f s", g.name, w.t - g.heard_at, w.t - g.host_heard_at));       // one of 20 KB takes its time on a relay that loses a third
                if (g.m->node->my_slot() != s) wrong(strf("%s thinks he has place %d, the host says %d", g.name, g.m->node->my_slot(), s));
            }
            if (s && g.at != Guest::In && g.at != Guest::Trying && w.t - std::max(g.calm, g.since) > 30 && !busy(h) && w.t - host_calm > 30 && w.t >= g.dead_till && w.t - g.next > 30) wrong(std::string(g.name) + " has left long ago and still stands in the host's list");
            if (g.m->watch && g.at == Guest::Out && !busy(g.m) && !busy(h) && w.t - std::max({g.looked, opened, host_calm, g.calm}) > (at_home(g) && !home_of_host->swallow ? 7 : 11)) {
                const ListedRoom* l = nullptr; for (const ListedRoom& x : g.m->watch->rooms) if (x.note.id == h_number()) l = &x;
                all.lists++; if (!l && (room.open_to_all || (at_home(g) && !home_of_host->swallow))) wrong(std::string(g.name) + " does not see the open room in his list"); if (l && !room.open_to_all && !at_home(g)) wrong("a private room is in the list of another home");
                if (l && l->note.name != room_name(room.name)) wrong("the list shows another name");
            }
        }
        if (!open && w.t - closed > (by_death ? 42 : lossy ? 42 : 4) && w.t - host_calm > 42) for (Guest& g : guests) if (g.m->watch && !busy(g.m)) for (const ListedRoom& x : g.m->watch->rooms) if (x.note.host == "Sam") wrong(std::string(g.name) + " still sees a room that was closed long ago");
    }
    void play(f64 seconds) {
        build(); const f64 end = w.t + seconds; f64 talk_at = 0, check_at = 0;
        while (w.t < end) { w.run(.02); trouble(); host_step(); for (Guest& g : guests) guest_step(g); if (w.t >= talk_at) { talk_at = w.t + .5; talk(); } if (w.t >= check_at) { check_at = w.t + 1; check(); } }
        for (Trouble& t : troubles) { if (t.m) t.m->unplugged = false; if (t.router) t.router->dead = false; } troubles.clear(); w.run(1); const bool died = by_death; (void)died;
        tell("everybody goes home"); for (auto& m : w.machines) { m->look_away(); if (m->node) m->node->shut(); } w.run(4);
        for (auto& m : w.machines) { if (m->node && !m->node->finished()) wrong("a program does not come to its end"); m->node.reset(); if (m->connections() || !m->socks.empty()) wrong(strf("%d connections and %d sockets are left at the end", m->connections(), (int)m->socks.size())); }
        for (auto& x : w.routers) for (auto& [port, to] : x->forwards) { const Machine* owner = nullptr; for (auto& m : w.machines) if (m->r == x.get() && addr_same_ip(m->ip4, to)) owner = m.get(); if (owner && !cut_off.count(owner)) wrong(strf("the router of %s still leads port %d to his PC", owner == h ? "Sam" : name_of(*owner), port)); }
        all.evenings++; all.minutes += seconds / 60; for (const BrokerSim& b : w.brokers) for (auto& [topic, body] : b.tape) for (const char* word : {"store", "Other Place", "bucket", "tiger", "192.168"}) if (topic.find(word) != std::string::npos || body.find(word) != std::string::npos) wrong(std::string("a broker can read ") + word);
    }
};
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IONBF, 0); const int many = argc > 1 ? std::atoi(argv[1]) : 60, first = argc > 2 ? std::atoi(argv[2]) : 1; g_say = argc > 3; Totals t; log_set_level(g_say ? LogLevel::Info : LogLevel::Error);
    for (g_evening = first; g_evening < first + many; g_evening++) { g_story.clear(); if (g_say) printf("evening %d\n", g_evening); auto e = std::make_unique<Evening>(g_evening, t); e->play(300); }
    printf("%d random evenings, %.0f minutes: %d attempts, %d got in (%.1f s on average, %.1f s at most when nothing was in the way), %d wrong passwords, %d rooms that were open already, %d stopped by what else happened; %d cables pulled or routers restarted; %d looks at the list\n", t.evenings, t.minutes, t.tries, t.in, t.in ? t.sum / t.in : 0, t.worst, t.wrong_ones, t.twice, t.disturbed, t.breaks, t.lists);
    for (auto& [text, n] : t.texts) printf("  %4d x %s...\n", n, text.c_str());
    puts("evenings ok");
}
