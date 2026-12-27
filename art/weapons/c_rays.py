"""The slow half of tidy() from b_common.py on several processor cores: which triangles can be seen from outside at all, and how well the cameras see each one.
    <venv python> c_rays.py in.npz out.npz          started by c_common.tidy(); same tests as the original, about forty times as fast"""
import sys, math
import numpy as np, numba

LEAF = 4


@numba.njit(cache=True)
def build(lo, hi, cen):
    """Bounding boxes around the triangles, split at the middle of the longest side. Returns boxes, first child (or first triangle), count (0 = inner node), order."""
    n = len(lo); order = np.arange(n); L = np.empty((2 * n + 2, 3)); H = np.empty((2 * n + 2, 3)); first = np.zeros(2 * n + 2, np.int64); cnt = np.zeros(2 * n + 2, np.int64); stack = np.empty((256, 3), np.int64); sp = 1; stack[0] = (0, 0, n); used = 1
    while sp:
        sp -= 1; k, a, b = stack[sp]; l = np.full(3, 1e30); h = np.full(3, -1e30); cl = np.full(3, 1e30); ch = np.full(3, -1e30)
        for i in range(a, b):
            t = order[i]
            for d in range(3): l[d] = min(l[d], lo[t, d]); h[d] = max(h[d], hi[t, d]); cl[d] = min(cl[d], cen[t, d]); ch[d] = max(ch[d], cen[t, d])
        L[k] = l; H[k] = h; ax = int(np.argmax(ch - cl))
        if b - a <= LEAF or ch[ax] - cl[ax] < 1e-9: first[k] = a; cnt[k] = b - a; continue
        m = (cl[ax] + ch[ax]) / 2; i, j = a, b - 1
        while i <= j:
            if cen[order[i], ax] <= m: i += 1
            else: order[i], order[j] = order[j], order[i]; j -= 1
        if i == a or i == b: i = (a + b) // 2
        first[k] = used; cnt[k] = 0; stack[sp] = (used, a, i); stack[sp + 1] = (used + 1, i, b); sp += 2; used += 2
    return L[:used], H[:used], first[:used], cnt[:used], order


@numba.njit(cache=True, fastmath=False)
def blocked(o, d, far, L, H, first, cnt, order, A, E1, E2):
    inv = np.empty(3)
    for k in range(3): inv[k] = 1 / d[k] if abs(d[k]) > 1e-12 else (1e12 if d[k] >= 0 else -1e12)
    st = np.empty(96, np.int64); sp = 1; st[0] = 0
    while sp:
        sp -= 1; n = st[sp]; t0, t1 = 0.0, far
        for k in range(3):
            a = (L[n, k] - o[k]) * inv[k]; b = (H[n, k] - o[k]) * inv[k]
            if a > b: a, b = b, a
            if a > t0: t0 = a
            if b < t1: t1 = b
        if t0 > t1 + 1e-9: continue
        if cnt[n] == 0: st[sp] = first[n]; st[sp + 1] = first[n] + 1; sp += 2; continue
        for i in range(first[n], first[n] + cnt[n]):
            t = order[i]; e1, e2 = E1[t], E2[t]; px, py, pz = d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]; det = e1[0] * px + e1[1] * py + e1[2] * pz
            if abs(det) < 1e-14: continue
            q = 1 / det; sx, sy, sz = o[0] - A[t, 0], o[1] - A[t, 1], o[2] - A[t, 2]; u = (sx * px + sy * py + sz * pz) * q
            if u < -1e-7 or u > 1 + 1e-7: continue
            qx, qy, qz = sy * e1[2] - sz * e1[1], sz * e1[0] - sx * e1[2], sx * e1[1] - sy * e1[0]; v = (d[0] * qx + d[1] * qy + d[2] * qz) * q
            if v < -1e-7 or u + v > 1 + 1e-7: continue
            s = (e2[0] * qx + e2[1] * qy + e2[2] * qz) * q
            if s > 1e-6 and s < far: return True
    return False


@numba.njit(cache=True, parallel=True)
def judge(P, N, area, eyes, D, L, H, first, cnt, order, A, E1, E2):
    n = len(P); live = np.zeros(n, np.bool_); see = np.zeros(n)
    for i in numba.prange(n):
        t = P[i]; m = (t[0] + t[1] + t[2]) / 3; nn = N[i]; far = 0.0
        for e in range(3): far = max(far, math.sqrt(((t[e - 1] - t[e]) ** 2).sum()))
        k = min(10, int(max(math.sqrt(area[i]) / 4, far / 10)) + 1); pts = np.empty((8 + (k + 1) * (k + 2) // 2 + 3 * (k + 3), 3)); c = 1; pts[0] = m
        for e in range(3): pts[c] = m + (t[e] - m) * .93; pts[c + 1] = m + (t[e - 1] + t[e] - 2 * m) * .47; c += 2
        if k > 1:
            for u in range(k + 1):
                for v in range(k + 1 - u): pts[c] = m + (t[0] * u / k + t[1] * v / k + t[2] * (k - u - v) / k - m) * .96; c += 1
            for e in range(3):
                for j in range(k + 3): w = .02 + .96 * j / (k + 2); q = t[e] + (t[e - 1] - t[e]) * w; d = m - q; pts[c] = q + d * min(.3, .3 / max(1e-6, math.sqrt((d * d).sum()))); c += 1
        for j in range(c):
            o = pts[j] + nn * .02
            for h in range(len(D)):
                d = D[h] * (-1 if (D[h] * nn).sum() < 0 else 1) + nn * .12
                if not blocked(o, d, 3000.0, L, H, first, cnt, order, A, E1, E2): live[i] = True; break
            if live[i]: break
        for j in range(len(eyes)):
            d = eyes[j] - m; r = math.sqrt((d * d).sum()); f = (d * nn).sum() / r
            if f > .05 and not blocked(m + nn * .03, d, 1.0, L, H, first, cnt, order, A, E1, E2): see[i] = max(see[i], min(1, .35 + .65 * min(1, 380 / r)))
    return live, see


if __name__ == "__main__":
    numba.set_num_threads(6); z = np.load(sys.argv[1]); out = {}; rng = np.random.default_rng(3); D = rng.normal(size=(200, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    for p in range(int(z["parts"])):
        T = z[f"tree{p}"].astype(float); P = z[f"tri{p}"].astype(float); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(n, axis=1); n /= np.maximum(area, 1e-12)[:, None]; L, H, f, c, o = build(T.min(1), T.max(1), T.mean(1)); out[f"live{p}"], out[f"see{p}"] = judge(P, n, area, z["eyes"].reshape(-1, 3).astype(float), D, L, H, f, c, o, T[:, 0].copy(), T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    np.savez(sys.argv[2], **out)
