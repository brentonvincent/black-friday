// A keyboard and a mouse for wayland.sh. They are plugged in the whole time, like real ones, and the game gets the same events as from real ones, also while it holds the pointer.
// Reads one command per line and answers "ok" when it is done:
//   key space            presses and releases           hold w+shift 1.5     keeps keys pressed, seconds
//   down w | up w        only one half of it            move 300 0 0.5       moves by that much in that many seconds (default: like a hand)
//   at 960 540           moves to that spot             click 1              1 left, 2 right, 3 middle
//   mouse 1 0.8          keeps a button pressed         wheel 1              notches, down is positive
//   mdown 2 | mup 2      only one half of it            wait 0.5
#define _GNU_SOURCE
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <linux/input-event-codes.h>
#include <wayland-client.h>
#include <xkbcommon/xkbcommon.h>
#include "virtual-pointer.h"
#include "virtual-keyboard.h"
static struct zwlr_virtual_pointer_manager_v1* mice; static struct zwp_virtual_keyboard_manager_v1* boards; static struct wl_seat* seat; static struct wl_display* d;
static struct zwlr_virtual_pointer_v1* p; static struct zwp_virtual_keyboard_v1* k; static unsigned mods;
static void add(void* u, struct wl_registry* r, uint32_t id, const char* n, uint32_t v) {
    (void)u; (void)v;
    if (!strcmp(n, zwlr_virtual_pointer_manager_v1_interface.name)) mice = wl_registry_bind(r, id, &zwlr_virtual_pointer_manager_v1_interface, 1);
    if (!strcmp(n, zwp_virtual_keyboard_manager_v1_interface.name)) boards = wl_registry_bind(r, id, &zwp_virtual_keyboard_manager_v1_interface, 1);
    if (!strcmp(n, wl_seat_interface.name)) seat = wl_registry_bind(r, id, &wl_seat_interface, 1);
}
static void gone(void* u, struct wl_registry* r, uint32_t id) { (void)u; (void)r; (void)id; }
static uint32_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (uint32_t)(t.tv_sec * 1000 + t.tv_nsec / 1000000); }
static void rest(double s) { wl_display_flush(d); if (s <= 0) return; struct timespec t = {(time_t)s, (long)((s - floor(s)) * 1e9)}; nanosleep(&t, NULL); }
static int code(const char* n) {
    static const struct { const char* n; int c; } K[] = {{"space", KEY_SPACE}, {"enter", KEY_ENTER}, {"esc", KEY_ESC}, {"tab", KEY_TAB}, {"shift", KEY_LEFTSHIFT}, {"ctrl", KEY_LEFTCTRL}, {"alt", KEY_LEFTALT}, {"up", KEY_UP}, {"down", KEY_DOWN}, {"left", KEY_LEFT}, {"right", KEY_RIGHT}, {"backspace", KEY_BACKSPACE}, {"f1", KEY_F1}, {"f11", KEY_F11}, {"minus", KEY_MINUS}};
    static const char* rows[] = {"1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"}; static const int first[] = {KEY_1, KEY_Q, KEY_A, KEY_Z};
    for (size_t i = 0; i < sizeof K / sizeof *K; i++) if (!strcmp(K[i].n, n)) return K[i].c;
    if (n[0] && !n[1]) for (int r = 0; r < 4; r++) { const char* at = strchr(rows[r], n[0]); if (at) return first[r] + (int)(at - rows[r]); }
    return -1;
}
static int press(char* names, int state) {                  // "w+shift"
    int ok = 1; char* save; for (char* n = strtok_r(names, "+", &save); n; n = strtok_r(NULL, "+", &save)) {
        const int c = code(n); if (c < 0) { ok = 0; continue; } zwp_virtual_keyboard_v1_key(k, now(), (uint32_t)c, (uint32_t)state);
        const unsigned m = c == KEY_LEFTSHIFT ? 1 : c == KEY_LEFTCTRL ? 4 : c == KEY_LEFTALT ? 8 : 0; if (m) { mods = state ? mods | m : mods & ~m; zwp_virtual_keyboard_v1_modifiers(k, mods, 0, 0, 0); }
    }
    wl_display_flush(d); return ok;
}
static void button(int b, int state) { static const uint32_t B[4] = {BTN_LEFT, BTN_LEFT, BTN_RIGHT, BTN_MIDDLE}; zwlr_virtual_pointer_v1_button(p, now(), B[b & 3], (uint32_t)state); zwlr_virtual_pointer_v1_frame(p); wl_display_flush(d); }
int main(int argc, char** argv) {
    const int W = argc > 1 ? atoi(argv[1]) : 1920, H = argc > 2 ? atoi(argv[2]) : 1080; setvbuf(stdout, NULL, _IOLBF, 0);
    d = wl_display_connect(NULL); if (!d) { puts("BAD no desktop"); return 1; }
    struct wl_registry* r = wl_display_get_registry(d); static const struct wl_registry_listener L = {add, gone}; wl_registry_add_listener(r, &L, NULL); wl_display_roundtrip(d);
    if (!mice || !boards || !seat) { puts("BAD this desktop has no virtual keyboard or mouse"); return 1; }
    struct xkb_context* x = xkb_context_new(XKB_CONTEXT_NO_FLAGS); struct xkb_rule_names names = {"evdev", "pc105", "us", "", ""}; struct xkb_keymap* map = xkb_keymap_new_from_names(x, &names, XKB_KEYMAP_COMPILE_NO_FLAGS); if (!map) { puts("BAD no keyboard layout"); return 1; }
    char* text = xkb_keymap_get_as_string(map, XKB_KEYMAP_FORMAT_TEXT_V1); const size_t size = strlen(text) + 1; const int fd = memfd_create("keymap", MFD_CLOEXEC); if (fd < 0 || write(fd, text, size) != (ssize_t)size) { puts("BAD keyboard layout"); return 1; }
    k = zwp_virtual_keyboard_manager_v1_create_virtual_keyboard(boards, seat); zwp_virtual_keyboard_v1_keymap(k, WL_KEYBOARD_KEYMAP_FORMAT_XKB_V1, fd, (uint32_t)size); p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(mice, seat); wl_display_roundtrip(d); puts("ok");
    char line[256], what[32], a[64]; while (fgets(line, sizeof line, stdin)) {
        double b = 0, c = -1; a[0] = 0; const int n = sscanf(line, "%31s %63s %lf %lf", what, a, &b, &c); if (n < 1) { puts("ok"); continue; } const double av = atof(a); const int ai = atoi(a); int ok = 1; char copy[64]; strcpy(copy, a);
        if (!strcmp(what, "key")) { ok = press(a, 1); rest(.06); press(copy, 0); }
        else if (!strcmp(what, "hold")) { ok = press(a, 1); rest(b); press(copy, 0); }
        else if (!strcmp(what, "down")) ok = press(a, 1);
        else if (!strcmp(what, "up")) ok = press(a, 0);
        else if (!strcmp(what, "move")) { const double len = hypot(av, b); int steps = c > 0 ? (int)(c / .004) + 1 : (int)(len / 6) + 1; if (steps > 5000) steps = 5000; for (int i = 0; i < steps; i++) { zwlr_virtual_pointer_v1_motion(p, now(), wl_fixed_from_double(av / steps), wl_fixed_from_double(b / steps)); zwlr_virtual_pointer_v1_frame(p); rest(.004); } }
        else if (!strcmp(what, "at")) { zwlr_virtual_pointer_v1_motion_absolute(p, now(), (uint32_t)av, (uint32_t)b, (uint32_t)W, (uint32_t)H); zwlr_virtual_pointer_v1_frame(p); rest(.03); }
        else if (!strcmp(what, "click")) { button(ai, 1); rest(.06); button(ai, 0); }
        else if (!strcmp(what, "mouse")) { button(ai, 1); rest(b); button(ai, 0); }
        else if (!strcmp(what, "mdown")) button(ai, 1);
        else if (!strcmp(what, "mup")) button(ai, 0);
        else if (!strcmp(what, "wheel")) { zwlr_virtual_pointer_v1_axis_source(p, WL_POINTER_AXIS_SOURCE_WHEEL); zwlr_virtual_pointer_v1_axis_discrete(p, now(), WL_POINTER_AXIS_VERTICAL_SCROLL, wl_fixed_from_int(15 * ai), ai); zwlr_virtual_pointer_v1_frame(p); }
        else if (!strcmp(what, "wait")) rest(av); else ok = 0;
        wl_display_roundtrip(d); rest(.02); puts(ok ? "ok" : "BAD");
    }
    zwlr_virtual_pointer_v1_destroy(p); zwp_virtual_keyboard_v1_destroy(k); wl_display_roundtrip(d); wl_display_disconnect(d); return 0;
}
