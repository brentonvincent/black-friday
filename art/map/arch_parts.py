"""Things fixed to the building: doors, dock and roll-up doors, the big indoor sign, department bands, display walls, pipes, ducts, cable trays, notice boards. Same conventions as arch.py."""
import math
import numpy as np
from kit import *
from store import *
from arch import vnoise, lin, COLUMNS, TRAILERS, ROLL_DOORS, SKYLIGHTS
from arch_out import full_logo, panes
from arch_yard import lotsign
from layout import BAY_H

FACE = dict(n=0, e=-90, s=180, w=90)                        # wall of the hall -> yaw that turns local +Z into the room
# ---------------------------------------------------------------- doors
def leaf(m, w, h, kind, bar=False):
    """Hinged door leaf. Hinge edge at x = 0, runs along +X, inner side +Z, back at z = 0. bar: push bar on the inner side (every outside door has one)."""
    t = .045; col = dict(staff="arch_gray", fire="arch_red", glass="arch_alu", rx="arch_green")[kind]
    if kind == "glass":
        for a, b, c, d in ((0, .09, 0, h), (w - .09, w, 0, h), (.09, w - .09, 0, .28), (.09, w - .09, h - .11, h), (.09, w - .09, 1.0, 1.08)): m.box(a, b, c, d, 0, t, col, bevel=.004)
        for c, d in ((.28, 1.0), (1.08, h - .11)): m.quad((.09, c, .028), (w - .09, c, .028), (w - .09, d, .028), (.09, d, .028), "glass"); m.quad((w - .09, c, .018), (.09, c, .018), (.09, d, .018), (w - .09, d, .018), "glass")
    else:
        m.box(0, w, .01, h, 0, t, col, bevel=.004); m.box(.03, w - .03, .03, .30, t, t + .004, "metal_brushed", skip="z"); m.box(.03, w - .03, .03, .30, -.004, 0, "metal_brushed", skip="Z")
        if kind != "fire" and not bar:                      # small wired-glass window in a frame
            x0, x1 = w - .36, w - .14
            for z in (t, -.006): m.box(x0 - .03, x1 + .03, 1.42, 2.02, z, z + .006, "metal_dark"); m.box(x0, x1, 1.45, 1.99, z + (.006 if z > 0 else -.001), z + (.0075 if z > 0 else 0), "arch_pane")
        m.box(w - .16, w - .06, .98, 1.28, t, t + .005, "metal_brushed", bevel=.002, skip="z"); m.box(w - .16, w - .06, .98, 1.28, -.005, 0, "metal_brushed", bevel=.002, skip="Z")
    if bar and kind != "glass": m.box(w - .13, w - .09, .98, 1.28, -.06, -.045, "metal_brushed", bevel=.004); [m.box(w - .125, w - .095, y, y + .03, -.05, 0, "metal_brushed") for y in (1.0, 1.23)]                                        # pull handle outside
    if kind == "fire" or bar: m.box(.06, w - .06, .98, 1.08, t, t + .055, "metal_brushed", bevel=.012); m.box(.08, w - .08, 1.0, 1.06, t + .055, t + .075, "arch_red", bevel=.008)          # no lettering: the game mirrors this mesh for the right leaf
    m.box(.02, .26, h - .12, h - .05, t, t + .06, "metal_dark", bevel=.006)
    for y in (.25, h / 2, h - .3): m.tube((-.008, y - .05, .01), (-.008, y + .05, .01), .011, "metal_brushed", 6, caps="01")
