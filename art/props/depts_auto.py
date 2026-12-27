"""Auto Care: car_lift, tire_changer, wheel_balancer, engine_hoist, oil_rack, pit_grate, auto_counter, price_board, air_compressor, tire_stack, tire_rack, tool_chest, tuneup_bench, oil_drum.
blender -b --factory-startup -P art/props/depts_auto.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_carlib import *
RED, BLU, GRA, SIL, YEL = "dp_pm_red", "dp_pm_blue", "dp_enamel_graphite", "dp_enamel_silver", "dp_pm_yellow"
ST, DS, ZN, AL, K, CH, RU = "@metal:steel", "@metal:dsteel", "@metal:zinc", "@metal:alu", "@black", "@charcoal", "@metal:rusty"
B = lambda mb, v=.004: v if mb.lod == 0 else 0
def tire(mb, R=.33, W=.21, rr=.215, T="dp_tire", inner=True):
    """Bare tire, axle along Z, resting at z = 0."""
    L = mb.lod; n = (26, 16, 10)[min(L, 2)]; h = W; s = mb.segs; mb.segs = lambda *a, **k: n
    try:
        mb.rev([(R - .012, .012), (R - .001, .034), (R, h / 2), (R - .001, h - .034), (R - .012, h - .012)] if L == 0 else [(R - .008, .012 if L == 1 else .008), (R - .008, h - (.012 if L == 1 else .008))], T, n, rect=(0, .5, 2, 1), smooth=60)
        for a, up in ((0, 0), (1, 1)): p = [(R - (.008 if L else .012), .012), (R - .045, .0), (rr + .022, .002), (rr, .014)] if L < 2 else [(R - .008, .008), (rr, .0)]; p = [(q, h - z) for q, z in p] if up else p[::-1]; mb.rev(p, T, n, rect=(1, .5, 0, 0) if up else (1, 0, 0, .5), smooth=60)
        if inner: mb.rev(([(rr, .014), (rr + .055, .03), (R - .03, h / 2), (rr + .055, h - .03), (rr, h - .014)] if L == 0 else [(rr, .014 * (L == 1)), (R - .05, h / 2), (rr, h - .014 * (L == 1))])[::-1], "@m_black", n, smooth=60)          # the lining, seen from the axle
    finally: mb.segs = s
def wrench(mb, x, y, z, L=.20, yaw=0, up=False, mat=ST):
    """Combination wrench lying flat (or hanging on a wall that faces +Y)."""
    k = L / .2
    with mb.at((x, y, z), (90, 0, 180) if up else (0, 0, 0)), mb.at((0, 0, 0), (0, 0, yaw)):
        mb.box(-.006 * k, .006 * k, -.075 * k, .075 * k, 0, .006 * k, mat, faces="xXyYZ"); mb.cyl((0, -.088 * k, 0), (0, -.088 * k, .008 * k), .015 * k, mat, 9, caps=(False, True))
        for s in (-1, 1): mb.box(s * .005 * k, s * .016 * k, .070 * k, .100 * k, 0, .008 * k, mat, faces="xXyYZ")
        if mb.lod == 0: mb.cyl((0, -.088 * k, .008 * k), (0, -.088 * k, .0084 * k), .008 * k, "@m_black", 6, caps=(False, True)); mb.box(-.012 * k, .012 * k, .066 * k, .076 * k, 0, .008 * k, mat, faces="xXyYZ")
def driver(mb, x, y, z, yaw=0, up=False, c="red", L=.2):
    with mb.at((x, y, z), (90, 0, 180) if up else (0, 0, 0)), mb.at((0, 0, .012), (0, 0, yaw)): mb.cyl((0, .10 * L / .2, 0), (0, .015, 0), .0135, "@" + c, 7, r1=.011); mb.cyl((0, .015, 0), (0, -.10 * L / .2, 0), .0032, ST, 5, caps=(False, True))
def hammer(mb, x, y, z, yaw=0, up=False):
    with mb.at((x, y, z), (90, 0, 180) if up else (0, 0, 0)), mb.at((0, 0, .015), (0, 0, yaw)): mb.tube([(0, -.15, 0), (0, -.02, 0), (0, .13, 0)], .012, "dp_wood_light", 7, squash=(1, .7), caps=True); mb.cyl((-.052, .13, 0), (.045, .13, 0), .015, DS, 9, bev=.002); mb.box(.045, .078, .122, .138, -.004, .004, DS)
def ratchet(mb, x, y, z, yaw=0, up=False):
    with mb.at((x, y, z), (90, 0, 180) if up else (0, 0, 0)), mb.at((0, 0, .012), (0, 0, yaw)): mb.cyl((0, -.10, 0), (0, .06, 0), .0095, ST, 8); mb.cyl((0, .082, -.010), (0, .082, .012), .020, ST, 10); mb.cyl((0, -.10, 0), (0, -.02, 0), .0115, K, 8)
def bottle(mb, x, y, z, yaw=0, name="slick_decision", col=None, cap="red"):
    """Flat oil bottle with its label, one liter."""
    w, h, d = au.pkg_size(name); col = col or "@black"
    with mb.at((x, y, z), (0, 0, yaw)):
        hb = h * .80; mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, hb, col, bev=.010 if mb.lod == 0 else 0, faces="xXyYZ" if mb.lod < 2 else "xXYZ"); r = au.pkg(name, "front"); [mb.quad((s * -w * .46, s * (d / 2 + .0006), .008), (s * w * .46, s * (d / 2 + .0006), .008), (s * w * .46, s * (d / 2 + .0006), hb - .008), (s * -w * .46, s * (d / 2 + .0006), hb - .008), "pkg", rect=r) for s in ((-1, 1) if mb.lod == 0 else (1,))] if False else None
        for s in ((1, -1) if mb.lod == 0 else (1,)): mb.quad((s * w * .46, s * (d / 2 + .0006), .008), (-s * w * .46, s * (d / 2 + .0006), .008), (-s * w * .46, s * (d / 2 + .0006), hb - .008), (s * w * .46, s * (d / 2 + .0006), hb - .008), "pkg", rect=r)
        mb.cyl((-w * .2, 0, hb), (-w * .2, 0, h), .017, "@" + cap, 9, caps=(False, True)) if mb.lod < 2 else None
def jug(mb, x, y, z, yaw=0, col="blue", w=.19, d=.12, h=.29, label="pills_label", cap="yellow"):
    """Five liter can with a handle hole."""
    with mb.at((x, y, z), (0, 0, yaw)):
        mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h * .72, "@" + col, bev=B(mb, .015)); mb.box(-w / 2, -w / 2 + .035, -d * .3, d * .3, h * .70, h * .93, "@" + col, faces="xXyYZ"); mb.box(-w / 2, w * .1, -d * .3, d * .3, h * .90, h, "@" + col, bev=B(mb, .008)); mb.cyl((w * .27, 0, h * .70), (w * .27, 0, h * .92), .024, "@" + cap, 10, caps=(False, True))
        if mb.lod < 2: mb.quad((w * .42, d / 2 + .0008, .03), (-w * .42, d / 2 + .0008, .03), (-w * .42, d / 2 + .0008, h * .62), (w * .42, d / 2 + .0008, h * .62), "pkg", rect=au.pkg("slick_decision", "front"))
def spl(pts, n):
    """Smooth curve through all points."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n): t = i / n; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [P[-2]]
def hose(mb, pts, r=.010, mat=K, seg=7, n=6): mb.tube(spl(pts, n if mb.lod == 0 else 2), r, mat, seg)
def rtag(mb, name, a, z, r, R, turn=False):
    """Round sticker on a tire (axle = Z) at angle a (rad). turn: text runs along the axle."""
    m, q, _ = pic(name); n = (14, 10, 8)[min(mb.lod, 2)]; T = [(0, 0)] + [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    V = []
    for i, (u, v) in enumerate(T): c, h, k = (a + v * r / R, z - u * r, R + .0035) if turn else (a + u * r / R, z + v * r, R + .0035); V.append((k * math.cos(c), k * math.sin(c), h))
    uv = [(q[0] + (q[2] - q[0]) * (.5 + u * .485), q[1] + (q[3] - q[1]) * (.5 + v * .485)) for u, v in T]; F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]; mb.add(V, F, [[uv[i] for i in f] for f in F], m, 60)

