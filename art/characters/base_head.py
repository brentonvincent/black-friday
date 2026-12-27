"""Black Friday - the head: skin around the eyes, two real eyes, and the knitted balaclava draped over the skull. Same file format as base_parts.py.

~/gen3d/.venv/bin/python -B art/characters/base_head.py [face] [eye] [hood]     -> art/characters/base_src/<part>.npz
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import base_sdf as B, base_rig as R, base_cloth as C, base_parts as P_
V = C.V

EYE = V(.0318, .0592, 1.6840); EYE_R = .0121                                                        # right eye ball
SLOT = (.0590, 1.6640, 1.7110)                                                                      # half width, lower and upper edge of the opening in the balaclava


def head_groups(cloth=False):
    """Skull and face as smooth shapes. cloth: hollows filled in the way knit fabric spans them."""
    E, O = B.ell, B.cone; m = B._mirror_prims; k = 2.0 if cloth else 1.
    skull = [E((0, -.022, 1.713), (.0755, .0930, .0840)), E((0, .020, 1.722), (.0620, .0580, .0600))]; brow = [O((-.022, .0722, 1.7030), (.022, .0722, 1.7030), .0110, .0110)]; b2 = [O((.022, .0722, 1.7032), (.050, .0580, 1.7000), .0110, .0095)]
    mid = [E((0, .022, 1.652), (.0640, .0560, .0560)), E((0, .050, 1.614), (.0330, .0400, .0310))]; ck = [E((.043, .0520, 1.6540), (.0210, .0190, .0150)), O((.050, .042, 1.6600), (.0640, -.004, 1.6690), .0120, .0100)]; jaw = [O((.0410, .002, 1.6060), (.0140, .0660, 1.5840), .0150, .0170), E((.046, .012, 1.6300), (.0150, .0270, .0300))]; chin = [E((0, .0690, 1.5830), (.0200, .0180, .0165))]
    if not cloth: brow = [O((-.022, .0722, 1.6985), (.022, .0722, 1.6985), .0110, .0110)]; b2 = [O((.022, .0722, 1.6985), (.050, .0582, 1.6945), .0110, .0095)]; ck.append(O((.0515, .0510, 1.6930), (.0530, .0465, 1.6680), .0085, .0085)); mid.append(O((0, .0600, 1.6920), (0, .0700, 1.6500), .0140, .0195))       # skin: a low brow just above the eyes, the edge of the eye socket at the temple, broad sides of the nose
    nose = [O((0, .0720, 1.6930), (0, .0900, 1.6500), .0062, .0090), E((0, .0965, 1.6420), (.0105, .0115, .0100))]; al = [E((.0105, .0870, 1.6390), (.0075, .0100, .0075))]; lip = [E((0, .0736, 1.6120), (.0280, .0212, .0235))] if cloth else []
    if cloth: nose[1] = E((0, .0930, 1.6420), (.0110, .0110, .0105))                                      # knit presses on the tip of the nose and spans from there over the lips to the chin
    neck = [O((0, -.042, 1.440), (0, -.022, 1.610), .0630, .0585)]; ear = [E((.0690, -.018, 1.6700), (.0075, .0200, .0280))]; nape = [O((0, -.060, 1.52), (0, -.071, 1.66), .040, .043)]
    return [g for g in [(.030 * k, skull), (.012, brow), (.012, b2), (.012, m(b2)), (.030, mid), (.014, ck), (.014, m(ck)), (.020, jaw), (.020, m(jaw)), (.01, chin), (.020, lip), (.008 * k if cloth else .012, nose + al + m(al)), (.02, neck), (.012, ear), (.012, m(ear)), (.02, nape)] if g[1]]


_rim = []
def lower_rim(ax):
    """How far in front the lower edge of the real, draped opening lies at the distance ax from the middle (it spans the groove between nose and cheek)."""
    if not _rim:
        d = np.load(os.path.join(P_.SRC, "hood.npz")); p = d["X"][d["G"][d["qtag"] == "lip"][:, 0]].reshape(-1, 3).astype(float); p = p[p[:, 2] < SLOT[1] + .008]; o = np.argsort(np.abs(p[:, 0])); _rim.append((np.abs(p[o, 0]), p[o, 1]))
    return np.interp(ax, *_rim[0])


_hollow = []
def face_y(x, z, lids=True, tilt=22.):
    """Front surface of the face. Below the eye it never faces the floor by more than `tilt` degrees: the hollow under the lower lid is filled up to there, or it would be a black band under the steep lamps of the store."""
    from scipy.interpolate import RegularGridInterpolator
    from scipy.ndimage import gaussian_filter
    y = face_raw(x, z, lids)
    if not lids: return y
    if not _hollow:
        gx, gz = np.arange(0, .0661, .0005), np.arange(EYE[2] - .0035, SLOT[1] - .006, -.0005); Y = face_raw(*np.meshgrid(gx, gz)); L = Y.copy()
        for i in range(1, len(gz)): L[i] = np.maximum(Y[i], L[i - 1] - .0005 * np.tan(np.radians(tilt)))
        _hollow.append(RegularGridInterpolator((-gz, gx), gaussian_filter(L - Y, (1.6, 2.2), mode="nearest") * np.clip((.062 - gx) / .008, 0, 1), bounds_error=False, fill_value=0.))
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return y + _hollow[0](np.stack([-z, np.abs(x)], -1))


def face_raw(x, z, lids=True):
    """Front surface of the face (largest y) at front view positions, with eye sockets, lids and the fold of the upper lid. Toward the edge of the opening it rises to just under the knit, so that no dark gap is left."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); sh = x.shape; X = np.stack([x.reshape(-1), np.full(x.size, .125), z.reshape(-1)], 1); ax = np.abs(X[:, 0]); Z = X[:, 2]
    def front(f):
        P = X.copy()
        for _ in range(50): P[:, 1] -= np.clip(f.d(P), -.01, .02) * .9
        for _ in range(12): d = f.d(P); g = (f.d(P + V(0, 2e-4, 0)) - d) / 2e-4; P[:, 1] -= np.clip(d / np.maximum(g, .12), -.004, .004)
        return P[:, 1]
    y = front(P_.Shape(head_groups(), .011)); yc = front(P_.Shape(head_groups(True), .018)) - .0016; q = ((ax - .0190) / .0100) ** 2 + ((Z - 1.6880) / .0130) ** 2; y -= .0030 * np.exp(-q)
    if lids:
        rr = np.sqrt(((ax - EYE[0]) / np.where(ax > EYE[0], .0175, .0168)) ** 2 + ((Z - EYE[2]) / .0142) ** 2); yl = EYE[1] + np.where(rr < .94, .0140 * np.sqrt(np.maximum(1 - rr * rr, 0)), .00478 - .0300 * (rr - .94)); k = .0090 + .0040 * np.clip((ax - EYE[0]) / .015, -.35, 1.2)
        u, v = (ax - EYE[0]) * 1000, (Z - EYE[2]) * 1000; y = y + .0016 * np.exp(-((u - 3) / 13) ** 2 - ((v + 14) / 5) ** 2) - .0007 * np.exp(-((ax * 1000 - 5.2 - .10 * np.abs(v - 12)) / 1.5) ** 2 - ((v - 13) / 6) ** 2)          # fuller cheek below the eye; two short furrows of a frown between the brows
        h = np.maximum(k - np.abs(y - yl), 0) / k; low = np.maximum(y, yl) + h ** 3 * k / 6; z1 = EYE[2] - .0118 + 9 * (ax - .0300) ** 2; low = low - .0004 * np.exp(-((Z - z1) / .0016) ** 2) * np.exp(-((ax - .0315) / .0125) ** 4)
        # upper lid: the skin under the brow hangs over it and ends just above the lashes; beyond the outer corner the fold runs on downward and fades
        t = np.linspace(0, .5, 90); xt, zt = aperture(t); o = np.argsort(xt); top = np.interp(ax, xt[o], zt[o]) - .00045 * np.maximum(u - 14.3, 0) - .0006 * np.maximum(-13.9 - u, 0); gap = .0009 + .0013 * np.clip((-u - 5) / 8, 0, 1); d = Z - top - gap
        fold = np.clip((21 - u) / 6, 0, 1) * np.clip((u + 17) / 5, 0, 1); fold = fold * fold * (3 - 2 * fold); s_ = np.clip(d / .0019, 0, 1); s_ = np.sqrt(np.maximum(1 - (1 - s_) ** 2, 0)); up = np.maximum(y, yl + .0024); up = yl + (up - yl) * s_; w = np.clip((d + .0006) / .0006, 0, 1) * fold; y = np.where(Z > top - .0002, low * (1 - w) + up * w, low)
    e = np.minimum(np.minimum(SLOT[0] - ax, SLOT[2] - Z), Z - SLOT[1]); w = np.clip((.0095 - e) / .0095, 0, 1); w = w * w * (3 - 2 * w); gap_ = .0025 * np.sqrt(1 + ((lower_rim(ax + .003) - lower_rim(np.abs(ax - .003))) / .006) ** 2); front_ = yc + np.maximum(lower_rim(ax) - gap_ - yc, 0) * np.clip((.042 - ax) / .010, 0, 1) * np.clip((SLOT[1] + .024 - Z) / .010, 0, 1); up_ = Z - SLOT[1] - .0015; cap = front_ - .03 * np.maximum(up_, 0) + .02 * np.clip((up_ - .0075) / .0070, 0, 1) ** 2; soft = -np.logaddexp(-y / .0006, -cap / .0006) * .0006; m = np.clip((.036 - ax) / .008, 0, 1) * (Z < SLOT[2] - .012)          # beside the nose the cheek runs down to the hem in one plane that never faces the floor: under the steep lamps of the store it would be a black spot
    y = y + w * np.maximum(yc - y, 0) - (1 - m) * w * np.maximum(y - front_, 0) - m * np.maximum(y - soft, 0) - .0055 * np.clip((-e - .0008) / .0060, 0, 1)            # beyond the edge the skin goes down and away under the knit
    return y.reshape(sh)


