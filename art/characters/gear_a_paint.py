"""Black Friday - sews and colors the street clothes on the sheets of base_sheet.py (called by gear_a_street.py draw and bake).
One function per garment fills the relief (metres) and the masks; relief_* adds the small structure of the material; color_* turns everything into albedo (alpha = how much of the material's tint a place takes), roughness and metal.
Positions are (column, row) of the patterns in gear_a_cloth.py and gear_a_parts.py."""
import json, os
import numpy as np, cv2
import base_paint as P
from base_paint import dense, rect, oval, shift, inset, offset, patch, wrinkle
from base_sheet import smooth, clip01, noise2, _polydist, _inside
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def flat(s, Q, m): s.panel(Q, m, 0, edge=.004, mask="flat")


def picture(s, part, grp, col, row, img, width, turn=0., thick=0., mask="ink", color=None):
    """Lays a picture (rgba 0..1 linear) on the cloth: width in metres, turn in radians. Colors go to s.pic, its alpha to the mask."""
    p, a, b, m = s.frame(part, grp, col, row); hh = width * img.shape[0] / img.shape[1]; r = int(np.hypot(width, hh) / m / 2) + 4; x0, y0 = max(0, int(p[0]) - r), max(0, int(p[1]) - r); x1, y1 = min(s.N, int(p[0]) + r), min(s.N, int(p[1]) + r); X, Y = np.meshgrid(np.arange(x0, x1) + .5 - p[0], np.arange(y0, y1) + .5 - p[1]); u = (X * a[0] + Y * a[1]) * m; v = (X * b[0] + Y * b[1]) * m; c, t = np.cos(turn), np.sin(turn); u, v = u * c + v * t, -u * t + v * c
    U = ((u / width + .5) * img.shape[1] - .5).astype(np.float32); W = ((v / hh + .5) * img.shape[0] - .5).astype(np.float32); o = cv2.remap(cv2.GaussianBlur(img, (0, 0), max(.01, .35 * m * img.shape[1] / width)).astype(np.float32), U, W, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); sl = (slice(y0, y1), slice(x0, x1)); ok = s.own[sl] == s.own[int(np.clip(p[1], 0, s.N - 1)), int(np.clip(p[0], 0, s.N - 1))]; al = o[..., 3] * ok
    if not hasattr(s, "pic"): s.pic = np.zeros((s.N, s.N, 3), np.float32)
    s.pic[sl] = s.pic[sl] * (1 - al[..., None]) + (o[..., :3] if color is None else np.array(color, np.float32)) * al[..., None]; M = s.m(mask)[sl]; np.maximum(M, al, out=M); s.h[sl] += thick * al


# ================================================================ hoodie
def hoodie(s):
    T = "hoodie"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n)
    for ln, lo in ((F, -10), (K, 10)):
        for c in np.arange(lo + .05, lo + 20, .10): s.stroke(ln((c, 1.0), (c, 1.96), n=3), m, .0021, .0010, soft=1., mask="rib")
        q = ln((lo, 2.02), (lo + 20, 2.02)); s.stroke(q, m, .0095, .0012, soft=.4); [s.stitch(q, m, off=o) for o in (-.0034, .0034)]; s.pucker(q, m, .0012, seed=3 + lo, wave=.014, reach=.026)
    for c, sd in ((10, 1), (30, 2)):
        for ln in (F, K): s.seam(ln((c, 2.1), (c, 9)), m, "plain", seed=sd); s.seam(ln((c, 13), (c, 16)), m, "edge", seed=sd + 4, puck=.7)
        i, o = (7, 13) if c == 10 else (33, 27)
        for q, z in ((F((c, 9), (i, 9), (i, 13), (c, 13)), 8), (K((c, 9), (o, 9), (o, 13), (c, 13)), 12)): s.stroke(q, m, .0085, .0011, soft=.4); s.stroke(q, m, .0016, -.0010, soft=1.); [s.stitch(q, m, off=x) for x in (-.0033, .0033)]; s.pucker(q, m, .0008, seed=sd + z, wave=.013, reach=.018)
    # pocket for both hands
    pk = [(-.158, -.094), (.158, -.094), (.158, -.012), (.150, .004), (.104, .102), (.098, .106), (-.098, .106), (-.104, .102), (-.150, .004), (-.158, -.012)]; Q = dense(s.shape(T, "F", .001, 5.05, pk)); flat(s, Q, m); s.panel(Q, m, .0038, edge=.0030, puff=.0060, puff_r=.040, big=True, cover=True, mask="pocket"); wrinkle(s, Q, m, .0011, .085, 21, turn=.2); patch(s, Q, m, .0014, rows=(.0040, .0100), seed=22)
    for sg in (1, -1): q = np.array(s.shape(T, "F", .001, 5.05, [(.158 * sg, -.010), (.150 * sg, .004), (.104 * sg, .100)])); s.stroke(q, m, .0180, .0014, soft=.25, off=0, mask="edge_worn"); s.stroke(q, m, .0050, -.0030, soft=1., off=.0095 * sg); [s.stitch(q, m, off=o * -sg) for o in (.0060, .0095)]
    for sg in (1, -1): [s.stroke(np.array(s.shape(T, "F", .001, 5.05, [(x * sg, y), ((x + .012) * sg, y + .002)])), m, .0030, .0008, soft=.8, mask="stitch") for x, y in ((.142, -.010), (.092, .100))]
    for ln, lo in ((F, -10), (K, 10)): q = ln((lo, 15.93), (lo + 20, 15.93)); s.stroke(q, m, .0080, .0010, soft=.5); s.stitch(q, m, off=.0055); s.pucker(q, m, .0008, seed=31 + lo)
    q = K((13, 15.0), (20, 14.4), (27, 15.0)); s.seam(q, m, "edge", seed=36)
    for g, sd in (("SR", 80), ("SL", 110)):
        L = lambda *p, n=8: s.line(T, g, p, n)
        for c in np.arange(.125, 20, .25): s.stroke(L((c, 15.0), (c, 15.95), n=3), m, .0021, .0010, soft=1., mask="rib")
        for a, b in ((0, 12.99), (13.01, 20)): q = L((a, 15.0), (b, 15.0)); s.stroke(q, m, .0085, .0012, soft=.4); [s.stitch(q, m, off=o) for o in (-.0030, .0030)]; s.pucker(q, m, .0014, seed=sd + int(a), wave=.011, reach=.024); q = L((a, .05), (b, .05)); s.pucker(q, m, .0008, seed=sd + 1 + int(a), wave=.013, reach=.016)
        for c in (12.999, 13.001): s.seam(L((c, .1), (c, 15)), m, "plain", seed=sd + 2)


