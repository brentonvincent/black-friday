"""Impulse Buy - machine pistol from the checkout shelf. Folded sheet steel with spot welds, grey polymer frame, magazine in the grip, wire stock folded
along the right side, a candy-orange cocking knob on the left shoulder. 9 mm, 22 rounds, bolt travels 46 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from a_parts import round9

BORE, TOP, SIGHT, RAKE = 58.0, 80.0, 105.0, 10.0
g = Gun("wpn_mpistol", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9))); SD, PG = "steel_dark", "polymer_grey"
g.part("bolt", (0, 40, BORE)); g.part("mag", (0, -8, -45)); g.part("magx", (0, -8, -45), socket=False); g.part("trigger", (0, 40, 30))
D, F = grip_axis(RAKE); GR = Matrix(((1, 0, 0, 0), (0, D[2], D[1], 0), (0, -D[1], D[2], 0), (0, 0, 0, 1))); SIDES = ((-1, "L"), (1, "R"))

# ------------------------------------------------------------------ upper: folded sheet steel with rolled beads
up = prism(mirror2([(0, 36), (15.0, 36), (16.4, 38), (16.4, 70), (11.0, TOP - 1), (0, TOP - 1)]), -90, 142, "Y"); cut(up, prism(mirror2([(0, 39), (13.6, 39), (13.6, 68.6), (9.6, TOP - 3.4), (0, TOP - 3.4)]), -86, 139, "Y"))
cut(up, prism(fillet([(26, 49, 2), (64, 49, 2), (64, 66, 2), (26, 66, 2)]), 5, 30))                                      # ejection port
c = prism(stadium(-22, 0, 48, 0, 3.0), -12, 12); rot(c, -58, "Y"); cut(up, move(c, (-13.8, 0, 74.4)))                     # knob slot in the left shoulder
for s, _ in SIDES: cut(up, *[prism(fillet([(78 + 20 * k, 46, 2), (88 + 20 * k, 46, 2), (95 + 20 * k, 64, 2), (85 + 20 * k, 64, 2)]), s * 8, s * 30) for k in range(3)])
g.add("body", up, "steel_worn", bevel=.6, seg=2, tag="upper", uv=1.2)
for s, _ in SIDES:
    for z in (43.6, 49.6): g.add("body", cyl((s * 15.8, -78, z), 1.7, 64, "Y", 10, 1.3), "steel_worn", tag="bead", share=f"bead{s}")
    g.add("body", prism(stadium(76, 41.4, 134, 41.4, 1.5), *sorted((s * 15.8, s * 17.1))), "steel_worn", bevel=.5, tag="bead")
pf = prism(fillet([(23, 46, 3), (67, 46, 3), (67, 68.4, 2), (23, 68.4, 2)]), 15.8, 17.0); cut(pf, prism(fillet([(26, 49, 2), (64, 49, 2), (64, 66, 2), (26, 66, 2)]), 0, 40)); g.add("body", pf, "steel_worn", bevel=.35, tag="port")
cap = prism(mirror2([(0, 34.6), (14.6, 34.6), (17.2, 37.6), (17.2, 71), (11.6, TOP + .4), (0, TOP + .4)]), -98, -87.6, "Y"); cut(cap, prism(fillet([(-10.6, 41, 2), (10.6, 41, 2), (10.6, 60, 2), (-10.6, 60, 2)]), -110, -96.9, "Y"), *[counterbore((s * 11, -98, 66.4), (0, -1, 0), 6.8, 1.4) for s in (-1, 1)], *[box((s * 17.6, -93 + 2.6 * k, 52), (2, 1.2, 26)) for k in range(3) for s in (-1, 1)]); g.add("body", cap, PG, bevel=1.1, seg=2, tag="cap", uv=1.2)
for s in (-1, 1): g.add("body", bolt((s * 11, -96.6, 66.4), (0, -1, 0), 6.0, .9), SD, share="cb", tag="cap")
g.rail("body", -70, 62, (0, 0, TOP - 1.4))
g.add("body", lathe([(0, 0), (0, 6.6), (98, 6.6), (98, 0)], (0, 66, BORE), seg=24), "steel", tag="barrel", uv=.7)
nose = lathe([(0, 0), (0, 13.6), (26, 13.6), (30, 12), (38, 10.8), (52, 10.8), (53.4, 9.4), (53.4, 5.2), (30, 4.6), (30, 0)], (0, 141.6, BORE), seg=32)
for s in (-1, 1): cut(nose, *[prism([(178 + 7 * k, 50), (181 + 7 * k, 50), (183 + 7 * k, 72), (180 + 7 * k, 72)], s * 3, s * 20) for k in range(2)])
cut(nose, *[box((14.4 * math.cos(math.radians(60 * k + 30)), 155, BORE + 14.4 * math.sin(math.radians(60 * k + 30))), (3.4, 22, 3.4)) for k in range(6)]); g.add("body", nose, SD, bevel=.4, tag="nose", uv=1.1)

# ------------------------------------------------------------------ lower, grip, front stop
lo = prism(fillet([(-88, 40, 1), (128, 40, 1), (142, 36, 5), (142, 22, 5), (133, 6, 6), (122, 3, 6), (112, 10, 8), (100, 25, 10), (78, 27, 3), (28, 27, 3), (18, 22, 4), (-14, 24, 4), (-32, 28, 8), (-60, 31, 6), (-88, 34, 3)]), -14.6, 14.6); cut(lo, box2((-10.5, -80, 34), (10.5, 120, 60)), *[box((0, 107.4 + (z - 8) * -.62, z), (40, 2.6, 1.5)) for z in (12, 16, 20)])
for s, _ in SIDES: cut(lo, prism(fillet([(84, 30.4, 1.5), (134, 30.4, 1.5), (134, 37, 1.5), (84, 37, 1.5)]), s * 13.9, s * 30))
g.add("body", lo, PG, bevel=1.4, seg=2, tag="lower", uv=1.05)
tg = prism(fillet([(20, 30), (22, 6, 3), (30, -2.5, 6), (62, -2.5, 7), (72, 5, 6), (79, 29, 6), (73, 29, 3), (67, 8, 5), (60, 2.6, 5), (33, 2.6, 5), (27.5, 8, 5), (26, 30)]), -6, 6); g.add("body", tg, PG, bevel=1.1, seg=2, tag="lower")
gr = grip(RAKE, [(36, 25.0, 26.0, 13.6, -3), (24, 26.0, 26.4, 15.2, -1), (10, 25.4, 25.8, 16.2), (-4, 26.2, 26.2, 16.5), (-18, 25.4, 26.4, 16.5), (-32, 26.2, 26.2, 16.4), (-46, 25.4, 26.4, 16.3), (-58, 26.4, 26.8, 16.5, -.6), (-68, 28.2, 28.4, 17.2, -1)], 3.2, 32)
cut(gr, prism([(-90, -80), (60, -80), (60, -60), (-90, -61.5)], -40, 40), xform(prism(rrect(0, 0, 24.8, 38, 3), -100, 60, "Z"), GR)); g.add("body", gr, PG, bevel=1.0, seg=2, tag="grip", uv=1.15)
for s, _ in SIDES:
    g.add("body", place(cyl((0, 0, -1), 5.4, 3.6, "Z", 20, .5), (s * 14.6, 6, 31), (s, 0, 0)), SD, tag="ctl", share="hub"); lev = prism(fillet([(-3.6, -3.6, 1.7), (3.6, -3.6, 1.7), (2.7, 17, 2.3), (-2.7, 17, 2.3)]), 0, 3.0, "Z"); cut(lev, *[box((0, 7.6 + 2.5 * k, 3.3), (12, 1.1, 1.3)) for k in range(4)]); g.add("body", place(lev, (s * 16.2, 6, 31), (s, 0, 0), (0, .98, -.18)), SD, bevel=.45, tag="ctl"); g.add("body", bolt((s * 19.1, 6, 31), (s, 0, 0), 4.4, .4, "slot"), "steel_bright", share="s4", tag="ctl")
    for y, z in ((-78, 37.0), (120, 20), (41, 30.6)): g.add("body", bolt((s * 14.6, y, z), (s, 0, 0), 6, kind="button"), SD, share="b6", tag="bolt")
g.add("body", place(cyl((0, 0, -1), 4.6, 4.2, "Z", 20, .6), (-15.4, 24, 17), (-1, 0, 0)), SD, tag="ctl")
tr = prism(fillet([(36, 35), (43, 35), (45.5, 25, 6), (43.2, 14, 8), (46, 4.4, 1.5), (43, 3.2, 1.2), (37.4, 11, 7), (36.6, 24, 6)]), -3.4, 3.4); g.add("trigger", tr, "steel_bright", bevel=.8, seg=2, tag="trigger")

# ------------------------------------------------------------------ bolt with the knob
b = box2((-9.4, -20, 47), (9.4, 66, 68)); cut(b, box2((2, 40, 60), (12, 70, 70)), *[box((9.4, 12 + 3.4 * k, 57), (1.4, 1.3, 13)) for k in range(4)]); g.add("bolt", b, "steel_bright", bevel=.6, tag="bolt")
g.add("bolt", place(lathe([(-6, 0), (-6, 2.6), (6, 2.6), (6, 0)], axis="Z", seg=16), (-14.4, 46, 74.6), (-.53, 0, .85)), SD, tag="stem"); k = lathe([(5.6, 0), (5.6, 5.0), (6.6, 6.2), (9.4, 6.2), (10.2, 5.4), (11.8, 5.4), (12.6, 6.4), (15.4, 6.4), (17.2, 4.8), (17.6, 0)], axis="Z", seg=24); g.add("bolt", place(k, (-14.4, 46, 74.6), (-.53, 0, .85)), "paint_orange", tag="knob", uv=1.2)

# ------------------------------------------------------------------ wire stock, folded to the right
W = [(10, -103, 72), (17, -104, 72), (21, -100, 72), (21.5, -90, 72), (21.5, 84, 72), (21.5, 90, 70), (21.5, 93, 64), (21.5, 93, 46), (21.5, 90, 40), (21.5, 84, 38), (21.5, -90, 44), (21, -100, 44), (17, -104, 44), (10, -103, 44)]
g.add("body", sweep([tuple(p) for p in W], 2.7, 10), SD, tag="wire"); pd = prism(fillet([(76, 34, 3), (97, 34, 5), (97, 77, 5), (90, 77, 3), (88, 60, 6), (76, 44, 3)]), 18.6, 24.6); cut(pd, *[box((24.6, 88, 40 + 5 * k), (1.8, 40, 1.8)) for k in range(8)]); g.add("body", pd, "rubber", bevel=.9, tag="pad")
for z in (72, 44): g.add("body", cyl((4, -103, z), 4.0, 12, "X", 16, .6), SD, tag="wire"); g.add("body", box((8.6, -99.6, z), (4.6, 7, 5.4)), SD, bevel=.6, tag="wire")

# ------------------------------------------------------------------ sights: blade and notch on the two ends
rs = prism([(-9, TOP + 6.4), (9, TOP + 6.4), (9, TOP + 12), (7.4, SIGHT), (2.3, SIGHT), (2.3, SIGHT - 5), (-2.3, SIGHT - 5), (-2.3, SIGHT), (-7.4, SIGHT), (-9, TOP + 12)], -72, -65, "Y"); cut(rs, *[box((0, -72.1, TOP + 9.4 + 1.1 * k), (30, .8, .5)) for k in range(5)], prism([(-64.9, TOP + 13), (-64.9, SIGHT + 2), (-68.6, SIGHT + 2)], -20, 20)); g.add("body", rs, SD, bevel=.4, tag="sight", uv=1.4); g.add("body", bolt((-9, -68.4, TOP + 9.6), (-1, 0, 0), 4.4, .8), SD, tag="sight")
fs = prism([(-7, TOP - 1.6), (7, TOP - 1.6), (7.6, SIGHT - 3), (6.2, SIGHT + 3.5), (4.4, SIGHT + 3.5), (5.6, SIGHT - 5), (3.4, SIGHT - 13), (1.5, SIGHT - 13), (1.2, SIGHT), (-1.2, SIGHT), (-1.5, SIGHT - 13), (-3.4, SIGHT - 13), (-5.6, SIGHT - 5), (-4.4, SIGHT + 3.5), (-6.2, SIGHT + 3.5), (-7.6, SIGHT - 3)], 126, 133, "Y"); g.add("body", fs, SD, bevel=.4, tag="sight", uv=1.2)
for x in (-4.8, 4.8): g.add("body", cyl((x, -72.12, SIGHT - 2.6), 1.05, .3, "Y", 12), "glow", material="wpn_glow_green", tag="dot")
g.add("body", cyl((0, 125.8, SIGHT - 1.6), .95, .4, "Y", 12), "glow", material="wpn_glow_orange", tag="dot")


# ------------------------------------------------------------------ magazines
def magazine(part, ext):
    b = prism(rrect(0, 0, 22.6, 34.4, 3.2), -92 - ext, 33, "Z"); cut(b, *[cyl((s * 11.3 - 1.5, y, z), 1.7, 3, "X", 12) for z in np.arange(-86 - ext, -62, 12) for y in (0,) for s in (-1, 1)]) if ext else None; g.add(part, xform(b, GR), SD, bevel=.4, tag="mag")
    p = prism(rrect(0, 0, 26, 40, 4), -99 - ext, -90 - ext, "Z"); cut(p, *[box((0, s * 20, -96 - ext + 2.2 * k), (40, 1.6, .9)) for k in range(3) for s in (-1, 1)]); g.add(part, xform(p, GR), PG, bevel=1.2, seg=2, tag="mag")
    for x, t in ((2.6, 37), (-2.8, 30.6)): round9(g, part, tuple(np.array((x, 0, 0)) + D * t - F * 15.5))
    for s in (-1, 1): g.add(part, xform(prism([(-15.5, 29), (14.5, 29), (14.5, 33), (4, 36), (0, 39), (-15.5, 39)], *((-10.2, -8.4) if s < 0 else (8.4, 10.2))), GR), SD, bevel=.3, tag="mag")
magazine("mag", 0); magazine("magx", 45)

# ------------------------------------------------------------------ markings
UP, LO, GP = ["upper"], ["lower"], ["grip"]
g.text("IMPULSE BUY", (-16.4, -46, 62.2), "L", 6.6, .05, "laser", only=UP); g.text("WHILE YOU WAIT", (-16.4, -46, 55.0), "L", 2.7, .05, "laser", only=UP); g.text("9 MM   22 PCS", (-16.4, 24, 62.4), "L", 3.0, .05, "laser", only=UP); g.text("SER. VC-0922-31007", (-16.4, 24, 57.2), "L", 2.2, .05, "laser", only=UP)
g.emboss("wordmark", (16.4, -34, 60.4), "R", 44, 7.6, .05, "laser", only=UP); g.text("NO RETURNS", (16.4, -34, 54.4), "R", 2.8, .05, "laser", only=UP); g.label("price:$129:99:SKU 0922-V", (0, -96.9, 50.5), "K", 19.6, 13.2, 1.5, reach=3, wear=.4, only=["cap"])
g.text("LIMIT ONE PER CUSTOMER", (-13.9, 109, 33.7), "L", 2.6, .14, "white", only=LO); g.text("LIMIT ONE PER CUSTOMER", (13.9, 120.4, 33.7), "R", 2.0, .14, "white", only=LO); [g.text(t, (s * 14.6, y, z), sd, 2.1, .14, k, only=LO) for s, sd in SIDES for t, y, z, k in (("NO", -5.6, 33.2, "white"), ("YES", 4.4, 38.0, "white"), ("YES!", 25.4, 34.6, "orange"))]
for s, sd in SIDES:
    for y in (-83, -56, -28, 0, 68): g.groove([(y + 1.9 * math.cos(math.radians(30 * k)), 39.6 + 1.9 * math.sin(math.radians(30 * k))) for k in range(12)], sd, .55, .16, closed=True, only=UP, reach=1.5)          # spot welds
    g.stipple(on_grip(RAKE, [(16, -20), (17, 10), (8, 17), (-61, 18.5), (-61, -19)]), sd, "brick", 3.0, .34, only=GP); g.stipple([(120, 7), (128, 8), (139, 25), (112, 26), (109, 22)], sd, "brick", 3.0, .3, only=LO)
for sd in ("K", "F"): g.stipple([(-9.5, 14), (9.5, 14), (10, -59), (-10, -59)], sd, "lines", 2.3, .34, only=GP)
g.wear((-21, 46, 86), 16, 1.0); g.wear((0, 180, 58), 30, .9); g.wear((0, -90, 78), 26, .6); g.wear((22, 70, 74), 34, .35); g.wear((22, 20, 38), 34, .3); g.wear((-17, 20, 32), 14, .7); g.wear((0, 130, 100), 18, .5); g.wear((0, 128, 8), 24, .6); g.wear((-13, 14, 74), 40, .5); g.wear((17, 45, 58), 24, .3); g.wear((0, 0, -20), 44, .35)
g.wear((20, 28, 60), 20, .5, "brass"); g.wear((0, 195, BORE), 34, 1.0, "soot"); g.wear((14, 45, 58), 28, .45, "soot"); g.wear((0, 0, -4), 60, .5, "smudge"); g.wear((-16, 10, 60), 34, .35, "smudge"); g.wear((0, 0, -90), 40, .5, "dirt"); g.wear((0, -96, 50), 24, .4, "smudge")

g.socket("muzzle", (0, 195, BORE)); g.socket("suppressor", (0, 172, BORE)); g.socket("eject", (16.5, 45, 60), fwd=(1, -.1, .5)); g.socket("sight", (0, -4, TOP + 8)); g.socket("iron_eye", (0, -300, SIGHT)); g.socket("under", (0, 122, 3), up=(0, 0, -1))
g.socket("laser", (0, 48, TOP + 8)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 122, 16)); g.socket("stock", (0, -99, 58))
g.extra.update(hidden=["magx"], mid=(0, 30, 50), hold=dict(pos=(.08, .33, -.15), yaw=2.0, pitch=2.0, roll=-1.0))
g.finish()
