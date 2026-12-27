#!/usr/bin/env bash
# Makes the effects atlas: paints and simulates what is missing or named, packs, cooks.   art/fx/run.sh [sprite ...] [--size 160]      sheet to look at: python art/fx/sheet.py out.png smoke fire
cd "$(dirname "$0")/../.." || exit 1; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-$HOME/gen3d/.venv/bin/python}; size=160; names=(); sim=()
while [ $# -gt 0 ]; do case "$1" in --size) size=$2; shift 2;; *) names+=("$1"); shift;; esac; done
for n in smoke dust burst trickle haze blood_puff muzzle_a muzzle_b muzzle_c; do if [ ! -f "art/fx/frames/$n.npz" ] || [[ " ${names[*]} " == *" $n "* ]]; then sim+=("$n"); fi; done
[ ${#sim[@]} -eq 0 ] || tools/gpu.sh light "$PY" art/fx/gas.py "${sim[@]}" --size "$size" || exit 1
if [ ! -f art/fx/frames/fire.npz ] || [ ! -f art/fx/frames/blaze.npz ] || [[ " ${names[*]} " == *" fire "* ]]; then tools/gpu.sh light "$PY" art/fx/blaze.py || exit 1; fi      # the fireball, small and large
tools/room.sh 2 "$PY" art/fx/build.py "${names[@]}" || exit 1
cook=build/tools/bfcook; [ -x "$cook" ] || cook=build/fx/bfcook; "$cook" art/out/tex data/tex fx_atlas fx_blaze --jobs 4
