"""The outside of the building and the ground around it: entrance, canopy and sign, facade, parking lot, driveway, alley, yards, street and tree line. Same conventions as arch.py. The sky itself is drawn by the renderer; what stands outside is in arch_yard.py."""
import math
import numpy as np
from kit import *
from store import *
import logo
from arch import vnoise, lin, floor_paint, wet, sheet, wall_frame, PUDDLES
from arch_yard import lotsign
from outside import LOT_Y, CURB_Z, WEST, EAST, SOUTH, RAMPS, ISLANDS, ROWS, LAMPS, GAP, VERGES
WALK_Z = CURB_Z - .16                                       # where the walk ends and the curb stone begins
X_ = EXTERIOR

def letters(m, cs, x, y, z, cap, mat, side="arch_steel_dark", depth=.11, back=.05):
    """Solid sign letters standing off the wall; x is the left end, y the baseline."""
    lo, hi = logo.size(cs)
    with m.at(x, y, z + back): m.plate([(c - (lo[0], 0)) * cap for c in cs], depth, mat, side)
    return (hi[0] - lo[0]) * cap
def full_logo(m, cx, y, z, cap, white="arch_letter_white", orange="arch_letter_orange", small=None, depth=.14, side="arch_steel_dark"):
    """The Value Center sign centered on cx with its baseline at y. Returns its width."""
    L = logo.layout(); lo, hi = logo.size(sum(L.values(), [])); w = (hi[0] - lo[0]) * cap; x = cx - w / 2 - lo[0] * cap
    for n, cs in L.items():
        with m.at(x, y, z + .05): m.plate([c * cap for c in cs], depth if n != "superstore" else depth * .6, orange if n == "tag" else (small or white) if n == "superstore" else white, side)
    return w

# ---------------------------------------------------------------- entrance
def frame_line(m, z, xs, h, doors, dh=2.6, mid=None, t=.05, w=.07, mat="metal_dark"):
    """Glazing frame along X: posts, sill, transom. doors: (center, width) openings up to dh."""
    x0, x1 = xs[0], xs[-1]; D_ = [(c - q / 2, c + q / 2) for c, q in doors]
    for x in xs: m.box(x - w / 2, x + w / 2, 0, h, z - t, z + t, mat, bevel=.004, skip="yY")
    for y in ([dh + .06] if h > dh + .3 else []) + ([mid] if mid else []) + [h - .05]: m.box(x0, x1, y - .06, y + .06, z - t * .9, z + t * .9, mat, bevel=.004, skip="xX")
    at = x0
    for a, b in D_ + [(x1, x1)]:
        if a - at > .1: m.box(at, a, 0, .32, z - t * .8, z + t * .8, mat, bevel=.004, skip="xXy")
        at = b
def panes(m, z, cells, mat="glass", rng=None, broken=(), y_=None):
    for i, (x0, x1, y0, y1) in enumerate(cells):
        if i in broken:                                     # what is left in the frame after somebody went through
            r = np.random.default_rng(100 + i); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]) + r.uniform(-.15, .15, 2); per = [np.array(p) + (np.array(q) - p) * k / s for p, q, s in (((x0, y0), (x1, y0), 7), ((x1, y0), (x1, y1), 8), ((x1, y1), (x0, y1), 7), ((x0, y1), (x0, y0), 8)) for k in range(s)]; per = np.array(per); f = .16 + .30 * np.abs(np.convolve(np.tile(r.normal(0, 1, len(per)), 3), (.25, .5, .25), 'same')[len(per):2 * len(per)]); k_ = r.random(len(per)); f[k_ < .22] += r.uniform(.15, .45, int((k_ < .22).sum())); f[k_ > .8] *= .25; f = np.clip(f, .02, .85); inn = per + (c - per) * f[:, None]; n = len(per)
            P = np.array([[(*per[j], z), (*per[(j + 1) % n], z), (*inn[(j + 1) % n], z), (*inn[j], z)] for j in range(n)]); m.faces(P, mat, P[..., :2]); m.faces(P[:, ::-1] - (0, 0, .01), mat, P[:, ::-1, :2])
        else: m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat); m.quad((x1, y0, z - .01), (x0, y0, z - .01), (x0, y1, z - .01), (x1, y1, z - .01), mat)
