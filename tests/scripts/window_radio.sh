#!/usr/bin/env bash
# The walkie-talkie in the real window program, with the code that opens a real microphone, but never with a real one: SDL's "disk" driver plays the microphone from a file (made-up speech)
# and writes what the loudspeakers would play into another. Sam has the window and is the host, Alex is a copy without a window. Proves that the microphone stays closed until Sam presses the key
# with somebody else in his room, that both hear each other, that it is closed again when Alex leaves, and that nothing of it is left on the disk or in the log.
# No window opens, nothing sounds, both live in a network that contains nobody else. Takes about a minute:   tools/soft.sh tests/scripts/window_radio.sh build/<role>/blackfriday
set -u; here="$(cd "$(dirname "$0")" && pwd)"; exe="$(readlink -f "${1:-$here/../../build/app/blackfriday}")"; [ -x "$exe" ] || { echo "window_radio: no program at $exe"; exit 1; }
if [ "${2:-}" != inside ]; then exec unshare -Urn --kill-child --fork "$0" "$exe" inside; fi
ip link set lo up || { echo "window_radio: no network of our own"; exit 1; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/bf_radio.XXXXXX"); kids=(); trap 'for k in ${kids[@]+"${kids[@]}"}; do kill "$k" 2>/dev/null; done; [ -n "${KEEP:-}" ] && echo "kept: $tmp" || rm -rf "$tmp"' EXIT
cat > "$tmp/hands.c" <<'E'
// Stands between the game and SDL: works through STEPS and writes down every sound device that is opened, looked at or closed.
// STEPS: "40" press and let go of that key; "d5" hold it down; "u5" let go; "." some time and two pictures; "~2.5" so many seconds and at least two pictures; "+words" wait until the game's own log says them, "@words" the log of the other copy;
// "mark word" write down how much the loudspeakers have played so far; "quit".
#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#define REAL(f) ((__typeof__(&f))dlsym(RTLD_NEXT, #f))
static SDL_Event now[4]; static int count = 0, given = 0, held = 0, idle = 0; static Uint64 until = 0; static char *steps = NULL; static SDL_AudioStream *mic = NULL;
static void key(int code, bool down) { SDL_Event* e = &now[count++]; memset(e, 0, sizeof *e); e->type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP; e->key.scancode = (SDL_Scancode)code; e->key.key = SDL_GetKeyFromScancode((SDL_Scancode)code, 0, false); e->key.down = down; }
static bool stands_in(const char* file, const char* words) { static char b[1 << 20]; FILE* f = file ? fopen(file, "rb") : NULL; if (!f) return false; size_t n = fread(b, 1, sizeof b - 1, f); fclose(f); for (size_t i = 0; i < n; i++) if (!b[i]) b[i] = ' '; b[n] = 0; return strstr(b, words) != NULL; }
static void next_picture(void) {
    count = given = 0; if (!steps) { const char* s = getenv("STEPS"); steps = strdup(s ? s : ""); }
    if (held) { key(held, false); held = 0; return; }
    if (idle) idle--;
    if (idle || SDL_GetTicks() < until || !*steps) return;
    char* end = strchr(steps, ';'); size_t n = end ? (size_t)(end - steps) : strlen(steps); char w[200]; snprintf(w, sizeof w, "%.*s", (int)n, steps);
    if (*w == '+' && !stands_in(getenv("LOG"), w + 1)) return;
    if (*w == '@' && !stands_in(getenv("OTHER"), w + 1)) return;
    steps += n + (end != NULL); struct stat st; const char* out = getenv("SDL_AUDIO_DISK_OUTPUT_FILE"); const long played = out && !stat(out, &st) ? (long)st.st_size : 0;
    fprintf(stderr, "[test] %.2f s: %s\n", SDL_GetTicks() / 1000., w); if (!strncmp(w, "mark ", 5)) { fprintf(stderr, "[test] played at %s: %ld\n", w + 5, played); return; }
    if (*w == '.') { idle = 2; until = SDL_GetTicks() + 100; } else if (*w == '~') { idle = 2; until = SDL_GetTicks() + (Uint64)(atof(w + 1) * 1000); } else if (*w == 'q') { memset(&now[0], 0, sizeof now[0]); now[0].type = SDL_EVENT_QUIT; count = 1; }
    else if (*w == 'd' || *w == 'u') key(atoi(w + 1), *w == 'd'); else if (*w >= '0' && *w <= '9') { held = atoi(w); key(held, true); }
}
bool SDL_PollEvent(SDL_Event* e) { if (REAL(SDL_PollEvent)(e)) return true; if (given < count) { *e = now[given++]; return true; } next_picture(); return false; }
bool SDL_SetWindowRelativeMouseMode(SDL_Window* w, bool on) { (void)w; (void)on; return true; }     // never the real mouse
SDL_AudioStream* SDL_OpenAudioDeviceStream(SDL_AudioDeviceID id, const SDL_AudioSpec* spec, SDL_AudioStreamCallback cb, void* user) {
    const char* driver = SDL_GetCurrentAudioDriver(); if (!driver || strcmp(driver, "disk")) { fprintf(stderr, "[test] NOT THE DISK DRIVER\n"); abort(); }                  // a real device is never touched, whatever goes wrong
    const bool in = !SDL_IsAudioDevicePlayback(id); SDL_AudioStream* s = REAL(SDL_OpenAudioDeviceStream)(id, spec, cb, user); fprintf(stderr, "[test] %s opened\n", in ? "MICROPHONE" : "loudspeakers"); if (in) mic = s; return s;
}
void SDL_DestroyAudioStream(SDL_AudioStream* s) { if (s && s == mic) { mic = NULL; fprintf(stderr, "[test] MICROPHONE closed\n"); } REAL(SDL_DestroyAudioStream)(s); }
E
cc -shared -fPIC -O1 -Wall -o "$tmp/hands.so" "$tmp/hands.c" -ldl || exit 1
# somebody who says "a e o a ..." at 150 Hz, three seconds at a time with a pause of one: one channel of 32 bit floats at 48 kHz, as the disk driver wants it
cat > "$tmp/say.c" <<'E'
#include <math.h>
#include <stdio.h>
int main(void) {
    static const double V[3][3] = {{730, 1090, 2440}, {530, 1840, 2480}, {570, 860, 2410}}; double y1[3] = {0}, y2[3] = {0}, ph = 0; unsigned r = 1;
    for (long i = 0; i < 48000L * 150; i++) {
        const double t = i / 48000., in = fmod(t, 4), a = in < 3 ? fmin(1, fmin(in, 3 - in) * 50) * (.6 + .4 * fabs(sin(t * 9))) : 0; const int v = (int)(t * 4) % 3; ph += (150 + 12 * sin(t * 3)) / 48000; if (ph >= 1) ph -= 1; r = r * 1664525u + 1013904223u;
        double x = ph < .37 ? .5 * sin(M_PI * ph / .37) : ph < .58 ? -.9 * sin(M_PI * (ph - .37) / .42) : 0; x += (int)r / 2147483648. * .01;
        for (int k = 0; k < 3; k++) { const double q = exp(-M_PI * (80 + 30 * k) / 48000), b1 = 2 * q * cos(2 * M_PI * V[v][k] / 48000), b2 = -q * q, y = (1 - b1 - b2) * x + b1 * y1[k] + b2 * y2[k]; y2[k] = y1[k]; y1[k] = y; x = y; }
        const float s = (float)(x * a * .10 + (int)r / 2147483648. * .0005); fwrite(&s, 4, 1, stdout);
    }
}
E
cc -O2 -o "$tmp/say" "$tmp/say.c" -lm && "$tmp/say" > "$tmp/mic.raw" || exit 1
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS PULSE_SERVER PIPEWIRE_REMOTE PIPEWIRE_RUNTIME_DIR; mkdir -p "$tmp/run"; export XDG_RUNTIME_DIR="$tmp/run"                       # the sound system of this desktop is not even known here
export SDL_VIDEO_DRIVER=offscreen SDL_AUDIO_DRIVER=disk SDL_AUDIO_DISK_INPUT_FILE="$tmp/mic.raw" SDL_AUDIO_DISK_OUTPUT_FILE="$tmp/ears.raw" LP_NUM_THREADS="${LP_NUM_THREADS:-4}"
home() { mkdir -p "$tmp/$1"; export HOME="$tmp/$1" XDG_DATA_HOME="$tmp/$1/data" XDG_CACHE_HOME="$tmp/$1/cache" XDG_CONFIG_HOME="$tmp/$1/config"; }
python3 "$here/../net/standins.py" broker 127.0.0.1 1883 & kids+=($!); python3 "$here/../net/standins.py" stun 127.0.0.1 3478 & kids+=($!); net=(--net broker=127.0.0.1:1883 --net stun=127.0.0.1:3478 --net delay=30 --net jitter=4 --net loss=1); sleep .4

# Alex waits outside until Sam has tried his key alone, then comes in, listens, talks, and leaves.
cat > "$tmp/alex.txt" <<'E'
load test 7
set pretend talker 1
join "Radio test" "mop-bucket-27"
wait until players == 2 60
wait 3
assert heard_packets_0 == 0
print players talk_here
wait until heard_now_0 == 1 90
wait 5
assert heard_0 > 3.5
assert heard_pitch_0 > 132
assert heard_pitch_0 < 168
assert mic_opened == 0
print heard_0 heard_pitch_0 heard_loud_0 heard_lost_0
wait until heard_now_0 == 0 60
wait 1.5
hold radio
wait 1
assert talk_mine == 1
print talk_mine
wait 5
release radio
wait 2
leave
wait 3
E
( home alex; export BF_COPY=2 BF_COPIES=2; until [ -e "$tmp/come" ]; do sleep .1; done; exec "$exe" --script "$tmp/alex.txt" --name Alex "${net[@]}" ) > "$tmp/alex.log" 2>&1 & kids+=($!)
( until grep -q "mark alone" "$tmp/sam.log" 2>/dev/null; do sleep .1; done; touch "$tmp/come" ) & kids+=($!)

home sam; bad=0; ok() { if [ "$2" = 1 ]; then echo "ok    $1"; else echo "BAD   $1"; bad=1; fi; }
# 5 = B. Alone in the open room he holds B: nothing may happen. With Alex there and no key pressed: nothing either. Then he holds it for 7 s, listens to Alex, and Alex leaves.
STEPS="+loudspeakers opened;~1;d5;~1.5;u5;5;~.5;mark alone;+Alex” connected;~3.5;mark before;d5;+MICROPHONE opened;~7;u5;@talk_mine=1;mark alex_talks;~3;mark alex_has_talked;+Alex” left the game;~1.5;mark end;quit" LOG="$tmp/sam.log" OTHER="$tmp/alex.log" LD_PRELOAD="$tmp/hands.so" \
    timeout -s TERM "${T:-150}" "$exe" --windowed --size 640x360 --set preset=low --set scale=0.5 --set sfx=0 --set music=0 --map test --name Sam --host "Radio test" --password mop-bucket-27 "${net[@]}" > "$tmp/sam.log" 2>&1; code=$?
wait "${kids[2]}"; alex=$?

at() { grep -n -- "^\[test\] [0-9. s:]*$1" "$tmp/sam.log" | head -1 | cut -d: -f1; }; before() { local a b; a=$(at "$1"); b=$(at "$2"); [ -n "$a" ] && [ -n "$b" ] && [ "$a" -lt "$b" ] && echo 1 || echo 0; }
ok "the game ends cleanly"                                                      "$([ $code = 0 ] && grep -q goodbye "$tmp/sam.log" && echo 1 || echo 0)"
ok "alone in his room Sam presses the key: the microphone stays closed"         "$(before 'mark alone' 'MICROPHONE opened')"
ok "Alex is there, no key is pressed: it stays closed"                          "$(before 'mark before' 'MICROPHONE opened')"
ok "the key opens it, once"                                                     "$([ "$(grep -c '^\[test\] MICROPHONE opened' "$tmp/sam.log")" = 1 ] && echo 1 || echo 0)"
ok "Alex hears Sam, at Sam's pitch, and his own microphone was never opened for that" "$([ $alex = 0 ] && echo 1 || echo 0)"
ok "it is closed as soon as Alex has left"                                      "$(before 'MICROPHONE closed' 'mark end')"
python3 - "$tmp" <<'E' && r=1 || r=0
import array, re, sys
tmp = sys.argv[1]; log = open(tmp + "/sam.log", errors="replace").read(); mark = {k: int(v) for k, v in re.findall(r"played at (\w+): (\d+)", log)}
def piece(a, b):                                            # both ears of that part, one after the other -> one channel at 12 kHz
    f = open(tmp + "/ears.raw", "rb"); f.seek(a // 8 * 8); x = array.array("f", f.read((b - a) // 8 * 8)); return [sum(x[i:i + 8]) / 8 for i in range(0, len(x) - 8, 8)]
def loud(x): return (sum(v * v for v in x) / max(1, len(x))) ** .5
def pitch(x):
    r = []
    for s in range(0, len(x) - 700, 1500):
        w = x[s:s + 700]
        if loud(w) < .02: continue
        best = max(((sum(w[i] * w[i + l] for i in range(500)) / (1e-9 + (sum(v * v for v in w[:500]) * sum(v * v for v in w[l:500 + l])) ** .5), -l) for l in range(40, 171)))
        if best[0] > .6: r.append(12000 / -best[1])
    r.sort(); return r[len(r) // 2] if r else 0
quiet, talk = piece(mark["before"] - 48000 * 8 * 2, mark["before"]), piece(mark["alex_talks"], mark["alex_has_talked"]); p = pitch(talk)
print("      Sam's loudspeakers: %.4f before anybody talked, %.4f while Alex talks, at %.0f Hz (he speaks at 132 to 150)" % (loud(quiet), loud(talk), p)); sys.exit(0 if loud(talk) > .03 and loud(talk) > loud(quiet) * 5 and 128 < p < 160 else 1)
E
ok "Sam's loudspeakers play Alex, at Alex's pitch"                              "$r"
big=$(find "$tmp/sam" "$tmp/alex" -type f -size +200k ! -path '*/cache/*' ! -name '*driver*' ! -path '*mesa*' ! -path '*shader*' | head); ok "nothing of it is left on the disk"                                     "$([ -z "$big" ] && echo 1 || { echo "$big" >&2; echo 0; })"
ok "the log does not know the microphone"                                       "$(grep -v '^\[test\]' "$tmp/sam.log" | grep -qiE 'microphone|DISKAUDIO|recording' && echo 0 || echo 1)"
[ $bad = 0 ] && echo "all good" || for f in sam alex; do echo "---- $f"; grep -v "event\|pipeline" "$tmp/$f.log" 2>/dev/null | tail -60 | cut -c1-220; done
exit $bad