def hood_up(s):
    T = "hood_up"; m = s.parts[T]["m"]
    for g, c, e, sg, sd in (("HR", 13.999, 0, 1, 1), ("HL", 14.001, 28, -1, 5)):
        L = lambda *p, n=8: s.line(T, g, p, n); s.seam(L((c, .1), (c, 9)), m, "flat", seed=sd); s.seam(L((e, 8.98), (14, 8.98)), m, "flat", seed=sd + 1); q = L((e + sg * .95, 0), (e + sg * .95, 9)); s.stroke(q, m, .0030, -.0008, soft=1.); s.stitch(q, m); s.stitch(q, m, off=.0055 * sg); s.pucker(q, m, .0011, seed=sd + 2, wave=.013, reach=.018); q = L((e + sg * .34, 0), (e + sg * .34, 9)); s.stroke(q, m, .0210, .0046, soft=1., big=True)
        q = L((e, .06), (14, .06)); s.stroke(q, m, .0090, .0012, soft=.5); s.stitch(q, m, off=.0050); s.pucker(q, m, .0012, seed=sd + 3, wave=.012, reach=.022); eyelet(s, T, g, e + sg * .46, .80, m)
        q = L((e + sg * 4.5, 7.4), (e + sg * 9, 5.4), (14, 4.6)); s.seam(q, m, "edge", seed=sd + 9) if False else None


def eyelet(s, T, g, c, r, m, R_=.0056):
    P_ = np.array(s.shape(T, g, c, r, oval(2 * R_, 2 * R_))); s.panel(P_, m, .0014, edge=.0014, mask="metal", cover=True); s.panel(np.array(s.shape(T, g, c, r, oval(R_, R_))), m, -.0026, edge=.0008, mask="hole"); s.pucker(P_, m, .0006, seed=5, closed=True)


def hood_down(s):
    T = "hood_down"; m = s.parts[T]["m"]; L = lambda *p, n=8: s.line(T, "D", p, n)
    for c in (19.999, 20.001): s.seam(L((c if c < 20 else 20.001, 2.2), (c, 10.6)), m, "flat", seed=int(c * 7) % 50)
    for a, b in ((0., 19.99), (20.01, 40.)): q = L((a, 3.0), (b, 3.0)); s.stitch(q, m); s.stitch(q, m, off=.0055); s.stroke(q, m, .0030, -.0008, soft=1.); s.pucker(q, m, .0012, seed=9 + int(a), wave=.013, reach=.020)


# ================================================================ jeans
def jeans(s):
    T = "jeans"
    for g in ("R", "L"):
        L = lambda *p, n=8: s.line(T, g, p, n); m = s.parts[T]["m"]; sd = 1 if g == "R" else 60; tan = dict(mask="thread2"); S = lambda q, off=0., closed=False: s.stitch(q, m, off=off, closed=closed, pitch=.0040, length=.0029, width=.0013, height=.0005, mask="thread2")
        q = L((10, 1), (10, 24)); s.stroke(q, m, .0100, .0009, soft=.35, mask="ridge2"); s.stroke(q, m, .0016, -.0008, soft=1., off=.0050); s.pucker(q, m, .0008, seed=sd, wave=.012, reach=.012); S(q, -.0030) if g == "R" else None; S(q, .0030)
        for c in (21.999, 22.001): q = L((c, 5.2), (c, 24)); s.stroke(q, m, .0090, .0008, soft=.35); s.stroke(q, m, .0014, -.0008, soft=1., off=.0045 if c < 22 else -.0045); S(q, -.0024 if c < 22 else .0024); s.pucker(q, m, .0008, seed=sd + 1, wave=.012)
        for c, k in ((20, 2), (0, 3)): q = L((c, 1), (c, 5)); s.stroke(q, m, .0090, .0009, soft=.4); S(q, .0028); S(q, -.0028); s.pucker(q, m, .0008, seed=sd + k)
        q = L((3.6, 1.0), (4.6, 2.15), (7.0, 2.75), (9.8, 2.85)); s.stroke(q, m, .0040, -.0026, soft=1.); s.stroke(q, m, .0100, .0014, soft=.5, off=.0055, mask="ridge2"); [S(q, o) for o in (.0030, .0085)]; s.pucker(q, m, .0009, seed=sd + 5, wave=.014, reach=.016)
        if g == "R": Q = dense(s.shape(T, g, 6.9, 1.95, [(-.036, -.030), (.036, -.030), (.036, .040), (-.036, .040)])); patch(s, Q, m, .0010, rows=(), seed=sd + 6, mask="ridge2"); S(inset(Q, .003 / m), closed=True)
        q = L((20, 2.7), (15, 2.25), (10, 1.75)); s.stroke(q, m, .0090, .0009, soft=.4); S(q, .0028); S(q, -.0028); s.pucker(q, m, .0007, seed=sd + 7)
        Q = dense(s.shape(T, g, 15.2, 3.95, [(-.072, -.070), (.072, -.070), (.068, .052), (0, .086), (-.068, .052)])); flat(s, Q, m); s.panel(Q, m, .0020, edge=.0016, puff=.0016, big=True, cover=True); patch(s, Q, m, .0012, rows=(), seed=sd + 8, puck=1.4, mask="ridge2"); S(inset(Q, .0030 / m), closed=True); S(inset(Q, .0085 / m), closed=True); q = np.array(s.shape(T, g, 15.2, 3.95, [(-.066, -.055), (.066, -.055)])); S(q)
        for x in (-.066, .066): s.panel(np.array(s.shape(T, g, 15.2, 3.95, shift(oval(.0075, .0075), x, -.063))), m, .0014, edge=.0014, mask="metal")
        # hem: folded twice, twisted like a rope
        q = L((0, 23.58), (21.99, 23.58)); s.stitch(q, m, mask="thread2", pitch=.0042, length=.0030, width=.0013, height=.0005); s.stroke(q, m, .0040, -.0009, soft=1.); q2 = L((22.01, 23.58), (24, 23.58)); s.stitch(q2, m, mask="thread2", pitch=.0042, length=.0030, width=.0013, height=.0005); s.stroke(q2, m, .0040, -.0009, soft=1.)
        for a, b in ((0, 21.99), (22.01, 24)): q = L((a, 23.85), (b, 23.85)); s.pucker(q, m, .0016, wave=.0095, reach=.010, seed=sd + 9); s.stroke(q, m, .0100, .0008, soft=.8, mask="ridge2")
        # rubbed knee and creases that never go away
        s.panel(dense(s.shape(T, g, 4.2, 12.0, oval(.150, .215))), m, 0, edge=.050, mask="worn", val=.85); s.panel(dense(s.shape(T, g, 4.6, 7.6, oval(.135, .270))), m, 0, edge=.060, mask="worn", val=.62); s.panel(dense(s.shape(T, g, 15.4, 5.2, oval(.150, .120))), m, 0, edge=.045, mask="worn", val=.55); r = np.random.RandomState(sd)
        for k in range(7): a = 4.25 + .52 * k + r.uniform(-.1, .1); q = L((1.0 + r.uniform(0, 1), a + .25), (4.2, a - .12 + r.uniform(-.1, .1)), (7.6 + r.uniform(-1, 1), a - .70)); s.stroke(q, m, r.uniform(.013, .022), .0001, soft=1., taper=.8, mask="worn", val=r.uniform(.30, .60))
        for k in range(6): a = 11.2 + .42 * k; q = L((19.5 + r.uniform(-.6, .6), a), (16, a + r.uniform(-.2, .2)), (12.4 + r.uniform(-1, 1), a + .2)); s.stroke(q, m, r.uniform(.012, .020), .0001, soft=1., taper=.8, mask="worn", val=r.uniform(.25, .50))
        if g == "L":                                                                                            # torn knee: the white weft threads still hold
            c = np.array([4.0, 12.35]); H = dense(s.shape(T, g, *c, [(-.043, -.010), (-.020, -.017), (.012, -.015), (.040, -.007), (.046, .006), (.018, .016), (-.016, .017), (-.040, .008)])); s.panel(H, m, -.0016, edge=.0030, mask="fray", cover=False)
            for k in range(34): y = r.uniform(-.0155, .0155); x0, x1 = -.044 + r.uniform(0, .02), .046 - r.uniform(0, .02); w = r.uniform(-.0022, .0022); s.stroke(np.array(s.shape(T, g, *c, [(x0, y), ((x0 + x1) / 2, y + w), (x1, y + r.uniform(-.001, .001))])), m, r.uniform(.0008, .0014), .0011, soft=1., mask="white", val=r.uniform(.7, 1))
            for k in range(60): x = r.uniform(-.046, .048); e = 1 if k % 2 else -1; y = e * (.013 + .003 * np.cos(x * 40)); s.stroke(np.array(s.shape(T, g, *c, [(x, y), (x + r.uniform(-.002, .002), y - e * r.uniform(.003, .008))])), m, .0008, .0006, soft=1., mask="white", val=.8)
    m = s.parts[T]["m"]; q = s.line(T, "L", [(1.7, 1.02), (1.7, 3.2), (1.3, 4.0), (0, 4.7)]); s.stitch(q, m, mask="thread2"); s.stitch(q, m, off=.0055, mask="thread2"); s.stroke(q, m, .0050, .0006, soft=1.)


