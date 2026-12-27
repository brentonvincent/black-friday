"""Black Friday - the game mesh of the gloved hand: all quads, loops around every joint, laid on the solid of shape.py.
Think of a box glove: the palm is a flat tube of 40 points per ring, every finger grows out of four fields of its front end (16 points per ring), the thumb out of a hole in its side (20 points).
build() -> dict(P points mm, Q quads, chart per quad, uv per quad corner in mm, attr per quad corner, W weights)."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import work, rig as R, shape as S
from scipy import sparse
from scipy.sparse.linalg import spsolve

T, SIDE = 4, 4
CUFF = [40, 33, 26, 19, 12, 5, -3]                                     # ring positions from the open end of the glove to the wrist
PALM = [-11, -21, -31, -41, -51, -61, -71, -78.5, -85.5, -92.5, -100]           # the first seven hold the thumb
TA = len(CUFF); TN = 6                                                  # thumb hole: rows TA .. TA+TN
FROWS = {"index": 24.0, "middle": 25.0, "ring": 23.0, "pinky": 20.0}


def sides(o, d1, d2, ang, only):
    D = np.cos(ang)[:, None] * d1 + np.sin(ang)[:, None] * d2; keep = S._Q
    if S._Q is None: S.field(np.zeros((1, 3)))
    full = S._Q; S._Q = full[np.isin(full[:, 19], only)]; t = S.outward(np.repeat(o[None], len(ang), 0), D, 2.0, 70.0); S._Q = full
    return o + D * t[:, None]


def palm_ring(z, tilt):
    """40 points on the palm without the thumb: 17 across the back (thumb side first), 3 down the outer side, 17 across the palm, 3 up the thumb side."""
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False); cx = np.interp(z, [-98, -60, 0, 40], [3.0, 2.0, 0, 0]); P = sides(np.array([cx, -3.0, z + tilt * cx]), np.array([1.0, 0, tilt]), np.array([0, 1.0, 0]), a, [0, 2, 3, 4, 5] if z < -70 else [0])
    d = np.roll(P, -4, 0) - np.roll(P, 4, 0); n = np.unwrap(np.arctan2(-d[:, 0], d[:, 1])); n -= 2 * np.pi * np.round(n[0] / (2 * np.pi)); n = np.maximum.accumulate(n)
    corner = lambda deg: int(np.argmin(np.abs(((n - np.radians(deg)) + np.pi) % (2 * np.pi) - np.pi)))
    c = [corner(135), corner(45), corner(-45), corner(-135)]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; tot = L[-1]; PP = np.r_[P, P[:1]]
    at = lambda s: np.stack([np.interp(s % tot, L, PP[:, k]) for k in range(3)], -1)
    s = [L[i] for i in c]; out = []
    for i, m in ((0, 16), (1, SIDE), (2, 16), (3, SIDE)):              # clockwise: 135 -> 45 -> -45 -> -135 degrees
        a0, a1 = s[i], s[(i + 1) % 4]
        while a1 > a0: a1 -= tot
        out.append(at(np.linspace(a0, a1, m + 1))[:-1])
    return np.concatenate(out)
D = lambda i: i                       # index in a palm ring
U = lambda i: 16 + i                  # 1..3
Pm = lambda i: 16 + SIDE + (16 - i)   # palm side, counted from the thumb: Pm(16) is the outer corner
Rd = lambda i: 0 if i == 0 else 40 - i  # thumb side: 0 = D(0), 4 = Pm(0)


def build():
    B = {n: m for n, _, m in R.bones()}; P = []; Q = []; C = []; fixed = []
    def add(p, fix=False): P.append(np.asarray(p, float)); fixed.append(fix); return len(P) - 1
    zs = CUFF + PALM; rows = []
    for j, z in enumerate(zs): rows.append([add(p, j < TA) for p in palm_ring(z, np.interp(z, [-98, -40], [.20, 0]))])
    # ---- the front end: finger rings meet along lines between the fingers
    ang = np.radians(135 - 22.5 * np.arange(16))
    def slanted(f, k=1.0):
        """The skin between two fingers lies further forward between the long ones: the first rings of a finger run at an angle. k: how much of it."""
        a, b = R.WEB[f]; m = .5 * (a + b); return lambda t: t + k * (b - a) * .5 * np.cos(ang) + (m if t == 0 else 0)
    def fring(f, t):
        """Ring t mm in front of the knuckle (one number, or one per point), on the surface of this finger; turns gradually at the joints."""
        if np.ndim(t): return np.stack([fring(f, float(q))[i] for i, q in enumerate(t)])
        d = R.FINGER[f]; L = d["len"]; M = [B[f"{f}_0{i + 1}"] for i in range(3)]; i = 0 if t < L[0] else 1 if t < L[0] + L[1] else 2; s = t - (0, L[0], L[0] + L[1])[i]
        m = M[i]; c = m[:3, 3] - m[:3, 2] * s; half = 9.0; X, Y = m[:3, 0], m[:3, 1]
        for k, joint in ((1, L[0]), (2, L[0] + L[1])):
            if abs(t - joint) < half: w = .5 + .5 * (t - joint) / half; Y = R.unit(M[k - 1][:3, 1] * (1 - w) + M[k][:3, 1] * w); X = R.unit(M[k - 1][:3, 0] * (1 - w) + M[k][:3, 0] * w)
        return sides(c, X, Y, ang, [2 + R.FINGERS.index(f)])
    web = []; base = {f: fring(f, slanted(f)(0)) for f in R.FINGERS}; fs = R.FINGERS
    for i in range(3):
        a, b = base[fs[i]], base[fs[i + 1]]; line = []
        for k in range(1, SIDE): line.append(.5 * (a[4 + k] + b[(16 - k) % 16]))
        web.append(line)
    last = np.zeros((40, 3))
    for i, f in enumerate(fs):
        b = base[f]
        for k in range(5):
            top, bot = b[k], b[12 - k]
            for idx, p in ((D(4 * i + k), top), (Pm(4 * i + k), bot)): last[idx] = p if not (0 < 4 * i + k < 16 and (4 * i + k) % 4 == 0) else last[idx] + .5 * p
    for k in range(1, 4): last[U(k)] = base["pinky"][4 + k]; last[Rd(k)] = base["index"][16 - k]
    rows.append([add(p) for p in last]); K = len(rows) - 1; webv = [[add(p) for p in line] for line in web]
    # ---- palm quads
    def quad(a, b, c, d, chart): Q.append((a, b, c, d)); C.append(chart)
    for j in range(K):
        for i in range(40):
            side_r = i >= 36
            if side_r and TA <= j < TA + TN: continue                   # the thumb's hole
            n = (i + 1) % 40; back = i < 16 + 2 or i >= 38
            quad(rows[j][i], rows[j + 1][i], rows[j + 1][n], rows[j][n], "back" if back else "palm")
    # ---- fingers
    info = {}
    def strip(ring0, rings, chart):
        prev = ring0; N = len(ring0)
        for r in rings:
            for i in range(N): quad(prev[i], r[i], r[(i + 1) % N], prev[(i + 1) % N], chart)
            prev = r
        return prev
    for i, f in enumerate(fs):
        d = R.FINGER[f]; L = d["len"]; lw = webv[i - 1] if i else [rows[K][Rd(k)] for k in (1, 2, 3)]; rw = webv[i] if i < 3 else [rows[K][U(k)] for k in (1, 2, 3)]
        ring0 = [rows[K][D(4 * i + k)] for k in range(5)] + list(rw) + [rows[K][Pm(4 * i + 4 - k)] for k in range(5)] + list(lw)[::-1]
        w = .5 * sum(R.WEB[f]); tot = sum(L); j1, j2 = L[0], L[0] + L[1]; e = tot - d["r"][3]
        ts = [w + (j1 - w) * .30, w + (j1 - w) * .58, j1 - 6.5, j1 - 2.2, j1 + 2.2, j1 + 6.5, j1 + L[1] * .5, j2 - 5.5, j2 - 1.6, j2 + 2.2, j2 + 6.0, j2 + (e - j2) * .66, e]
        ts2 = [slanted(f, .6)(ts[0]), slanted(f, .22)(ts[1])] + ts[2:]; rings = [[add(p, k > 1) for p in fring(f, t)] for k, t in enumerate(ts2)]; end = strip(ring0, rings, f)
        # rounded end: two smaller rings and a flat 4 x 4 cap
        m = B[f"{f}_03"]; c = m[:3, 3] - m[:3, 2] * (L[2] - d["r"][3]); X, Y, Z = m[:3, 0], m[:3, 1], -m[:3, 2]
        def cap(theta): dirs = np.cos(theta) * (np.cos(ang)[:, None] * X + np.sin(ang)[:, None] * Y) + np.sin(theta) * Z; t = S.outward(np.repeat(c[None], 16, 0), dirs, 1.0, 30.0); return c + dirs * t[:, None]
        end = strip(end, [[add(p, True) for p in cap(np.radians(a))] for a in (32, 60)], f)
        close_cap(end, c, X, Y, Z, add, quad, f, P)
        info[f] = ts
    # ---- thumb
    t = R.THUMB; L = t["len"]; M = [B[f"thumb_0{i + 1}"] for i in range(3)]; r0, r1 = TA, TA + TN
    hole = [rows[j][D(0)] for j in range(r0, r1 + 1)] + [rows[r1][Rd(k)] for k in (1, 2, 3)] + [rows[j][Pm(0)] for j in range(r1, r0 - 1, -1)] + [rows[r0][Rd(k)] for k in (3, 2, 1)]
    N = len(hole); axis = M[0]; hp = np.array([P[i] for i in hole]) - (axis[:3, 3] - axis[:3, 2] * 24); a = np.arctan2(hp @ axis[:3, 1], hp @ axis[:3, 0]); un = np.unwrap(a); sgn = np.sign(un[-1] - un[0]); off = np.mean(un - sgn * np.arange(N) * 2 * np.pi / N); tang = off + sgn * np.arange(N) * 2 * np.pi / N
    def tring(s):
        i = 0 if s < L[0] else 1 if s < L[0] + L[1] else 2; q = s - (0, L[0], L[0] + L[1])[i]; m = M[i]; c = m[:3, 3] - m[:3, 2] * q; X, Y = m[:3, 0], m[:3, 1]
        for k, joint in ((1, L[0]), (2, L[0] + L[1])):
            if abs(s - joint) < 9: w = .5 + .5 * (s - joint) / 9; Y = R.unit(M[k - 1][:3, 1] * (1 - w) + M[k][:3, 1] * w); X = R.unit(M[k - 1][:3, 0] * (1 - w) + M[k][:3, 0] * w)
        return sides(c, X, Y, tang, [1])
    j1, j2 = L[0], L[0] + L[1]; e = sum(L) - t["r"][3]; free = 41.0; first = tring(free); H = np.array([P[i] for i in hole]); mids = []
    for w in (.30, .55, .78): mids.append([add(p) for p in H * (1 - w) + first * w])
    ts = [free, j1 - 1.5, j1 + 1.5, j1 + 5.5, j1 + 11.0, j1 + 17.5, j2 - 6.5, j2 - 2.0, j2 + 2.4, j2 + 7.0, j2 + 13.5, e]
    rings = mids + [[add(p, k > 0) for p in tring(s)] for k, s in enumerate(ts)]; flip = sgn > 0
    def tq(a, b, c, d, ch): quad(a, b, c, d, ch) if not flip else quad(d, c, b, a, ch)
    prev = hole
    for r in rings:
        for i in range(N): tq(prev[i], r[i], r[(i + 1) % N], prev[(i + 1) % N], "thumb")
        prev = r
    m = M[2]; c = m[:3, 3] - m[:3, 2] * (L[2] - t["r"][3]); X, Y, Z = m[:3, 0], m[:3, 1], -m[:3, 2]
    for a in (32, 60):
        dirs = np.cos(np.radians(a)) * (np.cos(tang)[:, None] * X + np.sin(tang)[:, None] * Y) + np.sin(np.radians(a)) * Z; q = c + dirs * S.outward(np.repeat(c[None], N, 0), dirs, 1.0, 30.0)[:, None]; r = [add(p, True) for p in q]
        for i in range(N): tq(prev[i], r[i], r[(i + 1) % N], prev[(i + 1) % N], "thumb")
        prev = r
    tip = add(c + Z * S.outward(c[None], Z[None], 1.0, 30.0)[0], True)      # 20 points: a fan of ten quads
    for i in range(0, N, 2): tq(prev[i], tip, prev[(i + 2) % N], prev[(i + 1) % N], "thumb")
    P = np.array(P); Q = np.array(Q)[:, ::-1]; fixed = np.array(fixed); C = np.array(C)
    used = np.unique(Q); remap = -np.ones(len(P), int); remap[used] = np.arange(len(used)); lost = [len(P) - len(used)]; P, fixed, Q = P[used], fixed[used], remap[Q]
    rows = [[remap[i] for i in r] for r in rows]
    # ---- relax the free part on the surface. Ring points that the skin between two fingers has swallowed are free as well, and so are their neighbours
    fixed &= np.abs(S.field(P)) < .25
    for _ in range(2): hit = np.zeros(len(P), bool); q = Q[(~fixed[Q]).any(1)]; hit[q] = True; soft_ = hit & fixed & (S.field(P + S.grad(P) * 6.0) < 5.2); fixed &= ~soft_
    n = len(P); e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); A = sparse.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); free_ = ~fixed
    rowed = np.zeros(n, bool)
    for r in rows[TA:K]: rowed[r] = True
    for it in range(90):
        avg = A @ P / deg[:, None]; step = np.where(rowed, .12, .45)[:, None] * (avg - P); P[free_] += step[free_]; P[free_] = S.project(P[free_], 2)
    P[free_] = S.project(P[free_], 6)
    return dict(P=P, Q=Q, C=C, rows=rows, info=info, tang=tang, lost=lost)


def close_cap(ring, c, X, Y, Z, add, quad, chart, P):
    """Closes a ring of 16 with a 4 x 4 field of quads. ring[0..4] is the top edge, 4..8 the right side, 8..12 the bottom, 12..16 the left side."""
    g = -np.ones((5, 5), int)
    for k in range(5): g[0, k] = ring[k]; g[4, k] = ring[12 - k]
    for k in range(1, 4): g[k, 4] = ring[4 + k]; g[k, 0] = ring[16 - k]
    V = np.array(P)
    for r in range(1, 4):
        for k in range(1, 4):
            u, v = k / 4, r / 4; q = (1 - v) * V[g[0, k]] + v * V[g[4, k]] + (1 - u) * V[g[r, 0]] + u * V[g[r, 4]] - ((1 - u) * (1 - v) * V[g[0, 0]] + u * (1 - v) * V[g[0, 4]] + (1 - u) * v * V[g[4, 0]] + u * v * V[g[4, 4]])
            dirv = R.unit(q + Z * 6 - c); g[r, k] = add(c + dirv * S.outward(c[None], dirv[None], 1.0, 30.0)[0], True)
    for r in range(4):
        for k in range(4): quad(g[r, k], g[r + 1, k], g[r + 1, k + 1], g[r, k + 1], chart)


def normals(P, Q):
    n = np.zeros_like(P); a = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]])
    for k in range(4): np.add.at(n, Q[:, k], a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


if __name__ == "__main__":
    import time; t = time.time(); h = build(); P, Q = h["P"], h["Q"]; print("points", len(P), "quads", len(Q), "seconds", round(time.time() - t, 1))
    n = normals(P, Q); g = S.grad(P); print("normals agree with the solid:", round(float((np.sum(n * g, 1) > .5).mean()), 4), "worst", round(float(np.sum(n * g, 1).min()), 3))
    f = S.field(P); print("distance from the solid mm: max", round(float(np.abs(f).max()), 3))
    e = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True); print("edges used once/twice/more:", (c == 1).sum(), (c == 2).sum(), (c > 2).sum())
    np.savez(os.path.join(work.WORK, "hand.npz"), P=P, Q=Q, C=h["C"])
