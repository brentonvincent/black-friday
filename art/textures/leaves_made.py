"""Cut-out plants for the material "leaves", grown by code: single leaves with veins, set on twigs, shaded only by contact shadows.
  ~/gen3d/.venv/bin/python art/textures/leaves_made.py     -> art/out/tex/leaves_{a 2048 with mask, n, orm}.png and leaves_atlas.json
leaves_atlas.json: name -> [x, y, w, h] in pixels from the top left of a 2048 sheet, "_meters" name -> [width, height]. Plants grow upward, their foot is in the middle of the lower edge. atlas_uv.leaf(name) gives ready UV corners."""
import json, math
import numpy as np, cv2
from scipy import ndimage as ndi
from texlib import *
N = 2048; S = 384                                                              # sheet, single leaf drawing
R = {"twig_broad": [0, 0, 512, 1024], "fern": [512, 0, 512, 1024], "palm": [1024, 0, 512, 1024], "hedge_a": [1536, 0, 512, 512], "hedge_b": [1536, 512, 512, 512], "monstera": [0, 1024, 512, 512], "ivy": [512, 1024, 512, 512], "grass": [1024, 1024, 512, 512], "flowers": [1536, 1024, 512, 512],
     "maple_a": [0, 1536, 256, 256], "maple_b": [256, 1536, 256, 256], "maple_c": [512, 1536, 256, 256], "oak_a": [768, 1536, 256, 256], "oak_b": [1024, 1536, 256, 256], "birch_a": [1280, 1536, 256, 256], "birch_b": [1536, 1536, 256, 256], "sprig": [1792, 1536, 256, 256], "litter_a": [0, 1792, 1024, 256], "litter_b": [1024, 1792, 1024, 256]}
M = {"twig_broad": [.5, 1.0], "fern": [.35, .7], "palm": [.6, 1.2], "hedge_a": [.4, .4], "hedge_b": [.4, .4], "monstera": [.45, .45], "ivy": [.5, .5], "grass": [.3, .3], "flowers": [.35, .35], "maple_a": [.12, .12], "maple_b": [.12, .12], "maple_c": [.12, .12], "oak_a": [.12, .12], "oak_b": [.12, .12], "birch_a": [.08, .08], "birch_b": [.08, .08], "sprig": [.12, .12], "litter_a": [1.2, .3], "litter_b": [1.2, .3]}
_n1, _n2, _n3 = noise(1024, 1.4, 3, 60, 1), noise(1024, .8, 20, 300, 2), noise(1024, .2, 100, 480, 3)
MAPLE = [(0, 1.0), (.040, .895), (.135, .875), (.100, .800), (.112, .700), (.098, .612), (.200, .690), (.262, .815), (.305, .742), (.405, .770), (.382, .682), (.478, .628), (.362, .556), (.298, .470), (.372, .470), (.448, .402), (.300, .342), (.205, .272), (.118, .262), (0, .300)]      # right half of a sugar maple leaf, tip to foot
def hump(t, p, q): return np.maximum(np.sin(np.pi * np.clip(t, 0, 1) ** p), 0) ** q
def width(kind, t):
    """Half width of a leaf along its middle rib."""
    if kind == "broad": return .235 * hump(t, .82, .85) * (1 - .55 * step(.78, 1, t))
    if kind == "slim": return .085 * hump(t, .7, .9)
    if kind == "small": return .26 * hump(t, .95, .72)
    if kind == "birch": return .30 * hump(t, .62, .95) * (1 + .05 * np.sin(t * 95))
    if kind == "oak": return .205 * hump(t, 1.25, .8) * (1 + .42 * np.sin(t * 31 - 1.2))
    if kind == "petal": return .30 * hump(t, 1.6, .7)
    if kind == "monstera": return .43 * hump((t - .10) / .90, .60, .62) * (1 - .30 * step(.70, 1, t))
