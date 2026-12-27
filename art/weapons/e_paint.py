"""Additions of the fourth weapons artist to c_paint.py: satin nickel, tailor's tape, white stove enamel, stainless washing drum, cast aluminium, concrete, towel, a sock, braided iron cord, own stickers.
    <venv python> e_paint.py <gun> <workdir> [--cpu]          normally started by e_build.py
Extra marks (g.marks.append, gun millimetres):
    dict(kind="holes", at=(x, y, z), axis=(0, 1, 0), r=mm, t=(from, to), n=holes round, pitch=mm along, d=mm, only=tag, skip=[(degrees from, to, y from, to), ...])     perforated sheet round an axis: rows of pressed holes
    dict(kind="glass", at=(x, y, z), r=mm, amount, open=angle, only)                                                                               ring of a wet glass on the side of a wooden stock
    dict(kind="lime", at=(x, y, z), r=mm, amount, only)                                                                                          dried water: milky rings with a sharp rim
    dict(kind="tailor", pts=[(x, y, z), ...], w=mm, dash=mm, gap=mm, reach=mm, only=tag)                                                         a seam sewn into steel with gold wire"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np, torch
import common_paint as cp
import c_paint as c3
from c_paint import RECIPES, LABELS, SPECIAL, DUST, CPainter, plastic, _fit, _hand, _tint, _axis, _worn_plastic, _used, _voronoi, _grown, INKK, PAPER, GREEN, ORANGE, CREAM, RED
from common_paint import fbm, spread, smooth, sat, lerp, _font, _bars, _canvas, _logo
from PIL import Image, ImageDraw

RECIPES.update(
    nickel=dict(base=(.470, .447, .405), metal=1, rough=.30, bare=(.64, .62, .59), bare_rough=.19, wear=1.0, grain=.0010, lines=.0026, var=.12, dust=1.0, tarnish=.20, patina=.12),
    tape_measure=dict(base=(.62, .400, .040), metal=0, rough=.44, wear=.6, grain=.0022, var=.08, dust=1.1, plastic=1, nick=.52, weave=.85),
    castalu=dict(base=(.300, .300, .295), metal=.92, rough=.50, bare=(.64, .64, .63), bare_rough=.26, wear=1.35, grain=.0125, lines=0, var=.18, dust=1.2, oil=.45, patina=.18),
    gunbarrel=dict(base=(.098, .097, .099), metal=.92, rough=.38, bare=(.42, .41, .39), bare_rough=.26, wear=1.35, grain=.0030, lines=.0016, var=.22, dust=.8, patina=.32, oil=.55),
    clampsteel=dict(base=(.47, .47, .465), metal=1, rough=.27, bare=(.66, .66, .65), bare_rough=.19, wear=.7, grain=.0006, lines=.0016, var=.14, dust=.9, tarnish=.30),
    nylon=plastic((.50, .475, .405), .46, .62, .0016), hose=plastic((.215, .222, .226), .47, .40, .0050, dust=1.9), seal=plastic((.058, .060, .064), .60, .15, .0070, dust=1.5), bakelite=plastic((.0150, .0098, .0080), .20, .11, .0005, dust=.8), tub=plastic((.0105, .0800, .0560), .36, .17, .0032, dust=1.0),
    panel_face=dict(base=(.50, .50, .49), metal=1, rough=.37, bare=(.62, .62, .61), bare_rough=.26, wear=.25, grain=.0006, lines=.0036, var=.05, dust=.7, tarnish=.10), lamp_red=plastic((.42, .020, .012), .14, .3, 0), lamp_green=plastic((.030, .30, .080), .14, .3, 0),
    # lunch to take along (Carry Out)
    cutlery=dict(base=(.50, .49, .47), metal=1, rough=.24, bare=(.66, .66, .65), bare_rough=.18, wear=.8, grain=.0006, lines=.0022, var=.12, dust=.7, tarnish=.20), cuplid=plastic((.0125, .0120, .0125), .27, .12, .0010), chocolate=plastic((.050, .021, .010), .25, .16, .0030),
    ketchup=plastic((.42, .022, .012), .24, .50, .0006), rubberband=plastic((.40, .235, .105), .58, .55, .0040), lacquer=plastic((.120, .010, .006), .17, .42, .0008),
    # far too much of everything (Overstock)
    nailhead=dict(base=(.150, .120, .098), metal=.85, rough=.50, bare=(.50, .48, .46), bare_rough=.28, wear=1.2, grain=.0060, lines=0, var=.24, dust=.9, patina=.55), nailsteel=dict(base=(.37, .365, .36), metal=1, rough=.31, bare=(.62, .61, .60), bare_rough=.21, wear=.8, grain=.0008, lines=.0020, var=.12, dust=.7, tarnish=.30),
    # darts and a loyalty card (Triple Points)
    wirechrome=dict(base=(.50, .50, .49), metal=1, rough=.25, bare=(.66, .66, .65), bare_rough=.20, wear=.6, grain=.0004, lines=0, var=.12, dust=.6, tarnish=.28), flightred=plastic((.430, .020, .013), .17, .46, .0005), flightcream=plastic((.560, .500, .385), .20, .42, .0005), flightgreen=plastic((.016, .185, .075), .17, .40, .0005),
    # the old family wagon (Family Size)
    carchrome=dict(base=(.560, .560, .555), metal=1, rough=.135, bare=(.150, .078, .038), bare_rough=.60, wear=.34, grain=.0005, lines=0, var=.07, dust=.8, tarnish=.16), carglass=plastic((.0085, .0120, .0130), .075, .20, .0003, dust=1.5), mirrorglass=dict(base=(.780, .790, .800), metal=1, rough=.050, bare=(.30, .29, .27), bare_rough=.40, wear=.25, grain=.0002, lines=0, var=.04, dust=.9),
    piping=plastic((.500, .440, .320), .42, .45, .0020), ivoryknob=plastic((.560, .480, .330), .19, .40, .0005), platewhite=plastic((.540, .545, .505), .33, .42, .0012),
    # drinks by the truck load (Wholesale)
    crateyellow=plastic((.560, .285, .0165), .44, .44, .0055, dust=1.7), hosered=plastic((.300, .0145, .0105), .36, .34, .0030, dust=1.3), gaugeface=plastic((.600, .590, .545), .24, .40, .0003), porcelain=plastic((.620, .605, .560), .085, .40, .0002),
    roller=plastic((.385, .350, .270), .47, .50, .0045, dust=1.9), foam_grip=dict(base=(.024, .024, .025), metal=0, rough=.90, wear=.3, grain=.030, var=.08, dust=1.2, plastic=1, nick=.06),
)
DUST.update(enamel_white=1.1, drum=.7, concrete=1.2, terry=.8, sock=.8, ironcord=1.1, hammertone=1.0, papercup=.8, bagpaper=.6, papercord=.6, cupsleeve=.6, waffle=.8, takeout=.8, straw=.5, jackorange=1.0, pallet=1.0, strapgreen=.8, wrapcarton=.7, pubred=.9, dartboard=.6, slate=.5, wagonblue=1.0, vinylwood=.9, ashwood=.8, tire=.9, seatvinyl=.7, tailpipe=.4, lensred=.9, lensamber=.9, lampglass=.9, kegsteel=.7, co2paint=1.0)


# ---------------------------------------------------------------------- materials with their own code
def m_enamel_white(s, i):
    """Casing of a washing machine: white stove enamel, yellow with the years, glassy, a little wavy. Where it was hit the glass jumped off: first the dark ground coat, then bare steel that rusts; brown runs below."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); peel = fbm(p, 2.4, 2, 201); old = spread(fbm(p, 60, 3, 202)); c = lerp(C(.640, .628, .590), C(.560, .515, .420), old[:, None]) * (1 + .06 * (M - .5) + .03 * (F - .5))[:, None]
    n, n2 = spread(fbm(p, 5.5, 4, 203, .55)), spread(fbm(p, 1.4, 3, 204)); wear = .56 * n + .28 * n2 + .52 * E * (.4 + M) + .10 * U + .08 * cav; chip = smooth(.868, .884, wear); core = smooth(.925, .965, wear); rim = smooth(.835, .868, wear) * (1 - chip)
    run = smooth(.70, .92, .56 * spread(fbm(p, 6.5, 3, 203, .55, stretch=(1, 1, 3.2))) + .26 * n2 + .50 * E * (.4 + M) + .24 * cav); c = lerp(c, C(.330, .170, .066) * (.7 + .5 * n2)[:, None], (run * .42)[:, None]); ru = smooth(.30, .72, spread(fbm(p, 2.6, 3, 205)))
    ground = C(.0125, .0150, .0210); metal = lerp(C(.25, .225, .205) * (.7 + .5 * F)[:, None], C(.128, .044, .015) * (.6 + .8 * n2)[:, None], ru[:, None]); c = lerp(c, C(.50, .47, .41), (rim * .30)[:, None]); c = lerp(c, lerp(ground.expand_as(c), metal, core[:, None]), chip[:, None])
    c = lerp(c, C(.30, .285, .255), sat(ha * X * .26 + de * X * .55)[:, None]); hand = sat(U * (.4 + .7 * M)); c = c * (1 - .16 * hand)[:, None]; r = .17 + .07 * (B - .5) + .06 * (M - .5) + .10 * ha * X + .10 * hand + .12 * run; r = lerp(r, .22 + (.34 + .3 * n2) * core, chip)
    return c, r, sat(chip * core * .75 * (1 - .85 * ru)), (peel - .5) * .030 - chip * (.10 + .05 * core) + rim * .012 - de * X * .035 - ha * X * .004


def m_drum(s, i):
    """Drum of a washing machine: stainless sheet, turned and polished by years of laundry, milky where hard water dried on it, scratched by zips and coins."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); a, t, r0 = _axis(s, i); z = t * 0; ln = fbm(torch.stack([t * 4.6, z, z], 1), 1, 3, 211, .72) - .5; wide = spread(fbm(torch.stack([t * .16, a * 1.2, z], 1), 1, 3, 212)); c = C(.455, .458, .460) * (.90 + .12 * (wide - .5) + .10 * (B - .5) + .26 * ln)[:, None]; r = .185 + .10 * (wide - .5) + .22 * ln.abs() + .06 * (M - .5)
    n = spread(fbm(p, 19, 3, 213, .45)); edge = torch.exp(-((n - .64) / .022) ** 2) + .7 * torch.exp(-((n - .80) / .016) ** 2); veil = smooth(.60, .72, n) * (.35 + .4 * F); lime = sat(edge * .55 * (.5 + .8 * M) + veil * .30); c = lerp(c, C(.50, .495, .475), (lime * .75)[:, None]); r = r + lime * .26; heat = smooth(.55, .85, spread(fbm(p, 40, 2, 214))); c = c * lerp(C(1, 1, 1), C(1.04, .97, .86), (heat * .8)[:, None])
    tea = smooth(.50, .85, cav + .25 * (M - .5)); c = lerp(c, C(.150, .098, .060), (tea * .45)[:, None]); r = r + .16 * tea; c = lerp(c, C(.70, .70, .70), sat((de * .7 + ha * .25) * X + E * (.3 + .6 * M) * .5)[:, None]); return c, r - .02 * E, 1 - .45 * lime - .5 * tea, ln * .012 - de * X * .020 - ha * X * .003


def m_concrete(s, i):
    """The weight that keeps a washing machine from walking away: grey cast concrete, air holes, corners knocked off so that the gravel shows."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); q = p + 1.6 * torch.stack([fbm(p, 4, 2, 221) - .5, fbm(p, 4, 2, 222) - .5, fbm(p, 4, 2, 223) - .5], 1); v, d = _voronoi(q, 6.4, 7); v2, d2 = _voronoi(q, 2.9, 8); sand = fbm(p, .75, 3, 224, .7); cloud = spread(fbm(p, 15, 4, 225)); n = spread(fbm(p, 6, 4, 226, .55))
    broke = smooth(.52, .66, E * (.45 + .8 * M) + .42 * (n - .45) + .10 * E3); stone = smooth(.10, .22, d) * (v > .42).float(); pore = smooth(.735, .775, fbm(p, 2.1, 2, 227)) * (1 - broke) + .8 * smooth(.77, .80, fbm(p, 4.8, 2, 228)) * (1 - broke)
    c = C(.215, .208, .194) * (.80 + .34 * cloud + .30 * (sand - .5) + .10 * (v2 - .5))[:, None]; st = lerp(C(.105, .102, .100), C(.330, .300, .255), v2[:, None]) * (.75 + .5 * v)[:, None]; inner = lerp(C(.255, .240, .212) * (.75 + .5 * sand)[:, None], st, stone[:, None]); c = lerp(c, inner, broke[:, None]); c = c * (1 - .62 * pore)[:, None]
    wet = smooth(.55, .85, spread(fbm(p, 24, 3, 229, stretch=(1, 1, 2)))); c = c * (1 - .24 * wet)[:, None]; hand = sat(U * (.4 + .8 * M)); c = c * (1 - .2 * hand)[:, None]; r = .90 - .16 * wet - .10 * hand - .22 * stone * broke; return c, r, torch.zeros_like(r), (sand - .5) * .085 - pore * .42 - broke * .30 + broke * stone * smooth(.1, .5, d) * .34 - de * X * .10


