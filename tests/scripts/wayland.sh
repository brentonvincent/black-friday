#!/usr/bin/env bash
# Plays the real game in a real window on the real graphics card, on a second desktop that nobody sees: sway draws it into memory ("headless"), with its own folder for sockets,
# so nothing of it reaches the desktop of this computer. Keyboard and mouse are wayland/hand.c, pictures come from grim. No sound device is opened.
#   tools/gpu.sh light tests/scripts/wayland.sh <program> <steps.txt> <folder for the pictures> [game options]
# Steps, one per line: everything wayland/hand.c knows (key, hold, down, up, move, at, click, mouse, mdown, mup, wheel, wait) and
#   pad plug [name] | pull | press a [seconds] | hold rt | release rt | left x y | right x y  (a virtual controller inside of the game, wayland/pad.c: the whole way from SDL on. No real controller is ever opened)
#   shot name  (a picture of the whole screen)   film name ... film off  (what is on it until then, also while the game starts again, 15 pictures a second)   say some text   expect some text  (a line of the game's log, waits up to 5 s; every line counts once, in order)
# DESKTOP=hyprland puts the desktop of Omarchy in between: Hyprland with Omarchy's own look and window settings, as the one window of the invisible screen.
# KEEP_HOME=folder: the home folder of the player, for several starts of the game one after the other (otherwise a new, empty one). EXPECT=5: how many seconds "expect" waits.
# The game stays in the home network (--net internet=off). SCREEN=1920x1080 HZ=60Hz say what the invisible monitor is like.
set -u; : "${SCREEN:=1920x1080}" "${HZ:=60Hz}"; here="$(cd "$(dirname "$0")" && pwd)"; exe="$(readlink -f "${1:?program}")"; steps="$(readlink -f "${2:?steps}")"; out="$(readlink -m "${3:?folder}")"; shift 3; mkdir -p "$out"
for p in sway grim wayland-scanner cc; do command -v $p > /dev/null || { echo "wayland: $p is not installed"; exit 3; }; done
tmp=$(mktemp -d /tmp/bfwl.XXXXXX); chmod 700 "$tmp"; sway_pid=""; hypr_pid=""; game_pid=""; film_pid=""
film_off() { [ -n "$film_pid" ] || return 0; rm -f "$tmp/filming"; wait "$film_pid" 2> /dev/null; film_pid=""; }
finish() { film_off; [ -n "$game_pid" ] && kill "$game_pid" 2> /dev/null; [ -n "${HAND_PID:-}" ] && kill "$HAND_PID" 2> /dev/null; [ -n "$hypr_pid" ] && kill "$hypr_pid" 2> /dev/null && sleep .3; [ -n "$sway_pid" ] && kill "$sway_pid" 2> /dev/null; wait 2> /dev/null; rm -rf "$tmp"; }; trap finish EXIT
for f in pointer keyboard; do wayland-scanner client-header "$here/wayland/virtual-$f.xml" "$tmp/virtual-$f.h" && wayland-scanner private-code "$here/wayland/virtual-$f.xml" "$tmp/v$f.c" || exit 1; done
cc -O1 -I"$tmp" -o "$tmp/hand" "$here/wayland/hand.c" "$tmp/vpointer.c" "$tmp/vkeyboard.c" $(pkg-config --cflags --libs wayland-client xkbcommon) -lm || exit 1
# A desktop of its own: no display, no session bus and no socket of the real one are known in here.
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS SWAYSOCK HYPRLAND_INSTANCE_SIGNATURE XDG_SESSION_ID
export XDG_RUNTIME_DIR="$tmp" WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=gles2 HOME="${KEEP_HOME:-$tmp/home}"; export XDG_DATA_HOME="$HOME/data" XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache"; mkdir -p "$XDG_DATA_HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
printf 'xwayland disable\noutput HEADLESS-1 mode --custom %s@%s position 0 0\ndefault_border none\nfocus_follows_mouse no\nfor_window [app_id=".*"] inhibit_idle none\n' "$SCREEN" "$HZ" > "$tmp/config"
# Without new privileges sway stays an ordinary program. Arch lets it run in real time, and Linux ends real-time programs that compute for 200 ms without a pause, as happens on a busy PC.
setpriv --no-new-privs sway --unsupported-gpu -c "$tmp/config" > "$out/desktop.log" 2>&1 & sway_pid=$!
for i in $(seq 1 60); do WAYLAND_DISPLAY=$(cd "$tmp" && ls -d wayland-[0-9] 2> /dev/null | head -1); [ -n "$WAYLAND_DISPLAY" ] && break; sleep .1; done; [ -n "$WAYLAND_DISPLAY" ] || { echo "BAD   the invisible desktop did not start"; tail -5 "$out/desktop.log"; exit 1; }
if [ "${DESKTOP:-sway}" = hyprland ]; then
    # Hyprland asks for the real seat first. Here it is sent to a socket that does not exist, so it can only become a window of the invisible screen. Nothing of it knows the real session.
    { echo "hl.monitor({ output = '', mode = '${SCREEN}@${HZ%Hz}', position = '0x0', scale = ${SCALE:-1} })"; echo "dofile('/usr/share/omarchy/default/hypr/looknfeel.lua')"
      echo "hl.config({ input = { follow_mouse = 1 }, ecosystem = { no_update_news = true, no_donation_nag = true } })"; } > "$tmp/hyprland.lua"
    parent=$WAYLAND_DISPLAY
    cc -O1 -shared -fPIC -o "$tmp/nested.so" "$here/wayland/nested.c" $(pkg-config --cflags wayland-client) -ldl || exit 1
    WAYLAND_DISPLAY=$parent LIBSEAT_BACKEND=seatd SEATD_SOCK="$tmp/no-seat" HYPRLAND_NO_SD_VARS=1 HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_RT=1 LD_PRELOAD="$tmp/nested.so" prlimit --core=1:1 -- setpriv --no-new-privs Hyprland -c "$tmp/hyprland.lua" > "$out/hyprland.log" 2>&1 & hypr_pid=$!
    for i in $(seq 1 100); do WAYLAND_DISPLAY=$(cd "$tmp" && ls -d wayland-[0-9] 2> /dev/null | grep -vx "$parent" | head -1); [ -n "$WAYLAND_DISPLAY" ] && break; sleep .1; done; [ -n "$WAYLAND_DISPLAY" ] || { echo "BAD   Hyprland did not start on the invisible screen"; tail -15 "$out/hyprland.log" | cut -c1-200; exit 1; }
    HYPRLAND_INSTANCE_SIGNATURE=$(ls "$tmp/hypr" 2> /dev/null | head -1); export HYPRLAND_INSTANCE_SIGNATURE; sleep 1.5
