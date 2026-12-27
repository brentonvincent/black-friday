"""Loading dock and parking lot: trailer_box, forklift, pallet_jack, strip_curtain, conveyor, dumpster, lamp_post.
blender -b --factory-startup -P art/props/depts_dock.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_carlib import *
import mathutils
AL, ST, DS, ZN, K, CH, RUS = "@metal:alu", "@metal:steel", "@metal:dsteel", "@metal:zinc", "@black", "@charcoal", "@metal:rusty"
B = lambda mb, v=.004: v if mb.lod == 0 else 0
def small_wheel(mb, R, W, rim, tire="@m_black", segs=18, hub=.45, wet=False):
    """Solid tire on a painted rim; axle along Y, outside at +Y."""
    h = W / 2
    with mb.mat(ROT_Y):
        mb.rev([(R * .62, -h), (R * .97, -h), (R, -h + .012), (R, h - .012), (R * .97, h), (R * .62, h)] if mb.lod < 2 else [(0, -h), (R, -h), (R, h), (R * .62, h)], tire, segs, smooth=40); mb.rev([(R * .62, h), (R * .58, h - .006), (R * .54, h - .030), (R * .24, h - .036), (R * .22, h - .004), (R * .16, h + .004), (0, h + .004)] if mb.lod == 0 else [(R * .62, h), (R * .5, h - .02), (0, h - .01)], rim, segs, smooth=40)
        if mb.lod == 0: [mb.cyl((R * .38 * math.cos(a), R * .38 * math.sin(a), h - .034), (R * .38 * math.cos(a), R * .38 * math.sin(a), h - .016), .010, ST, 6, caps=(False, True)) for a in np.linspace(0, math.tau, 6)[:-1]]
def bag(mb, p, r, seed, sq=.82, yaw=0, mat="dp_bag_black", lim=None):
    """Stuffed trash bag with a knot: lumps from inside, folds that gather at the neck, two torn ears above the knot. lim = (x0, x1): walls that press it flat."""
    n, m = ((22, 12) if mb.lod == 0 else (8, 5)); rg = random.Random(seed); off = Vector((rg.uniform(0, 50), rg.uniform(0, 50), rg.uniform(0, 50))); V, F = [], []
    for j in range(m + 1):
        a = math.pi * (j / m) - math.pi / 2; s = math.cos(a) ** .72 if abs(math.cos(a)) > 1e-6 else 0; z = math.sin(a)
        for i in range(n): t = math.tau * i / n; q = Vector((s * math.cos(t), s * math.sin(t), z)); f = 1 + .20 * mathutils.noise.noise(q * 1.4 + off) + (.11 * mathutils.noise.noise(q * 4.0 + off) if mb.lod == 0 else 0) + ((.15 * abs(math.sin(t * 5.5 + seed)) - .08) * max(0, z) ** 1.6 if mb.lod == 0 else 0); k = 1 - .45 * max(0, z) ** 3; V.append((q.x * r * f * k, q.y * r * f * k, max(-r * sq * .86, q.z * r * sq * f) + (r * .22 if j == m else 0)))
    for j in range(m):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    if lim:
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for i, v in enumerate(V): wx = p[0] + ca * v[0] - sa * v[1]; d = max(0, lim[0] - wx) - max(0, wx - lim[1]); V[i] = Vector((v[0] + d * ca, v[1] - d * sa, v[2]))
    U = [[(a * math.tau * r / n, b * math.pi * r * sq / m) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))] for j in range(m) for i in range(n)]
    with mb.at(p, (0, 0, yaw)):
        mb.add(V, F, U, mat, 180)
        if mb.lod == 0:
            z = r * sq * .94; mb.cyl((0, 0, z), (r * .02, 0, z + r * .16), r * .17, mat, 8, r1=r * .075, caps=(False, False)); mb.tube([(r * .085 * math.cos(math.tau * i / 8), r * .085 * math.sin(math.tau * i / 8), z + r * .17 + r * .02 * math.sin(math.tau * i / 8)) for i in range(8)], r * .034, mat, 5, closed=True)
            for s, tw in ((1, 14), (-1, -20)):                       # the ears
                with mb.at((s * r * .02, 0, z + r * .17), (0, s * 38, tw)): W = [(-.05, 0, 0), (.05, 0, 0), (.15, .03, .20), (.05, -.05, .30), (-.06, .05, .27), (-.14, -.02, .17)]; W = [(x * r, y * r, h * r) for x, y, h in W]; q = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]; [mb.add(W, [f if k == 0 else f[::-1] for f in q], [[(W[i][0], W[i][2]) for i in (f if k == 0 else f[::-1])] for f in q], mat, 70) for k in (0, 1)]
def pub(name, fn, dist=(10, 24, 1e9), n=3, **kw): return publish(name, lods(fn, n), dist=dist, **kw)

# ------------------------------------------------------------------------------------------------ trailer
def trailer_box(mb):
    """Semi trailer backed up to the dock. Open at -Y, floor at 1.20 m."""
    L = mb.lod; b = B(mb, .006); W, Y0, Y1, F, H = 1.3, -6.0, 6.0, 1.2, 3.9; WP = "dp_paint_white"; mb.dirt = .30; r = random.Random(3)
    # inside: worn planks, scuff boards, white panels, bows under the roof
    xi = 1.215; yi = Y1 - .07; mb.quad((xi, Y0, F), (xi, yi, F), (-xi, yi, F), (-xi, Y0, F), "wood_pallet", rect=(0, 0, 12, 2.43)); zc = 3.84
    for s in (1, -1):
        q = lambda y0, y1, z0, z1, m, x=xi, **kw: mb.quad(*(((s * x, y1, z0), (s * x, y0, z0), (s * x, y0, z1), (s * x, y1, z1)) if s > 0 else ((s * x, y0, z0), (s * x, y1, z0), (s * x, y1, z1), (s * x, y0, z1))), m, **kw)
        n = (10, 5, 1)[min(L, 2)]
        for i in range(n): a, c = Y0 + (yi - Y0) * i / n, Y0 + (yi - Y0) * (i + 1) / n; q(a, c, F, F + 1.0, "dp_wood_gray"); q(a, c, F + 1.0, zc, "metal_white")
        if L < 2:
            for i in range(20 if L == 0 else 10): y = Y0 + .30 + i * (.60 if L == 0 else 1.2); mb.box(*sorted((s * xi, s * (xi - .018))), y - .035, y + .035, F + 1.0, zc, "metal_white", faces=("X" if s < 0 else "x") + "yY", bev=0)
            for z in (F + 1.02, F + 1.62): mb.box(*sorted((s * xi, s * (xi - .024))), Y0 + .02, yi, z, z + .10, ZN, faces=("X" if s < 0 else "x") + "zZ", bev=0); L == 0 and [mb.box(*sorted((s * (xi - .0245), s * (xi - .0250))), y - .022, y + .022, z + .025, z + .075, "@m_black", faces="X" if s < 0 else "x") for y in np.arange(Y0 + .15, yi, .30)]
            mb.box(*sorted((s * xi, s * (xi - .03))), Y0, yi, F, F + .16, DS, faces=("X" if s < 0 else "x") + "Z")
    mb.quad((xi, yi, F), (-xi, yi, F), (-xi, yi, zc), (xi, yi, zc), "metal_white") if 0 else mb.quad((-xi, yi, F), (xi, yi, F), (xi, yi, zc), (-xi, yi, zc), "metal_white"); mb.box(-xi, xi, yi - .02, yi, F, F + 1.2, "dp_wood_gray", faces="yZ"); mb.quad((-xi, Y0, zc), (-xi, yi, zc), (xi, yi, zc), (xi, Y0, zc), "metal_white")
    if L < 2:
        [mb.box(-xi, xi, y - .025, y + .025, zc - .045, zc, AL, faces="yYz") for y in np.arange(Y0 + .3, yi, .60 if L == 0 else 1.2)]
        for s in (1, -1): mb.tube(bend([(s * 1.17, Y0 + .10, F + .3), (s * 1.17, Y0 + .10, 3.62), (s * 1.17, Y0 + 2.6, 3.72)], .2, 3), .018, ZN, 5)
        for i in range(7): y = Y0 + .42 + i * .36; mb.box(-1.15, 1.15, y, y + .35, 3.70 + (.03 if i else 0), 3.73 + (.03 if i else 0), "@m_white", faces="yYzZ")                     # the roll-up door, open
        with mb.at((0, yi - .021, 0), (0, 0, 180)): front(mb, "no_refunds", .75, 2.55, 0, w=.40, paper=True); front(mb, "dc_trailer", -.70, 2.60, 0, w=.52)
    # outside
    for s in (1, -1):
        qo = lambda y0, y1, z0, z1, m, x=W, **kw: mb.quad(*(((s * x, y1, z0), (s * x, y0, z0), (s * x, y0, z1), (s * x, y1, z1)) if s < 0 else ((s * x, y0, z0), (s * x, y1, z0), (s * x, y1, z1), (s * x, y0, z1))), m, **kw)
        n = 10 if L < 2 else 1
        for i in range(n): a, c = Y0 + 12 * i / n, Y0 + 12 * (i + 1) / n; qo(a, c, F - .02, H - .06, WP)
        mb.box(*sorted((s * (W - .02), s * (W + .012))), Y0, Y1, F - .16, F + .02, DS, faces="xXyYzZ", bev=b); mb.box(*sorted((s * (W - .05), s * (W + .010))), Y0 - .003, Y1 + .003, H - .09, H + .003, AL, faces="xXyYzZ", bev=b)
        with mb.at((s * (W + (.0065 if L < 2 else .02)), .0, 0), (0, 0, -90 * s)): m, R, z_ = pic("logo_sign"); mb.quad((3.2, 0, 1.85), (-3.2, 0, 1.85), (-3.2, 0, 3.45), (3.2, 0, 3.45), "sign", rect=R)
        if L < 2:
            [mb.box(*sorted((s * W, s * (W + .006))), y - .03, y + .03, F, H - .08, WP, faces=("X" if s > 0 else "x") + "yY") for y in np.arange(Y0 + 1.2, Y1, 1.2)]; [mb.box(*sorted((s * W, s * (W + .002))), y - .0345, y + .0345, F, H - .08, "@wet:charcoal", faces="X" if s > 0 else "x") for y in np.arange(Y0 + 1.2, Y1, 1.2)]          # dirt in the seams beside the posts
        with mb.at((s * (W + (.0065 if L < 2 else .02)), .0, 0), (0, 0, -90 * s)): [front(mb, "dc_reflect", x, F - .10, .0065, w=1.2, h=.05, wet=True) for x in np.arange(-5.0, 5.1, 2.5)]; front(mb, "dc_trailer", -5.0 * s, 1.32, 0, w=.60, wet=True)
    mb.quad((W, Y1, F - .16), (-W, Y1, F - .16), (-W, Y1, H), (W, Y1, H), WP); mb.quad((W, Y0, H), (W, Y1, H), (-W, Y1, H), (-W, Y0, H), "@wet:lgray"); mb.quad((W, Y1, F - .156), (W, Y0, F - .156), (-W, Y0, F - .156), (-W, Y1, F - .156), "@m_black")
    for s in (1, -1): mb.box(*sorted((s * (W + .003), s * 1.19)), Y0 - .002, Y0 + .10, F, H - .004, DS, bev=b, faces="xXyY")
    mb.box(-W, W, Y0, Y0 + .10, H - .12, H - .003, DS, faces="yzYZ", bev=b); mb.box(-W - .014, W + .014, Y0 - .02, Y0 + .10, F - .20, F + .004, DS, faces="xXyzZ", bev=b)
    # below: frame, axles, landing gear, bumper bar
    [mb.box(s * .48 - .06, s * .48 + .06, Y0 + .1, Y1 - .5, .84, F - .16, DS, faces="xXz") for s in (1, -1)]
    if L < 2: [mb.box(-W + .02, W - .02, y - .02, y + .02, F - .26, F - .16, DS, faces="yYz") for y in np.arange(Y0 + .4, Y1, .6 if L == 0 else 1.8)]
    for y in (-4.55, -3.25):
        mb.cyl((-1.0, y, .5), (1.0, y, .5), .065, DS, 10)
        for s in (1, -1):
            for x in (1.10, .78) if L < 2 else (.95,):
                with mb.at((s * x, y, .5), (0, 0, -90 * s)): wheel(mb, "b", .5, .26 if L < 2 else .55) if x > .9 else small_wheel(mb, .5, .26, "@m_black", "dp_tire_wet", (24, 36, 40)[min(L, 2)])
        L < 2 and [mb.box(s * .48 - .09, s * .48 + .09, y - .30, y + .30, .62, .84, DS, bev=b) for s in (1, -1)]
    for s in (1, -1): mb.box(s * .92 - .05, s * .92 + .05, 3.15, 3.25, .10, F - .16, DS, bev=b); mb.box(s * .92 - .12, s * .92 + .12, 3.08, 3.32, .02, .10, DS, bev=b); L < 2 and mb.tube([(s * .92, 3.2, .85), (s * .55, 3.9, F - .18)], .025, DS, 6); L < 2 and mb.box(s * 1.05 - .28, s * 1.05 + .28, -5.35, -5.33, .22, F - .2, "@m_black", faces="yY")
    mb.tube([(-.92, 3.2, .72), (1.12, 3.2, .72)], .022, DS, 6); mb.tube(bend([(1.12, 3.2, .72), (1.24, 3.2, .72), (1.24, 3.2, .50), (1.30, 3.2, .50)], .02, 1), .013, DS, 5)
    mb.box(-1.15, 1.15, Y0 + .02, Y0 + .12, .46, .58, DS, bev=b); [mb.box(s * .62 - .04, s * .62 + .04, Y0 + .03, Y0 + .10, .56, F - .18, DS, faces="xXyY") for s in (1, -1)]
    if L < 2:
        [mb.cyl((s * x, Y0 - .02, F - .10), (s * x, Y0 - .032, F - .10), .048, "@red", 14, bev=.004) for s in (1, -1) for x in (1.02, .90)]; [mb.box(s * 1.18 - .07, s * 1.18 + .07, Y0 - .10, Y0 - .02, F - .30, F - .02, "rubber", bev=B(mb, .01)) for s in (1, -1)]
        with mb.at((0, Y1, 0)): mb.box(-.42, .10, 0, .05, 1.55, 1.75, DS, bev=b); [mb.cyl((x, .05, 1.65), (x, .10, 1.65), .035, c, 10) for x, c in ((-.33, "@red"), (-.16, "@blue"), (.02, K))]; front(mb, "dc_trailer", .72, 2.5, .001, w=.7, wet=True)

# ------------------------------------------------------------------------------------------------ forklift
def forklift(mb):
    L = mb.lod; b = B(mb, .008); Y, G = "dp_pm_yellow", "@charcoal"; mb.dirt = .30; ln = 1.45
    prof = lambda pts, x0, x1, m, **kw: mb.profile(pts, x0, x1, m, closed=True, caps=True, smooth=40, **kw)
    # body: frame, floor, cowl, hood, counterweight (points (y, z), counter-clockwise seen from +X)
    prof([(-1.02, .20), (.20, .20), (.20, .46), (-.32, .46), (-.32, .30), (-1.02, .30)][::1], -.46, .46, G); mb.box(-.45, .45, -.34, .02, .46, .475, "dp_tread", faces="yYZ")
    prof([(-.02, .44), (.22, .44), (.24, .70), (.20, 1.00), (.12, 1.05), (.02, 1.04), (-.02, .92)], -.46, .46, Y)
    prof([(-1.06, .28), (-.34, .28), (-.34, .74), (-.38, .82), (-.46, .86), (-1.06, .86)], -.50, .50, Y)
    cw = [(-1.44, .34), (-1.38, .20), (-1.02, .16), (-1.02, 1.00), (-1.22, 1.02), (-1.36, .96), (-1.44, .82)]; prof(cw, -.54, .54, G)
    with mb.at((0, -1.4405, 0), (0, 0, 180)): front(mb, "hazard_stripe", 0, .48, 0, w=.96, h=.12); front(mb, "dc_liftcoach", 0, .64, 0, w=.46); [mb.box(q - .055, q + .055, 0, .02, .36, .40, "@red", bev=B(mb, .003), faces="xXyYzZ" if L < 2 else "Y") for q in (-.40, .40)]
    if L == 2: mb.cyl((-.31, -1.18, 1.17), (.31, -1.18, 1.17), .15, "@m_white", 28); mb.cyl((.31, -1.18, 1.17), (.36, -1.18, 1.17), .05, ZN, 14, caps=(False, True))
    if L < 2:
        for s in (-1, 1): mb.box(min(s * .50, s * .512), max(s * .50, s * .512), -.98, -.40, .44, .70, G, bev=B(mb, .004), faces=("X" if s > 0 else "x") + "yYzZ"); mb.box(min(s * .46, s * .60), max(s * .46, s * .60), -.30, -.04, .30, .33, G, bev=b); sidepic(mb, "dc_liftcoach", s * .5125, -.69, .50, s, w=.50); sidepic(mb, "dc_capacity", s * .4605, .10, .74, s, w=.15) if s > 0 else sidepic(mb, "hazard_forklift", s * .4605, .10, .74, s, w=.13)
        for i in range(5): mb.box(-.30, .30, -1.18 + 0 * i, -1.17, .30, .31, G) if 0 else None
    for s in (-1, 1):                                        # wheels and fenders
        with mb.at((s * .47, .16, .30), (0, 0, 0 if s > 0 else 180)), mb.at((0, 0, 0), (0, 0, -90)): small_wheel(mb, .30, .20, "@m_white", "@m_black", (20, 26, 34)[min(L, 2)])
        with mb.at((s * .45, -1.02, .225), (0, 0, 0 if s > 0 else 180)), mb.at((0, 0, 0), (0, 0, -90)): small_wheel(mb, .225, .16, "@m_white", "@m_black", (18, 24, 30)[min(L, 2)])
        A = np.radians(np.linspace(15, 165, 7 if L == 0 else 4)); V = [(x, .16 + .345 * math.cos(a), .30 + .345 * math.sin(a)) for a in A for x in (s * .36, s * .585)]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if s > 0 else (2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3) for i in range(len(A) - 1)]; mb.add(V, F, [[(0, 0)] * 4] * len(F), Y, 60); mb.add([tuple(v) for v in V], [f[::-1] for f in F], [[(0, 0)] * 4] * len(F), "@m_black", 60)
    # overhead guard
    for s in (-1, 1): mb.tube(bend([(s * .47, .16, 1.00), (s * .45, .04, 2.00), (s * .45, -.06, 2.07), (s * .45, -.92, 2.07), (s * .47, -1.06, 1.98), (s * .50, -1.12, 1.00)], .06, 3), .027, G, 8 if L == 0 else 5)
    for i in range(8 if L < 2 else 3): y = -.08 - i * (.115 if L < 2 else .40); mb.box(-.45, .45, y - .012, y + .012, 2.055, 2.085, G, faces="yYzZ")
    # driver's place
    with mb.at((0, -.68, .84), (0, 0, 90)): mb.box(-.20, .24, -.23, .23, 0, .11, "@m_black", bev=B(mb, .03)); mb.box(-.30, -.19, -.22, .22, .08, .50, "@m_black", bev=B(mb, .035)) if 1 else None
    if L < 2:
        with mb.at((0, .06, 1.02), (0, 0, 90)): mb.tube([(.05, 0, .0), (-.13, 0, .20)], .018, K, 6); steering(mb, -.14, 0, .215, tilt=-38)
        [mb.tube([(.18 + i * .06, .06, 1.02), (.18 + i * .06, .00, 1.17)], .006, ST, 5) or mb.cyl((.18 + i * .06, -.003, 1.165), (.18 + i * .06, -.012, 1.20), .014, "@red" if i == 0 else K, 7) for i in range(3)]
        mb.cyl((0, -1.13, .86) if 0 else (-.31, -1.18, 1.17), (.31, -1.18, 1.17), .15, "@m_white", 18, bev=.03); mb.cyl((.31, -1.18, 1.17), (.36, -1.18, 1.17), .05, ZN, 10); [mb.box(x - .02, x + .02, -1.34, -1.02, 1.00, 1.03, G) for x in (-.18, .18)]; [mb.rev([(.153, 0), (.153, .035)], G, 18) if 0 else None for _ in ()]
        for x in (-.17, .17):
            with mb.at((x, -1.18, 1.17), (0, 90, 0)): mb.rev([(.150, -.018), (.155, -.016), (.155, .016), (.150, .018)], ZN, 18, smooth=40)
        mb.cyl((0, -.98, 2.10), (0, -.98, 2.115), .055, K, 12); mb.rev([(.048, 2.115), (.046, 2.16), (.030, 2.185), (0, 2.19)], "@orange", 12, smooth=60) if 0 else None
        with mb.at((0, -.98, 0)): mb.rev([(.048, 2.085), (.046, 2.115), (.0, 2.13)], "@glow:led_off", 12, smooth=60)
        for s in (-1, 1): mb.box(s * .40 - .06, s * .40 + .06, .02, .09, 1.90, 2.00, K, bev=b); disc(mb, "lp_round", (s * .40, .0905, 1.95), .042, (0, 1, 0)) if 0 else mb.cyl((s * .40, .088, 1.95), (s * .40, .092, 1.95), .040, "@m_white", 12)
    # mast: outer and inner rails, cylinders, chains, carriage, forks
    for s in (-1, 1):
        mb.box(s * .335 - .032, s * .335 + .032, .30, .43, .07, 2.06, G, bev=b, faces="xXyYzZ"); mb.box(s * .262 - .026, s * .262 + .026, .325, .42, .09, 2.02, DS, faces="xXyYZ"); mb.cyl((s * .185, .335, .10), (s * .185, .335, 1.30), .030, G, 10); mb.cyl((s * .185, .335, 1.30), (s * .185, .335, 1.98), .019, ST, 8)
        if L == 0: [mb.box(s * .125 - .009, s * .125 + .009, .372, .376, .30, 1.98, "@metal:dsteel", faces="xXyY")]; mb.tube(bend([(s * .09, .40, .95), (s * .09, .40, 1.93), (s * .09, .33, 1.97), (s * .09, .31, .60)], .03, 2), .010, K, 6)
        mb.tube([(s * .335, .31, .90), (s * .30, -.02, .56)], .022, ST, 6) if L < 2 else None
        mb.box(s * .27 - .055, s * .27 + .055, .485, .525, .075, .66, DS, bev=b)
        P = [(s * .27 - .055, .525), (s * .27 + .055, .525), (s * .27 + .055, 1.30), (s * .27 + .025, ln), (s * .27 - .025, ln), (s * .27 - .055, 1.30)]; mb.extrude(P, .055, .092, DS, bev=B(mb, .004)); mb.box(s * .27 - .055, s * .27 + .055, .485, .53, .055, .092, DS, faces="xXyz")
    for z, zz in ((.10, .18), (1.02, 1.10), (1.96, 2.06)): mb.box(-.34, .34, .30, .33, z, zz, G, bev=b)
    for z in (.20, .54): mb.box(-.52, .52, .44, .485, z, z + .10, G, bev=b)
    for x in (-.52, -.26, 0, .26, .52) if L < 2 else (-.52, .52): mb.box(x - .013, x + .013, .455, .48, .62, 1.22, G, faces="xXyY")
    mb.box(-.533, .533, .45, .485, 1.20, 1.235, G, bev=b); mb.box(-.30, .30, .425, .45, .22, .62, G, faces="yYxX")

# ------------------------------------------------------------------------------------------------ pallet jack
def pallet_jack(mb):
    L = mb.lod; b = B(mb, .005); C = "dp_pm_red"; mb.dirt = .3; y0 = -.36
    for s in (-1, 1):
        x = s * .185; P = [(x - .08, y0 + .02), (x + .08, y0 + .02), (x + .08, .62), (x + .045, .76), (x - .045, .76), (x - .08, .62)]; mb.extrude(P, .055, .088, C, bev=B(mb, .010)); mb.box(x - .065, x + .065, y0 + .05, .55, .040, .056, "@m_black", faces="xXyYz") if L < 2 else None
        for yy in (.50, .59): mb.cyl((x - .035, yy, .037), (x + .035, yy, .037), .037, "@m_white", 12) if L < 2 else None
        L < 2 and front(mb, "hazard_stripe", x, 0, 0, w=0.0) if 0 else None
    mb.box(-.265, .265, y0 - .05, y0 + .03, .06, .14, C, bev=b); mb.box(-.20, .20, y0 - .06, y0 + .015, .14, .44, C, bev=B(mb, .015)); mb.box(-.10, .10, y0 - .20, y0 - .05, .16, .30, C, bev=b)
    front(mb, "dc_pallet", 0, .24, y0 + .0158, w=.34) if L < 2 else None
    G_ = "@charcoal"; mb.cyl((0, y0 - .13, .14), (0, y0 - .13, .46), .045, G_, 14, bev=.004); mb.cyl((0, y0 - .13, .46), (0, y0 - .13, .54), .024, ST, 10)
    for s in (-1, 1): mb.cyl((s * .028, y0 - .13, .09), (s * .088, y0 - .13, .09), .09, "@m_black", 18, bev=.006); L == 0 and mb.cyl((s * .0885, y0 - .13, .09), (s * .092, y0 - .13, .09), .045, "@m_white", 12)
    mb.box(-.055, .055, y0 - .185, y0 - .075, .50, .56, G_, bev=b)
    top = Vector((0, y0 - .30, 1.02)); mb.tube([(0, y0 - .13, .53), tuple(top)], .020, C, 8); d = Vector((0, -.17, .49)).normalized()
    P = [top + Vector((x, 0, 0)) + d * z for x, z in ((0, 0), (.09, .035), (.115, .10), (.10, .185), (-.10, .185), (-.115, .10), (-.09, .035))]; mb.tube(bend(P + [P[0]], .02, 2)[:-1], .015, G_, 7, closed=True)
    if L < 2: mb.tube([P[3], P[4]], .019, K, 8); mb.tube([tuple(top + d * .03), tuple(top + d * .125)], .008, G_, 5); mb.tube([tuple(top + d * .125 + Vector((-.04, 0, 0))), tuple(top + d * .125 + Vector((.04, 0, 0)))], .009, "@red", 6)

# ------------------------------------------------------------------------------------------------ strip curtain
def strip_curtain(mb):
    """PVC strips in a door 3.6 x 3.0 m. Everything hangs from the rail at the top."""
    L = mb.lod; r = random.Random(12); w, H = 3.6, 3.0; mb.box(-w / 2, w / 2, -.03, .03, H - .09, H, ZN, bev=B(mb)); mb.box(-w / 2, w / 2, .03, .036, H - .14, H - .05, ST, faces="yYzZ"); n = 19; st = (w - .05) / n
    if L == 0: ring_screws(mb, [((-w / 2 + .10 + i * .20, .036, H - .095), (0, 1, 0)) for i in range(18)], .010, DS)
    for i in range(n):
        x = -w / 2 + .025 + st * (i + .5); wd = st * 1.32; y = .012 if i % 2 else -.012; ph = r.uniform(0, 6.28); am = r.uniform(.008, .028); ln = r.uniform(.02, .05); tw = r.uniform(-.05, .05); q = 1; miss = i == 13
        if miss: ln = 1.35
        nv = (8, 3, 1)[min(L, 2)]; f = lambda u, v: Vector((x + (.5 - u) * wd * (1 if not miss else .96) + .02 * math.sin(ph + v * 2) * (1 - v), y + (1 - v) ** 1.3 * (am * math.sin(ph + (1 - v) * 5.2) + tw * (u - .5)) + .010 * math.cos((u - .5) * 3) * (1 - v), ln + (H - .10 - ln) * v + (0 if not miss else (1 - v) ** 8 * .10 * (u - .5) * 4)))
        mb.grid(2 if L == 0 else 1, nv, f, "dp_pvc", rect=(i * 3 % 4 / 4 + .002, 0, i * 3 % 4 / 4 + .248, (H - ln) / 3), smooth=80, two=False)
    mb.box(-.24, .24, .037, .040, H - .235, H - .015, "@m_yellow", faces="xXYyzZ" if L < 2 else "yY"); front(mb, "dc_strip", 0, H - .225, .0405 if L < 2 else .042, w=.475)
    if True:
        with mb.at((0, -.0365, 0), (0, 0, 180)): mb.box(-.24, .24, 0, .003, H - .235, H - .015, "@m_yellow", faces="xXYyzZ" if L < 2 else "yY"); front(mb, "dc_strip", 0, H - .225, .0035 if L < 2 else .005, w=.475)

# ------------------------------------------------------------------------------------------------ roller conveyor
def conveyor(mb):
    L = mb.lod; b = B(mb); w, h = 3.0, .762; mb.dirt = .2; C = "dp_pm_blue"              # rollers end at h + .018 = 0.78 m: ROLLERS in art/map/dressing.py
    for s in (-1, 1):
        y = s * .41; mb.box(-w / 2, w / 2, y - .025, y + .025, h - .16, h + .02, C, bev=B(mb, .004)); mb.box(-w / 2, w / 2, y - s * .025 - .002, y - s * .025 + .002, h - .12, h - .02, "@m_black", faces="yY") if L == 0 else None
        for x in (-1.15, 1.15): mb.box(x - .03, x + .03, y - .03, y + .03, .04, h - .15, C, bev=b, faces="xXyY"); mb.box(x - .05, x + .05, y - .05, y + .05, 0, .03, K, bev=b); mb.cyl((x, y, .02), (x, y, .06), .012, ST, 6)
        for x in (-1.15, 1.15): L < 2 and mb.tube([(x, y, .30), (x * .55, y, h - .16)], .014, C, 5)
    [mb.box(x - .02, x + .02, -.40, .40, .26, .31, C, faces="xXzZ") for x in (-1.15, 1.15)]
    n = 27 if L < 2 else 0
    for i in range(n):
        x = -w / 2 + .06 + i * (w - .12) / (n - 1); mb.cyl((x, -.384, h - .012), (x, .384, h - .012), .030, ZN, 9 if L == 0 else 7, lo=5, caps=(False, False))
    if L == 2: [mb.quad((x - .032, -.385, h + .016), (x + .032, -.385, h + .016), (x + .032, .385, h + .016), (x - .032, .385, h + .016), ZN) for x in np.linspace(-w / 2 + .06, w / 2 - .06, 27)]; mb.box(.92, 1.12, .435, .505, h - .30, h - .04, "@m_yellow", faces="xXYzZ"); front(mb, "tr_ctrl", 1.02, h - .295, .507, w=.185, h=.25); front(mb, "dc_belt", -.72, h - .125, .437, w=.24, h=.125); front(mb, "hazard_crush", -.48, h - .125, .437, w=.125, h=.125); front(mb, "hazard_stripe", .60, h - .10, .437, w=.7, h=.05)
    mb.quad((w / 2 - .03, -.384, h - .07), (-w / 2 + .03, -.384, h - .07), (-w / 2 + .03, .384, h - .07), (w / 2 - .03, .384, h - .07), "@m_black") if 0 else mb.quad((-w / 2, -.384, h - .075), (w / 2, -.384, h - .075), (w / 2, .384, h - .075), (-w / 2, .384, h - .075), "@m_black"); mb.quad((-w / 2, .384, h - .08), (w / 2, .384, h - .08), (w / 2, -.384, h - .08), (-w / 2, -.384, h - .08), "@m_dgray")
    mb.box(-.35, .05, -.18, .18, .42, .68, CH, bev=B(mb, .015)); mb.cyl((.05, 0, .55), (.40, 0, .55), .10, C, 14, bev=.012); mb.box(-.18, -.10, -.03, .03, .66, h - .08, DS)
    if L < 2:
        front(mb, "dc_belt", -.72, h - .125, .4362, w=.24, h=.125); front(mb, "hazard_crush", -.48, h - .125, .4362, w=.125, h=.125); front(mb, "hazard_stripe", .60, h - .10, .4362, w=.7, h=.05)
        with mb.at((1.02, .435, h - .30)): mb.box(-.10, .10, 0, .07, 0, .26, "@m_yellow", bev=B(mb, .006)); front(mb, "tr_ctrl", 0, .005, .0706, w=.185, h=.25); mb.cyl((0, .07, .075), (0, .10, .075), .012, DS, 8); mb.cyl((0, .095, .075), (0, .115, .075), .026, "@red", 14, bev=.004)
        for x in (-1.36, 1.36): mb.box(x - .025, x + .025, .435, .475, h - .03, h + .035, K, bev=b); mb.cyl((x, .43, h + .015), (x, .425, h + .015), .008, "@glow:led_red", 6)
        mb.tube(spl([(1.02, .44, h - .30), (.96, .42, .40), (.70, .30, .22), (.35, .10, .30), (.22, .04, .45)], 6 if L == 0 else 2), .009, K, 5)
def spl(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n): t = i / n; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [P[-2]]

# ------------------------------------------------------------------------------------------------ dumpster
def dumpster(mb):
    L = mb.lod; b = B(mb, .006); G = "dp_pmw_green"; mb.dirt = .5; w = .86; q5 = random.Random(9)
    P = [(-.52, .16), (.36, .16), (.58, .46), (.62, 1.00), (-.60, 1.28), (-.60, .36)]                          # side outline (y, z)
    for s in (-1, 1):
        mb.poly([(s * w, y, z) for y, z in P], (s, 0, 0), G); mb.poly([(s * (w - .012), y, z) for y, z in P], (-s, 0, 0), "@m_dgray")
        if L < 2: mb.box(min(s * w, s * (w + .075)), max(s * w, s * (w + .075)), -.50, .52, .66, .84, G, bev=b); mb.box(min(s * (w + .010), s * (w + .068)), max(s * (w + .010), s * (w + .068)), .505, .5215, .675, .825, "@m_black", faces="Y"); [mb.box(min(s * w, s * (w + .03)), max(s * w, s * (w + .03)), y - .025, y + .025, .30, (1.20 if y < 0 else 1.05), G, bev=b, faces=("X" if s > 0 else "x") + "yYzZ") for y in (-.42, .40)]
        else: mb.box(min(s * w, s * (w + .075)), max(s * w, s * (w + .075)), -.50, .52, .66, .84, G)
    for (y0, z0), (y1, z1) in zip(P, P[1:] + P[:1]):
        if (y0, z0) == (.62, 1.00): continue
        cut = {(.58, .46): (-w, -.62, -.21, .21, .62, w), (-.60, 1.28): (-w, -.30, .30, w)}.get((y0, z0), (-w, w)); k = per_m(G) * .85          # between the ribs every sheet has its own piece of the paint, so that the rust does not repeat
        for a, c in zip(cut, cut[1:]): u, v = q5.random(), q5.random(); mb.quad((c, y0, z0), (a, y0, z0), (a, y1, z1), (c, y1, z1), G, rect=(u, v, u + (c - a) * k, v + math.hypot(y1 - y0, z1 - z0) * k))
        q = .012; mb.quad((-w + q, y0 * .97, z0 + .012), (w - q, y0 * .97, z0 + .012), (w - q, y1 * .97, z1), (-w + q, y1 * .97, z1), "@m_dgray")
    if L < 2:
        for x in (-.62, -.21, .21, .62):                     # stiffeners on the sloped front
            for (y0, z0), (y1, z1) in (((.58, .46), (.62, .98)),): mb.box(x - .03, x + .03, y0, y0 + .035, z0 + .02, z1, G, bev=b)
        for x in (-.30, .30): mb.box(x - .03, x + .03, -.632, -.60, .38, 1.22, G, bev=b, faces="xXyzZ")
        mb.box(-w, w, .60, .655, .94, 1.01, G, bev=b); mb.box(-w, w, -.635, -.58, 1.22, 1.30, G, bev=b)
        front(mb, "dc_dump_a", -.415, .52, .6166, w=.36, wet=True) if 0 else None
        with mb.at((0, .585, .50), (-4.2, 0, 0)): front(mb, "dc_dump_a", .415, .06, .012, w=.35, wet=True); front(mb, "dc_dump_b", -.415, .10, .012, w=.35, wet=True)
        for s in (-1, 1): mb.box(min(s * w, s * (w + .02)), max(s * w, s * (w + .02)), -.60, .62, 0, 0, G) if 0 else None
    for x in (-.70, .70):
        for y in (-.40, .30): caster(mb, x, y, .075) if L < 2 else mb.box(x - .03, x + .03, y - .07, y + .07, 0, .16, "@m_black")
    # content and lids: one lid shut, the other held open by the bags
    z = lambda y: 1.28 + (y + .60) * (1.00 - 1.28) / 1.22
    mb.quad((-w + .02, .56, .86), (w - .02, .56, .86), (w - .02, -.56, .92), (-w + .02, -.56, .92), "@m_black") if 0 else mb.quad((w - .02, .56, .84), (-w + .02, .56, .84), (-w + .02, -.56, .90), (w - .02, -.56, .90), "@soot" if L == 2 else "@m_black", smooth=1)
    def lid(x0, x1, ang):
        with mb.at((0, -.61, 1.315), (ang - 12.9, 0, 0)):
            n = 7 if L == 0 else 1; ly = 1.30
            f = lambda u, v, o=0.0: Vector((x1 + (x0 - x1) * u, ly * (1 - v), .012 + o + (.035 * math.sin(v * math.pi) if L < 2 else 0)))
            (mb.box(x0, x1, 0, ly, -.035, .014, "@wet:charcoal"), [mb.box(x - .02, x + .02, .06, ly - .08, .014, .055, "@wet:charcoal", faces="xXyYZ") for x in np.linspace(x0 + .12, x1 - .12, 4)]) if L == 2 else (mb.grid(1, 4 if L == 0 else 1, lambda u, v: f(u, v), "@wet:charcoal", smooth=60), mb.grid(1, 4 if L == 0 else 1, lambda u, v: f(1 - u, v, -.012), "@charcoal", smooth=60))
            if L < 2: [mb.box(x - .02, x + .02, .06, ly - .08, .03, .062, "@wet:charcoal", faces="xXyYZ", bev=B(mb, .006)) for x in np.linspace(x0 + .12, x1 - .12, 4)]; mb.box(x0, x1, ly - .015, ly + .01, -.045, .016, "@wet:charcoal", bev=B(mb, .005)); [mb.box(q - .006, q + .006, .02, ly, -.04, .014, "@wet:charcoal", faces="xXz") for q in (x0 + .006, x1 - .006)]
    lid(.015, w + .01, 0); lid(-w - .01, -.015, 21)
    mb.tube([(-w - .02, -.615, 1.315), (w + .02, -.615, 1.315)], .014, DS, 6)
    if L == 2:                                               # from afar: the labels and three lumps of rubbish
        with mb.at((0, .585, .50), (-4.2, 0, 0)): front(mb, "dc_dump_a", .415, .06, .012, w=.35, wet=True); front(mb, "dc_dump_b", -.415, .10, .012, w=.35, wet=True)
        for x, y, rr, c in ((-.565, .22, .27, "dp_bag_black"), (-.215, .28, .25, "dp_bag_white"), (-.44, -.12, .27, "dp_bag_black")):
            with mb.at((x, y, .92)): mb.rev([(rr * .8, 0), (rr, rr * .7), (rr * .5, rr * 1.35), (0, rr * 1.75)], c, 18, lo=6, smooth=80)
        with mb.at((-.12, .42, .96), (28, 8, 20)): mb.box(-.20, .20, -.006, .006, 0, .42, "cardboard", faces="yY")
    if L < 2:
        for i, (x, y, rr) in enumerate(((-.565, .22, .27), (-.215, .28, .25), (-.44, -.12, .30))): bag(mb, (x, y, 1.06 - (.0 if y > 0 else .12)), rr, 20 + i, yaw=i * 70, lim=(-w + .018, w - .018), mat=("dp_bag_black", "dp_bag_white", "dp_bag_black")[i])
        with mb.at((-.12, .42, .96), (28, 8, 20)): mb.box(-.20, .20, -.006, .006, 0, .42, "cardboard")
        with mb.at((-.74, .30, .98), (24, -14, -14)): mb.box(-.10, .10, -.005, .005, 0, .36, "cardboard")

# ------------------------------------------------------------------------------------------------ lamp post
def lamp_post(mb):
    L = mb.lod; b = B(mb, .006); G = "dp_paint_graphite"; mb.dirt = .3; n = 24
    mb.rev([(.300, 0), (.300, .74), (.275, .78), (0, .78)] if L < 2 else [(.30, 0), (.30, .78), (0, .78)], "concrete_rough", n, smooth=40); mb.rev([(.3035, .14), (.3035, .70)], "dp_pmw_yellow", n, smooth=60)
    mb.box(-.17, .17, -.17, .17, .78, .805, DS, bev=b) if L < 2 else None
    if L == 0: [mb.cyl((x, y, .78), (x, y, .875), .012, ZN, 6) or mb.cyl((x, y, .805), (x, y, .830), .024, ZN, 6) for x in (-.135, .135) for y in (-.135, .135)]
    r0, r1 = .085, .060; z0, z1 = .80, 8.30; q = lambda k, h: [(k, k, h), (-k, k, h), (-k, -k, h), (k, -k, h)]
    m = 5 if L == 0 else 1
    for j in range(m):
        a, c = z0 + (z1 - z0) * j / m, z0 + (z1 - z0) * (j + 1) / m; ka, kc = r0 + (r1 - r0) * j / m, r0 + (r1 - r0) * (j + 1) / m; A, C = q(ka, a), q(kc, c)
        for i in range(4): i2 = (i + 1) % 4; mb.quad(A[i], A[i2], C[i2], C[i], G)
    if L < 2:
        for h in (2.86, 3.34): mb.box(-.082, .082, -.114, .114, h - .02, h + .02, ZN, bev=b)          # clamps for the row signs of the map
        mb.box(-.05, .05, .076, .090, .98, 1.22, G, bev=b); front(mb, "dc_plate", 0, 1.30, .0838, w=.085, wet=True); ring_screws(mb, [((x, .090, z), (0, 1, 0)) for x in (-.038, .038) for z in (1.0, 1.2)], .006, ST)
    mb.box(-.075, .075, -.075, .075, 8.22, 8.36, G, bev=b)
    for s in (-1, 1):
        mb.tube(bend([(0, 0, 8.29), (s * .45, 0, 8.33), (s * .74, 0, 8.36)], .2, 3), .036, G, 8 if L == 0 else 5, squash=(1, .8)); x0, x1 = sorted((s * .70, s * 1.20))
        P = [(x0, -.17), (x1, -.13), (x1, .13), (x0, .17)] if s > 0 else [(x0, -.13), (x1, -.17), (x1, .17), (x0, .13)]; mb.extrude(P, 8.325, 8.40, G, bev=B(mb, .015))
        xa, xb = sorted((s * .78, s * 1.17)); mb.quad((xa, .125, 8.3245), (xb, .125, 8.3245), (xb, -.125, 8.3245), (xa, -.125, 8.3245), "dp_strip")
        if L < 2: mb.box(*sorted((s * .75, s * .765)), -.14, .14, 8.315, 8.326, G); [mb.box(x - .003, x + .003, -.12, .12, 8.40, 8.425, G, faces="xXyYZ") for x in np.linspace(x0 + .08, x1 - .10, 9)] if L == 0 else None
    if L < 2: mb.cyl((0, 0, 8.36), (0, 0, 8.44), .035, "@lgray", 10); mb.cyl((0, 0, 8.44), (0, 0, 8.45), .028, K, 10)
T = dict(trailer_box=lambda: pub("trailer_box", trailer_box, (16, 40, 1e9), ao_len=.40, min_ao=.45, sockets={"floor": ((0, -6.0, 1.2), (0, 0, 0))}), forklift=lambda: pub("forklift", forklift), pallet_jack=lambda: pub("pallet_jack", pallet_jack, (7, 16, 1e9)), strip_curtain=lambda: pub("strip_curtain", strip_curtain, (9, 22, 1e9)), conveyor=lambda: pub("conveyor", conveyor, (9, 22, 1e9)),
         dumpster=lambda: pub("dumpster", dumpster, (10, 24, 1e9)), lamp_post=lambda: pub("lamp_post", lamp_post, (14, 34, 1e9), sockets={"light_0": ((-.95, 0, 8.30), (0, 0, 0)), "light_1": ((.95, 0, 8.30), (0, 0, 0))}))
if __name__ == "__main__": run(T)
