"""One texture sheet for many small pieces: packing, baking from fine meshes, painting. All on the processor.

Piece(name, low, high, paint)     low: Mesh with UV in metres, high: (V, F) or Mesh, paint(c): function that colors one island (see Island)
pack(pieces, N)                   places all islands; bake(pieces, out, N) writes <out>_a/_n/_orm.png; the final UVs are in piece.uv (faces, 3, 2), v up
"""
import os, sys, time, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import gp_work
import numba as nb, cv2
import rays
from shapes import Mesh, V3, unit, sm
clip01 = lambda x: np.clip(x, 0, 1)
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex")


# ================================================================ noise in space (no seams between islands)
@nb.njit(parallel=True, cache=True, fastmath=True)
def _noise(P, f, seed, octv):
    n = len(P); out = np.empty(n, np.float32)
    for i in nb.prange(n):
        s, a, k = 0., 1., f
        for o in range(octv):
            x, y, z = P[i, 0] * k + 37.1 * o, P[i, 1] * k + 11.7 * o, P[i, 2] * k + 5.3 * o; xi, yi, zi = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); fx, fy, fz = x - xi, y - yi, z - zi; u, v, w = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10); r = 0.
            for c in range(8):
                cx, cy, cz = c & 1, (c >> 1) & 1, (c >> 2) & 1; h = ((xi + cx) * 374761393 + (yi + cy) * 668265263 + (zi + cz) * 1274126177 + seed * 2246822519 + o * 97) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h ^= h >> 16; g = h % 12; dx, dy, dz = fx - cx, fy - cy, fz - cz
                p = dx if g < 8 else dy; q = dy if g < 4 else (dx if g == 12 or g == 14 else dz); d = (p if h & 16 else -p) + (q if h & 32 else -q); r += d * (u if cx else 1 - u) * (v if cy else 1 - v) * (w if cz else 1 - w)
            s += a * r; a *= .5; k *= 2.03
        out[i] = s * 1.25
    return out


def noise(P, scale, seed=1, octaves=3): sh = P.shape[:-1]; return _noise(np.ascontiguousarray(P.reshape(-1, 3), np.float64), 1. / scale, int(seed), octaves).reshape(sh)


@nb.njit(parallel=True, cache=True, fastmath=True)
def _pdist(U, P, closed):
    """Distance to a path, position along it, side."""
    h, w = U.shape[:2]; n = len(P); m = n if closed else n - 1; L = np.zeros(n + 1); D = np.empty((h, w), np.float32); A = np.empty((h, w), np.float32); S = np.empty((h, w), np.float32)
    for i in range(m): j = (i + 1) % n; L[i + 1] = L[i] + np.hypot(P[j, 0] - P[i, 0], P[j, 1] - P[i, 1])
    for y in nb.prange(h):
        for x in range(w):
            px, py = U[y, x, 0], U[y, x, 1]; bd, ba, bs = 1e18, 0., 1.
            for i in range(m):
                j = (i + 1) % n; ex, ey = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1]; l2 = ex * ex + ey * ey
                if l2 < 1e-16: continue
                t = ((px - P[i, 0]) * ex + (py - P[i, 1]) * ey) / l2; t = 0. if t < 0 else 1. if t > 1 else t; dx, dy = px - P[i, 0] - t * ex, py - P[i, 1] - t * ey; d = dx * dx + dy * dy
                if d < bd: bd = d; ba = L[i] + t * np.sqrt(l2); bs = 1. if ex * dy - ey * dx > 0 else -1.
            D[y, x] = np.sqrt(bd); A[y, x] = ba; S[y, x] = bs
    return D, A, S


