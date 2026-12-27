"""Texture painter on the CPU (numba, 4 threads): turns a UV-mapped model into position/normal maps, traces ambient occlusion and high-to-low detail against a BVH,
measures distance to edges, and offers noise, projected decals and grooves. Run with the helper Python (docs/ASSETS.md)."""
import os
import numpy as np
from numba import njit, prange, set_num_threads
set_num_threads(4)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex")


# ------------------------------------------------------------------ rasterizing UV space
@njit(fastmath=True)
def _raster(uv, res, tri, bar, pad):
    for i in range(len(uv)):
        x0, y0, x1, y1, x2, y2 = uv[i, 0, 0] * res, (1 - uv[i, 0, 1]) * res, uv[i, 1, 0] * res, (1 - uv[i, 1, 1]) * res, uv[i, 2, 0] * res, (1 - uv[i, 2, 1]) * res; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        for y in range(max(int(min(y0, y1, y2) - 1), 0), min(int(max(y0, y1, y2)) + 1, res - 1) + 1):
            for x in range(max(int(min(x0, x1, x2) - 1), 0), min(int(max(x0, x1, x2)) + 1, res - 1) + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2; m = min(w0, w1, w2)
                if m >= -pad and (tri[y, x] < 0 or m > min(bar[y, x, 0], bar[y, x, 1], bar[y, x, 2])): tri[y, x] = i; bar[y, x, 0] = w0; bar[y, x, 1] = w1; bar[y, x, 2] = w2


def maps(d, res, only=None):
    """d: arrays from hard.save_npz (v, t, n corner normals, uv corner uvs). Returns dict: mask, tri, P, N (smooth), G (geometric), T, B tangents, px = texels per meter."""
    uv = d["uv"].astype(np.float64); sel = np.ones(len(uv), bool) if only is None else only; ids = np.nonzero(sel)[0]; tri = np.full((res, res), -1, np.int32); bar = np.full((res, res, 3), -9.0); _raster(uv[ids], res, tri, bar, 1e-4)
    m = tri >= 0; ti = ids[tri[m]]; b = bar[m]; c = d["v"][d["t"][ti]].astype(np.float64); P = np.einsum("ij,ijk->ik", b, c); N = np.einsum("ij,ijk->ik", b, d["n"][ti].astype(np.float64)); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    e1, e2 = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]; u = uv[ti]; a1, a2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = a1[:, 0] * a2[:, 1] - a2[:, 0] * a1[:, 1]; det = np.where(np.abs(det) < 1e-14, 1e-14, det); T = (e1 * a2[:, 1:2] - e2 * a1[:, 1:2]) / det[:, None]; Bt = (e2 * a1[:, 0:1] - e1 * a2[:, 0:1]) / det[:, None]
    G = np.cross(e1, e2); G /= np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-12); size = np.sqrt(np.linalg.norm(np.cross(e1, e2), axis=1) / np.maximum(np.abs(det), 1e-14)); T -= N * (T * N).sum(1, keepdims=True); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); hand = np.sign((np.cross(N, T) * Bt).sum(1)); Bv = np.cross(N, T) * np.where(hand == 0, 1, hand)[:, None]
    return dict(res=res, mask=m, tri=ti, P=P, N=N, G=G, T=T, B=Bv, px=res / np.maximum(size, 1e-9), zone=d["zone"][ti] if "zone" in d else None, part=d["part"][ti] if "part" in d else None)


def image(mp, vals, fill=0.0):
    """Per-texel values -> image."""
    v = np.asarray(vals, np.float32); im = np.full((mp["res"], mp["res"]) + v.shape[1:], fill, np.float32); im[mp["mask"]] = v; return im


def dilate(im, mask, n=12):
    """Bleeds chart borders outwards so mip levels stay clean, then fills the rest with the nearest color."""
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(~mask, return_distances=False, return_indices=True); return im[idx[0], idx[1]]


