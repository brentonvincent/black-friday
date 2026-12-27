#!/bin/sh
# Attack dog from the generated sculpts to the game files.   build_dog.sh <work folder> <sculpt folder> [first step: sculpt quads skin gear paint export anim]
# Without the generator:   build_dog.sh <work folder> - skin   starts from the finished sculpt kept in art/creatures/dog_src/ (about 6 minutes, no window, no graphics card)
set -e
W=$1; SC=$2; from=${3:-sculpt}; H=$(cd "$(dirname "$0")" && pwd); PY=${PY:-$HOME/gen3d/.venv/bin/python}; B="blender -b --factory-startup -P"
on() { case " sculpt quads skin gear paint export anim " in *" $from "*" $1 "*|*" $1 "*) [ "$from" = "$1" ] && go=1; [ -n "$go" ];; esac; }
go=
mkdir -p "$W"; if [ "$from" != sculpt ] && [ ! -f "$W/dog_high.npz" ]; then $PY -B $H/dog_src.py unpack $W; fi
if on sculpt; then $PY -B $H/dog_sculpt.py all $W $SC; fi
if on quads; then $PY -B $H/dog_retopo.py prep $W; $B $H/dog_quads.py -- $W 1900 1,2,3,4,5,6,7,8,9,10,11,12 | grep -E "\[quads\]|Error"; $PY -B $H/dog_retopo.py finish $W; fi
if on skin; then $B $H/dog_skin.py -- $W | grep -E "\[skin\]|Error|line"; $PY -B $H/dog_mouth.py $W; fi
if on gear; then $B $H/dog_gear.py -- $W | grep -E "\[|Error|line"; $PY -B $H/dog_cards.py $W; fi
if on paint; then $PY -B $H/dog_paint.py $W ${RES:-2048}; fi
if on export; then $B $H/dog_export.py -- $W | grep -E "\[|Error|line"; fi
if on anim; then python3 -B $H/dog_anim.py; python3 -B $H/set_materials.py; fi