def leaf(kind, col, seed, vein=None, n=9, bend=0.0, spots=0.0):
    """One leaf, foot at the bottom middle, tip up: linear color, mask, height."""
    g = np.random.default_rng(seed); y, x = np.mgrid[0:S, 0:S].astype(np.float32); o = g.integers(0, 600, 2); f1, f2, f3 = (q[o[0]:o[0] + S, o[1]:o[1] + S] for q in (_n1, _n2, _n3)); v = (S - 6 - y) / (S - 14); u = (x - S / 2) / S + bend * (v - .2) ** 2 + .006 * f1; t = v
    if kind in ("maple", "ivy"):
        cy = .36 if kind == "ivy" else .30; dx, dy = u, v - cy; r = np.hypot(dx, dy); th = np.arctan2(dx, dy); turn = lambda a: np.abs(((th - a + np.pi) % (2 * np.pi)) - np.pi)
        if kind == "maple":
            q = np.array(MAPLE, np.float32); q = np.vstack([q, q[-2:0:-1] * (-1, 1)]); q[:, 0] += g.normal(0, .007, len(q)); q[:, 1] += g.normal(0, .007, len(q)); P = np.stack([(q[:, 0] - bend * (q[:, 1] - .2) ** 2) * S + S / 2, S - 6 - q[:, 1] * (S - 14)], 1); m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [np.round(P * 8).astype(np.int32)], 255, cv2.LINE_AA, 3); inside = step(.35, .65, ndi.gaussian_filter(m.astype(np.float32) / 255, 1.6)); lob = [(0, .70), (.505, .55), (-.505, .55), (1.32, .43), (-1.32, .43)]; edge = step(9, 0, ndi.distance_transform_edt(inside > .5))
        else: lob = [(0, .58), (1.05, .43), (-1.05, .43), (2.0, .30), (-2.0, .30)]; rad = np.maximum.reduce([L * np.clip(1 - turn(a) / .80, 0, 1) ** .62 for a, L in lob] + [np.full_like(r, .15)]); inside = step(rad + .004, rad - .010, r) * (r < .75); edge = step(rad - .05, rad, r)
        stem = step(.009, .005, np.abs(u)) * step(cy, cy - .02, v) * step(0, .01, v); al = np.maximum(inside, stem); ribs = np.zeros_like(r)
        for a, L in lob: ribs = np.maximum(ribs, np.exp(-turn(a) * r / .0045) * (turn(a) < 1.5) * step(L * 1.02, L * .5, r))
        fine_v = np.exp(-np.abs(np.sin((r * 26 + np.abs(np.sin(th * 2.5)) * 5))) / .16) * .35; across = np.zeros_like(r)
    else:
        w = width(kind, t); d = np.abs(u); al = np.where((v > 0) & (v < 1), step(w + .003, w - .004, d), 0) if kind != "petal" else np.where((v > 0) & (v < 1), step(w + .004, w - .006, d), 0); stem = step(.0085, .005, d) * (v < .10) * (v > -.01); al = np.maximum(al, stem); ribs = np.exp(-d / .0042) * step(1.0, .7, t); ph = (t - d * 1.15) * n; fine_v = np.exp(-np.abs(ph - np.round(ph)) / .055) * .7 * step(0, .03, d); edge = step(.75, 1.0, d / np.maximum(w, 1e-3)); across = np.sign(u) * d / np.maximum(w, .02)
        if kind == "monstera": q = (t - d * .62) * 6.4 + .25 * (u > 0); f = np.abs(q - np.round(q)) / 6.4; z = d / np.maximum(w, .02); al *= 1 - step(.017, .008, f - .012 * step(.6, 1, z)) * step(.44, .52, z) * step(.12, .2, t) * step(.93, .86, t); hole = np.hypot((t - d * .62 - (np.round(q + .5) - .5 - .25 * (u > 0)) / 6.4) / .016, (z - .30) / .10); al *= 1 - step(1.1, .8, hole) * step(.25, .3, t) * step(.75, .7, t)
    if spots: hole = step(2.25, 2.4, f1 * .6 + f2) * (al > .5); al = al * (1 - hole)
    c = np.array(col, np.float32) * (1 + .16 * f1 + .07 * f2 + .04 * f3)[..., None]; vc = np.array(vein if vein is not None else [col[0] * 1.9 + .02, col[1] * 1.45 + .02, col[2] * 1.4 + .01], np.float32); c = mix(c, vc, np.clip(ribs * .75 + fine_v * .28, 0, 1)); c *= (1 - .22 * edge)[..., None]
    if spots: c = mix(c, np.array([.075, .040, .016], np.float32), np.clip(step(.6, 1.7, f1 + .5 * f2) * spots + .35 * edge * spots, 0, 1)); c = mix(c, np.array([.05, .028, .014], np.float32), stem)
    h = -.35 * ribs - .22 * fine_v + .30 * np.clip(1 - np.abs(across), 0, 1) ** .5 + .10 * f1 + .03 * f2; return np.clip(c, .004, .75).astype(np.float32), np.clip(al, 0, 1).astype(np.float32), h.astype(np.float32)
