"""Black Friday - the roll of gauze and the bandage that the player winds round the cuff of the left glove when a medkit is used.
Run: ~/gen3d/.venv/bin/python -B art/fparms/bandage.py          (two seconds; writes data/mesh/fp_gauze.bfm and data/mesh/fp_bandage.bfm)
The bandage is laid over the real outline of the glove, in the space of the left hand, so it sits tight and can hang on the hand."""
import os, sys
import numpy as np
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bfread as BR, bfwrite as BW
NA = 40


def grid(P, uv_u, uv_v, wrap):
    """Triangles of a (rows, columns) field of points, seen from outside; wrap: the last column meets the first."""
    nr, nc = P.shape[:2]; F, U = [], []
    for r in range(nr - 1):
        for c in range(nc if wrap else nc - 1):
            d = (c + 1) % nc; a, b, e, f = r * nc + c, r * nc + d, (r + 1) * nc + d, (r + 1) * nc + c; u0, u1 = uv_u[c], uv_u[c + 1]; q = [[u0, uv_v[r]], [u1, uv_v[r]], [u1, uv_v[r + 1]], [u0, uv_v[r + 1]]]
            F += [[a, b, e], [a, e, f]]; U += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return P.reshape(-1, 3), np.array(F), np.array(U)
def part(P, F, U, col, inside=None):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    if inside is not None and ((P[F].mean(1) - inside(P[F].mean(1))) * n).sum() < 0: F, U, n = F[:, ::-1], U[:, ::-1], -n
    N = np.zeros_like(P)
    for i in range(3): np.add.at(N, F[:, i], n)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); k = len(P); return dict(P=P * 1e-3, N=N, F=F, uv=U, J=np.zeros((k, 4), np.uint8), W=np.tile([1.0, 0, 0, 0], (k, 1)), col=np.tile(col, (k, 1)) if np.ndim(col) == 1 else col, mats="fp_gauze")


def join(parts):
    """One piece instead of many: one draw call."""
    n = np.cumsum([0] + [len(p["P"]) for p in parts]); return dict(P=np.concatenate([p["P"] for p in parts]), N=np.concatenate([p["N"] for p in parts]), F=np.concatenate([p["F"] + k for p, k in zip(parts, n)]), uv=np.concatenate([p["uv"] for p in parts]), J=np.concatenate([p["J"] for p in parts]), W=np.concatenate([p["W"] for p in parts]), col=np.concatenate([p["col"] for p in parts]), mats="fp_gauze")


def outline(z, half=7.0):
    """Radius of the left cuff (glove and hem together) by angle: the outer skin, spanned like cloth."""
    m = BR.mesh("fp_arms"); F = np.concatenate([m["F"][a:a + n] for s, a, n in m["sub"] if s in ("fp_glove_0", "fp_sleeve_0")]); P = m["P"][np.unique(F)]; P = P[P[:, 0] < 0] + [180.0, 0, 0]; q = P[np.abs(P[:, 2] - z) < half][:, :2]
    c = (q.min(0) + q.max(0)) / 2; h = q[ConvexHull(q).vertices]; e = np.roll(h, -1, 0) - h; a = np.arange(NA) * 2 * np.pi / NA; d = np.stack([np.cos(a), np.sin(a)], 1); r = np.zeros(NA)
    for i in range(NA):                                             # ray from the middle against every edge of the hull
        den = d[i, 0] * e[:, 1] - d[i, 1] * e[:, 0]; w = h - c; t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / np.where(np.abs(den) < 1e-9, 1e-9, den); s = (w[:, 0] * d[i, 1] - w[:, 1] * d[i, 0]) / np.where(np.abs(den) < 1e-9, 1e-9, den); r[i] = t[(t > 0) & (s >= -1e-6) & (s <= 1 + 1e-6)].max()
    return c, d, r


