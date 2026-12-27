// What a turn of the mouse wheel becomes: one press, however many notches it has and however slowly they come. Keys are left alone. No window and no graphics card needed.
#include "client/controls.h"
#include <SDL3/SDL_scancode.h>
#include <cstdio>
using namespace bf;
static int failed = 0, checks = 0;
#define CHECK(x, ...) do { checks++; if (!(x)) { failed++; std::printf("FAIL line %d: %s  ", __LINE__, #x); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

// how many presses of an action come out of notches that far apart
static int presses(int code, u32 button, int notches, f32 apart, int fps, int turns = 1, f32 rest = 0) {
    Controls c; Settings cfg; Player p; InputFrame in; int n = 0; const f32 dt = 1.f / (f32)fps; f32 t = 0, next = .1f; int left = notches; turns--;
    for (int f = 0; f < fps * 12; f++, t += dt) { in.begin(); if (left > 0 && t >= next) { in.key(code, true); left--; next += apart; if (!left && turns > 0) { turns--; left = notches; next += rest - apart; } } const PlayerCmd q = controls_read(c, in, cfg, p, dt); n += (q.pressed & button) != 0; CHECK(!(q.pressed & button) || (q.down & button), "pressed without down"); if (code < CODE_MOUSE && in.held(code)) in.key(code, false); }
    return n;
}
// The view ends at 89 degrees, not the mouse: whatever a long burst has added, he can look straight down and straight up.
static void ends_of_the_view() {
    for (const f32 kick : {0.f, .3f, 1.1f, -.2f}) { Controls c; Settings cfg; Player p; p.recoil_p = kick; InputFrame in; PlayerCmd q; for (int i = 0; i < 400; i++) { in.begin(); in.look = {0, 40}; q = controls_read(c, in, cfg, p, 1 / 60.f); } CHECK(std::fabs(q.pitch + p.recoil_p + 89 * DEG) < .001f, "kick %.1f: the lowest view is %.1f degrees", kick, (q.pitch + p.recoil_p) / DEG);
        for (int i = 0; i < 800; i++) { in.begin(); in.look = {0, -40}; q = controls_read(c, in, cfg, p, 1 / 60.f); } CHECK(std::fabs(q.pitch + p.recoil_p - 89 * DEG) < .001f, "kick %.1f: the highest view is %.1f degrees", kick, (q.pitch + p.recoil_p) / DEG); p.recoil_p = 0; in.begin(); q = controls_read(c, in, cfg, p, 1 / 60.f); CHECK(std::fabs(q.pitch) <= 89.01f * DEG, "and when the kick is over it ends there, too: %.1f", q.pitch / DEG); }
}
int main() {
    ends_of_the_view();
    for (const int fps : {30, 60, 144, 300}) for (const int notches : {1, 2, 3, 4, 5, 7, 10}) for (const f32 apart : {.01f, .033f, .1f, .15f, .2f}) {
        int n = presses(CODE_WHEEL_UP, BTN_WEAPON_NEXT, notches, apart, fps); CHECK(n == 1, "%d notches up, %.0f ms apart at %d fps: %d switches", notches, apart * 1e3f, fps, n);
        n = presses(CODE_WHEEL_DOWN, BTN_RELOAD, notches, apart, fps); CHECK(n == 1, "%d notches down, %.0f ms apart at %d fps: %d reloads", notches, apart * 1e3f, fps, n);
    }
    for (const int fps : {30, 60, 144}) { int n = presses(CODE_WHEEL_UP, BTN_WEAPON_NEXT, 4, .03f, fps, 3, .4f); CHECK(n == 3, "three turns with a pause of 0.4 s: %d switches at %d fps", n, fps); n = presses(CODE_WHEEL_UP, BTN_WEAPON_NEXT, 5, .5f, fps); CHECK(n == 5, "five single notches, half a second apart: %d at %d fps", n, fps); }
    int n = presses(SDL_SCANCODE_R, BTN_RELOAD, 5, .1f, 60); CHECK(n == 5, "the key R five times: %d", n); n = presses(CODE_MOUSE + 1, BTN_FIRE, 6, .08f, 60); CHECK(n >= 1, "the left button: %d", n);
    { Controls c; Settings cfg; Player p; InputFrame in; int up = 0, down = 0; for (int f = 0; f < 60; f++) { in.begin(); if (f == 30) in.key(CODE_WHEEL_UP, true); if (f == 33) in.key(CODE_WHEEL_DOWN, true); const PlayerCmd q = controls_read(c, in, cfg, p, 1 / 60.f); up += (q.pressed & BTN_WEAPON_NEXT) != 0; down += (q.pressed & BTN_RELOAD) != 0; } CHECK(up == 1 && down == 1, "up and at once down: %d switches, %d reloads", up, down); }
    std::printf("controls %s (%d checks)\n", failed ? "FAILED" : "ok", checks); return failed ? 1 : 0;
}
