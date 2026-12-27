"""Stampede - the automatic shotgun. What the front doors of the store get to see at five in the morning: a receiver of bolted and welded steel plate, a slotted shelf upright
round the barrel, square teeth at the muzzle, a loading-dock bumper for the shoulder and a red drum for sixteen shells that carries the sign "Maximum occupancy 16"."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BORE, TOP, SIGHT = 72.0, 102.0, 129.0                                   # bore line, rail plane, line of sight
YD, ZD, RD = 150.0, -62.0, 70.0                                         # middle of the drum and its radius
Y1, MZ = 452.0, 522.0                                                   # front plate of the jacket, muzzle
g = Gun("wpn_autoshotgun"); IR = "wpn_autoshotgun_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (0, 128, BORE)); g.part("mag", (0, YD, 26)); g.part("trigger", (0, 46, 34)); g.part("irons_down", (0, 0, 0), socket=False)
MS, SD, ST, SB, PG = "millscale", "steel_dark", "steel", "steel_bright", "polymer"
def sq(cx, cz, w, h, r): return rrect(cx, cz, w, h, r)


# ------------------------------------------------------------------ receiver: a box of plate, side walls bolted on, corners welded
def outline(o=0.0): return fillet([(-44 - o, 30 - o, 2), (96, 30 - o, 2), (96, 22 - o, 2), (204 + o, 22 - o, 2), (204 + o, 101.4 + o, 2), (-30, 101.4 + o, 10), (-44 - o, 90, 8)])
rc = prism(outline(), -21.4, 21.4)
cut(rc, prism(rrect(0, YD, 30.4, 74.4, 1.5), 10, 58, "Z"), box2((-14, -30, 50), (14, 190, 90)), box2((4, 90, 57), (40, 168, 88)), box2((-40, 66, 82.6), (-8, 170, 92.4)), box2((-5.4, 26, 20), (5.4, 70, 56)))
g.add("body", rc, MS, bevel=1.0, seg=2, tag="receiver", uv=.95)
SIDE = [(-38, 37, 4), (90, 37, 6), (99, 28, 6), (198, 28, 4), (198, 95.6, 4), (-24, 95.6, 12), (-38, 82, 8)]
for s in (-1, 1):
    w = prism(fillet(SIDE), *((21.0, 25.4) if s > 0 else (-25.4, -21.0)))
    cut(w, box2((10, 90, 57), (40, 168, 88)) if s > 0 else box2((-40, 66, 82.6), (-8, 170, 92.4)))
    for z in (49.5, 62.5): cut(w, prism(stadium(6, z, 78, z, 3.0, 6), *((24.0, 30) if s > 0 else (-30, -24.0))))                                  # pressed ribs in the side wall
    if s < 0: cut(w, prism(stadium(104, 40, 188, 40, 3.0, 6), -30, -24.0), prism(stadium(104, 53, 188, 53, 3.0, 6), -30, -24.0))
    else: cut(w, prism(stadium(104, 40, 188, 40, 3.0, 6), 24.0, 30))
    g.add("body", w, MS, bevel=.9, seg=2, tag="wall", uv=1.2)
    for y, z in ((-27, 47), (-27, 78), (88, 89.6) if s > 0 else (56, 88), (108, 33.4) if s > 0 else (96, 72), (189, 35), (189, 88)):
        g.add("body", place(lathe([(-.5, 0), (-.5, 7.0), (1.2, 7.0), (1.5, 6.6), (1.5, 0)], axis="Z", seg=16), (s * 25.4, y, z), (s, 0, 0)), ST, tag="washer", share="wash", uv=.9)
        g.add("body", bolt((s * 26.9, y, z), (s, 0, 0), 9.4, 4.6, "hex", 6), ST, tag="hexbolt", share="hexb", uv=1.1)
g.rail("body", -34, 200, (0, 0, TOP), (0, 0, 1), SD, numbers=4)
g.add("body", box((0, 83, TOP - .8), (30, 236, 3.2)), MS, bevel=.8, tag="topplate", uv=.9)
g.add("body", prism(fillet([(-13, 26), (13, 26), (13, 84), (-13, 84)]), 167, 171, "Y"), SB, bevel=.3, tag="chamber", uv=.6); g.add("body", place(tube((0, 0, 0), 12.6, 10.2, 5, "Z", 26, .4), (0, 166.4, BORE), (0, 1, 0)), SB, tag="chamber", uv=.8)

# magazine well: a flared collar with a paddle catch behind it
wl = prism(rrect(0, YD, 50.8, 92, 4), 12, 29, "Z"); cut(wl, prism(rrect(0, YD, 31.0, 75, 1.5), 0, 60, "Z")); g.add("body", wl, MS, bevel=1.6, seg=2, tag="well", uv=1.0)
for s in (-1, 1):
    for y in (122, 178): g.add("body", bolt((s * 25.4, y, 20.4), (s, 0, 0), 6.4, 2.6, "button", 14), ST, tag="hexbolt", share="wellb")
ca = prism(fillet([(97, 30, 1), (104, 30, 1), (103, 12, 4), (99, 0, 3), (92, -5, 1.5), (90, -3, 1.5), (95.4, 4, 4), (96.4, 14, 4)]), -9, 9); g.add("body", ca, ST, bevel=.8, seg=2, tag="catch", uv=1.2)

# safety: a turning sign, open or closed
g.add("body", place(lathe([(-1, 0), (-1, 7.4), (2.4, 7.4), (3.0, 6.8), (3.0, 0)], axis="Z", seg=26), (-25.4, 14, 74.5), (-1, 0, 0)), ST, tag="selector", uv=1.2); sl = prism(fillet([(12, 79, 2), (16, 79, 2), (32.5, 72.6, 3), (32.5, 67.6, 3), (12, 70, 2)]), -31.2, -27.4); g.add("body", sl, ST, bevel=.8, seg=2, tag="selector", uv=1.3)

# trigger group: square strap guard, broad flat trigger
gd = prism(fillet([(20, 31), (20, 4, 7), (31, -8, 7), (72, -8, 9), (88, 8, 9), (88, 31), (84.6, 31), (84.6, 9.6, 8), (70.6, -4.6, 7), (32.4, -4.6, 6), (23.4, 5, 5), (23.4, 31)]), -8.5, 8.5); g.add("body", gd, ST, bevel=.8, seg=2, tag="guard", uv=1.0)
g.add("trigger", prism(fillet([(40, 38), (52, 38), (51, 28, 8), (47.8, 17, 10), (49.6, 6.4, 2), (46.6, 4.6, 1.6), (41.6, 13, 10), (40.6, 26, 9)]), -4.6, 4.6), SB, bevel=1.2, seg=2, tag="trigger", uv=1.2); g.add("body", pin((-25.4, 45, 40), (-1, 0, 0), 5, 1), ST, tag="pin"); g.add("body", pin((25.4, 45, 40), (1, 0, 0), 5, 1), ST, tag="pin")

# ------------------------------------------------------------------ pistol grip: rubber over a steel frame
ga, gb_ = (0, 13, 41), (0, -19, -59)
gr = s_grip(ga, gb_, [(0, 27, 27, 15.4), (.1, 24.4, 25.6, 15.2), (.22, 22.6, 25.4, 15.6), (.36, 24.6, 26, 16.6), (.5, 23.2, 26.4, 17.0), (.64, 24.8, 26.4, 16.8), (.78, 23.2, 26, 16.2), (.9, 25.4, 27, 16.2), (1, 28.6, 28.6, 16.8)], 3.1, 3.6, soft=9)
bv = s_ext([(-46, 60, 2), (-46, 38, 6), (-34, 28, 12), (-20, 26, 6), (30, 26, 3), (30, 60, 2)], -16.8, 16.8, r=4)
mold(g, "body", s_and(s_add(gr, bv, k=8), s_box((-40, -60, -90), (40, 60, 33.5), .4)), (-22, -58, -66), (22, 46, 34), "rubber", vox=1.1, tris=2800, tag="grip", uv=1.2)
g.add("body", prism(rrect(0, -22.4, 25, 44, 5), -62.6, -58, "Z"), ST, bevel=.8, tag="gripcap", uv=.9); g.add("body", bolt((0, -24, -62.4), (0, 0, -1), 8, 1.6, "hex", 6), ST, tag="gripcap")

# ------------------------------------------------------------------ stock: two square tubes, a gusset, the dock bumper
bk = prism(rrect(0, 66, 44, 66, 4), -52, -43, "Y"); g.add("body", bk, MS, bevel=1.4, seg=2, tag="block", uv=.9)
up = prism(sq(0, 82, 22, 22, 3.5), -244, -50, "Y"); g.add("body", up, MS, bevel=.0, tag="tube", uv=.95)
lo = prism(sq(0, 0, 18, 18, 3), 0, 204.5, "Y"); rot(lo, 180 + 15.6, "X", (0, 0, 0)); move(lo, (0, -48, 46)); g.add("body", lo, MS, tag="strut", uv=.95)
gs = prism(fillet([(-51, 74), (-51, 40), (-118, 21.6), (-104, 74)]), -2.2, 2.2); cut(gs, cyl((-10, -73, 55), 8.6, 20, "X", 24), cyl((-10, -94, 53), 5.4, 20, "X", 20)); g.add("body", gs, MS, bevel=.6, tag="gusset", uv=.8)
g.add("body", prism(fillet([(-19, -48, 5), (19, -48, 5), (19, 100, 5), (-19, 100, 5)]), -248, -243, "Y"), ST, bevel=.8, tag="buttplate", uv=.8)
bp = prism(fillet([(-248, -47, 2), (-248, 99, 2), (-266, 98, 9), (-275, 84, 12), (-272.6, 26, 70), (-275, -32, 12), (-266, -46, 9)]), -21, 21); cut(bp, *[box((0, -277, -18 + 16.0 * k), (60, 9, 5.4)) for k in range(6)], *[cyl((0, -290, z), 9.4, 30, "Y", 22) for z in (-8 + 38, )])
g.add("body", bp, "bumper", bevel=1.8, seg=2, tag="bumper", uv=.8); g.add("body", cyl((0, -262.5, 30), 8.6, 2.2, "Y", 22, .5), ST, tag="bumperbolt", uv=.7); g.add("body", hexbar((0, -267, 30), 10, 5, "Y"), ST, bevel=.6, tag="bumperbolt", uv=.8)
fm = tube((0, -206, 82), 18.6, 12.4, 128, "Y", 28, 2.2); g.add("body", fm, "foam_grip", tag="cheek", uv=.8)
for y in (-206, -98): g.add("body", tube((0, y, 82), 19.1, 17.6, 20, "Y", 28, .3), "ducttape", tag="cheektape", uv=1.0)
g.add("body", sweep(spline([(0, -226, 71), (9, -226, 66), (10, -226, 56), (0, -226, 52.6), (-10, -226, 56), (-9, -226, 66)], 4, True), 1.8, 8, closed=True), ST, tag="loop", hard=64)

# ------------------------------------------------------------------ jacket: a slotted shelf upright round the barrel, front plate, toothed brake
jk = prism(sq(0, BORE, 47, 47, 5), 203, Y1 - 8, "Y"); cut(jk, prism(sq(0, BORE, 40.6, 40.6, 3), 190, Y1 + 10, "Y"))
SL = [226 + 25.5 * k for k in range(9)]
for y in SL:
    for z in (BORE - 11.0, BORE + 11.0): cut(jk, prism(stadium(y - 6, z, y + 6, z, 3.4, 4), -40, 40))
    if y < 390: cut(jk, prism(stadium(0, y - 6, 0, y + 6, 4.6, 5), BORE + 10, BORE + 40, "Z"))
g.add("body", jk, "upright", bevel=.6, tag="jacket", uv=1.15)
g.add("body", lathe([(0, 0), (0, 14.6), (60, 14.6), (70, 13.0), (262, 13.0), (262, 0)], (0, 196, BORE), seg=32), SD, tag="barrel", uv=.6)
for s in (-1, 1): g.add("body", cyl((s * 15.4, 204, BORE - 15.4), 3.0, 240, "Y", 10), SB, tag="rod", uv=.35, share="rod")
g.add("body", prism(sq(0, 63.4, 53, 78, 5), 199, 206, "Y"), MS, bevel=1.2, seg=2, tag="collar", uv=.9)
fp = prism(sq(0, BORE, 52, 52, 5), Y1 - 9, Y1, "Y"); g.add("body", fp, MS, bevel=1.2, seg=2, tag="frontplate", uv=1.0)
for x in (-19.4, 19.4):
    for z in (BORE - 19.4, BORE + 19.4): g.add("body", bolt((x, Y1, z), (0, 1, 0), 7.6, 3.4, "hex", 6), ST, share="fpb", tag="hexbolt", uv=.9)
br = prism(sq(0, BORE, 37, 37, 3.5), Y1 + 6, MZ, "Y"); cut(br, cyl((0, Y1, BORE), 9.6, 100, "Y", 30))
for y in (Y1 + 17, Y1 + 36): cut(br, box((0, y + 5.4, BORE), (60, 10.8, 21)))                                                                  # two windows on each side
cut(br, box((0, y + 5.4, BORE + 18), (12, 10.8, 8)), box((0, Y1 + 22.4, BORE + 18), (12, 10.8, 8)), cyl((0, Y1 + 13, BORE), 12.4, 46, "Y", 30))
for x, z in ((0, 1), (0, -1), (1, 0), (-1, 0)): cut(br, box((x * 18.5, MZ - 3.6, BORE + z * 18.5), (12.4 if x == 0 else 12, 9.6, 12.4 if z == 0 else 12)))
g.add("body", br, "cutsteel", bevel=.8, tag="brake", uv=1.25); g.add("body", cyl((0, Y1 - 1, BORE), 13.0, 9, "Y", 28), SD, tag="barrel", uv=.7)

# hand guard: the rubber shoe of a fork-lift tine pushed over the jacket from below
gx = s_sub(s_ext([(-28, 82, 3), (-28.6, 60, 14), (-24, 37, 10), (24, 37, 10), (28.6, 60, 14), (28, 82, 3)], 232, 372, "Y", r=4.0), s_box((-23.7, 200, 47.6), (23.7, 420, 120), 3), k=.8)
def ribbed(p):
    y, z = p[:, 1], p[:, 2]; k = (y - 250) / 13.0; tri = np.abs(k - np.floor(k) - .5) * 2; m = np.clip((y - 247) / 5, 0, 1) * np.clip((357 - y) / 5, 0, 1) * np.clip((78 - z) / 5, 0, 1); return gx(p) + 2.3 * np.clip((tri - .42) / .3, 0, 1) * m
mold(g, "body", ribbed, (-31, 230, 35), (31, 374, 84), "rubber", vox=1.15, tris=3400, tag="handguard", uv=1.05)
for s in (-1, 1):
    for y in (239.5, 364.5): g.add("body", bolt((s * 28.2, y, 66), (s, 0, 0), 7.0, 2.4, "button", 16), ST, tag="hexbolt", share="hgb")
for i, r in enumerate(rail(384, 436, (-23.4, 0, BORE), (-1, 0, 0))): g.add("body", r, SD, bevel=.35, tag="siderail", uv=1.0 if i else .7)
g.add("body", box((0, 427, 98.4), (24, 44, 7.6)), SD, bevel=1.0, tag="riser", uv=.9); g.rail("body", 407, 447, (0, 0, TOP), (0, 0, 1), SD)

# ------------------------------------------------------------------ folding sights: square, like everything else
def irons(part, mat, fold):
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw)
    claw = lambda y, L: move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - L / 2, y + L / 2, "Y"), (0, 0, TOP - .4))
    z0 = TOP + 11; yr, yf = -20.0, 428.0
    for y, L in ((yr, 16), (yf, 18)): P(claw(y, L), SD, f"base{L}", bevel=.6); P(bolt((-12.6, y, TOP + 5), (-1, 0, 0), 6), SD, "bolt")
    r = prism(fillet([(-6.4, z0 - 1), (6.4, z0 - 1), (9.4, SIGHT - 8.4, 2), (9.8, SIGHT + 9.8, 2.4), (-9.8, SIGHT + 9.8, 2.4), (-9.4, SIGHT - 8.4, 2)]), yr - 1.8, yr + 1.8, "Y"); cut(r, prism(rrect(0, SIGHT, 13.4, 13.4, 2), yr - 9, yr + 9, "Y"))
    f = prism(fillet([(-9, z0 - 1), (9, z0 - 1), (12.4, z0 + 8, 2), (12.4, SIGHT + 6.6, 1.4), (8.8, SIGHT + 6.6, 1.4), (8.8, SIGHT - 8, 2.4), (-8.8, SIGHT - 8, 2.4), (-8.8, SIGHT + 6.6, 1.4), (-12.4, SIGHT + 6.6, 1.4), (-12.4, z0 + 8, 2)]), yf - 3, yf + 3, "Y")
    q = prism([(-1.9, SIGHT - 9), (1.9, SIGHT - 9), (1.3, SIGHT - 3.4), (-1.3, SIGHT - 3.4)], yf - 1.4, yf + 1.4, "Y"); t = prism([(-1.3, SIGHT - 3.4), (1.3, SIGHT - 3.4), (1.15, SIGHT), (-1.15, SIGHT)], yf - 1.4, yf + 1.4, "Y")
    if fold: rot(r, 90, "X", (0, yr, z0 + 1.2)); [rot(o, 90, "X", (0, yf, z0 + 1.2)) for o in (f, q, t)]
    P(r, SD, "ring", bevel=.5, uv=1.3); P(f, SD, "ears", bevel=.6, uv=1.1); P(q, SD, "post", bevel=.15); P(t, "paint_orange", "tip", bevel=.12)
    for s in (-1, 1): P(place(knurl_ring((0, 0, 0), 4.4, 4.2, 14, "Z", .5), (s * 6.6, yr, z0 + 2.4), (s, 0, 0)), SD, "knob")
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ bolt: a square block, its handle is a small door plate that says PULL
bb = prism(fillet([(-12.4, 60.4, 1.5), (12.4, 60.4, 1.5), (12.4, 86, 1.5), (-12.4, 86, 1.5)]), 84, 165, "Y"); cut(bb, box((12.4, 146, 74), (5, 30, 7)), box((0, 92, 88), (12, 12, 8)), box2((-20, 100, 58), (20, 140, 62.4))); g.add("bolt", bb, SB, bevel=.7, tag="bolt", uv=1.0)
g.add("bolt", prism(fillet([(130, 72, 1), (166.4, 71.6, 1), (166.4, 76.4, 1), (130, 76, 1)]), 10.4, 13.4), ST, bevel=.4, tag="extractor", uv=1.2)
g.add("bolt", box((-19, 156, 87.4), (18, 15, 7.6)), ST, bevel=1.0, tag="handle", uv=1.1)
pp = prism(fillet([(136, 76.6, 4), (173, 76.6, 4), (173, 98.4, 4), (136, 98.4, 4)]), -31.8, -27.4); g.add("bolt", pp, "cutsteel", bevel=.9, seg=2, tag="paddle", uv=1.5)
lip = prism(fillet([(136, 77.6, 2.4), (140.6, 77.6, 2), (140.6, 97.4, 2), (136, 97.4, 2.4)]), -44, -29); g.add("bolt", lip, "cutsteel", bevel=1.3, seg=2, tag="paddle", uv=1.2)

# ------------------------------------------------------------------ the drum
M = "mag"
def lobes(r, d, n=16, k=6): return [((r - d * (abs(math.sin(math.pi * j / k)) ** 3 if False else (1 - abs(math.cos(math.pi * j / k))) ** 1.6)) * math.cos(2 * math.pi * (i + (j / k - .5)) / n), ZD + (r - d * (1 - abs(math.cos(math.pi * j / k))) ** 1.6) * math.sin(2 * math.pi * (i + (j / k - .5)) / n)) for i in range(n) for j in range(k)]
dr = prism([(x, z) for x, z in lobes(RD, 4.2)], YD - 37, YD + 37, "Y"); g.add(M, dr, "drumred", bevel=.0, tag="drum", uv=.95, hard=38)
for y0, d in ((YD - 41, 1), (YD + 36.4, -1)):                              # end plates with a rolled rim
    q = [(0, 0), (0, 58), (1.0, 61), (0, 64), (0, RD + 1.2), (1.4, RD + 2.6), (3.2, RD + 2.6), (4.6, RD + 1.2), (4.6, 0)]; g.add(M, lathe(q if d > 0 else [(4.6 - t, r) for t, r in q][::-1], (0, y0, ZD), seg=56), "drumred", tag="plate", uv=1.05 if d > 0 else .85)
for i in range(16):                                                        # one hole for each shell: brass that is still there shines through
    a = 2 * math.pi * (i + .5) / 16; x, z = 50.5 * math.cos(a), ZD + 50.5 * math.sin(a)
    g.add(M, place(lathe([(-.4, 0), (-.4, 4.6), (.7, 4.6), (.7, 3.4), (-.2, 3.2), (-.2, 0)], axis="Z", seg=10), (x, YD - 41, z), (0, -1, 0)), "brass", tag="peep", share="peep", uv=1.0)
for i in range(8):
    a = 2 * math.pi * i / 8 + math.pi / 8
    for y, d in ((YD - 41, -1), (YD + 41, 1)): g.add(M, bolt((66.4 * math.cos(a), y, ZD + 66.4 * math.sin(a)), (0, d, 0), 5.6, 2.2, "hex", 6), ST, tag="drumbolt", share="drb")
g.add(M, lathe([(0, 0), (0, 12.4), (-2.2, 12.4), (-3.4, 11.2), (-3.4, 0)][::-1], (0, YD - 41, ZD), seg=28), ST, tag="hub", uv=1.1); g.add(M, bolt((0, YD - 44.4, ZD), (0, -1, 0), 12, 4, "hex", 6), ST, tag="hub")
g.add(M, lathe([(0, 0), (0, 19), (5, 19), (7, 17), (7, 9), (13, 9), (13, 0)], (0, YD + 41, ZD), seg=32), ST, tag="hub", uv=1.0); ky = prism(fillet([(-26, -5, 4.4), (26, -5, 4.4), (26, 5, 4.4), (-26, 5, 4.4)]), YD + 49, YD + 55, "Y"); move(ky, (0, 0, ZD)); rot(ky, 32, "Y", (0, YD, ZD)); g.add(M, ky, ST, bevel=1.2, seg=2, tag="key", uv=1.1)
tw = prism(rrect(0, YD, 29.6, 73.4, 2), -2, 50, "Z"); cut(tw, prism(rrect(0, YD + 1, 23.4, 68, 2), 30, 60, "Z")); g.add(M, tw, ST, bevel=.8, tag="tower", uv=.9)
sh = prism(fillet([(-25, 6, 3), (25, 6, 3), (34, -4, 6), (52, -22), (-52, -22), (-34, -4, 6)]), YD - 36, YD + 36, "Y"); g.add(M, sh, "drumred", bevel=1.2, seg=2, tag="shoulder", uv=.9)
for s in (-1, 1): g.add(M, prism([(s * 14.8, 40), (s * 14.8, 54), (s * 9.4, 57.4), (s * 8.4, 56.2), (s * 12.6, 53), (s * 12.6, 40)][::s], YD - 24, YD + 30, "Y"), ST, bevel=.4, tag="lips", uv=.8)
P = lambda o: move(o, (0, YD - 33, 46.4))
g.add(M, P(lathe([(1.2, 0), (1.2, 2.9), (.5, 3.3), (0, 3.4), (0, 10.6), (.5, 11.15), (1.5, 11.15), (2.0, 10.4), (15.6, 10.4), (16.6, 10.1), (16.6, 0)], seg=24)), "brass", tag="brass", share="brass", uv=.9)
h = lathe([(15.4, 0), (15.4, 10.2), (59, 10.2), (63.2, 9.9), (65.2, 8.6), (64.6, 7.2), (62.6, 3.0), (62.0, 0)], seg=24); cut(h, *[rot(box((0, 65.6, 0), (15.5, 3.4, .8)), 60 * k, "Y") for k in range(3)]); g.add(M, P(h), "hull", tag="hull", share="hull", uv=.9)

# ------------------------------------------------------------------ sockets
g.socket("muzzle", (0, MZ, BORE)); g.socket("eject", (26, 128, 74), fwd=(1, -.2, .35)); g.socket("sight", (0, 92, TOP + 9)); g.socket("iron_eye", (0, -150, SIGHT)); g.socket("under", (0, 302, 37.4), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 302, 44)); g.socket("stock", (0, -274, 26)); g.socket("laser", (-32.4, 410, BORE), up=(-1, 0, 0))
g.socket("grip", (-RD - 2, YD, ZD), fwd=(0, 1, 0), up=(0, 0, 1), on=M)

# ------------------------------------------------------------------ marks: welds, signs of the store, stencils, what a drum full of shells does to paint
def seam(a, b, only, w=2.3, heat=5): g.marks.append(dict(kind="seam", a=a, b=b, w=w, heat=heat, only=only))
for s in (-1, 1):
    seam((s * 26.5, 199, 28), (s * 26.5, 199, 98), ["collar", "wall"], 2.2); seam((s * 25.4, 104, 28.6), (s * 25.4, 197, 28.6), ["well", "wall"], 2.4); seam((s * 22, -43.4, 36), (s * 22, -43.4, 96), ["block", "wall", "receiver"], 2.4)
    seam((s * 9, -52, 46), (s * 9, -52, 60), ["strut", "block"], 2.2); seam((s * 2.2, -52, 60), (s * 2.2, -52, 74), ["gusset", "block"], 1.8); seam((s * 2.2, -53, 71.4), (s * 2.2, -103, 71.4), ["gusset", "tube"], 1.8, 6)
    seam((s * 11, -243.4, 71), (s * 11, -243.4, 93), ["tube", "buttplate"], 2.2, 7); seam((s * 9, -243.4, -14), (s * 9, -243.4, 4), ["strut", "buttplate"], 2.2, 7)
seam((-11, -243.4, 93), (11, -243.4, 93), ["tube", "buttplate"], 2.2, 7); seam((-24, 206, 98), (24, 206, 98), ["collar", "jacket"], 2.0, 8); seam((-14, 206, 95.5), (14, 206, 95.5), ["collar", "jacket"], 1.8, 8)
W = ["wall"]
g.text("STAMPEDE", (-25.4, 151.5, 66.2), "L", 7.4, 0, "white", font="print", only=W); g.text("12 GA  AUTO", (-25.4, 171, 88.8), "L", 2.7, .16, only=W); g.text("SER. VC-0500-1127", (-25.4, -3, 88.2), "L", 2.5, .16, only=W); g.text("VALUE CENTER LOADING DOCK", (25.4, 44, 87.4), "R", 2.9, .16, only=W)
g.label("auto_door", (-25.4, -8, 52), "L", 24, 24, rot=6, wear=.42, only=W); g.label("form_line", (25.4, 33, 74.0), "R", 50, 14.4, rot=-1.2, wear=.45, only=W)
g.text("OPEN", (-25.4, 33, 80.6), "L", 2.7, .16, "white", only=W); g.text("CLOSED", (-25.4, -4.5, 72.2), "L", 2.7, .16, "red", only=W); g.text("PULL", (-36.6, 136, 87.5), "K", 4.6, .24, "black", rot=90, only="paddle")
g.emboss("occupancy", (0, YD - 41, ZD), "K", 90, 90, 0, "white", only="plate", reach=4); g.text("16", (0, YD + 41, ZD - 34), "F", 20, 0, "white", font="print", only="plate", reach=5); g.text("KEEP CLEAR", (0, YD + 41, ZD + 34), "F", 6.4, 0, "white", font="print", only="plate", reach=5)
g.text("PUSH", (0, -274, 73.6), "K", 9.6, 0, "white", font="print", only="bumper", reach=9)
for s, sd in ((-1, "L"), (1, "R")): g.stipple([(28, 25), (24, 6), (8, -50), (-34, -50), (-26, -20), (-12, 22)], sd, "hexes", 3.0, .30, only="grip")
for x, z in ((-1, 1), (1, 1)): g.marks.append(dict(kind="rust", at=(x * 26, 199, 92), r=26, amount=.55, only=["collar", "wall", "jacket"]))
g.marks.append(dict(kind="rust", at=(0, -243, 80), r=34, amount=.6, only=["tube", "buttplate"])); g.marks.append(dict(kind="rust", at=(0, -50, 50), r=30, amount=.5, only=["strut", "block", "gusset"])); g.marks.append(dict(kind="heat", at=(0, 206, BORE), axis=(0, 1, 0), t=(120, 246), only=["frontplate"], amount=.6)); g.marks.append(dict(kind="heat", at=(0, Y1, BORE), axis=(0, 1, 0), t=(-30, 60), only=["brake", "barrel"], amount=.8))
g.wear((-34, 155, 87), 34, .8, "rub"); g.wear((0, 302, 48), 78, .55, "rub"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((-26, 20, 72), 30, .6, "rub"); g.wear((0, 180, 100), 60, .35, "rub"); g.wear((0, 60, 104), 90, .35, "rub"); g.wear((-36, YD, ZD), 66, .55, "rub"); g.wear((0, YD, -128), 60, .7, "rub"); g.wear((0, -262, 30), 80, .5, "dirt"); g.wear((0, -200, 98), 60, .5, "rub")
g.wear((27, 118, 70), 40, .8, "brass"); g.wear((27, 110, 66), 46, .35, "soot"); g.wear((0, MZ, BORE), 54, 1.0, "soot"); g.wear((-26, 60, 92), 60, .45, "smudge"); g.wear((0, 420, 96), 50, .4, "smudge"); g.wear((0, YD, 20), 44, .5, "dirt"); g.wear((0, 300, 40), 60, .4, "dirt")
g.extra.update(mid=(0, 120, 40), hold=dict(pos=(.100, .245, -.180), yaw=2.2, pitch=2.0, roll=-1.5))
done(g, ((0, -150, SIGHT), (-95, -240, 180)))
