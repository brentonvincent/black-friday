// How the world travels, piece by piece: every property survives the trip, differences add up to the same state on both sides whatever gets lost,
// a full house stays small, and nothing that comes in over the wire can break anything.
#include "test_game_sim_kit.h"
#include "game/replication_rows.h"
#include <bit>
using namespace rep;

static const char* KIND_NAME[RK_COUNT] = {"world", "player", "circuit", "door", "call-in", "smoke", "enemy", "projectile", "cart", "claymore", "pickup", "interact"};
static vec3 spot(Rng& r, f32 m = 60) { return {r.range(-m, m), r.range(-1, 8), r.range(-m, m)}; }
template <class E> static E any(Rng& r, int first = 0) { return (E)r.irange(first, last_of<E>()); }
static WeaponSlot any_gun(Rng& r) { WeaponSlot w{(WeaponId)r.irange(0, (int)WeaponId::COUNT - 1)}; if (w.id == WeaponId::None) return w; w.tier = (u8)r.irange(0, 3); w.attach = (u16)(r.next() & 255); w.mag = (u16)r.irange(0, 200); w.reserve = (u16)r.irange(0, 900); return w; }
// A state that no match would ever reach, but every single number in it is a legal one.
static void scramble(Sim& s, Rng& r, f32 fill) {
    s.paused = r.chance(.3f) ? (u8)r.irange(1, 15) : 0; s.back_in = r.chance(.3f) ? r.range(.1f, 3.f) : 0; s.guests_pause = r.chance(.5f); s.down_pick = (u8)r.irange(0, 240); for (int i = 0; i < (int)Cap::COUNT; i++) s.caps.n[i] = (u8)r.irange(1, CAP_MOST[i]); s.two_kills = r.chance(.5f);
    s.tick += 1 + r.next() % 200; s.time = s.tick * TICK; WaveState& w = s.wave; w.phase = any<Phase>(r); w.number = r.irange(0, 60); w.timer = r.range(0, 45); w.elapsed = r.range(0, 200); w.to_spawn = r.irange(0, 200); w.alive = r.irange(0, 64); w.killed = r.irange(0, 300); w.total = r.irange(0, 400); w.blackout = r.chance(.5f); w.blackout_t = w.blackout ? r.range(-90, 60) : 0; w.flash_sale = r.chance(.5f); w.flash_sale_next = r.chance(.5f); w.votes_stay = (u8)r.irange(0, 4); w.votes_leave = (u8)r.irange(0, 4); w.over = r.chance(.1f); w.in_store = (f32)r.irange(0, 9000);
    s.scan_t = r.chance(.5f) ? r.range(0, 20) : 0; s.rain = r.f01(); s.skylights_broken.clear(); for (int i = 0; i < 12; i++) if (r.chance(.3f)) s.skylights_broken.push_back((u8)(i * 3));
    for (int i = 0; i < SIM_PLAYERS; i++) {
        Player& p = s.players[i]; p = Player{}; if (!r.chance(.5f + fill * .5f)) continue;
        p.active = true; p.connected = r.chance(.9f); std::snprintf(p.name, sizeof p.name, "Player %d%c", i, 'a' + r.irange(0, 25)); p.skin = (u8)r.irange(0, 3); const int life = r.irange(0, 3); p.health = life == 0 ? 0 : r.range(1, 100); p.bleed = life == 1 ? r.range(1, 60) : 0; p.redeem = life == 1 ? r.f01() : 0; p.shield = r.chance(.3f) ? r.range(1, SHIELD_HP) : 0; if (life == 1) p.health = 0; p.plate_hp = r.chance(.5f) ? r.range(0, 100) : 0; p.plates = (u8)std::ceil(p.plate_hp / PLATE_HP - 1e-4f); p.since_hurt = r.range(0, 120); p.spawn_protect = r.chance(.3f) ? r.range(0, 2) : 0; p.drink_t = r.chance(.3f) ? r.range(0, 60) : 0; p.lean = r.chance(.5f) ? r.range(-1, 1) : 0;
        p.money = r.irange(0, 999990); p.earned = r.irange(0, 5000000); p.kills = (u16)r.irange(0, 3000); p.headshots = (u16)r.irange(0, 900); p.downs = (u16)r.irange(0, 30); p.revives = (u16)r.irange(0, 30); p.medkits = (u8)r.irange(0, 2); p.second_wind = r.chance(.5f); p.frags = (u8)r.irange(0, 9); p.claymores = (u8)r.irange(0, 9); p.smokes = (u8)r.irange(0, 9); p.sentries = (u8)r.irange(0, 6); p.callins[0] = (CallinId)r.irange(0, (int)CallinId::COUNT - 1); p.callins[1] = (CallinId)r.irange(0, (int)CallinId::COUNT - 1); p.cart = (i8)r.irange(-1, MAX_CARTS - 1); p.ready = r.chance(.5f);
        p.weapons[0] = any_gun(r); p.weapons[1] = any_gun(r); p.cur = (u8)r.irange(0, 1); p.chambered = r.chance(.8f); p.body.pos = spot(r); p.yaw = r.range(-PI, PI); p.pitch = r.range(-1.5f, 1.5f); p.eye = r.range(.25f, 1.7f); p.stance = life == 0 ? Stance::Dead : life == 1 ? Stance::Downed : (Stance)r.irange(0, 3); p.body.height = height_of(p.stance); p.body.grounded = r.chance(.8f); p.body.ground = (Surface)r.irange(0, (int)Surface::COUNT - 1); p.step_phase = r.range(0, 1.99f);
        p.shot_seq = (u16)r.next(); p.ads = r.f01(); p.act = any<Act>(r); p.act_t = p.act == Act::None ? 0 : r.range(0, 3); p.act_len = p.act == Act::None ? 0 : r.range(0, 4); p.flashlight = r.chance(.5f); p.cook = r.chance(.2f) ? r.range(.1f, 3) : 0; p.reviving = (i8)(life < 2 ? -1 : r.irange(-1, 3)); p.revive_t = r.f01(); p.use_target = (i16)(r.chance(.5f) ? -1 : r.irange(0, 5015)); p.use_t = r.f01(); p.marking = r.chance(.2f); if (p.marking) p.mark_pos = spot(r); p.loadout_seq = (u8)s.tick; p.spawn_seq = (u8)r.next();
    }
    for (Circuit& c : s.circuits) c = {any<CircuitState>(r), r.range(0, 90), r.f01()};
    for (int i = 0; i < s.door_count; i++) { s.doors[i].want_open = r.chance(.5f); s.doors[i].ring = r.chance(.3f) ? r.range(0, 6) : 0; }
    for (ActiveCallin& c : s.callins) { c = {}; if (r.chance(fill)) c = {(CallinId)r.irange(1, (int)CallinId::COUNT - 1), (i8)r.irange(-1, 3), spot(r), r.range(-PI, PI), r.range(0, 30), (u8)r.irange(0, 15)}; }
    for (SmokeCloud& c : s.smokes) { c = {}; if (r.chance(fill)) c = {spot(r), r.range(0, 16), r.range(10, 20), r.range(1, 6), r.chance(.2f)}; }
    u16 id = (u16)r.irange(1, 40000);
    for (Enemy& e : s.enemies) {
        e = Enemy{}; if (!r.chance(fill)) continue;
        e.id = id++; e.type = (EnemyType)r.irange(0, (int)EnemyType::COUNT - 1); e.team = (u8)r.irange(0, 1); e.look = (u8)r.next(); e.state = any<EState>(r, 1); e.state_t = r.range(-.5f, 80); e.pos = spot(r); e.yaw = r.range(-PI, PI); e.aim_yaw = r.range(-PI, PI); e.aim_pitch = r.range(-1.5f, 1.5f); e.hp = r.chance(.1f) ? 0 : r.range(.1f, 40000); e.hp_max = 40000; e.armor = r.chance(.5f) ? r.range(.1f, 9000) : 0; e.flags = (u8)r.irange(0, 63); e.gun = (WeaponId)r.irange(0, (int)WeaponId::COUNT - 1); e.owner = (i8)r.irange(-1, 3); e.shot_seq = (u16)r.next(); e.hit_seq = (u8)r.next(); e.hit_part = (u8)r.irange(0, last_of<HitPart>()); e.hit_dir = normalize(spot(r) + vec3{0, .01f, 0}); e.rope_y = r.chance(.2f) ? r.range(0, 9) : 0; e.goal = (i8)r.irange(-1, CIRCUITS - 1);
    }
    for (Projectile& q : s.projectiles) { q = {}; if (!r.chance(fill)) continue; q.kind = any<ProjKind>(r, 1); q.id = id++; q.owner = (i8)r.irange(-1, 3); q.body.pos = spot(r); q.body.vel = spot(r, 80); q.fuse = r.range(-20, 60); q.stuck = r.chance(.3f); q.stuck_to = (i16)(q.stuck ? r.irange(-1, MAX_ENEMIES - 1) : -1); q.body.resting = r.chance(.2f); if (q.stuck || q.body.resting) q.body.vel = {}; }
    for (int i = 0; i < MAX_CARTS; i++) { Cart& c = s.carts[i]; c = {}; if (!r.chance(fill)) continue; c.active = true; c.body.pos = spot(r); c.body.yaw = r.range(-PI, PI); c.body.user = cart_tag(i); c.pushed_by = (i8)r.irange(-1, 3); c.cargo = (u8)r.next(); c.claymores = (u8)r.irange(0, 3); c.hp = r.range(.5f, 100); }
    for (Placed& q : s.placed) { q = {}; if (!r.chance(fill)) continue; q.active = true; q.id = id++; q.owner = (i8)r.irange(-1, 3); q.pos = spot(r); q.yaw = r.range(-PI, PI); q.arm = r.chance(.3f) ? r.range(.05f, 1.2f) : 0; if (const int k = r.irange(-1, MAX_CARTS - 1); k >= 0 && s.carts[k].active) q.cart = (i8)k; }
    for (Pickup& q : s.pickups) { q = {}; if (r.chance(fill)) q = {any<PickupKind>(r, 1), spot(r), (u16)r.next(), r.chance(.3f) ? 1e6f : r.range(.1f, 60), id++}; if (q.kind == PickupKind::Gun) q.gun = {(WeaponId)r.irange(1, (int)WeaponId::COUNT - 1), (u8)r.irange(0, 3), (u16)r.irange(0, 255), (u16)r.irange(0, 1023), (u16)r.irange(0, 4095)}; }
    for (Interact& i : s.interacts) { i.available = r.chance(.7f); i.cooldown = r.chance(.3f) ? r.range(.1f, 90) : 0; }
}
static int differing(const WorldState& a, const WorldState& b, const char* what) {
    int n = 0;
    for (int k = 0; k < RK_COUNT; k++) for (int i = 0; i < KINDS[k].count; i++) for (int c = 0; c < KINDS[k].n; c++) {
        const i32 x = a.row((RowKind)k, i)[c], y = b.row((RowKind)k, i)[c]; if (x == y || (k == RK_ENEMY && c == E_DIR && dot(dir_from(x, 6), dir_from(y, 6)) > .999f)) continue;       // the edge of the folded sphere has two numbers for the same direction
        if (n++ < 3) std::printf("    %s: %s %d column %d is %d, was %d\n", what, KIND_NAME[k], i, c, y, x);
    }
    return n;
}

