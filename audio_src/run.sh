#!/usr/bin/env bash
# Runs a script of this folder with the helper environment (numpy, scipy, numba, PIL). Nothing is installed or written there.
#   audio_src/run.sh make.py            build every sound
#   audio_src/run.sh make.py guns ui    build some groups
#   audio_src/run.sh analyze.py ...     look at sounds
here="$(cd "$(dirname "$0")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export NUMBA_CACHE_DIR="${BF_AUDIO_TMP:-${TMPDIR:-/tmp}/bf_audio}/numba"; mkdir -p "$NUMBA_CACHE_DIR"
py="${BF_PYTHON:-$HOME/gen3d/.venv/bin/python}"
script="$1"; shift; exec nice -n 5 "$py" "$here/$script" "$@"
