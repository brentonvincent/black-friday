// The controller in the hands of the player: what its buttons mean (short, long, only one of them), sticks, and how well a scripted human hand points with it. No window and no graphics card.
//   test_client_pad            every check
//   test_client_pad points     the table: how quickly the hand points at things, mouse against stick
#include "client/pad_hand.h"
#include "game/rules.h"
#include "game/map.h"
#include <SDL3/SDL_scancode.h>
#include <cstdio>
#include <cstring>
using namespace bf;
static int failed = 0, checks = 0;
#define CHECK(x, ...) do { checks++; if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
constexpr int A = CODE_PAD, B = CODE_PAD + 1, X = CODE_PAD + 2, Y = CODE_PAD + 3, VIEW = CODE_PAD + 4, L3 = CODE_PAD + 7, R3 = CODE_PAD + 8, LB = CODE_PAD + 9, RB = CODE_PAD + 10, UP = CODE_PAD + 11, DOWN = CODE_PAD + 12, LEFT = CODE_PAD + 13, RIGHT = CODE_PAD + 14, LT = CODE_PAD_LT, RT = CODE_PAD_RT;

// ---- a player with a controller, without a match around him ----
struct Desk {
    Controls c; Settings cfg; InputFrame in; PlayerCmd q; Sim* s = nullptr; Player alone; int fps = 60; u32 pressed = 0; bool hands = true; f32 dt() const { return 1.f / (f32)fps; }
    explicit Desk(int f = 60) : fps(f) { cfg.pad = in.pad.on = in.pad.found = in.pad.last = true; alone.active = true; } Player& p() { return s ? s->players[0] : alone; }
    void frame(int n = 1) { while (n--) { in.pad_codes(dt()); pad_buttons(c.pad, in, cfg, s, 0, hands, dt()); if (hands) { q = controls_read(c, in, cfg, p(), dt(), s, 0); pressed |= q.pressed; } in.begin(); } }
    void put(int code, bool on) { if (code == LT) in.pad.lt = on; else if (code == RT) in.pad.rt = on; else in.key(code, on); }
    u32 tap(int code, f32 seconds) { pressed = 0; put(code, true); frame(std::max(1, (int)std::lround(seconds * (f32)fps))); put(code, false); frame(2); return pressed; }          // everything that was pressed on the way
};
// A match around him: one enemy 10 m ahead, light everywhere. The player stands at 0 and looks along -z.
struct Scene1 { std::unique_ptr<Sim> s = std::make_unique<Sim>(); Desk d; Enemy& e; Player& p;
    explicit Scene1(int fps = 60) : d(fps), e(s->enemies[0]), p(s->players[0]) { d.s = s.get(); for (auto& z : s->zones) z.level = 1; p.active = true; p.weapons[0].id = WeaponId::AssemblyRequired; p.weapons[0].mag = 30; p.eye = 1.64f; e.id = 7; e.type = EnemyType::Assault; e.state = EState::Move; e.hp = e.hp_max = 100; e.pos = {0, 0, -10}; look(0, e.pos + vec3{0, 1.24f, 0}); }
    void look(f32 beside, vec3 at) { const vec3 q = at - p.eye_pos(); d.c.yaw = yaw_from_dir(q) + beside * DEG; d.c.pitch = pitch_from_dir(q); d.c.pad.help = {}; } f32 off() const { const vec3 q = e.pos + vec3{0, edef(e.type).height * .68f, 0} - p.eye_pos(); return wrap_pi(d.c.yaw - yaw_from_dir(q)) / DEG; }
    void frame(int n = 1) { while (n--) { d.frame(); p.yaw = d.c.yaw; p.pitch = d.c.pitch; } }
    void wall(f32 z) { Obb b; b.center = {0, 1.5f, z}; b.half = {6, 3, .1f}; b.flags = COL_BLOCKS_SIGHT | COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE; s->world.dynamics.push_back(b); }
};

