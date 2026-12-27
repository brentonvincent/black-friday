"""Black Friday - checks finished people (data/mesh/fit_*.bfm) the way a player would find mistakes, without a picture.

    python3 art/characters/gear_check.py [looter | fit_looter_a | ...]      (without names: everybody in data/outfits.json)

holes      Looks at the standing person from 60 sides. The game does not draw the BACK of a surface. Where the line of sight meets a back, and nothing of him that faces the viewer follows within 14 cm, the store shows through his clothes.
           Prints every spot where at least 4 cm2 of that are visible from one side; then the exit code is 1.
numbers    Triangles per level (14000 / 5000 / 1400, players 21000 / 8000 / 2100 because there are never more than three), height, the sockets led and head_top, texture memory of all people together (160 MB).
"""
import glob, json, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); LIMIT = 4.


def load(path):
    """Points, triangles and material per triangle of the first level, numbers of all levels, sockets."""
    b = open(path, "rb").read(); magic, flags, nv, ni, lods, subs, socks = struct.unpack("<7I", b[:28]); o = 92; L = [struct.unpack("<IIf", b[o + i * 12:o + i * 12 + 12]) for i in range(lods)]; o += 12 * lods; U = [(*struct.unpack("<II", b[o + i * 56:o + i * 56 + 8]), b[o + i * 56 + 8:o + i * 56 + 56].split(b"\0")[0].decode()) for i in range(subs)]; o += 56 * subs
    K = [b[o + i * 64:o + i * 64 + 32].split(b"\0")[0].decode() for i in range(socks)]; o += 64 * socks; st = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)]); P = np.frombuffer(b, st, nv, o)["p"].astype(float); o += nv * st.itemsize + nv * 12; I = np.frombuffer(b, "<u4", ni, o)
    a, n, _ = L[0]; T = np.concatenate([I[s:s + c] for s, c, _ in U[a:a + n]]).reshape(-1, 3); M = np.concatenate([[m] * (c // 3) for s, c, m in U[a:a + n]]); return P, T, M, [sum(c for _, c, _ in U[a:a + n]) // 3 for a, n, _ in L], K, {m for *_, m in U}


def holes(P, T, two=(), step=.0105, deep=.14):
    """For every spot of the body (5 cm of height, front/back/left/right, material): the largest see-through area in one view, in cm2, and from where it is seen."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(P.tolist(), T.tolist()); N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); mid = (P.min(0) + P.max(0)) / 2; far = np.linalg.norm(P.max(0) - P.min(0)); best = {}
    for pitch in (-15, 5, 25, 45):
        for yaw in range(0, 360, 24):
            y_, p_ = np.radians(180 - yaw - pitch * .3), np.radians(pitch); d = -np.array((np.sin(y_) * np.cos(p_), np.sin(p_), np.cos(y_) * np.cos(p_))); r = np.array((np.cos(y_), 0, -np.sin(y_))); u = np.cross(-d, r); u /= np.linalg.norm(u); q = P - mid; x, y = q @ r, q @ u; D = Vector(d); one = {}
            cells = {(int(a), int(c)) for i, j in T[:, :2] for a, c in (((x[i] + x[j]) / 2 // .05, (y[i] + y[j]) / 2 // .05),)} | {(int(a), int(c)) for a, c in zip(x // .05, y // .05)}      # only where there is something
            for a, c in cells:
                for i in range(int(.05 / step) + 1):
                    for k in range(int(.05 / step) + 1):
                        h = t.ray_cast(Vector(mid + r * (a * .05 + i * step) + u * (c * .05 + k * step) - d * far), D)
                        if h[0] is None or h[2] in two or N[h[2]] @ d <= 0: continue
                        w, g, ok = h[0], h, False
                        for _ in range(24):                                                            # the back itself is not drawn: does the look end on something of him behind it, or in the store?
                            g = t.ray_cast(g[0] + D * 2e-6, D)
                            if g[0] is None or (g[0] - w).length > deep: break
                            if g[2] in two or N[g[2]] @ d <= 0: ok = True; break
                        if ok: continue
                        near = min((t.find_nearest(w - D * s_) + (s_,) for s_ in np.arange(.03, .60, .015)), key=lambda q_: q_[3] + .02 * q_[4]); w, h = near[0], (0, 0, near[2])      # the rim of the opening the look goes through
                        e = one.setdefault((int(w[1] // .05), "front" if -w[2] > abs(w[0]) * .8 else "back" if w[2] > abs(w[0]) * .8 else "right" if w[0] > 0 else "left"), [0, h[2]]); e[0] += 1
            for key, (n, i) in one.items():
                if n > best.get(key, (0,))[0]: best[key] = (n, i, yaw, pitch)
    return {k: (n * (.05 / (int(.05 / step) + 1)) ** 2 * 1e4, i, yaw + pitch * .3, pitch) for k, (n, i, yaw, pitch) in best.items()}


def main(names):
    all_ = [x["mesh"] for l in json.load(open(f"{ROOT}/data/outfits.json"))["looks"].values() for x in l]; who = [m for m in all_ if not names or any(m == n or m.removeprefix("fit_").startswith(n) for n in names)]; mats = {}
    for f in glob.glob(f"{ROOT}/data/materials/*.json"): j = json.load(open(f)); mats.update(j.get("materials", j) if isinstance(j, dict) else {})
    fail = 0; tex = set()
    for m in all_: tex |= {(t if t.startswith("tex/") else "tex/" + t) for k in load(f"{ROOT}/data/mesh/{m}.bfm")[5] if k in mats for s in ("albedo", "normal", "orm", "emissive", "detail") if (t := mats[k].get(s))}
    for m in who:
        P, T, M, lod, K, _ = load(f"{ROOT}/data/mesh/{m}.bfm"); two = {i for i, k in enumerate(M) if mats.get(k, {}).get("two_sided")}; H = sorted(((v, k) for k, v in holes(P, T, two).items() if v[0] >= LIMIT), key=lambda e: -e[0][0]); most = (21000, 8000, 2100) if m.startswith("fit_player") else (14000, 5000, 1400); over = [f"{a} of {b}" for a, b in zip(lod, most) if a > b]; miss = [s for s in ("led", "head_top") if s not in K and not (s == "led" and m.startswith("fit_player"))]; fail += bool(H or over or miss)
        print(f"[check] {m:22s} {'HOLES' if H else 'ok   '}   triangles {lod}{'  TOO MANY: ' + ', '.join(over) if over else ''}{'  MISSING SOCKET ' + ', '.join(miss) if miss else ''}   height {P[:, 1].max():.3f} m", flush=True)
        for (cm, i, yaw, pitch), (z, side) in H[:8]: print(f"[check]      {cm:5.1f} cm2 at {z * .05 + .025:.2f} m, {side}: next to {M[i]} (camera at yaw {yaw:.0f}, pitch {pitch})", flush=True)
    mb = sum(os.path.getsize(f"{ROOT}/data/{t}.bft") for t in tex if os.path.exists(f"{ROOT}/data/{t}.bft")) / 1048576; gone = [t for t in tex if not os.path.exists(f"{ROOT}/data/{t}.bft")]; print(f"[check] textures of all {len(all_)} people: {mb:.1f} MB of 160{'   MISSING: ' + ', '.join(gone) if gone else ''}"); return fail + bool(gone) + (mb > 160)


if __name__ == "__main__":
    if "--" in sys.argv: sys.exit(1 if main(sys.argv[sys.argv.index("--") + 1:]) else 0)
    q = subprocess.run(["nice", "-n", "5", "blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", *sys.argv[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}); print("\n".join(l for l in q.stdout.splitlines() if l.startswith("[check]") or "Error" in l or "line " in l)); sys.exit(q.returncode)
