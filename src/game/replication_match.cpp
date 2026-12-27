// Black Friday - one match on several machines: what the host does for its guests, and what a guest makes of the messages it gets.
#include "game/replication.h"
#include "game/replication_rows.h"
namespace bf {
using namespace rep;
namespace {
// Low three bits of the first byte: what it is. The other five: the number of the match it belongs to, so that a straggler from the last one does no harm.
enum Msg : u8 { M_SPEED = 0, M_WELCOME, M_SNAPSHOT, M_EVENTS, M_READY, M_REPORT, M_DEEDS, M_NAME };
constexpr int SLOT_SNAPSHOT = 0, SLOT_REPORT = 1, REPORT_TICKS = 2, MOST_DEEDS = 512;
constexpr f32 SLOW_EVERY = 6.f, LINE_DEAD_S = 1.5f, GUESS_S = 1.f, CART_FREE_S = .4f, CART_BLEND_S = 1.f;
bool spare(const SimEvent& e) { return e.type == Ev::Footstep || e.type == Ev::Bounce || e.type == Ev::Impact || e.type == Ev::Land; }     // left out on a slow line. Not the barks: a dog has to be heard before it is there, and they are few
bool lying(i32 state) { return state == (i32)EState::Dying || state == (i32)EState::Dead || state == (i32)EState::Knocked; }
f32 along(f32 a, f32 b, f32 k, f32 size) { f32 d = std::fmod(b - a, size); if (d > size * .5f) d -= size; if (d < -size * .5f) d += size; const f32 v = std::fmod(a + d * k, size); return v < 0 ? v + size : v; }      // the short way around a circle
}

// ================================================================ clock ================================================================
// `best` = how far the sender's clock is ahead of ours when a message comes over as fast as it can. Everything is shown `delay` later than that: late enough that the next state is nearly always here, and no later.
void Playout::arrived(f64 stamp, f64 now) {
    const f64 off = stamp - now;
    if (!on || std::fabs(stamp - newest) > 5) { const f32 low = floor; *this = Playout{}; on = true; floor = low; delay = std::max(low, .1f); best = off; newest = stamp; view = stamp - delay; snaps = 1; return; }
    if (stamp <= newest) return;
    gap += ((f32)std::min(stamp - newest, .5) - gap) * .1f; newest = stamp; snaps++;
    // Six messages in a row that are all far behind: that is not a shaky line, the other clock itself has stood still (his PC hung for a moment), or the way has become longer for good.
    if (off > best - .12) off_run = 0; else { off_best = off_run ? std::max(off_best, off) : off; if (++off_run >= 6) { late = std::max(.01f, late - (f32)(best - off_best)); best = off_best; off_run = 0; } }
    best = std::max(best - .002, off); const f32 behind = (f32)(best - off); late += (behind - late) * (behind > late ? .3f : .01f);
    delay += (clampf(2.f * gap + 1.25f * late, floor, .5f) - delay) * .1f;
}
f64 Playout::step(f64 now, f32 dt) {
    if (!on) return 0;
    const f64 want = now + best - delay, d = want - view; const f32 slower = d < -.12 ? std::max(-.5f, -.08f + ((f32)d + .12f) * 3.f) : -.08f;                            // small differences: nobody sees the change of speed. Large ones: a short slow motion is better than running out of data again and again
    view = d > .5 ? want : view + dt * (1.f + clampf((f32)d * 1.5f, slower, .25f));         // it never runs backwards
    return view = std::min(view, newest + .15);
}

// ================================================================ host ================================================================
void RepHost::open(u8 msg, int slot) { w.buf.clear(); w.u8_((u8)(msg | peers[slot].round << 3)); }
void RepHost::begin() { for (Peer& p : peers) p = Peer{}; kept.clear(); extra.clear(); error.clear(); told = 0; }
void RepHost::join(Sim& s, int slot, std::string_view name, u64 install, bool relay) {
    if (slot <= 0 || slot >= SIM_PLAYERS || !s.host || !s.map || !s.priv) return;
    if (peers[slot].on) leave(s, slot);
    Peer& p = peers[slot]; p = Peer{}; p.on = true; p.slow = relay; p.name = name; p.install = install; p.clock.floor = .07f; p.round = round = (u8)((round + 1) & 31);
    open(M_WELCOME, slot); w.u32_(rep_layout()); w.u64_(s.map->hash); w.u8_((u8)slot); w.u64_(pv(s).seed); w.u8_(s.map->card.number); post(slot, REP_RELIABLE);
}
void RepHost::leave(Sim& s, int slot) {
    if (slot <= 0 || slot >= SIM_PLAYERS || !peers[slot].on) return;
    Peer& p = peers[slot];
    if (const Player& q = s.players[slot]; p.ready && q.active) {
        if (p.install && s.wave.phase != Phase::Lobby && !s.wave.over) {
            std::erase_if(kept, [&](const Kept& k) { return k.install == p.install; }); if (kept.size() >= 8) kept.erase(kept.begin());
            kept.push_back({p.install, q, s.wave.number, !q.can_fight()});
        }
        sim_remove_player(s, slot);
    }
    p = Peer{};
}
void RepHost::add(Sim& s, int slot) {
    Peer& p = peers[slot]; if (sim_add_player(s, p.name.c_str(), slot) < 0) return;
    Player& q = s.players[slot];
    if (s.wave.phase != Phase::Lobby) for (const Kept& k : kept) if (k.install == p.install && p.install) {                 // back again: with everything he had
        const Player& o = k.p; for (int i = 0; i < 2; i++) { q.weapons[i] = o.weapons[i]; q.callins[i] = o.callins[i]; } q.cur = o.cur; q.chambered = o.chambered; q.money = o.money; q.earned = o.earned; q.kills = o.kills; q.headshots = o.headshots; q.downs = o.downs; q.revives = o.revives;
        q.medkits = o.medkits; q.second_wind = o.second_wind; q.frags = o.frags; q.claymores = o.claymores; q.sentries = o.sentries; q.smokes = o.smokes; q.shield = o.shield; q.plate_hp = o.plate_hp; q.plates = o.plates; q.health = clampf(o.health, 30.f, PLAYER_HP); loadout_changed(q);
        if (k.out && k.wave == s.wave.number && s.wave.phase == Phase::Fight) { q.health = 0; q.bleed = 0; player_sync_life(q); }       // he was on the floor: leaving and coming back is no way to get up. The next break brings him back
        break;
    }
    std::erase_if(kept, [&](const Kept& k) { return k.install == p.install; });
    p.ready = true; p.loadout = (u8)(q.loadout_seq - 1); p.spawn = (u8)(q.spawn_seq - 1); p.gun_stamp = 0; notes(s, slot);
    gather(s);
}
bool RepHost::take(Sim& s, int slot, const u8* d, size_t n, f64 when) {
    if (slot <= 0 || slot >= SIM_PLAYERS || !peers[slot].on || !d || !n || !s.map) return false;
    Peer& p = peers[slot]; if (d[0] >> 3 != p.round) return true;
    ByteReader r{d + 1, n - 1}; bool ok = false;
    switch (d[0] & 7) {
    case M_READY: {
        const u32 layout = r.u32_(); const u64 map = r.u64_(); if (!(ok = r.ok)) break;
        if (layout != rep_layout() || map != s.map->hash) error = p.name + " has a different version of the game. Both PCs need the same one."; else if (!p.ready) add(s, slot);
        break; }
    case M_REPORT: {
        OwnerState o; if (p.ready) o.p = s.players[slot];                                   // names, tiers and the like are not in the report and stay as they are
        if (!(ok = owner_read(o, r))) break;
        p.snaps.ack(o.seen); p.silent = 0; if (!p.ready) break;
        if (!p.reports.empty() && std::fabs((f64)o.stamp - (f64)p.reports.back().stamp) > 600) p.reports.clear();              // another clock
        auto at = p.reports.end(); while (at != p.reports.begin() && std::prev(at)->stamp > o.stamp) --at;
        if (at != p.reports.begin() && std::prev(at)->stamp == o.stamp) break;
        const u32 stamp = o.stamp; p.reports.insert(at, std::move(o)); if (p.reports.size() > 64) p.reports.pop_front();
        p.clock.arrived(stamp / 60., when); break; }
    case M_EVENTS: {
        const size_t had = p.from.size(); if (!(ok = happened_read(p.from, r))) break;
        for (size_t i = had; i < p.from.size(); i++) ok &= event_from_guest(p.from[i].e, slot);
        if (!ok || p.from.size() > 1024 || !p.ready) p.from.resize(had);                     // speaks for somebody else, or far too much
        break; }
    case M_DEEDS:
        for (ok = true; ok && r.left();) {
            if (p.deeds.size() >= MOST_DEEDS) { ok = false; break; }
            if (r.u8_() == 0) { Deed q; if ((ok = request_read(q.ask, r))) p.deeds.push_back(q); }
            else { std::vector<HitClaim> c; if ((ok = claims_read(c, r))) for (HitClaim& h : c) { h.player = (u8)slot; p.deeds.push_back({true, h, {}}); } }
        }
        break;
    case M_NAME: { std::string n = r.str(); if ((ok = r.ok && !r.left())) p.wish = std::move(n); break; }
    case M_SPEED: { SpeedNote n; if ((ok = speed_read(n, r) && !r.left())) p.speed = std::move(n); break; }
    default: break;
    }
    if (!ok) nonsense++;
    return ok;
}
void RepHost::start(Sim& s) { sim_start(s); kept.clear(); gather(s); }
// Things also happen between two ticks: somebody joins, a new match begins, a script lets something explode. Whoever presents the events may or may not have emptied the list since the last tick.
void RepHost::gather(const Sim& s) {
    auto same = [](const SimEvent& x, const SimEvent& y) { return x.type == y.type && x.a == y.a && x.b == y.b && x.c == y.c && x.f == y.f && x.pos.x == y.pos.x && x.pos.y == y.pos.y && x.pos.z == y.pos.z; };
    const size_t from = told && told <= s.events.size() && same(s.events[told - 1], mark) ? told : 0; extra.insert(extra.end(), s.events.begin() + (std::ptrdiff_t)from, s.events.end()); looked(s);
}

// Where the guest is, what he holds and what he does, a moment ago: his reports come in unevenly, but he is shown moving evenly.
void RepHost::guest_moves(Sim& s, int slot, f64 now) {
    Peer& p = peers[slot]; Player& q = s.players[slot]; if (!q.active) return;
    p.silent += TICK; q.connected = p.silent < LINE_DEAD_S; if (!q.connected) q.spawn_protect = std::max(q.spawn_protect, .2f);        // nobody dies because of a dead line
    if (p.reports.empty()) return;
    const f64 view = p.clock.step(now, TICK) * 60.; auto& list = p.reports;
    // Rounds and the gun in his hand: from the newest report, but only when it already knows about the last change we made ourselves.
    if (const OwnerState& n = list.back(); n.stamp > p.gun_stamp && n.loadout == q.loadout_seq) {
        for (int i = 0; i < 2; i++) if (WeaponSlot& g = q.weapons[i]; g.id == n.p.weapons[i].id && g.id != WeaponId::None) { g.mag = (u16)std::min<int>(n.p.weapons[i].mag, weapon_mag_size(g)); g.reserve = (u16)std::min<int>(n.p.weapons[i].reserve, weapon_reserve_max(g)); }
        q.cur = n.p.cur & 1; q.chambered = n.p.chambered; if (q.stance == Stance::Downed) { q.backup.mag = n.p.backup.mag; q.backup.reserve = n.p.backup.reserve; } p.gun_stamp = n.stamp;
    }
    while (list.size() > 1 && list[1].stamp <= view) list.pop_front();
    if (const OwnerState& a = list.front(); a.spawn == q.spawn_seq) {                       // otherwise he does not know yet that we put him somewhere else
        const OwnerState* b = list.size() > 1 && list[1].spawn == a.spawn ? &list[1] : nullptr; const f32 past = (f32)(view - a.stamp) / 60.f, dt = b ? (f32)(b->stamp - a.stamp) / 60.f : 1.f;
        const Player &f = a.p, &g = b ? b->p : a.p; const bool jump = dist(f.body.pos, g.body.pos) > 25.f * dt + .3f; const f32 k = jump ? 0.f : sat(past / dt), on = b ? 0.f : clampf(past, 0.f, .05f);
        q.body.pos = lerp(f.body.pos, g.body.pos, k) + flat(f.body.vel) * on; q.body.vel = lerp(f.body.vel, g.body.vel, k); q.body.grounded = f.body.grounded; q.body.ground = f.body.ground;
        q.yaw = wrap_pi(f.yaw + wrap_pi(g.yaw - f.yaw) * k); q.pitch = lerpf(f.pitch, g.pitch, k); q.eye = lerpf(f.eye, g.eye, k); q.step_phase = along(f.step_phase, g.step_phase, k, 2.f); q.ads = lerpf(f.ads, g.ads, k); q.spin = lerpf(f.spin, g.spin, k); q.lean = lerpf(f.lean, g.lean, k);
        const bool up = q.health > 0 && q.bleed <= 0; if (up && f.stance != Stance::Downed && f.stance != Stance::Dead) { q.stance = f.stance; q.body.height = height_of(q.stance); }       // whether he lives is our business, how he stands is his
        const f32 later = std::max(0.f, past); q.act = f.act; q.act_t = f.act == Act::None ? 0.f : f.act_t + later; q.act_len = f.act_len; q.shot_seq = f.shot_seq; q.recoil_p = f.recoil_p; q.recoil_y = f.recoil_y; q.bloom = f.bloom;
        q.flashlight = f.flashlight && (up || q.bleed > 0); q.marking = f.marking; q.mark_pos = f.mark_pos; q.cook = f.cook > 0 ? f.cook + later : 0.f; q.use_target = f.use_target; q.use_t = f.use_t;
        q.reviving = up && f.reviving < SIM_PLAYERS && f.reviving != slot ? f.reviving : (i8)-1; if (q.reviving >= 0) q.revive_t = f.revive_t; else if (q.bleed <= 0) q.revive_t = 0;
    }
    q.body.ignore = q.cart >= 0 ? cart_tag(q.cart) : 0;
    std::erase_if(p.from, [&](const Happened& h) { if (h.tick > view) return false; if (h.e.type == Ev::GlassBreak) sim_pane_gone(s, (i32)h.e.c); s.events.push_back(h.e); origin.push_back((i8)slot); return true; });
}
// A place in a list is taken again at once: whoever swaps guns leaves his own where the other one lay. So holding F says which thing he saw there, and does nothing when it is gone by the time the host hears of it.
static u16 thing_at(const Sim& s, int t) { return t >= USE_PICKUP && t < USE_PICKUP + MAX_PICKUPS ? s.pickups[t - USE_PICKUP].id : t >= USE_ENEMY && t < USE_ENEMY + MAX_ENEMIES ? s.enemies[t - USE_ENEMY].id : (u16)0; }
void RepHost::guest_acts(Sim& s, int slot) {
    for (const Deed& d : peers[slot].deeds) if (d.hit) sim_apply_claims(s, {&d.claim, 1}); else if (d.ask.kind != Request::StartUse || !d.ask.arg || thing_at(s, d.ask.target) == d.ask.arg) sim_request(s, slot, d.ask);
    peers[slot].deeds.clear();
}
void RepHost::notes(Sim& s, int slot) {                                                     // what we changed about him is kept as it was at that moment, until he has it
    Peer& p = peers[slot]; const Player& q = s.players[slot];
    if (q.loadout_seq != p.loadout) { p.loadout = q.loadout_seq; p.note.guns[0] = q.weapons[0]; p.note.guns[1] = q.weapons[1]; p.note.cur = q.cur; p.note.base = p.gun_stamp; }
    if (q.spawn_seq != p.spawn) { p.spawn = q.spawn_seq; p.note.put = q.body.pos; p.note.put_yaw = q.yaw; }
}
void RepHost::tell(int slot, std::vector<Happened>& list, bool reliable) {
    for (size_t at = 0; at < list.size(); at += 40) { open(M_EVENTS, slot); happened_write(std::span(list).subspan(at, std::min<size_t>(40, list.size() - at)), w); post(slot, reliable ? REP_RELIABLE : REP_LOOSE); }     // forty always fit into one packet
    list.clear();
}
void RepHost::share(Sim& s, int slot, f64 now) {
    Peer& p = peers[slot]; bool urgent = false;
    for (const auto& [e, from] : news) {
        if (from == slot || ((e.type == Ev::Money || e.type == Ev::Denied) && e.a != slot) || (e.type == Ev::PlayerSpawn && e.a == slot)) continue;       // his own, or nobody else's business. He notices himself that he was moved
        if (event_matters(e)) p.sure.push_back({s.tick, e}); else if (p.loose.size() < 80 && !(p.slow && spare(e))) p.loose.push_back({s.tick, e});
        urgent |= event_at_once(e, slot);
    }
    const bool due = (p.next_snap -= 1.f) <= 0; if (due || urgent || p.loose.size() + p.sure.size() > 60) { tell(slot, p.sure, true); tell(slot, p.loose, false); }
    if (!due) return;
    p.next_snap = std::max(0.f, p.next_snap + (p.slow ? SLOW_EVERY : every)); const Player& q = s.players[slot]; world_pack(s, slot, &p.note, scratch);
    open(M_SNAPSHOT, slot); if (p.snaps.write(scratch, q.eye_pos(), normalize(flat(q.look())), p.slow ? budget - 140 : budget, now, w)) post(slot, SLOT_SNAPSHOT);
}
void RepHost::tick(Sim& s, int me, const PlayerCmd& cmd, f64 now) {
    if (!s.host || !s.map || !s.priv) return;
    gather(s); const size_t first = s.events.size(); origin.clear();
    for (int i = 1; i < SIM_PLAYERS; i++) if (ready(i)) guest_moves(s, i, now);
    if (me >= 0 && !s.still()) player_tick(s, me, cmd, TICK);
    for (int i = 1; i < SIM_PLAYERS; i++) if (ready(i)) guest_acts(s, i);
    sim_tick(s, TICK);                                                                      // takes care of our own hits and requests first
    news.clear(); for (const SimEvent& e : extra) news.push_back({e, -1}); extra.clear();
    for (size_t i = first; i < s.events.size(); i++) news.push_back({s.events[i], i - first < origin.size() ? origin[i - first] : -1});
    looked(s);
    for (int i = 1; i < SIM_PLAYERS; i++) if (ready(i)) { notes(s, i); share(s, i, now); }
}

// ================================================================ guest: messages ================================================================
void RepClient::begin() { RepSend keep = std::move(send); *this = RepClient{}; send = std::move(keep); }
void RepClient::speed(const SpeedNote& n) { if (!made) return; open(M_SPEED); speed_write(n, w); post(REP_RELIABLE); }
void RepClient::rename(std::string_view name) { if (!made) return; open(M_NAME); w.str(name); post(REP_RELIABLE); }
bool RepClient::map_ready(Sim& m, const MapData& map) {
    if (!held.on || (held.number != map.card.number && held.layout == rep_layout())) return false;
    const Welcome h = std::exchange(held, Welcome{}); round = h.round; open(M_READY); w.u32_(rep_layout()); w.u64_(map.hash); post(REP_RELIABLE);         // in any case, so that the host can tell its player as well
    if (h.layout != rep_layout() || h.print != map.hash) { error = "The host has a different version of the game. Both PCs need the same one."; return true; }
    sim_init(m, map, h.seed, false); m.tick = 1; made = true; pid = h.slot; return true;
}
bool RepClient::take(Sim& m, const MapData& map, const u8* d, size_t n, f64 when) {
    if (!d || !n) return false;
    ByteReader r{d + 1, n - 1}; const u8 kind = d[0] & 7;
    if (kind == M_WELCOME) {
        Welcome h; h.on = true; h.layout = r.u32_(); h.print = r.u64_(); h.slot = r.u8_(); h.seed = r.u64_(); h.number = r.u8_(); h.round = d[0] >> 3; if (!r.ok || h.slot == 0 || h.slot >= SIM_PLAYERS) { nonsense++; return false; }
        begin(); held = h; if (h.number == map.card.number || h.layout != rep_layout()) map_ready(m, map);
        return true;                                        // another map: the answer goes out when it is loaded
    }
    if (!made || d[0] >> 3 != round) return true;
    if (kind == M_SNAPSHOT) {
        const bool had = snaps.any(); const u16 top = snaps.newest(); const u32 broken = snaps.broken;
        if (!snaps.read(r)) { nonsense += snaps.broken - broken; return snaps.broken == broken; }                         // built on a state we never got: the next ones will do
        if (!had || snaps.newest() != top) play.arrived(snaps.latest()->tick / 60., when);
        return true;
    }
    if (kind == M_EVENTS) {
        const size_t had = later.size(); if (!happened_read(later, r)) { nonsense++; return false; }
        for (size_t i = had; i < later.size(); i++) if (event_at_once(later[i].e, pid) || later[i].tick > view + 600) later[i].tick = 0;
        if (later.size() > 4096) later.erase(later.begin(), later.end() - 4096);
        return true;
    }
    nonsense++; return false;
}

// ================================================================ guest: the picture ================================================================
RepClient::Between RepClient::between(RowKind kind, int i, f32 fastest) const {
    const Kind& c = KINDS[kind]; Between q; u32 ta = 0, t = 0; q.a = snaps.known(kind, i, view, &ta); if (!q.a || (c.exists >= 0 && !q.a[c.exists])) return q;
    auto same = [&](const i32* o) { return o && (c.exists < 0 || o[c.exists]) && (c.id < 0 || o[c.id] == q.a[c.id]); };
    if (const i32* b = snaps.next_known(kind, i, ta, &t)) { if (!same(b)) return q; q.from = q.a; q.to = b; q.dt = (f32)(t - ta) / 60.f; q.k = (f32)std::clamp((view - ta) / (t - ta), 0., 1.); }
    else if (const i32* o = ta ? snaps.known(kind, i, ta - 1., &t) : nullptr; same(o) && t < ta) { q.from = o; q.to = q.a; q.dt = (f32)(ta - t) / 60.f; q.k = 1.f + (f32)(std::clamp(view - ta, 0., 9.) / (ta - t)); }      // nothing newer has come: go on like this for a moment
    else return q;
    static_assert((int)E_X == (int)S_X && (int)S_X == (int)C_X); const int x = kind == RK_PLAYER ? (int)P_X : (int)E_X, z = kind == RK_PLAYER ? (int)P_Z : kind == RK_SHOT ? (int)S_Z : (int)E_Z; static_assert((int)E_Z == (int)C_Z);
    if (const f32 dx = (f32)(q.to[x] - q.from[x]) / POS, dz = (f32)(q.to[z] - q.from[z]) / POS; dx * dx + dz * dz > fastest * fastest * q.dt * q.dt + .1f) q.from = q.to = nullptr;                             // that was no walking: it was put somewhere else
    return q;
}
static f32 mix(const i32* a, const i32* b, f32 k, int c) { return lerpf((f32)a[c], (f32)b[c], k); }
static f32 mix_turn(const i32* a, const i32* b, f32 k, int c, int bits) { return wrap_pi(along((f32)a[c], (f32)b[c], k, (f32)(1 << bits)) * TAU / (f32)(1 << bits)); }
static vec3 step_between(const i32* a, const i32* b, int x, int y, int z) { return vec3{(f32)(b[x] - a[x]), (f32)(b[y] - a[y]), (f32)(b[z] - a[z])} / POS; }

void RepClient::show_enemies(Sim& m) {
    const WorldState& n = *snaps.latest();
    for (int i = 0; i < MAX_ENEMIES; i++) {
        Enemy& e = m.enemies[i]; const Between q = between(RK_ENEMY, i, 25.f); if (!q.a) continue;
        enemy_from(q.a, view, e); if (!e.active()) { fallen[i] = {}; continue; }
        e.vel = {}; if (q.to) {
            e.pos = vec3{mix(q.from, q.to, q.k, E_X), mix(q.from, q.to, q.k, E_Y), mix(q.from, q.to, q.k, E_Z)} / POS; e.rope_y = std::max(0.f, mix(q.from, q.to, q.k, E_ROPE) / ROPE); e.vel = step_between(q.from, q.to, E_X, E_Y, E_Z) / q.dt;
            e.yaw = mix_turn(q.from, q.to, q.k, E_YAW, 10); e.aim_yaw = mix_turn(q.from, q.to, q.k, E_AIM, 11); e.aim_pitch = mix(q.from, q.to, q.k, E_PITCH) / PITCH;
        }
        // Whoever is known to be hit for good goes down now. Otherwise he would keep shooting for a tenth of a second after the killing shot.
        const i32* z = n.row(RK_ENEMY, i); const bool same = z[E_STATE] && z[E_ID] == q.a[E_ID];
        if (same && lying(z[E_STATE]) && !lying(q.a[E_STATE])) {
            if (fallen[i].id != e.id) fallen[i] = {e.id, view};
            e.state = z[E_STATE] == (i32)EState::Knocked ? EState::Knocked : EState::Dying; e.state_t = 0; e.hp = 0; e.rounds = (u16)std::max(0, z[E_ROUNDS]); e.flags = (u8)z[E_FLAGS]; e.hit_seq = (u8)z[E_HIT]; e.hit_part = (u8)z[E_PART]; e.hit_dir = e.hit_seq ? dir_from(z[E_DIR], 6) : vec3{};
        }
        if (fallen[i].id == e.id) { if (e.state == EState::Dying || e.state == EState::Knocked) e.state_t = std::max(e.state_t, (f32)((view - fallen[i].since) / 60.)); else fallen[i] = {}; }
        if (lying((i32)e.state)) e.vel = {};
    }
}
void RepClient::show_players(Sim& m) {
    for (int i = 0; i < SIM_PLAYERS; i++) if (i != pid) {
        Player& p = m.players[i]; const Between q = between(RK_PLAYER, i, 25.f); if (!q.a) continue;
        player_from(q.a, view, p); p.body.vel = {}; if (!p.active || !q.to) continue;
        p.body.pos = vec3{mix(q.from, q.to, q.k, P_X), mix(q.from, q.to, q.k, P_Y), mix(q.from, q.to, q.k, P_Z)} / POS; p.body.vel = step_between(q.from, q.to, P_X, P_Y, P_Z) / q.dt; p.yaw = mix_turn(q.from, q.to, q.k, P_YAW, 12); p.pitch = mix(q.from, q.to, q.k, P_PITCH) / PITCH;
        p.eye = mix(q.from, q.to, q.k, P_EYE) / 100.f; p.lean = clampf(mix(q.from, q.to, q.k, P_LEAN) / 31.f, -1.f, 1.f); p.ads = sat(mix(q.from, q.to, q.k, P_ADS) / 63.f); p.spin = sat(mix(q.from, q.to, q.k, P_SPIN) / 31.f); p.step_phase = along((f32)q.from[P_STEP], (f32)q.to[P_STEP], q.k, 256.f) / 128.f;
    }
}
// My own player: only what the host decides is taken from it. Health and wounds belong to the moment on the screen, money and equipment to right now.
void RepClient::show_mine(Sim& m) {
    Player& p = m.players[pid]; const i32 *n = snaps.latest()->row(RK_PLAYER, pid), *a = snaps.known(RK_PLAYER, pid, view); if (!a[P_ACTIVE] || a[P_SPAWN] != n[P_SPAWN]) a = n;       // put somewhere new: the life that goes with it starts at once as well
    const bool down = p.bleed > 0; own_from(a, n, view, p); if (!p.active) return;
    if (!down && p.bleed > 0) p.backup = stand_gun(m.wave.number);
    if (!any_guns || (u8)n[P_LOADOUT] != loadout) take_over_guns(m, p, n);
    if (!any_place || (u8)n[P_SPAWN] != spawn) { any_place = true; place_from(n, p); spawn = p.spawn_seq = (u8)n[P_SPAWN]; cart = {}; SimEvent e{Ev::PlayerSpawn, (i16)pid}; e.pos = p.body.pos; e.f = p.yaw; m.emit(e); }
}
void RepClient::take_over_guns(Sim& m, Player& p, const i32* n) {
    WeaponSlot g[2]; guns_from(n, g); const u32 base = (u32)n[P_BASE]; const Bag& b = bags[base % bags.size()];
    for (int k = 0; k < 2; k++) if (WeaponSlot& w0 = g[k]; w0.id != WeaponId::None) {
        const int size = weapon_mag_size(w0); int mag = w0.mag, spare = w0.reserve;
        if (base && b.stamp == base && b.id[k] == w0.id && p.weapons[k].id == w0.id) { mag += used_mag[k] - b.mag[k]; spare += used_spare[k] - b.spare[k]; }        // what I did since the state he changed
        if (mag > size) { spare += mag - size; mag = size; } else if (mag < 0) { spare += mag; mag = 0; }
        w0.mag = (u16)mag; w0.reserve = (u16)std::clamp(spare, 0, weapon_reserve_max(w0));
    }
    if (!any_guns) { p.cur = (u8)(n[P_CUR] & 1); PlayerLocal& l = pv(m).local[pid]; l.fresh = false; l.known_spawn = (u8)(n[P_SPAWN] - 1); l.known[p.cur] = {}; l.known[1 - p.cur] = g[1 - p.cur]; }      // somebody who comes back draws the gun that he held when he left, not the other one
    p.weapons[0] = g[0]; p.weapons[1] = g[1]; loadout = p.loadout_seq = (u8)n[P_LOADOUT]; any_guns = true;
}
void RepClient::show_things(Sim& m) {
    const WorldState& n = *snaps.latest(); auto row = [&](RowKind k, int i) { return snaps.known(k, i, view); };
    world_from(row(RK_WORLD, 0), view, m); map_from(row(RK_MAP, 0), m); panes_from(row(RK_WORLD, 0), panes, m); for (int i = 0; i < CIRCUITS; i++) circuit_from(row(RK_CIRCUIT, i), view, m.circuits[i]);
    for (int i = 0; i < m.door_count; i++) { door_from(n.row(RK_DOOR, i), view, m.doors[i]); f32& guess = door_guess[(size_t)i]; if (m.doors[i].want_open) guess = std::min(guess, .5f); else if (guess > 0) m.doors[i].want_open = true; guess -= TICK; }
    for (int i = 0; i < 4; i++) callin_from(row(RK_CALLIN, i), view, m.callins[i]);
    for (int i = 0; i < 12; i++) smoke_from(row(RK_SMOKE, i), view, m.smokes[i]);
    for (int i = 0; i < MAX_CARTS; i++) {
        Cart& c = m.carts[i]; const Between q = between(RK_CART, i, 25.f); if (!q.a) continue;
        cart_from(q.a, i, c); c.body.vel = {}; if (!c.active || !q.to) continue;
        c.body.pos = vec3{mix(q.from, q.to, q.k, C_X), mix(q.from, q.to, q.k, C_Y), mix(q.from, q.to, q.k, C_Z)} / POS; c.body.yaw = mix_turn(q.from, q.to, q.k, C_YAW, 10); c.body.vel = step_between(q.from, q.to, C_X, C_Y, C_Z) / q.dt;
    }
    cart_show(m);
    for (int i = 0; i < MAX_PROJECTILES; i++) {
        Projectile& s = m.projectiles[i]; const Between q = between(RK_SHOT, i, 250.f); if (!q.a) continue;
        shot_from(q.a, view, s); if (s.kind != ProjKind::None && q.to) s.body.pos = vec3{mix(q.from, q.to, q.k, S_X), mix(q.from, q.to, q.k, S_Y), mix(q.from, q.to, q.k, S_Z)} / POS;
    }
    ghosts_show(m);
    for (int i = 0; i < MAX_PLACED; i++) placed_from(row(RK_PLACED, i), view, m, m.placed[i]);
    for (int i = 0; i < MAX_PICKUPS; i++) { const i32 *q = row(RK_PICKUP, i), *z = n.row(RK_PICKUP, i); pickup_from(q, view, m.pickups[i]); if (!z[K_KIND] || z[K_ID] != q[K_ID]) m.pickups[i] = Pickup{}; }       // somebody took it
    for (int i = 0; i < std::min(MAX_INTERACTS, (int)m.interacts.size()); i++) interact_from(n.row(RK_INTERACT, i), view, m.interacts[(size_t)i]);
}
void RepClient::show_events(Sim& m) {
    std::erase_if(later, [&](const Happened& h) {
        if (h.tick > view) return false;
        const SimEvent& e = h.e; if (h.tick && view - h.tick > 30 && !event_matters(e)) return true;                      // a sound that comes half a second late is worse than none
        if (e.type == Ev::DoorOpen && e.a >= 0 && e.a < std::min(m.door_count, (int)MAX_DOORS)) {      // I opened it, and saw and heard it then. If it was somebody else: it is open for me from now on, too, or leaning on it in the same moment would open it a second time
            f32& guess = door_guess[(size_t)e.a]; const bool mine = guess > 0; if (e.f > .5f) { m.doors[e.a].want_open = true; guess = std::max(guess, .5f); }
            if (mine && !e.b && !e.c) return true; }
        if (e.type == Ev::CartGrab && e.a == pid && e.c == 1) return true;
        if (e.type == Ev::Bounce) for (const u16 id : twins) if (id && id == (u16)e.a) return true;                       // mine bounced here long ago
        if (e.type == Ev::Explosion && e.a == pid && e.c == (u32)Boom::Frag) { Ghost* g = nullptr; for (Ghost& q : ghosts) if (q.on && q.q.kind == ProjKind::Frag && dist(q.q.body.pos, e.pos) < 3.f && (!g || q.age > g->age)) g = &q; if (g) g->on = false; }
        if (e.type == Ev::GlassBreak) sim_pane_gone(m, (i32)e.c);
        m.emit(e); return true;
    });
}

// ================================================================ guest: things in my hands ================================================================
// The cart I push stays where my hands are. The host moves its own copy by the same rule, a little later.
void RepClient::cart_show(Sim& m) {
    const Player& p = m.players[pid]; const int hold = p.active ? held_cart(m, pid) : -1;               // -1 as soon as I let go, even if the host does not know it yet
    if (hold >= 0 && hold < MAX_CARTS && (cart.index != hold || !cart.held) && m.carts[hold].active) cart = {hold, cart.index == hold ? cart.body : m.carts[hold].body, true, 0};
    if (cart.index < 0) return;
    Cart& c = m.carts[cart.index]; if (!c.active) { cart = {}; return; }
    if (cart.held) { c.body = cart.body; c.pushed_by = (i8)pid; return; }
    const f32 k = smooth01(sat((cart.free_t - CART_FREE_S) / CART_BLEND_S)); if (k >= 1 || (c.pushed_by >= 0 && c.pushed_by != pid)) { cart = {}; return; }
    c.pushed_by = -1;                                                                       // let go: it rolls on here, and slowly goes over to where the host has it
    const vec3 v = c.body.vel; c.body.pos = lerp(cart.body.pos, c.body.pos, k); c.body.yaw = wrap_pi(cart.body.yaw + wrap_pi(c.body.yaw - cart.body.yaw) * k); c.body.vel = lerp(cart.body.vel, v, k);
}
void RepClient::cart_tick(Sim& m) {
    if (cart.index < 0) return;
    const Player& p = m.players[pid]; CartBody& b = cart.body; b.user = cart_tag(cart.index);
    if (cart.held && (held_cart(m, pid) != cart.index || !p.can_fight())) { cart.held = false; cart.free_t = 0; }
    if (cart.held) {                                                                        // the same pull as in carts_tick()
        const vec3 want = p.body.pos + forward_of(p.yaw) * CART_REACH, go = approach(flat(b.vel), flat(p.body.vel) + flat(want - b.pos) * 11.f, 70.f * TICK); b.vel.x = go.x; b.vel.z = go.z; if (const f32 l = length(flat(b.vel)); l > 8.f) { b.vel.x *= 8.f / l; b.vel.z *= 8.f / l; }
        b.yaw_vel = clampf(wrap_pi(p.yaw - b.yaw) * 13.f, -9.f, 9.f);
    } else cart.free_t += TICK;
    cart_step(b, m.world, TICK); if (!finite(b.pos)) { cart = {}; return; }
    if (cart.held) m.carts[cart.index].body = b;
}
void RepClient::ghost_make(const Request& r, const Player& p) {                             // the same start as in req_frag() and req_bolt()
    Ghost* g = nullptr; for (Ghost& q : ghosts) if (!q.on) { g = &q; break; }
    if (!g) return;
    Projectile q; q.owner = (i8)pid; q.id = (u16)(0xF000 + ghost_id++ % 4096); q.body.pos = r.pos;
    if (r.kind == Request::ThrowSmoke) {
        if (!p.smokes) return;
        q.kind = ProjKind::SmokeCan; q.body.radius = .035f; q.body.bounce = .3f; q.fuse = SMOKE_FUSE_S; q.body.vel = smoke_vel(p, r.dir);
    } else if (r.kind == Request::ThrowFrag) {
        if (!p.frags) return;
        const vec3 look = length2(r.dir) > .01f ? normalize(r.dir) : p.look(); q.kind = ProjKind::Frag; q.body.radius = .045f; q.body.bounce = .36f; q.fuse = std::max(.02f, FRAG_FUSE_S - clampf(r.f, 0, FRAG_FUSE_S));
        q.body.vel = r.arg == 1 ? look * 1.2f + vec3{0, .4f, 0} : normalize(look + vec3{0, .10f, 0}) * FRAG_SPEED + flat(p.body.vel) * .6f;
    } else {
        const WeaponId id = (WeaponId)(r.arg & 255); if (id >= WeaponId::COUNT || length2(r.dir) < .01f) return;
        q.kind = id == WeaponId::DartBlaster ? ProjKind::Dart : id == WeaponId::Clearance ? ProjKind::Rocket : id == WeaponId::FreeDelivery ? ProjKind::SmallRocket : ProjKind::Bolt; q.body.radius = .02f; q.body.bounce = .3f; q.fuse = 4.f; q.body.vel = normalize(r.dir) * wdef(id).projectile_speed;
    }
    *g = Ghost{}; g->on = true; g->q = q;
}
static bool rocket(ProjKind k) { return k == ProjKind::Rocket || k == ProjKind::SmallRocket; }
void RepClient::ghosts_tick(Sim& m) {
    for (Ghost& g : ghosts) if (g.on) {
        Projectile& q = g.q; g.age += TICK; q.fuse -= TICK;
        if (q.kind == ProjKind::Frag) {
            const f32 before = length(q.body.vel); u32 on = 0; if (frag_step(m, q, g.off, on, TICK)) m.emit({Ev::Bounce, (i16)q.id, (i16)q.kind, on, q.body.pos, q.body.last_normal, before});
            if (q.fuse < -1.5f || (!g.twin && g.age > 1.2f)) g.on = false;                  // the host did not agree, or its explosion got lost
        } else if (q.kind == ProjKind::SmokeCan) {
            const f32 before = length(q.body.vel); if (throw_step(q.body, m.world, TICK)) { const RayHit h = m.world.ray(q.body.pos, -q.body.last_normal, .25f, COL_BLOCKS_MOVE); m.emit({Ev::Bounce, (i16)q.id, (i16)q.kind, (u32)(h.hit ? h.surface : Surface::Concrete), q.body.pos, q.body.last_normal, before}); }
            if (q.fuse < -.6f || (!g.twin && g.age > 1.2f)) g.on = false;                   // the cloud of the host is there by now
        } else if (rocket(q.kind)) {                                                        // flies ahead of the host's; where it would go off it waits, out of sight, for the explosion that is on its way
            const vec3 d = q.body.vel * TICK; const f32 len = std::max(length(d), 1e-5f); const vec3 way = d / len; const RayHit h = m.world.ray(q.body.pos, way, len, COL_BLOCKS_BULLETS); f32 t; HitPart part;
            if (h.hit || ray_enemies(m, q.body.pos, way, len, t, part, 0, .12f) >= 0 || q.fuse <= 0) g.on = false; else q.body.pos += d;
        } else if (q.stuck) { if ((g.stuck_t += TICK) > .6f) g.on = false; }
        else {
            const vec3 d = q.body.vel * TICK; const f32 len = length(d); const RayHit h = len > 1e-5f ? m.world.ray(q.body.pos, d / len, len, COL_BLOCKS_BULLETS) : RayHit{}; q.body.vel.y -= (q.kind == ProjKind::Dart ? DART_GRAVITY : BOLT_GRAVITY) * TICK;
            if (h.hit) { q.body.pos = h.pos + h.normal * .03f; q.body.last_normal = h.normal; q.stuck = true; } else q.body.pos += d;
            if (q.fuse <= 0) g.on = false;
        }
        if (!finite(q.body.pos)) g.on = false;
    }
}
void RepClient::ghosts_show(Sim& m) {
    const WorldState& n = *snaps.latest(); auto known = [&](u16 id) { return std::find(twins.begin(), twins.end(), id) != twins.end(); };
    for (int i = 0; i < MAX_PROJECTILES; i++) {                                             // which of the host's projectiles are the ones that already fly here?
        const i32* z = n.row(RK_SHOT, i); const ProjKind k = (ProjKind)z[S_KIND]; if ((k != ProjKind::Frag && k != ProjKind::SmokeCan && k != ProjKind::Bolt && k != ProjKind::Dart && !rocket(k)) || z[S_OWNER] != pid + 1 || known((u16)z[S_ID])) continue;
        Ghost* g = nullptr; for (Ghost& q : ghosts) if (q.on && !q.twin && q.q.kind == k && (!g || q.age > g->age)) g = &q;
        if (g) g->twin = (u16)z[S_ID];
        if (g || (k != ProjKind::Frag && k != ProjKind::SmokeCan)) twins[twin_at++ % twins.size()] = (u16)z[S_ID];
    }
    for (Ghost& g : ghosts) if (g.on && g.twin) {
        const i32* z = nullptr; for (int i = 0; i < MAX_PROJECTILES && !z; i++) if (const i32* r = n.row(RK_SHOT, i); r[S_KIND] && (u16)r[S_ID] == g.twin) z = r;
        if (g.q.kind == ProjKind::Frag && !z && (g.stuck_t += TICK) > .4f) g.on = false;      // it went off on the host: it disappears with the explosion, which is on its way
    }
    for (Projectile& s : m.projectiles) if (s.kind != ProjKind::None && s.owner == pid && known(s.id)) {
        if (rocket(s.kind) || !s.stuck) s = Projectile{};                 // still flies here in the past; mine is further on, or has arrived long ago
        else for (Ghost& g : ghosts) if (g.twin == s.id) g.on = false;                      // now the real one sticks there
    }
    for (Ghost& g : ghosts) if (g.on) {
        if (g.place < 0 || m.projectiles[g.place].kind != ProjKind::None) { g.place = -1; for (int i = MAX_PROJECTILES - 1; i >= 0 && g.place < 0; i--) { bool free = m.projectiles[i].kind == ProjKind::None; for (const Ghost& q : ghosts) free &= &q == &g || !q.on || q.place != i; if (free) g.place = i; } }
        if (g.place >= 0) m.projectiles[g.place] = g.q;
    }
}

// Everything my player wants from the host, and what I can show of it without waiting.
void RepClient::own_deeds(Sim& m) {
    auto& box = sim_outbox(m); for (const Request& r : asked) box.push_back({(u8)pid, r});
    asked.clear(); const Player& p = m.players[pid];
    for (const OutRequest& o : box) {
        Request r = o.r; if (r.kind == Request::StartUse) r.arg = thing_at(m, r.target);
        const int door = r.kind == Request::OpenDoor ? r.target : r.kind == Request::StartUse && r.target >= USE_DOOR ? r.target - USE_DOOR : -1;
        if (door >= 0 && door < m.door_count && m.doors[door].kind == DOOR_STEEL && !m.doors[door].want_open) { DoorState& d = m.doors[door]; d.want_open = true; door_guess[(size_t)door] = GUESS_S; m.emit({Ev::DoorOpen, (i16)door, 0, 0, d.pos + vec3{0, d.height * .5f, 0}, forward_of(d.yaw), 1.f}); }
        if (r.kind == Request::ThrowFrag || r.kind == Request::ThrowSmoke || r.kind == Request::FireBolt) ghost_make(r, p);
        if ((r.kind == Request::ShoveCart || r.kind == Request::DropCart) && cart.index >= 0 && cart.held) {
            cart.held = false; cart.free_t = 0;
            if (r.kind == Request::ShoveCart) { const vec3 dir = length2(flat(r.dir)) > .01f ? normalize(flat(r.dir)) : forward_of(p.yaw); const f32 v = SHOVE_SPEED + clampf(r.f, 0.f, 8.f) * .72f; cart.body.vel.x = dir.x * v; cart.body.vel.z = dir.z * v; cart.body.yaw_vel *= .3f; m.emit({Ev::CartGrab, (i16)pid, (i16)cart.index, 1, cart.body.pos, dir, v}); }
        }
        deeds.u8_(0); request_write(r, deeds);
    }
    box.clear(); if (m.claims.empty()) return;
    for (HitClaim& c : m.claims) {
        c.player = (u8)pid; if (c.kind != (u8)Hurt::Bolt) continue;
        Ghost* g = nullptr; f32 near = 3.f; for (Ghost& q : ghosts) if (q.on && (q.q.kind == ProjKind::Bolt || q.q.kind == ProjKind::Dart)) if (const f32 d = dist(q.q.body.pos, c.pos); d < near) { near = d; g = &q; }
        if (g) g->on = false;                                                               // it sticks in somebody: the host shows it there from now on
    }
    deeds.u8_(1); claims_write(m.claims, deeds); m.claims.clear();
}
void RepClient::report(Sim& m) {
    if (++since_report < REPORT_TICKS && deeds.buf.empty()) return;
    since_report = 0; const Player& p = m.players[pid]; OwnerState o; o.stamp = m.tick; o.seen = snaps.newest(); o.loadout = loadout; o.spawn = spawn; o.p = p;
    open(M_REPORT); owner_write(o, w); post(SLOT_REPORT);
    Bag& b = bags[o.stamp % bags.size()]; b.stamp = o.stamp; for (int k = 0; k < 2; k++) { b.id[k] = p.weapons[k].id; b.mag[k] = used_mag[k]; b.spare[k] = used_spare[k]; }
    if (!deeds.buf.empty()) { open(M_DEEDS); w.bytes(deeds.buf.data(), deeds.buf.size()); post(REP_RELIABLE); deeds.buf.clear(); }
    for (auto* list : {&sure, &loose}) { for (size_t at = 0; at < list->size(); at += 40) { open(M_EVENTS); happened_write(std::span(*list).subspan(at, std::min<size_t>(40, list->size() - at)), w); post(list == &sure ? REP_RELIABLE : REP_LOOSE); } list->clear(); }
}
void RepClient::tick(Sim& m, const PlayerCmd& cmd, f64 now) {
    if (!ready()) return;
    if (m.events.size() > 20000) m.events.clear();                                          // nobody is listening
    view = play.step(now, TICK) * 60.;
    if (m.still()) { world_from(snaps.known(RK_WORLD, 0, view), view, m); show_events(m); own_deeds(m); report(m); m.tick++; return; }      // somebody has the menu open: the picture stays as it is until the host says that it goes on
    show_mine(m); show_enemies(m); show_players(m); show_things(m); show_events(m);
    if (Player& p = m.players[pid]; p.active) {
        const size_t before = m.events.size(); const WeaponSlot g[2] = {p.weapons[0], p.weapons[1]}; player_tick(m, pid, cmd, TICK);
        for (int k = 0; k < 2; k++) if (g[k].id == p.weapons[k].id) { used_mag[k] += (i32)p.weapons[k].mag - g[k].mag; used_spare[k] += (i32)p.weapons[k].reserve - g[k].reserve; }
        for (size_t i = before; i < m.events.size(); i++) if (const SimEvent& e = m.events[i]; event_from_guest(e, pid)) (event_matters(e) ? sure : loose).push_back({m.tick, e});
        own_deeds(m); cart_tick(m); ghosts_tick(m);
    } else { doors_swing(m, TICK); carts_to_world(m); sim_outbox(m).clear(); m.claims.clear(); }
    report(m); m.tick++; m.time = view * TICK; sim_lights_tick(m, TICK);
}
} // namespace bf
