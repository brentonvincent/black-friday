// The people of the store in numbers, without a window or a graphics card: feet that do not slide, guns that point where the shots go, hands on the
// guns, heads where the rules look for them, smooth pictures at any frame rate, bodies, damaged data, and the time all this takes.
// Everything is measured on the finished bones, not on what the code believes. How it looks: test_client_characters_view.
#include "test_client_characters_kit.h"
#include "test_client_characters_holds.h"
#include "asset/assets.h"
#include <map>
#include "game/rules.h"

static constexpr u8 FOOT_OF[2] = {FOOT_R, FOOT_L}, KNEE_OF[2] = {CALF_R, CALF_L};
static mat4 bone(const Person& p, u8 b) { return p.x * p.model[(size_t)rig()->b[b]]; }
static vec3 joint(const Person& p, u8 b) { return bone(p, b).pos(); }
static vec3 sole(const Person& p, int point) { const Rig& r = *rig(); const int f = point >> 1; return mul_point(bone(p, FOOT_OF[f]), point & 1 ? r.ball[f] : r.heel[f]); }     // four points: heel and ball of the right and the left foot
static vec3 ahead(const mat4& m) { return normalize(mul_dir(m, {0, 0, -1})); }
static bool sound(const Person& p) { for (const mat4& m : p.model) for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) if (!std::isfinite(m.m[c][r]) || std::fabs(m.m[c][r]) > 1e4f) return false; for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) if (!std::isfinite(p.x.m[c][r]) || !std::isfinite(p.gun.m[c][r])) return false; return true; }
static f32 off_line(vec3 at, vec3 from, vec3 dir) { const vec3 d = at - from; return length(d - dir * dot(d, dir)); }
static constexpr WeaponId GUNS[] = {WeaponId::StockingStuffer, WeaponId::ImpulseBuy, WeaponId::PriceCheck, WeaponId::ExpressLane, WeaponId::AssemblyRequired, WeaponId::NightShift, WeaponId::Doorbuster, WeaponId::BulkBuy, WeaponId::Layaway, WeaponId::RainCheck, WeaponId::DartBlaster, WeaponId::RayGun};
static vec3 fwd(f32 yaw) { return dir_from_yaw_pitch(yaw, 0); }

// ---- feet ----
struct Walk { const char* name; bool player; EnemyType type; f32 speed, travel; bool crouch, fires; };
static void feet(Stage& st) {
    static const Walk W[] = {
        {"walks", false, EnemyType::Assault, 1.7f, 0, false, false}, {"runs", false, EnemyType::Assault, 4.6f, 0, false, false}, {"runs and shoots", false, EnemyType::Assault, 3.2f, 0, false, true}, {"backward", false, EnemyType::Assault, 1.5f, PI, false, true}, {"to the left", false, EnemyType::Assault, 1.6f, PI * .5f, false, true}, {"to the right", false, EnemyType::Assault, 1.6f, -PI * .5f, false, true}, {"ahead and left", false, EnemyType::Assault, 3.f, PI * .25f, false, true}, {"back and right", false, EnemyType::Assault, 1.8f, -PI * .75f, false, true}, {"crouched", false, EnemyType::Assault, 1.4f, 0, true, false},
        {"Riot behind his shield", false, EnemyType::Riot, 1.5f, 0, false, false}, {"Heavy", false, EnemyType::Heavy, 1.3f, 0, false, true}, {"Juggernaut", false, EnemyType::Juggernaut, 1.2f, 0, false, false}, {"friend", true, EnemyType::Looter, 4.2f, 0, false, false}, {"friend sprints", true, EnemyType::Looter, 6.6f, 0, false, false}, {"friend back", true, EnemyType::Looter, 4.2f, PI, false, false}, {"friend left", true, EnemyType::Looter, 4.2f, PI * .5f, false, false}, {"friend back and left", true, EnemyType::Looter, 4.2f, PI * .7f, false, false}, {"friend crouched", true, EnemyType::Looter, 2.1f, 0, true, false}, {"friend crouched back", true, EnemyType::Looter, 2.1f, PI, true, false}, {"friend aims", true, EnemyType::Looter, 2.6f, .9f, false, true} };
    std::puts("feet: how far a heel or ball slides while it is on the floor (average and worst of all steps), steps a second, deepest point, lowest knee"); f32 all = 0; int count = 0;
    for (const Walk& w : W) for (const f32 fps : {144.f, 40.f}) {
        st.begin(); const vec3 v = fwd(w.travel) * w.speed; if (w.player) { Player& p = st.mate(1, {}, 0, WeaponId::AssemblyRequired); p.stance = w.crouch ? Stance::Crouch : Stance::Stand; p.ads = w.fires; } else st.foe(0, w.type, {}, 0);
        st.script = [&](Stage& s) { if (w.player) Stage::go(s.s.players[1], v); else { Enemy& e = s.s.enemies[0]; Stage::go(e, v); e.flags = (u8)((w.crouch ? EF_CROUCH : 0) | (w.type == EnemyType::Riot ? EF_SHIELD_UP : 0)); if (w.fires) { e.state = EState::Fire; if (s.s.tick % 7 == 0) e.shot_seq++; } } };
        bool on[4] = {}; vec3 from[4]; f32 slid[4] = {}, sum = 0, most = 0, low = 9, knee = 9; int steps = 0, landed = 0; const int warm = (int)(1.5f * fps), total = warm + (int)(5 * fps);
        for (int i = 0; i < total; i++) {
            st.frame(1 / fps); const Person* p = person_shown(!w.player, w.player ? 1 : 0); if (!p) { CHECK(false, "%s is not there", w.name); break; } if (i < warm) continue;
            for (int k = 0; k < 4; k++) { const vec3 at = sole(*p, k); low = std::min(low, at.y); const bool down = at.y < .008f; if (down && !on[k]) { from[k] = at; slid[k] = 0; landed += k & 1; } if (down) slid[k] = std::max(slid[k], dist_xz(at, from[k])); if (!down && on[k]) { sum += slid[k]; most = std::max(most, slid[k]); steps++; } on[k] = down; }
            for (u8 k : KNEE_OF) knee = std::min(knee, joint(*p, k).y);
        }
        const f32 mean = sum / (f32)std::max(1, steps); all += mean; count++; if (fps > 100) std::printf("  %-24s %4.1f m/s  %4.1f mm  %4.1f mm   %.1f   %5.1f mm   %4.1f cm\n", w.name, w.speed, mean * 1000, most * 1000, (f32)landed / 5, low * 1000, knee * 100);
        CHECK(steps >= 8, "%s: only %d steps", w.name, steps); CHECK(mean < .012f && most < .035f, "%s at %.0f pictures a second: feet slide %.1f mm on average, %.1f mm at worst", w.name, fps, mean * 1000, most * 1000); CHECK(low > -.02f, "%s: a foot %.1f mm below the floor", w.name, low * 1000); CHECK(knee > .05f, "%s: a knee %.1f cm above the floor", w.name, knee * 100);
    }
    std::printf("  all together %.1f mm\n", all / (f32)count * 1000);
    // Standing, looking about, turning, and being pushed about by the corrections of the network: a planted foot stays, and when he turns he steps.
    st.begin(); st.foe(0, EnemyType::Assault, {}, 0); st.script = [](Stage& s) { Enemy& e = s.s.enemies[0]; e.state = EState::Aim; e.yaw = e.aim_yaw = s.t < 2 ? 0 : s.t < 6 ? wrap_pi((s.t - 2) * 1.3f) : e.yaw; }; bool on[4] = {}; vec3 from[4]; f32 most = 0; int steps = 0;
    for (int i = 0; i < 9 * 144; i++) { st.frame(1 / 144.f); const Person& p = *person_shown(true, 0); if (i < 72) continue; for (int k = 1; k < 4; k += 2) { const vec3 at = sole(p, k); const bool down = at.y < .008f; if (down && !on[k]) { from[k] = at; steps++; } if (down) most = std::max(most, dist_xz(at, from[k])); on[k] = down; } }
    std::printf("  turns around on the spot: %d steps, a standing foot moves %.1f mm at most\n", steps, most * 1000); CHECK(most < .03f && steps > 6 && steps < 40, "turning on the spot: %d steps, %.1f mm", steps, most * 1000);
}

// ---- turning back ----
// In a fight people change their mind all the time: he runs one way and back again, in every direction and rhythm. His hips may give way for it but not drop, a foot he stands on stays,
// and one in the air flies no faster than a leg can and does not spin.
static void dodges(Stage& st) {
    const Rig& r = *rig(); f32 drop = 0, fast = 0, slip = 0, fly = 0, spin = 0, mean = 0; int cases = 0; const f32 dt = 1 / 144.f;
    for (const bool foe : {false, true}) for (const f32 turn : {0.f, 45.f, 90.f}) for (const f32 speed : {2.6f, 4.2f}) for (const f32 half : {.17f, .30f, .50f, .80f}) {
        st.begin(); const vec3 way = dir_from_yaw_pitch(PI * .5f - turn * DEG, 0); if (foe) st.foe(0, EnemyType::Assault, {}, 0); else st.mate(1, {}, 0, WeaponId::AssemblyRequired);
        st.script = [&](Stage& s) {
            const vec3 want = way * (std::fmod(s.t, half * 2) < half ? speed : -speed), was = foe ? s.s.enemies[0].vel : s.s.players[1].body.vel; vec3 v = want - was; const f32 l = length(v), most = (foe ? 14.f : ACCEL_GROUND) * TICK; if (l > most) v = v * (most / l);
            if (foe) { Enemy& e = s.s.enemies[0]; Stage::go(e, was + v); e.state = EState::Fire; e.aim_yaw = 0; } else Stage::go(s.s.players[1], was + v);
        };
        f32 lo = 9, hi = 0, last = 0, yaw[2] = {}; vec3 at[2], from[2]; bool down[2] = {}; bool have = false;
        for (int i = 0; i < 144 * 5; i++) {
            st.frame(dt); const Person* p = person_shown(foe, foe ? 0 : 1); if (!p) { CHECK(false, "nobody there"); break; } const f32 h = joint(*p, PELVIS).y; if (i < 100) continue; lo = std::min(lo, h); hi = std::max(hi, h); if (have) fast = std::max(fast, std::fabs(h - last) / dt); last = h;
            for (int f = 0; f < 2; f++) { const vec3 a = joint(*p, FOOT_OF[f]) - p->x.pos(), b = mul_point(bone(*p, FOOT_OF[f]), r.ball[f]); const bool d = p->leg[f].how == Leg::Down; if (have) { fly = std::max(fly, dist(a, at[f]) / dt); spin = std::max(spin, std::fabs(wrap_pi(p->leg[f].yaw - yaw[f])) / DEG); if (d && down[f]) slip = std::max(slip, dist_xz(b, from[f])); } at[f] = a; from[f] = b; down[f] = d; yaw[f] = p->leg[f].yaw; }
            have = true;
        }
        drop = std::max(drop, hi - lo); mean += hi - lo; cases++;
    }
    std::printf("running back and forth, %d kinds of it: the hips give way by %.0f cm on average and %.0f cm at most, with %.1f m/s; a foot on the floor slips %.0f mm, one in the air goes by with %.0f m/s and turns %.0f degrees between two pictures, at most\n", cases, mean / (f32)cases * 100, drop * 100, fast, slip * 1000, fly, spin);
    CHECK(drop < .24f && mean / (f32)cases < .13f && fast < 3.5f, "he drops %.0f cm with %.1f m/s", drop * 100, fast); CHECK(slip < .025f, "a foot slips %.0f mm", slip * 1000); CHECK(fly < 22 && spin < 15, "a foot flies with %.0f m/s and spins %.0f degrees a picture", fly, spin);
}

// ---- curbs, pallets, stairs ----
static void uneven() {
    static Stage store; store.open("store");
    auto floor = [&](vec3 at) { const RayHit g = store.map.world.ray({at.x, at.y + .5f, at.z}, {0, -1, 0}, 1.6f, COL_BLOCKS_MOVE); return g.hit ? g.pos.y : at.y; };
    struct Place { const char* n; vec3 at; } const P[] = {{"curb at the entrance", {6, 0, 42.1f}}, {"pallet", {-18, 0, -29.3f}}};
    for (const Place& q : P) for (const f32 speed : {1.7f, 4.4f}) {
        store.begin(); Enemy& e = store.foe(0, EnemyType::Assault, q.at + vec3{0, 0, 3.2f}, 0); e.pos.y = floor(e.pos + vec3{0, .3f, 0}); store.script = [&](Stage& s) { Enemy& m = s.s.enemies[0]; Stage::go(m, {0, 0, -speed}); m.pos.y = floor(m.pos); }; f32 deep = 0, high = 0; int levels = 0; f32 last = 99; bool on[2] = {};
        const int total = (int)(6.4f / speed * 144); for (int i = 0; i < total; i++) { store.frame(1 / 144.f); const Person& p = *person_shown(true, 0); if (i < 40) continue; for (int f = 0; f < 2; f++) { const vec3 a = sole(p, f * 2), b = sole(p, f * 2 + 1); const Leg& l = p.leg[f]; if (l.how != Leg::Down) { on[f] = false; continue; } const f32 under = std::max(floor(a), floor(b)), lowest = std::min(a.y - floor(a), b.y - floor(b)); if (!on[f]) { on[f] = true; if (std::fabs(under - last) > .05f) levels++; last = under; } deep = std::max(deep, -lowest); high = std::max(high, std::min(a.y, b.y) - under); } }
        std::printf("  over the %s at %.1f m/s: a standing foot is %.0f mm in the floor at most and %.0f mm above it at most, %d changes of level\n", q.n, speed, deep * 1000, high * 1000, levels); CHECK(deep < .02f && high < .05f, "%s: %.0f mm deep, %.0f mm high", q.n, deep * 1000, high * 1000); CHECK(levels >= 1, "%s: no change of level", q.n);
    }
}

// On the real stairs, lifted from step to step by the real rules: everybody stands on the steps, nobody's shoe goes through one, nobody hops with the steps, and no knee is folded up or stretched out.
static void stairs() {
    static Stage store; store.open("store"); static OnStairs way; const Rig& r = *rig(); static constexpr u8 LIMBS[4] = {HAND_R, HAND_L, FOOT_R, FOOT_L};
    auto under = [&](vec3 at) { const RayHit g = store.map.world.ray({at.x, at.y + .42f, at.z}, {0, -1, 0}, 1.4f, COL_BLOCKS_MOVE); return g.hit ? g.pos.y : at.y; };
    struct Go { const char* name; bool player; EnemyType type; f32 speed; }; static const Go G[] = {{"soldier", false, EnemyType::Assault, 1.2f}, {"soldier", false, EnemyType::Assault, 1.7f}, {"soldier", false, EnemyType::Assault, 3.f}, {"soldier", false, EnemyType::Assault, 4.6f}, {"Riot", false, EnemyType::Riot, 1.5f}, {"Riot", false, EnemyType::Riot, 2.9f}, {"Heavy", false, EnemyType::Heavy, 1.3f}, {"Heavy", false, EnemyType::Heavy, 2.4f}, {"Juggernaut", false, EnemyType::Juggernaut, 1.2f}, {"Juggernaut", false, EnemyType::Juggernaut, 2.f}, {"friend", true, EnemyType::Looter, 2.2f}, {"friend", true, EnemyType::Looter, 4.2f}, {"friend", true, EnemyType::Looter, 6.f}};
    std::puts("stairs: a standing foot in the step and above it, a foot in the air through a step, a foot on the floor slips (mm, at worst); knee at its narrowest standing and in the air, at its widest (degrees); hips up and down beside the way of the stairs (m/s); steps a second"); int n = 0;
    for (const Go& g : G) for (const bool up : {true, false}) for (const f32 fps : {144.f, 50.f}) {
        const Stairway& f = FLIGHTS[n++ % 8]; store.begin(); const EnemyDef& d = edef(g.type); way.start(f, up, g.player ? .34f : d.radius, g.player ? 1.8f : d.height); const f32 yaw = yaw_from_dir(way.way);
        if (g.player) store.mate(1, way.from, yaw, WeaponId::AssemblyRequired); else store.foe(0, g.type, way.from, yaw);
        store.script = [&](Stage& s) { way.go(s.s.world, g.speed); if (g.player) { Player& p = s.s.players[1]; p.body = way.body; p.step_phase = std::fmod(p.step_phase + g.speed * TICK / (.62f + .19f * g.speed), 2.f); } else { Enemy& e = s.s.enemies[0]; e.pos = way.body.pos; e.vel = way.body.vel; e.state = EState::Move; e.state_t += TICK; } };
        f32 deep = 0, high = 0, cut = 0, slip = 0, stand = 180, air = 180, wide = 0, bob = 0, last = 0, w_deep = 0, w_cut = 0, w_bob = 0; int steps = 0; auto worse = [&](f32& most, f32 x, f32& where) { if (x > most) { most = x; where = way.gone(); } }; bool on[2] = {}, had = false; f32 since[2] = {}; vec3 at[2], was[4]; f32 leap = 0, w_leap = 0; int limb = 0; const f32 dt = 1 / fps, end = way.all - .9f; f32 secs = 0;
        while (way.gone() < end && store.t < 20) {
            store.frame(dt); const Person* p = person_shown(!g.player, g.player ? 1 : 0); if (!p) { CHECK(false, "%s is not there", g.name); break; } const f32 gone = way.gone(); if (gone < (up ? 1.5f : 1.1f) || gone > way.all - (up ? 1.1f : 1.5f)) { had = false; continue; } secs += dt;
            for (int k = 0; k < 2; k++) {
                const Leg& l = p->leg[k]; const mat4 m = bone(*p, FOOT_OF[k]); const vec3 heel = mul_point(m, r.heel[k]), ball = mul_point(m, r.ball[k]); const vec3 hip = joint(*p, k ? THIGH_L : THIGH_R), knee = joint(*p, KNEE_OF[k]); const f32 bent = std::acos(clampf(dot(normalize(hip - knee), normalize(m.pos() - knee)), -1.f, 1.f)) / DEG; wide = std::max(wide, bent);
                if (l.how == Leg::Down) { if (!on[k]) { on[k] = true; steps++; since[k] = 0; at[k] = ball; } since[k] += dt; stand = std::min(stand, bent); slip = std::max(slip, dist_xz(ball, at[k])); if (since[k] > .05f) { const f32 floor = std::max(under(heel), under(ball)); worse(deep, floor - std::min(ball.y, floor > under(heel) + .05f ? 9.f : heel.y), w_deep); high = std::max(high, std::min(heel.y, ball.y) - floor); } }
                else { on[k] = false; air = std::min(air, bent); for (const vec3 q : {heel, ball}) worse(cut, under(q) - q.y, w_cut); }
            }
            vec3 now[4]; for (int k = 0; k < 4; k++) now[k] = joint(*p, LIMBS[k]) - joint(*p, PELVIS); if (had) for (int k = 0; k < 4; k++) if (const f32 d = dist(now[k], was[k]) / dt; d > leap) { leap = d; w_leap = gone; limb = k; } std::copy(now, now + 4, was);
            const f32 h = joint(*p, PELVIS).y; if (had) { const f32 v = (h - last) / dt - (up ? 1.f : -1.f) * g.speed * .19f / .29f; worse(bob, std::fabs(v), w_bob); } last = h; had = true;
        }
        if (fps > 100) std::printf("  %-10s %3.1f m/s %-4s  in %3.0f  above %3.0f  through %3.0f  slips %3.0f   knee %3.0f %3.0f %3.0f   hips %.2f   %.1f   (at %.1f %.1f %.1f of %.1f m)\n", g.name, g.speed, up ? "up" : "down", deep * 1000, high * 1000, cut * 1000, slip * 1000, stand, air, wide, bob, (f32)steps / std::max(.1f, secs), w_deep, w_cut, w_bob, way.all);
        CHECK(deep < .025f && high < (g.speed > 5 ? .06f : .05f), "%s %s the stairs at %.1f m/s: %.0f mm in a step, %.0f mm above it", g.name, up ? "up" : "down", g.speed, deep * 1000, high * 1000); CHECK(cut < (g.speed > 4 ? .070f : .055f), "%s %s the stairs at %.1f m/s: his shoe goes %.0f mm through a step", g.name, up ? "up" : "down", g.speed, cut * 1000);
        CHECK(leap < 14.5f + .9f * g.speed, "%s %s the stairs at %.1f m/s, %.0f pictures a second: a %s goes past his hips with %.1f m/s after %.1f m", g.name, up ? "up" : "down", g.speed, fps, limb < 2 ? "hand" : "foot", leap, w_leap);
        CHECK(slip < .04f, "%s %s the stairs at %.1f m/s: a foot slips %.0f mm", g.name, up ? "up" : "down", g.speed, slip * 1000); CHECK(steps >= 2, "%s: %d steps", g.name, steps); CHECK(bob < 1.4f + .40f * g.speed, "%s %s the stairs at %.1f m/s: his hips go up and down with %.1f m/s", g.name, up ? "up" : "down", g.speed, bob);
    }
}

