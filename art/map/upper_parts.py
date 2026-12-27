"""What stands and hangs on the second level: the furniture of the security office, stored goods of the loft, gear of the dock gallery. Models only; where they stand is in upper.py (what stops people) and upper_look.py.
Every part has its back at local z = 0 and looks along +Z (walls: FACE in store.py), its floor is y = 0. Pictures and prints: upper_tex.py."""
import json, math, os
import numpy as np
from kit import *
from store import *
HERE = os.path.dirname(os.path.abspath(__file__)); AT = json.load(open(os.path.join(HERE, "upper_atlas.json"))); PX = AT["_size"]
CELLS = ["lanes", "kiosk", "entry", "lot", "grocery", "toys", "tv", "home", "guns", "apparel", "pharmacy", "dock", "auto", "catwalk", "stock", "alley", "front", "nosignal", "noise", "menu"]
BLACK, DARK, WHITE = "plastic_black", "metal_dark", "metal_white"

def paper(m, n, x, y, z, w=None, roll=0, back=0.0):
    """A print from the sheet, facing +Z, its middle at x, y. back: thickness of the board behind it."""
    a, b, c, d, wm, hm = AT[n]; w = w or wm; h = w * d / c; u0, u1, v0, v1 = a / PX[0], (a + c) / PX[0], 1 - (b + d) / PX[1], 1 - b / PX[1]
    with m.at(x, y, z, roll=roll):
        m.quad((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0), "arch_up_papers", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        if back: m.box(-w / 2, w / 2, -h / 2, h / 2, -back, -.0005, DARK, skip="Z")
def flat(m, n, x, y, z, w=None, turn=0, **kw):
    """The same lying on a table, the upper edge away from whoever sits at local +Z."""
    with m.at(x, y, z, yaw=turn):
        with m.at(0, 0, 0, pitch=-90): paper(m, n, 0, 0, 0, w, **kw)
TG = json.load(open(os.path.join(HERE, "upper_tags.json"))); TX = TG["_size"]; DC = json.load(open(os.path.join(HERE, "decals.json"))); SOFT = {"stain_0", "stain_1", "stain_2", "watermark", "scorch", "tires", "scuffs", "footprints"}
def cut(m, n, x, y, z, w=None, roll=0, stretch=1.0):
    """Paint from a can or a stencil (upper_tags.json), a stain or a trace of boots (decals.json) on a wall that looks along +Z."""
    sheet, size, mat = (TG, TX, "arch_up_tags") if n in TG else (DC, [DC["_size"]] * 2, "arch_decal_soft" if n in SOFT else "arch_decal"); a, b, c, d, wm, hm = sheet[n]; w = w or wm; h = w * hm / wm * stretch; u0, u1, v0, v1 = a / size[0], (a + c) / size[0], 1 - (b + d) / size[1], 1 - b / size[1]
    with m.at(x, y, z, roll=roll): m.quad((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
def cutflat(m, n, x, y, z, w=None, turn=0, **kw):
    """The same on the floor; whoever stands at local +Z reads it upright."""
    with m.at(x, y, z, yaw=turn):
        with m.at(0, 0, 0, pitch=-90): cut(m, n, 0, 0, 0, w, **kw)
def cell(k):
    k = CELLS.index(k) if isinstance(k, str) else k; e = .004; return k % 4 * .25 + e, k % 4 * .25 + .25 - e, 1 - (k // 4 + 1) * .1875 + e, 1 - k // 4 * .1875 - e
def picture(m, k, x0, x1, y0, y1, z, mat="arch_up_cctv"): u0, u1, v0, v1 = cell(k); m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
def strip(m, px, x0, x1, y0, y1, z):                        # px: part of the row of small displays below the pictures
    a, b, c, d = px; u0, u1, v0, v1 = a / 1024, c / 1024, 1 - d / 1024, 1 - b / 1024; m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "arch_up_cctv", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
def monitor(m, k, w=.46, h=.385, d=.34):
    """Tube monitor, 19 inches: deep case that narrows to the back, thick rim, slightly sunken glass, two knobs and a lamp. Middle of its front at the origin. k: a picture, None = dead, "shot" = dead with a hole."""
    r = .032; a, b, c, e = -w / 2 + r, w / 2 - r, -h / 2 + r + .014, h / 2 - r
    m.box(-w / 2, w / 2, -h / 2, h / 2, -.05, 0, BLACK, skip="Z"); m.box(-w / 2 + .012, w / 2 - .012, -h / 2 + .012, h / 2 - .02, -d * .62, -.05, BLACK, skip="Z")
    with m.lod(0): m.box(-w / 2 + .06, w / 2 - .06, -h / 2 + .05, h / 2 - .07, -d, -d * .62, BLACK, skip="Z")
    for x0, x1, y0, y1 in ((-w / 2, w / 2, e, h / 2), (-w / 2, w / 2, -h / 2, c), (-w / 2, a, c, e), (b, w / 2, c, e)): m.quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), BLACK)
    for q in (((a, c, 0), (b, c, 0), (b, c, -.012), (a, c, -.012)), ((b, e, 0), (a, e, 0), (a, e, -.012), (b, e, -.012)), ((a, e, 0), (a, c, 0), (a, c, -.012), (a, e, -.012)), ((b, c, 0), (b, e, 0), (b, e, -.012), (b, c, -.012))): m.quad(*q, BLACK)
    if k is None or k == "shot":
        m.quad((a, c, -.012), (b, c, -.012), (b, e, -.012), (a, e, -.012), "arch_pane")
        if k == "shot":
            with m.lod(0): r_ = np.random.default_rng(6); [m.quad((0, 0, -.0112), (math.cos(t) * L, math.sin(t) * L, -.0112), (math.cos(t + .05) * L, math.sin(t + .05) * L, -.0112), (0, .004, -.0112), "metal_white") for t, L in zip(np.linspace(0, math.tau, 12)[:-1] + r_.uniform(0, .3, 11), r_.uniform(.05, .15, 11))]; m.tube((0, 0, -.0116), (0, 0, -.0110), .018, "arch_steel_dark", 9, caps="1")
    else: picture(m, k, a, b, c, e, -.012)
    with m.lod(0): [m.tube((x, -h / 2 + .022, 0), (x, -h / 2 + .022, .010), .008, DARK, 7, caps="1") for x in (w / 2 - .06, w / 2 - .09)]; m.box(w / 2 - .034, w / 2 - .026, -h / 2 + .018, -h / 2 + .026, 0, .002, "arch_led_red" if k is None else "wpn_glow_green", skip="z")
def mug(m, x, y, z, mat="arch_trim", turn=0):
    with m.at(x, y, z, yaw=turn): m.tube((0, 0, 0), (0, .095, 0), .038, mat, 12, .041); m.tube((0, .094, 0), (0, .012, 0), .036, mat, 12, .034); m.quad((-.03, .075, .03), (.03, .075, .03), (.03, .075, -.03), (-.03, .075, -.03), "arch_bark"); m.pipe([(.036, .078, 0), (.068, .070, 0), (.068, .034, 0), (.036, .022, 0)], .006, mat, 6)
def cable(m, a, b, sag, r=.005, mat="rubber", n=6):
    a, b = np.array(a, float), np.array(b, float); m.pipe([a + (b - a) * t - np.array([0, sag * 4 * t * (1 - t), 0]) for t in np.linspace(0, 1, n + 1)], r, mat, 5)
def legs(m, w, d, h, mat=DARK, r=.022):
    for x in (-w / 2 + r, w / 2 - r):
        for z in (r, d - r): m.box(x - r, x + r, 0, h, z - r, z + r, mat, skip="yY")

# ---------------------------------------------------------------- security office
def console(m):
    """The wall of monitors on a steel frame, a long desk in front of it: 21 tubes, one big flat screen, some of them dead."""
    for x in (-2.18, -1.1, 1.1, 2.18): m.box(x - .02, x + .02, 0, 2.32, .03, .07, "arch_beam", skip="y"); m.box(x - .02, x + .02, 0, 2.32, .38, .42, "arch_beam", skip="y"); m.box(x - .02, x + .02, 0, .012, .0, .46, "arch_beam", skip="y")
    for y in (.80, 1.225, 1.65, 2.075): m.box(-2.2, 2.2, y - .018, y, .03, .42, "arch_plate"); m.box(-2.2, 2.2, y - .034, y + .012, .418, .43, "arch_beam")
    m.box(-2.2, 2.2, 2.30, 2.325, .02, .44, "arch_beam")
    R = [["grocery", None, "entry", "lot", "front", "noise", "toys", "home"], ["dock", "auto", None, 0, 0, "guns", "shot", "apparel"], ["alley", "nosignal", "stock", 0, 0, "catwalk", "pharmacy", None]]; jit = np.random.default_rng(4)
    for j, row in enumerate(R):                             # rows from the top down
        for i, k in enumerate(row):
            if k == 0: continue
            y = (1.862, 1.437, 1.012)[j] + .012; x = -1.925 + .55 * i
            with m.at(x + jit.uniform(-.012, .012), y, .40 + jit.uniform(-.006, .012), yaw=jit.uniform(-3, 3), pitch=(7, 1, -5)[j]): monitor(m, k)
    m.box(-.52, .52, .86, 1.60, .37, .41, BLACK, bevel=.006)                                      # the big one: four pictures
    for q, (x0, y0) in enumerate(((-.50, 1.235), (.003, 1.235), (-.50, .885), (.003, .885))): picture(m, ("lanes", "kiosk", "tv", "menu")[q], x0, x0 + .497, y0, y0 + .345, .4105)
    with m.lod(0):
        paper(m, "note_c", .50, .90, .4125, roll=-6); paper(m, "note_b", -1.10, 1.70, .425, roll=5); paper(m, "calendar", 2.03, 1.32, .4326, .22, roll=1); paper(m, "cctv_note", -1.38, 2.20, .4326, .20); r = np.random.default_rng(9)
        for i in range(13): x = -2.0 + .33 * i + r.uniform(-.1, .1); cable(m, (x, r.choice((1.0, 1.45, 1.9)), .06), (x + r.uniform(-.3, .3), .02, r.uniform(.02, .12)), r.uniform(.02, .12), r.choice((.004, .006)))
        for x in (-1.6, .4, 1.9): cable(m, (x, 2.33, .2), (x + .2, 2.45, .12), .05, .007)
    # desk
    m.box(-2.2, 2.2, .735, .775, .44, 1.14, "arch_laminate", bevel=.006, mats={"y": DARK}); m.box(-2.2, 2.2, .72, .735, .46, 1.12, DARK, skip="Y"); m.box(-2.16, 2.16, .10, .72, .47, .485, "arch_gray")
    for x in (-1.92, 0, 1.92):
        m.box(x - .24, x + .24, .05, .72, .50, 1.08, "arch_gray", bevel=.006)
        with m.lod(0): [(m.box(x - .225, x + .225, y0, y1, 1.08, 1.092, "arch_gray", bevel=.003, skip="z"), m.box(x - .06, x + .06, y1 - .05, y1 - .036, 1.092, 1.108, "metal_brushed", skip="z")) for y0, y1 in ((.07, .36), (.375, .53), (.545, .70))]
    def keyb(x, z, a):
        with m.at(x, .776, z, yaw=a): m.box(-.225, .225, 0, .018, -.082, .082, BLACK, bevel=.004); flat(m, "keys_pc", 0, .0186, 0, .43)
    keyb(-.95, .93, 4); keyb(1.2, .95, -9)
    with m.at(.02, .776, .86): m.box(-.20, .20, 0, .05, -.10, .11, DARK, bevel=.006); strip(m, (200, 962, 512, 1016), -.17, -.02, .012, .040, .1115); m.tube((.10, .05, 0), (.10, .075, 0), .028, BLACK, 10, .016); m.tube((.10, .07, 0), (.115, .15, .01), .006, "metal_brushed", 6); m.tube((.115, .145, .01), (.119, .18, .014), .013, BLACK, 8, .011, caps="1"); [m.box(-.17 + .035 * i, -.145 + .035 * i, .05, .057, -.05 + .035 * j, -.025 + .035 * j, "arch_trim" if (i + j) % 4 else "arch_red") for i in range(5) for j in range(3)]     # the box one turns the cameras with
    mug(m, -.42, .776, .74, "arch_green", 40); mug(m, 1.72, .776, .70, "arch_trim", 200); mug(m, 1.62, .776, .84, "arch_red", 100); flat(m, "report", -1.55, .7765, .90, turn=12); flat(m, "report", -1.38, .7772, .80, turn=-20); flat(m, "rota", 1.98, .7765, .88, turn=-7); flat(m, "still_1", .62, .7765, .74, turn=16)
    with m.at(-1.95, .776, .72): m.box(-.11, .11, 0, .045, -.09, .10, BLACK, bevel=.008); m.box(-.10, -.045, .045, .075, -.10, .10, BLACK, bevel=.01); m.quad((-.02, .0455, .08), (.09, .0455, .08), (.09, .0455, -.06), (-.02, .0455, -.06), "arch_gray"); [m.box(-.012 + .034 * i, .012 + .034 * i, .0455, .051, -.045 + .034 * j, -.021 + .034 * j, "arch_trim", skip="y") for i in range(3) for j in range(4)]    # telephone
def dvr(m):
    """Recorder cabinet: a 19 inch rack without its door, lamps that still blink."""
    m.box(-.30, .30, 0, 2.0, 0, .60, "arch_gray", skip="Z"); [m.box(x, x + .03, 0, 2.0, .57, .60, "arch_gray", bevel=.004) for x in (-.30, .27)]; m.box(-.27, .27, .02, 1.98, .02, .03, "arch_steel_dark", skip="xXyYz"); [m.box(-.30, .30, y, y + .04, .57, .60, "arch_gray") for y in (0, 1.96)]; y = .07
    for k, h in enumerate((.18, .09, .09, .045, .09, .18, .09, .045, .135, .09, .09, .22)):
        z = .53 if k != 5 else .60; m.box(-.265, .265, y, y + h - .006, .05, z, BLACK if k % 3 else DARK, skip="z", bevel=.003)
        with m.lod(0):
            if k in (1, 2, 4, 6, 9, 10): o = (k * 37) % 5 * 20; strip(m, (516 + o, 966, 876 + o, 1002), -.10, .22, y + .022, y + .060, z + .0008); m.box(-.24, -.14, y + .02, y + h - .03, z, z + .004, "arch_steel_dark", skip="z")
            elif h > .1: [m.box(-.22, .22, y + .03 + .022 * i, y + .040 + .022 * i, z, z + .003, "arch_steel_dark", skip="z") for i in range(int((h - .05) / .022))]
            [m.tube((sx * .25, y + h / 2, z), (sx * .25, y + h / 2, z + .004), .005, "metal_galv", 6, caps="1") for sx in (-1, 1)]
        y += h
    picture(m, "menu", -.12, .12, 1.735, 1.915, .5315); m.box(-.14, .14, 1.72, 1.93, .525, .5305, BLACK, skip="z")
    with m.lod(0): r = np.random.default_rng(2); [cable(m, (-.24 + .035 * i, y0, .55), (-.24 + .06 * i, y0 - r.uniform(.25, .6), .56), -.02, .0035, mat, 4) for i, (y0, mat) in enumerate(((.95, "arch_paint_blue"), (.93, "arch_red"), (.99, "rubber"), (1.42, "arch_yellow"), (1.40, "rubber"), (1.44, "arch_trim")))]; paper(m, "note_b", .22, 1.60, .602, roll=-8); m.box(-.2, .1, 2.0, 2.09, .1, .42, "arch_trim", bevel=.01)
def cabinet(m):
    """Low steel cabinet with two sliding doors."""
    m.box(-.8, .8, .06, .88, 0, .44, "arch_gray", bevel=.006); m.box(-.78, .78, 0, .06, .03, .40, BLACK, skip="yY"); m.box(-.81, .81, .88, .92, 0, .46, "arch_laminate", bevel=.005)
    for x0, x1, z in ((-.78, .02, .445), (-.02, .78, .452)): m.box(x0, x1, .09, .86, .44, z, "arch_gray", bevel=.003, skip="z"); u = x0 + .06 if x0 < -.1 else x1 - .06; m.box(u - .014, u + .014, .42, .56, z, z + .003, DARK, skip="z")
def coffee(m):
    """Coffee maker with its pot, paper cups, a note, sugar, a stain."""
    with m.at(-.35, 0, .22): m.box(-.11, .11, 0, .035, -.13, .13, BLACK, bevel=.008); m.box(-.11, .11, .035, .30, -.13, -.03, BLACK, bevel=.008); m.box(-.11, .11, .26, .37, -.13, .12, BLACK, bevel=.012); m.lathe([(.055, .037), (.072, .06), (.074, .13), (.055, .185), (.05, .20)], "arch_pane", 14); m.lathe([(.052, .20), (.056, .215), (.0, .215)], BLACK, 14); m.pipe([(.0, .195, .05), (.0, .19, .115), (.0, .09, .125), (.0, .08, .075)], .009, BLACK, 6); m.box(.05, .075, .30, .312, .118, .122, "arch_led_red", skip="z"); m.box(-.09, .09, .305, .35, .121, .1225, "metal_brushed", skip="z")
    for i, (x, z) in enumerate(((-.08, .16), (-.08, .16), (-.08, .16))): m.tube((x, .0 + .022 * i, z), (x, .10 + .022 * i, z), .028, "arch_trim", 12, .038)
    m.tube((.06, .0, .30), (.06, .10, .30), .028, "arch_trim", 12, .038); mug(m, .20, 0, .16, "arch_orange", 70); mug(m, .31, 0, .27, "arch_paint_blue", 250); m.box(.42, .58, 0, .10, .10, .22, "cardboard", bevel=.004); m.box(.44, .56, .10, .14, .12, .20, "arch_trim")
    flat(m, "note_c", .04, .0015, .12, turn=20)
def firstaid(m):
    m.box(-.20, .20, 0, .30, .03, .17, "metal_white", bevel=.012)
    for a, b in ((.018, .062), (.062, .018)): m.box(-a, a, .15 - b, .15 + b, .17, .1725, "arch_red", skip="z")
    m.box(-.05, .05, .30, .325, .08, .11, "arch_red", bevel=.006)
def lockers(m):
    """Five lockers of the night shift. One stands open, one was opened without a key."""
    W = 1.9; n = 5; w = W / n; m.box(-W / 2, W / 2, .08, 1.80, 0, .42, "arch_green", skip="Zy"); m.box(-W / 2, W / 2, 0, .08, .04, .40, BLACK, skip="yY"); m.faces(np.array([[(-W / 2, 1.80, .45), (W / 2, 1.80, .45), (W / 2, 1.95, 0), (-W / 2, 1.95, 0)]], float), "arch_green"); m.faces(np.array([[(-W / 2, 1.80, 0), (-W / 2, 1.80, .45), (-W / 2, 1.95, 0)], [(W / 2, 1.80, .45), (W / 2, 1.80, 0), (W / 2, 1.95, 0)]], float), "arch_green")
    for i in range(n + 1): x = -W / 2 + w * i; m.box(max(x - .012, -W / 2), min(x + .012, W / 2), .08, 1.80, .40, .425, "arch_green", skip="zyY")
    m.box(-W / 2, W / 2, 1.77, 1.80, .40, .425, "arch_green", skip="zxX"); m.box(-W / 2, W / 2, .08, .11, .40, .425, "arch_green", skip="zxX")
    def door(lines=True):                                   # hinge at the origin, the leaf goes along +X
        m.box(.004, w - .028, .115, 1.765, 0, .018, "arch_green", bevel=.004)
        with m.lod(0): [m.box(.09, w - .115, y, y + .010, .018, .024, "arch_green_dark", skip="z") for y in [1.56 + .03 * q for q in range(5)] + [.24 + .03 * q for q in range(5)]]; m.box(w - .085, w - .055, .92, 1.06, .018, .030, "metal_galv", bevel=.003, skip="z"); m.tube((w - .07, .98, .03), (w - .07, .98, .040), .010, "metal_brushed", 8, caps="1")
    for i in range(n):
        x = -W / 2 + w * i + .014
        with m.at(x, 0, .424, yaw={1: -74, 3: -11}.get(i, 0)): door()
        with m.lod(0): a, b, c, d, _, _ = AT["numbers"]; u0, u1 = (a + c * i / 5) / PX[0], (a + c * (i + 1) / 5) / PX[0]; v0, v1 = 1 - (b + d) / PX[1], 1 - b / PX[1]; i in (1, 3) or m.quad((x + .13, 1.44, .4435), (x + .21, 1.44, .4435), (x + .21, 1.48, .4435), (x + .13, 1.48, .4435), "arch_up_papers", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    x = -W / 2 + w * 1.5; m.box(x - w / 2 + .014, x + w / 2 - .014, 1.45, 1.465, .02, .40, "arch_green"); m.pipe([(x - .16, 1.36, .2), (x + .16, 1.36, .2)], .010, "metal_galv", 6); m.box(x - .15, x + .12, .62, 1.32, .10, .30, "fabric_dark", bevel=.05); m.box(x - .10, x + .10, .12, .30, .10, .36, "arch_orange", bevel=.03)         # a jacket, a lunch box
def desk(m):
    """Office desk with an old flat screen, papers and a lamp that is off."""
    m.box(-.85, .85, .72, .76, 0, .70, "arch_laminate", bevel=.006); m.box(-.82, .82, .30, .72, .03, .045, "arch_gray"); m.box(-.84, -.80, 0, .72, .03, .67, "arch_gray", skip="Y"); m.box(.42, .84, .05, .72, .04, .66, "arch_gray", bevel=.005)
    with m.lod(0): [(m.box(.435, .825, a, b, .66, .672, "arch_gray", bevel=.003, skip="z"), m.box(.57, .69, b - .05, b - .036, .672, .686, "metal_brushed", skip="z")) for a, b in ((.07, .38), (.395, .54), (.555, .70))]
    with m.at(-.18, .761, .22, yaw=-8): m.box(-.10, .10, 0, .012, -.08, .08, BLACK, bevel=.003); m.box(-.02, .02, .012, .14, -.02, .0, BLACK); m.box(-.24, .24, .11, .43, .0, .03, BLACK, bevel=.006); m.quad((-.222, .13, .0305), (.222, .13, .0305), (.222, .412, .0305), (-.222, .412, .0305), "arch_pane"); paper(m, "note_b", .19, .44, .031, .06, roll=8)
    with m.at(-.18, .761, .48, yaw=-4): m.box(-.225, .225, 0, .018, -.075, .075, BLACK, bevel=.004); flat(m, "keys_pc", 0, .0186, 0, .43)
    flat(m, "report", .28, .7615, .46, turn=-14); flat(m, "report", .33, .762, .40, turn=9); flat(m, "still_0", .58, .7615, .30, turn=-24); flat(m, "note_a", .16, .7615, .28, turn=30); mug(m, -.66, .761, .22, "arch_green", 120)
    with m.at(.66, .761, .16): m.tube((0, 0, 0), (0, .02, 0), .075, "arch_green_dark", 14, caps="1"); m.pipe([(0, .02, 0), (-.02, .24, .02), (-.13, .40, .09)], .007, "metal_brushed", 6); m.tube((-.12, .41, .08), (-.19, .33, .14), .030, "arch_green_dark", 12, .070)
def chair(m):
    """Swivel chair: star foot, gas spring, worn seat."""
    for i in range(5): a = math.tau * i / 5 + .3; x, z = math.cos(a), math.sin(a); m.bar((0, .085, 0), (x * .29, .062, z * .29), .035, .026, BLACK, ends=True); m.tube((x * .29 - z * .018, .028, z * .29 + x * .018), (x * .29 + z * .018, .028, z * .29 - x * .018), .027, BLACK, 8, caps="01")
    m.tube((0, .08, 0), (0, .30, 0), .030, BLACK, 10); m.tube((0, .30, 0), (0, .44, 0), .016, "metal_brushed", 8); m.box(-.12, .12, .43, .455, -.12, .12, BLACK, skip="Y"); m.box(-.24, .24, .455, .53, -.22, .24, "fabric_dark", bevel=.03)
    with m.at(0, .60, -.235, pitch=-9): m.box(-.215, .215, .0, .46, -.035, .035, "fabric_dark", bevel=.03); m.box(-.05, .05, -.16, .22, -.055, -.036, BLACK, bevel=.006)
    for sx in (-1, 1): m.pipe([(sx * .235, .47, .02), (sx * .295, .50, .02), (sx * .295, .69, .02)], .012, BLACK, 6); m.box(sx * .295 - .025, sx * .295 + .025, .69, .715, -.13, .13, BLACK, bevel=.010)
def filing(m):
    """Three low filing cabinets, the printer and binders on top."""
    for k in range(3):
        x0, x1 = -.70 + .467 * k, -.70 + .467 * (k + 1) - .004; m.box(x0, x1, .03, .72, 0, .58, "arch_trim" if k != 1 else "arch_gray", bevel=.005); m.box(x0 + .02, x1 - .02, 0, .03, .03, .55, BLACK, skip="yY")
        for a, b in ((.05, .37), (.385, .70)): o = .09 if (k, a) == (1, .385) else .0; m.box(x0 + .015, x1 - .015, a, b, .58, .592 + o, "arch_trim" if k != 1 else "arch_gray", bevel=.003, skip="z"); m.box((x0 + x1) / 2 - .06, (x0 + x1) / 2 + .06, b - .085, b - .07, .592 + o, .610 + o, "metal_brushed", skip="z"); m.quad(((x0 + x1) / 2 - .05, b - .15, .5928 + o), ((x0 + x1) / 2 + .05, b - .15, .5928 + o), ((x0 + x1) / 2 + .05, b - .11, .5928 + o), ((x0 + x1) / 2 - .05, b - .11, .5928 + o), "arch_trim")
    with m.at(-.42, .721, .30): m.box(-.21, .21, 0, .19, -.18, .17, "arch_trim", bevel=.012); m.box(-.16, .16, .19, .30, -.17, -.12, "arch_trim", bevel=.004); m.box(-.15, .15, .06, .075, .17, .27, "arch_gray"); flat(m, "report", 0, .0765, .21); m.quad((.07, .195, .12), (.18, .195, .12), (.18, .195, .06), (.07, .195, .06), "arch_pane")
    paper(m, "binders", .34, .721 + .166, .16, .52); m.box(.08, .60, .721, 1.02, .02, .159, "arch_gray", skip="Z")
def lost(m):
    """The box of lost things: an umbrella, a shoe, a scarf, one crutch."""
    m.box(-.42, .42, .0, .012, .06, .68, "cardboard", skip="y"); [m.box(*q, "cardboard") for q in ((-.42, .42, 0, .50, .06, .068), (-.42, .42, 0, .50, .672, .68), (-.42, -.412, 0, .50, .068, .672), (.412, .42, 0, .50, .068, .672))]; m.box(-.41, .41, .36, .37, .07, .67, "arch_bark", skip="xXzZy"); paper(m, "lost", 0, .27, .6815, .5)
    with m.at(0, .50, .68, pitch=38): m.box(-.42, .42, 0, .20, -.006, 0, "cardboard")
    with m.at(-.18, .40, .34): m.box(-.20, .20, -.02, .10, -.16, .16, "fabric_tint", bevel=.05)
    with m.at(.16, .38, .30, yaw=30): m.box(-.18, .18, 0, .09, -.10, .12, "arch_red", bevel=.045)
    with m.at(.10, .42, .52, yaw=70): m.box(-.14, .14, 0, .06, -.045, .045, "leather", bevel=.02); m.box(-.14, -.04, .05, .12, -.04, .04, "leather", bevel=.02)
    m.pipe([(.30, .10, .56), (.36, .86, .16), (.365, .92, .13), (.33, .95, .11), (.30, .92, .12)], .010, "wood_dark", 7); m.tube((.31, .25, .50), (.352, .76, .216), .035, "arch_green_dark", 9, .014)
def keyboard_box(m):
    """Open key cabinet: rows of hooks, keys with colored tags, one hook empty: the gate."""
    m.box(-.24, .24, -.30, .30, 0, .006, "arch_gray", skip="z"); [m.box(*q, 0, .07, "arch_gray") for q in ((-.24, .24, .29, .30), (-.24, .24, -.30, -.29), (-.24, -.23, -.29, .29), (.23, .24, -.29, .29))]; paper(m, "keys", 0, .245, .0068, .20); r = np.random.default_rng(5)
    for j in range(5):
        y = .17 - .095 * j; m.box(-.22, .22, y - .008, y + .008, .006, .012, "metal_galv", skip="z")
        for i in range(8):
            x = -.196 + .056 * i; m.tube((x, y, .012), (x, y - .004, .028), .0022, "metal_brushed", 5, caps="1")
            if (i, j) in ((2, 1), (5, 3), (6, 3), (0, 4)) or r.random() < .12: continue
            a = r.uniform(-14, 14)
            with m.at(x, y - .004, .022, roll=a): m.box(-.009, .009, -.034, -.008, -.002, .002, str(r.choice(("arch_red", "arch_green", "arch_yellow", "arch_trim", "arch_orange")))); m.box(-.004, .004, -.066, -.034, -.001, .001, "metal_brushed" if r.random() < .6 else "arch_brass")
    with m.at(-.24, 0, .07, yaw=-164): m.box(0, .47, -.30, .30, -.012, 0, "arch_gray", bevel=.003)
def board(m):                                               # whiteboard with its tray
    m.box(-.62, .62, -.40, .40, 0, .012, "arch_alu", skip="z"); paper(m, "whiteboard", 0, 0, .0125, 1.2); m.box(-.40, .40, -.42, -.40, 0, .06, "arch_alu"); [m.tube((x, -.392, .04), (x + .12, -.392, .042), .008, c, 7, caps="01") for x, c in ((-.3, "arch_red"), (-.1, "arch_steel_dark"), (.1, "arch_green"))]
def clock(m): m.tube((0, 0, 0), (0, 0, .035), .158, BLACK, 26, .150); a, b, c, d, _, _ = AT["clock"]; t = np.arange(26) * math.tau / 26; q = np.stack([np.cos(t), np.sin(t)], 1); U = lambda p: ((a + c * (.5 + .5 * p[0])) / PX[0], 1 - (b + d * (.5 - .5 * p[1])) / PX[1]); m.faces(np.array([[(0, 0, .030), (*q[i] * .147, .030), (*q[(i + 1) % 26] * .147, .030)] for i in range(26)]), "arch_up_papers", np.array([[U((0, 0)), U(q[i] * .97), U(q[(i + 1) % 26] * .97)] for i in range(26)]))
def fallen_door(m):
    """The steel door of the office. It opened outward; somebody wanted in."""
    m.box(-.70, .70, 0, .045, -1.04, 1.04, "arch_gray", bevel=.004)
    with m.at(0, .0455, .0, pitch=-90): m.sign("employees_only", 0, .42, .0006, h=.26); paper(m, "security", 0, .72, .0006, .72)
    m.box(-.62, -.59, .045, .10, .02, .20, "metal_brushed", bevel=.004); [m.box(.68, .715, .008, .036, z - .06, z + .06, "metal_galv") for z in (-.8, 0, .8)]
def hung_ceiling(m, x0, x1, z0, z1, y, holes=()):
    """Tiles of 60 x 60 cm in a white grid. holes: tiles that are gone; there one looks into the dark."""
    nx, nz = round((x1 - x0) / .61), round((z1 - z0) / .61); wx, wz = (x1 - x0) / nx, (z1 - z0) / nz; P = [[(x0 + i * wx, y, z0 + k * wz), (x0 + (i + 1) * wx, y, z0 + k * wz), (x0 + (i + 1) * wx, y, z0 + (k + 1) * wz), (x0 + i * wx, y, z0 + (k + 1) * wz)] for i in range(nx) for k in range(nz) if (i, k) not in holes]
    with m.flatten("y"): m.quad((x0, y + .085, z0), (x1, y + .085, z0), (x1, y + .085, z1), (x0, y + .085, z1), "arch_steel_dark")          # what one sees through the gaps. A rectangle of its own in the light map
    with m.flatten("y"):
        m.faces(np.array(P, float), "arch_ceiling", None, None, (1, .30, 0))
        for i in range(nx + 1): m.box(x0 + i * wx - .012, x0 + i * wx + .012, y - .010, y + .02, z0, z1, "metal_white", skip="YzZ")
        for k in range(nz + 1): m.box(x0, x1, y - .010, y + .02, z0 + k * wz - .012, z0 + k * wz + .012, "metal_white", skip="YxX")

# ---------------------------------------------------------------- loft
def carton(m, x0, x1, y0, h, z0, z1, mat="cardboard"): m.box(x0, x1, y0, y0 + h, z0, z1, mat, bevel=.004); m.box((x0 + x1) / 2 - .025, (x0 + x1) / 2 + .025, y0 + h, y0 + h + .001, z0, z1, "arch_trim", skip="yxXzZ"); m.box((x0 + x1) / 2 - .025, (x0 + x1) / 2 + .025, y0 + h - .07, y0 + h, z1, z1 + .001, "arch_trim", skip="zxXyY")
def gift(m, x, y, z, w, h, d, a, c, k):
    with m.at(x, y, z, yaw=a): m.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, c, bevel=.004); m.box(-.016, .016, 0, h + .002, -d / 2 - .002, d / 2 + .002, k, skip="y"); m.box(-w / 2 - .002, w / 2 + .002, 0, h + .002, -.016, .016, k, skip="y"); [m.pipe([(0, h, 0), (s_ * .05, h + .05, 0), (s_ * .085, h + .025, 0), (0, h + .004, 0)], .009, k, 5) for s_ in (-1, 1)]
def ball(m, x, y, z, r, c): 
    with m.at(x, y, z): m.sphere(r, c, 12); m.tube((0, r * .96, 0), (0, r * 1.12, 0), r * .16, "arch_brass", 8, caps="1")
def cane(m, h=1.7, r=.045):
    """Candy cane as tall as a man: red and white rings."""
    pts = [np.array((0, y, 0)) for y in np.linspace(0, h - .28, 13)] + [np.array((.20 - .20 * math.cos(t), h - .28 + .20 * math.sin(t), 0)) for t in np.linspace(0, math.pi * .98, 9)[1:]]
    for i, (a, b) in enumerate(zip(pts, pts[1:])): m.tube(a, b, r, "arch_red" if i % 2 else "metal_white", 10, caps="01" if i in (0, len(pts) - 2) else "")
def shelf(m, kind):
    """Shelving of 2.44 x 0.6 m with four boards: decorations on their way from one season to the next."""
    for x in (-1.2, 0, 1.2):
        for z in (.03, .57): m.box(x - .018, x + .018, 0, 2.2, z - .018, z + .018, "arch_beam", skip="y")
    Y = (.10, .72, 1.32, 1.92); r = np.random.default_rng(20 if kind == "a" else 33)
    for y in Y: m.box(-1.215, 1.215, y - .025, y, .012, .588, "arch_up_osb", mats={"z": "arch_beam", "Z": "arch_beam", "x": "arch_beam", "X": "arch_beam"})
    with m.lod(0): [m.bar((x, .15, .03), (x + 1.2, 1.9, .03), .03, .003, "arch_beam", up=(0, 0, 1)) for x in (-1.2, 0)]
    if kind == "a":
        carton(m, -1.10, -.62, .10, .40, .08, .52); carton(m, -.58, -.16, .10, .46, .10, .55); carton(m, .12, .62, .10, .38, .06, .54); carton(m, .66, 1.12, .10, .44, .10, .52); paper(m, "season", -.86, .30, .5225, .36, roll=2); paper(m, "season", .89, .33, .5225, .34, roll=-3)
        [ball(m, -1.02 + .235 * i + r.uniform(-.02, .02), .72 + .095, .20 + .22 * (i % 2), .095, ("arch_red", "arch_brass", "arch_green", "arch_brass", "arch_red")[i % 5]) for i in range(5)]; carton(m, .10, .70, .72, .30, .10, .50); [gift(m, x, y, z, w, h, d, a, c, k) for x, y, z, w, h, d, a, c, k in ((.90, .72, .30, .30, .24, .26, 8, "arch_red", "arch_brass"), (.24, 1.02, .30, .22, .14, .20, -12, "arch_green", "arch_trim"), (.52, 1.02, .28, .20, .20, .20, 20, "arch_red", "arch_trim"))]
        carton(m, -1.12, -.50, 1.32, .34, .08, .50); carton(m, -.44, -.06, 1.32, .28, .10, .54); paper(m, "season", -.80, 1.50, .5025, .36); [m.tube((x, 1.32, .14 + .10 * i), (x + .02, 1.32 + .44, .14 + .10 * i), .045, c, 10, caps="1") for i, (x, c) in enumerate(((.18, "arch_red"), (.30, "arch_green"), (.22, "arch_brass"), (.36, "arch_red")))]; carton(m, .58, 1.10, 1.32, .30, .08, .50)
        for x0, x1 in ((-1.05, -.45), (-.35, .15), (.40, 1.06)): carton(m, x0, x1, 1.92, r.uniform(.22, .34), .08, .52)
    else:
        for i in range(3):                                  # rolled banners
            for j in range(4 - i): m.tube((-1.16, .165 + .108 * i, .11 + .115 * j + .055 * i), (-.10 + .06 * ((i + j) % 3), .165 + .108 * i, .11 + .115 * j + .055 * i), .055, ("arch_red", "metal_white", "arch_orange", "arch_green")[(i + 2 * j) % 4], 10, caps="01")
        carton(m, .10, .66, .10, .42, .08, .54); carton(m, .70, 1.12, .10, .36, .10, .52); paper(m, "season", .38, .32, .5425, .40, roll=-2)
        for i, x in enumerate((-1.0, -.66, -.34)):          # pumpkins of last month
            with m.at(x, .72, .30, yaw=40 * i): m.lathe([(.02, 0), (.09, .008), (.15, .06), (.155, .12), (.12, .19), (.05, .215), (.02, .20)], "arch_orange", 14); m.tube((0, .20, 0), (.02, .27, .01), .016, "arch_bark", 6, .010, caps="1")
        carton(m, .06, .56, .72, .36, .10, .52); carton(m, .62, 1.10, .72, .28, .08, .54); [ball(m, -1.04 + .19 * i, 1.32 + .075, .22 + .16 * (i % 2), .075, ("arch_brass", "arch_red", "arch_brass", "arch_green", "arch_red")[i]) for i in range(5)]; gift(m, .28, 1.32, .30, .34, .26, .30, 5, "arch_green", "arch_brass"); gift(m, .72, 1.32, .32, .28, .20, .28, -14, "arch_red", "arch_trim"); carton(m, -1.02, -.42, 1.92, .30, .08, .52); carton(m, .10, .64, 1.92, .26, .10, .50)
def lights_string(m, pts, n, sag=.10, bulb=.016):
    """A string of colored bulbs along a line; the bulbs glow."""
    P = [np.array(p, float) for p in pts]; k = 0
    for a, b in zip(P, P[1:]):
        L = np.linalg.norm(b - a); q = [a + (b - a) * t - np.array([0, sag * L * 4 * t * (1 - t) * .5, 0]) for t in np.linspace(0, 1, 9)]; m.pipe(q, .0035, "arch_green_dark", 4)
        for i in range(max(2, int(L * n))): t = (i + .5) / max(2, int(L * n)); p = a + (b - a) * t - np.array([0, sag * L * 4 * t * (1 - t) * .5 + .020, 0]); m.tube(p + (0, .018, 0), p - (0, .022, 0), bulb * .62, ("wpn_bulb_red", "wpn_bulb_green", "wpn_bulb_orange", "wpn_bulb_blue")[k % 4], 6, bulb * .35, caps="1"); k += 1
def deer(m):
    """Plywood reindeer for the roof, painted, with a brace behind it."""
    q = [(-.46, 0), (-.40, 0), (-.36, .42), (-.30, .52), (.18, .52), (.24, .42), (.26, 0), (.32, 0), (.36, .46), (.40, .66), (.52, .98), (.60, 1.02), (.74, .98), (.80, 1.04), (.78, 1.12), (.62, 1.20), (.56, 1.26), (.66, 1.44), (.62, 1.46), (.60, 1.40), (.52, 1.52), (.48, 1.50), (.55, 1.36), (.50, 1.26), (.44, 1.42), (.34, 1.52), (.31, 1.49), (.40, 1.36), (.45, 1.22), (.38, 1.12), (.26, .86), (-.34, .84), (-.46, .88), (-.50, .82), (-.42, .74), (-.44, .50)]
    m.plate([q], .018, "arch_clay", side="arch_plywood", back=True); m.tube((.785, 1.08, .009), (.785, 1.08, .024), .035, "arch_red", 12, caps="1"); m.tube((.60, 1.12, .018), (.60, 1.12, .020), .014, "arch_steel_dark", 8, caps="1"); m.bar((-.05, .70, 0), (-.05, .02, -.42), .05, .022, "arch_plywood", ends=True)

def throne(m):
    """The chair of the store's Santa: a box of plywood, gold paint, red velvet with buttons, a seat that has held a thousand children."""
    m.box(-.60, .60, 0, .12, .0, 1.0, "arch_red", bevel=.012); m.box(-.46, .46, .12, .42, .08, .84, "arch_brass", bevel=.012); m.box(-.40, .40, .40, .53, .20, .88, "arch_red", bevel=.05); m.box(-.46, .46, .42, 1.50, .05, .17, "arch_brass", bevel=.02); m.box(-.37, .37, .54, 1.42, .15, .225, "arch_red", bevel=.04)
    for s in (-1, 1):
        m.box(min(s * .46, s * .36), max(s * .46, s * .36), .40, .74, .17, .84, "arch_brass", bevel=.012); m.box(min(s * .475, s * .345), max(s * .475, s * .345), .735, .79, .16, .87, "arch_red", bevel=.025); m.sphere_at((s * .42, 1.56, .11), .062, "arch_brass"); m.sphere_at((s * .41, .775, .88), .045, "arch_brass")
    m.tube((0, 1.44, .11), (0, 1.60, .11), .20, "arch_brass", 14, .10, caps="1"); m.sphere_at((0, 1.68, .11), .085, "arch_red")
    with m.lod(0): [m.sphere_at((x, y, .228), .016, "arch_brass") for x in (-.22, 0, .22) for y in (.76, .98, 1.20)]
    with m.at(.10, .53, .55, yaw=16): m.lathe([(.145, 0), (.150, .03), (.125, .05), (.10, .13), (.05, .22), (.015, .27)], "arch_red", 14); m.tube((0, .0, 0), (0, .05, 0), .155, "arch_trim", 14, .150, caps="1"); m.sphere_at((.03, .28, .02), .032, "arch_trim")          # his cap: he left in a hurry
def backdrop(m):
    """Three painted boards on a frame of battens, a string of bulbs around them, cotton snow at their foot, a price."""
    W, H = 3.0, 2.25; m.box(-W / 2, W / 2, .03, H + .03, .0, .022, "arch_plywood", skip="Z"); m.quad((-W / 2, .03, .0225), (W / 2, .03, .0225), (W / 2, H + .03, .0225), (-W / 2, H + .03, .0225), "arch_up_scene", [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x in (-1.42, -.5, .5, 1.42): m.box(x - .022, x + .022, 0, H, -.045, 0, "arch_plywood"); m.bar((x, 1.35, -.045), (x, .02, -.52), .045, .022, "arch_plywood", ends=True); m.box(x - .05, x + .05, 0, .10, -.60, -.44, "arch_bark", bevel=.02)
    for y in (.25, 1.2, 2.1): m.box(-W / 2, W / 2, y - .022, y + .022, -.066, -.045, "arch_plywood")
    for x0, x1, y0, y1 in ((-W / 2 - .03, W / 2 + .03, H + .02, H + .08), (-W / 2 - .03, -W / 2 + .03, 0, H + .02), (W / 2 - .03, W / 2 + .03, 0, H + .02)): m.box(x0, x1, y0, y1, -.01, .045, "arch_red", bevel=.006)
    r = np.random.default_rng(6)
    for i in range(9): x = -1.36 + .34 * i + r.uniform(-.05, .05); m.box(x - r.uniform(.17, .25), x + r.uniform(.17, .25), -.02, r.uniform(.05, .13), .02, r.uniform(.22, .42), "metal_white", bevel=.045)
    with m.at(1.02, 0, .46, yaw=-14): m.tube((0, 0, 0), (0, 1.16, 0), .014, "metal_brushed", 7); m.tube((0, 0, 0), (0, .02, 0), .15, "metal_dark", 16, caps="1"); paper(m, "santa", 0, 1.30, .018, .52, back=.008)
def bulbs(m):
    """The bulbs around the painted wall."""
    lights_string(m, [(-1.5, .30, .05), (-1.5, 2.30, .05), (0, 2.30, .05), (1.5, 2.30, .05), (1.5, .30, .05)], 5.0, 0, .021)
def camp(m):
    """What the night guard keeps beside his chair: a crate, a thermos, soup, field glasses, comics, the good mug."""
    m.box(-.26, .26, 0, .40, -.20, .20, "arch_plywood", bevel=.006); [m.box(-.265, .265, y, y + .07, -.205, .205, "arch_bark", skip="yY") for y in (.02, .30)]
    m.tube((-.16, .40, -.08), (-.16, .63, -.08), .044, "arch_green", 14); m.tube((-.16, .63, -.08), (-.16, .70, -.08), .040, "metal_brushed", 14, .034, caps="1"); mug(m, .02, .40, .10, "arch_trim", 60); m.tube((.17, .40, -.12), (.17, .50, -.12), .036, "arch_red", 12); m.tube((.17, .495, -.12), (.17, .497, -.12), .034, "arch_bark", 12, caps="1"); m.bar((.17, .49, -.12), (.20, .60, -.10), .012, .004, "metal_brushed", ends=True)
    with m.at(-.10, .40, .12, yaw=34): [m.tube((s * .032, .032, -.05), (s * .032, .032, .06), .022, BLACK, 10, .030, caps="01") for s in (-1, 1)]; m.box(-.02, .02, .02, .044, -.03, .01, BLACK)
    for i in range(6):
        with m.at(.36 + .01 * (i % 3), .012 * i, .02, yaw=(17, -8, 30, 4, -21, 12)[i]): m.box(-.11, .11, 0, .011, -.15, .15, ("arch_red", "arch_trim", "arch_paint_blue", "arch_yellow", "arch_trim", "arch_green")[i], skip="y")
    m.tube((.52, 0, .16), (.52, .115, .16), .033, "arch_red", 12, caps="1"); m.tube((.47, .033, -.10), (.58, .033, -.05), .033, "metal_brushed", 12, caps="01")
def bedroll(m):
    """A sleeping bag on cardboard, half open, a rolled jacket as a pillow."""
    m.box(-.42, .42, 0, .014, -1.02, 1.02, "cardboard", skip="y"); m.box(-.33, .33, .014, .10, -.98, .62, "arch_steel", bevel=.045); m.box(-.31, .10, .09, .125, -.40, .60, "arch_orange", bevel=.02)
    with m.at(.16, .10, .12, yaw=6): m.box(-.17, .19, 0, .05, -.48, .46, "arch_steel", bevel=.022)
    with m.at(0, .014, .80, yaw=8): m.box(-.24, .24, 0, .12, -.12, .12, "fabric_dark", bevel=.055)
def wreath(m, R=.55):
    """A wreath from the front of the store, two boxes high, one bow, bulbs that are gone."""
    r = np.random.default_rng(12); n = 150
    for i in range(n): a = math.tau * i / n + r.uniform(-.03, .03); k = R + r.uniform(-.09, .09); p = np.array((math.cos(a) * k, math.sin(a) * k, .06 + r.uniform(-.03, .05))); b = a + r.uniform(-1.0, 1.0); L = r.uniform(.11, .19); q = p + np.array((math.cos(b) * L, math.sin(b) * L, r.uniform(-.01, .07))); m.bar(p, q, .034, .016, "arch_green_dark" if i % 3 else "arch_green", ends=True)
    m.pipe([(math.cos(a) * R, math.sin(a) * R, .05) for a in np.linspace(0, math.tau, 25)], .055, "arch_green_dark", 8)
    for i in range(11): a = math.tau * (i + .3) / 11; ball(m, math.cos(a) * (R + .02 * (-1) ** i), math.sin(a) * (R + .02 * (-1) ** i), .135, .042, ("arch_red", "arch_brass")[i % 2])
    with m.at(0, -R, .15): [m.tube((0, 0, 0), (s * .20, .07 * (1 if s > 0 else .8), .02), .025, "arch_red", 8, .080, caps="1") for s in (-1, 1)]; m.sphere(.045, "arch_red", 10); [m.bar((0, 0, .01), (s * .10, -.30, .02), .07, .006, "arch_red", up=(0, 0, 1)) for s in (-1, 1)]
def tarp(m, L, W, H, low=.72, seed=0):
    """A dust sheet over something that nobody wants to see again: high at the back, low in front, folds that fall from the edges."""
    n = 64; a = np.arange(n) * math.tau / n; f = lambda q: np.clip(1.32 * q, -1, 1); top = lambda z: low + (H - low) / (1 + math.exp((z / W + .06) * 26))          # z: from the back (-W / 2) to the front
    r1, r2 = np.sin(a * 9 + seed), np.sin(a * 17 + 2 * seed); R = []
    for s in (.0, .35, .7, .93, 1.0): x, z = f(np.cos(a)) * L / 2 * s, f(np.sin(a)) * W / 2 * s; R.append(np.stack([x, np.array([top(q) for q in z]) - .014 * (s < .9) * (1 + r2), z], 1))
    e = np.array([top(q) for q in R[-1][:, 2]])
    for k, amp in ((.90, .010), (.62, .026), (.30, .044), (.03, .062)): o = 1 + 2 * amp * (r1 + .6 * r2) + 2.2 * amp; R.append(np.stack([R[4][:, 0] * o, e * k + (.012 if k < .1 else 0), R[4][:, 2] * o], 1))
    R = np.array(R); du = np.roll(R, -1, 1) - np.roll(R, 1, 1); dv = np.gradient(R, axis=0); N = np.cross(dv, du); N[0] = (0, 1, 0); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); N *= np.where((N * (R - np.array([0, .35, 0]))).sum(2, keepdims=True) < 0, -1, 1)
    q = [(k, i) for k in range(len(R) - 1) for i in range(n)]; I = lambda A: np.array([[A[k, i], A[k + 1, i], A[k + 1, (i + 1) % n], A[k, (i + 1) % n]][::-1] for k, i in q]); P = I(R); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) + np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]); flip = (g * I(N).sum(1)).sum(1) < 0
    Q_, M = P.copy(), I(N); Q_[flip], M[flip] = Q_[flip][:, ::-1], M[flip][:, ::-1]; m.faces(Q_, "fabric_tint", None, M, (.95, .55, 0))