def doors(A):
    L = lambda w, h, kind, bar=False: A.mesh(f"arch_leaf_{kind}_{round(w * 100)}", lambda m: leaf(m, w, h, kind, bar), lm=0)
    # leaves of the doors that the game opens and closes (kind 1 in outside.DOORS); the client puts them in and looks for these names
    for kind, w in (("fire", .99), ("rx", .79), ("staff", .79), ("staff", .69)): L(w, 2.28, kind, True)
    def pair(axis, c, face, w, h, kind, side, skip=(), ajar=(0, 0), mirror=False):
        """Both leaves folded back against the wall. axis x: wall runs along X at z = face; side: +1 or -1, the direction the leaves lie on. ajar: degrees away from the wall."""
        n = L(w / 2 - .01, h - .02, kind)
        for k, s_ in enumerate((-1, 1)):
            if k in skip: continue
            hinge = c + s_ * w / 2; a = ajar[k]             # open leaf points away from the doorway
            if axis == "x": yaw = (0 if s_ > 0 else 180) + (a if (s_ > 0) == (side < 0) else -a); A.put(n, hinge, .005, face + side * (.012 if (s_ > 0) == (side > 0) else .06), yaw=yaw)
            else: yaw = (-90 if s_ > 0 else 90) + (a if (s_ > 0) == (side > 0) else -a); A.put(n, face + side * (.012 if (s_ > 0) == (side < 0) else .06), .005, hinge, yaw=yaw)
    pair("x", -44.5, -32.3, 2.4, 2.5, "staff", -1, ajar=(86, 6)); pair("x", 25.5, -32.3, 2.4, 2.5, "staff", -1, ajar=(4, 11)); pair("z", -34.1, -20, 2.4, 2.5, "staff", 1, skip=(1,), ajar=(7, 0)); pair("z", -34.1, 22, 2.4, 2.5, "staff", -1, skip=(1,), ajar=(3, 0))
    pair("z", 27, -48.3, 2.0, 2.4, "staff", -1, ajar=(5, 9)); pair("x", -50.2, 12.3, 1.8, 2.4, "glass", 1, ajar=(5, 12))
    pair("z", 29.2, 32.0, 1.8, 2.3, "rx", 1, skip=(1,), ajar=(5, 0)); pair("x", 45.2, 21.8, 1.8, 2.3, "rx", 1, skip=(0,), ajar=(0, 7))
    A.mesh("arch_leaf_lost", lambda m: leaf(m, 1.19, 2.48, "staff"), lm=0); A.put("arch_leaf_lost", 21.2, .03, -36.8, yaw=100, pitch=-90); A.put("arch_leaf_lost", -21.0, .03, -33.9, yaw=8, pitch=-90)          # two leaves were kicked in and lie on the floor
    # headers over the inner openings: closed boxes with a sign
    def header(m, w, sign, h=.34, lit=False): m.box(-w / 2, w / 2, 0, h, 0, .09, "arch_green", bevel=.006, skip="z"); m.box(-w / 2, w / 2, -.03, 0, 0, .1, "arch_orange", skip="z"); sign and m.sign(sign, 0, h / 2, .092, h=h * .72)
    A.mesh("arch_header_staff", lambda m: header(m, 2.6, "employees_only"), lm=12)
    for x in (-44.5, 25.5): A.put("arch_header_staff", x, 2.62, -32.0, yaw=0)
    A.put("arch_header_staff", -48.0, 2.52, 27, yaw=90)
    # garden doors: the game draws the sliding leaves, here is the drive box over them
    A.mesh("arch_door_drive", lambda m: (m.box(-3.2, 3.2, 0, .24, 0, .16, "arch_alu", bevel=.01, skip="z"), m.box(-.12, .12, -.06, 0, .05, .13, "plastic_black", bevel=.008)), lm=8)
    for z in (-25.5, -15.5): A.put("arch_door_drive", 48.3, 2.62, z, yaw=90, flags=EXTERIOR | LIGHTMAPPED); A.put("arch_door_drive", 48.0, 2.62, z, yaw=-90)
    # number plates and warnings beside the outside doors
    A.mesh("arch_door_plate", lambda m: (m.box(-.24, .24, -.17, .17, 0, .012, "metal_dark", skip="z"), m.sign("employees_only", 0, 0, .014, w=.44)), lm=0)
    for x, z, a in ((48.3, 4.5, 90), (48.3, 27.7, 90), (-31.9, -36.1, 180), (17.2, -46.3, 180), (-46.2, -32.9, -90), (28.2, -35.35, 90), (-48.95, 30.2, 0)): A.put("arch_door_plate", x, 1.62, z, yaw=a, group=LOT, flags=EXTERIOR)

