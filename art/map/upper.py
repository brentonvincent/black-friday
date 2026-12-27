"""The second level of the store: steel walkways over the main aisles, a gallery in the loading dock, the security office above the entrance and a storage loft on the pharmacy's stock room.
Enemies, robot dogs and players use the stairs; ladders are for players only. The tables are the plan: collision and markers are made from them here, the visible steel in upper_look.py. Heights in meters above the floor of the store."""
import math
import numpy as np
from store import *
HALL, DOCK_UP = 3.2, 2.9                                    # floors: walkways, office and loft | gallery in the dock (its roof is lower)
GRATE, PLATE = "grate", "plate"                             # steel grating: carries people, bullets and looks go through it, so nobody is safe up there | closed floor
THICK, RAIL_H, RISE, RUN, CAGE = .12, 1.05, .19, .29, 2.3              # floor, handrail, one step
DECKS = {                                                   # name: x0, x1, z0, z1, height, floor. Decks that touch are one floor; handrails grow along every open edge
    "west": (-19.9, -18.3, -32.0, 11.4, HALL, GRATE), "east": (18.7, 20.3, -32.0, 11.4, HALL, GRATE), "cross": (-18.3, 18.7, 9.8, 11.4, HALL, GRATE), "middle": (-.8, .8, 11.4, 27.5, HALL, GRATE),
    "office": (-9.2, 9.2, 27.5, 32.0, HALL, PLATE), "office_landing": (9.2, 10.0, 30.5, 31.9, HALL, GRATE), "dock": (-20.0, 22.0, -34.1, -32.3, DOCK_UP, PLATE),
    "link_a": (20.3, 32.0, 9.8, 11.4, HALL, GRATE), "link_b": (30.4, 32.0, 11.4, 21.8, HALL, GRATE), "link_c": (32.0, 33.6, 20.2, 21.8, HALL, GRATE), "loft_landing": (30.4, 32.0, 26.4, 27.8, HALL, GRATE)}
LOFT, HATCH = (32.0, 48.0, 21.8, 32.0), (44.7, 45.7, 25.2, 26.2)         # the lid of the stock room is the floor of the loft; the hatch in it, in line with the door of the room: whoever walks straight on is on the ladder
HOLE = (HATCH[0], HATCH[1], HATCH[2], HATCH[3] + .16)          # the opening one sees: a little longer, because the ladder stands in it
STAIRS = {                                                  # name: x, z of the middle of the top edge, way down (dx, dz), width, height of the top
    "toys": (-18.3, -11.95, 1, 0, 1.4, HALL), "center_w": (-17.5, 11.4, 0, 1, 1.4, HALL), "apparel": (18.7, -11.95, -1, 0, 1.4, HALL), "center_e": (17.9, 11.4, 0, 1, 1.4, HALL),
    "office": (10.0, 31.2, 1, 0, 1.4, HALL), "dock_w": (-19.25, -34.1, 0, -1, 1.4, DOCK_UP), "dock_e": (21.25, -34.1, 0, -1, 1.4, DOCK_UP), "loft": (31.1, 26.4, 0, -1, 1.4, HALL)}
LADDERS = {                                                 # name: x, z in the plane of the rungs, the way a climber looks (degrees), height
    "office": (-9.42, 30.3, -90, HALL), "toys": (-20.02, 3.2, -90, HALL), "apparel": (20.42, -.8, 90, HALL), "checkout": (.92, 23.2, 90, HALL), "dock": (15.6, -34.22, 180, DOCK_UP), "stock_room": (45.2, 26.3, 180, HALL)}
