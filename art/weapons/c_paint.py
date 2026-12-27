"""Additions of the third weapons artist to b_paint.py: enamelled pipe, zinc with crystals, corrugated board, mailing tubes, packing tape, weld beads, heat colors, own stickers.
    <venv python> c_paint.py <gun> <workdir> [--cpu]          normally started by c_build.py
Extra marks (g.marks.append, gun millimetres):
    dict(kind="weld", at=(x, y, z), axis=(0, 1, 0), r=mm, w=mm, only=tag, heat=mm)        a welded ring: overlapping beads, blue and straw colors beside it
    dict(kind="heat", at=(x, y, z), axis=(0, 1, 0), t=(start, end), only=tag, amount=1)   steel that got hot: colors run along the axis, soot at the hot end
    dict(kind="slots", at, axis, r, w, pitch, only)                                       the slanted slots of a hose clamp
    dict(kind="rust", at, r, amount, only)                                                rust that crept out of a joint
    dict(kind="seam", a=(x, y, z), b=(x, y, z), w=mm, only=tag, heat=mm)                  a weld bead along a straight line
    dict(kind="inlay", s="TEXT", at, side, size=mm, reach=mm, only=tag)                   gold wire hammered into steel
    dict(kind="flute", at, axis, only, pitch)                                             cut edge of corrugated board: the wave between two sheets, seen along `axis`"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch
import b_paint as bp
import common_paint as cp
from b_paint import RECIPES, LABELS, SPECIAL, DUST, BPainter, plastic, _fit, _hand, _tint, _axis, _worn_plastic, INKK, PAPER, GREEN, ORANGE, CREAM
from common_paint import fbm, spread, smooth, sat, lerp, _font, _bars, _canvas, _logo
from PIL import Image, ImageChops, ImageDraw, ImageFont

RECIPES.update(
    weldsteel=dict(base=(.20, .19, .18), metal=.95, rough=.42, bare=(.46, .45, .43), bare_rough=.30, wear=.9, grain=.0030, lines=.0010, var=.22, dust=.9, patina=.55),
    cutsteel=dict(base=(.27, .265, .26), metal=1, rough=.38, bare=(.52, .51, .50), bare_rough=.26, wear=.9, grain=.0020, lines=.0026, var=.18, dust=.8, patina=.35),
    zinc_plate=dict(base=(.40, .40, .385), metal=1, rough=.33, bare=(.62, .61, .60), bare_rough=.24, wear=.8, grain=.0012, lines=.0010, var=.16, dust=.7, tarnish=.35),
    porcelain=plastic((.70, .69, .66), .16, .55, .0004), wire_white=plastic((.56, .55, .51), .40, .40, .002), silicone_red=plastic((.40, .020, .012), .52, .25, .004), rubber_pad=plastic((.235, .165, .100), .72, .30, .014),
    webbing=dict(base=(.60, .125, .016), metal=0, rough=.74, wear=.5, grain=.004, var=.08, dust=.8, plastic=1, nick=.42, weave=1.9), webbing_grey=dict(base=(.060, .062, .066), metal=0, rough=.78, wear=.5, grain=.004, var=.08, dust=.9, plastic=1, nick=.22, weave=1.7),
    blanket=dict(base=(.040, .062, .105), metal=0, rough=.95, wear=.4, grain=.030, var=.16, dust=1.4, plastic=1, nick=.20, weave=1.25), plastic_smoke=plastic((.030, .031, .034), .40, .12, .004), flag_red=dict(base=(.50, .020, .014), metal=0, rough=.34, wear=1.0, grain=.0020, var=.05, dust=.7, nick=0, chip=1, bare=(.42, .42, .42), bare_rough=.36),
)
DUST.update(enamel=1.0, zinc=.8, carton=.6, mailtube=.4, packtape=.7)


# ---------------------------------------------------------------------- materials with their own code
def _voronoi(p, cell, seed):
    """Nearest of jittered lattice points: random number of that cell, distance to the border (0 = on it)."""
    q = p / cell; b = torch.floor(q); d1 = torch.full((len(p),), 9.0, device=p.device); d2 = d1.clone(); v = torch.zeros_like(d1)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                g = b + torch.tensor([dx, dy, dz], device=p.device, dtype=torch.float32); h = lambda a, c, e, k: torch.frac(torch.sin(g[:, 0] * a + g[:, 1] * c + g[:, 2] * e + seed * 7.1) * k).abs(); c = g + torch.stack([h(127.1, 311.7, 74.7, 43758.5), h(269.5, 183.3, 246.1, 28001.8), h(113.5, 271.9, 124.6, 51341.7)], 1); d = (q - c).norm(dim=1); k = d < d1; d2 = torch.where(k, d1, torch.minimum(d2, d)); d1 = torch.where(k, d, d1); v = torch.where(k, h(61.3, 97.1, 33.7, 17351.3), v)
    return v, d2 - d1


def m_enamel(s, i):
    """Store-green enamel on steel pipe: orange peel, runs, chips down to steel with rust creeping out of them."""
    p, f = s.pos[i], s.f0; E, X, M, F, B, U = s.edge[i].float(), s.expo[i].float(), f["med"][i].float(), f["fine"][i].float(), f["big"][i].float(), s.rub0[i].float(); peel = fbm(p, 1.5, 2, 61); fade = spread(fbm(p, 60, 2, 62)); g = lerp(torch.tensor([[.0105, .070, .049]], device=s.dev), torch.tensor([[.0190, .098, .070]], device=s.dev), fade[:, None]) * (1 + .10 * (M - .5) + .05 * (F - .5))[:, None]
    n = spread(fbm(p, 6.5, 4, 63, .55)); n2 = spread(fbm(p, 1.7, 3, 64)); wear = .62 * n + .30 * n2 + .46 * E * (.4 + M) + .13 * U + .10 * s.cav12[i].float(); chip = smooth(.86, .885, wear); rim = smooth(.80, .86, wear) * (1 - chip); stain = smooth(.70, .90, .62 * spread(fbm(p, 7.5, 3, 63, .55, stretch=(1, 1, 2.6))) + .30 * n2 + .46 * E * (.4 + M) + .13 * U + .22 * s.cav12[i].float())
    steel = torch.tensor([[.24, .215, .195]], device=s.dev) * (.7 + .5 * F)[:, None]; rust = torch.tensor([[.115, .040, .014]], device=s.dev) * (.6 + .8 * n2)[:, None]; bare = lerp(steel, rust, smooth(.35, .75, spread(fbm(p, 3.0, 3, 65)))[:, None]); c = lerp(g, rust, (stain * .34)[:, None]); c = lerp(c, torch.tensor([[.18, .17, .15]], device=s.dev), (rim * .45)[:, None]); c = lerp(c, bare, chip[:, None])
    ha, de = f["hair"][i].float() * X, f["deep"][i].float() * X; c = lerp(c, torch.tensor([[.055, .130, .100]], device=s.dev), sat(ha * .30)[:, None]); c = lerp(c, torch.tensor([[.33, .31, .29]], device=s.dev), sat(de * .75)[:, None]); hand = sat(U * (.4 + .7 * M)); r = .33 + .09 * (B - .5) + .06 * (M - .5) - .08 * hand + .05 * ha; r = lerp(r, .46 + .25 * n2, chip); r = r + stain * .12 * (1 - chip); mt = chip * .75 * (1 - smooth(.35, .75, spread(fbm(p, 3.0, 3, 65))) * .8) + sat(de) * .5
    return c, r, sat(mt), (peel - .5) * .020 - chip * .085 + rim * .010 - de * .03 - ha * .004


def m_zinc(s, i):
    """Hot-dip galvanized sheet: frozen crystals, each with its own brightness, dulled by weather, white and brown stains below edges."""
    p, f = s.pos[i], s.f0; E, X, M, F, B, U = s.edge[i].float(), s.expo[i].float(), f["med"][i].float(), f["fine"][i].float(), f["big"][i].float(), s.rub0[i].float(); w = p + 2.2 * torch.stack([fbm(p, 5, 2, 71) - .5, fbm(p, 5, 2, 72) - .5, fbm(p, 5, 2, 73) - .5], 1); v, d = _voronoi(w, 11.0, 3); v2, d2 = _voronoi(w, 4.6, 5); k = .62 * v + .38 * v2; bl = spread(fbm(p, 26, 3, 74)); fern = spread(fbm(torch.stack([p[:, 0] + v * 40, p[:, 1] * (1 + v), p[:, 2] + v * 17], 1), .9, 2, 75, stretch=(1, 7, 1)))
    c = torch.tensor([[.355, .365, .375]], device=s.dev) * (.70 + .46 * k + .10 * (fern - .5) + .14 * (bl - .5))[:, None]; border = 1 - smooth(.0, .06, d); c = c * (1 - .14 * border)[:, None]; r = .47 - .13 * k + .07 * (bl - .5) + .05 * (M - .5) + .03 * (F - .5)
    white = smooth(.62, .86, spread(fbm(p, 9, 4, 76, stretch=(1, 1, 3))) * .7 + s.cav12[i].float() * .5); c = lerp(c, torch.tensor([[.44, .45, .45]], device=s.dev), (white * .45)[:, None]); r = r + white * .20; brown = smooth(.80, .96, spread(fbm(p, 5, 4, 77, stretch=(1, 1, 3.4))) * .72 + s.cav12[i].float() * .42 + E * .22); c = lerp(c, torch.tensor([[.120, .052, .022]], device=s.dev), (brown * .62)[:, None]); r = r + brown * .18
    ha, de = f["hair"][i].float() * X, f["deep"][i].float() * X; pol = sat(E * (.4 + .7 * M) * .7 + U * (.25 + .5 * M)); c = lerp(c, torch.tensor([[.60, .60, .60]], device=s.dev), sat(pol * .55 + ha * .28 + de * .75)[:, None]); r = r - pol * .13 - ha * .04; return c, r, sat(1 - white * .55 - brown * .75), (k - .5) * .010 - border * .006 - de * .022 - ha * .004


def m_carton(s, i):
    """Corrugated board: kraft paper with fibres and faint flutes; crushed corners; where it is cut open the wave shows."""
    p, n, f = s.pos[i], s.nrm[i], s.f0; E, X, M, F, B, U = s.edge[i].float(), s.expo[i].float(), f["med"][i].float(), f["fine"][i].float(), f["big"][i].float(), s.rub0[i].float(); fl = .5 + .5 * torch.cos(p[:, 1] * 2 * math.pi / 6.6); fib = spread(fbm(p, .55, 3, 81, .65)); long = spread(fbm(p, 1.1, 2, 82, stretch=(1, 9, 1))); c = torch.tensor([[.345, .215, .110]], device=s.dev) * (.86 + .16 * (B - .5) + .14 * (M - .5) + .16 * (fib - .5) + .10 * (long - .5) + .035 * fl)[:, None]
    speck = smooth(.80, .90, fbm(p, .9, 2, 83)); c = c * (1 - .28 * speck)[:, None]; crush = sat(E * (.6 + .8 * M)); c = lerp(c, torch.tensor([[.46, .325, .190]], device=s.dev) * (.8 + .4 * fib)[:, None], (crush * .55)[:, None]); wet = smooth(.55, .85, spread(fbm(p, 24, 3, 84))); c = c * (1 - .20 * wet)[:, None]; de, ha = f["deep"][i].float() * X, f["hair"][i].float() * X; c = lerp(c, torch.tensor([[.50, .37, .22]], device=s.dev), sat(de * .6 + ha * .10)[:, None])
    dent = smooth(.70, .92, fbm(p, 13, 2, 85)); return c, .88 - .05 * wet - .08 * sat(U) * M, torch.zeros_like(E), (fl - .5) * .040 + (fib - .5) * .018 - dent * .35 - crush * .05 - de * .05


def m_mailtube(s, i):
    """Mailing tube: paper wound in a spiral, one seam every 60 mm."""
    a, t, r0 = _axis(s, i); f = s.f0; q = t / 58.0 + a / (2 * math.pi); w = (q - torch.floor(q)) * 58.0; fib = spread(fbm(s.pos[i], .6, 3, 86, .62)); seam = torch.exp(-((w - .8) / .35) ** 2); c = _tint(s, i, (.420, .285, .155), .12) * (.90 + .20 * fib)[:, None] * (1 - .50 * seam)[:, None]; E = s.edge[i].float(); c = lerp(c, torch.tensor([[.52, .40, .26]], device=s.dev), sat(E * .5 * (.4 + f["med"][i].float()))[:, None]); return c, .84 + 0 * t, torch.zeros_like(t), (fib - .5) * .014 - seam * .10 + smooth(0, 14, w) * .03


def m_packtape(s, i):
    """Brown packing tape: glossy film, trapped air, wrinkles across it."""
    p, f = s.pos[i], s.f0; M, F = f["med"][i].float(), f["fine"][i].float(); wr = spread(fbm(p, 3.2, 3, 87, stretch=(3, .7, 3))); air = smooth(.60, .74, fbm(p, 4.4, 3, 88)); c = _tint(s, i, (.225, .118, .046), .10) * (1 + .20 * air)[:, None]; de, ha = f["deep"][i].float(), f["hair"][i].float(); c = lerp(c, torch.tensor([[.42, .30, .18]], device=s.dev), sat(de * .5 + ha * .14)[:, None]); return c, .19 + .16 * air + .10 * (M - .5) + .12 * ha, torch.zeros_like(M), (wr - .5) * .11 + air * .03 - de * .03


SPECIAL.update(enamel=m_enamel, zinc=m_zinc, carton=m_carton, mailtube=m_mailtube, packtape=m_packtape)


# ---------------------------------------------------------------------- the two shotguns: silvery action, old bluing, walnut; mill scale, shelf upright, red drum
RECIPES.update(
    coin=dict(base=(.270, .262, .245), metal=1, rough=.37, bare=(.56, .55, .53), bare_rough=.24, wear=1.0, grain=.0016, lines=.0007, var=.26, dust=1.1, patina=.60, tarnish=.55),
    blued_worn=dict(base=(.030, .033, .043), metal=.92, rough=.25, bare=(.43, .42, .405), bare_rough=.24, wear=1.35, grain=.0008, lines=.0009, var=.18, dust=.8, plum=.85),
    millscale=dict(base=(.062, .064, .071), metal=.82, rough=.43, bare=(.40, .39, .375), bare_rough=.30, wear=1.15, grain=.0052, lines=.0006, var=.26, dust=1.0, patina=.45),
    rubber_red=plastic((.150, .026, .016), .74, .12, .012, dust=1.2), bumper=plastic((.020, .020, .021), .78, .07, .014, dust=1.5),
)
DUST.update(walnut=.9, upright=1.0, drumred=1.0)


def _used(s, i):
    p, f = s.pos[i], s.f0; return p, f, *(v.float() for v in (s.edge[i], s.edge3[i], s.expo[i], f["med"][i], f["fine"][i], f["big"][i], s.rub0[i], s.cav12[i], f["deep"][i], f["hair"][i])), lambda *c: torch.tensor([c], dtype=torch.float32, device=s.dev)


def _grown(x, z, y, q0, mm, k, seed):
    """How wood grows: q0 = distance from the middle of the tree (mm), mm = width of a year, k = how far it wanders. Gives the late wood of every year, dark bands that follow the years, thin veins, fibres, pores."""
    g = torch.stack([x, z, y], 1); w = lambda cell, o, j, st: fbm(g, cell, o, seed + j, stretch=(1, 1, st)) - .5; rad = q0 + k * (w(38, 3, 0, 4) * 34 + w(11, 3, 1, 7) * 6.0) + w(3.2, 3, 2, 9) * 1.5 + w(1.1, 2, 3, 12) * .55; q = rad / mm; fr = q - torch.floor(q); t = torch.stack([q, y * .016, x * 0], 1)
    late = fr ** 2.4 * (1 - smooth(.90, 1.0, fr)) * (.35 + .65 * spread(fbm(t, 2.3, 2, seed + 4))); band = spread(fbm(t * torch.tensor([[1.0, 1.0, 1.0]], device=x.device), 5.5, 3, seed + 5)); vein = smooth(.70, .92, spread(fbm(torch.stack([q * 1.0, y * .010, x * 0 + 9], 1), 1.15, 2, seed + 6)))
    fib = spread(fbm(g, .46, 3, seed + 7, .65, stretch=(1, 1, 44))); coarse = spread(fbm(g, 1.3, 3, seed + 8, .6, stretch=(1, 1, 34))); pore = lambda lo, hi, st: smooth(lo, hi, fbm(g, .50, 2, seed + 9, .6, stretch=(1, 1, st))); return fr, late, band, vein, fib, coarse, pore


def stock_wood(light, mid, dark, worn_, dry=0.0, seed=121, knots=(), tree={}, comb={}):
    """Old oiled stock wood: dark bands and thin lines that run through the whole piece and follow the drop of the butt, long fibres, open pores, a little figure; darkened and polished by hands, dry and pale where the finish is worn off.
    dry = 1: the oil is long gone; grey, rough, with fine cracks along the grain. tree = {gun: seed}: another piece of wood for one gun, when a dark band would lie where it looks like a stain. comb = {gun: (from, to, rougher)}: behind that place on the barrel's axis cheeks have rubbed the varnish off the top."""
    def f(s, i):
        sd = tree.get(s.name, seed)
        p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); x, y = p[:, 0], p[:, 1]; z = p[:, 2] + .08 * (torch.sqrt((y - 6) ** 2 + 900) - (y - 6)); fr, late, band, vein, fib, coarse, pore = _grown(x, z, y, torch.hypot(x * .8 + 34, z * .8 - 60) + y * .010, 2.9, .75, sd)
        po = pore(.68, .84, 13) * (.40 + .60 * (1 - fr)) * smooth(.62, .30, s.nrm[i, 1].abs().float()); fig = spread(fbm(torch.stack([x, z, y], 1), 8.0, 3, sd + 16, stretch=(2.4, 2.4, .7))); k = sat(.10 + .50 * (band - .28) + .48 * late + .42 * vein + .20 * (1 - fib) + .20 * (coarse - .5)); c = lerp(C(*light), C(*mid), sat(k * 1.7)[:, None]); c = lerp(c, C(*dark), sat(k * 1.45 - .60)[:, None])
        for ky, kz, kr in knots:                                      # branches: a dark red-brown eye with its own rings, darker grain flowing round it, a drop of resin below
            d = torch.sqrt(((y - ky) / 1.55) ** 2 + (p[:, 2] - kz) ** 2 + .3) / kr + .16 * (F - .5); eye = smooth(1.06, .90, d); halo = torch.exp(-((d - 1.0) / .55).clamp(min=0) ** 2) * (1 - eye); ring = .5 + .5 * torch.cos(d * 19.0); c = lerp(c, c * C(.62, .50, .40), (halo * (.45 + .35 * ring))[:, None]); c = lerp(c, C(.105, .044, .018) * (.62 + .60 * ring + .3 * (fib - .5))[:, None], eye[:, None]); c = lerp(c, C(.030, .014, .008), (torch.exp(-((d - .98) / .07) ** 2) * .7)[:, None])
        c = c * (1 + .22 * (fig - .5) + .16 * (B - .5))[:, None] * (1 - .46 * po)[:, None]; hand = sat(U * (.45 + .75 * M)); grime = smooth(.25, .75, cav + .3 * (M - .5)); c = c * (1 - .34 * hand)[:, None] * (1 - .45 * grime)[:, None]; r = .43 + .10 * (B - .5) + .08 * (1 - fib) + .05 * (fig - .5) + .16 * po - .15 * hand + .12 * grime
        worn = smooth(.50 - .16 * dry, .82 - .18 * dry, .22 * dry * (B - .2) + E * (.45 + .85 * M) * (.6 + .5 * X) + .22 * E3 * M); c = lerp(c, C(*worn_) * (.70 + .5 * fib)[:, None], (worn * .60)[:, None]); r = r + worn * .16; c = lerp(c, C(.215, .122, .068), sat((de * .55 + ha * .16) * X)[:, None])
        if s.name in comb: y0, y1, k0 = comb[s.name]; r = r + k0 * smooth(y0, y1, y) * smooth(.25, .75, s.nrm[i, 2].float())
        crk = smooth(.750, .790, fbm(torch.stack([x, z, y], 1), 1.7, 2, sd + 21, .5, stretch=(1, 1, 34))) * smooth(.62, .30, s.nrm[i, 1].abs().float()) * dry; c = c * (1 - .80 * crk)[:, None]; r = r + .11 * dry + .10 * crk
        dent, nick = smooth(.79, .92, fbm(p, 7.5, 2, 128)), smooth(.80, .90, fbm(p, 3.4, 2, 129)); return c * (1 - .22 * dent - .14 * nick)[:, None], r, torch.zeros_like(r), -crk * .22 - po * .026 + (fib - .5) * .012 - late * .012 - de * X * .05 - ha * X * .007 - dent * .15 - nick * .07 + f["g2"][i].float() * .0014
    return f


