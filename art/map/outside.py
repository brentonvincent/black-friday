"""Everything outside the building that has a place on the plan: parking lot, driveway of the auto shop, side alley, garden road, the two back yards and the street behind the edge.
Called by layout.py; the ground, walls, hedges and small parts are modelled in arch_out.py. People can walk everywhere inside the clips, and the ways form loops around both ends of the store.
The edge is always something you can see: hedge and fence in the west and east, concrete barriers in the south, block walls around the alley and the yards. The crews arrive behind tall things, never in view of a store door."""
from store import *
LOT_Y, CURB_Z = -.12, 42.06                                 # the asphalt lies one curb lower than the walk; CURB_Z is the outer edge of the curb stone
WEST, EAST, SOUTH = -64.3, 60.0, 73.0                       # how far people can go
RAMPS = [(-57.2, -52.8), (-6.8, -3.6), (3.6, 6.8), (51.0, 57.0)]                           # x from, to: places where the curb is lowered, so that carts and trucks get over it
ISLANDS = [(x, z0, z1) for z0, z1 in ((46.2, 53.6), (65.4, 72.8)) for x in (-44, -22, 22, 44)]; ROWS = [(47.8, 53.0), (58.3, 63.5), (67.8, 73.0)]
LAMPS = [(x, z) for z in (47, 66) for x in (-44, -22, 22, 44)] + [(-13.4, 75.0), (8.8, 75.0), (-38, 89.4), (33, 89.4)]
GAP = (-12.2, 7.4)                                          # the entrance of the lot: no grass strip here, only cones and tape
VERGES = ((SOUTH + .95, 76.6, GAP), (88.4, 90.2, (GAP[0] - 2.4, GAP[1] + 2.4)))              # grass strips on both sides of the street: z from, to, and where they are open
X_ = LIGHTMAPPED | EXTERIOR; LOW_ = dict(y=LOT_Y, group=LOT, flags=X_); HIGH = dict(group=LOT, flags=X_)
PAINT = dict(white=(1, 1, 1), silver=(.52, .54, .57), charcoal=(.105, .11, .12), black=(.03, .031, .035), red=(.42, .030, .024), maroon=(.17, .017, .022), navy=(.030, .055, .13), pine=(.028, .085, .055), sand=(.50, .41, .29), bronze=(.22, .13, .07), cream=(.95, .88, .74))
CARS = [                                                    # mesh, x, z, yaw, paint[, lamps]. Nose at +X for yaw 0, toward the store for yaw 90. Three lanes stay free: x -20..-14, -7..7, 14..20
    ("car_hatch", -39.9, 50.2, 91, "red"), ("car_sedan", -37.15, 50.5, -89, "silver"), ("car_pickup", -31.6, 50.7, 90, "white"), ("car_suv", -28.9, 50.4, 88, "pine"), ("car_sedan", -12.5, 50.6, 93, "charcoal"), ("car_hatch", -9.4, 51.0, 80, "bronze", "head", "tail"),
    ("car_hatch", 9.5, 50.2, 89, "silver"), ("car_sedan", 12.5, 50.6, -92, "silver", "head"), ("car_suv", 28.9, 50.6, 90, "black"), ("car_pickup", 34.4, 50.6, 87, "white"), ("car_pickup", 48.1, 50.6, 90, "red"),
    ("car_sedan", -53.6, 60.9, 90, "navy"), ("car_hatch", -34.4, 61.0, 92, "sand"), ("car_suv", -31.6, 60.8, 90, "black"), ("car_pickup", -26.2, 61.1, -90, "charcoal"), ("car_wreck", -9.6, 60.4, 74, "maroon"), ("car_suv", 9.9, 61.2, 100, "white", "hazard"), ("car_sedan", 26.2, 60.9, 90, "silver"), ("car_hatch", 37.15, 61.0, -90, "pine"),
    ("car_suv", -31.6, 70.4, -90, "maroon"), ("car_hatch", -12.6, 70.0, 84, "red", "head", "tail"), ("delivery_truck", 9.3, 68.9, 5, "cream"), ("car_pickup", 28.9, 70.2, 90, "silver"), ("car_sedan", 37.15, 70.4, -92, "charcoal"),
    # tall ones in the corners: behind them the crews get out
    ("delivery_truck", -53.6, 66.2, 0, "white"), ("van", -48.2, 69.4, 90, "black"), ("van", 52.6, 66.0, 180, "black"), ("van", 48.0, 69.2, 90, "charcoal"), ("van", -60.4, 44.7, 0, "charcoal"), ("van", -57.0, 48.5, 90, "black")]
