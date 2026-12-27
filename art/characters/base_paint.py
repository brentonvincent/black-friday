"""Black Friday - sews and paints the base person on the atlas sheets of base_sheet.py: seams, stitches, pockets, belt, laces, glove pads, skin and eyes.
draw(sheet) fills sheet.h (fine relief, m), sheet.big (padding that also moves the surface, m) and sheet.mask. color(sheet, ...) turns masks into albedo, roughness and metal."""
import numpy as np, cv2
from base_sheet import smooth, clip01, noise2

rect = lambda w, h, c=0.: [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)] if c else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
oval = lambda w, h, n=28, e=2.: [(w / 2 * np.sign(np.cos(a)) * abs(np.cos(a)) ** (2 / e), h / 2 * np.sign(np.sin(a)) * abs(np.sin(a)) ** (2 / e)) for a in np.arange(n) / n * 2 * np.pi]
shift = lambda pts, x, y: [(a + x, b + y) for a, b in pts]


def dense(P, step=6.):
    """More points along a closed outline (texels), so that long edges follow noise and stay smooth."""
    out = []
    for a, b in zip(P, np.roll(P, -1, 0)): k = max(1, int(np.hypot(*(b - a)) / step)); out += [a + (b - a) * i / k for i in range(k)]
    return np.array(out)


def patch(s, P, m, thick=.0014, edge=.0012, puff=0., rows=(.0035, .0095), seed=1, mask=None, val=1., puck=1., big=False):
    """Piece of cloth sewn on: thickness, stitch rows inside the edge, gathers along it."""
    s.panel(P, m, thick, edge=edge, puff=puff, mask=mask, val=val, big=big, cover=True); s.stroke(P, m, .0016, -.0007, soft=1., closed=True)
    for i, r in enumerate(rows): Q = inset(P, r / m); s.stitch(Q, m, closed=True); s.stroke(Q, m, .0030, -.00035, soft=1., closed=True)
    s.pucker(P, m, .0006 * puck, seed=seed, closed=True, reach=.011)


def inset(P, d):
    """Outline moved inward by d texels (convex or nearly convex shapes)."""
    c = P.mean(0); n = len(P); a, b = np.roll(P, 1, 0), np.roll(P, -1, 0); t = b - a; t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; nrm = np.stack([-t[:, 1], t[:, 0]], 1); nrm[(nrm * (c - P)).sum(1) < 0] *= -1; e1, e2 = P - a, b - P; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-9; e2 /= np.linalg.norm(e2, axis=1, keepdims=True) + 1e-9; k = 1 / np.maximum(np.sqrt((1 + (e1 * e2).sum(1)) / 2), .5); return P + nrm * (d * k)[:, None]


def wrinkle(s, P, m, amp, scale, seed, turn=0., stretch=2.2):
    """Soft creases inside an outline, fading at its edge."""
    from base_sheet import _polydist, _inside
    x0, y0, w, h = s.window(P, 2); D, _, _ = _polydist(np.ascontiguousarray(P, np.float64), x0, y0, w, h, True); I = _inside(np.ascontiguousarray(P, np.float64), x0, y0, w, h); r = np.random.RandomState(seed); X, Y = np.meshgrid(np.arange(w) * m, np.arange(h) * m); f = np.zeros((h, w))
    for _ in range(9): a = turn + r.normal(0, .45); k = 2 * np.pi / (scale * r.uniform(.7, 1.6)); u = X * np.cos(a) + Y * np.sin(a); v = -X * np.sin(a) + Y * np.cos(a); f += np.sin(u * k + 1.3 * np.sin(v * k / stretch + r.uniform(0, 6)) + r.uniform(0, 6)) * np.exp(-((v - r.uniform(0, h * m)) / (scale * stretch)) ** 2)
    s.big[y0:y0 + h, x0:x0 + w] += (amp * f * smooth(clip01(D * m / .012)) * I).astype(np.float32)


