"""Black Friday - drawing board for gear: every part of a vest, pouch, mask or helmet is a flat piece in METRES that you sew, cut and screw on. Out come albedo, normal and orm of one atlas,
no ray baking needed, because the game mesh is wrapped with exactly these metres (gear_shapes.py: pillow, strap, sheet ...). Runs with the venv python (numba, cv2).

    from gear_sheet import Kit
    k = Kit("gb_gear", 2048, mm=.42)                                 # atlas name, size, millimetres per texel
    p = k.piece("riot_plate", .30, .34)                              # width, height in metres; x to the right, y up, origin in the middle
    p.fill("steel_paint"); p.panel(p.rect(-.13, -.15, .13, .15, .02), .002); p.stitch(...); p.screw(.12, .14)
    k.save()                                                         # art/out/tex/gb_gear_a/_n/_orm.png + art/characters/gear_src/gb_gear.json (where each piece lies)
    ->  build/tools/bfcook art/out/tex data/tex gb_gear              then use a material with albedo "tex/gb_gear_a" ...

Kinds of surface (fill, panel(kind=), stroke(kind=)):  cordura webbing velcro mesh knit elastic leather rubber foam plastic glass steel_paint steel gun brass paper canvas nylon denim thread
Fabrics, paper and painted steel are nearly white: the material's tint gives the color. The others bring their own color and ignore the tint (alpha 0).
"""
import json, os, sys, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); GSRC = os.path.join(HERE, "gear_src")
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a/numba_kit"))); os.makedirs(os.environ["NUMBA_CACHE_DIR"], exist_ok=True)
import base_sheet as B, base_paint as BP
from base_sheet import smooth, clip01, noise2, _polydist, _inside
KINDS = ["none", "cordura", "webbing", "velcro", "mesh", "knit", "elastic", "leather", "rubber", "foam", "plastic", "glass", "steel_paint", "steel", "gun", "brass", "paper", "canvas", "nylon", "denim", "thread", "ink"]; KI = {k: i for i, k in enumerate(KINDS)}
#           albedo (linear)          alpha rough metal
LOOK = {"none": ((.5, .5, .5), 1, .9, 0), "cordura": ((.64, .64, .64), 1, .93, 0), "webbing": ((.60, .60, .60), 1, .86, 0), "velcro": ((.46, .46, .46), 1, .98, 0), "mesh": ((.42, .42, .42), 1, .95, 0), "knit": ((.68, .68, .68), 1, .96, 0), "elastic": ((.50, .50, .50), 1, .90, 0), "leather": ((.60, .60, .60), 1, .58, 0),
        "rubber": ((.030, .030, .031), 0, .72, 0), "foam": ((.040, .040, .042), 0, .97, 0), "plastic": ((.034, .034, .036), 0, .46, 0), "glass": ((.012, .012, .014), 0, .06, 0), "steel_paint": ((.62, .62, .62), 1, .52, 0), "steel": ((.46, .45, .43), 0, .38, 1), "gun": ((.115, .112, .108), 0, .42, 1), "brass": ((.62, .44, .20), 0, .34, 1),
        "paper": ((.72, .72, .72), 1, .88, 0), "canvas": ((.60, .60, .60), 1, .95, 0), "nylon": ((.62, .62, .62), 1, .55, 0), "denim": ((.62, .62, .62), 1, .94, 0), "thread": ((.80, .80, .80), 1, .80, 0), "ink": ((.05, .05, .05), 0, .8, 0)}
SOFT = {"cordura", "webbing", "velcro", "mesh", "knit", "elastic", "canvas", "nylon", "denim", "paper", "leather"}


