// Falling out of a map: who is lost, what it costs, where he comes back, what happens to things, how enemies are pushed over an edge and that none of them walks over it by himself.
//   test_game_falls
#include "test_game_sim_kit.h"
#include "test_game_house.h"
#include "game/ai.h"
#include "game/falls.h"
// A raft in the air: an upper deck 28 x 28 m at 0 with a hole in the middle, open on the east side and at half of the hole, handrails everywhere else; a lower deck at -6 under its south half and under the hole; nothing below that.
//   Upper deck x -14 to 14, z -14 to 14. Hole x -4 to 4, z -4 to 4. Open: the whole east edge (x = 14), the south rim of the hole (z = 4). Lower deck x -14 to 8, z -2 to 14 at -6: whoever falls through the south of the hole lands there, whoever falls in its north is gone. Stairs on the west side.
struct Raft {
    MapData m; NavGrid g; static constexpr f32 LOW = -6.f, LOST = -14.f;
    void box(f32 x0, f32 x1, f32 y0, f32 y1, f32 z0, f32 z1, u8 flags = SOLID) { Obb o; o.center = {(x0 + x1) * .5f, (y0 + y1) * .5f, (z0 + z1) * .5f}; o.half = {(x1 - x0) * .5f, (y1 - y0) * .5f, (z1 - z0) * .5f}; o.flags = flags; m.world.statics.push_back(o); }
    void rail(f32 x0, f32 x1, f32 y, f32 z0, f32 z1) { box(x0 - .03f, x1 + .03f, y, y + 1.05f, z0 - .03f, z1 + .03f, COL_BLOCKS_MOVE); }
    void mark(const char* kind, f32 x, f32 y, f32 z, f32 yaw = 0) { Marker k; k.kind = kind; k.pos = {x, y, z}; k.yaw = yaw; m.markers.push_back(k); }
    explicit Raft(bool deep = true) {
        m.name = "raft"; const f32 T = .4f;                                                   // slabs
        box(-14, -4, -T, 0, -14, 14); box(4, 14, -T, 0, -14, 14); box(-4, 4, -T, 0, -14, -4); box(-4, 4, -T, 0, 4, 14);
        rail(-14, 14, 0, -14, -14); rail(-14, 14, 0, 14, 14); rail(-14, -14, 0, -14, 12);      // the east side is open
        rail(-4, 4, 0, -4, -4); rail(-4, -4, 0, -4, 4); rail(4, 4, 0, -4, 4);                  // so is the south rim of the hole
        box(-14, 8, LOW - T, LOW, -2, 14); rail(-14, 8, LOW, 14, 14); rail(-14, -14, LOW, -2, -.4f); rail(-14, -14, LOW, 2.4f, 14); rail(8, 8, LOW, 3, 14);      // lower deck: open to the north and at x = 8 between z -2 and 3
        for (int i = 0; i < 32; i++) { const f32 top = -(f32)(i + 1) * 6.f / 32.f, z = 12.f - (f32)i * .3f; box(-17, -15, top - .2f, top, z - .3f, z); }                             // stairs outside on the west side, down to the north
        box(-17, -14, -T, 0, 12, 14); rail(-17, -17, 0, 2.4f, 14); rail(-17, -14, 0, 14, 14); box(-17, -14, LOW - T, LOW, -.4f, 2.4f); rail(-17, -17, LOW, -.4f, 2.4f); rail(-17, -14, LOW, -.4f, -.4f); (void)deep;
        for (int i = 0; i < 4; i++) mark("player_spawn", -8.f + (f32)i * 1.5f, 0, 9); for (const f32 z : {-12.f, 0.f, 12.f}) mark("enemy_spawn", -12, 0, z);
        Marker z; z.kind = "zone"; z.name = "Toys"; z.a = 15; z.b = 15; m.markers.push_back(z); m.world.build(); m.bounds = m.world.bounds; if (deep) m.card.lost_y = LOST; g.build(m);
    }
};
static Raft& raft() { static Raft r; return r; }
constexpr f32 EAST = -PI * .5f, NORTH = 0, SOUTH = PI, WEST = PI * .5f;
struct Scene; static bool s_over(const Match& m) { return m.s.wave.over || m.s.wave.phase == Phase::Defeat; }
struct Scene : Match {
    explicit Scene(int players = 1, u64 seed = 1) : Match(seed, players, raft().m) { strict = false; empty_fight(s); for (Enemy& e : s.enemies) e = Enemy{}; for (Cart& c : s.carts) c = Cart{}; for (int i = 0; i < players; i++) put(i, {-8.f + (f32)i * 2.f, 0, 10}, EAST); }
    Player& p(int i = 0) { return s.players[i]; }
    f32 gone(int i = 0) const { return fall_gone(s, i); }
    int hurts = 0; f32 hurt = 0; int booms = 0; std::vector<SimEvent> kills;
    void step() { tick(); for (const SimEvent& e : last) { if (e.type == Ev::PlayerHurt) { hurts++; hurt += e.f; } booms += e.type == Ev::Explosion; if (e.type == Ev::Kill) kills.push_back(e); } }
    void go(f32 sec) { for (int i = (int)std::lround(sec / TICK); i > 0; i--) step(); }
    template <class F> f32 till(F&& done, f32 limit) { for (f32 t = 0; t < limit; t += TICK) { if (done()) return t; step(); } return done() ? limit : -1; }
    // Over the open east edge and back again. Returns the seconds he was gone, -1 = he never fell or never came back.
    f32 fall(int i = 0) { cmd[i].yaw = EAST; cmd[i].move_y = 1; const f32 t = till([&] { return gone(i) > 0; }, 8); cmd[i].move_y = 0; if (t < 0) return -1; return till([&] { return gone(i) <= 0; }, 8); }
    Enemy* stand(EnemyType t, vec3 at, f32 yaw = WEST) { Enemy* e = foe(t, at, yaw); if (e) for (int i = 0; i < 20; i++) { e->pos = at; e->vel = {}; step(); } return e; }
};
static bool on_deck(vec3 p, f32 y) { return std::fabs(p.y - y) < .3f; }

