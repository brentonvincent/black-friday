"""Additions of the second weapons artist to common_paint.py: more materials, own stickers, printed sleeves around cans and bottles, glowing pixels.
    <venv python> b_paint.py <gun> <workdir> [--cpu]          normally started by b_build.py
Extra marks a script can append to g.marks (all in gun millimetres):
    dict(kind="sleeve", image=name, at=(x, y, z), axis=(0, 0, 1), up0=(0, 1, 0), h=mm, r=mm, only=tag, wear=.2, rough=.35, metal=0, w=mm)   picture wrapped around an axis (all the way without w), middle of the picture at up0
    dict(kind="glow", image=name, at, side, w, h, reach, only, power)                                                    screen: picture is written to color and to the emissive sheet
    dict(kind="drops", only=tag, amount=1.0)                                                                             water beads (height and gloss)
g.extra["emissive"] = {material or tag: (r, g, b)} lets whole solids glow through the emissive sheet."""
import os, sys, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, cv2
import common_paint as cp
from common_paint import RECIPES, LABELS, Painter, fbm, spread, smooth, sat, lerp, blur, fill, _font, _bars, _canvas, _logo
from PIL import Image, ImageDraw

plastic = lambda base, rough=.36, nick=.2, grain=.0012, **k: dict(dict(base=base, metal=0, rough=rough, wear=.5, grain=grain, var=.05, dust=.8, plastic=1, nick=nick), **k)
RECIPES.update(
    plastic_green=plastic((.012, .085, .060), .34, .15), plastic_orange=plastic((.72, .150, .018), .34, .62), plastic_red=plastic((.42, .020, .015), .33, .40), plastic_white=plastic((.66, .645, .60), .36, .72), plastic_black=plastic((.018, .018, .019), .30, .08),
    chrome=dict(base=(.60, .60, .61), metal=1, rough=.13, bare=(.12, .06, .03), bare_rough=.62, wear=.18, grain=.0004, lines=0, var=.05, dust=.7),
    alu_raw=dict(base=(.56, .56, .57), metal=1, rough=.33, bare=(.70, .70, .70), bare_rough=.24, wear=.5, grain=.0014, lines=.0020, var=.08, dust=.7),
    card=dict(base=(.50, .345, .165), metal=0, rough=.86, wear=.5, grain=.006, var=.10, dust=.5, plastic=1, nick=.62),
    paper=dict(base=(.62, .61, .575), metal=0, rough=.84, wear=.4, grain=.004, var=.05, dust=.7, plastic=1, nick=.70),
    # crossbow
    carbon=dict(base=(.0155, .0155, .0175), metal=0, rough=.33, wear=.4, grain=.0015, var=.05, dust=.7, plastic=1, nick=.07, weave=1.5), vane=dict(base=(.012, .085, .062), metal=0, rough=.60, wear=.4, grain=.006, var=.08, dust=.6, plastic=1, nick=.20, weave=.8), vane_white=dict(base=(.66, .62, .52), metal=0, rough=.60, wear=.4, grain=.006, var=.08, dust=.6, plastic=1, nick=.55, weave=.8),
    foam_grip=dict(base=(.024, .024, .025), metal=0, rough=.90, wear=.3, grain=.030, var=.08, dust=1.2, plastic=1, nick=.06),
    # box cutter
    cast_green=dict(base=(.010, .078, .055), metal=0, rough=.50, wear=1.1, grain=.0075, var=.08, dust=1.0, nick=.0, chip=1, bare=(.44, .44, .43), bare_rough=.34), cord=dict(base=(.62, .135, .018), metal=0, rough=.86, wear=.3, grain=.010, var=.12, dust=1.0, plastic=1, nick=.5, weave=1.0),
    # blaster
    toy_purple=plastic((.105, .020, .315), .33, .34, .0016), toy_lime=plastic((.345, .640, .022), .34, .62, .0016), toy_magenta=plastic((.70, .040, .245), .32, .66, .0016), toy_white=plastic((.66, .65, .62), .36, .70, .0016), rubber_cup=dict(base=(.62, .040, .22), metal=0, rough=.46, wear=.3, grain=.004, var=.06, dust=1.0, plastic=1, nick=.6),
    foam_dart=dict(base=(.330, .610, .028), metal=0, rough=.84, wear=.4, grain=.022, var=.08, dust=.9, plastic=1, nick=.72), glow=plastic((.24, .50, .58), .34, .7, .001), galv=dict(base=(.47, .48, .49), metal=1, rough=.40, bare=(.60, .60, .60), bare_rough=.30, wear=.6, grain=.0030, lines=.0006, var=.26, dust=.8),
    tie=plastic((.56, .55, .50), .44, .72, .0010), chip=plastic((.015, .015, .016), .46, .10, .003), ducttape=dict(base=(.30, .30, .305), metal=.35, rough=.40, wear=.4, grain=.0035, var=.10, dust=1.3, plastic=1, nick=.42, weave=1.7), glue=plastic((.40, .375, .30), .20, .55, .001),
    wire_orange=plastic((.66, .150, .020), .47, .6, .001), wire_black=plastic((.016, .016, .017), .46, .07, .001), wire_red=plastic((.44, .018, .014), .46, .45, .001),
    string=dict(base=(.42, .34, .23), metal=0, rough=.92, wear=.3, grain=.01, var=.12, dust=.8, plastic=1, nick=.5, weave=.7),
    # equipment
    paint_olive=dict(base=(.068, .076, .032), metal=0, rough=.56, wear=1.05, grain=.0045, var=.09, dust=1.1, nick=.0, chip=1, bare=(.30, .295, .285), bare_rough=.36), paint_tool=dict(base=(.34, .024, .014), metal=0, rough=.40, wear=1.35, grain=.0030, var=.09, dust=1.1, nick=.0, chip=1, bare=(.24, .215, .19), bare_rough=.46),
    paint_smoke=dict(base=(.36, .37, .345), metal=0, rough=.50, wear=1.0, grain=.0035, var=.06, dust=1.1, nick=.0, chip=1, bare=(.30, .295, .285), bare_rough=.36), case_olive=plastic((.070, .078, .034), .58, .20, .010), case_white=plastic((.60, .585, .525), .44, .74, .007), rubber_green=plastic((.010, .062, .044), .68, .11, .012), cordura=dict(base=(.026, .027, .030), metal=0, rough=.93, wear=.3, grain=.030, var=.12, dust=1.5, plastic=1, nick=.09, weave=1.35),
    foil=dict(base=(.62, .62, .63), metal=1, rough=.30, bare=(.70, .70, .70), bare_rough=.24, wear=.3, grain=.020, lines=0, var=.06, dust=.6), can=dict(base=(.63, .63, .64), metal=1, rough=.23, bare=(.70, .70, .70), bare_rough=.18, wear=.3, grain=.0004, lines=.0012, var=.04, dust=.3), hole=dict(base=(.006, .005, .005), metal=0, rough=.5, wear=0, grain=0, var=0, dust=0, plastic=1, nick=.01),
    strap=dict(base=(.012, .088, .062), metal=0, rough=.74, wear=.5, grain=.004, var=.06, dust=.5, plastic=1, nick=.42), screen=plastic((.005, .005, .006), .07, .05, 0), glow_red=plastic((.42, .012, .010), .22, .5, 0),
)
DUST = dict(laminate=.7, hull=.6, window=.4, limb=.6, blade=.3, bowstring=.6, serving=.6, plasma=0, winding=.6, capcan=.7, printed=1.0, pcb=.5, resistor=.4, amber=.3, notes=.4, knurl=.8, lens=0)


# ---------------------------------------------------------------------- stickers
INKK, PAPER, GREEN, ORANGE, CREAM = (24, 24, 26), (236, 233, 224), (14, 90, 74), (242, 118, 46), (243, 238, 226)


def _fit(d, xy, s, col, px, weight, maxw, anchor="ls"):
    """Text in pixels, squeezed to a smaller size when it would get wider than maxw."""
    f = _font(px, weight)
    while f.getlength(s) > maxw and px > 6: px *= .96; f = _font(px, weight)
    d.text(xy, s, col, f, anchor=anchor); return f