// ---- kneeling, sliding, going down: nothing sinks into the floor on the way, and helping looks like helping ----
static void whole(Stage& st) {
    f32 worst = 0; const char *who = "", *part = "", *now = "";
    auto deep = [&](const Person& p) { auto low = [&](const char* n, vec3 q, f32 body) { const f32 d = body - q.y; if (d > worst) { worst = d; who = now; part = n; } CHECK(d < .015f, "%s: the %s is %.1f cm in the floor", now, n, d * 100); }; for (int i = 0; i < 4; i++) low(i & 1 ? "ball of the foot" : "heel", sole(p, i), 0); for (const u8 k : KNEE_OF) low("knee", joint(p, k), .055f); };
    struct Do { const char* n; f32 secs, v; std::function<void(Player&, f32)> f; }; static const Do D[] = {
        {"slides", 2.2f, 0, [](Player& p, f32 t) { const f32 u = t - .55f; p.stance = u > 0 && u < .75f ? Stance::Slide : Stance::Stand; Stage::go(p, {0, 0, u < 0 ? -6.6f : u < .75f ? -lerpf(8.4f, 4.f, u / .75f) : -4.2f}); }},
        {"slides and stays crouched", 2.2f, 0, [](Player& p, f32 t) { const f32 u = t - .55f; p.stance = u < 0 ? Stance::Stand : u < .75f ? Stance::Slide : Stance::Crouch; Stage::go(p, {0, 0, u < 0 ? -6.6f : u < .75f ? -lerpf(8.4f, 3.f, u / .75f) : -2.1f}); }},
        {"goes down running", 2.4f, 0, [](Player& p, f32 t) { p.stance = t > .5f ? Stance::Downed : Stance::Stand; Stage::go(p, {0, 0, t < .5f ? -4.2f : -.85f}); }},
        {"goes down crouched", 2.4f, 0, [](Player& p, f32 t) { p.stance = t > .5f ? Stance::Downed : Stance::Crouch; if (t < .5f) Stage::go(p, {0, 0, -2.1f}); }},
        {"goes down and crawls back", 3.4f, 0, [](Player& p, f32 t) { p.stance = t > .3f ? Stance::Downed : Stance::Stand; if (t > .9f) Stage::go(p, {0, 0, .85f}); }}};
    for (const Do& d : D) for (const f32 fps : {144.f, 60.f}) { now = d.n; st.begin(); st.mate(1, {}, 0, WeaponId::AssemblyRequired); st.script = [&](Stage& s) { Player& p = s.s.players[1]; p.body.vel = {}; d.f(p, s.t); }; for (int i = 0; i < (int)(d.secs * fps); i++) { st.frame(1 / fps); deep(*person_shown(false, 1)); } }
    struct Foe { const char* n; EState s; f32 len; EnemyType t; }; for (const Foe& f : {Foe{"kicks the door", EState::Melee, .9f, EnemyType::Assault}, Foe{"staggers", EState::Stagger, .38f, EnemyType::Assault}, Foe{"is knocked down", EState::Knocked, 1.4f, EnemyType::Assault}, Foe{"throws", EState::Throw, 1.f, EnemyType::Specialist}}) {
        now = f.n; st.begin(); st.foe(0, f.t, {}, 0); st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; const f32 u = s.t - .8f; if (u < 0 || u > f.len) Stage::go(e, {0, 0, -3.4f}); else { if (e.state != f.s) e.state_t = 0; else e.state_t += TICK; e.state = f.s; e.vel = {}; e.hit_dir = {0, 0, 1}; } }; for (int i = 0; i < 3 * 144; i++) { st.frame(1 / 144.f); deep(*person_shown(true, 0)); }
    }
    // He runs up, kneels and has both hands on his friend until the three seconds are over; then both stand up. From every side, also when F was pressed two steps away.
    auto helping = [](vec3 run, f32 pitch) { return [run, pitch](Stage& s) { Player &h = s.s.players[1], &d = s.s.players[2]; const f32 u = s.t - .6f; h.pitch = pitch; h.body.vel = d.body.vel = {}; h.reviving = -1; h.act = Act::None; if (u < 0) Stage::go(h, run); else if (u < 3) { h.reviving = 2; h.act = Act::Revive; h.act_len = 3; h.act_t = u; h.revive_t = d.revive_t = u / 3; } else { d.stance = Stance::Stand; h.revive_t = d.revive_t = 0; if (u > 3.4f) Stage::go(h, run * -1.f); } }; };
    f32 far = 0, at_gun = 9, seen = 9, there = 0, back = 0, hangs = 0, barrel = 9, flies = 0, slips = 0; f32 when = 0, flew = 0, aside = 0, dim = 9, stray = 0, belt = 9; int whose = 0, lamps = 0; bool blinds = false; for (int side = 0; side < 6; side++) for (const f32 reach : {1.0f, 2.3f}) {
        const bool one = side & 1; const WeaponId gun = one ? WeaponId::StockingStuffer : WeaponId::AssemblyRequired, his = reach < 2 ? WeaponId::StockingStuffer : WeaponId::Doorbuster; f32 hung[2] = {}; WeaponId had[2] = {};
        now = "helps"; const vec3 from = rotate(quat_yaw((f32)side * 1.05f), {0, 0, reach}), run = normalize(from) * -4.2f; st.begin(); st.mate(1, from + run * -.6f, yaw_from_dir(run), gun); st.mate(2, {}, 2.2f, his).stance = Stance::Downed; const bool lit = side < 3; st.s.players[1].flashlight = lit; const bool eyes = side == 3 && reach > 2; st.v.third_person = !eyes; if (eyes) { st.v.me = 2; st.follow = false; st.v.eye = {0, .55f, 0}; st.v.rot = quat_yaw(yaw_from_dir(from)); }
        st.script = helping(run, std::atan2(.45f - 1.62f, reach));      // he looks at the one he helps
        vec3 last; for (int i = 0; i < 6 * 144; i++) {
            st.frame(1 / 144.f); const Person *h = person_shown(false, 1), *d = person_shown(false, 2); if (!h) continue; deep(*h); if (d && !eyes) deep(*d); const f32 u = st.t - .6f;
            if (const f32 v = dist(h->x.pos(), last) * 144; i > 30) { if (u < 2.9f) there = std::max(there, v); else if (u < 3.4f) { back = std::max(back, v); f32 low = 9; for (int q = 0; q < 4; q++) low = std::min(low, sole(*h, q).y); hangs = std::max(hangs, low); } }
            for (int n = 0; n < (eyes ? 1 : 2); n++) if (const Person* q = n ? d : h) {      // a gun hangs on his back (in his belt), or it is in his right hand. The other one shot with his pistol until his friend came, his big gun hangs on his back
                const WeaponId now_has = st.s.players[1 + n].held().id; const bool small = !wdef(now_has).two_handed; const mat4 body = bone(*q, small ? PELVIS : CHEST), hook = small ? body * rig()->in_belt : slung_gun(*rig(), body, q->muzzle, 0);
                const f32 gap = dist(q->gun.pos(), mul_point(bone(*q, HAND_R), rig()->in_hand[small].t)), off = dist(q->gun.pos(), hook.pos()), up = small ? 0 : dist(hook.pos(), (body * rig()->on_back).pos());
                if (small && off < .02f) for (int k = 0; k <= 8; k++) { const vec3 g = mul_point(hook, q->muzzle * (k / 8.f)), hip = joint(*q, THIGH_R), leg = joint(*q, CALF_R) - hip; belt = std::min(belt, dist(g, hip + leg * sat(dot(g - hip, leg) / dot(leg, leg)))); }
                if (i > 30 && now_has == had[n]) { if (std::min(gap, off) > flies) { flies = std::min(gap, off); flew = u; whose = n; } if (off < .01f) slips = std::max(slips, std::fabs(up - hung[n]) * 144); } hung[n] = up; had[n] = now_has;      // up: how far the floor pushes it up his back while he sits
            }
            if (d && u > 2.9f) { const vec3 a = h->gun.pos(), m = mul_point(h->gun, h->muzzle) - a; for (const u8 b : {HEAD, NECK, CHEST}) { const vec3 q = joint(*d, b) + (b == HEAD ? vec3{0, .09f, 0} : vec3{}) - a; const f32 l = length(q - m * std::clamp(dot(q, m) / dot(m, m), 0.f, 1.f)); if (l < barrel) { barrel = l; when = u; } } }      // his gun, all the way from the grip to the muzzle
            last = h->x.pos(); if (d) { f32 back = 0; for (const Light& l : st.out.lights) if (dist(l.pos, (joint(*h, NECK) + joint(*d, NECK)) * .5f) < .6f) back += l.intensity; if (lit && u > .9f && u < 2.9f) dim = std::min(dim, back); if (!lit || u < 0 || u > 4) stray = std::max(stray, back); }      // the light of his lamp that his friend throws back
            if (u < .85f || u > 2.95f) continue;
            seen = eyes ? std::min(seen, length(vec3{h->x.pos().x, 0, h->x.pos().z})) : seen;
            { vec3 lens, shine{0, -1, 0}; if (characters_lamp(st.s, st.v, 1, lens, &shine)) { lamps++; if (eyes) blinds |= shine.y > -.99f; else if (d) aside = std::max(aside, std::acos(clampf(dot(shine, normalize(joint(*d, NECK) - vec3{0, .06f, 0} - lens)), -1.f, 1.f))); } }
            if (!d || eyes) continue;
            for (const u8 hand : {HAND_L, HAND_R}) { const vec3 q = joint(*h, hand); f32 to = 9; for (const u8 b : {SPINE1, SPINE2, CHEST, NECK, ARM_L, ARM_R}) to = std::min(to, dist(q, joint(*d, b))); if (to > far) far = to; CHECK(to < .34f, "%s hand of the helper is %.0f cm from his friend, %.2f s after he began", hand == HAND_L ? "left" : "right", to * 100, u); }
            at_gun = std::min(at_gun, dist(joint(*h, HAND_L), mul_point(h->gun, gun_of(gun).grip_l)));
        }
    }
    std::printf("the helper goes to his friend with %.1f m/s at most (he comes with 4.2) and back with %.1f m/s, his lower foot is never more than %.1f cm above the floor while he gets up\n", there, back, hangs * 100); CHECK(there < 5.8f && back < 1.9f && hangs < .05f, "%.1f m/s, %.1f m/s, %.1f cm", there, back, hangs * 100);
    std::printf("when he takes his gun again its barrel stays %.0f cm from the head and spine of his friend (nearest %.2f s after he began)\n", barrel * 100, when); CHECK(barrel > .45f, "he pokes his friend with the barrel: %.0f cm at %.2f s", barrel * 100, when);
    std::printf("on the way to the back and to the belt and from there into the hands no gun is more than %.1f cm from the right palm, and the floor pushes it up his back with at most %.2f m/s\n", flies * 100, slips); CHECK(slips < 1.6f, "his gun jumps on his back: %.2f m/s", slips);      // it stands on its muzzle while he gets up, so it slides as fast as his back rises
    std::printf("the pistol in the belt stays at least %.0f cm from the middle of the thigh\n", belt * 100); CHECK(belt > .11f, "the pistol in the belt is %.1f cm from the bone of the thigh: inside the leg", belt * 100);
    std::printf("his lamp shines on his friend's chest, at most %.1f degrees beside it, and not into the eyes of the one he helps\n", aside / DEG); CHECK(lamps > 1000 && aside < 3 * DEG && !blinds, "%d pictures with a lamp, %.0f degrees beside the chest, %s", lamps, aside / DEG, blinds ? "it blinds him" : "");
    CHECK(dim > .15f && stray < .01f, "the light between them: %.2f at least while he helps, %.2f without a lamp or afterwards", dim, stray);
    CHECK(flies < .06f, "the gun of the one who %s flies by itself, %.0f cm from his hand at %.2f s", whose ? "is helped" : "helps", flies * 100, flew);
    f32 past = 0; st.v.third_person = true; for (const f32 fps : {60.f, 30.f, 20.f, 10.f}) {      // he stops in front of his friend and not behind him, also when pictures come slowly
        const vec3 run{0, 0, -4.2f}; st.begin(); st.mate(1, {0, 0, 2.3f + .6f * 4.2f}, 0, WeaponId::AssemblyRequired); st.mate(2, {}, 2.2f, WeaponId::StockingStuffer).stance = Stance::Downed; st.script = helping(run, -.5f); f32 nearest = 9, stays = 9;
        while (st.t < 3.3f) { st.frame(1 / fps); const Person* h = person_shown(false, 1); if (!h) continue; stays = h->x.pos().z; nearest = std::min(nearest, stays); }
        past = std::max(past, stays - nearest);
    }
    std::printf("with 10 to 60 pictures a second he runs %.1f cm past the place where he kneels at most\n", past * 100); CHECK(past < .02f, "%.1f cm past his friend", past * 100);
    CHECK(at_gun > .15f, "the helper's left hand is still at his gun (%.0f cm)", at_gun * 100); CHECK(seen > .95f && seen < 1.2f, "the one on the floor sees his helper %.2f m in front of him", seen);
    std::printf("kneeling, sliding, going down: %.1f cm in the floor at worst (%s, while he %s); the helper's hands at most %.0f cm from the friend's spine or shoulders during the three seconds, his left at least %.0f cm from his gun, %.2f m in front of the eyes of the one he helps\n", std::max(0.f, worst) * 100, part, who, far * 100, at_gun * 100, seen);
}

