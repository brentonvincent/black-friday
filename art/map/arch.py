"""The building: floors, walls, roof, columns, doors, glass. Turns the walls of layout.py into meshes (data/mesh/arch_*.bfm) and places everything in the Store.
build(store, write) is called by art/map/build.py. write=False only places instances and keeps the meshes that exist. Outside (facade, ground, street) is in arch_out.py, what stands there in arch_yard.py, doors, signs and services in arch_parts.py.
Local wall axes: x runs along the wall to the viewer's right, y up, z towards the viewer; the inside face lies at z = 0, the wall body behind it."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
from kit import *
from store import *
import logo
import upper as U
from layout import COLUMNS, SKYLIGHTS, STRIP_DOORS, ROLL_DOORS, TRAILERS, ROOF_Y, TRUSS_Y, PIT, COVERS, rects_minus

class Arch:
    """Collects meshes and their instances."""
    def __init__(s, store, write=True): s.s, s.write, s.lm, s.tris, s.names = store, write, {}, 0, []
    def mesh(s, name, fn, lods=(1e9,), lm=8.0, dirt=.2, origin=(0, 0, 0)):
        if name in s.lm: return name
        s.lm[name] = lm; s.names.append(name)
        if s.write: m = Mesh(name, lods, lm, dirt); fn(m); s.tris += m.save(origin)
        return name
    def put(s, name, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, group=None, flags=0, tint=(1, 1, 1, 1), scale=1.0, lm=None, tag=""):
        d = s.lm.get(name, 8.0) if lm is None else lm; flags |= NO_COLLIDE | (0 if flags & (LIGHTMAPPED | PROBE_LIT) else (LIGHTMAPPED if d else PROBE_LIT)); sc = np.full(3, scale, float) if np.isscalar(scale) else np.array(scale, float)
        s.s.instances.append(dict(mesh=name, pos=np.array([x, y, z], float), rot=(rot_yaw(yaw * D) @ rot_pitch(pitch * D) @ rot_roll(roll * D)) * sc, yaw=yaw, flags=flags, group=zone_at(x, z)[1] if group is None else group, lm=d or 1.0, tint=tuple(tint) if len(tint) == 4 else (*tint, 1), tag=tag or "arch", hang=True, on=True, tipped=False, scale=sc)); return len(s.s.instances) - 1
    def one(s, name, fn, x, z, group=None, flags=0, **kw):
        """A mesh used once, modelled in world coordinates; (x, z) becomes its origin."""
        s.mesh(name, fn, origin=(x, 0, z), **kw); return s.put(name, x, 0, z, group=group, flags=flags)

def vnoise(x, z, k=1.0, seed=0):
    """Smooth 0..1 noise for arrays."""
    x, z = np.asarray(x, float) * k + seed * 13.7, np.asarray(z, float) * k - seed * 7.3; i, j = np.floor(x), np.floor(z); f, g = x - i, z - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); h = lambda a, b: np.abs(np.sin(a * 127.1 + b * 311.7) * 43758.5453) % 1
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g

# ---------------------------------------------------------------- floors
PUDDLES = [                                                 # x, z, radius x, radius z, strength. The two big ones lie below the cracked skylights
    (-43.0, -13.2, 3.5, 2.7, 1.15), (-39.2, -11.0, 2.2, 1.5, .95), (-44.8, -17.6, 1.7, 2.1, .9), (28.0, -17.0, 3.4, 2.5, 1.15), (31.0, -14.9, 1.9, 1.2, .9), (24.8, -19.0, 1.6, 1.4, .85), (-6.2, 25.9, 1.9, 1.1, .85), (5.4, 26.2, 2.4, 1.3, .9), (0.4, 24.4, 1.6, .9, .7),
    (-37.4, 27.2, 2.3, 1.0, .95), (-34.4, 29.9, 1.6, .8, .8), (41.0, -18.6, 1.9, 1.1, .85), (46.2, -16.0, 1.6, 1.9, .85), (-45.6, 20.4, 1.0, 2.2, .85), (3.4, 8.2, 2.0, 1.2, .8), (-9.0, .4, 1.4, .9, .7), (9.4, -6.6, 1.2, 1.0, .65), (-20.8, -21.6, 1.8, 1.2, .8), (-27.4, -20.8, 2.0, 1.1, .75), (-37.6, -19.8, 2.6, 1.3, .85),
    (-11.2, -44.0, 3.0, 1.5, 1.0), (17.6, -44.4, 1.7, 1.4, .9), (-57.6, 10.6, 5.6, 1.6, 1.0), (-60.8, -3.4, 1.3, 2.0, .7), (52.4, -21.8, 3.2, 3.0, 1.1), (54.6, -27.4, 1.9, 1.7, 1.0), (50.6, -15.6, 1.7, 1.6, 1.0), (52.2, 6.4, 1.9, 2.6, 1.1), (56.6, 1.0, 2.2, 1.6, 1.0), (51.4, 21.0, 1.5, 2.6, 1.05), (56.8, 25.6, 1.8, 2.2, 1.0), (52.0, -9.6, 2.0, 1.4, 1.0), (57.0, 17.6, 1.4, 2.0, .95), (62.6, -18.4, 2.6, 2.0, 1.0),
    (-54.8, 20.8, 1.7, 2.8, 1.1), (-60.6, 17.0, 2.4, 1.5, 1.0), (-58.4, 36.4, 2.6, 1.7, 1.0), (-33.0, -39.0, 2.4, 1.3, 1.0), (-41.0, -39.4, 1.9, 1.2, .95), (-52.6, -39.6, 1.8, 2.2, 1.0), (18.6, -47.6, 1.8, 1.0, 1.0), (26.6, -41.0, 2.4, 1.8, 1.05), (33.0, -50.0, 2.6, 1.8, 1.0), (0.4, 38.8, 3.4, 1.4, .95), (-24.0, 38.6, 3.0, 1.4, .95), (30.0, 38.0, 3.2, 1.5, .95), (44.0, 38.8, 2.4, 1.4, .9),
    (45.8, 6.0, 1.7, 1.1, .85), (46.0, 29.0, 1.5, 1.1, .8), (16.4, 26.6, 1.6, 1.4, .7), (-17.6, 17.0, 1.1, 1.8, .7)]
def wet(X, Z, base):
    w = base + .16 * (vnoise(X, Z, .33, 1) - .5); n = .75 * (vnoise(X, Z, .8, 7) - .5) + .3 * (vnoise(X, Z, 2.1, 8) - .5)
    for x, z, a, b, k in PUDDLES: w = np.maximum(w, k * np.clip(1.45 - np.hypot((X - x) / a, (Z - z) / b) - n, 0, 1))
    return np.clip(w, 0, 1)
def floor_paint(rect, base, edge=.45):
    x0, x1, z0, z1 = rect
    def f(X, Z): d = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z)); return 1.0, np.clip(.08 + edge * np.exp(-d / .9) + .26 * (vnoise(X, Z, .22, 3) - .35) + .12 * (vnoise(X, Z, 1.4, 4) - .5), 0, 1), wet(X, Z, base)
    return f
def lin(a, b, step): return np.linspace(a, b, max(2, int(round((b - a) / step)) + 1))
def floors(A):
    hall = (-48.3, 48.3, -32.3, 32.3); nx, nz = 6, 4; xs, zs = np.linspace(hall[0], hall[1], nx + 1), np.linspace(hall[2], hall[3], nz + 1)
    for i in range(nx):
        for j in range(nz): r = (xs[i], xs[i + 1], zs[j], zs[j + 1]); A.one(f"arch_floor_{i}{j}", lambda m, r=r: m.grid(lin(r[0], r[1], .7), lin(r[2], r[3], .7), 0, "concrete_polished", floor_paint(hall, .16)), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, lm=14)
    px, pz, pw, pl = PIT; pit = (px - pw / 2, px + pw / 2, pz - pl / 2, pz + pl / 2); r = (-64.3, -48.3, -10.3, 12.3); gx, gz = (sorted({round(float(q), 4) for q in [*lin(a, b, .8), c, d]}) for a, b, c, d in ((r[0], r[1], pit[0], pit[1]), (r[2], r[3], pit[2], pit[3])))
    def auto_floor(m):                                      # slab with the oil pit cut out: the same grid lines everywhere, so no seams
        cut = lambda q, a, b: [v for v in q if a - 1e-6 <= v <= b + 1e-6]
        for a, b, c, d in ((r[0], r[1], r[2], pit[2]), (r[0], pit[0], pit[2], pit[3]), (pit[1], r[1], pit[2], pit[3]), (r[0], r[1], pit[3], r[3])): m.grid(cut(gx, a, b), cut(gz, c, d), 0, "concrete_rough", floor_paint(r, .18, .5))
        x0, x1, z0, z1 = pit; y = -1.45; dk = lambda Y: (.55 + .45 * (Y / 1.45 + 1), .6, .1)                                       # pit walls and bottom, darker towards the ground
        for q in (((x0, y, z1), (x0, y, z0), (x0, 0, z0), (x0, 0, z1)), ((x1, y, z0), (x1, y, z1), (x1, 0, z1), (x1, 0, z0)), ((x0, y, z0), (x1, y, z0), (x1, 0, z0), (x0, 0, z0)), ((x1, y, z1), (x0, y, z1), (x0, 0, z1), (x1, 0, z1))): m.quad(*q, "arch_cmu_dark", C=np.array([[dk(p[1]) for p in q]]))
        m.quad((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), "concrete_rough", C=(.55, .7, .9))
        for a, b, c, d in ((x0 - .07, x0, z0 - .07, z1 + .07), (x1, x1 + .07, z0 - .07, z1 + .07), (x0, x1, z0 - .07, z0), (x0, x1, z1, z1 + .07)): m.box(a, b, -.06, .006, c, d, "arch_yellow", skip="y")
        m.box(x0, x0 + .12, y, y + .5, z0 + .3, z0 + 1.1, "metal_dark", bevel=.01); m.tube((px + .2, y, pz + 1.0), (px + .2, y + .7, pz + 1.0), .2, "metal_dark", 12, caps="1")                                                       # drain pump and an oil barrel down there
    A.one("arch_floor_auto", auto_floor, -56.3, 1, lm=8)
    for n, r, mat, base, ex in (("roof_hall", (-52.3, -48.3, 12.3, 30.3), "concrete_rough", .15, 0), ("dock_w", (-20.3, 1, -46.3, -32.3), "concrete_rough", .16, 0), ("dock_e", (1, 22.3, -46.3, -32.3), "concrete_rough", .16, 0), ("staff_w", (-46.3, -20.3, -36.2, -32.3), "concrete_rough", .08, 0), ("staff_e", (22.3, 28.3, -36.2, -32.3), "concrete_rough", .08, 0),
                                ("yard", (48.3, 57.4, -30.1, -12.0), "concrete_rough", .62, EXTERIOR)):
        A.one(f"arch_floor_{n}", lambda m, r=r, mat=mat, base=base: m.grid(lin(r[0], r[1], .8), lin(r[2], r[3], .8), 0, mat, floor_paint(r, base, .5)), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, lm=8, flags=ex)
    # other coverings: thin sheets with a metal edge strip
    def cover(m, x0, x1, z0, z1, mat, base=0.0, h=.006, strip="arch_alu", step=1.2):
        m.grid(lin(x0, x1, step), lin(z0, z1, step), h, mat, lambda X, Z: (1.0, np.clip(.12 + .5 * (vnoise(X, Z, .5, 5) - .35), 0, 1), np.clip(base * np.ones_like(X), 0, 1)))
        for a, b, c, d in ((x0, x1, z0 - .03, z0), (x0, x1, z1, z1 + .03), (x0 - .03, x0, z0 - .03, z1 + .03), (x1, x1 + .03, z0 - .03, z1 + .03)):
            with m.flatten("Y"): m.box(a, b, 0, h + .003, c, d, strip, skip="y")
    A.one("arch_cover_apparel", lambda m: [cover(m, *q, "carpet") for q in COVERS["apparel"][1]], 36, 0, lm=8)
    A.one("arch_cover_home", lambda m: [cover(m, *q, "arch_laminate") for q in COVERS["home"][1]], 0, -22, lm=10)
    A.one("arch_cover_rx", lambda m: [cover(m, *q, "tile_white") for q in COVERS["rx"][1]], 40, 27, lm=8)
    A.one("arch_cover_entry", lambda m: [cover(m, *q, "rubber", .4, .014) for q in COVERS["entry"][1]], 0, 30, lm=8)

# ---------------------------------------------------------------- walls
STYLES = {                                                  # bands from bottom to top: height, material
    "hall": [(1.1, "arch_cmu_low"), (4.2, "arch_cmu"), (6.42, "arch_green"), (99, "arch_liner")], "hall_low": [(1.1, "arch_cmu_low"), (2.4, "arch_drywall"), (99, "arch_green")], "rx": [(1.0, "arch_cmu_low"), (99, "arch_drywall")],
    "dock": [(1.2, "arch_cmu_gray"), (1.3, "arch_yellow"), (99, "arch_cmu_gray")], "auto": [(1.15, "arch_cmu_green"), (1.25, "arch_orange"), (99, "arch_cmu")], "corridor": [(1.0, "arch_cmu_low"), (1.1, "arch_green"), (99, "arch_cmu")],
    "yard": [(1.2, "arch_cmu_dark"), (99, "arch_facade")], "pocket": [(99, "arch_cmu_dark")], "facade": [(1.0, "arch_cmu_dark"), (6.6, "arch_facade"), (99, "arch_facade_green")], "facade_low": [(1.0, "arch_cmu_dark"), (4.6, "arch_facade"), (99, "arch_facade_green")]}
OUTER = {                                                   # wall: list of (world coordinate from, to, height, style[, start height]): only where someone can see the outside
    "hall_n": [(-46.2, -20.2, 3.1, "corridor"), (-20.0, 22.0, 5.6, "dock"), (22.3, 28.2, 3.1, "corridor"), (-48.3, -46.2, 9.4, "yard"), (-46.2, -20.3, 9.4, "yard", 3.1), (-20.3, 22.3, 9.4, "yard", 5.6), (22.3, 28.2, 9.4, "yard", 3.1), (28.2, 48.3, 9.4, "yard")],
    "hall_w": [(-10.0, 12.0, 5.6, "auto"), (12.0, 30.0, 4.2, "corridor"), (-32.3, -10.3, 9.4, "yard"), (-10.3, 12.3, 9.4, "yard", 5.6), (12.3, 30.1, 9.4, "yard", 4.2), (30.1, 32.3, 9.4, "yard")],
    "dock_w": [(-35.9, -32.3, 3.1, "corridor"), (-46.3, -36.1, 6.0, "yard"), (-36.1, -32.3, 6.0, "yard", 3.1)], "dock_e": [(-35.9, -32.3, 3.1, "corridor"), (-46.3, -36.1, 6.0, "yard"), (-36.1, -32.3, 6.0, "yard", 3.1)], "dock_n": [(-20.3, 22.3, 6.0, "yard")],
    "corr_w_n": [(-46.2, -20.3, 3.5, "yard")], "corr_w_w": [(-36.1, -32.3, 3.5, "yard")], "corr_e_n": [(22.3, 28.2, 3.5, "yard")], "corr_e_e": [(-36.1, -32.3, 3.5, "yard")], "rx_w": [(21.8, 32, 3.0, "hall_low")], "rx_n1": [(42.4, 48, 3.0, "hall_low")],
    "auto_n": [(-64.3, -48.3, 6.2, "yard")], "auto_w": [(-10.3, 12.3, 6.2, "yard")]}                                                             # seen from on top of the container in the west yard

def wall_frame(w): dx, dz = w["d"]; nx, nz = w["n"]; return dict(x=w["x0"], z=w["z0"], R=np.stack([(dx, 0, dz), (0, 1, 0), (-nx, 0, -nz)], 1).astype(float))
def world_t(w, v): return (v - w["x0"]) * w["d"][0] if abs(w["d"][0]) > .5 else (v - w["z0"]) * w["d"][1]          # world x or z -> distance along the wall
def holes(w, a, b): return [o for o in w["openings"] if o[0] + o[1] / 2 > a and o[0] - o[1] / 2 < b]
def spans(w, a, b, y):
    """Parts of a..b that are solid wall at height y."""
    r = []; at = a
    for c, wd, h, sill in holes(w, a, b):
        if sill <= y < sill + h: (c - wd / 2 > at + .02) and r.append((at, c - wd / 2)); at = max(at, c + wd / 2)
    (b > at + .02) and r.append((at, b)); return r
def sheet(m, w, a, b, y1, style, out=False, seed=0, y0=None):
    """One side of a wall between a and b, cut around the openings."""
    t = w["t"]; zf = -t if out else 0.0; H = holes(w, a, b); ts = sorted({round(q, 3) for q in [*lin(a, b, 2.6)] + [e for c, wd, h, s in H for e in (c - wd / 2, c + wd / 2) if a < e < b]}); at = w["y0"] if y0 is None else y0; seed = seed + abs(hash_name(w["name"])) % 50; P = {}
    for top, mat in STYLES[style]:
        if top <= at: continue
        top = min(top, y1); ys = sorted({round(q, 3) for q in [at, top] + ([.12, .45] if at < .05 else []) + [e for c, wd, h, s in H for e in (s, s + h) if at < e < top]}); ys = [y for y in ys if at <= y <= top]
        for x0, x1 in zip(ts, ts[1:]):
            if x1 - x0 < .004: continue
            for lo, hi in zip(ys, ys[1:]):
                cx, cy = (x0 + x1) / 2, (lo + hi) / 2
                if any(abs(cx - c) < wd / 2 and s < cy < s + h for c, wd, h, s in H): continue
                q = [(x0, lo, zf), (x1, lo, zf), (x1, hi, zf), (x0, hi, zf)]; P.setdefault(mat, []).append(q[::-1] if out else q)
        at = top
        if at >= y1: break
    m.grp += 1; g = m.grp
    for mat, Q in P.items():
        Q = np.array(Q, float); X, Y = Q[..., 0], Q[..., 1]; dirt = np.clip(.12 + .55 * np.exp(-Y / .3) + .3 * (vnoise(X, Y, .45, seed) - .4), 0, 1); m.faces(Q, mat, None, None, np.stack([1 - .25 * np.exp(-Y / .12), dirt, .25 * np.exp(-Y / .25)], 2), [((g, out), "z" if out else "Z")] * len(Q))
def hash_name(s): h = 7; [h := (h * 31 + ord(c)) % 100003 for c in s]; return h
def strip(m, w, a, b, y0, y1, mat, proud=.02, out=False, y=None):
    """Trim that follows the wall and stops at openings."""
    for p, q in spans(w, a, b, (y0 + y1) / 2 if y is None else y):
        with m.flatten("z" if out else "Z"): z = -w["t"] if out else 0; m.box(p, q, y0, y1, z - (proud if out else 0), z + (0 if out else proud), mat, skip="Z" if out else "z")
def door_frame(m, w, o, mat="metal_dark", face=.06, proud=.025):
    c, wd, h, s = o; t = w["t"]
    for x0, x1, y0, y1, post in ((c - wd / 2 - face, c - wd / 2 + .02, s, s + h + face, 1), (c + wd / 2 - .02, c + wd / 2 + face, s, s + h + face, 1), (c - wd / 2, c + wd / 2, s + h - .02, s + h + face, 0)): m.box(x0, x1, y0, y1, -t - proud, proud, mat, skip="y" if post and s < .01 else "")          # the underside of the lintel is in full view
CORNERS = ((-48.15, 32.15), (48.15, 32.15), (48.15, -32.15), (-48.15, -32.15), (-64.15, 12.15), (-64.15, -10.15), (-52.1, 30.1), (28.1, -36.0), (-46.1, -36.0), (-20.15, -46.15), (22.15, -46.15))      # outer corners of the building
def coping(m, w, p, q, y0, y1):
    """Metal cover on top of an outside wall. Along X it runs on over the outer corners, otherwise a small notch would stay open there."""
    t = w["t"]
    for cx, cz in CORNERS if abs(w["d"][0]) > .5 else ():
        c = (cx - w["x0"]) * w["d"][0]
        if abs(cz - w["z0"]) > .4: continue
        if abs(p - c) < .4: p = min(p, c - t / 2 - .06)
        if abs(q - c) < .4: q = max(q, c + t / 2 + .06)
    with m.flatten("z"): m.box(p, q, y0, y1, -t - .06, .06, "arch_alu", skip="")
def cut_wall(w, step=12.0):
    """Piece borders about every 12 m, never inside an opening."""
    n = max(1, round(w["L"] / step)); r = [0.0]
    for i in range(1, n):
        p = w["L"] * i / n
        for c, wd, h, s in w["openings"]:
            if c - wd / 2 - .4 < p < c + wd / 2 + .4: p = c - wd / 2 - .4 if p < c else c + wd / 2 + .4
        if p - r[-1] > 2: r.append(p)
    return r + [w["L"]]
def far_sides(w, a, b):
    """What is on the far side of the piece a..b: (from, to, height, style, start height)."""
    for x0, x1, h, so, *lo in OUTER.get(w["name"], ()):
        p, q = sorted((world_t(w, x0), world_t(w, x1))); p, q = max(p, a - (w["t"] if a < .01 else 0)), min(q, b + (w["t"] if b > w["L"] - .01 else 0))
        if q - p >= .05: yield p, q, h, so, lo[0] if lo else None
def walls(A):
    """Every piece of wall becomes one mesh for the rooms on both sides. Where its far side stands in the open, that side is a mesh of its own with the mark for rain, sky and "never a black spot"."""
    for w in A.s.walls:
        if "pocket" in w: continue
        cuts = cut_wall(w); fr = wall_frame(w); street = w["outer"] == "facade" or w["name"].startswith(("roof_", "auto_s", "hall_e"))
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            def fo(m, w=w, a=a, b=b, fr=fr, street=street):
                with m.at(fr["x"], 0, fr["z"], R=fr["R"]):
                    for p, q, h, so, y0 in far_sides(w, a, b):
                        if so == "yard": sheet(m, w, p, q, h, so, True, y0=y0); coping(m, w, p, q, h - .02, h + .10)
                    if street: facade_side(m, w, a, b)
            def fn(m, w=w, a=a, b=b, fr=fr):
                with m.at(fr["x"], 0, fr["z"], R=fr["R"]):
                    st = w["inner"]; sheet(m, w, a, b, w["y1"], st); y1 = w["y1"]
                    if st == "hall":
                        strip(m, w, a, b, 0, .14, "rubber", .014); strip(m, w, a, b, .84, 1.02, "plastic_black", .035); strip(m, w, a, b, 1.075, 1.115, "arch_alu", .012); strip(m, w, a, b, 4.14, 4.24, "arch_trim", .07); strip(m, w, a, b, 6.38, 6.50, "arch_trim", .09)
                        for x in np.arange(math.ceil(a / 2.44) * 2.44, b, 2.44):
                            if not any(abs(x - c) < wd / 2 and s + h > 4.3 for c, wd, h, s in holes(w, a, b)): m.quad((x - .007, 4.24, .003), (x + .007, 4.24, .003), (x + .007, 6.38, .003), (x - .007, 6.38, .003), "arch_green_dark")
                    elif st in ("corridor", "rx", "auto"): strip(m, w, a, b, 0, .12, "rubber", .012)
                    elif st == "dock": strip(m, w, a, b, .5, .72, "wood_dark", .06)
                    for p, q, h, so, y0 in far_sides(w, a, b):
                        if so != "yard": sheet(m, w, p, q, h, so, True, y0=y0); so in ("corridor", "hall_low", "auto") and strip(m, w, p, q, 0, .12, "rubber", .012, True)
                    if st == "rx":                          # both pharmacy walls end free beside the counter
                        t, h = w["t"], w["y1"]
                        if w["name"] == "rx_n1" and a < .01: m.quad((a, 0, -t), (a, 0, 0), (a, h, 0), (a, h, -t), "arch_drywall")
                        if w["name"] == "rx_w" and b > w["L"] - .01: m.quad((b, 0, 0), (b, 0, -t), (b, h, -t), (b, h, 0), "arch_drywall")
                    for o in holes(w, a, b):
                        if o[1] > 10: jamb(m, w, o, "arch_trim"); continue
                        door_frame(m, w, o, "arch_yellow" if w["name"] == "dock_n" and o[1] > 2 else "metal_dark", .09 if o[1] > 3 else .06)
            mid = (a + b) / 2; x, z = w["x0"] + w["d"][0] * mid, w["z0"] + w["d"][1] * mid; A.one(f"arch_wall_{w['name']}_{k}", fn, round(x, 3), round(z, 3), group=zone_at(x - w["n"][0] * 1.5, z - w["n"][1] * 1.5)[1], lm=9)
            if street or any(q[3] == "yard" for q in far_sides(w, a, b)): A.one(f"arch_wall_{w['name']}_{k}_out", fo, round(x, 3), round(z, 3), group=LOT, flags=EXTERIOR, lm=9)
    # corner posts close the gaps between the outside faces
    def corner(m):
        for x, z, h, mat in ((-48.15, 32.15, 9.4, "arch_facade"), (48.15, 32.15, 9.4, "arch_facade"), (48.15, -32.15, 9.4, "arch_facade"), (-48.15, -32.15, 9.4, "arch_facade"), (-64.15, 12.15, 6.4, "arch_facade"), (-52.1, 30.1, 4.9, "arch_facade")): dx, dz = math.copysign(.0025, x), math.copysign(.0025, z); m.box(x + dx - .1495, x + dx + .1495, 0, h, z + dz - .1495, z + dz + .1495, mat, skip="y")          # 2 mm proud outside, 3 mm inside the wall towards the room
    A.one("arch_corners", corner, 0, 0, flags=EXTERIOR, lm=6)
def jamb(m, w, o, mat):
    c, wd, h, s = o; t = w["t"]; x0, x1 = c - wd / 2, c + wd / 2; m.quad((x0, s, 0), (x0, s, -t), (x0, s + h, -t), (x0, s + h, 0), mat); m.quad((x1, s, -t), (x1, s, 0), (x1, s + h, 0), (x1, s + h, -t), mat); m.quad((x0, s + h, 0), (x0, s + h, -t), (x1, s + h, -t), (x1, s + h, 0), mat)
def facade_side(m, w, a, b):
    """Street side: block base, plaster panels with grooves, green cap band and a metal coping."""
    n = w["name"]; low = n[:5] != "hall_"; top = {"hall_s": 9.4, "hall_e": 9.4, "auto_s": 6.4}.get(n, 4.9); st = "facade_low" if low else "facade"; sheet(m, w, a, b, top, st, True); g0 = 4.6 if low else 6.6; base = 1.0
    strip(m, w, a, b, base - .05, base + .06, "arch_curb", .05, True); (top > g0 + .2) and strip(m, w, a, b, g0 - .05, g0 + .05, "arch_trim", .05, True)
    coping(m, w, a, b, top - .02, top + .12)
    for x in np.arange(math.ceil(a / 3.0) * 3.0, b, 3.0):
        for y0, y1 in ((1.06, min(g0 - .05, top)),):
            H = [o for o in holes(w, x - .02, x + .02)]; y0 = max([y0] + [o[3] + o[2] for o in H])
            if y1 - y0 > .3: z = -w["t"] - .002; m.quad((x + .012, y0, z), (x - .012, y0, z), (x - .012, y1, z), (x + .012, y1, z), "arch_steel_dark")

# ---------------------------------------------------------------- roof
def deck(m, rects, y, mat="arch_deck", pitch=.3, depth=.075):
    """Ribbed steel deck seen from below, ribs along X. rects: pieces (x0, x1, z0, z1)."""
    prof = [(0, 0), (.045, 0), (.075, depth), (.27, depth), (.30, 0)]                                                             # z offset, height above the rib underside
    with m.flatten("y"):
        P = []
        for x0, x1, z0, z1 in rects:
            for k in range(int(math.floor(z0 / pitch)) - 1, int(math.ceil(z1 / pitch)) + 1):
                for (a, ya), (b, yb) in zip(prof, prof[1:]):
                    za, zb = k * pitch + a, k * pitch + b; c0, c1 = max(za, z0), min(zb, z1)
                    if c1 - c0 < 1e-4: continue
                    f = lambda c: y - depth + ya + (yb - ya) * (c - za) / (zb - za); P.append([(x0, f(c0), c0), (x1, f(c0), c0), (x1, f(c1), c1), (x0, f(c1), c1)])
        P = np.array(P); U = np.stack([P[..., 0], P[..., 2]], 2) * 1.0; m.faces(P, mat, U, None, (1.0, .35, 0.0))
def joist(m, L, y1=8.51, depth=.80, panel=.61, chord=.05, rod=.022, mat="arch_steel"):
    """Open-web steel joist along Z, centered on z = 0, top at y1."""
    y0 = y1 - depth
    for y in (y1 - chord / 2, y0 + chord / 2):
        for sx in (-1, 1):
            with m.flatten("y" if y > y0 + .1 else "x"): m.box(sx * .034 - .022, sx * .034 + .022, y - chord / 2, y + chord / 2, -L / 2, L / 2, mat, skip="zZ")
    n = int(L / panel) // 2 * 2; p = L / n; pts = [(0, (y0 + chord) if i % 2 else (y1 - chord), -L / 2 + i * p) for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        with m.lod(0): m.tube(a, b, rod / 2, mat, 4)
        if len(m.lods) > 1:
            with m.lod(1): m.tube(a, b, rod / 2, mat, 3, smooth=False)
def girder(m, L, y0=TRUSS_Y, y1=8.42, bays=6, mat="arch_steel"):
    """Main truss along X, centered on x = 0: angle chords, W web, gusset plates."""
    for y in (y0 + .05, y1 - .05):
        for s in (-1, 1): m.box(-L / 2, L / 2, y - .05, y + .05, s * .045 - .03, s * .045 + .03, mat, skip="xX")
    p = L / bays
    for i in range(bays + 1):
        x = -L / 2 + i * p; e = .04 if i == 0 else (-.04 if i == bays else 0); m.box(x - .03 + e, x + .03 + e, y0 + .08, y1 - .08, -.03, .03, mat, skip="yY")
        with m.lod(0):
            for y in (y0 + .12, y1 - .12): m.box(max(x - .16, -L / 2), min(x + .16, L / 2), y - .10, y + .10, -.008, .008, mat)
    for i in range(bays): a, b = -L / 2 + i * p, -L / 2 + (i + 1) * p; q = ((a, y0 + .1, 0), (b, y1 - .1, 0)) if (i % 2 == 0) == (i < bays / 2) else ((a, y1 - .1, 0), (b, y0 + .1, 0)); m.bar(*q, .055, .055, mat)
def column(m):
    """Square steel post: white paint, evergreen wrap with an orange stripe, corner guards, base plate."""
    h = .17; m.box(-h, h, 2.40, 6.62, -h, h, "arch_trim", bevel=.012, skip="yY"); m.box(-h - .004, h + .004, 1.2, 2.2, -h - .004, h + .004, "arch_green", bevel=.012, skip="yY"); m.box(-h - .005, h + .005, 2.2, 2.42, -h - .005, h + .005, "arch_orange", bevel=.012, skip="y"); m.box(-h, h, 0, 1.25, -h, h, "arch_green", skip="yY")
    for sx in (-1, 1):
        for sz in (-1, 1):                                  # rounded corner guards
            with m.flatten("X" if sx > 0 else "x"): m.box(sx * .215 - (.012 if sx > 0 else 0), sx * .215 + (.012 if sx < 0 else 0), 0.02, 1.2, sz * .215 - (.13 if sz > 0 else 0), sz * .215 + (.13 if sz < 0 else 0), "metal_galv", bevel=.004)
            with m.flatten("Z" if sz > 0 else "z"): m.box(sx * .215 - (.13 if sx > 0 else 0), sx * .215 + (.13 if sx < 0 else 0), 0.02, 1.2, sz * .215 - (.012 if sz > 0 else 0), sz * .215 + (.012 if sz < 0 else 0), "metal_galv", bevel=.004)
    m.box(-.24, .24, 0, .022, -.24, .24, "metal_galv", skip="y"); m.box(-.2, .2, 6.60, 6.64, -.2, .2, "arch_steel")
    with m.lod(0):
        with m.flatten("Y"): [m.tube((x, .02, z), (x, .06, z), .018, "metal_galv", 6, caps="1") for x in (-.205, .205) for z in (-.205, .205)]
        with m.flatten("Z"): m.box(-.012, .012, 1.2, 6.6, h, h + .028, "metal_galv", skip="yYz"); m.box(-.05, .05, 1.28, 1.42, h + .004, h + .06, "metal_galv", bevel=.006, skip="z")       # conduit and outlet box
def skylight_frame(m, a, b, nx, nz):
    """Raised curb, white liner below the deck, aluminium bars. Centered on the opening, a along X, b along Z."""
    y0, y1 = 8.46, 9.10; x, z = a / 2, b / 2; t = .06; m.box(-x - t, x + t, y0, y1, z, z + t, "arch_trim", mats=dict(z="arch_trim")); m.box(-x - t, x + t, y0, y1, -z - t, -z, "arch_trim"); m.box(-x - t, -x, y0, y1, -z, z, "arch_trim", skip="zZ"); m.box(x, x + t, y0, y1, -z, z, "arch_trim", skip="zZ")
    for i in range(nx + 1): c = -x + a * i / nx; m.box(c - .03, c + .03, 9.02, 9.12, -z, z, "arch_alu", skip="zZ")
    for k in range(nz + 1): c = -z + b * k / nz; m.box(-x, x, 9.03, 9.11, c - .025, c + .025, "arch_alu", skip="xX")
def skylight_glass(m, a, b, nx, nz, broken=(), seed=0, only_rest=False, y=9.075):
    """Panes. broken: pane numbers with a jagged hole. only_rest: just the splinters that stay in the frame after the glass has been shot out."""
    r = np.random.default_rng(seed); w, d = a / nx, b / nz; g = .035
    for i in range(nx):
        for k in range(nz):
            x0, x1, z0, z1 = -a / 2 + i * w + g, -a / 2 + (i + 1) * w - g, -b / 2 + k * d + g, -b / 2 + (k + 1) * d - g; n = i * nz + k
            if not only_rest and n not in broken: P = np.array([[(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]], float)
            else:
                c = np.array([(x0 + x1) / 2, (z0 + z1) / 2]) + r.uniform(-.2, .2, 2); per = []
                for p, q, s in (((x0, z0), (x1, z0), 7), ((x1, z0), (x1, z1), 6), ((x1, z1), (x0, z1), 7), ((x0, z1), (x0, z0), 6)): per += [np.array(p) + (np.array(q) - p) * t / s for t in range(s)]
                per = np.array(per); f = r.uniform(.03, .16, len(per)) if only_rest else r.uniform(.10, .55, len(per)); f[::2] *= .35; f[r.random(len(per)) < .12] = 0 if only_rest else .02; inn = per + (c - per) * f[:, None]; P = []
                for j in range(len(per)): q = (j + 1) % len(per); P.append([(per[j][0], y, per[j][1]), (per[q][0], y, per[q][1]), (inn[q][0], y, inn[q][1]), (inn[j][0], y, inn[j][1])])
                P = np.array(P)
            U = P[..., [0, 2]]; m.faces(P, "glass_dirty", U); m.faces(P[:, ::-1] + (0, .008, 0), "glass_dirty", U[:, ::-1])
def roof(A):
    H = [(x - a / 2, x + a / 2, z - b / 2, z + b / 2) for x, z, a, b, _ in SKYLIGHTS]; xs, zs = np.linspace(-48.3, 48.3, 7), np.linspace(-32.3, 32.3, 5)
    for i in range(6):
        for j in range(4): r = (xs[i], xs[i + 1], zs[j], zs[j + 1]); A.one(f"arch_deck_{i}{j}", lambda m, r=r: deck(m, rects_minus(r, H), ROOF_Y), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, group=SKY, lm=4)
    A.mesh("arch_joist_16", lambda m: joist(m, 16.0), (26, 1e9), lm=0); A.mesh("arch_joist_8", lambda m: joist(m, 8.0), (26, 1e9), lm=0); A.mesh("arch_girder_12", lambda m: girder(m, 12.0), (30, 1e9), lm=0); A.mesh("arch_girder_6", lambda m: girder(m, 6.0, bays=3), (30, 1e9), lm=0)
    for k in range(48):
        x = -47 + 2 * k
        for z in (-16, 0, 16): A.put("arch_joist_16", x, 0, z)
        for z in (-28, 28): A.put("arch_joist_8", x, 0, z)
    for z in (-24, -8, 8, 24):
        for x in (-36, -24, -12, 0, 12, 24, 36): A.put("arch_girder_12", x, 0, z)
        for x in (-45, 45): A.put("arch_girder_6", x, 0, z)
    A.mesh("arch_bridging", lambda m: (m.box(-6, 6, 7.70, 7.735, -.02, .02, "arch_steel", skip="xX"), m.box(-6, 6, 8.44, 8.47, -.02, .02, "arch_steel", skip="xXY")), lm=0)
    for z in (-28, -18.6, -13.4, -2.7, 2.7, 13.4, 18.6, 28):
        for x in range(-42, 48, 12): A.put("arch_bridging", x, 0, z)
    A.mesh("arch_column", column, (16, 1e9), lm=8)
    for x, z in COLUMNS: A.put("arch_column", x, 0, z, yaw=0 if (x + z) % 4 else 180)
    A.mesh("arch_skylight_l", lambda m: skylight_frame(m, 12, 6, 6, 4), lm=6); A.mesh("arch_skylight_s", lambda m: skylight_frame(m, 6, 3, 3, 2), lm=6); A.mesh("arch_skyglass_l", lambda m: skylight_glass(m, 12, 6, 6, 4), lm=0); A.mesh("arch_skyglass_s", lambda m: skylight_glass(m, 6, 3, 3, 2), lm=0)
    A.mesh("arch_skyglass_broken_a", lambda m: skylight_glass(m, 6, 3, 3, 2, (1, 2, 4), 3), lm=0); A.mesh("arch_skyglass_broken_b", lambda m: skylight_glass(m, 6, 3, 3, 2, (0, 3, 2), 8), lm=0); A.mesh("arch_skyglass_rest_l", lambda m: skylight_glass(m, 12, 6, 6, 4, (), 5, True, 9.068), lm=0); A.mesh("arch_skyglass_rest_s", lambda m: skylight_glass(m, 6, 3, 3, 2, (), 6, True, 9.068), lm=0)
    for i, (x, z, a, b, cr) in enumerate(SKYLIGHTS):
        big = a > 8; A.put("arch_skylight_l" if big else "arch_skylight_s", x, 0, z, group=SKY); A.put("arch_skyglass_rest_l" if big else "arch_skyglass_rest_s", x, 0, z, group=SKY, flags=NO_SHADOW_BAKE)
    for i, (x, z, a, b, cr) in enumerate(SKYLIGHTS):        # these seven, in this order, are what the game hides when a skylight breaks
        A.put("arch_skyglass_l" if a > 8 else (("arch_skyglass_broken_a" if i == 1 else "arch_skyglass_broken_b") if cr else "arch_skyglass_s"), x, 0, z, group=SKY, flags=SKYLIGHT_GLASS | BREAKABLE | NO_SHADOW_BAKE)
    # lower roofs
    for n, r, y in (("dock_w", (-20.3, 1, -46.3, -32.3), 5.6), ("dock_e", (1, 22.3, -46.3, -32.3), 5.6), ("auto", (-64.3, -48.3, -10.3, 12.3), 5.6)): A.one(f"arch_deck_{n}", lambda m, r=r, y=y: deck(m, [r], y), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, lm=4)
    A.mesh("arch_joist_dock", lambda m: joist(m, 13.7, 5.51, .62), (22, 1e9), lm=0); A.mesh("arch_joist_auto", lambda m: joist(m, 15.7, 5.51, .66), (22, 1e9), lm=0)
    for k in range(21): A.put("arch_joist_dock", -19.4 + 2.04 * k, 0, -39.15)
    for k in range(11): A.put("arch_joist_auto", -56.15, 0, -9.2 + 2.04 * k, yaw=90)
    def ceil(m, x0, x1, z0, z1, y, top, mat="arch_ceiling", hole=None):
        """Hung ceiling with 60 cm tiles in a metal grid; some tiles are missing. Through the gaps one sees the dark space below the roof: its underside just below top, short walls, joists and a pipe."""
        r = np.random.default_rng(int(abs(x0 * 7 + z0 * 3))); nx, nz = max(1, round((x1 - x0) / 1.2)), max(1, round((z1 - z0) / .6)); wx, wz = (x1 - x0) / nx, (z1 - z0) / nz; P = []
        for i in range(nx):
            for k in range(nz):
                a, b, c, d = x0 + i * wx, x0 + (i + 1) * wx, z0 + k * wz, z0 + (k + 1) * wz
                if r.random() > .06: P += [[(e, 0, g), (f, 0, g), (f, 0, h_), (e, 0, h_)] for e, f, g, h_ in rects_minus((a, b, c, d), [hole] if hole else [])]
        with m.flatten("y"):
            P = np.array(P, float); P[..., 1] = y; m.faces(P, mat, None, None, (1, .35, 0))
        t, dark = top - .02, "arch_steel_dark"; a, b, c, d = x0 + .01, x1 - .01, z0 + .01, z1 - .01; along = x1 - x0 > z1 - z0
        with m.flatten("y"): [m.quad((e, t, g), (f, t, g), (f, t, h_), (e, t, h_), dark) for e, f, g, h_ in rects_minus((a, b, c, d), [hole] if hole else [])]
        for q in (((a, d), (a, c)), ((b, c), (b, d)), ((a, c), (b, c)), ((b, d), (a, d))): (p0, s0), (p1, s1) = q; m.quad((p0, y, s0), (p1, y, s1), (p1, t, s1), (p0, t, s0), dark); m.quad((p0, t, s0), (p1, t, s1), (p1, y, s1), (p0, y, s0), "metal_white")          # and its edge from outside, seen through the high front windows
        h = min(.14, (t - y) * .55)
        for k in range(1, int(max(x1 - x0, z1 - z0) / 1.2)):
            u = (x0 if along else z0) + 1.2 * k
            if along: [m.box(e, f, t - h, t, g, h_, "arch_steel", skip="YzZ") for e, f, g, h_ in rects_minus((u - .03, u + .03, c, d), [hole] if hole else [])]
            else: m.box(a, b, t - h, t, u - .03, u + .03, "arch_steel", skip="YxX")
        if t - y > .2: q = (z0 + .3 * (z1 - z0)) if along else (x0 + .3 * (x1 - x0)); m.tube((a, t - h - .05, q) if along else (q, t - h - .05, c), (b, t - h - .05, q) if along else (q, t - h - .05, d), .035, "arch_steel", 6)
        with m.flatten("y"):
            for i in range(nx + 1): [m.box(e, f, y - .012, y + .02, g, h_, "metal_white", skip="YzZ") for e, f, g, h_ in rects_minus((x0 + i * wx - .012, x0 + i * wx + .012, z0, z1), [hole] if hole else [])]
            for k in range(nz + 1): [m.box(e, f, y - .012, y + .02, g, h_, "metal_white", skip="YxX") for e, f, g, h_ in rects_minus((x0, x1, z0 + k * wz - .012, z0 + k * wz + .012), [hole] if hole else [])]
    for n, r, y, top in (("staff_w", (-46, -20.3, -35.9, -32.3), 3.02, 3.3), ("staff_e", (22.3, 28, -35.9, -32.3), 3.02, 3.3), ("roof_hall", (-52, -48.3, 12.3, 30), 3.6, 4.4), ("rx", (32, 48, 21.8, 32), 2.92, 3.2), ("entry", (-9, 9, 27.66, 32), 2.95, 3.1)): A.one(f"arch_ceiling_{n}", lambda m, r=r, y=y, top=top, h=(U.HOLE if n == "rx" else None): ceil(m, *r, y, top, hole=h), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, lm=5)
    def lids(m):                                            # covers of the pharmacy's stock room and of the entrance hall, and the narrow edge that sticks out over their walls, seen from below
        for x0, x1, z0, z1, top in ((31.86, 48, 21.66, 32, 3.2), (-9.1, 9.1, 27.5, 32, 3.1)): [m.box(e, f, 3.0, top, g, h_, "arch_drywall", skip="y") for e, f, g, h_ in rects_minus((x0, x1, z0, z1), [U.HOLE])]          # the ladder of the stock room comes up through a hatch
        with m.flatten("y"): [m.quad((a, 3.0, c), (b, 3.0, c), (b, 3.0, d), (a, 3.0, d), "arch_drywall") for a, b, c, d in ((31.86, 48, 21.66, 21.8), (31.86, 32, 21.8, 32), (-9.1, 9.1, 27.5, 27.66), (-9.1, -9, 27.66, 32), (9, 9.1, 27.66, 32))]
    A.one("arch_lids", lids, 20, 27, lm=5)
    def tops(m):                                            # the low roofs over the staff corridors and the way to the roof: somebody on a container or a stack of pallets looks down on them
        with m.flatten("y"):
            for x0, x1, z0, z1, y in ((-46.2, -20.3, -36.1, -32.3, 3.3), (22.3, 28.2, -36.1, -32.3, 3.3), (-52.2, -48.3, 12.3, 30.2, 4.4)): m.quad((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), "arch_roof")
        for x, z, y in ((-29.0, -34.6, 3.3), (-41.5, -33.6, 3.3), (25.6, -34.4, 3.3), (-50.6, 17.0, 4.4), (-49.8, 24.6, 4.4)): m.tube((x, y, z), (x, y + .34, z), .06, "metal_galv", 8); m.tube((x, y + .34, z), (x, y + .42, z), .11, "metal_galv", 8, caps="01")            # vent pipes
    A.one("arch_low_roofs", tops, -30, -30, lm=3, flags=EXTERIOR)

def build(A):
    floors(A); walls(A); roof(A)
