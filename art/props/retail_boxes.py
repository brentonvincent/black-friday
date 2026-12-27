"""Pallets, cartons, stacks, wrapped goods, pallet racking.
  blender -b --factory-startup -P art/props/retail_boxes.py [-- pallet box_a pallet_boxes_a rack_full_a ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
from retail_names import BOXES, box_uv
lerp = lambda a, b, t: a + (b - a) * t

def bulge(w, h, d, seed, amount=1.0, crush=0.0):
    """Cartons are never perfect: panels bow, corners get pushed in, the top sags."""
    r = random.Random(seed); cn = [(Vector((sx * w / 2, sy * d / 2, sz * h)), r.uniform(.0, .009) * amount * (3 if r.random() < .14 else 1)) for sx in (-1, 1) for sy in (-1, 1) for sz in (0, 1)]; lean = (r.gauss(0, .006) * amount, r.gauss(0, .006) * amount); sag = r.uniform(.002, .012) * amount
    def f(p):
        v = Vector(p); o = v.copy(); u, t, q = v.x / (w / 2), v.y / (d / 2), v.z / h; out = .006 * amount * (1 - min(1, abs(q * 2 - 1)) ** 2)
        if abs(t) > .97: o.y += math.copysign(out * (1 - u * u), t)
        if abs(u) > .97: o.x += math.copysign(out * (1 - t * t), u)
        if q > .97: o.z -= sag * (1 - u * u) * (1 - t * t)
        for c, a in cn: k = a * math.exp(-((v - c).length / .07) ** 2); o -= (c - Vector((0, 0, h / 2))).normalized() * k * 1.4
        o.x += lean[0] * q; o.y += lean[1] * q
        if crush: s = 1 - crush * (.55 + .45 * math.sin(u * 2.2 + seed)) * q; o.z *= s; o.x *= 1 + crush * .10 * math.sin(q * 3.1); o.y *= 1 + crush * .16 * math.sin(q * 3.1)
        return tuple(o)
    return f
def carton(mb, design, seed=0, faces="xXyYzZ", size=None, amount=1.0, crush=0.0, div=2):
    """A closed carton standing on the origin; long side faces +Y."""
    w, h, d = size or BOXES[design]["size"]; L = mb.lod; F, S, T = box_uv(design, "f"), box_uv(design, "s"), box_uv(design, "t"); P = box_uv("plain", "s"); w_ = bulge(w, h, d, seed, amount, crush); n = (div if L == 0 else 1); b = .004 if L == 0 else 0; r = random.Random(seed); flip = r.random() < .5
    if L == 2 or n == 1:
        mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "rt_box", bev=b, faces=faces, rects={"Y": F, "y": F, "X": S, "x": S, "Z": T, "z": P}, warp=w_ if L < 2 else None); return
    c = lambda x, y, z: w_((x * w / 2, y * d / 2, z * h)); e = .996                                        # panels with a soft grid so they can bow, chamfer strips between them
    pan = {"Y": (lambda u, v: c(e * (1 - 2 * u), 1, v), F), "y": (lambda u, v: c(e * (2 * u - 1), -1, v), F), "X": (lambda u, v: c(1, e * (2 * u - 1), v), S), "x": (lambda u, v: c(-1, e * (1 - 2 * u), v), S), "Z": (lambda u, v: c(e * (1 - 2 * u), e * (1 - 2 * v), 1), T), "z": (lambda u, v: c(e * (1 - 2 * u), e * (2 * v - 1), 0), P)}
    for f in faces: fn, rc = pan[f]; mb.grid(n, n if f not in "z" else 1, fn, "rt_box", rect=rc, smooth=40)
    ed = box_uv("plain", "f"); k = (ed[0] + .004, ed[1] + .004, ed[0] + .006, ed[1] + .05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            if ("X" if sx > 0 else "x") in faces and ("Y" if sy > 0 else "y") in faces:                  # rounded upright corners
                A, B = (lambda v: c(sx * e, sy, v)), (lambda v: c(sx, sy * e, v)); g = (lambda u, v: Vector(A(v)).lerp(Vector(B(v)), u)) if sx * sy > 0 else (lambda u, v: Vector(B(v)).lerp(Vector(A(v)), u)); mb.grid(1, n, (lambda g_: lambda u, v: g_(1 - u, v))(g) if sx * sy > 0 else (lambda g_: lambda u, v: g_(1 - u, v))(g), "rt_box", rect=k, smooth=80)

def planks(mb, seed=1):
    """Block pallet 1.2 x 1.0 x 0.145: 7 deck boards, 3 stringer boards, 9 blocks, 3 bottom boards, nails, splits."""
    r = random.Random(seed); L = mb.lod; m = "wood_pallet"; X = .6
    ys = [-.5 + .05 + i * (.9 / 6) for i in range(7)]
    for i, y in enumerate(ys):
        w = .098 if i in (0, 3, 6) else .080; t = .022; yaw = r.gauss(0, .5); x0, x1 = -X + r.uniform(0, .006), X - r.uniform(0, .006)
        if i == 5 and L < 2: x1 = r.uniform(.12, .3)          # a snapped board
        with mb.at((0, y, 0), (0, r.gauss(0, .15), yaw)):
            mb.box(x0, x1, -w / 2, w / 2, .123, .145, m, bev=.0025 if L == 0 else 0, faces="xXyYZz" if L < 2 else "xXyYZ", off=(r.random(), r.random()))
            if L == 0:
                for nx in (-.55, 0, .55): [mb.cyl((nx + r.gauss(0, .006), a, .1452), (nx, a, .1462), .0042, "@metal:dzinc", 5, caps=(False, True)) for a in (-w * .25, w * .25) if x0 < nx < x1]
    for x in (-.55, 0, .55):
        if L < 2: mb.box(x - .05, x + .05, -.5, .5, .101, .123, m, bev=0, turn=True, faces="xXyYz", off=(r.random(), r.random())); mb.box(x - .05, x + .05, -.5, .5, 0, .020, m, bev=.002 if L == 0 else 0, turn=True, faces="xXyYZz", off=(r.random(), r.random()))
        else: mb.box(x - .05, x + .05, -.5, .5, 0, .123, m, turn=True, faces="xXyY")
        if L < 2: [mb.box(x - .05 + r.gauss(0, .002), x + .05, y - .07 + r.gauss(0, .003), y + .07, .020, .101, m, bev=0, faces="xXyY", off=(r.random(), r.random())) for y in (-.43, 0, .43)]
    if L == 2: mb.box(-X, X, -.5, .5, .122, .123, m, faces="z")

def layers(mb, plan, seed, miss=(), film=False, top_mess=True):
    """plan = [(design, cells, yaw per layer)...]; cells = [(x, y, turned)]. Boxes that nobody can see lose their hidden faces."""
    r = random.Random(seed); z = .145; n = len(plan)
    for li, (cells, top) in enumerate(plan):
        hh = 0
        for ci, (design, x, y, turned) in enumerate(cells):
            if (li, ci) in miss: continue
            w, h, d = BOXES[design]["size"]; hh = max(hh, h); ex, ey = (d, w) if turned else (w, d); yaw = (90 if turned else 0) + (180 if r.random() < .5 else 0) + r.gauss(0, .9 if not top else 2.6); out = ""
            near = [k for k in miss if k[0] == li]; open_ = bool(near) or top; F_ = []
            for cj, c in enumerate(cells):
                if cj != ci and (li, cj) not in miss: ww, _, dd = BOXES[c[0]]["size"]; F_.append((c[1], c[2], (dd if c[3] else ww) / 2, (ww if c[3] else dd) / 2))
            for f, v in (("X", Vector((1, 0, 0))), ("x", Vector((-1, 0, 0))), ("Y", Vector((0, 1, 0))), ("y", Vector((0, -1, 0)))):         # draw a side only if some of it is not covered by a neighbor
                q = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ v; ax = abs(q.x) > .7; sg = math.copysign(1, q.x if ax else q.y); hid = 0
                for t in (-.85, 0, .85): px, py = (x + sg * (ex / 2 + .045), y + t * ey / 2) if ax else (x + t * ex / 2, y + sg * (ey / 2 + .045)); hid += any(abs(px - a) < aw and abs(py - b_) < bw for a, b_, aw, bw in F_)
                if open_ or hid < 3: out += f
            U_ = [(c[1], c[2], (BOXES[c[0]]["size"][2 if c[3] else 0]) / 2, (BOXES[c[0]]["size"][0 if c[3] else 2]) / 2) for k, c in enumerate(plan[li + 1][0]) if (li + 1, k) not in miss] if li + 1 < n else []
            if any(not any(abs(x + p_ * ex / 2 - a) < aw + .012 and abs(y + q_ * ey / 2 - b_) < bw + .012 for a, b_, aw, bw in U_) for p_ in (-.94, -.5, 0, .5, .94) for q_ in (-.94, -.5, 0, .5, .94)): out += "Z"         # the lid too, unless the next layer covers all of it
            j = (r.gauss(0, .004), r.gauss(0, .004)) if not top else (r.gauss(0, .012), r.gauss(0, .012))
            with mb.at((x + j[0], y + j[1], z + .001 * li), (0, 0, yaw)): carton(mb, design, seed * 100 + li * 10 + ci, out, amount=.9, div=2 if mb.lod == 0 else 1)
        z += hh
    return z
grid_a = lambda ds, seed: (lambda r: [(r.choice(ds), -.3, -.2 - .1, 0), (r.choice(ds), .3, -.3, 0), (r.choice(ds), -.4, .2, 1), (r.choice(ds), 0, .2, 1), (r.choice(ds), .4, .2, 1)])(random.Random(seed))        # .6 x .4 cartons: two long, three turned = 1.2 x 1.0
grid_b = lambda ds, seed: (lambda r: [(r.choice(ds), (i - .5) * .455 * 1.0 - .13 * 0, (j - 1) * .335 * 1.0, 0) for i in range(2) for j in range(3)])(random.Random(seed))

brick = lambda ds, s: [(random.Random(s * 7 + i).choice(ds), x * (1 if s % 2 else -1), y, t) for i, (x, y, t) in enumerate([(-.40, -.352, 0), (.055, -.352, 0), (-.40, 0, 0), (.055, 0, 0), (-.40, .352, 0), (.055, .352, 0), (.46, -.228, 1), (.46, .228, 1)])]        # .45 x .35 cartons, mirrored every other layer

def lod3(fn): 
    out = []
    for L in range(3): mb = MB(L, 7); fn(mb); out.append(mb)
    return out
T = {}
def reg(name, **pk):
    def deco(f): T[name] = lambda: publish(name, lod3(f), **{**dict(dist=(10, 25, 1e9), ao_len=.3, grime=.4, floor=.45), **pk}); return f
    return deco
@reg("pallet", margin=.02)
def _(mb): planks(mb, 3)
@reg("pallet_boxes_a")
def _(mb):
    planks(mb, 4); z = layers(mb, [(grid_a(("a1",), 1), 0), (grid_a(("a1", "a1", "a3"), 2), 0), ([("b1", -.35, -.30, 0), ("b1", .115, -.31, 0), ("b2", -.36, .07, 0), ("b1", .40, .10, 1)], 1)], 5)
    with mb.at((.02, .30, z - .30), (0, 0, 14)): carton(mb, "c2", 77)
@reg("pallet_boxes_b")
def _(mb):
    planks(mb, 5); 
    # .45 x .35 x .30 cartons, brick pattern, five layers high
    A = brick
    layers(mb, [(A(("b1",), 1), 0), (A(("b1",), 2), 0), (A(("b1", "b1", "b2"), 3), 0), (A(("b2",), 4), 0), (A(("b2",), 5)[1:6], 1)], 9)
def tvs(mb, full=True):
    """Overvue televisions in their cartons, two deep, standing."""
    planks(mb, 6); w, h, d = au.cell("overvue_tv")["size_m"]; r = random.Random(3); y = -.42; i = 0
    for lay in range(2):
        cnt = 5 if lay == 0 else 3; y = -.40
        for k in range(cnt):
            yy = y + k * (d + .012) + r.gauss(0, .004) + (.05 if lay else 0); lean = r.gauss(0, .6) if k < cnt - 1 or not lay else -7
            with mb.at((r.gauss(0, .012), yy, .145 + lay * (h + .003)), (lean, 0, r.gauss(0, .7))):
                f = "xXyYZ" if mb.lod < 2 else "xXyYZ"; mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "pkg", bev=.005, faces=f, rects=pkg_rects("overvue_tv"), warp=bulge(w, h, d, lay * 9 + k, .7) if mb.lod == 0 else None)
@reg("pallet_tvs")
def _(mb): tvs(mb)
@reg("pallet_wrap", ao=.8)
def _(mb):
    """Stretch-wrapped load: cartons under a film with wrinkles and a loose tail."""
    planks(mb, 8); z = layers(mb, [(grid_a(("a3",), 1), 0), (grid_a(("a2", "a3"), 2), 0), (brick(("b1",), 3), 0), (brick(("b1", "b2"), 4), 0)], 13); r = random.Random(5); L = mb.lod; X, Y = .612, .512; top = z + .003
    wide = lambda z: 1 + .062 * min(1, max(0, (z - .86) / .10))                                      # the smaller cartons on top stick out a little
    per = [(X, -Y), (X, Y), (-X, Y), (-X, -Y)]; ring = bend([Vector((0, -Y, 0))] + [Vector((*p, 0)) for p in per] + [Vector((0, -Y, 0))], .025, 2 if L == 0 else 1)[1:]; ring = ring if L < 2 else [Vector((*p, 0)) for p in per]
    if L == 0:                                               # more points along the flat sides for wrinkles
        q = []
        for i, a in enumerate(ring): b = ring[(i + 1) % len(ring)]; m = max(1, int((b - a).length / .16)); q += [a.lerp(b, k / m) for k in range(m)]
        ring = q
    n = len(ring); nz = 7 if L == 0 else 2 if L == 1 else 1; V = []; per_ = [0.]
    for i in range(n): per_.append(per_[-1] + (ring[(i + 1) % n] - ring[i]).length)
    for j in range(nz + 1):
        for i, p in enumerate(ring): k = 1 + (.006 * math.sin(i * 2.4 + j * 1.9) + r.uniform(-.004, .004) if L == 0 and 0 < j < nz else 0); zz = lerp(.10, top + .004, j / nz); k *= wide(zz); V.append((p.x * k + .004, p.y * k, zz))
    F, U = [], []
    for j in range(nz):
        for i in range(n): i2 = (i + 1) % n; F.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i)); U.append([(per_[i], j / nz * 1.4), (per_[i + 1], j / nz * 1.4), (per_[i + 1], (j + 1) / nz * 1.4), (per_[i], (j + 1) / nz * 1.4)])
    mb.add(V, F, U, "shrinkwrap", 80); X, Y = X * 1.062, Y * 1.062; mb.quad((X, Y, top + .005), (-X, Y, top + .005), (-X, -Y, top + .005), (X, -Y, top + .005), "shrinkwrap", rect=(0, 0, 1.2, 1.0)); X /= 1.062
    if L == 0: mb.grid(2, 6, lambda u, v: (X + .012 + .05 * math.sin(v * 5) * (1 - v), .1 + .22 * u + .03 * math.sin(v * 7), .02 + v * .8 + .02 * u), "shrinkwrap", rect=(0, 0, .22, .8))
for k, d in (("box_a", "a1"), ("box_b", "b1"), ("box_c", "c1")):
    T[k] = (lambda k, d: lambda: publish(k, lod3(lambda mb: carton(mb, d, len(k) + ord(d[0]), div=4 if mb.lod == 0 else 1, amount=1.3)), dist=(7, 18, 1e9), ao_len=.2, grime=.4, floor=.45, margin=.03))(k, d)
@reg("box_open", dist=(8, 18, 1e9))
def _(mb):
    """Emptied carton: four flaps folded out, crushed packing paper inside."""
    w, h, d = .6, .40, .4; F, S, IN = box_uv("a1", "f"), box_uv("a1", "s"), box_uv("plain", "t"); L = mb.lod; b = bulge(w, h, d, 9, 1.4); n = 3 if L == 0 else 1; t = .005
    sides = [((1, 1), (-1, 1), F), ((-1, 1), (-1, -1), S), ((-1, -1), (1, -1), F), ((1, -1), (1, 1), S)]
    for (x0, y0), (x1, y1), rc in sides:
        P = lambda u, v, s=1: b((lerp(x0, x1, u) * w / 2 * s, lerp(y0, y1, u) * d / 2 * s, v * h)); mb.grid(n, n, P, "rt_box", rect=rc, smooth=40)
        if L < 2: mb.grid(n, n, lambda u, v: Vector(P(1 - u, v, .985)), "rt_box", rect=IN, smooth=40); mb.grid(n, 1, lambda u, v: Vector(P(u, 1)).lerp(Vector(P(u, 1, .985)), v), "rt_box", rect=(IN[0], IN[1], IN[2], IN[1] + .004))
    for i, ((x0, y0), (x1, y1), rc) in enumerate(sides):     # flaps
        a = Vector(b((x0 * w / 2, y0 * d / 2, h))); c = Vector(b((x1 * w / 2, y1 * d / 2, h))); o = Vector(((y0 + y1) * 0 + (x0 + x1) / 2, (y0 + y1) / 2, 0)).normalized(); ang = math.radians((28, 64, -18, 41)[i]); ln = .195; dr = o * math.cos(ang) + Vector((0, 0, math.sin(ang) if i != 2 else -.55)); dr = dr.normalized() * ln; up = Vector((0, 0, 1))
        g = lambda u, v: a.lerp(c, u) + dr * v + Vector((0, 0, -.03 * v * v + .008 * math.sin(u * 5 + i))); T_ = box_uv("a1", "t"); half = (T_[0], (T_[1] + T_[3]) / 2, T_[2], T_[3]); mb.grid(n, n, lambda u, v: g(u, v), "rt_box", rect=half); mb.grid(n, n, lambda u, v: g(1 - u, v) + Vector((0, 0, .004)), "rt_box", rect=IN)
    mb.quad((w / 2, d / 2, .006), (-w / 2, d / 2, .006), (-w / 2, -d / 2, .006), (w / 2, -d / 2, .006), "rt_box", rect=IN); mb.quad((-w / 2, d / 2, 0), (w / 2, d / 2, 0), (w / 2, -d / 2, 0), (-w / 2, -d / 2, 0), "rt_box", rect=box_uv("plain", "s"))
    if L < 2:                                                # packing paper
        r = random.Random(2); n = 7 if L == 0 else 4; hh = [[r.uniform(.03, .17) for _ in range(n + 1)] for _ in range(n + 1)]; mb.grid(n, n, lambda u, v: ((.27 - .54 * u) * 1.0, (.17 - .34 * v) * -1.0, hh[int(round(v * n))][int(round(u * n))] * (1 if 0 < u < 1 and 0 < v < 1 else .4) + .02), "paper", rect=(0, 0, 1.4, 1.0), smooth=20)
@reg("box_crushed", dist=(8, 18, 1e9), ao_len=.2)
def _(mb): carton(mb, "b2", 21, size=(.6, .36, .4), amount=2.6, crush=.34, div=5 if mb.lod == 0 else 2)

def rack(mb, seed=1, loads=None):
    """Pallet racking bay 2.7 x 1.1 x 4.6: two braced frames, three beam levels, wire decks, column guards."""
    L = mb.lod; r = random.Random(seed); u0, u1, vm = strip_uv("rack"); X, D = 1.31, .50; um = lerp(u0, u1, .5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * X, sy * D; a, b = x - .04, x + .04; rc = (u0, 0, u1, 4.6 * vm)
            mb.box(a, b, y - .035, y + .035, 0, 4.6, "rt_trim", faces="xXyYZ", rects={"X": rc, "x": rc, "Y": rc, "y": rc}, bev=0)
            if L < 2: mb.box(x - .075, x + .075, y - .07, y + .07, 0, .008, "@rack_g", faces="xXyYZ")
            if L == 0: [mb.cyl((x + q, y - sy * .055, .008), (x + q, y - sy * .055, .024), .011, "@metal:dzinc", 6, caps=(False, True)) for q in (-.058, .058)]
            if sy > 0 and L < 2: mb.box(x - .062, x + .062, y - .01, y + .062, 0, .40, "@safety", bev=.008, faces="xXYZ")              # column guard
        zs = [.18, 1.0, 1.82, 2.64, 3.46, 4.28]
        for i, z in enumerate(zs):
            if L < 2: mb.box(sx * X - .018, sx * X + .018, -D + .035, D - .035, z - .02, z + .02, "@rack_g", faces="xXzZ" if L == 0 else "xX")
            if i < 5:
                a, b = (-D + .04, D - .04) if i % 2 else (D - .04, -D + .04); p, q = Vector((sx * X, a, z)), Vector((sx * X, b, zs[i + 1])); k = Vector((0, -(q - p).z, (q - p).y)).normalized() * .018
                for s in (1, -1): mb.poly([p + Vector((s * .015, 0, 0)) + k, q + Vector((s * .015, 0, 0)) + k, q + Vector((s * .015, 0, 0)) - k, p + Vector((s * .015, 0, 0)) - k], (s, 0, 0), "@rack_g")
    for li, z in enumerate((1.50, 3.00, 4.40)):
        for sy in (-1, 1):
            f = "YyZz"; mb.box(-X + .04, X - .04, sy * D - .024, sy * D + .024, z - .11, z, "@rack_o", bev=.003 if L == 0 else 0, faces=f)
            if L == 0:
                for sx in (-1, 1): mb.box(sx * (X - .038) - .004, sx * (X - .038) + .004, sy * D - .034, sy * D + .034, z - .15, z + .03, "@rack_o", faces="xXyYzZ")
            if sy > 0 and L < 2 and li < 2:                  # location label
                x = r.uniform(-.7, .7); mb.quad((x + .10, sy * D + .0255, z - .085), (x - .10, sy * D + .0255, z - .085), (x - .10, sy * D + .0255, z - .025), (x + .10, sy * D + .0255, z - .025), "rt_trim", rect=part_uv("barcode"))
        if L == 0:                                           # wire deck
            for i in range(23): x = lerp(-X + .06, X - .06, i / 22); mb.tube([(x, -D + .01, z + .006), (x, D - .01, z + .006)], .0032, "rt_zinc", 3)
            for y in np.linspace(-.40, .40, 6): mb.tube([(-X + .05, y, z + .001), (X - .05, y, z + .001)], .0036, "rt_zinc", 3)
        elif L == 1: mb.quad((X - .05, D, z + .004), (-X + .05, D, z + .004), (-X + .05, -D, z + .004), (X - .05, -D, z + .004), "rt_wire", rect=(0, 0, 10, 4))
        else: mb.quad((X - .05, D, z + .004), (-X + .05, D, z + .004), (-X + .05, -D, z + .004), (X - .05, -D, z + .004), "rt_wire", rect=(0, 0, 10, 4))
    if L < 2: mb.box(-.6, .6, D + .025, D + .027, 4.31, 4.39, "sign", faces="Y", rects={"Y": au.sign("hazard_stripe")})
def load(kind):
    def f(mb): 
        with mb.set(lod=min(2, mb.lod + 0)): kind(mb)
    return f
def rack_full(which):
    def f(mb):
        rack(mb, 5 + which); r = random.Random(40 + which); g = lambda *a: grid_a(*a)
        P = {"a": lambda m, s: (planks(m, s), layers(m, [(g(("a1", "a3"), s), 0), (g(("a1",), s + 1), 0), (g(("a1",), s + 2)[1:4], 1)], s)), "b": lambda m, s: (planks(m, s), layers(m, [(g(("a2",), s), 0), (g(("a2",), s + 1), 0), (g(("a2",), s + 2), 0)], s)), "tv": lambda m, s: tvs(m), "one": lambda m, s: (planks(m, s), layers(m, [(g(("a3",), s), 0), (g(("a3", "a1"), s + 1)[:3], 1)], s)), "p": lambda m, s: planks(m, s), "low": lambda m, s: (planks(m, s), layers(m, [(g(("a1",), s)[:4], 1)], s))}
        plan = {0: [["b", "a"], ["a", "one"], ["b", "p"], ["a", None]], 1: [["tv", None], ["b", "a"], ["one", "b"], [None, "one"]]}[which]
        for li, z in enumerate((0, 1.51, 3.01, 4.41)):
            for si, x in enumerate((.64, -.64)):
                k = plan[li][si]
                if not k: continue
                if li == 3: k = "low"                        # keep the top under the roof
                with mb.at((x + r.gauss(0, .015), r.gauss(0, .02), z), (0, 0, r.gauss(0, 1) + (180 if r.random() < .5 else 0))), mb.set(lod=max(mb.lod, 1) if li else mb.lod): P[k](mb, li * 2 + si + 3)
    return f
T["rack_pallet"] = lambda: publish("rack_pallet", lod3(lambda mb: rack(mb)), dist=(14, 34, 1e9), ao_len=.4, floor=.4, margin=.02)
for i, c in enumerate("ab"): T["rack_full_" + c] = (lambda i, c: lambda: publish("rack_full_" + c, lod3(rack_full(i)), dist=(14, 34, 1e9), ao_len=.5, floor=.4, margin=.02))(i, c)

if __name__ == "__main__": run(T)
