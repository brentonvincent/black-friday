// First-person hands and guns on the test bench. Real rules (player_tick) drive them, the game's own renderer draws them, no window is opened.
//   test_client_viewmodel                                       the checks: sights on the target, magazines seated in time, nothing jumps at 30 to 240 pictures a second, nothing too close to the eye
//   ... --table [--gun rifle] [--action reload]                 the same with all numbers, or only for one gun or action (--action rules: only the part with the complete rules of the game, a second; --action kick: how every gun feels when it goes off, in numbers; --action ladder: hands on the ladders of the store)
//   ... --sheet reload --gun rifle --attach reddot,grip --n 12 --out sheet.png        one action as a row of pictures (names of actions: usage())
//   ... --view right|left|top|front|back       look at the hands from outside      --cell 480x270 --cols 4      --from .1 --to .9   part of the action
//   ... --light store|bright|dark    --fov 90    --tier 2    --skin 1    --zoom 1.6 (for --view)    --crop .2,.3,1,1 (part of the picture)    --empty (last round is gone)
//   ... --plain                                 only hands and gun in flat shades, drawn by the processor in no time: for looking at motion while the graphics card is busy
#include "client/viewmodel_internal.h"
#include "game/map.h"
#include "game/rules.h"
#include "gfx/internal.h"
#include "ui/ui.h"
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <atomic>
#include <functional>
#include <map>
#include <thread>
#include <bit>
#include <SDL3/SDL_timer.h>
using namespace bf; using namespace bf::fp;
static int failed = 0;
#define CHECK(x, ...) do { if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
constexpr f32 DT = 1.f / 60.f; static std::vector<WeaponId> GUNS;          // every gun with moves of its own in data/viewmodel, in the order of the table: main() fills it
static std::vector<std::string> split(const std::string& s, char c) { std::vector<std::string> v; size_t a = 0; while (a <= s.size()) { size_t b = s.find(c, a); if (b == std::string::npos) b = s.size(); if (b > a) v.push_back(s.substr(a, b - a)); a = b + 1; } return v; }

struct Bench {
    MapData map; Sim s; View v; Scene out; f64 clock = 0; f32 fov = 80; vec3 stand{-14.f, .02f, 13.f}; f32 yaw = 0, pitch = -4 * DEG, aside = 0, turn = 0;             // aside: how far beside the line of sight the thing lies that the hands are busy with
    Player& me() { return s.players[0]; }
    bool treadmill = false;                                 // runs without getting anywhere, so that no shelf is in the way
    u32 luck = 1;                                           // where the dice of the kicks start, so that two runs that are compared throw the same
    bool ready = false; Player blank;                       // starting the rules builds the whole store and takes a while: once is enough, after that only the player is set back
    void start(WeaponId id, u16 attach, u8 tier, int skin) {
        treadmill = false; turn = 0; if (!ready) { s = Sim{}; sim_init(s, map, 1, true); sim_add_player(s, "bench", 0); sim_start(s); s.wave.timer = 1e6f; for (int i = 0; i < 3; i++) tick({}); blank = me(); ready = true; }
        Player& p = me(); const auto spawn = p.spawn_seq; const auto loadout = p.loadout_seq; p = blank; p.spawn_seq = spawn; p.loadout_seq = loadout; for (Cart& c : s.carts) c = Cart{};
        p.body.pos = stand; p.body.vel = {}; p.yaw = yaw; p.pitch = pitch; p.spawn_seq++; tick({}); p.skin = (u8)skin; p.weapons[0] = {id, tier, attach, 0, 0}; p.weapons[0].mag = (u16)weapon_mag_size(p.weapons[0]); p.weapons[0].reserve = (u16)weapon_reserve_max(p.weapons[0]);
        p.shield = 0; for (Enemy& e : s.enemies) e = Enemy{}; p.weapons[1] = {id == WeaponId::StockingStuffer ? WeaponId::PriceCheck : WeaponId::StockingStuffer, 0, 0, 6, 60}; p.cur = 0; p.act = Act::None; p.chambered = true; p.loadout_seq++; p.frags = 2; p.claymores = 2; p.medkits = 1; p.callins[0] = CallinId::Gunship; viewmodel_reset(); dice_are(luck); camera_reset();
        for (int i = 0; i < 80; i++) tick({});
        me().spawn_protect = 9;
    }
    void tick(PlayerCmd c) { if (c.yaw == 0 && c.pitch == 0) { c.yaw = yaw + turn; c.pitch = pitch; } player_tick(s, 0, c, DT); if (treadmill) { me().body.pos.x = stand.x; me().body.pos.z = stand.z; } s.tick++; s.time += DT; for (const SimEvent& e : s.events) { camera_event(e, s, 0); viewmodel_event(e, s, 0); } s.events.clear(); s.claims.clear(); }
    f32 wide = 16.f / 9.f;                                  // shape of the picture
    void look(f32 dt, f32 alpha = 1) { clock += dt; v.me = 0; v.alpha = alpha; gfx_settings_fov(); camera_update(s, v, dt); out.begin(clock, dt); out.ui.height = 1080; out.ui.width = 1080 * wide; out.ui.px = .5f; FrameInput& f = out.frame; f.cam.pos = v.eye; f.cam.rot = v.rot; f.cam.fov_y = v.fov_y; f.cam.viewmodel_fov_y = .9f; viewmodel_draw(s, v, out); }
    void gfx_settings_fov() {}
};
static Bench b;
static const vec3 OPEN_FLOOR{-13.f, .02f, 16.f};         // looking to 90 degrees: nothing in the way for several metres

// ---- actions: what the player presses until the thing happens ----
struct Action { const char* name; Act act; u32 press; const char* what; };
static const Action ACTIONS[] = {{"reload", Act::Reload, BTN_RELOAD, "reload with rounds left"}, {"reload_empty", Act::ReloadEmpty, BTN_RELOAD, "reload of an empty gun"}, {"shell", Act::ShellIn, BTN_RELOAD, "one shell (shotgun)"}, {"cycle", Act::Cycle, BTN_FIRE, "pump or bolt after a shot"}, {"draw", Act::Draw, BTN_WEAPON_2, "take this gun"}, {"holster", Act::Holster, BTN_WEAPON_2, "put it away"},
    {"melee", Act::Melee, BTN_MELEE, "knife, nobody there"}, {"stab", Act::Melee, BTN_MELEE, "knife, somebody stands in front"}, {"stab_wall", Act::Melee, BTN_MELEE, "knife, a wall is in the way"}, {"throw", Act::Throw, BTN_FRAG, "frag"}, {"place", Act::Place, BTN_CLAYMORE, "claymore"}, {"callin", Act::UseCallin, BTN_CALLIN_Q, "phone"}, {"medkit", Act::Medkit, BTN_MEDKIT, "medkit"}, {"inspect", Act::Inspect, BTN_INSPECT, "look at the gun"}};
// Situations that last. `len`: seconds of one round for the checks.
struct Situation { const char* name; f32 len; const char* what; };
static const Situation SITUATIONS[] = {{"hip", 1, "stand"}, {"aim", 1, "through the sights"}, {"fire", 1, "shoot from the hip"}, {"aimfire", 1, "shoot through the sights"}, {"walk", 1.5f, "walk"}, {"sprint", 1.5f, "run"}, {"crouch", .8f, "crouch"}, {"shield", .8f, "crouch behind the riot shield"}, {"shield_hit", .8f, "bullets hit the shield"}, {"shield_away", .8f, "stand up, the shield tips away"}, {"slide", .8f, "slide"}, {"jump", 1.2f, "jump and land"}, {"down", 1, "on the floor"}, {"mark", 1, "phone out, choosing the place"}, {"place_hold", 1, "claymore in the hand, choosing the place"}, {"sentry_hold", 1, "sentry gun in the hand, choosing the place"}, {"place_sentry", PLACE_LEN, "the sentry gun goes down"},
    {"cart", 1.5f, "push a cart"}, {"revive", 3, "help a friend"}, {"use", .8f, "hold F at a shelf"}, {"item", .4f, "hold F at a gun on the floor"}, {"breaker", 3, "hold F at a breaker panel"}, {"dog", 3, "hold F at the robot dog"}, {"wind", 2.5f, "second wind on the floor"}, {"helped", 3, "a friend helps me up"}, {"drink", 1.3f, "energy drink"}, {"mantle", .45f, "climb over something"}};
static void usage() { std::puts("actions for --sheet:"); for (const Situation& a : SITUATIONS) std::printf("  %-13s %s\n", a.name, a.what); for (const Action& a : ACTIONS) std::printf("  %-13s %s\n", a.name, a.what); }

static bool thrust(const std::string& k) { return k == "melee" || k.starts_with("stab"); }
static bool until(Act a, PlayerCmd c, int most = 200) { b.tick(c); PlayerCmd held = c; held.pressed = 0; held.down &= ~(BTN_WEAPON_2 | BTN_RELOAD | BTN_MELEE | BTN_CLAYMORE | BTN_INSPECT | BTN_MEDKIT); for (int i = 0; i < most; i++) { if (b.me().act == a) return true; b.look(DT); b.tick(held); } return b.me().act == a; }
static f32 share() { const Player& p = b.me(); return p.act_len > 0 ? p.act_t / p.act_len : 0; }
static void run(PlayerCmd c, f32 seconds) { for (int i = 0; i < (int)std::lround(seconds * 60); i++) { b.tick(c); b.look(DT); } }
// Brings the player into a situation. `cmd`: what he keeps holding. `every`: what the bench sets itself after each tick, for things that need a second player or a certain place in the store.
struct Begun { bool ok = false; PlayerCmd cmd; std::function<void(f32)> every; f32 len = 1; const Action* act = nullptr; };
static Begun begin(const std::string& k, WeaponId id, u16 attach, int tier, int skin, bool empty) {
    Begun r; b.start(id, attach, (u8)tier, skin); Player& p = b.me(); const WeaponDef& d = wdef(id); if (empty) { p.weapons[0].mag = 0; p.chambered = false; }
    if (k == "reload" || k == "shell") { if (d.mag < 2) return r; p.weapons[0].mag = (u16)(d.mag / 2); }
    if (k == "cycle" && d.mode != FireMode::Pump && d.mode != FireMode::Bolt) return r;
    if ((k == "reload" || k == "reload_empty" || k == "shell" || k == "aim" || k == "aimfire" || k == "fire") && d.mag < 1) return r;
    if ((k == "shell") != (d.mode == FireMode::Pump) && (k == "shell" || k == "reload" || k == "reload_empty")) return r;          // these are loaded one by one
    if (k == "medkit") p.health = 40;                       // nobody opens one when he is well
    if (k == "draw") { std::swap(p.weapons[0], p.weapons[1]); p.loadout_seq++; run({}, 1.4f); }          // this gun is the one that comes up
    run({}, .3f); if (k == "reload_empty") { p.weapons[0].mag = 0; p.chambered = false; }          // only now, the player would reload by himself
    if (k == "melee") { while (b.turn < TAU && b.s.world.ray(p.eye_pos(), dir_from_yaw_pitch(p.yaw + b.turn, p.pitch), 4.f).hit) b.turn += 15 * DEG; run({}, .3f); }          // where nothing is in reach
    if (k == "stab") { Enemy& e = b.s.enemies[0]; e = Enemy{}; e.type = EnemyType::Assault; e.state = EState::Idle; e.hp = 900; e.id = 1; e.pos = p.body.pos + vec3{-std::sin(p.yaw), 0, -std::cos(p.yaw)} * .8f; e.yaw = p.yaw + PI; }
    for (const Action& a : ACTIONS) if (k == a.name) {
        r.act = &a; PlayerCmd c; c.down = c.pressed = a.press; if (k == "throw") c.down = BTN_FRAG; if (k == "callin") { b.tick(c); c.pressed = c.down = 0; run(c, .4f); c.down = c.pressed = BTN_FIRE; }
        r.ok = until(a.act, c); r.len = p.act_len; return r;
    }
    for (const Situation& q : SITUATIONS) if (k == q.name) { r.ok = true; r.len = q.len; }
    if (!r.ok) return r;
    PlayerCmd& c = r.cmd; Player* me = &p; auto act = [me](Act a, f32 len, int target) { return [=](f32 t) { me->act = a; me->act_len = len; me->act_t = std::min(t, len); me->use_t = sat(t / len); me->use_target = (i16)target; }; };
    if (k == "aim" || k == "aimfire") { c.down = BTN_ADS; run(c, std::max(.6f, d.ads_s * 1.25f + .1f)); }          // a scope makes raising the gun a quarter longer
    if (k == "fire" || k == "aimfire") c.down |= BTN_FIRE, c.pressed = BTN_FIRE;
    if (k == "walk" || k == "sprint" || k == "slide") { b.treadmill = true; c.move_y = 1; if (k != "walk") c.down = BTN_SPRINT; }
    if (k == "slide") { run(c, .7f); c.down |= BTN_CROUCH; c.pressed = BTN_CROUCH; }
    if (k == "crouch") c.down = BTN_CROUCH;
    if (k.starts_with("shield")) { p.shield = SHIELD_HP; if (k != "shield") { c.down = BTN_CROUCH; run(c, .8f); } if (k == "shield_away") c.down = 0; else c.down = BTN_CROUCH; }
    if (k == "shield_hit") r.every = [me](f32 t) { static int n; if (t < DT * 1.5f) n = 0; if (t >= .1f + .15f * (f32)n) { n++; me->shield = std::max(0.f, me->shield - 110.f); SimEvent e{me->shield > 0 ? Ev::ShieldBlock : Ev::ShieldBreak, 0, 1, (u32)(100.f * me->shield / SHIELD_HP)}; e.f = 22; e.dir = {-.2f, 0, -1}; e.pos = me->eye_pos() + e.dir * 6.f; viewmodel_event(e, b.s, 0); } };
    if (k == "jump") c.down = c.pressed = BTN_JUMP;
    if (k == "place_hold") c.down = c.pressed = BTN_CLAYMORE;
    if (k == "sentry_hold" || k == "place_sentry") r.every = [me, hold = k == "sentry_hold"](f32 t) { me->act = Act::PlaceSentry; me->act_len = PLACE_LEN; me->act_t = std::min(t, hold ? PLACE_READY : PLACE_LEN); };
    if (k == "down") r.every = [me](f32) { me->stance = Stance::Downed; };
    if (k == "mark") { p.callins[0] = CallinId::Mortar; PlayerCmd q; q.down = q.pressed = BTN_CALLIN_Q; b.tick(q); }
    if (k == "cart") { b.s.carts[0] = Cart{}; b.s.carts[0].active = true; r.every = [me](f32) { me->cart = 0; Cart& q = b.s.carts[0]; q.pushed_by = 0; q.body.yaw = me->yaw; q.body.pos = me->body.pos + vec3{-std::sin(me->yaw), 0, -std::cos(me->yaw)} * .98f; q.body.pos.y = me->body.pos.y; }; c.move_y = .6f; }
    const vec3 ahead = p.body.pos + vec3{-std::sin(p.yaw + b.aside), 0, -std::cos(p.yaw + b.aside)} * 1.05f;
    if (k == "revive") b.s.players[1].body.pos = ahead;
    if (k == "revive") r.every = [me](f32 t) { me->act = Act::Revive; me->act_len = 3; me->act_t = std::min(t, 3.f); me->reviving = 1; me->revive_t = sat(t / 3); };
    if (k == "use") { int at = 0; for (size_t i = 0; i < b.s.interacts.size(); i++) if (b.s.interacts[i].kind == Interact::Medicine) at = (int)i; b.s.interacts[(size_t)at].pos = ahead + vec3{0, 1.1f, 0}; r.every = act(Act::Use, .8f, at); }
    if (k == "item") { b.s.pickups[0].pos = ahead; r.every = act(Act::Use, .4f, USE_PICKUP); }
    if (k == "dog") { b.s.enemies[0].pos = ahead; r.every = act(Act::Use, 3, USE_ENEMY); }
    if (k == "breaker") { int at = 0; for (size_t i = 0; i < b.s.interacts.size(); i++) if (b.s.interacts[i].kind == Interact::Breaker) at = (int)i; b.s.interacts[(size_t)at].pos = ahead; b.s.interacts[(size_t)at].yaw = p.yaw + PI; r.every = act(Act::Use, 3, at); }
    if (k == "wind") { auto a = act(Act::Use, 2.5f, USE_PLAYER); r.every = [=](f32 t) { me->stance = Stance::Downed; a(t); }; }
    if (k == "helped") { b.s.players[1].body.pos = ahead; r.every = [me](f32 t) { me->stance = Stance::Downed; Player& o = b.s.players[1]; o.active = true; o.health = PLAYER_HP; o.stance = Stance::Stand; o.act = Act::Revive; o.act_t = std::min(t, 3.f); o.act_len = 3; o.reviving = 0; me->revive_t = sat(t / 3); }; }
    if (k == "drink") { SimEvent e{Ev::Drink, 0}; viewmodel_event(e, b.s, 0); }
    if (k == "mantle") { const vec3 from = p.body.pos, to = from + vec3{0, 1.f, -.9f}; r.every = [=](f32 t) { const f32 q = sat(t / .42f); me->stance = q < 1 ? Stance::Mantle : Stance::Crouch; me->mantle_from = from; me->mantle_to = to; me->body.pos = {to.x, lerpf(from.y, to.y, smooth01(q * 1.5f)), lerpf(from.z, to.z, smooth01((q - .28f) / .72f))}; }; }
    return r;
}