# ================================================================ trousers
def trousers(s):
    T = "trousers"
    for g in ("R", "L"):
        L = lambda *p, n=8: s.line(T, g, p, n); m = s.parts[T]["m"]; sd = 1 if g == "R" else 60
        s.seam(L((10, 1), (10, 22.9)), m, "flat", seed=sd)
        for c in (21.999, 22.001): s.seam(L((c, 5.2), (c, 22.9)), m, "flat", seed=sd + 1, puck=.8)
        s.seam(L((20, 1), (20, 5)), m, "flat", seed=sd + 2); s.seam(L((0, 1), (0, 5)), m, "edge", seed=sd + 3)
        # front pocket opening
        q = L((4.3, 1.0), (6.4, 2.3), (9.7, 3.7)); s.stroke(q, m, .0035, -.0022, soft=1.); s.stroke(q, m, .0080, .0014, soft=.5, off=.0045); [s.stitch(q, m, off=o) for o in (.0030, .0085)]; s.pucker(q, m, .0008, seed=sd + 5, wave=.014, reach=.018)
        # knee: doubled cloth with a pad pocket
        P = dense(s.shape(T, g, 4.1, 12.9, rect(.158, .262, .026))); patch(s, P, m, .0016, puff=.0030, seed=sd + 6, mask="patch", val=.6)
        for y in (-.048, .050): q = s.shape(T, g, 4.1, 12.9, [(x, y + .012 * (abs(x) / .07) ** 2 * (1 if y > 0 else -1)) for x in np.linspace(-.074, .074, 24)]); s.stroke(q, m, .0030, -.0013, soft=1.); s.stitch(q, m, off=.0030); s.pucker(q, m, .0010, wave=.012, reach=.016, seed=sd + 7)
        # seat reinforcement
        q = L((20, 2.9), (15.2, 3.5), (13.2, 5.0), (13.6, 7.2), (17.5, 8.1), (22, 8.2)); s.seam(q, m, "edge", seed=sd + 8); s.stitch(q, m, off=.0085)
        # back pocket with flap
        P = dense(s.shape(T, g, 15.6, 2.55, [(-.066, -.024), (.066, -.024), (.066, .020), (.050, .033), (-.050, .033), (-.066, .020)])); patch(s, P, m, .0022, puff=.0010, rows=(.0040,), seed=sd + 9); q = s.shape(T, g, 15.6, 2.55, [(-.066, -.024), (.066, -.024)]); s.stroke(np.array(q), m, .0030, -.0012, soft=1.)
        # cargo pocket: bellows body, box pleat, flap
        cx, cy = 10.7, 8.15; body = dense(s.shape(T, g, cx, cy, shift(rect(.162, .208, .010), 0, .004))); s.panel(body, m, .0085, edge=.0070, puff=.0050, puff_r=.030, big=True, mask="cargo", cover=True); wrinkle(s, body, m, .0006, .070, sd + 10, turn=1.2)
        s.stroke(body, m, .0030, -.0016, soft=1., closed=True); q = inset(body, .0060 / m); s.stitch(q, m, closed=True); s.pucker(body, m, .0010, wave=.016, reach=.020, seed=sd + 11, closed=True)
        for x in (-.020, .020): q = np.array(s.shape(T, g, cx, cy, [(x, -.050 + .155 * k / 14) for k in range(15)])); s.stroke(q, m, .0050, -.0018, soft=1.); s.stroke(q, m, .0050, .0010, soft=1., off=.0035 if x > 0 else -.0035)
        flap = dense(s.shape(T, g, cx, cy, [(-.084, -.105), (.084, -.105), (.084, -.054), (.068, -.036), (.012, -.032), (-.012, -.032), (-.068, -.036), (-.084, -.054)])); s.panel(flap, m, .0030, edge=.0022, big=True, mask="cargo"); patch(s, flap, m, .0014, rows=(.0040, .0100), seed=sd + 12, puck=1.4); wrinkle(s, flap, m, .0004, .070, sd + 13, turn=1.5)
        for x in (-.058, .058): P = dense(s.shape(T, g, cx, cy, shift(rect(.020, .030, .003), x, -.050))); patch(s, P, m, .0012, rows=(.0025,), seed=sd + 14, puck=.3)
        # waistband, belt, loops
        s.seam(L((0, 1.02), (20, 1.02)), m, "edge", seed=sd + 15, puck=1.5); a, b = L((-.02, .10), (20.02, .10)), L((-.02, .93), (20.02, .93)); belt = np.concatenate([a, b[::-1]]); s.panel(belt, m, .0026, edge=.0016, mask="belt", cover=True); [s.stitch(q, m, off=o, mask="belt_st") for q, o in ((a, .0035), (b, -.0035), (a, .0125), (b, -.0125))]
        for c in (3.6, 8.7, 14.5, 18.9): P = dense(s.shape(T, g, c, .55, rect(.013, .054, .001))); s.panel(P, m, .0022, edge=.0012, mask="loop"); s.panel(P, m, 0, mask="belt", sub=True); [s.stitch(np.array(s.shape(T, g, c, .55, [(x, -.025), (x, .025)])), m) for x in (-.0038, .0038)]; [s.stroke(np.array(s.shape(T, g, c, .55, [(-.006, y), (.006, y)])), m, .0028, .0007, soft=1., mask="stitch", val=.7) for y in (-.0235, .0235)]
        P = dense(s.shape(T, g, 0, .52, [(-.004, -.0215), (.024, -.0215), (.029, -.0165), (.029, .0165), (.024, .0215), (-.004, .0215)])); s.panel(P, m, .0040, edge=.0020, mask="buckle"); s.panel(P, m, 0, mask="belt", sub=True); s.panel(P, m, 0, mask="belt_st", sub=True); Q = dense(s.shape(T, g, 0, .52, [(-.004, -.0140), (.0205, -.0140), (.0205, .0140), (-.004, .0140)])); s.panel(Q, m, -.0026, edge=.0010); s.panel(Q, m, 0, mask="buckle", sub=True); s.panel(Q, m, 0, mask="belt", val=1.)
        if g == "R": s.panel(dense(s.shape(T, g, 0, .52, [(-.004, -.0030), (.0225, -.0030), (.0240, 0), (.0225, .0030), (-.004, .0030)])), m, .0024, edge=.0010, mask="buckle")
        # hem gathered on the boot: pleats run up from it
        for a, b in ((.0, 21.99), (22.01, 24.)): q = L((a, 22.95), (b, 22.95)); s.pucker(q, m, .0022, wave=.013, reach=.045, seed=sd + 16)
    # fly on the left side
    m = s.parts[T]["m"]; q = s.line(T, "L", [(1.7, 1.02), (1.7, 3.2), (1.3, 4.0), (0, 4.7)]); s.stitch(q, m); s.stitch(q, m, off=.0045); s.stroke(q, m, .0050, .0006, soft=1.); s.pucker(q, m, .0007, seed=99)