STREET = [("car_sedan", -17.8, 79.8, 200, "maroon", "tail"), ("car_wreck", -21.6, 84.4, 24, "charcoal"), ("car_suv", 14.6, 79.3, 176, "navy", "head"), ("car_hatch", 11.8, 85.4, -14, "cream")]
FAR = [("car_sedan", -57.4, 79.4, 181, "silver"), ("car_suv", -50.4, 79.1, 176, "charcoal"), ("car_pickup", -39.4, 79.3, 179, "sand"), ("van", -26.0, 79.5, 182, "white"), ("car_sedan", -52.6, 85.2, -4, "white"), ("car_suv", -42.4, 84.7, 6, "pine"), ("car_hatch", -31.2, 85.0, -12, "bronze"),       # the rest of the jam, a few steps behind the barriers: no lightmap, dark lamps
       ("car_sedan", 21.4, 79.5, 181, "white"), ("car_pickup", 30.6, 79.2, 185, "black"), ("car_sedan", 41.0, 79.3, 172, "red"), ("car_suv", 52.0, 79.4, 180, "sand"), ("van", 20.6, 85.2, -5, "charcoal"), ("car_sedan", 33.2, 84.9, -3, "pine"), ("car_pickup", 46.4, 85.2, 2, "silver")]

def vehicles(s, rows, **kw):
    for m, x, z, a, c, *lamps in rows:
        i = s.car(m, x, z, a, tint=(*PAINT[c], 1.0 if lamps else 0.0), **kw)          # tint[3] = 0: all lamps of the car are dark
        for n in lamps: s.beams.append((i, n))
def ground(s):
    """Floor boxes: the walks around the store at 0, the asphalt a curb lower, ramps in 3 cm steps, planting islands."""
    F = lambda x0, x1, z0, z1, y=0.0: s.aabox(x0, x1, -1, y, z0, z1, CONCRETE, tag="floor")
    F(48.3, 67, -32.3, 32.3); F(-66, -52.3, 12.3, CURB_Z); F(-52.3, 60.2, 32.3, CURB_Z); F(-57, -46.3, -44.2, -32.3); F(28.3, 39, -55, -32.3)
    F(-90, -66, 12.3, CURB_Z, LOT_Y); F(60.2, 90, 32.3, CURB_Z, LOT_Y); F(-90, 90, CURB_Z, 110, LOT_Y)
    for a, b in RAMPS:
        for k in range(3): F(a, b, CURB_Z + .35 * k, CURB_Z + .35 * (k + 1), -.03 * (k + 1))
    for x, z0, z1 in ISLANDS: F(x - 1.2, x + 1.2, z0, z1, LOT_Y + .14); s.box((x + .1, 1.2, z1 - 2.2 if z1 < 60 else z0 + 6.0), (.11, 1.4, .11), 0, WOOD, BULLETS | MOVE | THIN, tag="tree")
    s.clip(WEST - .2, WEST, 12.3, SOUTH + .2); s.clip(EAST, EAST + .2, 32.3, SOUTH + .2); s.clip(WEST, EAST, SOUTH, SOUTH + .2)
    s.aabox(-64.4, -48.3, 5.4, 10, -10.4, 12.36, METAL, MOVE, "clip")          # the roof of the workshop stays empty, should somebody ever find a way up: no enemy sees him there, and behind it the world ends
