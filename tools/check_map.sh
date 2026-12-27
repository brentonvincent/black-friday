#!/usr/bin/env bash
# Checks a whole map (docs/briefs/maps_engine.md, section 11):   tools/check_map.sh <map> [build folder = build/app] [parts = 12345]
#   1 the way it is built and the way grid: reach, two ways, cover, looks, entrances, ladders, switches      2 walking it with real bodies, falling and coming back
#   3 words: areas, switches, pictures of the small map, names in the theme                                   4 two players through ten waves, then two real programs with each other
#   5 light: every camera with power and without                                                              6 speed on the graphics card (alone, a minute; not among the parts that run by themselves)
# BF_ROOT=<copy> checks the data and scripts of a copy of the project. Prints a line per point, "FAIL" for what is wrong; ends with 1 when there is one. Everything heavy goes through tools/room.sh and tools/gpu.sh.
here="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"; cd "$here" || exit 2
map=${1:?usage: tools/check_map.sh <map> [build folder] [parts]}; build=${2:-build/app}; parts=${3:-12345}; root=${BF_ROOT:-$here}; export BF_ROOT="$root" PYTHONDONTWRITEBYTECODE=1; bad=0
out=${CHECK_OUT:-build/scratch/check_map}/$map; mkdir -p "$out"; export XDG_DATA_HOME="$here/$out/home" XDG_CONFIG_HOME="$here/$out/home"; game=$build/blackfriday
[ -s "$root/data/map/$map.bfmap" ] || { echo "there is no map called '$map' in $root/data/map"; exit 2; }
quiet() { grep -vE '^\[ *[0-9.]+\] (info|WARN) '; }
run() { local name=$1; shift; [ -x "$build/$name" ] || { echo "  FAIL $name is missing: tools/make.sh $build $name"; bad=1; return; }; tools/room.sh 1 "$build/$name" "$@" 2>"$out/$name.log" | quiet; [ "${PIPESTATUS[0]}" = 0 ] || bad=1; }
has() { [[ $parts == *$1* ]]; }

if has 1; then echo "1. the way it is built"; run test_game_map_check "$map"; fi
if has 2; then echo "2. on foot"; run test_game_map_walk "$map" "${WALK:-600}"; fi
if has 3; then echo "3. words"; python3 - "$root/data" "$map" <<'PY' || bad=1
import json, os, re, sys
data, name = sys.argv[1:]; bad = 0
def say(ok, what, text):
    global bad; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'} {what:22s} {text}")
def read(path):
    if not os.path.exists(path): return None
    return json.loads("\n".join(l for l in open(path, encoding="utf-8").read().splitlines() if not l.lstrip().startswith("//")))
card, theme, mini = (read(f"{data}/map/{name}_{k}.json") for k in ("card", "theme", "minimap"))
if name != "store":
    say(card is not None, "card", "is there" if card else "is missing"); card = card or {}
    sets = card.get("sets") or [card]
    for s in sets:
        areas = s.get("areas", []); room = [a for a in areas if a.get("circuit", 255) != 255]; label = s.get("name") or card.get("name", name)
        say(len(areas) <= 12 and len({a["name"] for a in areas}) == len(areas), "areas", f"{len(areas)} in {label}: " + ", ".join(a["name"] for a in areas))
        long = [a["brief"] for a in areas if len(a.get("brief", "")) > 14]; say(not long, "short names", "fit the display" if not long else "too long: " + ", ".join(long))
        say({a["circuit"] for a in room} == {0, 1, 2, 3} and len(s.get("circuits", [])) == 4, "switches", ", ".join(f"{i + 1} in {c if isinstance(c, str) else c.get('name', c)}" for i, c in enumerate(s.get("circuits", []))))
    hours = card.get("hours", []); waves = [h["wave"] for h in hours]; say(bool(hours) and waves == sorted(waves) and waves[0] <= 1, "hours", f"{len(hours)}, for the waves {', '.join(f'{w:g}' for w in waves)}" + (f", then again from {card['hours_again']}" if card.get("hours_again") else ""))
    say(bool(card.get("name")) and bool(card.get("line")), "name and line", f"{card.get('name')}: {card.get('line')}")
