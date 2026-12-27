"""Black Friday - pictures of gear_a's people in the game's own renderer: line-ups in the store, portraits, turntables. No window.
    python3 art/characters/gear_a_show.py [lineup] [dark] [heads] [colors] [turn] [names of looks]        -> art/out/preview/gear/gear_a/*.png   (without words: everything)
"""
import glob, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); OUT = f"{ROOT}/art/out/preview/gear/gear_a"; TMP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a")); sys.path.insert(0, HERE)
LOOTERS = [f"looter_{c}" for c in "abcdefgh"]; TROOPS = ["assault_a", "assault_b", "assault_c", "specialist_a", "specialist_b", "paratrooper_a", "paratrooper_b"]


PY = os.path.expanduser("~/gen3d/.venv/bin/python")      # the one with cv2, as for the sheets


def view(out, *a, cut=None):
    """One picture; cut = part of it to keep (left, top, right, bottom as shares), because the store's cameras have their own angle of view."""
    from gear_fit import picture
    p = f"{OUT}/{out}.png"; q = picture([*a, "--out", p])
    if q.returncode == 0 and cut: subprocess.run([PY, "-B", "-c", f"import cv2; I = cv2.imread({p!r}); h, w = I.shape[:2]; cv2.imwrite({p!r}, I[int({cut[1]} * h):int({cut[3]} * h), int({cut[0]} * w):int({cut[2]} * w)])"], check=True)
    print(p if q.returncode == 0 else q.stdout[-600:], flush=True)


def row(looks, dist, step, bend=.55, turn=0.):
    """--place for people side by side, the outer ones a little nearer, everybody looks at the camera."""
    n = len(looks); o = []
    for i, l in enumerate(looks): x = (i - (n - 1) / 2) * step; o.append(f"fit_{l}@{dist - bend * (2 * x / max(step, (n - 1) * step)) ** 2 + (.22 if i % 2 else 0):.2f},{x:.2f},{turn + (8 if i % 2 else -8)}")
    return ";".join(o)


def lineup(w=None):
    view("lineup_looters", "--map", "store", "--marker", "hero", "--light", "flash", "--place", row(LOOTERS, 7.4, .72, .9), "--anim", "idle_pistol", "--at", ".4", "--size", "3800x1900", cut=(.25, .44, .76, .84))
    view("lineup_troops", "--map", "store", "--marker", "hero", "--light", "flash", "--place", row(TROOPS, 7.4, .80, .9), "--anim", "idle_rifle", "--at", ".4", "--size", "3800x1900", cut=(.25, .44, .76, .84))


def dark(w=None):
    view("lineup_beam", "--map", "store", "--marker", "hero", "--place", row(["looter_a", "looter_h", "assault_a", "specialist_b", "paratrooper_a"], 6.2, .95), "--anim", "aim_rifle", "--at", ".4", "--light", "darkflash", "--size", "3000x1650", cut=(.16, .38, .84, .92))
    view("lineup_red", "--map", "store", "--marker", "hero", "--place", row(["looter_a", "looter_h", "assault_a", "specialist_b", "paratrooper_a"], 6.2, .95), "--anim", "aim_rifle", "--at", ".4", "--light", "dark", "--size", "3000x1650", cut=(.16, .38, .84, .92))


def heads(w=None):
    for n, l in (("heads_looters_1", LOOTERS[:4]), ("heads_looters_2", LOOTERS[4:]), ("heads_troops", ["assault_a", "specialist_a", "paratrooper_a", "assault_c"])): view(n, "--map", "store", "--marker", "hero", "--light", "flash", "--place", row(l, 1.75, .56, .10), "--anim", "idle_pistol", "--at", ".4", "--size", "2000x900")


def colors(w=None):
    """Every Looter in all of his colors on one sheet. 35 pictures in one turn on the graphics card, so this takes the newest private viewer itself instead of its script (which would ask for a turn 35 times)."""
    b = max((x for x in glob.glob(f"{ROOT}/build/*/test_gfx_view") if os.path.isdir(os.path.dirname(x) + "/shaders")), key=os.path.getmtime); looks = json.load(open(f"{ROOT}/data/outfits.json"))["looks"]["looter"]; os.makedirs(TMP, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP) as d:
        open(f"{d}/all.sh", "w").write("\n".join(f"'{b}' --mesh {e['mesh']} --anim idle_pistol --at .4 --yaw 25 --pitch 4 --size 760x1000 --fov 24 --light studio --tint {','.join(map(str, t))} --out {d}/{i}_{k}.png || exit 1" for i, e in enumerate(looks) for k, t in enumerate(e["tints"])))
        q = subprocess.run([f"{ROOT}/tools/gpu.sh", "light", "bash", f"{d}/all.sh"], cwd=ROOT, env={**os.environ, "BF_SHADERS": os.path.dirname(b) + "/shaders"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); p = f"{OUT}/colors_looters.png"; n = [len(e["tints"]) for e in looks]
        if q.returncode: print(q.stdout[-600:]); return
        subprocess.run([PY, "-B", "-c", f"""
import cv2, numpy as np
n = {n}; R = [np.hstack([cv2.resize(cv2.imread(f"{d}/{{i}}_{{k}}.png")[60:960, 160:600], (293, 600), interpolation=cv2.INTER_AREA) if k < c else np.zeros((600, 293, 3), np.uint8) for k in range(max(n))]) for i, c in enumerate(n)]
R += [np.zeros_like(R[0])] * (len(R) % 2); cv2.imwrite({p!r}, np.vstack([np.hstack([R[i], np.zeros((600, 16, 3), np.uint8), R[i + 1]]) for i in range(0, len(R), 2)]))"""], check=True); print(p, flush=True)


def turn(w):
    for l in w: view(f"{l}_turn", "--mesh", f"fit_{l}", "--anim", "idle_rifle" if l in TROOPS else "idle_pistol", "--at", ".4", "--turn", "4", "--light", "studio", "--size", "480x900", "--fov", "24", "--pitch", "2")


if __name__ == "__main__":
    a = sys.argv[1:]; os.makedirs(OUT, exist_ok=True); w = [x for x in a if x in LOOTERS + TROOPS] or LOOTERS + TROOPS; f = [x for x in a if x in ("lineup", "dark", "heads", "colors", "turn")] or (["turn"] if any(x in LOOTERS + TROOPS for x in a) else ["lineup", "dark", "heads", "colors", "turn"])
    for x in f: globals()[x](w)