m_walnut = stock_wood((.176, .082, .036), (.092, .039, .0170), (.030, .0122, .0062), (.250, .142, .076), tree=dict(wpn_double=129), comb=dict(wpn_double=(66, -40, .18)))
RECIPES.update(leather=dict(RECIPES["leather"], rough=.72, var=.15))              # dry old leather: seen along its surface, right under the eye, the smoother one looked like frosted plastic
RECIPES.update(matted=dict(RECIPES["steel_dark"], base=(.034, .035, .039), metal=.55, rough=.70, bare=(.26, .255, .25), bare_rough=.52, wear=.7))   # blasted dull so that no lamp shines into the aiming eye

def m_harness(s, i):
    """Harness leather, forty years old: pebbled skin with wrinkles, cracks where it dried out, dark and smooth where cheek and hand lie, rubbed pale along every edge, the cut edge burnished."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); w = torch.stack([fbm(p, 5.0, 2, 241) - .5, fbm(p, 5.0, 2, 242) - .5, fbm(p, 5.0, 2, 243) - .5], 1); v, d = _voronoi(p + 1.6 * w, 1.85, 37); peb = smooth(.0, .44, d); n = spread(fbm(p, 9.0, 4, 246, .55)); hand = sat(U * (.40 + .8 * M))
    wr = torch.exp(-((fbm(p, 15, 3, 244) - .5) / .011) ** 2) * smooth(.38, .62, spread(fbm(p, 24, 2, 245))); dry = smooth(.42, .84, .46 * n + .62 * E * (.35 + .9 * M) + .20 * (B - .3)); v2, d2 = _voronoi(p + 3.0 * w, 5.6, 41); crack = smooth(.075, .015, d2) * dry; low = sat(.34 * (1 - peb) + .80 * wr + crack)
    c = lerp(C(.050, .0215, .0098), C(.128, .060, .0255), sat(.18 + .85 * (n - .22) + .25 * (B - .5))[:, None]) * (.86 + .22 * peb + .10 * (v - .5) + .14 * (F - .5))[:, None] * (1 - .30 * hand)[:, None]; c = lerp(c, C(.0165, .0080, .0048), (low * .72)[:, None]); worn = smooth(.46, .84, E * (.5 + .8 * M) * (.6 + .5 * X) + .20 * E3 * M + .14 * (n - .5)); c = lerp(c, C(.250, .142, .072) * (.70 + .5 * F)[:, None], (worn * .72)[:, None])
    c = lerp(c, C(.215, .122, .063), sat((de * .62 + ha * .20) * X)[:, None]); cut_ = smooth(.80, .95, s.nrm[i, 1].abs().float()); c = lerp(c, C(.040, .0185, .0100), (cut_ * .75)[:, None]); r = .68 - .15 * hand * peb + .10 * (1 - peb) + .06 * dry + .10 * worn + .05 * (F - .5) - .16 * cut_; return c, r, torch.zeros_like(r), (peb - .5) * .072 * (1 - .45 * hand) * (1 - cut_) - wr * .17 - crack * .14 - de * X * .05 + (F - .5) * .014


SPECIAL.update(harness=m_harness); DUST.update(harness=1.0)


def m_upright(s, i):
    """Galvanized shelf upright after years on a loading dock: the crystals are still there, under grey dirt."""
    c, r, m, h = m_zinc(s, i); B = s.f0["big"][i].float(); return c * (.62 + .16 * B)[:, None], sat(r + .05), m, h


def m_drumred(s, i):
    """Fire red baked onto pressed sheet steel: chipped along every lobe, primer at the rims of the chips, rust that starts in them."""
    p, f = s.pos[i], s.f0; E, X, M, F, B, U = (v.float() for v in (s.edge[i], s.expo[i], f["med"][i], f["fine"][i], f["big"][i], s.rub0[i])); cav = s.cav12[i].float(); C = lambda *c: torch.tensor([c], dtype=torch.float32, device=s.dev)
    n, n2, peel = spread(fbm(p, 7.0, 4, 131, .55)), spread(fbm(p, 1.6, 3, 132)), fbm(p, 1.4, 2, 133); c = lerp(C(.205, .0085, .0070), C(.315, .0150, .0105), spread(fbm(p, 55, 2, 134))[:, None]) * (1 + .12 * (M - .5) + .05 * (F - .5))[:, None]
    wear = .60 * n + .30 * n2 + .50 * E * (.4 + M) + .16 * U + .08 * cav; chip = smooth(.845, .872, wear); rim = smooth(.790, .845, wear) * (1 - chip); ru = smooth(.40, .78, spread(fbm(p, 2.8, 3, 135))); steel = C(.25, .225, .205) * (.7 + .5 * F)[:, None]; rust = C(.120, .042, .015) * (.6 + .8 * n2)[:, None]
    c = lerp(c, C(.150, .060, .045), (smooth(.72, .92, wear + .2 * cav) * .35)[:, None]); c = lerp(c, C(.23, .215, .20), (rim * .55)[:, None]); c = lerp(c, lerp(steel, rust, ru[:, None]), chip[:, None]); ha, de = f["hair"][i].float() * X, f["deep"][i].float() * X; c = lerp(c, C(.46, .105, .080), sat(ha * .30)[:, None]); c = lerp(c, C(.36, .34, .32), sat(de * .75)[:, None])
    hand = sat(U * (.4 + .7 * M)); r = .30 + .10 * (B - .5) + .07 * (M - .5) - .07 * hand + .06 * ha; r = lerp(r, .46 + .25 * n2, chip); return c, r, sat(chip * .75 * (1 - .85 * ru) + sat(de) * .5), (peel - .5) * .018 - chip * .085 + rim * .010 - de * .03 - ha * .004


def m_flannel(s, i):
    """Red and black buffalo plaid: big checks, half tones where they cross, threads, pills, fuzz at the edges, worn thin where the cheek lies."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); w = p + 1.1 * torch.stack([fbm(p, 14, 2, 231) - .5, fbm(p, 14, 2, 232) - .5, fbm(p, 14, 2, 233) - .5], 1); a = w[:, 1] * .985 + w[:, 0] * .17; b = w[:, 2] * .985 - w[:, 1] * .17 + w[:, 0].abs() * .75; A, Bk = smooth(-.10, .10, torch.sin(a * math.pi / 12.5)), smooth(-.10, .10, torch.sin(b * math.pi / 12.5)); red, blk = C(.300, .0125, .0110), C(.0125, .0110, .0115)
    tw = (a + b) / 1.5; tw = tw - torch.floor(tw); thread = smooth(.40, .60, tw) * smooth(1.0, .82, tw); mix_ = (A + Bk) * .5; k = torch.where((mix_ > .25) & (mix_ < .75), thread, mix_); c = lerp(red, blk, k[:, None]) * (1 + .16 * (B - .5) + .20 * (F - .5))[:, None]; fuzz = spread(fbm(p, .42, 3, 234, .65)); c = c * (.80 + .42 * fuzz)[:, None]; pill = smooth(.80, .88, fbm(p, 1.7, 2, 235)); c = lerp(c, c * 1.5 + .012, (pill * .5)[:, None]); thin = sat(U * (.35 + .6 * M)); c = lerp(c, c * 1.25 + .010, (thin * .5)[:, None]); grime = smooth(.3, .9, cav); c = c * (1 - .45 * grime)[:, None]
    return c, .93 - .10 * thin, torch.zeros_like(E), (thread - .5) * .05 + (fuzz - .5) * .07 + pill * .10 - E * .04