// Every property goes into a snapshot and comes out the same: writing down what was read gives the same numbers again.
static void round_trip() {
    static const MapData map = [] { MapData m = arena_with_doors(); for (int i = 0; i < MAX_PANES + 12; i++) { Obb w; w.center = {-30.f + (f32)i * .4f, 9.f, 40}; w.half = {.1f, .2f, .02f}; w.surface = Surface::Glass; w.flags = COL_BLOCKS_BULLETS | COL_THIN; m.world.statics.push_back(w); } m.world.build(); return m; }();        // more windows than there are bits for
    Rng r(5); Sim a, b; sim_init(a, map, 7, true); a.tick = 1000; u64 bytes = 0; int bad = 0, panes = 0;
    for (int i = 0; i < 400; i++) {
        scramble(a, r, i % 4 == 0 ? 1.f : r.f01()); pv(a).glass_shot.clear(); if (i % 3) for (int k = 0; k < (int)map.world.statics.size(); k++) if (map.world.statics[(size_t)k].surface == Surface::Glass && r.chance(.3f)) sim_pane_gone(a, k);
        ByteWriter w; const int me = i % 5 - 1; snap_write(a, me, w); bytes += w.buf.size();
        if (i % 50 == 0) sim_init(b, map, 7, false);
        if (me >= 0) { Player& p = b.players[me]; p.reviving = -1; p.loadout_seq = (u8)(a.players[me].loadout_seq - 1); p.spawn_seq = (u8)(a.players[me].spawn_seq - 1); }
        ByteReader in(w.buf.data(), w.buf.size()); const bool ok = snap_read(b, me, in); CHECK(ok && in.at == w.buf.size(), "state %d was refused (%zu of %zu bytes read)", i, in.at, w.buf.size()); if (!ok) continue;
        WorldState x, y; world_pack(a, me, nullptr, x); world_pack(b, me, nullptr, y); if (me >= 0 && !(a.players[me].bleed > 0)) x.row(RK_PLAYER, me)[P_REVIVE] = y.row(RK_PLAYER, me)[P_REVIVE] = 0;          // how far I am with helping somebody else is my own business
        bad += differing(x, y, "round trip") > 0; for (int k = W_PANE0; k <= W_PANE3; k++) panes += std::popcount((u32)y.row(RK_WORLD, 0)[k]);
        if (me >= 0) CHECK(a.players[me].cur == b.players[me].cur, "the gun in my hand");
        CHECK(std::fabs(a.wave.blackout_t - b.wave.blackout_t) < .02f && (sim_power_cut(a) == sim_power_cut(b) || std::fabs(a.wave.blackout_t) < .02f), "the blackout: %.2f s became %.2f", a.wave.blackout_t, b.wave.blackout_t);
        for (int k = 0; k < MAX_PICKUPS; k++) { const Pickup &p = a.pickups[k], &q = b.pickups[k]; CHECK(p.kind == q.kind && (p.kind != PickupKind::Gun || (p.gun.id == q.gun.id && p.gun.tier == q.gun.tier && p.gun.attach == q.gun.attach && p.gun.mag == q.gun.mag && p.gun.reserve == q.gun.reserve)), "what lies on the floor"); }
        if (me >= 0) CHECK(a.players[me].active == b.players[me].active, "my player");
    }
    CHECK(!bad && panes > 9000, "%d states changed on the way, %d broken windows", bad, panes); std::printf("  round trip: 400 wild states, a whole one takes %.0f bytes on average\n", bytes / 400.);
}