// ---- guns ----
static void guns(Stage& st) {
    std::puts("guns: angle between barrel and line of fire at the moment of each shot (with the recoil of the one before), how far the muzzle is beside that line, how far the left palm is from the grip"); f32 worst = 0, beside = 0, palm_off = 0; const Rig& r = *rig();
    for (const WeaponId g : GUNS) for (const f32 speed : {0.f, 3.f}) for (const bool low : {false, true}) for (const f32 pitch : {-35.f, 0.f, 35.f}) {
        if (speed > 0 && low) continue;
        st.begin(); st.foe(0, EnemyType::Assault, {}, 0, 0, g); const u32 gap = (u32)std::max(3.f, 3600.f / std::max(1.f, wdef(g).rpm)); f32 angle = 0, side = 0, hand = 0, told = 0; int n = 0; st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; told = e.aim_yaw; if (speed > 0) Stage::go(e, {speed * .7f, 0, -speed * .7f}); e.flags = low ? EF_CROUCH : 0; e.aim_yaw = .5f * std::sin(s.t * 2.2f); e.aim_pitch = pitch * DEG; e.yaw = e.aim_yaw * .5f; e.state = s.t < .4f ? EState::Aim : EState::Fire; if (s.t > .4f && s.s.tick % gap == 0) e.shot_seq++; };
        u16 shots = 0; for (int i = 0; i < 560; i++) {
            st.frame(1 / 144.f); const Person& p = *person_shown(true, 0); const Enemy& e = st.s.enemies[0]; const bool now = e.shot_seq != shots; shots = e.shot_seq; if (i < 72) continue; const Gun& gun = gun_of(g); const bool two = gun.two_handed; const mat4& ref = two ? r.rifle_l : r.pistol_l; const vec3 grip = two ? r.rifle_grip : r.pistol_grip; const vec3 palm = mul_point(bone(p, HAND_L), mul_point(inverse_affine(ref), grip)), at = mul_point(p.gun, gun.grip_l + (gun.bolts ? vec3{} : vec3{0, 0, p.slide * .082f}));
            hand = std::max(hand, dist(palm, at)); if (!now) continue; const vec3 want = dir_from_yaw_pitch(lerpf(told, e.aim_yaw, st.v.alpha), e.aim_pitch), eye = e.pos + vec3{0, edef(e.type).height * (low ? .62f : .91f) - .12f, 0}; angle = std::max(angle, std::acos(sat(dot(ahead(p.gun), want))) / DEG); side = std::max(side, off_line(mul_point(p.gun, p.muzzle), eye, want)); n++;
        }
        worst = std::max(worst, angle); beside = std::max(beside, side); palm_off = std::max(palm_off, hand); const char* name = wdef(g).name;
        CHECK(n > 1, "%s: %d shots", name, n); CHECK(angle < 1.5f, "%s%s, pitch %.0f, %.0f m/s: the barrel is %.2f degrees off", name, low ? " crouched" : "", pitch, speed, angle); CHECK(side < .24f, "%s%s, pitch %.0f, %.0f m/s: the muzzle is %.0f cm beside the line of fire", name, low ? " crouched" : "", pitch, speed, side * 100); CHECK(hand < .035f, "%s%s, pitch %.0f, %.0f m/s: the left hand is %.1f cm from the grip", name, low ? " crouched" : "", pitch, speed, hand * 100);
    }
    std::printf("  11 guns, standing, crouched and running, up and down: %.2f degrees, %.0f cm beside the line, left hand %.1f cm off, at worst\n", worst, beside * 100, palm_off * 100);
    // The left hand while nobody shoots: it carries the gun with him.
    f32 most = 0; for (const WeaponId g : GUNS) { if (!gun_of(g).two_handed) continue; for (const f32 speed : {0.f, 1.7f, 4.6f}) { st.begin(); st.foe(0, EnemyType::Assault, {}, 0, 0, g); st.script = [&](Stage& s) { if (speed > 0) Stage::go(s.s.enemies[0], {0, 0, -speed}); }; for (int i = 0; i < 260; i++) { st.frame(1 / 144.f); if (i < 60) continue; const Person& p = *person_shown(true, 0); most = std::max(most, dist(mul_point(bone(p, HAND_L), mul_point(inverse_affine(r.rifle_l), r.rifle_grip)), mul_point(p.gun, gun_of(g).grip_l))); } } }
    std::printf("  carried, walking and running: left hand %.1f cm off at worst\n", most * 100); CHECK(most < .03f, "carried: the left hand is %.1f cm off", most * 100);
    // The giants wear thick armor: their left elbow stays outside it, whether they stand, walk or fire, and the hand is on the gun all the same.
    f32 out = 9; most = 0; for (const EnemyType g : {EnemyType::Heavy, EnemyType::Juggernaut}) for (const f32 speed : {0.f, .7f, 1.8f}) for (const bool fire : {false, true}) {
        st.begin(); st.foe(0, g, {}, 0); st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; if (speed > 0) Stage::go(e, {0, 0, -speed}); if (fire) { e.state = EState::Fire; if (s.s.tick % 6 == 0) e.shot_seq++; } };
        for (int i = 0; i < 320; i++) { st.frame(1 / 144.f); if (i < 140) continue; const Person& p = *person_shown(true, 0); out = std::min(out, -mul_point(inverse_affine(bone(p, CHEST)), joint(p, FORE_L)).x); most = std::max(most, dist(mul_point(bone(p, HAND_L), mul_point(inverse_affine(r.rifle_l), r.rifle_grip)), mul_point(p.gun, gun_of(st.s.enemies[0].gun).grip_l))); }
    }
    std::printf("  the giants: left elbow at least %.0f cm outside the middle of the chest, left hand %.1f cm off at worst\n", out * 100, most * 100); CHECK(out > .12f, "the giants' left elbow is %.0f cm from the middle of the chest, inside the armor", out * 100); CHECK(most < .035f, "the giants' left hand is %.1f cm off", most * 100);
    // Loading the machine gun: his left hand throws the cover open, brings the box, shuts the cover. Shut before and after, and nothing jumps when he breaks off (at any moment). The crossbow's string is slack from the shot until he has drawn it.
    f32 near = 0, leap = 0, up = 0, ends = 0, stays = 0; for (const bool heavy : {false, true}) for (int cut = 0; cut < 12; cut++) {
        const f32 len = heavy ? 4.6f : wdef(WeaponId::BulkBuy).reload_empty_s, stop = cut ? len * (f32)cut / 12 : 99; st.begin(); if (heavy) st.foe(0, EnemyType::Heavy, {}, 0); else st.mate(1, {}, 0, WeaponId::BulkBuy);
        st.script = [&](Stage& s) { const f32 u = s.t - .5f; const bool on = u >= 0 && u < std::min(len, stop); if (heavy) { Enemy& e = s.s.enemies[0]; e.state = on ? EState::Reload : EState::Aim; e.state_t = on ? u : 9; return; } Player& p = s.s.players[1]; p.act = on ? Act::ReloadEmpty : Act::None; p.act_t = on ? u : 0; p.act_len = on ? len : 0; };
        vec3 was; f32 old = 0; for (int i = 0; i < (int)((len + 1.2f) * 144); i++) {
            st.frame(1 / 144.f); const Person& p = *person_shown(heavy, heavy ? 0 : 1); const f32 u = st.t - .5f; const vec3 hand = joint(p, HAND_L), palm = mul_point(bone(p, HAND_L), mul_point(inverse_affine(r.rifle_l), r.rifle_grip)), edge = mul_point(p.gun, gun_of(WeaponId::BulkBuy).hinge + rotate(quat_axis({1, 0, 0}, COVER_UP * p.lid), COVER_EDGE));
            if (i > 2) leap = std::max(leap, dist(hand, was));
            was = hand; up = std::max(up, p.lid); if (u < 0 || u > std::min(len, stop) + .4f) stays = std::max(stays, p.lid); if (!cut && std::fabs(p.lid - old) > .004f && p.lid > .08f && p.lid < .92f) near = std::max(near, dist(palm, edge)); old = p.lid; ends = p.lid;
        }
    }
    std::printf("  loading the machine gun: left hand at most %.0f cm from the cover while it moves, %.0f cm between two pictures at most, also when he breaks off\n", near * 100, leap * 100); CHECK(up > .98f && ends < .01f && stays < .01f, "the cover opens to %.2f and ends at %.2f, %.2f before and after", up, ends, stays); CHECK(near > 0 && near < .08f, "his hand is %.0f cm from the cover it moves", near * 100); CHECK(leap < .11f, "the left hand jumps %.0f cm", leap * 100);
    st.begin(); st.mate(1, {}, 0, WeaponId::RainCheck); st.script = [](Stage& s) { Player& p = s.s.players[1]; const f32 u = s.t - 1.2f, len = wdef(WeaponId::RainCheck).reload_empty_s; p.shot_seq = s.t > .5f; const bool on = u >= 0 && u < len; p.act = on ? Act::ReloadEmpty : Act::None; p.act_t = on ? u : 0; p.act_len = on ? len : 0; };
    for (int i = 0; i < 4 * 144; i++) { st.frame(1 / 144.f); const f32 lid = person_shown(false, 1)->lid, u = st.t - 1.2f, len = wdef(WeaponId::RainCheck).reload_empty_s; if (st.t < .48f || u > len + .2f) CHECK(lid < .02f, "the crossbow's string is slack (%.2f) although it is drawn, %.1f s", lid, st.t); else if (st.t > .8f && u < len * .6f) CHECK(lid > .95f, "the string of the empty crossbow is %.2f slack at %.1f s", lid, st.t); }
}

// ---- what he sets down ----
// A claymore and a sentry gun: standing he takes a long step for them and sets them down, walking he tosses them ahead; either way they end where the rules let them stand, and he is back at his own place soon.
static void sets_down(Stage& st) {
    std::puts("sets down: how far a claymore and a sentry gun fly out of his hand, and where they end"); thing_is("eq_claymore", 60000); thing_is("eq_sentry", 60001);
    for (const bool gun : {false, true}) for (const f32 v : {0.f, 1.3f, 4.2f}) {
        f32 end = 0, flies = 0, up = 0, away = 0, back = 0, fast = 0; int seen = 0, twice = 0, gone = 0;
        for (const f32 look : {0.f, -.35f, -.75f, -1.1f}) for (const f32 fps : {30.f, 60.f, 144.f}) for (const f32 late : {-.15f, 0.f, .07f}) {
            st.begin(); st.mate(1, {-8, 0, 13.7f}, -90 * DEG, WeaponId::AssemblyRequired).pitch = look; vec3 spot, was, hips, rest; bool had = false; f32 long_ = 0; st.s.placed[0] = Placed{}; st.s.enemies[3] = Enemy{};
            // late: his last movement is seen this much later than the news that the thing stands there, or sooner
            st.script = [&](Stage& s) {
                Player& q = s.s.players[1]; const f32 u = s.t - .5f; const bool on = u >= 0 && u < PLACE_LEN; q.act = on ? gun ? Act::PlaceSentry : Act::Place : Act::None; q.act_t = on ? u : 0; q.act_len = on ? PLACE_LEN : 0; if (v > 0 && s.t > .3f && s.t < 1.3f) Stage::go(q, fwd(-90 * DEG) * v); else q.body.vel = {};
                if (on && u < PLACE_HIT) { f32 yaw; int cart; if (!sim_place_spot(s.s, 1, spot, yaw, cart)) spot = {}; }
                if (u < PLACE_HIT - late) return;
                if (gun) { Enemy& e = s.s.enemies[3]; if (!e.active()) { e = Enemy{}; e.id = 900; e.type = EnemyType::Sentry; e.owner = 1; e.state = EState::Booting; e.pos = spot; } }
                else { Placed& c = s.s.placed[0]; c.active = true; c.owner = 1; c.id = 7; c.pos = spot; c.arm = 1; }
            };
            while (st.t < 2.6f) {
                st.frame(1 / fps); const f32 u = st.t - .5f; const Person& q = *person_shown(false, 1); vec3 apart = bone(q, PELVIS).pos() - st.s.players[1].body.pos; apart.y = 0; if (u < 0) { rest = apart; hips = apart; } else if (v == 0) { fast = std::max(fast, dist(apart, hips) * fps); away = std::max(away, dist(apart, rest)); if (st.t > 2.4f) back = std::max(back, dist(apart, rest)); }
                hips = apart;
                const DrawItem* item = nullptr; for (const DrawItem& i : st.out.draws) if (i.mesh == 60000 + (MeshId)gun) item = &i;
                const bool there = st.s.placed[0].active || st.s.enemies[3].active(); if (!item) { if (had) { if (fps > 31) end = std::max(end, dist(gun ? vec3{was.x, spot.y, was.z} : was, spot)); had = false; } if (u > .1f && u < PLACE_LEN) gone += !there; continue; }
                const vec3 at = item->xform.pos(), fist = mul_point(bone(q, HAND_L), FIST_L); seen++; twice += st.s.placed[0].active || st.s.enemies[3].active(); if (u > .2f && dist(at, fist) > .05f && long_ == 0) { long_ = dist(vec3{at.x, 0, at.z}, vec3{spot.x, 0, spot.z}); flies = std::max(flies, long_); up = std::max(up, at.y); } was = at; had = true;      // without a renderer nobody knows the handle of the sentry gun: in his hand it hangs by its origin
            }
        }
        std::printf("  %-10s at %.1f m/s: it leaves his hand up to %.2f m before its place and %.2f m above the floor, and is last seen %.0f cm from it%s\n", gun ? "sentry gun" : "claymore", v, flies, up, end * 100, v == 0 ? strf("; his hips go %.2f m ahead at up to %.1f m/s and are back within %.0f cm", away, fast, back * 100).c_str() : "");
        CHECK(seen > 200, "seen in %d pictures", seen); CHECK(!twice && !gone, "twice in %d pictures, not at all in %d", twice, gone); CHECK(end < .30f, "last seen %.0f cm from its place", end * 100); CHECK(back < .15f, "%.0f cm away from his own place", back * 100); CHECK(flies < (v > 0 ? 1.35f : .75f), "it flies %.2f m", flies); CHECK(fast < 5.5f, "his hips jump with %.1f m/s", fast);
    }
    // The key stays down for a second: he waits with it in his hand, and neither he nor it moves.
    f32 hand = 0, body = 0, end = 0; for (const bool gun : {false, true}) for (const f32 fps : {30.f, 60.f, 144.f}) {
        st.begin(); st.mate(1, {-8, 0, 13.7f}, -90 * DEG, WeaponId::AssemblyRequired); vec3 spot, was, hips; bool had = false;
        st.script = [&](Stage& s) { Player& q = s.s.players[1]; const f32 u = s.t - .5f, on = u < PLACE_READY ? u : std::max(PLACE_READY, u - 1); q.act = u >= 0 && on < PLACE_LEN ? gun ? Act::PlaceSentry : Act::Place : Act::None; q.act_t = q.act == Act::None ? 0 : on; q.act_len = q.act == Act::None ? 0 : PLACE_LEN; if (q.act != Act::None && on < PLACE_HIT) { f32 yaw; int cart; sim_place_spot(s.s, 1, spot, yaw, cart); } };
        while (st.t < 2.5f) {
            st.frame(1 / fps); const f32 u = st.t - .5f; const Person& q = *person_shown(false, 1); const vec3 fist = mul_point(bone(q, HAND_L), FIST_L), at = bone(q, PELVIS).pos(); if (u > .55f && u < 1.15f && had) { hand = std::max(hand, dist(fist, was) * fps); body = std::max(body, dist(at, hips) * fps); } was = fist; hips = at; had = true;
            if (u > 1 + PLACE_HIT - .05f && u < 1 + PLACE_HIT + .1f) for (const DrawItem& i : st.out.draws) if (i.mesh == 60000 + (MeshId)gun) end = std::max(end, dist(i.xform.pos(), spot));
        }
    }
    std::printf("  with the key held he waits: his hand moves with up to %.2f m/s, his hips with %.2f m/s, and it still ends %.0f cm from its place\n", hand, body, end * 100); CHECK(hand < .25f && body < .15f, "he trembles: hand %.2f m/s, hips %.2f m/s", hand, body); CHECK(end < .05f, "%.0f cm from its place after a wait", end * 100);
    thing_is("eq_claymore", 0); thing_is("eq_sentry", 0);
}
// ---- what he holds is in his hand ----
static void hands(Stage& st) {
    std::puts("hands: how far a held thing is from the middle of his fist, and his hand from the magazine well"); constexpr const char* NAMES[] = {"eq_frag", "eq_frag_live", "eq_smoke", "eq_phone", "eq_medkit", "eq_claymore", "eq_toolbox", "wpn_shotgun_shell", "eq_sentry"}; for (int i = 0; i < 9; i++) thing_is(NAMES[i], 60000 + (MeshId)i);
    // Grenade, phone, medkit, claymore, shotgun shell; an enemy's smoke can and the saboteur's toolbox. from, to: when it has to be in his fist (claymore and sentry gun: until they leave it, sets_down() looks at the rest).
    struct Thing { const char* name; bool foe; Act act; f32 len, from, to; }; constexpr Thing T[] = {{"grenade", false, Act::Throw, .8f, .10f, .40f}, {"phone", false, Act::UseCallin, .95f, .12f, .80f}, {"medkit", false, Act::Medkit, 2, .30f, 1.60f}, {"claymore", false, Act::Place, .9f, .15f, .36f}, {"shotgun shell", false, Act::ShellIn, .55f, .14f, .28f}, {"smoke can", true, Act::None, 1, .20f, .50f}, {"toolbox", true, Act::None, 3, .60f, 3}, {"sentry gun", false, Act::PlaceSentry, PLACE_LEN, .16f, .36f}};
    for (const Thing& h : T) {
        const bool box = h.name[0] == 't'; st.begin(); if (h.foe) st.foe(0, box ? EnemyType::Looter : EnemyType::Specialist, {}, 0).flags = box ? EF_SABOTEUR : 0; else st.mate(1, {}, 0, h.act == Act::ShellIn ? WeaponId::Doorbuster : WeaponId::AssemblyRequired);
        st.script = [&](Stage& s) {
            const f32 u = s.t - .5f; const bool on = u >= 0 && u < h.len; if (box) { Stage::go(s.s.enemies[0], {0, 0, -1.6f}); return; }
            if (h.foe) { Enemy& e = s.s.enemies[0]; e.state = on ? EState::Throw : EState::Idle; e.state_t = on ? u : 9; } else { Player& p = s.s.players[1]; p.act = on ? h.act : Act::None; p.act_t = on ? u : 0; p.act_len = on ? h.len : 0; }
        };
        f32 off = 0, across = 0; int seen = 0; while (st.t < .5f + h.to) {
            st.frame(1 / 144.f); if (st.t < .5f + h.from) continue; const Person& p = *person_shown(h.foe, h.foe ? 0 : 1);
            for (const DrawItem& i : st.out.draws) if (i.mesh >= 60000 && i.mesh < 60009) { seen++; off = std::max(off, dist(i.xform.pos(), mul_point(bone(p, HAND_L), FIST_L)));
            if (box) across = std::max(across, std::fabs(rotate(quat_from_mat(i.xform), vec3{1, 0, 0}).x)); }
        }
        CHECK(seen > 10, "%s: seen in %d pictures", h.name, seen); CHECK(off < .035f, "%s: %.1f cm from his fist", h.name, off * 100); CHECK(across < .25f, "the toolbox hangs across his legs"); std::printf("  %s: at most %.1f cm\n", h.name, off * 100);
    }
    for (const char* n : NAMES) thing_is(n, 0);
    // Every gun has its magazine somewhere else. Wherever that is, his hand is there when it takes the old one (a pistol's falls out by itself) and when the new one sits, and it never leaps.
    f32 worst = 0, leap = 0; int guns = 0; for (const WeaponId g : GUNS) {
        if (wdef(g).cls == WeaponClass::Shotgun) continue;
        Gun& gun = const_cast<Gun&>(gun_of(g)); const Gun as_it_is = gun; const f32 len = wdef(g).reload_empty_s, a = gun.two_handed ? .42f : 9.f, b = gun.two_handed ? 1.52f : 1.08f; guns++;
        for (const vec3 moved : {vec3{}, vec3{.01f, .04f, -.09f}, vec3{-.03f, -.02f, .07f}}) {
            gun.well = as_it_is.well + moved; st.begin(); st.mate(1, {}, 0, g); st.script = [&](Stage& s) { const f32 u = s.t - .5f; const bool on = u >= 0 && u < len; Player& p = s.s.players[1]; p.act = on ? Act::ReloadEmpty : Act::None; p.act_t = on ? u : 0; p.act_len = on ? len : 0; }; vec3 was; f32 before = 0; int n = 0;
            for (bool first = true; st.t < .5f + len; first = false) {
                st.frame(1 / 144.f); const Person& p = *person_shown(false, 1); const vec3 at = (bone(p, PROP_L) * inverse_affine(grip_of(gun, p.dock))).pos(), hand = joint(p, HAND_L);
                if ((before < a && p.act_t >= a) || (before < b && p.act_t >= b)) { const f32 off = dist(at, mul_point(p.gun, gun.well)); worst = std::max(worst, off); n++; CHECK(off < .025f, "%s: his hand is %.1f cm beside the well at %.2f", wdef(g).mesh, off * 100, p.act_t); }
                before = p.act_t; if (!first) { leap = std::max(leap, dist(was, hand)); CHECK(dist(was, hand) < .12f, "%s: his hand jumps %.0f cm at %.2f", wdef(g).mesh, dist(was, hand) * 100, p.act_t); } was = hand;
            }
            CHECK(n == (gun.two_handed ? 2 : 1), "%s: %d moments at the well", wdef(g).mesh, n);
        }
        gun = as_it_is;
    }
    std::printf("  magazines of %d guns, each with its well in three places: his hand at most %.1f cm beside it, and it moves at most %.0f cm between two pictures\n", guns, worst * 100, leap * 100);
}

