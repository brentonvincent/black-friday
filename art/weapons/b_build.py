"""Builds the second artist's weapons with the shared toolkit, but paints with b_paint.py. Same arguments as common.py:
    python3 art/weapons/b_build.py b_shotgun [geo clay bake paint shots icon] [--only a,b] [--views hip,aim,left] [--suffix _x] [--env studio] [--fast] ..."""
import os, subprocess, sys
import common as c

COARSE = {"wpn_blaster": 1.8}                                             # guns whose world version is simplified more than usual, see b_world.py

def paint(n, W, cpu):
    """Painting needs about 4 GB of graphics memory for a gun. When a generator holds the card, the processor does it in a minute."""
    try: free = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
    except Exception: free = 0
    for on_cpu in ([True] if cpu or free < 4600 else [False, True]):
        r = subprocess.run([*([] if on_cpu else [os.path.join(c.ROOT, "tools", "gpu.sh"), "light"]), c.VENV, os.path.join(c.HERE, "b_paint.py"), n, W, *(["--cpu"] if on_cpu else [])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); print("\n".join(l for l in r.stdout.splitlines() if l.startswith("[paint]") or (r.returncode and "memory" not in r.stdout)), flush=True)
        if r.returncode == 0: return
    print(r.stdout[-3000:]); sys.exit(1)


def main():
    a = sys.argv[1:]; script = a[0].replace(".py", ""); rest = a[1:]; st = []
    while rest and not rest[0].startswith("--"): st.append(rest.pop(0))
    st = st or ["geo", "bake", "paint", "shots", "icon"]; only = rest[rest.index("--only") + 1].split(",") if "--only" in rest else None; W = c.work_dir(script + ".py")
    names = only or [l.split('Gun("')[1].split('"')[0] for l in open(os.path.join(c.HERE, script + ".py")) if 'Gun("' in l and not l.strip().startswith("#")]
    def shared(s, arg=rest):
        r = subprocess.run([sys.executable, os.path.join(c.HERE, "common.py"), script, *s, *arg]); r.returncode and sys.exit(r.returncode)
        for n in [n for n in names if n in COARSE] if {"geo", "world"} & set(s) else []:
            r = subprocess.run(["blender", "-b", os.path.join(W, n + ".blend"), "-P", os.path.join(c.HERE, "b_world.py"), "--", n, W, str(COARSE[n])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); bad = r.returncode or "Traceback" in r.stdout
            print("\n".join(r.stdout.splitlines()[-40:] if bad else [l for l in r.stdout.splitlines() if l.startswith(("[weapons]", "[bx]"))]), flush=True); bad and sys.exit(1)
    group = []; guns = [n for n in names if n.startswith("wpn_")]; k = rest.index("--only") if "--only" in rest else len(rest)
    for s in st:
        if s not in ("paint", "icon"): group.append(s); continue
        if group: shared(group); group = []
        if s == "icon": guns and shared(["icon"], [*rest[:k], *rest[k + 2:], "--only", ",".join(guns)])      # equipment has no silhouette
        else: [paint(n, W, "--cpu" in rest) for n in names]
    if group: shared(group)

if __name__ == "__main__": main()