def aperture(t, grow=0.):
    """Edge of the open right eye in the front view (x, z); t = 0..1 from the outer corner over the top to the inner corner and back below."""
    t = np.asarray(t, float) * 2 * np.pi; c, s = np.cos(t), np.sin(t); x = EYE[0] + .0002 + (.0141 + grow) * c; up = .0036 * np.abs(s) ** 1.02 * (1 - .12 * c); dn = .0044 * np.abs(s) ** 1.25 * (1 + .10 * c); return x, EYE[2] - .0002 + .0011 * c + np.where(s > 0, up + grow * s, -dn + grow * s)


def inside(pts, poly):
    x, z = pts[:, 0], pts[:, 1]; c = np.zeros(len(pts), bool); n = len(poly)
    for i in range(n):
        (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % n]; hit = (z1 > z) != (z2 > z); c ^= hit & (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-15) + x1)
    return c


cross2 = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def flat_part(name, P2, T, y_of, S, scale=1., tag="skin", extra=None):
    """Triangles in the front view -> cage, with uv0 = (x, z) in metres."""
    b = P_.Build(); P = np.stack([P2[:, 0], y_of(P2[:, 0], P2[:, 1]), P2[:, 1]], 1)
    for p in P: b.v(p)
    d = P2[T]; a = cross2(d[:, 1] - d[:, 0], d[:, 2] - d[:, 0]); T = np.where((a > 0)[:, None], T[:, [0, 2, 1]], T)                 # seen from the front (+y) x runs to the left
    for q in T: b.quad((q[0], q[1], q[2], q[2]), tuple(map(tuple, P2[q[[0, 1, 2, 2]]])), tag)
    b.done(); G, idx, w = C.subdivide(b.Q, len(b.P), S); xz = (P2[idx] * w[..., None]).sum(1); X = np.stack([xz[:, 0], y_of(xz[:, 0], xz[:, 1]), xz[:, 1]], 1); return b, X, G, idx, w


