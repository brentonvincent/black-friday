// One match. What travels between the players is made and read in game/replication*, the way it takes is net.h; this file connects the two and keeps the clock.
#include "session/session.h"
#include "game/replication.h"
#include "game/rules.h"
#include "net/room.h"
namespace bf {
struct Session::Impl {
    u64 seed = 0;                                           // 0 = another game every time
    u32 pressed = 0;                                        // key presses that arrived in a frame without a tick
    const MapData* map = nullptr; std::unique_ptr<RepHost> host; std::unique_ptr<RepClient> guest;       // one of the two, none in a solo game
    std::string wish; bool told = true;                     // what our player wants to be called, and whether the host has heard of it: until then it is the name with which we knocked
    std::vector<NetEvent> inbox; std::string news, names[MAX_PLAYERS]; bool in[MAX_PLAYERS] = {}, met = false; int silent = 0; f64 news_until = 0, off_at = 0, renamed[MAX_PLAYERS] = {}, speed_at[MAX_PLAYERS] = {};      // names: as this match calls them, of everybody who is connected. in: his copy of the game fits to ours and he is in the match. met: a guest knows who was there before him. renamed: from when on he may have another name
    void say(std::string text, f64 seconds = 5) { news = std::move(text); news_until = time_now() + seconds; }
};
namespace {
constexpr f32 SILENT_S = 2.5f;                              // this long without a sign of life and the network begins to repair the line
bool online(const Session& s) { return s.mode == SessionMode::Host || s.mode == SessionMode::Client; }
// A name in a sentence stands between these two marks and cannot hold them itself: a stranger may well call himself: Sam” left. “Bob
std::string quoted(std::string n) { for (const char* mark : {"\u201c", "\u201d"}) for (size_t i; (i = n.find(mark)) != n.npos;) n.replace(i, 3, "'"); return "\u201c" + n + "\u201d"; }
void fresh(Session& s, SessionMode mode, const MapData& map) { session_leave(s); s.error.clear(); s.no_retry = false; s.impl = std::make_shared<Session::Impl>(); s.impl->map = &map; s.mode = mode; }
const RepSend SEND = [](int to, int slot, const std::vector<u8>& d) {
    if (slot >= 0) net_send_latest(to, slot, d.data(), d.size()); else net_send(to, slot == REP_RELIABLE ? NetChannel::Reliable : NetChannel::Unreliable, d.data(), d.size());
};
// The game has ended by itself. The network keeps what it knows about the room, so that the menu can offer "Join again".
void over(Session& s, std::string why) {
    if (why.empty()) why = "The connection to the host is gone.";
    const bool no_retry = why.find("removed you") != why.npos || why.find("different version") != why.npos; s = Session{}; s.error = std::move(why); s.no_retry = no_retry;
}
// Two players called "Player" could not be told apart, neither on the screen nor in the messages: the second one becomes "Player 2".
std::string name_for(const Session& s, int slot, const std::string& wish) {
    auto taken = [&](const std::string& n) { for (int i = 0; i < SIM_PLAYERS; i++) if (i != slot && n == (i ? s.impl->names[i] : std::string(s.sim.players[0].name))) return true; return false; };
    std::string name = wish.empty() ? "Player" : wish; if (!taken(name)) return name;
    size_t cut = std::min(name.size(), sizeof(Player::name) - 3); while (cut && cut < name.size() && ((u8)name[cut] & 0xC0) == 0x80) cut--;      // room for the number, and no half letters
    name.resize(cut); int n = 2; while (taken(name + strf(" %d", n))) n++; return name + strf(" %d", n);
}
std::string tidy(const std::string& name) { std::string n = net::clean_name(name); return n.empty() ? "Player" : n; }
// Solo and host: this player is called differently from now on, everywhere: in the lists, over his head, and in the sentences of the match and of the network.
void call(Session& s, int slot, const std::string& wish) {
    Session::Impl& m = *s.impl; const std::string name = name_for(s, slot, tidy(wish)); if (Player& p = s.sim.players[slot]; p.active) { std::memset(p.name, 0, sizeof p.name); std::memcpy(p.name, name.data(), std::min(name.size(), sizeof p.name - 1)); }
    if (slot) { m.names[slot] = name; m.host->rename(slot, name); }
    if (online(s)) net_rename(slot ? slot : -1, name);
}
}

bool session_solo(Session& s, const MapData& map, const std::string& name, u64 seed) {
    fresh(s, SessionMode::Solo, map); s.map_ready = true; if (net_state() != NetState::Idle) net_close();
    s.impl->wish = tidy(name); s.impl->seed = seed; sim_init(s.sim, map, seed ? seed : os_random_u64(), true); s.me = sim_add_player(s.sim, s.impl->wish.c_str());
    if (s.me < 0) { session_leave(s); s.error = "The game could not be started."; return false; }
    return true;
}
bool session_host(Session& s, const MapData& map, const NetConfig& cfg, const NetRoom& room, u64 seed) {
    const NetRoom r = room; fresh(s, SessionMode::Host, map); s.map_ready = true; if (!net_host(cfg, r)) { over(s, net_status_text()); return false; }
    net_room_note(1, 0, map.card.number);
    s.impl->wish = tidy(cfg.player_name); s.impl->seed = seed; sim_init(s.sim, map, seed ? seed : os_random_u64(), true); s.me = sim_add_player(s.sim, s.impl->wish.c_str(), 0);
    s.impl->host = std::make_unique<RepHost>(); s.impl->host->begin(); s.impl->host->send = SEND; return true;
}
static bool on_the_way(Session& s, const NetConfig& cfg, bool ok) { if (!ok) { over(s, net_status_text()); return false; } s.impl->wish = tidy(cfg.player_name); s.impl->guest = std::make_unique<RepClient>(); s.impl->guest->begin(); s.impl->guest->send = SEND; return true; }       // the Sim is made by the first message
bool session_join(Session& s, const MapData& map, const NetConfig& cfg, const NetRoom& room) { const NetRoom r = room; fresh(s, SessionMode::Client, map); return on_the_way(s, cfg, net_join(cfg, r)); }
bool session_join(Session& s, const MapData& map, const NetConfig& cfg, u64 room_id, std::string_view password) { const std::string p(password); fresh(s, SessionMode::Client, map); return on_the_way(s, cfg, net_join(cfg, room_id, p)); }
bool session_join_address(Session& s, const MapData& map, const NetConfig& cfg, std::string_view address, std::string_view password) { const std::string a(address), p(password); fresh(s, SessionMode::Client, map); return on_the_way(s, cfg, net_join_address(cfg, a, p)); }

bool session_map(Session& s, const MapData& map) {
    if (s.mode == SessionMode::None || !s.impl) return false;
    Session::Impl& m = *s.impl;
    if (m.guest) { if (!m.guest->map_ready(s.sim, map)) return false; m.map = &map; s.wants_map = -1; s.in_match = false; s.accumulator = 0; m.met = false; return true; }
    if (s.in_match && !s.sim.wave.over) return false;
    m.map = &map; sim_init(s.sim, map, m.seed ? m.seed : os_random_u64(), true); s.me = sim_add_player(s.sim, m.wish.c_str(), 0); s.in_match = false; s.accumulator = 0; s.alpha = 1; m.news_until = 0;
    if (!m.host) return true;
    m.host->begin(); for (int i = 1; i < MAX_PLAYERS; i++) if (const NetPeerInfo p = net_peer(i); p.connected && !m.names[i].empty()) { m.in[i] = false; m.host->join(s.sim, i, m.names[i], p.install, p.path == NetPath::Relay); }       // everybody is welcomed once more, to the new map
    net_room_note(player_count(s.sim), 0, map.card.number); return true;
}
std::string session_coming(const Session& s, int slot) { return s.mode != SessionMode::Host || slot < 1 || slot >= MAX_PLAYERS || s.impl->in[slot] || !net_peer(slot).connected ? std::string{} : s.impl->names[slot]; }
bool session_here(const Session& s) { return s.mode != SessionMode::None && (s.mode != SessionMode::Client || s.impl->guest->ready()) && s.sim.players[s.me].active; }
void session_start_match(Session& s) {
    if (s.mode == SessionMode::None || s.mode == SessionMode::Client || (s.in_match && !(s.mode == SessionMode::Host && s.sim.wave.over))) return;
    if (s.mode == SessionMode::Host) { s.impl->host->start(s.sim); s.impl->news_until = 0; } else sim_start(s.sim);          // who joined in the lobby has been read there
    s.in_match = true; s.accumulator = 0;
}
void session_leave(Session& s) { const bool close = online(s), no_retry = s.no_retry; std::string why = s.error; s = Session{}; s.error = why; s.no_retry = no_retry; if (close) net_close(); }
void session_request(Session& s, const Request& r) {
    if (s.mode == SessionMode::Solo) sim_request(s.sim, s.me, r); else if (s.mode == SessionMode::Host) s.impl->host->request(s.sim, s.me, r); else if (s.mode == SessionMode::Client) s.impl->guest->request(r);
}
void session_rename(Session& s, const std::string& name) {
    if (s.mode == SessionMode::None || !s.impl) return;
    Session::Impl& m = *s.impl; std::string n = tidy(name); if (n == m.wish) return;
    m.wish = std::move(n); if (s.mode == SessionMode::Client) { m.told = false; net_rename(-1, m.wish); } else call(s, s.me, m.wish);       // a guest asks his host (receive), and knocks with the new name if he has to come again
}
void session_speed(Session& s, const SpeedNote& n) { if (s.mode == SessionMode::Client && s.impl) s.impl->guest->speed(n); }
void session_kick(Session& s, int slot) { if (s.mode == SessionMode::Host && slot > 0 && slot < MAX_PLAYERS) net_kick(slot, {}); }
std::string session_status(const Session& s) { return s.mode == SessionMode::None ? s.error : !online(s) ? std::string{} : s.impl->news_until > time_now() ? s.impl->news : net_status_text(); }
std::string session_news(const Session& s) {
    if (!online(s)) return {};
    if (s.mode == SessionMode::Client && net_peer(0).silent_s > SILENT_S) return "Connection interrupted. Reconnecting...";
    if (s.mode == SessionMode::Host && net_state() == NetState::Failed) return "Nobody can join this room. " + net_status_text();
    if (s.impl->news_until > time_now()) return s.impl->news;
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.sim.players[i]; i != s.me && p.active && !p.connected) return quoted(p.name) + " is reconnecting...";       // or nobody would know why he stands still
    return {};
}