// What a guest sends about himself.
static void reports() {
    Rng r(9); Sim s; sim_init(s, arena(), 7, true);
    for (int i = 0; i < 2000; i++) {
        scramble(s, r, 1); const Player& p = s.players[i % 4]; if (!p.active) continue;
        OwnerState o; o.stamp = r.next(); o.seen = (u16)r.next(); o.loadout = (u8)r.next(); o.spawn = (u8)r.next(); o.p = p; o.p.body.vel = spot(r, 8); o.p.weapons[0].mag = (u16)r.irange(0, 200); o.p.recoil_p = r.range(-.2f, .2f); o.p.bloom = r.range(0, 9); ByteWriter w; owner_write(o, w); CHECK(w.buf.size() < 80, "a report of %zu bytes", w.buf.size());
        OwnerState q; q.p = p; ByteReader in(w.buf.data(), w.buf.size()); CHECK(owner_read(q, in) && in.at == w.buf.size(), "a report was refused"); const Player& g = q.p;
        CHECK(q.stamp == o.stamp && q.seen == o.seen && q.loadout == o.loadout && q.spawn == o.spawn, "the head of a report"); CHECK(dist(g.body.pos, p.body.pos) < .004f && dist(g.body.vel, o.p.body.vel) < .03f && std::fabs(wrap_pi(g.yaw - p.yaw)) < .0005f && std::fabs(g.pitch - p.pitch) < .0005f && std::fabs(g.eye - p.eye) < .006f, "place %f %f", dist(g.body.pos, p.body.pos), g.pitch - p.pitch);
        CHECK(g.stance == p.stance && g.act == p.act && g.shot_seq == p.shot_seq && g.cur == p.cur && g.flashlight == p.flashlight && g.marking == p.marking && g.reviving == p.reviving && g.use_target == p.use_target && g.chambered == p.chambered, "what he does"); CHECK(std::fabs(std::remainder(g.step_phase - p.step_phase, 2.f)) < .006f, "steps %f %f", g.step_phase, p.step_phase);
        for (int k = 0; k < 2; k++) CHECK(g.weapons[k].id == p.weapons[k].id && (g.weapons[k].id == WeaponId::None || (g.weapons[k].mag == o.p.weapons[k].mag && g.weapons[k].reserve == o.p.weapons[k].reserve && g.weapons[k].tier == p.weapons[k].tier)), "gun %d", k);
    }
}

