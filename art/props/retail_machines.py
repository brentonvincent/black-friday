"""Machines: cash machine, prize claw (with its moving claw), Rush Hour vending machine, photo booth, breaker panel with lever and lamp, the two shop laptops.
  blender -b --factory-startup -P art/props/retail_machines.py [-- atm claw_machine ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
lerp = lambda a, b, t: a + (b - a) * t
T = {}
def lods(fn, n=3, seed=7):
    out = []
    for L in range(n): mb = MB(L, seed); fn(mb); out.append(mb)
    return out
def reg(name, n=3, **pk):
    def deco(f): T[name] = lambda: publish(name, lods(f, n), **{**dict(dist=(9, 22, 1e9), ao_len=.2, grime=.4, floor=.45), **pk}); return f
    return deco
def front(mb, r, mat, x0, x1, y, z0, z1, **kw):
    """Picture r (uv rectangle) on an upright plane facing +Y, x0 < x1."""
    mb.quad((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), mat, rect=r, **kw)
def part(mb, name, cx, cz, w, y, h=None, **kw):
    from retail_names import PARTS; _, _, pw, ph = PARTS[name]; h = h or w * ph / pw; front(mb, part_uv(name), "rt_trim", cx - w / 2, cx + w / 2, y, cz - h / 2, cz + h / 2, **kw); return h
def sub(r, u0, v0, u1, v1): return (lerp(r[0], r[2], u0), lerp(r[1], r[3], v0), lerp(r[0], r[2], u1), lerp(r[1], r[3], v1))
class Slope:
    """Flat panel between two (y, z) points of a side profile: places pictures and raised boxes on it."""
    def __init__(s, mb, a, b): s.mb = mb; s.a, s.b = Vector((0, *a)), Vector((0, *b)); s.len = (s.b - s.a).length; up = (s.b - s.a) / s.len; n = Vector((-1, 0, 0)).cross(up) * -1; n = Vector((0, up.z, -up.y)); s.m = Matrix(((1, 0, 0, 0), (0, n.y, up.y, s.a.y), (0, n.z, up.z, s.a.z), (0, 0, 0, 1)))
    def __enter__(s): s.mb.stack.append(s.mb.stack[-1] @ s.m); return s                       # inside: x, y = out of the panel, z = up along it
    def __exit__(s, *a): s.mb.stack.pop()
def screws(mb, pts, y, r=.006):
    if mb.lod == 0: [mb.cyl((x, y, z), (x, y + .0025, z), r, "@metal:steel", 6, caps=(False, True)) for x, z in pts]

@reg("atm")
def _(mb):
    """Through-the-lobby cash machine: vault cabinet, sloped keypad shelf, recessed screen, lit header, privacy wings."""
    L = mb.lod; b = .010 if L == 0 else 0; P = [(.300, .84), (.345, .885), (.345, .925), (.185, 1.005), (.115, 1.400), (.225, 1.445), (.240, 1.460), (.240, 1.690), (.225, 1.70), (-.35, 1.70)]
    mb.box(-.30, .30, -.35, .30, .035, .84, "metal_dark", bev=b, faces="xXyY"); mb.box(-.28, .28, -.33, .27, 0, .035, "@black", faces="xXyY")
    mb.profile(P, -.30, .30, "@charcoal", smooth=25, mats={2: "@m_gray", 6: "@navy"})
    for s in (-1, 1): mb.poly([(s * .30, a, c) for a, c in P + [(-.35, .84)]], (s, 0, 0), "metal_dark")
    mb.quad((-.30, -.35, .84), (.30, -.35, .84), (.30, -.35, 1.70), (-.30, -.35, 1.70), "metal_dark")
    front(mb, au.sign("atm_header"), "sign_lit", -.28, .28, .2412, 1.495, 1.655)
    with Slope(mb, P[3], P[4]) as q:
        mb.box(-.145, .245, 0, .008, .045, .355, "@black", bev=.004, faces="xXYzZ")
        mb.quad((.225, .0086, .065), (-.125, .0086, .065), (-.125, .0086, .335), (.225, .0086, .335), "screen_atm", rect=(0, 0, 1, 1))
        if L < 2:
            for i in range(4 if L == 0 else 0): [mb.box(x - .011, x + .011, .006, .014, .095 + i * .062, .115 + i * .062, "@lgray", bev=.002, faces="xXYzZ") for x in (.258, -.158)]
            part(mb, "cardslot", -.232, .300, .105, .003); part(mb, "receipt", -.232, .225, .105, .003); part(mb, "speaker", -.232, .130, .060, .003); part(mb, "lens", -.232, .368, .028, .003)
            if L == 0: mb.box(-.272, -.192, 0, .016, .283, .290, "@glow:led_green", faces="xXYzZ"); mb.box(-.268, -.196, 0, .012, .314, .320, "@black", bev=.002, faces="xXYzZ")
    with Slope(mb, P[2], P[3]) as q:
        mb.quad((.085, .003, .015), (-.075, .003, .015), (-.075, .003, .170), (.085, .003, .170), "rt_trim", rect=part_uv("keypad"))
        if L == 0: mb.box(-.092, -.080, 0, .030, .020, .175, "@charcoal", bev=.003); mb.box(.090, .102, 0, .030, .020, .175, "@charcoal", bev=.003); mb.box(-.092, .102, .024, .030, .110, .175, "@charcoal", bev=.003)
    y = .3015; h = part(mb, "cashslot", 0, .752, .34, y + .010 if L < 2 else y)
    if L < 2:
        mb.box(-.185, .185, .30, y + .009, .752 - h / 2 - .012, .752 + h / 2 + .012, "@black", bev=.004, faces="xXYzZ"); front(mb, au.sign("atm_labels"), "sign", -.105, .105, y, .545, .676)
        mb.box(-.26, .26, .30, .306, .06, .515, "metal_dark", bev=.003, faces="xXYzZ"); part(mb, "lock", -.215, .30, .046, .3075); part(mb, "barcode", .17, .13, .10, .3075); front(mb, au.sign("camera_notice"), "sign", -.055, .055, .3075, .30, .41)
        for z in (.12, .44): mb.cyl((.262, .306, z - .035), (.262, .306, z + .035), .007, "@metal:steel", 7)
        for s in (-1, 1):                                    # privacy wings
            W = [(.185, 1.005), (.262, 1.06), (.262, 1.40), (.225, 1.445), (.115, 1.400)]; x0, x1 = s * .288, s * .300; mb.poly([(x1, a, c) for a, c in W], (s, 0, 0), "@charcoal"); mb.poly([(x0, a, c) for a, c in W], (-s, 0, 0), "@charcoal")
            for a, c in zip(W[:-2], W[1:-1]): mb.quad((max(x0, x1), *a), (min(x0, x1), *a), (min(x0, x1), *c), (max(x0, x1), *c), "@charcoal")
    screws(mb, [(sx * .285, z) for sx in (-1, 1) for z in (.06, .82)], .3005)

def plush(mb, col, col2, s=1.0, kind=0):
    """Stuffed animal, sitting, about 26 cm tall."""
    n = 9; a, b = "@paper:" + col, "@paper:" + col2
    def ball(c, r, sc=(1, 1, 1), m=a, n=9, k=5):
        with mb.mat(Matrix.Translation(Vector(c) * s) @ Matrix.Diagonal((sc[0] * s, sc[1] * s, sc[2] * s, 1))): mb.rev([(r * math.sin(math.pi * i / k), -r * math.cos(math.pi * i / k)) for i in range(k + 1)], m, n, smooth=90, lo=5)
    ball((0, 0, .075), .075, (1, .85, 1.05)); ball((0, .032, .072), .050, (1, .80, 1.05), b, 8, 4); ball((0, .006, .185), .062, (1.05, .95, .95)); ball((0, .058, .172), .027, (1.1, .9, .8), b, 7, 4)
    if mb.lod: return
    for x in (-1, 1):
        ball((x * .048, .062, .024), .032, (.85, 1.35, .85), a, 7, 4); ball((x * .078, .020, .105), .026, (.75, .8, 1.6), a, 6, 4); ball((x * .024, .064, .196), .0072, (1, .7, 1), "@black", 5, 3)
        if kind == 0: ball((x * .045, 0, .238), .022, (1, .6, 1), a, 6, 3)
        else: ball((x * .026, -.004, .275), .021, (.75, .45, 2.4), a, 6, 4)
    ball((0, .083, .181), .0085, (1.2, .8, .9), "@black", 5, 3)

@reg("claw_machine", dist=(10, 24, 1e9), min_ao=.12)
def _(mb):
    """Prize claw: steel cabinet, glass on three sides, sloped control deck, heap of prizes, lit marquee. The moving claw is its own mesh (claw_head)."""
    L = mb.lod; X = .45; b = .012 if L == 0 else 0; G = .285; side = au.sign("claw_side"); zb, zt = .80, 1.735
    mb.box(-X, X, -.45, .45, .04, zb, "@purple", bev=b, faces="yY"); mb.box(-X + .02, X - .02, -.43, .42, 0, .04, "@black", faces="xXyY")
    for s in (-1, 1):                                        # printed sides
        mb.quad((s * X, -s * .45 * 1, .04), (s * X, s * .45, .04), (s * X, s * .45, zb), (s * X, -s * .45, zb), "sign", rect=sub(side, 0, .02, 1, .475)) if s > 0 else mb.quad((-X, .45, .04), (-X, -.45, .04), (-X, -.45, zb), (-X, .45, zb), "sign", rect=sub(side, 0, .02, 1, .475))
    D = [(.45, .80), (.45, .845), (G, .955)]; mb.profile(D, -X, X, "@charcoal", smooth=10)
    for s in (-1, 1): mb.poly([(s * X, a, c) for a, c in D + [(G, .80)]], (s, 0, 0), "@purple")
    with Slope(mb, D[1], D[2]):
        r = part_uv("claw_deck"); w = .36; mb.quad((w, .002, .008), (-w, .002, .008), (-w, .002, .192), (w, .002, .192), "rt_trim", rect=r)
        jx, bx = lerp(w, -w, .275), lerp(w, -w, .675); mb.cyl((bx, .002, .100), (bx, .016, .100), .031, "@glow:led_red" if L == 0 else "@red", 14, bev=.004, lo=6)
        if L < 2: mb.cyl((jx, .002, .100), (jx, .012, .100), .045, "@black", 14, lo=6, r1=.030); mb.cyl((jx, .01, .100), (jx + .010, .085, .108), .0065, "@metal:steel", 7)
        if L < 2:
            with mb.at((jx + .011, .092, .109)): mb.rev([(.021 * math.sin(math.pi * i / 6), -.021 * math.cos(math.pi * i / 6)) for i in range(7)], "@red", 12, smooth=90, lo=6)
    # corner posts, glass, top
    for sx in (-1, 1):
        for y0, y1 in ((G - .035, G), (-.45, -.415)): mb.box(sx * X, sx * (X - .035), y0, y1, zb if y0 < 0 else .80, zt, "@metal:alu", bev=.004 if L == 0 else 0, faces="xXyY")
        if L < 2: mb.box(sx * (X - .010), sx * (X - .025), G, G + .006, .97, zt - .01, "@glow:led_blue", faces="xXY")
        g0, g1 = -.415, G - .035; x = sx * (X - .008); mb.quad((x, (g0 if sx > 0 else g1), zb), (x, (g1 if sx > 0 else g0), zb), (x, (g1 if sx > 0 else g0), zt), (x, (g0 if sx > 0 else g1), zt), "glass", rect=(0, 0, .7, .93))
        mb.box(sx * X, sx * (X - .03), -.415, G - .035, zb - .004, zb + .022, "@metal:alu", faces="xXZ") if L < 2 else None
    mb.quad((X - .035, G - .008, .955), (-X + .035, G - .008, .955), (-X + .035, G - .008, zt), (X - .035, G - .008, zt), "glass", rect=(0, 0, .83, .78))
    mb.quad((X, -.438, zb), (-X, -.438, zb), (-X, -.438, zt), (X, -.438, zt), "sign", rect=sub(side, 0, .44, 1, 1)); mb.quad((-X, -.45, zb), (X, -.45, zb), (X, -.45, zt), (-X, -.45, zt), "@purple")
    mb.quad((X - .01, G - .01, zb + .06), (-X + .01, G - .01, zb + .06), (-X + .01, -.43, zb + .06), (X - .01, -.43, zb + .06), "@paper:m_plum")
    mb.quad((X - .01, G - .012, zb), (-X + .01, G - .012, zb), (-X + .01, G - .012, .955), (X - .01, G - .012, .955), "@purple", two=True)
    mb.box(-X - .012, X + .012, -.45, .335, zt, 2.0, "@purple", bev=.014 if L == 0 else 0, faces="xXyYzZ"); front(mb, au.sign("claw_marquee"), "sign_lit", -.44, .44, .3362, 1.7375, 1.9995 - .002)
    if L < 2:
        mb.box(-X + .05, X - .05, -.36, -.33, zt - .022, zt - .001, "lamp_tube", faces="yYz"); mb.box(-X + .05, X - .05, .20, .23, zt - .022, zt - .001, "lamp_tube", faces="yYz")
        for y in (-.30, .17): mb.box(-X + .04, X - .04, y - .008, y + .008, zt - .045, zt - .022, "@metal:alu", faces="yYzZ")
    # chute (viewer's right, near the glass), prize door and coin panel
    cx, cy = -.24, .165; w = .095
    for a, b_ in (((cx + w, cy - w), (cx + w, cy + w)), ((cx - w, cy + w), (cx - w, cy - w)), ((cx - w, cy - w), (cx + w, cy - w))): mb.quad((*a, zb + .06), (*b_, zb + .06), (*b_, 1.02), (*a, 1.02), "glass", rect=(0, 0, .19, .2), two=False)
    mb.quad((cx + w, cy + w, zb + .064), (cx - w, cy + w, zb + .064), (cx - w, cy - w, zb + .064), (cx + w, cy - w, zb + .064), "@soot"); y = .4505
    mb.box(-.385, -.095, .45, .468, .24, .52, "@charcoal", bev=.008, faces="xXYzZ"); mb.quad((-.120, .4685, .265), (-.360, .4685, .265), (-.360, .4685, .495), (-.120, .4685, .495), "@soot")
    if L < 2:
        with mb.at((-.24, .474, .490), (-7, 0, 0)): mb.box(-.115, .115, -.003, .003, -.205, 0, "@black", bev=.002); front(mb, small_uv("bagtag"), "rt_labels", -.045, .045, .0036, -.130, -.066)
        part(mb, "coins", .14, .42, .16, y + .002); part(mb, "coins", .14, .28, .16, y + .002); part(mb, "lock", .32, .16, .045, y); part(mb, "warn_a", .14, .155, .16, y); mb.box(.40, .43, .45, .454, .08, .77, "@glow:led_blue", faces="xXY"); mb.box(-.43, -.40, .45, .454, .08, .77, "@glow:led_blue", faces="xXY")
    # prizes: dropped once, same heap in every LOD
    r = random.Random(12); n = 26; items = []; kinds = []
    for i in range(n):
        k = "plush" if i % 5 in (0, 1, 3) else "ball" if i % 5 == 2 else "box"; s = r.uniform(.66, .98) if k == "plush" else 1; z = zb + .10 + (i // 7) * .22; x, yy = r.uniform(-.30, .32), r.uniform(-.30, .02 if i % 3 else .12); x = max(x, -.02) if yy > -.02 else x
        dim = (.15 * s, .27 * s, .14 * s) if k == "plush" else (.10, .10, .10) if k == "ball" else (.12, .12, .06); items.append((*dim, k == "ball", trs((x, yy, z), (r.uniform(-60, 60), r.uniform(-60, 60), r.uniform(0, 360))), .2)); kinds.append((k, s, r.choice(("m_brown", "m_tan", "m_pink", "m_teal", "m_gray", "m_orange", "m_sky", "m_white")), r.random()))
    global _heap
    if _heap is None:
        bx = MB(0); bx.box(-X + .02, X - .02, -.43, G - .02, zb, zb + .06, "x"); hull = [(-X + .02, -.43), (X - .02, -.43), (X - .02, G - .02), (-X + .02, G - .02)]
        for i in range(4): (x0, y0), (x1, y1) = hull[i], hull[(i + 1) % 4]; bx.quad((x0, y0, zb), (x1, y1, zb), (x1, y1, 2.6), (x0, y0, 2.6), "x", two=True)
        bx.box(cx - w, cx + w, cy - w, cy + w, zb, 1.9, "x"); _heap = settle(items, [bx], 90, floor=False)
    for (k, s, c, q), m, it in zip(kinds, _heap, items):
        if not (zb < m.translation.z < 1.5): continue
        with mb.mat(m):
            if k == "plush": plush(mb, c, "m_white" if c != "m_white" else "m_sand", s, int(q * 2)) if L < 2 else mb.box(-.06, .06, -.05, .05, 0, .22 * s, "@paper:" + c)
            elif k == "ball": mb.rev([(.05 * math.sin(math.pi * i / 6), .05 - .05 * math.cos(math.pi * i / 6)) for i in range(7)], "@red", 12, smooth=90, lo=5, mats=["@yellow"] * 3 + ["@" + ("red", "blue", "lime")[int(q * 3)]] * 3)
            else: mb.box(-.06, .06, -.03, .03, 0, .12, "pkg", bev=.002, rects={**pkg_rects(("pardon", "earmarks", "slime_century")[int(q * 3)])})
_heap = None
@reg("claw_head", dist=(6, 14, 1e9), ground=False, floor=0, lm=False, grime=.2)
def _(mb):
    """Three-finger claw, origin at the top of its hub (the cable), fingers hang to -0.25."""
    mb.stack.append(mb.stack[-1] @ Matrix.Diagonal((1.25, 1.25, 1.25, 1)))
    mb.cyl((0, 0, -.045), (0, 0, 0), .024, "@metal:steel", 14, bev=.003, lo=6); mb.cyl((0, 0, -.075), (0, 0, -.045), .036, "@metal:gold", 14, r1=.030, bev=.003 if mb.lod == 0 else 0, lo=6); mb.cyl((0, 0, -.092), (0, 0, -.075), .020, "@metal:dsteel", 10)
    for k in range(3):
        with mb.at(rot=(0, 0, 120 * k + 30)): mb.tube(bend([(.026, 0, -.066), (.082, 0, -.078), (.094, 0, -.140), (.052, 0, -.182), (.026, 0, -.196)], .035, 4), .0062, "@metal:steel", 7, squash=(.75, 1.35), caps=True); mb.tube([(.012, 0, -.088), (.070, 0, -.104)], .0035, "@metal:dsteel", 5); mb.cyl((.030, -.009, -.066), (.030, .009, -.066), .0075, "@metal:dsteel", 7)
    mb.stack.pop()

@reg("vending_drink", dist=(10, 24, 1e9))
def _(mb):
    """Rush Hour drink machine. All pictures come from vending_front, geometry follows its layout."""
    L = mb.lod; b = .018 if L == 0 else 0; A = au.sign("vending_front"); W, H, Z = .92, 1.90, .035; X = lambda px: .46 - W * px / 483.; Zv = lambda px: Z + H * (1 - px / 1000.); cut = lambda x0, y0, x1, y1: sub(A, x0 / 483., 1 - y1 / 1000., x1 / 483., 1 - y0 / 1000.)
    mb.box(-.5, .5, -.425, .345, .03, 1.95, "metal_dark", bev=b, faces="xXyYZ"); mb.box(-.48, .48, -.40, .34, 0, .03, "@black", faces="xXyY"); mb.box(-.5, .5, .350, .420, .03, 1.95, "metal_dark", bev=b, faces="xXyYzZ")
    front(mb, A, "sign_lit", -.46, .46, .4215, Z, Z + H - .02 + .02); S = au.sign("vending_side")
    mb.quad((.5012, -.40, .06), (.5012, .325, .06), (.5012, .325, 1.92), (.5012, -.40, 1.92), "sign", rect=sub(S, .04, .02, .90, .98)); mb.quad((-.5012, .325, .06), (-.5012, -.40, .06), (-.5012, -.40, 1.92), (-.5012, .325, 1.92), "sign", rect=sub(S, .10, .02, .96, .98))
    if L < 2:
        for i in range(5):                                   # selection buttons
            y0, y1 = 47 + 84 * i, 119 + 84 * i; mb.box(X(458), X(380), .42, .431, Zv(y1), Zv(y0), "@black", bev=.003, faces="xXYzZ", rects={"Y": cut(380, y0, 458, y1)}, mats={"Y": "sign_lit"})
        for x in (.4645, -.4645): mb.box(x - .010, x + .010, .418, .430, .045, 1.925, "@metal:alu", bev=.003 if L == 0 else 0, faces="xXYzZ")
        for z in (.040, 1.932): mb.box(-.4745, .4745, .418, .430, z - .010, z + .010, "@metal:alu", bev=.003 if L == 0 else 0, faces="xXYzZ")
        mb.box(X(455), X(385), .42, .432, Zv(524), Zv(486), "@black", bev=.002, faces="xXYzZ", rects={"Y": cut(385, 486, 455, 524)}, mats={"Y": "sign_lit"})
        mb.box(X(455), X(383), .42, .444, Zv(562), Zv(538), "@charcoal", bev=.005, faces="xXYzZ"); mb.box(X(448), X(390), .444, .4452, Zv(552), Zv(546), "@glow:led_green", faces="Y")
        mb.box(X(431), X(406), .42, .434, Zv(642), Zv(592), "@metal:alu", bev=.004, faces="xXYzZ"); mb.quad((X(416), .4346, Zv(632)), (X(421), .4346, Zv(632)), (X(421), .4346, Zv(602)), (X(416), .4346, Zv(602)), "@black")
        mb.box(X(453), X(387), .42, .438, Zv(767), Zv(683), "@black", bev=.006, faces="xXYzZ", rects={"Y": cut(387, 683, 453, 767)}, mats={"Y": "sign_lit"})
        part(mb, "lock", X(419), Zv(905), .040, .4225)
    x0, x1, z0, z1 = X(300), X(58), Zv(983), Zv(897); mb.box(x0 - .022, x1 + .022, .42, .436, z0 - .018, z1 + .018, "@charcoal", bev=.006 if L == 0 else 0, faces="xXYzZ"); mb.quad((x1, .4365, z0), (x0, .4365, z0), (x0, .4365, z1), (x1, .4365, z1), "@soot")
    with mb.at((0, .441, z1), (-5, 0, 0)): mb.box(x0 + .004, x1 - .004, -.002, .004, -(z1 - z0) + .01, 0, "@black", bev=.002)
    if L == 0:
        mb.quad((-.42, -.4255, .08), (.42, -.4255, .08), (.42, -.4255, .52), (-.42, -.4255, .52), "rt_trim", rect=part_uv("grille")); mb.tube(bend([(-.44, -.428, .30), (-.44, -.46, .28), (-.46, -.46, .02), (-.52, -.44, .012)], .03, 3), .006, "@black", 6)
        for z in (.40, 1.00, 1.60): mb.cyl((.497, .347, z - .05), (.497, .347, z + .05), .010, "@metal:dsteel", 7)

@reg("photo_booth", dist=(11, 26, 1e9), ao_len=.35)
def _(mb):
    """Photo booth: machine cabinet on the viewer's right, seat behind a half drawn curtain on the left, lit header."""
    L = mb.lod; b = .014 if L == 0 else 0; m = "@pink"; mb.box(-.80, .80, -.40, .40, 0, .055, "@charcoal", bev=.006 if L == 0 else 0, faces="xXyYZ"); mb.box(-.80, -.14, -.40, .40, .055, 1.68, m, bev=b, faces="xXyY"); mb.box(-.80, .80, -.40, .40, 1.68, 2.0, m, bev=b, faces="xXyYzZ"); mb.box(.755, .80, -.40, .40, .055, 1.68, m, bev=b * .5, faces="xXyY"); mb.box(-.14, .755, -.40, -.37, .055, 1.68, m, faces="yY")
    front(mb, au.sign("photo_sign"), "sign_lit", -.795, .795, .4012, 1.683, 1.997); front(mb, au.sign("photo_side"), "sign", -.775, -.165, .4012, .98, 1.59); q = au.sign("photo_side"); mb.quad((.8012, -.36, .75), (.8012, .36, .75), (.8012, .36, 1.47), (.8012, -.36, 1.47), "sign", rect=q)
    if L < 2:
        s = au.sign("photo_strip"); mb.box(-.40, -.29, .40, .412, .60, .86, "@charcoal", bev=.005, faces="xXYzZ"); mb.quad((-.312, .4125, .63), (-.378, .4125, .63), (-.378, .4125, .83), (-.312, .4125, .83), "@soot"); mb.grid(1, 4, lambda u, v: (-.320 - .05 * u, .416 + .022 * (1 - v) ** 2, .640 + .164 * v), "sign", rect=s)
        part(mb, "coins", -.60, .82, .17, .402); part(mb, "receipt", -.60, .70, .17, .402); part(mb, "speaker", -.60, .48, .16, .402); part(mb, "lock", -.24, .30, .045, .402)
        for i in range(3): mb.quad((.8020, -.10 + i * .075, .48), (.8020, -.05 + i * .075, .48), (.8020, -.05 + i * .075, .644), (.8020, -.10 + i * .075, .644), "sign", rect=s)
        mb.quad((-.1392, -.26, .95), (-.1392, .26, .95), (-.1392, .26, 1.45), (-.1392, -.26, 1.45), "@black"); mb.quad((-.138, -.10, 1.10), (-.138, .10, 1.10), (-.138, .10, 1.30), (-.138, -.10, 1.30), "rt_trim", rect=part_uv("lens"))         # camera window
        for y in (-.31, .31): mb.box(-.14, -.125, y - .03, y + .03, .92, 1.48, "lamp_tube", faces="xXyYzZ")
        mb.cyl((.30, 0, .055), (.30, 0, .50), .030, "@metal:alu", 10, caps=(False, False), lo=5); mb.cyl((.30, 0, .055), (.30, 0, .07), .13, "@metal:dsteel", 16, lo=7); mb.cyl((.30, 0, .50), (.30, 0, .56), .165, "@m_black", 18, bev=.012, lo=8)
        mb.cyl((-.14, .365, 1.645), (.755, .365, 1.645), .010, "@metal:alu", 8, caps=(False, False))
    n = 34 if L == 0 else 12 if L == 1 else 3
    mb.grid(n, 3 if L == 0 else 1, lambda u, v: (.745 - .62 * u - (1 - v) * .015 * math.sin(u * 9), .365 + (.020 + .012 * (1 - v)) * math.sin(u * 2 * math.pi * 8.5 + .4 * math.sin(v * 3)) * (L < 2), 1.645 - 1.17 * (1 - v) + .008 * math.sin(u * 53) * (v == 0)), "@paper:cloth_plum", smooth=120, two=True)
    screws(mb, [(-.78, .10), (-.16, .10), (-.78, .92), (-.16, .92)], .4005, .008)

