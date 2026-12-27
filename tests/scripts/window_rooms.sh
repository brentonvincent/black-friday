#!/usr/bin/env bash
# The room screens in the real window program, for the two things that scripts without a window cannot see: the clipboard, and what the game still knows after it has been closed.
# Sam has his room open (a copy without a window). Alex pastes the line that Sam has sent him, joins, leaves, opens a room of his own, copies its line and quits. After a new start he copies it once more
# and goes back to Sam with one key. Alex's window is SDL's "offscreen" one in memory, the sound device is a dummy, the clipboard is SDL's own, and both live in a network that contains nobody else:
# the desktop notices nothing. The processor has to draw, so it takes a minute or two:   tools/gpu.sh light tests/scripts/window_rooms.sh build/<role>/blackfriday
set -u; here="$(cd "$(dirname "$0")" && pwd)"; exe="$(readlink -f "${1:-$here/../../build/app/blackfriday}")"; [ -x "$exe" ] || { echo "window_rooms: no program at $exe"; exit 1; }
if [ "${2:-}" != inside ]; then exec unshare -Urn --kill-child --fork "$0" "$exe" inside; fi
ip link set lo up && ip link add home0 type dummy && ip addr add 192.168.77.2/24 brd + dev home0 && ip link set home0 up || { echo "window_rooms: no network of our own"; exit 1; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/bf_rooms.XXXXXX"); sam=0; trap '[ $sam = 0 ] || kill $sam 2>/dev/null; rm -rf "$tmp"' EXIT
cat > "$tmp/hands.c" <<'E'
// Stands between the game and SDL: presses the keys of STEPS, one after the other, and writes down what goes through the clipboard. CLIP is what Alex has copied from his chat with Sam.
// STEPS: "40" press and let go of that key; "v" Ctrl+V; "." a tenth of a second and two pictures; "~" one second and eight pictures (the title screen does not listen at first); "+words" wait until the log of the game says them, "=words" until they are in its settings file; "quit".
#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REAL(f) ((__typeof__(&f))dlsym(RTLD_NEXT, #f))
static SDL_Event now[4]; static int count = 0, given = 0, held[2], holding = 0, idle = 0; static Uint64 until = 0; static char *steps = NULL; static bool own = false;
static void key(int code, bool down) { SDL_Event* e = &now[count++]; memset(e, 0, sizeof *e); e->type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP; e->key.scancode = (SDL_Scancode)code; e->key.key = SDL_GetKeyFromScancode((SDL_Scancode)code, 0, false); e->key.down = down; }
static bool stands_in(const char* file, const char* words) { static char b[1 << 20]; FILE* f = file ? fopen(file, "rb") : NULL; if (!f) return false; size_t n = fread(b, 1, sizeof b - 1, f); fclose(f); for (size_t i = 0; i < n; i++) if (!b[i]) b[i] = ' '; b[n] = 0; return strstr(b, words) != NULL; }
static void next_picture(void) {
    count = given = 0; if (!steps) { const char* s = getenv("STEPS"); steps = strdup(s ? s : ""); }
    if (holding) { for (int i = 0; i < holding; i++) key(held[i], false); holding = 0; return; }
    if (idle) idle--;
    if (idle || SDL_GetTicks() < until) return;
    if (!*steps) return;
    char* end = strchr(steps, ';'); size_t n = end ? (size_t)(end - steps) : strlen(steps); char w[200]; snprintf(w, sizeof w, "%.*s", (int)n, steps);
    if (*w == '+' && !stands_in(getenv("LOG"), w + 1)) return;
    if (*w == '=' && !stands_in(getenv("SETTINGS"), w + 1)) return;
    steps += n + (end != NULL); fprintf(stderr, "[test] %s\n", *w == '+' || *w == '=' ? "there it is" : w);
    if (*w == '.') { idle = 2; until = SDL_GetTicks() + 100; } else if (*w == '~') { idle = 8; until = SDL_GetTicks() + 1000; } else if (*w == 'v') { held[0] = 224; held[1] = 25; holding = 2; } else if (*w == 'q') { memset(&now[0], 0, sizeof now[0]); now[0].type = SDL_EVENT_QUIT; count = 1; } else if (*w >= '0' && *w <= '9') { held[0] = atoi(w); holding = 1; }
    for (int i = 0; i < holding; i++) key(held[i], true);
}
bool SDL_PollEvent(SDL_Event* e) { if (REAL(SDL_PollEvent)(e)) return true; if (given < count) { *e = now[given++]; return true; } next_picture(); return false; }
bool SDL_SetWindowRelativeMouseMode(SDL_Window* w, bool on) { (void)w; (void)on; return true; }     // never the real mouse
bool SDL_SetClipboardText(const char* t) { own = true; fprintf(stderr, "[test] copied: %s\n", t); return REAL(SDL_SetClipboardText)(t); }
char* SDL_GetClipboardText(void) { const char* c = getenv("CLIP"); char* t = own || !c ? REAL(SDL_GetClipboardText)() : SDL_strdup(c); fprintf(stderr, "[test] pasted: %s\n", t); return t; }
E
cc -shared -fPIC -O1 -Wall -o "$tmp/hands.so" "$tmp/hands.c" -ldl || exit 1
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS; export SDL_VIDEO_DRIVER=offscreen SDL_AUDIO_DRIVER=dummy LP_NUM_THREADS=6
home() { mkdir -p "$tmp/$1"; export HOME="$tmp/$1" XDG_DATA_HOME="$tmp/$1/data" XDG_CACHE_HOME="$tmp/$1/cache" XDG_CONFIG_HOME="$tmp/$1/config"; }

cat > "$tmp/sam.txt" <<'E'
load test 7
menu main
host "Sam's store" "mop-bucket-27"
wait until players == 2 500
wait until players == 1 500
wait until players == 2 500
wait 600
E
( home sam; exec "$exe" --script "$tmp/sam.txt" --name Sam ) > "$tmp/sam.log" 2>&1 & sam=$!

line="Black Friday room: Sam's store, password: mop-bucket-27"; home alex; file="$XDG_DATA_HOME/blackfriday/settings.txt"
play() { STEPS="$2" CLIP="$line" LOG="$tmp/$1.log" SETTINGS="$file" LD_PRELOAD="$tmp/hands.so" timeout -s TERM "${T:-240}" "$exe" --windowed --size 640x360 --set preset=low --set scale=0.5 --map test --name Alex > "$tmp/$1.log" 2>&1; local c=$?; [ $c = 0 ] || { echo "BAD   the $1 start ended with code $c"; bad=1; }; }
bad=0; ok() { if [ "$2" = 1 ]; then echo "ok    $1"; else echo "BAD   $1"; bad=1; fi; }
has() { grep -qF -- "$2" "$tmp/$1.log" && echo 1 || echo 0; }

# 44 Space, 40 Enter, 41 Escape, 79 Right, 80 Left, 82 Up. The main menu: Play solo, Host, Join, ...
play first "+sound device opened;~;44;~;79;79;40;.;v;.;40;=recent ;.;.;41;.;80;40;.;.;80;40;.;40;.;.;82;40;+copied: ;.;quit"
ok "Ctrl+V on the Join screen takes the line of the chat"                    "$(has first "[test] pasted: $line")"
ok "both fields were right: Alex is in Sam's room"                           "$(has first "Sam” connected")"
ok "the settings file is there, and only its owner can read it"              "$([ -f "$file" ] && [ "$(stat -c %a "$file")" = 600 ] && echo 1 || echo 0)"
ok "Sam's room is among the recent rooms, with its password"                 "$(grep -aqP "^recent .*Sam's store\tmop-bucket-27" "$file" 2>/dev/null && echo 1 || echo 0)"
mine=$(grep -oE "copied: Black Friday room: Alex's store, password: [a-z]+-[a-z]+-[0-9]+" "$tmp/first.log" | tail -1)
ok "Copy in his own lobby puts the line for others into the clipboard"       "$([ -n "$mine" ] && echo 1 || echo 0)"

play second "+sound device opened;~;44;~;79;40;.;40;.;.;82;40;+copied: ;.;41;.;80;40;.;.;79;40;.;.;40;+Sam” connected;.;.;.;quit"
again=$(grep -oE "copied: Black Friday room: .*" "$tmp/second.log" | tail -1)
ok "after a new start: his own room has the same name and the same password" "$([ -n "$mine" ] && [ "$mine" = "$again" ] && echo 1 || echo 0)"
ok "after a new start: one key on the Join screen and he is with Sam again"  "$(has second "Sam” connected")"
[ $bad = 0 ] && echo "all good" || for f in first second sam; do echo "---- $f"; grep -v "event\|pipeline" "$tmp/$f.log" 2>/dev/null | tail -60 | cut -c1-200; done
exit $bad
