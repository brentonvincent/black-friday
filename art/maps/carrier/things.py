"""What stands around on the floating base: desks, consoles, chutes, pods, flasks, winches, containers, shops, docks and the parked transports of the Liquidators. Simple bodies of the right size under the names of the plan (docs/briefs/map_carrier.md, "New models"); the artists make them finer, a new file data/mesh/<name>.bfm in place of ours is enough.
Every piece: its foot at y = 0, its front looks to -z."""
from base import *
from forms import *
import layout
C = layout.C; NEAR = (12, 1e9)
def legs(m, w, d, h, t=.05, mat="car_steel"): [m.box(x - t / 2, x + t / 2, 0, h, z - t / 2, z + t / 2, mat, skip="yY") for x in (-w / 2 + t, w / 2 - t) for z in (-d / 2 + t, d / 2 - t)]
def screen(m, x, y, z, w, h, mat, tilt=0, back=True):
    """A flat screen that looks to -z."""
    with m.at(x, y, z, yaw=180, pitch=tilt):
        m.box(-w / 2, w / 2, -h / 2, h / 2, -.03, 0, "plastic_black", skip="" if back else "z"); m.quad((-w / 2 + .02, -h / 2 + .02, .002), (w / 2 - .02, -h / 2 + .02, .002), (w / 2 - .02, h / 2 - .02, .002), (-w / 2 + .02, h / 2 - .02, .002), mat)
def desk(m):
    w, d, h = C.KINDS["desk"]; m.box(-w / 2, w / 2, .72, .78, -d / 2 + .05, d / 2 - .05, "car_steel", bevel=.008)
    for e in (-1, 1): m.box(e * (w / 2 - .06) - .04, e * (w / 2 - .06) + .04, 0, .72, -d / 2 + .12, d / 2 - .12, "car_green", bevel=.01, skip="y")
    m.box(-w / 2 + .1, w / 2 - .1, .12, .72, d / 2 - .20, d / 2 - .16, "car_green"); m.box(w / 2 - .62, w / 2 - .14, .06, .70, -d / 2 + .16, d / 2 - .24, "car_steel", skip="Y")
    for u, k in ((-.62, "car_screen"), (.10, "car_screen_o")): screen(m, u, 1.06, .14, .62, .37, k); m.box(u - .03, u + .03, .78, .92, .15, .19, "plastic_black"); m.box(u - .12, u + .12, .78, .795, .06, .24, "plastic_black", skip="y")
    m.box(-.62 - .21, -.62 + .21, .78, .80, -.22, -.07, "plastic_black", skip="y"); m.box(.02, .30, .78, .80, -.22, -.07, "plastic_black", skip="y"); m.box(.78, 1.02, .78, .81, -.24, .10, "cardboard", skip="y")
def console(m):
    w, d, h = C.KINDS["console"]; m.box(-w / 2, w / 2, .70, .78, -d / 2 + .04, d / 2 - .10, "car_steel", bevel=.008); m.box(-w / 2, w / 2, 0, h, d / 2 - .26, d / 2 - .02, "car_steel", bevel=.02, skip="y")
    for e in (-1, 1): m.box(e * (w / 2 - .06) - .05, e * (w / 2 - .06) + .05, 0, .70, -d / 2 + .10, d / 2 - .26, "car_green", bevel=.01, skip="yZ")
    for i in range(3): screen(m, (i - 1) * 1.10, 1.52, d / 2 - .27, 1.0, .72, "car_screen" if i != 1 else "car_screen_o", back=False)
    m.box(-w / 2 + .12, w / 2 - .12, .78, .84, -d / 2 + .18, -d / 2 + .52, "plastic_black", bevel=.01, skip="y")
    with m.lod(0): [m.box(x - .012, x + .012, .84, .852, -d / 2 + z - .012, -d / 2 + z + .012, k, skip="y") for i, x in enumerate(np.linspace(-1.45, 1.45, 24)) for z, k in ((.26, "car_screen" if i % 5 else "car_red"), (.40, "car_screen_o" if i % 3 else "metal_white"))]
    m.box(-w / 2 + .04, w / 2 - .04, 2.02, 2.12, d / 2 - .275, d / 2 - .255, "car_green", skip="Z")