static void lights(const std::string& kind) {
    FrameInput& f = b.out.frame; for (int g = 0; g < LIGHT_GROUPS; g++) f.group_light[(size_t)g] = R.map.group_known[g] ? R.map.group_color[g] : vec3{1, 1, 1}; if (kind == "dark") for (size_t g = 1; g <= 11; g++) f.group_light[g] = {};
    if (kind == "bright") { auto lamp = [&](vec3 at, vec3 color, f32 power) { Light l; l.type = LightType::Spot; l.pos = b.v.eye + rotate(b.v.rot, at); l.dir = normalize(rotate(b.v.rot, vec3{.05f, -.12f, -.5f} - at)); l.color = color; l.intensity = power; l.radius = 9; l.cos_inner = .9f; l.cos_outer = .6f; l.source_radius = .25f; b.out.lights.push_back(l); };
        lamp({-1.3f, 1.3f, .5f}, {1.f, .95f, .88f}, 60.f); lamp({1.5f, .5f, .3f}, {.80f, .90f, 1.f}, 26.f); lamp({.2f, 1.6f, -1.6f}, {1.f, 1.f, 1.f}, 30.f); }
}
struct Sheet { int w = 480, h = 270, cols = 4; std::vector<u8> px; int n = 0; void add(const std::vector<u8>& cell, const std::string& text) {
        const int x0 = (n % cols) * w, y0 = (n / cols) * h; px.resize((size_t)(w * cols) * (size_t)(y0 + h) * 4, 255); for (int y = 0; y < h; y++) std::memcpy(&px[((size_t)(y0 + y) * (size_t)(w * cols) + (size_t)x0) * 4], &cell[(size_t)y * (size_t)w * 4], (size_t)w * 4); n++; (void)text; }
    bool save(const char* path) { px.resize((size_t)(w * cols) * (size_t)(((n + cols - 1) / cols) * h) * 4, 255); return png_write(path, px.data(), w * cols, ((n + cols - 1) / cols) * h, false); } };

// ---- pictures ----
struct Options { std::array<f32, 4> crop{0, 0, 1, 1}; std::string sheet, gun = "rifle", attach, out = "sheet.png", view, light = "store"; int n = 12, cols = 4, w = 480, h = 270, tier = 0, skin = 0; f32 from = 0, to = 1, fov = 80, zoom = 1, pitch = -4; bool empty = false, plain = false; };
static bool same_word(const std::string& a, const std::string& b) {        // "price_check" and "Price Check" are the same
    size_t i = 0, j = 0; for (;;) {
        while (i < a.size() && !std::isalnum((u8)a[i])) i++;
        while (j < b.size() && !std::isalnum((u8)b[j])) j++;
        if (i == a.size() || j == b.size()) return i == a.size() && j == b.size();
        if (std::tolower((u8)a[i++]) != std::tolower((u8)b[j++])) return false;
    }
}
static WeaponId gun_named(const std::string& n) { for (WeaponId id : GUNS) if (const WeaponDef& d = wdef(id); same_word(n, d.mesh) || same_word("wpn" + n, d.mesh) || same_word(n, d.name)) return id; return WeaponId::None; }
constexpr struct { const char* name; u16 bit; } PARTS[] = {{"reddot", ATT_REDDOT}, {"holo", ATT_HOLO}, {"scope", ATT_SCOPE}, {"suppressor", ATT_SUPPRESSOR}, {"supp", ATT_SUPPRESSOR}, {"grip", ATT_GRIP}, {"extmag", ATT_EXTMAG}, {"ext", ATT_EXTMAG}, {"laser", ATT_LASER}};
static bool attach_named(const std::string& a, u16& bits) {
    bits = 0; for (const std::string& n : split(a, ',')) { u16 bit = 0; for (const auto& part : PARTS) if (n == part.name) bit = part.bit; if (!bit && !n.empty()) { std::fprintf(stderr, "no attachment '%s': reddot holo scope suppressor grip extmag laser\n", n.c_str()); return false; } bits |= bit; }
    return true;
}
static bool is_action(const std::string& k) { for (const Action& a : ACTIONS) if (k == a.name) return true; for (const Situation& q : SITUATIONS) if (k == q.name) return true; return false; }
static void plain_picture(Sheet& sheet, const Options& o);
static void shoot(Sheet& sheet, const Options& o) {                    // the same moment a few times, so that the anti-aliasing settles
    if (o.plain) return plain_picture(sheet, o);
    for (int i = 0; i < 7; i++) {
        b.look(i ? 0.f : 1e-5f); lights(o.light); FrameInput& f = b.out.frame; f.camera_cut = i == 0; f.dt = DT;
        if (!o.view.empty()) { const Xf gun = probe().gun; vec3 at = gun.p + rotate(gun.r, {0, .03f, -.12f}); at = lerp(at, (probe().hand[0].p + probe().hand[1].p) * .5f, .45f); const vec3 d = o.view == "right" ? vec3{.62f, .06f, .05f} : o.view == "left" ? vec3{-.62f, .06f, .05f} : o.view == "top" ? vec3{0, .65f, .08f} : o.view == "front" ? vec3{-.25f, .1f, -.62f} : o.view == "below" ? vec3{-.35f, -.5f, .1f} : vec3{0, .25f, .60f}; const mat4 m = inverse_affine(look_at(at + d, at, {0, 1, .001f})); f.cam.pos = b.v.eye + rotate(b.v.rot, at + d); f.cam.rot = normalize(b.v.rot * quat_from_mat(m)); f.cam.fov_y = f.cam.viewmodel_fov_y = .85f / o.zoom; }
        b.out.finish(); gfx_render(f);
    }
    std::vector<u8> px; if (!img_read(R.final, 0, px)) return;
    const int x0 = (int)(o.crop[0] * o.w), y0 = (int)(o.crop[1] * o.h), w = sheet.w, h = sheet.h; std::vector<u8> cut((size_t)(w * h) * 4); for (int y = 0; y < h; y++) std::memcpy(&cut[(size_t)(y * w) * 4], &px[(size_t)((y0 + y) * o.w + x0) * 4], (size_t)w * 4);
    sheet.add(cut, "");
}
static int sheet_of(const Options& o) {
    Sheet sheet; sheet.w = (int)((o.crop[2] - o.crop[0]) * o.w); sheet.h = (int)((o.crop[3] - o.crop[1]) * o.h); sheet.cols = o.cols; b.pitch = o.pitch * DEG; const WeaponId id = gun_named(o.gun); u16 parts = 0; attach_named(o.attach, parts); Begun a = begin(o.sheet, id, parts, o.tier, o.skin, o.empty); const Player& p = b.me();
    if (!a.ok) { std::printf("'%s' did not start with %s\n", o.sheet.c_str(), wdef(id).name); usage(); return 1; }
    if (a.act) for (int i = 0; i < o.n; i++) { const f32 at = lerpf(o.from, o.to, o.n > 1 ? (f32)i / (f32)(o.n - 1) : 0); while (p.act == a.act->act && share() < at - .001f) { b.tick({}); b.look(DT); } shoot(sheet, o); }
    else { f32 t = 0; for (int i = 0; i < o.n; i++) { const f32 at = a.len * lerpf(o.from, o.to, o.n > 1 ? (f32)i / (f32)(o.n - 1) : 0); while (t < at - .001f) { b.tick(a.cmd); t += DT; if (a.every) a.every(t); b.look(DT); if (wdef(id).mode != FireMode::Auto || t > .3f) a.cmd.down &= ~BTN_FIRE; a.cmd.pressed = 0; } shoot(sheet, o); } }
    std::printf("%s: %d pictures, %d mistakes in the data\n", o.out.c_str(), sheet.n, data_errors()); return sheet.save(o.out.c_str()) ? 0 : 1;
}

