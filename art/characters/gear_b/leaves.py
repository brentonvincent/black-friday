"""gear_b: draws the pictures of the Marksman's ghillie suit, all by script (helper Python, processor only, about half a minute):
  gb_leaf   1024, cut out: 4 x 4 cells, everything hangs from the middle of the upper border. Rows: plastic ivy and maple twigs, cut camo netting, burlap threads, plastic fern, grass and dry leaves
  gb_net    512, cut out, repeats: knotted camo netting from the garden center, one tile = 0.16 m
    <venv python> art/characters/gear_b/leaves.py      then: build/tools/bfcook art/out/tex data/tex gb_leaf  (and gb_net)"""
import math, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "..", "out", "tex"); N = 2048; C = N // 4; rng = np.random.default_rng(24)
lin = lambda c: np.array([(v / 255 / 12.92 if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c], np.float32)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)


def noise(n, cell, seed, octaves=4, wrap=False):
    """Soft noise 0..1."""
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); w = 1.; t = 0
    for k in range(octaves):
        m = max(2, int(round(n / cell * 2 ** k))); g = r.random((m, m)).astype(np.float32)
        if wrap: g = np.pad(g, 2, mode="wrap"); s = n / m; a = cv2.resize(g, (int(round(s * (m + 4))),) * 2, interpolation=cv2.INTER_CUBIC); q = int(round(2 * s)); a = a[q:q + n, q:q + n]
        else: a = cv2.resize(g, (n, n), interpolation=cv2.INTER_CUBIC)
        o += a * w; t += w; w *= .5
    return np.clip(o / t, 0, 1)


class Sheet:
    def __init__(s, n): s.n = n; s.a = np.zeros((n, n), np.float32); s.col = np.zeros((n, n, 3), np.float32); s.col[:] = lin((58, 66, 34)); s.h = np.zeros((n, n), np.float32); s.r = np.full((n, n), .8, np.float32); s.ao = np.ones((n, n), np.float32); s.g = noise(n, 90, 1); s.f = noise(n, 10, 2)
    def put(s, box, mask, col, height, rough, lift):
        """Lays a piece on what is there: mask, color, height above its own plane, roughness; lift = how far it lies above the last one (casts a soft shadow)."""
        x0, y0, x1, y1 = box; S = (slice(y0, y1), slice(x0, x1)); m = np.clip(mask, 0, 1)[..., None]; sh = cv2.GaussianBlur(np.clip(mask, 0, 1), (0, 0), 9); s.ao[S] *= 1 - .55 * sh * (1 - m[..., 0]); s.ao[S] = s.ao[S] * (1 - m[..., 0]) + m[..., 0]; s.col[S] = s.col[S] * (1 - m) + col * m; k = mask > .5; s.h[S] = np.where(k, height + lift, s.h[S]); s.r[S] = s.r[S] * (1 - m[..., 0]) + rough * m[..., 0]; s.a[S] = np.maximum(s.a[S], np.clip(mask, 0, 1))


IVY = [(0, 0), (.10, -.10), (.30, -.18), (.52, -.10), (.44, .06), (.62, .16), (.86, .30), (.58, .36), (.38, .40), (.42, .58), (.30, .74), (.16, .82), (0, 1.12)]
MAPLE = [(0, 0), (.14, -.04), (.40, -.16), (.34, -.02), (.56, .02), (.50, .12), (.84, .22), (.96, .40), (.74, .40), (.80, .54), (.54, .46), (.36, .44), (.44, .60), (.34, .62), (.40, .86), (.24, .80), (.20, .94), (.10, .88), (0, 1.18)]
OVAL = [(0, 0), (.14, .06), (.28, .24), (.33, .46), (.28, .70), (.16, .90), (0, 1.08)]
VEINS = dict(ivy=[(0, 1.02), (.70, .28), (.40, -.08), (.30, .66)], maple=[(0, 1.08), (.86, .36), (.38, -.10), (.36, .78)], oval=[(0, 1.0), (.27, .42), (.27, .62), (.22, .24), (.18, .82)])