def entrance(A):
    DO = [(-5.2, 3.2), (5.2, 3.2)]; XO = [-8.96, -6.8, -3.6, -1.2, 1.2, 3.6, 6.8, 8.96]
    def frames(m):
        frame_line(m, 32.05, XO, 5.2, DO, mid=3.95); [m.box(x - .035, x + .035, 2.7, 5.15, 32.0, 32.1, "metal_dark", skip="yY") for x in (-7.9, -5.2, -2.4, 0, 2.4, 5.2, 7.9)]
        frame_line(m, 27.70, [-8.96, -6.8, -3.6], 3.0, DO[:1]); frame_line(m, 27.70, [3.6, 6.8, 8.96], 3.0, DO[1:])
        for sx in (-1, 1):                                  # side walls of the vestibule and the door drives
            with m.at(sx * 9.03, 0, 29.8, 90): frame_line(m, 0, [-2.2, 0, 2.2], 3.0, [])
            for z in (32.05, 27.70):
                for s_ in (-1, 1): m.box(sx * 5.2 - 1.75, sx * 5.2 + 1.75, 2.62, 2.86, z + .05 if s_ > 0 else z - .17, z + .17 if s_ > 0 else z - .05, "arch_alu", bevel=.01); m.box(sx * 5.2 - .11, sx * 5.2 + .11, 2.56, 2.63, z + s_ * .19 - .04, z + s_ * .19 + .04, "plastic_black", bevel=.01)
        with m.flatten("Y"): [m.box(c - w / 2, c + w / 2, 0, .012, z - .12, z + .12, "arch_alu", skip="y") for c, w in DO for z in (32.12, 27.62)]                   # floor tracks
        # directory wall between the inner doors
        m.box(-3.56, 3.56, 0, 3.0, 27.52, 27.68, "arch_green", mats=dict(Z="arch_drywall"), skip="y"); m.box(-3.56, 3.56, 0, .14, 27.50, 27.70, "rubber", skip="y"); m.box(-3.56, 3.56, 2.18, 2.22, 27.505, 27.53, "arch_orange", skip="Z")
        with m.at(0, 0, 27.515, 180): m.sign("logo_sign", 0, 2.58, 0, h=.62, mat="sign_lit")
        with m.at(0, 0, 27.69): m.sign("logo_sign", 0, 2.45, .012, h=.72, mat="sign_lit"); m.sign("poster_doors5am", -2.55, 1.35, .012, h=1.35, depth=.01); m.sign("poster_blackfriday", 2.55, 1.35, .012, h=1.35, depth=.01); m.sign("store_hours", -1.45, 1.5, .012, h=.75, depth=.01); m.box(1.45 - .26, 1.45 + .26, 1.5 - .385, 1.5 + .385, -.008, .008, "metal_dark", bevel=.003, skip="z"); m.sign("no_refunds", 1.45, 1.5, .0095, h=.72)      # cream paint needs a dark board of its own: on this cream wall nobody could read it
    A.one("arch_entrance", frames, 0, 30, lm=14)
    lo_ = [(-8.92, -6.84, .33, 2.6), (-3.56, -1.24, .33, 2.6), (-1.16, 1.16, .33, 2.6), (1.24, 3.56, .33, 2.6), (6.84, 8.92, .33, 2.6)]; ups = [(a + .04, b - .04, y0, y1) for a, b in zip([-8.96, -7.9, -6.8, -5.2, -3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.6, 5.2, 6.8, 7.9], [-7.9, -6.8, -5.2, -3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.6, 5.2, 6.8, 7.9, 8.96]) for y0, y1 in ((2.73, 3.89), (4.01, 5.09))]
    A.one("arch_entrance_glass", lambda m: (panes(m, 32.05, lo_ + ups, broken=(1, 9, 16, 24)), panes(m, 27.70, [(-8.92, -6.84, .33, 2.88), (6.84, 8.92, .33, 2.88)], broken=(0,)), [side_panes(m, sx) for sx in (-1, 1)]), 0, 30, lm=0, flags=NO_SHADOW_BAKE)
    def boards(m):                                          # planks and a sheet of plywood over the broken panes: somebody tried to hold the door
        r = np.random.default_rng(4)
        for k, (y, a, l) in enumerate(((.55, 3, 2.7), (.98, -4, 2.6), (1.42, 2, 2.75), (1.9, -7, 2.6))):
            with m.at(-2.4 + r.uniform(-.06, .06), y, 31.93, roll=a): m.box(-l / 2, l / 2, -.1, .1, -.012, .012, "wood_pallet", bevel=.003)
        with m.at(7.9, 1.28, 31.94, roll=2.5): m.box(-1.0, 1.0, -.92, .92, -.009, .009, "arch_plywood")
        with m.at(7.9, 1.28, 31.925, 180, roll=-2.5): m.sign("no_refunds", .1, .12, .006, h=.9, mat="sign_mask")
    A.one("arch_boards", boards, 0, 31.9, lm=14)
    def leaf(m):                                            # one sliding leaf; the game moves it. Front is -Z
        w, h = 1.6, 2.6
        for x0, x1, y0, y1 in ((-w / 2, -w / 2 + .07, 0, h), (w / 2 - .07, w / 2, 0, h), (-w / 2 + .07, w / 2 - .07, 0, .26), (-w / 2 + .07, w / 2 - .07, h - .10, h), (-w / 2 + .07, w / 2 - .07, 1.02, 1.09)): m.box(x0, x1, y0, y1, -.022, .022, "arch_alu", bevel=.004)
        for y0, y1 in ((.26, 1.02), (1.09, h - .10)): m.quad((w / 2 - .07, y0, -.006), (-w / 2 + .07, y0, -.006), (-w / 2 + .07, y1, -.006), (w / 2 - .07, y1, -.006), "glass"); m.quad((-w / 2 + .07, y0, .006), (w / 2 - .07, y0, .006), (w / 2 - .07, y1, .006), (-w / 2 + .07, y1, .006), "glass")
        with m.at(0, 0, 0, 180): m.sign("door_auto", 0, 1.45, .012, h=.17, mat="sign_mask")
    A.mesh("arch_door_leaf", leaf, lm=0)
def side_panes(m, sx):
    with m.at(sx * 9.03, 0, 29.8, 90): panes(m, 0, [(-2.16, -.04, .33, 2.88), (.04, 2.16, .33, 2.88)])

