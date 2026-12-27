#!/usr/bin/env bash
# Rebuilds the robot dog from its sources: model, skeleton, meshes, clips, textures, materials. Needs no GPU.   art/creatures/build_robodog.sh <work folder> [texture size]
set -e; cd "$(dirname "$0")/../.."; W="$1"; PY=~/gen3d/.venv/bin/python; mkdir -p "$W"
blender -b --factory-startup -P art/creatures/robodog_model.py -- "$W" 2>&1 | grep -E "^\[|Error|rror:|line" || true
blender -b --factory-startup -P art/creatures/robodog_export.py -- "$W" 2>&1 | grep -E "^\[|Error|rror:|line" || true
python3 -B art/creatures/robodog_anim.py
[ "${2:-2048}" = 0 ] || $PY -B art/creatures/robodog_tex.py "$W" "${2:-2048}"
python3 -B art/creatures/set_materials.py
