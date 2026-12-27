#!/usr/bin/env bash
# Takes the first picture of the game (src/gfx/boot.cpp) from its own loading screen, once per window shape, and puts it into data/tex. Again whenever the front of the store looks different.
#   tools/boot_picture.sh build/game/blackfriday [folder with the program bfcook]
set -eu; cd "$(dirname "$0")/.."; exe=$(readlink -f "${1:?program}"); cook="${2:-$(dirname "$exe")}/bfcook"; [ -x "$cook" ] || { echo "no bfcook next to the program: build it first (ninja bfcook)"; exit 1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; mkdir -p "$tmp/png" "$tmp/tex"
for s in 16x10:1920x1200 16x9:1920x1080 21x9:2560x1080; do
    printf 'load store 5\nmenu boot\nwait 2.5\nshot %s\n' "$tmp/png/boot_${s%%:*}.png" > "$tmp/s.txt"
    XDG_DATA_HOME="$tmp/home" tools/gpu.sh light timeout 120 "$exe" --script "$tmp/s.txt" --size "${s##*:}" --set preset=high > "$tmp/log.txt" 2>&1 || { tail -5 "$tmp/log.txt"; exit 1; }
done
"$cook" "$tmp/png" "$tmp/tex" --force > "$tmp/log.txt" 2>&1 || { tail -5 "$tmp/log.txt"; exit 1; }
for f in "$tmp"/tex/boot_*.bft; do cp "$f" "data/tex/.$(basename "$f").new"; mv "data/tex/.$(basename "$f").new" "data/tex/$(basename "$f")"; ls -la "data/tex/$(basename "$f")" | awk '{print $9, $5}'; done
mkdir -p build/boot_picture && cp "$tmp"/png/*.png build/boot_picture/