def leaf(S, at, L, ang, shape, col, rough, lift, cell):
    """One molded plastic leaf: stem at `at`, length L pixels, ang = degrees from straight down."""
    pts = dict(ivy=IVY, maple=MAPLE, oval=OVAL)[shape]; P = np.array(pts + [(-x, y) for x, y in pts[-2:0:-1]], float); P = P * (1 + rng.normal(0, .035, P.shape)); P[:, 0] *= rng.uniform(.78, 1.05); P[:, 0] += .10 * rng.normal() * P[:, 1] ** 2; a = math.radians(ang); R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); T = lambda q: np.asarray(q, float) @ R.T * L + at
    # smooth outline with points at the lobes
    Q = T(P); n = len(Q); fine = []
    for i in range(n):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[(i + 1) % n], Q[(i + 2) % n]
        for t in np.linspace(0, 1, 7)[:-1]: fine.append(((1 - t) * p1 + t * p2) + .22 * t * (1 - t) * ((p1 - p0) * (1 - t) + (p2 - p3) * t))
    x0, y0, x1, y1 = cell; lo = np.maximum(np.floor(np.min(fine, 0)).astype(int) - 4, (x0, y0)); hi = np.minimum(np.ceil(np.max(fine, 0)).astype(int) + 4, (x1, y1))
    if (hi - lo).min() < 8: return
    W, H = hi - lo; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round((np.array(fine) - lo) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255; vd = np.full((H, W), 1e6, np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); base = T((0, .02)) - lo; vm = np.zeros((H, W), np.uint8)
    for vx, vy in VEINS[shape]:
        for sx in ((1, -1) if vx else (1,)):
            e = T((vx * sx, vy)) - lo; b = base if shape != "oval" or not vx else T((0, vy - .26)) - lo; d = e - b; t = np.clip(((xx - b[0]) * d[0] + (yy - b[1]) * d[1]) / (d @ d + 1e-6), 0, 1); vd = np.minimum(vd, np.hypot(xx - b[0] - d[0] * t, yy - b[1] - d[1] * t) + t * 1.2)
            for u in (.35, .55, .75):                                   # side veins
                q = b + d * u; w = np.array((-d[1], d[0])) / (np.linalg.norm(d) + 1e-6)
                for g in (1, -1): cv2.line(vm, tuple(np.round((q) * 16).astype(int).tolist()), tuple(np.round((q + (w * g * .8 + d / (np.linalg.norm(d) + 1e-6) * .6) * L * .13) * 16).astype(int).tolist()), 255, 1, cv2.LINE_AA, 4)
    ed = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); vein = np.exp(-(vd / 1.9) ** 2); sv = cv2.GaussianBlur(vm.astype(np.float32) / 255, (0, 0), .8); puff = 1 - np.exp(-vd / (L * .075)); hh = puff * L * .040 * (1 - np.exp(-ed / (L * .06))) - np.exp(-ed / 3.0) * 1.5 + vein * 1.6 + sv * .8; sl = (S.g[lo[1]:hi[1], lo[0]:hi[0]] - .5)
    c = lin(col) * rng.uniform(.80, 1.18); k = c[None, None] * (1 + .55 * vein + .25 * sv + .9 * sl + .25 * (S.f[lo[1]:hi[1], lo[0]:hi[0]] - .5))[..., None]; pale = np.exp(-ed / 2.2)[..., None] * .35; k = k * (1 - pale) + np.array((.20, .20, .10), np.float32) * pale; k = k * (.80 + .20 * np.clip(ed / (L * .10), 0, 1))[..., None]
    S.put((lo[0], lo[1], hi[0], hi[1]), m, k, hh, rough + .16 * (S.f[lo[1]:hi[1], lo[0]:hi[0]] - .5) + .15 * sv, lift)


