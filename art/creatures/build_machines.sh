#!/usr/bin/env bash
# Rebuilds drone, helicopter and rope from their sources: models, textures, materials. Needs no GPU, about two minutes.   art/creatures/build_machines.sh <work folder> [drone heli rope]
set -e; cd "$(dirname "$0")/../.."; W="$1"; shift; what="${*:-drone heli rope}"; PY=~/gen3d/.venv/bin/python; B="blender -b --factory-startup -P"; mkdir -p "$W"
show() { grep -E "^\[|Error|rror:|line [0-9]" || true; }
for k in $what; do
  case $k in
    drone) $B art/creatures/drone_model.py -- "$W/drone" 2>&1 | show; $PY -B art/creatures/drone_tex.py "$W/drone" 1024; $B art/creatures/drone_export.py -- "$W/drone" 2>&1 | show;;
    heli) $B art/creatures/heli_model.py -- "$W/heli" 2>&1 | show; $PY -B art/creatures/heli_tex.py "$W/heli" 2048; $B art/creatures/heli_export.py -- "$W/heli" 2>&1 | show;;
    rope) $PY -B art/creatures/rope.py tex; $B art/creatures/rope.py -- mesh 2>&1 | show;;
    *) echo "unknown: $k"; exit 1;;
  esac
done
python3 -B art/creatures/set_materials.py
build/tools/bfcook art/out/tex data/tex drone heli rotor_blur rope | tail -1
python3 art/lib/bfcheck.py data/mesh/drone*.bfm data/mesh/heli*.bfm data/mesh/rope.bfm | tail -8
