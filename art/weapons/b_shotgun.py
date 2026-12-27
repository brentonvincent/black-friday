"""Doorbuster - pump shotgun. Theme: door hardware. A door-hinge folding joint, a crash-bar pump lettered PULL and PUSH, a peephole rear sight and a toothed
muzzle that would go through a lock. 12 gauge, 8 rounds. The bolt and both action bars belong to the pump part, so the ejection port opens when it is pulled."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *

BORE, TUBE, TOP = 80.0, 51.0, 100.0
SIGHT = TOP + 9 + 17.0
g = Gun("wpn_shotgun")
SH = [(-33.4, 23.0 + 25.4 * i) for i in range(6)]                       # shells in the side carrier, brass up
g.part("pump", (0, 370, TUBE)); g.part("shell", (SH[5][0], SH[5][1], 62)); g.part("trigger", (0, 44, 33)); g.part("magx", (0, 120, 38), socket=False); g.part("irons_down", (0, 0, 0), socket=False)
IR = "wpn_shotgun_irons"; g.extra["same_uv"] = [IR]; SD, PO, PK, OAK = "steel_hard", "polymer_hard", "park", "oak"
R = lambda ob, k: rot(ob, k, "Y", (0, 0, BORE))

# ------------------------------------------------------------------ receiver
rc = prism(mirror2([(0, 36), (16.0, 36), (19, 39), (19, 87.5), (11.4, TOP), (0, TOP)]), -24, 190, "Y")
common(rc, prism(fillet([(-24, 30), (190, 30), (190, 110), (-12, 110), (-12, TOP), (-24, 89)]), -30, 30))
cut(rc, prism(rrect(0, 66, 28, 53, 5), -18, 182, "Y"))
cut(rc, prism(fillet([(85, 69, 4), (166, 69, 4), (166, 86, 4), (158, 93, 4), (85, 93, 4)]), 4, 40))              # ejection port
cut(rc, prism(fillet([(-11.6, 78, 5), (11.6, 78, 5), (11.6, 164, 9), (-11.6, 164, 9)]), 20, 45, "Z"))      # loading port
cut(rc, prism(fillet([(70, 60, 2.5), (178, 60, 2.5), (178, 43, 2.5), (62, 43, 2.5), (54, 51, 3)]), 18.0, 30))                     # weight pocket, right
cut(rc, prism(fillet([(-14, 43, 2.5), (42, 43, 2.5), (56, 58, 3), (62, 66, 3), (74, 66, 2), (74, 87, 4), (-14, 87, 4)]), 18.2, 30))
for s in (-1, 1): cut(rc, box((s * 15, 188, 55), (4.2, 24, 11.5)))                                                               # action bar slots
g.add("body", rc, PK, bevel=.8, seg=2, tag="receiver", uv=1.1)
g.add("body", box2((-13, -17.5, 41), (13, -17.0, 92)), SD, tag="inside", uv=.3)
lf = prism(fillet([(-9.8, 80), (9.8, 80), (9.8, 160, 5), (5.5, 160, 2), (5.5, 134, 5), (-5.5, 134, 5), (-5.5, 160, 2), (-9.8, 160, 5)]), 41, 42.8, "Z"); rot(lf, -3, "X", (0, 80, 42)); g.add("body", lf, "steel_bright", bevel=.4, tag="lifter")
for y, z in ((-6, 48), (50, 48)):
    for s in (-1, 1): g.add("body", pin((s * 19, y, z), (s, 0, 0), 5.6, .7), "steel_worn", share="pin5", tag="pin")
g.add("body", lathe([(0, 13), (0, 17.4), (1, 18.2), (10, 18.2), (11, 17.4), (11, 13)], (0, 189.5, TUBE), closed=True, seg=36), SD, tag="nut")
for i, r in enumerate(rail(-11, 187, (0, 0, TOP - .4))): g.add("body", r, PK, bevel=.4 if i else .3, tag="rail", uv=1.2 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)

# ------------------------------------------------------------------ trigger housing, safety, slide release
th = prism(fillet([(-24, 38), (78, 38), (80, 31, 2), (74, 25, 3), (22, 25.5, 6), (-2, 30, 10), (-24, 36.5, 3)]), -12.6, 12.6); cut(th, box((0, 42, 30), (8.4, 22, 30))); g.add("body", th, PO, bevel=.9, seg=2, tag="lower")
gd = prism(fillet([(15, 17), (21, 0, 6), (31, -9, 7), (60, -9, 9), (75, 6, 9), (80.5, 25, 4), (80.5, 32), (73.5, 32), (73, 23, 4), (67.5, 7.5, 6), (57, -3.4, 6), (34, -3.4, 5), (27.5, 4, 5), (24, 19)]), -7.4, 7.4); g.add("body", gd, PO, bevel=1.3, seg=2, tag="guard", uv=1.1)
g.add("body", cyl((-16.2, 64, 31.2), 4.4, 32.4, "X", 20, .6), "steel_worn", tag="safety"); g.add("body", tube((-15.0, 64, 31.2), 4.75, 4.2, 1.3, "X", 20), "paint_red", tag="safety")
sr = prism(fillet([(75, 26, 2), (88, 26, 2), (90, 36, 2), (77, 36, 2)]), -18.4, -12); cut(sr, *[box((-18.8, 78.6 + 3 * k, 31), (1.8, 1.1, 14)) for k in range(4)]); g.add("body", sr, SD, bevel=.5, tag="release")
tr = prism(fillet([(38, 38), (47, 38), (48, 27, 5), (44.6, 17.5, 9), (47.5, 5.5, 2), (44, 3.4, 1.5), (38.4, 13, 7), (37.6, 27, 6)]), -3.9, 3.9); g.add("trigger", tr, "steel_bright", bevel=1.0, seg=2, tag="trigger")

# ------------------------------------------------------------------ barrel, heat shield, magazine tube
g.add("body", lathe([(0, 9.4), (0, 15.4), (13, 15.4), (15, 12.4), (447, 12.4), (447, 9.4)], (0, 189, BORE), seg=32, closed=True), SD, tag="barrel", uv=.7)
a0 = [(17.4 * math.cos(math.radians(t)), BORE + 17.4 * math.sin(math.radians(t))) for t in np.linspace(-22, 202, 19)]; a1 = [(15.9 * math.cos(math.radians(t)), BORE + 15.9 * math.sin(math.radians(t))) for t in np.linspace(202, -22, 19)]
hs = prism(a0 + a1, 212, 514, "Y")
for k in range(8):
    for t, sh in ((0, 0), (-54, 6), (54, 6), (-94, 0), (94, 0)): cut(hs, R(prism(fillet([(-3.1, 226 + sh + 35 * k, 3), (3.1, 226 + sh + 35 * k, 3), (3.1, 251 + sh + 35 * k, 3), (-3.1, 251 + sh + 35 * k, 3)], tol=.35), BORE + 8, BORE + 30, "Z"), t))
g.add("body", hs, SD, tag="shield", uv=1.15)
for y in (213, 503):
    g.add("body", prism([(18.7 * math.cos(math.radians(t)), BORE + 18.7 * math.sin(math.radians(t))) for t in np.linspace(-24, 204, 25)] + [(17.2 * math.cos(math.radians(t)), BORE + 17.2 * math.sin(math.radians(t))) for t in np.linspace(204, -24, 25)], y, y + 10, "Y"), SD, bevel=.3, tag="band")
    for s in (-1, 1): g.add("body", bolt((s * 18.4, y + 5, BORE + 2), (s, 0, 0), 6, kind="slot"), "steel_worn", share="sl6", tag="bolt")
g.add("body", cyl((0, 189, TUBE), 13.0, 414, "Y", 32), SD, tag="tube", uv=.7)
cp = knurl_ring((0, 602, TUBE), 14.8, 15, 22, "Y", .8); g.add("body", cp, SD, tag="cap", uv=.8)
g.add("body", lathe([(0, 14.0), (5, 13.4), (8.5, 10.5), (10, 6), (10, 0)], (0, 617, TUBE), seg=32), SD, tag="cap", uv=.8)
cl = prism(fillet([(-9, TUBE - 17.4, 7), (9, TUBE - 17.4, 7), (17.4, TUBE - 5, 8), (17.4, TUBE + 6, 7), (13.2, 66, 3), (16.4, BORE - 5, 6), (16.4, BORE + 7, 7), (9.5, BORE + 16.4, 5), (-9.5, BORE + 16.4, 5), (-16.4, BORE + 7, 7), (-16.4, BORE - 5, 6), (-13.2, 66, 3), (-17.4, TUBE + 6, 7), (-17.4, TUBE - 5, 8)]), 564, 598, "Y")
for s in (-1, 1): cut(cl, prism(stadium(572, 51, 590, 51, 3.2), 14.8 if s > 0 else -30, 30 if s > 0 else -14.8)); g.add("body", bolt((s * 13.6, 581, 66), (s, 0, 0), 7, 3), "steel_worn", share="cb7", tag="bolt")
g.add("body", cl, PK, bevel=1.0, seg=2, tag="clamp")
lp = sweep(spline([(-14, 575, 41), (-20, 573, 38), (-23, 568, 30), (-23, 572, 21), (-23, 581, 18), (-23, 590, 21), (-23, 594, 30), (-20, 589, 38), (-14, 587, 41)], 4), 1.7, 8); g.add("body", lp, "steel_worn", tag="loop")

# ------------------------------------------------------------------ muzzle: a crown like a hole saw, with gas slots
mz = lathe([(0, 9.4), (0, 13.6), (2.5, 14.6), (9, 14.6), (11, 16.6), (72, 16.6), (74, 15.6), (74, 10.6), (71, 9.4)], (0, 636, BORE), seg=40, closed=True)
for k in range(8): cut(mz, R(prism([(698, BORE - 1.6), (711, BORE - 5.4), (711, BORE + 5.4), (698, BORE + 1.6)], 4, 26), 45 * k + 22.5))
for k in range(6):
    for j in range(2): cut(mz, R(prism([(p[0], p[1]) for p in stadium(655 + 19 * j, BORE - 3.6, 664 + 19 * j, BORE + 3.6, 2.5, 3)], 4, 26), 60 * k + 30))
g.add("body", mz, SD, bevel=.55, tag="muzzle", uv=1.2, angle=32)

# ------------------------------------------------------------------ front sight on the clamp, folding peephole at the back
fs = prism(fillet([(566, 95), (598, 95), (595, 104, 3), (590, SIGHT - 1, 1), (585, SIGHT, .6), (581, SIGHT - 7, 3), (572, 103, 5)]), -1.7, 1.7); g.add("body", fs, SD, bevel=.3, tag="front", uv=1.2)
for s in (-1, 1): e = prism(fillet([(566, 95), (598, 95), (598, 102, 2), (594, SIGHT + 5, 3), (582, SIGHT + 5, 3), (570, 104, 5)]), *((-9.6, -7.2) if s < 0 else (7.2, 9.6))); cut(e, cyl((-20, 588, 112), 3.4, 40, "X", 16)); g.add("body", e, SD, bevel=.5, tag="front")
g.add("body", cyl((0, 580.2, SIGHT - 2.0), 1.6, 6.5, "Y", 12), "paint_white", tag="dot", material="wpn_glow_green")
def rear(part, mat, fold):
    y = -1.0; b = prism([(-12.6, 2.5), (-12.6, 8.5), (-9.6, 11.4), (9.6, 11.4), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - 8, y + 9, "Y"); move(b, (0, 0, TOP - .4)); g.add(part, b, SD, bevel=.5, tag="iron", material=mat)
    g.add(part, bolt((-12.6, y, TOP + 5), (-1, 0, 0), 6, kind="slot"), "steel_worn", tag="iron", material=mat, share="ib" + part)
    p = lathe([(-2.4, 6.3), (-2.4, 7.5), (-1.3, 8.6), (1.3, 8.6), (2.4, 7.5), (2.4, 6.3), (.9, 5.6), (-.9, 5.6)], (0, y, SIGHT), seg=36, closed=True); st = prism([(-6.4, TOP + 10), (6.4, TOP + 10), (4.8, SIGHT - 7.0), (-4.8, SIGHT - 7.0)], y - 1.9, y + 1.9, "Y"); q = [(p, SD, .35), (st, SD, .5)]
    for o, m, b in q:
        if fold: rot(o, 90, "X", (0, y, TOP + 12.4))
        g.add(part, o, m, bevel=b if o is st else 0, tag="iron", material=mat, uv=1.4)
    k = place(knurl_ring((0, 0, 0), 4.4, 5, 14, "Z", .5), (6.6, y, TOP + 13), (1, 0, 0)); g.add(part, k, SD, tag="iron", material=mat)
rear("body", IR, False); rear("irons_down", None, True)

# ------------------------------------------------------------------ side carrier with six shells
pl = prism(fillet([(6, 42, 4), (168, 42, 4), (172, 48, 4), (172, 82, 4), (168, 87, 4), (6, 87, 4), (2, 82, 4), (2, 48, 4)]), -22.0, -18.9)
g.add("body", pl, PK, bevel=.6, tag="carrier")
bk = prism(fillet([(-38.2, 9, 2), (-21.8, 5), (-21.8, 167), (-38.2, 163, 2)][::-1]), 49, 74, "Z")
cut(bk, *[cyl((x, y, 20), 10.75, 90, "Z", 28) for x, y in SH])
g.add("body", bk, PO, bevel=.7, tag="carrier", uv=1.1)
for y in (-0.5, 174.5): g.add("body", bolt((-19, y, 78 if y > 100 else 52), (-1, 0, 0), 7, kind="button"), "steel_worn", share="bt7", tag="bolt")
def shell(part, x, y, keep=True):
    z = 96.0; f = lambda prof: [(-t, r) for t, r in prof]
    g.add(part, lathe(f([(1.2, 0), (1.2, 2.9), (.5, 3.3), (0, 3.4), (0, 10.6), (.5, 11.15), (1.5, 11.15), (2.0, 10.5), (15.6, 10.5), (16.6, 10.1), (16.6, 0)]), (x, y, z), "Z", 28), "brass", tag="brass", share="brass", uv=1.1)
    h = lathe(f([(15.4, 0), (15.4, 10.25), (59, 10.2), (63.2, 9.9), (65.2, 8.6), (64.6, 7.2), (62.6, 3.0), (62.0, 0)]), (x, y, z), "Z", 28)
    cut(h, *[rot(box((x, y, z - 65.6), (15.5, .8, 3.4)), 60 * k, "Z", (x, y, 0)) for k in range(3)]); g.add(part, h, "hull", tag="hull", share="hull", uv=1.1)
for i in range(5): shell("body", *SH[i])
shell("shell", *SH[5])

# ------------------------------------------------------------------ hinge joint and stock
hb = prism(fillet([(-24, 41, 1), (-24, 88, 1), (-34.5, 88, 2), (-34.5, 41, 2)]), -15, 18.4); g.add("body", hb, SD, bevel=.9, seg=2, tag="hinge", uv=1.1)
kn = lathe([(0, 0), (0, 4.6)] + [p for k in range(5) for p in ((.1 + 9.2 * k, 4.6), (8.5 + 9.2 * k, 4.6), (8.6 + 9.2 * k, 3.8), (9.2 + 9.2 * k, 3.8))] + [(46, 3.8), (46.1, 0)], (-18.6, -29.4, 41.5), "Z", 20); g.add("body", kn, "steel_worn", tag="hinge")
for z, s in ((41.5, -1), (87.5, 1)): g.add("body", lathe([(-1, 0), (-1, 3.2), (.6 , 3.4), (1.6, 2.4), (3.2, 3.2), (5.2, 2.6), (6.6, 0)] if s > 0 else [(1, 0), (1, 3.2), (-.6, 3.4), (-1.6, 2.4), (-3.2, 3.2), (-5.2, 2.6), (-6.6, 0)], (-18.6, -29.4, z), "Z", 16), "steel_worn", tag="hinge")
ga, gb_ = (0, 13, 41), (0, -19, -57)
gr = s_grip(ga, gb_, [(0, 27, 26, 13.8), (.1, 23.5, 25, 14.0), (.2, 21.2, 25, 14.6), (.34, 24.6, 25.6, 15.6), (.45, 22.6, 26, 16.2), (.58, 24.4, 26, 16.2), (.69, 22.4, 25.6, 15.8), (.82, 23.6, 25.2, 15.2), (.93, 25.8, 26.4, 15.6), (1, 28.5, 27.6, 16.4)], 2.45, 3.4, soft=7)
wd = swell([-268, -190, -110, -60, -34], [18, 15.6, 14.2, 15.2, 16.8])
bt = s_ext([(-33, 87.5, 3), (-52, 88, 14), (-96, 82, 40), (-140, 82, 40), (-269, 85, 2), (-269, -36, 6), (-250, -36, 14), (-176, 3, 40), (-108, 19, 26), (-44, 14, 18), (-20, 30, 8), (-33, 40, 3)], -20, 20, r=5.5, half=wd)
hole = s_ext([(-112, 61, 10), (-246, 60, 11), (-246, -4, 13), (-226, -4, 14), (-122, 40, 12)], -30, 30, r=2.0)
grn = s_add(gr, bt, k=14); stock = s_sub(grn, hole, s_box((-30, -10, 36.6), (30, 60, 80), .8), s_box((-30, -33.6, 36.6), (30, 60, 110), .8), k=5)
mold(g, "body", stock, (-24, -270, -64), (24, 48, 92), OAK, vox=1.15, tris=4400, tag="stock", uv=.95)
lf = prism(fillet([(-31, 43.5, 1), (-31, 82.0, 1), (-60, 80.0, 7), (-60, 46.0, 7)]), -2.2, 0)                                      # door hinge: one leaf on the wood, three countersunk screws
hs = [(-39.0, 74.5), (-39.0, 51.0), (-51.5, 63.0)]; cut(lf, *[lathe([(-3.2, 0), (-3.2, 5.0), (.2, 1.6), (.2, 0)], (0, y, z), "X", 20) for y, z in hs]); w3 = [lathe([(-2.0, 0), (-2.0, 3.6), (-1.8, 3.75), (-.2, 2.0), (-.2, 0)], (0, y, z), "X", 20) for y, z in hs]
for k, o in enumerate(w3): cut(o, rot(box((-2.0, *hs[k]), (1.6, 9, 1.0)), 28 + 47 * k, "X", (0, *hs[k])))
for o in (lf, *w3): rot(o, 2.6, "Z", (0, -31, 0)); move(o, (-16.2, 0, 0))
g.add("body", lf, SD, bevel=.35, tag="leaf", uv=1.2); [g.add("body", o, "steel_bright", tag="leafscrew", uv=1.1) for o in w3]
for s in (-1, 1): g.add("body", bolt((s * 16.3, -43, 31), (s, 0, 0), 8.2, 1.0, "slot"), "steel_bright", share="gs", tag="gripscrew"); g.add("body", place(tube((0, 0, -3.0), 6.2, 4.2, 3.2, "Z", 24, .4), (s * 16.3, -43, 31), (s, 0, 0)), "brass", share="gw", tag="gripscrew")
pad = prism(fillet([(-268.5, -37, 1), (-268.5, 86, 1), (-283, 85, 6), (-289, 62, 14), (-287.5, 20, 60), (-289.5, -20, 14), (-283, -37, 5)]), -18.2, 18.2); cut(pad, *[box((0, -290, -24 + 12 * k), (60, 9, 4)) for k in range(9)]); g.add("body", pad, "rubber", bevel=1.4, seg=1, tag="pad", uv=.8)
for s in (-1, 1): g.add("body", place(tube((0, 0, -4), 7.6, 4.6, 5, "Z", 24, .5), (s * 15.9, -234, 73), (s, 0, 0)), SD, tag="qd")

# ------------------------------------------------------------------ pump: crash-bar forend, action bars, bolt
sec = s_ext([(-21, 71, 3), (-24.6, 50, 10), (-15, 24.5, 11), (15, 24.5, 11), (24.6, 50, 10), (21, 71, 3)], 292, 452, "Y", r=3.0)
def ribbed(p):
    y, z = p[:, 1], p[:, 2]; k = (np.abs(y - 372) - 26) / 11.5; tri = np.abs(k - np.floor(k) - .5) * 2; gro = np.clip((tri - .35) / .35, 0, 1); gro = gro * gro * (3 - 2 * gro); m = np.clip(k, 0, 1) * np.clip((452 - 6 - y) / 4, 0, 1) * np.clip((y - 292 - 6) / 4, 0, 1) * np.clip((67 - z) / 4, 0, 1)
    return sec(p) + 2.7 * gro * np.minimum(m, 1)
stop = s_ext([(432, 40), (452, 40), (454, 20, 3), (447, 12, 4), (440, 17, 6)], -12, 12, r=3.0)
fo = s_sub(s_add(ribbed, stop, k=7), s_cyl((0, 280, TUBE), (0, 470, TUBE), 14.2, .5), s_cyl((0, 280, BORE), (0, 470, BORE), 19.6, .5), s_box((-30, 280, 71), (30, 470, 100), .5), k=1.2)
mold(g, "pump", fo, (-27, 290, 8), (27, 456, 74), OAK, vox=1.0, tris=4300, tag="pump", uv=1.05)
for s in (-1, 1): g.add("pump", box((s * 15, 226, 55), (2.6, 146, 9)), "steel_worn", bevel=.4, tag="bar")
g.add("pump", tube((0, 288.5, TUBE), 16.6, 13.3, 8, "Y", 32, .5), "steel_worn", tag="bar", uv=.6)
bo = cyl((0, 86, BORE), 12.6, 82, "Y", 36, .6); cut(bo, box2((-20, 80, 88.6), (20, 126, 110))); cut(bo, prism(stadium(98, BORE + 1, 120, BORE + 1, 2.2), 9, 20)); g.add("pump", bo, "steel_bright", bevel=.4, tag="bolt", uv=1.1)
g.add("pump", prism(fillet([(148, BORE - 4, 1), (169, BORE - 3, 1), (169, BORE + 3, 1), (148, BORE + 4, 1)]), 9, 13.2), SD, bevel=.4, tag="bolt"); g.add("pump", box((0, 130, 60), (18, 92, 16)), "steel_worn", bevel=.8, tag="bolt", uv=.5)

# ------------------------------------------------------------------ extended magazine: a longer tube that slips over the cap
g.add("magx", cyl((0, 599, TUBE), 15.6, 84, "Y", 32, .8), SD, tag="tube"); g.add("magx", knurl_ring((0, 683, TUBE), 16.6, 14, 24, "Y", .9), SD, tag="cap"); g.add("magx", lathe([(0, 15.4), (4, 14.8), (8, 11.5), (9.6, 6), (9.6, 0)], (0, 697, TUBE), seg=32), SD, tag="cap")

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 710, BORE)); g.socket("eject", (21, 118, 84), fwd=(1, -.2, .35)); g.socket("sight", (0, 84, TOP + 9)); g.socket("iron_eye", (0, -150, SIGHT)); g.socket("under", (0, 372, 24.5), up=(0, 0, -1)); g.socket("under", (0, 372, 24.5), up=(0, 0, -1), on="pump")
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 372, 36)); g.socket("mag", (0, 120, 38)); g.socket("stock", (0, -289, 26)); g.socket("laser", (-17.4, 581, 51), up=(-1, 0, 0))
g.text("DOORBUSTER", (19, 30, 78), "R", 5.2, font="engrave"); g.text("12 GA  2 3/4 IN", (19, 30, 70), "R", 2.8); g.text("SER. VC-1127-0412", (19, 24, 53), "R", 2.5); g.text("VALUE CENTER SPORTING  MOD. DB-12", (-12.4, 420, BORE), "L", 2.6, reach=4)
g.text("PULL", (-24, 372, 53), "L", 6.0, reach=5, depth=.3); g.text("PUSH", (24, 372, 53), "R", 6.0, reach=5, depth=.3)
g.label("doorbuster", (-14.4, -86, 57), "L", 35, 35, rot=7, reach=6, wear=.42, only="stock")
for s, sd in ((-1, "L"), (1, "R")): g.stipple([(9, 22), (26, 20), (17, -8), (4, -48), (-32, -50), (-24, -20), (-12, 20)], sd, "diamond", 1.7, .28, only="stock")
g.wear((0, 372, 46), 70, .8, "rub"); g.wear((22, 110, 72), 34, .8, "brass"); g.wear((0, 700, BORE), 40, .9, "soot"); g.wear((0, 0, 0), 60, .7, "smudge"); g.wear((-30, 90, 95), 50, .5, "smudge"); g.wear((0, -200, 86), 60, .5, "rub")
g.wear((-19, 40, 96), 40, .7, "rub"); g.wear((0, 60, 38), 46, .8, "rub"); g.wear((0, 100, 104), 90, .4, "rub"); g.wear((19, 120, 78), 46, .6, "rub"); g.wear((0, 566, 60), 46, .55, "rub"); g.wear((0, -60, 86), 44, .5, "rub"); g.wear((-14, -20, 20), 60, .7, "rub"); g.wear((-17, -45, 66), 26, .5, "rub"); g.wear((0, 360, 98), 120, .35, "rub"); g.wear((0, -283, 20), 60, .5, "rub"); g.wear((0, 330, 28), 60, .5, "smudge"); g.wear((0, -110, 30), 50, .4, "dirt")
g.marks.append(dict(kind="slide", at=(0, 380, TUBE), r=(17, 196), amount=.95, only=["tube"])); g.marks.append(dict(kind="slide", at=(0, 226, 55), r=(30, 80), amount=.9, only=["bar"])); g.marks.append(dict(kind="slide", at=(0, 118, BORE), r=(20, 60), amount=.6, only=["bolt"]))
g.extra.update(hidden=["magx", "irons_down"], mid=(0, 90, 72), hold=dict(pos=(.088, .215, -.172), yaw=2.2, pitch=2.0, roll=-1.5))
tidy(g); g.finish(cull=False)