def line(S, pts, w, col, rough, lift, cell, taper=.35, twist=0.):
    """Thread, blade or stem along points."""
    x0, y0, x1, y1 = cell; P = np.array(pts, float); lo = np.maximum(np.floor(P.min(0)).astype(int) - int(w) - 3, (x0, y0)); hi = np.minimum(np.ceil(P.max(0)).astype(int) + int(w) + 3, (x1, y1))
    if (hi - lo).min() < 2: return
    W, H = hi - lo; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); best = np.full((H, W), 1e6, np.float32); al = np.zeros((H, W), np.float32); wd = np.zeros((H, W), np.float32); n = len(P) - 1
    for i in range(n):
        a, b = P[i] - lo, P[i + 1] - lo; d = b - a; t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / (d @ d + 1e-6), 0, 1); q = np.hypot(xx - a[0] - d[0] * t, yy - a[1] - d[1] * t); k = q < best; best = np.where(k, q, best); al = np.where(k, i + t, al)
    ww = w * (1 - (1 - taper) * (al / n) ** 1.5) / 2; m = np.clip(ww - best + .5, 0, 1); prof = np.sqrt(np.clip(1 - (best / np.maximum(ww, .3)) ** 2, 0, 1)); tw = np.sin(al * 26 + best * 1.4) * twist; c = lin(col) * rng.uniform(.75, 1.25); sl = S.g[lo[1]:hi[1], lo[0]:hi[0]] - .5
    S.put((lo[0], lo[1], hi[0], hi[1]), m, c[None, None] * (.65 + .45 * prof + .15 * tw + .6 * sl)[..., None], prof * w * .32 + tw, rough, lift)


def rag(S, at, L, W, ang, col, lift, cell):
    """Piece of camo netting: a strip of thin fabric with curved cuts, so that it hangs open like leaves."""
    a = math.radians(ang); R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); x0, y0, x1, y1 = cell; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); q = np.stack([xx - at[0], yy - at[1]], 2) @ R; u, v = q[..., 0], q[..., 1]; nz = S.g[y0:y1, x0:x1] - .5; e = W / 2 * (.75 + .5 * np.clip(np.sin(np.clip(v / L, 0, 1) * 3.1), 0, 1) ** .8) + nz * 34 + 5 * np.sin(v * .11 + ang); d = np.minimum(np.minimum(e - np.abs(u), v), L - v + nz * 60)
    pitch = W * .52; cut_ = np.full_like(u, 1e6)
    for sx in (-1, 1):                                                  # U-shaped cuts in two staggered rows
        cv = (np.floor((v + (sx > 0) * pitch / 2) / pitch) + .5) * pitch - (sx > 0) * pitch / 2; du, dv = u - sx * W * .23, v - cv; rr = np.hypot(du, dv * .9); arc = np.where(dv > -pitch * .10, np.abs(rr - pitch * .36), 1e6); cut_ = np.minimum(cut_, arc)
    m = np.clip(np.minimum(d, cut_ - 1.6) + .5, 0, 1); flap = np.exp(-(cut_ - 1.6).clip(0) / 9); fold = np.sin(u / W * 5 + nz * 7 + v * .012) * 3.4; c = lin(col) * rng.uniform(.8, 1.2); wv = np.sin(u * 1.9) * np.sin(v * 1.9); S.put((x0, y0, x1, y1), m, c[None, None] * (1 + .10 * wv + .35 * (fold / 3.4) * .5 + .8 * nz + .22 * flap)[..., None], fold + flap * 5 + wv * .22, .86, lift)