// ---- buttons ----
static void default_buttons() {                                 // the table of the job page, one by one. Without a match around him there is nothing to be ready for and no sentry gun in the bag: then the short one answers at once
    struct Row { int code; u32 quick; const char* what; }; static const Row T[] = {{LT, BTN_ADS, "LT"}, {RT, BTN_FIRE, "RT"}, {A, BTN_JUMP, "A"}, {B, BTN_CROUCH, "B"}, {X, BTN_RELOAD, "X"}, {Y, BTN_WEAPON_NEXT, "Y"}, {LB, BTN_CLAYMORE, "LB"}, {RB, BTN_FRAG, "RB"}, {L3, BTN_SPRINT, "L3"}, {R3, BTN_MELEE, "R3"}, {LEFT, BTN_CALLIN_Q, "left"}, {RIGHT, BTN_CALLIN_E, "right"}, {UP, BTN_MEDKIT, "up"}, {DOWN, BTN_LIGHT, "down"}, {VIEW, BTN_PING, "View"}};
    for (const int fps : {30, 60, 144, 300}) for (const Row& r : T) for (const f32 held : {.02f, .10f, .18f}) { Desk d(fps); const u32 got = d.tap(r.code, held); CHECK(got == r.quick, "%s for %.2f s at %d fps: %x instead of %x", r.what, held, fps, got, r.quick); }
    for (const Row& r : T) if (r.code != DOWN && r.code != UP && r.code != VIEW) { Desk d; d.put(r.code, true); d.frame(); CHECK(d.q.pressed & r.quick, "%s has to answer in the first frame", r.what); }
    for (const Row& r : T) { Desk d; d.cfg.pad = d.in.pad.on = false; CHECK(d.tap(r.code, .1f) == 0, "%s does something although nobody has said yes", r.what); }
}
static void two_on_a_button() {
    for (const int fps : {30, 60, 144, 300}) {
        const auto n = [&](f32 s) { return (int)std::lround(s * (f32)fps); };
        { Scene1 c(fps); c.s->wave.phase = Phase::Prep; CHECK(c.d.tap(Y, .10f) == BTN_WEAPON_NEXT, "Y short in a break: %x", c.d.pressed); CHECK(c.d.tap(Y, .40f) == BTN_READY, "Y long in a break: %x", c.d.pressed); c.d.put(Y, true); c.frame(n(.30f)); CHECK(c.d.q.down & BTN_READY && !(c.d.q.down & BTN_WEAPON_NEXT), "ready has to stay down: %x", c.d.q.down); c.frame(n(1)); CHECK(c.d.q.down & BTN_READY, "ready ends by itself"); c.d.put(Y, false); c.frame(2); CHECK(!(c.d.q.down & BTN_READY), "ready stays"); }
        { Scene1 c(fps); c.s->wave.phase = Phase::Fight; c.d.put(Y, true); c.frame(); CHECK(c.d.q.pressed & BTN_WEAPON_NEXT, "in a fight Y switches guns at once"); }
        { Scene1 c(fps); c.p.sentries = 1; c.p.claymores = 1; CHECK(c.d.tap(LB, .1f) == BTN_CLAYMORE, "LB short: %x", c.d.pressed); CHECK(c.d.tap(LB, .4f) == BTN_SENTRY, "LB long: %x", c.d.pressed); c.p.sentries = 0; c.d.put(LB, true); c.frame(); CHECK(c.d.q.pressed & BTN_CLAYMORE, "without a sentry gun LB is the claymore at once"); }
        { Scene1 c(fps); c.d.put(X, true); c.frame(); CHECK(c.d.q.pressed & BTN_RELOAD, "with nothing in reach X reloads at once"); }
        { Scene1 c(fps); static const MapData& map = *[] { auto* m = new MapData; map_make_test(*m); return m; }(); log_set_level(LogLevel::Warn); sim_init(*c.s, map, 1, true); sim_add_player(*c.s, "Test"); c.p.body.pos = {0, 0, 0}; for (Pickup& q : c.s->pickups) q = {}; c.s->pickups[0].kind = PickupKind::Gun; c.s->pickups[0].id = 3; c.s->pickups[0].ttl = 60; c.s->pickups[0].gun.id = WeaponId::NightShift; c.s->pickups[0].pos = c.p.body.pos + vec3{0, .1f, -1.1f}; c.d.c.pitch = c.p.pitch = -50 * DEG; c.d.c.yaw = c.p.yaw = 0; const int t = sim_use_target(*c.s, 0); CHECK(t >= USE_PICKUP, "the gun on the floor is out of reach, the test is wrong: %d", t);
            CHECK(c.d.tap(X, .1f) == BTN_RELOAD, "X short over a gun: %x", c.d.pressed); CHECK(c.d.tap(X, .5f) == BTN_USE, "X long over a gun: %x", c.d.pressed); c.d.put(X, true); c.frame(n(.5f)); CHECK(c.d.q.down & BTN_USE && !(c.d.q.down & BTN_RELOAD), "use has to stay down"); c.d.put(X, false); c.frame(2); CHECK(!(c.d.q.down & BTN_USE), "use stays"); }
        { ui_env().radio.here = true; Scene1 c(fps); c.p.medkits = 1; CHECK(c.d.tap(UP, .1f) == BTN_MEDKIT, "up short"); c.d.pressed = 0; c.d.put(UP, true); c.frame(n(.15f)); CHECK(!controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "the radio opens too early"); c.frame(n(.2f)); bool all = true; for (int i = 0; i < fps; i++) { c.d.in.pad_codes(c.d.dt()); pad_buttons(c.d.c.pad, c.d.in, c.d.cfg, c.s.get(), 0, true, c.d.dt()); all &= controls_held(c.d.c, c.d.in, c.d.cfg, "radio"); c.d.in.begin(); } CHECK(all && !(c.d.pressed & BTN_MEDKIT), "the radio is open as long as he holds it, and nobody eats a medkit"); c.d.put(UP, false); c.frame(2); CHECK(!controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "the radio stays open"); ui_env().radio.here = false; }
        { ui_env().radio.here = true; Scene1 c(fps); c.p.medkits = 1; c.p.health = 40; c.d.put(UP, true); c.frame(); CHECK(c.d.q.pressed & BTN_MEDKIT, "hurt and with a medkit: up heals at once"); bool talks = false; for (int i = 0; i < n(1.f); i++) { c.frame(); talks |= controls_held(c.d.c, c.d.in, c.d.cfg, "radio"); } CHECK(!talks, "and it does not talk, however long he presses"); c.d.put(UP, false); c.frame(2);
          c.p.medkits = 0; c.d.pressed = 0; c.d.put(UP, true); c.frame(n(.4f)); CHECK(controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "hurt without a medkit he can talk"); c.d.put(UP, false); c.frame(2);
          c.p.medkits = 1; c.p.stance = Stance::Downed; c.d.put(UP, true); c.frame(n(.4f)); CHECK(controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "on the floor a medkit does not help, talking does"); c.d.put(UP, false); c.frame(2); ui_env().radio.here = false; }
        { Scene1 c(fps); auto menu = [&](f32 s) { for (int i = 0; i < n(s); i++) { c.d.in.pad_codes(c.d.dt()); pad_buttons(c.d.c.pad, c.d.in, c.d.cfg, c.s.get(), 0, false, c.d.dt()); c.d.in.begin(); } return controls_held(c.d.c, c.d.in, c.d.cfg, "radio"); };
          c.d.put(UP, true); CHECK(!menu(.12f), "in the lobby a short press belongs to the menu"); CHECK(menu(.3f), "held, it talks in the lobby, too"); c.d.put(UP, false); CHECK(!menu(.05f), "and stops when he lets go"); c.d.put(A, true); CHECK(!menu(.5f), "no other button talks"); c.d.put(A, false); }
        { Scene1 c(fps); c.d.put(VIEW, true); c.frame(n(.5f)); CHECK(c.d.c.score, "View long: the scoreboard"); c.d.put(VIEW, false); c.frame(2); CHECK(!c.d.c.score, "the scoreboard stays"); }
        { Scene1 c(fps); int down = 0; c.d.put(DOWN, true); c.frame(); c.d.put(DOWN, false); f32 t = 0; for (int i = 0; i < n(.3f); i++) { c.frame(); if (c.d.q.down & BTN_LIGHT) { down++; t += c.d.dt(); } } CHECK(down && t > .5f / 60, "a very short tap lasts %.4f s, the rules may miss it", t); }
    }
}
static void own_buttons() {                                     // what he has chosen himself
    Desk d; d.cfg.pads["jump"] = R3; d.cfg.pads["melee"] = A + PAD_LONG; d.cfg.pads["ready"] = 0; CHECK(d.tap(R3, .1f) == BTN_JUMP, "jump on R3: %x", d.pressed); CHECK(d.tap(A, .4f) == BTN_MELEE, "a long press with nothing on the short one: %x", d.pressed); d.put(A, true); d.frame(); CHECK(d.q.pressed & BTN_MELEE, "alone on its button it answers at once, however it was chosen"); d.put(A, false); d.frame(2);
    for (int l = 0; l < (int)pad_layouts().size(); l++) { Desk e; pad_layout_set(e.cfg, l); for (const auto& [id, bit] : {std::pair{"fire", BTN_FIRE}, std::pair{"aim", BTN_ADS}, std::pair{"jump", BTN_JUMP}, std::pair{"frag", BTN_FRAG}, std::pair{"melee", BTN_MELEE}}) { const int code = pad_for(e.cfg, id) & (PAD_LONG - 1); CHECK(e.tap(code, .1f) & bit, "layout %d: %s", l, id); }
        e.in.pad.left = {0, 1}; e.frame(); const f32 walk = e.q.move_y; const f32 was = e.c.pitch; e.frame(10); CHECK(e.cfg.pad_swap ? walk == 0 && e.c.pitch > was : walk > .9f && e.c.pitch == was, "layout %d: the left stick walks %.2f and looks %.3f", l, walk, e.c.pitch - was); }
}
static void walking() {
    { Desk d; d.in.pad.left = {0, .08f}; d.frame(30); CHECK(d.q.move_x == 0 && d.q.move_y == 0, "a stick that hangs a little walks"); d.in.pad.left = {0, 1}; d.frame(); CHECK(std::fabs(d.q.move_y - 1) < .01f, "ahead %.2f", d.q.move_y); d.in.pad.left = {.7f, .7f}; d.frame(); CHECK(std::fabs(std::sqrt(d.q.move_x * d.q.move_x + d.q.move_y * d.q.move_y) - 1) < .02f && d.q.move_x > .6f, "diagonal"); d.in.pad.left = {0, .5f}; d.frame(); CHECK(d.q.move_y > .2f && d.q.move_y < .7f, "half the way is %.2f", d.q.move_y); d.in.pad.left = {}; d.in.key(SDL_SCANCODE_W, true); d.frame(); CHECK(d.q.move_y == 1, "the keyboard works beside it"); }
    // the left stick pressed: he runs until he stops
    Desk d; d.in.pad.left = {0, 1}; d.frame(5); CHECK(!(d.q.down & BTN_SPRINT), "he runs by himself"); d.tap(L3, .08f); d.frame(120); CHECK(d.q.down & BTN_SPRINT, "he has to run on"); d.in.pad.left = {.3f, .9f}; d.frame(30); CHECK(d.q.down & BTN_SPRINT, "a small bend ends it"); d.in.pad.left = {}; d.frame(20); d.in.pad.left = {0, 1}; d.frame(5); CHECK(!(d.q.down & BTN_SPRINT), "after a stop he runs again by himself");
    d.tap(L3, .08f); d.put(LT, true); d.frame(3); CHECK(!(d.q.down & BTN_SPRINT) && d.q.down & BTN_ADS, "aiming ends it"); d.put(LT, false); d.frame(10); CHECK(!(d.q.down & BTN_SPRINT), "after aiming he runs again by himself"); d.tap(L3, .08f); d.put(RT, true); d.frame(3); CHECK(!(d.q.down & BTN_SPRINT), "firing ends it"); d.put(RT, false);
    d.frame(5); d.tap(L3, .08f); d.alone.stance = Stance::Slide; d.tap(B, .05f); d.alone.stance = Stance::Stand; d.frame(20); CHECK(d.q.down & BTN_SPRINT, "after a slide he runs on"); d.cfg.pad = d.in.pad.on = false; d.frame(12); CHECK(!(d.q.down & BTN_SPRINT), "without the controller he still runs");
    // crouch: down, and up again. On a ladder he slides as long as he holds it
    Desk k; k.tap(B, .1f); k.frame(30); CHECK(k.q.down & BTN_CROUCH, "he has to stay down"); k.tap(B, .1f); k.frame(5); CHECK(!(k.q.down & BTN_CROUCH), "he has to stand up"); k.cfg.hold_crouch = true; k.tap(B, .1f); k.frame(5); CHECK(k.q.down & BTN_CROUCH, "on the controller it is always a switch"); k.tap(A, .05f); k.frame(3); CHECK(!(k.q.down & BTN_CROUCH), "a jump stands up");
    k.alone.stance = Stance::Climb; k.put(B, true); k.frame(20); CHECK(k.q.down & BTN_CROUCH, "on a ladder: slides while held"); k.put(B, false); k.frame(3); CHECK(!(k.q.down & BTN_CROUCH), "on a ladder: he has to stop");
    // aim twice is the knife of the mouse only
    Desk m; u32 all = 0; for (int i = 0; i < 6; i++) all |= m.tap(LT, .06f); CHECK(!(all & BTN_MELEE), "aiming twice stabs on a controller"); for (int i = 0; i < 2; i++) { m.in.key(CODE_MOUSE + 3, true); m.frame(3); all |= m.q.pressed; m.in.key(CODE_MOUSE + 3, false); m.frame(2); } m.pressed = 0; for (int i = 0; i < 2; i++) { m.in.key(CODE_MOUSE + 3, true); m.frame(3); m.in.key(CODE_MOUSE + 3, false); m.frame(2); } CHECK(m.pressed & BTN_MELEE, "aiming twice with the mouse stabs"); m.cfg.aim_twice = false; m.frame(60); m.pressed = 0; for (int i = 0; i < 3; i++) { m.in.key(CODE_MOUSE + 3, true); m.frame(3); m.in.key(CODE_MOUSE + 3, false); m.frame(2); } CHECK(!(m.pressed & BTN_MELEE), "switched off it still stabs");
    // sprint on a key, held or as a switch
    Desk q; q.cfg.hold_sprint = false; q.in.key(SDL_SCANCODE_W, true); q.frame(3); q.in.key(SDL_SCANCODE_LSHIFT, true); q.frame(3); q.in.key(SDL_SCANCODE_LSHIFT, false); q.frame(60); CHECK(q.q.down & BTN_SPRINT, "one press of the key has to be enough"); q.in.key(SDL_SCANCODE_W, false); q.frame(20); q.in.key(SDL_SCANCODE_W, true); q.frame(3); CHECK(!(q.q.down & BTN_SPRINT), "it has to end when he stops");
}
static void menus() {
    // what is still held when a menu closes belongs to the menu
    Desk d; d.hands = false; d.put(A, true); d.put(RT, true); d.frame(5); d.hands = true; d.pressed = 0; d.frame(20); CHECK(!d.pressed && !(d.q.down & (BTN_JUMP | BTN_FIRE)), "A chose something in a menu, and now he jumps: %x", d.pressed); d.put(A, false); d.put(RT, false); d.frame(2); CHECK(d.tap(A, .05f) == BTN_JUMP, "afterwards A has to jump again");
    InputFrame in; in.height = 1080; in.mouse = {500, 400}; in.pad.found = in.pad.on = in.pad.last = true; auto ui = [&](std::initializer_list<int> codes) { in.begin(); for (int c : codes) in.key(c, true); const UiInput u = controls_ui(in, true); for (int c : codes) in.key(c, false); return u; };
    CHECK(ui({A}).enter && ui({B}).back && ui({LB}).prev && ui({RB}).next && ui({UP}).up && ui({DOWN}).down_key && ui({LEFT}).left && ui({RIGHT}).right && ui({CODE_PAD_LS}).up && ui({CODE_PAD_LS + 1}).down_key && ui({CODE_PAD_LS + 2}).left && ui({CODE_PAD_LS + 3}).right, "a button is missing in the menus"); CHECK(ui({A}).pad && ui({A}).mouse.x < 0, "the mouse has to be gone"); in.pad.last = false; CHECK(!ui({}).pad && ui({}).mouse.x == 500, "the mouse has to be back");
    in.pad.right = {0, 1}; f32 w = 0; for (int i = 0; i < 60; i++) { in.begin(); w += controls_ui(in, true, 1 / 60.f).wheel; } CHECK(w > 6 && w < 16, "the right stick scrolls %.1f notches a second", w); in.pad.right = {0, .2f}; CHECK(controls_ui(in, true, .1f).wheel == 0, "a stick at rest scrolls"); in.pad.right = {};
    in.pad.on = false; const UiInput u = ui({A, DOWN}); CHECK(!u.enter && !u.down_key && std::count(u.keys_pressed.begin(), u.keys_pressed.end(), A) == 1, "nobody has said yes: the menu may see the button, but it does nothing");
}

