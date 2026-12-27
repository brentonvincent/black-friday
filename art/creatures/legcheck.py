"""Do left and right legs ever go through each other?   <helper python> -B legcheck.py chr_dog dog | chr_robodog robodog   [clip ...]
For every key: the deepest place where a vertex of one leg lies inside the other leg of the pair (measured against the other leg's surface)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_lib as al, bf_read as bf
from scipy.spatial import cKDTree
mesh, sk = sys.argv[1:3]; ms = bf.read_bfm(mesh); names, par, inv = bf.skeleton(sk); C = al.read_bfa(sk); J = ms["J"][np.arange(len(ms["J"])), ms["W"].argmax(1)]
PAIRS = {"fore": (["forearm_l", "hand_l", "fingers_l"], ["forearm_r", "hand_r", "fingers_r"]), "hind": (["calf_l", "foot_l", "toe_l"], ["calf_r", "foot_r", "toe_r"]), "hind over fore": (["foot_l", "toe_l", "foot_r", "toe_r"], ["hand_l", "fingers_l", "hand_r", "fingers_r"])} if sk == "dog" else {"fore": (["shank_fl", "foot_fl"], ["shank_fr", "foot_fr"]), "hind": (["shank_rl", "meta_rl", "foot_rl"], ["shank_rr", "meta_rr", "foot_rr"]), "hind over fore": (["meta_rl", "foot_rl", "meta_rr", "foot_rr"], ["shank_fl", "foot_fl", "shank_fr", "foot_fr"])}
solid = np.isin(ms["m"], [i for i, m in enumerate(ms["mats"]) if "cards" not in m]); used = np.zeros(len(ms["v"]), bool); used[ms["t"][solid]] = True
idx = lambda bs: np.where(used & np.isin(J, [names.index(b) for b in bs]))[0]
for clip, c in C.items():
    if clip == "fire" or (len(sys.argv) > 3 and clip not in sys.argv[3:]): continue
    out = []
    for k, (a, b) in PAIRS.items():
        A, B = idx(a), idx(b); worst = (9, 0, None); gap = 9
        for i in range(len(c["world"])):
            v, n = bf.skinned(ms, names, inv, bf.pose(C, clip, min(i / c["fps"], (len(c["world"]) - 1) / c["fps"] - 1e-6 if c["loop"] else 9e9)))
            for P, Q in ((A, B), (B, A)):
                d, j = cKDTree(v[Q]).query(v[P], distance_upper_bound=.035); near = d < .035; j = np.where(near, j, 0)
                if near.any():
                    s = ((v[P] - v[Q][j]) * n[Q][j]).sum(1); s = np.where(near, s, 9); m = s.argmin(); gap = min(gap, d.min())
                    if s[m] < worst[0]: worst = (s[m], i / c["fps"], v[P][m])
        out.append(f"{k}: closest {1000 * gap:5.0f} mm" + (f", {1000 * -worst[0]:3.0f} mm inside at {worst[1]:.2f} s" if worst[0] < -.002 else "") if gap < 9 else f"{k}: apart")
    print(f"{clip:12s} " + " | ".join(out))
