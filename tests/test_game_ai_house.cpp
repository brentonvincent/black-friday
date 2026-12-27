// Enemies in a house with several floors: they come up the stairs to a player on the gallery, down to one below, find one who hides on the third floor, bite and hit only on their own floor, and nobody stands about.
//   test_game_ai_house
#include "test_game_sim_kit.h"
#include "test_game_house.h"
#include "game/ai.h"
static House& house() { static House h; return h; }
struct Fight : Match {
    f32 hurt = 0, first = -1, t = 0; std::map<int, vec3> seen; std::map<int, f32> still; f32 most_still = 0; std::string who_still;
    explicit Fight(u64 seed) : Match(seed, 1, house().m) { strict = false; empty_fight(s); for (Enemy& e : s.enemies) e = Enemy{}; s.wave.number = 8; }
    Player& p() { return s.players[0]; }
    void at(vec3 pos, f32 yaw = 0) { put(0, pos, yaw); }
    void add(EnemyType type, vec3 pos) { Enemy* e = foe(type, s.nav->nearest(pos, edef(type).radius)); if (!e) std::printf("no room for %s\n", edef(type).name); }
    int upstairs(f32 y) const { int n = 0; for (const Enemy& e : s.enemies) n += e.hostile() && std::fabs(e.pos.y - y) < 1; return n; }
    void step() {
        Player& q = p(); q.spawn_protect = 0; tick(); t += TICK;
        for (const SimEvent& e : last) if (e.type == Ev::PlayerHurt && e.a == 0) { hurt += e.f; if (first < 0) first = t; }
        q.health = PLAYER_HP; q.bleed = 0;                  // he does not die of it
        for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& e = s.enemies[i]; e.hostile()) {
            CHECK(finite(e.pos) && e.pos.y > -.2f && e.pos.y < 8.5f && std::fabs(e.pos.x) < 20 && std::fabs(e.pos.z) < 20, "%s at %.1f %.1f %.1f", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z);
            if (!seen.count(e.id) || dist(seen[e.id], e.pos) > .6f || e.state == EState::Fire || e.state == EState::Aim || e.state == EState::Reload || e.state == EState::Cover || e.state == EState::Melee || e.state == EState::Leap || s.ai->minds[i].sees) { seen[e.id] = e.pos; still[e.id] = 0; }
            else if ((still[e.id] += TICK) > most_still) { most_still = still[e.id]; char b[120]; std::snprintf(b, sizeof b, "%s at %.1f %.1f %.1f state %d", edef(e.type).name, e.pos.x, e.pos.y, e.pos.z, (int)e.state); who_still = b; }
        }
    }
    template <class F> f32 till(F&& done, f32 limit) { const f32 t0 = t; while (t - t0 < limit) { if (done()) return t - t0; step(); } return -1; }
};
int main() {
    using E = EnemyType; const vec3 high{-14, UP, 5}, low{5, 0, 10}, top{-18.5f, UP2, -18};
    // One of each kind, from the ground to a player on the gallery and the other way round.
    for (const E k : {E::Looter, E::Assault, E::Specialist, E::Riot, E::Heavy, E::Juggernaut, E::Dog, E::Paratrooper, E::RoboDog, E::Drone}) for (const bool down : {false, true}) {
        f32 sum = 0, worst = 0; int lost = 0; f32 stood = 0; std::string who; for (int seed = 1; seed <= 4; seed++) {
            Fight m((u64)seed); m.at(down ? low : high); m.add(k, down ? vec3{-15, UP, -5.f + (f32)seed} : vec3{15, 0, -2.f + 3.f * (f32)seed}); const f32 r = m.till([&] { return m.hurt > 0; }, 60); if (r < 0) lost++; else { sum += r; worst = std::max(worst, r); } if (m.most_still > stood) { stood = m.most_still; who = m.who_still; }
        }
        std::printf("%-14s %s: hurts him after %.1f s on average, %.1f at worst; stood still for %.1f s at most (%s)\n", edef(k).name, down ? "down" : "up  ", sum / std::max(1, 4 - lost), worst, stood, who.c_str()); CHECK(!lost, "%s %s: %d of 4 never get to him", edef(k).name, down ? "down" : "up", lost); CHECK(stood < 6, "%s stood still for %.1f s", who.c_str(), stood);
    }
    // Our own drone and our robot dog stay with their owner: up to the gallery, on to the third floor, down again.
    for (const E k : {E::Drone, E::RoboDog}) for (int seed = 1; seed <= 3; seed++) {
        Fight m((u64)seed); m.at(low); Enemy* a = ai_spawn_ally(m.s, k, m.s.nav->nearest({8, 0, 12}, .4f), 0, WeaponId::None); CHECK(a, "no room for ours"); if (!a) continue; const int id = a->id; auto near = [&] { for (const Enemy& e : m.s.enemies) if (e.id == id && e.alive()) return dist_xz(e.pos, m.p().body.pos) < 4.5f && std::fabs(e.pos.y - m.p().body.pos.y) < 3.3f && e.pos.y > m.p().body.pos.y - .5f; return false; };
        std::printf("our %s, seed %d:", edef(k).name, seed); for (const vec3 q : {high, top, vec3{15, UP, -14}, low}) { m.at(q); m.till([] { return false; }, 1.f); const f32 r = m.till(near, 25); std::printf(" %.1f s", r); CHECK(r >= 0, "our %s does not follow to %.0f %.0f %.0f", edef(k).name, q.x, q.y, q.z); } std::puts("");
    }
    // Teeth do not reach through the floor: a dog right below him does him no harm until it has come up the stairs.
    for (int seed = 1; seed <= 4; seed++) { Fight m((u64)seed); m.at(high); m.add(E::Dog, {high.x, 0, high.z}); bool through = false; m.till([&] { for (const Enemy& e : m.s.enemies) if (e.hostile() && e.pos.y < UP - 1.2f && m.hurt > 0) through = true; return m.hurt > 0 || through; }, 40); CHECK(m.hurt > 0 && !through, "seed %d: bitten through the floor %d, hurt %.0f", seed, through, m.hurt); }
    // A whole crowd against somebody on the gallery: they use both staircases or at least do not jam on one.
    for (int seed = 1; seed <= 3; seed++) {
        Fight m((u64)seed); m.at(high); for (int i = 0; i < 12; i++) m.add(i % 4 == 3 ? E::Dog : i % 4 == 2 ? E::Riot : i % 2 ? E::Assault : E::Looter, {-4.f + 2.f * (f32)(i % 6), 0, 14.f - 3.f * (f32)(i / 6)});
        int most = 0; const f32 up4 = m.till([&] { most = std::max(most, m.upstairs(UP)); return most >= 4; }, 60); m.till([&] { most = std::max(most, m.upstairs(UP)); return false; }, 20); std::printf("crowd %d: four of twelve are up after %.1f s, at most %d at once, %.0f damage in all, stood still for %.1f s at most (%s)\n", seed, up4, most, m.hurt, m.most_still, m.who_still.c_str()); CHECK(up4 > 0 && m.hurt > 100, "the crowd stays below"); CHECK(m.most_still < 9, "%s stood still for %.1f s", m.who_still.c_str(), m.most_still);
    }
    // He hides on the third floor, and nobody knows it. Those who search look upstairs, too.
    for (int seed = 1; seed <= 4; seed++) { Fight m((u64)seed); m.at(top); for (int i = 0; i < 4; i++) m.add(i % 2 ? E::Assault : E::Looter, {14.f - (f32)i, 0, 14}); const f32 f = m.till([&] { return m.hurt > 0; }, 150); std::printf("hidden on the third floor, seed %d: found after %.0f s, stood still for %.1f s at most (%s)\n", seed, f, m.most_still, m.who_still.c_str()); CHECK(f > 0, "seed %d: never found", seed); }
    // The gallery that only a ladder leads to: nobody gets up there, but they shoot at whoever shows himself, and nobody bites or hits him from below.
    for (int seed = 1; seed <= 3; seed++) { Fight m((u64)seed); m.at({15, UP, 12}); for (int i = 0; i < 6; i++) m.add(i % 3 == 2 ? E::Dog : i % 2 ? E::Assault : E::Riot, {2.f + (f32)i, 0, 4}); m.till([] { return false; }, 40); std::printf("on the gallery with the ladder, seed %d: %.0f damage in 40 s, %d up there, stood still for %.1f s at most (%s)\n", seed, m.hurt, m.upstairs(UP), m.most_still, m.who_still.c_str()); CHECK(m.upstairs(UP) == 0 && m.hurt > 20, "seed %d", seed); }
    std::printf("house %s (%d checks)\n", g_fail ? "FAILED" : "ok", g_checks); return g_fail != 0;
}