// ---- the launchers and the five newer guns: a friend holds and loads each of them in its own way ----
static constexpr WeaponId NEWER[] = {WeaponId::Clearance, WeaponId::FreeDelivery, WeaponId::TwoForOne, WeaponId::ThreeForTwo, WeaponId::SpecialOrder, WeaponId::Stampede, WeaponId::SpinCycle,
    WeaponId::RestockingFee, WeaponId::CarryOut, WeaponId::Overstock, WeaponId::OldStock, WeaponId::FinalSale, WeaponId::SelfCheckout, WeaponId::FamilySize, WeaponId::TriplePoints, WeaponId::SeasonalItem, WeaponId::NextDay, WeaponId::Wholesale};
// A lever swings with the whole right hand, a bolt is pulled by its handle: the hand stays with it, the gun stays where it is, and all is shut again at the end.
static void works(Stage& st) {
    f32 far = 0, moves = 0, leap = 0, ends = 0; std::string who; for (const WeaponId g : {WeaponId::Layaway, WeaponId::OldStock, WeaponId::FinalSale, WeaponId::SeasonalItem}) for (const f32 pitch : {-30.f, 0.f, 30.f}) for (const f32 ads : {0.f, 1.f}) {
        const Gun& gun = gun_of(g); const f32 len = .9f * 60 / wdef(g).rpm; f32 most = 0; bool first = true; vec3 was, at, hold; st.begin(); st.mate(1, {}, 0, g).pitch = pitch * DEG; st.script = [&](Stage& s) { Player& p = s.s.players[1]; p.ads = ads; const f32 u = s.t - .8f; const bool on = u >= 0 && u < len; p.act = on ? Act::Cycle : Act::None; p.act_t = on ? u : 0; p.act_len = on ? len : 0; };
        while (st.t < .8f + len + .5f) {
            st.frame(1 / 144.f); const Person& p = *person_shown(false, 1); const vec3 hand = joint(p, HAND_R) - p.x.pos(), gun_at = p.gun.pos() - p.x.pos(); if (st.t < .7f) { was = hand; at = gun_at; continue; }
            if (gun.lever != 0) { const vec3 in = mul_point(inverse_affine(p.gun * mat_trs(gun.hinge, quat_axis({1, 0, 0}, p.slide * gun.lever))), joint(p, HAND_R)); if (first) hold = in; first = false; far = std::max(far, dist(in, hold)); }
            else if (p.slide > .5f) far = std::max(far, dist(mul_point(p.gun, gun.bolt + rotate(quat_axis({0, 0, 1}, p.turn * gun.lifts), gun.handle) + vec3{0, 0, p.slide * gun.draws}), (bone(p, HAND_R) * mat_trs(rig()->in_hand[0].t, rig()->in_hand[0].r)).pos()));
            most = std::max(most, p.slide); ends = p.slide; moves = std::max(moves, dist(gun_at, at)); if (const f32 x = dist(hand, was); x > leap) { leap = x; who = wdef(g).name; } was = hand; at = gun_at;
        }
        CHECK(most > .97f && ends < .01f, "%s: opened to %.2f and ends at %.2f", wdef(g).name, most, ends);
    }
    std::printf("  lever and bolts: his right hand at most %.1f cm from its place on them, %.0f cm between two pictures (%s), the gun %.1f cm\n", far * 100, leap * 100, who.c_str(), moves * 100); CHECK(far < .02f, "his hand is %.1f cm from the handle", far * 100); CHECK(leap < .09f, "his hand jumps %.0f cm (%s)", leap * 100, who.c_str()); CHECK(moves < .02f, "the gun jumps %.1f cm", moves * 100);
}
static vec3 left_palm(const Person& p, const Gun& g) { const Rig& r = *rig(); const Rig::Grasp* own = g.fore == Gun::Bar ? &r.bar : g.fore == Gun::Iron ? &r.iron : nullptr; return mul_point(bone(p, HAND_L), own ? mul_point(inverse_affine(own->hand), own->at) : mul_point(inverse_affine(g.two_handed ? r.rifle_l : r.pistol_l), g.two_handed ? r.rifle_grip : r.pistol_grip)); }      // where the thing is that this hand closes around
static void newer(Stage& st) {
    std::puts("newer guns in a friend's hands: how far his left palm is from the grip, how far the barrel is off when he aims, how far his hands go between two pictures");
    struct How { const char* n; f32 v; Stance stance; f32 ads; bool fires; }; static constexpr How H[] = {{"stands", 0, Stance::Stand, 0, false}, {"walks", 1.9f, Stance::Stand, 0, false}, {"runs", 4.2f, Stance::Stand, 0, false}, {"sprints", 6.6f, Stance::Stand, 0, false}, {"crouches", 0, Stance::Crouch, 0, false}, {"walks crouched", 1.9f, Stance::Crouch, 0, false}, {"aims", 0, Stance::Stand, 1, false}, {"aims and walks", 1.6f, Stance::Stand, 1, false}, {"aims crouched", 0, Stance::Crouch, 1, false}, {"fires", 0, Stance::Stand, 0, true}, {"fires running", 4.2f, Stance::Stand, 0, true}};
    for (const WeaponId g : NEWER) {
        const Gun& gun = gun_of(g); const WeaponDef& d = wdef(g); f32 far = 0, off = 0, leap = 0, low = 9; std::string where, how_off;
        for (const How& h : H) for (const f32 pitch : {-35.f, 0.f, 35.f}) {
            if (g >= WeaponId::RestockingFee && pitch != -35.f) continue;      // these were all right in every way once; the worst one is enough from now on
            st.begin(); st.mate(1, {}, 0, g); const u32 gap = (u32)std::max(1.f, 3600.f / std::max(1.f, d.rpm)); f32 told = 0; st.script = [&](Stage& s) { Player& p = s.s.players[1]; p.stance = h.stance; p.ads = h.ads; p.pitch = pitch * DEG; told = p.yaw; p.yaw = .4f * std::sin(s.t * 1.7f); if (h.v > 0) Stage::go(p, fwd(p.yaw) * h.v); if (h.fires && s.t > .4f && s.s.tick % gap == 0) p.shot_seq++; };
            vec3 was; for (int i = 0; i < 380; i++) {
                st.frame(1 / 144.f); const Person* q = person_shown(false, 1); if (!q) { CHECK(false, "nobody there"); break; } const Person& p = *q; const vec3 palm = left_palm(p, gun), hand = joint(p, HAND_L) - p.x.pos(); CHECK(sound(p), "%s: broken numbers", d.name); if (i < 130) { was = hand; continue; }
                if (gun.two_handed || h.ads > 0 || h.fires) if (const f32 x = dist(palm, mul_point(p.gun, gun.grip_l + (gun.pump ? vec3{0, 0, p.slide * .082f} : vec3{}))); x > far) { far = x; char q[60]; std::snprintf(q, sizeof q, "%s, looks %.0f degrees up", h.n, pitch); where = q; }
                if (h.ads > 0) { const Player& m = st.s.players[1]; if (const f32 x = std::acos(sat(dot(ahead(p.gun), dir_from_yaw_pitch(lerpf(told, m.yaw, st.v.alpha), m.pitch)))) / DEG; x > off) { off = x; how_off = h.n; } }
                leap = std::max(leap, dist(hand, was)); was = hand; low = std::min(low, mul_point(p.gun, p.muzzle).y);
            }
        }
        std::printf("  %-14s left palm %.1f cm off at worst (%s), barrel %.2f degrees off (%s), hand %.0f cm between two pictures, muzzle never lower than %.0f cm\n", d.name, far * 100, where.c_str(), off, how_off.c_str(), leap * 100, low * 100);
        CHECK(far < .035f, "%s: the left hand is %.1f cm from the grip (%s)", d.name, far * 100, where.c_str()); CHECK(off < 1.5f, "%s: the barrel is %.1f degrees off (%s)", d.name, off, how_off.c_str()); CHECK(leap < .09f, "%s: the left hand jumps %.0f cm", d.name, leap * 100); CHECK(low > (gun.spins ? .07f : gun.muzzle.z < -.9f ? .05f : .15f), "%s: the muzzle is %.0f cm above the floor", d.name, low * 100);
    }
    // Loading, also broken off at any moment: his hand is at the well when it takes the old one and when the new one sits, his right hand stays with the gun, and nothing jumps. The barrels of the Two for One drop and are shut again.
    works(st); f32 worst = 0, leap = 0, up = 0, ends = 0, stays = 0, loose = 0, knob = 0; std::string who; for (const WeaponId g : NEWER) {
        if (gun_of(g).lever != 0) continue;      // round by round
        Gun& gun = const_cast<Gun&>(gun_of(g)); const Gun as_it_is = gun; const WeaponDef& d = wdef(g); const f32 len = d.reload_empty_s; const f32 a = gun.two_handed ? .42f : 9.f, b = gun.two_handed ? 1.52f : 1.08f;
        for (int cut = 0; cut < 12; cut++) for (const vec3 moved : {vec3{}, vec3{.01f, .04f, -.09f}}) {
            if (cut && (moved.y > 0 || (g >= WeaponId::RestockingFee && cut % 4 != 1))) continue;
            const f32 stop = cut ? len * (f32)cut / 12 : 99; gun.well = as_it_is.well + moved; st.begin(); st.mate(1, {}, 0, g); st.script = [&](Stage& s) { const f32 u = s.t - .5f; const bool on = u >= 0 && u < std::min(len, stop); Player& p = s.s.players[1]; p.act = on ? Act::ReloadEmpty : Act::None; p.act_t = on ? u : 0; p.act_len = on ? len : 0; p.weapons[0].mag = u < 0 || u > len * MAG_IN_AT ? d.mag : 0; };
            vec3 was; f32 before = 0; int n = 0; for (bool first = true; st.t < .5f + len + .9f; first = false) {
                st.frame(1 / 144.f); const Person& p = *person_shown(false, 1); const f32 u = st.t - .5f; const vec3 hand = joint(p, HAND_L), at = (bone(p, PROP_L) * inverse_affine(grip_of(gun, p.dock))).pos();
                if (!cut && ((before < a && p.act_t >= a) || (before < b && p.act_t >= b))) { const f32 x = dist(at, mul_point(p.gun, gun.well)); worst = std::max(worst, x); n++; CHECK(x < .025f, "%s: his hand is %.1f cm beside the well at %.2f", d.name, x * 100, p.act_t); }
                before = p.act_t; if (!first) if (const f32 x = dist(was, hand); x > leap) { leap = x; char q[80]; std::snprintf(q, sizeof q, "%s at %.2f s of %.1f%s", d.name, u, len, cut ? ", broken off" : ""); who = q; }
                was = hand; if (g == WeaponId::TwoForOne) { up = std::max(up, p.lid); ends = p.lid; if (u < 0 || u > std::min(len, stop) + .4f) stays = std::max(stays, p.lid); }
                const BoneXf& in = rig()->in_hand[gun.two_handed ? 0 : 1]; if (gun.two_handed) loose = std::max(loose, dist(p.gun.pos(), (bone(p, HAND_R) * mat_trs(in.t, in.r)).pos()));
                if (!cut && gun.knob.x != 0 && p.pull > .98f) knob = std::max(knob, dist(mul_point(bone(p, HAND_L), FIST_L), mul_point(p.gun, gun.knob + vec3{0, 0, p.rack * gun.rack})));
            }
            if (!cut) CHECK(n == (gun.two_handed ? 2 : 1), "%s: %d moments at the well", d.name, n);
        }
        gun = as_it_is;
    }
    std::printf("  loading, 12 ways to break it off: his hand at most %.1f cm beside the well, %.1f cm from the bolt he pulls, %.0f cm between two pictures (%s), the gun %.1f cm in his right hand\n", worst * 100, knob * 100, leap * 100, who.c_str(), loose * 100);
    CHECK(leap < .12f, "his hand jumps %.0f cm (%s)", leap * 100, who.c_str()); CHECK(up > .98f && ends < .01f && stays < .01f, "the barrels of the Two for One open to %.2f and end at %.2f, %.2f before and after", up, ends, stays); CHECK(knob > 0 && knob < .04f, "his fist is %.1f cm from the bolt", knob * 100);
}

