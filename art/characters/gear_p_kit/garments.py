"""The players' clothes as textures: work jacket, work vest (Night Manager), hunting vest (Camper) on one sheet gp_cloth. Same way as the base person: cage -> fine cloth -> drawn seams -> bake.
$PY = ~/gen3d/.venv/bin/python -B,   K = art/characters/gear_p_kit
$PY K/garments.py vests                 the two vests from the draped jacket (its torso, 7 mm further out, with thick edges) -> src/vestw.npz, src/vesth.npz
blender -b --factory-startup -P K/uv.py -- garments jacket vestw vesth          -> src/uv.npz
$PY K/garments.py draw                  seams, pockets, zips -> height maps, src/puff.npz
$PY K/garments.py low; blender ... K/uv.py -- frames <tmp>/low_in.npz <tmp>/low_fr.npz; $PY K/garments.py bake
all of it: K/garments.sh
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.dirname(HERE); SRC = os.path.join(HERE, "src"); sys.path[:0] = [HERE, CH]
from gp_work import WORK; TMP = WORK + "/cloth"; os.makedirs(TMP, exist_ok=True)
PARTS = ("jacket", "vestw", "vesth"); rad = np.radians


def vests(off=.0072, drop=.0088):
    """Torso of the jacket pushed out, folds a little softer (stiff canvas), hem 3 cm higher, every open edge turned in over a round rim."""
    import base_build as BB
    d = dict(np.load(f"{SRC}/jacket.npz")); X, G, Q, rc, grp = d["X"].astype(float), d["G"], d["Q"], d["rc"], d["grp"]; S = G.shape[1] - 1; row = rc[:, :, 1].min(1); keep = np.isin(grp, ("F", "B")) & (row >= 2) & (row < 18); X = BB.calm(X, G, np.full(len(X), .42), 26)
    N = BB.fine_normals(X, G[keep]); Gk, Qk, rk, gk = G[keep], Q[keep], rc[keep], grp[keep]; Y = X + N * off; e = {}
    for i, q in enumerate(Qk):
        for s in range(4): a, b = int(q[s]), int(q[(s + 1) % 4]); e.setdefault((min(a, b), max(a, b)), []).append((i, s))
    rim = [v[0] for k, v in e.items() if len(v) == 1 and k[0] != k[1]]; side = lambda i, s: [Gk[i, 0, :], Gk[i, :, S], Gk[i, S, ::-1], Gk[i, ::-1, 0]][s]          # fine points along that side in the walking direction of the quad
    edge = {}                                                                                      # direction out of the cloth at every fine point of the edge
    for i, s in rim:
        L = side(i, s); t = np.gradient(X[L], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; o = np.cross(t, N[L])
        for k, p in enumerate(L): edge[int(p)] = edge.get(int(p), 0) + o[k] * (.5 if k in (0, S) else 1.)
    ids = np.array(sorted(edge)); O = np.array([edge[i] for i in ids]); nb_ = {int(i): [] for i in ids}
    for i, s in rim:
        L = side(i, s)
        for a, b in zip(L[:-1], L[1:]): nb_[int(a)].append(int(b)); nb_[int(b)].append(int(a))
    at = {int(i): k for k, i in enumerate(ids)}; NB = np.array([[at[j] for j in (nb_[int(i)] + [int(i)] * 2)[:2]] for i in ids])
    Pe = Y[ids].copy()                                                                             # the edge itself is sewn: a calm line
    for _ in range(60): Pe += .5 * (Pe[NB].mean(1) - Pe)
    Oe, Ne = O / (np.linalg.norm(O, axis=1, keepdims=True) + 1e-12), N[ids].copy()
    for _ in range(40): Oe += .5 * (Oe[NB].mean(1) - Oe); Ne += .5 * (Ne[NB].mean(1) - Ne)
    Ne /= np.linalg.norm(Ne, axis=1, keepdims=True); Oe -= Ne * (Oe * Ne).sum(1, keepdims=True); Oe /= np.linalg.norm(Oe, axis=1, keepdims=True) + 1e-12
    from scipy.spatial import cKDTree
    dd, ii = cKDTree(Pe).query(Y, k=4, distance_upper_bound=.030); w = np.exp(-(np.where(np.isfinite(dd), dd, 9) / .011) ** 2); dlt = Pe - Y[ids]; ii = np.minimum(ii, len(ids) - 1); Y = Y + (dlt[ii] * w[..., None]).sum(1) / np.maximum(w.sum(1), 1.)[:, None]; Y[ids] = Pe
    r = drop / 2; T = np.linspace(0, 1, S + 1); base = len(Y); rings = Pe[:, None] + Oe[:, None] * (np.sin(np.pi * T) * r * 1.05)[None, :, None] - Ne[:, None] * (r * (1 - np.cos(np.pi * T)))[None, :, None]; newid = lambda p, k: int(p) if k == 0 else base + at[int(p)] * S + k - 1; Y = np.concatenate([Y, rings[:, 1:].reshape(-1, 3)])
    lipG, lipQ, lipR, lipg = [], [], [], []
    for i, s in rim: L = side(i, s); g = np.array([[newid(p, k) for p in L] for k in range(S + 1)]); g = g[:, ::-1]; lipG.append(g); lipQ.append((g[0, 0], g[0, S], g[S, S], g[S, 0])); lipR.append([(100, 100), (101, 100), (101, 101), (100, 101)]); lipg.append(gk[i])
    # the cage as the unwrap needs it: flat pattern for the torso, the rim added at its true width
    P0 = d["P0"].astype(float); PQ = np.concatenate([Qk, np.array(lipQ)]); PG = np.concatenate([Gk, np.array(lipG)]); full = np.zeros((len(Y), 3)); full[:len(P0)] = P0; cm = np.zeros(len(Y), bool); cm[:len(P0)] = True
    for k, p in enumerate(ids):
        if p < len(P0): full[newid(p, S)] = P0[p] + Oe[k] * drop * 1.5
    use = np.unique(PQ); rest = np.setdiff1d(np.unique(PG), use); order = np.concatenate([use, rest]); back = -np.ones(len(Y), int); back[order] = np.arange(len(order)); m = len(use); qt = np.array(["torso"] * len(Qk) + ["lip"] * len(lipQ))
    out = dict(X=Y[order].astype(np.float32), G=back[PG].astype(np.int32), Q=back[PQ].astype(np.int32), P=Y[use].astype(np.float32), P0=full[use].astype(np.float32), idx=np.zeros((len(order), 1), np.int32), w=np.zeros((len(order), 1), np.float32), tag=np.array(["v"] * m), qtag=qt, pin=np.zeros(m), rc=np.concatenate([rk, np.array(lipR, np.float32)]).astype(np.float32), grp=np.concatenate([gk, np.array(lipg)]))
    for n in ("vestw", "vesth"): np.savez_compressed(f"{SRC}/{n}.npz", **out)
    print(f"vest: {len(Qk)} quads of the torso, {len(lipQ)} for the rims, {len(order)} points")


# ================================================================ the drawing board, knows sleeves and torso
def tools():
    import base_sheet as B, base_build as BB, base_color as BC
    BB.SRC = B.SRC = BC.SRC = SRC; BC.TMP = TMP; BC.SHEETS = {"gp": PARTS}; BC.NAME = {"gp": "gp_cloth"}; BB.TARGET.update(jacket=4300, vestw=2500, vesth=2500); BB._c.clear()
    class S2(B.Sheet):
        def at(s, part, grp, col, row): B.WRAP[part] = 20 if grp in ("SR", "SL") else 40; return super().at(part, grp, col, row)
    return B, BB, BC, S2


def zipper(s, T, F, m, r0, r1, seed=1, w=.0125):
    """Metal zip in the middle of the front: two folded edges, tape, teeth."""
    c = np.array([s.at(T, F, .001, r) for r in np.linspace(r0, r1, 90)]); s.stroke(c, m, w * 2, -.0014, soft=.30, mask="tape")
    for o in (-1, 1): s.stroke(c, m, .0032, .0010, soft=.8, off=o * (w + .0010)); s.stitch(c, m, off=o * (w + .0052)); s.stroke(c, m, .0016, -.0006, soft=1., off=o * (w + .0030)); s.pucker(c, m, .0007, seed=seed + o, off=o * (w + .003))
    sl, D, A, S, ok = s.dist(c, .004, m); t = (D < .0030) * ok * (np.sin(A / .0026 * 2 * np.pi + (S > 0) * np.pi) * .5 + .5); s.h[sl] += t * .0013; M = s.m("teeth")[sl]; np.maximum(M, (D < .0032) * ok * 1., out=M)


def decal(s, part, grp, col, row, img, width, mask):
    """Picture (h, w, 4), sRGB and alpha 0..1, upright as seen from outside (the clothes lie mirrored on the sheet); color is kept in s.decals."""
    import cv2
    p, a, b, m = s.frame(part, grp, col, row); up = b; rt = np.array((up[1], -up[0])); h, w = img.shape[:2]; k = width / w / m; r = int(np.hypot(w, h) * k / 2 + 4); x0, y0 = (p - r).astype(int); yy, xx = np.mgrid[y0:y0 + 2 * r, x0:x0 + 2 * r]; q = np.stack([xx + .5 - p[0], yy + .5 - p[1]], -1); u = (q @ rt) / k + w / 2 - .5; v = -(q @ up) / k + h / 2 - .5
    im = cv2.GaussianBlur(img.astype(np.float32), (0, 0), max(.35 / k, .01)) if k < .7 else img.astype(np.float32); z = cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); s.decals.append(((slice(y0, y0 + 2 * r), slice(x0, x0 + 2 * r)), z)); M = s.m(mask)[y0:y0 + 2 * r, x0:x0 + 2 * r]; np.maximum(M, z[..., 3], out=M)


def draw_jacket(s):
    from base_paint import rect, oval, shift, dense, patch, inset, wrinkle
    T = "jacket"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n); C = lambda *p: s.line(T, "C", p, 6)
    for c, i, o, sd in ((10, 7, 13, 1), (30, 33, 27, 2)):
        e = .01
        for ln in (F, K): s.seam(ln((c, 1), (c, 10)), m, "flat", seed=sd); s.seam(ln((c, 14), (c, 17.95)), m, "edge", seed=sd + 4, puck=.6)
        s.seam(F((c, 10), (i, 10), (i, 14), (c, 14)), m, "edge", seed=sd + 8); s.seam(K((c, 10), (o, 10), (o, 14), (c, 14)), m, "edge", seed=sd + 12)
    zipper(s, T, "F", m, 1., 18., 30)
    s.seam(F((-7, 13.7), (-3, 13.3), (-.75, 13.2)), m, "flat", seed=40); s.seam(F((.75, 13.2), (3, 13.3), (7, 13.7)), m, "flat", seed=41); s.seam(K((13, 13.3), (20, 12.9), (27, 13.3)), m, "flat", seed=42); [s.seam(K((x, 13), (x + e, 8), (x + 1.4 * e, 5.4)), m, "plain", seed=43 + int(x)) for x, e in ((15.2, .3), (24.8, -.3))]
    for x, sg in ((5.7, 1), (34.3, -1)):                                                          # slanted hand pockets with a bound opening
        P = dense(s.shape(T, "F", x, 7.0, rect(.024, .165, .004), turn=sg * -.30)); patch(s, P, m, .0022, rows=(.0030,), seed=50 + sg, puck=.7, mask="patch", val=.5); q = s.shape(T, "F", x, 7.0, [(-.011 * sg, -.074), (-.011 * sg, .074)], turn=sg * -.30); s.stroke(np.array(q), m, .0032, -.0022, soft=.8)
        B = dense(s.shape(T, "F", x - sg * 1.5, 6.6, rect(.150, .190, .03))); s.stitch(B, m, closed=True); s.pucker(B, m, .0004, seed=56 + sg, closed=True)
    for ln, a, b in ((F, -9.99, -.6), (F, .6, 9.99), (K, 10.01, 29.99)): s.seam(ln((a, 1.95), (b, 1.95)), m, "edge", seed=70 + int(a), puck=1.5); s.stitch(ln((a, 1.18), (b, 1.18)), m)
    for a, b in ((.45, 19.99), (20.01, 39.55)):
        s.stitch(C((a, 18.22), (b, 18.22)), m); s.stitch(C((a, 20.70), (b, 20.70)), m); s.stroke(C((a, 18.02), (b, 18.02)), m, .002, -.0012, soft=1.); [s.stitch(C((a, r), (b, r)), m, height=.0002, dip=.0009) for r in (18.95, 19.75)]; s.pucker(C((a, 18.5), (b, 18.5)), m, .0007, seed=70 + int(a), reach=.014)
    zipper(s, T, "C", m, 18.02, 20.9, 74)
    for g, sd, left in (("SR", 80, 0), ("SL", 110, 1)):
        L = lambda *p, n=8: s.line(T, g, p, n); s.seam(L((0, .03), (20, .03)), m, "edge", seed=sd, puck=1.4)
        for c in (12.99, 13.01): s.seam(L((c, .1), (c, 14.95)), m, "flat", seed=sd + 1, puck=.8)
        P = dense(s.shape(T, g, 8.6, 8.35, oval(.128, .215, 40, 3.4))); patch(s, P, m, .0016, puff=.0018, seed=sd + 2, mask="patch"); [s.stitch(s.shape(T, g, 8.6, 8.35, [(-.052, y), (.052, y)]), m, dip=.0010) for y in (-.045, 0., .045)]
        cap = dense(s.shape(T, g, 3., 1.3, [(-.078, -.050), (.078, -.050), (.078, .022), (.060, .044), (0, .056), (-.060, .044), (-.078, .022)])); patch(s, cap, m, .0015, seed=sd + 3, mask="patch", val=.8)
        if left:                                                                                 # pocket with a zip and two pen loops on the left arm
            B = dense(s.shape(T, g, 3.2, 4.35, rect(.105, .120, .012))); s.panel(B, m, .0024, edge=.0030, puff=.0020, puff_r=.03, big=True, cover=True, mask="pocket"); patch(s, B, m, .0010, rows=(.0035,), seed=sd + 4); q = np.array(s.shape(T, g, 3.2, 4.35, [(-.040, -.034), (.040, -.034)])); s.stroke(q, m, .012, -.0012, soft=.4, mask="tape"); sl, D, A, S_, ok = s.dist(q, .003, m); s.h[sl] += (D < .0024) * ok * (np.sin(A / .0024 * 6.283) * .5 + .5) * .0011; M = s.m("teeth")[sl]; np.maximum(M, (D < .0025) * ok * 1., out=M)
            for x in (-.020, .004): s.panel(dense(s.shape(T, g, 3.2, 4.35, shift(rect(.018, .060, .003), x, .022))), m, .0018, edge=.0012); s.stroke(np.array(s.shape(T, g, 3.2, 4.35, [(x - .010, -.006), (x - .010, .050)])), m, .0018, -.0008)
        s.seam(L((0, 14.95), (20, 14.95)), m, "edge", seed=sd + 6, puck=1.8); s.stitch(L((0, 15.92), (20, 15.92)), m); t = dense(s.shape(T, g, 8.6, 15.45, [(-.046, -.0140), (.030, -.0140), (.042, -.006), (.042, .006), (.030, .0140), (-.046, .0140)])); patch(s, t, m, .0022, rows=(.0030,), seed=sd + 7, puck=.3, mask="patch")


def edges(s, T, m, F, K, seed):
    """Bound edges and side seams of a vest."""
    for c, i, o, sd in ((10, 7, 13, 1), (30, 33, 27, 2)):
        for ln in (F, K): s.seam(ln((c, 2), (c, 10)), m, "flat", seed=seed + sd); s.seam(ln((c, 14), (c, 17.95)), m, "edge", seed=seed + sd + 4, puck=.6)
        for q in (F((c, 10), (i, 10), (i, 14), (c, 14)), K((c, 10), (o, 10), (o, 14), (c, 14))):
            for off in (-.0085, .0085): s.stitch(q, m, off=off)
            s.stroke(q, m, .0190, .0009, soft=.18, mask="bind"); s.pucker(q, m, .0007, seed=seed + sd + 8, reach=.014)
    for ln, a, b in ((F, -9.99, 9.99), (K, 10.01, 29.99)): q = ln((a, 17.99), (b, 17.99)); s.stroke(q, m, .0190, .0009, soft=.18, mask="bind"); [s.stitch(q, m, off=o) for o in (-.0085, .0085)]; q = ln((a, 2.42), (b, 2.42)); s.seam(q, m, "edge", seed=seed + 20, puck=1.3)


def tape(s, P, m, width=.036, edge=.0045):
    """Reflecting tape sewn on, with a colored edge."""
    s.stroke(P, m, width, .0011, soft=.05, mask="refl"); s.stroke(P, m, width, 0., soft=.03, mask="tedge"); M = s.m("tedge"); sl, D, A, S, ok = s.dist(P, width, m); M[sl] = np.where(ok & (D < width / 2 - edge), 0, M[sl]); [s.stitch(P, m, off=o * (width / 2 - .0022)) for o in (-1, 1)]; s.pucker(P, m, .0005, seed=int(P[0, 0]), reach=.016)


def draw_vestw(s):
    from base_paint import rect, oval, shift, dense, patch, inset, wrinkle
    T = "vestw"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n); edges(s, T, m, F, K, 200); zipper(s, T, "F", m, 2., 18., 230)
    s.seam(F((-6.9, 13.6), (-3, 13.2), (-.75, 13.1)), m, "flat", seed=240); s.seam(F((.75, 13.1), (3, 13.2), (6.9, 13.6)), m, "flat", seed=241); s.seam(K((13.1, 13.4), (20, 13.1), (26.9, 13.4)), m, "flat", seed=242)
    for sg in (1, -1):
        c = lambda x: x if sg > 0 else 40 - x; b = lambda x: x if sg > 0 else 40 - x
        P = dense(s.shape(T, "F", c(6.0), 6.9, rect(.125, .140, .012))); patch(s, P, m, .0016, puff=.0015, seed=250 + sg, mask="pocket"); q = np.array(s.shape(T, "F", c(6.0), 6.9, [(-.058, .050), (.058, .050)])); s.stitch(q, m); s.stroke(q, m, .0024, -.0008, soft=1.)
        tape(s, F((c(5.75), 9.0), (c(5.8), 11), (c(6.05), 13), (c(7.0), 14.35), (c(9.99), 14.95)), m); tape(s, K((c(14.25), 9.0), (c(14.2), 11), (c(13.95), 13), (c(13.0), 14.35), (c(10.01), 14.95)), m)
    for ln, a, b in ((F, -9.99, -.55), (F, .55, 9.99), (K, 10.01, 29.99)): tape(s, ln((a, 3.12), (b, 3.12)), m, .034)
    from PIL import Image
    im = np.asarray(Image.open(os.path.join(CH, "..", "out", "tex", "ui", "logo_store.png")).convert("RGBA")).astype(np.float32) / 255; ys, xs = np.nonzero(im[..., 3] > .05); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; decal(s, T, "B", 20., 15.6, im, .150, "print")


def draw_vesth(s):
    from base_paint import rect, oval, shift, dense, patch, inset, wrinkle
    T = "vesth"; m = s.parts[T]["m"]; F = lambda *p, n=8: s.line(T, "F", p, n); K = lambda *p, n=8: s.line(T, "B", p, n); edges(s, T, m, F, K, 300); zipper(s, T, "F", m, 2., 18., 330)
    for ln, pts in ((F, ((.8, 12.6), (3.6, 12.2), (6.95, 12.4), (6.95, 13.98), (9.98, 13.98), (9.98, 17.7), (.8, 17.7))), (F, ((-.8, 12.6), (-3.6, 12.2), (-6.95, 12.4), (-6.95, 13.98), (-9.98, 13.98), (-9.98, 17.7), (-.8, 17.7))), (K, ((13.05, 12.4), (20, 12.0), (26.95, 12.4), (26.95, 13.98), (29.98, 13.98), (29.98, 17.7), (10.02, 17.7), (10.02, 13.98), (13.05, 13.98)))):          # quilted suede over shoulders and upper back
        q = dense(ln(*(pts + (pts[0],)), n=5)); s.panel(q, m, .0018, edge=.0022, mask="suede"); s.stitch(inset(q, .0035 / m), m, closed=True); s.stroke(q, m, .0018, -.0008, soft=1., closed=True)
        sl, f, d, I = s.panel(q, m, 0.); yy, xx = np.mgrid[sl[0].start:sl[0].stop, sl[1].start:sl[1].stop]; u, v = (xx + yy) * m / .030, (xx - yy) * m / .030; g = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v))) * .030 * .7071; w = I * np.clip((d - .006) / .004, 0, 1); s.h[sl] += w * (.0011 * (1 - np.exp(-g / .0035)) - .0006); M = s.m("stitch")[sl]; np.maximum(M, w * (g < .0006) * .8, out=M)
    for sg in (1, -1):
        c = lambda x: x if sg > 0 else 40 - x
        B = dense(s.shape(T, "F", c(7.0), 7.0, rect(.150, .150, .014))); s.panel(B, m, .0075, edge=.0060, puff=.0060, puff_r=.03, big=True, cover=True, mask="pocket"); wrinkle(s, B, m, .0005, .080, 340 + sg, turn=.4); patch(s, B, m, .0010, rows=(.0035,), seed=341 + sg)
        f = dense(s.shape(T, "F", c(7.0), 7.0, [(-.078, .082), (.078, .082), (.078, .030), (.064, .016), (0, .006), (-.064, .016), (-.078, .030)])); s.panel(f, m, .0024, edge=.0018, big=True); patch(s, f, m, .0014, rows=(.0035, .0090), seed=342 + sg); k = np.array(s.shape(T, "F", c(7.0), 7.0, shift(oval(.0150, .0150), 0, .020))); s.panel(k, m, .0026, edge=.0016, mask="button")
        for ln, a, b in ((F, c(4.1), c(6.4)),):                                                   # shell loops on the chest
            z0 = dense(s.shape(T, "F", c(5.35), 10.9, rect(.062, .050, .004))); patch(s, z0, m, .0014, rows=(.0028,), seed=350 + sg, mask="suede", val=.8)
            for i in range(4): x = -.0225 + i * .015; s.panel(dense(s.shape(T, "F", c(5.35), 10.9, shift(rect(.0125, .034, .003), x, 0))), m, .0034, edge=.0050); s.stroke(np.array(s.shape(T, "F", c(5.35), 10.9, [(x + .0075, -.020), (x + .0075, .020)])), m, .0016, -.0012, soft=1.)


# ================================================================ relief and color of the sheet (called by base_color.bake)
def relief_gp(c):
    from base_sheet import noise2, clip01
    s, N = c["s"], c["N"]; m = s.parts["jacket"]["m"]; M = lambda k: s.mask.get(k, np.zeros((N, N), np.float32)); soft = 1 - .85 * clip01(M("teeth") + M("button") + M("tape") * .6); r = np.zeros((N, N), np.float32)
    for sc, am, sd in ((.040, .00030, 1), (.018, .00022, 2), (.0080, .00010, 3)): n = noise2(N, sc / m, sd); n2 = noise2(N, sc * 1.4 / m, sd + 20); r += am * (1 - np.abs(n) * 1.6).clip(-1, 1) * (.55 + .45 * n2)
    r *= soft * (1 - .4 * M("refl")); r += .00003 * noise2(N, 2.2, 9) * soft; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); r += M("refl") * (1 - M("tedge")) * .00010 * np.sin((xx + yy) * m / .0030 * 6.283) * np.sin((xx - yy) * m / .0030 * 6.283); r += M("bind") * .00012 * np.sin((xx + .7 * yy) * m / .0020 * 6.283); return r


LOOK = {"jacket": ((.043, .042, .041), (.118, .114, .108)), "vestw": ((.016, .100, .070), (.090, .185, .150)), "vesth": ((.118, .094, .046), (.250, .215, .135))}            # cloth, cloth where it is rubbed (linear)


def color_gp(c):
    from base_sheet import noise2, clip01
    import base_color as BC
    s, N, pos, H = c["s"], c["N"], c["pos"], c["H"]; M = lambda k: s.mask.get(k, np.zeros((N, N), np.float32)); z = pos[..., 2]; y = pos[..., 1]; x = pos[..., 0]; part = s.fill((s.part + 1).astype(np.float32)[..., None])[..., 0] if False else s.part[s.fy[s.lab], s.fx[s.lab]]
    n1, n2, n3 = BC.spots(s, 1, .16), BC.spots(s, 2, .05), noise2(N, 5, 5, 3); n4 = BC.spots(s, 5, .018); fine = noise2(N, 2.0, 6); base = np.zeros((N, N, 3), np.float32); worn = np.zeros_like(base)
    for k, n in enumerate(s.names): q = part == k; base[q] = LOOK[n][0]; worn[q] = LOOK[n][1]
    v = 1 + .10 * n1 + .07 * n2 + .05 * n3 + .05 * fine; wear = clip01(c["ridge"] * (.45 + .5 * n2 + .3 * n4)); fold = clip01(c["curv"] / 170.) * clip01(.55 + .4 * n2 + .3 * n4); valley = clip01(-c["curv"] / 190.)
    tone = {"jacket": 1.}; col = base * v[..., None]; pt = M("patch"); col = col * (1 - .42 * pt)[..., None]
    k = clip01(.62 * wear + .34 * fold + .10 * clip01(n1 - .3)); col = col + (worn * v[..., None] - col) * k[..., None]; col = col * ((1 - .30 * valley) * (1 - .35 * c["pit"]))[..., None]; alpha = np.ones((N, N), np.float32); rough = .93 - .04 * wear; metal = np.zeros((N, N), np.float32); ao = c["ao"]
    def put(m_, tone, ro, al=0., me=0., k=1.):
        nonlocal col, alpha, rough, metal
        w = clip01(m_ if not isinstance(m_, str) else M(m_)) * k; g = np.array(tone, np.float32) * ((1 + .06 * n3 + .05 * fine + .05 * n2) * (1 + .30 * c["ridge"]) * (1 - .35 * c["pit"]))[..., None]; col = col * (1 - w[..., None]) + g * w[..., None]; alpha = alpha * (1 - w) + al * w; rough = rough * (1 - w) + ro * w; metal = metal * (1 - w) + me * w
    put("suede", (.080, .050, .028), .96, 1.); w_ = M("suede") * clip01(.5 * wear + .35 * fold + .30 * clip01(n4)); put(w_, (.17, .12, .075), .97, 1.); bind = M("bind"); put(bind * (part == 1), (.012, .060, .045), .9, 1.); put(bind * (part == 2), (.060, .038, .022), .9, 1.)
    put("tape", (.022, .022, .023), .90); put("refl", (.46, .47, .48), .34, 0., .25); put("tedge", (.70, .66, .045), .80); put("teeth", (.42, .36, .26), .36, 0., 1.); put("button", (.12, .085, .050), .45)
    st = M("stitch") * .8; thr = np.zeros_like(col); 
    for k, t in enumerate(((.115, .115, .118), (.10, .22, .17), (.34, .27, .15))): thr[part == k] = t
    col = col * (1 - st[..., None]) + thr * (1 + .1 * fine)[..., None] * st[..., None]
    if getattr(s, "decals", None):
        for sl, im in s.decals: a = im[..., 3] * clip01(.92 - .55 * wear[sl] - .5 * clip01(n4[sl] - .25)); lin = np.where(im[..., :3] <= .04045, im[..., :3] / 12.92, ((im[..., :3].clip(0) + .055) / 1.055) ** 2.4) / np.maximum(im[..., 3:4], .02); col[sl] = col[sl] * (1 - a[..., None]) + lin.clip(0, 1) * .82 * a[..., None]; rough[sl] = rough[sl] * (1 - a) + .72 * a
    # grime: forearms, cuffs, elbows, hems, front edges; stains with an edge; dust on what faces up
    arm = clip01((np.abs(x) - .40) / .16) * (part == 0); hem = clip01((1.02 - z) / .07); el = M("patch") * .5; blot = clip01(.45 + .8 * n2 + .5 * n4); dirt = clip01(.50 * arm * blot + .45 * hem * blot + .35 * el * blot + .22 * clip01(n1 * 1.2 - .35)); dc = np.array((.110, .088, .064), np.float32); d_ = .50 * dirt[..., None]; col = col * (1 - d_) + dc * d_ * (.75 + .5 * clip01(.5 + n3))[..., None]
    ring = np.exp(-((n2 - .95) / .10) ** 2) * clip01(n1 + .4); col *= (1 - .25 * ring)[..., None]; rough = clip01(rough + .03 * dirt - .06 * clip01(n2 - 1.1)); return col.clip(0, 1), alpha, rough, metal, ao


# ================================================================ steps
def draw():
    B, BB, BC, S2 = tools(); import cv2; t = time.time(); f = f"{SRC}/puff.npz"
    if os.path.exists(f): os.remove(f)
    s = S2(PARTS, 4096); s.decals = []; draw_jacket(s); draw_vestw(s); draw_vesth(s); s.finish(); np.save(f"{TMP}/gp_h.npy", s.h); np.save(f"{TMP}/gp_big.npy", s.big); np.savez(f"{TMP}/gp_masks.npz", **{k: np.round(np.clip(v, 0, 1) * 255).astype(np.uint8) for k, v in s.mask.items()}); np.save(f"{TMP}/decals.npy", np.array([(a.start, a.stop, b.start, b.stop, im) for (a, b), im in s.decals], dtype=object), allow_pickle=True)
    flat = sum((v * s.mask[k] for k, v in (("pocket", 1.), ("patch", .7), ("suede", .5), ("refl", .35)) if k in s.mask), np.zeros((s.N, s.N), np.float32)).clip(0, 1); flat = s.fill(cv2.GaussianBlur(flat, (0, 0), 14)); puff = {}
    for n in s.names: d = s.parts[n]["d"]; puff[n + "_S"] = s.points(n, flat).astype(np.float32); v = s.points(n, s.big); puff[n + "_X"] = v.astype(np.float32); G, Q = d["G"], d["Q"]; S = G.shape[1] - 1; c = np.stack([G[:, 0, 0], G[:, 0, S], G[:, S, S], G[:, S, 0]], 1); u = np.zeros(len(d["P"])); k = np.zeros(len(d["P"])); np.add.at(u, Q.reshape(-1), v[c.reshape(-1)]); np.add.at(k, Q.reshape(-1), 1); puff[n + "_P"] = (u / np.maximum(k, 1)).astype(np.float32); print(f"  {n}: padding up to {v.max() * 1000:.1f} mm", flush=True)
    np.savez_compressed(f, **puff); print(f"drawn in {time.time() - t:.0f} s", flush=True)


def low():
    B, BB, BC, S2 = tools(); out = {}
    for n in PARTS: V, F, uv = BB.low_mesh(n); f = BB.data(n)["fit"]; out.update({f"{n}_V": V, f"{n}_F": F, f"{n}_uv": uv}); print(f"  {n}: {len(F)} triangles, distance to the fine surface {f[0] * 1000:.2f} mm (99 %: {f[1] * 1000:.1f} mm)", flush=True)
    np.savez(f"{TMP}/low_in.npz", **out)


def bake():
    """Occlusion of the fine cloth (rays.py), then the textures."""
    B, BB, BC, S2 = tools(); import rays, base_cloth as C; t = time.time(); out = {}; tri = lambda q: np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    fr = dict(np.load(f"{TMP}/low_in.npz")); fr.update(np.load(f"{TMP}/low_fr.npz")); np.savez(f"{SRC}/frames.npz", **{k: v.astype(np.float32) if v.dtype.kind == "f" else v for k, v in fr.items()})
    for n in PARTS:
        d = BB.data(n); X = d["XP"]; q = C.quads_of(d["G"]); parts = [(X, q)] + ([] if n == "jacket" else [(BB.data("jacket")["XP"], C.quads_of(BB.data("jacket")["G"]))]); V = np.concatenate([p[0] for p in parts]); F = np.concatenate([tri(p[1]) + k for p, k in zip(parts, np.r_[0, np.cumsum([len(p[0]) for p in parts])[:-1]].astype(int))]); a = rays.Rays(V, F).occlusion(X, d["NX"], 56, .16, bias=8e-4); a = BB.calm(np.repeat(a[:, None], 3, 1), d["G"], np.ones(len(X)), 2)[:, 0]; out[n] = a.astype(np.float32); print(f"  occlusion {n}: mean {a.mean():.2f}, {time.time() - t:.0f} s", flush=True)
    np.savez_compressed(f"{SRC}/ao.npz", **out); BC.relief_gp = relief_gp; BC.color_gp = color_gp; dc = [((slice(a, b), slice(c, d)), im) for a, b, c, d, im in np.load(f"{TMP}/decals.npy", allow_pickle=True)]
    class S3(S2):
        def __init__(s, *a, **k): super().__init__(*a, **k); s.decals = dc
    B.Sheet = S3; BC.bake(["gp"])


def tiles(n=512):
    """gp_duck_n: heavy canvas, 40 mm square, 40 threads each way, uneven like real duck."""
    import base_color as BC
    y, x = np.mgrid[0:n, 0:n] / n; m = .040 / n; T = 40; wn = BC.wrap_noise; u, v = x * T + .14 * wn(n, 40, 31), y * T + .14 * wn(n, 40, 32); over = (np.floor(u) + np.floor(v)) % 2; a, b = np.abs(np.sin(np.pi * u)) ** .6, np.abs(np.sin(np.pi * v)) ** .6; h = np.where(over > .5, a * (.60 + .40 * np.sin(np.pi * (v % 1))), b * (.60 + .40 * np.sin(np.pi * (u % 1)))) * .000105
    r = np.random.RandomState(4); tu, tv = np.repeat(r.uniform(.72, 1.25, T), 1), r.uniform(.72, 1.25, T); h *= np.where(over > .5, tu[np.floor(u).astype(int) % T], tv[np.floor(v).astype(int) % T]); h += .000030 * wn(n, 6, 33) + .000040 * wn(n, 70, 34); BC.tile_n(h, m).save(f"{BC.TEX}/gp_duck_n.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "tiles" in a: tiles()
    if "vests" in a: vests()
    if "draw" in a: draw()
    if "low" in a: low()
    if "bake" in a: bake()