# ================================================================ puffer jacket
def puffer(s):
    T = "puffer"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n); C = lambda *p, n=8: s.line(T, "C", p, n); r = np.random.RandomState(2)
    def quilt(q, sd): s.stroke(q, m, .0036, -.0019, soft=1.); s.stitch(q, m, pitch=.0031, length=.0021, width=.0010, height=.0003); s.pucker(q, m, .00130, wave=.0105, reach=.0150, seed=sd); s.pucker(q, m, .00060, wave=.0050, reach=.0060, seed=sd + 50)
    for k in range(2, 9): quilt(F((-10, k), (-.45, k)), k); quilt(F((.45, k), (10, k)), k + 20); quilt(K((10, k), (30, k)), k + 40)
    for a, b in ((-7, -.45), (.45, 7)): quilt(F((a, 9), (b, 9)), int(a) + 70)
    quilt(K((13, 9), (27, 9)), 75); [quilt(F((a, k), (b, k)), k * 3 + int(a)) for k in (10, 11) for a, b in ((-10, -.45), (.45, 10))]; [quilt(K((10, k), (30, k)), k * 3) for k in (10, 11)]
    for a, b in ((.45, 19.99), (20.01, 39.55)): [quilt(C((a, k), (b, k)), k + int(a)) for k in (12.05, 13)]
    for c, sd in ((10, 1), (30, 2)):
        for ln in (F, K): s.seam(ln((c, 1.6), (c, 8)), m, "plain", seed=sd); s.seam(ln((c, 10), (c, 12)), m, "plain", seed=sd + 4)
        i, o = (7, 13) if c == 10 else (33, 27); [(s.stroke(q, m, .0034, -.0018, soft=1.), s.stitch(q, m, off=.0032), s.pucker(q, m, .0014, wave=.011, reach=.016, seed=sd + 8)) for q in (F((c, 8), (i, 8), (i, 10), (c, 10)), K((c, 8), (o, 8), (o, 10), (c, 10)))]
    for g, sd in (("SR", 80), ("SL", 110)):
        L = lambda *p, n=8: s.line(T, g, p, n); [quilt(L((a, k), (b, k)), sd + k + int(a)) for k in range(1, 9) for a, b in ((0, 10.99), (11.01, 16))]; [s.pucker(L((a, .04), (b, .04)), m, .0014, wave=.011, reach=.016, seed=sd + int(a)) for a, b in ((0, 10.99), (11.01, 16))]
        for c in (10.999, 11.001): s.seam(L((c, .1), (c, 9)), m, "plain", seed=sd + 20)
        for a, b in ((0, 10.99), (11.01, 16)): q = L((a, 9.55), (b, 9.55)); s.stroke(q, m, .0180, .0012, soft=.3, mask="bind"); [s.stitch(q, m, off=o) for o in (-.0065, .0065)]
        [s.stroke(L((c, 9.2), (c, 9.95), n=3), m, .0022, .0007, soft=1.) for c in np.arange(.1, 16, .22)]
    for ln, lo in ((F, -10), (K, 10)): q = ln((lo, 1.42), (lo + 20, 1.42)); s.stroke(q, m, .0030, -.0012, soft=1.); s.stitch(q, m, off=.0028); s.pucker(q, m, .0012, seed=33 + lo, wave=.012, reach=.018)
    def zipper(q, w=.0085, teeth=True, tape=.030):
        s.stroke(q, m, tape, .0016, soft=.12, mask="tape"); [s.stitch(q, m, off=o) for o in (-tape / 2 + .0035, tape / 2 - .0035)]; s.stroke(q, m, tape + .010, -.0006, soft=1.); s.stroke(q, m, w, .0022, soft=.35, mask="plastic"); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = int(L[-1] * m / .0026)
        for i in range(n): x = (i + .5) / n * L[-1]; j = min(np.searchsorted(L, x), len(q) - 1); t = q[j] - q[max(j - 1, 0)]; t /= np.linalg.norm(t) + 1e-9; c = np.array([np.interp(x, L, q[:, k]) for k in (0, 1)]); e = np.array((-t[1], t[0])) * w * .45 / m; s.stroke(np.array([c - e, c + e]), m, .0010, -.0016, soft=1.)
        s.stroke(q, m, .0010, -.0012, soft=1.)
    zipper(F((.001, 1.0), (.001, 12.0))); [zipper(C((c, 12.0), (c, 15.4))) for c in (.001, 39.999)]; z = lambda pts, h, k, **kw: s.panel(dense(s.shape(T, "F", .001, 11.35, pts)), m, h, edge=.0012, mask=k, **kw); z(rect(.013, .017, .003), .0040, "metal"); z(shift(rect(.0065, .030, .003), 0, -.022), .0026, "metal"); z(shift(rect(.0030, .012, .001), 0, -.030), -.0016, "hole")