def layaway_tag(w, h, k):
    """Manila tag: printed form, filled in by hand over many months."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; pen = (30, 44, 110); red = (176, 34, 26)
    y0 = H * .20; d.rectangle([W * .09, y0, W * .91, y0 + H * .115], fill=GREEN); _fit(d, (W * .5, y0 + H * .092), "LAYAWAY", CREAM, H * .092, 850, W * .74, "ms")
    _fit(d, (W * .09, H * .40), "No.", INKK, H * .050, 650, W); d.text((W * .27, H * .405), "0417", red, _font(H * .085, 800), anchor="ls")
    for i, (a, b) in enumerate((("ITEM", "1 rifle"), ("PAID", "47 of 48"), ("DUE", "Nov 27"))):
        y = H * (.505 + .105 * i); d.text((W * .09, y), a, (70, 66, 58), _font(H * .038, 650), anchor="ls"); d.line([W * .34, y + H * .006, W * .91, y + H * .006], fill=(120, 108, 84), width=max(1, int(H * .004))); _hand(d, (W * .37, y - H * .004), b, pen, H * .060)
    _bars(d, W * .09, H * .775, W * .82, H * .085, 417); d.text((W * .5, H * .915), "VALUE CENTER", (60, 56, 50), _font(H * .040, 700), anchor="ms"); return im


def _hand(d, xy, s, col, px, wob=.03):
    """Ball-point handwriting: a light face, letters set one by one with a wobble."""
    r = np.random.default_rng(len(s) * 7 + 3); f = _font(px, 430); x, y = xy
    for ch in s: d.text((x, y + r.normal(0, wob) * px), ch, col, f, anchor="ls", stroke_width=max(0, int(px * .012)), stroke_fill=col); x += f.getlength(ch) * r.uniform(.90, 1.0)


def bulk_box(w, h, k):
    """Warehouse label on the ammunition box."""
    im, d = _canvas(w, h, k, PAPER, .8); W, H = im.size; d.rectangle([0, 0, W, H * .24], fill=GREEN); _logo(d, ("tag", "value", "center"), W * .05, H * .178, H * .115, CREAM, ORANGE, GREEN)
    _fit(d, (W * .05, H * .46), "BULK BUY", INKK, H * .20, 880, W * .9); d.text((W * .05, H * .70), "100", ORANGE, _font(H * .25, 880), anchor="ls"); f = _font(H * .25, 880); x = W * .05 + f.getlength("100"); d.text((x + W * .02, H * .60), "COUNT", INKK, _font(H * .085, 750), anchor="ls"); d.text((x + W * .02, H * .70), "5.56 LINKED", INKK, _font(H * .075, 600), anchor="ls")
    _bars(d, W * .05, H * .77, W * .52, H * .15, 100); d.text((W * .95, H * .855), "$0.19", INKK, _font(H * .105, 800), anchor="rs"); d.text((W * .95, H * .925), "PER ROUND", (80, 80, 82), _font(H * .055, 600), anchor="rs"); return im


def doorbuster(w, h, k):
    """Sale seal on the shotgun's stock: how it was sold, at five in the morning."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size
    for q, col in ((.5, CREAM), (.468, ORANGE)): d.polygon([(W * .5 + W * q * (1 if j % 2 == 0 else .915) * math.sin(math.pi * j / 26), H * .5 - H * q * (1 if j % 2 == 0 else .915) * math.cos(math.pi * j / 26)) for j in range(52)], fill=col + (255,))
    _fit(d, (W * .5, H * .255), "DOORS OPEN", CREAM, H * .088, 850, W * .56, "ms"); _fit(d, (W * .5, H * .515), "5 AM", CREAM, H * .335, 900, W * .72, "ms")
    d.rectangle([W * .055, H * .560, W * .945, H * .755], fill=CREAM + (255,)); d.rectangle([W * .055, H * .577, W * .945, H * .738], fill=GREEN + (255,)); _fit(d, (W * .5, H * .708), "DOORBUSTER", CREAM, H * .142, 900, W * .83, "ms")
    _fit(d, (W * .5, H * .862), "LIMIT 1", CREAM, H * .105, 850, W * .5, "ms"); return im


def limit4(w, h, k):
    im, d = _canvas(w, h, k, (250, 205, 40), .8); W, H = im.size; _fit(d, (W * .5, H * .46), "LIMIT 4", INKK, H * .40, 880, W * .9, "ms"); _fit(d, (W * .5, H * .82), "PER CUSTOMER", INKK, H * .22, 750, W * .9, "ms"); return im


LIME, MAGENTA, PURPLE = (182, 240, 42), (255, 63, 160), (90, 34, 168)


def _turned(im, deg): return im.rotate(deg, Image.BICUBIC, expand=True)


def fwoomp(w, h, k):
    """The toy's own name on its peeling sticker: letters that get louder."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; r = np.random.default_rng(4)
    def burst(cx, cy, rx, ry, n, col, seed): q = np.random.default_rng(seed); d.polygon([(cx + rx * (1 if j % 2 == 0 else .74) * q.uniform(.93, 1.02) * math.cos(math.pi * j / n), cy + ry * (1 if j % 2 == 0 else .74) * q.uniform(.93, 1.02) * math.sin(math.pi * j / n)) for j in range(2 * n)], fill=col)
    burst(W * .5, H * .5, W * .50, H * .50, 15, (29, 6, 68, 255), 1); burst(W * .5, H * .49, W * .475, H * .465, 15, MAGENTA + (255,), 1); burst(W * .5, H * .49, W * .44, H * .42, 15, LIME + (255,), 1)
    size = [.72, .74, .80, .88, .94, 1.0, 1.12]; unit = _font(200, 900); base = W * .86 / sum(unit.getlength(c) / 200 * z * .93 for c, z in zip("FWOOMP!", size)); x = W * .07
    for j, ch in enumerate("FWOOMP!"):
        px = base * size[j]; f = _font(px, 900); cw = f.getlength(ch); pad = int(px * .35); L = Image.new("RGBA", (int(cw + 2 * pad), int(px * 1.25 + 2 * pad)), (0, 0, 0, 0)); q = ImageDraw.Draw(L); q.text((pad + px * .06, pad + px + px * .06), ch, (29, 6, 68), f, anchor="ls", stroke_width=int(px * .10), stroke_fill=(29, 6, 68)); q.text((pad, pad + px), ch, (255, 255, 255), f, anchor="ls", stroke_width=int(px * .055), stroke_fill=PURPLE); q.text((pad, pad + px), ch, (255, 255, 255), f, anchor="ls")
        L = _turned(L, (6, -5, 4, -6, 3, -4, 9)[j]); y = int(H * .50 - L.height * .54 + (H * .025 if j % 2 else -H * .02)); im.alpha_composite(L, (int(max(0, x - pad)), max(0, y)), (0, max(0, -y))); x += cw * .93
    return im


def ages(w, h, k):
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; d.ellipse([0, 0, W - 1, H - 1], fill=(250, 250, 246, 255)); d.ellipse([W * .05, H * .05, W * .95, H * .95], fill=PURPLE + (255,)); d.text((W * .5, H * .30), "AGES", (255, 255, 255), _font(H * .17, 850), anchor="ms"); d.text((W * .56, H * .74), "8+", LIME, _font(H * .46, 900), anchor="ms")
    d.line([(W * .185, H * .50), (W * .265, H * .405), (W * .255, H * .775)], fill=(226, 24, 30, 255), width=int(H * .062), joint="curve"); d.ellipse([W * .255 - H * .03, H * .775 - H * .03, W * .255 + H * .03, H * .775 + H * .03], fill=(226, 24, 30, 255)); return im


def not_a_toy(w, h, k):
    """Embossed label tape, letters pressed white, running away from the player."""
    W, H = int(h * k), int(w * k); im = Image.new("RGBA", (W, H), (150, 14, 16, 255)); d = ImageDraw.Draw(im); f = _font(H * .56, 700); s = "NO LONGER A TOY"; st = W * .94 / len(s); r = np.random.default_rng(8)
    for j, ch in enumerate(s): d.text((W * .03 + st * (j + .5), H * .70 + r.normal(0, .012) * H), ch, (244, 240, 236), f, anchor="ms")
    return im.rotate(90, expand=True)


def volt_pack(w, h, k):
    im, d = _canvas(w, h, k, (196, 22, 20), 1.0); W, H = im.size; d.rectangle([W * .70, 0, W, H], fill=(16, 16, 18, 255)); _fit(d, (W * .035, H * .72), "VOLTLINE", (255, 255, 255), H * .62, 880, W * .62); d.text((W * .725, H * .62), "20V", (255, 255, 255), _font(H * .50, 880), anchor="ls"); d.text((W * .725, H * .90), "5.0 Ah", (190, 190, 192), _font(H * .24, 650), anchor="ls"); return im


def no_lick(w, h, k):
    """A strip of masking tape and a felt pen."""
    W, H = int(w * k), int(h * k); r = np.random.default_rng(2); im = Image.new("RGBA", (W, H), (222, 205, 160, 255)); d = ImageDraw.Draw(im)
    for _ in range(140): x = r.uniform(0, W); d.line([x, 0, x + r.normal(0, 3), H], fill=(206, 187, 140, 255) if r.random() < .5 else (232, 217, 176, 255), width=1)
    _hand(d, (W * .06, H * .78), "DO NOT LICK", (20, 20, 24), H * .80, .045); a = np.asarray(im).copy(); e0, e1 = (np.interp(np.arange(H), np.linspace(0, H, 14), r.uniform(0, H * .28, 14)) for _ in (0, 1)); X = np.arange(W)[None]; a[..., 3] = np.where((X > e0[:, None]) & (X < W - e1[:, None]), 255, 0); return Image.fromarray(a)


def fwoomp_dial(w, h, k):
    """Backlit meter face, warm like an old amplifier."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (255, 176, 84, 255)); d = ImageDraw.Draw(im); W, H = im.size; a = np.asarray(im).copy(); y, x = np.mgrid[0:H, 0:W]; g = np.clip(1.12 - .55 * np.hypot((x / W - .5) * 1.5, (y / H - .35) * 1.0) ** 1.5, 0, 1); a[..., :3] = (a[..., :3] * g[..., None]).astype(np.uint8); im = Image.fromarray(a); d = ImageDraw.Draw(im); cx, cy, R = W * .5, H * 1.02, H * .76; P = lambda t, q: (cx + q * math.sin(t), cy - q * math.cos(t)); ink = (30, 14, 6)
    d.arc([cx - R, cy - R, cx + R, cy + R], -90 - 52, -90 + 24, fill=ink, width=int(H * .022)); d.arc([cx - R, cy - R, cx + R, cy + R], -90 + 24, -90 + 52, fill=(196, 10, 6), width=int(H * .085))
    for j in range(11): t = math.radians(-52 + 10.4 * j); d.line([P(t, R), P(t, R * (1.13 if j % 5 == 0 else 1.08))], fill=ink if t < .42 else (196, 10, 6), width=int(H * .022))
    d.text((W * .055, H * .27), "TOY", ink, _font(H * .15, 800), anchor="ls"); d.text((W * .955, H * .27), "OH NO", (180, 8, 4), _font(H * .15, 850), anchor="rs"); d.text((W * .405, H * .66), "FWOOMPS", ink, _font(H * .115, 750), anchor="ms"); return im


