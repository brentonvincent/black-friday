"""Overstock - light machine gun. Theme: a warehouse that ordered far too much. The fore-end is a pallet with its three blocks, tied down with green strapping; the barrel runs through the openings for the forks.
The magazine is a stack of three cartons in stretch film on a small pallet of its own, badly stacked. Receiver and stock come from a pallet jack: orange enamel, tow bar, handle loop, release lever; its load rollers
are the feet of the bipod. Two fork tines at the muzzle. The sights are hammered together: a washer on a flat bar, three nails. 60 rounds, bolt travels 72 mm, ball knob on the left."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BORE, TOP = 72.0, 98.0
SIGHT = TOP + RAIL_H + 38.0
g = Gun("wpn_lightmg"); IR = "wpn_lightmg_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("trigger", (0, 41, 34)); g.part("irons_down", (0, 0, 0), socket=False)
OR, SD, ST, SB, PK, WD = "jackorange", "steel_dark", "steel_hard", "steel_bright", "steel_worn", "pallet"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
rng = np.random.default_rng(12)

# ------------------------------------------------------------------ receiver: folded plate in jack orange, long pressed ribs, dark trigger housing below
W = 18.4
up = prism(sym([(0, 49), (W, 49, 1.2), (W, 86, 5), (13.4, TOP, 2.4), (0, TOP)]), -92, 146, "Y")
cut(up, cyl((0, -76, BORE), 12.0, 240, "Y", 34), prism(fillet([(20, 64.4, 2.5), (92, 64.4, 2.5), (92, 83, 4), (20, 83, 4)]), 4, 30), prism(stadium(28, 81.4, 110, 81.4, 3.3, 5), -30, -4))
for s in (-1, 1): cut(up, prism(stadium(-78, 59, 12 if s < 0 else 6, 59, 4.2, 6), *((-30, -W + 1.5) if s < 0 else (W - 1.5, 30))), prism(stadium(-78, 72.5, 12 if s < 0 else 6, 72.5, 4.2, 6), *((-30, -W + 1.5) if s < 0 else (W - 1.5, 30))) if s > 0 else prism(stadium(116, 59, 134, 59, 4.2, 6), -30, -W + 1.5))
g.add("body", up, OR, bevel=.9, seg=2, tag="upper", uv=1.15)
g.add("body", prism(fillet([(-15.6, 45, 3), (15.6, 45, 3), (15.6, 93, 4), (-15.6, 93, 4)]), -97, -91, "Y"), ST, bevel=1.0, tag="rearplate", uv=.9)
for x in (-11.2, 11.2):
    for z in (49.6, 88.4): g.add("body", bolt((x, -97, z), (0, -1, 0), 6.2, 2.4, "hex", 6), SB, share="rp", tag="hexbolt", uv=.9)
lo = prism(fillet([(-90, 49.8), (68, 49.8), (68, 30, 2), (54, 29, 3), (14, 29, 4), (-20, 30, 8), (-70, 38, 12), (-90, 41, 3)]), -14.4, 14.4); cut(lo, box((0, 41, 30), (8.6, 25, 44))); g.add("body", lo, PK, bevel=.9, seg=2, tag="lower", uv=1.05)
mw = prism(fillet([(62, 50.4), (143, 50.4), (141, -6, 4), (137, -11, 3), (69.5, -11, 3), (64.5, -5, 4)]), -W + .2, W - .2); fl = loft([[(x, y, -7.0) for x, y in rrect(0, 97, 23.6, 61.6, 2.5)], [(x, y, -20) for x, y in rrect(0, 97, 33, 71, 5)]])
cut(mw, prism(rrect(0, 97, 23.6, 61.6, 2.5), -40, 60, "Z"), fl)
for s in (-1, 1): cut(mw, *[prism(stadium(86 + 13 * k, 6, 88 + 13 * k, 34, 2.6, 5), *((-30, -W + 1.6) if s < 0 else (W - 1.6, 30))) for k in range(3)])
g.add("body", mw, PK, bevel=.9, seg=2, tag="well", uv=1.05)
for i, r in enumerate(rail(-64, 138, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.1 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
pf = prism(fillet([(15.6, 61.4, 3), (96.4, 61.4, 3), (96.4, 86, 5), (15.6, 86, 5)]), W - .6, W + 1.3); cut(pf, prism(fillet([(20, 64.4, 2.5), (92, 64.4, 2.5), (92, 83, 4), (20, 83, 4)]), 4, 40)); g.add("body", pf, ST, bevel=.4, tag="port", uv=1.0)
g.add("body", prism([(W - .4, 3), (W + 9, 9), (W + 9, 12.4), (W - .4, 15)], 65, 84, "Z"), ST, bevel=.7, tag="deflector")
for s in (-1, 1):
    for y, z in ((-84, 45), (130, 44)): g.add("body", bolt((s * (14.4 if y < 0 else W - .2), y, z), (s, 0, 0), 7.0, 2.0, "hex", 6), SB, share="sb", tag="hexbolt", uv=.9)
    g.add("body", pin((s * 14.4, 26, 44), (s, 0, 0), 4.6, .5), ST, share="pn", tag="pin")
g.add("body", tube((0, 98, BORE), 11.8, 5.8, 14, "Y", 32, .6), SB, tag="ext", uv=.6)

# ------------------------------------------------------------------ the pallet: cross boards on top, three blocks, three boards below; the barrel goes where the forks would
def board(lo, hi, axis, yaw=0.0, bevel=.55, uv=1.1, tag="board"):
    b = box2(lo, hi); c = [(a + b_) / 2 for a, b_ in zip(lo, hi)]; rot(b, yaw, "Z", c); g.add("body", b, WD, bevel=bevel, tag=tag, uv=uv, wrap=(*c, *axis))
Y0, YE = 149.0, 331.0; SL = [Y0 + 9.6 + k * (YE - Y0 - 19.2) / 6 for k in range(7)]
for k, y in enumerate(SL): w = 9.0 + rng.uniform(-.7, .5); dx = rng.uniform(-.9, .9); z = rng.uniform(-.3, .3); board((-22.6 + dx, y - w, 85.0 + z), (22.6 + dx, y + w, 91.8 + z), X, rng.uniform(-.9, .9))
for j, x in enumerate((-15.4, 0.0, 15.4)): board((x - 6.5, Y0 + rng.uniform(-1, .5), 50.0), (x + 6.5, YE + rng.uniform(-.5, 1), 56.6), Y, rng.uniform(-.25, .25))
for y in (Y0 + 14, (Y0 + YE) / 2, YE - 14):
    b = box((0, y, 70.9), (41.4, 27.4, 28.4)); cut(b, cyl((0, y - 20, BORE), 12.8, 40, "Y", 26)); g.add("body", b, WD, bevel=.7, tag="block", uv=1.05, wrap=(0, y, 70, 0, 1, 0))
for k, y in enumerate(SL):
    for x in (-15.6, 15.6): a, b = rng.uniform(-1.6, 1.6, 2); g.extra.setdefault("nails", []).append((round(float(x + a), 2), round(float(y + b), 2), 91.8)); g.add("body", place(lathe([(-.4, 0), (-.4, 2.0), (.35, 2.0), (.6, 1.6), (.6, 0)], axis="Z", seg=10), (x + a, y + b, 91.9), (rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1)), "nailhead", tag="nail", share="nail")
def strap(y, seal_z, tail=1):
    """Green strapping pulled round everything, a steel seal crimped on the left, the rest cut off by hand."""
    q = [(x, z) for x, z in fillet([(-23.4, 49.4, 1.6), (23.4, 49.4, 1.6), (23.4, 92.5, 1.6), (-23.4, 92.5, 1.6)])]; n = len(q); o = [(x + math.copysign(.75, x), z + math.copysign(.75, z - 71)) for x, z in q]; L = [[(x, y + e, z) for x, z in p] for p, e in ((q, -4.6), (o, -4.6), (o, 4.6), (q, 4.6))]
    g.add("body", _ob([p for l in L for p in l], [[i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j] for i in range(4) for j in range(n)]), "strapgreen", tag="strap", uv=1.0, hard=40)
    g.add("body", box((-24.7, y, seal_z), (1.9, 10.6, 13)), "zinc_plate", bevel=.45, tag="seal", share="seal", uv=1.2)
    if tail: g.add("body", drag(spline([(-24.6, y + .4, seal_z - 5), (-25.4, y + .8, seal_z - 11), (-28.6, y + 1.4, seal_z - 17), (-33.0, y + 2.0, seal_z - 19.5)], 4), [(-4.3, -.35), (4.3, -.35), (4.3, .35), (-4.3, .35)], up=(-1, 0, 0)), "strapgreen", tag="strap", uv=1.0)
strap(203.5, 74); strap(276.5, 70, 0)
fp = prism(fillet([(-21, 50.4, 3), (21, 50.4, 3), (21, 91, 3), (-21, 91, 3)]), YE + .6, YE + 5.4, "Y"); cut(fp, *[cyl((x, YE - 5, z), 2.6, 20, "Y", 12) for x in (-15, 15) for z in (56, 85.4)]); g.add("body", fp, ST, bevel=1.0, tag="frontplate", uv=1.0)

# ------------------------------------------------------------------ barrel, gas block, bipod on load rollers
g.add("body", lathe([(0, 0), (0, 17.4), (5, 17.4), (6, 12.4), (188, 12.4), (190, 11.4), (192, 10.6), (330, 9.8), (332, 9.0), (336, 9.0), (336, 0)], (0, 143, BORE), seg=32), "gunbarrel", tag="barrel", uv=.75)
for k in range(9): g.add("body", tube((0, 348 + 11.4 * k, BORE), 13.6, 9.6, 3.6, "Y", 28, .5), "gunbarrel", tag="fins", share="fin", uv=.75) if k > 1 else None      # cooling rings
gb = prism(sym([(0, 49), (9.6, 49, 3), (12.6, 56, 3), (13.4, 66, 4), (13.4, 79, 5), (7, 86.4, 3), (0, 86.4)]), 338, 362, "Y"); g.add("body", gb, ST, bevel=1.0, seg=2, tag="gasblock"); g.add("body", hexbar((0, 361, 57), 10, 6, "Y"), SB, bevel=.6, tag="gas")
g.add("body", cyl((-19, 350, 50.6), 3.2, 38, "X", 14, .5), SB, tag="bipod", uv=.8)
for s in (-1, 1):
    a, b = np.array((s * 14.6, 348, 50.4)), np.array((s * 13.8, 474, 47.6)); lg = drag([tuple(a), tuple((a + b) / 2), tuple(b)], fillet([(-2.6, -5.2, 1), (2.6, -5.2, 1), (2.6, 5.2, 1), (-2.6, 5.2, 1)]), up=(0, 0, 1)); cut(lg, *[prism(stadium(372 + 32 * k, 49.2, 384 + 32 * k, 48.9, 2.2, 5), -40, 40) for k in range(3)]); g.add("body", lg, OR, bevel=.5, tag="leg", uv=1.0)
    for d in (-6.9, 6.9): g.add("body", prism(fillet([(468, 42.6, 2), (490, 41.4, 5), (490, 52.6, 5), (468, 53.4, 2)]), *sorted((s * 14 + d - 1.0, s * 14 + d + 1.0))), ST, bevel=.3, tag="clevis", share="clevis")
    g.add("body", lathe([(-5.4, 0), (-5.4, 9.8), (-4.6, 10.8), (4.6, 10.8), (5.4, 9.8), (5.4, 0)], (s * 14, 484, 47), "X", 26), "roller", tag="roller", share="roller", uv=1.1)
    for d in (-1, 1): g.add("body", bolt((s * 14 + d * 7.9, 484, 47), (d, 0, 0), 6.4, 2.0, "hex", 6), SB, share="ax", tag="roller")

# ------------------------------------------------------------------ muzzle: carriage plate and two forks
mz = lathe([(0, 4.8), (0, 11.0), (1.0, 12.2), (13, 12.2), (14, 11.2), (14, 4.8)], (0, 474, BORE), seg=30, closed=True); g.add("body", mz, ST, tag="muzzle", uv=1.0)
pl = prism(fillet([(-9.4, 63.6, 1), (9.4, 63.6, 1), (9.4, 80.6, 1), (-9.4, 80.6, 1)]), 487, 491.6, "Y"); cut(pl, cyl((0, 480, BORE), 4.8, 30, "Y", 20)); g.add("body", pl, SB, bevel=.4, tag="carriage", uv=1.1)
for s in (-1, 1):
    fk = prism(fillet([(488, 63.4), (491.8, 63.4), (522, 63.6), (526.5, 64.6, .5), (526, 65.6, .6), (520, 66.4, 8), (494.4, 66.6, 2.4), (491.8, 69, 2), (491.8, 80), (488, 80)]), *sorted((s * 3.8, s * 9.0))); g.add("body", fk, "cutsteel", bevel=.4, tag="fork", uv=1.3)
    g.add("body", cyl((s * 7.2, 491, 79.0), 1.9, 27, "Y", 12, .5), SB, tag="mast", share="mast", uv=1.0)
g.add("body", box((0, 509, 79.0), (16.4, 3.0, 2.6)), SB, bevel=.4, tag="mast")

# ------------------------------------------------------------------ stock: tow bar, handle loop with rubber, release lever
tb = prism(sym([(0, 50), (11.6, 50, 3), (11.6, 84, 3), (0, 84)]), -152, -96, "Y"); cut(tb, prism(stadium(-140, 67, -108, 67, 6.4, 6), -40, 40)); g.add("body", tb, OR, bevel=.9, seg=2, tag="towbar", uv=1.05)
LP = [(-148, 75), (-172, 83), (-206, 91.6), (-248, 93.6), (-264, 86), (-270, 68), (-270.6, 34), (-270, 4), (-263, -13), (-248, -20), (-226, -13), (-184, 22), (-148, 57)]
g.add("body", sweep(spline([(0, y, z) for y, z in LP], 8.5), 6.9, 14), OR, tag="loop", uv=1.0, hard=64)
for y, z in ((-151, 75), (-151, 58)): g.add("body", lathe([(0, 0), (0, 9.4), (1, 10.2), (4.4, 10.2), (5.4, 9.4), (5.4, 0)], (0, y - 4.4, z), seg=22), ST, tag="collar", uv=.8)
sl = []
for k in range(8): t = 73 - 8.9 * k; sl += [(-t, 9.0), (-t + 1.1, 11.0), (-t + 6.4, 11.0), (-t + 7.5, 9.0)]
g.add("body", place(lathe([(sl[0][0], 6.9), *sl, (sl[-1][0], 6.9)], axis="Z", seg=20, closed=True), (0, -270.6, 0), (0, 0, -1)), "rubber", tag="pad", uv=.9)
ck = sweep([(0, y, z) for y, z in ((-184, 86.4), (-196, 89.4), (-208, 91.9), (-222, 93.3), (-236, 93.9), (-246, 93.7))], 9.6, 16); g.add("body", ck, "foam_grip", tag="cheek", uv=.8)
g.add("body", prism(fillet([(-150, 63, 1), (-164, 62.4, 3), (-200, 54, 6), (-204, 57.4, 2), (-166, 69, 6), (-150, 69.6, 1)]), -3.4, 3.4), ST, bevel=.8, seg=2, tag="lever", uv=1.0); g.add("body", lathe([(-7.4, 0), (-7.0, 3.2), (-4.6, 6.0), (0, 7.4), (4.6, 6.0), (7.0, 3.2), (7.4, 0)], (0, -207, 54), "X", 18), "bakelite", tag="leverknob", uv=.9)

# ------------------------------------------------------------------ grip, guard, trigger, controls
gr = s_grip((0, 13, 42), (0, -25, -64), [(0, 25, 29, 14.4), (.14, 21.4, 26.4, 13.8), (.28, 20.8, 25.0, 14.2), (.45, 22.8, 25.0, 15.3), (.62, 23.2, 25.0, 15.3), (.8, 23.2, 25.6, 14.9), (.93, 25.0, 27.0, 15.3), (1, 25.6, 27.6, 15.6)], 2.6, 3.4, soft=11)
def ribbed(p): w = np.array((0, -38, -106.0)); w = w / np.linalg.norm(w); t = (p - np.array((0, 13, 42))) @ w; k = t / 9.2; q = np.abs(k - np.floor(k) - .5) * 2; m = np.clip((t - 22) / 5, 0, 1) * np.clip((100 - t) / 5, 0, 1) * np.clip((p[:, 1] - (13 - 38 * t / 112.6) - 2) / 8, 0, 1); return gr(p) + 1.5 * np.clip((q - .5) / .3, 0, 1) * m
mold(g, "body", s_sub(ribbed, s_box((-12.8, -70, 29.6), (12.8, 60, 90), .5), k=.8), (-19, -62, -70), (19, 44, 44), "rubber", vox=1.0, tris=2500, tag="grip", uv=1.0)
gd = prism(fillet([(13, 30), (16, 5, 9), (28, -7, 9), (57, -7, 9), (68, 3, 8), (68, 30), (62, 30), (61.6, 7, 6), (54, -1.8, 7), (31, -1.8, 7), (21.6, 8, 7), (19, 30)]), -5.8, 5.8); g.add("body", gd, PK, bevel=1.3, seg=2, tag="guard", uv=1.05)
tr = prism(fillet([(35.6, 38), (44, 38), (45.0, 27, 5), (41.6, 17, 9), (44.6, 5.0, 2), (41.4, 3.0, 1.5), (36.0, 12.6, 7), (35.2, 27, 6)]), -3.6, 3.6); g.add("trigger", tr, SB, bevel=1.0, seg=2, tag="trigger", uv=1.1)
for s in (-1, 1):
    g.add("body", place(lathe([(-1, 0), (-1, 6.6), (2.2, 6.6), (2.8, 6.0), (2.8, 0)], axis="Z", seg=22), (s * 14.4, 8, 40), (s, 0, 0)), ST, tag="ctl", share="hub"); lv = prism(fillet([(-3.8, -3.8, 2), (3.8, -3.8, 2), (3.2, 17, 2.8), (-3.2, 17, 2.8)]), 0, 2.8, "Z"); cut(lv, *[box((0, 9 + 2.8 * k, 3.2), (12, 1.2, 1.4)) for k in range(3)])
    g.add("body", place(lv, (s * 16.8, 8, 40), (s, 0, 0), (0, -.95, .30)), ST, bevel=.4, tag="ctl"); g.add("body", bolt((s * 19.6, 8, 40), (s, 0, 0), 4.6, .5, "slot", 12), SB, share="cs", tag="ctl")
rl = prism(fillet([(53.6, 18, 2), (62.6, 18, 2), (62.6, 28, 1), (61, 31, 1), (61, 40, 2), (47, 40, 2), (47, 33, 2), (53.6, 31, 1)]), -20.0, -14.0); cut(rl, *[box((-20.4, 53, 33.8 + 2.1 * k), (1.6, 30, .9)) for k in range(3)]); g.add("body", rl, ST, bevel=.5, tag="ctl")

# ------------------------------------------------------------------ bolt with the ball knob of a fork-lift's steering wheel
bb = lathe([(0, 0), (0, 10.0), (1, 11.4), (86, 11.4), (87, 10.4), (87, 0)], (0, 10, BORE), seg=34); cut(bb, box((11, 66, BORE + 2), (3, 34, 6)), box((0, 10, BORE + 11.6), (10, 20, 6))); g.add("bolt", bb, SB, tag="bolt", uv=1.0); g.add("bolt", box((10.4, 74, BORE + 2), (2.6, 36, 4.6)), ST, bevel=.4, tag="bolt")
g.add("bolt", box((-14.6, 105.4, 81.4), (18.6, 7.4, 5.6)), ST, bevel=.5, tag="handle"); g.add("bolt", box((-8.6, 98, 80.4), (6.4, 16, 5.0)), ST, bevel=.4, tag="handle", uv=.6); g.add("bolt", cyl((-32, 105.4, 81.6), 3.0, 12, "X", 14, .3), SB, tag="handle")
g.add("bolt", place(lathe([(0, 0), (0, 4.6), (1.2, 5.4), (3.2, 7.6), (7.0, 10.2), (11.6, 10.9), (15.8, 9.6), (18.6, 6.8), (19.4, 5.4), (19.0, 4.9), (19.0, 0)], axis="Z", seg=26), (-28.4, 105.4, 81.6), (-1, 0, .06)), "bakelite", tag="knob", uv=1.2)
g.add("bolt", place(lathe([(0, 0), (0, 4.9), (.6, 4.7), (.9, 3.4), (1.0, 0)], axis="Z", seg=18), (-47.2, 105.4, 82.7), (-1, 0, .06)), OR, tag="knobcap", uv=1.4)

# ------------------------------------------------------------------ magazine: neck, tray, three cartons that nobody stacked carefully, a pallet
M = "mag"; nk = prism(rrect(0, 97, 22.8, 60.6, 2.2), -13, 47, "Z"); cut(nk, prism(rrect(0, 99, 13, 48, 1.5), 34, 60, "Z")); g.add(M, nk, ST, bevel=.6, tag="neck", uv=.8)
for s in (-1, 1): g.add(M, prism([(70, 45), (122, 45), (122, 48), (74, 48)], *((-10.4, -6.0) if s < 0 else (6.0, 10.4))), ST, bevel=.4, tag="neck", uv=.6)
g.add(M, lathe([(0, 0), (0, 4.8), (1.2, 4.8), (1.8, 4.2), (2.8, 4.2), (3.4, 4.9), (30, 4.7), (35, 3.4), (40, 3.35), (40, 0)], (0, 70, 45.4), seg=16), "brass", tag="round", uv=.8); g.add(M, lathe([(39, 0), (39, 3.2), (44, 3.0), (50, 1.7), (54, .5), (54.2, 0)], (0, 70, 45.4), seg=14), "copper", tag="round", uv=.8)
g.add(M, prism(fillet([(-21.6, 58.6, 3), (21.6, 58.6, 3), (21.6, 135.4, 3), (-21.6, 135.4, 3)]), -16.4, -12.8, "Z"), ST, bevel=.6, tag="tray", uv=.8)
CZ, zt = 34.6, -16.6
for k, (dx, dy, yaw) in enumerate(((.5, -.6, 1.3), (-1.3, 1.5, -2.6), (.9, -.4, .9))):
    a, b = zt - CZ * k, zt - CZ * (k + 1) + .5; bx = box2((-20.8, 60.4, b), (20.8, 133.6, a))
    if k == 1: cut(bx, prism(stadium(87, (a + b) / 2 + 1, 107, (a + b) / 2 + 1, 6.4, 7), -30, -14.4))                  # hole for the hand: brass inside
    for s in (-1, 1): cut(bx, box((0, 97, a + .2), (50, .8, 1.0)))
    move(rot(bx, yaw, "Z", (0, 97, 0)), (dx, dy, 0)); g.add(M, bx, "wrapcarton" if k else "carton", bevel=1.1, seg=2, tag=f"carton{k}", uv=1.05)
    tp = box2((-21.1, 92.4, a - 11), (21.1, 101.6, a + .25)); move(rot(tp, yaw, "Z", (0, 97, 0)), (dx, dy, 0)); g.add(M, tp, "packtape", bevel=.3, tag="tape", uv=.9) if k == 0 else delete(tp)
zc = zt - CZ * 1.5 + 1.2
for j in range(3): g.add(M, lathe([(0, 0), (0, 4.6), (1.2, 4.6), (1.8, 4.0), (2.8, 4.0), (3.2, 4.8), (28, 4.6)], (-14.0, 86.6 + 10 * j, zc - 13), "Z", 12), "brass", tag="peek", share="peek", uv=.8)
pz = zt - CZ * 3 + .3
for j in range(5): y = 66.8 + 15.1 * j; w = 5.4 + rng.uniform(-.4, .3); b = box2((-22.4, y - w, pz - 3.8), (22.4, y + w, pz)); rot(b, rng.uniform(-1, 1), "Z", (0, y, 0)); g.add(M, b, WD, bevel=.4, tag="board", uv=1.0, wrap=(0, y, pz, 1, 0, 0))
for x in (-17.6, 0, 17.6): g.add(M, box2((x - 4.6, 59.4, pz - 10.4), (x + 4.6, 134.6, pz - 4.0)), WD, bevel=.4, tag="runner", uv=.95, wrap=(x, 97, pz - 7, 0, 1, 0))
for y in (69.0, 125.0):                                                  # strapping round the stack
    q = fillet([(-23.2, pz - 11.0, 1.4), (23.2, pz - 11.0, 1.4), (22.6, -12.2, 1.4), (-22.6, -12.2, 1.4)]); n = len(q); mz_ = (pz - 23) / 2; o = [(x + math.copysign(.7, x), z + math.copysign(.7, z - mz_)) for x, z in q]; L = [[(x, y + e, z) for x, z in p] for p, e in ((q, -3.6), (o, -3.6), (o, 3.6), (q, 3.6))]
    g.add(M, _ob([p for l in L for p in l], [[i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j] for i in range(4) for j in range(n)]), "strapgreen", tag="strap", uv=1.0, hard=40)
g.add(M, box((-24.1, 69.0, -34), (1.8, 8.6, 11)), "zinc_plate", bevel=.4, tag="seal", uv=1.2)

# ------------------------------------------------------------------ sights: a washer on a flat bar, three nails
def irons(part, mat, fold):
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw); yr, yf, z0, zf = -48.0, 322.0, TOP + 11.0, 97.4
    claw = move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], yr - 8, yr + 8, "Y"), (0, 0, TOP - .4)); P(claw, SD, "claw", bevel=.6); P(bolt((-12.6, yr, TOP + 5), (-1, 0, 0), 6), SD, "cb")
    for s in (-1, 1): P(prism(stadium(yr, z0 - 1, yr, z0 + 3.4, 3.8), *((-6.6, -4.3) if s < 0 else (4.3, 6.6))), SD, "re", bevel=.4); P(bolt((s * 6.6, yr, z0 + 3.2), (s, 0, 0), 6.2, 2.2, "hex", 6), SB, "rb")
    ws = tube((0, yr - 1.2, SIGHT), 10.8, 7.0, 2.4, "Y", 34, .35); br = prism(fillet([(-3.9, z0 - 1.2, 1), (3.9, z0 - 1.2, 1), (3.0, SIGHT - 8.6), (-3.0, SIGHT - 8.6)]), yr - 1.3, yr + 1.3, "Y")
    P(prism(fillet([(-12.4, 91.4, 1), (12.4, 91.4, 1), (12.4, 94.6, 1), (-12.4, 94.6, 1)]), yf - 9, yf + 9, "Y"), ST, "fp", bevel=.4); [P(bolt((x, yf, 94.6), (0, 0, 1), 4.6, 1.0, "slot", 12), SB, "fs") for x in (-9.2, 9.2)]
    hb = box((0, yf, zf), (13.4, 7.0, 6.4)); nl = lathe([(zf + 2, 0), (zf + 2, 1.7), (SIGHT - 8.4, 1.6), (SIGHT - 3.0, 1.15)], (0, yf, 0), "Z", 12); tp = lathe([(SIGHT - 3.0, 1.15), (SIGHT - .2, .70), (SIGHT, .5), (SIGHT, 0)], (0, yf, 0), "Z", 12); ear = []
    for s in (-1, 1): p = spline([(s * 4.4, yf, zf + 2), (s * 5.2, yf, zf + 8), (s * 9.6, yf, zf + 16), (s * 11.0, yf, zf + 26), (s * 11.0, yf, SIGHT + 5.4)], 5); ear += [sweep(p, 1.6, 9), lathe([(SIGHT + 5.0, 0), (SIGHT + 5.0, 3.3), (SIGHT + 6.0, 3.3), (SIGHT + 6.4, 2.6), (SIGHT + 6.4, 0)], (s * 11.0, yf, 0), "Z", 12)]
    if fold: [rot(o, 90, "X", (0, yr, z0 + 3.2)) for o in (ws, br)]; [rot(o, 90, "X", (0, yf, zf)) for o in (hb, nl, tp, *ear)]
    P(ws, SD, "washer", uv=1.4); P(br, SD, "bar", bevel=.4, uv=1.1); P(hb, ST, "hb", bevel=.8); P(nl, SD, "nail", uv=1.2, hard=60); P(tp, "paint_orange", "tip", uv=1.3, hard=60); [P(e, SD, f"ear{k % 2}", uv=1.1, hard=60) for k, e in enumerate(ear)]
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 526, BORE)); g.socket("suppressor", (0, 473, BORE)); g.socket("eject", (19, 56, 76), fwd=(1, -.15, .6)); g.socket("sight", (0, 42, TOP + 9)); g.socket("iron_eye", (0, -180, SIGHT))
g.socket("under", (0, 308, 49.6), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 236, 51)); g.socket("stock", (0, -281, 40)); g.socket("laser", (23.2, 300, 71), up=(1, 0, 0))
g.emboss("overstock", (-W, 63, 63.0), "L", 88, 15.6, 0, (.030, .028, .026), reach=1.2, only="upper"); g.label("price:$3,999:00:SKU 6000-V", (-W, -58, 70), "L", 27, 17, rot=2, reach=2.4, wear=.35, only="upper"); g.label("price:$3,499:00:SKU 6000-V", (-W, -49, 66), "L", 27, 17, rot=-5, reach=2.4, wear=.30, only="upper"); g.label("price:$3,300:00:SKU 6000-V", (-W, -37, 69), "L", 27, 17, rot=4, reach=2.4, wear=.25, only="upper")
g.label("this_side_up", (W, -36, 66), "R", 40, 26, rot=180, reach=2.4, wear=.4, only="upper"); g.label("jack_warning", (-11.6, -124, 79), "L", 40, 7.4, reach=1.5, wear=.4, only="towbar"); g.label("jack_warning", (11.6, -124, 79), "R", 40, 7.4, reach=1.5, wear=.4, only="towbar")
g.label("carton_60", (-20.8, 97, zt - CZ * .5 - 2), "L", 47, 22, reach=5, wear=.25, only="carton0"); g.label("carton_60", (20.8, 97, zt - CZ * .5 - 2), "R", 47, 22, reach=5, wear=.25, only="carton0"); g.label("carton_60", (20.8, 97, zt - CZ * 1.5), "R", 47, 22, reach=5, wear=.25, only="carton1"); g.label("carton_60", (-20.8, 97, zt - CZ * 2.5), "L", 47, 22, reach=5, wear=.25, only="carton2"); g.label("carton_60", (20.8, 97, zt - CZ * 2.5), "R", 47, 22, reach=5, wear=.25, only="carton2")
g.emboss("pallet_stamp", (-20.7, Y0 + 14, 71), "L", 24, 21, .06, (.055, .020, .010), reach=1.5, only="block"); g.emboss("pallet_stamp", (20.7, YE - 14, 71), "R", 24, 21, .06, (.055, .020, .010), reach=1.5, only="block")
g.text("5.5 x 40", (-14.4, -48, 45), "L", 3.0, .14, "white", only="lower"); g.text("SER. OS 60 000", (14.4, -48, 45), "R", 2.8, .14, "white", only="lower"); g.text("OFF", (-14.4, -19, 41.6), "L", 2.3, .12, "white", only="lower"); g.text("ONE", (-14.4, 18.4, 42.2), "L", 2.3, .12, "white", only="lower"); g.text("TOO MANY", (-14.4, -14, 33.4), "L", 2.3, .12, (.72, .15, .018), only="lower")
g.wear((0, 505, BORE), 40, .9, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 240, 52), 70, .6, "smudge"); g.wear((19, 56, 72), 34, .6, "brass"); g.wear((-38, 105, 82), 26, .6); g.wear((0, -215, 94), 50, .5, "smudge"); g.wear((-18, 20, 90), 60, .5); g.wear((0, -260, 0), 40, .5)
g.extra.update(hidden=["irons_down"], mid=(0, 60, 62), hold=dict(pos=(.085, .205, -.170), yaw=2.0, pitch=1.6, roll=-1.2))
done(g, cams=((-105, -300, 215), (0, -190, 155)))