// ---- players ----
static void players_fall() {
    { Scene m; m.put(0, {9, 0, -9}, EAST); Player& p = m.p(); p.plate_hp = 50; p.plates = 1; m.go(1); const f32 t = m.fall();
      std::printf("over the edge: gone for %.2f s, back at %.1f %.1f %.1f (%.1f m from it), health %.0f, armor %.0f, protected for %.1f s\n", t, p.body.pos.x, p.body.pos.y, p.body.pos.z, 14 - p.body.pos.x, p.health, p.plate_hp, p.spawn_protect);
      CHECK(t > 2.4f && t < 2.7f, "gone for %.2f s", t); CHECK(p.health == PLAYER_HP - FALL_COSTS && p.plate_hp == 50 && p.plates == 1, "health %.0f armor %.0f", p.health, p.plate_hp); CHECK(on_deck(p.body.pos, 0) && 14 - p.body.pos.x >= .95f, "back at %.1f %.1f", p.body.pos.x, p.body.pos.y); CHECK(p.spawn_protect > 1.8f && m.hurts == 1 && m.hurt == FALL_COSTS, "protected %.1f, hurt %d times by %.0f", p.spawn_protect, m.hurts, m.hurt); CHECK(length(p.body.vel) < .5f && p.stance == Stance::Stand, "still moving"); m.go(1); CHECK(p.alive() && on_deck(p.body.pos, 0), "gone again"); }
    // Onto the lower deck through the hole: that costs nothing.
    { Scene m; m.put(0, {-3, 0, 7}, NORTH); m.go(.5f); m.cmd[0].move_y = 1; const f32 t = m.till([&] { return m.p().body.pos.y < -5.9f && m.p().body.grounded; }, 6); m.cmd[0].move_y = 0; m.go(3); CHECK(t > 0 && m.p().health == PLAYER_HP && m.hurts == 0 && on_deck(m.p().body.pos, Raft::LOW), "health %.0f at %.1f %.1f", m.p().health, m.p().body.pos.y, m.p().body.pos.z); }
    // From the lower deck he comes back to the lower deck.
    { Scene m; m.put(0, {4, Raft::LOW, 1}, EAST); m.go(.6f); const f32 t = m.fall(); CHECK(t > 2.4f && on_deck(m.p().body.pos, Raft::LOW) && m.p().body.pos.x < 7.1f, "%.2f s, back at %.1f %.1f %.1f", t, m.p().body.pos.x, m.p().body.pos.y, m.p().body.pos.z); }
    // Somebody waits at the newest spot: he comes back farther away.
    { Scene m; m.put(0, {-9, 0, -10}, EAST); m.cmd[0].move_y = 1; m.till([&] { return m.p().body.pos.x > 12.5f; }, 9); Enemy* e = m.stand(EnemyType::Riot, {11, 0, -10}); m.cmd[0].yaw = EAST; const f32 t = m.till([&] { return m.gone() > 0; }, 5); m.cmd[0].move_y = 0; if (e) { e->pos = {11, 0, -10}; } m.till([&] { if (e) { e->pos = {11, 0, -10}; e->vel = {}; } return m.gone() <= 0; }, 5); const f32 d = e ? dist(e->pos, m.p().body.pos) : 0; std::printf("somebody waits at the edge: back %.1f m away from him\n", d); CHECK(t >= 0 && d > 5.5f, "back %.1f m away", d); }
    // With 60 or less he lies down there, and his friend can help him up.
    { Scene m(2); m.put(0, {9, 0, -9}, EAST); m.go(.5f); m.p().health = 60; m.p().since_hurt = 0; const f32 t = m.fall();  Player& p = m.p(); CHECK(t > 0 && p.stance == Stance::Downed && p.bleed > 10, "stance %d bleed %.1f health %.0f", (int)p.stance, p.bleed, p.health); CHECK(on_deck(p.body.pos, 0) && !s_over(m), "at %.1f", p.body.pos.y);
      m.put(1, p.body.pos + vec3{-1, 0, 0}, EAST); m.look_at(1, p.body.pos + vec3{0, .4f, 0}); m.press(1, BTN_USE); const f32 up = m.till([&] { return p.stance != Stance::Downed; }, 8); m.cmd[1].down = 0; CHECK(up > 0 && p.health > 0, "nobody could help him: %.1f", up); }
    // On the floor and over the edge: he lies there again, it costs nothing, and the clock stood still meanwhile.
    { Scene m(2); m.put(0, {12.6f, 0, -9}, EAST); m.go(.5f); player_down(m.s, 0); m.go(.3f); Player& p = m.p(); m.cmd[0].yaw = EAST; m.cmd[0].move_y = 1; f32 before = 0; const f32 t = m.till([&] { if (m.gone() <= 0) before = p.bleed; return m.gone() > 0; }, 20); m.cmd[0].move_y = 0; const f32 back = m.till([&] { return m.gone() <= 0; }, 6); std::printf("crawls over the edge after %.1f s: back after %.2f s, bleed %.2f, before %.2f\n", t, back, p.bleed, before);
      CHECK(t > 0 && back > 2.4f && p.stance == Stance::Downed && std::fabs(p.bleed - before) < .1f && m.hurt == 0, "stance %d, bleed %.1f was %.1f, hurt %.0f", (int)p.stance, p.bleed, before, m.hurt); }
    // While a friend is helping him he rolls over the edge: the friend stands there with empty hands and helps him again where he comes back.
    { Scene m(2); m.put(0, {13.2f, 0, -9}, EAST); m.go(.5f); player_down(m.s, 0); m.put(1, {12.4f, 0, -9}, EAST); m.look_at(1, {13.2f, .4f, -9}); m.press(1, BTN_USE); m.go(1.2f); const f32 had = m.p().revive_t; m.p().body.pos.x = 14.6f; m.till([&] { return m.gone() > 0; }, 4); const vec3 friend_at = m.p(1).body.pos; m.till([&] { return m.gone() <= 0; }, 6); m.cmd[1].down = 0; m.go(.3f); CHECK(had > .2f && m.p().stance == Stance::Downed && dist(friend_at, m.p(1).body.pos) < .3f, "revive %.2f stance %d", had, (int)m.p().stance);
      m.put(1, m.p().body.pos + vec3{-1, 0, 0}, EAST); m.look_at(1, m.p().body.pos + vec3{0, .4f, 0}); m.press(1, BTN_USE); CHECK(m.till([&] { return m.p().stance != Stance::Downed; }, 8) > 0, "nobody could help him"); }
    // With a shield on his arm.
    { Scene m; m.put(0, {9, 0, -9}, EAST); m.p().shield = SHIELD_HP; m.go(.5f); const f32 t = m.fall(); CHECK(t > 0 && m.p().shield == SHIELD_HP && m.p().health == 40, "shield %.0f health %.0f", m.p().shield, m.p().health); }
    // Alone and too weak: he goes down like after a bullet; the match does not end while he falls. Both at once: both come back.
    { Scene m; m.put(0, {9, 0, -9}, EAST); m.go(.5f); m.p().health = 30; m.p().since_hurt = 0; m.fall(); CHECK(m.p().stance == Stance::Downed && !m.s.wave.over, "stance %d over %d", (int)m.p().stance, m.s.wave.over); }
    { Scene m(2); m.put(0, {9, 0, -9}, EAST); m.put(1, {9, 0, -6}, EAST); m.go(.5f); for (int i = 0; i < 2; i++) { m.cmd[i].yaw = EAST; m.cmd[i].move_y = 1; } const f32 t = m.till([&] { return m.gone(0) > 0 && m.gone(1) > 0; }, 6); for (int i = 0; i < 2; i++) m.cmd[i].move_y = 0; m.till([&] { return m.gone(0) <= 0 && m.gone(1) <= 0; }, 6); m.go(.2f); CHECK(t > 0 && !m.s.wave.over && m.p(0).alive() && m.p(1).alive() && dist(m.p(0).body.pos, m.p(1).body.pos) > .6f, "over %d", m.s.wave.over); }
    // The last one falls while his friend is dead: nobody is left up there, and still the match goes on.
    { Scene m(2); m.p(1).health = 0; m.p(1).bleed = 0; player_sync_life(m.p(1)); m.put(0, {9, 0, -9}, EAST); m.go(.5f); m.fall(); m.go(.5f); CHECK(!m.s.wave.over && m.s.wave.phase == Phase::Fight && m.p().alive(), "phase %d", (int)m.s.wave.phase); }
    // The last enemy dies while he falls: the break begins, he comes back into it on his feet and without a debt he cannot pay.
    { Scene m(2); m.put(0, {9, 0, -9}, EAST); Enemy* e = m.stand(EnemyType::Looter, {-10, 0, -10}); m.p().health = 50; m.p().since_hurt = 0; m.s.wave.to_spawn = 0; m.s.wave.total = m.s.wave.alive; m.cmd[0].move_y = 1; m.cmd[0].yaw = EAST; m.till([&] { return m.gone() > 0; }, 6); m.cmd[0].move_y = 0; if (e) hurt_enemy(m.s, *e, 1e5f, HIT_BODY, e->pos, {1, 0, 0}, 1, WeaponId::None, Hurt::Bullet, false); m.till([&] { return m.gone() <= 0; }, 6); m.go(.5f);
      std::printf("the wave ends while he falls: phase %d, stance %d, health %.0f\n", (int)m.s.wave.phase, (int)m.p().stance, m.p().health); CHECK(m.s.wave.phase == Phase::Prep && m.p().stance == Stance::Stand && m.p().health > 0 && on_deck(m.p().body.pos, 0), "phase %d stance %d at %.1f", (int)m.s.wave.phase, (int)m.p().stance, m.p().body.pos.y); }
    // With a cart in his hands: the cart is gone, he comes back with empty hands and the cart returns in the next break.
    { Scene m; m.put(0, {10, 0, -9}, EAST); Cart& c = m.s.carts[0]; c = Cart{}; c.active = true; c.body.pos = {10, 0, -10}; c.body.yaw = EAST; m.look_at(0, c.body.pos + vec3{0, .9f, 0}); m.go(.2f); m.press(0, BTN_USE); m.go(.4f); const bool held = m.p().cart == 0; const f32 t = m.fall(); m.go(1); CHECK(held && t > 0 && m.p().cart < 0 && !c.active, "held %d, %.1f s, cart %d active %d at %.1f %.1f", held, t, m.p().cart, c.active, c.body.pos.x, c.body.pos.y); }
}

