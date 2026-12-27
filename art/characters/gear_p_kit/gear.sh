#!/bin/bash
# Builds the gear sheet of the players: gear.sh [low] [bake [quick=1] [names]] [cook] [fit]      default: low bake cook fit
cd "$(dirname "$0")"; PY="$HOME/gen3d/.venv/bin/python -B"; R=../../..; set -e; [ $# = 0 ] && set -- low bake cook fit
while [ $# -gt 0 ]; do case $1 in
low) $PY gear.py low; blender -b --factory-startup -P uv.py -- frames src/gear_low.npz src/gear_frames.npz | grep -v -E "^(Blender|$)" || true; shift;;
bake) shift; A=(); while [ $# -gt 0 ] && [ "$1" != cook ] && [ "$1" != fit ]; do A+=("$1"); shift; done; $PY gear.py bake "${A[@]}";;
cook) (cd $R && build/tools/bfcook art/out/tex data/tex gp_gear --jobs 4); shift;;
fit) $PY gear.py fit; shift;;
*) echo "unknown step $1"; exit 1;; esac; done