# ================================================================ shirt
def shirt(s):
    T = "shirt"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n)
    for c, sd in ((10, 1), (30, 2)):
        for ln in (F, K): s.seam(ln((c, 0), (c, 7)), m, "flat", seed=sd); s.seam(ln((c, 11), (c, 14.6)), m, "edge", seed=sd + 4, puck=.6)
        i, o = (7, 13) if c == 10 else (33, 27); s.seam(F((c, 7), (i, 7), (i, 11), (c, 11)), m, "edge", seed=sd + 8); s.seam(K((c, 7), (o, 7), (o, 11), (c, 11)), m, "edge", seed=sd + 12)
    # front strip with buttons
    c = np.array([s.at(T, "F", .001, r) for r in np.linspace(0, 15, 60)]); a = np.array([s.at(T, "F", .7, r) for r in np.linspace(0, 15, 60)]); d = a - c; d /= np.linalg.norm(d, axis=1, keepdims=True); w = .017 / m; P = np.concatenate([c + d * w, (c - d * w)[::-1]]); s.panel(P, m, .0017, edge=.0012); s.stroke(P, m, .0018, -.0007, soft=1., closed=True)
    for o in (-1, 1): s.stitch(c + d * o * (w - .0035 / m), m); s.pucker(c + d * o * w, m, .0007, seed=30 + o)
    for r in (1.6, 4.2, 6.7, 9.0, 11.6, 14.0): p = s.shape(T, "F", .001, r, oval(.0115, .0115)); s.panel(np.array(p), m, .0022, edge=.0015, mask="button"); s.panel(np.array(s.shape(T, "F", .001, r, oval(.0065, .0065))), m, -.0007, edge=.0008); [s.stroke(np.array(s.shape(T, "F", .001, r, [(x - .0006, y), (x + .0006, y)])), m, .0012, -.0008, soft=1.) for x in (-.0013, .0013) for y in (-.0013, .0013)]
    for cx, sd in ((3.55, 40), (36.45, 50)):                                                         # chest pockets, +y = up
        B = dense(s.shape(T, "F", cx, 6.9, shift(rect(.122, .138, .014), 0, -.010))); s.panel(B, m, .0028, edge=.0030, puff=.0022, puff_r=.03, big=True, cover=True, mask="pocket"); wrinkle(s, B, m, .00030, .075, sd, turn=.4); patch(s, B, m, .0010, rows=(.0035,), seed=sd + 1); f = dense(s.shape(T, "F", cx, 6.9, [(-.064, .068), (.064, .068), (.064, .028), (.052, .018), (0, .010), (-.052, .018), (-.064, .028)])); s.panel(f, m, .0016, edge=.0015, big=True); patch(s, f, m, .0012, rows=(.0035, .0090), seed=sd + 2)
    s.seam(K((13, 10.2), (27, 10.2)), m, "flat", seed=60); [s.seam(K((x, 10.1), (x + e, 6), (x + 1.6 * e, 2)), m, "plain", seed=61 + x) for x, e in ((17, .3), (23, -.3))]
    C = lambda *p: s.line(T, "C", p, 6); 
    for a, b in ((.0, 19.99), (20.01, 40.)): s.stitch(C((a, 16.86), (b, 16.86)), m); s.stitch(C((a, 15.25), (b, 15.25)), m); s.stroke(C((a, 15.05), (b, 15.05)), m, .002, -.0010, soft=1.); s.pucker(C((a, 15.6), (b, 15.6)), m, .0006, seed=70 + int(a), reach=.014)
    for g, sd in (("SR", 80), ("SL", 110)):
        L = lambda *p, n=8: s.line(T, g, p, n); s.seam(L((0, .02), (20, .02)), m, "edge", seed=sd, puck=1.4)
        for c in (12.999, 13.001): s.seam(L((c, .1), (c, 15.8)), m, "flat", seed=sd + 1, puck=.8)
        P = dense(s.shape(T, g, 8., 8.1, oval(.122, .185, 40, 3.2))); patch(s, P, m, .0015, puff=.0016, seed=sd + 2, mask="patch", val=.6)
        B = dense(s.shape(T, g, 3.4, 3.55, shift(rect(.112, .118, .010), 0, .008))); s.panel(B, m, .0032, edge=.0034, puff=.0024, puff_r=.03, big=True, cover=True, mask="pocket"); wrinkle(s, B, m, .00030, .070, sd + 3); patch(s, B, m, .0010, rows=(.0035,), seed=sd + 4); V = dense(s.shape(T, g, 3.4, 3.55, shift(rect(.086, .058, .004), 0, .022))); s.panel(V, m, .0013, edge=.0008, mask="velcro"); s.stitch(inset(V, .0022 / m), m, closed=True)
        f = dense(s.shape(T, g, 3.4, 3.55, [(-.059, -.062), (.059, -.062), (.059, -.026), (.046, -.016), (-.046, -.016), (-.059, -.026)])); s.panel(f, m, .0018, edge=.0016, big=True); patch(s, f, m, .0013, rows=(.0035, .0090), seed=sd + 5)
        s.seam(L((0, 14.55), (20, 14.55)), m, "edge", seed=sd + 6, puck=1.6); s.stitch(L((0, 15.86), (20, 15.86)), m); t = dense(s.shape(T, g, 8.6, 15.25, [(-.040, -.0135), (.028, -.0135), (.038, -.006), (.038, .006), (.028, .0135), (-.040, .0135)])); patch(s, t, m, .0020, rows=(.0030,), seed=sd + 7, puck=.3, mask="velcro", val=.35)