// ---- the head is where the rules look for it even when they have no picture of him (enemies_unshown; the whole body, with the picture: test_client_hitboxes.cpp) ----
static void heads(Stage& st) {
    struct Case { const char* n; EnemyType t; EState s; u8 flags; f32 v, limit; }; static const Case C[] = {
        {"stands", EnemyType::Assault, EState::Idle, 0, 0, .06f}, {"walks", EnemyType::Assault, EState::Move, 0, 1.7f, .10f}, {"aims", EnemyType::Assault, EState::Aim, 0, 0, .08f}, {"walks and shoots", EnemyType::Assault, EState::Fire, 0, 1.7f, .11f}, {"reloads", EnemyType::Assault, EState::Reload, 0, 0, .11f}, {"in cover", EnemyType::Assault, EState::Cover, 0, 0, .08f}, {"behind something low", EnemyType::Assault, EState::Cover, EF_CROUCH, 0, .06f}, {"aims crouched", EnemyType::Marksman, EState::Aim, EF_CROUCH, 0, .06f}, {"walks crouched", EnemyType::Assault, EState::Move, EF_CROUCH, 1.4f, .12f}, {"Looter aims", EnemyType::Looter, EState::Aim, 0, 0, .08f}, {"Riot behind his shield", EnemyType::Riot, EState::Move, EF_SHIELD_UP, 1.5f, .12f}, {"Riot shoots", EnemyType::Riot, EState::Fire, 0, 0, .11f}, {"Heavy walks and shoots", EnemyType::Heavy, EState::Fire, 0, 1.3f, .10f}, {"Heavy reloads", EnemyType::Heavy, EState::Reload, 0, 0, .10f}, {"Juggernaut walks", EnemyType::Juggernaut, EState::Move, 0, 1.2f, .14f}, {"Juggernaut shoots", EnemyType::Juggernaut, EState::Fire, 0, 0, .14f} };
    f32 all = 0; for (const Case& c : C) {
        st.begin(); st.foe(0, c.t, {}, 0).flags = c.flags; st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; if (c.v > 0) Stage::go(e, {0, 0, -c.v}); e.state = c.s; e.state_t = std::fmod(s.t, 2.4f); if (c.s == EState::Fire && s.s.tick % 8 == 0) e.shot_seq++; }; vec3 sum; int n = 0;
        for (int i = 0; i < 4 * 60; i++) { st.frame(TICK); if (i < 80) continue; const Person& p = *person_shown(true, 0); HitShape h[8]; enemies_unshown(); const int k = enemy_hit_shapes(st.s.enemies[0], h); vec3 want; for (int q = 0; q < k; q++) if (h[q].part == HIT_HEAD) want = (h[q].a + h[q].b) * .5f; sum += mul_point(bone(p, HEAD), rotate(conj(rig()->rest[HEAD]), vec3{0, .085f, -.02f})) - want - st.s.enemies[0].vel * -TICK; n++; }
        const f32 off = length(sum / (f32)n); all = std::max(all, off); CHECK(off < c.limit, "%s: the head is drawn %.0f cm from where bullets look for it", c.n, off * 100);
    }
    std::printf("heads: %.0f cm at most from where the rules look for them (their radius is 11.5 cm)\n", all * 100);
}

// ---- hits: one sees them from where one stands, yet he shoots where the barrel points and his head stays where bullets look for it ----
static vec3 head_off(const Stage& st) { const Person& p = *person_shown(true, 0); HitShape h[8]; enemies_unshown(); const int k = enemy_hit_shapes(st.s.enemies[0], h); vec3 want; for (int q = 0; q < k; q++) if (h[q].part == HIT_HEAD) want = (h[q].a + h[q].b) * .5f; return mul_point(bone(p, HEAD), rotate(conj(rig()->rest[HEAD]), vec3{0, .085f, -.02f})) - want; }
static void hits(Stage& st) {
    f32 gun = 9, nod = 999, knee = 9; auto struck = [](Enemy& e, int part, f32 from) { e.hit_seq++; e.hit_part = (u8)part; e.hit_dir = dir_from_yaw_pitch(from, 0); };
    for (const int part : {(int)HIT_BODY, (int)HIT_HEAD, (int)HIT_LIMB}) for (int way = 0; way < 8; way++) {        // he aims and is hit once
        st.begin(); st.foe(0, EnemyType::Assault, {}, 0).hit_seq = (u8)way; st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; e.state = EState::Aim; e.state_t = s.t; if (s.s.tick == 90) struck(e, part, (f32)way * PI * .25f); };
        vec3 at[3]; quat look; f32 far = 0, turn = 0, give = 0; const u32 t0 = st.s.tick; st.script = [&, t0](Stage& s) { Enemy& e = s.s.enemies[0]; e.state = EState::Aim; e.state_t = s.t; if (s.s.tick == t0 + 90) struck(e, part, (f32)way * PI * .25f); };
        for (int i = 0; i < 90 + 24; i++) { st.frame(TICK); const Person& p = *person_shown(true, 0); const vec3 now[3] = {mul_point(p.gun, p.muzzle), joint(p, CALF_L), joint(p, CALF_R)}; const quat h = quat_from_mat(bone(p, HEAD)); if (i == 88) { for (int k = 0; k < 3; k++) at[k] = now[k]; look = h; } else if (i > 88) { far = std::max(far, dist(now[0], at[0])); give = std::max({give, dist(now[1], at[1]), dist(now[2], at[2])}); turn = std::max(turn, 2 * std::acos(sat(std::fabs(dot(h, look)))) / DEG); } }
        if (part == HIT_BODY) gun = std::min(gun, far); else if (part == HIT_HEAD) nod = std::min(nod, turn); else knee = std::min(knee, give);
    }
    std::printf("hits: one in the body moves the muzzle at least %.0f cm, one in the head turns it at least %.0f degrees, one in the leg moves the knee at least %.0f cm\n", gun * 100, nod, knee * 100); CHECK(gun > .08f && nod > 9 && knee > .04f, "%.0f cm, %.0f degrees, %.0f cm: too little to be seen", gun * 100, nod, knee * 100);
    // A whole burst from one side shakes him, he does not throw his arms up.
    f32 most = 0; for (const WeaponId g : {WeaponId::AssemblyRequired, WeaponId::StockingStuffer}) for (int way = 0; way < 4; way++) {
        st.begin(); st.foe(0, EnemyType::Assault, {}, 0, 0, g); const u32 t0 = st.s.tick; st.script = [&, t0](Stage& s) { Enemy& e = s.s.enemies[0]; e.state = EState::Aim; e.state_t = s.t; if (s.s.tick >= t0 + 60 && s.s.tick < t0 + 150 && s.s.tick % 5 == 0) struck(e, HIT_BODY, (f32)way * PI * .5f); };
        for (int i = 0; i < 160; i++) { st.frame(TICK); if (i > 58) most = std::max(most, std::acos(clampf(dot(ahead(person_shown(true, 0)->gun), {0, 0, -1}), -1, 1)) / DEG); }
    }
    std::printf("  a burst of eighteen bullets turns his gun aside by %.0f degrees at most\n", most); CHECK(most > 12 && most < 45, "%.0f degrees", most);
    // A burst, and four hits a second from all sides meanwhile.
    f32 angle = 0, head = 0; u16 shots = 0; int n = 0; st.begin(); st.foe(0, EnemyType::Assault, {}, 0); st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; e.state = EState::Fire; e.state_t = s.t; if (s.s.tick % 6 == 0) e.shot_seq++; if (s.t > .5f && s.s.tick % 15 == 0) struck(e, s.s.tick % 45 == 0 ? HIT_HEAD : HIT_BODY, (f32)(s.s.tick / 15) * 1.9f); };
    for (int i = 0; i < 8 * 144; i++) { st.frame(1 / 144.f); const Person& p = *person_shown(true, 0); const Enemy& e = st.s.enemies[0]; if (i < 60) continue; head = std::max(head, length(head_off(st))); if (e.shot_seq != shots) { shots = e.shot_seq; n++; angle = std::max(angle, std::acos(sat(dot(ahead(p.gun), dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch)))) / DEG); } }
    std::printf("  while four bullets a second hit him, his own %d shots leave the barrel %.1f degrees off at worst, and his head is at most %.0f cm from where the rules look for it\n", n, angle, head * 100); CHECK(angle < 3 && head < .11f, "%.1f degrees, %.0f cm", angle, head * 100);
}

// ---- smooth pictures ----
static void smooth(Stage& st) {
    for (const f32 fps : {144.f, 240.f, 60.f, 47.f}) {
        st.begin(); st.foe(0, EnemyType::Assault, {}, 0); st.mate(1, {3, 0, 0}, 0, WeaponId::AssemblyRequired); st.script = [](Stage& s) { Stage::go(s.s.enemies[0], {0, 0, -3.4f}); Stage::go(s.s.players[1], {0, 0, -4.2f}); }; vec3 last[2], lh[2]; f32 worst = 0, back = 9; const f32 dt = 1 / fps;
        for (int i = 0; i < (int)(3 * fps); i++) { st.frame(dt); for (int k = 0; k < 2; k++) { const Person& p = *person_shown(!k, k); const vec3 at = joint(p, PELVIS), h = joint(p, HEAD); const f32 v = k ? 4.2f : 3.4f; if (i > fps) { worst = std::max(worst, std::fabs((last[k].z - at.z) / dt - v) / v); back = std::min(back, (lh[k].z - h.z) / dt / v); } last[k] = at; lh[k] = h; } }
        std::printf("  %.0f pictures a second: hips between two pictures at most %.0f %% off the walking speed, the head never slower than %.0f %% of it\n", fps, worst * 100, back * 100); CHECK(worst < .30f && back > .55f, "%.0f pictures a second: %.0f %%, %.0f %%", fps, worst * 100, back * 100);
    }
    // Everything somebody can do, one after another, at 144 pictures a second: no joint may jump.
    struct Do { const char* n; std::function<void(Player&, f32)> f; }; const Do D[] = { {"stands", [](Player&, f32) {}}, {"runs", [](Player& p, f32) { Stage::go(p, {0, 0, -4.2f}); }}, {"reloads running", [](Player& p, f32 t) { Stage::go(p, {0, 0, -4.2f}); p.act = Act::Reload; p.act_len = 2.1f; p.act_t = t; }}, {"stops and throws", [](Player& p, f32 t) { p.act = t < .8f ? Act::Throw : Act::None; p.act_len = .8f; p.act_t = t; }}, {"crouches", [](Player& p, f32) { p.stance = Stance::Crouch; }}, {"creeps back", [](Player& p, f32) { p.stance = Stance::Crouch; Stage::go(p, {.8f, 0, 1.9f}); }}, {"strikes", [](Player& p, f32 t) { p.act = t < .52f ? Act::Melee : Act::None; p.act_len = .52f; p.act_t = t; }}, {"sprints", [](Player& p, f32) { Stage::go(p, {0, 0, -6.6f}); }}, {"slides", [](Player& p, f32 t) { p.stance = t < .7f ? Stance::Slide : Stance::Crouch; Stage::go(p, {0, 0, t < .7f ? -7.f : 0.f}); }}, {"aims", [](Player& p, f32) { p.ads = 1; }}, {"shoots", [](Player& p, f32 t) { p.ads = 1; if (std::fmod(t, .1f) < TICK) p.shot_seq++; }}, {"phones", [](Player& p, f32 t) { p.act = t < .95f ? Act::UseCallin : Act::None; p.act_len = .95f; p.act_t = t; }}, {"goes down", [](Player& p, f32) { p.stance = Stance::Downed; }}, {"crawls", [](Player& p, f32) { p.stance = Stance::Downed; Stage::go(p, {0, 0, -.85f}); }}, {"stands again", [](Player& p, f32) { p.stance = Stance::Stand; }} };
    st.begin(); st.mate(1, {}, 0, WeaponId::AssemblyRequired); int now = 0; f32 since = 0; st.script = [&](Stage& s) { Player& p = s.s.players[1]; since += TICK; if (since > 1.4f && now + 1 < (int)std::size(D)) { now++; since = 0; } p.act = Act::None; p.stance = Stance::Stand; p.ads = 0; p.body.vel = {}; D[now].f(p, since); }; static constexpr u8 J[] = {PELVIS, HEAD, HAND_L, HAND_R, FOOT_L, FOOT_R, CALF_L, CALF_R, FORE_L, FORE_R}; vec3 was[std::size(J)]; f32 most = 0; const char *who = "", *part = ""; static const char* const JN[] = {"hips", "head", "left hand", "right hand", "left foot", "right foot", "left knee", "right knee", "left elbow", "right elbow"};
    for (int i = 0; i < (int)(1.4f * (f32)std::size(D) * 144) + 200; i++) { st.frame(1 / 144.f); const Person& p = *person_shown(false, 1); for (size_t k = 0; k < std::size(J); k++) { const vec3 at = joint(p, J[k]) - p.x.pos(); const f32 d = dist(at, was[k]); if (i > 2 && d > .16f && std::getenv("SHOW")) { const int f = J[k] == CALF_L || J[k] == FOOT_L; std::printf("    %s %.0f cm at %.3f s of '%s': from %.2f %.2f %.2f to %.2f %.2f %.2f; hip %.2f %.2f %.2f ankle %.2f %.2f %.2f, root %.2f, leg %c, whole %d\n", JN[k], d * 100, since, D[now].n, was[k].x, was[k].y, was[k].z, at.x, at.y, at.z, joint(p, f ? THIGH_L : THIGH_R).x - p.x.pos().x, joint(p, f ? THIGH_L : THIGH_R).y, joint(p, f ? THIGH_L : THIGH_R).z - p.x.pos().z, joint(p, f ? FOOT_L : FOOT_R).x - p.x.pos().x, joint(p, f ? FOOT_L : FOOT_R).y, joint(p, f ? FOOT_L : FOOT_R).z - p.x.pos().z, p.root, "DSs"[p.leg[f].how], p.whole); } if (i > 2 && d > most) { most = d; who = D[now].n; part = JN[k]; } was[k] = at; } CHECK(sound(p), "%s: broken numbers", D[now].n); }
    std::printf("  fifteen things one after another: no joint moves more than %.1f cm between two pictures at 144 (%s, while he %s)\n", most * 100, part, who); CHECK(most < .14f, "%s jumps %.1f cm while he %s", part, most * 100, who);
}

// The same for enemies, in any order, for a long time.
static void any_order(Stage& st) {
    struct Do { const char* n; EState s; f32 len, v; u8 flags; }; static const Do D[] = {{"stands", EState::Idle, 1.5f, 0, 0}, {"walks", EState::Move, 1.6f, 1.7f, 0}, {"runs", EState::Move, 1.6f, 4.6f, 0}, {"aims", EState::Aim, .5f, 0, 0}, {"shoots", EState::Fire, 1, 0, 0}, {"shoots walking", EState::Fire, 1, 1.5f, 0}, {"reloads", EState::Reload, 2.4f, 0, 0}, {"reloads running", EState::Reload, 2.4f, 3.4f, 0}, {"takes cover", EState::Cover, 1.4f, 0, 0}, {"ducks", EState::Cover, 1.4f, 0, EF_CROUCH}, {"shoots over it", EState::Fire, .8f, 0, EF_CROUCH}, {"creeps", EState::Move, 1.2f, 1.4f, EF_CROUCH}, {"kicks a door", EState::Melee, .9f, 0, 0}, {"staggers", EState::Stagger, .38f, 0, 0}, {"throws", EState::Throw, 1.2f, 0, 0}, {"is hit", EState::Fire, .5f, 0, 0}, {"turns", EState::Aim, 1.2f, 0, 0}};
    static constexpr u8 J[] = {PELVIS, HEAD, HAND_L, HAND_R, FOOT_L, FOOT_R, CALF_L, CALF_R, FORE_L, FORE_R}; static const char* const JN[] = {"hips", "head", "left hand", "right hand", "left foot", "right foot", "left knee", "right knee", "left elbow", "right elbow"};
    for (const EnemyType type : {EnemyType::Assault, EnemyType::Looter, EnemyType::Riot, EnemyType::Heavy, EnemyType::Specialist, EnemyType::Marksman}) {
        st.begin(); st.foe(0, type, {}, 0); int now = 0, before = 0; f32 since = 0, dir = 0, face = 0, spin = 0; Rng r(7); f32 most = 0; const char *who = "", *from = "", *part = ""; vec3 was[std::size(J)]; int over = 0;
        st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; since += TICK; const Do& d = D[now]; if (since > d.len) { before = now; now = r.irange(0, (int)std::size(D) - 1); since = 0; dir = r.range(-PI, PI); spin = now == 16 ? r.range(-2.6f, 2.6f) : 0; if (now == 15) { e.hit_seq++; e.hit_part = (u8)r.irange(0, 2); e.hit_dir = {std::sin(dir), 0, std::cos(dir)}; } } const Do& n = D[now]; if (n.v > 0) Stage::go(e, fwd(n.v > 2 ? face : face + dir) * n.v); else e.vel = {}; face = wrap_pi(face + spin * TICK); e.yaw = e.aim_yaw = face; e.state = n.s; e.state_t = since; e.flags = (u8)(n.flags | (type == EnemyType::Riot && n.s != EState::Fire ? EF_SHIELD_UP : 0)); if (n.s == EState::Fire && s.s.tick % 8 == 0) e.shot_seq++; };
        for (int i = 0; i < 150 * 144; i++) { st.frame(1 / 144.f); const Person& p = *person_shown(true, 0); for (size_t k = 0; k < std::size(J); k++) { const vec3 at = joint(p, J[k]) - p.x.pos(); const f32 d = dist(at, was[k]); if (i > 2) { over += d > .15f; if (d > .15f && std::getenv("SHOW")) std::printf("    %s: %s %.0f cm at %.3f s of '%s' after '%s'\n", edef(type).name, JN[k], d * 100, since, D[now].n, D[before].n); if (d > most) { most = d; who = D[now].n; from = D[before].n; part = JN[k]; } } was[k] = at; } }
        std::printf("  %-10s 150 s of anything in any order: %.1f cm between two pictures at worst (%s, %s after he %s), %d times above 15 cm\n", edef(type).name, most * 100, part, who, from, over); CHECK(most < .125f && over == 0, "%s: %s jumps %.1f cm, %s after he %s", edef(type).name, part, most * 100, who, from);
    }
}

