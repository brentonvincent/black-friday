"""Old Stock - lever-action rifle that stood in the back of the warehouse since before the first sale. The receiver is cast from the brass of an old cash register, with four of its keys
as screw caps; octagon barrel gone brown, a cracked stock bound with brass wire, a lever wrapped in rawhide, a leather cuff with six cartridges. 8 rounds in the tube, loaded one by one at the gate on the right."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BZ, TZ, RT, SIGHT = 56.0, 33.6, 9.8, 82.6                               # bore, magazine tube, its radius, line of sight
R0, R1, MY = 24.0, 148.0, 600.0                                         # receiver from - to, muzzle
PY, PZ = 116.0, 15.0                                                    # the lever turns here, 52 degrees down
g = Gun("wpn_lever")
g.part("bolt", (0, 52, BZ)); g.part("lever", (0, PY, PZ)); g.part("hammer", (0, 45, 25)); g.part("shell", (-28.6, -100, 10)); g.part("trigger", (0, 62, 16))
BR, BL, SB, SD, WO, LE = "brass_cast", "browned", "steel_bright", "steel_dark", "oldwood", "harness"
AF = lambda y: float(np.interp(y, [R1, 336], [12.0, 10.9]))              # half of the octagon across the flats

# ------------------------------------------------------------------ receiver: brass box, open above the bolt, side plates let in
rc = prism(fillet([(R0, 15.6, 3), (R0, 42, 4), (46, 59.6, 14), (62, 68.4, 8), (R1, 68.4, 1.2), (R1, 17, 2), (139, 12.2, 4), (36, 12.2, 3)]), -16.6, 16.6)
cut(rc, cyl((0, 16, BZ), 10.3, 126, seg=32), prism(rrect(0, 101, 18.6, 62, 4), BZ, 90, "Z"), box2((-5.0, 10, 37), (5.0, 63, 95)), box2((-4.4, 40, 8), (4.4, 128, 30)))
g.add("body", rc, BR, bevel=1.5, seg=3, tag="receiver", uv=1.2)
PL = [(40.5, 21.5, 2), (40.5, 45, 5), (51, 55, 8), (62, 62.6, 6), (142, 62.6, 2), (142, 21.5, 2)]
for s in (-1, 1):
    pl = prism(fillet(PL), *((15.6, 18.0) if s > 0 else (-18.0, -15.6)))
    if s > 0: cut(pl, prism(stadium(64, 33.6, 96, 33.6, 8.6, 12), 10, 30))
    g.add("body", pl, BR, bevel=.55, seg=2, tag="plate", uv=1.45)
    for (y, z), n in zip(((49.4, 29.2), (133.2, 29.2), (133.2, 54.8), (62.4, 53.6)), ("5", "10", "25", "50")):
        if s > 0 and y == 49.4: y, z = 48.6, 42.4
        g.add("body", place(lathe([(-.6, 0), (-.6, 5.6), (1.0, 5.6), (1.9, 4.9), (1.9, 4.35), (1.1, 4.3), (1.1, 0)], axis="Z", seg=20), (s * 18.0, y, z), (s, 0, 0)), "nickel_old", tag="keyrim", share="krim", uv=1.4)
        g.add("body", place(lathe([(.4, 0), (.4, 4.3), (1.35, 4.3), (1.75, 3.6), (1.95, 0)], axis="Z", seg=18), (s * 18.0, y, z), (s, 0, 0)), "enamel_cream", tag="key", uv=1.7); g.text(n, (s * 19.9, y, z), "L" if s < 0 else "R", 4.4 if len(n) < 2 else 3.7, 0, "black", font="print", only="key", reach=2)
g.add("body", prism(stadium(65.4, 33.6, 94.6, 33.6, 7.4, 12), 15.4, 17.2), "nickel_old", bevel=.8, seg=2, tag="gate", uv=1.4); g.add("body", prism(fillet([(66, 38), (66, 29, 3), (74, 27, 3), (74, 40, 3)]), 14, 16.0), "hole", tag="gate")
g.add("body", tube((0, 141.6, BZ), 12.4, 10.0, 5, "Y", 28, .4), SB, tag="chamber", uv=.8); g.add("body", box2((-9.0, 66, 40), (9.0, 132, 45.6)), SB, bevel=.8, tag="carrier", uv=.8)
g.add("body", place(bolt((0, 0, 0), (0, 0, 1), 8.4, .7, "slot", 22), (16.6, PY, PZ + 2.2), (1, 0, 0)), "steel", tag="pivot"); g.add("body", place(bolt((0, 0, 0), (0, 0, 1), 8.4, .7, "slot", 22), (-16.6, PY, PZ + 2.2), (-1, 0, 0)), "steel", tag="pivot")

# ------------------------------------------------------------------ bolt, hammer, trigger, tang
bo = lathe([(0, 0), (0, 5.2), (1.2, 6.0), (11, 6.0), (13, 9.4), (13.6, 9.8), (80, 9.8), (81, 9.2), (81, 0)], (0, 51, BZ), seg=36); cut(bo, box2((-20, 66, BZ + 8.2), (20, 118, 90)), cyl((0, 50, BZ), 2.2, 3, seg=14)); g.add("bolt", bo, SB, bevel=.35, tag="bolt", uv=1.35)
g.add("bolt", prism(fillet([(74, BZ + 7.4), (131.4, BZ + 7.4), (131.4, BZ + 9.4, .6), (126, BZ + 10.6, 2), (84, BZ + 10.2, 3), (74, BZ + 8.6, 1)]), -2.7, 2.7), "steel", bevel=.4, tag="extractor", uv=1.2); g.add("bolt", cyl((0, 50.4, BZ), 1.9, 3, seg=14, ch=.4), "steel", tag="pinend")
hm = prism(fillet([(38.5, 21), (51, 21), (51.5, 40, 6), (45.5, 55, 8), (39, 62.6, 5), (27.5, 69.4, 6), (13.6, 73.6, 2.4), (11.6, 70.6, 1.6), (20.6, 65.0, 7), (31, 55.4, 9), (36.6, 41, 9)]), -4.4, 4.4); cut(hm, *[box((0, 14.8 + 2.0 * k, 74.6 - .75 * k), (12, .85, 2.2)) for k in range(6)], cyl((-10, 41.8, 47), 2.3, 20, "X", 16)); g.add("hammer", hm, "steel", bevel=.7, seg=2, tag="hammer", uv=1.4)
tr = prism(fillet([(58, 22), (66.6, 22), (67.4, 12, 7), (64.4, 2, 9), (66.8, -6.4, 1.6), (63.8, -7.6, 1.4), (59.6, 0, 9), (58.4, 12, 8)]), -3.4, 3.4); g.add("trigger", tr, SB, bevel=1.0, seg=2, tag="trigger", uv=1.3)
ts = prism(fillet([(30, 40), (30, 46.4, 1), (8, 42.6, 30), (-16, 39.4, 30), (-39, 38.6, .8), (-39, 35.6), (-16, 36.0), (8, 38.6), (24, 41)]), -6.6, 6.6); g.add("body", ts, BR, bevel=.9, seg=2, tag="tang", uv=1.25)
for y, z in ((-8, 40.4), (-32, 38.8)): g.add("body", bolt((0, y, z), (0, -.10, .995), 5.6, .55, "slot", 16), "steel", tag="tangscrew", share="tscr")

# ------------------------------------------------------------------ barrel: eight sides up to the end of the wood, a turned ring, then round; tube below it
oc = prism(ngon(0, BZ, AF(R1) / math.cos(math.pi / 8), 8, 22.5), R1 - .4, 336, "Y")
for v in oc.data.vertices:
    k = AF(v.co.y) / AF(R1); v.co.x *= k; v.co.z = BZ + (v.co.z - BZ) * k
g.add("body", oc, BL, bevel=.35, tag="octagon", uv=1.2)
g.add("body", lathe([(0, 9.6), (0, 11.7), (1.4, 12.2), (3.4, 12.2), (4.6, 11.2), (6.4, 10.4), (9.6, 11.0), (11.6, 11.0), (13.2, 9.7), (120, 9.2), (MY - 337.4, 8.8), (MY - 336.4, 8.3), (MY - 336.4, 6.9), (MY - 337.6, 6.0), (MY - 345, 5.8), (MY - 372, 5.8), (MY - 372, 7.6), (6, 7.6)], (0, 336, BZ), seg=40, closed=True), BL, tag="barrel", uv=1.1)
TE = 566.0; g.add("body", cyl((0, R1 - 1, TZ), RT, TE - R1 + 1, "Y", 30, .5), BL, tag="tube", uv=1.0); g.add("body", lathe([(0, 0), (0, RT + .7), (7, RT + .7), (9.4, RT - .6), (10.6, RT - 3), (10.6, 0)], (0, TE, TZ), seg=30), "brass_old", tag="tubecap", uv=1.2); g.add("body", bolt((0, TE + 10.4, TZ), (0, 1, 0), 7.4, .5, "slot", 18), "steel", tag="tubecap")
def ring8(r0, r1, y0, y1): o = prism(fillet([(-r1, TZ, 0), *[(-r1 * math.cos(a), TZ - r1 * math.sin(a)) for a in np.linspace(.12, math.pi - .12, 13)], (r1, TZ), (r0 + 2.4, BZ), *[((r0 + 2.4) * math.cos(a), BZ + (r0 + 2.4) * math.sin(a)) for a in np.linspace(.12, math.pi - .12, 13)], (-r0 - 2.4, BZ)][::-1]), y0, y1, "Y"); return o
bd = ring8(9.0, 12.0, 512, 524); g.add("body", bd, BL, bevel=.9, seg=2, tag="band", uv=1.1); g.add("body", bolt((-10.9, 518, 45.6), (-1, 0, 0), 5.4, .7, "slot", 16), "steel", tag="band"); g.add("body", cyl((10.4, 518, 45.6), 2.3, 1.6, "X", 14, .4), "steel", tag="band")
g.add("body", sweep(spline([(-2.6, 518, 20.6), (-9.8, 518, 18.6), (-11.4, 518, 9.6), (-7, 518, 5.2), (0, 518, 4.6), (7, 518, 5.2), (11.4, 518, 9.6), (9.8, 518, 18.6), (2.6, 518, 20.6)], 4), 1.5, 8), "steel", tag="swivel", hard=64); g.add("body", cyl((-4.4, 518, 20.4), 2.6, 8.8, "X", 12, .5), "steel", tag="swivel")

# sights: a leaf with horns in a foot, a ramp in front with a brass bead that glows a little
g.add("body", prism(fillet([(180, 66), (222, 66), (222, 70.2, 1), (217, 72.0, 2), (187, 72.0, 2), (180, 69.0, 1)]), -6.6, 6.6), BL, bevel=.6, tag="sightfoot", uv=1.2)
N = lambda r, a0, a1, n: [(r * math.sin(a), SIGHT + r * math.cos(a)) for a in np.linspace(a0, a1, n)]
horn = [(-7.6, 71), (7.6, 71), (8.8, 79, 3), (8.6, 85.6, 3), (5.4, 88.0, 1.2), (4.2, 86.8, .8), (5.2, 84.0, 2), (2.5, 82.4, .7), *N(2.15, math.pi * .56, math.pi * 1.44, 9), (-2.5, 82.4, .7), (-5.2, 84.0, 2), (-4.2, 86.8, .8), (-5.4, 88.0, 1.2), (-8.6, 85.6, 3), (-8.8, 79, 3)]
g.add("body", prism(fillet(horn), 184.2, 186.6, "Y"), SD, bevel=.3, tag="leaf", uv=1.6); g.add("body", prism([(-.7, 73.4), (.7, 73.4), (.7, 79.2), (-.7, 79.2)], 183.6, 184.3, "Y"), "brass", tag="leafline")
ld = prism(fillet([(189, 72.0), (219, 72.0), (219, 73.7, .5), (189, 73.7, .5)]), -5.0, 5.0); cut(ld, prism(rrect(0, 205, 4.6, 22, 1), 60, 90, "Z")); g.add("body", ld, "steel", bevel=.3, tag="ladder", uv=1.5)
g.add("body", prism(fillet([(546, 62), (590, 62), (590, 72.2, 1.2), (570, 73.0, 5), (556, 67.4, 18), (546, 64.6)]), -4.2, 4.2), BL, bevel=.7, tag="ramp", uv=1.2); g.add("body", prism(fillet([(571, 71.6), (587.4, 71.6), (586.4, SIGHT - .4, 1.2), (581.4, SIGHT - .4, 1.2), (574, 75.8, 4)]), -1.25, 1.25), SD, bevel=.25, tag="blade", uv=1.4)
g.add("body", lathe([(0, 0), (0, 1.75), (.35, 2.1), (5.6, 2.1), (6, 1.8), (6, 0)], (0, 580.4, SIGHT), seg=16), "brass", tag="bead"); g.add("body", lathe([(-.45, 0), (-.3, .9), (.1, 1.5), (.6, 1.6), (.6, 0)], (0, 580.1, SIGHT), seg=14), "paint_orange", tag="bead", material="wpn_glow_orange")

# ------------------------------------------------------------------ fore-end with a brass nose
wo = s_ext([(150, 54.5, 1), (318, 53.5, 2), (318, 21.6, 8), (240, 17.6, 80), (150, 18.6, 2)], -30, 30, r=8.0, half=swell([140, 190, 250, 324], [16.8, 18.8, 19.6, 17.2], 34))
mold(g, "body", s_sub(wo, s_cyl((0, 150, BZ), (0, 330, BZ), 12.6, .3, 11.6), s_box((-12.0, 140, 54), (12.0, 340, 80), .3), k=.8), (-22, 148.6, 14), (22, 318, 57), WO, vox=1.05, tris=2600, tag="foreend", uv=1.2)
nc = s_ext([(317, 53.5, .4), (336, 52, 4), (336, 24, 7), (317, 21.2, .4)], -18.4, 18.4, r=6.0); mold(g, "body", s_sub(nc, s_cyl((0, 300, BZ), (0, 350, BZ), 11.6, .3, 11.4), s_box((-11.4, 300, 55), (11.4, 350, 80), .3), k=.6), (-20, 316, 18), (20, 337, 56), "brass_old", vox=.9, tris=900, tag="nose", uv=1.2)
for s in (-1, 1): g.add("body", bolt((s * 18.2, 327, 38), (s, 0, 0), 5.0, .6, "slot", 16), "steel", tag="nose", share="nscr")
g.rail("body", 372, 420, (0, 0, 18.8), (0, 0, -1), SD, uv=.9); ft = prism(rrect(0, 396, 20, 58, 3), 17.4, 23, "Z"); g.add("body", ft, SD, bevel=.5, tag="foot", uv=.8)
for y in (378, 414): cl = tube((0, y - 4, TZ), RT + 2.4, RT - .1, 8, "Y", 24, .4); g.add("body", cl, SD, tag="foot", uv=.8, share="clamp")

# ------------------------------------------------------------------ stock: straight comb, small pistol grip, hollow brass butt plate
hw = swell([-330, -240, -140, -80, -30, 8, 26], [20.8, 20.0, 18.6, 17.4, 16.6, 16.8, 16.8], 30)
main = s_ext([(R0 + .4, 45.8, .6), (4, 41.6, 40), (-22, 38.4, 30), (-48, 38.0, 20), (-74, 41.0, 20), (-130, 41.4, 80), (-330, 30.2, 1), (-330, -96, 1), (-280, -84, 30), (-200, -58, 90), (-112, -29.0, 60), (-66, -15.0, 20), (-30, -12, 20), (10, 6, 20), (R0 + .4, 13.0, 2)], -34, 34, r=11.5, half=hw)
ga, gb_ = (0, 24, 28), (0, -33.0, -40.4); gr = s_grip(ga, gb_, [(0, 17, 18, 15.8), (.2, 18.6, 19, 16.0), (.42, 19.0, 20, 16.4), (.62, 19.6, 21, 16.9), (.8, 20.0, 21.4, 16.6), (.92, 19.2, 20.6, 15.8), (1, 18, 19.2, 14.6)], 2.2, 5.0, soft=11)
wood = s_and(s_add(main, gr, k=9), s_box((-40, -330, -120), (40, R0 + .2, 120), .3)); beds = [prism(fillet([(40, 90), (40, 41.0), (24, 40.4), (8, 38.0), (-16, 35.4), (-39.4, 35.0), (-39.4, 90)]), -6.75, 6.75)]
mold(g, "body", s_and(wood, s_sub(s_box((-60, -400, -140), (60, 60, 120), .1), s_cyl((-60, -452, -30), (60, -452, -30), 137.4, .1), k=.3), k=.3), (-24, -335, -97), (24, R0 + 2, 50), WO, vox=1.3, tris=4500, tag="stock", uv=1.15, cuts=beds)
bp = s_and(s_ext([(-290, 32.4, 1), (-346, 30.0, 1), (-346, -95, 1), (-290, -95, 1)], -40, 40, r=.6), s_grow(s_ext([(R0, 45.8), (-130, 41.4, 80), (-350, 29.3, 1), (-350, -102, 1), (-280, -84, 30), (-200, -58, 90)], -34, 34, r=11.5, half=hw), .35), s_sub(s_cyl((-60, -452, -30), (60, -452, -30), 137.8, .2), s_cyl((-60, -452, -30), (60, -452, -30), 133.6, .2), k=.2), k=.6)
mold(g, "body", bp, (-23, -339, -98), (23, -300, 36), "brass_old", vox=.95, tris=1500, tag="butt", uv=1.1)
for z, a in ((14, 19.5), (-72, -18.5)): g.add("body", bolt((0, -452 + 133.7 * math.cos(math.radians(a)), -30 + 133.7 * math.sin(math.radians(a))), (0, -math.cos(math.radians(a)), -math.sin(math.radians(a))), 6.4, .5, "slot", 16), "steel", tag="buttscrew", share="bscr")

# brass wire round the crack in the wrist
def girth(y, grow):
    zt, zb = float(np.interp(y, [-74, -48, -22], [41, 38, 38.4])), float(np.interp(y, [-112, -66, -30], [-29, -15, -12])); c, h, w = (zt + zb) / 2, (zt - zb) / 2 + grow, float(hw(np.array([[0, y, 0]]))[0]) + grow
    return [(w * math.copysign(abs(math.cos(t)) ** .62, math.cos(t)), y - 1.0 * math.sin(t / 2), c + h * math.copysign(abs(math.sin(t)) ** .62, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 23)[:-1]]
for k in range(7): g.add("body", sweep(girth(-53.0 - 2.25 * k, .45), 1.05, 5, closed=True), "brass_old", tag="wire", hard=80, uv=.8)

# leather cuff with six cartridges on the left, where the thumb finds them
main_ = s_ext([(-60, 39.4, 20), (-74, 41.0, 20), (-130, 41.4, 80), (-316, 31, 2), (-318, -92, 3), (-280, -84, 30), (-200, -58, 90), (-112, -29.0, 60), (-60, -14.0, 20)], -34, 34, r=11.5, half=hw)
Y0, Y1 = -190.0, -87.0; mold(g, "body", s_sub(s_and(s_grow(main_, 1.9), s_box((-60, Y0, -140), (60, Y1, 90), .8), k=.8), s_grow(main_, -.8)), (-25, Y0 - 1, -62), (25, Y1 + 1, 46), LE, vox=1.3, tris=2300, tag="cuff", uv=1.0)
CX = lambda y: -(float(hw(np.array([[0, y, 0]]))[0]) + 1.9); CZ = lambda y: 6.0 + (y + 100) * .10
def cartridge(part, at, share=""):
    P = lambda o: move(rot(o, -90, "X"), at)                             # base up
    g.add(part, P(lathe([(.5, 0), (.5, 2.1), (.15, 2.5), (0, 2.6), (0, 6.6), (.5, 7.4), (1.6, 7.4), (2.0, 6.3), (3.2, 6.3), (3.8, 6.7), (33, 6.4), (33.6, 6.1), (33.6, 0)], seg=17)), "brass", tag="case", share="case" + share, uv=1.2); g.add(part, P(lathe([(32.6, 0), (32.6, 5.9), (39, 5.8), (44, 4.9), (47.4, 3.5), (48, 2.9), (48, 0)], seg=16)), "lead", tag="slug", share="slug" + share, uv=1.2)
for k in range(6):
    y = -100 - 15.8 * k; c = (CX(y) - 7.4, y, CZ(y)); lo = tube((c[0], c[1], c[2] - 9.0), 8.6, 7.2, 17, "Z", 17); cut(lo, box2((CX(y) + .8, -300, -100), (30, 0, 100))); g.add("body", lo, LE, bevel=.35, tag="loop", uv=.95, share="loop"); cartridge("shell" if k == 0 else "body", (c[0], c[1], c[2] + 20.0))
for k in range(5): y = -107.9 - 15.8 * k; g.add("body", box((CX(y) - .7, y, CZ(y) - .5), (1.5, 1.6, 16)), LE, bevel=.3, tag="loop", uv=.9)
for k in range(5):
    y = -98 - 18.5 * k; zb = float(np.interp(y, [-280, -200, -112, -66], [-84, -58, -29, -15])) - 2.0; g.add("body", sweep([(-7, y, zb + 1.2), (-2.6, y - 3, zb - .5), (2.6, y - 7, zb - .5), (7, y - 10, zb + 1.2)], 1.3, 6), "rawhide", tag="lace", hard=70)

# ------------------------------------------------------------------ lever: bow round the trigger, long loop for three fingers, wrapped in rawhide
g.add("body", prism(fillet([(36, 11.0, 1), (134, 11.0, 1), (134, 14.2), (36, 14.2)]), -8.0, 8.0), BR, bevel=.6, tag="under", uv=1.0)
SEC = [(-2.3, -4.6), (2.3, -4.6), (2.7, -3.4), (2.7, 3.4), (2.3, 4.6), (-2.3, 4.6), (-2.7, 3.4), (-2.7, -3.4)]
bow = spline([(0, 121, 9.4), (0, 104, 8.4), (0, 97, 1), (0, 91, -10.5), (0, 78, -17.4), (0, 62, -18.4), (0, 50, -17.6), (0, 43.4, -24.0), (0, 34, -39.4), (0, 19.4, -60), (0, 3, -76), (0, -14, -83), (0, -28.6, -78.6), (0, -34.8, -66.6), (0, -29.6, -55.6), (0, -17, -43), (0, -3, -26.6), (0, 11, -10.4), (0, 22.6, 1.4), (0, 32, 6.4), (0, 40.6, 2.4), (0, 45.4, -7), (0, 47.6, -16)], 4.2)
g.add("lever", drag(bow, SEC, up=(1, 0, 0)), BR, tag="lever", uv=1.25, hard=50); g.add("lever", prism(fillet([(100, 5.6, 2), (126, 7.2, 3), (126, 24, 4), (110, 24, 3), (106, 12, 3)]), -4.0, 4.0), "steel", bevel=.7, tag="leverhead", uv=1.0)
P_ = np.array(bow); d_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); at = lambda s: np.array([np.interp(s, d_, P_[:, j]) for j in range(3)]); i0 = int(np.argmin(abs(P_[:, 1] - 38) + abs(P_[:, 2] + 33) * 1.0)); s0 = d_[i0]
for k in range(19):
    s = s0 + 4.3 * k; seg_ = [at(s + u + (.5 * v)) for u, v in ((0, 0), (2.1, 0), (4.2, 0))]
    g.add("lever", drag(seg_, [(-4.0, -5.0), (-3.0, -6.0), (3.0, -6.0), (4.0, -5.0), (4.0, 5.0), (3.0, 6.0), (-3.0, 6.0), (-4.0, 5.0)], up=(1, 0, 0)), "rawhide", bevel=.55, tag="wrap", uv=.95)

# ------------------------------------------------------------------ marks
OIL = (.030, .0165, .0075)
g.emboss("till_l", (-18.0, 91.25, 42.05), "L", 101.5, 41.1, .55, OIL, only="plate"); g.emboss("till_r", (18.0, 91.25, 42.05), "R", 101.5, 41.1, .55, OIL, only="plate")
g.text("DEPOSIT 8", (17.2, 81.5, 34.6), "R", 3.3, .2, "black", only="gate", reach=2); g.text("ONE AT A TIME", (17.2, 81.5, 30.4), "R", 1.8, .14, "black", only="gate", reach=2)
n = (-.7071, 0, .7071); u8 = AF(260); g.text("VALUE CENTER   AISLE 0   CAL .45 LONG OVERDUE", (-u8 * .7071, 262, BZ + u8 * .7071), (n, (0, -1, 0)), 3.1, .18, only="octagon", reach=3); n = (.7071, 0, .7071); g.text("SER. NO. 000004", (u8 * .7071, 250, BZ + u8 * .7071), (n, (0, 1, 0)), 3.1, .18, only="octagon", reach=3)
for k, s in enumerate(("5", "10", "15", "20")): g.text(s, (0, 192.8 + 7.4 * k, 73.8), "T", 1.5, .1, "black", only="ladder", reach=2) if k in (0, 3) else None
g.label("old_tag", (-20.6, -249, -22), "L", 46, 32, rot=-6, reach=9, wear=.62, only="stock"); g.stipple([(16, -4), (4, -20), (-20, -47), (-36, -34), (-25, -12), (-14, 4), (-2, 16), (8, 10)], "R", "diamond", 1.75, .28, only="stock", border=1.4); g.stipple([(16, -4), (4, -20), (-20, -47), (-36, -34), (-25, -12), (-14, 4), (-2, 16), (8, 10)], "L", "diamond", 1.75, .28, only="stock", border=1.4)
for s, sd in ((-1, "L"), (1, "R")): g.groove([(-24, 27.6), (-41, 21.0), (-52, 23.4), (-70, 14.8), (-74.6, 15.6)], sd, .55, .9, reach=20, only="stock", at=(s * 17, 0, 0))              # the crack
g.stipple([(-4.6, 11.6), (4.6, 11.6), (4.6, 24), (-4.6, 24)], "T", "lines", 1.5, .2, only="hammer", border=.4); g.text("VC", (0, -321, -30), "K", 9, .3, only="butt", reach=8)
for y in (Y1 - 4.8, Y0 + 4.8): g.marks.append(dict(kind="stitch", y=y, only="cuff"))
g.wear((0, 0, 20), 58, .8, "rub"); g.wear((0, 236, 30), 84, .8, "rub"); g.wear((0, 26, 70), 26, .85, "rub"); g.wear((-18, 90, 42), 64, .95, "rub"); g.wear((18, 92, 42), 60, .9, "rub"); g.wear((0, 104, 68), 60, .5, "rub"); g.wear((0, -150, 42), 80, .5, "rub"); g.wear((0, 580, 60), 50, .5, "rub"); g.wear((0, 10, -60), 60, .7, "rub"); g.wear((0, -310, -30), 70, .5, "rub")
g.wear((0, 600, BZ), 46, .9, "soot"); g.wear((0, 104, 66), 30, .5, "soot"); g.wear((0, 0, 0), 60, .55, "smudge"); g.wear((0, 240, 24), 70, .5, "smudge"); g.wear((-20, -210, 0), 60, .4, "dirt"); g.wear((0, -310, -60), 50, .6, "dirt"); g.wear((0, 260, 70), 90, .35, "dirt")
g.marks.append(dict(kind="slide", at=(0, 92, BZ + 8), r=(12, 38), amount=.6, only=["bolt"])); g.marks.append(dict(kind="rust", at=(0, 470, 60), r=70, amount=.35)); g.marks.append(dict(kind="rust", at=(0, 160, 30), r=26, amount=.30))

g.socket("muzzle", (0, MY, BZ)); g.socket("eject", (0, 100, 68), fwd=(.35, -.3, 1)); g.socket("sight", (0, 160, 68)); g.socket("iron_eye", (0, -160, SIGHT)); g.socket("under", (0, 236, 17.4), up=(0, 0, -1)); g.socket("laser", (0, 396, 9.4), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 236, 18)); g.socket("mag", (16.6, 80, 33.6), fwd=(0, 1, 0)); g.socket("stock", (0, -318, -28))
g.extra.update(mid=(0, 130, 40), hold=dict(pos=(.095, .235, -.146), yaw=2.2, pitch=2.2, roll=-1.5))
done(g, ((0, -160, SIGHT), (-95, -235, 150)))
