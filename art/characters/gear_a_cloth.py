"""Black Friday - street clothes, really draped on the base person: hoodie, hood (up and down), jeans, puffer jacket, bandana.
Patterns are cages like in base_cloth.py (same solver functions); new here: baffles that are blown up between their seams, hems that are turned in after the drape, hoods.

~/gen3d/.venv/bin/python -B art/characters/gear_a_cloth.py [hoodie] [hood_up] [hood_down] [jeans] [puffer] [bandana] [--quick]     -> art/characters/gear_src/<garment>.npz
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.setdefault("NUMBA_CACHE_DIR", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a/numba"))); os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue"); os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import base_sdf as B, base_rig as R, base_cloth as C, base_head as HD
import numba as nb
OUT = os.path.join(HERE, "gear_src"); V = C.V; rad = np.radians; st = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


# ================================================================ what the clothes hang on
def shoe_prims(e=0.):
    """Foot in a sneaker (right): ankle, padded collar, vamp."""
    A, T = R.HEAD["foot_r"], R.TAIL["toe_r"]; K = R.HEAD["calf_r"]; f = R._n((T - A) * (1, 1, 0)); up = V(0, 0, 1.); P = lambda a, z, l=0.: V(A[0], A[1], 0) + f * a + up * z + np.cross(f, up) * l; c = lambda z: B._lerp(K, A, (K[2] - z) / (K[2] - A[2]))
    return [B.cone(c(.262), c(.13), .0520 + e, .0440 + e, (0, 1, 0), 1.10), B.cone(c(.125), P(-.012, .085), .0500 + e, .0480 + e, f, 1.15), B.cone(P(-.045, .045), P(.030, .060), .040 + e, .043 + e), B.cone(P(.02, .072), P(.105, .052), .043 + e, .038 + e), B.cone(P(.105, .048), P(.175, .040), .041 + e, .035 + e), B.cone(P(-.050, .022), P(.150, .022, .003), .0505 + e, .0520 + e), B.cone(P(-.034, .050), P(-.031, .146), .0500 + e, .0520 + e, f, 1.04), B.cone(P(.012, .105), P(.016, .190), .0480 + e, .0480 + e)]


def field(shrink=.006, h=.005, belt=0., head=None, shoes=False, box=None, trunk=0.):
    """Distance field of the dressed-under body. head: extra thickness of the head (None = only the neck), trunk: trunk thicker by this (clothes below)."""
    g = [x for x in C.body_groups(shrink)]
    if shoes: g = g[:-2]; s = shoe_prims(); g += [(.012, s), (.012, B._mirror_prims(s))]
    hg = HD.head_groups(True); e = head or 0.
    if head is None: g += [(k, p) for k, p in hg if k == .02 and len(p) == 1]
    else: g += [(k, grown(p, e)) for k, p in hg]
    Q = np.array([np.resize(np.concatenate([p, np.zeros(20)]), 20) for _, ps in g for p in ps]); G = np.array([i for i, (_, ps) in enumerate(g) for _ in ps], np.int64); k = np.array([x[0] for x in g]); T = C.torso_table(shrink - trunk, belt); lo, hi = box or (V(-.74, -.34, -.02), V(.74, .34, 1.66 if head is None else 1.90)); ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
    return B._field(ax[0], ax[1], ax[2], Q, G, k, .014, T, True, .055, 0), lo, h


def grown(ps, e):
    """The same primitives (rows of base_sdf.cone and ell), thicker by e."""
    out = []
    for p in ps:
        q = np.array(p, float).copy()
        if q[0] == 0: q[8:10] += e
        else: q[5:8] += e
        out.append(q)
    return out


# ================================================================ patterns
def pattern(rows, chest, yoke, neck, sleeve, tw=(6., 18., -13.), hole_x=(.172, .010), collar=()):
    """Jacket or hoodie: 40 columns, 0 = front middle, 10 = right side, 20 = back. rows: (z, su, sv, pin, off) from the hem to the armpit, chest: rows beside the arm hole, yoke: up to the neck ring, sleeve: (limb, t, su, sv, pin, off), collar: (dz, radius factor, off, pin)."""
    c = C.Cage(); N = 40; idx = {}; g = lambda k: rad(k * 9.); side = lambda k: min(abs((k % 40) - 10), abs((k % 40) - 30)); add = lambda r, k, *a: idx.__setitem__((r, k), c.v(*a))
    for r, (z, su, sv, pin, off) in enumerate(rows):
        for k in range(N): a = g(k); add(r, k, (.215 * np.sin(a), .165 * np.cos(a) - .012, z), su, sv, pin, off, f"torso{r}"); u = max(0., 1 - r / 5.5); c.tw[idx[r, k]] = (V(0, -.01, z), V(0, 0, 1), rad(tw[0]) * u * u * (3 - 2 * u))
    n0 = len(rows) - 1
    for i, (z, su, sv, off) in enumerate(chest):
        for k in range(N):
            if side(k) >= 3: a = g(k); w = .185 - .012 * i; e = 1. if side(k) == 3 else 0.; add(n0 + 1 + i, k, (w * np.sin(a) * (1 - .06 * e), .15 * np.cos(a) - .016, z), su, sv, 0, off, f"chest{i}")
    h = len(chest) + 1
    for k in range(N):
        a = g(k); sd = side(k)
        if sd <= 3: s = 1 if np.sin(a) > 0 else -1; f = np.cos(a) / np.cos(rad(63)); p = V(s * (hole_x[0] - hole_x[1] * abs(f)), .058 * f - .026, 1.478 - .026 * f * f)
        else: p = V(.158 * np.sin(a), .128 * np.cos(a) - .020, 1.456)
        add(n0 + h, k, p, yoke[0][1], yoke[0][2], 0, yoke[0][3], "yoke0")
    for i, (t, su, sv, off) in enumerate(yoke[1:]):
        for k in range(N): add(n0 + h + 1 + i, k, B._lerp(c.P[idx[n0 + h, k]], neck(g(k)), t), su, sv, 1 if t >= 1 else 0, off, f"yoke{i + 1}")
    top = n0 + h + len(yoke)
    for i, (dz, r_, off, pin) in enumerate(collar):
        for k in range(N): p = neck(g(k)); add(top + i, k, (p[0] * r_, (p[1] + .030) * r_ - .030, p[2] + dz), 1., 1., pin, off, f"collar{i}")
    for r in range(top + len(collar) - 1):
        for k in range(N):
            l = (k + 1) % N
            if n0 <= r < n0 + h and side(k) <= 3 and side(l) <= 3: continue
            c.q(idx[r + 1, k], idx[r + 1, l], idx[r, l], idx[r, k], tag="collar" if r >= top - 1 else "torso", rc=((k, r + 1), (k + 1, r + 1), (k + 1, r), (k, r)), grp="C" if r >= top - 1 else "F" if (k + 10) % 40 < 20 else "B")
    c.n0, c.h, c.top = n0, h, top
    if sleeve:
        S, E, W = R.HEAD["upperarm_r"], R.HEAD["forearm_r"], R.HEAD["hand_r"]
        for s in (1, -1):
            cols = (lambda k: k) if s > 0 else (lambda k: (40 - k) % 40); m_ = h - 1; hr = [(n0 + h, cols(k)) for k in range(7, 13)] + [(n0 + h - i, cols(13)) for i in range(h)] + [(n0, cols(k)) for k in range(13, 7, -1)] + [(n0 + i, cols(7)) for i in range(h)]; prev = [idx[x] for x in hr]; M = len(prev); step = 360. / M; top_ = 3; under = 6 + h + 3
            for r, (lm, t, su, sv, pin, off) in enumerate(sleeve):
                a, b = (S, E) if lm == 0 else (E, W); ax = R._n(b - a); m = B._lerp(a, b, t); up = R._n(V(0, 0, 1) - ax * ax[2]); bk = np.cross(ax, up); bk = bk if bk[1] < 0 else -bk; cur = []
                for i in range(M): an = rad((i - top_) * step); d = up * np.cos(an) + bk * np.sin(an); p = m + d * .066; tt = t if lm == 0 else 1 + t; inner = max(0., -np.dot(d, V(0, -1, 0))) if .6 < tt < 1.35 else 0; cur.append(c.v((p[0] * s, p[1], p[2]), su, sv + .04 * inner * (not pin), pin, off, f"sleeve{r}")); u = st((tt - .7) / 1.1); c.tw[cur[-1]] = (V(m[0] * s, m[1], m[2]), V(ax[0] * s, ax[1], ax[2]), rad(tw[1] if s > 0 else tw[2]) * u)
                for i in range(M): k = (i + 1) % M; q = (prev[i], prev[k], cur[k], cur[i]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="cuff" if r >= len(sleeve) - 2 else "sleeve", rc=((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1)) if s > 0 else ((i + 1, r), (i, r), (i, r + 1), (i + 1, r + 1)), grp="SR" if s > 0 else "SL")
                prev = cur
    return c.done()


HNECK = lambda a: V(.086 * np.sin(a), .080 * np.cos(a) - .031, 1.492 - .030 * np.cos(a))                    # neck ring of hoodie and puffer: the hood starts here


def hoodie():
    rows = [(.950, 1., 1., 1, .0190), (.916, 1., 1., 1, .0290), (.974, 1.0, 1., 0, .0290), (1.000, 1.07, 1.12, 0, .0370), (1.045, 1.08, 1.11, 0, .0380), (1.100, 1.07, 1.08, 0, .0360), (1.158, 1.05, 1.06, 0, .0320), (1.216, 1.04, 1.05, 0, .0275), (1.274, 1.03, 1.05, 0, .0235), (1.326, 1.02, 1.05, 0, .0200)]
    chest = [(1.366, 1.02, 1.05, .0170), (1.402, 1.02, 1.05, .0155), (1.432, 1.02, 1.04, .0145)]; yoke = [(0, 1.02, 1.03, .0140), (.34, 1.02, 1.02, .0130), (.68, 1.01, 1.01, .0120), (1., 1., 1., .0110)]
    sl = [(0, .13, 1.02, 1.04, 0, .0170), (0, .24, 1.04, 1.06, 0, .0200), (0, .37, 1.06, 1.09, 0, .0215), (0, .51, 1.06, 1.12, 0, .0215), (0, .65, 1.06, 1.15, 0, .0200), (0, .78, 1.06, 1.19, 0, .0190), (0, .89, 1.06, 1.21, 0, .0185), (0, 1., 1.06, 1.20, 0, .0185),
          (1, .12, 1.06, 1.19, 0, .0185), (1, .25, 1.07, 1.17, 0, .0185), (1, .40, 1.08, 1.18, 0, .0190), (1, .55, 1.08, 1.22, 0, .0195), (1, .69, 1.08, 1.26, 0, .0190), (1, .79, 1.07, 1.24, 0, .0170), (1, .855, 1.02, 1.03, 1, .0050), (1, .955, 1., 1., 1, .0040), (1, .935, 1., 1., 1, -.0055)]
    c = pattern(rows, chest, yoke, HNECK, sl, collar=((.006, .93, .0030, 1),)); return c, dict(belt=.004), dict(bend=1.6e-4, rho=.40, g=(1.8, 1.8, 3.0), uneven=.08, tether=.017, crease=70., seed=5)


BAFFLES = 9                                                                                             # quilted rows of the puffer from hem to armpit (every row of the pattern is a seam)
def puffer():
    zs = np.linspace(.946, 1.326, 7); rows = [(.960, 1., 1., 1, .0190), (.918, 1., 1., 1, .0300)] + [(z, 1.05, 1.36, 0, o) for z, o in zip(zs, (.0310, .0330, .0330, .0305, .0270, .0235, .0200))]
    chest = [(1.390, 1.03, 1.36, .0180)]; yoke = [(0, 1.04, 1.36, .0175), (.50, 1.03, 1.34, .0175), (1., 1., 1.12, .0165)]
    ts = [(0, .20), (0, .42), (0, .64), (0, .86), (1, .09), (1, .31), (1, .53), (1, .75)]; of = (.0200, .0205, .0200, .0190, .0185, .0180, .0170, .0145); sl = [(l, t, 1.05, 1.36, 0, o) for (l, t), o in zip(ts, of)] + [(1, .865, 1., 1.05, 1, .0060), (1, .955, 1., 1., 1, .0055), (1, .930, 1., 1., 1, -.0050)]
    nk = lambda a: V(.080 * np.sin(a), .076 * np.cos(a) - .031, 1.494 - .022 * np.cos(a)); c = pattern(rows, chest, yoke, nk, sl, tw=(2., 7., -5.), collar=((.036, 1.08, .0190, 0), (.074, 1.14, .0200, 0), (.082, 1.06, .0110, 1), (.030, .92, .0010, 1)))
    return c, dict(belt=.004), dict(bend=.55e-5, rho=.10, g=(.6, .6, .9), uneven=.06, tether=.030, crease=30., seed=9, puff=dict(p=(18., 30., 40.), pull=.55, thick=.042))


def jeans():
    """Same columns as the base trousers; straight legs that stack a little on the shoe. The last row is the hem turned inside."""
    c = C.Cage(); H, K, A = R.HEAD["thigh_r"], R.HEAD["calf_r"], R.HEAD["foot_r"]; hv = {}; hip = [(1.046, 1., 1., 1, .0060), (1.053, 1., 1., 1, .0110), (1.012, 1., 1., 1, .0110), (.972, 1.01, 1.01, 0, .0095), (.930, 1.01, 1.01, 0, .0100), (.888, 1.02, 1.02, 0, .0110)]
    for r, (z, su, sv, pin, off) in enumerate(hip):
        for j in range(21):
            for sx in ((1, -1) if 0 < j < 20 else (1,)): a = rad(j * 9.); hv[r, j, sx] = c.v((sx * .20 * np.sin(a) if 0 < j < 20 else 0., .16 * np.cos(a) - .005, z + .004 * np.cos(a)), su, sv, pin, off, f"hip{r - 1}" if r else "lip")
            if j in (0, 20): hv[r, j, -1] = hv[r, j, 1]
    nr = len(hip); cr = {}
    for j in range(21):
        a = rad(j * 9.); z = .838 + .022 * np.sin(a)
        for sx in ((1, -1) if 0 < j < 20 else (1,)): cr[j, sx] = c.v((sx * .195 * np.sin(a) if 0 < j < 20 else 0., .15 * np.cos(a) - .004, z), 1.03, 1.03 + .03 * abs(np.cos(a)) ** 3, 0, .0120, "crotch")
        if j in (0, 20): cr[j, -1] = cr[j, 1]
    for j, (y, z) in zip((21, 22, 23), ((-.062, .797), (.000, .782), (.060, .797))): cr[j, 1] = cr[j, -1] = c.v((0, y, z), 1.02, 1.02, 0, .004, "gusset")
    rows = dict(hv); rows.update({(nr, j, s): i for (j, s), i in cr.items()}); W = lambda j, r, s: ((j, r), (j + 1, r), (j + 1, r + 1), (j, r + 1)) if s > 0 else ((j + 1, r), (j, r), (j, r + 1), (j + 1, r + 1))
    for r in range(nr):
        for s in (1, -1):
            for j in range(20): q = (rows[r, j, s], rows[r, j + 1, s], rows[r + 1, j + 1, s], rows[r + 1, j, s]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="belt" if r < 2 else "hip", rc=W(j, r - 1, s), grp="R" if s > 0 else "L")
    #        z     slope  su    sv    off
    leg = [(.790, .050, 1.02, 1.05, .0125), (.742, .028, 1.03, 1.04, .0145), (.690, .010, 1.03, 1.04, .0160), (.640, 0, 1.03, 1.05, .0165), (.594, 0, 1.03, 1.07, .0165), (.552, 0, 1.03, 1.09, .0165), (.512, 0, 1.03, 1.09, .0170), (.470, 0, 1.03, 1.08, .0175), (.426, 0, 1.03, 1.07, .0175),
           (.382, 0, 1.03, 1.08, .0180), (.338, 0, 1.03, 1.10, .0185), (.296, 0, 1.03, 1.14, .0195), (.256, 0, 1.03, 1.19, .0205), (.218, 0, 1.03, 1.24, .0210), (.182, 0, 1.03, 1.28, .0205), (.148, 0, 1.03, 1.28, .0195), (.116, 0, 1.02, 1.22, .0180), (.086, 0, 1.0, 1.10, .0170), (.054, 0, 1.0, 1.02, .0165), (.066, 0, 1., 1., .0130)]
    prev = {(j, s): cr[j, s] for j in range(24) for s in (1, -1)}
    for r, (z, sl, su, sv, off) in enumerate(leg):
        t = (K[2] - z) / (K[2] - A[2]) if z < K[2] else 0.; ctr = B._lerp(K, A, t) if z < K[2] else B._lerp(H, K, (H[2] - z) / (H[2] - K[2])); ctr = ctr + V(.004, -.008 if z < K[2] else 0., 0); ctr[1] += .012 * st((.20 - z) / .12); lip = r == len(leg) - 1; cur = {}
        for s in (1, -1):
            for j in range(24):
                ph = rad(-60 + 15. * j); inner, front, back = .5 - .5 * np.sin(ph), max(0., np.cos(ph)), max(0., -np.cos(ph)); knee = np.exp(-((z - .53) / .085) ** 2); th = 1. if z > .63 else 0.; low = st((.33 - z) / .12)
                cur[j, s] = c.v((s * (ctr[0] + .085 * np.sin(ph)), ctr[1] + .085 * np.cos(ph), z - sl * inner + sl * .5 + (.026 * front - .018 * back) * st((.24 - z) / .16)), su, sv + knee * (.075 * back - .045 * front) + th * (.05 * max(0., inner - .5) + .02 * front) + .06 * low * (front - back), 0, off, "lip2" if lip else f"leg{r}"); u = st((.60 - z) / .45); c.tw[cur[j, s]] = (V(s * ctr[0], ctr[1], z), V(0, 0, 1), rad(13. if s > 0 else 9.) * u)
            for j in range(24): k = (j + 1) % 24; q = (prev[j, s], prev[k, s], cur[k, s], cur[j, s]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="turn" if lip else "leg", rc=W(j, nr - 1 + r, s), grp="R" if s > 0 else "L")
        prev = cur
    return c.done(), dict(shoes=True, h=.005), dict(bend=6.5e-5, rho=.42, g=(1.6, 1.6, 3.4), uneven=.08, tether=.014, crease=18., seed=21)


HOOD_C, HOOD_R = 28, 9
def hood_up():
    """Two panels sewn over the crown. Column 0 = right edge of the opening, 14 = back seam, 28 = left edge; columns -1 and 29 are the hem turned inside. Row 0 = neck seam, 9 = seam from the forehead to the back of the head."""
    c = C.Cage(); idx = {}; n, R_ = HOOD_C, HOOD_R
    #        z     half width  front y   back y    opening (degrees from the front)
    prof = np.array([(1.488, .088, .052, -.112, 14.), (1.532, .100, .072, -.120, 20.), (1.578, .108, .092, -.128, 27.), (1.624, .113, .104, -.136, 34.), (1.670, .115, .112, -.142, 38.), (1.716, .113, .119, -.146, 38.), (1.760, .104, .125, -.146, 34.), (1.798, .080, .128, -.138, 26.), (1.826, .045, .128, -.122, 16.), (1.838, .000, .126, -.104, 0.)])
    for r in range(R_ + 1):
        z, w, yf, yb, op = prof[r]
        for k in range(n + 1):
            if r == R_ and k > n // 2: idx[k, r] = idx[n - k, r]; continue
            t = k / n; a = rad(op + (360 - 2 * op) * t)
            if r == R_: p = V(0, yf + (yb - yf) * (2 * t), z - .010 * (2 * t) ** 2)
            else: cy, b = (yf + yb) / 2, (yf - yb) / 2; e = 2 / 2.3; p = V(w * np.sign(np.sin(a)) * abs(np.sin(a)) ** e, cy + b * np.sign(np.cos(a)) * abs(np.cos(a)) ** e, z)
            if r == 0: q = HNECK(a); p = V(q[0], q[1], q[2] + .002)
            front = np.exp(-(min(k, n - k) / 3.5) ** 2); idx[k, r] = c.v(p, 1.02, 1.04 + .06 * (1 - front) * (r < 5), 1 if r == 0 else 0, .010, "neck" if r == 0 else f"h{r}")
    for side, k0 in ((-1, 0), (n + 1, n)):
        for r in range(R_ + 1): idx[side, r] = idx[-1, r] if (r == R_ and side > 0) else c.v(c.P[idx[k0, r]] + V(0, -.022, 0), 1., 1., 0, .010, "lip2")
    for r in range(R_):
        for k in range(-1, n + 1):
            q = (idx[k + 1, r], idx[k, r], idx[k, r + 1], idx[k + 1, r + 1]); c.q(*q, tag="turn" if k in (-1, n) else "hood", rc=((k + 1, r), (k, r), (k, r + 1), (k + 1, r + 1)), grp="HR" if k < n // 2 else "HL")
    return c.done(), dict(head=.0045, trunk=.012, h=.004, box=(V(-.24, -.26, 1.36), V(.24, .24, 1.92))), dict(bend=1.5e-4, rho=.62, g=(1.0, 1.0, 1.6), uneven=.08, tether=.026, crease=22., seed=33, stay=True)


def hood_down():
    """Hood lying on the back: a roll around the neck that widens into a bag behind. 40 columns like the hoodie, rows from inside the neck over the roll to the lower end."""
    c = C.Cage(); N = 40; idx = {}; rows = 11
    for k in range(N):
        a = rad(k * 9.); b = .5 - .5 * np.cos(a); sd = abs(np.sin(a)); bk = b ** 2.2; fw = st((.45 - b) / .45); n = HNECK(a); d = V(np.sin(a), np.cos(a), 0); f = max(0., np.cos(a))
        roll = .030 + .026 * sd + .020 * bk; out = .020 + .018 * sd + .040 * bk; drop = .034 + .050 * sd + .200 * bk
        prof = [(-.006, -.026, 1), (-.002, .000, 1), (.002 - .010 * bk, .55 * roll, 0), (.006 + .1 * out, .95 * roll, 0), (.45 * out, 1.12 * roll, 0), (.85 * out, .90 * roll, 0), (out + .008, .45 * roll, 0), (out + .012 + .016 * bk, .12 * roll - .30 * drop * (1 - fw), 0), (out + .010 + .026 * bk, -.62 * drop * (1 - .7 * fw), 0), (out + .002 + .018 * bk, -.94 * drop * (1 - .75 * fw), 0), (out - .012, -1.00 * drop * (1 - .8 * fw), 0), (out - .024 - .012 * bk, -.80 * drop * (1 - .8 * fw) - .010 * fw, 1)]
        for r, (o, z, pin) in enumerate(prof): idx[r, k] = c.v(n + d * o + V(0, 0, z), 1.07 if 2 <= r <= 9 else 1., 1.07 + .14 * bk if 2 <= r <= 9 else 1., pin, .006, f"d{r}")
    for r in range(rows):
        for k in range(N): l = (k + 1) % N; c.q(idx[r + 1, l], idx[r + 1, k], idx[r, k], idx[r, l], tag="down", rc=((k + 1, r + 1), (k, r + 1), (k, r), (k + 1, r)), grp="D")
    return c.done(), dict(trunk=.014, h=.004, box=(V(-.30, -.36, 1.10), V(.30, .30, 1.66))), dict(bend=4e-5, rho=.62, g=(1.6, 1.6, 2.8), uneven=.20, tether=.055, crease=12., seed=41, stay=True)


def bandana():
    """Tied behind the head, a corner hangs over the chest. 32 columns around the head (0 = front), rows from the upper edge down."""
    c = C.Cage(); N = 32; idx = {}; rows = 8
    for k in range(N):
        a = k / N * 2 * np.pi; f = .5 + .5 * np.cos(a); fr = max(0., np.cos(a)); d = V(np.sin(a), np.cos(a), 0); b = min(a, 2 * np.pi - a); top = 1.655 + .006 * np.exp(-b ** 2 / .09) + .004 * np.sin(a) ** 2 - .010 * (1 - f); tip = max(0., 1 - b / 1.75); low = 1.612 - .012 * (1 - abs(np.cos(a))) - .190 * (tip - .06 * np.exp(-(b / .20) ** 2)) - .010 * (b < 1.75)      # a square folded to a triangle: straight edges down to the corner
        for r in range(rows + 1):
            t = max(0, r - 1) / (rows - 1); z = top + (low - top) * t - (.0 if r else .012); h = np.clip((1.585 - z) / .10, 0, 1); w = .081 + .012 * t * fr + .022 * h * fr; p = V(w * d[0], (.094 + .010 * t * fr) * d[1] - .006 + .021 * np.exp(-(b / .24) ** 2) * np.exp(-((z - 1.640) / .034) ** 2), z); idx[r, k] = c.v(p, 1. + .13 * min(1., t * t * 1.6) * fr, 1.02, 1 if r < 2 else 0, (.0012 if r == 0 else .0042) + .010 * t * fr, f"b{r}")
    for r in range(rows):
        for k in range(N): l = (k + 1) % N; c.q(idx[r, k], idx[r, l], idx[r + 1, l], idx[r + 1, k], tag="band", rc=((k, r), (k + 1, r), (k + 1, r + 1), (k, r + 1)), grp="N")
    return c.done(), dict(head=.0035, trunk=.040, h=.004, box=(V(-.24, -.26, 1.30), V(.24, .26, 1.90))), dict(bend=.35e-5, rho=.14, g=(2.4, 2.4, 4.5), uneven=.10, tether=.045, crease=26., seed=52, stay=True)


# ================================================================ simulation (base_cloth.drape with stuffing and seams)
@nb.njit(cache=True, fastmath=True)
def _stuff(X, V_, N, W, room, F, lo, h, p, dt, lim):
    """Down filling: pushes outward until the baffle is as thick as the filling allows."""
    for i in range(len(X)):
        if W[i] == 0 or room[i] <= 0: continue
        d, a, b, c = C._sd(F, lo, h, X[i, 0], X[i, 1], X[i, 2]); q = min(1., max(0., (room[i] + lim - d) / lim)); s = p * q * dt; V_[i, 0] += N[i, 0] * s; V_[i, 1] += N[i, 1] * s; V_[i, 2] += N[i, 2] * s


@nb.njit(cache=True, fastmath=True)
def _tack(X, W, tgt, k, F, lo, h):
    """Quilting seams hold the outer cloth down on the lining."""
    for i in range(len(X)):
        if W[i] == 0 or tgt[i] <= 0: continue
        d, a, b, c = C._sd(F, lo, h, X[i, 0], X[i, 1], X[i, 2]); e = (tgt[i] - d) * k; X[i, 0] += a * e; X[i, 1] += b * e; X[i, 2] += c * e


def sim(cage, F, lo, h, levels=(2, 4, 12), steps=(600, 1000, 650), bend=1.2e-5, rho=.26, g=(1.2, 1.2, 2.5), mu=.6, seed=1, noise=.0012, hz=(600, 900, 1200), shear=2e-2, crease=22., uneven=.09, slack=(.25, .9, 1.), tether=.011, puff=None, stay=False, log=print):
    prev = None; Qs = cage.Q[np.array(cage.qtag) != "turn"]; QT = np.array(cage.qtag)[np.array(cage.qtag) != "turn"]; RC = np.array(cage.rc, float)[np.array(cage.qtag) != "turn"]
    for lv, S_ in enumerate(levels):
        t0 = time.time(); G, idx, w = C.subdivide(Qs, len(cage.P), S_); used = np.zeros(len(idx), bool); used[G.reshape(-1)] = True; mix = lambda a: (a[idx] * (w if np.ndim(a) == 1 else w[..., None])).sum(1); Q = C.quads_of(G); X0 = mix(cage.P); off = mix(cage.off); pinf = (mix(cage.pin.astype(float)) > .999) | ~used
        XT = mix(cage.twisted())
        if not stay: free = used; X0[free] = C._proj(X0[free], off[free], F, lo, h); XT[free] = C._proj(XT[free], off[free], F, lo, h)
        else:
            for A in (X0, XT): A[used] = _keep_out(A[used], off[used], F, lo, h)
        N0 = C._normals(XT, Q); n = len(X0); su, sv = mix(cage.su), mix(cage.sv); fr = np.clip((sv - 1) / .15, 0, 1); su = su + uneven * .45 * fr * C.smooth_noise(X0, seed + 40, .07); sv = sv + uneven * fr * C.smooth_noise(X0, seed + 41, .055); lim = (tether + .014 * np.clip((1.13 - sv) / .08, 0, 1)) * (1 + .45 * C.smooth_noise(X0, seed + 50, .09))
        if prev is None: X = X0 + noise * C.smooth_noise(X0, seed, .11)[:, None] * C._normals(X0, Q)
        else: X = C._smooth(refine(prev, levels[lv - 1], S_, G, n, X0), Q, 3 * S_ // levels[lv - 1] if not puff else S_ // levels[lv - 1], pinf); X = X + noise * .35 * C.smooth_noise(X0, seed + 7 * lv, .05)[:, None] * C._normals(X, Q)
        U = np.stack([G[:, :, :-1].reshape(-1), G[:, :, 1:].reshape(-1)], 1); Vv = np.stack([G[:, :-1].reshape(-1), G[:, 1:].reshape(-1)], 1); E = np.concatenate([U, Vv]); ty = np.r_[np.zeros(len(U)), np.ones(len(Vv))]; key = np.sort(E, 1); _, u = np.unique(key[:, 0] * n + key[:, 1], return_index=True); E, ty = E[u], ty[u]; ok = np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1) > 1e-7; E, ty = E[ok], ty[ok]
        L0 = np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1); sc = np.where(ty == 0, su[E].mean(1), sv[E].mean(1))
        room = np.zeros(n); tgt = np.zeros(n)
        if puff:                                                                                                 # seams = pattern rows: short and tacked down, the cloth between them is wide and stuffed
            t = np.abs(np.linspace(0, 1, S_ + 1) - .5) * 2; body = ~np.isin(QT, ("cuff",)); seam = np.zeros(n, bool); mid = np.zeros(n); g_ = G[body]; seam[g_[:, 0].reshape(-1)] = True; seam[g_[:, -1].reshape(-1)] = True; across = np.ones((len(g_), 1, S_ + 1)); fz = np.isin(np.array(cage.grp)[np.array(cage.qtag) != 'turn'][body], ('F', 'C')); c_ = RC[body][:, :, 0]; d_ = np.minimum(np.abs(c_ - 0), np.abs(c_ - 40)); s_t = np.linspace(0, 1, S_ + 1); zl = fz & (d_.min(1) == 0); lo0 = zl & (d_[:, 0] == 0); lo1 = zl & (d_[:, 1] == 0); across[lo0] = np.sqrt(np.clip(s_t / .55, 0, 1))[None, None]; across[lo1] = np.sqrt(np.clip((1 - s_t) / .55, 0, 1))[None, None]; seam[g_[lo0][:, :, 0].reshape(-1)] = True; seam[g_[lo1][:, :, -1].reshape(-1)] = True; np.maximum.at(mid, g_, np.broadcast_to((1 - t ** 2)[None, :, None], g_.shape) * across ** 2); room = np.where(mid > 0, off + puff['thick'] * np.sqrt(mid), 0.); tgt = np.where(seam & ~pinf, off, 0.); sc = np.where((ty == 0) & seam[E].all(1), np.minimum(sc, 1.0), np.where(ty == 0, sc + .07, sc))
        L1 = L0 * sc; o = np.random.RandomState(3).permutation(len(E)); o = o[np.argsort(o // 4096, kind="stable")]; E, L0, L1, ty = E[o], L0[o], L1[o], ty[o]; N, Cn, op = C._opposites(Q, n); ks = np.sort(E, 1); lut_k = ks[:, 0] * n + ks[:, 1]; so = np.argsort(lut_k); a = np.repeat(np.arange(n), 10); b = N.reshape(-1); ok = b >= 0; kk = np.minimum(a[ok], b[ok]) * n + np.maximum(a[ok], b[ok]); i = np.clip(np.searchsorted(lut_k[so], kk), 0, len(so) - 1); hit = lut_k[so][i] == kk; ra = np.where(hit, (L1 / L0)[so][i], 1.); s_ = np.zeros(n * 10); s_[ok] = np.linalg.norm(X0[a[ok]] - X0[b[ok]], axis=1) * ra; SL = s_.reshape(n, 10); lng = []
        for k, st_ in ((4, 1), (12, 3), (36, 7)):
            if k < S_ * 12 and not (puff and k > S_): r = C._walk(N, Cn, op, X0, SL, k, st_); lng.append((np.array([x[0] for x in r]), np.array([x[1] for x in r]), np.array([x[2] for x in r]) * 1.002)) if len(r) else None
        tri = np.array([(N[v, i], v, N[v, op[v, i]]) for v in range(n) for i in range(Cn[v]) if op[v, i] > i]); D1 = np.concatenate([Q[:, [0, 2]], Q[:, [1, 3]]]); D1 = D1[np.linalg.norm(X0[D1[:, 0]] - X0[D1[:, 1]], axis=1) > 1e-7]; Ls = np.linalg.norm(X0[D1[:, 0]] - X0[D1[:, 1]], axis=1) * (su[D1].mean(1) + sv[D1].mean(1)) / 2
        cell = L0.mean(); W = np.where(pinf, 0., 1. / (rho * cell * cell)); dt = 1. / hz[lv]; h2 = dt * dt; cb = np.full(len(tri), cell ** 2 / bend)
        if puff: cb = np.where(seam[tri[:, 1]], cb * 60, cb)
        D0 = (X0[tri[:, 0]] - 2 * X0[tri[:, 1]] + X0[tri[:, 2]]) * .25; P = X.copy(); Vel = np.zeros_like(X); head = -np.ones(1 << 18, np.int64); nxt = np.empty(n, np.int64); ns = steps[lv]; damp = .985 if lv < len(levels) - 1 else .97; o_ = np.full(n, .001)
        for s in range(ns):
            r_ = min(1., s / (ns * .4)); s0 = slack[lv - 1] if lv else 0.; f = s0 + (slack[lv] - s0) * r_; L = L0 + (L1 - L0) * f; A = X0 + (XT - X0) * (r_ if lv == 0 else 1.); X[pinf] = A[pinf]; P[:] = X; Vel[:, 2] -= g[lv] * dt
            if puff:
                if s % 5 == 0: Nn = C._normals(X, Q)
                _stuff(X, Vel, Nn, W, room, F, lo, h, puff["p"][lv] * min(1., .3 + r_), dt, .012)
            X += Vel * dt * (W > 0)[:, None]; rev = bool(s & 1)
            for I, J, Lk in lng: C._dist(X, W, I, J, Lk, 0., h2, True, rev)
            C._dist(X, W, E[:, 0], E[:, 1], L, 1e-6, h2, False, rev); C._dist(X, W, D1[:, 0], D1[:, 1], Ls, shear, h2, False, rev); C._bend(X, W, tri, cb, h2, D0, rev, (1e3, 1e3, crease, crease)[min(lv, 3)] * cell * cell); C._tether(X, A, N0, W, lim, .25)
            if puff: _tack(X, W, tgt, puff["pull"], F, lo, h)
            C._contact(X, P, W, o_, F, lo, h, mu)
            if s % 4 == 0 and lv > 0: C._self(X, X0, W, cell * 1.05, head, nxt, cell * 3.2)
            Vel = (X - P) / dt * damp; sp = np.linalg.norm(Vel, axis=1); Vel *= np.where(sp > 1.2, 1.2 / np.maximum(sp, 1e-9), 1.)[:, None]
        L = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1); log(f"   level {S_}: {n} points, cell {cell * 1000:.1f} mm, stretch {np.percentile(L / L1, 5):.3f}..{np.percentile(L / L1, 95):.3f}, speed {np.median(sp):.3f} m/s, {time.time() - t0:.0f} s"); prev = (X, G)
    return X, G, Qs


def refine(prev, a, b, G, n, X0):
    X, g = prev; k = b // a; out = np.zeros((n, 3)); cnt = np.zeros(n); f = np.arange(b + 1) / k; i = np.minimum(f.astype(int), a - 1); t = f - i; p = X[g]; u, v = t[None, None, :, None], t[None, :, None, None]; A = p[:, i][:, :, i] * (1 - v) * (1 - u) + p[:, i + 1][:, :, i] * v * (1 - u) + p[:, i][:, :, i + 1] * (1 - v) * u + p[:, i + 1][:, :, i + 1] * v * u; np.add.at(out, G.reshape(-1), A.reshape(-1, 3)); np.add.at(cnt, G.reshape(-1), 1); out[cnt == 0] = X0[cnt == 0]; return out / np.maximum(cnt, 1)[:, None]


def _keep_out(X, off, F, lo, h):
    """Only pushes points out that are too deep (free hanging cloth keeps its shape)."""
    X = np.ascontiguousarray(X).copy(); C._contact(X, X.copy(), np.ones(len(X)), np.minimum(off, .004), F, lo, h, 0.); C._contact(X, X.copy(), np.ones(len(X)), np.minimum(off, .004), F, lo, h, 0.); return X


# ================================================================ hems turned inside
def turn_in(cage, X, Gs, Qs, S, depth=.016, thick=.0042):
    """Fine points of all quads, the ones tagged "turn" included: they follow the edge they hang on, run inward and lie behind the cloth."""
    qt = np.array(cage.qtag); G, idx, w = C.subdivide(cage.Q, len(cage.P), S); Y = np.full((len(idx), 3), np.nan); Y[G[qt != "turn"]] = X[Gs]; tq = np.flatnonzero(qt == "turn")
    if not len(tq): return Y, G, idx, w
    Ns = C._normals(X, C.quads_of(Gs)); NY = np.zeros_like(Y); NY[G[qt != "turn"]] = Ns[Gs]; lip = np.array([t == "lip2" for t in cage.tag]); acc = np.zeros((len(idx), 3)); cnt = np.zeros(len(idx)); t = np.arange(S + 1) / S
    for q in tq:
        on = lip[cage.Q[q]]; g = G[q]                                                                            # which side lies on the cloth?
        if on[2] and on[3]: g_ = g
        elif on[0] and on[1]: g_ = g[::-1]
        elif on[1] and on[2]: g_ = g.T
        else: g_ = g.T[::-1]
        e = g_[0]; P, N = Y[e], NY[e]; nb_ = _inner(Y, G, qt, e, S); D = P - nb_; D = -(D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9)); D -= N * (D * N).sum(1, keepdims=True); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9
        for i in range(S + 1): a = min(1., t[i] / .18); acc[g_[i]] += P + D * depth * max(0., t[i] - .06) - N * thick * np.sin(a * np.pi / 2); cnt[g_[i]] += 1
    m = np.isnan(Y[:, 0]); Y[m] = acc[m] / np.maximum(cnt[m], 1)[:, None]; return Y, G, idx, w


_in = {}
def _inner(Y, G, qt, e, S):
    """Points one third of a quad away from the edge e on the cloth side."""
    k = id(G)
    if k not in _in:
        d = {}
        for q in np.flatnonzero(qt != "turn"):
            g = G[q]
            for line, deep in ((g[0], g[S // 3]), (g[S], g[S - S // 3]), (g[:, 0], g[:, S // 3]), (g[:, S], g[:, S - S // 3])): d[tuple(sorted((int(line[0]), int(line[S]))))] = (line, deep)
        _in[k] = d
    line, deep = _in[k][tuple(sorted((int(e[0]), int(e[S]))))]; return Y[deep] if line[0] == e[0] else Y[deep[::-1]]


GARMENTS = {f.__name__: f for f in (hoodie, jeans, puffer, hood_up, hood_down, bandana)}


def make(name, quick=False, log=lambda *a: print(*a, flush=True)):
    t = time.time(); cage, fk, sk = GARMENTS[name](); F, lo, h = field(**fk); log(f"{name}: {len(cage.P)} cage points, {len(cage.Q)} quads, field {F.shape} {time.time() - t:.0f} s"); stay = sk.get("stay")
    if not stay: C.relax(cage, F, lo, h, keep=np.array([not any(x in t_ for x in ("yoke", "chest", "gusset", "crotch", "sleeve0", "leg0")) or p for t_, p in zip(cage.tag, cage.pin)])) if name != "jeans" else C.relax(cage, F, lo, h)
    lv = (2, 4) if quick else (2, 4, 12); X, Gs, Qs = sim(cage, F, lo, h, levels=lv, log=log, **sk); S = lv[-1]; G0, i0, w0 = C.subdivide(Qs, len(cage.P), S); used = np.zeros(len(X), bool); used[Gs.reshape(-1)] = True; fix = ((cage.pin[i0] * (w0 > 0)).max(1) > 0) | ~used
    X = C.untangle(X, C.quads_of(Gs), fix, log=log); Y, G, idx, w = turn_in(cage, X, Gs, Qs, S, depth=.026 if name == "hood_up" else .016); P = C.fit(cage, Y, G, idx, w); os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f"{OUT}/{name}{'_quick' if quick else ''}.npz", X=Y.astype(np.float32), G=G.astype(np.int32), idx=idx.astype(np.int32), w=w.astype(np.float32), P=P.astype(np.float32), P0=cage.P.astype(np.float32), Q=cage.Q.astype(np.int32), tag=np.array(cage.tag), qtag=np.array(cage.qtag), pin=cage.pin, rc=np.array(cage.rc, np.float32), grp=np.array(cage.grp)); log(f"{name} saved, {time.time() - t:.0f} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    for n in [x for x in a if x in GARMENTS] or list(GARMENTS): make(n, "--quick" in a)