# ================================================================ bandana
def bandana(s):
    T = "bandana"; m = s.parts[T]["m"]; L = lambda *p, n=8: s.line(T, "N", p, n)
    for a, b in ((-15.99, 15.99),):
        for r_, o in ((1.18, .0), (7.86, 0.)): q = L((a, r_), (b, r_)); s.stroke(q, m, .0060, .0005, soft=.5); s.stitch(q, m, off=o, pitch=.0032, length=.0022, width=.0009, height=.0003); s.pucker(q, m, .0005, seed=int(r_ * 7), wave=.010, reach=.009)
        for r_ in (7.30, 1.62): s.stroke(L((a, r_), (b, r_)), m, .0230, 0., soft=.1, mask="plainband"); [s.stroke(L((a, r_ + o), (b, r_ + o)), m, w_, 0., soft=.3, mask="print") for o, w_ in ((-.22, .0022), (.10, .0044))]


# ================================================================ sneaker
EYES = [4.70, 5.40, 6.15, 7.0, 8.0, 9.2, 10.6, 12.2]                                                # rows of eyelets, the first ones stay visible in front of the trouser leg
def boot(s):
    T = "boot"; m = s.parts[T]["m"]; L = lambda *p, n=10: s.line(T, None, p, n, .008); X = lambda *a, **k: np.array(s.shape(T, None, *a, **k)); r = np.random.RandomState(5)
    # tongue, deeper than the two eyelet strips
    a, b = L(*[(-1.05, q) for q in np.linspace(4.25, 14.6, 14)]), L(*[(1.05, q) for q in np.linspace(4.25, 14.6, 14)]); G = np.concatenate([a, b[::-1]]); s.panel(G, m, -.0034, edge=.0030, big=True, mask="mesh"); s.panel(G, m, .0022, edge=.0070, puff=.0018, puff_r=.006)
    # toe box: soft panel with vent holes, rubber bumper around it
    P_ = dense(np.concatenate([L((-3.2, 2.1), (-3.0, 3.1), (-1.5, 3.75)), L((1.5, 3.75), (3.0, 3.1), (3.2, 2.1), (0, 1.55))])); s.panel(P_, m, -.0012, edge=.0016, mask="toe"); s.stroke(P_, m, .0014, -.0008, soft=1., closed=True); s.stitch(offset(P_, .0032 / m), m, closed=True)
    for j, q in enumerate(np.arange(2.15, 3.4, .33)):
        for c in np.arange(-1.7, 1.71, .425): s.panel(X(c + (j % 2) * .21, q, oval(.0030, .0030, 12)), m, -.0014, edge=.0006, mask="hole", val=.75)
    B_ = dense(np.concatenate([L(*[(c, 1.05 + .9 * (abs(c) / 7) ** 1.5) for c in np.linspace(-7.6, 7.6, 40)]), L(*[(c, -.05 + .3 * (abs(c) / 7) ** 1.5) for c in np.linspace(7.6, -7.6, 40)])])); s.panel(B_, m, .0022, edge=.0016, mask="rubber", cover=True)
    for sg in (1, -1):
        P_ = dense(np.concatenate([L(*[(1.05 * sg, q) for q in np.linspace(4.2, 13.2, 14)]), L(*[(2.75 * sg, q) for q in np.linspace(13.2, 5.2, 12)] + [(2.1 * sg, 4.2)])])); s.panel(P_, m, .0018, edge=.0012, mask="leather", cover=True); s.stroke(P_, m, .0014, -.0007, soft=1., closed=True); [s.stitch(inset(P_, q / m), m, closed=True) for q in (.0026, .0056)]
        # wave panel on the side, its own shade
        P_ = dense(np.concatenate([L((2.9 * sg, 9.9), (4.6 * sg, 9.2), (6.4 * sg, 9.7), (8.7 * sg, 11.6)), L((8.8 * sg, 10.2), (6.6 * sg, 8.3), (4.9 * sg, 7.7), (3.0 * sg, 7.6))])); s.panel(P_, m, .0014, edge=.0010, mask="tone2"); s.stroke(P_, m, .0014, -.0006, soft=1., closed=True); s.stitch(inset(P_, .0026 / m), m, closed=True)
        q = L((2.2 * sg, 4.3), (4.0 * sg, 5.2), (6.8 * sg, 6.7)); s.stroke(q, m, .0060, .0010, soft=.5, off=.0030 * sg); s.stroke(q, m, .0014, -.0008, soft=1.); s.stitch(q, m, off=.0032 * sg); q = L((7.4 * sg, 8.8), (8.3 * sg, 11.0), (9.99 * sg, 12.0)); s.stroke(q, m, .0060, .0011, soft=.5, off=-.0030 * sg); s.stroke(q, m, .0014, -.0008, soft=1.); [s.stitch(q, m, off=-o * sg) for o in (.0030, .0058)]
        P_ = dense(np.concatenate([L((2.9 * sg, 12.35), (9.9 * sg, 12.35)), L((9.9 * sg, 13.4), (2.9 * sg, 13.4))])); s.panel(P_, m, .0010, edge=.0014, puff=.0034, puff_r=.008, big=True, mask="mesh", val=.7); s.stroke(P_, m, .0016, -.0009, soft=1., closed=True)
        for k in range(8): q0 = 3.5 + 1.5 * k / 8; c0 = 2.6 * sg; q = L(*[(c0 + t * 1.6 * sg, q0 + .5 * t + .05 * np.sin(t * 5 + k)) for t in np.linspace(-1, 1, 10)]); s.stroke(q, m, r.uniform(.003, .005), -r.uniform(.0004, .0008), soft=1., taper=.9)
    for c0, c1 in ((9.2, 9.999), (10.001, 10.8)): P_ = dense(np.concatenate([L((c0, 12.2), (c0, 14)), L((c1, 14), (c1, 12.2))])); s.panel(P_, m, .0014, edge=.0010, mask="leather")
    for i, q in enumerate(EYES):
        for sg in (1, -1): s.panel(X(1.72 * sg, q, oval(.0062, .0062, 16)), m, -.0012, edge=.0012, mask="hole")
    def lace(q, h): s.stroke(q, m, .0072, h, soft=.7, mask="lace"); [s.stitch(q, m, off=o, pitch=.0024, length=.0013, width=.0016, height=.0003, dip=0, mask="lace_tw") for o in (-.0018, .0018)]
    for i, q in enumerate(EYES[:-1]): n_ = EYES[i + 1]; lace(L((-1.72, q), (-.2, (q + n_) / 2 - .06), (1.72, n_)), .0026); lace(L((1.72, q), (.2, (q + n_) / 2 - .06), (-1.72, n_)), .0036)
    lace(L((-1.72, EYES[0]), (0, EYES[0] - .1), (1.72, EYES[0])), .0026)