DOORS_UP = [(-19.1, 1.4, 2.2, HALL), (19.5, 1.4, 2.2, HALL)]                          # from the walkways through the back wall of the hall onto the gallery: openings of the wall hall_n
OFFICE = dict(x=9.2, z0=27.5, z1=32.0, top=5.75, t=.1, front=[(-8.6, -1.3), (1.3, 8.6)], sill=.95, head=2.15, door=1.5, side_w=(29.6, 31.0), side_e=(30.55, 31.85))      # windows to the hall in the front, one door in each of the three walls
def steps(q):
    """The steps of one staircase from the top down: x0, x1, z0, z1, y. The first one lies one step below the floor."""
    x, z, dx, dz, w, top = q; n = round(top / RISE); up = top / n; out = []
    for i in range(1, n): a, b_ = (i - 1) * RUN, i * RUN; out.append((min(x + dx * a, x + dx * b_) if dx else x - w / 2, max(x + dx * a, x + dx * b_) if dx else x + w / 2, min(z + dz * a, z + dz * b_) if dz else z - w / 2, max(z + dz * a, z + dz * b_) if dz else z + w / 2, top - i * up))
    return out
def edges():
    """Open edges of all floors, where a handrail belongs: (x0, z0, x1, z1, height). Stairs, ladders and neighbouring floors leave a gap."""
    F = [(a, b_, c, d, y) for a, b_, c, d, y, _ in DECKS.values()] + [(*LOFT, HALL)]; gaps = []
    for x, z, dx, dz, w, top in STAIRS.values(): gaps.append((x - (.2 if dx else w / 2), x + (.2 if dx else w / 2), z - (.2 if dz else w / 2), z + (.2 if dz else w / 2), top))
    for x, z, a, top in LADDERS.values(): fx, fz = -math.sin(a * D), -math.cos(a * D); gaps.append((x - (.4 if abs(fx) > .5 else .42), x + (.4 if abs(fx) > .5 else .42), z - (.4 if abs(fz) > .5 else .42), z + (.4 if abs(fz) > .5 else .42), top))
    for x, w, _, sill in DOORS_UP: gaps.append((x - w / 2, x + w / 2, -32.6, -31.7, sill))
    out = []; add = lambda s_, x0, z0, x1, z1, y, nx, nz: out.append((x0, z0, x1, z1, y, nx, nz))
    for k, (a, b_, c, d, y) in enumerate(F):
        for along, fix, lo, hi, n in (("x", c, a, b_, -1), ("x", d, a, b_, 1), ("z", a, c, d, -1), ("z", b_, c, d, 1)):
            free = [(lo, hi)]
            def cut(p, q): free[:] = [r for u, v in free for r in ((u, min(v, p)), (max(u, q), v)) if r[1] - r[0] > .02]
            for j, (e, f, g, h, y2) in enumerate(F):        # another floor goes on here
                if j != k and abs(y - y2) < .45 and (g - .05 <= fix + n * .08 <= h + .05 if along == "x" else e - .05 <= fix + n * .08 <= f + .05): cut(*((e, f) if along == "x" else (g, h)))
            for e, f, g, h, y2 in gaps:
                if abs(y - y2) < .45 and (g <= fix <= h if along == "x" else e <= fix <= f): cut(*((e, f) if along == "x" else (g, h)))
            for u, v in free: out.append((u, fix, v, fix, y) if along == "x" else (fix, u, fix, v, y))
    x0, x1, z0, z1 = HATCH; return out + [(x0, z0, x1, z0, HALL), (x0, z0, x0, z1, HALL), (x1, z0, x1, z1, HALL)]
def rails(s):
    """The edges without the parts that run along a wall, a column or a tall rack."""
    B = [(c["c"], c["h"], c["yaw"]) for c in s.colliders if c["flags"] & MOVE and c["tag"] not in ("clip", "rail") and c["c"][1] + c["h"][1] > 3.9 and c["c"][1] - c["h"][1] < 3.6]; out = []
    def solid(x, y, z): return any(abs((x - c[0]) * math.cos(a) - (z - c[2]) * math.sin(a)) <= h[0] and abs((x - c[0]) * math.sin(a) + (z - c[2]) * math.cos(a)) <= h[2] and abs(y - c[1]) <= h[1] for c, h, a in B)
    for x0, z0, x1, z1, y in edges():
        n = max(1, round((x1 - x0 + z1 - z0) / .1)); at = [((x0 + (x1 - x0) * (i + .5) / n), (z0 + (z1 - z0) * (i + .5) / n)) for i in range(n)]; side = (0, 1) if z0 == z1 else (1, 0); shut = [any(solid(x + k * side[0], y + .6, z + k * side[1]) for k in (-.16, -.05, .05, .16)) for x, z in at]; a = None
        for i in range(n + 1):
            if i < n and not shut[i]: a = i if a is None else a
            elif a is not None:
                if i - a > 1: out.append((x0 + (x1 - x0) * a / n, z0 + (z1 - z0) * a / n, x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, y))
                a = None
    return out