# ---------------------------------------------------------------- dock gallery
def punch(m):
    """Time clock with its rack of cards. It stopped at five, too."""
    m.box(-.15, .15, -.20, .20, 0, .13, "arch_gray", bevel=.012); m.tube((0, .06, .13), (0, .06, .142), .095, BLACK, 20, .092, caps=""); a, b, c, d, _, _ = AT["clock"]; t = np.arange(20) * math.tau / 20; q = np.stack([np.cos(t), np.sin(t)], 1); U = lambda p: ((a + c * (.5 + .5 * p[0])) / PX[0], 1 - (b + d * (.5 - .5 * p[1])) / PX[1]); m.faces(np.array([[(0, .06, .1405), (q[i][0] * .090, .06 + q[i][1] * .090, .1405), (q[(i + 1) % 20][0] * .090, .06 + q[(i + 1) % 20][1] * .090, .1405)] for i in range(20)]), "arch_up_papers", np.array([[U((0, 0)), U(q[i]), U(q[(i + 1) % 20])] for i in range(20)]))
    m.box(-.07, .07, -.13, -.10, .13, .150, BLACK, bevel=.004); m.tube((.10, -.155, .13), (.10, -.155, .138), .014, "arch_led_red", 8, caps="1")
    for s in (-1, 1): m.box(s * .44 - .20, s * .44 + .20, -.20, .16, 0, .03, DARK, bevel=.004); paper(m, "cards", s * .44, -.02, .0312, .38)
