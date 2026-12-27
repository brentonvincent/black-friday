#!/usr/bin/env bash
# The pictures of the plain base person for the user: art/out/preview/characters/base_*.png. The game's own renderer draws them in the real store (base_src/base_beauty.cpp). No window.
#   art/characters/base_beauty.sh <build folder of the game> [names of shots]          e.g.  art/characters/base_beauty.sh build/release front face
# The shots are in base_src/base_beauty.txt. SHOTS=<file> and OUT=<folder> take another list and another place.
# It needs a build folder with finished libraries and shaders and changes nothing in it. 10 s to build, about 5 s per picture.
set -euo pipefail
cd "$(dirname "$0")/../.."; ROOT=$PWD; [ $# -ge 1 ] && [ -f "$1/libbf_client.a" ] && [ -d "$1/shaders" ] || { sed -n '2,5p' "art/characters/base_beauty.sh"; exit 2; }
B=$(realpath "$1"); shift; W=$ROOT/build/char_base/beauty; SHOTS=${SHOTS:-art/characters/base_src/base_beauty.txt}; OUT=${OUT:-art/out/preview/characters}; rm -rf "$W"; mkdir -p "$W/data" "$W/new" "$OUT"
for f in data/*; do [ "$f" = data/outfits.json ] || ln -s "$ROOT/$f" "$W/data/"; done                      # without outfits everybody is the plain person
( cd "$B" && nice c++ -DVK_NO_PROTOTYPES "-DBF_DEV_DATA_DIR=\"$ROOT/data\"" "-I$ROOT/src" "-I$ROOT/third_party/vulkan" -O1 -std=gnu++20 -Wall -Wextra -Wno-missing-field-initializers -fno-math-errno -o "$W/base_beauty" "$ROOT/art/characters/base_src/base_beauty.cpp" \
    libbf_client.a libbf_anim.a libbf_audio.a libbf_ui.a libbf_game.a libbf_phys.a libbf_gfx.a libbf_asset.a -ldl libbf_net.a libbf_platform.a -lSDL3 libbf_core.a )
awk -v names=" $* " '!/^#/ && NF && (names ~ /^ *$/ || index(names, " " $1 " ")) {$1 = "base_" $1; print}' "$SHOTS" > "$W/shots.txt"; [ -s "$W/shots.txt" ] || { echo "no such shot in $SHOTS"; exit 2; }
BF_DATA=$W/data BF_SHADERS=$B/shaders tools/gpu.sh light "$W/base_beauty" "$W/shots.txt" "$W/new" > "$W/log.txt" 2>&1 || { tail -5 "$W/log.txt"; exit 1; }
for f in "$W"/new/*.png; do mv "$f" "$OUT/"; echo "$OUT/$(basename "$f")"; done