def atlas():
    S = Sheet(N); G = [(50, 72, 34), (62, 82, 40), (42, 62, 34), (76, 90, 48), (60, 72, 34)]; D = [(124, 96, 52), (104, 78, 44), (138, 112, 66)]; E = [(66, 72, 38), (84, 80, 48), (52, 62, 36), (98, 84, 56), (72, 58, 38)]
    for i in range(16):
        r, c = divmod(i, 4); cell = (c * C + 5, r * C + 5, (c + 1) * C - 5, (r + 1) * C - 5); ox, oy = c * C + C / 2, r * C + 8
        if r == 0:                                                     # twigs with leaves
            shp = ("ivy", "maple", "ivy", "oval")[c]; n = (7, 5, 9, 12)[c]; st = [(ox, oy)]
            for k in range(6): st.append((st[-1][0] + rng.normal(0, 14), st[-1][1] + C * .135))
            line(S, st, 7, (74, 66, 40), .55, 0, cell)
            for k in range(n): t = (k + .3) / n * 5.6; j = int(t); p = np.array(st[j]) * (1 - t + j) + np.array(st[j + 1]) * (t - j); L = C * ((.36, .47, .29, .25)[c] * rng.uniform(.8, 1.15)); sd = 1 if k % 2 else -1; an = sd * rng.uniform(28, 78) * (1 - .6 * (k == n - 1)); e = p + np.array((math.sin(math.radians(an)), math.cos(math.radians(an)))) * L * .22; line(S, [p, e], 3.6, (86, 92, 44), .5, k * 2, cell); leaf(S, e, L, an, shp, G[int(rng.integers(5))], .34, 6 + k * 3, cell)
        elif r == 1:
            for k in range((3, 4, 3, 5)[c]): rag(S, (ox + rng.normal(0, C * .13), oy + rng.uniform(0, C * .10)), C * rng.uniform(.62, .90), C * rng.uniform(.26, .40), rng.normal(0, 13), E[int(rng.integers(5))], 4 + k * 5, cell)
        elif r == 2:                                                   # burlap threads
            for k in range((46, 60, 40, 70)[c]):
                p = [(ox + rng.normal(0, C * .085), oy + rng.uniform(0, 14))]; dx = rng.normal(0, .16)
                for j in range(int(rng.integers(5, 9))): dx += rng.normal(0, .16); p.append((p[-1][0] + dx * C * .10, p[-1][1] + C * rng.uniform(.07, .115)))
                line(S, p, rng.uniform(3.4, 6.5), (E + D[:2])[int(rng.integers(7))], .92, k * .6, cell, .5, .5)
        else:
            if c == 0:                                                 # fern
                st = [(ox + 60 * math.sin(j * .3), oy + j * C * .118) for j in range(9)]; line(S, st, 7, (70, 82, 36), .45, 0, cell)
                for j in range(1, 27): t = j / 27 * 7.9; q = int(t); p = np.array(st[q]) * (1 - t + q) + np.array(st[q + 1]) * (t - q); L = C * .36 * math.sin(math.pi * (.18 + .80 * j / 27)) ** .8; [leaf(S, p, L, sd * rng.uniform(56, 72), "oval", G[j % 5], .38, 3 + j * .8, cell) for sd in (1, -1)]
            elif c == 1:                                               # plastic grass
                for k in range(34): a = rng.normal(0, .30); L = C * rng.uniform(.5, .92); b = rng.normal(0, .35); line(S, [(ox + rng.normal(0, 16) + math.sin(a) * L * t + b * L * .3 * t * t, oy + L * t * math.cos(a * t)) for t in np.linspace(0, 1, 7)], rng.uniform(7, 13), G[int(rng.integers(5))], .40, k, cell, .12)
            elif c == 2:                                               # dry leaves and twigs
                st = [(ox, oy), (ox - 14, oy + C * .3), (ox + 10, oy + C * .6), (ox - 6, oy + C * .85)]; line(S, st, 8, (84, 64, 40), .85, 0, cell)
                for k in range(8): t = (k + .4) / 8 * 2.9; j = int(t); p = np.array(st[j]) * (1 - t + j) + np.array(st[j + 1]) * (t - j); leaf(S, p, C * rng.uniform(.26, .40), (1 if k % 2 else -1) * rng.uniform(25, 85), ("maple", "oval", "ivy")[k % 3], D[k % 3], .72, 5 + k * 3, cell)
            else:                                                      # a bit of everything
                for k in range(26): p = [(ox + rng.normal(0, C * .07), oy)]; [p.append((p[-1][0] + rng.normal(0, 26), p[-1][1] + C * .115)) for _ in range(6)]; line(S, p, rng.uniform(3.4, 6), E[k % 5], .92, k * .5, cell, .5, .5)
                rag(S, (ox - 50, oy + 20), C * .6, C * .30, 10, E[1], 18, cell)
                for k in range(5): leaf(S, (ox + rng.normal(0, C * .10), oy + C * (.10 + .13 * k)), C * .30, (1 if k % 2 else -1) * rng.uniform(20, 70), "ivy", G[k], .34, 22 + 3 * k, cell)
    save("gb_leaf", S, 1024, 1.0)


