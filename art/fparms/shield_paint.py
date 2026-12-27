"""Black Friday - textures of the inner side of the riot shield: art/out/tex/fp_shield_{a,n,orm}.png, 1024. Called by shield.py, which says where everything lies.
Worn grey plastic full of scuffs, black rubber, zinc nuts, a foam pad with a webbing strap; a label of the store, and the list of the man who carried the shield before you."""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import shield as S
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.environ.get("BF_TEXLIB", os.path.normpath(os.path.join(HERE, "..", "textures"))))
import texlib as tl
N = 2048; MM = S.SPAN / N                                                             # painted at twice the size
sat = lambda x: np.clip(x, 0, 1)
FONT = "/usr/share/fonts/noto/NotoSans-%s.ttf"


def noise(n, mm, seed, oct_=4):
    """Soft noise 0..1 whose largest spots are about `mm` wide."""
    g = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); a = 1.0; w = 0.0
    for i in range(oct_):
        k = max(2, int(S.SPAN / mm * 2 ** i)); o += a * cv2.resize(g.random((k, k)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); w += a; a *= .5
    o /= w; return sat((o - o.mean()) / (o.std() * 4) + .5)


class Sheet:
    def __init__(o):
        v, u = np.mgrid[0:N, 0:N].astype(np.float32) + .5; o.a = S.A0 + u * MM; o.y = S.Y1 - v * MM; o.c = np.zeros((N, N, 3), np.float32); o.h = np.zeros((N, N), np.float32); o.r = np.full((N, N), .6, np.float32); o.m = np.zeros((N, N), np.float32); o.r_ = np.random.default_rng(12)
    def over(o, k, col=None, rough=None, metal=None):
        k = sat(k).astype(np.float32)
        if col is not None: o.c = o.c * (1 - k[..., None]) + np.asarray(col, np.float32) * k[..., None]
        if rough is not None: o.r = o.r * (1 - k) + np.asarray(rough, np.float32) * k
        if metal is not None: o.m = o.m * (1 - k) + metal * k
    def box(o, cx, cy, hw, hh, r):
        """Signed distance in mm to a rectangle with round corners (inside is negative)."""
        qx, qy = np.abs(o.a - cx) - hw + r, np.abs(o.y - cy) - hh + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    def px(o, p): p = np.asarray(p, float); return np.stack([(p[..., 0] - S.A0) / MM, (S.Y1 - p[..., 1]) / MM], -1)
    def strokes(o, lines):
        """lines: (points in mm, width in mm, strength)."""
        L = np.zeros((N, N), np.float32)
        for p, w, v in lines: cv2.polylines(L, [np.round(o.px(p) * 16).astype(np.int32)], False, float(v), max(1, int(round(w / MM))), cv2.LINE_AA, 4)
        return L


def lining(o):
    r = o.r_; big, mid, fine = noise(N, 170, 1), noise(N, 26, 2), noise(N, 1.5, 3, 2); base = np.array([.150, .152, .150], np.float32); o.c[:] = base * (.80 + .30 * big + .16 * mid)[..., None]; o.r[:] = .50 + .14 * mid; o.h += (fine - .5) * .055
    # hands, sleeves and belts have rubbed it: many short scuffs in the direction in which things slide by, a few deep ones
    L = []
    for i in range(520):
        x, y = r.uniform(-300, 300), r.uniform(75, 690); t = r.normal(-.35, .55) if r.random() < .75 else r.uniform(0, np.pi); n = abs(r.normal(0, 26)) + 3; k = r.normal(0, .25); s = np.linspace(0, 1, 7)[:, None]; q = np.array([x, y]) + s * n * np.array([np.cos(t), np.sin(t)]) + s * s * k * n * np.array([-np.sin(t), np.cos(t)]); L.append((q, r.choice([.35, .5, .9]), r.uniform(.15, .8)))
    L = o.strokes(L); o.over(L * .75, (.30, .30, .295), .62); worn = sat(noise(N, 60, 5) * 1.9 - .95) * sat(noise(N, 4, 6) * 1.6 - .35); o.over(worn * .55, (.235, .236, .23), .42)
    D = []
    for x, y, t, n in ((40, 660, -.2, 95), (225, 440, -1.1, 60), (252, 350, 1.2, 75), (130, 372, .12, 70), (-250, 640, -.9, 60), (215, 170, -.5, 110), (60, 130, .1, 130)): s = np.linspace(0, 1, 9)[:, None]; D.append((np.array([x, y]) + s * n * np.array([np.cos(t), np.sin(t)]) + np.c_[np.zeros(9), np.cumsum(r.normal(0, .5, 9))], .8, 1.0))
    D = o.strokes(D); o.over(D, (.40, .40, .39), .7); o.h -= D * .35
    low = sat((230 - o.y) / 170) * sat(noise(N, 45, 8) * 1.7 - .3); o.over(low * .55, (.115, .095, .070), .85)                    # dirt from the floor
    # he has counted: eight strokes, the fifth across
    T = []; x = -28.0
    for g in range(2):
        for i in range(4 if g == 0 else 3): T.append((np.array([[x + r.normal(0, .6), 379 + r.normal(0, 1)], [x + r.normal(0, 1.0), 353 + r.normal(0, 1)]]), 1.3, 1.0)); x += 7
        if g == 0: T.append((np.array([[x - 33, 357], [x - 2, 376]]), 1.3, 1.0)); x += 7
    T = o.strokes(T); T *= .6 + .4 * noise(N, 2, 9); o.over(T, (.47, .47, .46), .75); o.h -= T * .30


def rubber(o):
    cx, cy, hw, hh, r = S.WIN; d = o.box(cx, cy, hw + 7, hh + 7, r + 7); k = sat(9.6 - np.abs(d + 1.5) + .5) ; k = sat((d + 14) * 2) * sat((9.4 - d) * 2); dust = noise(N, 9, 11); o.over(k, np.array([.030, .030, .031]) * 1.0, .72); o.over(k * sat(dust * 1.8 - .9), (.085, .082, .076), .85); o.over(sat((13.5 - d) / 4.5) * (d > 9.4) * .7, (.06, .06, .06), .7)
    e = np.abs(o.a) - S.outline(np.clip(o.y, 60, 676)); e = np.maximum(e, o.y - 676); k = sat((e + 5.5) * 2); o.over(k, (.028, .028, .029), .75); o.over(sat((e + 14) / 9) * (1 - k) * .5, (.075, .073, .068), .7)
    for x, y in S.NUTS:
        d = np.hypot(o.a - x, o.y - y); o.over(sat(11.5 - d) * sat(d - 10.0) * .8, (.05, .05, .05)); o.over(sat((10.4 - d) * 2), np.array([.50, .49, .46]) * (.75 + .5 * noise(N, 5, 13))[..., None], .42, 1.0); drip = sat(1 - np.abs(o.a - x + .8 * np.sin(o.y * .2)) / 3.2) * sat((y - 9 - o.y) / 4) * sat(1 - (y - 9 - o.y) / 34); o.over(drip * .55, (.13, .065, .030), .85)


def pad(o):
    cx, cy, hw, hh, r = S.PAD; d = o.box(cx, cy, hw, hh, r); k = sat((.8 - d) * 1.5); shade = sat(1 - np.maximum(d, 0) / 9) * (d > 0); o.over(shade * .45, (.05, .05, .05)); weave = .5 + .25 * np.sin(o.a * 2 * np.pi / 1.7) * np.sin(o.y * 2 * np.pi / 1.7) + .25 * (noise(N, 1.2, 15, 2) - .5)
    o.over(k, np.array([.060, .064, .070]) * (.72 + .56 * weave)[..., None] * (.8 + .4 * noise(N, 50, 16))[..., None], .92); o.h += k * weave * .16; o.over(k * sat(noise(N, 38, 17) * 1.8 - .95) * .6, (.115, .112, .105), .9)
    seam = sat(1.2 - np.abs(d + 9.5)); o.h -= seam * k * .5; o.over(seam * k * .5, (.025, .025, .027)); q = np.arctan2(o.y - cy, o.a - cx); way = np.where(np.abs(o.y - cy) > hh - 24, o.a, o.y); dash = (np.mod(way, 5.2) < 3.5); st = sat((.75 - np.abs(d + 9.5)) * 3) * dash * k; o.over(st, (.30, .30, .29), .8); o.h += st * .45
    # the strap over it, woven, its edges bound; plates of zinc
    a0, a1 = S.along((-262.0, 222.0)); t = sat((S.along(np.float32(-210)) * -1 + o.a) / 330); y = S.STRAP_Y - 3.0 * np.sin(sat((o.a - S.along(-210.0)) / (380 * .87)) * np.pi); f = np.abs(o.y - y); k = sat((S.STRAP_H - f + .3) * 2) * (o.a > a0) * (o.a < a1); tw = .5 + .5 * np.sin((o.a + (o.y - y) * np.sign(np.sin((o.y - y) * np.pi / 7.0))) * 2 * np.pi / 2.6)
    o.over(k, np.array([.175, .150, .098]) * (.62 + .55 * tw)[..., None] * (.75 + .5 * noise(N, 24, 18))[..., None], .88); o.h = np.where(k > .5, tw * .22, o.h); o.over(k * sat((f - S.STRAP_H + 3.2) * 1.2) * .5, (.085, .072, .048)); o.over(k * sat(noise(N, 30, 19) * 1.9 - 1.0) * .7, (.075, .066, .05), .92)
    for m in S.along((-244.0, 206.0)):
        d = o.box(m, S.STRAP_Y, 11, 27, 5); k = sat((.4 - d) * 2); o.over(k, np.array([.46, .45, .42]) * (.7 + .6 * noise(N, 7, 21))[..., None], .46 , 1.0); o.over(k * sat((d + 2.0) * .9) * .6, (.62, .61, .58), .32)
        for s in (-17, 17): e = np.hypot(o.a - m, o.y - S.STRAP_Y - s); o.h += sat((5 - e) / 1.6) * 1.3; o.over(sat(1 - np.abs(e - 5.4) / 1.1) * .8, (.12, .11, .10), .7); o.over(sat((4.6 - e)) * .5, (.60, .59, .55), .35)
        o.over(k * sat(noise(N, 12, 22) * 2.2 - 1.35), (.20, .095, .045), .85, .1)


GLYPH = {"T": [[(0, 1), (.8, 1)], [(.42, 1), (.38, 0)]], "V": [[(0, 1), (.36, 0), (.78, 1.02)]], "6": [[(.66, .96), (.28, .72), (.05, .3), (.2, .02), (.56, .02), (.68, .28), (.48, .48), (.1, .34)]], "5": [[(.68, 1), (.14, .98), (.1, .58), (.46, .62), (.68, .36), (.5, .04), (.06, .06)]], "7": [[(.04, .98), (.72, 1), (.28, 0)]], "S": [[(.68, .88), (.4, 1.02), (.1, .82), (.2, .56), (.56, .42), (.66, .18), (.38, -.02), (.04, .14)]],
         "O": [[(.38, 1), (.06, .72), (.06, .28), (.36, 0), (.68, .3), (.68, .74), (.36, 1.0)]], "C": [[(.7, .86), (.4, 1.0), (.08, .7), (.08, .28), (.38, 0), (.7, .14)]], "K": [[(.08, 1), (.06, 0)], [(.66, 1), (.1, .46), (.7, 0)]], "M": [[(.02, 0), (.1, 1), (.42, .38), (.78, 1), (.84, 0)]], "I": [[(.14, 1), (.12, 0)]], "L": [[(.08, 1), (.06, .02), (.6, 0)]], "H": [[(.06, 1), (.04, 0)], [(.66, 1.02), (.66, 0)], [(.05, .5), (.66, .54)]],
         "E": [[(.62, 1), (.08, .98), (.06, .02), (.62, 0)], [(.07, .52), (.5, .54)]], "D": [[(.08, 1), (.06, 0), (.44, .06), (.68, .42), (.52, .86), (.04, 1.0)]], "B": [[(.08, 0), (.08, 1), (.5, .92), (.5, .58), (.1, .52), (.6, .42), (.58, .06), (.06, 0)]], "A": [[(0, 0), (.36, 1), (.74, 0)], [(.14, .36), (.6, .38)]], "R": [[(.06, 0), (.08, 1), (.56, .9), (.52, .56), (.1, .48), (.66, 0)]], "G": [[(.7, .86), (.38, 1), (.06, .6), (.16, .1), (.52, 0), (.7, .4), (.42, .42)]]}
def hand(text, x, y, size, r, slant=.10):
    """Capitals written with a marker: strokes in pixels, a little different every time."""
    out = []
    for ch in text:
        if ch == " ": x += size * .42; continue
        w = .24 if ch == "I" else .92 if ch == "M" else .78
        for s in GLYPH[ch]:
            p = np.array(s, float) + r.normal(0, .028, (len(s), 2)); q = []
            for i in range(len(p) - 1): q += [p[i] + (p[i + 1] - p[i]) * k / 5 for k in range(5)]
            q = np.array(q + [p[-1]]); q = np.stack([np.convolve(np.pad(q[:, k], 2, "edge"), [.1, .2, .4, .2, .1], "valid") for k in (0, 1)], 1); out.append(np.stack([x + (q[:, 0] + q[:, 1] * slant) * size * .82, y - q[:, 1] * size], 1))
        x += size * w * .96
    return out, x


def spot(o, where, img, rough, h, metal=0.0):
    x, y, w, k = (int(v * N / 1024) for v in where); s = np.s_[y:y + k, x:x + w]; o.c[s] = img; o.r[s] = rough; o.h[s] = h; o.m[s] = metal


def paper(o):
    x, y, w, h = (int(v * N / 1024) for v in S.SPOT_PAPER); r = np.random.default_rng(5); im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im); red = Image.new("L", im.size, 0); e = ImageDraw.Draw(red); s = h * 2 / 582.0; at = 92 * s
    def write(dr, text, x0, y0, size, wide):
        L, end = hand(text, x0, y0, size, r)
        for q in L: dr.line([tuple(p) for p in q], fill=255, width=int(wide), joint="curve"); [dr.ellipse([p[0] - wide / 2, p[1] - wide / 2, p[0] + wide / 2, p[1] + wide / 2], fill=255) for p in (q[0], q[-1])]
        return end
    m = 34 * s; end = write(d, "LIST", m, at, 58 * s, 9 * s); d.line([(m, at + 13 * s), (end + 10 * s, at + 8 * s)], fill=255, width=int(6 * s)); at += 92 * s
    for t, done in (("TV 65", True), ("SHIELD", True), ("TV 75", False), ("SOCKS", False), ("MILK", False)):
        b = [m, at - 34 * s, m + 32 * s, at - 2 * s]; d.line([(b[0], b[1]), (b[2], b[1] + 2 * s), (b[2] - 2 * s, b[3]), (b[0] + 1 * s, b[3] - 2 * s), (b[0], b[1])], fill=255, width=int(4 * s), joint="curve"); write(d, t, m + 54 * s, at, 46 * s, 7.5 * s)
        if done: e.line([(b[0] + 3 * s, b[1] + 14 * s), (b[0] + 14 * s, b[3] + 1 * s), (b[2] + 16 * s, b[1] - 18 * s)], fill=255, width=int(8 * s), joint="curve")
        at += 82 * s
    ink = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; pen = np.asarray(red.resize((w, h), Image.LANCZOS), np.float32) / 255; v, u = np.mgrid[0:h, 0:w].astype(np.float32); u /= w; v /= h; soft = cv2.resize(noise(N, 60, 31)[:512, :512], (w, h)); page = np.ones((h, w, 3), np.float32) * np.array([.62, .59, .50]) * (.86 + .2 * soft)[..., None]
    ruled = sat(1 - np.abs(np.mod(v * 11.6 + .32, 1) - .5) * 26); page = page * (1 - .30 * ruled[..., None] * np.array([1, .72, .35])); k = sat(1 - np.abs(u - .115) * 260); page = page * (1 - .35 * k[..., None] * np.array([.2, 1, 1]))
    fold = sat(1 - np.abs(v - .52 - .01 * np.sin(u * 5)) * 60) + sat(1 - np.abs(u - .55) * 80) * .7; page *= (1 - .16 * fold)[..., None]; stain = sat(1 - np.abs(np.hypot((u - .82) * w / h, v - .86) - .11) * 42) * (.4 + .6 * soft); page *= 1 - stain[..., None] * .30 * np.array([.5, .8, 1.0]); edge = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h); page *= (.80 + .20 * sat(edge / 9))[..., None]
    page = page * (1 - ink[..., None]) + np.array([.022, .024, .035]) * ink[..., None]; page = page * (1 - pen[..., None] * .92) + np.array([.50, .035, .025]) * pen[..., None] * .92
    tape = sat((.075 - v) * 40) * sat((np.abs(u - .5) < .24) * 1.0); page = page * (1 - tape[..., None] * .75) + np.array([.50, .43, .27]) * tape[..., None] * .75; spot(o, S.SPOT_PAPER, page, .88 - .45 * tape, tape * .12 + soft * .10 - fold * .12)