def face():
    from scipy.spatial import Delaunay
    w, z0, z1 = SLOT; n = 40; t = np.arange(n) / n * 2 * np.pi; m = .0095; hz = (z1 - z0) / 2 + .0090; cz = (z1 + z0) / 2; pw = lambda c, e: np.sign(c) * np.abs(c) ** e; pts = [np.stack([(w + m) * pw(np.cos(t), .42), cz + hz * pw(np.sin(t), .42)], 1)]; k = np.arange(16) / 16
    for sx in (1, -1):
        for g_ in (0., .0022, .0058): x, z = aperture(k, g_); pts.append(np.stack([sx * x, z], 1))
    P2 = np.concatenate(pts); zz = np.linspace(z0 - .003, z1 + .003, 7); half = [(.0075, z) for z in zz] + [(.013, 1.6995), (.022, 1.7005), (.032, 1.7005), (.042, 1.6990), (.052, 1.6955), (.056, 1.686), (.057, 1.679), (.050, 1.668), (.040, 1.665), (.029, 1.6645), (.019, 1.6660), (.0135, 1.675), (.0125, 1.687), (.056, 1.7075), (.062, 1.697), (.063, 1.684), (.061, 1.671)]
    for a in [(0, z) for z in zz] + half + [(-x, z) for x, z in half]:
        if np.min(np.linalg.norm(P2 - a, axis=1)) > .0033: P2 = np.concatenate([P2, [a]])
    T = Delaunay(P2).simplices; c = P2[T].mean(1); hole = np.zeros(len(T), bool)
    for sx in (1, -1): x, z = aperture(np.linspace(0, 1, 240, endpoint=False)); hole |= inside(c, np.stack([sx * x, z], 1))
    area = np.abs(cross2(P2[T[:, 1]] - P2[T[:, 0]], P2[T[:, 2]] - P2[T[:, 0]])); T = T[~hole & (area > 1e-9)]; b, X, G, idx, w_ = flat_part("face", P2, T, face_y, 12)
    # lid margin: from the edge of the opening back to the eye ball
    q, rc = [], []; base = len(b.P); extra = []
    for si, sx in enumerate((1, -1)):
        x, z = aperture(k, -.0009); o = 40 + si * 48; y = eye_y(x, z); extra += [(sx * x[i], y[i] + .0001, z[i]) for i in range(16)]
        for i in range(16): j = (i + 1) % 16; e = (o + i, o + j, base + si * 16 + j, base + si * 16 + i); e = e if sx < 0 else (e[1], e[0], e[3], e[2]); q.append(e)
    bb = P_.Build()
    for p in np.concatenate([b.P, extra]): bb.v(p)
    for i, (qq, rr) in enumerate(zip(b.Q, b.rc)): bb.quad(tuple(qq), rr, "skin")
    uv = np.concatenate([P2, np.array(extra)[:, [0, 2]]])
    for qq in q: bb.quad(qq, tuple(map(tuple, uv[list(qq)])), "margin")
    bb.done(); G, idx, w_ = C.subdivide(bb.Q, len(bb.P), 12); G = C.weld(G, bb.Q); X2 = (bb.P[idx] * w_[..., None]).sum(1); xz = (uv[idx] * w_[..., None]).sum(1); sk = np.zeros(len(X2), bool); sk[G[:len(b.Q)].reshape(-1)] = True; X2[sk, 1] = face_y(xz[sk, 0], xz[sk, 1]); rim = ~sk | (np.abs(X2[:, 0]) < .047); X2 = C._smooth(X2, C.quads_of(G), 14, rim); n_ = C._normals(X2, C.quads_of(G)); print("face normals forward:", round(float((n_[sk, 1] > 0).mean()), 3))
    P_.save("face", bb, X2, G, idx, w_, uv0=uv)


