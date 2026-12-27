"""What every map beside the store shares: reading its plan (docs/maps/<id>.py), the groups of its lamps, and Place, the object that collects pieces, boxes, lamps and markers.
The store's tools are used as they are (art/map: kit.py makes meshes, store.py and bfio.py the map file, propdb.py knows the store's models). Nothing in art/map is changed for another map.
Angles in degrees, game axes: x east, y up, z south; 0 looks north (-z), 90 west."""
import importlib.util, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for q in ("art/map", "art/textures", "art/maps/common"):
    if os.path.join(ROOT, q) not in sys.path: sys.path.insert(0, os.path.join(ROOT, q))
import numpy as np
import kit
from kit import Mesh, unit, frame
from store import Store, FULL_THIN, wrap
from bfio import *
D = math.pi / 180; FULL = BULLETS | MOVE | SIGHT; NONE = LIGHTMAPPED | PROBE_LIT
# The sixteen groups of light: sky, twelve areas, emergency, always on, sun. Slots 0 to 10 are inside areas, slot 11 is whatever is outside (docks, open sky) or, on a map that needs it, a group of its own.
SLOTS = ("Electronics", "Home & Living", "Garden & Outdoor", "Toys", "Auto Center", "Center Aisle", "Apparel", "Grocery", "Checkout", "Pharmacy", "Loading Dock", "Parking Lot")      # the store's names. A zone marker carries the one of its slot; the card of the map says what is shown
SKY, RED, ALWAYS, SUN, OUT = 0, 12, 13, 14, 15
def group_of(slot): return slot + 1 if slot < 11 else OUT