def portal(A):
    """Tall evergreen block with the sign, canopy with a lit soffit, two posts."""
    W, Z0, Z1, Y0, Y1 = 14.9, 32.3, 33.5, 5.3, 11.7
    def body(m):
        for sx in (-1, 1):
            a, b = sorted((sx * 13.6, sx * W)); m.box(a, b, 1.0, Y0, Z0, Z1, "arch_facade", skip="yYz"); m.box(a - .04, b + .04, 0, 1.0, Z0, Z1 + .04, "arch_cmu_dark", skip="yz"); m.box(a - .06, b + .06, .97, 1.06, Z0, Z1 + .06, "arch_curb", skip="z")
        m.box(-W, W, Y0, Y1, Z0, Z1, "arch_facade", skip="zy"); m.box(-W - .07, W + .07, Y1, Y1 + .14, Z0 - .1, Z1 + .08, "arch_alu", skip=""); m.box(-13.6, 13.6, Y0 - .02, Y0, Z0, Z1, "arch_facade", skip="YxXzZ")
        gx, y0, y1 = W - .62, 6.05, Y1 - .55; m.box(-gx, gx, y0, y1, Z1, Z1 + .05, "arch_facade_green", skip="z")
        for x in np.arange(-gx + 2.38, gx - .5, 2.38): m.quad((x - .008, y0, Z1 + .052), (x + .008, y0, Z1 + .052), (x + .008, y1, Z1 + .052), (x - .008, y1, Z1 + .052), "arch_green_dark")
        for y in (y0 + 1.7, y0 + 3.4): m.quad((-gx, y - .008, Z1 + .052), (gx, y - .008, Z1 + .052), (gx, y + .008, Z1 + .052), (-gx, y + .008, Z1 + .052), "arch_green_dark")
        for a, b, c, d in ((-gx - .06, gx + .06, y0 - .06, y0), (-gx - .06, gx + .06, y1, y1 + .06), (-gx - .06, -gx, y0, y1), (gx, gx + .06, y0, y1)): m.box(a, b, c, d, Z1, Z1 + .09, "arch_orange", skip="z")
        # canopy
        c0, c1, zc = Y0, Y0 + .66, 37.5; m.box(-W, W, c1 - .03, c1, Z1, zc, "arch_steel_dark", skip="yz"); m.box(-W, W, c0, c0 + .02, Z1, zc - .1, "arch_ceiling", skip="YxXzZ")
        m.box(-W, W, c0 - .04, c1 + .06, zc - .1, zc, "arch_facade_green", skip=""); m.box(-W - .01, W + .01, c0 + .10, c0 + .17, zc, zc + .015, "arch_orange", skip="z")
        for sx in (-1, 1): a, b = sorted((sx * W, sx * (W - .1))); m.box(a, b, c0 - .04, c1 + .06, Z1, zc - .1, "arch_facade_green", skip="zZ")
        for k in range(1, 12): x = -W + k * 2 * W / 12; m.box(x - .012, x + .012, c0 - .006, c0, Z1, zc - .1, "arch_alu", skip="YzZ")
        for x in (-12.9, 12.9): m.box(x - .16, x + .16, 1.05, c0, 36.74, 37.06, "arch_trim", bevel=.012, skip="yY"); m.box(x - .24, x + .24, 0, 1.05, 36.66, 37.14, "arch_cmu_dark", bevel=.015, skip="y"); m.box(x - .165, x + .165, 1.05, 1.25, 36.735, 37.065, "arch_orange", bevel=.012, skip="yY")
        with m.flatten("z"): m.box(-W, W, 5.86, 6.02, Z1, Z1 + .12, "arch_alu", skip="z")                          # gutter
    A.one("arch_portal", body, 0, 34.5, group=LOT, flags=X_, lm=6)
    A.mesh("arch_soffit_lamp", lambda m: (m.box(-.36, .36, -.05, .01, -.36, .36, "arch_trim", bevel=.008, skip="Y"), m.quad((-.3, -.052, -.3), (.3, -.052, -.3), (.3, -.052, .3), (-.3, -.052, .3), "arch_lens")), lm=0)
    A.one("arch_sign_front", lambda m: full_logo(m, .1, 8.3, 33.55, 1.86, depth=.2), 0, 33.6, group=WARM, flags=X_ | NO_SHADOW_BAKE, lm=0)
    A.one("arch_words_front", lambda m: [letters(m, logo.load(n), x - k * (lambda q: q[1][0] - q[0][0])(logo.size(logo.load(n))) / 2, y, z, k, "arch_letter_white") for n, x, y, z, k in (("grocery", -31.5, 7.62, 32.35, .95), ("pharmacy", 31.5, 7.62, 32.35, .95))], 0, 32.4, group=WARM, flags=X_ | NO_SHADOW_BAKE, lm=0)
    def case(m):                                            # poster case with a lamp strip on top. Back at z = 0
        m.box(-.78, .78, 0, 2.2, 0, .1, "arch_steel_dark", bevel=.008, skip="z"); m.box(-.8, .8, 2.2, 2.32, 0, .17, "arch_alu", bevel=.008, skip="z"); m.quad((-.7, 2.198, .11), (.7, 2.198, .11), (.7, 2.198, .15), (-.7, 2.198, .15), "arch_lens")
    A.mesh("arch_poster_case", case, lm=10)
    for n in ("poster_blackfriday", "poster_doors5am", "poster_70off", "poster_hiring", "poster_layaway"): A.mesh("arch_case_" + n[7:], lambda m, n=n: m.sign(n, 0, 1.12, .104, h=2.0, w=1.42), lm=20)
    for x, n in ((-17.8, "blackfriday"), (-20.8, "70off"), (-39.2, "doors5am"), (17.8, "doors5am"), (20.8, "layaway"), (41.6, "hiring"), (44.4, "70off")): A.put("arch_poster_case", x, .75, 32.31, group=WARM, flags=X_ | LIGHTMAPPED); A.put("arch_case_" + n, x, .75, 32.31, group=WARM, flags=X_ | LIGHTMAPPED)
    # wall lamps, bollards, downpipes, vents
    A.mesh("arch_wall_lamp", lambda m: (m.box(-.16, .16, -.12, .14, 0, .1, "metal_dark", bevel=.01, skip="z"), m.box(-.2, .2, .02, .12, .1, .26, "metal_dark", bevel=.015), m.quad((-.17, .018, .24), (-.17, .018, .11), (.17, .018, .11), (.17, .018, .24), "arch_lens")), lm=0)
    for x in (-46, -34.6, -24, 24, 34.6, 46): A.put("arch_wall_lamp", x, 4.6, 32.3, group=LOT, flags=X_ | NO_SHADOW_BAKE)
    for x in (-63.9, -59.9, -55.9, -52.75): A.put("arch_wall_lamp", x, 4.25, 12.3, group=LOT, flags=X_ | NO_SHADOW_BAKE)
    A.mesh("arch_bollard", lambda m: (m.tube((0, 0, 0), (0, .98, 0), .085, "arch_yellow", 12), m.lathe([(.085, .98), (.06, 1.04), (.001, 1.06)], "arch_yellow", 12), m.tube((0, .62, 0), (0, .7, 0), .088, "arch_trim", 12), m.lathe([(.16, 0), (.16, .015), (.085, .02)], "metal_galv", 10)), lm=8)
    for x, z in [(sx * k, 41.3) for sx in (-1, 1) for k in (15.2, 17.4, 19.6)] + [(x, 12.75) for x in (-63.95, -59.9, -55.9)]: A.put("arch_bollard", x, 0, z, flags=X_ | LIGHTMAPPED)
    A.mesh("arch_downpipe", lambda m: (m.box(-.06, .06, .1, 9.2, 0, .1, "arch_steel_dark", skip="zyY"), m.bar((0, .16, .05), (0, .03, .28), .12, .1, "arch_steel_dark"), [m.box(-.09, .09, y, y + .05, 0, .108, "arch_steel_dark", skip="z") for y in (1.4, 3.6, 5.8, 8.0)]), lm=5)
    for x in (-47.4, -27.2, 27.2, 47.4): A.put("arch_downpipe", x, 0, 32.3, flags=X_ | LIGHTMAPPED)