# ------------------------------------------------------------------------------------------------ car lift
def car_lift(mb):
    b = B(mb, .006); L = mb.lod; m = BLU; mb.dirt = .25
    for x in (-1.5, 1.5):
        for y in (-2.0, 2.0):
            sg = 1 if x > 0 else -1; mb.box(x - .10, x + .10, y - .10, y + .10, .02, 2.08, m, bev=B(mb, .012), faces="xXyYZ"); mb.box(x - .18, x + .18, y - .16, y + .16, 0, .022, m, bev=b)
            mb.box(x - .112, x + .112, y - .112, y + .112, 2.06, 2.10, K, bev=b)
            if L == 0: ring_screws(mb, [((x + a * .145, y + c * .125, .022), (0, 0, 1)) for a in (-1, 1) for c in (-1, 1)], .014, ZN); [mb.box(x - sg * .1 - sg * .004, x - sg * .1, y - .022, y + .022, .22 + .11 * i, .27 + .11 * i, "@m_black", faces="xX") for i in range(15)]
    for y in (-2.0, 2.0):                                    # cross beams with the runners that hold the tracks
        mb.box(-1.40, 1.40, y - .075, y + .075, 1.36, 1.50, m, bev=b, faces="xXyYzZ"); [mb.box(s * 1.38 - .03, s * 1.38 + .03, y - .13, y + .13, 1.28, 1.58, m, bev=b) for s in (-1, 1)]
        front(mb, "dc_reflect", 0, 1.41, y + .0762, w=2.0, h=.045, wet=True)
        if L == 0: mb.tube([(-1.36, y, 1.34), (1.36, y, 1.34)], .008, ST, 5); [mb.tube([(s * 1.42, y, 1.34), (s * 1.42, y, 2.04)], .007, ST, 5) for s in (-1, 1)]
    for x in (-.80, .80):
        mb.box(x - .25, x + .25, -2.0, 2.0, 1.50, 1.60, m, faces="xXyYz", bev=0); mb.quad((x - .25, -2.0, 1.60), (x + .25, -2.0, 1.60), (x + .25, 2.0, 1.60), (x - .25, 2.0, 1.60), "dp_tread"); [mb.box(x + s * .25 - .012, x + s * .25 + .012, -2.0, 2.0, 1.595, 1.635, m, faces="xXyYZ") for s in (-1, 1)]
        mb.box(x - .24, x + .24, 1.955, 1.985, 1.60, 1.72, YEL, bev=b, faces="xXyYZ")
        if L < 2: mb.quad((x - .24, -2.0, 1.60), (x - .24, -2.42, 1.66) if 0 else (x - .24, -2.05, 1.755), (x + .24, -2.05, 1.755), (x + .24, -2.0, 1.60), "dp_tread", two=True); [mb.box(x + s * .16 - .015, x + s * .16 + .015, -2.10, -2.055, 1.58, 1.76, m, faces="xXyYZ") for s in (-1, 1)]
        if L == 0: [mb.box(x - .23, x + .23, yy - .02, yy + .02, 1.44, 1.50, m, faces="yYz") for yy in np.linspace(-1.6, 1.6, 7)]
    for y in (-.80, .80):                                    # rolling jacks with pads under the car's floor
        mb.box(-.56, .56, y - .13, y + .13, 1.50, 1.60, SIL, bev=b); mb.box(-.30, .30, y - .09, y + .09, 1.60, 1.66, SIL, bev=b); [mb.box(s * .50 - .13, s * .50 + .13, y - .045, y + .045, 1.61, 1.68, SIL, bev=b) for s in (-1, 1)]
        for s in (-1, 1): mb.cyl((s * .50, y, 1.66), (s * .50, y, 1.735), .028, ST, 9); mb.cyl((s * .50, y, 1.735), (s * .50, y, 1.783), .062, K, 14, bev=.006)
        if L == 0: [mb.cyl((s * .56, y - .09, 1.612), (s * .60, y - .09, 1.612), .03, DS, 10) for s in (-1, 1)]; [mb.cyl((s * .56, y + .09, 1.612), (s * .60, y + .09, 1.612), .03, DS, 10) for s in (-1, 1)]
    # power unit and control box on the front left post
    with mb.at((1.5, 2.0, 0)):
        mb.box(-.10, .10, .10, .235, 1.02, 1.36, "@wet:charcoal", bev=b); mb.cyl((0, .17, 1.36), (0, .17, 1.60), .075, "@wet:charcoal", 14, bev=.012); mb.box(-.12, .12, .10, .26, .70, 1.02, K, bev=B(mb, .012)); front(mb, "ui_lift", 0, 1.22, .2362, w=.13, h=.09)
        if L < 2: front(mb, "dc_capacity", 0, 1.055, .2362, w=.16, h=.11, wet=True); front(mb, "dc_warn_lift", 0, 1.72, .1008, w=.15, h=.19, wet=True); mb.cyl((.05, .235, 1.195), (.05, .252, 1.195), .013, "@red", 10); mb.cyl((-.05, .235, 1.195), (-.05, .252, 1.195), .013, "@green", 10); hose(mb, [(-.06, .17, .71), (-.09, .16, .62), (-.15, .12, .60), (-.165, .07, .75), (-.16, .05, 1.10), (-.16, .02, 1.42)], .010)
def pub(name, fn, dist=(9, 22, 1e9), **kw): return publish(name, lods(fn), dist=dist, **kw)

# ------------------------------------------------------------------------------------------------ tire changer
def tire_changer(mb):
    b = B(mb, .010); L = mb.lod; mb.dirt = .25
    mb.box(-.36, .36, -.40, .22, .04, .62, RED, bev=B(mb, .02)); mb.box(-.40, .40, -.46, .26, 0, .05, CH, bev=b); mb.box(-.10, .22, .22, .40, .04, .16, CH, bev=b)
    for i, x in enumerate((-.04, .06, .16)): mb.tube([(x, .28, .10), (x, .42, .11)], .012, DS, 6); mb.box(x - .032, x + .032, .39, .47, .105, .122, K, bev=B(mb, .004))
    mb.cyl((0, .0, .62), (0, .0, .73), .075, DS, 14); mb.cyl((0, 0, .73), (0, 0, .755), .255, SIL, 26, bev=.006)
    for a in (45, 135, 225, 315):
        with mb.at((0, 0, .755), (0, 0, a)): mb.box(.06, .26, -.032, .032, 0, .022, DS, bev=B(mb, .003)); mb.box(.225, .265, -.04, .04, .02, .062, ST, bev=B(mb, .004))
    with mb.at((0, 0, .79)):                                 # a wheel being worked on: the tire half on its rim
        with mb.at((.012, -.006, .025), (4, -5, 0)): tire(mb, .325, .205, .215)
        mb.rev([(.10, .05), (.205, .055), (.215, .03), (.222, .03), (.222, .046), (.208, .07), (.200, .15), (.208, .20), (.222, .222), (.222, .236), (.214, .236), (.205, .222), (.196, .15), (.196, .062), (.10, .058)], ZN, 24, smooth=50) if L < 2 else None; mb.cyl((0, 0, .02), (0, 0, .075), .095, ZN, 18); L == 0 and [mb.cyl((.06 * math.cos(t), .06 * math.sin(t), .075), (.06 * math.cos(t), .06 * math.sin(t), .0755), .010, "@m_black", 6, caps=(False, True)) for t in np.linspace(0, 6.283, 6)[:-1]]
    mb.box(-.09, .09, -.44, -.27, .60, 1.46, RED, bev=B(mb, .015)); mb.box(-.07, .07, -.42, .06, 1.44, 1.56, RED, bev=B(mb, .015)); mb.box(-.036, .036, -.036, .036, 1.12, 1.60, ST, bev=B(mb, .004)); mb.box(-.05, .06, -.05, .05, 1.06, 1.14, ST, bev=B(mb, .012)); mb.cyl((0, 0, 1.56), (0, 0, 1.60), .045, K, 12)
    mb.tube([(.07, -.02, 1.50), (.19, .10, 1.52)], .013, ST, 6); mb.cyl((.19, .10, 1.52), (.22, .13, 1.525), .02, K, 8)
    with mb.at((.36, -.10, .34)):                            # bead breaker: arm and shovel on the side
        mb.tube(bend([(-.02, -.24, .10), (.16, -.24, .10), (.16, .18, .10)], .06, 3), .028, DS, 8); mb.box(.03, .17, .13, .17, -.06, .20, DS, bev=B(mb, .006)); mb.box(-.0, .03, .05, .32, -.18, .22, K, bev=B(mb, .008))
    front(mb, "dc_warn_lift", -.22, .36, .2212, w=.13, h=.165); front(mb, "hazard_crush", -.03, .40, .2212, w=.11, h=.11); front(mb, "torque_logo", .19, .45, .2212, w=.22, h=.066)
    if L < 2:
        with mb.at((.0, -.265, 1.24)): mb.cyl((0, 0, 0), (0, .035, 0), .062, K, 18); disc(mb, "dc_gauge_psi", (0, .0356, 0), .055, (0, 1, 0))
        hose(mb, [(-.09, -.38, 1.0), (-.15, -.40, .96), (-.22, -.42, .74), (-.18, -.44, .52), (-.10, -.44, .45)], .008); hose(mb, [(-.02, -.262, 1.18), (.02, -.24, 1.05), (.10, -.24, .86), (.16, -.28, .66), (.18, -.30, .61)], .007); mb.box(-.34, -.20, -.36, -.20, .62, .70, K, faces="xXyYZ", bev=b); mb.cyl((-.27, -.28, .70), (-.27, -.28, .86), .035, "@cream", 10); mb.cyl((-.27, -.28, .86), (-.27, -.28, .90), .018, "@orange", 8)
    if L == 0: driver(mb, .27, -.12, .625, 30, c="yellow", L=.34); mb.box(.16, .33, -.34, -.18, .62, .628, K)

