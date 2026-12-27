"""Surface textures of the department props (no graphics card needed):
  ~/gen3d/.venv/bin/python art/props/depts_tex.py [name ...]      nothing = all
Painted here: palette, rain beads on car paint, tyre, cracked screen, ripstop, welded wire, tread plate, chipped shop paint.
Made from generated photos in art/props/depts_src: cloths, fur, bark, stone, food, leaves."""
import json, math, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.dont_write_bytecode = True
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "art", "textures"))
import texlib as tl
import depts_names as dn
from texlib import sat, step, mix, unit, rank, blur, noise, lum, hexlin
SRC = os.path.join(HERE, "depts_src"); JOBS = {}
def job(f): JOBS[f.__name__] = f; return f
def bold(size): return ImageFont.truetype("/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if os.path.exists("/usr/share/fonts/liberation/LiberationSans-Bold.ttf") else __import__("subprocess").run(["fc-match", "-f", "%{file}", "sans:bold"], capture_output=True, text=True).stdout, int(size))
def flat(n, v, m=None): return np.full((n, m or n), v, np.float32)

@job
def pal():
    n = dn.PAL_PX // dn.PAL_N; A = np.zeros((256, 256, 3), np.float32); R = flat(256, .5); M = flat(256, 0.)
    for i, (h, r, m) in enumerate(dn.PAL.values()): y, x = i // dn.PAL_N * n, i % dn.PAL_N * n; A[y:y + n, x:x + n] = hexlin(h); R[y:y + n, x:x + n] = r; M[y:y + n, x:x + n] = m
    tl.save("dp_pal", albedo=A, ao=flat(256, 1.), rough=R, metal=M)

@job
def wet():
    """Rain on paint and glass: beads of many sizes, some merged, a few runs. Tile 0.5 m."""
    n = 1024; mm = 500 / n; g = np.random.default_rng(5); H = np.zeros((n, n), np.float32); cov = np.zeros((n, n), np.float32)
    def bead(x, y, r, sy=1.0, rot=0.):
        R = int(r * max(sy, 1) * 1.4) + 3; ys, xs = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32); fx, fy = x - int(x), y - int(y); X, Y = xs - fx, ys - fy; wob = 1 + .10 * np.cos(3 * np.arctan2(Y, X) + x) + .07 * np.cos(2 * np.arctan2(Y, X) + y); d = np.hypot(X, Y / sy) / (r * wob); h = np.sqrt(np.maximum(1 - d * d, 0)) ** .8 * r * mm * .42
        iy = (int(y) + ys.astype(int)) % n; ix = (int(x) + xs.astype(int)) % n; H[iy, ix] = np.maximum(H[iy, ix], h)
    for r0, r1, c in ((1.2, 2.2, 5200), (2.2, 4.2, 1500), (4.2, 7.5, 260), (7.5, 11, 46)):
        for _ in range(c):
            x, y, r = g.random() * n, g.random() * n, g.uniform(r0, r1)
            if H[int(y), int(x)] > 0 and r < 6: continue
            bead(x, y, r, g.uniform(.95, 1.25))
    for _ in range(9):                                       # runs: a big drop with a thinning tail above it
        x, y = g.random() * n, g.random() * n; L = g.uniform(70, 190); bead(x, y, 9, 1.5)
        for k in range(int(L / 3)): bead(x + math.sin(k * .16 + y) * 2.4, (y - 6 - k * 3) % n, max(1.6, 5.5 * (1 - k * 3 / L) ** .7) * (1 if g.random() < .8 else .5), 1.4)
    b = sat(H * 6); film = unit(blur(noise(n, 1.4, 2, 60, 3), 2)); tl.save("dp_wet", nrm=tl.normal(blur(H, .7) / 1000, .5, amp=.8), ao=1 - .25 * sat(blur(b, 3) - b), rough=np.clip(mix(.86 + .28 * (film - .5), flat(n, .16), b), 0, 1), metal=flat(n, 1.))

@job
def tire():
    """Upper half: tread, u once around half a wheel turn (use u 0..2). Lower half: sidewall, v from rim to shoulder."""
    n, m = 512, 1024; h = 256; X, Y = np.meshgrid((np.arange(m) + .5) / m, (np.arange(h) + .5) / h); T = np.zeros((h, m), np.float32); per = 24; u = X * per
    T[:] = 1.0
    for c in (.21, .40, .60, .79): T *= step(.012, .026, np.abs(Y - c))                       # four long grooves
    for a, b, off, sl in ((.0, .21, 0, .8), (.21, .40, .3, -1.0), (.40, .60, .0, 0), (.60, .79, .7, 1.0), (.79, 1., .5, -.8)):
        band = (Y >= a) & (Y < b); t = (u + off + sl * (Y - a) / (b - a)) % 1.0; cut = step(.05, .09, np.minimum(t, 1 - t)); sipe = .75 + .25 * step(.012, .03, np.abs(((u * 4 + off + 1.6 * np.sin(Y * 60)) % 1.0) - .5) / 4)
        T = np.where(band, T * cut * sipe, T)
    sh = np.clip(np.minimum(Y, 1 - Y) / .05, 0, 1); T *= .6 + .4 * sh; S = np.zeros((h, m), np.float32); r = 1 - (np.arange(h)[:, None] + .5) / h * np.ones((1, m))   # r = 0 rim side (bottom), 1 shoulder
    for c, w, a in ((.06, .035, .5), (.14, .012, .3), (.86, .02, .35), (.93, .012, .25)): S += a * np.exp(-((r - c) / w) ** 2)
    S += .18 * step(.55, .6, r) * (1 - step(.83, .85, r)) * (np.abs(((X * 180) % 1) - .5) * 2); im = Image.new("L", (m, h), 0); d = ImageDraw.Draw(im)
    for k, (t, s) in enumerate((("GRIPE", 58), ("225/50 R17  94V", 24), ("ALL-SEASON COMPLAINER", 26), ("MAX LOAD: YOURS", 20))): d.text(([120, 345, 605, 890][k], 152), t, font=bold(s * .92), fill=255, anchor="mm")
    L = np.asarray(im, np.float32) / 255; L = blur(L, .8); S = S + L * .55; H = np.concatenate([T * 5.0, S * 1.6], 0) / 1000; g = noise(n, .8, 8, 400, 2, m=m); H += g * .00006
    dirt = sat(unit(noise(n, 1.6, 2, 50, 7, m=m)) * 1.5 - .5); ao = np.concatenate([.35 + .65 * T, flat(h, 1., m)], 0); A = flat(n, .022, m)[..., None] * np.ones(3, np.float32); A = mix(A, np.array([.075, .067, .056], np.float32), dirt * .55); A[h:] = mix(A[h:], np.array([.10, .10, .098], np.float32), L * .55); A *= (.55 + .45 * ao)[..., None]
    nr = tl.normal(H, 1.0, .5); nr[:h] = tl.normal(H[:h], 1.0, .22); nr[h:] = tl.normal(H[h:], 1.0, .13); tl.save("dp_tire", albedo=A, nrm=nr, ao=ao, rough=np.clip(.80 + .10 * dirt - .12 * np.concatenate([T, L * 0 + .5], 0), 0, 1), metal=flat(n, 0., m))

