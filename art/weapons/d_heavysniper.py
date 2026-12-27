"""Final Sale - heavy sniper rifle, one bid per shot. Theme: the auction after the store has closed for good. The frame is one square steel beam in liquidation yellow with punched holes; the black barrel jumps back
on a spring that lies open; the bolt knob is the head of an auctioneer's gavel, the carry handle comes from a shopping basket, and the brake counts: going, going, gone. 4 giant rounds, its own 10x scope."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BZ, TOP, SC = 74.0, 103.0, 160.0                                        # bore, top of the beam, axis of the scope
HW, Z0, Y0, Y1 = 27.0, 37.0, -72.0, 520.0                                # beam: half width, underside, rear end, front end
g = Gun("wpn_heavysniper")
g.part("bolt", (0, -12, BZ)); g.part("mag", (0, 124, 34)); g.part("trigger", (0, 40, 30)); g.part("scope8", (0, 96, TOP + RAIL_H)); g.part("slide", (0, Y1, BZ))
YE, BK, SD, SB, PO, RU = "paint_lot", "steel_hard", "steel_dark", "steel_bright", "polymer_hard", "rubber"

# ------------------------------------------------------------------ the beam
bm_ = prism(rrect(0, (Z0 + TOP) / 2, 2 * HW, TOP - Z0, 7), Y0, Y1, "Y"); cut(bm_, prism(rrect(0, (Z0 + TOP) / 2, 2 * HW - 9, TOP - Z0 - 9, 3), Y0 - 5, Y1 + 5, "Y"))
cut(bm_, prism(rrect(103, 80, 142, 33, 6), 10, 40))                       # port, right
cut(bm_, box2((3.5, -90, 58), (40, 7, 120)), prism(fillet([(-25, 70), (7, 70), (7, 45, 8), (-25, 45, 8)]), 4, 40))   # way of the bolt handle
cut(bm_, prism(rrect(0, 124, 33, 136, 3), 20, 60, "Z"))
HOLES = [368, 412, 456, 500]
for y in HOLES[:3]: cut(bm_, cyl((-60, y, 68), 15.5, 120, "X", 30))
for y in (366, 418, 470): cut(bm_, prism(stadium(0, y - 13, 0, y + 13, 7, 9), 90, 120, "Z"))
g.add("body", bm_, YE, bevel=.9, seg=2, tag="beam", uv=1.25, where=lambda c: not (abs(abs(c[0]) - HW) < 5 and any(math.hypot(c[1] - y, c[2] - 68) < 16.5 for y in HOLES[:3])))
for y in HOLES[:3]:                                                       # pressed collars round the holes
    for s in (-1, 1): g.add("body", place(lathe([(-5.4, 14.0), (-5.4, 15.6), (-.1, 15.7), (0, 18.7), (.9, 18.3), (1.5, 16.0), (.8, 14.3)], axis="Z", seg=19, closed=True), (s * HW, y, 68), (s, 0, 0)), YE, tag="collar", uv=1.2, share="collar" + "LR"[s > 0])
for y0, y1 in ((Y1 - 1, Y1 + 11),):                                       # front plate: the barrel comes out of it, the spring goes into it
    fp = prism(sym([(0, 30), (22, 30, 5), (33, 40, 5), (33, 100, 5), (22, 110, 5), (0, 110)]), y0, y1, "Y"); cut(fp, cyl((0, y0 - 5, BZ), 26.6, 40, seg=40)); g.add("body", fp, BK, bevel=1.3, seg=2, tag="front", uv=1.1)
    for sx in (-1, 1):
        for z in (45, 95): g.add("body", bolt((sx * 24.6, y1, z), (0, 1, 0), 9.6, 5.0, "hex", 14), "steel", tag="frontbolt", share="fb")
    g.add("body", tube((0, y1 - 2, BZ), 29.6, 26.0, 4.4, "Y", 40, .7), SB, tag="lip", uv=.9)
rp = prism(sym([(0, 34), (24, 34, 6), (30, 42, 5), (30, 57.5, .5), (0, 57.5)]), Y0 - 5, Y0 + 1, "Y"); g.add("body", rp, BK, bevel=.8, tag="rear"); rq = prism(fillet([(-30, 57.4), (4, 57.4), (4, 106, 4), (-23, 106, 6), (-30, 99, 5)]), Y0 - 5, Y0 + 1, "Y"); cut(rq, cyl((0, Y0 - 20, BZ), 16.0, 40, seg=32)); g.add("body", rq, BK, bevel=.8, tag="rear")
for x, z in ((-23.4, 49), (23.4, 49), (-23.4, 92)): g.add("body", bolt((x, Y0 - 5, z), (0, -1, 0), 7.4, 3.0, "torx", 16), "steel", tag="rearbolt", share="rb")

# steel action inside, seen through the port, from above and from behind
ac = lathe([(0, 14.4), (0, 20.4), (1.4, 21.6), (150, 21.6), (150, 14.4)], (0, 180, BZ), seg=40, closed=True); g.add("body", ac, BK, tag="action", uv=.9)
a2 = prism(ngon(0, BZ, 21.8, 28, 0), -64, 186, "Y"); cut(a2, cyl((0, -70, BZ), 14.2, 280, seg=32), box2((-2, -80, 62), (40, 176, 100)), box2((-16, 50, 30), (16, 180, 70))); g.add("body", a2, SB, bevel=.4, tag="race", uv=.75)
g.rail("body", -48, 2, (0, 0, TOP), (0, 0, 1), "alu_hard", numbers=0); g.rail("body", 190, 306, (0, 0, TOP), (0, 0, 1), "alu_hard", numbers=0); g.add("body", prism(sym([(0, TOP - 1), (7.6, TOP - 1), (7.6, TOP + 3.4), (6.9, TOP + 6.1), (0, TOP + 6.1)]), 1, 191, "Y"), "alu_hard", tag="railbase", uv=.6)
for y in (-36, 296): g.add("body", bolt((0, y, TOP + RAIL_H - 3.0), (0, 0, 1), 5.6, 2.0, "torx", 12), "steel", tag="railscrew", share="rs")

# ------------------------------------------------------------------ housing under the beam: trigger, grip, magazine well
hs = prism(fillet([(-90, 56, 2), (-90, 24, 6), (-64, 15, 8), (-40, 14, 8), (10, 21, 6), (20, 23, 4), (52, 23), (52, 12, 5), (58, 8.4, 3), (189, 8.4, 6), (196, 16, 6), (196, 38), (-68, 38), (-68, 56, 2)]), -18.6, 18.6)
cut(hs, prism(rrect(0, 124, 31.8, 133.6, 3), 0, 50, "Z"), box((0, 40, 26), (9.4, 30, 40))); g.add("body", hs, BK, bevel=1.6, seg=2, tag="housing", uv=1.1)
fl = prism(rrect(0, 124, 41.0, 143, 6), 4.6, 9.6, "Z"); cut(fl, prism(rrect(0, 124, 31.8, 133.6, 3), 0, 50, "Z")); g.add("body", fl, BK, bevel=1.6, seg=2, tag="well", uv=1.0)
for y in (-56, 26, 176):
    for s in (-1, 1): g.add("body", bolt((s * 18.6, y, 29), (s, 0, 0), 9.0, 2.6, "hex", 18), "steel", tag="housebolt", share="hb")
gd = prism(fillet([(8, 20), (18, 3, 8), (30, -11, 9), (56, -11.4, 8), (62, -4, 5), (62, 12), (55, 12), (54, 2, 5), (49, -5.0, 5), (33, -5.0, 6), (24.4, 6, 7), (20, 21)]), -6.8, 6.8); g.add("body", gd, BK, bevel=1.2, seg=2, tag="guard")
g.add("body", prism(fillet([(56.5, 14, 2), (66, 14, 2), (66, -7, 3), (62.4, -10.5, 2), (56.5, -6, 3)]), -8.4, 8.4), SD, bevel=1.0, tag="release")
tr = prism(fillet([(35, 36), (44, 36), (44.4, 25, 5), (41.0, 14.5, 9), (43.6, 1.6, 2), (40.4, -.6, 1.6), (35.2, 10, 7), (34.4, 25, 6)]), -4.0, 4.0); g.add("trigger", tr, "flag_red", bevel=1.1, seg=2, tag="trigger", uv=1.2)
sf = lathe([(-1, 0), (-1, 6.4), (1.6, 6.4), (2.2, 5.6), (2.2, 0)], axis="Z", seg=20); g.add("body", place(sf, (-18.6, 4, 27.6), (-1, 0, 0)), "steel", tag="safety"); g.add("body", place(prism(fillet([(-2.6, -3), (2.6, -3), (2.0, 13, 1.8), (-2.0, 13, 1.8)]), 1.6, 5.4, "Z"), (-18.6, 4, 27.6), (-1, 0, 0), (0, .8, -.6)), "steel", bevel=.8, tag="safety")
gr = s_grip((0, 12, 30), (0, -27, -66), [(0, 25, 30, 17.0), (.16, 22.4, 27, 16.8), (.32, 25.4, 26, 17.8), (.46, 23.2, 26, 18.4), (.6, 25.2, 26.6, 18.2), (.74, 23.4, 26.8, 17.6), (.9, 26, 28.8, 17.2), (1, 29, 32, 17.6)], 2.4, 6, soft=9)
mold(g, "body", s_and(gr, s_box((-40, -90, -72), (40, 60, 24), 1.0), k=1.0), (-23, -66, -73), (23, 44, 25), PO, vox=1.3, tris=1700, tag="grip", uv=1.0); g.add("body", place(bolt((0, 0, 0), (0, 0, 1), 8.4, 1.0, "slot", 18), (0, -30, -72), (0, 0, -1)), "steel", tag="gripcap")

# ------------------------------------------------------------------ stock: welded plate, cheek piece on posts, pad on two springs
fr = prism(fillet([(-66, 56, 1), (-176, 56, 16), (-193, 98, 12), (-306, 98, 5), (-306, -60, 7), (-266, -60, 16), (-100, 14, 30), (-66, 18, 2)]), -13.6, 13.6); cut(fr, prism(fillet([(-120, 35, 9), (-186, 35, 15), (-203, 75, 9), (-285, 75, 9), (-285, -34, 10), (-263, -33, 14)]), -30, 30)); g.add("body", fr, YE, bevel=2.4, seg=2, tag="frame", uv=1.15)
for s in (-1, 1):
    pl = prism(fillet([(-124, 53, 5), (-60, 53, 2), (-60, 22, 2), (-84, 19, 8), (-124, 29, 8)]), *((13.4, 17.6) if s > 0 else (-17.6, -13.4))); g.add("body", pl, BK, bevel=.8, tag="fishplate", uv=1.1)
    for y, z in ((-114, 41), (-96, 30), (-96, 45)): g.add("body", bolt((s * 17.6, y, z), (s, 0, 0), 8.0, 2.6, "hex", 16), "steel", tag="fishbolt", share="hb2")
ck = s_ext([(-190, 101, 3), (-188, 114, 9), (-206, 121.4, 14), (-296, 121.4, 12), (-306, 111, 6), (-304, 101, 3)], -30, 30, r=6.0, half=swell([98, 106, 116, 124], [19.0, 18.6, 15.4, 12.5], 8, 2)); mold(g, "body", ck, (-21, -310, 99), (21, -184, 124), RU, vox=1.35, tris=1000, tag="cheek", uv=1.0)
for y in (-218, -278): g.add("body", cyl((0, y, 90), 5.4, 14, "Z", 18, .3), SB, tag="post", uv=.8)
for y in (-218, -278): g.add("body", place(knob((0, 0, 0), 8.0, 8, 12, "Z", .8), (13.6, y, 87), (1, 0, 0)), SD, tag="postknob", share="pk", uv=.9)
for z in (72, -34):
    g.add("body", cyl((0, -330, z), 5.6, 30, "Y", 18), SB, tag="rod", uv=.8); g.add("body", sweep(helix((0, -325.4, z), 8.6, 4.4, 4.2, "Y", 10), 1.5, 5), "steel", tag="padspring", share="ps", hard=70)
g.add("body", prism(rrect(0, 20, 37, 152, 9), -332, -326, "Y"), BK, bevel=.8, tag="padplate"); pad = prism(fillet([(-332, -57, 1), (-332, 97, 1), (-343, 95, 6), (-349, 70, 22), (-346.6, 18, 80), (-349, -32, 20), (-343, -56, 6)]), -20.4, 20.4); cut(pad, *[box((0, -350, -44 + 10.6 * k), (60, 9, 3.8)) for k in range(13)]); g.add("body", pad, RU, bevel=1.6, tag="pad", uv=.8)

# ------------------------------------------------------------------ bolt with the gavel
bb = lathe([(0, 0), (0, 13.2), (3, 13.6), (12, 13.6), (13, 12.6), (18, 12.6), (19, 13.6), (184, 13.6), (184, 0)], (0, -42, BZ), seg=40); cut(bb, *[rot(prism(stadium(-10, BZ, 118, BZ, 2.3, 4), 11.9, 24), k, "Y", (0, 0, BZ)) for k in (-20, -65, -110, 25)]); g.add("bolt", bb, SB, tag="bolt", uv=1.3)
g.add("bolt", lathe([(0, 0), (0, 3.2), (.8, 4), (5, 4), (5, 11.4), (6.4, 13.2), (9, 14.2), (20, 14.8), (22, 14.2), (22, 0)], (0, -63.8, BZ), seg=34), BK, tag="shroud", uv=1.2); g.add("bolt", lathe([(0, 0), (0, 14.9), (.5, 15.2), (2.5, 15.2), (3, 14.9), (3, 0)], (0, -50.6, BZ), seg=34), "flag_red", tag="ring", uv=1.2)
g.add("bolt", box((10, -12, 70), (15, 19, 14)), SB, bevel=2.0, seg=2, tag="handle"); g.add("bolt", sweep(spline([(9, -12, 69), (24, -12.6, 60), (38, -15, 50.5), (52, -18.5, 40)], 4), 5.2, 14), SB, tag="handle", uv=1.2)
GV = lathe([(-29, 0), (-29, 9.6), (-28.2, 11.4), (-26, 12.6), (-20.4, 13.0), (-19.8, 11.9), (-18.4, 11.9), (-17.8, 13.4), (-12, 14.2), (-6.4, 14.0), (-6.4, 13.0), (6.4, 13.0), (6.4, 14.0), (12, 14.2), (17.8, 13.4), (18.4, 11.9), (19.8, 11.9), (20.4, 13.0), (26, 12.6), (28.2, 11.4), (29, 9.6), (29, 0)], (0, 0, 0), seg=24); g.add("bolt", xform(GV, Matrix.Translation((57, -19.6, 36.4)) @ Matrix.Rotation(math.radians(9), 4, "Z")), "mahogany", tag="gavel", uv=1.35)
GB = lathe([(-6.3, 12.6), (-6.3, 14.4), (-5.6, 15.0), (-4.0, 15.0), (-3.6, 14.6), (3.6, 14.6), (4.0, 15.0), (5.6, 15.0), (6.3, 14.4), (6.3, 12.6)], (0, 0, 0), seg=30, closed=True); g.add("bolt", xform(GB, Matrix.Translation((57, -19.6, 36.4)) @ Matrix.Rotation(math.radians(9), 4, "Z")), "brass_old", tag="gavelband", uv=1.4)

# ------------------------------------------------------------------ barrel: slides as one piece, 34 mm back at every shot
br = lathe([(0, 0), (0, 19.0), (300, 18.0), (302, 17.0), (356, 15.6), (552, 14.6), (552, 0)], (0, 332, BZ), seg=36); cut(br, *[rot(prism(stadium(724, BZ, 858, BZ, 3.0, 4), 12.4, 30), 60 * k + 30, "Y", (0, 0, BZ)) for k in range(6)]); g.add("slide", br, BK, tag="barrel", uv=.85)
g.add("slide", lathe([(0, 17), (0, 24.6), (1, 25.4), (9, 25.4), (10.6, 23.8), (10.6, 21.6), (17, 20.8), (18, 19.6), (18, 16)], (0, 652, BZ), seg=36, closed=True), SB, tag="collar2", uv=.9); g.add("slide", sweep(helix((0, 497, BZ), 21.8, 15.2, 10.2, "Y", 13), 2.6, 6), "steel", tag="spring", hard=70, uv=.8)
MB, ME = 880.0, 1010.0
mz = prism(sym([(0, BZ - 26), (20, BZ - 26, 4), (34, BZ - 13, 5), (34, BZ + 13, 5), (20, BZ + 26, 4), (0, BZ + 26)]), MB, ME, "Y"); cut(mz, cyl((0, MB - 5, BZ), 8.2, 160, seg=24), lathe([(0, 8.0), (0, 8.4), (6, 14.4), (12, 14.4), (12, 8.0)], (0, ME - 6, BZ), seg=28, closed=True))
for k in range(3):
    y = MB + 30 + 35 * k
    for s in (-1, 1): cut(mz, prism([(s * 11, y + 12), (s * 11, y + 33.5), (s * 44, y + 13.5), (s * 44, y - 8)][::1 if s > 0 else -1], BZ - 18, BZ + 18, "Z"))
g.add("slide", mz, BK, bevel=.9, tag="brake", uv=1.25); g.add("slide", lathe([(0, 14), (0, 20.6), (2, 22.4), (13, 22.4), (15, 21.4), (15, 14)], (0, MB - 14, BZ), seg=36, closed=True), "steel", tag="locknut", uv=.9)
for a in range(6): g.add("slide", place(box((0, 0, 0), (4.4, 10, 1.8)), (22.6 * math.cos(a * math.pi / 3 + .5), MB - 7, BZ + 22.6 * math.sin(a * math.pi / 3 + .5)), (math.cos(a * math.pi / 3 + .5), 0, math.sin(a * math.pi / 3 + .5))), "steel", bevel=.5, tag="locknut", share="ln")

# ------------------------------------------------------------------ magazine with four giant rounds behind a slot
mb = prism(rrect(0, 124, 30.4, 131, 4), -70, 46, "Z"); cut(mb, prism(rrect(0, 124, 26, 126, 2), -66, 60, "Z")); cut(mb, *[prism(rrect(y, -29, w, 58, 4), -40, 40) for y, w in ((90, 13),)])
for s in (-1, 1): cut(mb, prism(fillet([(112, 2, 4), (176, 2, 4), (176, -58, 4), (112, -58, 4)]), *((14.0, 30) if s > 0 else (-30, -14.0))))
g.add("mag", mb, BK, bevel=.7, tag="mag", uv=1.15); g.add("mag", prism(fillet([(54, -68, 1), (194, -68, 1), (197, -75, 3), (191, -82, 4), (58, -82, 4), (51, -75, 3)]), -17.8, 17.8), PO, bevel=1.6, seg=2, tag="magfoot", uv=1.0)
for k in range(4):
    z = 40.6 - 21.2 * k; g.add("mag", lathe([(0, 0), (0, 9.9), (.9, 10.2), (1.6, 9.9), (2.2, 8.9), (4.0, 8.9), (4.8, 10.0), (72, 9.4), (82, 6.6), (92, 6.5), (92, 0)], (0, 66, z), seg=18 if k == 0 else 12), "brass", tag="round", uv=.8, share=None if k == 0 else "rd")
    if k == 0: g.add("mag", lathe([(91, 0), (91, 6.2), (100, 6.0), (112, 3.6), (121, .9), (121.4, 0)], (0, 66, z), seg=16), "copper", tag="round", uv=.8)
g.add("mag", box((0, 128, -48), (25, 120, 6)), "flag_red", tag="follower")

# ------------------------------------------------------------------ bipod folded forward, short rail for a laser, basket handle
g.rail("body", 398, 448, (0, 0, Z0 + .2), (0, 0, -1), "alu_hard", uv=.9)
bk = prism(fillet([(466, 38), (512, 38), (512, 26, 3), (504, 16, 5), (474, 16, 5), (466, 26, 3)]), -20, 20); cut(bk, box((0, 494, 14), (12, 60, 30))); g.add("body", bk, BK, bevel=1.4, seg=2, tag="podblock"); g.add("body", cyl((-24, 488, 25), 4.2, 48, "X", 16, .5), "steel", tag="podpin")
for s in (-1, 1):
    a, b = np.array((s * 16.5, 488, 25.0)), np.array((s * 13.0, 752, 33.0)); u = (b - a) / np.linalg.norm(b - a); L = float(np.linalg.norm(b - a)); P = lambda o: place(o, tuple(a), tuple(u), (1, 0, 0))
    g.add("body", P(lathe([(-9, 0), (-9, 6), (-7, 8.4), (0, 8.8), (4, 8.4), (8, 7.8), (126, 7.8), (127, 9.4), (138, 9.4), (140, 7.6), (140, 0)], axis="Z", seg=20)), BK, tag="leg", uv=.9, share="leg"); g.add("body", P(cyl((0, 0, 139), 5.6, L - 139 - 18, "Z", 16)), SB, tag="leg2", uv=.8, share="leg2")
    ft = P(lathe([(L - 20, 0), (L - 20, 7.4), (L - 16, 8.6), (L - 4, 9.6), (L + 6, 9.2), (L + 9, 7.0), (L + 9, 0)], axis="Z", seg=18)); g.add("body", ft, RU, tag="foot", uv=.8, share="foot"); g.add("body", P(sweep(helix((0, 0, 12), 9.6, 5.6, 6.2, "Z", 9), 1.2, 4)), "steel", tag="legspring", share="lsp", hard=70, uv=.7)
    g.add("body", place(bolt((0, 0, 0), (0, 0, 1), 5.4, 3.4, "button", 14), tuple(a + u * 132 + np.array((s * 9.2, 0, 0))), (s, 0, 0)), "steel", tag="legbutton", share="lbt")
for y in (352, 486):                                                        # two wires hinged at the upper left edge, folded down to the side
    g.add("body", tube((-25.6, y - 7, TOP + 3.4), 5.0, 2.4, 14, "Y", 18, .5), BK, tag="hinge", uv=.8, share="hinge"); g.add("body", box((-20.6, y, TOP + .8), (12, 14, 3.4)), BK, bevel=.8, tag="hinge", share="hfoot")
inn = 8.0; hp = [(-25.6, 352, TOP + 3.4), (-33, 352, TOP + 1.6), (-42.4, 352, 95), (-47.6, 352.6, 84), (-49.4, 357, 76.4), (-49.8, 366, 74.4), (-49.8, 419, 74.4), (-49.8, 472, 74.4), (-49.4, 481, 76.4), (-47.6, 485.4, 84), (-42.4, 486, 95), (-33, 486, TOP + 1.6), (-25.6, 486, TOP + 3.4)]
g.add("body", sweep(spline(hp, 5), 2.5, 9), "chrome", tag="wire", hard=64, uv=.9)
hg = s_add(s_cyl((-49.8, 372, 74.4), (-49.8, 466, 74.4), 10.4, 2.5), *[s_ell((-50.6, y, 73.4), (11.4, 12, 11.6)) for y in (387, 408, 430, 451)], k=5); mold(g, "body", hg, (-64, 369, 60), (-36, 469, 88), "basket_red", vox=1.05, tris=1250, tag="handle2", uv=1.2)

# ------------------------------------------------------------------ the scope
S = "scope8"
tb = lathe([(-96, 0), (-96, 22.0), (-94.4, 23.6), (-66, 23.6), (-62, 22.4), (-34, 22.4), (-27, 18.4), (196, 18.4), (236, 34.6), (246, 35.4), (326, 35.4), (327.6, 34.0), (327.6, 0)], (0, 0, SC), seg=40); cut(tb, lathe([(-120, 0), (-120, 19.2), (-87, 19.2), (-87, 17.0), (202, 17.0), (240, 31.8), (350, 31.8), (350, 0)], (0, 0, SC), seg=40)); g.add(S, tb, "alu_hard", tag="tube", uv=1.1)
g.add(S, lathe([(-86.8, 16.2), (-86.8, 17.2), (203, 17.2), (241, 32.0), (270, 32.0), (270, 31.2), (240, 31.2), (203, 16.2)], (0, 0, SC), seg=26, closed=True), "hole", tag="inside", uv=.35); g.add(S, tube((0, -90, SC), 19.4, 16.4, 3, "Y", 40), SD, tag="tube", uv=.8); g.add(S, tube((0, 272, SC), 31.9, 29.6, 3, "Y", 36), SD, tag="tube", uv=.6)
for y0, r in ((-88.6, 19.1), (272.6, 31.6)): g.add(S, lathe([(0, 0), (0, r), (1.2, r), (1.2, 0)], (0, y0, SC), seg=32), "optic", material="optic_glass", tag="glass")
fo = knurl_ring((0, -95, SC), 25.0, 20, 26, "Y", 1.2); cut(fo, cyl((0, -130, SC), 22.0, 90, "Y", 40)); g.add(S, fo, RU, tag="focus"); mr = knurl_ring((0, -54, SC), 25.2, 16, 24, "Y", 1.1); cut(mr, cyl((0, -90, SC), 21.0, 90, "Y", 40)); g.add(S, mr, SD, tag="power"); lv = prism(fillet([(-51, 0, 1), (-41, 0, 1), (-42.6, 15, 2.6), (-49.4, 15, 2.6)]), -4, 4); move(lv, (0, 0, SC + 24)); rot(lv, -48, "Y", (0, 0, SC)); g.add(S, lv, "alu_hard", bevel=1.0, seg=2, tag="power")
sd = prism(sym([(0, SC - 23), (15, SC - 23, 5), (23, SC - 14, 5), (23, SC + 14, 5), (15, SC + 23, 5), (0, SC + 23)]), 74, 118, "Y"); cut(sd, cyl((0, 40, SC), 17.6, 120, "Y", 40)); g.add(S, sd, "alu_hard", bevel=1.7, seg=2, tag="saddle", uv=1.15)
def turret(at, out, r, h):
    g.add(S, place(lathe([(-1, 0), (-1, r + 1.6), (3.0, r + 1.6), (3.6, r + .8), (3.6, 0)], axis="Z", seg=22), at, out), "alu_hard", tag="turret", uv=1.2); g.add(S, place(lathe([(3.4, 0), (3.4, r - .4), (3.9, r), (13.0, r), (13.4, r - .4), (13.4, 0)], axis="Z", seg=24), at, out), "alu_hard", tag="dial", uv=1.4)
    g.add(S, place(knurl_ring((0, 0, 13.2), r + .7, h - 16, 12, "Z", 1.5), at, out), "alu_hard", tag="turret", uv=1.1); g.add(S, place(lathe([(h - 3, 0), (h - 3, r - .3), (h - 1, r - .9), (h, r - 2.4), (h, 0)], axis="Z", seg=22), at, out), "alu_hard", tag="turret", uv=1.2)
turret((0, 96, SC + 22.6), (0, 0, 1), 17.0, 33); turret((22.6, 96, SC), (1, 0, 0), 14.6, 25); turret((-22.6, 96, SC), (-1, 0, 0), 16.4, 20)
# mount: one long foot, two rings with four screws each, two clamp nuts, a spirit level from the hardware aisle on the rear ring
zf = TOP + RAIL_H; mt = prism(sym([(0, zf - 8.6), (9.2, zf - 8.6, .5), (13.6, zf - 4.6, 1), (13.6, zf + 5, 2), (10.4, zf + 11, 3), (0, zf + 11)]), 2, 190, "Y"); cut(mt, prism([(-10.9, zf - 2.6), (-8.0, zf + .2), (8.0, zf + .2), (10.9, zf - 2.6), (7.9, zf - 5.8), (7.9, zf - 20), (-7.9, zf - 20), (-7.9, zf - 5.8)], -10, 210, "Y"), *[prism(rrect(y, zf + 8.6, 30, 13, 5), -40, 40) for y in (66, 126)]); g.add(S, mt, "alu_hard", bevel=.8, tag="mount", uv=1.0)
for y in (24, 168):
    r1 = tube((0, y - 13, SC), 23.0, 18.0, 26, "Y", 30); join(r1, box((-22.0, y, SC + 1), (9, 26, 13)), box((22.0, y, SC + 1), (9, 26, 13)), prism(sym([(0, zf + 9), (10.4, zf + 9), (14, SC - 14), (0, SC - 14)]), y - 13, y + 13, "Y")); cut(r1, cyl((0, y - 20, SC), 18.3, 44, "Y", 30), box((0, y, SC + 1), (70, 34, 1.1))); g.add(S, r1, "alu_hard", bevel=.8, tag="ring", uv=1.1)
    for s in (-1, 1):
        for d in (-7.4, 7.4): g.add(S, bolt((s * 23.0, y + d, SC + 7.5), (0, 0, 1), 6.0, 3.0, "hex", 12), "steel", share="rs2", tag="screw")
    g.add(S, place(prism(ngon(0, 0, 8.4, 6), 0, 5.4, "Z"), (-13.4, y, zf - 1), (-1, 0, 0)), "steel", bevel=.7, share="nut", tag="nut"); g.add(S, cyl((-20.6, y, zf - 1), 3.0, 3, "X", 14, .5), "steel", share="nutend", tag="nut")
lb = prism(fillet([(12, SC + 20), (36, SC + 20), (36, SC + 33, 3), (12, SC + 33, 3)]), -16, 16); cut(lb, prism(rrect(0, SC + 28.6, 24, 6.4, 3), 0, 20, "Y"), prism(rrect(0, 24, 22, 11, 3), SC + 29, SC + 50, "Z")); g.add(S, lb, "alu_hard", bevel=.9, seg=2, tag="level"); g.add(S, cyl((-12.4, 19.0, SC + 28.4), 3.9, 24.8, "X", 18, .6), "vial", tag="vial", uv=1.4); g.add(S, lathe([(-4.4, 0), (-3.4, 2.2), (0, 3.0), (3.4, 2.2), (4.4, 0)], (1.4, 18.2, SC + 29.6), axis="X", seg=14), "vial_air", tag="vialair", uv=1.4)
for x in (-6.4, 6.4): g.add(S, tube((x - .4, 19.0, SC + 28.4), 4.15, 3.6, .8, "X", 18), PO, tag="vialring", share="vr")
OUT = lambda o: rot(o, 82, "Y", (0, 0, SC)); g.add(S, tube((0, 314, SC), 37.4, 35.2, 13, "Y", 40, .6), RU, tag="capring", uv=.8); ld = lathe([(0, 0), (0, 35.8), (.8, 36.8), (4.4, 36.8), (5.2, 35.8), (5.2, 33.6), (2.6, 32.8), (2.6, 0)], (0, 322, SC + 38.4 + 37.6), seg=36); rot(ld, 52, "X", (0, 322, SC + 38.4)); g.add(S, OUT(ld), RU, tag="cap", uv=.9); g.add(S, OUT(cyl((-8, 322, SC + 38.4), 3.4, 16, "X", 14, .4)), RU, tag="cap")

# ------------------------------------------------------------------ marks
g.label("final_sale", (-HW, 158, 70), "L", 322, 50, reach=2.5, wear=.75, only="beam"); g.label("final_sale", (HW, 258, 70), "R", 148, 23, reach=2.5, wear=.75, only="beam"); g.label("range_card", (-HW, -38, 69), "L", 50, 50, rot=1.2, reach=2.5, wear=.35, only="beam")
g.label("no_mercy", (HW, 258, 48.6), "R", 148, 10, reach=2.5, wear=.6, only="beam"); g.label("only4", (-15.2, 146, -27), "L", 56, 40, rot=2, reach=3, wear=.5, only="mag"); g.label("lot_no", (15.2, 144, -27), "R", 54, 40, rot=-2, reach=3, wear=.5, only="mag")
g.label("sold", (-13.6, -295, 20), "L", 72, 19, rot=90, reach=2, wear=.7, only="frame"); g.label("sold", (13.6, -295, 20), "R", 72, 19, rot=-90, reach=2, wear=.7, only="frame")
for k, s in enumerate(("GOING", "GOING", "GONE")): g.text(s, (0, MB + 26.5 + 35 * k, BZ + 26), "T", 9.2, .35, "white", only="brake", reach=3); g.text(s, (-34, MB + 21 + 35 * k, BZ), ((-1, 0, 0), (0, 0, 1)), 5.4, .3, "white", only="brake", reach=3); g.text(s, (34, MB + 21 + 35 * k, BZ), ((1, 0, 0), (0, 0, 1)), 5.4, .3, "white", only="brake", reach=3)
g.text("CAL. .50 PERCENT OFF", (-17, 694, BZ + 3), "L", 5.0, .2, "silver", only="barrel", reach=8); g.text("VALUE CENTER AUCTIONS", (-17, 694, BZ - 5), "L", 3.2, .2, "silver", only="barrel", reach=8)
g.text("S", (-18.6, 12.4, 34.0), "L", 3.2, .15, "white", only="housing", reach=2); g.text("F", (-18.6, -5.4, 34.0), "L", 3.2, .15, "red", only="housing", reach=2); g.text("SER. NO. 0001 OF 0001", (-18.6, 122, 24.6), "L", 4.0, .2, "silver", only="housing", reach=2); g.text("ALL SALES FINAL", (18.6, 122, 24.6), "R", 4.6, .2, "silver", only="housing", reach=2)
g.text("10x60", (-22.6, 52, SC + 5.5), "L", 4.6, 0, "white", font="print", only="tube", reach=8); g.text("HIGHEST BIDDER", (-22.6, 51, SC - 1.5), "L", 2.3, 0, "white", font="print", only="tube", reach=8); g.text("4   5   6", (0, 79, SC + 31.6), "K", 4.2, 0, "white", font="print", only="dial", reach=7); g.text("UP", (0, 79, SC + 24.4), "K", 2.6, 0, "white", font="print", only="turret", reach=7)
g.text("VALUE CENTER", (-60.6, 419, 74.4), "L", 5.4, -.35, only="handle2", reach=8); g.text("SOLD", (71.8, -17.4, 36.4), "R", 5.6, .25, "black", only="gavelband", reach=6)
for sd_ in "LR": g.stipple([(11, 14), (26, 4), (15, -20), (4, -50), (-1, -62), (-52, -62), (-40, -30), (-32, -6), (-22, 10)], sd_, "stipple", 1.5, .30, only="grip")
for s in (-1, 1): g.marks.append(dict(kind="seam", a=(s * 13.4, -192, 97), b=(s * 13.4, -178, 58), w=4.2, only="frame", heat=0))
g.marks.append(dict(kind="heat", at=(0, MB, BZ), axis=(0, 1, 0), t=(0, 130), only="brake", amount=.55))
for at_, r_, a_ in (((-27, 40, 39), 26, .8), ((-27, 210, 39), 34, .7), ((-27, 330, 100), 30, .8), ((-27, 505, 60), 34, .9), ((27, 505, 60), 34, .9), ((27, 30, 60), 30, .9), ((27, 178, 80), 26, .8), ((0, 440, 103), 40, .6), ((-27, -60, 100), 26, .8), ((27, -60, 40), 26, .8), ((0, -300, -55), 40, 1.0), ((0, -250, 98), 60, .6), ((0, -185, 60), 40, .7), ((0, -120, 10), 40, .6), ((0, 340, 37), 50, .7)): g.wear(at_, r_, a_, "chip")
g.wear((60, -20, 38), 28, .9, "rub"); g.wear((-50, 419, 76), 50, .7, "rub"); g.wear((0, 300, 40), 70, .8, "rub"); g.wear((0, 30, 40), 60, .7, "rub"); g.wear((0, 1000, BZ), 60, 1.0, "soot"); g.wear((0, 930, BZ), 60, .8, "soot"); g.wear((25, 100, 80), 60, .6, "brass"); g.wear((0, 96, SC + 50), 30, .6, "rub"); g.wear((0, 740, 32), 40, .7, "rub"); g.wear((0, -330, 20), 90, .5, "rub")
g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 300, 40), 76, .5, "smudge"); g.wear((0, -250, 110), 70, .5, "smudge"); g.wear((0, -300, -50), 60, .6, "dirt"); g.wear((0, 440, 40), 90, .4, "dirt"); g.marks.append(dict(kind="slide", at=(0, 60, BZ + 13), r=(14, 70), amount=.6, only=["bolt"])); g.marks.append(dict(kind="slide", at=(0, 560, BZ), r=(30, 26), amount=.5, only=["barrel"]))

g.socket("muzzle", (0, ME, BZ)); g.socket("eject", (27, 104, 82), fwd=(1, -.12, .45)); g.socket("sight", (0, 96, TOP + RAIL_H)); g.socket("iron_eye", (0, -176, SC)); g.socket("eye", (0, -176, SC), on="scope8"); g.socket("under", (0, 300, Z0), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 300, Z0)); g.socket("stock", (0, -348, 20)); g.socket("laser", (0, 423, Z0 + .2 - RAIL_H), up=(0, 0, -1))
g.extra.update(mid=(0, 140, 92), eye=(0, -176, SC), hold=dict(pos=(.104, .245, -.205), yaw=2.2, pitch=1.8, roll=-1.5))
done(g, ((0, -176, SC), (-110, -300, 230)))