def bandage(z0=-15.0, z1=31.0):
    zs = np.linspace(z0 - 18, z1 + 18, 25); O = [outline(z) for z in zs]; C = np.array([o[0] for o in O]); Rr = np.array([o[2] for o in O]); d = O[0][1]
    def at(z, i): k = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.001); j = int(k); f = k - j; return C[j] * (1 - f) + C[j + 1] * f, Rr[j, i % NA] * (1 - f) + Rr[j + 1, i % NA] * f
    rng = np.random.default_rng(5); parts = []; turns = 6; wide = 25.0; a = np.arange(NA) * 2 * np.pi / NA
    for t in range(turns):                                          # single overlapping turns, each a little crooked, the last one on top
        mid = z0 + wide / 2 + (z1 - z0 - wide) * ((t * 2) % turns + (t * 2 >= turns)) / (turns - 1); slope = rng.uniform(2.0, 5.5) * (1 if t % 2 else -1); ph = rng.uniform(0, 6.28); lift = 1.0 + .75 * t; P = []
        for k, (v, down) in enumerate(((-.5, 1.6), (-.5, 0.25), (-.44, 0), (-.15, -.15), (.15, -.15), (.44, 0), (.5, .25), (.5, 1.6))):
            row = []
            for i in range(NA): z = mid + v * wide + slope * np.sin(a[i] + ph) + .35 * np.sin(5 * a[i] + t); c, r = at(z, i); r += max(lift - down, .2) + .22 * np.sin(7 * a[i] + 2.1 * t) * (down < 1); row.append([c[0] + d[i, 0] * r, c[1] + d[i, 1] * r, z])
            P.append(row)
        P = np.array(P); u = np.arange(NA + 1) * 230.0 / NA / 60 + .37 * t; v = np.array([-.03, 0, .06, .35, .65, .94, 1, 1.03]) * wide / 60; col = np.ones((len(P) * NA, 3)); col[:, 0] = np.repeat([.45, .75, .95, 1, 1, .95, .75, .45], NA); col[:, 1] = .15; col[:, 2] = .5
        parts.append(part(*grid(P, u, v, True), col, lambda q: np.c_[np.zeros(len(q)) + C[12, 0], np.zeros(len(q)) + C[12, 1], q[:, 2]]))
    BW.mesh("fp_bandage", [(1e9, [join(parts)])])


def roll(r0=5.0, r1=20.5, half=23.0):
    """Axis along Z. The end faces are a real spiral of cloth, a loose end hangs off."""
    n = 28; layers = 7; parts = []; th = np.linspace(0, layers * 2 * np.pi, layers * n + 1); r = r0 + (r1 - r0) * th / th[-1]; pts = np.stack([np.cos(th) * r, np.sin(th) * r], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    last = slice(-n - 1, None); side = lambda s: np.concatenate([pts[last], np.full((n + 1, 1), s)], 1); P = np.stack([side(-half + .4), side(-half + 1.2), side(half - 1.2), side(half - .4)]); P[0, :, :2] *= .985; P[3, :, :2] *= .985
    parts.append(part(*grid(P, L[last] / 60, np.array([0, .8, 45, 46]) / 60, False), [1, .1, .5], lambda q: q * [0, 0, 1]))
    for s in (-1, 1):                                               # ends: every layer a small ridge
        rows = []; cols = []
        for k in range(layers * 2 + 1): rr = r0 + (r1 - r0) * k / (layers * 2); a = np.arange(n) * 2 * np.pi / n; q = rr + (r1 - r0) / layers * (a / (2 * np.pi) - .5) * .5; q = np.minimum(q, r1 * .985); rows.append(np.stack([np.cos(a) * q, np.sin(a) * q, np.full(n, s * (half - (.5 if k % 2 else 2.0)))], 1)); cols.append(np.full(n, .95 if k % 2 else .45))
        P = np.array(rows); p, F, U = grid(P, np.arange(n + 1) * .12, np.arange(layers * 2 + 1) * .04, True); c = np.ones((len(p), 3)); c[:, 0] = np.concatenate(cols); c[:, 1] = .1; c[:, 2] = .5; parts.append(part(p, F, U, c, lambda q, s=s: q - [0, 0, s]))
    a = np.arange(n) * 2 * np.pi / n; P = np.array([np.stack([np.cos(a) * r0 * 1.02, np.sin(a) * r0 * 1.02, np.full(n, z)], 1) for z in (-half + 2, half - 2)]); q = part(*grid(P, np.arange(n + 1) * .04, np.array([0, .7]), True), [.25, .2, 0], lambda q: q * [0, 0, 1]); q["F"] = q["F"][:, ::-1]; q["uv"] = q["uv"][:, ::-1]; q["N"] *= -1; parts.append(q)
    t = np.linspace(0, 1, 9); x = r1 - .2 + 1.4 * np.sin(t * 5); y = t * 34.0                 # the loose end, both faces
    P = np.array([np.stack([x + 1.2 * np.sin(3 * t + k), y, np.full(9, z)], 1) for k, z in enumerate(np.linspace(-half + 1.5, half - 1.5, 4))]); p, F, U = grid(P, np.r_[t, 1] * 34 / 60, np.linspace(0, .72, 4), False); f = part(p, F, U, [.9, .1, .5]); g = part(p, F[:, ::-1], U[:, ::-1], [.8, .1, .5]); parts += [f, g]
    BW.mesh("fp_gauze", [(1e9, [join(parts)])])


if __name__ == "__main__": bandage(); roll()