def dock_doors(A):
    def overhead(m, number):
        """Raised sectional door with tracks, seal pads, leveler plate, bumpers, signal light. Origin: floor at the middle of the opening on the inside face, +Z into the dock."""
        w, h = 2.8, 3.0
        for s_ in (-1, 1):
            x = s_ * (w / 2 + .05); m.box(x - .03, x + .03, 0, h + .12, .03, .09, "metal_galv", skip="y"); p = [(x, h + .12 + .28 * math.sin(a), .06 + .28 * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 5)]
            for a, b in zip(p, p[1:]): m.bar(a, b, .06, .06, "metal_galv", up=(1, 0, 0))
            m.box(x - .03, x + .03, h + .37, h + .43, .34, 3.35, "metal_galv", skip="z"); m.box(x - .012, x + .012, h + .4, 5.3, 1.9, 1.92, "metal_galv", skip="yY"); m.box(x - .012, x + .012, h + .4, 5.3, 3.28, 3.3, "metal_galv", skip="yY")
            m.box(x - s_ * .02 - .02, x - s_ * .02 + .02, .5, 1.1, .1, .13, "arch_yellow", bevel=.004)
            a, b = sorted((s_ * (w / 2 - .42), s_ * (w / 2 + .1))); m.box(a, b, 0, h + .35, -.92, -.32, "rubber", bevel=.03, skip="y"); m.box(a - .001, b + .001, 1.0, 1.5, -.921, -.90, "arch_yellow", skip="Z")
            a, b = sorted((s_ * (w / 2 - .32), s_ * (w / 2 - .06))); m.box(a, b, .02, .3, -.34, -.3, "rubber")
        m.box(-w / 2 - .1, w / 2 + .1, h - .36, h + .45, -.92, -.32, "rubber", bevel=.03)            # head pad, closes the gap above the trailer
        for k in range(5): z0 = .42 + .58 * k; m.box(-w / 2 + .02, w / 2 - .02, h + .36, h + .405, z0, z0 + .56, "metal_white", bevel=.006); m.box(-w / 2 + .1, w / 2 - .1, h + .345, h + .36, z0 + .05, z0 + .1, "metal_galv", skip="Y"); m.box(-w / 2 + .1, w / 2 - .1, h + .345, h + .36, z0 + .46, z0 + .51, "metal_galv", skip="Y")
        m.tube((-w / 2 - .2, h + .62, .22), (w / 2 + .2, h + .62, .22), .035, "metal_galv", 8); [m.tube((x, h + .62, .22), (x + s_ * .7, h + .62, .22), .075, "metal_dark", 10, caps="01") for x, s_ in ((-.8, 1), (.8, -1))]
        m.box(-.95, .95, -.004, .012, -.3, 2.1, "arch_steel", C=(1, .5, .2), skip="y"); [m.box(a, b, .012, .014, -.3, 2.1, "arch_yellow", skip="yxXzZ") for a, b in ((-.95, -.83), (.83, .95))]
        m.box(1.72, 1.94, 1.55, 2.0, 0, .12, "metal_dark", bevel=.008, skip="z")
        with m.at(1.83, 1.88, .12): m.quad((-.06, -.06, .003), (.06, -.06, .003), (.06, .06, .003), (-.06, .06, .003), "arch_led_red")
        m.sign(f"dock_{number}", 2.2, 2.65, .012, h=.95); m.sign("hazard_forklift", -2.55, 2.0, .012, h=.42)
    def arm(m):
        """Swing-arm lamp beside a dock door, turned into the trailer. Origin: wall plate, +Z into the dock; the door is on the +X side."""
        m.box(-.07, .07, -.16, .16, 0, .03, "arch_yellow", bevel=.004, skip="z"); m.tube((0, -.12, .06), (0, .12, .06), .022, "metal_dark", 8, caps="01"); m.bar((0, .06, .06), (.10, .06, .52), .035, .035, "arch_yellow", ends=True); m.bar((0, -.06, .06), (.10, -.06, .52), .035, .035, "arch_yellow", ends=True); m.tube((.10, -.12, .52), (.10, .12, .52), .022, "metal_dark", 8, caps="01"); m.bar((.10, 0, .52), (.62, 0, .40), .035, .035, "arch_yellow", ends=True)
        m.tube((.62, .06, .42), (.66, .04, .26), .085, "arch_yellow", 14, .055, caps="0"); m.tube((.66, .04, .26), (.661, .0397, .257), .078, "arch_lens", 14, caps="1"); m.pipe([(.60, 0, .41), (.30, -.10, .48), (.06, -.10, .50), (0, -.30, .05), (0, -.9, .02)], .008, "rubber", 5)
    A.mesh("arch_dock_arm", arm, (16, 1e9), lm=0)
    for x in TRAILERS: A.put("arch_dock_arm", x - 1.86, 2.42, -46.0, group=DOCK)
    for k, x in enumerate(TRAILERS): A.mesh(f"arch_dock_door_{k + 1}", lambda m, k=k: overhead(m, k + 1), lm=7); A.put(f"arch_dock_door_{k + 1}", x, 0, -46.0)
    def rollup(m, w, h, drop):
        """Coiled steel curtain with guides, coil box and motor. Origin: floor at the middle of the opening on the inside face, +Z into the room."""
        for s_ in (-1, 1): x = s_ * (w / 2 + .04); m.box(x - .06, x + .06, 0, h + .1, 0, .09, "metal_galv", skip="yz"); m.box(x - .061, x + .061, .3, 1.3, .001, .092, "arch_yellow", skip="yYz")
        m.tube((-w / 2 - .1, h + .42, .3), (w / 2 + .1, h + .42, .3), .27, "arch_curtain", 12); [m.box(s_ * (w / 2 + .12) - .02, s_ * (w / 2 + .12) + .02, h + .1, h + .74, 0, .6, "metal_dark") for s_ in (-1, 1)]; m.box(w / 2 + .15, w / 2 + .5, h + .28, h + .52, .16, .42, "metal_dark", bevel=.01)
        n = int(drop / .1)
        for k in range(n): y = h - k * .1; m.box(-w / 2, w / 2, y - .096, y, .034, .052, "arch_curtain"); m.box(-w / 2, w / 2, y - .06, y - .035, .052, .062, "arch_curtain", skip="z")
        for a in (1, -1): m.quad((-a * w / 2, h - drop, .043), (a * w / 2, h - drop, .043), (a * w / 2, h, .043), (-a * w / 2, h, .043), "metal_dark")                                                               # the slats hook into each other: no light between them
        m.box(-w / 2, w / 2, h - drop - .07, h - drop, .02, .068, "arch_yellow"); m.box(-w / 2, w / 2, h - drop - .10, h - drop - .07, .034, .054, "rubber")
    for k, (x, w, free) in enumerate(ROLL_DOORS): A.mesh(f"arch_rollup_{k}", lambda m, w=w, d=BAY_H - free: rollup(m, w, BAY_H, max(d, .1)), lm=7); A.put(f"arch_rollup_{k}", x, 0, 12.0, yaw=180)
    A.mesh("arch_low_door", lambda m: lotsign(m, "low_door", 0, 0, .003, w=.62), lm=0); A.put("arch_low_door", -53.4, 1.5, 11.968, yaw=0, roll=-4, group=LOT, flags=EXTERIOR); A.put("arch_low_door", -54.6, 1.44, 11.936, yaw=180, roll=3)          # taped to the curtain, whose faces are at z 11.966 and 11.938
    A.mesh("arch_rollup_in", lambda m: rollup(m, 4.6, 3.2, .3), lm=7); A.put("arch_rollup_in", -48.3, 0, -3, yaw=-90)
    A.mesh("arch_rollup_in2", lambda m: rollup(m, 3.0, 2.7, .3), lm=7); A.put("arch_rollup_in2", -48.3, 0, 8, yaw=-90)
    def clearance(m): m.box(-1.5, 1.5, -.26, .26, 0, .02, "metal_dark", skip="z"); m.sign("max_height", 0, 0, .022, h=.5)
    A.mesh("arch_clearance", clearance, lm=12); [A.put("arch_clearance", x, 3.92, 12.31, flags=EXTERIOR | LIGHTMAPPED) for x, w, h in ROLL_DOORS]

