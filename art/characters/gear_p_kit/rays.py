"""Rays against triangle meshes on the processor (numba): closest hits for baking, occlusion, and thickness of cloth layers."""
import os
import numpy as np
import gp_work
import numba as nb
nb.set_num_threads(min(6, nb.config.NUMBA_NUM_THREADS))


@nb.njit(cache=True)
def _build(A, B, C, leaf):
    n = len(A); lo = np.minimum(np.minimum(A, B), C); hi = np.maximum(np.maximum(A, B), C); cen = (lo + hi) * .5; order = np.arange(n); nmin = np.empty((2 * n + 2, 3)); nmax = np.empty((2 * n + 2, 3)); left = np.empty(2 * n + 2, np.int64); cnt = np.zeros(2 * n + 2, np.int64); st = [(0, 0, n)]; used = 1
    while st:
        nd, a, b = st.pop()
        for k in range(3):
            p, q = 1e18, -1e18
            for i in range(a, b): t = order[i]; p = min(p, lo[t, k]); q = max(q, hi[t, k])
            nmin[nd, k] = p; nmax[nd, k] = q
        if b - a <= leaf: left[nd] = a; cnt[nd] = b - a; continue
        ax, w, mid = 0, -1., 0.
        for k in range(3):
            p, q = 1e18, -1e18
            for i in range(a, b): c = cen[order[i], k]; p = min(p, c); q = max(q, c)
            if q - p > w: w = q - p; ax = k; mid = .5 * (p + q)
        i, j = a, b - 1
        while i <= j:
            if cen[order[i], ax] < mid: i += 1
            else: order[i], order[j] = order[j], order[i]; j -= 1
        if i == a or i == b: i = (a + b) // 2
        l = used; used += 2; left[nd] = l; cnt[nd] = 0; st.append((l, a, i)); st.append((l + 1, i, b))
    return nmin[:used], nmax[:used], left[:used], cnt[:used], order


@nb.njit(cache=True, fastmath=True)
def _hit(ox, oy, oz, dx, dy, dz, tmax, nmin, nmax, left, cnt, A, E1, E2, order, any_, face):
    """face: 0 every triangle, 1 only those seen from the outside (ray against the normal), -1 only from behind."""
    st = np.empty(64, np.int64); sp = 1; st[0] = 0; best = tmax; bt, bu, bv = -1, 0., 0.; ix, iy, iz = 1. / (dx if abs(dx) > 1e-12 else 1e-12), 1. / (dy if abs(dy) > 1e-12 else 1e-12), 1. / (dz if abs(dz) > 1e-12 else 1e-12)
    while sp:
        sp -= 1; nd = st[sp]
        t0 = (nmin[nd, 0] - ox) * ix; t1 = (nmax[nd, 0] - ox) * ix; a = min(t0, t1); b = max(t0, t1); t0 = (nmin[nd, 1] - oy) * iy; t1 = (nmax[nd, 1] - oy) * iy; a = max(a, min(t0, t1)); b = min(b, max(t0, t1)); t0 = (nmin[nd, 2] - oz) * iz; t1 = (nmax[nd, 2] - oz) * iz; a = max(a, min(t0, t1)); b = min(b, max(t0, t1))
        if b < max(a, 0.) or a > best: continue
        if cnt[nd] == 0: st[sp] = left[nd]; st[sp + 1] = left[nd] + 1; sp += 2; continue
        for i in range(left[nd], left[nd] + cnt[nd]):
            t = order[i]; e10, e11, e12, e20, e21, e22 = E1[t, 0], E1[t, 1], E1[t, 2], E2[t, 0], E2[t, 1], E2[t, 2]; p0, p1, p2 = dy * e22 - dz * e21, dz * e20 - dx * e22, dx * e21 - dy * e20; det = e10 * p0 + e11 * p1 + e12 * p2
            if abs(det) < 1e-18 or face * det < 0: continue
            f = 1. / det; s0, s1, s2 = ox - A[t, 0], oy - A[t, 1], oz - A[t, 2]; u = f * (s0 * p0 + s1 * p1 + s2 * p2)
            if u < -1e-7 or u > 1 + 1e-7: continue
            q0, q1, q2 = s1 * e12 - s2 * e11, s2 * e10 - s0 * e12, s0 * e11 - s1 * e10; v = f * (dx * q0 + dy * q1 + dz * q2)
            if v < -1e-7 or u + v > 1 + 1e-7: continue
            d = f * (e20 * q0 + e21 * q1 + e22 * q2)
            if d > 1e-9 and d < best:
                best = d; bt, bu, bv = t, u, v
                if any_: return best, bt, bu, bv
    return best, bt, bu, bv


