"""Does a limb or the gun go through the body? Poses the finished person with the clips and counts the points of one part that lie inside another one.
~/gen3d/.venv/bin/python -B art/characters/anim_touch.py [clip,clip] [--n 5] [--anim folder with human.bfa] [--mesh chr_base_tac] [--all]
Prints per clip the worst frame of every pair: how many points are inside and how deep the deepest one is (mm). Without --all only pairs deeper than 12 mm.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_view as W, anim_clips as K, base_rig as R
from anim_clear import Body, PAIRS


def frames(name, folder=None):
    """All frames of a clip as matrices; additive clips lie on the clip they are made for."""
    c = K.CLIPS[name]; fr, h = W.clip_from_file(name)
    if h["flags"] & 2:
        b, _ = W.clip_from_file(c["over"]); fr = [K.over(b[0], m, R) for m in fr]
    return fr


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; n = int(opt("--n", 5)); src = opt("--anim", None); mesh = opt("--mesh", "chr_base_tac"); every = "--all" in a; a = [x for x in a if x != "--all"]
    if src:                                                                      # clips of another folder: the skeleton stays the one of the game
        import builtins; real = builtins.open; there = os.path.abspath(src); builtins.open = lambda p, *q, **k: real(os.path.join(there, "human.bfa") if str(p).endswith("data/anim/human.bfa") else p, *q, **k)
    b = Body(mesh); bad = 0
    for name in (a[0].split(",") if a else list(K.CLIPS)):
        F = frames(name); worst = {}; two = K.CLIPS[name].get("gun")
        for i in sorted(set(np.linspace(0, len(F) - 1, min(n, len(F))).round().astype(int))):
            for k, v in b.check(F[i], bool(two) and two == "rifle").items():
                if v[1] > worst.get(k, (0, 0, 0))[1]: worst[k] = (*v, int(i))
        w = {k: v for k, v in worst.items() if every or v[1] > 12}; bad += bool(w)
        print(f"{name:14s}", "   ".join(f"{k[0]} in {k[1]}: {v[0]} points, {v[1]:.0f} mm (frame {v[2]})" for k, v in sorted(w.items(), key=lambda x: -x[1][1])) or "clear", flush=True)
    print("clips with something deeper than 12 mm:", bad)
