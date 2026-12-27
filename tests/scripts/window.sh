#!/usr/bin/env bash
# Plays through the real window program: title, main menu, Play Solo, walking and looking, another window in front, pause, a window nobody can see, a new window size, quit.
# No window opens and nothing sounds: SDL draws into memory ("offscreen"), the display of this desktop is not even known to the program. Slow (about a minute), because the
# processor has to draw. Takes the program as argument:   tools/gpu.sh light tests/scripts/window.sh build/<role>/blackfriday
set -u; here="$(cd "$(dirname "$0")" && pwd)"; exe="$(readlink -f "${1:-$here/../../build/app/blackfriday}")"; [ -x "$exe" ] || { echo "window: no program at $exe"; exit 1; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/bf_window.XXXXXX"); trap 'rm -rf "$tmp"' EXIT; cc -shared -fPIC -O1 -o "$tmp/shim.so" "$here/window_shim.c" -ldl || exit 1
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS; export SDL_VIDEO_DRIVER=offscreen SDL_AUDIO_DRIVER=dummy LP_NUM_THREADS=6 HOME="$tmp/home" XDG_DATA_HOME="$tmp/home/data" XDG_CACHE_HOME="$tmp/home/cache" XDG_CONFIG_HOME="$tmp/home/config"; mkdir -p "$HOME"
# scancodes: 44 Space, 40 Enter, 26 W, 41 Escape
export INJECT="6 down 44;7 up 44;12 down 40;13 up 40;20 down 26;21 mouse 300;27 up 26;30 lost;34 gained;38 down 41;39 up 41;44 down 41;45 up 41;47 cover 1;52 cover 0;54 size 800;58 quit"
LD_PRELOAD="$tmp/shim.so" timeout -s TERM "${T:-240}" "$exe" --windowed --size 640x360 --set preset=low --set scale=0.5 > "$tmp/log" 2>&1; code=$?
bad=0; line=0; expect() {                                   # the lines must appear in this order
    local k; k=$(awk -v from="$line" -v what="$2" 'NR > from && index($0, what) {print NR; exit}' "$tmp/log"); if [ -n "$k" ]; then line=$k; echo "ok    $1"; else echo "BAD   $1   (nothing says \"$2\" after line $line)"; bad=1; fi
}
expect "the window opens" "window opened (offscreen"
expect "sound is ready" "sound device opened (dummy)"
expect "Play Solo starts a match" "match started: store"
expect "the mouse belongs to the game" "the game takes the mouse"
expect "another window comes to the front: the mouse is free" "the game gives back the mouse"
expect "Escape goes on, the mouse belongs to the game again" "the game takes the mouse"
expect "Escape pauses, the mouse is free" "the game gives back the mouse"
expect "covered, the game goes on without drawing" "nothing was drawn"
expect "the picture follows a new window size" "window 800x450"
expect "it ends cleanly" "goodbye"
[ $code = 0 ] || { echo "BAD   the program ended with code $code"; bad=1; }
[ $bad = 0 ] && echo "all good" || { echo "---- the last lines of the log"; tail -30 "$tmp/log" | cut -c1-200; }
exit $bad
