"""Wholesale - heavy machine gun. Theme: drinks by the truck load. A steel keg of root beer sits round the barrel and cools it, in a cradle of dark bar wood; a tap sticks out of it, a gauge shows how warm the root beer is by now, the gas comes from a
CO2 bottle between the legs. The belt runs out of a yellow bottle crate: 120 rounds, no single bottles. The feed cover is the drip tray of a bar, its latch the porcelain stopper of a swing-top bottle, the cocking handle a turned tap handle. Stock and grip
come from the counter, with rings of wet glasses on them and a crown cork in the grip. The muzzle is a bottle neck. Rear sight: a bottle opener; front sight: the ring of a gauge with its needle.
Parts, joints and travels as on Bulk Buy (cover hinges up at its front edge, crate down, belt to the left, handle 90 mm back)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BORE, DECK, TOP = 82.0, 99.0, 116.0
SIGHT = TOP + RAIL_H + 34.0
g = Gun("wpn_heavymg"); IR = "wpn_heavymg_irons"; g.extra["same_uv"] = [IR]
g.part("bolt", (24, 122, 86)); g.part("box", (-10, 140, 34)); g.part("cover", (0, 252, 106)); g.part("belt", (-20, 140, 98)); g.part("trigger", (0, 44, 33)); g.part("irons_down", (0, 0, 0), socket=False)
SD, ST, SB, PK, GB, KG, WD, BR, CR, SS = "steel_dark", "steel_hard", "steel_bright", "steel_worn", "gunbarrel", "kegsteel", "mahogany", "brass_cast", "carchrome", "stainless"
rad = math.radians; SIDES = (-1, 1); X2 = lambda s, a, b: (a, b) if s > 0 else (-b, -a)
def slab(s, prof, x0, x1): return prism(prof, *X2(s, x0, x1))
def rr(y0, z0, y1, z1, r): return fillet([(y0, z0, r), (y1, z0, r), (y1, z1, r), (y0, z1, r)])
def radial(ob, deg, y): return move(rot(ob, 90 - deg, "Y"), (0, y, BORE))                 # a solid built upwards (+Z) from the axis of the barrel, turned to an angle counted from +X

# ------------------------------------------------------------------ receiver: a milled block with bolted plates of stainless
rc = prism(sym([(0, 34), (20.5, 34, 3.5), (23.4, 38.6, 2), (23.4, 94, 2.4), (20.4, DECK, 1), (0, DECK)]), -62, 262, "Y")
cut(rc, prism(rrect(0, 100, 39, 30, 3), 72, 246, "Y"), box2((-30, 96, 88), (-15, 186, 120)), box2((15, 110, 90), (30, 174, 120)))
cut(rc, prism(rrect(0, BORE - 4, 27, 34, 4), -70, 240, "Y")); cut(rc, prism(rrect(0, 100, 32, 40, 3), 92, 190, "Y"))
cut(rc, prism(rr(92, 48, 174, 72, 5), 10, 40)); cut(rc, prism(stadium(26, 86, 126, 86, 3.6), 10, 40)); g.add("body", rc, GB, bevel=.8, seg=2, tag="receiver", uv=1.05)
for s in SIDES:
    pl = slab(s, fillet([(-55, 42, 4), (86, 42, 4), (86, 62, 12), (70, 77.6, 8), (-55, 77.6, 4)]), 23.0, 26.2); g.add("body", pl, SS, bevel=.8, seg=2, tag="plate", uv=1.1)
    for y, z in ((-47, 49.6), (-47, 70), (16, 70), (77, 50), (16, 49.6)): g.add("body", bolt((s * 26.2, y, z), (s, 0, 0), 7.0, 2.8, "hex", 6), SB, share="ph", tag="hexbolt", uv=.95)
    g.add("body", slab(s, rr(190, 42, 257, 92, 5), 23.0, 26.2), SS, bevel=.8, seg=2, tag="plate", uv=1.1)
    for y, z in ((198, 49.6), (249, 49.6), (198, 84.4), (249, 84.4)): g.add("body", bolt((s * 26.2, y, z), (s, 0, 0), 7.0, 2.8, "hex", 6), SB, share="ph", tag="hexbolt", uv=.95)
g.add("body", slab(-1, rr(205.5, 56, 241.5, 78, 1.6), 25.8, 27.6), BR, bevel=.4, tag="nameplate", uv=1.4)
g.add("body", box2((-21, -64.5, 36), (21, -61, 98)), ST, bevel=.6, tag="receiver", uv=.5)
tray = prism(fillet([(-37, 94, 4), (17, 94), (17, 190), (-37, 190, 4)]), 89.4, 91.4, "Z"); cut(tray, box2((-3.6, 60, 80), (3.6, 200, 100)), prism(stadium(-27, 142, -14, 142, 3), 80, 100, "Z")); g.add("body", tray, SB, bevel=.4, tag="tray")
bc = cyl((0, 40, BORE - 6), 11.5, 128, "Y", 22, .8); cut(bc, box2((-20, 100, 82), (20, 180, 100))); g.add("body", bc, SB, bevel=.3, tag="inside", uv=.7)
g.add("body", prism([(23.4, 80), (31.5, 86), (31.5, 89.5), (23.4, 92)], 48.5, 71.5, "Z"), ST, bevel=.7, tag="deflector")
dk = prism(sym([(0, DECK - 1), (21.5, DECK - 1), (21.5, 104.5, 1), (12.4, TOP), (0, TOP)]), -60, 68, "Y"); cut(dk, prism([(-62, 103), (-62, 120), (-44, 120)], -30, 30), prism([(70, 99), (70, 120), (62, 120)], -30, 30)); g.add("body", dk, GB, bevel=.7, seg=2, tag="deck", uv=1.1)
for i, r in enumerate(rail(-46, 62, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.2 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)

# ------------------------------------------------------------------ feed cover: a drip tray; latch: a swing-top stopper
cv = prism(sym([(0, DECK + .3), (23.4, DECK + .3), (23.4, 108, 2), (17.4, 121.4, 3), (0, 122.4)]), 71.5, 250, "Y"); cut(cv, prism(sym([(0, 90), (20.8, 90), (20.8, 107), (15.6, 117), (0, 117.6)]), 74.5, 247, "Y"))
cut(cv, box2((-40, 96, 90), (-10, 186, 107.6)), box2((10, 110, 90), (40, 174, 104.4)), box2((-40, 243, 90), (-14, 262, 113)), box2((14, 243, 90), (40, 262, 113)), prism(rr(-12.6, 92, 12.6, 238, 3.2), 120.7, 130, "Z"))
cut(cv, *[prism(stadium(-9.2, 98 + 10.4 * k, 9.2, 98 + 10.4 * k, 2.6, 3), 118.6, 130, "Z") for k in range(14)]); g.add("cover", cv, SS, bevel=.5, seg=1, tag="cover", uv=1.25)
fr = prism(rr(-14.6, 90, 14.6, 240, 4), 121.2, 123.6, "Z"); cut(fr, prism(rr(-12.4, 92.2, 12.4, 237.8, 3), 110, 130, "Z")); g.add("cover", fr, CR, bevel=.6, tag="trayrim", uv=1.0)
lip = prism(fillet([(95, 107, 1), (187, 107, 1), (187, 109.4, 1), (95, 109.4, 1)]), -31, -19); g.add("cover", rot(lip, 14, "Y", (-19, 0, 108)), SS, bevel=.5, tag="cover")
g.add("cover", cyl((-13.4, 252, 106), 5.2, 26.8, "X", 18, .4), SD, tag="hinge")
for s in SIDES: g.add("body", slab(s, fillet([(243, 98), (263, 98), (263, 107, 4), (256.5, 112, 5), (247.5, 112, 5), (243, 105, 3)]), 14.2, 23.4), GB, bevel=.6, tag="hinge"); g.add("body", bolt((s * 23.4, 252, 105.6), (s, 0, 0), 7.5, kind="slot"), SB, share="hb", tag="hinge")
fa = prism(fillet([(-3, 100, 2), (3, 100, 2), (4.5, 170, 3), (-7, 236, 4), (-12, 234, 3), (-4, 168, 3)]), 112, 115.6, "Z"); g.add("cover", fa, SB, bevel=.5, tag="feed", uv=.8); g.add("cover", cyl((-9, 228, 108), 5, 10, "Z", 14, .5), SB, tag="feed", uv=.7)
for x, y in ((-13, 124), (-13, 160), (7, 124), (7, 160)): g.add("cover", prism(fillet([(x - 5, 106, 1), (x + 5, 104.6, 1), (x + 5, 113, 1), (x - 5, 113, 1)]), y - 8, y + 8, "Y"), SB, bevel=.4, tag="feed", uv=.7)
g.add("cover", lathe([(120.6, 0), (120.6, 7.0), (122.4, 7.0), (122.8, 8.4), (125.4, 8.6), (126.0, 7.2)], (0, 80.5, 0), "Z", 24), "seal", tag="stopper", uv=1.0); g.add("cover", lathe([(125.6, 7.4), (126.6, 9.0), (130.6, 9.2), (133.6, 7.8), (135.2, 4.6), (135.6, 0)], (0, 80.5, 0), "Z", 26), "porcelain", tag="stopper", uv=1.3)
g.add("cover", wire([(-11.0, 80.5, 129.6), (11.0, 80.5, 129.6)], 1.35, 8), SB, tag="bail"); w = [(-24.6, 92, 108.0), (-24.9, 88, 116), (-23, 84, 124), (-17, 81.5, 129.2), (-10.6, 80.5, 129.6)]
for s in SIDES: g.add("cover", wire([(-s * x, y, z) for x, y, z in w], 1.35, 8), SB, tag="bail"); g.add("cover", bolt((s * 23.4, 92, 108), (s, 0, 0), 6.4, 1.4, "slot", 12), SB, share="hb2", tag="bail")

# ------------------------------------------------------------------ belt: fat rounds, out of the crate and over the edge into the tray
CX = 140.0; path = spline([(1, 0, 98.6), (-13, 0, 98.8), (-27, 0, 98.2), (-41, 0, 93.0), (-50.5, 0, 81.5), (-53.0, 0, 67), (-51, 0, 52), (-47, 0, 38), (-44, 0, 22)], .5); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); PIT = 15.4
def on(t): return np.array([np.interp(t, d, path[:, k]) for k in range(3)])
def cartridge(part, x, z, tip="copper", y0=CX - 39.0):
    g.add(part, lathe([(0, 0), (0, 5.9), (1.8, 6.0), (2.5, 5.1), (3.6, 5.1), (4.6, 6.7), (44, 6.4), (50, 4.5), (57, 4.4), (57, 0)], (x, y0, z), seg=12), "brass", tag="case", share="case", uv=.85); g.add(part, lathe([(55.5, 0), (55.5, 3.9), (62, 3.8), (69, 2.6), (74, 1.1), (76.4, 0)], (x, y0, z), seg=10), tip, tag="tip", share="tip_" + tip, uv=.9)
def link(part, p, q):                                                 # a ring round this case, two round the next one, a web between them
    A, B = np.array((p[0], p[2])), np.array((q[0], q[2])); w = B - A; a0 = math.degrees(math.atan2(w[1], w[0]))
    def hoop(c, a, y0, y1, ro=7.7, ri=6.75): o = [(c[0] + ro * math.cos(rad(t)), c[1] + ro * math.sin(rad(t))) for t in np.linspace(a - 126, a + 126, 9)]; i = [(c[0] + ri * math.cos(rad(t)), c[1] + ri * math.sin(rad(t))) for t in np.linspace(a + 126, a - 126, 9)]; return prism(o + i, y0, y1, "Y")
    y = CX - 39.0 + 13; g.add(part, hoop(A, a0, y + 7.6, y + 19.4), SD, tag="link", share="l1", uv=.8); g.add(part, hoop(B, a0 + 180, y, y + 7), SD, tag="link", share="l2", uv=.8); g.add(part, hoop(B, a0 + 180, y + 20, y + 27), SD, tag="link", share="l2", uv=.8)
    u = w / np.linalg.norm(w); n = np.array((-u[1], u[0])); c = A + u * 7.7
    for k in (-1, 1): m = c + n * 3.6 * k; h = [m - u * 1.5 - n * .5, m + u * 1.5 - n * .5, m + u * 1.5 + n * .5, m - u * 1.5 + n * .5]; g.add(part, prism([tuple(x) for x in h], y + .4, y + 26.6, "Y"), SD, tag="link", share="l3", uv=.6)
N = int(d[-1] // PIT) + 1; P = [on(PIT * k) for k in range(N)]
for k, p in enumerate(P):
    cartridge("belt", p[0], p[2], "ketchup" if k % 4 == 2 else "copper")
    if k + 1 < N: link("belt", p, P[k + 1])

# ------------------------------------------------------------------ box: a bottle crate, open at the top, windows in every wall
M = "box"; x0, x1, y0, y1, z0, z1, T = -60.0, 36.0, 90.0, 190.0, -90.0, 32.5, 3.6; xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
ck = prism(rrect(xm, ym, x1 - x0, y1 - y0, 7), z0, z1, "Z"); cut(ck, prism(rrect(xm, ym, x1 - x0 - 2 * T, y1 - y0 - 2 * T, 4.4), z0 + 4, z1 + 9, "Z"))
WZ = ((-83.0, -57.0), (-52.0, -26.0))
for a, b in WZ:
    cut(ck, *[prism([(y0 + 10.5 + 27.2 * k, a), (y0 + 35.0 + 27.2 * k, a), (y0 + 35.0 + 27.2 * k, b), (y0 + 10.5 + 27.2 * k, b)], -90, 60) for k in range(3)], *[prism([(x0 + 10.0 + 26.0 * k, a), (x0 + 34.0 + 26.0 * k, a), (x0 + 34.0 + 26.0 * k, b), (x0 + 10.0 + 26.0 * k, b)], 60, 220, "Y") for k in range(3)])
cut(ck, prism(stadium(xm - 15, 22.4, xm + 15, 22.4, 5.4, 6), 60, 220, "Y")); g.add(M, ck, "crateyellow", bevel=.55, seg=1, tag="crate", uv=1.0)
for z, h, o in ((z1 - 3.4, 3.4, 2.2), (13.6, 2.6, 1.6), (-22.6, 2.6, 1.6), (z0, 3.6, 1.8)): r_ = prism(rrect(xm, ym, x1 - x0 + 2 * o, y1 - y0 + 2 * o, 7 + o), z, z + h, "Z"); cut(r_, prism(rrect(xm, ym, x1 - x0 - 2, y1 - y0 - 2, 6), z - 5, z + h + 5, "Z")); g.add(M, r_, "crateyellow", bevel=.7, seg=1, tag="band", uv=.95)
g.add(M, box2((x0 + 11, y0 + 12, z0 + 3), (x1 - 11, y1 - 12, 8)), "steel_dark", tag="inside", uv=.3)
for k in range(6): g.add(M, lathe([(0, 0), (0, 5.9), (2.0, 6.0), (4.4, 6.7), (44, 6.4), (50, 4.5), (57, 4.4), (68, 2.7), (76, 0)], (xm - 36.5 + 14.6 * k, ym - 38 + 2.6 * (k % 2), 12.5 + .8 * (k % 3)), seg=8), "brass", tag="heads", share="lying", uv=.7)          # you look into the crate at every reload
for j in range(4):
    z = -78.5 + 14.6 * j
    for k in range(6): g.add(M, lathe([(0, 0), (0, 5.9), (1.9, 6.1), (2.6, 5.0), (4.6, 6.6), (12, 6.6)], (xm - 36.5 + 14.6 * k, y0 + 5.2, z), seg=9), "brass", tag="heads", share="heads", uv=.75)
    for s in SIDES: g.add(M, lathe([(0, 0), (0, 5.9), (2.0, 6.0), (4.4, 6.7), (44, 6.4), (50, 4.5), (57, 4.4), (68, 2.7), (76, 0)], (xm + s * 40.0, ym - 38 + 2.4 * (j % 2), z), seg=8), "brass", tag="heads", share="lying", uv=.7)
g.add("body", box2((-22, 100, 29.6), (12, 180, 35.6)), GB, bevel=.8, tag="receiver", uv=.6)
for y in (84.6, 190.6): hk = prism(fillet([(y, 35), (y + 4.6, 35), (y + 4.6, 15.6, 1), (y, 15.6, 1)]), xm - 10, xm + 10); g.add("body", hk, SS, bevel=.8, tag="hook", uv=.8)
g.add("body", box2((xm - 10, 84.6, 32.6), (xm + 10, 195.2, 36.4)), SS, bevel=.6, tag="hook", uv=.7)

# ------------------------------------------------------------------ barrel, bottle-neck muzzle
g.add("body", lathe([(0, 0), (0, 21), (24, 21), (26, 15.4), (252, 15.4), (254, 14.8), (330, 14.2), (404, 13.6), (404, 0)], (0, 258, BORE), seg=32), GB, tag="barrel", uv=.85)
mz = lathe([(0, 13.6), (0, 16.8), (2.6, 18.4), (43, 18.4), (47.5, 17.9), (52, 16.4), (57, 14.2), (62, 13.0), (67.4, 12.7), (68.0, 14.8), (69, 15.3), (73, 15.3), (74.6, 14.4), (75.4, 12.6), (74.6, 9.2), (68, 7.4), (40, 6.6), (0, 6.6)], (0, 660, BORE), seg=28, closed=True)
cut(mz, *[prism(stadium(670.5 + 9.4 * k, BORE - 7.0, 670.5 + 9.4 * k, BORE + 7.0, 2.3, 3), -40, 40) for k in range(4)]); g.add("body", mz, GB, bevel=.4, tag="muzzle", uv=1.1)
gb = prism(sym([(0, 20), (27, 20, 6), (27, 40, 7), (18.4, 60, 5), (18.8, 92, 8), (9, 101, 4), (0, 101)]), 510, 531, "Y"); cut(gb, cyl((0, 500, BORE), 13.0, 40, "Y", 24)); g.add("body", gb, ST, bevel=1.1, seg=2, tag="gasblock")
for s in SIDES: g.add("body", bolt((s * 18.6, 520.5, 82), (s, 0, 0), 8.0, 2.4, "hex", 6), SB, share="gb", tag="hexbolt")

# ------------------------------------------------------------------ the keg: two rolling hoops, dished ends, handles cut into the rims
K0 = 276.0; arc = lambda t, n=5: [(t + 7.6 * (1 - math.cos(rad(a))), 35.0 + 3.9 * math.sin(rad(a))) for a in np.linspace(0, 180, n + 2)[1:-1]]
kp = [(0, 34.0), (0, 35.8), (1.6, 37.0), (4.0, 37.0), (5.4, 35.8), (13, 35.4), (17.5, 34.0), (22, 35.0), (57, 35.0), *arc(57.4), (73.2, 35.0), (157, 35.0), *arc(157.4), (173.2, 35.0), (210, 35.0), (214.5, 34.0), (219, 35.4), (226.6, 35.8), (228, 37.0), (230.4, 37.0), (232, 35.8), (232, 34.0), (221, 33.0), (217.5, 31.0), (219.5, 24), (220.5, 12), (11.5, 12), (12.5, 24), (14.5, 31.0), (11, 33.0)]
kg = lathe([(t + K0, r) for t, r in kp], (0, 0, BORE), seg=42, closed=True)
cut(kg, *[radial(prism(stadium(-9.5, 0, 9.5, 0, 3.2, 5), 25, 50, "Z"), a, y) for a in (42, 138, 270) for y in (K0 + 8.0, K0 + 224.0)]); g.add("body", kg, KG, tag="keg", uv=1.1, hard=34)
g.add("body", prism(fillet([(-17.5, 37, 3), (17.5, 37, 3), (17.5, 66, 3), (-17.5, 66, 3)]), 260, 292, "Y"), ST, bevel=1.0, tag="trunnion", uv=.8)

# cradle of bar wood, held with two brass straps
sec_ = s_ext([(-25.8, 61, 1.5), (-25.8, 35, 9), (-17.5, 11.5, 9), (17.5, 11.5, 9), (25.8, 35, 9), (25.8, 61, 1.5)], 290, 480, "Y", r=2.6)
def cradle(p): y, z = p[:, 1], p[:, 2]; k = (y - 320) / 19.0; t = np.abs(k - np.floor(k) - .5) * 2; gr = np.clip((t - .45) / .35, 0, 1); gr = gr * gr * (3 - 2 * gr); return sec_(p) + 2.0 * gr * np.clip((y - 318) / 5, 0, 1) * np.clip((452 - y) / 5, 0, 1) * np.clip((47 - z) / 6, 0, 1)
cr = mold(g, "body", s_sub(cradle, s_cyl((0, 270, BORE), (0, 500, BORE), 35.3, .5), k=.8), (-28, 288, 9), (28, 482, 64), WD, vox=1.3, tris=2100, tag="cradle", uv=1.0); cr["wrap"] = (0, 385, 40, 0, 1, 0)
for y in (299, 471):
    pts = [(-27.0, y, 62), (-27.2, y, 36), (-24.6, y, 26), (-18.6, y, 10.4), (0, y, 9.9), (18.6, y, 10.4), (24.6, y, 26), (27.2, y, 36), (27.0, y, 62)]; g.add("body", drag(spline(pts, 4.5), [(-6, -.7), (6, -.7), (6, .7), (-6, .7)]), BR, tag="strap", uv=.9)
    for s in SIDES: g.add("body", bolt((s * 27.6, y, 52), (s, 0, 0), 6.6, 1.3, "slot", 14), BR, share="brs", tag="strap", uv=1.1)

# ------------------------------------------------------------------ gauge, hose, tap
gx, gy, gz = -41.0, 266.0, 102.0
g.add("body", lathe([(-2.6, 13.0), (-2.6, 14.2), (-1.4, 14.8), (1.6, 14.8), (2.4, 13.8), (9, 13.2), (10.6, 11.6), (10.6, 0), (1.2, 0), (1.2, 12.6), (-1.0, 12.8)], (gx, gy, gz), seg=34, closed=True), BR, tag="gauge", uv=1.1); g.add("body", lathe([(.6, 0), (.6, 12.9), (2.2, 12.9), (2.2, 0)], (gx, gy, gz), seg=30, closed=False), "gaugeface", tag="dial", uv=1.7)
nd = prism([(-.75, -3.4), (.75, -3.4), (.35, 9.8), (-.35, 9.8)], gy - .5, gy + .1, "Y"); g.add("body", move(rot(nd, 62, "Y"), (gx, 0, gz)), "ketchup", tag="needle", uv=1.4); g.add("body", cyl((gx, gy - 1.1, gz), 1.7, 1.8, "Y", 14, .3), BR, tag="needle")
g.add("body", cyl((gx, gy + 5, 78.5), 4.0, 12, "Z", 16, .4), BR, tag="pipe"); g.add("body", cyl((-45, gy + 5, 76.5), 5.0, 29, "X", 6, .5), BR, tag="pipe", uv=.9); g.add("body", cyl((gx, gy + 5, 76.5), 4.6, 14, "Y", 18, .5), BR, tag="pipe")
hp = [(gx, gy + 15, 76.5), (gx - 1.5, gy + 26, 76.0), (gx - 5, gy + 38, 79), (gx - 6, gy + 50, 86), (gx - 3, gy + 58, 93), (-37.4, gy + 62, 96.4), (-33.0, gy + 63, 97.6)]; g.add("body", cable(hp, 4.4, 10, 5.0), "hosered", tag="hose", uv=.95)
for p, q in ((hp[0], (0, 1, 0)), ((-37.2, gy + 62, 96.5), (.95, .1, .28))): g.add("body", place(lathe([(0, 4.5), (0, 5.5), (5, 5.5), (5, 4.5)], axis="Z", seg=18, closed=True), p, q), "zinc_plate", tag="clamp", share="clip"); g.add("body", box((p[0], p[1] + (2.5 if p == hp[0] else 0), p[2] + 6.4), (3.6, 5.0, 3.0)), "zinc_plate", bevel=.4, tag="clamp")
TY, TA = 468.0, 158.0; tx, tz = math.cos(rad(TA)), math.sin(rad(TA)); at = lambda r, up=0.0: (tx * r, TY, BORE + tz * r + up)
g.add("body", place(lathe([(0, 0), (0, 10.4), (2.0, 10.4), (3.0, 9.4), (3.0, 7.0), (12, 5.8), (22, 5.6), (22, 0)], axis="Z", seg=22), at(34.4), (tx, 0, tz)), CR, tag="tap", uv=1.0)
bx, bz = at(55)[0], at(55)[2]; g.add("body", lathe([(-11, 0), (-11, 5.4), (-9.6, 6.6), (-3, 7.2), (6, 7.2), (9, 6.2), (11, 4.2), (13, 3.4), (16, 3.4), (16, 0)], (bx, TY, bz), "Z", 22), CR, tag="tap", uv=1.0)
g.add("body", sweep(spline([(bx - 2, TY, bz - 4), (bx - 9, TY, bz - 5.5), (bx - 14, TY, bz - 10), (bx - 15.4, TY, bz - 18), (bx - 15.4, TY, bz - 26)], 4), 4.3, 12), CR, tag="tap", uv=.9, hard=60); g.add("body", lathe([(-27.5, 3.4), (-27.5, 4.9), (-22, 5.1), (-21, 4.3)], (bx - 15.4, TY, bz), "Z", 18), CR, tag="tap"); g.add("body", lathe([(-31.2, 0), (-30.6, 1.3), (-29.2, 1.9), (-27.6, 1.6), (-26.6, 1.2)], (bx - 15.4, TY, bz), "Z", 12), "chocolate", tag="drop", uv=.9)
hdl = [lathe([(14, 0), (14, 4.8), (16, 5.6), (18, 5.0), (19, 5.4), (23, 5.4), (23, 0)], (0, 0, 0), "Z", 18), prism(fillet([(-4.6, 22, 1), (4.6, 22, 1), (7.8, 32, 5), (8.4, 52, 6), (5.0, 60, 4), (-5.0, 60, 4), (-8.4, 52, 6), (-7.8, 32, 5)]), -4.2, 4.2, "Y")]
for o, m, t, kw in ((hdl[0], BR, "taphandle", {}), (hdl[1], WD, "taphandle", dict(bevel=1.6, seg=2, wrap=(bx, TY, bz + 40, 0, 0, 1)))): rot(o, -14, "Y"); g.add("body", move(o, (bx, TY, bz)), m, tag=t, uv=1.15, **kw)

# ------------------------------------------------------------------ CO2 bottle between the legs of a bar stool
g.add("body", lathe([(536, 0), (536, 7.0), (541, 10.8), (548, 13.0), (556, 13.6), (648, 13.6), (655, 12.4), (661, 8.6), (664, 0)], (0, 0, 47.0), seg=28), "co2paint", tag="co2", uv=1.0); g.add("body", lathe([(528, 0), (528, 6.4), (533, 6.4), (534, 5.0), (538, 5.0), (538, 0)], (0, 0, 47.0), seg=18), BR, tag="valve")
for s in SIDES:
    g.add("body", cyl((s * 20.5, 516, 29.5), 4.8, 140, "Y", 18, .5), CR, tag="leg", share="leg", uv=.8); g.add("body", lathe([(648, 0), (648, 6.0), (650, 7.2), (662, 7.6), (668, 8.2), (671, 7.4), (672, 0)], (s * 20.5, 0, 29.5), seg=18), "rubber", tag="leg", share="foot")
    g.add("body", lathe([(566, 4.7), (566, 6.4), (572, 6.4), (572, 4.7)], (s * 20.5, 0, 29.5), seg=16, closed=True), SB, tag="leg", share="collar"); g.add("body", bolt((s * 27.0, 520.5, 30), (s, 0, 0), 9.0, 2.0, "slot", 16), SB, share="pv", tag="leg")

# ------------------------------------------------------------------ cocking handle: a turned tap handle
g.add("bolt", box((26, 122, 86), (6.5, 22, 11)), SB, bevel=.7, tag="handle"); g.add("bolt", box((14, 122, 86), (22, 16, 6)), SB, bevel=.4, tag="handle", uv=.5); g.add("bolt", cyl((28, 122, 86), 4.4, 13, "X", 16, .4), SB, tag="handle")
g.add("bolt", place(lathe([(0, 0), (0, 5.0), (.8, 6.6), (4, 6.8), (5, 5.8), (7, 5.8), (7, 0)], axis="Z", seg=20), (38, 122, 86), (1, 0, 0)), BR, tag="ferrule", uv=1.1)
g.add("bolt", place(lathe([(6.6, 0), (6.6, 5.0), (8, 6.6), (9.4, 6.6), (10.6, 5.2), (13, 5.4), (20, 7.6), (26, 8.3), (31, 7.8), (35, 5.6), (36.6, 2.8), (37, 0)], axis="Z", seg=20), (38, 122, 86), (1, 0, 0)), WD, tag="taphandle2", uv=1.15, wrap=(58, 122, 86, 1, 0, 0))

# ------------------------------------------------------------------ trigger housing, guard, trigger, safety, grip with a crown cork
th = prism(fillet([(-62, 38), (86, 38), (86, 30, 2), (76, 25, 3), (22, 25.5, 6), (-2, 30, 10), (-62, 35, 3)]), -14.2, 14.2); cut(th, box((0, 42, 30), (8.4, 22, 30))); g.add("body", th, PK, bevel=.9, tag="lower")
gd = prism(fillet([(15, 17), (20, 0, 7), (31, -12, 8), (64, -12, 10), (79, 4, 9), (85, 26, 4), (85, 33), (77.6, 33), (76.6, 24, 4), (71, 6, 7), (60, -5.8, 7), (34, -5.8, 6), (27, 3, 6), (24, 19)]), -7.4, 7.4); g.add("body", gd, PK, bevel=1.4, seg=2, tag="guard2")
tr = prism(fillet([(38, 38), (47, 38), (48, 27, 5), (44.6, 17.5, 9), (47.5, 5.0, 2), (44, 2.9, 1.5), (38.4, 13, 7), (37.6, 27, 6)]), -4.4, 4.4); g.add("trigger", tr, BR, bevel=1.2, seg=2, tag="trigger")
g.add("body", cyl((-17.4, 18, 33.4), 5.2, 34.8, "X", 18, .6), ST, tag="safety"); sl = prism(fillet([(14, 29, 2), (22, 29, 2), (39, 32, 2.6), (39, 36.4, 2.6), (22, 38, 2), (14, 38, 2)]), -20.4, -16.8); g.add("body", sl, ST, bevel=.6, tag="safety", uv=1.2); g.add("body", bolt((-20.4, 18, 33.4), (-1, 0, 0), 5.0, .8, "slot", 12), SB, tag="safety")
gf = s_grip((0, 13, 40), (0, -21, -60), [(0, 27, 27, 14.0), (.12, 23.0, 25, 14.4), (.24, 20.8, 24.4, 15.0), (.5, 23.6, 25.8, 16.4), (.8, 23.6, 26.2, 15.8), (.93, 26.6, 28, 16.6), (1, 28.6, 29, 17.2)], 2.6, 3.2, soft=11)
gp = mold(g, "body", s_sub(gf, s_box((-30, -30, 36.6), (30, 60, 80), .8), k=2), (-22, -62, -68), (22, 46, 38), WD, vox=1.1, tris=1700, tag="grip", uv=1.05); gp["wrap"] = (0, -5, -10, 0, .33, .94)
teeth = [((9.4 if k % 2 else 10.6) * math.cos(math.pi * k / 21), (9.4 if k % 2 else 10.6) * math.sin(math.pi * k / 21)) for k in range(42)]
for s in SIDES: ob = loft([[(x * q, y * q, z) for x, y in teeth] for q, z in ((1.0, -1.6), (1.0, .4), (.90, 1.7), (.80, 2.1), (.10, 2.2))]); g.add("body", place(ob, (s * 15.9, -5.5, -13), (s, 0, 0), (0, .33, .94)), "ketchup", tag="cork", uv=1.4)

# ------------------------------------------------------------------ stock: a piece of the counter with its brass edge
hw = swell([-300, -240, -150, -100, -62], [22.5, 21.0, 18.5, 19.5, 22])
sk = s_ext([(-60, 96, 3), (-92, 100, 14), (-150, 95, 40), (-298, 96, 5), (-298, -30, 8), (-262, -31, 16), (-216, 10, 34), (-146, 33, 40), (-96, 37, 20), (-60, 37, 3)], -26, 26, r=6.5, half=hw)
sm = mold(g, "body", sk, (-28, -300, -36), (28, -58, 104), WD, vox=1.5, tris=2300, tag="stock", uv=.95); sm["wrap"] = (0, -180, 50, 0, 1, 0)
bp = prism(fillet([(-297.5, -32, 1), (-297.5, 98.5, 1), (-306, 98.5, 5), (-311, 76, 14), (-309.5, 30, 60), (-311, -10, 14), (-306, -32, 5)]), -22.6, 22.6); g.add("body", bp, BR, bevel=1.4, seg=2, tag="butt", uv=.9)
for z in (78, -12): g.add("body", bolt((0, -310.6, z), (0, -1, 0), 9, 1.0, "slot", 16), SB, share="bs", tag="butt")
for s in SIDES: g.add("body", cyl((s * 21.6, -288, 74), 2.6, 178, "Y", 12, .8), BR, tag="footrail", uv=.8); [g.add("body", cyl((s * 21.6 - (3 if s > 0 else 1.5), y, 74), 2.9, 4.5, "X", 12, .3), BR, tag="footrail", share="post") for y in (-276, -199, -122)]

# ------------------------------------------------------------------ sights: a bottle opener, the ring of a gauge
def irons(part, mat, fold):
    P = lambda ob, m, k, **kw: g.add(part, ob, m, tag="iron", material=mat, share="i" + k, **kw); yr, yf, zt, zf = -38.0, 520.5, TOP + 11.0, 101.0
    claw = move(prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], yr - 8, yr + 8, "Y"), (0, 0, TOP - .4)); P(claw, SD, "claw", bevel=.6); P(bolt((-12.6, yr, TOP + 5), (-1, 0, 0), 6), SD, "cb")
    for s in SIDES: P(prism(stadium(yr, zt - 1, yr, zt + 3.4, 3.8), *X2(s, 6.6, 8.9)), SD, "re", bevel=.4); P(bolt((s * 8.9, yr, zt + 3.2), (s, 0, 0), 6.0, 1.2, "slot", 12), SB, "rb")
    op = prism(fillet([(-6.2, zt - 1, 1), (6.2, zt - 1, 1), (5.6, zt + 9, 6), (3.9, zt + 14, 8), (3.9, SIGHT - 15.4, 7), (11.4, SIGHT - 7.4, 6), (12.0, SIGHT + 5.4, 6), (7.0, SIGHT + 11.0, 4), (-7.0, SIGHT + 11.0, 4), (-12.0, SIGHT + 5.4, 6), (-11.4, SIGHT - 7.4, 6), (-3.9, SIGHT - 15.4, 7), (-3.9, zt + 14, 8), (-5.6, zt + 9, 6)]), yr - 1.5, yr + 1.5, "Y")
    cut(op, prism(fillet([(-6.4, SIGHT - 6.4, 4.4), (6.4, SIGHT - 6.4, 4.4), (8.6, SIGHT + 4.4, 3), (6.8, SIGHT + 7.4, 1.6), (2.8, SIGHT + 7.4, .8), (2.3, SIGHT + 5.4, .8), (-2.3, SIGHT + 5.4, .8), (-2.8, SIGHT + 7.4, .8), (-6.8, SIGHT + 7.4, 1.6), (-8.6, SIGHT + 4.4, 3)]), yr - 9, yr + 9, "Y"), cyl((0, yr - 9, SIGHT - 12.4), 1.9, 18, "Y", 16)); rear = [(op, SD, "opener", dict(bevel=.6, seg=2))]
    P(lathe([(zf - 5, 0), (zf - 5, 11.0), (zf + 1.0, 10.6), (zf + 2.6, 8.4), (zf + 4.0, 5.0), (zf + 7.4, 4.6), (zf + 7.4, 0)], (0, yf, 0), "Z", 22), BR, "fbase"); P(cyl((-7, yf, zf + 6.6), 2.6, 14, "X", 14, .4), SB, "fpin")
    col = lathe([(zf + 5.0, 0), (zf + 5.0, 4.0), (zf + 12, 4.0), (zf + 13, 3.0), (SIGHT - 16.5, 2.4), (SIGHT - 15.4, 3.6), (SIGHT - 12.6, 3.6), (SIGHT - 12.6, 0)], (0, yf, 0), "Z", 16); ringo = lathe([(-3.6, 11.8), (-3.6, 13.2), (-2.4, 14.0), (2.4, 14.0), (3.6, 13.2), (3.6, 11.8)], (0, yf, SIGHT), seg=36, closed=True)
    front = [(col, BR, "col", {}), (ringo, BR, "ring", {}), (prism([(-1.7, SIGHT - 12.4), (1.7, SIGHT - 12.4), (.72, SIGHT), (-.72, SIGHT)], yf - .9, yf + .9, "Y"), "ketchup", "needle", dict(bevel=.15)), (box((0, yf - 1.1, SIGHT - 1.1), (1.5, .7, 2.0)), "paint_orange", "tip", {})]
    for k, a in enumerate((28, 55, 125, 152)): front.append((move(rot(box((0, yf, 10.9), (.8, 2.0, 2.4)), 90 - a, "Y", (0, yf, 0)), (0, 0, SIGHT)), SB, f"tick{k}", {}))
    if fold: [rot(o, 90, "X", (0, yr, zt + 3.2)) for o, *_ in rear]; [rot(o, -90, "X", (0, yf, zf + 6.6)) for o, *_ in front]
    for o, m, k, kw in rear + front: P(o, m, k, **{"uv": 1.2, "hard": 60, **kw})
irons("body", IR, False); irons("irons_down", None, True)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 736, BORE)); g.socket("eject", (25.5, 132, 60), fwd=(1, -.1, -.25)); g.socket("sight", (0, 8, TOP + 9)); g.socket("iron_eye", (0, -168, SIGHT)); g.socket("under", (0, 385, 11.4), up=(0, 0, -1)); g.socket("laser", (25.8, 440, 46), up=(1, 0, 0))
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 368, 24)); g.socket("mag", (-10, 140, 34)); g.socket("stock", (0, -311, 34))
g.label("keg_print", (-35, 383, 84), "L", 80, 46, reach=16, wear=.42, only="keg"); g.label("keg_print", (35, 383, 84), "R", 80, 46, reach=16, wear=.42, only="keg")
g.label("crate_rear", (xm, y0, -4.0), "K", 80, 25, reach=3, wear=.30, only="crate"); g.label("crate_left", (x0, ym, -3.2), "L", 78, 31.5, reach=3, wear=.30, only="crate"); g.label("crate_left", (x1, ym, -3.2), "R", 78, 31.5, reach=3, wear=.30, only="crate")
g.label("gauge_dial", (gx, gy + .6, gz), "K", 25.4, 25.4, reach=1.2, wear=.05, only="dial"); g.label("tap_sign", (bx - .25 * 42, TY - 4.2, bz + 41), "K", 12.6, 31, reach=2.5, wear=.25, only="taphandle", rot=14); g.label("co2_print", (-13.6, 602, 48), "L", 62, 15, reach=7, wear=.35, only="co2"); g.label("co2_print", (13.6, 602, 48), "R", 62, 15, reach=7, wear=.35, only="co2")
for s, sd in zip(SIDES, "LR"): g.label("cork_print", (s * 18.0, -5.5, -13), sd, 16.4, 16.4, reach=1.2, wear=.35, only="cork", rot=-19 * s)
sl_ = ((-.91, 0, .41), (0, -1, 0)); g.text("SOLD BY THE CASE ONLY", (-20.4, 165, 114.6), sl_, 6.2, reach=5, only="cover", depth=0, font="print", fill=(.105, .040, .018), spacing=1.05)
g.text("WHOLESALE DIVISION", (-27.6, 223.5, 71.6), "L", 2.3, .22, only="nameplate"); g.text("HF-120", (-27.6, 223.5, 64.4), "L", 4.4, .28, only="nameplate"); g.text("PALLET QUANTITIES", (-27.6, 223.5, 58.6), "L", 2.0, .22, only="nameplate")
g.text("WARM ROUNDS MAY FOAM", (26.2, 14, 60), "R", 4.2, .20, "laser", only="plate"); g.text("RETURN EMPTIES FOR DEPOSIT", (-26.2, 14, 60), "L", 3.9, .20, "laser", only="plate"); g.text("SER. WS 120 120", (-26.2, 14, 53.6), "L", 2.4, .16, "laser", only="plate")
for x, y, z, r, a, o in ((-21, -205, 55, 19.5, 1.0, .5), (-21, -183, 43, 19.5, .55, 2.6), (21, -214, 50, 19.5, .95, 4.0), (21, -240, 22, 16.0, .5, 1.2), (-21, -268, 12, 16.0, .7, 5.2)): g.marks.append(dict(kind="glass", at=(x, y, z), r=r, amount=a, open=o, only="stock"))
g.wear((0, 385, 24), 84, .8, "rub"); g.wear((0, 715, BORE), 60, 1.0, "soot"); g.wear((0, 521, 60), 40, .6, "soot"); g.wear((-23, 140, 96), 34, .7, "brass"); g.wear((26, 134, 60), 40, .6, "brass"); g.wear((0, 0, 0), 60, .7, "smudge"); g.wear((0, 80, 126), 44, .7, "rub"); g.wear((52, 100, 86), 50, .9, "rub"); g.wear((-60, 92, 20), 60, .6); g.wear((0, -300, 0), 60, .6, "rub")
g.extra.update(hidden=["irons_down"], mid=(0, 130, 88), hold=dict(pos=(.095, .235, -.185), yaw=2.4, pitch=2.0, roll=-1.5))
done(g, cams=((-105, -300, 215), (0, -190, 160)))