// Every kind of event, hit and request, and the ones that must be refused.
static void messages() {
    Rng r(12); std::vector<SimEvent> in; int refused = 0;
    for (int i = 0; i < 60000; i++) {
        SimEvent e; e.type = (Ev)r.irange(1, rep_event_count() - 1); e.a = (i16)(r.chance(.9f) ? r.irange(-1, 3) : r.irange(-1, 30000)); e.b = (i16)(r.chance(.9f) ? r.irange(-1, 12) : r.irange(-1, 30000)); e.c = r.chance(.8f) ? (u32)r.irange(0, 9) : r.next(); if (r.chance(.8f)) e.pos = spot(r); if (r.chance(.6f)) e.dir = normalize(spot(r) + vec3{0, .01f, 0}); if (r.chance(.6f)) e.f = r.range(-10, 900);
        ByteWriter w; events_write({&e, 1}, w); std::vector<SimEvent> out; ByteReader q(w.buf.data(), w.buf.size()); if (!events_read(out, q)) { refused++; CHECK(out.empty(), "a refused event left something behind"); continue; }
        const SimEvent& g = out[0]; CHECK(out.size() == 1 && g.type == e.type && g.a == e.a && g.b == e.b && g.c == e.c && dist(g.pos, e.pos) < .008f && dist(g.dir, e.dir) < .002f && std::fabs(g.f - e.f) <= std::fabs(e.f) * .0006f + 1e-6f, "event %d changed", (int)e.type); in.push_back(e);
    }
    CHECK(in.size() > 20000 && refused > 1000, "%zu events went through, %d were refused", in.size(), refused);
    // Real ones are never refused: a real match checks that in test_session_match. Here, the readers of tables get no number they cannot use.
    for (const SimEvent& e : in) { if (e.type == Ev::Announce) CHECK(e.c < (u32)Line::COUNT, "line %u", e.c); if (e.type == Ev::Denied) CHECK(e.b >= 0 && e.b < (int)Deny::COUNT, "deny %d", e.b); if (e.type == Ev::Impact) CHECK(e.c < (u32)Surface::COUNT, "surface %u", e.c); }
    std::vector<Happened> many, back; for (int i = 0; i < 40; i++) many.push_back({5000u + (u32)r.irange(0, 200), in[(size_t)i]}); ByteWriter w; happened_write(many, w); ByteReader q(w.buf.data(), w.buf.size()); CHECK(happened_read(back, q) && back.size() == 40, "a list of events"); for (size_t i = 0; i < back.size(); i++) CHECK(back[i].tick == many[i].tick && back[i].e.type == many[i].e.type, "when it was: %u %u", back[i].tick, many[i].tick);
    std::vector<HitClaim> c, d; for (int i = 0; i < 90; i++) { HitClaim h; h.player = (u8)r.irange(0, 3); h.enemy = (u16)r.next(); h.part = any<HitPart>(r); h.weapon = (WeaponId)r.irange(1, (int)WeaponId::COUNT - 1); h.damage = r.range(1, 900); h.pos = spot(r); h.dir = normalize(spot(r) + vec3{0, .01f, 0}); h.kind = (u8)r.irange(0, 5); c.push_back(h); }
    ByteWriter cw; claims_write(c, cw); ByteReader cr(cw.buf.data(), cw.buf.size()); CHECK(claims_read(d, cr) && d.size() == c.size() && cr.at == cw.buf.size(), "hits"); for (size_t i = 0; i < d.size(); i++) CHECK(d[i].player == c[i].player && d[i].enemy == c[i].enemy && d[i].part == c[i].part && d[i].weapon == c[i].weapon && d[i].kind == c[i].kind && std::fabs(d[i].damage / c[i].damage - 1) < .001f && dist(d[i].pos, c[i].pos) < .008f, "hit %zu", i);
    for (int i = 0; i < 20000; i++) {
        Request a, b; a.kind = (Request::Kind)r.irange(1, LAST_REQUEST); if (r.chance(.4f)) { a.shop = (u8)any<ShopKind>(r); a.item_kind = (u8)any<ItemKind>(r); } a.arg = (u16)r.next(); a.target = (i16)(r.chance(.5f) ? -1 : r.irange(0, 6000)); if (r.chance(.6f)) a.pos = spot(r); if (r.chance(.6f)) a.dir = normalize(spot(r) + vec3{0, .01f, 0}); if (r.chance(.5f)) a.f = r.range(-4, 40);
        ByteWriter q; request_write(a, q); ByteReader t(q.buf.data(), q.buf.size()); CHECK(request_read(b, t) && b.kind == a.kind && b.shop == a.shop && b.item_kind == a.item_kind && b.arg == a.arg && b.target == a.target && dist(a.pos, b.pos) < .008f && std::fabs(a.f - b.f) < .03f && t.at == q.buf.size(), "request %d", (int)a.kind);
    }
    // How smoothly the game ran on a guest's computer ends up in the host's log: numbers and the name of a graphics card, whatever somebody sends.
    SpeedNote n; n.card = "NVIDIA GeForce RTX 2050 (4 GB)"; n.width = 1920; n.height = 1080; n.wave = 4; n.phase = (u16)Phase::Fight; n.seconds = 106; n.pictures = 81; n.half = 119; n.most = 161; n.worst = 184; n.worst_at = 14; n.late = 2; n.gpu = 118; n.cpu = 91; n.used = 1874; n.budget = 3500;
    ByteWriter sw; speed_write(n, sw); ByteReader sr(sw.buf.data(), sw.buf.size()); SpeedNote m; CHECK(speed_read(m, sr) && !sr.left() && m.line() == n.line(), "how smoothly it ran"); std::printf("  \"%s\"\n", m.line().c_str());
    CHECK(m.line() == "during wave 4, 1920x1080 full screen: 106 s, 81 pictures a second, half of them within 11.9 ms, 99% within 16.1 ms, the slowest 18 ms (after 14 s), 2 over 33 ms; card 11.8 ms, processor 9.1 ms, video memory 1874 of 3500 MB, NVIDIA GeForce RTX 2050 (4 GB)", "the sentence: %s", m.line().c_str());
    { SpeedNote bad = n; bad.card = std::string("x\n[  1.0] ERROR \x1b[31m%s\0\xe2\x80\xae", 24) + std::string(300, 'y'); ByteWriter q; speed_write(bad, q); ByteReader t(q.buf.data(), q.buf.size()); CHECK(speed_read(m, t) && m.card.size() <= 60 && m.card.find_first_of("\n\x1b%[") == m.card.npos && m.card.find('\0') == m.card.npos, "somebody writes into our log: %s", m.card.c_str()); for (size_t cut = 0; cut < sw.buf.size(); cut++) { ByteReader c(sw.buf.data(), cut); CHECK(!speed_read(m, c), "half a message counts"); } }
}

