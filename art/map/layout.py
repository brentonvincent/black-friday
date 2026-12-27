"""Value Center, floor plan: walls, shelving, props, collision, gameplay markers. Units are meters, angles degrees, game axes (+X east, +Z south, front door at the south wall).
Run art/map/build.py to write data/map/store.bfmap. Terminals, breakers and spawn places follow docs/DESIGN.md "Map"."""
from store import *
import outside, upper
from outside import LOT_Y, WEST, EAST, SOUTH, CURB_Z, RAMPS, ISLANDS, VERGES

COLUMNS = [(x, z) for z in (-24, -8, 8, 24) for x in (-42, -30, -18, -6, 6, 18, 30, 42)]
SKYLIGHTS = [                                               # x, z, size x, size z, cracked. Index = skylight number everywhere (rope spawns, broken-glass events)
    (0, 0, 12, 6, False), (-43, -13, 6, 3, True), (-12, -18.5, 6, 3, False), (28, -17, 6, 3, True), (34, 2.5, 6, 3, False), (-33, 13.5, 6, 3, False), (21, 15.5, 6, 3, False)]
STRIP_DOORS = [(-10, 3.6, 3.0), (12, 3.6, 3.0)]
ROLL_DOORS = [(-61.9, 3.4, 3.6), (-57.9, 3.4, 1.7), (-53.9, 3.4, 1.1)]                    # x, width, free height below the curtain: the second one hangs low, the third one is stuck
BAY_H, PIT = 3.6, (-61.9, 4.6, 1.0, 4.0)                    # height of the three openings; oil pit: x, z, size x, size z
TRAILERS = [-13.5, -8.5]
ROOF_Y, TRUSS_Y = 8.6, 6.6

def shell(s):
    """Walls, floors, roof and everything that keeps people inside."""
    H = ROOF_Y
    s.wall("hall_n", -48, -32, 48, -32, H, [(-44.5, 2.4, 2.5)] + STRIP_DOORS + [(25.5, 2.4, 2.5)] + upper.DOORS_UP, inner="hall", outer="back")
    s.wall("hall_e", 48, -32, 48, 32, H, [(-25.5, 3.2, 2.6), (-15.5, 3.2, 2.6), (6, 2.0, 2.3), (29, 1.6, 2.3)], inner="hall", outer="out")
    s.wall("hall_s", 48, 32, -48, 32, H, [(0, 18, 5.2)], inner="hall", outer="facade")
    s.wall("hall_w", -48, 32, -48, -32, H, [(27, 2.0, 2.4), (8, 3.0, 2.7), (-3, 4.6, 3.2)], inner="hall", outer="back")
    # loading dock and the two staff corridors behind the north wall
    s.wall("dock_n", -20, -46, 22, -46, 5.6, [(x, 2.8, 3.0) for x in TRAILERS] + [(18.5, 1.6, 2.3)], inner="dock", outer="out")
    s.wall("dock_e", 22, -46, 22, -32.3, 5.6, [(-34.1, 2.4, 2.5)], inner="dock", outer="back"); s.wall("dock_w", -20, -32.3, -20, -46, 5.6, [(-34.1, 2.4, 2.5)], inner="dock", outer="back")
    s.wall("corr_w_n", -46, -35.9, -20.3, -35.9, 3.1, [(-33, 1.4, 2.3)], inner="corridor", outer="out", t=.2); s.wall("corr_w_w", -46, -32.3, -46, -35.9, 3.1, [(-34.1, 1.6, 2.3)], inner="corridor", outer="out", t=.2)
    s.wall("corr_e_n", 22.3, -35.9, 28, -35.9, 3.1, inner="corridor", outer="out", t=.2); s.wall("corr_e_e", 28, -35.9, 28, -32.3, 3.1, [(-34.1, 1.6, 2.3)], inner="corridor", outer="out", t=.2)
    # auto center and the roof-access corridor
    s.wall("auto_n", -64, -10, -48.3, -10, 5.6, inner="auto", outer="out"); s.wall("auto_w", -64, 12, -64, -10, 5.6, inner="auto", outer="out")
    s.wall("auto_s", -48.3, 12, -64, 12, 5.6, [(x, w, BAY_H) for x, w, _ in ROLL_DOORS] + [(-50.2, 1.8, 2.4)], inner="auto", outer="facade")
    for x, w, free in ROLL_DOORS:
        if free < BAY_H: s.aabox(x - w / 2, x + w / 2, free, BAY_H, 12.08, 12.22, METAL, FULL_THIN, tag="curtain")
    s.wall("roof_w", -52, 30, -52, 12.3, 4.2, inner="corridor", outer="facade", t=.2); s.wall("roof_s", -48.3, 30, -52, 30, 4.2, [(-50.2, 1.6, 2.3)], inner="corridor", outer="facade", t=.2)
    # pharmacy stock room inside the hall (thin walls, 3 m, with a lid)
    s.wall("rx_w", 32.0, 32, 32.0, 21.8, 3.0, [(29.2, 1.8, 2.3)], inner="rx", outer="hall_low", t=.14); s.wall("rx_n1", 42.4, 21.8, 48, 21.8, 3.0, [(45.2, 1.8, 2.3)], inner="rx", outer="hall_low", t=.14)
    # floors: one slab under every room; the ground outside is made in outside.py
    s.aabox(-48.3, 48.3, -1, 0, -32.3, 32.3, CONCRETE, tag="floor"); s.aabox(-64.3, -48.3, -1, 0, -10.3, 12.3, CONCRETE, tag="floor"); s.aabox(-52.3, -48.3, -1, 0, 12.3, 32.3, CONCRETE, tag="floor"); s.aabox(-46.3, 28.3, -1, 0, -60, -32.3, CONCRETE, tag="floor")
    # roofs. The hall roof has holes for the skylights.
    holes = [(x - a / 2, x + a / 2, z - b_ / 2, z + b_ / 2) for x, z, a, b_, _ in SKYLIGHTS]
    for r in rects_minus((-48.3, 48.3, -32.3, 32.3), holes): s.aabox(r[0], r[1], ROOF_Y, ROOF_Y + .3, r[2], r[3], METAL, tag="roof")
    for i, (x, z, a, b_, _) in enumerate(SKYLIGHTS): s.aabox(x - a / 2, x + a / 2, ROOF_Y + .5, ROOF_Y + .56, z - b_ / 2, z + b_ / 2, GLASS, BULLETS | THIN, tag=f"skylight_{i}")
    for x0, x1, z0, z1, y in ((-20.3, 22.3, -46.3, -32.3, 5.6), (-46.3, -20.3, -36.2, -32.3, 3.1), (22.3, 28.3, -36.2, -32.3, 3.1), (-64.3, -48.3, -10.3, 12.3, 5.6), (-52.3, -48.3, 12.3, 30.3, 4.2)): s.aabox(x0, x1, y, y + .2, z0, z1, METAL, tag="roof")
    for x0, x1, z0, z1 in rects_minus(upper.LOFT, [upper.HATCH]): s.aabox(x0, x1, 3.0, 3.2, z0, z1, WOOD, tag="roof")          # the lid of the stock room is the floor of the loft
    for x0, x1, z0, z1, y0, y1 in ((-46.3, -20.3, -36.2, -32.3, 3.3, 6.0), (22.3, 28.3, -36.2, -32.3, 3.3, 6.0)): s.aabox(x0, x1, y0, y1, z0, z1, METAL, MOVE, "clip")          # the low roofs can be climbed from pallets, walls and shelves: nobody may stand up there (found and tested by phys: build/<you>/test_game_nav_border)
    for x, z in COLUMNS: s.box((x, 3.3, z), (.17, 3.3, .17), 0, METAL, tag="column"); s.box((x, .6, z), (.22, .6, .22), 0, METAL, tag="column_guard")
    for tx in TRAILERS:                                      # trailers stand outside the dock wall with their floor level with the dock
        k = s.put("trailer_box", tx, -52.35, 0, y=-1.2, on=True, flags=LIGHTMAPPED); s.instances[k]["flags"] &= ~NO_COLLIDE
        for bx in ((tx - 1.3, tx - 1.2, 0, 2.7, -58.3, -46.3), (tx + 1.2, tx + 1.3, 0, 2.7, -58.3, -46.3), (tx - 1.3, tx + 1.3, 0, 2.7, -58.4, -58.3), (tx - 1.3, tx + 1.3, 2.7, 2.8, -58.3, -46.3)): s.aabox(*bx, METAL, tag="trailer")
        s.put("pallet_boxes_b" if tx < -10 else "pallet_wrap", tx - .59, -57.78, 0); s.put("pallet_boxes_a", tx + .59, -57.78, 180); [s.put(n, tx + a, z, r, solid=False, tag="dressing") for n, a, z, r in (("box_b", .92, -55.6, 8), ("box_c", -.98, -50.2, 80), ("box_open", .84, -48.9, 95))]          # the load nobody came to fetch