// ---- checks ----
// Is anything cut open by the near plane, and how close does it come? Works on the real triangles of everything that was drawn for the first person.
struct Close { bool cut = false; f32 nearest = 9; std::string what; u32 veil = 0; };
static const MeshData& mesh_file(MeshId m) { static std::unordered_map<MeshId, MeshData> all; auto [it, made] = all.try_emplace(m); if (made) { std::vector<u8> bytes; std::string err; if (!vfs_read("mesh/" + gfx_mesh_info(m).name + ".bfm", bytes) || !mesh_read(bytes, it->second, err)) std::printf("cannot read mesh %s\n", gfx_mesh_info(m).name.c_str()); } return it->second; }
// --plain: only what belongs to the first person, in flat shades, drawn by the processor in a few milliseconds. For looking at motion while the graphics card is busy.
static void plain_picture(Sheet& sheet, const Options&) {
    b.look(1e-5f); constexpr int SS = 2; const int W = sheet.w * SS, H = sheet.h * SS; std::vector<f32> depth((size_t)(W * H), 1e9f); std::vector<vec3> px((size_t)(W * H)); const f32 wide = (f32)W / (f32)H; const mat4 to_eye = inverse_affine(mat_trs(b.v.eye, b.v.rot)); const mat4 turn = mat_trs({}, b.v.rot);
    const f32 far_h = std::tan(b.v.fov_y * .5f); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {          // floor with a grid of half meters, and a wall 4 m away
        const vec3 d = mul_dir(turn, {((f32)x / (f32)W * 2 - 1) * far_h * wide, (1 - (f32)y / (f32)H * 2) * far_h, -1}); const f32 to_floor = d.y < -1e-4f ? (b.me().body.pos.y - b.v.eye.y) / d.y : 1e9f, to_wall = d.z < -1e-4f ? -4.f / d.z : 1e9f; const f32 t = std::min(to_floor, to_wall); const vec3 at = b.v.eye + d * t; vec3 c{.36f, .38f, .42f};
        if (t < 1e8f) { const f32 u = at.x, v = to_floor < to_wall ? at.z : at.y; const f32 e = std::min(std::fabs(u * 2 - std::round(u * 2)), std::fabs(v * 2 - std::round(v * 2))); c = (to_floor < to_wall ? vec3{.30f, .29f, .27f} : vec3{.40f, .43f, .47f}) * (e < .025f ? .72f : 1.f); } px[(size_t)(y * W + x)] = c; }
    struct Tri { vec3 a, b, c, col; f32 alpha; }; std::vector<Tri> glass; std::vector<vec3> at;
    auto raster = [&](const vec3& a, const vec3& q, const vec3& r, vec3 col, f32 alpha, f32 th, bool world) {
        if (a.z > -.02f || q.z > -.02f || r.z > -.02f) return;
        const vec3 n = normalize(cross(q - a, r - a)); const vec3 toward = normalize((a + q + r) * -1.f); const f32 lit = .30f + .55f * sat(dot(n, normalize(vec3{-.35f, .85f, .45f})) * .5f + .5f) + .25f * std::fabs(dot(n, toward)); col = col * lit;
        auto pr = [&](const vec3& v) { return vec3{(v.x / (-v.z * th * wide) * .5f + .5f) * (f32)W, (.5f - v.y / (-v.z * th) * .5f) * (f32)H, 1.f / -v.z}; }; const vec3 A = pr(a), B = pr(q), C = pr(r); const f32 area = (B.x - A.x) * (C.y - A.y) - (B.y - A.y) * (C.x - A.x); if (std::fabs(area) < 1e-6f) return;
        const int x0 = std::max(0, (int)std::floor(std::min({A.x, B.x, C.x}))), x1 = std::min(W - 1, (int)std::ceil(std::max({A.x, B.x, C.x}))), y0 = std::max(0, (int)std::floor(std::min({A.y, B.y, C.y}))), y1 = std::min(H - 1, (int)std::ceil(std::max({A.y, B.y, C.y})));
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            const f32 X = (f32)x + .5f, Y = (f32)y + .5f, u = ((B.x - A.x) * (Y - A.y) - (B.y - A.y) * (X - A.x)) / area, v = ((X - A.x) * (C.y - A.y) - (Y - A.y) * (C.x - A.x)) / area; if (u < 0 || v < 0 || u + v > 1) continue; f32 z = 1.f / (A.z + (C.z - A.z) * u + (B.z - A.z) * v) + (world ? 100.f : 0.f); f32& d = depth[(size_t)(y * W + x)]; if (z >= d) continue; vec3& p = px[(size_t)(y * W + x)]; p = lerp(p, col, alpha); if (alpha >= 1) d = z; }
    };
    for (int pass = 0; pass < 2; pass++) for (const DrawItem& q : b.out.draws) {
        const bool vm = q.flags & DRAW_VIEWMODEL; const MeshData& m = mesh_file(q.mesh); if (m.lods.empty() || (q.flags & DRAW_ONLY_REFLECT_SHADOW)) continue; at.resize(m.verts.size()); const mat4 x = to_eye * q.xform; const bool arm = !m.skin.empty() && !probe().skin.empty(); if (!arm && !m.skin.empty()) continue;
        for (size_t i = 0; i < at.size(); i++) { const vec3 v{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}; if (arm) { vec3 s; for (int k = 0; k < 4; k++) if (const f32 g = (f32)m.skin[i].weight[k] / 255.f; g > 0) s += mul_point(probe().skin[m.skin[i].joint[k]], v) * g; at[i] = s; } else at[i] = mul_point(x, v); }
        const f32 th = std::tan((vm ? b.out.frame.cam.viewmodel_fov_y : b.v.fov_y) * .5f); const std::string& name = gfx_mesh_info(q.mesh).name;
        for (u32 s = 0; s < m.lods[0].submesh_count; s++) {
            if (!(q.submesh_mask >> std::min(s, 63u) & 1)) continue;
            const SubMesh& sub = m.subs[m.lods[0].first_submesh + s]; const std::string mat = sub.material; const bool clear = mat.find("glass") != std::string::npos || mat == "fp_crack"; if (clear != (pass == 1)) continue;
            u32 h = 2166136261u; for (char ch : name + mat) h = (h ^ (u8)ch) * 16777619u; vec3 col = arm ? (mat.find("glove") != std::string::npos ? vec3{.62f, .47f, .33f} : vec3{.36f + .1f * (f32)(h & 7) / 7.f, .40f, .44f}) : name.find("blade") != std::string::npos ? vec3{.92f, .95f, 1.f} : name.find("boxcutter") != std::string::npos ? vec3{.95f, .55f, .12f} : name.find("shield") != std::string::npos ? vec3{.24f, .28f, .36f} : vec3{.22f + .18f * (f32)(h & 255) / 255.f, .24f + .16f * (f32)(h >> 8 & 255) / 255.f, .26f + .16f * (f32)(h >> 16 & 255) / 255.f}; col = {col.x * q.tint.x, col.y * q.tint.y, col.z * q.tint.z};
            for (u32 i = 0; i + 2 < sub.index_count; i += 3) raster(at[m.indices[sub.first_index + i]], at[m.indices[sub.first_index + i + 1]], at[m.indices[sub.first_index + i + 2]], clear ? vec3{.75f, .85f, .95f} : col, clear ? .22f : 1.f, th, !vm);
        }
    }
    std::vector<u8> cut((size_t)(sheet.w * sheet.h) * 4, 255); for (int y = 0; y < sheet.h; y++) for (int x = 0; x < sheet.w; x++) { vec3 c; for (int j = 0; j < SS; j++) for (int i = 0; i < SS; i++) c += px[(size_t)((y * SS + j) * W + x * SS + i)]; c = c / (f32)(SS * SS); const int cx = std::abs(x - sheet.w / 2), cy = std::abs(y - sheet.h / 2); if ((cx == 0 && cy < 5) || (cy == 0 && cx < 5)) c = {1, .2f, .2f}; const u8 q[3] = {(u8)(sat(c.x) * 255), (u8)(sat(c.y) * 255), (u8)(sat(c.z) * 255)}; std::memcpy(&cut[(size_t)(y * sheet.w + x) * 4], q, 3); }
    sheet.add(cut, "");
}
struct Drawn { std::vector<DrawItem> items; std::vector<mat4> skin; mat4 to_eye; f32 fov, znear, at; };          // a copy of one picture: other threads look at the triangles while the next pictures are made
static Drawn copy_drawn(f32 at) { Drawn d; for (const DrawItem& q : b.out.draws) if ((q.flags & DRAW_VIEWMODEL) || q.mesh == rig_mesh()) { d.items.push_back(q); mesh_file(q.mesh); } d.skin = probe().skin; d.to_eye = inverse_affine(mat_trs(b.v.eye, b.v.rot)); d.fov = b.out.frame.cam.viewmodel_fov_y; d.znear = b.out.frame.cam.znear; d.at = at; return d; }
// Which of 25 points in a square round the crosshair (half its side: `half`, at a distance of 1) lie behind this triangle, one bit each.
static u32 over_crosshair(const vec3 (&t)[3], f32 half) {
    vec2 q[3]; for (int k = 0; k < 3; k++) q[k] = {t[k].x / -t[k].z, t[k].y / -t[k].z}; if (std::min({q[0].x, q[1].x, q[2].x}) > half || std::max({q[0].x, q[1].x, q[2].x}) < -half || std::min({q[0].y, q[1].y, q[2].y}) > half || std::max({q[0].y, q[1].y, q[2].y}) < -half) return 0;
    u32 bits = 0; for (int i = 0; i < 25; i++) { const vec2 p{half * (f32)(i % 5 - 2) * .4f, half * (f32)(i / 5 - 2) * .4f}; int side = 0; for (int k = 0; k < 3; k++) { const vec2 a = q[k], c = q[(k + 1) % 3]; side += (c.x - a.x) * (p.y - a.y) - (c.y - a.y) * (p.x - a.x) > 0 ? 1 : -1; } if (std::abs(side) == 3) bits |= 1u << i; } return bits;
}
static Close closest(const Drawn& d) {
    Close r; const f32 h = std::tan(d.fov * .5f), w = h * 2.4f, znear = d.znear; std::vector<vec3> at;          // 2.4: also right on a very wide screen
    for (const DrawItem& q : d.items) {
        const MeshData& m = mesh_file(q.mesh); if (m.lods.empty()) continue; at.resize(m.verts.size()); const mat4 x = d.to_eye * q.xform; const bool arm = !m.skin.empty() && !d.skin.empty();
        for (size_t i = 0; i < at.size(); i++) { const vec3 v{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}; if (arm) { vec3 o; for (int k = 0; k < 4; k++) if (const f32 g = (f32)m.skin[i].weight[k] / 255.f; g > 0) o += mul_point(d.skin[m.skin[i].joint[k]], v) * g; at[i] = o; } else at[i] = mul_point(x, v); }
        for (u32 s = 0; s < m.lods[0].submesh_count; s++) {
            if (!(q.submesh_mask >> std::min(s, 63u) & 1)) continue;
            const SubMesh& sub = m.subs[m.lods[0].first_submesh + s];
            for (u32 i = 0; i + 2 < sub.index_count; i += 3) {
                const vec3 t[3] = {at[m.indices[sub.first_index + i]], at[m.indices[sub.first_index + i + 1]], at[m.indices[sub.first_index + i + 2]]}; const int behind = (t[0].z > -znear) + (t[1].z > -znear) + (t[2].z > -znear); if (behind == 3) continue;
                if (!behind) r.veil |= over_crosshair(t, h * .2f);
                if (behind) { vec2 e[2]; int n = 0; for (int k = 0; k < 3 && n < 2; k++) { const vec3 &u = t[k], &v = t[(k + 1) % 3]; if ((u.z > -znear) != (v.z > -znear)) { const f32 c = (-znear - u.z) / (v.z - u.z); e[n++] = {lerpf(u.x, v.x, c), lerpf(u.y, v.y, c)}; } } for (int k = 0; k <= 8 && n == 2; k++) { const f32 c = (f32)k / 8; if (std::fabs(lerpf(e[0].x, e[1].x, c)) < w * znear && std::fabs(lerpf(e[0].y, e[1].y, c)) < h * znear) { r.cut = true; r.what = sub.material; } } }
                else if (const vec3 c = (t[0] + t[1] + t[2]) / 3.f; std::fabs(c.x) < -c.z * h * 1.78f && std::fabs(c.y) < -c.z * h && -c.z < r.nearest) { r.nearest = -c.z; if (!r.cut) r.what = sub.material; }
            }
        }
    }
    return r;
}
// How much of a picture as wide as 16:9 the first person takes: its highest point and its rightmost one, -1..1.
struct Extent { f32 top = -1, right = -1; };
static Extent extent(const Drawn& d) {
    Extent e; const f32 h = std::tan(d.fov * .5f), w = h * 16.f / 9.f;
    for (const DrawItem& q : d.items) {
        const MeshData& m = mesh_file(q.mesh); const mat4 x = d.to_eye * q.xform; const bool arm = !m.skin.empty() && !d.skin.empty();
        for (size_t i = 0; i < m.verts.size(); i++) {
            const vec3 v{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}; vec3 c = arm ? vec3{} : mul_point(x, v);
            for (int k = 0; arm && k < 4; k++) c += mul_point(d.skin[m.skin[i].joint[k]], v) * ((f32)m.skin[i].weight[k] / 255.f);
            if (c.z > -d.znear) continue;
            const f32 u = c.x / (-c.z * w), n = c.y / (-c.z * h); if (std::fabs(u) < 1 && std::fabs(n) < 1) { e.top = std::max(e.top, n); e.right = std::max(e.right, u); }
        }
    }
    return e;
}
static f32 angle(quat a, quat q) { return 2.f * std::acos(std::min(1.f, std::fabs(dot(a, q)))) / DEG; }
static bool finite(const Xf& x) { return std::isfinite(x.p.x + x.p.y + x.p.z + x.r.x + x.r.y + x.r.z + x.r.w); }
struct Worst { f32 v = 0, t = 0; void most(f32 x, f32 at) { if (x > v) { v = x; t = at; } } };
constexpr f32 LOW = 1.f;                                    // elbows are measured from a metre below the eyes, so that the number is never negative

