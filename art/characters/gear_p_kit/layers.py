"""Surfaces the gear is laid on: distance grids of the dressed person, kept in build/cache/gear_p until a garment changes."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.dirname(HERE); SRC = os.path.join(HERE, "src"); BASE = os.path.join(CH, "base_src"); sys.path[:0] = [HERE, CH]
from gp_work import WORK
from shapes import Field
OWN = ("jacket", "vestw", "vesth"); _c, _d = {}, {}


def part(n):
    """Fine cloth of a base part or an own garment, pockets and pads included: dict with X, XP, NX, G, low() ..."""
    import base_build as BB
    if n not in _d:
        keep, BB.SRC, c = BB.SRC, SRC if n in OWN else BASE, BB._c; BB._c = {}; BB.TARGET.update(jacket=4300, vestw=2500, vesth=2500)
        try: BB.data(n); BB.low_mesh(n); _d[n] = BB._c[n]
        finally: BB.SRC, BB._c = keep, c
    return _d[n]


def fine(n, left=False): d = part(n); import base_cloth as C; q = C.quads_of(d["G"]); X = d["XP"].astype(float); return (X * (-1, 1, 1), q[:, ::-1]) if left else (X, q)


def low(n): z = np.load(f"{SRC if n in OWN else BASE}/frames.npz"); return z[f"{n}_V"].astype(float), z[f"{n}_F"].astype(np.int64), z[f"{n}_uv"].astype(float)


def _add(F, lo, h, n, box, skip=()):
    import cloth
    d = part(n); X, G, N = d["XP"], d["G"], d["NX"]; inner = np.zeros(len(X), bool); q = np.zeros(len(G), bool)
    for t in skip: q |= np.char.startswith(d["qtag"], t)
    inner[G[q].reshape(-1)] = True; m = ~inner & np.all((X > np.array(box[0]) - .03) & (X < np.array(box[1]) + .03), 1); return cloth.add_layer(F, lo, h, X[m], N[m], box)


TORSO = ((-.34, -.27, .90), (.34, .29, 1.63))


def spread(V, F, step=.004):
    """Points all over a game mesh with smooth normals."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); key = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].reshape(-1); N = np.stack([np.bincount(key[F].reshape(-1), np.repeat(n[:, k], 3), key.max() + 1) for k in range(3)], 1)[key]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-15; L = max(np.linalg.norm(V[F[:, i]] - V[F[:, (i + 1) % 3]], axis=1).max() for i in range(3)); X, M = [], []
    k = max(1, int(np.ceil(np.percentile(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1), 95) / step))); B = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k; X = np.einsum("bk,tkd->tbd", B, V[F]).reshape(-1, 3); M = np.einsum("bk,tkd->tbd", B, N[F]).reshape(-1, 3); return X, M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-15)


def torso(name): return _c.setdefault(name + " torso", layer(name).crop(*TORSO))


def layer(name):
    """body: person in trousers and balaclava, smooth. legs: + the folds, knees and pockets of the trousers as the game shows them. jacket: + work jacket. vestw / vesth: + that vest. head: bare head and neck, fine grid. hood: head in the balaclava. A second word smooths: 'vestw 12' = 12 mm."""
    if name in _c: return _c[name]
    n, *s = name.split()
    if s: _c[name] = layer(n).smooth(float(s[0]) / 1000); return _c[name]
    f = f"{WORK}/field_{n}.npz"; src = [f"{BASE}/trousers.npz"] + ([f"{SRC}/jacket.npz", f"{SRC}/puff.npz"] if n in OWN else [])
    if os.path.exists(f) and all(os.path.getmtime(f) > os.path.getmtime(x) for x in src): d = np.load(f); _c[name] = Field(d["F"], d["lo"], float(d["h"])); return _c[name]
    import cloth
    if n == "body": F, lo, h = cloth.ground_body()
    elif n == "legs": b = layer("body"); F, lo, h = b.F.copy(), b.lo, b.h; X, N = spread(*low("trousers")[:2]); F = cloth.add_layer(F, lo, h, X, N, ((-.26, -.20, .16), (.26, .20, .96)))
    elif n in ("head", "hood"):
        import base_head as HD, base_parts as BP
        h = .0022; lo = np.array((-.115, -.150, 1.470)); sz = (np.array((.230, .270, .350)) / h).astype(int); g = np.stack(np.meshgrid(*[lo[i] + np.arange(sz[i]) * h for i in range(3)], indexing="ij"), -1).reshape(-1, 3); sh = BP.Shape(HD.head_groups(False), .011); F = np.concatenate([sh.d(g[i:i + 200000]) for i in range(0, len(g), 200000)]).reshape(sz)
        if n == "hood": F = _add(F, lo, h, "hood", (lo + .01, lo + np.array((.22, .26, .34))))
    elif n == "jacket": F, lo, h = cloth.ground_body(); F = _add(F, lo, h, "jacket", ((-.40, -.25, .88), (.40, .27, 1.56)), ("collar", "lining"))
    else: b = layer("jacket"); F, lo, h = b.F.copy(), b.lo, b.h; F = _add(F, lo, h, n, ((-.32, -.28, .90), (.32, .30, 1.56)))
    F = np.asarray(F, np.float32); np.savez(f, F=F, lo=lo, h=h); _c[name] = Field(F, lo, h); return _c[name]          # the same numbers as from the file: the result must not depend on an empty work folder