// ---- the dead ----
static void bodies(Stage& st) {
    st.begin(); st.follow = false; st.v.eye = {0, 1.66f, 9}; for (int i = 0; i < 40; i++) st.foe(i, (EnemyType)(i % 4 == 3 ? 0 : i % 4), {(f32)(i % 8) * 1.4f - 5, 0, (f32)(i / 8) * 1.4f - 8}, (f32)i, i);
    st.script = [](Stage& s) { const int n = (int)(s.t / .12f); for (int i = 0; i < 40; i++) { Enemy& e = s.s.enemies[i]; if (i < n && e.alive()) { e.hit_dir = normalize(vec3{std::sin((f32)i), 0, std::cos((f32)i)}); e.state = EState::Dying; e.state_t = 0; SimEvent k{Ev::Kill, 1, (i16)e.id, (u32)HIT_BODY << 8 | (u32)WeaponId::AssemblyRequired << 16}; k.pos = e.pos; k.dir = e.hit_dir; characters_event(k, s.s); } else if (!e.alive() && e.state != EState::None) { e.state_t += TICK; if (e.state == EState::Dying && e.state_t > 1.3f) { e.state = EState::Dead; e.state_t = 0; } else if (e.state == EState::Dead && e.state_t > 5) e = Enemy{}; } } };
    f64 ms = 0, top = 0; int n = 0, most = 0; for (int i = 0; i < 20 * 60; i++) { st.frame(1 / 60.f); ms += st.ms; top = std::max(top, st.ms); n++; most = std::max(most, bodies_on_floor()); }
    std::printf("bodies: 40 people die in 5 seconds, up to %d lie on the floor, %d still there 15 s after the last one, %.3f ms on average, %.2f ms at worst\n", most, bodies_on_floor(), ms / n, top); CHECK(top < 6, "%.2f ms in one picture", top); CHECK(most >= 20 && bodies_on_floor() >= 12, "%d, %d", most, bodies_on_floor()); st.begin(); st.frame(1 / 60.f); CHECK(bodies_on_floor() == 0, "a new match begins without bodies");
}

// 240 people, shot in every pose, from every side, with every gun: nobody stays on his knees with his face on the floor (21 of these did), nobody springs up again (4 did, one of them half a meter, with a leg in the air), and all of them come to rest
static void falls(Stage& st) {
    struct Way { f32 yaw, v; int how; vec3 hit; WeaponId gun; int part; bool dead; f32 least, rise, rest; } w[8]; static constexpr EnemyType T[] = {EnemyType::Assault, EnemyType::Looter, EnemyType::Riot, EnemyType::Heavy, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Looter, EnemyType::Assault};
    Rng r(8); int people = 0, kneel = 0, up = 0, awake = 0; f32 most = 0, all = 0; for (int round = 0; round < 30; round++) {
        st.begin(); { CollisionWorld c; c.statics.push_back(st.map.world.statics[0]); c.build(); st.s.world = c; }      // the bare floor
        for (int i = 0; i < 8; i++) { const f32 h = r.range(-PI, PI); w[i] = {r.range(-PI, PI), 0, r.irange(0, 5), {std::sin(h), 0, std::cos(h)}, (WeaponId)r.irange(1, (int)WeaponId::COUNT - 1), r.irange(0, 9), false, 9, 0, 0}; w[i].v = w[i].how == 1 ? 1.6f : w[i].how == 2 ? 4.4f : w[i].how == 5 ? -1.5f : 0; st.foe(i, T[i], {(f32)(i % 4) * 5 - 7.5f, 0, (f32)(i / 4) * 6 - 3}, w[i].yaw); }
        st.script = [&](Stage& s) { for (int i = 0; i < 8; i++) { Enemy& e = s.s.enemies[i]; Way& q = w[i]; if (s.t < 1.1f + .05f * (f32)i) { if (q.v != 0) Stage::go(e, fwd(q.yaw) * q.v); else { e.state = q.how == 4 ? EState::Reload : q.how == 3 ? EState::Cover : EState::Aim; e.state_t += TICK; if (q.how == 3) e.flags |= EF_CROUCH; } continue; }
            if (!q.dead) { q.dead = true; e.hit_dir = q.hit; SimEvent k{Ev::Kill, 1, (i16)e.id, (u32)(q.part > 8 ? HIT_LIMB : q.part > 5 ? HIT_HEAD : HIT_BODY) << 8 | (u32)q.gun << 16}; k.pos = e.pos; k.dir = e.hit_dir; characters_event(k, s.s); e.state_t = 0; } e.state_t += TICK; e.state = e.state_t < 1.3f ? EState::Dying : EState::Dead; } };
        for (int i = 0; i < 7 * 60; i++) { st.frame(TICK); for (int k = 0; k < 8; k++) if (const Ragdoll* f = body_fall(k); f && f->parts.size() == 15) { const f32 y = f->parts[1].x.y; w[k].least = std::min(w[k].least, y); w[k].rise = std::max(w[k].rise, y - w[k].least); if (f->asleep && w[k].rest <= 0) w[k].rest = f->age; } }
        for (int i = 0; i < 8; i++) { const Ragdoll* f = body_fall(i); CHECK(f && f->parts.size() == 15, "body %d of round %d is not there", i, round); if (!f || f->parts.size() != 15) continue; people++; kneel += f->parts[0].x.y > .34f || f->parts[1].x.y > .42f; up += w[i].rise > .25f; most = std::max(most, w[i].rise); awake += w[i].rest <= 0; all += w[i].rest; }
    }
    std::printf("  %d dead people: %d still kneel or sit, %d spring up again (the chest by %.0f cm at most), at rest after %.1f s on average, %d not at all\n", people, kneel, up, most * 100, all / (f32)std::max(1, people), awake); CHECK(kneel <= people / 30, "%d of %d kneel", kneel, people); CHECK(up == 0, "%d of %d spring up, %.0f cm", up, people, most * 100); CHECK(awake <= 2, "%d never rest", awake);
}

// 96 dogs, shot from all sides while they stand, trot, run or leap: they come to rest on the side. One on its folded legs looks alive
static void dogs(Stage& st) {
    struct Way { f32 yaw, v; bool leaps; vec3 hit, at; WeaponId gun; } w[8]; static constexpr WeaponId G[] = {WeaponId::StockingStuffer, WeaponId::AssemblyRequired, WeaponId::ExpressLane, WeaponId::Doorbuster, WeaponId::Layaway, WeaponId::ImpulseBuy}; Rng r(5); int side = 0, belly = 0, back = 0; f32 far = 0;
    for (int round = 0; round < 12; round++) {
        st.begin(); { CollisionWorld w; w.statics.push_back(st.map.world.statics[0]); w.build(); st.s.world = w; }      // the bare floor
        for (int i = 0; i < 8; i++) { const f32 h = r.range(-PI, PI); const int k = r.irange(0, 3); w[i] = {r.range(-PI, PI), k == 0 ? 0.f : k == 1 ? 2.2f : 7.5f, k == 3, {std::sin(h), 0, std::cos(h)}, {(f32)(i % 4) * 5 - 7.5f, 0, (f32)(i / 4) * 6 - 3}, G[r.irange(0, 5)]}; st.foe(i, EnemyType::Dog, w[i].at, w[i].yaw); }
        st.script = [&](Stage& s) { for (int i = 0; i < 8; i++) { Enemy& e = s.s.enemies[i]; if (s.t < .5f) { if (w[i].v > 0) Stage::go(e, fwd(w[i].yaw) * w[i].v); if (w[i].leaps && s.t > .3f) { e.state = EState::Leap; e.state_t = s.t - .3f; } continue; } if (e.alive()) { e.hit_dir = w[i].hit; w[i].at = e.pos; SimEvent k{Ev::Kill, 1, (i16)e.id, (u32)HIT_BODY << 8 | (u32)w[i].gun << 16}; k.pos = e.pos; k.dir = e.hit_dir; characters_event(k, s.s); } e.state = s.t < 1.8f ? EState::Dying : EState::Dead; e.state_t = s.t - .5f; } };
        for (int i = 0; i < 270; i++) st.frame(TICK);
        for (int i = 0; i < 8; i++) { vec3 at, up; CHECK(body_lies(i, at, &up), "dog %d of round %d is not there", i, round); (up.y > .72f ? belly : up.y < -.72f ? back : side)++; far = std::max(far, dist_xz(at, w[i].at)); CHECK(at.y > .02f && at.y < .45f, "dog %d of round %d: its middle is %.2f m above the floor", i, round, at.y); }
    }
    std::printf("  96 dead dogs: %d on the side, %d on the belly, %d on the back, at most %.1f m from where they were shot\n", side, belly, back, far); CHECK(belly <= 2 && back <= 2, "%d on the belly, %d on the back", belly, back);
}

// ---- the Juggernaut's armor breaks in three steps ----
static void armor(Stage& st) {
    const f32 full = edef(EnemyType::Juggernaut).armor; st.begin(); st.foe(0, EnemyType::Juggernaut, {}, 0).armor = full; f32 want = full; st.script = [&](Stage& s) { s.s.enemies[0].armor = want; Stage::go(s.s.enemies[0], {0, 0, -1.1f}); }; auto run = [&](f32 secs) { for (int i = 0; i < (int)(secs * 144); i++) st.frame(1 / 144.f); };
    run(.5f); CHECK(plates_lying() == 0, "whole armor, but %d plates lie there", plates_lying()); want = full * .70f; run(.2f); CHECK(plates_lying() == 0, "70 %% armor, but %d plates lie there", plates_lying());
    int n[3]; const f32 at[3] = {.66f, .33f, 0.f}; for (int i = 0; i < 3; i++) { want = full * at[i]; run(.1f); n[i] = plates_lying(); run(1.5f); } CHECK(n[0] == 4 && n[1] == 9 && n[2] == 10, "%d %d %d plates", n[0], n[1], n[2]);
    f32 low = 9; bool rest = false; run(1.5f); plates_lying(&low, &rest); CHECK(rest && low > .02f, "after 1.5 s they %s, the lowest %.0f cm above the floor", rest ? "rest" : "still move", low * 100);
    f32 seen = 0; Enemy e; e.type = EnemyType::Juggernaut; e.hp_max = edef(e.type).hp * 2; e.hp = e.hp_max * .5f; e.armor = full * std::sqrt(2.f) * .5f; const int late = plates_left(e, seen); CHECK(late == 2, "who joins late sees %d layers instead of 2", late); st.begin(); CHECK(plates_lying() == 0, "a new match begins without plates");
    std::printf("armor of the Juggernaut: %d plates off his arms, %d off his legs, %d off his chest, all of them come to rest\n", n[0], n[1] - n[0], n[2] - n[1]);
}