def m_mailer(s, i):
    """Padded envelope of brown paper: long fibres and dark flecks, the bubbles of the lining press through, soft creases, scuffed pale on top of the folds, greasy where the cheek lies."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); n = s.nrm[i].abs().float(); fib = spread(fbm(p, .75, 3, 401, .62)); lng = spread(fbm(torch.stack([p[:, 0], p[:, 2], p[:, 1]], 1), .9, 3, 402, stretch=(1, 1, 9)))
    def dome(a, b, q=9.6):
        r = q * .866; best = torch.full_like(a, 9.0)
        for o in (0.0, .5): x = a / q - o; y = b / (2 * r) - o; best = torch.minimum(best, torch.sqrt(((x - torch.round(x)) * q) ** 2 + ((y - torch.round(y)) * 2 * r) ** 2))
        return smooth(q * .47, q * .22, best)
    k = smooth(.35, .65, n[:, 2] / (n[:, 0] + n[:, 2] + 1e-4)); bub = lerp(dome(p[:, 1], p[:, 2]), dome(p[:, 1], p[:, 0]), k); q = fbm(p, 21, 3, 403) - .5; crease = torch.exp(-(q / .012) ** 2) * smooth(.40, .62, fbm(p, 30, 2, 404)); c = lerp(C(.345, .205, .098), C(.430, .275, .145), B[:, None]) * (1 + .20 * (fib - .5) + .16 * (lng - .5))[:, None]
    fleck = smooth(.80, .86, fbm(p, .9, 2, 405)); c = lerp(c, C(.150, .080, .036), (fleck * .55)[:, None]); hand = sat(U * (.4 + .8 * M)); c = c * (1 - .30 * hand)[:, None]; scuff = sat(E * (.5 + .7 * M) + .30 * bub * smooth(.52, .75, M) * X + .5 * crease); c = lerp(c, C(.560, .415, .260) * (.8 + .4 * fib)[:, None], (scuff * .55)[:, None]); grime = smooth(.25, .8, cav); c = c * (1 - .50 * grime)[:, None]
    return c, .80 - .24 * hand + .06 * fib, torch.zeros_like(E), bub * .24 - crease * .12 + (fib - .5) * .030 + (lng - .5) * .016 - de * X * .05


def m_brass_cast(s, i):
    """Brass cast in sand long ago: brown and dull in every low place, a little green in the corners, bright where hands and years have polished the high ones; pores of the casting."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); cast = spread(fbm(p, 1.1, 3, 191)); hi = sat(.34 + .42 * (X - .5) + .85 * E * (.4 + .7 * M) + .30 * E3 + .62 * U * (.55 + .6 * M) + .34 * (B - .5) + .26 * (M - .5) - 1.5 * cav); c = lerp(C(.108, .058, .0215), C(.300, .178, .062), smooth(.0, .55, hi)[:, None]); c = lerp(c, C(.560, .365, .140), smooth(.42, 1.0, hi)[:, None]) * (1 + .10 * (F - .5) + .08 * (cast - .5))[:, None]
    red = smooth(.55, .85, spread(fbm(p, 16, 3, 192))) * (1 - smooth(.5, .9, hi)); c = lerp(c, C(.170, .070, .028), (red * .35)[:, None]); green = smooth(.42, .85, cav + .35 * (M - .5) + .2 * (B - .5)); c = lerp(c, C(.040, .060, .040), (green * .50)[:, None]); sc = sat(ha * .20 + de * .85) * X; c = lerp(c, C(.70, .48, .20), sc[:, None])
    pit = smooth(.80, .88, fbm(p, .8, 2, 193)) * (1 - .7 * smooth(.5, 1, hi)); r = .56 - .32 * smooth(.05, .95, hi) + .05 * (M - .5) + .16 * green; return c * (1 - .35 * pit)[:, None], r - .05 * sc, sat(1 - .55 * green - .20 * (1 - hi)), (cast - .5) * .020 * (1 - .8 * smooth(.4, 1, hi)) - pit * .030 - de * X * .03 - ha * X * .005


def _local(s, i, style, med):
    """How much of g.wear(at, r, amount, style) lies on each point, for styles the shared painter does not know."""
    k = torch.zeros(len(med), device=s.dev)
    for m in s.spec["marks"]:
        if m["kind"] == "wear" and m["style"] == style: d = (s.pos[i] - torch.tensor(m["at"], dtype=torch.float32, device=s.dev)).norm(dim=1) / m["r"]; k = k + (1 - smooth(.25, 1.0, d + (med - .5) * .5)) * m["amount"]
    return sat(k)


def machine_paint(deep_, fresh, primer=(.110, .046, .030), seed=221):
    """Thick paint of forklifts and pallet jacks: orange peel, sun-faded clouds, chips with a rim of primer that go down to dark steel, most of them at edges and wherever g.wear(..., "chip") says; grime in the corners, long scrapes."""
    def f(s, i):
        p, ff = s.pos[i], s.f0; E, X, M, F, B, U = s.edge[i].float(), s.expo[i].float(), ff["med"][i].float(), ff["fine"][i].float(), ff["big"][i].float(), s.rub0[i].float(); E3, cav = s.edge3[i].float(), s.cav12[i].float(); C = lambda *c: torch.tensor([c], device=s.dev); K = _local(s, i, "chip", M); peel = fbm(p, 1.6, 2, seed); fade = spread(fbm(p, 64, 2, seed + 1))
        c = lerp(C(*deep_), C(*fresh), fade[:, None]) * (1 + .08 * (M - .5) + .05 * (F - .5) + .10 * (B - .5))[:, None]; n = spread(fbm(p, 5.4, 4, seed + 2, .56)); n2 = spread(fbm(p, 1.5, 3, seed + 3)); w = .56 * n + .28 * n2 + .52 * E * (.35 + M) + .16 * E3 + .09 * U + .06 * cav + K * (.23 + .34 * E + .14 * E3)
        chip = smooth(.865, .885, w); rim = smooth(.825, .855, w) * (1 - chip); steel = C(.150, .142, .135) * (.65 + .6 * F)[:, None]; rust = C(.125, .046, .016) * (.6 + .8 * n2)[:, None]; bare = lerp(steel, rust, (smooth(.50, .85, spread(fbm(p, 3.4, 3, seed + 4))) * .75)[:, None]); grime = smooth(.30, .95, cav * .9 + .30 * (M - .5) + .22 * (B - .5)); c = lerp(c, C(.050, .036, .018), (grime * .62)[:, None])
        stain = smooth(.66, .90, .60 * spread(fbm(p, 6.4, 3, seed + 2, .56, stretch=(1, 1, 3.0))) + .26 * n2 + .30 * E * (.4 + M) + .10 * K); c = lerp(c, c * C(.62, .50, .40), (stain * .42)[:, None]); c = lerp(c, C(*primer), (rim * .80)[:, None]); c = lerp(c, bare, chip[:, None]); ha, de = ff["hair"][i].float() * X, ff["deep"][i].float() * X
        c = lerp(c, C(*fresh) * 1.12, sat(ha * .26 * (1 - chip))[:, None]); c = lerp(c, C(.105, .070, .040), sat(de * .72 * (1 - chip))[:, None]); hand = sat(U * (.4 + .7 * M)); r = .37 + .08 * (B - .5) + .06 * (M - .5) - .10 * hand + .05 * ha + .20 * grime + .08 * stain; r = lerp(r, .44 + .22 * n2, chip); return c, r, sat(chip * .70), (peel - .5) * .018 - chip * .095 + rim * .012 - de * .035 - ha * .004
    return f


SPECIAL.update(flannel=m_flannel, mailer=m_mailer, van_blue=machine_paint((.0062, .0125, .046), (.0110, .0230, .082), (.255, .255, .245), 611), pine=stock_wood((.520, .325, .155), (.385, .210, .088), (.205, .095, .036), (.470, .320, .180), .10, 501, ((-222, -18, 6.4), (-128, 14, 4.2), (-262, 4, 3.4), (182, 38, 3.6), (252, 32, 5.0), (338, 40, 3.2), (-52, 20, 2.6))), paint_lot=machine_paint((.545, .285, .0085), (.655, .375, .0125)), mahogany=stock_wood((.215, .062, .030), (.112, .029, .0140), (.036, .0105, .0062), (.285, .126, .068), 0.0, 401), walnut=m_walnut, upright=m_upright, drumred=m_drumred, brass_cast=m_brass_cast, oldwood=stock_wood((.196, .108, .052), (.112, .055, .0255), (.040, .0185, .0098), (.236, .158, .098), 1.0, 301))


# ---------------------------------------------------------------------- used for years: finishes that break on every corner, oil that stays in the low places, front-door oak, birch plywood
RECIPES.update(
    polymer_hard=dict(base=(.0180, .0180, .0186), metal=0, rough=.55, wear=1.0, grain=.011, var=.12, dust=1.1, plastic=1, nick=.125),
    resin_red=plastic((.150, .0125, .0095), .33, .10, .0022, dust=.9),
    browned=dict(base=(.052, .036, .029), metal=.82, rough=.40, bare=(.36, .335, .31), bare_rough=.28, wear=1.20, grain=.0030, lines=.0006, var=.30, dust=1.2, plum=.7, patina=.55),
    brass_old=dict(base=(.400, .245, .085), metal=1, rough=.36, bare=(.72, .49, .20), bare_rough=.22, wear=.85, grain=.0016, lines=.0010, var=.24, dust=1.1, patina=.45, tarnish=.60),
    nickel_old=dict(base=(.42, .39, .345), metal=1, rough=.26, bare=(.55, .40, .20), bare_rough=.30, wear=.80, grain=.0010, lines=.0006, var=.16, dust=1.0, tarnish=.55, patina=.25),
    lead=dict(base=(.150, .150, .158), metal=.85, rough=.52, bare=(.33, .33, .34), bare_rough=.36, wear=.9, grain=.0020, lines=0, var=.16, dust=.8), enamel_cream=plastic((.56, .50, .385), .17, .50, .0006),
    rawhide=dict(base=(.255, .150, .072), metal=0, rough=.62, wear=.8, grain=.012, var=.30, dust=1.2, plastic=1, nick=.38),
)
RECIPES.update(
    basket_red=plastic((.440, .0165, .0130), .36, .44, .003), btn_green=plastic((.0120, .270, .070), .30, .45, .002), van_white=plastic((.600, .600, .575), .27, .40, .001), retro=dict(base=(.500, .510, .520), metal=.72, rough=.31, bare=(.22, .22, .225), bare_rough=.55, wear=.7, grain=.0010, lines=0, var=.10, dust=1.0), wire_green=plastic((.0085, .060, .022), .42, .20, .002), ebony=dict(base=(.0165, .0125, .0110), metal=0, rough=.34, wear=.6, grain=.0030, var=.20, dust=.8, plastic=1, nick=.10), ornament=dict(base=(.560, .0130, .0165), metal=1, rough=.085, bare=(.62, .62, .62), bare_rough=.20, wear=.25, grain=.0003, lines=0, var=.05, dust=.35), vial=plastic((.300, .520, .020), .08, .40, 0), vial_air=plastic((.640, .760, .300), .06, .40, 0),
)
DUST.update(mailer=.9, van_blue=1.0, pine=.8, flannel=1.0, paint_lot=1.0, mahogany=.6, oldwood=1.3, brass_cast=1.1, oak=.9, ply=.8, alu_hard=1.0, alu_warm_hard=1.1, steel_hard=.9, park=1.0, stainless=1.0)


