"""Black Friday - the gloved hand as a smooth solid (signed distance, millimetres, right hand at rest). hand.py lays the game mesh on it, paint.py reads the fine forms from it."""
import os
import numpy as np
import work                       # sets the folder of numba, so it comes first
import numba as nb
import rig as R
nb.set_num_threads(4)

CONE, ELL = 0, 1
def cone(a, b, r1, r2, k, up=(0, 1, 0), wide=1.0):
    """Round cone; wide > 1 makes it broader across `up`."""
    u = R.unit(up); return [CONE, k, *a, *b, r1, r2, *u, 1 / wide]
def ell(c, r, axes, k): return [ELL, k, *c, *r, *np.asarray(axes, float).T.reshape(-1)]


@nb.njit(cache=True, fastmath=True)
def _one(x, y, z, q):
    if q[0] == 0:
        ax, ay, az, bx, by, bz, r1, r2, ux, uy, uz, s = q[2:14]
        px, py, pz = x - ax, y - ay, z - az
        if s != 1.0:                                          # squeeze along the up axis: thickness = width * s
            d = (px * ux + py * uy + pz * uz) * (1.0 / s - 1.0); px += ux * d; py += uy * d; pz += uz * d
        ex, ey, ez = bx - ax, by - ay, bz - az; l2 = ex * ex + ey * ey + ez * ez; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
        yy = px * ex + py * ey + pz * ez; zz = yy - l2; tx, ty, tz = px * l2 - ex * yy, py * l2 - ey * yy, pz * l2 - ez * yy
        x2 = tx * tx + ty * ty + tz * tz; y2 = yy * yy * l2; z2 = zz * zz * l2; k = np.sign(rr) * rr * rr * x2
        if np.sign(zz) * a2 * z2 > k: d = np.sqrt(x2 + z2) * il2 - r2
        elif np.sign(yy) * a2 * y2 < k: d = np.sqrt(x2 + y2) * il2 - r1
        else: d = (np.sqrt(x2 * a2 * il2) + yy * rr) * il2 - r1
        return d * min(1.0, s)
    px, py, pz = x - q[2], y - q[3], z - q[4]; u = (px * q[8] + py * q[9] + pz * q[10]) / q[5]; v = (px * q[11] + py * q[12] + pz * q[13]) / q[6]; w = (px * q[14] + py * q[15] + pz * q[16]) / q[7]
    k0 = np.sqrt(u * u + v * v + w * w); k1 = np.sqrt((u / q[5]) ** 2 + (v / q[6]) ** 2 + (w / q[7]) ** 2)
    return -min(q[5], min(q[6], q[7])) if k1 < 1e-9 else k0 * (k0 - 1.0) / k1


@nb.njit(cache=True, fastmath=True)
def _smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25


@nb.njit(cache=True, fastmath=True, parallel=True)
def _field(P, Q, G, order):
    """Groups are blended inside with each row's own k, then joined in `order` with G[g]."""
    n = len(P); out = np.empty(n); ng = len(order)
    for i in nb.prange(n):
        x, y, z = P[i]; g = np.full(ng, 1e9)
        for r in range(len(Q)):
            d = _one(x, y, z, Q[r]); j = int(Q[r, 19]); g[j] = _smin(g[j], d, Q[r, 1])
        d = g[order[0]]
        for o in order[1:]: d = _smin(d, g[o], G[o])
        out[i] = d
    return out


