"""Black Friday - the riot shield in four pieces, for the moment when it breaks: data/mesh/fp_shield_bit{1..4}.bfm, cut out of data/mesh/shield_riot.bfm along jagged lines that run through its window. Called by shield_cracks.py.
Every piece turns about its own middle; the socket `home` says where that middle sits in the axes of the whole shield. The window itself is gone, its splinters come from src/client/fx.cpp."""
import struct
import numpy as np
import bfread as BR, bfwrite as BW


def corners(name, material):
    """Per triangle corner of the finest level: place (mm), normal, texture place, vertex colour."""
    b = open(f"{BR.DATA}/mesh/{name}.bfm", "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92; first, count, _ = struct.unpack_from("<IIf", b, o); o += 12 * nl; subs = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns + 64 * nk
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); C = np.frombuffer(b, np.uint8, nv * 4, o + 32 * nv).reshape(-1, 4); I = np.frombuffer(b, "<u4", ni, o + nv * (36 + (8 if fl & 1 else 0)))
    e = V["n"].astype(float) / 32767; z = 1 - np.abs(e).sum(1); q = np.where((z < 0)[:, None], (1 - np.abs(e[:, ::-1])) * np.where(e >= 0, 1.0, -1.0), e); N = np.c_[q, z]; N /= np.linalg.norm(N, axis=1, keepdims=True); F = np.concatenate([I[a:a + n] for a, n, m in subs[first:first + count] if m == material]).reshape(-1, 3)
    return np.concatenate([V["p"][F].astype(float) * 1e3, N[F], V["u"][F].astype(float), C[F][..., :3] / 255.0], -1)          # triangles, corners, 11 numbers


def clip(T, f):
    """Cuts triangles along f = 0 (f gives a number per corner, straight inside each triangle): (what lies above, what lies below, the cut edges of the upper part)."""
    up, down, edge = [], [], []; v = f(T)
    for t, k in zip(T, v):
        if (k >= 0).all(): up.append(t); continue
        if (k <= 0).all(): down.append(t); continue
        a, b, cut = [], [], []
        for i in range(3):
            j = (i + 1) % 3; p, q, s, e = t[i], t[j], k[i], k[j]; (a if s >= 0 else b).append(p)
            if s * e < 0: m = p + (q - p) * (s / (s - e)); a.append(m); b.append(m); cut.append((m, s >= 0))
        for poly, out in ((a, up), (b, down)): out += [np.array([poly[0], poly[i], poly[i + 1]]) for i in range(1, len(poly) - 1)]
        if len(cut) == 2: edge.append([c[0] for c in sorted(cut, key=lambda c: not c[1])])
    g = lambda l: np.array(l) if l else np.zeros((0, 3, 11)); return g(up), g(down), np.array(edge) if edge else np.zeros((0, 2, 11))


def along(T, axis, knots):
    """Cuts at every knot of a jagged line, so that the line is straight inside each triangle."""
    for k in knots: a, b, _ = clip(T, lambda t: t[..., axis] - k); T = np.concatenate([a, b])
    return T


def jagged(T, axis, line):
    """Splits along a jagged line: other axis = line(axis)."""
    u, v = np.array(line, float).T; T = along(T, axis, u[(u > T[..., axis].min()) & (u < T[..., axis].max())])
    def f(t):
        m = t[..., axis].mean(1); i = np.clip(np.searchsorted(u, m) - 1, 0, len(u) - 2); s = (v[i + 1] - v[i]) / (u[i + 1] - u[i]); return t[..., 1 - axis] - (v[i][:, None] + s[:, None] * (t[..., axis] - u[i][:, None]))
    return clip(T, f)


def bits():
    r = np.random.default_rng(3); SRC = [(corners("shield_riot", "gb_hard"), "gb_hard"), (np.concatenate([corners("fp_shield", "fp_shield"), corners("fp_shield_crack2", "fp_shield")]), "fp_shield")]; print("shield", *(len(t) for t, _ in SRC), "triangles")
    def line(a, b, ka, kb, n, wild): t = np.linspace(0, 1, n); t[1:-1] += r.uniform(-.3, .3, n - 2) / n; y = ka + (kb - ka) * t; y[1:-1] += r.uniform(.4, 1, n - 2) * np.where(np.arange(n - 2) % 2, 1, -1) * wild; return np.stack([a + (b - a) * t, y], 1)
    side = np.concatenate([line(-330, -176, 602, 548, 6, 13), line(176, 330, 476, 418, 6, 14)]); above = line(590, 710, 26, 74, 6, 9); below = line(-330, 330, 96, -92, 14, 24); four = []
    for T, _ in SRC: top, rest, e1 = jagged(T, 0, side); right, left, e2 = jagged(top, 1, above); mid, low, e3 = jagged(rest, 0, below); four.append(((left, (e1, e2)), (right, (e1, e2)), (mid, (e1, e3)), (low, (e3,))))
    for i, (part, edges) in enumerate(four[0]):
        P = part[..., :3]; c = (P.reshape(-1, 3).min(0) + P.reshape(-1, 3).max(0)) / 2; box = (P.reshape(-1, 3).min(0) - 1, P.reshape(-1, 3).max(0) + 1); own = []
        # the torn edge: a strip through the thickness of the plate, bare metal. Both faces of the plate have been cut, so every edge on the front gets a wall to the back
        for e in edges:
            m = e[..., :3].mean(1); n = e[..., 3:6].mean(1); ok = ((m > box[0]) & (m < box[1])).all(1) & (n[:, 2] < -.5); own.append(e[ok])
        E = np.concatenate(own) if own else np.zeros((0, 2, 11)); a, b = E[:, 0, :3], E[:, 1, :3]; deep = np.array([0, 0, 9.0]); W = np.concatenate([np.stack([a, b, b + deep], 1), np.stack([a, b + deep, a + deep], 1)]) if len(E) else np.zeros((0, 3, 3)); W = np.concatenate([W, W[:, ::-1]]) if len(W) else W
        def pack(P, N, uv, col, mat):
            A = np.concatenate([P, N, col], -1).reshape(-1, 9); _, at, back = np.unique(np.round(A * [50, 50, 50, 200, 200, 200, 60, 60, 60]), axis=0, return_index=True, return_inverse=True); A = A[at]; k = len(A)          # corners that are the same point become one
            return dict(P=(A[:, :3] - c) * 1e-3, N=A[:, 3:6], F=back.reshape(-1, 3), uv=uv, J=np.zeros((k, 4), np.uint8), W=np.tile([1.0, 0, 0, 0], (k, 1)), col=A[:, 6:9], mats=mat)
        parts = []
        for (_, mat), those in zip(SRC, four):
            q = those[i][0]
            if len(q): N = q[..., 3:6]; parts.append(pack(q[..., :3], N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9), q[..., 6:8], q[..., 8:11], mat))
        if len(W): n = np.cross(W[:, 1] - W[:, 0], W[:, 2] - W[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); parts.append(pack(W, np.repeat(n[:, None], 3, 1), W[..., :2] * .01, np.ones_like(W), "fp_torn"))
        BW.mesh(f"fp_shield_bit{i + 1}", [(1e9, parts)], sockets=[("home", -1, c * 1e-3, (0, 0, 0, 1))]); print("   middle", np.round(c), "size", np.round(box[1] - box[0]), "torn edges", len(E))