def m_oak(s, i):
    """Oak from a front door under yellowed varnish: arched grain, rows of open pores; the varnish has flaked off along the edges and the wood below is dry and grey; dark and polished where hands go."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); x, y, z = p[:, 0], p[:, 1], p[:, 2]; fr, late, band, vein, fib, coarse, pore = _grown(x, z, y, torch.hypot(x * .9 + 40 + .16 * y, (z - 46) * 1.0), 3.3, .8, 141)
    early = 1 - smooth(.04, .40, fr); po = pore(.60, .84, 15) * (.10 + .90 * early) * .74; k = sat(.12 + .30 * early + .34 * (band - .35) + .16 * late + .20 * vein + .20 * (1 - fib) + .22 * (coarse - .5)); c = lerp(C(.236, .124, .050), C(.140, .066, .0250), sat(k * 1.6)[:, None]); c = lerp(c, C(.050, .0215, .0100), sat(k * 1.5 - .74)[:, None]) * (1 - .70 * po)[:, None] * (1 + .18 * (B - .5))[:, None]
    hand = sat(U * (.45 + .75 * M)); grime = smooth(.25, .75, cav + .3 * (M - .5)); c = c * (1 - .42 * hand)[:, None] * (1 - .45 * grime)[:, None]; r = .27 + .10 * (B - .5) + .05 * (1 - fib) + .10 * po - .06 * hand + .14 * grime
    n7 = spread(fbm(p, 6.0, 4, 147, .55)); n2 = spread(fbm(p, 1.5, 3, 148)); w = E * (.45 + .85 * M) * (.6 + .5 * X) + .30 * (n7 - .5) + .12 * (n2 - .5) + .10 * E3 * M; flake = smooth(.53, .57, w); lip = smooth(.47, .53, w) * (1 - flake)
    dry = lerp(C(.185, .128, .084), C(.098, .058, .033), sat(k * 1.3)[:, None]) * (1 - .6 * po)[:, None] * (1 - .55 * hand)[:, None]; c = lerp(c, dry, (flake * .90)[:, None]); c = lerp(c, C(.31, .19, .10), (lip * .30)[:, None]); r = lerp(r, .60 + .10 * (1 - fib) - .20 * hand, flake); c = lerp(c, C(.245, .152, .085), sat((de * .60 + ha * .16) * X)[:, None])
    dent, nick = smooth(.79, .92, fbm(p, 8.0, 2, 149)), smooth(.81, .91, fbm(p, 3.2, 2, 150)); return c * (1 - .24 * dent - .16 * nick)[:, None], r, torch.zeros_like(r), -po * (.030 + .045 * flake) + (fib - .5) * .011 - early * .010 - flake * .050 + lip * .012 - de * X * .05 - ha * X * .006 - dent * .17 - nick * .08 + f["g2"][i].float() * .0012


def m_ply(s, i):
    """Birch plywood, the stuff flat-pack furniture is made of: glued layers across the gun, long and cross grain in turn. Lacquered once, dark from hands since."""
    p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); x, y, z = p[:, 0], p[:, 1], p[:, 2]; L = (x + .72 + .30 * (fbm(p, 24, 2, 151) - .5)) / 1.44; n = torch.floor(L); fr = L - n; odd = (torch.remainder(n, 2) > .5).float(); v = torch.frac(torch.sin(n * 37.7) * 4373.1).abs(); side = 1 - smooth(.90, .992, s.nrm[i, 0].abs().float()); a, b = y + .22 * z, z - .22 * y
    fr2, late, band, vein, fib, coarse, _ = _grown(x * 0 + n * 13, b, a, (b * .55 + n * 9) + 6 * torch.sin(a / 47 + n), 5.2, 1.0, 161); gb = torch.stack([x * 2.5, a, b], 1); cross = spread(fbm(gb, .55, 3, 153, .6, stretch=(1, 1, 5))); fleck = smooth(.78, .88, fbm(torch.stack([x, b, a], 1), .60, 2, 156, stretch=(1, 1, 3.0)))
    k = sat(.16 + .34 * late + .40 * (band - .4) + .18 * (1 - fib) + .24 * (coarse - .5) + .22 * (v - .5)); c = lerp(C(.300, .180, .080), C(.178, .096, .038), sat(k * 1.5)[:, None]); end = lerp(C(.150, .080, .034), C(.066, .031, .0130), sat((1 - cross) * .75 + v * .3)[:, None]); c = lerp(c, end, (odd * side * .92)[:, None]) * (1 - .26 * fleck * (1 - odd * side))[:, None] * (1 + .20 * (B - .5))[:, None]
    glue = (1 - smooth(.04, .13, torch.minimum(fr, 1 - fr))) * side; c = lerp(c, C(.040, .018, .008), (glue * .85)[:, None]); hand = sat(U * (.50 + .75 * M)); grime = smooth(.22, .72, cav + .3 * (M - .5)); c = c * (1 - .50 * hand)[:, None] * (1 - .48 * grime)[:, None]; r = .33 + .10 * (B - .5) + .06 * (1 - fib) + .14 * odd * side - .10 * hand + .12 * grime
    w = E * (.45 + .85 * M) * (.6 + .5 * X) + .22 * (spread(fbm(p, 5.0, 4, 157, .55)) - .5); flake = smooth(.52, .60, w); c = lerp(c, C(.262, .176, .106) * (.65 + .5 * fib)[:, None] * (1 - .45 * odd * side)[:, None], (flake * .70 * (1 - .6 * hand))[:, None]); r = lerp(r, .62 - .16 * hand, flake); c = lerp(c, C(.31, .21, .125), sat((de * .55 + ha * .15) * X)[:, None])
    dent, nick = smooth(.80, .92, fbm(p, 8.0, 2, 158)), smooth(.82, .91, fbm(p, 3.0, 2, 159)); return c * (1 - .24 * dent - .22 * nick)[:, None], r, torch.zeros_like(r), (fib - .5) * .014 - glue * .045 - odd * side * .020 - fleck * .010 - flake * .030 - de * X * .05 - ha * X * .006 - dent * .16 - nick * .08 + f["g2"][i].float() * .0012


def metal(base, mt, rough, bare, bare_rough, wear=1.0, grain=.0040, lines=0.0, oil=.5, brown=0.0, var=.20):
    """A finish on metal after years of hands, slings and shelves: where it is touched it thins out softly and shines, fine scratches along the gun lay it bare, corners and small dings are bright, old oil stays in the low places."""
    def f(s, i):
        p, f, E, E3, X, M, F, B, U, cav, de, ha, C = _used(s, i); g1, g2 = f["g1"][i].float(), f["g2"][i].float(); patch = spread(fbm(p, 7.5, 3, 181, stretch=(1, 2.6, 1))); W = sat(U * (.30 + .95 * patch) + .34 * E3 * (.4 + M)) * X * (1 - .9 * sat(cav * 2.2))
        def scr(a, cell, L, seed): ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); q = torch.stack([p[:, 0], p[:, 1] * ca + (p[:, 2] + p[:, 0] * .7) * sa, p[:, 2] * ca - p[:, 1] * sa], 1); th = 1.10 - .40 * W * wear ** .5; return smooth(th, th + .30, spread(fbm(q, cell, 2, seed, .6, stretch=(1, L, 1))))
        fine = sat(scr(2, .24, 70, 182) * .95 + scr(-11, .22, 52, 183) * .75 + scr(19, .20, 38, 184) * .60); speck = smooth(1.02 - .13 * W, 1.07 - .13 * W, spread(fbm(p, .55, 3, 185, .55))); thin = smooth(.06, 1.0, U * (.72 + .5 * (B - .5) + .55 * (patch - .5))) * min(1, wear * .75)
        c = C(*base) * (1 + var * ((B - .5) * 1.1 + (M - .5) * .7 + (F - .5) * .35))[:, None]; r = rough + (B - .5) * .08 + (M - .5) * .07 + g2 * .008; hh = (g1 * .6 + g2) * grain * (1 - .75 * thin)
        if lines: br = fbm(p, .28, 3, 186, .7, stretch=(1, 60, 1)) - .5; hh = hh + br * lines * 9; r = r + br * .16 * min(1, lines / .0015)
        c = lerp(c, lerp(C(*base), C(*bare), .26), (thin * .72)[:, None]); r = r - .13 * thin; e = E * (.50 + .75 * M) * (.55 + .55 * X); edge = smooth(.74 - .16 * wear, .98 - .14 * wear, e * (.72 + .55 * F) + .16 * E3 * W); lay = sat(torch.maximum(edge, torch.maximum(fine * .52, speck * .38)))
        if brown: ring = smooth(.25, .60, e * (.72 + .55 * F) + .22 * W) * (1 - lay); c = lerp(c, C(.070, .036, .030), (ring * brown * .5)[:, None]); pt = smooth(.50, .85, M * .55 + F * .3 + cav * .5); c = lerp(c, C(.080, .044, .024), (pt * brown * .42)[:, None]); r = r + pt * .08 * brown
        sc = sat(ha * .24 + de * .95) * X; full = sat(lay + sc * (1 - lay)); c = lerp(c, C(*bare) * (.80 + .4 * F)[:, None], full[:, None]); r = lerp(r, bare_rough + (F - .5) * .10, full); m = lerp(torch.full_like(r, mt), torch.ones_like(r), full)
        o = smooth(.45, .80, B * .6 + .5 * M) * oil; c = c * (1 - .24 * o)[:, None]; r = r - o * .09; g = smooth(.22, .75, cav + .3 * (M - .5)); c = lerp(c, C(.021, .0185, .016), (g * .55)[:, None]); r = r + g * .16; ding = smooth(.86, .95, spread(fbm(p, 3.4, 2, 187))) * sat(E3 * 1.3); return c, r, sat(m - .45 * g), hh * (1 - .6 * full) - fine * .004 - speck * .010 - de * X * .018 - ha * X * .004 - ding * .09
    return f


SPECIAL.update(oak=m_oak, ply=m_ply,
    alu_hard=metal((.047, .048, .052), .78, .43, (.60, .60, .585), .29, 1.25, .0040), alu_warm_hard=metal((.080, .070, .057), .74, .45, (.60, .60, .58), .30, 1.25, .0044, oil=.45), steel_hard=metal((.043, .043, .047), .86, .36, (.42, .41, .395), .24, 1.25, .0022, .0009, .55, .55),
    park=metal((.064, .066, .064), .78, .50, (.41, .40, .38), .28, 1.30, .0058, .0006, .50, .40), stainless=metal((.292, .286, .275), 1.0, .36, (.55, .54, .53), .22, .85, .0016, .0018, .60))


# ---------------------------------------------------------------------- stickers
RED, BROWN = (190, 32, 22), (74, 44, 20)


def clear_tag(w, h, k):
    """The clearance sticker of the store: put on, forgotten, marked down again."""
    im, d = _canvas(w, h, k, ORANGE, 1.6); W, H = im.size; _fit(d, (W * .5, H * .335), "CLEARANCE", CREAM, H * .30, 900, W * .90, "ms"); d.rounded_rectangle([W * .05, H * .425, W * .95, H * .93], H * .035, fill=CREAM)
    f = _font(H * .135, 750); d.text((W * .095, H * .60), "WAS $49", (90, 86, 78), f, anchor="ls"); L = f.getlength("WAS $49"); d.line([W * .095, H * .565, W * .095 + L, H * .545], fill=RED, width=max(1, int(H * .018))); d.text((W * .095, H * .73), "THEN $19", (90, 86, 78), f, anchor="ls"); L = f.getlength("THEN $19"); d.line([W * .095, H * .695, W * .095 + L, H * .675], fill=RED, width=max(1, int(H * .018))); d.text((W * .095, H * .86), "FINAL SALE", INKK, _font(H * .105, 850), anchor="ls")
    g = _font(H * .44, 900); d.text((W * .905, H * .845), "$9", INKK, g, anchor="rs"); return im


def as_is(w, h, k):
    """Red stamp on white: sold the way it stands there."""
    im, d = _canvas(w, h, k, PAPER, 1.0); W, H = im.size; d.rounded_rectangle([W * .035, H * .07, W * .965, H * .93], H * .07, outline=RED, width=max(1, int(H * .05))); _fit(d, (W * .5, H * .60), "AS IS", RED, H * .50, 900, W * .80, "ms"); _fit(d, (W * .5, H * .80), "NO RETURNS", RED, H * .15, 800, W * .74, "ms"); return im


def back_door(w, h, k):
    """At the rear end, where nobody should stand."""
    im, d = _canvas(w, h, k, (232, 172, 28), .9); W, H = im.size
    for j in range(-2, 14): x = W * .10 * j; d.polygon([(x, H * .20), (x + W * .05, H * .20), (x + W * .05 + H * .20, 0), (x + H * .20, 0)], fill=INKK); d.polygon([(x, H), (x + W * .05, H), (x + W * .05 + H * .20, H * .80), (x + H * .20, H * .80)], fill=INKK)
    _fit(d, (W * .5, H * .525), "STAND CLEAR", INKK, H * .29, 900, W * .92, "ms"); _fit(d, (W * .5, H * .735), "THIS DOOR OPENS OUTWARD", INKK, H * .15, 760, W * .92, "ms"); return im


def tube_tag(w, h, k):
    """The price tag on the string. Printed by the store, finished by the man who built it."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; d.rectangle([W * .07, H * .20, W * .93, H * .325], fill=GREEN); _fit(d, (W * .5, H * .298), "VALUE CENTER", CREAM, H * .080, 850, W * .78, "ms"); _fit(d, (W * .5, H * .415), "EXHAUST PIPE", INKK, H * .070, 750, W * .80, "ms")
    f = _font(H * .19, 900); f = _font(H * .19 * min(1, W * .80 / f.getlength("$19")), 900); d.text((W * .5, H * .60), "$19", INKK, f, anchor="ms"); d.line([W * .12, H * .585, W * .88, H * .495], fill=RED, width=max(1, int(H * .012))); _hand(d, (W * .10, H * .72), "tested", (24, 40, 120), H * .092); _hand(d, (W * .10, H * .815), "once", (24, 40, 120), H * .092); _bars(d, W * .10, H * .865, W * .80, H * .07, 219); return im


def must_go(w, h, k):
    """Printed round the head of the rocket, readable from both sides."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size
    for x in (.25, .75): _fit(d, (W * x, H * .83), "EVERYTHING MUST GO", CREAM + (255,), H * .92, 900, W * .435, "ms")
    for x in (.0, .5, 1.0): d.polygon([(W * x + H * .30 * (1 if j % 2 == 0 else .42) * math.sin(math.pi * j / 5), H * .52 - H * .30 * (1 if j % 2 == 0 else .42) * math.cos(math.pi * j / 5)) for j in range(10)], fill=CREAM + (255,))
    return im


def one_time(w, h, k):
    """Paper sleeve round the motor, printed like a soup can."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), PAPER + (255,)); d = ImageDraw.Draw(im); W, H = im.size; d.rectangle([0, 0, W, H * .13], fill=ORANGE + (255,)); d.rectangle([0, H * .87, W, H], fill=ORANGE + (255,)); d.rectangle([0, H * .13, W, H * .16], fill=GREEN + (255,)); d.rectangle([0, H * .84, W, H * .87], fill=GREEN + (255,))
    for x in (.25, .75):
        t = Image.new("RGBA", (int(H * .66), int(W * .46)), (0, 0, 0, 0)); q = ImageDraw.Draw(t); A, B = t.size; _fit(q, (A * .5, B * .30), "ONE-TIME", INKK, B * .36, 900, A * .98, "ms"); _fit(q, (A * .5, B * .58), "OFFER", INKK, B * .36, 900, A * .98, "ms"); _fit(q, (A * .5, B * .72), "No exchanges. No refunds.", (70, 68, 62), B * .13, 650, A * .92, "ms"); _bars(q, A * .06, B * .80, A * .50, B * .17, 31); q.text((A * .94, B * .965), "1 PC", GREEN, _font(B * .20, 880), anchor="rs"); t = t.rotate(90, expand=True); im.alpha_composite(t, (int(W * x - t.width / 2), int(H * .5 - t.height / 2)))
    return im


def ship_label(w, h, k):
    """Our own shipping label, large on the side of the parcel."""
    im, d = _canvas(w, h, k, (240, 238, 231), .8); W, H = im.size; m = W * .035; d.rectangle([0, 0, W, H * .20], fill=INKK); _fit(d, (m, H * .155), "FREE DELIVERY", (240, 238, 231), H * .155, 900, W * .72); d.text((W - m, H * .145), "F", (240, 238, 231), _font(H * .165, 900), anchor="rs")
    s = lambda x, y, t, px, b=600, c=INKK, a="ls": _fit(d, (W * x, H * y), t, c, H * px, b, W * .60, a); s(.035, .255, "FROM", .034, 700, (110, 108, 100)); s(.035, .310, "Auto Center, bay 3", .050, 650); s(.035, .360, "Value Center", .050, 650); d.line([0, H * .385, W, H * .385], fill=INKK, width=max(1, int(H * .006)))
    s(.035, .435, "SHIP TO", .034, 700, (110, 108, 100)); s(.035, .520, "THE PERSON IN FRONT", .078, 880); s(.035, .590, "Wherever you are standing", .056, 650); d.line([0, H * .625, W, H * .625], fill=INKK, width=max(1, int(H * .012)))
    _bars(d, m, H * .66, W * .60, H * .20, 4405); d.text((m + W * .30, H * .925), "VC 4405 1127 0004", INKK, _font(H * .048, 700), anchor="ms"); d.rectangle([W * .70, H * .205, W * .705, H * .385], fill=INKK); d.text((W * .85, H * .285), "4 PCS", INKK, _font(H * .072, 850), anchor="ms"); d.text((W * .85, H * .350), "31 LB", INKK, _font(H * .060, 700), anchor="ms")
    x0, y0, z = W * .70, H * .655, W * .265 / 21; r = np.random.default_rng(1127)                                      # a square code of our own: random cells, three corner marks
    for a in range(21):
        for b in range(21):
            if r.random() < .48 and not ((a < 8 or a > 12) and b < 8 or a < 8 and b > 12): d.rectangle([x0 + a * z, y0 + b * z, x0 + (a + 1) * z, y0 + (b + 1) * z], fill=INKK)
    for a, b in ((0, 0), (14, 0), (0, 14)): d.rectangle([x0 + a * z, y0 + b * z, x0 + (a + 7) * z, y0 + (b + 7) * z], fill=INKK); d.rectangle([x0 + (a + 1) * z, y0 + (b + 1) * z, x0 + (a + 6) * z, y0 + (b + 6) * z], fill=(240, 238, 231)); d.rectangle([x0 + (a + 2) * z, y0 + (b + 2) * z, x0 + (a + 5) * z, y0 + (b + 5) * z], fill=INKK)
    s(.035, .980, "NO SIGNATURE REQUIRED", .042, 800); return im