def cap_print(w, h, k):
    """Sleeve of the big capacitors: rating, a stripe of minus signs."""
    W, H = int(w * k), int(h * k); im = Image.new("RGBA", (W, H), (16, 26, 62, 255)); d = ImageDraw.Draw(im); c = (214, 216, 220)
    for x0 in (.06, .62): d.rectangle([W * x0, 0, W * (x0 + .085), H], fill=c); [d.rectangle([W * (x0 + .024), H * (.08 + .165 * j), W * (x0 + .061), H * (.115 + .165 * j)], fill=(16, 26, 62)) for j in range(6)]
    for x in (.40, .92):
        t = Image.new("RGBA", (int(H * .92), int(W * .22)), (0, 0, 0, 0)); q = ImageDraw.Draw(t); q.text((0, t.height * .40), "ECONO-CAP", c, _font(t.height * .29, 850), anchor="ls"); q.text((0, t.height * .84), "2200 uF 450 V", (242, 190, 60), _font(t.height * .245, 750), anchor="ls"); t = t.rotate(90, expand=True); im.alpha_composite(t, (int(W * x - t.width / 2), int(H * .04)))
    return im


def rain_coupon(w, h, k):
    im, d = _canvas(w, h, k, (240, 232, 208), .8); W, H = im.size; m = H * .07
    for x in np.arange(m, W - m, H * .11): d.line([x, m, x + H * .065, m], fill=INKK, width=max(1, int(H * .018))); d.line([x, H - m, x + H * .065, H - m], fill=INKK, width=max(1, int(H * .018)))
    for y in np.arange(m, H - m, H * .11): d.line([m, y, m, y + H * .065], fill=INKK, width=max(1, int(H * .018))); d.line([W - m, y, W - m, y + H * .065], fill=INKK, width=max(1, int(H * .018)))
    d.rectangle([W * .045, H * .14, W * .27, H * .86], fill=GREEN); x, y, q = W * .1575, H * .60, H * .15; d.pieslice([x - q * 1.25, y - q * 2.2, x + q * 1.25, y + q * .3], 180, 360, fill=CREAM); [d.pieslice([x + q * (-1.25 + .833 * j), y - q * 1.28, x + q * (-.417 + .833 * j), y - q * .62], 180, 360, fill=GREEN) for j in range(3)]; d.line([x, y - q, x, y + q * .8], fill=CREAM, width=int(H * .035)); d.arc([x - q * .55, y + q * .35, x, y + q * 1.1], 0, 180, fill=CREAM, width=int(H * .035))
    _fit(d, (W * .31, H * .47), "RAIN CHECK", (176, 34, 26), H * .33, 900, W * .64); _fit(d, (W * .31, H * .66), "Good for one item.", INKK, H * .155, 750, W * .64); _fit(d, (W * .31, H * .83), "No cash value. No umbrella.", (60, 60, 62), H * .115, 600, W * .64); return im


def frag_sticker(w, h, k):
    """Bargain-bin sticker."""
    im, d = _canvas(w, h, k, (250, 205, 40), 1.0); W, H = im.size; _fit(d, (W * .5, H * .60), "2 for $5", INKK, H * .56, 880, W * .88, "ms"); _fit(d, (W * .5, H * .86), "VALUE BIN", INKK, H * .19, 750, W * .8, "ms"); return im


def smoke_wrap(w, h, k):
    """Whole printed sleeve of the smoke can: two labels, a colored shoulder band, a last piece of advice."""
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; lh = 51 * k; a = LABELS["art_smoke_label"](51 * 1.728, 51, k); y = int(H - 9 * k - lh); d.rectangle([0, 0, W, 11.5 * k], fill=(104, 118, 76, 255)); d.rectangle([0, 12.6 * k, W, 14.0 * k], fill=(104, 118, 76, 255))
    for x in (.25, .75): im.alpha_composite(a, (int(W * x - a.width / 2), y)); _fit(d, (W * x, 8.7 * k), "NOT FOR INDOOR USE", (240, 238, 228, 255), 7.6 * k, 850, W * .42, "ms")
    return im


def ammo_case(w, h, k):
    """Sticker of the ammunition box: the small packs from the Hunting & Fishing counter, sixteen of them."""
    im, d = _canvas(w, h, k, (234, 221, 194), .8); W, H = im.size; red, ink = (138, 46, 28), (58, 32, 12); d.rectangle([0, 0, W * .235, H], fill=red)
    for j in range(3): x = W * (.056 + .0615 * j); r = W * .0175; d.ellipse([x - r, H * .17, x + r, H * .53], fill=(184, 116, 60)); d.rectangle([x - r, H * .35, x + r, H * .80], fill=(217, 164, 66)); d.rectangle([x - r * 1.2, H * .775, x + r * 1.2, H * .81], fill=(186, 132, 44))
    _fit(d, (W * .29, H * .31), "RANGE DAY", ink, H * .24, 880, W * .66); _fit(d, (W * .29, H * .50), "16 BOXES OF 50", red, H * .14, 820, W * .66); d.text((W * .29, H * .69), "Hunting & Fishing counter", ink, _font(H * .095, 650), anchor="ls"); d.text((W * .29, H * .84), "Not for fish.", ink, _font(H * .095, 650), anchor="ls"); return im


def strike_face(w, h, k):
    im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, H = im.size; c = (222, 218, 206, 255); d.rounded_rectangle([W * .01, H * .03, W * .99, H * .97], H * .09, outline=c, width=int(H * .035)); _fit(d, (W * .5, H * .50), "STRIKE FACE", c, H * .40, 850, W * .90, "ms"); _fit(d, (W * .5, H * .79), "LEVEL IV    ONE SIZE FITS MOST", c, H * .16, 650, W * .86, "ms"); return im