def m_terry(s, i):
    """A strip of a striped bath towel wound round the grip; the loops stand up where nobody holds it and are flat and grey where the hand is."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); ax = C(0, -36, -101.0)[0]; ax = ax / ax.norm(); d = p - C(0, 13, 38); t = d @ ax; a = torch.atan2(d[:, 0], d[:, 1] - t * ax[1]) / (2 * math.pi); q = t / 15.5 + a; w = q - torch.floor(q); v, l = _voronoi(p, 1.05, 11); loop = smooth(0, .55, l); band = lambda m, h: smooth(h + .012, h - .012, (w - m).abs()); blue = torch.maximum(torch.maximum(band(.20, .055), band(.36, .022)), band(.70, .085)); hand = sat(U * (.50 + .7 * M)); hem = smooth(.90, .93, w)
    c = lerp(C(.640, .615, .550), C(.030, .085, .190), blue[:, None]) * (.80 + .26 * v)[:, None] * (.58 + .54 * loop)[:, None]; c = c * (1 - .30 * hem)[:, None]; grime = sat(hand * .55 + smooth(.55, .85, B * .5 + M * .5) * .22); c = lerp(c, C(.105, .088, .068) * (.6 + .6 * loop)[:, None], (grime * .62)[:, None]); return c, .95 - .20 * hand * loop, torch.zeros_like(t), (loop - .5) * .26 * (1 - .55 * hand) - hem * .06


def m_sock(s, i):
    """The one that is always missing: knitted wool, striped. The script leaves its way in g.extra["sock"] = (points, stripe length)."""
    pts, L = s.spec["extra"]["sock"]; p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); P = torch.tensor(np.array(pts, np.float32), device=s.dev); seg = P[1:] - P[:-1]; ln = seg.norm(dim=1); cum = torch.cat([ln.new_zeros(1), torch.cumsum(ln, 0)]); best = torch.full((len(p),), 1e9, device=s.dev); at = torch.zeros_like(best)
    for k in range(len(seg)):
        u = ((p - P[k]) @ seg[k] / ln[k] ** 2).clamp(0, 1); d = (p - P[k] - u[:, None] * seg[k]).norm(dim=1); m = d < best; best = torch.where(m, d, best); at = torch.where(m, cum[k] + u * ln[k], at)
    b = torch.floor(at / L); rib = .5 + .5 * torch.cos(at * 2 * math.pi / 1.5); w = fbm(p, .8, 2, 231); red = (torch.remainder(b, 2) > .5).float(); toe = smooth(float(cum[-1]) - 1.15 * L, float(cum[-1]) - 1.05 * L, at); c = lerp(C(.52, .49, .42), C(.315, .034, .026), red[:, None]); c = lerp(c, C(.050, .070, .110), toe[:, None]) * (.62 + .36 * rib + .24 * (w - .5))[:, None]; pill = smooth(.70, .80, fbm(p, 1.7, 2, 232)); return c * (1 - .12 * M)[:, None], .96 - .03 * pill, torch.zeros_like(at), (rib - .5) * .16 + pill * .10


def m_ironcord(s, i):
    """Cotton braid round the cord of an old iron: black with white fleck."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); k = math.pi / .95; u, v = p[:, 0] + p[:, 1] * .7, p[:, 2] - p[:, 1] * .7; w = (torch.sin((u + v) * k) * torch.sin((u - v) * k)); fl = smooth(.58, .64, fbm(p, 1.3, 1, 241)); c = lerp(C(.022, .021, .021), C(.42, .40, .355), fl[:, None]) * (.62 + .5 * (.5 + .5 * w))[:, None]; fray = smooth(.62, .82, E * (.5 + .8 * M)); c = lerp(c, C(.16, .15, .135), (fray * .4)[:, None]); return c, .86 + 0 * u, torch.zeros_like(u), w * .10


def m_hammertone(s, i):
    """Lunch box of somebody who carried it to work for thirty years: green enamel with metal in it that dried in drops, chipped down to grey tin where it was knocked."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); q = p + .7 * torch.stack([fbm(p, 3, 2, 261) - .5, fbm(p, 3, 2, 262) - .5, fbm(p, 3, 2, 263) - .5], 1); v, d = _voronoi(q, 3.1, 21); drop = smooth(.0, .62, d); c = C(.033, .074, .055) * (1.10 - .34 * drop + .16 * (v - .5) + .12 * (M - .5) + .10 * (B - .5))[:, None]
    n, n2 = spread(fbm(p, 6.0, 4, 264, .55)), spread(fbm(p, 1.5, 3, 265)); wear = .54 * n + .26 * n2 + .56 * E * (.4 + M) + .16 * U * (.5 + M) + .05 * cav; chip = smooth(.880, .896, wear); rim = smooth(.850, .880, wear) * (1 - chip); ru = smooth(.62, .90, spread(fbm(p, 2.6, 3, 266)) * .8 + .25 * cav)
    tin = lerp(C(.330, .322, .305) * (.75 + .4 * F)[:, None], C(.120, .050, .022) * (.6 + .8 * n2)[:, None], (ru * .8)[:, None]); hand = sat(U * (.4 + .7 * M)); c = c * (1 - .12 * hand)[:, None]; c = lerp(c, C(.115, .165, .140), sat(rim * .45 + ha * X * .22)[:, None]); c = lerp(c, tin, sat(chip + de * X * .55)[:, None])
    r = .31 - .05 * drop + .05 * (B - .5) + .05 * (M - .5) - .06 * hand + .10 * ha * X; r = lerp(r, .34 + .30 * ru, chip); return c, r, lerp(.34 + 0 * r, .9 - .8 * ru, chip), (drop - .5) * -.034 * (1 - chip) - chip * .11 + rim * .015 - de * X * .03


def m_papercup(s, i):
    """The cup: cream with a red band, steel under the print where the rim was knocked, and coffee that ran down from under the lid."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); a, t, r0 = _axis(s, i); on = lambda lo, hi: smooth(lo - .14, lo + .14, t) * smooth(hi + .14, hi - .14, t); red = torch.maximum(torch.maximum(on(146.6, 163.4), on(142.6, 144.0)), on(8.6, 10.2)); c = C(.600, .565, .470) * (.95 + .10 * (M - .5) + .05 * (F - .5) + .08 * (B - .5))[:, None]; c = lerp(c, C(.375, .026, .016) * (.92 + .16 * F)[:, None], red[:, None])
    n, n2 = spread(fbm(p, 5.0, 4, 271, .55)), spread(fbm(p, 1.4, 3, 272)); wear = .54 * n + .26 * n2 + .60 * E * (.4 + M) + .10 * U; chip = smooth(.86, .885, wear); c = lerp(c, C(.30, .29, .275) * (.7 + .5 * F)[:, None], chip[:, None]); r = .36 + .06 * (B - .5) + .05 * (M - .5) + .10 * ha * X; r = lerp(r, .40 + 0 * r, chip); m = .85 * chip
    N = 22; u = a / (2 * math.pi) * N; k = torch.floor(u); h = lambda q: torch.frac(torch.sin(k * q) * 43758.547).abs(); L = 5 + 30 * h(12.9898) ** 2.2; x = (u - k - .3 - .4 * h(78.233)) / N * 2 * math.pi * 25.4; tt = 176 - t; w = 1.25 + .75 * smooth(L - 4.0, L - 1.2, tt) + (fbm(p, 3, 2, 273) - .5) * .8; run = smooth(w + .25, w - .15, x.abs()) * smooth(L + .5, L - .3, tt); edge = run * smooth(w - .75, w - .1, x.abs())
    c = lerp(c, c * C(.34, .185, .090) + C(.022, .0095, .0040), (run * (.72 + .20 * edge))[:, None]); r = lerp(r, .20 + .10 * M, run); return c, r, m * (1 - run), run * .035 - chip * .07 - de * X * .02


def kraft(base, light, rough=.86, crease=1.0, grease=.5, seed=281):
    """Brown wrapping paper: fibres, folds that broke pale, spots of grease."""
    def m(s, i):
        p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); fib = spread(fbm(p, .50, 3, seed, .65)); lo = spread(fbm(p, 1.0, 2, seed + 1, stretch=(1, 8, 1))); q = fbm(p, 6.5, 4, seed + 2, .6); fold = smooth(.030, .0, (q - .5).abs()) * smooth(.40, .65, spread(fbm(p, 9, 2, seed + 3))) * crease
        c = C(*base) * (.88 + .22 * (fib - .5) + .12 * (lo - .5) + .18 * (M - .5) + .14 * (B - .5))[:, None]; c = c * (1 - .30 * smooth(.80, .90, fbm(p, .9, 2, seed + 4)))[:, None]; c = lerp(c, C(*light) * (.8 + .4 * fib)[:, None], sat(E * (.45 + .8 * M) * .55 + fold * .40 + de * X * .5 + ha * X * .12)[:, None])
        c = c * (1 - .42 * sat(cav * 1.4))[:, None]; hand = sat(U * (.35 + .8 * M)); g = smooth(.66, .73, spread(fbm(p, 8.5, 3, seed + 5))) * grease; c = c * (1 - .34 * hand - .42 * g)[:, None]; return c, rough - .12 * hand - .40 * g, torch.zeros_like(q), (fib - .5) * .022 + (q - .5) * .10 * crease - fold * .05 - de * X * .04
    return m


def m_waffle(s, i):
    """Hard plastic that somebody made to look like a waffle, or the other way round: crisp dark ribs, pale hollows, pores, and syrup in some of them."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); pit = smooth(.10, .42, cav + .20 * (M - .5)); toast = spread(fbm(p, 13, 3, 291)); c = lerp(C(.290, .135, .040), C(.560, .330, .120), pit[:, None]) * (.80 + .34 * (1 - toast) + .16 * (M - .5) + .10 * (F - .5))[:, None]; pore = smooth(.70, .76, fbm(p, 1.25, 2, 292)); c = c * (1 - .40 * pore)[:, None]; burn = sat(E * (.4 + .8 * M)); c = lerp(c, C(.105, .042, .013), (burn * .50)[:, None])
    hand = sat(U * (.35 + .8 * M)); c = c * (1 - .22 * hand)[:, None]; r = .56 - .10 * hand + .06 * (F - .5) - .05 * burn; sy = smooth(.56, .62, spread(fbm(p, 15, 2, 293, stretch=(1, 1, 1.5)))) * smooth(.14, .28, cav); c = lerp(c, C(.190, .062, .009), (sy * .84)[:, None]); r = lerp(r, .10 + .05 * M, sy); c = lerp(c, C(.52, .33, .16), sat(de * X * .5 + ha * X * .12)[:, None])
    return c, r, torch.zeros_like(r), (F - .5) * .03 * (1 - sy) - pore * .13 * (1 - sy) + sy * .22 - de * X * .04


def m_takeout(s, i):
    """Waxed white board of a take-out box: grey at the folds, brown fibres at the corners, and grease that came through from the inside."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); fib = spread(fbm(p, .6, 3, 301, .62)); c = C(.560, .530, .455) * (.94 + .06 * (fib - .5) + .10 * (M - .5) + .10 * (B - .5))[:, None]; low = sat((40 - p[:, 2]) / 60); g0 = spread(fbm(p, 15, 4, 302, .5)) + .30 * low; g = smooth(.92, 1.04, g0); ring = torch.exp(-((g0 - .955) / .026) ** 2)
    c = lerp(c, c * C(.62, .47, .27), (g * .62)[:, None]); c = lerp(c, C(.150, .078, .030), (ring * .24 * (.4 + .8 * M))[:, None]); worn = sat(E * (.45 + .8 * M)); c = lerp(c, C(.255, .195, .130) * (.7 + .6 * fib)[:, None], (worn * .62)[:, None]); scuff = smooth(.60, .85, M * .6 + F * .5) * X; c = lerp(c, C(.260, .245, .215), sat(scuff * .22 + de * X * .5 + ha * X * .20)[:, None])
    spot = smooth(.792, .806, fbm(p, 2.6, 2, 303)) * smooth(.45, .7, spread(fbm(p, 30, 2, 304))); c = lerp(c, C(.060, .022, .010), (spot * .8)[:, None]); hand = sat(U * (.35 + .8 * M)); c = c * (1 - .20 * hand)[:, None]; return c, .47 - .15 * g - .20 * spot + .10 * scuff + .12 * worn - .05 * hand, torch.zeros_like(g), (fib - .5) * .010 + (fbm(p, 16, 2, 305) - .5) * .16 - worn * .03 - de * X * .05


