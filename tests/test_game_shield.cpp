// The riot shield a player takes from the floor: F takes it, crouching raises it, and raised it stops what comes from the front. On the back it covers him from behind. With both kinds of crouch key, and with real soldiers who shoot at him.
//   test_game_shield
#include "test_game_sim_kit.h"
#include "test_game_house.h"
static House& house() { static House h; return h; }
struct Shield : Match {
    int blocks = 0, breaks = 0, hurts = 0;
    explicit Shield(int players = 1) : Match(7, players, house().m) { strict = false; empty_fight(s); for (Enemy& e : s.enemies) e = Enemy{}; }
    Player& p(int i = 0) { return s.players[i]; }
    void step() { tick(); for (const SimEvent& e : last) { blocks += e.type == Ev::ShieldBlock && e.a == 0; breaks += e.type == Ev::ShieldBreak && e.a == 0; hurts += e.type == Ev::PlayerHurt && e.a == 0; } }
    void go(f32 seconds) { for (int i = (int)std::lround(seconds / TICK); i > 0; i--) step(); }
    void bare() { Player& q = p(); q.spawn_protect = 0; q.plates = 0; q.plate_hp = 0; q.health = PLAYER_HP; blocks = breaks = hurts = 0; }
};
int main() {
    const vec3 here{0, 0, 6}, north = forward_of(0);
    { // From the floor into the hand, and up: with a tap on the key, with a second tap down again, and up as long as it is held.
      Shield m; m.put(0, here, 0, -40 * DEG); m.go(.3f); sim_drop_pickup(m.s, PickupKind::Shield, here + north * 1.f, (int)SHIELD_HP); m.go(.6f); std::string text; const int use = sim_use_target(m.s, 0, &text); CHECK(use >= USE_PICKUP && use < USE_PICKUP + MAX_PICKUPS, "nothing to take: %d '%s'", use, text.c_str());
      m.cmd[0].down |= BTN_USE; m.cmd[0].pressed |= BTN_USE; m.go(TAKE_GUN_S + .3f); m.cmd[0].down = 0; CHECK(m.p().shield > SHIELD_HP - 1, "he does not get it: %.0f", m.p().shield); CHECK(!shield_up(m.p()), "it is up although he stands");
      m.cmd[0].down = BTN_CROUCH; m.press(0, BTN_CROUCH); m.go(.4f); CHECK(shield_up(m.p()), "crouching does not raise it"); m.go(1.5f); CHECK(shield_up(m.p()), "it does not stay up"); m.cmd[0].down = 0; m.go(.5f); CHECK(!shield_up(m.p()), "it does not go down when he stands up"); }
    { // What it takes, by direction. Raised: everything within 60 degrees of where he looks. On the back: everything from behind.
      for (const bool up : {true, false}) for (int a = 0; a < 360; a += 15) {
          Shield m; m.put(0, here, 0); m.go(.2f); m.bare(); m.p().shield = SHIELD_HP; if (up) { m.cmd[0].down = BTN_CROUCH; m.press(0, BTN_CROUCH); } m.go(.4f); m.bare(); const vec3 from = m.p().body.pos + forward_of((f32)a * DEG) * 8.f + vec3{0, 1.4f, 0}; sim_hurt_player(m.s, 0, 30, from, 5); const f32 k = std::cos((f32)a * DEG); const bool stops = up ? k > .5f + 1e-3f : k < -.7f - 1e-3f, edge = std::fabs(k - (up ? .5f : -.7f)) < .02f; if (edge) continue;
          CHECK((m.p().health >= PLAYER_HP - .01f) == stops && (m.p().shield < SHIELD_HP) == stops, "%s, shot from %d degrees: health %.0f, shield %.0f", up ? "raised" : "on the back", a, m.p().health, m.p().shield);
      } }
    { // It holds 400 damage, then it breaks, and only what is too much for it gets through.
      Shield m; m.put(0, here, 0); m.go(.2f); m.p().shield = SHIELD_HP; m.cmd[0].down = BTN_CROUCH; m.press(0, BTN_CROUCH); m.go(.4f); m.bare(); int n = 0; while (m.p().shield > 0 && n < 99) { sim_hurt_player(m.s, 0, 30, here + north * 8.f, 5); n++; m.step(); } m.go(.1f);
      CHECK(n == 14 && m.breaks == 1 && m.blocks == 14 && std::fabs(m.p().health - (PLAYER_HP - 20)) < 1.f, "%d hits of 30, broke %d times, %.0f health left", n, m.breaks, m.p().health); sim_hurt_player(m.s, 0, 30, here + north * 8.f, 5); CHECK(m.p().health < PLAYER_HP - 45, "a broken shield still helps"); }
    { // Real soldiers eight meters in front of him, for eight seconds: standing they hurt him, behind the shield they do not.
      f32 lost[2] = {}, taken = 0; int shots = 0; for (int seed = 0; seed < 8; seed++) for (const bool up : {false, true}) {
          Shield m; m.s.rng = Rng((u64)(seed * 7 + 3)); m.put(0, {0, 0, 9}, 0); m.go(.2f); m.p().shield = up ? SHIELD_HP : 0; if (up) { m.cmd[0].down = BTN_CROUCH; m.press(0, BTN_CROUCH); } m.go(.3f); m.bare(); m.foe(EnemyType::Assault, {(f32)(seed % 3 - 1) * .8f, 0, 1.f}, PI); f32 low = PLAYER_HP; for (int i = 0; i < (int)(8 / TICK); i++) { const f32 was = m.p().health, had = m.p().shield; m.step(); lost[up] += std::max(0.f, was - m.p().health); if (up) taken += std::max(0.f, had - m.p().shield); low = std::min(low, m.p().health); if (m.p().health < 50) m.p().health = PLAYER_HP; } shots += m.blocks;
      }
      std::printf("eight soldiers for 8 s each: standing he loses %.0f health, behind the shield %.0f, the shield took %.0f in %d hits\n", lost[0], lost[1], taken, shots); CHECK(lost[0] > 150 && lost[1] < lost[0] * .1f && shots > 8, "standing %.0f, behind the shield %.0f, %d hits on it", lost[0], lost[1], shots); }
    std::printf("shield %s (%d checks)\n", g_fail ? "FAILED" : "ok", g_checks); return g_fail != 0;
}
