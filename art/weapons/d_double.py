"""Two for One - the double-barrelled shotgun from the hunting counter. A silvery action engraved with scrolls and shopping bags, walnut that hands have worn for forty years,
a red rubber pad, a leather cuff with four spare shells, and two barrels that somebody cut short with a hacksaw and only half filed clean. Breaks open at the hinge pin."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BY, BZ, MY = 104.0, 62.0, 494.0                                         # breech face, height of the bores, muzzle
XB, XM = 14.2, 12.0                                                     # half the distance between the bores at the breech and at the muzzle
HY, HZ = 150.0, 36.0                                                    # hinge pin
SIGHT = 88.0                                                            # line of sight
g = Gun("wpn_double")
g.part("barrels", (0, HY, HZ)); g.part("shell_a", (-XB, BY + .4, BZ)); g.part("shell_b", (XB, BY + .4, BZ)); g.part("lever", (0, 86, 76)); g.part("trigger", (0, 55, 22))
CO, BL, SB, SD, WO = "coin", "blued_worn", "steel_bright", "steel_dark", "walnut"
TOE = math.degrees(math.atan((XB - XM) / (MY - BY)))
RB = lambda y: float(np.interp(y, [104, 164, 240, 360, 494], [13.6, 13.4, 12.2, 11.2, 10.9]))       # outside radius of a barrel
XC = lambda y: XB + (XM - XB) * (y - BY) / (MY - BY)
def bar(ob, s): return move(rot(ob, s * TOE, "Z", (0, BY, 0)), (s * XB, 0, 0))                       # from the middle of the gun onto the axis of one barrel
def arcs(r, a0, a1, n): return [(HY + r * math.cos(math.radians(a)), HZ + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


# ------------------------------------------------------------------ barrels: two tubes, ribs above and below, cut ends still bright from the file
B = "barrels"
for s in (-1, 1):
    o = lathe([(0, 11.3), (0, 13.6), (60, 13.4), (136, 12.2), (256, 11.2), (389.2, 10.9), (389.2, 9.2), (330, 9.2), (330, 10.4), (1.7, 11.3)], (0, BY + .4, BZ), seg=40, closed=True); g.add(B, bar(o, s), BL, tag="barrel", share=None)
    g.add(B, bar(lathe([(1.7, 11.35), (1.7, 10.5), (68, 10.45), (75, 9.25), (331, 9.2), (331, 9.7), (76, 9.8), (68, 11.35)], (0, BY + .4, BZ), seg=28, closed=True), s), SB, tag="bore", uv=.45)
    g.add(B, bar(lathe([(389.2, 9.2), (389.2, 10.9), (389.9, 10.7), (390, 10.3), (390, 9.45), (389.6, 9.2)], (0, BY + .4, BZ), seg=40, closed=True), s), "cutsteel", tag="cut", uv=1.6)
tr_ = prism(fillet([(BY + .6, BZ + 4), (MY - 1.6, BZ + 3), (MY - 1.6, 73.2), (BY + .6, 75.8)]), -5.6, 5.6); cut(tr_, *[bar(cyl((0, BY - 4, BZ), 10.6, 480, "Y", 24), s) for s in (-1, 1)]); g.add(B, tr_, BL, bevel=.35, tag="rib", uv=1.25, where=lambda c: c.z > 72)
lr = prism([(336, BZ - 4), (336, 51.4), (MY - 1.6, 52.2), (MY - 1.6, BZ - 4)], -3.8, 3.8); g.add(B, lr, BL, bevel=.3, tag="ribdown", uv=.8)
g.add(B, prism(ngon(0, BZ, 5.4, 4, 45), MY - 3.4, MY - .7, "Y"), "brass", bevel=.5, tag="solder", uv=1.2)                                            # the gap between the cut ends, filled with solder
fl = box((0, 131, 52.4), (52.6, 52.8, 6.6)); cut(fl, *[bar(cyl((0, BY - 4, BZ), 12.6, 90, "Y", 28), s) for s in (-1, 1)]); g.add(B, fl, SB, bevel=.5, tag="flats", uv=.9)
lp = prism(fillet([(BY + 6, 54), (162, 54), (163, 47, 3), (156, HZ + 9), *arcs(6.35, 68, 262, 12), (147, 26.6, 2), (134, 26.6, 3), (131, 33, 2), (125, 33.4, 2), (123, 40, 2), (BY + 9, 41, 3)]), -5.5, 5.5); g.add(B, lp, SB, bevel=.45, tag="lump", uv=1.0)
ex = box((0, BY + 1.9, BZ - 4.6), (31, 3.0, 17.4)); cut(ex, *[cyl((s * XB, BY - 3, BZ), 10.35, 20, "Y", 28) for s in (-1, 1)]); g.add(B, ex, SB, bevel=.3, tag="extractor", uv=1.2)

# front sight: a ramp brazed on after the cut, a store-bought glowing bead in a brass foot
rp = prism(fillet([(446, 72), (MY - 3, 72), (MY - 3, 80.4, 1), (478, 81.4, 3), (462, 76.4, 18), (446, 73.9)]), -3.5, 3.5); g.add(B, rp, SD, bevel=.6, tag="ramp", uv=1.3)
g.add(B, prism(fillet([(476, 79.5), (489.6, 79.5), (488.2, SIGHT + 1, 1.5), (485, SIGHT + 1, 1.5), (479, 82.4, 3)]), -1.5, 1.5), "brass", bevel=.35, tag="beadfoot", uv=1.3)
g.add(B, lathe([(0, 0), (0, 2.15), (.4, 2.5), (9, 2.5), (9.4, 2.15), (9.4, 0)], (0, 480.6, SIGHT), seg=16), "brass", tag="beadfoot"); g.add(B, lathe([(-.5, 0), (-.35, 1.0), (.1, 1.75), (.6, 1.85), (.6, 0)], (0, 480.2, SIGHT), seg=14), "paint_orange", tag="bead", material="wpn_glow_orange")
# standing leaf with a round notch, one that folds in front of it
def leaf(y, fold):
    p = prism(fillet([(-8.6, 74), (8.6, 74), (8.6, 90.4, 2), (3.0, 90.4, .6), (3.0, SIGHT), *[(3.1 * math.cos(a), SIGHT + 3.1 * math.sin(a)) for a in np.linspace(-.15, -math.pi + .15, 9)], (-3.0, SIGHT), (-3.0, 90.4, .6), (-8.6, 90.4, 2)]), y - 1.1, y + 1.1, "Y"); return rot(p, -84, "X", (0, y, 77)) if fold else p
g.add(B, prism(fillet([(176, 74), (206, 74), (206, 77.4, 1), (203, 78.6, 1.5), (179, 78.6, 1.5), (176, 77.4, 1)]), -8.0, 8.0), SD, bevel=.6, tag="leafbase", uv=1.2); g.add(B, leaf(184, False), SD, bevel=.3, tag="leaf", uv=1.5); g.add(B, leaf(192, True), SD, bevel=.3, tag="leaf", uv=1.1)
g.add(B, prism([(-.65, 78.6), (.65, 78.6), (.65, 83.6), (-.65, 83.6)], 182.5, 183.0, "Y"), "brass", tag="leafline")
for s in (-1, 1): g.add(B, place(cyl((0, 0, -1), 2.3, 1.7, "Z", 12, .3), (s * 8.0, 184, 77), (s, 0, 0)), "steel", tag="leafpin", share="lpin")
for y in (180, 202): g.add(B, bolt((0, y, 78.5), (0, 0, 1), 4.0, .7, "slot", 12), "steel", tag="leafpin", share="lscr") if y > 190 else None

# fore-end: walnut hugging the barrels, steel head that turns on the knuckle, latch below, horn tip
wo = s_ext([(171, 60.5, 1), (322, 58.5, 5), (341, 52, 9), (339, 40, 10), (316, 31.5, 26), (262, 25.4, 70), (204, 23.4, 60), (171, 24.6, 2)], -34, 34, r=9.5, half=swell([171, 200, 262, 318, 342], [27.6, 29.6, 30.2, 27, 23.4], 30))
holes = [s_cyl((s * XC(150), 150, BZ), (s * XC(360), 360, BZ), 13.55, .3, 11.4) for s in (-1, 1)]
mold(g, B, s_sub(wo, *holes, s_box((-14, 150, 57), (14, 360, 90), .5), k=.8), (-33, 170, 21), (33, 343, 62), WO, vox=1.05, tris=3300, tag="foreend", uv=1.15)
ir = prism(fillet([(159.6, 48.4), (172, 48.4), (172, 24.6), (161.6, 24.6), *arcs(16.0, -44.5, 52, 14)]), -26.6, 26.6); g.add(B, ir, CO, bevel=.7, tag="iron", uv=1.0)
lt = prism(stadium(-0, 226, 0, 268, 8.4, 9), 22.6, 25.6, "Z"); cut(lt, prism(stadium(0, 232, 0, 260, 5.0, 7), 20, 24.0, "Z")); g.add(B, lt, CO, bevel=.4, tag="latch", uv=1.2); g.add(B, prism(fillet([(230, 24.6, 1), (262, 24.6, 1), (264, 21.4, 2), (244, 21.8, 14), (231, 22.8, 2)]), -4.1, 4.1), SD, bevel=.6, seg=2, tag="latch", uv=1.2)
for y in (221.4, 272.6): g.add(B, bolt((0, y, 22.7), (0, 0, -1), 4.2, .5, "slot", 14), "steel", tag="latch", share="ltscr")

# foot for a laser under the barrels, a loop for a sling in front of it
g.rail(B, 352, 402, (0, 0, 52.4), (0, 0, -1), SD, uv=.9); g.add(B, prism(rrect(0, 377, 20, 56, 3), 50.0, 54.5, "Z"), SD, bevel=.5, tag="foot", uv=.7)
g.add(B, prism(rrect(0, 438, 9, 14, 3), 47.6, 54, "Z"), SD, bevel=.8, tag="swivel"); g.add(B, sweep(spline([(-3, 438, 45.6), (-10, 438, 44), (-11.4, 438, 35), (-8, 438, 31), (0, 438, 30.4), (8, 438, 31), (11.4, 438, 35), (10, 438, 44), (3, 438, 45.6)], 4), 1.5, 8), "steel", tag="swivel", hard=64); g.add(B, cyl((-5, 438, 45.6), 2.6, 10, "X", 12, .5), "steel", tag="swivel")

# ------------------------------------------------------------------ action: bar with the knuckle, two ball fences, top strap, breech face with firing pins
ab = prism(fillet([(BY, 48.6), (HY + 9.0, 48.6), *arcs(15.5, 52, -90, 22), (128, 19.2, 40), (100, 18.4, 60), (56, 19.6, 1), (56, 66), (BY, 66)]), -27.6, 27.6); cut(ab, box2((-6.0, 109, 20.8), (6.0, 172, 80)))
g.add("body", ab, CO, bevel=1.5, seg=2, tag="action", uv=1.25)
for s in (-1, 1):
    g.add("body", place(lathe([(0, 0), (0, 5.6), (.35, 5.6), (.35, 2.2), (.1, 1.9), (.1, 0)], axis="Z", seg=20), (s * XB, BY, BZ), (0, 1, 0)), SB, tag="bush", share="bush", uv=1.3); g.add("body", place(lathe([(0, 0), (0, 1.3), (.9, .9), (1.1, 0)], axis="Z", seg=10), (s * XB, BY + .1, BZ), (0, 1, 0)), "steel", tag="bush", share="pin")
    g.add("body", place(lathe([(-.6, 0), (-.6, 6.6), (.5, 6.6), (1.0, 5.9), (1.0, 0)], axis="Z", seg=26), (s * 27.6, HY, HZ), (s, 0, 0)), CO, tag="pinhead", share="hingepin", uv=1.3); g.add("body", bolt((s * 28.5, HY, HZ), (s, 0, 0), 7.4, .5, "slot", 18), "steel", tag="pinhead", share="hingescrew")
g.add("body", cyl((-7, HY, HZ), 6.0, 14, "X", 20), SB, tag="hingepin", uv=.7)
sh_ = s_ext([(57.6, 60, .5), (57.6, 71.4, 1), (68, 70.4, 20), (84, 65.6, 26), (103.8, 63.0, 1), (103.8, 58, .5)], -27.5, 27.5, r=4.2)
bl = [s_ell((s * XB, 101.0, BZ), (14.35, 21.5, 14.1)) for s in (-1, 1)]; ridge = s_ext([(57.6, 60, .5), (57.6, 73.2, 1), (84, 74.6, 20), (103.8, 74.8, 1), (103.8, 60, .5)], -9.0, 9.0, r=3.0)
mold(g, "body", s_and(s_add(s_add(sh_, *bl, k=7), ridge, k=6), s_box((-40, 57.6, 61.0), (40, 103.9, 90), .25), k=.5), (-28, 57, 60), (28, 104, 77), CO, vox=.8, tris=2600, tag="shoulder", uv=1.3)
g.add("body", prism(sym([(0, 56), (27.4, 56), (27.4, 66, 3), (15, 74.4, 5), (7, 75.6, 2), (0, 75.6)]), BY - 4.4, BY, "Y"), CO, bevel=.8, tag="fence", uv=1.0)
ts = prism(fillet([(BY, 52), (BY, 75.9, .6), (80, 76.2, 8), (61, 73.4, 24), (40, 64.4, 30), (14, 51.2, 40), (-9, 43.2), (-9.4, 40.4), (14, 46.6), (40, 58), (56, 62)]), -7.4, 7.4); g.add("body", ts, CO, bevel=1.0, seg=2, tag="tang", uv=1.25)
sf = prism(fillet([(6, 46.5), (21, 53.8), (19.6, 58.4, 1.5), (15.4, 56.2, 1), (12, 53, 2), (7.6, 52.2, 1.5)]), -4.0, 4.0); g.add("body", sf, "steel", bevel=.6, tag="safety", uv=1.3)
for y, z, a in ((30.5, 60.0, 26), (-4, 44.9, 20)): g.add("body", bolt((0, y, z), (0, -math.sin(math.radians(a)), math.cos(math.radians(a))), 5.6, .5, "slot", 16), "steel", tag="tangscrew", share="tscr")

# side plates let into flat wooden panels behind the action
def side(o, s): rot(o, s * -8.0, "Z", (s * 27.0, 58, 0)); return o
PLATE = [(57, 25.6, 1.5), (57, 65.4, 1.5), (39, 60.4, 14), (18, 46.4, 16), (2, 33.6, 7), (13, 25.6, 9), (34, 22.8, 14)]
for s in (-1, 1):
    g.add("body", side(prism(fillet(PLATE), *((25.6, 27.7) if s > 0 else (-27.7, -25.6))), s), CO, bevel=.45, seg=2, tag="plate", uv=1.3)
    for y, z in ((49, 56), (12, 33.4), (47, 30.6)): b = bolt((s * 27.6, y, z), (s, 0, 0), 5.0, .5, "slot", 16); g.add("body", side(b, s), "steel", tag="platescrew", share=f"pscr{s}", uv=1.2)

# ------------------------------------------------------------------ stock: old walnut with a rounded pistol grip, worn checkering, steel cap, red rubber pad
hw = swell([-296, -200, -120, -70, -30, 8, 34, 60], [22.6, 21.4, 19.4, 18.2, 17.6, 19.4, 23.6, 27.6], 34)
main = s_ext([(57.4, 71.4, 2), (40, 63.6, 24), (14, 50.5, 40), (-9, 42.5, 30), (-34, 37.2, 24), (-54, 37.6, 14), (-74, 42.6, 16), (-120, 43.4, 80), (-296, 33.4, 2), (-296, -86, 4), (-276, -82, 30), (-200, -58, 90), (-110, -29.5, 60), (-66, -16, 20), (-30, -14, 20), (10, 6, 20), (28, 16, 12), (57.4, 18.4, 2)], -34, 34, r=12.5, half=hw)
head = s_ext([(57.4, 71.8, 2), (40, 64.0, 24), (18, 53, 30), (4, 40, 20), (10, 22, 14), (30, 18.6, 12), (57.4, 18.2, 2)], -34, 34, r=5.0, half=swell([-20, 4, 34, 60], [15.0, 19.6, 24.0, 27.6], 20))
ga, gb_ = (0, 30, 35.5), (0, -36.5, -43.5)
gr = s_grip(ga, gb_, [(0, 21, 20, 16.4), (.2, 20, 20, 16.4), (.42, 19.6, 21, 16.8), (.62, 20.6, 22, 17.4), (.8, 21, 22.6, 17.2), (.92, 20.4, 22, 16.4), (1, 19.4, 20.6, 15.4)], 2.2, 5.0, soft=11)
def panel(p): q = p.copy(); q[:, 0] = np.abs(q[:, 0]); return PAN(q)
PAN = s_rot(s_ext([(60, 20, 1), (60, 71, 2), (38, 65, 14), (14, 50.6, 16), (-6, 33.4, 9), (11, 20.4, 10), (34, 17.6, 14)], -27.35, 27.35, r=1.6), -8.0, "Z", (27.0, 58, 0))
wood = s_add(s_add(main, gr, k=9), head, k=8); wood = s_add(wood, panel, k=2.5)
wood = s_and(s_sub(wood, s_box((-6.6, -20, 51.4), (6.6, -19, 52), .2)), s_box((-40, -296, -120), (40, 57.3, 120), .3))
beds = [prism(fillet([(62, 90), (62, 60), (40, 60), (14, 47.5), (-9.7, 41), (-9.7, 90)]), -7.55, 7.55)] + [side(prism(fillet([(y + (.2 if y < 50 else 6), z + (.2 if z > 40 else -.2), *r) for y, z, *r in PLATE]), *((26.4, 40) if s > 0 else (-40, -26.4))), s) for s in (-1, 1)]      # cut into the wood for the tang and the side plates
mold(g, "body", wood, (-30, -297, -90), (30, 59, 74), WO, vox=1.35, tris=6200, tag="stock", uv=1.15, cuts=beds)
ax = np.array((0, ga[1] - gb_[1], ga[2] - gb_[2])); ax /= np.linalg.norm(ax); cp = np.array(gb_) - ax * .3
cap = place(lathe([(-2, 0), (-2, 14.6), (.5, 14.6), (1.9, 13.4), (2.6, 11), (2.6, 0)], axis="Z", seg=36), tuple(cp), tuple(-ax), (1, 0, 0))
for v in cap.data.vertices:                                              # an oval cap, as the grip is deeper than wide
    q = np.array(v.co) - cp; f = np.array((0, -ax[2], ax[1])); v.co = Vector(tuple(cp + q + f * (q @ f) * .34 - f * .8))
g.add("body", cap, CO, tag="gripcap", uv=1.2); g.add("body", bolt(tuple(cp - ax * 2.5 - np.array((0, -ax[2], ax[1])) * .8), tuple(-ax), 5.0, .5, "slot", 16), "steel", tag="gripcap")
for y0, y1, m, k in ((-298.5, -295.6, "polymer", .2),): g.add("body", prism(fillet([(-22.4, -30, 24), (-22.4, 14, 22), (-9, 33.6, 9), (9, 33.6, 9), (22.4, 14, 22), (22.4, -30, 24), (13, -84.6, 13), (-13, -84.6, 13)][::-1]), y0, y1, "Y"), m, bevel=k, tag="spacer", uv=.8)
pd = s_and(s_ext([(-297, 40), (-311, 40), (-317.5, 24, 14), (-315.4, -24, 60), (-318, -74, 14), (-311, -92), (-297, -92)], -40, 40, r=1.0), s_grow(s_ext([(-22.4, -30, 24), (-22.4, 14, 22), (-9, 33.6, 9), (9, 33.6, 9), (22.4, 14, 22), (22.4, -30, 24), (13, -84.6, 13), (-13, -84.6, 13)], -330, -280, "Y", r=.5), -.2), k=5)
mold(g, "body", pd, (-24, -320, -86), (24, -296, 35), "rubber_red", vox=1.2, tris=1500, tag="pad", uv=.9, cuts=[box((0, -307, -62 + 13.4 * k), (60, 6.2, 5.6)) for k in range(7)])
for s in (1,): g.add("body", prism(stadium(-190, -14, -190, -14, 9), 20.2, 23.2), "brass", bevel=.5, tag="oval", uv=1.4)
g.add("body", cyl((0, -232, -73.5), 4.4, 6.5, "Z", 16, .5), "steel", tag="stud"); g.add("body", sweep(spline([(-3, -232, -75), (-9.4, -232, -77), (-10.6, -232, -85), (-7.4, -232, -89), (0, -232, -89.6), (7.4, -232, -89), (10.6, -232, -85), (9.4, -232, -77), (3, -232, -75)], 4), 1.5, 8), "steel", tag="swivel", hard=64)

# trigger plate, two triggers, guard bow with a long tail down the grip
g.add("body", prism(fillet([(20, 13.8, 1), (30, 17.2, 4), (58, 17.4), (58, 20.6), (20, 20.6)]), -8.2, 8.2), CO, bevel=.6, tag="triggerplate", uv=1.0)
def blade(y): return prism(fillet([(y + 2, 23), (y + 9.6, 23), (y + 9.0, 14, 8), (y + 4.6, 5.5, 12), (y + 4.4, -4.6, 9), (y + 7.0, -8.6, 1.6), (y + 4.0, -9.6, 1.4), (y + .4, -3.4, 9), (y + .4, 6, 14), (y + 3.4, 15, 9)]), -3.5, 3.5)
g.add("trigger", blade(48.0), SB, bevel=1.1, seg=2, tag="trigger", uv=1.2); g.add("body", blade(27.0), SB, bevel=1.1, seg=2, tag="trigger2", uv=1.2)
gp = spline([(0, 88, 17.2), (0, 83, 13.4), (0, 81.4, 6), (0, 78.4, -4.4), (0, 69, -13.4), (0, 55, -17.8), (0, 40, -17.6), (0, 27, -13.2), (0, 17.6, -9.8), (0, 9.4, -17.6), (0, -.6, -29.4), (0, -9.6, -40.2), (0, -14.4, -46.0)], 3.4)
gb = drag(gp, [(-4.8, -1.0), (-3.6, -1.5), (3.6, -1.5), (4.8, -1.0), (4.8, .8), (3.4, 1.5), (-3.4, 1.5), (-4.8, .8)], up=(0, 1, 0)); g.add("body", gb, BL, tag="guard", uv=1.1, hard=52)
g.add("body", prism(stadium(0, 84, 0, 97, 5.6, 7), 16.4, 19.4, "Z"), BL, bevel=.6, tag="guard"); g.add("body", bolt((0, 95.6, 16.6), (0, 0, -1), 5.0, .5, "slot", 16), "steel", tag="guard")

# ------------------------------------------------------------------ top lever: a curved bar with a checkered thumbpiece, pushed to the right
lv = prism(fillet([(97, 76.2, .5), (97, 79.4, 1), (84, 80.2, 8), (66, 78.2, 24), (48, 72.4, 30), (33, 65.6, 12), (24.6, 62.6, 1), (24.2, 60.4, 1), (34, 62.4, 12), (50, 69.4, 30), (66, 75.0, 24), (82, 76.2)]), -20, 20)
lv = common(lv, prism(sym([(0, 24), (5.2, 24.4, 4), (8.8, 32, 7), (7.6, 42, 8), (4.0, 50, 12), (4.4, 68, 14), (8.4, 80, 8), (8.0, 93, 5), (0, 97, 6)]), 50, 90, "Z")); g.add("lever", lv, CO, bevel=.7, seg=2, tag="lever", uv=1.4)
g.add("lever", bolt((0, 86, 80.1), (0, 0, 1), 6.4, .5, "slot", 18), "steel", tag="lever"); g.add("lever", cyl((0, 86, 70), 5.0, 8, "Z", 14), SD, tag="spindle", uv=.5)

# ------------------------------------------------------------------ shells: base first, as they sit in the chambers
def shell(part, at, share="", ax="Y"):
    if ax == "Y": P = lambda o: move(o, at)
    else: P = lambda o: move(rot(o, 90, "X"), at)
    g.add(part, P(lathe([(1.2, 0), (1.2, 2.9), (.5, 3.3), (0, 3.4), (0, 10.6), (.5, 11.15), (1.5, 11.15), (2.0, 10.4), (15.6, 10.4), (16.6, 10.1), (16.6, 0)], seg=26)), "brass", tag="brass", share="brass" + share, uv=1.1)
    h = lathe([(15.4, 0), (15.4, 10.2), (59, 10.2), (63.2, 9.9), (65.2, 8.6), (64.6, 7.2), (62.6, 3.0), (62.0, 0)], seg=26); cut(h, *[rot(box((0, 65.6, 0), (15.5, 3.4, .8)), 60 * k, "Y") for k in range(3)]); g.add(part, P(h), "hull", tag="hull", share="hull" + share, uv=1.1)
shell("shell_a", (-XB, BY + .5, BZ)); shell("shell_b", (XB, BY + .5, BZ))

# ------------------------------------------------------------------ leather cuff on the butt with four spare shells
Y0, Y1 = -254.0, -142.0; SX = 21.4 + 11.6; CZ = lambda y: -8 + (y + 142) * .13
cuff = s_sub(s_and(s_grow(main, 2.0), s_box((-60, Y0, -140), (60, Y1, 90), .8), k=.8), s_grow(main, -.8))
mold(g, "body", cuff, (-26, Y0 - 1, -80), (26, Y1 + 1, 47), "harness", vox=1.3, tris=2300, tag="cuff", uv=.95)
for k in range(4):
    y = -160 - 26.0 * k; x = float(hw(np.array([[0, y, 0]]))[0]) + 2.0; z = CZ(y); c = (x + 10.2, y, z)
    loop = tube((c[0], c[1], z - 13), 12.0, 10.35, 25, "Z", 26); cut(loop, box2((-30, -300, -100), (x - .6, 0, 100))); g.add("body", loop, "harness", bevel=.4, tag="loop", uv=.9, share="loop")
    shell("body", (c[0], c[1], z - 31), ax="Z")
for k in range(3): g.add("body", box((float(hw(np.array([[0, -173 - 26.0 * k, 0]]))[0]) + 2.6, -173 - 26.0 * k, CZ(-173 - 26 * k) - .5), (1.6, 4.4, 25)), "harness", bevel=.4, tag="loop", uv=.9)
for k in range(5):                                                       # laced together under the belly
    y = -160 - 20 * k; zb = float(np.interp(y, [-296, -200, -110], [-86, -58, -29.5])) - 2.2
    g.add("body", sweep([(-8, y, zb + 1.4), (-3, y - 3, zb - .5), (3, y - 7, zb - .5), (8, y - 10, zb + 1.4)], 1.3, 6), "webbing", tag="lace", hard=70)

# ------------------------------------------------------------------ sockets
for on in ("body", B):
    g.socket("muzzle", (0, MY, BZ), on=on); g.socket("muzzle_a", (-XM, MY, BZ), on=on); g.socket("muzzle_b", (XM, MY, BZ), on=on); g.socket("laser", (0, 377, 43.0), up=(0, 0, -1), on=on)
g.socket("shell_a", (-XB, BY + .4, BZ), on=B); g.socket("shell_b", (XB, BY + .4, BZ), on=B); g.socket("grip_l", (0, 256, 25.6), on=B)
g.socket("grip_l", (0, 256, 25.6)); g.socket("grip_r", (0, 0, 0)); g.socket("eject", (0, BY, 76), fwd=(0, -1, .8)); g.socket("sight", (0, 130, 76)); g.socket("iron_eye", (0, -150, SIGHT)); g.socket("under", (0, 256, 23.4), up=(0, 0, -1)); g.socket("mag", (0, BY, BZ)); g.socket("stock", (0, -317, -22))

# ------------------------------------------------------------------ marks: engraving, gold wire, checkering, forty years of use
for s, sd in ((-1, "L"), (1, "R")):
    OIL = (.0175, .0160, .0140); g.emboss("hunt", (s * 27.6, 81.0, 42.6), sd, 41.0, 41.0, .20, OIL, only="action"); g.emboss("scrolls", (s * 27.6, 119.4, 34.0), sd, 31.4, 24.0, .20, OIL, only="action"); g.emboss("plate_l" if s < 0 else "plate_r", (s * 24.6, 30, 44), sd, 58, 44, .20, OIL, only="plate", reach=7)
    n = (s * .62, 0, .785); g.marks.append(dict(kind="inlay", s="BUY ONE" if s < 0 else "GET ONE", at=(s * 22.0, 143, BZ + 10.4), side=(n, (0, s * 1.0, 0)), size=6.4, reach=6, only="barrel"))
    g.stipple([(26.5, 8.5), (6, -13), (-19.5, -42.5), (-39, -28), (-24, -6), (-15, 9), (3, 26.5), (12, 17)], sd, "diamond", 1.75, .30, only="stock", border=1.5); g.stipple([(190, 50), (185, 41), (194, 31), (300, 36), (322, 45), (306, 51.5)], sd, "diamond", 1.75, .30, only="foreend", border=1.5)
g.text("VALUE CENTER SPORTING GOODS", (-25.6, 234, 57), "L", 3.0, .16, only="barrel", reach=5); g.text("12 GA  2 3/4 IN", (25.6, 234, 57), "R", 3.0, .16, only="barrel", reach=5); g.text("SER. VC-0002-1127", (0, 38, 13.8), "B", 2.3, .14, only="triggerplate", reach=4)
g.stipple([(-4.4, 214), (4.4, 214), (4.4, 440), (-4.4, 440)], "T", "lines", 1.7, .16, only="rib", border=.6); g.stipple([(-7.4, 26.2), (7.4, 26.2), (7.8, 38), (6.4, 46), (-6.4, 46), (-7.8, 38)], "T", "diamond", 1.5, .26, only="lever", border=1.0)
g.groove([(-6.0, 54), (-6.0, -7.2), (6.0, -7.2), (6.0, 54)], "T", .46, .16, reach=30, only="tang", at=(0, 20, 54)); g.groove([(-4.9, 54), (-4.9, -6.0), (4.9, -6.0), (4.9, 54)], "T", .28, .10, reach=30, only="tang", at=(0, 20, 54)); g.marks.append(dict(kind="inlay", s="2 FOR 1", at=(23.2, -190, -14), side="R", size=4.6, reach=3, only="oval")); g.label("two_for_one", (-17.5, -97, 11), "L", 27, 23.4, rot=7, reach=9, wear=.50, only="stock")
for y in (Y1 - 5.2, Y0 + 5.2): g.marks.append(dict(kind="stitch", y=y, only="cuff"))
g.wear((0, 0, 34), 58, .8, "rub"); g.wear((0, 252, 34), 84, .75, "rub"); g.wear((0, 32, 66), 20, .9, "rub"); g.wear((0, 81, 52), 52, .45, "rub"); g.wear((-26, 118, 44), 30, .35, "rub"); g.wear((0, -190, 42), 78, .5, "rub"); g.wear((0, 330, 66), 60, .35, "rub"); g.wear((0, -292, -20), 60, .45, "rub")
g.wear((0, 494, BZ), 46, .9, "soot"); g.wear((0, 105, BZ), 20, .55, "soot"); g.wear((0, 0, 0), 56, .6, "smudge"); g.wear((-24, 150, 70), 60, .45, "smudge"); g.wear((0, 250, 30), 60, .5, "smudge"); g.wear((0, -300, -40), 50, .6, "dirt"); g.wear((0, 55, 0), 30, .4, "dirt")
g.extra.update(mid=(0, 100, 50), icon_pose=dict(barrels=(20, "shell_a", "shell_b")), hold=dict(pos=(.095, .235, -.150), yaw=2.2, pitch=2.2, roll=-1.5))
done(g, ((0, -150, SIGHT), (-95, -235, 150)))