// ---- pushing ----
// How far a push of v m/s moves one of them on a level floor.
static f32 pushed(EnemyType k, f32 v) { Scene m; m.put(0, {-13, 0, 13}, EAST); Enemy* e = m.stand(k, {-10, 0, -9}, WEST); if (!e) return -1; e->hp = e->hp_max = 1e5f; const u16 id = e->id; const vec3 from = e->pos; shove_enemy(m.s, *e, {v, 0, 0}, 0); f32 far = 0; for (int i = 0; i < 42; i++) { m.step(); if (e->id == id) far = std::max(far, e->pos.x - from.x); } return far; }
static void pushes() {
    using E = EnemyType; std::printf("a push of            7.0   4.0   3.0   2.5 m/s moves on a level floor\n");
    for (const E k : {E::Looter, E::Assault, E::Riot, E::Specialist, E::Marksman, E::Dog, E::RoboDog, E::Heavy, E::Juggernaut}) { f32 d[4]; int n = 0; for (const f32 v : {7.f, 4.f, 3.f, 2.5f}) d[n++] = pushed(k, v); std::printf("  %-14s %5.2f %5.2f %5.2f %5.2f m\n", edef(k).name, d[0], d[1], d[2], d[3]); const bool big = k == E::Heavy || k == E::Juggernaut; if (!big) CHECK(d[0] > 2.2f && d[0] < 4.5f && d[2] > .5f && d[3] > .3f, "%s", edef(k).name); else CHECK(d[0] < 1.4f && d[0] > .15f, "%s", edef(k).name); }
}

