"""Small signed-distance sculpting kit (numba): round cones and ellipsoids blended together, then marching cubes. Used for the dog's guide body
and for clean-up of generated sculpts. Run with the helper Python (docs/ASSETS.md), not with Blender's."""
import numpy as np
from numba import njit, prange, set_num_threads
set_num_threads(4)

@njit(cache=False, fastmath=True)
def _cone(px, py, pz, a, b, r1, r2):
    bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; ax, ay, az = px - a[0], py - a[1], pz - a[2]
    l2 = bx * bx + by * by + bz * bz; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2; y = ax * bx + ay * by + az * bz; z = y - l2
    qx, qy, qz = ax * l2 - bx * y, ay * l2 - by * y, az * l2 - bz * y; x2 = qx * qx + qy * qy + qz * qz; y2 = y * y * l2; z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    if np.sign(z) * a2 * z2 > k: return np.sqrt(x2 + z2) * il2 - r2
    if np.sign(y) * a2 * y2 < k: return np.sqrt(x2 + y2) * il2 - r1
    return (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1

@njit(parallel=True, fastmath=True)
def field(xs, ys, zs, kind, A, B, R, K, Minv):
    """kind 0 round cone (A,B,R=r1,r2), 1 ellipsoid (A=center, B=radii, Minv=rotation world->local). K = blend width (negative: carve)."""
    out = np.empty((len(xs), len(ys), len(zs)), np.float32); n = len(kind)
    for i in prange(len(xs)):
        for j in range(len(ys)):
            for k in range(len(zs)):
                d = 1e3
                for m in range(n):
                    if kind[m] == 0: e = _cone(xs[i], ys[j], zs[k], A[m], B[m], R[m, 0], R[m, 1])
                    else:
                        qx, qy, qz = xs[i] - A[m, 0], ys[j] - A[m, 1], zs[k] - A[m, 2]; M = Minv[m]
                        lx = M[0, 0] * qx + M[0, 1] * qy + M[0, 2] * qz; ly = M[1, 0] * qx + M[1, 1] * qy + M[1, 2] * qz; lz = M[2, 0] * qx + M[2, 1] * qy + M[2, 2] * qz
                        a, b, c = lx / B[m, 0], ly / B[m, 1], lz / B[m, 2]; k0 = np.sqrt(a * a + b * b + c * c); a, b, c = lx / B[m, 0]**2, ly / B[m, 1]**2, lz / B[m, 2]**2; k1 = np.sqrt(a * a + b * b + c * c)
                        e = k0 * (k0 - 1.0) / max(k1, 1e-9) if k0 > 1e-6 else -min(B[m, 0], B[m, 1], B[m, 2])
                    w = abs(K[m])
                    if K[m] >= 0: h = max(w - abs(d - e), 0.0) / max(w, 1e-9); d = min(d, e) - h * h * w * 0.25
                    else: e = -e; h = max(w - abs(d - e), 0.0) / max(w, 1e-9); d = max(d, e) + h * h * w * 0.25
                out[i, j, k] = d
    return out

class Clay:
    def __init__(s): s.k, s.a, s.b, s.r, s.w, s.m = [], [], [], [], [], []
    def cone(s, a, b, r1, r2, w=.03): s.k.append(0); s.a.append(a); s.b.append(b); s.r.append((r1, r2)); s.w.append(w); s.m.append(np.eye(3)); return s
    def egg(s, c, rad, w=.03, R=None): s.k.append(1); s.a.append(c); s.b.append(rad); s.r.append((0, 0)); s.w.append(w); s.m.append(np.eye(3) if R is None else np.asarray(R, float).T); return s
    def cone2(s, a, b, r1, r2, w=.03): [s.cone((x * a[0], a[1], a[2]), (x * b[0], b[1], b[2]), r1, r2, w) for x in (1, -1)]; return s
    def egg2(s, c, rad, w=.03, R=None):
        F = np.diag([-1.0, 1, 1]); s.egg(c, rad, w, R); s.egg((-c[0], c[1], c[2]), rad, w, None if R is None else F @ np.asarray(R, float) @ F); return s
    def mesh(s, lo, hi, step):
        from skimage.measure import marching_cubes
        ax = [np.arange(l, h + step, step) for l, h in zip(lo, hi)]; f = field(*ax, np.array(s.k), np.array(s.a, float), np.array(s.b, float), np.array(s.r, float), np.array(s.w, float), np.array(s.m, float))
        v, t, _, _ = marching_cubes(f, 0.0, spacing=(step,) * 3); return v + np.array([a[0] for a in ax]), t[:, ::-1]


# ------------------------------------------------------------------ sculpts as volumes
@njit(fastmath=True)
def _mark(v, t, lo, step, band, m):
    for i in range(len(t)):
        a = v[t[i, 0]]; b = v[t[i, 1]]; c = v[t[i, 2]]; r = np.empty((3, 2), np.int64)
        for k in range(3): r[k, 0] = max(int(np.floor((min(a[k], b[k], c[k]) - band - lo[k]) / step)), 0); r[k, 1] = min(int(np.ceil((max(a[k], b[k], c[k]) + band - lo[k]) / step)), m.shape[k] - 1)
        for x in range(r[0, 0], r[0, 1] + 1):
            for y in range(r[1, 0], r[1, 1] + 1):
                for z in range(r[2, 0], r[2, 1] + 1): m[x, y, z] = True


@njit(parallel=True)
def _fill(d, m, band):
    """Far voxels take the sign of the last near one below them."""
    for x in prange(d.shape[0]):
        for y in range(d.shape[1]):
            s = band
            for z in range(d.shape[2]):
                if m[x, y, z]: s = band if d[x, y, z] > 0 else -band
                else: d[x, y, z] = s


def grid(lo, hi, step): return [np.arange(l, h + step * .5, step) for l, h in zip(lo, hi)]


def from_mesh(v, t, lo, hi, step, band=None):
    """Signed distance of a closed, fine triangle mesh on a grid (outside positive), exact within +-band and clamped beyond."""
    from texkit import Bvh
    from quicklook import normals
    band = band or step * 6; ax = grid(lo, hi, step); v = np.asarray(v, float); t = np.asarray(t, np.int64); m = np.zeros(tuple(len(a) for a in ax), bool); near = np.all((v[t].min(1) < np.array(hi) + band) & (v[t].max(1) > np.array(lo) - band), axis=1); t = t[near]
    _mark(v, t, np.array(lo, float), step, band, m); idx = np.argwhere(m); P = np.array(lo, float) + idx * step; n = normals(v, t); r, k, u, w = Bvh(v, t).closest(P, band * 2.0); hit = k >= 0; q = t[np.maximum(k, 0)]
    c = v[q[:, 0]] * (1 - u - w)[:, None] + v[q[:, 1]] * u[:, None] + v[q[:, 2]] * w[:, None]; nn = n[q[:, 0]] * (1 - u - w)[:, None] + n[q[:, 1]] * u[:, None] + n[q[:, 2]] * w[:, None]; s = np.where(((P - c) * nn).sum(1) >= 0, 1.0, -1.0)
    d = np.full(m.shape, band, np.float32); val = np.where(hit, np.minimum(np.where(np.isfinite(r), r, band), band) * s, band); ok = hit; d[idx[ok, 0], idx[ok, 1], idx[ok, 2]] = val[ok]; m[idx[~ok, 0], idx[~ok, 1], idx[~ok, 2]] = False; _fill(d, m, band); return d, ax


def to_mesh(d, ax, iso=0.0):
    from skimage.measure import marching_cubes
    p = np.pad(d, 1, constant_values=float(d.max())); st = ax[0][1] - ax[0][0]; v, t, _, _ = marching_cubes(p, iso, spacing=(st,) * 3); t = t.astype(np.int64); c = v[t]; ok = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1) > st * st * 1e-7; t, c = t[ok], c[ok]; return v + np.array([a[0] - st for a in ax]), t if np.einsum('ij,ij->', c[:, 0], np.cross(c[:, 1], c[:, 2])) > 0 else t[:, ::-1]      # outward normals


