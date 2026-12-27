"""Checks the finished guns and things of weapons_b in data/mesh by numbers (no Blender, no window). The sights are checked by a_check.py.
    ~/gen3d/.venv/bin/python -B art/weapons/b_check.py [wpn_blaster eq_frag ...]        default: all of them
Triangles: what the game draws for the gun in your hands with every part in its place, and the levels of the world version and of the equipment.
Holes: from 26 sides, the share of the picture where the back of a surface comes first. The game does not draw backs, so you would see through the thing there.
Scope: the eye behind the Layaway's scope must be the gun's own iron_eye, with a free view through the tube."""
import glob, itertools, os, sys
import numpy as np, numba
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_check as a

GUNS = ["wpn_" + g for g in ("shotgun", "lmg", "sniper", "crossbow", "blaster", "boxcutter")]; I4 = np.eye(4); GAP = .0005        # a back counts when no front lies within half a millimetre
SWAPS = ("magx", "irons_down", "world")         # stand in for something else, never drawn on top of the gun in play


@numba.njit
def _depth(T, n, k, front, back):
    """Straight view down -Z, k pixels per metre: nearest front and nearest back for each pixel."""
    for t in range(len(T)):
        p = T[t]; x = [p[i, 0] * k + n / 2 for i in range(3)]; y = [p[i, 1] * k + n / 2 for i in range(3)]; d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(d) < 1e-9: continue
        z = front if d > 0 else back
        for r in range(max(0, int(np.floor(min(y)))), min(n, int(np.ceil(max(y))) + 1)):
            for c in range(max(0, int(np.floor(min(x)))), min(n, int(np.ceil(max(x))) + 1)):
                u = ((c + .5 - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (r + .5 - y[0])) / d; v = ((x[1] - x[0]) * (r + .5 - y[0]) - (c + .5 - x[0]) * (y[1] - y[0])) / d
                if u >= 0 and v >= 0 and u + v <= 1: z[r, c] = max(z[r, c], p[0, 2] + u * (p[1, 2] - p[0, 2]) + v * (p[2, 2] - p[0, 2]))


def holes(things, n=1400):
    """(share of the picture in percent, widest spot in mm) where a back comes first."""
    T = np.concatenate([t.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3] for t, M in things]); lo, hi = T.min(0), T.max(0); T = (T - (lo + hi) / 2).reshape(-1, 3, 3); k = (n - 4) / np.linalg.norm(hi - lo); bad = seen = wide = 0
    for d in itertools.product((-1, 0, 1), repeat=3):
        if not any(d): continue
        z = np.array(d, float) / np.linalg.norm(d); x = np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z); x /= np.linalg.norm(x); f = np.full((n, n), -9.0); b = f.copy(); _depth(T @ np.array([x, np.cross(z, x), z]).T, n, k, f, b)
        m = b > f + GAP; bad += m.sum(); seen += (np.maximum(f, b) > -9).sum(); w = 0
        while m.any(): m = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]; w += 1       # peel the spots until nothing is left
        wide = max(wide, 2 * w - 1)
    return 100 * bad / seen, max(wide, 0) / k * 1000


def solid(g, M=I4): return [(t, M) for k, t in g["tri"].items() if k != "optic_glass"]


def main(names):
    for g in names or GUNS + sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(a.ROOT, "data/mesh/eq_*.bfm"))):
        b = a.load(g)
        if b is None: print(g, "is missing"); continue
        parts = {os.path.basename(p)[len(g) + 1:-4]: a.load(os.path.basename(p)[:-4]) for p in sorted(glob.glob(os.path.join(a.ROOT, f"data/mesh/{g}_*.bfm")))} if g in GUNS else {}
        play = {k: p for k, p in parts.items() if k not in SWAPS}; lost = [k for k in play if k not in b["socket"]]; h = holes(solid(b) + [x for k, p in play.items() for x in solid(p, b["socket"].get(k, I4))])
        print(f"{g:16s} {b['tris'][0] + sum(p['tris'][0] for p in play.values()):6d} triangles" + (f" with {', '.join(play)}" if play else f", levels {b['tris']}") + f"; back first {h[0]:.3f} % ({h[1]:.1f} mm wide)" + (f"; NO SOCKET for {lost}" if lost else ""))
        if "world" in parts: h = holes(solid(parts["world"])); print(f"{'':16s} {parts['world']['tris'][0]:6d} in the world, levels {parts['world']['tris']}; back first {h[0]:.3f} % ({h[1]:.1f} mm wide)")
        if g == "wpn_sniper":
            M = b["socket"]["scope8"]; E = b["socket"]["iron_eye"]; z = a.picture(solid(b) + solid(parts["scope8"], M), E); m = a.N // 2; f = ~np.isfinite(z)
            print(f"{'':16s} eye of the scope is iron_eye: {np.abs(M @ parts['scope8']['socket']['eye'] - E).max() < 1e-4}; free view left %.2f right %.2f" % a.run(f[m]), "up %.2f down %.2f degrees" % a.run(f[:, m]))


if __name__ == "__main__": main(sys.argv[1:])