# ------------------------------------------------------------------------------------------------ wheel balancer
def wheel_balancer(mb):
    b = B(mb, .012); L = mb.lod; mb.dirt = .2
    mb.box(-.10, .50, -.34, .30, .03, .80, SIL, bev=B(mb, .02)); mb.box(-.14, .52, -.36, .34, 0, .04, CH, bev=b)
    mb.box(-.13, .53, -.37, .34, .80, .90, "@charcoal", bev=B(mb, .015), faces="xXyYz"); mb.quad((.53, .34, .8995), (-.13, .34, .8995), (-.13, -.37, .8995), (.53, -.37, .8995), "@charcoal")
    if L < 2:                                                # tray with weights
        for i, (x, y) in enumerate((x, y) for y in (.18, .02) for x in (.42, .28, .14, 0)):
            mb.box(x - .062, x + .062, y - .070, y + .070, .9005, .903, "@m_black", faces="Z")
            if L == 0: r = random.Random(i); [mb.box(x + q[0] - .012, x + q[0] + .012, y + q[1] - .006, y + q[1] + .006, .903, .912, ZN, faces="xXyYZ") for q in [(r.uniform(-.045, .045), r.uniform(-.05, .05)) for _ in range(6)]]
    mb.box(.08, .16, -.35, -.27, .88, 1.10, SIL, bev=b)
    with mb.at((.20, -.26, 1.10), (-14, 0, 0)):
        mb.box(-.26, .26, -.09, .02, 0, .30, CH, bev=B(mb, .015)); mb.quad((.24, .0215, .02), (-.24, .0215, .02), (-.24, .0215, .28), (.24, .0215, .28), "@m_black") if L < 2 else None; front(mb, "ui_tune", .06, .04, .0222, w=.33, h=.21)
        if L == 0: [mb.box(-.215 - .015, -.215 + .015, .02, .027, .05 + i * .06, .08 + i * .06, "@" + c, faces="xXYzZ") for i, c in enumerate(("red", "gray", "gray", "green"))]
    mb.cyl((-.10, -.02, .62), (-.44, -.02, .62), .022, ST, 12)   # spindle with the wheel, guard above it
    with mb.at((-.30, -.02, .62), (0, 0, 90)): wheel(mb, "a", .315, .205, False, back=True)
    mb.cyl((-.42, -.02, .62), (-.455, -.02, .62), .055, K, 10); L == 0 and [mb.cyl((-.44, -.02 + .05 * math.cos(t), .62 + .05 * math.sin(t)), (-.44, -.02 + .085 * math.cos(t), .62 + .085 * math.sin(t)), .009, K, 6) for t in (.4, 2.5, 4.6)]
    n = 15 if L == 0 else 6; A = np.radians(np.linspace(48, 196, n)); cy, cz = -.03, .62       # hood over the wheel: a bent shell with a rolled lip
    P = [(-.115, .335), (-.125, .385), (-.150, .402), (-.430, .402), (-.462, .392), (-.470, .362)] if L == 0 else [(-.12, .335), (-.13, .402), (-.45, .402), (-.47, .362)]
    pt = lambda x, q, t: (x, cy - q * math.cos(t), cz + q * math.sin(t))
    V = [pt(x, q, t) for t in A for x, q in P]; m = len(P); F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]; mb.add(V, F, [[(0, 0)] * 4] * len(F), CH, 50); mb.add([(x + (.004 if j == 0 else -.004 if j == m - 1 else 0) * 0, y, z) for j, (x, y, z) in enumerate(pt(x, q - .006, t) for t in A for x, q in P)], [f[::-1] for f in F], [[(0, 0)] * 4] * len(F), "@m_black", 50)
    mb.tube(bend([(-.29, -.03, 1.020), (-.29, -.03, 1.10), (-.29, -.20, 1.10), (-.08, -.38, 1.04), (.12, -.325, .95)], .05, 4), .018, ST, 8); mb.box(-.34, -.24, -.075, .015, 1.010, 1.031, CH, bev=b)          # handle: stands on a plate on the hood, ends in the column
    front(mb, "torque_logo", .20, .66, .3012, w=.26, h=.078); front(mb, "hazard_crush", .40, .50, .3012, w=.10, h=.10)
    if L < 2: mb.box(-.06, .46, .30, .306, .10, .44, SIL, faces="xXYzZ"); mb.box(.14, .26, .306, .325, .39, .41, ST, bev=B(mb, .003))

# ------------------------------------------------------------------------------------------------ engine hoist with an engine
def engine(mb):
    """Four in line, hanging: block, head, pulleys, manifold. Origin = lifting eye."""
    L = mb.lod; b = B(mb, .012); G = RU; mb.box(-.13, .13, -.24, .24, -.50, -.22, "@metal:dzinc", bev=b); mb.box(-.10, .10, -.22, .22, -.60, -.49, CH, bev=B(mb, .02)); mb.box(-.105, .125, -.235, .235, -.22, -.10, AL, bev=b); mb.box(-.085, .105, -.225, .225, -.10, -.055, RED, bev=B(mb, .015)); mb.cyl((.01, .10, -.055), (.01, .10, -.035), .03, K, 10)
    for x, z, r in ((0, -.44, .075), (-.06, -.28, .05), (.075, -.25, .045)): mb.cyl((x, .24, z), (x, .275, z), r, DS, 14, bev=.004); mb.cyl((x, .275, z), (x, .28, z), r * .4, K, 8)
    if L < 2:
        mb.tube(bend([(.075, .262, -.44), (.12, .262, -.25), (.07, .262, -.205), (-.06, .262, -.225), (-.115, .262, -.28), (-.075, .262, -.44), (0, .262, -.52)], .04, 3), .010, K, 5, closed=True)
        for y in (-.17, -.06, .06, .17): mb.tube(bend([(.12, y, -.17), (.19, y, -.17), (.215, y * .75, -.24), (.215, y * .3, -.33)], .04, 2), .021, G, 7); mb.tube(bend([(-.10, y, -.16), (-.19, y, -.13), (-.22, y, -.19)], .04, 2), .020, AL, 7)
        mb.box(-.26, -.19, -.21, .21, -.24, -.17, AL, bev=b); mb.tube([(.215, 0, -.30), (.215, 0, -.50)], .03, G, 8); mb.cyl((.13, -.12, -.40), (.20, -.12, -.40), .04, "@orange", 12); mb.cyl((-.13, .05, -.36), (-.22, .05, -.36), .055, DS, 12)
        for y in (-.17, -.06, .06, .17): mb.cyl((0, y, -.055), (0, y, -.03), .012, K, 7); mb.tube(bend([(0, y, -.03), (-.05, y, .0), (-.10, y * .6, -.06), (-.14, -.12, -.12)], .03, 2), .0045, "@red" if 0 else K, 4)
    else: [mb.tube([(.12, y, -.17), (.205, y * .9, -.19), (.215, y * .3, -.33)], .024, G, 10) for y in (-.17, -.06, .06, .17)]; mb.tube([(.215, 0, -.30), (.215, 0, -.50)], .03, G, 12); mb.box(-.26, -.19, -.21, .21, -.24, -.17, AL, faces="xXyYzZ"); mb.box(-.22, -.10, -.19, .19, -.178, -.142, AL, faces="yYzZ")
    for y in (-.20, .20): mb.box(-.02, .02, y - .008, y + .008, -.10, -.03, DS); mb.tube([(0, y, -.04), (0, y * .06, .22)], .009, ST, 5, lo=4)
