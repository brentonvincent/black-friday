// What the tests of the enemies share: people of three skills who play whole shifts, and a meter that watches what the enemies do to them.
#pragma once
#include "test_game_sim_kit.h"
#include "game/ai.h"
#include "asset/assets.h"
#include <set>
#include <sys/wait.h>
#include <unistd.h>

// clumsy: turns slowly, sees late, a quarter of the shots hit, keeps the pistol of the first day until wave 4. average: half of them hit, buys what everybody buys. good: quick and steady.
enum Skill { CLUMSY, AVERAGE, GOOD };
inline const char* SKILL[] = {"clumsy", "average", "good"};
struct Person {
    TestBot bot; Skill skill = AVERAGE; f32 slip_y = 0, slip_p = 0, finger = 0, sight = 0; int seen = -1; Rng r{5}; int shots = 0, hits = 0, found = 0; bool down = false, floor = false;      // floor: fights his way back up with the pistol instead of being given a Second Wind
    f32 gauss() { return (r.f01() + r.f01() + r.f01() + r.f01() - 2.f) * 1.73f; }
    void play(Match& m, int me) {
        static const f32 HAND[] = {.42f, .75f, 1.15f}, SLIP[] = {.044f, .017f, .008f}, FINGER[] = {.30f, .17f, .12f}; bot.skill = HAND[skill]; bot.human = true; if (shots + hits == 0 && finger == 0) r = Rng(900 + me * 7 + skill);
        Player& p = m.s.players[me]; const f32 y = p.yaw, t = p.pitch; p.yaw = wrap_pi(y - slip_y); p.pitch = t - slip_p;                                                       // he believes that he aims well
        const int hidden = skill == CLUMSY && m.s.wave.number < 4 ? std::max(0, p.money - 1450) : 0; p.money -= hidden; bot.think(m, me, TICK); p.money += hidden; p.yaw = y; p.pitch = t;
        if (int left = 0; true) { for (const WeaponSlot& g : p.weapons) left += g.mag + g.reserve; if (!left && p.stance != Stance::Downed) { for (WeaponSlot& g : p.weapons) if (g.id != WeaponId::None) { g.reserve = (u16)std::min(weapon_reserve_max(g), wdef(g.id).mag * 3); found++; break; } p.loadout_seq++; } }      // a person would pick up a gun from the floor now
        if (down && p.stance != Stance::Downed && p.alive()) { p.health = PLAYER_HP; player_sync_life(p); } down = p.stance == Stance::Downed; if (down && !floor) p.second_wind = true;      // gets up by himself and starts afresh, so that later waves are measured, too; the table counts how often
        const f32 k = std::sqrt(2.f * TICK / .30f); slip_y += -slip_y * TICK / .30f + SLIP[skill] * k * gauss(); slip_p += -slip_p * TICK / .30f + SLIP[skill] * .8f * k * gauss();
        PlayerCmd& c = m.cmd[me]; c.yaw = wrap_pi(c.yaw + slip_y); c.pitch = clampf(c.pitch + slip_p, -1.4f, 1.4f); finger -= TICK; if (wdef(p.held().id).mode != FireMode::Auto && (c.pressed & BTN_FIRE)) { if (finger > 0) { c.pressed &= ~(u32)BTN_FIRE; c.down &= ~(u32)BTN_FIRE; } else finger = FINGER[skill]; }
    }
    void count(const Match& m, int me) { std::set<int> once; for (const SimEvent& e : m.last) { shots += e.type == Ev::PlayerShot && e.a == me; if ((e.type == Ev::BloodHit || e.type == Ev::ArmorHit || e.type == Ev::ShieldHit) && (int)e.c == me && once.insert(e.a).second) hits++; } }
};

