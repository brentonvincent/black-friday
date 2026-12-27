"""The floating base as something one can walk on: every collision box and every marker, straight from docs/maps/carrier.py. What it looks like is in look.py.
layout.build(write) -> Place. Decks: 0 m (hall, landing deck) and -6 m (walks, trays, burner room, hangar); -.95 m is the Lookout."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from base import *
import shell
C = plan("carrier"); UP, DOWN, PIT = C.UP, C.LOW, C.PIT
AREAS = list(C.AREAS)                                       # slots 0 to 10 in the order of the plan; slot 11 is the docks, and its lamps are the glow of the bells
ROOF_TOP = 9.2                                              # the slab over the hall is 1.2 m thick
ROOF = [((-30.5, 30.5, -14, 14.5), None), ((-22, 22, -22.5, -14), None), (None, [(-30.5, -14), (-22, -22.5), (-22, -14)]), (None, [(30.5, -14), (22, -14), (22, -22.5)])]
HATCHES = [C.EYE] + [(x - a / 2, x + a / 2, z - b / 2, z + b / 2) for x, z, a, b in C.ROOF_LIGHTS]
SURFACE = dict(desk=METAL, console=METAL, chute=METAL, belt=METAL, winch=METAL, cabinet=METAL, flask=METAL, container=METAL, rack=CARDBOARD, pallet=CARDBOARD, pallet_high=CARDBOARD, pod=PLASTIC)
BLOCKS = {(k, x, z, C.UP) for k, x, z, a in C.COVER[C.UP] if z > 14 and k in C.CRUSH}          # pallets and pods on the landing deck, the tank rolls them flat: markers "block" (blocks.py) instead of boxes and models
LEDGE = (-10.9, 10.9, -24.4, -22.5)                         # roof over the part of the burner room that stands out from under the hull
near_well = lambda x, z: -7.3 < x < 7.3 and -11.3 < z < 3.3
def thick(kind, y, area): return .15 if area == "dock" else {UP: UP - C.BELLY, PIT: PIT - C.BELLY, DOWN: .5}[y] if kind == C.CONCRETE else .14 if kind == C.PLATE else .10
def floor_below(x, z, y): return any(abs(h - y) < .1 and within(p, x, z) for _, p, h, _, _ in FLOORS)
FLOORS = C.floors()

def cover(s, kind, x, z, a, y):
    """One piece of cover: its boxes. Where a thing is hollow or has a lower part, the boxes follow what one sees."""
    w, d, h = C.KINDS[kind]; su = SURFACE.get(kind, CONCRETE); q = lambda u, v, ww, dd, y0, y1, fl: s.solid(*at(x, z, a, u, v), ww, dd, a, y + y0, y + y1, su, fl, tag="cover:" + kind)
    if kind in ("console", "chute"): v = -d * .34; q(0, 0, w, d, 0, .80, FULL | LOW); q(0, v, w, d * .32, .80, h, FULL)          # a wall of screens, or the mouth of a chute, behind a table
    elif kind in ("barrier", "wall"): q(0, 0, w, d * .82, 0, h, FULL | LOW)          # they lean in towards the top
    else: q(0, 0, w, d, 0, h, FULL | (LOW if h <= 1.36 else 0) | (THIN if kind.startswith("pallet") else 0))          # bullets go through cartons, as in the store
def collision(s):
    shell.floors(s, FLOORS, thick)
    for n, d in C.ways_in().items():                        # tunnels and parked transports: roofs
        if n in C.DOCKS:
            for p in d["floors"]:
                for x, z, w, dd, a in boxes_in(p): s.solid(x, z, w, dd, a, d["y"] + C.TUNNEL["height"], d["y"] + C.TUNNEL["height"] + .3, METAL, tag="dock roof")
        else: x, z, w, dd, a = d["body"]; s.solid(x, z, w + .3, dd + .3, a, 3.6, 3.95, METAL, tag="lighter")
    for what, x, z, w, d, a, y0, y1 in C.solids():
        if (what, x, z, y0) in BLOCKS: continue             # blocks.py
        if what in C.KINDS and (what, w, d) == (what, *C.KINDS[what][:2]) and abs(y1 - y0 - C.KINDS[what][2]) < 1e-6 and y0 in C.COVER: cover(s, what, x, z, a, y0)
        elif what in ("shop", "vending"): s.solid(x, z, w, d, a, y0, y1, METAL, FULL | (LOW if y1 - y0 <= 1.36 else 0), tag=what)
        elif what == "drum": x0, x1, y, zz, r = C.ANCHOR["drum"]; shell.axle(s, x0, x1, y, zz, r, tag="anchor")
        else: s.solid(x, z, w, d, a, y0, y1, METAL if what in ("dock wall", "lighter") else CONCRETE, tag=what)
    for kind, x, z, r, y0, y1 in C.ROUND:
        if kind == "cable": s.solid(x, z, .52, .52, 0, C.LOST - 6, y1, METAL, tag="anchor")
        elif kind == "mast": s.solid(x, z, 2 * r, 2 * r, 0, ROOF_TOP, y1, METAL, tag="mast")
        else: shell.drum(s, x, z, r, y0, y1, METAL if kind == "tray_bell" else CONCRETE, n=2 if kind == "tray_bell" else 4, tag=kind)
    for n in C.STAIRS:
        t = C.steps(n); foot = C.STAIRS[n][6]; shell.steps(s, t, foot, solid=foot == PIT, below=lambda x, z, y=foot: floor_below(x, z, y))
        if foot != PIT: shell.stair_rails(s, t)
    for n, (x, z, a, foot, top) in C.LADDERS.items(): shell.ladder(s, n, x, z, a, foot, top)
    s.rails, s.parapets, s.orange = [], [], []
    for x0, z0, x1, z1, y, kind, ok in C.edges():
        if not ok: s.orange.append((x0, z0, x1, z1, y, kind)); continue
        if math.dist((x0, z0), (x1, z1)) < .12: continue
        if kind == C.CONCRETE and y == UP and not near_well((x0 + x1) / 2, (z0 + z1) / 2): s.parapets.append((x0, z0, x1, z1, y)); shell.parapet(s, x0, z0, x1, z1, y)
        else: s.rails.append((x0, z0, x1, z1, y)); shell.rail(s, x0, z0, x1, z1, y)
    s.rails.append((-14, -21.95, 14, -21.95, PIT)); shell.rail(s, -14, -21.95, 14, -21.95, PIT)          # the sill of the big window: no glass, a handrail
    for rect, poly in ROOF:
        parts = [rect] if rect else [poly]
        if rect:
            for h in HATCHES: parts = [q for p in parts for q in C.minus(p, h)]
        for p in parts:
            for x, z, w, d, a in boxes_in(C.corners(p) if rect else p): s.solid(x, z, w, d, a, C.ROOF, ROOF_TOP, CONCRETE, tag="roof")
    s.aabox(LEDGE[0], LEDGE[1], C.BELLY, PIT, LEDGE[2], LEDGE[3], CONCRETE, tag="roof")
    for i, (x, z, a, b) in enumerate(C.ROOF_LIGHTS): s.aabox(x - a / 2, x + a / 2, ROOF_TOP - .24, ROOF_TOP - .18, z - b / 2, z + b / 2, GLASS, BULLETS | THIN, tag=f"skylight_{i}")
def markers(s):
    for i, (x, z, a) in enumerate(C.START): s.mark("player_spawn", f"p{i}", x, z, a, y=UP)
    shell.zones(s)
    for n, area in (("out_w", "west"), ("out_e", "trays"), ("stern_w", "south"), ("hangar", "hangar"), ("well_w", "ring"), ("well_e", "ring")):          # a stair belongs to the area at its foot
        q = C.steps(n); x0, x1, z0, z1 = min(v[0] for v in q), max(v[1] for v in q), min(v[2] for v in q), max(v[3] for v in q); s.mark("zone", SLOTS[s.slot(area)], (x0 + x1) / 2, (z0 + z1) / 2, 0, y=DOWN, a=(x1 - x0) / 2, b=(z1 - z0) / 2, c=s.group(area))
    for n, d in C.ways_in().items():                        # c = 1: straight in, they stand behind a corner. b: the side they come from (0 south, 1 east, 2 north, 3 west)
        x, z = d["mouth"]; bx, bz = d["body"][0], d["body"][1]; side = {"Stern": 0, "Pad West": 0, "Pad East": 0, "Hangar South": 0, "Dock East": 1, "Bow East": 2, "Bow West": 2, "Bow Hatch": 2}.get(n, 3)
        for u, v in d["men"]: s.mark("enemy_spawn", n, u, v, math.degrees(math.atan2(-(x - u), -(z - v))), y=d["y"], a=d["wave"], b=side, c=1)
        if n in C.DOCKS and d["wave"] < 4 or n == "Hangar South":
            u, v = d["men"][0]; s.mark("dog_spawn", n, u, v, math.degrees(math.atan2(-(x - u), -(z - v))), y=d["y"], a=max(3, d["wave"]), b=side, c=1)
    for i, (x, z, h) in enumerate(C.DRONES): s.mark("drone_spawn", f"air_{i}", x, z, 0, y=h, a=1)
    for i, (x, z) in enumerate(C.ROPES): s.mark("rope_spawn", f"skylight_{i}" if i < 4 else "eye", x, z, 0, y=UP, a=9.0, b=i if i < 4 else 4)
    for i, (x, z, a, b) in enumerate(C.ROOF_LIGHTS): s.mark("opening", f"skylight_{i}", x, z, 0, y=C.ROOF, a=a / 2, b=b / 2, c=1)
    for n, h, y in (("eye", C.EYE, C.ROOF), ("well", C.WELL, UP), ("hangar_stairs", C.HOLES["hangar_stairs"], UP)): s.mark("opening", n, (h[0] + h[1]) / 2, (h[2] + h[3]) / 2, 0, y=y, a=(h[1] - h[0]) / 2, b=(h[3] - h[2]) / 2)
    for i, (x, z, y) in enumerate(C.NESTS): s.mark("sniper_nest", f"nest_{i}", x, z, math.degrees(math.atan2(x, z + 4)) if y != UP or z < 14 else math.degrees(math.atan2(x, z - 26)), y=y)          # they look towards the middle of their deck
    for c, (area, x, z, a, y) in C.BREAKERS.items(): s.mark("breaker", C.AREAS[area][0], x, z, a, y=y, a=c - 1)
    s.mark("power_time", "Burners", 0, -20, y=DOWN, a=2, b=4, c=3)          # the fire goes out in four seconds and is back after three
    for n, (kind, x, z, a, y) in C.SHOPS.items(): s.mark(kind, n, x, z, a, y=y + {"buy_station": 1.1, "gun_laptop": 1.05, "tech_laptop": 1.05, "armor_counter": 1.1}.get(kind, 0))
    for x, z, y in C.VENDING: s.mark("vending", "Rush Hour", x, z, 180 if z < 0 else 0, y=y); s.mark("drink_spawn", "vending", x, z + (.9 if z < 0 else -.9), 0, y=y)
    for x, z, y in C.PICKUPS["medicine"]: s.mark("med_spawn", "shelf", x, z, 0, y=y)
    for i, (x, z, y) in enumerate(C.PICKUPS["carts"]): s.mark("cart_spawn", "cart", x, z, s.r.uniform(0, 360), y=y)
    for i, (x, z, y) in enumerate(DRINKS): s.mark("drink_spawn", "deck", x, z, 0, y=y)
    for i, (n, x, z, y) in enumerate(PATROL): s.mark("patrol", n, x, z, 0, y=y, a=i)
    x, z = C.TANK_IN; s.mark("tank_way", "in", x, z, 0, y=UP, a=0)
    s.mark("tank_ship", "stern", 0, 47, 0, y=UP)                             # the big lighter lets its ramp down here (ship.py; game/tank.cpp)
    for i, (x, z) in enumerate(C.TANK_STOPS): s.mark("tank_way", "loop", x, z, 0, y=UP, a=i + 1); s.mark("tank_stop", "stop", x, z, 0, y=UP, a=i + 1)
    for i, (n, (x, z, h)) in enumerate(C.AIR.items()): s.mark("air_spot", n.replace("the ", "")[:23], x, z, math.degrees(math.atan2(x, z + 4)), y=h, a=i)
    for i, (x, z, y) in enumerate(((0, -8.8, -16), (0, -8.8, -9), (0, -8.8, 1.8), (0, .6, 6.4), (0, .6, 13))): s.mark("air_way", "well", x, z, 0, y=y, a=i)
    for n, (x, z, y, yaw, pitch, fov) in CAMERAS.items(): s.mark("camera", n, x, z, yaw, y=y, a=pitch * D, b=2 * math.atan(math.tan(fov * D / 2) * 9 / 16))
DRINKS = [(-28.6, -8.8, UP), (28.8, -8.0, UP), (-2.0, 40.6, UP), (28.6, 38.4, UP), (-34.6, -20.0, DOWN), (32.4, -13.2, DOWN), (-10.0, -14.2, DOWN), (35.0, 14.6, DOWN)]          # beside the three machines: cans that somebody left
PATROL = [("upper", x, z, UP) for x, z in ((0, 7.4), (-12, 7.6), (-28, 9.6), (-27.4, -4), (-20.8, -8.4), (-24, -16.6), (-8, -13.4), (8, -13.4), (24, -16.6), (20.8, 1), (27.4, -4), (28, 9.6), (12, 7.6), (0, 16.2), (-22.6, 23), (-28, 33), (-12, 31), (-13, 40.4), (0, 45), (12, 32), (22.6, 27.4), (28.4, 35))] + \
         [("lower", x, z, DOWN) for x, z in ((-9, -12.8), (9, -12.8), (9, 5.4), (-9, 5.4), (-34.2, -14), (-34.2, 6), (-20, -19.6), (-28, -6.6), (-15, -7.8), (15.6, -17), (28.6, -13), (18.6, -4.6), (29, -3), (15, 4.2), (-28, 11.6), (-12, 11.6), (3, 11.4), (22, 11.6), (34, 13), (-2, -21.6), (5.6, -20.6), (-16, 17), (-1, 18.6), (13.6, 21.4), (3, 26))]
CAMERAS = {                                                 # name: x, z, eye height, yaw, pitch, wide angle. The first five are the pictures of the plan
    "start": (1.1, 9.0, 1.65, 3, 4, 80), "west_walk": (-34.3, -13.9, DOWN + 1.65, -119, -17, 80), "dispatch": (-24.6, -1.4, 1.65, -78, -1, 80), "lower_dark": (15.4, 11.9, DOWN + 1.65, 8, -5, 80), "outside": (-88, 78, 16, -49, -10, 62),
    "rim": (4.6, 4.4, 1.65, 28, -34, 80), "trays_east": (33.0, -1.0, DOWN + 1.65, 58, -8, 80), "deck_north": (-2.4, 41, 1.65, -4, 2, 80), "hangar": (17.4, 28.6, DOWN + 1.65, 58, -3, 80), "sorting": (24.6, -6.6, 1.65, 102, -1, 80), "burner": (5.2, -16.6, DOWN + 1.65, 52, -5, 80),
    "hero": (1.1, 9.0, 1.65, 3, 4, 80), "overview": (0, 34, 26, 0, -38, 80), "title": (-20.5, 41.0, 1.6, -33, 6, 70), "loading": (-88, 78, 16, -49, -10, 62), "lookout": (-9.4, -18.6, PIT + 1.65, -24, -3, 80), "stern": (0, 45.6, 1.65, 180, -14, 80)}
def bounds(): return ([-52, -15, -40], [52, 26, 62])
def build(write=True):
    s = Place("carrier", AREAS, FLOORS, bounds(), write); collision(s); markers(s); return s