floors = max(1, len(card.get("floors", []))) if card else 1; plans = [f"minimap_{name}_{i}" for i in range(floors)] if floors > 1 else [mini.get("texture", "minimap_store") if mini else "minimap_" + name]
missing = [p for p in plans if not any(os.path.exists(f"{data}/tex/{d}{p}.bft") for d in ("ui/", ""))]; say(mini is not None and not missing, "small map", f"{len(plans)} pictures" if not missing else "missing: " + ", ".join(missing))
say(theme is not None, "theme", (f"{len(theme.get('words', {}))} words, {len(theme.get('sounds', {}))} sounds, {len(theme.get('tips', []))} tips" if theme else "nothing is different from the store") if theme is not None else "is missing")
if theme:
    wrong = [k for k, v in theme.get("words", {}).items() if re.findall(r"%[-+ 0-9.]*[a-zA-Z%]", k) != re.findall(r"%[-+ 0-9.]*[a-zA-Z%]", v)]; say(not wrong, "place holders", "the same in every sentence" if not wrong else "differ: " + "; ".join(wrong))
picture = card.get("picture") if card else None
if picture: say(any(os.path.exists(f"{data}/tex/{d}{picture}.bft") for d in ("", "ui/")), "picture in the menu", picture)
sys.exit(bad > 0)
PY
fi
if has 4; then
    echo "4. play"; for seed in ${SEEDS:-5 6}; do run test_client_map_play "$map" "${WAVES:-10}" "$seed"; done
    scene="$here/tests/scripts/two/$map.txt"; if [ "$map" = store ]; then scene="$here/tests/scripts/two/fight.txt"; fi
    if [ -s "$scene" ]; then if tools/two.sh "$game" "$scene" > "$out/two.log" 2>&1; then echo "  ok   host and guest         $(tail -1 "$out/two.log" | cut -c1-160)"; else echo "  FAIL host and guest         see $out/two.log"; tail -5 "$out/two.log" | cut -c1-200; bad=1; fi; else echo "  FAIL host and guest         there is no scene $scene"; bad=1; fi
