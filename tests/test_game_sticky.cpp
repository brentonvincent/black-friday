// What we throw: grenades that stick to whatever they hit, and smoke bombs that nobody looks through.
#include "test_game_ai_kit.h"
using E = EnemyType;
static constexpr f32 NORTH = 0; static const vec3 SPOT{0, 0, 10.8f};
static void quiet(Match& m, int wave = 9) { m.s.wave.timer = 1e6f; m.s.wave.number = wave; m.run(.2f); for (Player& p : m.s.players) p.spawn_protect = 0; }
static const SimEvent* boom(const Match& m) { for (const SimEvent& e : m.last) if (e.type == Ev::Explosion && e.c == (u32)Boom::Frag) return &e; return nullptr; }
static int slaps(const Match& m) { int n = 0; for (const SimEvent& e : m.last) n += e.type == Ev::Bounce && e.b == (i16)ProjKind::Frag; return n; }
static vec3 hand(const Sim& s) { return s.players[0].eye_pos() + s.players[0].look() * .3f; }
// Thrown at the world: it stays where it hits, and goes off there.
static void to_things() {
    int walls = 0, floors = 0; f32 slowest = 0, quickest = 9;
    for (int k = 0; k < 24; k++) {
        Match m(50 + k); quiet(m); Sim& s = m.s; const f32 yaw = k * TAU / 24, pitch = k % 3 == 0 ? .10f : k % 3 == 1 ? -.05f : -.45f; m.put(0, SPOT, yaw); const vec3 look = dir_from_yaw_pitch(yaw, pitch); const int i = sim_throw(s, ProjKind::Frag, hand(s), look * 17.f, 0, 3.5f, BLASTS[0].damage); CHECK(i >= 0, "it is thrown"); if (i < 0) continue; Projectile& q = s.projectiles[i]; const u16 id = q.id;
        int t = 0, stuck_at = -1, slap = 0; vec3 where; bool moved = false; const SimEvent* b = nullptr; while (t < 60 * 5 && !b) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; m.tick(); t++; slap += slaps(m); if (q.id == id && q.kind == ProjKind::Frag && q.stuck) { if (stuck_at < 0) { stuck_at = t; where = q.body.pos; } else moved |= length2(q.body.pos - where) > 1e-6f; } b = boom(m); }
        CHECK(b && stuck_at > 0 && slap == 1 && !moved, "throw %d: it sticks after %.2f s and stays there, %d slap(s)", k, stuck_at / 60.f, slap); if (!b || stuck_at < 0) continue; const f32 after = (t - stuck_at) / 60.f; CHECK(after <= FRAG_STUCK_S + .05f && t <= 60 * 3.5f + 2, "throw %d: it goes off %.2f s after it has stuck, %.2f s after the throw", k, after, t / 60.f); CHECK(dist(b->pos, where) < .1f, "and where it stuck: %.2f m away", dist(b->pos, where)); slowest = std::max(slowest, after); quickest = std::min(quickest, after); (where.y > .2f ? walls : floors)++;
    }
    std::printf("24 throws: %d stuck to something upright or high, %d to the floor; blast %.2f to %.2f s later\n", walls, floors, quickest, slowest); CHECK(walls >= 5 && floors >= 5, "%d and %d", walls, floors);
}
// Thrown at somebody: it rides along, wherever he runs.
static void to_people() {
    for (const E type : {E::Looter, E::Assault, E::Riot, E::Heavy, E::Dog, E::Juggernaut}) for (u64 seed = 1; seed <= 3; seed++) {
        Match m(70 + seed); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = m.foe(type, SPOT + vec3{0, 0, -7}, PI); if (!e) { CHECK(false, "he came"); continue; } const u16 id = e->id; const f32 had = e->hp + e->armor; const vec3 at = e->pos + vec3{0, edef(type).height * .55f, 0}, from = type == E::Dog ? at + vec3{0, .9f, 0} : hand(s), to = at - from; const f32 fly = length(to) / 20.f; const int i = sim_throw(s, ProjKind::Frag, from, to / fly + vec3{0, .5f * GRAVITY * fly, 0}, 0, 3.4f, blast_damage(s, Boom::Frag)); if (i < 0) continue; Projectile& q = s.projectiles[i]; const u16 qi = q.id;
        int t = 0, on = 0; f32 off = 0, way = 0; vec3 was = e->pos; const SimEvent* b = nullptr; bool alive = true; while (t < 60 * 5 && !b) { s.wave.timer = 1e6f; s.players[0].health = PLAYER_HP; m.tick(); t++; const Enemy* x = enemy_by_id(s, id); if (q.id == qi && q.stuck && q.stuck_to >= 0 && x) { CHECK(q.stuck_to == enemy_index(s, *x), "it sticks to him"); on++; way += dist_xz(x->pos, was); off = std::max(off, dist_xz(q.body.pos, x->pos)); } if (x) was = x->pos; b = boom(m); if (!b) alive = x && x->alive(); }
        CHECK(on > 30 && b, "%s: it hangs on him for %d ticks", edef(type).name, on); CHECK(off < edef(type).radius + .75f, "%s: never more than %.2f m from him while he runs %.1f m", edef(type).name, off, way); const Enemy* x = enemy_by_id(s, id); const bool dead = !x || !x->alive(); if (alive && type != E::Juggernaut && type != E::Riot && type != E::Heavy) CHECK(dead, "%s does not survive it", edef(type).name); if (type == E::Juggernaut || type == E::Heavy) CHECK(dead || had - x->hp - x->armor > 150, "%s loses %.0f", edef(type).name, x ? had - x->hp - x->armor : 0);
    }
    // shot while it hangs on him: it falls with him and goes off on the floor. And when he is gone altogether it falls down, too.
    for (const bool gone : {false, true}) { Match m(90); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Enemy* e = m.foe(E::Assault, SPOT + vec3{0, 0, -7}, PI); if (!e) return; const int k = enemy_index(s, *e); const vec3 at = e->pos + vec3{0, 1.2f, 0}, from = hand(s), to = at - from; const f32 fly = length(to) / 20.f; const int i = sim_throw(s, ProjKind::Frag, from, to / fly + vec3{0, .5f * GRAVITY * fly, 0}, 0, 3.4f, 260); if (i < 0) return; Projectile& q = s.projectiles[i]; int t = 0; while (t++ < 60 && !q.stuck) m.tick(); CHECK(q.stuck && q.stuck_to == k, "it hangs on him");
      if (gone) s.enemies[k] = Enemy{}; else sim_hurt_enemy(s, *e, 5000, HIT_BODY, at, {0, 0, -1}, 0, WeaponId::PriceCheck, 0); const SimEvent* b = nullptr; for (t = 0; t < 60 * 4 && !b; t++) { m.tick(); b = boom(m); } CHECK(b && b->pos.y < .55f, "%s: it goes off %.2f m over the floor", gone ? "he is gone" : "he is dead", b ? b->pos.y : -1.f); }
}
// ---- smoke ----
static int cloud(const Sim& s) { for (int i = 0; i < (int)std::size(s.smokes); i++) if (s.smokes[i].radius > 0 && !s.smokes[i].gas) return i; return -1; }
static void smoke() {
    Match m(120); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); Player& p = s.players[0]; CHECK(p.smokes == 1, "everybody starts with one: %d", p.smokes); const vec3 look = p.look(); (void)look;
    m.press(0, BTN_SMOKE); m.run(1.f); CHECK(p.act == Act::ThrowSmoke && p.smokes == 1, "he holds the can as long as he holds the key"); m.cmd[0].down &= ~(u32)BTN_SMOKE; int t = 0; while (t++ < 60 && p.smokes) m.tick(); CHECK(!p.smokes && t < 30, "then he throws it, after %d ticks", t); int can = -1; for (int i = 0; i < MAX_PROJECTILES; i++) if (s.projectiles[i].kind == ProjKind::SmokeCan) can = i; CHECK(can >= 0, "it flies");
    t = 0; while (t++ < 200 && cloud(s) < 0) m.tick(); CHECK(cloud(s) >= 0 && std::fabs(t / 60.f - SMOKE_FUSE_S) < .15f, "it opens after %.2f s", t / 60.f); if (cloud(s) < 0) return; m.run(1.5f); const vec3 c = s.smokes[cloud(s)].pos; const f32 far = dist_xz(c, SPOT); std::printf("the cloud opens %.1f m ahead, %.1f m wide\n", far, 2 * s.smokes[cloud(s)].radius); CHECK(far > 6 && far < 22, "%.1f m ahead", far);
    const vec3 n = normalize(flat(c - SPOT)), a = vec3{c.x, 1.5f, c.z} - n * 5.5f, b = vec3{c.x, 1.5f, c.z} + n * 5.5f; const bool open = !s.world.blocked(a, b, COL_BLOCKS_SIGHT); if (open) CHECK(!sim_sight(s, a, b), "nobody looks through it"); m.run(16.f); if (open) CHECK(sim_sight(s, a, b), "and after 16 s it is gone"); s.players[0].health = PLAYER_HP;
    m.tap(0, BTN_SMOKE); bool no = false; for (int i = 0; i < 10; i++) { for (const SimEvent& e : m.last) no |= e.type == Ev::Denied && e.b == (i16)Deny::Empty; m.tick(); } CHECK(no && p.act != Act::ThrowSmoke, "he has none left");
}
// Behind a cloud one is hit much less. The dogs do not care.
static void hides() {
    f32 lost[2] = {}; int bites = 0; for (const bool on : {false, true}) for (u64 seed = 1; seed <= 6; seed++) { Match m(200 + seed); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); for (int k = 0; k < 4; k++) if (Enemy* e = m.foe(E::Assault, SPOT + vec3{k * 1.5f - 2.25f, 0, -13}, PI)) (void)e; if (on) for (int k = 0; k < 3; k++) s.smokes[k] = {SPOT + vec3{k * 4.f - 4.f, .6f, -5.5f}, 2.f, 16.f, 4.2f, false};
        for (int i = 0; i < 60 * 6; i++) { s.wave.timer = 1e6f; m.tick(); lost[on] += PLAYER_HP - s.players[0].health; s.players[0].health = PLAYER_HP; } }
    std::printf("four soldiers take %.0f health in six seconds, with smoke in between %.0f\n", lost[0] / 6, lost[1] / 6); CHECK(lost[0] > 60 && lost[1] < lost[0] * .5f, "smoke helps: %.0f instead of %.0f", lost[1] / 6, lost[0] / 6);
    Match m(230); quiet(m); Sim& s = m.s; m.put(0, SPOT, NORTH); m.foe(E::Dog, SPOT + vec3{0, 0, -13}, PI); for (int k = 0; k < 3; k++) s.smokes[k] = {SPOT + vec3{k * 4.f - 4.f, .6f, -5.5f}, 2.f, 16.f, 4.2f, false}; for (int i = 0; i < 60 * 9; i++) { s.wave.timer = 1e6f; m.tick(); if (s.players[0].health < PLAYER_HP - 1) bites++; s.players[0].health = PLAYER_HP; } CHECK(bites > 0, "a dog finds him all the same");
}
int main() { log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); to_things(); to_people(); smoke(); hides(); return finish("grenades and smoke"); }
