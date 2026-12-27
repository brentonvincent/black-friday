"""Black Friday - paints the texture set of a weapon from the maps common_bake.py wrote. Started by common.py:
    <venv python> common_paint.py <gun> <workdir> [--cpu]
Reads <gun>.json, <gun>.npz (triangles) and the baked .npy maps, writes art/out/tex/<gun>_a.png (sRGB color), _n.png (OpenGL normal), _orm.png (occlusion, roughness, metal).
Everything is computed per texel from the 3D position in gun millimetres, so patterns run across UV seams. Painting happens at twice the final size.

Paint recipes (the `mat` argument of Gun.add): see RECIPES, plus "wood", "wood_dark" and every "paint_<color>" from COLORS.
Marks (Gun.text, label, groove, stipple, wear) are projected onto the surface here. Stickers are drawn by the functions in LABELS."""
import json, math, os, sys, time, zlib
import numpy as np, torch, cv2, numba

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "art", "out", "tex")
T0 = time.time()

# base = color of the finish (linear), metal / rough = the finish, bare = color under it, wear = how readily edges show it, grain = surface texture (mm),
# lines = turning and brushing marks (mm), var = uneven color, dust = how well dirt sticks
RECIPES = dict(
    alu=dict(base=(.058, .059, .062), metal=.75, rough=.47, bare=(.58, .58, .57), bare_rough=.36, wear=.85, grain=.0042, lines=0, var=.10, dust=1.0),
    alu_warm=dict(base=(.074, .068, .060), metal=.72, rough=.49, bare=(.58, .58, .57), bare_rough=.36, wear=.85, grain=.0046, lines=0, var=.12, dust=1.0),
    alu_clear=dict(base=(.50, .50, .50), metal=1, rough=.38, bare=(.66, .66, .65), bare_rough=.30, wear=.6, grain=.003, lines=.0008, var=.07, dust=.8),
    steel=dict(base=(.080, .078, .077), metal=.80, rough=.50, bare=(.40, .39, .38), bare_rough=.33, wear=.85, grain=.0045, lines=.0011, var=.14, dust=.9),
    steel_dark=dict(base=(.050, .050, .053), metal=.80, rough=.41, bare=(.36, .355, .35), bare_rough=.30, wear=1.0, grain=.0024, lines=.0008, var=.12, dust=.8),
    steel_bright=dict(base=(.43, .42, .405), metal=1, rough=.31, bare=(.60, .59, .58), bare_rough=.20, wear=.7, grain=.0008, lines=.0022, var=.16, dust=.5, oil=.5),
    steel_worn=dict(base=(.056, .053, .050), metal=.88, rough=.43, bare=(.42, .405, .385), bare_rough=.31, wear=1.75, grain=.0026, lines=.0012, var=.24, dust=1.0, patina=.5),
    blued=dict(base=(.037, .040, .050), metal=.92, rough=.235, bare=(.44, .43, .42), bare_rough=.22, wear=.95, grain=.0005, lines=.0007, var=.10, dust=.6, plum=.6),
    brass=dict(base=(.72, .47, .17), metal=1, rough=.27, bare=(.80, .56, .25), bare_rough=.2, wear=.5, grain=.0006, lines=.0012, var=.14, dust=.4, tarnish=.5),
    copper=dict(base=(.70, .36, .22), metal=1, rough=.28, bare=(.80, .46, .30), bare_rough=.2, wear=.4, grain=.0005, lines=.0008, var=.12, dust=.4, tarnish=.4),
    polymer=dict(base=(.0190, .0190, .0196), metal=0, rough=.57, wear=.5, grain=.010, var=.07, dust=1.0, plastic=1, nick=.085),
    polymer_grey=dict(base=(.062, .064, .067), metal=0, rough=.55, wear=.5, grain=.010, var=.07, dust=.8, plastic=1, nick=.17),
    polymer_green=dict(base=(.0120, .0450, .0340), metal=0, rough=.56, wear=.5, grain=.010, var=.07, dust=1.0, plastic=1, nick=.10),
    polymer_tan=dict(base=(.205, .150, .090), metal=0, rough=.56, wear=.5, grain=.010, var=.09, dust=.8, plastic=1, nick=.30),
    polymer_smooth=dict(base=(.0185, .0185, .0193), metal=0, rough=.36, wear=.5, grain=.0015, var=.06, dust=.8, plastic=1, nick=.08),
    rubber=dict(base=(.017, .017, .0175), metal=0, rough=.80, wear=.25, grain=.016, var=.10, dust=1.5, plastic=1, nick=.05),
    glass_dark=dict(base=(.008, .010, .013), metal=0, rough=.06, wear=.1, grain=0, var=.02, dust=.4, plastic=1, nick=.02),
    fabric=dict(base=(.030, .031, .033), metal=0, rough=.90, wear=.3, grain=.03, var=.14, dust=1.2, plastic=1, nick=.05, weave=.9),
    leather=dict(base=(.065, .032, .016), metal=0, rough=.52, wear=.8, grain=.02, var=.22, dust=.9, plastic=1, nick=.13),
    tape=dict(base=(.33, .33, .32), metal=.15, rough=.42, wear=.4, grain=.004, var=.10, dust=1.4, plastic=1, nick=.40, weave=2.2),
    hivis=dict(base=(.52, .70, .030), metal=0, rough=.46, wear=.5, grain=.004, var=.08, dust=1.5, plastic=1, nick=.16, weave=1.6),
    reflex=dict(base=(.42, .43, .44), metal=.35, rough=.30, wear=.5, grain=.003, var=.08, dust=1.3, plastic=1, nick=.30, weave=1.1),
    cardboard=dict(base=(.30, .19, .10), metal=0, rough=.88, wear=.6, grain=.012, var=.14, dust=.6, plastic=1, nick=.42),
    foam=dict(base=(.80, .23, .02), metal=0, rough=.86, wear=.3, grain=.03, var=.06, dust=.8, plastic=1, nick=.55),
)
COLORS = dict(orange=(.72, .150, .018), white=(.70, .69, .655), cream=(.71, .67, .56), red=(.46, .022, .016), green=(.012, .085, .060), evergreen=(.012, .085, .060), yellow=(.76, .47, .030), blue=(.018, .085, .36), black=(.016, .016, .017), grey=(.19, .19, .195), silver=(.42, .42, .42), purple=(.13, .035, .30), pink=(.72, .13, .26), lime=(.30, .60, .04), teal=(.015, .30, .30), tan=(.30, .22, .13), brown=(.075, .038, .020))
for _k, _v in COLORS.items(): RECIPES["paint_" + _k] = dict(base=_v, metal=0, rough=.40, wear=.8, grain=.0022, var=.05, dust=.8, nick=.0, chip=1, bare=(.33, .325, .32), bare_rough=.38)
INK = dict(white=(.70, .69, .655), laser=(.330, .326, .312), orange=(.76, .17, .025), red=(.55, .028, .020), black=(.012, .012, .013), green=(.02, .30, .12), yellow=(.76, .47, .03), silver=(.45, .45, .44), grey=(.17, .17, .17), dark=(.03, .03, .032))

