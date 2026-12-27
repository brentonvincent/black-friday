"""Three for Two - burst pistol. Theme: the oldest offer in retail. Everything comes in threes: three windows in the long slide (PAY, PAY, FREE), three holes and three slots in the block at the muzzle, three rounds per click.
Satin nickel slide on a black steel frame, stubby front grip on a hinge. 18 rounds. The slide travels 40 mm and leaves the muzzle block standing, so the barrel shows in the gap with every shot."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *

BORE, TOP, SIGHT, RAKE, HW = 60.0, 79.0, 87.4, 17.0, 14.2
g = Gun("wpn_burst", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9)))
g.part("slide", (0, 0, BORE)); g.part("mag", (0, -8, -45)); g.part("magx", (0, -8, -45), socket=False); g.part("trigger", (0, 40, 34))
D, F = grip_axis(RAKE); ca, sa = math.cos(math.radians(RAKE)), math.sin(math.radians(RAKE)); LEAN = Matrix(((1, 0, 0, 0), (0, ca, sa, 0), (0, -sa, ca, 0), (0, 0, 0, 1)))
NI, FRM, SD, BR = "nickel", "alu_hard", "steel_hard", "steel_bright"

# ------------------------------------------------------------------ slide: a high block at the back, a long lower middle with three windows
def shell(top, hw=HW, low=45.0): return mirror2([(0, low), (hw, low), (hw, 65.5), (hw - 1.9, 72.0), (9.4, top), (0, top)])
sl = prism(shell(TOP), -58, -27.5, "Y"); mid = prism(shell(75.6), -30, 131, "Y"); join(sl, mid)
cut(sl, cyl((0, 20, BORE), 8.9, 140, seg=32), box2((-8.6, -46, 40), (8.6, 126, 51.4)), cyl((0, 40, 50.6), 5.7, 120, seg=20), box2((-9.0, -34, 48), (9.0, 66, 65)))
cut(sl, prism(fillet([(27, 60.5, 1.5), (65, 60.5, 1.5), (65, 95), (27, 95)]), -4.2, 40))                                # ejection port, right and top
WIN = [[(73 + 19.6 * k, 50.6, 1.5), (85.6 + 19.6 * k, 50.6, 1.5), (91.4 + 19.6 * k, 68, 1.5), (78.8 + 19.6 * k, 68, 1.5)] for k in range(3)]
for s in (-1, 1):
    cut(sl, *ribs(-55.5, -31, 5, 43, 69, s * HW, 2.5, 1.25, 2.6))                                                       # five broad grips at the back
    for w in WIN: cut(sl, prism(fillet(w), s * 7.6, s * 30))
    cut(sl, prism([(120.5, 40), (140, 40), (140, 58), (131.2, 58)], s * 11.4, s * 30))
cut(sl, prism([(-62, 45), (-53.6, 45), (-60.5, 80), (-62, 80)], -20, 20)); cut(sl, prism(mirror2([(0, 46.6), (10.4, 46.6), (10.4, 63), (8.6, 68), (0, 68)]), -70, -55.6, "Y"))
cut(sl, prism(rrect(0, -2, 19.6, 46, 1.6), 74.2, 90, "Z"), *[box((x, 98, 75.8), (.9, 58, 1.3)) for x in (-6, -3, 0, 3, 6)])          # seat of the optic cover, lines against glare
g.add("slide", sl, NI, bevel=.6, seg=2, tag="slide", uv=1.2)
bp = prism(mirror2([(0, 46.9), (10.1, 46.9), (10.1, 62.9), (8.4, 67.7), (0, 67.7)]), -57.8, -54.5, "Y"); cut(bp, box((0, -58, 49.8), (10, 1.6, 1.3)), *[cyl((x, -60, 60.5), 2.0, 3.2, "Y", 16) for x in (-5.4, 0, 5.4)]); g.add("slide", bp, "polymer", bevel=.4, seg=2, tag="back", uv=1.2)
for k, x in enumerate((-5.4, 0, 5.4)): g.add("slide", cyl((x, -57.2, 60.5), 1.6, 2, "Y", 16, .35), "paint_orange" if k == 2 else "paint_white", tag="back", uv=1.3)      # three pins, the third one is free
pl = prism(rrect(0, -2, 19.2, 45.4, 1.5), 73, 75.8, "Z"); g.add("slide", pl, SD, bevel=.3, tag="plate", uv=1.2)
for y in (-19, 15): g.add("slide", bolt((0, y, 75.4), (0, 0, 1), 4.6, .5, "torx"), SD, share="t4", tag="plate")
g.add("slide", box((13.2, 18, 60.4), (3.2, 17, 5.0)), BR, bevel=.4, tag="extractor")
for s, k in ((-1, 0), (1, 2)):                                                                                         # the third window, read from left to right on either side, wears an orange frame
    o = [(q[0], q[1]) for q in WIN[k]]; f = prism(inset(o, .05), 12.2, 13.3); cut(f, prism(inset(o, 1.5), 8, 20)); g.add("slide", on_side(s, f), "paint_orange", bevel=.15, tag="free", uv=1.3)
rs = prism([(-11.4, 78.6), (11.4, 78.6), (10.6, SIGHT), (2.3, SIGHT), (2.3, 83.2), (-2.3, 83.2), (-2.3, SIGHT), (-10.6, SIGHT)], -52, -38, "Y"); cut(rs, prism([(-37.9, 79), (-37.9, 90), (-45, 90)], -20, 20), *[box((0, -52.1, 80.0 + .95 * k), (30, .8, .42)) for k in range(3)]); g.add("slide", rs, SD, bevel=.3, tag="sight", uv=1.4)
for x in (-6.4, 6.4): g.add("slide", cyl((x, -52.12, 84.7), 1.2, .3, "Y", 14), "glow", material="wpn_glow_green", tag="dot")

# ------------------------------------------------------------------ barrel, spring guide, muzzle block (they stay with the frame)
g.add("body", lathe([(0, 0), (0, 8.4), (114, 8.4), (114, 0)], (0, 20, BORE), seg=32), BR, tag="barrel", uv=1.1)
g.add("body", box2((-7.8, 26, 53), (8.6, 63, 68.6)), BR, bevel=.6, tag="barrel"); g.add("body", cyl((0, 40, 50.6), 4.7, 92, seg=16, ch=.6), SD, tag="guide", uv=.6)
co = prism(shell(TOP, HW + .5), 132.6, 184, "Y"); cut(co, cyl((0, 120, BORE), 5.4, 80, seg=24), lathe([(0, 0), (0, 5.4), (4.4, 9.6), (9, 9.6), (9, 0)], (0, 179.8, BORE), seg=30))
cut(co, *[cyl((-30, 145.5 + 13.2 * k, 61.5), 3.7, 60, "X", 18) for k in range(3)], *[prism(rrect(0, 145.5 + 13.2 * k, 13, 4.6, 1.4), BORE + 3, 100, "Z") for k in range(3)])
cut(co, prism([(186, 40), (186, 56), (177.5, 40)], -30, 30)); g.add("body", co, NI, bevel=.7, seg=2, tag="comp", uv=1.15)
fs = prism([(166, 78.4), (178.6, 78.4), (176.2, SIGHT), (170.6, SIGHT)], -1.8, 1.8); g.add("body", fs, SD, bevel=.25, tag="sight", uv=1.4); g.add("body", cyl((0, 168.6, 84.8), 1.25, .8, "Y", 14), "glow", material="wpn_glow_orange", tag="dot")

# ------------------------------------------------------------------ frame
fr = prism(fillet([(-48, 45, 1), (180, 45, 1), (182.4, 41, 2), (180, 34.4, 2.5), (98, 31, 2), (84, 28, 3), (78, 25, 6), (32, 25, 3), (22, 21, 4), (-13, 27, 4), (-34, 31, 8), (-46, 37, 3), (-51, 42, 2.5)]), -12.9, 12.9); cut(fr, box2((-8.2, -60, 39.6), (8.2, 150, 60)))
bk = box2((-8.4, -50.5, 38), (8.4, -36, 44.6)); cut(bk, box((0, -50.5, 42.2), (9, 1.6, 1.2))); g.add("body", bk, SD, bevel=.5, tag="block")                      # closes the frame below the slide: seen whenever he aims
for y in (150, 162, 174): cut(fr, box((0, y, 32.4), (40, 5.2, 7)))
for s in (-1, 1): cut(fr, prism(fillet([(90, 34.6, 1.2), (134, 35.6, 1.2), (134, 42, 1.2), (90, 42, 1.2)]), s * 12.2, s * 30))
cut(fr, *[prism(stadium(4 + 2.8 * k, 31.5, 6.6 + 2.8 * k, 38, .6), -30, -12.3) for k in range(5)]); g.add("body", fr, FRM, bevel=.8, seg=2, tag="frame", uv=1.05)
tg = prism(fillet([(23, 27), (23, 8, 2), (31, .5, 6), (64, -3, 5), (76, 0, 5), (83, 31, 6), (77.4, 31, 3), (71.4, 6.4, 4), (62, 2.6, 4), (34, 5.2, 6), (29, 11, 5), (28, 27)]), -6.2, 6.2); cut(tg, *[box((0, 78.2 + (z - 10) * .235, z), (20, 1.5, 1.2)) for z in np.arange(4, 27, 2.8)]); g.add("body", tg, FRM, bevel=1.1, seg=2, tag="frame")
TAB = [(41, 14, 37.4, 12.6), (33, 19.5, 31.8, 13.2), (25, 22.8, 27.2, 14.2), (13, 23.8, 25, 15.1), (-1, 24.6, 25.2, 15.6), (-15, 24, 26.4, 15.7), (-29, 23.6, 27.2, 15.5), (-43, 24, 26.6, 15.3), (-56, 25.2, 27.2, 15.7), (-67, 28, 30.4, 17.4), (-75, 29.4, 32, 18.2)]
gr = grip(RAKE, TAB, 3.1, 32); cut(gr, prism([(-90, -86), (60, -86), (60, -64), (-90, -68)], -40, 40)); w = prism(rrect(0, 0, 24.0, 35.6, 3), -100, 60, "Z"); rot(w, -RAKE, "X"); cut(gr, w, box2((-20, -80, 39.6), (20, 60, 80))); g.add("body", gr, FRM, bevel=1.0, seg=2, tag="grip", uv=1.0)
for s in (-1, 1):                                                                                                      # rubber side panels with a screw at each end
    pn = grip(RAKE, [(t, a, b, h + 1.5) for t, a, b, h in TAB], 3.1, 32); common(pn, prism(fillet([(y, z, 4) for y, z in on_grip(RAKE, [(20, -15), (22, 6), (13, 14.5), (-59, 15.5), (-62, -17), (6, -18)])]), 8, 40)) if s > 0 else common(pn, prism(fillet([(y, z, 4) for y, z in on_grip(RAKE, [(20, -15), (22, 6), (13, 14.5), (-59, 15.5), (-62, -17), (6, -18)])]), -40, -8)); g.add("body", pn, "rubber", bevel=.6, tag="panel", uv=1.15)
    for t, f in ((11, -1), (-52, 0)): p = D * t + F * f; g.add("body", bolt((s * (16.2 if t > 0 else 16.9), p[1], p[2]), (s, 0, 0), 6.4, 1.0, "slot"), BR, share="gs", tag="screw", uv=1.2)
fl = prism(rrect(0, 0, 37, 63, 9), -76.5, -69, "Z"); fw = prism(rrect(0, 0, 25, 36.6, 3), -100, 0, "Z"); cut(fl, fw); rot(fl, -RAKE, "X"); g.add("body", fl, SD, bevel=1.0, seg=2, tag="well")

# controls
g.add("body", prism(fillet([(8, 36.5, 1.5), (36, 36.5, 1.5), (38, 41.4, 1.5), (31, 43.6, 1), (8, 43.6, 1)]), -14.9, -12), "steel", bevel=.5, tag="ctl"); g.add("body", prism(fillet([(52, 34, 1.5), (64, 34, 1.5), (64, 38.6, 1.5), (52, 38.6, 1.5)]), -14.0, 14.0), "steel", bevel=.5, tag="ctl")
rel = prism(fillet([(20, 17, 1), (27, 17, 1), (30, 20.5, 1), (27, 24, 1), (20, 24, 1)]), -17.4, -12); g.add("body", rel, "steel", bevel=.6, tag="ctl")
g.add("body", place(knob((0, 0, 0), 6.6, 3.0, 12, "Z", .5), (-12.4, -24, 37), (-1, 0, 0)), "steel", tag="ctl", uv=1.2); lv = prism(stadium(-24, 37, -11.5, 40.6, 2.2), -17.0, -15.0); g.add("body", lv, "steel", bevel=.5, tag="ctl", uv=1.2)
for y, z in ((40, 34), (-36, 37)): g.add("body", pin((-12.9, y, z), (-1, 0, 0), 3.6, .35), "steel", share="p3", tag="pin") if y > 0 else None; g.add("body", pin((12.9, y, z), (1, 0, 0), 3.6, .35), "steel", share="p3", tag="pin")
tr = prism(fillet([(36, 37), (44, 37), (46.6, 27, 6), (46.0, 7.0, 1.5), (42.4, 5.4, 1.2), (39.6, 14, 7), (38.4, 25, 6)]), -3.6, 3.6); g.add("trigger", tr, "paint_orange", bevel=.8, seg=2, tag="trigger")

# ------------------------------------------------------------------ front grip on its hinge
hb = prism(fillet([(94, 34), (134, 34), (131, 25, 3), (124, 17.5, 5), (103, 17.5, 5), (97, 25, 3)]), -7.4, 7.4); g.add("body", hb, SD, bevel=.8, seg=2, tag="hinge")
g.add("body", cyl((-11.4, 113, 24.4), 6.8, 22.8, "X", 24, .7), "steel", tag="hinge", uv=1.1); g.add("body", bolt((11.4, 113, 24.4), (1, 0, 0), 7.4, 1.6, "hex"), SD, tag="hinge"); g.add("body", cyl((-13.6, 113, 24.4), 3.7, 3, "X", 18, .7), "paint_orange", tag="hinge", uv=1.3)
fg = s_grip((0, 113.4, 19), (0, 105.4, -47), [(0, 11.6, 12, 10.4), (.10, 11.4, 12, 10.8), (.22, 12.8, 12.6, 11.6), (.35, 10.9, 12.4, 11.8), (.48, 12.9, 12.4, 11.8), (.61, 11.0, 12.2, 11.6), (.74, 12.9, 12.4, 11.4), (.88, 12.0, 12.8, 11.6), (1, 13.4, 13.6, 12.4)], 2.7, 3.2, soft=9)
mold(g, "body", s_sub(fg, s_cyl((-20, 113, 24.4), (20, 113, 24.4), 7.6, .3), k=.8), (-15, 88, -52), (15, 130, 21), "rubber", vox=.8, tris=1700, tag="fore", uv=1.05)
g.add("body", place(cyl((0, 0, -1), 9.4, 2.2, "Z", 24, .6), (0, 105.2, -47.6), (0, -.12, -1)), SD, tag="fore"); g.add("body", bolt((0, 105, -48.6), (0, -.12, -1), 6, .6, "slot"), BR, tag="screw")

# ------------------------------------------------------------------ magazines
def magazine(part, ext):
    f = lambda t, sh=0.0: D * t + F * sh; b = prism(rrect(0, 0, 22.4, 34, 3.2), -79 - ext, 38, "Z"); cut(b, *[cyl((-30, -14.5, -52 + 13 * k), 1.6, 60, "X", 10) for k in range(5)]); rot(b, -RAKE, "X"); g.add(part, b, "steel", bevel=.4, tag="mag")
    p = prism(fillet([(-21, -14, 3), (24, -14, 4), (25.5, -2, 1.5), (22, 0, 1), (-21, 0, 1)]), -15.4, 15.4); cut(p, *[box((0, 26, -11 + 3.2 * k), (40, 3, 1.4)) for k in range(3)]); xform(p, LEAN); move(p, tuple(f(-77.5 - ext))); g.add(part, p, "plastic_orange", bevel=1.8, seg=2, tag="pad", uv=1.1)
    if ext: e = prism(rrect(0, 0, 28, 41, 5), -78.5 - ext, -77.5, "Z"); rot(e, -RAKE, "X"); g.add(part, e, "polymer", bevel=1.0, tag="mag")
    for i, (x, t) in enumerate(((2.8, 41.5), (-3.0, 35))):
        c = lathe([(0, 0), (0, 4.6), (1, 4.9), (1.8, 4.3), (3, 4.9), (19, 4.8), (19.01, 4.4)], (0, 0, 0), seg=16); d = lathe([(19, 4.4), (24, 3.6), (27.6, 1.8), (28.4, 0)], (0, 0, 0), seg=16)
        for o, m, k in ((c, "brass", "r9c"), (d, "copper", "r9t")): rot(o, -4, "X"); g.add(part, move(o, tuple(np.array((x, 0, 0)) + f(t, -15.5))), m, tag="round", share=k)
    for s in (-1, 1): l = prism([(-15, 34), (14, 34), (14, 37.5), (4, 40.5), (0, 43.5), (-15, 43.5)], *((-10.2, -8.5) if s < 0 else (8.5, 10.2))); xform(l, LEAN); g.add(part, l, "steel", bevel=.3, tag="mag")
magazine("mag", 0); magazine("magx", 32)

# ------------------------------------------------------------------ markings and wear
SL, FR = ["slide"], ["frame"]
for k, (l, r) in enumerate((("FREE", "PAY"), ("PAY", "PAY"), ("PAY", "FREE"))): g.text(l, (-HW, 79.6 + 19.6 * k, 47.9), "L", 2.4, .1, "orange" if l == "FREE" else "laser", only=SL); g.text(r, (HW, 79.6 + 19.6 * k, 47.9), "R", 2.4, .1, "orange" if r == "FREE" else "laser", only=SL)
g.label("three_for_two", (-HW, 45, 56.4), "L", 42, 17.6, -1.5, reach=3, wear=.42, only=SL); g.text("THREE FOR TWO", (-HW, -1.5, 61.0), "L", 3.9, .06, "laser", only=SL); g.text("9 MM   18 PCS   BURST OF 3", (-HW, -1.5, 55.6), "L", 1.9, .05, "laser", only=SL); g.text("LIMIT ONE BURST PER CLICK", (-HW, -1.5, 51.4), "L", 1.7, .05, "laser", only=SL)
g.emboss("wordmark", (HW, 0, 55.0), "R", 44, 8.4, .06, "laser", only=SL); g.text("THIRD ROUND OF EQUAL OR LESSER VALUE", (HW, 40, 48.6), "R", 1.75, .05, "laser", only=SL)
g.text("SER. VC-0302-11270", (-12.2, 112, 37.4), "L", 2.5, .14, "laser", only=FR); g.text("OFFER ENDS WITH THE MAGAZINE", (12.2, 112, 37.4), "R", 1.9, .12, "laser", only=FR); g.text("1", (-12.9, -33.5, 36), "L", 2.4, .12, "white", only=FR); g.text("3", (-12.9, -8.0, 33.0), "L", 2.6, .12, "orange", only=FR)
for s, sd in ((-1, "L"), (1, "R")): g.stipple(on_grip(RAKE, [(17, -13), (19, 5), (11, 12.5), (-56, 13.5), (-58, -15), (4, -16)]), sd, "diamond", 2.6, .36, only=["panel"]); g.stipple([(120, 14), (96, 14), (90, -44), (122, -44)], sd, "lines", 2.4, .3, only=["fore"])
for sd in ("K", "F"): g.stipple([(-9, 11), (9, 11), (9.5, -58), (-9.5, -58)], sd, "lines", 2.4, .34, only=["grip"])
g.wear((0, 184, 64), 26, .8); g.wear((0, -44, 79), 26, .6); g.wear((0, 100, 75), 60, .5); g.wear((-14, -42, 57), 18, .8); g.wear((14, -42, 57), 18, .8); g.wear((0, 190, BORE), 24, 1.0, "soot"); g.wear((0, 160, 80), 22, .8, "soot"); g.wear((12, 50, 68), 20, .6, "soot"); g.wear((14, 0, 60), 26, .5, "brass")
g.wear((0, -10, -10), 60, .5, "smudge"); g.wear((-14, 24, 20), 12, .8); g.wear((0, 30, -66), 50, .35, "dirt"); g.wear((0, 78, 14), 18, .6); g.wear((-14, 22, 40), 16, .8); g.wear((0, 113, 20), 24, .7)

g.socket("muzzle", (0, 185, BORE)); g.socket("suppressor", (0, 183.5, BORE)); g.socket("eject", (14.6, 46, 67), fwd=(1, -.2, .7)); g.socket("sight", (0, -2, 75.8)); g.socket("sight", (0, -2, 75.8), on="slide"); g.socket("iron_eye", (0, -330, SIGHT))
g.socket("under", (0, 173, 33.6), up=(0, 0, -1)); g.socket("laser", (0, 173, 33.6), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 109.4, -14), up=(0, .12, 1)); g.socket("stock", (0, -48, 36))
g.extra.update(hidden=["magx"], mid=(0, 60, 40), hold=dict(pos=(.062, .28, -.128), yaw=1.2, pitch=1.0, roll=-1.0))
done(g, cams=((-105, -300, 190), (0, -330, 100)))
