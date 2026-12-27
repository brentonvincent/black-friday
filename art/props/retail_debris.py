"""What a stampede leaves on the floor: debris_a groceries, debris_b paper and cardboard, debris_c clothes and toys, debris_d broken shelf and spilled drink,
glass_shards, flyer_pile and the wet hero flyer of the title screen. Loose goods are really dropped (rigid bodies), so nothing floats.
  blender -b --factory-startup -P art/props/retail_debris.py [-- debris_a glass_shards flyer_hero ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
from retail_names import box_uv, BOXES
from retail_general import canp
lerp = lambda a, b, t: a + (b - a) * t
T = {}
def reg(name, **pk):
    def deco(f):
        def go():
            out = []
            for L in range(3): mb = MB(L, 7); f(mb); out.append(mb)
            publish(name, out, **{**dict(dist=(8, 18, 1e9), ao_len=.12, grime=.45, floor=.55, margin=.036), **pk})
        T[name] = go; return f
    return deco
_rest = {}
def drop(mb, key, names, seed, r=.46, z=.12, step=.05, crush=(), top=.24):
    """Lets products fall once, then draws the same heap in every LOD. crush = indices of trampled boxes."""
    def hull(m, it): return [m @ Vector(v) for v in solid(it[0], it[1], it[2])[0]]
    def inside(m, it): q = hull(m, it); return max(max(abs(v.x), abs(v.y)) for v in q) < .66 and max(v.z for v in q) < top
    if key not in _rest:                                     # a few tries, keep the drop where the most goods stay on the patch
        best = -1
        for t in range(7):
            rng = random.Random(seed * 10 + t); it = [loose(n, rng, (-r, -r), (r, r), z + i * step) for i, n in enumerate(names)]; res = list(zip(settle(it, (), 120), it)); k = sum(inside(*q) for q in res)
            if k > best: best = k; _rest[key] = res
        print(f"     drop {key}: {best} of {len(names)} kept")
    for i, (n, (m, it)) in enumerate(zip(names, _rest[key])):
        if not inside(m, it) or (mb.lod == 2 and it[0] * it[1] < .03): continue
        with mb.mat(m): trampled(mb, n, seed + i) if i in crush else goods(mb, n, True)
def trampled(mb, p, seed):
    """A carton somebody stepped on: subdivided panels, caved-in front, bulging sides, one end burst open."""
    c = au.cell(p); w, h, d = c["size_m"]; r = random.Random(seed); L = mb.lod; R = pkg_rects(p); n, m = (6, 8) if L == 0 else (2, 3) if L == 1 else (1, 1); hits = [(r.uniform(-.3, .3) * w, r.uniform(.2, .8) * h, r.uniform(.05, .09), r.uniform(.6, .85)) for _ in range(3)]; ph = [r.uniform(0, 6) for _ in range(5)]
    def pt(a, k, b):                                         # a, b = -1..1, 0..1 across the face, k = depth -1 back .. 1 front
        x, z = a * w / 2, b * h; q = max(g * math.exp(-((x - hx) ** 2 + (z - hz) ** 2) / rr ** 2) for hx, hz, rr, g in hits); y = d / 2 * k
        if k > 0: y -= d * (q * .9) * k
        y += .004 * math.sin(x * 60 + z * 33 + ph[0]) * (1 if k > 0 else .4); x *= 1 + .06 * q; z += .008 * math.sin(x * 40 + ph[1]) * b; return (x, max(y, -d / 2 + .003) if k > 0 else y, z)
    mb.grid(n, m, lambda u, v: pt(1 - 2 * u, 1, v), "pkg", rect=R["Y"], smooth=22); mb.grid(n, m, lambda u, v: pt(2 * u - 1, -1, v), "pkg", rect=R["y"], smooth=22)
    mb.grid(1, m, lambda u, v: pt(1, 1 - 2 * (1 - u), v), "pkg", rect=R["X"], smooth=22); mb.grid(1, m, lambda u, v: pt(-1, 1 - 2 * u, v), "pkg", rect=R["x"], smooth=22)
    mb.grid(n, 1, lambda u, v: pt(1 - 2 * u, 1 - 2 * v, 1), "@kraft", smooth=22) if seed % 2 else [mb.grid(n, 1, lambda u, v: (lambda q: (q[0], q[1] + sg * d * .7 * v, q[2] + .020 * v))(pt(1 - 2 * u, sg, 1)), "@kraft", two=True, smooth=22, flip=sg < 0) for sg in (1, -1)]; mb.grid(n, 1, lambda u, v: pt(1 - 2 * u, 2 * v - 1, 0), "@kraft", smooth=22)
def sheet(mb, x, y, z, yaw, w, h, mat, rect, seed=0, curl=.02, n=None, wet=0.0, back=None):
    """One sheet of paper: flat in the middle, soft waves, a lifted corner or two."""
    r = random.Random(seed); L = mb.lod; nu, nv = n or ((3, 4) if L == 0 else (1, 1)); ph = [r.uniform(0, 6) for _ in range(4)]; lift = [r.random() ** 2.2 * curl * 2.4 for _ in range(4)]
    def P(u, v):
        c = lift[0] * max(0, 1 - 1.7 * (u + v)) + lift[1] * max(0, 1 - 1.7 * (1 - u + v)) + lift[2] * max(0, 1 - 1.7 * (u + 1 - v)) + lift[3] * max(0, 1 - 1.7 * (2 - u - v)); return ((.5 - u) * w, (.5 - v) * h, .0012 + curl * .12 * (1 + math.sin(u * 7 + ph[0]) * math.sin(v * 6 + ph[1])) + c)
    with mb.at((x, y, z), (0, 0, yaw)), mb.set(wet=wet):
        mb.grid(nu, nv, P, mat, rect=rect, smooth=80, two=True)
def flat_carton(mb, x, y, z, yaw, design, seed=0, bendy=.03):
    """A shipping carton that was opened and walked flat: two printed panels side by side with their flaps."""
    w, h, d = BOXES[design]["size"]; r = random.Random(seed); L = mb.lod; F, S, P = box_uv(design, "f"), box_uv(design, "s"), box_uv("plain", "f"); ph = [r.uniform(0, 6) for _ in range(5)]
    def H(px, py): return .004 + bendy * (.35 + .65 * abs(px) / (w + d) * 2) * (.5 + .5 * math.sin(px * 6 + py * 4 + ph[0])) * (.6 + .4 * math.sin(py * 7 + ph[1])) + .02 * max(0, abs(py) - h * .5) / d * (1 + math.sin(px * 5 + ph[2]))
    n = (3, 2) if L == 0 else (1, 1); X = [(-(w + d) / 2, -(w + d) / 2 + d, S), (-(w + d) / 2 + d + .006, (w + d) / 2, F)]
    with mb.at((x, y, z), (0, 0, yaw)):
        for x0, x1, R in X:
            mb.grid(*n, lambda u, v: (lambda a, b: (a, b, H(a, b)))(lerp(x1, x0, u), lerp(h / 2, -h / 2, v)), "rt_box", rect=R, smooth=60, two=True)
            for s in (-1, 1): k = r.uniform(.86, 1.0) * min(d, w) / 2; tw = r.uniform(-.03, .03); mb.grid(2 if L == 0 else 1, 1, lambda u, v: (lambda a, b: (a + tw * v, b, H(a, b) + .012 * v * math.sin(a * 9 + ph[3])))(lerp(x1 - .004, x0 + .004, u), s * (h / 2 + .003 + v * k)), "rt_box", rect=(P[0], P[1], P[0] + (P[2] - P[0]) * .9, P[1] + (P[3] - P[1]) * .45), smooth=60, flip=s > 0, two=True)
def folds(seed, h):
    """Cloth relief: a few long soft folds that cross, plus fine creases."""
    r = random.Random(seed); K = [(r.uniform(0, math.pi), r.uniform(9, 17), r.uniform(0, 6), r.uniform(.5, 1)) for _ in range(3)] + [(r.uniform(0, math.pi), r.uniform(24, 38), r.uniform(0, 6), r.uniform(.16, .28)) for _ in range(3)]
    def f(x, y):
        z = 0
        for a, k, p, g in K: t = x * math.cos(a) + y * math.sin(a); s = -x * math.sin(a) + y * math.cos(a); z += g * (1 - abs(math.sin(t * k * 1.7 + p + 1.2 * math.sin(s * k * .55 + p)))) ** 1.9 * (.5 + .5 * math.sin(s * 9 + p * 2))
        return h * z
    return f
def rag(mb, x, y, yaw, w, d, h, mat, seed=0):
    """Crumpled towel or bag."""
    r = random.Random(seed); nu, nv = [(22, 17), (8, 6), (3, 3)][mb.lod]; ph = [r.uniform(0, 9) for _ in range(6)]; F = folds(seed, h)
    def P(u, v):
        a, b = 1 - 2 * u, 1 - 2 * v; e = max(0, 1 - max(abs(a), abs(b)) ** 5); X, Y = a * w / 2 * (1 - .16 * b * b + .07 * math.sin(b * 5 + ph[0])), b * d / 2 * (1 - .14 * a * a + .08 * math.sin(a * 4.4 + ph[1])); return (X + .03 * math.sin(b * 2.6 + ph[2]), Y + .03 * math.sin(a * 2.9 + ph[3]), .003 + F(X, Y) * (.25 + .75 * e) + h * .35 * e * (.5 + .5 * math.sin(a * 2 + ph[4])))
    with mb.at((x, y, 0), (0, 0, yaw)): mb.grid(nu, nv, P, mat, rect=(0, 0, w * 2, d * 2), smooth=75)
def shirt(mb, x, y, yaw, col, seed=0, s=1.0, h=.042, art=None):
    """T-shirt dropped on the floor: body, two sleeves, collar, folds; one sleeve flipped inward."""
    r = random.Random(seed); L = mb.lod; ph = [r.uniform(0, 6) for _ in range(6)]; F = folds(seed + 5, h); rows = [0, .05, .10, .16, .22, .28, .34, .40, .46, .52, .58, .63, .68, .73, .78, .83, .88, .94, 1.0] if L == 0 else [0, .3, .6, .72, .86, 1.0] if L == 1 else [0, .7, 1.0]; nu = [22, 8, 4][L]
    def half(v): return .255 + .012 * math.sin(v * 9) if v < .60 else lerp(.255, .43, min(1, (v - .60) / .10)) if v < .74 else lerp(.43, .335, (v - .74) / .14) if v < .88 else lerp(.335, .085, (v - .88) / .12)
    def P(u, j):
        v = rows[round(j * (len(rows) - 1))]; a = 1 - 2 * u; X = a * half(v); Y = (.5 - v) * .68
        if v >= .60: Y += max(0, abs(X) - .24) * .75          # sleeves droop
        if X > .27: X = .27 - (X - .27) * .8                  # one sleeve folded over
        lift = .014 if a * half(v) > .27 else 0; X, Y = X + .05 * math.sin(Y * 6 + ph[0]) + .02 * math.sin(Y * 15 + ph[1]), Y * (1 - .10 * math.sin(a * 2.5 + ph[2])) + .035 * math.sin(X * 8 + ph[3]); e = max(0, 1 - abs(a) ** 6) * min(1, 5 * v + .15) * min(1, 5 * (1 - v) + .3); return (X * s, Y * s, .003 + lift + F(X, Y) * (.35 + .65 * e))
    with mb.at((x, y, 0), (0, 0, yaw)):
        mb.grid(nu, len(rows) - 1, P, "@paper:" + col, smooth=75, two=False)
        if art and L == 0: k = len(rows) - 1; mb.grid(8, 7, lambda u, j: Vector(P((7 + 8 * u) / 22, (5 + 7 * j) / k)) + Vector((0, 0, .0014)), "sign_mask", rect=au.sign(art), smooth=75)
        if L == 0:
            n = len(rows) - 1; C = [Vector(P(u, 1)) + Vector((0, -.004 - .030 * math.sin((u - .5) * math.pi + math.pi / 2) * 0, .004)) for u in np.linspace(0, 1, 7)]; D = [Vector(P(u, 1)) + Vector((0, .055 * math.cos((u - .5) * math.pi), .006)) for u in np.linspace(1, 0, 7)]; mb.tube(C + D[1:-1], .0055, "@paper:" + col, 5, closed=True)
def hanger(mb, x, y, z, yaw, tilt=0):
    if mb.lod == 2: return
    with mb.at((x, y, z + .006), (tilt, 0, yaw)): mb.tube(bend([(.0, .075, 0), (.20, -.015, 0), (.205, -.030, 0), (-.205, -.030, 0), (-.20, -.015, 0), (.0, .075, 0)], .012, 2 if mb.lod == 0 else 1), .0048, "@black", 5, lo=3); mb.tube([(0, .072, 0), (0, .110, 0), (.020, .135, 0), (.004, .155, 0), (-.018, .142, 0)], .0022, "@metal:steel", 4, lo=3)
def crushed_can(mb, x, y, yaw, seed=0):
    o = MB(mb.lod); canp(o); r = random.Random(seed); a, b, c = r.uniform(0, 6), r.uniform(.45, .7), r.uniform(.5, .8)
    o.V = [(p[0] * (1 + .30 * math.sin(p[2] * 45 + a)), p[1] * b + .010 * math.sin(p[2] * 60 + a), p[2] * c + p[0] * .25) for p in map(tuple, o.V)]; lo = min(-p[1] for p in o.V)
    mb.merge(o, trs((x, y, 0), (0, 0, yaw)) @ Matrix.Translation((0, 0, -lo + .001)) @ trs(rot=(90, 0, 0)))
def crumbs(mb, x, y, r0, n, mats, seed=0, s=(.006, .013)):
    r = random.Random(seed); n = n if mb.lod == 0 else n // 3 if mb.lod == 1 else 0
    for i in range(n):
        a, q = r.uniform(0, math.tau), r0 * r.random() ** .6; k = r.uniform(*s) * (1 if mb.lod == 0 else 1.7); h = k * r.uniform(.3, .7)
        with mb.at((x + q * math.cos(a), y + q * math.sin(a) * .8, .001), (0, 0, r.uniform(0, 360))): mb.box(-k, k, -k * .7, k * .7, 0, h, r.choice(mats), faces="Zxy" if mb.lod == 0 else "Z")
def ball(mb, x, y, R, seed=0, mat="@paper:m_white"):
    r = random.Random(seed); n, m = (9, 6) if mb.lod == 0 else (5, 3); J = {}
    def P(u, v):
        i, j = round(u * n) % n, round(v * m); k = J.setdefault((i if 0 < j < m else 0, j), r.uniform(.72, 1.12)); a, b = i / n * math.tau, math.pi * j / m; return (x + R * k * math.sin(b) * math.cos(a), y + R * k * math.sin(b) * math.sin(a), R * .86 - R * k * math.cos(b) * .92)
    mb.grid(n, m, P, mat, smooth=25)
def puddle(mb, x, y, R, mat, seed=0):
    r = random.Random(seed); n = mb.segs(44, 12); ph = [r.uniform(0, 6) for _ in range(4)]; f = lambda a: R * (1 + .13 * math.sin(2 * a + ph[0]) + .11 * math.sin(3 * a + ph[1]) + .07 * math.sin(5 * a + ph[2]) + .05 * math.sin(8 * a + ph[3]))
    with mb.set(wet=1.0): mb.poly([(x + f(a) * math.cos(a), y + f(a) * .8 * math.sin(a), .0022) for a in [i * math.tau / n for i in range(n)]], (0, 0, 1), mat)
    for i in range(5 if mb.lod == 0 else 0): a, q, s = r.uniform(0, math.tau), R * r.uniform(1.25, 1.8), r.uniform(.008, .022); mb.poly([(x + q * math.cos(a) + s * math.cos(b), y + q * math.sin(a) * .8 + s * math.sin(b), .002) for b in [k * math.tau / 7 for k in range(7)]], (0, 0, 1), mat)
FL = ["flyer_a", "flyer_b", "flyer_c", "flyer_d"]
def flyer(mb, x, y, z, yaw, i, seed=0, wet=.2, curl=.02): sheet(mb, x, y, z, yaw, .22, .29, "sign_mask", au.sign(FL[i % 4]), seed, curl, wet=wet)
def slip(mb, x, y, z, yaw, seed=0): sheet(mb, x, y, z, yaw, .075, .30, "sign_mask", au.sign("receipt"), seed, .03, n=(1, 6) if mb.lod == 0 else (1, 2))

@reg("debris_a")
def _(mb):
    """Groceries: trampled cereal, cans, chips, a flattened carton."""
    flat_carton(mb, .12, -.14, 0, 24, "b2", 3, .02); flyer(mb, -.36, .30, 0, 35, 0, 2); slip(mb, .44, .36, 0, -50, 4)
    drop(mb, "a", ["honey_hoopla", "has_beens", "loud_chips", "cocoa_comets", "corn_fusion", "gummy_lawyers", "crunch_oclock", "soup_yesterday", "knot_sorry", "has_beens", "bran_new_day", "smear_campaign", "trail_mixup", "toaster_slabs"], 11, r=.44, crush=(0, 6, 10))
    crumbs(mb, -.12, .10, .30, 46, ["@paper:tan", "@paper:m_yellow", "@paper:m_sand"], 5); crumbs(mb, .30, -.34, .16, 20, ["@paper:m_brown", "@paper:brown"], 6); crushed_can(mb, .40, .06, 70, 3)
@reg("debris_b")
def _(mb):
    """Paper and cardboard: cartons walked flat, flyers, receipts, a carrier bag, foam corners."""
    flat_carton(mb, -.08, .16, 0, -14, "a1", 5, .03); flat_carton(mb, .22, -.34, .006, 68, "c1", 8, .02)
    for i, (x, y, a) in enumerate(((.42, .30, 20), (-.42, -.30, 130), (-.30, -.44, 80), (.10, -.10, 200), (.46, .06, 300))): flyer(mb, x, y, .008 if i == 3 else .001 * i, a, i, i + 3)
    for i, (x, y, a) in enumerate(((-.50, .05, 10), (.05, -.50, 100), (.30, .48, 65))): slip(mb, x, y, .002, a, i + 20)
    ball(mb, .52, -.44, .036, 3); ball(mb, -.14, -.36, .030, 4); ball(mb, -.52, .44, .033, 5, "@paper:kraft"); rag(mb, -.26, -.12, 40, .30, .24, .055, "@paper:white", 6)
    for x, y, a in ((.50, -.16, 25), (.40, -.24, 110)):
        with mb.at((x, y, 0), (0, 0, a)): mb.box(-.06, .06, -.018, .018, 0, .036, "foam", bev=.004 if mb.lod == 0 else 0, faces="xXyYZ"); mb.box(-.06, -.024, .018, .075, 0, .036, "foam", bev=.004 if mb.lod == 0 else 0, faces="xXYZ")
    crushed_can(mb, -.44, .22, 20, 8)
@reg("debris_c")
def _(mb):
    """Clothes and toys: shirts, towels, hangers, trampled game boxes, loose puzzle."""
    shirt(mb, -.22, .20, 24, "cloth_red", 1, art="shirt_a"); shirt(mb, .28, -.20, 128, "cloth_blue", 2, .92, art="shirt_b"); shirt(mb, .30, .34, -50, "cloth_gray", 4, .78, art="shirt_c"); rag(mb, -.38, -.36, -30, .38, .28, .045, "@paper:cloth_white", 3)
    for x, y, z, a, t in ((-.30, -.20, 0, 25, 0), (-.40, -.32, .004, 80, 0), (.06, .40, 0, -60, 0), (.24, -.16, .055, 140, 5)): hanger(mb, x, y, z, a, t)
    drop(mb, "c", ["block_party", "race_register", "slime_century", "bone_zone", "captain_overtime", "sky_puzzle"], 23, r=.36, z=.10, crush=(0, 3), top=.20)
    crumbs(mb, -.05, -.38, .26, 44, ["@red", "@yellow", "@blue", "@lime", "@tag"], 9, (.007, .011)); flyer(mb, .48, .08, 0, -20, 2, 9); slip(mb, -.52, .02, 0, 80, 10)
@reg("debris_d")
def _(mb):
    """Broken shelf board, price rail, spilled drink, glass jar, dust from the ceiling."""
    L = mb.lod; puddle(mb, .16, -.20, .27, "@cola", 3)
    with mb.at((-.14, .22, 0), (2.5, -3.5, 18)): mb.box(-.44, .44, -.17, .17, .002, .022, "@panel", bev=.003 if L == 0 else 0, faces="xXyYZz", warp=lambda p: (p[0], p[1] * (1 - .10 * max(0, p[0])), p[2] + .05 * max(0, p[0] - .1) ** 1.4)); mb.box(-.44, .44, .17, .178, -.002, .040, "@m_white", faces="xXyYZz", warp=lambda p: (p[0], p[1], p[2] + .05 * max(0, p[0] - .1) ** 1.4)); [front_tag(mb, x) for x in (-.30, .02, .27)] if L < 2 else None
    drop(mb, "d", ["mild_panic", "peach_therapy", "chili_forecast", "sudden_suds", "popped_off", "break_room", "pickle_dept"], 31, r=.42, z=.16, crush=(5,), top=.20)
    crushed_can(mb, .26, -.26, 10, 1); crushed_can(mb, .06, -.40, 75, 2); crumbs(mb, -.36, -.30, .24, 34, ["@paper:m_white", "@paper:dust", "@paper:m_gray"], 12, (.006, .022))
    r = random.Random(4)
    for i in range(16 if L == 0 else 5 if L == 1 else 0):
        a, q, s = r.uniform(0, math.tau), .30 * r.random() ** .6, r.uniform(.010, .035)
        with mb.at((.36 + q * math.cos(a), .20 + q * math.sin(a), .001), (r.gauss(0, 5), r.gauss(0, 5), r.uniform(0, 360))): mb.extrude([(s, 0), (-.4 * s, .7 * s), (-.7 * s, -.5 * s)], 0, .0035, "@clear", bottom=False)
    slip(mb, .50, -.46, 0, 30, 14); flyer(mb, -.46, -.10, 0, 100, 3, 15)
def front_tag(mb, x): u = small_uv("bagtag"); mb.quad((x + .03, .1786, -.0), (x - .03, .1786, -.0), (x - .03, .1786, .036), (x + .03, .1786, .036), "rt_labels", rect=u)

@reg("glass_shards", dist=(6, 14, 1e9), grime=.1, floor=.2)
def _(mb):
    """Tempered door glass and a few big blades, thinning out toward the rim."""
    L = mb.lod; r = random.Random(8)
    for i in range([26, 14, 6][L]):                          # big pieces
        a, q = r.uniform(0, math.tau), .46 * r.random() ** .7; s = r.uniform(.03, .10); n = r.choice((3, 4, 4, 5)); an = sorted(r.uniform(0, math.tau) for _ in range(n))
        if max((an[(k + 1) % n] - an[k]) % math.tau for k in range(n)) > 3.0: an = [k * math.tau / n + r.uniform(-.4, .4) for k in range(n)]
        up = i % 9 == 4 and L == 0
        with mb.at((q * math.cos(a), q * math.sin(a), .001), (r.uniform(12, 34) if up else r.gauss(0, 1.2), r.gauss(0, 1.2), r.uniform(0, 360))): P = [(s * r.uniform(.7, 1.25) * math.cos(b), s * r.uniform(.5, 1.0) * math.sin(b)) for b in an]; mb.extrude(P, 0, .005, "glass" if i % 3 else "@clear", bottom=False)
    for i in range([150, 34, 0][L]):                         # cubes of tempered glass
        a, q, s = r.uniform(0, math.tau), .60 * r.random() ** .62, r.uniform(.0035, .0085)
        with mb.at((q * math.cos(a), q * math.sin(a), 0), (0, 0, r.uniform(0, 360))): mb.box(-s, s, -s * r.uniform(.6, 1), s, 0, s * 1.1, "@clear", faces="xYZ")
@reg("flyer_pile", dist=(7, 16, 1e9), ao_len=.05)
def _(mb):
    """Weekly flyers dropped by a crowd, a few receipts and a trampled sale sheet."""
    r = random.Random(14); L = mb.lod
    for i in range([19, 12, 6][L]): a, q = r.uniform(0, math.tau), .44 * r.random() ** .8; flyer(mb, q * math.cos(a), q * math.sin(a), .0016 * i, r.uniform(0, 360), i, i + 30, wet=r.uniform(0, .6), curl=.018 + .02 * r.random())
    for i in range([5, 2, 0][L]): a, q = r.uniform(0, math.tau), r.uniform(.25, .52); slip(mb, q * math.cos(a), q * math.sin(a), .034, r.uniform(0, 360), i + 50)
    if L < 2: sheet(mb, .18, -.10, .032, 25, .30, .39, "rt_labels", small_uv("flyer_wet"), 77, .03, wet=.5); ball(mb, -.44, -.36, .034, 9); ball(mb, .47, .30, .030, 10, "@paper:m_red")
def hero(mb):
    """The flyer in the foreground of the title screen: a double page, soaked and wrinkled, its far half lying over some crumpled paper so that it faces the viewer.
    The title camera looks along -Z in the game, so this one mesh is read from Blender -Y. 0.42 x 0.30 m; the map shows it 1.45 times larger."""
    L = mb.lod; nu, nv = [(64, 46), (24, 17), (6, 4)][L]; W, H = .60, .43; r = random.Random(3); up = lambda v: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (v - .12) / .88))); C = [(r.uniform(0, 1), r.uniform(0, 1), r.uniform(0, math.pi), r.uniform(.5, 1.0)) for _ in range(9)]
    def P(u, v):
        x, y = (.5 - u) * W, (.5 - v) * H; z = .0016 + .098 * up(v) * (.80 + .20 * math.sin(u * 5.2 + .6)); y += .016 * up(v)
        for cu, cv, a, k in C: d = (u - cu) * W * math.cos(a) + (v - cv) * H * math.sin(a); t = -(u - cu) * W * math.sin(a) + (v - cv) * H * math.cos(a); z += .0042 * k * math.exp(-(d / .0075) ** 2) * math.exp(-(t / .10) ** 2) + .0016 * k * math.exp(-(d / .030) ** 2) * math.exp(-(t / .12) ** 2)      # creases
        z += .0011 * (1 + math.sin(u * 19 + v * 7)) * (1 + math.sin(v * 15 - u * 6 + 1)) * .5; q = max(0, 1 - 1.45 * ((1 - u) * 1.35 + (1 - v))); z += .050 * q ** 1.6; x += .020 * q ** 2; y += .016 * q ** 2; q = max(0, 1 - 2.4 * (u + v)); z += .014 * q ** 1.4; return (x, y, z)
    with mb.set(wet=1.0): mb.grid(nu, nv, P, "rt_flyer", smooth=80, flip=False, lm="Z")
    if L < 2: ball(mb, -.17, -.155, .036, 5); ball(mb, .13, -.165, .040, 6, "@paper:m_red"); ball(mb, .01, -.11, .024, 8)
def hero_lod(L):
    m = MB(L, 3)
    with m.at(rot=(0, 0, 180), scale=.7): hero(m)
    return m
T["flyer_hero"] = lambda: publish("flyer_hero", [hero_lod(L) for L in range(3)], dist=(3, 8, 1e9), ao_len=.05, ao=.7, grime=.25, floor=.15)
if __name__ == "__main__": run(T)
