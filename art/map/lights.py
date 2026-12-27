"""All lamps: fixtures and the lights they give. Groups and units: docs/ENGINE.md and docs/changes/map.md (intensity = irradiance x distance^2 straight in front of the lamp; one color per group).
Mood: a dark hall with warm pools, cold moonlight falling through the skylights, a bright warm entrance and cold lamps on the parking lot."""
import math
import numpy as np
from kit import *
from store import *
from layout import SKYLIGHTS

COLOR = {SKY: (.52, .68, 1.0), ELECTRONICS: (.86, .93, 1.0), HOME: (1.0, .80, .56), GARDEN: (1.0, .86, .66), TOYS: (1.0, .90, .74), AUTO: (.92, .96, 1.0), CENTER: (1.0, .84, .62), APPAREL: (1.0, .85, .68), GROCERY: (.95, .97, 1.0), CHECKOUT: (1.0, .88, .70), PHARMACY: (.88, .96, 1.0), DOCK: (1.0, .82, .56), RED: (1.0, .10, .05), WARM: (1.0, .72, .42), TV: (.55, .74, 1.0), LOT: (.70, .83, 1.0)}
# hall lamps: 1 lit, . dead, t hangs from one chain (dead), space = none (skylight or room below). Rows from north to south, columns from west to east
HALL_X = (-45, -36, -24, -12, 0, 12, 24, 36, 45)
HALL = {-28: ".1.1.1.11", -20: " .1 1t1.1", -12: " 1...1.1.", -4: "1.1..11.1", 4: ".1.1t.. .", 12: ". 1.1.1.1", 20: "1..1.1.11", 28: "111.1.11."}
HIGHBAY, HALL_Y = 58.0, 6.32
MOON_FROM = np.array([-.28, .829, -.484])                   # direction to the moon as far as the hall is concerned