// ---- a hit in the leg: it gives way, he drops onto hands and knees (EState::Fallen), and from then on he is somebody who sits on the floor with a pistol (EF_LAME): aims, drags himself along, aims again ----
static vec3 joint(const Person& p, Bn b) { return bone(p, b).pos(); }
static void legs(Stage& st) {
    static constexpr EnemyType T[] = {EnemyType::Looter, EnemyType::Assault, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Riot, EnemyType::Handler, EnemyType::Paratrooper}; static const char* const HOW[] = {"aims", "walks", "runs", "crouches"}; static constexpr f32 V[] = {0, 1.6f, 4.4f, 0};
    static const char* const BONE[BONES] = {"root", "hips", "", "", "chest", "neck", "head", "", "left shoulder", "left elbow", "left hand", "left fingers", "", "", "right shoulder", "right elbow", "right hand", "right fingers", "", "left hip", "left knee", "left foot", "left toes", "right hip", "right knee", "right foot", "right toes", "", ""};
    f32 fast = 0, deep = 0, late = 0, off = 0; int n = 0, his = 0; std::string fastest;
    for (const EnemyType t : T) for (int leg = 0; leg < 2; leg++) for (int how = 0; how < 4; how++) {
        const std::string who = std::string(edef(t).name) + " " + HOW[how] + (leg ? ", left leg" : ", right leg"); const u8 shield = t == EnemyType::Riot ? EF_SHIELD_UP : 0; constexpr f32 AT = 1.f; n++;
        st.begin(); st.foe(0, t, {}, .7f); st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; const f32 u = s.t - AT;
            if (u < 0) { e.flags = shield | (how == 3 ? EF_CROUCH : 0); if (V[how] > 0) Stage::go(e, fwd(.7f) * V[how]); else { e.state = EState::Aim; e.state_t += TICK; } return; }
            if (u < LAME_AT_S) { if (e.state != EState::Fallen) { const Person& p = *person_shown(true, 0); SimEvent h{Ev::BloodHit, (i16)e.id, HIT_LEG, 1}; h.pos = (joint(p, leg ? CALF_L : CALF_R) + joint(p, leg ? FOOT_L : FOOT_R)) * .5f; h.dir = fwd(.7f) * -1.f; characters_event(h, s.s); e.hit_part = HIT_LEG; e.hit_seq++; e.hit_dir = h.dir; e.flags = EF_LAME; } Stage::go(e, e.vel * .86f); e.state = EState::Fallen; e.state_t = u; }
            else { const f32 v = u - LAME_AT_S; const bool crawls = v > 2.f && v < 5.f; e.flags = EF_LAME; e.gun = WeaponId::StockingStuffer; const EState now = crawls ? EState::Move : EState::Aim; e.state_t = now == e.state ? e.state_t + TICK : 0; e.state = now; if (crawls) Stage::go(e, fwd(.7f) * .48f); else e.vel = {}; if (v > 1.2f && v < 1.21f) e.shot_seq++; } };
        vec3 before[BONES]; bool any = false; f32 down = 9; bool first = false, told = false;
        f32 tall = 0, seat = 0, tall_crawl = 0; while (st.t < AT + LAME_AT_S + 6.6f) {
            st.frame(1 / 60.f); const Person* p = person_shown(true, 0); if (!p) continue; const f32 u = st.t - AT; const vec3 at = st.s.enemies[0].pos; vec3 now[BONES]; for (int b = 0; b < BONES; b++) now[b] = joint(*p, (Bn)b) - at;
            // a stretched arm that flies back and the leg of a runner in full swing are faster than anything else: they count less
            if (any && u > 0) for (const Bn b : {PELVIS, HEAD, HAND_L, HAND_R, CALF_L, CALF_R, FOOT_L, FOOT_R}) if (const f32 d = dist(now[b], before[b]) * (b == HAND_L || b == HAND_R || (u < .2f && b >= THIGH_L && b <= TOE_R) ? .6f : 1.f); d > fast) { fast = d; char q[90]; std::snprintf(q, sizeof q, "%s, %s after %.2f s", who.c_str(), BONE[b], u); fastest = q; }
            for (const Bn b : {CALF_L, CALF_R, FOOT_L, FOOT_R, TOE_L, TOE_R, FINGERS_L, FINGERS_R, HEAD}) if (u > 0) deep = std::min(deep, now[b].y);
            std::copy(now, now + BONES, before); any = true;
            const f32 mine = now[leg ? CALF_L : CALF_R].y, other = now[leg ? CALF_R : CALF_L].y; if (down > 8 && std::min(mine, other) < .17f) { down = u; first = mine <= other + .02f; }
            if (const f32 v = u - LAME_AT_S; v > .7f) { (v > 2.6f && v < 5.f ? tall_crawl : tall) = std::max(v > 2.6f && v < 5.f ? tall_crawl : tall, now[HEAD].y); if (v < 2 || v > 5.6f) seat = std::max(seat, now[PELVIS].y); }
            if (u > FALL_DOWN_S + .1f && u < LAME_AT_S - .1f && !told) { const f32 hand = std::min({now[HAND_L].y, now[HAND_R].y, now[FINGERS_L].y, now[FINGERS_R].y}); told = !(now[PELVIS].y < .72f && now[HEAD].y < 1.12f && std::min(mine, other) < .20f && hand < (shield ? .34f : .26f)); CHECK(!told, "%s, %.2f s after the hit: hips %.2f, head %.2f, knees %.2f and %.2f, lower hand %.2f m high", who.c_str(), u, now[PELVIS].y, now[HEAD].y, mine, other, hand); }
        }
        const Person& p = *person_shown(true, 0); const vec3 at = st.s.enemies[0].pos; late = std::max(late, down); his += first; CHECK(down < .42f, "%s: his knee is on the floor after %.2f s", who.c_str(), down); (void)at; const f32 miss = std::acos(clampf(dot(ahead(p.gun), dir_from_yaw_pitch(st.s.enemies[0].aim_yaw, st.s.enemies[0].aim_pitch)), -1, 1)) / DEG; const vec3 o = head_off(st);
        if (how == 0 && leg == 0) { std::printf("  %-12s sits with his hips %.2f and his head %.2f m high, crawls with it at %.2f m; his pistol points %.0f degrees past what he aims at; the head is %.2f %.2f %.2f m from where the rules look\n", edef(t).name, seat, tall, tall_crawl, miss, o.x, o.y, o.z); for (const Bn b : {PELVIS, CHEST, HEAD, CALF_L, CALF_R, FOOT_L, FOOT_R, HAND_L, HAND_R}) { const vec3 q = joint(p, b) - at; if (t == EnemyType::Assault) std::printf("    %-14s right %5.2f up %5.2f ahead %5.2f\n", BONE[b], dot(q, right_of(.7f)), q.y, dot(q, fwd(.7f))); } }
        CHECK(seat < .30f && tall < .75f && tall_crawl < .75f, "%s: he stays on the floor (hips %.2f, head %.2f and %.2f m)", who.c_str(), seat, tall, tall_crawl); CHECK(miss < 25, "%s: his pistol points %.0f degrees away", who.c_str(), miss); off = std::max(off, length(o));
    }
    std::printf("legs: %d men are hit in the leg: a knee is on the floor after %.2f s at the latest, in %d of them the one that was hit comes first; the fastest thing goes %.0f cm between two pictures (%s; hands, and a runner's legs at the start, may go 1.7 times as far), nothing is deeper than %.1f cm in the floor, and afterwards the head is at most %.0f cm from where the rules look for it\n", n, late, his, fast * 100, fastest.c_str(), std::max(0.f, -deep) * 100, off * 100);
    CHECK(his >= n * 9 / 10, "only %d of %d fall over the leg that was hit", his, n); CHECK(fast < .13f, "%s: %.0f cm between two pictures", fastest.c_str(), fast * 100); CHECK(deep > -.03f, "%.1f cm in the floor", -deep * 100); CHECK(off < .12f, "%.0f cm", off * 100);
}
// Killed by a hit in the leg he falls forward over it, whatever side the shot came from. Killed by a hit in the head it is thrown back first, faster than anything else.
static void last_hits(Stage& st) {
    static constexpr EnemyType T[] = {EnemyType::Looter, EnemyType::Assault, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Riot, EnemyType::Handler, EnemyType::Paratrooper}; int n = 0, ahead = 0, flat = 0, back = 0; f32 snap = 0, lies = 0;
    for (const int part : {(int)HIT_LEG, (int)HIT_HEAD}) for (const EnemyType t : T) for (int k = 0; k < 4; k++) {
        const f32 from = k < 2 ? PI : k == 2 ? PI * .5f : -.4f, v = k == 1 ? 1.6f : 0; const vec3 dir = dir_from_yaw_pitch(from, 0); constexpr f32 AT = 1.f; n++; vec3 stood; f32 tilt0 = 0, tilt = -9, down_at = 9; st.begin(); { CollisionWorld w; w.statics.push_back(st.map.world.statics[0]); w.build(); st.s.world = w; } st.foe(0, t, {}, 0, k);
        st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; if (s.t < AT) { if (v > 0) Stage::go(e, fwd(0) * v); else { e.state = EState::Aim; e.state_t += TICK; } return; }
            if (e.alive()) { stood = e.pos; e.hit_dir = dir; e.hit_part = (u8)part; e.hit_seq++; SimEvent q{Ev::Kill, 1, (i16)e.id, (u32)t | (u32)part << 8 | (u32)WeaponId::AssemblyRequired << 16}; q.pos = e.pos; q.dir = dir; characters_event(q, s.s); e.state_t = 0; } e.state_t += TICK; e.state = e.state_t < 1.3f ? EState::Dying : EState::Dead; };
        auto lean = [&](vec3 head, vec3 chest) { return dot(normalize(head - chest), dir); }; if (true) while (st.t < AT + 3.f) {
            st.frame(1 / 60.f); const f32 u = st.t - AT; if (const Person* p = person_shown(true, 0)) { if (u < .02f) tilt0 = lean(joint(*p, HEAD), joint(*p, CHEST)); } else if (const Ragdoll* f = body_fall(0); f && f->parts.size() == 15) { if (u < .22f) tilt = std::max(tilt, lean(f->parts[2].x, f->parts[1].x)); if (f->parts[0].x.y < .30f && f->parts[1].x.y < .34f) down_at = std::min(down_at, u); }
        }
        const Ragdoll* f = body_fall(0); CHECK(f && f->parts.size() == 15, "%s: no body", edef(t).name); if (!f || f->parts.size() != 15) continue; const vec3 chest = f->parts[1].x; flat += down_at < 2.2f; lies = std::max(lies, down_at);
        if (part == HIT_LEG) { ahead += dot(chest - stood, fwd(0)) > .12f; } else { back += tilt > tilt0 + .25f; snap += tilt - tilt0; }
    }
    std::printf("last hits: of 28 men killed by a hit in the leg %d fall forward over it; of 28 killed by a hit in the head it is thrown back within .22 s in %d (by %.0f degrees on average); %d of %d lie flat within 2.2 s, the last one after %.1f s\n", ahead, back, std::asin(std::min(1.f, snap / 28)) / DEG, flat, n, lies);
    CHECK(ahead >= 24, "only %d of 28 fall forward", ahead); CHECK(back >= 25, "only %d of 28 heads are thrown back", back); CHECK(flat >= n - 3, "%d of %d lie flat", flat, n);
}
// ---- the Riot and his own shield: whatever he does he never comes through the plate, and a blow against it opens it to his left like a door ----
static void plate(Stage& st) {
    using S = EState; struct Do { const char* name; S state; f32 speed, secs; int leg; }; static constexpr Do ALL[] = {{"stands", S::Idle, 0, 1, 0}, {"walks", S::Move, 1.5f, 2, 0}, {"hurries", S::Move, -1, 2, 0}, {"aims", S::Aim, 0, 1, 0}, {"walks and shoots", S::Fire, 1.4f, 2, 0}, {"rams", S::Melee, 0, .8f, 0}, {"reloads", S::Reload, 0, 1.7f, 0}, {"reloads walking", S::Reload, 1.4f, 1.7f, 0},
        {"staggers", S::Stagger, 0, .38f, 0}, {"is torn open", S::Stagger, 0, .93f, 0}, {"falls over his right leg", S::Fallen, 0, LAME_AT_S, 1}, {"falls over his left leg", S::Fallen, 0, LAME_AT_S, 2}, {"falls running, right leg", S::Fallen, -1, LAME_AT_S, 1}, {"falls running, left leg", S::Fallen, -1, LAME_AT_S, 2}};
    f32 head = -9, arm = -9, knee = -9, dips = 0, open = 0, upright = 1; const char *who_head = "", *who_arm = "", *who_knee = ""; int open_n = 0;
    for (const Do& c : ALL) {
        constexpr f32 AT = 1.f; const f32 v = c.speed < 0 ? edef(EnemyType::Riot).speed_run : c.speed; const bool down = c.state == S::Fallen || c.state == S::Stagger; st.begin(); st.foe(0, EnemyType::Riot, {}, 0);
        st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; const f32 u = s.t - AT; const bool on = u >= 0 && u < c.secs; const S now = on ? c.state : S::Move; if (now != e.state) { e.state = now; e.state_t = 0; if (on && down) { e.hit_seq = (u8)(e.hit_seq + (c.leg == 2 ? 2 : 1)); e.hit_part = c.leg ? (u8)HIT_LEG : (u8)HIT_SHIELD; e.hit_dir = {0, 0, 1}; } } else e.state_t += TICK; e.flags = on && (down || now == S::Aim || now == S::Fire) ? 0 : EF_SHIELD_UP;
            if (on && down) Stage::go(e, e.vel * .86f); else if ((u < 0 && c.speed != 0) || (on && c.speed != 0)) Stage::go(e, {0, 0, -v}); else e.vel = {}; if (on && down) { e.state = c.state; e.state_t = u; } if (now == S::Fire && s.s.tick % 6 == 0) e.shot_seq++; };
        f32 low = 9, high = -9; while (st.t < AT + c.secs + .8f) {
            st.frame(1 / 60.f); const Person* p = person_shown(true, 0); const f32 u = st.t - AT; if (!p || u < 0) continue; const mat4 at = bone(*p, PROP_L), to = inverse_affine(mat_trs(at.pos(), quat_from_mat(at))); const f32 hips = joint(*p, PELVIS).y; low = std::min(low, hips); high = std::max(high, hips);
            auto through = [&](vec3 w, f32 round) { const vec3 q = mul_point(to, w); return std::fabs(q.x) > .309f || q.y < -.609f || q.y > .689f || q.z < -.6f ? -9.f : -.093f + .66f * q.x * q.x - q.z + round; };      // how far something round comes through the inner side of the plate
            if (const f32 d = through(mul_point(bone(*p, HEAD), rotate(conj(rig()->rest[HEAD]), vec3{0, .072f, -.018f})), .165f); d > head) { head = d; who_head = c.name; }
            for (const Bn b : {HAND_R, FORE_R, FORE_L}) if (const f32 d = through(joint(*p, b), .03f); d > arm) { arm = d; who_arm = c.name; }
            for (const Bn b : {CALF_L, CALF_R}) if (const f32 d = through(joint(*p, b), .05f); d > knee) { knee = d; who_knee = c.name; }
            if (c.secs == .93f && u > .20f && u < .55f) { open += std::fabs(wrap_pi(std::atan2(-ahead(at).x, -ahead(at).z))); open_n++; upright = std::min(upright, normalize(mul_dir(at, {0, 1, 0})).y); }
        }
        if (c.state == S::Reload && c.speed == 0) dips = high - low;
    }
    open /= (f32)std::max(1, open_n) * DEG;
    std::printf("plate: in %d things a Riot does his head comes %.1f cm through his own shield at most (%s), an arm %.1f cm (%s), a knee %.1f cm (%s); after a blow against it it hangs open by %.0f degrees, never tilted by more than %.0f; reloading his hips move %.1f cm\n", (int)std::size(ALL), std::max(0.f, head) * 100, who_head, std::max(0.f, arm) * 100, who_arm, std::max(0.f, knee) * 100, who_knee, open, std::acos(clampf(upright, -1, 1)) / DEG, dips * 100);
    CHECK(head < .05f, "his head comes %.1f cm through the shield (%s)", head * 100, who_head); CHECK(arm < .05f, "an arm comes %.1f cm through the shield (%s)", arm * 100, who_arm); CHECK(knee < .06f, "a knee comes %.1f cm through the shield (%s)", knee * 100, who_knee); CHECK(open > 70 && upright > .85f, "open by %.0f degrees, upright %.2f", open, upright); CHECK(dips < .035f, "reloading his hips move %.1f cm", dips * 100);
}
// ---- a specialist looks at his scanner (Ev::Tracked): the device comes up and glows, he walks on; when he sees somebody the gun is up at once ----
static void scanner(Stage& st) {
    f32 up = 9, glow = 0, leap = 0, back = 9, aims = 9, far = 0; int others = 0; const Gun& gun = gun_of(edef(EnemyType::Specialist).gun);
    for (const bool sees : {false, true}) {
        constexpr f32 AT = 1.f, SEES = .6f; st.begin(); st.foe(0, EnemyType::Specialist, {}, 0); st.foe(1, EnemyType::Specialist, {2, 0, 0}, 0); bool rang = false; vec3 was; f32 last = -1;
        st.script = [&](Stage& s) { Enemy& e = s.s.enemies[0]; Stage::go(s.s.enemies[1], {0, 0, -1.3f}); if (sees && s.t > AT + SEES) { if (e.state != EState::Aim) { e.state = EState::Aim; e.state_t = 0; } else e.state_t += TICK; e.vel = {}; } else Stage::go(e, {0, 0, -1.3f}); if (!rang && s.t >= AT) { rang = true; SimEvent q{Ev::Tracked, (i16)e.id, 0, 0, e.pos}; characters_event(q, s.s); } };
        while (st.t < AT + 3.2f) {
            st.frame(1 / 144.f); const Person *q = person_shown(true, 0), *n = person_shown(true, 1); if (!q || !n) { CHECK(false, "nobody there"); return; } const Person& p = *q; const f32 u = st.t - AT; const vec3 hand = joint(p, HAND_L) - p.x.pos(), head = joint(p, HEAD), chest = joint(p, CHEST); if (st.t > .5f) leap = std::max(leap, dist(hand, was)); was = hand;
            if (u < 0) continue;
            const vec3 w = joint(p, HAND_L); const bool looks = w.y > chest.y - .12f && w.y < head.y && dot(w - chest, fwd(p.root)) > .18f; if (looks && !sees) up = std::min(up, u); if (!st.out.lights.empty()) { glow += sees ? 0 : 1 / 144.f; if (sees) last = u; } others += n->act == PHONE; const f32 off = dist(left_palm(p, gun), mul_point(p.gun, gun.grip_l));
            back = u > 1.3f && !sees && off < .03f ? std::min(back, u) : back; aims = sees && u > SEES && off < .03f ? std::min(aims, u - SEES) : aims; far = u > 2.6f ? std::max(far, off) : far;
        }
        if (sees) CHECK(last > 0 && last < SEES + .35f, "his screen still glows %.2f s after he has seen somebody", last - SEES);
    }
    std::printf("scanner: the device is before his chest after %.2f s and glows for %.1f s, both hands are on the gun again %.2f s after the ping, or %.2f s after he sees somebody; his left hand goes %.1f cm between two pictures at most\n", up, glow, back, aims, leap * 100);
    CHECK(up < .45f, "%.2f s", up); CHECK(glow > 1.1f && glow < 1.8f, "it glows for %.2f s", glow); CHECK(back < 2.3f && far < .03f, "hands back after %.2f s, %.1f cm off", back, far * 100); CHECK(aims < .45f, "his gun is up %.2f s after he sees somebody", aims); CHECK(leap < .09f, "his hand jumps %.1f cm", leap * 100); CHECK(others == 0, "somebody else looks at a scanner as well");
}
// ---- on the ladders of the store, driven by the real rules: hands on the rungs, feet on the rungs, the gun on his back ----
static void ladders() {
    static Stage store; if (store.map.world.statics.empty()) store.open("store"); const Rig& r = *rig(); struct Go { const char* name; f32 look; bool shield; }; static const Go G[] = {{"up", 0, false}, {"up, looks aside", 50, false}, {"up with a riot shield", 0, true}, {"down", 0, false}, {"slides", 0, false}, {"hangs still", -60, false}, {"is shot", 0, false}};
    std::puts("ladders: how many of his hands and feet have hold of something (on average, at least), hands and feet that hold: farthest from rung or rail (mm); how far a hand or a foot moves between two pictures at most (cm); how far his head looks away from where he aims (degrees)"); int n = 0;
    for (const Go& g : G) for (const f32 fps : {144.f, 50.f}) for (int turn = 0; turn < 2; turn++, n++) {
        store.begin(); const Ladder q = store.s.ladders[(size_t)n % store.s.ladders.size()]; const vec3 dir = dir_from_yaw_pitch(q.yaw, 0); const std::string how = g.name; const bool above = how == "down" || how == "slides"; static const WeaponId LONG[] = {WeaponId::AssemblyRequired, WeaponId::Doorbuster, WeaponId::StockingStuffer, WeaponId::SpinCycle};
        Player& m = store.mate(1, q.foot + (above ? dir * .85f + vec3{0, q.height, 0} : dir * -1.3f), above ? q.yaw + PI : q.yaw, LONG[n % 4]); m.weapons[1].id = LONG[(n + 1) % 4]; m.weapons[1].mag = 9; m.skin = (u8)(n & 3); if (g.shield) m.shield = SHIELD_HP;
        store.script = [&](Stage& st) {
            Player& p = st.s.players[1]; const f32 h = p.body.pos.y - q.foot.y; const bool on = p.stance == Stance::Climb; PlayerCmd c; c.yaw = above && st.t < .45f ? q.yaw + PI : q.yaw + (on ? g.look * DEG : 0.f); c.pitch = above ? -.8f : .3f; c.move_y = st.t < .15f ? 0.f : 1.f; if (above && h < .1f) c.move_y = 0;
            if (how == "hangs still" && h > 1.4f) c.move_y = 0;
            if (how == "slides" && on) c.down |= BTN_CROUCH;
            if (how == "is shot" && h > 1.2f && st.s.tick % 30 == 0) characters_event({Ev::PlayerHurt, 1, 5, 0, p.body.pos - dir * 4.f, dir * -1.f, 20}, st.s);
            player_tick(st.s, 1, c, TICK); sim_outbox(st.s).clear(); st.s.events.clear();
        };
        f64 sum = 0; int looks = 0, least = 9; f32 loose = 0, jump = 0, off = 0, since = 0, sling = 1, when = 0; int limb = 0, stance = 0; bool behind = true; vec3 was[4]; bool had = false; const f32 dt = 1 / fps;
        for (int i = 0; i < (int)(3.2f * fps); i++) {
            store.frame(dt); const Person* p = person_shown(false, 1); if (!p) { CHECK(false, "he is not there"); break; } const Player& pl = store.s.players[1]; const f32 h = pl.body.pos.y - q.foot.y; static constexpr u8 LIMBS[4] = {HAND_R, HAND_L, FOOT_R, FOOT_L};
            vec3 now[4]; for (int k = 0; k < 4; k++) now[k] = joint(*p, LIMBS[k]) - joint(*p, PELVIS); if (had && store.t > .1f) for (int k = 0; k < 4; k++) if (const f32 d = dist(now[k], was[k]); d > jump) { jump = d; limb = k; when = store.t; stance = (int)pl.stance; } std::copy(now, now + 4, was); had = true;
            since = pl.stance == Stance::Climb ? since + dt : 0; if (since < .45f || h > q.height - 1.05f || h < .12f) continue;
            const holds::Grip w = holds::grip(*p, q); sum += w.on; looks++; least = std::min(least, w.on); for (int k = 0; k < 4; k++) if (const Grab& x = p->hold[k]; x.t >= 1 && x.w > .99f) loose = std::max(loose, k < 2 ? w.hand[k] : w.foot[k - 2]);
            if (since > .8f) { const vec3 at = rotate(quat_from_mat(bone(*p, HEAD)) * conj(r.rest[HEAD]), {0, 0, -1}); off = std::max(off, std::fabs(wrap_pi(yaw_from_dir(at) - pl.yaw)) / DEG); sling = std::min(sling, p->sling); const mat4 chest = bone(*p, CHEST); behind &= !wdef(p->gun_id).two_handed || dot(p->gun.pos() - chest.pos(), rotate(quat_from_mat(chest) * conj(r.rest[CHEST]), {0, 0, 1})) > .05f; }
        }
        const f64 mean = looks ? sum / looks : 0; if (fps > 100 && !turn) std::printf("  %-22s %.1f, %d   %2.0f mm   %4.1f cm (%d, %.2f s, stance %d)   %2.0f\n", g.name, mean, least, loose * 1000, jump * 100, limb, when, stance, off);
        CHECK(looks > 5, "%s: never on ladder %d", g.name, n % (int)store.s.ladders.size()); CHECK(mean > (how == "hangs still" ? 3.3 : above ? 2.4 : 2.8) && least >= (above ? 0 : 2), "%s: %.1f of four hands and feet have hold, at least %d", g.name, mean, least); CHECK(loose < .055f, "%s: a hand or a foot that holds on is %.0f mm away from the rung", g.name, loose * 1000);
        CHECK(jump < (fps > 100 ? .15f : .36f), "%s: a hand or a foot moves %.0f cm between two pictures (%d, after %.2f s, stance %d)", g.name, jump * 100, limb, when, stance); CHECK(sling > .99f && behind, "%s: his gun is not on his back", g.name); CHECK(off < 32, "%s: his head looks %.0f degrees past what he aims at", g.name, off);
    }
}

