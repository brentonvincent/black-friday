"""Clearance - the bazooka. Somebody in the back of the Auto Center took a length of exhaust pipe in store green, cut the front end open with the grinder,
bent the eight petals out and welded a ring to them. The heat guard is the side of a shopping cart, the front grip its push bar, the shoulder rest a crutch
pad, the igniter a spark plug, the sight a price tag cut out of steel plate. One big rocket, loaded from the front. Also builds eq_rocket, the same rocket in flight."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

ZT, RO, RI = 122.0, 47.5, 44.0                                          # axis of the tube, outer and inner radius
EX, EY, EZ = -115.0, -230.0, 205.0                                      # the eye: left of the tube and above it
g = Gun("wpn_bazooka")
g.part("rocket", (0, 200, ZT)); g.part("trigger", (0, 43, 36)); g.part("fly", (0, 219, ZT), name="eq_rocket", socket=False)
C0 = (0, 0, ZT); R = lambda ob, k: rot(ob, k, "Y", C0); PT = lambda a, r, y: (r * math.sin(math.radians(a)), y, ZT + r * math.cos(math.radians(a)))      # a = angle around the tube, 0 = top, 90 = right, -90 = left (player's side)
OUT = lambda a: np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
SD, ST, SB, CUT, ZP = "steel_dark", "steel", "steel_bright", "cutsteel", "zinc_plate"
WELDMARK = lambda **k: g.marks.append(dict(dict(kind="weld", at=C0, axis=(0, 1, 0)), **k))

# ------------------------------------------------------------------ pipe (three pieces: the one in front of the eye gets the sharpest paint), petals, ring, vent
for y0, y1, n, u in ((-575, -137, 44, .62), (-137, 150, 60, 1.30), (150, 333, 44, .62)): g.add("body", lathe([(y0, RI), (y0, RO), (y1, RO), (y1, RI)], C0, seg=n, closed=True), "enamel", tag="pipe", uv=u)
fl = lathe([(330, RI + .2), (330, RO - .3), (340, 48.4), (356, 51.2), (374, 56.0), (398, 63.6), (400, 63.0), (400.5, 60.4), (376, 52.8), (358, 47.9), (342, 45.0)], C0, seg=48, closed=True)
for k in range(8): cut(fl, R(prism(fillet([(-3.2, 341, 3), (3.2, 341, 3), (8.6, 410), (-8.6, 410)]), ZT + 30, ZT + 90, "Z"), 45 * k + 22.5))
g.add("body", fl, CUT, bevel=.5, tag="petals", uv=1.0)
g.add("body", lathe([(4.2 * math.sin(t), 65.0 + 4.2 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], (0, 399, ZT), seg=48, closed=True), "weldsteel", tag="rim", uv=1.0)
WELDMARK(at=(0, 395.4, ZT), r=63.0, w=3.0, only=["rim", "petals"], heat=13, pitch=2.9); WELDMARK(at=(0, 332, ZT), r=RO + .3, w=2.2, only=["petals", "pipe"], heat=9)
g.add("body", lathe([(-548, RO - .4), (-548, 49.0), (-572, 49.4), (-580, 50.6), (-598, 52.6), (-620, 57.4), (-640, 64.0), (-647, 67.4), (-650.5, 67.0), (-650, 64.2), (-640, 60.8), (-620, 54.4), (-598, 49.6), (-580, 46.4), (-574, 45.6)], C0, seg=44, closed=True), "chrome", tag="vent", uv=.75)
g.marks.append(dict(kind="heat", at=C0, axis=(0, 1, 0), t=(-588, -652), only="vent", amount=.95))


def hose(y, a, part="body", w=9.0, r=RO):
    """Worm drive hose clamp: slotted band, housing and screw at angle a."""
    g.add(part, tube((0, y - w / 2, ZT), r + 1.5, r - .2, w, "Y", 44, .25), ZP, tag="hose", share=f"hose{r}{w}"); g.marks.append(dict(kind="slots", at=(0, y, ZT), axis=(0, 1, 0), r=r + 1.5, w=w / 2 - 1.6, only="hose"))
    h = prism(fillet([(-8, ZT + r + 1), (8, ZT + r + 1), (7.4, ZT + r + 8.6, 2.6), (-7.4, ZT + r + 8.6, 2.6)]), y - w / 2 - .8, y + w / 2 + .8, "Y"); g.add(part, R(h, a), ZP, bevel=.5, tag="worm", share=f"worm{w}"); s = cyl((-11, y, ZT + r + 5.0), 3.1, 24, "X", 12, .4); g.add(part, R(s, a), SB, tag="worm", share="wormscrew")
    d = OUT(a); t = np.array((d[2], 0, -d[0])); g.add(part, bolt(tuple(np.array(C0) + d * (r + 5.0) + t * 12.6 + (0, y, 0)), tuple(t), 6.6, 4, kind="slot"), SB, tag="worm", share="wormhead")


hose(-556, -128)

# ------------------------------------------------------------------ two muffler clamps that hold the trigger housing
def clamp(y):
    p = [(-RO - 4.6, y, 46)] + [PT(a, RO + 4.6, y) for a in np.linspace(-90, 90, 21)] + [(RO + 4.6, y, 46)]; g.add("body", sweep(p, 4.0, 10), ZP, tag="ubolt", share="ubolt")
    s = prism(fillet([(y - 13, 65.5), (y + 13, 65.5), (y + 13, 84.0), (y - 13, 84.0)]), -62, 62); cut(s, cyl((0, y - 30, ZT), RO + .1, 60, "Y", 48)); g.add("body", s, ZP, bevel=.8, tag="saddle", share="saddle")
    for x in (-RO - 4.6, RO + 4.6): g.add("body", hexbar((x, y, 56.4), 13, 7.2, "Z"), SB, bevel=.6, tag="nut", share="nut"); g.add("body", cyl((x, y, 63.6), 9.0, 1.8, "Z", 20, .3), SB, tag="nut", share="washer")
for y in (-44, 98): clamp(y)

# ------------------------------------------------------------------ trigger housing, switch, trigger, guard, grip
rc = prism(fillet([(-66, 40, 3), (28, 37, 2), (62, 37, 2), (120, 40, 3), (120, 66), (-66, 66)]), -16.5, 16.5); cut(rc, box((0, 44, 40), (9.4, 26, 40)), *[cyl((x, y, 53), 5.4, 4, "X", 18) for y in (-52, 104) for x in (-18.6, 14.6)]); g.add("body", rc, SD, bevel=1.0, seg=2, tag="housing", uv=1.1)
for s in (-1, 1):
    for y in (-52, 104): g.add("body", bolt((s * 14.8, y, 53), (s, 0, 0), 5.6, 3.0), SB, share="hb", tag="bolt")
    g.add("body", bolt((s * 16.5, 45, 33.0 + 9), (s, 0, 0), 4.6, 1.0, kind="pin"), SB, share="tp", tag="bolt")
g.add("body", box((-17.4, 18, 53.5), (2.6, 31, 17)), "plastic_black", bevel=.8, tag="switch", uv=1.2); rk = prism(fillet([(5.6, 47.5, 1), (30.4, 47.5, 1), (30.4, 59.5, 1), (5.6, 59.5, 1)]), -21.2, -17); rot(rk, 7, "Z", (-18, 18, 53)); g.add("body", rk, "plastic_red", bevel=.7, tag="rocker", uv=1.4)
gd = prism(fillet([(14, 38), (20, 14, 9), (30, 4, 9), (58, 4, 10), (74, 20, 12), (80, 38), (75.5, 38), (70, 21.5, 9), (57, 8, 7), (32, 8, 6), (24.5, 16, 7), (18.5, 38)]), -8, 8); g.add("body", gd, SD, bevel=.8, tag="guard", uv=1.1)
tr = prism(fillet([(38, 42), (48, 42), (49, 30, 6), (45.5, 20, 9), (48.5, 9.5, 2), (45, 7.4, 1.5), (39, 16, 7), (37.6, 30, 6)]), -4.2, 4.2); g.add("trigger", tr, SB, bevel=1.0, seg=2, tag="trigger")
gr = s_grip((0, 16, 46), (0, -21, -58), [(0, 26, 27, 15), (.14, 23, 26, 15.4), (.36, 25.5, 26, 16.4), (.6, 24.5, 26, 16.4), (.85, 24.5, 26, 15.8), (1, 28, 28.5, 17.0)], 2.4, 4); w0 = np.array((0, -37, -104.0)); w0 /= np.linalg.norm(w0)
def ribbed(p): t = (p - np.array((0, 16, 46))) @ w0; return gr(p) + .75 * np.clip((np.abs((t / 6.4) % 1 - .5) * 2 - .55) / .3, 0, 1) * np.clip((t - 22) / 4, 0, 1) * np.clip((100 - t) / 4, 0, 1)
mold(g, "body", s_sub(ribbed, s_box((-40, -60, 41), (40, 80, 80), .3), k=.5), (-19, -56, -66), (19, 48, 44), "rubber", vox=1.15, tris=2400, tag="grip", uv=1.1)
g.add("body", bolt((0, -23.4, -60.4), tuple(w0), 9, 2.4, kind="slot"), SB, tag="bolt")

# ------------------------------------------------------------------ shoulder rest: crutch pad on a steel strap
q = spline([(0, a, b) for a, b in [(-206, 66), (-212, 50), (-232, 43), (-262, 47.5), (-300, 50), (-338, 47.5), (-368, 43), (-388, 50), (-394, 66)]], 7); g.add("body", drag(q, [(-17, -2.2), (17, -2.2), (17, 2.2), (-17, 2.2)], up=(0, 0, 1)), ST, bevel=.5, tag="strap")
pad = s_ext([(-222, 41, 6), (-262, 46, 60), (-300, 48.5, 60), (-338, 46, 60), (-378, 41, 6), (-384, 26, 10), (-372, 11, 10), (-338, 18, 60), (-300, 21, 60), (-262, 18, 60), (-228, 11, 10), (-216, 26, 10)], -33, 33, r=9)
ribs_ = lambda p: pad(p) + 1.5 * np.clip((np.abs(((p[:, 1] / 9.0) % 1) - .5) * 2 - .62) / .2, 0, 1) * np.clip((40 - p[:, 2]) / 5, 0, 1)
mold(g, "body", ribs_, (-36, -388, 6), (36, -212, 52), "rubber_pad", vox=1.6, tris=2000, tag="pad", uv=.8)
for y, a in ((-206, -72), (-394, -72)): g.add("body", box((0, y, ZT - RO - 4), (22, 24, 12)), ST, bevel=1.2, tag="foot", share="foot"); hose(y - 6, a); hose(y + 6, a + 11)

# ------------------------------------------------------------------ foam pipe insulation where the cheek lies
ins = lathe([(-186, RO - .3), (-186, RO + 12.5), (-183, RO + 15), (-91, RO + 15), (-88, RO + 12.5), (-88, RO - .3)], C0, seg=48, closed=True); cut(ins, R(box((0, -137, ZT + 60), (5, 200, 60)), 142)); g.add("body", ins, "foam_grip", bevel=.8, tag="insulation", uv=.85)
for y in (-166, -108):
    g.add("body", tube((0, y - 2.6, ZT), RO + 16.2, RO + 14.6, 5.2, "Y", 40), "tie", tag="tie", share="tie"); g.add("body", place(box((0, 0, 3), (8, 6.4, 6)), PT(-118, RO + 15.4, y), OUT(-118)), "tie", bevel=.8, tag="tie", share="tiehead"); g.add("body", place(box((0, 0, 9), (1.5, 4.8, 8)), PT(-118, RO + 15.4, y), OUT(-118)), "tie", tag="tie", share="tieend")

# ------------------------------------------------------------------ heat guard from the side of a shopping cart, push bar as front grip
GR = RO + 11.5
for a in range(-100, 101, 20): g.add("body", cyl(PT(a, GR, 132), 2.1, 178, "Y", 8), "chrome", tag="wire", share="wl", uv=.7)
for i, y in enumerate((136, 170, 204, 238, 272, 306)): g.add("body", sweep([PT(a, GR + 3.6, y) for a in np.linspace(-112, 112, 25)], 2.1, 8), "chrome", tag="wire", share="wr", uv=.7)
for y in (150, 292):
    hose(y, -140, w=11)
    for a in (-100, 100, 0): g.add("body", place(box((0, 0, 0), (9, 13, GR - RO + 1)), PT(a, (GR + RO) / 2, y), OUT(a)), ZP, bevel=.8, tag="stand", share="stand")
YG = 205.0
fb = prism(fillet([(YG - 24, 62, 3), (YG + 24, 62, 3), (YG + 24, 76), (YG - 24, 76)]), -20, 20); cut(fb, cyl((0, YG - 40, ZT), RO + .1, 80, "Y", 48)); g.add("body", fb, ST, bevel=1.0, tag="gripbase")
g.add("body", lathe([(-41, 0), (-41, 14), (-38, 16), (50, 16), (52, 18.5), (59, 18.5), (62, 16), (62, 0)], (0, YG, 0), "Z", 30), "plastic_green", tag="bar", uv=1.1); g.add("body", lathe([(-46, 0), (-46, 12), (-44, 14.4), (-40.6, 14.4), (-40.6, 0)], (0, YG, 0), "Z", 24), "plastic_black", tag="barend")
for s in (-1, 1):
    for y in (YG - 17, YG + 17): g.add("body", bolt((s * 13, y, 62), (0, 0, -1), 7, 4), SB, share="gb", tag="bolt")

# ------------------------------------------------------------------ flip-up sight on a shelf bracket: a price tag cut out of steel plate
YS = 6.0
g.add("body", tube((0, YS - 9, ZT), RO + 2.4, RO - .2, 18, "Y", 48, .4), ZP, tag="band"); g.add("body", R(prism(fillet([(-9, ZT + RO + 1), (9, ZT + RO + 1), (9, ZT + RO + 13, 2), (-9, ZT + RO + 13, 2)]), YS - 8, YS + 8, "Y"), 128), ZP, bevel=.8, tag="band"); d = OUT(128); t = np.array((d[2], 0, -d[0])); [g.add("body", bolt(tuple(np.array(C0) + d * (RO + 7.6) + s * t * 9 + (0, YS, 0)), tuple(s * t), 7, 4), SB, tag="bolt", share="sb") for s in (-1, 1)]
arm = prism(fillet([(-47, 128), (-39, 152), (-86, 180, 6), (EX - 14, 180, 2), (EX - 14, 175, 2), (-88, 175, 6)]), YS - 9, YS + 9, "Y"); cut(arm, prism(stadium(EX + 4, YS, EX + 16, YS, 2.6), 160, 190, "Z")); g.add("body", arm, CUT, bevel=.6, tag="arm", uv=1.2); WELDMARK(at=(0, YS + 9.6, ZT), r=RO + 3.0, w=2.0, only=["arm"], heat=7)
fr = prism(fillet([(EX - 25, 181, 2), (EX + 25, 181, 2), (EX + 25, EZ + 24, 2), (EX + 12, EZ + 36, 2), (EX - 12, EZ + 36, 2), (EX - 25, EZ + 24, 2)]), YS - 1.6, YS + 1.6, "Y")
cut(fr, prism(fillet([(EX - 20, 186, 2), (EX + 20, 186, 2), (EX + 20, EZ + 21, 2), (EX - 20, EZ + 21, 2)]), YS - 9, YS + 9, "Y"), cyl((EX, YS - 9, EZ + 28.6), 3.2, 20, "Y", 18)); g.add("body", fr, SD, bevel=.45, tag="frame", uv=1.5)
g.add("body", prism([(EX - 3.0, 185.6), (EX + 3.0, 185.6), (EX + .8, EZ - 2.6), (EX - .8, EZ - 2.6)], YS - .8, YS + .8, "Y"), SD, tag="post", uv=1.4); g.add("body", cyl((EX, YS - 1.4, EZ - 1.4), 1.4, 2.6, "Y", 14), "paint_white", tag="dot", material="wpn_glow_orange")
for s in (-1, 1): g.add("body", prism([(EX + s * 20.4, EZ - 1.0), (EX + s * 20.4, EZ + 1.0), (EX + s * 11, EZ + .5), (EX + s * 11, EZ - .5)], YS - .8, YS + .8, "Y"), SD, tag="post")
g.add("body", cyl((EX - 26, YS, 181), 3.4, 52, "X", 14, .4), SB, tag="hinge"); g.add("body", knob((EX - 30, YS, 181), 6.2, 5, 10, "X", .7, both=True), "brass", tag="hinge")

# ------------------------------------------------------------------ igniter: a spark plug in a welded boss behind the rocket's nozzle; its cable runs down the left side to the housing.
# It sits on top, because farther left it would stand in the picture right beside the sight.
A0, YP = 10, -66; at, up = PT(A0, RO, YP), OUT(A0); P0 = np.array(at)
g.add("body", place(lathe([(-5, 0), (-5, 13), (3.4, 13), (5.6, 10.6), (6.4, 10.4), (6.4, 0)], axis="Z", seg=24), at, tuple(up)), "weldsteel", tag="boss"); WELDMARK(at=tuple(P0 + up * 1.2), axis=tuple(up), r=13.6, w=2.6, only=["boss", "pipe"], heat=8, pitch=2.5)
g.add("body", place(hexbar((0, 0, 6.4), 15, 8, "Z"), at, tuple(up)), SB, bevel=.7, tag="plug"); g.add("body", place(lathe([(14, 0), (14, 6.0), (16, 6.0), (17, 5.0), (24, 4.6), (27, 0)], axis="Z", seg=18), at, tuple(up)), "porcelain", tag="plug")
E = P0 + up * 31; f = np.array((-.86, .16, -.42)); f /= np.linalg.norm(f); boot = s_add(s_cyl(P0 + up * 19, E + up * 1, 6.6, 2.0), s_cap(E, E + f * 18, 6.2, 5.0), k=4)
def ringed(p): t = (p - E) @ f; return boot(p) - .7 * np.clip((np.abs(((t - 10) / 4.2) % 1 - .5) * 2 - .5) / .25, 0, 1) * np.clip((t - 9) / 1.5, 0, 1)
lo, hi = np.minimum(P0 + up * 19, E + f * 24) - 9, np.maximum(P0 + up * 34, E + f * 24) + 9; mold(g, "body", ringed, tuple(lo), tuple(hi), "silicone_red", vox=1.0, tris=760, tag="boot", uv=1.1)
g.add("body", wire([tuple(E + f * 20), tuple(E + f * 29), PT(-34, 51.6, -58), PT(-66, 51.2, -54), PT(-98, 51.4, -50), (-43, -46, 84), (-25, -39, 65), (-14, -34, 58)], 3.4, 9, 14), "wire_black", tag="cable", uv=.9)

# ------------------------------------------------------------------ price tag on a string, turned a little towards the shooter
TA, TY, TX = 48, 98, -65.0; tg = prism(fillet([(TY - 10, 74), (TY - 6, 81), (TY + 6, 81), (TY + 10, 74), (TY + 10, 25, 1), (TY - 10, 25, 1)]), TX - .35, TX + .35); rot(tg, 5, "Y", (TX, TY, 80)); rot(tg, TA, "Z", (TX, TY, 80)); g.add("body", tg, "card", tag="pricetag", uv=1.7)
g.add("body", sweep(spline([(TX, TY, 78), (TX - .8, TY - 1, 84), (TX + 2, TY - 3, 92), (-57, TY - 5, 96), (-52, TY - 5.6, 97), (-47, TY - 4, 98)], 4), .6, 5), "string", tag="string"); g.add("body", lathe([(.9 * math.sin(t), 5.0 + .9 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 6)[:-1]], (-52.1, TY, 96.5), "Z", 14, closed=True), "string", tag="string")

# ------------------------------------------------------------------ the rocket: fins folded round the tail in the tube, open in flight
def rocket(part, fly):
    A = lambda ob, mat, tag, sh, **k: g.add(part, ob, mat, tag=tag, share="rk_" + sh, **k); at = C0
    A(lathe([(512, 0), (512, 4.6), (510.6, 6.0), (503, 6.0), (503, 9.6), (501, 11.0), (497.4, 11.0), (497.4, 13.6), (493.6, 13.6), (493.6, 0)], at, seg=24), "brass", "fuse", "fuse")
    A(lathe([(495, 0), (495, 15), (491, 25), (483, 36), (471.5, 46), (458, 52.8), (444, 56.5), (430, 57.5), (425, 57.5), (425, 0)], at, seg=48), "paint_orange", "head", "dome", uv=1.05)
    A(lathe([(426.5, 0), (426.5, 58.2), (424.6, 59.0), (422.4, 58.2), (422.4, 0)], at, seg=48), ZP, "seam", "seam"); A(lathe([(424, 0), (424, 57.5), (412, 57.5), (400, 55.6), (382, 50), (362, 43), (346, 38.6), (334, 37), (334, 0)], at, seg=44), "paint_black", "head", "cone", uv=.8)
    A(lathe([(336, 0), (336, 37), (-62, 37), (-62, 0)], at, seg=36), "galv", "motor", "motor", uv=.8)
    for k in range(4):                                               # curved blades: a jacket round the tail, hinged along one edge
        a = [math.radians(t) for t in np.linspace(4, 82, 9)]; p = [(41.2 * math.sin(t), ZT + 41.2 * math.cos(t)) for t in a] + [(39.6 * math.sin(t), ZT + 39.6 * math.cos(t)) for t in reversed(a)]
        b = prism(p, -58, 76, "Y"); fly and rot(b, -104, "Y", (39.8 * math.sin(a[0]), 0, ZT + 39.8 * math.cos(a[0]))); R(b, 90 * k + 20); A(b, CUT, "fin", f"fin{k}", uv=.9)
        h = cyl((40.0 * math.sin(math.radians(1)), -60, ZT + 40.0 * math.cos(math.radians(1))), 1.9, 140, "Y", 8); A(R(h, 90 * k + 20), ST, "hinge", "finrod")
    if fly: g.add(part, lathe([(-40, 0), (-40, 36.4), (-44, 38.4), (-66, 38.4), (-72, 34), (-70, 31.4), (-58, 25), (-52, 21), (-52, 0)], at, seg=32), "steel_worn", tag="nozzle")
    else: A(lathe([(-60, 0), (-60, 38), (-66, 41.6), (-104, 41.6), (-110, 38), (-110, 0)], at, seg=32), "plastic_red", "cap", "cap")
rocket("rocket", False); rocket("fly", True)
g.marks.append(dict(kind="sleeve", image="must_go", at=(0, 441.5, ZT), axis=(0, 1, 0), up0=(0, 0, 1), h=19, r=56.7, only="head", wear=.22, rough=.42, reach=3.2, thick=.01)); g.marks.append(dict(kind="sleeve", image="one_time", at=(0, 206, ZT), axis=(0, 1, 0), up0=(0, 0, 1), h=232, r=37.0, only="motor", wear=.10, rough=.62, reach=1.0, thick=.05))
g.socket("nozzle", (0, -72, ZT), fwd=(0, -1, 0), on="fly"); g.socket("tip", (0, 512, ZT), on="fly"); g.socket("grip", (0, 230, ZT - 37), on="rocket")

# ------------------------------------------------------------------ stickers, prints, use
S_ = lambda a: (tuple(OUT(a)), (0, -1, 0) if a < 0 else (0, 1, 0))
g.label("clear_tag", PT(-60, RO, 54), S_(-60), 62, 42, rot=-4, reach=26, wear=.34, only="pipe"); g.label("clear_tag", PT(-88, RO, -340), S_(-88), 74, 50, rot=5, reach=30, wear=.52, only="pipe"); g.label("clear_tag", PT(80, RO, -310), S_(80), 74, 50, rot=-3, reach=30, wear=.42, only="pipe"); g.label("clear_tag", PT(92, RO, 50), S_(92), 62, 42, rot=6, reach=26, wear=.30, only="pipe")
g.label("as_is", PT(-84, RO, -258), S_(-84), 46, 25, rot=-8, reach=16, wear=.36, only="pipe"); g.label("back_door", PT(-80, RO, -498), S_(-80), 78, 29, reach=20, wear=.30, only="pipe"); g.label("back_door", PT(80, RO, -498), S_(80), 78, 29, reach=20, wear=.30, only="pipe"); g.label("as_is", PT(78, RO, -240), S_(78), 46, 25, rot=4, reach=16, wear=.3, only="pipe")
for a, sd in ((-128, S_(-128)), (128, S_(128))): g.text("VALUE CENTER  EXHAUST PIPE 3-3/4 IN", PT(a, RO, -450), sd, 6.4, depth=0, font="print", fill="white", alpha=.8, reach=12, only="pipe", spacing=1.0)
n = np.array((-math.cos(math.radians(TA)), -math.sin(math.radians(TA)), 0)); g.label("tube_tag", (TX, TY, 53), (tuple(n), tuple(np.cross((0, 0, 1), n))), 20, 56, reach=9, wear=.05, only="pricetag"); g.label("tube_tag", (TX, TY, 53), (tuple(-n), tuple(np.cross((0, 0, 1), -n))), 20, 56, reach=9, wear=.05, only="pricetag")
g.label("wordmark", (-16, YG, 8), "L", 74, 12, rot=90, reach=9, wear=.30, only="bar"); g.label("wordmark", (16, YG, 8), "R", 74, 12, rot=90, reach=9, wear=.30, only="bar")
g.text("I", (-19.6, 25, 53.5), "L", 4.4, depth=.1, fill="white", reach=6, only="rocker"); g.text("O", (-19.0, 11, 53.5), "L", 4.4, depth=.1, fill="white", reach=6, only="rocker")
for at_, r, k, st in (((0, 400, ZT), 74, .55, "soot"), ((0, -640, ZT), 60, .75, "soot"), ((-16, 10, 0), 60, .7, "rub"), ((16, 0, -20), 60, .6, "rub"), ((0, YG, 0), 55, .8, "rub"), ((-34, -20, 158), 60, .55, "rub"), ((-40, 60, 140), 70, .35, "rub"), ((0, 470, ZT), 60, .5, "rub"), ((0, -300, 20), 100, .5, "dirt"), ((0, 40, 40), 90, .35, "dirt"), ((0, -540, 80), 80, .5, "dirt"), ((EX, YS, 205), 40, .55, "rub"), ((0, 320, ZT), 60, .35, "dirt")): g.wear(at_, r, k, st)
for y in (-206, -394, 150, 292, 6): g.marks.append(dict(kind="rust", at=PT(150, RO, y), r=46, amount=.45, only="pipe"))

# ------------------------------------------------------------------ sockets, views
g.socket("muzzle", (0, 402, ZT)); g.socket("vent", (0, -652, ZT), fwd=(0, -1, 0)); g.socket("eject", (0, -652, ZT), fwd=(0, -1, 0)); g.socket("sight", (EX, YS, 181)); g.socket("iron_eye", (EX, EY, EZ)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, YG, 12)); g.socket("stock", (0, -300, 21)); g.socket("under", (0, YG, 62), up=(0, 0, -1)); g.socket("mag", (0, 402, ZT))
g.extra.update(hidden=["fly"], mid=(0, 60, 130), hold=dict(pos=(.130, .300, -.215), yaw=1.6, pitch=1.4, roll=-1.0))
done(g, ((EX, EY, EZ), (-130, -300, 215)))