def lever(mb, pre="@lever:"):
    mb.cyl((-.030, 0, 0), (.030, 0, 0), .024, pre + "dsteel", 14, bev=.003 if mb.lod == 0 else 0, lo=7); mb.box(-.011, .011, -.008, .010, .005, .175, pre + "steel", bev=.002, faces="xXyYZ"); mb.rev([(.012, .150), (.0175, .158), (.0175, .262), (.013, .276), (0, .280)], pre + "red", 14, smooth=50, lo=6, caps=(True, False))
    if mb.lod == 0: [mb.rev([(.0190, z), (.0190, z + .010)], pre + "red", 14) for z in (.172, .196, .220, .244)]
def beacon(mb):
    with mb.at(rot=(-90, 0, 0)): mb.rev([(.044, -.020), (.044, -.004), (.040, .014), (.026, .030), (0, .036)], "breaker_lamp", 16, smooth=80, lo=7)
@reg("breaker_lever", dist=(8, 18, 1e9), lm=False, ground=False, floor=0)
def _(mb): lever(mb)
@reg("breaker_lamp", dist=(8, 18, 1e9), lm=False, ground=False, floor=0, ao=.2)
def _(mb): beacon(mb)
def panel():
    def f(mb):
        L = mb.lod; b = .008 if L == 0 else 0; g = "@breaker_gray"; mb.box(-.45, .45, -.125, .045, .25, 2.0, g, bev=b, faces="xXYzZ"); mb.box(.025, .43, .045, .072, .46, 1.68, g, bev=.005 if L == 0 else 0, faces="xXYzZ")
        px, pz = .225, 1.12; mb.box(px - .075, px + .075, .072, .0755, .80, 1.46, "@safety", faces="xXYzZ"); mb.quad((px + .018, .0762, .84), (px - .018, .0762, .84), (px - .018, .0762, 1.42), (px + .018, .0762, 1.42), "@soot")     # yellow plate with the slot of the big handle
        for s in (-1, 1): mb.box(px + s * .032, px + s * .044, .072, .118, pz - .045, pz + .045, "@metal:dsteel", bev=.003 if L == 0 else 0, faces="xXyYzZ")
        with mb.at((px, .09, pz)): lever(mb)
        mb.box(-.075, .075, .045, .098, 1.725, 1.875, "@charcoal", bev=.010 if L == 0 else 0, faces="xXYzZ")
        with mb.at((0, .115, 1.80)): beacon(mb)
        if L < 2: mb.cyl((0, .098, 1.80), (0, .103, 1.80), .052, "@metal:dsteel", 16, lo=8)
        w = .37; h = w * 624 / 512; cz = 1.27; cx = -.225; front(mb, part_uv("breakers"), "rt_trim", cx - w / 2, cx + w / 2, .0462, cz - h / 2, cz + h / 2)
        if L < 2:                                            # frame of the missing door, its hinges, switch bodies
            for s in (-1, 1): mb.box(cx + s * (w / 2 + .008) - .010, cx + s * (w / 2 + .008) + .010, .045, .066, cz - h / 2 - .018, cz + h / 2 + .018, g, bev=.002); mb.box(cx - w / 2 - .018, cx + w / 2 + .018, .045, .066, cz + s * (h / 2 + .008) - .010, cz + s * (h / 2 + .008) + .010, g, bev=.002)
            for z in (cz - .16, cz + .16): mb.cyl((cx - w / 2 - .024, .064, z - .03), (cx - w / 2 - .024, .064, z + .03), .008, "@metal:dsteel", 7)
            if L == 0:
                r = random.Random(4)
                for i in range(10):
                    for sx in (0, 1): z = cz + h / 2 - h * (51 + 52.7 * i) / 624 - .012; x = cx + w / 2 - w * ((212 if sx == 0 else 290) / 512); on = r.random() < .8; mb.box(x - .010, x + .010, .046, .062, z - .007, z + .007, "@black", bev=.002, faces="xXYzZ"); mb.box(x - .0085 + (.006 if on == bool(sx) else -.006), x - .0005 + (.006 if on == bool(sx) else -.006) + .004, .060, .070, z - .005, z + .005, "@m_gray", faces="xXYzZ")
            front(mb, au.sign("breaker_danger"), "sign", -.345, -.105, .0465, 1.540, 1.692); front(mb, au.sign("breaker_label"), "sign", -.345, -.105, .0465, .55, .854); front(mb, au.sign("breaker_reset"), "sign", px - .068, px + .068, .0735, .665, .758); part(mb, "gauge", .10, 1.575, .085, .0735); part(mb, "gauge", .20, 1.575, .085, .0735); part(mb, "plate", .335, 1.575, .11, .0735)
            u0, u1, vm = strip_uv("louver"); mb.quad((.30, .0465, .29), (-.30, .0465, .29), (-.30, .0465, .43), (.30, .0465, .43), "rt_trim", rect=(u0, .2, u1, .2 + .14 * vm)); part(mb, "lock", -.405, 1.90, .045, .0465)
        for x, r_ in ((-.30, .026), (-.20, .019), (.275, .030)): mb.cyl((x, -.075, 0), (x, -.075, .25), r_, "metal_galv", 12, caps=(False, False), lo=5); mb.cyl((x, -.075, .215), (x, -.075, .25), r_ + .010, "@metal:zinc", 8, lo=6) if L < 2 else None
        screws(mb, [(sx * .43, z) for sx in (-1, 1) for z in (.28, 1.12, 1.97)], .0455, .008); screws(mb, [(x, z) for x in (.045, .41) for z in (.48, 1.66)], .0725, .007)
    return f