def eye_y(x, z):
    """Ball with a cornea; beyond the visible part it runs on as a cone so that it closes the corners."""
    r = np.sqrt((x - EYE[0]) ** 2 + (z - EYE[2]) ** 2); r1 = .0098; y1 = np.sqrt(EYE_R ** 2 - r1 ** 2); y = EYE[1] + np.where(r < r1, np.sqrt(np.maximum(EYE_R ** 2 - r * r, 0)), y1 - r1 / y1 * (r - r1) * .85); rc = .0078; yc = EYE[1] + .0053 + np.sqrt(np.maximum(rc * rc - r * r, 0)); k = .0010; h = np.maximum(k - np.abs(y - yc), 0) / k; return np.where(r < rc * .98, np.maximum(y, yc) + h ** 3 * k / 6, y)


def eye():
    n = 14; P2 = [(EYE[0], EYE[2])]; T = []
    for r in (.0030, .0060, .0095, .0152): P2 += [(EYE[0] + r * np.cos(a), EYE[2] + r * np.sin(a)) for a in np.arange(n) / n * 2 * np.pi]
    for i in range(n): T.append((0, 1 + i, 1 + (i + 1) % n))
    for r in range(3):
        for i in range(n): a, b_ = 1 + r * n + i, 1 + r * n + (i + 1) % n; T += [(a, a + n, b_ + n), (a, b_ + n, b_)]
    P2 = np.array(P2); b, X, G, idx, w = flat_part("eye", P2, np.array(T), eye_y, 6, tag="eye"); P_.save("eye", b, X, G, idx, w, uv0=P2)


