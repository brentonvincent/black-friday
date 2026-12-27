"""Black Friday - gloves, boots and head of the base person: quad cages (game topology) plus the fine surface behind them.

Every part is saved like the draped garments of base_cloth.py:  P cage points, Q quads (a b c d = top left, top right, bottom right, bottom left seen from outside),
X fine points, G lattice of fine points per quad, qtag a label per quad, rc the column and row of every quad corner. base_uv.py unwraps the cages, base_bake.py paints and bakes.
Only right hand and right foot are made; the game mesh mirrors them.

~/gen3d/.venv/bin/python -B art/characters/base_parts.py [glove] [boot] [sole] [head] [hood]     -> art/characters/base_src/<part>.npz
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import base_sdf as B, base_rig as R, base_cloth as C
import numba as nb
SRC = C.SRC; V = C.V


# ================================================================ analytic distance at points
@nb.njit(parallel=True, cache=True, fastmath=True)
def _sdf(X, Q, G, gk, ka):
    n = len(X); D = np.empty(n); ng = len(gk)
    for i in nb.prange(n):
        acc = np.full(ng, 1e3)
        for m in range(len(Q)): g = G[m]; acc[g] = B._smin(acc[g], B._prim(X[i, 0], X[i, 1], X[i, 2], Q[m]), gk[g])
        d = 1e3
        for g in range(ng): d = B._smin(d, acc[g], ka)
        D[i] = d
    return D


class Shape:
    """Smooth union of primitive groups [(k, [prims])], evaluated at any point."""
    def __init__(s, groups, ka): s.Q = np.array([np.resize(np.concatenate([p, np.zeros(20)]), 20) for _, ps in groups for p in ps]); s.G = np.array([i for i, (_, ps) in enumerate(groups) for _ in ps], np.int64); s.k = np.array([g[0] for g in groups], float); s.ka = ka

    def d(s, X): return _sdf(np.ascontiguousarray(X, float), s.Q, s.G, s.k, s.ka)

    def grad(s, X, e=4e-4):
        g = np.stack([s.d(X + V(*(e * (k == j) for j in range(3)))) - s.d(X - V(*(e * (k == j) for j in range(3)))) for k in range(3)], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)

    def project(s, X, off=0., it=8):
        for _ in range(it): X = X + s.grad(X) * (off - s.d(X))[:, None] * .9
        return X


def edges(Q): E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]); return np.unique(np.sort(E[E[:, 0] != E[:, 1]], 1), axis=0)


def even(P, Q, project, it=40, w=.5, fix=None):
    """Slide the cage points over the surface until the quads are even."""
    E = edges(Q); n = len(P); cnt = np.maximum(np.bincount(E.reshape(-1), minlength=n), 1)[:, None]; free = np.ones(n, bool) if fix is None else ~fix
    for _ in range(it): S = np.stack([np.bincount(E[:, 0], P[E[:, 1], k], n) + np.bincount(E[:, 1], P[E[:, 0], k], n) for k in range(3)], 1) / cnt; P = P.copy(); P[free] += w * (S[free] - P[free]); P[free] = project(P[free])
    return P


class Build(C.Cage):
    """Cage that also stores the (column, row) of every quad corner."""
    def __init__(s): super().__init__(); s.rc = []

    def quad(s, q, cr, tag): s.Q.append(tuple(q)); s.rc.append(cr); s.qtag.append(tag)

    def tube(s, rings, tag, col0=0, row0=0, closed=True, tags=None, flip=False):
        """rings: lists of vertex ids, first ring at the top. Columns run clockwise seen from the ring's front end so that quads face outward (flip turns them)."""
        n = len(rings[0])
        for r in range(len(rings) - 1):
            for k in range(n if closed else n - 1):
                l = (k + 1) % n; q = (rings[r][k], rings[r][l], rings[r + 1][l], rings[r + 1][k]); cr = ((col0 + k, row0 + r), (col0 + k + 1, row0 + r), (col0 + k + 1, row0 + r + 1), (col0 + k, row0 + r + 1))
                if flip: q = (q[1], q[0], q[3], q[2]); cr = (cr[1], cr[0], cr[3], cr[2])
                s.quad(q, cr, tags[r] if tags else tag)