# ------------------------------------------------------------------ ray tracing
@njit(cache=True)
def _build(lo, hi, cen, order, nlo, nhi, left, count, leaf):
    """Median split on the widest axis; nodes stored depth first."""
    stack = np.empty((128, 3), np.int64); sp = 0; stack[0] = (0, 0, len(order)); sp = 1; used = 1
    while sp:
        sp -= 1; node, a, b = stack[sp]
        for k in range(3): nlo[node, k] = 1e30; nhi[node, k] = -1e30
        cl = np.full(3, 1e30); ch = np.full(3, -1e30)
        for i in range(a, b):
            t = order[i]
            for k in range(3):
                nlo[node, k] = min(nlo[node, k], lo[t, k]); nhi[node, k] = max(nhi[node, k], hi[t, k]); cl[k] = min(cl[k], cen[t, k]); ch[k] = max(ch[k], cen[t, k])
        if b - a <= leaf: left[node] = a; count[node] = b - a; continue
        ax = 0
        if ch[1] - cl[1] > ch[0] - cl[0]: ax = 1
        if ch[2] - cl[2] > ch[ax] - cl[ax]: ax = 2
        seg = order[a:b].copy(); seg = seg[np.argsort(cen[seg, ax])]; order[a:b] = seg; m = (a + b) // 2; left[node] = used; count[node] = 0; stack[sp] = (used, a, m); stack[sp + 1] = (used + 1, m, b); sp += 2; used += 2
    return used


class Bvh:
    def __init__(s, v, t, leaf=4):
        v = np.asarray(v, np.float64); t = np.asarray(t, np.int64); c = v[t]; lo, hi = c.min(1), c.max(1); cen = (lo + hi) / 2; n = len(t); s.order = np.arange(n); s.nlo = np.empty((2 * n + 2, 3)); s.nhi = np.empty((2 * n + 2, 3)); s.left = np.zeros(2 * n + 2, np.int64); s.count = np.zeros(2 * n + 2, np.int64); k = _build(lo, hi, cen, s.order, s.nlo, s.nhi, s.left, s.count, leaf); s.nlo, s.nhi, s.left, s.count = s.nlo[:k], s.nhi[:k], s.left[:k], s.count[:k]
        s.a = c[s.order, 0]; s.e1 = c[s.order, 1] - s.a; s.e2 = c[s.order, 2] - s.a
    def args(s): return s.nlo, s.nhi, s.left, s.count, s.a, s.e1, s.e2
    def ao(s, P, N, rays=32, radius=.25, eps=.0008, seed=1): return _ao(np.ascontiguousarray(P, np.float64), np.ascontiguousarray(N, np.float64), rays, radius, eps, seed, *s.args())
    def cast(s, O, D, tmax):
        """Nearest hit: distance (inf = none), triangle, barycentrics u, v."""
        t, i, u, v = _cast(np.ascontiguousarray(O, np.float64), np.ascontiguousarray(D, np.float64), tmax, *s.args()); return t, np.where(i >= 0, s.order[np.maximum(i, 0)], -1), u, v
    def project(s, P):
        """Nearest points on the surface."""
        d, i, u, v = _closest(np.ascontiguousarray(P, np.float64), 1e9, *s.args()); return s.a[i] + u[:, None] * s.e1[i] + v[:, None] * s.e2[i]
    def closest(s, P, dmax=1e9):
        d, i, u, v = _closest(np.ascontiguousarray(P, np.float64), dmax, *s.args()); return d, np.where(i >= 0, s.order[np.maximum(i, 0)], -1), u, v


