"""Self Checkout - quiet pistol. Theme: the till without a cashier. Up front the head of a hand scanner: white plastic round a silencer as thick as a fist, with a dark window and the red line in it;
behind it a short dark slide, grips in rubber, a green button for a trigger, a curl of torn-off cable at the heel, and the receipt still hanging out of the magazine. 14 rounds, slide travels 30 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BORE, SIGHT, RAKE = 60.0, 94.0, 17.0
g = Gun("wpn_quietpistol", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9)))
g.part("slide", (0, 0, BORE)); g.part("mag", (0, -8, -45)); g.part("magx", (0, -8, -45), socket=False); g.part("trigger", (0, 38, 29))
WH, GY, PO, SH, RU, GN = "case_white", "polymer_grey", "polymer_hard", "steel_hard", "rubber", "btn_green"
D, F = grip_axis(RAKE); f = lambda t, sh=0.0: D * t + F * sh; tilt = Matrix(((1, 0, 0, 0), (0, D[2], D[1], 0), (0, -D[1], D[2], 0), (0, 0, 0, 1)))

# ------------------------------------------------------------------ the scanner's head: one soft shell that grows wider to the front
hw = swell([30, 70, 130, 176, 214], [14.6, 15.4, 17.4, 20.6, 22.4], 34)
SH_ = [(37, 27.0, 3), (62, 26.0, 20), (96, 24.6, 30), (150, 24.0, 30), (218, 21.4, 2), (218, 90.6, 2), (176, 88.6, 50), (120, 85.4, 60), (37, 84.4, 3)]
shell = s_ext(SH_, -40, 40, r=7.5, half=hw)
body = s_sub(shell, s_cyl((0, 20, BORE), (0, 48, BORE), 12.6, .8), s_box((-17.4, 209.5, 29.5), (17.4, 230, 83.0), 5.5), s_box((-60, 215.4, -20), (60, 240, 140), .3), s_box((-10.4, 88, 10), (10.4, 172, 30.4), 1.2), k=.7)
mold(g, "body", body, (-26, 35, 18), (26, 217, 93), WH, vox=1.1, tris=4300, tag="shell", uv=1.2)
bu = s_sub(s_and(s_grow(shell, 2.0), s_box((-60, 194.5, -20), (60, 219.4, 140), 1.8), k=1.2), s_and(s_grow(shell, -2.0), s_box((-60, 100, -20), (60, 215.6, 140), .3), k=.3), s_box((-17.6, 190, 29.2), (17.6, 260, 83.3), 5.6), k=.9); mold(g, "body", bu, (-28, 192, 16), (28, 221, 96), RU, vox=1.1, tris=2300, tag="bumper", uv=1.0)
belly = s_sub(s_and(s_grow(shell, .9), s_box((-60, 36.0, 0), (60, 193.6, 37.4), .7), k=.8), s_box((-10.4, 88, 10), (10.4, 172, 30.4), 1.2), s_box((-11, 0, 30), (11, 260, 60), 2), k=.6); mold(g, "body", belly, (-26, 35, 18), (26, 195, 39), GY, vox=1.1, tris=1500, tag="belly", uv=1.0)
g.add("body", prism(rrect(0, 56.2, 34.0, 52.8, 5), 206.6, 210.6, "Y"), "screen", bevel=.5, tag="window", uv=1.1); g.add("body", lathe([(0, 5.4), (0, 12.6), (.5, 13.2), (2.4, 13.2), (3.2, 12.4), (3.2, 7.4), (2.0, 5.6), (-14, 5.4)], (0, 210.2, BORE), seg=34, closed=True), SH, tag="nose", uv=1.4)
g.add("body", box((0, 210.7, 38.6), (25, .8, 1.7)), "glow_red", tag="line", uv=1.5); g.add("body", cyl((0, 170, BORE), 5.6, 38, seg=20), "hole", tag="bore")
rl = prism(sym([(0, 24.6), (9.9, 24.6), (9.9, 31.0), (0, 31.0)]), 88.4, 171.6, "Y"); cut(rl, *[box((0, y, 24.6), (40, 5.2, 5.6)) for y in (108, 122, 136, 150)]); g.add("body", rl, GY, bevel=.5, tag="rail", uv=1.0)
lens = place(prism(rrect(0, 0, 5.6, 19, 2.7), -.8, .9, "Z"), (-12.6, 56, 79.4), (-.66, 0, .75)); g.add("body", lens, "glow", bevel=.5, material="wpn_glow_green", tag="ok"); g.add("body", place(prism(rrect(0, 0, 8.4, 22, 4.0), -1.6, .35, "Z"), (-12.6, 56, 79.4), (-.66, 0, .75)), PO, bevel=.3, tag="okframe")
for s in (-1, 1):
    for y, z in ((56, 36), (190, 33.4), (190, 80.0)): x = float(hw(np.array([[0, y, 0]]))[0]); g.add("body", bolt((s * (x - 1.4), y, z), (s, 0, 0), 5.0, 1.2, "torx", 14), "steel_dark", tag="shellscrew", share="ss")
fs = prism(fillet([(184, 86), (202, 86), (199.5, SIGHT, .6), (195.6, SIGHT, .5)]), -2.0, 2.0); g.add("body", fs, SH, bevel=.25, tag="sight", uv=1.5); g.add("body", cyl((0, 189.9, 91.4), .95, 5, "Y", 14), "glow", material="wpn_glow_green", tag="dot")

# ------------------------------------------------------------------ slide, chamber
sl = prism(mirror2([(0, 42.6), (12.4, 42.6), (13.6, 43.8), (13.6, 71.0), (11.0, 79.4), (7.4, 84.4), (0, 84.4)]), -60, 35.6, "Y"); common(sl, prism(fillet([(-60, 40), (60, 40), (60, 100), (-54, 100), (-60, 78, 4)]), -30, 30))
cut(sl, cyl((0, -44, BORE), 9.0, 100, seg=30), box2((-8.2, -44, 30), (8.2, 60, 52)), prism(fillet([(6, 56, 2), (28, 56, 2), (28, 110), (6, 110)]), -2.6, 40))
for s in (-1, 1): cut(sl, *[prism([(-55 + 6.0 * k, 46), (-52.2 + 6.0 * k, 46), (-47.4 + 6.0 * k, 59.5), (-52.2 + 6.0 * k, 73), (-55 + 6.0 * k, 73), (-50.2 + 6.0 * k, 59.5)], s * 12.6, s * 30) for k in range(5)])
cut(sl, prism(rrect(0, -14, 17.6, 28, 1.6), 83.0, 100, "Z")); g.add("slide", sl, SH, bevel=.6, seg=2, tag="slide", uv=1.25)
g.add("slide", prism(rrect(0, -14, 17.2, 27.6, 1.5), 82, 84.5, "Z"), SH, bevel=.3, tag="plate", uv=1.2); [g.add("slide", bolt((0, y, 84.1), (0, 0, 1), 4.6, .5, "torx", 14), "steel_dark", share="t4", tag="plate") for y in (-23, -5)]
bp = prism(mirror2([(5.0, 45), (10.6, 45), (10.6, 69), (8.2, 77), (0, 78.4), (0, 45)]), -61.0, -58.8, "Y"); g.add("slide", bp, GY, bevel=.4, tag="back", uv=1.3); g.add("slide", cyl((0, -61.6, 71.4), 1.9, 2.2, "Y", 16, .4), "paint_orange", tag="back", uv=1.2)
rs = prism([(-10.6, 83.6), (10.6, 83.6), (9.8, SIGHT), (2.4, SIGHT), (2.4, 88.4), (-2.4, 88.4), (-2.4, SIGHT), (-9.8, SIGHT)], -52, -39, "Y"); cut(rs, prism([(-38.9, 85.0), (-38.9, 97), (-45, 97)], -20, 20)); g.add("slide", rs, SH, bevel=.3, tag="sight", uv=1.5)
for x in (-5.8, 5.8): g.add("slide", cyl((x, -52.12, 91.2), 1.05, .3, "Y", 14), "paint_white", tag="dot", uv=1.3)
g.add("slide", box((12.7, 1, 57.6), (2.6, 15, 4.2)), "steel_bright", bevel=.4, tag="extractor"); g.add("body", lathe([(0, 5.6), (0, 8.8), (44, 8.8), (44, 5.6)], (0, 5.0, BORE), seg=30, closed=True), "steel_bright", tag="barrel", uv=1.0); g.add("body", box2((-7.8, 5.4, 50), (8.4, 34, 75.6)), "steel_bright", bevel=.7, tag="hood", uv=1.1)

# ------------------------------------------------------------------ frame, guard, grip
fr = prism(fillet([(-54, 43.0, 1), (44, 43.0, 1), (44, 25.4, 2), (30, 22, 3), (20, 18, 4), (-12, 24, 4), (-32, 29, 8), (-54, 33.5, 5), (-65, 39.6, 2.5), (-62, 43.0, 1)]), -13.2, 13.2); cut(fr, box2((-8.4, -48, 37), (8.4, 60, 60))); g.add("body", fr, GY, bevel=1.0, seg=2, tag="frame", uv=1.1)
tg = prism(fillet([(20, 24), (20, 5, 2), (28, -3.4, 7), (64, -6.4, 6), (80, -4.6, 6), (90, 26, 10), (82, 27, 3), (74.5, 2.6, 6), (63, -.6, 6), (32, 1.8, 6), (26.4, 9, 5), (26, 24)]), -6.6, 6.6); g.add("body", tg, GY, bevel=1.5, seg=2, tag="guard")
gr = grip(RAKE, [(37, 14.0, 36.0, 11.8), (30, 19.0, 31.6, 12.2), (22, 22.6, 27.6, 12.6), (10, 24.4, 25.6, 12.8), (-3, 24.8, 26.0, 12.9), (-17, 24.0, 27.2, 12.9), (-31, 23.8, 27.8, 12.8), (-45, 24.4, 27.4, 12.7), (-58, 25.6, 28.2, 12.8), (-70, 27.6, 30.4, 13.2)], n=30)
cut(gr, prism([(-90, -84), (60, -84), (60, -62), (-90, -66)], -40, 40)); w = prism(rrect(0, 0, 20.4, 36.4, 3), -100, 60, "Z"); xform(w, tilt); cut(gr, w, box2((-20, -80, 37), (20, 60, 80))); g.add("body", gr, WH, bevel=.8, seg=2, tag="grip", uv=1.05)
P = s_grip(D * 30, D * -64, [(0, 13.5, 25, 15.2), (.10, 18.0, 23.0, 16.2), (.24, 19.8, 21.4, 17.0), (.42, 20.0, 22.0, 17.3), (.62, 19.6, 23.0, 17.1), (.82, 20.6, 23.4, 16.8), (1, 22.0, 24.6, 17.0)], 2.4, 1.6, soft=9)
g_ = lambda q: np.maximum(P(q), 12.1 - np.abs(q[:, 0])); mold(g, "body", s_and(g_, lambda q: np.maximum((q - D * -61.5) @ -D, (q - D * 28.5) @ D), k=1.2), (-19, -60, -72), (19, 48, 42), RU, vox=.9, tris=2800, tag="panel", uv=1.25)
for s in (-1, 1):
    c = f(-46, -1.0); g.add("body", bolt((s * 16.6, c[1], c[2]), (s, 0, 0), 6.0, .7, "slot", 18), "steel_bright", tag="gripscrew", share="gs")
    sv = prism(fillet([(-44, 37.4, 2), (-22, 37.4, 2), (-20, 41.4, 1.5), (-32, 42.4, 2), (-44, 43.4, 2)]), *((13, 16.2) if s > 0 else (-16.2, -13))); cut(sv, *[box((s * 16.4, -41.6 + 2.6 * k, 40), (1.4, 1.1, 14)) for k in range(4)]); g.add("body", sv, SH, bevel=.5, tag="ctl"); g.add("body", pin((s * 13.2, 36, 31), (s, 0, 0), 4.0, .35), "steel_bright", share="p4", tag="pin")
g.add("body", prism(ngon(23.4, 17.4, 4.8, 6, 0), -16.4, -11), GN, bevel=.7, seg=2, tag="release", uv=1.2); bt = prism(fillet([(-32, 29, 4), (-32, 22, 6), (-44, 25.5, 9), (-66, 38.4, 2.4), (-60, 42.6, 2), (-42, 42.6)]), -9.6, 9.6); g.add("body", bt, GY, bevel=2.6, seg=2, tag="frame", uv=1.0)
tr = prism(fillet([(33, 33), (42, 33), (45.4, 23, 6), (43.6, 12, 8), (46.4, 2.4, 1.8), (43.4, 1.0, 1.5), (36.4, 9, 7), (34.6, 21, 6)]), -4.8, 4.8); g.add("trigger", tr, GN, bevel=1.5, seg=2, tag="trigger", uv=1.3)

# the cable it was torn off by: a curl at the heel, with its copper showing
h0, hd = f(-60, -30.0), np.array((0, -.52, -.85)); hd /= np.linalg.norm(hd); hx = helix((0, 0, 0), 4.4, 3.5, 6.6, "Z", 11); M_ = Matrix((((1, 0, 0)), tuple(np.cross(hd, (1, 0, 0))), tuple(hd))).transposed().to_4x4(); M_.translation = Vector(tuple(h0 + np.array((0, 1.6, 0)))); cbl = [tuple(M_ @ Vector(p)) for p in hx]
e0, e1 = np.array(cbl[0]), np.array(cbl[-1]); root = [tuple(f(-52, -25)), tuple((f(-56, -30) + e0) / 2)] + cbl + [tuple(e1 + np.array((2.2, -1.5, -4))), tuple(e1 + np.array((3.0, -2.6, -8.6)))]; g.add("body", sweep(root, 1.65, 7), GY, tag="cable", hard=70, uv=.8); e2 = np.array(root[-1])
for dx, dy in ((.7, .3), (-.6, .5), (.1, -.7)): g.add("body", sweep([tuple(e2 + np.array((dx * .6, dy * .6, .6))), tuple(e2 + np.array((dx, dy, -2.2))), tuple(e2 + np.array((dx * 2.6, dy * 2.6, -4.4)))], .42, 5), "copper", tag="strand", share="strand")

# ------------------------------------------------------------------ magazine and receipt
def magazine(part, ext):
    x_ = "x" if ext else ""; b = prism(rrect(0, 0, 19.6, 35.4, 3.2), -69 - (4 if ext else 0), 36, "Z"); xform(b, tilt); g.add(part, b, "steel_dark", bevel=.4, tag="mag"); b = prism(rrect(0, -1.4, 27.4, 59.4, 7.8) if ext else rrect(0, -.6, 26.4, 55, 7), -75.4 - ext, -68.4 - ext, "Z"); xform(b, tilt); g.add(part, b, GY, bevel=1.7, seg=2, tag="floor" + x_, uv=1.1); b = prism(rrect(0, 14, 14, 13, 3), -76.2 - ext, -74.6 - ext, "Z"); xform(b, tilt); g.add(part, b, GN, bevel=.5, tag="floor" + x_, uv=1.2)
    if ext: b = prism(rrect(0, -1.4, 26.0, 57.8, 7.2), -69.4 - ext, -50, "Z"); xform(b, tilt); cut(b, prism([(-90, -66.4), (60, -62.4), (60, 40), (-90, 40)], -40, 40)); g.add(part, b, WH, bevel=.9, seg=2, tag="sleeve", uv=1.35); b = prism(rrect(0, -1.4, 26.8, 58.6, 7.5), -69.0 - ext, -66.6 - ext, "Z"); xform(b, tilt); g.add(part, b, GN, bevel=.5, tag="ring", uv=1.1)       # the extended one: a white box that closes up with the slanted end of the grip, a green line round it
    for i, (x, t) in enumerate(((1.9, 40.4), (-1.9, 31.0))):
        c = lathe([(0, 0), (0, 5.0), (1.1, 5.5), (2.0, 4.8), (3.2, 5.6), (19, 5.5), (19.01, 5.2), (24, 4.6), (28.6, 2.4), (29.6, 0)], seg=18); rot(c, -4, "X"); g.add(part, move(c, tuple(np.array((x, 0, 0)) + f(t, -15.4))), "brass", tag="round", share="r9")
    for s in (-1, 1): l = prism([(-16.4, 32), (14, 32), (14, 36), (5, 40.0), (0, 43.4), (-16.4, 43.4)], *((-9.6, -7.8) if s < 0 else (7.8, 9.6))); xform(l, tilt); g.add(part, l, "steel_dark", bevel=.3, tag="mag")
    rp = spline([tuple(f(t - ext, sh)) for t, sh in ((-72.0, 20), (-72.6, 31), (-77, 38), (-87, 40.5), (-98, 37.5), (-109, 37), (-117, 42))], 4.0); g.add(part, drag(rp, [(-.16, -9.6), (.16, -9.6), (.16, 9.6), (-.16, 9.6)], up=(1, 0, 0)), "paper", tag="receipt" + x_, uv=1.5, hard=70)
EXT = 32; magazine("mag", 0); magazine("magx", EXT); LEAN = math.degrees(math.atan2(F[2], F[1]))

# ------------------------------------------------------------------ marks
x0 = -float(hw(np.array([[0, 128, 0]]))[0]); g.label("unexpected", (x0, 131, 58.5), "L", 74, 37, reach=6, wear=.30, only="shell"); g.text("SELF CHECKOUT", (-13.6, 6.4, 65.2), "L", 4.3, 0, "white", font="print", only=["slide"], reach=2); g.text("NO ALARM, NO CASHIER", (-13.6, 6.4, 58.6), "L", 2.3, 0, "white", font="print", only=["slide"], reach=2)
g.label("scan_label", (-x0, 131, 58.5), "R", 62, 33, reach=6, wear=.35, only="shell"); g.text("HOLD ITEM STILL", (13.6, -10, 48.4), "R", 2.4, 0, "white", font="print", only=["slide"], reach=2); g.text("PLEASE TAKE YOUR ITEMS", (0, 118, 86.2), ((0, 0, 1), (0, -1, 0)), 2.6, .16, "grey", only="shell", reach=3)
for e_, x_ in ((0, ""), (EXT, "x")): g.label("receipt", tuple(f(-97 - e_, 38)), "F", 19, 44, reach=12, wear=0, only="receipt" + x_); g.text("OK", tuple(f(-76.2 - e_, 14)), "B", 5.0, .2, "white", only="floor" + x_, reach=4)
for s, sd in ((-1, "L"), (1, "R")):
    for t_, h_, w_ in ((-83.4, 5.0, "EXTRA BAG"), (-91.8, 4.0, "$0.10 EACH")): g.text(w_, (s * 13.0, *f(t_, -1.4)[1:]), sd, h_, 0, "green" if h_ > 4 else "black", font="print", rot=-LEAN if s < 0 else LEAN, only="sleeve", reach=2)
ZL = [(42, 57.4), (70, 57.0), (84, 62), (178, 62), (186, 57), (193, 57)]; g.groove([(0, 40), (0, 194)], "T", .45, .5, reach=6, only="shell"); g.stipple([(-6.0, 146), (6.0, 146), (6.0, 178), (-6.0, 178)], "T", "lines", 2.4, .18, only="shell", border=.6, reach=5)
for s, sd in ((-1, "L"), (1, "R")): g.groove([(39, 41.6), (70, 40.8), (86, 36.4), (193, 34.0)], sd, .45, .45, reach=9, only="shell", at=(s * 17, 0, 0)); g.stipple(on_grip(RAKE, [(4, -16), (4, 15), (-12, 16), (-40, 16.5), (-40, -18), (-20, -19)]), sd, "hexes", 2.6, .34, only=["panel"], border=1.3); g.stipple([(54, 42), (74, 42), (74, 56), (54, 56)], sd, "hexes", 3.1, .75, only="shell", border=.5, reach=9); g.stipple([(198, 30), (214, 29), (214, 84), (198, 83)], sd, "lines", 3.0, .4, only="bumper", border=1.0, reach=9)
g.wear((0, 214, 58), 40, .7, "rub"); g.wear((0, -46, 80), 34, .5, "rub"); g.wear((-15, -42, 58), 26, .6, "rub"); g.wear((15, -42, 58), 26, .6, "rub"); g.wear((0, 60, -2), 30, .6, "rub"); g.wear((0, 0, -10), 60, .7, "rub"); g.wear((0, 130, 28), 60, .5, "rub"); g.wear((0, 212, BORE), 24, .8, "soot"); g.wear((10, 16, 72), 24, .6, "soot")
g.wear((0, 60, 60), 56, .5, "smudge"); g.wear((0, -10, -10), 60, .5, "smudge"); g.wear((0, 170, 30), 50, .5, "dirt"); g.wear((0, 100, 86), 60, .35, "dirt"); g.wear((0, -40, -66), 40, .6, "dirt"); g.marks.append(dict(kind="slide", at=(0, 20, BORE + 8), r=(10, 26), amount=.6, only=["hood"]))

g.socket("muzzle", (0, 214, BORE)); g.socket("eject", (12, 16, 74), fwd=(1, -.2, .8)); g.socket("sight", (0, -14, 84.5)); g.socket("sight", (0, -14, 84.5), on="slide"); g.socket("iron_eye", (0, -330, SIGHT)); g.socket("under", (0, 129, 24.6), up=(0, 0, -1)); g.socket("laser", (0, 129, 24.6), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (-12, 12, -12)); g.socket("stock", (0, -64, 38))
g.extra.update(hidden=["magx"], mid=(0, 60, 46), hold=dict(pos=(.062, .28, -.128), yaw=1.2, pitch=1.0, roll=-1.0))
done(g, ((-105, -300, 190), (0, -330, 125), (-300, -50, 60)))
