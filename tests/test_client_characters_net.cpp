// What a guest sees on a bad line: a fight with scripted players, host and guest joined by the real encrypted link with lost and late packets, and the people of
// the store drawn from the guest's own copy of the game at 144 pictures a second. Nobody may pop or twitch there, compared with the same fight seen by the host.
#include "net/match_kit.h"
#include "client/characters_internal.h"
#include "client/client.h"
#include "test_client_characters_holds.h"
using people::Person;

static constexpr f32 PICTURE = 1 / 144.f;
static constexpr people::Bn J[] = {people::PELVIS, people::HEAD, people::HAND_L, people::HAND_R, people::FOOT_L, people::FOOT_R, people::CALF_L, people::CALF_R};
static const char* const JN[] = {"hips", "head", "left hand", "right hand", "left foot", "right foot", "left knee", "right knee"};
// Follows everybody from picture to picture.
struct Watch {
    struct One { int id = 0; bool near = false; int seen = 0; vec3 at, vel, joint[std::size(J)]; bool down[2] = {}; vec3 foot[2]; quat part[3]; }; One all[MAX_ENEMIES + SIM_PLAYERS];
    u64 pictures = 0, twitches = 0, leaps = 0, steps = 0; f64 slid = 0, slid_worst = 0, ms = 0; f32 worst = 0, leap = 0, turn = 0; const char *what = "", *turned = ""; std::map<int, u64> states; u64 frames = 0, aims = 0; f64 aim_off = 0, shake = 0;
    void look(const Sim& s, const View& v, bool foe, int i) {
        One& o = all[foe ? i : MAX_ENEMIES + i]; const Person* p = people::person_shown(foe, i); const int id = foe ? s.enemies[i].id : 1; if (!p || (foe && !s.enemies[i].alive())) { o = One{}; return; }
        const vec3 at = p->x.pos(), d = at - v.eye; const f32 l = length(d); const bool near = l < 38.f && (l < 3.5f || dot(d, rotate(v.rot, {0, 0, -1})) > l * .3f); const people::Rig& r = *people::rig(); vec3 joint[std::size(J)]; for (size_t k = 0; k < std::size(J); k++) joint[k] = mul_point(p->x, p->model[(size_t)r.b[J[k]]].pos());
        quat part[3]; for (int n = 0; n < 3; n++) part[n] = quat_from_mat(p->x) * quat_from_mat(p->model[(size_t)r.b[n == 0 ? people::PELVIS : n == 1 ? people::CHEST : people::HEAD]]);
        if (o.id == id && near && o.near && ++o.seen > 6) {
            pictures++;
            const vec3 vel = (at - o.at) / PICTURE; if (const f32 jump = dist(at, o.at); jump > .13f) { leaps++; leap = std::max(leap, jump); } if (o.seen > 7) shake += length(vel - o.vel); o.vel = vel;
            for (size_t k = 0; k < std::size(J); k++) if (const f32 jump = dist(joint[k] - at, o.joint[k] - o.at); jump > .15f) { twitches++; if (jump > worst) { worst = jump; what = JN[k]; } if (std::getenv("SHOW")) std::printf("    %s %d: %s %.0f cm, state %d since %.3f\n", foe ? "enemy" : "friend", i, JN[k], jump * 100, foe ? (int)s.enemies[i].state : (int)s.players[i].stance * 100 + (int)s.players[i].act, foe ? s.enemies[i].state_t : s.players[i].act_t); }
            for (int n = 0; n < 3; n++) if (const f32 a = 2 * std::acos(std::min(1.f, std::fabs(dot(part[n], o.part[n])))) / DEG; a > turn) { turn = a; turned = n == 0 ? "hips" : n == 1 ? "chest" : "head"; if (a > 20 && std::getenv("SHOW")) std::printf("    %s %d: %s turns %.0f degrees, state %d since %.3f, looks %.0f %.0f\n", foe ? "enemy" : "friend", i, turned, a, foe ? (int)s.enemies[i].state : (int)s.players[i].stance * 100 + (int)s.players[i].act, foe ? s.enemies[i].state_t : s.players[i].act_t, (foe ? s.enemies[i].aim_yaw : s.players[i].yaw) / DEG, (foe ? s.enemies[i].aim_pitch : s.players[i].pitch) / DEG); }      // nobody flips round, also not when he turns back while running
            for (int f = 0; f < 2; f++) { const vec3 b = joint[f ? 4 : 5]; const bool down = p->leg[f].how == people::Leg::Down && !p->moving; if (down && o.down[f]) { const f32 m = dist_xz(b, o.foot[f]); slid += m; slid_worst = std::max(slid_worst, (f64)m); steps++; } o.down[f] = down; o.foot[f] = b; }      // while he stands: a foot on the floor stays there
            if (foe) { states[(int)s.enemies[i].state]++; if (s.enemies[i].state == EState::Fire && s.enemies[i].type != EnemyType::Riot) { aims++; aim_off += std::acos(sat(dot(normalize(mul_dir(p->gun, {0, 0, -1})), dir_from_yaw_pitch(s.enemies[i].aim_yaw, s.enemies[i].aim_pitch)))) / DEG; } }
        } else if (o.id != id || !near) { o.seen = 0; o.vel = {}; o.down[0] = o.down[1] = false; }
        o.id = id; o.near = near; o.at = at; std::copy(joint, joint + std::size(J), o.joint); std::copy(part, part + 3, o.part);
    }
};
// gun: what both of them carry. legs: every second the nearest man on two legs is hit in the leg, every fourth time it kills him; and the friend carries a riot shield that breaks now and then.
static void fight(Watch& w, const MapData& map, const Wire* line, int wave, f32 seconds, u64 seed, WeaponId gun, bool legs) {
    Party t(map, seed); const bool guest = line != nullptr; Seat& q = t.join(guest ? *line : Wire{"good", 0, .01, .001}); CHECK(t.until([&] { return q.rep.ready() && t.rep.ready(q.slot) && q.me().active; }, 8), "the guest did not arrive"); t.rep.start(t.s);
    Sim& s = t.s; s.wave.phase = Phase::Prep; s.wave.number = wave; s.wave.timer = 3; for (Player& p : s.players) if (p.active) { give_weapon(s, (int)(&p - s.players), WeaponSlot{gun, 1, 0, (u16)wdef(gun).mag, (u16)wdef(gun).reserve}); p.money = 9000; p.frags = 3; loadout_changed(p); }
    characters_reset(); for (Watch::One& o : w.all) o = Watch::One{}; bf::Scene out; View v; f64 time = 0; f32 late = 0; const int me = guest ? q.slot : 0;
    for (int tick = 0; tick < (int)(seconds / TICK); tick++) {
        for (Player& p : s.players) if (p.active && p.can_fight() && p.health < 40) p.health = 80;
        if (tick % 1500 == 1100) { Player& p = s.players[guest ? 0 : 1]; if (p.can_fight()) sim_hurt_player(s, guest ? 0 : 1, 1000, p.body.pos + vec3{1, 0, 0}, -1); }      // now and then the friend goes down
        if (legs && tick % 60 == 30) {
            const vec3 from = s.players[me].body.pos; Enemy* near = nullptr; for (Enemy& e : s.enemies) if (e.alive() && (e.type <= EnemyType::Riot || e.type == EnemyType::Handler) && e.state != EState::Fallen && (!near || dist(e.pos, from) < dist(near->pos, from))) near = &e;
            if (near) sim_hurt_enemy(s, *near, tick % 240 == 30 ? 9999.f : near->hp * .3f, HIT_LEG, near->pos + vec3{0, .4f, 0}, normalize(near->pos - from + vec3{0, .01f, 0}), me, gun, (u8)Hurt::Bullet);
            if (Player& p = s.players[guest ? 0 : 1]; p.shield <= 0 && tick % 600 == 30) p.shield = SHIELD_HP;
        }
        t.step(); const Sim& m = guest ? q.m : t.s; for (const SimEvent& e : guest ? q.last : t.last) characters_event(e, m);
        for (; late < TICK; late += PICTURE) {
            time += PICTURE; v.me = me; v.alpha = sat(late / TICK); const Player& p = m.players[me]; v.eye = p.eye_pos(); v.rot = quat_yaw_pitch_roll(p.yaw, p.pitch, 0); v.fov_y = 1.02f; out.begin(time, PICTURE); const f64 began = cpu_ms(); characters_draw(m, v, out); w.ms += cpu_ms() - began; w.frames++;
            for (int i = 0; i < MAX_ENEMIES; i++) w.look(m, v, true, i);
            for (int i = 0; i < SIM_PLAYERS; i++) if (i != me) w.look(m, v, false, i);
        }
        late -= TICK;
    }
}
// The other one on ladders and stairs, as a guest sees him: hands and feet have to stay on the rungs and on the steps although his place arrives late, in pieces and sometimes not at all.
static void climbs(const char* title, const MapData& map, const Wire* line, u64 seed) {
    Party t(map, seed); const bool guest = line != nullptr; Seat& q = t.join(guest ? *line : Wire{"good", 0, .01, .001}); CHECK(t.until([&] { return q.rep.ready() && t.rep.ready(q.slot) && q.me().active; }, 8), "the guest did not arrive"); t.rep.start(t.s); t.busy = false; Sim& s = t.s; s.wave.phase = Phase::Prep; s.wave.timer = 999;
    characters_reset(); bf::Scene out; View v; v.me = guest ? q.slot : 0; f64 time = 0; f32 late = 0; const int him = guest ? 0 : 1; static const vec3 FLIGHT[][2] = {{{-17.5f, 3.2f, 11.4f}, {0, 0, 1}}, {{-18.3f, 3.2f, -11.95f}, {1, 0, 0}}};      // the edge at the top of two of the stairs, and the way down
    int looks = 0, held = 0, least = 4; f32 deep = 0, high = 0, jump = 0; f64 deep_sum = 0; int steps = 0; const char* where = "";
    for (int round = 0; round < 7; round++) {
        const Ladder& l = s.ladders[(size_t)(round * 2 + 1) % s.ladders.size()]; const vec3 dir = dir_from_yaw_pitch(l.yaw, 0); const bool ladder = round < 4, above = round == 1 || round == 3, slide = round == 3, up = round & 1; const vec3* f = FLIGHT[(round / 2) & 1]; const f32 run = 4.94f; f32 yaw = above ? l.yaw + PI : l.yaw;
        vec3 at = l.foot + (above ? dir * .85f + vec3{0, l.height, 0} : dir * -1.3f); if (!ladder) { at = up ? f[0] + f[1] * (run + 1.3f) - vec3{0, f[0].y, 0} : f[0] - f[1] * .8f; yaw = yaw_from_dir(up ? -f[1] : f[1]); }
        q.had_me = false; Player& p = s.players[him]; p.body.pos = at; p.body.vel = {}; p.stance = Stance::Stand; p.weapons[0].id = WeaponId::AssemblyRequired; p.weapons[1].id = WeaponId::Doorbuster; p.weapons[0].mag = p.weapons[1].mag = 9; loadout_changed(p); if (!guest) { q.m.players[1].body.pos = at; q.m.players[1].body.vel = {}; q.m.players[1].stance = Stance::Stand; }
        f32 since = 0, clock = 0; vec3 was[4]; bool had = false; auto drive = [&](const Player& me, PlayerCmd& c) { c = PlayerCmd{}; const f32 h = me.body.pos.y - l.foot.y; c.yaw = yaw; c.move_y = clock > .3f ? 1.f : 0.f; if (!ladder) { const vec3 d = me.body.pos - at; const f32 gone = std::fabs(d.x * f[1].x + d.z * f[1].z); if (gone > run + 2.f) c.move_y = 0; if (round > 5) c.down |= BTN_SPRINT; return; } if (above && clock > .85f) c.yaw = l.yaw; c.pitch = above ? -.8f : .3f; if (slide && me.stance == Stance::Climb) c.down |= BTN_CROUCH; if (above && h < .1f) c.move_y = 0; };
        t.script = [&](Party& x) { if (guest) drive(x.s.players[0], x.cmd); else x.cmd = Party::still(x.cmd); }; q.script = [&](Seat& x) { if (!guest) drive(x.me(), x.cmd); else x.cmd = Party::still(x.cmd); };
        for (int tick = 0; tick < 240; tick++) {
            clock += TICK; t.step(); const Sim& m = guest ? q.m : t.s; for (const SimEvent& e : guest ? q.last : t.last) characters_event(e, m); const Player& o = m.players[him]; v.eye = o.body.pos + vec3{2.2f, 1.6f, 2.2f}; v.rot = quat_yaw(PI * .25f); v.fov_y = 1.02f;
            for (; late < TICK; late += PICTURE) {
                time += PICTURE; v.alpha = sat(late / TICK); out.begin(time, PICTURE); characters_draw(m, v, out); const Person* x = people::person_shown(false, him); if (!x || clock < 1.0f) { had = false; continue; }
                static constexpr people::Bn LIMB[4] = {people::HAND_R, people::HAND_L, people::FOOT_R, people::FOOT_L}; vec3 now[4]; for (int k = 0; k < 4; k++) now[k] = holds::place(*x, LIMB[k]) - holds::place(*x, people::PELVIS); if (had) for (int k = 0; k < 4; k++) if (const f32 d = dist(now[k], was[k]); d > jump) { jump = d; where = !ladder ? "stairs" : slide ? "sliding" : above ? "ladder, down" : "ladder, up"; } std::copy(now, now + 4, was); had = true;
                const f32 h = o.body.pos.y - l.foot.y; since = x->climbs ? since + PICTURE : 0; if (ladder) { if (since > .45f && h < l.height - 1.1f && h > .15f) { const holds::Grip g = holds::grip(*x, l); looks++; held += g.on; least = std::min(least, g.on); } } else if (o.body.pos.y > .05f && o.body.pos.y < f[0].y - .05f) { f32 a = 0, b = 0; holds::stand(*x, m.world, a, b); deep = std::max(deep, a); high = std::max(high, b); deep_sum += a; steps++; }
            }
            late -= TICK;
        }
    }
    const f64 mean = looks ? (f64)held / looks : 0; std::printf("  %-33s on ladders %.1f of four hands and feet have hold, at least %d (%d pictures); on stairs a standing foot is %.1f mm in the step on average, %.0f mm at worst, at most %.0f mm above it (%d pictures); hands and feet move %.0f cm between two pictures at most (%s)\n", title, mean, least, looks, steps ? deep_sum / steps * 1000 : 0, deep * 1000, high * 1000, steps, jump * 100, where);
    CHECK(looks > 50 && steps > 250, "%s: %d pictures on a ladder, %d on stairs", title, looks, steps); CHECK(mean > 2.4, "%s: only %.1f of four hands and feet have hold of the ladder", title, mean); CHECK(steps == 0 || deep_sum / steps < .006, "%s: a standing foot is %.1f mm in the step on average", title, deep_sum / steps * 1000); CHECK(deep < .19f && high < .19f, "%s: a foot is %.0f mm in a step, %.0f mm above it", title, deep * 1000, high * 1000); CHECK(jump < .22f, "%s: a hand or a foot moves %.0f cm between two pictures (%s)", title, jump * 100, where);
}
struct Result { f64 twitches, leaps, shake; };
static Result seen(const MapData& map, const char* title, const Wire* line, f32 seconds, const std::vector<u64>& seeds, const std::vector<WeaponId>& guns = {WeaponId::AssemblyRequired}, bool legs = false) {
    Watch w; for (size_t i = 0; i < std::max(seeds.size(), guns.size()); i++) fight(w, map, line, 9, seconds, seeds[i % seeds.size()], guns[i % guns.size()], legs);
    const f64 minutes = std::max(1. / 60, (f64)w.pictures * PICTURE / 60); Result r{(f64)w.twitches / minutes, (f64)w.leaps / minutes, w.shake / (f64)std::max<u64>(1, w.pictures)};
    std::printf("  %-33s %4.1f minutes of people in view: hands, feet, knees or head jump more than 15 cm between two pictures %.1f times a minute (%.0f cm at worst%s%s), somebody leaps %.1f times a minute (%.0f cm), his speed changes by %.3f m/s from picture to picture, a standing foot moves %.2f mm (%.0f at worst), the %s turn%s %.0f degrees between two pictures at most, the gun is %.2f degrees off, %.2f ms a picture\n", title, minutes, r.twitches, w.worst * 100, *w.what ? ", " : "", w.what, r.leaps, w.leap * 100, r.shake, w.slid / (f64)std::max<u64>(1, w.steps) * 1000, w.slid_worst * 1000, *w.turned ? w.turned : "hips", !std::strcmp(w.turned, "hips") ? "" : "s", w.turn, w.aim_off / (f64)std::max<u64>(1, w.aims), w.ms / (f64)std::max<u64>(1, w.frames));
    CHECK(w.pictures > 2000, "%s: hardly anybody was in view", title); CHECK(w.worst < .30f && r.twitches < 2, "%s: %s jumps %.0f cm, %.1f jumps a minute", title, w.what, w.worst * 100, r.twitches); CHECK(w.turn < 25, "%s: the %s of somebody flip %.0f degrees between two pictures", title, w.turned, w.turn); CHECK(w.slid_worst < .03, "%s: a standing foot slides %.0f mm", title, w.slid_worst * 1000); CHECK(w.aim_off / (f64)std::max<u64>(1, w.aims) < 1.5, "%s: guns point %.1f degrees beside", title, w.aim_off / (f64)std::max<u64>(1, w.aims)); if (legs) { const f64 falls = (f64)w.states[(int)EState::Fallen] * PICTURE; std::printf("    %.0f seconds of men on the floor with a hit in the leg among them\n", falls); CHECK(falls > 5, "%s: only %.1f s of men who were hit in the leg", title, falls); } return r;
}