def plan(id):
    """docs/maps/<id>.py as a module."""
    s = importlib.util.spec_from_file_location("plan_" + id, os.path.join(ROOT, "docs", "maps", id + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def turn(x, z, a): c, s = math.cos(a * D), math.sin(a * D); return x * c + z * s, z * c - x * s          # from the frame of a thing turned by a into the frame of the map
def at(x, z, a, u, v): p = turn(u, v, a); return x + p[0], z + p[1]
def ring(x, z, w, d, a): return [at(x, z, a, u, v) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
def area2(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
def within(p, x, z, slack=0.0):
    """Is x, z inside a convex outline?"""
    p = p if area2(p) > 0 else p[::-1]; return all((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -slack * math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]))
def heading(x0, z0, x1, z1): return math.degrees(math.atan2(-(z1 - z0), x1 - x0))          # angle of a thing whose length runs from the first point to the second
def boxes_in(p):
    """Upright boxes that together fill a convex outline exactly: (x, z, width, depth, angle). Straight parts become rectangles; a cut corner gets a box that lies along its slanted edge and reaches inward, so nothing sticks out."""
    p = [tuple(q) for q in (p if area2(p) > 0 else p[::-1])]; n = len(p); out = []
    if n == 4 and all(abs((p[(i + 1) % 4][0] - p[i][0]) * (p[(i + 2) % 4][0] - p[(i + 1) % 4][0]) + (p[(i + 1) % 4][1] - p[i][1]) * (p[(i + 2) % 4][1] - p[(i + 1) % 4][1])) < 1e-4 for i in range(4)):
        a, b, c = p[0], p[1], p[2]; return [((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, math.dist(a, b), math.dist(b, c), heading(*a, *b))]
    xs, zs = sorted({round(q[0], 4) for q in p}), sorted({round(q[1], 4) for q in p}); rows = []
    for z0, z1 in zip(zs, zs[1:]):
        run = None; row = []
        for x0, x1 in zip(xs, xs[1:]):
            if all(within(p, x, z, 1e-3) for x in (x0, x1) for z in (z0, z1)): run = [run[0] if run else x0, x1]
            elif run: row.append(tuple(run)); run = None
        if run: row.append(tuple(run))
        rows.append((z0, z1, row))
    done = []
    for z0, z1, row in rows:
        for r in row:
            q = next((k for k in done if k[0] == r[0] and k[1] == r[1] and k[3] == z0), None)
            if q: q[3] = z1
            else: done.append([*r, z0, z1])
    out = [((a + b) / 2, (c + d) / 2, b - a, d - c, 0.0) for a, b, c, d in done]
    for a, b in zip(p, p[1:] + p[:1]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        if abs(dx) > 1e-3 and abs(dz) > 1e-3: L = math.hypot(dx, dz); deep = abs(dx * dz) / L; nx, nz = -dz / L, dx / L; out.append(((a[0] + b[0]) / 2 + nx * deep / 2, (a[1] + b[1]) / 2 + nz * deep / 2, L, deep, heading(*a, *b)))
    return out

class Place(Store):
    """A map in the making: everything the store's layout language can do (put, box, aabox, light, mark), plus pieces made by our own code and the areas of the plan.
    floors: (name, corner points, height, kind, area), as the plan gives them. areas: ids in the order of their slots."""
    def __init__(s, id, areas, floors, bounds, write=True, seed=1124):
        super().__init__(seed); s.id, s.areas, s.floors, s.bounds, s.write = id, list(areas), list(floors), bounds, write; s.lm, s.names, s.tris, s.colors = {}, [], 0, {}
    # ---- areas
    def slot(s, area): return s.areas.index(area) if area in s.areas else 11
    def group(s, area): return group_of(s.slot(area))
    def area_at(s, x, y, z, slack=.6):
        """The area whose floor lies under this place: the highest that is not above it, of these the nearest."""
        best = None
        for n, p, h, kind, area in s.floors:
            if h > y + .6 or not within(p, x, z, slack): continue
            k = (h, within(p, x, z)); best = (k, area) if best is None or k > best[0] else best
        return best[1] if best else None
    def group_at(s, x, y, z): return s.group(s.area_at(x, y, z))
    # ---- things
    def put(s, mesh, x, z, yaw=0, y=0.0, group=None, **kw): return super().put(mesh, x, z, yaw, y=y, group=s.group_at(x, y, z) if group is None else group, **kw)
    def lamp(s, kind, group, pos, I, radius=12.0, dir=(0, -1, 0), size=(.05, .05), cone=(40, 60), flicker=0.0): s.light(kind, group, pos, s.colors[group], I, radius, dir, size, cone, flicker)
    # ---- pieces made by our own code
    def mesh(s, name, fn, lods=(1e9,), lm=8.0, dirt=.2, origin=(0, 0, 0)):
        if name not in s.lm:
            s.lm[name] = lm; s.names.append(name)
            if s.write: m = Mesh(name, lods, lm, dirt); fn(m); s.tris += m.save(origin)
        return name
    def piece(s, name, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, group=None, flags=0, tint=(1, 1, 1, 1), scale=1.0, lm=None, tag=""):
        """Places one of our own pieces. Its collision comes from box()."""
        d = s.lm.get(name, 8.0) if lm is None else lm; flags |= NO_COLLIDE | (0 if flags & NONE else (LIGHTMAPPED if d else PROBE_LIT)); sc = np.full(3, scale, float) if np.isscalar(scale) else np.array(scale, float)
        s.instances.append(dict(mesh=name, pos=np.array([x, y, z], float), rot=(rot_yaw(yaw * D) @ rot_pitch(pitch * D) @ rot_roll(roll * D)) * sc, yaw=yaw, flags=flags, group=s.group_at(x, y + .3, z) if group is None else group, lm=d or 1.0, tint=tuple(tint) if len(tint) == 4 else (*tint, 1), tag=tag or "piece", hang=True, on=True, tipped=False, scale=sc)); return len(s.instances) - 1
    def one(s, name, fn, x, z, y=0.0, group=None, flags=0, **kw):
        """A piece that is used once, modelled where it stands; x, y, z becomes its origin."""
        assert name not in s.lm, "two pieces want the name " + name
        s.mesh(name, fn, origin=(x, y, z), **kw); return s.piece(name, x, y, z, group=group, flags=flags)
    def solid(s, x, z, w, d, a, y0, y1, surface=CONCRETE, flags=FULL, inst=-1, tag="wall"):
        """One collision box by its footprint."""
        if min(w, d, y1 - y0) < 1e-3: return -1
        return s.box((x, (y0 + y1) / 2, z), (w / 2, (y1 - y0) / 2, d / 2), a, surface, flags, inst, tag=tag)
    def save(s, path=None):
        m = dict(instances=s.instances, colliders=s.colliders, lights=s.lights, markers=s.markers, bounds=s.bounds); return write_map(path or os.path.join(MAP_DIR, s.id + ".bfmap"), m)