def lot(s):
    vehicles(s, CARS, **LOW_)
    from layout import ground_y
    for x, z in LAMPS: s.put("lamp_post", x, z, 0, **{**LOW_, "y": max(LOT_Y, ground_y(x, z) - .04)})          # those in the tree islands stand on the bed
    for x, z in ((-63.7, 43.5), (-63.7, 60.4), (59.4, 43.6), (59.4, 60.6)): s.put("lamp_post", x, z, 90, **LOW_)                              # in front of the hedges
    for x, z, a in ((-26.1, 50.5, 0), (-39.9, 60.9, 180), (31.65, 60.9, 0), (48.1, 60.9, 180), (39.9, 50.4, 0)): s.put("cart_corral", x, z, a, **LOW_)
    for x, z, a in ((-26.5, 50.9, 1), (48.4, 60.2, 181)): s.put("cart_row", x, z, a, tag="pile", **LOW_)
    # concrete barriers: a checkpoint in front of the doors that did not hold, and a few in the open parts
    for x, z, a in ((-17.3, 44.9, 12), (-10.4, 45.6, -5), (-7.2, 45.3, 4), (8.0, 45.5, 6), (11.3, 45.2, -4), (24.8, 45.4, 82), (-26.0, 45.0, 96), (-6.8, 56.0, 24), (7.2, 55.4, -18), (-46.4, 56.0, 70), (45.8, 55.8, 100), (54.6, 56.2, -12), (-57.0, 55.6, 8), (-17.0, 64.6, 6), (18.0, 65.6, -10), (55.0, 48.4, 78), (-49.6, 49.6, 88), (40.4, 66.8, 14), (-38.0, 66.2, -8), (18.6, 68.2, 96), (2.9, 70.5, 14), (3.3, 62.2, -14), (1.0, 51.0, 9), (-9.0, 66.0, -24), (54.8, 41.2 + 3.6, 6), (56.8, 52.2, 96)): s.put("arch_jersey", x, z, a, **LOW_)
    for x, z, a in ((-20.8, 57.6, 30), (20.4, 56.8, -20), (55.6, 61.4, 10), (-59.2, 61.6, 84)): s.put("arch_skid", x, z, a, **LOW_)
    for x in range(-22, 21): x0 = x * 3.02 + .4; (WEST < x0 - 1.4 and x0 + 1.4 < EAST and not GAP[0] - 2.0 < x0 < GAP[1] + 2.0) and s.put("arch_jersey", x0, SOUTH + .42, s.r.uniform(-1.5, 1.5), **LOW_)
    vehicles(s, STREET, **LOW_); vehicles(s, FAR, y=LOT_Y, group=LOT, flags=PROBE_LIT | EXTERIOR)
def front(s):
    """Walk under the canopy and along the facade: what is left of the queue."""
    s.car("armored_truck", 17.6, 38.9, 12, **HIGH)
    for x in (-12.9, 12.9): s.box((x, .52, 36.9), (.24, .52, .24), 0, CONCRETE, tag="canopy_post"); s.box((x, 3.2, 36.9), (.16, 2.2, .16), 0, METAL, tag="canopy_post")
    for x in (-14.25, 14.25): s.aabox(x - .65, x + .65, 0, 5.3, 32.3, 33.5, CONCRETE, tag="pocket")
    s.aabox(-14.9, 14.9, 5.3, 6.0, 33.5, 37.5, METAL, tag="roof")
    for x, a in ((-12.3, 2), (-9.9, -3), (.3, 1), (10.0, 4), (12.4, -2)): s.put("arch_barrier", x, 41.4, a, group=LOT, flags=PROBE_LIT | EXTERIOR)
    for x in (15.2, 17.4, 19.6):
        for k in (-1, 1): s.box((k * x, .5, 41.3), (.085, .5, .085), 0, METAL, BULLETS | MOVE | THIN, tag="bollard")
    for x in (-63.95, -59.9, -55.9): s.box((x, .5, 12.75), (.085, .5, .085), 0, METAL, BULLETS | MOVE | THIN, tag="bollard")
    for m, x, z, a in (("tent_camp", -18.6, 34.6, 184), ("tent_camp", -22.4, 34.9, 172), ("tent_camp", -26.6, 34.7, 186), ("tent_camp", 17.6, 34.4, 178), ("trash_can", -16.0, 33.0, 0), ("arch_bench", -31.0, 34.6, 4), ("arch_bench", 34.4, 34.7, -5), ("trash_can", 32.6, 33.0, 0), ("arch_skid", 41.6, 33.6, 3), ("arch_skid", -38.6, 33.6, -4), ("pallet_boxes_a", 44.0, 33.4, 90)): s.put(m, x, z, a, **HIGH)
