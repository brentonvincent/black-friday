"""Everything Must Go - the ray gun. Checkout 7, taken apart and put together again as something that must never be pointed at a customer: the cream-colored housing of an
old till, the laser tube out of the scanner under the belt in an aluminium cage, the mirror wheel that swept the red line over the groceries, a hand scanner's window as the
muzzle, the curly cord that held it to the counter, and the customer display, which has stopped at 0.00. Held like the Dart Blaster: same grip, same guard, same handle."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *

BZ, SIGHT = 92.0, 156.0                                                  # axis of the beam, height of the sights
g = Gun("wpn_raygun"); g.part("mag", (0, 132, 30)); g.part("trigger", (0, 46, 36))
W, GR, OR, K = "case_white", "plastic_green", "plastic_orange", "plastic_black"

# ------------------------------------------------------------------ housing: till, stock with a hole, grip and guard of the Dart Blaster
body = s_ext([(-74, 62, 18), (-72, 112, 20), (-34, 131, 24), (100, 131, 16), (131, 124, 10), (133, 70, 5), (214, 68, 6), (216, 43, 7), (88, 43, 5), (84, 36, 6), (20, 33, 10), (-32, 43, 14)], -30, 30, r=9, half=swell([36, 58, 96, 131], [24, 28, 30, 25], 22, 2))
stock = s_ext([(-46, 114, 16), (-150, 114, 40), (-256, 110, 14), (-268, 96, 12), (-268, -40, 16), (-250, -48, 12), (-236, -38, 14), (-226, 44, 22), (-206, 64, 24), (-120, 68, 30), (-60, 60, 10)], -21, 21, r=9.5, half=swell([-280, -200, -110, -50], [21, 19, 20, 27], 50))
strut = lambda p: s_path([(0, -252, -30), (0, -170, -46), (0, -96, -58), (0, -34, -66)], [9, 8, 8, 10], k=2, step=8)(p * np.array((.8, 1, 1)))
PROF = [(0, 27, 29, 16), (.2, 22.5, 25, 16.2), (.5, 24.5, 26, 16.8), (.85, 24, 26, 16.4), (1, 27, 29, 17.2)]; A0, A1 = (0, 13, 44), (0, -25, -62); grip = s_grip(A0, A1, PROF, 2.3, 7)
guard = s_path([(0, 80, 40), (0, 85, 16), (0, 76, -9), (0, 50, -17), (0, 22, -13), (0, 6, -8)], [7, 6.0, 5.8, 5.8, 6.2, 7], k=2, step=8); flat = lambda f, k: (lambda p: f(p * np.array((k, 1, 1))))
solid = s_add(s_add(s_add(s_add(body, stock, k=16), strut, k=12), grip, k=12), flat(guard, .82), k=7)
well = s_box((-21.6, 93, 20), (21.6, 171, 65), 3)
SCREWS = [(-250, 98), (-250, -28), (-160, 100), (-58, 72), (112, 112), (66, 60), (204, 56)]
vents = lambda: [prism(fillet([(18 + 11 * k, 118, 2), (23 + 11 * k, 118, 2), (15 + 11 * k, 92, 2), (10 + 11 * k, 92, 2)], tol=.1), *((19, 60) if s > 0 else (-60, -19))) for k in range(5) for s in (-1, 1)]
mold(g, "body", s_sub(solid, well, s_box((-6, 30, 26), (6, 70, 60), 1), k=.9), (-34, -270, -80), (34, 218, 133), W, vox=1.4, tris=4000, cuts=[*vents(), *[cyl((-40, y, z), 4.6, 22, "X", 14) for y, z in SCREWS]], tag="shell", uv=1.05)
for k in range(5): g.add("body", box((0, 16.5 + 11 * k, 105), (37.6, 9.2, 28)), "hole", tag="dark", uv=.3)
# green band all along, like the stripe on every shelf in the store, and a rubber butt
stripe = s_ext([(-262, 88, 3), (-60, 88, 20), (-30, 72, 14), (84, 72, 5), (84, 58, 5), (-22, 58, 14), (-56, 74, 20), (-262, 74, 3)], -50, 50, r=.4); mold(g, "body", s_sub(s_and(s_grow(solid, .9), stripe, k=.7), s_grow(solid, -2.4), s_box((-14, -300, -100), (14, 300, 200), .2), k=.5), (-34, -266, 54), (34, 90, 94), GR, vox=.95, tris=1100, tag="stripe", uv=1.0)
butt = s_sub(s_and(s_grow(stock, 2.6), s_box((-60, -290, -60), (60, -257, 130), 2), k=2.5), s_grow(stock, -3), k=.5); mold(g, "body", butt, (-26, -274, -52), (26, -254, 116), "rubber", vox=1.4, tris=700, tag="butt", uv=.8)
def phillips(at, s, d=8.0): o = lathe([(-1, 0), (-1, d / 2), (.6, d / 2), (1.7, d * .36), (2.2, 0)], axis="Z", seg=10); cut(o, box((0, 0, 2.0), (d * .62, 1.2, 2.2)), box((0, 0, 2.0), (1.2, d * .62, 2.2))); return rot(place(o, at, (s, 0, 0)), 23 * (at[1] % 7), "X", at)
for y, z in SCREWS: g.add("body", phillips((-18.2, y, z), -1), "steel", share="ph", tag="screw", uv=1.1)
rubber = s_and(s_grow(grip, 1.4), s_box((-40, -70, -52), (40, 60, 22), 1), k=1)
def ribbed(p): return rubber(p) + .7 * np.clip(np.sin((p[:, 2] - .36 * p[:, 1]) * 2 * math.pi / 6.4) * 1.6, -1, 1) * np.clip((22 - p[:, 0]) / 3, 0, 1)
mold(g, "body", ribbed, (-22, -64, -56), (22, 46, 26), "rubber", vox=.95, tris=1300, tag="gripskin", uv=1.0)
g.add("trigger", prism(fillet([(40, 40), (52, 40), (54, 28, 7), (50, 16, 10), (55, 2, 4), (50, -1.5, 3), (42.5, 10, 9), (39.5, 28, 8)]), -5.6, 5.6), OR, bevel=2.0, seg=2, tag="trigger")

# ------------------------------------------------------------------ the laser tube in its cage: open on top, cooling fins below
T0, T1 = 131.0, 304.0
g.add("body", lathe([(T0 + 8, 0), (T0 + 8, 9), (T0 + 13, 12.6), (T1 - 13, 12.6), (T1 - 8, 9), (T1 - 8, 0)], (0, 0, BZ), seg=26), "plasma_red", tag="plasma", uv=1.2)
g.add("body", lathe([(T0 + 4, 17.6), (T0 + 4, 18.6), (T1 - 4, 18.6), (T1 - 4, 17.6)], (0, 0, BZ), seg=30, closed=True), "glass_dark", material="glass", tag="tubeglass", uv=.6)
for y, u in ((T0, 1), (T1, -1)):
    a = lathe([(0, 16.0), (0, 35), (1.4, 36.6), (9.6, 36.6), (11, 35), (11, 22), (15, 21), (22, 20.4), (22, 18.8), (4, 18.8), (4, 16.0)], (0, 0, 0), seg=40, closed=True); a = a if u > 0 else flip(a, "Y"); g.add("body", move(a, (0, y, BZ)), "alu_raw", tag="ring", uv=1.1)
    for j in range(6): g.add("body", bolt((29.6 * math.sin(math.pi / 3 * (j + .5)), y + 11 * u, BZ + 29.6 * math.cos(math.pi / 3 * (j + .5))), (0, u, 0), 4.6, 2.2), "steel_bright", share="rb", tag="ring")
fin = tube((0, 0, BZ), 35.4, 21.4, 2.3, "Y", 44); cut(fin, box2((-60, -5, BZ + 9), (60, 8, BZ + 80)))
for k in range(9): y = T0 + 27 + 13.6 * k; g.add("body", move(dup(fin), (0, y, 0)), "alu_raw", share="fin", tag="fin", uv=.8)
delete(fin)
for a in (-52, 52, -118, 118): r = math.radians(a); g.add("body", cyl((31.5 * math.sin(r), T0 + 8, BZ + 31.5 * math.cos(r)), 2.6, T1 - T0 - 16, "Y", 10), "steel_bright", share="rod", tag="rod", uv=.7)
for y in (T0 + 40, T1 - 40): g.add("body", tube((0, y, BZ), 21.4, 18.7, 6, "Y", 30, .6), "copper", tag="clamp", uv=1.0)

# ------------------------------------------------------------------ handle under the front, the same shape the hand already knows
g.add("body", cyl((0, 210, 27), 11.5, 146, "Y", 26, .5), "steel_dark", tag="pumptube", uv=.7)
hb = s_ext([(246, 41, 8), (338, 41, 8), (346, 28, 12), (338, -8, 14), (322, -15, 10), (262, -15, 10), (246, -8, 14), (238, 28, 12)], -23, 23, r=9.5, half=swell([-15, 5, 28, 41], [18, 21.5, 23, 19], 14, 2))
def pump(p): y, z = p[:, 1], p[:, 2]; k = (y - 256) / 12.4; t = np.abs(k - np.floor(k) - .5) * 2; gr = np.clip((t - .30) / .4, 0, 1); gr = gr * gr * (3 - 2 * gr); return hb(p) + 2.8 * gr * np.clip((y - 254) / 5, 0, 1) * np.clip((330 - y) / 5, 0, 1) * np.clip((26 - z) / 6, 0, 1)
mold(g, "body", s_sub(pump, s_cyl((0, 220, 27), (0, 360, 27), 11.9, .5), k=1), (-26, 236, -17), (26, 348, 43), GR, vox=1.25, tris=1200, tag="pump", uv=1.0)

# ------------------------------------------------------------------ scanner head: wide window in front, the mirror wheel under an opening on top
side = s_ext([(300, 58, 10), (300, 125, 12), (336, 129, 30), (398, 142, 14), (420, 138, 6), (420, 44, 6), (398, 40, 14), (336, 54, 30)], -70, 70, r=6)
plan = s_ext([(-35, 300, 8), (-38, 330, 30), (-60, 400, 16), (-61, 420, 5), (61, 420, 5), (60, 400, 16), (38, 330, 30), (35, 300, 8)], 20, 160, "Z", r=1)
hd = s_and(side, plan, k=9); hole = s_ext([(340, 40, 7), (340, 150, 1), (386, 150, 1), (386, 40, 7)], -20, 20, r=4); keep = s_box((-70, 290, 112), (70, 430, 170), 1)
foot = s_ext([(318, 62, 8), (352, 62, 8), (352, 20, 9), (318, 20, 9)], -17, 17, r=5)
mold(g, "body", s_sub(s_add(hd, foot, k=10), s_and(hole, keep, k=.5), s_box((-51, 410, 55), (51, 440, 127), 5), s_cyl((0, 296, BZ), (0, 310, BZ), 30, .5), k=1.0), (-64, 298, 14), (64, 423, 146), W, vox=1.35, tris=3000, tag="head", uv=1.05)
rim = s_sub(s_and(s_grow(hd, 3.0), s_box((-90, 401, 10), (90, 417, 170), 3), k=2.5), s_grow(hd, -3), k=.5); mold(g, "body", rim, (-68, 398, 34), (68, 420, 150), OR, vox=1.35, tris=1500, tag="bumper", uv=.9)
g.add("body", box((0, 409.0, 91), (102, 1.6, 72)), "screen", tag="windowback", uv=.7)
for z, h in ((91, 5.0), (73, 1.8), (109, 1.8)): g.add("body", box((0, 410.4, z), (92 if h > 2 else 74, 1.6, h)), "glow_red", tag="line", uv=.8)
g.add("body", prism(rrect(0, 91, 103, 73, 5), 414.6, 416.4, "Y"), "glass_dark", material="glass", tag="windowglass", uv=.5)
g.add("body", box((0, 363, 112.6), (39.5, 45.5, 1.6)), "hole", tag="dark", uv=.4)
wheel = prism(ngon(363, 121.5, 15.0, 8, 22.5), -15.5, 15.5); g.add("body", wheel, "chrome", bevel=.35, tag="mirror", uv=1.1)
for s in (-1, 1): g.add("body", lathe([(-2, 0), (-2, 9), (0, 11), (2, 11), (2, 0)], (s * 17.4, 363, 121.5), "X", 22), "steel", share="hub", tag="mirror")
for y in (343.2, 382.8): g.add("body", box((0, y, 118.4), (36, 2.0, 3.4)), "glow_red", tag="line", uv=.8)

# ------------------------------------------------------------------ power cell: a red window full of light between two caps
MY = 132.0; CELL = lambda r, z0, z1: prism(rrect(0, MY, 2 * r[0], 2 * r[1], 7), z0, z1, "Z")
g.add("mag", CELL((16.5, 33), -26, 42), "glow_red", tag="cell", uv=.9)
cap = CELL((19.5, 36.5), -40, -22); g.add("mag", cap, K, bevel=2.2, seg=2, tag="cap", uv=1.0); g.add("mag", CELL((20.4, 37.4), -31, -28), OR, bevel=.5, tag="capline")
top = CELL((19.5, 36.5), 34, 60); g.add("mag", top, K, bevel=1.4, tag="cap", uv=1.0)
for s in (-1, 1):
    for y in (MY - 36, MY, MY + 36): g.add("mag", box((s * 17.6 if y != MY else s * 17.4, y if y == MY else y + (3 if y < MY else -3), 6), (3.4, 5.4, 60)), K, bevel=.8, share="post", tag="post")
    g.add("mag", box((s * 9, MY, 61), (7, 34, 3)), "copper", bevel=.4, share="contact", tag="contact")

# ------------------------------------------------------------------ customer display facing the player, sights
DY, DZ = -64.0, 121.0; at = lambda ob: move(rot(ob, -26, "X"), (0, DY, DZ))
bx = prism(fillet([(-29, -9, 4), (29, -9, 4), (29, 27, 5), (-29, 27, 5)]), 0, 22, "Y"); cut(bx, prism(rrect(0, 14, 50, 19, 2.5), -4, 2.4, "Y")); g.add("body", at(bx), K, bevel=1.2, seg=2, tag="display", uv=1.3)
g.add("body", at(prism(rrect(0, 14, 50, 19, 2.5), 2.3, 3.2, "Y")), "screen", tag="digits", uv=2.0)
rs = prism(sym([(0, 127), (13, 127), (13, SIGHT + 2, 3), (6.8, SIGHT + 2, 2), (4.4, SIGHT - 5, 3), (0, SIGHT - 5)]), 24, 36, "Y"); g.add("body", rs, K, bevel=1.2, seg=2, tag="rear"); [g.add("body", cyl((s * 9.0, 22.8, SIGHT - 3.4), 1.5, 3, "Y", 10), "paint_white", tag="rear", material="wpn_glow_red") for s in (-1, 1)]
g.add("body", prism(fillet([(388, 134, 3), (410, 134, 3), (407, SIGHT - 2, 3), (402, SIGHT + .34, 2), (397, SIGHT - 4, 4)]), -2.9, 2.9), K, bevel=1.2, seg=2, tag="front"); g.add("body", cyl((0, 395.4, SIGHT - 3.6), 1.6, 4, "Y", 10), "paint_white", tag="front", material="wpn_glow_red")

# ------------------------------------------------------------------ the curly cord, from the till to the scanner head
ln = spline([(-27, -50, 90), (-40, -34, 74), (-46, 26, 58), (-47, 110, 54), (-48, 200, 62), (-46, 280, 78), (-41, 316, 84), (-33, 330, 86)], 2.0); m = len(ln); cord = []; turns = 44
for i, p in enumerate(ln):
    u = i / (m - 1); r = 6.6 * min(1.0, u * 14, (1 - u) * 14)
    for q in range(4): a = 2 * math.pi * turns * (i + q / 4) / (m - 1); n = ln[min(i + 1, m - 1)]; b = np.array(p) + (np.array(n) - np.array(p)) * q / 4; cord.append((b[0] + r * math.cos(a), b[1], b[2] + r * math.sin(a)))
g.add("body", sweep(cord[::2], 1.9, 5), "wire_black", tag="cord", uv=.55, hard=70)
for y, z, x in ((-52, 91, -24), (333, 86, -36)): g.add("body", cyl((x - 4, y - (7 if y > 0 else 6), z), 5.2, 14, "Y", 16, 1), "rubber", tag="cordend", uv=.8)

# ------------------------------------------------------------------ sockets, stickers, wear
g.socket("muzzle", (0, 422, 91)); g.socket("eject", (-34, 136, 70), fwd=(-1, 0, .2)); g.socket("sight", (0, 60, 131)); g.socket("iron_eye", (0, -165, SIGHT)); g.socket("under", (0, 292, -15), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 292, 12)); g.socket("stock", (0, -270, 34))
g.label("must_go_line", (-20, -118, 99.6), "L", 68, 13.5, reach=8, only="shell", wear=.30); g.label("must_go_line", (20, -146, 99.6), "R", 96, 16.5, reach=8, only="shell", wear=.28); g.label("must_go", (0, -140, 114), "T", 34, 96, rot=90, reach=6, only="shell", wear=.25)
g.label("beam_warning", (-50, 366, 92), "L", 46, 30, reach=16, only="head", wear=.25); g.label("beam_warning", (50, 366, 92), "R", 46, 30, reach=16, only="head", wear=.25)
g.label("checkout7", (-29, 112, 92), "L", 26, 30, reach=5, only="shell", wear=.3); g.label("checkout7", (29, 112, 92), "R", 26, 30, reach=5, only="shell", wear=.3); g.label("scan_here", (0, 80, 131), "T", 40, 60, reach=5, only="shell", wear=.35)
c, s = math.cos(math.radians(26)), math.sin(math.radians(26)); g.marks.append(dict(kind="glow", image="total", at=(0, DY + 14 * s + 2.3 * c, DZ + 14 * c - 2.3 * s), side=((0, -c, s), (1, 0, 0)), w=50, h=19, reach=10, only="digits", power=.95))
g.extra["emissive"] = {"line": (1.0, .050, .022), "cell": (.72, .030, .012)}
g.wear((0, 292, 10), 70, .8, "rub"); g.wear((0, 0, -10), 60, .8, "smudge"); g.wear((0, -262, 34), 90, .6, "rub"); g.wear((0, 420, 92), 60, .7, "soot"); g.wear((34, 40, 84), 40, .5, "dirt"); g.wear((0, 120, 120), 60, .4, "soot")
g.extra.update(mid=(0, 70, 95), hold=dict(pos=(.100, .245, -.190), yaw=2.6, pitch=1.8, roll=-1.5))
tidy(g, cams=((-105, -300, 230), (0, -190, 165))); g.finish(cull=False)