# ================================================================ balaclava
COLS = 32; warp = lambda k: k / COLS * 2 * np.pi - np.radians(20.) * np.sin(k / COLS * 2 * np.pi)
SW = 6                                                                                             # the opening spans columns -6 .. 6
#       centre y  centre z  tilt (front lower, degrees)   su    sv     off    tag
ROWS = [(-.018, 1.7000, None, 14, 1.0, 1.0, .0020), (-.018, 1.7000, None, 29, 1.0, 1.0, .0020), (-.018, 1.7000, None, 44, 1.0, 1.0, .0020), (-.018, 1.7000, None, 58, 1.0, 1.0, .0020), (-.018, 1.7000, None, 71, 1.0, 1.0, .0020),
        (-.018, 1.7110, 0, 90, 1.0, 1.0, .0022), (-.018, 1.6875, 0, 90, 1.0, 1.0, .0022), (-.018, 1.6640, 0, 90, .99, 1.0, .0022), (-.018, 1.6470, 1, 90, .985, 1.0, .0022), (-.017, 1.6290, 2, 90, .98, 1.0, .0022), (-.016, 1.6110, 4, 90, .98, 1.01, .0022), (-.016, 1.5930, 8, 90, .985, 1.03, .0022),
        (-.018, 1.5780, 14, 90, 1.01, 1.03, .0025), (-.022, 1.5640, 18, 90, 1.02, 1.05, .0028), (-.026, 1.5470, 17, 90, 1.01, 1.04, .0028), (-.030, 1.5280, 14, 90, 1.0, 1.02, .0024), (-.033, 1.5080, 10, 90, 1.0, 1.0, .0016), (-.036, 1.4880, 8, 90, 1., 1., .0)]


