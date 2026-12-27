#!/bin/bash
# Turns a test script into a short film: tools/film.sh <script.txt> <film.mp4> [program]   (script commands: tests/scripts/README.md; write FILM where the folder belongs: "film FILM 20")
set -e; cd "$(dirname "$0")/.."; script="$1"; out="$2"; game="${3:-build/release/blackfriday}"; [ -n "$out" ] || { sed -n 2p "$0"; exit 1; }
dir="$(mktemp -d "${TMPDIR:-/tmp}/bf_film.XXXXXX")"; mkdir "$dir/f"; sed "s#FILM#$dir/f#g" "$script" > "$dir/s.txt"; fps="$(awk '$1 == "film" && $2 != "off" { print ($3 ? $3 : 20); exit }' "$dir/s.txt")"
tools/gpu.sh light "$game" --script "$dir/s.txt" > "$dir/log" 2>&1 || { tail -5 "$dir/log"; exit 1; }
grep -E "failed|film" "$dir/log" | tail -2; mkdir -p "$(dirname "$out")"
ffmpeg -v error -y -framerate "${fps:-20}" -i "$dir/f/f%05d.png" -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -movflags +faststart "$out" < /dev/null; ls -la "$out"; echo "pictures: $dir/f"