class Piece:
    """One flat part. All positions and sizes in metres, x right, y up, (0, 0) = middle."""
    def __init__(s, k, i, name, w, h, m, tile): s.k, s.i, s.name, s.w, s.h, s.m, s.tile = k, i, name, w, h, m, tile; s.seed = i * 17 + 3

    # ---- outlines and paths
    def T(s, P): P = np.asarray(P, float).reshape(-1, 2); return np.stack([s.cx + P[:, 0] / s.m, s.cy - P[:, 1] / s.m], 1)
    @staticmethod
    def rect(x0, y0, x1, y1, r=0., n=5):
        if r <= 0: return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
        r = min(r, abs(x1 - x0) / 2 - 1e-5, abs(y1 - y0) / 2 - 1e-5); a = np.linspace(0, np.pi / 2, n); c = [(x1 - r, y0 + r, -np.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, np.pi / 2), (x0 + r, y0 + r, np.pi)]; return np.array([(cx + r * np.cos(q + o), cy + r * np.sin(q + o)) for cx, cy, o in c for q in a])
    @staticmethod
    def oval(cx, cy, w, h, n=36, e=2.): a = np.arange(n) / n * 2 * np.pi; f = lambda c: np.sign(c) * np.abs(c) ** (2 / e); return np.stack([cx + w / 2 * f(np.cos(a)), cy + h / 2 * f(np.sin(a))], 1)
    def all(s, inset=0., r=0.): return s.rect(-s.w / 2 + inset, -s.h / 2 + inset, s.w / 2 - inset, s.h / 2 - inset, r)
    @staticmethod
    def inset(P, d): return BP.inset(np.asarray(P, float), d)
    def _d(s, P, closed): P = s.T(P); return BP.dense(P, 6.) if closed and len(P) < 200 else P if closed else s._even(P)
    def _even(s, P):
        out = []
        for a, b in zip(P[:-1], P[1:]): k = max(1, int(np.hypot(*(b - a)) / 6)); out += [a + (b - a) * i / k for i in range(k)]
        return np.array(out + [P[-1]])
    def sl(s): return s.k.rects[s.i]

    # ---- surfaces
    def fill(s, kind, tone=1.): y0, y1, x0, x1 = s.sl(); s.k.id[y0:y1, x0:x1] = KI[kind]; s.k.tone[y0:y1, x0:x1] = tone; return s
    def _paint(s, sl, f, kind, tone): m = f > .5; s.k.id[sl][m] = KI[kind] if kind else s.k.id[sl][m]; s.k.tone[sl][m] = tone if tone is not None else s.k.tone[sl][m]

    def panel(s, P, thick=.0014, kind=None, tone=None, edge=.0012, puff=0., puff_r=.02, big=False, cover=True, lines=(), crease=True, puck=1.):
        """Closed outline laid on top (thick < 0: cut in). lines: stitch rows at these distances from its edge. cover flattens what lies below."""
        Q = s._d(P, True); sl, f, d, I = s.k.panel(Q, s.m, thick, edge=edge, puff=puff, puff_r=puff_r, big=big, cover=cover); s._paint(sl, f, kind, tone)
        if crease: s.k.stroke(Q, s.m, .0016, -.0006 if abs(thick) > .0004 else 0, soft=1., closed=True)
        for i, r in enumerate(lines): q = BP.inset(Q, r / s.m); s.k.stitch(q, s.m, closed=True); s.k.stroke(q, s.m, .0030, -.00030, soft=1., closed=True)
        if lines and puck: s.k.pucker(Q, s.m, .0005 * puck, seed=s.n(), closed=True, reach=.010)
        return s
    def n(s): s.seed += 7; return s.seed

    def stroke(s, P, width, height, kind=None, tone=None, soft=.5, off=0., closed=False, taper=0., big=False, round_=0.):
        Q = s._d(P, closed); Q = s.k.soft(Q, round_ / s.m) if round_ and not closed else Q; f = s.k.stroke(Q, s.m, width, height, soft=soft, off=off, closed=closed, taper=taper, big=big)
        if kind or tone is not None: x0, y0, w, h = s.k.window(Q, (abs(off) + width / 2 + .002) / s.m + 2); s._paint((slice(y0, y0 + h), slice(x0, x0 + w)), f, kind, tone)
        return s
    def stitch(s, P, off=0., closed=False, pitch=.0042, length=.0030, width=.0011, height=.00040, round_=0.): Q = s._d(P, closed); Q = s.k.soft(Q, round_ / s.m) if round_ and not closed else Q; s.k.stitch(Q, s.m, off=off, closed=closed, pitch=pitch, length=length, width=width, height=height); return s
    def pucker(s, P, amp=.0006, wave=.009, reach=.012, closed=False, side=0): s.k.pucker(s._d(P, closed), s.m, amp, wave, reach, seed=s.n(), closed=closed, side=side); return s
    def seam(s, P, kind="flat", closed=False, puck=1.): s.k.seam(s._d(P, closed), s.m, kind, closed=closed, seed=s.n(), puck=puck); return s
    def wrinkle(s, P=None, amp=.0005, scale=.05, turn=0.): BP.wrinkle(s.k, s._d(s.all() if P is None else P, True), s.m, amp, scale, s.n(), turn=turn); return s

    # ---- things that are sewn or screwed on
    def web(s, a, b, width=.025, thick=.0016, tacks=(), tone=None, both=True, kind="webbing"):
        """Webbing from a to b, lying on top; tacks = places along it (metres from a) with a sewn bar."""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); t = (b - a) / L; n = np.array((-t[1], t[0])); P = np.array([a - n * width / 2, b - n * width / 2, b + n * width / 2, a + n * width / 2]); s.panel(P, thick, kind, tone, edge=.0011, cover=True)
        for e in (-1, 1): s.k.stroke(s._d(np.array([a, b]) + n * e * (width / 2 - .0014), False), s.m, .0016, .00035, soft=1.)
        for x in tacks: s.bar(a + t * x, n, width * .86)
        return s
    def bar(s, p, d, length=.020, width=.0026):
        """Bar tack: dense zigzag of thread."""
        d = np.asarray(d, float) / np.linalg.norm(d); p = np.asarray(p, float); Q = np.array([p - d * length / 2, p + d * length / 2]); s.k.stroke(s._d(Q, False), s.m, width * 1.8, -.0004, soft=1.); s.k.stroke(s._d(Q, False), s.m, width, .0007, soft=.8, mask="stitch", val=.85)
        n = int(length / .0011); e = np.array((-d[1], d[0])); [s.k.stroke(s.T(np.array([p + d * (i / n - .5) * length - e * width * .5, p + d * ((i + .5) / n - .5) * length + e * width * .5])), s.m, .0006, -.0003, soft=1.) for i in range(n)]; return s
    def velcro(s, P, tone=None, thick=.0012): return s.panel(P, thick, "velcro", tone, edge=.0008, lines=(.0022,), puck=0)
    def zipper(s, P, width=.030, tape="webbing", metal=False, pull=None):
        """Zipper along a path: tape, stitches, teeth, slider at pull (0..1)."""
        Q = s._even(s.T(P)); s.stroke(P, width, .0009, tape, .8, soft=.12); [s.stitch(P, off=o) for o in (-width * .5 + .003, width * .5 - .003)]; s.stroke(P, .0070, .0016, "gun" if metal else "plastic", 1., soft=.35); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = int(L[-1] * s.m / .0018)
        for i in range(n):
            x = (i + .5) / n * L[-1]; j = min(np.searchsorted(L, x), len(Q) - 1); t = Q[j] - Q[max(j - 1, 0)]; t = t / (np.linalg.norm(t) + 1e-9); c = np.array([np.interp(x, L, Q[:, k]) for k in (0, 1)]); e = np.array((-t[1], t[0])) * .0032 / s.m; s.k.stroke(np.array([c - e, c + e]), s.m, .0007, -.0010, soft=1.)
        if pull is not None: x = pull * L[-1]; c = np.array([np.interp(x, L, Q[:, k]) for k in (0, 1)]); p = np.array(((c[0] - s.cx) * s.m, (s.cy - c[1]) * s.m)); s.panel(s.rect(p[0] - .0048, p[1] - .006, p[0] + .0048, p[1] + .006, .002), .0030, "gun", 1., edge=.0014); s.panel(s.rect(p[0] - .0030, p[1] - .030, p[0] + .0030, p[1] - .006, .002), .0018, "gun", 1., edge=.0010)
        return s
    def screw(s, x, y, r=.0045, kind="gun", head="hex", tone=1.):
        s.panel(s.oval(x, y, r * 2.5, r * 2.5), -.0006, None, .8, edge=.0008, cover=False); s.panel(s.oval(x, y, 2 * r, 2 * r), .0018, kind, tone, edge=r * .45)
        if head == "hex": a = s.n(); P = np.array([(x + r * .5 * np.cos(a + i * np.pi / 3), y + r * .5 * np.sin(a + i * np.pi / 3)) for i in range(6)]); s.panel(P, -.0016, None, .35, edge=.0004, cover=False, crease=False)
        if head == "slot": a = s.n(); d = np.array((np.cos(a), np.sin(a))) * r * .8; s.stroke(np.array([(x, y) - d, (x, y) + d]), r * .34, -.0012, None, .4, soft=.4)
        if head == "cross": a = s.n(); [s.stroke(np.array([(x - r * .55 * np.cos(a + q), y - r * .55 * np.sin(a + q)), (x + r * .55 * np.cos(a + q), y + r * .55 * np.sin(a + q))]), r * .30, -.0012, None, .4, soft=.4) for q in (0, np.pi / 2)]
        return s
    def rivet(s, x, y, r=.004, kind="gun"): return s.screw(x, y, r, kind, "none")
    def snap(s, x, y, r=.0062, kind="gun"): s.panel(s.oval(x, y, 2 * r, 2 * r), .0024, kind, 1., edge=.0018); return s.panel(s.oval(x, y, r * 1.1, r * 1.1), -.0010, None, .8, edge=.0010, cover=False, crease=False)
    def holes(s, P, step=.006, r=.0016, depth=-.0022, shift=True, tone=.25):
        """Round holes on a triangular grid inside an outline."""
        P = np.asarray(P, float); lo, hi = P.min(0), P.max(0); j = 0; y = lo[1]
        while y <= hi[1]:
            x = lo[0] + (step / 2 if shift and j % 2 else 0)
            while x <= hi[0]:
                if B._inside(np.ascontiguousarray(P), x - .5, y - .5, 1, 1)[0, 0] if False else _pip(P, x, y): s.panel(s.oval(x, y, 2 * r, 2 * r, 14), depth, None, tone, edge=min(.0008, r * .5), cover=False, crease=False)
                x += step
            y += step * (.866 if shift else 1); j += 1
        return s
    def text(s, t, x, y, h, tone=1., kind="ink", font="/usr/share/fonts/liberation/LiberationSans-Bold.ttf", turn=0, thick=0., alpha=1.):
        """Printed letters (own words only, no brands). kind "ink" with tone = brightness."""
        from PIL import Image, ImageDraw, ImageFont
        n = max(8, int(h / s.m * 1.35)); f = ImageFont.truetype(font, n); b = f.getbbox(t); im = Image.new("L", (b[2] - b[0] + 6, b[3] - b[1] + 6), 0); ImageDraw.Draw(im).text((3 - b[0], 3 - b[1]), t, 255, font=f); a = np.asarray(im.rotate(turn, expand=True), np.float32) / 255 * alpha; c = s.T([(x, y)])[0]; x0, y0 = int(c[0] - a.shape[1] / 2), int(c[1] - a.shape[0] / 2); sl = (slice(y0, y0 + a.shape[0]), slice(x0, x0 + a.shape[1])); s.k.ink[sl] = np.maximum(s.k.ink[sl], a); s.k.inkc[sl] = np.where(a > .02, tone, s.k.inkc[sl]); s.k.h[sl] += thick * a; return s
    def worn(s, amount): y0, y1, x0, x1 = s.sl(); s.k.wear[y0:y1, x0:x1] = amount; return s
    def dirt(s, amount, P=None, soft=.02):
        """More dirt inside an outline (or everywhere)."""
        y0, y1, x0, x1 = s.sl()
        if P is None: s.k.dirt_[y0:y1, x0:x1] = np.maximum(s.k.dirt_[y0:y1, x0:x1], amount); return s
        Q = s._d(P, True); a, b, w, h = s.k.window(Q, soft / s.m); D, _, _ = _polydist(np.ascontiguousarray(Q), a, b, w, h, True); I = _inside(np.ascontiguousarray(Q), a, b, w, h); f = clip01(.5 + np.where(I, D, -D) * s.m / soft) * s.k.isle(Q, a, b, w, h); sl = (slice(b, b + h), slice(a, a + w)); s.k.dirt_[sl] = np.maximum(s.k.dirt_[sl], amount * f); return s