// ---- the sticks ----
static f32 turned(f32 r, f32 seconds, int fps, f32 ads = 0, void (*with)(Settings&) = nullptr, vec2 dir = {1, 0}) { Desk d(fps); if (with) with(d.cfg); d.alone.ads = ads; d.in.pad.right = dir * r; f32 sum = 0; for (int i = 0; i < (int)std::lround(seconds * (f32)fps); i++) { const f32 y = d.c.yaw, p = d.c.pitch; d.frame(); sum += dir.x != 0 ? -wrap_pi(d.c.yaw - y) : d.c.pitch - p; } return sum / DEG; }
static void looking() {
    for (f32 r = 0; r <= .12f; r += .01f) for (const f32 a : {0.f, .7f, 2.f, 3.9f}) { Desk d; d.in.pad.right = vec2{std::cos(a), std::sin(a)} * r; d.frame(600); CHECK(d.c.yaw == 0 && d.c.pitch == 0, "a stick at rest (%.2f) moves the view by %.3f degrees in ten seconds", r, length(vec2{d.c.yaw, d.c.pitch}) / DEG); }
    f32 last = 0; for (f32 r = .13f; r <= 1; r += .01f) { const f32 v = turned(r, .25f, 60); CHECK(v >= last - 1e-3f, "at %.2f it turns slower than before", r); last = v; } const f32 half = turned(.5f, .25f, 60) / turned(1, .25f, 60), first = turned(.16f, 1, 60); CHECK(half > .10f && half < .35f, "half the way is %.0f%% of the speed", half * 100); CHECK(first > .3f && first < 6, "the first bit turns %.1f degrees a second", first);
    for (const f32 r : {.4f, .8f, 1.f}) { const f32 a = turned(r, 1, 60); for (const int fps : {30, 144, 300}) CHECK(std::fabs(turned(r, 1, fps) - a) < a * .03f, "%.1f: %.1f degrees at 60 fps, %.1f at %d", r, a, turned(r, 1, fps), fps); }
    f32 t = 0; { Desk d(300); d.in.pad.right = {1, 0}; f32 sum = 0; for (; sum < PI && t < 5; t += d.dt()) { const f32 y = d.c.yaw; d.frame(); sum += std::fabs(wrap_pi(d.c.yaw - y)); } } std::printf("  round to a dog behind him: %.2f s for half a turn, %.0f degrees a second at the edge, half the way is %.0f%% of it\n", t, turned(1, 3, 60) - turned(1, 2, 60), half * 100); CHECK(t < .75f, "half a turn takes %.2f s", t);
    CHECK(turned(1, 1, 60, 1) < turned(1, 1, 60) * .6f, "aiming has to be slower"); { Scene1 c; c.p.ads = 1; c.p.weapons[0].attach = ATT_SCOPE; c.e = Enemy{}; const f32 z = player_zoom(c.p); c.d.in.pad.right = {1, 0}; c.frame(12); const f32 y = c.d.c.yaw; c.frame(6); const f32 with = std::fabs(wrap_pi(c.d.c.yaw - y)); c.p.weapons[0].attach = 0; const f32 z0 = player_zoom(c.p); c.d.c.pad.edge = 0; c.d.c.yaw = 0; c.frame(12); const f32 y2 = c.d.c.yaw; c.frame(6); const f32 without = std::fabs(wrap_pi(c.d.c.yaw - y2)); CHECK(z > z0 && std::fabs(without / with - z / z0) < .12f * z / z0, "scope %.1fx against %.1fx, but the view turns only %.2f times slower", z, z0, without / with); }
    CHECK(std::fabs(turned(.6f, 1, 60, 0, [](Settings& s) { s.pad_sens = 2; }) / turned(.6f, 1, 60) - 2) < .05f, "speed 2"); CHECK(turned(.6f, .3f, 60, 0, [](Settings& s) { s.pad_invert = true; }, {0, 1}) < 0 && turned(.6f, .3f, 60, 0, nullptr, {0, 1}) > 0, "up and down the other way round"); CHECK(std::fabs(turned(.6f, .3f, 60, 0, [](Settings& s) { s.pad_sens_up = .5f; }, {0, 1}) / turned(.6f, .3f, 60, 0, nullptr, {0, 1}) - .5f) < .03f, "speed up and down");
    { Desk d; d.in.pad.right = {0, 1}; d.frame(400); CHECK(std::fabs(d.c.pitch - 89 * DEG) < .01f, "straight up is %.1f", d.c.pitch / DEG); d.in.pad.right = {1, .05f}; const f32 was = d.c.pitch = 0; d.frame(20); CHECK(std::fabs(d.c.pitch - was) < 1.2f * DEG, "a quick turn to the side does not stay level: %.1f degrees", (d.c.pitch - was) / DEG); }
}