# ---------------------------------------------------------------------- our own engraving alphabet: strokes on a 4 x 6 grid, cut by a round tool
GLYPH = {
    "A": ["0,0 0,3.8 2,6 4,3.8 4,0", "0,2.3 4,2.3"], "B": ["0,0 0,6 3,6 3.9,5.1 3.9,4.1 3,3.2 0,3.2", "3,3.2 4,2.3 4,.9 3.1,0 0,0"], "C": ["4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5"], "D": ["0,0 0,6 2.6,6 4,4.6 4,1.4 2.6,0 0,0"],
    "E": ["3.8,0 0,0 0,6 3.8,6", "0,3.1 3,3.1"], "F": ["0,0 0,6 3.8,6", "0,3.1 3,3.1"], "G": ["4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1 4,2.8 2.3,2.8"], "H": ["0,0 0,6", "4,0 4,6", "0,3.1 4,3.1"], "I": ["1,0 1,6"], "J": ["3.4,6 3.4,1 2.4,0 1,0 0,1"],
    "K": ["0,0 0,6", "3.9,6 0,2.4", "1.4,3.6 4,0"], "L": ["0,6 0,0 3.7,0"], "M": ["0,0 0,6 2.3,3 4.6,6 4.6,0"], "N": ["0,0 0,6 4,0 4,6"], "O": ["1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0"], "P": ["0,0 0,6 3,6 4,5 4,3.8 3,2.8 0,2.8"], "Q": ["1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0", "2.5,1.6 4.3,-.4"],
    "R": ["0,0 0,6 3,6 4,5 4,3.8 3,2.8 0,2.8", "2,2.8 4,0"], "S": ["4,5.1 3.1,6 .9,6 0,5.1 0,4 .9,3.2 3.1,2.9 4,2.1 4,.9 3.1,0 .9,0 0,.9"], "T": ["0,6 4,6", "2,6 2,0"], "U": ["0,6 0,1 1,0 3,0 4,1 4,6"], "V": ["0,6 2,0 4,6"], "W": ["0,6 1.1,0 2.5,4 3.9,0 5,6"], "X": ["0,0 4,6", "0,6 4,0"], "Y": ["0,6 2,3 4,6", "2,3 2,0"], "Z": ["0,6 4,6 0,0 4,0"],
    "0": ["1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0", "1.1,1.5 2.9,4.5"], "1": [".4,4.8 1.7,6 1.7,0", ".3,0 3.1,0"], "2": ["0,5 1,6 3,6 4,5 4,3.9 0,0 4,0"], "3": ["0,6 4,6 2,3.6 3,3.6 4,2.6 4,1 3,0 1,0 0,1"], "4": ["3,0 3,6 0,1.7 4.1,1.7"], "5": ["3.8,6 .3,6 0,3.2 1,3.7 3,3.7 4,2.7 4,1 3,0 1,0 0,1"], "6": ["3.7,5.3 3,6 1,6 0,5 0,1 1,0 3,0 4,1 4,2.4 3,3.4 1,3.4 0,2.5"], "7": ["0,6 4,6 1.4,0"],
    "8": ["1,3.2 .1,4.1 .1,5.1 1,6 3,6 3.9,5.1 3.9,4.1 3,3.2 1,3.2 0,2.3 0,.9 .9,0 3.1,0 4,.9 4,2.3 3,3.2"], "9": [".3,.7 1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,3.6 1,2.6 3,2.6 4,3.5"],
    ".": [".5,0 .5,.25"], ",": [".7,.3 .2,-.9"], "-": [".4,3 2.9,3"], "/": ["0,-.4 3,6.4"], ":": [".5,1 .5,1.25", ".5,4 .5,4.25"], "+": [".2,3 3.4,3", "1.8,1.4 1.8,4.6"], "=": [".2,2.2 3.2,2.2", ".2,3.8 3.2,3.8"], "(": ["1.6,-.6 .5,1 .5,5 1.6,6.6"], ")": [".2,-.6 1.3,1 1.3,5 .2,6.6"], "'": [".5,6 .5,4.8"], '"': [".4,6 .4,4.8", "1.6,6 1.6,4.8"], "!": [".5,6 .5,1.9", ".5,0 .5,.25"], "?": ["0,5 1,6 3,6 4,5 4,4 2,2.8 2,1.9", "2,0 2,.25"],
    "#": ["1,0 1.7,6", "2.9,0 3.6,6", ".1,2 4.2,2", ".4,4.1 4.5,4.1"], "&": ["4,0 .6,4.4 .6,5.3 1.3,6 2.2,6 2.8,5.3 2.8,4.5 0,2.2 0,.9 .9,0 2.3,0 4,2.4"], "%": ["0,0 4.2,6", "0,4.4 0,5.6 .6,6 1.2,5.6 1.2,4.4 .6,4 0,4.4", "3,.4 3,1.6 3.6,2 4.2,1.6 4.2,.4 3.6,0 3,.4"], "$": ["4,4.7 3.1,5.5 .9,5.5 0,4.7 0,3.8 .9,3.1 3.1,2.9 4,2.2 4,1.3 3.1,.5 .9,.5 0,1.3", "2,-.5 2,6.5"],
    ">": ["0,.8 3,3 0,5.2"], "<": ["3,.8 0,3 3,5.2"], "^": [".2,2 2,5 3.8,2"], "_": ["0,-.8 4,-.8"], "*": ["2,1.4 2,4.6", ".6,2.2 3.4,3.8", ".6,3.8 3.4,2.2"], "|": ["1,-.6 1,6.6"], "~": [".2,2.6 1.2,3.6 2.4,2.6 3.4,3.6"], "@": ["3,1.6 1.6,1.6 1.2,2.2 1.2,3.6 1.8,4.2 3,4.2 3,1.6 4.4,1.8 4.4,4.8 3.4,6 1.2,6 0,4.8 0,1.2 1.2,0 3.6,0"],
    "[": ["1.5,-.4 .4,-.4 .4,6.4 1.5,6.4"], "]": [".2,-.4 1.3,-.4 1.3,6.4 .2,6.4"], "\u2192": ["0,3 5,3", "3.4,1.3 5.1,3 3.4,4.7"], "\u2190": ["5,3 0,3", "1.6,1.3 -.1,3 1.6,4.7"], "\u2191": ["2,0 2,6", ".3,4.2 2,6.1 3.7,4.2"], "\u2193": ["2,6 2,0", ".3,1.8 2,-.1 3.7,1.8"],
    # small drawings for controls: a hexagon (one round), several of them, a hex key, a lock
    "\u2b22": ["2,-.2 4.6,1.4 4.6,4.6 2,6.2 -.6,4.6 -.6,1.4 2,-.2"], "\u2b21": ["0,6 0,1.6 1.6,0 6.4,0"],
}
WIDE = {k: max(float(q.split(",")[0]) for s in v for q in s.split()) for k, v in GLYPH.items()}


def strokes(s, size, spacing=1.0):
    """Text -> segments (n, 4) in mm, baseline at 0, starting at x = 0. Returns segments and width."""
    k = size / 6.0; x = 0.0; seg = []
    for ch in s.upper():
        if ch == " ": x += 3.0 * spacing; continue
        g = GLYPH.get(ch)
        if g is None: print(f"[paint] no engraving for character {ch!r}"); continue
        for st in g:
            p = [tuple(float(c) for c in q.split(",")) for q in st.split()]
            for a, b in zip(p, p[1:]): seg.append(((x + a[0]) * k, a[1] * k, (x + b[0]) * k, b[1] * k))
        x += WIDE[ch] + 1.55 * spacing
    return np.array(seg, np.float32).reshape(-1, 4), (x - 1.55 * spacing) * k


# ---------------------------------------------------------------------- stickers and printed plates: PIL drawings, 32 px per mm at most
def _font(px, weight=600):
    from PIL import ImageFont
    f = ImageFont.truetype("/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf", int(px)); f.set_variation_by_axes([14, weight]); return f


def _logo(d, parts, x, y, cap, col, tagcol=(242, 118, 46), bg=None):
    """The official logo outlines: parts from art/map/logo.py layout(), cap = height of the capitals in pixels, (x, y) = left end of the baseline."""
    sys.path.insert(0, os.path.join(ROOT, "art", "map")); import logo
    L = logo.layout()
    for n in parts:
        for hole in (False, True):
            for c in L[n]:
                ar = np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) / 2
                if (ar < 0) == hole: d.polygon([(x + p[0] * cap, y - p[1] * cap) for p in c], bg if hole else (tagcol if n == "tag" else col))


def _bars(d, x, y, w, h, seed, col=(20, 20, 22)):
    r = np.random.default_rng(seed); u = w / 95.0; cx = x; on = True
    while cx < x + w - u:
        k = int(r.integers(1, 5)) * u
        if on: d.rectangle([cx, y, min(cx + k, x + w) - 1, y + h], fill=col)
        cx += k; on = not on


def _canvas(w, h, k, bg, radius=1.2):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius * k, fill=(*bg, 255)); return im, d


def price_sticker(w, h, k, price="$349", cents="99", sku="SKU 4405-V"):
    """White shelf-label sticker with an orange price field. In Gun.label: "price" or "price:$19:99:SKU 0900-V"."""
    im, d = _canvas(w, h, k, (238, 234, 222)); m = h * k; d.rounded_rectangle([0, 0, im.width - 1, m * .30], 1.2 * k, fill=(242, 118, 46)); d.rectangle([0, m * .16, im.width, m * .30], fill=(242, 118, 46)); _logo(d, ("tag", "value", "center"), w * k * .06, m * .225, m * .125, (243, 238, 226), (243, 238, 226), (242, 118, 46))
    f = _font(m * .40, 800); f = _font(m * .40 * min(1, (w * k * .88 - m * .27) / f.getlength(price)), 800); d.text((w * k * .06, m * .70), price, (24, 24, 26), f, anchor="ls"); x = w * k * .06 + f.getlength(price); d.text((x + m * .025, m * .70 - (f.size * .72 - m * .19 * .72)), cents, (24, 24, 26), _font(m * .19, 800), anchor="ls"); d.text((w * k * .06, m * .92), sku, (60, 60, 62), _font(m * .115, 600), anchor="ls"); _bars(d, w * k * .57, m * .79, w * k * .37, m * .15, sum(map(ord, sku))); return im