// One action of one gun, `per` pictures to a tick (0 = one picture for two ticks, 30 a second), and .5 s of what comes after it.
struct Row { bool ok = false; const char* what = ""; Worst bend[2], twist[2], end[2], high[2], move, turn, late, elbow; f32 nearest = 9, near_t = 0, veiled = 0; bool cut = false; std::string cut_what; f32 cut_t = 0; std::vector<Xf> track; f64 us = 0; int frames = 0; };
static f64 spent[3];
static Row play(const std::string& k, WeaponId id, u16 attach, int per, bool triangles, f32 lets_go = 0) {
    b.luck = 1 + (u32)id * 977u; for (char ch : k) b.luck = b.luck * 31u + (u8)ch;          // other dice for every gun and every action, the same at 60 and at 240 pictures a second
    const u64 w0 = SDL_GetTicksNS(); Row r; Begun a = begin(k, id, attach, 0, 0, false); if (lets_go > 0) a.len = lets_go; spent[0] += (f64)(SDL_GetTicksNS() - w0) * 1e-9; const u64 w1 = SDL_GetTicksNS(); if (!a.ok) return r; r.ok = true; f32 t = 0; Xf last[3]; vec3 joint[2]; bool any = false; const f32 total = a.len + .5f; const int mag = node_id("mag"), box = node_id("box"), rounds = node_id("rounds"), dart = node_id("bolt_ammo"), rocket = node_id("rocket"); int odd = 0; WeaponId held = WeaponId::None; std::vector<Drawn> drawn;
    while (t < total) {
        const bool on = t < a.len; PlayerCmd c = on ? a.cmd : PlayerCmd{}; if (t > .35f) c.down &= ~BTN_FIRE; b.tick(c); a.cmd.pressed = 0; t += DT; if (a.every && on) a.every(t); else if (a.every && b.me().act != Act::None && !a.act) { b.me().act = Act::None; b.me().act_t = b.me().act_len = 0; b.me().use_target = -1; b.me().reviving = -1; b.me().stance = Stance::Stand; b.me().cart = -1; } else if (a.every && !on) { b.me().stance = Stance::Stand; b.me().cart = -1; }
        if (per == 0 && (odd ^= 1)) continue;
        const int n = std::max(1, per);
        for (int i = 0; i < n; i++) {
            const f32 dt = per ? DT / (f32)per : 2 * DT; const u64 t0 = SDL_GetTicksNS(); b.look(dt, (f32)(i + 1) / (f32)n); r.us += (f64)(SDL_GetTicksNS() - t0) * 1e-3; r.frames++; const Probe& q = probe(); if (!q.drawn) { any = false; continue; }
            const Xf now[3] = {q.gun, q.hand[0], q.hand[1]}; const bool same_gun = q.id == held; held = q.id; const f32 at = a.act && b.me().act == a.act->act ? share() : t / a.len;
            for (int j = 0; j < 3; j++) { if (!finite(now[j])) r.move.most(999, at); if (any && same_gun) { static const char* const WHAT[3] = {"gun", "left hand", "right hand"}; const f32 d = dist(now[j].p, last[j].p) * 100, q_ = angle(now[j].r, last[j].r); if (d > r.move.v || q_ > r.turn.v) r.what = WHAT[j]; r.move.most(d, at); r.turn.most(q_, at); } last[j] = now[j]; }
            for (int s = 0; s < 2; s++) { if (any && same_gun) r.elbow.most(dist(q.look[s].elbow, joint[s]) * 100, at); joint[s] = q.look[s].elbow; }
            any = true;
            for (int s = 0; s < 2; s++) { r.bend[s].most(q.look[s].bend, at); r.twist[s].most(std::fabs(q.look[s].twist), at); r.end[s].most(.085f - q.look[s].hidden, at); r.high[s].most(LOW + q.look[s].elbow.y, at); }
            if (triangles) drawn.push_back(copy_drawn(at));
            if (i == n - 1) r.track.push_back(q.gun), r.track.push_back(q.hand[0]);
            if ((k == "reload" || k == "reload_empty") && b.me().act == a.act->act && share() >= .665f) for (int id_ : {mag, box, rounds, dart, rocket}) for (const fp::Part& x : gun_data(id).parts) if (x.id == id_) { const Xf seat = q.gun * x.seat; if (!q.shown[id_]) r.late.most(99, at); else if (id_ != rounds) r.late.most(dist(q.node[id_].p, seat.p) * 1000, at); }
        }
    }
    spent[1] += (f64)(SDL_GetTicksNS() - w1) * 1e-9; const u64 w2 = SDL_GetTicksNS();
    if (triangles) {
        std::vector<Close> seen_(drawn.size()); std::atomic<size_t> next{0}; std::vector<std::thread> team; for (int i = 0; i < 6; i++) team.emplace_back([&] { for (size_t j; (j = next++) < drawn.size();) seen_[j] = closest(drawn[j]); }); for (std::thread& w : team) w.join();
        int n = 0, veiled = 0; for (size_t j = 0; j < drawn.size(); j++) if (drawn[j].at < 1) { n++; veiled += std::popcount(seen_[j].veil) > 12; } r.veiled = (f32)veiled / (f32)std::max(1, n);
        for (size_t j = 0; j < drawn.size(); j++) { if (seen_[j].nearest < r.nearest) { r.nearest = seen_[j].nearest; r.near_t = drawn[j].at; } if (seen_[j].cut && !r.cut) { r.cut = true; r.cut_what = seen_[j].what; r.cut_t = drawn[j].at; } }
    }
    spent[2] += (f64)(SDL_GetTicksNS() - w2) * 1e-9;
    return r;
}
static void live(bool table); static void ladders(bool table);
// How a gun feels in the hands, in numbers: one shot, and for automatic guns a second of fire. No two guns may feel the same: the owner of this game picked that up after one evening.
struct Felt { f32 back = 0, back_t = 0, up = 0, turn = 0, turn_t = 0, low = 0, still = 0, row_back = 0, row_turn = 0, row_tip = 0, shake = 0, nod = 0; bool row = false; };
static Felt feel_of(WeaponId id, bool aimed) {
    b.luck = 1; Felt r; Begun a = begin(aimed ? "aim" : "hip", id, 0, 0, 0, false); PlayerCmd c = a.cmd; run(c, .7f); const Xf was = probe().gun; const vec3 nose{0, 0, -.30f}, tip0 = was.p + rotate(was.r, nose);
    auto pitch = [&] { const vec3 d = rotate(conj(was.r) * probe().gun.r, {0, 0, -1}); return std::asin(clampf(d.y, -1, 1)) / DEG; }; auto roll = [&] { const vec3 d = rotate(conj(was.r) * probe().gun.r, {1, 0, 0}); return std::asin(clampf(d.y, -1, 1)) / DEG; };
    PlayerCmd shot = c; shot.down |= BTN_FIRE; shot.pressed = BTN_FIRE; f32 t = 0, last = 0; std::vector<f32> far; const bool rest = wdef(id).mode == FireMode::Pump || wdef(id).mode == FireMode::Bolt || wdef(id).mag < 2;          // pump, bolt and reload would count as part of the shot
    for (int i = 0; i < 90; i++) {
        b.tick(i ? c : shot); if (rest) { b.me().act = Act::None; b.me().act_t = 0; b.me().chambered = true; b.me().held().mag = 1; } for (int k = 1; k <= 4; k++) {
            b.look(DT / 4, (f32)k / 4); t += DT / 4; const Xf now = probe().gun; const f32 back = (now.p.z - was.p.z) * 100, up = (now.p.y - was.p.y) * 100, q = pitch(); if (std::fabs(back) > std::fabs(r.back)) { r.back = back; r.back_t = t; } if (std::fabs(q) > std::fabs(r.turn)) { r.turn = q; r.turn_t = t; } r.up = std::max(r.up, up); r.low = std::min(r.low, q); far.push_back(dist(now.p + rotate(now.r, nose), tip0));
        }
    }
    f32 most = 0; for (f32 q : far) most = std::max(most, q); for (size_t i = 0; i < far.size(); i++) if (far[i] > std::max(.008f, most * .18f)) last = (f32)(i + 1) * DT / 4; r.still = last;
    if (wdef(id).mode != FireMode::Auto) return r;
    r.row = true; run(c, .6f); PlayerCmd hold = c; hold.down |= BTN_FIRE; hold.pressed = BTN_FIRE; std::vector<vec3> at; f64 n = 0, sb = 0, sq = 0, sr = 0;
    for (int i = 0; i < 84; i++) { b.tick(hold); hold.pressed = 0; b.me().held().mag = 20; for (int k = 1; k <= 4; k++) { b.look(DT / 4, (f32)k / 4); if (i < 42) continue; const Xf now = probe().gun; n++; sb += (now.p.z - was.p.z) * 100; sq += pitch(); sr += roll(); at.push_back(now.p + rotate(now.r, nose)); } }
    r.row_back = (f32)(sb / n); r.row_turn = (f32)(sq / n); r.row_tip = (f32)(sr / n); vec3 mid; for (vec3 q : at) mid += q / (f32)at.size(); for (vec3 q : at) r.shake += length2(q - mid) / (f32)at.size(); r.shake = std::sqrt(r.shake) * 1000; for (int i = 0; i < 60; i++) { b.tick(c); b.look(DT); r.nod = std::min(r.nod, pitch()); } return r;
}
static void feels(const std::string& only, bool table) {
    std::vector<std::pair<WeaponId, Felt>> all; if (table) std::printf("%-12s %-22s %-18s %-9s %-9s %-10s %s\n", "gun, a shot", "back cm (at ms)", "up deg (at ms)", "lifts cm", "dips deg", "still ms", "a row of shots: back cm, up deg, tip deg, shake mm, nod after it");
    for (const bool aimed : {false, true}) for (WeaponId id : GUNS) if (id != WeaponId::BoxCutter) {
        const std::string gun = std::string(wdef(id).mesh).substr(4); if (!only.empty() && gun != only) continue; const Felt f = feel_of(id, aimed); if (!aimed) all.push_back({id, f});
        if (table) { std::printf("%-12s %6.1f (%3.0f)        %6.1f (%3.0f)     %5.1f     %5.1f     %5.0f     ", (gun + (aimed ? " aims" : "")).c_str(), f.back, f.back_t * 1000, f.turn, f.turn_t * 1000, f.up, f.low, f.still * 1000); if (f.row) std::printf("%4.1f  %4.1f  %4.1f  %4.1f  %4.1f", f.row_back, f.row_turn, f.row_tip, f.shake, f.nod); std::printf("\n"); }
    }
    auto apart = [](const Felt& x, const Felt& y) { auto l = [](f32 a, f32 b2, f32 one) { return std::log2(std::max(a, one) / std::max(b2, one)); }; const f32 q[6] = {l(std::fabs(x.turn), std::fabs(y.turn), .4f), l(std::fabs(x.back), std::fabs(y.back), .4f), 1.3f * l(x.turn_t, y.turn_t, .012f), l(x.still, y.still, .05f), x.row && y.row ? .7f * l(x.shake, y.shake, 1.f) : 0.f, (x.turn * y.turn < 0 ? 2.f : 0.f) + (x.back * y.back < 0 ? 2.f : 0.f)}; f32 s = 0; for (f32 v : q) s += v * v; return std::sqrt(s); };
    for (size_t i = 0; i < all.size(); i++) for (size_t j = 0; j < i; j++) { const f32 d = apart(all[i].second, all[j].second); if (table && d < 1.1f) std::printf("close to each other: %s and %s (%.2f)\n", wdef(all[i].first).mesh + 4, wdef(all[j].first).mesh + 4, d); CHECK(d > .75f, "%s and %s feel the same (%.2f apart)", wdef(all[i].first).name, wdef(all[j].first).name, d); }
}
static int checks(const std::string& only_gun, const std::string& only_action, bool table) {
    if (only_action == "kick") { feels(only_gun, table); std::printf("%s: %d checks failed\n", failed ? "FAILED" : "ok", failed); return failed ? 1 : 0; }
    if (only_action == "ladder") { ladders(table); std::printf("%s: %d checks failed\n", failed ? "FAILED" : "ok", failed); return failed ? 1 : 0; }
    if (only_action == "rules") { live(table); std::printf("%s: %d checks failed\n", failed ? "FAILED" : "ok", failed); return failed ? 1 : 0; }
    for (int i = 1; i < (int)WeaponId::COUNT; i++) if (weapon_ready((WeaponId)i)) CHECK(std::find(GUNS.begin(), GUNS.end(), (WeaponId)i) != GUNS.end(), "%s is on sale, but data/viewmodel/%s.json does not exist", wdef((WeaponId)i).name, wdef((WeaponId)i).mesh);
    std::vector<std::string> names; for (const Situation& q : SITUATIONS) names.push_back(q.name); for (const Action& q : ACTIONS) names.push_back(q.name); f64 us = 0; int frames = 0; const u64 r0 = SDL_GetTicksNS(); f64 longest = 0; for (WeaponId id : GUNS) { const u64 r1 = SDL_GetTicksNS(); gun_data(id); longest = std::max(longest, (f64)(SDL_GetTicksNS() - r1) * 1e-6); } std::printf("reading the data of all guns: %.1f ms, the slowest one %.1f ms\n", (f64)(SDL_GetTicksNS() - r0) * 1e-6, longest);
    if (table) std::printf("%-9s %-13s %-18s %-18s %-16s %-14s %-12s %s\n", "gun", "action", "wrist bend L/R", "roll L/R", "sleeve end cm", "nearest cm", "cm, deg/frame", "highest place of the elbows above the eyes in cm, (at) = moment, share of the action");
    for (WeaponId id : GUNS) {
        const std::string gun = std::string(wdef(id).mesh).substr(4); if (!only_gun.empty() && gun != only_gun) continue;
        // He shoots through the sights and lets go of them at any moment while his hand works the bolt: it must not come so close to the eye that it is cut open.
        if (const FireMode q = wdef(id).mode; (only_action.empty() || only_action == "aimfire") && (q == FireMode::Bolt || q == FireMode::Pump)) for (const f32 t : {.25f, .45f, .65f, .85f, 1.2f, 1.4f, 1.6f}) { const Row z = play("aimfire", id, 0, 0, true, t); CHECK(!z.cut, "%s aimfire: %s is cut open by the near plane when he lets go of the sights %.2f s after the shot", gun.c_str(), z.cut_what.c_str(), t); }
        for (const std::string& k : names) {
            if (!only_action.empty() && k != only_action) continue;
            const Row r = play(k, id, 0, 4, false); if (!r.ok) continue; const Row z = play(k, id, 0, 0, true); us += r.us; frames += r.frames; const char *g = gun.c_str(), *n = k.c_str();
            if (table) std::printf("%-9s %-13s %3.0f(%.2f) %3.0f(%.2f) %4.0f(%.2f) %4.0f(%.2f) %4.1f %4.1f       %4.1f(%.2f)%s  %4.1f %4.1f, elbow %4.1f(%.2f), high %4.0f(%.2f) %4.0f(%.2f), crosshair hidden %2.0f %%%s\n", g, n, r.bend[0].v, r.bend[0].t, r.bend[1].v, r.bend[1].t, r.twist[0].v, r.twist[0].t, r.twist[1].v, r.twist[1].t, r.end[0].v * 100, r.end[1].v * 100, z.nearest * 100, z.near_t, z.cut ? " CUT" : "    ", r.move.v, r.turn.v, r.elbow.v, r.elbow.t, (r.high[0].v - LOW) * 100, r.high[0].t, (r.high[1].v - LOW) * 100, r.high[1].t, z.veiled * 100, r.late.v > .5f ? "  magazine late" : "");
            // An elbow above the eyes means a sleeve right across the picture: nobody handles a gun like that.
            for (int side = 0; side < 2; side++) CHECK(r.high[side].v < LOW, "%s %s: the %s elbow rises %.1f cm above the eyes at %.2f", g, n, side ? "right" : "left", (r.high[side].v - LOW) * 100, r.high[side].t);
            // Enemies do not wait until he has loaded: hands and gun leave the middle of the picture free, but for a moment.
            if (k == "reload" || k == "reload_empty" || k == "shell") CHECK(z.veiled < .125f, "%s %s: hands or gun hide the crosshair for %.0f %% of the time", g, n, z.veiled * 100);
            CHECK(!z.cut, "%s %s: %s is cut open by the near plane at %.2f", g, n, z.cut_what.c_str(), z.cut_t); CHECK(r.end[0].v < .01f && r.end[1].v < .01f, "%s %s: the end of a sleeve shows, %.1f / %.1f cm at %.2f / %.2f", g, n, r.end[0].v * 100, r.end[1].v * 100, r.end[0].t, r.end[1].t);
            CHECK(r.move.v < (thrust(k) ? 7.5f : 4.5f) && r.turn.v < 14.f, "%s %s: %s jumps %.1f cm (at %.2f), %.1f degrees (at %.2f) in 1/240 s", g, n, r.what, r.move.v, r.move.t, r.turn.v, r.turn.t); CHECK(r.elbow.v < (thrust(k) ? 9.f : 5.5f), "%s %s: an elbow jumps %.1f cm (at %.2f) in 1/240 s", g, n, r.elbow.v, r.elbow.t); CHECK(r.late.v < 1.5f, "%s %s: magazine is %.1f mm off its seat at %.2f although the rounds count", g, n, r.late.v, r.late.t);
            // The same input at 60 pictures a second must look the same as at 240. One tick earlier or later is fine.
            const Row s = play(k, id, 0, 1, false); f32 off = 0, off_r = 0, at = 0;
            for (size_t i = 0; i < std::min(s.track.size(), r.track.size()); i++) {
                f32 d = 1e9f, d_r = 1e9f; for (size_t j : {i, i - 2, i + 2}) if (j < r.track.size()) { d = std::min(d, dist(s.track[i].p, r.track[j].p) * 1000); d_r = std::min(d_r, angle(s.track[i].r, r.track[j].r)); }
                if (d > off) { off = d; at = (f32)(i / 2) * DT; }
                off_r = std::max(off_r, d_r);
            }
            const bool shot = k == "fire" || k == "aimfire"; CHECK(off < (shot ? 8.f : 24.f) && off_r < (shot ? 2.f : 6.f), "%s %s: differs by %.1f mm, %.1f degrees between 60 and 240 pictures a second (at %.2f s)", g, n, off, off_r, at);
        }
        // Hands that go to something in the world must get there whatever the player looks at meanwhile: down at it, over it, or past it on either side.
        for (const char* k : {"revive", "helped", "use", "item", "breaker", "dog", "cart", "place", "place_sentry"}) if (only_action.empty() || only_action == k) for (const bool open : {false, true}) if (!open || std::strncmp(k, "place", 5) == 0) for (const vec2 look : {vec2{-60, 0}, vec2{-46, 0}, vec2{-34, 0}, vec2{-20, 0}, vec2{-30, 28}, vec2{-30, -28}, vec2{12, 0}}) {
            const vec3 before = b.stand; const f32 before_yaw = b.yaw; if (open) { b.stand = OPEN_FLOOR; b.yaw = 90 * DEG; }          // before a shelf the claymore stands close to him, on open floor as far away as he can reach
            b.pitch = look.x * DEG; b.aside = look.y * DEG; const Row r = play(k, id, 0, 4, true); b.pitch = -4 * DEG; b.aside = 0; b.stand = before; b.yaw = before_yaw; if (!r.ok) continue; us += r.us; frames += r.frames;
            if (table) std::printf("%-9s %-13s %3.0f(%.2f) %3.0f(%.2f) %4.0f(%.2f) %4.0f(%.2f) %4.1f %4.1f       %4.1f(%.2f)%s  %4.1f %4.1f, elbow %4.1f(%.2f), looking %.0f up, thing %.0f aside%s\n", gun.c_str(), k, r.bend[0].v, r.bend[0].t, r.bend[1].v, r.bend[1].t, r.twist[0].v, r.twist[0].t, r.twist[1].v, r.twist[1].t, r.end[0].v * 100, r.end[1].v * 100, r.nearest * 100, r.near_t, r.cut ? " CUT" : "    ", r.move.v, r.turn.v, r.elbow.v, r.elbow.t, look.x, look.y, open ? ", open floor" : "");
            CHECK(r.move.v < 4.5f && r.turn.v < 14.f && r.elbow.v < 5.5f, "%s %s, looking %.0f up, thing %.0f aside: %s jumps %.1f cm (at %.2f), %.1f degrees, elbow %.1f cm (at %.2f) in 1/240 s", gun.c_str(), k, look.x, look.y, r.what, r.move.v, r.move.t, r.turn.v, r.elbow.v, r.elbow.t);
            CHECK(!r.cut && r.end[0].v < .01f && r.end[1].v < .01f, "%s %s, looking %.0f up, thing %.0f aside: %s, sleeve ends %.1f / %.1f cm", gun.c_str(), k, look.x, look.y, r.cut ? r.cut_what.c_str() : "not cut", r.end[0].v * 100, r.end[1].v * 100);
        }
        // Before he lets go of the claymore the floor ahead has to stay free, there he sees where it would blow, and nothing may stir while he chooses.
        if (only_action.empty() || only_action == "place_hold") {
            Begun a = begin("place_hold", id, 0, 0, 0, false); PlayerCmd c = a.cmd; for (int i = 0; i < 24; i++) { b.tick(c); c.pressed = 0; b.look(DT); }
            const Extent e = extent(copy_drawn(0)); const int mine = node_id("mine"); const Xf at = probe().node[mine]; f32 off = 0; for (int i = 0; i < 90; i++) { b.tick(c); b.look(DT); off = std::max(off, dist(probe().node[mine].p, at.p) * 1000); }
            if (table) std::printf("%-9s place_hold    takes the picture up to %.0f %% of its height and from the left up to %.0f %% of its width, moves %.1f mm\n", gun.c_str(), 50 + 50 * e.top, 50 + 50 * e.right, off);
            CHECK(b.me().act == Act::Place && probe().shown[mine], "%s: he does not hold the claymore", gun.c_str()); CHECK(e.top < -.44f && e.right < 0, "%s: the claymore hides the floor ahead, up to %.0f %% of the height and %.0f %% of the width", gun.c_str(), 50 + 50 * e.top, 50 + 50 * e.right); CHECK(off < 4, "%s: the claymore moves by %.1f mm while he chooses its place", gun.c_str(), off);
        }
        if (only_action.empty() || only_action == "sentry_hold") {
            Begun a = begin("sentry_hold", id, 0, 0, 0, false); int n = 0; auto tick = [&] { b.tick(a.cmd); a.every((f32)++n * DT); b.look(DT); }; for (int i = 0; i < 24; i++) tick();
            const Extent e = extent(copy_drawn(0)); const int mine = node_id("mine"); const Xf at = probe().node[mine]; f32 off = 0; const vec3 grip{0, .71f, .056f}; for (int i = 0; i < 90; i++) { tick(); off = std::max(off, dist(probe().node[mine].p + rotate(probe().node[mine].r, grip), at.p + rotate(at.r, grip)) * 1000); }
            if (table) std::printf("%-9s sentry_hold   takes the picture up to %.0f %% of its height and from the left up to %.0f %% of its width, moves %.1f mm\n", gun.c_str(), 50 + 50 * e.top, 50 + 50 * e.right, off);
            CHECK(probe().shown[mine], "%s: he does not hold the sentry gun", gun.c_str()); CHECK(e.top < -.30f && e.right < 0, "%s: the sentry gun hides the floor ahead, up to %.0f %% of the height and %.0f %% of the width", gun.c_str(), 50 + 50 * e.top, 50 + 50 * e.right); CHECK(off < 4, "%s: the sentry gun moves by %.1f mm while he chooses its place", gun.c_str(), off);
        }
        // Steady motion at 144 pictures a second, where ticks and pictures never fall together: the speed may not flicker from one picture to the next.
        for (const char* k : {"hip", "walk", "sprint", "aim"}) if (only_action.empty() || only_action == k) {
            Begun a = begin(k, id, 0, 0, 0, false); if (!a.ok) continue;
            for (int i = 0; i < 90; i++) { b.tick(a.cmd); b.look(DT); }
            f64 rest = 0; vec3 p1, v1; f32 worst = 0; const f32 dt = 1.f / 144; for (int i = 0; i < 288; i++) { rest += dt; while (rest >= DT) { b.tick(a.cmd); rest -= DT; } b.look(dt, (f32)(rest / DT)); const vec3 p = probe().gun.p + rotate(probe().gun.r, {0, 0, -.3f}), v = (p - p1) / dt; if (i > 2) worst = std::max(worst, length(v - v1)); p1 = p; v1 = v; }
            if (table) std::printf("%-9s %-13s speed changes by at most %.3f m/s from picture to picture at 144 a second\n", gun.c_str(), k, worst);
            CHECK(worst < .05f, "%s %s flickers at 144 pictures a second: speed changes by %.3f m/s from one to the next", gun.c_str(), k, worst);
        }
        // Sights: the eye exactly behind them, the bead exactly on the crosshair and the gun upright, with every sight that fits.
        if (only_action.empty() || only_action == "aim") for (const char* sight : {"", "reddot", "holo", "scope"}) {
            u16 bit = 0; attach_named(sight, bit); if (bit && !(wdef(id).allowed_attach & bit)) continue; if (id == WeaponId::BoxCutter) continue; Begun a = begin("aim", id, bit, 0, 0, false); f32 off = 0, tilt = 0; for (int i = 0; i < 90; i++) { b.tick(a.cmd); b.look(DT); off = std::max(off, length(vec3{probe().sight.x, probe().sight.y, 0}) * 1000); const vec3 to = normalize(probe().bead - probe().sight); tilt = std::max({tilt, std::atan2(length(vec3{to.x, to.y, 0}), -to.z) / DEG, std::fabs(rotate(probe().gun.r, {1, 0, 0}).y) / DEG}); }
            if (table) std::printf("%-9s aim %-9s eye %.2f mm off the line of the sights, gun %.3f degrees off the line of sight\n", gun.c_str(), *sight ? sight : "irons", off, tilt);
            CHECK(off < .6f && tilt < .12f, "%s with %s: eye %.2f mm off, gun turned by %.2f degrees", gun.c_str(), *sight ? sight : "its own sights", off, tilt);
        }
        // Through a scope: .65 s after a shot the picture is open again, also while he works the bolt. He wants to see whether he has hit. (Only the crossbow is loaded right after its shot.)
        if (only_action.empty() || only_action == "aimfire") for (const char* sight : {"", "scope"}) {
            u16 bit = 0; attach_named(sight, bit); if (bit ? !(wdef(id).allowed_attach & bit) : !(gun_scope(id) > 0)) continue; Begun a = begin("aimfire", id, bit, 0, 0, false); if (!a.ok) continue; f32 shade = 0, when = 0, open_at = 0;
            for (int i = 0; i < 150; i++) { a.cmd.down = i < 3 ? a.cmd.down : BTN_ADS; b.tick(a.cmd); if (b.me().act == Act::Reload || b.me().act == Act::ReloadEmpty) break; a.cmd.pressed = 0; b.look(DT); const PostParams& q = b.out.frame.post; const f32 t = (f32)(i + 1) * DT, in = q.scope > .5f ? 1.6f * length(vec3{q.scope_at.x, q.scope_at.y, 0}) / .86f : 1.f; if (in > .12f) open_at = t; if (t > .65f && in > shade) shade = in, when = t; }          // 1.6 and .86: how far the dark crescent reaches into the picture, tonemap.frag
            if (table) std::printf("%-9s aimfire %-9s scope: open %.2f s after the shot; later the shadow covers up to %.0f %% of the radius (at %.2f s)\n", gun.c_str(), *sight ? sight : "its own", open_at, shade * 100, when);
            CHECK(shade < .25f, "%s with %s: %.2f s after a shot the shadow still covers %.0f %% of the radius of the scope", gun.c_str(), *sight ? sight : "its own scope", when, shade * 100);
        }
    }
    if (!frames) { std::fprintf(stderr, "nothing to check: %s has no %s\n", only_gun.c_str(), only_action.c_str()); return 2; }
    if (only_action.empty()) feels(only_gun, table);
    if (only_gun.empty() && only_action.empty()) ladders(table), live(table);
    CHECK(data_errors() == 0, "%d mistakes in data/viewmodel (each one is in the log)", data_errors()); std::printf("time: %.1f s start, %.1f s play, %.1f s triangles\n", spent[0], spent[1], spent[2]); std::printf("%s: %d checks failed, %.1f microseconds of processor time a picture (%d pictures)\n", failed ? "FAILED" : "ok", failed, us / std::max(1, frames), frames); return failed ? 1 : 0;
}

