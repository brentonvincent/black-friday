"""Assembly Required - the poster carbine. Theme: flat-pack furniture for grown-ups. An extruded chassis, hex bolts everywhere, lettered parts,
its own hex key in a clip, magazine ribs in the rhythm of a bar code. 5.5 mm, 30 rounds, charging handle on the left that moves with the bolt (72 mm)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BORE, TOP, RAKE = 74.0, 99.0, 21.0                                # bore line, the plane the top rail stands on, lean of the grip
SIGHT = TOP + RAIL_H + 38.0                                        # sight line: 38 mm above the rail, the same as our tall optics
g = Gun("wpn_rifle")
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("magx", (0, 95, 10), socket=False); g.part("trigger", (0, 41, 34)); g.part("irons_down", (0, 0, 0), socket=False)
IR = "wpn_rifle_irons"; g.extra["same_uv"] = [IR]; g.extra.update(hidden=["magx", "irons_down"], mid=(0, 40, 72), hold=dict(pos=(.070, .172, -.156), yaw=1.7, pitch=1.2, roll=-1.0))
SIDES = ((-1, "L"), (1, "R"))

# ------------------------------------------------------------------ upper receiver: one extruded profile, milled
sec = mirror2([(0, 49), (15.5, 49), (18.5, 52.5), (18.5, 86), (12.6, TOP), (0, TOP)])
up = prism(sec, -88, 152, "Y")
cut(up, cyl((0, -100, BORE), 11.6, 204, seg=36))                                                          # bolt tunnel
cut(up, prism(fillet([(20, 65, 2.5), (82, 65, 2.5), (82, 79, 2.5), (77, 83.5, 2.5), (20, 83.5, 2.5)]), 4, 30))              # ejection port, right
cut(up, prism(stadium(20, 84.2, 105, 84.2, 3.1), -30, -4))                                                 # charging handle slot, left
for s, _ in SIDES:                                                                                      # weight pockets with slanted ends
    x0, x1 = (-30, -17.4) if s < 0 else (17.4, 30)
    cut(up, prism(fillet([(-76, 55, 2), (-20, 55, 2), (-8, 76, 2), (-14, 80, 2), (-76, 80, 2)]), x0, x1))
    cut(up, prism(fillet([(0, 55, 2), (142, 55, 2), (142, 59.5, 2), (112, 59.5, 2), (108, 62, 2), (3.5, 62, 2)]), x0, x1))
    cut(up, counterbore((s * 17.4, 128, 73.5), (s, 0, 0), 9.4, 1.6))
cut(up, prism(fillet([(114, 65, 2), (142, 65, 2), (142, 82, 2), (124, 82, 2)]), -30, -17.4)); cut(up, prism(fillet([(114, 65, 2), (142, 65, 2), (142, 82, 2), (124, 82, 2)]), 17.4, 30))
for k in range(4): cut(up, prism(stadium(-70 + 5.4 * k, 90.2, -68.6 + 5.4 * k, 94.4, .9), -19, -13), prism(stadium(-70 + 5.4 * k, 90.2, -68.6 + 5.4 * k, 94.4, .9), 13, 19))      # finger grooves on the shoulders behind the slot
g.add("body", up, "alu_hard", bevel=.7, tag="upper", uv=1.1)
for s, _ in SIDES: g.add("body", bolt((s * 16.2, 128, 73.5), (s, 0, 0), 8.4, 1.5), "steel_hard", share="b8", tag="bolt")
port = prism(fillet([(16, 62.6, 3), (86, 62.6, 3), (86, 80.5, 3), (80, 86, 3), (16, 86, 3)]), 17.5, 20.2)
cut(port, prism(fillet([(20, 65, 2.5), (82, 65, 2.5), (82, 79, 2.5), (77, 83.5, 2.5), (20, 83.5, 2.5)]), 0, 40)); g.add("body", port, "alu_hard", bevel=.5, tag="upper")
defl = prism([(-4, 64), (16, 64), (16, 85), (6, 85)], 17, 26); cut(defl, prism([(17, -10), (40, -10), (40, 14), (26.5, 14), (19, -4)], 50, 100, "Z")); g.add("body", defl, "alu_hard", bevel=.7, tag="upper")
door = prism(fillet([(19, 47.2, 2.5), (83, 47.2, 2.5), (83, 60.6, 1), (19, 60.6, 1)]), 19.5, 20.8); join(door, prism(stadium(27, 53.6, 75, 53.6, 3.0), 20.2, 21.8)); g.add("body", door, "steel_hard", bevel=.3, tag="door")      # open port cover hanging on its rod
g.add("body", cyl((20.4, 13, 61.6), 1.3, 77, seg=10, ch=.3), "steel_bright", tag="door", uv=.6); [g.add("body", cyl((20.4, y, 61.6), 2.3, 6, seg=14, ch=.4), "steel_hard", tag="door", share="kn") for y in (22, 48, 74)]
g.add("body", tube((0, 98, BORE), 11.5, 5.4, 16, ch=.6, seg=36), "steel_bright", tag="ext", uv=.7)                                    # barrel extension
for k in range(7): a = math.radians(360 / 7 * k + 12); g.add("body", box((7.6 * math.cos(a), 98.2, BORE + 7.6 * math.sin(a)), (2.2, 3, 2.2)), "steel_bright", tag="ext", uv=.5, share="tooth")

g.rail("body", -84, 420, (0, 0, TOP - .4), numbers=4)                                                        # one rail over receiver and handguard

# ------------------------------------------------------------------ handguard: octagon tube with slanted windows
o8 = lambda w, lo, hi, c: [(-w + c, lo), (w - c, lo), (w, lo + c), (w, hi - c), (w - c, hi), (-w + c, hi), (-w, hi - c), (-w, lo + c)]
hg = prism(o8(22.5, 44, TOP, 10.5), 153, 424, "Y"); cut(hg, prism(o8(19.8, 46.7, TOP - 2.7, 9.4), 100, 500, "Y")); P = 40.0
for s, _ in SIDES:
    x0, x1 = (-40, -12) if s < 0 else (12, 40)
    for k in range(6):
        y = 178 + P * k; cut(hg, prism(fillet([(y, 60.5, 2.2), (y + 24, 60.5, 2.2), (y + 33, 82, 2.2), (y + 9, 82, 2.2)]), x0, x1))
    for k in range(6):                                                                                  # slim slots in the sloped shoulders
        y = 170 + P * k; c = prism(stadium(y + 4, 0, y + 24, 0, 2.7), -8, 8); rot(c, -s * 45, "Y"); cut(hg, move(c, (s * 17.2, 0, 93.6)))
        if k not in (2, 3): c = prism(stadium(y + 4, 0, y + 24, 0, 2.7), -8, 8); rot(c, s * 45, "Y"); cut(hg, move(c, (s * 17.2, 0, 49.4)))      # the lower rail hides the middle ones
cut(hg, prism([(424, 30), (430, 30), (430, 120), (424, 120), (415, 74)], -40, 40))
g.add("body", hg, "alu_warm_hard", bevel=.6, seg=1, tag="guard", uv=1.05)
fr = prism(o8(19.6, 47, TOP - 3, 9.2), 402, 406, "Y"); cut(fr, cyl((0, 390, BORE), 11.4, 30, seg=20)); cut(fr, *[cyl((14.6 * math.cos(math.radians(a)), 390, BORE + 14.6 * math.sin(math.radians(a))), 2.1, 30, seg=8) for a in (45, 135, 225, 315)]); g.add("body", fr, "alu_hard", bevel=.4, tag="front")      # end plate around the barrel
cl = prism(o8(24.2, 42, TOP - .6, 11), 153, 168, "Y"); cut(cl, prism(o8(21, 46, TOP + 5, 9.6), 100, 500, "Y")); cut(cl, *[counterbore((s * 24.2, 160.5, z), (s, 0, 0), 8.2, 1.4) for s, _ in SIDES for z in (61.5, 81)]); g.add("body", cl, "alu_hard", bevel=.6, tag="clamp", tone=.12)
for s, _ in SIDES: [g.add("body", bolt((s * 22.9, 160.5, z), (s, 0, 0), 7.2, 2.6), "steel_hard", share="b7", tag="bolt") for z in (61.5, 81)]
g.rail("body", 236, 336, (0, 0, 44.6), (0, 0, -1), tag="rail2", uv=.8)

# ------------------------------------------------------------------ barrel, gas parts, muzzle device
g.add("body", lathe([(0, 0), (0, 9.4), (270, 9.4), (272, 8.2), (356, 8.2), (356.5, 7.6), (359, 7.6), (359.5, 9.6), (365, 9.6), (365, 0)], (0, 150, BORE), seg=28), "steel", tag="barrel", uv=.75)
g.add("body", cyl((0, 150, BORE + 16.4), 3.1, 238, seg=12), "steel_bright", tag="gas", uv=.4)
gb = prism(fillet([(379, 60, 3), (405, 60, 3), (405, 90, 3), (398, 95, 3), (379, 95, 3)]), -10.5, 10.5); cut(gb, *[counterbore((0, y, 60), (0, 0, -1), 5.4, 2) for y in (386, 398)]); g.add("body", gb, "steel_hard", bevel=1.0, tag="gasblock", uv=.7)
mz = lathe([(0, 0), (0, 9.2), (1.4, 10.6), (12, 10.6), (13, 12.6), (50, 12.6), (52.5, 10.4), (52.5, 4.6), (22, 3.6), (22, 0)], (0, 513.5, BORE), seg=28)
common(mz, prism(ngon(0, BORE, 13.0, 6, 0), 500, 600, "Y"))
for s, _ in SIDES:
    for k in range(3): cut(mz, prism([(529 + 11 * k, 60), (534.5 + 11 * k, 60), (538 + 11 * k, 90), (532.5 + 11 * k, 90)], 4 if s > 0 else -20, 20 if s > 0 else -4))
for k in range(2): cut(mz, prism(stadium(-2.4, 540 + 11 * k, 2.4, 540 + 11 * k, 1.7), BORE + 4, BORE + 20, "Z"))
g.add("body", mz, "steel_hard", bevel=.45, tag="muzzle", uv=1.1)

# ------------------------------------------------------------------ lower receiver with the magazine well
lo = prism(fillet([(-88, 50.4), (134, 50.4), (137, 46, 2), (133, -9, 3), (128, -13, 3), (70, -13, 3), (65, -8, 3), (62, 22, 6), (56, 29, 4), (18, 29, 3), (-20, 27, 10), (-70, 34, 8), (-88, 38, 2)]), -13.6, 13.6)
join(lo, prism(fillet([(62, 48, 1), (136.5, 48, 2), (133, -9, 3), (128, -13.4, 3), (69, -13.4, 3), (64.5, -8, 3), (62, 30, 4)]), -17.2, 17.2), prism(fillet([(61.4, -5.5, 2), (134.4, -5.5, 2), (133.4, -15, 3), (63.4, -15, 3)]), -19.4, 19.4))
cut(lo, prism(rrect(0, 97, 23.6, 61.6, 2.5), -40, 47, "Z")); fl = loft([[(x, y, -8.0) for x, y in rrect(0, 97, 23.6, 61.6, 2.5)], [(x, y, -20) for x, y in rrect(0, 97, 34, 72, 5)]], wrap=None); cut(lo, fl)      # well with a funnel mouth
for s, _ in SIDES: cut(lo, prism(fillet([(74, 38, 2), (126, 38, 2), (123.5, 2, 3), (76, 2, 3)]), 16 if s > 0 else -30, 30 if s > 0 else -16))
cut(lo, *[box((0, 133 + (z + 9) * .0614 + .9, z), (24, 4, 1.9)) for z in range(4, 44, 5)])                               # serrations in front for the support hand
cups = [cup(lo, (s * 13.6, -55, 41.6), (s, 0, 0)) for s, _ in SIDES]
g.add("body", lo, "polymer_hard", bevel=1.0, tag="lower", uv=1.1); [g.add("body", c, "steel_hard", tag="cup", share="cup") for c in cups]
tg = prism(fillet([(16, 14), (22, -1, 5), (30, -8.5, 6), (56, -8.5, 6), (68, -3, 4), (68, 10), (61, 10, 1), (60, 0, 5), (54, -4.6, 4), (32, -4.6, 5), (26, 2, 4), (24, 14)]), -6.6, 6.6); g.add("body", tg, "polymer_hard", bevel=1.0, tag="lower")

# ------------------------------------------------------------------ grip with a hexagon pattern and a floor plate
gr = grip(RAKE, [(37, 23.0, 25.0, 12.4, -2.5), (26, 23.2, 26.4, 13.2, -1.5), (14, 22.0, 27.0, 14.0, -.5), (0, 21.4, 26.4, 14.7), (-16, 22.0, 25.2, 15.0), (-32, 22.3, 24.2, 14.9), (-48, 22.0, 24.0, 14.6, -.4), (-62, 22.6, 24.8, 14.6, -1.0), (-80, 24.6, 27.4, 15.2, -2.0)])
cut(gr, box2((-40, -90, -120), (40, 60, -71))); cut(gr, *[place(box((0, 0, 0), (17, 2.0, 3.4)), tuple(np.array((0, 0, 0)) + grip_axis(RAKE)[0] * t + grip_axis(RAKE)[1] * 22.6), tuple(grip_axis(RAKE)[1]), tuple(grip_axis(RAKE)[0])) for t in range(-52, 8, 6)])
g.add("body", gr, "ply", bevel=1.2, seg=2, tag="grip", uv=1.05)
ring = lambda z, k: superloop((0, -28.6, z), (0, 1, 0), (1, 0, 0), 25.6 - k, 14.8 - k, 2.7, 32, ru2=28.2 - k); g.add("body", loft([ring(-70, .4), ring(-74.6, 0), ring(-76.4, .7), ring(-77, 2.4)][::-1]), "polymer_hard", tag="gripcap", tone=.2); g.add("body", bolt((0, -30, -77), (0, 0, -1), 7, .6, "slot"), "steel_hard", tag="gripcap")
bt = prism(fillet([(-10, 40), (8, 34, 4), (2, 20, 8), (-16, 16.5, 6), (-33.5, 19.5, 3.5), (-36, 25.5, 2.5), (-26, 33.5, 6), (-30, 40)]), -9.8, 9.8); g.add("body", bt, "polymer_hard", bevel=2.4, seg=3, tag="grip")

# ------------------------------------------------------------------ controls
for s, _ in SIDES:
    g.add("body", place(cyl((0, 0, -1), 6.4, 4.0, "Z", 28, .5), (s * 13.6, 12, 39), (s, 0, 0)), "steel_hard", tag="ctl", share="hub"); lev = prism(fillet([(-4.4, -4.4, 2), (4.4, -4.4, 2), (3.6, 20, 3.0), (-3.6, 20, 3.0)]), 0, 3.6, "Z"); cut(lev, *[box((0, 9.5 + 3.0 * k, 4.0), (12, 1.3, 1.6)) for k in range(4)])
    g.add("body", place(lev, (s * 15.4, 12, 39), (s, 0, 0), (0, .97, -.22)), "steel_hard", bevel=.5, tag="ctl"); g.add("body", bolt((s * 18.9, 12, 39), (s, 0, 0), 5, .5, "slot"), "steel_bright", share="s5", tag="ctl")
    g.add("body", bolt((s * 13.6, -71, 43), (s, 0, 0), 8.6, 1.6), "steel_hard", share="p8", tag="bolt"); g.add("body", bolt((s * 17.2, 128.5, 43.6), (s, 0, 0), 8.6, 1.6), "steel_hard", share="p8", tag="bolt")
    for y, z in ((41, 38), (27, 45)): g.add("body", pin((s * 13.6, y, z), (s, 0, 0), 4.4), "steel_hard", share="p4", tag="bolt")
bc = prism(fillet([(54, 29, 2), (62, 29, 2), (62, 38, 1), (60, 41, 1), (60, 49.4, 2), (48, 49.4, 2), (48, 42.5, 2), (54, 40, 1)]), -18.6, -15.0); cut(bc, *[box((-19.0, 54, 43.4 + 2.3 * k), (1.6, 30, 1.0)) for k in range(3)]); g.add("body", bc, "steel_hard", bevel=.5, tag="ctl"); g.add("body", box((-14.4, 56, 38), (2.6, 9, 12)), "steel_hard", tag="ctl", uv=.6)
fe = prism(stadium(56, 18.5, 56, 29.5, 8.4), 12.6, 17.0); cut(fe, prism(stadium(56, 18.5, 56, 29.5, 6.2), 0, 40)); g.add("body", fe, "polymer_hard", bevel=.6, tag="lower"); bn = prism(stadium(56, 19.5, 56, 28.5, 5.2), 11, 16.4); cut(bn, *[box((16.6, 56, 18 + 3 * k), (1.6, 30, 1.2)) for k in range(5)]); g.add("body", bn, "steel_hard", bevel=.4, tag="ctl")
tr = prism(fillet([(37, 40), (45, 40), (46.5, 28, 5), (43.2, 18, 9), (46, 7.5, 2), (43, 5.6, 1.5), (37.5, 14, 7), (36.6, 28, 6)]), -3.6, 3.6); g.add("trigger", tr, "steel_bright", bevel=.9, tag="trigger")

# ------------------------------------------------------------------ bolt carrier with the charging handle
bo = cyl((0, 8, BORE), 11.0, 88, seg=36, ch=.8); cut(bo, box2((-20, 30, BORE + 8.2), (20, 82, BORE + 20)), box2((8.6, 14, BORE - 3), (20, 20, BORE + 6)), prism(stadium(34, BORE - 3, 62, BORE - 3, 1.6), 9.6, 30), prism(stadium(34, BORE + 3, 62, BORE + 3, 1.6), 9.6, 30)); g.add("bolt", bo, "steel_bright", bevel=.4, tag="bolt")
g.add("bolt", cyl((0, 95.5, BORE), 7.4, 5, seg=24, ch=.6), "steel_bright", tag="bolt"); g.add("bolt", prism(fillet([(72, BORE + 1, 1), (100, BORE + 1, 1), (100, BORE + 5, 1), (72, BORE + 5, 1)]), 8.4, 11.6), "steel", bevel=.4, tag="bolt")
g.add("bolt", box((-14, 97, 84.2), (18, 9, 5.4)), "steel_hard", bevel=.5, tag="handle")
kn = hexbar((-46, 97, 84.2), 11.8, 25.4, "X")
cut(kn, *[tube((-43.4 + 4.2 * k, 97, 84.2), 9, 5.5, 1.5, "X", 18) for k in range(3)])
g.add("bolt", kn, "steel_hard", bevel=.7, tag="handle", uv=1.25); g.add("bolt", bolt((-46, 97, 84.2), (-1, 0, 0), 5.6, .5), "steel_bright", tag="handle")

# ------------------------------------------------------------------ hinge, buffer tube, stock
fp = prism(fillet([(-88, 40.6, 2), (-88, 97.4, 3), (-94.2, 97.4, 3), (-94.2, 40.6, 2)]), -16, 16); g.add("body", fp, "steel_hard", bevel=.8, tag="hinge", uv=1.1)                       # plate on the receiver
hb = prism(fillet([(-94.8, 42, 2), (-94.8, 96.4, 3), (-105, 96.4, 3), (-111, 89.5, 3), (-111, 50, 3), (-103, 42, 3)]), -15.2, 15.2); cut(hb, prism(rrect(-103, 69, 9, 27, 2), -30, -13.8), prism(rrect(-103, 69, 9, 27, 2), 13.8, 30), *[counterbore((s * 8.6, -111, 54.4), (0, -1, 0), 7.4, 1.4) for s in (-1, 1)])
for s in (-1, 1): g.add("body", bolt((s * 8.6, -109.6, 54.4), (0, -1, 0), 6.6, 1.0), "steel_hard", share="h6", tag="hinge")
g.add("body", hb, "steel_hard", bevel=.9, tag="hinge", uv=1.15)                                          # the half that swings with the stock
for k, (z, n) in enumerate(((45, 15.6), (61.2, 15.6), (77.4, 15.6))): kn = cyl((-17.4, -94.5, z), 4.5, n, "Z", 20, .7); join(kn, box((-14.8, -92 if k % 2 else -97, z + n / 2), (5.6, 5, n - 1.4))); g.add("body", kn, "steel_hard", tag="hinge", share=f"kn{k % 2}")
for z, d in ((93.4, 1), (44.6, -1)): g.add("body", bolt((-17.4, -94.5, z), (0, 0, d), 5.4, .8, "slot"), "steel_bright", tag="hinge", share="hs")
bu = cyl((0, 0, -1), 5.0, 4.6, "Z", 16, .7); cut(bu, tube((0, 0, 3), 3.9, 2.9, 2, "Z", 16)); g.add("body", place(bu, (13.8, -103, 69), (1, 0, 0)), "steel_hard", tag="hinge")
tb = prism(rrect(0, 76, 25, 27, 4), -222, -110, "Y"); cut(tb, *[cyl((0, -126 - 12 * k, 56), 3.2, 8, "Z", 16) for k in range(4)]); g.add("body", tb, "alu_hard", bevel=.5, tag="tube", uv=1.1)
st = prism(fillet([(-164, 93.5, 4), (-164, 58, 5), (-178, 44, 10), (-252, -30, 6), (-282, -36, 3), (-282, 95, 3)]), -16, 16)
cut(st, prism(fillet([(-196, 50, 7), (-262, -14, 7), (-262, 50, 7)]), -40, 40)); cut(st, prism(rrect(0, 76, 25.4, 27.4, 4), -300, -100, "Y")); cut(st, prism(stadium(-272, -24, -272, -8, 2.7), -40, 40))
for s, _ in SIDES: cut(st, prism(fillet([(-274, 62, 3), (-190, 62, 3), (-178, 88, 3), (-274, 88, 3)]), 14.8 if s > 0 else -30, 30 if s > 0 else -14.8))
co = prism(rrect(0, 76, 32.6, 34, 6), -167, -160.5, "Y"); cut(co, prism(rrect(0, 76, 25.4, 27.4, 4), -300, -100, "Y")); g.add("body", co, "polymer_hard", bevel=1.1, seg=2, tag="stock")      # collar where the tube goes in
cs = [cup(st, (s * 16, -271.5, 14), (s, 0, 0), 12.6, 9.2, 6) for s, _ in SIDES]; g.add("body", st, "ply", bevel=1.7, seg=2, tag="stock", uv=1.0); [g.add("body", c, "steel_hard", tag="cup", share="cup2") for c in cs]
for s, _ in SIDES:                                                                                      # cam locks out of a furniture kit: a half turn holds the stock together
    for y, z, a in ((-271.5, 44, 20), (-177.5, 52.5, -35)):
        o = cyl((0, 0, -2.2), 6.3, 2.9, "Z", 28, .35); cut(o, box((0, 0, .9), (8.6, 1.6, 1.8)), box((0, 0, .9), (1.6, 8.6, 1.8)), tube((0, 0, .45), 5.5, 5.0, 2, "Z", 28), prism([(3.2, 3.1), (4.5, 2.0), (2.1, 1.7)], .3, 2, "Z")); rot(o, a, "Z"); g.add("body", place(o, (s * 16, y, z), (s, 0, 0)), "zinc_plate", tag="cam", share=f"cam{y}", uv=1.2)
ch = prism(mirror2([(0, 92), (13.4, 92), (14.4, 95.4), (12.8, 100.4), (8, 102.6), (0, 103.2)]), -276, -176, "Y"); cut(ch, prism([(-200, 110), (-170, 110), (-170, 92.4), (-178, 92.4)], -30, 30)); g.add("body", ch, "rubber", bevel=.9, tag="cheek", uv=1.1)
g.add("body", prism(fillet([(-170, 60, 1), (-150, 60, 1), (-145, 53, 2), (-158, 49.6, 3), (-171, 53, 2)]), -6.4, 6.4), "steel_hard", bevel=.8, tag="lever")
pad = prism(fillet([(-281.5, -37, 2), (-281.5, 96, 2), (-291, 95, 5), (-294, 70, 20), (-292.5, 0, 20), (-294, -28, 5), (-290, -37, 4)]), -16.5, 16.5); cut(pad, *[box((0, -294.5, -26 + 9.5 * k), (60, 6, 3.4)) for k in range(12)]); g.add("body", pad, "rubber", bevel=1.0, tag="pad", uv=.8)

# ------------------------------------------------------------------ iron sights: hex ring behind, post between ears in front
def sight_base(y, part="body", mat=None):
    b = prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - 9, y + 9, "Y"); move(b, (0, 0, TOP - .4)); g.add(part, b, "steel_hard", bevel=.6, tag="iron", material=mat, share=f"sb{y}")
    g.add(part, bolt((-12.6, y, TOP + 5), (-1, 0, 0), 6), "steel_hard", tag="iron", material=mat, share="ib")
RY, FY = -62.0, 398.0; Z0 = TOP + 11
def rear(part, mat, fold):
    sight_base(RY, part, mat); p = prism(ngon(0, SIGHT, 10.8, 6, 0), RY - 2, RY + 2, "Y")
    for s in (-1, 1): join(p, prism([(s * 8.4, Z0 - 1), (s * 4.9, Z0 - 1), (s * 3.9, SIGHT - 7.5), (s * 7.2, SIGHT - 5.5)][::s], RY - 2, RY + 2, "Y"))
    join(p, prism([(-7.6, Z0 - 1), (7.6, Z0 - 1), (7.2, Z0 + 5.4), (-7.2, Z0 + 5.4)], RY - 2, RY + 2, "Y")); cut(p, cyl((0, RY - 10, SIGHT), 7.0, 20, seg=30))
    if fold: rot(p, 90, "X", (0, RY, Z0 + 1.2))
    g.add(part, p, "steel_hard", bevel=.5, tag="iron", material=mat, uv=1.3, share="ir")
    for s in (-1, 1): g.add(part, place(knurl_ring((0, 0, 0), 4.6, 4.4, 14, "Z", .5), (s * 7.0, RY, Z0 + 2.4), (s, 0, 0)), "steel_hard", tag="iron", material=mat, share="ik")
def front(part, mat, fold):
    sight_base(FY, part, mat); e = prism([(-8.5, Z0 - 1), (8.5, Z0 - 1), (12.4, SIGHT + 1), (9.0, SIGHT + 8), (6.4, SIGHT + 8), (8.6, SIGHT), (5.0, SIGHT - 14), (-5.0, SIGHT - 14), (-8.6, SIGHT), (-6.4, SIGHT + 8), (-9.0, SIGHT + 8), (-12.4, SIGHT + 1)], FY - 3, FY + 3, "Y")
    q = prism([(-1.7, SIGHT - 16), (1.7, SIGHT - 16), (1.2, SIGHT - 3.2), (-1.2, SIGHT - 3.2)], FY - 1.4, FY + 1.4, "Y"); tip = prism([(-1.2, SIGHT - 3.2), (1.2, SIGHT - 3.2), (1.05, SIGHT), (-1.05, SIGHT)], FY - 1.4, FY + 1.4, "Y")
    for x in (e, q, tip):
        if fold: rot(x, 90, "X", (0, FY, Z0 + 1.2))
    g.add(part, e, "steel_hard", bevel=.6, tag="iron", material=mat, uv=1.1, share="if"); g.add(part, q, "steel_hard", bevel=.15, tag="iron", material=mat, share="ip"); g.add(part, tip, "paint_orange", bevel=.12, tag="iron", material=mat, share="it")
rear("body", IR, False); front("body", IR, False); rear("irons_down", None, True); front("irons_down", None, True)

# ------------------------------------------------------------------ magazine: bar-code ribs, small windows that show the rounds
def magazine(part, length):
    n = [0]; key = lambda: (n.__setitem__(0, n[0] + 1), f"mag{n[0]}")[1]; K = .00095; zb = 47 - length; cy = lambda z: 97 + (max(0, 6 - z) ** 2) * K; an = lambda z: math.atan(2 * K * max(0, 6 - z)); S = []
    for z in np.concatenate([[47, 6], np.linspace(-10, zb + 9, 7)]): k = an(z); u = np.array((0, math.cos(k), math.sin(k))); S.append([tuple(np.array((0, cy(z), z)) + u * b + np.array((a, 0, 0))) for a, b in rrect(0, 0, 21.6, 59.4, 2.4)])
    b = loft(S[::-1]); zz = [zb + 26 + (length - 100) / 3 * k for k in range(4)]
    for z in zz: k = math.degrees(an(z)); w = prism(stadium(-2.6, 0, 2.6, 0, 1.7), -20, 20); rot(w, k, "X"); c = dup(w); cut(b, common(move(w, (0, cy(z) + 23.2 * math.cos(math.radians(k)), z + 23.2 * math.sin(math.radians(k)))), box((-15, 100, 0), (9.6, 400, 800))), common(move(c, (0, cy(z) + 23.2 * math.cos(math.radians(k)), z + 23.2 * math.sin(math.radians(k)))), box((15, 100, 0), (9.6, 400, 800))))
    g.add(part, b, "polymer_hard", bevel=.4, tag="mag", wrap=None, uv=1.0, share=key())
    for z in zz: k = an(z); g.add(part, cyl((-10.2, cy(z) + 23.2 * math.cos(k), z + 23.2 * math.sin(k)), 4.0, 20.4, "X", 14), "brass", tag="round", share="wr", uv=.5)
    k = math.degrees(an(zb)); f = prism(rrect(0, 0, 25.4, 66, 5), -6.5, 6.5, "Z"); cut(f, *[box((0, y, -6.6), (40, 2.2, 2)) for y in range(-24, 28, 6)]); rot(f, k, "X"); move(f, (0, cy(zb) + .5, zb + 4)); g.add(part, f, "polymer_hard", bevel=1.0, tag="mag", share=key(), tone=.15)
    for y0, w in ((-24, 4.4), (-17.6, 2.0), (-13.4, 5.6), (-5.6, 2.0), (-1.4, 3.0), (4.4, 5.6), (11.6, 2.0), (14.8, 2.2)):
        for s in (-1, 1):
            pth = []
            for z in np.linspace(-16, zb + 16, 4): kk = an(z); pth.append((cy(z) + (y0 + w / 2) * math.cos(kk), z + (y0 + w / 2) * math.sin(kk)))
            L = [(p[0] - w / 2, p[1]) for p in pth] + [(p[0] + w / 2, p[1]) for p in pth[::-1]]; g.add(part, prism(L, *((-12.2, -10) if s < 0 else (10, 12.2))), "polymer_hard", bevel=.6, tag="mag", share=key())
    for x, z in ((-3.0, 50.5), (3.2, 45.0)):                                                               # top rounds under the lips
        g.add(part, lathe([(0, 0), (0, 4.4), (.8, 4.7), (1.6, 4.1), (2.6, 4.7), (35, 4.5), (38.5, 3.2), (44, 3.1), (44.01, 0)], (x, 70.5, z), seg=16), "brass", tag="round", share="case", uv=.7)
        g.add(part, lathe([(0, 0), (0, 2.8), (5, 2.7), (10, 1.7), (13, .5), (13.3, 0)], (x, 114, z), seg=16), "copper", tag="round", share="tip", uv=.7)
    for s in (-1, 1): g.add(part, prism([(67.5, 44), (127, 44), (127, 47.5), (116, 49), (112, 53.5), (70, 53.5), (67.5, 50)], *((-10.8, -8.8) if s < 0 else (8.8, 10.8))), "polymer_hard", bevel=.5, tag="mag", share=key())
magazine("mag", 168); magazine("magx", 226)

# ------------------------------------------------------------------ the hex key in its clip
g.add("body", sweep([(-24.6, 176, 91), (-24.6, 240, 91), (-24.8, 243.4, 90), (-25.6, 245, 87), (-25.6, 245, 72)], 2.2, 6), "steel_bright", tag="key")
for y in (186, 228): c = prism(fillet([(y - 4, 0, 1), (y + 4, 0, 1), (y + 4, 5, 1), (y - 4, 5, 1)]), -27.6, -21.4); g.add("body", move(c, (0, 0, 88.5)), "polymer_hard", bevel=.8, tag="key")

# ------------------------------------------------------------------ markings (painted), see README for the side letters
UP, LOW, MAG = ["upper"], ["lower"], ["mag"]
g.emboss("wordmark", (-17.4, -45.5, 71.8), "L", 54, 9.4, .06, "laser", only=UP); g.text("ASSEMBLY REQUIRED", (-17.4, -46.5, 63.2), "L", 3.2, .06, "laser", only=UP); g.text("CAL 5.5   PART A OF 5", (-17.4, -49, 58.2), "L", 2.1, .05, "laser", only=UP)
g.text("SER. VC-4405-11270", (-17.4, 55, 58.4), "L", 2.5, .14, "laser", only=UP); g.text("A", (-17.4, 119.5, 68.4), "L", 3.6, .18, "white", only=UP); g.text("B", (-24.2, 160.5, 71.2), "L", 5.0, .2, "white", only=["clamp"]); g.text("B", (24.2, 160.5, 71.2), "R", 5.0, .2, "white", only=["clamp"])
g.text("C", (-16, 106, 24), "L", 15, .3, only=LOW, reach=2); g.text("PART C: 30 PCS", (-16, 100, 8), "L", 3.0, .16, only=LOW); g.groove([(78, 13.4), (122, 13.4)], "L", .5, .16, only=LOW); g.text("C", (16, 92, 24), "R", 15, .3, only=LOW, reach=2); g.text("INSERT UNTIL IT CLICKS", (16, 99.6, 8), "R", 2.3, .14, only=LOW)
for s, sd in SIDES: g.text("OFF", (s * 13.6, -8.5, 40.5), sd, 2.8, .16, "white", only=LOW); g.text("1", (s * 13.6, 10, 47.6), sd, 2.8, .16, "white", only=LOW); g.text("ALL", (s * 13.6, 35.6, 33.4), sd, 2.5, .16, "red", only=LOW)
g.text("ASSEMBLED BY YOU", (17.4, -46, 73.0), "R", 3.6, .06, "laser", only=UP); g.text("KEEP THE LEFTOVER SCREWS", (17.4, -48, 66.4), "R", 2.3, .05, "laser", only=UP); g.text("CAUTION: BARREL GETS HOT", (17.4, 60, 58.4), "R", 2.3, .14, "orange", only=UP); g.label("inspected", (17.4, -68, 61.2), "R", 9, 9, 12, only=UP)
for k in range(4): g.text(str(k + 1), (-12.5, -124 - 12 * k, 70), "L", 3.4, .16, "white", only=["tube"])
g.label("price", (-14.8, -243, 75), "L", 34, 19, -2.5, wear=.45, only=["stock"]); g.label("carton", (14.8, -234, 75), "R", 46, 20, 1.5, wear=.5, only=["stock"]); g.text("PART D", (-16, -228, 56), "L", 3.2, .2, only=["stock"])
g.text("30 PCS", (-12.7, 116, -117), "L", 5.0, -.28, only=MAG, reach=6, rot=-13); g.text("30 PCS", (12.7, 116, -117), "R", 5.0, -.28, only=MAG, reach=6, rot=13)
for s, sd in SIDES: g.stipple(on_grip(RAKE, [(13, -17), (13, 13), (-10, 14.5), (-62, 14.5), (-64, -18), (-20, -19)]), sd, "hexes", 3.0, .30, only=["grip"])
g.stipple([(-11, -276), (11, -276), (11, -186), (-11, -186)], "T", "lines", 3.2, .35, only=["cheek"], border=1.5)
g.wear((-40, 97, 84), 26, .9); g.wear((-18, 62, 84), 34, .45); g.wear((0, 97, -13), 46, .55); g.wear((-17, 24, 36), 16, .7); g.wear((17, 24, 36), 16, .55); g.wear((0, -230, 104), 62, .5); g.wear((0, 285, 48), 90, .30); g.wear((0, 395, 74), 45, .35); g.wear((-17, 54, 46), 13, .7); g.wear((0, -282, 90), 34, .5)
g.wear((24, 4, 75), 17, .7, "brass"); g.wear((18, -22, 72), 26, .28, "brass"); g.wear((0, 566, BORE), 52, 1.0, "soot"); g.wear((14, 50, 74), 34, .35, "soot"); g.wear((0, 0, 0), 70, .55, "smudge"); g.wear((-20, 210, 90), 70, .4, "smudge"); g.wear((-18, -30, 70), 40, .35, "smudge"); g.wear((0, 100, -115), 45, .5, "dirt")

g.wear((-19, 60, 96), 60, .55, "rub"); g.wear((19, 50, 90), 50, .5, "rub"); g.wear((0, 100, 104), 120, .4, "rub"); g.wear((0, 97, 30), 40, .5, "rub"); g.wear((0, -100, 70), 34, .7, "rub"); g.wear((0, -20, 88), 60, .4, "rub"); g.wear((0, 0, -10), 62, .8, "rub"); g.wear((0, -276, 30), 50, .5, "rub"); g.wear((-23, 180, 80), 60, .5, "rub"); g.wear((0, 420, 80), 34, .6, "rub"); g.wear((0, 540, BORE), 34, .5, "rub"); g.wear((0, 370, 74), 90, .35, "smudge")
g.marks.append(dict(kind="slide", at=(-18, 62, 84), r=(9, 58), amount=.9, only=["upper"])); g.marks.append(dict(kind="slide", at=(0, 52, BORE), r=(13, 48), amount=.7, only=["bolt"])); g.marks.append(dict(kind="slide", at=(0, -166, 76), r=(22, 56), amount=.8, only=["tube"]))
g.socket("muzzle", (0, 566, BORE)); g.socket("suppressor", (0, 514, BORE)); g.socket("eject", (20, 50, 76), fwd=(1, -.25, .45)); g.socket("sight", (0, 38, TOP + 9)); g.socket("iron_eye", (0, -182, SIGHT))
g.socket("under", (0, 300, 35.6), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 285, 46)); g.socket("stock", (0, -293, 30)); g.socket("laser", (0, 350, TOP + 9))
g.finish()