PROBES = np.array(((-66.5, .3, -60.0), (1.6, 1.5, 1.6)))     # the first light probe of the bake and the way to the next one (tools/bake.sh). A probe right below a strong lamp glows as a square on the wall and in the haze. So strong lamps hang just under a layer of probes (y = 1.8, 3.3, 4.8, 6.3, 7.8) and between two of them sideways
def to_probe(p): q = (np.asarray(p, float) - PROBES[0]) / PROBES[1]; return float(np.linalg.norm((q - np.round(q)) * PROBES[1]))
def add(s, kind, g, pos, I, radius=12.0, dir=(0, -1, 0), size=(.05, .05), cone=(40, 60), flicker=0.0): s.light(kind, g, pos, COLOR[g], I, radius, dir, size, cone, flicker)
def fixtures(A):
    s = A.s
    def chain(m): [m.tube((x, 0, 0), (x * .55, 1.42, 0), .005, "metal_galv", 3, smooth=False) for x in (-.5, .5)]; m.tube((.1, 0, 0), (.02, 1.42, 0), .007, "rubber", 4)
    A.mesh("arch_lamp_chain", chain, lm=0)
    A.mesh("arch_lamp_cable", lambda m: m.pipe([(.55, -.1, 0), (.42, .5, .03), (.2, 1.0, -.02), (.02, 1.42, 0)], .008, "rubber", 4), lm=0)
    def panel(m): m.box(-.3, .3, -.012, .06, -.3, .3, "metal_white", skip="Y"); m.quad((-.27, -.014, -.27), (.27, -.014, -.27), (.27, -.014, .27), (-.27, -.014, .27), "arch_lens")
    A.mesh("arch_panel_lamp", panel, lm=0)
    n = [0, 0]
    for z, row in HALL.items():
        for x, c in zip(HALL_X, row):
            if c == " ": continue
            g = zone_at(x, z)[1]; lit = c == "1"; n[lit] += 1
            if c == "t": s.put("lamp_highbay", x - .25, z, 8, y=HALL_Y - .52, roll=-47, tint=(1, 1, 1, 0), group=g, flags=PROBE_LIT, solid=False, hang=True); A.put("arch_lamp_cable", x + .1, HALL_Y - .08, z, yaw=8, group=g); continue
            s.put("lamp_highbay", x, z, 0, y=HALL_Y, tint=(1, 1, 1, 1.0 if lit else 0.0), group=g, flags=PROBE_LIT, solid=False, hang=True); A.put("arch_lamp_chain", x, HALL_Y, z, group=g)
            if lit: add(s, "rect", g, (x, HALL_Y - .2, z), HIGHBAY, 17, size=(1.2, .3))
    A.lamp_count = tuple(n)
    for g, y, I, spots in ((AUTO, 5.0, 52, ((-60.6, -6.2, 1), (-55.9, .6, 1), (-61.9, 5.6, 0), (-51.2, 7.4, 1))), (DOCK, 5.0, 52, ((-14, -38.6, 1), (-2.6, -42.0, 1), (8.0, -38.8, 1), (17.4, -42.0, 1), (-4, -36, 0)))):
        for x, z, lit in spots:
            s.put("lamp_highbay", x, z, 90 if g == AUTO else 0, y=y, tint=(1, 1, 1, float(lit)), group=g, flags=PROBE_LIT, solid=False, hang=True)
            if lit: add(s, "rect", g, (x, y - .2, z), I, 14, size=(1.2, .3) if g == DOCK else (.3, 1.2))
    for x, z, y, g, lit in ((-42.4, -34.1, 3.0, DOCK, 1), (-36.4, -34.1, 3.0, DOCK, 0), (-30.4, -34.1, 3.0, DOCK, 1), (-24.4, -34.1, 3.0, DOCK, 0), (25.2, -34.1, 3.0, DOCK, 1), (-50.2, 15.4, 3.58, GROCERY, 1), (-50.2, 21.0, 3.58, GROCERY, 0), (-50.2, 26.6, 3.58, GROCERY, 1), (35.6, 27.0, 2.90, PHARMACY, 1), (40.4, 27.0, 2.90, PHARMACY, 0), (44.6, 27.0, 2.90, PHARMACY, 1), (40.4, 30.6, 2.90, PHARMACY, 0),
                            (-6.6, 28.8, 2.93, WARM, 1), (-6.6, 30.9, 2.93, WARM, 1), (0, 29.8, 2.93, WARM, 1), (6.6, 28.8, 2.93, WARM, 0), (6.6, 30.9, 2.93, WARM, 1),
                            (-6.4, 29.7, 5.64, CHECKOUT, 1), (-2.2, 29.7, 5.64, CHECKOUT, 0), (2.2, 29.7, 5.64, CHECKOUT, 1), (6.4, 29.7, 5.64, CHECKOUT, 1)):           # the last four: the security office upstairs
        A.put("arch_panel_lamp", x, y, z, group=g, tint=(1, 1, 1, float(lit)))
        if lit: add(s, "rect", g, (x, y - .05, z), 9.0 if g == WARM else 11.0 if g in (PHARMACY, CHECKOUT) else 7.0, 8, size=(.54, .54))
    # under the walkways, where they keep the light of the hall off the floor: lamps in a wire cage below the steel, and one over the painted wall in the loft
    for x, z, g in ((-11.43, 10.4, CENTER), (-19.3, -20.61, TOYS)): A.put("arch_up_bulkhead", x, 3.063, z, pitch=90, group=g); add(s, "rect", g, (x, 2.90, z), 7.0, 7, size=(.2, .2))
    add(s, "rect", DOCK, (2.02, 4.86, -33.6), 15.0, 11, dir=(0, -.94, .34), size=(.2, .2)); add(s, "rect", WARM, (41.7, 5.55, 27.3), 7.5, 7, dir=(.55, -.83, 0), size=(.12, 1.4))
    # three dark corners the lead measured (07:40): the back of the loft, the east end of the gallery, the wall around the door at the end of the western walkway. Their three lamps come from the poster cases at the far ends of the front (props above), 256 is the most the map can carry
    s.put("lamp_highbay", 45.4, 28.7, 0, y=HALL_Y, tint=(1, 1, 1, .6), group=PHARMACY, flags=PROBE_LIT, solid=False, hang=True); A.put("arch_lamp_chain", 45.4, HALL_Y, 28.7, group=PHARMACY); add(s, "rect", PHARMACY, (45.4, HALL_Y - .2, 28.7), 32.0, 12, size=(1.2, .3))
    add(s, "rect", DOCK, (18.34, 4.86, -33.6), 15.0, 11, dir=(0, -.94, .34), size=(.2, .2))
    A.put("arch_up_bulkhead", -19.1, 5.72, -31.99, group=HOME); add(s, "rect", HOME, (-19.1, 5.70, -31.72), 12.0, 8, dir=(0, -.97, .24), size=(.2, .2))