@nb.njit(cache=True, fastmath=True)
def _raster(uv, w, h, tol):
    """Triangle and position in it for every texel; a texel just outside belongs to the closest triangle. uv in texels, y down."""
    tri = -np.ones((h, w), np.int32); bc = np.zeros((h, w, 2), np.float32); best = np.full((h, w), 1e9, np.float32)
    for t in range(len(uv)):
        a, b, c = uv[t, 0], uv[t, 1], uv[t, 2]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        x0, x1 = min(a[0], b[0], c[0]) - tol, max(a[0], b[0], c[0]) + tol; y0, y1 = min(a[1], b[1], c[1]) - tol, max(a[1], b[1], c[1]) + tol; h0 = abs(D) / (np.hypot(c[0] - b[0], c[1] - b[1]) + 1e-9); h1 = abs(D) / (np.hypot(c[0] - a[0], c[1] - a[1]) + 1e-9); h2 = abs(D) / (np.hypot(b[0] - a[0], b[1] - a[1]) + 1e-9)
        for y in range(max(0, int(y0)), min(h, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(w, int(x1) + 1)):
                px, py = x + .5 - a[0], y + .5 - a[1]; v = (px * (c[1] - a[1]) - (c[0] - a[0]) * py) / D; q = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / D; u = 1 - v - q; o = max(-u * h0, -v * h1, -q * h2, 0.)
                if o < tol and o < best[y, x]:
                    best[y, x] = o; u, v, q = max(u, 0.), max(v, 0.), max(q, 0.); s = u + v + q; tri[y, x] = t; bc[y, x, 0] = v / s; bc[y, x, 1] = q / s
    return tri, bc, best


# ================================================================ pieces and packing
class Piece:
    """reach: how far outside and inside the low mesh the fine surface may lie. occ: other meshes that shade this one. frame: (3x3, origin) of the piece's own space for painting (c.L)."""
    def __init__(s, name, low, high=None, paint=None, dens=1., reach=(.006, .008), occ=(), ao=.045, frame=None, seed=None, **info):
        s.name, s.low, s.paint, s.dens, s.reach, s.occ, s.ao, s.frame, s.info = name, low, paint, dens, reach, list(occ), ao, frame, info; h = high if high is not None else low; s.high = (h.V, h.F) if isinstance(h, Mesh) else h; s.seed = seed if seed is not None else zlib.crc32(name.encode()) % 9973; s.isl = chart_ids(s.low); s.uv = None


def chart_ids(m):
    """Island number of every triangle: triangles hang together where they share an edge on the texture."""
    F, U = m.F, np.round(m.UV * 1e6).astype(np.int64); n = len(F); par = np.arange(n); e = {}
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in range(n):
        for i in range(3):
            j = (i + 1) % 3; a, b = (int(F[t, i]), *U[t, i].tolist()), (int(F[t, j]), *U[t, j].tolist()); k = (a, b) if a < b else (b, a)
            if k in e: par[f(t)] = f(e[k])
            else: e[k] = t
    r = np.array([f(i) for i in range(n)]); return np.unique(r, return_inverse=True)[1]


@nb.njit(cache=True)
def _place(occ, px, py, w, h, n):
    """First free spot from the bottom row up."""
    for y in range(0, n - h + 1):
        for x in range(0, n - w + 1):
            ok = True
            for k in range(len(px)):
                if occ[y + py[k], x + px[k]]: ok = False; break
            if ok: return y, x
    return -1, -1


def _mask(uv, cell):
    """Cells of the packing grid an island touches."""
    lo = uv.reshape(-1, 2).min(0); u = (uv - lo) / cell + 1.; w, h = (np.ceil(u.reshape(-1, 2).max(0)).astype(int) + 1).tolist(); t, _, b = _raster(u.astype(np.float64), w, h, 1.05); return (b <= .80), lo


def pack(pieces, N=4096, n=1024, fill=.82, margin=1):
    """Finds the largest common scale at which all islands fit; sets piece.place = {island: (turn, x, y)}, piece.scale = texels per metre."""
    isl = [(p, k, p.low.UV[p.isl == k] * p.dens) for p in pieces for k in range(p.isl.max() + 1)]; area = lambda u: .5 * np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1])).sum(); tot = sum(area(u) for _, _, u in isl); rs = np.random.RandomState(1)
    while True:
        cell = np.sqrt(tot / fill) / n; items = []
        for p, k, u in isl: e = np.ptp(u.reshape(-1, 2), axis=0); items.append((max(e) * 1.0 + .3 * min(e), p, k, u))
        items.sort(key=lambda x: -x[0]); occ = np.zeros((n, n), np.bool_); occ[:margin] = occ[-margin:] = True; occ[:, :margin] = occ[:, -margin:] = True; pos = []; ok = True
        for _, p, k, u in items:
            best = None
            for q in range(4):
                c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]; r = u @ np.array([[c, s], [-s, c]]); m, lo = _mask(r, cell); h, w = m.shape
                if h > n or w > n: continue
                ys, xs = np.nonzero(m); o = rs.permutation(len(ys)); y, x = _place(occ, xs[o], ys[o], w, h, n)
                if y >= 0 and (best is None or (y + h, x) < best[0]): best = ((y + h, x), q, x, y, m, lo)
            if best is None: ok = False; break
            _, q, x, y, m, lo = best; pos.append((p, k, q, x, y, lo)); mm = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0 if margin else m; occ[y:y + m.shape[0], x:x + m.shape[1]] |= mm
        if ok: break
        fill *= .965
    texel = N / n / cell
    for p in pieces: p.scale = texel * p.dens; p.uv = np.zeros_like(p.low.UV); p.win = {}
    for p, k, q, x, y, lo in pos:
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]; t = p.isl == k; r = p.low.UV[t] * p.dens @ np.array([[c, s], [-s, c]]); p.uv[t] = ((r - lo) / cell + 1. + (x, y)) / n
    print(f"packed {len(isl)} islands of {len(pieces)} pieces, {fill * 100:.0f} % used, {1000 / texel * N / 2048:.2f} mm per texel at 2048", flush=True); return texel