def end_first(w, h, k):
    """Printed on the board: which end leaves first."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; c = BROWN + (235,); d.polygon([(0, H * .5), (W * .17, H * .06), (W * .17, H * .34), (W * .29, H * .34), (W * .29, H * .66), (W * .17, H * .66), (W * .17, H * .94)], fill=c); _fit(d, (W * .33, H * .47), "THIS END", c, H * .44, 900, W * .66); _fit(d, (W * .33, H * .93), "GOES FIRST", c, H * .44, 900, W * .66); return im


def end_first_r(w, h, k):
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; c = BROWN + (235,); d.polygon([(W, H * .5), (W * .83, H * .06), (W * .83, H * .34), (W * .71, H * .34), (W * .71, H * .66), (W * .83, H * .66), (W * .83, H * .94)], fill=c); _fit(d, (W * .67, H * .47), "THIS END", c, H * .44, 900, W * .66, "rs"); _fit(d, (W * .67, H * .93), "GOES FIRST", c, H * .44, 900, W * .66, "rs"); return im


def care(w, h, k):
    im, d = _canvas(w, h, k, RED, .8); W, H = im.size; d.rectangle([W * .025, H * .05, W * .975, H * .95], outline=CREAM, width=max(1, int(H * .025))); _fit(d, (W * .5, H * .50), "HANDLE", CREAM, H * .36, 900, W * .86, "ms"); _fit(d, (W * .5, H * .83), "WITH CARE", CREAM, H * .27, 900, W * .86, "ms"); return im


def house_no(w, h, k):
    """Four reflecting number tiles from the hardware aisle: the store's own address."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; t = W / 4
    for j, c in enumerate("1127"): d.rounded_rectangle([t * j + t * .03, H * (.02 + (.03 if j == 2 else 0)), t * (j + 1) - t * .03, H * (.95 + (.03 if j == 2 else 0))], H * .05, fill=(18, 18, 20)); d.text((t * (j + .5), H * (.80 + (.03 if j == 2 else 0))), c, (228, 190, 70), _font(H * .84, 850), anchor="ms")
    return im


def tape_print(w, h, k):
    """Print of the store's packing tape."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); W, H = im.size; n = max(1, round(w / (h * 4.4))); d = ImageDraw.Draw(im)
    for j in range(n): f = _font(H * .46, 850); x = W * (j + .5) / n; d.text((x, H * .70), "VALUE CENTER", (243, 238, 226, 205), f, anchor="ms")
    return im


def your_order(w, h, k):
    im = Image.new("RGBA", (int(w * k), int(h * k)), PAPER + (255,)); d = ImageDraw.Draw(im); W, H = im.size; d.rectangle([0, 0, W, H * .10], fill=GREEN + (255,)); d.rectangle([0, H * .90, W, H], fill=GREEN + (255,))
    for x in (.25, .75):
        t = Image.new("RGBA", (int(H * .76), int(W * .44)), (0, 0, 0, 0)); q = ImageDraw.Draw(t); A, B = t.size; _fit(q, (A * .5, B * .46), "THANK YOU", GREEN, B * .46, 900, A * .96, "ms"); _fit(q, (A * .5, B * .80), "FOR YOUR ORDER", INKK, B * .27, 800, A * .96, "ms"); t = t.rotate(90, expand=True); im.alpha_composite(t, (int(W * x - t.width / 2), int(H * .5 - t.height / 2)))
    return im


def no_junk(w, h, k):
    """The sticker every mailbox gets sooner or later."""
    im, d = _canvas(w, h, k, PAPER, 1.0); W, H = im.size; d.rounded_rectangle([W * .03, H * .05, W * .97, H * .95], H * .08, outline=GREEN, width=max(1, int(H * .035))); _fit(d, (W * .5, H * .47), "NO JUNK MAIL", GREEN, H * .27, 900, W * .84, "ms"); _fit(d, (W * .5, H * .76), "THIS IS NOT JUNK", INKK, H * .16, 750, W * .84, "ms"); return im


def inspected(w, h, k):
    """Round ink stamp on the board."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; c = (20, 32, 96, 235); r = min(W, H) * .47
    for q, t in ((r, .030), (r * .80, .016)): d.ellipse([W / 2 - q, H / 2 - q, W / 2 + q, H / 2 + q], outline=c, width=max(1, int(H * t)))
    _fit(d, (W * .5, H * .47), "INSPECTED", c, H * .15, 900, W * .70, "ms"); _fit(d, (W * .5, H * .63), "BY NO. 7", c, H * .13, 800, W * .60, "ms"); return im


def dont_drop(w, h, k):
    """Strip from a label maker: red tape, white raised letters."""
    im, d = _canvas(w, h, k, (150, 18, 14), .5); W, H = im.size; f = _font(H * .43, 800); t = "DO NOT DROP"; x = W * .06; step = (W * .88) / len(t)
    for j, c in enumerate(t): d.text((x + step * (j + .5), H * (.655 + .02 * math.sin(j * 2.1))), c, (240, 236, 226), f, anchor="ms")
    return im


def volts(w, h, k):
    """Label of the drill battery."""
    im, d = _canvas(w, h, k, (196, 198, 200), .8); W, H = im.size; d.rectangle([0, 0, W * .40, H], fill=GREEN); _fit(d, (W * .20, H * .76), "18V", CREAM, H * .84, 900, W * .33, "ms"); _fit(d, (W * .44, H * .50), "LITHIUM", INKK, H * .44, 850, W * .52); _fit(d, (W * .44, H * .86), "charge before opening", (70, 70, 72), H * .26, 650, W * .52); return im


def radio_window(w, h, k):
    """Amber display of the walkie-talkie: channel, signal bars, battery."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (255, 158, 40, 255)); d = ImageDraw.Draw(im); W, H = im.size; ink = (46, 20, 2); d.text((W * .07, H * .82), "CH", ink, _font(H * .34, 800), anchor="ls"); d.text((W * .36, H * .84), "9", ink, _font(H * .82, 850), anchor="ls")
    for j in range(4): d.rectangle([W * (.70 + .068 * j), H * (.84 - .16 * (j + 1)), W * (.742 + .068 * j), H * .84], fill=ink)
    d.rectangle([W * .07, H * .15, W * .27, H * .36], outline=ink, width=max(1, int(H * .035))); d.rectangle([W * .09, H * .20, W * .20, H * .31], fill=ink); return im


LABELS.update(clear_tag=clear_tag, as_is=as_is, back_door=back_door, tube_tag=tube_tag, must_go=must_go, one_time=one_time, ship_label=ship_label, end_first=end_first, end_first_r=end_first_r, care=care, house_no=house_no, tape_print=tape_print, your_order=your_order, no_junk=no_junk, inspected=inspected, dont_drop=dont_drop, volts=volts, radio_window=radio_window)


# ---------------------------------------------------------------------- engraving in relief: the ground is cut away and dark with old oil, the drawing stands bright
class Relief:
    """A picture whose alpha is the cut: 255 = ground taken away, 0 = metal left standing, values between = fine shading lines. Millimetres, y runs down. Nothing is cut outside `region`."""
    def __init__(s, w, h, k, region): s.k = min(k * 2, 40.0); s.size = (int(w * k), int(h * k)); S = (int(w * s.k), int(h * s.k)); s.reg = Image.new("L", S, 0); region(ImageDraw.Draw(s.reg), s.k); s.im = s.reg.copy(); s.d = ImageDraw.Draw(s.im)
    def area(s, pts, v=0): s.d.polygon([(x * s.k, y * s.k) for x, y in pts], fill=v)
    def dot(s, x, y, r, v=0, r2=None): r2 = r if r2 is None else r2; s.d.ellipse([(x - r) * s.k, (y - r2) * s.k, (x + r) * s.k, (y + r2) * s.k], fill=v)
    def out(s): a = ImageChops.darker(s.im, s.reg).resize(s.size, Image.LANCZOS); o = Image.new("RGBA", s.size, (0, 0, 0, 255)); o.putalpha(a); return o

    def line(s, pts, w0, w1=None, v=0):
        P = np.array(pts, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); n = max(2, int(L[-1] / .10)); t = np.linspace(0, L[-1], n)
        for x, y, w in zip(np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1]), np.linspace(w0, w0 if w1 is None else w1, n)): s.dot(x, y, w / 2, v)

    def star(s, x, y, r, v=0): s.area([(x + r * (1 if j % 2 == 0 else .42) * math.sin(math.pi * j / 5), y - r * (1 if j % 2 == 0 else .42) * math.cos(math.pi * j / 5)) for j in range(10)], v)

    @staticmethod
    def soft(pts, n=5):
        """Closed curve through the points."""
        P = np.array(pts, float); m = len(P); o = []
        for i in range(m): a, b, c, d = (P[(i + j) % m] for j in (-1, 0, 1, 2)); o += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(n) / n]
        return [tuple(q) for q in o]

    def leaf(s, x, y, nx, ny, tx, ty, L, gap=.17):
        """One fat curled leaf: grows away from the stem along n, its tip bends forward along t."""
        q = lambda a, b: (x + (nx * a + tx * b) * L, y + (ny * a + ty * b) * L); o = s.soft([q(-.12, -.46), q(.30, -.56), q(.74, -.30), q(.98, .22), q(.92, .74), q(.72, .98), q(.62, .62), q(.34, .40), q(-.12, .40)]); s.line(o + o[:1], gap * 2, None, 255); s.area(o)
        for u, v in ((.10, 150), (-.20, 150)): s.line([q(.10, u - .02), q(.46, u + .06), q(.74, u + .34)], .20, .08, 205)

    def scroll(s, cx, cy, R, a0, turn=1, turns=1.45, w=1.0, leaves=8, tail=None, inner=5):
        """A tendril that rolls up from its rim (angle a0, degrees) to a flower in the middle; leaves on its back, small ones inside. tail = where the stem comes from."""
        a0 = math.radians(a0); at = lambda t: (R * (.20 + .80 * (1 - t)), a0 + turn * 2 * math.pi * turns * t); P = lambda t: (cx + at(t)[0] * math.cos(at(t)[1]), cy + at(t)[0] * math.sin(at(t)[1]))
        def axes(t): (x, y), (x2, y2) = P(t), P(t + .01); n = math.hypot(x2 - x, y2 - y); m = math.hypot(x - cx, y - cy); return x, y, (x - cx) / m, (y - cy) / m, (x2 - x) / n, (y2 - y) / n
        for j in reversed(range(leaves)): t = .56 * j / leaves; s.leaf(*axes(t), R * (.60 - .34 * j / leaves))
        for j in reversed(range(inner)): t = .05 + .40 * j / inner; x, y, nx, ny, tx, ty = axes(t); s.leaf(x, y, -nx, -ny, tx, ty, R * (.34 - .12 * j / inner))
        stem = [P(j / 60) for j in range(61)]
        if tail: x, y, _, _, tx, ty = axes(0); d = math.hypot(x - tail[0], y - tail[1]) * .6; c = (x - tx * d, y - ty * d); stem = [((1 - u) ** 2 * tail[0] + 2 * u * (1 - u) * c[0] + u * u * x, (1 - u) ** 2 * tail[1] + 2 * u * (1 - u) * c[1] + u * u * y) for u in np.arange(12) / 12] + stem
        s.line(stem, w + .36, w * .6 + .30, 255); s.line(stem, w, w * .55); s.dot(cx, cy, R * .27, 255)
        for j in range(5): a = 2 * math.pi * j / 5 + a0; s.dot(cx + math.cos(a) * R * .145, cy + math.sin(a) * R * .145, R * .085)
        s.dot(cx, cy, R * .055)

    def bag(s, x, y, w, tilt=0, wings=None):
        """A shopping bag, (x, y) = middle of its bottom, w = width. With wings (degrees they are raised) it flies."""
        c, n = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); q = lambda a, b: (x + (a * c + b * n) * w, y + (a * n - b * c) * w)
        if wings is not None:
            s.dot(*q(0, .66), 1.42 * w, 255, 1.0 * w)
            for sg in (-1, 1):
                for j in range(5): a = math.radians(2 + 18 * j + wings); L = 1.16 - .12 * j; u, v = math.cos(a) * sg, math.sin(a); bx, by = .42 * sg, 1.00 - .15 * j; o = s.soft([q(bx, by), q(bx + u * L * .5 - v * .13 * sg, by + v * L * .5 + abs(u) * .13), q(bx + u * L, by + v * L), q(bx + u * L * .55 + v * .09 * sg, by + v * L * .55 - abs(u) * .10)]); s.line(o + o[:1], .20, None, 255); s.area(o)
        s.line([q(-.46, 0), q(.46, 0), q(.53, 1.12), q(-.53, 1.12), q(-.46, 0)], .5, None, 255); s.area([q(-.46, 0), q(.46, 0), q(.53, 1.12), q(-.53, 1.12)]); s.line([q(.27, .03), q(.31, 1.09)], .05 * w, None, 215); s.line([q(-.49, .97), q(.50, .97)], .035 * w, None, 190); s.line([q(.24 * math.cos(a), 1.12 + .42 * math.sin(a)) for a in np.linspace(0, math.pi, 14)], .095 * w); s.star(*q(-.10, .50), .25 * w, 225)


def _round_box(w, h, m, r): return lambda d, k: d.rounded_rectangle([m * k, m * k, (w - m) * k, (h - m) * k], r * k, fill=255)


def hunt(w, h, k):
    """Other hunting guns show ducks that rise from the reeds at dawn. This one shows shopping bags."""
    R = Relief(w, h, k, _round_box(w, h, .8, 2.6)); cx, cy, rx, ry = w / 2, h / 2, w * .392, h * .350
    for sx in (-1, 1):
        for sy in (-1, 1): R.scroll(cx + sx * w * .378, cy + sy * h * .378, w * .092, math.degrees(math.atan2(-sy, -sx)) - 70 * sx * sy, sx * sy, 1.35, .8, 8, None, 3)
    for sy in (-1, 1): R.star(cx, cy + sy * h * .440, w * .030); [R.dot(cx + sg * w * x, cy + sy * h * .444, w * r) for sg in (-1, 1) for x, r in ((.062, .010), (.098, .0075), (.130, .0055))]
    for sx in (-1, 1): [R.dot(cx + sx * w * .452, cy + y * h, w * r) for y, r in ((0, .012), (-.045, .009), (.045, .009), (-.085, .0065), (.085, .0065))]
    R.dot(cx, cy, rx + 1.8, 255, ry + 1.8); R.dot(cx, cy, rx + 1.3, 0, ry + 1.3); R.dot(cx, cy, rx + .1, 255, ry + .1); hy = cy + ry * .42; inside = lambda x, y, m=.9: ((x - cx) / (rx - m)) ** 2 + ((y - cy) / (ry - m)) ** 2 < 1
    for j in range(13):
        a = math.radians(-173 + 166 * j / 12); L = 4.8
        while inside(cx + math.cos(a) * (L + .2), hy + math.sin(a) * (L + .2)): L += .2
        R.line([(cx + math.cos(a) * 4.8, hy + math.sin(a) * 4.8), (cx + math.cos(a) * L, hy + math.sin(a) * L)], .26, .62)
    R.d.pieslice([(cx - 3.8) * R.k, (hy - 3.8) * R.k, (cx + 3.8) * R.k, (hy + 3.8) * R.k], 180, 360, fill=0)
    for j in range(5):
        y = hy + .7 + 1.35 * j; L = rx
        while L > 1 and not inside(cx + L, y): L -= .2
        if L > 2: R.line([(cx - L * (.98 - .12 * (j % 2)), y), (cx + L * (.88 + .10 * (j % 2)), y)], .52)
    for sg in (-1, 1):                                                       # reeds on both banks, one cat-tail each
        for x, top, b, w0 in ((.90, .02, .9, .7), (.80, -.30, 1.7, .8), (.72, -.02, 2.6, .8), (.64, .16, 3.2, .7)):
            x0, y0, y1 = cx + sg * rx * x, hy + .9, cy + ry * top; pts = [(x0 - sg * b * u * u, y0 + (y1 - y0) * u) for u in np.linspace(0, 1, 9)]; R.line(pts, w0 + .4, .5, 255); R.line(pts, w0, .16)
        x0, y1 = cx + sg * rx * .69, cy - ry * .12; R.line([(x0, hy + .9), (x0 - sg * .5, y1)], .34); R.line([(x0 - sg * .4, y1 + 1.2), (x0 - sg * .6, y1 - 1.6)], 1.5, None, 255); R.line([(x0 - sg * .4, y1 + 1.0), (x0 - sg * .6, y1 - 1.4)], 1.05)
    for x, y, z, t, u in ((-2.6, 2.6, 5.8, -9, 20), (7.4, -4.0, 4.0, 8, 28), (-6.6, -7.2, 3.1, -4, 14)): R.bag(cx + x, cy + y, z, t, u)
    return R.out()


def scrolls(w, h, k):
    """Two tendrils that roll against each other, for the bar in front of the scene."""
    R = Relief(w, h, k, _round_box(w, h, .7, 2.2)); R.scroll(w * .745, h * .53, h * .255, 150, 1, 1.45, 1.0, 9, (w * .50, h * .92)); R.scroll(w * .285, h * .49, h * .285, -30, 1, 1.5, 1.15, 10, (w * .53, h * .06)); return R.out()


def plate_l(w, h, k):
    """Side plate: one bag on show, tendrils round it that run out to the tip."""
    q = lambda y, z: (w / 2 + 30 - y, h / 2 + 44 - z); edge = Relief.soft([q(*p) for p in ((55, 27.4), (55.2, 45), (55, 62.8), (46, 60.6), (39.5, 57.8), (29, 51.6), (19.4, 44.8), (9.5, 37.2), (5.4, 33.4), (8.6, 30.4), (13.8, 27.6), (23, 25.8), (34, 25.0), (45, 26.2))]); R = Relief(w, h, k, lambda d, z: d.polygon([(a * z, b * z) for a, b in edge], fill=255))
    R.scroll(*q(11.2, 32.8), 3.0, 200, 1, 1.35, .7, 7, None, 3); R.scroll(*q(49.6, 55.6), 4.0, 200, 1, 1.4, .8, 8, None, 3); R.scroll(*q(50.8, 32.0), 3.4, 160, -1, 1.35, .75, 8, None, 3); R.scroll(*q(23.4, 37.6), 6.2, 215, 1, 1.5, 1.1, 10, None, 5); R.scroll(*q(30.8, 29.2), 2.4, 40, -1, 1.3, .6, 6, None, 0); R.scroll(*q(36.6, 53.4), 2.3, 120, -1, 1.3, .6, 6, None, 0); R.bag(*q(41.2, 34.4), 9.8); return R.out()


def plate_r(w, h, k): return plate_l(w, h, k).transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def two_for_one(w, h, k):
    """The sale sticker it came with, put on crooked and never taken off."""
    im, d = _canvas(w, h, k, ORANGE, 2.0); W, H = im.size; _fit(d, (W * .5, H * .18), "TODAY ONLY", CREAM, H * .115, 800, W * .70, "ms"); _fit(d, (W * .5, H * .58), "2 FOR 1", CREAM, H * .46, 900, W * .90, "ms"); d.rectangle([0, H * .68, W, H * .92], fill=CREAM); _fit(d, (W * .5, H * .865), "BUY ONE. GET ONE.", INKK, H * .17, 800, W * .88, "ms"); return im


def occupancy(w, h, k):
    """White print round the hub at the back of the drum: how many may be inside at the same time."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); W, H = im.size; px, r = H * .082, H * .400; f = _font(px, 850); text = "MAXIMUM OCCUPANCY"; L = [f.getlength(c) * 1.07 for c in text]; a = -sum(L) / 2 / r
    for c, l in zip(text, L):
        b = a + l / 2 / r; a += l / r; t = Image.new("RGBA", (int(px * 2), int(px * 2)), (0, 0, 0, 0)); ImageDraw.Draw(t).text((px, px * 1.36), c, CREAM + (255,), f, anchor="ms"); t = t.rotate(-math.degrees(b), Image.BICUBIC); im.alpha_composite(t, (int(W / 2 + r * math.sin(b) - px), int(H / 2 - r * math.cos(b) - px)))
    ImageDraw.Draw(im).text((W * .5, H * .925), "16", CREAM + (255,), _font(H * .36, 900), anchor="ms"); return im