def net():
    n = 1024; S = Sheet(n); S.g = noise(n, 200, 5, wrap=True); S.f = noise(n, 12, 6, wrap=True); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n; w = (np.stack([noise(n, 128, 7 + k, 3, wrap=True) for k in (0, 1)], 2) - .5) * .055; x, y = xx + w[..., 0], yy + w[..., 1]; p = 7; a, b = (x + y) * p, (x - y) * p; da, db = np.abs(a - np.round(a)) / p / math.sqrt(2), np.abs(b - np.round(b)) / p / math.sqrt(2); t = .0062 * (.8 + .5 * S.f); d = np.minimum(da, db); knot = np.hypot(da, db); tw = np.sin((np.where(da < db, b, a)) * 60 + d * 900); m = np.maximum(np.clip((t - d) * n * .8 + .5, 0, 1), np.clip((.0125 - knot) * n * .8 + .5, 0, 1)); prof = np.sqrt(np.clip(1 - (d / t) ** 2, 0, 1)); c = lin((92, 84, 52)); col = c * (.55 + .5 * prof + .12 * tw + .6 * (S.g - .5))[..., None]; S.a = m; S.col = col.astype(np.float32); S.h = prof * 4 + tw * .5 + np.clip((.0125 - knot) * n * .5, 0, 4); S.r[:] = .9
    # strips of thin fabric threaded through the meshes
    st = np.zeros((n, n), np.float32)
    for k in range(9):
        r = np.random.default_rng(40 + k); ox, oy, an, L = r.random(), r.random(), r.uniform(-.9, .9), r.uniform(.16, .30); W_ = r.uniform(.026, .045); cc = lin([(66, 74, 38), (92, 82, 50), (54, 62, 36), (78, 60, 40)][k % 4]); dx = (xx - ox + .5) % 1 - .5; dy = (yy - oy + .5) % 1 - .5; u = dx * math.cos(an) - dy * math.sin(an); v = dx * math.sin(an) + dy * math.cos(an); e = np.minimum(W_ * (.7 + .5 * S.f) - np.abs(u + .012 * np.sin(v * 40 + k)), L - np.abs(v)); q = np.clip(e * n * .5 + .5, 0, 1); fold = np.sin(u * 190 + k + 4 * S.g); S.ao *= 1 - .4 * cv2.GaussianBlur(q, (0, 0), 7) * (1 - q); S.col = S.col * (1 - q[..., None]) + cc * (.95 + .22 * fold + .7 * (S.g - .5))[..., None] * q[..., None]; S.h = np.where(q > .5, 9 + fold * 2.2, S.h); S.a = np.maximum(S.a, q)
    save("gb_net", S, 512, .8, True)


def save(name, S, size, k, wrap=False):
    n = S.n; f = n // size; h = cv2.GaussianBlur(S.h, (0, 0), 1.1); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; gx, gy = np.clip(gx, -1.4, 1.4), np.clip(gy, -1.4, 1.4); nn = np.stack([-gx, gy, np.ones_like(gx)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    # colors run on under the cut edge, so nothing gets a dark or pale border
    w = S.a[..., None]; col, w2, nm, orm = S.col * w, w.copy(), nn * w, np.stack([S.ao, S.r, S.r * 0], 2) * w; out = [col, nm, orm]; res = []
    for q in out:
        acc, ww = q.copy(), w2[..., 0].copy()
        for sg in (2, 6, 18, 60): b, bw = cv2.GaussianBlur(q, (0, 0), sg), cv2.GaussianBlur(w2[..., 0], (0, 0), sg); add = (1 - np.clip(ww, 0, 1))[..., None]; acc = acc + b / np.maximum(bw, 1e-4)[..., None] * add * (bw > 1e-3)[..., None]; ww = np.where(bw > 1e-3, 1., ww)
        res.append(acc)
    dn = lambda im: im.reshape(size, f, size, f, -1).mean((1, 3)); col, nm, orm, al = dn(res[0]), dn(res[1]), dn(res[2]), dn(S.a[..., None])[..., 0]; nm /= np.linalg.norm(nm, axis=2, keepdims=True) + 1e-6; al = np.clip((al - .5) * 1.25 + .5, 0, 1); to8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    cv2.imwrite(f"{OUT}/{name}_a.png", np.dstack([to8(srgb(np.clip(col, 0, 1)))[..., ::-1], to8(al)])); cv2.imwrite(f"{OUT}/{name}_n.png", to8(nm * .5 + .5)[..., ::-1]); cv2.imwrite(f"{OUT}/{name}_orm.png", to8(orm)[..., ::-1]); print(f"[leaves] {name}: {size} px, {al.mean() * 100:.0f}% covered")


if __name__ == "__main__": os.makedirs(OUT, exist_ok=True); atlas(); net()