@njit(fastmath=False)
def _hit(o, d, tmax, any_, nlo, nhi, left, count, A, E1, E2):
    st = np.empty(64, np.int64); sp = 1; st[0] = 0; best = tmax; bi = -1; bu = bv = 0.0; ix = 1 / d[0] if d[0] != 0 else 1e30; iy = 1 / d[1] if d[1] != 0 else 1e30; iz = 1 / d[2] if d[2] != 0 else 1e30
    while sp:
        sp -= 1; n = st[sp]; a, b = (nlo[n, 0] - o[0]) * ix, (nhi[n, 0] - o[0]) * ix; t0 = min(a, b); t1 = max(a, b); a, b = (nlo[n, 1] - o[1]) * iy, (nhi[n, 1] - o[1]) * iy; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b)); a, b = (nlo[n, 2] - o[2]) * iz, (nhi[n, 2] - o[2]) * iz; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
        if t1 < max(t0, 0.0) or t0 > best: continue
        if count[n]:
            for i in range(left[n], left[n] + count[n]):
                e1, e2 = E1[i], E2[i]; px = d[1] * e2[2] - d[2] * e2[1]; py = d[2] * e2[0] - d[0] * e2[2]; pz = d[0] * e2[1] - d[1] * e2[0]; det = e1[0] * px + e1[1] * py + e1[2] * pz
                if abs(det) < 1e-16: continue
                inv = 1 / det; sx, sy, sz = o[0] - A[i, 0], o[1] - A[i, 1], o[2] - A[i, 2]; u = (sx * px + sy * py + sz * pz) * inv
                if u < -1e-7 or u > 1 + 1e-7: continue
                qx = sy * e1[2] - sz * e1[1]; qy = sz * e1[0] - sx * e1[2]; qz = sx * e1[1] - sy * e1[0]; v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
                if v < -1e-7 or u + v > 1 + 1e-7: continue
                t = (e2[0] * qx + e2[1] * qy + e2[2] * qz) * inv
                if 0 < t < best:
                    best = t; bi = i; bu = u; bv = v
                    if any_: return best, bi, bu, bv
        else: st[sp] = left[n]; st[sp + 1] = left[n] + 1; sp += 2
    return best, bi, bu, bv


@njit(parallel=True)
def _cast(O, D, tmax, nlo, nhi, left, count, A, E1, E2):
    n = len(O); T = np.full(n, np.inf); I = np.full(n, -1, np.int64); U = np.zeros(n); V = np.zeros(n)
    for i in prange(n):
        t, k, u, v = _hit(O[i], D[i], tmax, False, nlo, nhi, left, count, A, E1, E2)
        if k >= 0: T[i] = t; I[i] = k; U[i] = u; V[i] = v
    return T, I, U, V


@njit(parallel=True)
def _ao(P, N, rays, radius, eps, seed, nlo, nhi, left, count, A, E1, E2):
    """Cosine weighted, with distance falloff: 1 = open."""
    n = len(P); out = np.empty(n, np.float32); g = 0.6180339887498949
    for i in prange(n):
        nx, ny, nz = N[i]; s = 1.0 if nz >= 0 else -1.0; a = -1 / (s + nz); b = nx * ny * a; t = np.array([1 + s * nx * nx * a, s * b, -s * nx]); bt = np.array([b, s + ny * ny * a, -ny]); h = (i * 2654435761 + seed * 40503) & 0xffffffff; h ^= h >> 15; h = (h * 2246822519) & 0xffffffff; h ^= h >> 13; r0 = (h & 0xffff) / 65536.0; r1 = ((h >> 16) & 0xffff) / 65536.0; occ = 0.0; o = np.empty(3); d = np.empty(3)
        for k in range(3): o[k] = P[i, k] + N[i, k] * eps
        for k in range(rays):
            u = (k + r0) / rays; ph = 2 * np.pi * ((k * g + r1) % 1.0); r = np.sqrt(u); z = np.sqrt(1 - u); x, y = r * np.cos(ph), r * np.sin(ph)
            for q in range(3): d[q] = t[q] * x + bt[q] * y + N[i, q] * z
            th, hi, _, _ = _hit(o, d, radius, False, nlo, nhi, left, count, A, E1, E2)
            if hi >= 0: f = 1 - th / radius; occ += f * f * (3 - 2 * f) if f < 1 else 1
        out[i] = 1 - occ / rays
    return out