def sole(s):
    T = "sole"; m = s.parts[T]["m"]; L = lambda *p, n=8: s.line(T, "wall", p, n); full = lambda q: L((0.001, q), (21.999, q)); s.stitch(full(.55), m, pitch=.0062, length=.0044, width=.0016, height=.0005, mask="stitch"); s.stroke(full(1.62), m, .0016, -.0010, soft=.8, mask="groove"); s.panel(dense(np.concatenate([full(1.76), full(2.98)[::-1]])), m, .0008, edge=.0008, mask="gum")      # light foam above, a thin gum outsole below
    for c in np.arange(.1, 22, .22): s.stroke(L((c, 1.98), (c, 2.75)), m, .0016, -.0009, soft=.8)
    p = s.parts[T]; q = np.flatnonzero(p["d"]["qtag"] == "tread"); u = p["uv"][q].reshape(-1, 2); s.panel(cv2.convexHull(u.astype(np.float32))[:, 0].astype(float), m, 0., edge=.0008, mask="gum"); c = u.mean(0); w = np.linalg.svd(u - c, full_matrices=False)[2]; ax, ay = w[0], w[1]; ln = np.ptp((u - c) @ ax)
    for k in np.arange(-.48, .48, .030): o = c + ax * k * ln; r = .050 / m; z = np.array([o + ay * r * t + ax * (.0035 / m) * (1 if i % 2 else -1) for i, t in enumerate(np.linspace(-1, 1, 11))]); s.stroke(z, m, .0030, -.0020, soft=.5, mask="lug")


# ================================================================ beanie
def beanie(s):
    T = "beanie"; m = s.parts[T]["m"]; per = 4
    def rib(g, c, r0, r1, seg):
        for a, b in zip(np.linspace(r0, r1, seg + 1)[:-1], np.linspace(r0, r1, seg + 1)[1:]):
            q = s.line(T, g, [(c, a), (c, b)], 4); w = np.linalg.norm(s.at(T, g, c + .2, (a + b) / 2) - s.at(T, g, c - .2, (a + b) / 2)) * m / .4 / per; s.stroke(q, m, w * .92, min(.0019, w * .42), soft=1., mask="rib"); [s.stitch(q, m, off=o * w, pitch=.0044, length=.0040, width=w * .42, height=.0006, dip=0, mask="knit") for o in (-.20, .20)]
    for c in np.arange(-16 + .125, 16, 1. / per): rib("brim", c, .05, 3., 2); rib("fold", c, 3., 4., 1); rib("knit", c, 4., 10., 7)
    q = s.line(T, "fold", [(-15.99, 3.45), (15.99, 3.45)], 6); s.stroke(q, m, .0060, -.0022, soft=1.); Q = dense(s.shape(T, "brim", -3.2, 1.9, rect(.030, .017, .001))); s.panel(Q, m, .0014, edge=.0010, mask="label", cover=True); s.stitch(inset(Q, .0020 / m), m, closed=True, pitch=.0028, length=.0018)


# ================================================================ paper bag
def _logo():
    from PIL import Image
    im = np.asarray(Image.open(f"{ROOT}/art/out/tex/ui/logo_store.png").convert("RGBA"), np.float32) / 255; im[..., :3] = np.where(im[..., :3] <= .04045, im[..., :3] / 12.92, ((im[..., :3] + .055) / 1.055) ** 2.4); return im


def _words(lines, w=1600, h=900, font="/usr/share/fonts/liberation/LiberationSans-Bold.ttf"):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for t, size, y in lines: f = ImageFont.truetype(font, size); b = f.getbbox(t); d.text(((w - b[2] + b[0]) / 2 - b[0], y), t, 255, font=f)
    a = np.asarray(im, np.float32) / 255; return np.stack([a * 0, a * 0, a * 0, a], -1)


HOLES = [np.array([(-.019, -.006), (-.010, -.0145), (.006, -.0150), (.0175, -.0085), (.0195, .003), (.009, .0125), (-.007, .0135), (-.0185, .006)]), np.array([(-.0185, -.009), (-.004, -.0150), (.0115, -.0130), (.0200, -.0025), (.0140, .0105), (.000, .0140), (-.0135, .0110), (-.0200, .001)])]
def bag(s):
    T = "bag"; m = s.parts[T]["m"]; r = np.random.RandomState(3)
    for g, c0, c1, hv in (("front", -4, 4, 0), ("right", 4, 10, 1), ("back", 10, 18, 0), ("left", 18, 24, 1)):
        L = lambda *p, n=6: s.line(T, g, p, n); [s.stroke(L((c, .05), (c, 10)), m, .0026, .0006, soft=1., mask="crease") for c in (c0, c1)]; s.stroke(L((c0, .02), (c1, .02)), m, .0026, .0006, soft=1., mask="crease")
        if hv: s.stroke(L(((c0 + c1) / 2, 0), ((c0 + c1) / 2, 10)), m, .0024, -.0007, soft=1., mask="crease"); [s.stroke(L((c, 0), ((c0 + c1) / 2, 3.0)), m, .0020, -.0005, soft=1., mask="crease") for c in (c0, c1)]
        s.stroke(L((c0, 2.55), (c1, 2.55)), m, .0024, -.0005, soft=1., mask="crease")
        for k in range(16): a, b = (r.uniform(c0, c1), r.uniform(0, 10)), (r.uniform(-2.2, 2.2), r.uniform(-1.6, 1.6)); e = (np.clip(a[0] + b[0], c0, c1), np.clip(a[1] + b[1], 0, 10)); s.stroke(L(a, e), m, r.uniform(.0014, .0024), r.choice((-1, 1)) * r.uniform(.0002, .0005), soft=1., taper=.6, mask="crease", val=r.uniform(.3, .9))
        s.stroke(L((c0, 9.0), (c1, 9.0)), m, .0016, -.0007, soft=1.); s.stroke(L((c0, 9.5), (c1, 9.5)), m, .030, .0005, soft=.1)                                   # opening folded over
    s.stroke(s.line(T, "back", [(15.2, 0), (15.2, 10)], 6), m, .0015, -.0010, soft=1.); lg = _logo(); picture(s, T, "front", .0, 7.15, lg[::-1], .212, turn=np.pi, mask="ink"); picture(s, T, "back", 14., 4.6, _words([("70% OFF", 380, 60), ("DOORBUSTER NIGHT", 150, 470), ("DOORS OPEN 5 AM", 118, 660)])[::-1], .225, turn=np.pi, mask="ink", color=(.012, .125, .085))
    for sg, H in ((1, HOLES[0]), (-1, HOLES[1])):
        Q = dense(s.shape(T, "front", .95 * sg, 4.72, H * (1.02, 1.04)), 2.); n = len(Q); jag = np.interp(np.arange(n), np.linspace(0, n, 40), r.uniform(-.0011, .0011, 40)) / m; Q = offset(Q, 0) + (Q - Q.mean(0)) / np.linalg.norm(Q - Q.mean(0), axis=1, keepdims=True) * jag[:, None]; s.panel(offset(Q, .0022 / m), m, .0004, edge=.0024, mask="rim"); s.panel(Q, m, 0, edge=.0003, mask="cut")
        for k in range(5): i = r.randint(n); d = (Q[i] - Q.mean(0)); d /= np.linalg.norm(d); s.stroke(np.array([Q[i], Q[i] + d * r.uniform(.006, .018) / m + r.normal(size=2) * .003 / m]), m, .0012, -.0006, soft=1., taper=.4, mask="crease")


