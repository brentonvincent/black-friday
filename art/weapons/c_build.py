"""Builds the third artist's things (two launchers, their rockets, the walkie-talkie) with the shared toolkit. Same arguments as b_build.py:
    python3 art/weapons/c_build.py c_bazooka [geo clay bake paint shots icon] [--only a,b] [--views hip,aim,left] [--suffix _x] [--env studio] [--fast] [--cpu]
Work files: build/scratch/weapons_c/work. Pictures: art/out/preview/weapons_c. Painting is done by c_paint.py (b_paint.py plus own stickers and materials)."""
import os, subprocess, sys
os.environ["BF_ROLE"] = "weapons_c"
import common as c


def paint(n, W, cpu):
    """Painting needs about 4 GB of graphics memory for a 2048 set. When the card is busy, or somebody plays, the processor does it."""
    try: free = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
    except Exception: free = 0
    for on_cpu in ([True] if cpu or free < 4600 else [False, True]):
        r = subprocess.run([*([] if on_cpu else [os.path.join(c.ROOT, "tools", "gpu.sh"), "light"]), "nice", "-n", "15", c.VENV, os.path.join(c.HERE, "c_paint.py"), n, W, *(["--cpu"] if on_cpu else [])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); print("\n".join(l for l in r.stdout.splitlines() if l.startswith("[paint]") or (r.returncode and "memory" not in r.stdout)), flush=True)
        if r.returncode == 0: return
    print(r.stdout[-3000:]); sys.exit(1)


def main():
    a = sys.argv[1:]; script = a[0].replace(".py", ""); rest = a[1:]; st = []
    while rest and not rest[0].startswith("--"): st.append(rest.pop(0))
    st = st or ["geo", "bake", "paint", "shots", "icon"]; only = rest[rest.index("--only") + 1].split(",") if "--only" in rest else None; W = c.work_dir(script + ".py")
    names = only or [l.split('Gun("')[1].split('"')[0] for l in open(os.path.join(c.HERE, script + ".py")) if 'Gun("' in l and not l.strip().startswith("#")]
    def shared(s, arg=rest):
        r = subprocess.run(["nice", "-n", "15", sys.executable, os.path.join(c.HERE, "common.py"), script, *s, *arg]); r.returncode and sys.exit(r.returncode)
    group = []; guns = [n for n in names if n.startswith("wpn_")]; k = rest.index("--only") if "--only" in rest else len(rest)
    for s in st:
        if s not in ("paint", "icon"): group.append(s); continue
        if group: shared(group); group = []
        if s == "icon": guns and shared(["icon"], [*rest[:k], *rest[k + 2:], "--only", ",".join(guns)])
        else: [paint(n, W, "--cpu" in rest) for n in names]
    if group: shared(group)


if __name__ == "__main__": main()