def wordmark_green(w, h, k):
    sys.path.insert(0, os.path.join(cp.ROOT, "art", "map")); import logo
    L = logo.layout(); P = np.concatenate([c for n in ("tag", "value", "center") for c in L[n]]); lo, hi = P.min(0), P.max(0); cap = min(w * k * .98 / (hi[0] - lo[0]), h * k * .98 / (hi[1] - lo[1])); im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); _logo(ImageDraw.Draw(im), ("tag", "value", "center"), w * k / 2 - cap * (lo[0] + hi[0]) / 2, h * k / 2 + cap * (lo[1] + hi[1]) / 2, cap, GREEN, ORANGE, (0, 0, 0, 0)); return im


def refill(w, h, k):
    im = Image.new("RGBA", (int(w * k), int(h * k)), GREEN[:3] + (0,)); W, H = im.size; _fit(ImageDraw.Draw(im), (W / 2, H * .86), "REFILL AT PHARMACY", GREEN[:3] + (255,), H * .98, 760, W * .98, "ms"); return im


def phone_back(w, h, k):
    im, d = _canvas(w, h, k, PAPER, 1.4); W, H = im.size; d.rounded_rectangle([0, 0, W - 1, H * .36], 1.4 * k, fill=GREEN); d.rectangle([0, H * .20, W, H * .36], fill=GREEN); _logo(d, ("tag", "value", "center"), W * .06, H * .245, H * .14, CREAM, ORANGE, GREEN); _fit(d, (W * .06, H * .64), "STORE PHONE 3", INKK, H * .22, 850, W * .88); _fit(d, (W * .06, H * .80), "Return to customer service.", (60, 60, 62), H * .115, 600, W * .88); _bars(d, W * .06, H * .85, W * .60, H * .09, 303); return im


def phone_screen(w, h, k):
    """The call-in phone: Value Center's own delivery app with one very large button."""
    W, H = int(w * k), int(h * k); im = Image.new("RGBA", (W, H), (246, 244, 238, 255)); d = ImageDraw.Draw(im); u = W / 100; F = _font; mut = (112, 110, 104); line = (222, 217, 206)
    d.rectangle([0, 0, W, 47 * u], fill=GREEN); d.text((6 * u, 9.6 * u), "12:03", CREAM, F(5.6 * u, 700), anchor="ls"); d.rounded_rectangle([83 * u, 5.0 * u, 93 * u, 10 * u], 1.2 * u, outline=CREAM, width=int(.55 * u)); d.rectangle([84.2 * u, 6.2 * u, 88.6 * u, 8.8 * u], fill=CREAM); d.rectangle([93.4 * u, 6.6 * u, 94.4 * u, 8.4 * u], fill=CREAM)
    for j in range(4): d.rectangle([(66 + 3 * j) * u, (9.8 - 1.2 * (j + 1)) * u, (68 + 3 * j) * u, 9.8 * u], fill=CREAM if j < 2 else (70, 128, 112))
    _logo(d, ("tag", "value", "center"), 6 * u, 25.4 * u, 7.0 * u, CREAM, ORANGE, GREEN); d.text((6 * u, 40.4 * u), "Same-Day Delivery", CREAM, F(8.6 * u, 760), anchor="ls")
    y0, y1 = 47 * u, 119 * u; d.rectangle([0, y0, W, y1], fill=(226, 224, 214)); rng = np.random.default_rng(5)
    for j in range(5):
        for m in range(3): x, y = (5 + 32 * m) * u, y0 + (5 + 13.6 * j) * u; d.rounded_rectangle([x, y, x + 25 * u, y + 7.6 * u], 1.0 * u, fill=((236, 200, 150), (190, 214, 204), (206, 202, 190))[int(rng.integers(0, 3))])
    route = [(17.5 * u, y1 - 4 * u), (31.4 * u, y1 - 4 * u), (31.4 * u, y0 + 43 * u), (62.8 * u, y0 + 43 * u), (62.8 * u, y0 + 16 * u)]; d.line(route, fill=GREEN, width=int(2.4 * u), joint="curve"); [d.ellipse([a - 1.2 * u, b - 1.2 * u, a + 1.2 * u, b + 1.2 * u], fill=GREEN) for a, b in route]
    x, y = route[-1]; [d.ellipse([x - r * u, y - r * u, x + r * u, y + r * u], fill=c) for r, c in ((11, (242, 118, 46, 255)), (9.4, (250, 214, 184, 255)), (4.6, (242, 118, 46, 255)), (2.0, (255, 255, 255, 255)))]; x, y = route[0]; d.rounded_rectangle([x - 5 * u, y - 4 * u, x + 5 * u, y + 3.4 * u], 1 * u, fill=INKK); d.text((x, y + 1.6 * u), "VAN", (255, 255, 255), F(4.2 * u, 800), anchor="ms")
    d.text((6 * u, 131 * u), "Deliver to", mut, F(5.4 * u, 600), anchor="ls"); _fit(d, (6 * u, 141 * u), "Wherever you are standing", INKK, 7.2 * u, 760, 88 * u); d.line([6 * u, 147 * u, 94 * u, 147 * u], fill=line, width=int(.5 * u)); d.text((6 * u, 158 * u), "Arrives", mut, F(5.4 * u, 600), anchor="ls"); d.text((94 * u, 158 * u), "In seconds", INKK, F(6.2 * u, 760), anchor="rs"); d.text((6 * u, 168 * u), "Delivery fee", mut, F(5.4 * u, 600), anchor="ls"); d.text((94 * u, 168 * u), "None", INKK, F(6.2 * u, 760), anchor="rs"); d.text((6 * u, 178 * u), "Returns", mut, F(5.4 * u, 600), anchor="ls"); d.text((94 * u, 178 * u), "Not possible", INKK, F(6.2 * u, 760), anchor="rs")
    d.rounded_rectangle([6 * u, 187 * u, 94 * u, 209 * u], 4.5 * u, fill=ORANGE); d.text((W / 2, 201.6 * u), "Order now", (255, 252, 244), F(10.4 * u, 820), anchor="ms"); d.rounded_rectangle([36 * u, 216.4 * u, 64 * u, 217.8 * u], .7 * u, fill=(60, 60, 60)); return im


# ---- artwork of the shared sign sheet, drawn larger by b_labels.py
ART = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "weapons_b", "labels"))