@job
def screen_dead():
    """A dropped television: crack web, black panel, a few lit columns that never gave up."""
    n, m = 512, 1024; g = np.random.default_rng(11); ss = 2; C = np.zeros((n * ss, m * ss), np.float32); cx, cy = .63 * m, .40 * n
    def pl(P, w, v): cv2.polylines(C, [np.int32(np.array(P) * ss * 16)], False, float(v), max(1, int(w * ss)), cv2.LINE_AA, 4)
    rays = []
    for k in range(26):
        a = k / 26 * math.tau + g.uniform(-.1, .1); P = [(cx, cy)]; x, y = cx, cy
        while 0 <= x < m and 0 <= y < n and len(P) < 60: a += g.normal(0, .07); x += math.cos(a) * 19; y += math.sin(a) * 19; P.append((x, y))
        rays.append(P); pl(P, g.uniform(.8, 1.7), g.uniform(.6, 1))
    for q in range(2, 26):
        if g.random() < (.9 if q < 9 else .35):
            for k in range(26):
                a, b = rays[k], rays[(k + 1) % 26]
                if len(a) > q and len(b) > q and g.random() < .72: pl([a[q], ((a[q][0] + b[q][0]) / 2 + g.normal(0, 3), (a[q][1] + b[q][1]) / 2 + g.normal(0, 3)), b[q]], g.uniform(.6, 1.2), g.uniform(.4, .9))
    C = cv2.resize(C, (m, n), interpolation=cv2.INTER_AREA); X, Y = np.meshgrid(np.arange(m, dtype=np.float32), np.arange(n, dtype=np.float32)); d = np.hypot(X - cx, Y - cy); crush = np.exp(-(d / 34) ** 2); A = np.zeros((n, m, 3), np.float32) + .008; A = mix(A, np.array([.55, .58, .60], np.float32), sat(C * .75 + crush * .55 * (.5 + .5 * noise(n, .3, 40, 400, 3, m=m)))); E = np.zeros((n, m, 3), np.float32)
    ink = step(.0, .35, blur(noise(n, 2.0, 1, 12, 4, m=m), 2) - (d / 300 - .75)); glow = np.array([.05, .13, .26], np.float32) * (.75 + .25 * np.sin(Y / 40))[..., None]; E += glow * ((1 - ink) * step(90, 420, d))[..., None] * .55
    for x, w, c in ((118, 2, (.1, 1, .3)), (131, 1, (1, .1, .8)), (246, 3, (1, 1, 1)), (252, 1, (.1, .5, 1)), (402, 1, (1, .15, .1)), (870, 2, (.1, 1, 1)), (881, 1, (1, 1, .1)), (884, 1, (1, .1, .2))): E[:, x:x + w] = np.array(c, np.float32) * (.7 + .3 * g.random((n, 1, 1)))
    E *= (1 - sat(C * 1.3) * .8)[..., None]; H = -sat(C) * .0004 + crush * -.0008; cellz = unit(blur(noise(n, 1.0, 3, 40, 8, m=m), 1)) * .0002 * np.exp(-(d / 160) ** 2)
    tl.save("dp_screen_dead", albedo=A, nrm=tl.normal(H + cellz, 1.2, .6), ao=flat(n, 1., m), rough=np.clip(.10 + sat(C) * .5 + crush * .4, 0, 1), metal=flat(n, 0., m), emissive=E)

@job
def ripstop():
    n = 512; X, Y = tl.grid(n); k = 40; d = np.minimum(np.abs((X * k) % 1 - .5), np.abs((Y * k) % 1 - .5)); line = 1 - step(.04, .10, d); w = np.sin(X * 2 * np.pi * 256 / 2) * np.sin(Y * 2 * np.pi * 256 / 2); cr = blur(noise(n, 1.7, 2, 40, 3), 1.5); H = line * .00022 + w * .00002 + cr * .00055; tone = .92 + .06 * unit(noise(n, 1.2, 2, 90, 4)) - .05 * line; tl.save("dp_ripstop", albedo=tone[..., None] * np.ones(3, np.float32) * .9, nrm=tl.normal(H, .5), ao=1 - .12 * line, rough=np.clip(.52 + .12 * unit(cr) + .1 * line, 0, 1), metal=flat(n, 0.))

def wires(n, pitch_px, r_px, seed=0, amp=0.):
    X, Y = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5); a = np.abs((X + pitch_px / 2) % pitch_px - pitch_px / 2); b = np.abs((Y + pitch_px / 2) % pitch_px - pitch_px / 2); ha = np.sqrt(np.maximum(r_px ** 2 - a ** 2, 0)); hb = np.sqrt(np.maximum(r_px ** 2 - b ** 2, 0)); return a, b, ha, hb
@job
def mesh():
    """Welded wire, 50 mm squares, 4.4 mm wire. Tile 0.5 m."""
    n = 512; px = 500 / n; a, b, ha, hb = wires(n, 51.2, 2.9); H = np.maximum(ha + 1.1, hb) * ((ha > 0) | (hb > 0)); al = sat(3.1 - np.minimum(a, b)); g = unit(noise(n, .8, 6, 200, 3)); rust = sat(rank(noise(n, 1.4, 3, 90, 5)) * 4 - 3.2); A = mix(np.array([.36, .37, .37], np.float32) * (.75 + .4 * g)[..., None], np.array([.16, .07, .03], np.float32), rust)
    tl.save("dp_mesh", albedo=A, nrm=tl.normal(H * px / 1000, .5, amp=.7), ao=flat(n, 1.), rough=.42 + .15 * g + .3 * rust, metal=.9 * (1 - rust), alpha=al)

@job
def tread():
    """Aluminium tread plate. Tile 0.5 m."""
    n = 1024; X, Y = tl.grid(n); k = 16; H = np.zeros((n, n), np.float32)
    for ox, oy, s in ((0, 0, 1), (.5, .5, -1)):
        x = ((X * k + ox) % 1 - .5); y = ((Y * k + oy) % 1 - .5); u = (x + s * y) * .7071; v = (x - s * y) * .7071; q = (u / .40) ** 2 + (v / .085) ** 2; H = np.maximum(H, np.sqrt(np.maximum(1 - q, 0)))
    g = unit(noise(n, .9, 4, 500, 2)); s = tl.scratches(n, 260, .16, 1., 4); dirt = sat(unit(blur(noise(n, 1.6, 2, 60, 9), 3)) * 1.6 - .55) * (1 - H); A = np.array([.52, .525, .53], np.float32) * (.80 + .22 * g + .15 * H)[..., None]; A = mix(A, np.array([.07, .062, .052], np.float32), dirt * .75)
    tl.save("dp_tread", albedo=A, nrm=tl.normal((H * 1.5 - s * .05) / 1000, .5), ao=1 - .3 * sat(blur(H, 6) - H), rough=np.clip(.36 + .14 * g + .35 * dirt - .10 * H + .1 * s, 0, 1), metal=1 - .8 * dirt)

@job
def chipped():
    """Shop paint that met a lot of steel: one relief, six colors. Tile 1 m (uv_scale .5). Even wear without a spot that catches the eye, so that long posts do not show the repeat."""
    n = 1024; g = np.random.default_rng(23); fine = unit(noise(n, .7, 8, 512, 24)); wide = unit(noise(n, 1.3, 1, 7, 31)); film = sat(unit(noise(n, 1.5, 2, 60, 25)) * 1.5 - .62)
    big = rank(noise(n, 1.1, 14, 200, 21) + .10 * noise(n, 1., 2, 9, 26)); small = rank(noise(n, .8, 50, 340, 22) + .35 * noise(n, 1., 2, 12, 27)); edge = noise(n, .6, 120, 500, 28) * .0009            # solid islands of 8 to 25 mm and nicks of 2 to 5 mm
    prim = np.maximum(step(.9925, .9935, big + edge), step(.9925, .9945, small)); bare = np.maximum(step(.9950, .9960, big + edge), .6 * step(.9960, .9980, small)); deep = step(.9972, .9988, big)
    P = []                                                   # scuffs: something heavy slid past, bundles of near parallel strokes; single scratches between them
    for _ in range(26):
        q = g.random(2); an = g.choice([0., math.pi / 2]) + g.normal(0, .28); L = g.uniform(.03, .13); d = np.array([math.cos(an), math.sin(an)]); e = np.array([-d[1], d[0]]); W = g.uniform(.004, .014); v = g.uniform(.25, .7)
        for k in range(int(g.integers(4, 13))): l = L * g.uniform(.35, 1); s0 = q + e * g.uniform(-W, W) + d * g.uniform(0, L - l); tt = np.linspace(0, 1, 6)[:, None]; P.append((s0 + d * l * tt + e * g.normal(0, .0012) * np.sin(tt * 3), g.uniform(.5, 1.1), v * g.uniform(.4, 1)))
    scuff = tl.lines(n, P); thin = tl.scratches(n, 90, .045, .7, 29, curve=.05, value=(.15, .6)); line = np.maximum(scuff, thin); run = sat(blur(deep, 16, 1.6) * 2.2) * (.5 + .5 * fine); drip = sat(blur(np.roll(np.maximum(deep, .35 * bare), 34, 0), 34, 1.8) * 5.5) * (.35 + .65 * unit(noise(n, .8, 3, 200, 33, ay=.18)))          # drip: long rust streaks below the chips, for what stands outside
    H = (-prim * .11 - bare * .07 - line * .020 + fine * .008 + noise(n, 1., 40, 200, 30) * .0035) / 1000; steel = np.array([.23, .222, .212], np.float32) * (.75 + .4 * fine)[..., None]; rust = np.array([.115, .050, .023], np.float32) * (.6 + .8 * fine)[..., None]
    for nme, h in dict(yellow="#d29a10", red="#9c1c18", green="#24503c", blue="#1d4a86", gray="#8c8f90", orange="#c2551a").items():
        c = hexlin(h); A = c * (.93 + .05 * fine + .12 * (wide - .5))[..., None]; A = mix(A, c * .72 + np.array([.075, .075, .073], np.float32), line * .55); A = mix(A, c * .30 + np.array([.13, .13, .125], np.float32), prim * .85); A = mix(A, steel, bare * .9); A = mix(A, rust, deep * .85)
        A = mix(A, rust * .9 + c * .35, run * .30); out = nme == "green"; A = mix(A, rust * 1.1 + c * .30, drip * .62) if out else A; A = mix(A, np.array([.045, .041, .035], np.float32), film * (.55 if out else .34)); tl.save("dp_pm_" + nme, albedo=A)
    tl.save("dp_pm", nrm=tl.normal(H, 1.), ao=1 - .15 * prim, rough=np.clip(.37 + .07 * fine + .22 * prim + .24 * film + .10 * line, 0, 1), metal=sat(bare * (1 - deep) * .8))