// Everything that came in since the last frame. false: the game is over for us.
static bool receive(Session& s) {
    Session::Impl& m = *s.impl; m.inbox.clear(); net_pump(m.inbox);
    for (const NetEvent& e : m.inbox) {
        if (e.type == NetEvent::Message) { if (m.host) m.host->take(s.sim, e.peer, e.data.data(), e.data.size(), e.time); else m.guest->take(s.sim, *m.map, e.data.data(), e.data.size(), e.time); }
        else if (m.guest) { if (e.type == NetEvent::PeerLeft) { over(s, std::string(e.text)); return false; } }
        else if (e.peer <= 0 || e.peer >= MAX_PLAYERS) continue;
        else if (e.type == NetEvent::PeerJoined) { const NetPeerInfo p = net_peer(e.peer); std::string& name = m.names[e.peer]; name = name_for(s, e.peer, e.text); m.in[e.peer] = false; m.host->join(s.sim, e.peer, name, p.install, p.path == NetPath::Relay); if (name != p.name) net_rename(e.peer, name); }       // "Player 2" for the network as well, or it would say that "Player" has left
        else if (e.type == NetEvent::PeerLeft) { m.host->leave(s.sim, e.peer); m.names[e.peer].clear(); if (std::exchange(m.in[e.peer], false) && !e.text.empty()) m.say(e.text); }      // no text: he is back already, over a new connection
    }
    if (m.guest) {
        if (!m.guest->error.empty()) {                      // the two games do not fit together. The host is told so by our answer, which needs a moment to get there
            if (!m.off_at) m.off_at = time_now() + .5;
            if (time_now() > m.off_at) { const std::string why = m.guest->error; net_close(); over(s, why); return false; }
        }
        if (net_state() == NetState::Failed) { over(s, net_status_text()); return false; }
        if (!m.told && m.guest->ready()) { m.told = true; m.guest->rename(m.wish); }
        if ((s.wants_map = m.guest->wants_map()) >= 0 && s.sim.map) { s.sim = Sim{}; s.me = 0; s.in_match = false; }         // the old map may be gone in a moment
        return true;
    }
    const f64 now = time_now(); for (int i = 1; i < MAX_PLAYERS; i++) if (now >= m.renamed[i]) if (const std::string n = m.host->asked_name(i); !n.empty() && !m.names[i].empty()) { m.renamed[i] = now + .5; call(s, i, n); }       // a stranger could make his name flicker all the time. What he has asked for last counts
    for (int i = 1; i < MAX_PLAYERS; i++) if (SpeedNote n; now >= m.speed_at[i] && m.host->speed(i, n)) { m.speed_at[i] = now + 1; LOGI("%s: %s", quoted(m.names[i]).c_str(), n.line().c_str()); }
    for (int i = 1; i < MAX_PLAYERS; i++) if (!m.in[i] && !m.names[i].empty() && m.host->ready(i)) { m.in[i] = true; m.say(quoted(m.names[i]) + " joined."); }
    if (!m.host->error.empty()) m.say(std::exchange(m.host->error, {}), 12);
    if (net_state() == NetState::Failed && !s.in_match && !net_room_taken()) { over(s, net_status_text()); return false; }      // in a match he plays on. A room that is already open somewhere else: the menu asks what to do
    for (int i = 1; i < MAX_PLAYERS; i++) m.host->slow_line(i, net_peer(i).path == NetPath::Relay);
    net_room_note(player_count(s.sim), s.in_match ? s.sim.wave.number : 0, m.map->card.number); return true;
}
static void tick(Session& s, const PlayerCmd& cmd) {        // solo
    Sim& w = s.sim; player_tick(w, s.me, cmd, TICK);
    std::vector<HitClaim> claims; claims.swap(w.claims); sim_apply_claims(w, claims);                        // what our bullets hit
    std::vector<OutRequest> asked; asked.swap(sim_outbox(w)); for (const OutRequest& o : asked) sim_request(w, o.pid, o.r);
    sim_tick(w, TICK);
}
static void tick_online(Session& s, PlayerCmd cmd, f64 now) {
    if (!s.in_match) { const Player& p = s.sim.players[s.me]; cmd = PlayerCmd{}; cmd.yaw = p.yaw; cmd.pitch = p.pitch; }      // in the lobby everybody stands still and looks where he was put: a guest is on his place in the store a moment before his lobby closes
    if (RepHost* h = s.impl->host.get()) { h->tick(s.sim, s.me, cmd, now); return; }
    RepClient& g = *s.impl->guest; g.tick(s.sim, cmd, now); s.me = g.me(); const bool before = std::exchange(s.in_match, s.sim.players[s.me].active && s.sim.wave.phase != Phase::Lobby);
    if (s.in_match && !before) s.impl->news_until = 0;      // as on the host: what was said in the lobby has been read there
}
static void who_is_there(Session& s) {                      // for a guest. The host hears it from the network, before anybody else (receive)
    Session::Impl& m = *s.impl; if (!s.sim.players[0].active) return;
    if (const char* host = s.sim.players[0].name; m.names[0] != host) { m.names[0] = host; net_rename(0, host); }          // the network speaks of him, too
    for (int i = 1; i < SIM_PLAYERS; i++) if (const Player& p = s.sim.players[i]; i != s.me) {
        if (p.active) m.names[i] = p.name;                  // another name is no news: everybody sees it in the list and over his head
        if (p.active && !m.in[i] && m.met) m.say(quoted(p.name) + " joined.");
        else if (!p.active && m.in[i]) m.say(quoted(m.names[i]) + " left the game.");
        m.in[i] = p.active;
    }
    m.met = true;
}
void session_frame(Session& s, const PlayerCmd& cmd, f32 dt, std::vector<SimEvent>& events) {
    if (s.mode == SessionMode::None || !s.impl) return;
    const bool net = online(s); if (net && !receive(s)) return;
    auto collect = [&] { events.insert(events.end(), s.sim.events.begin(), s.sim.events.end()); s.sim.events.clear(); };
    s.impl->pressed |= cmd.pressed;
    if (!net) { collect(); if (!s.in_match) { s.alpha = 1; return; } }                       // online, what lies in the list by now waits for the next tick: the others have to hear of it, too
    else if (s.impl->guest && !s.impl->guest->ready()) { s.impl->pressed = 0; s.accumulator = 0; s.alpha = 1; return; }
    s.accumulator = std::min(s.accumulator + dt, .2f);      // after a long hitch the game runs slow for a moment instead of jumping
    bool look = false; f32 yaw = 0, pitch = 0; const f64 now = net ? time_now() : 0;
    while (s.accumulator >= TICK - 1e-5f) {
        s.accumulator = std::max(0.f, s.accumulator - TICK); PlayerCmd c = cmd; if (look) { c.yaw = yaw; c.pitch = pitch; } c.pressed = std::exchange(s.impl->pressed, 0u); c.down |= c.pressed;
        if (net) tick_online(s, c, now - s.accumulator); else tick(s, c);                    // each tick has its own moment, however many of them fall into one picture
        for (const SimEvent& e : s.sim.events) if (e.type == Ev::PlayerSpawn && e.a == s.me) {                                 // put somewhere new: the old mouse direction no longer counts this frame
            Player& p = s.sim.players[s.me];
            if (s.mode == SessionMode::Client) { PlayerLocal& l = pv(s.sim).local[s.me]; l.cmd_yaw = p.yaw = e.f; l.cmd_pitch = p.pitch = 0; }                         // a guest hears of it at the beginning of a tick, and the rest of that tick has already turned him back to where his mouse was
            look = true; yaw = p.yaw; pitch = p.pitch;
        }
        collect();
    }
    if (net) {
        if (s.impl->guest) who_is_there(s);
        int silent = 0; for (int i = 0; i < SIM_PLAYERS; i++) silent += i != s.me && s.sim.players[i].active && !s.sim.players[i].connected;
        if (silent > std::exchange(s.impl->silent, silent)) s.impl->news_until = 0;         // somebody's line has just died: that is more important than who joined a moment ago
    }
    s.alpha = sat(s.accumulator / TICK);
    if (s.accumulator < 1e-4f || (net && s.sim.still())) s.alpha = 1.f;      /* while somebody has the menu open nothing may tremble between two ticks */               // exactly on a tick (scripts, 60 Hz screens): show that tick
}
} // namespace bf
