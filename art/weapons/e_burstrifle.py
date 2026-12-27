"""Triple Points - burst rifle. Theme: the dart corner of the pub next door, and a loyalty card. The fore-end is a dartboard pulled over a cone: bull at the muzzle, triple ring where the hand is, numbers at the back; three small
darts stick in the triple twenty. The stock is a big dart: grooved barrel, shaft, four flights. A slate with the score on the left, the punch card on the right, grip of dark bar wood with a brass cap.
Rear sight: two wire rings. Front sight: the bull in a wire cross, its middle is the point of aim. 30 rounds in bursts of three (45 in the long one); the magazine shows them through groups of three holes. Bolt travels 72 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BORE, TOP = 70.0, 94.0
SIGHT = TOP + RAIL_H + 38.0
g = Gun("wpn_burstrifle"); IR = "wpn_burstrifle_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("magx", (0, 95, 10), socket=False); g.part("trigger", (0, 41, 34)); g.part("irons_down", (0, 0, 0), socket=False)
RD, SD, ST, SB, PK, BR = "pubred", "steel_dark", "steel_hard", "steel_bright", "steel_worn", "brass_cast"
W = 17.8; rad = math.radians

# ------------------------------------------------------------------ receiver: thick red enamel, slate on the left
up = prism(sym([(0, 48), (W, 48, 1.4), (W, 83, 8), (12.6, TOP, 2.4), (0, TOP)]), -90, 146, "Y")
cut(up, cyl((0, -74, BORE), 11.8, 240, "Y", 34), prism(fillet([(20, 62.4, 2.5), (92, 62.4, 2.5), (92, 81, 4), (20, 81, 4)]), 4, 30), prism(stadium(28, 79.4, 110, 79.4, 3.3, 5), -30, -4))
cut(up, *[prism(stadium(-84 + 4.4 * k, 90.4, -81 + 4.4 * k, 80, 1.1, 3), s * 13 if s > 0 else -30, 30 if s > 0 else -13) for s in (-1, 1) for k in range(4)])
g.add("body", up, RD, bevel=.9, seg=2, tag="upper", uv=1.15)
g.add("body", prism(fillet([(-15.4, 45, 4), (15.4, 45, 4), (15.4, 90.4, 5), (-15.4, 90.4, 5)]), -95, -89, "Y"), BR, bevel=1.0, seg=2, tag="rearplate", uv=.9)
for x in (-10.8, 10.8):
    for z in (50, 85): g.add("body", bolt((x, -95, z), (0, -1, 0), 6.4, 1.4, "slot", 14), SB, share="rp", tag="screw", uv=.9)
fr = prism(fillet([(-84, 51.6, 1.6), (15, 51.6, 1.6), (15, 77.6, 1.6), (-84, 77.6, 1.6)]), -W - 2.2, -W + .6); cut(fr, prism(fillet([(-80.6, 55, .8), (11.6, 55, .8), (11.6, 74.2, .8), (-80.6, 74.2, .8)]), -W - 9, -W + 9)); g.add("body", fr, "wood_dark", bevel=.6, seg=2, tag="frame", uv=1.2, wrap=(-W, -34, 64, 0, 1, 0))
g.add("body", prism([(-81, 54.6), (12, 54.6), (12, 74.6), (-81, 74.6)], -W - .7, -W + .5), "slate", tag="slate", uv=1.35)
for y in (-82.3, 13.3):
    for z in (53.3, 75.9): g.add("body", bolt((-W - 2.2, y, z), (-1, 0, 0), 2.6, .5, "pin", 10), "brass", share="fp", tag="screw", uv=.9)
lo = prism(fillet([(-88, 48.8), (68, 48.8), (68, 30, 2), (54, 29, 3), (14, 29, 4), (-20, 30, 8), (-70, 38, 12), (-88, 41, 3)]), -14.2, 14.2); cut(lo, box((0, 41, 30), (8.6, 25, 42))); g.add("body", lo, PK, bevel=.9, seg=2, tag="lower", uv=1.05)
mw = prism(fillet([(62, 49.4), (143, 49.4), (141.4, 26, 10), (136, -5, 4), (132, -10, 3), (69.5, -10, 3), (64.5, -4, 4)]), -W + .2, W - .2); cut(mw, prism(rrect(0, 97, 23.6, 61.6, 2.5), -40, 60, "Z"), loft([[(x, y, -6.0) for x, y in rrect(0, 97, 23.6, 61.6, 2.5)], [(x, y, -19) for x, y in rrect(0, 97, 33, 71, 5)]])); g.add("body", mw, RD, bevel=1.0, seg=2, tag="well", uv=1.05)
g.add("body", place(lathe([(-1, 0), (-1, 13.4), (1.2, 13.4), (1.9, 12.7), (1.9, 11.6), (1.3, 11.2), (1.3, 0)], axis="Z", seg=34), (-W + .2, 102, 21), (-1, 0, 0)), BR, tag="token", uv=1.3)
for i, r in enumerate(rail(-64, 138, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.1 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
pf = prism(fillet([(15.6, 59.4, 3), (96.4, 59.4, 3), (96.4, 84, 5), (15.6, 84, 5)]), W - .6, W + 1.2); cut(pf, prism(fillet([(20, 62.4, 2.5), (92, 62.4, 2.5), (92, 81, 4), (20, 81, 4)]), 4, 40)); g.add("body", pf, BR, bevel=.4, tag="port", uv=1.0)
g.add("body", prism([(W - .4, 3), (W + 9, 9), (W + 9, 12.4), (W - .4, 15)], 63, 82, "Z"), ST, bevel=.7, tag="deflector")
for s in (-1, 1):
    for y, z in ((-80, 44.4), (133, 43)): g.add("body", bolt((s * (14.2 if y < 0 else W - .2), y, z), (s, 0, 0), 7.0, 1.4, "slot", 14), "brass", share="sb", tag="screw", uv=.9)
    g.add("body", pin((s * 14.2, 34, 43), (s, 0, 0), 4.6, .5), ST, share="pn", tag="pin")
g.add("body", tube((0, 98, BORE), 11.6, 5.8, 14, "Y", 32, .6), SB, tag="ext", uv=.6)

# ------------------------------------------------------------------ fore-end: the dartboard
rc = lambda y: 25.8 + (y - 150) * (12.8 - 25.8) / 182.0
g.add("body", lathe([(150, 11.4), (150, rc(150) - .6), (150.8, rc(150.8)), *[(y, rc(y)) for y in (172, 240, 290)], (331.2, rc(331.2)), (332, rc(332) - .8), (332, 11.4)], (0, 0, BORE), seg=44, closed=True), "dartboard", tag="board", uv=1.45, hard=40)
g.add("body", lathe([(144.6, 11.4), (144.6, 26.2), (145.6, 27.4), (150.6, 27.4), (151.6, 26.4), (151.6, 11.4)], (0, 0, BORE), seg=44, closed=True), BR, tag="collar", uv=.95)
wr = lambda y, h=.55, w=.45: lathe([(y - w, rc(y) - .4), (y - w, rc(y) + h - .15), (y - w * .4, rc(y) + h), (y + w * .4, rc(y) + h), (y + w, rc(y) + h - .15), (y + w, rc(y) - .4)], (0, 0, BORE), seg=40, closed=True)
for k, y in enumerate((164, 172, 240, 248, 318, 326)): g.add("body", wr(y), "wirechrome", tag="wire", uv=.8, hard=60)
for k in range(20):
    a = rad(90 + 9 + 18 * k); c, s = math.cos(a), math.sin(a); g.add("body", sweep([(r * c, y, BORE + r * s) for y, r in ((164, rc(164) + .12), (318, rc(318) + .12))], .48, 5), "wirechrome", tag="wire", share="spoke", uv=.8, hard=60)
zu = BORE - rc(268) + 1.0
for i, r in enumerate(rail(266, 326, (0, 0, zu), (0, 0, -1), width=19)): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.0)
g.add("body", prism([(265, zu - .8), (327, zu - .8), (327, BORE - rc(327) + 1.4), (265, BORE - rc(265) + 1.0)], -7, 7), SD, bevel=.4, tag="rail")

def dart(at, lean, fl):
    """A small dart, point down: steel tip, grooved brass barrel, shaft, four flights."""
    pr = [(4.6, 0), (4.6, 1.0), (5.4, 1.7)]
    for j in range(5): pr += [(5.8 + 1.9 * j, 2.05), (6.7 + 1.9 * j, 2.05), (6.9 + 1.9 * j, 1.65), (7.5 + 1.9 * j, 1.65)]
    u = (lean[0], lean[1], 1); g.add("body", place(lathe([*pr, (15.8, 2.05), (16.8, 1.3), (16.8, 0)], axis="Z", seg=12), at, u), "brass", tag="dart", share="dartb", uv=1.2); g.add("body", place(lathe([(-2, 0), (-2, .55), (4.8, .85), (4.8, 0)], axis="Z", seg=8), at, u), SB, tag="dart", share="dartt"); g.add("body", place(lathe([(16.4, 0), (16.4, 1.0), (30.5, 1.0), (30.5, 0)], axis="Z", seg=8), at, u), "cuplid", tag="dart", share="darts")
    for a in (45, 135): w = prism(fillet([(-.8, 20.4), (-4.4, 23.2, 1.2), (-5.0, 31.4, 1), (-3.6, 33.2, 1), (3.6, 33.2, 1), (5.0, 31.4, 1), (4.4, 23.2, 1.2), (.8, 20.4)]), -.35, .35, "Y"); g.add("body", place(rot(w, a, "Z"), at, u), fl, tag="flight", share="df" + fl, uv=1.3)
for x, y, l, f in ((-3.0, 243.0, (-.10, -.06), "flightred"), (.5, 246.0, (.02, .10), "flightcream"), (3.3, 242.4, (.13, -.03), "flightgreen")): dart((x, y, BORE + math.sqrt(rc(y) ** 2 - x * x)), l, f)

# ------------------------------------------------------------------ barrel; its muzzle is the barrel of a dart
g.add("body", lathe([(0, 0), (0, 17.0), (5, 17.0), (6, 11.2), (186, 11.2), (188.5, 11.2), (190, 9.8), (276, 9.0), (278, 8.2), (281, 8.2), (281, 0)], (0, 143, BORE), seg=32), "gunbarrel", tag="barrel", uv=.75)
g.add("body", lathe([(333, 9), (333, 12.6), (334, 13.4), (340, 13.4), (341, 12.4), (341, 9)], (0, 0, BORE), seg=32, closed=True), BR, tag="nut", uv=.9)
pr = [(0, 8.0), (0, 10.2), (.8, 11.2), (3.2, 11.6)]
for j in range(7): t = 4.0 + 3.7 * j; pr += [(t, 11.6), (t + 2.1, 11.6), (t + 2.5, 10.4), (t + 3.4, 10.4)]
mz = lathe([*pr, (30.4, 11.6), (33.0, 11.4), (42.0, 9.4), (43.0, 8.4), (43.0, 5.0), (39, 4.8), (4, 4.8), (4, 8.0)], (0, 418, BORE), seg=30, closed=True); cut(mz, *[place(prism(stadium(0, -2.0, 0, 2.0, 1.5, 5), -14, 14, "Z"), (0, 453.0, BORE), (math.cos(rad(a)), 0, math.sin(rad(a))), (0, 1, 0)) for a in (30, 90, 150)]); g.add("body", mz, SB, tag="muzzle", uv=1.1)

# ------------------------------------------------------------------ stock: a big dart
AX = 66.0; g.add("body", hexbar((0, -101.4, AX), 27, 7, "Y"), "brass", bevel=.8, tag="nut", uv=.9)
pr = [(-159, 0), (-159, 7.0), (-157, 9.4)]
for j in range(9): t = -156 + 6.0 * j; pr += [(t, 11.4), (t + 3.5, 11.4), (t + 4.1, 9.9), (t + 5.4, 9.9)]
g.add("body", lathe([*pr, (-101.8, 11.4), (-101, 11.4), (-101, 0)], (0, 0, AX), seg=30), SB, tag="dartbarrel", uv=.9)
g.add("body", lathe([(-262, 0), (-262, 5.4), (-172, 5.4), (-166, 7.2), (-158, 7.2), (-158, 0)], (0, 0, AX), seg=20), "cuplid", tag="shaft", uv=.8)
vf = prism(fillet([(-163, AX + 5, 1), (-186, 99, 12), (-252, 107, 9), (-264, 101, 3), (-264, -16, 3), (-252, -23, 8), (-198, 12, 16), (-163, AX - 5, 1)]), -1.7, 1.7); g.add("body", vf, "flightred", bevel=.6, seg=2, tag="wing", uv=1.0)
for s in (-1, 1): hf = prism(fillet([(s * 1.0, -165), (s * 5.4, -165, 1), (s * 24, -188, 9), (s * 28, -248, 9), (s * 21, -260, 4), (s * 1.0, -260)]), AX - 1.6, AX + 1.6, "Z"); g.add("body", hf, "flightcream", bevel=.6, seg=2, tag="wingh", uv=.95)
pd = prism(stadium(-267.6, -12, -267.6, 97, 6.4), -8.4, 8.4); cut(pd, *[box((0, -274, -4 + 13.2 * k), (30, 4.0, 3.0)) for k in range(8)]); g.add("body", pd, "rubber", bevel=.9, seg=2, tag="pad", uv=.9)
g.add("body", sweep([(0, y, z) for y, z in ((-196, 99.6), (-206, 101.2), (-222, 103.2), (-238, 105.0), (-248, 105.8))], 6.4, 14), "foam_grip", tag="cheek", uv=.8)

# ------------------------------------------------------------------ grip of bar wood, guard, trigger, selector, release
A, B = np.array((0, 13, 42.0)), np.array((0, -25, -64.0)); gw = (B - A) / np.linalg.norm(B - A); gr = s_grip(tuple(A), tuple(B), [(0, 25, 29, 14.4), (.14, 21.4, 26.4, 13.8), (.28, 20.8, 25.0, 14.2), (.45, 23.6, 25.0, 15.9), (.62, 22.6, 25.0, 15.5), (.8, 23.4, 25.4, 14.8), (.93, 25.6, 26.6, 15.2), (1, 26.4, 27.2, 15.6)], 2.5, 2.2, soft=9)
gs = mold(g, "body", s_sub(gr, s_box((-12.8, -70, 29.6), (12.8, 60, 90), .5), k=.8), (-19, -66, -82), (19, 48, 44), "wood_dark", vox=1.0, tris=1900, tag="grip", uv=1.05); gs["wrap"] = (0.0, -6.0, -10.0, *map(float, gw))      # the grain runs down the grip
f0 = np.array((0, 1.0, 0)) - gw * gw[1]; f0 /= np.linalg.norm(f0); cp_ = prism(rrect(0, -.5, 31.6, 54, 13), 0, 4.6, "Z"); g.add("body", place(cp_, tuple(B - gw * 1.6), tuple(gw), tuple(f0)), BR, bevel=1.2, seg=2, tag="gripcap", uv=1.0); g.add("body", bolt(tuple(B + gw * 3.0 - f0 * .5), tuple(gw), 7, .8, "slot", 14), SB, tag="screw")
for s in (-1, 1): q = A + gw * 42; g.add("body", place(lathe([(-1, 0), (-1, 3.6), (.9, 3.6), (1.5, 2.9), (1.5, 0)], axis="Z", seg=16), (s * 14.9, q[1] - 1, q[2]), (s, 0, 0)), "brass", tag="screw", share="gs")
gd = prism(fillet([(13, 30), (16, 5, 9), (28, -7, 9), (57, -7, 9), (68, 3, 8), (68, 30), (62, 30), (61.6, 7, 6), (54, -1.8, 7), (31, -1.8, 7), (21.6, 8, 7), (19, 30)]), -5.6, 5.6); g.add("body", gd, PK, bevel=1.3, seg=2, tag="guard", uv=1.05)
tr = prism(fillet([(35.6, 38), (44, 38), (45.0, 27, 5), (41.6, 17, 9), (44.6, 5.0, 2), (41.4, 3.0, 1.5), (36.0, 12.6, 7), (35.2, 27, 6)]), -3.6, 3.6); g.add("trigger", tr, "brass", bevel=1.0, seg=2, tag="trigger", uv=1.1)
for s in (-1, 1):
    g.add("body", place(lathe([(-1, 0), (-1, 6.6), (2.2, 6.6), (2.8, 6.0), (2.8, 0)], axis="Z", seg=22), (s * 14.2, 8, 39.4), (s, 0, 0)), ST, tag="ctl", share="hub"); lv = prism(fillet([(-3.8, -3.8, 2), (3.8, -3.8, 2), (1.2, 18, 1), (-1.2, 18, 1)]), 0, 2.8, "Z"); g.add("body", place(lv, (s * 16.6, 8, 39.4), (s, 0, 0), (0, .2, 1.0)), BR, bevel=.4, tag="ctl"); g.add("body", bolt((s * 19.4, 8, 39.4), (s, 0, 0), 4.6, .5, "slot", 12), SB, share="cs", tag="ctl")
rl = prism(fillet([(53.6, 17, 2), (62.6, 17, 2), (62.6, 27, 1), (61, 30, 1), (61, 39, 2), (47, 39, 2), (47, 32, 2), (53.6, 30, 1)]), -19.6, -14.0); cut(rl, *[box((-20.0, 53, 32.8 + 2.1 * k), (1.6, 30, .9)) for k in range(3)]); g.add("body", rl, ST, bevel=.5, tag="ctl")

# ------------------------------------------------------------------ bolt, its handle a dart barrel
bb = lathe([(0, 0), (0, 9.8), (1, 11.2), (86, 11.2), (87, 10.2), (87, 0)], (0, 10, BORE), seg=34); cut(bb, box((11, 66, BORE + 2), (3, 34, 6)), box((0, 10, BORE + 11.4), (10, 20, 6))); g.add("bolt", bb, SB, tag="bolt", uv=1.0); g.add("bolt", box((10.2, 74, BORE + 2), (2.6, 36, 4.6)), ST, bevel=.4, tag="bolt")
g.add("bolt", box((-14.6, 105.4, 79.4), (18.6, 7.4, 5.6)), ST, bevel=.5, tag="handle"); g.add("bolt", box((-8.6, 98, 78.4), (6.4, 16, 5.0)), ST, bevel=.4, tag="handle", uv=.6)
pr = [(0, 0), (0, 3.4), (1.4, 5.0)]
for j in range(5): t = 2.2 + 3.8 * j; pr += [(t, 5.4), (t + 2.2, 5.4), (t + 2.6, 4.4), (t + 3.4, 4.4)]
g.add("bolt", place(lathe([*pr, (21.4, 5.4), (23.4, 5.0), (24.4, 3.8), (24.4, 0)], axis="Z", seg=22), (-23.0, 105.4, 79.6), (-1, 0, .04)), "brass", tag="knob", uv=1.2); g.add("bolt", place(lathe([(24.0, 0), (24.0, 3.3), (25.6, 3.1), (26.2, 2.2), (26.2, 0)], axis="Z", seg=18), (-23.0, 105.4, 79.6), (-1, 0, .04)), "flightred", tag="knobcap", uv=1.3)

# ------------------------------------------------------------------ magazines: groups of three holes with brass behind them
def magazine(part, zb, rows):
    C = lambda z: 97 + 8.6 * ((-z + 10) / 110.0) ** 2 * (1 if z < 10 else 0); zs = [47.4, 10, *np.linspace(-8, zb + 4, max(4, int((-8 - zb) / 24)))]; P = 24.0
    b = loft([[(x, y, z) for x, y in rrect(0, C(z), 22.6, 60.4, 3.4)] for z in zs][::-1]); hol, rnd = [], []
    for i in range(rows):
        zc = -25.0 - P * i; tl = math.atan(2 * 8.6 * (-zc + 10) / 110.0 ** 2); co, si = math.cos(tl), math.sin(tl); c = C(zc)
        for u, v in ((-5.2, -3.0), (5.2, -3.0), (0, 6.0)): hol.append(cyl((-20, c + u * co - v * si, zc + u * si + v * co), 3.7, 40, "X", 16))
        for v in (-3.0, 6.0): rnd.append(rot(cyl((0, -22, 0), 4.7, 44, "Y", 14), math.degrees(tl), "X")); move(rnd[-1], (2.4 if v > 0 else -2.4, c - v * si, zc + v * co))
    cut(b, *hol); cut(b, prism(rrect(0, 99, 13, 48, 1.5), 34, 60, "Z")); g.add(part, b, ST, bevel=.6, seg=2, tag="mag", uv=1.05)
    for r in rnd: g.add(part, r, "brass", tag="peek", share="peek", uv=.8)
    f = loft([[(x, y, z) for x, y in rrect(0, C(zb) + .4, w, l, 5)] for z, w, l in ((zb + 6, 24.8, 62.6), (zb + 4.8, 26.2, 64.0), (zb - 1.6, 26.2, 64.0), (zb - 3.2, 23.6, 61.4))][::-1]); g.add(part, f, BR, tag="floor", uv=1.05, hard=40)
    for s in (-1, 1): g.add(part, prism([(70, 45), (122, 45), (122, 48), (74, 48)], *((-10.4, -6.0) if s < 0 else (6.0, 10.4))), ST, bevel=.4, tag="mag", uv=.7)
    g.add(part, lathe([(0, 0), (0, 4.8), (1.2, 4.8), (1.8, 4.2), (2.8, 4.2), (3.4, 4.9), (30, 4.7), (35, 3.4), (40, 3.35), (40, 0)], (0, 70, 45.4), seg=16), "brass", tag="round", uv=.8); g.add(part, lathe([(39, 0), (39, 3.2), (44, 3.0), (50, 1.7), (54, .5), (54.2, 0)], (0, 70, 45.4), seg=14), "copper", tag="round", uv=.8)
magazine("mag", -106, 3); magazine("magx", -158, 5)

# ------------------------------------------------------------------ sights
yr, yf, zh = -46.0, 308.0, BORE + rc(308) + 5.0
g.add("body", lathe([(300.5, 11.6), (300.5, rc(300.5) + 1.6), (301.4, rc(301.4) + 2.4), (314.0, rc(314) + 2.4), (314.9, rc(314.9) + 1.6), (314.9, 11.6)], (0, 0, BORE), seg=36, closed=True), SD, tag="fclamp", uv=.95)
for s in (-1, 1): g.add("body", prism(stadium(yf, zh - 5, yf, zh, 4.2), *((-9.2, -6.6) if s < 0 else (6.6, 9.2))), SD, bevel=.4, tag="fear", share="fear"); g.add("body", bolt((s * 9.2, yf, zh), (s, 0, 0), 5.4, 1.2, "slot", 12), SB, share="fb", tag="fear")
def irons(part, mat, fold):
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw); z0 = TOP + 11.0
    claw = move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], yr - 8, yr + 8, "Y"), (0, 0, TOP - .4)); P(claw, SD, "claw", bevel=.6); P(bolt((-12.6, yr, TOP + 5), (-1, 0, 0), 6), "brass", "cb")
    for s in (-1, 1): P(prism(stadium(yr, z0 - 1, yr, z0 + 3.4, 3.8), *((-6.6, -4.3) if s < 0 else (4.3, 6.6))), SD, "re", bevel=.4); P(bolt((s * 6.6, yr, z0 + 3.2), (s, 0, 0), 6.0, 1.2, "slot", 12), SB, "rb")
    R1 = tube((0, yr - 1.1, SIGHT), 8.7, 7.0, 2.2, "Y", 34, .35); R2 = tube((0, yr - 1.1, SIGHT), 13.0, 11.5, 2.2, "Y", 38, .35); rear = [(R1, SD, "r1"), (R2, SD, "r2")]
    rear += [(sweep([(r * math.cos(rad(a)), yr, SIGHT + r * math.sin(rad(a))) for r in (8.2, 12.0)], .62, 6), SD, "sp") for a in range(18, 379, 36)]; st = prism(fillet([(-4.0, z0 - 1.2, 1), (4.0, z0 - 1.2, 1), (2.6, SIGHT - 12.2), (-2.6, SIGHT - 12.2)]), yr - 1.4, yr + 1.4, "Y"); rear.append((st, SD, "st"))
    hb = lathe([(-6.4, 0), (-6.4, 4.0), (6.4, 4.0), (6.4, 0)], (0, yf, zh), "X", 16); fm = prism(fillet([(-6.0, zh, 1), (6.0, zh, 1), (3.0, SIGHT - 9.0, .6), (-3.0, SIGHT - 9.0, .6)]), yf - 1.7, yf + 1.7, "Y"); cut(fm, prism(fillet([(-3.0, zh + 7, 1), (3.0, zh + 7, 1), (1.3, SIGHT - 14, .8), (-1.3, SIGHT - 14, .8)]), yf - 9, yf + 9, "Y"))
    front = [(hb, SD, "hb"), (fm, SD, "fm"), (tube((0, yf - 2.2, SIGHT), 10.6, 9.2, 4.4, "Y", 36, .35), SD, "fr")] + [(sweep([(r * math.cos(rad(a)), yf, SIGHT + r * math.sin(rad(a))) for r in (1.0, 9.8)], .40, 6), "wirechrome", "fw") for a in (45, 135, 225, 315)]
    front += [(place(lathe([(-1.6, 0), (-1.2, .9), (0, 1.35), (1.2, .9), (1.6, 0)], axis="Z", seg=16), (0, yf, SIGHT), (0, -1, 0)), "flightred", "bull"), (tube((0, yf - .7, SIGHT), 2.75, 2.05, 1.4, "Y", 22), "flightgreen", "bull2")]
    if fold: [rot(o, 90, "X", (0, yr, z0 + 3.2)) for o, *_ in rear]; [rot(o, -90, "X", (0, yf, zh)) for o, *_ in front]
    for o, m, k in rear + front: P(o, m, k, uv=1.2, hard=60)
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 461, BORE)); g.socket("suppressor", (0, 417, BORE)); g.socket("eject", (18.4, 54, 74), fwd=(1, -.15, .6)); g.socket("sight", (0, 40, TOP + 9)); g.socket("iron_eye", (0, -178, SIGHT))
g.socket("under", (0, 298, zu - 9.4), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 226, BORE - rc(226) - .8)); g.socket("stock", (0, -275, 40)); g.socket("laser", (rc(300) + .4, 300, BORE), up=(1, 0, 0))
g.emboss("triple_points", (-W, 78, 61.4), "L", 96, 19, 0, (.70, .42, .115), reach=1.2, only="upper"); g.label("chalk_score", (-W - .7, -34.5, 64.6), "L", 90, 18.4, reach=.8, wear=.18, only="slate"); g.label("loyalty", (W, -40, 65), "R", 46, 28, rot=-3, reach=2.6, wear=.3, only="upper")
g.emboss("token3x", (-W - 1.1, 102, 21), "L", 21, 21, .16, (.045, .026, .010), reach=1.5, only="token"); g.text("PLEASE STAND BEHIND THE LINE", (W - .2, 102, 17), "R", 2.5, 0, (.70, .42, .115), font="print", only="well"); g.text("5.5 x 40", (W - .2, 102, 24), "R", 4.2, 0, (.70, .42, .115), font="print", only="well")
for s, sd in ((-1, "L"), (1, "R")): g.emboss("flight3x", (s * 1.7, -238, 24), sd, 34, 50, 0, (.62, .55, .42), reach=1.2, only="wing")
g.text("OFF", (-14.2, -3.2, 37.4), "L", 2.3, .12, "white", only="lower"); g.text("1 PT", (-14.2, 20.4, 42.4), "L", 2.3, .12, "white", only="lower"); g.text("3 PTS", (-14.2, -4.0, 42.2), "L", 2.3, .12, (.72, .15, .018), only="lower"); g.text("SER. TP 180 180 180", (14.2, -46, 44.6), "R", 2.6, .14, "white", only="lower")
g.wear((0, 455, BORE), 34, .9, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 226, 48), 60, .7, "smudge"); g.wear((18, 54, 70), 34, .6, "brass"); g.wear((-34, 105, 80), 26, .6); g.wear((0, -222, 104), 40, .5, "smudge"); g.wear((-18, 20, 88), 60, .5); g.wear((0, -262, 0), 40, .5)
g.extra.update(hidden=["magx", "irons_down"], mid=(0, 60, 62), hold=dict(pos=(.085, .205, -.170), yaw=2.0, pitch=1.6, roll=-1.2))
done(g, cams=((-105, -300, 215), (0, -190, 155)))
