"""Patrol drone: builds the game model from beveled solids, in the same family as the robot dog (faceted graphite armor, one wide sensor bar, rust stripe). Our own design:
wedge hull, four folding arms with half-ring guards, gimbal eye under the nose, belt-fed gun in a sprung cradle below the belly, two skids.
  blender -b --factory-startup -P art/creatures/drone_model.py -- <work folder> [clay.png]      (no GPU needed)
Writes <work>/drone.npz for drone_tex.py and <work>/drone.blend for drone_export.py. Bones only separate the meshes: body, rotor."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hard import *

ZONES = ["armor", "panel", "frame", "steel", "rubber", "hose", "carbon", "glass", "battery", "accent", "eye", "gun", "blade"]
K = Kit(ZONES); A = np.array; B = "body"; M = A([.200, .200, 0])                     # M: rotor axis, front right


def ring(y, half): h = list(half); return [(x, y, z) for x, z in h] + [(-x, y, z) for x, z in h[::-1]]


# ------------------------------------------------------------------ hull: dark core, armor plates with gaps between them
HULL = [(-.140, [(.026, .220), (.042, .204), (.044, .182), (.030, .166)]), (-.100, [(.040, .234), (.064, .211), (.068, .178), (.046, .156)]), (.012, [(.044, .241), (.070, .214), (.074, .176), (.050, .150)]), (.090, [(.036, .233), (.060, .208), (.064, .178), (.044, .154)]), (.136, [(.024, .214), (.044, .201), (.046, .180), (.030, .166)])]
CZ = .192
K.loft([ring(y, [(x - .005, z - np.sign(z - CZ) * .0045) for x, z in h]) for y, h in HULL], "frame", B, .003)
for i in range(len(HULL) - 1):
    (y0, a), (y1, b) = HULL[i], HULL[i + 1]; mid = (0, (y0 + y1) / 2, CZ)
    K.slab([(-a[0][0], y0, a[0][1]), (a[0][0], y0, a[0][1]), (b[0][0], y1, b[0][1]), (-b[0][0], y1, b[0][1])], .0055, "armor", B, .0013, .0019, -.0025, out=mid, taper=.0008)
    for j in range(3): K.slab([(a[j][0], y0, a[j][1]), (a[j + 1][0], y0, a[j + 1][1]), (b[j + 1][0], y1, b[j + 1][1]), (b[j][0], y1, b[j][1])], (.0055, .0060, .0045)[j], "armor", B, .0013, .0019, -.0025, out=mid, taper=.0008, side="r")
K.prism([(-.040, -.112), (.040, -.112), (.044, .074), (-.044, .074)], .1465, .1525, "panel", B, .0015, axis="z")

# face: visor with the wide sensor bar, a brow plate over it
K.loft([ring(.130, [(.045, .204), (.050, .197), (.050, .184), (.044, .176)]), ring(.1475, [(.040, .2015), (.044, .196), (.044, .186), (.039, .179)])], "glass", B, .0016)
K.prism([(-.041, .1915), (.041, .1915), (.041, .1965), (-.041, .1965)], .1440, .1490, "eye", B, .0008, axis="y")
K.slab([(-.043, .118, .2205), (.043, .118, .2205), (.052, .1555, .2045), (-.052, .1555, .2045)], .0050, "armor", B, 0, .0016, 0, out=(0, .13, .15)); K.slab([(.052, .1555, .2045), (.050, .118, .2205), (.056, .112, .190), (.054, .146, .188)], .0034, "armor", B, 0, .0010, 0, out=(0, .12, .19), side="r")
K.prism([(-.040, .1660), (.040, .1660), (.043, .1780), (-.043, .1780)], .128, .1460, "panel", B, .0018, axis="y")
for x in (.012, .024): K.cyl((x, .1455, .1715), (x, .1485, .1715), .0038, "glass", B, 8, 0, side="r", open=(0,))

# battery on the back with a strap handle, latch and a charge strip
K.box((0, -.052, .2535), (.066, .112, .030), "battery", B, .0040); K.box((0, -.052, .2695), (.050, .094, .004), "panel", B, .0014); K.box((0, -.112, .2520), (.042, .010, .020), "frame", B, .0015)
for x in (-.016, 0, .016): K.box((x, -.1180, .2520), (.0060, .0030, .013), "steel", B, 0)
K.tube(spline([(0, -.020, .2700), (0, -.026, .2800), (0, -.052, .2835), (0, -.078, .2800), (0, -.084, .2700)], 3), .0042, "rubber", B, 6, caps=False)
K.prism([(-.012, .0060), (.012, .0060), (.012, .0110), (-.012, .0110)], .2560, .2690, "accent", B, .0010, axis="z")
for i in range(4): K.box((.0335, -.082 + i * .0095, .2600), (.0020, .0062, .0040), "eye", B, 0, side="r", open=(0,))
for y in (-.092, -.012): K.prism([(y - .006, .240), (y + .006, .240), (y + .006, .2705), (y - .006, .2705)], .0325, .0362, "frame", B, .0008, side="r")
# satellite puck in front of it, two short aerials at the tail, vents
K.lathe((0, .048, .2385), (0, 0, 1), [(0, .020), (.004, .020), (.0075, .0165), (.0085, 0)], "panel", B, 14); K.bolt((0, .076, .2385), (0, 0, 1), .0032, .0022, "steel", B)
K.cyl((.030, -.128, .214), (.034, -.139, .226), .0046, "frame", B, 8, .0008, side="r"); K.tube([(.034, -.139, .226), (.041, -.158, .262), (.047, -.170, .300)], .0017, "rubber", B, 5, side="r"); K.cyl((.0468, -.1695, .2985), (.0484, -.1725, .3075), .0028, "accent", B, 6, 0, side="r")
for i in range(4): K.box((0, -.1425, .1755 + i * .0085), (.048 - .002 * i, .006, .0036), "frame", B, 0)
K.box((.060, -.130, .1930), (.010, .016, .012), "frame", B, .0015, side="r"); K.box((.0600, -.1390, .1930), (.007, .003, .0085), "eye", B, 0, side="r", open=(0,))

# ------------------------------------------------------------------ arms: hinge, tapered beam, motor, lamp, half-ring guard
def arm(sy):
    """One right-hand arm; sy = 1 in front, -1 behind."""
    m = M * [1, sy, 1]; root = A([.060, sy * (.058 if sy > 0 else .072), .196]); d = m[:2] - root[:2]; L = np.linalg.norm(d); d /= L; n = A([-d[1], d[0]]) * sy
    def sec(t, w, h, z): c = root[:2] + d * L * t; e = min(w, h) * .32; q = [(w - e, h), (w, h - e), (w, -h + e), (w - e, -h), (-w + e, -h), (-w, -h + e), (-w, h - e), (-w + e, h)]; return [(c[0] + n[0] * u, c[1] + n[1] * u, z + v) for u, v in q]
    K.cyl((*root[:2], .172), (*root[:2], .2235), .0165, "frame", B, 10, .0016, side="r"); K.cyl((*root[:2], .2230), (*root[:2], .2262), .0088, "steel", B, 6, .0006, side="r"); K.cyl((*root[:2], .1690), (*root[:2], .1725), .0088, "steel", B, 6, .0006, side="r")
    K.loft([sec(.04, .0135, .0120, .1975), sec(.20, .0135, .0125, .1995), sec(.26, .0110, .0100, .2010), sec(.80, .0085, .0080, .2065), sec(.97, .0110, .0085, .2080)], "carbon", B, 0, side="r")
    for t in (.23, .80): K.loft([sec(t - .016, .0150 if t < .5 else .0108, .0138 if t < .5 else .0100, .2000 if t < .5 else .2065), sec(t + .016, .0142 if t < .5 else .0108, .0130 if t < .5 else .0100, .2003 if t < .5 else .2066)], "accent" if t < .5 else "frame", B, .0009, side="r")
    c = lambda t, u, z: (root[0] + d[0] * L * t + n[0] * u, root[1] + d[1] * L * t + n[1] * u, z)
    K.tube(spline([c(-.06, .010, .2140), c(.12, .015, .2155), c(.30, .0065, .2120), c(.60, .0050, .2150), c(.86, .0050, .2170), c(.95, .004, .2165)], 2), .0021, "hose", B, 5, side="r", caps=False)
    # motor: finned mount, slotted bell, shaft
    p = lambda z: (m[0], m[1], z); K.cyl(p(.1925), p(.2160), .0205, "frame", B, 14, .0014, side="r"); K.lathe(p(.2185), (0, 0, 1), [(0, .0150), (0, .0222), (.0200, .0222), (.0262, .0178), (.0275, .0100), (.0275, .0042), (.0440, .0042), (.0440, 0)], "steel", B, 14, side="r")
    for k in range(10): a = 2 * np.pi * k / 10; K.box((m[0] + .0213 * np.cos(a), m[1] + .0213 * np.sin(a), .2290), (.0030, .0052, .0130), "frame", B, 0, rot=rotm("Z", np.degrees(a)), side="r", open=(0,))
    K.lathe(p(.1925), (0, 0, -1), [(0, .0150), (.0045, .0140), (.0080, .0085), (.0088, 0)], "eye", B, 10, side="r")
    # guard: half ring around the outside with three stays
    R0 = .1365; mid = np.arctan2(sy, 1); T = np.linspace(mid - 1.95, mid + 1.95, 19); prof = [(-.0034, -.0070), (.0024, -.0070), (.0046, -.0025), (.0046, .0050), (.0016, .0080), (-.0034, .0080)]
    K.loft([[(m[0] + (R0 + u) * np.cos(t), m[1] + (R0 + u) * np.sin(t), .2630 + v) for u, v in prof] for t in T], "carbon", B, 0, side="r", smooth=False)
    for t in (T[0], T[-1]): e = A([m[0] + R0 * np.cos(t), m[1] + R0 * np.sin(t), .2632]); K.box(e, (.0120, .0110, .0190), "rubber", B, .0022, rot=rotm("Z", np.degrees(t)), side="r")
    for t in (mid - 1.62, mid - .55, mid + .55, mid + 1.62): u = A([np.cos(t), np.sin(t)]); K.tube([(m[0] + .0185 * u[0], m[1] + .0185 * u[1], .2020), (m[0] + .070 * u[0], m[1] + .070 * u[1], .2150), (m[0] + (R0 - .001) * u[0], m[1] + (R0 - .001) * u[1], .2585)], .0028, "carbon", B, 5, side="r", caps=False)


arm(1); arm(-1)

# ------------------------------------------------------------------ skids
for y in (-.070, .062): K.tube(spline([(.030, y, .158), (.056, y * 1.02, .140), (.092, y * 1.10, .070), (.110, y * 1.16, .0085)], 3), .0046, "carbon", B, 6, side="r", caps=False); K.box((.046, y, .1500), (.026, .018, .012), "frame", B, .0018, side="r", rot=rotm("Y", 30))
K.tube([(.1100, -.128, .0165), (.1105, -.116, .0085), (.1105, .000, .0072), (.1105, .112, .0085), (.1100, .126, .0180)], .0056, "carbon", B, 6, side="r")
for y in (-.081, .072): K.cyl((.1105, y - .013, .0074), (.1105, y + .013, .0074), .0078, "rubber", B, 8, .0010, side="r")

# ------------------------------------------------------------------ gimbal eye under the nose
K.cyl((0, .108, .1530), (0, .108, .1440), .0175, "frame", B, 12, .0012); K.box((.0205, .108, .1300), (.0050, .015, .030), "panel", B, .0014, side="r"); K.box((0, .108, .1440), (.046, .015, .005), "panel", B, .0012); K.cyl((.0215, .108, .1260), (.0250, .108, .1260), .0060, "steel", B, 8, .0006, side="r")
K.lathe((0, .094, .1262), (0, 1, -.10), [(-.0060, 0), (-.0040, .0100), (.0040, .0165), (.0170, .0175), (.0270, .0150), (.0300, .0118), (.0300, .0100)], "armor", B, 14); K.lathe((0, .1235, .1232), (0, 1, -.10), [(-.0060, .0102), (.0010, .0100), (.0024, .0060), (.0028, 0)], "glass", B, 12); K.cyl((0, .1140, .1420), (0, .1215, .1412), .0032, "glass", B, 7, 0)

# ------------------------------------------------------------------ the gun: receiver, shrouded barrel, brake, box magazine with a belt chute, sprung cradle
G = "gun"; z0 = .080
K.prism([(-.104, z0 - .012), (-.096, z0 - .018), (.048, z0 - .018), (.056, z0 - .010), (.056, z0 + .010), (.044, z0 + .020), (-.090, z0 + .020), (-.104, z0 + .010)], -.0145, .0145, G, B, .0018)
K.prism([(-.082, z0 + .020), (.036, z0 + .020), (.030, z0 + .0265), (-.078, z0 + .0265)], -.0095, .0095, "frame", B, .0012)
for i in range(8): K.box((0, -.070 + i * .0128, z0 + .0280), (.0170, .0062, .0042), "frame", B, 0, open=(0,))
K.cyl((0, .056, z0), (0, .128, z0), .0112, "frame", B, 12, .0010); K.cyl((0, .128, z0), (0, .1660, z0), .0064, "steel", B, 10, 0); K.lathe((0, .1640, z0), (0, 1, 0), [(0, .0066), (.0010, .0098), (.0240, .0098), (.0260, .0085), (.0260, .0040), (.0120, .0040), (.0120, 0)], "gun", B, 12)
for i in range(4):
    for a in (0, 90, 180, 270): u = rotm("Y", a) @ A([.0108, 0, 0]); K.box((u[0], .068 + i * .0145, z0 + u[2]), (.0020, .0080, .0044), "glass", B, 0, rot=rotm("Y", a), open=(0,))
for y in (.1705, .1770, .1835): K.box((.0098, y, z0), (.0020, .0034, .0100), "glass", B, 0, side="r", open=(0,))
K.cyl((0, .050, z0 - .0225), (0, .0860, z0 - .0225), .0060, "panel", B, 8, .0010); K.cyl((0, .0855, z0 - .0225), (0, .0875, z0 - .0225), .0040, "eye", B, 8, 0, open=(0,)); K.box((0, .058, z0 - .0165), (.0075, .020, .008), "frame", B, .0010)
K.box((-.0175, -.030, z0 + .002), (.0060, .060, .016), "steel", B, .0012); K.box((-.0215, .0020, z0 + .002), (.0100, .0070, .0070), "steel", B, .0012)
K.prism([(-.070, .046), (.012, .046), (.012, .100), (.004, .106), (-.062, .106), (-.070, .100)], .0215, .0560, "battery", B, .0026); K.box((.0390, -.029, .0475), (.036, .070, .004), "frame", B, .0010); K.box((.0572, -.029, .0850), (.003, .050, .012), "panel", B, .0008)
def link(t): return .5 - .5 * np.cos(np.pi * t)
CH = spline([(.0400, -.020, .1050), (.0390, -.014, .1160), (.0270, -.006, .1200), (.0165, .000, .1110), (.0120, .003, .1000)], 4)
for i in range(len(CH) - 1): a, b = CH[i], CH[i + 1]; c = (a + b) / 2; an = np.degrees(np.arctan2(b[2] - a[2], b[0] - a[0])); K.box(c, (np.linalg.norm(b - a) * .82, .026, .0075), "steel" if i % 2 else "frame", B, .0006, rot=rotm("Y", -an))
# cradle: two cheeks, cross pins, four recoil dampers up to the belly plate
K.prism([(-.058, z0 - .004), (-.034, z0 - .010), (.018, z0 - .010), (.034, z0 + .000), (.030, .124), (-.052, .124)], .0165, .0205, "panel", B, .0012, side="r"); K.box((0, -.011, .1265), (.050, .092, .006), "frame", B, .0014)
for y in (-.040, .016): K.cyl((.0200, y, z0 + .002), (.0238, y, z0 + .002), .0050, "steel", B, 6, .0004, side="r"); K.lathe((.0185, y, .1290), (0, 0, 1), [(0, .0040), (.0030, .0040), (.0030, .0072), (.0060, .0050), (.0085, .0072), (.0115, .0050), (.0140, .0072), (.0170, .0040), (.0190, .0040)], "rubber", B, 8, side="r")
K.lathe((0, -.012, .1290), (0, 0, 1), [(0, .0135), (.0060, .0135), (.0070, .0105), (.0190, .0105)], "frame", B, 12)
K.tube(spline([(-.012, -.104, .084), (-.016, -.122, .094), (-.012, -.124, .128), (-.004, -.112, .150)], 3), .0030, "hose", B, 6); K.tube(spline([(.010, .098, .138), (.018, .086, .128), (.022, .076, .140), (.018, .070, .152)], 3), .0021, "hose", B, 5)

# ------------------------------------------------------------------ rotor: own mesh, origin at the socket (z .264). Two twisted blades, clockwise seen from above
def blade(sg):
    secs = []
    for r, ch, tw, z in ((.0080, .0110, 14, .0060), (.0200, .0165, 26, .0064), (.0420, .0215, 20, .0068), (.0750, .0195, 13, .0076), (.1050, .0150, 9, .0086), (.1210, .0100, 7, .0094), (.1255, .0050, 7, .0100)):
        c, s_ = np.cos(np.radians(tw)), np.sin(np.radians(tw)); q = [(-.42, 0), (-.20, .062), (.18, .056), (.58, 0), (.18, -.018), (-.20, -.026)]; secs.append([(sg * r, ROTOR_Y + sg * (u * c * ch - w * s_ * ch), z + u * s_ * ch + w * c * ch) for u, w in q])
    K.loft(secs, "blade", "rotor", 0, smooth=True)
ROTOR_Y = 1.0                                              # built beside the drone, moved back by drone_export.py
blade(1); blade(-1); K.lathe((0, ROTOR_Y, 0), (0, 0, 1), [(.0005, .0044), (.0005, .0105), (.0100, .0105), (.0125, .0070), (.0125, .0052), (.0190, .0052), (.0210, .0030), (.0210, 0)], "steel", "rotor", 12)

print("[drone] parts", len(K.parts), "tris", K.tri_count())
work = bu.args()[0]; os.makedirs(work, exist_ok=True)
o = K.finish("drone", ["body", "rotor"], mirror_bone=lambda b: b, uv_scale={"eye": .55, "blade": .8, "hose": .7, "glass": .7}); save_npz(o, f"{work}/drone.npz", ZONES)
bpy.ops.wm.save_as_mainfile(filepath=f"{work}/drone.blend")
if len(bu.args()) > 1: bu.clay_sheet([o], bu.args()[1], [((1.1, 1.5, .85), (0, 0, .15), 2.2), ((1.6, 0, .35), (0, 0, .15), 2.2), ((0, 1.7, .25), (0, 0, .15), 2.2), ((.7, .9, -.6), (0, 0, .13), 2.2)])