// ---- differences on a bad line ----
struct Wire { f32 loss; int delay, jitter; };                                                // delay in ticks
struct Post { int at; std::vector<u8> d; };
static void send_over(std::vector<Post>& q, const Wire& l, Rng& r, int now, std::vector<u8> d) { if (!r.chance(l.loss)) q.push_back({now + l.delay + r.irange(0, l.jitter), std::move(d)}); }
// A crowd that never stands still: the worst that can happen to the numbers.
struct Crowd {
    Sim& s; Rng& r; vec3 goal[MAX_ENEMIES];
    Crowd(Sim& sim, Rng& rng) : s(sim), r(rng) { for (int i = 0; i < MAX_ENEMIES; i++) { Enemy& e = s.enemies[i]; e = Enemy{}; e.id = s.next_id++; e.type = (EnemyType)(i % 5); e.state = EState::Move; e.pos = {r.range(-20, 20), 0, r.range(-14, 14)}; e.hp = e.hp_max = 150; e.gun = WeaponId::ExpressLane; goal[i] = e.pos; } }
    void tick() {
        s.tick++; s.time += TICK; s.wave.elapsed += TICK;
        for (int i = 0; i < MAX_ENEMIES; i++) {
            Enemy& e = s.enemies[i]; e.state_t += TICK; if (dist_xz(e.pos, goal[i]) < .5f) goal[i] = {r.range(-20, 20), 0, r.range(-14, 14)};
            if (e.state == EState::Move) { const vec3 d = normalize(goal[i] - e.pos); e.pos += d * (4.f * TICK); e.yaw = damp(e.yaw, yaw_from_dir(d), 8, TICK); e.aim_yaw = wrap_pi(e.yaw + r.range(-.05f, .05f)); }
            e.aim_pitch = r.range(-.05f, .05f); if (r.chance(.02f)) { e.state = e.state == EState::Move ? EState::Fire : EState::Move; e.state_t = 0; } if (e.state == EState::Fire && r.chance(.15f)) e.shot_seq++;
            if (r.chance(.05f)) { e.hp = std::max(1.f, e.hp - 20); e.hit_seq++; e.hit_dir = normalize(spot(r)); e.hit_part = (u8)r.irange(0, 2); }
            if (e.hp < 20) { e = Enemy{}; e.id = s.next_id++; e.type = (EnemyType)r.irange(0, 5); e.state = EState::Move; e.pos = {r.range(-20, 20), 0, r.range(-14, 14)}; e.hp = e.hp_max = 150; e.gun = WeaponId::PriceCheck; }
        }
        for (Player& p : s.players) if (p.active) { p.yaw = wrap_pi(p.yaw + r.range(-.04f, .04f)); p.body.pos += forward_of(p.yaw) * (4.f * TICK); if (std::fabs(p.body.pos.x) > 20 || std::fabs(p.body.pos.z) > 14) { p.body.pos = {}; } p.step_phase = std::fmod(p.step_phase + .06f, 2.f); if (r.chance(.1f)) { p.shot_seq++; p.weapons[p.cur].mag = (u16)(p.weapons[p.cur].mag ? p.weapons[p.cur].mag - 1 : 30); } p.since_hurt += TICK; }
    }
};
struct Trip { f64 mean = 0; u32 largest = 0; f64 left_out = 0; f64 age_near = 0, age_far = 0; std::array<f64, RK_COUNT> kinds{}; };
static Trip chain(const char* name, u64 seed, Wire line, size_t budget, int ticks, bool wild) {
    Rng r(seed); Sim s; sim_init(s, arena_with_doors(), seed, true); for (int i = 0; i < 4; i++) sim_add_player(s, "Someone with a name"); s.wave.phase = Phase::Fight; Crowd crowd(s, r); for (int i = 0; i < 10; i++) sim_drop_pickup(s, PickupKind::Ammo, spot(r, 12), 100);
    SnapSender tx; SnapReceiver rx; std::vector<Post> down, up; WorldState now; int got = 0; f64 age_near = 0, age_far = 0; int n_near = 0, n_far = 0; const vec3 eye{0, 1.6f, 0}, look{0, 0, -1};
    for (int t = 0; t < ticks; t++) {
        const bool quiet = t > ticks - 300; if (!quiet) { crowd.tick(); if (wild && r.chance(.02f)) { const u32 now = s.tick; scramble(s, r, r.f01()); s.tick = now; } }
        if (t % 5 < 2 ? t % 5 == 0 : t % 5 == 2) { world_pack(s, 1, nullptr, now); ByteWriter w; if (tx.write(now, eye, look, budget, t * TICK, w)) { CHECK(tx.stats.full * 1.f > 0 && (tx.stats.count == tx.stats.full || tx.stats.largest <= budget), "%u bytes with a budget of %zu", tx.stats.largest, budget); send_over(down, line, r, t, std::move(w.buf)); } }
        for (size_t i = 0; i < down.size();) if (down[i].at <= t) {
            ByteReader in(down[i].d.data(), down[i].d.size()); const bool ok = rx.read(in); down.erase(down.begin() + (std::ptrdiff_t)i); if (!ok) continue;
            got++; const WorldState* there = tx.sent(rx.newest()); CHECK(there && there->v == rx.latest()->v && there->as_of == rx.latest()->as_of && there->tick == rx.latest()->tick, "%s: both sides hold a different state after %d snapshots", name, got);
            for (int k = 0; k < MAX_ENEMIES; k++) if (const i32* q = rx.latest()->row(RK_ENEMY, k); q[E_STATE]) { const f32 far = dist(vec3{q[E_X] / POS, 0, q[E_Z] / POS}, vec3{}), age = (f32)(rx.latest()->tick - rx.latest()->age_of(RK_ENEMY, k)) * TICK; if (far < 8) { age_near += age; n_near++; } else if (far > 16) { age_far += age; n_far++; } }
        } else i++;
        if (t % 2 == 0 && rx.any()) { ByteWriter w; w.u16_(rx.newest()); send_over(up, line, r, t, std::move(w.buf)); }
        for (size_t i = 0; i < up.size();) if (up[i].at <= t) { ByteReader in(up[i].d.data(), 2); tx.ack(in.u16_()); up.erase(up.begin() + (std::ptrdiff_t)i); } else i++;
    }
    CHECK(rx.broken == 0, "%s: %u damaged snapshots", name, rx.broken); CHECK(got > ticks / 4 * (1 - line.loss * 1.5f) * .6f, "%s: only %d snapshots of %u", name, got, tx.stats.count);
    world_pack(s, 1, nullptr, now); int wrong = 0; for (int k = 0; k < RK_COUNT; k++) for (int i = 0; i < KINDS[k].count; i++) for (int c = 0; c < KINDS[k].n; c++) { const i32 a = now.row((RowKind)k, i)[c], b = rx.latest()->row((RowKind)k, i)[c]; const Col& col = KINDS[k].cols[c]; if (a != b && !(col.slack && a && b && std::abs(a - b) <= col.slack)) { if (!wrong++) std::printf("    %s: %s %d column %d stays at %d instead of %d\n", name, KIND_NAME[k], i, c, b, a); } }
    CHECK(!wrong, "%s: %d numbers never arrived although nothing changed for five seconds", name, wrong);
    Trip q; const u32 part = tx.stats.count - tx.stats.full; q.mean = part ? (f64)tx.stats.bytes / tx.stats.count : 0; q.largest = tx.stats.largest; q.left_out = (f64)tx.stats.left_out / std::max(1u, tx.stats.count); q.age_near = age_near / std::max(1, n_near); q.age_far = age_far / std::max(1, n_far); for (int k = 0; k < RK_COUNT; k++) q.kinds[(size_t)k] = tx.kind_bits[(size_t)k] / 8. / tx.stats.count;
    std::printf("  %-34s %4d arrived, %6.0f bytes on average, %5u at most, %4.1f things wait their turn; near enemies %3.0f ms old, far ones %3.0f ms\n", name, got, q.mean, q.largest, q.left_out, q.age_near * 1e3, q.age_far * 1e3); return q;
}