fi
export WAYLAND_DISPLAY; coproc HAND { exec "$tmp/hand" "${SCREEN%x*}" "${SCREEN#*x}"; }
answer() { local r=""; read -r -t "${1:-60}" r <&"${HAND[0]}"; [ "$r" = ok ]; }; answer 5 || { echo "BAD   no keyboard and mouse"; exit 1; }
# The controllers of this computer stay untouched: SDL only knows the one with these numbers, and that one exists only inside of the game.
export SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT=${PAD_ONLY:-0x045e/0x028e} SDL_JOYSTICK_HIDAPI=0 BF_PAD="$tmp/pad"; : > "$BF_PAD"; preload=""
if grep -q '^[[:space:]]*pad ' "$steps"; then cc -O1 -shared -fPIC -Wall -o "$tmp/pad.so" "$here/wayland/pad.c" $(pkg-config --cflags sdl3) -ldl || exit 1; preload="$tmp/pad.so"; fi
LD_PRELOAD="$preload" SDL_VIDEO_DRIVER=wayland SDL_AUDIO_DRIVER=dummy "$exe" --net internet=off "$@" > "$out/game.log" 2>&1 & game_pid=$!
up() { kill -0 "$game_pid" 2> /dev/null; }
for i in $(seq 1 400); do grep -q "sound device opened" "$out/game.log" && break; up || break; sleep .1; done; up || { echo "BAD   the game ended while loading"; tail -20 "$out/game.log"; exit 1; }
echo "ok    the game is on the screen after $(awk "BEGIN{print $i / 10}") s"
bad=0; line=0; while read -r step; do
    set -- $step; case "${1:-}" in ''|\#*) continue ;; esac; up || { echo "BAD   the game is gone before: $step"; bad=1; break; }
    case "$1" in
        shot) grim "$out/$2.png" || bad=1 ;;
        pad) echo "${step#pad }" >> "$BF_PAD"; sleep .05 ;;
        film) film_off; if [ "$2" != off ]; then touch "$tmp/filming"
                ( while [ -e "$tmp/filming" ]; do grim -t ppm - || break; done | ffmpeg -loglevel error -y -use_wallclock_as_timestamps 1 -f image2pipe -c:v ppm -i - -vf "fps=15,scale=1280:-2:flags=area" -c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p -movflags +faststart "$out/$2.mp4" ) & film_pid=$!; fi ;;  say) echo "      ${step#say }" ;;
        expect) what="${step#expect }"; k=""; for i in $(seq 1 $((${EXPECT:-5} * 10))); do k=$(awk -v from=$line -v what="$what" 'NR > from && index($0, what) {print NR; exit}' "$out/game.log"); [ -n "$k" ] && break; sleep .1; done
            if [ -n "$k" ]; then line=$k; echo "ok    $what"; else echo "BAD   the log never says: $what"; bad=1; fi ;;
        *) echo "$step" >&"${HAND[1]}"; answer || { echo "BAD   $step"; bad=1; } ;;
    esac
done < "$steps"
if up; then kill -TERM "$game_pid"; for i in $(seq 1 50); do up || break; sleep .1; done; fi; up && { echo "BAD   the game does not end when asked to"; bad=1; }
wait "$game_pid"; code=$?; game_pid=""; [ $code = 0 ] || { echo "BAD   the game ended with code $code"; bad=1; }
[ $bad = 0 ] && echo "all good" || { echo "---- the last lines of the game's log"; tail -25 "$out/game.log" | cut -c1-220; }; exit $bad
