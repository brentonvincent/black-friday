#!/usr/bin/env bash
# Bakes the light of a level with ray tracing: data/map/<map>.bflight. Run it after every change of the map, of its lamps or of the meshes that stand in it.
#   tools/bake.sh                 full quality; takes seconds on an RTX 3060, the log says how long
#   tools/bake.sh --preview       a noisy one, for trying out lamps
#   tools/bake.sh --check         only says whether the light still fits (exit code 1 = bake again)
#   tools/bake.sh --if-needed     bakes only when --check says so (tools/package.sh does this)
# More options go to the program: --samples n, --bounces n, --validation. Another level: MAP=name. Another program: BF_BIN=path (default: the newest one in build/ that can bake).
# Never part of the bake: doors, movable carts, anything that can break or walk. They get their light from the probes, and the world behind them is lit as if they were open or gone. Only steel doors, which are
# shut nearly all the time, are stood in for by a plate, so that the lamp over the door does not shine into the store.
set -uo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"; map="${MAP:-store}"; m="$root/data/map/$map.bfmap"; l="$root/data/map/$map.bflight"; mode=bake; more=()
for a in "$@"; do case "$a" in --check) mode=check;; --if-needed) mode=needed;; -h|--help) sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 0;; *) more+=("$a");; esac; done
fits() {                                                    # prints why not
    [ -f "$m" ] || { echo "there is no level $m"; return 1; }; [ -f "$l" ] || { echo "there is no baked light yet"; return 1; }
    python3 - "$m" "$l" "$root/data/mesh" <<'PY' || return 1
import os, struct, sys
h = 14695981039346656037; m = open(sys.argv[1], "rb").read()
for b in m: h = (h ^ b) * 1099511628211 & 0xFFFFFFFFFFFFFFFF          # map_file_hash() in src/asset/formats.h
if struct.unpack_from("<Q", open(sys.argv[2], "rb").read(60), 52)[0] != h: print("the light is older than the map"); sys.exit(1)
names = [m[48 + 48 * i:96 + 48 * i].split(b"\0")[0].decode() for i in range(struct.unpack_from("<I", m, 20)[0])]      # MapHeader, MapMeshName: only what stands in the map, no outfits, guns or hands
files = {n: os.path.join(sys.argv[3], n + ".bfm") for n in names}; born = os.path.getmtime(sys.argv[2]); new = [n for n, f in files.items() if os.path.isfile(f) and os.path.getmtime(f) > born]
if new: print(f"{len(new)} of its meshes are newer than the light: {', '.join(new[:4])}{' ...' if len(new) > 4 else ''}"); sys.exit(1)
PY
}
if [ $mode != bake ]; then why=$(fits) && { echo "bake: the light of $map fits"; exit 0; }; echo "bake: $why"; [ $mode = check ] && exit 1; fi
bin="${BF_BIN:-}"; if [ -z "$bin" ]; then while IFS= read -r f; do grep -qa "bake_gather.comp" "$f" && { bin="$f"; break; }; done < <(ls -t "$root"/build/*/blackfriday 2>/dev/null); fi
[ -x "$bin" ] || { echo "bake: no program in build/ can bake, build it first" >&2; exit 1; }
log=$(mktemp); trap 'rm -f "$log"' EXIT; echo "bake: $map with ${bin#"$root"/}"
for try in 1 2 3; do
    "$root/tools/gpu.sh" light "$bin" --data "$root/data" --bake "$map" ${more[@]+"${more[@]}"} > "$log" 2>&1; r=$?; grep -E "baking|^\[[^]]*\] info    |ERROR|bflight|validation" "$log" | sed 's/^\[[^]]*\] //; s/^info  //'; [ $r = 0 ] || { echo "bake: failed" >&2; exit $r; }
    why=$(fits) && exit 0; echo "bake: $why, once more"      # somebody saved a new map or mesh in the meantime
done
echo "bake: the level keeps changing, run it again later" >&2; exit 1
