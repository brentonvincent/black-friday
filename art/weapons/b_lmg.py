"""Bulk Buy - belt-fed machine gun. Theme: warehouse club. The carrying handle is a sawn-off shopping cart handle on bent cart wire, the box is sold as 100 COUNT,
the feed cover says OPEN OTHER END. 100 rounds. Feed cover hinges up at its front edge; the rail with the sights stays on the receiver behind it."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *

BORE, DECK, TOP = 82.0, 99.0, 116.0
SIGHT = TOP + 9 + 22.0
g = Gun("wpn_lmg")
g.part("bolt", (24, 122, 86)); g.part("box", (-10, 140, 34)); g.part("cover", (0, 252, 106)); g.part("belt", (-20, 140, 98)); g.part("trigger", (0, 44, 33)); g.part("irons_down", (0, 0, 0), socket=False)
IR = "wpn_lmg_irons"; g.extra["same_uv"] = [IR]; SD, TN = "steel_dark", "polymer_tan"
X2 = lambda s, a, b: (a, b) if s > 0 else (-b, -a)                      # x range on one side

# ------------------------------------------------------------------ receiver: pressed steel with ribs and rivets
rc = prism(mirror2([(0, 34), (19.5, 34), (23, 37.5), (23, DECK), (0, DECK)]), -62, 262, "Y")
cut(rc, prism(rrect(0, 100, 39, 30, 3), 72, 246, "Y"), box2((-30, 98, 88), (-15, 184, 120)), box2((15, 112, 90), (30, 172, 120)))          # feed bay, belt gate left, link gate right
cut(rc, prism(rrect(0, BORE - 4, 27, 34, 4), -70, 240, "Y")); cut(rc, prism(rrect(0, 100, 32, 40, 3), 92, 190, "Y"))
cut(rc, prism(fillet([(92, 50, 5), (172, 50, 5), (172, 71, 5), (92, 71, 5)]), 10, 40)); cut(rc, prism(stadium(26, 86, 126, 86, 3.6), 10, 40))          # ejection port, cocking slot
for s in (-1, 1):
    a, b = X2(s, 21.9, 30)
    cut(rc, prism(fillet([(-50, 44, 3), (60, 44, 3), (74, 58, 4), (74, 76, 3), (-50, 76, 3)]), a, b)); cut(rc, prism(fillet([(196, 44, 3), (250, 44, 3), (250, 90, 3), (196, 90, 3)]), a, b))
g.add("body", rc, SD, bevel=.8, seg=2, tag="receiver", uv=1.05)
for s in (-1, 1):
    a, b = X2(s, 21.6, 24.0)
    for z in (52, 60, 68): g.add("body", prism(stadium(-42, z, 52, z, 2.3), a, b), SD, bevel=.9, tag="receiver", uv=1.0)
    for y, z in [(-55, 40), (-20, 40), (20, 40), (56, 40), (88, 40), (184, 40), (222, 40), (256, 40), (-55, 82), (-20, 84), (190, 84), (256, 94), (190, 62)]:
        if s > 0 and y == -20 and z == 84: continue
        g.add("body", place(lathe([(0, 3.3), (.9, 2.7), (1.5, 0)], axis="Z", seg=9), (s * 23, y, z), (s, 0, 0)), SD, share="rivet", tag="rivet", uv=1.2)
g.add("body", box2((-21, -64, 36), (21, -61, 98)), SD, tag="receiver", uv=.4)
tray = prism(fillet([(-36, 96, 4), (17, 96), (17, 188), (-36, 188, 4)]), 89.6, 91.6, "Z"); cut(tray, box2((-3.6, 60, 80), (3.6, 200, 100)), prism(stadium(-26, 142, -14, 142, 3), 80, 100, "Z"))
g.add("body", tray, "steel_bright", bevel=.4, tag="tray")
bc = cyl((0, 40, BORE - 6), 11.5, 128, "Y", 24, .8); cut(bc, box2((-20, 100, 82), (20, 180, 100))); g.add("body", bc, "steel_bright", bevel=.3, tag="inside", uv=.7)

# fixed rear deck with the rail
dk = prism(mirror2([(0, DECK - 1), (21.5, DECK - 1), (21.5, 104), (12.4, TOP), (0, TOP)]), -60, 68, "Y"); cut(dk, prism([(-62, 104), (-62, 120), (-46, 120)], -30, 30)); cut(dk, prism([(70, 99), (70, 120), (62, 120)], -30, 30)); g.add("body", dk, SD, bevel=.7, seg=2, tag="deck", uv=1.1)
for i, r in enumerate(rail(-46, 62, (0, 0, TOP - .4))): g.add("body", r, "alu", bevel=.4 if i else .3, tag="rail", uv=1.2 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)

# ------------------------------------------------------------------ feed cover (part), pressed top with stiffening ribs, working insides
cv = prism(sym([(0, DECK + .3), (23, DECK + .3), (23, 107, 1), (16.5, 119.6, 3), (0, 120.6)]), 71.5, 250, "Y"); cut(cv, prism(mirror2([(0, 90), (20.6, 90), (20.6, 106), (15.0, 117), (0, 117.6)]), 74.5, 247, "Y"))
cut(cv, box2((-40, 98, 90), (-10, 184, 107.4)), box2((10, 112, 90), (40, 172, 104)), box2((-40, 243, 90), (-14, 260, 113)), box2((14, 243, 90), (40, 260, 113)))
g.add("cover", cv, SD, bevel=.7, seg=2, tag="cover", uv=1.25)
for x in (-9.5, 0, 9.5): g.add("cover", prism(fillet([(88, 118.5), (236, 118.5), (229, 122.6, 3), (95, 122.6, 3)]), x - 2.1, x + 2.1), SD, bevel=.9, seg=2, tag="cover", uv=1.2)
lip = prism(fillet([(97, 107, 1), (185, 107, 1), (185, 109.4, 1), (97, 109.4, 1)]), -31, -19); g.add("cover", rot(lip, 14, "Y", (-19, 0, 108)), SD, bevel=.5, tag="cover")
lt = prism(fillet([(63.5, 108, 1), (75, 108), (75, 120.5, 2), (69, 122.5, 2), (63.5, 119, 2)]), -13, 13); cut(lt, *[box((x, 63.3, 114), (1.5, 2.2, 20)) for x in np.arange(-10, 11, 4)]); g.add("cover", lt, "steel", bevel=.6, tag="latch", uv=1.2)
g.add("cover", cyl((-25.5, 80, 110.5), 3.4, 51, "X", 16, .5), "steel", tag="latch"); [g.add("cover", place(knob((0, 0, 0), 5.4, 6, 12, "Z", .6), (s * 23.0, 80, 110.5), (s, 0, 0)), "steel", share="latchk", tag="latch") for s in (-1, 1)]
g.add("cover", cyl((-13.4, 252, 106), 5.2, 26.8, "X", 20, .4), SD, tag="hinge")
fa = prism(fillet([(-3, 100, 2), (3, 100, 2), (4.5, 170, 3), (-7, 236, 4), (-12, 234, 3), (-4, 168, 3)]), 112, 115.6, "Z"); g.add("cover", fa, "steel_bright", bevel=.5, tag="feed", uv=.8); g.add("cover", cyl((-9, 228, 108), 5, 10, "Z", 16, .5), "steel_bright", tag="feed", uv=.7)
for x, y in ((-13, 124), (-13, 160), (7, 124), (7, 160)): g.add("cover", prism(fillet([(x - 5, 106, 1), (x + 5, 104.6, 1), (x + 5, 113, 1), (x - 5, 113, 1)]), y - 8, y + 8, "Y"), "steel_bright", bevel=.4, tag="feed", uv=.7)
for s in (-1, 1): e = prism(fillet([(243, 98), (262, 98), (262, 107, 4), (256.5, 112, 5), (247.5, 112, 5), (243, 105, 3)]), *X2(s, 14.2, 23)); g.add("body", e, SD, bevel=.6, tag="hinge"); g.add("body", bolt((s * 23, 252, 105.6), (s, 0, 0), 7.5, kind="slot"), "steel", share="hb", tag="hinge")

# ------------------------------------------------------------------ belt: 57 mm rounds in dark steel links, from the box mouth into the tray
CX = 140.0; path = spline([(0, 0, 97.4), (-13, 0, 97.6), (-26, 0, 97.2), (-39, 0, 92.5), (-47.5, 0, 82), (-50.5, 0, 69), (-49, 0, 55), (-45, 0, 42), (-42, 0, 28)], .5); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); PIT = 13.1
def on(t): return np.array([np.interp(t, d, path[:, k]) for k in range(3)])
def cartridge(part, x, z, tip="copper", y0=CX - 28.5):
    g.add(part, lathe([(0, 0), (0, 4.8), (1.5, 4.9), (2.0, 4.2), (2.9, 4.2), (3.7, 5.5), (32, 5.25), (36.5, 3.75), (42.5, 3.7), (42.5, 0)], (x, y0, z), seg=12), "brass", tag="case", share="case", uv=.9)
    g.add(part, lathe([(41, 0), (41, 3.1), (46, 3.05), (51, 2.2), (55, 1.0), (56.6, .35), (56.8, 0)], (x, y0, z), seg=10), tip, tag="tip", share="tip_" + tip, uv=.9)
def link(part, p, q):                                                 # one ring round this case, two round the next one, a web between
    A, B = np.array((p[0], p[2])), np.array((q[0], q[2])); w = B - A; a0 = math.degrees(math.atan2(w[1], w[0]))
    def ring(c, a, y0, y1, ro=6.45, ri=5.6): o = [(c[0] + ro * math.cos(math.radians(t)), c[1] + ro * math.sin(math.radians(t))) for t in np.linspace(a - 128, a + 128, 9)]; i = [(c[0] + ri * math.cos(math.radians(t)), c[1] + ri * math.sin(math.radians(t))) for t in np.linspace(a + 128, a - 128, 9)]; return prism(o + i, y0, y1, "Y")
    y = CX - 28.5 + 10; S = "steel_dark"; g.add(part, ring(A, a0, y + 6.4, y + 15.6), S, tag="link", share="l1", uv=.8); g.add(part, ring(B, a0 + 180, y, y + 5.8), S, tag="link", share="l2", uv=.8); g.add(part, ring(B, a0 + 180, y + 16.2, y + 22), S, tag="link", share="l2", uv=.8)
    u = w / np.linalg.norm(w); n = np.array((-u[1], u[0])); c = A + u * 6.55
    for k in (-1, 1): m = c + n * 3.0 * k; h = [m - u * 1.3 - n * .4, m + u * 1.3 - n * .4, m + u * 1.3 + n * .4, m - u * 1.3 + n * .4]; g.add(part, prism([tuple(x) for x in h], y + .3, y + 21.7, "Y"), S, tag="link", share="l3", uv=.6)
N = int(d[-1] // PIT) + 1; P = [on(PIT * k) for k in range(N)]
for k, p in enumerate(P):
    cartridge("belt", p[0], p[2], "paint_orange" if k % 5 == 3 else "copper")
    if k + 1 < N: link("belt", p, P[k + 1])

# ------------------------------------------------------------------ box: tan plastic, clear strip, the belt leaves through a mouth on the left
bx0 = s_box((-58, 92, -88), (34, 188, 33), 6.5); ribs3 = s_add(*[s_box((-60, 90, z - 2.6), (36, 190, z + 2.6), 2.2) for z in (-70, 14)], *[s_box((-60, y - 3, -90), (36, y + 3, 20), 2.4) for y in (100, 180)], k=1.5)
bxf = s_sub(s_add(bx0, ribs3, k=2.0), s_box((-54, 108, 8), (-34, 172, 60), 2.0), s_box((-30, 108, 26), (30, 172, 60), 2.0), k=.8)
mold(g, "box", bxf, (-61, 89, -91), (37, 191, 34), TN, vox=1.25, tris=2050, cuts=[prism(fillet([(130, -58, 2), (150, -58, 2), (150, 4, 2), (130, 4, 2)]), -70, -56.6)], tag="box", uv=.95)
g.add("box", prism(fillet([(131.5, -56.5, 1.5), (148.5, -56.5, 1.5), (148.5, 2.5, 1.5), (131.5, 2.5, 1.5)]), -57.6, -56.2), "window", bevel=.3, tag="window", uv=1.2)
g.add("box", prism(rrect(-10, 140, 34, 40, 3), 30, 36.5, "Z"), SD, bevel=.8, tag="boxlatch"); g.add("box", prism(fillet([(182, 6, 1), (195, 10, 3), (195, 32, 2), (189, 36, 2), (182, 34, 1)]), -18, -2), SD, bevel=.8, tag="boxlatch")
g.add("body", box2((-20, 100, 30), (10, 180, 35.5)), SD, bevel=.8, tag="receiver", uv=.6)

# ------------------------------------------------------------------ barrel, gas system, muzzle, hot parts
prof = [(0, 0), (0, 15.5), (22, 15.5), (24, 13.4), (250, 13.4), (254, 12.0), (408, 11.2), (412, 9.8), (418, 9.8), (418, 0)]
br = lathe(prof, (0, 258, BORE), seg=36)
cut(br, *[rot(prism(stadium(556, BORE, 640, BORE, 2.6, 4), 9.2, 20), 45 * k, "Y", (0, 0, BORE)) for k in range(8)])                       # straight flutes in front of the gas block
g.add("body", br, SD, tag="barrel", uv=.8)
mz = lathe([(0, 9.8), (0, 13.6), (2, 14.6), (12, 14.6), (15, 12.8), (62, 12.2), (64.5, 11.0), (64.5, 7.6), (24, 5.2), (0, 5.2)], (0, 670.5, BORE), seg=30, closed=True)
cut(mz, *[rot(prism(stadium(692, BORE, 726, BORE, 2.7, 4), 3, 24), 72 * k + 18, "Y", (0, 0, BORE)) for k in range(5)]); g.add("body", mz, SD, bevel=.5, tag="muzzle", uv=1.1)
gb = prism(fillet([(-10, 40, 4), (10, 40, 4), (12.5, 60, 3), (17, 76, 4), (17, 92, 6), (9, 100, 4), (-9, 100, 4), (-17, 92, 6), (-17, 76, 4), (-12.5, 60, 3)]), 508, 546, "Y"); g.add("body", gb, SD, bevel=1.0, tag="gasblock")
g.add("body", cyl((0, 262, 52), 8.6, 246, "Y", 24, .6), SD, tag="gas", uv=.6); g.add("body", knob((0, 545, 52), 9.4, 11, 16, "Y", .8), "steel", tag="gas"); g.add("body", cyl((0, 556, 52), 6, 5, "Y", 18, .8), "steel", tag="gas")
for y in (300, 330): g.add("body", tube((0, y, BORE), 15.8, 13.2, 8, "Y", 24, .5), "steel", tag="collar", uv=.7)
# top heat shield, square windows
aa = lambda r, a0, a1, n: [(r * math.cos(math.radians(t)), BORE + r * math.sin(math.radians(t))) for t in np.linspace(a0, a1, n)]
hs = prism(aa(21.4, 8, 172, 12) + aa(19.8, 172, 8, 12), 342, 500, "Y")
for k in range(6):
    for t in (0, -46, 46): cut(hs, rot(prism(fillet([(-4.4, 351 + 24.5 * k, 2), (4.4, 351 + 24.5 * k, 2), (4.4, 366 + 24.5 * k, 2), (-4.4, 366 + 24.5 * k, 2)], tol=.35), BORE + 8, BORE + 30, "Z"), t, "Y", (0, 0, BORE)))
g.add("body", hs, SD, bevel=.35, tag="shield", uv=1.15, where=lambda c: math.hypot(c[0], c[2] - BORE) > 20.7)

# ------------------------------------------------------------------ handguard, tan, with grooves for the fingers
sec = s_ext([(-23, 74, 3), (-25.5, 52, 8), (-19, 28, 9), (19, 28, 9), (25.5, 52, 8), (23, 74, 3)], 270, 500, "Y", r=3.2)
def guard(p):
    y, z = p[:, 1], p[:, 2]; k = (y - 300) / 17.0; t = np.abs(k - np.floor(k) - .5) * 2; gr = np.clip((t - .42) / .3, 0, 1); gr = gr * gr * (3 - 2 * gr); return sec(p) + 2.4 * gr * np.clip((y - 300) / 4, 0, 1) * np.clip((470 - y) / 4, 0, 1) * np.clip((64 - z) / 5, 0, 1)
hgf = s_sub(guard, s_cyl((0, 260, BORE), (0, 510, BORE), 17.5, .5), s_box((-12, 260, 40), (12, 510, 100), 3), s_box((-40, 482, 60), (40, 512, 90), 2), k=1.0)
mold(g, "body", hgf, (-28, 268, 25), (28, 502, 76), TN, vox=1.25, tris=2650, tag="guard", uv=1.0)
for s in (-1, 1): g.add("body", bolt((s * 24.4, 284, 60), (s, 0, 0), 8, kind="button"), "steel", share="hg8", tag="bolt"); g.add("body", bolt((s * 24.4, 488, 54), (s, 0, 0), 8, kind="button"), "steel", share="hg8", tag="bolt")

# bipod, folded forward under the barrel
hb = prism(fillet([(-20, 34, 4), (20, 34, 4), (20, 46, 3), (12, 50, 3), (-12, 50, 3), (-20, 46, 3)]), 512, 534, "Y"); g.add("body", hb, SD, bevel=.9, tag="bipod")
for s in (-1, 1):
    g.add("body", cyl((s * 14, 520, 41), 5.0, 78, "Y", 18, .6), "steel", tag="bipod", share="bl1", uv=.8); g.add("body", cyl((s * 14, 596, 41), 3.7, 66, "Y", 16, .4), "steel_bright", tag="bipod", share="bl2", uv=.7); g.add("body", knob((s * 14, 592, 41), 6.4, 9, 12, "Y", .7, both=True), SD, tag="bipod", share="bl3")
    g.add("body", move(prism(fillet([(655, 34, 3), (668, 33, 3), (672, 40, 2), (668, 48, 3), (656, 48, 3)]), -6, 6), (s * 14, 0, 0)), "rubber", bevel=1.2, tag="bipod", share="bl4")

# ------------------------------------------------------------------ carrying handle: a piece of a shopping cart
HX, HZ = -39.0, 124.0
cl = tube((0, 296, BORE), 19.6, 15.6, 13, "Y", 24, .6); cl2 = tube((0, 414, BORE), 24.4, 21.2, 11, "Y", 24, .5); g.add("body", cl, "steel", tag="handle"); g.add("body", cl2, "steel", tag="handle")
for y0, y1 in ((302.5, 318), (419.5, 404)):
    w = spline([(-13, y0, BORE + 15), (-20, y0, BORE + 21), (-29, y0 + (y1 - y0) * .3, BORE + 30), (HX + 1, y1, HZ - 9), (HX, y1, HZ)], 4); g.add("body", sweep(w, 3.0, 10), "chrome", tag="handle", uv=.9)
    for s in (-1, 1): w2 = spline([(-6, y0 + s * 4.0, BORE + (18 if y0 < 400 else 23.5)), (-20, y0 + s * 4.6, BORE + 24), (HX + 4, y1 + s * 5.0, HZ - 8)], 5); g.add("body", sweep(w2, 1.7, 8), "chrome", tag="handle", uv=.8)
g.add("body", cyl((HX, 292, HZ), 6.6, 138, "Y", 24, .8), "chrome", tag="handle", uv=.7)
g.add("body", lathe([(0, 6.7), (0, 9.4), (1.5, 11.6), (6, 12.6), (12, 12.4), (100, 12.4), (106, 12.6), (110.5, 11.6), (112, 9.4), (112, 6.7)], (HX, 305, HZ), seg=32, closed=True), "plastic_green", tag="sleeve", uv=1.5)
for y in (291, 428): g.add("body", lathe([(0, 0), (0, 6), (.8, 7.6), (3, 8.2), (5, 7.6), (5.8, 6.4), (5.8, 0)], (HX, y - 2, HZ), seg=20), "plastic_orange", tag="cap", share="hcap")

# ------------------------------------------------------------------ sights: post with ears in front, notched drum aperture at the back
def rear(part, mat, fold):
    y = -40.0; b = prism([(-12.6, 2.5), (-12.6, 8.5), (-9.6, 11.4), (9.6, 11.4), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - 9, y + 9, "Y"); move(b, (0, 0, TOP - .4)); g.add(part, b, SD, bevel=.5, tag="iron", material=mat)
    q = prism(fillet([(-9.5, TOP + 10), (9.5, TOP + 10), (9.5, SIGHT - 4, 3), (7.4, SIGHT + 8.8, 6), (-7.4, SIGHT + 8.8, 6), (-9.5, SIGHT - 4, 3)]), y - 2, y + 2, "Y"); cut(q, cyl((0, y - 9, SIGHT), 6.2, 18, "Y", 32)); obs = [(q, SD, .5)]
    for s in (-1, 1): obs.append((place(knob((0, 0, 0), 5.6, 5, 14, "Z", .7), (s * 9.0, y, SIGHT - 10), (s, 0, 0)), "steel", 0))
    for o, m, w in obs:
        if fold: rot(o, 90, "X", (0, y, TOP + 12.0))
        g.add(part, o, m, bevel=w, tag="iron", material=mat, uv=1.3)
def front(part, mat, fold):
    y = 527.0; Z = 98.0; obs = []
    e = prism(fillet([(-7, Z), (7, Z), (8.5, 118, 6), (12.2, SIGHT - 4, 5), (10.6, SIGHT + 7.4, 1), (8.2, SIGHT + 7.4, 1), (9.4, SIGHT - 3, 4), (5.0, 128, 6), (-5.0, 128, 6), (-9.4, SIGHT - 3, 4), (-8.2, SIGHT + 7.4, 1), (-10.6, SIGHT + 7.4, 1), (-12.2, SIGHT - 4, 5), (-8.5, 118, 6)]), y - 3.4, y + 3.4, "Y"); cut(e, prism(stadium(0, 108, 0, 119, 3), y - 9, y + 9, "Y")); obs.append((e, SD, .5))
    p = lathe([(126, 0), (126, 2.6), (131, 2.6), (131.5, 1.9), (SIGHT - .3, 1.8), (SIGHT, 1.4), (SIGHT, 0)], (0, y, 0), "Z", 12); obs.append((p, "steel", 0)); obs.append((cyl((0, y - 2.6, SIGHT - 2.1), 1.55, 2.4, "Y", 16), "paint_orange", 0))
    for o, m, w in obs:
        if fold: rot(o, -90, "X", (0, y, Z + 4))
        g.add(part, o, m, bevel=w, tag="dot" if m == "paint_orange" else "iron", material=mat, uv=1.6 if m == "paint_orange" else 1.1)
rear("body", IR, False); front("body", IR, False); rear("irons_down", None, True); front("irons_down", None, True); g.extra["emissive"] = {"dot": (1.0, .30, .05)}

# ------------------------------------------------------------------ cocking handle
k1 = box((25.4, 122, 86), (5.5, 22, 11)); g.add("bolt", k1, "steel", bevel=.7, tag="handle"); g.add("bolt", cyl((26, 122, 86), 4.2, 18, "X", 18, .5), "steel", tag="handle")
kn = place(lathe([(0, 0), (0, 5.6), (1.5, 7.2), (22, 7.6), (25, 6.4), (26, 4), (26, 0)], axis="Z", seg=18), (42, 122, 86), (1, 0, 0)); g.add("bolt", kn, "polymer", tag="handle", uv=1.1); g.add("bolt", box((14, 122, 86), (22, 16, 6)), "steel", bevel=.4, tag="handle", uv=.5)

# ------------------------------------------------------------------ trigger group, grip, stock
th = prism(fillet([(-62, 38), (86, 38), (86, 31, 2), (76, 25, 3), (22, 25.5, 6), (-2, 30, 10), (-62, 35, 3)]), -13.6, 13.6); cut(th, box((0, 42, 30), (8.4, 22, 30))); g.add("body", th, SD, bevel=.9, tag="lower")
gd = prism(fillet([(15, 17), (21, 1, 6), (31, -10, 7), (64, -10, 9), (78, 5, 9), (84, 26, 4), (84, 33), (77, 33), (76, 24, 4), (70.5, 7, 6), (60, -4.4, 6), (34, -4.4, 5), (27.5, 4, 5), (24, 19)]), -6.8, 6.8); g.add("body", gd, SD, bevel=1.1, tag="guard2")
tr = prism(fillet([(38, 38), (47, 38), (48, 27, 5), (44.6, 17.5, 9), (47.5, 5.5, 2), (44, 3.4, 1.5), (38.4, 13, 7), (37.6, 27, 6)]), -3.9, 3.9); g.add("trigger", tr, "steel_bright", bevel=1.0, seg=2, tag="trigger")
g.add("body", cyl((-17.0, 18, 33.4), 5, 34, "X", 20, .6), "steel", tag="safety"); sl = prism(fillet([(14, 29, 2), (22, 29, 2), (38, 32, 2.6), (38, 36, 2.6), (22, 38, 2), (14, 38, 2)]), -19.6, -16.2); g.add("body", sl, "steel", bevel=.6, tag="safety", uv=1.2)
gr = s_grip((0, 13, 40), (0, -21, -58), [(0, 27, 27, 13.8), (.12, 23.0, 25, 14.2), (.24, 20.8, 24.4, 14.8), (.5, 23.6, 25.6, 16.0), (.8, 23.6, 25.6, 15.4), (.94, 26, 27, 15.8), (1, 28, 28, 16.6)], 2.8, 3.6, soft=11)
wd = swell([-300, -240, -150, -100, -62], [21, 19.5, 17.5, 19, 21.5])
bt = s_ext([(-60, 97, 3), (-92, 100, 14), (-140, 97, 40), (-296, 97, 6), (-296, -30, 10), (-262, -30, 16), (-222, 14, 26), (-150, 32, 40), (-96, 36, 20), (-60, 36, 3)], -24, 24, r=6.0, half=wd)
wd2 = swell([-300, -240, -150, -100, -62], [17.2, 15.6, 13.8, 15, 17])
pk = [s_ext([(-118 - 34 * i, 84 - 1.5 * i, 5), (-140 - 34 * i, 84 - 1.5 * i, 5), (-140 - 34 * i, 40 - 8.5 * i - 4 * (i > 3), 5), (-118 - 34 * i, 46 - 8 * i, 5)], -40, 40, r=1.5) for i in range(5)]
core = s_ext([(-80, 92, 3), (-290, 92, 3), (-290, -30, 3), (-80, -30, 3)], -24, 24, r=1.0, half=wd2)
stock = s_sub(bt, s_sub(s_add(*pk, k=.1), core, k=1.5), k=1.2)
mold(g, "body", s_sub(gr, s_box((-30, -30, 36.6), (30, 60, 80), .8), k=2), (-22, -60, -66), (22, 44, 38), TN, vox=1.1, tris=1600, tag="grip", uv=1.0)
mold(g, "body", stock, (-26, -300, -34), (26, -58, 104), TN, vox=1.4, tris=2750, tag="stock", uv=.9)
pad = prism(fillet([(-295.5, -31, 1), (-295.5, 98, 1), (-309, 97, 6), (-314.5, 74, 14), (-313, 28, 60), (-314.5, -10, 14), (-309, -31, 5)]), -21, 21); cut(pad, *[box((0, -315, -20 + 11 * k), (60, 8, 4)) for k in range(11)]); g.add("body", pad, "rubber", bevel=1.4, tag="pad", uv=.8)
sr = prism(fillet([(-298, 97.6, 1), (-268, 97.6, 2), (-262, 100.5, 2), (-298, 101.5, 1)]), -15, 15); g.add("body", sr, SD, bevel=.6, tag="shoulder")
for s in (-1, 1): g.add("body", place(tube((0, 0, -4), 7.6, 4.6, 5, "Z", 18), (s * 20.8, -80, 64), (s, 0, 0)), SD, tag="qd", share="qd")

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 735, BORE)); g.socket("eject", (25, 132, 60), fwd=(1, -.1, -.25)); g.socket("sight", (0, 8, TOP + 9)); g.socket("iron_eye", (0, -168, SIGHT)); g.socket("under", (0, 385, 28), up=(0, 0, -1)); g.socket("laser", (22.2, 480, 66), up=(1, 0, 0))
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 368, 40)); g.socket("mag", (-10, 140, 34)); g.socket("stock", (0, -314, 34))
g.text("BULK BUY", (-23, 222, 71), "L", 7.2, font="engrave", fill="laser"); g.text("5.56 BELT 100 CT", (-23, 222, 61), "L", 3.0, fill="laser"); g.text("VALUE CENTER WAREHOUSE  MOD. BB-100", (23, 5, 40), "R", 2.6); g.text("SER. VC-1127-0230", (-23, 222, 53), "L", 2.6)
g.text("OPEN OTHER END", (-19.6, 168, 113.2), ((-.89, 0, .46), (0, -1, 0)), 7.0, reach=5, only="cover", depth=0, font="print", fill=(.86, .84, .78), spacing=1.06); g.text("VALUE CENTER", (HX - 4, 361, HZ + 11), "T", 9.5, reach=14, depth=0, fill=(.95, .93, .88), only="sleeve", rot=0)
for sd in "LR": g.stipple([(10, 24), (24, 20), (15, -8), (2, -48), (-34, -52), (-26, -20), (-12, 22)], sd, "stipple", 1.5, .25, only="grip")
g.label("bulk_box", (-12, 89, -27), "K", 76, 57, reach=5, wear=.32, only="box"); g.label("limit4", (-58, 170, -34), "L", 33, 19, rot=4, reach=6, wear=.3, only="box")
g.wear((0, 380, 46), 80, .8, "rub"); g.wear((0, 700, BORE), 50, 1.0, "soot"); g.wear((0, 527, 60), 40, .7, "soot"); g.wear((-23, 140, 96), 30, .6, "brass"); g.wear((0, 0, 0), 60, .7, "smudge"); g.wear((HX, 361, HZ), 70, .7, "rub"); g.wear((0, 80, 118), 40, .7, "rub"); g.wear((24, 80, 86), 46, .9, "rub")
g.extra.update(hidden=["irons_down"], mid=(0, 130, 88), hold=dict(pos=(.095, .235, -.185), yaw=2.4, pitch=2.0, roll=-1.5))
tidy(g, cams=((-105, -300, 210), (0, -190, 150))); g.finish(cull=False)
