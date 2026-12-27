"""Does the dog's tongue go through its jaws?   <helper python> -B tonguecheck.py [clip ...]
For every key: how deep a point on top of the tongue lies under lower teeth, gum, lip or chin (in the space of the jaw bone), and how far it reaches up into upper teeth or palate (in the space of the head bone).
A tongue that lies freely in the mouth or over the front teeth has nothing of the lower jaw above it and nothing of the upper jaw below it. Its soft edges (more than 8.5 mm from the middle) may press against the corner teeth.
Also: the smallest gap between its underside and the front teeth or the lip (it should rest on them, not float), and how far the tip hangs out over the lip."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_lib as al, bf_read as bf
LIP = .525                                                                                                 # front edge of the lower lip in the rest pose


def heights(P, A, B, C, top):
    """Vertical rays: height of the highest (top) or the lowest triangle at every point, -inf / +inf without one."""
    out = np.full(len(P), -np.inf if top else np.inf)
    d = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1]); ok = np.abs(d) > 1e-12; A, B, C, d = A[ok], B[ok], C[ok], d[ok]
    for i, p in enumerate(P):
        a = ((B[:, 1] - C[:, 1]) * (p[0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[1] - C[:, 1])) / d; b = ((C[:, 1] - A[:, 1]) * (p[0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[1] - C[:, 1])) / d; c = 1 - a - b
        h = (a >= 0) & (b >= 0) & (c >= 0)
        if h.any(): z = (a * A[:, 2] + b * B[:, 2] + c * C[:, 2])[h]; out[i] = z.max() if top else z.min()
    return out


def check(C, only=()):
    """C = {clip: dict(world=[{bone: 4x4}], fps)}, as read_bfa() gives it."""
    ms = bf.read_bfm("chr_dog"); names, par, inv = bf.skeleton("dog"); ix = names.index
    W = np.zeros((len(ms["v"]), len(names))); [np.add.at(W, (np.arange(len(W)), ms["J"][:, k]), ms["W"][:, k]) for k in range(ms["J"].shape[1])]; W /= W.sum(1, keepdims=True)
    mt = np.array([ms["mats"][m] for m in ms["m"]]); T = ms["t"]; mouth = np.zeros(len(W), bool); mouth[T[mt == "dog_mouth"]] = True; tongue = mouth & (W[:, ix("tongue_01")] + W[:, ix("tongue_02")] > .3); solid = np.isin(mt, ["dog_mouth", "dog_fur"]) & ~tongue[T].any(1)
    low, upp = T[solid & (W[:, ix("jaw")] > .6)[T].all(1)], T[solid & (W[:, ix("head")] > .95)[T].all(1) & (ms["v"][T][:, :, 1] > .44).all(1)]; bad = 0
    for clip, c in C.items():
        if only and clip not in only: continue
        dn, up, out, gap = (0, 0), (0, 0), 0.0, 9.0
        for i, world in enumerate(c["world"]):
            v, n = bf.skinned(ms, names, inv, world)
            for bone, tri, top in (("jaw", low, True), ("head", upp, False)):
                M = np.linalg.inv(world[bone] @ inv[bone]); q = v @ M[:3, :3].T + M[:3, 3]; nz = (n @ M[:3, :3].T)[:, 2]; mid = tongue & (np.abs(q[:, 0]) < .0085); P = np.where(mid & (nz > .2))[0]; h = heights(q[P], q[tri[:, 0]], q[tri[:, 1]], q[tri[:, 2]], top); d = ((h - q[P, 2]) if top else (q[P, 2] - h)).max()
                if top:
                    dn = max(dn, (d, i / c["fps"])); out = max(out, q[tongue][:, 1].max() - LIP); P = np.where(mid & (nz < -.2) & (q[:, 1] > .498) & (q[:, 1] < LIP))[0]
                    if len(P): h = heights(q[P], q[tri[:, 0]], q[tri[:, 1]], q[tri[:, 2]], True); g = q[P, 2] - h; gap = min(gap, g[np.isfinite(g)].min(initial=9))
                else: up = max(up, (d, i / c["fps"]))
        bad = max(bad, dn[0], up[0]); f = lambda s, x: f"{1000 * x[0]:5.1f} mm {s} at {x[1]:.2f} s" if x[0] > 0 else f"free of the {s.split()[-2]} jaw"
        print(f"{clip:12s} {f('into the lower jaw', dn):38s} {f('into the upper jaw', up):38s} tip {1000 * out:3.0f} mm over the lip" + (f", closest to teeth and lip {1000 * gap:5.1f} mm" if gap < 9 else ""))
    return bad


if __name__ == "__main__": check(al.read_bfa("dog"), sys.argv[1:])