def skylights(s):
    for i, (x, z, a, b, cracked) in enumerate(SKYLIGHTS):
        big = a > 8; p = np.array([x, 8.6, z]) + MOON_FROM * 24; half = math.degrees(math.atan2(math.hypot(a, b) / 2 + .3, 24)); I = .62 * 34.0 ** 2
        add(s, "spot", SKY, p, I, 60, dir=-MOON_FROM, size=(.35, .35), cone=(half + .5, half + 2.5))                                        # moonlight, shaped by the opening itself
        add(s, "rect", SKY, (x, 8.45, z), 17.0 if big else 7.5, 14, size=(a - .4, b - .4))                                                  # soft skylight
def props(A):
    """Glowing props that are placed by the plan."""
    s = A.s
    for i in list(s.instances):
        m, p, yaw = i["mesh"], i["pos"], i["yaw"] * D; f = np.array([-math.sin(yaw), 0, -math.cos(yaw)]); r = np.array([math.cos(yaw), 0, -math.sin(yaw)])                                                        # f: the front, r: its right side seen from behind
        if m == "vending_drink": add(s, "rect", WARM, p + (0, 1.15, 0) + f * .50, 2.4, 6, dir=f, size=(.8, 1.4))
        elif m == "claw_machine": add(s, "sphere", WARM, p + (0, 1.7, 0), 1.3, 5, size=(.1, .1)); i["group"] = WARM
        elif m == "photo_booth": add(s, "rect", WARM, p + (0, 1.7, 0) + f * .45, .9, 4, dir=f, size=(1.2, .3)); i["group"] = WARM
        elif m == "atm": i["group"] = WARM
        elif m == "arch_lantern": add(s, "sphere", WARM, p + (0, .12, 0), 1.6, 7, size=(.04, .04)); i["group"] = WARM
        elif m == "lamp_floor" and i.get("tag") != "dressing": add(s, "sphere", HOME, p + (0, 1.45, 0), 3.0, 7, size=(.16, .16)); i["group"] = HOME                                # plugged in: goes out with the circuit
        elif m == "tv_wall": add(s, "rect", TV, p + (0, 1.55, 0) + f * .30, 15.0, 13, dir=f, size=(5.6, 2.2))
        elif m == "gun_wall": add(s, "rect", GARDEN, p + (0, 2.7, 0) + f * .55, 5.0, 6, dir=(-f[0] * .5, -.85, -f[2] * .5), size=(4.4, .1))
        elif m == "pharm_counter": add(s, "rect", PHARMACY, p + (0, 2.36, 0) + f * .06, 9.0, 8, dir=(f[0] * .35, -.93, f[2] * .35), size=(4.6, .06))
        elif m == "kiosk_service": i["group"] = CENTER; [add(s, "rect", CENTER, p + (sx * 1.3, 2.78, sz * .9), 5.5, 8, size=(1.6, .3)) for sx in (-1, 1) for sz in (-1, 1)]       # its terminal is dead in a blackout, so its light boxes are too
        elif m == "arch_dock_arm": add(s, "spot", DOCK, p + (.67, .04, .22), 30.0, 15, dir=(.10, -.09, -1), size=(.12, .12), cone=(20, 38))        # shines into the trailer
        elif m == "freezer_chest": add(s, "rect", WARM, p + (0, .97, 0), .9, 4, dir=(0, 1, 0), size=(2.1, .6))
        elif m == "tuneup_bench": add(s, "rect", AUTO, p + (0, 1.86, 0) + f * .3, 3.4, 5, size=(1.8, .1))
        elif m == "service_desk": add(s, "rect", ELECTRONICS, p + (0, 2.7, 0), 5.0, 6, size=(.3, 1.6))
        elif m == "lamp_post": arm = i["rot"] @ np.array([.9, 0, 0]); add(s, "spot", LOT, max((p + (0, 7.7, 0) + k * arm for k in (-1, 1)), key=to_probe), 105.0, 30, size=(.5, .5), cone=(52, 80))       # one lamp stands for both heads
        elif m.startswith("fridge_door"): i["group"] = WARM; i["tint"] = (*i["tint"][:3], .5)                      # half the glow: at full power everything behind the bottles is one white surface
    for k in range(3): add(s, "rect", WARM, (-46.96, 1.2, 16.4 + 3.24 * k), 3.0, 8, dir=(1, 0, 0), size=(3.0, 1.6)); add(s, "rect", WARM, (-41.2 + 3.24 * k, 1.2, 31.0), 3.0, 8, dir=(0, 0, -1), size=(3.0, 1.6))
    # signs: the big board is lit by its goose-neck lamps, bands throw a little light on the floor in front
    add(s, "rect", ELECTRONICS, (-47.12, 7.62, -9.7), 15.0, 7, dir=(-.5, -.86, 0), size=(.12, 9.6))
    for i in s.instances:
        if i["mesh"].startswith("arch_band_"): yaw = i["yaw"] * D; f = np.array([math.sin(yaw), 0, math.cos(yaw)]); add(s, "rect", i["group"], i["pos"] + f * .15, 2.2, 7, dir=(f[0], -.35, f[2]), size=(6.0, .7))
