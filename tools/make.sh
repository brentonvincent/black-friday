#!/usr/bin/env bash
# Builds with ninja so that the person who sits at this PC does not feel it.
#   tools/make.sh build/<role> blackfriday test_ui ...
# A build takes 3 GB of the memory all work shares (tools/room.sh), and 4 threads that only get computing time nobody else wants. When the budget is full, it waits its turn.
# What somebody else has compiled already is taken over (tools/cc_cache.py), so a build of the whole tree is often done in half a minute.
[ $# -gt 0 ] && [ -d "$1" ] || { echo "usage: make.sh build/<role> target..." >&2; exit 2; }
root="$(cd "$(dirname "$0")/.." && pwd)"; dir="$1"; shift
exec "$root/tools/room.sh" 3 chrt --idle 0 nice -n 19 ninja -j4 -k 0 -C "$dir" "$@"
