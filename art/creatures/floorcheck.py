"""Measures the skinned mesh against the floor for every clip: deepest vertex per bone, and how far the planted feet hover.   floorcheck.py <mesh> <skeleton> [clip ...]"""
import os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_lib as al
from bf_read import read_bfm, skinned, skeleton
if __name__ == "__main__":
    mesh, skel = sys.argv[1:3]; ms = read_bfm(mesh, 1); names, par, inv = skeleton(skel); A = al.read_bfa(skel); dom = ms["J"][np.arange(len(ms["v"])), ms["W"].argmax(1)]; use = np.unique(ms["t"]); q = dict(ms); q["v"], q["n"], q["J"], q["W"] = ms["v"][use], ms["n"][use], ms["J"][use], ms["W"][use]; dom = dom[use]
    for c in sys.argv[3:] or A:
        if A[c]["additive"]: continue
        w = A[c]["world"]; bad = {}; low = []
        for i in range(0, len(w), max(1, len(w) // 60)):
            v, _ = skinned(q, names, inv, w[i]); z = v[:, 2]; low.append(z.min())
            for b in np.unique(dom[z < -.006]): d = z[dom == b].min(); bad[names[b]] = min(bad.get(names[b], (0, 0)), (round(float(d) * 1000), round(i / A[c]["fps"], 2)))
        print(f"{c:12s} lowest {min(low)*1000:6.1f} mm, highest low point {max(low)*1000:6.1f} mm ", {k: v for k, v in sorted(bad.items(), key=lambda x: x[1])[:8]})