T["breaker_panel"] = lambda: publish("breaker_panel", lods(panel()), dist=(10, 24, 1e9), sockets={"lever": ((.225, .09, 1.12), (0, 0, 0)), "lamp": ((0, .125, 1.80), (0, 0, 0))}, ao_len=.2, grime=.45, floor=.4)

def laptop(gun):
    def f(mb):
        L = mb.lod; c = "@m_green" if gun else "@lgray"; k = "@charcoal" if gun else "@gray"; t = .030 if gun else .018; X = .19; b = .004 if L == 0 else 0
        mb.box(-X, X, -.118, .14, .004, t, c, bev=b); mb.quad((X - .012, .129, t + .0004), (-X + .012, .129, t + .0004), (-X + .012, -.100, t + .0004), (X - .012, -.100, t + .0004), k); z = t + .0008
        mb.quad((.165, .050, z), (-.165, .050, z), (-.165, -.086, z), (.165, -.086, z), "rt_trim", rect=part_uv("laptop_keys")); mb.quad((.05, .122, z), (-.05, .122, z), (-.05, .060, z), (.05, .060, z), "rt_trim", rect=part_uv("touchpad"))
        lean = math.degrees(math.atan2(.035, .245))
        with mb.at((0, -.112, t), (lean, 0, 0)):
            h = .27 - t; th = .016 if gun else .008; mb.box(-X, X, -th, 0, .004, h, c, bev=b); mb.quad((X - .008, .0004, .012), (-X + .008, .0004, .012), (-X + .008, .0004, h - .006), (X - .008, .0004, h - .006), "@black"); mb.quad((.170, .0010, .026), (-.170, .0010, .026), (-.170, .0010, h - .018), (.170, .0010, h - .018), "screen_laptop", rect=(0, 0, 1, 1)); mb.quad((-.15, -th - .0004, .03), (.15, -th - .0004, .03), (.15, -th - .0004, h - .03), (-.15, -th - .0004, h - .03), "sign_mask", rect=au.sign("laptop_stickers"))
            if L == 0: mb.cyl((0, .0010, h - .010), (0, .0016, h - .010), .003, "@glow:led_green", 6)
            if gun and L < 2: [mb.box(sx * X - .010, sx * X + .010, -th - .006, .006, zz - .018, zz + .018, "@black", bev=.004 if L == 0 else 0) for sx in (-1, 1) for zz in (.020, h - .014)]
        if L < 2:
            for sx in (-1, 1): mb.cyl((sx * .13 - .03, -.115, t + .002), (sx * .13 + .03, -.115, t + .002), .007, k, 8, lo=5)
            for sx in (-1, 1): [mb.box(sx * .16 - .012, sx * .16 + .012, y - .006, y + .006, 0, .004, "@black", faces="xXyY") for y in (-.09, .11)]
            mb.quad((.1904, -.02, .007), (.1904, .10, .007), (.1904, .10, t - .004), (.1904, -.02, t - .004), "rt_trim", rect=part_uv("ports"))
            if gun:
                [mb.box(sx * X - .010, sx * X + .008, y - .016, y + .016, 0, t + .004, "@black", bev=.004 if L == 0 else 0) for sx in (-1, 1) for y in (.128, -.106)]
                mb.tube(bend([(-.07, .140, .016), (-.07, .165, .016), (.07, .165, .016), (.07, .140, .016)], .012, 3), .006, "@black", 7)
            else:
                mb.box(-.1905, -.215, .02, .038, .006, .013, "@black", bev=.001); mb.cyl((-.208, .029, .012), (-.208, .029, .085), .0035, "@black", 7); mb.cyl((-.208, .029, .085), (-.208, .029, .090), .0055, "@glow:led_red", 7); mb.box(-X, X, .1396, .1408, .008, .012, "@tag", faces="Y")
    return f
for n, g in (("laptop_gun", True), ("laptop_tech", False)): T[n] = (lambda n, g: lambda: publish(n, lods(laptop(g)), dist=(5, 12, 1e9), sockets={"screen": ((0, -.128, .15), (0, 0, 0))}, ao_len=.10, grime=.25, floor=.1, lm=False))(n, g)
if __name__ == "__main__": run(T)