int main(int argc, char** argv) {
    const char* d = std::getenv("BF_DATA"); if (!vfs_init(d ? d : BF_DEV_DATA_DIR, std::getenv("BF_PAK"))) { std::puts("no data folder"); return 1; } log_set_level(LogLevel::Warn); if (!people::rig()) { std::puts("no person"); return 1; }
    std::vector<u64> seeds; for (int i = 2; i < argc; i++) seeds.push_back((u64)std::atoi(argv[i])); if (seeds.empty()) seeds = {11, 21, 28}; const f32 seconds = argc > 1 ? (f32)std::atof(argv[1]) : 45; std::puts("fights at 144 pictures a second, seen by the host and by a guest (arguments: seconds, seeds):");
    static const Wire GOOD{"good", .005, .015, .002}, BAD{"bad", .05, .04, .10}, AWFUL{"awful", .12, .08, .16};
    const Result host = seen(arena(), "the host", nullptr, seconds, seeds), good = seen(arena(), "a guest on a good line", &GOOD, seconds, seeds), bad = seen(arena(), "a guest, 100 ms jitter, 5 % lost", &BAD, seconds, seeds), awful = seen(arena(), "a guest, 160 ms jitter, 12 % lost", &AWFUL, seconds, seeds);
    const std::vector<WeaponId> newer = {WeaponId::Clearance, WeaponId::FreeDelivery, WeaponId::TwoForOne, WeaponId::ThreeForTwo, WeaponId::SpecialOrder, WeaponId::Stampede, WeaponId::SpinCycle}; seen(arena(), "the same line, newer guns, leg hits", &BAD, seconds * .45f, seeds, newer, true);
    CHECK(good.leaps < host.leaps + 1 && bad.leaps < host.leaps + 2 && awful.leaps < host.leaps + 6, "people leap: host %.2f, good line %.2f, bad line %.2f, awful line %.2f times a minute", host.leaps, good.leaps, bad.leaps, awful.leaps); CHECK(bad.shake < host.shake * 2.5 + .05, "shaky: host %.3f, bad line %.3f", host.shake, bad.shake);
    static MapData store; if (map_load("store", store)) { std::puts("the other one on the ladders and stairs of the store:"); climbs("the host sees the guest", store, nullptr, 5); climbs("a guest on a good line", store, &GOOD, 6); climbs("a guest, 100 ms jitter, 5 % lost", store, &BAD, 7); climbs("a guest, 160 ms jitter, 12 % lost", store, &AWFUL, 8); }
    if (g_fail) { std::printf("test_client_characters_net: %d of %d checks FAILED\n", g_fail, g_checks); return 1; } std::printf("test_client_characters_net ok (%d checks)\n", g_checks); return 0;
}