def outward(b, shape_center=None, normal=None):
    """Check that quads face away from the surface: returns the share that does."""
    P, Q = b.P, b.Q; n = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); g = normal(P[Q].mean(1)); return float((np.einsum("ij,ij->i", n, g) < 0).mean())


def save(name, b, X, G, idx, w, **extra):
    from base_cloth import weld
    G = weld(G, b.Q)
    os.makedirs(SRC, exist_ok=True); np.savez_compressed(f"{SRC}/{name}.npz", X=X.astype(np.float32), G=G.astype(np.int32), idx=idx.astype(np.int32), w=w.astype(np.float32), P=b.P.astype(np.float32), P0=b.P.astype(np.float32), Q=b.Q.astype(np.int32), tag=np.array(b.tag), qtag=np.array(b.qtag), rc=np.array(b.rc, np.float32), **extra)
    print(f"{name}: {len(b.P)} cage points, {len(b.Q)} quads, {len(X)} fine points", flush=True)


# ================================================================ glove (right hand)
def glove_shape():
    P = B.hand_frame(); hp = R.HAND_PALM; g = B.hand_prims(.0014); g[0] = (.012, g[0][1] + [B.cone(P(-.046, .000, -.001), P(.010, .001, .000), .0325, .0270, hp, .80)]); fj = [B.finger_joints(n)[0] for n in B.FINGERS]; web = []
    for i in range(3):
        for t, r in ((.10, .0100), (.30, .0085), (.42, .0070)): a, b = B._lerp(fj[i][0], fj[i][1], t), B._lerp(fj[i + 1][0], fj[i + 1][1], t); web.append(B.cone(P(*a), P(*b), r, r))
    g.append((.004, web)); thumb_web = [B.cone(P(.050, .030, .012), P(.078, .034, .006), .0095, .0070)]; g.append((.006, thumb_web)); g.append((.003, [B.ell(P(*(fj[i][0] + (0, 0, -.0095))), (.0105, .0088, .0050), np.array([R.HAND_DIR, R.HAND_THUMB, R.HAND_PALM]).T) for i in range(4)]))
    return Shape(g, .0075)