def engine_hoist(mb):
    L = mb.lod; b = B(mb, .008); mb.dirt = .3; C = RED
    for s in (-1, 1): mb.box(s * .42 - .035, s * .42 + .035, -.62, .72, .10, .17, C, bev=b); caster(mb, s * .42, .66, .045); caster(mb, s * .48, -.62, .06)
    mb.box(-.52, .52, -.66, -.56, .10, .18, C, bev=b); mb.box(-.055, .055, -.63, -.52, .16, 1.44, C, bev=b); [mb.tube([(s * .40, -.60, .17), (s * .05, -.575, .92)], .024, C, 7) for s in (-1, 1)]
    a0, a1 = Vector((0, -.575, 1.42)), Vector((0, .46, 1.72)); d = (a1 - a0).normalized(); ang = math.degrees(math.atan2(a1.z - a0.z, a1.y - a0.y))
    with mb.at(tuple(a0), (ang, 0, 0)):
        ln = (a1 - a0).length; mb.box(-.042, .042, -.10, ln * .72, -.045, .045, C, bev=b); mb.box(-.030, .030, ln * .60, ln, -.032, .032, "@metal:zinc", bev=b); mb.cyl((-.06, 0, 0), (.06, 0, 0), .018, ZN, 9); mb.cyl((-.052, ln * .69, 0), (.052, ln * .69, 0), .012, ZN, 8)
        if L < 2: [front(mb, "hazard_heavy", 0, 0, 0, w=.08, h=.08) for _ in ()]
    j0, j1 = Vector((0, -.50, .62)), Vector((0, -.10, 1.50)); jm = j0.lerp(j1, .58); mb.cyl(j0, jm, .042, "@wet:blue" if 0 else K, 12); mb.cyl(jm, j1, .020, ST, 10); mb.box(-.05, .05, -.54, -.46, .58, .65, C, bev=b); mb.tube([(.05, -.47, .74), (.16, -.40, .78), (.34, -.30, 1.02)], .011, ST, 6)
    e = (0, .44, 1.40); mb.tube([(0, .455, 1.70), (0, .455, 1.62)], .012, ST, 5); mb.tube(bend([(0, .455, 1.63), (.035, .455, 1.60), (.03, .455, 1.545), (-.02, .455, 1.54), (-.035, .455, 1.575)], .02, 3), .011, DS, 7)
    with mb.at((0, .455, 1.36), (0, 0, 14)): engine(mb)
    if L == 0:
        for i in range(7): mb.tube([(0 + (.014 if i % 2 else 0), .455 + (0 if i % 2 else .014), 1.70 - i * .0), (0, .455, 1.70)], .003, ST, 4) if 0 else None
        with mb.at((-.0558, 0, 0), (0, 0, 90)): front(mb, "hazard_heavy", -.575, 1.10, 0, w=.095, h=.095); 
        with mb.at((.0558, 0, 0), (0, 0, -90)): front(mb, "hazard_heavy", .575, 1.10, 0, w=.095, h=.095)

# ------------------------------------------------------------------------------------------------ oil rack
def drum(mb, col="dp_pm_blue", R=.285, H=.88, label=True):
    n = 28; mb.rev([(R - .012, 0), (R, .006), (R, .03), (R - .008, .04), (R - .008, .27), (R + .004, .285), (R + .004, .305), (R - .008, .32), (R - .008, .56), (R + .004, .575), (R + .004, .595), (R - .008, .61), (R - .008, H - .04), (R, H - .03), (R, H - .006), (R - .012, H), (R - .022, H - .022), (0, H - .022)] if mb.lod == 0 else [(R, 0), (R - .004, .27), (R + .005, .288), (R + .005, .302), (R - .004, .32), (R - .004, .56), (R + .005, .578), (R + .005, .592), (R - .004, .61), (R, H), (R - .02, H - .02), (0, H - .02)] if mb.lod == 1 else [(R, 0), (R, H), (R - .02, H - .02), (0, H - .02)], col, n, smooth=50)
    if mb.lod < 2: mb.cyl((R * .62, 0, H - .022), (R * .62, 0, H - .004), .036, ZN, 12); mb.cyl((-R * .66, 0, H - .022), (-R * .66, 0, H - .008), .022, ZN, 10)
    if label:                                                # printed label bent round the front
        m, r, s = pic("drum_label"); w = 1.25; ns, q = ((8, R - .0065), (4, R + .0045), (2, R + .0155))[min(mb.lod, 2)]; mb.grid(ns, 1, lambda u, v: (q * math.sin(w / 2 - w * u), q * math.cos(w / 2 - w * u), .33 + .215 * v), m, rect=r, smooth=80)
def oil_drum(mb): mb.dirt = .35; drum(mb, "dp_pm_blue")
def oil_rack(mb):
    L = mb.lod; b = B(mb); mb.dirt = .15; w, d = 1.6, .56; r = random.Random(2)
    for x in (-w / 2 + .02, w / 2 - .02):
        for y in (-d / 2 + .02, d / 2 - .02): mb.box(x - .02, x + .02, y - .02, y + .02, 0, 1.88, "@rack_g" if 0 else GRA, faces="xXyYZ")
    Z = (.86, 1.24, 1.60)
    for z in Z: mb.box(-w / 2, w / 2, -d / 2, d / 2, z - .035, z, GRA, bev=b); front(mb, "shelf_strip_" + "abc"[Z.index(z)], 0, z - .034, d / 2 + .001, w=1.22, h=.032)
    mb.quad((-w / 2 + .02, -d / 2 + .018, .86), (w / 2 - .02, -d / 2 + .018, .86), (w / 2 - .02, -d / 2 + .018, 1.88), (-w / 2 + .02, -d / 2 + .018, 1.88), GRA); mb.quad((w / 2 - .02, -d / 2 + .02, .86), (-w / 2 + .02, -d / 2 + .02, .86), (-w / 2 + .02, -d / 2 + .02, 1.88), (w / 2 - .02, -d / 2 + .02, 1.88), GRA)
    for x, c in ((-.46, "dp_pm_red"), (.18, "dp_pm_blue")):   # two barrels below, one with a hand pump
        with mb.at((x, -.0, 0)): drum(mb, c, .27, .80)
    if L < 2: mb.cyl((.35, 0, .78), (.35, 0, .82), .03, DS, 8); hose(mb, [(.35, 0, .83), (.42, .06, .80), (.52, .20, .52), (.50, .27, .16), (.42, .29, .10), (.35, .29, .20), (.34, .285, .34)], .009)
    if L < 2:
        x = -.70
        while x < .72: r.random() < .86 and bottle(mb, x, .17 + r.uniform(-.015, .01), Z[0], r.uniform(-6, 6), cap=("red", "yellow", "red")[int(x * 7) % 3]); r.random() < .9 and bottle(mb, x + .02, .06, Z[0], r.uniform(-5, 5)); x += .122
        x = -.66
        for i, c in enumerate(("blue", "blue", "green", "black", "black", "red")): i != 4 and jug(mb, x, .06, Z[1], r.uniform(-7, 7), c, cap=("yellow", "red")[i % 2]); x += .235
        x = -.64
        for i in range(5): i != 2 and cardboard_box(mb, x + (i == 3) * .03, .02, Z[2], .28, .34, .22, r.uniform(-5, 5)); x += .315
    else:
        x = -.70; q = au.pkg("slick_decision", "front")
        while x < .72:
            if r.random() < .86: y = .17 + r.uniform(-.015, .01) + .03; r.uniform(-6, 6); mb.quad((x + .042, y, Z[0] + .02), (x - .042, y, Z[0] + .02), (x - .042, y, Z[0] + .135), (x + .042, y, Z[0] + .135), "pkg", rect=q); mb.box(x - .045, x + .045, y - .06, y - .001, Z[0], Z[0] + .17, K, faces="xXyYZ")
            if r.random() < .9: r.uniform(-5, 5)
            x += .122
        mb.box(-.72, .72, .02, .09, Z[0], Z[0] + .17, K, faces="xXyYZ"); x = -.66
        for i, c in enumerate(("blue", "blue", "green", "black", "black", "red")):
            if i != 4: r.uniform(-7, 7); mb.box(x - .095, x + .095, 0, .12, Z[1], Z[1] + .22, "@" + c, faces="xXyYZ"); mb.quad((x + .08, .121, Z[1] + .03), (x - .08, .121, Z[1] + .03), (x - .08, .121, Z[1] + .18), (x + .08, .121, Z[1] + .18), "pkg", rect=q)
            x += .235
        x = -.64
        for i in range(5):
            if i != 2: mb.box(x + (i == 3) * .03 - .14, x + (i == 3) * .03 + .14, -.15, .19, Z[2], Z[2] + .22, "cardboard", faces="xXyYZ")
            x += .315

def pit_grate(mb):
    L = mb.lod; mb.dirt = .35; X, Y, h = .5, 2.0, .055; M = "@metal:dzinc"
    for s in (-1, 1): mb.box(s * X - .012, s * X + .012, -Y, Y, 0, h, M, faces="xXZ"); mb.box(-X, X, s * Y - .012, s * Y + .012, 0, h, M, faces="yYZ")
    if L < 2:
        n = 24 if L == 0 else 12
        for x in np.linspace(-X, X, n + 1)[1:-1]: mb.box(x - .003 * (1 + L), x + .003 * (1 + L), -Y, Y, .006, h, M, faces="xXZ")
        if L == 0: [mb.box(-X, X, y - .004, y + .004, h - .012, h - .001, M, faces="yYZ") for y in np.linspace(-Y, Y, 38)[1:-1]]
        [mb.box(-X, X, y - .012, y + .012, 0, h + .002, M, faces="yYZ") for y in (-1.0, 0, 1.0)]
        if L == 0: [mb.tube(bend([(s * .22 - .06, y, h - .004), (s * .22 - .05, y, h + .004), (s * .22 + .05, y, h + .004), (s * .22 + .06, y, h - .004)], .01, 1), .006, ST, 5) for s in (-1, 1) for y in (-1.9, 1.9)]
    else: mb.quad((-X, -Y, h - .004), (X, -Y, h - .004), (X, Y, h - .004), (-X, Y, h - .004), "@m_black"); [mb.box(x - .02, x + .02, -Y, Y, h - .01, h, M, faces="Z") for x in np.linspace(-X, X, 7)[1:-1]]

