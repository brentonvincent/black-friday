#!/usr/bin/env python3
"""A map that a guest does not have, on its way from the host: everything that can go wrong, played with real programs in a network of their own. Nothing leaves this PC, no window, no sound.

  tools/test_maps.py build/<role>                     all scenes tests/scripts/two/pack*.txt (2 minutes)
  tools/test_maps.py build/<role> pack_cut --log      only this one, with everything the copies say
  tools/test_maps.py build/<role> twenty              the real game with its pictures goes from the store to the next map and back, twenty times in one program: main memory and graphics memory have to stay level (1 minute, graphics card)
  tools/test_maps.py build/<role> --game dist/BlackFriday       the last look before a version is handed out: the finished game itself, with its real map. The question, a line that breaks, a match that has begun already, with pictures (shots/two/pack_look)

build/<role>/blackfriday has to be up to date. Out of it come finished games of the same version (tools/test_game.py): 'whole' has the pack of the floating base in maps/ (24 MB, most of it noise), 'bare' has not, 'other' comes from another
packaging, so its map has another check sum. They lie in build/<role>/maps. In a scene: folders: Sam whole, Alex bare."""
import argparse, glob, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/tools"); import two, test_game      # noqa: E401
MB = 24
def games(build):                                           # -> {"whole": folder, "bare": folder, "other": folder}
    program = build + "/blackfriday"; at = {n: "%s/maps/%s" % (build, n) for n in ("whole", "bare", "other")}; stamp = build + "/maps/made"; os.makedirs(build + "/maps", exist_ok=True)
    if not os.access(program, os.X_OK): sys.exit("no program at %s: build it first (tools/make.sh %s blackfriday)" % (program, build))
    of = [program, ROOT + "/tools/test_game.py", ROOT + "/tools/bfpack.py", os.path.abspath(__file__)] + glob.glob(ROOT + "/data/map/*")
    if os.path.exists(stamp) and all(os.path.getmtime(stamp) > os.path.getmtime(f) for f in of): return at
    test_game.make(program, at["whole"], maps=MB); shutil.rmtree(at["bare"], ignore_errors=True); subprocess.run(["cp", "-a", "--reflink=auto", at["whole"], at["bare"]], check=True); shutil.rmtree(at["bare"] + "/maps")
    test_game.make(program, at["other"], maps=MB + 1); open(stamp, "w").close(); return at
def finished(build, game):                                  # the same out of a game that is ready to be handed out
    whole, bare = os.path.realpath(game), build + "/maps/finished"; shutil.rmtree(bare, ignore_errors=True); os.makedirs(build + "/maps", exist_ok=True)
    if not glob.glob(whole + "/maps/*.pak"): sys.exit("%s has no map beside the store" % game)
    subprocess.run(["cp", "-a", "--reflink=auto", whole, bare], check=True); shutil.rmtree(bare + "/maps"); return {"whole": whole, "bare": bare}
def scene(build, at, name, more):
    path = name if os.path.exists(name) else "%s/%s.txt" % (two.SCENES, name); s = two.Scene(path); folders = s.folders or {"Sam": "whole", "Alex": "bare"}
    r = subprocess.run([ROOT + "/tools/two.sh", build + "/blackfriday", path] + [x for n, v in folders.items() for x in ("--own", "%s=%s" % (n, at[v]))] + ["--limit", "400"] + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); return r.returncode == 0, r.stdout
def twenty(build, times, maps=("carrier", "store")):
    out = build + "/maps/twenty"; os.makedirs(out, exist_ok=True); text = "load store 1\nwait .5\n" + "".join("set map %s\nassert map == %s\nstart\ngod\nwave 1\nbot fight\nwait 2\nprint map heap_mb ram_mb vram_mb\n" % (m, m) for _ in range(times) for m in maps) + "shot %s/last.png\n" % out; open(out + "/script.txt", "w").write(text)
    r = subprocess.run([ROOT + "/tools/gpu.sh", "light", build + "/blackfriday", "--headless", "--script", out + "/script.txt", "--data", ROOT + "/data", "--size", "1280x720"], env=dict(os.environ, XDG_DATA_HOME=out), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); open(out + "/log.txt", "w").write(r.stdout)
    seen = {m: [tuple(map(float, q)) for q in re.findall(r"map=%s\s+heap_mb=([\d.]+)\s+ram_mb=([\d.]+)\s+vram_mb=([\d.]+)" % m, r.stdout)] for m in maps}; good = r.returncode == 0 and all(len(v) == times for v in seen.values()); say = []; mean = lambda v, k: sum(x[k] for x in v) / len(v)
    for m, v in seen.items():
        if len(v) < 9: continue
        n = len(v) // 3; more = [mean(v[-n:], k) - mean(v[n:2 * n], k) for k in range(3)]; ok = more[0] < 1 and more[1] < 60 and more[2] < 20; good &= ok      # the last third against the one before it. In use has to stay the same; what the system counts goes up and down by 40 MB, because the threads that load leave gaps
        say.append("      %-8s in use %.1f MB the second time, %.1f the last time (%+.2f from the second third of them to the last); main memory as the system counts it %.0f and %.0f MB (%+.0f), graphics memory %.0f and %.0f MB (%+.0f)%s" % (m, v[1][0], v[-1][0], more[0], v[1][1], v[-1][1], more[1], v[1][2], v[-1][2], more[2], "" if ok else "  <- not level"))
    took = [float(x) for x in re.findall(r"map \w+ ready in ([\d.]+) s", r.stdout)]; say.append("      %d changes, %.1f s each on average, %.1f s at most" % (len(took), sum(took) / max(1, len(took)), max(took or [0])))
    if not good: say.append("      what the game said: " + os.path.relpath(out + "/log.txt", ROOT))
    return good, "%s twenty         %d times to the next map and back in one program, with two seconds of a fight each time\n" % ("ok   " if good else "FAIL ", times) + "\n".join(say) + "\n"
def main():
    ap = argparse.ArgumentParser(prog="tools/test_maps.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("build"); ap.add_argument("what", nargs="*"); ap.add_argument("--log", action="store_true"); ap.add_argument("--keep", action="store_true"); ap.add_argument("--times", type=int, default=20); ap.add_argument("--game", metavar="FOLDER"); a = ap.parse_args()
    build = os.path.abspath(a.build)
    if a.what == ["twenty"]: good, text = twenty(build, a.times); print(text, end=""); sys.exit(0 if good else 1)
    at = finished(build, a.game) if a.game else games(build); names = a.what or (["pack_look", "pack_cut", "pack_start"] if a.game else [n for n in sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(two.SCENES + "/pack*.txt")) if not two.Scene("%s/%s.txt" % (two.SCENES, n)).pictures]); good = True
    with ThreadPoolExecutor(1 if a.game else 3) as ex:      # every copy of a finished game takes a gigabyte
        for ok, text in ex.map(lambda n: scene(build, at, n, ["--log"] * a.log + ["--keep"] * a.keep), names): print(text, end="", flush=True); good &= ok
    print("everything went well" if good else "something went wrong"); sys.exit(0 if good else 1)
if __name__ == "__main__": main()
