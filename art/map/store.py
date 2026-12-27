"""The Store object: a small language for laying out Value Center. layout.py uses it, arch.py turns its walls and floors into meshes, build.py writes the map.
All angles in the calls below are degrees, game axes (see bfio.py)."""
import random, math
import numpy as np
from bfio import *
from propdb import P
D = math.pi / 180
SKY, ELECTRONICS, HOME, GARDEN, TOYS, AUTO, CENTER, APPAREL, GROCERY, CHECKOUT, PHARMACY, DOCK, RED, WARM, TV, LOT = range(16)
SEC = 1.22                                                  # length of one shelf section
ZONES = [                                                   # name, light group, x0, x1, z0, z1. They never overlap and together cover all floor except the two trailers (the game then takes the nearest one, the dock).
    ("Electronics", ELECTRONICS, -48.3, -20, -32.3, -11.5), ("Home & Living", HOME, -20, 19.5, -32.3, -12), ("Garden & Outdoor", GARDEN, 19.5, 48.3, -32.3, -10.5), ("Garden & Outdoor", GARDEN, 48.3, 57.4, -32.3, -12),
    ("Toys", TOYS, -48.3, -19, -11.5, 7.5), ("Center Aisle", CENTER, -19, 19, -12, 14), ("Apparel", APPAREL, 19, 48.3, -10.5, 11),
    ("Grocery", GROCERY, -48.3, -15.5, 12.3, 32.3), ("Grocery", GROCERY, -52.3, -48.3, 12.3, 30.2), ("Grocery", GROCERY, -48.3, -19, 7.5, 12.3), ("Checkout", CHECKOUT, -15.5, 15.5, 14, 32.3), ("Pharmacy", PHARMACY, 19, 48.3, 11, 32.3), ("Pharmacy", PHARMACY, 15.5, 19, 14, 32.3),
    ("Auto Center", AUTO, -64.3, -48.3, -10.3, 12.3), ("Loading Dock", DOCK, -20.3, 22.3, -46.3, -32.3), ("Loading Dock", DOCK, -46.3, -20.3, -36.1, -32.3), ("Loading Dock", DOCK, 22.3, 28.3, -36.1, -32.3),
    # under the open sky: front, driveway, the corner at the roof door, side alley, garden road, the two back yards
    ("Parking Lot", LOT, -90, 90, 32.3, 110), ("Parking Lot", LOT, -90, -52.3, 12.3, 32.3), ("Parking Lot", LOT, -52.3, -48.3, 30.2, 32.3), ("Parking Lot", LOT, 48.3, 90, -12, 32.3), ("Parking Lot", LOT, 57.4, 90, -32.3, -12),
    ("Parking Lot", LOT, -57, -46.3, -44, -32.3), ("Parking Lot", LOT, -46.3, -28, -44, -36.1), ("Parking Lot", LOT, 14, 39, -55, -46.3), ("Parking Lot", LOT, 22.3, 39, -46.3, -36.1), ("Parking Lot", LOT, 28.3, 39, -36.1, -32.3)]
def zone_at(x, z):
    for n, g, x0, x1, z0, z1 in ZONES:
        if x0 <= x <= x1 and z0 <= z <= z1: return n, g
    return "Parking Lot", LOT