# ================================================================ glove
def glove(s):
    T = "glove"; m = s.parts[T]["m"]; L = lambda *p, n=10: s.line(T, None, p, n); X = s.shape
    fc = [1, 3, 5, 7]
    for side, (c0, c1) in (("back", (-.9, 8.9)), ("palm", (9.05, 18.95))):
        a, b = L((c0, .55), (c1, .55)), L((c0, 1.62), (c1, 1.62)); P = np.concatenate([a, b[::-1]]); s.panel(P, m, .0019, edge=.0012, mask="strap", cover=True); [s.stitch(q, m, off=o) for q, o in ((a, .0025), (b, -.0025))]; s.stitch(L((c0, .14), (c1, .14)), m); s.pucker(L((c0, 1.9), (c1, 1.9)), m, .0009, wave=.010, reach=.010, seed=3 + int(c0 > 0))
    t = dense(np.array(X(T, None, 3.2, 1.08, [(-.004, -.0135), (.030, -.0135), (.036, -.008), (.036, .008), (.030, .0135), (-.004, .0135)]))); s.panel(t, m, .0016, edge=.0010, mask="strap", val=.8); s.stitch(inset(t, .0022 / m), m, closed=True)
    # moulded guard over the knuckles, +y toward the finger tips
    a = L((-.35, 5.95), (4, 5.80), (8.35, 5.95)); b = L((8.35, 7.55), (7, 7.95), (6, 7.62), (5, 8.05), (4, 7.72), (3, 8.10), (2, 7.75), (1, 8.0), (-.35, 7.6)); G = np.concatenate([a, b]); s.panel(G, m, .0024, edge=.0022, big=True, mask="rubber", cover=True); s.stroke(G, m, .0022, -.0010, soft=1., closed=True)
    for i, c in enumerate(fc): P = np.array(X(T, None, c, 6.95, oval(.0155 if i < 3 else .0135, .0225, 26, 2.6))); s.panel(P, m, .0030, edge=.0045, big=True); s.panel(P, m, .0006, edge=.0008); [s.stroke(np.array(X(T, None, c, 6.95, [(-.0050, y), (.0050, y)])), m, .0016, -.0009, soft=1.) for y in (-.0045, 0, .0045)]
    for c in (2, 4, 6): s.stroke(L((c, 6.1), (c, 7.5)), m, .0030, -.0014, soft=1.)
    for c in (1.9, 4, 6.1): q = L((4 + (c - 4) * .75, 2.1), (c, 5.7)); s.stroke(q, m, .0030, .0011, soft=1.); s.stitch(q, m, off=.0024); s.pucker(q, m, .0005, seed=int(c * 9))
    for i in range(4):
        c = 24 + 10 * i
        for k in (3, 7):
            for e in (-.001, .001): s.seam(L((c + k + e, 8.1), (c + k + e, 14.9)), m, "edge", seed=9 * i + k, puck=.7)
        for r0, r1, w in ((8.75, 9.75, .0098), (11.05, 12.1, .0088)):
            p, q = s.at(T, None, c + 1, r0), s.at(T, None, c + 1, r1); ln = np.hypot(*(q - p)) * m; P = np.array(X(T, None, c + 1, (r0 + r1) / 2, oval(w * (.92 if i == 3 else 1), max(ln, .012), 24, 3.5))); s.panel(P, m, .0017, edge=.0014, mask="rubber"); s.stroke(P, m, .0014, -.0005, soft=1., closed=True)
        for r in (9.9, 10.35, 12.35, 12.75): s.stroke(L((c + 4.1, r), (c + 5, r + .06), (c + 5.9, r)), m, .0022, -.0008, soft=1.); s.stroke(L((c + .1, r), (c + 1, r - .06), (c + 1.9, r)), m, .0020, -.0005, soft=1.)
        q = L((c + 3.1, 13.2), (c + 5, 12.95), (c + 6.9, 13.2)); s.stroke(q, m, .0016, -.0006, soft=1.); s.stitch(q, m, off=.0022)
    # palm: leather patches
    P = dense(np.concatenate([L((10.4, 2.5), (14, 2.2), (15.4, 3.2), (15.2, 5.2), (17.6, 6.2)), L((17.6, 7.7), (10.4, 7.7))])); s.panel(P, m, .0011, edge=.0010, mask="leather"); s.stitch(inset(P, .0025 / m), m, closed=True); s.stroke(P, m, .0014, -.0006, soft=1., closed=True)
    H = dense(np.array(X(T, None, 11.7, 3.7, oval(.022, .034, 30, 2.6)))); s.panel(H, m, .0010, edge=.0010, puff=.0018, puff_r=.006, mask="leather"); s.stitch(inset(H, .0022 / m), m, closed=True)
    for q in (L((10.6, 6.3), (13, 6.0), (15.5, 5.6), (17.4, 5.5)), L((10.6, 5.2), (13, 4.9), (14.8, 4.2), (15.4, 3.0)), L((13.0, 7.5), (13.4, 5.5), (13.0, 3.0))): s.stroke(q, m, .0040, -.0008, soft=1.); s.pucker(q, m, .0006, seed=int(q[0, 0]) % 97, wave=.008, reach=.008)
    for r, sd in ((9.4, 1), (11.0, 2)): q = L((70, r), (80, r)); s.stroke(q, m, .0018, -.0006, soft=1.); s.stitch(q, m, off=.0024)