@njit(parallel=True, error_model="numpy")
def _closest(P, dmax, nlo, nhi, left, count, A, E1, E2):
    n = len(P); R = np.full(n, np.inf); I = np.full(n, -1, np.int64); U = np.zeros(n); V = np.zeros(n)
    for i in prange(n):
        p = P[i]; best = dmax * dmax; st = np.empty(64, np.int64); sp = 1; st[0] = 0
        while sp:
            sp -= 1; m = st[sp]; d2 = 0.0
            for k in range(3): x = max(nlo[m, k] - p[k], 0.0, p[k] - nhi[m, k]); d2 += x * x
            if d2 >= best: continue
            if count[m]:
                for j in range(left[m], left[m] + count[m]):
                    d2, u, v = _pt(p, A[j], E1[j], E2[j])
                    if d2 < best: best = d2; R[i] = np.sqrt(d2); I[i] = j; U[i] = u; V[i] = v
            else:
                a, b = left[m], left[m] + 1; da = db = 0.0
                for k in range(3): x = max(nlo[a, k] - p[k], 0.0, p[k] - nhi[a, k]); da += x * x; x = max(nlo[b, k] - p[k], 0.0, p[k] - nhi[b, k]); db += x * x
                if da < db: st[sp] = b; st[sp + 1] = a
                else: st[sp] = a; st[sp + 1] = b
                sp += 2
    return R, I, U, V


@njit(error_model="numpy")
def _pt(p, a, ab, ac):
    """Squared distance point-triangle with barycentrics (u of b, v of c)."""
    ap0, ap1, ap2 = p[0] - a[0], p[1] - a[1], p[2] - a[2]; d1 = ab[0] * ap0 + ab[1] * ap1 + ab[2] * ap2; d2 = ac[0] * ap0 + ac[1] * ap1 + ac[2] * ap2; aa = ab[0]**2 + ab[1]**2 + ab[2]**2; cc = ac[0]**2 + ac[1]**2 + ac[2]**2; bc = ab[0] * ac[0] + ab[1] * ac[1] + ab[2] * ac[2]; d3, d4, d5, d6 = d1 - aa, d2 - bc, d1 - bc, d2 - cc
    if d1 <= 0 and d2 <= 0: u = v = 0.0
    elif d3 >= 0 and d4 <= d3: u, v = 1.0, 0.0
    elif d6 >= 0 and d5 <= d6: u, v = 0.0, 1.0
    else:
        vc = d1 * d4 - d3 * d2; vb = d5 * d2 - d1 * d6; va = d3 * d6 - d5 * d4
        if vc <= 0 and d1 >= 0 and d3 <= 0: u, v = d1 / (d1 - d3), 0.0
        elif vb <= 0 and d2 >= 0 and d6 <= 0: u, v = 0.0, d2 / (d2 - d6)
        elif va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); u, v = 1 - w, w
        else: k = 1 / (va + vb + vc); u, v = vb * k, vc * k
    x, y, z = ap0 - ab[0] * u - ac[0] * v, ap1 - ab[1] * u - ac[1] * v, ap2 - ab[2] * u - ac[2] * v; return x * x + y * y + z * z, u, v


# ------------------------------------------------------------------ noise
@njit(fastmath=True)
def _h(x, y, z, s):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffffff) / 16777216.0


