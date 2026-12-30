#include "client/controls.h"
#include <SDL3/SDL_scancode.h>
namespace bf {
static_assert(KEY_MOUSE == CODE_MOUSE && KEY_WHEEL_UP == CODE_WHEEL_UP && KEY_WHEEL_DOWN == CODE_WHEEL_DOWN);
constexpr f32 TWICE = .30f;                                 // two presses of the aim button within this many seconds thrust the knife
constexpr f32 WHEEL_REST = .25f;                            // the wheel has to rest this long before its next notch counts again

static bool any_key(const Settings& cfg, std::string_view action, auto&& yes) { const int a = key1_for(cfg, action), b = key2_for(cfg, action); return (a > 0 && yes(a)) || (b > 0 && yes(b)); }
bool controls_hit(const InputFrame& in, const Settings& cfg, std::string_view action) { return any_key(cfg, action, [&](int k) { return in.hit(k); }); }
bool controls_held(const InputFrame& in, const Settings& cfg, std::string_view action) { return any_key(cfg, action, [&](int k) { return in.held(k); }); }
bool controls_hit(const Controls& c, const InputFrame& in, const Settings& cfg, std::string_view action) { return controls_hit(in, cfg, action) || pad_action(c.pad, action, true); }
bool controls_held(const Controls& c, const InputFrame& in, const Settings& cfg, std::string_view action) { return controls_held(in, cfg, action) || pad_action(c.pad, action, false); }
void controls_look_at(Controls& c, const Player& p) { c.yaw = p.yaw - p.recoil_y; c.pitch = p.pitch - p.recoil_p; c.pad.help = {}; }
void controls_begin(Controls& c, const InputFrame& in, const Settings& cfg, const Sim& s, int me, bool hands, f32 dt) { pad_buttons(c.pad, in, cfg, &s, me, hands, dt); }

PlayerCmd controls_read(Controls& c, const InputFrame& in, const Settings& cfg, const Player& p, f32 dt, const Sim* s, int me) {
    PlayerCmd r; u32 hit = 0, pad = 0, keys = 0; bool turned[2]; for (int i = 0; i < 2; i++) { const bool notch = in.hit(CODE_WHEEL_UP + i); c.wheel[i] += dt; turned[i] = notch && c.wheel[i] > WHEEL_REST; if (notch) c.wheel[i] = 0; }
    const auto acts = key_actions(); c.score = c.hints = false; for (size_t i = 0; i < acts.size(); i++) {
        const KeyAction& a = acts[i]; const std::string_view id = a.id; bool held = false, went = false; for (const int code : {key1_for(cfg, id), key2_for(cfg, id)}) if (code > 0) { const bool wheel = code == CODE_WHEEL_UP || code == CODE_WHEEL_DOWN; held |= in.held(code); went |= wheel ? turned[code - CODE_WHEEL_UP] : in.hit(code); }
        const bool pad_held = i < 64 && (c.pad.held >> i & 1), pad_went = i < 64 && (c.pad.hit >> i & 1); if (a.button) { if (held || went) keys |= a.button; if (went) hit |= a.button; if (pad_held || pad_went) r.down |= a.button; if (pad_went) pad |= a.button; continue; }     // a tap shorter than one frame still counts
        held |= pad_held; if (id == "forward") r.move_y += held; else if (id == "back") r.move_y -= held; else if (id == "right") r.move_x += held; else if (id == "left") r.move_x -= held;
        else if (id == "scoreboard") c.score |= held; else if (id == "hints") c.hints |= held;
    }
    // The knife on the aim button of the mouse: the first press aims as always, a second one right after it stabs instead, and as long as it stays down it does not aim. Never on the controller: there the thumb has a button of its own for it.
    c.since_aim += dt; if (!(keys & BTN_ADS)) c.thrust = false;
    if (hit & BTN_ADS) { if (cfg.aim_twice && c.since_aim < TWICE) { c.since_aim = 9; c.thrust = true; hit = (hit | BTN_MELEE) & ~(u32)BTN_ADS; keys |= BTN_MELEE; c.aim_on = c.aim_was; } else { c.since_aim = 0; c.aim_was = c.aim_on; } }
    if (c.thrust) keys &= ~(u32)BTN_ADS;
    const u32 went = hit | pad; const bool ladder = p.stance == Stance::Climb, pad_ducks = r.down & BTN_CROUCH, pad_runs = pad & BTN_SPRINT; r.down = (r.down & ~(u32)(BTN_CROUCH | BTN_SPRINT)) | keys;
    if (!cfg.hold_ads) { if (went & BTN_ADS) c.aim_on = !c.aim_on; if (went & (BTN_SPRINT | BTN_MELEE) || p.stance == Stance::Dead) c.aim_on = false; if (c.aim_on) r.down |= BTN_ADS; else r.down &= ~(u32)BTN_ADS; }
    // Crouch. Toggle: C goes down and stays down, C again, a jump or a sprint stands up. The controller always works like that, except on a ladder: there he slides as long as he holds the button.
    const u32 ducks = (cfg.hold_crouch ? 0 : hit & BTN_CROUCH) | (ladder ? 0 : pad & BTN_CROUCH); if (ducks) c.crouch_on = p.stance == Stance::Slide ? false : !c.crouch_on;
    if (went & BTN_JUMP || (went & BTN_SPRINT && p.stance == Stance::Crouch) || p.stance == Stance::Downed || p.stance == Stance::Dead || (ladder && in.pad.last)) c.crouch_on = false;
    if (p.stance == Stance::Slide) c.slid = true; else if (std::exchange(c.slid, false) && c.pad.run) c.crouch_on = false;      // the slide is over and he still holds the button to run: up again and on
    if (c.crouch_on || (ladder && pad_ducks)) r.down |= BTN_CROUCH; else if (!cfg.hold_crouch && !(went & BTN_CROUCH)) r.down &= ~(u32)BTN_CROUCH; if (pad & BTN_CROUCH) r.down |= BTN_CROUCH;

    if (in.pad.on) { const vec2 w = pad_walk(in, cfg); r.move_x += w.x; r.move_y += w.y; }
    // One press runs until he stops: always with the controller, with a key if he has chosen it. Aiming and firing end it, or he would start to run again between two bursts.
    if (pad_runs || (!cfg.hold_sprint && hit & BTN_SPRINT)) { c.run = true; c.run_slack = 0; } if (c.pad.run && !(r.down & (BTN_ADS | BTN_FIRE))) c.run = true; if (!cfg.hold_sprint) r.down &= ~(u32)BTN_SPRINT;
    c.run_slack = r.move_y > .35f && std::fabs(r.move_x) <= r.move_y * 1.3f ? 0.f : c.run_slack + dt; if (c.run_slack > .15f || r.down & (BTN_ADS | BTN_FIRE) || !p.can_fight()) c.run = false; if (c.run) r.down |= BTN_SPRINT;

    f32 zoom = player_zoom(p), k = LOOK_PER_COUNT * cfg.sens * lerpf(1.f, cfg.ads_sens, sat(p.ads)) / std::max(1.f, zoom); vec2 turn{-in.look.x * k, (cfg.invert_y ? in.look.y : -in.look.y) * k};
    if (in.pad.on) { vec2 t = pad_turn(c.pad, in, cfg, p, dt); if (in.pad.last && s) t = pad_help(c.pad, in, cfg, *s, me, c.yaw + p.recoil_y, c.pitch + p.recoil_p, t, r.down & BTN_ADS, dt); else c.pad.help = {}; turn = turn + t; }
    c.yaw = wrap_pi(c.yaw + turn.x); c.pitch = clampf(c.pitch + turn.y, -89.f * DEG - p.recoil_p, 89.f * DEG - p.recoil_p);      // what ends at 89 degrees is the view, not the mouse: after a whole belt pulled down against the climb he could not look at his own feet any more
    f32 l = std::sqrt(r.move_x * r.move_x + r.move_y * r.move_y); if (l > 1.f) { r.move_x /= l; r.move_y /= l; }
    // While he aims, the keys of his two call-ins lean him out to the left and to the right: a key for as long as he holds it, a button of the controller until he presses it once more, as that thumb belongs on the stick. Letting go of the aim takes him back behind the corner.
    constexpr u32 SIDES = BTN_CALLIN_Q | BTN_CALLIN_E; const bool peeks = r.down & BTN_ADS && !p.marking; if (!peeks || keys & SIDES) c.lean_on = 0;
    if (peeks) { if (pad & SIDES) { const int to = pad & BTN_CALLIN_E ? 1 : -1; c.lean_on = c.lean_on == to ? 0 : to; } const int held = (keys & BTN_CALLIN_E ? 1 : 0) - (keys & BTN_CALLIN_Q ? 1 : 0); r.lean = (f32)(held ? held : c.lean_on); r.down &= ~SIDES; }
    r.yaw = c.yaw; r.pitch = c.pitch; r.pressed = peeks ? went & ~SIDES : went; return r;
}

// On after 0.4 s in the dark, off after 1.5 s in the light. Between the two levels nothing changes, so it never flutters at the edge of a lit area.
void controls_auto_light(Controls& c, const Sim& s, const Player& p, PlayerCmd& cmd, f32 dt) {
    auto& t = c.torch; t.wait = std::max(0.f, t.wait - dt); if (!p.alive()) { t = {}; return; }
    const f32 light = zone_light_level(s, p.body.pos); const bool other = t.dark ? light > .45f : light < .30f; t.t = other ? t.t + dt : 0.f;
    if (t.t > (t.dark ? 1.5f : .4f)) { t.dark = !t.dark; t.mine = false; t.t = 0; }
    if (cmd.pressed & BTN_LIGHT) { t.mine = true; return; }
    if (!t.mine && t.wait <= 0 && p.flashlight != t.dark) { cmd.pressed |= BTN_LIGHT; cmd.down |= BTN_LIGHT; t.wait = .3f; }
}

UiInput controls_ui(const InputFrame& in, bool mouse_free, f32 dt) {
    const bool pad = in.pad.on, by_pad = pad && in.pad.last; UiInput u; f32 k = 1080.f / (f32)std::max(1, in.height); u.mouse = mouse_free && !by_pad ? in.mouse * k : vec2{-1e4f, -1e4f};
    u.down = in.held(CODE_MOUSE + 1); u.pressed = in.hit(CODE_MOUSE + 1); u.released = std::find(in.released.begin(), in.released.end(), CODE_MOUSE + 1) != in.released.end(); u.wheel = in.wheel; u.text = in.text;
    u.keys_pressed = in.pressed; u.keys_pressed.insert(u.keys_pressed.end(), in.repeated.begin(), in.repeated.end()); u.again = (int)in.repeated.size();
    auto typed = [&](int code) { return std::find(u.keys_pressed.begin(), u.keys_pressed.end(), code) != u.keys_pressed.end(); };
    u.back = in.hit(SDL_SCANCODE_ESCAPE); u.enter = in.hit(SDL_SCANCODE_RETURN) || in.hit(SDL_SCANCODE_KP_ENTER);
    u.up = typed(SDL_SCANCODE_UP); u.down_key = typed(SDL_SCANCODE_DOWN); u.left = typed(SDL_SCANCODE_LEFT); u.right = typed(SDL_SCANCODE_RIGHT); u.pad = by_pad; if (!pad) return u;
    u.back |= in.hit(CODE_PAD + 1); u.enter |= in.hit(CODE_PAD); u.prev |= in.hit(CODE_PAD + 9); u.next |= in.hit(CODE_PAD + 10);
    u.up |= typed(CODE_PAD + 11) || typed(CODE_PAD_LS); u.down_key |= typed(CODE_PAD + 12) || typed(CODE_PAD_LS + 1); u.left |= typed(CODE_PAD + 13) || typed(CODE_PAD_LS + 2); u.right |= typed(CODE_PAD + 14) || typed(CODE_PAD_LS + 3);
    if (const f32 y = in.pad.right.y; std::fabs(y) > .25f) u.wheel += (y > 0 ? 1.f : -1.f) * (std::fabs(y) - .25f) / .75f * 11.f * dt; return u;      // notches of the wheel
}
} // namespace bf