def chair(m):
    m.tube((0, .06, 0), (0, .44, 0), .028, "car_steel", 8); m.box(-.24, .24, .44, .51, -.24, .24, "plastic_black", bevel=.02); m.box(-.22, .22, .58, 1.08, .20, .25, "plastic_black", bevel=.02); m.box(-.03, .03, .46, .66, .22, .27, "car_steel")
    for i in range(5): a = i * math.tau / 5; m.bar((0, .07, 0), (.29 * math.cos(a), .05, .29 * math.sin(a)), .035, .03, "car_steel", ends=True); m.tube((.28 * math.cos(a), .0, .28 * math.sin(a)), (.28 * math.cos(a), .05, .28 * math.sin(a)), .022, "plastic_black", 6)
def chute(m):
    """The mouth of a chute in a wall of steel, a short belt in front of it."""
    w, d, h = C.KINDS["chute"]; m.box(-w / 2, w / 2, .70, .80, -d / 2 + .02, d / 2 - .30, "plastic_black", skip="Z"); m.box(-w / 2, w / 2, 0, h, d / 2 - .28, d / 2 - .02, "car_steel", bevel=.02, skip="y"); [m.box(-w / 2, w / 2, .60, .88, z - .03, z + .03, "car_green") for z in (-d / 2 + .03,)]
    [m.tube((-w / 2 + .01, .74, z), (-w / 2 + .02, .74, z), .05, "car_steel", 8) for z in (-.2,)]; m.box(-w / 2 + .1, w / 2 - .1, 0, .60, -d / 2 + .10, d / 2 - .28, "car_steel", skip="yYZ"); z = d / 2 - .285; m.quad((w / 2 - .04, 1.70, z), (-w / 2 + .04, 1.70, z), (-w / 2 + .04, 1.95, z), (w / 2 - .04, 1.95, z), "car_orange")
    for x in (-1.05, 0, 1.05): m.box(x - .42, x + .42, .82, 1.56, z - .012, z, "plastic_black", skip="Z"); [m.box(x - .42 + i * .14, x - .42 + i * .14 + .13, .84, 1.54, z - .03, z - .014, "rubber") for i in range(6)]
    for x, a, b, c in ((-.9, .5, .34, .36), (.25, .42, .26, .30), (1.15, .56, .40, .40)): m.box(x - a / 2, x + a / 2, .80, .80 + b, -.22 - c / 2, -.22 + c / 2, "cardboard", bevel=.008, skip="y")
def pod(m):
    """A closed box for parcels that flies on a hook: evergreen, a lid of steel."""
    w, d, h = C.KINDS["pod"]; m.box(-w / 2 + .04, w / 2 - .04, .14, h * .82, -d / 2 + .04, d / 2 - .04, "car_green", bevel=.05); m.box(-w / 2, w / 2, h * .82, h, -d / 2, d / 2, "car_steel", bevel=.04); [m.box(x - .10, x + .10, 0, .15, -d / 2 + .10, d / 2 - .10, "plastic_black", skip="y") for x in (-w / 2 + .24, w / 2 - .24)]
    for e in (-1, 1): m.box(-.42, .42, .52, .64, e * (d / 2 - .04) - .008, e * (d / 2 - .04) + .008, "car_orange"); m.box(-.16, .16, h * .74, h * .90, e * (d / 2) - .012, e * d / 2 + .012, "metal_galv")
    m.tube((-.16, h + .02, 0), (.16, h + .02, 0), .02, "metal_galv", 6)