// ---- on a ladder ----
// The rules of the game drive him up and down every ladder of the store, at every speed and with everything that can happen on the way. Measured on the vertices of his gloves and sleeves, in the axes of the ladder:
// a hand that holds on touches what it holds, nothing goes through steel, nothing jumps, no arm lies across the view.
struct Arms { std::vector<u32> finger[2][5], palm[2], sleeve[2]; };          // vertices of the first look, by side
static const Arms& arm_parts() {
    static Arms a; static bool done = false; if (done) return a; done = true; const MeshData& m = mesh_file(rig_mesh()); const Skeleton& sk = *skeleton_get("fparms"); std::vector<u8> seen_(m.verts.size()); const u64 mask = rig_mask(0);
    for (u32 s = 0; s < m.lods[0].submesh_count; s++) if (mask >> std::min(s, 63u) & 1) { const SubMesh& sub = m.subs[m.lods[0].first_submesh + s]; const bool leather = std::string(sub.material).find("glove") != std::string::npos;
        for (u32 i = 0; i < sub.index_count; i++) { const u32 v = m.indices[sub.first_index + i]; if (std::exchange(seen_[v], 1)) continue; int best = 0; for (int k = 1; k < 4; k++) if (m.skin[v].weight[k] > m.skin[v].weight[best]) best = k; const std::string& bone = sk.bones[m.skin[v].joint[best]].name; const int side = bone.ends_with("_r"); static const char* const F[5] = {"thumb", "index", "middle", "ring", "pinky"};
            int f = -1; for (int k = 0; k < 5; k++) if (bone.starts_with(F[k])) f = k; if (f >= 0) a.finger[side][f].push_back(v); else if (bone.starts_with("hand")) a.palm[side].push_back(v); else if (!leather) a.sleeve[side].push_back(v); } }
    return a;
}
// Distance from a point to the steel of a ladder, below zero inside it. As ladder() in art/map/upper_look.py draws it: round rungs, flat rails, round handrails that begin above the floor. `what`: 0 rung, 1 flat rail, 2 handrail.
static f32 steel(vec3 p, f32 h, int& what) {
    auto sq = [](f32 v) { return v * v; };
    const f32 x = std::fabs(p.x); f32 d = 9; what = 0; { const f32 y = p.y - RUNG * clampf(std::round(p.y / RUNG), 1.f, std::floor(h / RUNG + .001f)); if (x < .25f) d = std::sqrt(y * y + p.z * p.z) - .0145f; }
    if (p.y > 0 && p.y < h + .1f) { const f32 u = std::fabs(x - .25f) - .006f, w = std::fabs(p.z) - .0275f, q = std::sqrt(sq(std::max(u, 0.f)) + sq(std::max(w, 0.f))) + std::min(std::max(u, w), 0.f); if (q < d) d = q, what = 1; }
    if (p.y > h + .1f && p.y < h + 1.f) if (const f32 q = std::sqrt(sq(x - lerpf(.25f, .3125f, sat((p.y - h - .1f) / .25f))) + p.z * p.z) - .019f; q < d) d = q, what = 2; return d;
}
struct Way { const char* name; f32 seconds; bool above; f32 look; f32 pitch; std::function<void(f32, PlayerCmd&)> steer; f32 fov = 80, wide = 16.f / 9.f, quick = 1; };          // look: which way he looks, in degrees from the way he faces who climbs. steer: seconds since the start. quick: how many times as fast as a calm climb it goes, the hands may be that much faster too
static const char* const FINGERS[6] = {"thumb", "index finger", "middle finger", "ring finger", "little finger", "palm"};
struct Climbed { std::string part[3]; vec3 place[3]; bool firm[3] = {}; Worst gap, deep[3], sleeve, move, turn, elbow, end; const char* loose = ""; f32 nearest = 9, veiled = 0, on_s = 0, gun_s = -1; bool cut = false; int held = 0; f32 cut_t = 0; int mode = 0; bool top = false; };
static Climbed climbed(const Way& w, const Ladder& q, int per, bool shapes, int skin) {
    GfxSettings gs = gfx_settings(); const f32 fov0 = gs.fov_deg; gs.fov_deg = w.fov; gfx_apply_settings(gs); const vec3 stand0 = b.stand; const f32 yaw0 = b.yaw, pitch0 = b.pitch, wide0 = b.wide; b.wide = w.wide;
    const vec3 dir{-std::sin(q.yaw), 0, -std::cos(q.yaw)}; b.stand = q.foot + (w.above ? dir * .62f + vec3{0, q.height + .02f, 0} : dir * -1.05f + vec3{0, .02f, 0}); b.yaw = q.yaw + w.look * DEG; b.pitch = w.pitch * DEG; b.start(WeaponId::AssemblyRequired, 0, 0, skin); Climbed r; f32 t = 0, off = 0; int odd = 0; bool any = false, was = false; Xf last[2], last_l[2]; vec3 joint[2], joint_l[2]; std::vector<Drawn> drawn; const Arms& parts = arm_parts(); const MeshData& mesh = mesh_file(rig_mesh()); u32 before = 0;
    while (t < w.seconds) {
        PlayerCmd c; w.steer(t, c); c.pressed = c.down & ~before; before = c.down; b.tick(c); t += DT; if (per == 0 && (odd ^= 1)) continue; const int n = std::max(1, per);
        for (int i = 0; i < n; i++) {
            b.look(per ? DT / (f32)per : 2 * DT, (f32)(i + 1) / (f32)n); const Probe& a = probe(); const ClimbHands& c_ = a.climb; const bool on = c_.on >= 1; if (on) r.on_s = t, was = true, off = 0; else if (was && a.drawn) { off += DT / (f32)n; if (c_.on <= 0 && r.gun_s < 0) r.gun_s = t - r.on_s; } if (c_.mode == 4) r.top = true; r.mode |= 1 << c_.mode;
            const Xf eye{b.v.eye, b.v.rot}, to = inverse(c_.frame) * eye; auto place = [&](vec3 v) { return to.p + rotate(to.r, v); }; if (!a.drawn) { any = false; continue; }
            for (int k = 0; k < 2; k++) {
                const vec3 away = c_.away[k] * c_.on; const Xf now{a.hand[k].p - away, a.hand[k].r}, here = to * now; const vec3 el = a.look[k].elbow - away, el_l = place(el); if (any) { const bool l = on || c_.on > 0; const f32 m = std::min(dist(now.p, last[k].p), l ? dist(here.p, last_l[k].p) : 9.f) * 100, tr = length(c_.away[k]) > .2f ? 0.f : std::min(angle(now.r, last[k].r), l ? angle(here.r, last_l[k].r) : 999.f), e = length(c_.away[k]) > .2f ? 0.f : std::min(dist(el, joint[k]), l ? dist(el_l, joint_l[k]) : 9.f) * 100; r.move.most(m, t); r.turn.most(tr, t); r.elbow.most(e, t); }
                last[k] = now; last_l[k] = here; joint[k] = el; joint_l[k] = el_l; if (c_.on > 0 && length(c_.away[k]) < .3f) r.end.most(.085f - a.look[k].hidden, t);          // an arm that has followed its hand out of the picture is all outside
                if (!on || !shapes) continue;
                auto vertex = [&](u32 v) { vec3 o; const vec3 p{mesh.verts[v].pos[0], mesh.verts[v].pos[1], mesh.verts[v].pos[2]}; for (int j = 0; j < 4; j++) if (const f32 g = (f32)mesh.skin[v].weight[j] / 255.f; g > 0) o += mul_point(a.skin[mesh.skin[v].joint[j]], p) * g; return place(o - away); };
                f32 nearest[6] = {9, 9, 9, 9, 9, 9}; for (int f = 0; f < 6; f++) for (u32 v : f < 5 ? parts.finger[k][f] : parts.palm[k]) { int what = 0; const vec3 at = vertex(v); const f32 d = steel(at, q.height, what); nearest[f] = std::min(nearest[f], d); if (c_.mode != 4) { if (-d * 1000 > r.deep[what].v) r.part[what] = (k ? "right " : "left ") + std::string(FINGERS[f]), r.place[what] = at, r.firm[what] = c_.holds[k]; r.deep[what].most(-d * 1000, t); } }
                if (c_.mode != 4) for (size_t j = 0; j < parts.sleeve[k].size(); j += 3) { int what = 0; const vec3 at = vertex(parts.sleeve[k][j]); if (std::fabs(b.yaw + b.turn - q.yaw) < .6f && length2(away) == 0) r.sleeve.most(-steel(at, q.height, what) * 1000, t); }
                if (c_.holds[k]) { r.held++; for (int f = 0; f < 6; f++) { if (nearest[f] * 1000 > r.gap.v) r.loose = FINGERS[f]; r.gap.most(nearest[f] * 1000, t); } }
            }
            any = true; if (shapes && c_.on > 0) { drawn.push_back(copy_drawn(t)); if (!on) drawn.back().znear = .012f; }          // on the way from the gun to the ladder they are drawn like the gun, and that begins 1 cm before the eye
        }
    }
    if (shapes) { std::vector<Close> seen_(drawn.size()); std::atomic<size_t> next{0}; std::vector<std::thread> team; for (int i = 0; i < 6; i++) team.emplace_back([&] { for (size_t j; (j = next++) < drawn.size();) seen_[j] = closest(drawn[j]); }); for (std::thread& x : team) x.join(); int veiled = 0; for (size_t j = 0; j < drawn.size(); j++) { r.nearest = std::min(r.nearest, seen_[j].nearest); veiled += std::popcount(seen_[j].veil) > 12; if (seen_[j].cut && !r.cut) r.cut = true, r.cut_t = drawn[j].at; } r.veiled = (f32)veiled / (f32)std::max<size_t>(1, drawn.size()); }
    b.stand = stand0; b.yaw = yaw0; b.pitch = pitch0; b.wide = wide0; gs.fov_deg = fov0; gfx_apply_settings(gs); return r;
}
static void ladders(bool table) {
    b.ready = false; b.start(WeaponId::AssemblyRequired, 0, 0, 0); const std::vector<Ladder> all = b.s.ladders; CHECK(!all.empty(), "no ladders in the store"); if (all.empty()) return; const f32 long_ = 2.6f; Player& p = b.me();
    auto up = [](f32, PlayerCmd& c) { c.move_y = 1; }; auto down = [](f32, PlayerCmd& c) { c.move_y = -1; };
    const std::vector<Way> ways = {
        {"up", long_, false, 0, 5, up}, {"up, sprint", 2.4f, false, 0, 5, [](f32, PlayerCmd& c) { c.move_y = 1; c.down = BTN_SPRINT; }, 80, 16.f / 9.f, 1.25f}, {"up, energy drink", 2.2f, false, 0, 5, [&p](f32, PlayerCmd& c) { c.move_y = 1; p.drink_t = 5; }, 80, 16.f / 9.f, 1.4f}, {"up, looking up", long_, false, 0, 40, up}, {"up, looking down", long_, false, 0, -28, up},
        {"down backwards", 2.6f, true, 0, -20, down}, {"down backwards, looking down", 2.6f, true, 0, -60, [](f32 t, PlayerCmd& c) { c.move_y = t < .7f ? -1.f : 1.f; }}, {"down, looking out", 2.6f, true, 180, -20, up}, {"down, energy drink", 2.2f, true, 0, -20, [&p](f32, PlayerCmd& c) { c.move_y = -1; p.drink_t = 5; }, 80, 16.f / 9.f, 1.6f},
        {"slide", 1.9f, true, 0, -10, [](f32 t, PlayerCmd& c) { c.move_y = t < .5f ? -1.f : 0.f; if (t > .5f) c.down = BTN_CROUCH; }, 80, 16.f / 9.f, 1.6f}, {"slide, stops halfway", 2.4f, true, 0, -10, [](f32 t, PlayerCmd& c) { c.move_y = t < .5f ? -1.f : 0.f; if (t > .5f && t < .72f) c.down = BTN_CROUCH; }, 80, 16.f / 9.f, 1.6f}, {"up, then slides", 2.4f, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < 1.1f ? 1.f : 0.f; if (t > 1.1f) c.down = BTN_CROUCH; }, 80, 16.f / 9.f, 1.6f},
        {"up and down in short steps", 5, false, 0, 5, [](f32 t, PlayerCmd& c) { c.move_y = t < 1 ? 1.f : std::fmod(t, .53f) < .2f ? 1.f : std::fmod(t, .53f) < .36f ? -1.f : 0.f; }}, {"slow on a controller", 5, false, 0, 5, [](f32 t, PlayerCmd& c) { c.move_y = t < .5f ? 1.f : .35f; }},
        {"waits and looks round", 6, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < .85f ? 1.f : 0.f; if (t > 1) { b.turn = std::sin((t - 1) * 1.7f) * PI; b.pitch = std::sin((t - 1) * 2.9f) * 80 * DEG; } }}, {"turns round quickly", 3, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < .85f ? 1.f : 0.f; if (t > 1) b.turn = std::min(PI, (t - 1) * 14.f); if (t > 2) b.turn = std::max(0.f, PI - (t - 2) * 14.f); }, 80, 16.f / 9.f, 1.5f},
        {"up, looks back at the top", long_, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < 1.45f ? 1.f : 0; if (t > 1.2f) b.turn = std::min(PI * .8f, (t - 1.2f) * 9.f); }},
        {"jumps off", 1.8f, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < 1 ? 1.f : 0; if (t > 1) c.down = BTN_JUMP; }}, {"is hit", 1.8f, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = 1; if (std::fabs(t - 1) < DT * .5f) { b.me().spawn_protect = 0; sim_hurt_player(b.s, 0, 30, b.me().body.pos + vec3{2, 0, 2}, -1); } }}, {"is knocked down", 2, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < 1 ? 1.f : 0; if (std::fabs(t - 1) < DT * .5f) { b.me().spawn_protect = 0; b.me().plates = 0; b.me().plate_hp = 0; sim_hurt_player(b.s, 0, 1e5f, b.me().body.pos + vec3{2, 0, 2}, -1); } }},
        {"the host moves him", 3, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < 1.2f ? 1.f : -1.f; const int i = (int)std::lround(t * 60); if (i == 54) b.me().body.pos.y += .45f; if (i == 66) b.me().body.pos.y -= .7f; if (i == 84) b.me().body.pos.y += .13f; if (i == 85) b.me().body.pos.y -= .13f; }, 80, 16.f / 9.f, 1.7f},
        {"up, field of view 60", long_, false, 0, 5, up, 60}, {"up, field of view 110", long_, false, 0, 5, up, 110}, {"up, 21:9", long_, false, 0, 5, up, 80, 2.37f}, {"up, 16:10", long_, false, 0, -15, up, 95, 1.6f}, {"waits, 21:9, 110", 5, false, 0, 0, [](f32 t, PlayerCmd& c) { c.move_y = t < .85f ? 1.f : 0.f; if (t > 1) { b.turn = std::sin((t - 1) * 1.9f) * 2.2f; b.pitch = std::sin((t - 1) * 3.1f) * 80 * DEG; } }, 110, 2.37f, 1.2f},
    };
    if (table) std::printf("%-30s %-4s %-22s %-28s %-9s %-22s %-10s %-9s %s\n", "on a ladder", "no.", "loosest hold mm", "deepest mm: rung rail pipe", "sleeve", "cm, deg, elbow/frame", "sleeve end", "nearest", "crosshair hidden, gun back after");
    for (size_t i = 0; i < ways.size(); i++) for (size_t l = 0; l < all.size(); l++) {
        const Way& w = ways[i]; if (i > 1 && l != i % all.size()) continue; const Climbed r = climbed(w, all[l], 4, false, 0), z = climbed(w, all[l], 1, true, (int)((i + l) % 4)); const char* n = w.name; const int no = (int)l;
        if (table) std::printf("%-30s %-4d %4.1f %-17s %5.1f %5.1f %5.1f          %5.1f   %4.1f(%.2f) %4.1f(%.2f) %4.1f(%.2f)  %4.1f   %4.1f%s  %2.0f %%, %.2f s, modes %x\n", n, no, z.gap.v, z.loose, z.deep[0].v, z.deep[1].v, z.deep[2].v, z.sleeve.v, r.move.v, r.move.t, r.turn.v, r.turn.t, r.elbow.v, r.elbow.t, std::max(r.end.v, z.end.v) * 100, z.nearest * 100, z.cut ? " CUT" : "", z.veiled * 100, r.gun_s, r.mode);
        CHECK(z.held > 5, "%s, ladder %d: he never held on", n, no); CHECK(z.gap.v < 15, "%s, ladder %d: the %s is %.1f mm off what the hand holds (at %.2f s)", n, no, z.loose, z.gap.v, z.gap.t);
        for (int k = 0; k < 3; k++) { static const char* const STEEL[3] = {"a rung", "a side rail", "a handrail"}; CHECK(z.deep[k].v < (k == 1 ? 3.f : 5.f), "%s, ladder %d: %s goes %.1f mm into %s at %.2f s (%.2f m beside the middle, %.2f m above the foot, %.2f m toward him, %s)", n, no, z.part[k].c_str(), z.deep[k].v, STEEL[k], z.deep[k].t, z.place[k].x, z.place[k].y, z.place[k].z, z.firm[k] ? "while it holds on" : "on its way"); }
        CHECK(r.move.v < 6.5f * w.quick && r.turn.v < 14.f && r.elbow.v < 8.5f * w.quick, "%s, ladder %d: a hand jumps %.1f cm (at %.2f), %.1f degrees (at %.2f), an elbow %.1f cm (at %.2f) in 1/240 s", n, no, r.move.v, r.move.t, r.turn.v, r.turn.t, r.elbow.v, r.elbow.t);
        CHECK(!z.cut && std::max(r.end.v, z.end.v) < .01f, "%s, ladder %d: %s (at %.2f s), the end of a sleeve is %.1f cm short (at %.2f s)", n, no, z.cut ? "an arm is cut open by the near plane" : "not cut", z.cut_t, std::max(r.end.v, z.end.v) * 100, r.end.v > z.end.v ? r.end.t : z.end.t); CHECK(z.sleeve.v < 12, "%s, ladder %d: a sleeve goes %.1f mm into the ladder at %.2f s", n, no, z.sleeve.v, z.sleeve.t); CHECK(z.veiled < .30f, "%s, ladder %d: hands hide the crosshair for %.0f %% of the time", n, no, z.veiled * 100);
    }
    b.ready = false;
}