# ================================================================ half mask
def halfmask(s):
    T = "halfmask"; m = s.parts[T]["m"]; L = lambda *p, n=8: s.line(T, "mask", p, n); e = 8.35; q = np.concatenate([L((-e, .85), (e, .85)), L((e, .85), (e, 7.15)), L((e, 7.15), (-e, 7.15)), L((-e, 7.15), (-e, .85))]); s.stroke(q, m, .0075, .0010, soft=.35, closed=True, mask="bind"); s.stitch(q, m, closed=True); s.pucker(q, m, .0004, seed=3, closed=True)
    q = L((.001, .9), (.001, 7.1)); s.stroke(q, m, .0070, .0007, soft=.4); [s.stitch(q, m, off=o, pitch=.0030, length=.0022) for o in (-.0022, .0022)]
    for sg in (1, -1):
        q = L((1.6 * sg, 1.0), (3.6 * sg, 3.2), (6.0 * sg, 4.2), (8.2 * sg, 4.0)); s.stroke(q, m, .0060, .0006, soft=.4); s.stitch(q, m, off=.0018); s.stitch(q, m, off=-.0018)
        for j, y in enumerate((4.55, 5.20, 5.85)): [s.panel(np.array(s.shape(T, "mask", sg * (.95 + .78 * i + .39 * (j % 2)), y, oval(.0046, .0046, 16))), m, -.0026, edge=.0010, mask="hole") for i in range(3 - (j == 2))]
        s.panel(np.array(s.shape(T, "mask", .62 * sg, 3.15, oval(.0036, .0120, 18, 3.))), m, -.0024, edge=.0010, mask="hole")


# ================================================================ small structure of the materials
def _z(s): return np.zeros((s.N, s.N), np.float32)
def _is(c):
    if "is" not in c: s = c["s"]; c["is"] = {n: s.fill((s.part == k).astype(np.float32)) > .5 for k, n in enumerate(s.names)}
    return c["is"]


def relief_street(c):
    s, N = c["s"], c["N"]; M = lambda k: s.mask.get(k, _z(s)); is_ = _is(c); m = s.parts["hoodie"]["m"]; fl = is_["hoodie"] | is_["hood_up"] | is_["hood_down"]; hard = 1 - clip01(M("metal") + M("rib") * .7)
    pill = clip01(noise2(N, 5.5, 31) * 1.8 - 2.2) * clip01(.4 + noise2(N, 90, 32)); r = fl * hard * (.00012 * noise2(N, .012 / m, 1) + .00007 * noise2(N, .0040 / m, 2) + .00006 * noise2(N, 2.4, 3) + .00014 * pill); j = is_["jeans"]; r += j * (.00012 * noise2(N, .012 / m, 4) + .00006 * noise2(N, 3., 5)); c["pill"] = pill; return r


def bead(c):
    """Rain drops standing on what faces upward."""
    s, N = c["s"], c["N"]; z = c["pos"][..., 2]; up = s.sample(lambda n: c["NX"](n)[:, 2:3].astype(np.float32))[..., 0]; w = clip01((z - 1.22) / .16) * clip01((up - .05) / .35); return clip01((noise2(N, 5.0, 71) - 1.55 + .55 * w + .25 * noise2(N, 60, 72)) * 4) * (w > .05)


def relief_layers(c):
    s, N = c["s"], c["N"]; M = lambda k: s.mask.get(k, _z(s)); is_ = _is(c); mp, mb, mg = s.parts["puffer"]["m"], s.parts["boot"]["m"], s.parts["bag"]["m"]; hard = 1 - clip01(M("metal") + M("plastic")); r = _z(s)
    for sc, a, sd in ((.030, .00030, 1), (.014, .00022, 2), (.0065, .00012, 3)): n = noise2(N, sc / mp, sd); r += is_["puffer"] * hard * a * (1 - np.abs(n) * 1.7).clip(-1, 1) * (.5 + .5 * noise2(N, sc * 1.6 / mp, sd + 30))
    c["bead"] = bead(c) * is_["puffer"] * hard; r += .00055 * c["bead"] ** .5
    r += is_["bandana"] * (.00012 * noise2(N, .010 / mp, 7) + .00003 * noise2(N, 2.2, 8)); lea = is_["boot"] * (1 - M("mesh")) * (1 - M("lace")) * (1 - M("rubber")); r += lea * (.00012 * noise2(N, .0050 / mb, 9, 2) + .00006 * noise2(N, .0015 / mb, 10)); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); r += M("mesh") * is_["boot"] * .00022 * np.minimum(np.sin((xx + yy) * mb / .0022 * 6.283) * np.sin((xx - yy) * mb / .0022 * 6.283), .25); r += is_["sole"] * .00006 * noise2(N, 4., 11)
    for sc, a, sd in ((.020, .00028, 12), (.008, .00014, 13)): n = noise2(N, sc / mg, sd); r += is_["bag"] * a * (1 - np.abs(n) * 1.8).clip(-1, 1)
    r += is_["beanie"] * (.00016 * noise2(N, 2.6, 14) + .00020 * noise2(N, .012 / mp, 15)); r += is_["halfmask"] * (.00004 * noise2(N, 2.2, 16) + .00010 * noise2(N, .012 / mp, 17)); return r


