"""Garden: planter_table, tree_pot_a (ficus), tree_pot_b (spruce), grill, fence_panel, soil_pallet.
blender -b --factory-startup -P art/props/depts_garden.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_kit import *

# ------------------------------------------------------------------------------------------------ leaf cards
STEM = dict(ficus_a=(.96, .02, 130), ficus_b=(.48, .0, 92), monstera=(.41, .62, -80), fern=(.50, .0, 90), spruce_a=(.06, .40, 22), spruce_b=(.86, .0, 112), palm=(.03, .0, 50), snake=(.5, .0, 90), grass=(.45, .0, 90), heather=(.5, .0, 90), poinsettia=(.5, .5, 90), mum=(.5, .5, 90), mum2=(.5, .5, 90), mums=(.5, .5, 90))   # where the stem starts and which way it grows
def leaf(mb, name, base, d, up, size, droop=0.0, n=1, center=(0, 0, 0), round_=.75, curl=0.0, crop=None):
    """One cut-out card. base = stem point, d = growth direction, up = the side the leaf shows, size = height of the picture in meters. Normals lean outward from `center` so a plant shades like a volume."""
    au_, av, an = STEM[name]; R = cell("lf_" + name); asp = atlas()["lf_" + name]["m"][1]; H = size; W = size / asp; base, d, up, C = Vector(base), Vector(d).normalized(), Vector(up), Vector(center); side = d.cross(up)
    if side.length < 1e-4: side = d.orthogonal()
    side.normalize(); nn = side.cross(d).normalized(); a = an * D2R; gx, gy = math.cos(a), math.sin(a); V, U, N = [], [], []; cs = [(0, 0), (1, 0), (1, 1), (0, 1)]; t_ = [((u - au_) * W * gx + (v - av) * H * gy) for u, v in cs]; t0, t1 = min(t_), max(t_)
    def P(u, v):
        x, y = (u - au_) * W, (v - av) * H; t = x * gx + y * gy; s_ = x * gy - y * gx; k = max(0, t) / max(t1, 1e-6); p = base + d * t + side * s_; p += Vector((0, 0, -1)) * droop * size * k * k + nn * curl * size * (s_ / size) ** 2; return p
    m = n if mb.lod == 0 else max(1, n // 2) if mb.lod == 1 else 1; along_u = abs(gx) > abs(gy); F, T = [], []
    for i in range(m + 1):
        for j in (0, 1): u, v = (i / m, j) if along_u else (j, i / m); V.append(tuple(P(u, v))); T.append((R[0] + (R[2] - R[0]) * u, R[1] + (R[3] - R[1]) * v))
    for i in range(m): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    f = F[0]; g = (Vector(V[f[1]]) - Vector(V[f[0]])).cross(Vector(V[f[2]]) - Vector(V[f[0]])); mid = sum((Vector(v) for v in V), Vector()) / len(V); out = (mid - C); out = out.normalized() if out.length > 1e-6 else Vector((0, 0, 1))
    if g.dot(out * .6 + up * .8) < 0: F = [q[::-1] for q in F]; g = -g
    g.normalize(); nv = lambda i, s, z: tuple(((Vector(V[i]) - C).normalized() * round_ + g * s * (1 - round_) + Vector((0, 0, z))).normalized()); B = [q[::-1] for q in F]          # both sides are drawn, each with light of its own: a flipped normal would turn the back black
    mb.add(V, F + B, [[T[i] for i in q] for q in F + B], "dp_leaves", 180, normals=[[nv(i, 1, .15) for i in q] for q in F] + [[nv(i, -.7, .35) for i in q] for q in B])
def dirv(a, e): return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
def pot(mb, x, y, z, r, h, mat="@terracotta", soil=True, segs=12):
    with mb.at((x, y, z)):
        if mb.lod > 1: mb.rev([(r * .72, 0), (r, h)], mat, 6, lo=6); soil and mb.rev([(r, h * .92), (0, h * .92)], "soil", 6, lo=6); return
        mb.rev([(r * .72, 0), (r * .94, h * .80), (r * .98, h * .80), (r, h), (r * .90, h), (r * .88, h * .86)], mat, segs, lo=6)
        if soil: mb.rev([(r * .89, h * .86), (0, h * .90)], "soil", segs, lo=6)
def plant(mb, kind, x, y, z, s, r):
    """Small shop plant; z = soil height, s = overall scale."""
    L = mb.lod; k = 1 if L == 0 else .6 if L == 1 else .5; C = (x, y, z + .02); r = random.Random(f"{kind} {x:.3f} {y:.3f} {z:.3f}")          # own dice: every level of detail draws a different number of leaves
    if kind == "mums":                                      # dome of blossoms over a skirt of leaves
        R = cell("lf_mums"); h = s * .72; seg = 12 if L == 0 else 7 if L == 1 else 5; cu, cv, ru, rv = (R[0] + R[2]) / 2, (R[1] + R[3]) / 2, (R[2] - R[0]) / 2, (R[3] - R[1]) / 2; V = [(x, y, z + h)]; T = [(cu, cv)]; F = []; rows = (.35, .68, .96) if L == 0 else (.5, .96); tw = r.uniform(0, 6)
        for q in rows:
            for i in range(seg): a = math.tau * i / seg; e = q * 1.45; b = s * (1 + .06 * math.sin(a * 3 + tw)); V.append((x + math.cos(a) * math.sin(e) * b, y + math.sin(a) * math.sin(e) * b, z + h * .30 + h * .72 * math.cos(e) + .010 * math.sin(a * 5 + tw))); T.append((cu + math.cos(a + tw) * ru * q * 1.03, cv + math.sin(a + tw) * rv * q * 1.03))
        for i in range(seg): F.append((0, 1 + i, 1 + (i + 1) % seg))
        for j in range(len(rows) - 1):
            for i in range(seg): a, b = 1 + j * seg + i, 1 + j * seg + (i + 1) % seg; F.append((a, a + seg, b + seg, b))
        mb.add(V, F, [[T[i] for i in f] for f in F], "dp_leaves", 180)
        for i in range(int(7 * k)): a = math.tau * i / int(7 * k) + tw; leaf(mb, "ficus_a", (x, y, z), dirv(a, .1), (0, 0, 1), s * .95, .2, 1, C)
    elif kind == "poinsettia":
        n = (5, 4, 3)[min(L, 2)]
        for i in range(n + 1):
            a = math.tau * i / n + r.uniform(-.2, .2); q = 0 if i == n else 1; c = Vector((x + math.cos(a) * s * .52 * q, y + math.sin(a) * s * .52 * q, z + s * (1.22 - .30 * q) + r.uniform(-.02, .02))); up = (Vector((math.cos(a) * .75 * q, math.sin(a) * .75 * q, 1))).normalized(); t = up.orthogonal().normalized(); leaf(mb, "poinsettia", c, t @ Matrix.Rotation(r.uniform(0, 6), 3, up), up, s * r.uniform(1.0, 1.2) * (1, 1.08, 1.2)[min(L, 2)], 0, 1, C, .45)
        for i in range(int(9 * k)): a = r.uniform(0, 6.28); leaf(mb, "ficus_a", (x, y, z + s * .2), dirv(a, r.uniform(.0, .6)), (0, 0, 1), s * .95, .25, 1, C)
        if L == 0: mb.tube([(x, y, z), (x, y, z + s * .9)], .006, "@moss", 4)
    elif kind in ("heather", "grass", "snake"):
        n = max(2, int({"heather": 5, "grass": 3, "snake": 3}[kind] * k + .5)); a0 = r.uniform(0, 3)
        for i in range(n): a = a0 + math.pi * i / n; o = r.uniform(-.12, .12) * s; leaf(mb, kind, (x + math.sin(a) * o, y - math.cos(a) * o, z - s * .06), (0, 0, 1), (math.cos(a + 1.57), math.sin(a + 1.57), .25), s * {"heather": 1.0, "grass": 1.5, "snake": 1.9}[kind], 0, 1, C, .6)
    elif kind == "fern":
        for i in range(int(13 * k)): a = i * 2.4 + r.uniform(-.2, .2); e = r.uniform(.45, 1.25); leaf(mb, "fern", (x, y, z), dirv(a, e), (0, 0, 1), s * r.uniform(1.2, 1.6), .75 * (1.3 - e * .6), 3, C, .55)
    elif kind == "monstera":
        for i in range(int(8 * k + 1)):
            a = i * 2.4 + r.uniform(-.2, .2); e = r.uniform(.75, 1.25); q = Vector((x, y, z)) + dirv(a, e) * s * r.uniform(1.0, 1.7); L < 2 and mb.tube([(x, y, z), tuple(Vector((x, y, z)).lerp(q, .55) + Vector((0, 0, .02))), tuple(q)], .004, "@moss", 4); leaf(mb, "monstera", q, dirv(a, -.35), (math.cos(a) * .4, math.sin(a) * .4, 1), s * r.uniform(1.0, 1.35), .15, 2, C, .45)
    elif kind == "spruce":
        for j in range(int(5 * k + 1)):
            t = j / int(5 * k + 1); m = 5 if L == 0 else 3
            for i in range(m): a = i * math.tau / m + j * .7; leaf(mb, "spruce_a", (x, y, z + s * (.25 + t * 1.7)), dirv(a, .15 + t * .7), (0, 0, 1), s * (1.05 - t * .55), .18, 1, C, .6)
        leaf(mb, "spruce_a", (x, y, z + s * 1.75), (0, 0, 1), (1, 0, 0), s * .6, 0, 1, C, .6); leaf(mb, "spruce_a", (x, y, z + s * 1.75), (0, 0, 1), (0, 1, 0), s * .6, 0, 1, C, .6); mb.tube([(x, y, z), (x, y, z + s * 1.9)], .008, "@brown", 4)
def tray(mb, x, y, z, w, d, h, mat="@black"):
    mb.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, mat, bev=.004, faces="xXyY"); mb.quad((x + w / 2 - .01, y - d / 2 + .01, z + h * .7), (x + w / 2 - .01, y + d / 2 - .01, z + h * .7), (x - w / 2 + .01, y + d / 2 - .01, z + h * .7), (x - w / 2 + .01, y - d / 2 + .01, z + h * .7), "soil") if False else mb.box(x - w / 2 + .012, x + w / 2 - .012, y - d / 2 + .012, y + d / 2 - .012, z, z + h * .72, "soil", faces="Z")
def planter_table(mb):
    """Nursery bench: galvanised frame, slatted timber top, potted plants, a shelf of trays and bags below."""
    L = mb.lod; X, Y, Z = 1.20, .50, .78; r = random.Random(18); M = "metal_galv"; W = "wood_pallet"
    for sx in (-1, 0, 1):
        for sy in (-1, 1): mb.box(sx * (X - .06) - .022, sx * (X - .06) + .022, sy * (Y - .07) - .022, sy * (Y - .07) + .022, 0, Z - .04, M, faces="xXyY")
    for z in (.182, Z - .075): [mb.box(-X + .04, X - .04, sy * (Y - .07) - .018, sy * (Y - .07) + .018, z, z + .036, M) for sy in (-1, 1)]; [mb.box(sx * (X - .06) - .018, sx * (X - .06) + .018, -Y + .07, Y - .07, z, z + .036, M) for sx in (-1, 0, 1)]
    ns = 6 if L < 2 else 1; ws = 2 * (Y - .095) / ns        # the shelf: boards on the lower rails, between the legs
    for i in range(ns): y = -Y + .095 + i * ws; mb.box(-X + .045, X - .045, y, y + ws - (.014 if L < 2 else 0), .218, .236, W, bev=.002)
    n = 7 if L < 2 else 1
    for i in range(n): w = (2 * Y - .02) / n; y = -Y + .01 + i * w; mb.box(-X, X, y, y + w - (.016 if L < 2 else 0), Z - .038, Z - .016, W, bev=.002)
    mb.box(-X, X, Y - .022, Y, Z - .016, Z + .075, W, bev=.002); mb.box(-X, X, -Y, -Y + .022, Z - .016, Z + .075, W, bev=.002); [mb.box(s * X, s * (X - .022), -Y + .022, Y - .022, Z - .016, Z + .075, W, bev=.002) for s in (-1, 1)]
    kinds = ["mums", "poinsettia", "heather", "fern", "mums", "poinsettia", "snake"]; zt = Z - .016; k = 0
    for row, y in enumerate((.29, .0, -.29)):
        n = 7
        for i in range(n):
            x = X - .19 - i * (2 * X - .38) / (n - 1) + r.uniform(-.02, .02); kind = kinds[(i // 2 + row * 3) % 6] if row else ("mums", "mums", "poinsettia", "poinsettia", "heather", "heather", "heather")[i]
            if r.random() < .10: continue
            if row == 2 and i in (1, 4): kind = "snake" if i == 1 else "monstera"
            if row == 1 and i in (2, 5): kind = "fern"
            rp = .085; h = .12; rot = r.uniform(-3, 3); pot(mb, x, y + r.uniform(-.015, .015), zt, rp, h, r.choice(("@terracotta", "@black", "@dgreen", "@terracotta")), segs=10 if L == 0 else 7); plant(mb, kind, x, y, zt + h * .88, {"mums": .155, "poinsettia": .155, "heather": .20, "fern": .20, "snake": .20, "monstera": .21}[kind], r)
    if L == 2:                                               # far away: sign, trays, pots and sacks as simple shapes
        with mb.at((-.86, Y - .02, zt)): front(mb, "dc_mums", 0, .004, .0045, w=.142)
        for x in (.72, .28): mb.box(x - .20, x + .20, -.26, .30, .236, .32, "@black", faces="xXyY"); mb.quad((x + .199, .299, .318), (x - .199, .299, .318), (x - .199, -.259, .318), (x + .199, -.259, .318), "soil"); [plant(mb, "heather", x + a * .10, .02 + b * .15, .285, .13, r) for a in (-1, 1) for b in (-1, 0, 1)]
        pot(mb, -.36, -.12, .236, .11, .31, "@terracotta", soil=False); bag(mb, "bag_soil", -.86, .0, .236, .50, .36, .12, 4, r); bag(mb, "bag_mulch", -.84, .02, .345, .50, .36, .11, -7, r)
    with mb.at((.36, Y - .16, zt), (64, 0, 24)): pot(mb, 0, 0, 0, .085, .12, "@terracotta", segs=10) if L < 2 else None      # one knocked over
    if L < 2:
        flatpic(mb, "plant_tag_a", .43, Y - .06, zt + .003, w=.05, rot=20)
        for x, n_ in ((.95, "plant_tag_a"), (.18, "plant_tag_b"), (-.55, "plant_tag_a")):
            with mb.at((x, Y + .001, Z - .004)): w = .11; h = fit(n_, w)[1]; front(mb, n_, 0, 0, 0, w=w) if h < .09 else front(mb, n_, 0, 0, 0, h=.075)
        with mb.at((-.86, Y - .02, zt)): mb.box(-.075, .075, -.004, .004, .0, .245, "@white", bev=.002); front(mb, "dc_mums", 0, .004, .0045, w=.142)
        for i, x in enumerate((.72, .28)): tray(mb, x, .02, .236, .40, .56, .07); [plant(mb, "heather", x + a * .10, .02 + b * .15, .285, .13, r) for a in (-1, 1) for b in (-1, 0, 1)]
        for i in range(4): pot(mb, -.36, -.12 + i * .001, .236 + i * .055, .11, .15, "@terracotta", soil=False, segs=10)
        bag(mb, "bag_soil", -.86, .0, .236, .50, .36, .12, 4, r); bag(mb, "bag_mulch", -.84, .02, .345, .50, .36, .11, -7, r)
def bag(mb, name, x, y, z, w, d, h, yaw, r, spill=False):
    """Filled plastic sack lying flat, picture up; sealed ends."""
    L = mb.lod; nx, ny = (7, 5) if L == 0 else (4, 3); m, R, _ = pic(name); s1, s2 = r.uniform(0, 9), r.uniform(0, 9)
    def Q(u, v, t):
        a, b = u * 2 - 1, v * 2 - 1; e = max(0, 1 - abs(a) ** 5) * max(0, 1 - abs(b) ** 6); q = e ** .34; lump = 1 + .10 * math.sin(a * 5 + s1) * math.cos(b * 4 + s2); edge = 1 - .035 * math.cos(b * math.pi * 1.0) * (abs(a) > .9)
        return (-a * w / 2 * edge * (1 - .04 * (1 - q)), b * d / 2 * (1 - .05 * (1 - abs(a)) * 0), h * (.42 + (.58 * lump * q if t else -.42 * q)) + (0 if e > 0 else -.0))
    if L > 1:                                                # far away: a slab with sloping sides
        c = ((-1, -1), (1, -1), (1, 1), (-1, 1)); V = [(i * w / 2 * k, j * d / 2 * k, z_) for k, z_ in ((.80, 0), (1.0, h * .42), (.87, h * .95)) for i, j in c]; q = lambda i, k: (R[0] + (R[2] - R[0]) * (.5 - c[i % 4][0] * .5 * k), R[1] + (R[3] - R[1]) * (.5 - c[i % 4][1] * .5 * k)); K = ((.81,), (.81, 1), (1, .81))
        F = [(8, 9, 10, 11)] + [(o + i, o + (i + 1) % 4, o + 4 + (i + 1) % 4, o + 4 + i) for o in (0, 4) for i in range(4)]
        with mb.at((x, y, z), (0, 0, yaw)): mb.add(V, F, [[q(i, K[0][0] if n == 0 else K[1 + (n - 1) // 4][i // 4 - (n - 1) // 4]) for i in f] for n, f in enumerate(F)], m, 60)
        return
    with mb.at((x, y, z), (0, 0, yaw)):
        us = (lambda u: (.5 - .5 * math.cos(u * math.pi)) * .72 + u * .28) if L == 0 else lambda u: (0, .075, .5, .925, 1)[round(u * 4)]; vs = us if L == 0 else lambda v: (0, .10, .90, 1)[round(v * 3)]
        mb.grid(nx, ny, lambda u, v: Q(us(u), 1 - vs(v), 1), m, uvfn=lambda u, v: (R[0] + (R[2] - R[0]) * us(u), R[1] + (R[3] - R[1]) * vs(v)), smooth=80)
        mb.grid(nx, ny, lambda u, v: Q(us(1 - u), 1 - vs(v), 0), m, uvfn=lambda u, v: (R[0] + (R[2] - R[0]) * us(1 - u), R[1] + (R[3] - R[1]) * vs(v)), smooth=80)
def soil_pallet(mb):
    """Stacked sacks on a timber pallet; one torn open."""
    L = mb.lod; r = random.Random(5); W = "wood_pallet"; X, Y = .60, .50
    for y in (-Y + .05, 0, Y - .05): mb.box(-X, X, y - .045, y + .045, 0, .022, W, bev=.002, faces="xXyYzZ" if L < 2 else "xXyYZ"); [mb.box(x - .07, x + .07, y - .045, y + .045, .022, .10, W, faces="xXyY") for x in (-X + .07, 0, X - .07)]
    n = 7 if L < 2 else 1; w = 2 * X / n
    for i in range(n): mb.box(-X + i * w + (.012 if L < 2 else 0), -X + (i + 1) * w - (.012 if L < 2 else 0), -Y, Y, .10, .122, W, bev=.002, turn=True)
    z = .122
    for k in range(6):
        h = .138; nm = "bag_soil" if k % 5 != 4 else "bag_mulch"
        for i, (x, y, w_, d_, a) in enumerate(((.295, .17, .62, .40, 0), (.295, -.27, .62, .40, 180), (-.32, .0, .92, .48, 90)) if k % 2 == 0 else ((-.295, .17, .62, .40, 0), (-.295, -.27, .62, .40, 180), (.32, .0, .92, .48, -90))):
            if k == 5 and i == 2: continue
            bag(mb, nm, x + r.uniform(-.012, .012), y + r.uniform(-.012, .012), z - .012, w_, d_, h + .020, a + r.uniform(-3, 3), r)
        z += h
    if True:                                                 # spilled soil in front of the torn sack
        def heap(u, v):                                      # a low mound that ran out of the sack and leans against the pallet
            a = -.12 + u * (math.pi + .24); q = 1 - v; w = 1 + .13 * math.sin(u * 17 + 1) + .07 * math.sin(u * 41 + 2); R = q ** .9; hgt = .155 * (.5 + .5 * math.cos(math.pi * min(1, R))) ** .85 + .010 * math.sin(u * 29 + v * 11) * math.sin(v * math.pi)
            return (.03 + .40 * R * w * math.cos(a), .500 + .30 * R * w * max(-.12, math.sin(a)), max(.0015, hgt + .0015))
        mb.grid((22, 9, 6)[min(L, 2)], (8, 3, 2)[min(L, 2)], heap, "soil", smooth=80)
        for i in range(30 if L == 0 else 0):
            a, q = r.uniform(.1, 3.0), r.uniform(.36, .60); c = r.uniform(.005, .012)
            with mb.at((.02 + q * math.cos(a), .485 + q * .8 * math.sin(a), c * .4), (r.uniform(0, 50), r.uniform(0, 50), r.uniform(0, 90))): mb.box(-c, c, -c * .8, c * .7, -c * .6, c * .7, "soil", bev=0)

# ------------------------------------------------------------------------------------------------ trees
def big_pot(mb, r, h, mat, segs=16):
    mb.rev([(r * .70, 0), (r * .74, .01), (r * .93, h * .84), (r, h * .86), (r, h), (r * .90, h), (r * .87, h * .88)], mat, segs, lo=8, smooth=35); mb.rev([(r * .87, h * .88), (r * .4, h * .93), (0, h * .95)], "soil", segs, lo=8)
def thin(mb, cards):
    """Draws the leaf cards of a tree; far versions keep some of them, larger, around the same centers."""
    k, q = ((1, 1.0), (2, 1.30), (3, 1.50))[min(mb.lod, 2)]
    for i, (name, base, d, up, size, droop, n, C, ro) in enumerate(cards):
        if i % k == (i // 12) % k: d = Vector(d).normalized(); leaf(mb, name, Vector(base) - d * size * (q - 1) * .5, d, up, size * q, droop, n, C, ro)
def tree_pot_a(mb):
    """Indoor ficus, 2.2 m."""
    L = mb.lod; r = random.Random(7); big_pot(mb, .25, .52, "@gray"); z0 = .48; C = Vector((0, 0, 1.52)); tips = []
    trunk = [(0, 0, z0), (.012, .01, .72), (-.018, .02, .98), (.01, 0, 1.22), (.0, -.01, 1.52), (.015, .01, 1.85)]
    for t in range(2 if L == 0 else 1):                      # two stems twisted round each other
        q = [(x + .026 * math.cos(i * 1.6 + t * 3.14) * (1 if L == 0 else 0), y + .026 * math.sin(i * 1.6 + t * 3.14) * (1 if L == 0 else 0), z) for i, (x, y, z) in enumerate(trunk)]; mb.tube(bend(q, .08, 2) if L == 0 else q, .021, "dp_bark", 7 if L == 0 else 5)
    nb = 15; cards = []
    for i in range(nb):
        t = i / max(nb - 1, 1); a = i * 2.4 + r.uniform(-.3, .3); z = 1.06 + t * .74; e = .35 + .75 * t; l = (.25 - .08 * abs(t - .4) - .06 * t) * r.uniform(.85, 1.15); p = Vector((0, 0, z)); q = p + dirv(a, e) * l; m = p.lerp(q, .5) + Vector((0, 0, .03)); mb.tube([tuple(p), tuple(m), tuple(q)], .008, "dp_bark", 4) if L == 0 or L == 1 and i % 2 else None; tips.append((p, m, q, a))
    for p, m, q, a in tips:
        for j in range(8): t = (j + .6) / 8; c = p.lerp(q, .35 + t * .75); b = a + r.uniform(-1.4, 1.4); cards.append(("ficus_b" if j % 3 else "ficus_a", c, dirv(b, r.uniform(-.25, .8)), (r.uniform(-.4, .4), r.uniform(-.4, .4), 1), r.uniform(.21, .29), .30, 2, C, .7))
    for i in range(26): a = i * 2.4; e = r.uniform(-.3, 1.4); cards.append(("ficus_b", C + dirv(a, e) * r.uniform(.03, .24) + Vector((0, 0, r.uniform(-.2, .3))), dirv(a + .4, e * .8), (0, 0, 1), .27, .25, 2, C, .7))
    thin(mb, cards)
    if L < 2: tag_(mb, "plant_tag_b", .22, .12, .56)
def tag_(mb, name, x, y, z):
    with mb.at((x, y, z), (0, 0, -18)): w = .10; front(mb, name, 0, .0, 0, w=w, two=True); mb.box(-.004, .004, -.001, .001, -.12, 0, "@white", faces="xXyY")
def tree_pot_b(mb):
    """Potted spruce, 2.8 m."""
    L = mb.lod; r = random.Random(11); H = 2.8; z0 = .58; big_pot(mb, .30, .62, "@dgreen"); C = Vector((0, 0, 1.3)); mb.cyl((0, 0, z0), (0, 0, H - .16), .036, "dp_bark", 8, r1=.008)
    mb.rev([(.135, .86), (.08, 1.45), (.012, 2.10)], "@black", (8, 9, 12)[min(L, 2)]); cards = []; rows = 18                        # the deep shade between the branches
    q = random.Random(5)
    for j in range(13):                                      # twigs that hang from the branches like shingles: they make the tree full when seen from the side
        t = j / 12; z = .98 + t * 1.50; R = .335 * (1 - t) ** .80 + .065; m = max(4, int(round(8 * (1 - .5 * t)))); a0 = j * 2.4
        for i in range(m):
            a = a0 + math.tau * i / m + q.uniform(-.16, .16); low = max(0, 1 - j / 2.5); e = -.80 + .35 * t + .50 * low + q.uniform(-.14, .14); s = (R * .95 + .13) * q.uniform(.95, 1.12) * (1 - .18 * low); n = "spruce_b" if (i + j) % 4 == 0 and j > 1 else "spruce_a"; d = dirv(a, e); w = Vector((-math.sin(a), math.cos(a), 0)) * q.uniform(-.35, .35)
            if L < 2 or (i + j) % 3: k = 1.18 if L > 1 else 1.0; leaf(mb, n, Vector((0, 0, z)) + dirv(a, 0) * R * .32, d + w, dirv(a, .55), s * k * (1.10 if n == "spruce_b" else 1), .10, 2, C, .62)
    for j in range(rows):
        t = j / (rows - 1); z = .80 + t * 1.78; R = .335 * (1 - t) ** .80 + .065; m = max(4, int(round(11 * (1 - .55 * t)))); a0 = j * 1.13
        for i in range(m): a = a0 + math.tau * i / m + r.uniform(-.14, .14); e = -.12 + .95 * t ** 2 + r.uniform(-.08, .08); s = R * r.uniform(1.0, 1.22); cards.append(("spruce_a", Vector((0, 0, z + r.uniform(-.03, .03))) + dirv(a, e) * R * .10, dirv(a, e), (r.uniform(-.25, .25), r.uniform(-.25, .25), 1), s * 1.0, .16, 2, C, .62))
    thin(mb, cards)
    for a in (0, 2.1, 4.2): leaf(mb, "spruce_b", (0, 0, H - .24), (.25 * math.cos(a), .25 * math.sin(a), 1), (math.cos(a + 1.5), math.sin(a + 1.5), 0), .26, 0, 1, C, .6)
    if L < 2:
        front(mb, "dc_tent", 0, .22, .001, w=.001) if False else tag_(mb, "plant_tag_a", .27, .14, .66)

# ------------------------------------------------------------------------------------------------ grill, fence
def grill(mb):
    """Gas grill: hood, side tables, doors, knobs, thermometer."""
    L = mb.lod; X = .40; K = "metal_dark"; S_ = "dp_pm_gray"; ST = "@metal:alu"; zb = .13
    mb.box(-X, X, -.24, .22, zb, .72, K, bev=.006); mb.box(-X + .01, X - .01, -.22, .20, zb - .02, zb, K)
    for s in (-1, 1):                                        # doors
        a, b = sorted((s * .004, s * (X - .008))); mb.box(a, b, .22, .243, zb + .02, .715, ST, bev=.004); L < 2 and mb.tube(bend([(s * .05, .243, .44), (s * .05, .272, .44), (s * .05, .272, .64), (s * .05, .243, .64)], .012, 2), .007, "@metal:steel", 8)
    # firebox and control panel
    mb.box(-X - .02, X + .02, -.26, .20, .72, .86, K, bev=.010); mb.profile([(.20, .72), (.285, .735), (.262, .855), (.20, .862)][::1], -X - .02, X + .02, ST, smooth=20, caps=True) if False else mb.box(-X - .02, X + .02, .20, .275, .735, .855, ST, bev=.008)
    for i in range(4):
        x = .27 - i * .18; mb.cyl((x, .275, .795), (x, .279, .795), .030, "@metal:steel", 18, caps=(False, True)); mb.cyl((x, .279, .795), (x, .306, .795), .023, "@black", 16, bev=.004); L == 0 and mb.box(x - .003, x + .003, .306, .309, .795, .816, "@white")
    # hood
    prof = [(.215, .865), (.225, .93), (.205, 1.03), (.14, 1.115), (.03, 1.150), (-.10, 1.145), (-.20, 1.09), (-.25, .99), (-.255, .865)]
    mb.profile(prof[::1], -X, X, "dp_pl_dgray", smooth=40, caps=True); [mb.box(s * X, s * (X + .022), -.258, .228, .862, .885, ST, bev=.003) for s in (-1, 1)] if L < 2 else None
    for s in (-1, 1): mb.extrude([], 0, 0, K) if False else mb.poly([(s * (X + .002), y, z) for y, z in prof], (s, 0, 0), "metal_dark")
    if L < 2:
        mb.tube(bend([(-.30, .222, .925), (-.30, .275, .930), (.30, .275, .930), (.30, .222, .925)], .02, 3), .011, "@metal:steel", 10); tilt = math.degrees(math.atan2(.065, .085))
        with mb.at((0, .176, 1.075), (-37, 0, 0)): mb.cyl((0, -.004, 0), (0, .012, 0), .042, "@metal:steel", 20, caps=(False, True), bev=.004); m, R, _ = pic("dc_gauge_temp"); mb.quad((.030, .0125, -.030), (-.030, .0125, -.030), (-.030, .0125, .030), (.030, .0125, .030), m, rect=R)
        with mb.at((0, .2065, 1.024), (-33, 0, 0)): front(mb, "dc_grill", .25, .004, .0015, w=.16)
        front(mb, "dc_grill", .0, .742, .2756, w=.001); mb.cyl((.33, -.10, 1.13), (.33, -.10, 1.16), .02, K, 8) if False else None
    for s in (-1, 1):                                        # side tables
        x0, x1 = sorted((s * (X + .02), s * .65)); mb.box(x0, x1, -.22, .20, .815, .845, ST, bev=.006); mb.box(x0, x1, .20, .225, .80, .845, ST, bev=.006); L < 2 and mb.tube([(s * .60, -.20, .812), (s * (X + .01), -.20, .64)], .008, K, 6); L < 2 and mb.tube([(s * .60, .17, .812), (s * (X + .01), .17, .64)], .008, K, 6)
    if L < 2:
        [mb.tube(bend([(.50 + i * .035, .225, .815), (.50 + i * .035, .245, .806), (.50 + i * .035, .250, .826)], .006, 2), .003, "@metal:steel", 5) for i in range(3)]
        with mb.at((.535, .248, .815)): mb.box(-.010, .010, 0, .004, -.30, 0, "@metal:steel", bev=.001); mb.box(-.038, .038, 0, .005, -.40, -.30, "@metal:steel", bev=.002)
        mb.quad((X - .03, -.2402, zb + .05), (-X + .03, -.2402, zb + .05), (-X + .03, -.2402, .68), (X - .03, -.2402, .68), K) if False else None
        with mb.at((-.24, -.33, 0)): mb.rev([(.0, .06), (.12, .06), (.135, .10), (.135, .30), (.12, .37), (.06, .41), (.035, .42), (.035, .46), (0, .46)], "@white", 14); mb.rev([(.11, .0), (.115, .06)], "@gray", 14); mb.tube([(.08 * math.cos(a), .08 * math.sin(a), .47) for a in [math.tau * i / 10 for i in range(10)]], .008, "@white", 5, closed=True); wire(mb, (0, 0, .46), (.20, .10, .62), .06, .008, "@black")
    else:                                                    # the white gas bottle would be missed
        with mb.at((-.24, -.33, 0)): mb.rev([(.11, .0), (.135, .10), (.135, .30), (.105, .385), (.036, .42), (.036, .45), (.085, .455), (.085, .48), (0, .48)], "@white", 8, lo=8)
    for sx in (-1, 1): [caster(mb, sx * (X - .05), y, .05, 0) for y in (-.18, .16)] if L < 2 else mb.box(sx * (X - .08), sx * (X - .03), -.2, .18, 0, zb - .024, "@black")
    if L < 2: card(mb, "dc_card_grill", -.53, -.02, .845, w=.14, tilt=14)
def fence_panel(mb):
    """Cedar fence panel: dog-eared boards on three rails."""
    L = mb.lod; X, H = 1.20, 2.40; r = random.Random(3); W = "wood_pallet"; n = 17; w = 2 * X / n
    for z in (.35, 1.20, 2.05): mb.box(-X, X, -.040, .0, z - .045, z + .045, W, bev=.003)
    for i in range(n if L < 2 else 1):
        x0, x1 = (-X + i * w + .003, -X + (i + 1) * w - .003) if L < 2 else (-X, X); h = H - r.uniform(0, .02); c = .035; y0, y1 = 0, .019 + r.uniform(0, .003); z0 = r.uniform(.0, .015) if L < 2 else 0; pts = [(x0, z0), (x1, z0), (x1, h - c), (x1 - c, h), (x0 + c, h), (x0, h - c)] if L < 2 else [(x0, 0), (x1, 0), (x1, h), (x0, h)]; u0 = r.uniform(0, 4); v0 = r.uniform(0, 4); uv = lambda p: (p[2] + u0, p[0] * 1.0 + v0)
        mb.poly([(x, y1, z) for x, z in pts], (0, 1, 0), W, uv=uv); mb.poly([(x, y0, z) for x, z in pts], (0, -1, 0), W, uv=uv)
        for j in range(len(pts)): a, b = pts[j], pts[(j + 1) % len(pts)]; mb.quad((b[0], y0, b[1]), (a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), W, rect=(b[1] + u0, 0, a[1] + u0, .02)) if L == 0 or j in (1, 3, 5) or (L == 2 and j == 2) else None
        if L == 0: [mb.cyl((x, y1, z + o), (x, y1 + .0015, z + o), .0045, "@metal:zinc", 5, caps=(False, True)) for z in (.35, 1.20, 2.05) for o in (.018,) for x in (x0 + .03, x1 - .03)]
    if L == 2:                                               # the dark joints between the boards
        for i in range(1, n): x = -X + i * w; mb.quad((x + .004, .0232, 0), (x - .004, .0232, 0), (x - .004, .0232, H - .02), (x + .004, .0232, H - .02), "@m_black"); mb.quad((x - .004, -.0008, 0), (x + .004, -.0008, 0), (x + .004, -.0008, H - .02), (x - .004, -.0008, H - .02), "@m_black")
    front(mb, "tag_clearance", .30, 1.45, .0245, w=.22)

T = dict(planter_table=lambda: ship("planter_table", planter_table, dist=(8, 19, 1e9), ao_len=.18), tree_pot_a=lambda: ship("tree_pot_a", tree_pot_a, dist=(9, 22, 1e9), ao_len=.2), tree_pot_b=lambda: ship("tree_pot_b", tree_pot_b, dist=(10, 26, 1e9), ao_len=.2),
    grill=lambda: ship("grill", grill, dist=(8, 20, 1e9)), fence_panel=lambda: ship("fence_panel", fence_panel, dist=(9, 24, 1e9)), soil_pallet=lambda: ship("soil_pallet", soil_pallet, dist=(8, 20, 1e9)))
if __name__ == "__main__": run(T)