def m_straw(s, i):
    """Red and white, wound round."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); a, t, r0 = _axis(s, i); q = t / 7.4 + a / (2 * math.pi); w = q - torch.floor(q); red = smooth(.0, .035, w) * smooth(.46, .425, w); c = lerp(C(.62, .60, .54), C(.40, .022, .014), red[:, None]) * (.92 + .14 * (M - .5))[:, None]; hand = sat(U * (.4 + .8 * M)); c = lerp(c, C(.16, .125, .090), (hand * .32 + sat(cav * .8) * .30).clamp(0, .6)[:, None]); return c, .31 + .10 * hand + .06 * (F - .5), torch.zeros_like(t), -de * X * .02


def m_pallet(s, i):
    """Rough sawn boards, every one from another tree: grey where rain and feet were, yellow where it splintered, marks of the band saw across, black cracks along the grain. The nails (g.extra["nails"]) weep rust into it.
    The axis of the grain comes from wrap=(center, axis) of each board."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); si = s.sid[i]; W = torch.tensor([list(x["wrap"]) if x["wrap"] is not None else [0, 0, 0, 0, 1, 0] for x in s.spec["solids"]], device=s.dev, dtype=torch.float32)[si]; ax = W[:, 3:] / W[:, 3:].norm(dim=1, keepdim=True); q = p - W[:, :3]; t = (q * ax).sum(1)
    up = torch.zeros_like(ax); up[:, 2] = 1.0; u = torch.cross(ax, up, dim=1); x, y = (q * u).sum(1), q[:, 2]; hh = lambda k: torch.frac(torch.sin((si + 1).float() * k) * 43758.547).abs(); a, b, o = hh(12.9898), hh(78.233), hh(39.425); g = torch.stack([x + 97 * a, y + 61 * b, t + 300 * o], 1)
    warp = fbm(g, 24, 3, 331, stretch=(1, 1, 4)) - .5; fine = fbm(g, 6, 3, 332, stretch=(1, 1, 8)) - .5; rad = torch.hypot(x - (a - .5) * 56 + warp * 16, y + 16 + 34 * b + warp * 12) + fine * 2.6; fr = rad / 3.3; fr = fr - torch.floor(fr); late = smooth(.46, .94, fr) * (1 - smooth(.95, 1.0, fr)); fib = spread(fbm(g, .44, 3, 333, .65, stretch=(1, 1, 40)))
    end = smooth(.70, .90, (s.nrm[i].float() * ax).sum(1).abs()); old = smooth(.12, .88, .62 * o + .42 * spread(fbm(p, 17, 3, 334)) - .06) * (1 - .4 * end); split = smooth(.56, .74, E * (.45 + .85 * M) + .30 * (spread(fbm(g, 3.0, 3, 335, .55, stretch=(1, 1, 6))) - .5)); old = old * (1 - .85 * split)
    c = lerp(C(.480, .305, .150), C(.265, .135, .056), (late * .78)[:, None]); gr = lerp(C(.235, .208, .176), C(.112, .097, .083), sat(late * .55 + (1 - fib) * .45)[:, None]); c = lerp(c, gr, (old * .84)[:, None]) * (.82 + .32 * fib + .10 * (B - .5))[:, None] * (1 - .34 * end)[:, None]; c = lerp(c, C(.560, .385, .205) * (.72 + .5 * fib)[:, None], (split * .62)[:, None])
    arcs = t + .0040 * x * x + (fbm(p, 9, 2, 336) - .5) * 1.2; saw = .5 + .5 * torch.cos(arcs * 2 * math.pi / 1.9); sm = smooth(.30, .72, spread(fbm(p, 21, 2, 337))) * (1 - end) * (1 - split); c = c * (1 - .17 * (1 - saw) * sm)[:, None]; ck = smooth(.735, .80, fbm(g, 2.3, 2, 338, stretch=(1, 1, 26))) * (1 - .6 * end); c = c * (1 - .74 * ck)[:, None]
    st = torch.zeros_like(t)
    for n in s.spec["extra"].get("nails", []):
        v = p - C(*n)[0]; l = (v * ax).sum(1); d = (v - l[:, None] * ax).norm(dim=1); st = torch.maximum(st, torch.exp(-(torch.hypot(d, l * .30) / (2.7 + 1.6 * (fib - .3))) ** 2) * (d < 9).float())
    c = lerp(c, C(.085, .032, .011) * (.7 + .6 * fib)[:, None], (st * .80)[:, None]); grime = smooth(.25, .95, cav * .9 + .25 * (M - .5)); c = lerp(c, C(.045, .033, .022), (grime * .55)[:, None]); hand = sat(U * (.4 + .8 * M)); c = c * (1 - .30 * hand)[:, None]; c = lerp(c, C(.500, .345, .190), sat(de * X * .55 + ha * X * .10)[:, None])
    return c, .84 - .17 * hand + .05 * (1 - fib), torch.zeros_like(t), (fib - .5) * .040 - late * (.030 + .045 * old) + (saw - .5) * .060 * sm - ck * .26 - split * (.10 + .12 * (1 - fib)) - de * X * .06


def m_strapgreen(s, i):
    """Polyester strapping: stiff, shiny, rolled with a small diamond pattern, white where it was kinked."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); k = math.pi / 1.25; a, b = p[:, 1], p[:, 0] + p[:, 2]; pat = smooth(-.28, .28, torch.sin((a + b) * k) * torch.sin((a - b) * k)); c = C(.0125, .140, .052) * (.78 + .32 * pat + .18 * (M - .5) + .10 * (B - .5))[:, None]; c = lerp(c, C(.190, .330, .235), sat(E * (.25 + .8 * M) * .42 + ha * X * .34 + de * X * .7)[:, None])
    return c, .25 + .13 * (1 - pat) + .08 * (M - .5) + .12 * ha * X, torch.zeros_like(a), (pat - .5) * .055 - de * X * .03


def m_wrapcarton(s, i):
    """A carton in stretch film: tight slanting wrinkles that catch the light, milky where it was pulled over a corner."""
    c, r, m, h = SPECIAL["carton"](s, i); p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); l = p[:, 0] * .9 + p[:, 1]; z = p[:, 2]; q = torch.stack([l * .955 + z * .295, -l * .295 + z * .955, l * 0], 1); n = fbm(q, 2.1, 3, 351, .55, stretch=(8, 1, 1)); n2 = fbm(torch.stack([l * .93 - z * .36, l * .36 + z * .93, l * 0], 1), 3.4, 2, 352, stretch=(9, 1, 1))
    fold = smooth(.040, .0, (n - .52).abs()) * smooth(.30, .62, spread(fbm(p, 8, 2, 353))) + .7 * smooth(.022, .0, (n2 - .56).abs()); milk = sat(E * (.35 + .6 * M) * .8 + smooth(.62, .90, spread(fbm(p, 11, 3, 354))) * .45); c = lerp(c * .90, C(.60, .61, .60), sat(fold * .26 + milk * .20 + ha * X * .20 + de * X * .35)[:, None])
    return c, .13 + .12 * milk + .10 * fold + .14 * ha * X, m, h * .30 + (n - .5) * .22 + (n2 - .5) * .14 + fold * .045


BOARD = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)


def _numbers(dev):
    """One cell of 7.2 x 6 mm for every number of the board."""
    im = Image.new("L", (20 * 144, 120), 0); d = ImageDraw.Draw(im); f = _font(118, 800)
    for k, n in enumerate(BOARD): d.text((k * 144 + 72, 100), str(n), 255, _font(118 * min(1, 128 / f.getlength(str(n))), 800), anchor="ms")
    return torch.tensor(cv2.GaussianBlur(np.array(im, np.float32) / 255, (0, 0), 2.2), device=dev)


def m_dartboard(s, i):
    """A dartboard pulled over a cone round the barrel (axis z = 70): bull at the muzzle (y 326 and on), triple ring y 240-248, double ring y 164-172, numbers behind it, to be read by the one who shoots. Twenty is on top. Pressed fibres, fuzzy and full of holes
    where everybody aims."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); z = p[:, 2] - 70.0; a = torch.atan2(z, p[:, 0]); r0 = torch.hypot(z, p[:, 0]); t = p[:, 1]; u = (a - math.pi / 2) / (2 * math.pi) * 20; k = torch.floor(u + .5); du = u - k; ki = torch.remainder(k, 20).long(); even = (torch.remainder(ki, 2) == 0).float()
    on = lambda lo, hi: smooth(lo - .12, lo + .12, t) * smooth(hi + .12, hi - .12, t); blk, crm, red, grn = C(.0300, .0275, .0260), C(.520, .425, .265), C(.430, .030, .019), C(.021, .160, .064); rings = torch.maximum(on(240, 248), on(164, 172)); num = smooth(164.1, 163.9, t); ob = on(318, 326); ib = smooth(325.9, 326.1, t)
    c = lerp(crm, blk, even[:, None]); c = lerp(c, lerp(grn, red, even[:, None]), rings[:, None]); c = lerp(c, blk.expand_as(c), num[:, None]); c = lerp(c, grn.expand_as(c), ob[:, None]); c = lerp(c, red.expand_as(c), ib[:, None])
    sh = _numbers(s.dev); x = -du * (2 * math.pi / 20) * r0; ix = ((x / 7.2 + .5) * 144).clamp(0, 143).long() + ki * 144; iy = ((.5 - (t - 157.6) / 6.0) * 120).long(); ok = (iy >= 0) & (iy < 120); g = torch.zeros_like(t); g[ok] = sh[iy[ok], ix[ok]]; g = g * num; c = lerp(c, C(.600, .585, .540), (g * (.72 + .28 * M))[:, None])
    fib = fbm(p, .40, 3, 361, .7); tuft = spread(fbm(p, 2.6, 3, 362)); near = lambda n, w: torch.exp(-((torch.remainder(ki - n + 10, 20) - 10 + du) / w) ** 2); hot = sat(torch.exp(-((t - 244) / 12) ** 2) * (near(0, 1.0) + .55 * near(11, .8) + .35 * near(3, .7)) + .8 * smooth(312, 322, t) + .25 * torch.exp(-((t - 168) / 6) ** 2) * near(16, .8))
    fuzz = sat(hot * (.25 + .9 * tuft) + .45 * E * M); c = c * (.72 + .56 * fib)[:, None]; c = lerp(c, C(.330, .270, .180) * (.6 + .8 * fib)[:, None], (fuzz * .34 * (1 - g))[:, None]); v, d = _voronoi(p, 1.55, 23); hole = smooth(.36, .50, d) * (v > .985 - .42 * hot).float() * (1 - num); c = c * (1 - .86 * hole)[:, None]; v2, d2 = _voronoi(p + 3.3, 2.7, 24); hole2 = smooth(.40, .56, d2) * (v2 > .97 - .25 * hot).float() * (1 - num); c = c * (1 - .7 * hole2)[:, None]
    hand = sat(U * (.35 + .8 * M)); c = c * (1 - .30 * hand)[:, None]; c = lerp(c, C(.070, .058, .044), (sat(cav * 1.2) * .5)[:, None]); return c, .93 - .16 * hand - .22 * g, torch.zeros_like(t), (fib - .5) * .11 + (tuft - .5) * .10 * (1 + hot) + g * .10 - hole * .34 - hole2 * .30