@nb.njit(parallel=True, cache=True, fastmath=True)
def _cast(O, D, tmax, nmin, nmax, left, cnt, A, E1, E2, order, face):
    n = len(O); T = np.empty(n); I = np.empty(n, np.int64); U = np.empty((n, 2))
    for i in nb.prange(n): t, k, u, v = _hit(O[i, 0], O[i, 1], O[i, 2], D[i, 0], D[i, 1], D[i, 2], tmax[i], nmin, nmax, left, cnt, A, E1, E2, order, False, face); T[i] = t; I[i] = k; U[i, 0] = u; U[i, 1] = v
    return T, I, U


@nb.njit(parallel=True, cache=True, fastmath=True)
def _occl(P, N, rays, dist, bias, nmin, nmax, left, cnt, A, E1, E2, order, power):
    """Share of the sky seen (1 = open). Rays are spread by cosine; close things count more than things near dist."""
    n = len(P); out = np.empty(n)
    for i in nb.prange(n):
        a, b, c = N[i, 0], N[i, 1], N[i, 2]; s = 1. if c >= 0 else -1.; k = -1. / (s + c); m = a * b * k; t0, t1, t2 = 1 + s * a * a * k, s * m, -s * a; b0, b1, b2 = m, s + b * b * k, -b; occ = 0.; h = (i * 0x9E3779B1) & 0xFFFFFFFF; h ^= h >> 15; h = (h * 0x85EBCA6B) & 0xFFFFFFFF; h ^= h >> 13; r0 = (h & 0xFFFF) / 65536.; r1 = ((h >> 16) & 0xFFFF) / 65536.
        for j in range(rays):
            u = (j + r0) / rays; u -= np.floor(u); w = j * .6180339887498949 + r1; w -= np.floor(w); r = np.sqrt(u); ph = 6.283185307 * w; x, y, z = r * np.cos(ph), r * np.sin(ph), np.sqrt(max(0., 1 - u))
            dx, dy, dz = t0 * x + b0 * y + a * z, t1 * x + b1 * y + b * z, t2 * x + b2 * y + c * z; t, q, _, _ = _hit(P[i, 0] + a * bias, P[i, 1] + b * bias, P[i, 2] + c * bias, dx, dy, dz, dist, nmin, nmax, left, cnt, A, E1, E2, order, False, 0)
            if q >= 0: occ += (1 - t / dist) ** power
        out[i] = 1 - occ / rays
    return out


class Rays:
    def __init__(s, V, F, leaf=4):
        V = np.asarray(V, float); F = np.asarray(F, np.int64); F = F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); s.V, s.F = V, F; A = np.ascontiguousarray(V[F[:, 0]]); s.A, s.E1, s.E2 = A, np.ascontiguousarray(V[F[:, 1]] - A), np.ascontiguousarray(V[F[:, 2]] - A); s.t = _build(A, V[F[:, 1]].copy(), V[F[:, 2]].copy(), leaf)

    def cast(s, O, D, tmax=1e9, face=0):
        """-> distance, triangle (-1 = nothing), (u, v)"""
        n = len(O); return _cast(np.ascontiguousarray(O, float), np.ascontiguousarray(D, float), np.broadcast_to(np.asarray(tmax, float), n).copy(), *s.t[:4], s.A, s.E1, s.E2, s.t[4], face)

    def mix(s, I, U, attr):
        """Value of a per point attribute at hits."""
        f = s.F[I]; u, v = U[:, :1], U[:, 1:]; return attr[f[:, 0]] * (1 - u - v) + attr[f[:, 1]] * u + attr[f[:, 2]] * v

    def occlusion(s, P, N, rays=48, dist=.10, bias=4e-4, power=1.): return _occl(np.ascontiguousarray(P, float), np.ascontiguousarray(N, float), rays, dist, bias, *s.t[:4], s.A, s.E1, s.E2, s.t[4], power)
