// Controllers through SDL3's gamepads. Only functions that exist since SDL 3.2.0, as in window.cpp. Pairing one over Bluetooth is the business of the desktop: whatever is there is found, also in the middle of a fight.
#include "platform/pad.h"
namespace bf {
namespace {
struct One { SDL_Gamepad* pad = nullptr; SDL_JoystickID id = 0; u8 backs = 0; std::vector<int> spare, back; std::vector<bool> up; int which = -1; f32 alone = 0; };      // backs: buttons on its back that SDL knows by name. spare: buttons of the device that nobody has a name for, back: those of them that have shown themselves
std::vector<One> g_all; SDL_JoystickID g_now = 0; bool g_ready = false, g_use = false, g_front = true; f64 g_power_at = 0, g_frame_at = 0, g_shake_end = 0;      // g_now: the one touched last. g_front: the window has the focus
constexpr f32 WAKES = .45f;                                 // so far a stick has to move before the other controller takes over, or before the hints change: a worn stick that hangs a little must not

One* find(SDL_JoystickID id) { for (One& o : g_all) if (o.id == id) return &o; return nullptr; }
f32 axis(SDL_Gamepad* p, SDL_GamepadAxis a) { return clampf((f32)SDL_GetGamepadAxis(p, a) / 32767.f, -1.f, 1.f); }
PadKind kind_of(SDL_Gamepad* p) {
    switch (SDL_GetRealGamepadType(p)) {
        case SDL_GAMEPAD_TYPE_PS3: case SDL_GAMEPAD_TYPE_PS4: case SDL_GAMEPAD_TYPE_PS5: return PadKind::PlayStation;
        case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_PRO: case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_LEFT: case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_RIGHT: case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_PAIR: return PadKind::Switch;
        default: return PadKind::Xbox;
    }
}
std::string name_of(SDL_Gamepad* p) {                       // what the maker calls it, cut to what fits on a card and what our letters can show
    const char* n = SDL_GetGamepadName(p); std::string o; for (; n && *n && o.size() < 40; n++) if (*n >= 32 && *n < 127) o += *n;
    while (!o.empty() && o.back() == ' ') o.pop_back(); return o.empty() ? "Controller" : o;
}
void take(InputFrame& in, SDL_JoystickID id) {              // this one counts from now on, 0 = none is left
    if (id == g_now && in.pad.found == (id != 0)) return;
    if (One* old = find(g_now)) SDL_RumbleGamepad(old->pad, 0, 0, 0); in.release_pad(); g_now = id; g_power_at = 0; One* o = find(id); in.pad.found = o != nullptr; in.pad.battery = -1; if (!o) { in.pad.last = false; return; }
    in.pad.kind = kind_of(o->pad); in.pad.name = name_of(o->pad); LOGI("controller: %s (%s)%s", in.pad.name.c_str(), in.pad.kind == PadKind::Xbox ? "A B X Y" : in.pad.kind == PadKind::PlayStation ? "shapes" : "B A Y X", g_use ? "" : ", not in use");
}
void touched(InputFrame& in, SDL_JoystickID id) { take(in, id); in.pad.last = true; }
// ---- buttons on the back ----
// SDL knows them by name on a few controllers only. On others they are buttons without a name, among some that only repeat what a trigger or the d-pad says already. A real one is a button that goes down
// while nothing else on the controller is touched: it counts from then on. In the order of their numbers they are left, right, second left, second right.
constexpr int BACK[4] = {CODE_PAD + 17, CODE_PAD + 16, CODE_PAD + 19, CODE_PAD + 18};
void look_behind(One& o) {
    for (int i = 0; i < 4; i++) if (SDL_GamepadHasButton(o.pad, (SDL_GamepadButton)(SDL_GAMEPAD_BUTTON_RIGHT_PADDLE1 + i))) o.backs |= (u8)(1 << i); if (o.backs) return;
    SDL_Joystick* j = SDL_GetGamepadJoystick(o.pad); int n = 0; SDL_GamepadBinding** b = j ? SDL_GetGamepadBindings(o.pad, &n) : nullptr; if (!b) return; std::vector<bool> named((size_t)std::clamp(SDL_GetNumJoystickButtons(j), 0, 64));
    for (int i = 0; i < n; i++) if (b[i]->input_type == SDL_GAMEPAD_BINDTYPE_BUTTON && b[i]->input.button >= 0 && b[i]->input.button < (int)named.size()) named[(size_t)b[i]->input.button] = true; SDL_free(b);
    for (int i = 0; i < (int)named.size(); i++) if (!named[(size_t)i]) o.spare.push_back(i); o.up.assign(o.spare.size(), false);
}
void back_buttons(One& o, InputFrame& in, f32 dt) {
    in.pad.backs = o.backs; if (o.spare.empty()) return; SDL_Joystick* j = SDL_GetGamepadJoystick(o.pad); int now = -1, n = 0;
    for (size_t i = 0; i < o.spare.size(); i++) if (!SDL_GetJoystickButton(j, o.spare[i])) o.up[i] = true; else { n++; if (o.up[i] && std::find(o.back.begin(), o.back.end(), o.spare[i]) == o.back.end()) now = o.spare[i]; }      // one that has been down since the beginning hangs
    bool other = n != 1 || in.pad.lt > .04f || in.pad.rt > .04f || o.back.size() >= 4; for (int b = 0; b < SDL_GAMEPAD_BUTTON_COUNT && !other && now >= 0; b++) other = SDL_GetGamepadButton(o.pad, (SDL_GamepadButton)b); if (other) now = -1;
    o.alone = now >= 0 && now == o.which ? o.alone + dt : 0; o.which = now; if (now >= 0 && o.alone > .05f) { for (const int c : BACK) in.key(c, false); o.back.insert(std::upper_bound(o.back.begin(), o.back.end(), now), now); LOGI("controller: button %d is one on the back", now); }
    for (size_t i = 0; i < o.back.size(); i++) { const bool on = SDL_GetJoystickButton(j, o.back[i]); in.pad.backs |= (u8)(1 << (BACK[i] - CODE_PAD - 16)); if (on && !in.held(BACK[i])) in.pad.last = true; in.key(BACK[i], on); }
}
}

bool pad_open() {
    if (g_ready) return true;
    const f64 t = time_now(); if (!SDL_InitSubSystem(SDL_INIT_GAMEPAD)) { LOGW("controllers cannot be used: %s", SDL_GetError()); return false; }
    g_ready = true; g_now = 0; g_front = true; LOGI("looking for controllers (%.0f ms)", (time_now() - t) * 1e3); return true;      // those that are there already are told as SDL_EVENT_GAMEPAD_ADDED
}
void pad_close() {
    if (!g_ready) return;
    for (One& o : g_all) { SDL_RumbleGamepad(o.pad, 0, 0, 0); SDL_CloseGamepad(o.pad); } g_all.clear(); g_now = 0; g_ready = false; SDL_QuitSubSystem(SDL_INIT_GAMEPAD);
}
void plat_pad(bool on) { if (on == g_use) return; g_use = on; if (g_ready) LOGI("the player %s the controller", on ? "uses" : "does not use"); if (One* o = on ? nullptr : find(g_now)) SDL_RumbleGamepad(o->pad, 0, 0, 0); }
void plat_rumble(f32 low, f32 high, f32 seconds) {
    One* o = g_use && g_front ? find(g_now) : nullptr; if (!o) return;
    const bool on = seconds > 0 && (low > 0 || high > 0); if (!on && time_now() > g_shake_end) return; auto part = [](f32 v) { return (Uint16)std::lround(sat(v) * 65535.f); };
    SDL_RumbleGamepad(o->pad, on ? part(low) : 0, on ? part(high) : 0, on ? (Uint32)std::lround(clampf(seconds, .01f, 2.f) * 1e3f) : 0); g_shake_end = on ? time_now() + seconds : 0;
}

bool pad_event(const SDL_Event& e, InputFrame& in) {
    switch (e.type) {
        case SDL_EVENT_GAMEPAD_ADDED: if (g_ready && !find(e.gdevice.which)) {
            SDL_Gamepad* p = SDL_OpenGamepad(e.gdevice.which); if (!p) { LOGW("a controller that cannot be opened: %s", SDL_GetError()); return true; }
            One o; o.pad = p; o.id = e.gdevice.which; look_behind(o); g_all.push_back(std::move(o)); if (!g_now) take(in, e.gdevice.which); } return true;
        case SDL_EVENT_GAMEPAD_REMOVED: if (One* o = find(e.gdevice.which)) {
            const bool mine = o->id == g_now; LOGI("controller gone: %s", name_of(o->pad).c_str()); SDL_CloseGamepad(o->pad); g_all.erase(g_all.begin() + (o - g_all.data())); if (mine) { g_now = 0; take(in, g_all.empty() ? 0 : g_all[0].id); in.pad.last = false; } } return true;      // another one that lies beside it is found at once, but it counts only when he touches it
        case SDL_EVENT_GAMEPAD_BUTTON_DOWN: if (g_front && find(e.gbutton.which) && CODE_PAD + e.gbutton.button < CODE_PAD_LT) { touched(in, e.gbutton.which); in.key(CODE_PAD + e.gbutton.button, true); } return true;
        case SDL_EVENT_GAMEPAD_BUTTON_UP: if (e.gbutton.which == g_now && CODE_PAD + e.gbutton.button < CODE_PAD_LT) in.key(CODE_PAD + e.gbutton.button, false); return true;
        case SDL_EVENT_GAMEPAD_AXIS_MOTION: if (g_front && std::abs((int)e.gaxis.value) > (int)(WAKES * 32767.f) && find(e.gaxis.which)) touched(in, e.gaxis.which); return true;
        case SDL_EVENT_GAMEPAD_REMAPPED: case SDL_EVENT_GAMEPAD_UPDATE_COMPLETE: case SDL_EVENT_GAMEPAD_TOUCHPAD_DOWN: case SDL_EVENT_GAMEPAD_TOUCHPAD_MOTION: case SDL_EVENT_GAMEPAD_TOUCHPAD_UP: case SDL_EVENT_GAMEPAD_SENSOR_UPDATE: return true;
        default: return false;
    }
}
void pad_frame(InputFrame& in, bool focused) {
    const f64 now = time_now(); const f32 dt = g_frame_at > 0 ? (f32)clampf((f32)(now - g_frame_at), 0.f, .1f) : 0.f; g_frame_at = now; in.pad.on = g_use;
    if (focused != g_front) { if (!focused) { plat_rumble(0, 0, 0); in.release_pad(); } g_front = focused; }
    One* o = find(g_now); if (!o || !focused) { in.pad.left = in.pad.right = {}; in.pad.lt = in.pad.rt = 0; return; }
    in.pad.left = {axis(o->pad, SDL_GAMEPAD_AXIS_LEFTX), -axis(o->pad, SDL_GAMEPAD_AXIS_LEFTY)}; in.pad.right = {axis(o->pad, SDL_GAMEPAD_AXIS_RIGHTX), -axis(o->pad, SDL_GAMEPAD_AXIS_RIGHTY)};
    in.pad.lt = std::max(0.f, axis(o->pad, SDL_GAMEPAD_AXIS_LEFT_TRIGGER)); in.pad.rt = std::max(0.f, axis(o->pad, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER)); in.pad_codes(dt); back_buttons(*o, in, dt);
    if (now > g_power_at) { g_power_at = now + 5; int part = -1; SDL_GetGamepadPowerInfo(o->pad, &part); in.pad.battery = part; }
}

// ---- the same for a real controller and for one of a script ----
void InputFrame::release_pad() { for (int c = CODE_PAD; c < CODE_PAD_END; c++) if (down[code_slot(c)]) key(c, false); pad.left = pad.right = {}; pad.lt = pad.rt = 0; pad.again = 0; }
void InputFrame::pad_codes(f32 dt) {
    // A trigger is a button from a quarter of its way on, and it is let go a little below that, so that a finger that rests on it does not stutter.
    auto trigger = [&](int code, f32 v) { key(code, v > (held(code) ? .17f : .25f)); }; trigger(CODE_PAD_LT, pad.lt); trigger(CODE_PAD_RT, pad.rt);
    // A stick points up, down, left or right, never two ways at once. On a diagonal it stays with the way it had.
    auto stick = [&](int base, vec2 v) {
        int was = -1, now = -1; for (int i = 0; i < 4; i++) if (held(base + i)) was = i; const f32 way[4] = {v.y, -v.y, -v.x, v.x}; f32 most = 0; for (int i = 0; i < 4; i++) if (const f32 k = way[i] + (i == was ? .15f : 0.f); k > most) { most = k; now = i; }
        if (now >= 0 && way[now] < (now == was ? .35f : .55f)) now = -1; for (int i = 0; i < 4; i++) key(base + i, i == now); };
    stick(CODE_PAD_LS, pad.left); stick(CODE_PAD_RS, pad.right);
    // A direction that is held types again after .38 s, first slowly, then quicker, as a list wants it.
    auto way = [](int c) { return (c >= CODE_PAD + 11 && c <= CODE_PAD + 14) || (c >= CODE_PAD_LS && c < CODE_PAD_LS + 4); }; for (const int c : pressed) if (way(c)) { pad.again = c; pad.again_t = -.38f; }
    if (pad.again && !held(pad.again)) pad.again = 0; if (!pad.again) return;
    if ((pad.again_t += dt) >= 0 && !hit(pad.again)) { repeated.push_back(pad.again); pad.again_t = -.11f; }
}
} // namespace bf