def carton_label(w, h, k):
    """Assembly label: what a flat-pack box would say."""
    im, d = _canvas(w, h, k, (236, 233, 224), .8); m = h * k; W = w * k; d.rectangle([0, 0, W * .035, m], fill=(14, 90, 74)); f = lambda s, b=600: _font(m * s, b); x = W * .075; big = f(.20, 800); big = _font(m * .20 * min(1, W * .88 / big.getlength("ASSEMBLY REQUIRED")), 800)
    d.text((x, m * .28), "ASSEMBLY REQUIRED", (22, 22, 24), big, anchor="ls"); d.text((x, m * .47), "CARBINE 5.5  1 PC", (50, 50, 52), f(.135), anchor="ls"); d.text((x, m * .64), "TOOLS INCLUDED: 1 HEX KEY", (50, 50, 52), f(.105), anchor="ls"); _bars(d, x, m * .71, W * .52, m * .16, 11); d.text((x, m * .97), "VC 4405 1127", (50, 50, 52), f(.095), anchor="ls")
    d.rectangle([W * .70, m * .60, W * .95, m * .93], outline=(22, 22, 24), width=max(1, int(k * .15))); d.text((W * .825, m * .87), "C", (22, 22, 24), f(.30, 800), anchor="ms"); return im


def inspected(w, h, k):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([0, 0, im.width - 1, im.height - 1], fill=(222, 178, 38, 255)); m = h * k; d.text((im.width / 2, m * .42), "PASSED", (25, 25, 25), _font(m * .19, 800), anchor="ms"); d.text((im.width / 2, m * .74), "QC 12", (25, 25, 25), _font(m * .25, 800), anchor="ms"); return im


def warning_plate(w, h, k):
    im, d = _canvas(w, h, k, (222, 160, 26), .6); m = h * k; W = w * k; d.polygon([(W * .05, m * .84), (W * .15, m * .16), (W * .25, m * .84)], fill=(20, 20, 20)); d.text((W * .15, m * .78), "!", (222, 160, 26), _font(m * .50, 800), anchor="ms"); d.text((W * .29, m * .44), "CAUTION", (20, 20, 20), _font(m * .34, 800), anchor="ls"); d.text((W * .29, m * .80), "HOT BARREL", (20, 20, 20), _font(m * .25, 700), anchor="ls"); return im


def laser_plate(w, h, k):
    im, d = _canvas(w, h, k, (222, 160, 26), .5); m = h * k; W = w * k; d.text((W * .5, m * .44), "LASER LIGHT", (20, 20, 20), _font(m * .30, 800), anchor="ms"); d.text((W * .5, m * .80), "DO NOT LOOK AT IT", (20, 20, 20), _font(m * .215, 700), anchor="ms"); return im


def clearance(w, h, k):
    """Round orange sale sticker."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([0, 0, im.width - 1, im.height - 1], fill=(242, 108, 36, 255)); m = h * k; d.ellipse([m * .05, m * .05, im.width - m * .05, m * .95], outline=(243, 238, 226), width=max(1, int(m * .02))); d.text((im.width / 2, m * .47), "SALE", (243, 238, 226), _font(m * .30, 800), anchor="ms"); d.text((im.width / 2, m * .72), "FINAL", (243, 238, 226), _font(m * .19, 800), anchor="ms"); return im


def paid(w, h, k):
    """The sticker a cashier puts on things too big for a bag."""
    im, d = _canvas(w, h, k, (196, 226, 46), h * .16); m = h * k; W = w * k; f = _font(m * .52, 800); d.text((W * .5, m * .58), "PAID", (20, 20, 20), f, anchor="ms"); d.text((W * .5, m * .84), "THANK YOU, LANE 9", (20, 20, 20), _font(min(m * .155, W * .098), 700), anchor="ms"); return im


def tag_logo(w, h, k):
    """Only the official swinging tag."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); m = h * k; _logo(d, ("tag",), w * k * .5 - m * .36, m * .84, m * .60, (242, 118, 46), (242, 118, 46), (0, 0, 0, 0)); return im