// ---- the gun he does not hold: on his back or at his hip, for every gun, every outfit, standing, running and crouched, and on its way when he changes ----
static void spares(Stage& st) {
    struct Bulk { std::vector<vec3> at; }; static std::map<int, Bulk> all; auto bulk = [&](WeaponId id) -> const Bulk& { auto [it, fresh] = all.try_emplace((int)id); if (fresh) { std::vector<u8> d; MeshData m; std::string err; const std::string name = wdef(id).mesh; if ((vfs_read("mesh/" + name + "_world.bfm", d) || vfs_read("mesh/" + name + ".bfm", d)) && mesh_read(d, m, err)) for (size_t i = 0; i < m.verts.size(); i += 7) it->second.at.push_back({m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}); } return it->second; };
    int guns = 0, hang = 0; f32 near = 9, far = 0; std::string who_near, who_far;
    for (int id = 1; id < (int)WeaponId::COUNT; id++) {
        const WeaponId gun = (WeaponId)id; if (wdef(gun).cls == WeaponClass::Melee || !gun_of(gun)) continue; const Bulk& b = bulk(gun); guns++; if (b.at.empty()) continue; hang++;
        f32 mine = 9, away = 0; for (int skin = 0; skin < 4; skin++) for (int slot = 0; slot < 2; slot++) {
            st.begin(); Player& p = st.mate(1, {}, 0, WeaponId::AssemblyRequired); p.skin = (u8)skin; p.weapons[slot].id = gun; p.weapons[1 - slot].id = WeaponId::AssemblyRequired; p.weapons[0].mag = p.weapons[1].mag = 9; p.cur = (u8)(1 - slot); const int how = (id + skin) % 3;
            st.script = [&](Stage& q) { Player& m = q.s.players[1]; m.stance = how == 2 ? Stance::Crouch : Stance::Stand; if (how == 1) Stage::go(m, {0, 0, -4.2f}); }; for (int i = 0; i < 40; i++) st.frame(1 / 60.f);
            const Person* m = person_shown(false, 1); CHECK(m && m->has_spare, "%s: nobody carries it", wdef(gun).name); if (!m) continue; const vec3 low = joint(*m, PELVIS), high = joint(*m, NECK), hip = joint(*m, slot ? THIGH_L : THIGH_R), knee = joint(*m, slot ? CALF_L : CALF_R); const bool big = wdef(gun).two_handed; f32 in = 9, out = 9; for (const vec3 v : b.at) { const vec3 w = mul_point(m->spare, v); in = std::min(in, holds::to_line(w, low, high)); out = std::min(out, big ? holds::to_line(w, low, high) : holds::to_line(w, hip, knee)); }
            const std::string who = std::string(wdef(gun).name) + (how == 1 ? ", running" : how == 2 ? ", crouched" : "") + ", outfit " + std::to_string(skin) + ", slot " + std::to_string(slot); mine = std::min(mine, in); away = std::max(away, out); if (in < near) { near = in; who_near = who; } if (out > far) { far = out; who_far = who; }
            CHECK(in > .07f, "%s goes %.0f mm deep into him", who.c_str(), (.10f - in) * 1000); CHECK(out < (big ? skin == 3 ? .42f : .28f : .20f), "%s hangs in the air, %.0f cm from him", who.c_str(), out * 100);
        }
    }
    std::printf("the second gun: %d guns, %d with their mesh; its nearest point is %.0f mm from his spine at least (%s) and %.0f mm at most (%s)\n", guns, hang, near * 1000, who_near.c_str(), far * 1000, who_far.c_str()); CHECK(guns >= 28, "%d guns", guns);
    // He changes guns with the real rules: both guns go their way without a jump, and nobody sees three of them.
    f32 worst = 0, second = 0; for (const bool lost : {false, true}) for (int k = 0; k < 6; k++) {      // lost: a guest on a bad line never sees how he puts it away, only another gun in his hands
        static const WeaponId A[] = {WeaponId::AssemblyRequired, WeaponId::Doorbuster, WeaponId::StockingStuffer, WeaponId::SpinCycle, WeaponId::OldStock, WeaponId::AssemblyRequired}, B[] = {WeaponId::StockingStuffer, WeaponId::AssemblyRequired, WeaponId::Doorbuster, WeaponId::Doorbuster, WeaponId::StockingStuffer, WeaponId::SpinCycle};
        st.begin(); Player& p = st.mate(1, {}, 0, A[k]); p.skin = (u8)(k & 3); p.weapons[1].id = B[k]; p.weapons[0].mag = p.weapons[1].mag = 9; vec3 gun, other; bool had = false; WeaponId held = A[k], first = A[k];
        st.script = [&](Stage& q) { Player& m = q.s.players[1]; if (lost) { if (q.t > .6f) m.cur = 1; return; } PlayerCmd c; if (std::fabs(q.t - .6f) < TICK * .5f) c.pressed = c.down = BTN_WEAPON_NEXT; player_tick(q.s, 1, c, TICK); sim_outbox(q.s).clear(); q.s.events.clear(); };
        for (int i = 0; i < 260; i++) { st.frame(1 / 144.f); const Person* m = person_shown(false, 1); if (!m) break; const WeaponId now = m->gun_id; const vec3 a = m->gun.pos(), b = m->spare.pos(); if (had && i > 20) { const bool swapped = now != held; worst = std::max(worst, swapped ? dist(b, gun) : dist(a, gun)); second = std::max(second, swapped ? 0.f : dist(b, other)); } gun = a; other = b; held = now; had = true; if (st.t < .58f) first = now; }
        CHECK(held != first && held != WeaponId::None, "he still holds the old gun, the %s", wdef(first).name);
    }
    std::printf("changing guns, also when the message about it was lost: a gun moves %.0f cm between two pictures at most, the one on his back %.0f cm\n", worst * 100, second * 100); CHECK(worst < .16f && second < .10f, "a gun jumps %.0f cm, the other one %.0f cm", worst * 100, second * 100);
}

// ---- helmets, parts of a broken shield: they fly, tumble and come to rest on the floor, not in it and not above it ----
static void pieces(Stage& st) {
    st.begin(); CollisionWorld w; w.statics.push_back(st.map.world.statics[0]); w.build(); Rng r(3); int awake = 0, stands = 0; f32 high = 0, low = 0, longest = 0;
    for (int i = 0; i < 300; i++) {
        const bool plate = i & 1; Tumble h; h.half = plate ? vec3{.31f, .34f, .067f} : vec3{.135f, .14f, .16f}; h.corner = plate ? .92f : .66f; h.hard = plate ? .55f : i % 4 ? 1.f : 0.f; h.at = {r.range(-2.f, 2.f), r.range(.4f, 1.8f), r.range(-2.f, 2.f)}; h.vel = {r.range(-3.f, 3.f), r.range(0.f, 3.f), r.range(-3.f, 3.f)}; h.spin = {r.range(-9.f, 9.f), r.range(-9.f, 9.f), r.range(-9.f, 9.f)}; h.turn = normalize(quat_yaw(r.range(-PI, PI)) * quat_axis({1, 0, 0}, r.range(-PI, PI)));
        f32 t = 0; while (t < 8 && !h.rests) { const f32 dt = i % 3 ? 1 / 60.f : 1 / 24.f; tumble(h, w, dt); t += dt; } awake += !h.rests; longest = std::max(longest, t);
        f32 y = 9; for (int c = 0; c < 8; c++) y = std::min(y, h.at.y + rotate(h.turn, vec3{c & 1 ? 1.f : -1.f, c & 2 ? 1.f : -1.f, c & 4 ? 1.f : -1.f} * (h.half * h.corner)).y); for (const vec3 q : {vec3{h.half.x, 0, 0}, vec3{0, h.half.y, 0}, vec3{0, 0, h.half.z}}) y = std::min(y, h.at.y - std::fabs(rotate(h.turn, q).y)); high = std::max(high, y - h.floor); low = std::min(low, y - h.floor);
        if (plate) stands += std::fabs(rotate(h.turn, {0, 0, 1}).y) < .85f;
    }
    std::printf("pieces: 300 helmets and parts of shields come to rest after %.1f s at the latest, %d not at all, at most %.1f cm above and %.1f cm in the floor; %d of 150 plates do not lie flat\n", longest, awake, high * 100, -low * 100, stands);
    CHECK(awake == 0, "%d never rest", awake); CHECK(high < .02f && low > -.02f, "%.1f cm above, %.1f cm in the floor", high * 100, -low * 100); CHECK(stands <= 3, "%d plates stand on their edge", stands);
}

// ---- damaged data ----
static void rubbish(Stage& st) {
    const f32 nan = std::nanf(""), inf = INFINITY; u32 seed = 1; auto rnd = [&] { seed = seed * 1664525u + 1013904223u; return seed >> 8; }; const f32 BAD[] = {nan, inf, -inf, 1e30f, -1e30f, 0.f, 1e-30f, -7.f};
    st.begin(); for (int i = 0; i < 24; i++) st.foe(i, (EnemyType)(i % (int)EnemyType::COUNT), {(f32)(i % 6) - 3, 0, (f32)(i / 6) - 2}, 0, i); for (int i = 1; i < 4; i++) st.mate(i, {(f32)i, 0, 4}, 0);
    st.script = [&](Stage& s) {
        for (int i = 0; i < 24; i++) { Enemy& e = s.s.enemies[i]; if (rnd() % 9) continue; const f32 bad = BAD[rnd() % 8]; switch (rnd() % 12) { case 0: e.pos.x = bad; break; case 1: e.vel.z = bad; break; case 2: e.yaw = bad; break; case 3: e.aim_pitch = bad; break; case 4: e.state_t = bad; break; case 5: e.gun = (WeaponId)(rnd() & 255); break; case 6: e.state = (EState)(rnd() & 31); break; case 7: e.type = (EnemyType)(rnd() & 31); break; case 8: e.rope_y = bad; break; case 9: e.flags = (u8)rnd(); break; case 10: e.goal = (i8)rnd(); break; default: e.pos = {0, 0, 0}; e.yaw = 0; e.vel = {}; e.state_t = 0; e.aim_pitch = 0; e.type = (EnemyType)(i % (int)EnemyType::COUNT); e.state = EState::Move; e.rope_y = 0; } }
        for (int i = 1; i < 4; i++) { Player& p = s.s.players[i]; if (rnd() % 5) continue; const f32 bad = BAD[rnd() % 8]; switch (rnd() % 12) { case 0: p.body.pos.y = bad; break; case 1: p.body.vel.x = bad; break; case 2: p.yaw = bad; break; case 3: p.act_t = bad; break; case 4: p.act_len = bad; break; case 5: p.act = (Act)(rnd() & 31); break; case 6: p.stance = (Stance)(rnd() & 15); break; case 7: p.weapons[0].id = (WeaponId)(rnd() & 255); break; case 8: p.reviving = (i8)rnd(); break; case 9: p.cart = (i8)rnd(); break; case 10: p.use_target = (i16)rnd(); break; default: p.body.pos = {(f32)i, 0, 4}; p.body.vel = {}; p.yaw = 0; p.act = Act::None; p.stance = Stance::Stand; p.weapons[0].id = WeaponId::Doorbuster; } }
        if (rnd() % 3 == 0) { SimEvent k{(Ev)(rnd() & 63), (i16)rnd(), (i16)rnd(), rnd()}; k.pos = {BAD[rnd() % 8], 0, 0}; k.dir = {BAD[rnd() % 8], 0, 1}; characters_event(k, s.s); }
    };
    int shown = 0; for (int i = 0; i < 1800; i++) { st.frame(i % 50 == 7 ? 0.f : i % 50 == 9 ? .4f : 1 / 100.f); for (int k = 0; k < 24; k++) if (const Person* p = person_shown(true, k)) shown += sound(*p); }
    st.script = nullptr; for (int i = 0; i < 24; i++) st.foe(i, EnemyType::Assault, {(f32)(i % 6) - 3, 0, (f32)(i / 6) - 2}, 0, i); for (int i = 1; i < 4; i++) st.mate(i, {(f32)i, 0, 4}, 0); for (int i = 0; i < 60; i++) st.frame(1 / 60.f); int well = 0; for (int k = 0; k < 24; k++) if (const Person* p = person_shown(true, k)) well += sound(*p); for (int k = 1; k < 4; k++) if (const Person* p = person_shown(false, k)) well += sound(*p);
    std::printf("damaged data for 18 seconds: nothing broke (%d sound poses meanwhile), and afterwards %d of 27 people are fine again\n", shown, well); CHECK(well == 27, "%d of 27", well);
}

// ---- time ----
static void load(Stage& st) {
    auto measure = [&](const char* n, int people, f32 r0, f32 step, f64 limit) {
        st.begin(); for (int i = 0; i < people; i++) { constexpr EnemyType T[] = {EnemyType::Looter, EnemyType::Assault, EnemyType::Riot, EnemyType::Handler, EnemyType::Specialist, EnemyType::Marksman, EnemyType::Paratrooper, EnemyType::Heavy}; st.foe(i, T[i % 8], {}, 0, i); } const bool far = r0 > 20; st.follow = false; st.v.eye = {0, 1.66f, far ? 0.f : r0 + step * (f32)people + 1}; st.v.rot = {};
        st.script = [=](Stage& s) { for (int i = 0; i < people; i++) { Enemy& e = s.s.enemies[i]; const f32 r = r0 + step * (f32)i, w = (i & 1 ? 1.f : -1.f) * (1.4f + .1f * (f32)(i % 20)) / r, c = (f32)i + s.t * w * (far ? 2.f : 1.f), a = far ? PI + .5f * std::sin(c) : c; const vec3 at{std::sin(a) * r, 0, std::cos(a) * r}; e.vel = s.t > .05f ? (at - e.pos) / TICK : vec3{}; e.pos = at; e.yaw = yaw_from_dir(e.vel); e.aim_yaw = wrap_pi(e.yaw + .4f); e.state = i % 3 ? EState::Fire : EState::Reload; e.state_t = std::fmod(s.t + (f32)i * .1f, 2.4f); if (i % 3 && (s.s.tick + (u32)i) % 7 == 0) e.shot_seq++; } };
        std::vector<f64> ms; for (int i = 0; i < 120; i++) st.frame(1 / 144.f);
        for (int i = 0; i < 700; i++) { st.frame(1 / 144.f); ms.push_back(st.ms); } std::sort(ms.begin(), ms.end()); f64 sum = 0; for (f64 m : ms) sum += m;
        std::printf("  %-34s %.3f ms on average, %.3f ms in the middle, %.3f ms in 99 of 100 pictures\n", n, sum / (f64)ms.size(), ms[ms.size() / 2], ms[ms.size() * 99 / 100]); CHECK(sum / (f64)ms.size() < limit, "%s: %.3f ms", n, sum / (f64)ms.size());
    };
    std::puts("time of characters_draw on one core, everybody runs and shoots or reloads:"); measure("30 people around the camera", 30, 1.5f, .28f, 1.0); measure("64 people around the camera", 64, 1.5f, .16f, 2.2); measure("30 people 43 to 60 m away, in view", 30, 43, .57f, .5);
}

int main(int argc, char** argv) {
    start_data(); if (!rig()) { std::puts("no person"); return 1; } static Stage st; st.open("test"); const std::string only = argc > 1 ? argv[1] : ""; auto want = [&](const char* n) { return only.empty() || only == n; };
    const std::pair<const char*, std::function<void()>> parts[] = {{"feet", [&] { feet(st); }}, {"dodges", [&] { dodges(st); }}, {"floor", [&] { if (vfs_exists("map/store.bfmap")) { uneven(); } }}, {"stairs", [&] { if (vfs_exists("map/store.bfmap")) stairs(); }}, {"ladders", [&] { if (vfs_exists("map/store.bfmap")) ladders(); }}, {"spares", [&] { spares(st); }}, {"whole", [&] { whole(st); }}, {"guns", [&] { guns(st); }}, {"hands", [&] { hands(st); sets_down(st); }}, {"newer", [&] { newer(st); }}, {"heads", [&] { heads(st); }}, {"hits", [&] { hits(st); }}, {"smooth", [&] { std::puts("smooth:"); smooth(st); any_order(st); }}, {"bodies", [&] { bodies(st); falls(st); dogs(st); }}, {"legs", [&] { legs(st); last_hits(st); }}, {"plate", [&] { plate(st); }}, {"scanner", [&] { scanner(st); }}, {"pieces", [&] { pieces(st); }}, {"armor", [&] { armor(st); }}, {"rubbish", [&] { rubbish(st); }}, {"load", [&] { load(st); }}};
    for (const auto& [n, f] : parts) if (want(n)) f();
    if (g_fail) { std::printf("test_client_characters: %d of %d checks FAILED\n", g_fail, g_checks); return 1; } std::printf("test_client_characters ok (%d checks)\n", g_checks); return 0;
}