def outside(A):
    s = A.s
    for k, x in enumerate((-12.4, -7.4, -2.5, 2.5, 7.4, 12.4)):
        for z in (34.7, 36.5): lit = (k, z) not in ((1, 36.5), (4, 34.7)); A.put("arch_soffit_lamp", x, 5.30, z, group=WARM, tint=(1, 1, 1, float(lit)), flags=EXTERIOR); lit and add(s, "rect", WARM, (x, 5.22, z), 17.0, 12, size=(.6, .6))
    add(s, "rect", WARM, (0, 9.1, 34.0), 90.0, 50, dir=(0, -.12, 1), size=(18.0, 1.8)); add(s, "rect", WARM, (-31.5, 8.0, 32.7), 14.0, 24, dir=(0, -.12, 1), size=(5.0, .9)); add(s, "rect", WARM, (31.5, 8.0, 32.7), 14.0, 24, dir=(0, -.12, 1), size=(6.0, .9)); add(s, "rect", WARM, (-57.9, 5.42, 12.75), 11.0, 18, dir=(0, -.3, 1), size=(5.0, 1.1))
    # the housings stay out of the baked light: so close to the lamp they would throw a bright square onto the wall
    # a lamp over every outside door (above the red bell lamp) and four floodlights on the walls that keep the alley and the yards readable
    for x, y, z, a in ((48.3, 3.5, -25.5, 90), (48.3, 3.5, -15.5, 90), (48.3, 3.2, 6, 90), (48.3, 3.2, 29, 90), (-33, 2.98, -36.1, 180), (18.5, 3.2, -46.3, 180), (-46.2, 2.98, -34.1, -90), (28.2, 2.98, -34.1, 90), (-50.2, 3.2, 30.2, 0)): A.put("arch_wall_lamp", x, y, z, yaw=a, group=LOT, flags=EXTERIOR | NO_SHADOW_BAKE)
    for x, y, z, a, I in ((48.3, 6.15, -4.8, 90, 50), (48.3, 6.15, 19.2, 90, 58), (48.3, 6.15, 25.6, 90, 46), (-40.1, 6.15, -32.3, 180, 52), (33.5, 6.15, -32.3, 180, 58), (22.3, 4.65, -43.2, 90, 34), (38.0, 2.6, -48.8, -90, 30)): f = np.array([math.sin(a * D), 0, math.cos(a * D)]); A.put("arch_flood", x, y, z, yaw=a, group=LOT, flags=EXTERIOR | NO_SHADOW_BAKE); add(s, "spot", LOT, np.array([x, y, z]) + f * .34, I, 20, dir=(f[0] * .62, -.8, f[2] * .62), size=(.3, .2), cone=(42, 72))
    # lamps of the cars whose engines still run: outside.py lists them in s.beams
    for k, kind in s.beams:
        i = s.instances[k]; R = i["rot"] / np.linalg.norm(i["rot"], axis=0); h = mesh_head(i["mesh"]); L = (h["hi"][0] if h else 2.3); f = R @ np.array([1.0, 0, 0]); q = lambda u, v, w: i["pos"] + R @ np.array([u, v, w])
        if kind == "head": [add(s, "spot", LOT, q(L + .06, .68, w), 46.0, 26, dir=f + (0, -.07, 0), size=(.12, .12), cone=(13, 27)) for w in (-.6, .6)]
        if kind == "tail": [add(s, "sphere", RED, q(-L - .10, .78, w), .9, 6, size=(.08, .08)) for w in (-.62, .62)]
        if kind == "hazard": [add(s, "sphere", WARM, q(u * (L + .10), .72, 0), 1.6, 7, size=(.10, .10), flicker=1.0) for u in (-1, 1)]
    for i in s.instances:
        if i["mesh"] == "arch_wall_lamp": f = np.array([math.sin(i["yaw"] * D), 0, math.cos(i["yaw"] * D)]); add(s, "spot", WARM, i["pos"] + f * .30 - (0, .04, 0), 15.0, 13, dir=(f[0] * .14, -1, f[2] * .14), size=(.2, .2), cone=(45, 78)); i["group"] = WARM
        elif i["mesh"] == "arch_poster_case" and abs(i["pos"][0]) < 39: add(s, "rect", WARM, i["pos"] + (0, 2.17, .2), .8, 3, dir=(0, -1, -.25), size=(1.4, .05))