@job
def quilt():
    """Mattress top: tufted diamonds in knit cloth. Tile 0.5 m."""
    n = 512; X, Y = tl.grid(n); k = 4; u = (X + Y) * k % 1; v = (X - Y) * k % 1; d = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); H = blur(1 - np.exp(-d * 9), 7) * 13 + noise(n, .5, 60, 256, 4) * .05; st = (1 - step(.006, .016, d)) * (np.sin((X * 128) * np.pi * 2) > -.2); A = np.array([.68, .67, .63], np.float32) * (.80 + .20 * sat(d * 5) + .04 * unit(noise(n, .8, 8, 200, 7)))[..., None]; A = mix(A, np.array([.45, .47, .50], np.float32), st * .5); tl.save("dp_quilt", albedo=A, nrm=tl.normal(H / 1000, .5), ao=.72 + .28 * sat(d * 5), rough=flat(n, .86), metal=flat(n, 0.))

@job
def puff():
    """Down jacket cloth: horizontal stitched channels with gathered wrinkles. Tile 0.5 m, near white so that a tint gives the color."""
    n = 512; X, Y = tl.grid(n); k = 6; w = noise(n, 1.4, 1, 6, 2) * .035; v = ((Y * k + w) % 1); c = np.abs(v * 2 - 1); H = (1 - c ** 2.6); gather = noise(n, .6, 14, 120, 5, ay=7) * .55 + noise(n, .8, 6, 40, 9, ay=5) * .5; H = H + gather * .16 * c ** 1.5 + noise(n, 1.8, 2, 14, 6) * .10 * (1 - c); st = step(.955, .985, c)
    A = np.array([.86, .86, .86], np.float32) * (.70 + .30 * sat((1 - c) * 6) - .25 * st)[..., None] * (1 + .03 * gather)[..., None]; tl.save("dp_puff", albedo=A, nrm=tl.normal(blur(H, 1.0) * .010, .5), ao=.55 + .45 * sat((1 - c) * 3.2), rough=np.clip(.42 + .10 * unit(gather) + .25 * st, 0, 1), metal=flat(n, 0.))

@job
def bag():
    """Thin plastic film of a stuffed trash bag: sharp creases between flat facets, most of them running up to the knot. Normals only, tile 0.5 m."""
    n = 512; X, Y = tl.grid(n); g = np.random.default_rng(17); H = flat(n, 0.); wx, wy = noise(n, 1.6, 2, 14, 3), noise(n, 1.6, 2, 14, 4)
    for i in range(34):
        up = i % 3 != 0; kx = int(g.integers(3, 11)) * (1 if g.random() < .5 else -1); ky = int(g.integers(-3, 4)) if up else int(g.integers(4, 9)) * (1 if g.random() < .5 else -1); f = math.hypot(kx, ky)
        t = (X + .030 * wx) * kx + (Y + .030 * wy) * ky + g.random(); H += (1 - np.abs((t % 1) * 2 - 1)) ** 1.5 * sat(unit(noise(n, 1.7, 1, 7, 30 + i)) * 2.6 - 1.15) / f * .030
    fine = noise(n, 1.1, 14, 90, 8, ay=5); tl.save("dp_bag", nrm=tl.normal(blur(H, .8) + fine * .00035, .5, amp=.8))

# ------------------------------------------------------------------------------------------------ from photos
def src(name, n=None, crop=None):
    p = next((os.path.join(SRC, name + e) for e in (".jpg", ".png", ".webp") if os.path.exists(os.path.join(SRC, name + e))), None)
    if p is None: raise FileNotFoundError(name)
    a = tl.lin(np.asarray(Image.open(p).convert("RGB"), np.float32) / 255)
    if crop: x, y, w, h = crop; a = a[y:y + h, x:x + w]
    return a if n is None else cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
def relief(a, n, depth_mm, fine=1.0, coarse=.5):
    """Height from brightness: good for cloth and bark, where dark means deep."""
    l = np.log(np.maximum(lum(a), 1e-3)); f = l - blur(l, n / 40); c = blur(l, n / 60) - blur(l, n / 8); return (np.tanh(f / max(f.std() * 2.2, 1e-4)) * fine + np.tanh(c / max(c.std() * 2.2, 1e-4)) * coarse) * depth_mm / 1000
def cloth(name, out, tile_m, mean=None, contrast=1.0, chroma=1.0, depth=.5, rough=.90, n=512, coarse=.3, keep=.25, spread=.10):
    a = src(name, n); a = tl.delight(a, n / 7, keep); a = tl.tone(a, mean if mean is not None else a.mean((0, 1)), contrast, chroma); h = relief(a, n, depth, 1, coarse); l = unit(lum(a)); tl.save(out, albedo=a, nrm=tl.normal(h, tile_m), ao=np.clip(tl.occlusion(h, tile_m, (1, 3, 8), .8), .45, 1), rough=np.clip(rough + spread * (.5 - l), 0, 1), metal=flat(n, 0.)); print("   seam", out, round(float(tl.noseam(a)), 2))

