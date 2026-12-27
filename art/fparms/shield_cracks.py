"""Black Friday - what bullets do to the riot shield: cracks in its window and bulges in its lining in two steps (from 60 and from 25 percent of what it can take), and the shield in pieces when it breaks.
Everything is in the axes of data/mesh/shield_riot.bfm and is drawn with the same matrix (src/client/viewmodel_shield.cpp, src/client/characters_shield.cpp).
Run: ~/gen3d/.venv/bin/python -B art/fparms/shield_cracks.py [paint] [mesh] [bits]        (20 seconds; data/mesh/fp_shield_crack{1,2}.bfm, fp_shield_bit{1..4}.bfm, art/out/tex/fp_crack_a.png: 1024, upper half = first step)
Millimetres: x to the right of the player, y up, z towards him. One half of the sheet shows 364 x 182 mm, the window and a little of its seal."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bfread as BR, bfwrite as BW, shield
OUT = os.environ.get("BF_TEX", os.path.normpath(os.path.join(HERE, "..", "out", "tex")))
W_MM, H_MM, MID = 364.0, 182.0, (0.0, 514.0); W, H, K = 1024, 512, 3; PX = W * K / W_MM                 # K: drawn this many times larger, then averaged


# ---------------------------------------------------------------------------------------------- the cracks
class Pane:
    """One window: colour and cover, painted over each other. Places in millimetres from the middle of the window, y up."""
    def __init__(o, seed): o.r = np.random.default_rng(seed); o.c = np.zeros((H * K, W * K, 3), np.float32); o.a = np.zeros((H * K, W * K), np.float32); o.lines = []
    def px(o, p): p = np.asarray(p, float); return np.stack([(p[..., 0] + W_MM / 2) * PX, (H_MM / 2 - p[..., 1]) * PX], -1)
    def over(o, a, col): a = np.clip(a, 0, 1)[..., None]; o.c = np.asarray(col, np.float32) * a + o.c * (1 - a); o.a = a[..., 0] + o.a * (1 - a[..., 0])
    def stroke(o, P, wide, strong, thin=.35, soft=.35):
        """A crack: as wide as `wide` mm at its beginning, thinner and weaker towards its end."""
        o.lines.append((np.asarray(P, float), wide, strong, thin, soft))
    def draw_lines(o, shift, grow, power):
        import cv2; L = np.zeros((H * K, W * K), np.float32)
        for P, wide, strong, thin, soft in o.lines:
            q = o.px(P + np.asarray(shift)); n = len(q) - 1
            for i in range(n):
                f = i / max(n, 1); w = max(1, int(round((wide * (1 - (1 - thin) * f) + grow) * PX))); v = strong * (1 - (1 - soft) * f) * power; a, b = (tuple(int(round(x * 16)) for x in q[j]) for j in (i, i + 1)); cv2.line(L, a, b, float(max(v, 0)), w, cv2.LINE_AA, 4)
        return L
    def wander(o, p, d, far, rough=.055, step=7.0):
        """A line that runs `far` mm from p in the direction d and bends a little at every step."""
        n = max(2, int(far / step)); P = [np.asarray(p, float)]; a = np.arctan2(d[1], d[0])
        for i in range(n): a += o.r.normal(0, rough); P.append(P[-1] + np.array([np.cos(a), np.sin(a)]) * far / n * o.r.uniform(.7, 1.3))
        return np.array(P)
    def cell(o, poly, a, bright):
        """A splinter that lies a little askew: milky."""
        import cv2; q = np.round(o.px(poly)).astype(np.int32); x0, y0 = np.clip(q.min(0) - 2, 0, (W * K, H * K)); x1, y1 = np.clip(q.max(0) + 3, 0, (W * K, H * K))
        if x1 <= x0 or y1 <= y0: return
        L = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(L, [q - (x0, y0)], 255, cv2.LINE_AA); s = np.s_[y0:y1, x0:x1]; k = (L.astype(np.float32) / 255 * a); o.c[s] = np.array((bright, bright * 1.03, bright * 1.03), np.float32) * k[..., None] + o.c[s] * (1 - k[..., None]); o.a[s] = k + o.a[s] * (1 - k)
    def impact(o, c, reach, rays, crush, rings=5, milky=.5):
        """Where a bullet was stopped: a white crushed spot, rays that fork, broken rings between them."""
        c = np.asarray(c, float); r = o.r; ang = np.sort((np.arange(rays) + r.uniform(-.34, .34, rays)) * 2 * np.pi / rays); far = reach * r.uniform(.45, 1.15, rays) * r.choice([1, 1, 1.5], rays); R = []
        for a, f in zip(ang, far):
            P = o.wander(c + crush * .35 * np.array([np.cos(a), np.sin(a)]), (np.cos(a), np.sin(a)), f); R.append(P); o.stroke(P, 1.05, .95)
            if r.random() < .6 and len(P) > 5: j = int(r.integers(2, len(P) - 2)); d = P[j + 1] - P[j]; t = np.arctan2(d[1], d[0]) + r.choice([-1, 1]) * r.uniform(.3, .75); o.stroke(o.wander(P[j], (np.cos(t), np.sin(t)), f * r.uniform(.2, .5)), .55, .7)
        def on(P, rad): d = np.linalg.norm(P - c, axis=1); return None if d.max() < rad else np.array([np.interp(rad, d, P[:, 0]), np.interp(rad, d, P[:, 1])])
        rad = crush * 1.25; last = crush * .6
        for k in range(rings):
            for i in range(rays):
                j = (i + 1) % rays; m = rad * r.uniform(.86, 1.14, 2); p, q = on(R[i], m[0]), on(R[j], m[1])
                if p is None or q is None: continue
                if r.random() < 1.05 - .13 * k: mid = (p + q) / 2; mid = c + (mid - c) * r.uniform(.93, 1.0); o.stroke([p, mid, q], .62, .8, .9, .9)
                if r.random() < milky * (1 - k / (rings + 1)): p0, q0 = on(R[i], last), on(R[j], last); o.cell([p, q, q0, p0], r.uniform(.05, .34) * (1 - .12 * k), r.uniform(.45, .8)) if p0 is not None and q0 is not None else None
            last = rad; rad *= r.uniform(1.45, 1.75)
        o.spots.append((c, crush))
    def craze(o, n, near, strong, milky):
        """The whole pane in pieces that still hold together: cells, small ones near the hits."""
        from scipy.spatial import Voronoi
        r = o.r; pts = []; tries = 0
        while len(pts) < n and tries < 90000:
            tries += 1; p = np.array([r.uniform(-W_MM / 2 - 12, W_MM / 2 + 12), r.uniform(-H_MM / 2 - 12, H_MM / 2 + 12)]); d = min(np.linalg.norm(p - c) for c, _ in o.spots); want = 4.5 + near * d ** .92
            if all(abs(p[0] - q[0]) > want or np.hypot(*(p - q)) > want for q in pts): pts.append(p)
        v = Voronoi(np.array(pts))
        for i, reg in enumerate(v.point_region):
            g = v.regions[reg]
            if g and -1 not in g and r.random() < milky: d = min(np.linalg.norm(pts[i] - c) for c, _ in o.spots); o.cell(v.vertices[g], r.uniform(.04, .40) * np.clip(1.35 - d / 95, .25, 1), r.uniform(.4, .8))
        for a, b in v.ridge_vertices:
            if a < 0 or b < 0: continue
            p, q = v.vertices[a], v.vertices[b]; d = min(np.linalg.norm((p + q) / 2 - c) for c, _ in o.spots)
            if np.hypot(*(p - q)) < 90 and r.random() < np.clip(1.25 - d / 150, .35, 1): m = (p + q) / 2 + r.normal(0, .5, 2); o.stroke([p, m, q], .62, strong * r.uniform(.5, 1), 1, 1)
    def crushed(o):
        """The white spots themselves: glass dust in facets, a dark pit with a bright rim in the middle."""
        import cv2; Y, X = np.mgrid[0:H * K, 0:W * K].astype(np.float32); x, y = X / PX - W_MM / 2, H_MM / 2 - Y / PX; r = o.r
        def grain(mm): g = r.random((int(H_MM / mm) + 2, int(W_MM / mm) + 2)).astype(np.float32); return cv2.warpAffine(g, np.array([[mm * PX, 0, 0], [0, mm * PX, 0]], np.float32), (W * K, H * K), flags=cv2.INTER_NEAREST)
        fine, mid = grain(1.1), grain(2.7)
        for c, k in o.spots:
            t = np.arctan2(y - c[1], x - c[0]); d = np.hypot(x - c[0], y - c[1]) * (1 + .16 * np.sin(3 * t + c[0]) + .10 * np.sin(7 * t + c[1])); o.over(np.clip(1.25 - d / k, 0, 1) * (.62 + .38 * mid), (.62 + .3 * fine)[..., None] * np.array([1, 1.02, 1.02])); o.over(np.clip(1 - d / (k * 3.6), 0, 1) ** 1.5 * (.10 + .34 * mid * fine), (.72, .75, .75))
            pit = np.clip((k * .36 - d) / 1.0, 0, 1); rim = np.exp(-((d - k * .40) / .9) ** 2); o.over(rim * .9, (.9, .92, .92)); o.over(pit * .93, (.045, .047, .05))
    def done(o):
        import cv2; dark = o.draw_lines((.55, -.55), .35, .55); o.over(dark, (.05, .055, .06)); o.over(o.draw_lines((0, 0), 0, 1), (.80, .84, .84)); o.crushed(); a = cv2.resize(o.a, (W, H), interpolation=cv2.INTER_AREA); c = cv2.resize(o.c, (W, H), interpolation=cv2.INTER_AREA); far = a[..., None] > .004
        return np.where(far, c / np.maximum(a, .004)[..., None], .6), np.clip(a, 0, .97)


def paint():
    import cv2
    one = Pane(4); one.spots = []; one.impact((62, -14), 118, 17, 9.0, 5, .55); one.impact((-96, 33), 64, 11, 5.5, 3, .35); one.stroke(one.wander((62, -14), (.35, 1), 118), .9, .85); one.stroke(one.wander((-96, 33), (1, -.42), 150, .08), .7, .6)
    two = Pane(9); two.spots = []
    for c, reach, rays, crush, rings in (((62, -14), 150, 19, 11.5, 5), ((-96, 33), 120, 15, 9.0, 4), ((-24, -38), 120, 16, 10.0, 4), ((126, 41), 90, 13, 8.0, 4), ((12, 52), 70, 12, 6.5, 3), ((-141, -46), 80, 12, 7.5, 3)): two.impact(c, reach, rays, crush, rings, .42)
    two.craze(620, .145, .72, .55)
    C, A = zip(*(p.done() for p in (one, two))); C, A = np.concatenate(C), np.concatenate(A); g = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055); os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(f"{OUT}/fp_crack_a.png", np.dstack([np.clip(g(C[..., ::-1]) * 255 + .5, 0, 255), A * 255 + .5]).astype(np.uint8)); print("cover of the first and the second step", round(float(A[:H].mean()), 3), round(float(A[H:].mean()), 3))


# ---------------------------------------------------------------------------------------------- the sheets that carry them
def window():
    """The window of the real shield: depth of its inner side over x."""
    m = BR.mesh("shield_riot"); a, n = [(a, n) for k, a, n in m["sub"] if "visor" in k][0]; P = m["P"][np.unique(m["F"][a:a + n])]; xs = np.unique(np.round(P[:, 0])); z = np.array([P[np.abs(P[:, 0] - x) < 1.5, 2].max() for x in xs]); return xs, z, P.min(0), P.max(0)
def mesh():
    xs, z, lo, hi = window(); print("window", np.round(lo, 1), np.round(hi, 1))
    for step in (1, 2):
        X, Y = np.meshgrid(np.linspace(lo[0] + 1, hi[0] - 1, 17), np.linspace(hi[1] - 1, lo[1] + 1, 5)); Z = np.interp(X, xs, z) + 1.4; P = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(len(P)).reshape(X.shape); a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        uv = np.stack([(P[:, 0] - MID[0]) / W_MM + .5, ((MID[1] - P[:, 1]) / H_MM + .5 + (step - 1)) / 2], -1); N = np.zeros_like(P); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(N, F[:, k], n) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); k = len(P); assert N[:, 2].min() > 0
        BW.mesh(f"fp_shield_crack{step}", [(1e9, [dict(P=P * 1e-3, N=N, F=F, uv=uv[F], J=np.zeros((k, 4), np.uint8), W=np.tile([1.0, 0, 0, 0], (k, 1)), col=np.tile([1.0, .5, .5], (k, 1)), mats="fp_crack"), shield.dents(step)])])


if __name__ == "__main__":
    what = sys.argv[1:] or ["paint", "mesh", "bits"]
    if "paint" in what: paint()
    if "mesh" in what: mesh()
    if "bits" in what: import shield_bits; shield_bits.bits()