# ================================================================ colors
class Paint:
    def __init__(p, c, C):
        p.c, p.s, p.N, p.pos = c, c["s"], c["N"], c["pos"]; N = p.N; p.is_ = _is(c); p.M = lambda k: p.s.mask.get(k, _z(p.s)); p.n1, p.n2, p.n3, p.n4 = C.spots(p.s, 1, .16), C.spots(p.s, 2, .05), noise2(N, 5, 5, 3), C.spots(p.s, 7, .018); p.fine = noise2(N, 2., 6); p.v = np.full((N, N), .7, np.float32); p.tone = np.ones((N, N, 3), np.float32); p.al, p.ro, p.me = np.ones((N, N), np.float32), np.full((N, N), .93, np.float32), np.zeros((N, N), np.float32); p.rid, p.pit = c["ridge"], c["pit"]; p.fold, p.val = clip01(c["curv"] / 160.), clip01(-c["curv"] / 190.); p.col = None
    def put(p, w, col, ro, me=0., al=0.):
        col = np.asarray(col, np.float32); g = col * (1 + .06 * p.n3 + .05 * p.fine + .35 * p.rid - .30 * p.pit)[..., None] if col.ndim == 1 else col; w3 = w[..., None]; p.col = p.col * (1 - w3) + g * w3; p.ro = p.ro * (1 - w) + ro * w; p.me = p.me * (1 - w) + me * w; p.al = p.al * (1 - w) + al * w
    def dirt(p, d, col=(.36, .30, .23), k=.5): d = clip01(d); w = (k * d)[..., None]; p.col = p.col * (1 - w) + np.array(col, np.float32) * w * (.35 + .65 * np.minimum(1, p.col.mean(-1, keepdims=True) / .5)); p.ro = p.ro + .10 * d * (1 - p.ro)
    def done(p, ao=None): return p.col.clip(0, 1), p.al.clip(0, 1), p.ro.clip(.04, 1), p.me.clip(0, 1), p.c["ao"] if ao is None else ao


def color_street(c, C):
    p = Paint(c, C); s, N, M, z, y, x = p.s, p.N, p.M, p.pos[..., 2], p.pos[..., 1], np.abs(p.pos[..., 0]); is_ = p.is_; fl = is_["hoodie"] | is_["hood_up"] | is_["hood_down"]; j = is_["jeans"]
    heather = clip01(noise2(N, 2.6, 41) * 1.5 - .9) - clip01(-noise2(N, 2.6, 42) * 1.5 - 1.1); lint = clip01(noise2(N, 3.0, 43) * 2.2 - 3.9)
    v = .72 * (1 + .035 * p.n1 + .035 * p.n2 + .04 * p.n3 + .05 * p.fine + .07 * heather) * (1 + .10 * p.fold + .10 * p.rid) * (1 - .15 * p.val - .16 * p.pit) + .06 * c["pill"] + .12 * lint
    w = clip01(M("worn") * (.70 + .45 * p.n2 + .30 * p.n3) + .75 * p.fold * clip01(.55 + .6 * p.n4) + .55 * p.rid * clip01(.5 + .5 * p.n2) * (1 + M("ridge2")) + .30 * M("ridge2") * clip01(.3 + p.n4)); slub = noise2(N, 3., 44, 1, ax=.35, ay=9.)
    vj = .50 * (1 + .05 * p.n1 + .04 * p.n2 + .06 * p.n3 + .05 * p.fine + .06 * slub) * (1 - .30 * p.val - .30 * p.pit) * (1 + .75 * w); p.v = np.where(j, vj, v); p.al = np.where(j, 1 - .52 * w ** 1.2, 1.); p.ro = np.where(j, .93 - .03 * w, .95); p.col = np.stack([p.v] * 3, -1)
    p.put(M("fray") * j, (.10, .10, .11), .95, al=.4); p.put(M("white") * j, (.66, .65, .61), .95); p.put(M("thread2") * .92, (.50, .30, .11), .75); st = M("stitch") * .7; p.col = p.col * (1 - st[..., None]) + (.80 * (1 + .1 * p.fine) * st)[..., None]; p.put(M("metal"), (.30, .27, .22), .36, .95); p.put(M("hole"), (.02, .02, .02), .95)
    cuff = clip01((x - .485) / .05) * is_["hoodie"]; elbow = np.exp(-(((x - .40) / .05) ** 2 + ((z - 1.23) / .06) ** 2)) * (y < -.03) * is_["hoodie"]; blot = clip01(.45 + .8 * p.n2 + .5 * p.n3); hem = clip01((.22 - z) / .16) * j; d = .55 * cuff * blot + .35 * elbow * blot + .30 * M("edge_worn") * blot + .85 * hem * clip01(.45 + .7 * p.n2 + .5 * p.n3) + .16 * clip01(p.n1 - .35) + .25 * clip01(p.n4 * 1.5 - 1.6)
    p.dirt(d); up = s.sample(lambda n: C.BB.data(n)["NX"][:, 2:3].astype(np.float32))[..., 0]; b1 = C.spots(s, 21, .06); edge = noise2(N, 14, 45, 2); wet = fl * clip01((z - 1.335 - .030 * b1 - .008 * edge) / .055) * clip01((up + .02 + .10 * b1 + .05 * edge) / .30); wet = np.maximum(wet, .8 * j * clip01((.17 - z + .05 * b1 + .012 * edge) / .05)); c["damp"] = wet
    p.col = p.col * (1 - .40 * wet[..., None]); p.ro = p.ro - (.26 * fl + .20 * j) * wet; return p.done()


