"""Black Friday - the inner side of the riot shield as the player sees it from close up: a scuffed plastic lining, the rubber seal of the window with the nuts of its bolts, a foam pad with a strap, a label of the store and what the last owner stuck there.
It lies over the inner side of data/mesh/shield_riot.bfm (made by art/characters/gear_b) and is drawn with the same matrix, only in first person (src/client/viewmodel_shield.cpp). Everybody else sees the plain shield.
Run: ~/gen3d/.venv/bin/python -B art/fparms/shield.py [mesh] [paint], then art/fparms/shield_cracks.py          (half a minute; data/mesh/fp_shield.bfm and art/out/tex/fp_shield_{a,n,orm}.png, 1024)
Millimetres in the axes of the shield: x to the right of the player, y up, z towards him. `a` is the length along the curved surface from the middle; the texture shows a = -320..320 and y = 700..60 without any distortion."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bfread as BR, bfwrite as BW
SPAN = 640.0; A0, Y1 = -320.0, 700.0; WIN = (0.0, 514.0, 182.0, 96.0, 24.0)          # window: middle, half width and height, radius of the corners
PAD = (-77.0, 248.0, 165.0, 84.0, 26.0); STRAP_Y, STRAP_H = 252.0, 21.0; LABEL = (245.0, 520.0, 25.0, 66.0); PAPER = (196.0, 306.0, 41.0, 58.0, -4.0)          # middle, half width, half height, turn in degrees
along = lambda a: np.asarray(a, float) * .87 - 60.0                                   # the strap and its plates lie to the left, where nothing covers them
NUTS = ((-201, 632), (-68, 640), (68, 640), (201, 632), (-201, 396), (-68, 388), (68, 388), (201, 396), (-216, 514))
# The window is a hole, so its place in the picture is free: the paper, the label and four dents are painted there, finer than the rest. Left, top, width, height in 1/1024 of the picture
SPOT_PAPER = (235, 157, 199, 281); SPOT_LABEL = (437, 157, 107, 281); SPOT_DENT = ((547, 157, 119, 119), (669, 157, 119, 119), (547, 279, 119, 119), (669, 279, 119, 119))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Skin:
    """The inner surface of the real shield: depth and direction over x, and how wide it is at every height."""
    def __init__(o):
        m = BR.mesh("shield_riot"); s = [(a, n) for k, a, n in m["sub"] if k == "gb_hard"][0]; o.P, o.F = m["P"], m["F"][s[0]:s[0] + s[1]]; o.A, o.B, o.C = (o.P[o.F[:, i]] for i in range(3))
        x = np.linspace(-296, 296, 149); z = np.array([o.hit(v, 330.0) for v in x]); o.x, o.z = x, z; o.a = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; o.a -= np.interp(0, x, o.a)
    def hit(o, x, y):
        a, b, c = o.A[:, :2] - [x, y], o.B[:, :2] - [x, y], o.C[:, :2] - [x, y]; cr = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; w = np.stack([cr(b, c), cr(c, a), cr(a, b)], 1); s = w.sum(1); ok = (np.abs(s) > 1e-9) & ((w >= 0).all(1) | (w <= 0).all(1))
        return float(((w[ok] * np.stack([o.A[ok, 2], o.B[ok, 2], o.C[ok, 2]], 1)).sum(1) / s[ok]).max()) if ok.any() else np.nan
    def at(o, a, y, h):
        """Point `h` over the surface (towards the player) at length a and height y."""
        a = np.asarray(a, float); x = np.interp(a, o.a, o.x); z = np.interp(a, o.a, o.z); e = 6.0; t = np.stack([np.interp(a + e, o.a, o.x) - np.interp(a - e, o.a, o.x), 0 * a, np.interp(a + e, o.a, o.z) - np.interp(a - e, o.a, o.z)], -1); t = unit(t); n = np.stack([-t[..., 2], 0 * a, t[..., 0]], -1)
        return np.stack([x, np.broadcast_to(y, a.shape) * 1.0, z], -1) + n * np.asarray(h, float)[..., None]


def outline(y):
    """Half of the length of the lining at this height: 9 mm inside the rim, round at the upper corners."""
    top, r, w = 676.0, 70.0, 291.0; d = np.clip(y - (top - r), 0, r); return w - r + np.sqrt(np.maximum(r * r - d * d, 0))
def rounded(cx, cy, hw, hh, r, per=7, long=30.0):
    """Points round a rectangle with round corners, counter clockwise for the player."""
    out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(per + 1): t = np.radians(a0 + 90 * i / per); out.append((cx + sx * (hw - r) + r * np.cos(t), cy + sy * (hh - r) + r * np.sin(t)))
    q = []
    for i, p in enumerate(out):
        n = out[(i + 1) % len(out)]; k = max(1, int(np.ceil(np.hypot(n[0] - p[0], n[1] - p[1]) / long))); q += [(p[0] + (n[0] - p[0]) * j / k, p[1] + (n[1] - p[1]) * j / k) for j in range(k)]
    return np.array(q)


class Build:
    def __init__(o, skin): o.s = skin; o.P, o.F, o.U, o.C, o.n = [], [], [], [], 0
    def sheet(o, A, Y, H, wrap=False, ao=1.0, flip=False, uv=None):
        """A field of points (rows, columns) as skin: A length, Y height, H over the surface. Texture = the place on the shield."""
        A, Y, H = np.broadcast_arrays(*[np.asarray(v, float) for v in (A, Y, H)]); r, c = A.shape; P = o.s.at(A, Y, H).reshape(-1, 3); uv = np.stack([(A - A0) / SPAN, (Y1 - Y) / SPAN], -1).reshape(-1, 2) if uv is None else np.asarray(uv, float).reshape(-1, 2); i = np.arange(r * c).reshape(r, c); j = np.roll(i, -1, 1) if wrap else i[:, 1:]; k = i if wrap else i[:, :-1]
        a, b, d, e = k[:-1].ravel(), j[:-1].ravel(), j[1:].ravel(), k[1:].ravel(); F = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)]); F = F[:, ::-1] if flip else F
        o.P.append(P); o.F.append(F + o.n); o.U.append(uv); ao = np.asarray(ao, float); o.C.append((ao.ravel() if ao.size == r * c else np.broadcast_to(ao.reshape(-1, 1), (r, c)).ravel()).astype(float)); o.n += r * c
    def lid(o, ring_a, ring_y, h, mid, rows=2, ao=1.0):
        """Fills a ring of points towards its middle."""
        t = np.linspace(0, .999, rows + 1)[:, None]; A = ring_a[None] * (1 - t) + mid[0] * t; Y = ring_y[None] * (1 - t) + mid[1] * t; o.sheet(A, Y, np.full(A.shape, h) if np.ndim(h) == 0 else h, True, ao)
    def part(o):
        P, F, U, C = np.concatenate(o.P), np.concatenate(o.F), np.concatenate(o.U), np.concatenate(o.C); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); keep = np.linalg.norm(n, axis=1) > 1e-6; F, n = F[keep], n[keep]; N = np.zeros_like(P)
        for i in range(3): np.add.at(N, F[:, i], n)
        k = len(P); col = np.ones((k, 3)); col[:, 0] = C; col[:, 1] = .2; col[:, 2] = .5; return dict(P=P * 1e-3, N=unit(N), F=F, uv=U[F], J=np.zeros((k, 4), np.uint8), W=np.tile([1.0, 0, 0, 0], (k, 1)), col=col, mats="fp_shield")


def raised(b, ring, mid, steps, lids=3, ao=None):
    """A soft thing on the lining: rings (how far in, how high), then the lid. Ends of the rows go down into the lining."""
    c = np.array(mid[:2]); d = ring - c; r = np.linalg.norm(d, axis=1, keepdims=True); A, Y, H = [], [], []
    for inwards, h in steps: q = c + d * np.maximum(0, 1 - inwards / r); A.append(q[:, 0]); Y.append(q[:, 1]); H.append(np.full(len(q), h))
    b.sheet(np.array(A), np.array(Y), np.array(H), True, np.repeat(ao if ao is not None else np.linspace(.45, 1, len(steps)), len(ring))); b.lid(A[-1], Y[-1], steps[-1][1], c, lids)


def mesh():
    s = Skin(); b = Build(s); cx, cy, hw, hh, r = WIN; top = 676.0
    # the lining in four fields round the window
    ys = np.unique(np.r_[np.linspace(90, cy - hh, 5), np.linspace(cy - hh, cy + hh, 4), np.linspace(cy + hh, 606, 2)]); hi = 606 + 70 * np.sin(np.radians(np.linspace(0, 90, 9))); h0 = 1.0
    def field(ys, lo, up, n): Y = np.array(ys)[:, None]; L = np.array([lo(y) for y in ys])[:, None]; R = np.array([up(y) for y in ys])[:, None]; t = np.linspace(0, 1, n)[None]; b.sheet(L + (R - L) * t, np.broadcast_to(Y, (len(ys), n)), np.full((len(ys), n), h0))
    low = [y for y in ys if y <= cy - hh]; mid = [y for y in ys if cy - hh <= y <= cy + hh]; up = [y for y in ys if y >= cy + hh and y < 606] + list(hi)
    field(low, lambda y: -outline(y), outline, 25); field(up, lambda y: -outline(y), outline, 25); field(mid, lambda y: -outline(y), lambda y: cx - hw, 6); field(mid, lambda y: cx + hw, outline, 6)
    # a bead of rubber round the lining
    q = [(-outline(y), y) for y in np.r_[90, ys[(ys > 90) & (ys < 606)], hi]]; q = np.array(q + [(a, top) for a in np.linspace(-221, 221, 13)[1:-1]] + [(-a, y) for a, y in q[::-1]]); d = np.gradient(q, axis=0); n = unit(np.stack([-d[:, 1], d[:, 0]], 1)) * -1; prof = [(-5, .2), (-4, 3.2), (-.5, 4.4), (3, 3.4), (4.5, .8)]
    b.sheet(np.array([q[:, 0] + n[:, 0] * -i for i, _ in prof]), np.array([q[:, 1] + n[:, 1] * -i for i, _ in prof]), np.array([np.full(len(q), h) for _, h in prof]), False, np.repeat([.5, .9, 1, .9, .55], len(q)))
    # the seal of the window: covers the square corners of the hole
    ring = rounded(cx, cy, hw + 7, hh + 7, r + 7, 6, 26); c = np.array([cx, cy]); path = [rounded(cx, cy, hw + 7 + k, hh + 7 + k, r + 7 + k, 6, 26) for k in (9, 7.5, 2, -5, -11, -13)]; n0 = min(len(p) for p in path); ring = [p if len(p) == n0 else p[np.linspace(0, len(p) - 1e-6, n0, endpoint=False).astype(int)] for p in path]
    b.sheet(np.array([p[:, 0] for p in ring]), np.array([p[:, 1] for p in ring]), np.array([np.full(n0, h) for h in (.6, 5.0, 6.6, 6.2, 3.6, -7.0)]), True, np.repeat([.5, .9, 1, .95, .7, .3], n0))
    # nuts on washers, right behind the bolts of the frame
    for k, (x, y) in enumerate(NUTS):
        a = float(x); t = np.radians(np.arange(16) * 22.5 + 7 * k); w = np.stack([np.cos(t), np.sin(t)], 1); hexa = np.radians(np.arange(6) * 60 + 11 + 23 * k); v = np.stack([np.cos(hexa), np.sin(hexa)], 1); rings = [(10.2, 1.0), (10.0, 2.4), (9.2, 2.6)]
        b.sheet(np.array([a + w[:, 0] * i for i, _ in rings]), np.array([y + w[:, 1] * i for i, _ in rings]), np.array([np.full(16, h) for _, h in rings]), True, np.repeat([.5, .9, 1], 16)); b.lid(a + w[:, 0] * 9.2, y + w[:, 1] * 9.2, 2.6, (a, y), 1, .8)
        for i in range(6): p, e = v[i], v[(i + 1) % 6]; b.sheet(np.array([[a + p[0] * 6.4, a + e[0] * 6.4]] * 2 + [[a + p[0] * 5.6, a + e[0] * 5.6]]), np.array([[y + p[1] * 6.4, y + e[1] * 6.4]] * 2 + [[y + p[1] * 5.6, y + e[1] * 5.6]]), np.array([[2.5, 2.5], [6.6, 6.6], [7.4, 7.4]]))
        b.lid(a + v[:, 0] * 5.6, y + v[:, 1] * 5.6, 7.4, (a, y), 1); t = t[::2]; w = np.stack([np.cos(t), np.sin(t)], 1); b.sheet(np.array([a + w[:, 0] * 3.0, a + w[:, 0] * 3.0]), np.array([y + w[:, 1] * 3.0] * 2), np.array([np.full(8, 7.3), np.full(8, 9.4)]), True); b.lid(a + w[:, 0] * 3.0, y + w[:, 1] * 3.0, 9.4, (a, y), 1)
    # foam pad, strap over it with a plate at both ends, a paper and a label
    raised(b, rounded(*PAD, 5, 34), PAD, [(0, .8), (.8, 7.5), (3.2, 11.5), (8, 13.5), (17, 14.0)], 4, np.array([.4, .7, .9, 1, 1]))
    a = np.r_[-262, -256, -240, -224, np.linspace(-200, 160, 20), 184, 200, 216, 222]; over = 1.6 + 14.2 * np.clip((a + 222) / 14, 0, 1) * np.clip((186 - a) / 14, 0, 1) + 2.4 * np.sin(np.clip((a + 210) / 380, 0, 1) * np.pi); y = STRAP_Y - 3.0 * np.sin(np.clip((a + 210) / 380, 0, 1) * np.pi)
    b.sheet(np.stack([along(a)] * 6), np.stack([y + k for k in (-STRAP_H, -STRAP_H, -STRAP_H + 1.5, STRAP_H - 1.5, STRAP_H, STRAP_H)]), np.stack([over - 1.4, over + .8, over + 1.5, over + 1.5, over + .8, over - 1.4]), False, np.repeat([.4, .85, 1, 1, .85, .4], len(a)))
    for m in along((-244.0, 206.0)): raised(b, rounded(m, STRAP_Y, 11, 27, 5, 3, 60), (m, STRAP_Y), [(0, 3.0), (.3, 5.2), (1.5, 5.9)], 1, np.array([.6, 1, 1]))
    for (cx_, cy_, w, h, turn), lift, bow, (u0, v0, uw, vh) in ((PAPER, 1.7, 2.6, SPOT_PAPER), ((*LABEL, 0.0), 1.35, 0.0, SPOT_LABEL)):
        t = np.radians(turn); X, Y = np.meshgrid(np.linspace(-w, w, 7), np.linspace(-h, h, 11)); e = np.maximum(np.abs(X) / w, np.abs(Y) / h) ** 6; curl = bow * (np.sin(Y / h * 2.2 + 1) * .4 + .5 * (X / w) ** 2) * (1 - .3 * e) + (6.0 * np.clip((X / w - Y / h) / 2 - .45, 0, 1) if bow else 0)
        b.sheet(cx_ + X * np.cos(t) - Y * np.sin(t), cy_ + X * np.sin(t) + Y * np.cos(t), lift + np.maximum(curl, 0), False, uv=np.stack([(u0 + (X / w + 1) / 2 * uw) / 1024, (v0 + (1 - Y / h) / 2 * vh) / 1024], -1))
    BW.mesh("fp_shield", [(1e9, [b.part()])]); print("length at the edge", round(float(s.a[-1])))
    return s


# Where bullets have pushed the plate in: middle, size, which of the four pictures, turned by (degrees). The first two belong to both steps
DENTS = ((250, 420, 1.0, 0, 0), (138, 653, .84, 2, 40), (124, 373, .98, 1, 15), (262, 624, .92, 3, 70), (192, 204, 1.0, 2, 160), (-132, 372, .95, 0, 200))
def dents(step):
    """The bulges on the lining as one part of a mesh."""
    b = Build(Skin()); t = np.linspace(0, 2 * np.pi, 25)[:-1]
    for a, y, size, k, turn in DENTS[:2 if step == 1 else 6]:
        rr = np.array([24.0, 22.0, 18.0, 13.5, 9.0, 5.0, 1.6, .02]); hh = .8 + 7.2 * (1 - (rr / 24) ** 2) ** 1.6 - (1.6 * np.clip(1 - rr / 6, 0, 1) if k in (1, 3) else 0); A = np.cos(t)[None] * rr[:, None]; Y = np.sin(t)[None] * rr[:, None]; q = np.radians(turn); x0, y0, w, h = SPOT_DENT[k]
        U = (A * np.cos(q) - Y * np.sin(q)) / 25; V = (A * np.sin(q) + Y * np.cos(q)) / 25; b.sheet(a + A * size, y + Y * size, np.repeat(hh[:, None], 24, 1) * size, True, uv=np.stack([(x0 + (U + 1) / 2 * w) / 1024, (y0 + (1 - V) / 2 * h) / 1024], -1))
    return b.part()


if __name__ == "__main__":
    what = sys.argv[1:] or ["mesh", "paint"]
    if "mesh" in what: mesh()
    if "paint" in what: import shield_paint; shield_paint.paint()