// Watches every tick from outside, as a player would, and keeps the numbers of every wave. What a player does to himself with a grenade is not counted (own, foul: the last one who hurt him was an enemy).
struct Meter {
    struct Wave { f32 seconds = 0, hurt = 0, first = 0, air = 0; int downs = 0, shooters = 0, foes = 0, alive = 0; } wave[41];
    struct Track { vec3 at, rest; f32 still = 0, waits = 0, raised = 0, born = 0, inside = -1, seen = -1, shot = -1, neck = 0; bool out = true; int door = -1; EnemyType type; EState was = EState::None; bool fired = false; std::string past; };
    std::map<int, Track> track; std::map<int, f32> last_shot[SIM_PLAYERS]; int used[MAX_DOORS] = {}, entered = 0, ropes = 0, shots = 0, landed = 0; f32 began = 0, worst_still = 0, least_raise = 9, least_react = 9, way_in = 0, longest_in = 0, worst_wait = 0; f64 ai_ms = 0; int kicks = 0, company = 0; bool foul[SIM_PLAYERS] = {}; f32 own = 0, neck = 0; int over_back = 0; std::string stuck_at, wait_at, raise_at, neck_at; std::map<int, int> range_shots; int by_type[(int)EnemyType::COUNT] = {}, in_type[(int)EnemyType::COUNT] = {}; std::vector<f32> react; f32 upstairs = 0; int up_shots = 0, up_hits = 0; std::set<int> up_who[(int)EnemyType::COUNT];      // who fights from the second level of the store
    void after(const Match& m) {
        const Sim& s = m.s; const f32 now = (f32)s.time; const int n = std::clamp(s.wave.number, 0, 40); Wave& w = wave[n];
        for (const SimEvent& e : m.last) {
            if (e.type == Ev::WaveStart) began = now; else if (e.type == Ev::WaveClear) { Wave& done = wave[std::clamp((int)e.a, 0, 40)]; done.seconds = now - began; } else if (e.type == Ev::PlayerDown) w.downs += foul[std::clamp((int)e.a, 0, SIM_PLAYERS - 1)];
            else if (e.type == Ev::PlayerHurt) { foul[std::clamp((int)e.a, 0, SIM_PLAYERS - 1)] = e.b >= 0; if (e.b < 0) { own += e.f; continue; } w.hurt += e.f; if (Track* q = find(e.b)) { up_hits += !q->out && !is_vehicle(q->type) && q->type != EnemyType::Drone && q->at.y > 2.f; by_type[(int)q->type]++; landed++; if (is_vehicle(q->type)) w.air += e.f; } if (!w.first) w.first = now - began; }
            else if (e.type == Ev::EnemyShot && e.a >= 0) for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& q = s.enemies[i]; q.id == (u16)e.a && q.hostile()) { const int who = s.ai->minds[i].foe >= 0 || is_vehicle(q.type) ? -1 : s.ai->minds[i].who;      /* helicopters and tanks come on top of the men */ if (who >= 0) last_shot[who][q.id] = now; shots++; in_type[(int)q.type]++; up_shots += ai::human(q.type) && q.rope_y <= 0 && q.pos.y > 2.f && !outdoors(s, q.pos); if (Track* k = find(q.id); k && k->shot < 0) { k->shot = now; if (k->seen >= 0 && q.type != EnemyType::Marksman) { react.push_back(now - k->seen); least_react = std::min(least_react, now - k->seen); } } if (who >= 0) range_shots[(int)(dist(s.players[who].body.pos, q.pos) / 5)]++; }
        }
        for (auto& l : last_shot) { int at_once = 0; for (auto it = l.begin(); it != l.end();) { const Enemy* q = enemy_by_id(s, (u16)it->first); if (now - it->second > .5f || !q || !q->hostile()) it = l.erase(it); else { at_once++; ++it; } } w.shooters = std::max(w.shooters, at_once); }
        w.alive = std::max(w.alive, s.wave.alive);
        for (int i = 0; i < MAX_ENEMIES; i++) {
            const Enemy& e = s.enemies[i]; if (!e.hostile()) continue;
            const auto [it, fresh] = track.try_emplace(e.id); Track& t = it->second; const ai::Mind& a = s.ai->minds[i]; const bool out = outdoors(s, e.pos); if (fresh) { t.at = t.rest = e.pos; t.born = now; t.type = e.type; ropes += e.rope_y > 0; t.out = out && e.rope_y <= 0; }
            if (!is_machine(e.type) && e.rope_y <= 0 && e.pos.y > 2.f && !out) { upstairs += TICK; up_who[(int)e.type].insert(e.id); }
            if (is_vehicle(e.type)) continue;      // it hangs in the air or stands in the lot, that is its work
            // A place where he wants to get away from: walking for seconds without getting anywhere. Waiting behind a comrade counts, too.
            if ((e.state != EState::Move && a.hold_t <= 0) || dist_xz(t.at, e.pos) > .5f || lame(e) /* he only drags himself along */) { t.at = e.pos; t.still = 0; } else if (std::getenv("BF_WATCH") && (int)(t.still * 60 + .5f) == 180) { t.still += TICK; std::printf("  %s %d stands still at %.2f %.2f %.2f yaw %.2f (the first player at %.2f %.2f %.2f), job %d step %d state %d goal %.1f %.1f who %d sees %d path %zu leg %zu jam %.1f free %.1f\n", edef(e.type).name, e.id, e.pos.x, e.pos.y, e.pos.z, e.yaw, m.s.players[0].body.pos.x, m.s.players[0].body.pos.y, m.s.players[0].body.pos.z, (int)a.job, (int)a.step, (int)e.state, a.goal.x, a.goal.z, a.who, a.sees, a.path.size(), a.leg, a.jam_t, a.free_t); for (size_t k = 0; k < a.path.size() && k < 6; k++) std::printf("      way %.1f %.1f\n", a.path[k].x, a.path[k].z); for (const Enemy& q : s.enemies) if (q.active() && q.id != e.id && (dist_xz(q.pos, e.pos) < (is_vehicle(q.type) ? 12.f : 3.f))) std::printf("      near: %s %d at %.2f %.2f yaw %.2f state %d speed %.1f\n", edef(q.type).name, q.id, q.pos.x, q.pos.z, q.yaw, (int)q.state, length(q.vel)); for (const Cart& q : s.carts) if (q.active && dist_xz(q.body.pos, e.pos) < 3) std::printf("      near: a cart at %.2f %.2f\n", q.body.pos.x, q.body.pos.z); for (const Player& q : s.players) if (q.active) std::printf("      player at %.1f %.1f %.1f, look_at %.1f %.1f %.1f known %.1f %.1f %.1f open %d vel %.2f %.2f %.2f high %.1f aisle %.1f goal_t %.1f outdoors %d\n", q.body.pos.x, q.body.pos.y, q.body.pos.z, a.look_at.x, a.look_at.y, a.look_at.z, a.known.x, a.known.y, a.known.z, a.open, e.vel.x, e.vel.y, e.vel.z, a.high, a.aisle_t, a.goal_t, outdoors(s, e.pos)); } else if ((t.still += TICK) > worst_still) { worst_still = t.still; stuck_at = strf("%s %d at %.1f %.1f %.1f in wave %d, job %d", edef(e.type).name, e.id, e.pos.x, e.pos.y, e.pos.z, n, (int)a.job); }
            if (dist_xz(t.rest, e.pos) > 1.5f || a.sees || e.state == EState::Fire || e.type == EnemyType::Marksman) { t.rest = e.pos; t.waits = 0; } else if ((t.waits += TICK) > worst_wait) { worst_wait = t.waits; wait_at = strf("%s %d at %.1f %.1f in wave %d, job %d state %d", edef(e.type).name, e.id, e.pos.x, e.pos.z, n, (int)a.job, (int)e.state); }
            // The head sits on a neck: only so far to one side, and to the other side past the front, never over his back.
            if (ai::human(e.type)) { const f32 at = wrap_pi(e.aim_yaw - e.yaw); if (std::fabs(at) > neck) { neck = std::fabs(at); neck_at = strf("%s %d in wave %d, job %d state %d", edef(e.type).name, e.id, n, (int)a.job, (int)e.state); } over_back += at * t.neck < 0 && std::fabs(at - t.neck) > PI; t.neck = at; }
            if (e.state != t.was) { t.past += strf(" %d@%.2f/%.2f", (int)e.state, now, a.raise); if (t.past.size() > 160) t.past.erase(0, t.past.size() - 160); }      // what he did last, for the messages: state @ time / how far up his gun is
            if (e.state == EState::Aim) t.raised += TICK; else if (e.state == EState::Fire) { if (!t.fired && t.raised < least_raise) { least_raise = t.raised; raise_at = strf("%s %d in wave %d, job %d%s", edef(e.type).name, e.id, n, (int)a.job, t.past.c_str()); } t.fired = true; } else t.raised = 0;
            if (e.state == EState::Melee && t.was != EState::Melee && a.job == ai::Job::Kick) { kicks++; bool with = false; for (int k = 0; k < MAX_ENEMIES; k++) with |= k != i && s.enemies[k].hostile() && s.ai->minds[k].job == ai::Job::Stack && s.ai->minds[k].door == a.door && dist_xz(s.enemies[k].pos, e.pos) < 4.f; company += with; }
            t.was = e.state; if (a.sees && t.seen < 0) t.seen = now;
            if (e.rope_y <= 0 && !pv(s).doorway.empty()) { const NavGrid& g = *s.nav; const int x = (int)std::floor((e.pos.x - g.origin.x) / g.cell), z = (int)std::floor((e.pos.z - g.origin.z) / g.cell), d = x < 0 || z < 0 || x >= g.w || z >= g.h ? 0 : pv(s).doorway[(size_t)(z * g.w + x)]; if (d) t.door = d - 1; if (t.out && !out && t.door >= 0) { t.out = false; t.inside = now - t.born; used[t.door]++; entered++; way_in += t.inside; longest_in = std::max(longest_in, t.inside); } }
        }
    }
    Track* find(int id) { const auto it = track.find(id); return it == track.end() ? nullptr : &it->second; }
};