def flasks(m):
    """Four bottles of gas for the bells in a frame."""
    w, d, h = C.KINDS["flask"]; m.box(-w / 2, w / 2, 0, .08, -d / 2, d / 2, "car_steel", skip="y")
    for u in (-.28, .28):
        for v in (-.28, .28):
            with m.at(u, .08, v): m.lathe([(.25, 0), (.265, .04), (.265, 1.50)], "car_steel", 16); m.lathe([(.265, 1.50), (.25, 1.62), (.17, 1.74), (.07, 1.80)], "car_orange", 16); m.tube((0, 1.78, 0), (0, 1.96, 0), .04, "metal_galv", 8, caps="1")
    for y in (.62, 1.36): [m.box(-w / 2, w / 2, y, y + .06, z - .012, z + .012, "car_rail") for z in (-d / 2 + .02, d / 2 - .02)]; [m.box(x - .012, x + .012, y, y + .06, -d / 2 + .02, d / 2 - .02, "car_rail") for x in (-w / 2 + .012, w / 2 - .012)]
    [m.box(x - .025, x + .025, 0, 1.50, z - .025, z + .025, "car_rail", skip="y") for x in (-w / 2 + .03, w / 2 - .03) for z in (-d / 2 + .03, d / 2 - .03)]
def winch(m):
    w, d, h = C.KINDS["winch"]; r = .40
    for e in (-1, 1): m.box(e * w * .45 - .05, e * w * .45 + .05, 0, h, -d / 2 + .06, d / 2 - .06, "car_green", bevel=.03, skip="y"); m.tube((e * w * .36, .62, 0), (e * w * .39, .62, 0), r + .10, "car_steel", 24, caps="01"); m.tube((e * w * .45 + e * .05, .62, 0), (e * w * .45 + e * .10, .62, 0), .12, "car_steel", 12, caps="01")
    with m.lod(0): [ringtube(m, -w * .36 + (i + .5) * w * .72 / 9, .62, 0, r - .05, .068, "car_rope", 26, 6, axis="x", uv=(1, 3)) for i in range(9)]
    with m.lod(1): m.tube((-w * .36, .62, 0), (w * .36, .62, 0), r, "car_rope", 14)
    m.box(-w / 2, w / 2, 0, .10, -d / 2, d / 2, "car_steel", skip="y")
def container(m):
    w, d, h = C.KINDS["container"]; b = .11
    for z, e in ((-d / 2, -1), (d / 2, 1)):                 # corrugated long sides
        n = 21; xs = np.linspace(-w / 2 + b, w / 2 - b, n * 2 + 1); q = [(x, z - e * (.02 if i % 4 in (0, 1) else .055)) for i, x in enumerate(xs)]; q = q if e < 0 else q[::-1]; upright(m, q, .16, h - .11, "car_green")
    for x, e in ((-w / 2, -1), (w / 2, 1)): m.box(min(x, x - e * .05), max(x, x - e * .05), .16, h - .11, -d / 2 + b, d / 2 - b, "car_green", skip="x" if e > 0 else "X"); [m.tube((x + e * .015, .20, v), (x + e * .015, h - .15, v), .018, "metal_galv", 6) for v in (-.62, -.22, .22, .62)]
    for z in (-d / 2 + b / 2, d / 2 - b / 2): m.box(-w / 2, w / 2, .05, .16, z - b / 2, z + b / 2, "car_steel"); m.box(-w / 2, w / 2, h - .11, h, z - b / 2, z + b / 2, "car_steel"); [m.box(x - b / 2, x + b / 2, 0, h, z - b / 2, z + b / 2, "car_steel") for x in (-w / 2 + b / 2, w / 2 - b / 2)]
    for x in (-w / 2 + b / 2, w / 2 - b / 2): m.box(x - b / 2, x + b / 2, .05, .16, -d / 2, d / 2, "car_steel"); m.box(x - b / 2, x + b / 2, h - .11, h, -d / 2, d / 2, "car_steel")
    m.box(-w / 2 + .05, w / 2 - .05, h - .06, h - .02, -d / 2 + .05, d / 2 - .05, "car_green", skip="yxXzZ")
    for e in (-1, 1): z = e * (d / 2 - .012); x0, x1 = -w / 2 + b, w / 2 - b; q = ((x0, h * .67, z), (x1, h * .67, z), (x1, h * .77, z), (x0, h * .77, z)); m.quad(*(q if e > 0 else (q[1], q[0], q[3], q[2])), "car_orange")