# ---------------------------------------------------------------- signs of the building
def signs(A):
    def big(m):                                             # evergreen board with solid letters, 10.6 x 2.9 m
        W, H = 5.3, 1.45; m.box(-W, W, -H, H, .02, .14, "arch_green", bevel=.01, skip="z")
        for a, b, c, d in ((-W, W, H - .05, H), (-W, W, -H, -H + .05), (-W, -W + .05, -H, H), (W - .05, W, -H, H)): m.box(a, b, c, d, .14, .175, "arch_orange", bevel=.006, skip="z")
        for x in (-3.54, -1.77, 0, 1.77, 3.54): m.quad((x - .006, -H, .1415), (x + .006, -H, .1415), (x + .006, H, .1415), (x - .006, H, .1415), "arch_green_dark")
        for x in np.linspace(-4.4, 4.4, 5): m.pipe([(x, H - .02, .1), (x, H + .34, .1), (x, H + .46, .25), (x, H + .46, .72)], .018, "metal_dark", 6); m.tube((x, H + .47, .70), (x, H + .30, .82), .05, "metal_dark", 10, .11); m.tube((x, H + .37, .7706), (x, H + .31, .8129), .08, "arch_trim", 10, .104, caps="1")       # goose-neck lamps
    A.mesh("arch_bigsign", big, lm=16); A.mesh("arch_bigsign_letters", lambda m: full_logo(m, 0, -.36, .10, .99, small="arch_letter_white", depth=.09), lm=0)
    k = A.put("arch_bigsign", -48.0, 5.92, -9.7, yaw=90, group=ELECTRONICS); A.put("arch_bigsign_letters", -47.98, 5.92, -9.7, yaw=90, group=ELECTRONICS, tint=(1, 1, 1, .10))
    def band(m, n): m.box(-3.24, 3.24, -.43, .43, .015, .09, "metal_dark", bevel=.008, skip="z"); m.sign(n, 0, 0, .093, h=.8, mat="sign_lit")
    B = [("electronics", "n", -36.0, 5.3, ELECTRONICS), ("home", "n", -4.0, 5.3, HOME), ("garden", "n", 26.0, 5.3, GARDEN), ("hunting", "n", 36.0, 5.3, GARDEN), ("garden", "e", -20.5, 5.3, GARDEN), ("apparel", "e", -.6, 5.3, APPAREL), ("pharmacy", "e", 16.6, 5.3, PHARMACY), ("grocery", "s", -33.0, 5.3, GROCERY), ("grocery", "w", 20.6, 5.3, GROCERY), ("toys", "w", 3.4, 5.3, TOYS), ("auto", "w", 11.6, 5.3, AUTO)]
    for n, wl, t, y, g in B:
        A.mesh("arch_band_" + n, lambda m, n=n: band(m, "band_" + n), lm=0); x, z = dict(n=(t, -32.0), s=(t, 32.0), e=(48.0, t), w=(-48.0, t))[wl]; A.put("arch_band_" + n, x, y, z, yaw=FACE[wl], group=g, tint=(1, 1, 1, .55))
    def board(m, n): m.box(-3.26, 3.26, -.44, .44, 0, .05, "metal_dark", bevel=.006, skip="z"); m.sign(n, 0, 0, .053, h=.8, mat="sign")
    A.mesh("arch_board_tagline", lambda m: board(m, "band_tagline"), lm=14); A.mesh("arch_board_checkout", lambda m: board(m, "band_checkout"), lm=14); A.mesh("arch_board_service", lambda m: board(m, "band_service"), lm=14)
    A.put("arch_board_tagline", -48.0, 3.1, -9.7, yaw=90); A.put("arch_board_tagline", 48.0, 3.1, -5.4, yaw=-90); A.put("arch_board_checkout", -4.95, 3.64, 27.488, yaw=180, scale=.80)          # on the front of the security office, below its windows
    A.put("arch_board_tagline", 4.95, 3.64, 27.488, yaw=180, scale=.80); A.put("arch_board_tagline", 19.0, 3.1, 31.98, yaw=180)
    A.put("arch_board_service", 20.42, 5.95, -31.98, scale=.68)          # over the door to the gallery of the dock