class Sheet:
    """One plate of the atlas: leaves are laid on top of each other; each darkens what lies below it."""
    def __init__(s, w, h, k=2): s.k = k; s.w, s.h = w * k, h * k; s.c = np.zeros((s.h, s.w, 3), np.float32); s.a = np.zeros((s.h, s.w), np.float32); s.z = np.zeros((s.h, s.w), np.float32); s.t = np.zeros((s.h, s.w, 2), np.float32)
    def put(s, L, x, y, size, ang, tint=1.0, shade=.45, tilt=(0, 0), squash=1.0):
        """Foot at x, y (pixels of the final sheet), size = leaf length, ang = degrees clockwise from up."""
        c, a, h = L; k = s.k; sc = size * k / (S - 14); A = math.radians(ang); ca, sa = math.cos(A), math.sin(A); m = np.array([[ca * sc * squash, -sa * sc, 0], [sa * sc * squash, ca * sc, 0]], np.float32); f = np.array([S / 2, S - 6]); m[:, 2] = np.array([x * k, y * k]) - m[:, :2] @ f
        cs = np.array([[0, 0], [S, 0], [0, S], [S, S]], np.float32) @ m[:, :2].T + m[:, 2]; x0, y0 = np.maximum(np.floor(cs.min(0)).astype(int) - 8, 0); x1, y1 = np.minimum(np.ceil(cs.max(0)).astype(int) + 8, (s.w, s.h))
        if x1 <= x0 or y1 <= y0: return
        m[:, 2] -= (x0, y0); sz = (int(x1 - x0), int(y1 - y0)); W = lambda q: cv2.warpAffine(q, m, sz, flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR); al = W(a); col = W(c * a[..., None]) / np.maximum(al, 1e-3)[..., None]; hh = W(h); q = (slice(y0, y1), slice(x0, x1)); sh = ndi.gaussian_filter(al, 3.2 * k) * shade; s.c[q] *= (1 - sh * (1 - al))[..., None]; s.c[q] = mix(s.c[q], col * tint, al); s.z[q] = s.z[q] * (1 - al) + (hh * size * k * .035 + 1.5 * k) * al; s.a[q] = np.maximum(s.a[q], al); T = np.array([ca * tilt[0] - sa * tilt[1], sa * tilt[0] + ca * tilt[1]], np.float32); s.t[q] = mix(s.t[q], T, al)
    def stem(s, pts, w0, w1, col):
        k = s.k; p = np.array(pts, float); t = np.linspace(0, 1, 60); n = len(p); X = np.stack([np.interp(t * (n - 1), np.arange(n), p[:, i]) for i in (0, 1)], 1); X = ndi.gaussian_filter1d(X, 3, axis=0, mode="nearest"); m = np.zeros((s.h, s.w), np.uint8)
        for i in range(len(X) - 1): cv2.line(m, tuple(int(v * k * 8) for v in X[i]), tuple(int(v * k * 8) for v in X[i + 1]), 255, max(1, int(round((w0 + (w1 - w0) * t[i]) * k))), cv2.LINE_AA, 3)
        al = m.astype(np.float32) / 255; d = ndi.distance_transform_edt(al > .5).astype(np.float32); nz = cv2.resize(_n2[:256, :256], (s.w, s.h)); s.c = mix(s.c, np.array(col, np.float32) * (1 + .18 * nz)[..., None], al); s.z = s.z * (1 - al) + (d * .8 + k) * al; s.a = np.maximum(s.a, al); s.t *= (1 - al)[..., None]; return X
    def done(s):
        q = lambda z: cv2.resize(z, (s.w // s.k, s.h // s.k), interpolation=cv2.INTER_AREA); al = q(s.a); c = q(s.c * s.a[..., None]) / np.maximum(al, 1e-3)[..., None]; z = ndi.gaussian_filter(s.z, .7 * s.k); gy, gx = np.gradient(z); n = np.stack([-gx * .9 + s.t[..., 0], gy * .9 + s.t[..., 1], np.ones_like(z)], -1); n = q(n.astype(np.float32)); n /= np.linalg.norm(n, axis=-1, keepdims=True); occ = q(np.clip(1 - .10 * np.clip(ndi.gaussian_filter(s.z, 5 * s.k) - s.z, 0, 8), .45, 1).astype(np.float32)); return c, al, n, occ
GREEN = [(.028, .085, .016), (.040, .110, .020), (.022, .070, .020), (.055, .125, .024)]
def build(n, w, h):
    g = np.random.default_rng(sum(map(ord, n)) * 7 + 3); s = Sheet(w, h); G = lambda i, k="broad", **q: leaf(k, GREEN[i % 4], 50 + i, **q); tl = lambda a=.28: (g.normal(0, a), g.normal(0, a))
    if n == "twig_broad":
        L = [G(i, "broad", n=11, bend=(i - 3) * .09) for i in range(7)]; X = s.stem([(w / 2, h), (w * .47, h * .72), (w * .55, h * .42), (w * .50, h * .16)], 8, 3, (.075, .050, .028)); tw = []
        for i in range(9): j = 12 + i * 5; a = (1 if i % 2 else -1) * g.uniform(38, 62) * (1 - i * .045); l = (h * .20) * (1 - i * .055); x0, y0 = X[min(j, 59)]; x1, y1 = x0 + l * math.sin(math.radians(a)), y0 - l * math.cos(math.radians(a)); tw.append(s.stem([(x0, y0), ((x0 + x1) / 2 + 4, (y0 + y1) / 2 + 6), (x1, y1)], 3.4, 1.4, (.070, .058, .028)))
        P = [(q[int(k)], (1 if (i + m) % 2 else -1), i) for i, q in enumerate(tw) for m, k in enumerate(np.linspace(8, 59, 7))] + [(X[k], 1 if k % 2 else -1, 9) for k in range(34, 60, 4)]; g.shuffle(P)
        for (x, y), sd, i in P: s.put(L[g.integers(7)], x, y, g.uniform(86, 128), sd * g.uniform(18, 95) + (25 if i % 2 else -25), g.uniform(.65, 1.25), .5, tl(), g.uniform(.7, 1.05))
    if n == "fern":
        L = [leaf("slim", GREEN[(i + 1) % 4], 90 + i, n=22, bend=(i - 1.5) * .10) for i in range(4)]; X = s.stem([(w / 2, h), (w * .50, h * .66), (w * .53, h * .33), (w * .56, h * .03)], 6, 1.5, (.060, .070, .024))
        for i in range(5, 59):
            x, y = X[i]; t = i / 59; l = w * .47 * math.sin(math.pi * min(1, t * .93 + .12) ** .9) ** .8 + 8
            for sd in (-1, 1): s.put(L[g.integers(4)], x, y, l * g.uniform(.9, 1.06), sd * (82 - 40 * t ** 2 + g.normal(0, 3)), g.uniform(.8, 1.2), .40, (sd * .18 + g.normal(0, .1), g.normal(0, .15)), .85 + .5 * (1 - t))
    if n == "palm":
        L = [leaf("slim", GREEN[i % 4], 110 + i, n=3, bend=(i - 1.5) * .22) for i in range(4)]; X = s.stem([(w * .5, h), (w * .47, h * .62), (w * .49, h * .36), (w * .54, h * .20)], 9, 2, (.080, .095, .030))
        for i in range(14, 60):
            x, y = X[i]; t = (i - 14) / 45; l = w * .50 * (math.sin(math.pi * (t * .72 + .16)) ** .7) + 14
            for sd in (-1, 1): s.put(L[g.integers(4)], x, y, l * g.uniform(.88, 1.05), sd * (74 - 52 * t + g.normal(0, 3)), g.uniform(.75, 1.25), .42, (sd * .22, g.normal(0, .2)), .55)
    if n.startswith("hedge"):
        L = [leaf("small", GREEN[(i + (1 if n[-1] == "b" else 0)) % 4], 130 + i, n=7) for i in range(6)]
        for ring in range(5):
            for _ in range(105 - ring * 12): a = g.uniform(0, 2 * math.pi); r = w * .40 * math.sqrt(g.uniform(0, 1)) * (1 - ring * .06) * (1 + .12 * math.sin(3 * a + ord(n[-1]))); s.put(L[g.integers(6)], w / 2 + r * math.cos(a), h / 2 + r * math.sin(a), g.uniform(36, 60), math.degrees(math.atan2(math.cos(a), -math.sin(a))) + g.normal(0, 42), .42 + .17 * ring + g.uniform(-.1, .14), .55, tl(.4), g.uniform(.7, 1.1))
    if n == "monstera":
        L = [leaf("monstera", GREEN[i], 150 + i) for i in range(3)]; [s.stem([(w / 2 + (i - 2) * 6, h), (w * (.5 + (a / 260)), h * .74), (w * (.5 + a / 150), h * y)], 5, 3.5, (.050, .085, .028)) for i, (a, y) in enumerate(((-52, .60), (48, .58), (-20, .42), (26, .36), (2, .66)))]
        for i, (a, x, y, z) in enumerate(((-66, .34, .60, 205), (64, .66, .58, 200), (-26, .40, .44, 215), (28, .60, .42, 205), (3, .50, .66, 215))): s.put(L[i % 3], w * x, h * y + 26, z, a, .72 + i * .11, .55, tl(.2))
    if n == "ivy":
        L = [leaf("ivy", GREEN[i % 4], 160 + i, vein=(.16, .21, .10)) for i in range(5)]
        for j in range(5):
            X = s.stem([(w * (.12 + j * .19), 0), (w * (.10 + j * .20) + g.normal(0, 18), h * .4), (w * (.12 + j * .19) + g.normal(0, 24), h * g.uniform(.72, .97))], 3, 1.4, (.070, .060, .030))
            for i in range(2, 60, 4): s.put(L[g.integers(5)], X[i][0], X[i][1], g.uniform(48, 78) * (1 - i / 150), 180 + (1 if i % 8 < 4 else -1) * g.uniform(18, 72), g.uniform(.7, 1.3), .5, tl(.3))
    if n == "grass":
        L = [leaf("slim", [(.060, .120, .024), (.085, .135, .030), (.150, .130, .050)][i % 3], 170 + i, n=2, bend=(i - 2.5) * .26) for i in range(6)]
        for i in range(120): x = w / 2 + g.normal(0, w * .085); a = (x - w / 2) / w * 150 + g.normal(0, 12); s.put(L[g.integers(6)], x, h + 4, g.uniform(.45, .93) * h, a, g.uniform(.6, 1.2), .30, tl(.2), .22)
    if n == "flowers":
        L = [leaf("small", GREEN[i % 4], 180 + i, n=8) for i in range(4)]; P = [leaf("petal", c_, 190 + i, vein=tuple(v * .75 for v in c_), n=5) for i, c_ in enumerate(((.46, .020, .030), (.56, .035, .040), (.40, .012, .040)))]
        for i in range(120): a = g.uniform(-95, 95); s.put(L[g.integers(4)], w / 2 + np.clip(g.normal(0, w * .14), -.26 * w, .26 * w), h * g.uniform(.62, .98), g.uniform(58, 98), a, g.uniform(.5, 1.1), .5, tl(.35))
        for i in range(15):
            cx, cy = w / 2 + np.clip(g.normal(0, w * .19), -.38 * w, .38 * w), h * g.uniform(.20, .62); s.stem([(w / 2 + (cx - w / 2) * .4, h * .8), (cx, cy)], 2.4, 1.8, (.05, .09, .03))
            for r_ in (0, 1):
                for j in range(6): s.put(P[g.integers(3)], cx, cy, 40 - r_ * 14, j * 60 + r_ * 30 + g.normal(0, 7), g.uniform(.8, 1.15) - .12 * r_, .45, tl(.3))
            q = np.zeros((s.h, s.w), np.uint8); cv2.circle(q, (int(cx * s.k), int(cy * s.k)), 5 * s.k, 255, -1, cv2.LINE_AA); q = q.astype(np.float32) / 255; s.c = mix(s.c, np.array([.42, .26, .03], np.float32), q); s.z += q * 3
    DRY = [(.30, .085, .018), (.42, .19, .030), (.20, .085, .032), (.115, .058, .026)]
    if n[:-2] in ("maple", "oak", "birch"): i = ord(n[-1]) - 97; k = n[:-2]; s.put(leaf(k, DRY[(i + dict(maple=0, oak=2, birch=1)[k]) % 4], 200 + i + len(k), n=8, bend=.25 * (i - 1), spots=.55), w / 2 + (i - 1) * 6, h - 8, h * .93, (i - 1) * 7, 1, .4, (.1, .1))
    if n == "sprig":
        L = [leaf("small", GREEN[i % 4], 230 + i) for i in range(3)]; X = s.stem([(w / 2, h), (w * .46, h * .5), (w * .54, h * .12)], 3, 1.2, (.07, .055, .03)); [s.put(L[i % 3], X[k][0], X[k][1], 72 - i * 3, (1 if i % 2 else -1) * (62 - i * 3), g.uniform(.8, 1.2), .5, tl()) for i, k in enumerate(range(12, 60, 5))]
    if n.startswith("litter"):
        L = [leaf(k, DRY[(i + j) % 4], 240 + i * 5 + j, n=8, bend=g.normal(0, .3), spots=.6) for i, k in enumerate(("maple", "oak", "birch")) for j in range(3)]
        for i in range(74): x = g.uniform(.05, .95) * w; y = h * (.5 + np.clip(g.normal(0, .17), -.28, .28) * math.sin(math.pi * x / w) ** .5); z = g.uniform(44, 84); a = g.uniform(0, 360); s.put(L[g.integers(9)], x - z * .5 * math.sin(math.radians(a)), y + z * .5 * math.cos(math.radians(a)), z, a, g.uniform(.6, 1.15), .55, tl(.35), g.uniform(.65, 1))
    return s.done()
def main():
    A = np.zeros((N, N, 3), np.float32); al = np.zeros((N, N), np.float32); nr = np.zeros((N, N, 3), np.float32); nr[..., 2] = 1; oc = np.ones((N, N), np.float32); print("[leaves]", end=" ", flush=True)
    for n, (x, y, w, h) in R.items(): c, a, nn, o = build(n, w, h); b = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(w, 99)); b = np.minimum(b, np.minimum(np.arange(w), np.arange(w)[::-1])[None]); a = a * np.where((b < 3) & ~((np.arange(h)[:, None] > h - 4) & (n not in ("ivy",))), 0, 1); s = (slice(y, y + h), slice(x, x + w)); A[s], al[s], nr[s], oc[s] = c, a, nn, o; print(n, end=" ", flush=True)
    i = ndi.distance_transform_edt(al < .6, return_distances=False, return_indices=True); A = np.where(al[..., None] < .6, A[i[0], i[1]], A); nr = np.where(al[..., None] < .6, nr[i[0], i[1]], nr); l = lum(A); d = l - ndi.gaussian_filter(l, 6); ro = np.clip(.46 + .10 * np.tanh(-d / .03) + .05 * tile_noise(), .3, .8); dry = np.zeros((N, N), bool); dry[1536:, :1792] = True; ro = np.where(dry, np.clip(ro + .26, 0, .9), ro)
    p = os.path.join(TEX, "leaves"); q8 = lambda z: np.clip(z * 255 + .5, 0, 255).astype(np.uint8); write(p + "_a.png", np.dstack([q8(srgb(np.clip(A, .010, .70))), q8(np.clip((al - .5) * 1.15 + .5, 0, 1))])); write(p + "_n.png", q8(nr / np.linalg.norm(nr, axis=-1, keepdims=True) * .5 + .5)); write(p + "_orm.png", q8(np.dstack([oc, ro, np.zeros_like(ro)])))
    json.dump({**R, "_meters": M, "_size": N, "_texture": "tex/leaves_a", "_about": "Pixels from the top left. Plants grow upward, their foot is in the middle of the lower edge; ivy hangs down from the upper edge; dry leaves and litter lie flat. Material 'leaves' (cut-out, two-sided)."}, open(os.path.join(HERE, "leaves_atlas.json"), "w"), indent=1); print("\n[leaves] covered", round(float((al > .5).mean()), 3), "albedo mean", A[al > .5].mean(0).round(3), "rough", np.percentile(ro, [2, 50, 98]).round(2))
def tile_noise(): return noise(N, 1.0, 10, 400, 9)
if __name__ == "__main__": main()