def rects_minus(r, holes):
    """Cut rectangular holes out of a rectangle; returns rectangles (x0, x1, z0, z1)."""
    out = [r]
    for h in holes:
        nxt = []
        for a in out:
            if h[0] >= a[1] or h[1] <= a[0] or h[2] >= a[3] or h[3] <= a[2]: nxt.append(a); continue
            z0, z1 = max(a[2], h[2]), min(a[3], h[3])
            for q in ((a[0], a[1], a[2], h[2]), (a[0], a[1], h[3], a[3]), (a[0], h[0], z0, z1), (h[1], a[1], z0, z1)):
                if q[1] - q[0] > 1e-6 and q[3] - q[2] > 1e-6: nxt.append(q)
        out = nxt
    return out

def electronics(s):
    s.racks(-32.5, -31.4, 6, 180); s.put("pallet_tvs", -41.7, -31.2, 184); s.put("pallet_boxes_b", -47.2, -30.9, 92); s.put("pallet_boxes_a", -47.2, -29.6, 88)
    s.put("tv_wall", -30.8, -17.35, 0, group=TV); s.row("electro books electro electro", -30.8, -16.55, 4); s.row("electro", -31.2, -27.4, 5); s.row("electro books electro electro", -22.9, -24.4, 6, 90)
    # service pod: desk with the tech laptop facing the open floor, glass counters on both ends, open at the back
    s.put("service_desk", -29.2, -22.6, 90); s.put("glass_counter", -27.9, -24.45, 0); s.put("glass_counter", -27.9, -20.75, 180)
    s.put("laptop_tech", -29.2, -22.2, 90, y=1.05, on=True); s.mark("tech_laptop", "Tech Laptop", -29.2, -22.2, 90, y=1.05); s.put("basket_stack", -29.0, -23.9, 0, y=1.05, on=True)
    # open promo floor west of the department, low cover only: this is the long view of the hero shot
    for x, z, a in ((-35.2, -25.6, 4), (-39.4, -27.6, -6), (-46.0, -21.6, 88), (-46.0, -23.8, 92)): s.put("demo_table", x, z, a)
    s.put("pallet_boxes_a", -42.3, -17.0, 8); s.put("pallet_boxes_a", -43.7, -17.3, 2); s.put("pallet_boxes_b", -45.2, -16.9, -5); s.put("pallet_boxes_a", -38.9, -9.7, -12); s.put("pallet_boxes_a", -37.6, -9.4, -9); s.put("tv_fallen", -34.9, -14.4, 30)
    s.row("electro books", -25.7, -14.6, 3)