# ================================================================ one island while it is painted
class Island:
    """Everything as pictures (h, w, ...) of this island: P place in space, L place in the piece's own frame, U metres on the unrolled piece, N normal, nl normal of the low mesh, ao, curv (1/m, > 0 on edges).
    To fill by paint(): h height (m), col linear color, rough, metal, tint (alpha)."""
    def __init__(s, piece, k, m): s.p, s.k, s.m, s.name, s.seed = piece, k, m, piece.name, piece.seed

    def n(s, scale, seed=0, oct=3): return noise(s.P, scale, s.seed + seed, oct)

    def nl_(s, scale, seed=0, oct=3): return noise(s.L, scale, s.seed + seed, oct)

    def fill(s, col, rough=.8, metal=0.): s.col[...] = col; s.rough[...] = rough; s.metal[...] = metal

    def put(s, m, col=None, rough=None, metal=None, tint=None):
        m = clip01(m).astype(np.float32)
        if col is not None: s.col += (np.asarray(col, np.float32) - s.col) * m[..., None]
        if rough is not None: s.rough += (np.asarray(rough, np.float32) - s.rough) * m
        if metal is not None: s.metal += (np.asarray(metal, np.float32) - s.metal) * m
        if tint is not None: s.tint += (tint - s.tint) * m

    def mul(s, m, k): s.col *= (1 + clip01(m) * (np.asarray(k, np.float32) - 1))[..., None] if np.ndim(k) == 0 else 1 + clip01(m)[..., None] * (np.asarray(k, np.float32) - 1)

    # -------- drawing on the unrolled piece (metres), or on any other pair of coordinates X
    def path(s, pts, closed=False, X=None): return _pdist(np.ascontiguousarray(s.U if X is None else X, np.float64), np.ascontiguousarray(np.asarray(pts, float)), closed)

    def stroke(s, pts, width, height=0., soft=.5, off=0., closed=False, X=None):
        """Ridge or groove along a path; returns its mask."""
        D, A, S = s.path(pts, closed, X); d = np.abs(D * S - off) if off else D; r = width / 2; f = sm((r - d) / (r * soft + 1e-9)); s.h += height * f; return f

    def stitch(s, pts, off=0., pitch=.0042, length=.0030, width=.0012, height=.0004, dip=.0005, closed=False, X=None, col=None):
        D, A, S = s.path(pts, closed, X); d = D * S - off; ph = np.mod(A, pitch); on = sm((length / 2 - np.abs(ph - pitch / 2)) / .0007 + .5); th = np.exp(-(d / (width * .5)) ** 2 * 1.2); s.h += height * th * on - dip * np.exp(-(d / .0014) ** 2); m = th * on
        if col is not None: s.put(m * .85, col)
        return m

    def box(s, cx, cy, w, h, r=.001, soft=.0004, X=None):
        """Mask of a rounded rectangle."""
        U = s.U if X is None else X; q = np.stack([np.abs(U[..., 0] - cx) - w / 2 + r, np.abs(U[..., 1] - cy) - h / 2 + r], -1); d = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r; return sm(.5 - d / (2 * soft))

    def disc(s, cx, cy, r, soft=.0004, X=None): U = s.U if X is None else X; return sm(.5 - (np.hypot(U[..., 0] - cx, U[..., 1] - cy) - r) / (2 * soft))

    def image(s, img, cx, cy, w, angle=0., X=None, flip=False):
        """Picture laid on the piece: (h, w, channels) in 0..1, first row on top; returns it and a mask."""
        U = s.U if X is None else X; a = np.radians(angle); x, y = U[..., 0] - cx, U[..., 1] - cy; x, y = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); ih, iw = img.shape[:2]; h = w * ih / iw; x = -x if flip else x; u, v = (x / w + .5) * iw - .5, (.5 - y / h) * ih - .5; k = max(1., s.m * iw / w * .8); im = cv2.GaussianBlur(img.astype(np.float32), (0, 0), k * .5) if k > 1.2 else img.astype(np.float32); r = cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = (np.abs(x) < w / 2) & (np.abs(y) < h / 2); return (r if r.ndim == 3 else r[..., None]), m.astype(np.float32)

    def blur(s, a, metres): sg = metres / s.m; w = s.near.astype(np.float32); return cv2.GaussianBlur(a * w, (0, 0), sg) / np.maximum(cv2.GaussianBlur(w, (0, 0), sg), 1e-3) if sg > .3 else a