def cabinet(m):
    """A switchboard: grey doors, a row of lamps, cables that leave through the floor."""
    w, d, h = C.KINDS["cabinet"]; m.box(-w / 2, w / 2, .08, h, -d / 2, d / 2, "car_steel", bevel=.02); m.box(-w / 2 + .04, w / 2 - .04, 0, .08, -d / 2 + .04, d / 2 - .04, "plastic_black", skip="yY")
    for e in (-1, 1):
        for u in (-.41, .41): z = e * (d / 2 + .006); m.box(u - .38, u + .38, .16, h - .22, z - .008, z + .008, "car_hull", bevel=.004); m.box(u + .30, u + .33, .95, 1.15, z - .02 * (e < 0) , z + .02 * (e > 0) + .004, "metal_galv")
        [m.box(u - .018, u + .018, h - .15, h - .115, e * (d / 2) - .012, e * d / 2 + .012, k) for u, k in ((-.60, "car_screen"), (-.52, "car_screen"), (-.44, "car_screen_o"), (.52, "car_screen"), (.60, "car_red"))]
        m.box(-.30, .10, 1.42, 1.60, e * (d / 2 + .014) - .003, e * (d / 2 + .014) + .003, "car_green")
KIND = dict(desk=desk, console=console, chute=chute, pod=pod, flask=flasks, winch=winch, container=container, cabinet=cabinet); NAME = dict(flask="car_flasks")
STORE = {"belt": ("conveyor", 1, 90), "pallet": ("pallet_boxes_a", 1, 0), "pallet_high": ("pallet_boxes_b", (1, 1.9 / 1.6, 1), 0), "rack": ("rack_full_a", (1, .925, 1), 0)}
def cover(s):
    r = random_of(5)
    for k, fn in KIND.items(): s.mesh(NAME.get(k, "car_" + k), fn, lm=0 if k in ("flask", "winch") else 8, lods=NEAR, dirt=.3)
    s.mesh("car_chair", chair, NEAR, lm=0)
    for y, Q in C.COVER.items():
        for i, (kind, x, z, a) in enumerate(Q):
            if (kind, x, z, y) in layout.BLOCKS: continue           # the tank rolls it flat: it is a marker, not a part of the map file
            if kind in STORE: n, k, t = STORE[kind]; s.put(n, x, z, a, y=y, scale=k, solid=False, tag=kind)
            elif kind in KIND: s.piece(NAME.get(kind, "car_" + kind), x, y, z, yaw=a + (180 if kind in ("desk", "console", "chute") else 0))          # in the plan one sits on their south side
            for u in dict(desk=(.55,), console=(-.75, .8)).get(kind, ()): p = at(x, z, a, u + r.uniform(-.1, .1), C.KINDS[kind][1] / 2 + .38); s.piece("car_chair", p[0], y, p[1], yaw=a + r.uniform(-50, 50))
def random_of(n):
    import random; return random.Random(n)
def front_desk(m):
    w, d, h = 5, 1.1, 1.1; m.box(-w / 2, w / 2, 0, h - .06, -d / 2 + .06, d / 2, "car_smooth", bevel=.04, skip="y"); m.box(-w / 2 - .04, w / 2 + .04, h - .06, h, -d / 2 - .02, d / 2 + .02, "car_steel", bevel=.01); m.box(-w / 2 + .4, w / 2 - .4, .30, .86, -d / 2 + .04, -d / 2 + .06, "car_green", skip="Z"); m.box(-w / 2 + .02, w / 2 - .02, .05, .08, -d / 2 + .05, -d / 2 + .06, "car_lamp", skip="Z")
    screen(m, 1.5, h + .26, .10, .62, .38, "car_screen"); m.box(1.47, 1.53, h, h + .10, .10, .14, "plastic_black"); m.box(-1.9, -1.3, h, h + .16, -.10, .30, "car_green", bevel=.01, skip="y")
def first_aid(m):
    w, d, h = 2.6, .7, 1.1; m.box(-w / 2, w / 2, 0, h - .05, -d / 2 + .04, d / 2, "metal_white", bevel=.02, skip="y"); m.box(-w / 2 - .02, w / 2 + .02, h - .05, h, -d / 2, d / 2, "car_steel", bevel=.008)
    for a, b in ((.36, .12), (.12, .36)): m.box(-a / 2, a / 2, .55 - b / 2, .55 + b / 2, -d / 2 + .030, -d / 2 + .041, "car_exit", skip="Z")
