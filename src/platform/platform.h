// Black Friday - window, input, sound device, crash log. The only code that talks to SDL and the OS besides the Vulkan surface.
// Everything here is plain data in and out, so scripts and tests can feed the game the same InputFrame a real keyboard would.
#pragma once
#include "core/math.h"
struct SDL_Window;
namespace bf {
// Key codes: SDL scancodes below 512, mouse buttons 1000 + SDL button number (1001 left, 1002 middle, 1003 right, 1004/1005 side), wheel 1010 up / 1011 down.
// The same numbers are stored in Settings::keys (ui/ui.h).
// The buttons of a controller live in the same number space, so a binding stays one number: CODE_PAD + SDL_GamepadButton, named by their place and with the letters of an Xbox controller:
// 0 south (A), 1 east (B), 2 west (X), 3 north (Y), 4 back (View), 5 guide, 6 start (Menu), 7 left stick pressed, 8 right stick pressed, 9 left shoulder, 10 right shoulder, 11..14 d-pad up down left right, 15.. misc, paddles, touchpad.
constexpr int CODE_MOUSE = 1000, CODE_WHEEL_UP = 1010, CODE_WHEEL_DOWN = 1011;
constexpr int CODE_PAD = 1100, CODE_PAD_LT = 1130, CODE_PAD_RT = 1131, CODE_PAD_LS = 1132, CODE_PAD_RS = 1136, CODE_PAD_END = 1140;     // the triggers as buttons; the sticks as four buttons each: up down left right (for menus)
constexpr int CODE_SLOTS = 512 + 16 + (CODE_PAD_END - CODE_PAD);
inline bool code_is_pad(int code) { return code >= CODE_PAD && code < CODE_PAD_END; }
inline int code_slot(int code) { return code >= 0 && code < 512 ? code : code >= CODE_MOUSE && code < CODE_MOUSE + 16 ? 512 + code - CODE_MOUSE : code_is_pad(code) ? 528 + code - CODE_PAD : -1; }
inline int slot_code(int slot) { return slot < 512 ? slot : slot < 528 ? CODE_MOUSE + slot - 512 : CODE_PAD + slot - 528; }

// A controller. Buttons and triggers also arrive as codes in InputFrame::pressed, released and down. They always do, whether the player uses the controller or not: whoever reads them looks at `on` first.
enum class PadKind : u8 { Xbox, PlayStation, Switch };      // whose signs stand on the buttons
struct PadState {
    bool found = false, on = false, last = false;           // found: one is connected. on: the player uses it (Settings::pad, see plat_pad). last: the last thing he touched was the controller, so hints show its buttons
    PadKind kind = PadKind::Xbox; std::string name; int battery = -1;      // battery: percent, -1 unknown
    u8 backs = 0;                                           // which buttons it has on its back: bit i = CODE_PAD + 16 + i (right, left, second right, second left)
    vec2 left, right; f32 lt = 0, rt = 0;                   // left, right: -1..1 as the hardware says, y up, without any dead zone. lt, rt: 0..1
    int again = 0; f32 again_t = 0;                         // the direction that is held in a menu and types again, like an arrow key
};

struct InputFrame {                                         // everything that happened since the last frame
    bool quit = false, resized = false, focused = true, minimized = false;     // minimized: nobody can see the window, it is also set when the window is covered or on another workspace
    int width = 1920, height = 1080;                        // drawable size in pixels
    vec2 mouse, look;                                       // cursor position in pixels; raw mouse counts while the mouse is captured
    f32 wheel = 0;
    std::vector<int> pressed, released, repeated;           // key codes in the order they happened; repeated = held keys typing again (text fields)
    std::string text;                                       // typed characters, UTF-8
    std::array<bool, CODE_SLOTS> down{};                    // held right now
    PadState pad;
    bool held(int code) const { int i = code_slot(code); return i >= 0 && down[i]; }
    bool hit(int code) const { return std::find(pressed.begin(), pressed.end(), code) != pressed.end(); }
    void begin();                                           // forget last frame's events, keep what is held
    void key(int code, bool is_down);                       // record a press or release (wheel codes are press + release at once)
    void release_all();
    void release_pad();                                     // everything on the controller is let go
    void pad_codes(f32 dt);                                 // sticks and triggers as buttons, and the repeating of a held direction: once a frame, after pad.left ... pad.rt are set. A real controller and a made-up one of a script both go through here
};

struct WindowConfig { std::string title = "Black Friday"; int width = 1920, height = 1080, monitor = 0; bool fullscreen = true; };
bool plat_open(const WindowConfig& c);                      // window + input. Never called in headless runs
void plat_close();
SDL_Window* plat_window();
std::string plat_error();                                   // why the last call failed, for the log
void plat_poll(InputFrame& in);
void plat_capture_mouse(bool on);                           // hides the cursor and delivers raw motion; released automatically while the window has no focus
void plat_show_mouse(bool on);                              // the arrow of the mouse while it is not captured: gone while the player uses the controller
void plat_text_input(bool on);                              // typed text arrives in InputFrame::text only while this is on (menus)
void plat_set_window(int width, int height, bool fullscreen, int monitor);     // live settings change
struct Monitor { std::string name; int width = 0, height = 0; f32 hz = 60; };
std::vector<Monitor> plat_monitors(); f32 plat_refresh();        // pictures a second of the monitor the window is on, 60 when nobody knows
std::vector<std::pair<int, int>> plat_window_sizes(int monitor);               // sizes worth offering in Settings, largest first
std::string plat_clipboard(); void plat_set_clipboard(const std::string& text);
void plat_message_box(const std::string& title, const std::string& text);      // last resort when the renderer cannot start

// The controller (pad.cpp). SDL's gamepads only: a lamp of the mainboard that calls itself a joystick is none. Found, lost and found again at any time; with two of them the one touched last counts. Nothing arrives and nothing rumbles while the window has no focus.
void plat_pad(bool on);                                     // Settings::pad: the player uses it. Off: it is still found, and its codes still arrive, so that a menu can ask
void plat_rumble(f32 low, f32 high, f32 seconds);           // 0..1 each: low the heavy motor, high the light one. A new call takes the place of the one before, 0 0 0 stops it. Does nothing while plat_pad is off

// Sleeps so that frames start at an even rate. fps <= 0 = no limit. Returns the seconds spent waiting.
struct FramePacer { f64 next = 0; f64 wait(f64 fps); };

// Sound device. `mix` fills interleaved stereo floats at 48 kHz on the device's own thread.
bool plat_audio_open(void (*mix)(f32* stereo, int frames)); void plat_audio_close();

// Microphone, one channel at 48 kHz. Opened by the walkie-talkie (src/voice) and by nothing else: src/voice/voice.h says when that is allowed. From any thread, one at a time.
bool plat_mic_open(const std::string& name, std::string& why);                 // name: from plat_mics(), empty = the usual one of this computer. why: a sentence for the player
int plat_mic_read(f32* mono, int most);                     // what has come since the last call; -1: the device is gone
void plat_mic_close(); std::vector<std::string> plat_mics();

// Paths and crash reports.
std::string plat_exe_dir();                                 // folder of the running program, with a trailing slash
void plat_crash_log(const std::string& path, const std::string& version);      // on a crash: signal, call stack and the notes below go to this file
// For runs without a window: when plat_alive() has not been called for that many seconds, the call stack of the main thread is printed and the program ends with code 4.
// So a run that hangs (in the driver, on another thread) says where, and does not keep the graphics card from the others. `doing` must be a text that stays valid.
void plat_watchdog(int seconds); void plat_alive(const char* doing);
void plat_crash_note(const char* key, const char* value);   // "gpu", "map", "wave"... short facts that help to read a crash report; at most 8 keys
} // namespace bf