fi
cams() { python3 - "$root/data/map/$map.bfmap" <<'PY'
import struct, sys
b = open(sys.argv[1], "rb").read(); out = []; i = b.find(b"camera\0")                    # a marker: 24 bytes kind, 24 bytes name
while i >= 0:
    name = b[i + 24:i + 48].split(b"\0")[0].decode("ascii", "ignore"); i = b.find(b"camera\0", i + 48)
    if name and name not in ("title", "loading") and name not in out: out.append(name)
print(" ".join(out))
PY
}
if has 5; then
    echo "5. light"; far=" outside overview hero lot alley driveway bays front_walk "; list=$(cams); s="$out/light.txt"; mkdir -p "$out/light"; rm -f "$out"/light/*.png
    { echo "load $map 1"; echo start; echo god; echo "set hud off"; echo "set auto_light off"; echo "wave ${DARK_WAVE:-8} prep"; echo "wait 22"; for c in $list; do echo "cam $c"; echo "shot $out/light/on_$c.png"; done
      echo "blackout cut 900"; echo "wait 6"; for c in $list; do echo "cam $c"; echo "shot $out/light/off_$c.png"; done; } > "$s"
    if tools/gpu.sh light "$game" --headless --data "$root/data" --size 960x540 --script "$s" > "$out/light.log" 2>&1; then
        on=(); off=(); for c in $list; do case "$far" in *" $c "*) on+=("$out/light/on_$c.png");; *) on+=("$out/light/on_$c.png"); off+=("$out/light/off_$c.png");; esac; done
        python3 - on "${on[@]}" off "${off[@]}" <<'PY' || bad=1
import subprocess, sys, os
import numpy as np
kind, bad, seen = "on", {"on": [], "off": []}, {"on": [], "off": []}
for a in sys.argv[1:]:
    if a in seen: kind = a; continue
    c = np.frombuffer(subprocess.run(["magick", a, "-resize", "480x270!", "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout, np.uint8).reshape(270, 480, 3).astype(float); v = c @ [.2126, .7152, .0722]
    name = os.path.basename(a)[len(kind) + 1:-4]; mean = v.mean(); glow = np.percentile(c.max(2), 99.5); seen[kind].append((mean, name))
    if kind == "on" and mean < 25: bad[kind].append(f"{name} is too dark ({mean:.0f} of 255)")
    if kind == "off" and mean > 34: bad[kind].append(f"{name} is too bright ({mean:.0f})")
    if kind == "off" and glow < 55: bad[kind].append(f"nothing glows in {name} (brightest {glow:.0f})")
for k, what in (("on", "with power"), ("off", "without power")):
    if not seen[k]: continue
    lo, hi = min(seen[k]), max(seen[k]); print(f"  {'FAIL' if bad[k] else 'ok  '} {what:22s} {len(seen[k])} places, mean {lo[0]:.0f} ({lo[1]}) to {hi[0]:.0f} ({hi[1]}) of 255" + "".join("; " + b for b in bad[k]))
sys.exit(1 if bad["on"] or bad["off"] else 0)
PY
    else echo "  FAIL pictures               see $out/light.log"; grep -iE "error|failed|light.txt" "$out/light.log" | tail -3; bad=1; fi
fi
if has 6; then
    echo "6. speed"; case $map in carrier) places=${PLACES:-start rim trays_east deck_north hangar};; store) places=${PLACES:-hero toys grocery checkout dock};; *) places=${PLACES:-$(cams | tr ' ' '\n' | head -5 | tr '\n' ' ')};; esac; s="$out/speed.txt"
    { echo "load $map 1"; echo start; echo "god ammo"; for p in medium high; do echo "set preset $p"; echo "wave 6"; echo "bot fight"; echo "wait 8"; echo "bot hold"; for c in $places; do echo "cam $c"; echo "print seconds"; echo "shot $out/$p.png"; echo "measure 1.5"; echo "print gpu_ms cpu_ms vram_mb draws tris"; done; done; } | grep -v "^print seconds" > "$s"
    if tools/gpu.sh alone "$game" --headless --data "$root/data" --size 1920x1080 --script "$s" > "$out/speed.log" 2>&1; then python3 - "$out/speed.log" "$places" <<'PY' || bad=1
import re, sys
text = open(sys.argv[1]).read(); places = sys.argv[2].split(); bad = 0
gpu = [float(x) for x in re.findall(r"^gpu: total\s+([0-9.]+)", text, re.M)]; frame = [float(x) for x in re.findall(r"^frame \(whole program\)\s+([0-9.]+)", text, re.M)]; mem = [int(x) for x in re.findall(r"video memory (\d+) MB", text)]
ready = re.search(r"map \S+ ready in ([0-9.]+) s", text); start = re.search(r"graphics ready after ([0-9.]+) s", text); sec = float(ready[1]) + float(start[1]) if ready and start else 99
for k, (name, most) in enumerate((("Medium", 5.0), ("High", 9.0))):
    g = gpu[k * len(places):(k + 1) * len(places)]; ok = len(g) == len(places) and max(g) <= most; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'} {name:22s} " + ", ".join(f"{p} {v:.2f}" for p, v in zip(places, g)) + f" ms at 1920x1080, wanted {most:g}")
ok = bool(mem) and max(mem) < 2048; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'} graphics memory        {max(mem or [0])} MB, wanted below 2048")
ok = sec < 10; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'} loading                {sec:.1f} s, wanted below 10"); sys.exit(bad > 0)
PY
    else echo "  FAIL measuring              see $out/speed.log"; tail -3 "$out/speed.log"; bad=1; fi
    if [ "$map" != store ]; then p=$(python3 - "$root/data" "$map" <<'PY'
import glob, os, sys
data, name = sys.argv[1:]; short = {"carrier": "car"}.get(name, name[:3]); store = {"hatch", "lift", "pickup", "sedan", "suv", "wreck"}
files = {f for g in (f"map/{name}*", f"mesh/{short}_*", f"tex/{short}_*", f"tex/ui/*{name}*") for f in glob.glob(f"{data}/{g}") if os.path.basename(f).split(".")[0].removeprefix(short + "_").split("_")[0] not in store}
print(round(sum(os.path.getsize(f) for f in files) / 1048576))
PY
); if [ "$p" -le 300 ]; then echo "  ok   files                  $p MB, wanted at most 300"; else echo "  FAIL files                  $p MB, wanted at most 300"; bad=1; fi; fi
fi
[ $bad = 0 ] && echo "$map: all good" || echo "$map: something is wrong"; exit $bad
