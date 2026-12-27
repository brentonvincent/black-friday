"""Express Lane - compact 9 mm submachine gun, 30 items or fewer. Welded sheet-steel body with rolled beads, polymer grip frame, ported barrel jacket,
curved magazine in front of the guard, strut stock, cocking knob on the left that moves with the bolt (60 mm)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from a_parts import *

BORE, TOP, RAKE = 66.0, 88.0, 18.0
SIGHT = TOP + RAIL_H + 38.0
g = Gun("wpn_smg")
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("magx", (0, 95, 10), socket=False); g.part("trigger", (0, 40, 32)); g.part("irons_down", (0, 0, 0), socket=False)
IR = "wpn_smg_irons"; g.extra["same_uv"] = [IR]; SIDES = ((-1, "L"), (1, "R")); SD = "steel_dark"

# ------------------------------------------------------------------ body: a pressed steel box with long rolled beads
up = prism(mirror2([(0, 45), (15.2, 45), (17.2, 48), (17.2, 76), (15.4, 81), (11.6, TOP), (0, TOP)]), -74, 176, "Y"); cut(up, prism(mirror2([(0, 47.4), (14.6, 47.4), (14.6, 75), (13, 79.6), (10.4, TOP - 2.6), (0, TOP - 2.6)]), -70, 173, "Y"))
cut(up, prism(fillet([(30, 57, 3), (82, 57, 3), (82, 74, 3), (30, 74, 3)]), 5, 40), prism(stadium(14, 79.4, 98, 79.4, 3.0), -40, -4)); cut(up, *[prism(stadium(116 + 9 * k, 66, 119 + 9 * k, 76, 1.8), s * 10, s * 40) for k in range(6) for s in (-1, 1)])
g.add("body", up, "steel_worn", bevel=.7, seg=2, tag="upper", uv=1.15)
for s, _ in SIDES:
    for z in (53.5, 60.5, 67.5): g.add("body", cyl((s * 16.6, -62, z), 1.9, 60, "Y", 10, 1.4), "steel_worn", tag="bead", share=f"bead{s}")
    g.add("body", prism(stadium(106, 54.5, 164, 54.5, 1.9), *sorted((s * 16.6, s * 18.0))), "steel_worn", bevel=.6, tag="bead")
fr = prism(fillet([(27, 54, 4), (85, 54, 4), (85, 77, 4), (27, 77, 4)]), 16.6, 18.0); cut(fr, prism(fillet([(30, 57, 3), (82, 57, 3), (82, 74, 3), (30, 74, 3)]), 0, 40)); g.add("body", fr, "steel_worn", bevel=.4, tag="port")
cp = prism(mirror2([(0, 43), (16.4, 43), (18.4, 47), (18.4, 78), (12.8, TOP + .9), (0, TOP + .9)]), -85, -72, "Y"); cut(cp, *[counterbore((s * 11, -85, 52), (0, -1, 0), 7.4, 1.5) for s in (-1, 1)], prism(fillet([(-6, 47, 1.5), (6, 47, 1.5), (6, 57, 1.5), (-6, 57, 1.5)]), -90, -83.8, "Y")); g.add("body", cp, SD, bevel=1.1, seg=2, tag="cap", uv=1.2)
for s in (-1, 1): g.add("body", bolt((s * 11, -83.5, 52), (0, -1, 0), 6.6, 1.0), SD, share="cb", tag="cap")
lt = prism(fillet([(-4.6, 48.4, 1.2), (4.6, 48.4, 1.2), (4.6, 55.6, 1.2), (-4.6, 55.6, 1.2)]), -86.4, -83, "Y"); cut(lt, *[box((0, -86.6, 50 + 1.9 * k), (20, 1.2, .9)) for k in range(3)]); g.add("body", lt, "steel_bright", bevel=.5, tag="latch")
g.rail("body", -68, 172, (0, 0, TOP - .4), numbers=4)

# ------------------------------------------------------------------ ported barrel jacket, barrel
jk = tube((0, 172, BORE), 17.0, 14.8, 112, seg=40, ch=.8); P = 17.0
for row in range(8):
    a = math.radians(45 * row); n = np.array((math.sin(a), 0, math.cos(a)))
    for k in range(5): cut(jk, place(cyl((0, 0, -6), 4.3, 12, "Z", 14), tuple(np.array((0, 188 + P * k + (P / 2 if row % 2 else 0), BORE)) + n * 16), tuple(n)))
g.add("body", jk, "steel_worn", bevel=.35, tag="jacket", uv=1.1)
g.add("body", lathe([(0, 0), (0, 8.0), (150, 8.0), (150, 7.0), (158, 7.0), (158, 9.4), (174, 9.4), (175, 8.4), (175, 5.0), (150, 4.5), (150, 0)], (0, 160, BORE), seg=26), "steel", tag="barrel", uv=.8)
jc = lathe([(0, 6.9), (0, 16), (1, 17.8), (10, 17.8), (13, 14), (13, 6.9)], (0, 278, BORE), seg=36, closed=True); cut(jc, *[box((18.6 * math.cos(math.radians(60 * k)), 284, BORE + 18.6 * math.sin(math.radians(60 * k))), (5, 30, 5)) for k in range(6)]); g.add("body", jc, SD, bevel=.4, tag="jacketcap")

# ------------------------------------------------------------------ frame, magazine housing, handguard
lo = prism(fillet([(-82, 45.6, 1), (118, 45.6, 1), (118, 30, 2), (72, 28, 3), (18, 27, 3), (-12, 24, 6), (-34, 29, 8), (-82, 38, 3)]), -13.8, 13.8); join(lo, prism(fillet([(70, 45, 1), (132, 45, 2), (130, 2, 3), (126, -3, 2), (74, -3, 2), (70, 4, 3)]), -15.8, 15.8), prism(fillet([(71.6, 3, 1.5), (128.6, 3, 1.5), (127, -6, 2.5), (73, -6, 2.5)]), -17.6, 17.6))
cut(lo, prism(rrect(0, 100, 24.6, 38, 2.5), -30, 46, "Z"), loft([[(x, y, -1.0) for x, y in rrect(0, 100, 24.6, 38, 2.5)], [(x, y, -10) for x, y in rrect(0, 100, 33, 46, 5)]], wrap=None))
for s, _ in SIDES: cut(lo, prism(fillet([(78, 34, 2), (123, 34, 2), (121.6, 9, 3), (79, 9, 3)]), *sorted((s * 14.9, s * 30))))
cups = [cup(lo, (s * 13.8, -58, 41.4), (s, 0, 0), 11.6, 8.4, 6) for s, _ in SIDES]; g.add("body", lo, "polymer", bevel=1.0, seg=2, tag="lower", uv=1.1); [g.add("body", c, SD, tag="cup", share="cup") for c in cups]
fg = prism(fillet([(133.4, 45.6, 1), (133.4, 59, 3), (264, 59, 5), (270, 50, 5), (265, 33, 8), (240, 24.6, 14), (196, 27, 18), (152, 21, 12), (134, 20, 3)]), -20.0, 20.0); cut(fg, cyl((0, 120, BORE), 17.8, 200, seg=40))
for s, _ in SIDES: cut(fg, *[prism(fillet([(156 + 27 * k, 39, 2.4), (172 + 27 * k, 39, 2.4), (179 + 27 * k, 52, 2.4), (163 + 27 * k, 52, 2.4)]), *sorted((s * 18.6, s * 40))) for k in range(3)])
g.add("body", fg, "polymer", bevel=2.2, seg=3, tag="foregrip", uv=1.15); [g.add("body", bolt((s * 20, 142, 47.6), (s, 0, 0), 7, 1.6), SD, share="p7", tag="bolt") for s, _ in SIDES]
tg = prism(fillet([(18, 28), (22, 4, 3), (30, -5, 6), (60, -5, 6), (72, 0, 3), (72, 6), (60, 1, 5), (33, 1, 5), (27.5, 7, 5), (26, 28)]), -6.4, 6.4); g.add("body", tg, "polymer", bevel=1.1, seg=2, tag="lower")
gr = grip(RAKE, [(36, 22.0, 28, 12.6, -3), (27, 23.0, 27, 13.4, -1.6), (15, 22.4, 25.4, 14.4, -.6), (2, 23.4, 24.4, 15.0), (-12, 22.6, 25.2, 15.3), (-26, 23.6, 25.4, 15.2), (-40, 22.6, 25.0, 15.1), (-54, 23.4, 25.2, 15.0, -.8), (-68, 24.6, 26.4, 15.2, -1.6), (-80, 26.4, 28, 15.6, -2.2)]); cut(gr, prism([(-90, -100), (60, -100), (60, -70), (-90, -73)], -40, 40)); g.add("body", gr, "polymer", bevel=1.2, seg=2, tag="grip", uv=1.1)

# ------------------------------------------------------------------ controls
for s, _ in SIDES:
    g.add("body", place(cyl((0, 0, -1), 6.2, 4.0, "Z", 24, .5), (s * 13.8, 10, 36.4), (s, 0, 0)), SD, tag="ctl", share="hub"); lev = prism(fillet([(-4.2, -4.2, 2), (4.2, -4.2, 2), (3.2, 19, 2.8), (-3.2, 19, 2.8)]), 0, 3.4, "Z"); cut(lev, *[box((0, 9 + 2.8 * k, 3.8), (12, 1.2, 1.5)) for k in range(4)]); g.add("body", place(lev, (s * 15.6, 10, 36.4), (s, 0, 0), (0, .97, -.22)), SD, bevel=.5, tag="ctl"); g.add("body", bolt((s * 18.9, 10, 36.4), (s, 0, 0), 5, .5, "slot"), "steel_bright", share="s5", tag="ctl")
    for y, z in ((-72, 41.6), (113, 39.4)): g.add("body", bolt((s * (13.8 if y < 0 else 15.8), y, z), (s, 0, 0), 7, 1.6), SD, share="p7", tag="bolt")
    g.add("body", pin((s * 13.8, 40, 33.6), (s, 0, 0), 4), SD, share="p4", tag="bolt")
rl = prism(fillet([(66, 12, 2), (71, 12, 2), (71, -8, 2), (67, -13, 2), (61.6, -12, 1.5)]), -7.4, 7.4); cut(rl, *[box((0, 62.6 + .9 * k, -11 + 3.2 * k), (30, 2.4, 1.1)) for k in range(4)]); g.add("body", rl, SD, bevel=.7, tag="ctl")
tr = prism(fillet([(36, 38), (44, 38), (45.5, 26, 6), (42.4, 16, 8), (45, 5.5, 1.5), (42, 4.2, 1.2), (36.6, 12, 7), (35.6, 26, 6)]), -3.6, 3.6); g.add("trigger", tr, "steel_bright", bevel=.9, seg=2, tag="trigger")

# ------------------------------------------------------------------ bolt and knob
b = box2((-10, 2, 55), (10, 100, 78)); cut(b, box2((2, 36, 70), (12, 84, 82)), *[box((10, 12 + 3.6 * k, 66), (1.6, 1.4, 14)) for k in range(5)]); g.add("bolt", b, "steel_bright", bevel=.8, tag="bolt"); g.add("bolt", box((-14.5, 91, 79.4), (16, 8, 5)), SD, bevel=.5, tag="knob")
g.add("bolt", place(lathe([(0, 0), (0, 5.4), (1, 6.2), (6, 6.2), (8, 5.0), (12, 5.6), (17, 7.4), (20, 6.8), (21.4, 4.4), (21.4, 0)], axis="Z", seg=24), (-20, 91, 79.4), (-1, 0, .12)), "polymer_smooth", tag="knob")

# ------------------------------------------------------------------ strut stock: two rods, a brace, a hooked rubber pad
for x in (-9.5, 9.5): g.add("body", sweep([(x, -80, 76), (x, -110, 76), (x, -196, 74), (x, -226, 71), (x, -234, 64), (x, -236, 54)], 4.4, 14), "steel_worn", tag="strut")
br = prism(fillet([(-146, 82.4, 3), (-164, 82.0, 3), (-164, 67.6, 3), (-146, 68, 3)]), -14.6, 14.6); cut(br, prism(stadium(-4, 75, 4, 75, 3.6), -200, -100, "Y")); g.add("body", br, "polymer", bevel=1.4, seg=2, tag="strutbrace", uv=1.1)
hb = prism(fillet([(-84, 85, 3), (-84, 63, 3), (-98, 63, 4), (-104, 70, 4), (-104, 85, 3)]), -15.8, 15.8); cut(hb, counterbore((0, -104, 76), (0, -1, 0), 8.4, 1.4)); g.add("body", hb, SD, bevel=1.1, seg=2, tag="hinge", uv=1.15); g.add("body", bolt((0, -102.6, 76), (0, -1, 0), 7.4, 1.0), SD, tag="hinge")
pad = prism(fillet([(-226, 88, 3), (-226, 20, 4), (-216, 8, 4), (-232, -18, 5), (-243, -20, 4), (-245, 30, 20), (-244, 86, 4), (-238, 90, 3)]), -15, 15); cut(pad, prism(fillet([(-230, 50, 4), (-230, 22, 4), (-222, 8, 4), (-233, -10, 4), (-237, -8, 3), (-238, 50, 4)]), -40, 40), *[box((0, -246, -10 + 11 * k), (60, 6, 4)) for k in range(9)]); g.add("body", pad, "rubber", bevel=1.4, seg=2, tag="pad")

# ------------------------------------------------------------------ iron sights
rear_sight(g, "body", -54, TOP, SIGHT, IR, False); rear_sight(g, "irons_down", -54, TOP, SIGHT, None, True); front_sight(g, "body", 158, TOP, SIGHT, IR, False); front_sight(g, "irons_down", 158, TOP, SIGHT, None, True)


# ------------------------------------------------------------------ magazine, gently curved
def magazine(part, length):
    n = [0]; key = lambda: (n.__setitem__(0, n[0] + 1), f"m{n[0]}")[1]; k0 = .00062; zt = 44; zb = zt - length; cy = lambda z: 100 + max(0, 8 - z) ** 2 * k0; S = []
    for z in np.concatenate([[zt, 8], np.linspace(-14, zb + 6, 7)]): k = math.atan(2 * k0 * max(0, 8 - z)); u = np.array((0, math.cos(k), math.sin(k))); S.append([tuple(np.array((0, cy(z), z)) + u * b + np.array((a, 0, 0))) for a, b in rrect(0, 0, 22.4, 35.6, 3)])
    b = loft(S[::-1]); zz = [zb + 24 + (length - 84) / 5 * k for k in range(6)]; cut(b, *[place(cyl((0, 0, -3), 1.9, 6, "Z", 12), (11.2 * s, cy(z) - 9.4, z), (s, 0, 0)) for z in zz for s in (-1, 1)]); g.add(part, b, "steel_worn", bevel=.4, tag="mag", wrap=None, share=key())
    for z in zz: g.add(part, cyl((-9.4, cy(z) - 9.4, z), 3.4, 18.8, "X", 12), "brass", tag="round", share="wr", uv=.5)
    k = math.atan(2 * k0 * (8 - zb)); f = prism(rrect(0, 0, 26, 41, 4), -4.5, 4.5, "Z"); rot(f, math.degrees(k), "X"); g.add(part, move(f, (0, cy(zb), zb + 3)), "polymer", bevel=1.4, seg=2, tag="mag", share=key())
    for s in (-1, 1):
        pth = [(cy(z) + 4.4, z) for z in np.linspace(-10, zb + 14, 6)]; L = [(p[0] - 6, p[1]) for p in pth] + [(p[0] + 6, p[1]) for p in pth[::-1]]; g.add(part, prism(L, *((-12.2, -10.4) if s < 0 else (10.4, 12.2))), "steel_worn", bevel=.7, tag="mag", share=key()); g.add(part, prism([(83, 40), (113, 40), (113, 44), (102, 47), (98, 50.4), (83, 50.4)], *((-10.2, -8.4) if s < 0 else (8.4, 10.2))), "steel_worn", bevel=.3, tag="mag", share=key())
    for x, z in ((2.6, 47.4), (-2.8, 41)): round9(g, part, (x, 84.6, z))
magazine("mag", 176); magazine("magx", 232)

# ------------------------------------------------------------------ markings
UP, LO, FG = ["upper"], ["lower"], ["foregrip"]
g.text("EXPRESS LANE", (-17.2, 53, 67.4), "L", 5.4, .05, "laser", only=UP); g.text("30 ITEMS OR FEWER", (-17.2, 53, 59.2), "L", 3.3, .05, "laser", only=UP); g.text("9 MM   SER. VC-0930-08114", (-17.2, 53, 52.2), "L", 2.2, .05, "laser", only=UP)
g.text("CASH OR CARD   NO CHECKS", (17.2, 57, 50.4), "R", 2.5, .05, "laser", only=UP); g.text("OPEN", (17.2, 96, 66), "R", 3.4, .05, "laser", only=UP)
for s, sd in SIDES: g.text("CLOSED", (s * 13.8, -11, 38.6), sd, 2.3, .14, "white", only=LO); g.text("1", (s * 13.8, 8, 43.4), sd, 2.3, .14, "white", only=LO); g.text("OPEN", (s * 13.8, 33, 29.8), sd, 2.0, .14, "green", only=LO); g.text("LANE 9", (s * 14.9, 100.4, 27.6), sd, 5.4, .22, only=LO)
g.label("paid", (-14.9, 100.4, 16.4), "L", 25, 12, 3, wear=.5, only=LO); g.text("30 PCS", (14.9, 100.4, 16), "R", 3.4, .18, only=LO)
for s, sd in SIDES: g.stipple([(180, 30.4), (244, 29.6), (258, 36.4), (150, 36.4), (152, 27)], sd, "hexes", 3.0, .32, only=FG); g.stipple(on_grip(RAKE, [(13, -16), (14, 12), (-6, 14), (-64, 14.5), (-65, -18), (-22, -18)]), sd, "hexes", 3.0, .32, only=["grip"])
for sd in ("K", "F"): g.stipple([(-8.5, 12), (8.5, 12), (9.4, -60), (-9.4, -60)], sd, "lines", 2.4, .34, only=["grip"])
g.stipple([(-11, 150), (11, 150), (11, 258), (-11, 258)], "B", "lines", 3.4, .4, only=FG)
g.wear((-34, 91, 80), 24, .9); g.wear((-16, 56, 80), 40, .5); g.wear((0, 100, -4), 40, .55); g.wear((-17, 20, 34), 15, .7); g.wear((17, 20, 34), 15, .55); g.wear((0, 215, 28), 60, .45); g.wear((0, 226, 82), 60, .5); g.wear((0, -80, 86), 26, .55); g.wear((0, -150, 78), 40, .5); g.wear((0, -238, 88), 26, .5)
g.wear((22, 34, 66), 22, .5, "brass"); g.wear((0, 335, BORE), 46, 1.0, "soot"); g.wear((0, 288, BORE), 40, .5, "soot"); g.wear((14, 56, 66), 30, .45, "soot"); g.wear((0, 0, 0), 66, .5, "smudge"); g.wear((0, 200, 36), 60, .45, "smudge"); g.wear((0, 104, -120), 44, .5, "dirt")

g.socket("muzzle", (0, 335, BORE)); g.socket("suppressor", (0, 318, BORE)); g.socket("eject", (18, 56, 68), fwd=(1, -.2, .45)); g.socket("sight", (0, 30, TOP + 9)); g.socket("iron_eye", (0, -174, SIGHT)); g.socket("under", (0, 226, 25), up=(0, 0, -1)); g.socket("laser", (0, 126, TOP + 9))
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 205, 34)); g.socket("stock", (0, -244, 40)); g.extra.update(hidden=["magx", "irons_down"], mid=(0, 60, 60), hold=dict(pos=(.070, .180, -.150), yaw=1.7, pitch=1.2, roll=-1.0))
g.finish()