def driveway(s):
    vehicles(s, [("van", -60.9, 22.5, 0, "black"), ("van", -57.6, 27.5, 90, "charcoal"), ("car_sedan", -54.9, 20.2, 86, "bronze")], **HIGH)
    for x, z, a in ((-63.3, 14.2, 0), (-63.3, 15.1, 40), (-63.2, 17.4, 80)): s.put("tire_stack", x, z, a, **HIGH)
    s.put("lamp_post", -63.7, 26.0, 90, **HIGH); s.put("dumpster", -62.9, 31.4, -90, **HIGH); s.put("arch_jersey", -58.8, 34.4, 72, **HIGH); s.put("arch_skid", -54.0, 35.4, 80, **HIGH); s.put("oil_drum", -52.72, 18.9, 0, **HIGH); s.put("oil_drum", -52.72, 19.55, 0, **HIGH); s.put("trash_can", -48.8, 31.6, 0, **HIGH)
def alley(s):
    """Side alley: fire exit and pharmacy door on the store side, a walled rubbish yard on the other, the garden yard's gate at the north end."""
    s.block(60.1, -11.9, 60.1, 32.2); s.block(53.5, 12, 53.5, 22.5, 2.4, clip=0); s.block(53.7, 12, 57.6, 12, 2.4, clip=0); s.block(53.7, 22.5, 57.6, 22.5, 2.4, clip=0)
    for m, x, z, a in (("dumpster", 49.1, 10.4, -90), ("dumpster", 49.15, 12.7, -93), ("arch_skid", 49.2, -4.4, 90), ("pallet_wrap", 57.6, -4.4, 88), ("pallet_boxes_a", 56.2, -4.2, 95), ("pallet_boxes_b", 53.0, 1.4, 10), ("dumpster", 59.2, 4.6, 90), ("pallet_boxes_a", 58.9, 8.4, 84), ("trash_can", 48.8, 3.7, 0), ("trash_can", 48.8, 26.9, 0), ("arch_ladder", 48.72, 17.4, 0), ("pallet_boxes_b", 52.4, 17.6, 92), ("arch_skid", 51.0, 23.4, 8), ("oil_drum", 54.3, 21.6, 0), ("oil_drum", 55.0, 21.8, 0), ("arch_skid", 54.6, 25.0, 84)): s.put(m, x, z, a, **HIGH)
    vehicles(s, [("car_hatch", 58.7, 28.4, 90, "maroon")], **HIGH)
def garden_road(s):
    """Chain-link yard of the garden department with its gate to the alley, and the road the van came in on."""
    s.fence(48.35, -30.05, 57.35, -30.05, 3); s.fence(57.35, -30.05, 57.35, -22.8, 2, screen=True); s.fence(57.35, -19.2, 57.35, -12.0, 2, screen=True); s.fence(57.35, -12.0, 53.9, -12.0, 1, screen=True); s.fence(50.5, -12.0, 48.35, -12.0, 1, screen=True)
    s.fence(57.4, -26.05, 66.5, -26.05, 3); s.fence(66.5, -26.05, 66.5, -12.0, 4); s.fence(66.5, -12.0, 60.26, -12.0, 2)
    vehicles(s, [("van", 60.6, -21.0, 90, "black")], **HIGH); s.put("arch_container", 62.95, -13.32, 0, **HIGH); s.put("soil_pallet", 58.15, -25.2, 86, **HIGH); s.put("lamp_post", 66.0, -20.6, 90, **HIGH)