def build(s):
    for n, (x0, x1, z0, z1, y, kind) in DECKS.items(): s.aabox(x0, x1, y - THICK, y, z0, z1, GRATING if kind == GRATE else CLOTH if n == "office" else METAL, MOVE if kind == GRATE else BULLETS | MOVE | SIGHT, tag="deck")
    for q in STAIRS.values():
        st = steps(q); w = q[4]; ew = q[2] != 0
        for x0, x1, z0, z1, y in st: s.aabox(x0, x1, y - .05, y, z0, z1, METAL, MOVE, tag="step")
        low = sorted((a for a in st if a[4] - .05 < CAGE), key=lambda a: a[4])      # wire mesh closes the low corner below the stairs: nobody hits his head, nobody hides in there, and one can shoot through it
        for i in range(0, len(low), 3): g = low[i:i + 3]; s.aabox(min(a[0] for a in g), max(a[1] for a in g), 0, g[0][4] - .05, min(a[2] for a in g), max(a[3] for a in g), METAL, MOVE, tag="cage")
        for i in range(0, len(st), 3):                      # handrails on both sides, in pieces of three steps
            g = st[i:i + 3]; x0, x1, z0, z1 = min(a[0] for a in g), max(a[1] for a in g), min(a[2] for a in g), max(a[3] for a in g); lo, hi = g[-1][4], g[0][4]
            for k in (0, 1): s.aabox(*((x0, x1, lo, hi + .95, (z0, z1)[k] - .03, (z0, z1)[k] + .03) if ew else ((x0, x1)[k] - .03, (x0, x1)[k] + .03, lo, hi + .95, z0, z1)), METAL, MOVE, tag="rail")
    # the office: posts and lintels around the windows, closed ceiling. Below its floor is the lid of the entrance
    X, z0, z1, top, t = (OFFICE[k] for k in ("x", "z0", "z1", "top", "t")); W = lambda *b_: s.aabox(*b_, WOOD, FULL_THIN, tag="office"); y = HALL; sill, head = y + OFFICE["sill"], y + OFFICE["head"]
    fr = OFFICE["front"]; cut = [(-X, fr[0][0])] + [(fr[0][1], -OFFICE["door"] / 2), (OFFICE["door"] / 2, fr[1][0])] + [(fr[1][1], X)]
    for a, b_ in cut: W(a, b_, y, top, z0, z0 + t)
    for a, b_ in fr: W(a, b_, y, sill, z0, z0 + t)
    G = BULLETS | MOVE | THIN                                # glass: one box per pane, so that each bursts by itself; its frame is metal
    for a, b_ in fr: s.aabox(a, b_, sill, sill + .04, z0, z0 + t, METAL, G, "glazing"); s.aabox(a, b_, head - .04, head, z0, z0 + t, METAL, G, "glazing")
    for x0, x1, gone in panes():
        s.aabox(x0 - .05, x0, sill, head, z0, z0 + t, METAL, G, "glazing")
        if not gone: s.aabox(x0, x1, sill + .04, head - .04, z0, z0 + t, GLASS, G, "glazing")
    W(-X, X, head, top, z0, z0 + t)
    for sx, (a, b_) in ((-1, OFFICE["side_w"]), (1, OFFICE["side_e"])):
        x0, x1 = (-X, -X + t) if sx < 0 else (X - t, X); W(x0, x1, y, top, z0 + t, a); W(x0, x1, y, top, b_, z1); W(x0, x1, head, top, a, b_)
    s.aabox(-X, X, top, top + .1, z0, z1, METAL, tag="roof"); s.aabox(-9, 9, 2.73, 5.2, 32.21, 32.25, METAL, MOVE, "clip")          # nobody climbs out through the broken upper panes of the front
    s.rails_up = rails(s)                                   # the drawn handrails follow this list, whatever furniture comes later
    for x0, z0, x1, z1, y in s.rails_up: s.aabox(min(x0, x1) - .03, max(x0, x1) + .03, y, y + RAIL_H, min(z0, z1) - .03, max(z0, z1) + .03, METAL, MOVE, tag="rail")
    for n, (x, z, a, h) in LADDERS.items(): ew = abs(math.sin(a * D)) > .5; s.aabox(x - (.03 if ew else .25), x + (.03 if ew else .25), 0, h, z - (.25 if ew else .03), z + (.25 if ew else .03), METAL, MOVE, tag="ladder"); s.mark("ladder", n, x, z, a, y=0, a=h, b=.5)
    furniture(s); marks(s)