def wordmark(w, h, k):
    """The official logo in one line, as large as fits into the box (for plates and dark guns)."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, os.path.join(ROOT, "art", "map")); import logo
    L = logo.layout(); P = np.concatenate([c for n in ("tag", "value", "center") for c in L[n]]); lo, hi = P.min(0), P.max(0); cap = min(w * k * .98 / (hi[0] - lo[0]), h * k * .98 / (hi[1] - lo[1]))
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); _logo(d, ("tag", "value", "center"), w * k / 2 - cap * (lo[0] + hi[0]) / 2, h * k / 2 + cap * (lo[1] + hi[1]) / 2, cap, (243, 238, 226), (242, 118, 46), (0, 0, 0, 0)); return im


LABELS = dict(price=price_sticker, carton=carton_label, inspected=inspected, warning=warning_plate, laser=laser_plate, sale=clearance, paid=paid, tag=tag_logo, wordmark=wordmark)

# ---------------------------------------------------------------------- small math
smooth = lambda a, b, x: ((x - a) / (b - a)).clamp(0, 1).pow(2) * (3 - 2 * ((x - a) / (b - a)).clamp(0, 1))
sat = lambda x: x.clamp(0, 1)
lerp = lambda a, b, t: a + (b - a) * t
ROT = torch.tensor([[.00, .80, .60], [-.80, .36, -.48], [-.60, -.48, .64]])


def vnoise(p, seed):
    """Smooth 3D noise 0..1, one value per lattice cell."""
    i = torch.floor(p); f = p - i; i = i.to(torch.int32); f = f * f * (3 - 2 * f); out = 0
    kx, ky, kz = 73856093, 19349663, 83492791
    hx = [i[:, 0] * kx, (i[:, 0] + 1) * kx]; hy = [i[:, 1] * ky, (i[:, 1] + 1) * ky]; hz = [i[:, 2] * kz, (i[:, 2] + 1) * kz]
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = hx[a] ^ hy[b] ^ hz[c] ^ (seed * 40503 + 977); h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16); v = (h & 0xFFFF).float() / 65535.0
                out = out + v * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return out


def fbm(pos, cell, octaves=4, seed=0, gain=.5, stretch=None, chunk=1_500_000):
    """Layered noise 0..1 (mean .5) at cell size `cell` mm; stretch = extra size per axis."""
    s = torch.tensor([1.0 / (cell * k) for k in (stretch or (1, 1, 1))], device=pos.device); out = torch.empty(len(pos), device=pos.device); R = ROT.to(pos.device)
    for a in range(0, len(pos), chunk):
        p = pos[a:a + chunk] * s + 31.7 * (seed + 1); v = 0; w = 1.0; tot = 0
        for o in range(octaves):
            v = v + w * vnoise(p, seed * 7 + o); tot += w; w *= gain; p = p @ R.T * 2.03 if stretch is None else p * 2.03 + 7.1
        out[a:a + chunk] = v / tot
    return out


def spread(x, k=2.2): return sat((x - .5) * k + .5)                 # layered noise bunches around .5, this uses the full range


@numba.njit(cache=True)
def _raster(uv, pos, nrm, H, W, tri, P, N):
    for t in range(len(uv)):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9: continue
        for r in range(max(0, int(math.floor(min(y0, y1, y2) - .5))), min(H, int(math.ceil(max(y0, y1, y2) + .5)) + 1)):
            for c in range(max(0, int(math.floor(min(x0, x1, x2) - .5))), min(W, int(math.ceil(max(x0, x1, x2) + .5)) + 1)):
                px, py = c + .5, r + .5; b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; g = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; a = 1 - b - g
                if a >= -1e-6 and b >= -1e-6 and g >= -1e-6 and tri[r, c] < 0:
                    tri[r, c] = t
                    for k in range(3): P[r, c, k] = a * pos[t, 0, k] + b * pos[t, 1, k] + g * pos[t, 2, k]; N[r, c, k] = a * nrm[t, 0, k] + b * nrm[t, 1, k] + g * nrm[t, 2, k]


def raster(uv, pos, nrm, sid, cid, mm, H, W):
    """Triangles -> texel lists: flat index, solid, chart, mm per texel, position, normal."""
    tri = np.full((H, W), -1, np.int32); P, N = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32); _raster(uv, pos, nrm, H, W, tri, P, N); idx = np.nonzero(tri.reshape(-1) >= 0)[0]; t = tri.reshape(-1)[idx]
    return idx, sid[t].astype(np.int64), cid[t].astype(np.int64), mm[t].astype(np.float32), P.reshape(-1, 3)[idx], N.reshape(-1, 3)[idx]


class Painter:
    def __init__(s, name, work, cpu=False):
        s.name, s.work = name, work; s.spec = json.load(open(os.path.join(work, name + ".json"))); s.dev = "cuda" if torch.cuda.is_available() and not cpu else "cpu"
        if s.dev == "cpu": torch.set_num_threads(6)
        s.seed = zlib.crc32(name.encode()) % 1000; s.rng = np.random.default_rng(s.seed); s.tex = s.spec["tex"]; s.H = s.W = s.tex * 2
        z = np.load(os.path.join(work, name + ".npz")); uv = z["uv"].astype(np.float64); uv = np.stack([uv[..., 0] * s.W, (1 - uv[..., 1]) * s.H], 2); s.idx, s.sid_np, s.cid_np, s.mm_np, pos, nrm = raster(uv, z["pos"], z["nrm"], z["sid"], z["cid"], z["mm"] / 2, s.H, s.W); s.mask = np.zeros(s.H * s.W, bool); s.mask[s.idx] = True; s.mask = s.mask.reshape(s.H, s.W)
        s.chart = np.zeros(s.H * s.W, np.int32); s.chart[s.idx] = s.sid_np * 4000 + s.cid_np + 1; s.chart = s.chart.reshape(s.H, s.W); T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(s.dev)
        s.t = T; s.mm = T(s.mm_np); s.sid = T(s.sid_np); s.pos = T(pos); n = T(nrm); s.nrm = n / n.norm(dim=1, keepdim=True).clamp(min=1e-6)
        s.tidx = T(s.idx); s.maskt = T(s.mask); s.chartt = T(s.chart)
        s.hf = (lambda x: x.half()) if s.dev == "cuda" else (lambda x: x)      # half precision for the many helper layers: the card is shared
        o1, o2 = s.up(s.load("occ")), s.up(s.load("occ2")); s.ao, s.cav, s.edge = o1[:, 0], 1 - o1[:, 1], sat((1 - o1[:, 2]) * 2.0); s.edge3, s.cav12, s.edge12 = sat((1 - o2[:, 0]) * 2.0), 1 - o2[:, 1], sat((1 - o2[:, 2]) * 2.0)
        calm = lambda e, mm: e * (1 - .92 * smooth(.40, .80, s.near(e, mm))); s.edge, s.edge3 = calm(s.edge, 2.2), calm(s.edge3, 4.5); s.ao, s.cav, s.edge, s.edge3, s.cav12, s.edge12 = (s.hf(x.clone()) for x in (s.ao, s.cav, s.edge, s.edge3, s.cav12, s.edge12)); del o1, o2      # a thin plate is not one big edge: only what stands out from its surroundings wears
        S = s.spec["solids"]; s.mat = [x["mat"] for x in S]; s.tag = [x["tag"] for x in S]; s.part = [x["part"] for x in S]; s.N = len(s.idx)
        print(f"[paint] {name}: {s.N / 1e6:.1f} million texels on {s.dev}, sheet {s.mask.mean() * 100:.0f}% full")

    def load(s, k): return np.load(os.path.join(s.work, f"{s.name}_{k}.npy"))

    def up(s, a):
        """Half-size bake -> values at the painted texels. Empty texels are filled first so chart borders stay clean."""
        a = a.astype(np.float32); m = (a.sum(2) > 1e-4) & s.mask[::2, ::2] | ((a.sum(2) > 1e-4) & s.mask[1::2, 1::2]); f = fill(torch.from_numpy(a).to(s.dev).permute(2, 0, 1), torch.from_numpy(m).to(s.dev)); f = blur(f, .7); g = torch.nn.functional.interpolate(f[None], scale_factor=2, mode="bilinear", align_corners=False)[0]
        return g.reshape(a.shape[2], -1)[:, s.tidx].T.contiguous()

    def image(s, v, bg=0.0):
        """Texel list -> picture."""
        if v.dim() == 1: o = torch.full((s.H * s.W,), bg, device=s.dev, dtype=v.dtype); o[s.tidx] = v; return o.reshape(s.H, s.W)
        o = torch.full((v.shape[1], s.H * s.W), bg, device=s.dev, dtype=v.dtype); o[:, s.tidx] = v.T; return o.reshape(-1, s.H, s.W)

    def pick(s, im): return im.reshape(-1)[s.tidx]

    def near(s, v, mm):
        """Average of a texel value over its neighbourhood in the sheet (radius in mm)."""
        k = max(1.0, mm / float(s.mm.median()) * .6); return s.pick(blur(s.image(v)[None], k)[0] / blur(s.maskt.float()[None], k)[0].clamp(min=.05))

    def grain(s, sigma, seed):
        """Fine random texture straight in the sheet (seams never show in it), mean 0, spread 1."""
        g = torch.Generator(device="cpu").manual_seed(seed + s.seed); a = torch.randn((s.H, s.W), generator=g).to(s.dev); a = blur(a[None], sigma)[0]; v = s.pick(a); return (v - v.mean()) / v.std()

    # ------------------------------------------------------------------ scratches: drawn as thin lines in the sheet, aimed along real directions on the gun
    def scratches(s, weight):
        P = s.image(s.pos).permute(1, 2, 0).cpu().numpy(); w = weight.cpu().numpy().astype(np.float64); w = w / w.sum(); hair, deep = np.zeros((s.H, s.W), np.uint8), np.zeros((s.H, s.W), np.uint8); area = float((s.mm_np ** 2).sum()); rng = s.rng; cdf = np.cumsum(w)
        def one(img, k, L, val, ang, off=0.0, th=1):
            r, c = divmod(int(s.idx[k]), s.W); r0, c0 = min(max(r, 3), s.H - 4), min(max(c, 3), s.W - 4)
            if s.chart[r0, c0 + 3] != s.chart[r0, c0 - 3] or s.chart[r0 + 3, c0] != s.chart[r0 - 3, c0] or s.chart[r0, c0 + 3] == 0 or s.chart[r0 + 3, c0] != s.chart[r0, c0 + 3]: return
            pc = P[r0, c0 + 3] - P[r0, c0 - 3]; pr = P[r0 + 3, c0] - P[r0 - 3, c0]; pc = pc / max(np.linalg.norm(pc), 1e-9); pr = pr / max(np.linalg.norm(pr), 1e-9)
            d = np.array([ang @ pc, ang @ pr]); n = np.linalg.norm(d)
            if n < .25: return
            d = d / n; e = np.array([-d[1], d[0]]); m = s.mm_np[k]; l = L / m; b = rng.normal(0, .02) * l; o = off / m * e; p = np.array([c, r]) + .5 + o; pts = np.array([p - d * l / 2, p - d * l / 6 + e * b, p + d * l / 6 + e * b, p + d * l / 2])
            cv2.polylines(img, [np.round(pts * 16).astype(np.int32)], False, int(val), th, cv2.LINE_AA, 4)
        def way():
            u = rng.random(); v = np.array((0, 1.0, 0)) + rng.normal(0, .22, 3) if u < .62 else (np.array((0, .3, 1.0)) + rng.normal(0, .25, 3) if u < .85 else rng.normal(size=3)); return v / np.linalg.norm(v)
        nh, nd, nc = int(min(area * .030, 9000)), int(min(area * .0016, 420)), int(min(area * .0010, 260))
        for k in np.searchsorted(cdf, rng.random(nh)): one(hair, min(k, s.N - 1), rng.lognormal(1.6, .75), rng.uniform(35, 150), way())
        for k in np.searchsorted(cdf, rng.random(nd)): one(deep, min(k, s.N - 1), rng.lognormal(1.5, .7), rng.uniform(110, 255), way(), th=1 if rng.random() < .8 else 2)
        for k in np.searchsorted(cdf, rng.random(nc)):                  # scuffs: many short lines side by side
            v = way(); wd = rng.uniform(1.0, 4.5)
            for _ in range(int(rng.integers(6, 20))): one(hair, min(k, s.N - 1), rng.uniform(1.5, 9), rng.uniform(40, 190), v, rng.normal(0, wd))
        return s.pick(s.t(hair)).float() / 255, s.pick(s.t(deep)).float() / 255

    # ------------------------------------------------------------------ projecting marks
    def frame(s, side):
        F = dict(L=((-1, 0, 0), (0, -1, 0)), R=((1, 0, 0), (0, 1, 0)), T=((0, 0, 1), (1, 0, 0)), B=((0, 0, -1), (-1, 0, 0)), F=((0, 1, 0), (-1, 0, 0)), K=((0, -1, 0), (1, 0, 0)))
        n, r = F[side] if isinstance(side, str) else side; n, r = np.array(n, float), np.array(r, float); n /= np.linalg.norm(n); r = r - n * (r @ n); r /= np.linalg.norm(r); return n, r, np.cross(n, r)

    def only(s, m):
        o = m.get("only")
        if not o: return None
        o = o if isinstance(o, (list, tuple)) else [o]; ok = [i for i, t in enumerate(s.tag) if t in o or s.part[i] in o]; k = torch.zeros(len(s.tag), dtype=torch.bool, device=s.dev); k[ok] = True; return k[s.sid]

    def hit(s, m, half, facing=.45):
        """Texels a flat mark can reach: indices and their (right, up, depth) coordinates in mm."""
        n, r, u = s.frame(m["side"]); a = math.radians(m.get("rot", 0)); r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a); v = lambda x: torch.tensor(x, dtype=torch.float32, device=s.dev); q = s.pos - v(np.array(m["at"], float))
        d = q @ v(n); x = q @ v(r); y = q @ v(u); k = (d.abs() < m["reach"]) & (x.abs() < half[0]) & (y.abs() < half[1]) & (s.nrm @ v(n) > facing); o = s.only(m)
        if o is not None: k &= o
        i = torch.nonzero(k)[:, 0]; return i, x[i], y[i], d[i]

    @staticmethod
    def seg_dist(x, y, seg, chunk=250_000):
        out = torch.empty_like(x); S = torch.from_numpy(np.asarray(seg, np.float32)).to(x.device); a, b = S[:, :2], S[:, 2:]; e = b - a; L = (e * e).sum(1).clamp(min=1e-9)
        for c in range(0, len(x), chunk):
            p = torch.stack([x[c:c + chunk], y[c:c + chunk]], 1)[:, None]; t = (((p - a) * e).sum(2) / L).clamp(0, 1)[..., None]; out[c:c + chunk] = (p - a - e * t).norm(dim=2).min(1).values
        return out

    @staticmethod
    def inside(x, y, poly):
        """Signed distance to a polygon, positive inside."""
        P = np.array(poly, np.float32); seg = np.concatenate([P, np.roll(P, -1, 0)], 1); d = Painter.seg_dist(x, y, seg); c = torch.zeros(len(x), dtype=torch.bool, device=x.device)
        for x0, y0, x1, y1 in seg:
            if y0 != y1: k = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0); c ^= k
        return torch.where(c, d, -d)

    def plane(s, m):
        """Marks given as points in a side view: L/R (y, z), T/B (x, y), F/K (x, z)."""
        n, _, _ = s.frame(m["side"]); ax = dict(L=(1, 2), R=(1, 2), T=(0, 1), B=(0, 1), F=(0, 2), K=(0, 2))[m["side"]]; f = s.nrm @ torch.tensor(n, dtype=torch.float32, device=s.dev); P = np.array(m["pts"], float); pad = m.get("w", 0) + 1; lo, hi = P.min(0) - pad, P.max(0) + pad
        x, y = s.pos[:, ax[0]], s.pos[:, ax[1]]; k = (f > (.18 if m["kind"] == "area" else .45)) & (x > lo[0]) & (x < hi[0]) & (y > lo[1]) & (y < hi[1]); o = s.only(m)
        if o is not None: k &= o
        if m.get("at") is not None: k &= ((s.pos - torch.tensor(m["at"], dtype=torch.float32, device=s.dev)) @ torch.tensor(n, dtype=torch.float32, device=s.dev)).abs() < m["reach"]
        i = torch.nonzero(k)[:, 0]; return i, x[i], y[i], f[i]

    # ------------------------------------------------------------------ the paint itself
    def paint(s):
        p, dev = s.pos, s.dev; n = s.N; z = lambda: torch.zeros(n, device=dev)
        big, med, fine = spread(fbm(p, 42, 4, 1)), spread(fbm(p, 10, 4, 2)), spread(fbm(p, 2.4, 3, 3)); streak = spread(fbm(p, 3.0, 3, 4, stretch=(1, 14, 1))); drip = spread(fbm(p, 2.6, 3, 5, stretch=(1, 1, 12))); g1, g2, g3 = s.grain(.75, 1), s.grain(1.6, 2), s.grain(4.0, 3); big, med, fine, streak, drip, g1, g2, g3 = (s.hf(x) for x in (big, med, fine, streak, drip, g1, g2, g3))
        expo = smooth(.25, .85, s.ao); s.expo = expo
        use = {k: s.hf(z()) for k in ("rub", "dirt", "soot", "smudge", "brass", "chip")}
        for m in s.spec["marks"]:
            if m["kind"] != "wear": continue
            d = (p - torch.tensor(m["at"], dtype=torch.float32, device=dev)).norm(dim=1) / m["r"]; use[m["style"]] += (1 - smooth(.25, 1.0, d + (med - .5) * .5)) * m["amount"]
        hair, deep = (s.hf(x) for x in s.scratches((expo * (1 - sat(s.cav * 2)) * (.35 + s.edge12 + 1.5 * sat(use["rub"]))).float() + 1e-6))
        rub = sat(use["rub"]); col = torch.empty(n, 3, device=dev); rough, metal, h = z(), z(), z(); nid = {}
        tones = torch.tensor([x["tone"] * .35 + (zlib.crc32((x["part"] + x["tag"] + x["mat"]).encode()) % 1000 / 1000 - .5) * .10 for x in s.spec["solids"]], device=dev, dtype=torch.float32)[s.sid]
        wrap = [x["wrap"] for x in s.spec["solids"]]
        jobs = []
        for mat in sorted(set(s.mat)):
            i = torch.nonzero(torch.tensor([x == mat for x in s.mat], device=dev)[s.sid])[:, 0]
            if len(i): jobs += [(mat, k) for k in (i.split(2_000_000) if not mat.startswith("wood") else [i])]      # in portions, so a full gun needs little graphics memory
        for mat, i in jobs:
            if mat.startswith("wood"): s.wood(mat, i, wrap, dict(big=big, med=med, fine=fine, g1=g1, g2=g2, hair=hair, deep=deep, rub=rub, tone=tones), col, rough, metal, h); continue
            if mat not in RECIPES: sys.exit(f"[paint] unknown paint recipe {mat!r}. Known: {', '.join(sorted(RECIPES))}, wood, wood_dark")
            R = RECIPES[mat]; C = lambda c: torch.tensor(c, dtype=torch.float32, device=dev); B, M, F, ST, E, E3, E12, X, U, HA, DE, G1, G2, G3, CV = (a[i].float() for a in (big, med, fine, streak, s.edge, s.edge3, s.edge12, expo, rub, hair, deep, g1, g2, g3, s.cav)); tn = (1 + tones[i])
            c = C(R["base"])[None] * (tn * (1 + R["var"] * ((B - .5) * 1.1 + (M - .5) * .7 + (F - .5) * .35)))[:, None]; r = R["rough"] + (B - .5) * .07 + (M - .5) * .07 + (ST - .5) * .05 + G2 * .008; mt = torch.full((len(i),), float(R["metal"]), device=dev); hh = G1 * R["grain"] * .6 + G2 * R["grain"]
            if R.get("weave"):                                      # woven threads
                k = 2 * math.pi / R["weave"]; q = p[i]; w = torch.sin(q[:, 1] * k + torch.pi * torch.floor((q[:, 2] + q[:, 0]) * k / math.pi)) * .5 + .5; hh = hh + w * .05; c = c * (.75 + .4 * w)[:, None]
            if R.get("lines"):                                      # turning marks around round parts, brushing along the flats
                q = p[i]; si = s.sid[i]; t = torch.empty(len(i), device=dev)
                has = torch.tensor([w is not None for w in wrap], device=dev)[si]; W = torch.tensor([w if w is not None else [0, 0, 0, 0, 1, 0] for w in wrap], device=dev, dtype=torch.float32)[si]; t = ((q - W[:, :3]) * W[:, 3:]).sum(1)
                turn = torch.zeros((len(i), 3), device=dev); turn[:, 0] = t * 5.5; ln1 = fbm(turn, 1, 3, 11, .75); br = fbm(q, .28, 3, 12, .7, stretch=(1, 60, 1)); ln = torch.where(has, ln1, br) - .5; hh = hh + ln * R["lines"] * 9; r = r + ln * .16 * min(1, R["lines"] / .0015)
            if R.get("plastic"):
                # hands polish the texture away, edges get lighter nicks, the mould left a fine line in the middle plane
                shine = sat(U * (.45 + .8 * M) + E * .5 * X * (.3 + M)); r = r - shine * .17 + (F - .5) * .03; hh = hh * (1 - .75 * shine); c = c * (1 + .35 * shine)[:, None]
                q = p[i]; seam = torch.exp(-(q[:, 0] / .22) ** 2) * (s.nrm[i, 0].abs() < .4) * smooth(.25, .5, M + .3) * (R["grain"] >= .008) * (1 - .8 * U); hh = hh + seam * .055; r = r - seam * .05
                nick = sat(smooth(.62, .92, E * (.45 + .8 * M) * (.6 + .6 * F) * (.55 + .6 * X) + .22 * U) * R["wear"] * 1.2); sc = sat(HA * .35 + DE * .9) * X
                c = lerp(c, C((R["nick"],) * 3)[None] * (.8 + .4 * F)[:, None] + c * .3, sat(nick * .55 + sc * .5)[:, None]); r = r + nick * .06 - sc * .04; hh = hh - DE * .030 - HA * .006 - nick * G3.abs() * .012
            else:
                # polish first, then the finish breaks: thin bright lines on corners, specks where gear rubs
                e = E * (.50 + .75 * M) * (.55 + .55 * X); pol = sat(e * 1.3 + E3 * .25 * X + U * (.35 + .5 * M)); k = R["wear"]; c = c * (1 + .75 * pol * k)[:, None]; r = r - pol * .09
                f = e * (.72 + .55 * F) + .17 * U * (.4 + F) + .10 * (G3 * .5) * E3; bare = smooth(.74 - .16 * k, .98 - .14 * k, f); bare = sat(torch.maximum(bare, smooth(.78 - .1 * k, .95, U * (.35 + .5 * M + .30 * F) * (.52 + .48 * sat(E3 * .9 + E12 * .9)) + .35 * E3 * U)))      # rubbing polishes flat faces; only near edges does it reach the metal
                sc = sat(HA * .28 + DE * .95) * X * (.6 + .4 * k); full = sat(bare + sc * (1 - bare)); bc = C(R["bare"])[None] * (.80 + .4 * F)[:, None]
                if R.get("plum"): ring = smooth(.25, .6, f) * (1 - bare); c = lerp(c, C((.070, .036, .032))[None], (ring * R["plum"] * .5)[:, None])      # old blueing turns brown before it goes
                if R.get("patina"): pt = smooth(.45, .75, M * .6 + F * .3 + s.cav12[i] * .5); c = lerp(c, C((.085, .048, .026))[None], (pt * R["patina"] * .55)[:, None]); r = r + pt * .10; mt = mt - pt * .25 * R["patina"]
                if R.get("tarnish"): ta = smooth(.4, .8, B * .5 + M * .5) * R["tarnish"]; c = c * (1 - .45 * ta)[:, None]; r = r + ta * .14
                if R.get("chip"): bare = smooth(.60, .72, E * (.4 + .9 * M) * (.7 + .5 * F) * (.6 + .5 * X) + .24 * U * F); full = sat(bare + DE * .8 * X); hh = hh - bare * .045                                    # paint chips to primer and metal
                c = lerp(c, bc, full[:, None]); r = lerp(r, R["bare_rough"] + (F - .5) * .12 + (ST - .5) * .08, full); mt = lerp(mt, torch.ones_like(mt), full); hh = hh * (1 - .6 * full) - DE * .016 - HA * .004
                if R.get("oil"): o = smooth(.45, .8, B * .6 + .5 * M) * R["oil"]; r = r - o * .09; c = c * (1 - .22 * o)[:, None]
            col[i] = c; rough[i] = r; metal[i] = mt; h[i] = hh
        s.col, s.rough, s.metal, s.h = col, rough, metal, h; s.fields = dict(big=big, med=med, fine=fine, streak=streak, drip=drip, g1=g1, g2=g2, g3=g3, use=use, hair=hair, deep=deep)
        for m in s.spec["marks"]:
            k = m["kind"]
            if k == "area": s.m_area(m)
        for m in s.spec["marks"]:
            k = m["kind"]
            if k == "line": s.m_line(m)
            elif k == "text": s.m_text(m)
            elif k == "emboss": s.m_emboss(m)
        for m in s.spec["marks"]:
            if m["kind"] == "label": s.m_label(m)
        s.weather(); s.write()

    def wood(s, mat, i, wrap, f, col, rough, metal, h):
        """Oiled walnut: growth rings around an axis beside the piece, fibres, open pores, dents, dark hand polish."""
        dev = s.dev; q = s.pos[i]; W = torch.tensor([w[3:] if w is not None else [0, 1, -.06] for w in wrap], device=dev, dtype=torch.float32)[s.sid[i]]; W = W * torch.sign(W[:, 1:2] + 1e-3); W = W / W.norm(dim=1, keepdim=True); t = (q * W).sum(1); x = q[:, 0]; ez = torch.cross(torch.tensor([[1.0, 0, 0]], device=dev).expand_as(W), W, dim=1); y = (q * ez).sum(1)
        g = torch.stack([x, y, t], 1); warp = fbm(g, 26, 3, 21, stretch=(1, 1, 4)) - .5; warp2 = fbm(g, 7, 3, 22, stretch=(1, 1, 9)) - .5; rad = torch.hypot(x * 1.0 + 34 + warp * 22, y * .8 - 46 + warp * 16) + warp2 * 3.4; ring = rad / 4.4; fr = ring - torch.floor(ring); late = smooth(.45, .93, fr) * (1 - smooth(.95, 1.0, fr)); rid = fbm(torch.stack([torch.floor(ring), torch.floor(ring) * 0, torch.floor(ring) * 0], 1), 1, 1, 23)
        fib = spread(fbm(g, .42, 3, 24, .65, stretch=(1, 1, 42))); pore = smooth(.70, .86, fbm(g, .34, 2, 25, .6, stretch=(1, 1, 17))) * (.35 + .65 * late); flame = spread(fbm(g, 13, 3, 26, stretch=(1, 1, 3)))
        C = lambda c: torch.tensor(c, dtype=torch.float32, device=dev)[None]; dk = mat == "wood_dark"; lt, md, dr = (C((.120, .050, .022)), C((.062, .024, .011)), C((.020, .0080, .0045))) if dk else (C((.200, .088, .036)), C((.108, .043, .017)), C((.034, .0130, .0062)))
        k = sat(late * .55 + (rid - .5) * .55 + (1 - fib) * .32 + (flame - .5) * .35 + .10); c = lerp(lt, md, sat(k * 1.7)[:, None]); c = lerp(c, dr, sat(k * 1.6 - .72)[:, None]); c = c * (1 - .72 * pore)[:, None] * (1 + f["tone"][i])[:, None]
        E, X, U, M, F = s.edge[i], s.expo[i], f["rub"][i], f["med"][i], f["fine"][i]; hand = sat(U * (.5 + .7 * M)); c = c * (1 - .42 * hand)[:, None]; r = .43 + (f["big"][i] - .5) * .10 + (1 - fib) * .06 + pore * .22 - hand * .15 + f["g2"][i] * .006
        worn = smooth(.55, .85, E * (.45 + .8 * M) * (.6 + .5 * X)); c = lerp(c, C((.26, .135, .065)) * (.75 + .5 * fib)[:, None], (worn * .55)[:, None]); r = r + worn * .12; de = f["deep"][i] * X; ha = f["hair"][i] * X; c = lerp(c, C((.20, .105, .055)), (sat(de * .5 + ha * .18))[:, None])
        dent = smooth(.80, .92, fbm(q, 6.5, 2, 27)); c = c * (1 - .25 * dent)[:, None]; hh = -pore * .055 + (fib - .5) * .010 - de * .05 - ha * .008 - dent * .14 + f["g2"][i] * .0014; col[i] = c; rough[i] = r; metal[i] = 0; h[i] = hh

    # ------------------------------------------------------------------ marks
    def m_text(s, m):
        if m["font"] == "print": return s.m_print(m)
        seg, w = strokes(m["s"], m["size"], m.get("spacing", 1.0)); x0 = dict(center=-w / 2, left=0, right=-w)[m["align"]]
        if not len(seg): return
        i, x, y, d = s.hit(m, (w + 2, m["size"] * 1.5)); y = y + m["size"] / 2; x = x - x0
        if not len(i): print(f"[paint] text {m['s']!r} hits nothing"); return
        t = .066 * m["size"] + .05; e = s.seg_dist(x, y, seg); px = s.mm[i]; cut = 1 - smooth(t - px * .9, t + px * .9, e); depth = m["depth"]
        if depth: s.h[i] -= depth * (1 - smooth(t * .35, t + px, e))
        a = cut * m["alpha"]; f = m["fill"]
        if f is not None:
            c = torch.tensor(INK[f] if isinstance(f, str) else f, dtype=torch.float32, device=s.dev); keep = a * (.45 + .55 * smooth(.10, .34, s.fields["fine"][i] * .6 + s.fields["med"][i] * .5 + (.12 if depth > 0 else -.02) - .30 * sat(s.fields["use"]["rub"][i]) - .25 * s.fields["hair"][i]))      # rubbed, but always readable
            s.col[i] = lerp(s.col[i], c[None] * (.86 + .2 * s.fields["fine"][i])[:, None], keep[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(e, .52), keep); s.metal[i] = s.metal[i] * (1 - keep)
        elif depth > 0:                                              # the bottom of a bare cut is dark with old oil
            s.col[i] = s.col[i] * (1 - .55 * a)[:, None]; s.rough[i] = s.rough[i] + .12 * a; lip = (1 - smooth(0, .10 + px, (e - t).abs())) * (1 - cut); s.col[i] = s.col[i] * (1 + .5 * lip)[:, None]
        else: s.col[i] = lerp(s.col[i], s.col[i] * 2.2 + .03, a[:, None]); s.rough[i] = s.rough[i] + .06 * a                            # laser marking: paler and duller

    def m_print(s, m):
        from PIL import Image, ImageDraw
        k = 28; f = _font(m["size"] / .727 * k, 700); w = f.getlength(m["s"]) / k; im = Image.new("L", (int(w * k) + 8, int(m["size"] * 1.6 * k)), 0); ImageDraw.Draw(im).text((4, m["size"] * 1.3 * k), m["s"], 255, f, anchor="ls"); a = np.asarray(im, np.float32) / 255; i, x, y, d = s.hit(m, (w + 1, m["size"]))
        x0 = dict(center=-w / 2, left=0, right=-w)[m["align"]]; v = s.sample(a[None], (x - x0) * k + 4, m["size"] * 1.3 * k - (y + m["size"] / 2) * k)[0] * m["alpha"]; c = torch.tensor(INK.get(m["fill"], INK["white"]) if isinstance(m["fill"], (str, type(None))) else m["fill"], dtype=torch.float32, device=s.dev); keep = v * smooth(.12, .32, s.fields["fine"][i] * .6 + s.fields["med"][i] * .5 - .2 * s.fields["hair"][i])
        s.col[i] = lerp(s.col[i], c[None], keep[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(v, .46), keep); s.metal[i] *= 1 - keep; s.h[i] += keep * .012

    def sample(s, a, x, y):
        """Bilinear look-up in a picture (channels, rows, columns) at pixel positions."""
        A = torch.from_numpy(np.ascontiguousarray(a)).to(s.dev)[None]; H, W = A.shape[2:]; g = torch.stack([(x + .5) / W * 2 - 1, (y + .5) / H * 2 - 1], 1)[None, None]; return torch.nn.functional.grid_sample(A, g, mode="bilinear", padding_mode="zeros", align_corners=False)[0, :, 0]

    def m_label(s, m):
        from PIL import Image
        w, hh = m["w"], m["h"]; k = min(32.0, 1800 / max(w, hh)); n = m["image"]
        im = LABELS[n](w, hh, k) if n in LABELS else price_sticker(w, hh, k, *n.split(":")[1:]) if n.startswith("price:") else Image.open(n if os.path.isabs(n) else os.path.join(ROOT, n)).convert("RGBA")
        d = max(1, int(k * float(s.mm.min()) * .8)); im = im.resize((max(8, im.width // d), max(8, im.height // d)), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; al = a[..., 3]; c = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
        i, x, y, _ = s.hit(m, (w * .55, hh * .55), .6); H, W = al.shape; px = (x / w + .5) * W - .5; py = (.5 - y / hh) * H - .5; v = s.sample(np.concatenate([(c * al[..., None]).transpose(2, 0, 1), al[None]]).astype(np.float32), px, py); A = v[3]
        # worn away from the borders inwards, scratched, a little dirty
        b = torch.minimum(w / 2 - x.abs(), hh / 2 - y.abs()).clamp(min=0); f = s.fields; gone = smooth(.50, .62, m["wear"] * (.75 * torch.exp(-b / 1.3) + .55 * f["med"][i] + .22 * f["fine"][i]) + .3 * m["wear"] * f["deep"][i]); keep = A * (1 - gone); q = v[:3] / A.clamp(min=.02)
        dirt = (.80 + .2 * f["med"][i]) * (1 - .30 * smooth(.45, .9, f["streak"][i] * .6 + f["fine"][i] * .5)); s.col[i] = lerp(s.col[i], (q * dirt).T, keep[:, None]); s.rough[i] = lerp(s.rough[i], .42 + .22 * f["fine"][i], keep); s.metal[i] = s.metal[i] * (1 - keep)
        glue = A * gone * smooth(.3, .6, f["med"][i]); s.col[i] = lerp(s.col[i], torch.tensor((.10, .095, .085), device=s.dev)[None], (glue * .35)[:, None]); s.rough[i] = s.rough[i] + glue * .15; s.h[i] = s.h[i] * (1 - keep) + keep * .07

    def m_emboss(s, m):
        from PIL import Image
        w, hh = m["w"], m["h"]; k = min(32.0, 1800 / max(w, hh)); n = m["image"]; im = LABELS[n](w, hh, k) if n in LABELS else Image.open(n if os.path.isabs(n) else os.path.join(ROOT, n)).convert("RGBA"); d = max(1, int(k * float(s.mm.min()) * .8)); im = im.resize((max(8, im.width // d), max(8, im.height // d)), Image.LANCZOS); al = np.asarray(im, np.float32)[..., 3] / 255; H, W = al.shape
        i, x, y, _ = s.hit(m, (w * .52, hh * .52)); A = s.sample(al[None], (x / w + .5) * W - .5, (.5 - y / hh) * H - .5)[0] * m["alpha"]; s.h[i] -= m["depth"] * A
        if m["fill"] is not None: c = torch.tensor(INK[m["fill"]] if isinstance(m["fill"], str) else m["fill"], dtype=torch.float32, device=s.dev); keep = A * (.55 + .45 * smooth(.12, .34, s.fields["fine"][i] * .6 + s.fields["med"][i] * .5 - .2 * s.fields["hair"][i])); s.col[i] = lerp(s.col[i], c[None], keep[:, None]); s.rough[i] = lerp(s.rough[i], torch.full_like(A, .48), keep); s.metal[i] *= 1 - keep
        elif m["depth"] > 0: s.col[i] = s.col[i] * (1 - .5 * A)[:, None]; s.rough[i] += .10 * A

    def m_line(s, m):
        P = np.array(m["pts"], np.float32); seg = np.concatenate([P[:-1], P[1:]], 1)
        if m["closed"]: seg = np.concatenate([seg, np.concatenate([P[-1:], P[:1]], 1)])
        i, x, y, _ = s.plane(m); e = s.seg_dist(x, y, seg); px = s.mm[i]; k = 1 - smooth(m["w"] / 2 - px * .7, m["w"] / 2 + px * .7, e); s.h[i] -= m["depth"] * k; s.col[i] = s.col[i] * (1 - .55 * k)[:, None]; s.rough[i] += .1 * k; lip = (1 - smooth(0, .12 + px, (e - m["w"] / 2 - px * .5).abs())) * (1 - k); s.col[i] = s.col[i] * (1 + .35 * lip)[:, None]

    def m_area(s, m):
        i, x, y, fc = s.plane(m); e = s.inside(x, y, m["pts"]); ok = e > 0; i, x, y, e = i[ok], x[ok], y[ok], e[ok]; b = m["border"]; k = smooth(b * .4, b * .4 + .5, e); t = m["pitch"]; d = m["depth"]; st = m["style"]; q = s.pos[i]
        if not len(i): print("[paint] stipple area hits nothing"); return
        # pattern coordinates unrolled around the solid's axis, so it does not stretch where a grip curves away
        si = s.sid[i]; has = torch.tensor([w["wrap"] is not None for w in s.spec["solids"]], device=s.dev)[si]; W = torch.tensor([w["wrap"] if w["wrap"] is not None else [0, 0, 0, 0, 0, 1] for w in s.spec["solids"]], device=s.dev, dtype=torch.float32)[si]; o, a = W[:, :3], W[:, 3:]; r = q - o; tt = (r * a).sum(1); c = r - tt[:, None] * a; f = torch.cross(a, torch.tensor([[1.0, 0, 0]], device=s.dev).expand_as(a), dim=1); f = f / f.norm(dim=1, keepdim=True).clamp(min=1e-6)
        u = torch.where(has, torch.atan2(c[:, 0], (c * f).sum(1)) * float(c[has].norm(dim=1).mean() if has.any() else 1.0), x); v = torch.where(has, tt, y)
        if st == "diamond":
            a1 = (u * .866 + v * .5) / t; a2 = (u * .866 - v * .5) / t; g = torch.minimum((a1 - torch.round(a1)).abs(), (a2 - torch.round(a2)).abs()) * 2; p = sat(g * 1.25); hh = (p - 1) * d
        elif st == "lines": g = (v / t - torch.round(v / t)).abs() * 2; p = smooth(.25, .6, g); hh = (p - 1) * d
        elif st == "hexes":
            sx, sy = t, t * math.sqrt(3); def_ = lambda ou, ov: torch.stack([u - sx * (torch.floor((u - ou) / sx) + .5) - ou, v - sy * (torch.floor((v - ov) / sy) + .5) - ov], 1); A, B = def_(0.0, 0.0), def_(sx / 2, sy / 2); dd = torch.where((A.norm(dim=1) < B.norm(dim=1))[:, None], A, B).abs(); g = torch.maximum(dd[:, 0], dd[:, 0] * .5 + dd[:, 1] * .866) / (t / 2); p = 1 - smooth(.66, .86, g); hh = (p - 1) * d
        elif st == "brick": row = torch.floor(v / t); uu = u / (2 * t) + .5 * (row % 2); g = torch.minimum((uu - torch.round(uu)).abs() * 2 * t, (v / t - torch.round(v / t)).abs() * t); p = smooth(.10, .32, g); hh = (p - 1) * d
        else:                                                        # stipple: irregular little domes
            cu, cv_ = torch.floor(u / t), torch.floor(v / t); best = torch.full_like(u, 9.0)
            for du in (-1, 0, 1):
                for dv in (-1, 0, 1):
                    gx, gy = cu + du, cv_ + dv; r1 = torch.frac(torch.sin(gx * 127.1 + gy * 311.7) * 43758.547).abs(); r2 = torch.frac(torch.sin(gx * 269.5 + gy * 183.3) * 43758.547).abs(); best = torch.minimum(best, torch.hypot(u / t - gx - .2 - .6 * r1, v / t - gy - .2 - .6 * r2))
            p = 1 - smooth(.22, .62, best); hh = p * d
        us = sat(s.fields["use"]["rub"][i]); flat = 1 - .45 * us; s.h[i] = s.h[i] * (1 - .5 * k) + hh * k * flat; s.rough[i] = s.rough[i] + k * ((1 - p) * .10 - p * .07 * (1 + us)); s.col[i] = s.col[i] * (1 - .30 * k * (1 - p))[:, None] * (1 + .22 * k * p * us)[:, None]
        rim = torch.exp(-((e - b * .4) / .28) ** 2) * d * .7; s.h[i] -= rim if st != "stipple" else 0

    # ------------------------------------------------------------------ dirt, oil, soot over everything, then files
    def weather(s):
        f, u, dev = s.fields, s.fields["use"], s.dev; ds = torch.tensor([RECIPES[m]["dust"] if m in RECIPES else .8 for m in s.mat], device=dev)[s.sid]; C = lambda c: torch.tensor(c, dtype=torch.float32, device=dev)[None]
        H = s.image(s.h); lowf = blur((H * s.maskt)[None], 5.0)[0] / blur(s.maskt.float()[None], 5.0)[0].clamp(min=.05); low = sat((s.pick(lowf) - s.h) * 9)                                # how far a texel lies below its surroundings
        # dust and lint: corners, engraved lines, upward faces
        crease = sat(smooth(.12, .55, s.cav) * .75 + smooth(.25, .7, s.cav12) * .45 + low * .7); up = sat(s.nrm[:, 2]) ** 2 * s.expo; dust = sat(crease * (.30 + .75 * f["med"]) * .62 + up * .10 * smooth(.45, .8, f["med"] * .5 + f["fine"] * .5) + sat(u["dirt"]) * .5 * (.3 + f["fine"])) * ds; speck = smooth(2.7, 3.6, f["g2"]) * (.25 + .75 * up) * .35 * ds
        dcol = lerp(C((.085, .074, .060)), C((.150, .138, .120)), f["big"][:, None]); a = sat(dust * .50 + speck); s.col = lerp(s.col, dcol, a[:, None]); s.rough = lerp(s.rough, torch.full_like(s.rough, .82), sat(dust * .75 + speck)); s.metal = s.metal * (1 - a)
        # oil creeping out of seams: darker and shinier next to them
        oil = smooth(.18, .5, s.cav12) * smooth(.55, .8, f["big"] * .55 + f["drip"] * .5) * (1 - sat(dust * 1.3)); s.rough = s.rough - .13 * oil; s.col = s.col * (1 - .22 * oil)[:, None]
        # hands: soft greasy patches with streaks
        sm = sat(smooth(.52, .78, f["med"] * .55 + f["streak"] * .5) * .35 * s.expo + sat(u["smudge"]) * smooth(.35, .75, f["med"] * .6 + f["streak"] * .45)); target = s.rough + .10 - .23 * (smooth(.30, .46, s.rough) if getattr(s, "SOFT", False) else (s.rough > .38).float()); s.rough = lerp(s.rough, target, sm * .8)
        so = sat(u["soot"]) * (.55 + .6 * f["drip"]) * (.5 + .5 * f["med"]); so = sat(so); s.col = lerp(s.col, C((.014, .0135, .013)), (so * .82)[:, None]); s.rough = lerp(s.rough, torch.full_like(s.rough, .74), so * .7); s.metal = s.metal * (1 - .6 * so)
        br = sat(u["brass"]) * smooth(.52, .72, f["streak"] * .55 + f["fine"] * .45) * s.expo; s.col = lerp(s.col, C((.42, .27, .10)), (br * .55)[:, None]); s.metal = lerp(s.metal, torch.ones_like(s.metal), br * .6); s.rough = lerp(s.rough, torch.full_like(s.rough, .40), br * .5)
        s.occ = sat(s.ao ** .9) * (1 - .55 * sat(s.cav)) * (1 - .45 * low)

    def write(s):
        os.makedirs(OUT, exist_ok=True); H = s.image(s.h); ch = s.chartt; mm = s.image(s.mm, 1.0); b = torch.from_numpy(s.load("bev").astype(np.float32)).to(s.dev) * 2 - 1; bz = b[..., 2].clamp(min=.2); nx, ny = b[..., 0] / bz, b[..., 1] / bz
        def slope(ax):
            r, l = torch.roll(H, -1, ax), torch.roll(H, 1, ax); kr, kl = (torch.roll(ch, -1, ax) == ch) & (ch > 0), (torch.roll(ch, 1, ax) == ch) & (ch > 0); return torch.where(kr & kl, (r - l) / 2, torch.where(kr, r - H, torch.where(kl, H - l, torch.zeros_like(H)))) / mm
        sx, sy = slope(1).clamp(-1.6, 1.6), slope(0).clamp(-1.6, 1.6); nx = nx - sx; ny = ny + sy                          # rows run downwards, v runs upwards
        nn = torch.stack([nx, ny, torch.ones_like(nx)]); nn = nn / nn.norm(dim=0, keepdim=True)
        def out(img, suffix, srgb=False, normal=False, bg=0.0):
            m = s.maskt.float()[None]; w = torch.nn.functional.avg_pool2d(m[None], 2)[0]; q = torch.nn.functional.avg_pool2d((img * m)[None], 2)[0] / w.clamp(min=1e-3)
            if normal: q = torch.where(w > 0, q, torch.tensor([0., 0, 1], device=s.dev)[:, None, None])
            q = fill(q, w[0] > 0)
            if normal: q = q / q.norm(dim=0, keepdim=True).clamp(min=1e-6); q = q * .5 + .5
            if srgb: q = q.clamp(0, 1); q = torch.where(q <= .0031308, q * 12.92, 1.055 * q.clamp(min=1e-6) ** (1 / 2.4) - .055)
            a = (q.clamp(0, 1) * 255 + .5).byte().permute(1, 2, 0).cpu().numpy(); f = os.path.join(OUT, f"{s.name}_{suffix}.png"); cv2.imwrite(f, a[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 6]); return a
        a = out(s.image(s.col), "a", srgb=True); out(nn, "n", normal=True); o = out(s.image(torch.stack([s.occ, s.rough.clamp(.05, 1), sat(s.metal)], 1)), "orm")
        m = s.mask[::2, ::2]; print(f"[paint] {s.name}: wrote {s.tex} px color, normal and occlusion/roughness/metal; mean color {a[m].mean(0).round(1).tolist()} of 255, peak graphics memory {(torch.cuda.max_memory_allocated() / 2**30 if s.dev == 'cuda' else 0):.1f} GB, mean roughness {o[m][:, 1].mean() / 255:.2f}; {time.time() - T0:.0f} s")


# ---------------------------------------------------------------------- picture helpers
def blur(a, sigma):
    """Gaussian blur of (channels, rows, columns)."""
    r = max(1, int(math.ceil(sigma * 3))); x = torch.arange(-r, r + 1, device=a.device, dtype=torch.float32); k = torch.exp(-x * x / (2 * sigma * sigma)); k = k / k.sum(); c = a.shape[0]
    f = torch.nn.functional.pad(a[None], (r, r, 0, 0), mode="reflect"); f = torch.nn.functional.conv2d(f, k.view(1, 1, 1, -1).expand(c, 1, 1, -1), groups=c); f = torch.nn.functional.pad(f, (0, 0, r, r), mode="reflect"); return torch.nn.functional.conv2d(f, k.view(1, 1, -1, 1).expand(c, 1, -1, 1), groups=c)[0]


def fill(a, m):
    """Spread painted texels into the empty space between the charts, near ones first, so small mip levels do not pick up black."""
    c, H, W = a.shape; w = m.float()[None]; lv = [(a * w, w)]; F = torch.nn.functional
    while min(lv[-1][0].shape[1:]) > 4:
        q, v = lv[-1]; q2, v2 = F.avg_pool2d(q[None], 2)[0], F.avg_pool2d(v[None], 2)[0]; k = (v2 > 0).float(); lv.append((q2 / v2.clamp(min=1e-6) * k, k))
    cur = lv[-1][0]
    for q, v in reversed(lv[:-1]): u = F.interpolate(cur[None], size=q.shape[1:], mode="bilinear", align_corners=False)[0]; cur = q + u * (1 - v)
    return cur


if __name__ == "__main__":
    import gc, time
    for turn in range(4):                                            # the card is shared: when its memory is full, wait a little, then use the processor
        cpu = "--cpu" in sys.argv or turn == 3
        try:
            with torch.no_grad(): Painter(sys.argv[1], sys.argv[2], cpu).paint()
            break
        except torch.OutOfMemoryError: print("[paint] graphics memory is full, " + ("trying again" if turn < 2 else "painting on the processor"), flush=True)
        gc.collect(); torch.cuda.empty_cache(); time.sleep(8)