def home(s):
    s.racks(1.0, -31.4, 6, 180, "ab_a"); s.racks(-15.4, -31.4, 1, 180); s.racks(16.6, -31.4, 1, 180)
    # room sets on both sides of an inner street (z -22): the warm, readable part of the store
    P0 = lambda x, z, a=0, w=2: [s.partition(x + (i - (w - 1) / 2) * 3.0 * math.cos(a * D), z - (i - (w - 1) / 2) * 3.0 * math.sin(a * D), a) for i in range(w)]
    P0(-13.0, -27.4); s.put("bed_display", -14.3, -26.2, 180); s.put("bed_display", -11.4, -26.2, 180); s.put("lamp_floor", -12.85, -26.9, group=WARM); s.put("dresser", -9.7, -24.6, 90)
    P0(-3.6, -27.4); s.put("sofa", -3.6, -26.6, 180); s.put("armchair", -5.7, -25.0, 250); s.put("armchair", -1.5, -25.0, 115); s.put("lamp_floor", -5.4, -26.7, group=WARM)
    P0(5.2, -27.4); s.put("dining_set", 4.0, -25.7, 90); s.put("dining_set", 6.8, -25.6, 8); s.put("lamp_floor", 5.4, -26.9, group=WARM)
    P0(13.6, -27.4); s.put("kitchen_island", 12.2, -25.6, 0); s.put("kitchen_island", 15.3, -25.6, 0); s.put("dresser", 13.7, -27.05, 180)
    P0(-13.2, -16.1); s.put("sofa_b", -13.2, -17.0, 0); s.put("armchair", -15.3, -18.6, -65); s.put("lamp_floor", -11.7, -16.7, group=WARM); s.put("dresser", -10.4, -20.2, 90)
    P0(-4.4, -16.1); s.put("kitchen_island", -5.6, -18.2, 90); s.put("kitchen_island", -2.9, -18.2, 90); s.put("dresser", -4.2, -16.55, 0)
    P0(4.6, -16.1); s.put("sofa", 3.6, -17.0, 0); s.put("armchair", 6.6, -18.7, 82); s.put("lamp_floor", 5.5, -16.7, group=WARM)
    P0(13.4, -16.1); s.put("bed_display", 12.2, -17.4, 0); s.put("bed_display", 14.9, -17.4, 0); s.put("lamp_floor", 13.55, -16.8, group=WARM)
    s.partition(-8.6, -21.8, 90); s.partition(8.9, -20.6, 90)                                                             # two screens stop the view down the street
    s.row("home home books home", -12.2, -13.2, 6); s.row("home books home home", 12.2, -13.2, 6); s.put("pallet_tvs", -5.6, -13.3, 5); s.put("pallet_tvs", -4.2, -13.1, -6); s.put("pallet_boxes_b", 4.9, -13.2, 0)

def garden(s):
    s.put("gun_wall", 34.0, -31.86, 180, hang=True); s.put("gun_counter", 34.0, -29.6, 180); s.put("laptop_gun", 35.0, -29.6, 180, y=1.05, on=True); s.mark("gun_laptop", "Gun Laptop", 35.0, -29.6, 180, y=1.05)
    s.put("breaker_panel", 46.4, -31.86, 180, hang=True); s.mark("breaker", "Garden & Outdoor", 46.4, -31.86, 180, a=3)
    s.racks(41.3, -31.4, 2, 180); s.racks(28.4, -31.4, 1, 180)
    s.put("soil_pallet", 30.2, -26.6, 6); s.put("soil_pallet", 31.6, -26.4, -8); s.put("soil_pallet", 38.2, -28.0, 90); s.put("grill", 23.8, -28.0, -90); s.put("grill", 23.8, -26.4, -90); s.put("grill", 23.8, -24.8, -80)
    # camping corner
    s.put("tent_camp", 24.7, -21.2, -80); s.put("tent_camp", 32.6, -21.6, 14); s.put("armchair", 28.6, -22.2, 170); s.row("garden", 22.9, -16.2, 3, 90)
    # nursery: planter benches in three lines, trees, a slatted fence with two gaps
    for x in (37.9, 41.0, 44.1):
        for z in (-23.4, -20.6, -16.9): s.put("planter_table", x, z, 90)
    for x, z, m in ((36.2, -25.0, "b"), (39.4, -26.4, "a"), (47.2, -19.0, "b"), (36.4, -14.9, "a"), (46.8, -12.4, "b"), (41.0, -18.75, "a"), (43.0, -26.0, "b")): s.put("tree_pot_" + m, x, z, s.r.randrange(360))
    for z in (-25.4, -23.0, -17.4, -15.0): s.put("fence_panel", 35.4, z, 90)
    s.row("garden garden pet garden", 28.6, -13.0, 6); s.row("garden pet garden", 40.6, -13.0, 5)
    s.put("soil_pallet", 34.4, -12.9, 12)
    # yard
    s.put("soil_pallet", 51.0, -29.1, 4); s.put("soil_pallet", 52.6, -29.0, -3); s.put("pallet_wrap", 55.9, -28.6, 10); s.put("tree_pot_b", 50.0, -20.4, 30); s.put("tree_pot_a", 51.2, -21.6, 80); s.put("tree_pot_b", 52.6, -20.0, 200); s.put("soil_pallet", 53.6, -24.6, 90); s.put("soil_pallet", 53.4, -16.4, 80); s.put("pallet_boxes_b", 49.3, -13.2, 6); s.put("planter_table", 55.7, -13.0, 0)

def toys(s):
    for z, k in ((-6.4, "toys_a toys_b"), (-2.7, "toys_b toys_a"), (1.0, "toys_a toys_a toys_b"), (4.7, "toys_b toys_a")): s.row(k, -35.7, z, 7, holes=(4,) if z == 1.0 else ())
    s.row("toys_a toys_b books", -23.2, -2.0, 6, 90); s.row("auto", -47.42, -11.2, 6, 90)                     # oil and washer fluid along the west wall, on the way to the auto shop
    s.put("playhouse", -26.2, -6.7, 200); s.put("ball_bin", -28.6, -3.6, 0); s.put("ball_bin", -27.2, -3.7, 20); s.put("plush_giant", -26.2, .4, 160); s.put("plush_giant", -27.9, .9, 215); s.put("shirt_table", -26.9, 4.4, 4)
    for i in range(5): s.put("bike_b" if i in (1, 4) else "bike", -46.9, 5.6 - i * .74 - 1.2, 6 + s.r.uniform(-6, 6))
    s.put("pallet_boxes_b", -28.4, -10.6, 8); s.put("pallet_boxes_a", -27.0, -10.8, -4)

