// A controller for the invisible desktop: stands between the game and SDL and plugs a virtual gamepad of SDL into the game itself. Nothing outside of this program ever sees it, and a real one is never opened (wayland.sh tells SDL to ignore all others).
// Reads the file BF_PAD, one command per line, as they come in:  plug [name]   pull   press a [seconds]   hold rt   release rt   left x y   right x y
// Writes to the game's log what comes back: "[pad] rumble 0.50 0.25". The game cannot tell it from a real one: it gets the events of SDL's gamepads.
#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REAL(f) ((__typeof__(&f))dlsym(RTLD_NEXT, #f))
static const char* NAMES[] = {"a", "b", "x", "y", "view", "guide", "menu", "l3", "r3", "lb", "rb", "up", "down", "left", "right"};
static SDL_JoystickID id = 0; static SDL_Joystick* joy = NULL; static Uint64 until[32]; static char name[64] = "Test Controller"; static FILE* in = NULL; static int shakes = 0;
static bool SDLCALL shake(void* u, Uint16 low, Uint16 high) { (void)u; if (low || high) { if (shakes++ < 200) fprintf(stderr, "[pad] rumble %.2f %.2f\n", low / 65535., high / 65535.); } else if (shakes <= 200) fprintf(stderr, "[pad] still\n"); return true; }
static int code(const char* w) { for (int i = 0; i < 15; i++) if (!strcmp(w, NAMES[i])) return i; return !strcmp(w, "lt") ? 20 : !strcmp(w, "rt") ? 21 : -1; }
static void put(int c, bool on) { if (!joy || c < 0) return; if (c >= 20) SDL_SetJoystickVirtualAxis(joy, SDL_GAMEPAD_AXIS_LEFT_TRIGGER + c - 20, on ? 32767 : -32768); else SDL_SetJoystickVirtualButton(joy, c, on); }
static Sint16 part(const char* w) { const double v = w ? atof(w) : 0; return (Sint16)((v > 1 ? 1 : v < -1 ? -1 : v) * 32767); }
static void run(char* line) {
    char* w[8] = {0}; int n = 0; for (char* t = strtok(line, " \t\r\n"); t && n < 8; t = strtok(NULL, " \t\r\n")) w[n++] = t; if (!n) return; fprintf(stderr, "[pad]"); for (int i = 0; i < n; i++) fprintf(stderr, " %s", w[i]); fprintf(stderr, "\n");
    if (!strcmp(w[0], "plug") && !id) {
        if (n > 1) { name[0] = 0; for (int i = 1; i < n; i++) { if (i > 1) strncat(name, " ", sizeof name - strlen(name) - 1); strncat(name, w[i], sizeof name - strlen(name) - 1); } }
        SDL_VirtualJoystickDesc d; SDL_INIT_INTERFACE(&d); d.type = SDL_JOYSTICK_TYPE_GAMEPAD; d.vendor_id = 0x045e; d.product_id = 0x028e; d.naxes = SDL_GAMEPAD_AXIS_COUNT; d.nbuttons = 15; d.button_mask = 0x7fff; d.axis_mask = 0x3f; d.name = name; d.Rumble = shake;
        id = SDL_AttachVirtualJoystick(&d); joy = id ? SDL_OpenJoystick(id) : NULL; if (!joy) fprintf(stderr, "[pad] cannot be plugged in: %s\n", SDL_GetError()); put(20, false); put(21, false);
    } else if (!strcmp(w[0], "pull")) { if (joy) SDL_CloseJoystick(joy); if (id) SDL_DetachVirtualJoystick(id); joy = NULL; id = 0; memset(until, 0, sizeof until); }
    else if (n == 3 && (!strcmp(w[0], "left") || !strcmp(w[0], "right"))) { const int a = *w[0] == 'l' ? 0 : 2; if (joy) { SDL_SetJoystickVirtualAxis(joy, a, part(w[1])); SDL_SetJoystickVirtualAxis(joy, a + 1, (Sint16)-part(w[2])); } }
    else if (n > 1) { const int c = code(w[1]); if (c < 0) { fprintf(stderr, "[pad] no button called %s\n", w[1]); return; } put(c, strcmp(w[0], "release") != 0); until[c] = !strcmp(w[0], "press") ? SDL_GetTicks() + (Uint64)((n > 2 ? atof(w[2]) : .08) * 1000) : 0; }
}
bool SDL_PollEvent(SDL_Event* e) {
    if (REAL(SDL_PollEvent)(e)) return true;
    if (!SDL_WasInit(SDL_INIT_GAMEPAD)) return false;       // once a frame, when everything is read
    const Uint64 now = SDL_GetTicks(); for (int i = 0; i < 32; i++) if (until[i] && now >= until[i]) { until[i] = 0; put(i, false); }
    if (!in) { const char* f = getenv("BF_PAD"); in = f ? fopen(f, "r") : NULL; if (!in) return false; }
    static char line[256]; static size_t have = 0; int c; clearerr(in); while ((c = fgetc(in)) != EOF) { if (c == '\n') { line[have] = 0; have = 0; run(line); } else if (have < sizeof line - 1) line[have++] = (char)c; } return false;
}
