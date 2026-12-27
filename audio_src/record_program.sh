#!/usr/bin/env bash
# Records what the real program plays, from the title screen into a match, without a window and without a sound device: SDL draws into memory ("offscreen") and its "disk" driver
# writes the sound into a file. Takes about two minutes, because the processor has to draw.
#   tools/gpu.sh light audio_src/record_program.sh build/<role>/blackfriday out.wav
#   audio_src/run.sh analyze.py scene out.png out.wav
# KEYS="frame what value;..." says what is pressed when, see tests/scripts/window_shim.c. Scancodes: 44 Space, 40 Enter, 26 W, 21 R, 41 Escape.
# The picture is slow, the sound is not: a frame counts as at most 0.1 s of play, so a match runs in slow motion while its loops and music keep their speed.
set -eu; here="$(cd "$(dirname "$0")" && pwd)"; [ $# = 2 ] && [ -x "$1" ] || { echo "usage: record_program.sh <program> <out.wav>"; exit 1; }
exe="$(readlink -f "$1")"; out="$(readlink -m "$2")"; tmp=$(mktemp -d "${TMPDIR:-/tmp}/bf_record.XXXXXX"); trap 'rm -rf "$tmp"' EXIT; mkdir -p "$tmp/home"
cc -shared -fPIC -O1 -o "$tmp/shim.so" "$here/../tests/scripts/window_shim.c" -ldl
# The program does not even know the display and the sound server of this desktop. SDL uses only the drivers named here and gives up if they are missing.
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS PULSE_SERVER PIPEWIRE_REMOTE
export SDL_VIDEO_DRIVER=offscreen SDL_AUDIO_DRIVER=disk SDL_AUDIO_DISK_OUTPUT_FILE="$tmp/sound.raw" LP_NUM_THREADS="${LP_NUM_THREADS:-6}"
export HOME="$tmp/home" XDG_DATA_HOME="$tmp/home/data" XDG_CACHE_HOME="$tmp/home/cache" XDG_CONFIG_HOME="$tmp/home/config" XDG_RUNTIME_DIR="$tmp/home"
export INJECT="${KEYS:-6 down 44;7 up 44;12 down 40;13 up 40;20 down 26;21 mouse 300;34 up 26;36 down 21;37 up 21;44 down 44;45 up 44;52 down 26;70 up 26;72 down 41;73 up 41;84 down 41;85 up 41;96 quit}"
code=0; LD_PRELOAD="$tmp/shim.so" timeout -s TERM "${T:-240}" "$exe" --windowed --size 640x360 --set preset=low --set scale=0.5 > "$tmp/log" 2>&1 || code=$?
grep -E "sound|match started|goodbye|WARN  no|error" "$tmp/log" | grep -v "SDL disk\|Writing to" || true; [ $code = 0 ] || { echo "the program ended with code $code"; tail -20 "$tmp/log"; }
python3 - "$tmp/sound.raw" "$out" <<'P'
import array, struct, sys
raw = open(sys.argv[1], "rb").read(); a = array.array("f"); a.frombytes(raw[:len(raw) // 8 * 8])
if not a: sys.exit("no sound was written")
bad = sum(1 for v in a if v != v or abs(v) > 1); d = array.array("h", (int(max(-1.0, min(1.0, v if v == v else 0.0)) * 32767) for v in a)).tobytes()
open(sys.argv[2], "wb").write(b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 2, 48000, 192000, 4, 16) + b"data" + struct.pack("<I", len(d)) + d)
print(f"{len(a) / 96000:.1f} s of sound, loudest sample {max(abs(v) for v in a if v == v):.3f}, samples out of range or not a number: {bad}"); sys.exit(bad > 0)
P
exit $code
