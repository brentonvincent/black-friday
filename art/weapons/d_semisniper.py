"""Next Day - automatic sniper rifle: the second shot is there before the first one has been signed for. Theme: the courier who drives all night. One long housing in the night blue of his van with slots that
lean forward like speed lines, silver reflective tape, a padded envelope strapped to the stock for a cheek, a shipping label on the magazine, and on the brake what he does at your door: knock, knock. 10 rounds, own 6x scope."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BZ, TOP, SC = 66.0, 88.0, 135.0                                         # bore, top of the housing, axis of the scope
g = Gun("wpn_semisniper")
g.part("bolt", (0, 60, BZ)); g.part("mag", (0, 114, 34)); g.part("magx", (0, 114, 34), socket=False); g.part("trigger", (0, 40, 28)); g.part("scope8", (0, 70, TOP + RAIL_H))
NB, BK, AL, SD, SB, PO, RU = "van_blue", "steel_hard", "alu_hard", "steel_dark", "steel_bright", "polymer_hard", "rubber"

# ------------------------------------------------------------------ the housing, one piece from the stock to far out over the barrel
OCT = lambda o=0.0: sym([(0, 49.0 + o), (11.5 - .4 * o, 49.0 + o), (18.0 - o, 56 + .4 * o), (18.0 - o, 79.5 - .4 * o), (10.8 - .4 * o, TOP - o), (0, TOP - o)])
up = prism(fillet([(x, z, 1.4) for x, z in OCT()]), -64, 472, "Y"); common(up, prism([(-70, 40), (462, 40), (474, 60), (474, 95), (-70, 95)], -40, 40))
cut(up, prism(OCT(4.4), 168, 480, "Y"), cyl((0, -70, BZ), 12.4, 250, seg=30)); X0 = 206.0; SL = []
for k in range(6): w = 13 + 4.2 * k; SL.append((X0, X0 + w)); X0 += w + 11.5
for a, b in SL: cut(up, prism(fillet([(a, 57.5, 3), (b, 57.5, 3), (b + 11, 79.0, 3), (a + 11, 79.0, 3)]), -40, 40))                       # speed lines
for a, b in SL[1:]: cut(up, prism(stadium(0, a + 14, 0, b + 4, 4.2, 6), 80, 100, "Z"))
cut(up, prism(fillet([(26, 57.6, 3), (100, 57.6, 3), (100, 77.6, 3), (30, 77.6, 3)]), 6, 40), prism(stadium(-14, 72.4, 82, 72.4, 4.3, 8), -40, -8))        # port on the right, way of the handle on the left
inS = lambda c: any(a - 3 < c[1] < b + 14 for a, b in SL) and 54 < c[2] < 82
g.add("body", up, NB, bevel=.8, seg=2, tag="housing", uv=1.3, where=lambda c: not (inS(c) and abs(c[0]) < 14.5))
g.add("body", prism(OCT(4.7), 160, 169.5, "Y"), BK, tag="wall", uv=.5); g.add("body", prism(fillet([(x * 1.0, z, 1.2) for x, z in OCT(-1.6)]), 440, 456, "Y"), "retro", bevel=.4, tag="tape", uv=1.2); g.add("body", prism(fillet([(x * 1.0, z, 1.2) for x, z in OCT(-.9)]), -66, -58, "Y"), BK, bevel=.6, tag="collar")
g.rail("body", -46, 18, (0, 0, TOP), (0, 0, 1), AL, numbers=0); g.rail("body", 146, 198, (0, 0, TOP), (0, 0, 1), AL, numbers=0); g.add("body", prism(sym([(0, TOP - 1), (7.6, TOP - 1), (7.6, TOP + 3.4), (6.9, TOP + 6.1), (0, TOP + 6.1)]), 17, 147, "Y"), AL, tag="railbase", uv=.6)
g.rail("body", 372, 428, (0, 0, 49.4), (0, 0, -1), AL, uv=.9)
for y in (194.5, 350):
    for s in (-1, 1): g.add("body", bolt((s * 18.0, y, 62 if y < 200 else 52.6), (s, 0, 0) if y < 200 else (s * .73, 0, -.68), 6.4, 1.2, "torx", 14), "steel", tag="housescrew", share="hs") if y < 200 else None
sp = [(18.4, 104, 60), (18.4, 104, 78)]; df = prism(fillet([(101, 57), (111, 59, 2), (113, 74, 3), (101, 79, 1)]), 16, 23.6); g.add("body", df, BK, bevel=1.4, seg=2, tag="deflector")

# ------------------------------------------------------------------ barrel, gas tube, brake
br = lathe([(0, 0), (0, 12.6), (60, 12.0), (150, 11.0), (350, 10.2), (522, 9.8), (522, 0)], (0, 170, BZ), seg=32); cut(br, *[rot(prism(stadium(500, BZ, 660, BZ, 2.0, 3), 8.4, 20), 60 * k + 30, "Y", (0, 0, BZ)) for k in range(6)]); g.add("body", br, BK, tag="barrel", uv=.95)
g.add("body", cyl((0, 166, 81.0), 3.9, 312, "Y", 14), SB, tag="gastube", uv=.6); gb = prism(sym([(0, BZ - 13), (9, BZ - 13, 4), (13, BZ - 6, 4), (11, BZ + 10, 3), (6.4, BZ + 20.6, 3), (0, BZ + 20.6)]), 474, 506, "Y"); cut(gb, cyl((0, 460, BZ), 10.1, 60, seg=30)); g.add("body", gb, BK, bevel=1.0, seg=2, tag="gasblock", uv=1.1); g.add("body", bolt((0, 506, BZ + 15), (0, 1, 0), 8.0, 4.0, "hex", 16), "steel", tag="gasscrew")
for y in (482, 498): g.add("body", cyl((-13.6, y, BZ - 8), 1.9, 27.2, "X", 12, .4), "steel", tag="gaspin", share="gpin")
MB, ME = 688.0, 800.0
mz = lathe([(0, 6.6), (0, 11.6), (1.6, 13.0), (14, 13.0), (15.6, 14.2), (60, 15.4), (96, 19.6), (108, 22.0), (111, 21.4), (112, 19.6), (110, 17.2), (90, 12.0), (72, 8.4), (72, 6.6)], (0, MB, BZ), seg=36, closed=True)
for k in range(3):
    for s in (-1, 1): cut(mz, prism([(MB + 22 + 15 * k, BZ - 9.4), (MB + 29.5 + 15 * k, BZ - 9.4), (MB + 34.5 + 15 * k, BZ + 9.4), (MB + 27 + 15 * k, BZ + 9.4)], *((4.6, 40) if s > 0 else (-40, -4.6))))
g.add("body", mz, BK, bevel=.35, tag="brake", uv=1.25); g.add("body", lathe([(0, 0), (0, 6.7), (80, 6.7), (80, 0)], (0, MB - 4, BZ), seg=20), "hole", tag="bore", uv=.4) if False else None
g.add("body", lathe([(0, 9.8), (0, 12.2), (9, 12.2), (9, 9.8)], (0, MB - 9.4, BZ), seg=6, closed=True), "steel", bevel=.5, tag="nut")

# ------------------------------------------------------------------ lower housing, guard, grip, trigger
lo = prism(fillet([(-66, 50.4, 1), (-66, 40, 5), (-56, 24, 8), (-34, 18, 10), (12, 22, 6), (22, 21, 3), (56, 21, 3), (60, 13, 4), (72, 10.6, 3), (156, 7.4, 4), (163, 16, 6), (166, 50.4, 1)]), -15.4, 15.4)
cut(lo, prism(fillet([(75, 0), (153, 0), (153, 60), (75, 60)]), -11.9, 11.9), box((0, 40, 22), (8.6, 28, 40))); g.add("body", lo, BK, bevel=1.4, seg=2, tag="lower", uv=1.15)
fl = prism(fillet([(70, 15.2, 2), (69, 8.4, 2), (160, 4.4, 2), (161, 12.0, 2)]), -17.4, 17.4); cut(fl, prism(fillet([(75, -10), (153, -10), (153, 60), (75, 60)]), -11.9, 11.9)); g.add("body", fl, BK, bevel=1.5, seg=2, tag="well", uv=1.0)
gd = prism(fillet([(8, 21), (17, 3, 8), (30, -10, 9), (58, -11, 8), (66, -3, 6), (68, 13), (61, 14), (58.6, 2, 5), (52, -4.4, 5), (33, -4.2, 6), (24, 6, 7), (20, 22)]), -6.4, 6.4); g.add("body", gd, BK, bevel=1.2, seg=2, tag="guard")
gr = s_grip((0, 12, 30), (0, -27, -66), [(0, 25, 30, 16.4), (.16, 21.6, 26.4, 16.2), (.32, 24.2, 25.4, 17.0), (.46, 22.4, 25.4, 17.6), (.6, 24.4, 26, 17.4), (.74, 22.8, 26.2, 16.9), (.9, 25.4, 28.2, 16.6), (1, 28, 31.4, 17.0)], 2.4, 6, soft=9)
mold(g, "body", s_and(gr, s_box((-40, -90, -72), (40, 60, 23), 1.0), k=1.0), (-22, -66, -73), (22, 43, 24), PO, vox=1.3, tris=2100, tag="grip", uv=1.0); g.add("body", place(bolt((0, 0, 0), (0, 0, 1), 8.0, 1.0, "slot", 16), (0, -27, -66), (0, -.376, -.926)), "steel", tag="gripcap")
tr = prism(fillet([(35, 32), (44, 32), (44.6, 23, 5), (41.4, 13.5, 9), (43.8, 1.6, 2), (40.6, -.6, 1.6), (35.4, 10, 7), (34.6, 23, 6)]), -3.7, 3.7); g.add("trigger", tr, "van_white", bevel=1.1, seg=2, tag="trigger", uv=1.2)
for s in (-1, 1):
    g.add("body", place(lathe([(-1, 0), (-1, 6.0), (1.6, 6.0), (2.2, 5.2), (2.2, 0)], axis="Z", seg=18), (s * 15.4, 2, 36), (s, 0, 0)), "steel", tag="safety", share="saf"); g.add("body", place(prism(fillet([(-2.4, -3), (2.4, -3), (1.8, 13, 1.7), (-1.8, 13, 1.7)]), 1.6, 5.0, "Z"), (s * 15.4, 2, 36), (s, 0, 0), (0, .9, -.4)), "steel", bevel=.8, tag="safety")
    for y, z in ((-48, 44), (152, 44), (44, 29)): g.add("body", pin((s * 15.4, y, z), (s, 0, 0), 6.0 if z > 40 else 4.4, .6), "steel", tag="pin", share=f"pin{z > 40}")
g.add("body", prism(fillet([(58, 34, 2), (70, 34, 2), (70, 24, 2), (58, 24, 2)]), 15, 18.4), BK, bevel=.8, tag="release"); g.add("body", prism(fillet([(66, 47, 1.5), (100, 47, 1.5), (100, 41, 1.5), (76, 41, 1.5), (72, 33, 2), (66, 33, 2)]), -18.0, -15), BK, bevel=.7, tag="catch")

# ------------------------------------------------------------------ bolt and its handle
bb = lathe([(0, 0), (0, 11.0), (1, 11.9), (112, 11.9), (112, 0)], (0, -4, BZ), seg=32); cut(bb, *[rot(prism(stadium(10, BZ, 26, BZ, 1.2, 3), 11.0, 20), 90 + a, "Y", (0, 0, BZ)) for a in (-24, 0, 24)] if False else [prism(stadium(8, BZ + 4 - 4 * k, 24, BZ + 4 - 4 * k, 1.1, 3), 10.4, 20) for k in range(3)]); g.add("bolt", bb, SB, tag="bolt", uv=1.1)
hd = prism(fillet([(76, 68.6, 2), (88, 68.6, 2), (90, 76, 2.4), (74, 76, 2.4)]), -30, -9); g.add("bolt", hd, SD, bevel=1.0, seg=2, tag="handle"); kb = place(lathe([(0, 0), (0, 5.0), (1.6, 6.3), (4.2, 6.5), (4.9, 5.7), (6.7, 5.7), (7.4, 6.5), (9.8, 6.5), (10.5, 5.7), (12.3, 5.7), (13.0, 6.5), (15.4, 6.3), (17, 5), (17.4, 0)], axis="Z", seg=22), (-27, 82, 72.4), (-1, 0, 0)); g.add("bolt", kb, AL, tag="knob", uv=1.3)

# ------------------------------------------------------------------ stock: tube, open frame, envelope for a cheek
g.add("body", lathe([(0, 0), (0, 14.6), (1.2, 15.6), (16, 15.6), (17.2, 14.2), (150, 14.2), (150, 0)], (0, -214, 62), seg=32), AL, tag="tube", uv=1.0); g.add("body", knurl_ring((0, -80, 62), 17.0, 10, 18, "Y", 1.2), BK, tag="castle")
fr = prism(fillet([(-196, 74, 4), (-306, 78, 5), (-306, -58, 7), (-268, -58, 14), (-186, 34, 12), (-186, 62, 4)]), -12.4, 12.4); cut(fr, prism(fillet([(-214, 40, 9), (-284, 40, 10), (-284, -34, 9), (-271, -33, 10)]), -30, 30)); g.add("body", fr, NB, bevel=2.0, seg=2, tag="frame", uv=1.2)
for s in (-1, 1): g.add("body", bolt((s * 12.4, -199, 56), (s, 0, 0), 8.0, 1.6, "torx", 16), "steel", tag="stockbolt", share="sb")
g.add("body", prism(rrect(0, 10, 32, 142, 8), -311, -305, "Y"), BK, bevel=.8, tag="padplate"); pad = prism(fillet([(-311, -60, 1), (-311, 80, 1), (-321, 78, 6), (-326.5, 56, 22), (-324, 10, 80), (-326.5, -36, 20), (-321, -59, 6)]), -18.6, 18.6); cut(pad, *[box((0, -327, -48 + 10.4 * k), (60, 8, 3.6)) for k in range(12)]); g.add("body", pad, RU, bevel=1.5, tag="pad", uv=.8)
WV = lambda q: .50 * np.sin(q[:, 1] * .083 + q[:, 0] * .16) + .42 * np.sin(q[:, 1] * .19 - q[:, 0] * .11 + 1.3) * np.cos(q[:, 0] * .13) + .26 * np.sin(q[:, 1] * .43 + q[:, 2] * .2) * np.sin(q[:, 0] * .21 + .6)
HF = lambda k: swell([50, 74, 84, 91, 97], [21.0 - k, 21.4 - k, 19.6 - k, 15.6 - k, 9.0 - k], 7, 2)                 # folded over the tube like a saddle, two flaps hang down
en = s_add(s_ext([(-98, 50.6, 4), (-98, 96, 6), (-234, 97.4, 6), (-234, 50.6, 4)], -23, 23, r=4.6, half=HF(0)), s_ext([(-87, 50, 1.5), (-87, 92.6, 1.5), (-245, 94, 1.5), (-245, 50, 1.5)], -23, 23, r=.9, half=HF(3.0)), k=2.4)   # padded body, flat glued strip at both ends
mold(g, "body", s_sub(lambda q: en(q) + WV(q), s_cyl((0, -300, 62), (0, 0, 62), 14.5, .3), s_box((-15.4, -400, 0), (15.4, 0, 62), .4), s_box((-12.6, -400, 0), (12.6, -184, 78), .5), k=.6), (-26, -252, 44), (26, -80, 101), "mailer", vox=1.4, tris=3000, tag="envelope", uv=1.15)
g.label("sealed", (0, -166, 97.6), ((0, 0, 1), (0, -1, 0)), 56, 25, rot=3, reach=6, wear=.30, only="envelope")
for y in (-114, -220):
    b_ = [(12.5, y, 46.4), (0, y, 45.6), (-12.5, y, 46.4)] if y > -180 else [(12, y, 56), (0, y, 56), (-12, y, 56)]
    lp = [(-22.3, y, 51), (-22.5, y, 72), (-20.6, y, 85.5), (-15.4, y, 94.4), (-6, y, 98.0), (6, y, 98.0), (15.4, y, 94.4), (20.6, y, 85.5), (22.5, y, 72), (22.3, y, 51), *b_]; g.add("body", drag(spline(lp, 4, True), [(-1.0, -3.2), (1.0, -3.2), (1.0, 3.2), (-1.0, 3.2)], closed=True, up=(0, 1, 0)), "rubber_red", tag="band", uv=.9, hard=60)

# ------------------------------------------------------------------ magazine, wrapped once in the courier's tape
def magazine(part, e):
    k = e * .04; mb = prism(fillet([(76.4, 44), (151.6, 44), (151.6, 10, 60), (149 - k, -58 - e, 2), (73.8 - k, -52 - e, 2), (76.4, 12, 60)]), -11.3, 11.3); cut(mb, prism(rrect(0, 115, 15, 64, 1.5), 34, 60, "Z")); g.add(part, mb, BK, bevel=.8, tag="mag", uv=1.1)
    fp = prism(fillet([(69 - k, -50.0 - e, 2), (69 - k, -58.4 - e, 3), (152.6 - k, -65.4 - e, 3), (154.6 - k, -56.6 - e, 2)]), -14.0, 14.0); g.add(part, fp, PO, bevel=1.4, seg=2, tag="magfoot"); tp = prism([(74.6, -32.0), (150.9, -35.4), (152.4, -8.4), (76.0, -5.4)], -11.9, 11.9); g.add(part, tp, "packtape", bevel=.3, tag="magtape", uv=1.2)
    if e: tp = prism([(73.0, -81.0), (149.1, -84.6), (150.4, -56.6), (74.2, -53.2)], -11.9, 11.9); g.add(part, tp, "packtape", bevel=.3, tag="magtape2", uv=1.2)               # the extended one: a second wrap
    g.add(part, lathe([(0, 0), (0, 5.9), (1.4, 5.9), (2, 5.1), (3.2, 5.1), (4, 6.0), (40, 5.7), (46, 4.2), (52, 4.15), (52, 0)], (0, 80, 45), seg=16), "brass", tag="round", uv=.8, share="rcase"); g.add(part, lathe([(51, 0), (51, 3.9), (57, 3.7), (65, 2.0), (69.5, .5), (69.7, 0)], (0, 80, 45), seg=14), "copper", tag="round", uv=.8, share="rtip")
magazine("mag", 0); magazine("magx", 38)

# ------------------------------------------------------------------ the scope: slim, six times
S = "scope8"
tb = lathe([(-88, 0), (-88, 19.4), (-86.6, 20.8), (-52, 20.8), (-48, 19.0), (-22, 15.0), (168, 15.0), (196, 24.6), (204, 25.4), (262, 25.4), (263.4, 24.2), (263.4, 0)], (0, 0, SC), seg=36); cut(tb, lathe([(-100, 0), (-100, 17.2), (-80, 17.2), (-80, 13.8), (172, 13.8), (200, 22.4), (290, 22.4), (290, 0)], (0, 0, SC), seg=36)); g.add(S, tb, AL, tag="tube", uv=1.1)
g.add(S, lathe([(-79.8, 13.0), (-79.8, 14.0), (173, 14.0), (201, 22.6), (232, 22.6), (232, 21.9), (200, 21.9), (173, 13.0)], (0, 0, SC), seg=24, closed=True), "hole", tag="inside", uv=.35); g.add(S, tube((0, -83, SC), 17.4, 14.0, 3, "Y", 36), SD, tag="tube", uv=.8); g.add(S, tube((0, 233, SC), 22.5, 20.4, 3, "Y", 34), SD, tag="tube", uv=.6)
for y0, r in ((-81.6, 17.0), (233.6, 22.2)): g.add(S, lathe([(0, 0), (0, r), (1.2, r), (1.2, 0)], (0, y0, SC), seg=30), "optic", material="optic_glass", tag="glass")
fo = knurl_ring((0, -87, SC), 22.2, 18, 24, "Y", 1.2); cut(fo, cyl((0, -120, SC), 19.4, 90, "Y", 36)); g.add(S, fo, RU, tag="focus"); mr = knurl_ring((0, -47, SC), 21.6, 14, 22, "Y", 1.1); cut(mr, cyl((0, -80, SC), 15.6, 90, "Y", 30)); g.add(S, mr, "van_white", tag="power", uv=1.0); lv = prism(fillet([(-45, 0, 1), (-35, 0, 1), (-36.6, 13, 2.4), (-43.4, 13, 2.4)]), -3.6, 3.6); move(lv, (0, 0, SC + 20.6)); rot(lv, -44, "Y", (0, 0, SC)); g.add(S, lv, AL, bevel=.9, seg=2, tag="power")
sd = lathe([(0, 14), (0, 18.4), (1.4, 19.4), (35, 19.4), (36.4, 18.4), (36.4, 14)], (0, 52, SC), seg=34, closed=True); g.add(S, sd, AL, tag="saddle", uv=1.1)
for at, o, r, h in (((0, 70, SC + 18.0), (0, 0, 1), 14.0, 24), ((18.0, 70, SC), (1, 0, 0), 12.6, 19), ((-18.0, 70, SC), (-1, 0, 0), 13.4, 16)):
    g.add(S, place(lathe([(-2, 0), (-2, r + 1.4), (3, r + 1.4), (3.6, r + .6), (3.6, r - .3), (10.4, r - .3), (10.8, r - .7), (10.8, 0)], axis="Z", seg=26), at, o), AL, tag="dial", uv=1.3); g.add(S, place(knurl_ring((0, 0, 10.6), r + .5, h - 13, 12, "Z", 1.4), at, o), AL, tag="turret", uv=1.1); g.add(S, place(lathe([(h - 2.8, 0), (h - 2.8, r - .4), (h - .9, r - 1), (h, r - 2.6), (h, 0)], axis="Z", seg=24), at, o), AL, tag="turret", uv=1.2)
zf = TOP + RAIL_H
for y in (22, 134):                                                         # two separate mounts with levers
    ft = prism(sym([(0, zf - 8.6), (9.2, zf - 8.6, .5), (13.4, zf - 4.6, 1), (13.4, zf + 4, 2), (9.6, zf + 9, 3), (0, zf + 9)]), y - 15, y + 15, "Y"); cut(ft, prism([(-10.9, zf - 2.6), (-8.0, zf + .2), (8.0, zf + .2), (10.9, zf - 2.6), (7.9, zf - 5.8), (7.9, zf - 20), (-7.9, zf - 20), (-7.9, zf - 5.8)], -20, 210, "Y")); r1 = tube((0, y - 11, SC), 19.6, 14.8, 22, "Y", 30); join(r1, box((-18.6, y, SC + 1), (8.4, 22, 11)), box((18.6, y, SC + 1), (8.4, 22, 11)), prism(sym([(0, zf + 7), (8.6, zf + 7), (11.4, SC - 12), (0, SC - 12)]), y - 11, y + 11, "Y")); cut(r1, cyl((0, y - 20, SC), 15.05, 44, "Y", 30), box((0, y, SC + 1), (70, 34, 1.0))); g.add(S, ft, AL, bevel=.8, tag="mount", uv=1.0); g.add(S, r1, AL, bevel=.7, tag="ring", uv=1.1)
    for s in (-1, 1):
        for d in (-6, 6): g.add(S, bolt((s * 19.2, y + d, SC + 6.5), (0, 0, 1), 5.2, 2.6, "hex", 12), "steel", share="rs2", tag="screw")
    g.add(S, prism(fillet([(y - 13, zf - 5.4, 1.4), (y + 12, zf - 5.4, 1.4), (y + 15, zf + 1.0, 2), (y - 9, zf + 1.8, 2)]), -17.0, -13.2), SD, bevel=.8, tag="lever"); g.add(S, cyl((-18.2, y + 8, zf - 2.4), 3.6, 5, "X", 14, .5), "steel", tag="lever", share="lvb")

# ------------------------------------------------------------------ marks
g.label("next_day", (-18.0, 140, 67.8), "L", 92, 21, reach=1.6, wear=.55, only="housing"); g.label("next_day", (18.0, 152, 67.6), "R", 76, 17.3, reach=1.6, wear=.55, only="housing"); g.label("missed", (-18.0, -38, 67.8), "L", 36, 20.5, rot=-2.0, reach=1.6, wear=.30, only="housing"); g.label("my_driving", (18.0, -20, 66), "R", 66, 17, reach=1.6, wear=.35, only="housing")
g.label("ship_to", (-11.9, 113, -21), "L", 62, 40, rot=2.4, reach=2.5, wear=.40, only=["magtape", "mag"]); g.label("ship_to", (11.9, 113, -21), "R", 62, 40, rot=-2.4, reach=2.5, wear=.40, only=["magtape", "mag"])
for s, sd in ((-1, "L"), (1, "R")): g.text("BOX 2 OF 2", (s * 11.9, 112, -65.2), sd, 8.4, 0, "red", font="print", rot=2.6 * -s, only="magtape2", reach=2.5); g.text("5 MORE, SAME ADDRESS", (s * 11.9, 112, -75.2), sd, 3.9, 0, "black", font="print", rot=2.6 * -s, only="magtape2", reach=2.5)
for s, sd in ((-1, "L"), (1, "R")): g.text("DO NOT BEND", (s * 21.4, -167, 67), sd, 9.6, 0, "red", font="print", only="envelope", reach=8)
g.text("KNOCK", (0, MB + 32, BZ + 14.6), ((0, 0, 1), (0, -1, 0)), 7.0, .25, "white", only="brake", reach=6); g.text("KNOCK", (0, MB + 72, BZ + 17), ((0, 0, 1), (0, -1, 0)), 7.0, .25, "white", only="brake", reach=7); g.text("CAL .30 EXPRESS", (-10, 556, BZ + 2.6), "L", 3.6, .18, "silver", only="barrel", reach=6)
g.text("SER. NO. 24-7", (-15.4, 128, 28), "L", 3.4, .18, "silver", only="lower", reach=2); g.text("VALUE CENTER COURIER", (-15.4, 110, 20.6), "L", 2.8, .18, "silver", only="lower", reach=2); g.text("6x42", (-19.4, 88, SC + 4.6), "L", 3.6, 0, "white", font="print", only=["saddle", "tube"], reach=7) if False else g.text("6x42", (-15.0, 0, SC + 4.4), "L", 3.8, 0, "white", font="print", only="tube", reach=7); g.text("TRACK AND TRACE", (-15.0, 0, SC - 1.4), "L", 2.0, 0, "white", font="print", only="tube", reach=7); g.text("3   4   5", (0, 57, SC + 25.6), "K", 3.6, 0, "white", font="print", only="dial", reach=7)
g.stipple([(438, 55), (458, 55), (458, 81), (438, 81)], "L", "hexes", 2.2, .16, only="tape", border=.3, reach=6); g.stipple([(438, 55), (458, 55), (458, 81), (438, 81)], "R", "hexes", 2.2, .16, only="tape", border=.3, reach=6)
for sd_ in "LR": g.stipple([(11, 13), (26, 3), (15, -20), (4, -50), (-1, -62), (-52, -62), (-40, -30), (-32, -6), (-22, 10)], sd_, "stipple", 1.5, .30, only="grip")
for s in (-1, 1): g.wear((s * 18, 250, 52), 60, .6, "rub"); g.wear((s * 18, 60, 80), 40, .5, "rub")
g.wear((-40, 82, 72), 20, .8, "rub"); g.wear((0, 300, 49), 90, .8, "rub"); g.wear((0, 470, 66), 40, .8, "rub"); g.wear((0, 114, 6), 50, .7, "rub"); g.wear((0, 798, BZ), 50, 1.0, "soot"); g.wear((0, 740, BZ), 50, .8, "soot"); g.wear((18, 70, 66), 46, .7, "brass"); g.wear((18, 110, 68), 26, .7, "soot"); g.wear((0, -320, 10), 80, .5, "rub"); g.wear((0, -170, 97), 60, .5, "rub")
g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 300, 50), 76, .5, "smudge"); g.wear((0, -170, 94), 80, .6, "smudge"); g.wear((0, -300, -50), 60, .6, "dirt"); g.wear((0, 400, 52), 90, .4, "dirt"); g.marks.append(dict(kind="slide", at=(0, 60, BZ), r=(16, 50), amount=.7, only=["bolt"])); g.marks.append(dict(kind="heat", at=(0, MB, BZ), axis=(0, 1, 0), t=(0, 112), only="brake", amount=.6))

g.socket("muzzle", (0, ME, BZ)); g.socket("eject", (18, 64, 70), fwd=(1, -.1, .4)); g.socket("sight", (0, 70, zf)); g.socket("iron_eye", (0, -168, SC)); g.socket("eye", (0, -168, SC), on="scope8"); g.socket("under", (0, 300, 49), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 300, 49)); g.socket("stock", (0, -326, 10)); g.socket("laser", (0, 400, 49.4 - RAIL_H), up=(0, 0, -1))
g.extra.update(hidden=["magx"], mid=(0, 120, 80), eye=(0, -168, SC), hold=dict(pos=(.095, .24, -.182), yaw=2.2, pitch=1.8, roll=-1.5))
done(g, ((0, -168, SC), (-105, -290, 205)))
