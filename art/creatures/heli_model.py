"""Transport helicopter: dark, unmarked, our own generic design. Twin engines, skids, both cabin doors slid open with the lights on, rope booms, a door gun on each side, searchlight.
  blender -b --factory-startup -P art/creatures/heli_model.py -- <work folder> [clay.png]      (no GPU needed)
The hull is a smooth lofted shell; windows and doors are cut into it, so the frames have real depth and you look into a cabin. Writes <work>/heli.npz and heli.blend.
Bones only separate the meshes: body, rotor (built at y = ROTOR), tail (built at y = TAIL); heli_export.py moves them to their sockets."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hard import *
from mathutils import Euler

ZONES = ["skin", "cabin", "frame", "steel", "rubber", "hose", "glass", "lamp", "accent", "gun", "seat", "crew", "panel", "blade", "duct", "blur"]
K = Kit(ZONES); A = np.array; B = "body"; ROTOR, TAIL = 24.0, 40.0


# ------------------------------------------------------------------ smooth bodies: a table of cross sections (y, half width, bottom, widest height, top, roundness above, below)
class Body:
    def __init__(s, table): d = spline(table, 40); s.t = d[np.argsort(d[:, 0])]
    def at(s, y): return [np.interp(y, s.t[:, 0], s.t[:, i]) for i in range(1, 7)]
    def level(s, P):
        """0 on the surface, negative inside."""
        P = np.atleast_2d(P); w, zb, zc, zt, nt, nb = s.at(P[:, 1]); up = P[:, 2] > zc; h = np.where(up, zt - zc, zc - zb); n = np.where(up, nt, nb); return ((np.abs(P[:, 0]) / w)**n + (np.abs(P[:, 2] - zc) / h)**n + 1e-12)**(1 / n) - 1
    def normal(s, P):
        P = np.atleast_2d(np.asarray(P, float)); e = 2e-3; g = np.stack([(s.level(P + d) - s.level(P - d)) for d in np.eye(3) * e], 1); g[P[:, 1] > s.t[-1, 0] - .004] = (0, 1, 0); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
    def ring(s, y, half=14, d=0.0):
        t = np.arange(2 * half) * np.pi / half; w, zb, zc, zt, nt, nb = s.at(y); c, q = np.cos(t), np.sin(t); up = c >= -1e-9; n = np.where(up, nt, nb); h = np.where(up, zt - zc, zc - zb); p = np.column_stack([w * np.sign(q) * np.abs(q)**(2 / n), np.full(2 * half, y), zc + h * np.sign(c) * np.abs(c)**(2 / n)]); p[np.abs(p[:, 0]) < 1e-6, 0] = 0
        if d: nn = s.normal(p); nn[p[:, 0] == 0, 0] = 0; p = p + nn * d
        return p
    def solid(s, ys, half=14, d=0.0):
        r = [s.ring(y, half, d) for y in ys]; n = 2 * half; f = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(len(r) - 1) for j in range(n)]; f += [list(range(n)), list(range((len(r) - 1) * n, len(r) * n))[::-1]]; return closed(np.vstack(r), f)


def closed(v, f):
    """Mesh object with outward normals."""
    o = bu.mesh("tmp", v, f); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); return o


def rounded(poly, r, n=4):
    """Polygon with round corners; r may be one radius or a list."""
    p = A(poly, float); out = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]; u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); q = r[i] if np.ndim(r) else r; ha = np.arccos(np.clip(u @ w, -1, 1)) / 2; k = q / np.tan(ha); s0, s1 = b + u * k, b + w * k; m = b + (u + w) / np.linalg.norm(u + w) * q / np.sin(ha); a0, a1 = np.arctan2(*(s0 - m)[::-1]), np.arctan2(*(s1 - m)[::-1]); d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        out += [m + q * A([np.cos(a0 + d * t), np.sin(a0 + d * t)]) for t in np.linspace(0, 1, n + 1)]
    return A(out)


def prism_obj(poly, lo, hi, axis="x"):
    p = A(poly); n = len(p); mk = {"x": lambda u: np.column_stack([np.full(n, u), p]), "y": lambda u: np.column_stack([p[:, 0], np.full(n, u), p[:, 1]]), "z": lambda u: np.column_stack([p, np.full(n, u)])}[axis]
    return closed(np.vstack([mk(lo), mk(hi)]), [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


def boolean(o, cutters, op='DIFFERENCE'):
    for c in cutters: m = o.modifiers.new("b", 'BOOLEAN'); m.object = c; m.operation = op; m.solver = 'EXACT'
    bu.apply_mods(o); return o


def take(o, body, zones, keep=lambda c, n: True, side="r", drop=(), open_ends=()):
    """Turns a cut shell into kit parts. zones = (outside, inside, edges); None leaves faces out. Only the right half is kept, the kit mirrors it."""
    me = o.data; V = bu.verts(o); parts = {}
    C = A([p.center[:] for p in me.polygons]); N = A([p.normal[:] for p in me.polygons]); ref = body.normal(C); dt = (N * ref).sum(1)
    for i, p in enumerate(me.polygons):
        if C[i, 0] < 1e-5 or not keep(C[i], N[i]) or any(abs(C[i, 1] - y) < .004 and abs(N[i, 1]) > .8 for y in open_ends): continue
        k = 0 if dt[i] > .72 else 1 if dt[i] < -.72 or (abs(N[i, 1]) > .95 and body.level(C[i:i + 1])[0] < -.03) else 2
        if zones[k]: parts.setdefault(k, []).append(list(p.vertices))
    for k, F in parts.items(): u = sorted({i for f in F for i in f}); ix = {a: b for b, a in enumerate(u)}; K.parts.append(dict(v=V[u].astype(float), f=[[ix[i] for i in f] for f in F], zone=zones[k], w=B, side=side, smooth=None, group=None, nf=body.normal if k < 2 else None))
    bpy.data.objects.remove(o)


# ------------------------------------------------------------------ hull
HULL = Body([(5.080, .004, 1.197, 1.20, 1.203, 2.0, 2.0), (5.067, .139, 1.113, 1.20, 1.302, 2.0, 2.0), (5.015, .300, 1.013, 1.20, 1.420, 2.0, 2.05), (4.920, .459, .910, 1.20, 1.532, 2.0, 2.15), (4.765, .612, .815, 1.20, 1.638, 2.1, 2.35), (4.48, .780, .728, 1.21, 1.750, 2.2, 2.6), (4.12, .91, .665, 1.24, 1.89, 2.3, 2.9), (3.72, 1.00, .635, 1.29, 2.15, 2.5, 3.2), (3.28, 1.055, .622, 1.34, 2.44, 2.8, 3.6), (2.80, 1.08, .62, 1.38, 2.61, 3.3, 4.0), (2.20, 1.09, .62, 1.40, 2.66, 3.9, 4.2), (1.20, 1.09, .62, 1.40, 2.67, 4.2, 4.2), (0, 1.09, .62, 1.40, 2.67, 4.2, 4.2), (-1.20, 1.09, .62, 1.40, 2.67, 4.2, 4.2), (-1.90, 1.075, .66, 1.42, 2.66, 4.0, 3.8), (-2.50, .96, .90, 1.56, 2.62, 3.4, 3.1), (-3.05, .74, 1.27, 1.76, 2.56, 2.8, 2.6), (-3.60, .52, 1.60, 1.95, 2.50, 2.4, 2.3), (-4.20, .385, 1.80, 2.06, 2.46, 2.2, 2.2), (-5.00, .300, 1.945, 2.15, 2.435, 2.1, 2.1), (-5.80, .225, 2.065, 2.23, 2.425, 2.1, 2.1), (-6.42, .160, 2.16, 2.28, 2.41, 2.0, 2.0)])
YS = [5.0795, 5.074, 5.055, 5.01, 4.93, 4.80, 4.62, 4.40, 4.16, 3.92, 3.68, 3.44, 3.20, 2.96, 2.68, 2.30, 1.70, .9, 0, -.9, -1.55, -1.95, -2.25, -2.55, -2.86, -3.10]
DOOR = rounded([(-.16, .86), (1.76, .86), (1.76, 2.34), (-.16, 2.34)], .13, 5); SIDE = rounded([(2.24, 1.42), (3.82, 1.42), (3.10, 2.28), (2.24, 2.28)], [.09, .10, .16, .09], 4)
SCREEN = rounded([(.050, 1.86), (.60, 1.78), (.90, 1.70), (.845, 2.10), (.66, 2.40), (.050, 2.47)], [.05, .3, .07, .3, .12, .05], 3); CHIN = rounded([(.17, .87), (.44, .85), (.60, 1.02), (.50, 1.13), (.17, 1.13)], .05, 3); ROOF = rounded([(.14, 2.42), (.62, 2.42), (.54, 2.86), (.14, 2.88)], .06, 3)
flip = lambda p: A(p) * [-1, 1]
CUT = [prism_obj(DOOR, -2, 2), prism_obj(SIDE, -2, 2)] + [prism_obj(q, 3.0, 5.4, "y") for q in (SCREEN, flip(SCREEN))] + [prism_obj(q, 4.2, 5.4, "y") for q in (CHIN, flip(CHIN))] + [prism_obj(q, 2.45, 2.9, "z") for q in (ROOF, flip(ROOF))]
shell = HULL.solid(YS); cavity = HULL.solid([4.86, 4.62, 4.40, 4.16, 3.92, 3.68, 3.44, 3.20, 2.96, 2.68, 2.30, 1.70, .9, 0, -.62], 14, -.038)
boolean(shell, [cavity]); boolean(shell, CUT); take(shell, HULL, ("skin", "cabin", "frame"), open_ends=(-3.10,))
for c in CUT[1:]: p = HULL.solid(YS[3:18], 14, -.010); boolean(p, [c], 'INTERSECT'); take(p, HULL, ("glass", None, None))      # panes sit 1 cm inside
# the slid-back door: a panel riding outside the hull, with its own window
DY = -1.955; panel = boolean(HULL.solid(YS[14:], 14, .058), [HULL.solid([y + (.2 if i == 0 else -.2 if y == YS[-1] else 0) for i, y in enumerate(YS[14:])], 14, .022)]); boolean(panel, [prism_obj(A(DOOR) + [DY, 0], -2, 2)], 'INTERSECT'); WIN = rounded([(-1.72, 1.44), (-.60, 1.44), (-.60, 2.10), (-1.72, 2.10)], .10, 4); boolean(panel, [prism_obj(WIN, -2, 2)]); take(panel, HULL, ("skin", None, "frame"))
p = HULL.solid(YS[14:], 14, .042); boolean(p, [prism_obj(WIN, -2, 2)], 'INTERSECT'); take(p, HULL, ("glass", None, None))


def on_hull(y, z, d=0.0):
    """Point on the right side of the hull at (y, z), moved outwards by d."""
    w, zb, zc, zt, nt, nb = HULL.at(y); up = z > zc; h = zt - zc if up else zc - zb; n = nt if up else nb; x = w * max(0, 1 - (abs(z - zc) / h)**n)**(1 / n); p = A([x, y, z]); return p + HULL.normal(p)[0] * d


def strip(pts, w, t, zone, d=0.0, bevel=.003, side="r"):
    """Flat bar lying on the hull along (y, z) points: w high, t thick."""
    secs = []
    for y, z in pts: a, b = on_hull(y, z - w / 2, d), on_hull(y, z + w / 2, d); n = HULL.normal(on_hull(y, z))[0] * t; secs.append([a, b, b + n, a + n])
    K.loft(secs, zone, B, bevel, side)


strip([(y, 2.405) for y in (1.80, 1.0, 0, -1.0, -1.7, -2.14)], .045, .050, "frame"); strip([(y, .835) for y in (1.80, 1.0, 0, -1.0, -1.7, -2.14)], .036, .046, "frame")      # rails
for y in (-1.80, -.36): K.box(on_hull(y, 2.36, .064), (.030, .12, .06), "steel", B, .006, side="r")
K.box(on_hull(-.30, 1.32, .072), (.022, .17, .034), "frame", B, .006, side="r"); K.box(on_hull(2.36, 1.30, .012), (.026, .15, .034), "frame", B, .006, side="r"); K.box(on_hull(1.93, 1.55, .020), (.030, .030, .34), "frame", B, .008, side="r")
K.tube([on_hull(-.06, 2.43, .02) + [0, 0, .02], on_hull(-.06, 2.43, .02) + [.05, 0, .05], on_hull(1.66, 2.43, .02) + [.05, 0, .05], on_hull(1.66, 2.43, .02) + [0, 0, .02]], .012, "steel", B, 6, side="r")      # hand rail above the door

# ------------------------------------------------------------------ cabin and cockpit
fl = lambda y: on_hull(y, .80, -.050)[0]
K.loft([[(-fl(y), y, .80), (fl(y), y, .80), (fl(y), y, .862), (-fl(y), y, .862)] for y in (-.62, .6, 1.8, 2.8, 3.62)], "duct", B, .004)
for x in (.22, .60): K.box((x, .56, .866), (.030, 2.28, .010), "steel", B, .002, side="r", open=(0,))
r = HULL.ring(-.60, 14, -.040); K.solid(np.vstack([r, r + [0, -.03, 0]]), [list(range(28)), list(range(28, 56))], "cabin", B, 0, open=(1,))
# bench of four canvas seats with belts
K.box((0, -.40, 1.215), (1.70, .40, .050), "seat", B, .016); K.box((0, -.555, 1.60), (1.70, .045, .66), "seat", B, .016, rot=rotm("X", 6)); K.tube([(.86, -.19, 1.20), (.86, -.20, .87)], .015, "steel", B, 6, side="r"); K.tube([(.30, -.19, 1.20), (.30, -.20, .87)], .015, "steel", B, 6, side="r"); K.tube([(-.88, -.195, 1.20), (.88, -.195, 1.20)], .018, "steel", B, 6)
for x in (.21, .63):
    for u in (-.10, .10): K.box((x + u, -.517, 1.62), (.042, .012, .58), "hose", B, .003, rot=rotm("X", 6), side="r"); K.box((x + u, -.40, 1.243), (.042, .30, .008), "hose", B, .002, side="r")
    K.box((x, -.505, 1.36), (.06, .022, .06), "steel", B, .006, side="r")
K.box((.70, -.565, 2.12), (.34, .07, .22), "accent", B, .014, side="r"); K.box((0, -.565, 2.16), (.50, .06, .26), "panel", B, .012)                                         # first aid bags, a radio box
K.tube(spline([(.32, .1, 2.60), (.34, .8, 2.605), (.32, 1.5, 2.60)], 3), .016, "hose", B, 6, side="r"); K.tube(spline([(.55, -.55, 2.50), (.56, .4, 2.53), (.55, 1.9, 2.52)], 3), .020, "steel", B, 6, side="r")
for y in (.10, 1.30): K.box((0, y, 2.612), (.34, .11, .026), "frame", B, .006); K.box((0, y, 2.597), (.29, .075, .012), "lamp", B, .003)
# cockpit: seats, crew, panel with screens, console
for s_ in (1,):
    x = .455; K.box((x, 2.62, 1.12), (.47, .46, .11), "seat", B, .03, side="r"); K.box((x, 2.335, 1.52), (.47, .10, .78), "seat", B, .03, rot=rotm("X", 9), side="r"); K.box((x, 2.262, 1.95), (.26, .08, .17), "seat", B, .025, rot=rotm("X", 9), side="r"); K.box((x, 2.55, .96), (.36, .40, .20), "frame", B, .02, side="r"); K.box((x + .265, 2.42, 1.42), (.030, .34, .50), "panel", B, .012, side="r")
    # pilot: torso, vest, arms to the stick and lever, thighs, helmet with visor and boom microphone
    e = lambda cx, cy, cz, a, b, n=10: [(cx + a * np.cos(t), cy + b * np.sin(t), cz) for t in np.arange(n) * 2 * np.pi / n]
    K.loft([e(x, 2.55, 1.17, .175, .145), e(x, 2.53, 1.36, .165, .130), e(x, 2.51, 1.58, .200, .145), e(x, 2.48, 1.72, .205, .120), e(x, 2.465, 1.79, .095, .075), e(x, 2.475, 1.88, .058, .062)], "crew", B, 0, side="r", smooth=True)
    K.loft([e(x, 2.565, 1.33, .172, .150), e(x, 2.545, 1.56, .190, .160), e(x, 2.51, 1.69, .150, .140)], "panel", B, 0, side="r", smooth=True)
    for u, hx, hy, hz in ((.20, .10, 2.98, 1.42), (-.20, -.26, 2.74, 1.22)): K.tube(spline([(x + u, 2.48, 1.70), (x + u * 1.28, 2.60, 1.46), (x + hx, hy - .06, hz), (x + hx, hy + .04, hz + .01)], 2), [.058, .062, .056, .050, .042, .036, .040], "crew", B, 7, side="r")
    for u in (.10, -.10): K.tube(spline([(x + u, 2.55, 1.21), (x + u * 1.5, 2.98, 1.27), (x + u * 1.4, 3.24, .98), (x + u * 1.3, 3.40, .90)], 2), [.088, .086, .078, .066, .056, .050, .046], "crew", B, 7, side="r")
    K.lathe((x, 2.505, 1.865), (0, .05, 1), [(0, .070), (.035, .112), (.09, .134), (.15, .136), (.21, .112), (.25, .066), (.262, 0)], "crew", B, 12, side="r"); K.lathe((x, 2.545, 1.905), (0, .05, 1), [(0, .080), (.030, .108), (.075, .112), (.105, .098), (.112, 0)], "glass", B, 12, side="r"); K.cyl((x + .118, 2.50, 1.945), (x + .150, 2.50, 1.945), .046, "rubber", B, 8, .006, side="r"); K.cyl((x - .118, 2.50, 1.945), (x - .150, 2.50, 1.945), .046, "rubber", B, 8, .006, side="r")
    K.tube(spline([(x + .02, 2.92, .90), (x + .03, 2.90, 1.15), (x + .09, 3.00, 1.40), (x + .10, 2.98, 1.50)], 2), .013, "rubber", B, 6, side="r")
K.prism([(3.50, .86), (3.72, .86), (3.80, 1.52), (3.66, 1.60), (3.56, 1.56)], -.70, .70, "panel", B, .012); K.prism([(3.38, 1.655), (3.92, 1.60), (3.92, 1.575), (3.40, 1.625)], -.76, .76, "rubber", B, .008)
nrm = A([0, -1, .10]); nrm /= np.linalg.norm(nrm)
for x, w in ((.115, .19), (.345, .23), (.590, .19)): K.box((x, 3.548, 1.475), (w, .016, .155), "frame", B, .004, side="r", rot=rotm("X", -4)); K.box((x, 3.540, 1.475), (w - .030, .010, .128), "lamp", B, 0, side="r", rot=rotm("X", -4))
K.box((0, 2.95, 1.02), (.24, 1.15, .34), "panel", B, .015); K.box((0, 3.05, 1.196), (.19, .70, .012), "lamp", B, .002); K.box((0, 2.42, 1.22), (.10, .09, .06), "frame", B, .01); K.box((0, 2.72, 2.575), (.26, .60, .06), "panel", B, .012); K.box((0, 2.72, 2.543), (.20, .50, .010), "lamp", B, .002)

# ------------------------------------------------------------------ door gun: six barrels on a swing arm, ammunition can, flexible chute
gz, gy = 1.47, .20; ax = A([np.cos(np.radians(7)), 0, -np.sin(np.radians(7))]); g0 = A([.80, gy, gz + .075]); G = lambda d, y=0.0, z=0.0: g0 + ax * d + A([0, y, 0]) + A([ax[2] * -1, 0, ax[0]]) * z
K.cyl((.93, gy, .86), (.93, gy, 1.34), .034, "frame", B, 10, .004, side="r"); K.cyl((.93, gy, .86), (.93, gy, .90), .085, "frame", B, 10, .006, side="r"); K.tube([(.93, gy, 1.30), (1.02, gy, 1.36), G(.24, 0, -.10)], .026, "frame", B, 8, side="r"); K.box(G(.24, 0, -.095), (.17, .11, .030), "steel", B, .006, side="r", rot=rotm("Y", 7))
K.cyl(G(.02), G(.13), .058, "frame", B, 10, .006, side="r"); K.cyl(G(.13), G(.40), .072, "gun", B, 12, .006, side="r"); K.box(G(.25, .085, .010), (.20, .075, .085), "gun", B, .010, side="r", rot=rotm("Y", 7)); K.cyl(G(.10, -.030, .085), G(.30, -.030, .085), .034, "frame", B, 8, .004, side="r"); K.cyl(G(.40), G(.45), .060, "steel", B, 10, 0, side="r")
for k in range(6): a = k * np.pi / 3; K.cyl(G(.44, .040 * np.cos(a), .040 * np.sin(a)), G(1.10, .040 * np.cos(a), .040 * np.sin(a)), .0125, "gun", B, 5, 0, side="r")
K.cyl(G(.44), G(1.04), .012, "frame", B, 5, 0, side="r")
for d in (.66, .90): K.cyl(G(d), G(d + .026), .058, "steel", B, 10, 0, side="r")
K.lathe(G(1.02), ax, [(0, .053), (.010, .062), (.10, .062), (.105, .055), (.105, .050), (.03, .050), (.03, 0)], "gun", B, 12, side="r")
for u in (.055, -.055): K.tube([G(.03, u, .0), G(-.05, u, .02), G(-.07, u, -.03), G(-.06, u, -.10)], .013, "rubber", B, 6, side="r")
CH = spline([G(.25, .125, .01), G(.24, .19, -.02), (.92, .46, 1.36), (.80, .52, 1.16), (.68, .30, 1.13), (.62, .06, 1.10)], 3); K.tube(CH, .050, "steel", B, 4, side="r")                 # its ribs are painted
K.box((.58, .02, .99), (.30, .44, .24), "accent", B, .012, side="r"); K.box((.58, .02, 1.115), (.31, .45, .020), "frame", B, .006, side="r")

# ------------------------------------------------------------------ rope booms above the doors
K.box((.93, .90, 2.575), (.52, .085, .055), "frame", B, .008, side="r", rot=rotm("Y", 9)); K.box((.74, .90, 2.640), (.16, .20, .030), "frame", B, .008, side="r", rot=rotm("Y", 7)); K.tube([(.86, 1.10, 2.60), (1.14, .925, 2.535)], .014, "steel", B, 6, side="r"); K.tube([(.86, .70, 2.60), (1.14, .875, 2.535)], .014, "steel", B, 6, side="r")
K.cyl((1.15, .845, 2.535), (1.15, .955, 2.535), .040, "steel", B, 9, 0, side="r"); th = np.linspace(-.3, np.pi * 2 - 1.3, 8); K.tube([(1.15, .90 + .034 * np.sin(t), 2.480 + .034 * np.cos(t)) for t in th], .010, "steel", B, 6, side="r")

# ------------------------------------------------------------------ engine deck: cowling, two intakes, two exhausts, mast
COWL = Body([(1.86, .05, 2.52, 2.56, 2.60, 2.0, 2.0), (1.72, .26, 2.50, 2.56, 2.72, 2.2, 2.0), (1.40, .46, 2.45, 2.56, 2.89, 2.5, 2.0), (.90, .62, 2.40, 2.56, 3.05, 2.8, 2.0), (.20, .72, 2.40, 2.56, 3.15, 3.0, 2.0), (-.70, .75, 2.40, 2.56, 3.18, 3.0, 2.0), (-1.60, .70, 2.40, 2.56, 3.12, 2.9, 2.0), (-2.40, .53, 2.35, 2.54, 2.97, 2.6, 2.0), (-3.05, .33, 2.30, 2.50, 2.77, 2.3, 2.0), (-3.60, .12, 2.28, 2.42, 2.57, 2.0, 2.0)])
take(COWL.solid([1.85, 1.78, 1.66, 1.45, 1.15, .75, .20, -.50, -1.20, -1.85, -2.40, -2.85, -3.25, -3.55], 12), COWL, ("skin", None, None), keep=lambda c, n: c[2] > 2.52)
def dee(y, x0, x1, z0, z1, n=5): t = np.linspace(-np.pi / 2, np.pi / 2, n + 2); m = (z0 + z1) / 2; return [(x0, y, z0)] + [(x0 + (x1 - x0) * (.35 + .65 * np.cos(a)), y, m + (z1 - z0) / 2 * np.sin(a)) for a in t] + [(x0, y, z1)]
K.loft([dee(1.12, .50, .90, 2.625, 2.995), dee(1.02, .50, .925, 2.60, 3.02), dee(.55, .48, .925, 2.59, 3.05), dee(0, .46, .88, 2.58, 3.06), dee(-.55, .44, .76, 2.58, 3.02)], "skin", B, .006, side="r", open=(4 * 9, 4 * 9 + 1)); K.loft([dee(1.122, .53, .865, 2.660, 2.960), dee(.86, .53, .84, 2.68, 2.945)], "duct", B, 0, side="r")
for x in np.linspace(.56, .82, 5): K.box((x, 1.128, 2.81), (.008, .012, .27 - .5 * abs(x - .66)), "steel", B, 0, side="r")
for z in (2.72, 2.81, 2.90): K.box((.69, 1.128, z), (.29, .010, .008), "steel", B, 0, side="r")
ex, ed = A([.55, -1.86, 2.88]), A([.50, -.80, .33]); K.lathe(ex, ed, [(.05, .190), (.10, .178), (.10, .160), (.42, .150), (.52, .158), (.52, .146), (.05, .135), (.05, 0)], "steel", B, 14, side="r"); K.lathe(ex, ed, [(-.14, .225), (.05, .215), (.062, .190)], "skin", B, 14, side="r")
FAIR = Body([(.95, .03, 2.9, 3.0, 3.05, 2, 2), (.80, .16, 2.9, 3.0, 3.18, 2.1, 2), (.45, .26, 2.9, 3.0, 3.34, 2.4, 2), (0, .30, 2.9, 3.0, 3.40, 2.6, 2), (-.50, .27, 2.9, 3.0, 3.36, 2.4, 2), (-1.05, .16, 2.9, 3.0, 3.24, 2.1, 2), (-1.45, .04, 2.9, 3.0, 3.10, 2, 2)])
take(FAIR.solid([.94, .86, .70, .45, .15, -.20, -.55, -.90, -1.20, -1.42], 8), FAIR, ("skin", None, None), keep=lambda c, n: c[2] > 3.03)
K.lathe((0, 0, 3.36), (0, 0, 1), [(0, .20), (.030, .20), (.045, .16), (.060, .105), (.42, .068), (.42, 0)], "steel", B, 14); K.lathe((0, 0, 3.47), (0, 0, 1), [(0, .10), (0, .225), (.022, .235), (.050, .235), (.060, .20), (.075, .10)], "frame", B, 14)
for a in (40, 160, 280): u = A([np.cos(np.radians(a)), np.sin(np.radians(a)), 0]); K.cyl(u * .20 + [0, 0, 3.34], u * .20 + [0, 0, 3.48], .014, "steel", B, 6, 0)
K.lathe((0, -2.05, 3.03), (0, 0, 1), [(0, .055), (.05, .050), (.07, .030), (.075, 0)], "accent", B, 10); K.prism([(-.95, 3.10), (-1.10, 3.10), (-1.16, 3.36), (-1.11, 3.36)], -.006, .006, "frame", B, 0)
for x, y, z in ((.52, -.15, 3.10), (.52, -.95, 3.10), (.45, -1.65, 3.05)): K.box((x, y, z - .010), (.05, .11, .045), "frame", B, .008, side="r", rot=rotm("Y", 35))

# ------------------------------------------------------------------ tail boom, fin, stabilizer, tail skid
take(HULL.solid([-3.10, -3.40, -3.75, -4.15, -4.60, -5.10, -5.60, -6.05, -6.36, -6.42], 9), HULL, ("skin", None, "skin"), open_ends=(-3.10,))
rg = lambda y, d: [tuple(q) for q in HULL.ring(y, 14, d)]; K.loft([rg(-3.13, .000), rg(-3.125, .011), rg(-3.075, .011), rg(-3.07, .000)], "frame", B, 0, caps=False)
def foil(p0, c, th, up=A([0, 0, 1]), n=5):
    """Airfoil section: leading edge p0, chord vector c, thickness ratio th, thickness direction up."""
    x = A([0, .035, .16, .40, .75, 1.0]); y = 5 * th * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1015 * x**4); p0, c = A(p0, float), A(c, float); L = np.linalg.norm(c); return [p0 + c * a + up * b * L for a, b in zip(x, y)] + [p0 + c * a - up * b * L for a, b in zip(x[-2:0:-1], y[-2:0:-1])]
X = A([1.0, 0, 0]); K.loft([foil((0, -5.50, 2.30), (0, -.92, .02), .15, X), foil((0, -5.62, 2.55), (0, -.84, .0), .15, X), foil((0, -6.02, 3.36), (0, -.60, 0), .16, X), foil((0, -6.26, 3.86), (0, -.46, 0), .13, X), foil((0, -6.32, 3.93), (0, -.36, 0), .07, X)], "skin", B, 0, smooth=True)
K.loft([foil((0, -5.72, 2.24), (0, -.66, 0), .13, X), foil((0, -5.98, 1.86), (0, -.42, 0), .13, X), foil((0, -6.03, 1.82), (0, -.32, 0), .06, X)], "skin", B, 0, smooth=True); K.tube(spline([(0, -5.95, 1.90), (0, -6.18, 1.72), (0, -6.42, 1.66), (0, -6.62, 1.70)], 3), .018, "steel", B, 6)
K.lathe((-.13, -6.30, 3.45), (1, 0, 0), [(0, 0), (.010, .070), (.05, .100), (.17, .105), (.225, .075), (.24, .040), (.31, .034), (.31, 0)], "frame", B, 12); K.tube([(0, -5.30, 2.45), (0, -5.62, 2.58)], .045, "skin", B, 8)
K.loft([foil((0, -4.86, 2.20), (0, -.46, -.01), .14), foil((.80, -4.90, 2.20), (0, -.42, -.01), .13), foil((1.12, -4.92, 2.20), (0, -.40, -.01), .12)], "skin", B, 0, side="r", smooth=True, open=(10,)); K.loft([foil((1.135, -5.02, 1.90), (0, -.42, 0), .07, X), foil((1.135, -4.82, 2.16), (0, -.58, 0), .07, X), foil((1.135, -4.84, 2.26), (0, -.58, 0), .07, X), foil((1.135, -5.10, 2.62), (0, -.42, 0), .07, X)], "skin", B, 0, side="r", smooth=True)
K.lathe((1.150, -4.98, 2.20), (1, .15, 0), [(-.02, .030), (.012, .030), (.035, .022), (.045, 0)], "lamp", B, 8, side="r"); K.lathe((0, -6.66, 3.62), (0, -1, 0), [(-.03, .022), (.012, .022), (.030, .014), (.036, 0)], "lamp", B, 8)
K.tube(spline([(.10, -3.3, 2.50), (.09, -4.2, 2.475), (.07, -5.2, 2.455)], 3), .016, "frame", B, 6); K.prism([(-3.95, 2.45), (-4.22, 2.45), (-4.30, 2.76), (-4.16, 2.76)], -.007, .007, "frame", B, .002); K.prism([(-3.60, 1.63), (-3.90, 1.74), (-4.02, 1.46), (-3.90, 1.44)], -.007, .007, "frame", B, .002)

# ------------------------------------------------------------------ skids
for y in (-1.02, 2.06):
    w = on_hull(y, .80)[0]; pts = spline([(0, y, .645), (.50, y, .640), (w * .93, y, .60), (1.08, y, .32), (1.150, y, .075)], 2); K.tube(pts, .040, "frame", B, 7, side="r", caps=False); K.box((.50, y, .638), (.16, .16, .055), "steel", B, .010, side="r"); K.cyl((1.150, y - .10, .058), (1.150, y + .10, .058), .062, "frame", B, 9, 0, side="r")
K.tube(spline([(1.150, 3.30, .355), (1.150, 3.245, .265), (1.150, 3.16, .185), (1.150, 3.04, .115), (1.150, 2.88, .072), (1.150, 2.60, .057), (1.150, 0.5, .057), (1.150, -1.70, .057), (1.150, -1.98, .060), (1.150, -2.08, .085)], 1), .046, "frame", B, 7, side="r"); K.box((1.150, .45, .016), (.050, 3.10, .020), "steel", B, .005, side="r")
K.tube([(1.02, .12, .435), (1.13, .16, .43), (1.13, 1.52, .43), (1.02, 1.56, .435)], .022, "frame", B, 6, side="r"); K.box((1.13, .84, .452), (.085, 1.30, .012), "rubber", B, .003, side="r")
for y in (.18, 1.50): K.tube([on_hull(y, .72, -.02), (1.10, y, .43)], .018, "frame", B, 6, side="r")

# ------------------------------------------------------------------ nose and belly equipment: searchlight, sensor ball, wipers, pitot tubes, antennas, hook, landing light
K.cyl((.34, 4.26, .70), (.34, 4.26, .575), .075, "frame", B, 12, .006); K.box((.34 + .155, 4.26, .47), (.022, .09, .22), "frame", B, .008); K.box((.34 - .155, 4.26, .47), (.022, .09, .22), "frame", B, .008); K.box((.34, 4.26, .575), (.33, .09, .022), "frame", B, .008)
sd = A([0, np.cos(np.radians(50)), -np.sin(np.radians(50))]); sl = A([.34, 4.26, .42]); K.lathe(sl, sd, [(-.17, 0), (-.165, .060), (-.13, .100), (-.02, .132), (.10, .138), (.115, .134), (.115, .118), (.075, .114)], "panel", B, 16); K.lathe(sl, sd, [(.076, .1145), (.082, .07), (.084, 0)], "lamp", B, 16)
for i in range(4): K.lathe(sl, sd, [(-.13 + .030 * i, .098 + .0085 * i), (-.13 + .030 * i, .124 + .0065 * i), (-.12 + .030 * i, .124 + .0065 * i), (-.12 + .030 * i, .100 + .0085 * i)], "frame", B, 14)
K.cyl((-.34, 4.30, .70), (-.34, 4.30, .575), .085, "frame", B, 12, .006); K.lathe((-.34, 4.30, .455), (0, 0, 1), [(-.135, 0), (-.125, .055), (-.085, .108), (-.02, .135), (.05, .128), (.10, .10), (.125, .07)], "panel", B, 14); K.lathe((-.34, 4.30, .455), (.05, .94, -.35), [(.112, .062), (.132, .062), (.136, .054), (.128, .050), (.126, 0)], "glass", B, 12); K.lathe((-.255, 4.30, .455), (.05, .94, -.35), [(.095, .030), (.118, .030), (.114, 0)], "glass", B, 8)
for s_ in (1, -1): K.tube([on_y for on_y in ((.13 * s_, 4.19, 1.905), (.20 * s_, 3.98, 2.035), (.46 * s_, 3.70, 2.195))], .008, "rubber", B, 5)
K.tube([(.40, 4.80, .985), (.43, 4.98, .955), (.435, 5.30, .955)], .012, "steel", B, 6, side="r"); K.prism([(4.30, 1.80), (4.46, 1.72), (4.33, 1.94), (4.29, 1.95)], -.005, .005, "frame", B, 0)
for y, h in ((1.62, .14), (-.15, .12)): K.prism([(y, .63), (y - .16, .63), (y - .20, .63 - h), (y - .12, .63 - h)], -.006, .006, "frame", B, .001)
K.box((0, .55, .60), (.20, .30, .05), "frame", B, .012); K.tube([(0, .62, .59), (0, .62, .51), (0, .55, .465), (0, .49, .50), (0, .50, .535)], .016, "steel", B, 6); K.lathe((0, -1.72, .645), (0, 0, -1), [(-.03, .060), (.012, .060), (.022, .050), (.075, .040), (.092, 0)], "lamp", B, 10); K.lathe((.30, 3.45, .640), (0, .25, -1), [(-.03, .10), (.010, .10), (.016, .088), (.008, 0)], "lamp", B, 12)
K.tube(spline([(.35, 1.98, 2.63), (.36, 1.99, 2.90), (.37, 1.96, 3.22)], 2), .006, "rubber", B, 5); K.lathe((-.40, 2.05, 2.62), (0, 0, 1), [(0, .075), (.020, .075), (.045, .050), (.05, 0)], "panel", B, 10)
for y, z in ((-2.42, 1.10), (-2.62, 1.30)): K.tube([on_hull(y, z, -.02), on_hull(y, z, .05) + [0, -.06, -.02]], .016, "steel", B, 6, side="r")

# ------------------------------------------------------------------ main rotor, origin at the socket. Turns counterclockwise seen from above; blades cone up a little
n0 = len(K.parts); Rb, Rr = 6.45, .92
def spin(pts, k, n=4): a = 2 * np.pi * k / n; c, q = np.cos(a), np.sin(a); p = A(pts, float).reshape(-1, 3); return np.column_stack([p[:, 0] * c - p[:, 1] * q, p[:, 0] * q + p[:, 1] * c, p[:, 2]])
def sec(r, ch, tw, z, sweep=0.0, th=.11):
    x = A([0, .03, .14, .38, .72, 1.0]); y = 5 * th * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1015 * x**4); q = [(a, b * 1.15) for a, b in zip(x, y)] + [(a, -b * .75) for a, b in zip(x[-2:0:-1], y[-2:0:-1])]; c, s_ = np.cos(np.radians(tw)), np.sin(np.radians(tw)); return [(r, (.27 - a) * ch * c - b * ch * s_ - sweep, z + (.27 - a) * ch * s_ + b * ch * c) for a, b in q]
for k in range(4):
    S = [sec(Rr, .26, 9, .020, th=.20), sec(1.12, .30, 9, .022, th=.17), sec(1.40, .42, 8.5, .026), sec(3.0, .42, 6, .052), sec(4.8, .42, 3, .095), sec(5.95, .42, 1.5, .130), sec(6.22, .40, 1, .139, .035), sec(6.42, .27, 1, .146, .10), sec(Rb, .16, 1, .147, .145, .06)]
    K.loft([spin(q, k) for q in S], "blade", "rotor", 0, smooth=True)
    bx_ = lambda x0, x1, y0, y1, z0, z1: spin([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], k); F6 = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    K.solid(bx_(.16, .98, -.075, .075, -.045, .055), F6, "frame", "rotor", .012); K.solid(bx_(.60, 1.12, -.095, .115, .052, .072), F6, "steel", "rotor", .004); K.solid(bx_(.60, 1.12, -.095, .115, -.050, -.032), F6, "steel", "rotor", .004)
    for x in (.70, .94): p = spin([(x, 0, -.065), (x, 0, .090)], k); K.cyl(p[0], p[1], .034, "steel", "rotor", 8, .004)
    p = spin([(.17, -.15, .005), (.40, -.155, .005), (.41, -.155, .005), (.66, -.13, .005)], k); K.cyl(p[0], p[1], .030, "steel", "rotor", 8, .003); K.cyl(p[2], p[3], .016, "steel", "rotor", 6, 0); q = spin([(.66, -.155, .005), (.66, -.06, .005)], k); K.cyl(q[0], q[1], .024, "frame", "rotor", 6, .003)
    p = spin([(.44, .05, -.03), (.42, .20, -.03), (.215, .195, -.275)], k); K.tube(p[:2], .024, "frame", "rotor", 6); K.cyl(p[1], p[2], .013, "steel", "rotor", 6, 0)
K.lathe((0, ROTOR - ROTOR, -.09), (0, 0, 1), [(0, .11), (.02, .20), (.055, .225), (.135, .225), (.165, .19), (.19, .085), (.235, .070), (.25, .050), (.25, 0)], "frame", "rotor", 16); K.lathe((0, 0, -.26), (0, 0, 1), [(0, .10), (0, .232), (.026, .240), (.045, .20), (.055, .10)], "steel", "rotor", 14)
# soft disc of the fast blades: texture tile 0 of rotor_blur
def disc(r0, r1, z0, z1, bone, tile, axis="z", n=40):
    t = np.arange(n) * 2 * np.pi / n; rr = np.linspace(r0, r1, 3); P = [(r * np.cos(a), r * np.sin(a), z0 + (z1 - z0) * i / 2) for i, r in enumerate(rr) for a in t]; P = P if axis == "z" else [(z, x, y) for x, y, z in P]
    K.parts.append(dict(v=A(P, float), f=[[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(2) for j in range(n)], zone="blur", w=bone, side="c", smooth=True, group=None, tile=(tile, r1, axis)))
disc(.95, 6.45, .020, .146, "rotor", 0)
for p in K.parts[n0:]: p["v"] = p["v"] + [0, ROTOR, 0]

# ------------------------------------------------------------------ tail rotor: disc in the plane x = 0 (local), turns about +X, so the top blade moves back
n1 = len(K.parts)
for k in range(4):
    a = k * np.pi / 2 + (.0 if k % 2 == 0 else -.0); c, q = np.cos(a), np.sin(a)
    def at(p): p = A(p, float).reshape(-1, 3); return np.column_stack([p[:, 2], p[:, 0] * c - p[:, 1] * q, p[:, 0] * q + p[:, 1] * c])            # (along the blade, across, axis) -> model
    def ts(r, ch, tw, z): x = A([0, .04, .2, .6, 1.0]); y = 5 * .12 * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1015 * x**4); Q = [(u, v) for u, v in zip(x, y)] + [(u, -v) for u, v in zip(x[-2:0:-1], y[-2:0:-1])]; cc, ss = np.cos(np.radians(tw)), np.sin(np.radians(tw)); return at([(r, (.3 - u) * ch * cc - v * ch * ss, z + (.3 - u) * ch * ss + v * ch * cc) for u, v in Q])
    K.loft([ts(.20, .11, 12, .03), ts(.30, .16, 12, .03), ts(.98, .155, 6, .03), ts(1.05, .11, 5, .03)], "blade", "tail", 0, smooth=True); p = at([(.05, 0, .03), (.27, 0, .03)]); K.cyl(p[0], p[1], .030, "steel", "tail", 8, .003); p = at([(.20, .055, .035), (.075, .055, .10)]); K.cyl(p[0], p[1], .008, "steel", "tail", 5, 0)
K.lathe((-.03, 0, 0), (1, 0, 0), [(0, .040), (0, .080), (.09, .080), (.10, .045), (.13, .040), (.13, .085), (.145, .085), (.150, .035), (.18, .030), (.18, 0)], "frame", "tail", 12); disc(.20, 1.05, .03, .03, "tail", 1, "x", 28)
for p in K.parts[n1:]: p["v"] = p["v"] + [0, TAIL, 0]

print("[heli] parts", len(K.parts), "tris", K.tri_count(), {z: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if p["zone"] == z) for z in ZONES})
work = bu.args()[0]; os.makedirs(work, exist_ok=True); o = K.finish("heli", ["body", "rotor", "tail"], mirror_bone=lambda b: b, margin=.0010, uv_scale={"cabin": .62, "seat": .62, "crew": .62, "blade": .55, "glass": .25, "blur": .02, "gun": 1.5, "steel": 1.2, "lamp": 1.3, "duct": .55})
# exact normals for the smooth bodies: no dent at the center seam or around the windows
me = o.data; nl = len(me.loops); nr = np.empty(nl * 3, np.float32); me.loops.foreach_get("normal", nr); nr = nr.reshape(-1, 3).copy(); vi = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", vi); V = bu.verts(o); part = np.empty(len(me.polygons), np.int32); me.attributes["part"].data.foreach_get("value", part)
for i, p in enumerate(K.parts):
    if p.get("nf") is None: continue
    for f in np.nonzero(part == i)[0]:
        q = me.polygons[f]; ix = np.arange(q.loop_start, q.loop_start + q.loop_total); r = p["nf"](V[vi[ix]]); s_ = np.sign(r.mean(0) @ A(q.normal[:])); nr[ix] = r * s_
me.normals_split_custom_set(nr.tolist()); me.update()
# texture tiles of the blur discs lie flat in their plane
uv = me.uv_layers["UVMap"].data
for i, p in enumerate(K.parts):
    if "tile" not in p: continue
    t, R, axis = p["tile"]; off = {"rotor": ROTOR, "tail": TAIL}[p["w"]]
    for f in np.nonzero(part == i)[0]:
        for l in me.polygons[f].loop_indices: v = V[vi[l]]; a, b = (v[0], v[1] - off) if axis == "z" else (v[1] - off, v[2]); uv[l].uv = ((a / R * .49 + .5 + t % 2) / 2, (b / R * .49 + .5 + t // 2) / 2)
save_npz(o, f"{work}/heli.npz", ZONES); bpy.ops.wm.save_as_mainfile(filepath=f"{work}/heli.blend")
