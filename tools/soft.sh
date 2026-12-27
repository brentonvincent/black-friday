#!/usr/bin/env bash
# Draws with the processor instead of the graphics card, for pictures and graphics tests while somebody plays on this PC. Slower, same picture (no frame times: those need tools/gpu.sh alone).
#   tools/soft.sh build/<role>/blackfriday --script x.txt --size 1280x720 --set preset=low
# Such a program takes 4 GB of the memory all work shares (tools/room.sh), and 4 threads that only get computing time nobody else wants. When the budget is full, it waits its turn.
# Give your program its own XDG_DATA_HOME as always. SOFT_THREADS=2..8 changes the threads, SOFT_GB=2 the share of a small test that loads no store.
[ $# -gt 0 ] || { echo "usage: soft.sh command..." >&2; exit 2; }
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json LP_NUM_THREADS="${SOFT_THREADS:-4}"
exec "$(cd "$(dirname "$0")" && pwd)/room.sh" "${SOFT_GB:-4}" chrt --idle 0 nice -n 19 "$@"