def panel_box(m):
    """Fuse box of the gallery: closed, with a lock, conduits that come down from the pipes above."""
    m.box(-.24, .24, 0, .74, 0, .14, "arch_gray", bevel=.008); m.box(-.215, .215, .03, .71, .14, .150, "arch_gray", bevel=.004, skip="z"); m.box(.15, .18, .32, .42, .150, .168, DARK, bevel=.004); m.sign("hazard_voltage", -.04, .52, .1506, h=.13); paper(m, "lights_3b", -.02, .24, .1506, .20); m.tube((-.10, .74, .05), (-.10, 1.22, .05), .016, "metal_galv", 7); m.tube((.02, .74, .05), (.02, 1.28, .05), .012, "metal_galv", 7)
    with m.lod(0): [m.tube((x, .735, .05), (x, .765, .05), r_, "metal_galv", 8, caps="1") for x, r_ in ((-.10, .024), (.02, .020))]; [m.box(-.235, -.222, y, y + .07, .135, .156, DARK) for y in (.12, .54)]
def hats(m):
    """Row of hooks with hard hats, a vest and a clipboard."""
    m.box(-.75, .75, .10, .18, 0, .018, "arch_plywood"); r = np.random.default_rng(8)
    for i, c in enumerate(("arch_yellow", "arch_orange", "arch_yellow", None, "metal_white", None)):
        x = -.62 + .25 * i; m.pipe([(x, .14, .018), (x, .13, .07), (x, .16, .085)], .006, "metal_galv", 5)
        if c: 
            with m.at(x, .06, .10, pitch=72, yaw=r.uniform(-14, 14)): m.lathe([(.155, 0), (.150, .008), (.128, .012), (.120, .06), (.09, .105), (.04, .128), (0, .130)], c, 14); m.box(-.014, .014, .02, .134, -.10, .10, c, bevel=.006)
    m.box(.06, .22, -.62, .10, .02, .08, "arch_orange", bevel=.02); m.box(.055, .225, -.34, -.29, .018, .083, "metal_white"); m.box(.50, .74, -.22, .11, .018, .024, "arch_plywood"); paper(m, "rota", .62, -.06, .0246, .20)
def bulkhead(m):
    """Oval lamp in a wire cage: for walls (front +Z) and, turned, for ceilings."""
    m.tube((0, 0, 0), (0, 0, .045), .105, "arch_gray", 16, .100); m.tube((0, 0, .045), (0, 0, .085), .086, "arch_lens", 14, .060, caps="1")
    with m.lod(0): [m.pipe([(math.cos(a) * .10, math.sin(a) * .10, .04), (math.cos(a) * .09, math.sin(a) * .09, .085), (0, 0, .102)], .0045, "metal_galv", 5) for a in np.linspace(0, math.tau, 7)[:-1]]; m.pipe([(math.cos(a) * .093, math.sin(a) * .093, .074) for a in np.linspace(0, math.tau, 15)], .0045, "metal_galv", 4)