// ---- the aim help ----
// The same thumbs twice, once with the help and once without: how far do the two views get apart? 0 = the help has done nothing at all, not even a little.
template <class Set, class Thumbs> static f32 helped(u8 help, Set&& set, Thumbs&& thumbs, int frames = 90) {
    Scene1 a, b; a.d.cfg.pad_help = help; b.d.cfg.pad_help = 0; set(a); set(b); f32 most = 0; for (int i = 0; i < frames; i++) { thumbs(a, i); thumbs(b, i); a.frame(); b.frame(); most = std::max(most, std::fabs(wrap_pi(a.d.c.yaw - b.d.c.yaw)) + std::fabs(a.d.c.pitch - b.d.c.pitch)); } return most / DEG;
}
static void aim_help() {
    const auto beside3 = [](Scene1& c) { c.look(3, c.e.pos + vec3{0, 1.24f, 0}); }; const auto walk_by = [](Scene1& c, int i) { c.e.vel = {3, 0, 0}; c.e.pos.x += 3 / 60.f; c.d.in.pad.right = {i < 45 ? .35f : -.25f, .05f}; c.d.in.pad.lt = i > 20 && i < 70; };
    for (const u8 k : {1, 2}) {
        const auto with = [&](auto&& change) { return helped(k, [&](Scene1& c) { beside3(c); change(c); }, walk_by); };
        CHECK(with([](Scene1&) {}) > .5f, "help %d does nothing for somebody in plain sight", k);
        const auto never = [&](const char* what, auto&& change) { const f32 v = with(change); CHECK(v == 0, "help %d: %s, but the view moves %.3f degrees", k, what, v); };
        never("a wall stands between them", [](Scene1& c) { c.wall(-5); }); never("smoke lies between them", [](Scene1& c) { c.s->smokes[0].pos = {0, 1.2f, -5}; c.s->smokes[0].t = 2; c.s->smokes[0].life = 20; c.s->smokes[0].radius = 4; });
        never("it is dark", [](Scene1& c) { for (auto& z : c.s->zones) z.level = 0; }); never("it is a friend", [](Scene1& c) { c.e.team = TEAM_PLAYERS; }); never("it is another player", [](Scene1& c) { Player& o = c.s->players[1]; o.active = true; o.body.pos = c.e.pos; c.e = Enemy{}; });
        never("he is dead", [](Scene1& c) { c.e.state = EState::Dead; }); never("he is dying", [](Scene1& c) { c.e.state = EState::Dying; }); never("the dog is knocked out", [](Scene1& c) { c.e.type = EnemyType::RoboDog; c.e.state = EState::Knocked; }); never("he is 120 m away", [](Scene1& c) { c.e.pos.z = -120; c.look(.2f, c.e.pos + vec3{0, 1.24f, 0}); });
        never("the player lies on the floor", [](Scene1& c) { c.p.stance = Stance::Downed; }); never("he uses the mouse", [](Scene1& c) { c.d.in.pad.last = false; });
        CHECK(with([](Scene1& c) { for (auto& z : c.s->zones) z.level = 0; c.e.flags |= EF_LIGHT_ON; }) > .5f, "help %d: he carries a light in the dark, anybody would see him", k);
        // Hands off the sticks: whatever runs by, the view stays where it is.
        CHECK(helped(k, beside3, [](Scene1& c, int) { c.e.pos.x += 4 / 60.f; }) == 0, "help %d turns the view by itself", k); CHECK(helped(k, [](Scene1& c) { c.look(0, c.e.pos + vec3{0, 1.24f, 0}); }, [](Scene1& c, int) { c.e.pos.x += 4 / 60.f; }) == 0, "help %d follows by itself", k);
        // Taking aim beside him.
        for (const int fps : {30, 60, 144, 300}) for (const f32 off : {-3.f, 3.f, 14.f}) { Scene1 c(fps); c.d.cfg.pad_help = k; c.look(off, c.e.pos + vec3{0, 1.24f, 0}); f32 fast = 0; c.d.in.pad.lt = 1; for (int i = 0; i < fps * 6 / 10; i++) { const f32 y = c.d.c.yaw, p = c.d.c.pitch; c.p.ads = std::min(1.f, c.p.ads + c.d.dt() / .2f); c.frame(); fast = std::max(fast, length(vec2{wrap_pi(c.d.c.yaw - y), c.d.c.pitch - p}) / c.d.dt() / DEG); }
            const f32 left = std::fabs(c.off()); if (std::fabs(off) > 10) CHECK(left > std::fabs(off) - .01f, "help %d at %d fps turns to somebody %.0f degrees away", k, fps, off); else CHECK(left < (k == 1 ? 2.2f : 1.9f) && c.off() * off > -.2f, "help %d at %d fps: %.1f degrees beside him, after taking aim still %.2f", k, fps, off, left); CHECK(fast <= (k == 1 ? 91.f : 131.f), "help %d turns %.0f degrees a second", k, fast); }
        // Away from him: whoever wants to leave gets away.
        f32 t[2]; for (int i = 0; i < 2; i++) { Scene1 c; c.d.cfg.pad_help = i ? k : 0; c.look(0, c.e.pos + vec3{0, 1.24f, 0}); c.frame(30); c.d.in.pad.right = {1, 0}; int n = 0; while (std::fabs(c.off()) < 25 && n < 200) { c.frame(); n++; } t[i] = (f32)n / 60; } CHECK(t[1] <= t[0] * 1.2f + .02f, "help %d holds him: %.2f s instead of %.2f to get away", k, t[1], t[0]);
        // Somebody runs past at full speed, the thumb does nothing but rest beside the dead zone: the view goes along, but slower than he.
        { Scene1 c; c.d.cfg.pad_help = k; c.look(0, c.e.pos + vec3{0, 1.24f, 0}); c.d.in.pad.left = {.5f, 0}; f32 fast = 0; const f32 y0 = c.d.c.yaw; const vec3 from = c.e.pos; for (int i = 0; i < 60; i++) { c.e.pos.x += 5 / 60.f; const f32 y = c.d.c.yaw; c.frame(); fast = std::max(fast, std::fabs(wrap_pi(c.d.c.yaw - y)) * 60 / DEG); } const f32 his = std::fabs(wrap_pi(yaw_from_dir(c.e.pos) - yaw_from_dir(from))); CHECK(fast <= 55.5f && std::fabs(wrap_pi(c.d.c.yaw - y0)) < his * .5f, "help %d follows with %.0f degrees a second, %.0f%% of his way", k, fast, std::fabs(wrap_pi(c.d.c.yaw - y0)) / his * 100); }
        // A dog at his feet fills half the picture: there the help must not hold the view.
        { Scene1 c; c.d.cfg.pad_help = k; c.e.type = EnemyType::Dog; c.e.pos = {0, 0, -1}; c.look(0, c.e.pos + vec3{0, .4f, 0}); c.frame(30); c.d.in.pad.right = {-.5f, 0}; const f32 y = c.d.c.yaw; c.frame(30); const f32 a = std::fabs(wrap_pi(c.d.c.yaw - y)); Scene1 f; f.d.in.pad.right = {-.5f, 0}; f.d.cfg.pad_help = 0; f.frame(30); f.d.c.pad.edge = 0; const f32 y2 = f.d.c.yaw; f.frame(30); const f32 b = std::fabs(wrap_pi(f.d.c.yaw - y2)); CHECK(a > b * .90f, "help %d holds the view on a dog at his feet: %.1f instead of %.1f degrees", k, a / DEG, b / DEG); }
    }
}