def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / max(k, 1e-9); return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blur(d, sigma_m, step):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(d, sigma_m / step, mode="nearest")


def biggest(v, t):
    """Keeps only the largest connected piece."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), directed=False); L = np.bincount(lab[t[:, 0]]).argmax(); t = t[lab[t[:, 0]] == L]; use = np.unique(t); m = np.zeros(len(v), np.int64); m[use] = np.arange(len(use)); return v[use], m[t]


class Tps:
    """Smooth space warp through control points (thin plate, 3D)."""
    def __init__(s, src, dst, soft=0.0):
        src, dst = np.asarray(src, float), np.asarray(dst, float); _, k = np.unique(src.round(6), axis=0, return_index=True); src, dst = src[k], dst[k]; n = len(src); K = np.linalg.norm(src[:, None] - src[None], axis=-1) + np.eye(n) * soft; P = np.c_[np.ones(n), src]; A = np.zeros((n + 4, n + 4)); A[:n, :n] = K; A[:n, n:] = P; A[n:, :n] = P.T; b = np.zeros((n + 4, 3)); b[:n] = dst - src; s.w = np.linalg.solve(A, b); s.c = src; assert np.abs(s.w).max() < 100, "control points too close together"
    def __call__(s, p):
        p = np.asarray(p, float); out = np.empty_like(p)
        for i in range(0, len(p), 100000): q = p[i:i + 100000]; out[i:i + 100000] = q + np.linalg.norm(q[:, None] - s.c[None], axis=-1) @ s.w[:-4] + np.c_[np.ones(len(q)), q] @ s.w[-4:]
        return out