def price_board(mb):
    b = B(mb, .003); w, h = 2.40, 1.20; mb.box(-w / 2 + .003, w / 2 - .003, .002, .028, .003, h - .003, "@white", faces="xXyzZ"); framed(mb, -w / 2 + .015, w / 2 - .015, .0282, .015, h - .015, "lot", au.lot("price_board"))
    for z0, z1 in ((0, .022), (h - .022, h)): mb.box(-w / 2, w / 2, -.0, .042, z0, z1, AL, bev=b)
    for x0, x1 in ((-w / 2, -w / 2 + .022), (w / 2 - .022, w / 2)): mb.box(x0, x1, 0, .042, .02, h - .02, AL, faces="xXYy")
    if mb.lod < 2: [mb.box(x - .012, x + .012, .0, .012, h, h + .05, ST) for x in (-.9, .9)]

def auto_counter(mb):
    """Counter of Auto Care; the clerk stands at -Y."""
    L = mb.lod; b = B(mb, .004); w, d, h = 1.8, .62, 1.02; mb.box(-w / 2 + .03, w / 2 - .03, -d / 2 + .02, d / 2 - .02, .10, h - .04, GRA, faces="xXY"); mb.box(-w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .06, 0, .10, "@kick", faces="xXyY"); [mb.box(s * (w / 2 - .03), s * (w / 2 - .048), -d / 2 + .02, -d / 2 + .10, .10, h - .04, GRA, faces="y" + "Xx"[s > 0]) for s in (-1, 1)]; mb.box(-w / 2 + .048, w / 2 - .048, -d / 2 + .02, -d / 2 + .10, .085, .10, GRA, faces="yZ")
    mb.box(-w / 2, w / 2, -d / 2 - .03, d / 2 + .05, h - .04, h, "dp_wood_gray", bev=b); mb.box(-w / 2 + .028, w / 2 - .028, d / 2 - .021, d / 2 - .010, .14, h - .06, "dp_tread", faces="xXYzZ"); mb.box(-w / 2 + .026, w / 2 - .026, d / 2 - .012, d / 2 - .004, .74, .80, "@tag" if 0 else "@orange", faces="xXYzZ"); mb.box(-w / 2 + .026, w / 2 - .026, d / 2 - .012, d / 2 - .005, .80, .84, "@evergreen", faces="xXYzZ")
    mb.quad((-w / 2 + .03, -d / 2 + .10, .10), (w / 2 - .03, -d / 2 + .10, .10), (w / 2 - .03, -d / 2 + .10, h - .04), (-w / 2 + .03, -d / 2 + .10, h - .04), "@m_dgray"); mb.box(-w / 2 + .03, w / 2 - .03, -d / 2 + .02, d / 2 - .1, .50, .52, GRA, faces="yzZ")
    front(mb, "tire_ad", -.42, .13, d / 2 - .0085, w=.38, h=.57); front(mb, "dc_oilchange", .36, .24, d / 2 - .0085, w=.62, h=.38)
    if L == 2: mb.box(-.88, -.74, .10, .26, h, h + .11, "@cream", faces="xXyYZ"); mb.quad((.53, .19, h + .002), (.31, .19, h + .002), (.31, -.09, h + .002), (.53, -.09, h + .002), "@m_white")
    with mb.at((-.48, -.02, h)):                             # register screen, keyboard, card reader
        mb.box(-.10, .10, -.08, .08, 0, .015, K, bev=b); mb.box(-.02, .02, -.02, .02, .01, .14, K, faces="xXyY")
        with mb.at((0, 0, .12), (-10, 0, 180)): mb.box(-.20, .20, -.02, .015, 0, .27, K, bev=B(mb, .006)); mb.quad((.185, .0155, .015), (-.185, .0155, .015), (-.185, .0155, .255), (.185, .0155, .255), "screen_register")
        if L < 2: front(mb, "dc_oilchange", 0, .13, .0385, w=.20, h=.12) if 0 else None; mb.box(-.16, .16, -.30, -.17, .0, .018, K); m, R, _ = pic("tr_kb"); mb.quad((-.155, -.295, .0185), (.155, -.295, .0185), (.155, -.175, .0185), (-.155, -.175, .0185), m, rect=(R[0], R[1], R[2], R[1] + (R[3] - R[1]) * .9))
    if L < 2:
        with mb.at((.10, .16, h), (0, 0, 8)): mb.box(-.045, .045, -.08, .08, 0, .035, CH, bev=b); flatpic(mb, "ui_card", 0, .03, .0355, w=.07); flatpic(mb, "tr_cardpad", 0, -.035, .0356, w=.045, h=.07)
        flatpic(mb, "dc_paper", .42, .05, h + .001, w=.21, h=.28, rot=9); flatpic(mb, "dc_paper", .47, .02, h + .002, w=.21, h=.28, rot=-7); mb.cyl((.36, .12, h + .006), (.47, .17, h + .006), .0045, "@blue", 6)
        mb.cyl((.74, .18, h), (.74, .18, h + .012), .042, K, 14); mb.rev([(.038, h + .012), (.034, h + .034), (.018, h + .046), (0, h + .048)], "@metal:gold", 14) if 0 else None
        with mb.at((.74, .18, h)): mb.rev([(.038, .012), (.034, .034), (.018, .046), (0, .048)], ST, 14, smooth=60); mb.cyl((0, 0, .046), (0, 0, .058), .006, ST, 6)
        with mb.at((.68, -.14, h)): mb.rev([(.030, 0), (.036, .09), (.034, .09), (.028, .02), (0, .02)], "@white", 14, smooth=50); mb.tube(bend([(.034, 0, .07), (.062, 0, .068), (.058, 0, .028), (.032, 0, .025)], .015, 2), .005, "@white", 5)
        for i, c in enumerate(("red", "blue", "yellow", "green", "black")): x = .02 + i * .05; mb.box(x - .012, x + .012, -.20, -.194, h - .0 + .02, h + .03, ST) if 0 else None
        mb.box(-.88, -.74, .10, .26, h, h + .11, "@cream", bev=b); front(mb, "battery_label", -.81, h + .03, .2606, w=.12, h=.05)
    if L == 0: wrench(mb, .20, -.10, h + .001, .22, 70); wrench(mb, .24, -.16, h + .001, .17, 95)