// ---- what he feels ----
static void rumble() {
    auto s = std::make_unique<Sim>(); Player& p = s->players[0]; p.active = true; Settings cfg; const auto run = [&](const SimEvent& e, f32 strength = 1, bool feels = true) { cfg.pad_rumble = strength; PadFeel f; pad_feel(f, e, *s, 0); vec3 o{}; for (int i = 0; i < 300; i++) { const vec2 v = pad_feel_frame(f, cfg, feels, 1 / 300.f); if (v.x + v.y > .01f) o.z = (f32)(i + 1) / 300; o.x = std::max(o.x, v.x); o.y = std::max(o.y, v.y); } return o; };      // the heavy motor, the light one, how long
    const auto event = [](Ev t, i16 a, i16 b, f32 f, vec3 at = {}) { SimEvent e{}; e.type = t; e.a = a; e.b = b; e.f = f; e.pos = at; return e; };
    f32 light = 1, heavy = 0; for (int i = 1; i < (int)WeaponId::COUNT; i++) { const WeaponDef& d = wdef((WeaponId)i); if (d.rpm <= 0) continue; const vec3 v = run(event(Ev::PlayerShot, 0, (i16)i, 0)); const f32 gap = 60 / d.rpm; CHECK(v.x > .1f && v.z > .012f && v.z <= std::min(.17f, std::max(gap, .03f)), "%s: %.2f for %.3f s, the next shot comes after %.3f", d.name, v.x, v.z, gap); light = std::min(light, v.x); heavy = std::max(heavy, v.x); } CHECK(heavy > light * 1.8f, "all guns feel the same: %.2f to %.2f", light, heavy);
    CHECK(run(event(Ev::PlayerShot, 1, 1, 0)).z == 0, "he feels the shots of a friend"); CHECK(run(event(Ev::PlayerHurt, 0, 0, 40)).x > run(event(Ev::PlayerHurt, 0, 0, 8)).x + .2f, "a hard hit has to feel harder"); CHECK(run(event(Ev::PlayerHurt, 1, 0, 40)).z == 0, "he feels the hits of a friend");
    f32 last = 2; for (const f32 far : {1.f, 4.f, 8.f, 14.f, 40.f}) { const vec3 v = run(event(Ev::Explosion, 0, 0, 5, {far, 0, 0})); CHECK(v.x <= last && v.z <= .46f, "a blast %.0f m away: %.2f for %.2f s", far, v.x, v.z); last = v.x; } CHECK(last == 0, "a blast 40 m away still shakes"); CHECK(run(event(Ev::DogBite, 5, 0, 0)).x > .8f && run(event(Ev::DogBite, 5, 0, 0)).z < .3f, "a dog on him"); CHECK(run(event(Ev::Land, 0, 0, 2)).z == 0 && run(event(Ev::Land, 0, 0, 9)).z > .05f, "a small step is no landing");
    const SimEvent b = event(Ev::DogBite, 5, 0, 0); CHECK(std::fabs(run(b, .5f).x / run(b).x - .5f) < .02f && run(b, 0).z == 0 && run(b, 1, false).z == 0, "half the strength is half, none is none, and nothing while the game stands still");
    PadFeel f; cfg.pad_rumble = 1; f32 t = 0, on = 0; for (int i = 0; i < 600; i++) { if (i % 24 == 0 && i < 300) pad_feel(f, event(Ev::PlayerShot, 0, (i16)WeaponId::AssemblyRequired, 0), *s, 0); const vec2 v = pad_feel_frame(f, cfg, true, 1 / 300.f); t += 1 / 300.f; if (v.x + v.y > .01f) on = t; } CHECK(on < 1.1f, "after the last shot it goes on for %.2f s", on - .92f);
}

