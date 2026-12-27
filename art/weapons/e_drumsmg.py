"""Family Size - drum submachine gun. Theme: the old family wagon. The receiver is its body in sun-bleached blue with wooden sides, side windows and a roof rack; the fore-end is the hood with portholes over the barrel, grille, two head
lamps and a bumper; the spare wheel is the drum: 60 rounds in a white-wall tire. What the player sees from behind is the tailgate: window, tail lamps, plate. Cocking handle: a window crank. Stock: a headrest on its two posts.
Muzzle: the tailpipe. Rear sight: a mirror that lost its glass but for two corners; front sight: a hood ornament, a winged price tag. Places of the parts as on the Express Lane (bolt 60 mm, drum straight down)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BORE, TOP = 66.0, 88.0
SIGHT = TOP + RAIL_H + 38.0
g = Gun("wpn_drumsmg"); IR = "wpn_drumsmg_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("trigger", (0, 40, 32)); g.part("irons_down", (0, 0, 0), socket=False)
BL, SD, ST, SB, PK, CR = "wagonblue", "steel_dark", "steel_hard", "steel_bright", "steel_worn", "carchrome"
W, WC, WR = 17.4, (97.0, -38.0), 46.0; rad = math.radians; SIDES = (-1, 1)
def slab(s, prof, x0, x1): return prism(prof, *sorted((s * x0, s * x1)))          # a plate on the side s, from x0 to x1 outwards
def rr(y0, z0, y1, z1, r): return fillet([(y0, z0, r), (y1, z0, r), (y1, z1, r), (y0, z1, r)])

# ------------------------------------------------------------------ body: doors below, windows above, both in one piece of sheet steel
sec = [(0, 45), (W, 45, 2.0), (W, 70.5, 1.6), (13.6, TOP - 1.4, 2.6), (0, TOP)]
up = prism(sym(sec), -86, 146, "Y")
cut(up, cyl((0, -70, BORE), 11.4, 240, "Y", 34), prism(rr(20, 56.6, 88, 77.4, 3), 4, 40), prism(stadium(26, 77.0, 106, 77.0, 3.0, 5), -30, -4))
g.add("body", up, BL, bevel=.9, seg=2, tag="upper", uv=1.15)
lean = math.degrees(math.atan2(W - 13.6, TOP - 1.4 - 70.5))
def on_roof(ob, s): return rot(ob, -s * lean, "Y", (s * W, 0, 70.5))
def window(s, y0, y1, z0=72.4, z1=85.2):
    f = slab(s, rr(y0, z0, y1, z1, 3.2), W - .8, W + 1.0); cut(f, slab(s, rr(y0 + 1.7, z0 + 1.7, y1 - 1.7, z1 - 1.7, 2.0), W - 5, W + 5)); g.add("body", on_roof(f, s), CR, bevel=.4, tag="trim", uv=.95)
    g.add("body", on_roof(slab(s, rr(y0 + 1.3, z0 + 1.3, y1 - 1.3, z1 - 1.3, 1.8), W - .6, W + .35), s), "carglass", tag="glass", uv=.95)
for s in SIDES: window(s, -82, -36); window(s, -32, 15 if s > 0 else 20)
def panel(s, y0, y1, z0, z1, posts=()):
    """Wooden side: printed vinyl in a frame of real wood."""
    g.add("body", slab(s, rr(y0 + 1, z0 + 1, y1 - 1, z1 - 1, .5), W - .4, W + .55), "vinylwood", tag="vinyl", uv=1.1, wrap=(s * W, (y0 + y1) / 2, (z0 + z1) / 2, 0, 1, 0))
    for z in (z0, z1 - 3.0): g.add("body", slab(s, rr(y0, z, y1, z + 3.0, .6), W - .4, W + 1.7), "ashwood", bevel=.6, seg=2, tag="frame", uv=1.1, wrap=(s * W, 0, z + 1.5, 0, 1, 0))
    for y in (y0, *posts, y1 - 3.4): g.add("body", slab(s, rr(y, z0 + 2.7, y + 3.4, z1 - 2.7, .5), W - .4, W + 1.5), "ashwood", bevel=.5, seg=2, tag="frame", uv=1.1, wrap=(s * W, y + 1.7, 60, 0, 0, 1))
panel(-1, -84, 60, 46.4, 70.2, (-36, 12)); panel(1, -84, 17, 46.4, 70.2, (-36,))
for s in SIDES:
    for y in ((-31, 17) if s < 0 else (-31,)): g.add("body", slab(s, stadium(y + 3, 66.0 - 1.6, y + 12, 66.0 - 1.6, 1.5), W + .3, W + 3.0), CR, bevel=.6, seg=2, tag="doorhandle", share="dh")
pf = prism(rr(16.4, 53.4, 91.6, 80.4, 4), W - .6, W + 1.2); cut(pf, prism(rr(20, 56.6, 88, 77.4, 3), 4, 40)); g.add("body", pf, CR, bevel=.4, tag="port", uv=1.0)
g.add("body", prism([(W - .4, 1), (W + 8.4, 7), (W + 8.4, 10.4), (W - .4, 13)], 57, 76, "Z"), ST, bevel=.7, tag="deflector")
lo = prism(fillet([(-84, 46), (66, 46), (66, 30, 2), (54, 29, 3), (14, 29, 4), (-20, 29, 8), (-68, 36, 12), (-84, 39, 3)]), -14.0, 14.0); cut(lo, box((0, 41, 30), (8.6, 25, 42))); g.add("body", lo, PK, bevel=.9, seg=2, tag="lower", uv=1.05)
for i, r in enumerate(rail(-62, 138, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.1 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
for s in SIDES:                                                             # roof rack
    g.add("body", sweep([(s * 13.4, y, z) for y, z in ((-72, TOP - .6), (-69, TOP + 2.0), (-63, TOP + 3.2), (30, TOP + 3.2), (129, TOP + 3.2), (135, TOP + 2.0), (138, TOP - .6))], 1.35, 10), CR, tag="rack", uv=.9, hard=60)
    for y in (-30, 14, 58, 100): g.add("body", cyl((s * 13.4, y, TOP - 1.6), 1.3, 4.2, "Z", 10), CR, tag="rack", share="rackpost")

# ------------------------------------------------------------------ front fender: the well of the drum, with a wheel arch
fd = prism(fillet([(61.4, 46.6), (146, 46.6), (149, 30, 8), (150.6, 2, 6), (148, -14, 3), (134, -14), (62, -6, 2)]), -W + .1, W - .1)
cut(fd, cyl((-40, *WC), WR + 3.0, 80, "X", 48), prism(rrect(0, 97, 23.4, 61.0, 2.5), -40, 60, "Z")); g.add("body", fd, BL, bevel=.9, seg=2, tag="fender", uv=1.1)
for s in SIDES:
    p = [(s * (W + .1), WC[0] + (WR + 3.6) * math.cos(rad(a)), WC[1] + (WR + 3.6) * math.sin(rad(a))) for a in np.linspace(32, 134, 24)]; g.add("body", drag(p, fillet([(-1.5, -1.0), (1.5, -1.0), (1.5, .6, .6), (-1.5, .6, .6)]), up=(s, 0, 0)), CR, tag="arch", uv=.95)
    for y, z in ((-78, 42.0), (56, 38)): g.add("body", bolt((s * 14.0, y, z), (s, 0, 0), 6.4, 1.6, "slot", 14), SB, share="sb", tag="screw", uv=.9)
    g.add("body", pin((s * 14.0, 28, 41), (s, 0, 0), 4.4, .5), ST, share="pn", tag="pin")
g.add("body", tube((0, 96, BORE), 11.2, 5.2, 14, "Y", 32, .6), SB, tag="ext", uv=.6)

# ------------------------------------------------------------------ hood with three portholes a side; grille, lamps, bumper
def hoop(y, w, z0, z1, rb=5.0, rt=8.0):
    """Rounded section at y; always the same number of points."""
    o = []
    for cx, cz, r, a0 in ((w - rb, z0 + rb, rb, -90), (w - rt, z1 - rt, rt, 0), (-(w - rt), z1 - rt, rt, 90), (-(w - rb), z0 + rb, rb, 180)): o += [(cx + r * math.cos(rad(a0 + 18 * k)), y, cz + r * math.sin(rad(a0 + 18 * k))) for k in range(6)]
    return o
ST_ = [(146.6, W, 37.0, 86.0), (152, W + .2, 36.4, 85.6), (200, W, 36.8, 83.2), (240, W - .4, 37.4, 80.6), (258, W - 1.0, 38.0, 78.8), (262, W - 2.4, 39.2, 77.2)]
hd = loft([hoop(*q) for q in ST_][::-1]); cut(hd, loft([hoop(y + (-9 if k == 0 else 9 if k == 5 else 0), w - 2.6, a + 2.6, b - 2.6, 3.4, 6.2) for k, (y, w, a, b) in enumerate(ST_)][::-1]))
PH = (170, 188, 206); cut(hd, *[cyl((-40, y, BORE), 5.2, 80, "X", 24) for y in PH]); g.add("body", hd, BL, bevel=.5, tag="hood", uv=1.1)
for s in SIDES:
    for y in PH: g.add("body", place(lathe([(-1.6, 5.0), (-1.6, 6.4), (.9, 6.9), (1.5, 6.4), (1.5, 5.6), (.9, 5.0)], axis="Z", seg=20, closed=True), (s * (W + .05), y, BORE), (s, 0, 0)), CR, tag="porthole", share="ph", uv=1.0)
    g.add("body", drag([(s * (W + .1 - .35 * max(0, (y - 200) / 58)), y, 52.0 + (y - 152) * .010) for y in np.linspace(152, 256, 8)], fillet([(-1.2, -1.0), (1.2, -1.0), (1.2, .5, .5), (-1.2, .5, .5)]), up=(s, 0, 0)), CR, tag="stripe", uv=.95)
g.add("body", drag([(0, y, z) for y, z in ((151, 85.7), (200, 83.2), (240, 80.6), (253, 79.6))], fillet([(-1.6, -1.2), (1.6, -1.2), (1.0, .9, .5), (-1.0, .9, .5)])), CR, tag="stripe", uv=.95)
gl = prism([(x, z) for x, _, z in hoop(0, W - 2.8, 39.6, 76.8, 4.6, 7.6)], 259, 264, "Y"); cut(gl, cyl((0, 250, BORE), 9.6, 30, "Y", 30), *[box((0, 264, z), (2 * W - 9, 4.4, 1.5)) for z in np.arange(56.4, 75.5, 3.0)], *[cyl((s * 9.2, 260.8, 47.8), 5.7, 9, "Y", 26) for s in SIDES]); g.add("body", gl, CR, bevel=.35, tag="grille", uv=1.0)
for s in SIDES:
    g.add("body", lathe([(260.4, 5.4), (260.4, 5.9), (264.6, 6.3), (265.6, 5.9), (265.6, 5.1), (264.4, 4.7)], (s * 9.2, 0, 47.8), seg=26, closed=True), CR, tag="lamp", share="lampring"); g.add("body", lathe([(260.6, 0), (260.6, 5.2), (264.0, 5.0), (265.8, 3.0), (266.3, 0)], (s * 9.2, 0, 47.8), seg=22), "lampglass", tag="lamp", share="lampglass", uv=1.1)
bp = drag(spline([(-19.4, 253, 41.0), (-19.0, 261, 41.0), (-15.5, 267.6, 41.0), (0, 269.2, 41.0), (15.5, 267.6, 41.0), (19.0, 261, 41.0), (19.4, 253, 41.0)], 3.4), fillet([(-1.0, -3.6, .8), (1.3, -2.6, .8), (1.7, 0, 2), (1.3, 2.6, .8), (-1.0, 3.6, .8)])); g.add("body", bp, CR, tag="bumper", uv=1.0)
for s in SIDES: g.add("body", prism(fillet([(s * 6.2, 36.4, 1.2), (s * 9.6, 36.4, 1.2), (s * 9.6, 46.0, 1.2), (s * 6.2, 46.0, 1.2)]), 266.6, 271.6, "Y"), "rubber", bevel=.8, seg=2, tag="guardhorn", share="horn")
for i, r in enumerate(rail(196, 250, (0, 0, 38.2), (0, 0, -1), width=19)): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.0)

# ------------------------------------------------------------------ barrel and tailpipe
g.add("body", lathe([(0, 0), (0, 16.0), (5, 16.0), (6, 9.0), (150, 9.0), (152, 8.2), (156, 8.2), (156, 0)], (0, 142, BORE), seg=28), "gunbarrel", tag="barrel", uv=.75)
tp = lathe([(292, 8.0), (292, 9.6), (294, 10.4), (299, 10.4), (303, 12.4), (331, 13.0), (333.4, 13.7), (335.0, 13.3), (335.2, 12.4), (333.0, 11.6), (306, 11.0), (304, 5.0), (300, 4.6), (296, 4.6), (296, 8.0)], (0, 0, BORE), seg=36, closed=True); g.add("body", tp, "tailpipe", tag="muzzle", uv=1.05)
g.add("body", lathe([(295.4, 10.3), (295.4, 11.6), (300.4, 11.6), (300.4, 10.3)], (0, 0, BORE), seg=32, closed=True), "zinc_plate", bevel=.3, tag="clamp", uv=.9)
g.add("body", box((0, 298, BORE - 13.4), (6.4, 5.0, 5.4)), "zinc_plate", bevel=.6, tag="clamp"); g.add("body", bolt((3.2, 298, BORE - 14.0), (1, 0, 0), 4.4, 1.8, "hex", 6), SB, tag="clamp")

# ------------------------------------------------------------------ tailgate: this is what the player looks at
g.add("body", prism(sym([(0, 45.4), (W - .8, 45.4, 2.0), (W - .8, 70.4, 1.6), (13.0, TOP - 2.2, 2.6), (0, TOP - 1.0)]), -90.4, -85, "Y"), BL, bevel=1.0, seg=2, tag="tailgate", uv=1.25)
fw = prism(fillet([(-11.6, 73.2, 2), (11.6, 73.2, 2), (9.8, 84.4, 2.4), (-9.8, 84.4, 2.4)]), -91.6, -89, "Y"); cut(fw, prism(fillet([(-10.0, 74.8, 1.2), (10.0, 74.8, 1.2), (8.5, 82.9, 1.6), (-8.5, 82.9, 1.6)]), -99, -80, "Y")); g.add("body", fw, CR, bevel=.35, tag="trim", uv=1.1); g.add("body", prism(fillet([(-10.4, 74.4, 1.2), (10.4, 74.4, 1.2), (8.8, 83.3, 1.6), (-8.8, 83.3, 1.6)]), -91.0, -89, "Y"), "carglass", tag="glass", uv=1.1)
g.add("body", prism(fillet([(-10.6, 53.4, .6), (10.6, 53.4, .6), (10.6, 71.4, .6), (-10.6, 71.4, .6)]), -91.0, -89, "Y"), "vinylwood", tag="vinyl", uv=1.2, wrap=(0, -90, 62, 1, 0, 0))
g.add("body", prism(fillet([(-8.6, 56.2, .8), (8.6, 56.2, .8), (8.6, 65.2, .8), (-8.6, 65.2, .8)]), -91.9, -90.4, "Y"), "platewhite", bevel=.3, tag="plate", uv=1.5)
for s in SIDES:
    g.add("body", prism(fillet([(s * 11.4, 53.4, 1.2), (s * 15.8, 53.4, 1.2), (s * 15.8, 70.0, 1.2), (s * 11.4, 70.0, 1.2)]), -91.4, -89, "Y"), CR, bevel=.3, tag="lamp", share="tailrim", uv=1.1)
    for z0, z1, m in ((54.3, 61.4, "lensred"), (62.0, 65.4, "lensamber"), (66.0, 69.1, "lensred")): g.add("body", prism(fillet([(s * 12.1, z0, .8), (s * 15.1, z0, .8), (s * 15.1, z1, .8), (s * 12.1, z1, .8)]), -92.8, -90.6, "Y"), m, bevel=.6, seg=2, tag="lens", share=f"tail{z0}", uv=1.2)
g.add("body", drag(spline([(-18.6, -84, 48.6), (-18.0, -92, 48.6), (-14, -95.6, 48.6), (0, -96.4, 48.6), (14, -95.6, 48.6), (18.0, -92, 48.6), (18.6, -84, 48.6)], 3.4), fillet([(-1.7, 0, 2), (-1.3, -2.8, .8), (1.0, -3.6, .8), (1.0, 3.6, .8), (-1.3, 2.8, .8)])), CR, tag="bumper", uv=1.1)

# ------------------------------------------------------------------ stock: headrest on two posts
pr = [(-216, 0), (-216, 3.5)]
for j in range(5): t = -188 + 13 * j; pr += [(t, 3.5), (t + .9, 2.7), (t + 2.4, 2.7), (t + 3.3, 3.5)]
for s in SIDES: g.add("body", lathe([*pr, (-88, 3.5), (-88, 0)], (s * 10.2, 0, 43.0), seg=12), CR, tag="post", share="post", uv=.85)
g.add("body", prism(fillet([(-15.4, 36.6, 3), (15.4, 36.6, 3), (15.4, 49.4, 3), (-15.4, 49.4, 3)]), -102, -84, "Y"), ST, bevel=1.0, seg=2, tag="yoke", uv=.95); g.add("body", box((0, -99, 50.4), (9, 8, 3)), "bakelite", bevel=.8, seg=2, tag="yoke")
YB = -248.0; q = s_box((-16.4, YB + 1, -20), (16.4, -205, 98), 10)
def cush(p): z, y = p[:, 2], p[:, 1]; b = 1.7 * np.sin(np.clip((z + 14) / 106, 0, 1) * np.pi * 6) ** 2 * np.clip((12.5 - np.abs(p[:, 0])) / 3, 0, 1); return q(p) - 1.0 * np.sin(np.clip((z + 20) / 118, 0, 1) * np.pi) + b * .9
mold(g, "body", cush, (-20, YB - 3, -24), (20, -200, 102), "seatvinyl", vox=1.25, tris=1900, tag="headrest", uv=.95)
for y in (-212.0, YB + 6.5): c = [(16.9 * math.copysign(abs(math.cos(rad(a))) ** .28, math.cos(rad(a))), y, 39 + 59.6 * math.copysign(abs(math.sin(rad(a))) ** .16, math.sin(rad(a)))) for a in range(0, 360, 10)]; g.add("body", sweep(c, 1.25, 7, closed=True), "piping", tag="piping", uv=.8, hard=60)

# ------------------------------------------------------------------ grip in seat vinyl, guard, trigger, controls
A, B = np.array((0, 12, 40.0)), np.array((0, -25, -64.0)); gw = (B - A) / np.linalg.norm(B - A); gr = s_grip(tuple(A), tuple(B), [(0, 25, 29, 14.2), (.14, 21.4, 26.4, 13.8), (.28, 21.0, 25.4, 14.6), (.45, 22.6, 25.4, 15.6), (.62, 23.2, 25.0, 15.6), (.8, 23.2, 25.6, 15.0), (.93, 25.0, 27.0, 15.2), (1, 25.6, 27.6, 15.4)], 2.6, 3.4, soft=11)
def tuck(p): t = (p - A) @ gw; f = p[:, 1] - (A[1] + t * gw[1]); k = f / 7.6 + .5; m = np.clip((t - 18) / 6, 0, 1) * np.clip((101 - t) / 6, 0, 1) * np.clip((np.abs(p[:, 0]) - 8) / 3, 0, 1); return gr(p) + 2.0 * np.abs(np.cos(np.pi * k)) ** 7 * m
mold(g, "body", s_sub(tuck, s_box((-12.6, -70, 28.0), (12.6, 60, 90), .5), k=.8), (-19, -64, -72), (19, 46, 42), "seatvinyl", vox=.95, tris=2300, tag="grip", uv=1.0)
se = lambda v, r: r * math.copysign(abs(v) ** (2 / 2.9), v); fw_ = np.array((0, gw[2], -gw[1])) * -1.0; gc = A + gw * (np.linalg.norm(B - A) * .950)
g.add("body", sweep([tuple(gc + np.array((se(math.cos(rad(a)), 15.5), 0, 0)) + fw_ * (se(math.sin(rad(a)), 25.4) - .9)) for a in range(0, 360, 12)], 1.25, 7, closed=True), "piping", tag="piping", uv=.8, hard=60)
gd = prism(fillet([(13, 30), (16, 5, 9), (28, -7, 9), (55, -7, 9), (65, 3, 8), (65, 31), (59, 31), (58.6, 7, 6), (52, -1.8, 7), (31, -1.8, 7), (21.6, 8, 7), (19, 30)]), -5.6, 5.6); g.add("body", gd, PK, bevel=1.3, seg=2, tag="guard", uv=1.05)
tr = prism(fillet([(34.6, 36), (43, 36), (44.0, 25.4, 5), (40.6, 16, 9), (43.6, 4.4, 2), (40.4, 2.4, 1.5), (35.0, 12, 7), (34.2, 25.4, 6)]), -3.6, 3.6); g.add("trigger", tr, CR, bevel=1.0, seg=2, tag="trigger", uv=1.1)
for s in SIDES:
    g.add("body", place(lathe([(-1, 0), (-1, 6.4), (2.2, 6.4), (2.8, 5.8), (2.8, 0)], axis="Z", seg=22), (s * 14.0, 6, 38.4), (s, 0, 0)), ST, tag="ctl", share="hub"); lv = prism(fillet([(-3.6, -3.6, 2), (3.6, -3.6, 2), (3.0, 15, 2.6), (-3.0, 15, 2.6)]), 0, 2.8, "Z"); cut(lv, *[box((0, 7 + 2.8 * k, 3.2), (12, 1.2, 1.4)) for k in range(3)]); g.add("body", place(lv, (s * 16.4, 6, 38.4), (s, 0, 0), (0, -.97, .24)), ST, bevel=.4, tag="ctl"); g.add("body", bolt((s * 19.2, 6, 38.4), (s, 0, 0), 4.6, .5, "slot", 12), SB, share="cs", tag="ctl")
g.add("body", prism(fillet([(46.6, 15.5, 2.5), (61.0, 15.5, 2.5), (61.0, 33.5, 2), (59.6, 38.4, 2), (48.0, 38.4, 2), (46.6, 33.5, 2)]), -19.8, -13.8), "cuplid", bevel=1.1, seg=2, tag="buckle", uv=1.1)          # magazine release: the buckle of a seat belt
g.add("body", prism(rr(48.5, 25.6, 59.1, 35.4, 1.6), -21.4, -18.6), "lamp_red", bevel=.8, seg=2, tag="press", uv=1.3); g.add("body", prism(rr(49.4, 17.6, 58.2, 22.0, 1.0), -20.3, -18.6), SB, bevel=.3, tag="buckle")

# ------------------------------------------------------------------ bolt with a window crank
bb = lathe([(0, 0), (0, 9.6), (1, 11.0), (84, 11.0), (85, 10.0), (85, 0)], (0, 8, BORE), seg=34); cut(bb, box((11, 62, BORE + 2), (3, 34, 6)), box((0, 8, BORE + 11.2), (10, 20, 6))); g.add("bolt", bb, SB, tag="bolt", uv=1.0); g.add("bolt", box((10.0, 70, BORE + 2), (2.6, 36, 4.6)), ST, bevel=.4, tag="bolt")
g.add("bolt", box((-12.8, 101.4, 77.0), (17.0, 7.0, 5.2)), ST, bevel=.5, tag="handle"); g.add("bolt", box((-8.2, 95, 76.0), (6.4, 16, 5.0)), ST, bevel=.4, tag="handle", uv=.6)
g.add("bolt", place(lathe([(-1, 0), (-1, 7.0), (1.8, 7.0), (3.4, 5.6), (4.0, 3.2), (4.2, 0)], axis="Z", seg=26), (-20.6, 101.4, 77.0), (-1, 0, 0)), CR, tag="crank", uv=1.1)
arm = [(-23.0, 101.4, 77.0), (-24.2, 106, 74.6), (-25.4, 113, 70.4), (-26.0, 120, 65.6), (-26.0, 124.6, 62.4)]; g.add("bolt", drag(arm, fillet([(-3.2, -1.3, .8), (3.2, -1.3, .8), (3.2, 1.1, 1), (-3.2, 1.1, 1)]), up=(-1, 0, 0)), CR, tag="crank", uv=1.1)
g.add("bolt", place(lathe([(-1.6, 0), (-1.6, 4.2), (1.4, 4.2), (2.0, 3.0), (3.4, 3.0), (5.0, 5.2), (10.4, 6.0), (15.4, 5.2), (17.4, 3.2), (17.8, 0)], axis="Z", seg=24), (-26.4, 124.0, 62.8), (-1, 0, .04)), "ivoryknob", tag="knob", uv=1.2)

# ------------------------------------------------------------------ the drum: a spare wheel, 60 rounds
M = "mag"; Yc, Zc = WC; nk = prism(rrect(0, 97, 22.4, 59.6, 2.2), -10, 43, "Z"); cut(nk, prism(rrect(0, 99, 11.6, 46, 1.5), 32, 60, "Z")); g.add(M, nk, ST, bevel=.6, tag="neck", uv=.75)
for s in SIDES: g.add(M, prism([(70, 42), (120, 42), (120, 45), (74, 45)], *((-9.4, -5.4) if s < 0 else (5.4, 9.4))), ST, bevel=.4, tag="neck", uv=.6)
g.add(M, lathe([(0, 0), (0, 4.8), (1.2, 4.8), (1.8, 4.2), (2.8, 4.2), (3.4, 4.9), (19, 4.8), (19, 4.4), (23, 4.2), (27, 2.8), (28.4, 0)], (0, 74, 42.4), seg=16), "brass", tag="round", uv=.8)
half = [(1.3, 43.6), (1.3, WR), (9.0, WR - .2), (9.0, 43.4), (11.4, 43.2), (11.4, WR - .6), (15.4, WR - 1.4), (18.4, WR - 3.6), (20.6, 38.6), (21.2, 34.0), (20.2, 29.6), (17.6, 27.4), (15.4, 27.0)]
ty = lathe([(-t, r) for t, r in reversed(half)] + half, (0, Yc, Zc), "X", 48, closed=True); cut(ty, prism(rrect(0, 97, 23.2, 60.4, 2.0), Zc + 30, 20, "Z")); g.add(M, ty, "tire", tag="tire", uv=1.1, wrap=(0, Yc, Zc, 1, 0, 0))
dk = lathe([(-14.6, 0), (-14.6, 15), (-13.4, 18), (-14.4, 24.4), (-18.2, 26.4), (-19.4, 27.6), (-18.0, 28.6), (18.0, 28.6), (19.4, 27.6), (18.2, 26.4), (14.4, 24.4), (13.4, 18), (14.6, 15), (14.6, 0)], (0, Yc, Zc), "X", 36); cut(dk, *[cyl((-30, Yc + 21.2 * math.cos(rad(36 * k)), Zc + 21.2 * math.sin(rad(36 * k))), 2.3, 60, "X", 14) for k in range(10)]); g.add(M, dk, BL, tag="rim", uv=.95, hard=40, wrap=(0, Yc, Zc, 1, 0, 0))
g.add(M, lathe([(-13, 0), (-13, 26), (13, 26), (13, 0)], (0, Yc, Zc), "X", 20), "brass", tag="inside", uv=.4)
for s in SIDES:
    g.add(M, place(lathe([(13.6, 0), (13.6, 15.4), (15.0, 16.2), (16.6, 15.4), (18.6, 12.8), (19.4, 9.0), (19.2, 7.6), (20.2, 6.4), (21.0, 3.4), (21.2, 0)], axis="Z", seg=36), (0, Yc, Zc), (s, 0, 0), (0, 1, 0)), CR, tag="hubcap", share="hubcap", uv=1.15)
    g.add(M, lathe([(17.6, 27.2), (19.2, 26.2), (20.0, 27.0), (19.8, 28.6), (18.8, 29.2)], (0, Yc, Zc), "X", 36, closed=True) if s > 0 else lathe([(-18.8, 29.2), (-19.8, 28.6), (-20.0, 27.0), (-19.2, 26.2), (-17.6, 27.2)], (0, Yc, Zc), "X", 36, closed=True), CR, tag="beadring", share="beadring", uv=.9)
g.add(M, place(lathe([(0, 0), (0, 1.5), (4, 1.4), (4.2, 1.9), (7.4, 1.9), (8, 1.4), (8, 0)], axis="Z", seg=10), (-16.4, Yc + 23.6 * math.cos(rad(-58)), Zc + 23.6 * math.sin(rad(-58))), (-1, .15, -.2)), "rubber", tag="valve", uv=.9)

# ------------------------------------------------------------------ sights: a mirror with a hole, a winged price tag
def irons(part, mat, fold):
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw); yr, yf, z0, zf = -50.0, 236.0, TOP + 11.0, 85.4
    claw = move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], yr - 8, yr + 8, "Y"), (0, 0, TOP - .4)); P(claw, SD, "claw", bevel=.6); P(bolt((-12.6, yr, TOP + 5), (-1, 0, 0), 6), SD, "cb")
    for s in SIDES: P(prism(stadium(yr, z0 - 1, yr, z0 + 3.4, 3.8), *((-6.6, -4.3) if s < 0 else (4.3, 6.6))), SD, "re", bevel=.4); P(bolt((s * 6.6, yr, z0 + 3.2), (s, 0, 0), 6.0, 1.2, "slot", 12), SB, "rb")
    zm = SIGHT; back = prism(fillet([(-13.6, zm - 9.0, 5), (13.6, zm - 9.0, 5), (15.2, zm + 9.2, 5), (-15.2, zm + 9.2, 5)]), yr - 1.3, yr + 2.7, "Y"); cut(back, prism(fillet([(-12.0, zm - 7.4, 3.6), (12.0, zm - 7.4, 3.6), (13.5, zm + 7.6, 3.6), (-13.5, zm + 7.6, 3.6)]), yr - 9, yr + 9, "Y"))
    g1 = prism([(-12.4, zm - 7.8), (-1.6, zm - 7.8), (-4.2, zm - 5.6), (-6.4, zm - 6.2), (-8.4, zm - 2.0), (-10.0, zm - 2.6), (-12.9, zm + 3.0)], yr - .2, yr + .7, "Y"); g2 = prism([(13.8, zm + 7.9), (4.4, zm + 7.9), (6.6, zm + 6.0), (9.0, zm + 5.6), (10.8, zm + 1.6), (13.0, zm + .6)], yr - .2, yr + .7, "Y")          # what is left of the glass
    stem = lathe([(z0 - 1.4, 0), (z0 - 1.4, 3.8), (z0 + 5.4, 3.8), (z0 + 6.6, 2.0), (zm - 12.4, 1.7), (zm - 11.0, 2.9), (zm - 8.4, 2.9), (zm - 8.4, 0)], (0, yr, 0), "Z", 16); rear = [(back, SD, "mback", dict(bevel=.7, seg=2)), (g1, "carglass", "mg1", dict(uv=1.3)), (g2, "carglass", "mg2", dict(uv=1.3)), (stem, SD, "mstem", {})]
    ba = loft([[(a * math.cos(rad(t)), yf + b * math.sin(rad(t)), z) for t in range(0, 360, 20)] for z, a, b in ((zf - 6, 6.4, 12.5), (zf - 1.6, 6.0, 12.0), (zf + .6, 4.2, 8.6), (zf + 2.6, 2.6, 4.4), (zf + 4.2, 2.0, 2.4))]); P(ba, CR, "obase", hard=60)
    po = prism(fillet([(-1.9, zf + 2, .4), (1.9, zf + 2, .4), (.95, SIGHT - 6, .3), (.70, SIGHT - 2.4, .1), (.70, SIGHT, .1), (-.70, SIGHT, .1), (-.70, SIGHT - 2.4, .1), (-.95, SIGHT - 6, .3)]), yf - 1.3, yf + 1.3, "Y"); tg = prism(fillet([(-4.6, SIGHT - 27, 1.2), (4.6, SIGHT - 27, 1.2), (4.6, SIGHT - 17.4, 1.6), (1.9, SIGHT - 14.0, 1), (-1.9, SIGHT - 14.0, 1), (-4.6, SIGHT - 17.4, 1.6)]), yf - 1.7, yf + 1.7, "Y"); cut(tg, cyl((0, yf - 9, SIGHT - 16.9), 1.1, 20, "Y", 12)); front = [(po, SD, "post", dict(bevel=.2)), (tg, SD, "otag", dict(bevel=.5, seg=2))]
    for s in SIDES:
        wg = prism(fillet([(s * 3.6, SIGHT - 24.0, .6), (s * 7.6, SIGHT - 21.5, 2), (s * 10.6, SIGHT - 14, 3), (s * 12.2, SIGHT - 4, 3), (s * 12.4, SIGHT + 5.4, .5), (s * 10.6, SIGHT + 3.4, .5), (s * 10.2, SIGHT - 1.6, .5), (s * 8.9, SIGHT - 2.6, .4), (s * 8.4, SIGHT - 7.4, .5), (s * 6.8, SIGHT - 8.2, .4), (s * 6.0, SIGHT - 13.4, .6), (s * 3.6, SIGHT - 16.4, .6)]), yf - 1.1, yf + 1.1, "Y"); front.append((wg, SD, f"wing{s}", dict(bevel=.35)))
    front.append((box((0, yf - 1.5, SIGHT - 1.1), (1.5, .7, 2.0)), "paint_orange", "tip", {}))
    if fold: [rot(o, 90, "X", (0, yr, z0 + 3.2)) for o, *_ in rear]; [rot(o, 90, "X", (0, yf, zf + 2.4)) for o, *_ in front]
    for o, m, k, kw in rear + front: P(o, m, k, **{"uv": 1.2, "hard": 60, **kw})
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 336, BORE)); g.socket("suppressor", (0, 291, BORE)); g.socket("eject", (18.2, 54, 69), fwd=(1, -.2, .45)); g.socket("sight", (0, 32, TOP + 9)); g.socket("iron_eye", (0, -174, SIGHT))
g.socket("under", (0, 223, 28.8), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 203, 36)); g.socket("stock", (0, YB, 40)); g.socket("laser", (W + .4, 238, 62), up=(1, 0, 0))
g.emboss("family_size", (-W + .1, 105, 29), "L", 66, 20, -.18, (.62, .62, .60), reach=1.4, only="fender"); g.emboss("family_size", (W - .1, 105, 29), "R", 66, 20, -.18, (.62, .62, .60), reach=1.4, only="fender")
g.label("family_stickers", (-15.4, -59, 78.6), "L", 38, 10.4, reach=3.2, wear=.12, only="glass"); g.label("sixty_on_board", (-15.4, -6, 78.8), "L", 10.6, 10.6, reach=3.2, wear=.1, only="glass"); g.label("license60", (0, -91.9, 60.7), "K", 16.6, 8.4, reach=1.2, wear=.2, only="plate")
g.label("other_gun", (W + .5, -61, 58.0), "R", 40, 11.5, rot=1.5, reach=2.0, wear=.45, only="vinyl"); g.text("9 x 19", (-14.0, -44, 41.4), "L", 2.8, .14, "white", only="lower"); g.text("SER. FS 60 60 60", (14.0, -42, 41.0), "R", 2.6, .14, "white", only="lower"); g.text("OFF", (-14.0, -14.4, 41.4), "L", 2.2, .12, "white", only="lower"); g.text("ONE", (-14.0, 18.2, 38.0), "L", 2.2, .12, "white", only="lower"); g.text("ALL", (-14.0, -7, 32.6), "L", 2.2, .12, (.72, .15, .018), only="lower"); g.text("PRESS", (-21.4, 53.8, 30.4), "L", 2.3, 0, "white", only="press")
g.wear((0, 333, BORE), 30, 1.0, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 203, 40), 64, .6, "smudge"); g.wear((18, 52, 64), 34, .6, "brass"); g.wear((-36, 122, 64), 24, .6); g.wear((0, -226, 96), 44, .5, "smudge"); g.wear((-18, 16, 84), 60, .5); g.wear((0, 100, -84), 40, .5); g.wear((0, 268, 42), 34, .7)
g.extra.update(hidden=["irons_down"], mid=(0, 60, 40), hold=dict(pos=(.070, .180, -.150), yaw=1.7, pitch=1.2, roll=-1.0))
done(g, cams=((-105, -300, 215), (0, -190, 155)))