# ---------------------------------------------------------------- ground
def island_outline(x0, x1, z0, z1, r=1.1, n=7):
    q = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)): q += [(cx + r * math.cos((a + 90 * k / n) * D), cz + r * math.sin((a + 90 * k / n) * D)) for k in range(n + 1)]
    return np.array(q)
def island(m, L):
    """Raised planting bed, 2.4 m wide and L long, centered. Stands on the asphalt at y = 0."""
    o, i = island_outline(-1.2, 1.2, -L / 2, L / 2), island_outline(-1.05, 1.05, -L / 2 + .15, L / 2 - .15, .95); n = len(o); j = np.roll(np.arange(n), -1); v = lambda p, y: np.stack([p[:, 0], np.full(n, y), p[:, 1]], 1)
    ch = [((id(o), "s", k // 8), ("Z", "x", "z", "X")[k // 8]) for k in range(n)]; a, b, c, d = v(o, 0), v(o, .15), v(i, .15), v(i, .11); s = lambda p, q: np.stack([p, q, q[j], p[j]], 1)
    C = (1.0, .45, .4); m.faces(s(a, b), "arch_curb", None, None, C, ch); m.faces(s(b, c), "arch_curb", None, None, C); m.faces(s(c, d), "arch_curb", None, None, C)
    ring = np.stack([np.broadcast_to([0, .16, 0], (n, 3)), d[j], d], 1); m.faces(ring, "arch_ground", None, None, (1.0, .3, .5), [((id(o), "g"), "Y")] * n)
def tree(m, seed, h=6.2):
    """Bare winter tree. Twigs exist only in the near version."""
    r = np.random.default_rng(seed)
    def grow(p, d, L, rad, lv):
        n = 3 if lv < 2 else 2 if lv < 4 else 1; pts = [p]
        for k in range(n): d = unit(d + r.normal(0, .10 + .05 * lv, 3) + (0, .05, 0)); pts.append(pts[-1] + d * L / n)
        only = {0: None, 1: None, 2: (0, 1)}.get(lv, (0,))
        for k in range(n):
            ra, rb = rad * (1 - .45 * k / n), rad * (1 - .45 * (k + 1) / n); f = lambda: m.tube(pts[k], pts[k + 1], ra, "arch_bark", (7, 5, 4, 3, 3)[lv], rb)
            if only is None: f()
            else:
                with m.lod(*only): f()
        if lv == 4: return
        for k in range((4, 3, 3, 2)[lv]):
            t = r.uniform(.45, 1.0) if lv else r.uniform(.42, 1.0); i = min(n - 1, int(t * n)); q = pts[i] + (pts[i + 1] - pts[i]) * (t * n - i); a = r.uniform(0, math.tau); side = np.array([math.cos(a), r.uniform(.25, .75), math.sin(a)]); grow(q, unit(d * .55 + side), L * r.uniform(.5, .72), rad * (1 - .45 * t) * .56, lv + 1)
        grow(pts[-1], d, L * .6, rad * .5, lv + 1)
    grow(np.array([0, -.05, 0.]), np.array([0, 1.0, 0]), h * .42, .085, 0)
def lot(A):
    W0, W1 = -66.0, 60.3; (T1, T2, _), (T3, T4, _) = VERGES                                                       # verge, street, verge, second lot
    def paint(X, Z): return 1.0, np.clip(.15 + .5 * (vnoise(X, Z, .16, 21) - .3) + .25 * (vnoise(X, Z, .7, 22) - .5), 0, 1), np.clip(.50 + .75 * (vnoise(X, Z, .13, 23) - .45) + .35 * (vnoise(X, Z, .5, 24) - .5), .12, 1)
    def yard(base): return lambda X, Z: (1.0, np.clip(.25 + .5 * (vnoise(X, Z, .3, 33) - .3) + .2 * (vnoise(X, Z, 1.3, 34) - .5), 0, 1), wet(X, Z, base))
    for k, (a, b) in enumerate(((W0, -24.0), (-24.0, 18.0), (18.0, W1))):
        for j, (c, d) in enumerate(((CURB_Z, SOUTH + .95), (T2, T3), (T4, 105.0))): A.one(f"arch_lot_{k}{j}", lambda m, r=(a, b, c, d): m.grid(lin(r[0], r[1], 1.75), lin(r[2], r[3], 1.75), LOT_Y, "arch_asphalt", paint), (a + b) / 2, (c + d) / 2, flags=X_, lm=3 if j < 2 else 2)
    A.one("arch_lot_gap", lambda m: m.grid(lin(GAP[0] - .6, GAP[1] + .6, 1.75), lin(T1, T2, 1.3), LOT_Y, "arch_asphalt", paint), -2, 75, flags=X_, lm=3); A.one("arch_lot_gap2", lambda m: m.grid(lin(GAP[0] - 3, GAP[1] + 3, 1.75), lin(T3, T4, .9), LOT_Y, "arch_asphalt", paint), -2, 89, flags=X_, lm=3)
    A.one("arch_lot_side", lambda m: (m.grid(lin(-112, W0, 6), lin(12.3, 128, 6), LOT_Y - .01, "arch_asphalt", paint), m.grid(lin(W1, 112, 6), lin(32.3, 128, 6), LOT_Y - .01, "arch_asphalt", paint), m.grid(lin(W0, W1, 6), lin(105, 128, 5), LOT_Y - .01, "arch_asphalt", paint)), 0, 60, flags=X_, lm=1)
    def far(m):                                             # nobody walks here, but from the top of a container or a van one looks over the walls: there has to be ground everywhere
        for x0, x1, z0, z1, y in ((66.6, 112, -96, 32.3, -.05), (-112, -64.3, -96, 12.3, -.05), (60.3, 66.6, -11.9, 32.3, .02), (38.1, 66.6, -54.2, -32.2, .02), (48.2, 66.6, -32.2, -30.05, .02), (57.38, 66.6, -30.05, -26.05, .02),
                                  (-64.3, -57.0, -44.2, -10.3, .02), (-57.0, -56.1, -43.1, -32.4, .02), (-57.0, -48.3, -32.4, -10.3, .02), (-28.9, -20.3, -43.1, -36.1, .02), (-57.0, -20.3, -44.2, -43.1, .02)):
            m.grid(lin(x0, x1, 7), lin(z0, z1, 7), y, "arch_ground", lambda X, Z: (1, .3, .4))                     # next to walls it lies above their lower edge, otherwise a line of light shows under them
        dip = lambda X, Z: -.5 - .7 * np.clip((X + 25.5) / 4, 0, 1) * np.clip((18.4 - X) / 4, 0, 1) * np.clip((Z + 76) / 8, 0, 1)               # truck court: the trailers stand 1.2 m lower than the dock
        m.grid([*lin(-64.3, -25.5, 8), -21.5, *lin(-14, 6, 7), 14.4, 18.4, *lin(26, 66.6, 8)], [*lin(-96, -76, 8), -68, -61, -54.2, -46.3, -44.2], dip, "arch_asphalt", paint)
        m.quad((22.36, -1.25, -46.36), (-20.36, -1.25, -46.36), (-20.36, 0, -46.36), (22.36, 0, -46.36), "concrete_rough"); m.quad((14.2, -1.25, -54.3), (14.2, -1.25, -46.3), (14.2, 0, -46.3), (14.2, 0, -54.3), "concrete_rough")       # foot of the dock and of the yard
        m.quad((66.6, -.5, -96), (66.6, -.5, -54.2), (66.6, -.05, -54.2), (66.6, -.05, -96), "arch_ground"); m.quad((-64.3, -.5, -44.2), (-64.3, -.5, -96), (-64.3, -.05, -96), (-64.3, -.05, -44.2), "arch_ground")
    A.one("arch_ground_far", far, 0, -20, flags=X_, lm=1)
    # around the store: concrete walk in front, asphalt driveway and alley, concrete yards
    A.one("arch_walk", lambda m: m.grid(lin(-52.3, W1, 1.2), lin(32.3, WALK_Z, 1.2), 0, "concrete_rough", lambda X, Z: (np.where((abs(X) < 14.9) & (Z < 37.5), .85, 1.0), np.clip(.2 + .5 * np.exp(-(Z - 32.3) / .8) + .3 * (vnoise(X, Z, .5, 31) - .4), 0, 1), np.maximum(wet(X, Z, .2), np.clip(.45 + .5 * (vnoise(X, Z, .35, 32) - .4) - .3 * ((abs(X) < 14.9) & (Z < 37.2)), .05, 1)))), 4, 37, flags=X_, lm=6)
    A.one("arch_drive", lambda m: (m.grid(lin(W0, -52.3, 1.2), lin(12.3, WALK_Z, 1.2), 0, "arch_asphalt", yard(.5)), m.grid(lin(-52.3, -48.3, 1.2), lin(30.3, 32.3, 1.0), 0, "concrete_rough", yard(.4))), -59, 27, group=LOT, flags=X_, lm=5)
    A.one("arch_alley", lambda m: m.grid(lin(48.3, W1, 1.2), lin(-12.0, 32.3, 1.2), 0, "arch_asphalt", yard(.52)), 54, 10, group=LOT, flags=X_, lm=5); A.one("arch_road", lambda m: m.grid(lin(57.4, 66.6, 1.2), lin(-26.1, -11.9, 1.2), 0, "arch_asphalt", yard(.55)), 62, -19, group=LOT, flags=X_, lm=5)
    A.one("arch_yard_w", lambda m: (m.grid(lin(-56.2, -46.3, 1.1), lin(-43.2, -32.3, 1.1), 0, "concrete_rough", yard(.5)), m.grid(lin(-46.3, -28.8, 1.1), lin(-43.2, -36.1, 1.1), 0, "concrete_rough", yard(.5))), -43, -39, group=LOT, flags=X_, lm=5)
    A.one("arch_yard_e", lambda m: (m.grid(lin(14.2, 38.2, 1.1), lin(-54.2, -46.3, 1.1), 0, "concrete_rough", yard(.5)), m.grid(lin(22.3, 38.2, 1.1), lin(-46.3, -36.1, 1.1), 0, "concrete_rough", yard(.5)), m.grid(lin(28.3, 38.2, 1.1), lin(-36.1, -32.3, 1.1), 0, "concrete_rough", yard(.5))), 27, -44, group=LOT, flags=X_, lm=5)
    def curb(m):
        cuts = sorted(RAMPS); at = W0; h = lambda a, b, mat: b - a > .05 and m.box(a, b, LOT_Y - .05, .002, WALK_Z, CURB_Z, mat, skip="yz")
        for a, b in cuts + [(W1, W1)]:                      # curb stone, red along the fire lane at the doors, lowered at the ramps
            for x0, x1, mat in ((-99, -13.8, "arch_curb"), (-13.8, 13.8, "arch_curb_red"), (13.8, 99, "arch_curb")): h(max(at, x0), min(a, x1), mat)
            at = b
        for a, b in RAMPS:
            z0, z1 = WALK_Z, 43.29; m.quad((a, LOT_Y, z1), (b, LOT_Y, z1), (b, 0, z0), (a, 0, z0), "arch_curb", C=(1, .5, .4))
            for x, s_ in ((a, -1), (b, 1)): q = [(x, 0, z0), (x, LOT_Y, z1), (x + s_ * .45, LOT_Y, CURB_Z), (x, 0, CURB_Z)]; m.faces(np.array([[q[0], q[1], q[2]] if s_ > 0 else [q[0], q[2], q[1]]]), "arch_curb", None, None, (1, .5, .4))
            if b - a < 3.5:                                 # yellow warning tiles on the crossings
                m.box(a + .1, b - .1, 0, .010, WALK_Z - .75, WALK_Z - .05, "arch_curb_yellow", skip="y")
                with m.lod(0): [m.box(x - .02, x + .02, .010, .016, z - .02, z + .02, "arch_curb_yellow", skip="y") for x in np.arange(a + .25, b - .2, .2) for z in WALK_Z - .68 + .2 * np.arange(4)]
        m.box(W0 - .16, W0, LOT_Y - .05, .002, 12.3, CURB_Z, "arch_curb", skip="yX"); m.box(W1 - .16, W1, LOT_Y - .05, .10, 32.3, CURB_Z, "arch_curb", skip="y")
    A.one("arch_curb", curb, 0, 42, flags=X_, lm=5, lods=(30, 1e9))
    def verge(m):                                           # grass strips along the street with curbs, open at the entrance of the lot
        for z0, z1, gap in VERGES:
            for a, b in ((-112, gap[0] - .6), (gap[1] + .6, 112)):
                m.grid(lin(a, b, 4.0), lin(z0 + .15, z1 - .15, 1.2), LOT_Y + .13, "arch_ground", lambda X, Z: (1.0, np.clip(.3 + .5 * (vnoise(X, Z, .4, 51) - .4), 0, 1), .45))
                for c, d in ((z0, z0 + .15), (z1 - .15, z1)): m.box(a, b, LOT_Y - .03, LOT_Y + .15, c, d, "arch_curb", skip="yxX")
                x = b if b < 50 else a; m.box(x - .08, x + .08, LOT_Y - .03, LOT_Y + .15, z0, z1, "arch_curb", skip="y")
    A.one("arch_verge", verge, 0, 80, group=LOT, flags=X_, lm=3)
    def lines(m):
        y = LOT_Y + .006; q = lambda x0, x1, z0, z1, mat: m.quad((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), mat, [(x0 * .5, -z1 * .5), (x1 * .5, -z1 * .5), (x1 * .5, -z0 * .5), (x0 * .5, -z0 * .5)])
        for z0, z1 in ROWS:
            for k in range(-22, 22):
                x = k * 2.75
                if abs(x) < 7.6 or 13.9 < abs(x) < 20.2 or any(abs(x - ix) < 1.5 and iz0 < z1 and iz1 > z0 for ix, iz0, iz1 in ISLANDS): continue        # the three lanes stay free of stalls
                q(x - .055, x + .055, z0, z1, "arch_paint_white")
        for a, b in RAMPS[1:3]:
            for k in range(6): q(a + .1, b - .1, CURB_Z + 1.5 + k * .85, CURB_Z + 1.95 + k * .85, "arch_paint_white")
        for k in range(-3, 3): q(-8.2 + 2.8 * k, -7.6 + 2.8 * k + 1.2, CURB_Z + 1.35, CURB_Z + 1.47, "arch_paint_yellow")
        for z, mat in ((T2 + .25, "arch_paint_white"), (T3 - .35, "arch_paint_white"), ((T2 + T3) / 2 - .17, "arch_paint_yellow"), ((T2 + T3) / 2 + .07, "arch_paint_yellow")):
            for a, b in (((-66, 60.3),) if mat[-1] == "w" else ((-66, GAP[0] - 1), (GAP[1] + 1, 60.3))): [q(u, v, z, z + .10, mat) for u, v in zip(lin(a, b, 14), lin(a, b, 14)[1:])]
    A.one("arch_lot_lines", lines, 0, 64, flags=X_ | PROBE_LIT, lm=0)
    # painted words and arrows, worn; stains and skid marks are laid out in dressing.py
    import atlas_uv as au
    for n in ("paint_stop", "paint_pickup", "paint_arrow", "paint_accessible"):
        W, L = au.lot_size(n); u0, v0, u1, v1 = au.lot(n); A.mesh("arch_" + n, lambda m, W=W, L=L, uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]: m.quad((-W / 2, 0, L / 2), (W / 2, 0, L / 2), (W / 2, 0, -L / 2), (-W / 2, 0, -L / 2), "lot_mask", uv, C=(1, .3, .5)), lm=0)
    for n, x, z, a in (("arrow", -2.6, 60.4, 0), ("arrow", 2.8, 52.6, 180), ("arrow", -17.2, 62.4, 0), ("arrow", 17.0, 50.8, 180), ("arrow", -46.0, 57.6, 90), ("arrow", 33.0, 56.6, -90), ("arrow", -9.8, 82.6, 90), ("arrow", 11.6, 78.4, -90), ("stop", 2.9, 70.8, 0), ("stop", 17.2, 45.2, 180), ("pickup", -24.75, 45.8, 0), ("pickup", 24.75, 45.6, 0), ("accessible", -9.62, 49.2, 0), ("accessible", -12.4, 49.2, 0), ("accessible", 9.62, 49.2, 0), ("accessible", 12.4, 49.2, 0)): A.put("arch_paint_" + n, x, LOT_Y + .008, z, yaw=a, group=LOT, flags=X_ | PROBE_LIT)
    for x, z, a in ((-55.6, 24.4, 0), (-60.6, 38.4, 180), (54.0, 30.2, 180)): A.put("arch_paint_arrow", x, .008, z, yaw=a, group=LOT, flags=X_ | PROBE_LIT)
    A.mesh("arch_island", lambda m: island(m, 7.4), lm=6); A.mesh("arch_tree_a", lambda m: tree(m, 3), (16, 40, 1e9), lm=0); A.mesh("arch_tree_b", lambda m: tree(m, 11, 5.4), (16, 40, 1e9), lm=0)
    for k, (x, z0, z1) in enumerate(ISLANDS): A.put("arch_island", x, LOT_Y, (z0 + z1) / 2, flags=X_ | LIGHTMAPPED); A.put("arch_tree_" + "ab"[k % 2], x + .1, LOT_Y + .12, z1 - 2.2 if z1 < 60 else z0 + 6.0, yaw=70 * k, scale=1 + .08 * (k % 3), flags=X_)
    for k, (x, z) in enumerate(((70, -36), (72, -8), (66, 12), (-70, 4), (-71, 24), (68, 48), (-73, 52), (-56, 75.4), (26, 75.2), (48, 75.6), (-24, 107.5), (22, 107), (50, 106.5))): A.put("arch_tree_" + "ab"[k % 2], x, -.1, z, yaw=47 * k, scale=1.1 + .1 * (k % 4), flags=X_)

def signs_out(A):
    """Everything with letters outside: Auto Care light box, bay numbers, row letters on the lamp posts, pickup and warning signs, arrows to the entrances."""
    def lightbox(m): m.box(-2.56, 2.56, -.69, .69, 0, .16, "metal_dark", bevel=.01, skip="z"); lotsign(m, "auto_care", 0, 0, .163, w=5.0, mat="lot_lit")
    A.mesh("arch_auto_care", lightbox, lm=0); A.put("arch_auto_care", -57.9, 5.42, 12.30, group=WARM, flags=X_ | NO_SHADOW_BAKE)
    for k in (1, 2, 3): A.mesh(f"arch_bay_{k}", lambda m, k=k: (m.box(-.31, .31, -.31, .31, 0, .02, "metal_dark", skip="z"), lotsign(m, f"bay_{k}", 0, 0, .022, w=.6)), lm=0); A.put(f"arch_bay_{k}", (-63.92, -59.9, -55.9)[k - 1], 2.7, 12.31, group=LOT, flags=X_)
    def post(n, w, h=2.5, y=None, mat="lot", two=False):
        """Sign on a steel post; the print faces +Z."""
        def fn(m):
            W, H = au_size(n); H = H * w / W; m.box(-.028, .028, 0, h, -.05, -.004, "metal_galv", skip="y"); lotsign(m, n, 0, h - H / 2 - .04, .003, w=w, mat=mat, back=True)
            if two:
                with m.at(0, 0, -.054, 180): lotsign(m, n, 0, h - H / 2 - .04, .003, w=w, mat=mat, back=True)
        return fn
    import atlas_uv as au
    au_size = au.lot_size
    P = [("tow_away", .45, 2.2), ("accessible", .3, 2.2), ("speed_5", .45, 2.4), ("pickup_1", .6, 2.3), ("pickup_2", .6, 2.3), ("pickup_3", .6, 2.3), ("arrow_entrance", 1.2, 2.3), ("arrow_garden", 1.2, 2.3), ("arrow_autocare", 1.2, 2.3)]
    for n, w, h in P: A.mesh("arch_post_" + n, post(n, w, h), lm=0)
    for n, x, z, a, y in (("pickup_1", -28.9, 46.9, 180, LOT_Y), ("pickup_2", -31.6, 46.9, 180, LOT_Y), ("pickup_3", 28.9, 46.9, 180, LOT_Y), ("accessible", -9.62, 47.2, 180, LOT_Y), ("accessible", -12.4, 47.2, 180, LOT_Y), ("accessible", 9.62, 47.2, 180, LOT_Y), ("accessible", 12.4, 47.2, 180, LOT_Y), ("tow_away", -47.8, 41.4, 0, 0), ("tow_away", 47.6, 41.4, 0, 0), ("speed_5", 8.6, 73.95, 0, LOT_Y), ("speed_5", -51.6, 40.8, 0, 0), ("arrow_autocare", -46.2, 41.3, 0, 0), ("arrow_entrance", 23.2, 53.9, 0, LOT_Y), ("arrow_garden", 46.0, 41.3, 180, 0)): A.put("arch_post_" + n, x, y, z, yaw=a, group=LOT, flags=X_)
    for k, n in enumerate("abcdef"): A.mesh("arch_row_" + n, lambda m, n=n: (m.box(-.31, .31, -.46, .46, .115, .135, "metal_dark"), lotsign(m, "row_" + n, 0, 0, .137, w=.6)), lm=0)
    for k, (x, z) in enumerate(LAMPS[:8]): [A.put("arch_row_" + "abcdefab"[k], x, 3.1 + LOT_Y, z, yaw=a, group=LOT, flags=X_) for a in (0, 180)]
    def cart_sign(m):                                       # a plate on both sides of the post
        m.box(-.028, .028, 0, 2.66, -.05, -.004, "metal_galv", skip="y")
        for z, a in ((0, 0), (-.054, 180)):
            with m.at(0, 0, z, a): m.sign("cart_return", 0, 2.35, .003, h=.62, mat="sign"); m.box(-.465, .465, 2.04, 2.66, -.003, .0025, "metal_galv", skip="Z")
    A.mesh("arch_post_cart", cart_sign, lm=0)
    for i in list(A.s.instances):
        if i["mesh"] == "cart_corral" and i["pos"][2] > 45: x, z = i["pos"][0], i["pos"][2]; s_ = -1 if abs(i["yaw"]) > 90 else 1; A.put("arch_post_cart", x, LOT_Y, z + s_ * 2.62, yaw=0, group=LOT, flags=X_)
def outside_parts(A):
    # street side: fence behind the second lot, power poles along the street, tree line
    def far_fence(m):
        for k in range(8): x = -20 + 5 * k; m.tube((x, 0, 0), (x, 2.0, 0), .035, "metal_galv", 5)
        m.tube((-20, 1.98, 0), (20, 1.98, 0), .02, "metal_galv", 4); m.quad((-20, .03, 0), (20, .03, 0), (20, 1.98, 0), (-20, 1.98, 0), "arch_chainlink", [(0, 0), (40, 0), (40, 2), (0, 2)])
    A.mesh("arch_fence_far", far_fence, lm=0)
    for x in (-46, -6, 34): A.put("arch_fence_far", x, LOT_Y, 104.6, flags=X_)
    def pole(m):
        m.tube((0, -.1, 0), (0, 9.6, 0), .15, "wood_dark", 8, .11); [m.box(-1.1, 1.1, y, y + .11, -.05, .05, "wood_dark") for y in (8.3, 9.0)]; [m.tube((x, y + .11, 0), (x, y + .27, 0), .035, "plastic_tint", 6, .02) for x in (-1.0, -.45, .45, 1.0) for y in (8.3, 9.0)]; m.tube((.2, 6.9, 0), (.2, 7.7, 0), .2, "metal_galv", 10, caps="01")
    A.mesh("arch_pole", pole, lm=0)
    def wires(m):                                           # 34 m span along X, sagging
        for z, y in ((-1.0, 9.27), (-.45, 9.27), (.45, 9.27), (1.0, 9.27), (-1.0, 8.57), (1.0, 8.57)):
            p = [(x, y - 1.0 * (1 - (x / 17) ** 2), z) for x in np.linspace(-17, 17, 9)]; [m.tube(a, b, .02, "rubber", 3, smooth=False) for a, b in zip(p, p[1:])]
    A.mesh("arch_wires", wires, lm=0)
    for k in range(5): A.put("arch_pole", -89.0 + 34 * k, 0, 75.3, yaw=90, group=LOT, flags=X_); k < 4 and A.put("arch_wires", -72.0 + 34 * k, 0, 75.3, group=LOT, flags=X_)
    T = X_ | NO_SHADOW_BAKE; far = ("arch_treeline", "arch_treeline2")                           # two halves of one 160 m picture, each runs on into the other: never mirror them, take turns
    for n in far: A.mesh(n, lambda m, n=n: m.quad((-40, -.3, 0), (40, -.3, 0), (40, 9.7, 0), (-40, 9.7, 0), n, [(0, 0), (1, 0), (1, 1), (0, 1)]), lm=0)
    for k in range(3):
        for x, z, a, h, o in ((-80 + 80 * k, 126, 180, 1.15, 0), (-80 + 80 * k, -94, 0, 1.3, 0), (114, -56 + 80 * k, -90, 1.2, 1), (-114, -56 + 80 * k, 90, 1.2, 1)): A.put(far[(k + o) % 2], x, 0, z, yaw=a, scale=(1, h, 1), flags=T, group=LOT)
    # caution tape between cones closes the entrance of the lot: people cannot pass, but everybody can look through
    n = 9; xs = np.linspace(GAP[0] - 1.1, GAP[1] + 1.1, n); r = np.random.default_rng(4)
    for k, x in enumerate(xs): A.put("arch_cone", x, LOT_Y, SOUTH + .35 + r.uniform(-.08, .08), yaw=r.uniform(0, 90), group=LOT, flags=X_)
    for k in range(8, 11): A.put("arch_cone", (-17.6, 4.8, 21.4)[k - 8], LOT_Y + .17, (55.0, 57.2, 46.0)[k - 8], yaw=30 * k, pitch=83, group=LOT, flags=X_)
def build(A): entrance(A); portal(A); lot(A); signs_out(A); outside_parts(A)