// ---- how quickly does the hand point at things? ----
// Targets of different size at different distances, one after the other. What counts is the time until the view rests on the target, with the reaction in it. Bits per second as in the pointing tests of ISO 9241: log2(distance / width + 1) / time.
struct Points { f32 bits = 0, seconds = 0, first = 0; int missed = 0; };
static Points pointing(Hand::Kind kind, f32 ads, u8 help, int n = 400) {
    Hand h; h.kind = kind; Desk d; d.cfg.pad = d.in.pad.on = kind == Hand::Stick; d.cfg.pad_help = help; d.alone.ads = ads; Rng r(77); f64 bits = 0, sec = 0; int good = 0, missed = 0; vec2 at{0, 0}; int id = 1;
    for (int k = 0; k < n; k++) {
        static constexpr f32 FAR[] = {4, 8, 16, 30}, WIDE[] = {1.2f, 2.5f, 5.f}; const f32 far = FAR[k % 4] * DEG, wide = WIDE[(k / 4) % 3] * DEG, a = r.range(0, TAU); vec2 to{at.x + far * std::cos(a), at.y + far * std::sin(a) * .45f}; if (std::fabs(to.y) > 25 * DEG) to.y = at.y * .5f; const f32 dist = length(vec2{wrap_pi(to.x - at.x), to.y - at.y}); at = to; id++;
        f32 t = 0, on = 0; for (; t < 4 && on < .12f; t += d.dt()) { hand_look(h, d.in, d.cfg, d.c, d.alone, d.alone.eye_pos() + dir_from_yaw_pitch(at.x, at.y) * 12.f, id, wide * .5f, d.dt()); d.frame(); on = length(vec2{wrap_pi(d.c.yaw - at.x), d.c.pitch - at.y}) < wide * .5f ? on + d.dt() : 0; }
        if (t >= 4) { missed++; continue; } bits += std::log2(dist / wide + 1); sec += t - on; good++;
    }
    return {(f32)(bits / sec), (f32)(sec / std::max(1, good)), 0, missed};
}
static void table() {
    std::printf("\nPointing, 400 targets, 4 to 30 degrees away, 1.2 to 5 degrees wide\n"); for (const f32 ads : {0.f, 1.f}) for (const Hand::Kind k : {Hand::Mouse, Hand::Stick}) { const Points q = pointing(k, ads, 0); std::printf("  %-5s %-8s %.2f bits/s, %.2f s until it rests on the target, %d of 400 never\n", k == Hand::Mouse ? "mouse" : "stick", ads > 0 ? "aiming" : "hip", q.bits, q.seconds, q.missed); }
}
// ---- the shooting range ----
// Enemies of the game, one after the other, up to 60 degrees beside the crosshair and 6 to 35 m away. They walk to and fro, and so does he, he aims down the sights as soon as he has seen one. "Shot" is who has been under the crosshair for .18 s, about as long as three rounds need.
// No walls and no light but the one that is switched on: only the hand and the help count here.
struct Range { f32 kill = 0, first = 0, onto = 0, moved = 0; int missed = 0; std::vector<f32> all; };
static Range range(Hand::Kind kind, u8 help, int n = 400, u64 seed = 3, EnemyType type = EnemyType::Assault) {
    auto s = std::make_unique<Sim>(); for (auto& z : s->zones) z.level = 1; Desk d; d.s = s.get(); d.cfg.pad = d.in.pad.on = kind == Hand::Stick; d.cfg.pad_help = help; Hand h; h.kind = kind; Rng r(seed); Range o; f64 kill = 0, first = 0, onto = 0, all = 0; int firsts = 0;
    Player& p = s->players[0]; p.active = true; p.body.pos = {}; p.weapons[0].id = WeaponId::AssemblyRequired; p.weapons[0].mag = 30; f32 side = 1, side_t = 0, his = 1, his_t = 0; static constexpr f32 FAR[] = {6, 9, 14, 22, 35};
    for (int k = 0; k < n; k++) {
        Enemy& e = s->enemies[0]; e = Enemy{}; e.id = (u16)(k + 1); e.type = type; e.state = EState::Move; e.hp = e.hp_max = 100; const f32 far = FAR[k % 5], a = d.c.yaw + r.range(8.f, 60.f) * DEG * (r.chance(.5f) ? 1.f : -1.f); e.pos = p.body.pos + dir_from_yaw_pitch(a, 0) * far; const f32 pace = r.range(0.f, 3.4f);
        f32 t = 0, on = 0; bool been = false; for (; t < 5 && on < .18f; t += d.dt()) {
            if ((side_t -= d.dt()) < 0) { side = r.chance(.5f) ? 1.f : -1.f; side_t = r.range(.5f, 1.6f); } if ((his_t -= d.dt()) < 0) { his = r.chance(.5f) ? 1.f : -1.f; his_t = r.range(.6f, 1.8f); }
            const vec3 to = normalize(vec3{e.pos.x - p.body.pos.x, 0, e.pos.z - p.body.pos.z}), across{-to.z, 0, to.x}; p.body.vel = across * (side * 2.4f); p.body.pos = p.body.pos + p.body.vel * d.dt(); e.vel = across * (his * pace); e.pos = e.pos + e.vel * d.dt();
            const bool aims = t > h.delay && h.id == e.id && h.off < (p.ads > .1f ? 24.f : 12.f) * DEG; if (kind == Hand::Stick) d.in.pad.lt = aims; else d.in.key(CODE_MOUSE + 3, aims); p.ads = aims ? std::min(1.f, p.ads + d.dt() / .22f) : std::max(0.f, p.ads - d.dt() / .18f);
            const EnemyDef& def = edef(type); const vec3 at = e.pos + vec3{0, def.height * (type == EnemyType::Dog ? .55f : .70f), 0}; hand_look(h, d.in, d.cfg, d.c, p, at, e.id, def.radius * .8f / far, d.dt()); const f32 was = d.c.yaw; d.frame(); o.moved += std::fabs(wrap_pi(d.c.yaw - was)); p.yaw = d.c.yaw; p.pitch = d.c.pitch;
            const vec3 way = at - p.eye_pos(); const f32 real = length(way), x = std::fabs(wrap_pi(yaw_from_dir(way) - d.c.yaw)) * real, y = std::fabs(pitch_from_dir(way) - d.c.pitch) * real; const bool hit = x < def.radius * .85f && y < def.height * .27f; if (hit) { on += d.dt(); if (!been) { been = true; first += t; firsts++; } } if (been) { all += d.dt(); onto += hit * d.dt(); }
        }
        if (t >= 5) { o.missed++; t = 5; } kill += t; o.all.push_back(t); e = Enemy{}; for (int i = 0; i < 18; i++) { if (kind == Hand::Stick) d.in.pad.lt = 0; else d.in.key(CODE_MOUSE + 3, false); p.ads = std::max(0.f, p.ads - d.dt() / .18f); d.in.pad.right = {}; d.frame(); }
    }
    o.kill = (f32)(kill / n); o.first = (f32)(first / std::max(1, firsts)); o.onto = (f32)(onto / std::max(.01, all)); std::sort(o.all.begin(), o.all.end()); return o;
}
static void ranges() {
    for (const EnemyType t : {EnemyType::Assault, EnemyType::Dog}) {
        std::printf("\nShooting range, 1200 x %s, 6 to 35 m\n", edef(t).name); f32 mouse = 0;
        for (int i = 0; i < 4; i++) { Range q; q.all.clear(); f64 kill = 0, first = 0, onto = 0; int missed = 0; std::vector<f32> all; for (u64 k = 1; k <= 3; k++) { const Range x = range(i ? Hand::Stick : Hand::Mouse, (u8)std::max(0, i - 1), 400, k, t); kill += x.kill / 3; first += x.first / 3; onto += x.onto / 3; missed += x.missed; all.insert(all.end(), x.all.begin(), x.all.end()); } std::sort(all.begin(), all.end());
            if (!i) mouse = (f32)kill; static const char* N[] = {"mouse", "stick, help off", "stick, light", "stick, strong"}; std::printf("  %-16s shot after %.2f s (middle %.2f, slowest tenth %.2f), first on him after %.2f s, then %2.0f%% of the time on him, %d never: %3.0f%% of the mouse\n", N[i], kill, (f64)all[all.size() / 2], (f64)all[all.size() * 9 / 10], first, onto * 100, missed, mouse / kill * 100); }
    }
}
// ---- round a corner ----
static void leans_while_he_aims() {                             // the buttons of the two call-ins, but only with the gun up
    constexpr u32 SIDES = BTN_CALLIN_Q | BTN_CALLIN_E; for (const int fps : {30, 60, 144}) {
        Desk d(fps); d.frame(3); d.put(LT, true); d.frame(fps / 4); CHECK(d.q.down & BTN_ADS && d.q.lean == 0, "aims straight, lean %.1f", d.q.lean); u32 any = d.tap(RIGHT, .1f); CHECK(d.q.lean == 1, "%d fps: right gives %.1f", fps, d.q.lean); d.frame(fps * 3); CHECK(d.q.lean == 1, "does not stay out");
        any |= d.tap(LEFT, .1f); CHECK(d.q.lean == -1, "left gives %.1f", d.q.lean); any |= d.tap(LEFT, .1f); CHECK(d.q.lean == 0, "left again gives %.1f", d.q.lean); any |= d.tap(RIGHT, .1f); CHECK(!(any & SIDES) && !(d.q.down & SIDES), "calls something in while he leans"); d.put(LT, false); d.frame(3); CHECK(d.q.lean == 0, "still out without aiming");
        CHECK(d.tap(RIGHT, .1f) & BTN_CALLIN_E && d.q.lean == 0 && d.tap(LEFT, .1f) & BTN_CALLIN_Q, "the call-ins are gone"); d.put(LT, true); d.frame(fps / 4); CHECK(d.q.lean == 0, "remembers the last corner");
    }
    for (const bool hold : {true, false}) {                     // keyboard and mouse: for as long as the key is down
        Desk d; d.cfg.pad = d.in.pad.on = d.in.pad.found = d.in.pad.last = false; d.cfg.hold_ads = hold; const int aim = key1_for(d.cfg, "aim"), q = key1_for(d.cfg, "callin_q"), e = key1_for(d.cfg, "callin_e"); d.frame(40); d.pressed = 0;
        d.in.key(aim, true); d.frame(2); if (!hold) d.in.key(aim, false); d.frame(20); d.in.key(e, true); d.frame(2); CHECK(d.q.lean == 1, "E gives %.1f", d.q.lean); d.frame(60); d.in.key(q, true); d.frame(2); CHECK(d.q.lean == 0, "both give %.1f", d.q.lean); d.in.key(e, false); d.frame(2); CHECK(d.q.lean == -1, "Q gives %.1f", d.q.lean); d.in.key(q, false); d.frame(2); CHECK(d.q.lean == 0 && !(d.pressed & SIDES), "let go: %.1f", d.q.lean);
        if (hold) d.in.key(aim, false); else { d.in.key(aim, true); d.frame(2); d.in.key(aim, false); } d.frame(30); d.pressed = 0; d.in.key(q, true); d.frame(2); d.in.key(q, false); d.frame(2); CHECK(d.pressed & BTN_CALLIN_Q && d.q.lean == 0, "Q alone is the call-in");
    }
    Scene1 t; t.p.marking = true; t.d.put(LT, true); t.frame(20); t.d.tap(RIGHT, .1f); CHECK(t.d.q.lean == 0, "leans while he marks a target");
}