def shops(s):
    s.mesh("car_front_desk", front_desk, lm=10, lods=NEAR); s.mesh("car_first_aid", first_aid, lm=10, lods=NEAR); r = random_of(3)
    for n, (kind, x, z, a, y) in C.SHOPS.items():
        g = s.group_at(x, y, z)
        if kind == "buy_station": s.piece("car_front_desk", x, y, z, yaw=a)
        elif kind == "armor_counter": s.piece("car_first_aid", x, y, z, yaw=a); [s.put("eq_medkit" if i % 2 else "eq_pills", *at(x, z, a, u, .1), a + r.uniform(-20, 20), y=y + 1.1, solid=False, group=g) for i, u in enumerate((-.9, -.55, .5, .85))]
        elif kind in ("gun_laptop", "tech_laptop"): b, l = ("gun_counter", "laptop_gun") if kind == "gun_laptop" else ("service_desk", "laptop_tech"); s.put(b, x, z, a, y=y, solid=False); s.put(l, x, z, a, y=y + 1.05, solid=False, group=ALWAYS)
        else: s.put(kind, x, z, a, y=y, solid=False, group=ALWAYS if kind in ("atm", "claw_machine") else None)
    for x, z, y in C.VENDING: s.put("vending_drink", x, z, 180 if z < 0 else 0, y=y, solid=False, group=ALWAYS)
    for c, (area, x, z, a, y) in C.BREAKERS.items(): s.put("breaker_panel", x, z, a, y=y, solid=False, group=s.group(area))
def docks(s):
    """The tunnels the men come out of, and the two transports that stand on the landing deck: dark steel, a rust red band."""
    for n, d in C.ways_in().items():
        x, z = d["body"][0], d["body"][1]; key = n.lower().replace(" ", "_"); y = d["y"]
        if n in C.DOCKS:
            def fn(m, d=d, y=y):
                for p in d["floors"]: flat(m, [p], y + .002, "car_plate"); prism(m, p, y - 1.0, y - .16, "car_hull", top=False); prism(m, p, y + C.TUNNEL["height"], y + C.TUNNEL["height"] + .8, "car_hull")
                for u, v, w, dd, a in d["walls"]:
                    with m.at(u, 0, v, yaw=a): m.box(-w / 2, w / 2, y - .16, y + C.TUNNEL["height"], -dd / 2, dd / 2, "car_hull", skip="Yy")
            s.one("car_tunnel_" + key, fn, x, z, y=y, lm=5, group=OUT, dirt=.5)
        else:
            def fn(m, d=d, y=y):
                for u, v, w, dd, a in d["walls"]:
                    with m.at(u, 0, v, yaw=a): m.box(-w / 2, w / 2, y, y + 3.6, -dd / 2, dd / 2, "car_hull", skip="y")
                u, v, w, dd, a = d["body"]
                with m.at(u, 0, v, yaw=a):
                    m.box(-w / 2 - .15, w / 2 + .15, 3.6, 3.95, -dd / 2 - .15, dd / 2 + .15, "car_hull", bevel=.05); [m.box(-w / 2, w / 2, 2.95, 3.25, e * dd / 2 - .004, e * dd / 2 + .02 if e > 0 else e * dd / 2 + .004, "car_rust") if e > 0 else m.box(-w / 2, w / 2, 2.95, 3.25, -dd / 2 - .02, -dd / 2 + .004, "car_rust") for e in (-1, 1)]
                    for e in (-1, 1):
                        with m.at(e * (w / 2 + 1.3), 0, 0): m.lathe([(1.2, .70), (1.45, .70), (1.45, 1.0), (1.2, 3.4), (.35, 3.6), (.02, 3.62)], "car_hull", 24); m.lathe([(.02, 1.1), (1.2, 1.1)], "car_glow_dim", 24); m.box(-e * 1.35 if e > 0 else -.05, .05 if e > 0 else 1.35, 2.6, 2.8, -.12, .12, "car_steel")
            s.one("car_lighter_" + key, fn, x, z, y=0, lm=6, dirt=.5)
def everything(s): cover(s); shops(s); docks(s)