def art(name, crop=None):
    def f(w, h, k):
        q = os.path.join(ART, name + ".png")
        if not os.path.exists(q): subprocess.run(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b_labels.py"), ART, name], check=True)
        im = Image.open(q).convert("RGBA"); im = im.crop([int(a * b) for a, b in zip(crop, im.size * 2)]) if crop else im; return im.resize((int(w * k), int(h * k)), Image.LANCZOS)
    return f


LABELS.update(ammo_case=ammo_case, layaway_tag=layaway_tag, bulk_box=bulk_box, limit4=limit4, doorbuster=doorbuster, fwoomp=fwoomp, ages=ages, not_a_toy=not_a_toy, volt_pack=volt_pack, no_lick=no_lick, fwoomp_dial=fwoomp_dial, cap_print=cap_print, rain_coupon=rain_coupon, frag_sticker=frag_sticker, smoke_wrap=smoke_wrap, strike_face=strike_face, wordmark_green=wordmark_green, refill=refill, phone_back=phone_back, phone_screen=phone_screen)
LABELS.update({"art_" + n: art(n) for n in "rush_label pills_label medkit ammo_label cash_bill smoke_label patch_liq liq_percent patch_player hazard_voltage tag_clearance label_fragile laptop_stickers".split()})


# ---------------------------------------------------------------------- materials that need their own code: f(painter, texel indices, fields) -> color, roughness, metal, height
def _tint(s, i, base, var=.06): f = s.f0; return torch.tensor(base, dtype=torch.float32, device=s.dev)[None] * (1 + var * ((f["big"][i] - .5) * 1.1 + (f["med"][i] - .5) * .7 + (f["fine"][i] - .5) * .4))[:, None]


def _axis(s, i):
    """Angle around and distance along the turning axis of each solid (lathed parts)."""
    W = torch.tensor([x["wrap"] if x["wrap"] is not None else [0, 0, 0, 0, 0, 1] for x in s.spec["solids"]], device=s.dev, dtype=torch.float32)[s.sid[i]]; r = s.pos[i] - W[:, :3]; a = W[:, 3:]; t = (r * a).sum(1); c = r - t[:, None] * a; u = torch.cross(a, torch.where(a[:, :1].abs() > .8, torch.tensor([[0., 1, 0]], device=s.dev), torch.tensor([[1., 0, 0]], device=s.dev)), dim=1); u = u / u.norm(dim=1, keepdim=True); v = torch.cross(a, u, dim=1); return torch.atan2((c * v).sum(1), (c * u).sum(1)), t, c.norm(dim=1)


def _worn_plastic(s, i, c, r, h, nick=.4):
    f = s.f0; E, X, M, F, U = s.edge[i], s.expo[i], f["med"][i], f["fine"][i], s.rub0[i]; shine = sat(U * (.45 + .8 * M) + E * .4 * X); r = r - shine * .12 + (F - .5) * .03; n = sat(smooth(.62, .92, E * (.45 + .8 * M) * (.6 + .6 * F) * (.55 + .6 * X)) * .6 + (f["hair"][i] * .22 + f["deep"][i] * .7) * X * .6); return lerp(c, torch.full_like(c, nick) * .5 + c * .7, n[:, None]), r, h - f["deep"][i] * .02


def m_laminate(s, i):
    """Dyed birch layers glued side by side: contour lines wherever the stock curves."""
    p = s.pos[i]; warp = (fbm(p, 60, 2, 31) - .5) * 1.5; x = (p[:, 0] + 40 + warp) / 1.65; n = torch.floor(x); fr = x - n; order = torch.tensor([0, 0, 2, 0, 1, 0, 0, 3, 1, 0, 2, 0], device=s.dev); kind = order[(n.long() % 12)]
    col = torch.tensor([[.0125, .062, .043], [.135, .058, .024], [.150, .147, .138], [.030, .024, .020]], device=s.dev)[kind]; q = torch.stack([n * 17.3, p[:, 1], p[:, 2]], 1); g = spread(fbm(q, .55, 3, 32, .62, stretch=(1, 46, 1))); fl = spread(fbm(q, 9, 3, 33, stretch=(1, 5, 1))); pore = smooth(.66, .84, fbm(q, .36, 2, 34, .6, stretch=(1, 20, 1)))
    c = col * (.62 + .55 * g + .38 * (fl - .5) + .10)[:, None] * (1 - .55 * pore)[:, None]; glue = torch.maximum(1 - smooth(.03, .10, fr), smooth(.90, .97, fr)); c = c * (1 - .62 * glue)[:, None]; r = .30 + .05 * (1 - g) + .16 * pore + .06 * (s.f0["big"][i] - .5); h = -pore * .030 + (g - .5) * .006 - glue * .010
    E, X, M, F, U = s.edge[i], s.expo[i], s.f0["med"][i], s.f0["fine"][i], s.rub0[i]; hand = sat(U * (.5 + .7 * M)); c = c * (1 - .28 * hand)[:, None]; r = r - .08 * hand; worn = smooth(.55, .85, E * (.45 + .8 * M) * (.6 + .5 * X)); c = lerp(c, torch.tensor([[.30, .20, .115]], device=s.dev) * (.7 + .5 * g)[:, None], (worn * .7)[:, None]); r = r + worn * .25
    de, ha = s.f0["deep"][i] * X, s.f0["hair"][i] * X; c = lerp(c, torch.tensor([[.26, .18, .11]], device=s.dev), sat(de * .55 + ha * .14)[:, None]); dent = smooth(.82, .93, fbm(p, 6.5, 2, 35)); return c * (1 - .2 * dent)[:, None], r, torch.zeros_like(r), h - de * .05 - ha * .006 - dent * .12


def m_hull(s, i):
    """Shotgun shell: slightly see-through red plastic with fine ribs."""
    a, t, r0 = _axis(s, i); rib = .5 + .5 * torch.cos(a * 58); c = _tint(s, i, (.40, .014, .012), .08) * (.80 + .30 * rib)[:, None]; body = smooth(8.6, 9.8, r0) * (1 - smooth(.5, .8, s.nrm[i, 2].abs())); c = c * (1 - .12 * body)[:, None]
    c, r, h = _worn_plastic(s, i, c, torch.full_like(t, .30), (rib - .5) * .060 * body, .5); return c, r, torch.zeros_like(r), h


def m_window(s, i):
    """Smoke-clear strip in the box: rows of cartridges can be seen behind it."""
    p = s.pos[i]; z = (p[:, 2] + 60) / 11.6; n = torch.floor(z); f = (z - n - .5) * 2.35; inside = (f.abs() < 1); shade = torch.sqrt((1 - f * f).clamp(min=0)); sh = torch.sin(n * 7.7) * 1.2; c = torch.tensor([[.36, .225, .075]], device=s.dev) * (.12 + .75 * shade ** 2 + .5 * torch.exp(-((f - .35) / .16) ** 2))[:, None]; dark = torch.tensor([[.012, .011, .010]], device=s.dev)
    y = p[:, 1] - 140 + sh; link = ((y.abs() < 5) & inside).float(); c = torch.where(inside[:, None], c, dark.expand_as(c)); c = lerp(c, torch.tensor([[.028, .028, .030]], device=s.dev) * (.4 + 1.2 * shade)[:, None], link[:, None] * .9); c = c * .75 + .006; hz = s.f0["hair"][i] * .10 + s.f0["fine"][i] * .015; c = c + hz[:, None] * .5; return c, .13 + .10 * s.f0["med"][i] + s.f0["hair"][i] * .2, torch.zeros_like(y), -s.f0["deep"][i] * .012


def _cells(u, v, cu, cv, seed):
    """Position inside a grid cell (0..1) and random numbers per cell."""
    a, b = torch.floor(u / cu), torch.floor(v / cv); return u / cu - a, v / cv - b, lambda k: torch.frac(torch.sin(a * 127.1 + b * 311.7 + seed * 17.3 + k * 74.7) * 43758.5453).abs()


def m_limb(s, i):
    """Bow limb: dark lacquer over glass fibre, rain falling across it."""
    p, f = s.pos[i], s.f0; u = p[:, 0].abs() * .90 + (410 - p[:, 1]) * .43; v = p[:, 2]; c = _tint(s, i, (.0085, .0200, .0270), .10); fib = spread(fbm(torch.stack([u * .05, v * 1.9, v * 0], 1), 1, 3, 41)); c = c * (.82 + .36 * fib)[:, None]; face = smooth(.35, .7, 1 - s.nrm[i, 2].abs()); ink = torch.zeros_like(u)
    for cu, cv, seed, keep, R in ((6.4, 7.6, 1, .62, .86), (4.3, 5.2, 2, .55, .52), (9.5, 9.0, 3, .35, 1.05)):
        x, y, h = _cells(u + .16 * v, v, cu, cv, seed); H = cv * (.42 + .30 * h(1)); t = (y * cv - (cv - H) * h(2)) / H; q = (x * cu - cu * (.25 + .5 * h(3))).abs(); r = R * 2.55 * torch.sqrt(t.clamp(min=0)) * (1 - t).clamp(min=0) ** 1.25; ink = torch.maximum(ink, ((t > 0) & (t < 1) & (h(4) < keep)).float() * smooth(.10, -.10, q - r) * (.55 + .45 * h(5)))
    c = lerp(c, torch.tensor([[.085, .215, .235]], device=s.dev) * (.8 + .4 * f["fine"][i])[:, None], (ink * face * .9)[:, None]); c, r, h = _worn_plastic(s, i, c, torch.full_like(u, .24), torch.zeros_like(u), .30); return c, r, torch.zeros_like(r), h


def _strand(s, i, c, pitch, r, amp):
    """Thread laid tight around the string: the direction runs from the middle out to the limb tips."""
    p = s.pos[i]; t = p[:, 0].abs() * .85 + p[:, 1] * .53 + p[:, 2] * .22; w = .5 + .5 * torch.cos(t * 2 * math.pi / pitch); c = _tint(s, i, c, .10) * (.55 + .55 * w)[:, None]; return c, r + .06 * (1 - w), torch.zeros_like(t), w * amp


def m_bowstring(s, i): return _strand(s, i, (.055, .050, .040), 3.1, .62, .10)
def m_serving(s, i): return _strand(s, i, (.0135, .0135, .0150), 1.05, .50, .09)


def m_printed(s, i):
    """3D printed plastic: layer lines on the walls, diagonal paths on flat faces, a few blobs."""
    p, n, f = s.pos[i], s.nrm[i], s.f0; flat = smooth(.72, .86, n[:, 1].abs()); q = torch.where(flat > .5, (p[:, 0] + p[:, 2]) * .7071 / .98, (p[:, 1] + (fbm(p, 18, 2, 51) - .5) * .5) / .92); w = .5 + .5 * torch.cos(q * 2 * math.pi); row = torch.frac(torch.sin(torch.floor(q + .5) * 91.7) * 4373.1).abs(); c = _tint(s, i, (.046, .049, .057), .07) * (.80 + .26 * w + .14 * (row - .5))[:, None]
    c, r, h = _worn_plastic(s, i, c, .40 + .10 * (1 - w), (w - .5) * .085, .26); blob = smooth(.78, .86, fbm(p, 3.1, 2, 52)); return c * (1 + .15 * blob)[:, None], r - .08 * blob, torch.zeros_like(r), h + blob * .10


def m_winding(s, i):
    """Enamelled copper wire, turn next to turn; the flat ends show the layers."""
    a, t, r0 = _axis(s, i); W = torch.tensor([x["wrap"] if x["wrap"] is not None else [0, 0, 0, 0, 1, 0] for x in s.spec["solids"]], device=s.dev, dtype=torch.float32)[s.sid[i]]; end = (s.nrm[i] * W[:, 3:]).sum(1).abs() > .72; q = torch.where(end, r0, t + a / (2 * math.pi) * 1.32) / 1.32; n = torch.floor(q); w = q - n; b = torch.sqrt((1 - (2 * w - 1) ** 2).clamp(min=0)); v = torch.frac(torch.sin(n * 12.9898 + s.sid[i] * 3.1) * 43758.5).abs(); f = s.f0
    c = lerp(torch.tensor([[.58, .185, .062]], device=s.dev), torch.tensor([[.74, .32, .13]], device=s.dev), (.25 + .75 * v)[:, None]) * (.16 + .92 * b)[:, None] * (.86 + .28 * f["med"][i])[:, None]; heat = smooth(.60, .85, f["big"][i]); c = lerp(c, c * torch.tensor([[.55, .42, .52]], device=s.dev), (heat * .6)[:, None]); return c, .20 + .16 * (1 - b) + .06 * f["fine"][i], torch.full_like(t, .95), (b - .6) * .26


def m_capcan(s, i):
    """Capacitor: shrink sleeve, bare aluminium top with a pressed vent cross."""
    a, t, r0 = _axis(s, i); W = torch.tensor([x["wrap"] if x["wrap"] is not None else [0, 0, 0, 0, 0, 1] for x in s.spec["solids"]], device=s.dev, dtype=torch.float32)[s.sid[i]]; up = (s.nrm[i] * W[:, 3:]).sum(1); rim = r0 / r0.max().clamp(min=1); top = ((up > .75) & (r0 < torch.where(t > 20, 12.4, 99.0))).float(); f = s.f0; c0 = _tint(s, i, (.0055, .0105, .046), .06); c0, r1, h1 = _worn_plastic(s, i, c0, torch.full_like(t, .24), torch.zeros_like(t), .30)
    cut = 1 - smooth(.25, .55, torch.minimum((r0 * torch.sin(a)).abs(), (r0 * torch.cos(a)).abs())); br = fbm(s.pos[i], .5, 2, 61, stretch=(1, 12, 1)); c1 = _tint(s, i, (.60, .60, .61), .06) * (.86 + .24 * br - .3 * cut)[:, None]; return lerp(c0, c1, top[:, None]), lerp(r1, .30 + .10 * br, top), top, h1 - cut * top * .10


def m_plasma(s, i):
    """Glowing gas: thin arcs that wander along the tube inside a softer haze. Writes the emissive sheet itself."""
    p = s.pos[i]; a, t, r0 = _axis(s, i); y = p[:, 1]; best = torch.zeros_like(y)
    for j in range(5):
        q = torch.stack([y, torch.full_like(y, 31.7 * j), y * 0], 1); w = a / (2 * math.pi) - (fbm(q, 34, 3, 70 + j, .62) - .5) * 2.6 - j * .2; w = (w - torch.round(w)).abs() * 2 * math.pi * 7.6; best = torch.maximum(best, torch.exp(-(w / .55) ** 2) + .42 * torch.exp(-(w / 2.0) ** 2))
    haze = .16 + .16 * spread(fbm(p, 12, 3, 77)); core = smooth(.55, 1.15, best); C = lambda c: torch.tensor([c], device=s.dev); e = C((.030, .42, .62)) * (haze + best * .75)[:, None]; e = lerp(e, C((.62, .97, 1.0)), (core * .9)[:, None]); s.emi[i] = e.clamp(0, 1).float(); s.lit = True; return C((.02, .05, .06)).expand_as(e) + e * .06, torch.full_like(y, .32), torch.zeros_like(y), torch.zeros_like(y)


def m_blade(s, i):
    """Snap-off blade: satin steel, bright ground edge with fine grinding marks, a little tape glue on the flat."""
    p, f = s.pos[i], s.f0; y, z = p[:, 1], p[:, 2]; e = smooth(-3.6, -4.2, z + .25 * (fbm(p, 9, 2, 81) - .5)); br = spread(fbm(p, .30, 3, 82, .7, stretch=(1, 60, 1))); gr = spread(fbm(p, .22, 3, 83, .7, stretch=(1, 1, 40))); a = _tint(s, i, (.250, .250, .262), .10) * (.78 + .44 * br)[:, None]; b = _tint(s, i, (.66, .66, .67), .05) * (.80 + .30 * gr)[:, None]; rub = sat(smooth(.55, .85, s.edge[i] * (.5 + .7 * f["med"][i])) + f["hair"][i] * .5 + f["deep"][i])
    c = lerp(a, torch.tensor([[.50, .50, .51]], device=s.dev), (rub * .6)[:, None]); c = lerp(c, b, e[:, None]); r = lerp(.33 + .08 * (br - .5), .17 + .10 * gr, e); nick = smooth(.72, .80, fbm(torch.stack([y, y * 0, y * 0], 1), 1.5, 2, 84)) * smooth(-7.2, -8.6, z); gum = smooth(.66, .80, f["med"][i] * .6 + f["streak"][i] * .4 if "streak" in f else f["med"][i]) * smooth(3.0, 0.0, z) * (1 - e)
    c = c * (1 - .35 * nick)[:, None]; c = lerp(c, torch.tensor([[.20, .175, .13]], device=s.dev), (gum * .22)[:, None]); return c, r + .16 * gum + .1 * nick, torch.full_like(y, 1.0) - gum * .2, -nick * .10 + (gr - .5) * e * .006


def m_pcb(s, i):
    """Circuit board: copper under green lacquer, bright pads."""
    p, f = s.pos[i], s.f0; u, v = p[:, 1], p[:, 2]; x, y, h = _cells(u, v, 5.2, 2.6, 1); g = torch.zeros_like(u); k = h(1); line = lambda d, w: smooth(w + .10, w - .10, d.abs()); g = torch.maximum(g, line((y - .5) * 2.6, .42) * (k < .72)); g = torch.maximum(g, line((x - .5) * 5.2, .42) * (k > .60)); pad = torch.hypot((x - .5) * 5.2, (y - .5) * 2.6); P = (k > .80).float(); g = torch.maximum(g, smooth(1.35, 1.15, pad) * P); tin = smooth(.98, .80, pad) * P; hole = smooth(.42, .30, pad) * P
    c = lerp(torch.tensor([[.006, .058, .022]], device=s.dev), torch.tensor([[.018, .150, .052]], device=s.dev), g[:, None]) * (.9 + .2 * f["med"][i])[:, None]; c = lerp(c, torch.tensor([[.62, .60, .56]], device=s.dev), tin[:, None]) * (1 - .95 * hole)[:, None]; return c, .24 + .06 * f["fine"][i] - .02 * tin, tin * (1 - hole), g * .035 + tin * .10 - hole * .3


def m_resistor(s, i):
    a, t, r0 = _axis(s, i); c = _tint(s, i, (.46, .32, .17), .05)
    for y, q in ((-2.1, (.30, .02, .01)), (-.9, (.05, .02, .30)), (.3, (.55, .16, .01)), (1.9, (.55, .38, .06))): c = lerp(c, torch.tensor([q], device=s.dev), smooth(.40, .30, (t - y).abs())[:, None])
    return c, torch.full_like(t, .34), torch.zeros_like(t), torch.zeros_like(t)


def m_griptape(s, i):
    """Cloth tape wound up the handle. The script leaves the winding in g.extra["tape"]: start, axis, forward, pitch."""
    A, ax, e1, pitch = s.spec["extra"]["tape"]; T = lambda x: torch.tensor(x, dtype=torch.float32, device=s.dev); p, f = s.pos[i], s.f0; d = p - T(A); t = d @ T(ax); a = torch.atan2(d[:, 0], d @ T(e1)); q = t / pitch + a / (2 * math.pi); w = q - torch.floor(q); k = 2 * math.pi / 1.15; g = (.5 + .5 * torch.sin(t * k) * torch.sin(a * 17.5 * k * .5)) * .6 + .4 * f["fine"][i]; seam = torch.exp(-((w - .97) / .018) ** 2); lift = smooth(.86, .97, w)
    c = _tint(s, i, (.034, .034, .037), .12) * (.72 + .5 * g)[:, None] * (1 - .62 * seam)[:, None]; grey = sat(s.edge[i] * .9 + lift * .30 * f["med"][i] + s.rub0[i] * .2); c = lerp(c, torch.tensor([[.115, .112, .108]], device=s.dev), (grey * .55)[:, None]); glue = smooth(.70, .84, f["big"][i] * .6 + f["fine"][i] * .4) * lift; return c * (1 - .3 * glue)[:, None], .82 - .22 * sat(s.rub0[i]) * f["med"][i] - .3 * glue, torch.zeros_like(t), g * .035 - seam * .10


def m_amber(s, i):
    """Pill bottle: orange plastic with a heap of tablets behind it, drawn at three depths."""
    a, t, r0 = _axis(s, i); f = s.f0; z = s.pos[i, 2]; wall = smooth(.55, .8, 1 - s.nrm[i, 2].abs()); back = torch.tensor([[.300, .085, .008]], device=s.dev) * (1.25 - .55 * smooth(5, 58, z))[:, None]; c = back.expand(len(i), 3).clone(); lit = torch.zeros_like(z)
    for k, (N, cv, off, dim) in enumerate(((14, 8.6, .4, .42), (13, 8.9, 1.7, .68), (12, 9.3, 3.1, 1.0))):           # N tablets around, so the pattern closes
        row = torch.floor(z / cv); cu = 2 * math.pi * 19.0 / N; u = a * N / (2 * math.pi) + off + (row % 2) * .5; col = torch.floor(u); fu = u - col - .5; ac = (col + .5 - off - (row % 2) * .5) * 2 * math.pi / N; level = 41 + 5 * torch.sin(ac * 2 + .6) + 3 * torch.sin(ac * 5 + 2); col = torch.remainder(col, N); hs = lambda q: torch.frac(torch.sin(col * 127.1 + row * 311.7 + k * 57.3 + q * 74.7) * 43758.5453).abs()
        dx, dy = fu * cu + (hs(1) - .5) * .8, (z / cv - row - .5) * cv + (hs(2) - .5) * .7; th = hs(3) * 3.14; x, y = dx * torch.cos(th) + dy * torch.sin(th), dy * torch.cos(th) - dx * torch.sin(th); e = torch.sqrt((x / 3.7) ** 2 + (y / (1.8 + 1.6 * hs(4))) ** 2); on = ((row + .5) * cv < level - 1.5) & (hs(5) < .93); m = smooth(1.03, .93, e) * on.float(); sh = (.62 + .42 * (dy / 4.0) + .25 * (1 - e.clamp(max=1) ** 3)) * dim; score = 1 - .35 * smooth(.42, .22, x.abs()) * (hs(4) > .45).float()
        c = lerp(c, torch.tensor([[.80, .330, .070]], device=s.dev) * (sh * score).clamp(min=.05)[:, None], m[:, None]); c = c * (1 - .45 * smooth(1.16, 1.0, e) * (1 - m) * on.float())[:, None]
    c = lerp(torch.tensor([[.36, .105, .010]], device=s.dev).expand_as(c), c, wall[:, None]) * (.94 + .12 * f["big"][i])[:, None]; r = .13 + .09 * f["med"][i] + .20 * f["hair"][i]; return c, r, torch.zeros_like(r), -f["deep"][i] * .015


def m_notes(s, i):
    """Bundle of banknotes: paper on the faces, a stack of edges on the sides."""
    p, n, f = s.pos[i], s.nrm[i], s.f0; side = smooth(.45, .25, n[:, 2].abs()); w = fbm(p, 14, 2, 91) * .8 + fbm(torch.stack([p[:, 0], p[:, 1], p[:, 2] * 5], 1), 3, 2, 92) * .25; q = (p[:, 2] + w) / .52; row = torch.floor(q); fr = q - row; v = torch.frac(torch.sin(row * 91.7 + torch.floor(p[:, 0] / 160) * 3) * 4373.1).abs(); gap = smooth(.22, .05, fr) * (.35 + .65 * v)
    face = _tint(s, i, (.47, .55, .42), .05); edge = _tint(s, i, (.50, .53, .41), .06) * (.62 + .42 * v)[:, None] * (1 - .62 * gap)[:, None]; return lerp(face, edge, side[:, None]), .80 + .08 * f["fine"][i], torch.zeros_like(q), -gap * side * .09 + (v - .5) * side * .05


def m_knurl(s, i):
    """Black anodized flashlight body: cut diamonds on the grip, smooth elsewhere."""
    a, t, r0 = _axis(s, i); f = s.f0; g = smooth(-63.6, -62.6, t) * smooth(18.6, 17.6, t) * smooth(12.2, 12.5, r0); g = g * (1 - smooth(13.2, 13.5, r0)); u = a * 12.6; k = math.pi / 1.32; h = torch.minimum((torch.sin((u + t) * k * .5)).abs(), (torch.sin((u - t) * k * .5)).abs()); n = 2 * math.pi * 12.6 / (2 * 1.32); top = smooth(.50, .85, h)
    X, M, F, U, E = s.expo[i], f["med"][i], f["fine"][i], s.rub0[i], s.edge[i]; c = _tint(s, i, (.0195, .0195, .0210), .08); lines = fbm(s.pos[i], .35, 2, 95, stretch=(1, 14, 1)); worn = sat(torch.maximum(top * g * smooth(.45, .85, M * .8 + U * .55) * .75, smooth(.55, .85, E * (.5 + .7 * M) * (.6 + .5 * X))) + f["hair"][i] * X * .25 * (1 - g) + f["deep"][i] * X * .8 * (1 - g * .6))
    c = lerp(c * (1 - .35 * g * (1 - top))[:, None], torch.tensor([[.50, .50, .50]], device=s.dev), worn[:, None]); return c, .40 + .05 * (F - .5) - .10 * worn, .55 + .45 * worn, (h - .6) * g * .34 + (lines - .5) * .004 * (1 - g)


def m_lens(s, i):
    """Flashlight reflector with the little square emitter, glowing."""
    p, f = s.pos[i], s.f0; r = torch.hypot(p[:, 0], p[:, 2]); q = torch.maximum(p[:, 0].abs(), p[:, 2].abs()); led = smooth(2.5, 2.1, q); th = torch.atan2(p[:, 2], p[:, 0]); peel = .5 + .5 * torch.sin(r * 5.2) * torch.sin(th * torch.floor(r * 1.1 + 4) * 2); e = .10 + .62 * torch.exp(-(r / 5.2) ** 2) + .24 * smooth(6, 15, r) * (.55 + .6 * peel) + .30 * smooth(14.6, 15.6, r); C = torch.tensor([[1.0, .93, .80]], device=s.dev); g = C * (e * (1 - smooth(15.8, 16.2, r)))[:, None]; g = lerp(g, torch.tensor([[1.0, 1.0, .97]], device=s.dev), led[:, None]); s.emi[i] = g.clamp(0, 1).float(); s.lit = True
    c = lerp(torch.tensor([[.70, .70, .70]], device=s.dev) * (.75 + .25 * peel)[:, None], torch.tensor([[.80, .70, .22]], device=s.dev), led[:, None]); return c, .16 + .10 * peel, 1 - led, (peel - .5) * .05 * (1 - led)


SPECIAL = dict(laminate=m_laminate, hull=m_hull, window=m_window, blade=m_blade, limb=m_limb, bowstring=m_bowstring, serving=m_serving, printed=m_printed, winding=m_winding, capcan=m_capcan, plasma=m_plasma, pcb=m_pcb, resistor=m_resistor, griptape=m_griptape, amber=m_amber, notes=m_notes, knurl=m_knurl, lens=m_lens)


class BPainter(Painter):
    """Shared painter plus the pieces above. Special materials travel through the shared `wood` hook."""

    def __init__(s, name, work, cpu=False):
        super().__init__(name, work, cpu); s.mat = ["wood:" + m if m in SPECIAL or m == "varnish" else m for m in s.mat]
        for m in SPECIAL: RECIPES["wood:" + m] = dict(dust=DUST.get(m, .8))
        RECIPES["wood:varnish"] = dict(dust=.6); s.emi = torch.zeros(s.N, 3, device=s.dev); s.lit = False

    def wood(s, mat, i, wrap, f, col, rough, metal, h):
        if not mat.startswith("wood:"): return super().wood(mat, i, wrap, f, col, rough, metal, h)
        s.f0, s.rub0 = f, f["rub"]; k = mat[5:]
        if k == "varnish": super().wood("wood", i, wrap, f, col, rough, metal, h); rough[i] = rough[i] * .52 + .01; h[i] = h[i] * .25; return
        c, r, m, hh = SPECIAL[k](s, i)
        for t, v in ((col, c * (1 + f["tone"][i])[:, None]), (rough, r), (metal, m), (h, hh)): t[i] = v.to(t.dtype)                                                   # helper layers may be half precision

    # ---- extra marks, drawn after the shared ones and before the dirt
    def weather(s):
        for m in s.spec["marks"]:
            if m["kind"] in ("sleeve", "glow"): getattr(s, "x_" + m["kind"])(m)
        for k, c in s.spec["extra"].get("emissive", {}).items():
            j = torch.tensor([k in (t, p) for t, p in zip(s.tag, s.part)], device=s.dev)[s.sid]; s.emi[j] = torch.tensor(c, dtype=torch.float32, device=s.dev); s.lit = True
        super().weather()
        for m in s.spec["marks"]:
            if m["kind"] == "drops": s.x_drops(m)

    def picture(s, n, w, h):
        k = min(32.0, 3600 / max(w, h)); im = LABELS[n](w, h, k) if n in LABELS else Image.open(n).convert("RGBA"); d = max(1, int(k * float(s.mm.min()) * .8)); im = im.resize((max(8, im.width // d), max(8, im.height // d)), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
        lin = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4); return np.concatenate([(lin * a[..., 3:]).transpose(2, 0, 1), a[..., 3][None]]).astype(np.float32)

    def x_sleeve(s, m):
        v = lambda x: torch.tensor(np.array(x, float) / np.linalg.norm(x), dtype=torch.float32, device=s.dev); ax, u0 = v(m["axis"]), v(m["up0"]); u1 = torch.linalg.cross(ax, u0); q = s.pos - torch.tensor(m["at"], dtype=torch.float32, device=s.dev); t = q @ ax; a = torch.atan2(q @ u1, q @ u0); rad = torch.hypot(q @ u1, q @ u0); k = (t.abs() < m["h"] / 2) & ((rad - m["r"]).abs() < m.get("reach", 2)) & ((s.nrm @ ax).abs() < .75); o = s.only(m)
        if o is not None: k &= o
        i = torch.nonzero(k)[:, 0]; w = 2 * math.pi * m["r"]; full = "w" not in m; w = m.get("w", w); i = i if full else i[(a[i] * m["r"]).abs() < w / 2]; pic = s.picture(m["image"], w, m["h"]); H, W = pic.shape[1:]; e = s.sample(np.concatenate([pic[:, :, -4:], pic, pic[:, :, :4]], 2), (.5 + a[i] * m["r"] / w) * W + 3.5, (.5 - t[i] / m["h"]) * H - .5); A = e[3]; f = s.fields; we = m.get("wear", .2)
        gone = smooth(.60, .72, we * (.9 * f["med"][i] + .35 * f["fine"][i]) + .55 * we * f["deep"][i] * 1.6 + s.edge[i] * (.25 + .4 * f["med"][i]) * we * 1.6); keep = A * (1 - gone); s.col[i] = lerp(s.col[i], (e[:3] / A.clamp(min=.02)).T * (.90 + .14 * f["med"][i])[:, None], keep[:, None]); s.rough[i] = lerp(s.rough[i], m.get("rough", .35) + .08 * (f["fine"][i] - .5) + .10 * f["hair"][i], keep); s.metal[i] = lerp(s.metal[i], torch.full_like(A, m.get("metal", 0.0)), keep); s.h[i] = s.h[i] + keep * m.get("thick", .02)

    def x_glow(s, m):
        i, x, y, _ = s.hit(m, (m["w"] / 2, m["h"] / 2), .6); pic = s.picture(m["image"], m["w"], m["h"]); H, W = pic.shape[1:]; e = s.sample(pic, (x / m["w"] + .5) * W - .5, (.5 - y / m["h"]) * H - .5); A = e[3:4]; c = (e[:3] / A.clamp(min=.02)).T; s.emi[i] = lerp(s.emi[i], c * m.get("power", 1.0), A.T).float(); s.col[i] = lerp(s.col[i], c * .08, A.T); s.rough[i] = lerp(s.rough[i], torch.full_like(x, .08) + s.fields["hair"][i] * .12, A[0]); s.lit = True

    def x_drops(s, m):
        """Water beads that ran together: big ones rare, small ones everywhere, a few tracks."""
        o = s.only(m); i = torch.nonzero(o)[:, 0] if o is not None else torch.arange(s.N, device=s.dev); p = s.pos[i]; hh = torch.zeros(len(i), device=s.dev); wet = hh.clone()
        for cell, amp, seed, keepr in ((7.0, .62, 1, .55), (3.6, .40, 2, .62), (1.8, .22, 3, .55), (.95, .10, 4, .5)):
            q = p / cell; b = torch.floor(q); best = torch.full((len(i),), 9.0, device=s.dev); rad = torch.full_like(best, 1.0)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        g = b + torch.tensor([dx, dy, dz], device=s.dev); hs = lambda a, c, d, e: torch.frac(torch.sin(g[:, 0] * a + g[:, 1] * c + g[:, 2] * d + seed * 7.1) * e).abs(); c = g + torch.stack([hs(127.1, 311.7, 74.7, 43758.5), hs(269.5, 183.3, 246.1, 28001.8), hs(113.5, 271.9, 124.6, 51341.7)], 1); r = .16 + .30 * hs(61.3, 97.1, 33.7, 17351.3); on = hs(17.7, 59.3, 81.1, 9241.7) < keepr * m.get("amount", 1.0); d = torch.where(on, (q - c).norm(dim=1) / r, torch.full_like(best, 9.0)); k = d < best; best = torch.where(k, d, best); rad = torch.where(k, r, rad)
            z = torch.sqrt((1 - best ** 2).clamp(min=0)) * rad * cell * amp; hh = torch.maximum(hh, z); wet = torch.maximum(wet, smooth(1.04, .92, best))
        s.h[i] = s.h[i] * (1 - wet) + hh * 1.0; s.rough[i] = lerp(s.rough[i], torch.full_like(wet, .045), wet); s.col[i] = s.col[i] * (1 - .22 * wet)[:, None]; s.metal[i] = s.metal[i] * (1 - .35 * wet)

    def write(s):
        super().write()
        if not s.lit: return
        e = s.image(s.emi); m = s.maskt.float()[None]; w = torch.nn.functional.avg_pool2d(m[None], 2)[0]; q = torch.nn.functional.avg_pool2d((e * m)[None], 2)[0] / w.clamp(min=1e-3); q = q.clamp(0, 1); q = torch.where(q <= .0031308, q * 12.92, 1.055 * q.clamp(min=1e-6) ** (1 / 2.4) - .055); cv2.imwrite(os.path.join(cp.OUT, f"{s.name}_e.png"), (q * 255 + .5).byte().permute(1, 2, 0).cpu().numpy()[..., ::-1]); print(f"[paint] {s.name}: wrote the glow sheet")


if __name__ == "__main__":
    with torch.no_grad(): BPainter(sys.argv[1], sys.argv[2], "--cpu" in sys.argv).paint()