def _pip(P, x, y):
    c = False; n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c


class Kit(B.Sheet):
    """An atlas of pieces. mm = millimetres per texel of the finished texture (pieces may ask for their own)."""
    def __init__(s, name, size=2048, mm=.42, over=2, height=None):
        s.name, s.size, s.over, s.mm0 = name, size, over, mm; s.N = size * over; s.list = []; s.ready = False; s.t0 = time.time()

    def piece(s, name, w, h, mm=None, tile=False):
        """tile=True: a strip that runs across the whole atlas and repeats along x (straps); w is then ignored."""
        m = (mm or s.mm0) / 1000 / s.over; p = Piece(s, len(s.list), name, s.N * m if tile else w, h, m, tile); s.list.append(p); return p

    def layout(s, pad=5):
        """Places all pieces (call it after the last piece() and before drawing)."""
        N, o = s.N, s.over; pad = pad * o; s.rects = {}; free = np.zeros(N, int); y = 0; res = []
        for p in sorted([p for p in s.list if p.tile], key=lambda p: -p.h): hh = int(np.ceil(p.h / p.m)) + 2 * pad; p.cx, p.cy = N / 2, y + hh / 2; s.rects[p.i] = (y, y + hh, 0, N); y += hh
        sky = [(0, y, N)]                                                                               # skyline: x, height, width
        for p in sorted([p for p in s.list if not p.tile], key=lambda p: (-p.h / p.m, -p.w / p.m)):
            w, h = int(np.ceil(p.w / p.m)) + 2 * pad, int(np.ceil(p.h / p.m)) + 2 * pad; best = None
            for turn in ((0, 1) if h > w * 1.02 or w > h * 1.02 else (0,)):
                a, b = (h, w) if turn else (w, h)
                for i, (x, _, _) in enumerate(sky):
                    if x + a > N: continue
                    top = 0; e = x + a; j = i
                    while j < len(sky) and sky[j][0] < e: top = max(top, sky[j][1]); j += 1
                    waste = sum((min(e, q[0] + q[2]) - max(x, q[0])) * (top - q[1]) for q in sky[i:j])
                    if top + b <= N and not turn: best = min(best, (top + b, waste, x, top, a, b)) if best else (top + b, waste, x, top, a, b)
            if best is None: raise SystemExit(f"{s.name}: {p.name} does not fit; {sum(q.w * q.h / q.m ** 2 for q in s.list) / N / N * 100:.0f} % would be needed, use a larger mm or fewer pieces")
            _, _, x, top, a, b = best; p.cx, p.cy = x + a / 2, top + b / 2; s.rects[p.i] = (top, top + b, x, x + a); new = []
            for q in sky:
                x0, x1 = q[0], q[0] + q[2]
                if x1 <= x or x0 >= x + a: new.append(q); continue
                if x0 < x: new.append((x0, q[1], x - x0))
                if x1 > x + a: new.append((x + a, q[1], x1 - x - a))
            new.append((x, top + b, a)); new.sort(); sky = []
            for q in new:
                if sky and sky[-1][1] == q[1] and sky[-1][0] + sky[-1][2] == q[0]: sky[-1] = (sky[-1][0], q[1], sky[-1][2] + q[2])
                else: sky.append(q)
        z = lambda v=0., t=np.float32: np.full((N, N), v, t); s.h, s.big, s.mm, s.tone, s.wear, s.dirt_, s.ink, s.inkc = z(), z(), z(1e-3), z(1.), z(1.), z(), z(), z(1.); s.mask = {}; s.id = z(0, np.uint8); s.own = z(-1, np.int16)
        for p in s.list: y0, y1, x0, x1 = s.rects[p.i]; s.own[y0:y1, x0:x1] = p.i; s.mm[y0:y1, x0:x1] = p.m
        s.ready = True; print(f"{s.name}: {len(s.list)} pieces, {100 * (s.own >= 0).mean():.0f} % of the atlas used", flush=True); return s

    # ---------------------------------------------------------------- finished textures
    def relief(s):
        """Small relief every kind of surface has by itself, in metres."""
        N = s.N; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); X, Y = xx * s.mm, yy * s.mm; tau = 2 * np.pi; r = np.zeros((N, N), np.float32); is_ = lambda *k: np.isin(s.id, [KI[x] for x in k]); n1, n2, n3 = noise2(N, 2.2 * s.over, 1), noise2(N, 9 * s.over, 2, 2), noise2(N, 40 * s.over, 3, 2); s.n1, s.n2, s.n3 = n1, n2, n3
        r += is_("cordura", "canvas") * (.000050 * np.sin(X * tau / .00125) * np.sin(Y * tau / .00125) + .000035 * n1 + .00016 * n3 + .00007 * n2)
        r += is_("webbing") * (.000085 * np.sin((X + .35 * Y) * tau / .0016) * (.6 + .4 * np.sin(Y * tau / .0034)) + .00003 * n1); r += is_("elastic") * (.00010 * np.sin(Y * tau / .0016) + .00003 * n1)
        r += is_("velcro") * (.00022 * np.abs(n1) + .00012 * n2); r += is_("mesh") * (.00030 * np.minimum(np.sin(X * tau / .0032 + (np.floor(Y / .0016) % 2) * np.pi), .3)); r += is_("knit") * (.00020 * np.abs(np.sin(X * np.pi / .0021)) + .00006 * n1)
        r += is_("leather") * (.00012 * n2 + .00006 * n1); r += is_("rubber", "foam") * (.00002 * n1 + .00005 * n3); r += is_("steel_paint", "gun", "steel") * (.000010 * n1 + .00010 * n3); r += is_("paper") * (.00002 * n1 + .00006 * n2); r += is_("plastic") * .000014 * n1; return r

    def fine_ao(s, H):
        """Occlusion from the relief itself: how deep a place lies below its surroundings."""
        ao = np.ones_like(H)
        for r, k, lim in ((.0016, .40, .0011), (.0050, .35, .0034), (.0140, .22, .0110)): d = cv2.GaussianBlur(H, (0, 0), max(.6, r / np.median(s.mm[s.own >= 0]))) - H; ao *= 1 - k * clip01(d / lim)
        return ao

    def save(s, orm_half=True, extra=None):
        N, M = s.N, s.size; H = s.h + s.big + s.relief(); own = s.own; st = clip01(s.mask.get("stitch", np.zeros((N, N), np.float32))); inside = own >= 0
        gx = np.zeros_like(H); gy = np.zeros_like(H); gx[:, 1:-1] = (H[:, 2:] - H[:, :-2]) / 2; gy[1:-1] = (H[2:] - H[:-2]) / 2; bx_ = np.zeros((N, N), bool); bx_[:, 1:-1] = (own[:, 2:] != own[:, 1:-1]) | (own[:, :-2] != own[:, 1:-1]); by_ = np.zeros((N, N), bool); by_[1:-1] = (own[2:] != own[1:-1]) | (own[:-2] != own[1:-1]); gx[bx_] = 0; gy[by_] = 0
        n = np.stack([-gx / s.mm, gy / s.mm, np.ones_like(H)], -1); l = np.hypot(n[..., 0], n[..., 1]); k = np.minimum(1, 2.2 / np.maximum(l, 1e-6)); n[..., 0] *= k; n[..., 1] *= k; n /= np.linalg.norm(n, axis=-1, keepdims=True); n = cv2.resize(n, (M, M), interpolation=cv2.INTER_AREA); n /= np.linalg.norm(n, axis=-1, keepdims=True); from PIL import Image; os.makedirs(TEX, exist_ok=True); Image.fromarray(np.round(n * 127.5 + 127.5).astype(np.uint8)).save(f"{TEX}/{s.name}_n.png")
        med = np.median(s.mm[inside]); d1 = H - cv2.GaussianBlur(H, (0, 0), max(.8, .0011 / med)); d2 = H - cv2.GaussianBlur(H, (0, 0), .0040 / med); edge = clip01(d1 / .00030) * .5 + clip01(d2 / .0010) * .6; pit = clip01(-d1 / .0005) * .5 + clip01(-d2 / .0016) * .5; ao = s.fine_ao(H); n1, n2, n3 = s.n1, s.n2, s.n3; n4 = noise2(N, 150 * s.over, 4, 3)
        T = np.array([LOOK[k][0] for k in KINDS], np.float32); al = np.array([LOOK[k][1] for k in KINDS], np.float32); ro = np.array([LOOK[k][2] for k in KINDS], np.float32); me = np.array([LOOK[k][3] for k in KINDS], np.float32); i = s.id; col = T[i] * s.tone[..., None]; alpha, rough, metal = al[i].copy(), ro[i].copy(), me[i].copy(); is_ = lambda *k: np.isin(i, [KI[x] for x in k]).astype(np.float32); soft = is_(*SOFT); hard = 1 - soft
        v = 1 + soft * (.07 * n3 + .05 * n2 + .05 * n1 + .05 * n4 + .30 * s.wear * edge * clip01(.55 + .5 * n2 + .3 * n4) - .34 * pit) + hard * (.10 * n3 + .05 * n1 - .25 * pit); col *= v[..., None]
        chip = is_("steel_paint") * s.wear * clip01((edge * 1.25 - .62 + .30 * n2 + .22 * n3 + .10 * n4) * 5); scr = scratches(N, s.over, 5) * clip01(.5 + n4) * s.wear; chip = np.maximum(chip, is_("steel_paint") * (scr > .75) * .8)[..., None]; col = col * (1 - chip) + np.array(LOOK["steel"][0], np.float32) * .8 * chip; c1 = chip[..., 0]; alpha *= 1 - c1; metal = metal * (1 - c1) + c1; rough = rough * (1 - c1) + .40 * c1; rough += is_("steel_paint") * (.10 * n3 + .05 * n2 + .10 * scr)
        w = is_("plastic", "rubber") * s.wear * clip01(edge * 1.4 - .35 + .25 * n2); col += (w * .055)[..., None] + (is_("plastic", "rubber", "glass") * scr * .035)[..., None]; rough += is_("plastic", "rubber") * (.10 * w + .06 * n3 + .12 * scr); w = is_("gun", "brass", "steel") * s.wear * clip01(edge * 1.3 - .25 + .2 * n2); col *= (1 + 1.2 * w)[..., None]; rough += is_("gun", "steel", "brass") * (.08 * n3 - .10 * w)
        col = col * (1 - st[..., None] * .8) + (np.array(LOOK["thread"][0], np.float32) * (.86 + .10 * n1)[..., None]) * st[..., None] * .8; metal *= 1 - st; rough = rough * (1 - st) + .82 * st; ik = s.ink[..., None] * (1 - .35 * clip01(.2 + n1 * .8 + edge)[..., None]); col = col * (1 - ik) + s.inkc[..., None] * ik * .9; alpha *= 1 - ik[..., 0]
        d = clip01(s.dirt_ * clip01(.45 + .45 * n3 + .40 * n4 + .15 * n2) + .30 * pit * soft * clip01(.3 + n4)); dc = np.array((.42, .36, .29), np.float32); col = col * (1 - .55 * d[..., None]) + dc * (.55 * d * (.35 + .65 * np.minimum(1, col.mean(-1) / .5)))[..., None]; rough = rough + .22 * d * (1 - rough); metal *= 1 - .6 * d
        if extra: col, alpha, rough, metal, ao = extra(s, col, alpha, rough, metal, ao)
        fin = lambda a, q: cv2.resize(a.astype(np.float32), (q, q), interpolation=cv2.INTER_AREA); c = fin(col.clip(0, 1), M); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); Image.fromarray(np.round(np.concatenate([c, fin(alpha.clip(0, 1), M)[..., None]], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/{s.name}_a.png"); q = M // 2 if orm_half else M; Image.fromarray(np.round(np.stack([fin(ao, q), fin(rough.clip(.04, 1), q), fin(metal.clip(0, 1), q)], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/{s.name}_orm.png")
        os.makedirs(GSRC, exist_ok=True); json.dump({p.name: dict(u=p.cx / N, v=1 - p.cy / N, s=1 / (p.m * N), w=p.w, h=p.h, tile=p.tile) for p in s.list}, open(f"{GSRC}/{s.name}.json", "w"), indent=0); print(f"{s.name}: textures written, {time.time() - s.t0:.0f} s", flush=True)


def scratches(N, over, seed, n=900):
    r = np.random.RandomState(seed); im = np.zeros((N, N), np.uint8)
    for _ in range(n): x, y = r.randint(0, N, 2); a = r.uniform(0, np.pi) if r.rand() < .5 else r.normal(.5, .25); l = r.exponential(26) * over; cv2.line(im, (int(x), int(y)), (int(x + l * np.cos(a)), int(y + l * np.sin(a))), int(r.uniform(90, 255)), 1, cv2.LINE_AA)
    return cv2.GaussianBlur(im.astype(np.float32) / 255, (0, 0), .5)