// Everything the hands do, driven by the complete rules (player and host) in the real store: the move on the screen has to belong to what happens there, and nothing may cut it short.
static void live(bool table) {
    b.ready = false; Sim& s = b.s; s = Sim{}; sim_init(s, b.map, 7, true); sim_add_player(s, "bench", 0); sim_add_player(s, "friend", 1); sim_start(s); s.wave.timer = 1e6f; Player& p = s.players[0]; viewmodel_reset(); camera_reset(); f32 yaw = 0, pitch = 0;
    static const char* NAMES[] = {"use", "use_item", "use_breaker", "use_dog", "use_wind", "drink", "cart", "revive", "helped", "throw", "place", "callin", "mark", "medkit", "inspect", "melee", "reload", "reload_empty", "shell_in", "cycle", "draw", "holster", "mantle"}; std::map<std::string, f32> shown;
    u32 friend_keys = 0, before = 0; f32 friend_yaw = 0; auto play = [&](f32 seconds, u32 down = 0, f32 forward = 0) {                       // the same order as in session.cpp
        for (int i = 0; i < (int)std::lround(seconds * 60); i++) {
            PlayerCmd c; c.yaw = yaw; c.pitch = pitch; c.down = down; c.pressed = down & ~before; before = down; c.move_y = forward; player_tick(s, 0, c, DT); if (friend_keys) { PlayerCmd o; o.yaw = friend_yaw; o.pitch = -.9f; o.down = friend_keys; o.pressed = i ? 0 : friend_keys; player_tick(s, 1, o, DT); } std::vector<HitClaim> hits; hits.swap(s.claims); sim_apply_claims(s, hits); std::vector<OutRequest> asked; asked.swap(sim_outbox(s)); for (const OutRequest& o : asked) sim_request(s, o.pid, o.r);
            sim_tick(s, DT); for (const SimEvent& e : s.events) { camera_event(e, s, 0); viewmodel_event(e, s, 0); } s.events.clear(); b.look(DT); const GunData& d = gun_data(probe().id); for (const char* n : NAMES) if (probe().drawn && probe().move && probe().move == find_move(d, n)) shown[n] += DT;
        }
    };
    auto face = [&](vec3 at) { const vec3 d = at - p.eye_pos(); yaw = std::atan2(-d.x, -d.z); pitch = std::atan2(d.y, std::sqrt(d.x * d.x + d.z * d.z)); };
    auto put = [&](vec3 at, f32 far, f32 turn, f32 high) { vec3 q = at + vec3{-std::sin(turn), 0, -std::cos(turn)} * far; if (s.nav) { q = s.nav->nearest(q, .36f); q.y = s.nav->floor_y(q); } p.drink_t = 0; p.health = PLAYER_HP; for (Projectile& x : s.projectiles) x = Projectile{}; for (Placed& x : s.placed) x = Placed{}; for (ActiveCallin& x : s.callins) x = ActiveCallin{}; p.body.pos = q; p.body.vel = {}; face(at + vec3{0, high, 0}); play(.1f); face(at + vec3{0, high, 0}); play(.6f); shown.clear(); };
    auto expect = [&](const char* what, const char* move, f32 least) { const f32 t = shown[move]; if (table) std::printf("with the whole rules: %-28s %-13s on the screen for %.2f s (at least %.2f)\n", what, move, t, least); CHECK(t >= least, "%s: the move \"%s\" is on the screen for only %.2f s instead of %.2f", what, move, t, least); };
    auto give = [&](WeaponId id) { p.weapons[p.cur] = {id, 0, 0, (u16)wdef(id).mag, (u16)wdef(id).reserve}; p.chambered = true; p.act = Act::None; p.loadout_seq++; play(1); }; const vec3 open{-13, .02f, 14.6f}; const f32 drink = find_move(gun_data(WeaponId::AssemblyRequired), "drink")->len;
    give(WeaponId::AssemblyRequired); p.money = 90000;
    for (const Marker* m : s.map->find("vending")) { put(m->pos, 1.f, m->yaw, 1.2f); play(.55f, BTN_USE); play(1.8f); expect("drink machine", "use", .25f); expect("drink machine", "drink", drink * .9f); break; }
    put(open, 0, 0, 0); { const vec3 at = p.body.pos + vec3{0, 0, -1.f}; sim_drop_pickup(s, PickupKind::Drink, at, 1); face(at); play(.5f); shown.clear(); play(.6f, BTN_USE); play(1.8f); expect("can on the floor", "drink", drink * .9f); }
    put(open, 0, 0, 0); { const vec3 at = p.body.pos + vec3{0, 0, -1.f}; sim_drop_gun(s, {WeaponId::Layaway, 0, 0, 5, 20}, at); face(at); play(.5f); shown.clear(); play(.6f, BTN_USE); play(1.2f); expect("gun on the floor", "use_item", .3f); expect("gun on the floor", "draw", .7f); CHECK(p.held().id == WeaponId::Layaway || p.weapons[1 - p.cur].id == WeaponId::Layaway, "he did not take the gun"); }
    give(WeaponId::AssemblyRequired);
    for (size_t i = 0; i < s.interacts.size(); i++) if (const Interact& q = s.interacts[i]; q.kind == Interact::Breaker) { power_off(s, q.circuit, true); put(q.pos, 1.1f, q.yaw, 1.2f); play(3.1f, BTN_USE); expect("breaker panel", "use_breaker", 2.7f); play(1); break; }
    for (size_t i = 0; i < s.interacts.size(); i++) if (const Interact& q = s.interacts[i]; q.kind == Interact::Medicine && q.available) { put(q.pos, 1.f, q.yaw, q.pos.y < .4f ? 1.2f : 0.f); p.health = 40; play(.9f, BTN_USE); expect("medicine shelf", "use", .6f); play(1); break; }
    for (const Cart& q : s.carts) if (q.active && std::fabs(q.body.pos.x) < 30 && q.body.pos.z < 30) { put(q.body.pos, -1.5f, q.body.yaw, .8f); play(1.2f, BTN_USE, .5f); expect("cart", "cart", .9f); play(.5f); break; }
    put(open, 0, 0, 0); { Player& o = s.players[1]; o.body.pos = p.body.pos + vec3{0, 0, -1.2f}; o.spawn_protect = 0; sim_hurt_player(s, 1, 1e5f, o.body.pos, -1); face(o.body.pos + vec3{0, .4f, 0}); play(.5f); shown.clear(); play(3.1f, BTN_USE); expect("friend on the floor", "revive", 2.7f); play(.6f); CHECK(o.stance != Stance::Downed, "the friend is still on the floor"); o.body.pos = p.body.pos + vec3{0, 0, 4}; }
    put(open, 0, 0, 0); if (Enemy* e = ai_spawn(s, EnemyType::RoboDog, p.body.pos + vec3{0, 0, -1.2f}, 0, 1)) { sim_hurt_enemy(s, *e, 1e5f, HIT_BODY, e->pos, {0, 0, -1}, 0, WeaponId::AssemblyRequired, 0); face(e->pos + vec3{0, .3f, 0}); play(.5f); shown.clear(); play(3.2f, BTN_USE); expect("robot dog", "use_dog", 2.7f); for (Enemy& q : s.enemies) q = Enemy{}; play(.5f); }
    put(open, 0, 0, 0); give(WeaponId::AssemblyRequired); p.frags = 2; p.claymores = 2; p.medkits = 1; p.callins[0] = CallinId::Scan; p.callins[1] = CallinId::Mortar;
    play(.6f, BTN_FRAG); play(.9f); expect("frag", "throw", .8f); put(open, 0, 0, 0);      /* he threw it at his own feet, where it sticks: away with it before it goes off */
    play(.1f, BTN_CLAYMORE); play(1.2f); expect("claymore", "place", .75f); put(open, 0, 0, 0); CHECK(p.stance == Stance::Stand, "he is not on his feet before he takes the phone"); play(.1f, BTN_CALLIN_Q); play(1.4f); expect("phone", "callin", .8f);
    shown.clear(); play(.1f, BTN_CALLIN_E); play(.6f); expect("phone, choosing the place", "mark", .5f); play(.1f, BTN_FIRE); play(1.2f); expect("phone, choosing the place", "callin", .8f); put(open, 0, 0, 0); p.health = 40; play(.1f, BTN_MEDKIT); play(2.4f); expect("medkit", "medkit", 1.7f);
    shown.clear(); play(.1f, BTN_INSPECT); play(3); expect("look at the gun", "inspect", 2.6f); shown.clear(); play(.1f, BTN_MELEE); play(.8f); expect("knife", "melee", .45f); p.held().mag = 12; shown.clear(); play(.1f, BTN_RELOAD); play(2.4f); expect("reload", "reload", 1.85f); p.held().mag = 0; p.chambered = false; shown.clear(); play(.1f, BTN_RELOAD); play(3); expect("reload, empty", "reload_empty", 2.4f);
    give(WeaponId::Doorbuster); p.held().mag = 6; shown.clear(); play(.1f, BTN_RELOAD); play(1.6f); expect("two shells", "shell_in", .95f); shown.clear(); play(.05f, BTN_FIRE); play(.9f); expect("pump", "cycle", .4f); shown.clear(); play(.05f, BTN_WEAPON_NEXT); play(1.6f); expect("other gun", "holster", .15f); expect("other gun", "draw", .3f); play(.05f, BTN_WEAPON_NEXT); play(1.6f);
    p.body.pos = {-14.3f, .02f, 18.9f}; yaw = -PI / 2; pitch = -.15f; play(.4f); shown.clear(); play(.2f, 0, 1); play(.7f, BTN_JUMP, 1); expect("over a checkout counter", "mantle", .25f);
    put(open, 0, 0, 0); p.second_wind = true; p.spawn_protect = 0; p.plates = 0; p.plate_hp = 0; sim_hurt_player(s, 0, 1e5f, p.body.pos + vec3{0, 0, -3}, -1); play(1.2f); CHECK(p.stance == Stance::Downed && probe().drawn && probe().id == p.held().id && wdef(p.held().id).cls == WeaponClass::Pistol, "on the floor he should hold a pistol"); shown.clear(); play(.05f, BTN_FIRE); play(.4f); play(.1f, BTN_RELOAD); play(2.2f); expect("pistol on the floor", "reload", 1.f);
    play(3); CHECK(p.stance != Stance::Downed && p.second_wind, "in a break he gets up by himself after a while, and keeps his Second Wind");
    put(open, 0, 0, 0); p.spawn_protect = 0; p.plates = 0; p.plate_hp = 0; sim_hurt_player(s, 0, 1e5f, p.body.pos + vec3{0, 0, -3}, -1); play(1.2f); shown.clear(); play(2.8f, BTN_USE); expect("second wind", "use_wind", 2.f); play(.3f); CHECK(p.stance != Stance::Downed && !p.second_wind, "the second wind did not help him up");       // before he would get up by himself
    put(open, 0, 0, 0); p.second_wind = false; p.spawn_protect = 0; p.plates = 0; p.plate_hp = 0; { Player& o = s.players[1]; o.body.pos = p.body.pos + vec3{0, 0, -1.2f}; o.body.vel = {}; friend_yaw = PI; sim_hurt_player(s, 0, 1e5f, p.body.pos + vec3{0, 0, -3}, -1); face(o.eye_pos()); play(1.2f); shown.clear(); friend_keys = BTN_USE; play(3.3f); friend_keys = 0; }
    expect("the friend helps me up", "helped", 2.6f); play(1); CHECK(p.stance != Stance::Downed, "the friend did not help him up");
    // The riot shield: at 60 and at 25 percent its window cracks, then it lies on the floor in four pieces, and after a while they are gone.
    put(open, 0, 0, 0); give(WeaponId::AssemblyRequired); p.shield = SHIELD_HP; play(.8f, BTN_CROUCH); mat4 stands; auto seen = [&](const char* part) { int n = 0; for (const DrawItem& q : b.out.draws) n += gfx_mesh_info(q.mesh).name.starts_with(part); return n; };
    auto lining = [&] { int n = 0; for (const DrawItem& q : b.out.draws) n += gfx_mesh_info(q.mesh).name == "fp_shield"; return n; };        // the side he looks at
    auto hit = [&](f32 damage) { p.spawn_protect = 0; const vec3 from = p.eye_pos() + vec3{-std::sin(yaw), 0, -std::cos(yaw)} * 6.f; sim_hurt_player(s, 0, damage, from, 0); play(.15f, BTN_CROUCH); };
    CHECK(viewmodel_shield(stands) && seen("shield_riot") == 1 && lining() == 1 && !seen("fp_shield_"), "a new shield should stand there whole"); hit(100); CHECK(!seen("fp_shield_"), "cracks too early, at %.0f", p.shield); hit(70); CHECK(seen("fp_shield_crack1") == 1 && !seen("fp_shield_crack2"), "no cracks at %.0f", p.shield);
    hit(150); CHECK(!seen("fp_shield_crack1") && seen("fp_shield_crack2") == 1, "not the second cracks at %.0f", p.shield); hit(90); CHECK(p.shield <= 0 && !viewmodel_shield(stands) && !seen("shield_riot") && !lining() && !seen("fp_shield_crack") && seen("fp_shield_bit") == 4, "the broken shield should be four pieces");
    play(2.2f, BTN_CROUCH); for (const DrawItem& q : b.out.draws) if (gfx_mesh_info(q.mesh).name.starts_with("fp_shield_bit")) CHECK(std::isfinite(q.xform.pos().y) && q.xform.pos().y - p.body.pos.y < .16f && q.xform.pos().y > p.body.pos.y - .02f, "%s does not lie on the floor but %.2f m above it", gfx_mesh_info(q.mesh).name.c_str(), q.xform.pos().y - p.body.pos.y);
    play(5.2f); CHECK(!seen("fp_shield"), "the pieces of the shield never go away"); if (table) std::printf("with the whole rules: the riot shield cracks twice, breaks and is gone\n"); p.shield = 0;
    // The launchers and the guns of the second evening: they shoot, they are empty, the player loads them without being asked, and what goes in and out can be seen.
    for (WeaponId id : {WeaponId::Clearance, WeaponId::FreeDelivery, WeaponId::TwoForOne, WeaponId::ThreeForTwo, WeaponId::SpecialOrder, WeaponId::Stampede, WeaponId::SpinCycle, WeaponId::RestockingFee, WeaponId::CarryOut, WeaponId::Overstock, WeaponId::FinalSale, WeaponId::SelfCheckout, WeaponId::FamilySize, WeaponId::TriplePoints, WeaponId::SeasonalItem, WeaponId::NextDay, WeaponId::Wholesale}) {
        const WeaponDef& d = wdef(id); const int full = d.mag; put(open, 0, 0, 0); yaw = 0; pitch = .45f; give(id); auto part = [&](const char* n) { return probe().shown[node_id(n)]; }; p.held().mag = (u16)std::min(full, id == WeaponId::FreeDelivery ? 4 : id == WeaponId::SpinCycle ? 12 : 3); play(.1f);
        const bool rocket = part("rocket"); const int noses = probe().noses, loaded = p.held().mag; const f32 still = probe().spun; f32 fired = 0; p.health = PLAYER_HP; play(.05f, BTN_FIRE); while (fired < 3.f && p.held().mag == loaded) { play(DT, BTN_FIRE); fired += DT; }
        CHECK(p.held().mag < loaded, "%s does not shoot", d.name); if (id == WeaponId::Clearance) CHECK(rocket && !part("rocket"), "Clearance: the rocket should be seen before the shot (%d) and be gone after it (%d)", rocket, part("rocket")); if (id == WeaponId::FreeDelivery) CHECK(noses == 4 && probe().noses == 3, "Free Delivery: %d rockets look out of the parcel, then %d, instead of 4 and 3", noses, probe().noses);
        if (id == WeaponId::SpinCycle) CHECK(fired > d.spin_s * .8f && probe().spun != still && !probe().shown[node_id("rocket")], "Spin Cycle: first shot after %.2f s, its barrels turned from %.0f to %.0f degrees", fired, still, probe().spun);
        shown.clear(); for (int i = 0; i < 400 && p.act != Act::ReloadEmpty; i++) { p.health = PLAYER_HP; play(DT, d.mode == FireMode::Auto || i % 24 < 3 ? (u32)BTN_FIRE : 0u); } CHECK(p.act == Act::ReloadEmpty, "%s does not load by itself when it is empty (%d left)", d.name, p.held().mag);
        int most = 0; f32 t = 0; bool open_once = false; const Xf shut = inverse(probe().gun) * probe().node[node_id("barrels")]; for (; t < d.reload_empty_s + .3f && p.act == Act::ReloadEmpty; t += DT) { play(DT); most = std::max(most, probe().noses); open_once |= angle((inverse(probe().gun) * probe().node[node_id("barrels")]).r, shut.r) > 25; } play(.25f);
        if (table) std::printf("with the whole rules: %-14s first shot after %.2f s, reload %.2f of %.2f s\n", d.name, fired, t, d.reload_empty_s);
        const f32 seen_s = shown["reload_empty"] + shown["reload"]; CHECK(seen_s > d.reload_empty_s * .9f && p.held().mag == full, "%s: its reload is on the screen for %.2f of %.2f s, then %d of %d rounds are in it", d.name, seen_s, d.reload_empty_s, p.held().mag, full);
        if (id == WeaponId::Clearance) CHECK(part("rocket"), "Clearance: no new rocket after the reload");
        if (id == WeaponId::FreeDelivery) CHECK(probe().noses == 4 && part("mag"), "Free Delivery: %d rockets after the reload", probe().noses);
        if (id == WeaponId::TwoForOne) CHECK(open_once && part("shell_a") && part("shell_b"), "Two for One: it should break open (%d) and have two shells in it (%d %d)", open_once, part("shell_a"), part("shell_b"));
        if (id == WeaponId::TwoForOne) {                       // he looks into it when somebody comes: the shot leaves a gun that is shut
            auto gape = [&] { return angle((inverse(probe().gun) * probe().node[node_id("barrels")]).r, shut.r); }; play(.4f); shown.clear(); play(.1f, BTN_INSPECT); play(.8f); const f32 wide = gape(); const int had = p.held().mag; f32 at_shot = 99, loose = 99; auto seat = [&](const char* n) { return (inverse(probe().node[node_id("barrels")]) * probe().node[node_id(n)]).p; }; const vec3 in = seat("shell_a"), in2 = seat("shell_b");
            for (int i = 0; i < 12 && at_shot > 90; i++) { play(DT, BTN_FIRE); if (p.held().mag < had) at_shot = gape(), loose = std::max(length(seat("shell_a") - in), length(seat("shell_b") - in2)); }
            CHECK(wide > 30 && at_shot < 3 && loose < .002f, "Two for One: open by %.0f degrees while he looks into it, and by %.0f at the shot, its shells %.0f mm out of place", wide, at_shot, loose * 1000); play(1); }
        if (id == WeaponId::SpinCycle) { play(2.5f); const f32 q = probe().spun; play(.5f); CHECK(probe().spun == q && part("box"), "Spin Cycle: its barrels never stand still"); }
    }
    // Guns that are loaded round by round: a cycle after every shot, then one round after the other, and the trigger ends it early.
    for (WeaponId id : {WeaponId::Doorbuster, WeaponId::OldStock}) {
        const WeaponDef& d = wdef(id); put(open, 0, 0, 0); yaw = 0; pitch = .45f; give(id); p.held().mag = 2; play(.1f); shown.clear(); f32 t = 0; for (int i = 0; i < 400 && p.act != Act::ShellIn; i++) { p.health = PLAYER_HP; play(DT, i % 24 < 3 ? (u32)BTN_FIRE : 0u); }
        CHECK(p.act == Act::ShellIn && shown["cycle"] > .2f, "%s does not load by itself when it is empty (%d left), or it is never worked (%.2f s)", d.name, p.held().mag, shown["cycle"]);
        for (; t < d.reload_empty_s + d.reload_s * 2.5f && p.held().mag < 3; t += DT) play(DT);
        CHECK(p.held().mag == 3 && shown["shell_in"] > t * .8f, "%s: %d rounds after %.2f s, its loading was on the screen for %.2f s", d.name, p.held().mag, t, shown["shell_in"]); const int had = p.held().mag; f32 wait = 0;
        for (int i = 0; i < 240 && p.held().mag >= had; i++, wait += DT) { p.health = PLAYER_HP; play(DT, i % 24 < 3 ? (u32)BTN_FIRE : 0u); } CHECK(p.held().mag < had && wait < 1.3f, "%s: the trigger does not end the loading (%.2f s, %d of %d)", d.name, wait, p.held().mag, had);
        if (table) std::printf("with the whole rules: %-14s three rounds after %.2f s, a shot %.2f s after the trigger\n", d.name, t, wait);
    }
    b.ready = false;
}