def glove():
    b = Build(); H = B.hand_frame(); sh = glove_shape(); names = list(B.FINGERS); fj = [B.finger_joints(n) for n in names]
    kn = [.0385, .0275, .0170, .0065, -.0037, -.0140, -.0238, -.0335, -.0425]; wr = [.0290, .0215, .0145, .0070, 0, -.0070, -.0145, -.0215, -.0290]; kal = np.interp(kn[::-1], [-.0335, -.0140, .0065, .0275], [.0845, .0925, .0965, .0935])[::-1]
    als = [-.036, -.016, .004, .024, .044, .062, .078, None]; rings = []                               # ring: b0..b8, pinky side, p8..p0, index side  = 20
    for r, al in enumerate(als):
        f = 0 if r < 2 else min(1., (als[r] - .004) / .080 + .12) if al is not None else 1.; f = max(f, 0); th = [B._lerp(np.array(wr[j]), np.array(kn[j]), f) for j in range(9)]; a_ = [al if al is not None else kal[j] for j in range(9)]
        if al is not None and al > .05: a_ = [al + (kal[j] - .0935) * f for j in range(9)]
        ring = [b.v(H(a_[j], th[j], -.022)) for j in range(9)] + [b.v(H(a_[8], th[8] - .006, .001))] + [b.v(H(a_[j], th[j], .022)) for j in range(8, -1, -1)] + [b.v(H(a_[0], th[0] + .006, .001))]; rings.append(ring)
    hole = {(r, k) for r in (3, 4) for k in (17, 18, 19)}                                           # thumb: between p1 .. p0 .. index side .. b0
    for r in range(len(rings) - 1):
        for k in range(20):
            if (r, k) in hole: continue
            l = (k + 1) % 20; b.quad((rings[r][k], rings[r][l], rings[r + 1][l], rings[r + 1][k]), ((k, r), (k + 1, r), (k + 1, r + 1), (k, r + 1)), "cuff" if r < 2 else "back" if k < 8 else "palm" if 9 < k < 18 else "side")
    K = rings[-1]; back = K[:9]; pk = K[9]; palm = K[10:19][::-1]; ix = K[19]
    def fframe(i, seg):
        q = fj[i][0]; d = q[seg + 1] - q[seg]; d = d / np.linalg.norm(d); up = V(d[2], 0, -d[0]); up /= np.linalg.norm(up); return d, up, np.cross(d, up)     # up = back of the finger
    webs = {}; base = []
    for i in range(4):
        q, rad = fj[i]; t = .44; c = B._lerp(q[0], q[1], t); d, up, sd = fframe(i, 0); s_ = 1. if sd[1] > 0 else -1.; sd = sd * s_                                                              # sd: toward the thumb side
        base.append((c, up, sd, rad[0]))
    back2 = {}; palm2 = {}
    for j in range(9):
        own = [i for i in range(4) if 2 * i <= j <= 2 * i + 2]; pb, pp = [], []
        for i in own: c, up, sd, r = base[i]; o = (2 * i + 1 - j); pb.append(c + sd * o * r * .72 + up * r * (1. if o == 0 else .72)); pp.append(c + sd * o * r * .72 - up * r * (1. if o == 0 else .72))
        back2[j] = b.v(H(*np.mean(pb, 0))); palm2[j] = b.v(H(*np.mean(pp, 0)))
    for i in range(3): webs[i] = b.v(H(*((base[i][0] + base[i + 1][0]) / 2 - V(.002, 0, 0))))
    c, up, sd, r = base[0]; ix2 = b.v(H(*(c + sd * r))); c, up, sd, r = base[3]; pk2 = b.v(H(*(c - sd * r))); row = len(rings) - 1
    top = [back2[j] for j in range(9)]; bot = [palm2[j] for j in range(9)]; ring2 = top + [pk2] + bot[::-1] + [ix2]
    for k in range(20): l = (k + 1) % 20; b.quad((K[k], K[l], ring2[l], ring2[k]), ((k, row), (k + 1, row), (k + 1, row + 1), (k, row + 1)), "knuckle" if k < 8 else "palm" if 9 < k < 18 else "side")
    for i in range(4):                                                                              # finger tubes: 8 columns: back 3, outer side, palm 3, inner side
        q, rad = fj[i]; r0 = [back2[2 * i], back2[2 * i + 1], back2[2 * i + 2], webs[i] if i < 3 else pk2, palm2[2 * i + 2], palm2[2 * i + 1], palm2[2 * i], webs[i - 1] if i > 0 else ix2]; tube = [r0]
        st = [(0, .74), (0, .96), (1, .16), (1, .60), (1, .94), (2, .20), (2, .90)]
        for sg, t in st:
            d, up, sd = fframe(i, sg); sd = sd * (1. if sd[1] > 0 else -1.); c = B._lerp(q[sg], q[sg + 1], t); r = B._lerp(rad[sg], rad[sg + 1], t) * 1.05
            if t > .9 or t < .18: d2, u2, s2 = fframe(i, min(2, sg + 1) if t > .9 else sg - 1); up = R._n(up + u2 * (.8 if t > .9 else .6))
            tube.append([b.v(H(*(c + sd * r * np.cos(a) + up * r * np.sin(a)))) for a in np.radians((45, 90, 135, 180, 225, 270, 315, 0))])
        d, up, sd = fframe(i, 2); tip = q[3] + d * rad[3]; cap = [b.v(H(*(q[3] + d * rad[3] * .72 + sd * x * rad[3] * .5 * (1 if sd[1] > 0 else -1) + up * y * rad[3] * .5))) for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; col = 24 + 10 * i
        b.tube(tube, "finger", col0=col, row0=8); L = tube[-1]; e = [L[0], L[1], L[2], L[3], L[4], L[5], L[6], L[7]]
        ca, cb, cc, cd = cap                                                                        # rounded end
        w = len(tube) - 1 + 8; cr = lambda k, z: (col + k, w + z)
        for a_, b_, c_, d_, k in ((e[0], e[1], cb, ca, 0), (e[1], e[2], cb, None, 1), (e[2], e[3], cc, cb, 2), (e[3], e[4], cc, None, 3), (e[4], e[5], cd, cc, 4), (e[5], e[6], cd, None, 5), (e[6], e[7], ca, cd, 6), (e[7], e[0], ca, None, 7)):
            if d_ is None: b.quad((a_, b_, c_, c_), (cr(k, 0), cr(k + 1, 0), cr(k + .5, 1), cr(k + .5, 1)), "tip")
            else: b.quad((a_, b_, c_, d_), (cr(k, 0), cr(k + 1, 0), cr(k + 1, 1), cr(k, 1)), "tip")
        b.quad((ca, cb, cc, cd), (cr(0, 1), cr(1, 1), cr(1, 2), cr(0, 2)), "tip")
    # thumb: ring of 10 from the hole
    T = [np.array(p) for p in B.THUMB]; rt = B.THUMB_R; h = [rings[3][17], rings[3][18], rings[3][19], rings[3][0], rings[4][0], rings[5][0], rings[5][19], rings[5][18], rings[5][17], rings[4][17]]; cen = np.mean([b.P[i] for i in h], 0); tb = [h]
    Oh = H(0, 0, 0); toh = lambda p: V(np.dot(p - Oh, R.HAND_DIR), np.dot(p - Oh, R.HAND_THUMB), np.dot(p - Oh, R.HAND_PALM)); hv = [toh(b.P[i]) for i in h]; hc = np.mean(hv, 0)
    def tframe(sg): d = R._n(T[sg + 1] - T[sg]); e1 = hv[2] - hc; e1 = R._n(e1 - d * np.dot(e1, d)); return d, e1, np.cross(d, e1)
    ang = []; d, e1, e2 = tframe(1)
    for p in hv: q = p - hc; ang.append(np.arctan2(np.dot(q, e2), np.dot(q, e1)))
    ang = np.unwrap(ang); ang = np.linspace(ang[0], ang[0] + np.sign(ang[-1] - ang[0]) * 2 * np.pi, 11)[:10]
    for sg, t in ((1, .10), (1, .55), (1, .95), (2, .25), (2, .92)):
        d, e1, e2 = tframe(sg); c = B._lerp(T[sg], T[sg + 1], t); r = B._lerp(rt[sg], rt[sg + 1], t) * 1.05; tb.append([b.v(H(*(c + e1 * r * np.cos(a) + e2 * r * np.sin(a)))) for a in ang])
    b.tube(tb, "thumb", col0=70, row0=8); d, e1, e2 = tframe(2); tip = T[3] + d * rt[3]; L = tb[-1]; inner = [b.v(H(*(tip - d * rt[3] * .22 + (e1 * np.cos(a) + e2 * np.sin(a)) * rt[3] * .55))) for a in ang[::2]]; cr = lambda k, z: (70 + k, 13 + z)
    for k in range(5): b.quad((L[2 * k], L[2 * k + 1], inner[k], inner[k]), (cr(2 * k, 0), cr(2 * k + 1, 0), cr(2 * k + .5, 1), cr(2 * k + .5, 1)), "tip"); b.quad((L[2 * k + 1], L[(2 * k + 2) % 10], inner[(k + 1) % 5], inner[k]), (cr(2 * k + 1, 0), cr(2 * k + 2, 0), cr(2 * k + 2, 1), cr(2 * k + 1, 1)), "tip")
    b.quad((inner[0], inner[1], inner[2], inner[2]), (cr(0, 1), cr(1, 1), cr(1, 2), cr(1, 2)), "tip"); b.quad((inner[0], inner[2], inner[3], inner[4]), (cr(0, 1), cr(1, 2), cr(0, 3), cr(-1, 2)), "tip"); b.done()
    pos = sh.project(b.P, it=14); b.P = even(pos, b.Q, lambda p: sh.project(p, it=2), it=5, w=.35, fix=np.isin(np.arange(len(b.P)), b.Q[[t == "tip" for t in b.qtag]])); share = outward(b, normal=sh.grad)
    if share > .5: b.Q = b.Q[:, [1, 0, 3, 2]]; b.rc = [(c[1], c[0], c[3], c[2]) for c in b.rc]; share = 1 - share
    print("glove: quads facing inward", round(share, 3)); G, idx, w = C.subdivide(b.Q, len(b.P), 8); X = (b.P[idx] * w[..., None]).sum(1); X = sh.project(X, it=8); save("glove", b, X, G, idx, w)


# ================================================================ boot (right foot).  Foot space: f forward from the ankle, l to the outside, z up from the floor
FA = R.HEAD["foot_r"] * (1, 1, 0); FF = R._n((R.TAIL["toe_r"] - R.HEAD["foot_r"]) * (1, 1, 0)); FL = np.cross(FF, V(0, 0, 1))
SOLE = np.array([(-.093, 0), (-.088, .020), (-.070, .036), (-.040, .041), (.000, .039), (.045, .040), (.090, .048), (.130, .053), (.165, .049), (.195, .036), (.214, .016), (.221, -.006), (.214, -.027), (.195, -.042), (.165, -.050), (.130, -.0505), (.090, -.043), (.045, -.035), (.000, -.034), (-.040, -.038), (-.070, -.035), (-.088, -.020)])
def foot(f, l, z): return FA + np.multiply.outer(f, FF) + np.multiply.outer(l, FL) + np.multiply.outer(z, V(0, 0, 1.))
def sole_z(f): return np.interp(f, [-.09, -.02, .03, .09, .14, .19, .222], [.0365, .0355, .030, .0235, .0225, .0265, .034])          # top edge of the sole
def floor_z(f): return np.interp(f, [-.093, -.080, -.015, -.010, .030, .060, .140, .180, .222], [.004, 0, 0, .008, .008, .001, 0, .003, .0135])


def spline(P, t, closed=False):
    """Catmull-Rom through the rows of P at parameter t (0 .. len-1, closed: 0 .. len)."""
    P = np.asarray(P, float); n = len(P); t = np.asarray(t, float); i = np.floor(t).astype(int); i = i if closed else np.clip(i, 0, n - 2); u = (t - i)[..., None]; g = (lambda k: P[k % n]) if closed else (lambda k: P[np.clip(k, 0, n - 1)]); a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    if not closed: a = np.where((i == 0)[..., None], 2 * b - c, a); d = np.where((i == n - 2)[..., None], 2 * c - b, d)
    return b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))