def auto(s):
    """Three bays. West: a free lane over the grated oil pit. Middle and east: two lifts, set off against each other so that no view runs straight through. Workshop along the walls, a customer corner by the inner door."""
    s.put("car_lift", -57.9, 4.2, 0); s.put("arch_sedan_raised", -57.9, 4.2, 90, y=1.6, on=True, solid=False, tint=(.50, .53, .56, 0)); s.box((-57.9, 2.2, 4.2), (.86, .56, 2.25), 0, METAL, FULL_THIN, tag="raised"); s.put("car_lift", -53.9, -2.6, 0); s.car("car_wreck", -53.9, 7.4, 93, tint=(.42, .05, .03))
    s.put("pit_grate", PIT[0], PIT[1], 0, y=-.055, on=True)
    s.put("tuneup_bench", -54.0, -9.55, 180); s.mark("tuneup_bench", "Tune-Up Bench", -54.0, -9.55, 180); s.put("breaker_panel", -61.4, -9.86, 180, hang=True); s.mark("breaker", "Auto Center", -61.4, -9.86, 180, a=1)
    s.put("tool_chest", -51.8, -9.7, 180); s.put("tool_chest", -56.4, -9.7, 180); s.put("tool_chest", -59.0, .9, 4); s.put("tire_rack", -63.65, -4.9, -90); s.put("tire_rack", -63.65, -2.4, -90); s.put("tire_rack", -63.65, .1, -90); s.put("air_compressor", -63.6, 2.9, -90)
    s.put("tire_changer", -62.9, -8.9, 200); s.put("wheel_balancer", -63.2, -7.0, -90); s.put("engine_hoist", -57.4, -3.4, 24); s.put("oil_rack", -48.7, -7.2, 90)
    for x, z in ((-59.9, 11.5), (-55.9, 11.5), (-52.0, -5.5), (-51.9, -6.6), (-48.8, -5.75)): s.put("tire_stack", x, z, s.r.randrange(360))
    for x, z in ((-49.0, -9.2), (-49.7, -9.5), (-63.4, 11.4), (-63.4, 10.6)): s.put("oil_drum", x, z, s.r.randrange(360))
    for x, y, z, yaw, pitch in ((-55.5, .11, 2.5, 20, 90), (-55.66, .33, 2.67, 70, 90), (-60.3, .11, 6.1, 0, 90), (-59.8, 0, 1.35, 8, -14)): s.put("wheel", x, z, yaw, y=y, pitch=pitch, on=y > .2)          # the four wheels of the car on the lift
    # customer corner: counter in front of a display wall, chairs, prices, magazines
    s.partition(-51.9, 3.2, 90); s.put("auto_counter", -50.7, 3.2, -90); s.put("price_board", -51.83, 3.2, -90, y=1.0, hang=True); s.put("chair_row", -48.7, 1.4, 90); s.put("trash_can", -48.65, 5.4)

def center(s):
    s.put("kiosk_service", 0, 0, 180); s.mark("buy_station", "Customer Service", 0, 1.7, 180, y=1.1)
    for z, k in ((-8.4, "snacks bottles"), (-4.9, "home snacks books"), (-1.4, "snacks cans"), (2.1, "books home snacks")): s.row(k, -12.3, z, 7, holes=(2,) if z == -4.9 else ()); s.row(k, 12.3, z, 7, holes=(5,) if z == -1.4 else ())
    # doorbuster islands around the two south columns
    for cx, cz, a in ((-6, 8, 14), (6, 8, -24)):                 # each island hides one column
        for m, u, v, w in (("pallet_boxes_a", -1.35, -.9, 3), ("pallet_tvs", 1.4, -.8, -4), ("pallet_boxes_a", -1.3, 1.15, 0), ("pallet_boxes_b", 1.35, 1.1, 5), ("pallet_boxes_a", .05, -1.6, 88)):
            c, sn = math.cos(a * D), math.sin(a * D); s.put(m, cx + c * u + sn * v, cz - sn * u + c * v, a + w)
    for x, z, a in ((-.63, 10.7, 0), (.63, 10.75, 2), (-.56, 11.95, 91), (.56, 11.98, 88)): s.put("pallet_tvs", x, z, a)
    s.put("shelf_fallen", 3.4, 13.0, 24)
    s.row("snacks cereal", -13.8, 9.6, 3, 90); s.row("bottles snacks", 14.0, 9.4, 3, 90)

def barricades(s):
    """Shelves dragged across the main lanes by the people who hid here. They cut the long lanes into views of 15 to 35 m and always leave one side open."""
    def gate(x, z, yaw, side, kinds=("empty", "empty"), back=1):
        c, sn = math.cos(yaw * D), math.sin(yaw * D); L = lambda u, v: (x + c * u + sn * v, z - sn * u + c * v)
        for i, k in enumerate(kinds): q = L((i - (len(kinds) - 1) / 2) * 1.23, s.r.uniform(-.04, .04)); s.put("shelf_" + k, *q, yaw + s.r.uniform(-2, 2) + 180 * (i % 2))
        q = L(side * (len(kinds) * .61 + .75), .25 * side); s.put("pallet_boxes_a", *q, yaw + s.r.uniform(60, 120))
        q = L(-.2, 1.32 * back); s.put("shelf_fallen" if s.r.random() < .5 else "pallet", *q, yaw + s.r.uniform(-14, 14))
    gate(-44.0, 12.6, 0, -1, ("cans", "empty")); gate(-46.7, 6.4, 0, 1, ("toys_a_loot", "empty")); gate(-20.9, -9.0, 0, -1, ("empty", "books")); gate(-18.4, 5.3, 0, 1, ("snacks_loot", "empty")); gate(21.2, -8.4, 0, 1, ("empty", "garden")); gate(19.0, 9.9, 0, -1, ("empty", "pharmacy"))
    gate(-15.4, 24.4, 90, 1, ("empty", "cans_loot")); gate(16.2, 23.4, 90, -1, ("cleaning_loot", "empty"), -1); gate(-32.0, -11.4, 90, 1, ("empty", "toys_b")); gate(34.6, -9.4, 90, 1, ("empty", "home")); gate(1.8, -10.6, 0, -1, ("empty", "empty")); gate(-27.4, 8.3, 90, 1, ("empty", "cereal_loot"))
    gate(-19.2, -29.5, 90, -1, ("electro_loot", "empty")); gate(19.8, -29.4, 90, -1, ("empty", "home_loot"))

