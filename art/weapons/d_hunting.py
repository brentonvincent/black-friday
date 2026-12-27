"""Seasonal Item - hunting rifle. Theme: what is left over after the holidays. A bolt-action with a stock of pine, knots and all, a piece of plaid blanket laced round the comb, a string of fairy lights
wound round the barrel with its battery box on the side, a glass ornament for a bolt knob, and a jingle bell on the sling swivel. 5 rounds in a small magazine, no scope of its own."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

BZ, SIGHT, MY = 62.0, 92.0, 640.0                                       # bore, line of sight, muzzle
g = Gun("wpn_hunting")
g.part("bolt", (0, -6, BZ)); g.part("mag", (0, 106, 22)); g.part("trigger", (0, 58, 18))
BL, SD, SB, WO = "blued_worn", "steel_dark", "steel_bright", "pine"

# ------------------------------------------------------------------ action: round receiver, port on the right, low rail on top
ac = lathe([(0, 9.8), (0, 15.6), (1.4, 16.8), (206, 16.8), (208, 15.8), (208, 9.8)], (0, -42, BZ), seg=44, closed=True)
cut(ac, prism(fillet([(38, 57, 4), (118, 57, 4), (118, 90, 4), (38, 90, 4)]), 1.5, 40), box2((2, -60, 42), (40, 4, BZ + 6)), prism(stadium(-60, BZ, 10, BZ, 3.2), 4, 40)); g.add("body", ac, BL, bevel=.4, tag="action", uv=1.2)
g.rail("body", -22, 158, (0, 0, 74.2), (0, 0, 1), SD, numbers=0); g.rail("body", 130, 164, (15.9, 0, BZ), (1, 0, 0), SD, numbers=0)                                   # a short one on the right for the laser: below, the left hand and the lights are in the way
rg = lathe([(0, 10), (0, 18.0), (1, 18.8), (7, 18.8), (8, 18.0), (8, 10)], (0, 166, BZ), seg=36, closed=True); g.add("body", rg, BL, tag="ring", uv=1.0)
tg_ = prism(fillet([(-42, 57, 1), (-42, 70, 5), (-52, 66, 4), (-86, 50.6, 3), (-90, 46.0, 1), (-60, 46)]), -7.4, 7.4); g.add("body", tg_, "matted", bevel=1.2, seg=2, tag="tang", uv=1.1); g.add("body", bolt((0, -72, 57.0), (0, -.42, .91), 6.0, .6, "slot", 16), "steel", tag="tangscrew")
sf = prism(fillet([(-56, 65.6, 2), (-66, 61.0, 2), (-64.4, 66.4, 2), (-57, 69.6, 2)]), -4.2, 4.2); g.add("body", sf, "steel", bevel=.9, tag="safety", uv=1.2)

# ------------------------------------------------------------------ barrel, sights
br = lathe([(0, 0), (0, 15.4), (26, 14.6), (70, 11.4), (180, 10.0), (MY - 176, 8.6), (MY - 175, 8.0), (MY - 174, 6.4), (MY - 175.4, 5.2), (MY - 182, 5.0), (MY - 200, 5.0), (MY - 200, 0)], (0, 174, BZ), seg=36); g.add("body", br, BL, tag="barrel", uv=1.0)
bs = prism(sym([(0, BZ + 4), (10.6, BZ + 4, 2), (8.0, 79.5, 5), (6.6, 83.4, 1), (0, 83.4)]), 178, 214, "Y"); g.add("body", bs, BL, bevel=.7, tag="rearbase", uv=1.2)
N = lambda r, a0, a1, n: [(r * math.sin(a), SIGHT - .2 + r * math.cos(a)) for a in np.linspace(a0, a1, n)]
lf = [(-8.6, 82), (8.6, 82), (8.6, 90.4, 3), (6.2, 93.6, 1), (2.4, 93.6, .5), *N(2.3, math.pi * .56, math.pi * 1.44, 9), (-2.4, 93.6, .5), (-6.2, 93.6, 1), (-8.6, 90.4, 3)]; g.add("body", prism(fillet(lf), 186, 188.8, "Y"), SD, bevel=.3, tag="leaf", uv=1.6)
for x in (-5.4, 5.4): g.add("body", cyl((x, 185.86, 90.0), .85, .3, "Y", 12), "paint_white", tag="leafdot", uv=1.2)
for y in (196, 207): g.add("body", bolt((0, y, 83.3), (0, 0, 1), 4.8, .5, "slot", 14), "steel", tag="basescrew", share="bscr")
g.add("body", tube((0, 596, BZ), 11.0, 8.4, 30, "Y", 28, .7), BL, tag="frontband", uv=1.1); g.add("body", prism(fillet([(598, BZ + 9), (624, BZ + 9), (624, 80, 2), (612, 83.6, 6), (600, 74, 12)]), -3.6, 3.6), BL, bevel=.7, tag="ramp", uv=1.2); g.add("body", prism(fillet([(609, 80), (621, 80), (619.6, SIGHT - .3, 1.2), (614.6, SIGHT - .3, 1.2)]), -1.2, 1.2), SD, bevel=.25, tag="blade", uv=1.4)
g.add("body", lathe([(0, 0), (.2, 1.0), (.9, 1.75), (1.8, 2.05), (3.2, 1.9), (4.6, 1.4), (4.8, 0)], (0, 613.4, SIGHT - .2), seg=16), "glow", material="wpn_glow_red", tag="berry")
for s in (-1, 1): hd = tube((0, 606, SIGHT - 4.6), 9.0, 7.9, 18, "Y", 26); cut(hd, box((-s * 20, 615, SIGHT - 4.6), (40, 40, 60)), box((0, 615, 70), (40, 40, 24))); g.add("body", hd, BL, bevel=.25, tag="hood", uv=1.0, share=None)

# ------------------------------------------------------------------ pine stock in one piece, dark nose
hw = swell([-330, -240, -140, -80, -30, 20, 90, 170, 300, 430], [20.6, 20.0, 18.4, 17.4, 17.0, 20.6, 22.6, 22.0, 21.2, 16.8], 34)
PR = [(430, 52, 2), (150, 55, 3), (-34, 55, 6), (-58, 46.5, 24), (-92, 43.2, 24), (-150, 47.6, 40), (-250, 48.4, 40), (-330, 42.0, 1), (-330, -84, 1), (-280, -76, 30), (-200, -56, 90), (-112, -29.0, 60), (-66, -15.0, 20), (-30, -12, 20), (12, 9, 24), (44, 21, 14), (76, 14.5, 10), (142, 14.5, 14), (176, 20, 40), (330, 24, 60), (430, 31, 14)]
main = s_ext(PR, -34, 34, r=10.0, half=hw); ga, gb_ = (0, 24, 28), (0, -33.0, -40.4); gr = s_grip(ga, gb_, [(0, 17, 18, 15.8), (.2, 18.6, 19, 16.0), (.42, 19.0, 20, 16.4), (.62, 19.6, 21, 16.9), (.8, 20.0, 21.4, 16.6), (.92, 19.2, 20.6, 15.8), (1, 18, 19.2, 14.6)], 2.2, 5.0, soft=11)
wood = s_and(s_add(main, gr, k=10), s_box((-40, -318.5, -120), (40, 420, 90), .5), k=.5)
wood = s_sub(wood, s_add(s_cyl((0, -48, BZ), (0, 176, BZ), 17.4, .4), s_cyl((0, 170, BZ), (0, 440, BZ), 13.4, .4), k=.4), s_box((-11.6, 64, 0), (11.6, 148, 70), 1.6), s_box((-6, 40, 6), (6, 76, 60), 1.2), s_box((-7.7, -92, 45.4), (7.7, -30, 80), .4), s_box((6, -34, 41), (40, 7, 80), 5), k=.7)
mold(g, "body", wood, (-26, -320, -88), (26, 422, 58), WO, vox=1.5, tris=6400, tag="stock", uv=1.05)
nc = s_sub(s_and(s_grow(main, .15), s_box((-40, 419.6, 0), (40, 446, 90), .3), k=.3), s_cyl((0, 400, BZ), (0, 460, BZ), 12.6, .3), k=.6); nc_ = s_sub(s_and(s_ext([(410, 52, 2), (446, 50, 5), (444, 36, 9), (430, 31, 8), (410, 29.4, 2)], -34, 34, r=9.0, half=hw), s_box((-40, 419.6, 0), (40, 470, 90), .3), k=.3), s_cyl((0, 400, BZ), (0, 480, BZ), 12.6, .3), k=.6); mold(g, "body", nc_, (-20, 418.6, 26), (20, 449, 54), "ebony", vox=1.0, tris=800, tag="nose", uv=1.1)
bp = s_and(s_ext([(-300, 60, 1), (-335, 60, 2), (-337, -20, 80), (-335, -100, 2), (-300, -100, 1)], -40, 40, r=1.0), s_grow(main, .2), s_box((-40, -360, -120), (40, -318.6, 90), .4), k=.6); bp = s_and(s_ext([(-310, 43.6, 1), (-331, 41.4, 5), (-334.5, -20, 90), (-331, -84.6, 6), (-310, -82, 1)], -40, 40, r=2.4, half=hw), s_box((-40, -360, -120), (40, -318.7, 90), .3), k=.4); mold(g, "body", bp, (-23, -337, -88), (23, -317.6, 47), "rubber", vox=1.1, tris=1000, tag="pad", uv=.8)

gd_ = np.array(gb_, float) - np.array(ga, float); gd_ /= np.linalg.norm(gd_); gf_ = (0, float(-gd_[2]), float(gd_[1])); el = lambda k: [((14.9 + k) * math.copysign(abs(math.cos(a)) ** .9, math.cos(a)), -.6 + (18.9 + k) * math.copysign(abs(math.sin(a)) ** .9, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
g.add("body", place(prism(el(.25), -5.4, -4.0, "Z"), gb_, tuple(gd_), gf_), "case_white", tag="spacer", uv=1.0); g.add("body", place(prism(el(.2), -4.0, 2.4, "Z"), gb_, tuple(gd_), gf_), "ebony", bevel=1.8, seg=2, tag="gripcap", uv=1.2); g.add("body", place(bolt((0, 0, 2.4), (0, 0, 1), 6.4, .8, "slot", 16), gb_, tuple(gd_), gf_), "brass", tag="capscrew")

# bottom metal, guard, trigger, little magazine
bm_ = prism(fillet([(26, 17, 2), (60, 13.4, 2), (150, 13.4, 3), (160, 18.0, 3), (150, 20), (30, 20)]), -13.6, 13.6); cut(bm_, prism(rrect(0, 106, 22.4, 80.4, 3), 0, 40, "Z"), box((0, 58, 14), (8.6, 24, 30))); g.add("body", bm_, BL, bevel=.9, seg=2, tag="bottom", uv=1.0)
gd = prism(fillet([(24, 17), (27, 6, 8), (36, -8, 9), (56, -10.4, 9), (70, -6, 9), (76, 8, 8), (78, 15), (71, 15), (68.6, 4, 6), (61, -4.4, 7), (46, -4.8, 7), (35, 3, 8), (32, 17)]), -5.6, 5.6); g.add("body", gd, BL, bevel=1.3, seg=2, tag="guard")
tr = prism(fillet([(54, 24), (63, 24), (63.6, 14, 6), (60.8, 4, 9), (63.2, -4.6, 1.6), (60.2, -5.8, 1.4), (55.8, 1, 9), (54.4, 13, 8)]), -3.5, 3.5); g.add("trigger", tr, SB, bevel=1.0, seg=2, tag="trigger", uv=1.3)
mb = prism(rrect(0, 106, 21.4, 79, 2.4), 9.6, 50, "Z"); cut(mb, prism(rrect(0, 107, 15, 68, 1.5), 40, 60, "Z")); g.add("mag", mb, SD, bevel=.5, tag="mag"); fp = prism(fillet([(66, 12.4, 2), (66, 8.4, 2), (146, 8.4, 3), (147, 12.4, 2)]), -12.0, 12.0); g.add("mag", fp, BL, bevel=1.0, seg=2, tag="floor", uv=1.4); g.add("mag", prism(rrect(0, 70.6, 14, 6, 2), 6.6, 9.0, "Z"), "steel", bevel=.6, tag="latch")
g.add("mag", lathe([(0, 0), (0, 5.7), (1.2, 5.7), (1.8, 4.9), (3.0, 4.9), (3.8, 5.8), (38, 5.5), (44, 4.0), (50, 3.95), (50, 0)], (0, 73, 48.4), seg=16), "brass", tag="round", uv=.8); g.add("mag", lathe([(49, 0), (49, 3.7), (55, 3.5), (63, 1.9), (67.5, .5), (67.7, 0)], (0, 73, 48.4), seg=14), "copper", tag="round", uv=.8)
for y in (36, 154): g.add("body", bolt((0, y, 15.6 if y < 99 else 16.4), (0, 0, -1), 6.4, 1.2, "slot", 16), "steel", tag="bedscrew", share="bed")

# ------------------------------------------------------------------ bolt with the ornament
bb = lathe([(0, 0), (0, 8.9), (1.4, 9.4), (174, 9.4), (174, 0)], (0, -28, BZ), seg=36); cut(bb, *[rot(prism(stadium(6, BZ, 116, BZ, 1.5, 3), 8.2, 20), k, "Y", (0, 0, BZ)) for k in (-15, -60, -105)]); g.add("bolt", bb, SB, tag="bolt", uv=1.3)
g.add("bolt", lathe([(0, 0), (0, 3.0), (.8, 3.6), (4, 3.6), (4, 8.6), (6, 11.6), (22, 12.6), (24, 12.0), (24, 0)], (0, -51.4, BZ), seg=32), BL, tag="shroud", uv=1.2); g.add("bolt", cyl((0, -53.4, BZ), 2.2, 5, "Y", 14, .5), "paint_red", tag="pin", uv=1.3)
g.add("bolt", box((8, -6, 60), (12, 14, 10)), SB, bevel=1.6, seg=2, tag="handle"); g.add("bolt", sweep(spline([(6, -6, 60), (18, -6.6, 54), (28, -8.6, 47), (36.4, -11.4, 39.6)], 3.5), 4.2, 13), SB, tag="handle", uv=1.2)
d_ = np.array((36.4 - 28, -11.4 + 8.6, 39.6 - 47)); d_ /= np.linalg.norm(d_); kp = np.array((36.4, -11.4, 39.6)); BALL = 12.2; g.add("bolt", place(lathe([(-1.4, 0), (-1.4, 4.9), (-.8, 5.4), *[q for k in range(2) for q in ((.4 + 2.2 * k, 5.5), (1.2 + 2.2 * k, 5.0), (2.0 + 2.2 * k, 5.5))], (5.4, 5.6), (5.4, 0)], axis="Z", seg=22), tuple(kp), tuple(d_)), "brass", tag="cap", uv=1.4)
g.add("bolt", place(lathe([(BALL * (1 - math.cos(a)) + 3.6, BALL * math.sin(a)) for a in np.linspace(0, math.pi, 17)], axis="Z", seg=30), tuple(kp), tuple(d_)), "ornament", tag="ball", uv=1.3)

# ------------------------------------------------------------------ plaid round the comb, laced below; a bell on the swivel
Y0, Y1 = -262.0, -112.0; cm = s_sub(s_and(s_grow(main, 3.2), s_box((-60, Y0, -140), (60, Y1, 90), 2.2), k=2.2), s_grow(main, -.9), k=.4); mold(g, "body", cm, (-27, Y0 - 1, -80), (27, Y1 + 1, 55), "flannel", vox=1.4, tris=2600, tag="plaid", uv=1.1)
for k in range(7):
    y = -124 - 20.0 * k; zb = float(np.interp(y, [-280, -200, -112], [-76, -56, -29])) - 3.6; g.add("body", sweep([(-8.6, y, zb + 1.4), (-3, y - 3.4, zb - .6), (3, y - 7.6, zb - .8), (8.6, y - 11, zb + 1.2)], 1.35, 6), "rawhide", tag="lace", hard=70)
for y, z in ((404, 28.4), (-296, -80.4)): g.add("body", cyl((0, y, z - 5.6), 3.6, 7, "Z", 14, .5), "steel", tag="stud", share="stud"); g.add("body", sweep(spline([(-2.6, y, z - 3.2), (-9.4, y, z - 5), (-10.6, y, z - 13), (-6, y, z - 17.4), (0, y, z - 18), (6, y, z - 17.4), (10.6, y, z - 13), (9.4, y, z - 5), (2.6, y, z - 3.2)], 4), 1.4, 7), "steel", tag="swivel", hard=64, share="swv")
bz = 28.4 - 18 - 10.8; be = lathe([(9.8 * -math.cos(a), 9.8 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], (0, 404, bz), axis="Z", seg=26); cut(be, box((0, 404, bz - 8), (1.7, 40, 12)), cyl((0, 397.4, bz - 5.6), 1.7, 13, "Y", 12)); g.add("body", be, "brass", tag="bell", uv=1.2); g.add("body", lathe([(-.9, 9.6), (-.6, 10.6), (.6, 10.6), (.9, 9.6)], (0, 404, bz), axis="Z", seg=26, closed=True), "brass", tag="bell"); g.add("body", sweep(spline([(-1.6, 404, bz + 9), (-2.6, 404, bz + 11.4), (0, 404, bz + 13.4), (2.6, 404, bz + 11.4), (1.6, 404, bz + 9)], 2), .8, 6), "brass", tag="bell", hard=64)

# ------------------------------------------------------------------ fairy lights: green wire wound round fore-end and barrel, battery box on the side
cz = lambda y: float(np.interp(y, [330, 420, 452, 640], [47.5, 50.0, BZ, BZ])); hh = lambda y: float(np.interp(y, [330, 420, 450, 470, 640], [26.6, 23.6, 13.4, 11.0, 10.2])); ww = lambda y: float(np.interp(y, [330, 420, 446, 470, 640], [22.4, 18.6, 15.4, 11.0, 10.2])); TU = 8.6; W = []
for a in np.linspace(0, TU * 2 * math.pi, int(TU * 13) + 1):
    y = 334 + 27.6 * a / (2 * math.pi) + 2.6 * math.sin(a * 1.7); e = 2 / 2.5; W.append((-(ww(y)) * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), y, cz(y) + hh(y) * math.copysign(abs(math.sin(a)) ** e, math.sin(a))))
lead = spline([(-22.8, 126, 40), (-23.4, 150, 48), (-21.0, 180, 54.4), (-17.0, 230, 55.6), (-17.0, 290, 55.0), (-20.4, 322, 51.0), W[0]], 9)[:-1]; WR = [tuple(q) for q in lead] + W; g.add("body", sweep(WR, 1.15, 5), "wire_green", tag="wire", hard=70, uv=.7)
P_ = np.array(WR); L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); a0 = len(lead); COL = ("red", "green", "orange", "blue")
at_ = lambda s: np.array([np.interp(s, L_, P_[:, j]) for j in range(3)]); y0_ = float(np.interp(172, P_[:a0, 1], L_[:a0]))
for n, s in enumerate([*np.arange(y0_, L_[a0] - 14, 43.0), *np.arange(L_[a0] + 6, L_[-1] - 3, 45.0)]):
    q = at_(s); t_ = at_(s + 3) - q; t_ /= np.linalg.norm(t_); c = np.array((0, q[1], cz(q[1]))); o = q - c; o /= np.linalg.norm(o)
    if s < L_[a0]: o = np.array((-.46, .52 * (1 if n % 2 else -1), .74))                                      # on the way along the fore-end they stand beside the barrel, out of the way of the thumb
    else: o = o + .55 * t_ * (1 if n % 2 else -1) + np.array((0, .35 * math.sin(n * 2.1), 0))
    o /= np.linalg.norm(o)
    if o[2] > .55 and q[1] > 470: o[2] = .30; o /= np.linalg.norm(o)                                             # nothing sticks up into the line of sight
    g.add("body", place(lathe([(-1.6, 0), (-1.6, 2.5), (4.4, 2.9), (5.4, 2.3), (5.4, 0)], axis="Z", seg=10), tuple(q), tuple(o)), "wire_green", tag="socket", share="sock"); g.add("body", place(lathe([(5.2, 0), (5.2, 2.2), (6.8, 3.25), (9.6, 3.5), (13.2, 2.6), (15.6, 1.2), (16.4, 0)], axis="Z", seg=12), tuple(q), tuple(o)), "glow", material="wpn_bulb_" + COL[n % 4], tag="bulb", share="bulb" + COL[n % 4])
bx = prism(rrect(103, 33, 52, 25, 4), -34.4, -21.0); g.add("body", bx, "case_white", bevel=1.6, seg=2, tag="battery", uv=1.3); g.add("body", box2((-35.6, 86, 34.8), (-33.8, 97, 40.4)), "polymer_hard", bevel=.5, tag="switchbed"); g.add("body", box2((-37.4, 86.8, 35.8), (-34, 91.0, 39.4)), "paint_red", bevel=.6, tag="switch", uv=1.2); g.add("body", place(lathe([(-.4, 0), (-.4, 1.6), (.8, 1.5), (1.6, .8), (1.7, 0)], axis="Z", seg=14), (-34.4, 115.0, 38.6), (-1, 0, 0)), "glow", material="wpn_glow_green", tag="led", share=None)
for y in (83.4, 122.6):                                                    # two rubber bands hold it
    zt = 55.2; g.add("body", sweep([(-34.9, y, 45.4), (-35.1, y, 33), (-34.7, y, 20.8), (-23.4, y, 14.6), (-14, y, 13.0), (14, y, 13.0), (21.6, y, 17.4), (23.3, y, 30), (22.8, y, 50), (18.6, y, zt + .6)], 1.15, 6) if y < 100 else sweep([(-34.9, y, 45.2), (-35.1, y, 33), (-34.7, y, 20.8), (-23.4, y, 14.6), (-14, y, 13.0), (14, y, 13.0), (21.6, y, 17.4), (23.2, y, 30), (22.8, y, 50), (18.6, y, zt + .6)], 1.15, 6), "rubber_red", tag="band", hard=70)

# ------------------------------------------------------------------ marks
g.text("SEASONAL ITEM", (-16.8, 126, 65.4), "L", 5.4, .22, "silver", only="action", reach=6); g.emboss("snow", (-16.8, 40, 64.6), "L", 72, 14.5, .20, (.62, .60, .56), only="action", reach=6); g.text("VALUE CENTER SPORTING GOODS", (-9.6, 258, BZ + 2.4), "L", 3.0, .18, "silver", only="barrel", reach=5); g.text("CAL .30 JINGLE", (-9.6, 330, BZ + 2.4), "L", 3.0, .18, "silver", only="barrel", reach=5); g.text("SER. NO. 1226", (9.6, 262, BZ + 2.4), "R", 3.0, .18, "silver", only="barrel", reach=5)
g.emboss("snow", (0, 106, 8.4), "B", 70, 19, .3, (.62, .60, .56), only="floor", reach=3); g.text("ON  BLINK  OFF", (-34.4, 99, 31.0), "L", 2.0, 0, "grey", font="print", only="battery", reach=2); g.text("INDOOR USE ONLY", (-34.4, 103, 25.4), "L", 2.3, 0, "grey", font="print", only="battery", reach=2)
g.label("after_season", (20.8, -88, 10), "R", 50, 34, rot=5, reach=12, wear=.45, only="stock"); g.text("TO: DAD", (0, -334, -14), "K", 7.0, .4, "white", only="pad", reach=8)
GP = [(16, -4), (4, -20), (-20, -47), (-36, -34), (-25, -12), (-14, 4), (-2, 16), (8, 10)]
for sd in "LR": g.stipple(GP, sd, "diamond", 1.75, .30, only="stock", border=1.4); g.stipple([(196, 48), (318, 47), (326, 41), (318, 30), (206, 26), (190, 36)], sd, "diamond", 1.9, .30, only="stock", border=1.4)
g.wear((46, -14, 30), 26, .6, "rub"); g.wear((0, 0, 20), 58, .7, "rub"); g.wear((0, 250, 28), 84, .7, "rub"); g.wear((0, 60, -6), 40, .7, "rub"); g.wear((0, -190, 50), 60, .7, "rub"); g.wear((0, 638, BZ), 40, .7, "rub"); g.wear((0, 60, 76), 90, .4, "rub"); g.wear((0, 640, BZ), 44, .9, "soot"); g.wear((16, 70, 70), 40, .5, "brass")
g.wear((0, 0, 0), 60, .5, "smudge"); g.wear((0, 250, 24), 70, .5, "smudge"); g.wear((0, -320, -40), 60, .6, "dirt"); g.wear((0, 330, 28), 70, .4, "dirt"); g.marks.append(dict(kind="slide", at=(0, 60, BZ + 9), r=(10, 60), amount=.6, only=["bolt"])); g.marks.append(dict(kind="rust", at=(0, 600, 60), r=40, amount=.25))

g.socket("muzzle", (0, MY, BZ)); g.socket("suppressor", (0, MY - 1, BZ)); g.socket("eject", (17, 78, 68), fwd=(1, -.15, .5)); g.socket("sight", (0, 70, 74.2 + RAIL_H)); g.socket("iron_eye", (0, -160, SIGHT)); g.socket("under", (0, 250, 21), up=(0, 0, -1)); g.socket("laser", (15.9 + RAIL_H, 147, BZ), up=(1, 0, 0)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 250, 21)); g.socket("stock", (0, -334, -20))
g.extra.update(mid=(0, 110, 44), hold=dict(pos=(.095, .235, -.152), yaw=2.2, pitch=2.0, roll=-1.5))
done(g, ((0, -160, SIGHT), (-95, -235, 150)))