def m_slate(s, i):
    """School slate, wiped with a wet sleeve a thousand times."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); w = spread(fbm(torch.stack([p[:, 1] * .94 + p[:, 2] * .34, -p[:, 1] * .34 + p[:, 2] * .94, p[:, 0] * 0], 1), 2.6, 4, 371, .6, stretch=(9, 1, 1))); cl = spread(fbm(p, 15, 3, 372)); layer = fbm(p, 5, 3, 373, .6)
    c = C(.0330, .0385, .0390) * (.82 + .30 * (F - .5) + .34 * (layer - .5))[:, None]; dust_ = sat(.05 + .20 * w * (.3 + cl) + .55 * smooth(.15, .5, cav)); c = lerp(c, C(.420, .425, .410), (dust_ * .55)[:, None]); c = lerp(c, C(.170, .175, .175), sat(de * X * .7 + ha * X * .3)[:, None]); return c, .70 + .18 * dust_, torch.zeros_like(w), (layer - .5) * .05 - de * X * .05


_WAGON = c3.machine_paint((.066, .128, .168), (.108, .190, .230), (.150, .072, .036), 651); _PRINTWOOD = c3.stock_wood((.300, .150, .062), (.205, .092, .034), (.105, .044, .016), (.260, .150, .075), .05, 661)


def m_wagonblue(s, i):
    """Powder blue of a car that stood in the sun for thirty summers: chalky on the roof and the hood, still shiny on the doors."""
    c, r, m, h = _WAGON(s, i); p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); up = smooth(.35, .92, s.nrm[i, 2].float()); ch = up * (.30 + .70 * spread(fbm(p, 15, 3, 652))) * (1 - m); c = lerp(c, C(.205, .272, .292), (ch * .46)[:, None]); return c, sat(r - .07 + .26 * ch), m, h


def m_vinylwood(s, i):
    """Wood by the yard: a photograph of walnut on sticky film. Too even, a little too red; crazed by the sun, and where it let go the blue paint with grey glue on it shows."""
    c, r, m, h = _PRINTWOOD(s, i); p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); v, d = _voronoi(p + .8 * (fbm(p, 4, 2, 663) - .5)[:, None], 4.6, 27); sun = smooth(.40, .80, spread(fbm(p, 19, 3, 664)) + .10 * (M - .5)); crack = smooth(.050, .010, d) * sun; n = .72 * spread(fbm(p, 9.0, 4, 665, .55)) + .22 * spread(fbm(p, 2.0, 3, 666)) + .16 * cav; peel = smooth(.800, .806, n); curl = smooth(.770, .800, n) * (1 - peel)
    c = c * (.94 + .10 * (B - .5))[:, None]; c = lerp(c, C(.300, .205, .130), (sun * .22)[:, None]); c = lerp(c, C(.045, .024, .012), (crack * .62)[:, None]); c = lerp(c, C(.420, .330, .235), (curl * .50)[:, None]); glue = lerp(C(.078, .140, .175), C(.190, .175, .140), smooth(.35, .70, spread(fbm(p, 1.7, 3, 667)))[:, None]); c = lerp(c, glue, peel[:, None]); c = lerp(c, C(.360, .260, .170), sat(de * X * .6 + ha * X * .18)[:, None])
    return c, lerp(.33 + .16 * sun + .12 * ha * X, .72 + 0 * r, peel), torch.zeros_like(r), curl * .055 - peel * .085 - crack * .050 - de * X * .03


def m_tailpipe(s, i):
    """Chrome that was hot: straw, bronze, violet, blue towards the end, soot at the rim, rust where the water dripped out."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); u = (p[:, 1] - 301.0) / 34.0 + .20 * (spread(fbm(p, 9, 3, 671)) - .5) + .05 * (F - .5); ramp = [(0, (.500, .495, .480)), (.20, (.520, .450, .300)), (.38, (.400, .235, .110)), (.52, (.230, .110, .150)), (.68, (.085, .125, .270)), (.84, (.170, .200, .235)), (1.05, (.075, .070, .066))]; c = C(*ramp[0][1]).expand(len(u), 3)
    for (a, _), (b, q) in zip(ramp[:-1], ramp[1:]): c = lerp(c, C(*q), sat((u - a) / (b - a))[:, None])
    pit = smooth(.70, .80, .72 * spread(fbm(p, 2.2, 4, 672, .6)) + .24 * E * M + .20 * smooth(.6, 1.0, u)); c = lerp(c, C(.120, .050, .020) * (.6 + .8 * F)[:, None], (pit * .8)[:, None]); c = lerp(c, C(.45, .44, .42), (ha * X * .25)[:, None]); return c, .17 + .16 * smooth(.6, 1.05, u) + .42 * pit + .06 * (M - .5) + .10 * ha * X, 1 - .75 * pit, -pit * .06 - de * X * .03


def lens(col, deep):
    """Tail lamp glass: rows of small prisms, dusty in between."""
    def m(s, i):
        p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); q = lambda v: (torch.remainder(v / 1.05, 1.0) - .5).abs() * 2; pat = 1 - torch.maximum(q(p[:, 0]), q(p[:, 2])); face = smooth(.6, .9, s.nrm[i, 1].float().abs()); pat = lerp(torch.full_like(pat, .5), pat, face); c = lerp(C(*deep), C(*col), (.25 + .75 * pat)[:, None]) * (1 + .14 * (M - .5))[:, None]
        return lerp(c, C(.45, .40, .36), sat(ha * X * .20 + de * X * .5)[:, None]), .10 + .10 * (1 - pat) * face + .10 * ha * X, torch.zeros_like(pat), (pat - .5) * .10 * face
    return m


def m_lampglass(s, i):
    """Head lamp: ribbed glass with silver behind it that has gone brown at the bottom."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); k = .5 + .5 * torch.cos(p[:, 0] * 2 * math.pi / 1.30); bow = .5 + .5 * torch.cos((p[:, 2] + .06 * (p[:, 0].abs() - 9.2) ** 2) * 2 * math.pi / 3.4); br = smooth(47.5, 43.0, p[:, 2] + 2.4 * (M - .5)); c = C(.560, .575, .560) * (.70 + .30 * k + .14 * bow)[:, None]; c = lerp(c, C(.250, .170, .090), (br * .55)[:, None]); return c, .085 + .10 * ha * X + .04 * (1 - k), .60 - .25 * br, (k - .5) * .070 + (bow - .5) * .03


def m_seatvinyl(s, i):
    """Artificial leather of the back seat, oxblood red: pressed grain, sat on until it shines, cracked down to the white cloth at every edge."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); v, d = _voronoi(p + .35 * (fbm(p, 1.6, 2, 681) - .5)[:, None], 1.15, 29); grain = smooth(.0, .34, d); n = spread(fbm(p, 7.0, 4, 682, .55)); w = .46 * n + .62 * E * (.35 + .9 * M) + .16 * U * M; dry = smooth(.52, .86, w); v2, d2 = _voronoi(p + .9 * (fbm(p, 3, 2, 683) - .5)[:, None], 3.1, 31); crack = smooth(.085, .020, d2) * dry; split = smooth(.905, .925, w + .10 * (1 - smooth(0, .12, d2)))
    c = C(.128, .0165, .0125) * (.80 + .22 * grain + .20 * (B - .5) + .14 * (M - .5) + .10 * (v - .5))[:, None]; c = lerp(c, C(.235, .060, .042), (dry * .42)[:, None]); c = lerp(c, C(.030, .0075, .0060), (sat(crack + cav * .55) * .72)[:, None]); hand = sat(U * (.45 + .7 * M)); c = c * (1 - .36 * hand)[:, None]; c = lerp(c, C(.430, .385, .300) * (.7 + .5 * F)[:, None], (split * .85)[:, None]); c = lerp(c, C(.300, .105, .080), sat(de * X * .55 + ha * X * .16)[:, None])
    return c, .44 - .17 * hand + .14 * dry + .06 * (1 - grain) + .30 * split, torch.zeros_like(n), (grain - .5) * .055 * (1 - .5 * hand) - crack * .11 - split * .12 - de * X * .06


def m_kegsteel(s, i):
    """The keg (axis along y, z = 82): spun steel with fine rings, dull where the truck shook it, bright on the hoops it was rolled on, a few dents; below and in front it is still cold: water beads on it, runs together and drips."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); x, z, t = p[:, 0], p[:, 2] - 82.0, p[:, 1]; a, r0 = torch.atan2(z, x), torch.hypot(x, z); ring = spread(fbm(torch.stack([t, a * 35.0, r0 * 0], 1), .62, 3, 701, .62, stretch=(1, 34, 1))); dull = smooth(.42, .78, spread(fbm(p, 21, 4, 702, .55))); hoop = smooth(37.0, 38.4, r0) + .8 * smooth(36.2, 36.9, r0) * (smooth(282, 281, t) + smooth(502, 503, t))
    c = C(.440, .437, .425) * (.84 + .22 * ring + .08 * (F - .5))[:, None]; c = c * (1 - .26 * dull)[:, None]; r = .245 + .13 * dull + .07 * (ring - .5) + .05 * (M - .5); st = spread(fbm(torch.stack([t, a * 35.0, r0 * 0], 1), 1.1, 3, 703, .6, stretch=(1.6, 9, 1))); bump = sat(hoop) * smooth(.35, .75, st); c = lerp(c, C(.640, .635, .620), (bump * .60)[:, None]); r = r + .10 * bump
    grime = smooth(.30, .95, cav * 1.05 + .22 * (M - .5)); c = lerp(c, C(.095, .072, .050), (grime * .62)[:, None]); r = r + .22 * grime; tea = smooth(.70, .86, .74 * spread(fbm(torch.stack([x, t, z * .22], 1), 5.0, 3, 704)) + .20 * smooth(20, -20, z) + .12 * cav); c = lerp(c, c * C(.66, .50, .34), (tea * .50)[:, None])
    cold = sat(smooth(.40, .62, .62 * spread(fbm(p, 24, 3, 705)) + .26 * smooth(18, -26, z) + .20 * smooth(330, 470, t)) * (1 - .8 * grime)); h = -.30 * smooth(.45, 1.0, spread(fbm(p, 30, 2, 706))) * (1 - sat(hoop)) - de * X * .03; wet = torch.zeros_like(r)
    for q, R, deep in (((-30.0, 418.0, 100.0), 12.0, .75), ((-24.0, 326.0, 108.0), 9.0, .55), ((26.0, 402.0, 105.0), 13.0, .80), ((-20.0, 484.0, 53.5), 10.0, .6), ((4.0, 388.0, 117.0), 11.0, .5)): e = ((p - C(*q)[0]).norm(dim=1) / R).clamp(0, 1); h = h - deep * (1 - e * e) ** 2
    for cell, seed, thr, hi in ((3.0, 41, .50, .17), (1.6, 42, .44, .10)): v, d = _voronoi(p + .35 * (fbm(p, 1.2, 2, 707) - .5)[:, None], cell, seed); on = (v > .52 - .10 * (cell > 2)).float() * smooth(.30, .55, cold - .25 * v + .12); q = sat((d - thr - .22 * v) / .34) * on; dome = torch.sqrt(q * (2 - q)); h = h + dome * hi * (1 - wet); wet = torch.maximum(wet, smooth(.04, .22, q))
    c = lerp(c, c * .80, wet[:, None]); mist = cold * (1 - wet); c = lerp(c, C(.500, .510, .510), (mist * .20)[:, None]); r = lerp(r + .16 * mist, .055 + 0 * r, wet); c = lerp(c, C(.60, .60, .59), sat(ha * X * .22 + de * X * .35)[:, None]); return c, sat(r + .06 * ha * X), 1 - .60 * grime - .35 * wet, h


TIRE = (97.0, -38.0)


def m_tire(s, i):
    """The spare wheel (axis along x through TIRE): blocks and sipes cut into the tread by height only, a white wall that met many curbs, fine ribs beside it, red dust of the parking lot in the grooves."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); y, z, x = p[:, 1] - TIRE[0], p[:, 2] - TIRE[1], p[:, 0]; r = torch.hypot(y, z); a = torch.atan2(z, y); side = smooth(.55, .80, s.nrm[i, 0].float().abs()); tr = smooth(42.2, 43.0, r) * (1 - side); N = 54; k = a / (2 * math.pi) * N; zig = .32 * torch.asin(torch.sin(x * 2 * math.pi / 7.6)) / (math.pi / 2)
    g = (torch.frac(k + zig + 9) - .5).abs(); sipe = smooth(.075, .040, g) * tr; g2 = (torch.frac(k * 2 + zig * 2 + 9.5) - .5).abs(); thin = smooth(.065, .030, g2) * tr * (1 - sipe); rn = r + .28 * (M - .5); band = smooth(29.9, 30.1, rn) * smooth(35.1, 34.9, rn) * side; ribs = (.5 + .5 * torch.cos(a * 150)) * smooth(36.0, 36.4, r) * smooth(41.4, 41.0, r) * side; ring = torch.exp(-((r - 35.7) / .28) ** 2) * side
    c = C(.0235, .0225, .0220) * (.85 + .30 * (F - .5) + .26 * (B - .5))[:, None]; age = smooth(.35, .85, spread(fbm(p, 10, 3, 691))); c = lerp(c, C(.052, .046, .041), (age * .45)[:, None]); wh = C(.500, .470, .395) * (.90 + .16 * (M - .5) + .10 * (F - .5))[:, None]; sc = fbm(torch.stack([r * 1.0, a * 34.0, x * 0], 1), 1.5, 3, 692, .6, stretch=(1, 7, 1)); scuff = smooth(.56, .66, sc) * smooth(.36, .72, spread(fbm(p, 13, 2, 693))); wh = lerp(wh, C(.060, .054, .048), (scuff * .82)[:, None]); wh = lerp(wh, C(.300, .235, .150), (.35 * age)[:, None]); c = lerp(c, wh, band[:, None])
    low = sat(sipe + .7 * thin + cav * .8); c = lerp(c, C(.120, .078, .048), (low * .46)[:, None]); worn = tr * (1 - sipe) * smooth(.40, .80, M * .5 + F * .3 + .3 * E); c = lerp(c, C(.066, .060, .054), (worn * .5)[:, None]); return c, .74 - .10 * band + .08 * (F - .5) - .08 * ribs, torch.zeros_like(r), -sipe * .55 - thin * .26 + ribs * .09 + ring * .12 + band * .06 + (F - .5) * .02