def apparel(s):
    s.row("home books", 23.4, -1.6, 6, 90)
    for x, z in ((27.0, -6.6), (30.4, -5.2), (33.6, -7.0), (27.2, -1.4), (36.2, 1.0), (45.6, 2.4)): s.put("clothes_round", x, z, s.r.randrange(360))
    for x, z, a in ((41.0, 5.4, 90), (41.0, 7.5, 90), (43.4, 7.5, 90), (32.0, 5.4, 0), (32.4, 8.6, 0), (36.4, 8.6, 0), (38.4, 8.6, 0), (36.6, 4.6, 90)): s.put("clothes_rail_b" if (x, z) in ((41.0, 7.5), (32.0, 5.4), (38.4, 8.6), (36.6, 4.6)) else "clothes_rail", x, z, a)
    for x, z, a in ((30.6, -.6, 0), (30.8, 1.4, 4), (27.4, 3.0, 90)): s.put("shirt_table", x, z, a)
    # fitting rooms: two rows of booths back to back in the middle, mirrors on the way in
    for i in range(4): s.put("fitting_booth", 38.6, -7.2 + i * 1.25, 90); s.put("fitting_booth", 39.92, -7.2 + i * 1.25, -90)
    s.partition(43.6, -6.2, 0, "mirror"); s.partition(43.4, -1.0, 0, "mirror"); s.partition(34.4, -2.6, 90); s.partition(26.6, 8.0, 0); s.partition(39.0, 3.0, 90, "mirror")
    for x, z, a, m in ((35.2, -5.4, 90, "a"), (35.6, -6.4, 110, "b"), (28.6, 5.4, 200, "a"), (25.6, 6.6, 220, "b"), (25.2, 5.6, 200, "a"), (45.8, -3.4, 90, "b"), (46.6, -4.2, 120, "a")): s.put("mannequin_" + m, x, z, a)

def grocery(s):
    A = ("cereal cereal snacks", "cans bottles", "snacks cereal", "cleaning bottles", "bottles cans")
    for i, z in enumerate((11.8, 15.2, 18.6, 22.0, 25.4)):
        s.row(A[i], -36.4, z, 7, holes=(3,) if i == 1 else ()); s.row(A[(i + 2) % 5], -23.7, z, 6, holes=(2,) if i == 3 else ())
    for i in range(6): s.put("fridge_door" if i < 3 else "fridge_door_b", -47.5, 15.6 + i * 1.62, -90, group=WARM)          # dairy, then drinks
    for i in range(6): s.put("fridge_door_c", -42.0 + i * 1.62, 31.55, 0, group=WARM)                                         # frozen food, behind the chest freezers
    for i in range(3): s.put("freezer_chest", -39.6 + i * 2.45, 28.5, 0, group=WARM)
    for x, z, a in ((-26.6, 28.4, 0), (-22.9, 28.7, 12), (-20.4, 30.6, 70)): s.put("produce_stand", x, z, a)
    for i in range(3): s.put("bread_rack", -31.4 + i * 1.25, 31.65, 0); s.put("bread_rack", -29.1, 27.1 + i * 1.22, 90)
    s.put("breaker_panel", -46.3, 31.86, 0, hang=True); s.mark("breaker", "Grocery", -46.3, 31.86, 0, a=2)

def checkout(s):
    for i in range(8):
        x = -12.25 + i * 3.5; s.put(f"checkout_lane_{i + 1}" if i else "checkout_lane", x, 18.6, 180); s.put("impulse_rack" if i % 2 else "shelf_end_free", x + (.1 if i % 2 else 0), 16.3, 0)

def entrance(s):
    # glazed vestibule: inner line at z 27.6, sliding doors left and right in both lines. One box per pane, so that each bursts by itself; posts, rails and sills of the frame are metal.
    # The panes are those of arch_entrance_glass (arch_out.py). Panes that are broken from the start have no box: the inner one on the left is a way through, the front one behind the planks is not.
    G = BULLETS | MOVE | THIN; DOORS = [(-5.2, 3.2), (5.2, 3.2)]; P = .035
    def bars(z, posts, rails, h):
        for x in posts: s.aabox(x - P, x + P, 0, h, z - .05, z + .05, METAL, G, tag="glazing")
        for x0, x1, y0, y1 in rails: s.aabox(x0, x1, y0, y1, z - .05, z + .05, METAL, G, tag="glazing")
    def pane(z, x0, x1, y0, y1): s.aabox(x0 + P, x1 - P, y0, y1, z - .05, z + .05, GLASS, G, tag="glazing")
    for z in (27.6, 32.15):
        for c, w in DOORS: s.mark("door", ("front" if z > 30 else "inner") + ("_w" if c < 0 else "_e"), c, z, 180, a=w, b=2.6)
    cols = [-8.96, -7.9, -6.8, -5.2, -3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.6, 5.2, 6.8, 7.9, 8.96]
    bars(32.15, [-8.96, -6.8, -3.6, -1.2, 1.2, 3.6, 6.8, 8.96], [(-9, 9, 2.6, 2.73), (-9, 9, 3.89, 4.01), (-9, 9, 5.09, 5.2), (-9, -6.8, 0, .33), (-3.6, 3.6, 0, .33), (6.8, 9, 0, .33)], 5.2)
    for x0, x1 in ((-8.96, -6.8), (-1.2, 1.2), (1.2, 3.6), (6.8, 8.96)): pane(32.15, x0, x1, .33, 2.6)
    for k, (x0, x1) in enumerate(zip(cols, cols[1:])):
        for up, (y0, y1) in enumerate(((2.73, 3.89), (4.01, 5.09))):
            if (k, up) not in ((2, 0), (5, 1), (9, 1)): pane(32.15, x0, x1, y0, y1)
    s.aabox(-3.565, -1.235, .33, 2.6, 32.1, 32.2, WOOD, MOVE, tag="glazing"); s.aabox(6.9, 8.9, .36, 2.2, 31.92, 31.96, WOOD, BULLETS | SIGHT | THIN, tag="glazing")                      # behind the planks; the sheet of plywood
    for y in (.55, .98, 1.42, 1.9): s.aabox(-3.7, -1.1, y - .1, y + .1, 31.91, 31.95, WOOD, BULLETS | THIN, tag="glazing")
    bars(27.6, [-8.96, -6.8, 6.8, 8.96], [(-9, -3.6, 2.6, 3.0), (3.6, 9, 2.6, 3.0), (-9, -6.8, 0, .32), (6.8, 9, 0, .32)], 2.6); pane(27.6, 6.8, 8.96, .32, 2.6)
    s.aabox(-3.6, 3.6, 0, 3.0, 27.52, 27.68, WOOD, tag="glazing")                                # directory wall, stops the view from the plaza to the street
    for x in (-9.05, 9.05):
        for z0, z1 in ((27.6, 29.77), (29.83, 32.0)): s.aabox(x - .05, x + .05, .33, 2.9, z0, z1, GLASS, G, tag="glazing")
        for z0, z1, y0, y1 in ((27.6, 32, 0, .33), (27.6, 32, 2.9, 3.0), (29.77, 29.83, .33, 2.9)): s.aabox(x - .05, x + .05, y0, y1, z0, z1, METAL, G, tag="glazing")
    s.aabox(-9.1, 9.1, 3.0, 3.1, 27.55, 32, METAL, tag="roof")
    s.put("atm", -1.9, 27.15, 0); s.mark("atm", "ATM", -1.9, 27.15, 0); s.put("claw_machine", 1.2, 27.05, 0); s.mark("claw_machine", "Prize Claw", 1.2, 27.05, 0); s.put("photo_booth", 17.2, 31.55, 0)
    s.put("vending_drink", 10.4, 31.5, 0, group=WARM); s.mark("vending", "Rush Hour", 10.4, 31.5, 0); s.put("vending_drink", -10.6, 31.5, 0, group=WARM); s.mark("vending", "Rush Hour", -10.6, 31.5, 0)
    s.put("cart_corral", -13.6, 29.3, 0, tag="pile"); s.put("cart_row", -13.58, 29.7, 178, tag="pile"); s.put("cart_row", 0.0, 30.6, 90); s.put("trash_can", 8.4, 28.2)
    s.row("cleaning snacks", 14.0, 28.6, 2, 0)
    # outside, under the canopy
    s.put("cart_row", 12.2, 33.0, 90); s.put("cart_row", -12.2, 33.0, 92); s.put("trash_can", -8.2, 32.7); s.put("trash_can", 8.2, 32.7)