// ---- the button for Use makes him run, too ----
static const MapData& ground() { static const MapData& map = *[] { auto* m = new MapData; map_make_test(*m); return m; }(); return map; }
struct Ground : Scene1 {                                        // the same on the test map, where there can be something to pick up and somebody to help
    explicit Ground(int fps) : Scene1(fps) { log_set_level(LogLevel::Warn); sim_init(*s, ground(), 1, true); sim_add_player(*s, "Test"); sim_add_player(*s, "Friend"); for (Pickup& q : s->pickups) q = {}; p.body.pos = {0, 0, 0}; p.yaw = p.pitch = 0; p.weapons[0] = {WeaponId::AssemblyRequired, 0, 0, 12, 90}; p.cur = 0; s->players[1].body.pos = {30, 0, 0}; }
    bool runs() const { return d.q.down & BTN_SPRINT; } void ahead(f32 x = 0) { d.in.pad.left = {x, 1}; }
};
static void running_with_use() {
    for (const int fps : {30, 60, 144, 300}) {
        const auto n = [&](f32 s) { return std::max(1, (int)std::lround(s * (f32)fps)); };
        {   Ground c(fps); c.ahead(); c.frame(5); CHECK(sim_use_target(*c.s, 0) < 0, "something is in reach here"); CHECK(c.d.tap(X, .1f) == BTN_RELOAD && !c.runs(), "a short press on the way: a new magazine, and nobody runs (%x)", c.d.pressed);
            c.d.pressed = 0; c.d.put(X, true); c.frame(n(.12f)); CHECK(!c.runs(), "runs too early"); c.frame(n(.18f)); CHECK(c.runs() && !(c.d.pressed & (BTN_RELOAD | BTN_USE)) && !(c.d.q.down & (BTN_RELOAD | BTN_USE)), "held: he runs, and the button does nothing else (%x)", c.d.pressed);
            c.d.in.pad.right = {1, 0}; const f32 yaw = c.d.c.yaw; c.frame(n(.6f)); CHECK(c.runs() && std::fabs(c.d.c.yaw - yaw) > .5f, "he runs on while he turns"); c.d.in.pad.right = {}; c.d.put(X, false); c.frame(n(.5f)); CHECK(c.runs(), "and after he has let go"); c.ahead(.6f); c.frame(n(.3f)); CHECK(c.runs(), "round a bend"); c.d.in.pad.left = {}; c.frame(n(.4f)); CHECK(!c.runs(), "until he stops"); c.ahead(); c.frame(n(.5f)); CHECK(!c.runs(), "then he walks"); }
        {   Ground c(fps); c.p.weapons[0].mag = (u16)weapon_mag_size(c.p.weapons[0]); c.ahead(); c.frame(5); c.d.pressed = 0; c.d.put(X, true); c.frame(); CHECK(c.runs() && !(c.d.pressed & BTN_RELOAD), "with a full magazine he runs at once"); }
        {   Ground c(fps); c.d.pressed = 0; c.d.put(X, true); c.frame(); CHECK(c.d.pressed & BTN_RELOAD, "standing: a new magazine at once"); c.frame(n(.3f)); CHECK(!c.runs(), "nobody runs on the spot"); c.ahead(); c.frame(n(.1f)); CHECK(c.runs(), "and off he runs with the button still down"); }
        {   Ground c(fps); c.ahead(); c.d.put(X, true); c.frame(n(.4f)); CHECK(c.runs(), "runs"); c.d.put(LT, true); c.frame(n(.2f)); CHECK(!c.runs() && c.d.q.down & BTN_ADS, "aiming comes first"); c.d.put(LT, false); c.frame(n(.1f)); CHECK(c.runs(), "then he runs again, the button is still down"); c.d.put(RT, true); c.frame(n(.2f)); CHECK(!c.runs() && c.d.q.down & BTN_FIRE, "so does firing"); c.d.put(RT, false);
            c.frame(n(.1f)); c.d.put(B, true); c.frame(); CHECK(c.d.q.down & BTN_CROUCH && c.runs(), "B while he runs: a slide"); c.d.put(B, false); c.p.stance = Stance::Slide; c.frame(n(.4f)); CHECK(c.d.q.down & BTN_CROUCH, "the slide goes on"); c.p.stance = Stance::Crouch; c.frame(3); CHECK(!(c.d.q.down & BTN_CROUCH) && c.runs(), "after the slide he is up and runs on"); }
        {   Ground c(fps); c.d.cfg.pad_run = false; c.ahead(); c.frame(5); c.d.pressed = 0; c.d.put(X, true); c.frame(); CHECK(c.d.pressed & BTN_RELOAD, "switched off: the short press at once, as before"); c.frame(n(.5f)); CHECK(!c.runs(), "switched off: nobody runs"); }
        {   Ground c(fps); c.s->pickups[0].kind = PickupKind::Gun; c.s->pickups[0].id = 3; c.s->pickups[0].ttl = 60; c.s->pickups[0].gun.id = WeaponId::NightShift; c.s->pickups[0].pos = c.p.body.pos + vec3{0, .1f, -1.1f}; c.d.c.pitch = c.p.pitch = -50 * DEG; c.d.c.yaw = c.p.yaw = 0; c.frame(3); if (const int t = sim_use_target(*c.s, 0); t >= USE_PICKUP) { c.ahead(); c.d.pressed = 0; c.d.put(X, true); c.frame(n(.4f)); CHECK(c.d.pressed & BTN_USE && !c.runs(), "over a gun the long press picks it up (%x)", c.d.pressed); } else CHECK(false, "no gun in reach: %d", t); }
        {   Ground c(fps); Player& f = c.s->players[1]; f.stance = Stance::Downed; f.health = 0; f.bleed = 30; f.body.pos = {0, 0, -9}; c.ahead(); c.d.put(X, true); c.frame(n(.4f)); CHECK(c.runs() && !(c.d.q.down & BTN_USE), "runs to a friend on the floor"); c.d.pressed = 0; f.body.pos = {0, 0, -1.1f}; c.d.c.pitch = -50 * DEG; c.frame(3); if (sim_use_target(*c.s, 0) == USE_PLAYER + 1) { CHECK(c.d.pressed & BTN_USE && c.d.q.down & BTN_USE, "and helps him with the same press"); c.frame(n(1.f)); CHECK(c.d.q.down & BTN_USE, "for as long as he holds it"); c.d.put(X, false); c.frame(2); CHECK(!(c.d.q.down & BTN_USE), "and no longer"); } else CHECK(false, "the friend is not in reach: %d", sim_use_target(*c.s, 0)); }
    }
}
static void buttons_on_the_back() {
    constexpr int MR = CODE_PAD + 16, ML = CODE_PAD + 17, ML2 = CODE_PAD + 19; ui_env().radio.here = true;
    { Scene1 c; c.d.put(ML, true); c.frame(); CHECK(controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "the left one talks at once"); c.frame(40); CHECK(controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "for as long as he holds it"); c.d.put(ML, false); c.frame(2); CHECK(!controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "and no longer"); c.d.put(UP, true); c.frame(20); CHECK(controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "the d-pad still talks, too"); c.d.put(UP, false); c.frame(3); }
    { Scene1 c; c.d.in.pad.left = {0, 1}; c.frame(3); c.d.tap(MR, .05f); c.frame(60); CHECK(c.d.q.down & BTN_SPRINT, "the right one runs"); }
    { Scene1 c; c.d.cfg.pad_back = {"", "", "", "melee"}; CHECK(c.d.tap(ML2, .1f) == BTN_MELEE && c.d.tap(MR, .1f) == 0, "what he has chosen himself: %x", c.d.pressed); c.d.put(ML, true); c.frame(9); CHECK(!controls_held(c.d.c, c.d.in, c.d.cfg, "radio"), "nothing on it"); }
    { Scene1 c; auto menu = [&](int n) { while (n--) { c.d.in.pad_codes(c.d.dt()); pad_buttons(c.d.c.pad, c.d.in, c.d.cfg, c.s.get(), 0, false, c.d.dt()); c.d.in.begin(); } return controls_held(c.d.c, c.d.in, c.d.cfg, "radio"); }; c.d.put(ML, true); CHECK(menu(1) && menu(30), "it talks in the lobby, too"); c.d.put(ML, false); CHECK(!menu(1), "and stops"); }
    ui_env().radio.here = false;
}

int main(int argc, char** argv) {
    if (argc > 1 && !std::strcmp(argv[1], "points")) { table(); ranges(); return 0; }
    leans_while_he_aims(); default_buttons(); two_on_a_button(); own_buttons(); running_with_use(); buttons_on_the_back(); walking(); menus(); looking(); aim_help(); rumble();
    std::printf("controller %s (%d checks)\n", failed ? "FAILED" : "ok", checks); return failed ? 1 : 0;
}
