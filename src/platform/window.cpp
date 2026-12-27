// Window and input through SDL3. Only functions that exist since SDL 3.2.0, because the other player's system may be older than this one.
#include "platform/pad.h"
namespace bf {
static SDL_Window* g_win = nullptr;
static bool g_want_capture = false, g_captured = false, g_focused = true, g_text = false, g_arrow = true;
static f64 g_own_move = 0; static f32 g_nudge = 0;          // until when a movement of the mouse is our own doing; how much it was moved just now
static std::string g_error;

// ---- InputFrame ----
void InputFrame::begin() {
    resized = false; look = {}; wheel = 0; pressed.clear(); released.clear(); repeated.clear(); text.clear();
}
void InputFrame::key(int code, bool is_down) {
    if (code == CODE_WHEEL_UP || code == CODE_WHEEL_DOWN) { pressed.push_back(code); released.push_back(code); return; }
    int i = code_slot(code); if (i < 0 || down[i] == is_down) return;
    down[i] = is_down; (is_down ? pressed : released).push_back(code);
}
void InputFrame::release_all() {
    for (int i = 0; i < CODE_SLOTS; i++) if (down[i]) key(slot_code(i), false);
}

// ---- window ----
static SDL_DisplayID display_id(int index) {
    int n = 0; SDL_DisplayID* ids = SDL_GetDisplays(&n); SDL_DisplayID r = SDL_GetPrimaryDisplay();
    if (ids && index >= 0 && index < n) r = ids[index];
    SDL_free(ids); return r;
}
static void sync_capture() {                                // the mouse belongs to the desktop whenever the window is not in front
    bool on = g_want_capture && g_focused; if (!g_win || on == g_captured) return;
    g_own_move = time_now() + .25; if (SDL_SetWindowRelativeMouseMode(g_win, on)) g_captured = on; else LOGW("mouse capture failed: %s", SDL_GetError());
    if (!on) { int w = 0, h = 0; SDL_GetWindowSize(g_win, &w, &h); if (g_focused) SDL_WarpMouseInWindow(g_win, w * .5f, h * .5f); }
}
bool plat_open(const WindowConfig& c) {
    SDL_SetAppMetadata("Black Friday", nullptr, "blackfriday");
    SDL_SetHint(SDL_HINT_APP_ID, "blackfriday");                       // ties the window to our desktop entry and icon
    SDL_SetHint(SDL_HINT_MOUSE_RELATIVE_SYSTEM_SCALE, "0");            // raw counts: no desktop acceleration in the aim
    SDL_SetHint(SDL_HINT_VIDEO_MINIMIZE_ON_FOCUS_LOSS, "0");           // glancing at another monitor must not hide the game
    if (!SDL_InitSubSystem(SDL_INIT_VIDEO | SDL_INIT_EVENTS)) { g_error = SDL_GetError(); return false; }
    SDL_DisplayID d = display_id(c.monitor); SDL_PropertiesID p = SDL_CreateProperties();
    int w = std::max(640, c.width), h = std::max(360, c.height);
    if (const SDL_DisplayMode* m = SDL_GetDesktopDisplayMode(d); m && !c.fullscreen) { w = std::min(w, m->w); h = std::min(h, m->h); }
    SDL_SetStringProperty(p, SDL_PROP_WINDOW_CREATE_TITLE_STRING, c.title.c_str());
    SDL_SetNumberProperty(p, SDL_PROP_WINDOW_CREATE_X_NUMBER, SDL_WINDOWPOS_CENTERED_DISPLAY(d)); SDL_SetNumberProperty(p, SDL_PROP_WINDOW_CREATE_Y_NUMBER, SDL_WINDOWPOS_CENTERED_DISPLAY(d));
    SDL_SetNumberProperty(p, SDL_PROP_WINDOW_CREATE_WIDTH_NUMBER, w); SDL_SetNumberProperty(p, SDL_PROP_WINDOW_CREATE_HEIGHT_NUMBER, h);
    SDL_SetNumberProperty(p, SDL_PROP_WINDOW_CREATE_FLAGS_NUMBER, SDL_WINDOW_VULKAN | SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY | (c.fullscreen ? SDL_WINDOW_FULLSCREEN : 0));   // no fullscreen mode set = borderless at desktop resolution
    g_win = SDL_CreateWindowWithProperties(p); SDL_DestroyProperties(p);
    if (!g_win) { g_error = SDL_GetError(); SDL_QuitSubSystem(SDL_INIT_VIDEO | SDL_INIT_EVENTS); return false; }
    SDL_SetWindowMinimumSize(g_win, 640, 360); g_focused = true; g_captured = g_want_capture = g_text = false;
    LOGI("window opened (%s, %s)", SDL_GetCurrentVideoDriver(), c.fullscreen ? "fullscreen" : "windowed"); g_arrow = true; pad_open();
    return true;
}
void plat_close() {
    if (!g_win) return;
    pad_close(); g_want_capture = false; sync_capture(); SDL_DestroyWindow(g_win); g_win = nullptr; SDL_QuitSubSystem(SDL_INIT_VIDEO | SDL_INIT_EVENTS);
}
SDL_Window* plat_window() { return g_win; }
std::string plat_error() { return g_error; }
void plat_capture_mouse(bool on) { g_want_capture = on; sync_capture(); }
void plat_show_mouse(bool on) { if (!g_win || on == g_arrow) return; g_arrow = on; if (on) SDL_ShowCursor(); else SDL_HideCursor(); }
void plat_text_input(bool on) { if (!g_win || on == g_text) return; g_text = on; if (on) SDL_StartTextInput(g_win); else SDL_StopTextInput(g_win); }

void plat_poll(InputFrame& in) {
    in.begin(); if (!g_win) return;
    const f64 now = time_now(); auto by_hand = [&] { in.pad.last = false; };       // keyboard or mouse: the hints show their keys again
    for (SDL_Event e; SDL_PollEvent(&e);) if (!pad_event(e, in)) switch (e.type) {
        case SDL_EVENT_QUIT: case SDL_EVENT_WINDOW_CLOSE_REQUESTED: in.quit = true; break;
        case SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED: in.resized = true; break;
        case SDL_EVENT_WINDOW_FOCUS_LOST: g_focused = false; in.release_all(); sync_capture(); break;
        case SDL_EVENT_WINDOW_FOCUS_GAINED: g_focused = true; sync_capture(); break;
        case SDL_EVENT_KEY_DOWN: by_hand(); if (e.key.repeat) in.repeated.push_back((int)e.key.scancode); else in.key((int)e.key.scancode, true); break;
        case SDL_EVENT_KEY_UP: in.key((int)e.key.scancode, false); break;
        case SDL_EVENT_TEXT_INPUT: in.text += e.text.text; break;
        case SDL_EVENT_MOUSE_MOTION: if (now > g_own_move) g_nudge += std::fabs(e.motion.xrel) + std::fabs(e.motion.yrel); if (g_captured) { in.look.x += e.motion.xrel; in.look.y += e.motion.yrel; } break;
        case SDL_EVENT_MOUSE_BUTTON_DOWN: by_hand(); in.key(CODE_MOUSE + e.button.button, true); break;
        case SDL_EVENT_MOUSE_BUTTON_UP: in.key(CODE_MOUSE + e.button.button, false); break;
        case SDL_EVENT_MOUSE_WHEEL: { by_hand();
            f32 y = e.wheel.direction == SDL_MOUSEWHEEL_FLIPPED ? -e.wheel.y : e.wheel.y; in.wheel += y;
            static f32 rest = 0; rest += y;                            // smooth wheels and touchpads send fractions: one weapon switch per full notch
            for (; rest >= 1.f; rest -= 1.f) in.key(CODE_WHEEL_UP, true);
            for (; rest <= -1.f; rest += 1.f) in.key(CODE_WHEEL_DOWN, true);
            break; }
        default: break;
    }
    if (g_nudge > 6) { by_hand(); g_nudge = 0; } else g_nudge *= .9f;          // one real movement brings the mouse back, a table that shakes does not
    pad_frame(in, g_focused);
    in.minimized = (SDL_GetWindowFlags(g_win) & (SDL_WINDOW_MINIMIZED | SDL_WINDOW_OCCLUDED)) != 0;       // nobody can see it: the game goes on, but nothing is drawn. A new size is only told once somebody can see it again
    int w = 0, h = 0; if (!in.minimized && SDL_GetWindowSizeInPixels(g_win, &w, &h) && w > 0 && h > 0) { in.resized |= w != in.width || h != in.height; in.width = w; in.height = h; }
    f32 mx = 0, my = 0; SDL_GetMouseState(&mx, &my); f32 k = SDL_GetWindowPixelDensity(g_win); in.mouse = {mx * k, my * k}; in.focused = g_focused;
}
void plat_set_window(int width, int height, bool fullscreen, int monitor) {
    if (!g_win) return;
    bool now = (SDL_GetWindowFlags(g_win) & SDL_WINDOW_FULLSCREEN) != 0; SDL_DisplayID d = display_id(monitor); bool move = d != SDL_GetDisplayForWindow(g_win);
    if (now && (!fullscreen || move)) { SDL_SetWindowFullscreen(g_win, false); SDL_SyncWindow(g_win); }
    if (move) SDL_SetWindowPosition(g_win, SDL_WINDOWPOS_CENTERED_DISPLAY(d), SDL_WINDOWPOS_CENTERED_DISPLAY(d));
    if (!fullscreen) SDL_SetWindowSize(g_win, std::max(640, width), std::max(360, height));
    else if (!now || move) SDL_SetWindowFullscreen(g_win, true);
}
std::vector<Monitor> plat_monitors() {
    std::vector<Monitor> r; int n = 0; SDL_DisplayID* ids = SDL_GetDisplays(&n);
    for (int i = 0; ids && i < n; i++) { Monitor m; const char* s = SDL_GetDisplayName(ids[i]); m.name = s ? s : strf("Monitor %d", i + 1); if (auto* k = SDL_GetDesktopDisplayMode(ids[i])) { f32 d = k->pixel_density > 0 ? k->pixel_density : 1.f; m.width = (int)std::lround(k->w * d); m.height = (int)std::lround(k->h * d); m.hz = k->refresh_rate; } r.push_back(std::move(m)); }
    SDL_free(ids); return r;
}
f32 plat_refresh() {                                        // asked once a second: the window may have moved to another monitor
    static f64 at = -1; static f32 hz = 60; if (const f64 now = time_now(); g_win && (at < 0 || now > at + 1)) { at = now; const SDL_DisplayMode* m = SDL_GetCurrentDisplayMode(SDL_GetDisplayForWindow(g_win)); hz = m && m->refresh_rate >= 20 ? m->refresh_rate : 60; } return hz;
}
std::vector<std::pair<int, int>> plat_window_sizes(int monitor) {
    auto all = plat_monitors(); int W = 1920, H = 1080; if (!all.empty()) { auto& m = all[clampf((f32)monitor, 0, (f32)all.size() - 1)]; W = m.width; H = m.height; }
    std::vector<std::pair<int, int>> r{{W, H}};
    for (auto s : {std::pair{3840, 2160}, {3440, 1440}, {2560, 1600}, {2560, 1440}, {1920, 1200}, {1920, 1080}, {1600, 900}, {1366, 768}, {1280, 720}}) if (s.first <= W && s.second <= H && s != r[0]) r.push_back(s);
    return r;
}
std::string plat_clipboard() { char* t = SDL_GetClipboardText(); std::string s = t ? t : ""; SDL_free(t); return s.substr(0, 256); }
void plat_set_clipboard(const std::string& t) { if (!SDL_SetClipboardText(t.c_str())) LOGW("clipboard: %s", SDL_GetError()); }
void plat_message_box(const std::string& title, const std::string& text) { SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, title.c_str(), text.c_str(), g_win); }

