"""Builds the fourth artist's guns (Three for Two, Special Order, Spin Cycle) with the shared toolkit. Same arguments as c_build.py:
    python3 art/weapons/e_build.py e_burst [geo clay bake paint shots icon] [--only a,b] [--views hip,aim,left] [--suffix _x] [--env studio] [--fast] [--cpu]
Starts itself again behind tools/room.sh, so it is always inside the memory budget. Work files: build/scratch/weapons_d/work. Pictures: art/out/preview/weapons_d. Painting is done by e_paint.py."""
import os, subprocess, sys
os.environ["BF_ROLE"] = "weapons_d"
import common as c

COARSE = {"wpn_minigun": 1.6, "wpn_heavymg": 1.7}                                             # 238 and 241 pieces: the one-piece version is simplified more than usual, so that it costs about as much as the other guns
ROOM = os.path.join(c.ROOT, "tools", "room.sh"); GPU = os.path.join(c.ROOT, "tools", "gpu.sh")


def paint(n, W, cpu):
    """Painting needs about 4 GB of graphics memory for a 2048 set. When the card is busy, or somebody plays, the processor does it."""
    try: free = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
    except Exception: free = 0
    for on_cpu in ([True] if cpu or free < 4600 else [False, True]):
        r = subprocess.run([*([] if on_cpu else [GPU, "light"]), "nice", "-n", "15", c.VENV, os.path.join(c.HERE, "e_paint.py"), n, W, *(["--cpu"] if on_cpu else [])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); print("\n".join(l for l in r.stdout.splitlines() if l.startswith("[paint]") or (r.returncode and "memory" not in r.stdout)), flush=True)
        if r.returncode == 0: return
    print(r.stdout[-3000:]); sys.exit(1)


def main():
    a = sys.argv[1:]; script = a[0].replace(".py", ""); rest = a[1:]; st = []
    while rest and not rest[0].startswith("--"): st.append(rest.pop(0))
    st = st or ["geo", "bake", "paint", "shots", "icon"]
    if "ROOM_HELD" not in os.environ: os.execv(ROOM, [ROOM, "5" if "--cpu" in rest and "paint" in st else "3", sys.executable, os.path.abspath(__file__), *a])
    only = rest[rest.index("--only") + 1].split(",") if "--only" in rest else None; W = c.work_dir(script + ".py")
    names = only or [l.split('Gun("')[1].split('"')[0] for l in open(os.path.join(c.HERE, script + ".py")) if 'Gun("' in l and not l.strip().startswith("#")]
    def shared(s):
        r = subprocess.run(["nice", "-n", "15", sys.executable, os.path.join(c.HERE, "common.py"), script, *s, *rest]); r.returncode and sys.exit(r.returncode)
        for n in [n for n in names if n in COARSE] if {"geo", "world"} & set(s) else []:                    # b_world.py: the same export with a larger allowed error
            r = subprocess.run(["nice", "-n", "15", "blender", "-b", os.path.join(W, n + ".blend"), "-P", os.path.join(c.HERE, "b_world.py"), "--", n, W, str(COARSE[n])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); bad = r.returncode or "Traceback" in r.stdout
            print("\n".join(r.stdout.splitlines()[-40:] if bad else [l for l in r.stdout.splitlines() if l.startswith("[weapons]")]), flush=True); bad and sys.exit(1)
    group = []
    for s in st:
        if s != "paint": group.append(s); continue
        if group: shared(group); group = []
        for n in names: paint(n, W, "--cpu" in rest)
    if group: shared(group)


if __name__ == "__main__": main()