def label(o):
    x, y, w, h = (int(v * N / 1024) for v in S.SPOT_LABEL); W, H = w * 4, h * 4; im = Image.new("RGB", (W, H), (236, 233, 224)); d = ImageDraw.Draw(im); g, wh = (12, 74, 52), (240, 238, 230); d.rectangle([0, 0, W, H * .235], fill=(214, 88, 18))
    def word(t, yy, size, col, font="Black", wide=.90):
        f = ImageFont.truetype(FONT % font, int(size)); b = d.textbbox((0, 0), t, font=f)
        if b[2] - b[0] > W * wide: f = ImageFont.truetype(FONT % font, int(size * W * wide / (b[2] - b[0]))); b = d.textbbox((0, 0), t, font=f)
        d.text(((W - b[2] + b[0]) / 2 - b[0], yy - b[1]), t, font=f, fill=col); return yy + b[3] - b[1]
    e = word("VALUE", H * .030, H * .11, wh); word("CENTER", e + H * .018, H * .11, wh); e = word("LOSS", H * .265, H * .10, (24, 24, 26)); e = word("PREVENTION", e + H * .014, H * .10, (24, 24, 26)); c = H * .50
    d.polygon([(W * .5, c + H * .150), (W * .16, c + H * .055), (W * .36, c + H * .055), (W * .36, c - H * .035), (W * .64, c - H * .035), (W * .64, c + H * .055), (W * .84, c + H * .055)], fill=(24, 24, 26)); e = word("THIS SIDE", H * .685, H * .10, (24, 24, 26)); e = word("TOWARD YOU", e + H * .014, H * .10, (24, 24, 26)); r = np.random.default_rng(8); q = W * .10
    while q < W * .88: k = r.choice([1, 1, 2, 3]) * W * .0105; d.rectangle([q, H * .855, q + k, H * .955], fill=(24, 24, 26)); q += k + r.choice([1, 1, 2]) * W * .0105
    a = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).astype(np.float32); n = cv2.resize(noise(N, 40, 41)[:640, :640], (w, h)); f = cv2.resize(noise(N, 5, 42)[:640, :640], (w, h)); v, u = np.mgrid[0:h, 0:w].astype(np.float32); edge = np.minimum(np.minimum(u, w - 1 - u), np.minimum(v, h - 1 - v)); gone = sat((n * .7 + f * .75 - .86 - .05 * edge / 9) * 9) * 1.0
    a = a * .80 * (.85 + .2 * n)[..., None]; a = a * (1 - gone[..., None]) + np.array([.16, .16, .157]) * gone[..., None]; rub = sat(f * 1.7 - 1.05); a = a * (1 - .35 * rub[..., None]) + .24 * .35 * rub[..., None]; spot(o, S.SPOT_LABEL, a, .42 + .3 * gone, (1 - gone) * .10)