# ---------------------------------------------------------------- display walls
def partitions(A):
    def part(m, mirror):
        w, h, t = 1.5, 2.4, .05; m.box(-w, w, .1, h, -t, t, "arch_drywall", bevel=.004, skip="y"); m.box(-w - .012, w + .012, 0, .1, -t - .012, t + .012, "arch_trim", bevel=.004, skip="y"); m.box(-w - .012, w + .012, h - .02, h + .03, -t - .012, t + .012, "arch_alu", bevel=.004)
        for sx in (-1, 1): m.box(sx * w - .02, sx * w + .02, 0, h + .03, -t - .015, t + .015, "arch_alu", bevel=.004, skip="y"); m.box(sx * 1.1 - .03, sx * 1.1 + .03, 0, .025, -.3, .3, "arch_alu", bevel=.004, skip="y")
        m.box(-w, w, 1.95, 2.07, -t - .004, -t, "arch_green", skip="Z")
        with m.at(0, 0, -t - .002, 180):
            if mirror:
                for x in (-.72, .72): m.box(x - .52, x + .52, .22, 1.84, 0, .018, "arch_trim", bevel=.004, skip="z"); m.quad((x - .48, .26, .0195), (x + .48, .26, .0195), (x + .48, 1.80, .0195), (x - .48, 1.80, .0195), "arch_mirror")
            else: m.sign("poster_70off", -.78, 1.12, .006, h=1.35, depth=.005); m.sign("poster_layaway", .78, 1.12, .006, h=1.35, depth=.005)
        m.sign("poster_hiring", .3, 1.25, t + .006, h=.95, depth=.005)
    A.mesh("arch_partition", lambda m: part(m, False), lm=10, dirt=.15); A.mesh("arch_partition_mirror", lambda m: part(m, True), lm=10, dirt=.15)

