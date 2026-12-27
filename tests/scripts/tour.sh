#!/usr/bin/env bash
# Is the store as bright, and as dark, as the user wants it? Takes the pictures of tour.txt and judges each with its own rule. About half a minute on the graphics card:
#   tests/scripts/tour.sh [program] [more program options]        for example: tests/scripts/tour.sh build/app/blackfriday --set preset=medium
# Prints only what is wrong and one line at the end. Exit code 1 = something is too dark, too bright, or no picture was taken.
cd "$(dirname "$0")/../.." || exit 2; prog=${1:-build/app/blackfriday}; shift; log=$(mktemp); trap 'rm -f "$log"' EXIT; rm -f shots/tour/{on,off,lamp}_*.png
tools/gpu.sh light "$prog" --size 1920x1080 --script tests/scripts/tour.txt "$@" > "$log" 2>&1 || { grep -E "ERROR|failed|tour.txt" "$log" | tail -5; echo "tour: the program did not get through"; exit 1; }
inside="hero electronics home garden toys auto center apparel grocery checkout entrance pharmacy dock"; list=(); words=""
for c in $inside; do list+=("store" "shots/tour/on_$c.png"); done; for c in lot alley driveway bays front_walk; do list+=("dim" "shots/tour/on_$c.png"); done
for c in $inside; do [ $c = entrance ] || list+=("dark" "shots/tour/off_$c.png"); list+=("lamp" "shots/tour/lamp_$c.png"); done      # the front doors keep the light of the parking lot
out=$(python3 tools/brightness.py "${list[@]}"); bad=$(grep -c "^BAD" <<< "$out"); ok=$(grep -c "^ok" <<< "$out"); grep "^BAD" <<< "$out"; [ -n "$ALL" ] && grep "^ok" <<< "$out"; echo "tour: $ok pictures as wanted, $bad not"; [ "$bad" = 0 ] && [ "$ok" -gt 0 ]