// Everything that pushes, done the way it happens in the game: he stands `off` meters from the open edge and looks at the player, who stands west of him.
enum class Way { Shotgun, Knife, Shield, Blast, Cart, Pistol, Count };
static const char* WAY[] = {"shotgun", "knife", "shield", "blast", "cart", "pistol"};
static bool over(EnemyType k, Way w, f32 off) {
    Scene m; const vec3 at{14 - off, 0, -9}; Player& p = m.p(); m.put(0, at - vec3{w == Way::Knife || w == Way::Shield ? 1.45f : w == Way::Cart ? 5.f : 2.75f, 0, 0}, EAST); Enemy* e = m.foe(k, at, WEST); if (!e) return false;
    e->hp = e->hp_max = 1e5f; if (w == Way::Shield) { p.shield = SHIELD_HP; m.cmd[0].down = BTN_CROUCH; } auto hold = [&] { e->pos = at; e->vel = {}; e->yaw = e->aim_yaw = WEST; p.health = PLAYER_HP; }; for (int i = 0; i < 40; i++) { hold(); m.look_at(0, at + vec3{0, edef(k).height * .6f, 0}); m.step(); }
    if (w == Way::Shotgun || w == Way::Pistol) { WeaponSlot g{w == Way::Pistol ? WeaponId::PriceCheck : WeaponId::Doorbuster, 0, 0}; g.mag = (u16)weapon_mag_size(g); g.reserve = 20; p.weapons[p.cur] = g; p.loadout_seq++; for (int i = 0; i < 70; i++) { hold(); m.look_at(0, at + vec3{0, edef(k).height * .6f, 0}); m.step(); } hold(); m.press(0, BTN_FIRE); m.step(); m.cmd[0].down = 0; }
    if (w == Way::Knife || w == Way::Shield) { m.press(0, BTN_MELEE); m.step(); m.cmd[0].down &= ~BTN_MELEE; for (int i = 0; i < 40 && !m.count[(int)Ev::Melee]; i++) { if (!m.last.empty() && m.find(Ev::Melee)) break; hold(); m.step(); } }
    if (w == Way::Blast) sim_explode(m.s, at + vec3{-1.4f, .3f, 0}, 6, 200, 0, (u8)Boom::Frag);
    if (w == Way::Cart) { Cart& c = m.s.carts[0]; c = Cart{}; c.active = true; c.body.pos = at - vec3{2.9f, 0, 0}; c.body.yaw = EAST; c.body.vel = {6.5f, 0, 0}; pv(m.s).ch[0].by = 0; for (int i = 0; i < 60; i++) { hold(); m.step(); if (const SimEvent* q = m.find(Ev::CartHit); q && q->c == 1) break; } }
    const u16 id = e->id; const int killed = m.s.wave.killed, money = p.money; m.kills.clear(); f32 fell = -1; for (f32 t = 0; t < 4; t += TICK) { m.step(); if (!m.kills.empty()) { fell = t; break; } if (e->id == id && e->pos.y > -.1f && !shoved(m.s, *e) && t > 1.4f) break; }
    if (fell < 0) return false;
    int cash = 0, other = 0; vec3 lies; for (const Pickup& q : m.s.pickups) if (q.kind == PickupKind::Cash) { cash++; lies = q.pos; } else if (q.kind != PickupKind::None) other++;
    const SimEvent& x = m.kills[0]; CHECK(x.a == 0 && m.s.wave.killed == killed + 1 && p.money > money, "%s by %s: kill for %d, %d killed, %d money", edef(k).name, WAY[(int)w], x.a, m.s.wave.killed - killed, p.money - money); CHECK(!other && (!cash || (lies.x > 11.2f && lies.x < 13.6f && on_deck(lies, 0))), "%s by %s: %d other things, money at %.1f %.1f", edef(k).name, WAY[(int)w], other, lies.x, lies.y);
    m.go(5); bool body = false; for (const Enemy& q : m.s.enemies) body |= q.active(); CHECK(!body, "%s by %s: still there", edef(k).name, WAY[(int)w]); return true;
}
static void enemies_fall() {
    using E = EnemyType; std::printf("how far from an open edge he may stand and still goes over it (m):\n                 "); for (const char* w : WAY) std::printf("%9s", w); std::puts("");
    for (const E k : {E::Looter, E::Assault, E::Riot, E::Specialist, E::Dog, E::RoboDog, E::Heavy, E::Juggernaut}) {
        f32 most[(int)Way::Count] = {}; std::printf("  %-15s", edef(k).name); for (int w = 0; w < (int)Way::Count; w++) { for (const f32 off : {.45f, .6f, .8f, 1.f, 1.3f, 1.7f, 2.2f, 2.8f, 3.4f}) { if (!over(k, (Way)w, off)) break; most[w] = off; } std::printf("%9.2f", most[w]); } std::puts("");
        const bool big = k == E::Heavy || k == E::Juggernaut; CHECK(big ? !most[(int)Way::Pistol] : most[(int)Way::Pistol] >= .6f && most[(int)Way::Pistol] < 1.1f, "%s: a pistol throws him over from %.2f m", edef(k).name, most[(int)Way::Pistol]); if (!big) CHECK(most[0] >= .45f && most[1] >= .45f && most[2] >= .8f && most[3] >= 1.7f && most[4] >= .45f, "%s stays", edef(k).name); else CHECK(most[3] >= .45f && most[3] < 1.1f, "%s: %.2f by a blast", edef(k).name, most[3]);
    }
    // Nobody pushes him: he falls for nobody. Six seconds after a hit he falls for nobody, four seconds after it for whoever hit him.
    for (const f32 wait : {4.f, 6.f}) { Scene m; Enemy* e = m.stand(E::Looter, {12, 0, -9}); e->hp = e->hp_max = 1e5f; hurt_enemy(m.s, *e, 5, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, Hurt::Bullet, false); for (int i = 0; i < (int)(wait / TICK); i++) { e->pos = {12, 0, -9}; e->vel = {}; m.step(); } m.kills.clear(); e->pos = {16, -11, -9}; m.go(1); CHECK(m.kills.size() == 1 && m.kills[0].a == (wait < 5 ? 0 : -1), "%.0f s after a hit: %zu kills, for %d", wait, m.kills.size(), m.kills.empty() ? 9 : m.kills[0].a); }
    // Shot while he falls: he is dead once, not twice. Shot at the edge and pushed by it: the body goes over.
    { Scene m; Enemy* e = m.stand(E::Looter, {13.2f, 0, -9}); shove_enemy(m.s, *e, {6, 0, 0}, 0); m.till([&] { return e->pos.y < -2; }, 3); const int k0 = m.s.wave.killed; m.kills.clear(); hurt_enemy(m.s, *e, 1e5f, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, Hurt::Bullet, false); f32 low = 0; m.till([&] { low = std::min(low, e->active() ? e->pos.y : 0.f); return !e->active(); }, 9); CHECK(m.s.wave.killed == k0 + 1 && m.kills.size() == 1 && low < -30, "killed %d times, body down to %.1f", m.s.wave.killed - k0, low); }
    { Scene m; Enemy* e = m.stand(E::Looter, {13.2f, 0, -9}); e->hp = 10; sim_explode(m.s, {11.8f, .3f, -9}, 6, 300, 0, (u8)Boom::Frag); f32 low = 0; m.till([&] { low = std::min(low, e->active() ? e->pos.y : 0.f); return !e->active(); }, 9); std::printf("killed by the blast that throws him: his body gets down to %.0f m\n", low); CHECK(low < -20, "the body stays at %.1f", low); }
    // A dead robot dog that goes over is gone for good.
    { Scene m; Enemy* e = m.stand(E::RoboDog, {13.2f, 0, -9}); e->hp = 10; sim_explode(m.s, {11.8f, .3f, -9}, 6, 900, 0, (u8)Boom::Frag); m.go(8); CHECK(!e->active(), "robot dog: state %d at %.1f %.1f", (int)e->state, e->pos.x, e->pos.y); }
}
// By themselves nobody falls, however many there are and whatever they do, as long as nobody pushes them.
static void nobody_walks_over() {
    using E = EnemyType; for (int seed = 1; seed <= 4; seed++) {
        Scene m(1, (u64)seed); const vec3 at = seed == 1 ? vec3{13.2f, 0, 0} : seed == 2 ? vec3{0, 0, 5} : seed == 3 ? vec3{6.5f, Raft::LOW, 0} : vec3{13.2f, 0, 12}; m.put(0, at, seed == 2 ? NORTH : WEST); m.s.wave.number = 9; const E K[] = {E::Looter, E::Riot, E::Assault, E::Dog, E::Specialist, E::Heavy, E::RoboDog, E::Dog, E::Paratrooper, E::Juggernaut, E::Looter, E::Assault};
        std::vector<u16> ids; for (int i = 0; i < 12; i++) if (Enemy* e = m.foe(K[i], m.s.nav->nearest({-9.f + (f32)(i % 6) * 1.7f, 0, i < 6 ? -9.f : 7.f}, edef(K[i]).radius))) { e->hp = e->hp_max = 1e5f; ids.push_back(e->id); }
        f32 near = 9, hurt = 0; int fell = 0; std::string who; for (f32 t = 0; t < 45; t += TICK) { m.p().health = PLAYER_HP; m.p().body.pos = at; m.p().body.vel = {}; m.step(); hurt += m.hurt; m.hurt = 0; for (const Enemy& e : m.s.enemies) if (e.hostile()) { if (e.pos.y > -.3f && e.state != EState::Leap) near = std::min(near, 14 - e.pos.x); if (e.pos.y < Raft::LOW - 1) { fell++; who = edef(e.type).name; } } }
        int left = 0; for (const Enemy& e : m.s.enemies) left += e.hostile(); std::printf("twelve of them around a player at %.0f %.0f %.0f for 45 s: %d left, %.0f damage, closest to the east edge %.2f m%s%s\n", at.x, at.y, at.z, left, hurt, near, who.empty() ? "" : ", fell: ", who.c_str()); CHECK(left == (int)ids.size() && !fell, "%d of %zu left (%s)", left, ids.size(), who.c_str()); CHECK(hurt > 30, "they do nothing to him"); }
}

