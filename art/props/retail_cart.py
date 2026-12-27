"""The shopping cart and everything around it: cart, cart_row, cart_corral, basket_stack and the title screen cart.
  blender -b --factory-startup -P art/props/retail_cart.py [-- cart cart_row cart_corral basket_stack cart_title]
Handle at -Y, nose at +Y. Every wire is a real bent rod up to LOD1; far away the basket becomes four cut-out cards."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
R0, R1 = -.345, .470                                         # basket rim from rear to nose (y)
lerp = lambda a, b, t: a + (b - a) * t
def rim(t): return lerp(.262, .212, t), lerp(R0, R1, t), lerp(.955, .915, t)                     # half width, y, z
def floor(t): return lerp(.226, .180, t), lerp(-.322, .420, t), lerp(.498, .572, t)
def side(t, f): a, b = floor(t), rim(t); return tuple(lerp(p, q, f) for p, q in zip(a, b))
SOCK = {"handle_l": ((.2, -.465, 1.005), (0, 0, 0)), "handle_r": ((-.2, -.465, 1.005), (0, 0, 0)), "basket": ((0, .03, .50), (0, 0, 0))}

def dents(seed, amount=1.0):
    """Pushes the basket around: a kicked-in side, a bent nose corner, a sagging floor."""
    r = random.Random(seed); hits = [(Vector((s * .24, r.uniform(-.2, .35), r.uniform(.62, .86))), r.uniform(.09, .16), Vector((-s * r.uniform(.012, .032), r.uniform(-.006, .006), r.uniform(-.008, .004)))) for s in (1, 1, -1)] + [(Vector((r.choice((-1, 1)) * .20, .46, .90)), .13, Vector((r.uniform(-.02, .02), -r.uniform(.015, .035), -.012)))]
    def f(p):
        v = Vector(p); o = v.copy()
        if v.z > .44:
            for c, rad, d in hits: o += d * amount * math.exp(-((v - c).length / rad) ** 2)
            o.z -= .010 * amount * math.exp(-(v.x / .15) ** 2 - ((v.y - .05) / .3) ** 2) * (v.z < .60)
        return o
    return f
def deform(mb, start, f):
    m = mb.stack[-1]; inv = m.inverted()
    for i in range(start, len(mb.V)): mb.V[i] = tuple(m @ f(inv @ Vector(mb.V[i])))

def caster(mb, x, y, top, yaw, old=False, m="rt_zinc"):
    """Stamped fork, plate, axle and a gray rubber wheel. (x, y) is the swivel axis."""
    R, W, L = .0625, .030, mb.lod; gray = "@m_dgray" if not old else "@soot"
    with mb.at((x, y, 0), (0, 0, yaw)):
        cy = -.026                                           # trail
        if L == 2: mb.box(-W / 2, W / 2, cy - R * .8, cy + R * .8, 0, top - .01, gray, faces="xXyY"); return
        u = part_uv("wheel"); n = mb.segs(16, 8); cx, cz = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2; du, dv = (u[2] - u[0]) / 2, (u[3] - u[1]) / 2
        with mb.at((0, cy, R), (0, 90, 0)):
            mb.rev([(R - .004, -W / 2), (R, -W / 2 + .005), (R, W / 2 - .005), (R - .004, W / 2)] if L == 0 else [(R, -W / 2), (R, W / 2)], gray, 16, lo=8, smooth=60)
            for s in (-1, 1): P = [((R - .004) * math.cos(i * math.tau / n), (R - .004) * math.sin(i * math.tau / n), s * W / 2) for i in range(n)]; mb.poly(P, (0, 0, s), "rt_trim", uv=lambda p: (cx + p.x / (R - .004) * du, cz + p.y / (R - .004) * dv))
        for s in (-1, 1):                                    # fork cheeks
            x0, x1 = s * (W / 2 + .004), s * (W / 2 + .0072); P = [(cy - .017, R - .016), (cy + .017, R - .016), (cy + .020, R + .012), (.030, top - .012), (-.032, top - .012), (cy - .020, R + .012)]
            mb.poly([(x1, a, b) for a, b in P], (s, 0, 0), m)
            if L == 0:
                mb.poly([(x0, a, b) for a, b in P], (-s, 0, 0), m)
                for i in range(6): a, b = P[i], P[(i + 1) % 6]; q = [(x0, *a), (x1, *a), (x1, *b), (x0, *b)]; mb.poly(q, (0, (a[0] + b[0]) / 2 - cy * .5, (a[1] + b[1]) / 2 - .09), m)
                mb.cyl((x1, cy, R), (x1 + s * .006, cy, R), .0085, "@metal:steel", 6)
        mb.box(-.027, .027, -.034, .032, top - .014, top - .009, m, bev=0, faces="xXyYZz"); mb.cyl((0, 0, top - .010), (0, 0, top + .008), .016 if L == 0 else .02, m, 10, caps=(False, True))

def cart(mb, seed=1, old=False, thick=1.0, nested=False, sleeve=True, tray=True, gate=True, plate=True):
    """mb.lod picks the detail. nested = leave out what the next cart in a row hides."""
    L = mb.lod; m = "rt_zrust" if old else "rt_zinc"; m2 = "rt_zrust"; r = random.Random(seed); start = len(mb.V); th = thick * (1.3 if L == 1 else 1.0)
    def wire(P, rad, s=5, mat=None, b=None, n=2): mb.tube(bend(P, b, n if L == 0 else 1) if b else P, rad * th, mat or m, s, k=2.0)
    frame = lambda: "rt_zrust" if (old or r.random() < .16) else "rt_zinc"
    if L < 2:
        n = 29
        for i in range(n):                                   # U shaped wires: left rim, floor, right rim
            t = .012 + .972 * (i / (n - 1)); a, b = rim(t), floor(t); j = r.gauss(0, .0012)
            if nested and i > n * .45 and i % 2: continue
            wire([(-a[0], a[1] + j, a[2]), (-b[0], b[1], b[2]), (b[0], b[1], b[2]), (a[0], a[1] - j, a[2])], .0024, 5, frame(), .028)
        for i in range(13):                                  # length wires: floor, then up the nose
            k = i / 6 - 1; a, b, c = floor(0), floor(1), rim(1)
            wire([(k * a[0] * .95, a[1], a[2] - .005), (k * b[0] * .95, b[1] + .004, b[2] - .005), (k * c[0] * .93, c[1] + .004, c[2])], .0024, 5, frame(), .028)
        for f, rad, inn in ((.0, .0034, 0), (.31, .0028, 1), (.60, .0028, 1), (.86, .0028, 1), (1.0, .0052, 0)):              # hoops around both sides and the nose
            a, b = side(0, f), side(1, f); e = .0045 if inn else 0; back = -.425 if f in (.0, 1.0) else a[1]; wire([(a[0] + e, back, a[2]), (a[0] + e, a[1], a[2]), (b[0] + e, b[1] + e, b[2]), (-b[0] - e, b[1] + e, b[2]), (-a[0] - e, a[1], a[2]), (-a[0] - e, back, a[2])], rad, 7 if rad > .005 else 5, None, [.02, .055, .055, .02], 3)
        if gate:                                             # swinging rear gate with the child seat folded flat against it
            A, B = rim(0), floor(0); G = lambda k, f, o=0: (k * lerp(B[0] - .012, A[0] - .012, f), lerp(B[1] + .006, A[1] + .010, f) + o, lerp(B[2], A[2] - .012, f))
            for i in range(15): k = i / 7 - 1; wire([G(k, .02), G(k, 1)], .0022, 4)
            for f, rad in ((.02, .0036), (.36, .0026), (.68, .0026), (1, .0044)): wire([G(-1, f, .003), G(1, f, .003)], rad, 5)
            for i in range(9): k = (i / 4 - 1) * .80; wire([G(k, .40, .038), G(k, .90, .028)], .0022, 4)                                  # seat back
            for f in (.40, .90): wire([G(-.80, f, .010), G(-.80, f, .038 - .02 * (f - .4)), G(.80, f, .038 - .02 * (f - .4)), G(.80, f, .010)], .0034, 5, None, .015)
            p = [G(-.60, .42, -.0065), G(.60, .42, -.0065), G(.60, .86, -.0065), G(-.60, .86, -.0065)]; C = sum((Vector(q) for q in p), Vector()) / 4
            with mb.at(C, (4.5, 0, 0)):
                mb.box(-.166, .166, -.004, .004, -.104, .104, "@evergreen", bev=.003, rects={"y": au.sign("cart_flap")}, mats={"y": "sign"})
                if L == 0: [mb.box(sx * .12 - .016, sx * .12 + .016, -.008, .008, .096, .118, "@evergreen", bev=.003) for sx in (-1, 1)]
        if plate and not nested:                             # sign plate on the nose
            a, b = side(1, .60), side(1, .84); w = .165; mb.quad((w, a[1] + .012, a[2]), (-w, a[1] + .012, a[2]), (-w, b[1] + .012, b[2]), (w, b[1] + .012, b[2]), "sign_mask", rect=au.sign("logo_sign")); mb.quad((w, a[1] + .0105, a[2]), (-w, a[1] + .0105, a[2]), (-w, b[1] + .0105, b[2]), (w, b[1] + .0105, b[2]), "@evergreen"); mb.quad((-w, a[1] + .010, a[2]), (w, a[1] + .010, a[2]), (w, b[1] + .010, b[2]), (-w, b[1] + .010, b[2]), "@m_white")
        for sx in (-1, 1):                                   # plastic corner guards on the nose
            c = rim(1); mb.tube(bend([(sx * (c[0] + .001), c[1] - .075, c[2] + .003), (sx * (c[0] + .001), c[1] + .001, c[2]), (sx * (c[0] - .075), c[1] + .001, c[2])], .055, 4 if L == 0 else 2), .0095, "@evergreen", 6, caps=True)
    else:                                                    # cut-out cards
        k = 4.0; q = []
        for sx in (-1, 1): q.append([(sx * floor(1)[0], *floor(1)[1:]), (sx * floor(0)[0], *floor(0)[1:]), (sx * rim(0)[0], *rim(0)[1:]), (sx * rim(1)[0], *rim(1)[1:])])
        q.append([(p[0], p[1], p[2]) for p in ((.18, .42, .572), (-.18, .42, .572), (-.212, .47, .915), (.212, .47, .915))]); q.append([(.226, -.322, .498), (-.226, -.322, .498), (-.18, .42, .572), (.18, .42, .572)]); q.append([(-.226, -.322, .498), (.226, -.322, .498), (.262, -.345, .955), (-.262, -.345, .955)])
        for a, b, c, d in q: w = (Vector(b) - Vector(a)).length; h = (Vector(d) - Vector(a)).length; mb.quad(a, b, c, d, "rt_wire", rect=(0, 0, w * k, h * k))
        for sx in (-1, 1): mb.box(sx * .262 - .006, sx * .262 + .006, R0, R1, .925, .940, m, faces="xXZ")
        mb.box(-.166, .166, -.360, -.352, .66, .87, "sign", faces="yY", rects={"y": au.sign("cart_flap")})
    deform(mb, start, dents(seed + 5, 1.7 if old else 1.0))
    # frame: one tube from the left nose caster to the handle and down again
    H = [(.150, .428, .168), (.156, .385, .160), (.236, -.300, .172), (.243, -.372, .200), (.247, -.412, .62), (.249, -.432, .90), (.249, -.462, .990)]; P = H + [(-x, y, z) for x, y, z in H[::-1]]; rr = [.04, .30, .07, .20, .20, .05] ; rr = rr + [.05] + rr[::-1][:-1] + [.04]
    rr = [.04, .30, .07, .25, .25, .055, .055, .25, .25, .07, .30, .04]
    mb.tube(bend(P, rr, 4 if L == 0 else 2), .0125, m, 9 if L == 0 else 6, k=2.0, lo=4 if L else 3, up=(0, 0, 1))
    hy, hz = -.4585, .9885
    if L < 2 or not nested:
        mb.cyl((.198, hy, hz), (-.198, hy, hz), .0185, "@evergreen", 12, caps=(True, True), bev=.004 if L == 0 else 0, lo=6)
        lab = au.sign("cart_handle"); n = 5 if L == 0 else 2; a0, a1 = 78, 208                         # label faces up and toward the shopper
        mb.grid(1, n, lambda u, v: (-.186 + .372 * u, hy - .0193 * math.sin(math.radians(lerp(a1, a0, v) - 90)), hz + .0193 * math.cos(math.radians(lerp(a1, a0, v) - 90))), "sign", rect=lab)
    if L < 2:
        for sx in (-1, 1): mb.cyl((sx * .198, hy, hz), (sx * .212, hy, hz), .0165, "@charcoal", 10, lo=5)
        for y, z, x in ((.392, .160, .155), (-.285, .170, .234)): mb.cyl((-x, y, z), (x, y, z), .010, m, 7, caps=(False, False), lo=4)       # cross tubes
        mb.cyl((-.245, -.402, .497), (.245, -.402, .497), .008, m, 6, caps=(False, False)); wire([(-.1865, .10, .166), (-.192, .315, .553), (.192, .315, .553), (.1865, .10, .166)], .0078, 7, m, .035, 3)               # basket struts
        for sx in (-1, 1): mb.cyl((sx * .150, .424, .140), (sx * .150, .424, .192), .025, "@evergreen", 12, bev=.006, lo=6)                                                                        # nose bumpers
        if L == 0:
            for sx in (-1, 1):
                for z in (.499, .952): mb.cyl((sx * (.224 if z < .6 else .258), -.424, z), (sx * .249, -.424, z), .0065, m, 6)
                mb.cyl((sx * .247, -.4245, .70), (sx * .2620, -.4245, .70), .006, "@metal:steel", 6)
    if tray:
        T = lambda t: (lerp(.222, .158, t), lerp(-.27, .375, t), lerp(.176, .168, t))
        if L < 2:
            for i in range(8 if L == 0 else 6): k = (i / (7 if L == 0 else 5)) * 2 - 1; a, b = T(0), T(1); wire([(k * a[0] * .93, a[1], a[2]), (k * b[0] * .93, b[1], b[2])], .0027, 4, m2 if r.random() < .4 or old else m)
            for t in (.03, .34, .66, .97): a = T(t); wire([(-a[0], a[1], a[2] - .005), (a[0], a[1], a[2] - .005)], .0032, 4, m2 if r.random() < .4 or old else m)
        else: a, b = T(0), T(1); mb.quad((a[0], a[1], a[2]), (-a[0], a[1], a[2]), (-b[0], b[1], b[2]), (b[0], b[1], b[2]), "rt_wire", rect=(0, 0, 1.6, 2.6))
    for x, y, a in ((.150, .412, r.uniform(-70, 70)), (-.150, .412, r.uniform(-70, 70)), (.222, -.262, 0), (-.222, -.262, 0)):
        if nested and y > 0 and L: continue
        caster(mb, x, y, .158 if y > 0 else .168, a, old, m)

def one():
    lods = [MB(i, 1) for i in range(3)]; [cart(m, 1) for m in lods]; publish("cart", lods, (9, 24, 1e9), SOCK, ao_len=.12, grime=.5, floor=.5, min_ao=.35)
def row_():
    n = 6; step = .248; lods = []
    for L in range(3):
        mb = MB(L, 3)
        for i in range(n):
            y = -1.1 + .48 + i * step
            with mb.at((random.Random(i).gauss(0, .004), y, 0), (0, 0, random.Random(i + 9).gauss(0, .5))):
                with mb.set(lod=(max(L, 1) if L == 0 else 2) if i else L): cart(mb, 20 + i, thick=.8 if L == 0 and i else 1, nested=i < n - 1, plate=i == n - 1, gate=i == 0 or L == 0)
        lods.append(mb)
    publish("cart_row", lods, (13, 26, 1e9), ao_len=.12, grime=.5, floor=.5, min_ao=.35)

def corral():
    lods = []
    for L in range(3):
        mb = MB(L, 5); R = .0255; X, Y0, Y1 = 1.07, -2.46, 2.46
        for z, b in ((1.06, .18), (.58, .02)):               # U shaped rails, open toward +Y
            mb.tube(bend([(X, Y1, z), (X, Y0, z), (-X, Y0, z), (-X, Y1, z)], b, 5 if L == 0 else 2), R, "metal_galv", 12 if L == 0 else 7, caps=True, lo=5)
        for sx in (-1, 1):
            mb.tube(bend([(sx * X, Y1, 1.06), (sx * X, Y1 + .035, 1.06), (sx * X, Y1 + .035, .02)], .03, 3), R, "metal_galv", 12, lo=5)
            for y in (Y0 + .22, 0.0, Y1 + .035):
                if y < 2: mb.cyl((sx * X, y, 0), (sx * X, y, 1.05), R, "metal_galv", 12, caps=(False, False), lo=5)
                if L < 2:
                    mb.box(sx * X - .075, sx * X + .075, y - .06, y + .06, 0, .010, "metal_galv", bev=.003, faces="xXyYZ")
                    if L == 0: [mb.cyl((sx * X + a, y + b, .010), (sx * X + a, y + b, .022), .010, "@metal:dzinc", 6, caps=(False, True)) for a in (-.055, .055) for b in (-.04, .04)]
            if L < 2: mb.box(sx * X - .028, sx * X + .028, Y1 - .55, Y1 - .10, 1.03, 1.09, "@safety", bev=.006)
        s = au.sign("cart_return"); z0, z1 = .235, 1.035; mb.box(-.60, .60, Y0 - .034, Y0 - .028, z0, z1, "sign", faces="yYxXzZ", bev=.002, rects={"y": s}, mats={"Y": "metal_galv", "X": "metal_galv", "x": "metal_galv", "Z": "metal_galv", "z": "metal_galv"})
        mb.quad((.60, Y0 + .031, z0), (-.60, Y0 + .031, z0), (-.60, Y0 + .031, z1), (.60, Y0 + .031, z1), "sign", rect=s); mb.quad((-.60, Y0 + .028, z0), (.60, Y0 + .028, z0), (.60, Y0 + .028, z1), (-.60, Y0 + .028, z1), "metal_galv")
        if L == 0: [mb.cyl((x, Y0 + .031, z), (x, Y0 + .037, z), .011, "@metal:steel", 7, caps=(False, True)) for x in (-.55, .55) for z in (.585, 1.0)]
        lods.append(mb)
    publish("cart_corral", lods, (14, 34, 1e9), ao_len=.25, grime=.45, floor=.55)

def baskets():
    """Hand baskets nested on a low wire stand."""
    lods = []; u = part_uv("basket")
    for L in range(3):
        mb = MB(L, 6); r = mb.rng; n = 5
        for sx in (-1, 1): mb.tube(bend([(sx * .17, -.14, .012), (sx * .17, -.14, .07), (sx * .17, .14, .07), (sx * .17, .14, .012)], .02, 2), .006, "rt_zinc", 5)
        for y in (-.12, .12): mb.cyl((-.17, y, .070), (.17, y, .070), .005, "rt_zinc", 5, caps=(False, False))
        for i in range(n):
            z = .075 + i * .046; c = "@evergreen" if i % 3 else "@tag"; a, b, A, B, h = .185, .125, .212, .147, .195
            with mb.at((r.gauss(0, .003), r.gauss(0, .003), z), (0, 0, r.gauss(0, 1.2))):
                lo = 0 if i == 0 else .74                    # only the rims of the upper ones show
                P = lambda x, y, f: (x * lerp(a, A, f), y * lerp(b, B, f), h * f)
                for q in (((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1)), ((1, -1), (1, 1))):
                    (x0, y0), (x1, y1) = q; vv = lerp(u[1], u[3], lo); mb.quad(P(x0, y0, lo), P(x1, y1, lo), P(x1, y1, .97), P(x0, y0, .97), "rt_trim", rect=(u[0], vv, u[2], u[3]))
                    if i == n - 1: mb.quad(P(x1 * .97, y1 * .97, .05), P(x0 * .97, y0 * .97, .05), P(x0 * .97, y0 * .97, .97), P(x1 * .97, y1 * .97, .97), "rt_trim", rect=(u[0], u[1], u[2], u[3]))
                if i == n - 1: mb.quad(P(1, -1, .05), P(-1, -1, .05), P(-1, 1, .05), P(1, 1, .05), "rt_trim", rect=(u[0], u[1], u[2], u[3]))
                if i == 0: mb.quad(P(-1, -1, 0), P(1, -1, 0), P(1, 1, 0), P(-1, 1, 0), c)
                k = .010; ring = [(A + k, B + k), (-A - k, B + k), (-A - k, -B - k), (A + k, -B - k)]
                if L < 2:
                    out = [Vector((x, y, 0)) for x, y in ring]
                    mb.tube([(p.x, p.y, h - .004) for p in bend([Vector((0, B + k, 0))] + out[1:3] + out[3:] + out[:1] + [Vector((0, B + k, 0))], .03, 3 if L == 0 else 1)], .0085, c, 5, k=2)
                if L < 2:
                    for s, y in ((1, .012), (-1, -.012)):    # handles folded down onto the rim
                        if i == n - 1: mb.tube(bend([(-A - .004, 0, h), (-A - .004, s * .055, h + .016), (-A - .004 + .05, s * (B - .012), h + .010), (A + .004 - .05, s * (B - .012), h + .010), (A + .004, s * .055, h + .016), (A + .004, 0, h)], .03, 3), .0045, "@charcoal", 5)
        lods.append(mb)
    publish("basket_stack", lods, (8, 18, 1e9), ao_len=.12, grime=.4, floor=.3)

TIES = (.045, .35, .67, .93)                                  # where wire ties hold the banner on the rim (share of its width)
def drape(mb, nu=64, nv=90, seed=4):
    """The banner over the right hand rim: heavy wet cloth, pulled at its ties, pleats that deepen toward the bottom, the front corner slipped off."""
    W, H, ry = .62, .85, rim(.40)[1]; ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a)))); q = .0085; r = random.Random(seed); ph = [r.uniform(0, 6.28) for _ in range(8)]
    def P(u, v):                                             # u 0..1 toward the nose, v 1 = top hem
        s = (1 - v) * H; fold = .072 + .012 * math.sin(u * 9 + 1) - .115 * ss(u, .66, 1.0); a = s - fold; y = ry + (u - .5) * W; rx, _, rz = rim((y - R0) / (R1 - R0)); d = max(0, a)
        g = ss(d, .02, .72); w1 = 2 * math.pi * (3.1 * u + .25 * d) + ph[0]; w2 = 2 * math.pi * (6.6 * u - .5 * d) + ph[1]; w3 = 2 * math.pi * (1.3 * u + .4 * d) + ph[2]
        A1, A2, A3 = .0035 + .015 * g, .0016 + .0055 * g, .002 + .014 * g * g; off = A1 * (1 + math.cos(w1)) + A2 * (1 + math.cos(w2)) + A3 * (1 + math.cos(w3))
        for t in TIES:                                       # tension wrinkles fan out below every tie
            du, dz = (u - t) * W, d + .004; R = math.hypot(du, dz); th = math.atan2(du, dz); off += .0065 * math.exp(-R / .13) * min(1, R / .03) * (1 + math.cos(th * 9 + ph[3]))
        off += .002 * math.sin(u * 47 + d * 23) * math.sin(d * 61 + u * 9) + .004 * g * math.sin(u * 23 + d * 31 + 2); curl = ss(d, .52, .80); off += curl * .030 * math.sin(u * 8.5 + ph[4])
        if a < -q * 1.5708: x = rx - q - .004 - .10 * (-a) - off * .5; z = rz - (-a - q * 1.5708); y -= .02 * a
        elif a < q * 1.5708: x = rx + q * math.sin(a / q); z = rz + q * math.cos(a / q)
        else: x = rx + q + off - .018 * ss(d, .05, .45); z = rz - (a - q * 1.5708) * (1 - .022 * g)
        y += -.045 * d - A1 * 1.1 * math.sin(w1 * 2) * .5 - A2 * math.sin(w2 * 2) * .5 - (u - .5) * .040 * g
        if u > .86 and a > 0: k = ss(u, .86, 1) * math.exp(-d / .16); z -= .030 * k; x += .022 * k; y -= .012 * k     # loose corner droops
        return (x, y, z)
    mb.grid(nu, nv, P, "rt_banner", smooth=180); return P

def title():
    """Old, wet and rusty, seen from its right side on the title screen."""
    lods = []
    for L in range(2):
        mb = MB(0, 77)
        with mb.set(wet=.75, dirt=.30): cart(mb, 77, old=True)
        with mb.set(wet=.85, dirt=.05):
            P = drape(mb) if L == 0 else drape(mb, 30, 42)
        if L == 0:
            for k in TIES:                                   # wire ties twisted through the cloth
                y = rim(.40)[1] + (k - .5) * .62; x, yy, z = rim((y - R0) / (R1 - R0)); mb.tube([(x + .0135 * math.cos(a), yy + .001 * math.sin(a * 2), z + .0135 * math.sin(a)) for a in [i * math.tau / 10 for i in range(10)]], .0017, "rt_zrust", 5, closed=True); mb.tube([(x + .013, yy, z + .004), (x + .024, yy + .006, z + .012), (x + .031, yy + .003, z + .003)], .0015, "rt_zrust", 4); mb.tube([(x + .013, yy + .002, z + .002), (x + .022, yy - .007, z + .008), (x + .030, yy - .010, z + .013)], .0015, "rt_zrust", 4)
        mb.lod = L; lods.append(mb)
    publish("cart_title", lods, (12, 1e9), SOCK, ao_len=.14, grime=.5, floor=.5, min_ao=.30)

T = dict(cart=one, cart_row=row_, cart_corral=corral, basket_stack=baskets, cart_title=title)
if __name__ == "__main__": run(T)