# ---------------------------------------------------------------- pipes, ducts, trays
def services(A):
    def sprinkler(m):                                       # 12 m branch line with four heads, along X, top of the pipe near y = 0
        m.tube((-6, 0, 0), (6, 0, 0), .024, "arch_red", 6)
        for x in (-4.5, -1.5, 1.5, 4.5):
            m.tube((x, 0, 0), (x, -.10, 0), .014, "arch_red", 4)
            with m.lod(0): m.tube((x, -.10, 0), (x, -.165, 0), .009, "metal_brushed", 3); m.tube((x, .02, 0), (x, .62, 0), .005, "metal_galv", 3, smooth=False); m.box(x - .022, x + .022, -.172, -.165, -.022, .022, "metal_brushed")
    A.mesh("arch_sprinkler", sprinkler, (22, 1e9), lm=0)
    for z in np.arange(-30, 31, 4.0):
        for x in range(-42, 48, 12):
            if any(abs(x - sx) < 6 + a / 2 and abs(z - sz) < b / 2 for sx, sz, a, b, _ in SKYLIGHTS): continue
            A.put("arch_sprinkler", x, 7.62, z, group=SKY)
    A.mesh("arch_main", lambda m: (m.tube((0, 0, -4), (0, 0, 4), .06, "arch_red", 8), [m.box(-.07, .07, -.07, .07, z - .05, z + .05, "arch_red", bevel=.01) for z in (-3.9, 0)]), lm=0)
    for x in (-37, 11):
        for k in range(8): A.put("arch_main", x, 7.58, -28 + 8 * k)
    def riser(m): m.pipe([(0, 0, .16), (0, 7.58, .16), (0, 7.58, 1.2)], .075, "arch_red", 10); [m.box(-.1, .1, y, y + .08, 0, .25, "metal_dark", bevel=.01) for y in (1.6, 4.0, 6.6)]; m.tube((-.02, 1.1, .16), (.3, 1.1, .16), .045, "arch_red", 8, caps="1"); m.tube((.1, 1.1, .23), (.1, 1.1, .36), .11, "arch_red", 12, caps="01"); m.box(-.11, .11, .55, .85, .05, .27, "arch_red", bevel=.02)
    A.mesh("arch_riser", riser, lm=8); A.put("arch_riser", -37, 0, -32.0); A.put("arch_riser", 11, 0, -32.0)
    def duct(m):                                            # 6 m spiral duct, 0.8 m, along X, with a side grille and strap hangers
        r = .40; m.tube((-3, 0, 0), (3, 0, 0), r, "metal_galv", 18); [m.tube((x - .02, 0, 0), (x + .02, 0, 0), r + .014, "metal_galv", 18) for x in (-2.98, -1.5, 0, 1.5)]
        with m.lod(0):
            for sz in (-1, 1):
                with m.at(.75, 0, sz * (r * .93), 0 if sz > 0 else 180, pitch=-18): m.box(-.35, .35, -.12, .12, -.05, .03, "metal_white", bevel=.006, skip="z"); [m.box(-.32, .32, y - .006, y + .006, .03, .05, "metal_dark", skip="z") for y in (-.07, -.035, 0, .035, .07)]
        for x in (-2.2, 2.2): m.box(x - .015, x + .015, 0, 1.3, -r - .012, -r - .008, "metal_galv", skip="yY"); m.box(x - .015, x + .015, 0, 1.3, r + .008, r + .012, "metal_galv", skip="yY")
    A.mesh("arch_duct", duct, (24, 1e9), lm=0)
    A.mesh("arch_duct_cap", lambda m: (m.tube((-.02, 0, 0), (.02, 0, 0), .418, "metal_galv", 18, caps="1"), m.tube((.02, 0, 0), (.045, 0, 0), .30, "metal_galv", 18, .27, caps="1")), lm=0)
    for z in (-12.6, 19.6):
        run = [x for x in (-45 + 6 * k for k in range(16)) if not any(abs(x - sx) < 3 + a / 2 and abs(z - sz) < b / 2 + .4 for sx, sz, a, b, _ in SKYLIGHTS)]
        for x in run:
            A.put("arch_duct", x, 7.02, z, group=SKY)
            for s_ in (-1, 1): x + 6 * s_ in run or abs(x + 3 * s_) > 47.9 or A.put("arch_duct_cap", x + 3 * s_, 7.02, z, yaw=0 if s_ > 0 else 180, group=SKY)          # a closed end where the run stops at a skylight
    def tray(m):                                            # 6 m cable ladder with a loose bundle
        for sz in (-1, 1): m.box(-3, 3, 0, .09, sz * .2 - .012, sz * .2 + .012, "metal_galv", skip="xX")
        with m.lod(0): [m.box(x - .012, x + .012, .01, .03, -.19, .19, "metal_galv", skip="zZ") for x in np.arange(-2.85, 3, .3)]; [m.tube((-3, .05 + .008 * k, -.12 + .07 * k), (3, .05 + .008 * k, -.11 + .068 * k), .02 + .005 * (k % 2), ("rubber", "plastic_black")[k % 2], 5) for k in range(4)]
        with m.lod(1): m.box(-3, 3, .02, .07, -.16, .14, "rubber", skip="xX")
        for x in (-1.8, 1.8): [m.tube((x, 0, s_ * .23), (x, 1.5, s_ * .23), .005, "metal_galv", 4) for s_ in (-1, 1)]; m.box(x - .02, x + .02, -.03, 0, -.26, .26, "metal_galv")
    A.mesh("arch_tray", tray, (16, 1e9), lm=0)
    for z in (-25.2, 6.9): [A.put("arch_tray", -45 + 6 * k, 6.95, z) for k in range(16)]
    for x in (-19.4, 30.8): [A.put("arch_tray", x, 7.06, -28.6 + 6 * k, yaw=90) for k in range(10)]
    def drain(m): m.pipe([(0, .02, 0), (0, 7.4, 0), (.0, 7.75, .35), (0, 7.75, 1.4)], .062, "arch_trim", 9); [m.tube((0, y, 0), (0, y + .09, 0), .074, "arch_trim", 9) for y in (.02, 2.6, 5.2)]; m.box(-.08, .08, 1.7, 1.75, -.08, .02, "metal_galv"); m.box(-.08, .08, 4.4, 4.45, -.08, .02, "metal_galv")
    A.mesh("arch_drain", drain, lm=6)
    for x, z, q in ((-42, 8, 1), (-18, -8, -1), (-6, -24, 1), (18, -8, -1), (30, 8, 1), (42, -8, 1), (6, 24, 1), (-18, 24, 1)): A.put("arch_drain", x + .02 * q, 0, z + .3 * q, yaw=90 - 90 * q)          # on the side without a lamp or an extinguisher
    # dock and auto: conduit runs, unit heaters
    def heater(m): m.box(-.42, .42, -.35, .35, -.3, .3, "metal_white", bevel=.02); [m.box(-.38, .38, y - .01, y + .01, .3, .34, "metal_galv", skip="z") for y in np.linspace(-.28, .28, 8)]; m.box(-.38, .38, -.32, .32, .295, .302, "arch_steel_dark", skip="z"); m.tube((-.3, .35, 0), (-.3, 1.05, 0), .01, "metal_galv", 4); m.tube((.3, .35, 0), (.3, 1.05, 0), .01, "metal_galv", 4); m.pipe([(.42, .1, -.1), (.62, .1, -.1), (.62, 1.0, -.1)], .05, "metal_galv", 8)
    A.mesh("arch_heater", heater, lm=10)
    for x, z, a in ((-18.6, -44.6, 45), (20.9, -38.0, -90), (-62.4, -8.6, 45)): A.put("arch_heater", x, 4.1, z, yaw=a)
    def conduit(m): m.box(-.12, .12, 1.15, 1.55, 0, .1, "metal_galv", bevel=.008, skip="z"); m.tube((-.05, 1.55, .04), (-.05, 5.0, .04), .013, "metal_galv", 6); m.tube((.05, 1.55, .04), (.05, 5.0, .04), .013, "metal_galv", 6); m.box(-.05, .05, .35, .5, 0, .05, "metal_galv", bevel=.006, skip="z"); m.tube((0, .5, .03), (0, 1.15, .03), .011, "metal_galv", 6); [m.box(-.09, .09, y, y + .025, 0, .06, "metal_galv", skip="z") for y in (2.2, 3.4)]
    A.mesh("arch_conduit", conduit, lm=10)
    for x, z, a in ((-10.8, -46, 0), (3.4, -46, 0), (12.6, -46, 0), (22, -38.4, -90), (-20, -37.0, 90), (-64, -7.4, 90), (-64, 1.0, 90), (-64, 8.6, 90), (-51.4, -10, 0), (-40, -32, 0), (-14.4, -32, 0), (15.6, -32, 0), (48, -11.6, -90), (48, 13.4, -90), (-48, -18.6, 90), (-48, 13.2, 90), (-15.6, 32, 180), (22.8, 32, 180)): A.put("arch_conduit", x, 0, z, yaw=a)
    # notice boards, clocks and wall signs for the staff areas
    def notice(m): m.box(-.95, .95, 0, 1.0, 0, .035, "arch_alu", bevel=.006, skip="z"); m.box(-.9, .9, .05, .95, .035, .04, "cardboard", skip="z"); [m.sign(n, x, y, .042 + .001 * k, h=h) for k, (n, x, y, h) in enumerate((("poster_hiring", -.62, .52, .7), ("shopping_list", -.14, .66, .34), ("flyer_b", .18, .5, .42), ("name_tag", .55, .8, .12), ("no_refunds", .62, .42, .5), ("chalk_b", -.12, .25, .22)))]
    A.mesh("arch_notice", notice, lm=16)
    for x, z, a in ((-36.0, -35.9, 0), (-6.8, -32.3, 180), (-52.0, 22.0, 90), (36.4, 31.98, 180)): A.put("arch_notice", x, 1.15, z, yaw=a)
    A.mesh("arch_hose", lambda m: (m.box(-.38, .38, 0, .8, 0, .2, "arch_red", bevel=.012, skip="z"), m.box(-.31, .31, .07, .73, .2, .205, "glass_dirty", skip="z"), m.sign("fire_ext", 0, 1.0, .01, h=.26)), lm=12)
    for x, z, a in ((-20.4, 32, 180), (22.0, -32, 0), (48, 12.6, -90), (-48, 1.0, 90), (22, -37.4, -90)): A.put("arch_hose", x, .95, z, yaw=a)

