"""Black Friday - things the Looters wear that are shaped, not draped: sneakers, knitted beanie, paper bag, half mask. Same file format as gear_a_cloth.py.

~/gen3d/.venv/bin/python -B art/characters/gear_a_parts.py [sneaker] [beanie] [bag] [halfmask]      -> art/characters/gear_src/<part>.npz (sneaker: boot.npz and sole.npz)
"""
import importlib.util, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.setdefault("NUMBA_CACHE_DIR", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a/numba"))); os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import base_rig as R, base_cloth as C, base_head as HD, base_parts as BP
OUT = os.path.join(HERE, "gear_src"); V = C.V; rad = np.radians; st = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def copy_of(name):
    """A second copy of one of the base modules, so that its settings can be changed without touching the base person."""
    s = importlib.util.spec_from_file_location("gear__" + name, os.path.join(HERE, name + ".py")); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m


def head(extra=0.): return BP.Shape([(k, p) for k, p in HD.head_groups(True)], .018)


def shoot(sh, c, d, off, s0=.20, it=70):
    """Distance along the directions d from c to where the shape is off away."""
    s = np.full(len(d), s0) if np.isscalar(s0) else s0.copy()
    for _ in range(it): s = s - np.clip(sh.d(c + d * s[:, None]) - off, -.02, .03) * .8
    return c + d * s[:, None]


def finish(name, b, fn, S=12, fix=None):
    """Fine points of every quad from the surface function fn(col, row, tag)."""
    b.done(); used = np.unique(b.Q); m = -np.ones(len(b.P), int); m[used] = np.arange(len(used)); b.P = b.P[used]; b.tag = [b.tag[i] for i in used]; b.Q = m[b.Q]; G, idx, w = C.subdivide(b.Q, len(b.P), S); X = (b.P[idx] * w[..., None]).sum(1); acc = np.zeros_like(X); cnt = np.zeros(len(X)); qt = np.array(b.qtag); rc = np.array(b.rc, float)
    for t in dict.fromkeys(b.qtag):
        q = qt == t; L = BP.lattice(lambda c, r: fn(c, r, t), rc[q], S)
        if L is not None: np.add.at(acc, G[q].reshape(-1), L.reshape(-1, 3)); np.add.at(cnt, G[q].reshape(-1), 1)
    m = cnt > 0; X[m] = acc[m] / cnt[m][:, None]
    if fix: X = fix(X, G)
    b.P = X[:len(b.P)].copy(); BP.SRC, keep = OUT, BP.SRC; os.makedirs(OUT, exist_ok=True); BP.save(name, b, X, G, idx, w, grp=np.array(b.qtag)); BP.SRC = keep


# ================================================================ sneaker
def sneaker():
    P = copy_of("base_parts"); P.SRC = OUT; os.makedirs(OUT, exist_ok=True); B0 = P.BOOT
    P.BOOT = [(.2190, .0415, .2190, .0320, .0150, .00, 2.0, -.006), (.2165, .0505, .2170, .0235, .0295, .06, 2.15, -.006), (.2055, .0595, .2085, .0185, .0400, .11, 2.3, -.0045), (.1835, .0660, .1865, .0145, .0465, .16, 2.4, -.002), (.1550, .0735, .1590, .0120, .0498, .20, 2.35, 0), (.1270, .0835, .1290, .0115, .0500, .22, 2.3, .001),
              (.1010, .0965, .0980, .0150, .0470, .20, 2.3, .002), (.0790, .1095, .0650, .0170, .0430, .18, 2.25, .002), (.0630, .1255, .0280, .0190, .0405, .12, 2.2, .001), (.0560, .1440, -.0200, .0210, .0400, .05, 2.2, .0), (.0540, .1620, -.0700, .0290, .0405, .01, 2.15, -.001), (.0560, .1800, -.0845, .0640, .0415, 0, 2.1, -.002),
              (.0600, .1965, -.0790, .1080, .0445, 0, 2.05, -.004), (.0630, .2080, -.0800, .1400, .0480, 0, 2.0, -.005), (.0590, .2130, -.0740, .1500, .0445, 0, 2.0, -.005), (.0480, .2050, -.0600, .1400, .0350, 0, 2.0, -.005)]
    P.sole_z = lambda f: np.interp(f, [-.09, -.02, .03, .09, .14, .19, .222], [.0370, .0345, .0300, .0262, .0252, .0275, .0335]); P.floor_z = lambda f: np.interp(f, [-.095, -.080, -.05, .140, .180, .228], [.007, .001, 0, 0, .003, .0150]); so = P.sole_outline; P.sole_outline = lambda: so(rim=.0026)
    P.boot(); P.sole()


# ================================================================ beanie
BC, BR = 32, 11
def beanie_surface():
    sh = head(); c0 = V(0, -.018, 1.700); rs = np.random.RandomState(4)
    #           row:   0     1     2     3      4      5     6     7     8     9     10    11
    down = np.array([.030, .000, .027, .052, .0555, .070, .095, .122, .149, .172, .190, .203])            # metres up from the lower edge
    off = np.array([.0010, .0085, .0128, .0112, .0058, .0066, .0075, .0085, .0095, .0104, .0112, .0115])
    def fn(col, row, tag):
        sp = col.shape; ph = col.reshape(-1) / BC * 2 * np.pi; r = row.reshape(-1); i = np.arange(12); u = np.interp(r, i, down); o = BP.spline(off[:, None], r)[:, 0] if tag != "brim" else np.interp(r, i, off) + .0022 * np.sin(np.pi * np.clip(r - 1, 0, 2) / 2)
        z0 = 1.691 + .024 * np.cos(ph); th = np.pi / 2 - np.arcsin(np.clip((z0 - 1.700) / .100, -1, 1)) - u / (.100 + o)
        t4 = np.pi / 2 - np.arcsin(np.clip((z0 - 1.700) / .100, -1, 1)) - down[4] / .106; th = np.where(r > 4, t4 * (1 - np.interp(r, range(4, 12), (0, .115, .26, .42, .58, .74, .885, 1.))), th)
        slouch = st((r - 5.0) / 5) * (.004 + .009 * st((-np.cos(ph) * np.sin(th) + .1) / .9)); lump = .0030 * C.smooth_noise(np.stack([np.sin(ph) * np.sin(th), np.cos(ph) * np.sin(th), np.cos(th)], 1) * .1, 11, .07) * st((r - 4) / 2); d = np.stack([np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)], 1); return shoot(sh, c0, d, o + slouch + lump).reshape(sp + (3,))
    return fn