def stretch(X, Q, b, idx, w, F, lo, h, it=900):
    """Knit cloth is under tension: over the face it spans from the nose to the cheeks and the chin instead of following every hollow. The neck keeps its folds."""
    n = len(X); E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]); E = E[E[:, 0] != E[:, 1]]; E = np.unique(np.sort(E, 1), axis=0); cnt = np.bincount(E.reshape(-1), minlength=n).clip(1)[:, None]; pin = (b.pin[idx] * (w > 0)).max(1) > 0; low = np.clip((X[:, 2] - (1.560 + .055 * np.clip((.02 - X[:, 1]) / .07, 0, 1))) / .030, 0, 1); a = (.55 * low * low * (3 - 2 * low) * ~pin)[:, None]; off = np.full(n, .0021); W = (a[:, 0] > 0).astype(float)
    for _ in range(it): S = np.stack([np.bincount(E[:, 0], X[E[:, 1], k], n) + np.bincount(E[:, 1], X[E[:, 0], k], n) for k in range(3)], 1) / cnt; X = X + a * (S - X); C._contact(X, X.copy(), W, off, F, lo, h, 0.)
    return X


def round_slot(b, X, G, soft=.0075, flat=.009, reach=.027):
    """The edge of the opening runs straight between the points of the pattern; here it becomes one smooth curve. It slides along the head only (never toward the skin), and the knit around it, first of all the hem, follows."""
    from scipy.spatial import cKDTree
    k = [i for i, t in enumerate(b.qtag) if t == "lip"]; Q = np.asarray(b.Q)[k]; E = G[k][:, 0]; S = G.shape[1] - 1; line = E[:, :-1].reshape(-1); assert (E[:, 0] == Q[:, 0]).all() and (E[:, S] == Q[:, 1]).all(), "the fold must be the first side of the lip"
    P = X[line]; e = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); a = np.concatenate([[0], np.cumsum(e)]); n = int(a[-1] / .0004); u = np.arange(n) / n * a[-1]; R = np.stack([np.interp(u, a, np.append(P[:, i], P[0, i])) for i in range(3)], 1)          # even steps along the edge
    f = np.fft.fftfreq(n, a[-1] / n); g = np.exp(-2 * (np.pi * f * soft) ** 2)[:, None]; M = np.fft.ifft(np.fft.fft(R, axis=0) * g, axis=0).real; D = M - R
    N = C._normals(X, C.quads_of(G[[i for i, t in enumerate(b.qtag) if t != "lip"]])); has = np.linalg.norm(N, axis=1) > .5; T = cKDTree(X[has]); q = T.query(R, k=24)[1]; nn = N[has][q].mean(1); nn = np.fft.ifft(np.fft.fft(nn, axis=0) * g, axis=0).real; nn /= np.linalg.norm(nn, axis=1, keepdims=True); o = (D * nn).sum(1, keepdims=True); D = D - np.minimum(o, 0) * nn - .6 * np.maximum(o, 0) * nn
    d, i = cKDTree(R).query(X, k=8); w = 1 / (d + 6e-4) ** 2; w /= w.sum(1, keepdims=True); f = np.clip(1 - (d[:, 0] - flat) / (reach - flat), 0, 1); f = f * f * (3 - 2 * f); print("opening rounded by up to %.1f mm" % (np.linalg.norm(D, axis=1).max() * 1000))
    return X + (D[i] * w[..., None]).sum(1) * f[:, None]


