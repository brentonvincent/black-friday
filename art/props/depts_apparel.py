"""Apparel: clothes_round, clothes_rail, fitting_booth, shirt_table. Garments are sewn from two flat panels and hung on a hanger by cloth simulation.
blender -b --factory-startup -P art/props/depts_apparel.py -- [names]          (mannequins: depts_sculpt.py)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_soft import *
from mathutils.geometry import delaunay_2d_cdt

def turn(o):
    """The same sheet seen from its other side: faces, texture and normals."""
    o.F = [f[::-1] for f in o.F]; o.UV = [u[::-1] for u in o.UV]; o.N = {k: [tuple(-c for c in n) for n in v[::-1]] for k, v in o.N.items()}
def twin(ob): o = ob.copy(); bpy.context.scene.collection.objects.link(o); return o
# ------------------------------------------------------------------------------------------------ sewing
class Garment:
    """half = right half of the pattern, from the neck point round to the hem: [(x, z, seam)], seam says whether the edge that STARTS here is sewn."""
    def __init__(s, key, half, neck=(.10, .025), step=.030, frames=70, mass=.22, bend_=.6, tension=18, thick_=.004, gap=.030, tris=(230, 90, 44), rough=0.0, drop=None, cols=()):
        s.key = key; N = half[0]; r = random.Random(key); pts, tag = [], []
        def walk(a, b, t):
            n = max(1, int(round(math.dist(a[:2], b[:2]) / step)))
            for i in range(n): pts.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)); tag.append(t)
        for a, b in zip(half, half[1:]): walk(a, b, a[2])
        R, Rt = pts, tag; pts, tag = [], []; H = half[-1]; walk((H[0], H[1]), (-H[0], H[1]), 0); hem = pts; L = [(-x, z) for x, z in R[::-1]]; Lt = Rt[::-1]; m = max(3, int(N[0] * 2 / step))
        back = [(-N[0] + 2 * N[0] * i / m, -neck[1] * math.sin(math.pi * i / m)) for i in range(1, m)]; fr = [(-N[0] + 2 * N[0] * i / m, -neck[0] * math.sin(math.pi * i / m) ** .8) for i in range(1, m)]; seam_l = [(-H[0], H[1])] if False else []
        loop = R + hem + L + back; tags = Rt + [0] * len(hem) + [Lt[-1 - 0]] * 0 + Lt + [0] * len(back); nR, nH, nL = len(R), len(hem), len(L); b = len(loop)
        V = [Vector(p) for p in loop] + [Vector(p) for p in fr]; E = [(i, (i + 1) % b) for i in range(b)]; ring = [b - len(back) - 1] + list(range(b, b + len(fr))) + [0]; E += list(zip(ring, ring[1:]))
        xs = max(p[0] for p in loop); z0 = min(p[1] for p in loop); poly = loop; h = step * .92; B = [(Vector(loop[i]), Vector(loop[(i + 1) % b])) for i in range(b)]
        def inside(x, z):
            c = False
            for (a, d) in B:
                if (a.y > z) != (d.y > z) and x < (d.x - a.x) * (z - a.y) / (d.y - a.y) + a.x: c = not c
            return c
        def dist(x, z): return min((Vector((x, z)) - (a + (d - a) * max(0, min(1, (Vector((x, z)) - a).dot(d - a) / max((d - a).length_squared, 1e-12))))).length for a, d in B)
        z = z0; row = 0
        while z < 0:
            x = -xs + (h / 2 if row % 2 else 0)
            while x < xs:
                p = (x + r.uniform(-.1, .1) * h, z + r.uniform(-.1, .1) * h)
                if inside(*p) and dist(*p) > h * .55: V.append(Vector(p))
                x += h
            z += h * .866; row += 1
        O = delaunay_2d_cdt([tuple(v) for v in V], E, [list(range(b))], 1, 1e-6); P2 = [tuple(v) for v in O[0]]; T = [tuple(f) for f in O[2]]; orig = O[3]
        sewn = set()
        for i, src_ in enumerate(orig):
            for q in src_:
                if q < b:
                    if q < nR and (R and tags[q]) or q == 0: sewn.add(i)
                    elif nR + nH <= q < nR + nH + nL and (Lt[q - nR - nH]): sewn.add(i)
                    if q == nR or (0 < q < nR and tags[q - 1]): sewn.add(i)
                    if nR + nH <= q < nR + nH + nL and q + 1 < nR + nH + nL and Lt[min(q - nR - nH + 1, nL - 1)] and False: sewn.add(i)
        mir = {(round(-p[0], 4), round(p[1], 4)) for i, p in enumerate(P2) if i in sewn}; sewn |= {i for i, p in enumerate(P2) if (round(p[0], 4), round(p[1], 4)) in mir}
        fcurve = lambda x: -neck[0] * math.sin(math.pi * (x / (2 * N[0]) + .5)) ** .8 if abs(x) < N[0] else 9
        bulge = [min(gap, dist(*p) * .6) for p in P2]; ix, W, F, U, s.pat = {}, [], [], [], []
        for sd in (1, -1):
            for t in T:
                c = [sum(P2[i][k] for i in t) / 3 for k in (0, 1)]
                if sd > 0 and abs(c[0]) < N[0] and c[1] > fcurve(c[0]): continue
                f = []
                for i in t:
                    k = (i, 0) if i in sewn else (i, sd)
                    if k not in ix: ix[k] = len(W); W.append((P2[i][0], 0 if i in sewn else sd * bulge[i] + r.uniform(-1, 1) * rough, P2[i][1])); s.pat.append((P2[i][0], P2[i][1], k[1]))
                    f.append(ix[k])
                a, d, e = (Vector(W[i]) for i in f); n_ = (d - a).cross(e - a); f = f if n_.y * sd > 0 else f[::-1]; F.append(f); U.append([(-s.pat[i][0] * sd * 2 + (.37 if sd < 0 else 0), s.pat[i][1] * 2) for i in f])
        ob = new_ob(key, W, F, U); S = half[1]
        if drop:                                             # thrown on the floor instead of hung up
            for v in ob.data.vertices: v.co = drop(v.co)
            simulate(key, ob, list(cols), frames=frames, mass=mass, tension=tension, bend_=bend_, damp=1.5, dist=.004, quality=7, self_=True); s.ob = ob; s.c = {}; s.tris = tris; s.sheet_ = Fine(twin(ob)); thick(ob, thick_) if thick_ else None; s.fine = Fine(ob) if thick_ else s.sheet_; return
        line = [(-S[0] * .93, 0, S[1] - .012), (-N[0], 0, -.014), (0, 0, .002), (N[0], 0, -.014), (S[0] * .93, 0, S[1] - .012)]; col = MB(0, 1); col.tube(bend(line, .05, 3), .009, "x", 8, closed=False)
        pin = {i: 1.0 for i, (x, z, k) in enumerate(s.pat) if k == 0 and (abs(abs(x) - N[0]) < .004 and z > -.01 or abs(abs(x) - S[0]) < .02 and abs(z - S[1]) < .012)}
        simulate(key, ob, [collider(col.V, col.F, thick=.003)], frames=frames, pin=pin, mass=mass, tension=tension, bend_=bend_, damp=1.5, dist=.003, quality=8); s.line = line; s.neck = neck; s.N = N; s.S = S; s.sheet = [tuple(v.co) for v in ob.data.vertices]; s.ob = ob; s.tris = tris; s.c = {}; s.thick = thick_
        s.sheet_ = Fine(twin(ob)); thick(ob, thick_) if thick_ else None          # thin cloth stays one sheet (its materials are two-sided); from afar everything is only the outside
        s.fine = Fine(ob) if thick_ else s.sheet_; HV = s.fine.hv; s.have = s.fine.have
        ys = sorted(v.y for v in HV); xs_ = sorted(v.x for v in HV); print(f"     garment {key}: {s.have} tris, x {xs_[0]:.2f}..{xs_[-1]:.2f}, y {ys[0]:.3f}..{ys[-1]:.3f}, z {min(v.z for v in HV):.2f}")
    def at(s, x, z, sd):
        """Where a point of the pattern hangs after the simulation: (position, outward normal)."""
        q = sorted(((p[0] - x) ** 2 + (p[1] - z) ** 2, i) for i, p in enumerate(s.pat) if p[2] in (0, sd))[:4]; w = [1 / (d + 1e-6) for d, _ in q]; k = sum(w); p = Vector(); 
        for (d, i), a in zip(q, w): p += Vector(s.sheet[i]) * (a / k)
        return p
    def mesh(s, lod, squeeze, fine):
        k = (lod, squeeze, fine)
        if k not in s.c:
            m = (s.sheet_ if lod else s.fine).coarse(s.tris[min(lod, len(s.tris) - 1)] * (3.2 if fine and lod == 0 else 2 if fine and lod == 1 else 1), soft=100)
            if squeeze: m.V = [(x, squeeze * math.tanh(y / squeeze), z) for x, y, z in m.V]
            s.c[k] = m
        return s.c[k]
    def put(s, mb, M_, mat, squeeze=0, fine=False, back=False):
        o = s.mesh(mb.lod, squeeze, fine); q = o.M; o.M = [mat] * len(q); mb.merge(o, M_); o.M = q

G = {}
def garment(k):
    if k in G: return G[k]
    if k == "tee": G[k] = Garment(k, [(.085, 0, 1), (.215, -.050, 1), (.325, -.200, 0), (.262, -.245, 1), (.222, -.205, 1), (.228, -.68, 0)], mass=.16, bend_=.25, thick_=0, tris=(300, 120, 50))
    if k == "shirt": G[k] = Garment(k, [(.080, 0, 1), (.215, -.055, 1), (.350, -.58, 0), (.268, -.60, 1), (.226, -.235, 1), (.236, -.74, 0)], neck=(.07, .02), mass=.20, bend_=.4, thick_=0, tris=(300, 110, 48))
    if k == "knit": G[k] = Garment(k, [(.095, 0, 1), (.220, -.055, 1), (.372, -.56, 0), (.292, -.585, 1), (.236, -.25, 1), (.244, -.66, 0)], neck=(.075, .025), mass=.45, bend_=3, thick_=.010, gap=.035)
    if k == "coat": G[k] = Garment(k, [(.085, 0, 1), (.232, -.060, 1), (.386, -.60, 0), (.292, -.625, 1), (.248, -.27, 1), (.292, -1.02, 0)], neck=(.09, .02), step=.036, mass=.55, bend_=4, thick_=.012, gap=.040)
    if k == "puffer": G[k] = Garment(k, [(.090, 0, 1), (.240, -.060, 1), (.392, -.57, 0), (.276, -.595, 1), (.252, -.27, 1), (.262, -.70, 0)], neck=(.06, .02), step=.034, mass=.30, bend_=6, thick_=.030, gap=.050)
    return G[k]
LONG = dict(tee=.69, shirt=.75, knit=.68, coat=1.03, puffer=.72)
def jeans(mb, m, mat, r=random):
    """Trousers folded over the hanger bar (origin, along X): two flattened legs lying on each other, swept over the bar."""
    L = mb.lod; w = .185; nu = 10 if L == 0 else 6; k1, k2, k3 = r.uniform(0, 6), r.uniform(0, 6), r.uniform(-.02, .02)
    path = [(.024, -.54 + k3), (.022, -.42), (.021, -.27), (.020, -.12), (.018, -.03), (0, .012), (-.018, -.03), (-.020, -.12), (-.021, -.27), (-.022, -.42), (-.024, -.50 - k3)] if L == 0 else [(.024, -.54), (.021, -.27), (.018, -.03), (0, .012), (-.018, -.03), (-.021, -.27), (-.024, -.50)] if L == 1 else [(.024, -.54), (0, .012), (-.024, -.50)]
    n = len(path) - 1; T = [Vector((0, path[min(n, i + 1)][0] - path[max(0, i - 1)][0], path[min(n, i + 1)][1] - path[max(0, i - 1)][1])).normalized() for i in range(n + 1)]; seam = 2 * w * 2
    def fn(u, v):
        i = int(round(v * n)); y, z = path[i]; t = T[i]; nn = Vector((0, -t.z, t.y)); a = u * math.tau; c, s_ = math.cos(a), math.sin(a); d = min(1, abs(z) * 4); ww = w * (1 + .035 * math.sin(z * 9 + k1) * d); th = (.0135 + .004 * math.sin(c * 5 + z * 13 + k2) * d) * (abs(s_) ** .7) * (1 if s_ > 0 else -1); p = Vector((c * ww + .010 * math.sin(z * 6 + k2) * d, y, z)) + nn * th; return tuple(p)
    with mb.mat(m): mb.grid(nu, n, lambda u, v: fn(1 - u, v), mat, rect=(0, 0, seam * 2, 2.15), smooth=85); L == 0 and [mb.poly([fn(1 - i / nu, v) for i in range(nu)], (0, 0, -1), mat) for v in (0, 1)]
def hanger(mb, m, g=None, h=.085, mat="@metal:steel", body="@black"):
    """Hook at the origin (the rod runs along local Y); shoulders below."""
    if mb.lod == 2: return
    with mb.mat(m):
        a = [(0, 0, -h), (0, 0, -.034)] + [(.017 * math.sin(t), 0, -.017 - .017 * math.cos(t) * 1.0 + .002) for t in [math.pi * i / 4 for i in range(0, 6)]] if mb.lod == 0 else [(0, 0, -h), (0, 0, 0)]; mb.tube(a, .0019, mat, 5 if mb.lod == 0 else 3)
        if g: mb.tube([(p[0], p[1], p[2] - h) for p in ([g.line[1], g.line[2], g.line[3]])], .008, body, 5)
        else: mb.tube([(-.20, 0, -h - .03), (0, 0, -h), (.20, 0, -h - .03)], .006, body, 5); mb.tube([(-.20, 0, -h - .035), (.20, 0, -h - .035)], .004, body, 5)
def tag(mb, name, p, yaw=0, w=.045):
    """Paper price tag on a string."""
    if mb.lod > 1: return
    with mb.at(p, (0, 0, yaw)): W, H = fit(name, w); front(mb, name, 0, -H - .03, 0, W, H, two=True); mb.lod == 0 and mb.tube([(0, 0, 0), (0, 0, -.032)], .0008, "@white", 3)
def dress(mb, kind, m, mat, r, squeeze=.045, fine=False, tagged=True, band=None, trim=True, slim=1.0):
    """Garment on its hanger. m = matrix of the hook (rod along local Y, garment spreads along local X, front = +Y)."""
    g = garment(kind) if kind != "jeans" else None; h = .085; m = m @ Matrix.Diagonal((slim, 1, 1, 1)); hanger(mb, m, g, h)
    if kind == "jeans": jeans(mb, m @ Matrix.Translation((0, 0, -h - .045)), mat, r); return
    M_ = m @ Matrix.Translation((0, 0, -h)); g.put(mb, M_, mat, squeeze, fine); q = lambda v: squeeze * math.tanh(v / squeeze) if squeeze else v
    with mb.mat(M_):
        if kind in ("shirt", "coat", "puffer") and mb.lod < 2:                                  # collar
            hi = dict(shirt=.030, coat=.052, puffer=.060)[kind]; th = dict(shirt=.004, coat=.010, puffer=.022)[kind]; a = g.N[0] * .95; n = (12 if fine else 8) if mb.lod == 0 else 5; dy = squeeze if squeeze else .05
            def C(u, v, o=0): t = (u - .5) * 2 * 2.75; k = v; rr = 1 + .10 * k - o; return (a * math.sin(t) * rr, -dy * .9 * math.cos(t) * rr, -.055 * max(0, -math.cos(t)) + hi * k * (1.05 - .35 * abs(u * 2 - 1) ** 3) - .012)
            mb.grid(n, 1 if mb.lod else 2, lambda u, v: C(u, v), band or mat, rect=(0, 0, 1.0, hi * 2), smooth=80); mb.grid(n, 1, lambda u, v: C(1 - u, v, .12), band or mat, rect=(0, 0, 1.0, hi * 2), smooth=80)
            if kind == "shirt": mb.grid(n, 1, lambda u, v: (lambda p: (p[0] * 1.06, p[1] * 1.12 - .002, p[2]))(C(u, 1 - v * -.0 if False else v)), band or mat, rect=(0, 0, 1., .1), smooth=80) if fine else None
        if fine and trim and kind in ("shirt", "coat", "puffer") and mb.lod < 2:                # button band or zip down the front
            top, bot = -g.neck[0] - .004, -LONG[kind] + .015; n = 9 if mb.lod == 0 else 4; P = [g.at(0, top + (bot - top) * i / n, 1) for i in range(n + 1)]; w = .013 if kind != "puffer" else .007; P = [Vector((p.x, q(p.y) + g.thick * .5 + .0025, p.z)) for p in P]
            m_, rc, _ = pic("tr_zip") if kind == "puffer" else (band or mat, (0, 0, .05, 1.4), 0)
            for i in range(n): a, b = P[i], P[i + 1]; mb.quad((b.x + w, b.y, b.z), (b.x - w, b.y, b.z), (a.x - w, a.y, a.z), (a.x + w, a.y, a.z), m_, rect=(rc[0], rc[1] + (rc[3] - rc[1]) * i / n, rc[2], rc[1] + (rc[3] - rc[1]) * (i + 1) / n))
            if kind != "puffer" and mb.lod == 0:
                for i in range(1, n, 1 if kind == "shirt" else 2): p = P[i]; mb.cyl((p.x, p.y, p.z), (p.x, p.y + .0025, p.z), .0055 if kind == "shirt" else .011, "@white" if kind == "shirt" else "@dgray", 8, caps=(False, True))
        if fine and kind == "tee" and band and mb.lod < 2:                                      # printed chest
            m_, rc, _ = pic(band, paper=True); w = .24; n = 6; h_ = w * pic(band)[2][1] / pic(band)[2][0]
            def T_(u, v): p = g.at((.5 - u) * w, -.17 - (1 - v) * h_, 1); return (p.x, q(p.y) + g.thick * .5 + .002, p.z)
            mb.grid(n, n, T_, m_, rect=rc, smooth=80)
        if tagged: p = g.at(g.S[0] + .055, -.27, 1) if kind not in ("tee",) else g.at(.24, -.19, 1); tag(mb, "tag_hang", (p.x + .006, q(p.y), p.z), r.uniform(50, 120))

# ------------------------------------------------------------------------------------------------ racks
RAIL = [  # one rail holds two or three kinds, hung in runs like a real store
    [("puffer", ("dp_puff_black", "dp_puff_orange", "dp_puff_olive")), ("shirt", ("dp_plaid_red", "dp_plaid_blue")), ("knit", ("dp_knit_cream", "dp_knit_green"))],
]
def stand(mb, X, Y, H, hook=1.52):
    """Chrome rail on casters."""
    L = mb.lod; C = "@metal:steel"; r = .0135
    for s in (-1, 1): mb.tube(bend([(s * X, -Y + .03, .085), (s * X, Y - .03, .085)], .02, 2), r, C, 8); mb.tube([(s * X, 0, .085), (s * X, 0, hook)], r, C, 8); [caster(mb, s * X, y, .030, 30 * s) for y in (-Y + .045, Y - .045)]; L == 0 and mb.cyl((s * X, 0, .10), (s * X, 0, .125), .022, "@black", 10)
    mb.tube([(-X, 0, .10), (X, 0, .10)], .010, C, 6)
def clothes_rail(mb):
    L = mb.lod; X, Y = .735, .25; r = random.Random(21); stand(mb, X, Y, 1.6); z = 1.555; mb.tube(bend([(-X, 0, 1.50), (-X, 0, z), (X, 0, z), (X, 0, 1.50)], .03, 4), .0135, "@metal:steel", 8); x = -X + .075; run = RAIL[0]; i = 0; sizes = "sml"
    for kind, mats in run:
        n = r.randint(6, 7) if kind != "puffer" else 5
        for k in range(n):
            if x > X - .06: break
            first = i == 0; a = 90 + r.uniform(-9, 9); m = Matrix.Translation((x, 0, z + .0135)) @ Matrix.Rotation((a if x < 0 or True else a) * D2R, 4, 'Z'); dress(mb, kind, m, mats[(k * 2 // n) % len(mats)] if len(mats) < 3 else mats[k * 3 // n], r, squeeze=.038 if kind == "shirt" else .045 if kind == "knit" else .060, tagged=k % 2 == 0, slim=.84)
            x += r.uniform(.050, .062) if kind == "shirt" else r.uniform(.062, .072) if kind == "knit" else r.uniform(.092, .108); i += 1
        if L < 2 and x < X - .1: mb.cyl((x - .012, 0, z), (x - .008, 0, z), .045, "@white", 14); sidepic(mb, f"dc_size_{sizes[i % 3]}", x - .0075, 0, z - .025, 1, w=.05); sidepic(mb, f"dc_size_{sizes[i % 3]}", x - .0125, 0, z - .025, -1, w=.05); x += .03
    # the outer piece faces the aisle: finer, buttoned up
    m = Matrix.Translation((X - .048, 0, z + .0135)) @ Matrix.Rotation(-90 * D2R, 4, 'Z'); dress(mb, "shirt", m, "dp_plaid_red", r, squeeze=.055, fine=True, slim=.88)
    if L < 2: mb.box(-.16, .16, -.004, .004, z + .0135, z + .0165, "@metal:steel"); mb.box(-.152, .152, -.0025, .0025, z + .0165, z + .028, "@metal:steel", faces="xXyY") if False else None
def clothes_rail_b(mb):
    """Second rail: jeans and T-shirts, half sold out, some on the floor."""
    L = mb.lod; X, Y = .735, .25; r = random.Random(33); stand(mb, X, Y, 1.6); z = 1.555; mb.tube(bend([(-X, 0, 1.50), (-X, 0, z), (X, 0, z), (X, 0, 1.50)], .03, 4), .0135, "@metal:steel", 8); x = -X + .06
    for k in range(9): m = Matrix.Translation((x, 0, z + .0135)) @ Matrix.Rotation((90 + r.uniform(-6, 6)) * D2R, 4, 'Z'); dress(mb, "jeans", m, ("dp_denim", "dp_denim_black", "dp_denim_light")[k // 3], r); x += r.uniform(.058, .070)
    x += .10
    for k in range(2): hanger(mb, Matrix.Translation((x, 0, z + .0135)) @ Matrix.Rotation((90 + r.uniform(-22, 22)) * D2R, 4, 'Z')); x += r.uniform(.05, .09)
    for k in range(8):
        if x > X - .09: break
        m = Matrix.Translation((x, 0, z + .0135)) @ Matrix.Rotation((90 + r.uniform(-11, 11)) * D2R, 4, 'Z'); dress(mb, "tee", m, ("dp_tee_red", "dp_tee_white", "dp_tee_navy", "dp_tee_must")[k // 2], r, squeeze=.034, tagged=k % 2 == 0); x += r.uniform(.045, .056)
    m = Matrix.Translation((X - .045, 0, z + .0135)) @ Matrix.Rotation(-90 * D2R, 4, 'Z'); dress(mb, "tee", m, "dp_tee_green", r, squeeze=.05, fine=True, band="shirt_a")
def clothes_round(mb):
    L = mb.lod; r = random.Random(9); R = .355; z = 1.36; C = "@metal:steel"; n = 28 if L == 0 else 18 if L == 1 else 10
    mb.tube([(R * math.cos(math.tau * i / n), R * math.sin(math.tau * i / n), z) for i in range(n)], .0125, C, 7, closed=True); mb.cyl((0, 0, .06), (0, 0, z + .02), .021, C, 12)
    for i in range(4):
        a = (i * 90 + 45) * D2R; c, s = math.cos(a), math.sin(a); mb.tube([(0, 0, z), (R * c, R * s, z)], .008, C, 6); mb.tube(bend([(0, 0, .13), (.10 * c, .10 * s, .075), (.46 * c, .46 * s, .055)], .05, 2), .013, C, 7); caster(mb, .46 * c, .46 * s, .026, i * 90)
    if L < 2: mb.cyl((0, 0, z + .02), (0, 0, z + .035), .032, "@black", 12); mb.box(-.008, .008, -.003, .003, z + .03, z + .06, C) if False else None
    runs = (("coat", ("dp_tweed", "dp_uph_navy", "dp_uph_rust"), 9, 14.2, .060), ("puffer", ("dp_puff_red", "dp_puff_black", "dp_puff_blue"), 6, 15.5, .062), ("knit", ("dp_knit_red", "dp_knit_must", "dp_knit_gray", "dp_knit_blue"), 11, 11.5, .050)); a = 10
    for kind, mats, cnt, st, sq in runs:
        for k in range(cnt):
            if r.random() < .06: a += st * .8; continue
            b = a * D2R; m = Matrix.Translation((R * math.cos(b), R * math.sin(b), z + .0125)) @ Matrix.Rotation(b + r.uniform(-.10, .10), 4, 'Z'); dress(mb, kind, m, mats[k * len(mats) // cnt], r, squeeze=sq * .72, tagged=k % 3 == 0, slim=.86); a += st * r.uniform(.93, 1.05)
        a += 7
    if L < 2:
        mb.box(-.004, .004, -.004, .004, z + .03, z + .075, C)

# ------------------------------------------------------------------------------------------------ fitting booth
def curtain(key, w0, w, h, n=64, seed=1):
    """Pleated cloth hung from rings; w0 = cloth width, w = width it is pushed together to."""
    nz = 34; r = random.Random(seed); k = 7
    def fn(v): u = v[0] / w0; return (u * w, .035 * math.sin(u * math.tau * k) * (1 + .3 * math.sin(u * 9 + seed)), v[1])
    pin = {nz * (n + 1) + i: 1.0 for i in range(n + 1) if (i * k * 2 / n) % 1 < .5 * k * 2 / n * 2 and round(i * k * 2 / n) % 2 == 0 or i in (0, n)}
    return drape(key, 0, w0, 0, h, 0, n, nz, [], fn=fn, frames=60, pin=pin, mass=.35, tension=15, bend_=1.0, damp=2.5)
CURT = {}
def fitting_booth(mb):
    """1.2 x 1.3 cubicle: laminate walls on feet, curtain half open, bench, mirror, hooks, a pile of rejected clothes."""
    L = mb.lod; X, Y, H = .60, .65, 2.20; W = "dp_wood_white"; t = .032; z0 = .12; r = random.Random(2)
    for s in (-1, 1): mb.box(s * X, s * (X - t), -Y, Y, z0, H - .10, W, bev=.002); [mb.box(s * (X - t / 2) - .012, s * (X - t / 2) + .012, y - .02, y + .02, 0, z0, "@metal:alu", faces="xXyY") for y in (-Y + .08, Y - .08)]
    mb.box(-X + t, X - t, -Y, -Y + t, z0, H - .10, W, bev=.002, faces="yYzZ"); mb.box(-X - .003, X + .003, Y - .040, Y + .003, H - .22, H, W, bev=.003); mb.box(-X, X, -Y, -Y + .04, H - .10, H - .04, "@metal:alu", faces="xXyYzZ"); [mb.box(s * X, s * (X - .04), -Y + .04, Y - .04, H - .10, H - .04, "@metal:alu", faces="xXzZ") for s in (-1, 1)]
    for s in (-1, 1): mb.box(s * (X + .003), s * (X - .055), Y - .04, Y + .003, z0 - .002, H - .22, W, bev=.003, turn=True, faces="xXyYz")
    front(mb, "dc_items", 0, H - .195, Y + .0042, w=.24)
    # mirror, bench, hooks
    if L < 2:
        mb.box(-.22, .22, -Y + t, -Y + t + .012, .62, 1.90, "dp_mirror", bev=0, faces="Y"); [mb.box(a, b, -Y + t, -Y + t + .018, c, d, "@metal:alu", faces="xXYzZ") for a, b, c, d in ((-.235, -.22, .605, 1.915), (.22, .235, .605, 1.915), (-.22, .22, .605, .62), (-.22, .22, 1.90, 1.915))]
        for z in (1.62, 1.40): mb.box(X - t - .006, X - t, -.14, .10, z - .02, z + .02, "@metal:steel", bev=.002); [mb.tube(bend([(X - t - .004, y, z), (X - t - .045, y, z - .012), (X - t - .055, y, z + .022)], .012, 2), .0045, "@metal:steel", 6) for y in (-.10, -.02, .06)]
        sidepic(mb, "no_refunds", X - t - .001, -.42, 1.30, -1, w=.18) if False else None
    dress(mb, "shirt", Matrix.Translation((X - t - .050, -.02, 1.66)) @ Matrix.Rotation(88 * D2R, 4, 'Z'), "dp_plaid_blue", random.Random(21), squeeze=.030)
    mb.box(-X + t, -X + t + .34, -Y + t, .20, .43, .47, "dp_wood_gray", bev=.003); L < 2 and [mb.box(-X + t + .02, -X + t + .30, y, y + .02, .30, .43, "@metal:alu", faces="xXyYz") for y in (-Y + t + .06, .10)]
    if L == 2: mb.quad((.22, -Y + t + .012, .62), (-.22, -Y + t + .012, .62), (-.22, -Y + t + .012, 1.90), (.22, -Y + t + .012, 1.90), "dp_mirror"); pile("pile_b", 5, .11).put(mb, Matrix.Translation((-X + t + .18, -.10, .472)) @ Matrix.Rotation(.4, 4, 'Z'), "dp_knit_red")
    if L < 2:
        p = pile("pile_b", 5, .11); p.put(mb, Matrix.Translation((-X + t + .18, -.10, .472)) @ Matrix.Rotation(.4, 4, 'Z'), "dp_knit_red"); p.put(mb, Matrix.Translation((-X + t + .17, .02, .474)) @ Matrix.Rotation(2.6, 4, 'Z') @ Matrix.Scale(.9, 4), "dp_denim"); p.put(mb, Matrix.Translation((.10, -.22, .002)) @ Matrix.Rotation(4.1, 4, 'Z') @ Matrix.Scale(1.15, 4), "dp_tee_navy")
    # rod, rings, curtain
    zr = H - .285; mb.tube([(-X + .055, Y - .075, zr), (X - .055, Y - .075, zr)], .0125, "@metal:steel", 8)
    if "c" not in CURT: ob = curtain("booth", 1.25, .50, 1.60, seed=3); CURT["f"] = Soft(twin(ob), tris=(1500, 560, 60)); CURT["c"] = Soft(thick(ob, .004), tris=(1500, 560, 90))
    M_ = Matrix.Translation((-X + .065, Y - .075, .255))
    if L < 2: CURT["c"].put(mb, M_, "dp_uph_teal")
    else:                                                    # from afar one sheet, drawn once for each side
        o = CURT["f"].mesh(2); o.M = ["dp_uph_teal"] * len(o.M); mb.merge(o, M_); turn(o); mb.merge(o, M_); turn(o)
    if L == 0: [mb.tube([(-X + .07 + i * .076 + .0, Y - .075 + .020 * math.cos(a), zr - .006 + .022 * math.sin(a)) for a in [math.tau * j / 8 for j in range(8)]], .0022, "@metal:steel", 4, closed=True) for i in range(7)]
PILE = {}
def pile(key, seed=1, r0=.10):
    """A dropped garment: a sheet that fell over a lump and crumpled on the floor."""
    if key in PILE: return PILE[key]
    col = MB(0, 1); r = random.Random(seed); [col.rev([(.0, 0), (r0 * q, .01), (r0 * q * .7, r0 * .45), (0, r0 * .62)][1:], "x", 10) for q in (1,)]; cols = [collider([(v[0] + .03, v[1] - .02, v[2]) for v in col.V], col.F), box_col(-1, 1, -1, 1, -.1, 0)]
    def fn(v): return (v[0] * .72 + .03 * math.sin(v[1] * 23 + seed), v[1] * .72 + .03 * math.sin(v[0] * 19 + seed * 2), .16 + .06 * math.sin(v[0] * 14 + seed) * math.cos(v[1] * 11 + seed) + .10 * v[0])
    ob = drape(key, -.27, .27, -.36, .36, .16, 34, 44, cols, fn=fn, frames=46, mass=.25, tension=12, bend_=.35, self_=True, dist=.004, damp=2); thick(ob, .004); PILE[key] = Soft(ob, tris=(520, 180, 40)); return PILE[key]

# ------------------------------------------------------------------------------------------------ clothes on the floor
PATTERN = dict(tee=([(.085, 0, 1), (.215, -.050, 1), (.325, -.200, 0), (.262, -.245, 1), (.222, -.205, 1), (.228, -.68, 0)], dict(mass=.16, bend_=.2, thick_=0)),
    shirt=([(.080, 0, 1), (.215, -.055, 1), (.350, -.58, 0), (.268, -.60, 1), (.226, -.235, 1), (.236, -.74, 0)], dict(neck=(.07, .02), mass=.20, bend_=.3, thick_=0)),
    knit=([(.095, 0, 1), (.220, -.055, 1), (.372, -.56, 0), (.292, -.585, 1), (.236, -.25, 1), (.244, -.66, 0)], dict(neck=(.075, .025), mass=.40, bend_=1.5, thick_=.008, gap=.030)),
    puffer=([(.090, 0, 1), (.240, -.060, 1), (.392, -.57, 0), (.276, -.595, 1), (.252, -.27, 1), (.262, -.70, 0)], dict(neck=(.06, .02), step=.036, mass=.30, bend_=3, thick_=.024, gap=.045)),
    jeans=([(.190, 0, 1), (.238, -1.00, 0), (.128, -1.01, 1), (.012, -.31, 0)], dict(neck=(.012, .004), mass=.55, bend_=.45, thick_=0, gap=.012)))
def heap(name, things):
    """Clothes people dropped: every piece falls crumpled on the floor and on the ones below it. things = [(pattern, material, x, y, turn, fold line or None, seed)]"""
    done = []; mats = []
    for i, (kind, mat, x, y, turn, fold, seed) in enumerate(things):
        half, kw = PATTERN[kind]; r = random.Random(seed); a, b = r.uniform(0, 6), r.uniform(0, 6); L_ = 1.0 if kind == "jeans" else .7; t = turn * D2R; lift = .10 + .07 * sum(math.hypot(x - q[2], y - q[3]) < .55 for q in things[:i])
        def drop(v):
            u, w, h = v.x * .84, (v.z + L_ / 2) * .80, -v.y                     # laid on its back, not mirrored: the outside stays outside
            if fold is not None and w < fold: s, q = fold - w, .0275 - h; o = min(math.pi, s / .0275); w = fold - q * math.sin(o) + max(0, s - math.pi * .0275); h = .0275 - q * math.cos(o)          # turned over round a soft edge, nothing is stretched
            h += .034 * math.sin(w * 17 + a + u * 5) + .026 * math.sin(u * 21 + b + w * 6); k = .22 * math.sin(w * 3 + b); u, w = u * math.cos(k) - w * math.sin(k) * .4, w + u * math.sin(k) * .5
            return Vector((x + u * math.cos(t) - w * math.sin(t), y + u * math.sin(t) + w * math.cos(t), lift + h + .05))
        cols = [box_col(-2, 2, -2, 2, -.1, 0, fric=60)]
        for g in done: me = g.ob.data; cols.append(collider([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], thick=.005, fric=60))
        done.append(Garment(f"{name}_{i}_{kind}", half, frames=64, tris=(800, 260, 80), drop=drop, cols=cols, **kw)); mats.append(mat)
    def f(mb):
        for g, m in zip(done, mats): g.put(mb, Matrix.Identity(4), m)
    ship(name, f, dist=(8, 19, 1e9), ao_len=.10, grime=.25); [bpy.data.objects.remove(g.ob) for g in done]

# ------------------------------------------------------------------------------------------------ table of folded shirts
def folded(mb, w, d, h, mat, r, top=False, print_=None):
    """Folded shirt, fold toward the viewer; origin bottom center."""
    L = mb.lod; o = h * .5; s = r.uniform(.9, 1.1); Y0, Y1 = -d / 2, d / 2; P = [(Y0, h * .15), (Y0, h * .85), (Y0 * .6, h * s), (Y1 * .5, h * 1.04 * s), (Y1 - o * .6, h * .97), (Y1, h * .55), (Y1 - o * .3, h * .12)] if L < 2 else [(Y0, 0), (Y0, h), (Y1, h), (Y1, 0)]
    mb.profile(P[::-1], -w / 2, w / 2, mat, smooth=70, caps=True)
    if top and L == 0:
        a = .055; z = h * 1.03
        with mb.at((0, -d * .5 + .060, z)):                # neck opening with its ribbed collar
            q = [(a * math.cos(t), a * .62 * math.sin(t)) for t in [math.tau * i / 14 for i in range(14)]]; mb.grid(14, 1, lambda u, v: (lambda p, k: (p[0] * k, p[1] * k, .006 * (1 if v < .5 else .75)))(q[int(round(u * 14)) % 14], 1 + .22 * v), mat, rect=(0, 0, .8, .05), smooth=90, two=True); mb.poly([(x_, y_, .002) for x_, y_ in q], (0, 0, 1), "@soot"); mb.box(-.012, .012, -a * .5, -a * .5 + .016, .002, .0035, "@white", faces="Z")
    if print_: W_, H_ = fit(print_, w * .74); flatpic(mb, print_, 0, .015, h * 1.075 if L < 2 else h + .004, W_, H_, paper=True)
def shirt_table(mb):
    L = mb.lod; X, Y = .80, .50; r = random.Random(14); W = "dp_wood_light"
    mb.box(-X, X, -Y, Y, .70, .74, W, bev=.004); mb.box(-X + .06, X - .06, -Y + .06, Y - .06, .24, .27, W, bev=.003)
    for sx in (-1, 1):
        for sy in (-1, 1): mb.box(sx * (X - .03), sx * (X - .09), sy * (Y - .03), sy * (Y - .09), 0, .70, W, bev=.004, turn=True, faces="xXyYz")
        mb.box(sx * (X - .045), sx * (X - .075), -Y + .09, Y - .09, .62, .70, W, faces="xXz")
    for sy in (-1, 1): mb.box(-X + .09, X - .09, sy * (Y - .045), sy * (Y - .075), .62, .70, W, faces="yYz")
    tees = ["dp_tee_white", "dp_tee_red", "dp_tee_navy", "dp_tee_green", "dp_tee_must", "dp_tee_black", "dp_tee_sky", "dp_tee_plum"]; pr = {0: "shirt_a", 3: "shirt_b", 5: "shirt_c", 6: "shirt_a"}; i = 0
    for row, y in enumerate((.24, -.22)):
        for c in range(4):
            x = X - .20 - c * .40; n = r.randint(3, 6) if not (row == 0 and c == 2) else 1; z = .741; m = tees[i % 8]
            for k in range(n):
                h = r.uniform(.020, .026); a = r.uniform(-5, 5) if k < n - 1 else r.uniform(-14, 14)
                with mb.at((x + r.uniform(-.008, .008), y + r.uniform(-.008, .008), z), (0, 0, a)): folded(mb, .28, .37, h, m, r, k == n - 1, pr.get(i) if k == n - 1 else None)
                z += h
            i += 1
    if L < 2:                                                # one shirt pulled out and dropped, one on the floor
        p = pile("pile_a", 2, .07); p.put(mb, Matrix.Translation((.0, .20, .765)) @ Matrix.Rotation(.9, 4, 'Z') @ Matrix.Scale(.85, 4), "dp_tee_must"); p.put(mb, Matrix.Translation((-.62, Y - .12, .002)) @ Matrix.Rotation(2.0, 4, 'Z'), "dp_tee_red") if False else None
    dn = ["dp_denim", "dp_denim_black", "dp_denim_light"]
    for c in range(4):
        z = .271; x = X - .24 - c * .37
        for k in range(r.randint(3, 5)):
            h = r.uniform(.034, .042)
            with mb.at((x + r.uniform(-.008, .008), .04 + r.uniform(-.01, .01), z), (0, 0, r.uniform(-4, 4))): folded(mb, .30, .40, h, dn[c % 3], r)
            z += h
    card(mb, "dc_rack_c", -.02, -.02, .741, w=.20, tilt=8)
    if L < 2: card(mb, "tag_clearance", -.60, .455, .741, w=.12, tilt=12) if False else None

T = dict(clothes_rail=lambda: ship("clothes_rail", clothes_rail, dist=(7, 17, 1e9), lm=False, ao_len=.12, grime=.12), clothes_rail_b=lambda: ship("clothes_rail_b", clothes_rail_b, dist=(7, 17, 1e9), lm=False, ao_len=.12, grime=.12), clothes_round=lambda: ship("clothes_round", clothes_round, dist=(7, 17, 1e9), lm=False, ao_len=.12, grime=.12),
    clothes_heap_a=lambda: heap("clothes_heap_a", [("jeans", "dp_denim", .30, .05, 62, None, 3), ("shirt", "dp_plaid_red", -.34, -.16, 200, None, 5), ("knit", "dp_knit_cream", .04, .30, 118, None, 7), ("puffer", "dp_puff_orange", -.16, .06, 24, None, 11)]),
    clothes_heap_b=lambda: heap("clothes_heap_b", [("jeans", "dp_denim_light", -.22, -.12, 250, None, 13), ("tee", "dp_tee_red", .42, .20, 15, None, 17), ("shirt", "dp_plaid_blue", .08, .22, 160, -.12, 19), ("knit", "dp_knit_must", .24, -.24, 75, None, 23)]),
    fitting_booth=lambda: ship("fitting_booth", fitting_booth, dist=(8, 20, 1e9)), shirt_table=lambda: ship("shirt_table", shirt_table, dist=(8, 19, 1e9), grime=.2))
if __name__ == "__main__": run(T)