# ================================================================ boot
EYE_ROWS = [6.55, 7.45, 8.45, 9.45, 10.4, 11.35, 12.3, 13.25, 14.2]


def boot(s):
    T = "boot"; m = s.parts[T]["m"]; L = lambda *p, n=10: s.line(T, None, p, n, .009); X = lambda *a, **k: np.array(s.shape(T, None, *a, **k)); fc = lambda r: 1.62 + .10 * (r > 10)
    # tongue lies deeper than the two facings
    a, b = L(*[(-1.02, r) for r in np.linspace(6.1, 15, 12)]), L(*[(1.02, r) for r in np.linspace(6.1, 15, 12)]); G = np.concatenate([a, b[::-1]]); s.panel(G, m, -.0030, edge=.0030, big=True, mask="tongue"); s.panel(G, m, .0018, edge=.0060, puff=.0012, puff_r=.006)
    for r in np.arange(9.2, 15, .85): s.stroke(L((-.9, r), (.9, r)), m, .0040, -.0009, soft=1.)
    for sg in (1, -1):
        c0, c1 = 1.02 * sg, 2.62 * sg; P = dense(np.concatenate([L(*[(c0, r) for r in np.linspace(6.05, 15, 14)]), L(*[(c1, r) for r in np.linspace(15, 7.0, 13)] + [(1.9 * sg, 6.15)])])); s.panel(P, m, .0017, edge=.0012, mask="leather"); s.stroke(P, m, .0016, -.0008, soft=1., closed=True); [s.stitch(inset(P, r_ / m), m, closed=True) for r_ in (.0026, .0056)]
        # nylon side of the shaft, leather quarter and heel counter
        N = dense(np.concatenate([L(*[(2.75 * sg, r) for r in np.linspace(9.0, 13.5, 7)]), L((7.7 * sg, 13.5), (7.9 * sg, 12.2), (6.6 * sg, 10.6), (4.4 * sg, 9.0))])); s.panel(N, m, -.0009, edge=.0012, mask="nylon"); s.stroke(N, m, .0016, -.0008, soft=1., closed=True); s.stitch(offset(N, .0030 / m), m, closed=True); s.stitch(offset(N, .0062 / m), m, closed=True)
        q = L((2.2 * sg, 6.3), (4.2 * sg, 7.3), (6.6 * sg, 8.2)); s.stroke(q, m, .0060, .0010, soft=.5, off=.0030 * sg); s.stroke(q, m, .0016, -.0008, soft=1.); [s.stitch(q, m, off=o * sg) for o in (.0030, .0062)]
        # padded collar
        P = dense(np.concatenate([L((2.9 * sg, 13.75), (8.6 * sg, 13.75)), L((8.6 * sg, 14.95), (2.9 * sg, 14.95))])); s.panel(P, m, .0008, edge=.0012, puff=.0026, puff_r=.007, big=True, mask="nylon", val=.8); s.stroke(P, m, .0018, -.0009, soft=1., closed=True); s.stroke(L((2.9 * sg, 14.35), (8.6 * sg, 14.35)), m, .0040, -.0022, soft=1.)
    # heel counter and back stay
    P = dense(np.concatenate([L((6.6, 9.2), (7.6, 10.8), (8.6, 11.9), (10, 12.2)), ])); q1 = np.concatenate([L((6.4, 9.4), (7.4, 10.9), (8.6, 11.9), (9.999, 12.25))]); q2 = L((13.6, 9.4), (12.6, 10.9), (11.4, 11.9), (10.001, 12.25))
    for q, o in ((q1, 1), (q2, -1)): s.stroke(q, m, .0016, -.0009, soft=1.); s.stroke(q, m, .0065, .0012, soft=.5, off=-.0034 * o); [s.stitch(q, m, off=-r_ * o) for r_ in (.0030, .0062)]
    for c0, c1 in ((8.95, 9.999), (10.001, 11.05)): P = dense(np.concatenate([L((c0, 12.3), (c0, 15)), L((c1, 15), (c1, 12.3))])); s.panel(P, m, .0014, edge=.0010, mask="leather"); s.stitch(L((c0 + (.17 if c0 < 9.5 else .88), 12.4), (c0 + (.17 if c0 < 9.5 else .88), 14.9)), m)
    # toe cap and ball seams, flex creases
    q = L(*[(c, 3.15 + .55 * (abs(c) / 7.) ** 2) for c in np.linspace(-7.4, 7.4, 30)]); s.stroke(q, m, .0070, .0011, soft=.5, off=-.0036); s.stroke(q, m, .0018, -.0010, soft=1.); [s.stitch(q, m, off=o) for o in (-.0030, -.0062)]
    r = np.random.RandomState(5)
    for k in range(11): r0 = 4.15 + 2.1 * (k + r.uniform(-.3, .3)) / 10; c0 = r.uniform(-1.4, 1.4) * (1 + (k % 3)); w = r.uniform(2.2, 4.6); a = r.uniform(.0004, .0009); q = L(*[(c0 + t * w, r0 + .30 * t * t + .05 * np.sin(t * 3.1 + k)) for t in np.linspace(-1, 1, 14)]); s.stroke(q, m, r.uniform(.0035, .0060), -a, soft=1., taper=.9); s.stroke(q, m, .0065, a * .55, soft=1., off=.0046, taper=.9)
    for k in range(10): r0 = 8.6 + 2.4 * k / 9; sg = (-1, 1)[k % 2]; q = L(*[(sg * (2.9 + 4.2 * t), r0 - .9 * t + .06 * np.sin(t * 4 + k)) for t in np.linspace(0, 1, 12)]); s.stroke(q, m, .0060, -r.uniform(.0005, .0009), soft=1., taper=.8); s.stroke(q, m, .0070, .0004, soft=1., off=.0050, taper=.8)
    # eyelets, then laces on top
    for i, r0 in enumerate(EYE_ROWS):
        for sg in (1, -1): P = X(fc(r0) * sg, r0, oval(.0092, .0092, 20)); s.panel(P, m, .0012, edge=.0012, mask="metal"); P = X(fc(r0) * sg, r0, oval(.0046, .0046, 16)); s.panel(P, m, -.0022, edge=.0010, mask="hole")
    def lace(q, hgt): s.stroke(q, m, .0050, hgt, soft=1., big=False, mask="lace"); [s.stitch(q, m, off=o, pitch=.0022, length=.0012, width=.0014, height=.00035, dip=0, mask="lace_tw") for o in (-.0010, .0010)]
    for i, r0 in enumerate(EYE_ROWS[:-1]):
        r1 = EYE_ROWS[i + 1]; q = L((-fc(r0), r0), (-.2, (r0 + r1) / 2 - .07), (fc(r1), r1)); lace(q, .0026); q = L((fc(r0), r0), (.2, (r0 + r1) / 2 - .07), (-fc(r1), r1)); lace(q, .0034)
    lace(L((-fc(6.5), EYE_ROWS[0]), (0, EYE_ROWS[0] - .1), (fc(6.5), EYE_ROWS[0])), .0026)