def span(b, X, G, k=.62, down=.026):
    """Stretched knit does not sink into the groove between nose and cheek: below the opening it is pulled part of the way (k) to the straight line from the nose to the cheek, less and less further down."""
    from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
    from scipy.ndimage import gaussian_filter
    on = np.zeros(len(X), bool); on[np.unique(G[[i for i, t in enumerate(b.qtag) if t != "lip"]])] = True; f = on & (X[:, 1] > .03) & (np.abs(X[:, 0]) < .052) & (X[:, 2] < SLOT[1] + .006) & (X[:, 2] > SLOT[1] - down - .006)
    gx, gz = np.arange(0, .0491, .001), np.arange(SLOT[1] - down, SLOT[1] - .0009, .001); y = LinearNDInterpolator(np.concatenate([X[f][:, [0, 2]], X[f][:, [0, 2]] * (-1, 1)]), np.tile(X[f][:, 1], 2))(*np.meshgrid(gx, gz)); E = np.zeros_like(y)
    for j, r in enumerate(y):
        h = []                                                                                       # tight line over the profile of this height
        for q in zip(gx, r):
            while len(h) > 1 and (h[-1][1] - h[-2][1]) * (q[0] - h[-1][0]) <= (q[1] - h[-1][1]) * (h[-1][0] - h[-2][0]): h.pop()
            h.append(q)
        E[j] = np.interp(gx, *np.array(h).T) - r
    t = np.clip((gz - SLOT[1] + down) / (down - .003), 0, 1); E = gaussian_filter(E, (2.5, 1.6), mode="nearest") * (t * t * (3 - 2 * t))[:, None] * np.clip((.047 - gx) / .008, 0, 1) * k; g = RegularGridInterpolator((gz, gx), E, bounds_error=False, fill_value=0.)
    P = X.copy(); m = (X[:, 1] > .02) & (np.abs(X[:, 0]) < .047) & (X[:, 2] > gz[0]) & (X[:, 2] < SLOT[1] + .012); P[m, 1] += g(np.stack([np.minimum(X[m, 2], gz[-1]), np.abs(X[m, 0])], 1)); print("knit pulled tight beside the nose by up to %.1f mm" % ((P - X)[:, 1].max() * 1000)); return P