def emergency(A):
    """Exit signs over every way out and red emergency lamps along the walls. They are the only light left when the power fails."""
    s = A.s
    A.mesh("arch_exit_face", lambda m: m.quad((.18, .0125, -.0262), (-.18, .0125, -.0262), (-.18, .1925, -.0262), (.18, .1925, -.0262), "arch_exit", [(0, 0), (1, 0), (1, 1), (0, 1)]), lm=0)                       # red letters that shine, a hair in front of the plate, whose own light is off (tint 0)
    def ex(x, y, z, yaw, flags=0): s.put("exit_sign", x, z, yaw, y=y, group=RED, tint=(1, 1, 1, 0), flags=PROBE_LIT | flags, solid=False, hang=True); A.put("arch_exit_face", x, y, z, yaw=yaw, group=RED, flags=PROBE_LIT | flags); f = np.array([-math.sin(yaw * D), 0, -math.cos(yaw * D)]); add(s, "sphere", RED, np.array([x, y - .02, z]) + f * .22, .45, 5, size=(.06, .06))
    # wall side of these props is local +Z, so the front looks away from the wall
    for x, y, z, yaw in ((47.96, 2.86, 6, 90), (47.96, 2.56, 29, 90), (47.96, 3.16, -25.5, 90), (47.96, 3.16, -15.5, 90), (-44.5, 3.16, -31.96, 180), (25.5, 3.16, -31.96, 180), (18.5, 2.86, -45.96, 180), (-33, 2.70, -35.86, 180), (-45.96, 2.70, -34.1, -90), (27.96, 2.70, -34.1, 90), (-50.2, 2.86, 29.96, 0), (-59.9, 2.7, 11.96, 0), (-47.96, 3.06, 27, -90), (-47.96, 3.40, 8, -90), (-5.2, 2.99, 27.455, 0), (5.2, 2.99, 27.455, 0), (-50.2, 2.72, 11.96, 0), (32.04, 2.62, 29.2, -90), (45.2, 2.62, 21.84, 180), (-10.0, 2.69, -34.13, 0), (-47.96, 3.6, 13.75, -90)): ex(x, y, z, yaw)
    A.mesh("arch_lamp_pipe", lambda m: m.tube((-.1205, 0, .052), (-.1205, 1, .052), .0105, "metal_galv", 6), lm=0)
    def em(x, y, z, yaw, I=7.0, cone=(35, 75), low=-.75, up=.08, top=0):
        if top > y + .5: A.put("arch_lamp_pipe", x, y + .49, z, yaw=yaw, scale=(1, top - y - .49, 1), flags=PROBE_LIT)          # the lamp's own conduit is only half a meter long
        s.put("lamp_emergency", x, z, yaw, y=y, group=RED, flags=PROBE_LIT, solid=False, hang=True); f = np.array([-math.sin(yaw * D), 0, -math.cos(yaw * D)]); add(s, "spot", RED, np.array([x, y + up, z]) + f * .16, I, 13, dir=(f[0], low, f[2]), size=(.1, .1), cone=cone)
    for q in ((23.1, 3.4, -31.95, 180), (45.4, 3.4, -31.95, 180), (47.95, 3.4, -9.8, 90), (47.95, 3.4, 11.4, 90), (-47.95, 3.4, -20.6, -90), (-47.95, 3.4, 2.4, -90), (-47.95, 3.4, 25.2, -90), (-30, 3.4, 31.95, 0), (-12.2, 3.4, 31.95, 0), (12.2, 3.4, 31.95, 0), (24, 3.4, 31.95, 0), (-19.95, 3.2, -39.6, -90, 4.0), (-12.9, 1.96, -32.35, 0), (3.0, 4.3, -32.35, 0, 6.0), (-10.0, 3.4, -31.95, 180, 6.0), (9.0, 3.4, -45.95, 180, 6.0), (-63.95, 3.2, 0.4, -90, 4.0), (-56.8, 3.4, -9.95, 180, 4.0), (-42.4, 2.5, -35.85, 180, 3.4), (-48.35, 2.7, 24.4, 90, 5.0), (47.95, 2.5, 25.6, 90)): em(*q, top=4.14 if abs(q[0]) < 47.96 and -31.96 < q[2] < 31.96 and q[1] > 3 else 5.6 if q[1] > 3 else 0)          # up to the white band in the hall, to the roof in the dock and the auto shop
    # columns carry emergency lamps too, so the middle of the hall keeps its shape in a blackout. They hang high enough to be seen over shelves and set walls: check.py counts the places without a glow in sight
    for x, z, yaw in ((-18, -8, 180), (18, -8, 180), (-18, 8, 0), (18, 8, 0), (-30, 24, 0), (30, -24, 180), (-6, 24, 180), (-30, -24, 0), (30, 8, 0), (6, -24, 0), (6, -8, 0), (6, 8, 90), (-42, -24, -90), (-42, -8, 0), (18, -24, 90)): f = (math.sin(yaw * D), math.cos(yaw * D)); em(x + f[0] * -.22, 3.7, z - f[1] * .22, yaw, 10.0, (20, 50), -1.0, -.10, 6.6)          # narrow and aimed down: as long as there is no bake the light sits in probes 2.0 and 3.75 m up, a lamp right above one of them makes the whole column glow
def build(A): fixtures(A); skylights(A.s); props(A); outside(A); emergency(A)