def pharmacy(s):
    s.put("pharm_counter", 34.6, 21.8, 0); s.put("pharm_counter", 39.8, 21.8, 0); s.mark("armor_counter", "Pharmacy", 36.4, 21.8, 0, y=1.15)
    for x in (35.0, 37.6, 40.2): s.put("chair_row", x, 16.9, 180)
    s.row("pharmacy", 25.6, 17.4, 6, 90); s.row("pharmacy cleaning pharmacy", 29.0, 17.4, 6, 90); s.row("pharmacy", 38.4, 13.4, 4); s.row("pharmacy cleaning", 44.8, 16.6, 3, 90)
    for x in (35.4, 36.6, 37.8, 40.4, 41.6, 42.8): s.put("med_shelf", x, 25.2, 0); s.put("med_shelf", x, 25.62, 180)
    for x in (36.4, 37.6, 38.8, 43.0, 44.2): s.put("med_shelf", x, 28.6, 0); s.put("med_shelf", x, 29.02, 180)
    s.put("chair_row", 36.4, 31.52, 0); s.put("trash_can", 37.85, 31.42); s.put("pallet_wrap", 46.7, 31.15, 4)          # break corner under the notice board
    s.put("pallet_boxes_a", 47.3, 24.4, 90); s.put("pallet_boxes_b", 33.0, 31.2, 3); s.row("cleaning pharmacy", 23.4, 27.5, 4, 90); s.put("pallet_boxes_a", 27.6, 30.9, 14); s.put("pallet_wrap", 29.0, 31.1, -4)

def dock(s):
    s.put("breaker_panel", -19.86, -41.5, -90, hang=True); s.mark("breaker", "Loading Dock", -19.86, -41.5, -90, a=0)
    [s.put(m, x, -32.85, a) for m, x, a in (("pallet_boxes_a", -3.6, 2), ("pallet_boxes_b", -2.2, -3), ("pallet_wrap", 1.2, 0), ("pallet_boxes_a", 2.6, 4), ("pallet_boxes_a", 5.4, -2))]; s.racks(21.4, -42.8, 2, 90); s.put("forklift", 3.4, -40.6, 38); s.put("pallet_jack", -4.6, -42.6, 160); s.racks(-3.0, -45.4, 2, 180)
    for m, x, z, a in (("pallet_wrap", -17.6, -39.2, 4), ("pallet_boxes_b", -17.5, -37.8, -3), ("pallet_boxes_a", -4.2, -37.4, 12), ("pallet_wrap", 6.4, -45.2, 0), ("pallet_boxes_b", 8.0, -45.2, 5), ("pallet_wrap", 9.6, -45.1, -2), ("pallet_boxes_b", 14.4, -39.6, 80), ("pallet_boxes_b", 14.5, -38.2, 92), ("pallet_wrap", 7.6, -37.6, 6), ("pallet_wrap", -11.0, -45.3, 90)): s.put(m, x, z, a)
    for i in range(2): s.put("conveyor", -11.6 + i * 3.02, -40.0, 0)
    s.put("dumpster", 14.6, -45.1, 180)
    for x, w, h in STRIP_DOORS: s.put("strip_curtain", x, -32.15, 0, hang=True)
    # staff corridors: pallets and carts keep the long sight line broken
    s.put("pallet_boxes_a", -28.4, -33.0, 92); s.put("pallet_boxes_a", -37.4, -35.3, 2); s.put("pallet_boxes_b", -40.6, -33.0, 88); s.put("trash_can", -24.0, -35.5); s.put("pallet_wrap", 24.6, -35.2, 0)
    s.put("pallet_boxes_a", -49.0, 16.6, 90); s.put("trash_can", -51.6, 21.6); s.put("oil_drum", -48.8, 23.2)

