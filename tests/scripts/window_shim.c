// Helper of window.sh: stands between the game and SDL, feeds it a fixed list of key presses, mouse moves and window events, and writes down what the game does with the mouse.
// Nothing of it reaches the desktop: the game runs on SDL's own "offscreen" screen and "dummy" sound device. INJECT="30 down 44;31 up 44" = after 30 frames of the title screen press Space, then let go.
#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct { int frame; char what[24]; double v; } list[64];
static bool covered = false; static Uint64 last = 0;
static int frame = -1, at = 0, n = -1;                      // the clock starts when the game opens its sound device: loading is over then, however long it took

static void read_list(void) {
    n = 0; const char* p = getenv("INJECT"); if (!p) return;
    char* s = strdup(p); for (char* t = strtok(s, ";"); t && n < 64; t = strtok(NULL, ";")) if (sscanf(t, "%d %23s %lf", &list[n].frame, list[n].what, &list[n].v) >= 2) n++;
    free(s);
}
SDL_AudioStream* SDL_OpenAudioDeviceStream(SDL_AudioDeviceID id, const SDL_AudioSpec* spec, SDL_AudioStreamCallback cb, void* user) {
    SDL_AudioStream* (*real)(SDL_AudioDeviceID, const SDL_AudioSpec*, SDL_AudioStreamCallback, void*) = dlsym(RTLD_NEXT, "SDL_OpenAudioDeviceStream");
    frame = 0; return real(id, spec, cb, user);
}
bool SDL_PollEvent(SDL_Event* e) {
    static bool (*real)(SDL_Event*); if (!real) { real = dlsym(RTLD_NEXT, "SDL_PollEvent"); read_list(); }
    if (real(e)) return true;
    while (frame >= 0 && at < n && list[at].frame <= frame) {
        const char* w = list[at].what; const double v = list[at].v; at++; memset(e, 0, sizeof *e); fprintf(stderr, "[test] frame %d: %s %g\n", frame, w, v);
        if (!strcmp(w, "down") || !strcmp(w, "up")) { e->type = w[0] == 'd' ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP; e->key.scancode = (SDL_Scancode)v; e->key.key = SDL_GetKeyFromScancode((SDL_Scancode)v, 0, false); e->key.down = w[0] == 'd'; return true; }
        if (!strcmp(w, "mouse")) { e->type = SDL_EVENT_MOUSE_MOTION; e->motion.xrel = (float)v; e->motion.x = e->motion.y = 100; return true; }
        if (!strcmp(w, "lost")) { e->type = SDL_EVENT_WINDOW_FOCUS_LOST; return true; }
        if (!strcmp(w, "gained")) { e->type = SDL_EVENT_WINDOW_FOCUS_GAINED; return true; }
        if (!strcmp(w, "cover")) { covered = v != 0; continue; }
        if (!strcmp(w, "quit")) { e->type = SDL_EVENT_QUIT; return true; }
        if (!strcmp(w, "size")) { int c = 0; SDL_Window** ws = SDL_GetWindows(&c); if (c) SDL_SetWindowSize(ws[0], (int)v, (int)(v * 9 / 16)); SDL_free(ws); if (real(e)) return true; }
    }
    Uint64 now = SDL_GetTicks(); if (covered && last && now - last < 90) fprintf(stderr, "[test] frame %d: %d ms, nothing was drawn\n", frame, (int)(now - last)); last = now;     // the processor needs several hundred for a picture
    if (frame >= 0) frame++;
    return false;
}
SDL_WindowFlags SDL_GetWindowFlags(SDL_Window* w) {
    static SDL_WindowFlags (*real)(SDL_Window*); if (!real) real = dlsym(RTLD_NEXT, "SDL_GetWindowFlags");
    return real(w) | (covered ? SDL_WINDOW_OCCLUDED : 0);
}
bool SDL_SetWindowRelativeMouseMode(SDL_Window* w, bool on) { (void)w; fprintf(stderr, "[test] frame %d: the game %s the mouse\n", frame, on ? "takes" : "gives back"); return true; }     // never the real mouse