// ---- garbage ----
static void garbage() {
    Rng r(77); Sim s, m; sim_init(s, arena_with_doors(), 7, true); sim_init(m, arena_with_doors(), 7, false); std::vector<std::vector<u8>> real; u64 n = 0, taken = 0;
    { SnapSender tx; WorldState now; for (int i = 0; i < 40; i++) { scramble(s, r, .4f); s.tick = 50000 + (u32)i * 3; world_pack(s, 1, nullptr, now); ByteWriter w; tx.write(now, {}, {0, 0, -1}, 1100, i, w); tx.ack((u16)(i + 1)); real.push_back(w.buf); } }
    { ByteWriter w; std::vector<SimEvent> e(20); for (int i = 0; i < 20; i++) e[(size_t)i] = {Ev::Impact, 1, -1, 2, spot(r), {0, 1, 0}, 3}; events_write(e, w); real.push_back(w.buf); } { ByteWriter w; OwnerState o; o.p = s.players[1]; owner_write(o, w); real.push_back(w.buf); } { ByteWriter w; std::vector<HitClaim> c(9); claims_write(c, w); real.push_back(w.buf); } { ByteWriter w; Request q{Request::Buy}; request_write(q, w); real.push_back(w.buf); }
    for (int i = 0; i < 120000; i++) {
        std::vector<u8> d; if (i % 4 == 0) { d.resize((size_t)r.irange(0, 400)); for (u8& b : d) b = (u8)r.next(); } else { d = real[(size_t)r.irange(0, (int)real.size() - 1)]; for (int k = r.irange(1, 6); k--;) if (!d.empty()) { if (r.chance(.8f)) d[(size_t)r.irange(0, (int)d.size() - 1)] ^= (u8)(1 << r.irange(0, 7)); else d.resize((size_t)r.irange(0, (int)d.size())); } }
        const u8* p = d.data(); const size_t len = d.size(); n++;
        { ByteReader q(p, len); std::vector<SimEvent> e; taken += events_read(e, q); } { ByteReader q(p, len); std::vector<Happened> e; taken += happened_read(e, q); } { ByteReader q(p, len); std::vector<HitClaim> c; taken += claims_read(c, q); } { ByteReader q(p, len); Request c; taken += request_read(c, q); } { ByteReader q(p, len); OwnerState o; if (owner_read(o, q)) { taken++; CHECK(finite(o.p.body.pos) && (int)o.p.stance <= last_of<Stance>() && (int)o.p.act <= last_of<Act>() && o.p.weapons[0].id < WeaponId::COUNT && o.p.cur < 2 && o.p.reviving < 4, "a report out of bounds"); } }
        if (i % 3 == 0) { ByteReader q(p, len); if (snap_read(m, 1, q)) { taken++; for (const Enemy& e : m.enemies) CHECK((int)e.state <= last_of<EState>() && e.type < EnemyType::COUNT && e.gun < WeaponId::COUNT && finite(e.pos), "an enemy out of bounds"); } }
    }
    // A chain in which single snapshots are damaged: they are noticed, and the chain goes on.
    SnapSender tx; SnapReceiver rx; WorldState now; u32 bad = 0; for (int i = 0; i < 4000; i++) { if (i % 9 == 0) scramble(s, r, .3f); s.tick = 90000 + (u32)i * 3; world_pack(s, 1, nullptr, now); ByteWriter w; if (!tx.write(now, {}, {0, 0, -1}, 1100, i * .05, w)) continue; if (r.chance(.3f)) { w.buf[(size_t)r.irange(0, (int)w.buf.size() - 1)] ^= (u8)(1 << r.irange(0, 7)); bad++; } ByteReader q(w.buf.data(), w.buf.size()); if (rx.read(q) && rx.any()) tx.ack(rx.newest()); }
    CHECK(rx.broken + rx.unknown_base > bad / 2 && rx.taken > 1500, "%u of %u damaged ones were noticed, %u taken", rx.broken, bad, rx.taken); std::printf("  garbage: %llu broken messages through every reader, %llu of them happened to mean something, nothing out of bounds; %u snapshots damaged on purpose, %u noticed by the check, chain went on\n", (unsigned long long)n, (unsigned long long)taken, bad, rx.broken);
}

