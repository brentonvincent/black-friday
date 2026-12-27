"""gear_b: builds the gear parts of Riot, Heavy, Handler, Marksman and Juggernaut. One command, plain python:
    python3 art/characters/gear_b/build.py geo [riot heavy ...]      model everything (or only these), lay out the two texture sheets -> src/gb_hard.npz, src/gb_soft.npz
    python3 art/characters/gear_b/build.py bake paint cook           bake occlusion, edges and rounded normals (Cycles), paint, cook to data/tex
    python3 art/characters/gear_b/build.py fits                       all looks (gear_fit.py, they are in gear_b_looks.py), the shield and chr_base_heavy (shield.py)
After every `geo` the texture places are new: run everything, `geo bake paint cook fits`.
The leaves and nets of the Marksman are drawn by leaves.py, the feed chute of the Heavy is fitted by chute.py.
--cpu: do not wait for the graphics card. --tex 1024: small sheets while trying things."""
import importlib, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); VENV = os.path.expanduser("~/gen3d/.venv/bin/python"); GROUPS = ["riot", "heavy", "handler", "juggernaut"]; SHEETS = ["gb_hard", "gb_soft"]


def inside(a):
    sys.path.insert(0, HERE); import kit; want = [g for g in GROUPS if g in a] or [g for g in GROUPS if os.path.exists(f"{HERE}/{g}.py")]; tex = int(a[a.index("--tex") + 1]) if "--tex" in a else 2048
    H, S = kit.Sheet("gb_hard", tex), kit.Sheet("gb_soft", tex)
    for g in want: t = time.time(); H.group = S.group = dict(riot=["riot", "shield"], heavy=["hvy"], handler=["hdl"], juggernaut=["jug"])[g]; importlib.import_module(g).build(H, S); print(f"[kit] modelled {g} in {time.time() - t:.1f} s", flush=True)
    for q in (H, S):
        if q.solids: q.finish(); [kit.bpy.data.objects.remove(o) for o in list(kit.bpy.data.objects)]


def main():
    a = sys.argv[1:]; work = f"{ROOT}/build/scratch/gear_b/work"; os.makedirs(work, exist_ok=True); env = dict(os.environ, BF_ROLE="gear_b", PYTHONDONTWRITEBYTECODE="1", HF_HUB_OFFLINE="1", BF_FAST="1"); cpu = "--cpu" in a; only = [s for s in SHEETS if s in a] or SHEETS
    def run(cmd, what):
        t = time.time(); r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); bad = r.returncode or "Traceback" in r.stdout; print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("[kit]", "[weapons]", "[bake]", "[paint]", "[cook]", "[gear]")) or "rror" in l) if not bad else r.stdout[-3500:]); print(f"--- {what}: {time.time() - t:.0f} s", flush=True)
        if bad: sys.exit(1)
    def room(gb=6):
        """The memory is shared by many builders: Blender starts only when enough is free."""
        t = time.time()
        while int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) < gb * 1048576: time.sleep(2)
        if time.time() - t > 5: print(f"--- waited {time.time() - t:.0f} s for free memory", flush=True)
    gpu = [] if cpu else [f"{ROOT}/tools/gpu.sh", "light"]
    if "geo" in a: room(); run(["blender", "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", *[x for x in a if x != "geo"]], "geo"); run([VENV, f"{HERE}/heal.py"], "texture places of copies")
    ps = []
    for s in only:
        if "bake" in a: room(); run([*gpu, "blender", "-b", f"{work}/{s}.blend", "-P", f"{ROOT}/art/weapons/common_bake.py", "--", "bake", s, work, "gear_b", *(["--cpu", "1"] if cpu else [])], f"bake {s}")
        if "paint" in a: room(4); run([*gpu, VENV, f"{HERE}/paint.py", s, work, *(["--cpu"] if cpu else [])], f"paint {s}")
        if "cook" in a: run(["nice", f"{ROOT}/build/tools/bfcook", "art/out/tex", "data/tex", s, "--jobs", "4"], f"cook {s}")
    if "fits" in a: room(); run(["python3", f"{ROOT}/art/characters/gear_fit.py", "riot", "heavy", "handler", "marksman", "juggernaut"], "fits"); room(); run(["python3", f"{HERE}/shield.py"], "rigid things")


if __name__ == "__main__":
    if "--" in sys.argv and "blender" in " ".join(sys.argv[:2]) + sys.executable: inside(sys.argv[sys.argv.index("--") + 1:])
    else: sys.exit(main())