THINGS = {                                                  # what stands upstairs and stops people: mesh of upper_parts.py, x, z of the middle of its back, yaw (its front looks along +Z at 0), surface, boxes (x0, x1, y0, y1, z0, z1) seen from its back
    "console": ("arch_up_console", 0.0, 31.90, 180, METAL, [(-2.2, 2.2, 0, 2.32, 0, .44), (-2.2, 2.2, 0, .78, .44, 1.14)]), "dvr": ("arch_up_dvr", 2.62, 31.90, 180, METAL, [(-.3, .3, 0, 2.0, 0, .62)]),
    "med": ("arch_up_cabinet", 4.30, 31.90, 180, METAL, [(-.8, .8, 0, .92, 0, .46)]), "coffee": ("arch_up_cabinet", -7.60, 31.90, 180, METAL, [(-.8, .8, 0, .92, 0, .46)]), "lockers": ("arch_up_lockers", -9.10, 28.58, 90, METAL, [(-.96, .96, 0, 1.95, 0, .48)]),
    "desk_w": ("arch_up_desk", -7.28, 27.62, 0, WOOD, [(-.85, .85, 0, .76, 0, .70)]), "desk_e": ("arch_up_desk", 7.28, 27.62, 0, WOOD, [(-.85, .85, 0, .76, 0, .70)]), "filing": ("arch_up_filing", 9.10, 28.42, -90, METAL, [(-.70, .70, 0, .74, 0, .60)]), "lost": ("arch_up_lost", 9.10, 29.74, -90, CARDBOARD, [(-.44, .44, 0, .74, .04, .70)]),
    "chair_a": ("arch_up_chair", -.95, 30.42, 160, CLOTH, [(-.24, .24, 0, 1.02, -.24, .24)]), "chair_b": ("arch_up_chair", 1.15, 30.36, 214, CLOTH, [(-.24, .24, 0, 1.02, -.24, .24)]), "chair_c": ("arch_up_chair", -7.10, 28.72, 24, CLOTH, [(-.24, .24, 0, 1.02, -.24, .24)]),
    "backdrop": ("arch_up_backdrop", 43.2, 27.3, -90, WOOD, [(-1.53, 1.53, 0, 2.33, -.07, .05), (.76, 1.28, 0, 1.58, .42, .50)]), "throne": ("arch_up_throne", 42.7, 27.3, -90, WOOD, [(-.60, .60, 0, .42, 0, 1.0), (-.48, .48, .42, 1.6, .03, .23), (-.48, .48, .42, .79, .23, .86)]), "camp": ("arch_up_camp", 42.45, 22.62, 14, WOOD, [(-.26, .26, 0, .58, -.20, .20)]), "tarp": ("arch_up_tarp", 36.3, 26.9, 82, PLASTIC, [(-.78, .78, 0, 1.12, .0, 1.02)]),
    "shelf_a": ("arch_up_shelf_a", 37.9, 31.94, 180, METAL, [(-1.22, 1.22, 0, 2.2, 0, .62)]), "shelf_b": ("arch_up_shelf_b", 40.36, 31.94, 180, METAL, [(-1.22, 1.22, 0, 2.2, 0, .62)]), "shelf_c": ("arch_up_shelf_a", 47.94, 23.9, -90, METAL, [(-1.22, 1.22, 0, 2.2, 0, .62)])}