#        top f    z      bottom f  z     half width  dome   square   shift to the outside
BOOT = [(.2160, .0450, .2160, .0340, .0125, .00, 2.0, -.006),
        (.2130, .0550, .2145, .0260, .0265, .06, 2.1, -.006), (.2030, .0655, .2060, .0210, .0380, .11, 2.2, -.0045), (.1830, .0735, .1860, .0170, .0450, .15, 2.35, -.002), (.1560, .0790, .1590, .0140, .0495, .18, 2.4, 0), (.1280, .0860, .1290, .0130, .0505, .20, 2.4, .001),
        (.1010, .0965, .0980, .0140, .0470, .20, 2.35, .002), (.0775, .1090, .0650, .0160, .0425, .18, 2.3, .002), (.0600, .1250, .0280, .0180, .0395, .12, 2.25, .001), (.0510, .1440, -.0200, .0200, .0385, .05, 2.2, .0), (.0480, .1640, -.0700, .0280, .0390, .01, 2.15, -.001),
        (.0500, .1840, -.0830, .0630, .0400, 0, 2.1, -.002), (.0545, .2030, -.0770, .1130, .0430, 0, 2.05, -.004), (.0600, .2220, -.0660, .1650, .0480, 0, 2.0, -.006), (.0650, .2410, -.0590, .2130, .0520, 0, 2.0, -.0075), (.0690, .2600, -.0560, .2560, .0545, 0, 2.0, -.0085)]