def pharmacy(A):
    """Front of the pharmacy: sign band with a light strip over the two counters, hanging guards, and what was left on the counter tops (1.14 m). Local +Z looks at the customers; placed in the opening x 32.1..42.4 at z 21.8."""
    def front(m):
        m.box(-5.16, 5.16, 2.45, 3.05, -.05, .07, "arch_green", bevel=.006); m.box(-5.16, 5.16, 2.41, 2.45, -.05, .076, "arch_orange"); m.box(-5.19, 5.19, 3.05, 3.085, -.06, .085, "arch_alu", bevel=.004); m.box(-5.05, 5.05, 2.385, 2.41, -.03, .03, "arch_alu", skip="Yy"); m.quad((-5.04, 2.386, -.024), (5.04, 2.386, -.024), (5.04, 2.386, .024), (-5.04, 2.386, .024), "arch_lens")
        for x in (-3.0, 0, 3.0): m.box(x - .004, x + .004, 2.455, 3.045, .068, .0712, "arch_green_dark", skip="z")                    # joints between the panels
        m.sign("dept_dropoff", 3.05, 2.76, .076, h=.44, depth=.006); m.sign("dept_pickup", -3.05, 2.76, .076, h=.44, depth=.006); m.sign("band_pharmacy", 0, 2.76, .11, h=.40, mat="sign_lit", depth=.04)
    A.mesh("arch_rx_front", front, (40, 1e9), lm=8); A.put("arch_rx_front", 37.235, 0, 21.8, yaw=180, group=PHARMACY)
    def guard(m):                                           # acrylic pane on two steel cables, hangs from the light strip
        m.box(-.55, .55, -1.05, -.33, -.003, .003, "glass", skip="xXyY"); [m.tube((x, -.34, 0), (x, 0, 0), .0035, "metal_galv", 4, smooth=False) for x in (-.45, .45)]; [m.box(x - .025, x + .025, -.37, -.32, -.008, .008, "arch_alu") for x in (-.45, .45)]; [m.box(a, b, c, d, -.0045, .0045, "arch_alu", skip="zZ") for a, b, c, d in ((-.55, .55, -1.054, -1.05), (-.554, -.55, -1.054, -.33), (.55, .554, -1.054, -.33))]
    A.mesh("arch_rx_guard", guard, (14, 1e9), lm=0)
    A.put("arch_rx_guard", 40.75, 2.385, 21.62, yaw=180, roll=-31)          # only the one that came loose is left: the counter has glass of its own
    import atlas_uv as au
    def bottle(m, x, y, z, a, tip, full):
        with m.at(x, y + (.021 if tip else 0), z, a, pitch=90 if tip else 0):
            m.tube((0, 0, 0), (0, .058, 0), .021, "arch_orange", 8, caps="0"); m.tube((0, .058, 0), (0, .074, 0), .0225, "plastic_white", 8, caps="1") if full else m.tube((0, .057, 0), (0, .058, 0), .019, "plastic_black", 8, caps="1")
            p = [(math.sin(t) * .0215, math.cos(t) * .0215) for t in (-.9, -.45, 0, .45, .9)]; u0, v0, u1, v1 = au.sign("pills_label"); f = lambda k: u0 + (u1 - u0) * k / 4
            for k in range(4): m.quad((p[k][0], .012, p[k][1]), (p[k + 1][0], .012, p[k + 1][1]), (p[k + 1][0], .050, p[k + 1][1]), (p[k][0], .050, p[k][1]), "sign", [(f(k), v0), (f(k + 1), v0), (f(k + 1), v1), (f(k), v1)])
    def pills(m, seed, n, w, d):                            # bottles, some on their side, and loose tablets around an open one
        r = np.random.default_rng(seed); put = []
        for _ in range(n * 30):
            if len(put) == n: break
            x, z = r.uniform(-w, w), r.uniform(-d, d)
            if all(math.hypot(x - a, z - b) > .085 for a, b in put): put.append((x, z))
        for k, (x, z) in enumerate(put): bottle(m, x, 0, z, r.uniform(-50, 50) if k % 3 else r.uniform(0, 360), k % 3 == 0, k % 4 != 0)
        for _ in range(26): t, q = r.uniform(0, math.tau), .03 + .16 * r.random() ** .7; x, z = put[0][0] + q * math.cos(t), put[0][1] + q * math.sin(t); m.box(x - .005, x + .005, 0, .004, z - .0035, z + .0035, ("plastic_white", "arch_orange", "plastic_white")[_ % 3], skip="y")
    A.mesh("arch_pills_a", lambda m: pills(m, 5, 11, .34, .13), (7, 1e9), lm=0); A.mesh("arch_pills_b", lambda m: pills(m, 9, 12, .42, .36), (7, 1e9), lm=0)
    for x, z, a in ((34.0, 21.72, 176), (36.55, 21.9, 12), (39.2, 21.74, 185), (41.7, 21.88, -8)): A.put("arch_pills_a", x, 1.145, z, yaw=a)
    for x, z, a in ((37.2, 20.7, 30), (33.7, 23.3, 80), (40.6, 23.6, 200), (43.6, 26.2, 140), (31.2, 18.6, 10)): A.put("arch_pills_b", x, .003, z, yaw=a)
    def desk(m):                                            # leaflet stand, bell, note on a clip
        m.box(-.13, .13, 0, .012, -.07, .07, "plastic_black", bevel=.003); m.quad((-.105, .012, .05), (.105, .012, .05), (.105, .30, -.05), (-.105, .30, -.05), "plastic_black"); m.quad((.105, .012, .046), (-.105, .012, .046), (-.105, .30, -.054), (.105, .30, -.054), "plastic_black")
        with m.at(0, .165, .004, pitch=-19): m.sign("flyer_b", 0, 0, .003, h=.27)
        m.tube((.31, 0, .06), (.31, .012, .06), .042, "plastic_black", 14, caps="1")
        with m.at(.31, .012, .06): m.sphere(.034, "metal_brushed", 12); m.tube((0, .03, 0), (0, .042, 0), .005, "metal_dark", 6, caps="1")
    A.mesh("arch_rx_desk", desk, (12, 1e9), lm=0)
    for x, z, a in ((35.2, 21.66, 186), (40.3, 21.68, 174)): A.put("arch_rx_desk", x, 1.145, z, yaw=a)

def build(A): doors(A); dock_doors(A); signs(A); partitions(A); services(A); pharmacy(A)
