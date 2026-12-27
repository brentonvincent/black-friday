"""Tank of the Liquidators, our own design: a bulldozer's running gear, a hull welded from flat plate, and on it what a store has to offer. Bollards from the entrance as a ram, roller shutters and
sheet steel as skirts, the door of the cash office safe on the turret, warehouse shelves as cages, two roof coolers over the engine (its weak spots).
  tools/room.sh 3 blender -b --factory-startup -P art/vehicles/tank_model.py -- <work folder>
Origin: middle of the hull on the ground. X right, Y forward, Z up. Bones only separate the meshes, each is built at its own place along Y (AT) and moved home by tank_export.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *

ZONES = ["skin", "plate", "rust", "frame", "steel", "rubber", "hose", "glass", "lamp", "panel", "hot", "tag", "shutter", "ammo", "bollard", "wire", "lag", "safe", "cloth", "wood", "link", "wheel", "gun", "bore", "core"]
AT = {"body": 0.0, "turret": 20.0, "mantlet": 26.0, "gun": 30.0, "link": 40.0, "wheel": 44.0, "sprocket": 48.0, "fan": 52.0, "mg": 56.0}
K = VKit(ZONES)
def box(c, s, zone, bev=.006, **k): return K.box(c, s, zone, K.bone, bev, **k)
def cyl(a, b, r, zone, n=10, bev=.003, **k): return K.cyl(a, b, r, zone, K.bone, n, bev, **k)
def tube(p, r, zone, n=6, side="c", **k): return K.tube(p, r, zone, K.bone, n, side, **k)
def lathe(a, d, prof, zone, n=16, side="c", **k): return K.lathe(a, d, prof, zone, K.bone, n, side, **k)
def prism(prof, a, b, zone, bev=.006, **k): return K.prism(prof, a, b, zone, K.bone, bev, **k)
class part:
    """with part("turret"): everything inside belongs to that mesh and is built around its own origin."""
    def __init__(s, bone): s.bone = bone
    def __enter__(s): s.old, s.n0, K.bone = K.bone, len(K.parts), s.bone
    def __exit__(s, *_): K.moved(s.n0, (0, AT[s.bone], 0)); K.bone = s.old
def grid(c, u, v, w, h, nu, nv, r, zone="wire", side="c", rim=.012):
    """Welded wire mesh: nu wires across the width, nv across the height, in a frame."""
    c, u, v = A(c, float), unit(u), unit(v)
    for i in range(nu): a = c + u * w * ((i + .5) / nu - .5); K.beam(a - v * h / 2, a + v * h / 2, r, r, zone, up=np.cross(u, v), bevel=0, side=side, caps=False)
    for i in range(nv): a = c + v * h * ((i + .5) / nv - .5) + np.cross(u, v) * r; K.beam(a - u * w / 2, a + u * w / 2, r, r, zone, up=np.cross(u, v), bevel=0, side=side, caps=False)
    q = [c + u * w / 2 * a + v * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(q, q[1:] + q[:1]): K.beam(a, b, rim * 2, rim * 1.6, "frame", up=np.cross(u, v), bevel=0, side=side)

# ------------------------------------------------------------------ hull. Lower tub between the tracks, upper hull over them, all flat plate with gaps, welded by hand
prism([(-2.98, .66), (-2.72, .44), (2.42, .44), (3.00, .74), (3.00, 1.02), (-2.98, 1.02)], -.95, .95, "core", .012)
prism([(-3.10, 1.01), (-3.10, 1.40), (-2.05, 1.455), (1.50, 1.455), (3.02, 1.015)], -1.52, 1.52, "core", 0)
IN = (0, -.3, 1.15); L_, M_, F_ = 1.545, .52, .040
def deck(x0, x1, y0, y1, zone="skin", z=1.455, z1=None, side="r", **k): z1 = z if z1 is None else z1; return K.plate([(x0, y0, z), (x1, y0, z), (x1, y1, z1), (x0, y1, z1)], F_, zone, side, out=IN, **k)
def slope(y): return 1.455 + (y - 1.50) * (1.015 - 1.455) / (3.02 - 1.50)
for x0, x1, zn, sd in ((M_, L_, "skin", "r"), (-M_, M_, "plate", "c")): K.plate([(x0, 1.50, slope(1.50)), (x1, 1.50, slope(1.50)), (x1, 3.02, slope(3.02)), (x0, 3.02, slope(3.02))], .055, zn, sd, out=IN)
K.plate([(-.95, 3.00, 1.00), (.95, 3.00, 1.00), (.95, 3.00, .75), (-.95, 3.00, .75)], .05, "skin", out=IN); K.plate([(-.95, 3.00, .74), (.95, 3.00, .74), (.95, 2.44, .45), (-.95, 2.44, .45)], .05, "skin", out=(0, 0, 1.0))
deck(.98, L_, .50, 1.50); deck(.98, L_, -.62, .50, "skin"); deck(.98, L_, -2.05, -.62); deck(-.98, .98, .95, 1.50, side="c"); deck(-.98, .98, -1.50, -.95, side="c")
K.plate([(.98, -2.05, 1.455), (L_, -2.05, 1.455), (L_, -3.10, 1.400), (.98, -3.10, 1.400)], F_, "skin", "r", out=IN)
for y0, y1, zn in ((1.50, .30, "skin"), (.30, -.95, "plate"), (-.95, -2.05, "skin")): K.plate([(1.52, y0, 1.02), (1.52, y0, 1.455), (1.52, y1, 1.455), (1.52, y1, 1.02)], .030, zn, "r", out=(0, (y0 + y1) / 2, 1.2))
K.plate([(1.52, -2.05, 1.02), (1.52, -2.05, 1.455), (1.52, -3.10, 1.40), (1.52, -3.10, 1.02)], .030, "skin", "r", out=(0, -2.6, 1.2)); K.plate([(1.52, 1.50, 1.02), (1.52, 1.50, 1.455), (1.52, 3.02, 1.02)], .030, "skin", "r", out=(0, 2.0, 1.2))
for x0, x1, zn, sd in ((-.60, .60, "plate", "c"), (.60, 1.52, "skin", "r")): K.plate([(x0, -3.10, 1.02), (x1, -3.10, 1.02), (x1, -3.10, 1.40), (x0, -3.10, 1.40)], .035, zn, sd, out=IN)
K.plate([(-.95, -2.98, .67), (.95, -2.98, .67), (.95, -2.98, 1.01), (-.95, -2.98, 1.01)], .035, "skin", out=(0, 0, .8)); K.plate([(-.95, -2.98, .66), (.95, -2.98, .66), (.95, -2.73, .45), (-.95, -2.73, .45)], .035, "skin", out=(0, 0, 1.0))
# mudguards over the tracks, bent sheet; one corner is torn down
for y0, y1, z0, z1 in ((3.02, 3.20, 1.03, .90), (-3.10, -3.20, 1.03, .86)): K.board([(.99, y0, z0), (1.60, y0, z0), (1.60, y1, z1), (.99, y1, z1)], 0, .010, "skin", "r", (0, 0, .5), bevel=.002)
K.board([(1.50, 2.98, 1.030), (1.61, 2.98, 1.030), (1.61, -3.08, 1.030), (1.50, -3.08, 1.030)], 0, .014, "frame", "r", (1.5, 0, .5), bevel=0)
# turret ring with a guard so that the turret does not get jammed
K.ring((0, 0, 1.485), Z, .80, .96, .040, "steel", 32); K.ring((0, 0, 1.495), Z, .985, 1.02, .075, "skin", 32)
for a in range(15, 375, 30): t = np.radians(a); K.bolt((1.055 * np.cos(t) if abs(np.cos(t)) < .9 else 1.05 * np.cos(t), 1.055 * np.sin(t), 1.495), Z, .017, .014, "steel", K.bone, "c")

# ram: five bollards from the store entrance on two beams, held by struts
for z, y in ((.80, 3.055), (1.14, 3.02)): K.beam((-1.30, y, z), (1.30, y, z), .07, .11, "frame", bevel=.008)
for x in (-1.10, -.55, 0, .55, 1.10): lathe((x, 3.125, .46), Z, [(0, 0), (0, .070), (.01, .078), (.80, .078), (.835, .070), (.86, .050), (.872, 0)], "bollard", 14); box((x, 3.075, .97), (.09, .07, .52), "steel", .006)
for x in (.62,): K.beam((x, 2.98, 1.12), (x, 2.55, 1.20), .05, .06, "frame", side="r", bevel=.005)
for x in (.80,): box((x, 3.03, .60), (.07, .12, .16), "steel", .010, side="r"); K.ring((x - .022, 3.10, .58), X, .035, .062, .044, "steel", 12, "r"); K.tube(arc((x, 3.10, .53), .055, 180, 360, 6, Y, Z), .015, "steel", K.bone, 6, "r")
# lamps in cages, spare links across the front, the driver's hatch with its periscopes
for x in (1.22,): box((x, 2.42, 1.27), (.10, .10, .12), "frame", .008, side="r"); lathe((x, 2.40, 1.42), Y, [(-.09, 0), (-.085, .07), (-.02, .108), (.05, .115), (.075, .112), (.075, .095), (.045, .090)], "frame", 16, "r"); lathe((x, 2.40, 1.42), Y, [(.046, .0915), (.056, .05), (.06, 0)], "lamp", 14, "r")
for x in (1.145, 1.22, 1.295): tube([(x, 2.45, 1.30), (x, 2.51, 1.33), (x, 2.51, 1.51), (x, 2.45, 1.54)], .007, "steel", 5, "r")
prism([(1.92, 1.36), (1.62, 1.45), (1.40, 1.50), (1.40, 1.60), (1.60, 1.60), (1.88, 1.47)], -.34, .34, "skin", .012)
for x in (-.20, 0, .20): K.beam((x, 1.850, 1.485), (x, 1.700, 1.560), .150, .055, "panel", up=(0, .45, .9), bevel=.004); K.beam((x, 1.872, 1.492), (x, 1.855, 1.500), .120, .038, "glass", up=(0, .45, .9), bevel=0)
lathe((-.02, 1.235, 1.495), Z, [(0, .27), (.018, .275), (.050, .262), (.060, .20), (.060, 0)], "skin", 22); box((-.02, 1.235, 1.570), (.05, .22, .030), "steel", .006); cyl((-.16, .985, 1.515), (.12, .985, 1.515), .022, "steel", 8)
# ------------------------------------------------------------------ engine deck: two roof coolers of the store stand over the engine. Fans under wire, the glow of the engine below: here it can be hurt
for s in (1,):
    c = A([.505, -2.52, 1.44]); box(c + [0, 0, -.02], (.90, 1.02, .10), "frame", .008, side="r")
    for q, w_ in (((.45, 0), 0), ((-.45, 0), 0), ((0, .50), 1), ((0, -.50), 1)): box(c + [q[0], q[1], .10], ((.030, 1.0, .20) if not w_ else (.90, .030, .20)), "shutter", .004, side="r")
    K.ring(c + [0, 0, .195], Z, .385, .425, .040, "steel", 26, "r"); a_ = np.radians(np.linspace(0, 360, 25)[:-1])
    top = [(.465, -.515), (.465, .515), (-.465, .515), (-.465, -.515)]
    for i in range(4):                                       # the lid around the round opening
        p, q = A(top[i]), A(top[(i + 1) % 4]); b0, b1 = np.arctan2(p[1], p[0]), np.arctan2(q[1], q[0]); b1 = b1 + 2 * np.pi if b1 < b0 else b1; ts = np.linspace(b0, b1, 7); inner = [c[:2] + [.385 * np.cos(t), .385 * np.sin(t)] for t in ts]; outer = [c[:2] + p + (q - p) * k for k in np.linspace(0, 1, 7)]; v = [(*o_, 1.655) for o_ in outer] + [(*i_, 1.655) for i_ in inner]; K.solid(v, [[j, j + 1, 8 + j, 7 + j] for j in range(6)], "skin", K.bone, 0, side="r")
    for r_ in (.10, .19, .28, .36): K.lathe(c + [0, 0, .225], Z, [(0, r_ - .004), (0, r_ + .004), (.006, r_)], "wire", K.bone, 24, "r", closed=True)
    for a in range(0, 180, 30): t = np.radians(a); d = A([np.cos(t), np.sin(t), 0]) * .40; K.beam(c + [0, 0, .233] - d, c + [0, 0, .233] + d, .007, .007, "wire", side="r", bevel=0)
    lathe(c + [0, 0, .06], Z, [(0, 0), (0, .37)], "hot", 20, "r"); cyl(c + [0, 0, .06], c + [0, 0, .150], .060, "panel", 12, side="r")
    for x in (-.40, .40):
        for y in (-.44, .44): K.bolt(c + [x, y, .215], Z, .016, .014, "steel", K.bone, "r")
box((0, -2.52, 1.50), (.085, 1.00, .13), "frame", .008); K.hose([(.02, -2.08, 1.60), (.03, -1.80, 1.62), (.02, -1.62, 1.55), (.0, -1.52, 1.47)], .035); K.hose([(-.10, -2.05, 1.58), (-.14, -1.80, 1.56), (-.20, -1.60, 1.50), (-.22, -1.50, 1.46)], .022, "steel")
for x in (.30, .62, .94): deck(x - .15, x + .15, -1.98, -1.54, "plate" if x < .5 else "skin", gap=.012)
# exhausts at the back corners, tail lamps, tow hook, a tow bar
for s in (1,):
    p = spline([(1.20, -3.08, 1.18), (1.22, -3.24, 1.19), (1.24, -3.30, 1.36), (1.24, -3.31, 1.72)], 4); tube(p, [.075] * len(p), "hot", 12, "r", caps=False); d = unit(p[-1] - p[-2]); lathe(p[-1] - d * .02, d, [(0, .075), (.02, .088), (.05, .088), (.05, .068), (-.14, .064), (-.14, 0)], "hot", 12, "r"); K.plate([(1.15, -3.415, 1.32), (1.33, -3.415, 1.32), (1.33, -3.415, 1.62), (1.15, -3.415, 1.62)], .008, "plate", "r", gap=0, bevel=0, out=(1.2, 0, 1.4)); box((1.24, -3.36, 1.47), (.04, .10, .03), "steel", 0, side="r")
    box((.86, -3.155, 1.26), (.17, .045, .085), "frame", .006, side="r"); box((.86, -3.182, 1.26), (.14, .012, .060), "lamp", .003, side="r")
box((0, -3.08, .82), (.26, .14, .20), "steel", .012); tube(arc((0, -3.17, .82), .070, 90, 270, 8, Z, Y), .024, "steel", 8); cyl((0, -3.17, .72), (0, -3.17, .92), .026, "steel", 10)
# side skirts: five plates a side hang on hinges. Two of roller shutter, one of rust with the mark, bare steel, and on the right one is gone
SK = [(2.70, 1.66), (1.63, .56), (.53, -.54), (-.57, -1.62), (-1.65, -2.72)]
for sd in (1, -1):
    for i, (a, b) in enumerate(SK):
        if (sd, i) == (1, 0): continue
        zn = ("skin", "shutter", "rust", "plate", "shutter")[i] if sd > 0 else ("shutter", "skin", "rust", "shutter", "plate")[i]; r = np.random.default_rng(i * 7 + (sd > 0)); lean, dz = r.uniform(-.018, .040), r.uniform(-.015, .015); x0 = 1.575; lo = .44 + r.uniform(-.02, .03) if i not in (0, 4) else .52; c = [(x0 * sd, a, 1.10 + dz), (x0 * sd, b, 1.10 + dz), ((x0 + lean) * sd, b if i != 4 else b + .22, lo + .03 + dz), ((x0 + lean) * sd, a if i != 0 else a - .22, lo + dz)]
        K.plate(c, .022, zn, "c", gap=0, bevel=.004, out=(0, (a + b) / 2, .8)); K.board(c, -.012, 0, "core", "c", (0, (a + b) / 2, .8))
        for k in (.14, .5, .86): y = a + (b - a) * k; box(((x0 + .012) * sd, y, 1.105 + dz), (.045, .13, .055), "steel", .004); K.bolts([((x0 + .034) * sd, y + q, 1.085 + dz) for q in (-.035, .035)], (sd, 0, 0), .011, .010)
        if zn == "rust": K.bolts([((x0 + .022) * sd, y, z + dz) for y in (a - .06, b + .06) for z in (.55, .78, 1.0)], (sd, 0, 0), .015, .013)
# what a crew carries along: tow cable, crates, cans, a pallet for soft ground, shovel, a rolled tarpaulin
K.hose([(-1.02, 2.45, 1.26), (-1.40, 1.75, 1.47), (-1.44, .60, 1.515), (-1.42, -.60, 1.515), (-1.40, -1.60, 1.515), (-1.02, -1.95, 1.515)], .020, "hose", 6); K.ring((-1.02, 2.47, 1.225), (0, -.28, 1), .030, .055, .030, "steel", 10)
for y in (1.10, -.20, -1.25): box((-1.42, y, 1.525), (.09, .04, .055), "steel", .004)
box((1.27, .15, 1.60), (.36, .60, .22), "ammo", .012); box((1.27, .15, 1.722), (.375, .615, .026), "ammo", .005); box((1.27, -.52, 1.575), (.34, .48, .17), "ammo", .012); box((1.27, -.52, 1.672), (.355, .495, .024), "ammo", .005)
for y in (-.03, .33, -.40, -.64): box((1.27, y, 1.60 if y > -.1 else 1.578), (.372 if y > -.1 else .352, .028, .275 if y > -.1 else .225), "hose", 0)
for y in (-1.10, -1.38): prism([(y - .11, 1.50), (y + .11, 1.50), (y + .11, 1.84), (y + .04, 1.90), (y - .11, 1.90)], 1.16, 1.34, "rust" if y < -1.2 else "bollard", .014); box((1.25, y - .05, 1.925), (.03, .10, .025), "steel", .004); cyl((1.25, y + .075, 1.875), (1.25, y + .105, 1.920), .024, "steel", 8)
K.tube([(1.06, .92, 1.52), (1.10, 1.42, 1.50)], .014, "wood", K.bone, 6); K.plate([(1.03, 1.42, 1.505), (1.18, 1.42, 1.505), (1.165, 1.68, 1.460), (1.045, 1.68, 1.460)], .012, "steel", gap=0, bevel=0, out=IN)
for i in range(3): y = -2.18 - .36 * i; box((-1.27, y, 1.480), (.50, .11, .055), "wood", .004)
for x in (-1.46, -1.33, -1.20, -1.07): box((x, -2.54, 1.518), (.095, .92, .022), "wood", .002)

# ------------------------------------------------------------------ turret: flat plates, a safe door for a cheek, a cage of shelving on the other side, a rack behind. Turns about the origin
with part("turret"):
    bot = [(.44, 1.05), (.88, .46), (.93, -.58), (.78, -1.08)]; top = [(.36, .66), (.64, .24), (.70, -.62), (.62, -1.02)]; z0, z1 = .050, .76; IT = (0, -.2, .4); T3 = lambda q, z, s=1: A([q[0] * s, q[1], z])
    prism([(-.80, 0), (.80, 0), (.80, .055), (-.80, .055)], -.70, .70, "frame", .01)
    v = [T3(q, z0) for q in bot] + [T3(q, z0, -1) for q in bot[::-1]] + [T3(q, z1) for q in top] + [T3(q, z1, -1) for q in top[::-1]]; K.solid([p * [.985, .985, 1] for p in v], [list(range(8))[::-1], list(range(8, 16))] + [[i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i] for i in range(8)], "core", K.bone, 0)
    for i in range(3): K.plate([T3(bot[i], z0), T3(bot[i + 1], z0), T3(top[i + 1], z1), T3(top[i], z1)], .060, ("skin", "skin", "plate")[i], "r", out=IT)
    # front beside the gun, back, roof in three sheets
    for s, sd in ((1, "r"),): K.plate([(.29, 1.05 * 1, z0), (.44, 1.05, z0), (.36, .66, z1), (.29, .66, z1)], .060, "skin", "r", out=IT)
    K.plate([(-.29, .72, .655), (.29, .72, .655), (.29, .66, z1), (-.29, .66, z1)], .060, "skin", out=IT); K.plate([(-.78, -1.08, z0), (.78, -1.08, z0), (.62, -1.02, z1), (-.62, -1.02, z1)], .055, "skin", out=IT)
    for a, b, zn in (((.66, .36, .36), (.24, .64, .64), "skin"),): K.plate([(-.36, .66, z1), (.36, .66, z1), (.64, .24, z1), (-.64, .24, z1)], .035, "skin", out=IT)
    K.plate([(0, .24, z1), (.64, .24, z1), (.70, -.62, z1), (0, -.62, z1)], .035, "skin", out=IT); K.plate([(0, .24, z1), (-.64, .24, z1), (-.70, -.62, z1), (0, -.62, z1)], .035, "plate", out=IT); K.plate([(-.70, -.62, z1), (.70, -.62, z1), (.62, -1.02, z1), (-.62, -1.02, z1)], .035, "skin", out=IT)
    for a, b in ((top[0], bot[0]), (top[1], bot[1]), (top[2], bot[2]), (top[3], bot[3])): p, q = T3(a, z1 + .02), T3(b, z0); n = unit((p + q) / 2 - A([0, -.2, .4])); K.tube([p + n * .045, (p + q) / 2 + n * .052, q + n * .045], .016, "steel", K.bone, 5, "r")       # thick weld seams on the corners
    # commander: ring, lid, periscopes all round; loader's hatch; ventilator
    hc = A([.30, -.30, z1 + .035]); lathe(hc, Z, [(0, .30), (.055, .30), (.075, .28), (.075, .23)], "skin", 24); lathe(hc + [0, 0, .072], Z, [(0, .245), (.020, .250), (.050, .235), (.062, .16), (.062, 0)], "plate", 22); box(hc + [0, -.02, .150], (.045, .20, .026), "steel", .006); cyl(hc + [-.12, -.262, .085], hc + [.12, -.262, .085], .020, "steel", 8)
    for a in (90, 40, -10, 140, 190, 235): t = np.radians(a); d = A([np.cos(t), np.sin(t), 0]); box(hc + d * .300 + [0, 0, .060], (.11, .075, .085), "panel", .008, rot=rotm("Z", a - 90)); box(hc + d * .339 + [0, 0, .068], (.080, .006, .040), "glass", 0, rot=rotm("Z", a - 90))
    lathe((-.36, -.60, z1 + .035), Z, [(0, .20), (.022, .20), (.040, .185), (.040, 0)], "skin", 18); box((-.36, -.60, z1 + .088), (.16, .04, .022), "steel", .005); lathe((.02, .18, z1 + .035), Z, [(0, .085), (.03, .085), (.075, .070), (.085, .045), (.085, 0)], "steel", 14)
    K.ring((-.36, .06, z1 + .035), Z, .070, .115, .045, "steel", 14); cyl((-.36, .06, z1 + .03), (-.36, .06, z1 + .17), .040, "steel", 10)                                                                                # here the machine gun turns
    for x in (.22,): K.bolts([(x + .20 * i, .20, z1 + .035) for i in range(3)], Z, .013, .011, side="r")
    # left cheek: the door of the safe, with its wheel, hinges and bolts
    n = unit(np.cross(T3(bot[2], z0, -1) - T3(bot[1], z0, -1), T3(top[1], z1, -1) - T3(bot[1], z0, -1))); n = n if n[0] < 0 else -n; u = unit(T3(bot[1], 0, -1) - T3(bot[2], 0, -1)); w = np.cross(n, u); w = w if w[2] > 0 else -w; c = (T3(bot[1], z0, -1) + T3(bot[2], z0, -1) + T3(top[1], z1, -1) + T3(top[2], z1, -1)) / 4 + n * .062
    rect = lambda a, b, h, k=0: [c + u * (a * x) + w * (b * y) + n * h for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    K.board(rect(.44, .315, 0), 0, .045, "frame", out=IT, bevel=.006); K.board(rect(.395, .270, .040), 0, .055, "safe", out=IT, bevel=.012); K.lathe(c + n * .095 + u * .10, n, [(0, .060), (.03, .055), (.055, .030), (.075, .030), (.075, 0)], "steel", K.bone, 14); K.lathe(c + n * .160 + u * .10, n, [(-.012, .138), (0, .152), (.012, .138), (0, .124)], "steel", K.bone, 22, closed=True)
    for a in range(0, 360, 72): t = np.radians(a); d = u * np.cos(t) + w * np.sin(t); K.tube([c + n * .160 + u * .10 + d * .02, c + n * .160 + u * .10 + d * .135], .011, "steel", K.bone, 5)
    K.lathe(c + n * .095 - u * .20 + w * .02, n, [(0, .070), (.014, .070), (.022, .060), (.040, .034), (.040, 0)], "steel", K.bone, 18)
    for y in (-.17, .17): K.cyl(c + n * .070 - u * .40 + w * (y - .06), c + n * .070 - u * .40 + w * (y + .06), .030, "steel", K.bone, 10, .003)
    K.bolts([c + n * .045 + u * a + w * b for a in (-.415, .415) for b in (-.28, 0, .28)] + [c + n * .045 + u * a + w * b for a in (-.2, .2) for b in (-.292, .292)], n, .013, .012)
    # right cheek: a shelf of the warehouse stands off as a cage, crates behind it
    for y in (.34, -.12, -.56): box((.945, y, .36), (.10, .04, .52), "ammo", .005); K.tube([(.80, y, .52), (1.02, y, .56)], .014, "steel", K.bone, 5); K.tube([(.88, y, .16), (1.02, y, .14)], .014, "steel", K.bone, 5)
    grid((1.030, -.11, .36), (0, 1, 0), (0, 0, 1), 1.02, .52, 11, 5, .008)
    # smoke pots, three a side
    for i in range(3): p = A([.80 - .125 * i, .58 + .16 * i, .33]); d = unit([.62 - .16 * i, .70, .42]); K.lathe(p, d, [(-.02, .0), (-.02, .042), (.16, .042), (.165, .050), (.185, .050), (.185, .036), (.10, .034), (.10, 0)], "gun", K.bone, 10, "r"); K.box(p - d * .02 + [-.03, -.03, -.01], (.07, .07, .05), "steel", K.bone, .005, side="r")
    # rack behind: angle iron and shelf wire, crates, a tarpaulin, a coil of cable
    for z in (.10, .60): K.tube([(.74, -1.06, z), (.74, -1.52, z), (-.74, -1.52, z), (-.74, -1.06, z)], .017, "frame", K.bone, 6)
    for x in (.74, .25, -.25, -.74): K.tube([(x, -1.52, .10), (x, -1.52, .60)], .014, "frame", K.bone, 5)
    grid((0, -1.530, .35), (1, 0, 0), (0, 0, 1), 1.46, .48, 14, 4, .007, rim=.006); grid((0, -1.29, .105), (1, 0, 0), (0, -1, 0), 1.46, .44, 9, 3, .007, rim=.004)
    box((.42, -1.29, .26), (.52, .38, .28), "ammo", .012); box((.42, -1.29, .412), (.535, .395, .026), "ammo", .005); box((-.08, -1.30, .24), (.36, .36, .24), "wood", .006); K.lathe((-.70, -1.28, .66), X, [(0, 0), (0, .09), (.02, .108), (.45, .115), (.92, .106), (.94, .09), (.94, 0)], "cloth", K.bone, 14)
    for x in (-.55, -.10): K.ring((x, -1.28, .66), X, .108, .122, .035, "hose", 14)
    for r_ in (.14, .175): K.ring((-.52, -1.29, .13), Z, r_ - .02, r_ + .015, .040, "hose", 16)
    # searchlight on the gun cover, antenna, lifting eyes
    box((.46, .78, .60), (.09, .16, .10), "frame", .008); box((.52, .90, .66), (.26, .16, .20), "panel", .014); box((.52, .984, .66), (.21, .010, .155), "lamp", .003)
    for x in (.44, .52, .60): tube([(x, .99, .565), (x, 1.02, .58), (x, 1.02, .74), (x, .99, .755)], .006, "steel", 5)
    cyl((-.56, -.92, z1), (-.56, -.92, z1 + .10), .028, "rubber", 8, r2=.018); K.tube([(-.56, -.92, z1 + .10), (-.565, -.95, z1 + .85), (-.58, -1.04, z1 + 1.55)], [.007, .005, .003], "rubber", K.bone, 5)
    for x, y in ((.58, .20), (.60, -.90)): K.tube([(x, y - .05, z1 + .02), (x, y - .04, z1 + .09), (x, y + .04, z1 + .09), (x, y + .05, z1 + .02)], .013, "steel", K.bone, 6, "r")

# the tag it was sold with still hangs on the shelf cage
with part("turret"):
    box((1.060, .28, .27), (.004, .13, .085), "tag", 0); K.tube([(1.055, .28, .36), (1.060, .28, .31)], .002, "hose", K.bone, 4)

# the cover the gun looks out of: only nods. Origin on the axis it nods about
with part("mantlet"):
    prism([(-.10, -.20), (.22, -.225), (.42, -.12), (.42, .12), (.22, .225), (-.10, .20)], -.275, .275, "skin", .022); lathe((0, .40, 0), Y, [(0, .150), (.03, .165), (.10, .160), (.16, .135), (.20, .118)], "steel", 20); K.bolts([(x, .422, z) for x in (-.22, .22) for z in (-.085, .085)], Y, .020, .018)
    lathe((.185, .40, .02), Y, [(0, .030), (.18, .026), (.18, .014), (.05, .012), (.05, 0)], "gun", 10)
# ------------------------------------------------------------------ gun: 4.2 m of barrel, wrapped in duct insulation with steel straps. Slides back by itself
with part("gun"):
    P = [(.10, .098), (.60, .098), (.62, .112), (1.42, .110), (1.44, .094), (1.62, .092), (1.66, .132), (1.72, .140), (2.18, .138), (2.26, .128), (2.30, .088), (2.44, .087), (2.46, .100), (3.44, .096), (3.46, .078), (3.78, .076), (3.79, .108), (3.83, .116), (3.93, .116), (3.94, .088), (3.985, .088), (3.995, .116), (4.07, .116), (4.08, .088), (4.12, .088), (4.13, .116), (4.18, .116), (4.20, .108), (4.20, .064), (3.55, .062), (3.55, 0)]
    def cut(a, b, zone, n=20): q = [p for p in P if a <= p[0] <= b]; lathe((0, 0, 0), Y, q, zone, n)
    lathe((0, 0, 0), Y, P[0:3] + [(.62, .112)][:0], "gun", 20); lathe((0, 0, 0), Y, P[2:5], "lag", 20); lathe((0, 0, 0), Y, P[4:7], "gun", 20); lathe((0, 0, 0), Y, P[6:11], "skin", 20); lathe((0, 0, 0), Y, P[10:13], "gun", 20); lathe((0, 0, 0), Y, P[12:15], "lag", 20); lathe((0, 0, 0), Y, P[14:], "gun", 20)
    for y in (.72, .98, 1.24, 2.60, 2.90, 3.22): K.ring((0, y, 0), Y, .10, .117 if y < 2 else .105, .030, "steel", 20); box((.0, y + .015, .118 if y < 2 else .106), (.045, .034, .020), "steel", .003)
# ------------------------------------------------------------------ running gear, each once: the drawing puts 72 links a side around the wheels
with part("link"):                                           # its middle, on the inner face; outer side is -Z. Pitch .177
    box((0, 0, -.021), (.50, .152, .042), "link", 0); K.prism([(-.050, -.040), (.034, -.040), (.012, -.076), (-.020, -.076)], -.245, .245, "link", K.bone, 0)
    for x in (-.17, .17): box((x, 0, -.012), (.070, .186, .034), "link", 0)
    K.prism([(-.050, 0), (.050, 0), (.018, .085), (-.018, .085)], -.022, .022, "link", K.bone, 0); K.beam((-.252, .088, -.016), (.252, .088, -.016), .024, .024, "steel", bevel=0)
with part("wheel"):                                          # axis X, radius .34
    for s in (1, -1): lathe((.035 * s, 0, 0), (s, 0, 0), [(0, .20), (0, .338), (.128, .338), (.140, .326), (.140, .285)], "rubber", 22); lathe((.035 * s, 0, 0), (s, 0, 0), [(.140, .288), (.086, .258), (.064, .180), (.128, .112), (.150, .092), (.150, 0)] if s > 0 else [(.140, .288), (.09, .20), (.09, 0)], "wheel", 22)
    for a in range(0, 360, 60): t = np.radians(a); K.bolt((.150, .140 * np.cos(t), .140 * np.sin(t)), X, .016, .016, "steel", K.bone, "c"); t += np.pi / 6; K.beam((.118, .125 * np.cos(t), .125 * np.sin(t)), (.118, .262 * np.cos(t), .262 * np.sin(t)), .034, .046, "wheel", up=X, bevel=0)
with part("sprocket"):                                       # the same axis, twelve teeth
    for x in (-.155, .155):
        v = []; n_ = 36
        for i in range(n_): t = i * 2 * np.pi / n_; r_ = .345 if i % 3 == 1 else .292; v.append((r_ * np.cos(t), r_ * np.sin(t)))
        K.prism(v, x - .022, x + .022, "wheel", K.bone, 0)
    lathe((-.150, 0, 0), X, [(0, 0), (0, .20), (.30, .20), (.31, .17), (.335, .15), (.345, .11), (.345, 0)], "wheel", 20)
    for a in range(0, 360, 60): t = np.radians(a); K.bolt((.178, .245 * np.cos(t), .245 * np.sin(t)), X, .015, .014, "steel", K.bone, "c")
with part("fan"):                                            # spins about Z under the wire of the coolers
    lathe((0, 0, -.03), Z, [(0, 0), (0, .075), (.05, .078), (.075, .055), (.080, 0)], "panel", 14)
    for i in range(5):
        t0 = i * 2 * np.pi / 5; f = lambda r_, t, z: (r_ * np.cos(t0 + t), r_ * np.sin(t0 + t), z); q = [f(.070, -.35, .040), f(.070, .35, -.025), f(.205, .37, -.030), f(.352, .30, -.032), f(.360, -.12, .018), f(.300, -.36, .040), f(.200, -.36, .042)]; v = q + [A(p) - [0, 0, .006] for p in q]; m = len(q); K.solid(v, [[0, 1, 2, 6], [6, 2, 3, 5], [5, 3, 4]] + [[m + 6, m + 2, m + 1, m], [m + 5, m + 3, m + 2, m + 6], [m + 4, m + 3, m + 5]] + [[(j + 1) % m, j, m + j, m + (j + 1) % m] for j in range(m)], "steel", K.bone, 0)
with part("mg"):                                             # on the roof; turns and nods about the origin
    cyl((0, 0, -.115), (0, 0, -.02), .034, "steel", 10); box((0, 0, 0), (.095, .10, .085), "steel", .008); box((0, .02, .062), (.085, .56, .100), "gun", .008); box((0, -.02, .122), (.075, .34, .026), "gun", .006); box((0, -.32, .055), (.055, .15, .065), "frame", .006)
    for s in (-.055, .055): K.tube([(s, -.36, .06), (s, -.44, .045), (s, -.45, -.03)], .012, "steel", K.bone, 6)
    lathe((0, .29, .068), Y, [(0, .034), (.30, .034), (.31, .026), (.60, .022), (.61, .032), (.70, .032), (.70, .013), (.62, .012), (.62, 0)], "gun", 12)
    for i in range(5): K.ring((0, .33 + .05 * i, .068), Y, .030, .041, .012, "gun", 12)
    box((-.150, .03, .030), (.17, .28, .20), "ammo", .010); box((-.150, .03, .137), (.18, .29, .018), "ammo", .004); K.tube(spline([(-.13, .05, .14), (-.12, .05, .185), (-.07, .05, .180), (-.035, .05, .125)], 3), .028, "bore", K.bone, 4)
    K.plate([(.06, .20, -.07), (.30, .16, -.07), (.30, .10, .26), (.06, .16, .30)], .010, "plate", "r", gap=0, bevel=.002, out=(0, 0, .1)); K.board([(.06, .20, -.07), (.30, .16, -.07), (.30, .10, .26), (.06, .16, .30)], -.002, 0, "plate", "r", (0, 0, .1))

tri = lambda f: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if f(p))
print("[tank] parts", len(K.parts), "tris", K.tri_count(), {b: tri(lambda p: p["w"] == b) for b in AT}, {z: tri(lambda p: p["zone"] == z) for z in ZONES})
work = bu.args()[0]; os.makedirs(work, exist_ok=True); o = K.finish("tank", list(AT), mirror_bone=lambda b: b, margin=.0011, uv_scale={"core": .22, "frame": .75, "panel": .8, "bore": .8, "wire": .5, "hot": 1.0, "glass": .3, "lamp": 1.4, "link": 1.5, "wheel": 1.0, "rubber": .7, "gun": 1.3, "lag": 1.2, "safe": 1.6, "rust": 1.2, "tag": 1.6, "hose": .7, "cloth": .8, "wood": .8, "steel": .8})
save_npz(o, f"{work}/tank.npz", ZONES); bpy.ops.wm.save_as_mainfile(filepath=f"{work}/tank.blend")
