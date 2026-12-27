"""Spin Cycle - minigun, built in the Auto Center around the motor of a washing machine. From the back: a pistol grip wrapped in a towel, side plates cut out of the enamelled casing, the ring motor with
its eighteen copper coils, the program dial (it stands on SPIN), the perforated drum as a housing, the chrome door ring with its rubber seal, and out of the door come six barrels that carry the pulley of the drum as a flywheel.
The rounds come out of a tub of detergent (300 LOADS) through the drain hose. The handle of an old iron on two giant hose clamps carries it, the concrete weight under the door keeps it down. 300 rounds."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_common import *
from e_common import _ob

BZ = 100.0; C = (0, 0, BZ)                                               # the barrels turn round this line
g = Gun("wpn_minigun", lods=((1.0, 4.0), (.40, 14.0), (.12, 1e9)))
g.part("barrels", (0, 300, BZ)); g.part("box", (0, 149, 14)); g.part("belt", (44, 148, 184)); g.part("trigger", (0, 43, 33))
SD, ST, SB, AL, ZP, WH, CH, CS = "steel_dark", "steel", "steel_bright", "alu_raw", "zinc_plate", "enamel_white", "chrome", "clampsteel"


def P(r, a, y=0.0): return (r * math.cos(math.radians(a)), y, BZ + r * math.sin(math.radians(a)))      # a = 0 right, 90 up, 180 left, seen from behind
def D(a): return (math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
def turn(ob, a): return rot(ob, -a, "Y", C)                              # modelled at the right side or on top, turned to its place
def sector(r0, r1, a0, a1, r=4, n=14): k = [(*P(r1, a)[::2], r if a in (a0, a1) else 0) for a in np.linspace(a0, a1, n)] + [(*P(r0, a)[::2], r if a in (a0, a1) else 0) for a in np.linspace(a1, a0, n)]; return fillet(k)


# ------------------------------------------------------------------ rear plate: ring, three spokes, bearing
pl = tube((0, 67, BZ), 93, 81.5, 7, "Y", 52); join(pl, cyl((0, 67, BZ), 26, 7, "Y", 30), *[turn(box((54, 70.5, BZ), (64, 7, 14)), a) for a in (30, 150, 270)])
g.add("body", pl, SD, bevel=.9, tag="plate", uv=1.05)
g.add("body", lathe([(0, 0), (0, 13), (1.5, 16), (8, 17.5), (9, 20.5), (15, 21.5), (15, 0)], (0, 53, BZ), seg=36), ZP, tag="bearing", uv=1.1); g.add("body", bolt((0, 53.4, BZ), (0, -1, 0), 15, 5, "hex", 20), SB, tag="bearing", uv=1.2)
for a in (0, 60, 120, 180, 240, 300): g.add("body", bolt(P(87.2, a, 67), (0, -1, 0), 8.2, 3.6, "hex", 10), SB, share="pb", tag="bolt")

# ------------------------------------------------------------------ ring motor: galvanized band with cooling slots, laminated iron, eighteen coils; the fan inside belongs to the barrels
bn = tube((0, 74, BZ), 92.4, 87.4, 38, "Y", 52); cut(bn, *[turn(prism(stadium(-11, 92, 11, 92, 4.6, 4), BZ + 80, BZ + 100, "Z"), 30 * k) for k in range(11)]); g.add("body", bn, ZP, bevel=.5, tag="band", uv=1.0)
g.add("body", tube((0, 82, BZ), 87.6, 80.5, 22, "Y", 44), SD, tag="iron", uv=.4)
RR = lambda w, h, c: [(-w / 2 + c, 93 - h / 2), (w / 2 - c, 93 - h / 2), (w / 2 - c * .3, 93 - h / 2 + c * .3), (w / 2, 93 - h / 2 + c), (w / 2, 93 + h / 2 - c), (w / 2 - c, 93 + h / 2), (-w / 2 + c, 93 + h / 2), (-w / 2, 93 + h / 2 - c), (-w / 2, 93 - h / 2 + c), (-w / 2 + c * .3, 93 - h / 2 + c * .3)]
for k in [(5 + i) % 18 for i in range(18)]:                               # the first three are baked for all: begin at the open left side, not behind the panel
    a = 20 * k; c = prism(RR(16.0, 33, 5.6), BZ + 61, BZ + 80.8, "Z", taper=(1.30, 1.0, 0, 93)); g.add("body", turn(c, a), "winding", bevel=.8, tag="coil", share=f"coil{k % 3}", uv=.95, limit=70, hard=70, wrap=(*P(70, 90 + a, 93), *D(90 + a)))
    g.add("body", turn(prism(RR(18.6, 36, 4.6), BZ + 59.2, BZ + 61.2, "Z"), a), "nylon", tag="bobbin", share="bobbin", uv=.6); g.add("body", turn(box((0, 93, BZ + 58), (14.4, 27, 3.2)), a), SB, tag="tooth", share="tooth", uv=.45)
g.add("body", lathe([(0, 80), (0, 57), (3, 56), (3, 80)], (0, 109, BZ), seg=48, closed=True), SD, tag="iron", uv=.3)
fan = [tube((0, 80, BZ), 54.6, 50.6, 26, "Y", 44), lathe([(76, 0), (76, 15), (78, 18), (104, 18), (104, 0)], C, seg=24)]
for f in fan: g.add("barrels", f, AL, tag="fan", uv=.55)
for k in range(7):
    b = box((34, 93, BZ), (36, 25, 2.6)); rot(b, 34, "X", (34, 93, BZ)); g.add("barrels", turn(b, 360 * k / 7), AL, bevel=.5, tag="fan", share="blade", uv=.6)

# ------------------------------------------------------------------ drum of the washing machine: rolled edges, beads, feed mouth and chute cut through it
dr = [(112, 68), (112, 77), (115, 78.2), (118, 77), (119.5, 74), (135.5, 74), (137.5, 75.8), (139.5, 74), (234.5, 74), (236.5, 75.8), (238.5, 74), (255, 74), (256.5, 77), (259.5, 78.2), (262, 77), (262, 68), (259, 71.6), (115, 71.6)]
GA, EA = 64.0, -28.0                                                     # where the belt goes in, where the brass comes out
sh = lathe(dr, C, seg=60, closed=True); cut(sh, turn(prism(rrect(0, 148, 26, 66, 3), BZ + 60, BZ + 90, "Z"), GA - 90), turn(prism(rrect(0, 150, 24, 60, 5), BZ + 60, BZ + 90, "Z"), EA - 90)); g.add("body", sh, "drum", tag="drum", uv=1.05)
g.add("body", lathe([(116, 0), (116, 58), (258, 58), (258, 0)], C, seg=32), SD, tag="inside", uv=.2)
for a, y0, y1 in ((200, 143, 231),): g.add("body", turn(prism(stadium(0, y0 + 4, 0, y1 - 4, 5.4, 6), BZ + 73.2, BZ + 75.4, "Z"), a - 90), "drum", bevel=.7, tag="seam", uv=1.1)
for y in np.linspace(150, 224, 6): g.add("body", place(lathe([(-.4, 0), (-.4, 2.6), (.9, 2.2), (1.7, 1.1), (1.7, 0)], axis="Z", seg=10), P(75.3, 200, y), D(200)), SB, tag="seam", share="rv")

# ------------------------------------------------------------------ door: chrome ring, hinge, latch, grey rubber seal round the barrels
g.add("body", lathe([(262, 68), (262, 88), (264, 93), (268, 95.6), (274, 95.4), (281, 91.5), (287, 84), (290.5, 75), (290, 69.5), (287, 66.5), (276, 65)], C, seg=64, closed=True), CH, tag="door", uv=1.0)
g.add("body", lathe([(266, 69), (284, 68), (288.6, 66.2), (289.6, 63.6), (287.4, 61.2), (281, 60.2), (278.4, 58.2), (279, 55.8), (285, 54.4), (287.4, 52.2), (286.6, 49.4), (283, 48.2), (272, 48.4), (266, 52)], C, seg=48, closed=True), "seal", tag="seal", uv=1.05)
lt = prism(fillet([(258, BZ - 25, 3), (278, BZ - 25, 7), (282, BZ - 12, 6), (282, BZ + 12, 6), (278, BZ + 25, 7), (258, BZ + 25, 3)]), -106, -91); cut(lt, prism(fillet([(262, BZ - 17, 4), (290, BZ - 17), (290, BZ + 17), (262, BZ + 17, 4)]), -99.6, -88)); g.add("body", lt, "plastic_white", bevel=1.6, seg=2, tag="latch", uv=1.1)
for z in (BZ - 20, BZ + 20):
    g.add("body", cyl((97, 270, z - 7), 5.6, 14, "Z", 18, .7), CH, tag="hinge", share="hinge", uv=1.0); g.add("body", prism(fillet([(240, z - 8, 3), (272, z - 8, 5), (272, z + 8, 5), (240, z + 8, 3)]), 76, 93.5), ZP, bevel=.8, tag="hinge", share="hingeleaf", uv=.9)
g.add("body", cyl((97, 270, BZ - 13), 3.2, 26, "Z", 12), SB, tag="hinge")

# ------------------------------------------------------------------ six barrels on a shaft, breech flange, the pulley of the drum as a flywheel, muzzle clamp
prof = [(262, 0), (262, 11.6), (322, 11.6), (327, 10.2), (640, 9.0), (724, 8.8), (726, 10.0), (744, 10.0), (747.5, 8.4), (747.5, 5.6), (744, 4.6), (722, 4.6), (722, 0)]
for k in range(6): g.add("barrels", turn(lathe(prof, (0, 0, BZ + 31), seg=20), 60 * k), "gunbarrel", tag="barrel", share="barrel", uv=.95)
g.add("barrels", lathe([(268, 0), (268, 46.6), (274, 46.6), (276, 45), (276, 0)], C, seg=48), SD, tag="flange", uv=.5); g.add("barrels", cyl((0, 262, BZ), 7, 470, "Y", 14), SD, tag="shaft", uv=.25)
pr = [(0, 63.4), (1.4, 65), (3.4, 65)] + [q for j in range(3) for q in ((5.4 + 5.0 * j, 62.0), (7.6 + 5.0 * j, 65))] + [(20.0, 65), (21.4, 63.4), (21.4, 58), (0, 58)]
g.add("barrels", lathe([(480 + t, r) for t, r in pr], C, seg=48, closed=True), "castalu", tag="pulley", uv=1.0)
sp = cyl((0, 482, BZ), 44.5, 17, "Y", 42); join(sp, *[turn(prism(fillet([(36, BZ - 11, 5), (61, BZ - 6.4), (61, BZ + 6.4), (36, BZ + 11, 5)]), 484, 498, "Y"), 120 * k + 30) for k in range(3)]); g.add("barrels", sp, "castalu", bevel=1.2, tag="pulley", uv=1.0)
g.add("barrels", bolt((0, 482.4, BZ), (0, -1, 0), 17, 7, "hex", 24), SB, tag="pulley"); [g.add("barrels", bolt(P(51, 120 * k + 30, 484.4), (0, -1, 0), 6.6, 2.6, "hex", 10), SB, share="pub", tag="pulley") for k in range(3)]
mc = cyl((0, 694, BZ), 45.5, 12, "Y", 48); cut(mc, *[cyl((*P(49, 60 * k + 60)[:1], 680, P(49, 60 * k + 60)[2]), 9.5, 40, "Y", 16) for k in range(6)]); g.add("barrels", mc, SD, bevel=.9, tag="clamp", uv=1.0); g.add("barrels", bolt((0, 706, BZ), (0, 1, 0), 15, 6, "hex", 20), SB, tag="clamp")

# ------------------------------------------------------------------ frame: two square tubes under the drum, cross straps for the tub, concrete weight below the door
for s in (-1, 1):
    x = s * 60.0; t = prism(rrect(x, 40, 15, 15, 2), 74, 262, "Y"); cut(t, prism(rrect(x, 40, 11.4, 11.4, 1), 70, 80, "Y")); g.add("body", t, SD, bevel=.5, tag="rail", uv=.6)
    for y in (100, 197): g.add("body", bolt((s * 67.5, y, 40), (s, 0, 0), 9, 4, "hex", 14), SB, share="rb", tag="bolt")
for y in (100, 197): g.add("body", prism(fillet([(-67, 32.6, 1), (-67, 24, 3), (-52, 17.4, 5), (52, 17.4, 5), (67, 24, 3), (67, 32.6, 1), (59, 32.6), (50, 22.4, 4), (-50, 22.4, 4), (-59, 32.6)]), y - 9, y + 9, "Y"), ZP, bevel=.5, tag="strap", uv=.5)
cw = prism(sector(78.4, 108, 197, 343, 7, 30), 215, 260, "Y"); cut(cw, *[box((s * 60, 230, 40), (15.6, 80, 15.6)) for s in (-1, 1)], *[place(cyl((0, 0, -9), 8, 20, "Z", 18), P(108, a, 238), D(a)) for a in (228, 312)]); g.add("body", cw, "concrete", bevel=2.0, seg=2, tag="weight", uv=.72, limit=60)
for a in (228, 312): g.add("body", bolt(P(100, a, 238), D(a), 12, 6.5, "hex", 6), ZP, share="wb", tag="bolt")

# ------------------------------------------------------------------ side plates of the grip, cut out of the enamelled casing
OUT = [(80, 86, 9), (60, 86, 10), (30, 60, 26), (-42, 57, 11), (-54, 46, 8), (-47, 33, 8), (-16, 30.5, 8), (24, 30.5, 6), (42, 36, 8), (66, 17, 8), (80, 17, 6)]
for s in (-1, 1):
    q = prism(fillet(OUT), *sorted((s * 7.8, s * 11.4))); cut(q, prism(rrect(52, 58, 15, 17, 6), -30, 30), prism(stadium(-30, 45.5, 6, 45.5, 3.6), -30, 30)); g.add("body", q, WH, bevel=.6, tag="casing", uv=.95)
    for y, z in ((70, 76), (70, 28), (24, 44)): g.add("body", bolt((s * 11.4, y, z), (s, 0, 0), 9, 4, "hex", 14), SB, share="cb", tag="bolt")
g.add("body", prism(fillet([(62, 82), (56, 82, 8), (28, 56, 20), (-40, 53, 8), (-49, 45, 6), (-43, 36, 6), (62, 34)]), -7.8, 7.8), SD, tag="core", uv=.5)
gr = s_grip((0, 13, 38), (0, -23, -63), [(0, 24, 25, 14.4), (.14, 22, 24.6, 14.6), (.5, 23.6, 25.2, 15.8), (.86, 23.8, 25.8, 15.8), (1, 24.8, 27, 16.4)], 2.4, 5.0, soft=9); GAX = np.array((0, -36, -101.0)); GAX /= np.linalg.norm(GAX)
def towel(p):                                                           # a strip of towel, wound round the grip in seven turns, each lying half on the one before
    d = p - np.array((0, 13, 38)); t = d @ GAX; u = np.arctan2(p[:, 0], d[:, 1] - t * GAX[1]) / (2 * math.pi); w = (t / 15.5 + u) % 1; return gr(p) - 1.7 * np.where(w < .88, (w / .88) ** .8, (1 - w) / .12) - .35 * np.sin(p[:, 0] * .9 + t * .55) * np.sin(t * .8 - p[:, 0] * .4)
mold(g, "body", s_sub(towel, s_box((-30, -80, 33), (30, 80, 90), .5), k=1.0), (-22, -58, -72), (22, 44, 36), "terry", vox=1.0, tris=1700, tag="grip", uv=.95)
for t in (12, 94):
    k = superloop(tuple(np.array((0, 13, 38)) + GAX * t), (0, .942, -.336), (1, 0, 0), 25.4, 17.4 + (.6 if t > 50 else 0), 2.4, 30, ru2=27.6); g.add("body", drag(k, [(-2.6, -.8), (2.6, -.8), (2.6, .8), (-2.6, .8)], True, up=(0, .336, .942)), "plastic_orange", tag="tie", uv=1.0)
    g.add("body", place(box((0, 0, 1.5), (6.4, 5.4, 4.6)), (17.6, *(np.array((13, 38)) + GAX[1:] * t)), (1, 0, 0), (0, .336, .942)), "plastic_orange", bevel=.8, tag="tie", share="tiehead")
gd = prism(fillet([(18, 32), (22, 6, 8), (34, -5, 8), (60, -5, 10), (74, 7, 9), (76, 20, 4), (76, 32), (70.6, 32), (70, 14, 6), (58, -.6, 7), (36, -.6, 6), (27, 9, 6), (23.6, 32)]), -6.4, 6.4); g.add("body", gd, SD, bevel=1.1, tag="guard", uv=.75)
tr = prism(fillet([(36, 37), (47, 37), (49, 27, 5), (45, 16, 9), (48.6, 3, 2.4), (44, 1.0, 2), (38, 12, 8), (37, 27, 6)]), -5.6, 5.6); g.add("trigger", tr, "paint_orange", bevel=1.3, seg=2, tag="trigger", uv=1.1)

# ------------------------------------------------------------------ tub of detergent, 300 loads, with a neck for the hose
TX, T0, T1, TZ = 58.0, 86.0, 212.0, -118.0
def tub(p):
    k = np.clip((14 - p[:, 2]) / 130, 0, 1); q = p.copy(); f = 1 + .055 * k; q[:, 0] = p[:, 0] * f; q[:, 1] = 149 + (p[:, 1] - 149) * f; return s_box((-TX, T0, TZ), (TX, T1, 4), 13)(q)
panel = s_add(*[s_box((s * TX - 3.0, T0 + 15, TZ + 20), (s * TX + 3.0, T1 - 15, -20), 1.2) for s in (-1, 1)], s_box((-TX + 15, T0 - 3, TZ + 20), (TX - 15, T0 + 3, -20), 1.2))
mold(g, "box", s_sub(tub, s_grow(panel, -1.6), k=2.0), (-60, 84, -120), (60, 214, 5), "tub", vox=1.6, tris=1300, tag="tub", uv=.78)
ld = s_sub(s_add(s_box((-TX - 3, T0 - 3, -6), (TX + 3, T1 + 3, 12), 8), s_box((-TX + 12, T0 + 12, 8), (TX - 12, T1 - 12, 14), 3), k=2), s_box((-TX - 1.2, T0 - 1.2, -20), (TX + 1.2, T1 + 1.2, -.5), 7), k=.8); mold(g, "box", ld, (-63, 82, -8), (63, 216, 15), "plastic_orange", vox=1.5, tris=1000, tag="lid", uv=.70)
g.add("box", prism(rrect(148, -26, 80, 38, 9), 52, 63), SD, bevel=1.0, tag="neck", uv=.5); g.add("box", prism(rrect(148, -26, 70, 30, 8), 60, 74), SB, bevel=.6, tag="neck", uv=.5)
bw = sweep(spline([(-60, 149, -8), (-65, 148, -16), (-66, 130, -44), (-66, 104, -60), (-66, 92, -61.5)], 5), 1.9, 8); g.add("box", bw, SB, tag="bail", uv=.55); g.add("box", sweep(spline([(-66, 92, -61.5), (-60, 82.5, -62), (0, 79.5, -62), (60, 82.5, -62), (66, 92, -61.5)], 7), 1.9, 8), SB, tag="bail", uv=.55); g.add("box", sweep(spline([(60, 149, -8), (65, 148, -16), (66, 128, -44), (66, 104, -60), (66, 92, -61.5)][::1], 5), 1.9, 8), SB, tag="bail", uv=.55)
g.add("box", cyl((-23, 79.4, -62), 5.4, 46, "X", 16, 1.0), "plastic_white", tag="bail", uv=1.0)
for s in (-1, 1): g.add("box", cyl((s * 61 - 3, 149, -8), 6, 6, "X", 16, .8), "plastic_white", tag="bail", share="bailpin")

# ------------------------------------------------------------------ drain hose as a feed chute: flattened, corrugated, rubber cuffs with clamps
HP = spline([(70, 0, -26), (88, 0, -23), (112, 0, -4), (128, 0, 34), (134, 0, 84), (129, 0, 134), (112, 0, 176), (85, 0, 200), (60, 0, 199), (43, 0, 184), (35, 0, 170)], .6); HS = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(HP, axis=0), axis=1))]); HL = HS[-1]
def hose(s): p = np.array([np.interp(s, HS, HP[:, k]) for k in range(3)]); q = np.array([np.interp(s + .5, HS, HP[:, k]) - np.interp(s - .5, HS, HP[:, k]) for k in range(3)]); return p, q / np.linalg.norm(q)
def oval(s, a, b, n=26, p=3.4): c, t = hose(s); u = np.cross(t, (0, 1, 0)); return superloop((c[0], 148 + c[1], c[2]), (0, 1, 0), tuple(u), a, b, p, n)
H0, H1, PITCH = 26.0, HL - 58.0, 8.2; N = int((H1 - H0) // PITCH)
g.add("body", loft([oval(s, 34.0, 14.6, 20) for s in np.linspace(H0 - 6, H1 + 6, 18)]), "hose", tag="hosein", uv=.25)
for k in sorted(range(N), key=lambda k: abs(k - N // 2)):                # from the middle outwards: the first two are baked for all, and at the ends the cuffs shade them
    s = H0 + PITCH * (k + .5); L3 = [oval(s + d, 35.0 + e, 15.6 + e, 22) for d, e in ((-4.7, -.9), (-1.3, 3.0), (1.3, 3.0), (4.7, -.9))]; n = len(L3[0]); r = _ob([q for l in L3 for q in l], [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(3) for j in range(n)]); r["wrap"] = [float(v) for v in (*hose(s)[0] + np.array((0, 148, 0)), *hose(s)[1])]; g.add("body", r, "hose", hard=80, tag="hose", share=f"rib{k % 2}", uv=.95, limit=70)
def cuff(s0, s1, tag):
    g.add("body", loft([oval(s, 39.6 + e, 20.2 + e, 30) for s, e in ((s0, -1.6), (s0 + 1.6, 0), (s1 - 1.6, 0), (s1, -1.6))], wrap=(*hose((s0 + s1) / 2)[0] + np.array((0, 148, 0)), *hose((s0 + s1) / 2)[1])), "rubber", hard=60, tag=tag, uv=1.0 if s0 > 60 else .6)
    m = (s0 + s1) / 2; c, t = hose(m); g.add("body", drag(oval(m, 40.4, 21.0, 30), [(-4.6, -.6), (4.6, -.6), (4.6, .6), (-4.6, .6)], True, up=tuple(t)), CS, tag="hclamp", uv=1.2 if s0 > 60 else .7)
    u = np.cross(t, (0, 1, 0)); u = u if (u[0] + .4 * u[2]) > 0 else -u; at = c + np.array((0, 148 - 14, 0)) + u * 21.4; g.add("body", place(box((0, 0, 3.4), (11, 19, 8)), tuple(at), tuple(u), (0, 1, 0)), CS, bevel=.9, tag="hworm", share="worm", uv=1.1); g.add("body", place(rot(bolt((0, 0, 0), (0, 0, 1), 8, 4.5, "slot"), 90, "X"), tuple(at + np.array((0, -9.5, 0)) + u * 4), tuple(u), (0, 1, 0)), ZP, tag="hworm", share="wormscrew")
cuff(H1 - 4, H1 + 16, "cuff"); cuff(2, 30, "cuff")

# feed mouth on the drum, four rounds of the belt between hose and drum
fm = prism(fillet([(-19, 71, 1), (19, 71, 1), (19, 82, 3), (15, 90, 2), (-15, 90, 2), (-19, 82, 3)]), 107, 189, "Y"); cut(fm, box((0, 148, 85), (22, 64, 40))); move(fm, (0, 0, BZ)); g.add("body", turn(fm, GA - 90), SD, bevel=.9, seg=2, tag="mouth", uv=1.1)
for y in (112, 184): [g.add("body", turn(bolt((x, y, BZ + 85), (0, 0, 1), 6, 3, "hex", 12), GA - 90), SB, share="mb", tag="bolt") for x in (-16.6, 16.6)]
def cartridge(at, t, tip):
    a = place(lathe([(0, 0), (0, 4.8), (1.5, 4.9), (2.0, 4.2), (2.9, 4.2), (3.7, 5.5), (32, 5.25), (36.5, 3.75), (42.5, 3.7), (42.5, 0)], (0, -28.5, 0), seg=14), at, t); b = place(lathe([(41, 0), (41, 3.1), (46, 3.05), (51, 2.2), (55, 1.0), (56.6, .35), (56.8, 0)], (0, -28.5, 0), seg=12), at, t)
    g.add("belt", a, "brass", tag="case", share="case", uv=1.0); g.add("belt", b, tip, tag="tip", share="tip_" + tip, uv=.9)
BP = [H1 + 8 + 12.6 * k for k in range(5)]
for k, s in sorted(enumerate(BP), key=lambda e: (3, 1, 0, 2, 4)[e[0]]):  # number two lies free, it is baked for all
    c, t = hose(s); cartridge((c[0], 148, c[2]), tuple(np.cross(t, (0, 1, 0))), "paint_orange" if k == 2 else "copper")
    if k + 1 < len(BP):
        for y in (-14.5, 1.5): o = place(prism(stadium(-6.3, 0, 6.3, 0, 6.2, 6), -3.2, 3.2, "Y"), (0, 0, 0)); cut(o, prism(stadium(-6.3, 0, 6.3, 0, 5.5, 6), -9, 9, "Y")); c2, _ = hose(s + 6.3); w = hose(s + 6.3)[1]; m = Matrix((Vector(w), Vector((0, 1, 0)), Vector(w).cross(Vector((0, 1, 0))))).transposed().to_4x4(); m.translation = Vector((c2[0], 148 + y, c2[2])); g.add("belt", xform(o, m), SD, tag="link", share="link", uv=.8)

# chute for the empty brass
ch = prism(fillet([(-15, 70, 1), (15, 70, 1), (17, 96, 2), (-17, 96, 2)]), 116, 184, "Y"); cut(ch, box((0, 150, 90), (24, 60, 60))); cut(ch, prism([(-30, 86), (-30, 110), (30, 110), (30, 98)], 100, 200, "Y")); move(ch, (0, 0, BZ)); g.add("body", turn(ch, EA - 90), ZP, bevel=.6, tag="chute", uv=.9)

# ------------------------------------------------------------------ two giant hose clamps carry the handle of an old iron
for y in (126.5, 247.5):
    g.add("body", lathe([(-6.5, 73.6), (-6.5, 77.2), (-5.8, 78), (5.8, 78), (6.5, 77.2), (6.5, 73.6)], (0, y, BZ), seg=56), CS, tag="gclamp", uv=1.0, wrap=(0, y, BZ, 0, 1, 0))
    b = prism(fillet([(-15, 77, 1), (15, 77, 1), (13, 88.5, 5), (-13, 88.5, 5)]), y - 8, y + 8, "Y"); move(b, (0, 0, BZ)); g.add("body", turn(b, 40), CS, bevel=.8, seg=2, tag="gworm", share="gworm", uv=1.2); g.add("body", turn(place(bolt((0, 0, 0), (0, 0, 1), 12, 7, "slot", 18), (-14.6, y, BZ + 83), (-1, 0, 0)), 40), ZP, tag="gworm", share="gwscrew", uv=1.1)
    ft = prism(fillet([(-17, 76.6, 2), (17, 76.6, 2), (13, 88, 4), (-13, 88, 4)]), y - 7, y + 7, "Y"); move(ft, (0, 0, BZ)); g.add("body", ft, SD, bevel=.8, seg=2, tag="foot", uv=1.0)
XH = -4.0
arch = s_ext([(108, 180), (103, 205, 26), (106, 236, 20), (132, 249, 26), (190, 251, 90), (236, 248, 24), (262, 234, 22), (270, 205, 26), (264, 180)], -30, 30, r=8.0, half=swell([100, 128, 190, 246, 272], [12.0, 13.4, 16.8, 13.4, 11.4], 26)); hole = s_ext([(134, 170), (133, 206, 9), (138, 218.5, 9), (160, 221.5, 30), (176, 219.8, 12), (192, 221.6, 12), (208, 219.8, 12), (226, 220.5, 20), (238, 212, 10), (240, 170)], -60, 60, r=.5)
mold(g, "body", s_move(s_sub(s_and(arch, s_box((-40, 90, 187), (40, 290, 300), .8), k=1.0), hole, k=9.0), (XH, 0, 0)), (XH - 20, 98, 184), (XH + 20, 274, 254), "bakelite", vox=1.2, tris=2000, tag="handle", uv=1.25)
g.add("body", place(lathe([(0, 0), (0, 6), (1.2, 6.6), (3.0, 5.8), (4.6, 3.2), (5.0, 0)], axis="Z", seg=18), (XH, 127.5, 247.2), (0, -.42, 1)), "lamp_red", tag="lampred", uv=1.6)
g.add("body", place(tube((0, 0, 0), 8.0, 6.2, 2.4, "Z", 20, .4), (XH, 127.6, 246.2), (0, -.42, 1)), CH, tag="lamp", uv=1.1)

# ------------------------------------------------------------------ control panel of the washing machine: dial on SPIN, two buttons, a lamp
PC, PN = np.array((-45.0, 49.0, 175.0)), np.array((-.12, -.80, .60)); PN /= np.linalg.norm(PN); PR = np.cross((0, 1, 0), PN) * 0 + np.array((1.0, 0, 0)); PR -= PN * (PR @ PN); PR /= np.linalg.norm(PR); PU = np.cross(PN, PR)
M4 = Matrix((Vector(PR), Vector(PU), Vector(PN))).transposed().to_4x4(); M4.translation = Vector(PC)                                      # x = right on the panel, y = up on it, z = out of it
def on_panel(ob): return xform(ob, M4)
def pp(x, y, z=0.0): return tuple(PC + PR * x + PU * y + PN * z)
pb = prism(rrect(0, 0, 80, 48, 7), -24, 0, "Z"); g.add("body", on_panel(pb), WH, bevel=2.2, seg=3, tag="panel", uv=1.25)
g.add("body", on_panel(prism(rrect(0, 0, 73, 41, 4), -.6, .5, "Z")), "panel_face", bevel=.25, tag="face", uv=1.7)
kn = lathe([(0, 0), (0, 13.6), (1.6, 14.2), (3.4, 13.0), (13.0, 11.4), (15.0, 9.8), (15.0, 0)], axis="Z", seg=36); cut(kn, *[place(cyl((0, 0, 2.6), 1.7, 20, "Z", 8), (13.6 * math.cos(2 * math.pi * k / 14), 13.6 * math.sin(2 * math.pi * k / 14), 0)) for k in range(14)]); DIAL = (-17.5, -1.5)
def on_dial(ob, a): return on_panel(move(rot(ob, a, "Z"), (*DIAL, .5)))
SPIN = -52.0                                                             # degrees from "up" to the right: where the word SPIN stands
g.add("body", on_dial(kn, SPIN), "plastic_black", bevel=.35, tag="dial", uv=1.5); g.add("body", on_dial(box((0, 7.0, 15.1), (2.0, 9, .9)), SPIN), "paint_orange", tag="dial", uv=1.6)
for k, (x, m) in enumerate(((18.4, "plastic_white"), (30.2, "plastic_white"))): g.add("body", on_panel(prism(rrect(x, -10.8, 9.4, 10, 2), .2, 3.4 - 1.3 * k, "Z")), m, bevel=.8, seg=2, tag="button", uv=1.5)
g.add("body", on_panel(move(lathe([(0, 0), (0, 3.6), (1.0, 3.6), (2.6, 2.4), (3.2, 0)], axis="Z", seg=16), (31.0, 15.8, .5))), "lamp_green", tag="lampgreen", uv=1.8)
for x in (-37.4, 37.4): g.add("body", on_panel(bolt((x, -2.0, -.3), (0, 0, 1), 5, 1.4, "slot", 14)), SB, share="psc", tag="panelscrew", uv=1.2)
for x in (-24, 22): g.add("body", prism(fillet([(56, 150, 2), (74, 150, 1), (74, 190, 1), (69, 190, 1), (69, 158, 3), (56, 157, 1)]), PC[0] + x - 7, PC[0] + x + 7), ZP, bevel=.6, tag="bracket", uv=.8)
# three wires from the panel to the coils, the braided cord of the iron
for k, m in enumerate(("wire_red", "wire_white", "wire_black")): g.add("body", wire([(PC[0] + 34, 60, 172 - 5 * k), (PC[0] + 45, 58, 171 - 5 * k), (10 + 5 * k, 60 + k, 176 - 6 * k), (20 + 9 * k, 66, 172 - 5 * k), (19 + 12 * k, 78, BZ + 68 - 4 * k)], 1.6, 6, 24), m, tag="wire", uv=1.0)
g.add("body", place(lathe([(0, 0), (0, 5.6), (3, 5.6), (4, 4.8), (7, 5.0), (8, 4.3), (11, 4.5), (12, 3.8), (18, 3.4), (18, 0)], axis="Z", seg=16), (XH, 105.5, 214), (0, -1, -.15)), "rubber", tag="cord", uv=1.0)
g.add("body", wire([(XH, 92, 212), (XH + 3, 78, 208), (12, 66, 200), (34, 62, 190), (52, 66, 176), (56, 78, 164)], 2.9, 8, 16), "ironcord", tag="cord", uv=1.3)

# ------------------------------------------------------------------ the sock that is always missing: caught in the door, it hangs out over the ring; the little flag sewn into the towel
SK = spline([(lambda q: (q[0], y, q[2]))(P(r, a)) for r, a, y in ((58, 110, 279), (66, 110, 290), (79, 110, 296.8), (92, 110, 295), (99.5, 110.5, 286), (100, 111, 275), (95, 111.5, 264), (86, 112, 256), (82.4, 112.6, 246), (80.6, 113.5, 236), (79.4, 115, 226), (79.0, 117, 216))], 5.5); SN = len(SK); sl = []
for j, c in enumerate(SK):
    c = np.array(c, float); t = np.array(SK[min(j + 1, SN - 1)], float) - np.array(SK[max(j - 1, 0)], float); t /= np.linalg.norm(t); n = np.array((c[0], 0, c[2] - BZ)); n = n / np.linalg.norm(n) if j > SN * .38 else np.array((0, 1.0, 0)) * (1 - j / (SN * .38)) + n / np.linalg.norm(n) * (j / (SN * .38)); n -= t * (n @ t); n /= np.linalg.norm(n); w = np.cross(t, n); e = SN - 1 - j; f = {0: .45, 1: .80, 2: .95}.get(e, 1.0); a = (11.0 + 1.0 * math.sin(j * .9) + 2.6 * (j / SN)) * f; b = (3.9 + .7 * math.sin(j * 1.7 + 1)) * (.7 + .3 * f)
    sl.append(superloop(tuple(c + n * (b - 3.4)), tuple(w), tuple(n), a, b, 2.3, 16))
g.add("body", loft(sl), "sock", hard=80, tag="sock", uv=1.0); g.extra["sock"] = ([list(map(float, q)) for q in SK], 13.0)
FL = np.array((0, 13, 38)) + GAX * 96.0; g.add("body", drag(spline([(-13.5, FL[1] + 6, FL[2] + 1), (-18.8, FL[1] + 5.5, FL[2] - 4), (-20.4, FL[1] + 4.0, FL[2] - 14), (-19.6, FL[1] + 2.5, FL[2] - 25)], 4), [(-6.4, -.25), (6.4, -.25), (6.4, .25), (-6.4, .25)], up=(-1, 0, 0)), "paper", tag="flag", uv=1.2)

# ------------------------------------------------------------------ stickers, print, marks of use
def tang(a): return (math.sin(math.radians(a)), 0, -math.cos(math.radians(a)))
HOT = 131.0; g.marks.append(dict(kind="holes", at=C, axis=(0, 1, 0), r=74.0, t=(142.5, 231.5), n=46, pitch=8.9, d=3.5, only="drum", skip=[(HOT - 24, HOT + 24, 173, 203)])); g.label("hot_water", P(74, HOT, 188), (D(HOT), tang(HOT)), 58, 26, reach=9, wear=.42, only="drum")
for y in (126.5, 247.5): g.marks.append(dict(kind="slots", at=(0, y, BZ), axis=(0, 1, 0), r=78.0, w=4.0, pitch=4.4, only="gclamp"))
g.label("panel_print", pp(0, 0), (tuple(PN), tuple(PR)), 73, 41, reach=2, wear=.08, only="face")
for s, sd in ((-1, "L"), (1, "R")): g.label("load_tub", (s * (TX - 1.0), 149, -57), sd, 88, 88, reach=6, wear=.34, only="tub")
g.label("not_during", (-106, 270, BZ), "L", 40, 12, rot=90, reach=2, wear=.4, only="latch"); g.label("type_plate", P(92.4, 60, 93), (D(60), tang(60)), 41, 16, reach=6, wear=.3, only="band"); g.label("laundry", (-20.0, FL[1] + 3.6, FL[2] - 13), "L", 12.6, 29, reach=5, wear=.15, only="flag")
g.text("22 LB", P(108, 206, 237), (D(206), (0, -1, 0)), 11.5, .9, reach=8, only="weight"); g.text("SPIN CYCLE", (-11.4, -10, 53.2), "L", 4.2, .0, (.030, .031, .034), "print", reach=2, only="casing"); g.text("VC FRONT LOADER", (11.4, -11, 53.4), "R", 3.4, .0, (.030, .031, .034), "print", reach=2, only="casing")
g.marks.append(dict(kind="heat", at=(0, 0, BZ + 31), axis=(0, 1, 0), t=(560, 752), only="barrel", amount=.75)); g.marks.append(dict(kind="lime", at=P(74, 100, 224), r=26, amount=.8, only="drum")); g.marks.append(dict(kind="rust", at=P(100, 197, 236), r=30, amount=.5, only="weight"))
g.wear((XH, 190, 236), 60, .9); g.wear((XH, 190, 220), 50, .8, "smudge"); g.wear((0, -6, -6), 62, .95); g.wear(pp(*DIAL, 14), 15, .8); g.wear(pp(18.4, -10.8, 3), 9, .9); g.wear((-60, 149, -40), 60, .4, "dirt"); g.wear((0, 747, BZ), 60, .8, "soot"); g.wear((-100, 270, BZ), 34, .6); g.wear((70, 149, 60), 40, .7, "soot"); g.wear((0, 149, -120), 90, .7, "dirt"); g.wear((0, 490, BZ), 66, .35); g.wear((0, 280, BZ + 90), 60, .4)
g.extra["emissive"] = dict(lampred=(.90, .030, .010), lampgreen=(.025, .72, .11))

# ------------------------------------------------------------------ sockets
TB = BZ + 31
g.socket("muzzle", (0, 748, TB)); g.socket("eject", P(98, EA, 150), fwd=(.92, -.10, -.38)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (XH, 188, 231)); g.socket("mag", (0, 149, 14)); g.socket("stock", (0, -50, 46)); g.socket("iron_eye", (-78, -300, 296)); g.socket("sight", (0, 190, BZ + 78)); g.socket("under", (0, 170, 40), up=(0, 0, -1)); g.socket("motor", (0, 93, BZ)); g.socket("hot", (0, 600, BZ))
g.extra["views"] = dict(player=dict(p=(-.16, -.30, .33), t=(-.02, .14, .165), fov=30), panel=dict(p=(-.16, -.30, .33), t=(-.045, .049, .175), fov=15), show=dict(p=(-.62, -.52, .42), t=(0, .20, .085), fov=40), front=dict(p=(-.40, .98, .28), t=(0, .32, .10), fov=36), motor=dict(p=(-.13, -.34, .16), t=(0, .07, .115), fov=34), box=dict(p=(-.50, .02, .02), t=(0, .13, .02), fov=34), feed=dict(p=(.42, -.10, .36), t=(.06, .15, .13), fov=34))
g.extra.update(hidden=[], mid=(0, 300, 90), eye=(-78, -300, 296), hold=dict(pos=(.16, .30, -.33), yaw=2.0, pitch=1.0, roll=-1.0))
done(g, cams=((-160, -300, 330), (-90, -260, 300), (-400, -200, 260)))