BOOT_COLS = 20


def boot_surface(col, row, off=0.):
    """Upper of the boot at any (column, row); column 0 = middle of the instep, 5 = outside, 10 = sole / heel, 15 = inside."""
    B_ = np.array(BOOT); col, row = np.broadcast_arrays(np.asarray(col, float), np.asarray(row, float)); sh = col.shape; col, row = col.reshape(-1), row.reshape(-1); q = spline(B_, row); out = np.empty((len(col), 3)); th = np.linspace(0, np.pi, 129); c, s_ = np.cos(th), np.sin(th)
    for sg in (1, -1):
        cc = np.mod(col, BOOT_COLS); half = cc <= BOOT_COLS / 2 if sg > 0 else cc > BOOT_COLS / 2; u = (cc if sg > 0 else BOOT_COLS - cc)[half] / (BOOT_COLS / 2); Q = q[half]; e = 2 / Q[:, 6:7]; x = Q[:, 4:5] * np.abs(s_) ** e * (1 - Q[:, 5:6] * c) * sg + Q[:, 7:8]; y = np.sign(c) * np.abs(c) ** e
        f = (Q[:, 0:1] + Q[:, 2:3]) / 2 + (Q[:, 0:1] - Q[:, 2:3]) / 2 * y; z = (Q[:, 1:2] + Q[:, 3:4]) / 2 + (Q[:, 1:2] - Q[:, 3:4]) / 2 * y
        d = np.sqrt(np.diff(x, axis=1) ** 2 + np.diff(f, axis=1) ** 2 + np.diff(z, axis=1) ** 2); L = np.concatenate([np.zeros((len(d), 1)), np.cumsum(d, 1)], 1); L /= L[:, -1:]; k = np.array([np.searchsorted(L[i], u[i], side="right") - 1 for i in range(len(u))]); k = np.clip(k, 0, 127); i = np.arange(len(u)); t = np.clip((u - L[i, k]) / (L[i, k + 1] - L[i, k] + 1e-12), 0, 1); m = lambda a: a[i, k] + (a[i, k + 1] - a[i, k]) * t; out[half] = foot(m(f), m(x), m(z))
    return out.reshape(sh + (3,))


