#include "net/node.h"
#include <cmath>
namespace bf::net {
constexpr f64 FIND = 20, FIND_ALONE = 40, CALL = 10;        // seconds until we give up: from the first meeting point on; when none answers; for a typed address
constexpr f64 DOUBT = 5;                                    // a room at home that is in the list but does not answer our Hello for this long has another password

void Node::derive(const std::string& text) { deriving = true; io.derive(text); }

// ================================================================ joining ================================================================
void Node::join(const NetRoom& r, u64 before) {
    room = r; room.name = room_name(r.name); if (room.open_to_all) room.password.clear(); number = before; begin(false); if (halted) return;
    look = std::make_unique<RoomWatch>(io, cfg, room.open_to_all && cfg.allow_internet); looking = room.open_to_all;       // a public room: only the list knows its keys. A private one: the list of the home network can tell that the password is wrong
    look->only = room_fold(room.name); if (!looking) derive(room_key_text(room.name, room.password));
    seek();
}
void Node::visit(const NetRoom& r, std::string_view address, HaulIn* in) {
    visiting = true; taking = in; room = r; room.name = room_name(r.name);
    if (room_fold(room.name).empty() || (!r.open_to_all && room_fold(r.password).empty())) { halted = true; status = why = "This room has a password. Type it as well."; final = true; set_state(NetState::Failed); return; }           // a public room needs only its name: the list knows the rest
    if (!address.empty()) return join_address(std::string(address.substr(0, address.find_first_of(" \t"))) + " " + room.name, r.password);
    join(room);
}
void Node::join_listed(const ListedRoom& r, std::string_view password) {
    room.password = std::string(password); begin(false); if (halted) return;
    if (r.note.locked) { look = std::make_unique<RoomWatch>(io, cfg, false); look->only = room_fold(r.note.name); }
    seek(); enter(r);
}
void Node::join_address(std::string_view text, std::string_view password) {
    while (!text.empty() && (u8)text.front() <= ' ') text.remove_prefix(1);
    const size_t gap = std::min(text.find_first_of(" \t"), text.size()); room.name = room_name(text.substr(gap)); room.password = std::string(password); text = text.substr(0, gap);          // "203.0.113.5:27500 Sam's store": address and name, the way that needs no meeting point at all
    while (!text.empty() && (u8)text.back() <= ' ') text.remove_suffix(1);
    bool bad = text.empty() || text.size() > 300; Addr a; std::string_view name = text;
    if (!bad && addr_parse(text, a)) { if (!a.port) a.port = HOST_PORT; if (addr_reach(a) == Reach::Bad) bad = true; else typed.push_back(a); }
    else if (!bad) {                                        // a name such as mypc.local or game.example.org:27500
        typed_port = HOST_PORT; if (const size_t c = name.rfind(':'); c != std::string_view::npos) { int port = 0; for (char ch : name.substr(c + 1)) port = ch >= '0' && ch <= '9' && port < 100000 ? port * 10 + ch - '0' : 1000000; if (port < 1 || port > 65535) bad = true; typed_port = (u16)port; name = name.substr(0, c); }
        bool dot = false; for (char ch : name) { dot = dot || ch == '.'; if (!((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '.' || ch == '-')) bad = true; } if (!dot && name != "localhost") bad = true;
    }
    typed_text = std::string(name);
    if (bad) { halted = true; status = why = "That is not an address. It looks like 192.168.1.5 or 192.168.1.5:27500."; set_state(NetState::Failed); return; }
    begin(false); if (halted) return;
    look = std::make_unique<RoomWatch>(io, cfg, false); looking = room_fold(room.name).empty();
    if (!looking) derive(room_key_text(room.name, room.password)); else for (const Addr& t : typed) look->ask_at(t);
    if (typed.empty()) typed_ticket = io.lookup(typed_text);
    seek();
}
void Node::seek() { Peer& p = peers[0]; p.used = true; p.since = now; io.random(p.secret.data(), 32); x25519_public(p.pub.data(), p.secret.data()); if (looking) set_state(NetState::Finding); describe(); }
void Node::enter(const ListedRoom& r) {                     // the list has it: now we know what the keys are made of
    if (r.note.locked && room_fold(room.password).empty()) return fail("This room has a password. Type it as well.");
    if (!visiting && other_version(r.note, cfg.build) && (!r.note.locked || r.note.version.empty())) { room.open_to_all = !r.note.locked; return fail_other(r.note.host, r.note.version, r.note.flags); }         // a room with a password: the host says more, but only to somebody who knows it
    looking = false; known = true; began = now; number = r.note.id; room.name = r.note.name; room.open_to_all = !r.note.locked; if (!r.note.locked) room.password.clear();
    if (r.home && r.at) typed.insert(typed.begin(), r.at);
    if (!r.note.locked) look.reset();
    derive(r.note.locked ? room_key_text(room.name, room.password) : room_key_text(r.note.bits)); describe();
}
void Node::choose_room() {                                  // which room of the list was meant?
    auto exact = [&](const ListedRoom& r) { for (const Addr& a : typed) if (addr_same_ip(a, r.at) && a.port == r.at.port) return true; return false; };
    auto shut = [&](const ListedRoom& r) { return typed_text.empty() && r.note.locked; };   // only the name was typed, and the room at home that is called so has a password: say so, unless a public one turns up
    auto fits = [&](const ListedRoom& r) { if (typed_text.empty()) return (r.home || !r.note.locked) && room_fold(r.note.name) == room_fold(room.name); if (r.asked) return true; for (const Addr& a : typed) if (r.home && (addr_same_ip(a, r.at) || (mine(a) && mine(r.at)))) return true; return false; };
    auto worth = [&](const ListedRoom& r) { return (shut(r) ? -64 : 0) + (exact(r) ? 32 : 0) + (r.note.id == number ? 16 : 0) + (other_version(r.note, cfg.build) ? 0 : 8) + (r.home ? 4 : 0) + (r.note.players < r.note.places ? 2 : 0); };
    const ListedRoom* best = nullptr; for (const ListedRoom& r : look->rooms) if (fits(r) && (!best || worth(r) > worth(*best))) best = &r;
    if (best && (exact(*best) || best->note.id == number || (typed_text.empty() ? (best->home && !shut(*best)) || (look->reached > 0 && now - look->reached > (number ? 4 : 1.5)) || (shut(*best) && now - began > 4) : now - began > 1))) return enter(ListedRoom(*best));       // otherwise wait a moment, a better one may turn up: a host who has just spoken answers after three seconds
    if (typed_text.empty()) { if ((look->reached > 0 && now - look->reached > FIND) || now - began > FIND_ALONE) fail(not_found()); return; }
    if (now - began > CALL) fail("No answer from " + typed_text + ". " + (!typed.empty() && nearby(typed[0]) ? "Check the address, and that the other player's room is open. The room name and password work without an address." : "A typed address works only in the same home. Type the room name and password instead."));
}
std::string Node::not_found() const {
    if (first_ready > 0 || (look && look->reached > 0) || !cfg.allow_internet)
        return known ? "The host of this room does not answer. Perhaps the room has just been closed." : room.open_to_all ? "No public room with this name is open. If it has a password, type that, too. Otherwise check the name with the host." : "No open room with this name and password. Check both with the host, and that the room is still open.";
    return any_internet || nat != Nat::Unknown ? "The meeting points on the internet do not answer. Some networks block them. Try again in a minute, or from another network." : "No internet connection, and no such room in your home network. Check your connection and try again.";
}
void Node::finding_step() {
    Peer& p = peers[0]; if (state == NetState::Failed) return; if (p.link.started()) { look.reset(); return; }
    if (typed_ticket >= 0) { std::vector<Addr> l; const int r = io.lookup_done(typed_ticket, l); if (r) { typed_ticket = -1; for (const Addr& a : l) if (typed.size() < 4) { typed.push_back(with_port(a, typed_port)); if (looking) look->ask_at(typed.back()); } if (r < 0) return fail("No computer called " + typed_text + " was found. Check the spelling, or type the room name and password instead."); } }
    if (look) { look->step(); if (looking) return choose_room(); }
    if (!ready) return;
    if (now >= hello_at) {                                  // the home network, and every address we were given
        static constexpr f64 gaps[] = {.15, .35, .5}; hello_at = now + (hellos < 3 ? gaps[hellos] : 1.); hellos++; const Signal s = note_for(Signal::Hello, 0, &p); Via v; v.shout = true; send_signal(s, v);
        for (const Addr& a : typed) { Via t; t.from = a; send_signal(s, t); }
    }
    if (now >= broker_hello_at) {                           // the meeting points
        bool sent = false; const Signal s = note_for(Signal::Hello, 0, &p); for (size_t i = 0; i < brokers.size(); i++) if (brokers[i].ready) { Via v; v.broker = (int)i; send_signal(s, v); sent = true; }
        if (sent) broker_hello_at = now + (broker_hellos++ < 3 ? 1.5 : 3.);
    }
    if (look) for (const ListedRoom& r : look->rooms) if (r.home && r.note.locked && !other_version(r.note, cfg.build) && room_fold(r.note.name) == room_fold(room.name)) {
        if (doubt_at <= 0) { doubt_at = now; typed.push_back(r.at); }                        // there it is. With the right password it answers within a second
        if (now - std::max(doubt_at, ready_at) > DOUBT && (!cfg.allow_internet || (first_ready > 0 ? now - first_ready > 3 : now - ready_at > 2 * DOUBT))) return fail("That password does not open " + quoted(r.note.name) + ". Check it with the host.");
    }
    const f64 since = now - std::max(began, ready_at);
    if (known && !typed.empty() ? since > (room.open_to_all ? CALL : FIND) : (first_ready > 0 && now - first_ready > FIND) || since > (cfg.allow_internet ? FIND_ALONE : FIND)) fail(not_found());       // the first: a room that was heard in this home a moment ago
}

// ================================================================ hosting ================================================================
void Node::host(const NetRoom& r) {
    room = r; room.name = room_name(r.name); if (room.open_to_all) room.password.clear(); begin(true); if (halted) return;
    about = RoomNote{}; about.protocol = NET_PROTOCOL; about.build = cfg.build; about.version = cfg.version; about.locked = !room.open_to_all; about.name = room.name; about.host = cfg.player_name; io.random(closer.data(), closer.size()); about.proof = proof_of(closer);
    if (room.open_to_all) { io.random(&about.bits, 8); about.bits &= 0xFFFFFFFFFFull; }      // new ones every time: who was here once does not get in for ever
    about.id = number = room_id(about); derive(room.open_to_all ? room_key_text(about.bits) : room_key_text(room.name, room.password)); describe();
}
bool Node::guests() const { for (const Peer& p : peers) if (p.used && p.joined && !p.gone_at) return true; return false; }
void Node::opening_step() {
    if (const bool g = room.open_to_all && gives(); g != says_gives) { says_gives = g; for (Broker& b : brokers) if (b.ready) soon(b, 0); }          // our files have been counted by now: the list shall know
    if (!told) { int n = 1; for (const Peer& p : peers) n += p.used && p.joined && !p.gone_at; tell(n, 0, about.map); told = false; }
    for (size_t i = 0; i < brokers.size(); i++) {
        Broker& b = brokers[i]; if (!b.ready || now < b.tell_at) continue;
        if (room.open_to_all) { const auto d = sealed(about); b.tell_at = now + (b.m.publish(io, list_topic(), d.data(), d.size()) ? 13 + 4 * dice.f01() : 1); }
        else { Via v; v.broker = (int)i; ask(v, 0); b.tell_at = b.told < 2 ? now + .8 : 1e30; }
        b.told_at = now; b.told++;
    }
    if (!room.open_to_all && asks < 4 && now >= ask_at) { static constexpr f64 gaps[] = {.3, .6, .7, 0}; ask_at = now + gaps[asks++]; Via v; v.shout = true; ask(v, 0); }
    for (Doubt& d : doubts) if (now >= d.at) { d.at = now + .5; d.tries++; ask(d.v, d.from); }
    std::erase_if(doubts, [](const Doubt& d) { return d.tries >= 5; });
    if (!early.empty() && now >= settle_at) { std::vector<Early> in; in.swap(early); for (const Early& e : in) on_signal(e.s, e.v); }
}

// ---- is this room open somewhere else already? ----
// A new host asks on the room's own meeting place. When two hosts have the same room open, only the one with the smaller number decides who stays, and tells
// the other one: so they always agree, however late a message comes. Whoever has guests stays, then the older one.
void Node::ask(const Via& v, u64 to) { Signal s = signal(Signal::Ask, to); s.age = (u32)std::min((now - began) * 1000, 4e9); s.slot = guests() ? 1 : 0; send_signal(s, v); }
void Node::rival(const Signal& s, const Via& v) {
    if (room.open_to_all || state == NetState::Failed || (s.to && s.to != id)) return;       // the keys of a public room are new every time: nobody else can have it open
    if (s.kind == Signal::Taken) { if (s.to && !guests()) give_way(); return; }
    std::erase_if(asked_back, [&](const Asked& a) { return now - a.at > .1; }); for (const Asked& a : asked_back) if (a.from == s.from && a.broker == v.broker && a.direct == (s.to != 0)) return;
    if (asked_back.size() >= 32) return;
    asked_back.push_back({s.from, v.broker, now, s.to != 0});
    if (s.from < id) return ask(v, s.from);                 // he decides, and has to know about us
    if (std::find(beaten.begin(), beaten.end(), s.from) == beaten.end()) {
        if (s.protocol == NET_PROTOCOL) {
            const bool his = s.slot != 0; const f64 older = (now - began) - s.age * .001;
            if (his && guests()) return;                    // both are playing already, better leave it at that
            if (his || (!guests() && older < -2)) {
                if (s.to) return give_way();                // our number is in it, and that is new for every opening: he is here now
                for (const Doubt& d : doubts) if (d.from == s.from) return;
                if (doubts.size() < 16) doubts.push_back({s.from, v, now, 0});                  // this may be an old note that comes once more. Whoever is really here answers
                return;
            }
        }
        if (beaten.size() < 1000) beaten.push_back(s.from);
        std::erase_if(doubts, [&](const Doubt& d) { return d.from == s.from; });
    }
    send_signal(signal(Signal::Taken, s.from), v);
}
void Node::turn_away(const char* text) {                    // everybody who is still on the way in: without a word he would go on looking for a way to a room that is gone
    for (Peer& p : peers) if (p.used && p.link.started() && !p.joined && !p.gone_at) { Signal s = signal(Signal::Refuse, p.id); s.text = text; spread(s, p, true); done_by = std::max(done_by, now + .15); }
}
void Node::give_way() {
    turn_away(ELSEWHERE); say_closed(); taken = true; fail("This room is already open.");
}

// ---- our line in the list ----
std::vector<u8> Node::sealed(const RoomNote& n) { RoomNote a = n; if (a.kind == RoomNote::Open) a.flags = !a.locked && gives() ? NOTE_GIVES : 0; std::array<u8, 12> nonce; io.random(nonce.data(), 12); return note_seal(a, nonce); }          // a public room says in the list that it can hand on its version. One with a password says it only to somebody who knows it
void Node::soon(Broker& b, f64 delay) { b.tell_at = std::min(b.tell_at, std::max(now + delay, b.told_at + 3)); }
void Node::tell(int players, int wave, int map) {
    if (!hosting) return;
    players = std::clamp(players, 1, MAX_PLAYERS); wave = std::clamp(wave, 0, 9999); told = true; if (about.players == players && about.wave == wave && about.map == map) return;
    about.players = players; about.wave = wave; about.map = (u8)map; if (room.open_to_all) for (Broker& b : brokers) if (b.ready) soon(b, 0);
}
void Node::on_note(const Via& v, const u8* d, size_t n) {   // somebody looks at the list
    if (!hosting || !ready || closing || now < settle_at) return;
    RoomNote q; if (!note_open(d, n, q) || q.kind != RoomNote::Ask) return;
    if (v.broker >= 0) { if (room.open_to_all) soon(brokers[(size_t)v.broker], .4 * dice.f01()); return; }        // a little later or earlier, so that not all rooms of the world answer at once
    if (now < answer_at || !(addr_near(addr_reach(v.from)) || nearby(v.from)) || std::find(answered.begin(), answered.end(), q.token) != answered.end()) return;       // only for the own home. A question comes by several ways, one answer is enough
    answer_at = now + .03; answered[answered_turn++ % answered.size()] = q.token;
    std::erase_if(lookers, [&](const Looker& l) { return l.at == v.from || now - l.when > 60; }); if (lookers.size() >= 16) lookers.erase(lookers.begin()); lookers.push_back({v.from, now});
    RoomNote a = about; a.token = q.token; const auto b = sealed(a); const int k = v.sock >= 0 && v.sock != home.ear ? v.sock : sock_for(v.from); if (k >= 0 && v.from.port) io.udp_send(k, v.from, b.data(), b.size());
    home.shout(io, sock4, b, true);
}
bool Node::say_closed() {
    if (!ready || !about.id) return false;
    RoomNote c; c.kind = RoomNote::Closed; c.id = about.id; c.proof = closer; const auto b = sealed(c); bool sent = false;
    if (room.open_to_all) for (Broker& m : brokers) if (m.ready && m.told) sent = m.m.publish(io, list_topic(), b.data(), b.size()) || sent;
    to_lookers(b); return sent;
}
void Node::to_lookers(const std::vector<u8>& b) {           // everybody at home who has the list open
    bool any = false; for (const Looker& l : lookers) if (now - l.when < 60) { any = true; if (const int k = sock_for(l.at); k >= 0) io.udp_send(k, l.at, b.data(), b.size()); }          // straight to each of them as well: some Wi-Fi swallows what is meant for everybody
    if (any) home.shout(io, sock4, b, true);
}
// The host has another name. The number of a line in the list is made of everything that nobody else may change, his name included: so the old line closes and a new
// one opens in the same moment. The keys of the room stay as they are, and whoever has just clicked on the old line gets in all the same.
void Node::new_line() {
    if (!hosting || !about.id || state == NetState::Failed) return;
    say_closed(); about.host = cfg.player_name; io.random(closer.data(), closer.size()); about.proof = proof_of(closer); about.id = number = room_id(about); if (!ready) return;
    if (room.open_to_all) for (Broker& b : brokers) if (b.ready) b.tell_at = now;
    to_lookers(sealed(about));
}

// ================================================================ what the player reads ================================================================
void Node::describe() {
    if (closing) return;
    std::string t;
    if (hosting && (state == NetState::Starting || (state == NetState::Hosting && now < settle_at && !guests()))) t = "Opening the room...";
    else if (state == NetState::Starting) t = "Preparing...";
    else if (hosting) {
        const Peer* q = nullptr; for (const Peer& p : peers) if (p.used && p.link.started() && !p.gone_at && (p.joined ? p.interrupted : p.fresh)) q = &p;
        const bool players = guests();
        if (q && q->interrupted) t = "The connection to " + who(q->name) + " is interrupted. Trying to get it back...";
        else if (q) t = now - q->since < 3 ? who(q->name) + " is joining..." : relay_allowed(*q) ? who(q->name) + " is joining. No direct way through the routers, trying the relay..." : who(q->name) + " is joining. The routers are difficult, trying more ways...";
        else if (!cfg.allow_internet) t = players ? "Ready. More players in your home network can join." : "Waiting for players in your home network.";
        else if (online()) t = players ? "Ready. More players can join." : !last_text.empty() ? last_text : room.open_to_all ? "Ready. Anyone can join this room." : "Ready. Your friend types the room name and password to join.";
        else t = now - began < 8 ? "Connecting to the internet..." : "No internet connection. Only players in your home network can join.";
        if (!last_text.empty() && players) last_text.clear();
        giving.clear(); if (now - gave_at < 6) giving = gave; for (const Peer& p : desk) if (p.used && p.visit && !p.gone_at && !p.visit->done && p.visit->out.percent >= 0) giving = who(p.name) + strf(p.visit->map ? " is getting the map from you, %d %%." : " is getting your version, %d %%.", p.visit->out.percent);
        if (!giving.empty() && !(q && q->interrupted)) t = giving;
    } else {
        const Peer& p = peers[0];
        if (state == NetState::Finding) {
            const bool reached = first_ready > 0 || (looking && look && look->reached > 0); const f64 waiting = now - (first_ready > 0 ? first_ready : reached ? look->reached : began);
            if (!typed_text.empty() && (looking || !known)) t = "Calling " + typed_text + "...";
            else if (known) t = waiting < 6 ? "Knocking at " + quoted(room.name) + "..." : "The host does not answer yet. Trying again...";
            else if (reached || room.open_to_all) t = waiting < 6 ? "Looking for the room..." : room.open_to_all ? "Still looking. Does the host have the room open?" : "Still looking. Are name and password right, and does the host have the room open?";
            else t = now - began < 5 || !cfg.allow_internet ? "Looking in your home network..." : "Looking in your home network. The internet does not answer yet...";
        }
        else if (state == NetState::Punching) t = "Found the game of " + who(p.name) + ". " + (now - p.since < 3 ? "Connecting directly..." : relay_allowed(p) ? "No direct way through the routers, trying the relay..." : "The routers are difficult, trying more ways...");
        else if (state == NetState::Connected) t = p.interrupted ? "The connection to " + who(p.name) + " is interrupted. Trying to get it back..." : p.best >= 0 && p.paths[(size_t)p.best].broker >= 0 ? "Connected to " + who(p.name) + " through a relay. It may feel a little slower." : p.best >= 0 && p.paths[(size_t)p.best].rank == 0 ? "Connected to " + who(p.name) + " in your home network." : "Connected " + std::string(p.best >= 0 ? "directly to " : "to ") + who(p.name) + ".";
        else return;
    }
    status = std::move(t);
}
} // namespace bf::net