GROUPS = ["palm", "thumb", "index", "middle", "ring", "pinky"]
def rows():
    B = {n: m for n, _, m in R.bones()}; Q = []
    def add(group, row): Q.append(row + [0] * (19 - len(row)) + [GROUPS.index(group)])
    # fingers: three round cones, slightly broader than thick, with a fuller pad under the last joint
    for f in R.FINGERS:
        d = R.FINGER[f]; r = d["r"]; L = d["len"]
        for i in range(3):
            m = B[f"{f}_0{i + 1}"]; a = m[:3, 3]; dirv = -m[:3, 2]; up = m[:3, 1]; e = a + dirv * (L[i] - (r[3] if i == 2 else 0)); add(f, cone(a, e, r[i], r[i + 1], 3.0, up, 1.06))
        m = B[f"{f}_03"]; add(f, ell(m[:3, 3] - m[:3, 2] * (L[2] * .52) - m[:3, 1] * 2.2, (r[3] * .93, r[3] * .82, L[2] * .43), m[:3, :3], 4.0))
        m = B[f"{f}_k2"]; add(f, ell(m[:3, 3] + m[:3, 1] * 1.7, (r[1] * .86, r[1] * .92, r[1] * 1.10), m[:3, :3], 5.0))            # middle knuckle
    t = R.THUMB; r = t["r"]
    for i in range(3):
        m = B[f"thumb_0{i + 1}"]; a = m[:3, 3]; e = a - m[:3, 2] * (t["len"][i] - (r[3] if i == 2 else 0)); add("thumb", cone(a, e, r[i], r[i + 1], 5.0, m[:3, 1], (1.05, 1.08, 1.13)[i]))
    m = B["thumb_03"]; add("thumb", ell(m[:3, 3] - m[:3, 2] * 17 - m[:3, 1] * 2.6, (11.0, 9.0, 13.5), m[:3, :3], 5.0))
    m = B["thumb_k2"]; add("thumb", ell(m[:3, 3] + m[:3, 1] * 2.0, (12.4, 13.0, 13.0), m[:3, :3], 6.0))
    # palm: the four hand bones, the ball of the thumb, the outer edge, the wrist
    heads = {f: np.array(R.FINGER[f]["at"]) for f in R.FINGERS}
    root = {"index": (-15.5, 1.5, -16.0), "middle": (-5.0, 3.0, -14.0), "ring": (7.0, 1.5, -14.0), "pinky": (16.5, -2.0, -16.0)}
    for f, w in (("index", 1.0), ("middle", 1.0), ("ring", 1.0), ("pinky", 1.0)):
        b = R.FINGER[f]; add("palm", cone(root[f], heads[f] - np.array([0, 1.2, 0]), 16.5, b["r"][0] + 1.3, 11.0, (0, 1, 0), 1.0))
    m = B["thumb_01"]; add("palm", cone((-9.0, -11.0, -14.0), m[:3, 3] - m[:3, 2] * 34 + np.array([7, -1.5, -5]), 15.5, 13.0, 14.0))                    # ball of the thumb
    add("palm", cone((-25.0, -5.5, -57.0), m[:3, 3] - m[:3, 2] * 30 + np.array([4, 2, -4]), 10.5, 10.0, 18.0)); add("palm", cone((-25.0, -5.0, -68.0), m[:3, 3] - m[:3, 2] * 36 + np.array([3, 2.5, -5]), 7.5, 7.0, 16.0))    # skin between thumb and index finger
    add("palm", cone((17.5, -9.5, -16.0), (28.5, -10.0, -62.0), 13.5, 11.5, 13.0))                                                                   # outer edge
    add("palm", cone((-22.0, -4.0, -72.0), (20.0, -7.0, -78.0), 9.5, 9.5, 12.0))                                                                      # pads below the fingers
    add("palm", cone((0, -1.0, 4.0), (0, -1.0, 60.0), 32.5, 33.0, 16.0, (0, 1, 0), 1.44))                                                             # wrist
    return np.array(Q, float)


_Q = None
def field(P):
    global _Q
    if _Q is None: _Q = rows()
    P = np.ascontiguousarray(np.asarray(P, np.float64).reshape(-1, 3))
    return _field(P, _Q, np.array([1.0, 17.0, 6.0, 6.0, 6.0, 6.0]), np.array([0, 1, 2, 3, 4, 5]))
def grad(P, e=.08):
    P = np.asarray(P, float); g = np.empty_like(P)
    for a in range(3): d = np.zeros(3); d[a] = e; g[:, a] = (field(P + d) - field(P - d)) / (2 * e)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def project(P, steps=6):
    P = np.array(P, float)
    for _ in range(steps): P -= grad(P) * field(P)[:, None]
    return P
def outward(O, D, start, stop):
    """Along rays O + t D from inside: first t where the surface is crossed."""
    t = np.full(len(O), float(start)); D = np.asarray(D, float)
    for _ in range(60): t += np.clip(-field(O + D * t[:, None]), -1.5, 3.0) * .9; t = np.minimum(t, stop)
    return t