// ---- things ----
static int count(const Sim& s, PickupKind k) { int n = 0; for (const Pickup& q : s.pickups) n += q.kind == k; return n; }
static void things() {
    { Scene m; vec3 where; auto drop = [&](PickupKind k, vec3 at) { const int i = sim_drop_pickup(m.s, k, at, 50); if (i >= 0) where = m.s.pickups[i].pos; return i >= 0; };
      CHECK(drop(PickupKind::Cash, {18, -3, -9}) && where.x > 12 && where.x < 13.4f && on_deck(where, 0), "money lies at %.1f %.1f %.1f", where.x, where.y, where.z); CHECK(!drop(PickupKind::Ammo, {18, -3, -9}) && !drop(PickupKind::Plate, {0, 0, -3}), "loot in the air");
      CHECK(drop(PickupKind::Ammo, {0, 1, 2}) && on_deck(where, Raft::LOW), "through the hole onto the lower deck: %.1f", where.y); CHECK(drop(PickupKind::Ammo, {13.9f, 0, 3}) && on_deck(where, 0), "at the very edge: %.1f", where.y); }
    // A grenade and a rocket over the edge vanish without a bang. One that lands on the lower deck goes off there.
    for (const ProjKind k : {ProjKind::Frag, ProjKind::Rocket, ProjKind::SmokeCan}) { Scene m; m.booms = 0; const int i = sim_throw(m.s, k, {15, 1, -9}, {4, -2, 0}, 0, k == ProjKind::Rocket ? 9.f : 6.f, 200); m.go(9); CHECK(i >= 0 && !m.booms && m.s.projectiles[(size_t)std::max(0, i)].kind == ProjKind::None, "kind %d: %d bangs", (int)k, m.booms); }
    { Scene m; m.booms = 0; sim_throw(m.s, ProjKind::Frag, {0, 1, 2}, {0, -1, 0}, 0, 3, 200); m.go(4); CHECK(m.booms == 1, "%d bangs on the lower deck", m.booms); }
    // Mortar and airstrike across the hole: what finds a floor goes off there, on both decks, the rest is gone.
    { Scene m; m.put(0, {-12, 0, 12}, EAST); std::vector<vec3> at; for (int k = 0; k < 7; k++) { const vec3 q{-1.f, 0, -12.f + 4.f * (f32)k}; sim_throw(m.s, ProjKind::Bomb, q + vec3{0, 26, 0}, {0, -34, 0}, 0, 1.6f, 300); for (int i = 0; i < MAX_PROJECTILES; i++) if (m.s.projectiles[i].kind == ProjKind::Bomb && dist_xz(m.s.projectiles[i].body.pos, q) < .1f) pv(m.s).stuck_off[i].y = 0; }
      for (int i = 0; i < 300; i++) { m.step(); for (const SimEvent& e : m.last) if (e.type == Ev::Explosion) at.push_back(e.pos); } int up = 0, low = 0, bad = 0; for (const vec3& q : at) (on_deck(q, 0) || on_deck(q, .3f) ? up : on_deck(q, Raft::LOW) || on_deck(q, Raft::LOW + .3f) ? low : bad)++; int left = 0; for (const Projectile& q : m.s.projectiles) left += q.kind != ProjKind::None;
      std::printf("seven bombs across the hole: %d on the upper deck, %d on the lower, %d elsewhere, %d still there\n", up, low, bad, left); CHECK(up == 5 && low == 1 && !bad && !left, "%d up %d low %d bad %d left", up, low, bad, left); }
    // A claymore that rides on a cart over the edge is gone with it, one that stands at the edge stays and works. A sentry gun is never put down half over the edge, and no blast moves it.
    { Scene m; Cart& c = m.s.carts[0]; c = Cart{}; c.active = true; c.body.pos = {12, 0, -9}; c.body.yaw = EAST; c.body.vel = {6, 0, 0}; Placed& q = m.s.placed[0]; q = Placed{}; q.active = true; q.id = 9; q.owner = 0; q.cart = 0; q.pos = c.body.pos; Placed& w = m.s.placed[1]; w = Placed{}; w.active = true; w.id = 10; w.owner = 0; w.pos = {13.7f, 0, 9}; w.yaw = WEST; m.booms = 0; m.go(4); CHECK(!c.active && !m.s.placed[0].active && m.s.placed[1].active && !m.booms, "cart %d claymores %d %d", c.active, m.s.placed[0].active, m.s.placed[1].active);
      if (Enemy* e = m.foe(EnemyType::Looter, {11.5f, 0, 9}, EAST)) { m.go(2); CHECK(m.booms == 1 && !e->hostile(), "the claymore at the edge: %d bangs", m.booms); } }
    { Scene m; Player& p = m.p(); vec3 at; int put = 0, bad = 0; for (f32 x = 11.5f; x < 13.8f; x += .1f) { m.put(0, {x, 0, -9}, EAST); if (sentry_spot(m.s, p, at)) { put++; bad += at.x > 13.65f; } } CHECK(put > 3 && !bad, "%d places, %d over the edge", put, bad);
      m.put(0, {11.9f, 0, -9}, EAST); p.sentries = 1; m.tap(0, BTN_SENTRY); m.till([&] { return !p.sentries; }, 3); Enemy* gun = nullptr; for (Enemy& e : m.s.enemies) if (e.type == EnemyType::Sentry && e.alive()) gun = &e; CHECK(gun, "no sentry gun"); if (gun) { const vec3 was = gun->pos; sim_explode(m.s, was + vec3{-1, .3f, 0}, 6, 20, -1, (u8)Boom::Frag); m.go(2); CHECK(dist(gun->pos, was) < .01f, "it moved by %.2f", dist(gun->pos, was)); } }
    // Men on ropes over the hole come down on the lower deck or are set beside it, never in the air.
    { Scene m; for (const vec3 q : {vec3{0, 7, 2}, vec3{0, 7, -3}, vec3{3, 7, -3.4f}}) { Enemy* e = ai_spawn(m.s, EnemyType::Paratrooper, q, 0, 5, true); CHECK(e, "nobody came"); if (!e) continue; e->hp = 1e5f; const u16 id = e->id; m.till([&] { return e->state != EState::Rappel; }, 6); m.go(1); CHECK(e->id == id && e->hostile() && (on_deck(e->pos, 0) || on_deck(e->pos, Raft::LOW)), "rope at %.0f %.0f: %s at %.1f %.1f %.1f", q.x, q.z, e->hostile() ? "stands" : "dead", e->pos.x, e->pos.y, e->pos.z); *e = Enemy{}; } }
    // Shot off the rope over the hole: he falls past the upper deck.
    { Scene m; Enemy* e = ai_spawn(m.s, EnemyType::Paratrooper, {0, 7, 2}, 0, 5, true); if (e) { m.go(.4f); hurt_enemy(m.s, *e, 1e5f, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, Hurt::Bullet, false); m.go(3); CHECK(on_deck(e->pos, Raft::LOW) && e->rope_y == 0, "lies at %.1f, rope %.1f", e->pos.y, e->rope_y); } }
    // Our robot dog keeps away from the edge like everybody; a drone shot down over the hole falls through it.
    { Scene m; m.put(0, {13.5f, 0, -9}, EAST); Enemy* e = ai_spawn_ally(m.s, EnemyType::RoboDog, {11, 0, -9}, 0, WeaponId::ExpressLane); CHECK(e, "no dog"); if (e) { f32 near = 9; for (int i = 0; i < 900; i++) { m.cmd[0].move_y = 0; if (i % 120 == 0) m.p().body.pos = {13.5f, 0, -9.f + (f32)(i / 120) * 2.f}; m.step(); near = std::min(near, 14 - e->pos.x); } CHECK(e->alive() && near > EDGE_KEEP - .06f, "alive %d, %.2f m from the edge", e->alive(), near); } }
    { Scene m; Enemy* e = m.foe(EnemyType::Drone, {0, 2.5f, 2}, WEST); if (e) { m.step(); hurt_enemy(m.s, *e, 1e5f, HIT_BODY, e->pos, {1, 0, 0}, 0, WeaponId::StockingStuffer, Hurt::Bullet, false); m.go(3); CHECK(e->pos.y < Raft::LOW + .4f && e->pos.y > Raft::LOW - .4f, "drone at %.1f", e->pos.y); } }
}
int main() {
    const Raft& r = raft(); std::printf("raft: %d cells, %zu storeys\n", r.g.cells(), r.g.storeys.size()); players_fall(); pushes(); enemies_fall(); things(); nobody_walks_over();
    std::printf("falls %s (%d checks)\n", g_fail ? "FAILED" : "ok", g_checks); return g_fail != 0;
}
