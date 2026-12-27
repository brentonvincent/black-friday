"""From the plan to something one can walk on: floors, walls, stairs, ladders and handrails as collision boxes, zone markers, and gray boxes for whatever has no model yet.
What it wants from a plan is little and the same for every map (see carrier.py): floors() -> (name, corner points, height, kind, area), solids, edges, stairs. A map with other shapes hands over lists of the same form."""
from base import *
KIND = {"concrete": (CONCRETE, FULL), "plate": (METAL, FULL), "grate": (GRATING, MOVE)}      # what a floor is made of. Bullets and looks go through a grating, feet do not
RAIL, HEAD = 1.05, 1.98                                     # height of handrails; below this one hits the head under a staircase

def floors(s, floors, deep):
    """deep(kind, height, area) = how thick the floor is."""
    for n, p, y, kind, area in floors:
        surface, flags = KIND[kind]
        for x, z, w, d, a in boxes_in(p): s.solid(x, z, w, d, a, y - deep(kind, y, area), y, surface, flags, tag="floor")
def steps(s, treads, foot, solid=False, below=None, tag="step"):
    """treads from the top down: x0, x1, z0, z1, height. solid: concrete down to the foot. Otherwise plates, and a cage of wire mesh closes the low corner below them wherever there is a floor (below(x, z)): nobody hits his head there."""
    for x0, x1, z0, z1, y in treads: s.aabox(x0, x1, foot if solid else y - .05, y, z0, z1, CONCRETE if solid else METAL, FULL if solid else MOVE, tag)
    if solid or not below: return
    low = [q for q in treads if q[4] - .05 - foot < HEAD and below((q[0] + q[1]) / 2, (q[2] + q[3]) / 2)]
    for i in range(0, len(low), 3):
        g = low[i:i + 3]; top = min(q[4] for q in g) - .05
        if top - foot > .05: s.aabox(min(q[0] for q in g), max(q[1] for q in g), foot, top, min(q[2] for q in g), max(q[3] for q in g), METAL, MOVE, "cage")
def stair_rails(s, treads, sides=(0, 1)):
    """Handrails on both sides of a stair, in pieces of three steps."""
    ew = abs(treads[0][0] - treads[-1][0]) > .01
    for i in range(0, len(treads), 3):
        g = treads[i:i + 3]; x0, x1, z0, z1 = min(q[0] for q in g), max(q[1] for q in g), min(q[2] for q in g), max(q[3] for q in g); lo, hi = g[-1][4], g[0][4] + .95
        for k in sides: s.aabox(*((x0, x1, lo, hi, (z0, z1)[k] - .03, (z0, z1)[k] + .03) if ew else ((x0, x1)[k] - .03, (x0, x1)[k] + .03, lo, hi, z0, z1)), METAL, MOVE, "rail")
def ladder(s, name, x, z, a, foot, top):
    """x, z: middle of the rungs; a: the way somebody looks who climbs it."""
    s.solid(x, z, .5, .06, a, foot, top, METAL, MOVE, tag="ladder"); s.mark("ladder", name, x, z, a, y=foot, a=top - foot, b=.5)
def rail(s, x0, z0, x1, z1, y, tag="rail"):
    """A handrail along an edge: feet and bodies stop, bullets and looks do not."""
    s.solid((x0 + x1) / 2, (z0 + z1) / 2, math.dist((x0, z0), (x1, z1)) + .06, .06, heading(x0, z0, x1, z1), y, y + RAIL, METAL, MOVE, tag=tag)
def parapet(s, x0, z0, x1, z1, y, thick=.3, wall=.78):
    """A low wall with a handrail on it: one can hide behind it."""
    L = math.dist((x0, z0), (x1, z1)) + .06; a = heading(x0, z0, x1, z1); s.solid((x0 + x1) / 2, (z0 + z1) / 2, L, thick, a, y, y + wall, CONCRETE, BULLETS | MOVE | LOW, tag="parapet"); s.solid((x0 + x1) / 2, (z0 + z1) / 2, L, .06, a, y + wall, y + RAIL, METAL, MOVE, tag="rail")
def drum(s, x, z, r, y0, y1, surface=CONCRETE, flags=FULL, n=4, tag="round"):
    """Something round that stands upright, made of n boxes across each other."""
    for i in range(n): s.solid(x, z, 2 * r * math.cos(math.pi / 2 / n), 2 * r * math.sin(math.pi / 2 / n), 180.0 * i / n, y0, y1, surface, flags, tag=tag)
def axle(s, x0, x1, y, z, r, surface=CLOTH, flags=FULL, n=4, tag="round"):
    """Something round that lies along x: n boxes of different height."""
    for i in range(n): a = math.pi * (i + .5) / (2 * n); s.aabox(x0, x1, y - r * math.sin(a), y + r * math.sin(a), z - r * math.cos(a), z + r * math.cos(a), surface, flags, tag)
def zones(s, outside=()):
    """One zone marker per floor, with its height. The smallest box over a place wins, so small rooms may overlap big ones."""
    for n, p, y, kind, area in s.floors:
        slot = s.slot(area); x0, x1, z0, z1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p); one = boxes_in(p); x, z, w, d, a = one[0] if len(one) == 1 else ((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.0)
        s.mark("zone", SLOTS[slot], x, z, a, y=y, a=w / 2, b=d / 2, c=group_of(slot))

# ---------------------------------------------------------------- gray boxes
LOOK = {CONCRETE: "concrete_rough", METAL: "arch_beam", GRATING: "arch_grating", CARDBOARD: "cardboard", WOOD: "wood_pallet", PLASTIC: "arch_plate", CLOTH: "arch_rail", GLASS: "arch_plate", DIRT: "concrete_rough", FLESH: "concrete_rough"}
def gray(s, tags=None, tile=12.0, prefix="gray"):
    """Shows collision boxes as they are, for everything that has no model yet: one mesh per square of the plan. tags: which ones, None = all that belong to no instance."""
    T = {}
    for c in s.colliders:
        if c["inst"] >= 0 or c["tag"] == "clip" or (tags is not None and c["tag"] not in tags): continue
        T.setdefault((math.floor(c["c"][0] / tile), int(c["c"][1] > -1.3), math.floor(c["c"][2] / tile)), []).append(c)
    for (i, k, j), L in sorted(T.items()):
        def fn(m, L=L):
            for c in L:
                h = c["h"]; mat = LOOK[c["surface"]]; top = {"Y": "concrete_polished"} if c["tag"] == "floor" and c["surface"] == CONCRETE else {"Y": "arch_plate"} if c["tag"] in ("floor", "step") and c["surface"] == METAL else {}
                with m.at(*c["c"], yaw=math.degrees(c["yaw"])): m.box(-h[0], h[0], -h[1], h[1], -h[2], h[2], mat if c["tag"] not in ("rail", "ladder") else "arch_rail", mats=top)
        x, z = (i + .5) * tile, (j + .5) * tile; y = 0.0 if k else -6.0; s.one(f"{prefix}_{'u' if k else 'l'}{i + 50:02d}{j + 50:02d}", fn, x, z, y=y, lm=5)