def beanie():
    fn = beanie_surface(); b = BP.Build(); N = BC; rings = [[b.v(p) for p in fn(np.arange(N, dtype=float), np.full(N, float(r)), "brim" if r <= 3 else "knit")] for r in range(BR)]; tag = lambda r: "brim" if r < 3 else "fold" if r == 3 else "knit"
    for r in range(BR - 1):
        for k in range(N): l = (k + 1) % N; b.quad((rings[r][l], rings[r][k], rings[r + 1][k], rings[r + 1][l]), ((k + 1, r), (k, r), (k, r + 1), (k + 1, r + 1)), tag(r))
    t = rings[BR - 1]; e = lambda x: t[x % N]
    for i in range(N // 2): q = (e(i), e(i + 1), e(-i - 1), e(-i)); b.quad(q if i else (t[0], t[1], t[-1], t[-1]), ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1)), "crown")
    def g(c, r, tag):
        if tag != "crown": return fn(c, r, tag)
        # strip over the pole: c runs from front to back, r from one side to the other
        a = c / N * 2 * np.pi; x = np.sin(a) * (1 - 2 * r); y = np.cos(a); rr = np.hypot(x, y); ph = np.arctan2(x, y); d10 = fn(ph / (2 * np.pi) * N, np.full_like(ph, 10.), "knit"); k = np.clip(rr, 0, 1)[..., None]; ctr = d10.reshape(-1, 3).mean(0) if False else fn(np.array([0., 16.]), np.array([11., 11.]), 'knit').mean(0); h = ctr + (d10 - ctr) * k; h[..., 2] = ctr[2] + (d10[..., 2] - ctr[2]) * k[..., 0] ** 2; return h
    finish("beanie", b, g)


# ================================================================ paper bag from the store, worn upside down
BW_, BD, NF, NS = .272, .236, 8, 6                                                                    # width, depth, columns of the front and of a side
def bag_frame():
    n = 2 * (NF + NS); hw, hd = BW_ / 2, BD / 2; x = np.array([0, .25, .5, .75, 1.]) * hw; out = []
    out += [(q, hd) for q in x]; out += [(hw, hd - BD * i / NS) for i in range(1, NS + 1)]; out += [(hw - BW_ * i / NF, -hd) for i in range(1, NF + 1)]; out += [(-hw, -hd + BD * i / NS) for i in range(1, NS + 1)]; out += [(-q, hd) for q in x[::-1][1:-1]]; return np.array(out)


def bag():
    ring = bag_frame(); N = len(ring); b = BP.Build(); rows = 11; sh = head(); rs = np.random.RandomState(12); zt = 1.846; cy = -.008
    folds = []                                                                                           # creases of crumpled paper: planes with a sharp ridge, each only near its own place
    for i in range(95): a = rs.uniform(0, 2 * np.pi); c = V(BW_ / 2 * np.clip(1.5 * np.sin(a), -1, 1), BD / 2 * np.clip(1.5 * np.cos(a), -1, 1), rs.uniform(1.50, 1.85)); d = rs.normal(size=3); d /= np.linalg.norm(d); low = st((1.66 - c[2]) / .14); folds.append((c, d, rs.uniform(.012, .034), rs.uniform(.030, .075), rs.choice((-1, 1)) * rs.uniform(.0010, .0034) * (1 + 1.4 * low)))
    def shape(col, z, spread=True):
        c = np.mod(col, N); i = np.floor(c).astype(int); t = (c - i)[..., None]; p = ring[i % N] * (1 - t) + ring[(i + 1) % N] * t; low = st((1.62 - z) / .14)[..., None]; cs = np.minimum(np.abs(np.mod(c - 4, N)), np.minimum(np.abs(c - 4), np.minimum(np.abs(c - 10), np.minimum(np.abs(c - 18), np.abs(c - 24))))); side = ((c > 4) & (c < 10)) | ((c > 18) & (c < 24)); mid = np.where(c < 14, np.abs(c - 7), np.abs(c - 21)); tuck = np.where(side, .016 * np.clip(1 - mid / 3, 0, 1), 0.) * st((z - 1.60) / .12)
        p = p * (1 + low * V(.10, .16)); p = p - np.stack([np.sign(p[..., 0]) * tuck, 0 * tuck], -1); belly = .010 * np.sin(np.clip((z - 1.52) / .33, 0, 1) * np.pi); f = np.where(side, 0, 1.); p = p + np.stack([0 * f, np.sign(p[..., 1]) * belly * f * np.cos(np.clip(p[..., 0] / BW_, -1, 1) * np.pi)], -1); return np.stack([p[..., 0], p[..., 1] + cy, z], -1)
    def crumple(P, n, amt=1.):
        h = np.zeros(P.shape[:-1])
        for c, d, L, W, A in folds: q = P - c; h = h + A * np.maximum(0, 1 - np.abs(q @ d) / L) * np.exp(-(q ** 2).sum(-1) / (2 * W * W))
        return P + n * (h * amt)[..., None]
    zb = lambda col: 1.532 - .024 * np.cos(np.mod(col, N) / N * 2 * np.pi) + .006 * np.sin(np.mod(col, N) * 2.1)
    def wall(c, r, tag):
        z = zt - .004 + (zb(c) - zt + .004) * r / (rows - 1); z = z - .0045 * np.exp(-((np.minimum(np.abs(np.mod(c, N) - 4), np.minimum(np.abs(np.mod(c, N) - 24), np.minimum(np.abs(np.mod(c, N) - 10), np.abs(np.mod(c, N) - 18))))) / .8) ** 2) * (r < .5); P = shape(c, z); e = .02; tu = shape(c + e, z) - shape(c - e, z); n = np.cross(tu, V(0, 0, 1.)) * -1.; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n = np.where((n * (P - V(0, cy, 0)) * (1, 1, 0)).sum(-1, keepdims=True) < 0, -n, n); return crumple(P, n)
    def top(c, r, tag):                                                                                  # c 0..8 left to right, r 0..6 front to back
        x = (c / NF - .5) * BW_; y = (.5 - r / NS) * BD; ex, ey = np.abs(c / NF - .5) * 2, np.abs(.5 - r / NS) * 2; z = zt - .004 + .010 * (1 - ex ** 3) * (1 - ey ** 3) - .0045 * np.clip(ex + ey - 1.2, 0, 1); tuck = .016 * np.clip(1 - np.abs(r - 3) / 3, 0, 1) * np.where(ex > .98, 1, ex ** 6); return crumple(np.stack([x - np.sign(x) * tuck, y + cy, z], -1), V(0, 0, 1.), .8)
    rings = [[b.v(p) for p in wall(np.arange(N, dtype=float), np.full(N, float(r)), "")] for r in range(rows)]; face = lambda k: "front" if k < 4 or k >= 24 else "right" if k < 10 else "back" if k < 18 else "left"
    for r in range(rows - 1):
        for k in range(N): l = (k + 1) % N; b.quad((rings[r][k], rings[r][l], rings[r + 1][l], rings[r + 1][k]), ((k, r), (k + 1, r), (k + 1, r + 1), (k, r + 1)), face(k))
    grid = {}
    for i in range(NF + 1):
        for j in range(NS + 1):
            if j == 0: grid[i, j] = rings[0][(i - 4) % N]
            elif j == NS: grid[i, j] = rings[0][18 - i]
            elif i == NF: grid[i, j] = rings[0][4 + j]
            elif i == 0: grid[i, j] = rings[0][24 - j]
            else: grid[i, j] = b.v(top(np.array(float(i)), np.array(float(j)), ""))
    for i in range(NF):
        for j in range(NS): b.quad((grid[i, j + 1], grid[i + 1, j + 1], grid[i + 1, j], grid[i, j]), ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)), "top")
    def fix(X, G):                                                                                       # the head below shows through: nose and crown push the paper out
        for _ in range(6): d = sh.d(X); m = d < .005; X = X + sh.grad(X) * np.where(m, .005 - d, 0)[:, None]
        return X
    finish("bag", b, lambda c, r, t: top(c, r, t) if t == "top" else wall(c, r, t), fix=fix)