@job
def crack():
    """Hit windshield, 1.35 x .62 m: two impacts with rays and rings; laid over the glass, only the cracks are opaque."""
    W, H, k = 1024, 512, 2; r = np.random.default_rng(5); A = np.zeros((H * k, W * k), np.float32); mm = 1350 / (W * k)
    def line(p, q, w, a):
        n = max(2, int(np.hypot(*(q - p)) / 26)); t = np.linspace(0, 1, n + 1)[:, None]; P = p + (q - p) * t; P[1:-1] += r.normal(0, 3.2, (n - 1, 2)); L = np.zeros_like(A)
        for i in range(n): f = i / n; cv2.line(L, tuple(int(v * 16) for v in P[i]), tuple(int(v * 16) for v in P[i + 1]), float(a * (1 - .55 * f)), max(1, int(round(w * (1 - .5 * f)))), cv2.LINE_AA, 4)
        np.maximum(A, L, out=A); return P
    for cx, cy, R, n in ((.36, .52, 620, 21), (.71, .40, 380, 15)):
        c = np.array([cx * W * k, cy * H * k]); ang = np.sort((np.arange(n) + r.uniform(-.32, .32, n)) * 2 * np.pi / n); D = np.stack([np.cos(ang), np.sin(ang)], 1); E = R * r.uniform(.35, 1.25, n) * r.choice([1, 1, 1.7], n); [line(c, c + d * e, 3, .85) for d, e in zip(D, E)]
        for rad in (34, 58, 92, 140, 205, 290):
            for i in range(n):
                j = (i + 1) % n; q = rad * r.uniform(.88, 1.12, 2)
                if q[0] < E[i] and q[1] < E[j] and r.random() < 1.05 - rad / 420: line(c + D[i] * q[0], c + D[j] * q[1], 2, .7)
        Y, X = np.mgrid[0:H * k, 0:W * k]; d = np.hypot(X - c[0], Y - c[1]); g = r.random((H * k // 5 + 1, W * k // 5 + 1)).astype(np.float32); g = cv2.resize(g, (W * k, H * k), interpolation=cv2.INTER_NEAREST); A = np.maximum(A, np.clip(1.25 - d / 40, 0, 1) * (.45 + .55 * g)); A = np.maximum(A, np.clip(1 - d / 190, 0, 1) * .10)
    A = cv2.resize(A, (W, H), interpolation=cv2.INTER_AREA); tl.save("dp_crack", albedo=np.full((H, W, 3), (.72, .76, .76), np.float32), alpha=np.clip(A * 1.25, 0, .96), rough=flat(H, .25, W), metal=flat(H, 0., W))
@job
def upholstery(): cloth("upholstery", "dp_upholstery", .5, mean=(.185, .180, .165), contrast=1.0, chroma=.6, depth=.45)
@job
def knit(): cloth("knit", "dp_knit", .25, mean=(.52, .46, .36), contrast=.62, chroma=.8, depth=3.2, coarse=1.0, keep=.7, n=1024)
@job
def denim(): cloth("denim", "dp_denim", .5, contrast=.85, depth=.35)
@job
def burlap(): cloth("burlap", "dp_burlap", .5, mean=(.33, .24, .13), contrast=.85, depth=.7)
@job
def tweed(): cloth("tweed", "dp_tweed", .5, mean=(.12, .105, .085), contrast=.75, chroma=1.6, depth=.5)
@job
def camo(): cloth("camo", "dp_camo", .5, contrast=.9, chroma=.75, depth=.12, keep=.8)
@job
def botanical(): cloth("botanical", "dp_botanical", .5, contrast=.9, chroma=.85, depth=.10, keep=.9)
@job
def fur(): cloth("fur", "dp_fur", .5, mean=(.26, .125, .045), contrast=.9, chroma=1.0, depth=2.6, coarse=.9, keep=.6, rough=.95)
@job
def bark(): cloth("bark", "dp_bark", .5, mean=(.15, .115, .085), contrast=.9, chroma=1.3, depth=7, coarse=1.0, keep=.8)
@job
def quartz():
    n = 1024; a = tl.delight(src("quartz", n), n / 9, .15); a = tl.tone(a, (.60, .585, .545), .55, .7); g = noise(n, .4, 40, 400, 8); sp = tl.specks(n, 900, .8, 2.2, 5); a = mix(a, np.array([.28, .25, .20], np.float32), sp * .35); tl.save("dp_quartz", albedo=a, nrm=tl.normal(blur(noise(n, 1.4, 2, 30, 2), 3) * .00004, 1.0), ao=flat(n, 1.), rough=np.clip(.17 + .02 * g + .06 * sat(unit(noise(n, 1.7, 1, 20, 6)) - .5), .1, .5), metal=flat(n, 0.))
def tartan(out, base, bands, tile_m=.5, n=512, reps=3):
    """Woven check: bands = [(start, width, color)] in fractions of one repeat; warp and weft cross in a 2/2 twill."""
    N = n; px = np.arange(N); f = (px * reps / N) % 1.0; col = np.zeros((N, 3), np.float32) + hexlin(base)
    for a, w, c in bands: col[(f >= a) & (f < a + w)] = hexlin(c)
    X, Y = np.meshgrid(px, px); tw = ((X + Y) // 1) % 4 < 2; warp = col[X]; weft = col[Y]; A = np.where(tw[..., None], warp, weft).astype(np.float32); g = noise(N, .8, 30, 256, 3); A *= (.92 + .07 * g)[..., None]; fz = unit(noise(N, .6, 60, 256, 9)); A = A * (1 - .10 * fz[..., None]) + .02 * fz[..., None]
    H = (np.sin((X + Y) * np.pi / 2) * .5 + g * .35) * .00016; tl.save(out, albedo=A, nrm=tl.normal(H, tile_m), ao=.9 + .1 * tw, rough=np.clip(.90 + .05 * g, 0, 1), metal=flat(N, 0.))
@job
def plaid(): tartan("dp_plaid_red", "#8d1f1e", [(0, .30, "#191517"), (.42, .05, "#d8cdb4"), (.62, .16, "#24302a"), (.86, .03, "#c9a040")]); tartan("dp_plaid_blue", "#33496b", [(0, .28, "#16202f"), (.36, .05, "#a9b4bd"), (.58, .20, "#26344a"), (.88, .03, "#b8653a")])
@job
def wicker():
    """Woven rattan. Tile 0.25 m."""
    n = 512; X, Y = tl.grid(n); k = 12; row = np.floor(Y * k * 2); ph = (row % 2) * .5; u = (X * k + ph) % 1; v = (Y * k * 2) % 1; H = np.sin(np.pi * u) ** .5 * np.sin(np.pi * v) ** .6; g = unit(noise(n, .8, 6, 200, 4, ax=6)); t = np.random.default_rng(3).random((24, 12)).astype(np.float32)[(row.astype(int)) % 24, (np.floor(X * k + ph).astype(int)) % 12]; A = np.array([.38, .235, .11], np.float32) * (.55 + .5 * t + .25 * g)[..., None] * (.35 + .65 * H)[..., None]; tl.save("dp_wicker", albedo=A, nrm=tl.normal(H * .0032 + g * .0002, .25), ao=.35 + .65 * H, rough=np.clip(.62 + .15 * g, 0, 1), metal=flat(n, 0.))

# ------------------------------------------------------------------------------------------------ cut-out leaves
def cutout(name, lo=.12, hi=.26, crop=None, stem=True, hole=.0007):
    """Alpha from a plant photographed on white paper: anything clearly darker or more colored than the paper."""
    p = os.path.join(SRC, name + ".jpg"); im = np.asarray(Image.open(p).convert("RGB"), np.float32) / 255; h, w = im.shape[:2]; m = max(4, w // 40)
    bg = np.stack([cv2.GaussianBlur(cv2.resize(np.float32([[im[:m, :m, c].mean(), im[:m, -m:, c].mean()], [im[-m:, :m, c].mean(), im[-m:, -m:, c].mean()]]), (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 8) for c in range(3)], -1)
    mx, mn = im.max(-1), im.min(-1); sat_ = (mx - mn) / np.maximum(mx, .04); bsat = float((bg.max(-1) - bg.min(-1)).mean() / bg.max(-1).mean()); dark = 1 - step(.16, .30, mx); c = np.maximum(step(bsat + lo, bsat + hi, sat_) * (1 - .0 * dark), dark)      # shadows on the paper are gray: only color or real darkness counts as plant
    inv = cv2.connectedComponentsWithStats((c < .5).astype(np.uint8), connectivity=4); small = np.isin(inv[1], [i for i in range(1, inv[0]) if inv[2][i, 4] < w * h * .0002 or inv[2][i, 4] < w * h * hole and float(sat_[inv[1] == i].mean()) > bsat + .022]); c = np.where(small, 1.0, c).astype(np.float32); c = cv2.GaussianBlur(c, (0, 0), .8); a = step(.40, .78, c)
    lab = cv2.connectedComponentsWithStats((a > .4).astype(np.uint8), connectivity=8); keep = np.isin(lab[1], [i for i in range(1, lab[0]) if lab[2][i, 4] > w * h * .0004]); a = (a * cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8))).astype(np.float32)
    A = tl.lin(im); solid = a > .92; f = A * solid[..., None]; ws = solid.astype(np.float32)                              # bleed leaf color outward so no white rim is left
    for r in (2, 4, 8, 16, 32): bf = cv2.GaussianBlur(f, (0, 0), r); bw = cv2.GaussianBlur(ws, (0, 0), r); fill = bf / np.maximum(bw, 1e-5)[..., None]; hole = ws < .02; f = np.where(hole[..., None] & (bw > 1e-3)[..., None], fill * .02, f); ws = np.where(hole & (bw > 1e-3), .02, ws)
    C = f / np.maximum(ws, 1e-5)[..., None]; C = np.where(solid[..., None], A, C)
    if crop: x, y, cw, ch = [int(q * s) for q, s in zip(crop, (w, h, w, h))]; return C[y:y + ch, x:x + cw], a[y:y + ch, x:x + cw]
    return C, a
def tight(C, a, pad=.01):
    ys, xs = np.where(a > .3); p = int(pad * a.shape[0]); y0, y1, x0, x1 = max(0, ys.min() - p), min(a.shape[0], ys.max() + p), max(0, xs.min() - p), min(a.shape[1], xs.max() + p); return C[y0:y1, x0:x1], a[y0:y1, x0:x1]
LEAF = dict(                                                 # name: (x, y, w, h) in the 2048 atlas, source, rotation in quarter turns
    ficus_a=(0, 0, 640, 640, "ficus_a", 0), ficus_b=(640, 0, 640, 640, "ficus_b", 0), monstera=(1280, 0, 480, 520, "monstera", 0), fern=(1760, 0, 288, 640, "fern", 0), spruce_a=(0, 640, 640, 576, "spruce_a", 0), spruce_b=(640, 640, 576, 640, "spruce_b", 0),
    palm=(1216, 640, 640, 640, "palm", 0), snake=(0, 1216, 512, 560, "snake", 0), grass=(512, 1280, 576, 576, "grass", 0), poinsettia=(1088, 1280, 480, 480, "poinsettia_a", 0), mum=(1568, 1280, 240, 240, "mums_a", 0), mum2=(1808, 1280, 240, 240, "mums_a", 1), mums=(1568, 1520, 480, 480, "mums_b", 0), heather=(0, 1776, 512, 272, "heather", 0))
@job
def leaves():
    n = 2048; A = np.zeros((n, n, 3), np.float32) + np.array([.05, .09, .03], np.float32); al = np.zeros((n, n), np.float32); at = {}
    for k, (x, y, w, h, s, q) in LEAF.items():
        if k in ("ficus_a", "ficus_b", "monstera", "fern", "spruce_a", "spruce_b", "palm", "snake", "grass"): C, a = tight(*cutout(s, *((.10, .22) if k == "grass" else (.06, .16) if k == "ficus_a" else (.12, .26)), hole=.02 if k.startswith("ficus") else .0007))
        elif k == "poinsettia": C, a = cutout(s, .20, .35, (.13, .08, .74, .84)); yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0] - .5; r = np.hypot(xx * a.shape[0] / a.shape[1], yy); th = np.arctan2(yy, xx); a = a * np.clip((.46 + .05 * np.sin(th * 9) + .02 * np.sin(th * 23) - r) / .01, 0, 1)
        elif k in ("mum", "mum2"): C, a = cutout(s, .12, .25, (.24, .02, .34, .34) if k == "mum" else (.34, .32, .33, .34)); yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0] - .5; r = np.hypot(xx * a.shape[0] / a.shape[1], yy); rr = .46 + .025 * np.cos(np.arctan2(yy, xx) * 17); a = np.clip((rr - r) / .015, 0, 1)
        elif k == "mums": C = src(s); m = C.shape[0]; yy, xx = np.mgrid[0:m, 0:m] / m - .5; r = np.hypot(xx, yy); th = np.arctan2(yy, xx); rr = .455 + .022 * np.cos(th * 13) + .013 * np.cos(th * 29 + 1); a = np.clip((rr - r) / .008, 0, 1)
        else: C, a0 = cutout(s, .14, .26, (0, .30, 1, .70)); m, l = C.shape[:2]; yy, xx = np.mgrid[0:m, 0:l]; top = .12 + .10 * np.sin(xx / l * 37) * np.sin(xx / l * 11 + 1) + .05 * np.sin(xx / l * 90); a = a0 * np.clip((yy / m - top) / .02, 0, 1) * np.clip(np.minimum(xx, l - xx) / 14, 0, 1)
        if k.startswith("spruce"):                          # paper that shows between the needles is not plant
            mx, mn = C.max(-1), C.min(-1); pale = cv2.GaussianBlur(step(.52, .70, mn / np.maximum(mx, 1e-3)) * step(.10, .20, mx), (0, 0), 1.0); a = (a * (1 - np.clip(pale * 1.6, 0, 1))).astype(np.float32); ws = ((a > .9) & (pale < .02)).astype(np.float32); f_ = np.zeros_like(C); w_ = np.zeros_like(ws)
            for r_, g_ in ((2, 1), (6, .02), (24, .0004)): f_ += cv2.GaussianBlur(C * ws[..., None], (0, 0), r_) * g_; w_ += cv2.GaussianBlur(ws, (0, 0), r_) * g_
            C = np.where(ws[..., None] > .5, C, f_ / np.maximum(w_, 1e-9)[..., None]).astype(np.float32)
        if q: C = np.rot90(C, q); a = np.rot90(a, q)
        W, H = w - 12, h - 12; f = min(W / C.shape[1], H / C.shape[0]); cw, ch = int(C.shape[1] * f), int(C.shape[0] * f); C = cv2.resize(np.ascontiguousarray(C), (cw, ch), interpolation=cv2.INTER_AREA); a = cv2.resize(np.ascontiguousarray(a), (cw, ch), interpolation=cv2.INTER_AREA); X = x + 6 + (W - cw) // 2; Y = y + 6 + (H - ch) // 2
        A[y:y + h, x:x + w] = (C * a[..., None]).sum((0, 1)) / max(a.sum(), 1); A[Y:Y + ch, X:X + cw] = C; al[Y:Y + ch, X:X + cw] = a; at["lf_" + k] = dict(sheet="dp_leaves", rect=[X, Y, cw, ch], m=[1, ch / cw])
    l = lum(A); d = l - cv2.GaussianBlur(l, (0, 0), 14); h = np.tanh(d / .06) * .5 + .0; nr = tl.normal(blur(h, .8) * .0012, 1.0); A = np.clip(A * np.array([.92, .95, .90], np.float32), 0, .8); tl.save("dp_leaves", albedo=A, nrm=nr, ao=np.ones((n, n), np.float32), rough=np.clip(.50 + .25 * (.5 - np.tanh(d / .05)), .3, .8), metal=flat(n, 0.), alpha=al)
    p = os.path.join(HERE, "depts_atlas.json"); q = json.load(open(p)); q.update(at); json.dump(q, open(p, "w"), indent=0)
@job
def food():
    """Skins of fruit, vegetables and bread, 512 px cells; every cell wraps in u."""
    A = np.zeros((1024, 2048, 3), np.float32); N = np.zeros((1024, 2048, 3), np.float32) + np.array([0, 0, 1], np.float32); R = flat(1024, .5, 2048); AO = flat(1024, 1., 2048); n = 512
    def photo_or(name, fn):
        try: return src(name, n)
        except FileNotFoundError: return fn()
    X, Y = tl.grid(n); streak = lambda k, sd: unit(noise(n, 1.0, 2, 120, sd, ay=9 * k))
    p_apple = lambda: np.array([.40, .05, .035], np.float32) * (.55 + .8 * streak(1, 4))[..., None] + np.array([.18, .13, .03], np.float32) * (sat(streak(1, 6) * 2 - 1.15) + .4 * sat(unit(noise(n, 1.6, 1, 5, 8)) * 2 - 1.2))[..., None]
    def p_orange(): f1 = tl.cells(n, 2600, 5)[0]; f1 = f1[..., 0] if f1.ndim == 3 else f1; return np.array([.62, .22, .02], np.float32) * (.72 + .28 * sat(f1 / f1.max() * 2.2) + .06 * noise(n, 1.8, 1, 8, 2))[..., None]
    p_potato = lambda: np.array([.38, .26, .13], np.float32) * (.78 + .16 * noise(n, 1.1, 2, 90, 3) + .12 * noise(n, 1.8, 1, 8, 4))[..., None] - tl.specks(n, 46, 2, 7, 7)[..., None] * .10
    def p_cabbage(): v = np.abs(np.sin((X * 5 + .10 * noise(n, 1.6, 1, 6, 3)) * np.pi)); w = np.abs(np.sin((Y * 7 + np.abs((X * 5) % 1 - .5) * 2.2 + .12 * noise(n, 1.6, 1, 9, 5)) * np.pi)); vein = np.maximum(np.exp(-v * 9), .7 * np.exp(-w * 10)); return np.array([.26, .40, .14], np.float32) * (.75 + .12 * noise(n, 1.4, 1, 30, 9))[..., None] + np.array([.34, .38, .24], np.float32) * vein[..., None]
    def p_crust(): g = unit(noise(n, 1.7, 1, 40, 3)); cut = np.exp(-np.abs(np.sin((Y * 5 + X * .8 + .05 * noise(n, 1.5, 1, 5, 6)) * np.pi)) * 7); a = mix(np.array([.46, .22, .07], np.float32), np.array([.20, .075, .022], np.float32), g); a = mix(a, np.array([.66, .47, .25], np.float32), cut * .85); return mix(a, np.array([.75, .70, .60], np.float32), sat(noise(n, 1.0, 2, 160, 8) * .3 - .12) * .8)
    def put(name, a, h, r): x, y = dn.FOOD[name]; s = np.s_[y * n:y * n + n, x * n:x * n + n]; A[s] = np.clip(a, 0, .85); N[s] = tl.normal(h, .25); R[s] = np.clip(r, .08, 1)
    V = np.linspace(1, 0, n, dtype=np.float32)[:, None] * np.ones((1, n), np.float32)                                   # 1 at the top (stem)
    ap = tl.delight(photo_or("apple", p_apple), 60, .3); l = unit(lum(ap)); base = tl.tone(ap, (.30, .020, .016), .8, 1.0); st = sat(V * 1.5 - .95); base = mix(base, np.array([.34, .20, .05], np.float32), st * .75); sp = tl.specks(n, 420, .7, 1.8, 3); base = mix(base, np.array([.55, .40, .24], np.float32), sp * .45); put("apple", base, blur(noise(n, 1, 3, 30, 2), 2) * .0001, .22 + .1 * unit(noise(n, 1.2, 2, 40, 5)))
    g = tl.tone(ap, (.26, .34, .045), .55, .15); g = mix(g, np.array([.36, .30, .08], np.float32), st * .5); g = mix(g, np.array([.55, .60, .30], np.float32), sp * .5); put("green_apple", g, blur(noise(n, 1, 3, 30, 2), 2) * .0001, .22 + .1 * unit(noise(n, 1.2, 2, 40, 5)))
    og = photo_or("orange", p_orange); og = tl.delight(og, 50, .2); h = relief(og, n, .5, 1, .2); put("orange", tl.tone(og, (.66, .20, .012), .6, .6), h, .36 + .1 * (.5 - unit(lum(og)))); put("lemon", tl.tone(og, (.66, .47, .035), .5, .3), h, .36 + flat(n, 0.))
    po = tl.delight(photo_or("potato", p_potato), 60, .4); put("potato", tl.tone(po, (.36, .235, .115), .8, .8), relief(po, n, .9, 1, .8), .82 + flat(n, 0.)); on = tl.tone(po, (.38, .15, .045), .45, .4); str_ = np.sin(np.linspace(0, 1, n)[None, :] * np.pi * 2 * 26 + 2 * noise(n, 1.5, 1, 6, 3)); on *= (1 + .18 * str_)[..., None]; put("onion", on, str_ * .00012, .34 + flat(n, 0.))
    cb = tl.delight(photo_or("cabbage", p_cabbage), 90, .6); put("cabbage", tl.tone(cb, (.33, .46, .19), .95, .9), relief(cb, n, 3.0, .6, 1.0), .42 + flat(n, 0.)); cr = tl.delight(photo_or("crust", p_crust), 80, .5); cr = tl.tone(cr, (.42, .20, .065), 1.0, .9); put("crust", cr, relief(cr, n, 1.8, 1, .8), .62 + flat(n, 0.))
    tl.save("dp_food", albedo=A, nrm=N, ao=AO, rough=R, metal=flat(1024, 0., 2048))

@job
def pile():
    """Heaped fruit seen from above for the far version of the produce stand: 2 x 2 cells of 0.94 x 0.57 m (apple, orange / potato, cabbage), painted from dp_food."""
    n = 256; A = np.zeros((512, 512, 3), np.float32); N = np.zeros_like(A) + np.array([0, 0, 1], np.float32); O = flat(512, 1.); R = flat(512, .5); g = np.random.default_rng(4); F = tl.lin(np.asarray(Image.open(os.path.join(tl.TEX, "dp_food_a.png")).convert("RGB"), np.float32) / 255); mw, mh = .94, .57
    skin = lambda nm: F[dn.FOOD[nm][1] * 512 + 100:dn.FOOD[nm][1] * 512 + 412, dn.FOOD[nm][0] * 512 + 100:dn.FOOD[nm][0] * 512 + 412]; Y, X = np.mgrid[0:n, 0:n].astype(np.float32); X = (X + .5) / n * mw; Y = (Y + .5) / n * mh
    for c, (nm, rad) in enumerate((("apple", .036), ("orange", .040), ("potato", .038), ("cabbage", .085))):
        H = flat(n, -9.); C = np.zeros((n, n, 3), np.float32); M = np.zeros((n, n, 3), np.float32); st = rad * 1.86
        for j in range(int(mh / (st * .87)) + 2):
            for i in range(int(mw / st) + 2):
                x = (i + .5 * (j % 2)) * st + g.uniform(-.12, .12) * rad; y = j * st * .87 + g.uniform(-.12, .12) * rad; k = rad * g.uniform(.92, 1.06); z = g.uniform(-.3, .3) * rad; dx, dy = (X - x) / k, (Y - y) / k; d2 = dx * dx + dy * dy; h = z + k * np.sqrt(np.maximum(0, 1 - d2)); t = (d2 < 1) & (h > H); s = skin("green_apple" if nm == "apple" and x > mw - .30 else "onion" if nm == "potato" and x < .27 else nm); u, v = (np.clip(dx * 140 + 156, 0, 311)).astype(int), (np.clip(dy * 140 + 156, 0, 311)).astype(int); q = g.uniform(.8, 1.12)
                H[t] = h[t]; C[t] = s[v, u][t] * q; M[..., 0][t] = dx[t]; M[..., 1][t] = -dy[t]
        gap = H < -1; ao = np.clip(1 - (blur(np.where(gap, -rad, H), 5) - np.where(gap, -rad, H)) / rad * 1.5, .12, 1); ao[gap] = .1; nz = np.sqrt(np.maximum(.15, 1 - M[..., 0] ** 2 - M[..., 1] ** 2)); s = np.s_[c // 2 * n:c // 2 * n + n, c % 2 * n:c % 2 * n + n]; A[s] = np.clip(C * (.35 + .65 * ao)[..., None], .004, .85); N[s] = np.dstack([M[..., 0] * .8, M[..., 1] * .8, nz]) / np.sqrt((M[..., 0] * .8) ** 2 + (M[..., 1] * .8) ** 2 + nz ** 2)[..., None]; O[s] = ao; R[s] = dict(apple=.30, orange=.42, potato=.8, cabbage=.45)[nm]
    tl.save("dp_pile", albedo=A, nrm=N, ao=O, rough=R, metal=flat(512, 0.))

@job
def pvc():
    """Strip curtain: four old PVC strips side by side (one column each), 3 m from the hem (v = 0) to the rail. Clear plastic gone yellow and gray: scuffed at hand height, black tracks and splashes low down, thick bright edges."""
    n = 1024; Y, X = np.mgrid[0:n, 0:n].astype(np.float32) / n; v = 1 - Y; c = np.floor(X * 4); u = X * 4 - c; z = v * 3; r = np.random.default_rng(3); k = lambda f: f[(c.astype(int) % 4)]
    edge = np.maximum(np.exp(-u * 255 / 3.2), np.exp(-(1 - u) * 255 / 3.2)); far = noise(n, 1.7, 2, 40, 1); fine = noise(n, .9, 20, 300, 2); smear = unit(blur(noise(n, 1.2, 4, 120, 3), 26, 2)); hand = np.exp(-((z - 1.25 - .06 * far) / .42) ** 2); low = 1 - step(.05, .75, z + .12 * far); ribs = .5 + .5 * np.sin(z / .062 * 2 * np.pi + far * .5)
    sc = np.zeros((n, n), np.float32)
    for ang, cnt, L, w in ((np.pi / 2, 260, .10, 1.0), (np.pi / 2 + .5, 70, .06, 1.2), (.2, 60, .03, 1.0)): sc = np.maximum(sc, tl.scratches(n, cnt, L, w, seed=int(L * 1000), angle=ang, spread=.35, curve=.5)[..., None][..., 0])
    haze = .31 + .05 * far + .05 * k(np.array([0, 1.2, .3, .8], np.float32)); scuff = sat(sc * (.35 + .65 * hand)) * .55 + step(.55, 1, smear) * (.10 + .30 * hand); dirt = sat(low * (.42 + .30 * smear + .10 * fine)); splash = tl.specks(n, 420, 1.0, 7.0, seed=8) * (1 - step(.15, 1.1, z)) * .7
    al = np.clip(haze + scuff * .8 + dirt * .75 + splash * .6 + edge * .55 + .035 * ribs, .14, .93); col = mix(np.array([.46, .45, .34], np.float32), np.array([.62, .61, .55], np.float32), sat(scuff * 1.4)); col = mix(col, np.array([.105, .095, .080], np.float32), sat(dirt * 1.1 + splash)); col = mix(col, np.array([.60, .59, .45], np.float32), edge * .7) * (1 + .05 * fine)[..., None]
    h = .0011 * ribs * .35 + .0016 * blur(far, 6) + .0009 * np.cos((u - .5) * 2.4); tl.save("dp_pvc", albedo=np.clip(col, .02, .85), alpha=al, nrm=tl.normal(h.astype(np.float32), .99, 3.0), ao=flat(n, 1.), rough=np.clip(.20 + .45 * sat(scuff * 1.3) + .45 * dirt + .03 * fine, .08, .95), metal=flat(n, 0.))

@job
def bread():
    """Sandwich bread in its printed bag. Two wraps (upper 800 rows): u runs around the loaf from the seam below over the top (u = .5) back to the seam, v along it from the twist (bottom) to the
    heel (top), 0.44 x 0.30 m. Last 224 rows, square cells: heel A, heel B, bag end A, bag end B."""
    W, H, h, c = 1024, 698, 400, 224; g = np.random.default_rng(3); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X = (X + .5) / W; v = 1 - (Y + .5) / H; a = np.abs(X - .5); A = np.zeros((1024, 1024, 3), np.float32) + .02; Z = flat(1024, 0.); R = flat(1024, .3); O = flat(1024, 1.); L = lambda *q: np.array([hexlin(x) for x in q], np.float32)
    ser = lambda s: ImageFont.truetype("/usr/share/fonts/noto/NotoSerif-Black.ttf", s) if os.path.exists("/usr/share/fonts/noto/NotoSerif-Black.ttf") else bold(s)
    def pleat(p, k, sd):
        """Folded film across p (k folds): a bright edge with its shadow beside it, every fold a little different. 1 = edge, below 0 = shadow."""
        r = np.random.default_rng(sd).random((3, 64)); i = np.floor(p * k).astype(int) % 64; f = p * k - np.floor(p * k); m_ = .35 + .3 * r[1][i]; w_ = .05 + .07 * r[2][i]; return (.35 + .65 * r[0][i]) * (np.exp(-((f - m_) / w_) ** 2) - .7 * np.exp(-((f - m_ - 2.2 * w_) / (1.6 * w_)) ** 2))
    folds = lambda k, sd: np.clip(pleat(X + .0035 * noise(H, 1.8, 1, 5, sd, m=W), k, sd) + .6 * pleat(X + .0035 * noise(H, 1.8, 1, 5, sd + 100, m=W), k * 2 + 5, sd + 1), -.7, 1)      # pleats that run into the twist
    for w, (side, top, low, ink, pale, name, sub, line) in enumerate((("#e0bd86", "#a9652a", "#bb8145", "#a5331f", "#fff3d6", ("Loaf", "Language"), "SOFT WHITE SANDWICH", "20 SLICES. FEW WORDS."), ("#a9763f", "#6f401c", "#8a5a2b", "#33502f", "#f6eed8", ("Against", "the Grain"), "12 WHOLE GRAINS, NO APOLOGY", "CONTAINS OPINIONS AND SESAME"))):
        S_, T_, B_ = L(side, top, low); C = mix(mix(np.broadcast_to(S_, (H, W, 3)), T_, 1 - step(.10, .27, a + .012 * noise(H, 1.6, 2, 14, 7 + w, m=W))), B_, step(.35, .39, a)); C = C * (1 + .07 * noise(H, 1.2, 4, 200, 11 + w, m=W))[..., None]
        if w: s = np.stack([tl.specks(1024, 520, 2.0, 4.2, 40 + w)[:H], tl.specks(1024, 260, 2.0, 4.0, 50 + w)[:H]]); C = mix(C, L("#d9b98a")[0], s[0] * (1 - step(.2, .3, a)) * .85); C = mix(C, L("#3c2412")[0], s[1] * (1 - step(.2, .3, a)) * .7)
        f = (Y + 2.2 * noise(H, 1.8, 1, 6, 21 + w, m=W)) / 27.9; k = np.floor(f).astype(int); f = np.abs(f - k - .5) * 2; cut = step(.80, .99, f); C = C * (.88 + .24 * g.random(80)[k % 80])[..., None] * (1 - .72 * cut)[..., None]                    # slices of 12 mm
        pl = folds(21, 5 + w) * (1 - step(.03, .24, v)) + .8 * folds(15, 9 + w) * step(.86, .99, v); wr = noise(H, 1.35, 2, 26, 31 + w, m=W, ay=.45); rg = np.exp(-np.abs(wr) * 5.5); C = mix(C, L("#efe6d4")[0], np.clip(.06 + .42 * pl + .05 * rg, 0, .6)) * (1 - .45 * sat(-pl))[..., None]                          # clear film: gray veil, bright pleats
        ss = 2; im = Image.new("L", (W * ss, H * ss), 0); d = ImageDraw.Draw(im); band = Image.new("L", (W * ss, H * ss), 0); e = ImageDraw.Draw(band); wave = lambda y, am: [(x * ss, (y + am * math.sin(x / W * math.tau * (6 if w == 0 else 4) + w)) * ss) for x in range(0, W + 8, 8)]
        e.polygon(wave(178, 9) + wave(512, 9)[::-1], fill=255); [e.line(wave(q, 9), fill=255, width=5 * ss) for q in (164, 526)]; e.line(wave(80, 4), fill=255, width=9 * ss); e.line(wave(618, 4), fill=255, width=9 * ss)
        t = lambda x, y, s, fnt, d=d: d.text((x * ss, y * ss), s, font=fnt, fill=255, anchor="mm")
        t(512, 264, name[0], ser((86 if w == 0 else 74) * ss)); t(512, 346, name[1], ser((66 if w == 0 else 62) * ss)); t(512, 418, sub, bold((25 if w == 0 else 19) * ss)); d.rectangle([372 * ss, 447 * ss, 652 * ss, 450 * ss], fill=255); t(512, 473, "NET WT 20 OZ (567 g)", bold(19 * ss))
        for sg, x in ((-1, 232), (1, 792)):                  # the sides are read from the side: lines run along the loaf
            q = Image.new("L", (334 * ss, 150 * ss), 0); r = ImageDraw.Draw(q); r.text((167 * ss, 44 * ss), " ".join(name), font=ser((36 if w == 0 else 31) * ss), fill=255, anchor="mm"); r.text((167 * ss, 84 * ss), sub, font=bold(17 * ss), fill=255, anchor="mm"); r.rectangle([20 * ss, 101 * ss, 314 * ss, 103 * ss], fill=255); r.text((167 * ss, 121 * ss), line, font=bold(14 * ss), fill=255, anchor="mm"); q = q.rotate(-90 if sg < 0 else 90, expand=True); im.paste(q, (x * ss - q.width // 2, 345 * ss - q.height // 2), q)
        fac = np.asarray(band.resize((W, H), Image.LANCZOS), np.float32) / 255; txt = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255; I, Pa = L(ink, pale); Ik = np.broadcast_to(I, (H, W, 3)) * (1 + .05 * noise(H, 1.0, 3, 60, 61 + w, m=W) + .10 * rg)[..., None]
        if w: arc = step(-.004, .004, .046 - (Y / H - .245) - .55 * (X - .5) ** 2 * 1.0) * (a < .19); Ik = mix(Ik, L("#e0a93c")[0], arc * step(.0, .006, Y / H - .235) * 0)
        C = mix(C, mix(Ik, Pa, txt), fac * .97); ht = .0011 * pl + .00055 * rg + .00030 * wr - .0006 * cut * (1 - fac); q = np.s_[w * h:w * h + h]; rs = lambda x: cv2.resize(x.astype(np.float32), (W, h), interpolation=cv2.INTER_AREA)
        A[q] = rs(C); Z[q] = rs(ht); R[q] = rs(np.clip(.20 + .08 * fac + .06 * unit(wr) + .10 * pl, 0, 1)); O[q] = rs(1 - .35 * cut * (1 - fac) - .45 * sat(-pl))
        # heel: the end slice behind pleated film; bag end: gathered film with a stripe
        y, x = np.mgrid[0:c, 0:c].astype(np.float32); x = (x + .5) / c * 2 - 1; y = 1 - (y + .5) / c * 2; rr = np.hypot(x, y); th = np.arctan2(y, x) / math.tau + .5; ns = lambda b, lo, hi, sd: noise(c, b, lo, hi, sd); box_ = np.maximum(np.abs(x), np.abs(y)); crumb = L("#ead3a6" if w == 0 else "#b98c58")[0] * (1 + .08 * ns(1.0, 6, 90, 71 + w))[..., None]; E = mix(crumb, T_ * 1.1, step(.70, .93, box_ + .02 * ns(1.4, 1, 9, 73)))
        star = np.clip(pleat(th + .007 * ns(1.8, 1, 4, 75 + w), 9, 80 + w) + .7 * pleat(th + .007 * ns(1.8, 1, 4, 85 + w), 17, 90 + w), -.7, 1) * step(.05, .5, rr); E = mix(E, L("#f2ead9")[0], np.clip(.08 + .45 * star, 0, .6)) * (1 - .4 * sat(-star))[..., None]; s = np.s_[2 * h:, w * c:w * c + c]; A[s] = E; Z[s] = .0010 * star; R[s] = np.clip(.24 + .10 * star, 0, 1); O[s] = 1 - .4 * sat(-star)
        tw = .45 + .55 * np.clip(pleat(x * (.36 + .14 * (1 - y) / 2) + .5 + .010 * ns(1.8, 1, 4, 77 + w), 9, 77 + w) + .6 * pleat(x * .45 + .5 + .010 * ns(1.8, 1, 4, 87 + w), 15, 97 + w), -.8, 1); E = mix(L("#a9a294")[0], L("#efe9dc")[0], .25 + .75 * tw); E = mix(E, I, step(.25, .30, y) * (1 - step(.66, .71, y)) * .92); s = np.s_[2 * h:, (2 + w) * c:(3 + w) * c]; A[s] = E * (.6 + .4 * tw)[..., None]; Z[s] = .0012 * tw; R[s] = .28; O[s] = .55 + .45 * tw
    N = np.zeros((1024, 1024, 3), np.float32); N[:h] = tl.normal(Z[:h], .44, .30); N[h:2 * h] = tl.normal(Z[h:2 * h], .44, .30); N[2 * h:] = tl.normal(Z[2 * h:], .52, .115); tl.save("dp_bread", albedo=np.clip(A, .004, .85), nrm=N, ao=np.clip(O, .2, 1), rough=R, metal=flat(1024, 0.))

# ------------------------------------------------------------------------------------------------ our own guns, seen from the side
GUN_SETS = [(n, "xXzZ") for n in ("wpn_hrifle", "wpn_shotgun", "wpn_sniper", "wpn_rifle", "wpn_smg", "wpn_lmg")] + [("wpn_crossbow", "Z"), ("wpn_revolver", "X"), ("wpn_pistol", "X"), ("wpn_mpistol", "X"), ("att_scope4", "xXZ"), ("att_holo", "xXZ"), ("att_suppressor", "xXZ"), ("att_laser", "xXZ")]
@job
def guns():
    """Pictures of the finished weapon meshes (data/mesh/wpn_*, att_*) for the shop displays seen from afar: color, bumps, gloss and outline, 380 px per meter.
    Views: x and X = from the left and the right side, Z = from above, z = from below. Axes as in Blender: barrel +Y, up +Z. Run it again (and depts_sport.py) when a weapon changes."""
    sys.path.insert(0, os.path.join(ROOT, "art", "map")); import bfio, glob, struct
    PPM, SS, n = 380, 3, 1024; mats = {}; tex = {}; [mats.update(json.load(open(f))) for f in glob.glob(os.path.join(ROOT, "data", "materials", "*.json"))]
    def picture(t):
        if t not in tex: f = os.path.join(tl.TEX, os.path.basename(t) + ".png"); im = np.asarray(Image.open(f).convert("RGB"), np.float32) / 255; tex[t] = tl.lin(im) if t.endswith("_a") else im
        return tex[t]
    def parts(name, skip=("mag", "magx", "box", "belt", "rounds", "loader", "bolt_ammo", "coil", "dart", "string")):
        b = open(os.path.join(ROOT, "data", "mesh", name + ".bfm"), "rb").read(); nl, ns, nk = struct.unpack_from("<7I", b, 0)[4:]; o = 92 + 12 * nl + 56 * ns; out = [(name, (0, 0, 0))]
        for k in range(nk if name.startswith("wpn_") else 0):
            r = b[o + 64 * k:o + 64 * k + 64]; nm = r[:36].split(b"\0")[0].decode(errors="ignore"); x, y, z = struct.unpack_from("<3f", r, 36)
            if nm not in skip and os.path.exists(os.path.join(ROOT, "data", "mesh", f"{name}_{nm}.bfm")): out.append((f"{name}_{nm}", (x, -z, y)))
        return out
    FR = dict(X=((0, 1, 0), (0, 0, 1), (1, 0, 0)), x=((0, -1, 0), (0, 0, 1), (-1, 0, 0)), Z=((0, -1, 0), (1, 0, 0), (0, 0, 1)), z=((0, 1, 0), (1, 0, 0), (0, 0, -1)))          # right, up, toward the viewer
    cells = []
    for name, views in GUN_SETS:
        P, N, U, K = [], [], [], []
        for part, off in parts(name):
            d = bfio.mesh_data(part, 0 if name.startswith("att_") else 1); t = d["tri"]; g = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1); P.append((g(d["pos"]) + np.array(off, np.float32))[t]); N.append(g(d["nrm"])[t]); U.append(d["uv0"][t]); K += [d["names"][i] for i in d["mat"]]
        P, N, U = np.concatenate(P), np.concatenate(N), np.concatenate(U)
        for v in views:
            u, w, s = (np.array(q, np.float32) for q in FR[v]); q = np.stack([P @ u, P @ w, P @ s], -1); lo = q[..., :2].min((0, 1)) - .006; hi = q[..., :2].max((0, 1)) + .006; k = PPM * SS; W, H = [int(math.ceil((hi[i] - lo[i]) * PPM)) for i in (0, 1)]; W2, H2 = W * SS, H * SS
            Zb = np.full((H2, W2), -9., np.float32); A = np.zeros((H2, W2, 3), np.float32); O = np.zeros((H2, W2, 3), np.float32); Nn = np.zeros((H2, W2, 3), np.float32); px = (q[..., 0] - lo[0]) * k - .5; py = (hi[1] - q[..., 1]) * k - .5; nn = np.stack([N @ u, N @ w, N @ s], -1)
            for i in range(len(P)):
                x, y = px[i], py[i]; D = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
                if D > -1e-6: continue                       # seen from behind (rows run downward)
                x0, x1, y0, y1 = max(0, int(math.ceil(x.min() - .01))), min(W2 - 1, int(x.max() + .01)), max(0, int(math.ceil(y.min() - .01))), min(H2 - 1, int(y.max() + .01))
                if x1 < x0 or y1 < y0: continue
                Y, X = np.mgrid[y0:y1 + 1, x0:x1 + 1]; b1 = ((X - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (Y - y[0])) / D; b2 = ((x[1] - x[0]) * (Y - y[0]) - (X - x[0]) * (y[1] - y[0])) / D; b0 = 1 - b1 - b2; z = b0 * q[i, 0, 2] + b1 * q[i, 1, 2] + b2 * q[i, 2, 2]; e = -.02; m = (b0 >= e) & (b1 >= e) & (b2 >= e) & (z > Zb[y0:y1 + 1, x0:x1 + 1])
                if not m.any(): continue
                Y, X, b0, b1, b2 = Y[m], X[m], b0[m][:, None], b1[m][:, None], b2[m][:, None]; Zb[Y, X] = z[m]; uv = b0 * U[i, 0] + b1 * U[i, 1] + b2 * U[i, 2]; Nn[Y, X] = b0 * nn[i, 0] + b1 * nn[i, 1] + b2 * nn[i, 2]; M = mats.get(K[i]) or {}; M = M if "albedo" in M or not K[i].endswith("_irons") else mats[K[i][:-6]]; tint = np.array(M.get("tint", (1, 1, 1)), np.float32)
                if "albedo" in M: a = picture(M["albedo"]); hh, ww = a.shape[:2]; r_, c_ = (uv[:, 1] % 1 * hh).astype(int) % hh, (uv[:, 0] % 1 * ww).astype(int) % ww; A[Y, X] = a[r_, c_] * tint; o = picture(M["orm"]); h3, w3 = o.shape[:2]; O[Y, X] = o[r_ * h3 // hh, c_ * w3 // ww]
                else: A[Y, X] = tint * (.12 if M.get("mode") == "glass" else 1); O[Y, X] = (1, M.get("rough", .4), M.get("metal", 0))
            al = (Zb > -8).astype(np.float32); al = cv2.morphologyEx(al, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); hit = (Zb > -8).astype(np.float32)[..., None]; f = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA); c = np.maximum(f(hit[..., 0]), 1e-4)[..., None]; got = f(hit[..., 0]) > .02
            A1, O1, N1 = f(A * hit) / c, f(O * hit) / c, f(Nn * hit) / c; a1 = f(al)
            for _ in range(10):                              # colors run a little over the edge
                g_ = got.astype(np.float32); s_ = cv2.blur(g_, (3, 3)) * 9; new = ~got & (s_ > .5)
                for a in (A1, O1, N1): a[new] = (cv2.blur(a * g_[..., None], (3, 3)) * 9)[new] / s_[new][:, None]
                got |= new
            cells.append((f"gn_{name}_{'left' if v == 'x' else 'right' if v == 'X' else 'top' if v == 'Z' else 'under'}", W, H, A1, O1, N1, a1, got, [float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])]))
    cells.sort(key=lambda c: -c[2]); A = np.zeros((n, n, 3), np.float32) + .02; R = np.zeros((n, n, 3), np.float32) + np.array([1, .5, .3], np.float32); Nn = np.zeros((n, n, 3), np.float32) + np.array([0, 0, 1], np.float32); al = np.zeros((n, n), np.float32); at = {}; shelves = []; top = 4          # [y, height, next free x]
    for name, W, H, A1, O1, N1, a1, got, box in cells:
        sh = next((q for q in shelves if q[1] >= H and q[2] + W + 4 <= n), None)
        if sh is None: sh = [top, H, 4]; shelves.append(sh); top += H + 8; assert top <= n, "sheet full"
        x, y = sh[2], sh[0]; sh[2] += W + 8
        g_ = got[..., None]; A[y:y + H, x:x + W] = np.where(g_, A1, A[y:y + H, x:x + W]); R[y:y + H, x:x + W] = np.where(g_, O1, R[y:y + H, x:x + W]); Nn[y:y + H, x:x + W] = np.where(g_, N1, Nn[y:y + H, x:x + W]); al[y:y + H, x:x + W] = a1; at[name] = dict(sheet="dp_guns", rect=[x, y, W, H], m=[W / PPM, H / PPM], box=[round(b, 4) for b in box])
    Nn[..., 2] = np.maximum(Nn[..., 2], .12); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True); al = np.clip((al - .5) * 1.6 + .62, 0, 1)          # a trace fatter, so thin barrels last in the distance
    tl.save("dp_guns", albedo=np.clip(A, .004, .8), nrm=Nn, ao=R[..., 0], rough=np.clip(R[..., 1], .08, 1), metal=R[..., 2], alpha=al); p = os.path.join(HERE, "depts_atlas.json"); q = json.load(open(p)); q = {k: v for k, v in q.items() if not k.startswith("gn_")}; q.update(at); json.dump(q, open(p, "w"), indent=0); print("    rows used", top, "of", n)

if __name__ == "__main__":
    want = sys.argv[1:] or list(JOBS)
    for w in want:
        try: JOBS[w](); print("done", w, flush=True)
        except FileNotFoundError as e: print("skipped", w, "- source photo missing:", e, flush=True)