// Several matches at the same time, each in its own process; every one hands back a plain struct.
template <class R, class F> std::vector<R> side_by_side(int jobs, int width, F&& play) {
    std::vector<R> out((size_t)jobs); std::vector<std::array<int, 3>> run; int next = 0; std::fflush(stdout);
    while (next < jobs || !run.empty()) {
        while (next < jobs && (int)run.size() < width) {
            int p[2]; if (pipe(p)) std::exit(1);
            const pid_t c = fork(); if (c < 0) std::exit(1);
            if (c == 0) { close(p[0]); g_fail = g_checks = 0; R r = play(next); r.fails = g_fail; r.checks = g_checks; std::fflush(stdout); const char* b = (const char*)&r; size_t left = sizeof r; while (left) { const ssize_t k = write(p[1], b, left); if (k <= 0) _exit(1); b += k; left -= (size_t)k; } _exit(0); }
            close(p[1]); run.push_back({(int)c, p[0], next++});
        }
        const auto [pid, fd, job] = run.front(); run.erase(run.begin()); char* b = (char*)&out[(size_t)job]; size_t got = 0; while (got < sizeof(R)) { const ssize_t k = read(fd, b + got, sizeof(R) - got); if (k <= 0) break; got += (size_t)k; }
        close(fd); int st = 0; waitpid(pid, &st, 0); CHECK(got == sizeof(R) && WIFEXITED(st) && WEXITSTATUS(st) == 0, "match %d broke off", job); if (got == sizeof(R)) { g_fail += out[(size_t)job].fails; g_checks += out[(size_t)job].checks; }
    }
    return out;
}
