"""Special Order - marksman rifle. Theme: made to measure. Slim blued receiver between walnut furniture, a brass ruler let into the fore-end, a tailor's tape wound round the wrist, a brass plate with the customer's name.
The stock is a light frame of steel tube with a walnut cheek piece; its length is set with a brass wheel. 12 rounds, semi-automatic, the bolt handle with its walnut knob runs on the left. Its own slim scope is a part (scope8)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *

BORE, TOP, SC = 68.0, 88.0, 123.0                                       # bore line, plane the rail stands on, scope axis
g = Gun("wpn_marksman")
g.part("bolt", (0, 72, BORE)); g.part("mag", (0, 121, 24)); g.part("magx", (0, 121, 24), socket=False); g.part("trigger", (0, 41, 34)); g.part("scope8", (0, 60, TOP + 9))
BL, SD, ST, BR, WD = "blued_worn", "steel_hard", "steel", "steel_bright", "walnut"

# ------------------------------------------------------------------ receiver: one slim piece of blued steel
rc = prism(sym([(0, 45), (11.6, 45, 2), (14.6, 49.5, 3), (14.6, 77, 5), (9.6, TOP, 3), (0, TOP)]), -64, 184, "Y")
cut(rc, cyl((0, -50, BORE), 10.3, 260, "Y", 32), prism(fillet([(50, 58.5, 5), (104, 58.5, 5), (104, 78, 5), (50, 78, 5)]), 4, 40), prism(stadium(9, BORE, 73, BORE, 4.9), -40, -8), prism(rrect(0, 121, 21.6, 76, 2), 40, 62, "Z"))
for s in (-1, 1): cut(rc, prism(fillet([(118, 54, 4), (176, 54, 4), (170, 73, 4), (118, 73, 4)]), s * 13.7, s * 30))
g.add("body", rc, BL, bevel=.6, seg=2, tag="receiver", uv=1.15)
lo = prism(fillet([(-62, 46), (184, 46), (184, 37, 4), (168, 29, 5), (88, 27, 3), (80, 21.5, 5), (14, 22.5, 6), (-14, 30, 10), (-62, 38, 5)]), -12.4, 12.4); cut(lo, prism(rrect(0, 121, 21.6, 76, 2), 0, 60, "Z"), box((0, 41, 32), (8.6, 24, 40))); g.add("body", lo, BL, bevel=.9, seg=2, tag="lower", uv=1.05)
g.add("body", box2((-10.2, 84, 30), (10.2, 158, 44)), SD, tag="inside", uv=.4); g.add("body", cyl((0, 105, BORE), 10.2, 76, "Y", 28), BR, tag="inside", uv=.6)
for i, r in enumerate(rail(-34, 126, (0, 0, TOP - .4))): g.add("body", r, SD, bevel=.4 if i else .3, tag="rail", uv=1.15 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
for y in (-50, 10, 172): g.add("body", pin((-12.4, y, 38 if y < 100 else 40), (-1, 0, 0), 4.4, .4), BR, share="pn", tag="pin"); g.add("body", pin((12.4, y, 38 if y < 100 else 40), (1, 0, 0), 4.4, .4), BR, share="pn", tag="pin")
pt = prism(fillet([(-58, 50.5, 1.2), (3, 50.5, 1.2), (3, 74, 1.2), (-58, 74, 1.2)]), -15.8, -14.2); g.add("body", pt, "brass", bevel=.35, tag="plate", uv=1.5)           # the customer's name plate
for y in (-54.6, -.4):
    for z in (53.8, 70.7): g.add("body", bolt((-15.8, y, z), (-1, 0, 0), 3.6, .5, "slot", 12), "brass", share="ps", tag="plate", uv=1.3)

# ------------------------------------------------------------------ barrel, gas block, slender brake
g.add("body", lathe([(0, 0), (0, 13.6), (34, 13.6), (50, 10.4), (236, 9.6), (238, 9.2), (520, 8.0), (536, 8.0), (536, 0)], (0, 184, BORE), seg=36), BL, tag="barrel", uv=.85)
mz = lathe([(0, 4.6), (0, 9.2), (1.2, 10.4), (6, 10.4), (7.4, 9.2), (12, 9.2), (13.4, 11.2), (64, 11.2), (68, 8.6), (68, 4.6)], (0, 718, BORE), seg=32, closed=True)
cut(mz, *[rot(prism(stadium(737 + 11 * k, BORE, 737.01 + 11 * k, BORE, 2.6, 6), 3, 24), a, "Y", (0, 0, BORE)) for k in range(4) for a in (0, 180)], *[prism(stadium(-3.0, 737 + 11 * k, 3.0, 737 + 11 * k, 1.5, 4), BORE + 4, BORE + 30, "Z") for k in range(4)]); g.add("body", mz, BL, bevel=.4, tag="muzzle", uv=1.15)
gb = prism(sym([(0, 38), (7.4, 38, 3), (9.4, 48, 4), (12.6, 62, 5), (12.6, 74, 7), (6, 81.6, 4), (0, 81.6)]), 452, 478, "Y"); g.add("body", gb, BL, bevel=.9, seg=2, tag="gasblock"); g.add("body", knob((0, 476, 48), 6.4, 9, 12, "Y", .6), ST, tag="gas")
g.add("body", cyl((0, 180, 48), 6.2, 274, "Y", 18), SD, tag="gas", uv=.5)
g.add("body", prism([(-1.4, 80), (1.4, 80), (.9, 95), (-.9, 95)], 458, 470, "Y"), SD, bevel=.3, tag="blade"); [g.add("body", prism([(s * 4.4, 80), (s * 6.8, 80), (s * 8.0, 98), (s * 6.0, 98)][::s], 456, 472, "Y"), SD, bevel=.4, tag="blade") for s in (-1, 1)]      # ears of a front sight nobody needs any more

# ------------------------------------------------------------------ fore-end: walnut, brass cap, ruler
hf = swell([178, 240, 330, 446], [18.6, 19.4, 17.2, 14.4], 60)
wf = s_ext([(186, 73, 2), (444, 71, 2), (444, 46, 8), (400, 40, 40), (300, 34, 60), (210, 30, 14), (186, 31, 5)], -24, 24, r=8.5, half=hf); ch = s_add(s_cyl((0, 170, BORE), (0, 470, BORE), 11.4, .4), s_cyl((0, 170, BORE), (0, 224, BORE), 14.4, .4), s_box((-11.0, 170, BORE), (11.0, 470, 90), .5), s_cyl((0, 170, 48), (0, 470, 48), 6.6, .4), k=.6)
fl = [s_cap((s * (19.8 - .012 * (y0 - 200)), 216, 66.4), (s * 16.9, 428, 64.6), 1.5) for s in (-1, 1) for y0 in (216,)]                                  # a fluted line under the upper edge
mold(g, "body", s_sub(wf, ch, *fl, k=.8), (-22, 184, 26), (22, 446, 75), WD, vox=1.25, tris=3000, tag="fore", uv=1.1)
cp = prism(sym([(0, 44.5), (9.0, 44.5, 6), (14.0, 53, 6), (14.0, 68, 4), (11.6, 70.8, 1), (0, 70.8)]), 443.6, 453, "Y"); cut(cp, cyl((0, 430, BORE), 9.8, 40, "Y", 32), box2((-9.0, 430, BORE), (9.0, 470, 90))); g.add("body", cp, "brass", bevel=.9, seg=2, tag="cap", uv=1.2)
ru = prism(rrect(318, 54.6, 224, 9.4, 1.2), -.7, .7); tilt(ru, yaw=-1.05, about=(0, 318, 54.6)); move(ru, (-17.35, 0, 0)); g.add("body", ru, "brass", bevel=.25, tag="ruler", uv=1.6)
for y in (209.5, 426.5): g.add("body", bolt((-18.0 - (318 - y) * .0183, y, 54.6), (-1, .018, 0), 3.4, .45, "slot", 12), "brass", share="ps2", tag="ruler", uv=1.3)

# ------------------------------------------------------------------ bolt: runs 62 mm, handle and walnut knob on the left
bb = lathe([(0, 0), (0, 8.6), (1.2, 9.8), (122, 9.8), (122, 0)], (0, -20, BORE), seg=36); cut(bb, prism(stadium(-6, BORE + 4, 60, BORE + 4, 1.6, 3), 8.8, 20), box((9.4, 92, BORE + 1), (3, 18, 6))); g.add("bolt", bb, BR, tag="bolt", uv=1.1); g.add("bolt", box((8.8, 92.6, BORE + 1), (2.4, 17, 4.6)), SD, bevel=.4, tag="bolt")
g.add("bolt", box((-11.4, 67, BORE), (8.0, 11.4, 9.0)), BR, bevel=1.2, seg=2, tag="handle"); hd = sweep(spline([(-13, 67, BORE), (-22, 66, BORE + .5), (-30, 63.6, BORE + 2.4)], 3), 3.5, 14); g.add("bolt", hd, BR, tag="handle", uv=1.2)
kd = np.array((-8.0, -3.4, 2.4)); kd /= np.linalg.norm(kd); g.add("bolt", place(lathe([(0, 0), (0, 4.6), (1, 5.2), (3.2, 5.2), (4, 4.6), (4, 0)], axis="Z", seg=20), (-28.6, 64.2, BORE + 2.0), tuple(kd)), "brass", tag="knob", uv=1.2)
g.add("bolt", place(lathe([(3.4, 0), (3.4, 4.6), (5, 6.8), (8.4, 9.2), (12.6, 9.8), (16.8, 8.6), (19.6, 5.8), (20.8, 2.6), (21, 0)], axis="Z", seg=24), (-28.6, 64.2, BORE + 2.0), tuple(kd)), WD, tag="knob", uv=1.3)

# ------------------------------------------------------------------ trigger, guard, release
gd = prism(fillet([(13, 24), (18, 4, 9), (31, -6, 9), (61, -6, 11), (77, 6, 10), (83, 21, 5), (83, 27), (77.4, 27), (71.6, 9.6, 7), (59, -1.8, 8), (33, -1.8, 6), (24, 6, 7), (19.5, 24)]), -5.4, 5.4); g.add("body", gd, BL, bevel=1.2, seg=2, tag="guard", uv=1.05)
tr = prism(fillet([(35.6, 38), (44, 38), (45.0, 27, 5), (41.6, 17, 9), (44.6, 5.0, 2), (41.4, 3.0, 1.5), (36.0, 12.6, 7), (35.2, 27, 6)]), -3.4, 3.4); g.add("trigger", tr, "brass", bevel=1.0, seg=2, tag="trigger", uv=1.1)
g.add("body", prism(fillet([(77.6, 24, 2), (83.6, 24, 2), (82.8, 7, 2.6), (78.6, 7, 2.6)]), -6.6, 6.6), ST, bevel=.8, tag="release"); g.add("body", cyl((-14.6, 22, 35.6), 4.4, 29.2, "X", 20, .5), ST, tag="safety")
sf = prism(fillet([(20, 32.6, 2), (24, 32.6, 2), (41, 34.6, 2.4), (41, 38.4, 2.4), (24, 39, 2), (20, 39, 2)]), -16.4, -13.6); g.add("body", sf, ST, bevel=.6, tag="safety", uv=1.1)

# ------------------------------------------------------------------ pistol grip: walnut with a brass cap
gr = s_grip((0, 13, 42), (0, -25, -64), [(0, 25, 29, 14.4), (.14, 21.4, 26.4, 13.8), (.28, 20.6, 24.8, 14.0), (.45, 22.8, 25.0, 15.3), (.62, 23.4, 25.0, 15.4), (.8, 23.2, 25.6, 14.9), (.93, 25.4, 27.2, 15.3), (1, 26.6, 28.4, 15.8)], 2.4, 4.0, soft=11)
mold(g, "body", s_sub(gr, s_box((-12.8, -70, 29.5), (12.8, 60, 90), .5), k=.8), (-19, -62, -70), (19, 44, 44), WD, vox=1.0, tris=2300, tag="grip", uv=1.1)
ax = np.array((0, 38, 106.0)); ax /= np.linalg.norm(ax); gc = s_grip(tuple(np.array((0, -25, -64)) + ax * 1.0), tuple(np.array((0, -25, -64)) - ax * 5.5), [(0, 26.6, 28.4, 15.9), (1, 25.4, 27.2, 14.8)], 2.4, 1.4, soft=5); mold(g, "body", gc, (-18, -58, -76), (18, 6, -52), "brass", vox=.9, tris=620, tag="gripcap", uv=1.0)

# ------------------------------------------------------------------ stock: a frame of steel tube, walnut cheek piece, walnut and rubber at the shoulder
YB = -302.0
g.add("body", lathe([(0, 0), (0, 13.4), (3, 14.2), (9, 14.2), (12, 11.8), (17, 11.8), (17, 0)][::1], (0, -81, 66), seg=32), BL, tag="tail"); g.add("body", cyl((0, YB, 66), 9.0, 226, "Y", 28), ST, tag="tube", uv=.9)
st = sweep(spline([(0, -36, -38), (0, -62, -36), (0, -120, -25), (0, -200, -18), (0, YB, -20)], 14), 5.6, 14); g.add("body", st, ST, tag="tube", uv=.8); g.add("body", place(lathe([(0, 0), (0, 8.6), (1, 9.4), (7, 9.4), (8, 8.6), (8, 0)], axis="Z", seg=22), (0, -44.5, -37.8), (0, -1, .1)), "brass", tag="tube")
ck = s_ext([(-120, 60, 6), (-116, 82, 10), (-134, 95, 14), (-262, 94, 16), (-276, 82, 8), (-272, 58, 6), (-200, 54, 60)], -24, 24, r=7.5, half=swell([50, 66, 82, 96], [14.6, 17.4, 16.4, 12.6], 10, 2))
mold(g, "body", s_sub(ck, s_cyl((0, -300, 66), (0, -90, 66), 9.6, .4), s_box((-3.0, -290, 40), (3.0, -100, 60), .4), k=.8), (-20, -278, 50), (20, -114, 97), WD, vox=1.15, tris=1900, tag="cheek", uv=1.1)
for y in (-146, -246):
    for s in (-1, 1): g.add("body", bolt((s * 16.4, y, 63), (s, 0, 0), 8.4, 1.4, "slot", 18), "brass", share="cs", tag="screw", uv=1.2)
g.add("body", knurl_ring((0, -297, 66), 15.4, 10, 26, "Y", .9), "brass", tag="wheel", uv=1.2)
g.add("body", prism(rrect(0, 21, 28, 122, 8), YB - 4, YB, "Y"), BL, bevel=.6, tag="butt"); wb = s_ext([(YB - 3.6, 88, 4), (YB - 3.6, -46, 4), (YB - 19, -48, 6), (YB - 19, 90, 6)], -24, 24, r=3.4, half=swell([-48, -20, 40, 90], [14, 17, 18, 14], 26, 2)); mold(g, "body", wb, (-20, YB - 21, -50), (20, YB - 2, 92), WD, vox=1.2, tris=760, tag="butt", uv=1.0)
pad = prism(fillet([(YB - 18.4, -47, 1), (YB - 18.4, 89, 1), (YB - 26, 88, 5), (YB - 31, 64, 20), (YB - 29.6, 20, 60), (YB - 31, -24, 14), (YB - 26, -47, 5)]), -16.4, 16.4); cut(pad, *[box((0, YB - 32, -36 + 9.6 * k), (60, 7, 3.4)) for k in range(13)]); g.add("body", pad, "rubber", bevel=1.4, tag="pad", uv=.8)

# the tailor's tape round the wrist of the stock, one end hangs loose
tp = []
for k in range(4): y = -85.5 - 7.2 * k; tp += [(-y, 9.6), (-y + .3, 10.7 + .25 * (k % 2)), (-y + 6.5, 10.9 + .25 * (k % 2)), (-y + 6.8, 9.6)]
g.add("body", lathe([(-t, r) for t, r in reversed(tp)], (0, 0, 66), seg=30), "tape_measure", tag="tape", uv=1.6, wrap=(0, -100, 66, 0, 1, 0))
fr = drag(spline([(-8.4, -96, 73), (-11.6, -96.4, 66), (-13.0, -97.4, 54), (-14.2, -99.4, 40), (-13.4, -100.6, 27), (-14.8, -101.6, 17)], 5), [(-3.2, -.28), (3.2, -.28), (3.2, .28), (-3.2, .28)], up=(-1, 0, 0)); g.add("body", fr, "tape_measure", tag="tape", uv=1.6); g.add("body", box((-14.9, -101.7, 15.4), (1.5, 7.2, 4.4)), "brass", bevel=.4, tag="tape", uv=1.2)

# ------------------------------------------------------------------ magazines: steel, five holes to count, brass floor plate
def magazine(part, zb):
    b = prism(rrect(0, 121, 20.4, 74.6, 2.4), zb + 5, 47, "Z"); cut(b, prism(rrect(0, 122, 13, 62, 1.5), 36, 60, "Z"), *[cyl((-30, 148, zb + 14 + 11 * k), 1.9, 60, "X", 10) for k in range(int((26 - zb - 14) // 11))])
    for s in (-1, 1): cut(b, *[prism(stadium(98 + 17 * k, zb + 14, 98 + 17 * k, 14, 2.2, 4), s * 9.5, s * 30) for k in range(3)])
    g.add(part, b, SD, bevel=.6, tag="mag"); f = prism(fillet([(81, zb + 6, 1), (161, zb + 6, 1), (163.5, zb + 1, 2.5), (159, zb - 1.5, 2), (83, zb - 1.5, 2), (78.5, zb + 1, 2.5)]), -12.4, 12.4); g.add(part, f, "brass", bevel=1.1, seg=2, tag="floor", uv=1.1)
    for s in (-1, 1): g.add(part, prism([(88, 45), (146, 45), (146, 48), (92, 48)], *((-9.4, -5.2) if s < 0 else (5.2, 9.4))), SD, bevel=.4, tag="mag", uv=.7)
    g.add(part, lathe([(0, 0), (0, 5.4), (1.3, 5.4), (1.9, 4.7), (3, 4.7), (3.7, 5.5), (37, 5.2), (43, 3.8), (49, 3.75), (49, 0)], (0, 89, 44), seg=18), "brass", tag="round", uv=.8); g.add(part, lathe([(48, 0), (48, 3.6), (54, 3.4), (61, 1.9), (65.5, .5), (65.7, 0)], (0, 89, 44), seg=16), "copper", tag="round", uv=.8)
magazine("mag", -34); magazine("magx", -72)

# ------------------------------------------------------------------ its own scope: slim one inch tube, brass caps
S = "scope8"; EYE = -172.0
tb = lathe([(-86, 0), (-86, 18.2), (-84.6, 19.4), (-61, 19.4), (-50, 13.2), (148, 13.2), (172, 19.6), (178, 20.4), (232, 20.4), (233.4, 19.2), (233.4, 0)], (0, 0, SC), seg=44)
cut(tb, lathe([(-100, 0), (-100, 17.2), (-79, 17.2), (-79, 15.4), (-60, 15.4), (-46, 11.8), (150, 11.8), (174, 17.6), (250, 17.6), (250, 0)], (0, 0, SC), seg=44)); g.add(S, tb, "alu_hard", tag="tube", uv=1.1)
g.add(S, tube((0, -61.5, SC), 20.0, 17.6, 5, "Y", 44, .5), "brass", tag="band", uv=1.1); g.add(S, tube((0, 176, SC), 21.0, 18.4, 5, "Y", 44, .5), "brass", tag="band", uv=1.0); g.add(S, tube((0, -88.4, SC), 19.2, 16.6, 4.4, "Y", 44, .6), "rubber", tag="eyecup"); g.add(S, tube((0, 229, SC), 20.9, 18.2, 6, "Y", 44, .6), "rubber", tag="eyecup")
def lens(y, r, bulge, side):
    """A real lens is round to the outside: every lamp in the hall shows in it and wanders when the gun moves. side: -1 towards the eye, 1 to the front."""
    R = (r * r + bulge * bulge) / (2 * bulge); rows = [(y + side * (math.sqrt(R * R - q * q) - (R - bulge)), q) for q in (0, r * .3, r * .55, r * .77, r)]; g.add(S, lathe([*rows, (y - side * 1.2, r), (y - side * 1.2, 0)][::-side], (0, 0, SC), seg=36), "optic", material="optic_glass", tag="glass")
lens(-79.6, 15.2, 4.4, -1); lens(212.0, 17.6, 4.0, 1)
g.add(S, tube((0, -81.3, SC), 17.4, 15.1, 2.6, "Y", 40, .5), "steel_bright", tag="lensring", uv=1.2); g.add(S, tube((0, 214.4, SC), 17.8, 16.3, 2.4, "Y", 40, .5), "steel_dark", tag="lensring", uv=.9)      # the rings that hold them
sd = mold(g, S, s_sub(s_add(s_box((-15.4, 40, SC - 15.4), (15.4, 74, SC + 15.4), 7), s_cyl((0, 57, SC + 10), (0, 57, SC + 18), 10.4, 1.2), s_cyl((10, 57, SC), (18, 57, SC), 10.4, 1.2), s_cyl((-10, 57, SC), (-17.4, 57, SC), 9.4, 1.2), k=2.5), s_cyl((0, 20, SC), (0, 95, SC), 13.0, .2), k=.6), (-20, 38, SC - 18), (21, 76, SC + 20), "alu_hard", vox=.9, tris=1300, tag="saddle", uv=1.15)
def turret(at, out, r, h):
    g.add(S, place(lathe([(0, 0), (0, r), (4.6, r), (4.9, r - .4), (4.9, 0)], axis="Z", seg=30), at, out), "alu_hard", tag="dial", uv=1.3); k = knurl_ring((0, 0, 4.9), r + .5, h - 5.6, 22, "Z", .8); g.add(S, place(k, at, out), "brass", tag="turret", uv=1.2); c = lathe([(h - .8, 0), (h - .8, r - .5), (h, r - 1.4), (h, 0)], axis="Z", seg=24); cut(c, box((0, 0, h), (1.8, 30, 1.6))); g.add(S, place(c, at, out), "brass", tag="turret", uv=1.2)
turret((0, 57, SC + 17.8), (0, 0, 1), 9.0, 14.5); turret((17.8, 57, SC), (1, 0, 0), 9.0, 13.5); g.add(S, place(knurl_ring((0, 0, 0), 8.6, 7, 20, "Z", .7), (-17.2, 57, SC), (-1, 0, 0)), "alu_hard", tag="turret", uv=1.1)
for y in (4, 110):
    b = prism([(-13.0, -7.2), (-13.0, 4.4), (-11, 6.8), (-7, 8), (-6.4, SC - TOP - 9 - 12), (6.4, SC - TOP - 9 - 12), (7, 8), (11, 6.8), (13.0, 4.4), (13.0, -7.2), (9.2, -4.6), (11.0, -2.9), (8.6, -.1), (-8.6, -.1), (-11.0, -2.9), (-9.2, -4.6)], y - 7.5, y + 7.5, "Y"); move(b, (0, 0, TOP + 9)); r1 = tube((0, y - 7.5, SC), 16.8, 12.8, 15, "Y", 36); join(r1, box((-16.2, y, SC), (8, 15, 9)), box((16.2, y, SC), (8, 15, 9)), b); cut(r1, cyl((0, y - 20, SC), 13.1, 40, "Y", 30), box((0, y, SC), (60, 30, .9))); g.add(S, r1, BL, bevel=.6, seg=2, tag="ring", uv=1.1)
    for s in (-1, 1): g.add(S, bolt((s * 17.6, y, SC + 4.5), (0, 0, 1), 4.8, 2.2, "torx", 12), BR, share="rs", tag="screw")
    g.add(S, bolt((-13.0, y, TOP + 8.6), (-1, 0, 0), 8.4, 3.6, "slot", 16), "brass", share="rn", tag="screw", uv=1.1)

# ------------------------------------------------------------------ sling loops
for y, z in ((424, 39.6), (YB + 34, -23.6)): g.add("body", cyl((0, y, z - 4), 4.0, 7, "Z", 14, .5), ST, tag="stud", share="stud"); g.add("body", sweep(spline([(-8, y, z - 3), (-8.6, y, z - 10), (0, y, z - 13), (8.6, y, z - 10), (8, y, z - 3), (0, y, z - 2.4)], 3.6, True), 1.4, 7, closed=True), ST, tag="stud", share="loop", hard=64)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 787, BORE)); g.socket("suppressor", (0, 717, BORE)); g.socket("eject", (15, 78, 74), fwd=(1, -.15, .6)); g.socket("sight", (0, 46, TOP + 9)); g.socket("iron_eye", (0, EYE, SC)); g.socket("eye", (0, EYE, SC), on=S)
g.socket("under", (0, 330, 35), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 296, 34)); g.socket("stock", (0, YB - 30, 20)); g.socket("laser", (18.4, 380, 56), up=(1, 0, 0))
g.emboss("name_plate", (-15.8, -27.5, 62.2), "L", 60, 22.6, .13, (.020, .015, .010), reach=.7, only="plate"); g.emboss("ruler", (-17.9, 318, 54.6), "L", 224, 9.4, .10, (.016, .012, .009), reach=5, only="ruler"); g.label("tape_end", (-14.2, -99.6, 42), "L", 6.4, 50, rot=0, reach=4, wear=.3, only="tape")
for sd, w in (("L", 0), ("R", 180), ("T", 90)): g.label("tape_measure", {"L": (-11, -99.6, 66), "R": (11, -99.6, 66), "T": (0, -99.6, 77)}[sd], sd, 30, 22, reach=9, wear=.35, only="tape")
g.text("SPECIAL ORDER", (-14.6, 148, 66.4), "L", 4.4, .14, "laser", only="receiver"); g.text(".308  MADE TO MEASURE", (-14.6, 148, 59.6), "L", 2.1, .12, "laser", only="receiver"); g.text("VALUE CENTER CUSTOM COUNTER", (14.6, -10, 66), "R", 2.6, .12, "laser", only="receiver"); g.text("SER. S.O. 0001 OF 0001", (14.6, -10, 58.6), "R", 2.3, .12, "laser", only="receiver")
g.text("NO RETURNS ON CUSTOM ORDERS", (-9.4, 520, BORE + 1), "L", 2.6, .1, "laser", reach=5, only="barrel"); g.text("4 x 24", (-13.2, 88, SC + 2.5), "L", 2.6, 0, (.8, .8, .78), reach=6, only="tube"); g.text("FIELD OF VIEW: ONE AISLE", (-13.2, -27, SC + 2.5), "L", 1.9, 0, (.8, .8, .78), reach=6, only="tube")
for s, sd in ((-1, "L"), (1, "R")):
    g.groove([(-60, 48), (114, 48), (114, 79), (-60, 79)], sd, .4, .16, closed=True, only="receiver"); g.stipple([(222, 42), (228, 63), (322, 61), (330, 42), (300, 38), (240, 36)] if s > 0 else [(222, 41), (225, 48.5), (322, 48.5), (330, 42), (300, 38), (240, 36)], sd, "diamond", 1.9, .30, only="fore"); g.stipple([(9, 24), (25, 14), (18, -10), (4, -54), (-38, -56), (-30, -22), (-20, 10), (-8, 24)], sd, "diamond", 1.9, .32, only="grip")
for s in (-1, 1): g.marks.append(dict(kind="tailor", pts=[(s * 12.05, -58, 82.6), (s * 12.05, 178, 82.6)], w=.95, dash=5.4, gap=2.6, reach=1.6, only="receiver"))      # made to measure: the receiver is sewn together
g.wear((0, 780, BORE), 40, .9, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 280, 40), 70, .5, "smudge"); g.wear((15, 78, 70), 32, .6, "brass"); g.wear((-30, 64, 70), 26, .9); g.wear((0, 57, SC + 30), 30, .5); g.wear((0, 120, 24), 40, .5); g.wear((0, -200, 94), 60, .4, "smudge"); g.wear((-14, 40, 88), 60, .4); g.wear((0, -297, 66), 24, .6)
g.extra.update(hidden=["magx"], mid=(0, 60, 80), eye=(0, EYE, SC), hold=dict(pos=(.092, .235, -.185), yaw=2.2, pitch=1.8, roll=-1.5))
done(g, cams=((-105, -300, 220), (0, -190, 160)))