def _curvature(N, P, near, st):
    """Bend of the surface from differences between neighbours, 1/m."""
    out = np.zeros(N.shape[:2], np.float32); w = np.zeros(N.shape[:2], np.float32)
    for ax in (0, 1):
        a = np.roll(N, -st, ax) - np.roll(N, st, ax); p = np.roll(P, -st, ax) - np.roll(P, st, ax); ok = near & np.roll(near, st, ax) & np.roll(near, -st, ax); l2 = (p * p).sum(-1); q = (a * p).sum(-1) / np.maximum(l2, 1e-10); out += np.where(ok, q, 0); w += ok
    return np.where(w > 0, out, 0)


def bake(pieces, out, frames, N=4096, size=2048, only=None, keep=None):
    """frames: {name: (normals, tangents, signs)} per corner of the low meshes with their final UVs."""
    t0 = time.time(); A, Nn, O = np.zeros((N, N, 4), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32); cov = np.zeros((N, N), np.float32)
    for p in pieces:
        if only and p.name not in only: continue
        t1 = time.time(); lost = all_ = 0; Vh, Fh = p.high; ray = rays.Rays(Vh, Fh); hn = _vn(Vh, ray.F); occ = ray if not p.occ else rays.Rays(np.concatenate([Vh] + [o.V for o in p.occ]), np.concatenate([ray.F] + [o.F + k for o, k in zip(p.occ, len(Vh) + np.r_[0, np.cumsum([len(o.V) for o in p.occ[:-1]])].astype(int))])); ln, lt, ls = frames[p.name]; uvt = np.stack([p.uv[..., 0] * N, (1 - p.uv[..., 1]) * N], -1); inv = np.linalg.inv(p.frame[0]) if p.frame else None; m = 1. / (p.scale * N / N)
        for k in range(p.isl.max() + 1):
            tk = np.flatnonzero(p.isl == k); u = uvt[tk]; lo = np.maximum(np.floor(u.reshape(-1, 2).min(0)).astype(int) - 7, 0); hi = np.minimum(np.ceil(u.reshape(-1, 2).max(0)).astype(int) + 7, N); w, h = (hi - lo).tolist(); tri, bc, dist = _raster(u - lo, w, h, 6.5); near = tri >= 0
            if not near.any(): continue
            T = tk[tri[near]]; b1, b2 = bc[near][:, :1], bc[near][:, 1:]; mix = lambda a: a[T, 0] * (1 - b1 - b2) + a[T, 1] * b1 + a[T, 2] * b2; Pl = mix(p.low.V[p.low.F]); nl = unit(mix(ln.astype(float))); tl = mix(lt.astype(float)); tl = unit(tl - nl * (tl * nl).sum(1, keepdims=True)); bl = np.cross(nl, tl) * ls[T, 0][:, None]
            d, I, uv_ = ray.cast(Pl + nl * p.reach[0], -nl, p.reach[0] + p.reach[1]); hit = I >= 0; off = p.reach[0] - d
            for far in (2., 4.):                                                                   # where the coarse mesh lies further away from the fine one: look further
                q = np.flatnonzero(~hit)
                if len(q): d2, I2, uv2 = ray.cast(Pl[q] + nl[q] * p.reach[0] * far, -nl[q], (p.reach[0] + p.reach[1]) * far); g2 = I2 >= 0; j = q[g2]; I[j], uv_[j], off[j], hit[j] = I2[g2], uv2[g2], (p.reach[0] * far - d2)[g2], True
            lost += int((~hit).sum()); all_ += len(hit); ph, nh = Pl.copy(), nl.copy(); ph[hit] = (Pl + nl * off[:, None])[hit]; nh[hit] = unit(ray.mix(I[hit], uv_[hit], hn)); back = (nh * nl).sum(1) < .05; nh[back] = nl[back]
            c = Island(p, k, m); c.part = int(p.low.part[tk[0]]) if p.low.part is not None else 0; c.part_n = nl.mean(0); full = lambda a, z=0.: (lambda o: (o.__setitem__(near, a), o)[1])(np.full((h, w) + np.shape(a)[1:], z, np.float32)); c.near, c.cover = near, dist <= .5; c.P, c.N, c.nl = full(ph), full(nh), full(nl); c.U = full(mix(p.low.UV)); c.L = full((ph - p.frame[1]) @ inv.T) if p.frame else c.P; c.LN = full(nh @ inv.T) if p.frame else c.N
            st = 2; g = np.zeros((h, w), bool); g[::st, ::st] = True; g &= near; idx = np.zeros((h, w), np.int64); idx[near] = np.arange(near.sum()); j = idx[g]; ao_ = occ.occlusion(ph[j], nh[j], 28, p.ao); ao = np.zeros((h, w), np.float32); ao[g] = ao_; wg = g.astype(np.float32); ao = cv2.GaussianBlur(ao, (0, 0), 1.7) / np.maximum(cv2.GaussianBlur(wg, (0, 0), 1.7), 1e-4); c.ao = ao; c.curv = _curvature(c.N, c.P, near, 3)
            c.h = np.zeros((h, w), np.float32); c.col = np.full((h, w, 3), .5, np.float32); c.rough = np.full((h, w), .8, np.float32); c.metal = np.zeros((h, w), np.float32); c.tint = np.zeros((h, w), np.float32); p.paint(c)
            # height steps -> slopes in the texture's own directions, added to the slope of the fine surface
            H = np.where(near, c.h, 0); hx = np.zeros_like(H); hy = np.zeros_like(H); hx[:, 1:-1] = (H[:, 2:] - H[:, :-2]) * .5 / m; hy[1:-1] = (H[:-2] - H[2:]) * .5 / m; er = cv2.erode(near.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; hx *= er; hy *= er; nx, ny, nz = (nh * tl).sum(1), (nh * bl).sum(1), np.maximum((nh * nl).sum(1), .18); sl = np.hypot(hx, hy); f = np.where(sl > 1.6, 1.6 / np.maximum(sl, 1e-6), 1); n3 = np.stack([nx / nz - (hx * f)[near], ny / nz - (hy * f)[near], np.ones(len(nx))], 1); n3 = unit(n3)
            cav = c.h - c.blur(c.h, .004); ao = c.ao * (1 - .45 * clip01(-cav / .0010)); W = np.where(near, np.maximum(1e-3, 1 - np.maximum(dist - .5, 0) / 6.5), 0); sl_ = (slice(lo[1], hi[1]), slice(lo[0], hi[0])); better = W > cov[sl_]; cov[sl_] = np.where(better, W, cov[sl_]); at = lambda dst, a: dst[sl_].__setitem__(better, a[better]); at(A, np.concatenate([c.col, c.tint[..., None]], -1)); at(Nn, full(n3)); at(O, np.stack([ao, c.rough, c.metal], -1))
        print(f"  {p.name}: {time.time() - t1:.1f} s" + (f", {100 * lost / all_:.2f} % without a fine surface" if lost > .0005 * all_ else ""), flush=True)
    write(out, A, Nn, O, cov, N, size); print(f"{out}: {time.time() - t0:.0f} s", flush=True)


def _vn(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.stack([np.bincount(F.reshape(-1), np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1); return unit(N)


def write(out, A, Nn, O, cov, N, size):
    from PIL import Image
    src = (cov <= 0).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(src == 0); fy, fx = np.zeros(lab.max() + 1, np.int32), np.zeros(lab.max() + 1, np.int32); fy[lab[ys, xs]] = ys; fx[lab[ys, xs]] = xs; fy, fx = fy[lab], fx[lab]; rs = lambda a: cv2.resize(a[fy, fx], (size, size), interpolation=cv2.INTER_AREA)
    a = rs(A).clip(0, 1); a[..., :3] = np.where(a[..., :3] <= .0031308, a[..., :3] * 12.92, 1.055 * np.maximum(a[..., :3], 1e-7) ** (1 / 2.4) - .055); n = rs(Nn); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; o = rs(O).clip(0, 1); os.makedirs(TEX, exist_ok=True)
    for k, im in (("a", a), ("n", n * .5 + .5), ("orm", o)): Image.fromarray(np.round(im.clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/{out}_{k}.png")