f64 FramePacer::wait(f64 fps) {
    f64 now = time_now(); if (fps <= 0) { next = now; return 0; }
    next += 1.0 / fps; if (next < now) { next = now; return 0; }       // late: start counting again instead of rushing to catch up
    if (next > now + .25) next = now + 1.0 / fps;
    f64 t = next - now; SDL_DelayPrecise((Uint64)(t * 1e9)); return t;
}

// ---- sound device ----
static SDL_AudioStream* g_stream = nullptr; static void (*g_mix)(f32*, int) = nullptr;
static void SDLCALL audio_callback(void*, SDL_AudioStream* s, int need, int) {
    f32 buf[512 * 2];
    for (int frames = need / (int)(2 * sizeof(f32)); frames > 0;) { int n = std::min(frames, 512); g_mix(buf, n); SDL_PutAudioStreamData(s, buf, n * 2 * (int)sizeof(f32)); frames -= n; }
}
bool plat_audio_open(void (*mix)(f32*, int)) {
    if (g_stream) return true;
    SDL_SetHint(SDL_HINT_AUDIO_DEVICE_SAMPLE_FRAMES, "512");           // about 11 ms: shots must sound with the trigger
    if (!SDL_InitSubSystem(SDL_INIT_AUDIO)) { g_error = SDL_GetError(); LOGW("no sound: %s", g_error.c_str()); return false; }
    SDL_AudioSpec spec{SDL_AUDIO_F32, 2, 48000}; g_mix = mix; g_stream = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, audio_callback, nullptr);
    if (!g_stream) { g_error = SDL_GetError(); LOGW("no sound: %s", g_error.c_str()); SDL_QuitSubSystem(SDL_INIT_AUDIO); return false; }
    SDL_ResumeAudioStreamDevice(g_stream); LOGI("sound device opened (%s)", SDL_GetCurrentAudioDriver()); return true;
}
void plat_audio_close() { if (!g_stream) return; SDL_DestroyAudioStream(g_stream); g_stream = nullptr; SDL_QuitSubSystem(SDL_INIT_AUDIO); }
} // namespace bf
