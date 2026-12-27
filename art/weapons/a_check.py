"""Checks finished guns in data/mesh by numbers (no Blender, no window):
    ~/gen3d/.venv/bin/python art/weapons/a_check.py [wpn_rifle ...]        default: the six guns of weapons_a
Iron sights: from the socket iron_eye the front post must end exactly in the middle of the picture, and the rear opening must lie round it evenly.
Optics: from the optic's eye nothing solid may stand in the middle of its window. Parts: every socket, part and detail level must be there."""
import os, struct, sys
import numpy as np, numba

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); FULL = 4.0; N = 1601         # picture: 4 degrees to each side, 0.005 degrees per pixel
GUNS = ("wpn_pistol", "wpn_mpistol", "wpn_revolver", "wpn_smg", "wpn_rifle", "wpn_hrifle"); PARTS = ("barrels", "bolt", "slide", "mag", "trigger", "cylinder", "crane", "hammer")


def load(name):
    """Mesh file -> dict(tri = {material: (n, 3, 3) metres}, socket = {name: 4x4}, lods, tris per level)."""
    p = os.path.join(ROOT, "data/mesh", name + ".bfm")
    if not os.path.exists(p): return None
    b = open(p, "rb").read(); _, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92; L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl
    S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns; K = {}
    for i in range(nk):
        q = o + 64 * i; n = b[q:q + 32].split(b"\0")[0].decode(); v = struct.unpack_from("<7f", b, q + 36); x, y, z, w = v[3:]; M = np.eye(4); M[:3, 3] = v[:3]
        M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; K[n] = M
    o += 64 * nk; P = np.frombuffer(b, dtype=[("p", "<f4", 3), ("r", "V20")], count=nv, offset=o)["p"]; I = np.frombuffer(b, "<u4", ni, o + 36 * nv + (8 * nv if fl & 1 else 0)); T = {}
    for a, c, m in S[L[0][0]:L[0][0] + L[0][1]]: T.setdefault(m, []).append(P[I[a:a + c]].reshape(-1, 3, 3))
    return dict(tri={m: np.concatenate(t).astype(np.float64) for m, t in T.items()}, socket=K, tris=[sum(s[1] for s in S[a:a + n]) // 3 for a, n, _ in L])


@numba.njit(cache=True)
def _draw(T, z, k, n):
    for t in range(len(T)):
        a = T[t]
        if a[0, 2] > -.02 or a[1, 2] > -.02 or a[2, 2] > -.02: continue
        x = [-a[i, 0] / a[i, 2] * k + n / 2 for i in range(3)]; y = [a[i, 1] / a[i, 2] * k + n / 2 for i in range(3)]; d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(d) < 1e-12: continue
        for r in range(max(0, int(np.floor(min(y)))), min(n, int(np.ceil(max(y))) + 1)):
            for c in range(max(0, int(np.floor(min(x)))), min(n, int(np.ceil(max(x))) + 1)):
                px, py = c + .5, r + .5; u = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / d; v = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    q = -1 / ((1 - u - v) / a[0, 2] + u / a[1, 2] + v / a[2, 2])
                    if q < z[r, c]: z[r, c] = q


def picture(items, eye):
    """Distance picture from `eye` (4x4). items = [(triangles, 4x4)]."""
    z = np.full((N, N), np.inf); inv = np.linalg.inv(eye)
    for T, M in items: A = inv @ M; _draw(np.ascontiguousarray(T @ A[:3, :3].T + A[:3, 3]), z, N / 2 / np.tan(np.radians(FULL)), N)
    return z


deg = lambda px: np.degrees(np.arctan((px - N / 2) / (N / 2) * np.tan(np.radians(FULL))))


def run(free):
    """Length of the free stretch from the middle outwards on both sides, in degrees."""
    m = N // 2; a = m
    while a > 0 and free[a - 1]: a -= 1
    b = m
    while b < N - 1 and free[b + 1]: b += 1
    return -deg(a), deg(b + 1)


def check(name):
    g = load(name); bad = []
    if g is None: return print(f"{name}: no mesh"), 1
    say = [f"{name}: {g['tris'][0]} triangles in the body, levels {g['tris']}"]; I = np.eye(4); solid = lambda m, skip=(): [(t, I) for k, t in m["tri"].items() if k != "optic_glass" and k not in skip]
    items = solid(g)
    for p in PARTS:
        q = load(f"{name}_{p}")
        if q and p in g["socket"]: items += [(t, g["socket"][p] @ M) for t, M in solid(q)]; say[0] += f", {p} {q['tris'][0]}"
    for s in ("muzzle", "eject", "sight", "iron_eye", "under", "grip_r", "grip_l", "mag", "stock"):
        if s not in g["socket"]: bad.append(f"socket {s} is missing")
    if "iron_eye" in g["socket"]:
        z = picture(items, g["socket"]["iron_eye"]); m = N // 2; col = np.minimum(z[:, m], z[:, m - 1]); hit = np.nonzero(np.isfinite(col[m - 40:]))[0]
        if not len(hit): bad.append("no front sight below the middle")
        else:
            r = m - 40 + hit[0]; d = col[r + 4]; top = -deg(r); post = np.abs(z[r + 14] - d) < .008; a, b = run(post); say.append(f"  iron sights: front post at {d * 100:.1f} cm ends {top:+.3f} degrees from the middle, sides {-a:+.3f} and {b:+.3f} (off by {(b - a) / 2:+.3f})")
            bead = top > .05 and abs(top - (a + b) / 2) < .05                       # a round front sight: its middle counts, not its upper end
            if bead: say.append(f"  it is a bead, its middle lies {top - (a + b) / 2:+.3f} degrees from the middle")
            if abs(top) > .03 and not bead: bad.append("the front post is too high or too low")
            if abs(b - a) / 2 > .02: bad.append("the front post is not in the middle")
            near = z < d - .05; a, b = run(~near[m - 30]); u, l = run(~near[:, m]); f = lambda v: f"{v:.2f}" if v < FULL - .02 else "open"; say.append(f"  rear opening: left {f(a)}, right {f(b)}, up {f(u)}, down {f(l)} degrees")
            if abs(a - b) > .03: bad.append("the rear opening is not in the middle")
            if min(a, b) < .15: bad.append("the rear opening is too narrow")
    down = load(name + "_irons_down"); low = name in ("wpn_pistol", "wpn_revolver")
    for o in ("att_reddot_low",) if low else ("att_reddot", "att_holo", "att_scope4") if name != "wpn_mpistol" else ("att_reddot",):
        q = load(o)
        if q is None or "sight" not in g["socket"]: continue
        S = g["socket"]["sight"]; it = solid(g, (name + "_irons",) if down else ()) + items[len(solid(g)):] + [(t, S @ M) for t, M in solid(q)] + (solid(down) if down else []); z = picture(it, S @ q["socket"]["eye"]); m = N // 2; free = ~np.isfinite(z); a, b = run(free[m]); u, l = run(free[:, m]); yy, xx = np.mgrid[:N, :N]; k = np.hypot(yy - m, xx - m) < N / 2 * .7 / FULL
        say.append(f"  {o}: free view left {a:.2f}, right {b:.2f}, up {u:.2f}, down {l:.2f} degrees")
        if not free[k].all(): bad.append(f"something stands in the middle of {o}")
    print("\n".join(say)); [print("  WRONG:", x) for x in bad]; return 0, len(bad)


if __name__ == "__main__": n = sum(check(x)[1] for x in (sys.argv[1:] or GUNS)); print("all sights line up" if not n else f"{n} problems"); sys.exit(1 if n else 0)