def markers(s):
    for i, (x, z, a) in enumerate(((-2.4, 4.4, 8), (-.8, 4.9, 2), (.8, 4.9, -2), (2.4, 4.4, -8))): s.mark("player_spawn", f"p{i}", x, z, a)
    for i, (x, z, a, b_, _) in enumerate(SKYLIGHTS):
        for k in (-1, 1): dx, dz = ((4.4 * k, 1.6 * k) if i == 0 else (1.6 * k, 0)); s.mark("rope_spawn", f"skylight_{i}", x + dx, z + dz, 0, a=ROOF_Y, b=i)
    for n, x, z, y in (("rx_a", 36.0, 24.9, 1.1), ("rx_b", 41.0, 24.9, 1.1), ("rx_c", 38.8, 28.3, 1.1), ("rx_d", 43.6, 28.3, 1.1), ("rx_front", 30.6, 17.2, .9)): s.mark("med_spawn", n, x, z, 0, y=y)
    for n, x, z in (("grocery", -29.2, 14.4), ("checkout", -3.5, 21.6), ("toys", -30.4, 3.0), ("apparel", 34.2, .4), ("dock", 11.0, -36.0), ("auto", -57.9, 8.8), ("electronics", -33.0, -25.6), ("auto", -50.6, -7.8), ("dock", -16.6, -34.6), ("garden", 27.0, -23.4), ("center", 9.4, -3.2), ("pharmacy", 33.4, 26.8), ("checkout", 13.9, 24.6)): s.mark("drink_spawn", n, x, z)
    for i, (x, z, a) in enumerate(((-8.0, 25.2, 0), (-3.4, 24.6, 20), (3.2, 24.8, -15), (7.6, 25.4, 0), (-33.6, -19.7, 215), (-35.1, -19.0, 196), (-44.2, 9.6, 180), (-19.4, 11.0, 90), (22.7, 11.9, 60), (21.0, -20.6, 0), (-4.4, -11.2, 100), (-24.6, 9.7, 30))): s.mark("cart_spawn", f"cart_{i}", x, z, a)
    for n, x, z, a in (("electronics", -45.6, -28.4, 180), ("garden", 34.0, -30.9, 180), ("dock", -18.6, -44.6, -60), ("grocery", -29.7, 7.2, 180), ("apparel", 45.6, 9.6, 90), ("auto", -59.6, -8.6, -125), ("pharmacy", 46.4, 12.4, 90)): s.mark("sniper_nest", n, x, z, a)
    for n, pts in (("west", ((-44.4, -27), (-44.4, -11), (-43.6, 6), (-45, 26), (-30.0, 27.0), (-29.7, 10.0), (-24.4, -11.4))), ("center", ((-16, -10.6), (-16, 3), (-16, 12), (0, 14.0), (16, 12.4), (15.6, 0), (15.6, -10.8), (-3.4, -11.2))), ("east", ((21.8, -27.0), (20.4, -11), (37.4, -9.8), (45.4, -10), (45.4, 10.8), (24, 11), (20.4, 11))),
                   ("front", ((-18, 26.4), (0, 25), (18, 26), (15.4, 13.4), (-15.4, 13.4))), ("back", ((-42, -34), (-22.5, -34.2), (-10, -36), (11, -36), (20, -34.2), (25.5, -33)))):
        for i, (x, z) in enumerate(pts): s.mark("patrol", n, x, z, 0, a=i)
    for n, g, x0, x1, z0, z1 in ZONES: s.mark("zone", n, (x0 + x1) / 2, (z0 + z1) / 2, a=(x1 - x0) / 2, b=(z1 - z0) / 2, c=g)
    for i, (x, z, a, b_, cr) in enumerate(SKYLIGHTS):
        if cr: s.mark("leak", f"skylight_{i}", x, z, 0, y=ROOF_Y, a=a / 2, b=b_ / 2, c=i)

# camera name: x, y, z, yaw, pitch, vertical field of view (degrees)
CAMERAS = {
    "hero": (-36.6, 1.62, -23.6, 167, 1.5, 52), "electronics": (-41.5, 1.7, -30.0, -132, -3, 55), "home": (-5.0, 1.7, -21.6, -86, -2, 55), "garden": (40.0, 1.7, -17.8, 20, -3, 55), "toys": (-24.6, 1.7, -10.4, 122, -3, 55), "auto": (-63.0, 1.7, 10.6, -50, -3, 58),
    "center": (-12.6, 1.7, 11.4, -38, 1, 55), "apparel": (24.4, 1.7, -8.6, -128, -4, 55), "grocery": (-17.4, 1.7, 30.6, 62, -2, 55), "checkout": (11.6, 1.7, 24.6, 58, -3, 55), "entrance": (-11.8, 1.7, 23.6, -140, 0, 56), "pharmacy": (32.2, 1.7, 13.9, -154, -4, 55), "dock": (-4.2, 1.7, -37.2, 33, -2, 58),
    "lot": (-16.4, 1.62, 56.2, -32, 3, 58), "alley": (51.2, 1.7, 30.6, 2, 0, 58), "driveway": (-53.4, 1.7, 26.6, 21, 2, 56), "bays": (-60.2, 1.7, -7.4, -160, -2, 58),
    "front_walk": (-13.2, 1.7, 39.6, -60, 2, 58), "title": (-8.0, .55, 101.0, 0, 11.3, 42), "loading": (19.5, 1.4, 56.5, 61, 9, 50), "overview": (0, 72, 84, 0, -52, 50)}
def cameras(s):
    for n, (x, y, z, a, p, f) in CAMERAS.items(): s.mark("camera", n, x, z, a, y=y + (LOT_Y if z > CURB_Z and n != "overview" else 0), a=p * D, b=f * D)

INSIDE = [(-48, 48, -32, 32), (-20, 22, -46, -32.3), (-46, 28, -35.9, -32.3), (-64, -48.3, -10, 12), (-52, -48.3, 12.3, 30), (-14.7, -12.3, -58, -46), (-9.7, -7.3, -58, -46)]                                   # rooms and the two trailers
YARDS = [(48.3, 57.3, -30, -12), (57.4, 66.4, -26, -12.1), (48.3, 60, -11.9, 32.3), (WEST, -52.3, 12.3, 32.3), (-52.3, -48.3, 30.3, 32.3), (WEST, EAST, 32.3, SOUTH), (-56, -46.2, -43, -32.5), (-46.3, -29, -43, -36.1), (14.4, 38, -54, -46.3), (22.3, 38, -46.3, -36.1), (28.2, 38, -36.1, -32.5)]       # under the open sky
def in_play(x, z):
    """Floor that people can really reach, inside and outside."""
    return any(a < x < b and c < z < d for a, b, c, d in INSIDE + YARDS)