def back_yards(s):
    """West: staff door and west service door share one yard. East: dock door and east service door. So nobody can be locked in behind a single door."""
    s.block(-56.1, -43.1, -29.1, -43.1); s.block(-56.1, -42.9, -56.1, -32.5); s.block(-55.9, -32.4, -48.4, -32.4); s.block(-28.9, -43.1, -28.9, -36.2); s.block(-43.5, -42.9, -43.5, -40.6); s.block(-43.5, -37.7, -43.5, -36.2); s.block(-34.9, -39.4, -31.1, -39.4, 2.2, clip=0)
    s.block(14.3, -54.1, 38.1, -54.1); s.block(14.3, -53.9, 14.3, -46.4); s.block(38.1, -53.9, 38.1, -32.5); s.block(28.4, -32.4, 37.9, -32.4); s.block(33.6, -43.6, 37.9, -43.6, 2.4, clip=0)
    for m, x, z, a in (("arch_container", -50.2, -35.7, 90), ("arch_transformer", -54.5, -41.7, 90), ("dumpster", -37.7, -36.9, 180), ("pallet_boxes_b", -40.7, -42.3, 4), ("arch_bench", -30.2, -37.3, 90), ("trash_can", -31.4, -36.6, 0), ("arch_skid", -47.4, -42.2, 2), ("pallet", -36.4, -42.3, 10),
                       ("arch_container", 19.4, -49.9, 0), ("arch_chiller", 31.8, -35.5, 90), ("dumpster", 24.2, -36.9, 180), ("arch_skid", 26.7, -37.0, 4), ("pallet_wrap", 23.2, -44.9, 88), ("pallet_boxes_b", 23.2, -43.5, 92), ("pallet_boxes_a", 28.4, -46.6, 12), ("arch_transformer", 36.4, -46.0, 0), ("oil_drum", 29.4, -53.2, 0), ("oil_drum", 30.1, -53.3, 0), ("arch_skid", 27.0, -53.0, 3), ("pallet_boxes_b", 37.2, -53.2, 90)): s.put(m, x, z, a, **HIGH)

DOORS = [                                                   # name, x, z, yaw (looking out of the building), width, height, kind (0 glass, 1 steel, 2 roll-up with this free height). The four front doors are marked in layout.entrance
    ("garden_n", 48.15, -25.5, -90, 3.2, 2.6, 0), ("garden_s", 48.15, -15.5, -90, 3.2, 2.6, 0), ("fire_exit", 48.15, 6, -90, 2.0, 2.3, 1), ("pharmacy_door", 48.15, 29, -90, 1.6, 2.3, 1), ("staff_door", -33, -36.0, 0, 1.4, 2.3, 1), ("dock_door", 18.5, -46.15, 0, 1.6, 2.3, 1),
    ("service_w", -46.1, -34.1, 90, 1.6, 2.3, 1), ("service_e", 28.1, -34.1, -90, 1.6, 2.3, 1), ("roof_access", -50.2, 30.1, 180, 1.6, 2.3, 1), ("bay_1", -61.9, 12.15, 180, 3.4, 3.6, 2), ("bay_2", -57.9, 12.15, 180, 3.4, 1.7, 2), ("bay_3", -53.9, 12.15, 180, 3.4, 1.1, 2)]
FRONT_, EAST_, BACK_, WEST_ = 0, 1, 2, 3
SPAWNS = {                                                  # group: first wave, side, yaw, height of the ground, spots for people, spot for dogs
    "lot_w": (1, FRONT_, 60, LOT_Y, ((-56.9, 69.4), (-54.7, 70.7), (-52.5, 69.3), (-51.2, 71.2)), (-55.6, 71.6)), "lot_c": (1, FRONT_, -60, LOT_Y, ((8.4, 71.6), (10.2, 71.9), (11.9, 71.4)), (9.4, 71.8)), "lot_e": (1, FRONT_, -60, LOT_Y, ((51.2, 68.8), (53.4, 70.6), (55.6, 69.0), (51.4, 71.6)), (54.6, 71.6)), "lot_sw": (1, FRONT_, 180, LOT_Y, ((-59.5, 47.1), (-61.7, 47.6), (-59.7, 49.4), (-62.1, 50.2)), (-60.8, 48.5)),
    "alley": (2, EAST_, 0, 0, ((55.2, 14.6), (57.3, 16.4), (55.4, 18.4), (57.6, 20.0)), (56.4, 17.4)), "driveway": (3, WEST_, 180, 0, ((-60.4, 25.4), (-62.4, 26.0), (-60.6, 28.0), (-62.6, 28.8)), (-61.4, 27.0)),
    "garden_road": (4, EAST_, 90, 0, ((63.2, -23.2), (65.0, -21.8), (63.2, -20.2), (65.0, -19.4)), (64.0, -21.4)), "dock_w": (4, BACK_, 180, 0, ((-13.5, -56.4), (-13.8, -54.2), (-13.2, -51.8)), (-13.5, -53.0)), "dock_e": (4, BACK_, 180, 0, ((-8.5, -56.4), (-8.8, -54.2), (-8.2, -51.8)), (-8.5, -53.0)),
    "staff_yard": (4, BACK_, 180, 0, ((-34.3, -41.2), (-33.0, -41.6), (-31.7, -41.2)), (-33.0, -41.0)), "dock_yard": (4, BACK_, 180, 0, ((17.2, -52.6), (19.4, -52.7), (21.6, -52.6)), (20.4, -52.6)), "service_w": (6, BACK_, -90, 0, ((-53.6, -34.2), (-54.3, -36.4), (-53.4, -38.4)), (-54.0, -35.4)), "service_e": (6, BACK_, 90, 0, ((35.4, -34.4), (36.3, -36.4), (35.2, -38.4)), (35.8, -35.4))}
