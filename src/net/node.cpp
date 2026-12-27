#include "net/node.h"
#include <cmath>
namespace bf::net {
constexpr const char* STUNS = "stun.l.google.com:19302,stun.cloudflare.com:3478";
constexpr f64 SILENT = 2.5, LOST = 20, VISIT_LOST = 9, GIVE_UP = 45;             // seconds without a word until: repair starts, the player counts as gone (a visitor has nothing to lose and looks for the host anew: net/visit.cpp), an attempt ends
constexpr int UNSURE = 2; constexpr f64 UNHEARD = 8;        // so many places at most for people of whom we do not know yet whether they are here at all, and so long
constexpr f64 VOICE_PACE = 4000; constexpr size_t VOICE_MOST = 140, VOICE_THIN = 52;             // of one player's voice: bytes a second, in a packet, and in a packet that goes through a relay
constexpr f32 PACE = 40000, RELAY_PACE = 12000, RELAY_GAP = .1f;       // bytes a second; the relay gets at most ten packets a second, it is somebody else's machine
constexpr int SPRAY = 256, DUEL = 64, GUESSES = 2600;                  // ports opened behind a difficult router, and how many the other side tries. 256 of 64000 open: half of all attempts hit within 180 guesses, 99.9 % within 1750

static std::string hex64(u64 v) { return strf("%016llx", (unsigned long long)v); }

Node::Node(Io& i, const NetConfig& c, u64 inst) : io(i), cfg(c), install(inst) { u64 s; io.random(&s, 8); dice = Rng(s); cfg.player_name = clean_name(cfg.player_name); if (cfg.player_name.empty()) cfg.player_name = "Player"; }
Node::~Node() { halt(); if (mapper_started) mapper.stop(io); }
void Node::set_state(NetState s) { if (state == s) return; state = s; NetEvent e{}; e.type = NetEvent::StateChanged; events.push_back(std::move(e)); }
void Node::halt() {
    if (halted) return;
    halted = true; for (Broker& b : brokers) b.m.close(io); each([&](Peer& p) { for (int s : p.spray) io.close(s); p.spray.clear(); });
    if (mapper_started) { done_by = io.now() + mapper.stop(io); if (closing) mapper_started = false; }                   // after a failure step() goes on until the router has closed our port again
    look.reset(); home.close(io); for (int* s : {&sock4, &sock6}) if (*s >= 0) { io.close(*s); *s = -1; }
}
void Node::fail_other(const std::string& host, const std::string& version, u8 flags) {            // different versions: with everything that is known, so that the player reads what to do about it
    other = {}; other.yes = true; other.host = host; if (!cfg.version.empty()) other.version = version;
    if (!other.version.empty()) { const int o = version_order(other.version, cfg.version); other.newer = o > 0; other.older = o < 0; } other.gives = other.newer && (flags & NOTE_GIVES) && !room.open_to_all; other.takes = other.older && (flags & NOTE_TAKES); fail(OTHER_VERSION);
}
void Node::fail(std::string text) { if (state == NetState::Failed) return; LOGI("net: %s (%s)", text.c_str(), diagnosis().c_str()); status = why = std::move(text); set_state(NetState::Failed); halt(); }

void Node::begin(bool as_host) {
    hosting = as_host; halted = false; now = began = io.now(); io.random(&id, 8); id |= 1;
    const u16 want = cfg.port ? cfg.port : as_host ? HOST_PORT : (u16)0;
    sock4 = io.udp_open(4, want, false); if (sock4 < 0 && want) sock4 = io.udp_open(4, 0, false);                    // taken, perhaps by a second copy of the game
    sock6 = io.udp_open(6, sock4 >= 0 ? io.udp_port(sock4) : want, false); if (sock6 < 0) sock6 = io.udp_open(6, 0, false);
    home.open(io);
    if (sock4 < 0 && sock6 < 0) return fail("This computer has no working network. Check the cable or the Wi-Fi and try again.");
    brokers = broker_list(cfg);
    if (cfg.allow_internet) {
        for (auto& [h, p] : server_list(cfg.override_stun.empty() ? STUNS : cfg.override_stun)) { Stun s; s.host = h; s.port = p; stuns.push_back(std::move(s)); }
        if (hosting) { mapper.start(io, io.udp_port(sock4)); mapper_started = true; }
    }
    set_state(NetState::Starting); look_around(); describe();
}
// ================================================================ what we know about ourselves ================================================================
void Node::look_around() {
    look_at = now + 4; home.look(io);
    Addr a; Addr six; six.fam = 6; six.ip = {0x20, 0x01, 0x0d, 0xb8}; six.ip[15] = 1; six.port = 9;                      // example addresses: only the routing table is asked, nothing is sent
    main4 = io.source_for(addr4(192, 0, 2, 1, 9), a) && addr_reach(a) != Reach::Loopback ? a : Addr{}; main6 = sock6 >= 0 && io.source_for(six, a) && addr_reach(a) == Reach::Global ? a : Addr{};
}
bool Node::mine(const Addr& a) const { if (addr_reach(a) == Reach::Loopback) return true; for (const Iface& f : home.ifaces) if (addr_same_ip(f.addr, a)) return true; return false; }
bool Node::nearby(const Addr& a) const {
    if (mine(a) || addr_reach(a) == Reach::LinkLocal) return true;
    if (a.fam == 4 && addr_reach(a) == Reach::Global) return false;                          // a PC without a router: its neighbours are other customers of the provider, not the family
    for (const Iface& f : home.ifaces) { if (f.addr.fam != a.fam || f.loopback) continue; int bits = a.fam == 6 ? std::min<int>(f.prefix, 64) : f.prefix; if (bits < (a.fam == 6 ? 48 : 8)) continue; bool same = true; for (size_t i = 0; bits > 0 && same; i++, bits -= 8) { const u8 m = bits >= 8 ? 0xFF : (u8)(0xFF << (8 - bits)); same = (f.addr.ip[i] & m) == (a.ip[i] & m); } if (same) return true; }
    return false;
}
u8 Node::rank_of(const Addr& a) const { return nearby(a) ? 0 : 1; }
std::string Node::lan_address() const { return main4 && sock4 >= 0 ? addr_text(with_port(main4, io.udp_port(sock4))) : std::string(); }
bool Node::online() const { for (const Broker& b : brokers) if (b.ready) return true; for (const Stun& s : stuns) if (now - s.seen_at < 70) return true; return false; }
std::vector<Candidate> Node::my_candidates() {
    std::vector<Candidate> r; auto add = [&](Candidate::Kind k, const Addr& a) { if (!a || !a.port || r.size() >= MAX_CANDIDATES) return; for (const Candidate& c : r) if (addr_same_ip(c.addr, a) && c.addr.port == a.port) return; Candidate c; c.kind = k; c.addr = a; c.addr.scope = 0; r.push_back(c); };
    const u16 p4 = sock4 >= 0 ? io.udp_port(sock4) : (u16)0, p6 = sock6 >= 0 ? io.udp_port(sock6) : (u16)0;
    if (main4) add(Candidate::Own, with_port(main4, p4));
    if (main6) add(Candidate::Own, with_port(main6, p6));
    if (mapper.open()) add(Candidate::Opened, mapper.outside);
    for (const Stun& s : stuns) if (now - s.seen_at < 70) add(Candidate::Seen, s.seen);
    int extra = 0; for (const Iface& f : home.ifaces) { const Reach q = addr_reach(f.addr); if (f.loopback || f.container || (q != Reach::Private && q != Reach::Shared && q != Reach::Global) || (f.addr.fam == 6 && !p6)) continue; if (extra++ < 6) add(Candidate::Own, with_port(f.addr, f.addr.fam == 6 ? p6 : p4)); }
    if (r.empty() && p4) add(Candidate::Own, addr4(127, 0, 0, 1, p4));                       // no network at all: two copies on this PC still find each other
    return r;
}
void Node::route_facts() {                                  // Easy or difficult router? Two servers see the same port, or not.
    const Stun *a = nullptr, *b = nullptr; for (const Stun& s : stuns) if (now - s.seen_at < 70) { if (!a) a = &s; else if (!b) b = &s; }
    if (a && mine(a->seen)) { nat = Nat::Easy; port_last = a->seen.port; port_step = 0; return; }                          // no router in between
    if (!a || !b) { if (a) port_last = a->seen.port; return; }
    const bool same = a->seen.port == b->seen.port && addr_same_ip(a->seen, b->seen); nat = same ? Nat::Easy : Nat::Hard;
    const int step = (int)b->seen.port - (int)a->seen.port; port_step = same || std::abs(step) > 4000 ? (i16)0 : (i16)step; port_last = b->seen.port;
}

// ================================================================ outside helpers ================================================================
void Node::brokers_step() {
    bool dead = first_ready > 0; for (const Broker& b : brokers) dead = dead && !b.ready;       // our line was dead for a while. The router may have restarted, or have a new address
    for (size_t i = 0; i < brokers.size() && !halted; i++) {
        Broker& b = brokers[i]; const int news = b.step(io, now, inbox_of(id, hosting), hosting && room.open_to_all ? question_topic() : std::string());
        if (news < 0) LOGI("net: meeting point %zu went away", i + 1);
        if (news > 0) {
            if (first_ready <= 0) { first_ready = now; if (hosting && !room.open_to_all && !guests()) settle_at = now + CLAIM; }
            if (dead && mapper_started) mapper.again(io);
            dead = false; any_internet = true; b.tell_at = now; b.told_at = -1e9; b.told = 0; if (!hosting) broker_hello_at = 0;
            each([&](Peer& p) { if (p.used && p.link.started() && !p.gone_at) p.note_at = std::min(p.note_at, now); });
        }
        std::vector<std::vector<u8>> in; in.swap(b.m.inbox); Via v; v.broker = (int)i; for (auto& d : in) { if (halted) return; on_packet(v, d.data(), d.size()); }
    }
    brokers_wake(brokers, now);
}
void Node::stun_step() {
    if (sock4 < 0) return;
    bool hurry = false; each([&](const Peer& p) { if (p.used && p.link.started() && !p.gone_at && (!p.joined || p.interrupted)) hurry = true; });
    for (Stun& s : stuns) {
        if (now < s.next) continue;
        if (!s.addr) {
            if (s.ticket < 0) { Addr a; if (addr_parse(s.host, a)) s.addr = with_port(a, s.port); else { s.ticket = io.lookup(s.host); continue; } }
            else { std::vector<Addr> l; const int r = io.lookup_done(s.ticket, l); if (!r) continue; s.ticket = -1; for (const Addr& a : l) if (a.fam == 4 && !s.addr) s.addr = with_port(a, s.port); if (!s.addr) { s.next = now + 5; continue; } }
        }
        io.random(s.id.data(), 12); u8 q[STUN_REQUEST]; stun_request(s.id, q); io.udp_send(sock4, s.addr, q, sizeof q);
        const bool fresh = now - s.seen_at < 25; s.tries = fresh ? 0 : s.tries + 1; s.next = now + (fresh ? (hurry ? 5. : 20.) : std::min(.2 * (1 << std::min(s.tries, 6)), 10.));      // every 20 s also keeps our place in the router's table
    }
}

// ================================================================ notes: who and where we are ================================================================
static Key mark_of(u64 install, const Key& psk) { Sha256 h; h.add("copy v2", 7); h.add(&install, 8); h.add(psk.data(), psk.size()); return h.done(); }       // a host knows us again by the public half of this key: another one in every room, so nobody can follow us from one room to the next
std::string said(const std::string& who, const std::string& text) { for (const char* own : {OTHER_VERSION, REMOVED, NO_ROOM, ELSEWHERE, CLOSED, TWICE, AWAY, BROKE, BUSY, NOT_GIVING, IDLE}) if (text == own) return text; return who + " says: " + quoted(text); }
std::string Node::inbox_of(u64 who, bool host) const { return secret.topic + (host ? "/h" : "/" + hex64(who)); }      // the host has one well-known inbox, everybody else one with his number
Signal Node::signal(Signal::Kind k, u64 to) const { Signal s; s.kind = k; s.protocol = NET_PROTOCOL; s.build = cfg.build; s.version = cfg.version; s.from = id; s.to = to; s.mark = mark; s.flags = (u8)(visiting && k == Signal::Hello ? NOTE_VISIT : (gives() ? NOTE_GIVES : 0) | (hosting && cfg.takes && !room.open_to_all ? NOTE_TAKES : 0)); return s; }
Signal Node::note_for(Signal::Kind k, u64 to, const Peer* p) {
    Signal s = signal(k, to); s.seq = seq++; if (p) { s.pub = p->pub; s.slot = (u8)p->slot; }
    s.name = cfg.player_name; s.nat = nat; s.port_last = port_last; s.port_step = port_step; s.cand = my_candidates(); if (k == Signal::Answer) { s.room = room.name; s.password = room.password; }
    if (room.open_to_all && !(p && same_home(*p))) std::erase_if(s.cand, [](const Candidate& c) { return c.kind == Candidate::Own && addr_reach(c.addr) != Reach::Global; });         // strangers need our internet address to get here, but not to know what our home network looks like
    return s;
}
bool Node::same_home(const Peer& p) const {                 // seen from the internet he has the same address as we. Whoever is heard in the home network itself knows the way anyway
    for (const Candidate& c : p.theirs.cand) if (c.kind != Candidate::Own) { if (mapper.open() && addr_same_ip(c.addr, mapper.outside)) return true; for (const Stun& s : stuns) if (addr_same_ip(c.addr, s.seen)) return true; }
    return false;
}
void Node::send_signal(const Signal& s, const Via& v) {
    std::array<u8, 12> nonce; io.random(nonce.data(), 12); const std::vector<u8> b = signal_seal(secret.signal, s, nonce);
    if (v.broker >= 0) { brokers[(size_t)v.broker].m.publish(io, inbox_of(s.to, s.kind != Signal::Answer && s.kind != Signal::Refuse && s.kind != Signal::Again), b.data(), b.size()); return; }
    if (v.from && v.from.port) { const int k = v.sock >= 0 && v.sock != home.ear ? v.sock : sock_for(v.from); if (k >= 0) io.udp_send(k, v.from, b.data(), b.size()); }      // straight back: opens our own firewall for him
    if (v.shout) home.shout(io, sock4, b);                  // and loud as well, because his firewall lets in only this
}
void Node::spread(const Signal& s, const Peer& p, bool loud) {                               // every way we have. loud: also in the home network
    for (size_t i = 0; i < brokers.size(); i++) if (brokers[i].ready) { Via v; v.broker = (int)i; send_signal(s, v); }
    if (loud) { Via v; v.shout = true; if (p.best >= 0 && p.paths[(size_t)p.best].broker < 0) { v.sock = p.paths[(size_t)p.best].sock; v.from = p.paths[(size_t)p.best].to; } send_signal(s, v); }
}
void Node::note(Peer& p) { p.notes++; spread(note_for(hosting ? Signal::Answer : Signal::Hello, p.id, &p), p, !direct(p)); }              // tell the other side everything we know now
void Node::refuse(const Via& v, u64 to, std::string text) { if (now < refuse_at) return; refuse_at = now + .2; Signal s = signal(Signal::Refuse, to); s.text = std::move(text); s.name = cfg.player_name; send_signal(s, v); }

std::string Node::other_guest(const Signal& s) const {      // what the host reads when somebody with another version knocks
    const int o = s.version.empty() || cfg.version.empty() ? 0 : version_order(s.version, cfg.version); if (!o) return (s.name.empty() ? std::string("Somebody") : who(s.name)) + " tried to join with a different version of the game.";
    return who(s.name) + (o > 0 ? " has a newer" : " has an older") + " version of the game (" + s.version + ", yours is " + cfg.version + ").";
}

// ================================================================ a player ================================================================
Peer* Node::by_id(u64 want) { Peer* r = nullptr; each([&](Peer& p) { if (p.used && p.id == want && !p.gone_at) r = &p; }); return r; }
Peer* Node::by_index(int peer) { for (Peer& p : peers) if (p.used && p.joined && !p.gone_at && index_of(p) == peer) return &p; return nullptr; }
const Peer* Node::by_index(int peer) const { return const_cast<Node*>(this)->by_index(peer); }
void Node::drop(Peer& p) { for (int k : p.spray) io.close(k); p = Peer{}; }
bool Node::holds(int slot, u64 but, bool sure) const {      // is this slot of the match taken by anybody except this copy? sure: only people who are certainly here count
    for (const Peer& p : peers) if (p.used && !p.gone_at && p.slot == slot && p.install != but && (p.joined || (now - p.since < 15 && (p.fresh || !sure)))) return true;
    return false;
}
Peer* Node::place_for(const Signal& s, bool direct) {       // a slot in the match (1..3) and a place in our list. direct: he is certainly here now. Then he may take the place of somebody who perhaps is not
    int slot = 0; for (int k = 1; k < MAX_PLAYERS; k++) if (last_install[k] == s.install && !holds(k, s.install, direct)) slot = k;                    // back again: the same place as before
    for (int k = 1; k < MAX_PLAYERS && !slot; k++) if (!last_install[k] && !holds(k, s.install, false)) slot = k;
    for (int k = 1; k < MAX_PLAYERS && !slot; k++) if (!holds(k, s.install, false)) slot = k;
    for (int k = 1; k < MAX_PLAYERS && !slot && direct; k++) if (!holds(k, s.install, true)) slot = k;
    if (!slot) return nullptr;
    if (direct) for (Peer& p : peers) if (p.used && !p.joined && !p.fresh && !p.gone_at && p.slot == slot && p.install != s.install) drop(p);
    Peer* free = nullptr; for (Peer& p : peers) if (!p.used) { free = &p; break; }
    if (!free && direct) {                                  // full. First whoever is perhaps only an old note, then somebody who is on his way out, then who has been trying longest
        auto rank = [](const Peer& p) { return p.gone_at ? 1 : p.joined ? 3 : p.fresh ? 2 : 0; };
        for (Peer& p : peers) if (rank(p) < 3 && (!free || rank(p) < rank(*free) || (rank(p) == rank(*free) && p.since < free->since))) free = &p;
    }
    if (!free) return nullptr;
    drop(*free); free->used = true; free->slot = slot; return free;
}
void Node::once_more(const Via& v, u64 to) {                // costs us no place and no memory, so it does not matter how often old notes come
    std::erase_if(called, [&](const Asked& a) { return now - a.at > .1; }); for (const Asked& a : called) if (a.from == to && a.broker == v.broker) return;
    if (called.size() < 64) { called.push_back({to, v.broker, now}); send_signal(signal(Signal::Again, to), v); }
}
bool Node::set_up(Peer& p, const Signal& s) {
    LinkKeys k; if (!link_keys(hosting, secret.psk, p.secret, p.pub, s.pub, hosting ? id : s.from, hosting ? s.from : id, k, hosting ? &s.mark : &mark_secret)) return false;
    p.id = s.from; p.install = s.install; p.name = s.name; p.since = now; p.note_at = now + .6; p.link.start(k, now); p.link.set_pace(PACE, 0);
    if (visiting) p.visit = std::make_unique<Visit>();
    if (p.visit) { p.visit->line.start(k); p.visit->busy_at = now; if (visiting && taking) taking->new_line(now); }
    return true;
}
void Node::learn(Peer& p, const Signal& s, const Via& v) {
    if (s.seq >= p.theirs.seq || !p.theirs.from) { p.theirs = s; } p.seen_note = now;
    for (const Candidate& c : s.cand) if (const Reach r = addr_reach(c.addr); r != Reach::Bad && !(r == Reach::Loopback && (main4 || main6))) { const int k = sock_for(c.addr); if (k >= 0) add_path(p, k, c.addr, -1); }
    if (v.broker >= 0) { if (cfg.allow_relay && !p.visit) add_path(p, -1, {}, v.broker); } else if (v.from && v.from.port && v.from.port != 1900) add_path(p, sock_for(v.from), v.from, -1);
}
void Node::on_signal(const Signal& s, const Via& v) {
    if (s.from == id || !s.from || closing) return;         // our own shout coming back; or we are only here to say goodbye: let nobody in any more, he will find the room again when it opens again
    if (hosting && (s.kind == Signal::Ask || s.kind == Signal::Taken)) return rival(s, v);
    if (state == NetState::Failed || (hosting ? s.to && s.to != id : s.to != id)) return;
    if (hosting && s.protocol == NET_PROTOCOL && ((s.kind == Signal::Hello && s.flags & NOTE_VISIT) || (s.kind == Signal::Cancel && by_id(s.from) && by_id(s.from)->visit))) return visitor(s, v);           // before anything else: whoever comes as a visitor never becomes a player
    if (!(visiting && s.protocol == NET_PROTOCOL) && (s.protocol != NET_PROTOCOL || (s.build && cfg.build && s.build != cfg.build))) {
        if (hosting) { if (s.kind == Signal::Hello) { refuse(v, s.from, OTHER_VERSION); last_text = other_guest(s); } } else if ((s.kind == Signal::Answer || s.kind == Signal::Refuse) && !peers[0].joined) fail_other(s.name, s.version, s.flags);
        return;
    }
    if (hosting) {
        Peer* p = by_id(s.from);
        if (s.kind == Signal::Cancel) { if (p && !p->joined) { LOGI("net: %s changed his mind", who(p->name).c_str()); leave(*p, "", "", false); p->byes = 50; } return; }          // his place stays blocked for a moment: a Hello of his may still be on the way
        if (s.kind != Signal::Hello) return;
        if (now < settle_at) { std::erase_if(early, [&](const Early& e) { return e.s.from == s.from && e.v.broker == v.broker; }); if (early.size() < 24) early.push_back({s, v}); return; }               // answered as soon as we know that this room is ours
        if (std::find(banned.begin(), banned.end(), s.install) != banned.end()) return refuse(v, s.from, REMOVED);
        if (!p) {
            for (const Peer& q : peers) if (q.used && q.gone_at && q.id == s.from) return;       // just sent away
            if (std::find(met.begin(), met.end(), s.from) != met.end()) return;                    // he was here, and is gone
            // Our number is new for every opening. Whoever knows it hears us today. A first Hello cannot know it: it gets a place at once as long as there are plenty, and otherwise has to be said once more.
            const bool direct = s.to == id; int unsure = 0; for (const Peer& q : peers) unsure += q.used && !q.joined && !q.fresh && !q.gone_at;
            if (direct || unsure < UNSURE) p = place_for(s, direct);
            if (!p) { bool full = true; for (int k = 1; k < MAX_PLAYERS; k++) full = full && holds(k, s.install, true); if (full || direct) return refuse(v, s.from, NO_ROOM); return once_more(v, s.from); }
            io.random(p->secret.data(), 32); x25519_public(p->pub.data(), p->secret.data()); if (!set_up(*p, s)) { *p = Peer{}; return; }          // a fresh key pair for every connection: a recorded Hello played back leads nowhere
            LOGI("net: %s is joining", who(p->name).c_str());
        }
        if (s.to == id) p->fresh = true;
        learn(*p, s, v); f64& last = p->answered[(size_t)(v.broker + 1)]; if (now - last > .1 || !last) { last = now; send_signal(note_for(Signal::Answer, s.from, p), v); }
        return;
    }
    if (s.kind == Signal::Refuse) { if (!peers[0].joined) final = true, fail(s.text.empty() ? "The host refused the connection." : said("The host", s.text)); return; }
    Peer& p = peers[0];
    if (s.kind == Signal::Again) { if (f64& last = p.answered[(size_t)(v.broker + 1)]; !p.link.started() && (now - last > .1 || !last)) { last = now; send_signal(note_for(Signal::Hello, s.from, &p), v); } return; }
    if (s.kind != Signal::Answer) return;
    if (p.link.started() && !p.joined && p.id == s.from && s.seq > p.theirs.seq && s.pub != p.theirs.pub) {      // the host had to give our place away and has a new one for us, with new keys
        Peer q; q.used = true; q.secret = p.secret; q.pub = p.pub; drop(p); p = std::move(q);
    }
    if (!p.link.started()) {
        if (!set_up(p, s)) return;
        send_signal(note_for(Signal::Hello, s.from, &p), v);                                   // now we know his number: from this one on he is sure that we are here
        p.slot = s.slot < MAX_PLAYERS && s.slot > 0 ? s.slot : 1; LOGI("net: found the game of %s", who(p.name).c_str()); set_state(NetState::Punching);
    }
    if (p.id == s.from) learn(p, s, v);
    if (!s.room.empty() && room_fold(s.room) == room_fold(room.name)) room.name = s.room;    // written the way the host writes it: "sams store" becomes "Sam's store" in our lobby, too
    if (!s.password.empty() && room_fold(s.password) == room_fold(room.password)) room.password = s.password;
}
int Node::add_path(Peer& p, int sock, const Addr& to, int broker) {
    for (size_t i = 0; i < p.paths.size(); i++) { const Path& a = p.paths[i]; if (a.broker == broker && a.sock == sock && (broker >= 0 || (addr_same_ip(a.to, to) && a.to.port == to.port))) return (int)i; }
    if (p.paths.size() >= 40) { for (size_t i = 0; i < p.paths.size(); i++) if ((int)i != p.best && !p.paths[i].proven() && now - p.paths[i].born > 5) { if (p.best > (int)i) p.best--; p.paths.erase(p.paths.begin() + (std::ptrdiff_t)i); break; } if (p.paths.size() >= 40) return -1; }
    Path a; a.sock = sock; a.broker = broker; a.to = to; a.rank = broker >= 0 ? (u8)2 : rank_of(to); a.born = a.next = now; p.paths.push_back(a); return (int)p.paths.size() - 1;
}
bool Node::alive(const Path& a) const { return a.proven() && (!a.asked || now - a.asked < (a.broker >= 0 ? 4. : 2.)); }     // the same rule for the way in use and all others, or two of them would take turns
bool Node::direct(const Peer& p) const { for (const Path& a : p.paths) if (a.broker < 0 && alive(a)) return true; return false; }
f64 Node::ping_pause(const Peer& p, const Path& a) const {
    static constexpr f64 first[] = {.05, .1, .15, .2, .25, .25}; const f64 age = now - a.born; const bool relay = a.broker >= 0;
    if (a.tries < 6 && !a.proven()) return relay ? .5 : first[a.tries];
    if (p.interrupted || !p.joined) return relay ? 1. : age < 12 || p.interrupted ? .3 : 1.;
    if (a.asked && alive(a)) return relay ? 1. : .4;        // no answer yet: ask again soon, one lost ping means nothing
    if (p.best >= 0 && &p.paths[(size_t)p.best] == &a) return relay ? 3. : 1.;
    if (a.proven()) return relay ? 15. : 5.;
    return age < 60 ? 2. : 15.;                             // still hoping for a better way than the one in use
}
void Node::out(Peer& p, int sock, const Addr& to, int broker, const u8* d, size_t n) {
    if (cfg.sim_loss > 0 && dice.chance(cfg.sim_loss)) return;
    if (cfg.sim_latency_ms > 0 || cfg.sim_jitter_ms > 0) { Held h{now + std::max(0.f, cfg.sim_latency_ms + dice.signed1() * cfg.sim_jitter_ms) * .001, sock, broker, to, broker >= 0 ? inbox_of(p.id, !hosting) : std::string(), std::vector<u8>(d, d + n)}; if (held.size() < 4000) held.push_back(std::move(h)); return; }
    if (broker >= 0) brokers[(size_t)broker].m.publish(io, inbox_of(p.id, !hosting), d, n); else io.udp_send(sock, to, d, n);
}
void Node::probe(Peer& p, int sock, const Addr& to, int broker, u8 kind, u32 ping_id) {
    u8 b[1 + 4 + 12 + 16 + TAG] = {}; const LinkKeys& k = p.link.keys(); b[0] = PK_PROBE; std::memcpy(b + 1, &k.id_tx, 4); io.random(b + 5, 12); b[17] = kind; std::memcpy(b + 18, &ping_id, 4); aead_seal(k.probe_tx, b + 5, b, 5, b + 17, 16, b + 17); out(p, sock, to, broker, b, sizeof b);
}
void Node::ping(Peer& p, Path& a) {
    u32 v; do v = dice.next(); while (!v);
    if (!a.asked) a.asked = now;
    a.ping[a.turn] = v; a.ping_at[a.turn] = now; a.turn = (u8)((a.turn + 1) % a.ping.size()); a.next = now + ping_pause(p, a); a.tries++; probe(p, a.sock, a.to, a.broker, 1, v);
}
void Node::on_probe(const Via& v, const u8* d, size_t n) {
    if (n != 1 + 4 + 12 + 16 + TAG || v.shout) return;
    u32 link_id; std::memcpy(&link_id, d + 1, 4);
    for (int at = 0; at < PLACES + DESK; at++) {
        Peer& p = at < PLACES ? peers[at] : desk[at - PLACES]; if (!p.used || !p.link.started() || p.link.keys().id_rx != link_id || (p.visit && v.broker >= 0)) continue;
        u8 plain[16]; if (!aead_open(p.link.keys().probe_rx, d + 5, d, 5, d + 17, 16 + TAG, plain)) continue;
        if (p.gone_at) return;
        p.fresh = true; u32 ping_id; std::memcpy(&ping_id, plain + 1, 4); const int i = add_path(p, v.sock, v.from, v.broker); if (i < 0) return;
        Path& a = p.paths[(size_t)i];
        if (plain[0] == 1) { probe(p, v.sock, v.from, v.broker, 2, ping_id); if (!a.proven()) a.next = std::min(a.next, now); return; }          // he reaches us this way: find out at once whether we reach him
        if (plain[0] == 2 && ping_id) for (size_t k = 0; k < a.ping.size(); k++) if (a.ping[k] == ping_id) {
            const f32 t = (f32)(now - a.ping_at[k]); a.rtt = a.proven() ? a.rtt + (t - a.rtt) * .3f : t; const bool first = !a.proven(); a.ok_at = now; a.ping[k] = 0; a.asked = 0; a.next = now + ping_pause(p, a);
            if (first) LOGI("net: way to %s found: %s, %.0f ms", who(p.name).c_str(), a.broker >= 0 ? strf("relay %d", a.broker + 1).c_str() : a.rank == 0 ? "home network" : "direct", t * 1000);
            return;
        }
        return;
    }
}
void Node::on_data(const Via& v, const u8* d, size_t n) {
    if (n < 5) return;
    u32 link_id; std::memcpy(&link_id, d + 1, 4);
    for (int at = 0; at < PLACES + DESK; at++) if (Peer& p = at < PLACES ? peers[at] : desk[at - PLACES]; p.used && p.link.started() && p.link.keys().id_rx == link_id && !(p.visit && v.broker >= 0) && p.link.take(now, d, n)) {
        if (p.gone_at) { p.bye_at = std::min(p.bye_at, now); return; }                      // he has not heard that it is over
        if (v.broker >= 0) p.relayed = true; else if (p.relayed && direct(p)) p.relayed = false;
        deliver(p); return;
    }
}
// The walkie-talkie. A voice packet (see net_voice() in net.h) goes to the host, who writes on it whose it is and passes it on at once.
static bool is_voice(const u8* d, size_t n) { return n >= 4 && n <= VOICE_MOST && (d[0] & 7) == 0; }
void Node::heard(Peer& p, Message& m) {
    std::vector<u8>& d = m.data; if (!hosting) { const int who = d[0] >> 3 & 3; if (who != p.slot) voices.push_back({who, m.at, std::move(d)}); return; }
    const f64 cost = (f64)std::max<size_t>(d.size(), 64); p.talk_room = std::min(1200., p.talk_room + (p.talk_at < 0 ? 1200 : (now - p.talk_at) * VOICE_PACE)); p.talk_at = now; if (p.talk_room < cost) return;        // nobody can flood the others
    p.talk_room -= cost; d[0] = (u8)((d[0] & ~0x18) | (p.slot & 3) << 3); pass_on(d.data(), d.size(), p.slot); voices.push_back({p.slot, m.at, std::move(d)});
}
void Node::pass_on(const u8* d, size_t n, int from) {
    for (Peer& q : peers) if (q.used && q.joined && !q.gone_at && (!hosting || q.slot != from)) {
        if (q.best < 0 || q.paths[(size_t)q.best].broker < 0) { q.link.talk(d, n); continue; }
        if (q.hears != from && now - q.hears_at < .35) continue;                             // a relay carries little: one voice at a time, without the copy of the packet before, and of the rest only the front half, which holds what matters most
        q.hears = from; q.hears_at = now; u8 b[VOICE_MOST]; const size_t copy = std::min<size_t>(d[3] & 63, n - 4), rest = std::min(n - 4 - copy, VOICE_THIN); std::memcpy(b, d, 4); b[3] &= 0xC0; std::memcpy(b + 4, d + 4 + copy, rest); q.link.talk(b, 4 + rest);
    }
}
void Node::talk(const void* data, size_t n) {
    const u8* d = (const u8*)data; if (!is_voice(d, n)) return;
    now = io.now(); u8 b[VOICE_MOST]; std::memcpy(b, d, n); b[0] = (u8)((b[0] & ~0x18) | (my_slot() & 3) << 3); pass_on(b, n, my_slot());
}
void Node::deliver(Peer& p) {
    if (p.visit) {                                          // a visitor, or we are one: nothing of this is an event of the match
        if (!p.joined && p.link.packets_in && !p.link.said_bye) { p.joined = true; p.joined_at = now; LOGI("net: %s %s (%s)", who(p.name).c_str(), !hosting ? "lets us have a look at their version" : p.visit->map ? "comes for a map" : "comes for our version of the game", diagnosis().c_str()); if (!hosting) { const u8 ask = WORD_LIST; p.link.queue(NetChannel::Reliable, &ask, 1); if (taking && !taking->wanting() && !taking->measured()) taking->measure(now); set_state(NetState::Connected); } }
        std::vector<Message> in; in.swap(p.link.inbox); for (const Message& m : in) if (m.channel == NetChannel::Reliable && !m.data.empty() && !halted && !p.gone_at) word(p, m.data);
        if (halted || p.gone_at) return;
        if (p.link.said_bye) { std::string t = clean_text(p.link.bye_text, 200, 250); t = t.empty() ? who(p.name) + " has closed the room." : said(who(p.name), t); leave(p, "", "", false); if (!hosting) { final = true; fail(t); } return; }
        if (p.link.broken) { leave(p, "", BROKE, true); if (!hosting) fail("The connection to " + who(p.name) + " broke."); }
        return;
    }
    if (!p.joined && p.link.packets_in && !p.link.said_bye) {    // a genuine packet: he has the keys and reaches us
        p.joined = true; p.joined_at = now; if (hosting) { last_install[p.slot] = p.install; if (p.install == gave_to) gave_at = -1e9; for (Peer& q : peers) if (&q != &p && q.used && q.joined && !q.gone_at && q.slot == p.slot) leave(q, "", TWICE, true); }
        LOGI("net: %s connected (%s)", who(p.name).c_str(), diagnosis().c_str()); NetEvent e{}; e.type = NetEvent::PeerJoined; e.peer = index_of(p); e.text = p.name; events.push_back(std::move(e)); if (!hosting) set_state(NetState::Connected);
    }
    for (Message& m : p.link.inbox) { if (voice_on && m.channel == NetChannel::Unreliable && is_voice(m.data.data(), m.data.size())) { heard(p, m); continue; } NetEvent e{}; e.type = NetEvent::Message; e.peer = index_of(p); e.channel = m.channel; e.data = std::move(m.data); e.time = m.at; events.push_back(std::move(e)); }
    p.link.inbox.clear();
    if (p.link.said_bye) { std::string t = clean_text(p.link.bye_text, 200, 250); t = t.empty() ? who(p.name) + (hosting ? " left the game." : " ended the game.") : said(who(p.name), t); if (hosting) leave(p, t, "", false); else { leave(p, t, "", false); fail(t); } return; }
    if (p.link.broken) { const std::string t = "The connection to " + who(p.name) + " broke."; leave(p, t, BROKE, true); if (!hosting) fail(t); }
}
void Node::leave(Peer& p, std::string to_us, std::string_view to_them, bool tell) {
    if (!p.used || p.gone_at) return;
    if (p.joined && !p.visit) { LOGI("net: %s", to_us.empty() ? "an older connection was replaced" : to_us.c_str()); NetEvent e{}; e.type = NetEvent::PeerLeft; e.peer = index_of(p); e.text = std::move(to_us); events.push_back(std::move(e)); }
    for (int s : p.spray) { bool in_use = false; for (const Path& a : p.paths) in_use = in_use || (a.sock == s && tell); if (!in_use) io.close(s); } if (!tell) p.spray.clear();
    if (hosting && met.size() < 10000) met.push_back(p.id);
    p.gone_at = now; p.bye = std::string(to_them); p.byes = tell ? 0 : 99; p.bye_at = now;
}
void Node::kick(int peer, std::string_view reason) {        // and keep his copy of the game out for as long as this room is open
    now = io.now(); Peer* p = by_index(peer); if (!p || !hosting) return;
    if (p->install && std::find(banned.begin(), banned.end(), p->install) == banned.end() && banned.size() < 1000) banned.push_back(p->install);
    last_install[p->slot] = 0;                              // his place is free for somebody else
    leave(*p, who(p->name) + " was removed from the game.", reason.empty() ? std::string_view(REMOVED) : reason, true);
}
void Node::rename(int peer, std::string_view name) {
    std::string n = clean_name(name); if (n.empty()) n = "Player";
    now = io.now(); if (peer >= 0) { if (Peer* p = by_index(peer)) p->name = std::move(n); return; }
    if (cfg.player_name != n) { cfg.player_name = std::move(n); new_line(); }
}
void Node::send(int peer, NetChannel ch, const void* d, size_t n, int slot) { if (Peer* p = by_index(peer)) p->link.queue(ch, d, n, slot); }

// ================================================================ visitors ================================================================
void Node::visitor(const Signal& s, const Via& v) {         // host: somebody with an older version wants ours, or somebody with ours wants a map
    Peer* p = by_id(s.from); if (p && !p->visit) return;
    if (s.kind == Signal::Cancel) { if (p) { leave(*p, "", "", false); p->byes = 50; } return; }
    if (now < settle_at) return;                            // they ask again in a moment
    if (std::find(banned.begin(), banned.end(), s.install) != banned.end()) return refuse(v, s.from, REMOVED);
    const bool map = s.build && s.build == cfg.build && s.version == cfg.version;                                              // our own version: only a map can be what they lack
    if (map ? !gives_maps() : !gives() || s.build == cfg.build || s.version.empty() || version_order(s.version, cfg.version) >= 0) return refuse(v, s.from, map || !gives() ? NOT_GIVING : OTHER_VERSION);              // never the same version once more, never an older one
    if (!p) {
        for (const Peer& q : desk) if (q.used && q.gone_at && q.id == s.from) return;
        if (std::find(met.begin(), met.end(), s.from) != met.end()) return;
        if (s.to != id) return once_more(v, s.from);        // an old note that somebody plays back does not know our number of today: it gets no place at all
        auto worth = [&](const Peer& q) { return q.used && s.install && q.install == s.install ? 5 : !q.used ? 4 : q.gone_at ? 3 : q.joined && now - q.link.heard() > 5 ? 2 : q.joined && now - q.visit->busy_at > 60 ? 1 : 0; };
        for (Peer& q : desk) if (worth(q) > (p ? worth(*p) : 0)) p = &q;                                                    // best of all: the same copy of the game once more, the one before it is a leftover. Then a free place, one that is being left, one whose line is dead, one who has only been reading the question
        if (!p) return refuse(v, s.from, BUSY);
        drop(*p); p->used = p->fresh = true; p->visit = std::make_unique<Visit>(); p->visit->map = map; io.random(p->secret.data(), 32); x25519_public(p->pub.data(), p->secret.data()); if (!set_up(*p, s)) { drop(*p); return; }
    }
    learn(*p, s, v); f64& last = p->answered[(size_t)(v.broker + 1)]; if (now - last > .1 || !last) { last = now; send_signal(note_for(Signal::Answer, s.from, p), v); }
}
void Node::word(Peer& p, const std::vector<u8>& d) {
    p.visit->busy_at = now;
    if (hosting) {
        if (d[0] == WORD_LIST) { std::vector<u8> b{(u8)(gift ? WORD_HERE : WORD_NO)}; const std::string t = !gift ? NOT_GIVING : p.visit->map ? gift->maps() : gift->list(); b.insert(b.end(), t.begin(), t.end()); if (b.size() <= MESSAGE_MAX) p.link.queue(NetChannel::Reliable, b.data(), b.size()); }
        if (d[0] == WORD_DONE && !p.visit->done) { p.visit->done = true; gave = who(p.name) + (p.visit->map ? " has the map now." : " has your version now."); gave_at = now; gave_to = p.install; LOGI("net: %s", gave.c_str()); }
        return;
    }
    if (d[0] == WORD_HERE) gift_list.assign((const char*)d.data() + 1, d.size() - 1);
    if (d[0] == WORD_NO) { const std::string t = said(who(p.name), clean_text(std::string_view((const char*)d.data() + 1, d.size() - 1), 200, 250)); leave(p, "", "", true); final = true; fail(t); }
}
void Node::on_haul(const Via& v, const u8* d, size_t n) {
    if (n < 5 || v.broker >= 0) return;
    u32 link_id; std::memcpy(&link_id, d + 1, 4); u8 plain[PACKET_MAX];
    auto take = [&](Peer& p) {
        if (!p.used || !p.visit || !p.link.started() || p.gone_at || p.link.keys().id_rx != link_id) return;
        const int k = p.visit->line.open(d, n, plain); if (k <= 0) return;
        if (hosting) { if (p.visit->out.ask(now, plain, (size_t)k)) p.visit->busy_at = now; } else if (taking) taking->take(now, plain, (size_t)k, into);
    };
    if (hosting) for (Peer& p : desk) take(p); else take(peers[0]);
}
void Node::haul(Peer& p) {                                  // what is due of the big files: pieces at the host's, questions at the guest's
    const Path& a = p.paths[(size_t)p.best]; Visit& v = *p.visit; u8 b[PACKET_MAX];
    if (!hosting) { if (taking) if (const size_t n = taking->ask(now, into, b + HAUL_HEAD)) if (const size_t m = v.line.seal(b, n)) out(p, a.sock, a.to, -1, b, m); return; }
    if (!gift) return;
    const bool match = about.wave > 0; int busy = 0; for (const Peer& q : desk) busy += q.used && q.visit && now - q.visit->out.asked_at < 2;
    v.out.most((match ? HAUL_PACE_MATCH : HAUL_PACE) / std::max(1, busy));
    for (int k = 0; k < 64; k++) { const size_t n = v.out.next(now, *gift, match, b + HAUL_HEAD); if (!n) return; const size_t m = v.line.seal(b, n); if (!m) return leave(p, "", BROKE, true); out(p, a.sock, a.to, -1, b, m); }
}
void Node::want(const std::vector<HaulIn::File>& f, HaulSink* to, bool before_the_click) { now = io.now(); into = to; if (taking) taking->want(f, now, before_the_click); }
void Node::have_it() { now = io.now(); Peer& p = peers[0]; const u8 done = WORD_DONE; if (visiting && p.joined && !p.gone_at) p.link.queue(NetChannel::Reliable, &done, 1); }

// ================================================================ choosing the way ================================================================
static bool opened(const Signal& s) { for (const Candidate& c : s.cand) if (c.kind == Candidate::Opened) return true; return false; }
f64 Node::patience(const Peer& p) const {                   // how long to try for a direct way before playing through the relay
    const bool a = nat == Nat::Hard, b = p.theirs.nat == Nat::Hard, fixed = (!a || mapper.open()) || (!b || opened(p.theirs)); return !(a || b) ? 6 : fixed ? 9 : 4;
}
bool Node::relay_allowed(const Peer& p) const { return cfg.allow_relay && !p.visit && (p.relayed || p.interrupted || now - p.since > patience(p)); }
void Node::choose(Peer& p) {
    // A relay that swallows messages is worse than one that takes a little longer: a tenth lost counts like 40 ms, a third like 230. We only know that of the one in use, so another one gets its chance. What was bad is forgotten after some minutes.
    if (p.best >= 0) if (Path& a = p.paths[(size_t)p.best]; a.broker >= 0) {
        if (p.link.way_packets() >= 24) { a.bad = p.link.way_loss(); a.bad_at = now; }
        else if (!alive(a) && now - p.link.heard() < 1) { a.bad = .3f; a.bad_at = now; }              // he reaches us, but no answer comes back from there: not our line, this relay
    }
    auto lossy = [&](const Path& a) { return a.broker >= 0 && a.bad > .05f ? std::max(0., a.bad * std::exp((a.bad_at - now) / 180) - .05) * 800 : 0.; };
    int best = -1; f64 low = 1e18;
    for (size_t i = 0; i < p.paths.size(); i++) {
        const Path& a = p.paths[i]; if (!alive(a) || (a.broker >= 0 && (!relay_allowed(p) || !brokers[(size_t)a.broker].ready))) continue;
        const f64 cost = a.rank * 1e4 + a.rtt * 1e3 + lossy(a) - ((int)i != p.best ? 0 : a.broker >= 0 ? 30 + a.rtt * 250 : 12 + a.rtt * 150); if (cost < low) { low = cost; best = (int)i; }
    }
    if (best < 0 || best == p.best) return;
    const bool relay = p.paths[(size_t)best].broker >= 0; if (p.best >= 0) LOGI("net: now talking to %s %s", who(p.name).c_str(), relay ? strf("through relay %d", p.paths[(size_t)best].broker + 1).c_str() : p.paths[(size_t)best].rank == 0 ? "in the home network" : "directly");
    switches++; p.best = best; p.paths[(size_t)best].next = std::min(p.paths[(size_t)best].next, now); p.link.new_way(); p.link.set_pace(relay ? RELAY_PACE : PACE, relay ? RELAY_GAP : 0); if (visiting && taking && p.joined) taking->new_line(now);
    if (!relay && !p.spray.empty()) { std::erase_if(p.spray, [&](int s) { for (const Path& a : p.paths) if (a.sock == s && alive(a)) return false; io.close(s); return true; }); std::vector<Path> keep; const Path chosen = p.paths[(size_t)best]; for (const Path& a : p.paths) if (a.broker >= 0 || a.sock == sock4 || a.sock == sock6 || std::find(p.spray.begin(), p.spray.end(), a.sock) != p.spray.end()) keep.push_back(a); p.paths = std::move(keep); p.best = 0; for (size_t i = 0; i < p.paths.size(); i++) if (p.paths[i].sock == chosen.sock && p.paths[i].broker == chosen.broker && p.paths[i].to == chosen.to) p.best = (int)i; }
}
// Difficult routers give every destination a new outside port, so the other side never learns the right one. Way in: the difficult side opens a few
// hundred ports toward the easy side's fixed address, the easy side tries ports until it hits one of them. Routers that count their ports up are
// hit within the first tries, for random ones the birthday paradox does it in one to nine seconds.
void Node::spray_step(Peer& p) {
    if (p.interrupted ? now - p.link.heard() < SILENT + 1 : now - p.since < .8) return;
    if (direct(p) || sock4 < 0 || !cfg.allow_internet || (hosting && !p.fresh)) return;      // not for an old note
    const f64 age = now - p.since;
    const bool me_hard = nat == Nat::Hard || (nat == Nat::Unknown && age > 3), he_hard = p.theirs.nat == Nat::Hard || (p.theirs.nat == Nat::Unknown && age > 3), me_fixed = nat != Nat::Hard || mapper.open(), he_fixed = p.theirs.nat != Nat::Hard || opened(p.theirs);
    if (me_hard && he_fixed && p.sprayed < SPRAY * 8 && now >= p.spray_at) {
        std::vector<Addr> goal; const bool forwarded = opened(p.theirs); for (const Candidate& c : p.theirs.cand) if (c.addr.fam == 4 && addr_reach(c.addr) == Reach::Global && (!forwarded || c.kind == Candidate::Opened)) goal.push_back(c.addr);
        if (!goal.empty()) {
            for (int k = 0; k < 24 && (int)p.spray.size() < SPRAY; k++) { const int s = io.udp_open(4, 0, false); if (s < 0) break; p.spray.push_back(s); }
            for (int k = 0; k < 24 && !p.spray.empty(); k++) { const size_t i = p.spray_turn++ % p.spray.size(); probe(p, p.spray[i], goal[(p.spray_turn / p.spray.size()) % goal.size()], -1, 1, dice.next() | 1); p.sprayed++; }
            p.spray_at = now + (p.spray_turn % SPRAY < 24 && p.spray_turn >= SPRAY ? 1.8 : .012);          // one round quickly, then a pause: the router remembers an open port for 30 seconds or more
        }
    }
    Addr goal; for (const Candidate& c : p.theirs.cand) if (c.kind == Candidate::Seen && c.addr.fam == 4) goal = c.addr;
    if (!goal || now < p.guess_at) return;
    if (he_hard && me_fixed && p.guesses < GUESSES) {
        for (int k = 0; k < 4; k++) {
            const int g = p.guesses++, step = p.theirs.port_step; int port = step && g % 2 == 0 ? p.theirs.port_last + (step > 0 ? 1 : -1) * (g / 2 + 1) : 0;       // where he counts to, and anywhere else, in turn
            if (port < 1024 || port > 65535) port = 1024 + (int)(dice.next() % 64512);
            probe(p, sock4, with_port(goal, (u16)port), -1, 1, dice.next() | 1);
        }
        p.guess_at = now + .02;                             // 200 a second, 18 KB/s
    } else if (!me_fixed && !he_fixed && port_step && p.theirs.port_step && std::abs(port_step) <= 16 && std::abs(p.theirs.port_step) <= 16 && p.guesses < DUEL * 4) {
        // Both routers count. Every ping to a new port takes the next port of our own router, so the two series run past each other. With equal strides
        // they would only meet if both predictions were exact; with strides 1 and 2 they cross for every small error. Several rounds, because the first
        // ping of a pair always finds the other door still closed.
        for (int k = 0; k < 16; k++) { const int g = p.guesses++ % DUEL; const int port = p.theirs.port_last + p.theirs.port_step * (hosting ? 1 : 2) * (g + 1); if (port >= 1024 && port <= 65535) probe(p, sock4, with_port(goal, (u16)port), -1, 1, dice.next() | 1); }
        p.guess_at = now + (p.guesses % DUEL ? .012 : .35);
    }
}
void Node::flush(Peer& p) {
    if (p.best < 0 || !p.link.started()) return;
    const Path& a = p.paths[(size_t)p.best]; u8 b[PACKET_MAX];
    for (int k = 0; k < 64; k++) { if (a.broker >= 0 && !brokers[(size_t)a.broker].ready) return; const size_t n = p.link.build(now, b); if (!n) break; out(p, a.sock, a.to, a.broker, b, n); }
    if (p.visit && p.joined && a.broker < 0) haul(p);
}
void Node::peer_step(Peer& p) {
    if (!p.used || !p.link.started()) return;
    if (p.gone_at) {
        if (p.byes < 3 + 20 && now >= p.bye_at && p.best >= 0) { u8 b[PACKET_MAX]; const Path& a = p.paths[(size_t)p.best]; const size_t n = p.link.build_bye(now, p.bye, b); if (n) out(p, a.sock, a.to, a.broker, b, n); p.byes++; p.bye_at = p.byes < 3 ? now + .04 : 1e30; }
        if (now - p.gone_at > 3 || p.byes >= 99) drop(p);
        return;
    }
    const f64 silent = now - p.link.heard();
    if (p.joined && !p.interrupted && silent > SILENT) { p.interrupted = true; p.repair_at = now; p.guesses = p.sprayed = 0; for (Path& a : p.paths) a.next = std::min(a.next, now + (a.broker >= 0 ? .05 : 0)); LOGI("net: no word from %s for %.1f s, looking for another way", who(p.name).c_str(), silent); }
    if (p.interrupted && silent < .5) { p.interrupted = false; p.since = now - 100; LOGI("net: %s is back", who(p.name).c_str()); }
    if (p.interrupted && now >= p.repair_at) { p.repair_at = now + 2; look_around(); for (Stun& s : stuns) s.next = std::min(s.next, now); note(p); }
    if (!p.joined && now >= p.note_at) { p.note_at = now + (p.notes < 4 ? 1.5 : 4.); if (!direct(p)) note(p); }
    for (size_t i = 0; i < p.paths.size(); i++) if (now >= p.paths[i].next) ping(p, p.paths[i]);
    spray_step(p); choose(p); flush(p); deliver(p); if (halted || p.gone_at) return;
    if (p.visit && hosting && now - p.visit->busy_at > 900) return leave(p, "", IDLE, true);                                // whoever only reads the question keeps the place until somebody else needs it, but not for ever
    if (p.visit && !p.joined && now - p.since > 20) { if (hosting) return drop(p); return fail(p.best < 0 && p.paths.size() ? NO_WAY : "The host of this room does not answer any more. Perhaps the room has just been closed."); }
    if (p.joined && silent > (visiting ? VISIT_LOST : LOST)) { const std::string t = "The connection to " + who(p.name) + " was lost."; leave(p, t, hosting ? AWAY : "", !hosting || !p.visit); if (!hosting) fail(t + " Join the same room again to go on."); return; }          // a visitor is not told: a goodbye would only end what they can go on with by themselves
    if (hosting && !p.joined && !p.fresh && now - std::max(p.seen_note, p.since) > UNHEARD) { drop(p); return; }      // nobody there: that was an old note
    if (!p.joined && std::min(silent, now - std::max(p.seen_note, p.since)) > LOST) {        // we found each other, and then not a word any more: he has switched off, or his line is dead
        if (hosting) { LOGI("net: %s has given up", who(p.name).c_str()); if (p.fresh) met.push_back(p.id); drop(p); return; }
        return fail("The host of this room does not answer any more. Perhaps the room has just been closed.");
    }
    if (!p.joined && now - p.since > GIVE_UP) {
        if (hosting) { last_text = who(p.name) + " tried to join, but no way through the routers was found."; if (p.fresh) met.push_back(p.id); else last_text.clear(); drop(p); return; }
        return fail("Found the game of " + who(p.name) + ", but no way through the two routers, and " + (cfg.allow_relay ? "the relays do not answer" : "relays are turned off") + ". Restart both routers or turn on UPnP in their settings, then try again.");
    }
}

// ================================================================ in and out ================================================================
void Node::on_packet(const Via& v, const u8* d, size_t n) {
    if (!n || n > 2000 || (v.broker >= 0 && d[0] != PK_SIGNAL && d[0] != PK_LIST && !cfg.allow_relay)) return;
    if (d[0] == PK_SIGNAL) { Signal s; if (ready && signal_open(secret.signal, d, n, s)) on_signal(s, v); }
    else if (d[0] == PK_LIST) on_note(v, d, n);
    else if (d[0] == PK_PROBE) on_probe(v, d, n);
    else if (d[0] == PK_DATA) on_data(v, d, n);
    else if (d[0] == PK_HAUL) on_haul(v, d, n);
}
void Node::receive() {
    for (int k = 0; k < 2000 && !halted; k++) {
        Via v; const int n = io.udp_recv(v.sock, v.from, buf, sizeof buf); if (n < 0) return;
        if ((mapper_started && mapper.take(v.sock, v.from, buf, (size_t)n, io)) || (look && look->take(v.sock, v.from, buf, (size_t)n))) continue;
        if (v.sock == sock4 && stun_looks_like(buf, (size_t)n)) {
            for (Stun& s : stuns) if (s.addr && addr_same_ip(s.addr, v.from) && s.addr.port == v.from.port) if (Addr seen; stun_answer(buf, (size_t)n, s.id, seen) && addr_reach(seen) != Reach::Bad) { if (s.seen && !addr_same_ip(s.seen, seen) && mapper_started) mapper.again(io); s.seen = seen; s.seen_at = now; s.id = {}; any_internet = true; route_facts(); }
            continue;
        }
        v.shout = v.sock == home.ear; on_packet(v, buf, (size_t)n);
    }
}
void Node::step() {
    if (done) return;
    now = io.now();
    if (halted) { if (mapper_started) { mapper.step(io); if (mapper.finished() || now >= done_by) { mapper.stop(io); mapper_started = false; } } done = closing && !mapper_started; return; }
    if (deriving) { const int r = io.derive_done(secret); if (r) deriving = false; if (r < 0) return fail(strf("Not enough free memory to %s the room. Close some programs and try again.", hosting ? "open" : "find")); if (r > 0) { ready = true; mark_secret = mark_of(install, secret.psk); x25519_public(mark.data(), mark_secret.data()); ready_at = now; settle_at = room.open_to_all ? 0 : now + CLAIM; set_state(hosting ? NetState::Hosting : NetState::Finding); } }
    if (!held.empty()) { std::stable_sort(held.begin(), held.end(), [](const Held& a, const Held& b) { return a.at < b.at; }); size_t k = 0; for (; k < held.size() && held[k].at <= now; k++) { Held& h = held[k]; if (h.broker >= 0) brokers[(size_t)h.broker].m.publish(io, h.topic, h.d.data(), h.d.size()); else io.udp_send(h.sock, h.to, h.d.data(), h.d.size()); } held.erase(held.begin(), held.begin() + (std::ptrdiff_t)k); }
    receive(); if (halted) return;
    if (!closing && now >= look_at) look_around();
    if (!closing) stun_step();
    if (ready) brokers_step();
    if (halted) return;
    if (hosting && ready && !closing) opening_step();
    if (halted) return;
    if (!hosting && !closing && !mapper_started && cfg.allow_internet && peers[0].link.started() && !direct(peers[0]) && now - peers[0].since > 1.5) { mapper.start(io, io.udp_port(sock4)); mapper_started = true; }        // the host's router did not help: ask ours
    if (mapper_started) mapper.step(io);
    if (!closing) {
        u64 h = 1469598103934665603ull; for (const Candidate& c : my_candidates()) { for (u8 b : c.addr.ip) h = (h ^ b) * 1099511628211ull; h = (h ^ c.addr.port) * 1099511628211ull; }
        if (h != cand_hash) { cand_hash = h; each([&](Peer& p) { if (p.used && p.link.started() && !p.gone_at && (!p.joined || p.interrupted)) p.note_at = p.repair_at = now + .02; }); }       // news about ourselves
        if (!hosting) finding_step();
    }
    if (halted) return;
    for (Peer& p : peers) { peer_step(p); if (halted) return; }
    for (Peer& p : desk) peer_step(p);                      // after the players: what the match has to say leaves first
    if (closing && now >= done_by && (!mapper_started || mapper.finished() || now >= done_by + .4)) { halt(); done = true; return; }
    describe();
}
f64 Node::wake_at() {
    if (halted || done) return now + (mapper_started && !done ? .01 : .1);
    f64 t = now + .1; if (state == NetState::Starting || state == NetState::Finding || closing) t = now + .02;
    for (const Held& h : held) t = std::min(t, h.at);
    each([&](const Peer& p) { if (p.used && p.link.started()) { if (p.gone_at) t = std::min(t, now + .02); else { if (!p.joined || p.interrupted) t = std::min(t, now + .006); if (p.best >= 0) t = std::min(t, p.link.wake_at(now)); for (const Path& a : p.paths) t = std::min(t, a.next); if (p.visit && p.joined && p.best >= 0) t = std::min(t, hosting ? p.visit->out.wake_at(now) : taking ? taking->wake_at(now) : t); } } });
    return std::max(t, now + .0005);
}
void Node::shut() {
    if (done || closing) return;
    now = io.now(); closing = true; look.reset(); if (halted) { done = !mapper_started; return; }
    done_by = now + (hosting && say_closed() ? .15 : 0); if (hosting) turn_away(CLOSED);
    if (!hosting && !peers[0].joined && hellos + broker_hellos) {                             // still on the way: he need not wait for us any longer
        const Signal s = signal(Signal::Cancel, peers[0].id); spread(s, peers[0], true); for (const Addr& a : typed) { Via v; v.from = a; send_signal(s, v); }
        done_by = now + .1;
    }
    each([&](Peer& p) {
        if (!p.used || !p.link.started() || p.gone_at) return;
        if (p.joined || p.best >= 0) done_by = std::max(done_by, now + .13);
        flush(p); events.clear(); p.joined = false; leave(p, "", "", true);
    });
    done_by += (cfg.sim_latency_ms + cfg.sim_jitter_ms) * .001;                               // on a line that is slow on purpose the goodbyes wait in "held" first
    if (mapper_started) mapper.stop(io);
    set_state(NetState::Idle); status = "Offline";
}

NetPeerInfo Node::info(int peer) const {
    NetPeerInfo r; const Peer* p = by_index(peer); if (!p) return r;
    r.connected = true; r.name = p->name; r.loss = p->link.loss(); r.rtt_ms = p->link.rtt() * 1000; r.kbps_in = p->link.in_rate() * .008f; r.kbps_out = p->link.out_rate() * .008f;
    if (p->best >= 0) { const Path& a = p->paths[(size_t)p->best]; r.path = a.broker >= 0 ? NetPath::Relay : mine(a.to) ? NetPath::Local : a.rank == 0 ? NetPath::Lan : NetPath::Direct; if (r.rtt_ms <= 0) r.rtt_ms = a.rtt * 1000; }
    return r;
}
u64 Node::peer_install(int peer) const { const Peer* p = by_index(peer); return p ? p->install : 0; }
f64 Node::silent_for(int peer) const { const Peer* p = by_index(peer); return p ? now - p->link.heard() : 0; }
std::string Node::diagnosis() const {
    static const char* names[] = {"unknown", "easy", "difficult"}; std::string s = strf("our router %s%s%s", names[(int)nat], mapper.open() ? strf(", port opened by %s", mapper.how).c_str() : "", mapper.behind_another ? ", behind a second router" : ""); int ready_n = 0; for (const Broker& b : brokers) ready_n += b.ready; s += strf(", %d of %zu meeting points", ready_n, brokers.size());
    for (const Peer& p : peers) if (p.used && p.link.started() && !p.gone_at) { s += strf("; %s: router %s", hosting ? strf("player %d", p.slot).c_str() : "host", names[(int)p.theirs.nat]); if (p.best >= 0) { const Path& a = p.paths[(size_t)p.best]; s += strf(", %s %.0f ms", a.broker >= 0 ? "relay" : a.rank == 0 ? "home network" : a.to.fam == 6 ? "direct IPv6" : "direct", a.rtt * 1000); } if (p.guesses || p.sprayed) s += strf(", %d ports guessed, %d opened", p.guesses, (int)p.spray.size()); }
    return s;
}
} // namespace bf::net
