#!/usr/bin/env bash
# Shares the one 12 GB graphics card, and the memory, between builders.
#   tools/gpu.sh light <cmd...>   renders, bakes, game screenshots, tests: up to 6 at once, also while a generator runs
#   tools/gpu.sh heavy <cmd...>   SDXL / TripoSG generation: one generator at a time
#   tools/gpu.sh alone <cmd...>   measuring frame times: waits for everybody, then has the card to itself (keep it under 2 minutes)
# Locks are released when the command exits. Every start first waits until enough graphics memory and memory are free.
# A run that uses no computing time at all for two minutes hangs, and everybody would wait for it. It is ended; its error output and gpulock/hung.log say so.
mode="$1"; shift || true
case "$mode" in light|heavy|alone) ;; *) echo "usage: gpu.sh light|heavy|alone cmd..." >&2; exit 2;; esac
d=${GPU_LOCKS:-/tmp/claude-1000/s/034586833926/scratchpad/gpulock}; mkdir -p "$d"
vfree() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1; }
# The person who owns this computer plays the installed game (~/Games/BlackFriday, on the real desktop): the card is theirs, nothing new starts until they stop.
# build/scratch/card_is_theirs: the lead keeps the card free because an evening of play is about to begin.
theirs="$(cd "$(dirname "$0")/.." && pwd)/build/scratch/card_is_theirs"
playing() { [ -e "$theirs" ] && return 0; local p me; me=$(id -u); for p in $(pgrep -u "$me" -x blackfriday); do case "$(readlink "/proc/$p/exe" 2>/dev/null)" in "$(getent passwd "$me" | cut -d: -f6)"/Games/*) tr '\0' '\n' <"/proc/$p/environ" 2>/dev/null | grep -qx "XDG_RUNTIME_DIR=/run/user/$me" && return 0;; esac; done; return 1; }
aside() { playing || return 0; echo "gpu.sh: somebody is playing Black Friday on this computer right now or is about to, so the graphics card is theirs and this run waits. Draw with the processor meanwhile: tools/soft.sh <program> ..." >&2; while playing; do sleep 3; done; }
# Wait for free memory (GB) and free graphics memory (MB) before starting, but never longer than the given seconds.
room() { local t=0; while [ $t -lt "$3" ]; do [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge "$1" ] && [ "$(vfree || echo 99999)" -ge "$2" ] && return; sleep 1; t=$((t+1)); done; }
# One start at a time; the next one waits 3 s, so that this one's graphics memory is already counted.
start() { exec 6>"$d/start"; flock -x 6; room "$1" "$2" "$3"; sleep 3 7>&- 9>&- >/dev/null 2>&1 & exec 6>&-; }
# A process and everything it started; when it began; the computing time of all of them so far.
family() { ps -e -o pid=,ppid= | awk -v r="$1" '{p[$1]=$2} END{for(i in p){q=i; while(q>1&&q!=r) q=p[q]; if(q==r) print i}}'; }
born() { sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | awk '{print $20}'; }
used() { local i; for i in $(family "$1"); do sed 's/.*) //' "/proc/$i/stat" 2>/dev/null; done | awk '{s+=$12+$13+$14+$15} END{print s+0}'; }
# Runs beside the command, which keeps this script's process number ($1). It holds neither a lock nor an output of the command.
guard() {
  local limit=${GPU_HANG_S:-120} still=0 last="" now b m k i; local step=$((limit/12+1)); b=$(born "$1")
  while sleep $step; do
    [ -n "$b" ] && [ "$(born "$1")" = "$b" ] || return
    now=$(used "$1"); if [ "$now" = "$last" ]; then still=$((still+step)); else still=0; last=$now; fi
    [ $still -ge "$limit" ] || continue
    m="gpu.sh: no computing time at all for $still s, so this run hangs. It was ended to free the graphics card: $(tr '\0' ' ' <"/proc/$1/cmdline" | cut -c1-500)"
    echo "$m" >"/proc/$1/fd/2"; echo "$(date '+%F %T') $m" >>"$d/hung.log"
    k=$(family "$1"); kill -TERM $k; sleep 3; for i in $k; do [ -d "/proc/$i" ] && kill -KILL "$i"; done; return
  done
}
run() { ( exec 6>&- 7>&- 8>&- 9>&- 11>&- 12>&- 13>&- 14>&- 15>&- 16>&- </dev/null >/dev/null 2>&1; guard $$ & ); exec "$@"; }
aside
[ -n "${ROOM_HELD:-}" ] || exec "$(cd "$(dirname "$0")" && pwd)/room.sh" "$([ "$mode" = heavy ] && echo 7 || echo 3)" "$(cd "$(dirname "$0")" && pwd)/gpu.sh" "$mode" "$@"      # first its share of the memory, then the card
if [ "$mode" != light ]; then
  exec 8>"$d/gate" 9>"$d/main"; flock -x 8; flock -x 9; flock -u 8; exec 8>&-
  if [ "$mode" = alone ]; then for i in 1 2 3 4 5 6; do eval "exec 1$i>\"$d/slot$i\""; flock -x "1$i"; done; aside; run "$@"; fi
  start 11 7600 600; run "$@"
fi
while :; do for i in 1 2 3 4 5 6; do exec 7>"$d/slot$i"; if flock -n 7; then aside; start 6 2600 240; run "$@"; fi; done; sleep 0.3; done