def lattice(fn, rc, S):
    """Fine points of quads given by their corner (column, row) values and a surface function."""
    rc = np.asarray(rc, float); t = np.arange(S + 1) / S; u, v = np.meshgrid(t, t); a, b, c, d = (rc[:, k, None, None, :] for k in range(4)); u, v = u[None, ..., None], v[None, ..., None]; p = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * u * v + d * (1 - u) * v; return fn(p[..., 0], p[..., 1])


def weld(b, S, L):
    """Lattice points per quad (nq, S+1, S+1, 3) -> shared fine points."""
    G, idx, w = C.subdivide(b.Q, len(b.P), S); X = np.zeros((len(idx), 3)); n = np.zeros(len(idx)); np.add.at(X, G.reshape(-1), L.reshape(-1, 3)); np.add.at(n, G.reshape(-1), 1); return X / n[:, None], G, idx, w


def boot():
    b = Build(); nr = len(BOOT); N = BOOT_COLS; rings = [[b.v(p) for p in boot_surface(np.arange(N), np.full(N, float(r)))] for r in range(nr)]
    for r in range(nr - 1):
        for k in range(N):
            l = (k + 1) % N; p = np.array([b.P[i] for i in (rings[r][k], rings[r][l], rings[r + 1][k], rings[r + 1][l])]); f = (p - FA) @ FF
            if r < 11 and np.all(p[:, 2] < sole_z(f) - .004): continue                               # hidden inside the sole
            b.quad((rings[r][l], rings[r][k], rings[r + 1][k], rings[r + 1][l]), ((k + 1, r), (k, r), (k, r + 1), (k + 1, r + 1)), "vamp" if r < 7 else "shaft")
    t = rings[0]; cr = lambda k, z: (k if k <= 10 else k - N, z)
    for i in range(N // 2): q = (t[i], t[i + 1], t[(N - i - 1) % N], t[(N - i) % N]); q = q if i else (t[0], t[1], t[N - 1], t[N - 1]); b.quad(q, ((i, 0), (i + 1, 0), (i + 1, 0), (i, 0)), "toe")
    b.done(); used = np.unique(b.Q); m = -np.ones(len(b.P), int); m[used] = np.arange(len(used)); b.P = b.P[used]; b.tag = [b.tag[i] for i in used]; b.Q = m[b.Q]; toe = np.array([x == "toe" for x in b.qtag]); G, idx, w = C.subdivide(b.Q, len(b.P), 12); X = (b.P[idx] * w[..., None]).sum(1); L = lattice(boot_surface, np.array(b.rc)[~toe], 12); X[G[~toe].reshape(-1)] = L.reshape(-1, 3); n = C._normals(X, C.quads_of(G)); c = X.mean(0); print("boot normals outward:", round(float((np.einsum("ij,ij->i", n, X - c) > 0).mean()), 2)); save("boot", b, X, G, idx, w)


def sole_outline(rim=.0032):
    """SOLE moved onto the footprint of the upper, plus a narrow welt."""
    c, r = np.meshgrid(np.arange(0, 20, .1), np.arange(0, 11.01, .05)); p = boot_surface(c.reshape(-1), r.reshape(-1)) - FA; f, l, z = p @ FF, p @ FL, p[:, 2]; m = np.abs(z - sole_z(f) - .004) < .006; f, l = f[m], l[m]; ctr = V(.06, 0); out = []
    for i, o in enumerate(SOLE):
        t = SOLE[(i + 1) % len(SOLE)] - SOLE[i - 1]; n = V(-t[1], t[0]); n /= np.linalg.norm(n); n = n if n @ (o - ctr) > 0 else -n; d = (np.stack([f, l], 1) - o) @ n; side = np.abs((f - o[0]) * -n[1] + (l - o[1]) * n[0]); k = side < .010; out.append(o + n * (d[k & (d > -.03)].max() + rim if (k & (d > -.03)).any() else 0.))
    return np.array(out)


_ol = []
def _outline():
    if not _ol: _ol.append(sole_outline())
    return _ol[0]


def sole_surface(col, row):
    """Rows: 0 inner lip, 1 upper edge, 2 lower edge of the side wall, 3 tread edge."""
    O = _outline(); o = spline(O, np.mod(col, len(O)), closed=True); e = 1e-3; t = spline(O, np.mod(col + e, len(O)), closed=True) - spline(O, np.mod(col - e, len(O)), closed=True); nrm = np.stack([-t[..., 1], t[..., 0]], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-12
    if np.einsum("...i,...i->...", nrm, o - (.06, 0)).mean() < 0: nrm = -nrm
    k = [0, 1, 2, 3]; off = np.interp(row, k, [-.0110, .0020, .0030, -.0010]); p = o + nrm * off[..., None]; zt, zb = sole_z(o[..., 0]), floor_z(o[..., 0]); z = np.where(row <= 1, zt + .0015 * np.clip(row, 0, 1) + .0005, np.where(row <= 2, zt + .002 + (zb + .010 - zt - .002) * np.clip(row - 1, 0, 1), zb + .010 - .010 * np.clip(row - 2, 0, 1))); return foot(p[..., 0], p[..., 1], z)


def sole():
    b = Build(); n = len(SOLE); rings = [[b.v(p) for p in sole_surface(np.arange(n).astype(float), np.full(n, float(r)))] for r in range(4)]
    for r in range(3):
        for k in range(n): l = (k + 1) % n; b.quad((rings[r][l], rings[r][k], rings[r + 1][k], rings[r + 1][l]), ((k + 1, r), (k, r), (k, r + 1), (k + 1, r + 1)), "wall")
    t = rings[3]
    for i in range(n // 2): j = lambda x: (n - x) % n; q = (t[i + 1], t[i], t[j(i)], t[j(i + 1)]) if i > 0 else (t[1], t[0], t[n - 1], t[n - 1]); b.quad(q, ((i + 1, 3), (i, 3), (i, 4), (i + 1, 4)), "tread")
    b.done(); wall = np.array([x == "wall" for x in b.qtag]); S = 12; G, idx, w = C.subdivide(b.Q, len(b.P), S); X = (b.P[idx] * w[..., None]).sum(1); Lw = lattice(sole_surface, np.array(b.rc)[wall], S); X[G[wall].reshape(-1)] = Lw.reshape(-1, 3); nn = C._normals(X, C.quads_of(G)); c = X.mean(0); print("sole normals outward:", round(float((np.einsum("ij,ij->i", nn, X - c) > 0).mean()), 2)); save("sole", b, X, G, idx, w)


if __name__ == "__main__":
    PARTS = {k: f for k, f in globals().items() if k in ("glove", "boot", "sole", "head", "hood")}
    for n in ([a for a in sys.argv[1:] if a in PARTS] or list(PARTS)): t = time.time(); PARTS[n](); print(f"  {time.time() - t:.1f} s", flush=True)