def offset(P, d): return inset(P, -d)


def sole(s):
    T = "sole"; m = s.parts[T]["m"]; L = lambda *p, n=8: s.line(T, "wall", p, n); full = lambda r: L((0.001, r), (21.999, r)); s.stitch(full(.52), m, pitch=.0060, length=.0045, width=.0018, height=.0007, mask="stitch"); s.stroke(full(1.34), m, .0030, -.0016, soft=.8); s.stroke(full(1.12), m, .0016, -.0008, soft=1.)
    for c in np.arange(.35, 22, .62): q = L((c, 1.62), (c, 3.0)); s.stroke(q, m, .0052, -.0030, soft=.35, mask="lug")
    p = s.parts[T]; q = np.flatnonzero(p["d"]["qtag"] == "tread"); u = p["uv"][q].reshape(-1, 2); c = u.mean(0); w = np.linalg.svd(u - c, full_matrices=False)[2]; ax, ay = w[0], w[1]; ln = np.ptp((u - c) @ ax)
    for k in np.arange(-.48, .48, .046):
        o = c + ax * k * ln; r = .034 / m; s.stroke(np.array([o - ay * r + ax * .012 / m, o, o + ay * r + ax * .012 / m]), m, .0060, -.0035, soft=.35, mask="lug")
    s.stroke(np.array([c - ax * ln * .46, c + ax * ln * .46]), m, .0050, -.0030, soft=.4, mask="lug")


