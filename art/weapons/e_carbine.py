"""Carry Out - compact rifle. Theme: a whole lunch to take along. The receiver is a worker's lunch box in hammered green enamel with two snap latches and the paper-cord handle of a carrier bag;
the fore-end a coffee cup with its lid, the barrel comes out where the straw goes, and a cup sleeve keeps the hand from burning. Iron sights: a teaspoon with a hole and a fork whose middle tine was filed
down to a post. Cocking handle: a bendy straw. Waffle for a magazine, a take-out box with its wire handle for a stock, the top of a salt shaker on the muzzle. 30 rounds, bolt travels 72 mm, short and light."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BORE, TOP = 70.0, 94.0                                                    # bore line, plane the rail stands on
SIGHT = TOP + RAIL_H + 38.0                                             # sight line: 38 mm above the rail, the same as our tall optics
g = Gun("wpn_carbine"); IR = "wpn_carbine_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("magx", (0, 95, 10), socket=False); g.part("trigger", (0, 41, 34)); g.part("irons_down", (0, 0, 0), socket=False)
HM, SD, ST, SB, NI, CU = "hammertone", "steel_dark", "steel_hard", "steel_bright", "nickel", "cutlery"
W = 17.6

# ------------------------------------------------------------------ lunch box: lid above, box below, a rolled rim between them
plan = lambda w, r: prism(rrect(0, 34, 2 * w, 212, r), -40, 130, "Z")
lid = prism(sym([(0, 57.6), (W, 57.6, .6), (W, TOP, 7.0), (0, TOP)]), -76, 144, "Y"); common(lid, plan(W, 7))
cut(lid, cyl((0, -60, BORE), 11.4, 230, "Y", 34), prism(fillet([(18, 63.4, 2.5), (84, 63.4, 2.5), (84, 80.5, 4), (18, 80.5, 4)]), 4, 30), prism(stadium(28, 83.4, 108, 83.4, 3.1, 5), -30, -4))
g.add("body", lid, HM, bevel=.6, seg=2, tag="lid", uv=1.15)
lo = prism(fillet([(-76, 57.8), (144, 57.8), (144, 42), (136.5, -5, 4), (131, -10, 3), (71, -10, 3), (65.5, -4, 4), (62, 24, 6), (54, 30, 4), (16, 30, 4), (-16, 30, 10), (-54, 37, 16), (-76, 40, 5)]), -16.4, 16.4); common(lo, plan(16.4, 6))
join(lo, prism(fillet([(62.4, 1, 3), (138.6, 1, 3), (137, -10.6, 3), (64, -10.6, 3)]), -18.6, 18.6)); fl = loft([[(x, y, -6.0) for x, y in rrect(0, 97, 23.6, 61.6, 2.5)], [(x, y, -20) for x, y in rrect(0, 97, 34, 72, 5)]])
cut(lo, prism(rrect(0, 97, 23.6, 61.6, 2.5), -40, 50, "Z"), fl, box((0, 41, 30), (8.6, 25, 44)))
g.add("body", lo, HM, bevel=.9, seg=2, tag="box", uv=1.1)
g.add("body", sweep([(x, y, 57.8) for x, y in rrect(0, 34, 2 * W + .8, 212.8, 7.4)], 1.7, 8, closed=True), HM, tag="rim", uv=1.0, hard=64)                               # the rolled rim every tin box has
for i, r in enumerate(rail(-66, 134, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.15 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
pf = prism(fillet([(14, 60.6, 3), (88, 60.6, 3), (88, 83.4, 5), (14, 83.4, 5)]), W - .6, W + 1.1); cut(pf, prism(fillet([(18, 63.4, 2.5), (84, 63.4, 2.5), (84, 80.5, 4), (18, 80.5, 4)]), 4, 40)); g.add("body", pf, ST, bevel=.4, tag="port", uv=1.0)
g.add("body", prism([(W - .4, 2), (W + 8.6, 8), (W + 8.6, 11), (W - .4, 13.4)], 64, 81, "Z"), ST, bevel=.7, tag="deflector")
kn = []                                                                  # piano hinge on the right
for k in range(12): y = -60 + 16.2 * k; kn += [(y, 1.4), (y + .1, 2.3), (y + 15.0, 2.3), (y + 15.1, 1.4)]
g.add("body", lathe([(-60, 0), *kn, (kn[-1][0], 0)], (W + 2.0, 0, 57.8), seg=9), ST, tag="hinge", uv=.8)
for y in (-52, 4, 60, 116): g.add("body", box((W + .3, y, 50), (1.2, 13, 9)), ST, bevel=.35, tag="hinge", uv=.8, share="hl"); g.add("body", bolt((W + .8, y, 49.4), (1, 0, 0), 4.6, 1.0, "slot", 12), SB, share="hs", tag="hinge")
g.add("body", tube((0, 92, BORE), 11.2, 5.6, 14, "Y", 32, .6), SB, tag="ext", uv=.6)
g.add("body", lathe([(0, 11), (0, 20.6), (1.2, 21.8), (6, 21.8), (7.2, 20.6), (7.2, 11)], (0, 139.4, BORE), seg=40, closed=True), ST, tag="collar", uv=1.0)

def latch(y, x=-16.4):
    """Snap latch: base with a curved lever on the box, a wire that pulls the hook on the lid down."""
    P = lambda ob, k, **kw: g.add("body", ob, NI, tag="latch", share="la" + k, **kw)
    P(box2((x - 1.3, y - 8, 37.6), (x + .3, y + 8, 52.4)), "a", bevel=.4); P(prism(fillet([(-W + .4, 63.4), (-W - 1.4, 63.4, .4), (-W - 1.4, 68.8, 1), (-W - 3.4, 67.0, .4), (-W - 4.6, 68.0, .6), (-W - 2.6, 72.4, 2), (-W + .4, 72.4)]), y - 6.4, y + 6.4, "Y"), "h", bevel=.3)
    P(prism(fillet([(x - 1.0, 38.6), (x - 3.0, 38.6, .8), (x - 5.6, 45, 6), (x - 5.8, 54.6, 1.0), (x - 7.2, 56.6, .5), (x - 6.0, 57.4, .4), (x - 4.2, 55.4, 1.4), (x - 4.2, 45.6, 6), (x - 1.0, 42.4)]), y - 6.6, y + 6.6, "Y"), "l", bevel=.3, uv=1.2)
    P(sweep(spline([(x - 4.6, y - 4.6, 47), (x - 4.9, y - 4.7, 56), (x - 4.6, y - 4.4, 66.2), (x - 4.4, y - 3.0, 68.0), (x - 4.4, y + 3.0, 68.0), (x - 4.6, y + 4.4, 66.2), (x - 4.9, y + 4.7, 56), (x - 4.6, y + 4.6, 47)], 5), .85, 6), "w", hard=64); P(cyl((x - 2.4, y - 7.4, 43.0), 1.5, 14.8, "Y", 10, .3), "p")
latch(-58); latch(122)

# ------------------------------------------------------------------ handle of a paper carrier bag on the left: a glued patch, twisted cord
def twist(path, r, pitch=9.0, n=10, lobes=2, deep=.30):
    """Two-ply cord along a path: a lobed section that turns as it goes."""
    P = np.array(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); u = np.array((1.0, 0, 0)); L = []
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); v = np.cross(T[i], u); a0 = 2 * math.pi * s[i] / pitch
        L.append([tuple(P[i] + (r * (1 - deep * (.5 - .5 * math.cos(lobes * a)))) * (math.cos(a + a0) * u + math.sin(a + a0) * v)) for a in 2 * math.pi * np.arange(n) / n])
    return loft(L)
g.add("body", prism(fillet([(43, 40.4, 1.2), (108, 40.4, 1.2), (108, 54.6, 1.2), (43, 54.6, 1.2)]), -17.5, -16.1), "bagpaper", bevel=.25, tag="patch", uv=1.3)
cp_ = spline([(-17.2, 52, 42), (-18.9, 52, 46), (-20.8, 52, 52), (-22.6, 52.2, 60), (-23.6, 54.4, 68), (-24.0, 60, 73.6), (-24.1, 75.5, 75.6), (-24.0, 91, 73.6), (-23.6, 96.6, 68), (-22.6, 98.8, 60), (-20.8, 99, 52), (-18.9, 99, 46), (-17.2, 99, 42)], 1.7)
g.add("body", twist(cp_, 2.25), "papercord", tag="cord", uv=1.3, hard=70); g.extra["cord"] = [[tuple(map(float, p)) for p in cp_[::2]]]

# ------------------------------------------------------------------ the cup: rolled bottom, sleeve of corrugated board, black lid, barrel through the lid
Y0, Y1 = 146.0, 322.0; rc = lambda y: 19.4 + (y - Y0) * 6.2 / (Y1 - Y0)
cu = lathe([(0, 14), (0, 18.7), (1, 19.8), (4.6, 19.9), (5.8, 19.2), (12, rc(158)), (176, rc(322)), (176, rc(322) - 1.8), (12, rc(158) - 1.8), (4, 14)], (0, Y0, BORE), seg=48, closed=True)
cut(cu, *[rot(cyl((0, 301, BORE + 14), 3.1, 24, "Z", 14), 36 * k, "Y", (0, 0, BORE)) for k in range(10) if k != 5])
g.add("body", cu, "papercup", tag="cup", uv=1.1)
def sleeve(y0, y1, n=40):
    A = np.arange(4 * n) / (4 * n) * 2 * math.pi; wv = np.tile([.0, .62, 1.0, .62], n); loop = lambda y, r: [(R * math.cos(a), y, BORE + R * math.sin(a)) for a, R in zip(A, r)]
    q = [loop(y, rc(y) + 1.75 + e * .5 + 1.05 * wv) for y, e in ((y0, 0), (y0 + 3, 1), (y1 - 3, 1), (y1, 0))] + [loop(y1, 0 * A + rc(y1) + .15), loop(y0, 0 * A + rc(y0) + .15)]; m = len(A); k = len(q)
    ob = _ob([p for l in q for p in l], [[i * m + j, ((i + 1) % k) * m + j, ((i + 1) % k) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(k) for j in range(m)]); ob["wrap"] = [0, y0, BORE, 0, 1, 0]; return ob
g.add("body", sleeve(160, 285), "cupsleeve", tag="sleeve", uv=1.15, hard=66)
ld = lathe([(0, 25.6), (0, 27.7), (.9, 28.5), (3.4, 28.5), (4.4, 27.7), (8.4, 27.4), (9.6, 26.4), (14.4, 25.8), (16.8, 24.8), (17.8, 23.4), (17.8, 21.8), (16.8, 20.9), (11.8, 20.2), (11.8, 12.2), (13.6, 11.2), (13.6, 9.0), (6, 9.0), (6, 24.6)], (0, 314, BORE), seg=48, closed=True)
cut(ld, prism(stadium(-4.4, BORE + 16.2, 4.4, BORE + 16.2, 2.3, 5), 318, 340, "Y")); g.add("body", ld, "cuplid", tag="cuplid", uv=1.1)
for a in (205, 270, 335): g.add("body", place(lathe([(-.4, 0), (-.4, 2.6), (.5, 2.3), (1.1, 1.4), (1.3, 0)], axis="Z", seg=12), (16.0 * math.cos(math.radians(a)), 325.8, BORE + 16.0 * math.sin(math.radians(a))), (0, 1, 0)), "cuplid", tag="cuplid", share="dome")      # the little buttons nobody ever presses in: decaf, cream, sugar
g.add("body", lathe([(0, 0), (0, 10.4), (60, 10.4), (66, 8.6), (264, 8.6), (264, 0)], (0, 104, BORE), seg=30), "gunbarrel", tag="barrel", uv=.7)
for i, r in enumerate(rail(287, 313, (0, 0, BORE - rc(300) + .5), (0, 0, -1))): g.add("body", r, SD, bevel=.35, tag="rail2", uv=.8)

# ------------------------------------------------------------------ muzzle: ring, eight-sided glass foot in steel, the shaker's cap
mz = prism(ngon(0, BORE, 12.6, 8, 22.5), 371, 393.4, "Y"); cut(mz, cyl((0, 360, BORE), 4.6, 50, "Y", 20)); g.add("body", mz, ST, bevel=.8, seg=2, tag="muzzle", uv=1.1); g.add("body", knurl_ring((0, 365.6, BORE), 11.4, 5.6, 26, "Y", .7), SB, tag="muzzle", uv=1.0)
cp = lathe([(0, 4.4), (0, 11.7), (.7, 12.4), (6.2, 12.4), (7.0, 11.8), (9.4, 11.0), (12.4, 9.2), (14.6, 6.6), (15.4, 4.4)], (0, 393, BORE), seg=36, closed=True)
def shaker(a): d = np.array((.60 * math.cos(a), .80, .60 * math.sin(a))); return place(cyl((0, 0, -3.4), 1.35, 8, "Z", 9), (8.6 * math.cos(a), 405.6, BORE + 8.6 * math.sin(a)), tuple(d))
cut(cp, *[shaker(math.radians(45 * k + 22.5)) for k in range(8)]); g.add("body", cp, CU, tag="shaker", uv=1.35)

# ------------------------------------------------------------------ fork handle along the cup, riveted down; the saddle the fork turns on
hz = lambda y: BORE + rc(y) + 3.6; YF, Z0 = 301.0, TOP + 9.6
fh = loft([superloop((0, y, hz(min(y, 285)) + dz), (1, 0, 0), (0, 0, 1), w, t, 2.6, 12) for y, w, t, dz in ((203.6, .9, .4, 0), (204.6, 4.0, .8, 0), (208, 6.4, .95, 0), (216, 7.5, 1.0, 0), (228, 7.1, 1.0, 0), (244, 5.0, 1.0, 0), (262, 3.7, 1.05, 0), (284, 3.3, 1.1, .1), (297, 3.6, 1.2, .8))]); g.add("body", fh, CU, tag="forkhandle", uv=1.4, hard=60)
g.add("body", prism(fillet([(-7.6, 93.4), (7.6, 93.4), (7.6, 100.2, 1.6), (-7.6, 100.2, 1.6)]), 291, 312, "Y"), ST, bevel=.7, tag="saddle"); [g.add("body", prism(stadium(YF, 99, YF, Z0 + .6, 3.6), *((-6.8, -4.2) if s < 0 else (4.2, 6.8))), ST, bevel=.4, tag="saddle", share="ear") for s in (-1, 1)]
for y in (212.5, 283): g.add("body", bolt((0, y, hz(y) + .9), (0, 0, 1), 5.0 if y < 250 else 4.2, 1.0, "button", 14), SB, share="fr", tag="rivet")
g.add("body", cyl((-8.0, YF, Z0 + .6), 1.7, 16, "X", 12, .4), SB, tag="saddle", uv=.8)

def irons(part, mat, fold):
    """Blackened: bright steel in front of the eye hides what he aims at. Rear: a teaspoon, hollow side to the eye, 14 mm hole. Front: a fork, middle tine filed to the sight line, its tip dipped in red. Folded: spoon back, fork forward."""
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw); yr = -46.0
    claw = move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], yr - 7, yr + 7, "Y"), (0, 0, TOP - .4)); P(claw, SD, "claw", bevel=.6); P(bolt((-12.6, yr, TOP + 5), (-1, 0, 0), 6), SD, "cb")
    for s in (-1, 1): P(prism(stadium(yr, TOP + 10, yr, Z0 + 3.4, 3.4), *((-6.2, -3.9) if s < 0 else (3.9, 6.2))), SD, "re", bevel=.4)
    n = 32; A = np.arange(n) / n * 2 * math.pi; egg = lambda k: [(k * 10.4 * math.sin(a) * (1 - .12 * math.cos(a)), SIGHT + k * 14.0 * math.cos(a)) for a in A]; hole = [(7.0 * math.sin(a), SIGHT + 7.0 * math.cos(a)) for a in A]
    L = [[(x, yr + dy, z) for x, z in q] for q, dy in ((egg(1.0), -.55), (egg(.88), .6), (hole, 1.9), (hole, 3.0), (egg(.88), 1.8), (egg(1.0), .55))]; m = len(L); sp = _ob([p for l in L for p in l], [[i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j] for i in range(m) for j in range(n)])
    nk = loft([superloop((0, yr + dy, z), (1, 0, 0), (0, 1, 0), w, t, 2.4, 10) for z, w, t, dy in ((Z0 - 1.4, 3.6, 1.2, 0), (Z0 + 5, 3.4, 1.2, 0), (Z0 + 11, 2.2, 1.1, 0), (SIGHT - 17, 2.1, 1.1, .2), (SIGHT - 13.0, 3.6, .8, .7))]); hp = cyl((-7.0, yr, Z0 + 2.6), 1.6, 14, "X", 12, .4)
    fk = prism(sym([(0, Z0 - 2), (3.7, Z0 - 2, .6), (3.3, Z0 + 6, 6), (5.2, Z0 + 10, 6), (12.9, Z0 + 15.4, 6), (13.0, SIGHT - 9, 30), (11.5, SIGHT + 6.4, .8), (10.1, SIGHT + 6.4, .8), (8.9, SIGHT - 9, 30), (8.5, Z0 + 17.6, 2.9), (2.7, Z0 + 17.6, 2.6), (1.9, SIGHT - 8, 20), (1.42, SIGHT - 4.4), (0, SIGHT - 4.4)], .03), YF - 1.05, YF + 1.05, "Y")
    tp = prism([(-1.42, SIGHT - 4.4), (1.42, SIGHT - 4.4), (1.12, SIGHT), (-1.12, SIGHT)], YF - 1.05, YF + 1.05, "Y")
    if fold: [rot(o, 90, "X", (0, yr, Z0 + 2.6)) for o in (sp, nk)]; [rot(o, -90, "X", (0, YF, Z0 + .6)) for o in (fk, tp)]
    P(sp, SD, "spoon", uv=1.4, hard=60); P(nk, SD, "neck", uv=1.2, hard=60); P(hp, SB, "pin"); P(fk, SD, "fork", bevel=.35, uv=1.35); P(tp, "ketchup", "tip", bevel=.12, uv=1.2)
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ bolt, and a bendy straw to pull it with
bb = lathe([(0, 0), (0, 9.4), (1, 10.8), (82, 10.8), (83, 9.8), (83, 0)], (0, 8, BORE), seg=34); cut(bb, box((10.4, 64, BORE + 2), (3, 30, 6)), box((0, 8, BORE + 11), (9, 20, 6))); g.add("bolt", bb, SB, tag="bolt", uv=1.0); g.add("bolt", box((9.8, 72, BORE + 2), (2.6, 34, 4.6)), ST, bevel=.4, tag="bolt")
g.add("bolt", box((-13.2, 103.6, 83.4), (18.4, 7.0, 5.2)), ST, bevel=.5, tag="handle"); g.add("bolt", box((-8.4, 96, 80.6), (6.4, 16, 4.6)), ST, bevel=.4, tag="handle", uv=.6)
g.add("bolt", place(lathe([(0, 0), (0, 5.4), (1.0, 6.0), (2.6, 6.0), (3.4, 5.2), (3.4, 0)], axis="Z", seg=20), (-22.0, 103.6, 83.6), (-1, 0, .04)), ST, tag="handle")
D1 = np.array((-1, 0, .05)); D1 /= np.linalg.norm(D1); D2 = np.array((-.70, -.60, .34)); D2 /= np.linalg.norm(D2); q0 = np.array((-24.8, 103.6, 83.7)); q1 = q0 + D1 * 8.0
g.add("bolt", place(lathe([(0, 0), (0, 3.9), (8.2, 3.9), (8.2, 0)], axis="Z", seg=18), tuple(q0), tuple(D1)), "straw", tag="straw", uv=1.4)
for k in range(5):                                                       # the folds it bends at
    d = D1 * (1 - (k + .5) / 5) + D2 * ((k + .5) / 5); d /= np.linalg.norm(d); g.add("bolt", place(lathe([(0, 0), (0, 3.5), (.95, 4.75), (1.9, 3.5), (1.9, 0)], axis="Z", seg=18), tuple(q1), tuple(d)), "straw", tag="straw", uv=1.1, hard=80); q1 = q1 + d * 1.75
g.add("bolt", place(lathe([(0, 0), (0, 3.9), (17, 3.9), (17.3, 3.6), (17.3, 2.9), (9, 2.9), (9, 0)], axis="Z", seg=18), tuple(q1), tuple(D2)), "straw", tag="straw", uv=1.4)

# ------------------------------------------------------------------ controls, guard, trigger
gd = prism(fillet([(12, 31), (15, 5, 12), (30, -7.4, 13), (55, -7.4, 13), (67, 4, 9), (67, 26), (61.4, 26), (60.6, 7.6, 8), (52, -2.4, 10), (33, -2.4, 10), (21.5, 8, 9), (18.5, 31)]), -5.6, 5.6); g.add("body", gd, HM, bevel=1.3, seg=2, tag="guard", uv=1.05)
tr = prism(fillet([(35.6, 38), (44, 38), (45.0, 27, 5), (41.6, 17, 9), (44.6, 5.0, 2), (41.4, 3.0, 1.5), (36.0, 12.6, 7), (35.2, 27, 6)]), -3.4, 3.4); g.add("trigger", tr, "ketchup", bevel=1.0, seg=2, tag="trigger", uv=1.1)
for s in (-1, 1):
    g.add("body", place(lathe([(-1, 0), (-1, 6.6), (2.2, 6.6), (2.8, 6.0), (2.8, 0)], axis="Z", seg=22), (s * 16.4, 10, 41), (s, 0, 0)), ST, tag="ctl", share="hub"); lv = prism(fillet([(-3.8, -3.8, 2), (3.8, -3.8, 2), (3.2, 17, 2.8), (-3.2, 17, 2.8)]), 0, 2.8, "Z"); cut(lv, *[box((0, 9 + 2.8 * k, 3.2), (12, 1.2, 1.4)) for k in range(3)])
    g.add("body", place(lv, (s * 18.8, 10, 41), (s, 0, 0), (0, -.95, .30)), ST, bevel=.4, tag="ctl", share="lev" if s < 0 else None); g.add("body", bolt((s * 21.6, 10, 41), (s, 0, 0), 4.6, .5, "slot", 12), SB, share="cs", tag="ctl")
    for y, z in ((-38, 50), (26, 51)): g.add("body", pin((s * 16.4, y, z), (s, 0, 0), 4.6, .5), ST, share="pn", tag="pin")
rl = prism(fillet([(53.6, 22, 2), (61.6, 22, 2), (61.6, 29, 1), (60, 32, 1), (60, 39, 2), (47, 39, 2), (47, 33, 2), (53.6, 31, 1)]), -20.6, -16.0); cut(rl, *[box((-21.0, 53, 33.6 + 2.0 * k), (1.6, 30, .9)) for k in range(3)]); g.add("body", rl, ST, bevel=.5, tag="ctl")

# ------------------------------------------------------------------ grip: a waffle cone, its point dipped in chocolate
A_, B_ = (0, 13, 42), (0, -25, -62); gr = s_grip(A_, B_, [(0, 25.4, 29.4, 14.6), (.14, 21.6, 26.6, 14.0), (.30, 21.0, 25.0, 14.4), (.50, 22.4, 24.6, 15.0), (.75, 21.6, 24.0, 14.6), (1, 20.4, 23.0, 14.0)], 2.35, 3.0, soft=11)
mold(g, "body", s_sub(gr, s_box((-12.8, -70, 30.2), (12.8, 60, 90), .5), k=.8), (-19, -62, -68), (19, 44, 44), "waffle", vox=1.0, tris=2100, tag="grip", uv=1.05)
ax = np.array((0, 38, 104.0)); ax /= np.linalg.norm(ax); gc = s_grip(tuple(np.array(B_) + ax * .4), tuple(np.array(B_) - ax * 8.6), [(0, 21.2, 23.8, 14.8), (.5, 20.0, 22.6, 13.8), (1, 15.4, 17.6, 10.4)], 2.2, 3.4, soft=5); mold(g, "body", gc, (-17, -58, -80), (17, 6, -50), "chocolate", vox=.9, tris=620, tag="gripcap", uv=.9)

# ------------------------------------------------------------------ stock: a take-out box, wire handle and all, on two chopsticks
YA, YB = -114.0, -236.0; mix = lambda a, b, t: a + (b - a) * t; at = lambda y: (y - YA) / (YB - YA); zt, zb = lambda y: mix(84.5, 93.5, at(y)), lambda y: mix(35.0, -14.0, at(y)); hw = lambda y: mix(13.2, 19.2, at(y))
sec = lambda y, d=0.0: [(x, y, z) for x, z in rrect(0, (zt(y) + zb(y)) / 2, 2 * (hw(y) + d), zt(y) - zb(y) + 2 * d, 2.6)]
bk = prism(fillet([(-14.2, 37, 4), (14.2, 37, 4), (14.2, 87, 5), (-14.2, 87, 5)]), -80, -71, "Y"); g.add("body", bk, ST, bevel=1.2, seg=2, tag="block", uv=1.0)
for z0, z1 in ((76.5, 73.0), (47.0, 50.5)):
    zz = lambda y: mix(z0, z1, (y + 70) / -80.0); g.add("body", loft([superloop((0, y, zz(y)), (1, 0, 0), (0, 0, 1), r, r, p_, 16) for y, r, p_ in ((-70, 4.7, 5.0), (-98, 4.5, 5.0), (-106, 4.25, 3.4), (-120, 3.9, 2.4), (-140, 3.4, 2.0))]), "lacquer", tag="chopstick", uv=1.25, hard=40)
    for y, w in ((-83.5, 3.4), (-88.0, 1.4)): g.add("body", loft([superloop((0, y - w * k, zz(y - w * k)), (1, 0, 0), (0, 0, 1), 4.72, 4.72, 5.0, 16) for k in (0, 1)]), "brass", tag="goldband", uv=1.0, hard=40)
    for x in (-8.6, 8.6): g.add("body", bolt((x, -80, z0), (0, -1, 0), 5.4, 1.8, "torx", 14), ST, share="bk", tag="block")
g.add("body", loft([sec(YA, -1.2), sec(YA - 1.2), sec(-150), sec(-190), sec(YB)][::-1]), "takeout", tag="stock", uv=1.05, hard=40)
t0, b0 = zt(YB), zb(YB); g.add("body", prism(fillet([(-19, t0, 1), (19, t0, 1), (19, 36, 3), (-19, 36, 3)][::-1]), YB - 2.0, YB + .4, "Y"), "takeout", bevel=.4, tag="flap", uv=.9)
g.add("body", prism(fillet([(-19, b0, 1), (19, b0, 1), (19, 28, 7), (9.5, 52, 7), (-9.5, 52, 7), (-19, 28, 7)]), YB - 4.2, YB - 1.6, "Y"), "takeout", bevel=.4, tag="flap", uv=.9)
pad = prism(fillet([(YB - 3.8, b0 + 1, 1), (YB - 3.8, t0 - 1, 1), (YB - 8.0, t0 - 1, 3), (YB - 10.0, 60, 40), (YB - 9.0, 40, 60), (YB - 10.0, 10, 40), (YB - 8.0, b0 + 1, 3)]), -16.8, 16.8); cut(pad, *[box((0, YB - 10.4, b0 + 9 + 10.0 * k), (60, 4, 3.2)) for k in range(10)]); g.add("body", pad, "rubber", bevel=1.0, tag="pad", uv=.8)
bl = sec(-223, .3); nb = len(bl); mz_ = (zt(-223) + zb(-223)) / 2; g.add("body", _ob([(x * (1 + .055 * o), y + e, mz_ + (z - mz_) * (1 + .019 * o)) for e, o in ((-2.6, 0), (-2.6, 1), (2.6, 1), (2.6, 0)) for x, y, z in bl], [[i * nb + j, i * nb + (j + 1) % nb, ((i + 1) % 4) * nb + (j + 1) % nb, ((i + 1) % 4) * nb + j] for i in range(4) for j in range(nb)]), "rubberband", tag="band", uv=1.0)      # keeps the box shut
YP, ZP = -156.0, 40.0; h = hw(YP)
for s in (-1, 1): g.add("body", place(lathe([(-.4, 0), (-.4, 4.6), (.8, 4.6), (1.3, 4.0), (1.3, 0)], axis="Z", seg=18), (s * h, YP, ZP), (s, 0, 0)), CU, tag="bail", share="wash"); g.add("body", bolt((s * (h + 1.2), YP, ZP), (s, 0, 0), 4.2, 1.6, "button", 12), CU, tag="bail", share="wr")
bw = [(-h - 1.9, YP - 1, ZP - 4.4), (-h - 2.7, YP + 2, ZP - 10), (-h - 2.9, YP + 7, ZP - 24), (-h - 2.4, YP + 13, ZP - 42), (-h + .6, YP + 17, ZP - 54), (-10, YP + 19, ZP - 60), (0, YP + 19.4, ZP - 61)]; bw = bw + [(-x, y, z) for x, y, z in bw[-2::-1]]; g.add("body", wire(bw, 1.35, 8, 14, 24), CU, tag="bail", uv=1.0, hard=66); g.add("body", lathe([(-11.4, 1.2), (-11.4, 2.7), (-10.6, 3.4), (10.6, 3.4), (11.4, 2.7), (11.4, 1.2)], (0, YP + 19.4, ZP - 61), "X", 16, closed=True), "bagpaper", tag="bailgrip", uv=1.0)

# ------------------------------------------------------------------ magazines: a waffle, 30 and 45 pieces
def magazine(part, zb, rows):
    """Slightly bent forward; three columns of deep squares on both sides."""
    C = lambda z: 97 + 6.2 * ((-z + 10) / 110.0) ** 2 * (1 if z < 10 else 0); zs = [47.4, 10, *np.linspace(-8, zb + 4, max(4, int((-8 - zb) / 26)))]
    b = loft([[(x, y, z) for x, y in rrect(0, C(z), 22.8, 60.6, 2.4)] for z in zs][::-1]); P = 17.2
    pits = []
    for i in range(rows):
        zc = -22.0 - P * i; tl = math.degrees(math.atan(2 * 6.2 * (-zc + 10) / 110.0 ** 2))
        for j in (-1, 0, 1):
            for s in (-1, 1): p = loft([[(s * 13.6, y, z) for y, z in rrect(0, 0, 15.8, 15.8, 1.2)], [(s * 9.7, y, z) for y, z in rrect(0, 0, 12.2, 12.2, 1.2)]][::s]); rot(p, tl, "X"); pits.append(move(p, (0, C(zc) + j * 18.0, zc)))
    cut(b, *pits); cut(b, prism(rrect(0, 99, 13, 48, 1.5), 34, 60, "Z")); g.add(part, b, "waffle", bevel=.55, tag="mag", uv=1.05)
    f = loft([[(x, y, z) for x, y in rrect(0, C(zb) + .4, w, l, 4)] for z, w, l in ((zb + 7, 25.0, 63.0), (zb + 5.6, 26.4, 64.4), (zb - 1, 26.4, 64.4), (zb - 2.6, 24.0, 62.0))][::-1]); g.add(part, f, "chocolate", tag="floor", uv=1.05, hard=40)
    for s in (-1, 1): g.add(part, prism([(70, 45), (122, 45), (122, 48), (74, 48)], *((-10.4, -6.0) if s < 0 else (6.0, 10.4))), "polymer_hard", bevel=.4, tag="mag", uv=.7)
    g.add(part, lathe([(0, 0), (0, 4.8), (1.2, 4.8), (1.8, 4.2), (2.8, 4.2), (3.4, 4.9), (30, 4.7), (35, 3.4), (40, 3.35), (40, 0)], (0, 70, 45.4), seg=16), "brass", tag="round", uv=.8); g.add(part, lathe([(39, 0), (39, 3.2), (44, 3.0), (50, 1.7), (54, .5), (54.2, 0)], (0, 70, 45.4), seg=14), "copper", tag="round", uv=.8)
magazine("mag", -104, 5); magazine("magx", -156, 8)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 409, BORE)); g.socket("suppressor", (0, 365, BORE)); g.socket("eject", (18, 52, 74), fwd=(1, -.15, .6)); g.socket("sight", (0, 38, TOP + 9)); g.socket("iron_eye", (0, -178, SIGHT))
g.socket("under", (0, 300, BORE - rc(300) - 8.9), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 210, BORE - rc(210) - .8)); g.socket("stock", (0, YB - 9, 40)); g.socket("laser", (rc(300) - .4, 300, BORE), up=(1, 0, 0))
g.groove([(-46, 62), (24, 62), (24, 78.6), (-46, 78.6)], "L", 1.1, .30, closed=True, only="lid"); g.groove([(-66, 62), (8, 62), (8, 86.5), (-66, 86.5)], "R", 1.1, .30, closed=True, only="lid"); g.groove([(100, 62), (134, 62), (134, 86), (100, 86)], "R", 1.1, .30, closed=True, only="lid")      # beads pressed into the tin
for sd in "LR": g.groove([(74, 6), (128, 6), (131, 34), (74, 34)], sd, 1.1, .30, closed=True, only="box")
g.emboss("carry_out", (-W, 75.5, 65.4), "L", 31, 10.4, 0, (.64, .60, .50), reach=1.2, only="lid"); g.text("5.5 x 40", (-W, -11, 73.0), "L", 3.4, 0, (.64, .60, .50), font="print", only="lid"); g.text("SINGLE OR TO SHARE", (-W, -11, 66.0), "L", 2.6, 0, (.64, .60, .50), font="print", only="lid")
g.text("VALUE CENTER FOOD COURT", (W, -29, 78.6), "R", 2.9, 0, (.64, .60, .50), font="print", only="lid"); g.text("ORDER NO. 0047", (W, -29, 70.4), "R", 3.6, 0, (.64, .60, .50), font="print", only="lid"); g.text("HOLD", (-16.4, -10, 47.6), "L", 2.4, 0, (.64, .60, .50), font="print", only="box"); g.text("ONE", (-16.4, 22, 44.6), "L", 2.4, 0, (.64, .60, .50), font="print", only="box"); g.text("ALL YOU CAN EAT", (-16.4, -28, 42.0), "L", 2.4, 0, (.62, .06, .03), font="print", only="box")
n45 = lambda a: ((math.cos(math.radians(a)), 0, math.sin(math.radians(a))), (0, 1 if math.cos(math.radians(a)) > 0 else -1, 0))
for a in (148, 32): g.label("contents_hot", (math.cos(math.radians(a)) * 27, 258, BORE + math.sin(math.radians(a)) * 27), n45(a), 46, 27, reach=10, wear=.30, only="sleeve")
g.label("thank_you", (-hw(-195), -194, 40), "L", 46, 62, reach=5, wear=.30, only="stock"); g.label("thank_you", (hw(-195), -194, 40), "R", 46, 62, reach=5, wear=.30, only="stock")
for sd in "LR": g.groove([(YA - 2, 82), (YP - 6, ZP)], sd, .7, .30, reach=6, only="stock"); g.groove([(YA - 2, 37), (YP - 6, ZP)], sd, .7, .30, reach=6, only="stock")      # folds of the box
g.text("STAINLESS", (0, 226, hz(226) + 1), "T", 2.1, .10, "laser", reach=3, only="forkhandle", rot=90); g.text("30 PCS.", (-11.4, 98, -103.4), "L", 3.4, .16, reach=4, only="floor"); g.text("CAUTION: HOT", (0, 330.2, BORE + 24), "F", 1.7, -.12, reach=5, only="cuplid")
g.stipple([(12, 30), (24, 14), (18, -10), (4, -56), (-42, -58), (-32, -22), (-22, 10), (-10, 30)], "L", "diamond", 4.6, .50, only="grip"); g.stipple([(12, 30), (24, 14), (18, -10), (4, -56), (-42, -58), (-32, -22), (-22, 10), (-10, 30)], "R", "diamond", 4.6, .50, only="grip")
g.wear((0, 400, BORE), 34, .8, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 210, 48), 70, .6, "smudge"); g.wear((18, 52, 70), 32, .6, "brass"); g.wear((-34, 98, 86), 24, .7); g.wear((0, 97, -40), 60, .4); g.wear((0, -150, 88), 60, .4, "smudge")
g.extra.update(hidden=["magx", "irons_down"], mid=(0, 40, 62), hold=dict(pos=(.075, .180, -.160), yaw=1.8, pitch=1.3, roll=-1.0))
done(g, cams=((-105, -300, 210), (0, -190, 150)))