def furniture(s):
    """Things to hide behind upstairs."""
    y = HALL
    for n, (_, x, z, a, surface, boxes) in THINGS.items():
        c, sn = math.cos(a * D), math.sin(a * D)
        for x0, x1, y0, y1, z0, z1 in boxes: u, v = (x0 + x1) / 2, (z0 + z1) / 2; s.box((x + c * u + sn * v, y + (y0 + y1) / 2, z - sn * u + c * v), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), a, surface, FULL_THIN if n.startswith(("chair", "lost", "shelf", "backdrop")) else BULLETS | MOVE | SIGHT, tag="upstairs")
    s.put("sofa", -4.5, 31.42, 0, y=y, on=True)              # somebody carried it up from the showroom
    s.put("armchair", 41.62, 23.05, 8, y=y, on=True)         # and the night guard this one: from here he saw the whole hall
    for m, x, z, a in (("pallet_boxes_a", 35.4, 23.0, 4), ("pallet_boxes_b", 36.9, 23.1, -3), ("pallet_wrap", 39.6, 26.0, 88), ("pallet_boxes_a", 39.5, 27.4, 92), ("pallet_boxes_a", 34.2, 28.6, 12), ("pallet_boxes_b", 34.3, 30.2, 5), ("pallet_tvs", 44.2, 30.9, 0), ("pallet_boxes_a", 42.6, 31.0, 2), ("pallet_wrap", 44.2, 23.0, 0), ("pallet_boxes_b", 47.2, 30.2, 90)): s.put(m, x, z, a, y=y, on=True)
def panes():
    """The windows of the office: edges of their panes from west to east, and which are gone from the start (nobody has to shoot his own hole first)."""
    out = []
    for k, (a, b) in enumerate(OFFICE["front"]): n = round((b - a) / 1.46); q = [a + (b - a) * i / n for i in range(n + 1)]; out += [(x0 + .025, x1 - .025, (k, i) in ((0, 2), (0, 3), (1, 2))) for i, (x0, x1) in enumerate(zip(q, q[1:]))]
    return out
def marks(s):
    y, d = HALL, DOCK_UP
    for i, (x, z, h) in enumerate(((-19.1, -28, y), (-19.1, -4, y), (-19.1, 9, y), (0, 10.6, y), (0, 22, y), (0, 28.6, y), (-7.2, 30.4, y), (7.4, 30.2, y), (19.5, 6, y), (19.5, -6, y), (19.5, -28, y), (26, 10.6, y), (31.2, 16, y), (38.6, 24.6, y), (45.6, 29, y), (-8, -33.2, d), (12, -33.2, d))): s.mark("patrol", "upper", x, z, 0, y=h, a=i)
    for i, (x, z, a) in enumerate(((-19.1, -4, -90), (-19.1, -20, 90), (19.5, -6, 90), (19.5, -22, -90), (4, 10.6, 0), (-5, 28.3, 0), (5, 28.3, 0), (38.6, 22.7, 0), (32.8, 25.2, 90))): s.mark("sniper_nest", f"upper_{i}", x, z, a, y=y)      # marksmen up there: long views, and no cover
    for n, x, z, h in (("office", 8.0, 31.4, y), ("loft", 46.9, 23.0, y), ("dock_up", 6.0, -32.8, d)): s.mark("drink_spawn", n, x, z, y=h)
    for n, x, z, h in (("office", 4.0, 31.66, y + .93), ("loft", 42.6, 31.0, y + 1.25)): s.mark("med_spawn", n, x, z, 0, y=h)
if __name__ == "__main__":
    import layout; s = layout.build(); L = [c for c in s.colliders if c["tag"] in ("deck", "step", "rail", "office", "ladder")]; print(len(s.colliders), "colliders,", len(L), "of them upstairs"); [print(tuple(round(v, 2) for v in r)) for r in rails(s)]
