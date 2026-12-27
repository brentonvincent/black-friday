"""Stocking Stuffer - the 9 mm everybody starts with. A plain, honest budget pistol: evergreen polymer frame, black slide with slanted windows,
a price-tag shaped release button. 15 rounds, slide travels 38 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BORE, SIGHT, RAKE = 58.0, 80.2, 20.0
g = Gun("wpn_pistol", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9)))
g.part("slide", (0, 0, BORE)); g.part("mag", (0, -8, -45)); g.part("magx", (0, -8, -45), socket=False); g.part("trigger", (0, 38, 33))
ca, sa = math.cos(math.radians(RAKE)), math.sin(math.radians(RAKE)); D, F = np.array((0, sa, ca)), np.array((0, ca, -sa))      # up along the grip, forward across it

# ------------------------------------------------------------------ slide
sl = prism(mirror2([(0, 44.6), (12.7, 44.6), (12.7, 62.5), (11.4, 67.0), (7.6, 72.6), (0, 72.6)]), -52, 140, "Y")
cut(sl, cyl((0, 20, BORE), 7.7, 140, seg=30), box2((-7.4, -44, 40), (7.4, 132, 50.5)), cyl((0, 40, 49.4), 5.2, 120, seg=20), box2((-8.2, -30, 48), (8.2, 58, 62)))
cut(sl, prism(fillet([(19, 58.5, 1.5), (55, 58.5, 1.5), (55, 90), (19, 90)]), -3.4, 40))                                 # ejection port, right and top
for s in (-1, 1):
    cut(sl, *ribs(-47, -22, 7, 46.8, 66.5, s * 12.7, 1.7, .9, 1.9)); cut(sl, *ribs(99, 117, 5, 46.8, 66.5, s * 12.7, 1.7, .9, 1.9))
    cut(sl, prism(fillet([(62, 51.5, 1.6), (84, 51.5, 1.6), (91, 65, 1.6), (69, 65, 1.6)]), s * 7.0, s * 30))                   # slanted window over the barrel
    cut(sl, prism([(128, 40), (146, 40), (146, 58), (140.2, 58)], s * 10.2, s * 30))
cut(sl, prism([(130, 40), (146, 40), (146, 51)], -30, 30))
cut(sl, prism(rrect(0, -8, 19, 30, 1.5), 71.4, 90, "Z"), *[box((x, 90, 72.7), (.7, 62, 1.0)) for x in (-3.0, -1.5, 0, 1.5, 3.0)])      # seat of the optic cover, glare lines along the top
cut(sl, prism(mirror2([(0, 46), (9.6, 46), (9.6, 61), (8.2, 64.6), (0, 64.6)]), -60, -50.8, "Y"))
g.add("slide", sl, "steel_worn", bevel=.55, seg=2, tag="slide", uv=1.2)
bp = prism(mirror2([(0, 46.3), (9.3, 46.3), (9.3, 60.9), (8.0, 64.3), (0, 64.3)]), -52.4, -49.5, "Y"); cut(bp, cyl((0, -54, 56.4), 2.3, 3.2, "Y", 20), box((0, -52.6, 49.6), (9, 1.4, 1.2))); g.add("slide", bp, "polymer", bevel=.4, seg=2, tag="back", uv=1.2); g.add("slide", cyl((0, -51.9, 56.4), 1.9, 2, "Y", 18, .4), "paint_orange", tag="back", uv=1.2)
pl = prism(rrect(0, -8, 18.6, 29.6, 1.4), 70, 72.8, "Z"); g.add("slide", pl, "steel_dark", bevel=.3, tag="plate", uv=1.2)
for y in (-18, 2): g.add("slide", bolt((0, y, 72.4), (0, 0, 1), 4.6, .5, "torx"), "steel_dark", share="t4", tag="plate")
g.add("slide", box((11.9, 9, 60.6), (3.0, 17, 4.6)), "steel_bright", bevel=.4, tag="extractor")
rs = prism([(-10.6, 72.2), (10.6, 72.2), (9.8, SIGHT), (2.1, SIGHT), (2.1, 76.4), (-2.1, 76.4), (-2.1, SIGHT), (-9.8, SIGHT)], -46, -35, "Y"); cut(rs, prism([(-34.9, 72.4), (-34.9, 82), (-40, 82)], -20, 20), *[box((0, -46.1, 73.6 + .95 * k), (30, .8, .42)) for k in range(2)]); g.add("slide", rs, "steel_dark", bevel=.3, tag="sight", uv=1.4)
fs = prism([(124, 72.2), (135, 72.2), (131.5, SIGHT), (126.4, SIGHT)], -1.7, 1.7); g.add("slide", fs, "steel_dark", bevel=.25, tag="sight", uv=1.4)
for x in (-6.0, 6.0): g.add("slide", cyl((x, -46.12, 77.6), 1.15, .3, "Y", 14), "glow", material="wpn_glow_green", tag="dot")
g.add("slide", cyl((0, 124.9, 77.7), 1.2, .5, "Y", 14), "glow", material="wpn_glow_orange", tag="dot")

# ------------------------------------------------------------------ barrel and spring guide (stay with the frame)
g.add("body", lathe([(0, 0), (0, 7.3), (112, 7.3), (113, 6.7), (119, 6.7), (119, 7.9), (120, 8.3), (127, 8.3), (128, 7.5), (128, 4.9), (126.8, 4.5), (100, 4.5), (100, 0)], (0, 20, BORE), seg=30), "steel_bright", tag="barrel")
g.add("body", box2((-6.6, 19, 52), (7.4, 52, 65.6)), "steel_bright", bevel=.6, tag="barrel")
g.add("body", cyl((0, 40, 49.4), 4.4, 96, seg=16, ch=.6), "steel_dark", tag="guide", uv=.6)

# ------------------------------------------------------------------ frame
fr = prism(fillet([(-47, 44, 1), (118, 44, 1), (120, 40, 1.5), (118, 31, 2), (80, 28.5, 2), (74, 24, 8), (30, 24, 3), (20, 20, 4), (-14, 26, 4), (-34, 30, 8), (-46, 36.5, 3), (-50, 41, 2.5)]), -11.9, 11.9)
cut(fr, box2((-7.6, -60, 38.6), (7.6, 130, 60)))
for y in (88, 104): cut(fr, box((0, y, 28), (40, 5.2, 8)))
for s in (-1, 1): cut(fr, prism(fillet([(84, 34.6, 1), (113, 34.6, 1), (113, 40.4, 1), (84, 40.4, 1)]), s * 11.3, s * 30)); cut(fr, *[prism(stadium(6 + 2.6 * k, 30.5, 8.4 + 2.6 * k, 36.5, .55), s * 11.4, s * 30) for k in range(5)]) if s < 0 else None      # serial plate, thumb rest
g.add("body", fr, "polymer_green", bevel=.8, seg=2, tag="frame", uv=1.05)
tg = prism(fillet([(22, 26), (22, 8, 2), (30, 1.5, 6), (64, -1.5, 7), (74, 5, 6), (79, 31, 6), (73.5, 31, 3), (69, 8, 5), (62, 3.6, 5), (33, 5.4, 6), (28, 11, 5), (27, 26)]), -5.8, 5.8); cut(tg, *[box((0, 78.6 + (z - 18) * .19, z), (20, 1.4, 1.1)) for z in np.arange(9, 30, 2.6)]); g.add("body", tg, "polymer_green", bevel=1.1, seg=2, tag="frame")
gr = grip(RAKE, [(40, 13.5, 36.0, 11.6), (33, 19.0, 31.0, 12.4), (25, 22.6, 26.6, 13.8), (13, 23.8, 24.4, 15.0), (-1, 24.6, 24.6, 15.5), (-15, 23.8, 26.0, 15.6), (-29, 23.2, 26.8, 15.4), (-43, 23.8, 26.0, 15.1), (-56, 25.0, 26.6, 15.4), (-67, 27.4, 29.6, 16.6), (-74, 28.4, 30.8, 17.0)], n=32)
cut(gr, prism([(-90, -84), (60, -84), (60, -62), (-90, -66.5)], -40, 40)); w = prism(rrect(0, 0, 23.4, 35, 3), -100, 60, "Z"); rot(w, -RAKE, "X"); cut(gr, w, box2((-20, -80, 38.6), (20, 60, 80)))
g.add("body", gr, "polymer_green", bevel=1.0, seg=2, tag="grip", uv=1.15)
g.add("body", prism(fillet([(8, 36, 1.5), (34, 36, 1.5), (36, 40.6, 1.5), (30, 42.4, 1), (8, 42.4, 1)]), -13.6, -11), "steel_dark", bevel=.5, tag="ctl"); g.add("body", prism(fillet([(48, 33.5, 1.5), (60, 33.5, 1.5), (60, 38, 1.5), (48, 38, 1.5)]), -13.0, 13.0), "steel_dark", bevel=.5, tag="ctl")
rel = prism(fillet([(19, 17, 1), (26, 17, 1), (29, 20.5, 1), (26, 24, 1), (19, 24, 1)]), -16.2, -11); g.add("body", rel, "steel_dark", bevel=.6, tag="ctl")
for y, z in ((38, 33), (-20, 33)): g.add("body", pin((-11.9, y, z), (-1, 0, 0), 3.4, .3), "steel_dark", share="p3", tag="pin"); g.add("body", pin((11.9, y, z), (1, 0, 0), 3.4, .3), "steel_dark", share="p3", tag="pin")
tr = prism(fillet([(35, 36), (42, 36), (45.5, 26, 6), (43.6, 16, 7), (47, 6.5, 1.5), (44, 5.4, 1.2), (38.4, 13, 7), (37, 24, 6)]), -3.4, 3.4); g.add("trigger", tr, "polymer", bevel=.8, seg=2, tag="trigger")
g.add("trigger", prism(fillet([(41, 30), (45.4, 27, 5), (43.2, 16.5, 6), (45.4, 10.5, 1), (42, 11), (40.5, 18)]), -1.1, 1.1), "steel_dark", bevel=.3, tag="trigger")

# ------------------------------------------------------------------ magazines
def magazine(part, ext):
    f = lambda t, sh=0.0: D * t + F * sh; b = prism(rrect(0, 0, 21.6, 33.2, 3.2), -66 - ext, 37, "Z"); rot(b, -RAKE, "X"); g.add(part, b, "steel_dark", bevel=.4, tag="mag")
    p = prism(fillet([(-19.5, -10, 2), (22, -10, 3), (23, -1.5, 1), (20, 0, 1), (-19.5, 0, 1)]), -14.4, 14.4); xform(p, Matrix(((1, 0, 0, 0), (0, ca, sa, 0), (0, -sa, ca, 0), (0, 0, 0, 1)))); q = f(-64 - ext); move(p, tuple(q)); g.add(part, p, "polymer", bevel=1.6, seg=2, tag="mag")
    if ext: e = prism(rrect(0, 0, 27, 40, 5), -66 - ext, -63.5, "Z"); rot(e, -RAKE, "X"); g.add(part, e, "polymer", bevel=1.0, tag="mag")
    for i, (x, t) in enumerate(((2.6, 40.5), (-2.8, 34))):
        c = lathe([(0, 0), (0, 4.6), (1, 4.9), (1.8, 4.3), (3, 4.9), (19, 4.8), (19.01, 4.4), (24, 3.6), (27.6, 1.8), (28.4, 0)], (0, 0, 0), seg=16); rot(c, -4, "X"); g.add(part, move(c, tuple(np.array((x, 0, 0)) + f(t, -15.5))), "brass", tag="round", share="r9")
    for s in (-1, 1): l = prism([(-15, 33), (14, 33), (14, 36.5), (4, 39.5), (0, 42.5), (-15, 42.5)], *((-9.9, -8.2) if s < 0 else (8.2, 9.9))); xform(l, Matrix(((1, 0, 0, 0), (0, ca, sa, 0), (0, -sa, ca, 0), (0, 0, 0, 1)))); g.add(part, l, "steel_dark", bevel=.3, tag="mag")
magazine("mag", 0); magazine("magx", 30)

# ------------------------------------------------------------------ markings
SL, FR, GR = ["slide"], ["frame"], ["grip"]
g.text("STOCKING STUFFER", (-12.7, 19.5, 61.0), "L", 3.6, .05, "laser", only=SL); g.text("9 MM   15 PCS   ONE SIZE FITS ALL", (-12.7, 19.5, 55.0), "L", 1.9, .05, "laser", only=SL); g.emboss("wordmark", (12.7, 4, 52.6), "R", 42, 8, .05, "laser", only=SL)
g.text("SER. VC-0900-20417", (-11.3, 98.5, 37.5), "L", 2.3, .14, "laser", only=FR); g.text("BATTERIES NOT INCLUDED", (11.3, 98.5, 37.5), "R", 1.75, .12, "laser", only=FR); g.label("inspected", (-11.9, 67, 36.4), "L", 9, 9, -10, only=FR)
for s, sd in ((-1, "L"), (1, "R")):
    g.stipple(on_grip(RAKE, [(18, -15), (20, 6), (12, 14.5), (-12, 15), (-60, 15.5), (-60, -17), (-20, -17.5), (6, -16)]), sd, "hexes", 2.7, .32, only=GR); g.label("tag", tuple((D * 25.5 + F * -2.5 + np.array((s * 14.0, 0, 0)))), sd, 9.5, 9.5, 0, reach=3, wear=.3, only=GR)
for sd in ("K", "F"): g.stipple([(-8.5, 11), (8.5, 11), (9.5, -57), (-9.5, -57)], sd, "lines", 2.2, .34, only=GR)
g.wear((0, 128, 60), 34, .85); g.wear((0, -40, 72), 24, .4); g.wear((0, 60, 72), 60, .35); g.wear((-13, -34, 57), 16, .5); g.wear((13, -34, 57), 16, .45); g.wear((-13, 108, 57), 14, .45); g.wear((13, 108, 57), 14, .45); g.wear((0, 146, BORE), 20, .9, "soot"); g.wear((12, 40, 66), 18, .5, "soot")
g.wear((0, -10, -10), 60, .55, "smudge"); g.wear((-16, 0, -20), 34, .5); g.wear((16, 0, -20), 34, .5); g.wear((-14, 22, 20), 12, .8); g.wear((0, 30, -64), 50, .35, "dirt"); g.wear((0, 78, 18), 18, .5)

g.socket("muzzle", (0, 148, BORE)); g.socket("suppressor", (0, 140, BORE)); g.socket("eject", (13, 36, 66), fwd=(1, -.2, .7)); g.socket("sight", (0, -8, 72.8)); g.socket("sight", (0, -8, 72.8), on="slide"); g.socket("iron_eye", (0, -330, SIGHT))
g.socket("under", (0, 96, 29.4), up=(0, 0, -1)); g.socket("laser", (0, 96, 29.4), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (-12, 12, -12)); g.socket("stock", (0, -48, 36))
g.extra.update(hidden=["magx"], mid=(0, 30, 45), hold=dict(pos=(.062, .28, -.128), yaw=1.2, pitch=1.0, roll=-1.0))
g.finish()