# ================================================================ balaclava
def rounded(P, sg):
    """Closed line with soft corners (sg in the units of P), evenly spaced."""
    P = np.asarray(P, float); e = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); a = np.concatenate([[0], np.cumsum(e)]); n = 720; u = np.arange(n) / n * a[-1]; R = np.stack([np.interp(u, a, np.append(P[:, i], P[0, i])) for i in range(2)], 1); f = np.fft.fftfreq(n, a[-1] / n)
    return np.fft.ifft(np.fft.fft(R, axis=0) * np.exp(-2 * (np.pi * f * sg) ** 2)[:, None], axis=0).real


def hood(s):
    T = "hood"; m = s.parts[T]["m"]; d = s.parts[T]["d"]; n = int(d["rc"][d["qtag"] == "lip"][..., 0].max()); L = lambda *p, k=8: s.line(T, "hood", p, k); P = np.array([s.at(T, "lip", i + f, 40) for i in range(n) for f in (0, .25, .5, .75)]); hem = lambda r_: rounded(offset(P, r_ / m), .75 * r_ / m)          # the further from the edge, the rounder
    s.stroke(hem(.0045), m, .0100, .0016, soft=.45, closed=True, mask="hem"); s.stroke(hem(.0098), m, .0020, -.0008, soft=1., closed=True); [s.stitch(hem(r_), m, closed=True, pitch=.0034, length=.0024) for r_ in (.0030, .0078)]; s.pucker(hem(.0105), m, .0006, wave=.011, reach=.010, seed=4, closed=True)
    for sg in (1, -1): q = L((6.6 * sg, 9.3), (7.2 * sg, 11.2), (7.0 * sg, 13.4), (6.0 * sg, 17.9)); s.stroke(q, m, .0060, .0008, soft=.6); [s.stitch(q, m, off=o, pitch=.0030, length=.0022) for o in (-.0022, .0022)]; s.pucker(q, m, .0006, seed=7 + sg)
    for c0 in (15.999, 16.001): q = L((c0, 1.2), (c0, 18)); s.stroke(q, m, .0070, .0009, soft=.5); s.stitch(q, m, off=.0024); s.stitch(q, m, off=-.0024); s.pucker(q, m, .0006, seed=12)


def draw(s):
    for n in s.names:
        if n not in ("face", "eye"): globals()[n](s)
    s.finish()
