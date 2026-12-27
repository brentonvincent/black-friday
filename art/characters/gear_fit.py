"""Black Friday - dresses people. One finished person per look: data/mesh/fit_<look>.bfm, its materials and its line in data/outfits.json.

    python3 art/characters/gear_fit.py looter_a riot_a          build these looks (starts Blender by itself, processor only, no window)
    python3 art/characters/gear_fit.py looter                   every look whose name starts with this
    python3 art/characters/gear_fit.py --all | --list
    ... --colors              writes only the lines in data/outfits.json again (girth, scale, tints; a few seconds, nothing is built)
    ... --show [views]        pictures from the game's renderer afterwards: art/out/preview/gear/<role>/<look>_*.png (turn, face, flash, red, run, aim, crouch)

Looks live in gear_a_*.py, gear_b_*.py and gear_p_*.py (dict LOOKS, see gear_common.py). gear_a_first.py holds a plain stand-in for every type; a look of the same name in any other file replaces it.
"""
import glob, importlib, os, subprocess, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); ROLE = {"a": "gear_a", "b": "gear_b", "p": "gear_players"}
SHOTS = {"turn": ["--turn", "4", "--light", "studio", "--size", "480x900", "--fov", "24", "--pitch", "2"], "face": ["--light", "studio", "--size", "900x900", "--yaw", "25", "--pitch", "0"], "flash": ["--light", "flash", "--size", "900x1000", "--yaw", "15"], "red": ["--light", "dark", "--size", "900x1000", "--yaw", "15"],
         "run": ["--anim", "run_f", "--at", "0.2", "--light", "studio", "--turn", "2", "--size", "700x900"], "aim": ["--anim", "aim_rifle", "--light", "studio", "--turn", "2", "--size", "700x900"], "crouch": ["--anim", "crouch_idle", "--light", "studio", "--turn", "2", "--size", "700x900"]}


def modules():
    """All artists' files; one that is broken right now is named and skipped."""
    looks = {}; fs = sorted(glob.glob(f"{HERE}/gear_[abp]_*.py"), key=lambda f: (os.path.basename(f) != "gear_a_first.py", f))
    for f in fs:
        n = os.path.basename(f)[:-3]
        if "LOOKS" not in open(f).read(): continue                                                   # a helper, not a wardrobe
        try: m = importlib.import_module(n)
        except Exception as e: print(f"[gear] {n}.py cannot be used right now: {type(e).__name__}: {e}"); continue
        for k, v in getattr(m, "LOOKS", {}).items(): looks[k] = {**v, "role": n.split("_")[1] if n != "gear_a_first" else {"player": "p"}.get(v["type"], "b" if v["type"] in ("marksman", "riot", "heavy", "handler", "juggernaut") else "a"), "file": n}
    return looks


def inside(args):
    sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
    import gear_common as G, bfexport as bx
    looks = modules()
    if "--list" in args: print("\n".join(f"[gear] {k:16s} {v['type']:12s} {v['file']}.py" for k, v in sorted(looks.items()))); return
    want, none = sorted(looks) if "--all" in args else [], []
    for a in args if not want else ():                                                                # every name for itself: this very look, or all that begin like this
        if a.startswith("--"): continue
        hit = [a] if a in looks else sorted(k for k in looks if k.startswith(a)); want += [k for k in hit if k not in want]; none += [] if hit else [a]
    if none or not want: raise SystemExit(f"no such look: {' '.join(none) or args}. There are: {', '.join(sorted(looks))}")
    bad = []
    for k in want:
        if "--colors" in args: G.outfit_entry(k, looks[k]); print(f"[gear] line of {k} written"); continue
        t = time.time(); bx.reset(); G._surf.clear()
        try: f = G.Fit(k); looks[k]["build"](f); f.export(); G.outfit_entry(k, looks[k]); print(f"[gear] done {k} {looks[k]['role']} {time.time() - t:.1f} s", flush=True)
        except Exception: bad.append(k); print("\n".join("[gear] " + l for l in traceback.format_exc().splitlines()), flush=True)          # one broken look does not stop the others
    if bad: print(f"[gear] FAILED: {', '.join(bad)}", flush=True); sys.stdout.flush(); os._exit(1)


def picture(args):
    """The renderer's viewer. BF_VIEW names another one; if the shared one does not fit its shaders at the moment, the newest private build that has one helps out."""
    q = None
    for v in [os.environ["BF_VIEW"]] if os.environ.get("BF_VIEW") else [f"{ROOT}/build/tools/view", *sorted(glob.glob(f"{ROOT}/build/*/tools/view"), key=os.path.getmtime, reverse=True)]:
        q = subprocess.run([v, *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if q.returncode == 0: break
    return q


def main():
    a = sys.argv[1:]; shots = None
    if "--show" in a: i = a.index("--show"); more = [x for x in a[i + 1:] if x in SHOTS]; shots = more or ["turn"]; a = [x for x in a if x != "--show" and x not in more]
    if not a: print(__doc__); return 2
    t = time.time(); r = subprocess.run(["blender", "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", *a], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}); keep = [l for l in r.stdout.splitlines() if l.startswith("[gear]")]; print("\n".join(keep))
    if "Traceback" in r.stdout or r.returncode: print(r.stdout[r.stdout.find("Traceback"):][-3500:]); return 1
    if shots:
        for l in keep:
            if l.startswith("[gear] done "):
                k, role = l.split()[2:4]; d = f"{ROOT}/art/out/preview/gear/{ROLE[role]}"; os.makedirs(d, exist_ok=True)
                for s in shots: p = f"{d}/{k}_{s}.png"; q = picture(["--mesh", f"fit_{k}", *SHOTS[s], "--out", p]); print(p if q.returncode == 0 else q.stdout[-800:], flush=True)
    print(f"{time.time() - t:.0f} s"); return 0


if __name__ == "__main__":
    if "--" in sys.argv and any("blender" in os.path.basename(x) for x in (sys.argv[0], sys.executable)): inside(sys.argv[sys.argv.index("--") + 1:])
    else: sys.exit(main())
