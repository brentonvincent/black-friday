// Black Friday - the front door: net.h on top of a Node that runs on its own thread, so that a slow frame never delays an acknowledgement and a slow
// network never delays a frame. Both sides only exchange queues and a snapshot of the state under one lock. The list of open rooms has a thread of its own.
#include "net/node.h"
#include "net/visit.h"
#include <atomic>
#include <mutex>
#include <thread>
namespace bf {
namespace {
struct Order { enum Kind : u8 { Send, Kick, Name, Voice } kind = Send; int peer = 0, slot = -1; NetChannel channel = NetChannel::Unreliable; std::vector<u8> data; };
struct Engine {
    net::RealIo io; NetConfig cfg; bool hosting = false; NetRoom room; std::string address, password; std::unique_ptr<net::ListedRoom> listed; u64 install = 0; std::thread thread; std::vector<std::shared_ptr<Engine>> before;             // room, address or listed: what to open or join. before: older ones that still say goodbye; they hold our port until they are done
    std::mutex mu; std::vector<Order> orders; f64 first_order = 0; std::vector<NetEvent> events; NetState state = NetState::Starting; std::string status, lan, facts, giving; NetOther other; NetPeerInfo info[MAX_PLAYERS]; int slot = 0; bool taken = false; u64 number = 0; std::atomic<u32> note{0}; std::atomic<bool> stop{false}, over{false};             // number: of the room in the list. note: what net_room_note() said last
    void run();
};
struct Lookout {                                            // the list behind the Join screen. Its connections to the brokers live as long as the screen is open
    net::RealIo io; NetConfig cfg; std::thread thread; std::shared_ptr<Lookout> before; std::mutex mu; std::vector<net::ListedRoom> rooms; std::string text; std::atomic<bool> stop{false}, over{false};
    void run();
};
std::shared_ptr<Engine> g_engine; std::mutex g_talk_mu; Engine* g_talk = nullptr; std::atomic<void (*)(int, const u8*, size_t, f64)> g_sink{nullptr}; std::vector<std::shared_ptr<Engine>> g_closing; std::string g_offline = "Offline"; NetState g_offline_state = NetState::Idle; NetRoom g_offline_room; NetOther g_offline_other; std::mutex g_gift_mu; std::shared_ptr<net::HaulSource> g_gift; u64 g_last_number = 0; std::string g_last_name;             // g_last_*: the room we were in last, to find the very same one again among others of this name
std::shared_ptr<Lookout> g_watch, g_watched;                // the second: just switched off. What it saw stays good for a while

} // namespace
u64 net::stored_install() {                                      // a random number, nothing about the PC or its owner; lets a host recognise somebody who comes back
    const std::string path = user_dir() + "net_id"; std::vector<u8> b; u64 v = 0; bool ok = file_read(path, b) && b.size() >= 16;
    for (size_t i = 0; ok && i < 16; i++) { const u8 c = b[i]; const int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1; ok = d >= 0; v = v << 4 | (u64)(d & 15); }
    if (ok && v) return v;
    v = os_random_u64() | 1; const std::string t = strf("%016llx\n", (unsigned long long)v); file_write(path, t.data(), t.size()); return v;
}
namespace {
void Engine::run() {
    for (auto& e : before) if (e->thread.joinable()) e->thread.join();
    before.clear();
    {
        net::Node node(io, cfg, install); if (hosting) node.host(room); else if (listed) node.join_listed(*listed, password); else if (!address.empty()) node.join_address(address, password); else node.join(room, number);
        std::vector<Order> now_orders; bool closing = false;
        for (;;) {
            if (stop && !closing) { closing = true; node.shut(); }
            {
                std::unique_lock lk(mu); f64 wait_more = orders.empty() ? 0 : first_order + .001 - time_now(); if (wait_more > 0) { lk.unlock(); io.wait(wait_more); lk.lock(); }        // the messages of one frame come in a row: put them into the same packet
                now_orders.swap(orders);
            }
            for (Order& o : now_orders) if (!closing) { const std::string_view text{(const char*)o.data.data(), o.data.size()}; if (o.kind == Order::Send) node.send(o.peer, o.channel, o.data.data(), o.data.size(), o.slot); else if (o.kind == Order::Kick) node.kick(o.peer, text); else if (o.kind == Order::Voice) node.talk(o.data.data(), o.data.size()); else node.rename(o.peer, text); }
            now_orders.clear(); if (hosting) { std::lock_guard lk(g_gift_mu); node.gift = g_gift; } if (const u32 n = note) node.tell((int)(n & 255), (int)(n >> 8 & 0xFFFF), (int)(n >> 24));
            const auto sink = g_sink.load(); node.voice_on = sink != nullptr; node.step(); for (const net::Node::Voice& v : node.voices) if (sink && !stop) sink(v.player, v.data.data(), v.data.size(), v.at);
            node.voices.clear();
            {
                std::lock_guard lk(mu); state = node.state; taken = node.taken; number = node.number; if (status != node.status) status = node.status;
                if (giving != node.giving) giving = node.giving;
                if (node.other.yes && !other.yes) other = node.other;
                if (room.name != node.room.name || room.password != node.room.password || room.open_to_all != node.room.open_to_all) room = node.room;
                for (NetEvent& e : node.events) events.push_back(std::move(e));
                node.events.clear();
                if (events.size() > 20000) std::erase_if(events, [](const NetEvent& e) { return e.type == NetEvent::Message && e.channel == NetChannel::Unreliable; });       // nobody pumps: at least do not eat the memory
                slot = node.my_slot(); for (int i = 0; i < MAX_PLAYERS; i++) { info[i] = node.info(i); info[i].install = node.peer_install(i); info[i].silent_s = (f32)node.silent_for(i); }
                lan = node.lan_address(); if (state == NetState::Connected || state == NetState::Hosting || state == NetState::Failed) facts = node.diagnosis();
            }
            if (closing && node.finished()) break;
            io.wait(std::min(.25, node.wake_at() - time_now()));
        }
    }
    over = true;
}
void Lookout::run() {
    if (before) { if (before->thread.joinable()) before->thread.join(); before.reset(); }
    if (!stop) {
        net::RoomWatch w(io, cfg, cfg.allow_internet); { std::lock_guard lk(mu); w.rooms = rooms; }          // what the screen showed a moment ago
        while (!stop) { w.read(); w.step(); { std::lock_guard lk(mu); rooms = w.rooms; text = w.text(); } io.wait(std::min(.25, w.wake_at() - time_now())); }
    }
    over = true;
}
std::vector<net::ListedRoom> known_rooms() {                // the list as it is, or as it was when the Join screen closed
    Lookout* w = g_watch ? g_watch.get() : g_watched.get(); if (!w) return {};
    std::vector<net::ListedRoom> r; { std::lock_guard lk(w->mu); r = w->rooms; }
    net::list_age(r, time_now()); return r;
}
void register_exit() { static bool done = false; if (!done) { done = true; std::atexit(net_shutdown); } }
bool refuse(std::string why, NetRoom room = {}) { net_close(); g_offline = std::move(why); g_offline_state = NetState::Failed; g_offline_room = std::move(room); return false; }
bool open(const NetConfig& c, bool hosting, NetRoom room, std::string address = {}, std::string password = {}, const net::ListedRoom* listed = nullptr) {
    net_close(); auto e = std::make_shared<Engine>(); e->cfg = c; e->hosting = hosting; e->room = std::move(room); e->address = std::move(address); e->password = std::move(password); if (listed) e->listed = std::make_unique<net::ListedRoom>(*listed);
    e->number = !hosting && e->room.open_to_all && net::room_fold(e->room.name) == g_last_name ? g_last_number : 0; e->install = c.install ? c.install : net::stored_install(); e->status = "Preparing..."; e->before = std::move(g_closing); g_closing.clear(); register_exit();
    try { e->thread = std::thread([p = e.get()] { p->run(); }); } catch (...) { g_closing = std::move(e->before); g_offline = "The system is out of threads. Close some programs and try again."; g_offline_state = NetState::Failed; return false; }
    g_engine = std::move(e); { std::lock_guard lk(g_talk_mu); g_talk = g_engine.get(); } return true;
}
void post(Engine* e, Order o) { if (!e) return; bool first; { std::lock_guard lk(e->mu); first = e->orders.empty(); if (first) e->first_order = time_now(); e->orders.push_back(std::move(o)); } if (first) e->io.wake(); }
void post(Order o) { post(g_engine.get(), std::move(o)); }
} // namespace

static NetRoom tidy(const NetRoom& r) { NetRoom t; t.name = net::room_name(r.name); t.open_to_all = r.open_to_all; if (!r.open_to_all) t.password = net::clean_text(r.password, net::PASSWORD_MAX, net::PASSWORD_MAX * 4); return t; }
bool net_host(const NetConfig& c, const NetRoom& r) { std::string why; if (!net_room_check(r, &why)) return refuse(why, tidy(r)); return open(c, true, tidy(r)); }
bool net_join(const NetConfig& c, const NetRoom& r) {
    if (net_is_address(r.name)) return net_join_address(c, r.name, r.open_to_all ? std::string_view() : std::string_view(r.password));
    std::string why; const NetRoom t = tidy(r); if (!net_room_check(r, &why)) return refuse(why, t);
    net_close(); if (!t.open_to_all) return open(c, false, t);
    const std::vector<net::ListedRoom> l = known_rooms(); const net::ListedRoom* hit = nullptr; int n = 0; const f64 now = time_now();             // the Join screen may have it already, then there is no need to search once more
    for (const net::ListedRoom& x : l) if (!x.note.locked && net::room_fold(x.note.name) == net::room_fold(t.name)) { n++; hit = &x; if (x.note.id == g_last_number) { n = 1; break; } }
    return open(c, false, t, {}, {}, n == 1 && now - std::max(hit->seen_net, hit->seen_home) < 20 && !net::other_version(hit->note, c.build) ? hit : nullptr);
}
bool net_join(const NetConfig& c, u64 id, std::string_view password) {
    for (const net::ListedRoom& r : known_rooms()) if (r.note.id == id) {
        const NetRoom room = tidy({r.note.name, std::string(password.substr(0, 400)), !r.note.locked});
        if (r.note.locked && net::room_fold(room.password).empty()) return refuse("This room has a password. Ask the host for it.", room);
        if (net::other_version(r.note, c.build) && (!r.note.locked || r.note.version.empty())) {          // no need to knock there. With a password we do: only somebody who knows it learns more
            refuse(net::OTHER_VERSION, room); NetOther& o = g_offline_other; o.yes = true; o.host = r.note.host; o.room = room; if (r.note.version.empty() || c.version.empty()) return false;
            o.version = r.note.version; const int k = net::version_order(o.version, c.version); o.newer = k > 0; o.older = k < 0; o.gives = o.newer && (r.note.flags & net::NOTE_GIVES); return false;
        }
        return open(c, false, room, {}, room.password, &r);
    }
    return refuse("This room is not open any more.");
}
bool net_join_address(const NetConfig& c, std::string_view address, std::string_view password) { return open(c, false, {}, address.empty() ? " " : std::string(address.substr(0, 400)), std::string(password.substr(0, 400))); }
void net_rooms_watch(bool on, const NetConfig& c) {         // never waits: a list that is switched off ends on its own thread
    if (g_watch && (!on || g_watch->cfg.allow_internet != c.allow_internet || g_watch->cfg.override_broker != c.override_broker)) { g_watch->stop = true; g_watch->io.wake(); g_watched = std::move(g_watch); g_watch.reset(); }
    if (!on || g_watch) return;
    auto w = std::make_shared<Lookout>(); w->cfg = c; w->rooms = known_rooms(); w->text = "Looking for open rooms..."; w->before = std::move(g_watched); g_watched.reset(); register_exit();
    try { w->thread = std::thread([p = w.get()] { p->run(); }); } catch (...) { g_watched = std::move(w->before); return; }
    g_watch = std::move(w);
}
std::vector<NetRoomInfo> net_rooms() {
    if (!g_watch) return {};
    std::vector<net::ListedRoom> r = known_rooms(); if (g_engine && g_engine->hosting) { u64 own; { std::lock_guard lk(g_engine->mu); own = g_engine->number; } std::erase_if(r, [&](const net::ListedRoom& x) { return x.note.id == own; }); }
    return net::list_for_screen(r, g_watch->cfg.build, g_watch->cfg.version);
}
std::string net_rooms_text() { if (!g_watch) return {}; std::lock_guard lk(g_watch->mu); return g_watch->text; }
void net_room_note(int players, int wave, int map) { if (!g_engine) return; const u32 n = (u32)std::clamp(players, 1, MAX_PLAYERS) | (u32)std::clamp(wave, 0, 9999) << 8 | (u32)std::clamp(map, 0, 255) << 24; if (g_engine->note.exchange(n) != n) g_engine->io.wake(); }
NetRoom net_room() { if (!g_engine) return g_offline_room; std::lock_guard lk(g_engine->mu); return g_engine->room; }
NetOther net_other() { if (!g_engine) return g_offline_other; std::lock_guard lk(g_engine->mu); NetOther o = g_engine->other; if (o.yes) { o.room = g_engine->room; o.at = g_engine->address; } return o; }
NetOther net_here() { NetOther o; if (!g_engine || g_engine->hosting) return o; std::lock_guard lk(g_engine->mu); o.yes = g_engine->state == NetState::Connected; o.host = g_engine->info[0].name; o.version = g_engine->cfg.version; o.room = g_engine->room; o.at = g_engine->address; return o; }
void net_give(std::shared_ptr<net::HaulSource> from) { { std::lock_guard lk(g_gift_mu); g_gift = std::move(from); } if (g_engine) g_engine->io.wake(); }
std::string net_giving() { if (!g_engine) return {}; std::lock_guard lk(g_engine->mu); return g_engine->giving; }
bool net_room_taken() { if (!g_engine) return false; std::lock_guard lk(g_engine->mu); return g_engine->taken; }
static void finish_closing(bool wait) { std::erase_if(g_closing, [&](const std::shared_ptr<Engine>& e) { if (!wait && !e->over) return false; if (e->thread.joinable()) e->thread.join(); return true; }); }
void net_close() {                                          // returns at once; the old engine says goodbye and tidies up the router on its own thread
    g_offline = "Offline"; g_offline_state = NetState::Idle; g_offline_room = {}; g_offline_other = {}; if (!g_engine) return;
    { std::lock_guard lk(g_talk_mu); g_talk = nullptr; }
    { std::lock_guard lk(g_engine->mu); if (g_engine->number) { g_last_number = g_engine->number; g_last_name = net::room_fold(g_engine->room.name); } }
    g_engine->stop = true; g_engine->io.wake(); g_closing.push_back(std::move(g_engine)); g_engine.reset(); finish_closing(false);
}
void net_shutdown() {
    net_visit_end(false, true);
    net_rooms_watch(false); if (g_watched) { if (g_watched->thread.joinable()) g_watched->thread.join(); g_watched.reset(); }
    net_close(); finish_closing(true);
}
void net_pump(std::vector<NetEvent>& out) { if (!g_closing.empty()) finish_closing(false); Engine* e = g_engine.get(); if (!e) return; std::lock_guard lk(e->mu); for (NetEvent& x : e->events) out.push_back(std::move(x)); e->events.clear(); }
static void send(int peer, NetChannel ch, int slot, const void* d, size_t n) { if (!g_engine || n > net::MESSAGE_MAX) { if (n > net::MESSAGE_MAX) LOGE("net_send: %zu bytes is more than a message may have", n); return; } Order o; o.peer = peer; o.channel = ch; o.slot = slot; o.data.assign((const u8*)d, (const u8*)d + n); post(std::move(o)); }
void net_send(int peer, NetChannel ch, const void* d, size_t n) { send(peer, ch, -1, d, n); }
void net_send_latest(int peer, int slot, const void* d, size_t n) { send(peer, NetChannel::Unreliable, slot, d, n); }
void net_broadcast(NetChannel ch, const void* d, size_t n, int except) { for (int i = 0; i < MAX_PLAYERS; i++) if (i != except && net_peer(i).connected) net_send(i, ch, d, n); }
void net_voice(const void* d, size_t n) { if (n > 140) return; Order o; o.kind = Order::Voice; o.data.assign((const u8*)d, (const u8*)d + n); std::lock_guard lk(g_talk_mu); post(g_talk, std::move(o)); }
void net_voice_sink(void (*f)(int, const u8*, size_t, f64)) { g_sink = f; }
static void say(Order::Kind kind, int peer, std::string_view text) { Order o; o.kind = kind; o.peer = peer; o.data.assign(text.begin(), text.end()); post(std::move(o)); }
void net_kick(int peer, std::string_view reason) { say(Order::Kick, peer, reason); }
void net_rename(int peer, std::string_view name) { say(Order::Name, peer, name); }
NetState net_state() { if (!g_engine) return g_offline_state; std::lock_guard lk(g_engine->mu); return g_engine->state; }
std::string net_status_text() { if (!g_engine) return g_offline; std::lock_guard lk(g_engine->mu); return g_engine->status; }
NetPeerInfo net_peer(int peer) { if (!g_engine || peer < 0 || peer >= MAX_PLAYERS) return {}; std::lock_guard lk(g_engine->mu); return g_engine->info[peer]; }
int net_my_slot() { if (!g_engine) return 0; std::lock_guard lk(g_engine->mu); return g_engine->slot; }
std::string net_lan_address() { if (!g_engine) return {}; std::lock_guard lk(g_engine->mu); return g_engine->lan; }
std::string net_diagnosis() { if (!g_engine) return {}; std::lock_guard lk(g_engine->mu); return g_engine->facts; }
} // namespace bf