# ------------------------------------------------------------------------------------------------ compressor
def air_compressor(mb):
    L = mb.lod; b = B(mb, .006); mb.dirt = .25; R, zc = .23, .40; C = "dp_enamel_red"
    with mb.at((0, 0, zc), (0, 90, 0)): mb.rev([(0, -.58), (.10, -.565), (.18, -.53), (R, -.45), (R, .45), (.18, .53), (.10, .565), (0, .58)], C, 26, smooth=60); L == 0 and [mb.rev([(R + .001, z - .008), (R + .004, z), (R + .001, z + .008)], C, 26, smooth=60) for z in (-.45, 0, .45)]
    for s in (-1, 1): mb.box(s * .40 - .02, s * .40 + .02, -.19, .19, .02, .22, GRA, bev=b); [mb.cyl((s * .40, y, 0), (s * .40, y, .03), .035, K, 10) for y in (-.16, .16)]
    mb.box(-.46, .46, -.17, .17, .62, .64, GRA, bev=b); [mb.box(s * .30 - .02, s * .30 + .02, -.12, .12, .58, .62, GRA, faces="xXyY") for s in (-1, 1)]
    with mb.at((-.24, 0, .64)):                              # motor
        mb.cyl((-.17, 0, .125), (.17, 0, .125), .11, "@wet:charcoal", 18, bev=.012); L == 0 and [mb.box(-.14, .14, .108 * math.cos(t) - .003, .108 * math.cos(t) + .003, .125 + .108 * math.sin(t) - .003, .125 + .125 * math.sin(t), "@wet:charcoal", faces="yYZz") for t in np.radians(np.arange(20, 170, 15))]; mb.box(-.10, .10, -.10, .10, 0, .03, DS); mb.box(-.06, .06, .09, .16, .13, .21, K, bev=b)
    with mb.at((.22, -.02, .64)):                            # pump: crank case, two finned cylinders, filters
        mb.box(-.10, .10, -.10, .10, 0, .17, DS, bev=B(mb, .015))
        for x in (-.055, .055):
            mb.cyl((x, 0, .17), (x, 0, .33), .042, AL, 12); L == 0 and [mb.box(x - .053, x + .053, -.06, .06, .185 + i * .022, .192 + i * .022, AL) for i in range(7)]; L == 1 and mb.box(x - .053, x + .053, -.06, .06, .18, .33, AL); mb.box(x - .05, x + .05, -.058, .058, .335, .37, AL, bev=b); mb.cyl((x, .058, .352), (x, .115, .352), .028, K, 10)
        mb.tube(bend([(.055, -.05, .355), (.055, -.13, .355), (.0, -.15, .20), (-.05, -.15, -.02)], .05, 3), .011, "@metal:copper", 7); mb.tube(bend([(-.055, -.05, .355), (-.055, -.10, .355), (.055, -.10, .355), (.055, -.05, .355)], .03, 2), .009, "@metal:copper", 6)
    # belt guard in front of the pulleys
    P = [(-.36, .70), (-.36, .84), (-.28, .90), (.14, 1.02), (.30, 1.02), (.38, .92), (.38, .76), (.30, .68)]; y = .20
    mb.box(-.02, .02, .10, .19, .64, .70, DS) if L < 2 else None
    for (x0, z0), (x1, z1) in zip(P, P[1:] + P[:1]): mb.quad((x0, y + .035, z0), (x0, y - .035, z0), (x1, y - .035, z1), (x1, y + .035, z1), "@safety", two=True)
    mb.poly([(x, y + .035, z) for x, z in P], (0, 1, 0), "dp_mesh", k=None); mb.poly([(x, y - .035, z) for x, z in P], (0, -1, 0), "@safety")
    mb.cyl((.22, y - .01, .83), (.22, y + .015, .83), .13, DS, 26); mb.cyl((-.24, y - .01, .77), (-.24, y + .015, .77), .05, DS, 18)
    with mb.at((.02, .215, .52)): mb.box(-.06, .06, -.03, .02, 0, .08, K, bev=b) if 0 else None
    mb.box(-.10, .06, .08, .20, .60, .70, K, bev=b) if 0 else None
    front(mb, "torque_logo", .215, .37, R + .0015, w=.30, h=.09)
    with mb.at((.50, 0, .0)): hose(mb, [(-1.10, .11, .66), (-1.135, .13, .60), (-1.13, .20, .25), (-1.09, .25, .030), (-.95, .29, .010), (-.55, .27, .010), (-.18, .28, .010), (.02, .20, .010), (-.06, .12, .010), (-.30, .16, .010)], .009, "@orange", n=5)
    if L < 2:                                                # pressure switch, gauge, valve, hose reel
        mb.cyl((-.50, .10, .56), (-.50, .10, .74), .012, "@metal:brass", 8); mb.box(-.555, -.445, .06, .16, .74, .86, K, bev=b); mb.cyl((-.50, .16, .69), (-.50, .19, .69), .034, K, 14); disc(mb, "dc_gauge_psi", (-.50, .1905, .69), .030, (0, 1, 0)); mb.cyl((-.555, .11, .66), (-.60, .11, .66), .013, "@metal:brass", 8); mb.box(-.62, -.60, .09, .13, .63, .70, "@red", bev=B(mb, .003))
        front(mb, "hazard_crush", .30, .75, y + .037, w=.08, h=.08)
        mb.tube(bend([(.52, -.20, .64), (.60, -.20, .80), (.60, .20, .80), (.52, .20, .64)], .05, 3), .014, GRA, 7)

# ------------------------------------------------------------------------------------------------ tires
def tire_stack(mb):
    r = random.Random(4); z = 0; mb.dirt = .2; at = []
    for i in range(5):
        at.append((r.uniform(-.022, .022), r.uniform(-.022, .022), z))
        with mb.at(at[i], (0, 0, r.uniform(0, 360))): tire(mb, .33, .215, .205, inner=mb.lod == 0 or (mb.lod == 1 and i == 4))
        z += .2155
    if mb.lod:                                               # from afar the hole is closed: a dark floor in the top tire
        with mb.at(at[4]): mb.poly([(.212 * math.cos(math.tau * k / 12), .212 * math.sin(math.tau * k / 12), .008 if mb.lod == 1 else .10) for k in range(12)], (0, 0, 1), "@soot"); mb.lod == 2 and mb.rev([(.205, .195), (.205, .10)], "@soot", 30)
    for a, i in ((72, 2), (118, 1), (100, 3), (300, 2), (250, 3), (200, 1)):
        with mb.at(at[i]): rtag(mb, "tire_label", math.radians(a), .108, .068, .331)
def tire_rack(mb):
    L = mb.lod; b = B(mb); mb.dirt = .1; w = 2.4; r = random.Random(9); rt = random.Random(30); F = BLU
    for x in (-w / 2 + .025, w / 2 - .025):
        for y in (-.255, .255): mb.box(x - .025, x + .025, y - .025, y + .025, 0, 2.18, F, faces="xXyYZ", bev=b)
        [mb.box(x - .015, x + .015, -.23, .23, z, z + .03, F, faces="xXzZ") for z in (.05, 1.0, 2.12)]; L == 0 and [mb.tube([(x, -.24, z), (x, .24, z + .55)], .010, F, 5) for z in (.12, 1.1)]
    mb.box(-w / 2 + .05, w / 2 - .05, .24, .27, 2.13, 2.17, F, bev=b, faces="yYzZ"); mb.box(-w / 2 + .05, w / 2 - .05, -.27, -.24, 2.13, 2.17, F, bev=b, faces="yYzZ")
    for z in (.10, .815, 1.53):
        for y in (-.205, .205): mb.box(-w / 2 + .03, w / 2 - .03, y - .02, y + .02, z - .03, z + .02, F, faces="yYzZ", bev=0)
        n = 10; miss = {.10: (), .815: (6,), 1.53: (2, 3)}[z]
        if L > 1:                                            # the darkness between the tires
            cut = [-1, *miss, n]; K = [(.311 * math.sin(math.tau * j / 12), z + .295 + .311 * math.cos(math.tau * j / 12)) for j in range(12)]
            for a, c in zip(cut, cut[1:]):
                x0, x1 = -w / 2 + .128 + (a + 1) * .238, -w / 2 + .128 + (c - 1) * .238; c - a > 2 and [mb.quad((x1, *K[j]), (x0, *K[j]), (x0, *K[j - 1]), (x1, *K[j - 1]), "@soot") for j in range(12)]
        for i in range(n):
            tg, ta = rt.random(), rt.uniform(2, 24)
            if i in miss: continue
            x = -w / 2 + .128 + i * .238
            if L > 1:                                        # far away: treads, closed ends, darkness between them
                nn = 12; O = lambda q: [(q * math.sin(math.tau * j / nn), z + .295 + q * math.cos(math.tau * j / nn)) for j in range(nn)]; P, H_ = O(.327), O(.215); mb.add([(x + e, *p) for p in P for e in (.098, -.098)], [(2 * j, 2 * j + 1, 2 * j - 1, 2 * j - 2) if j else (0, 1, 2 * nn - 1, 2 * nn - 2) for j in range(nn)], [[(j / 6, 1), (j / 6, .5), ((j - 1) / 6, .5), ((j - 1) / 6, 1)] for j in range(nn)], "dp_tire", 60)
                for s in (-1, 1):
                    if (i + s) in miss or not 0 <= i + s < n:
                        for j in range(nn): a, c, e, g = P[j], P[j - 1], H_[j - 1], H_[j]; mb.quad(*[(x + s * .098, *q) for q in ((a, c, e, g) if s > 0 else (c, a, g, e))], "dp_tire", rect=(.02, .30, .10, .46))
                        mb.poly([(x + s * .097, *q) for q in H_], (s, 0, 0), "@soot")
                if tg < .72:
                    with mb.at((x, 0, z + .295)), mb.at((0, 0, 0), (0, 90, 0)): rtag(mb, "tire_label", math.radians(90 + ta), 0, .062, .327, turn=True)
                continue
            y = r.uniform(-.008, .012); lean = r.uniform(-1.5, 1.5) + (8 if z > 1.5 and i == 4 else 0) - (7 if z == .815 and i == 5 else 0); open_end = i in (0, n - 1) or i - 1 in miss or i + 1 in miss
            with mb.at((x, y, z + .295 - abs(lean) * .001), (0, 0, lean)), mb.at((0, 0, 0), (0, 90, 0)):
                L0 = mb.lod; mb.lod = min(L0 + 1, 2)
                with mb.at((0, 0, -.107), (0, 0, r.uniform(0, 360))): tire(mb, .325, .215, .205, inner=L0 == 0 or open_end)
                if L0 == 1: [mb.poly([(.212 * math.cos(math.tau * k / 10), .212 * math.sin(math.tau * k / 10), -s * .099) for k in range(10)], (0, 0, s), "@m_black") for s in (-1, 1) if (i + s) in miss or not 0 <= i + s < n]          # nobody looks through the whole row from here
                mb.lod = L0
                if tg < .72: rtag(mb, "tire_label", math.radians(90 + ta), 0, .062, .3265, turn=True)
    if L == 2: front(mb, "dc_tires", -.478, 1.70, .212, w=.46, two=True)
    if L < 2:
        with mb.at((-.478, .20, 1.70)): mb.box(-.232, .232, 0, .010, 0, .288, "@white", bev=b); front(mb, "dc_tires", 0, .001, .0108, w=.46); [mb.box(q - .006, q + .006, .001, .007, .28, .45, "@metal:zinc", faces="xXYyZ") for q in (-.18, .18)]
        with mb.at((-.478, .20, 1.70), (0, 0, 180)): front(mb, "dc_tires", 0, .001, .0008, w=.46)