@njit(parallel=True, fastmath=True)
def fbm(P, freq, octaves=4, seed=0, gain=.5, lac=2.03, ridge=False):
    """Value noise, 0..1, around .5. freq: scalar triple (cycles per meter on x, y, z)."""
    n = len(P); out = np.empty(n, np.float32)
    for i in prange(n):
        a, s, tot, f = 1.0, 0.0, 0.0, 1.0
        for o in range(octaves):
            x, y, z = P[i, 0] * freq[0] * f + 17.3 * o, P[i, 1] * freq[1] * f + 5.1 * o, P[i, 2] * freq[2] * f + 9.7 * o; ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); fx, fy, fz = x - ix, y - iy, z - iz; fx, fy, fz = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10); q = seed + o * 101; v = 0.0
            for dx in range(2):
                for dy in range(2):
                    for dz in range(2): v += _h(ix + dx, iy + dy, iz + dz, q) * (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
            if ridge: v = 1 - abs(2 * v - 1)
            s += a * v; tot += a; a *= gain; f *= lac
        out[i] = s / tot
    return out


def noise(P, f, octaves=4, seed=0, **k): return fbm(np.ascontiguousarray(P, np.float64), np.array((f, f, f) if np.isscalar(f) else f, float), octaves, seed, **k)


@njit(parallel=True, fastmath=True)
def cells(P, f, seed=0):
    """Distance to the nearest and second nearest feature point (in cell units) and a random value per cell."""
    n = len(P); d1 = np.empty(n, np.float32); d2 = np.empty(n, np.float32); rnd = np.empty(n, np.float32)
    for i in prange(n):
        x, y, z = P[i, 0] * f, P[i, 1] * f, P[i, 2] * f; ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); a = b = 9.0; r = 0.0
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                for dz in range(-1, 2):
                    cx, cy, cz = ix + dx, iy + dy, iz + dz; q = (cx + _h(cx, cy, cz, seed) - x)**2 + (cy + _h(cx, cy, cz, seed + 7) - y)**2 + (cz + _h(cx, cy, cz, seed + 13) - z)**2
                    if q < a: b = a; a = q; r = _h(cx, cy, cz, seed + 29)
                    elif q < b: b = q
        d1[i] = np.sqrt(a); d2[i] = np.sqrt(b); rnd[i] = r
    return d1, d2, rnd