# ================================================================ half mask: thick neoprene, moulded
MC, MR = 9, 8
def halfmask():
    sh = head(); b = BP.Build(); ang = lambda c: rad(84.) * np.sign(c) * np.interp(np.abs(c), range(10), (0, .09, .19, .30, .42, .55, .69, .83, .965, 1.0)); zt = lambda a: np.interp(np.abs(np.degrees(a)), (0, 9, 20, 40, 65, 84), (1.6660, 1.6630, 1.6560, 1.6515, 1.6470, 1.6400)); zb = lambda a: np.interp(np.abs(np.degrees(a)), (0, 20, 45, 70, 84), (1.5740, 1.5770, 1.5880, 1.6060, 1.6180))
    def fn(c, r, tag):
        sp = c.shape; c, r = c.reshape(-1), r.reshape(-1); a = ang(c); t = np.clip((r - 1) / (MR - 2), 0, 1); a0, b0 = zt(a), zb(a); z = a0 + (b0 - a0) * t; o = np.interp(np.abs(c), (0, 5, 9), (.0062, .0060, .0040)); e = np.minimum(np.minimum(r, MR - r), 9 - np.abs(c)); o = np.where(e < 1, -.0005 + .0067 * np.sin(np.clip(e, 0, 1) * np.pi / 2), o); cen = np.stack([0 * z, np.full(len(z), -.012), z], 1); d = np.stack([np.sin(a), np.cos(a), 0 * a], 1); bump = .0055 * np.exp(-((np.degrees(a)) / 17) ** 2 - ((z - 1.622) / .022) ** 2); return shoot(sh, cen, d, o + bump * (e >= 1), .12).reshape(sp + (3,))
    ids = {(c, r): b.v(fn(np.array([float(c)]), np.array([float(r)]), "")[0]) for c in range(-MC, MC + 1) for r in range(MR + 1)}
    for r in range(MR):
        for c in range(-MC, MC): b.quad((ids[c, r], ids[c + 1, r], ids[c + 1, r + 1], ids[c, r + 1]), ((c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1)), "mask")
    def fix(X, G):
        """Neoprene spans the hollows beside the nose and between lip and chin."""
        q = C.quads_of(G); E = np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]); E = np.unique(np.sort(E, 1), axis=0); n = len(X); cnt = np.bincount(E.reshape(-1), minlength=n)[:, None]; bd = np.bincount(E.reshape(-1), minlength=n) < 4; near = bd.copy()
        for _ in range(12): m = near.copy(); np.logical_or.at(m, E[:, 0], near[E[:, 1]]); np.logical_or.at(m, E[:, 1], near[E[:, 0]]); near = m
        for _ in range(420):
            Y = np.stack([np.bincount(E[:, 0], X[E[:, 1], k], n) + np.bincount(E[:, 1], X[E[:, 0], k], n) for k in range(3)], 1) / cnt; X = np.where(near[:, None], X, X + .5 * (Y - X))
            if _ % 6 == 5: d = sh.d(X); X = X + sh.grad(X) * np.where(~near, np.maximum(.0058 - d, 0), 0)[:, None]
        return X
    finish("halfmask", b, fn, fix=fix)


PARTS = {f.__name__: f for f in (sneaker, beanie, bag, halfmask)}
if __name__ == "__main__":
    for n in ([a for a in sys.argv[1:] if a in PARTS] or list(PARTS)): t = time.time(); PARTS[n](); print(f"  {n} {time.time() - t:.1f} s", flush=True)
