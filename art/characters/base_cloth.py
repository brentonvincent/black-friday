"""Black Friday - clothes that are really draped: a quad pattern for shirt and trousers, and a cloth solver that makes the folds.

pattern (cage)   clean quad rings with the topology of the game mesh (rows = along the body, columns = around it)
drape()          cage subdivided S x S -> cloth simulation (position based, contact with the body's distance field, friction, self contact) -> high-poly
fit()            cage vertices moved onto the simulated cloth, so the game mesh keeps the big folds in its silhouette
Every high-poly vertex knows its place on the cage, so normals and heights can be baked without any ray casting.
The outfit artist can call drape() with another cage or other slack values to get another garment.

~/gen3d/.venv/bin/python -B art/characters/base_cloth.py [trousers] [shirt]      -> art/characters/base_src/<garment>.npz
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import base_sdf as B, base_rig as R
import numba as nb
SRC = os.path.join(HERE, "base_src"); V = lambda *a: np.array(a, float)


# ================================================================ distance field of the body under the clothes
def body_groups(shrink=0.0):
    """Primitive groups of the body the clothes hang on (boots included, a little anatomy added)."""
    e = -shrink; m = B._mirror_prims; pec = [B.ell((.074, .046, 1.375), (.100 + e, .058 + e, .066 + e))]; lat = [B.ell((.118, -.050, 1.300), (.060 + e, .066 + e, .100 + e))]; blade = [B.ell((.086, -.098, 1.378), (.062 + e, .034 + e, .070 + e), np.array([(.94, .34, 0), (-.34, .94, 0), (0, 0, 1)]).T)]
    glute = [B.ell((.072, -.054, .905), (.080 + e, .072 + e, .086 + e))]; kneecap = [B.ell(tuple(R.HEAD["calf_r"] + (0, .040, .012)), (.040 + e, .034 + e, .046 + e))]; quad = [B.ell((.106, .030, .740), (.062 + e, .061 + e, .150 + e))]; calf = [B.ell((.121, -.030, .405), (.056 + e, .054 + e, .110 + e))]; g = []
    for p in (B.arm_prims("r", e), B.leg_prims("r", e), pec, lat, blade, glute, kneecap, quad, calf): g += [(.022, p), (.022, m(p))]
    bt = boot_shell(e); g += [(.012, bt), (.012, m(bt))]; return g


def boot_shell(e=0.):
    """Boot shaft as an obstacle: the trousers are gathered on it at z = 0.25 and hang over the gathering."""
    K, A = R.HEAD["calf_r"], R.HEAD["foot_r"]; c = lambda z: B._lerp(K, A, (K[2] - z) / (K[2] - A[2])) + V(0, -.006, 0); return [B.cone(c(.262), c(.12), .0585 + e, .053 + e, (0, 1, 0), 1.10)] + B.boot_prims("r")[2:]


def field(shrink=.006, h=.005, belt=0., neck=False):
    """Signed distance grid. Returns (F, origin, h). belt: how far waistband and belt stand off the body (obstacle for a tucked-in shirt)."""
    g = body_groups(shrink)
    if neck: import base_head as HD; hg = HD.head_groups(True); g += [(k, p) for k, p in hg if k == .02 and len(p) == 1]            # neck of the balaclava: the collar stands outside it
    Q = np.array([np.resize(np.concatenate([p, np.zeros(20)]), 20) for _, ps in g for p in ps]); G = np.array([i for i, (_, ps) in enumerate(g) for _ in ps], np.int64); k = np.array([x[0] for x in g]); T = torso_table(shrink, belt)
    lo, hi = V(-.72, -.26, -.02), V(.72, .28, 1.66); ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; return B._field(ax[0], ax[1], ax[2], Q, G, k, .014, T, True, .055, 0), lo, h


#                 z      half width, front, back, centre y, roundness       athletic trunk: narrow at the belt (0.31 m), wide at the chest (0.39 m)
TRUNK = np.array([(0.830, .150, .098, .111, .000, 2.20), (0.870, .165, .106, .123, -.002, 2.30), (0.920, .167, .108, .125, -.004, 2.35), (0.970, .160, .102, .114, -.005, 2.35), (1.045, .147, .097, .098, -.008, 2.30), (1.110, .142, .098, .089, -.010, 2.30), (1.180, .149, .108, .093, -.012, 2.30),
                  (1.250, .167, .122, .105, -.014, 2.35), (1.320, .184, .133, .119, -.016, 2.40), (1.375, .188, .131, .125, -.020, 2.45), (1.425, .168, .107, .118, -.026, 2.35), (1.465, .121, .079, .096, -.032, 2.15), (1.500, .073, .061, .073, -.032, 2.05), (1.530, .062, .057, .062, -.029, 2.00), (1.560, .059, .056, .059, -.025, 2.00)])


def torso_table(shrink=0., belt=0.):
    """One closed trunk from the crotch to the neck, a little inside the clothes."""
    from scipy.interpolate import CubicSpline
    z = np.linspace(TRUNK[0, 0], TRUNK[-1, 0], 147); t = np.concatenate([z[:, None], CubicSpline(TRUNK[:, 0], TRUNK[:, 1:], bc_type="natural")(z)], 1); t[:, 1:4] -= shrink                 # smooth: a kink in the profile shows as a crease in the cloth
    if belt: zz = np.unique(np.r_[t[:, 0], 1.004, 1.010, 1.050, 1.056, 1.062]); t = np.stack([zz] + [np.interp(zz, t[:, 0], t[:, k]) for k in range(1, t.shape[1])], 1); w = np.clip((zz - 1.004) / .006, 0, 1) * np.clip((1.062 - zz) / .012, 0, 1); t[:, 1:4] += belt * w[:, None]
    return t


@nb.njit(cache=True, fastmath=True)
def _sd(F, lo, h, x, y, z):
    """Trilinear distance and gradient."""
    gx, gy, gz = (x - lo[0]) / h, (y - lo[1]) / h, (z - lo[2]) / h; nx, ny, nz = F.shape
    gx, gy, gz = min(max(gx, 0.), nx - 1.001), min(max(gy, 0.), ny - 1.001), min(max(gz, 0.), nz - 1.001); i, j, k = int(gx), int(gy), int(gz); a, b, c = gx - i, gy - j, gz - k
    f000, f100, f010, f110 = F[i, j, k], F[i + 1, j, k], F[i, j + 1, k], F[i + 1, j + 1, k]; f001, f101, f011, f111 = F[i, j, k + 1], F[i + 1, j, k + 1], F[i, j + 1, k + 1], F[i + 1, j + 1, k + 1]
    x00, x10, x01, x11 = f000 + a * (f100 - f000), f010 + a * (f110 - f010), f001 + a * (f101 - f001), f011 + a * (f111 - f011); y0, y1 = x00 + b * (x10 - x00), x01 + b * (x11 - x01); d = y0 + c * (y1 - y0)
    gxv = ((f100 - f000) * (1 - b) + (f110 - f010) * b) * (1 - c) + ((f101 - f001) * (1 - b) + (f111 - f011) * b) * c; gyv = (x10 - x00) * (1 - c) + (x11 - x01) * c; gzv = y1 - y0; l = np.sqrt(gxv * gxv + gyv * gyv + gzv * gzv) + 1e-9; return d, gxv / l, gyv / l, gzv / l


@nb.njit(cache=True, fastmath=True)
def _project(X, off, F, lo, h, it):
    for i in range(len(X)):
        for _ in range(it): d, a, b, c = _sd(F, lo, h, X[i, 0], X[i, 1], X[i, 2]); e = (off[i] - d) * .9; X[i, 0] += a * e; X[i, 1] += b * e; X[i, 2] += c * e


def _proj(X, off, F, lo, h): X = np.ascontiguousarray(X).copy(); _project(X, np.ascontiguousarray(off), F, lo, h, 14); return X


# ================================================================ patterns
class Cage:
    """Quads with rows (V) along the body and columns (U) around it. Every vertex carries: slack across (su) and along (sv), pinned, offset from the body."""
    def __init__(s): s.P, s.Q, s.su, s.sv, s.pin, s.off, s.tag, s.qtag, s.tw = [], [], [], [], [], [], [], [], {}; s.rc, s.grp, s.slip = [], [], {}

    def v(s, p, su=1., sv=1., pin=0, off=.008, tag=""): s.P.append(np.asarray(p, float)); s.su.append(su); s.sv.append(sv); s.pin.append(pin); s.off.append(off); s.tag.append(tag); return len(s.P) - 1

    def q(s, a, b, c, d, tag="", rc=None, grp=""): s.Q.append((a, b, c, d)); s.qtag.append(tag); s.rc.append(rc); s.grp.append(grp)

    def drop_unused(s):
        """Forget points that no quad uses."""
        u = np.unique(np.array(s.Q)); m = -np.ones(len(s.P), int); m[u] = np.arange(len(u)); s.Q = [tuple(int(m[i]) for i in q) for q in s.Q]; pick = lambda a: [a[i] for i in u]; s.P, s.su, s.sv, s.pin, s.off, s.tag = map(pick, (s.P, s.su, s.sv, s.pin, s.off, s.tag)); s.tw = {int(m[k]): v for k, v in s.tw.items() if m[k] >= 0}; s.slip = {int(m[k]): v for k, v in s.slip.items() if m[k] >= 0}

    def done(s):
        s.P = np.array(s.P); s.Q = np.array(s.Q); s.su, s.sv, s.off = np.array(s.su), np.array(s.sv), np.array(s.off); s.pin = np.array(s.pin); s.PT = s.P.copy(); s.slipv = np.zeros(len(s.P)); s.slipv[list(s.slip)] = list(s.slip.values()); return s

    def twisted(s):
        """Pattern positions after turning the end of every limb about its axis (vertex -> (center, axis, radians))."""
        T = s.P.copy()
        for i, (c, a, th) in s.tw.items(): d = T[i] - c; T[i] = c + d * np.cos(th) + np.cross(a, d) * np.sin(th) + a * np.dot(a, d) * (1 - np.cos(th))
        return T


def ring_frame(axis, front=(0, 1, 0)):
    a = R._n(axis); f = np.asarray(front, float); f = R._n(f - a * np.dot(f, a)); return a, f, np.cross(f, a)


def trousers_cage():
    """40 columns at the hips; each leg: 24 columns, j = 0 front rise, 10 outer side, 20 back rise, 21..23 crotch, angle = -60 + 15 j degrees from the front toward the outside.
    Row -1 is an edge turned to the inside. The last three rows are the blouse: its lowest point, the hem gathered on the boot shaft above it, and the end inside."""
    c = Cage(); H, K, A = R.HEAD["thigh_r"], R.HEAD["calf_r"], R.HEAD["foot_r"]
    hip = [(1.044, 1., 1., 1, .0050), (1.053, 1.0, 1.0, 1, .0125), (1.012, 1.0, 1.0, 1, .0120), (.972, 1.01, 1.005, 0, .010), (.930, 1.02, 1.015, 0, .010), (.888, 1.025, 1.03, 0, .010)]; hv = {}
    for r, (z, su, sv, pin, off) in enumerate(hip):
        for j in range(21):
            for sx in ((1, -1) if 0 < j < 20 else (1,)): a = np.radians(j * 9.); hv[r, j, sx] = c.v((sx * .20 * np.sin(a) if 0 < j < 20 else 0., .16 * np.cos(a) - .005, z + .004 * np.cos(a)), su, sv, pin, off, f"hip{r - 1}" if r else "lip")
            if j in (0, 20): hv[r, j, -1] = hv[r, j, 1]
    nr = len(hip); cr = {}
    for j in range(21):                                                  # crotch row: rises toward the outside, where the thigh folds
        a = np.radians(j * 9.); z = .838 + .022 * np.sin(a)
        for sx in ((1, -1) if 0 < j < 20 else (1,)): cr[j, sx] = c.v((sx * .195 * np.sin(a) if 0 < j < 20 else 0., .15 * np.cos(a) - .004, z), 1.030, 1.02 + .03 * abs(np.cos(a)) ** 3, 0, .010, "crotch")
        if j in (0, 20): cr[j, -1] = cr[j, 1]
    for j, (y, z) in zip((21, 22, 23), ((-.062, .797), (.000, .782), (.060, .797))): cr[j, 1] = cr[j, -1] = c.v((0, y, z), 1.02, 1.02, 0, .004, "gusset")
    rows = dict(hv); rows.update({(nr, j, s): i for (j, s), i in cr.items()}); W = lambda j, r, s: ((j, r), (j + 1, r), (j + 1, r + 1), (j, r + 1)) if s > 0 else ((j + 1, r), (j, r), (j, r + 1), (j + 1, r + 1))
    for r in range(nr):
        for s in (1, -1):
            for j in range(20): q = (rows[r, j, s], rows[r, j + 1, s], rows[r + 1, j + 1, s], rows[r + 1, j, s]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="belt" if r < 2 else "hip", rc=W(j, r - 1, s), grp="R" if s > 0 else "L")
    #        z mid  slope  su    sv    off       slope: the inside of the ring is lower by this much (m)
    leg = [(.790, .050, 1.02, 1.06, .011), (.742, .028, 1.03, 1.05, .013), (.690, .010, 1.03, 1.05, .014), (.640, 0, 1.03, 1.07, .014), (.600, 0, 1.02, 1.09, .013), (.566, 0, 1.02, 1.10, .012), (.534, 0, 1.02, 1.11, .011), (.502, 0, 1.02, 1.12, .011), (.468, 0, 1.03, 1.12, .011),
           (.434, 0, 1.03, 1.11, .011), (.400, 0, 1.04, 1.13, .011), (.368, 0, 1.04, 1.16, .011), (.338, 0, 1.05, 1.20, .010), (.310, 0, 1.05, 1.24, .010), (.284, 0, 1.06, 1.22, .012), (.258, 0, 1.07, 1.14, .015), (.236, 0, 1.05, 1.06, .013), (.249, 0, 1., 1., .0045), (.262, 0, 1., 1., -.0010)]
    prev = {(j, s): cr[j, s] for j in range(24) for s in (1, -1)}
    for r, (z, sl, su, sv, off) in enumerate(leg):
        t = (K[2] - z) / (K[2] - A[2]) if z < K[2] else 0.; ctr = B._lerp(K, A, t) if z < K[2] else B._lerp(H, K, (H[2] - z) / (H[2] - K[2])); ctr = ctr + V(.004, -.008 if z < K[2] else 0., 0); last = r >= len(leg) - 2; cur = {}
        for s in (1, -1):
            for j in range(24):
                ph = np.radians(-60 + 15. * j); inner, front, back = .5 - .5 * np.sin(ph), max(0., np.cos(ph)), max(0., -np.cos(ph)); knee = np.exp(-((z - .53) / .085) ** 2); th = 1. if z > .63 else 0.; pocket = np.exp(-((j - 10.7) / 3.2) ** 4) if z > .60 else 0.
                sv_ = sv if last else (sv + knee * (.075 * back - .055 * front) + th * (.05 * max(0., inner - .5) + .02 * front)) * (1 - pocket) + 1.0 * pocket; su_ = su * (1 - pocket) + pocket
                cur[j, s] = c.v((s * (ctr[0] + .085 * np.sin(ph)), ctr[1] + .085 * np.cos(ph), z - sl * inner + sl * .5), su_, sv_, 1 if last else 0, off, f"leg{r}"); u = min(1., max(0., (.60 - z) / .35)); c.tw[cur[j, s]] = (V(s * ctr[0], ctr[1], z), V(0, 0, 1), np.radians(17. if s > 0 else 11.) * u * u * (3 - 2 * u))
            for j in range(24): k = (j + 1) % 24; q = (prev[j, s], prev[k, s], cur[k, s], cur[j, s]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="leg", rc=W(j, nr - 1 + r, s), grp="R" if s > 0 else "L")
        prev = cur
    return c.done()


ARM_COLS = (7, 13)


def shirt_cage():
    """40 columns, 0 = front middle, 10 = right side, 20 = back, 30 = left side. Arm hole: columns 7..13, sleeve ring of 20 (3 = top, 8 = back, 13 = armpit, 18 = front)."""
    c = Cage(); C = 40; rows = [(1.052, 1.0, 1., 1, -.0100), (1.041, 1.04, 1.0, 1, .0040), (1.066, 1.08, 1.02, 0, .0165), (1.110, 1.08, 1.08, 0, .0170), (1.166, 1.06, 1.08, 0, .017), (1.222, 1.04, 1.06, 0, .014), (1.278, 1.02, 1.05, 0, .011), (1.328, 1.01, 1.05, 0, .009)]; idx = {}             # row 0 is tucked in behind the belt, row 1 lies on its upper half
    g = lambda col: np.radians(col * 360. / C)
    for r, (z, su, sv, pin, off) in enumerate(rows):
        for k in range(C): a = g(k); idx[r, k] = i = c.v((.21 * np.sin(a), .16 * np.cos(a) - .012, z), su, sv, pin, off, f"torso{r}"); u = max(0., 1 - r / 4.5); c.tw[i] = (V(0, -.01, z), V(0, 0, 1), np.radians(6.) * u * u * (3 - 2 * u)); c.slip[i] = (0, .004, .003, .010, .006)[r] if r < 5 else 0.
    n0 = len(rows) - 1; hole = 4; side = lambda k: min(abs((k % 40) - 10), abs((k % 40) - 30))                                     # columns away from the side line
    # chest rows beside the arm hole: front and back only
    zf = [1.366, 1.402, 1.432]; inh = lambda k: side(k) < 3
    for i, z in enumerate(zf):
        for k in range(C):
            if not inh(k): a = g(k); w = .185 - .012 * i; edge = 1. if side(k) == 3 else 0.; idx[n0 + 1 + i, k] = c.v((w * np.sin(a) * (1 - .06 * edge), .15 * np.cos(a) - .016, z), 1.0, 1.05, 0, .008, f"chest{i}")
    # top of the arm hole and the shoulder strip up to the neck
    nz = lambda a: 1.497 - .020 * np.cos(a); neck = lambda k: V(.071 * np.sin(g(k)), .066 * np.cos(g(k)) - .031, nz(g(k)))
    for k in range(C):
        a = g(k); sd = side(k)
        if sd <= 3: s = 1 if np.sin(a) > 0 else -1; f = np.cos(a) / np.cos(np.radians(63)); p = V(s * (.172 - .010 * abs(f)), .058 * f - .026, 1.478 - .026 * f * f)
        else: p = V(.158 * np.sin(a), .128 * np.cos(a) - .020, 1.456)
        idx[n0 + 4, k] = c.v(p, 1.0, 1.02, 0, .008, "yoke0")
    for i, t in enumerate((.30, .58, .82)):
        for k in range(C): idx[n0 + 5 + i, k] = c.v(B._lerp(c.P[idx[n0 + 4, k]], neck(k), t), 1.01, 1.0, 0, .008 - .001 * i, f"yoke{i + 1}")
    top = n0 + 8
    for i, (dz, r_, off, so) in enumerate(((0., 1.0, .0048, 0.), (.024, .985, .0034, .0026), (.047, 1.0, .0022, .0050), (.029, .90, -.0060, .0040))):          # stand-up collar; inside it closes on the neck, so that nobody looks through
        for k in range(C): p = neck(k); p = V(p[0] * r_, (p[1] + .030) * r_ - .030 + dz * .12, p[2] + dz); idx[top + i, k] = c.v(p, 1., 1., 1, off - so * np.sin(g(k)) ** 2, f"collar{i}")
    for r in range(top + 3):
        for k in range(C):
            l = (k + 1) % C
            if n0 <= r < n0 + hole and side(k) <= 3 and side(l) <= 3: continue                                                # the arm hole
            c.q(idx[r + 1, k], idx[r + 1, l], idx[r, l], idx[r, k], tag="collar" if r >= top else "torso", rc=((k, r + 1), (k + 1, r + 1), (k + 1, r), (k, r)), grp="C" if r >= top else "F" if (k + 10) % 40 < 20 else "B")
    S, E, W = R.HEAD["upperarm_r"], R.HEAD["forearm_r"], R.HEAD["hand_r"]
    #        limb t     su    sv    off
    sl = [(0, .13, 1.0, 1.02, .010), (0, .24, 1.03, 1.04, .012), (0, .37, 1.05, 1.07, .013), (0, .51, 1.05, 1.09, .012), (0, .65, 1.05, 1.12, .011), (0, .78, 1.05, 1.16, .010), (0, .89, 1.05, 1.18, .010), (0, 1.0, 1.05, 1.18, .010),
          (1, .12, 1.05, 1.17, .010), (1, .25, 1.05, 1.14, .010), (1, .40, 1.06, 1.14, .010), (1, .55, 1.07, 1.16, .010), (1, .69, 1.07, 1.19, .009), (1, .80, 1.04, 1.16, .008), (1, .872, 1.01, 1.03, .0020), (1, .950, 1., 1., .0005), (1, .935, 1., 1., -.0062)]
    for s in (1, -1):
        cols = (lambda k: k) if s > 0 else (lambda k: (40 - k) % 40); hr = [(n0 + 4, cols(k)) for k in range(7, 13)] + [(n0 + 4 - i, cols(13)) for i in range(4)] + [(n0, cols(k)) for k in range(13, 7, -1)] + [(n0 + i, cols(7)) for i in range(4)]; prev = [idx[x] for x in hr]
        for r, (lm, t, su, sv, off) in enumerate(sl):
            a, b = (S, E) if lm == 0 else (E, W); ax = R._n(b - a); m = B._lerp(a, b, t); up = R._n(V(0, 0, 1) - ax * ax[2]); bk = np.cross(ax, up); bk = bk if bk[1] < 0 else -bk; cur = []; pin = 1 if r >= len(sl) - 3 else 0
            for i in range(20): an = np.radians((i - 3) * 18.); d = up * np.cos(an) + bk * np.sin(an); p = m + d * .062; inner = max(0., -np.dot(d, V(0, -1, 0))) if .6 < (t if lm == 0 else 1 + t) < 1.35 else 0; cur.append(c.v((p[0] * s, p[1], p[2]), su, sv + .04 * inner, pin, off, f"sleeve{r}")); u = min(1., max(0., ((t if lm == 0 else 1 + t) - .7) / 1.1)); c.tw[cur[-1]] = (V(m[0] * s, m[1], m[2]), V(ax[0] * s, ax[1], ax[2]), np.radians(18. if s > 0 else -13.) * u * u * (3 - 2 * u))
            for i in range(20): k = (i + 1) % 20; q = (prev[i], prev[k], cur[k], cur[i]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="cuff" if r >= len(sl) - 2 else "sleeve", rc=((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1)) if s > 0 else ((i + 1, r), (i, r), (i, r + 1), (i + 1, r + 1)), grp="SR" if s > 0 else "SL")
            prev = cur
    return c.done()


def relax(c, F, lo, h, it=120, keep=None):
    """Even out the pattern on the body: smooth tangentially, pull back to the offset surface."""
    n = len(c.P); A_, D_ = {}, np.zeros(n); E = np.concatenate([c.Q[:, [i, (i + 1) % 4]] for i in range(4)]); E = np.unique(np.sort(E, 1), axis=0); cnt = np.zeros(n); np.add.at(cnt, E.reshape(-1), 1)
    fix = np.array(["yoke" not in t and "chest" not in t and "gusset" not in t and "crotch" not in t and "sleeve0" not in t and "leg0" not in t for t in c.tag]) if keep is None else keep; _project(c.P, c.off, F, lo, h, 30)
    for _ in range(it):
        S = np.zeros((n, 3)); np.add.at(S, E[:, 0], c.P[E[:, 1]]); np.add.at(S, E[:, 1], c.P[E[:, 0]]); T = S / cnt[:, None]; w = np.where(fix, .0, .5)[:, None]; c.P += (T - c.P) * w; mid = np.array([t == "gusset" for t in c.tag]) | (np.abs(c.P[:, 0]) < 1e-9); c.P[mid, 0] = 0; _project(c.P, c.off, F, lo, h, 2); c.P[mid, 0] = 0
    return c


# ================================================================ subdivision
def subdivide(Q, n, S):
    """Lattice of every quad with shared borders. Returns G (quads, S+1, S+1) vertex ids [row, column], and idx, w: each fine vertex as a mix of 4 cage vertices."""
    ed, idx, w = {}, [(i, i, i, i) for i in range(n)], [(1., 0, 0, 0)] * n; G = np.empty((len(Q), S + 1, S + 1), np.int64); t = np.arange(S + 1) / S
    def edge(a, b):
        k = (min(a, b), max(a, b))
        if k not in ed:
            s0 = len(idx); ed[k] = s0
            for m in range(1, S): idx.append((k[0], k[1], k[0], k[0])); w.append((1 - m / S, m / S, 0, 0))
        r = np.arange(ed[k], ed[k] + S - 1); return r if a < b else r[::-1]
    for qi, (a, b, c, d) in enumerate(Q):                                   # a (0,0)  b (0,S)  c (S,S)  d (S,0)
        g = G[qi]; g[0, 0], g[0, S], g[S, S], g[S, 0] = a, b, c, d; g[0, 1:S], g[S, 1:S], g[1:S, 0], g[1:S, S] = edge(a, b), edge(d, c), edge(a, d), edge(b, c); s0 = len(idx)
        for i in range(1, S):
            for j in range(1, S): u, v = t[j], t[i]; idx.append((a, b, c, d)); w.append(((1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v))
        g[1:S, 1:S] = np.arange(s0, s0 + (S - 1) ** 2).reshape(S - 1, S - 1)
    return G, np.array(idx), np.array(w)


def weld(G, Q):
    """Triangles are stored as quads with one side of length zero: make that side one single point."""
    G = G.copy(); S = G.shape[1] - 1; Q = np.asarray(Q)
    for a, b, row, col in ((0, 1, 0, slice(None)), (3, 2, S, slice(None)), (0, 3, slice(None), 0), (1, 2, slice(None), S)): z = np.flatnonzero(Q[:, a] == Q[:, b]); G[z, row, col] = Q[z, a][:, None]
    return G


def quads_of(G): S = G.shape[1] - 1; return np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4)


@nb.njit(cache=True)
def _opposites(Q, n):
    """nb[v]: neighbours; op[v, i]: index of the neighbour straight across the vertex, or -1."""
    N = -np.ones((n, 10), np.int64); C = np.zeros(n, np.int64); sh = np.zeros((n, 10, 10), np.uint8)
    def add(v, a):
        for i in range(C[v]):
            if N[v, i] == a: return i
        N[v, C[v]] = a; C[v] += 1; return C[v] - 1
    for q in Q:
        for k in range(4): v, a, b = q[k], q[(k + 3) % 4], q[(k + 1) % 4]; i, j = add(v, a), add(v, b); sh[v, i, j] += 1; sh[v, j, i] += 1
    op = -np.ones((n, 10), np.int64)
    for v in range(n):
        if C[v] in (3, 4):
            for i in range(C[v]):
                m, c = -1, 0
                for j in range(C[v]):
                    if j != i and sh[v, i, j] == 0: m = j; c += 1
                if c == 1: op[v, i] = m
    return N, C, op


@nb.njit(cache=True)
def _walk(N, C, op, X, SL, k, stride):
    """Long lines of k edges: (start, end, length along the cloth)."""
    out = []
    for v in range(0, len(C)):
        if v % stride: continue
        for i in range(C[v]):
            a, b = v, N[v, i]; L = SL[v, i]; ok = True
            for s in range(k - 1):
                ia = -1
                for j in range(C[b]):
                    if N[b, j] == a: ia = j
                o = op[b, ia]
                if o < 0: ok = False; break
                L += SL[b, o]; a, b = b, N[b, o]
            if ok and (v < b or stride > 1): out.append((v, b, L))
    return out


# ================================================================ solver
@nb.njit(cache=True, fastmath=True)
def _dist(X, W, I, J, L, comp, h2, unilateral, rev):
    n = len(I)
    for q in range(n):
        c = n - 1 - q if rev else q; i, j = I[c], J[c]; wi, wj = W[i], W[j]; w = wi + wj
        if w == 0: continue
        dx, dy, dz = X[j, 0] - X[i, 0], X[j, 1] - X[i, 1], X[j, 2] - X[i, 2]; l = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; C = l - L[c]
        if unilateral and C <= 0: continue
        s = C / (l * (w + comp / h2)); X[i, 0] += wi * s * dx; X[i, 1] += wi * s * dy; X[i, 2] += wi * s * dz; X[j, 0] -= wj * s * dx; X[j, 1] -= wj * s * dy; X[j, 2] -= wj * s * dz


@nb.njit(cache=True, fastmath=True)
def _bend(X, W, T, comp, h2, D0, rev, k0):
    n = len(T)
    for q in range(n):
        c = n - 1 - q if rev else q; a, b, d = T[c, 0], T[c, 1], T[c, 2]; w = W[a] + 4 * W[b] + W[d]
        if w == 0: continue
        d2 = 0.
        for k in range(3): e = X[a, k] - 2 * X[b, k] + X[d, k] - D0[c, k]; d2 += e * e
        s = 1. / (w + comp[c] * (1. + d2 / (k0 * k0)) / h2)
        for k in range(3): e = (X[a, k] - 2 * X[b, k] + X[d, k] - D0[c, k]) * s; X[a, k] -= W[a] * e; X[b, k] += 2 * W[b] * e; X[d, k] -= W[d] * e


@nb.njit(cache=True, fastmath=True)
def _contact(X, P, W, off, F, lo, h, mu):
    for i in range(len(X)):
        if W[i] == 0: continue
        d, a, b, c = _sd(F, lo, h, X[i, 0], X[i, 1], X[i, 2]); e = off[i] - d
        if e > 0:
            X[i, 0] += a * e; X[i, 1] += b * e; X[i, 2] += c * e; dx, dy, dz = X[i, 0] - P[i, 0], X[i, 1] - P[i, 1], X[i, 2] - P[i, 2]; n = dx * a + dy * b + dz * c; tx, ty, tz = dx - n * a, dy - n * b, dz - n * c; t = np.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12; f = min(1., mu * e / t); X[i, 0] -= tx * f; X[i, 1] -= ty * f; X[i, 2] -= tz * f


@nb.njit(cache=True, fastmath=True)
def _tether(X, A, N, W, lim, k):
    """The cloth may lift off the body but does not slide along it by more than lim: spare length has to fold where it is, as in clothes that are worn."""
    for i in range(len(X)):
        if W[i] == 0: continue
        dx, dy, dz = X[i, 0] - A[i, 0], X[i, 1] - A[i, 1], X[i, 2] - A[i, 2]; n = dx * N[i, 0] + dy * N[i, 1] + dz * N[i, 2]; tx, ty, tz = dx - n * N[i, 0], dy - n * N[i, 1], dz - n * N[i, 2]; t = np.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12
        if t > lim[i]: f = k * (1 - lim[i] / t); X[i, 0] -= tx * f; X[i, 1] -= ty * f; X[i, 2] -= tz * f


@nb.njit(cache=True, fastmath=True)
def _self(X, X0, W, r, head, nxt, near):
    """Keeps cloth layers r apart. Vertices that are neighbours on the pattern are ignored."""
    n = len(X); M = len(head); head[:] = -1; ih = 1. / r
    for i in range(n): k = (int(np.floor(X[i, 0] * ih)) * 73856093 ^ int(np.floor(X[i, 1] * ih)) * 19349663 ^ int(np.floor(X[i, 2] * ih)) * 83492791) % M; nxt[i] = head[k]; head[k] = i
    for i in range(n):
        cx, cy, cz = int(np.floor(X[i, 0] * ih)), int(np.floor(X[i, 1] * ih)), int(np.floor(X[i, 2] * ih))
        for ax in range(-1, 2):
            for ay in range(-1, 2):
                for az in range(-1, 2):
                    j = head[((cx + ax) * 73856093 ^ (cy + ay) * 19349663 ^ (cz + az) * 83492791) % M]
                    while j >= 0:
                        if j > i:
                            dx, dy, dz = X[j, 0] - X[i, 0], X[j, 1] - X[i, 1], X[j, 2] - X[i, 2]; d2 = dx * dx + dy * dy + dz * dz
                            if d2 < r * r and d2 > 1e-14:
                                rx, ry, rz = X0[j, 0] - X0[i, 0], X0[j, 1] - X0[i, 1], X0[j, 2] - X0[i, 2]
                                if rx * rx + ry * ry + rz * rz > near * near and W[i] + W[j] > 0: d = np.sqrt(d2); s = (r - d) / d / (W[i] + W[j]) * .5; X[i, 0] -= W[i] * s * dx; X[i, 1] -= W[i] * s * dy; X[i, 2] -= W[i] * s * dz; X[j, 0] += W[j] * s * dx; X[j, 1] += W[j] * s * dy; X[j, 2] += W[j] * s * dz
                        j = nxt[j]


def smooth_noise(P, seed, scale, n=24):
    """Cheap smooth 3D noise in -1..1."""
    r = np.random.RandomState(seed); K = r.randn(n, 3) / scale; ph = r.rand(n) * 6.283; return np.sin(P @ K.T * 6.283 / 2.2 + ph).sum(1) / np.sqrt(n / 2) * .6


def drape(cage, F, lo, h, S=8, steps=(700, 1200, 700), levels=(2, 4, 8), bend=1.2e-5, rho=.26, g=(1.2, 1.2, 2.5), mu=.6, seed=1, noise=.0012, log=print, hz=(600, 900, 1200), shear=2.0e-2, crease=22., uneven=.09, slack=(.25, .9, 1.), tether=.011, still=None):
    """Coarse to fine cloth simulation. bend: bending stiffness (N m), rho: kg/m2. Returns (X, G, idx, w) of the finest level."""
    prev = None
    for lv, S_ in enumerate(levels):
        t0 = time.time(); G, idx, w = subdivide(cage.Q, len(cage.P), S_); mix = lambda a: (a[idx] * (w if np.ndim(a) == 1 else w[..., None])).sum(1); X0 = mix(cage.P); off = mix(cage.off); pinf = mix(cage.pin.astype(float)) > .999; free_ = np.ones(len(X0), bool) if still is None else mix(still.astype(float)) < 1e-6; X0[free_] = _proj(X0[free_], off[free_], F, lo, h); XT = mix(cage.twisted()); XT[free_] = _proj(XT[free_], off[free_], F, lo, h); pinf |= ~free_; N0 = _normals(XT, quads_of(G))
        su, sv = mix(cage.su), mix(cage.sv); free = np.clip((sv - 1) / .15, 0, 1); su = su + uneven * .45 * free * smooth_noise(X0, seed + 40, .07); sv = sv + uneven * free * smooth_noise(X0, seed + 41, .055)
        lim = (tether + .014 * np.clip((1.13 - sv) / .08, 0, 1)) * (1 + .45 * smooth_noise(X0, seed + 50, .09)); lim = lim + (mix(cage.slipv) if hasattr(cage, "slipv") else 0.)
        if prev is None: X = X0 + noise * smooth_noise(X0, seed, .11)[:, None] * _normals(X0, quads_of(G))
        else: X = _smooth(_refine(prev, levels[lv - 1], S_, G, len(X0)), quads_of(G), 3 * S_ // levels[lv - 1], pinf); X = X + noise * .35 * smooth_noise(X0, seed + 7 * lv, .05)[:, None] * _normals(X, quads_of(G))
        Q = quads_of(G); n = len(X0)
        U = np.concatenate([np.stack([G[:, :, :-1].reshape(-1), G[:, :, 1:].reshape(-1)], 1)]); Vv = np.stack([G[:, :-1, :].reshape(-1), G[:, 1:, :].reshape(-1)], 1); E = np.concatenate([U, Vv]); ty = np.r_[np.zeros(len(U)), np.ones(len(Vv))]; key = np.sort(E, 1); _, u = np.unique(key[:, 0] * n + key[:, 1], return_index=True); E, ty = E[u], ty[u]; ok = np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1) > 1e-7; E, ty = E[ok], ty[ok]
        L0 = np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1); sc = np.where(ty == 0, su[E].mean(1), sv[E].mean(1)); L1 = L0 * sc; o = np.random.RandomState(3).permutation(len(E)); o = o[np.argsort(o // 4096, kind="stable")]; E, L0, L1, ty = E[o], L0[o], L1[o], ty[o]
        N, C, op = _opposites(Q, n); SL = np.zeros((n, 10)); em = {}; lut = dict(zip((np.sort(E, 1)[:, 0] * n + np.sort(E, 1)[:, 1]).tolist(), (L1 / L0).tolist()))
        a = np.repeat(np.arange(n), 10); b = N.reshape(-1); ok = b >= 0; kk = np.minimum(a[ok], b[ok]) * n + np.maximum(a[ok], b[ok]); s_ = np.zeros(n * 10); s_[ok] = np.linalg.norm(X0[a[ok]] - X0[b[ok]], axis=1) * np.array([lut.get(int(x), 1.) for x in kk]); SL = s_.reshape(n, 10)
        lng = []
        for k, st in ((4, 1), (12, 3), (36, 7)):
            if k < S_ * 12: r = _walk(N, C, op, X0, SL, k, st); lng.append((np.array([x[0] for x in r]), np.array([x[1] for x in r]), np.array([x[2] for x in r]) * 1.002))
        tri = np.array([(N[v, i], v, N[v, op[v, i]]) for v in range(n) for i in range(C[v]) if op[v, i] > i]); D1 = np.concatenate([Q[:, [0, 2]], Q[:, [1, 3]]]); D1 = D1[np.linalg.norm(X0[D1[:, 0]] - X0[D1[:, 1]], axis=1) > 1e-7]; Ld = np.linalg.norm(X0[D1[:, 0]] - X0[D1[:, 1]], axis=1); Ls = Ld * (su[D1].mean(1) + sv[D1].mean(1)) / 2
        cell = L0.mean(); m = rho * cell * cell; W = np.where(pinf, 0., 1. / m); dt = 1. / hz[lv]; h2 = dt * dt; kb = bend / cell ** 2; cb = np.full(len(tri), 1. / kb); D0 = (X0[tri[:, 0]] - 2 * X0[tri[:, 1]] + X0[tri[:, 2]]) * .25; cs = shear if shear else 0.
        P = X.copy(); Vel = np.zeros_like(X); head = -np.ones(1 << 18, np.int64); nxt = np.empty(n, np.int64); ns = steps[lv]; fine = lv == len(levels) - 1; gs = g[lv]; o_ = off * 0 + .001; damp = .985 if not fine else .97
        for st in range(ns):
            r_ = min(1., st / (ns * .4)); s0 = slack[lv - 1] if lv else 0.; f = s0 + (slack[lv] - s0) * r_; L = L0 + (L1 - L0) * f; A = X0 + (XT - X0) * (r_ if lv == 0 else 1.); X[pinf] = A[pinf]; P[:] = X; Vel[:, 2] -= gs * dt; X += Vel * dt * (W > 0)[:, None]; rev = bool(st & 1)
            for I, J, Lk in lng: _dist(X, W, I, J, Lk, 0., h2, True, rev)
            _dist(X, W, E[:, 0], E[:, 1], L, 1e-6, h2, False, rev); _dist(X, W, D1[:, 0], D1[:, 1], Ls, cs, h2, False, rev); _bend(X, W, tri, cb, h2, D0, rev, (1e3, 1e3, crease, crease)[min(lv, 3)] * cell * cell); _tether(X, A, N0, W, lim, .25); _contact(X, P, W, o_, F, lo, h, mu)
            if st % 4 == 0 and lv > 0: _self(X, X0, W, cell * 1.05, head, nxt, cell * 3.2)
            Vel = (X - P) / dt * damp; sp = np.linalg.norm(Vel, axis=1); mx = 1.2; Vel *= np.where(sp > mx, mx / np.maximum(sp, 1e-9), 1.)[:, None]
        L = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1); log(f"   level {S_}: {n} points, cell {cell * 1000:.1f} mm, {ns} steps, stretch {np.percentile(L / L1, 5):.3f}..{np.percentile(L / L1, 95):.3f}, speed {np.median(sp):.3f} m/s, {time.time() - t0:.0f} s"); prev = (X, G)
    return X, G, idx, w


def _refine(prev, a, b, G, n):
    """Cloth of the coarser level interpolated to the finer lattice (smooth cubic along rows and columns inside each quad patch)."""
    X, g = prev; k = b // a; out = np.zeros((n, 3)); cnt = np.zeros(n); from_ = np.arange(b + 1) / k; i = np.minimum(from_.astype(int), a - 1); t = from_ - i; p = X[g]                                 # (quads, a+1, a+1, 3)
    A = p[:, i][:, :, i] * ((1 - t)[None, :, None, None] * (1 - t)[None, None, :, None]) + p[:, i + 1][:, :, i] * (t[None, :, None, None] * (1 - t)[None, None, :, None]) + p[:, i][:, :, i + 1] * ((1 - t)[None, :, None, None] * t[None, None, :, None]) + p[:, i + 1][:, :, i + 1] * (t[None, :, None, None] * t[None, None, :, None])
    np.add.at(out, G.reshape(-1), A.reshape(-1, 3)); np.add.at(cnt, G.reshape(-1), 1); return out / cnt[:, None]


def _smooth(X, Q, it, fix):
    E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]); E = np.unique(np.sort(E, 1), axis=0); n = len(X); cnt = np.bincount(E.reshape(-1), minlength=n).clip(1)[:, None]; free = ~fix
    for _ in range(it):
        S = np.stack([np.bincount(E[:, 0], X[E[:, 1], k], n) + np.bincount(E[:, 1], X[E[:, 0], k], n) for k in range(3)], 1) / cnt; X = X.copy(); X[free] += .6 * (S[free] - X[free])
    return X


def untangle(X, Q, fix, lim=.30, it=40, log=print):
    """Loosens places where the cloth is folded so sharply that it turns inside out (they show as black scratches)."""
    n = len(X); E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]); E = E[E[:, 0] != E[:, 1]]; E = np.unique(np.sort(E, 1), axis=0); cnt = np.bincount(E.reshape(-1), minlength=n).clip(1)[:, None]; av = lambda Y: np.stack([np.bincount(E[:, 0], Y[E[:, 1], k], n) + np.bincount(E[:, 1], Y[E[:, 0], k], n) for k in range(Y.shape[1])], 1) / cnt; X = X.copy(); first = None
    for k in range(it):
        q = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]]); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-15; N = _normals(X, Q)
        for _ in range(8): N = .4 * N + .6 * av(N)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; bad = np.einsum("ij,ij->i", q, N[Q].mean(1)) < lim; first = int(bad.sum()) if first is None else first
        if not bad.any(): break
        m = np.zeros((n, 1)); m[Q[bad].reshape(-1)] = 1.
        for _ in range(4): m = np.maximum(m, av(m) * 1.5).clip(0, 1)
        m[fix] = 0
        for _ in range(4): X += .5 * m * (av(X) - X)
    log(f"   pinched quads: {first} -> {int(bad.sum())} after {k + 1} rounds"); return X


def _normals(X, Q):
    n = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]]); N = np.zeros_like(X)
    for k in range(4): np.add.at(N, Q[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def fit(cage, X, G, idx, w, it=30, sm=.0):
    """Cage vertices that reproduce the cloth best when the quads are filled in linearly (least squares by simple iteration)."""
    n = len(cage.P); P = X[:n].copy(); den = np.zeros(n); np.add.at(den, idx.reshape(-1), (w ** 1).reshape(-1))
    for _ in range(it): r = X - (P[idx] * w[..., None]).sum(1); acc = np.zeros((n, 3)); np.add.at(acc, idx.reshape(-1), (r[:, None] * w[..., None]).reshape(-1, 3)); P += acc / den[:, None] * 1.25
    return P


def tidy_shirt(d, tr, log=print):
    """Last touch on the draped shirt: a calm hem line, the fold always in front of the belt (at least 4 mm), and the inside of the collar closed on the neck. d = arrays of shirt.npz, tr = fine points of the trousers."""
    from scipy.ndimage import gaussian_filter1d as g1, maximum_filter
    X, G, rc = d["X"].astype(float), d["G"], d["rc"]; S = G.shape[1] - 1; N = 40 * S; t = np.arange(S + 1); q = np.flatnonzero((d["qtag"] == "torso") & (rc[..., 1].max(1) <= 4)); H = np.full((4 * S + 1, N), -1)
    for i in q: k, r = int(rc[i, 3, 0]), int(rc[i, 3, 1]); H[np.ix_((r + 1) * S - t, (k * S + t) % N)] = G[i]
    P = X[H].copy(); v = np.arange(4 * S + 1) / S; up = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((v - a) / (b - a), 0, 1))
    w = (up(.15, .6) * (1 - up(1.1, 2.0)))[:, None, None]; P += w * (g1(P, 8. * S / 12, axis=1, mode="wrap") - P)                          # hem line without zigzag
    c = np.array((0., -.010)); th = lambda p: np.degrees(np.arctan2(p[..., 0], p[..., 1] - c[1])) % 360; ra = lambda p: np.hypot(p[..., 0], p[..., 1] - c[1]); T = tr[tr[:, 2] > .985]; ti, zi = (th(T) / 2).astype(int) % 180, ((T[:, 2] - .985) / .002).astype(int)
    R_ = np.zeros((180, 60)); np.maximum.at(R_, (ti, zi), ra(T)); R_ = np.where(R_ > 0, R_, maximum_filter(R_, (5, 5), mode=("wrap", "nearest"))); top = np.array([np.flatnonzero(r > 0).max() for r in R_]); R_ = np.array([np.where(np.arange(60) > a, r[a], r) for r, a in zip(R_, top)]); ztop = g1(.985 + (top + 1) * .002, 2, mode="wrap")
    def short(P): a = (th(P) / 2).astype(int) % 180; z = P[..., 2]; need = R_[a, np.clip(((z - .985) / .002).astype(int), 0, 59)] + .004 - np.maximum(z - ztop[a] - .002, 0) * 1.3; return np.where((v >= 1 - 1e-6)[:, None], np.maximum(need - ra(P), 0), 0)
    lo = np.minimum(P[S, :, 2], ztop[(th(P[S]) / 2).astype(int) % 180] - .011); P[..., 2] += ((up(.2, 1.) * (1 - up(1., 2.4)))[:, None]) * g1(np.minimum(lo - P[S, :, 2], 0), 6. * S / 12, mode="wrap")
    d0 = short(P); worst = d0.max(); e = d0.copy(); e[:S] = d0[S] * up(.3, 1.)[:S, None]
    for _ in range(14): e = np.maximum(np.maximum(e, 0), g1(g1(e, 4. * S / 12, axis=1, mode="wrap"), 2.5 * S / 12, axis=0, mode="nearest")); e[:S] = np.minimum(e[:S], e[S] * up(.3, 1.)[:S, None])
    di = np.stack([P[..., 0], P[..., 1] - c[1]], -1); di /= np.linalg.norm(di, axis=-1, keepdims=True); P[..., :2] += di * e[..., None]; X[H] = P; log(f"   hem: shirt was up to {worst * 1000:.1f} mm behind the belt, now {short(P).max() * 1000:.1f} mm")
    q = np.flatnonzero((d["qtag"] == "collar") & (rc[..., 1].max(1) == rc[d["qtag"] == "collar"][..., 1].max())); f = np.zeros(len(X)); np.maximum.at(f, G[q], np.broadcast_to((1 - t / S)[:, None], G[q].shape))          # last collar row = lining:
    h = np.stack([X[:, 0], X[:, 1] + .030], 1); h /= np.linalg.norm(h, axis=1, keepdims=True) + 1e-9; X[:, :2] -= .009 * f[:, None] * h; X[:, 2] -= f * (.034 - .022 * np.maximum(h[:, 1], 0))                      # deeper into the neck and 3 cm down, else one looks out between collar and neck
    return X


GARMENTS = {"trousers": trousers_cage, "shirt": shirt_cage}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in GARMENTS] or ["trousers", "shirt"]; quick = "--quick" in sys.argv; t = time.time(); F, lo, h = field(); print(f"field {F.shape} {time.time() - t:.1f} s", flush=True)
    for nme in names:
        c = GARMENTS[nme](); kw = {}
        if nme == "shirt": F, lo, h = field(belt=.0150, neck=True); kw = dict(g=(2.2, 2.2, 4.0))
        relax(c, F, lo, h); print(nme, len(c.P), "cage points", len(c.Q), "quads", 2 * len(c.Q), "triangles", flush=True)
        X, G, idx, w = drape(c, F, lo, h, levels=(2, 4) if quick else (2, 4, 12), log=lambda *a: print(*a, flush=True), **kw); X = untangle(X, quads_of(G), (c.pin[idx] * (w > 0)).max(1) > 0); os.makedirs(SRC, exist_ok=True)
        if nme == "shirt": X = tidy_shirt(dict(X=X, G=G, rc=np.array(c.rc, float), qtag=np.array(c.qtag)), np.load(f"{SRC}/trousers.npz")["X"])
        P = fit(c, X, G, idx, w)
        np.savez_compressed(f"{SRC}/{nme}.npz", X=X.astype(np.float32), G=G.astype(np.int32), idx=idx.astype(np.int32), w=w.astype(np.float32), P=P.astype(np.float32), P0=c.P.astype(np.float32), Q=c.Q.astype(np.int32), tag=np.array(c.tag), qtag=np.array(c.qtag), pin=c.pin, rc=np.array(c.rc, np.float32), grp=np.array(c.grp)); print(f"{nme} saved, {time.time() - t:.0f} s", flush=True)