def auto_door(w, h, k):
    """The round sticker of every sliding door. On this one it is meant."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (240, 188, 26, 255)); d = ImageDraw.Draw(im); W, H = im.size; _fit(d, (W * .5, H * .315), "CAUTION", INKK, H * .155, 900, W * .64, "ms"); d.rectangle([0, H * .385, W, H * .625], fill=INKK); _fit(d, (W * .5, H * .565), "AUTOMATIC", (240, 188, 26), H * .165, 900, W * .86, "ms")
    for sg in (-1, 1): x = W * .5 + sg * W * .055; d.rectangle(sorted([x, x + sg * W * .035]) and [min(x, x + sg * W * .035), H * .68, max(x, x + sg * W * .035), H * .89], fill=INKK); a = x + sg * W * .075; d.polygon([(a, H * .755), (a + sg * W * .08, H * .755), (a + sg * W * .08, H * .71), (a + sg * W * .17, H * .785), (a + sg * W * .08, H * .86), (a + sg * W * .08, H * .815), (a, H * .815)], fill=INKK)
    m = Image.new("L", im.size, 0); q = ImageDraw.Draw(m); q.ellipse([0, 0, W - 1, H - 1], fill=255); d.ellipse([W * .012, H * .012, W * .988, H * .988], outline=INKK, width=max(1, int(H * .030))); im.putalpha(m); return im


def form_line(w, h, k):
    """Sign from the front of the store."""
    im, d = _canvas(w, h, k, GREEN, 1.0); W, H = im.size; d.rounded_rectangle([W * .015, H * .06, W * .985, H * .94], H * .10, outline=CREAM, width=max(1, int(H * .035))); _fit(d, (W * .5, H * .57), "PLEASE FORM A LINE", CREAM, H * .40, 900, W * .90, "ms"); _fit(d, (W * .5, H * .82), "Doors open at 5 AM. No pushing.", CREAM, H * .17, 650, W * .86, "ms"); return im




def _till(w, h, k, right):
    """Side of an old cash register: beaded rim, leaves in the corners, a shield with the name. On the right the tube is loaded through a gate, so there is less room."""
    q = (lambda y, z: (y - 40.5, 62.6 - z)) if right else (lambda y, z: (142.0 - y, 62.6 - z)); rim = lambda o: Relief.soft([q(*p) for p in ((40.5 + o, 21.5 + o), (40.5 + o, 33), (40.5 + o, 45 - .4 * o), (46, 50 - o * .9), (51, 55 - o * .9), (62 + .3 * o, 62.6 - o), (100, 62.6 - o), (142 - o, 62.6 - o), (142 - o, 42), (142 - o, 21.5 + o), (100, 21.5 + o), (70, 21.5 + o))], 4)
    corners = lambda o: [q(*p) for p in ((40.5 + o, 21.5 + o), (40.5 + o, 45 - .42 * o), (51 + .2 * o, 55 - .95 * o), (62 + .25 * o, 62.6 - o), (142 - o, 62.6 - o), (142 - o, 21.5 + o))]; R = Relief(w, h, k, lambda d, z: d.polygon([(a * z, b * z) for a, b in corners(1.1)], fill=255))
    for j in range(int(h / 1.0)): R.line([(0, 1.0 * j + .5), (w, 1.0 * j + .5)], .36, None, 120)                                          # ruled ground
    P = np.array(corners(2.5) + corners(2.5)[:1]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); n = int(L[-1] / 2.05); [R.dot(np.interp(L[-1] * j / n, L, P[:, 0]), np.interp(L[-1] * j / n, L, P[:, 1]), .74) for j in range(n)]; E = corners(4.1); R.line(E + E[:1], .62)
    keys = [(48.6, 42.4) if right else (49.4, 29.2), (133.2, 29.2), (133.2, 54.8), (62.4, 53.6)]
    if right:
        gate = [q(a, b) for a, b in Relief.soft([(62, 33.6), (64.8, 25.6), (80, 24.2), (95.2, 25.6), (98, 33.6), (95.2, 41.6), (80, 43.0), (64.8, 41.6)], 6)]; cx, cy, W, H = *q(97, 51.6), 45, 12.4
        for y, z, r, a, t in ((112.5, 32.6, 6.2, 150, 1), (124.6, 42.0, 3.4, 330, -1)): R.scroll(*q(y, z), r, a, t, 1.45, 1.0, 9, None, 4)
    else:
        gate = None; cx, cy, W, H = *q(95.0, 44.6), 60, 20.6
        for y, z, r, a, t in ((62.5, 30.0, 4.9, 30, 1), (122.6, 30.6, 4.9, 150, -1), (78.5, 28.4, 3.1, 200, -1), (106.5, 28.4, 3.1, -20, 1)): R.scroll(*q(y, z), r, a, t, 1.45, .95, 8, None, 3)
        [R.dot(*q(92.5 + s, 28.6), r) for s, r in ((0, 1.5), (-3.4, 1.0), (3.4, 1.0), (-6.2, .7), (6.2, .7))]; R.star(*q(92.5, 58.4), 2.3); [R.dot(q(92.5 + s, 58.0)[0], q(0, 58.0)[1], r) for s, r in ((-5, .8), (5, .8), (-8, .6), (8, .6), (-11, .5), (11, .5))]
    for y, z in keys: x, v = q(y, z); R.dot(x, v, 7.4, 255); R.dot(x, v, 6.7); [R.dot(x + 6.75 * math.cos(a), v + 6.75 * math.sin(a), .5, 255) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
    sh = lambda o: Relief.soft([(cx + sx * (W / 2 + o) * a, cy + (H / 2 + o) * b) for sx, a, b in ((-1, 1.0, 0), (-1, .97, -.62), (-1, .80, -.98), (-1, .4, -1.0), (1, .4, -1.0), (1, .80, -.98), (1, .97, -.62), (1, 1.0, 0), (1, .97, .62), (1, .80, .98), (1, .4, 1.0), (-1, .4, 1.0), (-1, .80, .98), (-1, .97, .62))], 5)
    R.area(sh(1.7), 255); R.area(sh(1.1)); R.area(sh(-.1), 255); serif = lambda px, w="Black": ImageFont.truetype(f"/usr/share/fonts/noto/NotoSerif-{w}.ttf", max(4, int(px))); f = serif(H * (.74 if not right else .82) * R.k); s = "OLD STOCK"; tw = R.d.textlength(s, f) / R.k
    if tw > W * .90: f = serif(H * (.74 if not right else .82) * R.k * W * .90 / tw)
    R.d.text((cx * R.k, (cy - (H * .10 if not right else 0)) * R.k), s, 0, f, anchor="mm")
    if not right: R.d.text((cx * R.k, (cy + H * .31) * R.k), "NO SALE IS FINAL", 0, serif(H * .205 * R.k), anchor="mm")
    if gate: R.area(gate, 0); R.line(gate + gate[:1], .5, None, 255)
    return R.out()


def till_l(w, h, k): return _till(w, h, k, False)
def till_r(w, h, k): return _till(w, h, k, True)


def old_tag(w, h, k):
    """Three price tags on top of each other, the oldest one yellow, every price crossed out but the last. Reads like the history of the shelf."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); W, H = im.size
    def tag(x, y, a, b, rot, bg, ink, lines, cross):
        t = Image.new("RGBA", (int(a * k), int(b * k)), (*bg, 255)); d = ImageDraw.Draw(t); w_, h_ = t.size
        for yy, s, px, wt in lines: _fit(d, (w_ * .5, h_ * yy), s, ink, h_ * px, wt, w_ * .88, "ms")
        if cross: d.line([(w_ * .10, h_ * .84), (w_ * .92, h_ * .52)], fill=(168, 30, 22), width=max(2, int(k * .75))); d.line([(w_ * .12, h_ * .55), (w_ * .90, h_ * .87)], fill=(168, 30, 22), width=max(2, int(k * .6)))
        t = t.rotate(rot, Image.BICUBIC, expand=True); im.alpha_composite(t, (int(x * k), int(y * k)))
    tag(1.2, 1.4, 24, 15, 5, (196, 166, 104), (70, 46, 22), ((.36, "HARDWARE DEPT", .20, 700), (.80, "$12.95", .42, 800)), True); tag(19.5, 2.6, 24, 15, -4, (222, 206, 160), (40, 58, 96), ((.36, "MARKED DOWN", .20, 800), (.80, "$9.95", .42, 850)), True)
    tag(8.0, 14.2, 30, 16, 2, (244, 236, 208), (30, 28, 24), ((.30, "OLD STOCK, AS FOUND", .19, 800), (.80, "$1,700", .50, 900)), False); return im


def _clear(w, h, k): im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), *im.size


def snow(w, h, k):
    """A row of snowflakes and firs, cut into the floor plate."""
    im, d, W, H = _clear(w, h, k); K = (255, 255, 255, 255); lw = max(1, int(H * .035))
    for j, x in enumerate((.115, .31, .5, .69, .885)):
        cx, cy = W * x, H * .5
        if j % 2 == 0:
            for q in range(6):
                a = q * math.pi / 3 + math.pi / 6; R = H * .37; d.line([(cx, cy), (cx + R * math.cos(a), cy + R * math.sin(a))], fill=K, width=lw)
                for u, l in ((.45, .24), (.72, .17)): [d.line([(cx + R * u * math.cos(a), cy + R * u * math.sin(a)), (cx + R * u * math.cos(a) + H * l * math.cos(a + sg), cy + R * u * math.sin(a) + H * l * math.sin(a + sg))], fill=K, width=lw) for sg in (-.95, .95)]
        else:
            for u, r in ((.10, .17), (.28, .25), (.47, .33)): d.polygon([(cx, H * (u - .02)), (cx + H * r, H * (u + .30)), (cx - H * r, H * (u + .30))], fill=K)
            d.rectangle([cx - H * .05, H * .76, cx + H * .05, H * .92], fill=K)
    return im