def outdoors(x, z): return any(a <= x <= b and c <= z <= d for a, b, c, d in YARDS)
def ground_y(x, z):
    """Height of the ground: floors, walks and yards 0, the lot one curb lower, the lowered curbs and the planting islands in between."""
    if x < -66 and z > 12.3 or x > 60.2 and z > 32.3: return LOT_Y
    if any(a <= x <= b for a, b in RAMPS) and CURB_Z - .16 < z < CURB_Z + 1.23: return LOT_Y * (z - CURB_Z + .16) / 1.39
    if z <= CURB_Z: return 0.0
    if any(a < z < b and not c - .6 < x < d + .6 for a, b, (c, d) in VERGES): return LOT_Y + .13
    return LOT_Y + .14 if any(abs(x - i) < 1.2 and a < z < b for i, a, b in ISLANDS) else LOT_Y
# thin coverings on the floor of the store: height of the metal strip around them, rectangles x from, to, z from, to
COVERS = {"apparel": (.009, ((24.4, 34.6, -8.4, 3.9), (35.0, 47.4, -8.4, 3.9), (24.4, 47.4, 4.4, 9.6))), "rx": (.009, ((32.0, 48.0, 22.2, 32.0),)), "entry": (.017, ((-7.4, -3.0, 28.2, 31.7), (3.0, 7.4, 28.2, 31.7))),
          "home": (.009, tuple((x - 3.4, x + 3.6, a, b) for x, a, b in ((-13.0, -27.6, -23.9), (-3.6, -27.6, -23.9), (5.2, -27.6, -23.9), (13.6, -27.6, -23.9), (-13.2, -20.6, -15.9), (-4.4, -20.6, -15.9), (4.6, -20.6, -15.9), (13.4, -20.6, -15.9))))}
def cover_y(x, z): return max([h for h, rects in COVERS.values() for a, b, c, d in rects if a - .03 <= x <= b + .03 and c - .03 <= z <= d + .03], default=0.0)

def covers(s, limit=230, gap=2.5):
    """Good places to fight from: beside low things you can shoot over and at the corners of tall ones. Picks the ones with the longest view, spread out."""
    B = [c for c in s.colliders if c["flags"] & MOVE and c["c"][1] - c["h"][1] < 1.2 and c["c"][1] + c["h"][1] > .42]; C = np.array([[*c["c"][[0, 2]], c["h"][0], c["h"][2], c["yaw"]] for c in B]); top = np.array([c["c"][1] + c["h"][1] for c in B]); see = np.array([bool(c["flags"] & SIGHT) for c in B])
    cs, sn = np.cos(C[:, 4]), np.sin(C[:, 4])
    def local(p): d = p - C[:, :2]; return d[:, 0] * cs - d[:, 1] * sn, d[:, 0] * sn + d[:, 1] * cs                       # world -> box space
    def dist(p): u, v = local(p); return np.hypot(np.maximum(np.abs(u) - C[:, 2], 0), np.maximum(np.abs(v) - C[:, 3], 0)).min()
    def view(p, yaw, eye, far=45.0):
        d = np.array([-math.sin(yaw), -math.cos(yaw)]); u, v = local(p); du, dv = d[0] * cs - d[1] * sn, d[0] * sn + d[1] * cs; best = far; m = see & (top > eye)
        with np.errstate(divide="ignore", invalid="ignore"):
            a0, a1 = (-C[:, 2] - u) / du, (C[:, 2] - u) / du; b0, b1 = (-C[:, 3] - v) / dv, (C[:, 3] - v) / dv; t0 = np.maximum(np.minimum(a0, a1), np.minimum(b0, b1)); t1 = np.minimum(np.maximum(a0, a1), np.maximum(b0, b1))
        t = t0[m & (t0 <= t1) & (t1 > 0)]; return min(best, max(0.0, t.min())) if len(t) else best
    cand = []
    for c, tp in zip(B, top):
        if c["c"][1] - c["h"][1] > .3 or c["tag"] in ("clip", "fence", "glazing", "pocket", "trailer", "column", "column_guard", "curtain", "raised", "bollard", "tree", "canopy_post") or max(c["h"][0], c["h"][2]) < .4: continue
        low = .75 <= tp <= 1.4
        if not low and tp < 1.58: continue
        for ax, sgn in ((0, 1), (0, -1), (2, 1), (2, -1)):
            half, other = c["h"][ax], c["h"][2 - ax]; n = np.zeros(3); n[ax] = sgn; tdir = np.zeros(3); tdir[2 - ax] = 1; R_ = rot_yaw(c["yaw"]); ts = np.arange(-other + .35, other - .3, 1.25) if low else (-other + .28, other - .28)
            for t in ts:
                p = (R_ @ (n * (half + .52) + tdir * t) + c["c"])[[0, 2]]; f = -(R_ @ n); yaw = math.atan2(-f[0], -f[2])
                if not in_play(*p) or dist(p) < .47: continue
                if low: score = np.mean([view(p, yaw + a, 1.35) for a in (-.5, -.25, 0, .25, .5)])
                else: q = (R_ @ (n * (half + .52) + tdir * (math.copysign(other + .45, t))) + c["c"])[[0, 2]]; score = .8 * np.mean([view(q, yaw + a, 1.5) for a in (-.3, 0, .3)]) if dist(q) > .3 else 0
                if score > 8: cand.append((min(score, 30) + s.r.random(), p, yaw, 1 if low else 2))
    cand.sort(key=lambda q: -q[0]); got = []
    for sc, p, yaw, kind in cand:
        if len(got) >= limit: break
        if all(math.dist(p, g[0]) > gap for g in got): got.append((p, yaw, kind))
    for p, yaw, kind in got: s.mark("cover", zone_at(*p)[0], p[0], p[1], yaw / D, y=ground_y(*p), a=kind)

def build():
    s = Store()
    for f in (shell, electronics, home, garden, toys, auto, center, apparel, grocery, checkout, entrance, pharmacy, dock, upper.build, barricades, outside.build, markers, covers, cameras): f(s)
    return s