# ------------------------------------------------------------------ edges
def sharp_edges(d, angle=24):
    """Segments of the model whose faces meet at more than `angle`: (a, b, convex, strength)."""
    key = np.round(d["v"] * 20000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); t = inv[d["t"]]; v = np.zeros((inv.max() + 1, 3)); v[inv] = d["v"]; c = v[t]; g = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); ar = np.linalg.norm(g, axis=1); g /= np.maximum(ar, 1e-14)[:, None]; E = {}
    for i, q in enumerate(t):
        if ar[i] < 1e-10: continue
        for k in range(3): a, b = int(q[k]), int(q[(k + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append(i)
    A, B, cv, st = [], [], [], []
    for (a, b), f in E.items():
        if len(f) != 2 or a == b: continue
        x = float(np.clip(g[f[0]] @ g[f[1]], -1, 1)); an = np.degrees(np.arccos(x))
        if an < angle: continue
        o = [k for k in t[f[1]] if k not in (a, b)]
        if not o: continue
        A.append(v[a]); B.append(v[b]); cv.append((v[o[0]] - v[a]) @ g[f[0]] < 0); st.append(min(1.0, an / 60))
    return np.array(A), np.array(B), np.array(cv, bool), np.array(st)


@njit(parallel=True, fastmath=True)
def _segdist(P, order, start, cnt, lo, cell, dim, A, B, S, rmax):
    n = len(P); out = np.full(n, np.float32(rmax)); 
    for i in prange(n):
        ix = int((P[i, 0] - lo[0]) / cell); iy = int((P[i, 1] - lo[1]) / cell); iz = int((P[i, 2] - lo[2]) / cell)
        if ix < 0 or iy < 0 or iz < 0 or ix >= dim[0] or iy >= dim[1] or iz >= dim[2]: continue
        c = (ix * dim[1] + iy) * dim[2] + iz; best = rmax
        for k in range(start[c], start[c] + cnt[c]):
            j = order[k]; ax, ay, az = P[i, 0] - A[j, 0], P[i, 1] - A[j, 1], P[i, 2] - A[j, 2]; bx, by, bz = B[j, 0] - A[j, 0], B[j, 1] - A[j, 1], B[j, 2] - A[j, 2]; l = bx * bx + by * by + bz * bz + 1e-18; t = min(max((ax * bx + ay * by + az * bz) / l, 0.0), 1.0); x, y, z = ax - bx * t, ay - by * t, az - bz * t; d = np.sqrt(x * x + y * y + z * z) / S[j]
            if d < best: best = d
        out[i] = best
    return out


def seg_distance(P, A, B, S=None, rmax=.02):
    """Distance from points to the nearest segment, up to rmax (weak edges count as farther away)."""
    if not len(A): return np.full(len(P), rmax, np.float32)
    S = np.ones(len(A)) if S is None else np.maximum(S, .05); lo = np.minimum(A.min(0), B.min(0)) - rmax * 2; hi = np.maximum(A.max(0), B.max(0)) + rmax * 2; cell = max(rmax, (hi - lo).max() / 160); dim = np.maximum(((hi - lo) / cell).astype(int) + 1, 1); b = [[] for _ in range(int(np.prod(dim)))]
    for j in range(len(A)):
        n = max(1, int(np.linalg.norm(B[j] - A[j]) / (cell * .5))); done = set()
        for k in range(n + 1):
            q = (A[j] + (B[j] - A[j]) * k / n - lo) / cell; i0 = np.floor(q - rmax / cell).astype(int); i1 = np.floor(q + rmax / cell).astype(int)
            for x in range(max(i0[0], 0), min(i1[0], dim[0] - 1) + 1):
                for y in range(max(i0[1], 0), min(i1[1], dim[1] - 1) + 1):
                    for z in range(max(i0[2], 0), min(i1[2], dim[2] - 1) + 1): done.add((x * dim[1] + y) * dim[2] + z)
        for c in done: b[c].append(j)
    cnt = np.array([len(x) for x in b], np.int64); start = np.concatenate([[0], np.cumsum(cnt)[:-1]]); order = np.array([j for x in b for j in x] or [0], np.int64); return _segdist(np.ascontiguousarray(P, np.float64), order, start, cnt, lo, cell, dim, A.astype(float), B.astype(float), S.astype(float), rmax)


# ------------------------------------------------------------------ height -> normal, saving
def normal_map(mp, h, strength=1.0):
    """h: height in meters per texel value -> tangent-space normal image (OpenGL, +Y up)."""
    H = dilate(image(mp, h), mp["mask"]); px = dilate(image(mp, mp["px"]), mp["mask"]); lab = dilate(image(mp, _charts(mp)), mp["mask"]).astype(np.int64); gx = np.zeros_like(H); gy = np.zeros_like(H)
    a, b = H[:, 2:] - H[:, 1:-1], H[:, 1:-1] - H[:, :-2]; gx[:, 1:-1] = .5 * (a + b); a, b = H[2:] - H[1:-1], H[1:-1] - H[:-2]; gy[1:-1] = .5 * (a + b); n = np.stack([-gx * px * strength, gy * px * strength, np.ones_like(H)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def _charts(mp): return np.zeros(len(mp["P"]))
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, w): w = np.asarray(w); w = w[:, None] if np.ndim(a) > np.ndim(w) or np.ndim(b) > np.ndim(w) else w; return a * (1 - w) + b * w
def lin(hexa): c = np.array([int(hexa.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def save(name, mp, albedo=None, normal=None, ao=None, rough=None, metal=None, emit=None, alpha=None, folder=TEX):
    """albedo and emit are linear colors per texel, normal an image from normal_map (or per texel vectors)."""
    from PIL import Image
    m = mp["mask"]; W = lambda im, s: Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(folder, f"{name}_{s}.png"), compress_level=6)
    if albedo is not None:
        a = srgb(dilate(image(mp, albedo), m)); W(a if alpha is None else np.dstack([a, image(mp, alpha)]), "a")
    if normal is not None: n = normal if normal.ndim == 3 else dilate(image(mp, normal), m); W(n * .5 + .5, "n")
    if rough is not None: W(dilate(image(mp, np.stack([ao, rough, metal], 1)), m), "orm")
    if emit is not None: W(srgb(dilate(image(mp, emit), m)), "e")
    print("[tex]", name, mp["res"], f"coverage {m.mean():.0%}", flush=True)