int main(int argc, char** argv) {
    Options o; std::string only; bool table = false, gun_given = false; for (int i = 1; i < argc; i++) {
        const std::string a = argv[i]; auto next = [&]() -> std::string { if (i + 1 >= argc) { std::fprintf(stderr, "%s needs a value\n", a.c_str()); std::exit(2); } return argv[++i]; }; auto num = [&] { return (f32)std::atof(next().c_str()); };
        if (a == "--sheet") o.sheet = next(); else if (a == "--gun") { o.gun = next(); gun_given = true; } else if (a == "--action") only = next(); else if (a == "--table") table = true; else if (a == "--attach") o.attach = next(); else if (a == "--out") o.out = next(); else if (a == "--view") o.view = next(); else if (a == "--light") o.light = next(); else if (a == "--n") o.n = std::max(1, (int)num()); else if (a == "--cols") o.cols = std::max(1, (int)num()); else if (a == "--cell") { const std::string s = next(); std::sscanf(s.c_str(), "%dx%d", &o.w, &o.h); }
        else if (a == "--from") o.from = num(); else if (a == "--to") o.to = num(); else if (a == "--fov") o.fov = num(); else if (a == "--tier") o.tier = (int)num(); else if (a == "--skin") o.skin = (int)num(); else if (a == "--pitch") o.pitch = clampf(num(), -85, 85); else if (a == "--zoom") o.zoom = std::max(.2f, num()); else if (a == "--empty") o.empty = true; else if (a == "--plain") o.plain = true; else if (a == "--open") { b.stand = OPEN_FLOOR; b.yaw = 90 * DEG; } else if (a == "--crop") { const std::string c = next(); std::sscanf(c.c_str(), "%f,%f,%f,%f", &o.crop[0], &o.crop[1], &o.crop[2], &o.crop[3]); } else { usage(); return a == "--help" ? 0 : 2; }
    }
    const char* data = std::getenv("BF_DATA"); if (!vfs_init(data ? data : BF_DEV_DATA_DIR, std::getenv("BF_PAK"))) { std::fprintf(stderr, "no data folder\n"); return 1; }
    for (int i = 1; i < (int)WeaponId::COUNT; i++) if (vfs_exists(std::string("viewmodel/") + wdef((WeaponId)i).mesh + ".json")) GUNS.push_back((WeaponId)i);
    // A word that nobody knows must not end in a picture of something else, or in a check that checks nothing.
    if (gun_named(o.gun) == WeaponId::None) { std::fprintf(stderr, "no gun '%s':", o.gun.c_str()); for (WeaponId id : GUNS) std::fprintf(stderr, " %s", wdef(id).mesh + 4); std::fputc('\n', stderr); return 2; }
    if (u16 parts = 0; !attach_named(o.attach, parts)) return 2;
    if ((!o.sheet.empty() && !is_action(o.sheet)) || (!only.empty() && only != "rules" && only != "kick" && only != "ladder" && !is_action(only))) { std::fprintf(stderr, "no action '%s'\n", (o.sheet.empty() ? only : o.sheet).c_str()); usage(); return 2; }
    if (gun_given) o.gun = wdef(gun_named(o.gun)).mesh + 4;
    jobs_init(0); GfxInit gi; gi.headless = true; gi.width = o.w; gi.height = o.h; gi.settings.film_grain = false; gi.settings.motion_blur = false; gi.settings.rt = RtMode::Off; gi.settings.shadows = 2; gi.settings.volumetrics = 0; gi.settings.textures = 3; gi.settings.effects = 2; gi.settings.fov_deg = o.fov; int code = 1;
    if (gfx_init(gi) && gfx_load_assets() && map_load("store", b.map) && gfx_load_map("store")) code = o.sheet.empty() ? checks(gun_given ? o.gun : "", only, table) : sheet_of(o); else std::fprintf(stderr, "the renderer did not start\n");
    gfx_shutdown(); jobs_shutdown(); return code;
}