def after_season(w, h, k):
    """What is left in the bin in January."""
    im, d = _canvas(w, h, k, ORANGE, 2.0); W, H = im.size; _fit(d, (W * .5, H * .215), "AFTER CHRISTMAS SALE", CREAM, H * .13, 850, W * .88, "ms"); _fit(d, (W * .5, H * .64), "70% OFF", CREAM, H * .43, 900, W * .88, "ms"); d.rectangle([0, H * .71, W, H * .93], fill=CREAM); _fit(d, (W * .5, H * .865), "GOOD UNTIL NEXT DECEMBER", INKK, H * .115, 800, W * .88, "ms"); return im


def next_day(w, h, k):
    """Sign of the courier: the moon goes down, a dotted road, the sun comes up."""
    im, d, W, H = _clear(w, h, k); S, Y = (226, 230, 234, 255), (246, 178, 44, 255); r = H * .27; cy = H * .36; x0, x1 = W * .078, W * .915; ci = lambda x, y, q, c: d.ellipse([x - q, y - q, x + q, y + q], fill=c)
    m = Image.new("L", im.size, 0); q = ImageDraw.Draw(m); q.ellipse([x0 - r, cy - r, x0 + r, cy + r], fill=255); q.ellipse([x0 - r * .30, cy - r * 1.12, x0 + r * 1.55, cy + r * .72], fill=0); im.paste(Image.new("RGBA", im.size, S), (0, 0), m); ci(x1, cy, r * .60, Y)
    for j in range(12): a = j * math.pi / 6; u, v = math.cos(a), math.sin(a); t = r * .11; d.polygon([(x1 + u * r * .74 - v * t, cy + v * r * .74 + u * t), (x1 + u * r * .74 + v * t, cy + v * r * .74 - u * t), (x1 + u * r * 1.10, cy + v * r * 1.10)], fill=Y)
    f = _font(H * .60, 900); f = _font(H * .60 * min(1, W * .63 / f.getlength("NEXT DAY")), 900); t = Image.new("L", im.size, 0); ImageDraw.Draw(t).text((W * .5, H * .60), "NEXT DAY", 255, f, anchor="ms"); sl = .17; t = t.transform(t.size, Image.Transform.AFFINE, (1, sl, -sl * H * .38, 0, 1, 0), Image.Resampling.BICUBIC); im.paste(Image.new("RGBA", im.size, S), (0, 0), t)
    n = 19; [d.rounded_rectangle([W * (.05 + .90 * j / n), H * .715, W * (.05 + .90 * j / n) + W * .028, H * .755], H * .02, fill=S if j < n - 5 else Y) for j in range(n)]; _fit(d, (W * .5, H * .955), "ORDERED BY MIDNIGHT, THERE BY MORNING", S, H * .145, 750, W * .90, "ms"); return im


def missed(w, h, k):
    """The card in your letter box."""
    im, d = _canvas(w, h, k, (240, 236, 222), 1.0); W, H = im.size; B = (22, 38, 92); d.rounded_rectangle([0, 0, W - 1, H * .44], 1.0 * k, fill=B); d.rectangle([0, H * .30, W, H * .44], fill=B); _fit(d, (W * .5, H * .205), "SORRY,", (240, 236, 222), H * .165, 850, W * .84, "ms"); _fit(d, (W * .5, H * .385), "WE MISSED YOU", (240, 236, 222), H * .165, 850, W * .88, "ms")
    for j, (s, on) in enumerate((("left with a neighbor", 0), ("trying again at once", 1))):
        y = H * (.585 + .22 * j); a = H * .125; d.rectangle([W * .07, y - a * .5, W * .07 + a, y + a * .5], outline=INKK, width=max(1, int(k * .28))); _fit(d, (W * .19, y + H * .045), s, INKK, H * .135, 650, W * .74, "ls")
        if on: d.line([(W * .058, y - a * .15), (W * .095, y + a * .42), (W * .165, y - a * 1.0)], fill=(196, 30, 26), width=max(2, int(k * .75)), joint="curve")
    return im


def sealed(w, h, k):
    """Red rubber stamp on the envelope."""
    im, d, W, H = _clear(w, h, k); K = (176, 26, 22, 255); d.rounded_rectangle([W * .02, H * .05, W * .98, H * .95], 1.6 * k, outline=K, width=max(1, int(k * .9))); _fit(d, (W * .5, H * .52), "FRAGILE", K, H * .42, 900, W * .84, "ms"); _fit(d, (W * .5, H * .80), "(the other person)", K, H * .19, 700, W * .84, "ms")
    a = np.asarray(im).copy(); rng = np.random.default_rng(5); q = np.asarray(Image.fromarray((rng.random((max(2, int(h * 1.6)), max(2, int(w * 1.6)))) * 255).astype(np.uint8)).resize(im.size, Image.Resampling.BICUBIC), float) / 255; a[..., 3] = (a[..., 3] * np.clip((q - .08) * 3.8, 0, 1)).astype(np.uint8); return Image.fromarray(a, "RGBA")


def my_driving(w, h, k):
    im, d = _canvas(w, h, k, (246, 178, 44), 1.4); W, H = im.size; d.rounded_rectangle([W * .012, H * .05, W * .988, H * .95], 1.0 * k, outline=INKK, width=max(1, int(k * .42))); _fit(d, (W * .5, H * .52), "HOW IS MY DRIVING?", INKK, H * .42, 900, W * .90, "ms"); _fit(d, (W * .5, H * .835), "Tell somebody else.", INKK, H * .23, 700, W * .90, "ms"); return im


def ship_to(w, h, k):
    """Shipping label on the magazine."""
    im, d = _canvas(w, h, k, (240, 240, 234), 1.2); W, H = im.size; lw = max(1, int(k * .32)); d.rectangle([W * .02, H * .03, W * .98, H * .97], outline=INKK, width=lw); [d.line([W * .02, H * v, W * .98, H * v], fill=INKK, width=lw) for v in (.25, .60)]; d.line([W * .66, H * .25, W * .66, H * .60], fill=INKK, width=lw); d.rectangle([W * .02, H * .03, W * .25, H * .25], fill=INKK); _fit(d, (W * .135, H * .215), "1", (240, 240, 234), H * .20, 900, W * .2, "ms")
    _fit(d, (W * .29, H * .135), "NEXT DAY EXPRESS", INKK, H * .095, 850, W * .66, "ls"); _fit(d, (W * .29, H * .215), "signature not needed", INKK, H * .065, 600, W * .66, "ls"); _fit(d, (W * .045, H * .325), "TO", (90, 90, 92), H * .055, 700, W * .2, "ls"); _fit(d, (W * .045, H * .43), "WHOM IT MAY", INKK, H * .105, 850, W * .59, "ls"); _fit(d, (W * .045, H * .545), "CONCERN", INKK, H * .105, 850, W * .59, "ls"); _fit(d, (W * .82, H * .325), "CONTENTS", (90, 90, 92), H * .055, 700, W * .28, "ms"); _fit(d, (W * .82, H * .50), "10", INKK, H * .18, 900, W * .28, "ms"); _fit(d, (W * .82, H * .57), "pieces", INKK, H * .062, 650, W * .28, "ms")
    x = W * .06; rng = np.random.default_rng(12)
    while x < W * .93: b = float(rng.choice([1, 1, 2, 3])) * W * .0072; d.rectangle([x, H * .645, min(x + b, W * .94), H * .845], fill=INKK); x += b + float(rng.choice([1, 1, 2])) * W * .0072
    _fit(d, (W * .5, H * .93), "VC 24 7 365 1226", INKK, H * .070, 650, W * .84, "ms"); return im


def final_sale(w, h, k):
    """Banner of a store that closes, painted on the beam through a stencil."""
    im, d, W, H = _clear(w, h, k); K = INKK + (255,); f = _fit(d, (W * .5, H * .775), "FINAL SALE", K, H * .92, 900, W * .80, "ms"); n = f.getlength("FINAL SALE") / 2; st = H * .165
    for s in (-1, 1):
        a, b = sorted((W * .5 + s * (n + H * .16), W * .5 + s * W * .5)); m = Image.new("L", (W * 3, H * 3), 0); q = ImageDraw.Draw(m); [q.polygon([(x * 3, y * 3) for x, y in ((a + st * 2 * j - H, H * .775), (a + st * (2 * j + 1) - H, H * .775), (a + st * (2 * j + 1) - H + H * .60, H * .115), (a + st * 2 * j - H + H * .60, H * .115))], fill=255) for j in range(int((b - a + 2 * H) / st / 2) + 2)]; m = m.resize((W, H), Image.LANCZOS)
        c = Image.new("L", im.size, 0); ImageDraw.Draw(c).rectangle([a, H * .115, b, H * .775], fill=255); im.paste(K, (0, 0), ImageChops.multiply(m, c))
    if h > 36: _fit(d, (W * .5, H * .945), "STORE CLOSING FOR GOOD.  EVERYTHING MUST GO.  THIS ONE GOES LAST.", K, H * .095, 800, W * .98, "ms")
    return im


def range_card(w, h, k):
    """Where to hold on which distance: typed on a card, corrected by hand, taped to the frame."""
    im, d = _canvas(w, h, k, (232, 226, 206), 1.2); W, H = im.size; d.rectangle([0, 0, W, H * .17], fill=INKK); _fit(d, (W * .5, H * .125), "WHERE TO AIM", (232, 226, 206), H * .105, 900, W * .9, "ms")
    for j, (a, b) in enumerate((("AISLE 1 TO 4", "MIDDLE"), ("AISLE 5 TO 9", "MIDDLE"), ("PARKING LOT", "1 DOT UP"), ("BUS STOP", "2 DOTS UP"), ("OTHER STORE", "4 DOTS UP"))):
        y = H * (.295 + .125 * j); _fit(d, (W * .06, y), a, INKK, H * .076, 760, W * .48, "ls"); _fit(d, (W * .94, y), b, INKK, H * .076, 600, W * .40, "rs"); d.line([(W * .05, y + H * .032), (W * .95, y + H * .032)], fill=(150, 146, 134), width=max(1, int(k * .16)))
    _fit(d, (W * .5, H * .945), "HELICOPTER: BOTH DOORS", (160, 24, 18), H * .078, 850, W * .90, "ms"); return im


def no_mercy(w, h, k): im, d, W, H = _clear(w, h, k); _fit(d, (W * .5, H * .86), "NO RETURNS.  NO EXCHANGES.  NO MERCY.", INKK + (255,), H * .80, 850, W * .98, "ms"); return im


def only4(w, h, k):
    """Sticker of a shelf that is nearly empty."""
    im, d = _canvas(w, h, k, (196, 22, 16), 2.2); W, H = im.size; _fit(d, (W * .5, H * .265), "HURRY! ONLY", CREAM, H * .16, 850, W * .86, "ms"); d.rectangle([0, H * .33, W, H * .77], fill=CREAM); _fit(d, (W * .5, H * .70), "4 LEFT", (196, 22, 16), H * .42, 900, W * .88, "ms"); _fit(d, (W * .5, H * .925), "IN THIS MAGAZINE", CREAM, H * .115, 800, W * .86, "ms"); return im


def lot_no(w, h, k):
    """Tag of the auction house."""
    im, d = _canvas(w, h, k, (236, 230, 212), 1.6); W, H = im.size; d.rounded_rectangle([W * .03, H * .04, W * .97, H * .96], H * .05, outline=INKK, width=max(1, int(k * .5))); _fit(d, (W * .5, H * .20), "VALUE CENTER AUCTIONS", INKK, H * .095, 800, W * .84, "ms"); _fit(d, (W * .5, H * .57), "LOT 404", INKK, H * .36, 900, W * .86, "ms"); _fit(d, (W * .5, H * .715), "one rifle, heavy, slightly used", INKK, H * .095, 600, W * .86, "ms")
    x = W * .14
    for j in range(46): b = (1, 2, 1, 3, 1, 1, 2, 1, 1, 2, 3, 1)[j % 12] * W * .0082; (d.rectangle([x, H * .775, x + b, H * .905], fill=INKK) if j % 2 == 0 else None); x += b
    return im


