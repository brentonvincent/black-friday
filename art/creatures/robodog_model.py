"""Robot dog ("asset recovery unit"): builds the game model from beveled solids. Our own design: wedge hull in two halves with a flexible waist, hammerhead with one wide
sensor bar and two blade ears, armored legs with outside hydraulics, U-shaped weapon cradle on a ring.
  blender -b --factory-startup -P art/creatures/robodog_model.py -- <work folder> [clay.png]      (no GPU needed)
Writes <work>/robodog.npz for robodog_tex.py and <work>/robodog.blend for robodog_export.py."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hard import *
import robodog_rig as R

ZONES = ["armor", "panel", "frame", "steel", "rubber", "hose", "braid", "glass", "battery", "accent", "eye"]
K = Kit(ZONES); A = np.array
LEG = {f"{b}_{e}{s}" for b in ("hip", "thigh", "shank", "foot", "meta") for e in "fr" for s in "r"} | {"cyl_fr", "rod_fr", "cyl_rr", "rod_rr", "cyl_2rr", "rod_2rr"}
mirror = lambda b: b[:-1] + "l" if b in LEG else b


def ring(y, half): h = list(half); return [(x, y, z) for x, z in h] + [(-x, y, z) for x, z in h[::-1]]
def shrink(half, d, cz=.632): return [(x - d * .9, z - np.sign(z - cz) * d * .8) for x, z in half]


# ------------------------------------------------------------------ hull: dark core with separate armor plates on it
FRONT = [(-.012, [(.060, .712), (.106, .668), (.110, .608), (.084, .556)]), (.125, [(.064, .722), (.112, .675), (.116, .610), (.090, .550)]), (.268, [(.058, .716), (.104, .671), (.108, .612), (.086, .552)]), (.334, [(.050, .702), (.088, .665), (.092, .618), (.072, .570)]), (.374, [(.040, .684), (.066, .657), (.068, .628), (.054, .600)])]
REAR = [(-.088, [(.054, .704), (.098, .664), (.102, .606), (.078, .556)]), (-.205, [(.058, .713), (.106, .669), (.110, .606), (.086, .550)]), (-.335, [(.056, .709), (.102, .665), (.106, .608), (.084, .554)]), (-.402, [(.050, .694), (.088, .657), (.092, .612), (.072, .568)]), (-.440, [(.042, .676), (.068, .649), (.070, .620), (.056, .592)])]


def hull(secs, bone, skip=()):
    K.loft([ring(y, shrink(h, .007)) for y, h in secs], "frame", bone, .004)
    for i in range(len(secs) - 1):
        (y0, a), (y1, b) = secs[i], secs[i + 1]; mid = (0, (y0 + y1) / 2, .632)
        if (i, 0) not in skip: K.slab([(-a[0][0], y0, a[0][1]), (a[0][0], y0, a[0][1]), (b[0][0], y1, b[0][1]), (-b[0][0], y1, b[0][1])], .0085, "armor", bone, .0020, .0030, -.004, out=mid, taper=.001)
        for j, z in ((0, "armor"), (1, "armor"), (2, "armor")):
            if (i, j + 1) in skip: continue
            for sx in (1, -1): K.slab([(sx * a[j][0], y0, a[j][1]), (sx * a[j + 1][0], y0, a[j + 1][1]), (sx * b[j + 1][0], y1, b[j + 1][1]), (sx * b[j][0], y1, b[j][1])], (.0085, .0095, .007)[j], z, bone, .0020, .0030, -.004, out=mid, taper=.001)
    n = len(secs)
    ya, yb = secs[0], secs[-2]; K.slab([(-.070, ya[0], ya[1][3][1]), (.070, ya[0], ya[1][3][1]), (.062, yb[0], yb[1][3][1]), (-.062, yb[0], yb[1][3][1])], .006, "panel", bone, .003, .002, -.002, out=(0, (ya[0] + yb[0]) / 2, .632))


hull(FRONT, "body"); hull(REAR, "rear")
# raised spine cover on both halves, carries the rust stripe
for bone, y0, y1, z0, z1 in (("body", .092, .262, .7265, .7285), ("rear", -.325, -.098, .7215, .7165)):
    K.prism([(-.034, 0), (.034, 0), (.026, .008), (-.026, .008)], 0, 1, "panel", bone, .002, axis="y"); p = K.parts[-1]; v = p["v"]; t = v[:, 1].copy(); v[:, 1] = y0 + (y1 - y0) * t; v[:, 2] += z0 + (z1 - z0) * t - .003
    n = int((y1 - y0) / .021)                                                            # rail teeth
    for i in range(n): y = y0 + (y1 - y0) * (i + .5) / n; z = z0 + (z1 - z0) * (i + .5) / n + .005; K.prism([(-.0105, z), (.0105, z), (.0125, z + .0048), (.0095, z + .0082), (-.0095, z + .0082), (-.0125, z + .0048)], y - .0058, y + .0058, "frame", bone, 0, axis="y")

# waist: ribbed boot, hoses on both sides, two short stabilizer pistons
w = lambda y: {"body": float(np.clip((y + .088) / .076, 0, 1)), "rear": float(1 - np.clip((y + .088) / .076, 0, 1))}
secs, ys = [], np.linspace(-.096, -.004, 11)
for i, y in enumerate(ys): s = .84 if i % 2 else .70; secs.append(ring(y, [(x * s, .632 + (z - .632) * s) for x, z in FRONT[0][1]]))
p = K.loft(secs, "rubber", "?", 0, caps=False, smooth=True); p["w"] = [w(q[1]) for q in p["v"]]
def hose(pts, r, zone, bones, n=6, side="r", seg=3, **k):
    n = 5
    """bones: list of names spread evenly along the hose, weights blend between neighbours."""
    def wf(t):
        u = t * (len(bones) - 1); i = min(int(u), len(bones) - 2); f = u - i; f = f * f * (3 - 2 * f); d = {bones[i]: 1 - f}; d[bones[i + 1]] = d.get(bones[i + 1], 0) + f; return d
    return K.tube(spline(pts, seg), r, zone, wf if len(bones) > 1 else bones[0], n, side, caps=False, **k)
hose([(.092, -.135, .652), (.112, -.118, .655), (.127, -.052, .657), (.113, .016, .655), (.092, .032, .652)], .0078, "hose", ["rear", "rear", "body", "body"])
hose([(.090, -.140, .618), (.114, -.122, .616), (.124, -.050, .607), (.114, .020, .616), (.090, .036, .620)], .0055, "braid", ["rear", "rear", "body", "body"])
hose([(.045, -.112, .706), (.050, -.090, .722), (.052, -.050, .728), (.050, -.012, .724), (.045, .012, .712)], .0048, "braid", ["rear", "rear", "body", "body"], 6)
K.cyl((.070, -.118, .572), (.070, -.052, .572), .0095, "frame", "rear", 8, .0015, side="r", plain=(0,)); K.cyl((.070, -.056, .572), (.070, .016, .572), .005, "steel", "body", 8, 0, side="r")
for a, b, bone in (((.097, -.146, .652), (.097, -.128, .652), "rear"), ((.097, .024, .652), (.097, .042, .652), "body")): K.cyl(a, b, .0115, "accent", bone, 7, .0012, side="r")

# battery packs with cooling fins behind, electronics box in front
K.box((.123, -.158, .622), (.036, .126, .086), "battery", "rear", .005, side="r"); K.prism([(-.222, .660), (-.094, .660), (-.100, .674), (-.216, .674)], .100, .139, "panel", "rear", .002, side="r")
for i in range(8): K.box((.1435, -.211 + i * .0152, .620), (.007, .0050, .062), "frame", "rear", 0, side="r", open=(0,))
for z in (.6535, .5865): K.box((.1430, -.158, z), (.0075, .118, .0075), "panel", "rear", .0015, side="r")
K.box((.124, .072, .628), (.022, .080, .056), "panel", "body", .004, side="r"); K.box((.1365, .072, .640), (.004, .052, .014), "frame", "body", .001, side="r")
for y in (.046, .098): K.bolt((.135, y, .607), (1, 0, 0), .0042, .003, "steel", "body", "r")

# back end: grille, bumper handle, tail light, antenna mount
K.box((0, -.443, .634), (.092, .012, .046), "frame", "rear", .003)
for i in range(5): K.box((0, -.4505, .6165 + i * .0088), (.080, .007, .0040), "panel", "rear", 0, rot=rotm("X", 28))
K.tube(spline([(.054, -.392, .690), (.058, -.460, .690), (.044, -.491, .687), (-.044, -.491, .687), (-.058, -.460, .690), (-.054, -.392, .690)], 2), .0082, "rubber", "rear", 7)
K.box((0, -.4475, .6655), (.070, .008, .0070), "eye", "rear", .0015)
K.cyl((-.086, -.330, .690), (-.098, -.330, .706), .0125, "frame", "rear", 10, .002); a0, a1, a2 = (A(R.J[k]) for k in ("antenna_01", "antenna_02", "antenna_end"))
K.cyl(a0, a0 + (a1 - a0) * .30, .0070, "rubber", "antenna_01", 8, .001, r2=.0048); K.tube([a0 + (a1 - a0) * .25, a0 + (a1 - a0) * .62, a1, a1 + (a2 - a1) * .5, a2], [.0032, .0029, .0026, .0022, .0018], "rubber", lambda t: {"antenna_01": 1 - max(0, min(1, (t - .3) / .35)), "antenna_02": max(0, min(1, (t - .3) / .35))}, 6); K.cyl(a2, a2 + (a2 - a1) / np.linalg.norm(a2 - a1) * .012, .0036, "accent", "antenna_02", 6, .001)

# ------------------------------------------------------------------ weapon ring and cradle; the gun hangs between the arms, its magazine clear of the ring
K.cyl((0, .020, .722), (0, .020, .7475), .058, "frame", "body", 20, .003, open=(0,)); K.cyl((0, .020, .7475), (0, .020, .7660), .0505, "panel", "gun_yaw", 20, .003, open=(0,))
for i in range(8): t = i * np.pi / 4 + .39; K.bolt((.0545 * np.cos(t), .020 + .0545 * np.sin(t), .7475), (0, 0, 1), .0034, .0024, "steel", "body")
K.prism([(-.020, .764), (.066, .764), (.066, .778), (.046, .800), (.043, .850), (.030, .864), (.010, .864), (-.003, .850), (-.006, .800), (-.020, .778)], .0375, .0475, "armor", "gun_yaw", .0025, side="r")
K.box((0, .023, .769), (.094, .080, .010), "frame", "gun_yaw", .002)
K.cyl((.0320, .020, .842), (.0550, .020, .842), .0135, "steel", "gun_yaw", 12, .002, side="r", plain=(0,)); K.cyl((.0545, .020, .842), (.0585, .020, .842), .0095, "accent", "gun_yaw", 6, .001, side="r")
K.prism([(.004, .828), (.036, .828), (.066, .884), (-.030, .884)], .0265, .0345, "frame", "gun_pitch", .002, side="r"); K.box((.0290, .018, .8925), (.0125, .176, .017), "panel", "gun_pitch", .0025, side="r")
K.box((.0205, .058, .8935), (.0060, .050, .013), "rubber", "gun_pitch", .0012, side="r"); K.box((.0205, -.034, .8935), (.0060, .040, .013), "rubber", "gun_pitch", .0012, side="r")
for y in (.078, .058, -.034, -.056): K.bolt((.0352, y, .8925), (1, 0, 0), .0042, .003, "steel", "gun_pitch", "r")
K.prism([(-.084, .872), (-.068, .872), (-.068, .900), (-.084, .900)], .0225, .0355, "frame", "gun_pitch", .002, side="r"); K.box((0, -.076, .869), (.066, .015, .012), "frame", "gun_pitch", .0025)
t = np.linspace(-2.35, -.80, 7); sect = [(.020 + .046 * np.cos(q), .842 + .046 * np.sin(q)) for q in t]; K.prism(sect + [(.030, .836), (.010, .836)], .0350, .0372, "steel", "gun_pitch", 0, side="r")      # elevation sector
hose([(-.030, .092, .722), (-.056, .086, .742), (-.062, .046, .768), (-.052, .020, .800), (-.0475, .006, .826)], .0042, "braid", ["body", "gun_yaw", "gun_yaw"], 6, side="c")

# ------------------------------------------------------------------ neck and head
secs = []
for i, t in enumerate(np.linspace(0, 1, 8)): c = A([0, .352, .640]) * (1 - t) + A([0, .438, .669]) * t; s = 1.0 if i % 2 else .84; secs.append([c + A([x * s, -z * .32 * s, z * s]) for x, z in ((.040, .022), (.040, -.022), (.026, -.034), (-.026, -.034), (-.040, -.022), (-.040, .022), (-.026, .034), (.026, .034))])
p = K.loft(secs, "rubber", "?", 0, caps=False, smooth=True); p["w"] = [(lambda t: {"body": max(0, 1 - t * 2.5), "neck": 1 - max(0, 1 - t * 2.5) - max(0, t * 2.5 - 1.5), "head": max(0, t * 2.5 - 1.5)})(float(np.clip((q[1] - .352) / .086, 0, 1))) for q in p["v"]]
K.cyl((.054, .350, .622), (.054, .398, .640), .0092, "frame", "body", 8, .0015, side="r", plain=(0,)); K.cyl((.054, .392, .638), (.054, .446, .659), .0050, "steel", "neck", 8, 0, side="r")
hose([(.022, .330, .690), (.030, .362, .704), (.034, .402, .716), (.030, .440, .708)], .0050, "braid", ["body", "neck", "head"], 6)
HP = A([(.432, .640), (.474, .621), (.545, .627), (.580, .648), (.583, .684), (.549, .706), (.480, .717), (.432, .700)]); HC = A([.500, .668])
hs = lambda x, s, dy, dz=0.0: [(x, *(HC + (q - HC) * s + (dy, dz))) for q in HP]
HX = [(0, 1.0, 0), (.068, .985, -.003), (.112, .82, -.017), (.136, .50, -.036)]
K.loft([hs(-x, s * .955, dy) for x, s, dy in HX[:0:-1]] + [hs(x, s * .955, dy) for x, s, dy in HX], "frame", "head", .003)
fc = [hs(-x, s, dy) for x, s, dy in HX[:0:-1]] + [hs(x, s, dy) for x, s, dy in HX]
for i, j, z in [(i, j, z) for i in range(6) for j, z in ((5, "armor"), (4, "armor"), (6, "armor"), (1, "panel"), (2, "armor"))]:
    if i in (2, 3): continue
    a, b = fc[i], fc[i + 1]; K.slab([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]], .006, z, "head", .0016, .0022, -.0015, out=(0, .50, .668))
for j, z in ((5, "armor"), (4, "armor"), (6, "armor"), (1, "panel"), (2, "armor")): a, b = fc[2], fc[4]; K.slab([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]], .0065, z, "head", .0016, .0022, -.0015, out=(0, .50, .668))
vis = lambda x, s, dy, z0, z1, o0, o1: [(x, HC[0] + (.5815 - HC[0]) * s + dy + o, z) for o, z in ((o0, z0), (o1, z0 + .003), (o1, z1 - .003), (o0, z1))]
VX = [(-.1290, .56, -.0330), (-.1130, .82, -.017), (-.068, .985, -.003), (0, 1.0, 0), (.068, .985, -.003), (.1130, .82, -.017), (.1290, .56, -.0330)]
K.loft([vis(x, s, dy, .6515, .6805, -.012, .0035) for x, s, dy in VX], "glass", "head", .0012); K.loft([vis(x, s, dy, .6605, .6715, -.004, .0050) for x, s, dy in [(-.1150, .79, -.0185)] + VX[2:5] + [(.1150, .79, -.0185)]], "eye", "head", 0)
for x in (.030, .054): K.cyl((x, .560, .636), (x, .586, .634), .0098, "frame", "head", 10, .0015, side="r", open=(0,)); K.cyl((x, .5835, .634), (x, .5885, .634), .0072, "glass", "head", 10, 0, side="r", open=(0,))
K.prism([(.436, .706), (.482, .714), (.470, .748), (.444, .806), (.436, .800)], .1010, .1080, "armor", "head", .0020, taper=(.90, 0, .002), side="r"); K.prism([(.434, .690), (.488, .690), (.482, .722), (.440, .718)], .0980, .1120, "frame", "head", .0025, side="r")
K.bolt((.112, .452, .705), (1, 0, 0), .0045, .003, "steel", "head", "r"); K.bolt((.112, .472, .705), (1, 0, 0), .0045, .003, "steel", "head", "r")


HS, HO = 1.12, A([0, .436, .668])
for p in K.parts:
    if p["w"] == "head": p["v"] = HO + (p["v"] - HO) * HS


# ------------------------------------------------------------------ legs (right side; mirrored later)
def frame2(a, b):
    """Maps (along 0..1, across in meters, + = front) to (y, z) for the segment a -> b."""
    a, b = A(a[1:], float), A(b[1:], float); L = np.linalg.norm(b - a); d = (b - a) / L; n = A([-d[1], d[0]]); n = n if n[0] > 0 else -n; return (lambda u, w: tuple(a + d * u * L + n * w)), L
def seg(a, b, prof, x0, x1, zone, bone, bevel=.003, **k): f, _ = frame2(a, b); return K.prism([f(u, w) for u, w in prof], x0, x1, zone, bone, bevel, side="r", **k)
def drum(j, x0, x1, r, zone, bone, n=16, bevel=.0025, **k): return K.cyl((x0, j[1], j[2]), (x1, j[1], j[2]), r, zone, bone, n, bevel, side="r", **k)
def joint(j, x0, x1, r, bone, cap=True):
    drum(j, x0, x1, r, "frame", bone, plain=(0,))
    if cap: drum(j, x1 - .001, x1 + .005, r * .72, "panel", bone, 12, .0015, open=(0,)); drum(j, x1 + .004, x1 + .0085, r * .34, "steel", bone, 6, .001, open=(0,))
def piston(cyl, rod, lc, lr, rc, rr):
    a, b = R.HEAD[cyl], R.HEAD[rod]; d = (b - a) / np.linalg.norm(b - a); X = A([1.0, 0, 0])
    K.lathe(a + d * .004, d, [(.002, rc * .75), (.005, rc), (lc - .014, rc), (lc - .013, rc * 1.18), (lc - .002, rc * 1.18), (lc, 0)], "frame", cyl, 8, "r"); K.cyl(a - X * .009, a + X * .008, rc * .98, "steel", cyl, 8, .0015, side="r", plain=(0,))
    K.cyl(b - d * .004, b - d * lr, rr, "steel", rod, 7, 0, side="r", open=(0, 1)); K.cyl(b - X * .009, b + X * .008, rr * 1.8, "frame", rod, 7, 0, side="r")
def foot(j, bone):
    y = j[1] - .240
    for x0, x1 in ((.1865, .2030), (.2090, .2255)):
        K.prism([(y + .207, .0), (y + .296, .0), (y + .312, .008), (y + .309, .019), (y + .206, .019)], x0, x1, "rubber", bone, 0, side="r", open=(4,)); K.prism([(y + .212, .0185), (y + .303, .0185), (y + .296, .031), (y + .262, .050), (y + .224, .050), (y + .214, .034)], x0 + .0015, x1 - .0015, "frame", bone, .0022, side="r", open=(2,))
        K.prism([(y + .262, .0505), (y + .300, .0320), (y + .303, .0375), (y + .266, .0570)], x0 + .001, x1 - .001, "armor", bone, 0, side="r")
    K.box((.206, y + .240, .040), (.034, .030, .022), "frame", bone, .003, side="r"); drum(j, .1840, .2280, .0165, "steel", bone, 12, .002, plain=(0,))


def pauldron(j, x0, x1, bone):
    """Shoulder guard: a faceted hood over the drum, fixed to the hip."""
    a = np.radians([-8, 22, 62, 100, 140, 172]); o = [(j[1] + .066 * np.cos(q), j[2] + .064 * np.sin(q)) for q in a]; i = [(j[1] + .0545 * np.cos(q), j[2] + .0530 * np.sin(q)) for q in a[::-1]]
    for u, (y0, z0, y1, z1) in enumerate(zip([p[0] for p in o[:-1]], [p[1] for p in o[:-1]], [p[0] for p in o[1:]], [p[1] for p in o[1:]])):
        xo = x1 - (.012 if u in (0, 4) else 0); K.slab([(x0, y0, z0), (xo, y0, z0), (x1 - (.012 if u in (3, 4) else 0) if u != 4 else x1 - .030, y1, z1), (x0, y1, z1)] if u < 4 else [(x0, y0, z0), (xo, y0, z0), (x1 - .030, y1, z1), (x0, y1, z1)], .0085, "armor", bone, .0008, .0024, -.004, out=j, side="r")
    K.box(((x0 + x1) / 2 - .012, j[1], j[2] + .0575), (.060, .030, .010), "frame", bone, 0, side="r", open=(4,))


jf = {k: A(R.J[k]) for k in ("hip_f", "thigh_f", "shank_f", "foot_f", "hip_r", "thigh_r", "shank_r", "meta_r", "foot_r")}
# fore leg
h, th, sh, ft = jf["hip_f"], jf["thigh_f"], jf["shank_f"], jf["foot_f"]
K.cyl((.121, .186, .600), (.121, .306, .600), .0465, "frame", "hip_fr", 14, .004, side="r"); K.cyl((.121, .305, .600), (.121, .316, .600), .0360, "armor", "hip_fr", 12, .003, side="r", open=(0,)); K.cyl((.121, .315, .600), (.121, .320, .600), .0120, "steel", "hip_fr", 6, .001, side="r"); drum(th, .140, .1660, .0440, "frame", "hip_fr", open=(0,))
K.prism([(.196, .640), (.294, .640), (.300, .652), (.284, .664), (.206, .664), (.190, .652)], .098, .152, "armor", "hip_fr", .003, side="r")
joint(th, .1680, .2250, .0480, "thigh_fr"); f, L = frame2(th, sh); pauldron(th, .148, .2360, "hip_fr")
seg(th, sh, [(-.02, .040), (.40, .044), (.80, .030), (1.02, .022), (1.02, -.022), (.75, -.028), (.35, -.036), (-.02, -.040)], .1860, .2060, "frame", "thigh_fr", 0)
for x0, x1, tp in ((.2070, .2215, (.88, 0, 0)), (.1850, .1690, (.88, 0, 0))): seg(th, sh, [(.13, .058), (.44, .064), (.78, .045), (.90, .030), (.90, -.024), (.70, -.036), (.34, -.050), (.13, -.056)], x0, x1, "armor", "thigh_fr", .0030, taper=tp, open=(0,))
seg(th, sh, [(.16, .058), (.45, .0650), (.76, .047), (.76, .053), (.45, .0730), (.16, .0660)], .1755, .2150, "armor", "thigh_fr", .0024)
joint(sh, .1790, .2230, .0290, "shank_fr"); seg(sh, ft, [(-.02, .022), (.30, .021), (.70, .016), (1.0, .012), (1.0, -.012), (.65, -.014), (.25, -.019), (-.02, -.022)], .1900, .2150, "frame", "shank_fr", 0)
seg(sh, ft, [(.10, .016), (.13, .042), (.46, .039), (.80, .026), (.88, .014), (.88, .006), (.10, .006)], .1780, .2270, "armor", "shank_fr", .0034, open=(8,)); seg(sh, ft, [(.17, .0400), (.44, .0380), (.42, .0450), (.20, .0480)], .1880, .2170, "panel", "shank_fr", .0020, open=(2,))
seg(sh, ft, [(-.095, .030), (-.040, .0450), (.070, .0470), (.075, .0390), (-.020, .0360), (-.070, .0230)], .1850, .2200, "armor", "shank_fr", .0024)
seg(sh, ft, [(.30, -.013), (.58, -.012), (.56, -.026), (.34, -.028)], .1900, .2150, "armor", "shank_fr", .0020)
K.prism([(.146, .352), (.152, .392), (.086, .4055), (.070, .398), (.071, .384), (.088, .378)], .2155, .2235, "frame", "shank_fr", .002, side="r"); piston("cyl_fr", "rod_fr", .118, .150, .0125, .0058); foot(ft, "foot_fr")
# hind leg
h, th, sh, me, ft = jf["hip_r"], jf["thigh_r"], jf["shank_r"], jf["meta_r"], jf["foot_r"]
K.cyl((.113, -.392, .600), (.113, -.270, .600), .0465, "frame", "hip_rr", 14, .004, side="r"); K.cyl((.113, -.403, .600), (.113, -.391, .600), .0360, "armor", "hip_rr", 12, .003, side="r", open=(1,)); K.cyl((.113, -.407, .600), (.113, -.402, .600), .0120, "steel", "hip_rr", 6, .001, side="r"); drum(th, .130, .1540, .0440, "frame", "hip_rr", open=(0,))
K.prism([(-.379, .640), (-.281, .640), (-.275, .652), (-.291, .664), (-.369, .664), (-.385, .652)], .092, .144, "armor", "hip_rr", .003, side="r")
joint(th, .1560, .2130, .0480, "thigh_rr"); pauldron(th, .136, .2240, "hip_rr")
seg(th, sh, [(-.02, .036), (.40, .040), (.80, .028), (1.02, .021), (1.02, -.021), (.75, -.028), (.35, -.040), (-.02, -.044)], .1760, .1960, "frame", "thigh_rr", 0)
for x0, x1, tp in ((.1970, .2115, (.88, 0, 0)), (.1750, .1590, (.88, 0, 0))): seg(th, sh, [(.12, .050), (.46, .060), (.82, .042), (.92, .028), (.90, -.024), (.66, -.044), (.30, -.062), (.12, -.062)], x0, x1, "armor", "thigh_rr", .0030, taper=tp, open=(0,))
seg(th, sh, [(.18, .0520), (.46, .0615), (.78, .0465), (.78, .0530), (.46, .0695), (.18, .0600)], .1655, .2055, "armor", "thigh_rr", .0024)
joint(sh, .1730, .2150, .0270, "shank_rr"); seg(sh, me, [(-.02, .020), (.35, .019), (.75, .015), (1.02, .014), (1.02, -.014), (.70, -.015), (.30, -.019), (-.02, -.020)], .1840, .2080, "frame", "shank_rr", 0)
f, _ = frame2(sh, me); up = 1 if f(.5, .02)[1] > f(.5, -.02)[1] else -1
seg(sh, me, [(.12, -.008 * up), (.15, -.036 * up), (.55, -.033 * up), (.88, -.020 * up), (.88, -.008 * up)], .1745, .2175, "armor", "shank_rr", .0032, open=(6,)); seg(sh, me, [(.18, .012 * up), (.24, .030 * up), (.60, .026 * up), (.80, .012 * up)], .1775, .2145, "armor", "shank_rr", .0026, open=(5,))
joint(me, .1780, .2170, .0225, "meta_rr"); seg(me, ft, [(-.02, .017), (.5, .0145), (1.0, .012), (1.0, -.012), (.5, -.0135), (-.02, -.017)], .1880, .2120, "frame", "meta_rr", 0); seg(me, ft, [(.14, .008), (.18, .031), (.55, .028), (.84, .018), (.84, .006), (.14, .006)], .1800, .2200, "armor", "meta_rr", .0028, open=(7,))
piston("cyl_rr", "rod_rr", .115, .098, .0115, .0054); piston("cyl_2rr", "rod_2rr", .128, .160, .0110, .0052)
K.prism([(-.402, .226), (-.404, .248), (-.460, .274), (-.473, .264), (-.466, .250)], .2125, .2190, "frame", "meta_rr", .0018, side="r"); K.prism([(-.198, .398), (-.216, .420), (-.250, .440), (-.262, .430), (-.246, .414), (-.222, .386)], .2100, .2160, "frame", "shank_rr", .0018, side="r")
foot(A([.202, ft[1], ft[2]]), "foot_rr")
for p in K.parts[-1:]: pass
# leg hoses, slack enough for the full stride
hose([(.098, .148, .655), (.132, .150, .678), (.166, .176, .676), (.188, .206, .650), (.196, .206, .604)], .0062, "hose", ["body", "body", "hip_fr", "thigh_fr", "thigh_fr"], 7)
hose([(.198, .196, .520), (.200, .150, .478), (.200, .090, .432), (.200, .078, .372), (.202, .112, .318), (.203, .146, .290)], .0052, "braid", ["thigh_fr", "thigh_fr", "thigh_fr", "shank_fr", "shank_fr", "shank_fr"], 6)
hose([(.092, -.236, .655), (.122, -.246, .680), (.152, -.272, .678), (.176, -.304, .652), (.186, -.310, .604)], .0062, "hose", ["rear", "rear", "hip_rr", "thigh_rr", "thigh_rr"], 7)
hose([(.186, -.262, .520), (.190, -.188, .470), (.192, -.168, .418), (.196, -.196, .366), (.196, -.250, .352)], .0050, "braid", ["thigh_rr", "thigh_rr", "shank_rr", "shank_rr", "shank_rr"], 6)
hose([(.196, -.352, .316), (.198, -.408, .292), (.200, -.446, .240), (.200, -.432, .196), (.200, -.404, .170)], .0044, "braid", ["shank_rr", "shank_rr", "meta_rr", "meta_rr", "meta_rr"], 6)
# visible bolts on the armor
for y, z, x, b in ((.150, .700, .0905, "body"), (.250, .696, .0830, "body"), (-.110, .690, .0800, "rear"), (-.310, .692, .0800, "rear")): K.bolt((x + .004, y, z + .004), (.70, 0, .72), .0048, .0032, "steel", b, "r")
for u, w_ in ((.24, .030), (.24, -.028), (.72, .012)): y, z = frame2(jf["thigh_f"], jf["shank_f"])[0](u, w_); K.bolt((.2188, y, z), (1, 0, 0), .0046, .0030, "steel", "thigh_fr", "r"); y, z = frame2(jf["thigh_r"], jf["shank_r"])[0](u, w_); K.bolt((.2088, y, z), (1, 0, 0), .0046, .0030, "steel", "thigh_rr", "r")

if __name__ == "__main__":
    work = bu.args()[0]; os.makedirs(work, exist_ok=True); bu.bx.reset(); print("[robodog] parts", len(K.parts), "tris", K.tri_count())
    if "--count" in sys.argv:
        by = {}
        for p in K.parts: by[p["w"] if isinstance(p["w"], str) else "hose"] = by.get(p["w"] if isinstance(p["w"], str) else "hose", 0) + sum(len(q) - 2 for q in p["f"]) * (2 if p["side"] == "r" else 1)
        print(sorted(by.items(), key=lambda x: -x[1]))
    o = K.finish("robodog", R.NAMES, mirror_bone=mirror, uv_scale={"frame": .80, "rubber": .75, "hose": .7, "braid": .8, "steel": .75, "eye": .4, "accent": .8}); save_npz(o, f"{work}/robodog.npz", ZONES); bpy.ops.wm.save_as_mainfile(filepath=f"{work}/robodog.blend", compress=True)
