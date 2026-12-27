#!/bin/bash
# All steps of the players' clothes: draw, low mesh, frames, bake, cook. Run from the project folder. garments.sh [draw] [low] [bake] [cook]   (default: all)
set -e
cd "$(dirname "$0")/../../.."; PY="$HOME/gen3d/.venv/bin/python -B"; K=art/characters/gear_p_kit; T=build/cache/gear_p/cloth; mkdir -p $T; W="${*:-draw low bake cook}"
for w in $W; do case $w in
  uv) nice blender -b --factory-startup -P $K/uv.py -- garments jacket vestw vesth 2>&1 | grep -E "islands|texel|used";;
  draw) nice $PY $K/garments.py draw;;
  low) nice $PY $K/garments.py low; nice blender -b --factory-startup -P $K/uv.py -- frames $T/low_in.npz $T/low_fr.npz 2>&1 | grep -iE "error|traceback" || true;;
  bake) nice $PY $K/garments.py bake;;
  cook) nice build/tools/bfcook art/out/tex data/tex gp_cloth --jobs 4;;
esac; done
