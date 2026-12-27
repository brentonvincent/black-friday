"""Restocking Fee - heavy pistol. Theme: the returns desk. A slab of bright steel round a fixed barrel, a short dark slide behind it with a bar code milled into its flanks,
red grips with a coin in them, a rubber stamp under the muzzle, and a desk bell for a magazine floor that you hit with the palm. Half an inch, 7 rounds, slide travels 40 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BORE, SIGHT, RAKE = 68.0, 99.0, 20.0
g = Gun("wpn_heavypistol", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9)))
g.part("slide", (0, 0, BORE)); g.part("mag", (0, -8, -45)); g.part("magx", (0, -8, -45), socket=False); g.part("trigger", (0, 38, 33)); g.part("hammer", (0, -55, 46))
ST, SH, FR, RED = "stainless", "steel_hard", "blued_worn", "resin_red"
D, F = grip_axis(RAKE); f = lambda t, sh=0.0: D * t + F * sh; tilt = Matrix(((1, 0, 0, 0), (0, D[2], D[1], 0), (0, -D[1], D[2], 0), (0, 0, 0, 1)))
SLANT = lambda y0, y1: prism([(y0, 30), (y1, 30), (y1 + 14, 110), (y0 + 14, 110)], -40, 40)                       # the joint between slide and barrel block leans forward

# ------------------------------------------------------------------ slide: short, dark, bar code on both flanks
sl = prism(mirror2([(0, 46.6), (14.2, 46.6), (15.4, 47.8), (15.4, 73.5), (13.4, 79.5), (9.0, 87.4), (0, 87.4)]), -61, 74, "Y")
common(sl, SLANT(-140, 55.2)); common(sl, prism(fillet([(-61, 40), (80, 40), (80, 100), (-53, 100), (-61, 80, 3)]), -30, 30))
cut(sl, cyl((0, -44, BORE), 9.6, 130, seg=32), box2((-8.8, -44, 40), (8.8, 80, 55)), box2((-9.0, 11, 50), (10.2, 80, 84.6)), cyl((0, -20, 51), 5.6, 100, seg=20))
cut(sl, prism(fillet([(12.4, 60, 2), (52, 60, 2), (52, 110), (12.4, 110)]), -3.8, 40))                             # ejection port, right and top
cut(sl, box2((-4.8, -70, 40), (4.8, -51, 62)))                                                                        # room for the hammer
CODE = ((-56.4, 1.7), (-53.2, .9), (-50.3, 2.6), (-46.2, .9), (-43.8, .9), (-40.6, 1.7), (-37.2, .9), (-33.8, 2.6), (-30.0, 1.7), (-27.2, .9))
for s in (-1, 1):
    cut(sl, *[prism([(y - w / 2, 49.4), (y + w / 2, 49.4), (y + w / 2 + 4.6, 75.6), (y - w / 2 + 4.6, 75.6)], s * 14.1, s * 30) for y, w in CODE])
    if s < 0: cut(sl, prism(fillet([(-14, 52, 1.5), (46, 52, 1.5), (49, 69, 1.5), (-11, 69, 1.5)]), s * 14.7, s * 30))      # flat pocket with the name
cut(sl, prism(rrect(0, -9, 18.6, 30, 1.6), 86.2, 100, "Z"))
g.add("slide", sl, SH, bevel=.6, seg=2, tag="slide", uv=1.25)
bp = prism(mirror2([(5.6, 48.4), (11.6, 48.4), (11.6, 72.4), (8.4, 80), (0, 81.4), (0, 64), (5.6, 64)]), -62.0, -59.6, "Y"); cut(bp, cyl((0, -64, BORE + 4), 2.6, 4.0, "Y", 20)); g.add("slide", bp, "steel_bright", bevel=.35, tag="back", uv=1.4); g.add("slide", cyl((0, -61.6, BORE + 4), 2.0, 2.2, "Y", 18, .4), "paint_orange", tag="back", uv=1.2)
pl = prism(rrect(0, -9, 18.2, 29.6, 1.5), 85, 87.9, "Z"); g.add("slide", pl, SH, bevel=.3, tag="plate", uv=1.2); [g.add("slide", bolt((0, y, 87.5), (0, 0, 1), 4.8, .5, "torx"), "steel_dark", share="t4", tag="plate") for y in (-19, 1)]
g.add("slide", box((14.6, 2, 62.4), (3.0, 17, 4.8)), "steel_bright", bevel=.4, tag="extractor")
rs = prism([(-12.4, 86.6), (12.4, 86.6), (11.4, SIGHT), (2.35, SIGHT), (2.35, 93.4), (-2.35, 93.4), (-2.35, SIGHT), (-11.4, SIGHT)], -53, -38, "Y"); cut(rs, prism([(-37.9, 88.0), (-37.9, 101), (-45, 101)], -20, 20)); cut(rs, *[box((0, -53.1, 88.6 + 1.0 * k), (30, .8, .42)) for k in range(4)]); g.add("slide", rs, "steel_dark", bevel=.3, tag="sight", uv=1.5)
for x in (-6.4, 6.4): g.add("slide", cyl((x, -53.12, 95.9), 1.2, .3, "Y", 14), "glow", material="wpn_glow_green", tag="dot")
kn = place(knurl_ring((0, 0, 0), 3.4, 3.0, 12, "Z", .4), (12.0, -45, 91.4), (1, 0, 0)); g.add("slide", kn, "steel_bright", tag="sight"); g.add("slide", bolt((0, -46, 93.2), (0, 0, 1), 3.4, .3, "slot", 12), "steel_bright", tag="sight")

# ------------------------------------------------------------------ barrel block: bright, slab-sided, bevelled like the bow of a boat, gills on both sides
bk = prism(mirror2([(0, 45.8), (12.0, 45.8), (16.6, 50.6), (16.6, 78.6), (10.4, 88.8), (0, 88.8)]), 50, 206, "Y"); cut(bk, SLANT(-140, 55.8)); common(bk, prism(fillet([(40, 45.8), (184, 45.8, 2), (206, 64.2, 2.5), (206, 80, 2), (200, 88.8, 3), (40, 88.8)]), -30, 30))
cut(bk, cyl((0, 40, BORE), 11.4, 180, seg=36))
for s in (-1, 1):
    cut(bk, *[prism(fillet([(163 + 11 * k, 58.5, 1.8), (168.6 + 11 * k, 58.5, 1.8), (175 + 11 * k, 81.5, 1.8), (169.4 + 11 * k, 81.5, 1.8)]), *((9, 30) if s > 0 else (-30, -9))) for k in range(3)])
    cut(bk, prism(fillet([(77, 56, 1.6), (150, 56, 1.6), (155.6, 76.4, 1.6), (82.6, 76.4, 1.6)]), *((15.7, 30) if s > 0 else (-30, -15.7))))
    for y, z in ((73, 52.6), (150, 52.6)): cut(bk, counterbore((s * 16.6, y, z), (s, 0, 0), 5.4, 1.2)); g.add("body", bolt((s * 15.5, y, z), (s, 0, 0), 4.6, .9), "steel_dark", share="bb", tag="bolt")
g.add("body", bk, ST, bevel=.7, seg=2, tag="block", uv=1.2)
rb = prism(fillet([(74, 87), (202, 87), (199.4, 91.4, 1), (74, 91.4, 1)]), -4.6, 4.6); g.add("body", rb, ST, bevel=.5, tag="rib", uv=1.1)
fs = prism(fillet([(180, 90.6), (200, 90.6), (198.6, SIGHT, .5), (195.4, SIGHT, .4)]), -1.95, 1.95); g.add("body", fs, "steel_dark", bevel=.2, tag="sight", uv=1.5); g.add("body", prism([(186.6, 94.2), (195.0, 98.5), (194.2, 98.9), (185.8, 94.6)], -1.25, 1.25), "glow", material="wpn_glow_orange", tag="dot")
g.add("body", lathe([(0, 6.4), (0, 10.6), (188, 10.6), (189.4, 9.6), (189.4, 8.2), (187, 6.9), (180, 6.35)], (0, 12.6, BORE), seg=36, closed=True), "steel_bright", tag="barrel", uv=1.0)
g.add("body", box2((-8.4, 12.8, 55), (9.6, 62, 84.0)), "steel_bright", bevel=.8, tag="hood", uv=1.1)
g.add("body", cyl((0, -20, 51), 4.6, 100, seg=16, ch=.6), "steel_dark", tag="guide", uv=.5)
n = np.array((0, 18.4, -22.0)); n /= np.linalg.norm(n); at = np.array((0, 194.8, 54.9)); up = (0, float(-n[2]), float(n[1]))                  # the stamp on the slanted face
g.add("body", place(prism(rrect(0, 0, 25.0, 23.6, 2.0), -.6, 1.4, "Z"), tuple(at), tuple(n), up), "steel_dark", bevel=.3, tag="stampbase", uv=1.0); g.add("body", place(prism(rrect(0, 0, 23.0, 21.4, 1.4), 1.2, 4.0, "Z"), tuple(at), tuple(n), up), "rubber_red", bevel=.5, tag="stamp", uv=1.4)

# ------------------------------------------------------------------ frame, guard, grip
fr = prism(fillet([(-56, 45.6, 1), (150, 45.6, 1), (152, 41, 1.5), (150, 32, 2), (86, 30, 2), (80, 25, 8), (30, 24, 3), (20, 20, 4), (-14, 26, 4), (-34, 31, 8), (-56, 36.5, 5), (-67, 42.6, 2.5), (-64, 45.6, 1)]), -13.0, 13.0)
cut(fr, box2((-9.0, -50, 39.6), (9.0, 160, 60))); cut(fr, box2((-4.9, -72, 39), (4.9, -49, 60)))
for y in (98, 114, 130): cut(fr, box((0, y, 30.6), (40, 5.2, 8)))
for s in (-1, 1): cut(fr, prism(fillet([(90, 36.4, 1), (146, 36.4, 1), (146, 42.4, 1), (90, 42.4, 1)]), s * 12.3, s * 30))
g.add("body", fr, FR, bevel=.8, seg=2, tag="frame", uv=1.15)
tg = prism(fillet([(22, 26), (22, 8, 2), (30, .5, 6), (66, -2, 5), (79, -1, 4), (81.5, 32, 5), (75, 32, 3), (72, 6.5, 5), (63, 3.4, 5), (33, 5.2, 6), (28, 11, 5), (27, 26)]), -6.0, 6.0); cut(tg, *[box((0, 80.8 + (z - 18) * .075, z), (20, 1.5, 1.1)) for z in np.arange(5, 30, 2.6)]); g.add("body", tg, FR, bevel=1.1, seg=2, tag="guard")
gr = grip(RAKE, [(40, 14.0, 37.0, 11.4), (33, 19.5, 32.0, 11.8), (25, 23.0, 27.6, 12.2), (13, 24.4, 25.4, 12.4), (-1, 25.2, 25.6, 12.5), (-15, 24.4, 27.0, 12.5), (-29, 23.8, 27.8, 12.4), (-43, 24.4, 27.0, 12.3), (-56, 25.6, 27.6, 12.4), (-67, 27.4, 29.8, 12.8), (-73, 28.0, 30.6, 13.0)], n=32)
cut(gr, prism([(-90, -84), (60, -84), (60, -61), (-90, -66)], -40, 40)); w = prism(rrect(0, 0, 21.4, 38.4, 3), -100, 60, "Z"); xform(w, tilt); cut(gr, w, box2((-20, -80, 39.6), (20, 60, 80))); g.add("body", gr, FR, bevel=.8, seg=2, tag="grip", uv=1.1)
P = s_grip(D * 33, D * -65.5, [(0, 14.5, 25.5, 15.0), (.10, 18.6, 23.4, 16.0), (.24, 20.4, 21.0, 16.9), (.42, 20.6, 21.6, 17.2), (.62, 20.0, 23.0, 17.0), (.82, 21.0, 23.2, 16.6), (1, 22.4, 24.4, 16.9)], 2.5, 1.6, soft=9)
g_ = lambda q: np.maximum(P(q), 11.9 - np.abs(q[:, 0])); mold(g, "body", s_and(g_, lambda q: np.maximum((q - D * -62.8) @ -D, (q - D * 31.0) @ D), k=1.2), (-19, -60, -72), (19, 48, 44), RED, vox=.85, tris=3600, tag="panel", uv=1.35)
for s, sd in ((-1, "L"), (1, "R")):
    c = f(8.0, -.8); g.add("body", place(lathe([(-1.5, 0), (-1.5, 7.6), (.45, 7.6), (.9, 7.1), (.9, 6.5), (.5, 6.2), (.5, 0)], axis="Z", seg=30), (s * 16.9, c[1], c[2]), (s, 0, 0)), "brass", tag="coin", share=None, uv=1.6)
    c = f(-49, -1.0); g.add("body", bolt((s * 16.4, c[1], c[2]), (s, 0, 0), 6.0, .7, "slot", 18), "steel_bright", tag="gripscrew", share="gs")
    sv = prism(fillet([(-46, 40.2, 2), (-24, 40.2, 2), (-22, 44.0, 1.5), (-34, 45.0, 2), (-46, 46.2, 2)]), *((13, 16.4) if s > 0 else (-16.4, -13))); cut(sv, *[box((s * 16.6, -43.6 + 2.6 * k, 43), (1.4, 1.1, 14)) for k in range(4)]); g.add("body", sv, "steel_dark", bevel=.5, tag="ctl")
    for y, z in ((38, 33), (-22, 34)): g.add("body", pin((s * 13.0, y, z), (s, 0, 0), 4.0, .35), "steel_bright", share="p4", tag="pin")
g.add("body", prism(fillet([(4, 36.6, 1.5), (32, 36.6, 1.5), (35, 42.4, 1.5), (29, 45.4, 1), (4, 45.4, 1)]), -15.4, -12), "steel_dark", bevel=.5, tag="ctl"); g.add("body", prism(ngon(24.4, 20, 4.8, 6, 0), -16.4, -11), "steel_bright", bevel=.6, tag="ctl")
bt = prism(fillet([(-34, 31.5, 4), (-34, 24, 6), (-46, 27.5, 9), (-68, 41.4, 2.4), (-62, 45.2, 2), (-44, 45.2)]), -9.4, 9.4); g.add("body", bt, FR, bevel=2.6, seg=3, tag="frame", uv=1.0)

# ------------------------------------------------------------------ trigger, hammer
tr = prism(fillet([(34, 36), (42.4, 36), (46, 26, 6), (44.4, 15, 8), (47.6, 5.6, 1.5), (44.4, 4.4, 1.2), (38.0, 12, 7), (36, 24, 6)]), -3.9, 3.9); cut(tr, *[cyl((-10, y, z), 1.55, 20, "X", 14) for y, z in ((40.8, 28.6), (41.4, 23.2), (41.2, 17.8))]); g.add("trigger", tr, "steel_bright", bevel=.8, seg=2, tag="trigger", uv=1.3)
hm = prism(fillet([(-59, 42.5, 1), (-51, 42.5, 1), (-51.4, 52, 3), (-57.5, 60, 4), (-61, 66.4, 4), (-70.4, 68.6, 4), (-73.4, 60.6, 4), (-64.4, 53, 5)]), -4.0, 4.0); cut(hm, cyl((-10, -65.4, 61.0), 3.3, 20, "X", 22), *[box((0, -73.4 + .5 * k, 69.4 - 1.9 * k), (12, 1.6, .75)) for k in range(5)]); g.add("hammer", hm, "steel_bright", bevel=.55, tag="hammer", uv=1.4)

# ------------------------------------------------------------------ magazine with the bell
def magazine(part, ext):
    b = prism(rrect(0, 0, 20.6, 37.2, 3.4), -68 - (4 if ext else 0), 38, "Z"); xform(b, tilt); g.add(part, b, "steel_dark", bevel=.4, tag="mag")
    b = prism(rrect(0, -1.2, 26.6, 58.4, 7.8) if ext else rrect(0, -.6, 25.6, 54, 7), -72.6 - ext, -67.4 - ext, "Z"); xform(b, tilt); g.add(part, b, "steel_dark", bevel=1.0, seg=2, tag="floor", uv=1.1)
    if ext:                                                                 # the extended one: a red sleeve that closes up with the slanted end of the grip, held by two steel pins
        b = prism(rrect(0, -1.2, 25.2, 56.6, 7.2), -67.9 - ext, -50, "Z"); xform(b, tilt); cut(b, prism([(-90, -66.4), (60, -61.4), (60, 40), (-90, 40)], -40, 40)); g.add(part, b, RED, bevel=.9, seg=2, tag="sleeve", uv=1.35)
        for s in (-1, 1):
            for sh in (-18.6, 16.2): g.add(part, place(cyl((0, 0, -.6), 1.7, .9, "Z", 16, .25), (s * 12.6, *f(-63.4 - ext, sh)[1:]), (s, 0, 0)), "steel_bright", tag="pin", share="mpin")
    q = f(-72.4 - ext, -1.0); g.add(part, place(lathe([(0, 0), (0, 16.6), (1.2, 17.4), (2.4, 16.8), (3.0, 15.9), (7.4, 13.8), (10.8, 9.6), (12.4, 4.4), (12.5, 0)], axis="Z", seg=40), tuple(q), tuple(-D), (1, 0, 0)), "chrome", tag="bell", uv=1.1, share="bell"); g.add(part, place(lathe([(11.8, 0), (11.8, 2.4), (15.4, 2.4), (15.9, 3.6), (17.6, 3.6), (18.4, 2.8), (18.6, 0)], axis="Z", seg=22), tuple(q), tuple(-D), (1, 0, 0)), "brass", tag="bell", uv=1.1, share="clapper")
    for i, (x, t) in enumerate(((.9, 43.0), (-.9, 32.0))):
        c = lathe([(0, 0), (0, 6.3), (1.2, 6.8), (2.2, 5.9), (3.6, 6.8), (24, 6.7), (24.01, 6.3), (30, 5.6), (34.6, 3.2), (35.6, 0)], seg=20); rot(c, -4, "X"); g.add(part, move(c, tuple(np.array((x, 0, 0)) + f(t, -17.0))), "brass", tag="round", share="r50")
    for s in (-1, 1): l = prism([(-17, 34), (15, 34), (15, 38), (5, 42.5), (0, 46.5), (-17, 46.5)], *((-9.9, -8.0) if s < 0 else (8.0, 9.9))); xform(l, tilt); g.add(part, l, "steel_dark", bevel=.3, tag="mag")
    for s, sd in ((-1, "L"), (1, "R")): [g.add(part, place(cyl((0, 0, -.2), 2.1, .35, "Z", 14), (s * 10.3, *f(t, 9.0)[1:]), (s, 0, 0)), "brass", tag="hole", share="hole") for t in (-50, -38, -26, -14)]
EXT = 30; magazine("mag", 0); magazine("magx", EXT); LEAN = math.degrees(math.atan2(F[2], F[1]))
for s, sd in ((-1, "L"), (1, "R")): g.text("HOLIDAY RATE", (s * 12.6, *f(-84.0, -1.2)[1:]), sd, 4.0, .24, "white", rot=-LEAN if s < 0 else LEAN, only="sleeve", reach=2)

# ------------------------------------------------------------------ marks
SL, BK, PN = ["slide"], ["block"], ["panel"]
g.text("RESTOCKING FEE", (-15.7, 116.2, 69.0), "L", 5.6, .22, "red", only=BK); g.text("CAL .50   7 PCS   NO RECEIPT NEEDED", (-15.7, 116.2, 60.6), "L", 2.3, .14, "black", only=BK); g.text("RETURNS DESK NO. 4", (15.7, 116.2, 69.4), "R", 4.2, .20, "red", only=BK); g.text("SER. VC-1500-00417", (15.7, 116.2, 61.2), "R", 2.5, .16, "black", only=BK)
g.emboss("wordmark", (-14.7, 17, 60.6), "L", 46, 8.8, .08, "laser", only=SL); g.text("ALL RETURNS 15 PERCENT", (-12.3, 118, 39.4), "L", 2.4, .14, "white", only=["frame"])
g.text("RETURNED", tuple(at + n * 4.0), (tuple(n), (1, 0, 0)), 4.0, -.55, only="stamp", reach=2, spacing=.86); g.text("OPENED BOX", tuple(at + n * 4.0 + np.array(up) * -6.4), (tuple(n), (1, 0, 0)), 2.3, -.45, only="stamp", reach=2)
for s, sd in ((-1, "L"), (1, "R")):
    c = f(8.0, -.8); g.text("15%", (s * 17.4, c[1], c[2]), sd, 4.2, .22, (.03, .018, .008), only="coin", reach=3); g.stipple(on_grip(RAKE, [(-1.6, -17), (-1.6, 16.5), (-12, 17), (-43, 17.5), (-43, -19), (-20, -19.5)]), sd, "diamond", 1.9, .32, only=PN, border=1.3)
g.stipple([(-7.5, 12), (7.5, 12), (8.6, -60), (-8.6, -60)], "F", "lines", 2.0, .30, only="grip"); g.stipple([(-7.5, 8), (7.5, 8), (8.6, -60), (-8.6, -60)], "K", "lines", 2.0, .30, only="grip"); g.stipple([(-4.2, 78), (4.2, 78), (4.2, 178), (-4.2, 178)], "T", "lines", 1.9, .18, only="rib", border=.5); g.stipple([(-6.6, 60.5), (6.6, 60.5), (6.6, 72.0), (-6.6, 72.0)], "T", "lines", 1.6, .16, only="slide", border=.6)
g.wear((0, 206, 70), 40, .7, "rub"); g.wear((0, -46, 84), 34, .30, "rub"); g.wear((-16, -42, 62), 24, .45, "rub"); g.wear((16, -42, 62), 24, .45, "rub"); g.wear((0, 130, 90), 80, .45, "rub"); g.wear((-13, 20, 22), 14, .8, "rub"); g.wear((0, 62, 0), 30, .6, "rub"); g.wear((0, 0, -10), 60, .75, "rub"); g.wear((0, -28, -78), 34, .7, "rub"); g.wear((0, 120, 32), 60, .45, "rub")
g.wear((0, 200, BORE), 34, .95, "soot"); g.wear((15, 176, 70), 26, .8, "soot"); g.wear((-15, 176, 70), 26, .8, "soot"); g.wear((12, 40, 78), 24, .5, "soot"); g.wear((0, -10, -10), 60, .5, "smudge"); g.wear((-16, 40, 60), 50, .4, "smudge"); g.wear((0, 30, -64), 50, .4, "dirt"); g.marks.append(dict(kind="heat", at=(0, 206, BORE), axis=(0, 1, 0), t=(-64, 14), only=["block"], amount=.55))

g.socket("muzzle", (0, 204, BORE)); g.socket("eject", (14, 34, 78), fwd=(1, -.2, .8)); g.socket("sight", (0, -9, 87.9)); g.socket("sight", (0, -9, 87.9), on="slide"); g.socket("iron_eye", (0, -330, SIGHT)); g.socket("under", (0, 114, 31.2), up=(0, 0, -1)); g.socket("laser", (0, 114, 31.2), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (-12, 12, -12)); g.socket("stock", (0, -66, 40))
g.extra.update(hidden=["magx"], mid=(0, 60, 50), hold=dict(pos=(.062, .28, -.135), yaw=1.2, pitch=1.0, roll=-1.0))
done(g, ((-105, -300, 190), (0, -330, 130), (-300, -50, 60)))