def sold(w, h, k):
    """Rubber stamp of the auctioneer in red ink, not quite even."""
    im, d, W, H = _clear(w, h, k); R = (150, 14, 10, 235); d.rounded_rectangle([W * .02, H * .06, W * .98, H * .94], H * .12, outline=R, width=max(2, int(H * .075))); f = _fit(d, (W * .5, H * .775), "S O L D", R, H * .76, 900, W * .82, "ms"); a = np.asarray(im).astype(np.float32); rng = np.random.default_rng(4); n = Image.fromarray((rng.random((max(2, H // 6), max(2, W // 6))) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC); a[..., 3] *= np.clip(np.asarray(n) / 255.0 * 1.7 + .12, 0, 1); return Image.fromarray(a.astype(np.uint8))


def unexpected(w, h, k):
    """What every self-checkout says sooner or later, on its own little screen."""
    im, d = _canvas(w, h, k, (18, 20, 24), 2.4); W, H = im.size; d.rounded_rectangle([W * .035, H * .07, W * .965, H * .93], H * .05, fill=(206, 216, 224)); d.rectangle([W * .035, H * .10, W * .965, H * .255], fill=(20, 96, 60)); _fit(d, (W * .075, H * .222), "VALUE CENTER", (240, 240, 232), H * .100, 800, W * .5, "ls"); _fit(d, (W * .925, H * .222), "REGISTER 9", (240, 240, 232), H * .085, 600, W * .3, "rs")
    d.polygon([(W * .125, H * .315), (W * .195, H * .600), (W * .055, H * .600)], fill=(206, 40, 24)); _fit(d, (W * .125, H * .575), "!", (250, 246, 236), H * .20, 900, W * .1, "ms"); _fit(d, (W * .23, H * .455), "UNEXPECTED ITEM", (22, 24, 28), H * .165, 900, W * .70, "ls"); _fit(d, (W * .23, H * .600), "IN THE BAGGING AREA", (22, 24, 28), H * .118, 800, W * .70, "ls")
    for a, b, c, s in ((.075, .485, (150, 154, 160), "CALL SOMEBODY"), (.515, .925, (24, 142, 70), "SKIP BAGGING")): d.rounded_rectangle([W * a, H * .675, W * b, H * .865], H * .035, fill=c); _fit(d, (W * (a + b) / 2, H * .808), s, (248, 248, 242), H * .092, 850, W * (b - a) * .9, "ms")
    return im


def scan_label(w, h, k):
    im, d = _canvas(w, h, k, (238, 238, 230), 1.6); W, H = im.size; x = W * .08; rng = np.random.default_rng(9)
    while x < W * .90: b = float(rng.choice([1, 1, 2, 3])) * W * .0088; d.rectangle([x, H * .09, min(x + b, W * .92), H * .60], fill=INKK); x += b + float(rng.choice([1, 1, 2])) * W * .0088
    _fit(d, (W * .5, H * .735), "0 45100 00900 4", INKK, H * .115, 600, W * .84, "ms"); d.rectangle([0, H * .79, W, H], fill=(20, 96, 60)); _fit(d, (W * .5, H * .945), "SCAN YOURSELF. PAY LATER.", (240, 240, 232), H * .125, 850, W * .90, "ms"); return im


def receipt(w, h, k):
    """Thermal paper: what he took and what it cost."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (236, 234, 224, 255)); d = ImageDraw.Draw(im); W, H = im.size; ink = (62, 60, 70); _fit(d, (W * .5, H * .085), "VALUE CENTER", ink, H * .060, 900, W * .9, "ms"); y = H * .145
    for a, b in (("9 MM  x14", "4.90"), ("SILENCE", "FREE"), ("BAG", "0.10"), ("BAG", "0.10"), ("ALARM", "-0.10")): _fit(d, (W * .07, y), a, ink, H * .042, 600, W * .55, "ls"); _fit(d, (W * .93, y), b, ink, H * .042, 600, W * .35, "rs"); y += H * .052
    d.line([(W * .07, y - H * .02), (W * .93, y - H * .02)], fill=ink, width=max(1, int(H * .006))); y += H * .035; _fit(d, (W * .07, y), "TOTAL", ink, H * .062, 900, W * .5, "ls"); _fit(d, (W * .93, y), "5.00", ink, H * .062, 900, W * .4, "rs"); y += H * .08; _fit(d, (W * .5, y), "THANK YOU", ink, H * .062, 900, W * .9, "ms"); _fit(d, (W * .5, y + H * .055), "NOBODY HEARD A THING", ink, H * .040, 700, W * .9, "ms"); x = W * .10
    for j in range(38): b = (1, 2, 1, 1, 3, 1, 2, 1, 1)[j % 9] * W * .0145; (d.rectangle([x, y + H * .10, min(x + b, W * .9), y + H * .22], fill=ink) if j % 2 == 0 and x < W * .9 else None); x += b
    return im


LABELS.update(sealed=sealed, next_day=next_day, missed=missed, my_driving=my_driving, ship_to=ship_to, snow=snow, after_season=after_season, unexpected=unexpected, scan_label=scan_label, receipt=receipt, final_sale=final_sale, range_card=range_card, no_mercy=no_mercy, only4=only4, lot_no=lot_no, sold=sold, till_l=till_l, till_r=till_r, old_tag=old_tag, hunt=hunt, scrolls=scrolls, plate_l=plate_l, plate_r=plate_r, two_for_one=two_for_one, occupancy=occupancy, auto_door=auto_door, form_line=form_line)


# ---------------------------------------------------------------------- painter
class CPainter(BPainter):
    SOFT = True                                                           # greasy hands make rough things shinier and shiny things duller, without an edge in between (it looked like a stain on polished wood)

    def __init__(s, name, work, cpu=False):
        super().__init__(name, work, cpu); s.dot = lambda a: torch.tensor(np.array(a, float), dtype=torch.float32, device=s.dev)

    def pickt(s, m):
        o = s.only(m); return torch.nonzero(o)[:, 0] if o is not None else torch.arange(s.N, device=s.dev)

    def ring(s, m, i):
        """Around an axis: angle, distance along it, distance from it."""
        ax = s.dot(m.get("axis", (0, 1, 0))); ax = ax / ax.norm(); u = torch.linalg.cross(ax, s.dot((1, 0, 0) if abs(float(ax[0])) < .8 else (0, 0, 1))); u = u / u.norm(); v = torch.linalg.cross(ax, u); q = s.pos[i] - s.dot(m["at"]); t = q @ ax; return torch.atan2(q @ v, q @ u), t, torch.hypot(q @ u, q @ v)

    def hot(s, i, x, k):
        """Oxide colors of steel by how hot it got: x from 0 (cold) to 1. k = strength."""
        c = s.dot([(1.0, 1.0, 1.0), (1.10, .86, .52), (.92, .56, .34), (.62, .36, .56), (.34, .42, .86), (.52, .64, .80), (.42, .40, .38)]); y = x.clamp(0, .999) * 6; j = y.long(); g = lerp(c[j], c[(j + 1).clamp(max=6)], (y - j)[:, None]); s.col[i] = lerp(s.col[i], s.col[i] * g, (k * s.metal[i])[:, None])

    def x_weld(s, m):
        i = s.pickt(m); a, t, r = s.ring(m, i); w = m["w"]; d = torch.hypot(t, r - m["r"]) if not m.get("flat") else t.abs(); near = d < w + m.get("heat", 6) * 1.6; i, a, t, d = i[near], a[near], t[near], d[near]; M = s.fields["med"][i].float(); F = s.fields["fine"][i].float()
        x = a * m["r"] / m.get("pitch", 2.7) + .32 * (t / w) ** 2 + (M - .5) * .5; fr = x - torch.floor(x); on = smooth(w, w * .72, d + (F - .5) * .5); bead = (fr * (1 - smooth(.86, 1.0, fr))) * .34; s.h[i] += on * (bead + .10); s.col[i] = lerp(s.col[i], s.dot((.24, .225, .21))[None] * (.62 + .5 * fr)[:, None], (on * .75)[:, None]); s.rough[i] = lerp(s.rough[i], .40 + .18 * (1 - fr), on); s.metal[i] = torch.maximum(s.metal[i], on * .95)
        s.hot(i, sat(1 - (d - w) / m.get("heat", 6)) * (.80 + .3 * (M - .5)), (1 - on) * .85); spat = smooth(.80, .88, fbm(s.pos[i], 1.6, 2, 91)) * (1 - on) * smooth(w * 2.6, w, d); s.h[i] += spat * .16; s.col[i] = lerp(s.col[i], s.dot((.10, .095, .09))[None], (spat * .6)[:, None])

    def x_heat(s, m):
        i = s.pickt(m); a, t, r = s.ring(m, i); t0, t1 = m["t"]; M, B = s.fields["med"][i].float(), s.fields["big"][i].float(); x = (t - t0) / (t1 - t0) + (B - .5) * .22 + (M - .5) * .08; k = m.get("amount", 1.0); s.hot(i, sat(x), torch.full_like(t, .9 * k)); so = smooth(.86, 1.15, x) * k; s.col[i] = lerp(s.col[i], s.dot((.016, .0155, .015))[None], (so * .80)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(t, .70), so * .8); s.metal[i] = s.metal[i] * (1 - .6 * so)

    def x_slots(s, m):
        i = s.pickt(m); a, t, r = s.ring(m, i); k = ((r - m["r"]).abs() < 1.5) & (t.abs() < m["w"] + .5); i, a, t = i[k], a[k], t[k]; x = a * m["r"] / m.get("pitch", 3.2) + t * .16; fr = (x - torch.floor(x) - .5).abs(); g = smooth(.27, .20, fr) * smooth(m["w"], m["w"] - .5, t.abs()); s.h[i] -= g * .42; s.col[i] = s.col[i] * (1 - .86 * g)[:, None]; s.rough[i] += .2 * g

    def x_rust(s, m):
        i = s.pickt(m); d = (s.pos[i] - s.dot(m["at"])).norm(dim=1) / m["r"]; k = sat((1 - smooth(.2, 1.0, d + (s.fields["med"][i].float() - .5) * .7)) * m.get("amount", 1.0)) * (.35 + .8 * s.fields["drip"][i].float()); k = sat(k); s.col[i] = lerp(s.col[i], s.dot((.125, .046, .016))[None] * (.6 + .8 * s.fields["fine"][i].float())[:, None], (k * .75)[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(d, .80), k * .8); s.metal[i] = s.metal[i] * (1 - .8 * k)

    def x_flute(s, m):
        i = s.pickt(m); ax = s.dot(m.get("axis", (0, 1, 0))); ax = ax / ax.norm(); n = (s.nrm[i] @ ax).abs(); i = i[n > .7]; a = s.pos[i] - s.dot(m["at"]); q = a - (a @ ax)[:, None] * ax; u = torch.where(q[:, 0].abs() > q[:, 2].abs(), q[:, 2], q[:, 0]); w = torch.where(q[:, 0].abs() > q[:, 2].abs(), q[:, 0], q[:, 2]).abs(); lay = torch.frac(w / 3.0) * 3.0 - 1.5
        wave = (lay - 1.0 * torch.sin(u * 2 * math.pi / m.get("pitch", 6.4))).abs(); hole = smooth(.42, .80, wave); s.col[i] = s.col[i] * (1 - .78 * hole)[:, None]; s.h[i] -= hole * .5

    def x_seam(s, m):
        i = s.pickt(m); a, b = s.dot(m["a"]), s.dot(m["b"]); L = float((b - a).norm()); u = (b - a) / L; w = m["w"]; q = s.pos[i] - a; t = q @ u; d = (q - t.clamp(0, L)[:, None] * u).norm(dim=1); near = d < w + m.get("heat", 5) * 1.6; i, t, d = i[near], t[near], d[near]
        if not len(i): print(f"[paint] weld seam at {m['a']} hits nothing"); return
        M, F = s.fields["med"][i].float(), s.fields["fine"][i].float(); x = t / m.get("pitch", 2.4) + .32 * (d / w) ** 2 + (M - .5) * .6; fr = x - torch.floor(x); on = smooth(w, w * .72, d + (F - .5) * .5); bead = (fr * (1 - smooth(.86, 1.0, fr))) * .34; s.h[i] += on * (bead + .10); s.col[i] = lerp(s.col[i], s.dot((.24, .225, .21))[None] * (.62 + .5 * fr)[:, None], (on * .75)[:, None]); s.rough[i] = lerp(s.rough[i], .40 + .18 * (1 - fr), on); s.metal[i] = torch.maximum(s.metal[i], on * .95)
        s.hot(i, sat(1 - (d - w) / m.get("heat", 5)) * (.80 + .3 * (M - .5)), (1 - on) * .85); spat = smooth(.80, .88, fbm(s.pos[i], 1.6, 2, 91)) * (1 - on) * smooth(w * 2.6, w, d); s.h[i] += spat * .16; s.col[i] = lerp(s.col[i], s.dot((.10, .095, .09))[None], (spat * .6)[:, None])

    def x_slide(s, m):
        """Long bright lines where a part goes back and forth over steel. at = middle, r = (across, along) in mm, axis along the gun."""
        i = s.pickt(m); q = s.pos[i] - s.dot(m["at"]); a, r = m.get("amount", .8), m["r"]; near = (q[:, 1].abs() < r[1]) & (torch.hypot(q[:, 0], q[:, 2]) < r[0]); i, q = i[near], q[near]
        if not len(i): print(f"[paint] slide marks at {m['at']} hit nothing"); return
        p = s.pos[i]; long = spread(fbm(p, .75, 3, 171, .7, stretch=(1, 46, 1))); wide = spread(fbm(p, 5.0, 3, 172, stretch=(1, 14, 1))); M, F = s.fields["med"][i].float(), s.fields["fine"][i].float(); fade = smooth(1.0, .80, (q[:, 1] / r[1]).abs()) * smooth(1.0, .7, torch.hypot(q[:, 0], q[:, 2]) / r[0]) * s.expo[i].float().clamp(.25, 1)
        k = sat(smooth(.62, .92, long * .62 + wide * .42 + .10 * (M - .5)) * a * fade); s.col[i] = lerp(s.col[i], s.dot((.40, .39, .375))[None] * (.75 + .5 * F)[:, None], k[:, None]); s.rough[i] = lerp(s.rough[i] - .06 * fade * a, .27 + .10 * F, k); s.metal[i] = lerp(s.metal[i], torch.ones_like(k), k); s.h[i] -= k * .010

    def x_inlay(s, m):
        seg, w = cp.strokes(m["s"], m["size"], m.get("spacing", 1.0)); i, x, y, d = s.hit(m, (w / 2 + 2, m["size"]))
        if not len(i): print(f"[paint] inlay {m['s']!r} hits nothing"); return
        t = m.get("w", .070 * m["size"] + .07); e = s.seg_dist(x + w / 2, y + m["size"] / 2, seg); px = s.mm[i]; M, F = s.fields["med"][i].float(), s.fields["fine"][i].float(); keep = (1 - smooth(t - px * .8, t + px * .8, e)) * smooth(.05, .22, F * .6 + M * .5); rim = (1 - smooth(0, .12 + px, (e - t).abs())) * (1 - keep)
        s.col[i] = lerp(s.col[i] * (1 - .5 * rim)[:, None], s.dot((.74, .47, .155))[None] * (.80 + .3 * F)[:, None], keep[:, None]); s.rough[i] = lerp(s.rough[i], .25 + .12 * M, keep); s.metal[i] = lerp(s.metal[i], torch.ones_like(keep), keep); s.h[i] += keep * .03 - rim * .04

    def x_stitch(s, m):
        """A row of waxed thread round a leather sleeve that sits on the gun's axis: y = where, pitch = one stitch, w = half the thread. It lies in a pressed groove, with a small hole at each end."""
        i = s.pickt(m); t = s.pos[i, 1] - m["y"]; k = (t.abs() < 2.6) & (s.nrm[i, 1].abs() < .6); i, t = i[k], t[k]
        if not len(i): print(f"[paint] stitches at y {m['y']} hit nothing"); return
        p, F, M = s.pos[i], s.fields["fine"][i].float(), s.fields["med"][i].float(); pt, w = m.get("pitch", 4.8), m.get("w", .72); u = torch.where(s.nrm[i, 0].abs() > .62, p[:, 2], p[:, 0]) / pt + .06 * (M - .5); fr = u - torch.floor(u) - .5; tt = t - fr * .9 + .3 * (M - .5); on = smooth(.41, .35, fr.abs()) * smooth(w * 1.15, w * .70, tt.abs()); gr = smooth(1.9, 1.0, t.abs()); hole = smooth(.40, .46, fr.abs()) * smooth(1.0, .6, tt.abs()); ply = .5 + .5 * torch.sin(u * pt * 2 * math.pi / 1.5 + tt * 3.2)
        s.col[i] = lerp(s.col[i] * (1 - .42 * gr - .40 * hole)[:, None], s.dot((.400, .300, .170))[None] * (.50 + .34 * ply + .36 * F)[:, None], on[:, None]).to(s.col.dtype); s.rough[i] = lerp(s.rough[i] - .06 * gr, torch.full_like(t, .74), on).to(s.rough.dtype); s.h[i] += (on * (.30 + .05 * ply) - gr * .16 - hole * .16).to(s.h.dtype)

    def weather(s):
        for m in s.spec["marks"]:
            if m["kind"] in ("weld", "heat", "slots", "rust", "flute", "seam", "slide", "inlay", "stitch"): getattr(s, "x_" + m["kind"])(m)
        super().weather()


if __name__ == "__main__":
    with torch.no_grad(): CPainter(sys.argv[1], sys.argv[2], "--cpu" in sys.argv).paint()