def hood():
    sh = P_.Shape(head_groups(True), .018); b = P_.Build(); k = np.arange(COLS); ph = warp(k); rings = []
    for r, (cy, cz, tilt, al, su, sv, off) in enumerate(ROWS):
        c = V(0, cy, cz)
        if tilt is None: d = np.stack([np.sin(np.radians(al)) * np.sin(ph), np.sin(np.radians(al)) * np.cos(ph), np.full(COLS, np.cos(np.radians(al)))], 1)
        else: t = np.radians(tilt); d = np.stack([np.sin(ph), np.cos(ph) * np.cos(t), -np.cos(ph) * np.sin(t)], 1)
        s = np.full(COLS, .20); X = c + d * s[:, None]
        for _ in range(60): s = s - np.clip(sh.d(c + d * s[:, None]) - off, -.02, .03) * .8
        X = c + d * s[:, None]; pin = 1 if r < 6 or r >= len(ROWS) - 2 else 0; rings.append([b.v(X[i], su, sv, pin, off, f"hood{r}") for i in range(COLS)])
    P = b.P; a, z0, z1 = SLOT; rt, rm, rb = 5, 6, 7                                                  # rows of the opening
    for i in range(-SW, SW + 1):                                                                     # rounded opening, fixed in the front view
        u = i / SW; x = np.sign(i) * np.interp(abs(i), range(7), (0, .0080, .0195, .0330, .0465, .0560, a));                       # close together over the bridge of the nose
        rnd = (max(abs(u) - .55, 0) / .45) ** 2.2
        for r, z in ((rt, z1 - .0105 * rnd), (rb, z0 + .0105 * rnd)): p = V(x, .05, z); q = P[rings[r][i % COLS]]; P[rings[r][i % COLS]] = p; b.pin[rings[r][i % COLS]] = 1; b.tag[rings[r][i % COLS]] = "edge"
    for sx in (1, -1): P[rings[rm][(sx * SW) % COLS]] = V(sx * (a + .0022), .04, (z0 + z1) / 2); b.pin[rings[rm][(sx * SW) % COLS]] = 1; b.tag[rings[rm][(sx * SW) % COLS]] = "edge"
    ed = [i for i, t in enumerate(b.tag) if t == "edge"]; E = np.array([P[i] for i in ed]); E[:, 1] = .125                                                               # onto the cloth surface from the front
    for _ in range(80): E[:, 1] -= np.clip(sh.d(E) - .0022, -.01, .02) * .8
    for i, p in zip(ed, E): P[i] = p
    t0 = rings[0]
    for i in range(COLS // 2): e = lambda x: t0[x % COLS]; q = (e(-i), e(-i - 1), e(i + 1), e(i)); b.quad(q if i else (t0[0], t0[-1], t0[1], t0[1]), ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1)), "crown")
    sgn = lambda i: i if i <= COLS // 2 else i - COLS
    for r in range(len(ROWS) - 1):
        for i in range(COLS):
            if r in (rt, rm) and -SW <= sgn(i) < SW: continue
            j = (i + 1) % COLS; b.quad((rings[r][i], rings[r][j], rings[r + 1][j], rings[r + 1][i]), ((i, r + 1), (i + 1, r + 1), (i + 1, r + 2), (i, r + 2)), "hood" if r < 11 else "neck")
    loop = [rings[rt][i % COLS] for i in range(-SW, SW + 1)] + [rings[rm][SW]] + [rings[rb][i % COLS] for i in range(SW, -SW - 1, -1)] + [rings[rm][-SW % COLS]]; n = len(loop); c = np.mean([P[i] for i in loop], 0); lip = []
    gr = sh.grad(np.array([P[i] for i in loop]))
    for i, g in zip(loop, gr): p = P[i]; d = (p - c) * (1, 0, 1); q = p - R._n(d) * .0010 - R._n(g) * .0044; lip.append(b.v(q, 1, 1, 1, -1., "lip"))
    for i in range(n): j = (i + 1) % n; b.quad((loop[i], loop[j], lip[j], lip[i]), ((i, 40), (j if j else n, 40), (j if j else n, 41), (i, 41)), "lip")
    b.drop_unused(); b.done(); nq = np.cross(b.P[b.Q[:, 2]] - b.P[b.Q[:, 0]], b.P[b.Q[:, 3]] - b.P[b.Q[:, 1]]); g = sh.grad(b.P[b.Q].mean(1)); hoodq = np.array([t != "lip" for t in b.qtag]); print("hood quads outward:", round(float((np.einsum("ij,ij->i", nq, g)[hoodq] > 0).mean()), 3))
    lo, hi, h = V(-.13, -.19, 1.42), V(.13, .16, 1.84), .0025; ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; g3 = np.stack(np.meshgrid(*ax, indexing="ij"), -1); F = sh.d(g3.reshape(-1, 3)).reshape(g3.shape[:3]).astype(np.float32)
    keep = b.off.copy(); b.off = np.where(b.off < 0, .0, b.off); lipv = keep < 0; P0 = b.P.copy()
    X, G, idx, w = C.drape(b, F, lo, h, levels=(2, 4, 8), steps=(400, 700, 500), bend=2.5e-6, rho=.25, g=(1.5, 1.5, 2.5), noise=.0006, uneven=.05, tether=.006, slack=(.4, 1., 1.), crease=60., still=lipv, log=lambda *a: print(*a, flush=True))
    X = stretch(X, C.quads_of(G), b, idx, w, F, lo, h); X = C.untangle(X, C.quads_of(G), (b.pin[idx] * (w > 0)).max(1) > 0); b.P = C.fit(b, X, G, idx, w); P_.save("hood", b, span(b, round_slot(b, X, G), G), G, idx, w)


if __name__ == "__main__":
    PARTS = {"hood": hood, "face": face, "eye": eye}          # the skin follows the edge of the finished hood
    for n in ([a for a in sys.argv[1:] if a in PARTS] or list(PARTS)): t = time.time(); PARTS[n](); print(f"  {time.time() - t:.1f} s", flush=True)
