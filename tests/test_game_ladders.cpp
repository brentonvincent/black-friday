// Ladders: up and down with W and S, out over the edge above, jump off, slide down, two people on one, hit while climbing, and a minute of nonsense on the keys.
//   test_game_ladders
#include "test_game_sim_kit.h"
#include "test_game_house.h"
static House& house() { static House h; return h; }
static const f32 EAST_ = -PI * .5f, WEST_ = PI * .5f;
struct Climb : Match {
    f32 low = 1e9f, high = -1e9f, fastest = 0; int rungs = 0;
    explicit Climb(int players = 1) : Match(7, players, house().m) { strict = false; empty_fight(s); for (Enemy& e : s.enemies) e = Enemy{}; }
    Player& p(int i = 0) { return s.players[i]; }
    void go(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) step(); }
    void step() { const f32 y = p().body.pos.y; tick(); for (const SimEvent& e : last) rungs += e.type == Ev::Footstep && e.a == 0 && p().stance == Stance::Climb; low = std::min(low, p().body.pos.y); high = std::max(high, p().body.pos.y); if (p().stance == Stance::Climb) fastest = std::max(fastest, std::fabs(p().body.pos.y - y) / TICK); }
    template <class F> f32 till(F&& done, f32 limit) { f32 t = 0; for (; t < limit; t += TICK) { if (done()) return t; step(); } return done() ? t : -1; }
    void at(vec3 pos, f32 yaw, f32 pitch = 0, int i = 0) { cmd[i] = {}; put(i, pos, yaw, pitch); low = 1e9f; high = -1e9f; fastest = 0; rungs = 0; }
};
int main() {
    const vec3 foot{11.93f, 0, 12};
    { Climb m; CHECK(m.s.ladders.size() == 2, "%zu ladders", m.s.ladders.size()); if (m.s.ladders.size() != 2) return 1;
      // Up: he walks at it with W and keeps it down.
      m.at({10.2f, 0, 12.1f}, EAST_); m.cmd[0].move_y = 1; const f32 on = m.till([&] { return m.p().stance == Stance::Climb; }, 2), up = m.till([&] { return m.p().stance == Stance::Stand && m.p().body.grounded && m.p().body.pos.y > UP - .05f; }, 5);
      std::printf("up %.1f m: on it after %.2f s, above after %.2f s more, %d rungs heard, stands at %.2f %.2f %.2f\n", UP, on, up, m.rungs, m.p().body.pos.x, m.p().body.pos.y, m.p().body.pos.z);
      CHECK(on > 0 && on < .6f && up > .8f && up < 2.4f && m.p().body.pos.x > 12.1f && std::fabs(m.p().body.pos.z - 12) < .2f && m.rungs >= 5 && m.rungs <= 9, "the way up"); m.go(.4f); CHECK(std::fabs(m.p().body.pos.y - UP) < .02f && m.p().stance == Stance::Stand, "he does not stay up there");
      // Down again, walking out over the edge with W: he looks away from the ladder.
      m.at({12.9f, UP, 12.f}, WEST_); m.cmd[0].move_y = 1; f32 t = m.till([&] { return m.p().stance == Stance::Climb; }, 2); f32 down = m.till([&] { return m.p().stance == Stance::Stand && m.p().body.grounded && m.p().body.pos.y < .05f; }, 5); std::printf("down, looking out: on it after %.2f s, below after %.2f s more\n", t, down); CHECK(t > 0 && t < .6f && down > .9f && down < 2.5f && m.fastest < 6.8f, "the way down %.2f %.2f, fastest %.1f", t, down, m.fastest);
      // The same backwards, with S.
      m.at({12.9f, UP, 11.9f}, EAST_); m.cmd[0].move_y = -1; t = m.till([&] { return m.p().stance == Stance::Climb; }, 2); down = m.till([&] { return m.p().stance == Stance::Stand && m.p().body.grounded && m.p().body.pos.y < .05f; }, 5); CHECK(t > 0 && down > .9f && down < 2.5f, "backwards down %.2f %.2f", t, down); m.go(1); CHECK(m.p().stance == Stance::Stand && m.p().body.pos.y < .01f && m.p().body.pos.x < 11.f, "he goes on backwards");
      // At a run, with and without a drink: nobody shoots past it.
      for (const f32 drink : {0.f, 30.f}) for (const f32 z : {11.75f, 12.f, 12.25f}) { m.at({16.5f, UP, z}, WEST_); m.p().drink_t = drink; m.cmd[0].move_y = 1; m.cmd[0].down = BTN_SPRINT; m.press(0, BTN_SPRINT); t = m.till([&] { return m.p().stance == Stance::Climb; }, 2); down = m.till([&] { return m.p().body.grounded && m.p().body.pos.y < .05f; }, 5); CHECK(t > 0 && down > .6f, "at a run past z %.2f: on %.2f, below %.2f", z, t, down); m.p().drink_t = 0; }
      // Looking down past his feet W leads down, right to the floor, and there he stays.
      m.at({11.4f, 0, 12}, EAST_); m.cmd[0].move_y = 1; m.till([&] { return m.p().body.pos.y > 1.5f; }, 3); CHECK(m.p().stance == Stance::Climb && m.p().body.pos.y > 1.4f, "not on the way up"); m.cmd[0].pitch = -60 * DEG; down = m.till([&] { return m.p().stance == Stance::Stand; }, 4); CHECK(down > .3f && m.p().body.pos.y < .01f, "W and a look down: %.2f", down); 
      // Let go: backwards off the rungs, or out into the way he looks. He is not caught again at once.
      m.at({11.4f, 0, 12}, EAST_); m.cmd[0].move_y = 1; m.till([&] { return m.p().body.pos.y > 1.5f; }, 3); m.cmd[0].move_y = 0; m.tap(0, BTN_JUMP); CHECK(m.p().stance == Stance::Stand, "does not let go"); m.till([&] { return m.p().body.grounded; }, 3); CHECK(m.p().body.pos.y < .02f && m.p().body.pos.x < 10.6f && m.p().body.pos.x > 8.5f, "jumped to %.2f", m.p().body.pos.x);
      m.at({11.4f, 0, 12}, EAST_); m.cmd[0].move_y = 1; m.till([&] { return m.p().body.pos.y > 1.7f; }, 3); m.cmd[0].move_y = 0; m.cmd[0].yaw = WEST_; m.go(.2f); m.tap(0, BTN_JUMP); m.till([&] { return m.p().body.grounded; }, 3); CHECK(m.p().body.pos.x < 9.4f && m.p().body.pos.x > 6.f, "jumped out to %.2f", m.p().body.pos.x);
      // Slide: the crouch key, held, or as a switch. Below he stands, or crouches for as long as the key is still down.
      for (const bool hold : {true, false}) { m.at({13.f, UP, 12}, WEST_); m.cmd[0].move_y = 1; m.till([&] { return m.p().stance == Stance::Climb; }, 2); m.cmd[0].move_y = 0; m.go(.6f); const f32 y = m.p().body.pos.y; CHECK(m.p().stance == Stance::Climb && y > 1.8f, "hangs at %.2f", y); if (hold) m.press(0, BTN_CROUCH); else m.cmd[0].pressed |= BTN_CROUCH; down = m.till([&] { return m.p().stance != Stance::Climb; }, 2); m.cmd[0].down = 0; CHECK(down > .1f && down < .6f, "slides %.2f s from %.2f, now at %.2f, want %d", down, y, m.p().body.pos.y, pv(m.s).local[0].crouch_want); m.go(.5f); CHECK((m.p().stance == Stance::Stand) && m.p().body.pos.y < .01f, "stance %d after the slide", (int)m.p().stance); }
      // No shot from the ladder, and the gun works again above.
      m.at({11.4f, 0, 12}, EAST_); const u16 shots = m.p().shot_seq; m.cmd[0].move_y = 1; m.go(.3f); m.press(0, BTN_FIRE); m.till([&] { return m.p().stance != Stance::Climb; }, 3); CHECK(m.p().shot_seq == shots, "shot from the ladder"); m.cmd[0].down = 0; m.cmd[0].move_y = 0; m.go(.6f); m.press(0, BTN_FIRE); m.go(.2f); m.cmd[0].down = 0; CHECK(m.p().shot_seq != shots, "the gun does not come back above");
      // Past it, along the wall, or with the back to it: nothing happens.
      m.at({11.4f, 0, 9.5f}, PI); m.cmd[0].move_y = 1; for (int i = 0; i < 90; i++) { m.step(); CHECK(m.p().stance == Stance::Stand, "caught while walking past"); } m.at({11.45f, 0, 12}, WEST_); m.cmd[0].move_y = -1; m.go(1); CHECK(m.p().stance == Stance::Stand, "caught with the back to it");
      // Shot off the ladder: he falls and lies below it.
      m.at({11.4f, 0, 12}, EAST_); m.cmd[0].move_y = 1; m.till([&] { return m.p().body.pos.y > 1.7f; }, 3); CHECK(m.p().stance == Stance::Climb, "on it"); m.p().spawn_protect = 0; m.p().plates = 0; m.p().plate_hp = 0; sim_hurt_player(m.s, 0, 1e5f, foot, -1); m.cmd[0].move_y = 0; m.go(1.5f); CHECK((m.p().stance == Stance::Downed || m.p().stance == Stance::Dead) && m.p().body.pos.y < .05f && std::fabs(m.p().body.pos.x - 11.4f) < 1.2f, "lies at %.2f %.2f, stance %d", m.p().body.pos.x, m.p().body.pos.y, (int)m.p().stance);
    }
    { // The second ladder begins on the gallery and ends on the third floor.
      Climb m; m.at({-13.2f, UP, -13}, WEST_); m.cmd[0].move_y = 1; const f32 up = m.till([&] { return m.p().stance == Stance::Stand && m.p().body.pos.y > UP2 - .05f; }, 5); CHECK(up > 1 && up < 3 && m.low > UP - .05f, "to the third floor %.2f", up); m.cmd[0].yaw = EAST_; m.till([&] { return m.p().stance == Stance::Climb; }, 2); const f32 down = m.till([&] { return m.p().stance == Stance::Stand && m.p().body.grounded; }, 4); CHECK(down > .8f && std::fabs(m.p().body.pos.y - UP) < .05f, "back on the gallery %.2f at %.2f", down, m.p().body.pos.y); }
    { // Two on one ladder: the lower one waits, nobody ends inside the other.
      Climb m(2); m.at({11.4f, 0, 12}, EAST_); m.cmd[0].move_y = 1; m.go(1.f); m.cmd[0].move_y = 0; m.at({10.f, 0, 12}, EAST_, 0, 1); m.cmd[1].move_y = 1; f32 least = 9; for (int i = 0; i < 180; i++) { m.step(); if (m.p(1).stance == Stance::Climb) least = std::min(least, m.p(0).body.pos.y - m.p(1).body.pos.y); } CHECK(m.p(0).stance == Stance::Climb && least > 1.5f, "%.2f m between them", least); m.cmd[0].move_y = 1; const f32 t = m.till([&] { return m.p(1).stance == Stance::Stand && m.p(1).body.pos.y > UP - .05f; }, 5); CHECK(t > 0, "the second one never gets up"); }
    { // A minute of nonsense: he is never inside a wall, never hangs in the air, and afterwards everything works.
      for (int seed = 1; seed <= 6; seed++) {
          Climb m; Rng r((u64)seed); m.at({11.2f, 0, 12}, EAST_); int climbs = 0, still = 0; Stance was = Stance::Stand;
          for (int i = 0; i < 60 * 60; i++) {
              PlayerCmd& c = m.cmd[0]; if (i % 7 == 0) { c.move_y = r.chance(.6f) ? 1.f : r.chance(.5f) ? -1.f : 0.f; c.move_x = r.chance(.3f) ? r.range(-1, 1) : 0; if (r.chance(.10f)) c.yaw = r.range(-PI, PI); else if (r.chance(.4f)) { const vec3 to = foot - m.p().body.pos; c.yaw = yaw_from_dir({to.x, 0, to.z}); } if (r.chance(.2f)) c.pitch = r.range(-1.4f, 1.4f); const u32 keys[] = {BTN_JUMP, BTN_CROUCH, BTN_SPRINT, BTN_FIRE, BTN_ADS, BTN_RELOAD, BTN_MELEE, BTN_USE, BTN_WEAPON_1, BTN_WEAPON_2}; for (const u32 k : keys) if (r.chance(.05f)) { c.pressed |= k; c.down |= k; } else if (r.chance(.5f)) c.down &= ~k; }
              const vec3 a = m.p().body.pos; m.step(); const Player& p = m.p(); const vec3 b = p.body.pos; climbs += p.stance == Stance::Climb && was != Stance::Climb; was = p.stance;
              CHECK(finite(b) && b.y > -.1f && b.y < 9 && std::fabs(b.x) < 20 && std::fabs(b.z) < 20 && dist(a, b) < .5f, "seed %d tick %d: from %.2f %.2f %.2f to %.2f %.2f %.2f", seed, i, a.x, a.y, a.z, b.x, b.y, b.z);
              if (p.stance == Stance::Stand && p.body.grounded) CHECK(char_fits(m.s.world, b + vec3{0, .43f, 0}, p.body.radius - .03f, H_STAND - .43f, 0), "seed %d tick %d: in a wall at %.2f %.2f %.2f", seed, i, b.x, b.y, b.z);
              still = p.stance == Stance::Climb && dist(a, b) < 1e-4f && std::fabs(m.cmd[0].move_y) > .5f ? still + 1 : 0; CHECK(still < 90, "seed %d tick %d: hangs at %.2f and does not move", seed, i, b.y);
          }
          CHECK(climbs > 10, "seed %d: only %d times on the ladder", seed, climbs); m.at({11.2f, 0, 12}, EAST_); m.cmd[0].move_y = 1; CHECK(m.till([&] { return m.p().stance == Stance::Stand && m.p().body.pos.y > UP - .05f; }, 5) > 0, "seed %d: the ladder does not work any more", seed);
      } }
    std::printf("ladders %s (%d checks)\n", g_fail ? "FAILED" : "ok", g_checks); return g_fail != 0;
}