# ------------------------------------------------------------------------------------------------ tool chest
def tool_chest(mb):
    L = mb.lod; b = B(mb, .004); mb.dirt = .12; w, d = 1.06, .46; r = random.Random(3); C = RED
    [caster(mb, s * (w / 2 - .08), y, .055) for s in (-1, 1) for y in (-d / 2 + .06, d / 2 - .06)]; mb.box(-w / 2, w / 2, -d / 2, d / 2, .13, .95, C, bev=B(mb, .008), faces="xXyYzZ"); mb.quad((w / 2 - .02, d / 2 + .0006, .15), (-w / 2 + .02, d / 2 + .0006, .15), (-w / 2 + .02, d / 2 + .0006, .935), (w / 2 - .02, d / 2 + .0006, .935), "@m_black")
    H = (.075, .075, .10, .10, .14, .24); cols = ((-w / 2 + .025, -.012 + .10), (.012 + .10, w / 2 - .025)); op = 1
    for c, (x0, x1) in enumerate(cols):
        z = .930
        for i, h in enumerate(H):
            z -= h + .0045
            if L > 1: y = d / 2 + (.26 if (c == 1 and i == op) else 0) + .014; y > .4 and mb.box(x0, x1, d / 2, y - .001, z, z + .02, C, faces="xXzZ"); mb.quad((x1, y, z), (x0, y, z), (x0, y, z + h), (x1, y, z + h), C, two=y > .4); mb.quad((x1 - .015, y + .008, z + h - .022), (x0 + .015, y + .008, z + h - .022), (x0 + .015, y + .008, z + h - .008), (x1 - .015, y + .008, z + h - .008), AL); continue
            out = .26 if (c == 1 and i == op) else 0; y = d / 2 + out; mb.box(x0, x1, y - .012, y + .014, z, z + h, C, bev=B(mb, .003)); mb.box(x0 + .015, x1 - .015, y + .014, y + .028, z + h - .022, z + h - .008, AL, faces="xXYzZ", bev=B(mb, .003))
            if out:                                          # open drawer with tools
                mb.box(x0 + .01, x1 - .01, y - out - .01, y - .01, z + .005, z + .010, K, faces="zZ"); [mb.quad(*q, C, two=True) for q in (((x0 + .008, y - out, z + .004), (x0 + .008, y - .01, z + .004), (x0 + .008, y - .01, z + h - .01), (x0 + .008, y - out, z + h - .01)), ((x1 - .008, y - .01, z + .004), (x1 - .008, y - out, z + .004), (x1 - .008, y - out, z + h - .01), (x1 - .008, y - .01, z + h - .01)))]
                if L == 0: [wrench(mb, x0 + .04 + k * .032, y - .13, z + .011, .12 + .009 * k, 0) for k in range(6)]; [driver(mb, x0 + .28 + k * .04, y - .13, z + .011, 0, c=("red", "yellow", "blue")[k % 3], L=.19) for k in range(3)]
    mb.box(-w / 2 - .01, w / 2 + .01, -d / 2 - .01, d / 2 + .018, .95, .975, "dp_wood_light", bev=B(mb, .004)); mb.tube(bend([(w / 2, -.15, .84), (w / 2 + .055, -.15, .84), (w / 2 + .055, .15, .84), (w / 2, .15, .84)], .03, 3), .012, AL, 8)
    if L == 2:
        z = .975
        with mb.at((-.36, -.06, z), (0, 0, 6)): mb.box(-.15, .15, -.09, .09, 0, .10, "@wet:charcoal", faces="xXyYZ"); front(mb, "torque_logo", 0, .03, .0906, w=.20, h=.06)
        mb.box(.38, .46, -.13, -.07, z, z + .20, K, faces="xXyYZ"); mb.quad((.455, -.069, z + .02), (.385, -.069, z + .02), (.385, -.069, z + .13), (.455, -.069, z + .13), "pkg", rect=au.pkg("slick_decision", "front"))
    if L < 2:
        front(mb, "torque_logo", -.22, .855, d / 2 + .0290, w=.20, h=.06) if 0 else None; z = .975
        with mb.at((-.36, -.06, z), (0, 0, 6)): mb.box(-.15, .15, -.09, .09, 0, .10, "@wet:charcoal", bev=B(mb, .008)); mb.tube(bend([(-.10, 0, .10), (-.10, 0, .135), (.10, 0, .135), (.10, 0, .10)], .015, 2), .009, K, 6); front(mb, "torque_logo", 0, .03, .0906, w=.20, h=.06)
        bottle(mb, .42, -.10, z, 14); ratchet(mb, .02, .06, z, 65); hammer(mb, .22, -.03, z, -80); flatpic(mb, "dc_paper", .12, .10, z + .0008, w=.15, h=.20, rot=20)
        with mb.at((-w / 2 - .0006, 0, 0), (0, 0, 90)): front(mb, "laptop_stickers", 0, .45, 0, w=.34, h=.23, paper=True)
    if L == 0: [wrench(mb, -.12 + k * .035, .10 - k * .01, z, .15 + .012 * k, -12 + 6 * k) for k in range(3)]; mb.cyl((.33, .10, z + .022), (.40, .12, z + .022), .021, "@blue", 10) if 0 else None

