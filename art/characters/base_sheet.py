"""Black Friday - the drawing board for character textures: one atlas in metres, with tools that sew, cut and pad on it.

Sheet(atlas, parts, N)       knows for every texel which quad of which cage it belongs to, and the fine surface behind it
  at(part, group, col, row)  atlas position of a cage coordinate            line(part, group, [(col, row), ..])   path along the cage
  stroke / stitch / panel / pucker ...   add to the height map (metres) and to the paint masks
All strokes are limited to the island they start on. Used by base_bake.py; the outfit artist can use it for other garments.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "char_base", "numba")); os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
import numba as nb, cv2
nb.set_num_threads(6)
SRC = os.path.join(HERE, "base_src")


@nb.njit(cache=True)
def _raster(uv, N, tol):
    """Quad index and position inside the quad (s to the second corner, t to the fourth) for every texel centre. uv in texels, y down."""
    qi = -np.ones((N, N), np.int32); st = np.zeros((N, N, 2), np.float32); best = np.full((N, N), 1e9, np.float32)
    for q in range(len(uv)):
        a, b, c, d = uv[q, 0], uv[q, 1], uv[q, 2], uv[q, 3]; x0, x1 = min(a[0], b[0], c[0], d[0]) - tol, max(a[0], b[0], c[0], d[0]) + tol; y0, y1 = min(a[1], b[1], c[1], d[1]) - tol, max(a[1], b[1], c[1], d[1]) + tol
        ls = .5 * (np.hypot(b[0] - a[0], b[1] - a[1]) + np.hypot(c[0] - d[0], c[1] - d[1])) + 1e-6; lt = .5 * (np.hypot(d[0] - a[0], d[1] - a[1]) + np.hypot(c[0] - b[0], c[1] - b[1])) + 1e-6
        for y in range(max(0, int(y0)), min(N, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(N, int(x1) + 1)):
                px, py = x + .5, y + .5; s, t = .5, .5
                for _ in range(7):
                    fx = (1 - s) * (1 - t) * a[0] + s * (1 - t) * b[0] + s * t * c[0] + (1 - s) * t * d[0] - px; fy = (1 - s) * (1 - t) * a[1] + s * (1 - t) * b[1] + s * t * c[1] + (1 - s) * t * d[1] - py
                    sx = (1 - t) * (b[0] - a[0]) + t * (c[0] - d[0]); sy = (1 - t) * (b[1] - a[1]) + t * (c[1] - d[1]); tx = (1 - s) * (d[0] - a[0]) + s * (c[0] - b[0]); ty = (1 - s) * (d[1] - a[1]) + s * (c[1] - b[1]); D = sx * ty - sy * tx
                    if abs(D) < 1e-9: s, t = s + .01, t - .013; continue
                    s -= max(-.6, min(.6, (fx * ty - fy * tx) / D)); t -= max(-.6, min(.6, (sx * fy - sy * fx) / D))
                o = max(max(-s, s - 1) * ls, max(-t, t - 1) * lt)
                if o < tol and max(o, 0.) < best[y, x]: best[y, x] = max(o, 0.); qi[y, x] = q; st[y, x, 0] = min(max(s, 0.), 1.); st[y, x, 1] = min(max(t, 0.), 1.)
    return qi, st, best


@nb.njit(parallel=True, cache=True)
def _sample(qi, st, G, A):
    """Bilinear value of a per fine point attribute."""
    N = qi.shape[0]; S = G.shape[1] - 1; C = A.shape[1]; out = np.zeros((N, N, C), np.float32)
    for y in nb.prange(N):
        for x in range(N):
            q = qi[y, x]
            if q < 0: continue
            s, t = st[y, x, 0] * S, st[y, x, 1] * S; j, i = min(int(s), S - 1), min(int(t), S - 1); s -= j; t -= i; a, b, c, d = G[q, i, j], G[q, i, j + 1], G[q, i + 1, j + 1], G[q, i + 1, j]
            for k in range(C): out[y, x, k] = (A[a, k] * (1 - s) + A[b, k] * s) * (1 - t) + (A[d, k] * (1 - s) + A[c, k] * s) * t
    return out


@nb.njit(parallel=True, cache=True, fastmath=True)
def _polydist(P, x0, y0, w, h, closed):
    """Distance to a polyline for a window of texels: distance, position along it, side (+ = left when walking, y down: right on screen)."""
    n = len(P); m = n if closed else n - 1; L = np.zeros(n + 1)
    for i in range(m): j = (i + 1) % n; L[i + 1] = L[i] + np.hypot(P[j, 0] - P[i, 0], P[j, 1] - P[i, 1])
    D = np.empty((h, w), np.float32); A = np.empty((h, w), np.float32); S = np.empty((h, w), np.float32)
    for yy in nb.prange(h):
        for xx in range(w):
            px, py = x0 + xx + .5, y0 + yy + .5; bd, ba, bs = 1e18, 0., 1.
            for i in range(m):
                j = (i + 1) % n; ex, ey = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1]; l2 = ex * ex + ey * ey
                if l2 < 1e-12: continue
                t = ((px - P[i, 0]) * ex + (py - P[i, 1]) * ey) / l2; t = 0. if t < 0 else 1. if t > 1 else t; dx, dy = px - P[i, 0] - t * ex, py - P[i, 1] - t * ey; d = dx * dx + dy * dy
                if d < bd: bd = d; ba = L[i] + t * np.sqrt(l2); bs = 1. if ex * dy - ey * dx > 0 else -1.
            D[yy, xx] = np.sqrt(bd); A[yy, xx] = ba; S[yy, xx] = bs
    return D, A, S


@nb.njit(parallel=True, cache=True)
def _inside(P, x0, y0, w, h):
    M = np.zeros((h, w), np.bool_); n = len(P)
    for yy in nb.prange(h):
        for xx in range(w):
            px, py = x0 + xx + .5, y0 + yy + .5; c = False
            for i in range(n):
                j = (i + 1) % n
                if (P[i, 1] > py) != (P[j, 1] > py) and px < (P[j, 0] - P[i, 0]) * (py - P[i, 1]) / (P[j, 1] - P[i, 1]) + P[i, 0]: c = not c
            M[yy, xx] = c
    return M


def noise2(N, scale, seed, octaves=1, ax=1., ay=1.):
    """Smooth random field, about -1..1; scale = feature size in texels."""
    r = np.random.RandomState(seed); out = np.zeros((N, N), np.float32); amp, tot = 1., 0.
    for o in range(octaves):
        nx, ny = max(4, int(N / (scale * ax) * 2 ** o) + 3), max(4, int(N / (scale * ay) * 2 ** o) + 3); out += amp * cv2.resize(r.randn(ny, nx).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); tot += amp * amp; amp *= .5
    return out / np.sqrt(tot) * .9


smooth = lambda x: x * x * (3 - 2 * x)
clip01 = lambda x: np.clip(x, 0, 1)


WRAP = {"boot": 20, "hood": 32, "trousers": 24, "shirt": 40, "sole": 22}                             # columns after which a ring closes


class Sheet:
    def __init__(s, parts, N=4096, tol=6.):
        s.N = N; U = np.load(f"{SRC}/uv.npz"); s.parts = {}; uv, G, X, own = [], [], [], []; nq = nx = ni = 0
        for n in parts:
            d = dict(np.load(f"{SRC}/{n}.npz")); u = U[f"{n}_uv"].astype(np.float64); u = np.stack([u[..., 0] * N, (1 - u[..., 1]) * N], -1); S = d["G"].shape[1] - 1; isl = U[f"{n}_isl"]
            s.parts[n] = dict(d=d, uv=u, m=float(U[f"{n}_m"]) / N, q0=nq, isl=isl + ni, i0=ni, S=S); nq += len(u); ni += isl.max() + 1
        s.qi = -np.ones((N, N), np.int32); s.st = np.zeros((N, N, 2), np.float32); best = np.full((N, N), 1e9, np.float32); s.part = -np.ones((N, N), np.int8); s.names = list(parts)
        for k, n in enumerate(parts):
            p = s.parts[n]; q, st, b = _raster(p["uv"], N, tol); m = b < best; s.qi[m] = q[m]; s.st[m] = st[m]; best[m] = b[m]; s.part[m & (q >= 0)] = k
        s.cover = best <= .5; s.near = best < 1e8; own = -np.ones((N, N), np.int16)
        for k, n in enumerate(parts): p = s.parts[n]; m = s.part == k; own[m] = p["isl"][s.qi[m]]
        src = (own < 0).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(src == 0); s.fy, s.fx = np.zeros(lab.max() + 1, np.int32), np.zeros(lab.max() + 1, np.int32); s.fy[lab[ys, xs]] = ys; s.fx[lab[ys, xs]] = xs; s.lab = lab; s.own = own[s.fy[lab], s.fx[lab]]
        s.h = np.zeros((N, N), np.float32); s.big = np.zeros((N, N), np.float32); s.mask = {}; s.mm = np.zeros((N, N), np.float32)
        for k, n in enumerate(parts): s.mm[np.isin(s.own, np.unique(s.parts[n]["isl"]))] = s.parts[n]["m"]

    # ---- places
    def m(s, name):
        if name not in s.mask: s.mask[name] = np.zeros((s.N, s.N), np.float32)
        return s.mask[name]

    def at(s, part, grp, col, row):
        """Texel position of a cage coordinate (fractions allowed, a little outside the cage too)."""
        p = s.parts[part]; d = p["d"]; rc = d["rc"]; key = ("sel", grp)
        if key not in p: p[key] = np.flatnonzero(np.ones(len(rc), bool) if grp is None else d["grp"] == grp if "grp" in d else np.char.startswith(d["qtag"], grp))
        idx = p[key]; c0, r0 = rc[idx][:, :, 0], rc[idx][:, :, 1]; lo_c, hi_c, lo_r, hi_r = c0.min(1), c0.max(1), r0.min(1), r0.max(1)
        over = lambda c: np.maximum(np.maximum(lo_c - c, c - hi_c), 0) + np.maximum(np.maximum(lo_r - row, row - hi_r), 0)
        if part in WRAP: W = WRAP[part]; col = min((col, col + W, col - W), key=lambda c: over(c).min())
        o = over(col); q = idx[int(np.argmin(o))]; r = rc[q]; u = p["uv"][q]; A = np.c_[np.ones(4), r[:, 0], r[:, 1], r[:, 0] * r[:, 1]]
        w = np.linalg.lstsq(A, u, rcond=None)[0]; return np.array([1, col, row, col * row]) @ w

    def frame(s, part, grp, col, row):
        """Position and unit directions of +column and +row in texels, and metres per texel."""
        e = .25; p = s.at(part, grp, col, row); a = s.at(part, grp, col + e, row) - s.at(part, grp, col - e, row); b = s.at(part, grp, col, row + e) - s.at(part, grp, col, row - e); b = b / np.linalg.norm(b); a = a / np.linalg.norm(a); a = a - b * (a @ b); return p, a / np.linalg.norm(a), b, s.parts[part]["m"]

    def line(s, part, grp, pts, n=8, round_=.006):
        """Path through cage coordinates, sampled finely; returns texel positions."""
        out = []
        for (c0, r0), (c1, r1) in zip(pts[:-1], pts[1:]): k = max(2, int(np.hypot(c1 - c0, r1 - r0) * n)); out += [s.at(part, grp, c0 + (c1 - c0) * i / k, r0 + (r1 - r0) * i / k) for i in range(k)]
        return s.soft(np.array(out + [s.at(part, grp, *pts[-1])]), round_ / s.parts[part]["m"])

    def soft(s, P, sig):
        """Even spacing, corners rounded over sig texels; both ends stay where they are."""
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        if d[-1] < 6 or sig <= 0: return P
        n = max(8, int(d[-1] / 3)); t = np.linspace(0, d[-1], n); Q = np.stack([np.interp(t, d, P[:, k]) for k in (0, 1)], 1); k = min(int(sig / (d[-1] / n) * 3) + 1, n - 1); w = np.exp(-.5 * (np.arange(-k, k + 1) * d[-1] / n / sig) ** 2); w /= w.sum(); E = np.concatenate([2 * Q[0] - Q[k:0:-1], Q, 2 * Q[-1] - Q[-2:-k - 2:-1]]); return np.stack([np.convolve(E[:, k_], w, "valid") for k_ in (0, 1)], 1)

    def shape(s, part, grp, col, row, pts, turn=0.):
        """Outline given in metres (x along +column, y along +row) around a cage coordinate -> texels."""
        p, a, b, m = s.frame(part, grp, col, row); c, t = np.cos(turn), np.sin(turn); P = np.asarray(pts, float) @ np.array([[c, t], [-t, c]]); return p + (P[:, :1] * a + P[:, 1:] * b) / m

    # ---- drawing
    def window(s, P, pad): lo = np.maximum(np.floor(P.min(0) - pad).astype(int), 0); hi = np.minimum(np.ceil(P.max(0) + pad).astype(int), s.N); return lo[0], lo[1], max(1, hi[0] - lo[0]), max(1, hi[1] - lo[1])

    def isle(s, P, x0, y0, w, h):
        c = P[len(P) // 2]; i = np.clip(P.astype(int), 0, s.N - 1); o = s.own[i[:, 1], i[:, 0]]; v, n = np.unique(o, return_counts=True); return s.own[y0:y0 + h, x0:x0 + w] == v[np.argmax(n)]

    def dist(s, P, reach, m, closed=False):
        """Window around a path: slice, distance (m), position along (m), side, allowed texels."""
        x0, y0, w, h = s.window(P, reach / m + 2); D, A, S = _polydist(np.ascontiguousarray(P, np.float64), x0, y0, w, h, closed); return (slice(y0, y0 + h), slice(x0, x0 + w)), D * m, A * m, S, s.isle(P, x0, y0, w, h)

    def stroke(s, P, m, width, height, soft=.5, off=0., closed=False, big=False, mask=None, val=1., taper=0.):
        """Ridge (height > 0) or groove along a path; off shifts it to the side (m). soft = share of the half width that slopes."""
        r = width / 2; sl, D, A, S, ok = s.dist(P, abs(off) + r + .002, m, closed); d = np.abs(D * S - off) if off else D; f = smooth(clip01((r - d) / (r * soft + 1e-9))) * ok; f = f * np.maximum(np.sin(np.pi * np.clip(A / max(A.max(), 1e-9), 0, 1)), 0) ** taper if taper else f; t = s.big if big else s.h; t[sl] += height * f
        if mask: M = s.m(mask)[sl]; np.maximum(M, f * val, out=M)
        return f

    def stitch(s, P, m, off=0., pitch=.0042, length=.0030, width=.0011, height=.00040, dip=.00035, closed=False, mask="stitch"):
        """A row of thread, sunk a little into the cloth."""
        sl, D, A, S, ok = s.dist(P, abs(off) + .004, m, closed); d = D * S - off; ph = np.mod(A, pitch); on = smooth(clip01((length / 2 - np.abs(ph - pitch / 2)) / .0007 + .5)); th = np.exp(-(d / (width * .5)) ** 2 * 1.2); s.h[sl] += ok * (height * th * on - dip * np.exp(-(d / .0013) ** 2)); M = s.m(mask)[sl]; np.maximum(M, ok * th * on, out=M)

    def pucker(s, P, m, amp=.0006, wave=.009, reach=.012, off=0., seed=1, closed=False, side=0):
        """Little gathers that a seam pulls into the cloth."""
        sl, D, A, S, ok = s.dist(P, abs(off) + reach * 2.2, m, closed); d = D * S - off; r = np.random.RandomState(seed); n = int(A.max() / wave * 2) + 8; k = r.uniform(-1, 1, n); x = A / wave * 2; i = np.clip(x.astype(int), 0, n - 2); t = smooth(np.clip(x - i, 0, 1)); w = k[i] * (1 - t) + k[i + 1] * t; w = w * smooth(clip01(np.minimum(A, A.max() - A) / (.8 * wave))) if closed else w; k2 = r.uniform(.4, 1.6, n);          # closed: calm where the end meets the start, else a cut shows there
        rr = reach * (k2[i] * (1 - t) + k2[i + 1] * t)
        f = np.exp(-np.abs(d) / rr) * smooth(clip01(2.15 - np.abs(d) / reach)); f = f * (d * side >= 0) if side else f; s.h[sl] += ok * amp * w * f

    def panel(s, P, m, thick, edge=.0010, puff=0., puff_r=.02, big=False, mask=None, val=1., inset=0., sub=False, cover=False):
        """Closed outline of cloth laid on top: thickness, rounded edge, cushion (puff)."""
        x0, y0, w, h = s.window(P, 3); D, A, S = _polydist(np.ascontiguousarray(P, np.float64), x0, y0, w, h, True); I = _inside(np.ascontiguousarray(P, np.float64), x0, y0, w, h) & s.isle(P, x0, y0, w, h); d = D * m - inset; I = I & (d > 0); f = smooth(clip01(d / edge)) * I; sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        if cover: s.h[sl] *= 1 - f; [np.multiply(s.mask[k][sl], 1 - f, out=s.mask[k][sl]) for k in ("stitch", "patch", "velcro") if k in s.mask]
        t = s.big if big else s.h; t[sl] += thick * f + puff * (1 - np.exp(-np.maximum(d, 0) / puff_r)) * I
        if mask:
            M = s.m(mask)[sl]
            if sub: np.minimum(M, 1 - f * val, out=M)
            else: np.maximum(M, f * val, out=M)
        return sl, f, d, I

    def seam(s, P, m, kind="flat", closed=False, seed=1, puck=1.):
        """Usual seams: flat = felled seam with two stitch rows, edge = one row beside an edge, over = overlock ridge."""
        if kind == "flat": s.stroke(P, m, .0090, .0007, soft=.35, closed=closed); s.stroke(P, m, .0014, -.0006, soft=1., off=.0045, closed=closed); [s.stitch(P, m, off=o, closed=closed) for o in (-.0032, .0032)]; s.pucker(P, m, .00055 * puck, seed=seed, closed=closed)
        if kind == "edge": s.stroke(P, m, .0014, -.0006, soft=1., closed=closed); s.stitch(P, m, off=.0032, closed=closed); s.pucker(P, m, .0005 * puck, seed=seed, closed=closed)
        if kind == "plain": s.stroke(P, m, .0018, -.0008, soft=1., closed=closed); s.pucker(P, m, .0006 * puck, seed=seed, closed=closed)

    # ---- results
    def sample(s, field, fill=True):
        """Atlas image of a per fine point attribute: field(part) -> (points, channels)."""
        out = None
        for k, n in enumerate(s.names):
            p = s.parts[n]; a = np.ascontiguousarray(field(n), np.float32); q = np.where(s.part == k, s.qi, -1).astype(np.int32); r = _sample(q, s.st, p["d"]["G"], a if a.ndim == 2 else a[:, None]); out = r if out is None else np.where((s.part == k)[..., None], r, out)
        return s.fill(out) if fill else out

    def finish(s):
        """Softens the padding a little (no hard ridges) without mixing islands."""
        w = s.near.astype(np.float32); k = lambda a: cv2.GaussianBlur(a, (0, 0), 2.2 * s.N / 4096); s.big = np.where(s.near, k(s.big * w) / np.maximum(k(w), 1e-3), 0).astype(np.float32); s.big = s.fill(s.big); s.h = s.fill(s.h)

    def fill(s, a): return a[s.fy[s.lab], s.fx[s.lab]]

    def points(s, part, img):
        """Value of an atlas image at every fine point of a part (mean over the quads that share it)."""
        p = s.parts[part]; G = p["d"]["G"]; S = p["S"]; t = np.arange(S + 1) / S; u, v = np.meshgrid(t, t); c = p["uv"]; e = 1e-3; u, v = np.clip(u, e, 1 - e)[None, ..., None], np.clip(v, e, 1 - e)[None, ..., None]; xy = c[:, 0, None, None] * (1 - u) * (1 - v) + c[:, 1, None, None] * u * (1 - v) + c[:, 2, None, None] * u * v + c[:, 3, None, None] * (1 - u) * v
        val = cv2.remap(img, (xy[..., 0].reshape(-1, S + 1) - .5).astype(np.float32), (xy[..., 1].reshape(-1, S + 1) - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1); n = len(p["d"]["X"]); return np.bincount(G.reshape(-1), val, n) / np.maximum(np.bincount(G.reshape(-1), minlength=n), 1)