class Store:
    def __init__(s, seed=1124):
        s.r = random.Random(seed); s.instances = []; s.colliders = []; s.lights = []; s.markers = []; s.walls = []; s.rows = []; s.blocks = []; s.fences = []; s.beams = []; s.bounds = ([-66.5, -2, -60], [68, 14, 104])
    # ---- instances
    def put(s, mesh, x, z, yaw=0, y=0.0, pitch=0, roll=0, scale=1.0, tint=(1, 1, 1, 1), group=None, flags=0, lm=None, solid=True, tag="", hang=False, on=False):
        """One prop. hang: fixed to a wall, ceiling or hook. on: rests on something other than the floor. tint[3] scales glow (0 = dead lamp)."""
        p = P.get(mesh); w, d, h = p["size"] if p else (1, 1, 1); small = max(w, d, h) < .4
        if not flags & (LIGHTMAPPED | PROBE_LIT): flags |= PROBE_LIT if small or not p or abs(pitch) + abs(roll) > 0 else LIGHTMAPPED
        boxes = p["boxes"] if (p and solid) else []
        if not boxes: flags |= NO_COLLIDE
        sc = np.full(3, scale, float) if np.isscalar(scale) else np.array(scale, float); R = rot_yaw(yaw * D) @ rot_pitch(pitch * D) @ rot_roll(roll * D); k = len(s.instances)
        s.instances.append(dict(mesh=mesh, pos=np.array([x, y, z], float), rot=R * sc, yaw=yaw, flags=flags, group=zone_at(x, z)[1] if group is None else group, lm=(p["lm"] if p else 8.0) if lm is None else lm, tint=tuple(tint) if len(tint) == 4 else (*tint, 1), tag=tag, hang=hang, on=on, tipped=abs(pitch) + abs(roll) > 0, scale=sc))
        for bx in boxes:
            fl = bx[6] if len(bx) > 6 else p["flags"]; su = bx[7] if len(bx) > 7 else p["surface"]; lo = np.array([bx[0], bx[2], bx[4]]) * sc; hi = np.array([bx[1], bx[3], bx[5]]) * sc
            if abs(pitch) + abs(roll) > 0:                  # tipped over: use the upright box around the rotated one
                L = rot_pitch(pitch * D) @ rot_roll(roll * D); q = np.array([[a, b_, c] for a in (lo[0], hi[0]) for b_ in (lo[1], hi[1]) for c in (lo[2], hi[2])]) @ L.T; lo, hi = q.min(0), q.max(0)
            s.box((lo + hi) / 2, (hi - lo) / 2, yaw, su, fl, k, origin=(x, y, z), tag=tag or mesh)
        return k
    def box(s, c, h, yaw=0, surface=CONCRETE, flags=BULLETS | MOVE | SIGHT, inst=-1, origin=None, tag="wall"):
        c = np.array(c, float); c = c if origin is None else rot_yaw(yaw * D) @ c + np.array(origin, float)
        s.colliders.append(dict(c=c, h=np.array(h, float), yaw=wrap(yaw * D), surface=surface, flags=flags, inst=inst, tag=tag)); return len(s.colliders) - 1
    def aabox(s, x0, x1, y0, y1, z0, z1, surface=CONCRETE, flags=BULLETS | MOVE | SIGHT, tag="wall"): return s.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), 0, surface, flags, tag=tag)
    # ---- shelving
    def row(s, kinds, x, z, n, yaw=0, ends=3, loot=.4, holes=(), group=None, tag=""):
        """A straight run of n shelf sections along local X, centered on x, z. kinds: shelf names without 'shelf_'. holes: section numbers left out. ends: bit 1 = -X end cap, bit 2 = +X."""
        kinds = kinds.split() if isinstance(kinds, str) else kinds; c, sn = math.cos(yaw * D), math.sin(yaw * D); at = lambda t: (x + c * t, z - sn * t)
        LOOT = {"cereal", "cans", "bottles", "snacks", "cleaning", "toys_a", "home", "electro"}; HEAVY = dict(bottles=.72, cans=.68, snacks=.5)      # full shelves of these cost the most triangles and people grabbed them first
        x0 = -n * SEC / 2; run = None; first = None; r = s.r; spans = []
        for i in range(n + 1):
            solid = i < n and i not in holes
            if solid:
                k = kinds[(i * len(kinds)) // n] if len(kinds) <= n else r.choice(kinds); m = "shelf_" + k + ("_loot" if k in LOOT and r.random() < max(loot, HEAVY.get(k, 0)) else "")
                if k != "empty" and r.random() < (.30 if k in ("cleaning", "garden") else loot * .12): m = "shelf_empty"
                q = at(x0 + (i + .5) * SEC); ix = s.put(m, *q, yaw + (180 if r.random() < .5 else 0), solid=False, group=group, tag=tag); s.instances[ix]["flags"] &= ~NO_COLLIDE
                if run is None: run, first = i, ix
            elif run is not None: spans.append((run, i, first)); run = None
        for a, b_, ix in spans:
            t0, t1 = x0 + a * SEC, x0 + b_ * SEC
            if a == 0 and ends & 1: q = at(t0 - .225); j = s.put("shelf_end", *q, yaw + 90, solid=False, group=group, tag=tag); s.instances[j]["flags"] &= ~NO_COLLIDE; t0 -= .45
            if b_ == n and ends & 2: q = at(t1 + .225); j = s.put("shelf_end", *q, yaw - 90, solid=False, group=group, tag=tag); s.instances[j]["flags"] &= ~NO_COLLIDE; t1 += .45
            m = at((t0 + t1) / 2); s.box((m[0], 1.05, m[1]), ((t1 - t0) / 2, 1.05, .46), yaw, CARDBOARD, FULL_THIN, ix, tag="shelf_run")
        s.rows.append(dict(x=x, z=z, yaw=yaw, n=n, holes=tuple(holes)))
    def racks(s, x, z, n, yaw=0, kinds="ab", group=None):
        """A run of tall pallet racks against a wall; one collision box for the run."""
        c, sn = math.cos(yaw * D), math.sin(yaw * D); first = None
        for i in range(n):
            t = (i - (n - 1) / 2) * 2.7; j = s.put("rack_full_" + s.r.choice(kinds.replace("_", "")) if kinds[i % len(kinds)] != "_" else "rack_pallet", x + c * t, z - sn * t, yaw, solid=False, group=group); s.instances[j]["flags"] &= ~NO_COLLIDE; first = j if first is None else first
        s.box((x, 2.3, z), (n * 1.35, 2.3, .55), yaw, CARDBOARD, BULLETS | MOVE | SIGHT, first, tag="rack_run")
    def partition(s, x, z, yaw=0, kind="plain"):
        """Free-standing display wall, 3 m long and 2.4 m high; front faces -Z at yaw 0. kind: plain or mirror."""
        k = s.put("arch_partition_mirror" if kind == "mirror" else "arch_partition", x, z, yaw, solid=False, lm=10); s.instances[k]["flags"] &= ~NO_COLLIDE
        s.box((x, 1.2, z), (1.5, 1.2, .06), yaw, WOOD, FULL_THIN, k, tag="partition"); return k
    def car(s, mesh, x, z, yaw=0, **kw):
        """Cars are 4.6 m along X in docs/ASSETS.md. If the finished mesh runs along Z instead, turn it so the layout stays right."""
        h = mesh_head(mesh); turn = 90 if h is not None and (h["hi"] - h["lo"])[2] > (h["hi"] - h["lo"])[0] * 1.2 else 0; k = s.put(mesh, x, z, yaw, **kw)
        if turn: i = s.instances[k]; i["rot"] = rot_yaw((yaw + turn) * D) * i["scale"]
        return k
    # ---- walls
    def wall(s, name, x0, z0, x1, z1, y1, openings=(), t=.3, y0=0.0, inner="hall", outer="out", group=None, solid=True):
        """Straight wall along X or Z. (x0,z0)-(x1,z1) is the INSIDE face line; walk around the room clockwise on the plan (north wall west to east) and the body grows outward.
        openings: (center as a world x or z, width, height[, sill])."""
        L = math.hypot(x1 - x0, z1 - z0); dx, dz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = dz, -dx                  # n points away from the room
        w = dict(name=name, x0=x0, z0=z0, x1=x1, z1=z1, y0=y0, y1=y1, t=t, L=L, d=(dx, dz), n=(nx, nz), openings=sorted(((o[0] - x0) * dx if abs(dx) > .5 else (o[0] - z0) * dz, *o[1:], *((0.0,) * (4 - len(o)))) for o in openings), inner=inner, outer=outer, group=group); s.walls.append(w)
        if not solid: return w
        def seg(a, b_, h0, h1):
            if b_ - a < .01 or h1 - h0 < .01: return
            m = (a + b_) / 2; s.box((x0 + dx * m + nx * t / 2, (h0 + h1) / 2, z0 + dz * m + nz * t / 2), ((b_ - a) / 2, (h1 - h0) / 2, t / 2) if abs(dx) > .5 else (t / 2, (h1 - h0) / 2, (b_ - a) / 2), 0, CONCRETE, tag="wall:" + name)
        at = 0.0
        for c, wd, ht, sill in w["openings"]: seg(at, c - wd / 2, y0, y1); seg(c - wd / 2, c + wd / 2, sill + ht, y1); seg(c - wd / 2, c + wd / 2, y0, sill); at = c + wd / 2
        seg(at, L, y0, y1); return w
    def block(s, x0, z0, x1, z1, h=3.0, t=.2, clip=6.0):
        """Free-standing block wall along X or Z, centered on the line, with a concrete cap. clip: nobody climbs over it below this height."""
        a, b_, c, d = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1); q = (a - t / 2, b_ + t / 2, c - t / 2, d + t / 2); s.blocks.append(dict(x0=q[0], x1=q[1], z0=q[2], z1=q[3], h=h)); s.aabox(q[0], q[1], 0, h, q[2], q[3], CONCRETE, tag="block")
        if clip > h: s.aabox(q[0], q[1], h, clip, q[2], q[3], METAL, MOVE, "clip")
    def fence(s, x0, z0, x1, z1, n, screen=False, bent=(), h=3.0):
        """Chain-link fence in n panels. screen: green cloth on it, so nobody can look through."""
        s.fences.append(dict(x0=x0, z0=z0, x1=x1, z1=z1, n=n, screen=screen, bent=bent)); a, b_, c, d = min(x0, x1) - .05, max(x0, x1) + .05, min(z0, z1) - .05, max(z0, z1) + .05; s.aabox(a, b_, 0, h, c, d, CLOTH if screen else METAL, FULL_THIN if screen else MOVE | THIN, tag="fence"); s.aabox(a, b_, h, 6.0, c, d, METAL, MOVE, "clip")
    def clip(s, x0, x1, z0, z1, y1=6.0, tag="clip"): return s.aabox(x0, x1, 0, y1, z0, z1, METAL, MOVE, tag)          # stops people, not bullets or sight
    # ---- lights and markers
    def light(s, kind, group, pos, color, intensity, radius=12.0, dir=(0, -1, 0), size=(.05, .05), cone=(40, 60), flicker=0.0):
        """intensity = irradiance x distance^2 straight in front of the lamp (docs/changes/map.md). kind: sphere, spot, rect. cone = inner and outer half angle in degrees."""
        d = np.array(dir, float); d /= np.linalg.norm(d); s.lights.append(dict(type={"sphere": 0, "spot": 1, "rect": 2}[kind], group=group, pos=np.array(pos, float), dir=d, color=np.array(color, float), intensity=intensity, radius=radius, size=size, cos_in=math.cos(cone[0] * D), cos_out=math.cos(cone[1] * D), flicker=flicker))
    def mark(s, kind, name, x, z, yaw=0, y=0.0, a=0.0, b=0.0, c=0.0): s.markers.append(dict(kind=kind, name=name, pos=np.array([x, y, z], float), yaw=wrap(yaw * D), a=a, b=b, c=c))
FULL_THIN = BULLETS | MOVE | SIGHT | THIN
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