def color_layers(c, C):
    p = Paint(c, C); s, N, M, pos = p.s, p.N, p.M, p.pos; x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; is_ = p.is_; v = np.full((N, N), .7, np.float32); ro = np.full((N, N), .93, np.float32); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); tau = 6.28318
    b = is_["puffer"]; v = np.where(b, .68 * (1 + .03 * p.n1 + .03 * p.n2 + .025 * p.n3 + .02 * p.fine) * (1 + .05 * p.fold + .05 * p.rid) * (1 - .12 * p.val - .16 * p.pit), v); ro = np.where(b, .50 + .05 * p.n2 + .04 * p.n3 + .10 * p.pit, ro); bd = c.get("bead", 0 * ro); v = v * (1 - .22 * bd); ro = ro * (1 - bd) + .10 * bd
    b = is_["bandana"]; v = np.where(b, .66 * (1 + .05 * p.n2 + .05 * p.n3 + .05 * p.fine) * (1 + .08 * p.fold) * (1 - .14 * p.val - .15 * p.pit), v)
    b = is_["boot"]; crease = p.pit * (1 - M("mesh")); v = np.where(b, .68 * (1 + .05 * p.n2 + .05 * p.n3 + .03 * p.fine) * (1 + .10 * p.rid) * (1 - .34 * crease), v); ro = np.where(b, .60 + .06 * p.n3 + .10 * p.n4 * .5, ro); w = M("mesh") * b; v = v * (1 - .25 * w); ro = ro * (1 - w) + .92 * w
    b = is_["beanie"]; fuzz = clip01(noise2(N, 3.2, 51) * 2. - 2.6); v = np.where(b, .66 * (1 + .05 * p.n2 + .06 * p.n3 + .06 * p.fine) * (.70 + .42 * M("rib")) * (1 + .12 * M("knit")) * (1 - .25 * p.pit) + .10 * fuzz, v); ro = np.where(b, .96, ro)
    b = is_["halfmask"]; v = np.where(b, .62 * (1 + .04 * p.n2 + .05 * p.n3 + .03 * p.fine) * (1 + .12 * p.rid) * (1 - .2 * p.pit), v); ro = np.where(b, .82, ro); p.col = np.stack([v] * 3, -1); p.ro = ro
    p.put(M("tape") * .9, (.085, .085, .088), .85); p.put(M("bind") * is_["puffer"], (.09, .09, .095), .88); p.put(M("bind") * is_["halfmask"], (.05, .05, .052), .80); st = M("stitch") * .65; p.col = p.col * (1 - st[..., None]) + (.62 * (1 + .1 * p.fine) * st)[..., None]; p.put(M("plastic"), (.045, .045, .048), .38); p.put(M("tone2"), (.16, .165, .175), .55); p.put(M("rubber"), (.50, .48, .43), .62); p.put(M("lace"), np.stack([.62 * (1 + .35 * M("lace_tw") - .2 * p.pit)] * 3, -1) * np.array((1, .98, .94), np.float32), .88); p.put(M("metal"), (.42, .40, .37), .34, .95); p.put(M("label"), (.10, .10, .11), .85)
    # bandana print: dots, small carts wheels and a border of diamonds, own design, in the plane of the cloth
    m = s.parts["bandana"]["m"]; X, Y = xx * m, yy * m; b = is_["bandana"]; g = lambda a, st_: (a / st_ + .5) % 1 - .5; K = .040; u, w = g(X, K) * K, g(Y, K) * K; r = np.hypot(u, w); a = np.arctan2(w, u); u2, w2 = g(X + K / 2, K) * K, g(Y + K / 2, K) * K; r2 = np.hypot(u2, w2); a2 = np.arctan2(w2, u2); soft = lambda d: clip01(.5 + d / .0010); ring = soft(.0011 - np.abs(r - .0128)) * (np.cos(16 * a) > -.55); petal = soft(.0044 * np.abs(np.cos(2 * a)) ** 1.5 + .0004 - np.abs(r - .0056)) * (r < .0100); dot = soft(.0019 - r); dia = soft(.0060 + .0016 * np.cos(4 * a2) - r2) - soft(.0032 - r2); small = soft(.0015 - np.hypot(g(X + K / 2, K) * K, w)) + soft(.0015 - np.hypot(u, g(Y + K / 2, K) * K)); hem = clip01(M("print")); dark = clip01(soft(.0150 - r) * (1 - soft(.0136 - r)) + soft(.0078 - r2) * (1 - soft(.0062 - r2)) + dot) * (1 - clip01(M("plainband"))) * b; ink = clip01((ring + petal * (1 - dot) + dia + small) * (1 - clip01(M("plainband"))) + hem) * b * (1 - M("stitch")) * clip01(1.05 - .4 * p.rid - .30 * clip01(p.n4)); p.col = p.col * (1 - .42 * b * (1 - M("stitch")))[..., None]; p.put(dark * .8, (.10, .098, .092), .93); p.put(ink * .92 * clip01(.88 + .15 * p.n2), (1., .98, .93), .93)      # the material's tint colors everything, so the print is the brightest and the darkest there is, the cloth lies in the middle
    # sneaker soles: off white, dirty toward the ground; the paper with its print
    b = is_["sole"].astype(np.float32); g_ = clip01((.030 - z) / .030); p.put(b, np.stack([.66 * (1 + .05 * p.n2 + .04 * p.n3) * (1 - .35 * M("groove") - .3 * p.pit)] * 3, -1) * np.array((1., .965, .88), np.float32), .66 + .04 * p.n3); p.put(clip01(M("gum")) * b, (.43, .245, .105), .58); p.put(M("lug") * b, (.24, .135, .058), .8)
    b = is_["bag"].astype(np.float32); kr = np.array((.440, .285, .155), np.float32); fib = noise2(N, 4., 61, 2, ax=6., ay=.5); vb = (1 + .05 * p.n1 + .05 * p.n2 + .05 * fib + .03 * p.fine) * (1 + .10 * p.fold + .30 * M("crease") * clip01(.5 + .6 * p.n4) * (p.rid > .1) + .06 * p.rid) * (1 - .13 * p.val - .16 * p.pit); p.put(b, kr * vb[..., None], .86 + .04 * p.n3)
    if c.get("pic") is not None: pic = c["pic"]; ink = M("ink") * b * clip01(.96 - .55 * M("crease") * clip01(.4 + p.n4) - .25 * clip01(p.n3 - .4)); p.put(ink, pic * (1 + .05 * p.n3)[..., None], .70)
    p.put(M("rim") * b * (1 - M("cut")), (.62, .47, .32), .95); p.put(M("hole"), (.012, .012, .012), .95)
    boot, so = is_["boot"], is_["sole"]; blot = clip01(.40 + .7 * p.n2 + .6 * p.n3); d = (boot | so) * (clip01((.075 - z) / .070) * .75 * blot + .25 * p.pit * blot) + so * .55 * clip01((.018 - z) / .018) + is_["puffer"] * (.22 * clip01((np.abs(x) - .50) / .06) * blot + .12 * clip01(p.n1 - .5) + .18 * M("bind") * blot) + is_["bag"] * (.35 * clip01(p.n1 * 1.3 - 1.0) + .25 * clip01((1.55 - z) / .05) * blot) + is_["beanie"] * .10 * blot + is_["bandana"] * .15 * clip01(p.n4)
    p.al = np.where(so, 1 - .8 * np.maximum(M("lug"), M("gum")), p.al); p.dirt(d); p.al = np.where(is_["bag"], 1 - M("cut"), p.al); return p.done()


def tiles(C, TEX, n=512):
    """Denim twill, 24 mm square, thread 0.75 mm; the diagonal runs up to the right."""
    y, x = np.mgrid[0:n, 0:n] / n; m = .024 / n; K = 32; u, v = x * K + .08 * C.wrap_noise(n, 30, 1), y * K + .08 * C.wrap_noise(n, 30, 2); step = (np.floor(u) - np.floor(v)) % 3; warp = np.abs(np.sin(np.pi * u)) ** .8; h = np.where(step > 0, warp * .00011, np.abs(np.sin(np.pi * v)) ** .8 * .00005); h = cv2.GaussianBlur(np.tile(h, (3, 3)).astype(np.float32), (0, 0), 1.6)[n:2 * n, n:2 * n]; h += .000020 * C.wrap_noise(n, 4, 3) + .000020 * C.wrap_noise(n, 50, 4); C.tile_n(h, m).save(f"{TEX}/ga_twill_n.png"); print("tiles written")