SPECIAL.update(wagonblue=m_wagonblue, vinylwood=m_vinylwood, ashwood=c3.stock_wood((.560, .390, .205), (.440, .275, .125), (.265, .145, .058), (.470, .390, .280), .22, 662), tailpipe=m_tailpipe, lensred=lens((.420, .0120, .0085), (.150, .0040, .0032)), lensamber=lens((.640, .185, .012), (.330, .070, .005)), lampglass=m_lampglass, seatvinyl=m_seatvinyl, tire=m_tire,
    kegsteel=m_kegsteel, co2paint=c3.machine_paint((.044, .064, .054), (.074, .102, .088), (.170, .085, .045), 711))
SPECIAL.update(pubred=c3.machine_paint((.098, .0075, .0066), (.172, .0145, .0112), (.130, .080, .040), 641), dartboard=m_dartboard, slate=m_slate, jackorange=c3.machine_paint((.455, .080, .0080), (.640, .142, .0130), (.115, .048, .030), 631), pallet=m_pallet, strapgreen=m_strapgreen, wrapcarton=m_wrapcarton, enamel_white=m_enamel_white, drum=m_drum, concrete=m_concrete, terry=m_terry, sock=m_sock, ironcord=m_ironcord, hammertone=m_hammertone, papercup=m_papercup, waffle=m_waffle, takeout=m_takeout, straw=m_straw,
    bagpaper=kraft((.330, .210, .108), (.50, .365, .215)), papercord=kraft((.300, .186, .092), (.46, .325, .185), .88, .3, .3, 311), cupsleeve=kraft((.310, .190, .094), (.47, .335, .195), .86, .4, .7, 321))


# ---------------------------------------------------------------------- stickers, plates, prints
BLUE, SUN, GREY = (28, 78, 150), (246, 190, 40), (88, 88, 90)


def _blank(w, h, k): im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), *im.size


def three_for_two(w, h, k):
    """The offer it is named after, cream with three little tags of which the third is free."""
    im, d = _canvas(w, h, k, CREAM, 1.5); W, H = im.size; d.rounded_rectangle([0, 0, W - 1, H * .24], 1.5 * k, fill=GREEN); d.rectangle([0, H * .14, W, H * .24], fill=GREEN); _fit(d, (W * .5, H * .19), "MIX AND MATCH", CREAM, H * .155, 850, W * .84, "ms")
    x = W * .035
    for s, c, z in (("3", ORANGE, .82), ("FOR", INKK, .37), ("2", ORANGE, .82)): g = _font(H * z, 900); d.text((x, H * (.875 if z > .5 else .72)), s, c, g, anchor="ls"); x += g.getlength(s) + W * .016
    x0 = x + W * .020; d.line([x0 - W * .012, H * .32, x0 - W * .012, H * .90], fill=(190, 184, 168), width=max(1, int(H * .012)))
    for j, (t, c) in enumerate((("PAY", INKK), ("PAY", INKK), ("FREE", ORANGE))): _fit(d, ((x0 + W * .965) / 2, H * (.455 + .205 * j)), t, c, H * .20, 900, W * .965 - x0, "ms")
    return im


