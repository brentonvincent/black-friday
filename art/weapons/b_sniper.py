"""Layaway - long bolt rifle. Theme: something nice that somebody paid off for years: laminated wood in store green, walnut and grey, polished bolt, big scope,
and the layaway tag still tied to it (47 of 48 payments). 5 rounds. Fitted 8x scope is its own part; bolt turns about the bore axis, then slides back."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *

BORE, TOP, SC = 72.0, 91.0, 137.0                                       # bore line, rail plane, scope axis
g = Gun("wpn_sniper")
g.part("bolt", (0, -10, BORE)); g.part("mag", (0, 124, 20)); g.part("magx", (0, 124, 20), socket=False); g.part("trigger", (0, 40, 32)); g.part("scope8", (0, 90, TOP + 9))
SD, BR = "steel_dark", "steel_bright"
R = lambda ob, k: rot(ob, k, "Y", (0, 0, BORE))

# ------------------------------------------------------------------ action
ac = lathe([(0, 10.4), (0, 15.4), (1.6, 17), (258, 17), (260, 16), (260, 10.4)], (0, -64, BORE), seg=48, closed=True)
cut(ac, prism(fillet([(30, 68, 5), (124, 68, 5), (124, 84, 5), (30, 84, 5)]), 4, 40))   # ejection port, right
cut(ac, box2((2, -22, 40), (40, 0, 76)))                                 # handle notch
for y in (-52, 150): cut(ac, prism(stadium(y, BORE - 6, y + 30, BORE - 6, 2.4), -40, -16.0))                                               # gas ports, left
g.add("body", ac, SD, bevel=.5, tag="action", uv=1.15)
bs = prism(sym([(0, 82), (10.6, 82), (10.6, TOP), (0, TOP)]), -60, 194, "Y"); cut(bs, cyl((0, -80, BORE), 16.9, 300, "Y", 48)); g.add("body", bs, "alu", bevel=.4, tag="base")
for i, r in enumerate(rail(-60, 194, (0, 0, TOP - .4))): g.add("body", r, "alu", bevel=.4 if i else .3, tag="rail", uv=1.1 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
g.add("body", lathe([(0, 11), (0, 18.6), (1, 19.6), (7, 19.6), (8, 18.6), (8, 11)], (0, 196, BORE), seg=40, closed=True), SD, tag="lug")

# ------------------------------------------------------------------ barrel with six flutes, brake with three slanted chambers
br = lathe([(0, 0), (0, 15.8), (46, 15.8), (96, 12.0), (560, 10.6), (578, 10.6), (578, 0)], (0, 203, BORE), seg=36)
cut(br, *[R(prism(stadium(336, BORE, 700, BORE, 2.7, 4), 8.6, 24), 60 * k + 30) for k in range(6)]); g.add("body", br, SD, tag="barrel", uv=.75)
mz = lathe([(0, 5), (0, 11.0), (1.2, 12.2), (8, 12.2), (9.5, 13.6), (66, 13.6), (69, 11.4), (69, 5.0)], (0, 781, BORE), seg=32, closed=True)
for s in (-1, 1): cut(mz, *[prism([(795 + 16 * k, BORE - 8.4), (803 + 16 * k, BORE - 8.4), (808 + 16 * k, BORE + 8.4), (800 + 16 * k, BORE + 8.4)], 4.2 if s > 0 else -30, 30 if s > 0 else -4.2) for k in range(3)])
cut(mz, *[cyl((x, 800 + 16 * k, BORE), 1.6, 30, "Z", 6) for k in range(3) for x in (-4, 4)]); g.add("body", mz, SD, bevel=.4, seg=1, tag="muzzle", uv=1.15, where=lambda c: not (c[2] > BORE + 3 and abs(abs(c[0]) - 4) < 2.2 and min(abs(c[1] - 800 - 16 * k) for k in range(3)) < 2.2))

# ------------------------------------------------------------------ stock: one laminated piece, thumbhole
hw = swell([-330, -270, -170, -100, -40, 60, 180, 300, 440], [20, 18.5, 16.5, 17, 20, 23.5, 25, 24.5, 21], 70)
fore = s_ext([(440, 63, 3), (-64, 63, 3), (-72, 30, 10), (30, 24, 14), (80, 15, 12), (186, 14, 30), (420, 23, 12), (440, 36, 10)], -30, 30, r=7.0, half=hw)
butt = s_ext([(-40, 60, 6), (-168, 60, 10), (-182, 66, 10), (-316, 70, 2), (-316, -58, 8), (-286, -58, 14), (-232, -34, 30), (-140, -14, 40), (-70, -44, 24), (-40, -50, 10)], -30, 30, r=7.5, half=hw)
gr = s_grip((0, 14, 44), (0, -26, -62), [(0, 27, 30, 17.5), (.2, 21.5, 26, 16.4), (.36, 24.2, 25.5, 17.2), (.48, 22.4, 25.5, 17.8), (.6, 24.4, 26, 17.6), (.72, 22.8, 26, 17), (.88, 26, 28, 16.8), (1, 30, 32, 17.4)], 2.35, 6, soft=9)
hole = s_ext([(-38, 45, 9), (-70, 50, 12), (-104, 40, 16), (-112, 14, 18), (-92, -14, 20), (-62, -30, 12), (-50, -18, 14), (-34, 14, 20)], -40, 40, r=.5)
inlet = s_add(s_cyl((0, -70, BORE), (0, 210, BORE), 17.5, .4), s_cyl((0, 200, BORE), (0, 460, BORE), 14.6, .4), s_box((-13.4, 84, -20), (13.4, 164, 70), 2), s_box((-9, 14, 20), (9, 78, 70), 2), k=.5)
wood = s_sub(s_add(fore, s_add(butt, gr, k=16), k=16), hole, k=13)
wood = s_sub(wood, inlet, k=1.0)
mold(g, "body", wood, (-28, -318, -68), (28, 442, 70), "laminate", vox=1.5, tris=6300, tag="stock", uv=1.0)
for s in (-1, 1):                                                          # metal accessory strip let into each side of the fore-end
    st = prism(stadium(236, 39, 396, 39, 6.6, 8), 19.6, 24.6); cut(st, *[prism(stadium(248 + 38 * k, 39, 270 + 38 * k, 39, 3.0, 5), 10, 40) for k in range(4)]); rot(st, .95, "Z", (0, 316, 0)); st = st if s > 0 else flip(st); g.add("body", st, "alu", bevel=.5, tag="strip")

# recoil pad with spacers, adjustable cheek piece on two posts
for y0, y1, m, k in ((-319.5, -315.5, SD, .2), (-323.5, -319.5, "polymer_grey", .3)): g.add("body", prism(rrect(0, 6, 39, 128, 9), y0, y1, "Y"), m, bevel=k, tag="spacer")
pad = prism(fillet([(-323, -58, 1), (-323, 70, 1), (-332, 69, 5), (-337, 46, 20), (-335.5, 6, 60), (-337, -36, 14), (-332, -58, 5)]), -19.6, 19.6); cut(pad, *[box((0, -338, -46 + 9.4 * k), (60, 8, 3.4)) for k in range(12)]); g.add("body", pad, "rubber", bevel=1.4, tag="pad", uv=.8)
ck = s_ext([(-184, 72, 5), (-180, 88, 9), (-198, 95, 14), (-296, 95, 12), (-306, 84, 6), (-302, 72, 4)], -30, 30, r=5.5, half=swell([70, 78, 88, 96], [18.5, 18, 15.5, 13], 8, 2))
mold(g, "body", s_sub(ck, s_box((-9, -310, 56), (9, -170, 76), 2), k=1), (-21, -310, 68), (21, -176, 98), "rubber", vox=1.3, tris=1200, tag="cheek", uv=.95)
for y in (-212, -272): g.add("body", cyl((0, y, 58), 5.2, 26, "Z", 18, .4), BR, tag="post", uv=.8)
g.add("body", place(knurl_ring((0, 0, 0), 9.0, 9, 20, "Z", .9), (15.5, -242, 46), (1, 0, 0)), SD, tag="knob"); g.add("body", place(cyl((0, 0, 0), 5.8, 10.2, "Z", 20, .7), (15.5, -242, 46), (1, 0, 0)), "steel", tag="knob")

# ------------------------------------------------------------------ bottom metal, trigger guard, release
bm_ = prism(fillet([(-6, 24, 1), (170, 24, 1), (180, 15, 4), (172, 10.6, 3), (90, 9.4, 2), (74, 17, 6), (14, 21, 8)]), -14.6, 14.6); cut(bm_, prism(rrect(0, 124, 24.6, 79, 3), -10, 40, "Z"), box((0, 40, 20), (8.4, 26, 30))); g.add("body", bm_, "alu", bevel=.9, seg=2, tag="bottom")
gd = prism(fillet([(11, 21), (19, 2, 7), (30, -8.6, 8), (58, -8.6, 9), (74, 4, 9), (82, 14, 4), (82, 19), (74, 19), (69, 7.6, 6), (56, -3.2, 6), (33, -3.2, 5), (25.5, 5, 6), (20, 21)]), -6.6, 6.6); g.add("body", gd, "alu", bevel=1.1, seg=2, tag="guard")
g.add("body", prism(fillet([(75.5, 12, 2), (84, 12, 2), (83.4, -4, 2.6), (78, -4, 2.6)]), -7, 7), SD, bevel=.8, tag="release")
tr = prism(fillet([(34, 38), (43, 38), (43.6, 27, 5), (40.4, 17.5, 9), (43.2, 5.5, 2), (40, 3.4, 1.5), (34.6, 13, 7), (33.8, 27, 6)]), -3.6, 3.6); g.add("trigger", tr, BR, bevel=1.0, seg=2, tag="trigger")
sf = prism(fillet([(-52, 60, 3), (-38, 60, 3), (-38, 66, 3), (-52, 66, 3)]), 17, 22); g.add("body", sf, "steel", bevel=.8, tag="safety"); g.add("body", place(cyl((0, 0, -1), 1.7, 1.4, "Z", 12), (22, -45, 63), (1, 0, 0)), "paint_red", tag="safety", uv=1.3)
for y in (-250, 400): g.add("body", cyl((0, y, 23.4 if y > 0 else -48), 4.6, 6, "Z", 16, .5) if y > 0 else cyl((0, y, -49.5), 4.6, 8, "Z", 16, .5), "steel", tag="stud", share="stud"); zz = 17.5 if y > 0 else -49; g.add("body", sweep(spline([(-9, y, zz), (-9.5, y, zz - 7), (0, y, zz - 10), (9.5, y, zz - 7), (9, y, zz), (0, y, zz + .5)], 3.6, True), 1.5, 7, closed=True), "steel", tag="stud", share="loop", hard=64)

# ------------------------------------------------------------------ bolt: polished body, handle with a big knob, shroud with cocking pin
bb = lathe([(0, 0), (0, 9.8), (8, 9.8), (9, 8.9), (15, 8.9), (16, 9.9), (150, 9.9), (150, 0)], (0, -30, BORE), seg=40); cut(bb, *[R(prism(stadium(8, BORE, 112, BORE, 1.5, 3), 8.6, 20), k) for k in (0, 45, -45, 90)])
g.add("bolt", bb, BR, tag="bolt", uv=1.2)
g.add("bolt", lathe([(0, 0), (0, 3.4), (1, 4), (4, 4), (4, 9.6), (5.5, 11.6), (26, 13.2), (27.4, 12.6), (27.4, 0)], (0, -93.4, BORE), seg=32), SD, tag="shroud", uv=1.2); g.add("bolt", cyl((0, -95.6, BORE), 2.4, 6, "Y", 14, .5), "paint_red", tag="pin", uv=1.4)
hd = sweep(spline([(5, -11, 71), (18, -11.5, 64), (30, -14, 54), (41, -19, 43.5)], 3.5), 5.0, 14); g.add("bolt", hd, BR, tag="handle", uv=1.2); g.add("bolt", box((9, -11, 71), (13, 16, 10)), BR, bevel=1.5, seg=2, tag="handle")
d_ = np.array((11.0, -5.0, -10.5)); d_ /= np.linalg.norm(d_); kb = lathe([(0, 0), (0, 5.4), (3, 6.6), (12, 10.6), (15, 11.6), *[q for t in (17.5, 20.7, 23.9, 27.1) for q in ((t, 11.6), (t + .35, 12.25), (t + 1.35, 12.25), (t + 1.7, 11.6))], (31, 11.6), (34, 10.4), (35.4, 7.6), (35.6, 0)], axis="Z", seg=22)
kn = place(kb, (37.5, -17.4, 47), tuple(d_)); g.add("bolt", kn, "polymer", tag="knob", uv=1.3)

# ------------------------------------------------------------------ magazines
def magazine(part, zb):
    b = prism(rrect(0, 124, 23.0, 77, 2.4), zb + 8, 46, "Z"); cut(b, prism(rrect(0, 126, 14.4, 62, 1.5), 34, 60, "Z"))
    for s in (-1, 1): cut(b, prism(fillet([(96, 6, 2), (152, 6, 2), (152, zb + 14, 2), (96, zb + 14, 2)]), 10.7 if s > 0 else -30, 30 if s > 0 else -10.7))
    g.add(part, b, SD, bevel=.6, tag="mag"); f = prism(fillet([(82, zb + 9, 1), (166, zb + 9, 1), (169, zb + 3, 3), (164, zb, 3), (84, zb, 3), (79, zb + 3, 3)]), -14.2, 14.2); g.add(part, f, "polymer", bevel=1.2, seg=2, tag="mag")
    for s in (-1, 1): g.add(part, prism([(88, 44), (150, 44), (150, 47), (92, 47)], *((-10.4, -5.6) if s < 0 else (5.6, 10.4))), SD, bevel=.4, tag="mag", uv=.7)
    g.add(part, lathe([(0, 0), (0, 5.9), (1.4, 5.9), (2, 5.1), (3.2, 5.1), (4, 6.0), (40, 5.7), (46, 4.2), (52, 4.15), (52, 0)], (0, 91, 43), seg=18), "brass", tag="round", uv=.8); g.add(part, lathe([(51, 0), (51, 3.9), (57, 3.7), (65, 2.0), (69.5, .5), (69.7, 0)], (0, 91, 43), seg=16), "copper", tag="round", uv=.8)
magazine("mag", -26); magazine("magx", -62)

# ------------------------------------------------------------------ the 8x scope
S = "scope8"
tb = lathe([(-92, 0), (-92, 20.4), (-90.6, 21.8), (-64, 21.8), (-60, 20.8), (-33, 20.8), (-27, 17), (200, 17), (238, 31.4), (246, 32), (322, 32), (323.4, 30.8), (323.4, 0)], (0, 0, SC), seg=44)
cut(tb, lathe([(-110, 0), (-110, 17.8), (-84, 17.8), (-84, 15.7), (204, 15.7), (240, 28.6), (342, 28.6), (342, 0)], (0, 0, SC), seg=48)); g.add(S, tb, "alu", tag="tube", uv=1.05)                       # really open: you can look through it
g.add(S, lathe([(-83.8, 15.0), (-83.8, 15.9), (205, 15.9), (241, 28.8), (267.8, 28.8), (267.8, 28.0), (240, 28.0), (205, 15.0)], (0, 0, SC), seg=40, closed=True), "hole", tag="inside", uv=.35)
g.add(S, tube((0, -86, SC), 17.9, 15.2, 3, "Y", 48, .3), SD, tag="tube", uv=.8); g.add(S, tube((0, 268, SC), 28.7, 26.6, 3, "Y", 48, .3), SD, tag="tube", uv=.6)
for y0, r in ((-85, 17.7), (268.6, 28.4)): g.add(S, lathe([(0, 0), (0, r), (1.2, r), (1.2, 0)], (0, y0, SC), seg=40), "optic", material="optic_glass", tag="glass")
fo = knurl_ring((0, -91, SC), 23.0, 17, 40, "Y", .9); cut(fo, cyl((0, -120, SC), 20.4, 80, "Y", 40)); g.add(S, fo, "rubber", tag="focus"); mr = knurl_ring((0, -52, SC), 23.4, 15, 44, "Y", .8); cut(mr, cyl((0, -80, SC), 19.4, 80, "Y", 40)); g.add(S, mr, SD, tag="power")
fin = prism(fillet([(-51, 0, 1), (-39, 0, 1), (-40.5, 15, 2.6), (-49.5, 15, 2.6)]), -4, 4); move(fin, (0, 0, SC + 22)); rot(fin, -52, "Y", (0, 0, SC)); g.add(S, fin, "alu", bevel=1.0, seg=2, tag="power")
sd = prism(sym([(0, SC - 21), (13, SC - 21, 5), (21, SC - 13, 5), (21, SC + 13, 5), (13, SC + 21, 5), (0, SC + 21)]), 74, 116, "Y"); cut(sd, cyl((0, 40, SC), 16.4, 110, "Y", 40)); g.add(S, sd, "alu", bevel=1.6, seg=2, tag="saddle", uv=1.15)
def turret(at, out, r, h, cap=True):
    p = [(-1, 0), (-1, r + 1.4), (3.4, r + 1.4), (4, r + .6), (4, r - .8), (5, r - .8), (5, 0)]; g.add(S, place(lathe(p, axis="Z", seg=30), at, out), "alu", tag="turret", uv=1.2)
    q = lathe([(4.6, 0), (4.6, r), (12.4, r), (12.8, r - .4), (12.8, 0)], axis="Z", seg=30); g.add(S, place(q, at, out), "alu", tag="dial", uv=1.35)
    k = knurl_ring((0, 0, 12.6), r + .5, h - 15, 24, "Z", .9); g.add(S, place(k, at, out), "alu", tag="turret", uv=1.1); g.add(S, place(lathe([(h - 2.6, 0), (h - 2.6, r - .4), (h - 1, r - .8), (h, r - 2.2), (h, 4.2), (h - .8, 3.6), (h - .8, 0)], axis="Z", seg=30), at, out), "alu", tag="turret", uv=1.2)
turret((0, 95, SC + 20.6), (0, 0, 1), 15.6, 27); turret((20.6, 95, SC), (1, 0, 0), 13.6, 22); turret((-20.6, 95, SC), (-1, 0, 0), 15.6, 19)
g.add(S, place(knurl_ring((0, 0, 18.6), 9.2, 8, 22, "Z", .7), (-20.6, 95, SC), (-1, 0, 0)), "rubber", tag="turret")
for y in (16, 164):
    b = prism([(-13.4, -7.4), (-13.4, 5), (-11.4, 7.6), (-8, 9), (-8, SC - TOP - 9 - 15), (8, SC - TOP - 9 - 15), (8, 9), (11.4, 7.6), (13.4, 5), (13.4, -7.4), (9.4, -4.6), (11.2, -2.9), (8.6, -.1), (-8.6, -.1), (-11.2, -2.9), (-9.4, -4.6)], y - 11, y + 11, "Y"); move(b, (0, 0, TOP + 9)); r1 = tube((0, y - 11, SC), 21.2, 16.6, 22, "Y", 36); join(r1, box((-20.6, y, SC + 1), (9, 22, 11)), box((20.6, y, SC + 1), (9, 22, 11)), b); cut(r1, cyl((0, y - 20, SC), 16.9, 40, "Y", 28)); cut(r1, box((0, y, SC + 1), (70, 30, 1.0))); g.add(S, r1, "alu", bevel=.7, tag="ring", uv=1.1)
    for s in (-1, 1):
        for d in (-6, 6): g.add(S, bolt((s * 22.2, y + d, SC + 6.5), (0, 0, 1), 5.4, 2.6, "torx", 12), "steel", share="rs", tag="screw")
    g.add(S, bolt((-13.4, y, TOP + 9), (-1, 0, 0), 9.5, 4.6), "steel", share="rn", tag="screw")
hc = tube((0, 312, SC), 34.0, 31.8, 11, "Y", 48, .5); g.add(S, hc, "rubber", tag="capring", uv=.8); g.add(S, cyl((-7, 320, SC + 35.6), 3.2, 14, "X", 14, .4), "rubber", tag="cap")
ld = lathe([(0, 0), (0, 32.4), (.8, 33.4), (4.2, 33.4), (5, 32.4), (5, 30.4), (2.4, 29.6), (2.4, 0)], (0, 319, SC + 35.6 + 34.5), seg=44); rot(ld, -24, "X", (0, 320, SC + 35.6)); g.add(S, ld, "rubber", tag="cap", uv=.9)

# ------------------------------------------------------------------ the layaway tag on its string
tg = prism(fillet([(-16, -58, 1.5), (16, -58, 1.5), (16, 2, 1), (9, 9, 1), (-9, 9, 1), (-16, 2, 1)]), -.35, .35, "Y"); cut(tg, cyl((0, -3, 3), 2.4, 6, "Y", 16)); rot(tg, -90, "Z"); rot(tg, 9, "Y"); rot(tg, 5, "X"); at = (-26.0, -4, 111); move(tg, at); g.add("body", tg, "card", tag="tag", uv=1.5)
g.add("body", cable([(-27.4, -4, 114), (-26.4, 0, 122), (-20, 6, 121), (-14, 8, 113), (-17, 6, 106), (-24.4, -2, 112)], .75, 6, 3), "string", tag="string", hard=64)

# ------------------------------------------------------------------ sockets, marks, wear
g.socket("muzzle", (0, 850, BORE)); g.socket("suppressor", (0, 780, BORE)); g.socket("eject", (17, 76, 78), fwd=(1, -.15, .5)); g.socket("sight", (0, 90, TOP + 9)); g.socket("iron_eye", (0, -172, SC)); g.socket("eye", (0, -172, SC), on="scope8")
g.socket("under", (0, 330, 18), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 300, 26)); g.socket("stock", (0, -336, 6)); g.socket("laser", (-24.4, 316, 39), up=(-1, 0, 0))
g.text("LAYAWAY", (-17, 108, 75), "L", 6.0, reach=6, fill="laser"); g.text(".308  MOD. LA-48", (-17, 108, 67.4), "L", 2.8, reach=6, fill="laser"); g.text("SER. VC-1127-0417", (17, 160, 74), "R", 2.6, reach=6); g.text("VALUE CENTER SPORTING", (-11, 330, BORE + 1), "L", 2.8, reach=5)
g.text("8x56", (-20.8, 60, SC + 5), "L", 4.0, depth=0, fill=(.8, .8, .78), reach=6, only="tube"); g.text("LONG RANGE BROWSING", (-20.8, 48.5, SC - 2), "L", 1.95, depth=0, fill=(.8, .8, .78), reach=8, only="tube")
g.label("layaway_tag", (-27, -4, 86), "L", 32, 60, reach=12, only="tag")
for sd in "LR": g.stipple([(8, 30), (26, 14), (18, -12), (6, -56), (-30, -58), (-30, -26), (-22, 14), (-12, 34)], sd, "stipple", 1.5, .28, only="stock"); g.stipple([(222, 55), (420, 55), (420, 49), (222, 49)], sd, "lines", 2.4, .3, only="stock"); g.stipple([(222, 29), (410, 31), (400, 24), (232, 20)], sd, "stipple", 1.6, .28, only="stock")
g.wear((40, -18, 45), 26, .9, "rub"); g.wear((0, 830, BORE), 40, .9, "soot"); g.wear((0, 0, 0), 60, .6, "smudge"); g.wear((0, 300, 24), 70, .5, "smudge"); g.wear((17, 76, 74), 34, .6, "brass"); g.wear((0, 95, SC + 40), 30, .6, "rub")
g.extra.update(hidden=["magx"], mid=(0, 60, 96), eye=(0, -172, SC), hold=dict(pos=(.092, .235, -.185), yaw=2.2, pitch=1.8, roll=-1.5))
tidy(g, cams=((-105, -300, 220), (0, -190, 160))); g.finish(cull=False)
