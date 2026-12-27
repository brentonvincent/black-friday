"""Size, collision and lighting facts for every mesh the store uses. Sizes come from docs/ASSETS.md (width x, depth z, height y; fronts face -Z at yaw 0).
P[name] = dict(size, boxes, surface, flags, lm). boxes are local collision boxes (x0, x1, y0, y1, z0, z1[, flags[, surface]]); [] = no collision."""
from bfio import *
P = {}
FULL = BULLETS | MOVE | SIGHT
def prop(names, size, surface=PLASTIC, flags=FULL, boxes=None, lm=10.0, solid=True):
    w, d, h = size
    for n in names.split():
        P[n] = dict(size=size, surface=surface, flags=flags | (LOW if solid and boxes is None and .7 <= h <= 1.36 else 0), boxes=([(-w / 2, w / 2, 0, h, -d / 2, d / 2)] if boxes is None else boxes) if solid else [], lm=lm)
def b(w, d, y0, y1, z=0.0, x=0.0, *extra): return (x - w / 2, x + w / 2, y0, y1, z - d / 2, z + d / 2, *extra)
# ---- shelving. Rows are merged into one long box by layout.row(), these single boxes are for loose sections.
SHELF = "cereal cans bottles snacks cleaning toys_a toys_b home books garden auto pharmacy electro pet"
prop(" ".join("shelf_" + s for s in SHELF.split()) + " " + " ".join(f"shelf_{s}_loot" for s in "cereal cans bottles snacks cleaning toys_a home electro".split()), (1.22, .90, 2.10), CARDBOARD, FULL | THIN, lm=12)
prop("shelf_empty", (1.22, .90, 2.10), METAL, FULL | THIN, lm=12)
prop("shelf_end shelf_end_free", (.95, .45, 2.10), CARDBOARD, FULL | THIN, lm=12)
prop("shelf_fallen", (2.1, 1.3, .95), METAL, FULL | THIN | LOW, boxes=[(-1.05, 1.05, 0, .95, -.45, .45), (-1.0, 1.0, 0, .35, -.65, .65)])
prop("rack_pallet rack_full_a rack_full_b", (2.7, 1.1, 4.6), CARDBOARD, lm=8)
# ---- boxes and pallets
prop("pallet", (1.2, 1.0, .145), WOOD, BULLETS | MOVE | THIN)
prop("pallet_boxes_a", (1.2, 1.0, 1.25), CARDBOARD, FULL | THIN); prop("pallet_boxes_b", (1.2, 1.0, 1.6), CARDBOARD, FULL | THIN); prop("pallet_tvs", (1.2, 1.0, 1.7), CARDBOARD, FULL | THIN); prop("pallet_wrap", (1.2, 1.0, 1.5), CARDBOARD, FULL)
for n, s in (("box_a", (.6, .4, .4)), ("box_b", (.45, .35, .30)), ("box_c", (.35, .25, .20)), ("box_open", (.6, .4, .4)), ("box_crushed", (.6, .4, .3))): prop(n, s, CARDBOARD, BULLETS | THIN, lm=10)
# ---- front of the store
prop("cart cart_title", (.58, .96, 1.02), METAL, MOVE | THIN | BULLETS); prop("cart_row", (.6, 2.2, 1.02), METAL, MOVE | THIN | BULLETS)
prop("cart_corral", (2.2, 5.0, 1.1), METAL, boxes=[b(.08, 5.0, 0, 1.1, 0, -1.07, MOVE | THIN | BULLETS), b(.08, 5.0, 0, 1.1, 0, 1.07, MOVE | THIN | BULLETS), b(2.2, .08, 0, 1.1, 2.46, 0, MOVE | THIN | BULLETS)])
prop("basket_stack", (.44, .30, .45), PLASTIC, solid=False)
prop("checkout_lane " + " ".join(f"checkout_lane_{i}" for i in range(2, 9)), (1.1, 3.6, 2.6), METAL, FULL | LOW, boxes=[b(1.1, 3.6, 0, 1.0)]); prop("impulse_rack", (.9, .4, 1.4), CARDBOARD, FULL | THIN)
prop("kiosk_service", (5.0, 4.0, 3.4), WOOD, FULL | LOW, boxes=[b(5.0, .6, 0, 1.1, -1.7), b(5.0, .6, 0, 1.1, 1.7), b(.6, 2.8, 0, 1.1, 0, -2.2), (1.9, 2.5, 0, 1.1, -.4, 1.4), b(5.0, 4.0, 2.7, 3.4, 0, 0, BULLETS | SIGHT)], lm=14)
prop("atm", (.6, .7, 1.7), METAL); prop("claw_machine", (.9, .9, 2.0), GLASS); prop("vending_drink", (1.0, .85, 1.95), METAL); prop("photo_booth", (1.6, .8, 2.0), METAL); prop("breaker_panel", (.9, .25, 2.0), METAL)
prop("laptop_gun laptop_tech", (.38, .28, .27), solid=False); prop("breaker_lever breaker_lamp", (.05, .05, .28), solid=False)
# ---- general
prop("lamp_highbay", (1.3, .35, .18), solid=False); prop("lamp_emergency", (.30, .11, .16), solid=False); prop("exit_sign", (.34, .06, .20), solid=False); prop("security_cam", (.1, .3, .12), solid=False); prop("fire_ext", (.16, .16, .5), solid=False)
prop(" ".join("sign_dept_" + s for s in "electronics home garden toys auto apparel grocery pharmacy checkout".split()), (1.9, .1, 1.0), solid=False); prop(" ".join(f"sign_aisle_{i}" for i in range(1, 13)), (1.33, .05, .7), solid=False)
prop("banner_blackfriday", (3.0, .02, 1.6), solid=False); prop("poster_stand", (.7, .5, 1.7), PLASTIC, FULL | THIN, boxes=[b(.7, .12, 0, 1.7)]); prop("wetfloor_sign", (.3, .25, .62), solid=False); prop("trash_can", (.5, .5, .9), PLASTIC, FULL | LOW)
prop("flyer_pile debris_a debris_b debris_c debris_d glass_shards", (1.2, 1.2, .05), solid=False); prop("duct_run sprinkler_run", (3.0, .6, .5), solid=False)
# ---- departments
prop("tv_wall", (6.0, .5, 2.8), GLASS); prop("tv_fallen", (1.2, .7, .15), solid=False); prop("demo_table", (1.8, .9, .95), WOOD); prop("glass_counter", (1.8, .6, 1.0), GLASS, FULL | THIN); prop("service_desk", (3.2, .8, 1.05), WOOD)
prop("sofa sofa_b", (2.1, .95, .85), CLOTH, FULL | THIN | LOW, boxes=[b(2.1, .95, 0, .45), b(2.1, .28, .45, .85, .335)]); prop("armchair", (.95, .9, .9), CLOTH, FULL | THIN | LOW, boxes=[b(.95, .9, 0, .47), b(.95, .26, .47, .9, .32)])
prop("bed_display", (1.7, 2.1, 1.1), CLOTH, FULL | THIN | LOW, boxes=[b(1.7, 2.1, 0, .62), b(1.7, .12, .62, 1.1, .99)]); prop("dresser", (1.5, .5, .85), WOOD); prop("kitchen_island", (2.4, 1.0, .95), WOOD); prop("lamp_floor", (.45, .45, 1.65), solid=False)
prop("dining_set", (1.8, 1.6, .95), WOOD, FULL | THIN | LOW, boxes=[b(1.7, 1.5, 0, .76)])
prop("planter_table", (2.4, 1.0, 1.2), WOOD, FULL | LOW, boxes=[b(2.4, 1.0, 0, .9)]); prop("tree_pot_a", (.9, .9, 2.2), DIRT, boxes=[b(.5, .5, 0, .6)]); prop("tree_pot_b", (1.2, 1.2, 2.8), DIRT, boxes=[b(.6, .6, 0, .7)])
prop("tent_camp", (2.4, 2.1, 1.4), CLOTH, FULL | THIN); prop("grill", (1.3, .6, 1.15), METAL); prop("fence_panel", (2.4, .08, 2.4), WOOD, FULL | THIN); prop("soil_pallet", (1.2, 1.0, 1.1), DIRT); prop("gun_counter", (5.0, .8, 1.05), WOOD); prop("gun_wall", (5.0, .25, 2.6), WOOD)
prop("bike bike_b", (1.6, .55, .95), METAL, MOVE | THIN | BULLETS, boxes=[b(1.5, .35, 0, .9)]); prop("ball_bin", (1.2, 1.2, 1.3), METAL, FULL | THIN); prop("plush_giant", (1.3, 1.2, 1.6), CLOTH, FULL | THIN); prop("playhouse", (1.5, 1.4, 1.5), PLASTIC, FULL | THIN)
def car(l, w, h, belt, cab0, cab1, roof, y0=.15): return [(-l / 2, l / 2, y0, belt, -w / 2 + .02, w / 2 - .02), (cab0, cab1, belt, h - .03, -roof / 2, roof / 2)]      # body up to the window line, cabin above it. Nose at +X
prop("car_sedan car_wreck", (4.6, 1.8, 1.45), METAL, boxes=car(4.6, 1.8, 1.45, .95, -1.3, 1.1, 1.44)); prop("car_hatch", (4.0, 1.75, 1.5), METAL, boxes=car(4.0, 1.75, 1.5, .96, -1.8, .85, 1.38)); prop("car_suv", (4.8, 1.95, 1.8), METAL, boxes=car(4.8, 1.95, 1.8, 1.12, -2.3, 1.0, 1.6)); prop("car_pickup", (5.4, 1.95, 1.85), METAL, boxes=car(5.4, 1.95, 1.85, 1.10, -.75, 1.2, 1.6))
prop("van", (5.2, 2.0, 2.0), METAL, boxes=[(-2.6, 2.6, .15, 2.0, -.98, .98)]); prop("armored_truck", (6.2, 2.5, 2.7), METAL, boxes=[(-3.1, 3.1, .1, 2.7, -1.22, 1.22)]); prop("delivery_truck", (7.2, 2.4, 3.2), METAL, boxes=[(-3.6, 1.8, .12, 3.2, -1.2, 1.2), (1.8, 3.6, .12, 2.35, -1.1, 1.1)])
# ---- workshop
LIFT = [b(.2, .2, 0, 2.1, z, x) for x in (-1.5, 1.5) for z in (-2.0, 2.0)] + [b(.5, 4.0, 1.5, 1.6, 0, x) for x in (-.8, .8)]                                    # four posts and two tracks; people crouch below
prop("car_lift", (3.2, 4.2, 2.1), METAL, boxes=LIFT); prop("tire_stack", (.7, .7, 1.1), PLASTIC); prop("tire_rack", (2.4, .6, 2.2), PLASTIC); prop("tool_chest", (1.1, .5, 1.1), METAL); prop("tuneup_bench", (2.4, .8, 1.8), METAL); prop("oil_drum", (.6, .6, .9), METAL)
prop("tire_changer", (.9, 1.1, 1.6), METAL, FULL | THIN, boxes=[b(.8, .95, 0, 1.0), b(.3, .3, 1.0, 1.6, .35)]); prop("wheel_balancer", (1.1, .8, 1.4), METAL, FULL | THIN, boxes=[b(1.05, .75, 0, 1.0)]); prop("wheel", (.64, .22, .64), PLASTIC, solid=False); prop("engine_hoist", (1.1, 1.6, 1.8), METAL, BULLETS | MOVE | THIN, boxes=[b(1.0, 1.5, 0, .16), b(.3, .35, .16, 1.8, .5)])
prop("oil_rack", (1.6, .6, 1.9), METAL, FULL | THIN); prop("pit_grate", (1.0, 4.0, .06), METAL, solid=False); prop("auto_counter", (1.8, .7, 1.1), WOOD); prop("price_board", (2.4, .1, 1.2), solid=False); prop("air_compressor", (1.2, .6, 1.3), METAL)
prop("clothes_round", (1.2, 1.2, 1.45), CLOTH, FULL | THIN); prop("clothes_rail clothes_rail_b", (1.5, .5, 1.6), CLOTH, FULL | THIN); prop("mannequin_a mannequin_b", (.55, .4, 1.85), PLASTIC, FULL | THIN, boxes=[b(.42, .34, 0, 1.8)]); prop("fitting_booth", (1.2, 1.3, 2.2), WOOD, FULL | THIN); prop("shirt_table", (1.6, 1.0, .9), WOOD, FULL | THIN)
prop("fridge_door fridge_door_b fridge_door_c", (1.6, .85, 2.1), GLASS); prop("freezer_chest", (2.4, 1.0, .95), METAL); prop("produce_stand", (2.0, 1.2, 1.1), WOOD); prop("bread_rack", (1.2, .6, 1.8), WOOD, FULL | THIN)
prop("pharm_counter", (5.0, .7, 2.1), WOOD, FULL | LOW, boxes=[b(5.0, .7, 0, 1.15), b(5.0, .06, 1.15, 2.1, 0, 0, BULLETS | MOVE | THIN, GLASS)]); prop("med_shelf", (1.2, .4, 2.2), CARDBOARD, FULL | THIN); prop("chair_row", (2.0, .6, .85), PLASTIC, FULL | THIN | LOW, boxes=[b(2.0, .6, 0, .46), b(2.0, .14, .46, .85, .2)])
prop("trailer_box", (2.6, 12.0, 3.9), METAL, solid=False); prop("forklift", (1.2, 2.9, 2.1), METAL); prop("pallet_jack", (.6, 1.5, 1.2), METAL, boxes=[b(.55, 1.2, 0, .18, 0, 0, BULLETS | MOVE)]); prop("strip_curtain", (3.6, .1, 3.0), PLASTIC, SIGHT); prop("conveyor", (3.0, .9, .9), METAL, FULL | LOW, boxes=[b(3.0, .9, 0, .79)]); prop("dumpster", (1.9, 1.3, 1.4), METAL, FULL)
prop("lamp_post", (2.4, .5, 8.5), METAL, boxes=[b(.6, .6, 0, .8), b(.2, .2, .8, 8.3)])
# ---- things outside that belong to the building (meshes made by arch_out.py)
prop("arch_jersey", (3.0, .6, .81), CONCRETE, FULL | LOW, boxes=[b(3.0, .6, 0, .3), b(3.0, .3, .3, .81)], lm=8); prop("arch_barrier", (2.3, .6, 1.1), METAL, MOVE | THIN, boxes=[b(2.26, .1, 0, 1.1)], lm=0); prop("arch_cone", (.36, .36, .7), solid=False); prop("arch_container", (6.06, 2.44, 2.59), METAL, lm=6); prop("arch_chiller", (4.4, 2.2, 2.4), METAL, lm=6)
prop("arch_queue_line", (4.33, .33, .985), METAL, MOVE | THIN, boxes=[b(4.06, .08, 0, .96)], lm=0); prop("arch_camp_chair_a arch_camp_chair_b", (.82, .66, .93), CLOTH, MOVE | THIN | BULLETS, boxes=[b(.72, .52, 0, .50), b(.72, .12, .50, .93, .31)], lm=0); prop("arch_camp_cooler", (.70, .40, .41), PLASTIC, solid=False); prop("arch_lantern", (.13, .13, .29), solid=False)
prop("arch_transformer", (2.4, 1.8, 2.1), METAL, lm=6); prop("arch_bench", (1.8, 1.5, .78), WOOD, FULL | THIN | LOW, boxes=[b(1.8, .75, .45, .78), b(1.8, 1.5, 0, .45)], lm=8); prop("arch_skid", (2.6, 1.4, 1.15), CARDBOARD, FULL | LOW, lm=8); prop("arch_ladder", (.7, .8, 6.0), METAL, MOVE | THIN | BULLETS, boxes=[b(.7, .8, 0, 6.0)], lm=0)
# ---- weapons and equipment used as store dressing (hand sized, no collision)
prop("wpn_crossbow", (.62, .88, .25), solid=False); prop("wpn_rifle wpn_shotgun wpn_hrifle wpn_sniper wpn_smg wpn_pistol", (.08, .9, .25), solid=False); prop("eq_drink eq_medkit eq_pills eq_battery eq_ammo eq_toolbox", (.2, .2, .15), solid=False)