# ------------------------------------------------------------------------------------------------ tune-up bench (gun upgrades)
def tuneup_bench(mb):
    L = mb.lod; b = B(mb, .005); mb.dirt = .15; w, d, h = 2.4, .74, .92; r = random.Random(6)
    for x in (-w / 2 + .05, w / 2 - .05): [mb.box(x - .04, x + .04, y - .04, y + .04, 0, h - .05, GRA, faces="xXyY", bev=b) for y in (-d / 2 + .06, d / 2 - .06)]; mb.box(x - .03, x + .03, -d / 2 + .1, d / 2 - .1, .12, .18, GRA, faces="xXzZ")
    mb.box(-w / 2, w / 2, -d / 2, d / 2, h - .05, h, "dp_wood_light", bev=B(mb, .006)); mb.box(-w / 2 + .05, w / 2 - .05, d / 2 - .085, d / 2 - .055, h - .14, h - .05, GRA, faces="yYz"); mb.box(-w / 2 + .06, w / 2 - .06, -d / 2 + .06, d / 2 - .09, .18, .205, "dp_wood_gray", bev=b)
    mb.box(.42, 1.08, -d / 2 + .08, d / 2 - .05, .52, h - .05, RED, bev=b)
    for i in range(3): z = h - .06 - (i + 1) * .108; L < 2 and (mb.box(.435, 1.065, d / 2 - .052, d / 2 - .036, z, z + .10, RED, bev=B(mb, .003)), mb.box(.45, 1.05, d / 2 - .037, d / 2 - .024, z + .078, z + .092, AL, faces="xXYzZ"))
    # pegboard with tools, lamp above
    y0 = -d / 2 + .02; [mb.box(s * (w / 2 - .03) - .025, s * (w / 2 - .03) + .025, y0 - .02, y0 + .03, h, 1.80, GRA, faces="xXyYZ", bev=b) for s in (-1, 1)]; mb.box(-w / 2 + .05, w / 2 - .05, y0 - .005, y0 + .008, h + .02, 1.74, "@evergreen", faces="xXyYzZ"); mb.box(-w / 2 + .05, w / 2 - .05, y0 - .012, y0 + .03, 1.74, 1.79, GRA, bev=b)
    mb.box(-.80, .80, y0 + .02, y0 + .30, 1.765, 1.80, GRA, bev=b, faces="xXyYZ"); mb.quad((-.76, y0 + .06, 1.766), (-.76, y0 + .27, 1.766), (.76, y0 + .27, 1.766), (.76, y0 + .06, 1.766), "dp_strip_warm") if 0 else mb.quad((-.76, y0 + .27, 1.7655), (-.76, y0 + .06, 1.7655), (.76, y0 + .06, 1.7655), (.76, y0 + .27, 1.7655), "dp_strip_warm", two=True)
    yb = y0 + .009
    if L == 0:                                               # peg holes only near the eye
        P = [(x, z) for x in np.arange(-1.08, 1.09, .08) for z in np.arange(.98, 1.72, .08)]; mb.add([(x + a, yb, z + c) for x, z in P for a, c in ((.005, -.005), (-.005, -.005), (-.005, .005), (.005, .005))], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(P))], [[(0, 0)] * 4] * len(P), "@m_black", 1)
    if L < 2:
        [wrench(mb, -1.05 + k * .062, yb, 1.54 - k * .010, .19 + .020 * k, 180, up=True) for k in range(7)]; [driver(mb, -1.04 + k * .062, yb + .010, 1.16, 0, up=True, c=("red", "yellow", "blue", "red", "green")[k], L=.22 + .015 * k) for k in range(5)]; hammer(mb, -.62, yb + .004, 1.22, 0, up=True); ratchet(mb, -.50, yb + .004, 1.22, 0, up=True)
        for x, rr in ((-.42, .062), (-.29, .045)): mb.tube([(x + rr * math.cos(t), yb + .012, 1.55 + rr * math.sin(t)) for t in np.linspace(0, 6.283, 17)[:-1]], .008, K if rr > .05 else "@red", 5, closed=True)
        front(mb, "dc_shop_a", .98, 1.18, yb + .001, w=.33, h=.445, paper=True); mb.box(.70, .82, yb, yb + .05, 1.15, 1.42, "@gray", bev=b); disc(mb, "dc_gauge_tq", (.76, yb + .051, 1.34), .045, (0, 1, 0)); mb.box(-.20, .02, yb, yb + .10, 1.02, 1.09, K, faces="xXyYzZ", bev=b); [mb.cyl((-.17 + k * .05, yb + .055, 1.05), (-.17 + k * .05, yb + .055, 1.20 + .012 * (k % 3)), .008, ("@orange", ST, "@yellow", ST)[k], 6) for k in range(4)]
    else:
        front(mb, "dc_shop_a", .98, 1.18, yb + .001, w=.33, h=.445, paper=True); mb.box(.70, .82, yb, yb + .05, 1.15, 1.42, "@gray", faces="xXyYzZ"); Q = lambda x, q, z0, z1, c: mb.quad((x + q, yb + .004, z0), (x - q, yb + .004, z0), (x - q, yb + .004, z1), (x + q, yb + .004, z1), c)
        for k in range(7): e = .095 + .010 * k; Q(-1.05 + k * .062, .009, 1.54 - k * .010 - e, 1.54 - k * .010 + e, ST)
        for k, c in enumerate(("red", "yellow", "blue", "red", "green")): Q(-1.04 + k * .062, .011, 1.16, 1.25, "@" + c); Q(-1.04 + k * .062, .003, 1.06, 1.16, ST)
        Q(-.62, .012, 1.07, 1.35, "dp_wood_light"); Q(-.62, .055, 1.335, 1.365, DS); Q(-.42, .03, 1.50, 1.60, K); mb.box(-.20, .02, yb, yb + .10, 1.02, 1.09, K, faces="xXyYzZ"); [Q(-.17 + k * .05, .008, 1.09, 1.20 + .012 * (k % 3), ("@orange", ST, "@yellow", ST)[k]) for k in range(4)]
        for i in range(3): z = h - .06 - (i + 1) * .108; mb.quad((1.05, d / 2 - .045, z + .078), (.45, d / 2 - .045, z + .078), (.45, d / 2 - .045, z + .092), (1.05, d / 2 - .045, z + .092), AL)
        mb.box(-.98, -.86, .06, .26, h, h + .17, BLU, faces="xXyYZ"); mb.quad((.81, .21, h + .003), (.43, .21, h + .003), (.43, -.01, h + .003), (.81, -.01, h + .003), CH)
        mb.box(-1.01, -.59, -.17, .17, .205, .465, "cardboard", faces="xXyYZ"); mb.box(-.47, -.29, -.01, .11, .205, .43, "@red", faces="xXyYZ"); mb.box(-.20, .12, -.16, .10, .205, .39, "@dgreen", faces="xXyYZ"); front(mb, "ammo_label", -.04, .27, .1008, w=.16, h=.08); mb.box(.19, .35, .0, .17, .205, .39, K, faces="xXyYZ")
    # screen on an arm
    mb.tube([(.42, yb, 1.42), (.42, yb + .10, 1.43), (.34, yb + .17, 1.42)], .014, K, 7)
    with mb.at((.30, yb + .20, 1.27), (-6, 0, 6)): mb.box(-.245, .245, -.025, .012, 0, .32, K, bev=B(mb, .006)); front(mb, "ui_tune", 0, .015, .0126, w=.464, h=.29)
    # gun rest: two padded forks, mat; the socket "gun" lies above them
    mb.box(-.52, .36, -.06, .30, h, h + .006, K, bev=0); [mb.box(x - .02, x + .02, .06, .18, h + .006, h + .055, "@wet:charcoal", bev=b) or [mb.box(x - .02, x + .02, .12 + s * .045 - .012, .12 + s * .045 + .012, h + .05, h + .095, "@orange", bev=b) for s in (-1, 1)] for x in (-.34, .10)]
    if L < 2:
        with mb.at((-.92, .16, h), (0, 0, 8)):               # vise
            mb.cyl((0, 0, 0), (0, 0, .03), .085, BLU, 14); mb.box(-.05, .05, -.10, .06, .03, .11, BLU, bev=B(mb, .012)); mb.box(-.07, .07, -.02, .02, .10, .175, BLU, bev=B(mb, .008)); mb.box(-.07, .07, .055, .095, .06, .175, BLU, bev=B(mb, .008)); mb.box(-.072, .072, .018, .026, .13, .172, ST); mb.box(-.072, .072, .049, .056, .13, .172, ST); mb.cyl((0, .09, .085), (0, .19, .085), .013, ST, 8); mb.cyl((-.075, .185, .085), (.075, .185, .085), .007, ST, 6)
        with mb.at((.62, .10, h), (0, 0, -5)): m, R, _ = pic("tr_tray"); mb.box(-.20, .20, -.12, .12, 0, .035, CH, bev=b); mb.quad((.19, .11, .0354), (-.19, .11, .0354), (-.19, -.11, .0354), (.19, -.11, .0354), m, rect=R)
        cardboard_box(mb, -.80, 0, .205, .42, .34, .26, 5); jug(mb, -.38, .05, .205, 12, "red"); mb.box(-.20, .12, -.16, .10, .205, .39, "@dgreen", bev=b); front(mb, "ammo_label", -.04, .27, .1008, w=.16, h=.08); bottle(mb, .24, .14, .205, -10); bottle(mb, .30, .02, .205, 6)
        with mb.at((1.02, .20, h)): mb.rev([(.036, 0), (.040, .10), (.038, .10), (.032, .015), (0, .015)], "@cream", 14, smooth=50); mb.tube(bend([(.038, 0, .08), (.066, 0, .078), (.062, 0, .03), (.036, 0, .027)], .015, 2), .005, "@cream", 5)
    if L == 0:
        for i in range(16): x, y = r.uniform(-.60, .40), r.uniform(-.24, -.10); mb.cyl((x, y, h), (x, y, h + .007), .006, r.choice((ST, "@metal:brass", DS)), 6)
        ratchet(mb, .30, .28, h, 100); driver(mb, -.60, .24, h, 60, c="yellow"); wrench(mb, .92, -.02, h, .2, 25); flatpic(mb, "dc_notes", .86, .24, h + .001, w=.09, rot=14)
SOCK = {"gun": ((-.12, .12, 1.02), (0, 0, 0))}
T = dict(car_lift=lambda: pub("car_lift", car_lift, (10, 24, 1e9), sockets={"car": ((0, 0, 1.60), (0, 0, 0))}), tire_changer=lambda: pub("tire_changer", tire_changer), wheel_balancer=lambda: pub("wheel_balancer", wheel_balancer), engine_hoist=lambda: pub("engine_hoist", engine_hoist), oil_rack=lambda: pub("oil_rack", oil_rack), pit_grate=lambda: pub("pit_grate", pit_grate, (7, 16, 1e9)), auto_counter=lambda: pub("auto_counter", auto_counter), price_board=lambda: pub("price_board", price_board),
         air_compressor=lambda: pub("air_compressor", air_compressor), tire_stack=lambda: pub("tire_stack", tire_stack), tire_rack=lambda: pub("tire_rack", tire_rack), tool_chest=lambda: pub("tool_chest", tool_chest), tuneup_bench=lambda: pub("tuneup_bench", tuneup_bench, sockets=SOCK), oil_drum=lambda: pub("oil_drum", oil_drum))
if __name__ == "__main__": run(T)
