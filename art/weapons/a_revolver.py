"""Price Check - the heavy six-shot revolver, 11 mm. Slab barrel with slanted vents whose rib ends like a price tag, blued steel, walnut scales on a steel
strap. The cylinder swings out to the left on a real door hinge (pivot = part `crane`); cartridges are separate meshes, so a reload can drop and refill them."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BORE, CYL, SIGHT, RAKE = 72.0, 57.0, 96.0, 17.0
CY0, CY1, CR = 10.0, 54.0, 22.6                                     # cylinder back/front and radius; chambers sit 15 mm from its axis
HX, HZ = -9.6, 33.0                                                 # the hinge the cylinder swings on
g = Gun("wpn_revolver", lods=((1.0, 3.0), (.4, 10.0), (.12, 1e9))); BL, SD, SB = "blued", "steel_dark", "steel_bright"
g.part("cylinder", (0, 32, CYL)); g.part("crane", (HX, 63, HZ)); g.part("rounds", (0, 32, CYL), socket=False); g.part("loader", (0, 32, CYL), socket=False); g.part("hammer", (0, -14, 48)); g.part("trigger", (0, 35, 33))

# ------------------------------------------------------------------ frame: slim top strap, round shield behind the cylinder, hinge at the lower left
fr = prism(fillet([(-19, 84, 3), (-6, 90.5, 3), (72, 90.5, 1), (72, 35, 4), (68, 29, 3), (12, 29, 3), (2, 24, 6), (-4, 10, 8), (-16, 10, 3), (-30, 40, 14), (-26, 62, 12), (-20, 70, 4)]), -11.2, 11.2); common(fr, prism(mirror2([(0, 0), (8.6, 0), (8.6, 22), (11.2, 30), (11.2, 76), (8.4, 84), (8.4, 92), (0, 92)]), -60, 100, "Y")); common(fr, prism(fillet([(-11.2, 80), (-11.2, -4, 16), (-6.2, -36), (6.2, -36), (11.2, -4, 16), (11.2, 80)][::-1]), 0, 100, "Z"))
cut(fr, prism(rrect((CY0 + CY1) / 2, 57.4, CY1 - CY0 + 1.6, 49.6, 1.2), -30, 30), box2((-3.9, -40, 62), (3.9, -4, 100)), cyl((0, 40, BORE), 5.0, 40, seg=20), box2((-30, 54.0, 36.6), (5.4, 80, 62.8)), cyl((HX, 58.8, HZ), 4.2, 8.4, seg=20))
g.add("body", fr, BL, bevel=.9, seg=2, tag="frame", uv=1.1)
for y0, y1 in ((54.4, 58.6), (67.2, 71.6)): g.add("body", cyl((HX, y0, HZ), 3.5, y1 - y0, seg=20, ch=.5), BL, tag="hinge", share="kn")
g.add("body", cyl((HX, 53.6, HZ), 1.5, 19.2, seg=12, ch=.4), SB, tag="hinge")
sh = lathe([(-17, 0), (-17, 7.5), (-13.6, 13), (-7, 18), (-1, 21), (4.6, 22.2), (8.7, 22.2), (8.7, 0)], (0, 0, CYL), seg=48); cut(sh, box2((-3.9, -40, 40), (3.9, -4, 100)), box2((-40, -40, 0), (-12.4, 4.2, 120))); g.add("body", sh, BL, bevel=.6, seg=2, tag="shield", uv=1.1)
tg = prism(fillet([(60, 31, 2), (30, 31, 2), (8, 30, 3), (-3, 24, 4), (-3, 21), (8, 26, 3), (24, 14, 8), (30, 2.4, 9), (58, 2.4, 9), (69, 13, 9), (71.4, 33, 3), (67.4, 33, 2), (65, 14, 8), (56, 6.2, 7), (33, 6.2, 7), (27.4, 15, 8), (27, 27, 2), (60, 27, 2)]), -5.4, 5.4); g.add("body", tg, BL, bevel=1.1, seg=2, tag="guard")

# ------------------------------------------------------------------ barrel: slab with full underlug, vents, rib
o = [(0, 40.5), (6.5, 40.5), (9.2, 44), (9.2, 52), (11.4, 64), (11.4, 79), (8.4, 84), (5.2, 85.5), (5.2, 91.5), (0, 91.5)]
br = prism(mirror2(o), 71.6, 224, "Y"); cut(br, cyl((0, 60, BORE), 4.6, 200, seg=24), cyl((0, 221.4, BORE), 7.2, 10, seg=28), box2((-30, 70, 51.4), (4.4, 81, 62.6)), prism([(196, 30), (240, 30), (240, 66), (222, 52), (208, 40.4)], -30, 30), prism(fillet([(224.1, 100), (224.1, 80), (212, 92, 2), (212, 100)]), -30, 30))
for k in range(3): cut(br, prism(fillet([(92 + 36 * k, 82.4, 1.4), (116 + 36 * k, 82.4, 1.4), (121 + 36 * k, 88.6, 1.4), (97 + 36 * k, 88.6, 1.4)]), -30, 30))
for s in (-1, 1): cut(br, prism(fillet([(86, 45, 3), (190, 45, 3), (205, 60, 4), (86, 60, 3)]), s * 8.6, s * 30))
g.add("body", br, BL, bevel=.8, seg=2, tag="barrel", uv=1.1); g.add("body", bolt((11.4, 80, 71), (1, 0, 0), 4.4, .4, "pin"), BL, tag="screw")

# ------------------------------------------------------------------ sights: orange blade, adjustable notch with a white outline
g.add("body", prism(fillet([(186, 91), (214, 91), (214, 93), (210, SIGHT, .6), (203, SIGHT, .6)]), -1.7, 1.7), BL, bevel=.25, tag="sight", uv=1.3); g.add("body", prism([(203.6, 92.6), (206, 92.6), (206, SIGHT - .4), (202.2, SIGHT - .4)], -1.2, 1.2), "glow", material="wpn_glow_orange", tag="dot")
rs = prism([(-8.8, 90.6), (8.8, 90.6), (8.8, SIGHT), (1.9, SIGHT), (1.9, SIGHT - 4), (-1.9, SIGHT - 4), (-1.9, SIGHT), (-8.8, SIGHT)], -14, -9.6, "Y"); cut(rs, *[box((s * 5.9, -14, 91.4 + .9 * k), (4.4, .7, .4)) for k in range(4) for s in (-1, 1)]); g.add("body", rs, SD, bevel=.3, tag="sight", uv=1.4)
g.add("body", prism([(-3.1, SIGHT - .5), (-3.1, SIGHT - 5.1), (3.1, SIGHT - 5.1), (3.1, SIGHT - .5), (2.2, SIGHT - .5), (2.2, SIGHT - 4.3), (-2.2, SIGHT - 4.3), (-2.2, SIGHT - .5)], -14.14, -13.6, "Y"), "paint_white", tag="sight", uv=1.4); g.add("body", bolt((8.8, -11.8, 93.2), (1, 0, 0), 3.6, .6, "slot"), SD, tag="sight")
tn = prism(fillet([(-14, 90), (26, 90), (26, 91.8, .8), (-8, 93.4, 1), (-14, 93.4)]), -6.6, 6.6); cut(tn, *[box((0, 17.4 + 1.6 * k, 92.3), (20, .7, .8)) for k in range(5)]); g.add("body", tn, SD, bevel=.4, tag="sight", uv=1.2); g.add("body", bolt((0, 9, 92.0), (0, 0, 1), 4.8, .8, "slot"), SD, tag="sight")

# ------------------------------------------------------------------ grip: steel strap between two walnut scales, brass tag inlay
T = [(30, 17, 22, 12.4, 1), (18, 22, 24, 14.2), (6, 22.5, 23, 15.8), (-8, 20.5, 23.5, 16.5), (-22, 23.5, 23.5, 16.3), (-36, 21, 23, 15.9), (-50, 24, 24, 16.3, -1), (-62, 26, 25, 17.2, -2), (-70, 25, 24, 16.4, -2), (-73, 21, 20, 13, -2)]
wd = grip(RAKE, T, 2.4, 32); cut(wd, box2((-5.7, -120, -120), (5.7, 120, 120))); g.add("body", wd, "wood", bevel=.7, tag="grip", uv=1.2, limit=40)
co = grip(RAKE, [(r[0] - (.5 if i == len(T) - 1 else 0), r[1] + .3, r[2] + .3, *r[3:]) for i, r in enumerate(T)], 2.4, 32); common(co, box2((-5.6, -120, -120), (5.6, 120, 120))); g.add("body", co, BL, bevel=.4, tag="strap", uv=1.15)
D, F = grip_axis(RAKE)
for s in (-1, 1):
    P = D * 14.5 + F * -1.0; g.add("body", place(prism(fillet([(-4.6, -7, 1.3), (4.6, -7, 1.3), (4.6, 3.4, 1.1), (0, 8, 1.3), (-4.6, 3.4, 1.1)]), -3, .45, "Z"), (s * 14.75, P[1], P[2]), (s, 0, .10), (0, .3, .95)), "brass", bevel=.35, tag="medal", uv=1.3); g.add("body", place(cyl((0, 4.4, -1), 1.1, 1.55, "Z", 12), (s * 14.75, P[1], P[2]), (s, 0, .10), (0, .3, .95)), SD, tag="medal")
    P = D * -31 + F * -1; g.add("body", place(cyl((0, 0, -2), 4.4, 2.2, "Z", 20, .4), (s * 15.95, P[1], P[2]), (s, 0, 0)), "brass", tag="medal"); g.add("body", bolt((s * 16.1, P[1], P[2]), (s, 0, 0), 5.8, .6, "slot"), SD, tag="medal")

# ------------------------------------------------------------------ controls
la = prism(fillet([(-10, 54, 2.5), (0, 54, 2.5), (2, 64.4, 2), (-6, 66.6, 2.5), (-12, 62, 2)]), -16.8, -11.6); cut(la, *[box((-16.8, -11 + 1.7 * k, 60), (1.3, .75, 30)) for k in range(8)], *[box((-16.8, -5, 54.6 + 1.7 * k), (1.3, 30, .75)) for k in range(7)]); g.add("body", la, SD, bevel=.5, tag="latch", uv=1.3)
for y, z, d in ((-12.6, 28, 4.4), (44, 30.9, 3.0), (17, 30.9, 3.0)): g.add("body", bolt((11.0 if d < 4 else 9.3, y, z), (1, 0, 0), d, .4, "slot"), BL, share=f"s{d}", tag="screw")
tr = prism(fillet([(30, 36), (40, 36), (42, 28, 6), (39.6, 19, 8), (43.6, 8.6, 1.5), (40.6, 7.6, 1.2), (34.6, 16, 7), (32, 27, 6)]), -3.6, 3.6); cut(tr, *[box((x, 41, 18), (.8, 6.4, 24)) for x in (-1.8, 0, 1.8)]); g.add("trigger", tr, SB, bevel=.8, tag="trigger")
hm = prism(fillet([(-19, 47, 3), (-10, 45, 3), (-7.4, 60, 6), (-4.6, 74, 1), (-6, 80, 2), (-13, 81, 3), (-24, 90.5, 3), (-33, 91, 2), (-34, 87.6, 1.5), (-25, 84.5, 5), (-17, 74, 8), (-16, 60, 8)]), -3.5, 3.5); cut(hm, *[prism(fillet([(-13.6, 62, 2), (-9.6, 62, 2), (-8.4, 76, 2), (-13, 76, 2)]), s * 2.6, s * 9) for s in (-1, 1)]); g.add("hammer", hm, SB, bevel=.7, seg=2, tag="hammer")
sp = prism(fillet([(-25, 88, 1), (-34, 91.4, 1), (-35.4, 88, 1.2), (-27, 84.8, 1)]), -5.6, 5.6); cut(sp, *[box((0, -26.9 - 1.75 * k, 89.05 + .62 * k), (20, .8, 1.3)) for k in range(5)], *[box((x, -31, 90.4), (.7, 14, 1.5)) for x in (-3.4, -1.7, 0, 1.7, 3.4)]); g.add("hammer", sp, SB, bevel=.25, tag="hammer", uv=1.3)

# ------------------------------------------------------------------ cylinder, crane, rounds, speed loader
cy = lathe([(0, 0), (0, CR - 1.4), (1.4, CR), (41, CR), (44, CR - 2.2), (44, 0)], (0, CY0, CYL), seg=48); ch = [(15 * math.sin(math.radians(60 * k)), 15 * math.cos(math.radians(60 * k))) for k in range(6)]
cut(cy, *[cyl((x, CY0 - 5, CYL + z), 5.3, 60, seg=18) for x, z in ch], cyl((0, CY0 - 5, CYL), 3.0, 60, seg=14))
for k in range(6):
    a = math.radians(60 * k + 30); q = (24.6 * math.sin(a), CY0 + 17, CYL + 24.6 * math.cos(a)); cut(cy, cyl(q, 5.2, 40, seg=18, ch=0), lathe([(-5.2, 0), (-3.6, 3.4), (0, 5.2), (1, 5.2), (1, 0)], q, seg=18)); b = math.radians(60 * k + 12); cut(cy, box((22.4 * math.sin(b), CY0 + 6.5, CYL + 22.4 * math.cos(b)), (3.4, 5, 3.4)))
g.add("cylinder", cy, BL, bevel=.35, tag="cyl", uv=1.15)
g.add("cylinder", lathe([(-1.2, 0), (-1.2, 8.2), (.4, 8.8), (.4, 0)], (0, CY0, CYL), seg=24), SB, tag="star"); g.add("cylinder", cyl((0, CY0, CYL), 2.8, 69, seg=14, ch=.6), SB, tag="rod", uv=.6)
cr = prism(fillet([(55.0, 37.2, 1.5), (71.2, 37.2, 3), (71.2, 62.2, 1.5), (55.0, 62.2, 1.5)]), -11.0, 4.9); cut(cr, cyl((0, 50, CYL), 3.1, 40, seg=16)); g.add("crane", cr, BL, bevel=.6, tag="crane"); g.add("crane", cyl((HX, 59.2, HZ), 3.5, 7.6, seg=20, ch=.5), BL, tag="crane"); g.add("crane", box2((-10.6, 59.4, 32.6), (-6.2, 66.6, 38)), BL, bevel=.4, tag="crane")


def rounds(part, dy=0.0):
    for x, z in ch:
        g.add(part, lathe([(-1.1, 0), (-1.1, 2.2), (-.9, 2.3), (-.9, 5.6), (-.5, 6.1), (.6, 6.1), (.6, 5.0), (32, 4.9), (32, 0)], (x, CY0 + dy, CYL + z), seg=18), "brass", tag="round", share="r44"); g.add(part, lathe([(32, 0), (32, 4.7), (36, 4.4), (39.4, 3.0), (40, 0)], (x, CY0 + dy, CYL + z), seg=14), "copper", tag="round", share="b44")
rounds("rounds"); rounds("loader")
g.add("loader", lathe([(-15, 0), (-15, 7.4), (-14, 8.4), (-7.4, 8.4), (-6.6, 9.6), (-6.4, 20.6), (-5.4, 21.4), (1.6, 21.4), (1.6, 0)], (0, CY0, CYL), seg=36), "polymer", tag="loader"); g.add("loader", knurl_ring((0, CY0 - 22, CYL), 7.2, 8, 16), SB, tag="loader")

# ------------------------------------------------------------------ markings
BA, GP = ["barrel"], ["grip"]
g.text("PRICE CHECK", (-8.6, 141, 52.6), "L", 8.4, .26, "silver", only=BA, reach=2); g.text("BUY FIVE, GET ONE FREE", (-11.4, 146, 71.4), "L", 3.5, .18, "silver", only=BA, reach=2)
g.emboss("wordmark", (8.6, 122, 52.6), "R", 58, 9.6, .22, "silver", only=BA, reach=2); g.text("11 MM", (8.6, 175, 52.6), "R", 5.0, .22, "silver", only=BA, reach=2); g.text("ALL SALES FINAL", (11.4, 146, 71.4), "R", 4.0, .18, "silver", only=BA, reach=2)
g.text("SER. VC-1100-00042", (11.2, 31, 31.0), "R", 1.9, .12, only=["frame"]); g.text("PUSH", (-12.2, -12.6, 50.6), "L", 1.8, .1, only=["shield"]); g.groove([(-19, 16), (-3, 15.4), (1, 24), (5, 28), (8, 34)], "R", .32, .2, only=["frame"])
g.stipple([(-5, 78), (5, 78), (5, 183), (-5, 183)], "T", "lines", 1.7, .3, only=BA, reach=3, border=.4); g.stipple([(-5.2, 22), (5.2, 22), (5.2, -58), (-5.2, -58)], "K", "lines", 1.9, .26, only=["strap"], border=.3)
for s, sd in ((-1, "L"), (1, "R")): g.stipple(on_grip(RAKE, [(3, -17), (3, 15), (-10, 13.5), (-22, 16), (-36, 14.6), (-52, 16), (-56, -17), (-30, -16.5)]), sd, "diamond", 2.3, .36, only=GP)
g.wear((0, 224, 86), 20, .6); g.wear((0, 205, 44), 26, .55); g.wear((0, 150, 91), 60, .4); g.wear((-23, 32, 57), 26, .75); g.wear((23, 32, 57), 26, .6); g.wear((-15, -4, 60), 14, .8); g.wear((0, -33, 90), 14, .9); g.wear((0, -24, -2), 34, .8); g.wear((0, 48, 4), 26, .5); g.wear((0, 70, 90), 30, .4); g.wear((0, -10, -70), 26, .7)
g.wear((0, 58, 70), 18, .8, "soot"); g.wear((0, 224, BORE), 20, .9, "soot"); g.wear((0, 0, 0), 62, .45, "smudge"); g.wear((-11, 120, 72), 40, .35, "smudge"); g.wear((0, 20, 30), 24, .5, "dirt")

g.socket("muzzle", (0, 224, BORE)); g.socket("eject", (-20, 0, CYL), fwd=(0, -1, -.3)); g.socket("sight", (0, 34, 90.5)); g.socket("iron_eye", (0, -330, SIGHT)); g.socket("under", (0, 150, 40.5), up=(0, 0, -1)); g.socket("laser", (0, 118, 40.5), up=(0, 0, -1))
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (-12, 12, -12)); g.socket("stock", (0, -30, 40)); g.socket("mag", (0, 32, CYL)); g.socket("cylinder", (0, 32, CYL), on="crane")
g.extra.update(hidden=["loader"], mid=(0, 30, 55), hold=dict(pos=(.075, .36, -.145), yaw=2.0, pitch=2.0, roll=-1.0))
g.finish()