def dents(o):
    """Where a bullet has pushed the plate in: the plastic turns white round the bulge and tears; two of the four have come through."""
    for i, where in enumerate(S.SPOT_DENT):
        x, y, w, h = (int(v * N / 1024) for v in where); r = np.random.default_rng(60 + i); v, u = np.mgrid[0:h, 0:w].astype(np.float32); u = (u / w * 2 - 1) * 25; v = (v / h * 2 - 1) * 25; t = np.arctan2(v, u); d = np.hypot(u, v) * (1 + .10 * np.sin(3 * t + i) + .07 * np.sin(5 * t + 2 * i)); f = cv2.resize(noise(N, 5, 70 + i)[:900, :900], (w, h)); base = np.ones((h, w, 3), np.float32) * np.array([.150, .152, .150]) * (.88 + .22 * f)[..., None]; hh = np.zeros((h, w), np.float32); ro = np.full((h, w), .56, np.float32); me = np.zeros((h, w), np.float32)
        def put(k, col, rough=None, metal=None):
            nonlocal base, ro, me; k = sat(k); base = base * (1 - k[..., None]) + np.asarray(col, np.float32) * k[..., None]
            if rough is not None: ro = ro * (1 - k) + rough * k
            if metal is not None: me = me * (1 - k) + metal * k
        put(sat(1 - np.abs(d - 9) / 7) * (.35 + .55 * f), (.50, .50, .485), .72); L = np.zeros((h, w), np.float32); n = 9 + i
        for k in range(n):
            q = (k + r.uniform(-.3, .3)) * 2 * np.pi / n; far = r.uniform(9, 17); p = [np.array([np.cos(q), np.sin(q)]) * s * far + r.normal(0, .35, 2) for s in np.linspace(.12, 1, 5)]; cv2.polylines(L, [np.round(np.array([[(a[0] / 25 + 1) / 2 * w, (a[1] / 25 + 1) / 2 * h] for a in p]) * 16).astype(np.int32)], False, 1.0, max(1, int(.7 * w / 50)), cv2.LINE_AA, 4)
        put(L * sat((19 - d) / 5), (.035, .035, .035), .8); hh -= L * .35
        hole = 3.6 if i in (1, 3) else 0; put(sat((6.4 + hole * .6 - d) * 1.4), np.array([.42, .41, .39]) * (.6 + .8 * f)[..., None], .38, 1.0); put(sat(1 - np.abs(d - 6.6 - hole * .6) / .9) * .85, (.05, .05, .05), .8, 0)
        if hole: star = d * (1 + .28 * np.cos(4 * t + i)); put(sat((hole + .8 - star) * 2), (.70, .68, .64), .3, 1.0); put(sat((hole - star) * 2.5), (.004, .004, .004), 1.0, 0); hh += sat(1 - np.abs(star - hole - .8) / 1.6) * 1.1
        spot(o, where, base, ro, hh, me)


def paint(out=None):
    o = Sheet(); lining(o); rubber(o); pad(o); paper(o); label(o); dents(o)
    half = lambda x: cv2.resize(x.astype(np.float32), (N // 2, N // 2), interpolation=cv2.INTER_AREA); h = half(o.h) * 1e-3; n = tl.normal(h, S.SPAN * 1e-3); ao = tl.occlusion(h, S.SPAN * 1e-3, (2, 5, 12), .8)
    if out: tl.TEX = out
    tl.save("fp_shield", albedo=half(o.c), nrm=n, ao=np.clip(ao, .35, 1), rough=half(o.r), metal=half(o.m))