def markers(s):
    for n, x, z, a, w, h, k in DOORS: s.mark("door", n, x, z, a, a=w, b=h, c=k)
    for n, (first, side, yaw, y, spots, dog) in SPAWNS.items():
        for x, z in spots: s.mark("enemy_spawn", n, x, z, yaw, y=y, a=first, b=side)
        s.mark("dog_spawn", n, *dog, yaw, y=y, a=first, b=side)
    for n, x, z, y, first, side in (("front", 0, 45, 4.6, 1, FRONT_), ("lot_w", -30, 57, 5.2, 1, FRONT_), ("lot_e", 30, 57, 5.2, 1, FRONT_), ("alley", 51.4, 20, 4.4, 2, EAST_), ("driveway", -55, 24, 4.4, 3, WEST_), ("garden", 53, -21, 4.6, 4, EAST_), ("dock_yard", 25.4, -42, 4.4, 4, BACK_)): s.mark("drone_spawn", n, x, z, 0, y=y, a=first, b=side)
    for n, x, z, a, y in (("lot_w", -29.6, 65.8, -40, LOT_Y), ("lot_e", 34.4, 65.4, 44, LOT_Y)): s.mark("sniper_nest", n, x, z, a, y=y)
    for n, pts in (("lot", ((-17.4, 47.0), (0, 48.2), (17.2, 47.4), (17.4, 56.4), (0, 58.0), (-17.4, 60.0), (-17.4, 66.6), (0, 66.0), (17.2, 63.0))), ("lot_far", ((-50.4, 55.8), (-35.6, 55.6), (-24.6, 56.0), (24.4, 55.6), (42.0, 57.2), (52.0, 55.4), (42.6, 64.8), (24.6, 65.6))), ("alley", ((51.2, 30.6), (51.2, 20.2), (51.4, 7.4), (52.4, -9.4), (52.2, -17.8))), ("drive", ((-54.5, 39.6), (-54.6, 25.0), (-59.4, 19.6)))):
        for i, (x, z) in enumerate(pts): s.mark("patrol", n, x, z, 0, y=LOT_Y if z > CURB_Z else 0, a=i)
    for n, x, z, y in (("lot", -24.6, 58.0, LOT_Y), ("alley", 50.0, 25.0, 0), ("yard", 27.4, -41.4, 0)): s.mark("drink_spawn", n, x, z, y=y)
    for i, (x, z, a) in enumerate(((-18.2, 49.6, 20), (16.2, 59.4, 200), (-36.8, 56.2, 80), (4.6, 43.9, 10))): s.mark("cart_spawn", f"lot_{i}", x, z, a, y=LOT_Y)
    s.mark("actor", "title_figure", -4.9, 68.4, 180, y=LOT_Y); s.mark("fx_spot", "loading_flare", 6.0, 52.4, 0, y=LOT_Y); s.mark("fx_spot", "loading_heli", -24.0, 30.0, 0, y=18.0); s.mark("fx_spot", "title_heli", 34.0, -30.0, 0, y=30.0)
def build(s): ground(s); front(s); lot(s); driveway(s); alley(s); garden_road(s); back_yards(s); markers(s)