def name_plate(w, h, k):
    """Engraved by the custom counter: whom it was made for, and that he never came for it."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); d.rounded_rectangle([W * .035, H * .10, W * .965, H * .90], H * .05, outline=c, width=max(1, int(H * .014))); _fit(d, (W * .5, H * .30), "MADE TO MEASURE FOR", c, H * .125, 650, W * .72, "ms"); _fit(d, (W * .5, H * .58), "Mr. A. Sharp", c, H * .27, 800, W * .74, "ms")
    for s in (-1, 1): d.line([W * (.5 + s * .10), H * .665, W * (.5 + s * .36), H * .665], fill=c, width=max(1, int(H * .012))); d.polygon([(W * .5 + s * W * .075, H * .665), (W * .5 + s * W * .055, H * .69), (W * .5 + s * W * .035, H * .665), (W * .5 + s * W * .055, H * .64)], fill=c)
    _fit(d, (W * .5, H * .81), "READY FOR PICKUP SINCE NOV 27", c, H * .088, 650, W * .74, "ms"); return im


def ruler(w, h, k):
    """Folding-rule scale in inches, sixteenths along the lower edge; the zero is at the muzzle."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); u = 25.4 * k; n = int((w - 6) * 16 / 25.4); x0 = 3.0 * k; f = _font(H * .44, 800)
    for j in range(n + 1): x = x0 + u * j / 16; L = .56 if j % 16 == 0 else .40 if j % 8 == 0 else .30 if j % 4 == 0 else .20 if j % 2 == 0 else .13; d.rectangle([x - k * .085, H * (.94 - L), x + k * .085, H * .94], fill=c)
    for j in range(1, n // 16 + 1): d.text((x0 + u * j - k * .7, H * .52), str(j), c, f, anchor="rs")
    d.text((x0 + u * .16, H * .40), "INCH", c, _font(H * .22, 700), anchor="ls"); return im


def tape_measure(w, h, k):
    """Four turns of a tailor's tape, seen from the side: ticks from both edges, one number to an inch."""
    im, d, W, H = _blank(w, h, k); r = np.random.default_rng(5)
    for j in range(4):
        x0, x1 = W * (j * 7.2 + .75) / 30, W * (j * 7.2 + 6.95) / 30; off = r.uniform(0, 12.7) * k
        for q in range(-1, int(h / 1.5875) + 2):
            y = q * 1.5875 * k + off % (1.5875 * k); m = q % 8; L = (.40 if m == 0 else .28 if m == 4 else .16) * (x1 - x0); d.rectangle([x0, y - k * .09, x0 + L, y + k * .09], fill=INKK + (255,)); d.rectangle([x1 - L, y - k * .09, x1, y + k * .09], fill=INKK + (255,))
        for q in range(2): d.text(((x0 + x1) / 2, H * (.32 + .56 * q) + (off - 6 * k) * .4), str(31 + 4 * j + q), RED if (j + q) % 3 == 0 else INKK, _font(3.1 * k, 850), anchor="mm")
    return im


def tape_end(w, h, k):
    """The loose end of the tape: one, two, three."""
    im, d, W, H = _blank(w, h, k)
    for q in range(int(h / 1.5875) + 1):
        y = H - q * 1.5875 * k; m = q % 8; L = (.40 if m == 0 else .28 if m == 4 else .16) * W
        for a in (0, W - L): d.rectangle([a, y - k * .09, a + L, y + k * .09], fill=INKK + (255,))
    for q in range(1, int(h / 12.7) + 1): d.text((W * .5, H - q * 12.7 * k + 3.4 * k), str(q), RED if q % 2 else INKK, _font(3.4 * k, 850), anchor="mm")
    return im


def panel_print(w, h, k):
    """Print of the control panel. The dial sits at (-17.5, -1.5) from the middle, the word SPIN 52 degrees right of the top, both buttons and the lamp on the right."""
    im, d, W, H = _blank(w, h, k); c = (18, 18, 20, 255); X = lambda x: W / 2 + x * k; Y = lambda y: H / 2 - y * k; cx, cy = -17.5, -1.5; o = ORANGE + (255,)
    d.pieslice([X(cx - 18.2), Y(cy + 18.2), X(cx + 18.2), Y(cy - 18.2)], -90 + 34, -90 + 70, fill=o); d.ellipse([X(cx - 15.6), Y(cy + 15.6), X(cx + 15.6), Y(cy - 15.6)], fill=(0, 0, 0, 0))
    for j in range(24):
        a = math.radians(15 * j); r0, r1 = 15.7, 17.6 if j % 3 == 0 else 16.8; d.line([X(cx + r0 * math.sin(a)), Y(cy + r0 * math.cos(a)), X(cx + r1 * math.sin(a)), Y(cy + r1 * math.cos(a))], fill=c, width=max(1, int(k * .28)))
    for s, x, y, an, col, wt in (("SPIN", .2, 13.0, "ls", o, 900), ("RINSE", 1.8, 2.2, "ls", c, 800), ("STOP", 1.8, -8.0, "ls", c, 800), ("WOOL", -35.6, 14.4, "ls", c, 800), ("COTTON", -35.6, -19.0, "ls", c, 800)): d.text((X(x), Y(y)), s, col, _font((7.4 if s == "SPIN" else 3.9) * k, wt), anchor=an)
    d.text((X(35.4), Y(7.6)), "2400 RPM", c, _font(3.9 * k, 850), anchor="rs"); d.line([X(16.2), Y(5.8), X(35.4), Y(5.8)], fill=o, width=max(1, int(k * .5)))
    for t, x in (("START", 18.0), ("DOOR", 29.5)): d.text((X(x), Y(-3.4)), t, c, _font(3.2 * k, 850), anchor="ms")
    return im


def hot_water(w, h, k):
    """Warning from the back of a washing machine. The water is the least of it."""
    im, d = _canvas(w, h, k, SUN, 1.2); W, H = im.size; m = H * .09; d.polygon([(m, H - m), (m + H * .47, m), (m + H * .94, H - m)], fill=INKK); a = m + H * .47
    for j in (-1, 0, 1): x = a + j * H * .135; P = [(x + H * .032 * math.sin(t * 2 * math.pi) , H * (.80 - .30 * t)) for t in np.linspace(0, 1, 14)]; d.line(P, fill=SUN, width=max(1, int(H * .045)), joint="curve")
    x = m + H * 1.02; _fit(d, (x, H * .40), "CAUTION", INKK, H * .30, 900, W * .965 - x); _fit(d, (x, H * .66), "HOT WATER", INKK, H * .24, 850, W * .965 - x); _fit(d, (x, H * .84), "Let it cool down before you open the door.", INKK, H * .115, 650, W * .965 - x); return im


def load_tub(w, h, k):
    """Front of the tub: the store's own detergent, family size."""
    im, d = _canvas(w, h, k, CREAM, 3.0); W, H = im.size
    for j in range(24): a0, a1 = 2 * math.pi * j / 24, 2 * math.pi * (j + .5) / 24; R = W * 1.2; d.polygon([(W * .5, H * .52), (W * .5 + R * math.cos(a0), H * .52 + R * math.sin(a0)), (W * .5 + R * math.cos(a1), H * .52 + R * math.sin(a1))], fill=(250, 222, 170))
    _logo(d, ("tag", "value", "center"), W * .06, H * .115, H * .070, GREEN, ORANGE, CREAM); _fit(d, (W * .5, H * .30), "SPOTLESS", GREEN, H * .19, 900, W * .90, "ms"); q = [W * .06, H * .355, W * .94, H * .735]; d.rounded_rectangle(q, H * .05, fill=ORANGE); _fit(d, (W * .5, H * .635), "300", CREAM, H * .33, 900, W * .58, "ms"); _fit(d, (W * .5, H * .712), "LOADS", CREAM, H * .072, 850, W * .5, "ms")
    _fit(d, (W * .5, H * .825), "REMOVES EVERYTHING", INKK, H * .074, 850, W * .88, "ms"); _fit(d, (W * .5, H * .895), "Keep away from children, pets and customers.", GREY, H * .044, 650, W * .88, "ms"); d.rectangle([0, H * .93, W, H], fill=GREEN); im2, d2 = _canvas(w, h, k, (255, 255, 255), 3.0); im.putalpha(im2.getchannel("A")); return im


def laundry(w, h, k):
    """The little white flag sewn into every towel."""
    im, d = _canvas(w, h, k, (240, 238, 230), .5); W, H = im.size; c = (40, 40, 48); lw = max(1, int(W * .035)); _fit(d, (W * .5, H * .13), "100% STEEL", c, H * .080, 850, W * .86, "ms"); q = W * .30
    for j, y in enumerate((.18, .345, .51, .675)):
        x0, x1, y0, y1 = W * .5 - q, W * .5 + q, H * y, H * (y + .125)
        if j == 0: d.line([(x0, y0 + (y1 - y0) * .2), (x0 + q * .22, y1), (x1 - q * .22, y1), (x1, y0 + (y1 - y0) * .2)], fill=c, width=lw, joint="curve"); d.line([(x0 + (x1 - x0) * t, y0 + (y1 - y0) * (.32 + .07 * math.sin(t * 18))) for t in np.linspace(0, 1, 20)], fill=c, width=lw)
        if j == 1: d.polygon([(W * .5, y0), (x1 - q * .15, y1), (x0 + q * .15, y1)], outline=c, width=lw); d.line([x0 + q * .1, y0, x1 - q * .1, y1], fill=c, width=lw); d.line([x1 - q * .1, y0, x0 + q * .1, y1], fill=c, width=lw)
        if j == 2: d.rectangle([x0 + q * .1, y0, x1 - q * .1, y1], outline=c, width=lw); r = (y1 - y0) * .40; m = (y0 + y1) / 2; d.ellipse([W * .5 - r, m - r, W * .5 + r, m + r], outline=c, width=lw)
        if j == 3: d.line([(x0, y1), (x1, y1), (x1 - q * .2, y0 + (y1 - y0) * .45), (x0 + q * .8, y0 + (y1 - y0) * .45), (x0, y1)], fill=c, width=lw, joint="curve"); d.arc([x0 + q * .7, y0 - (y1 - y0) * .1, x1 - q * .1, y1 - (y1 - y0) * .1], 180, 330, fill=c, width=lw)
    _fit(d, (W * .5, H * .875), "SPIN SEPARATELY", c, H * .060, 750, W * .86, "ms"); _fit(d, (W * .5, H * .945), "SIZE XXL", c, H * .055, 650, W * .8, "ms"); return im


def type_plate(w, h, k):
    """Foil plate of the motor."""
    im, d = _canvas(w, h, k, (188, 190, 190), .8); W, H = im.size; c = (24, 24, 26); d.rounded_rectangle([W * .03, H * .07, W * .97, H * .93], H * .06, outline=c, width=max(1, int(H * .03))); _fit(d, (W * .07, H * .36), "FRONT LOADER 2400", c, H * .22, 850, W * .86); _fit(d, (W * .07, H * .60), "120 V  60 HZ  9 A  1/2 HP", c, H * .17, 700, W * .86); _fit(d, (W * .07, H * .82), "NO SERVICE. NO WARRANTY.", c, H * .15, 700, W * .86); return im


def not_during(w, h, k):
    """On the latch of the door."""
    im, d = _canvas(w, h, k, (206, 30, 24), .8); W, H = im.size; _fit(d, (W * .5, H * .46), "DO NOT OPEN", (250, 246, 236), H * .36, 900, W * .90, "ms"); _fit(d, (W * .5, H * .82), "DURING SPIN CYCLE", (250, 246, 236), H * .25, 800, W * .90, "ms"); return im


def carry_out(w, h, k):
    """Print between the handles of the bag."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); _fit(d, (W * .5, H * .60), "CARRY OUT", c, H * .62, 900, W * .98, "ms"); d.rectangle([W * .02, H * .70, W * .98, H * .745], fill=c); _fit(d, (W * .5, H * .98), "WE DO NOT DELIVER", c, H * .22, 750, W * .95, "ms"); return im


def contents_hot(w, h, k):
    """On the sleeve of the cup."""
    im, d, W, H = _blank(w, h, k); c = (44, 12, 6, 255)
    for j in range(3): x = W * (.085 + .075 * j); d.line([(x + H * .055 * math.sin(t * 2 * math.pi), H * (.88 - .70 * t)) for t in np.linspace(0, 1, 16)], fill=c, width=max(1, int(H * .055)), joint="curve")
    x = W * .32; _fit(d, (x, H * .37), "CAUTION", c, H * .34, 900, W * .97 - x); _fit(d, (x, H * .65), "CONTENTS HOT", c, H * .24, 850, W * .97 - x); _fit(d, (x, H * .88), "and in a hurry to get out", c, H * .135, 650, W * .97 - x); return im


def thank_you(w, h, k):
    """Red print on the take-out box: a bowl, steam, two chopsticks, good wishes."""
    im, d, W, H = _blank(w, h, k); c = (176, 26, 20, 255); lw = max(1, int(W * .026)); d.rounded_rectangle([W * .02, H * .015, W * .98, H * .985], W * .10, outline=c, width=lw); d.rounded_rectangle([W * .065, H * .049, W * .935, H * .951], W * .065, outline=c, width=max(1, int(lw * .4)))
    _fit(d, (W * .5, H * .195), "THANK YOU", c, H * .145, 900, W * .76, "ms"); cy = H * .500; d.pieslice([W * .20, cy - W * .30, W * .80, cy + W * .30], 0, 180, fill=c); d.rounded_rectangle([W * .15, cy - H * .026, W * .85, cy + H * .012], H * .012, fill=c); d.rectangle([W * .37, cy + W * .275, W * .63, cy + W * .330], fill=c)
    for j in range(3): x = W * (.36 + .14 * j); d.line([(x + W * .026 * math.sin(t * 2 * math.pi), cy - H * (.050 + .165 * t)) for t in np.linspace(0, 1, 16)], fill=c, width=max(1, int(W * .030)), joint="curve")
    for a, b in ((.70, .965), (.77, .985)): d.line([(W * a, cy - H * .02), (W * min(b, .90), cy - H * (.285 if a < .75 else .235))], fill=c, width=max(1, int(W * .022)))
    _fit(d, (W * .5, H * .850), "COME BACK", c, H * .080, 900, W * .76, "ms"); _fit(d, (W * .5, H * .918), "ALIVE", c, H * .058, 900, W * .60, "ms"); return im


def overstock(w, h, k):
    """Sprayed through a stencil, as on a crate."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); word = "OVERSTOCK"; f = _font(200, 900); gap = 9.0; L = sum(f.getlength(ch) for ch in word) + gap * (len(word) - 1); z = min(W * .985 / L, H * .665 / (200 * .73)); f = _font(200 * z, 900); x = W * .008; cap = 200 * z * .73; y0 = H * .675; b = max(2, int(cap * .062))
    for ch in word:
        a = f.getlength(ch); d.text((x, y0), ch, c, f, anchor="ls"); m = {"O": .5, "S": .5, "C": .56, "E": .345, "R": .345, "K": .34}.get(ch)
        if m: d.rectangle([x + a * m - b / 2, y0 - cap * 1.1, x + a * m + b / 2, y0 + cap * .1], fill=(0, 0, 0, 0))
        x += a + gap * z
    _fit(d, (W * .5, H * .965), "WE MAY HAVE ORDERED TOO MANY", c, H * .205, 800, W * .975, "ms"); return im


def this_side_up(w, h, k):
    """The arrows never agree with the gun."""
    im, d = _canvas(w, h, k, (240, 236, 226), 1.0); W, H = im.size; r = (198, 32, 26); lw = max(1, int(H * .035)); d.rounded_rectangle([W * .035, H * .055, W * .965, H * .945], H * .05, outline=r, width=lw)
    for x in (.17, .83): cx = W * x; d.polygon([(cx - H * .16, H * .42), (cx, H * .16), (cx + H * .16, H * .42)], fill=r); d.rectangle([cx - H * .062, H * .40, cx + H * .062, H * .74], fill=r); d.rectangle([cx - H * .16, H * .79, cx + H * .16, H * .85], fill=r)
    for j, t in enumerate(("THIS", "SIDE", "UP")): _fit(d, (W * .5, H * (.365 + .24 * j)), t, r, H * .235, 900, W * .40, "ms")
    return im


def jack_warning(w, h, k):
    """Strip on the tow bar of a pallet jack."""
    im, d = _canvas(w, h, k, SUN, .6); W, H = im.size; _fit(d, (W * .035, H * .74), "NO RIDERS", INKK, H * .66, 900, W * .50); _fit(d, (W * .965, H * .46), "MAX 5,500 LB", INKK, H * .36, 800, W * .36, "rs"); _fit(d, (W * .965, H * .82), "OR ONE GOOD DEAL", INKK, H * .28, 750, W * .36, "rs"); return im


def carton_60(w, h, k):
    """Print on the side of every carton in the pile."""
    im, d, W, H = _blank(w, h, k); c = (34, 19, 10, 255); lw = max(1, int(H * .030)); _fit(d, (W * .03, H * .43), "QTY 20", c, H * .46, 900, W * .56); _fit(d, (W * .03, H * .68), "5.5 x 40", c, H * .215, 850, W * .56); _fit(d, (W * .03, H * .92), "BOX 2,114 OF 9,000", c, H * .185, 750, W * .56)
    for x in (.665, .765): cx = W * x; d.polygon([(cx - H * .085, H * .36), (cx, H * .12), (cx + H * .085, H * .36)], fill=c); d.rectangle([cx - H * .034, H * .34, cx + H * .034, H * .74], fill=c)
    d.rectangle([W * .620, H * .80, W * .810, H * .86], fill=c); cx, r = W * .905, H * .20; d.pieslice([cx - r, H * .12, cx + r, H * .12 + 2 * r], 180, 360, fill=c); d.line([cx, H * .12 + r, cx, H * .76], fill=c, width=lw); d.arc([cx - H * .11, H * .70, cx, H * .82], 0, 180, fill=c, width=lw)
    for j in (-1, 0, 1): d.line([cx + j * r * .72, H * .04, cx + j * r * .72 - H * .03, H * .10], fill=c, width=lw)
    return im


def pallet_stamp(w, h, k):
    """Burnt into the blocks."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); lw = max(1, int(H * .045)); d.rounded_rectangle([W * .03, H * .04, W * .97, H * .96], H * .08, outline=c, width=lw); d.line([W * .03, H * .55, W * .97, H * .55], fill=c, width=lw); _fit(d, (W * .5, H * .435), "VC 1127", c, H * .30, 900, W * .80, "ms"); _fit(d, (W * .5, H * .72), "HEAT TREATED", c, H * .125, 850, W * .80, "ms"); _fit(d, (W * .5, H * .885), "TWICE", c, H * .125, 850, W * .60, "ms"); return im


def _star(d, x, y, r, c, r1=.42): d.polygon([(x + (r if j % 2 == 0 else r * r1) * math.sin(math.pi * j / 5), y - (r if j % 2 == 0 else r * r1) * math.cos(math.pi * j / 5)) for j in range(10)], fill=c)


def triple_points(w, h, k):
    """The name, three stars, what it promises."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); lw = max(1, int(H * .030))
    for j in (-1, 0, 1): _star(d, W * .5 + j * H * .30, H * .155, H * (.150 if j == 0 else .125), c)
    for s in (-1, 1): d.line([W * .5 + s * H * .52, H * .165, W * .5 + s * W * .488, H * .165], fill=c, width=lw)
    _fit(d, (W * .5, H * .765), "TRIPLE POINTS", c, H * .60, 900, W * .975, "ms"); _fit(d, (W * .5, H * .965), "ON EVERY ROUND THAT HITS", c, H * .150, 800, W * .80, "ms"); return im


def chalk_score(w, h, k):
    """The score so far, in chalk."""
    im, d, W, H = _blank(w, h, k); c = (232, 234, 226, 255); lw = max(1, int(H * .035)); r = np.random.default_rng(8)
    for j, row in enumerate((("US", "180", "180", "180"), ("THEM", "26", "5", "OUT"))):
        for m, t in enumerate(row): _hand(d, (W * (.020 if m == 0 else .355 + .225 * (m - 1)), H * (.43 + .49 * j)), t, c, H * .46, .022); _hand(d, (W * (.021 if m == 0 else .3565 + .225 * (m - 1)), H * (.434 + .49 * j)), t, c, H * .46, .022)
    d.line([(W * x, H * (.505 + .012 * math.sin(x * 9))) for x in np.linspace(.01, .985, 24)], fill=c, width=lw, joint="curve"); d.line([(W * .322, H * .05), (W * .317, H * .95)], fill=c, width=lw)
    n = cv2.resize(r.random((max(2, im.size[1] // 3), max(2, im.size[0] // 3))).astype(np.float32), im.size, interpolation=cv2.INTER_CUBIC); A = np.array(im.getchannel("A"), np.float32) * np.clip(.35 + 1.1 * n, 0, 1); im.putalpha(Image.fromarray(A.clip(0, 255).astype(np.uint8))); return im


def loyalty(w, h, k):
    """Punch card: nine stamps, the tenth is free."""
    im, d = _canvas(w, h, k, CREAM, 1.8); W, H = im.size; d.rounded_rectangle([0, 0, W - 1, H * .235], 1.8 * k, fill=GREEN); d.rectangle([0, H * .13, W, H * .235], fill=GREEN); _logo(d, ("tag", "value", "center"), W * .045, H * .168, H * .094, CREAM, ORANGE, GREEN); _fit(d, (W * .955, H * .166), "REWARDS", CREAM, H * .092, 850, W * .245, "rs"); _fit(d, (W * .5, H * .435), "TRIPLE POINTS", ORANGE, H * .185, 900, W * .90, "ms"); R = H * .088
    for j in range(10):
        x, y = W * (.115 + .1925 * (j % 5)), H * (.585 + .205 * (j // 5)); d.ellipse([x - R, y - R, x + R, y + R], outline=GREY, width=max(1, int(H * .010)))
        if j < 9: q = np.random.default_rng(j).uniform(-.02, .02, 2) * H; _star(d, x + q[0], y + q[1], R * .98, (196, 44, 30))
        else: _fit(d, (x, y + H * .022), "FREE", GREEN, H * .072, 900, R * 1.8, "ms")
    _fit(d, (W * .5, H * .955), "Every tenth hit is on the house.", INKK, H * .066, 650, W * .90, "ms"); return im


def token3x(w, h, k):
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); lw = max(1, int(H * .035)); d.ellipse([W * .02, H * .02, W * .98, H * .98], outline=c, width=lw); _fit(d, (W * .5, H * .60), "3X", c, H * .44, 900, W * .70, "ms"); _fit(d, (W * .5, H * .775), "POINTS", c, H * .135, 850, W * .56, "ms"); _star(d, W * .5, H * .155, H * .070, c); return im


def flight3x(w, h, k):
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); _star(d, W * .5, H * .20, H * .165, c); _fit(d, (W * .5, H * .70), "3X", c, H * .42, 900, W * .96, "ms"); d.rectangle([W * .06, H * .765, W * .94, H * .805], fill=c); _fit(d, (W * .5, H * .925), "POINTS", c, H * .125, 850, W * .86, "ms"); return im


SCRIPT = {  # single-line script in units of the small letters' height: (strokes, width)
    "F": ([[(.02, 1.50), (.10, 1.92), (.55, 2.02), (1.10, 1.86), (1.72, 2.08)], [(.98, 1.88), (.92, 1.20), (.80, .42), (.50, -.02), (.08, .06), (.02, .40), (.26, .48)], [(.46, 1.02), (.84, 1.00), (1.36, 1.10)]], 1.28),
    "S": ([[(1.40, 1.52), (1.30, 1.92), (.88, 2.05), (.52, 1.76), (.62, 1.34), (1.02, .98), (1.12, .50), (.80, .04), (.32, .00), (.02, .28), (.14, .56)]], 1.30),
    "a": ([[(.86, .84), (.54, 1.00), (.16, .72), (.12, .24), (.40, .00), (.74, .32), (.92, .92)], [(.92, .92), (.86, .34), (1.00, .02), (1.32, .30)]], 1.22),
    "m": ([[(.10, .28), (.26, .84), (.36, .90), (.34, .50), (.26, .00)], [(.30, .34), (.56, .88), (.76, .90), (.76, .52), (.68, .00)], [(.72, .34), (.98, .88), (1.20, .88), (1.18, .40), (1.30, .02), (1.62, .30)]], 1.52),
    "i": ([[(.10, .28), (.30, .92), (.24, .36), (.38, .02), (.70, .30)], [(.40, 1.38), (.41, 1.42)]], .60),
    "l": ([[(.10, .28), (.46, 1.10), (.56, 1.82), (.38, 2.00), (.26, 1.60), (.24, .42), (.40, .02), (.72, .30)]], .62),
    "y": ([[(.10, .28), (.30, .92), (.26, .36), (.44, .04), (.76, .30), (.94, .92)], [(.94, .92), (.84, .10), (.62, -.76), (.30, -.92), (.22, -.62), (.70, -.10), (1.30, .30)]], 1.20),
    "z": ([[(.10, .28), (.20, .84), (.46, .96), (.86, .92), (.56, .50), (.22, .04), (.50, .10), (.82, -.02), (1.16, .30)]], 1.06),
    "e": ([[(.10, .28), (.48, .46), (.66, .78), (.48, 1.00), (.22, .72), (.22, .26), (.52, .00), (1.00, .30)]], .92)}


def _curve(P, n=9):
    P = [np.array(q, float) for q in P]; Q = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; o = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): o += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3) for t in np.linspace(0, 1, n, endpoint=False)]
    return o + [P[-1]]


def _script(d, x, y, word, u, col, lw, slant=.34):
    """Writes the word in chrome script; u = height of the small letters in pixels. Returns where it ends."""
    for ch in word:
        if ch == " ": x += .62 * u; continue
        for st in SCRIPT[ch][0]:
            for a, b in _curve(st, 70): e = (x + (a + slant * b) * u, y - b * u); d.ellipse([e[0] - lw / 2, e[1] - lw / 2, e[0] + lw / 2, e[1] + lw / 2], fill=col)
        x += SCRIPT[ch][1] * u
    return x


def family_size(w, h, k):
    """The name as it stood on the fender of the wagon, with one long line under it."""
    im, d, W, H = _blank(w, h, k); c = (0, 0, 0, 255); L = sum(SCRIPT[q][1] if q != " " else .62 for q in "Family Size") + .75; u = min(W * .97 / L, H / 3.35); x0, y0 = W * .012 + .30 * u, H * .655; x1 = _script(d, x0, y0, "Family Size", u, c, u * .185)
    q = _curve([(x1 + .10 * u, y0 - .30 * u), (x1 + .30 * u, y0 - .02 * u), (x1 + .02 * u, y0 + .36 * u), (x0 + 8.3 * u, y0 + .50 * u), (x0 + 6.0 * u, y0 + .58 * u), (x0 + 5.0 * u, y0 + .72 * u)], 90); n = len(q)
    for j, b in enumerate(q): r = u * (.092 - .058 * j / n); d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=c)
    return im


def family_stickers(w, h, k):
    """Stick figures in the rear window: father and mother armed, three children, the dog, and what they shot, ticked off."""
    im, d, W, H = _blank(w, h, k); c = (232, 232, 224, 255); lw = max(1, int(H * .060))
    def man(x, z, skirt=False, gun=0, hat=0):
        r = z * .135; top = H * .93 - z; d.ellipse([x - r, top, x + r, top + 2 * r], fill=c); hip = H * .93 - z * .40; sh = top + 2 * r + z * .10; d.line([x, top + 2 * r, x, hip], fill=c, width=lw)
        if skirt: d.polygon([(x, sh), (x - z * .20, hip + z * .10), (x + z * .20, hip + z * .10)], fill=c)
        for q in (-1, 1): d.line([x, hip, x + q * z * .13, H * .93], fill=c, width=lw)
        d.line([x, sh, x + z * .20, sh + z * .17], fill=c, width=lw)
        if gun == 1: d.line([x, sh, x - z * .20, sh + z * .04], fill=c, width=lw); d.rectangle([x - z * .52, sh - z * .055, x - z * .08, sh + z * .040], fill=c); d.rectangle([x - z * .26, sh, x - z * .17, sh + z * .15], fill=c)
        elif gun == 2: d.line([x, sh, x - z * .22, sh - z * .10], fill=c, width=lw); d.rectangle([x - z * .27, sh - z * .42, x - z * .18, sh + z * .06], fill=c); d.rectangle([x - z * .36, sh - z * .12, x - z * .20, sh - z * .04], fill=c)
        else: d.line([x, sh, x - z * .20, sh + z * .17], fill=c, width=lw)
        if hat: d.rectangle([x - r * 1.5, top - r * .1, x + r * 1.5, top + r * .32], fill=c); d.rectangle([x - r * .9, top - r * .9, x + r * .9, top + r * .3], fill=c)
    man(W * .125, H * .82, gun=1, hat=1); man(W * .235, H * .76, True, 2); man(W * .318, H * .60); man(W * .388, H * .50, True); man(W * .450, H * .38)
    x, y = W * .535, H * .93; d.rounded_rectangle([x - H * .20, y - H * .34, x + H * .13, y - H * .17], H * .05, fill=c); d.rounded_rectangle([x + H * .08, y - H * .50, x + H * .30, y - H * .30], H * .05, fill=c); d.line([x - H * .19, y - H * .30, x - H * .32, y - H * .48], fill=c, width=lw)
    for q in (-.16, -.06, .02, .11): d.line([x + q * H, y - H * .2, x + q * H, y], fill=c, width=lw)
    for g in range(3):
        x0 = W * (.655 + .118 * g)
        for j in range(4): d.line([x0 + j * H * .095, H * .18, x0 + j * H * .095, H * .90], fill=c, width=max(1, int(lw * .8)))
        d.line([x0 - H * .045, H * .76, x0 + H * .335, H * .32], fill=c, width=max(1, int(lw * .8)))
    return im


def sixty_on_board(w, h, k):
    im, d, W, H = _blank(w, h, k); m = W * .5; d.polygon([(m, 0), (W, m), (m, H), (0, m)], fill=(*SUN, 255)); q = .075; d.line([(m, H * q), (W * (1 - q), m), (m, H * (1 - q)), (W * q, m), (m, H * q)], fill=INKK, width=max(1, int(W * .022)), joint="curve"); _fit(d, (m, H * .560), "60", INKK, H * .335, 900, W * .50, "ms"); _fit(d, (m, H * .690), "ON BOARD", INKK, H * .115, 900, W * .43, "ms"); return im


def license60(w, h, k):
    """The plate at the back, right in front of whoever shoots."""
    im, d = _canvas(w, h, k, (222, 224, 208), .9); W, H = im.size; b = (22, 58, 104); d.rounded_rectangle([W * .018, H * .035, W * .982, H * .965], .7 * k, outline=b, width=max(1, int(H * .030))); _fit(d, (W * .5, H * .235), "VALUE CENTER", (190, 58, 30), H * .165, 850, W * .62, "ms"); _fit(d, (W * .5, H * .760), "FAM 60", b, H * .60, 900, W * .90, "ms"); _fit(d, (W * .5, H * .915), "ROOM FOR EVERYBODY", b, H * .115, 800, W * .72, "ms")
    for x in (.085, .915): d.ellipse([W * x - H * .04, H * .13, W * x + H * .04, H * .21], fill=(70, 66, 60))
    return im


def other_gun(w, h, k):
    """Bumper sticker."""
    im, d = _canvas(w, h, k, (244, 240, 228), .9); W, H = im.size; r = (196, 34, 28); d.rounded_rectangle([0, 0, W * .055, H], .9 * k, fill=r); d.rectangle([W * .03, 0, W * .055, H], fill=r); _fit(d, (W * .53, H * .52), "MY OTHER GUN", INKK, H * .50, 900, W * .88, "ms"); _fit(d, (W * .53, H * .80), "HAS TWO SEATS", r, H * .285, 900, W * .88, "ms"); _fit(d, (W * .53, H * .945), "but the kids did not fit", INKK, H * .125, 650, W * .88, "ms"); return im


def keg_print(w, h, k):
    """Screen print on the keg. Somebody with a red can thought about the name."""
    im, d, W, H = _blank(w, h, k); c = (20, 17, 16, 255); b = (118, 46, 20, 255); lw = max(1, int(H * .022)); _fit(d, (W * .5, H * .215), "HEAVY FOAM", b, H * .235, 900, W * .80, "ms"); _fit(d, (W * .5, H * .330), "ROOT BEER", b, H * .100, 850, W * .42, "ms")
    for q in (-1, 1): d.line([W * .5 + q * W * .24, H * .300, W * .5 + q * W * .485, H * .300], fill=b, width=lw)
    f = _fit(d, (W * .525, H * .665), "WHOLESALE", c, H * .370, 900, W * .90, "ms"); _fit(d, (W * .5, H * .800), "1/6 BARREL", c, H * .105, 850, W * .60, "ms"); _fit(d, (W * .5, H * .930), "DO NOT DROP. DO NOT SHAKE. DO NOT SHOOT.", c, H * .085, 750, W * .97, "ms")
    L = f.getlength("WHOLESALE"); ww = f.getlength("W"); x0 = W * .525 - L / 2; cap = f.size * .73; r = np.random.default_rng(5); red = (206, 24, 18, 255)
    for (xa, ya), (xb, yb) in (((x0 - ww * .10, H * .665 - cap * 1.16), (x0 + ww * 1.06, H * .665 + cap * .20)), ((x0 + ww * 1.10, H * .665 - cap * 1.10), (x0 - ww * .06, H * .665 + cap * .16))):
        for t in np.linspace(0, 1, 160): q = W * .021 * (1 + .12 * math.sin(t * 9)); x, y = xa + (xb - xa) * t + W * .006 * math.sin(t * 5), ya + (yb - ya) * t; d.ellipse([x - q, y - q, x + q, y + q], fill=red)
    for x, l in ((x0 + ww * .06, .10), (x0 + ww * .95, .17), (x0 + ww * .52, .07)): d.line([x, H * .665 + cap * .12, x, H * .665 + cap * .12 + H * l], fill=red, width=max(1, int(W * .010)))
    return im


def crate_rear(w, h, k):
    im, d, W, H = _blank(w, h, k); c = (58, 22, 8, 255); _fit(d, (W * .5, H * .560), "WHOLESALE", c, H * .66, 900, W * .98, "ms"); _fit(d, (W * .5, H * .930), "MINIMUM ORDER 120", c, H * .30, 850, W * .94, "ms"); return im


def crate_left(w, h, k):
    """The rule of the house."""
    im, d, W, H = _blank(w, h, k); c = (58, 22, 8, 255); _fit(d, (W * .5, H * .385), "NO SINGLE", c, H * .46, 900, W * .97, "ms"); _fit(d, (W * .5, H * .800), "BOTTLES", c, H * .46, 900, W * .97, "ms"); _fit(d, (W * .5, H * .970), "PROPERTY OF VALUE CENTER", c, H * .115, 750, W * .90, "ms"); return im


def gauge_dial(w, h, k):
    """How warm the root beer is by now."""
    im, d, W, H = _blank(w, h, k); m, R = W * .5, W * .46
    for a0, a1, c in ((150, 250, (40, 130, 190, 255)), (250, 330, (236, 170, 40, 255)), (330, 390, (200, 36, 26, 255))): d.arc([m - R, m - R, m + R, m + R], a0, a1, fill=c, width=int(W * .085))
    for j in range(13): a = math.radians(150 + 20 * j); q = .32 if j % 3 == 0 else .355; d.line([m + W * q * math.cos(a), m + W * q * math.sin(a), m + W * .385 * math.cos(a), m + W * .385 * math.sin(a)], fill=INKK, width=max(1, int(W * (.020 if j % 3 == 0 else .011))))
    _fit(d, (W * .285, H * .630), "COLD", (24, 90, 140), H * .080, 850, W * .26, "ms"); _fit(d, (W * .5, H * .300), "WARM", INKK, H * .080, 850, W * .30, "ms"); _fit(d, (W * .715, H * .630), "FLAT", (180, 30, 22), H * .080, 850, W * .26, "ms"); _fit(d, (m, H * .800), "KEG TEMP", INKK, H * .070, 750, W * .40, "ms"); return im


def tap_sign(w, h, k):
    im, d = _canvas(w, h, k, (238, 226, 196), 4.6); W, H = im.size; b = (112, 40, 16); d.rounded_rectangle([W * .07, H * .028, W * .93, H * .972], 4.0 * k, outline=b, width=max(1, int(W * .045))); _fit(d, (W * .5, H * .300), "ON", b, H * .19, 900, W * .70, "ms"); _fit(d, (W * .5, H * .500), "TAP", b, H * .19, 900, W * .74, "ms"); _fit(d, (W * .5, H * .720), "120", (196, 34, 28), H * .20, 900, W * .76, "ms"); _fit(d, (W * .5, H * .820), "ROUNDS", b, H * .080, 850, W * .70, "ms"); return im


def co2_print(w, h, k):
    im, d, W, H = _blank(w, h, k); c = (232, 232, 222, 255); f = _fit(d, (W * .02, H * .86), "CO", c, H * .98, 900, W * .40); x = W * .02 + f.getlength("CO"); _fit(d, (x + W * .006, H * .98), "2", c, H * .56, 900, W * .1); _fit(d, (W * .515, H * .46), "KEEPS IT FIZZY", c, H * .38, 850, W * .475); _fit(d, (W * .515, H * .88), "KEEPS IT FIRING", c, H * .36, 850, W * .475); return im


def cork_print(w, h, k):
    im, d, W, H = _blank(w, h, k); c = (244, 236, 214, 255); d.ellipse([W * .10, H * .10, W * .90, H * .90], outline=c, width=max(1, int(W * .045))); _fit(d, (W * .5, H * .500), "HEAVY", c, H * .195, 900, W * .62, "ms"); _fit(d, (W * .5, H * .690), "FOAM", c, H * .195, 900, W * .60, "ms"); return im


LABELS.update(keg_print=keg_print, crate_rear=crate_rear, crate_left=crate_left, gauge_dial=gauge_dial, tap_sign=tap_sign, co2_print=co2_print, cork_print=cork_print)
LABELS.update(family_size=family_size, family_stickers=family_stickers, sixty_on_board=sixty_on_board, license60=license60, other_gun=other_gun)
LABELS.update(triple_points=triple_points, chalk_score=chalk_score, loyalty=loyalty, token3x=token3x, flight3x=flight3x, overstock=overstock, this_side_up=this_side_up, jack_warning=jack_warning, carton_60=carton_60, pallet_stamp=pallet_stamp, carry_out=carry_out, contents_hot=contents_hot, thank_you=thank_you, three_for_two=three_for_two, name_plate=name_plate, ruler=ruler, tape_measure=tape_measure, tape_end=tape_end, panel_print=panel_print, hot_water=hot_water, load_tub=load_tub, laundry=laundry, type_plate=type_plate, not_during=not_during)


# ---------------------------------------------------------------------- painter
class EPainter(CPainter):
    def x_holes(s, m):
        i = s.pickt(m); a, t, r = s.ring(m, i); t0, t1 = m["t"]; k = ((r - m["r"]).abs() < 1.6) & (t > t0) & (t < t1); i, a, t = i[k], a[k], t[k]
        if not len(i): print("[paint] holes hit nothing"); return
        row = torch.floor((t - t0) / m["pitch"]); n = m["n"]; u = a / (2 * math.pi) * n + .5 * torch.remainder(row, 2); du = (u - torch.floor(u) - .5) * 2 * math.pi * m["r"] / n; dt = t - t0 - (row + .5) * m["pitch"]; d = torch.hypot(du, dt); R = m["d"] / 2; px = s.mm[i]; F, M = s.fields["fine"][i].float(), s.fields["med"][i].float(); keep = torch.ones_like(d); deg = torch.rad2deg(torch.atan2(s.pos[i, 2] - m["at"][2], s.pos[i, 0] - m["at"][0])) % 360
        for a0, a1, y0, y1 in m.get("skip", ()): q = (deg > a0) & (deg < a1) & (s.pos[i, 1] > y0) & (s.pos[i, 1] < y1); keep = keep * (1 - q.float())
        hole = smooth(R + px * .6, R - px * .6, d) * keep; dish = smooth(R + 1.25, R, d) * keep
        s.h[i] -= dish * .30; s.h[i] = lerp(s.h[i], s.h[i] - .30, hole); s.col[i] = lerp(s.col[i], s.dot((.0065, .0060, .0060))[None], hole[:, None]); s.rough[i] = lerp(s.rough[i] + .05 * dish, torch.full_like(d, .75), hole); s.metal[i] = s.metal[i] * (1 - hole); s.occ[i] = s.occ[i] * (1 - .7 * hole)
        ring = torch.exp(-((d - R - .55) / .5) ** 2) * (.4 + .6 * M) * keep; s.col[i] = lerp(s.col[i], s.dot((.20, .150, .105))[None], (ring * .30)[:, None]); lip = torch.exp(-((d - R - .12) / .16) ** 2) * keep; s.col[i] = lerp(s.col[i], s.dot((.72, .72, .72))[None], (lip * .45 * (.4 + .6 * F))[:, None])

    def x_lime(s, m):
        i = s.pickt(m); d = (s.pos[i] - s.dot(m["at"])).norm(dim=1) / m["r"] + (s.fields["med"][i].float() - .5) * .4; k = sat(torch.exp(-((d - .85) / .06) ** 2) + .35 * smooth(.85, .7, d) * s.fields["fine"][i].float()) * m.get("amount", 1.0); s.col[i] = lerp(s.col[i], s.dot((.46, .455, .435))[None], (k * .6)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(d, .62), k * .8); s.metal[i] = s.metal[i] * (1 - .6 * k)

    def x_glass(s, m):
        """The ring a wet glass left on polished wood (a side of the gun, plane y-z): pale where the water went under the varnish, open where the glass was lifted off."""
        i = s.pickt(m); q = s.pos[i] - s.dot(m["at"]); d = torch.hypot(q[:, 1], q[:, 2]); k = (d < m["r"] + 4) & (q[:, 0].abs() < 14); i, q, d = i[k], q[k], d[k]
        if not len(i): print(f"[paint] glass ring at {m['at']} hits nothing"); return
        p = s.pos[i]; a = torch.atan2(q[:, 2], q[:, 1]); n = fbm(p, 7.0, 3, 721); on = smooth(.30, .50, n + .17 * torch.cos(a - m.get("open", 0.0))); w = .55 + .55 * spread(fbm(p, 3.2, 2, 722)); e = d - m["r"] - .7 * (n - .5); ring = torch.exp(-(e / w) ** 2) * on + .38 * torch.exp(-((e + 2.3) / .30) ** 2) * smooth(.45, .60, n) + .07 * (e < 0).float() * n
        k = sat(ring * m.get("amount", 1.0)); s.col[i] = lerp(s.col[i], s.dot((.330, .205, .130))[None], (k * .72)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(d, .60), k * .7); s.h[i] -= k * .012

    def x_tailor(s, m):
        """A tailor's seam in gold wire: long stitches along a line of points, a needle hole at both ends of each. w = width of the thread, dash and gap in mm."""
        i = s.pickt(m); P = s.dot(m["pts"]); R, da, ga, w = m.get("reach", 2.0), m.get("dash", 4.6), m.get("gap", 2.3), m.get("w", .8); best = torch.full((len(i),), 1e9, device=s.dev); at = torch.zeros_like(best); run = 0.0
        for a, b in zip(P[:-1], P[1:]):
            L = float((b - a).norm()); u = (b - a) / L; q = s.pos[i] - a; t = (q @ u).clamp(0, L); d = (q - t[:, None] * u).norm(dim=1); near = d < best; best = torch.where(near, d, best); at = torch.where(near, t + run, at); run += L
        k = best < R; i, d, t = i[k], best[k], at[k]
        if not len(i): print(f"[paint] seam at {m['pts'][0]} hits nothing"); return
        step = run / max(1, round(run / (da + ga))); x = torch.remainder(t, step); half = da / 2; c = step / 2; e = torch.hypot((x - c).abs().sub(half - w / 2).clamp(min=0), d); px = s.mm[i]; F, M = s.fields["fine"][i].float(), s.fields["med"][i].float(); on = 1 - smooth(w / 2 - px * .6, w / 2 + px * .6, e); hole = (1 - smooth(w * .42 - px * .5, w * .42 + px * .5, torch.hypot((x - c).abs() - half - w * .30, d))) * (1 - on); rim = (1 - smooth(0, .22 + px, (e - w / 2).abs())) * (1 - on)
        lay = .5 + .5 * torch.sin((x - c) * 5.2 + d * 3.0); gold = s.dot((.76, .49, .165))[None] * (.70 + .34 * lay + .16 * F)[:, None]; s.col[i] = lerp(s.col[i] * (1 - .55 * rim - .85 * hole).clamp(min=.05)[:, None], gold, on[:, None]); s.rough[i] = lerp(s.rough[i] + .25 * hole, .27 + .14 * M, on); s.metal[i] = lerp(s.metal[i] * (1 - .8 * hole), torch.ones_like(on), on); s.h[i] += on * (.13 - .10 * (d / (w / 2)).clamp(0, 1) ** 2) - rim * .04 - hole * .16

    def weather(s):
        for m in s.spec["marks"]:
            if m["kind"] in ("lime", "tailor", "glass"): getattr(s, "x_" + m["kind"])(m)
        super().weather()
        for m in s.spec["marks"]:
            if m["kind"] == "holes": s.x_holes(m)                     # after the dirt: nothing settles in a hole


    def write(s):
        super().write()
        p = os.path.join(cp.OUT, f"{s.name}_e.png")
        if s.lit and (im := cv2.imread(p)) is not None and im.shape[0] > 1024: cv2.imwrite(p, cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA))      # two small lamps do not need 5 MB of graphics memory


if __name__ == "__main__":
    with torch.no_grad(): EPainter(sys.argv[1], sys.argv[2], "--cpu" in sys.argv).paint()