// ---- the clock that evens out the arrivals ----
static void playout() {
    struct Case { const char* name; f64 delay, jitter; f32 loss; f64 gap; f64 most; } cases[] = {{"good line", .02, .002, 0, .0417, .125}, {"far away", .08, .008, .03f, .0417, .15}, {"shaky wireless", .04, .03, .05f, .0417, .22}, {"relay", .06, .01, 0, .1, .30}};
    for (const Case& c : cases) {
        Rng r(3); Playout p; std::vector<std::pair<f64, f64>> fly; f64 last = 0, dry = 0, behind = 0, uneven = 0; int n = 0; f64 next = 0;
        for (int i = 0; i < 60 * 120; i++) {
            const f64 now = 50 + i / 60.; if (now >= 50 + next) { next += c.gap; if (!r.chance(c.loss)) fly.push_back({now + c.delay + std::fabs(r.signed1()) * c.jitter, now + 1000}); }
            for (size_t k = 0; k < fly.size();) if (fly[k].first <= now) { p.arrived(fly[k].second, now); fly.erase(fly.begin() + (std::ptrdiff_t)k); } else k++;
            const f64 v = p.step(now, TICK); if (i > 600) { CHECK(v >= last, "%s: the clock ran backwards", c.name); uneven = std::max(uneven, std::fabs((v - last) * 60 - 1)); dry += v > p.newest; behind += now + 1000 - v; n++; } last = v;
        }
        std::printf("  clock, %-15s shown %3.0f ms after it happened (line %2.0f + %2.0f ms), %.2f %% of the time nothing newer was there, speed within %.0f %%\n", c.name, behind / n * 1e3, c.delay * 1e3, c.jitter * 1e3, dry * 100. / n, uneven * 100);
        CHECK(dry / n < .02, "%s: ran dry %.1f %% of the time", c.name, dry * 100 / n); CHECK(behind / n < c.delay + c.most, "%s: %.0f ms behind", c.name, behind / n * 1e3); CHECK(uneven < .26, "%s: speed off by %.0f %%", c.name, uneven * 100);
    }
}

int main() {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); std::printf("the world in numbers: %d rows, %d values, %d kinds of events, layout %08x\n", ROWS, VALUES, rep_event_count(), rep_layout());
    round_trip(); reports(); messages();
    chain("64 busy enemies, no limit", 1, {0, 3, 1}, 100000, 3600, false); const Trip t = chain("64 busy enemies, 1100 bytes", 1, {.03f, 5, 1}, 1100, 7200, false); CHECK(t.mean < 1200 && t.largest <= 1100, "%.0f bytes on average, %u at most", t.mean, t.largest); CHECK(t.age_near < .05, "near enemies are %.0f ms old", t.age_near * 1e3);
    std::printf("    of it:"); for (int k = 0; k < RK_COUNT; k++) if (t.kinds[(size_t)k] > .5) std::printf(" %s %.0f", KIND_NAME[k], t.kinds[(size_t)k]); std::printf(" bytes\n");
    chain("64 busy enemies, relay", 2, {0, 6, 2}, 600, 3600, false); chain("wild jumps, 20 % lost", 3, {.2f, 6, 5}, 1100, 7200, true); chain("wild jumps, 50 % lost", 4, {.5f, 9, 9}, 700, 7200, true);
    playout(); garbage(); return finish("replication");
}
