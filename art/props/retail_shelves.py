"""Store shelving: 15 stocked sections, 8 looted ones, the end display and a tipped-over section.
  blender -b --factory-startup -P art/props/retail_shelves.py [-- shelf_cans shelf_*_loot ...]
A section is 1.22 x 0.90 x 2.10 m, double sided; sections butt together along X. Goods come from the package atlas at their real size."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
from retail_names import SHELF_CLEAN, SPINE_M, SPINES, TAG_M, TAG_RAIL, shelf_board, shelf_panel, tag_uv
HW, HD = .61, .45                                            # half width, half depth
STRIP = ["shelf_strip_a", "shelf_strip_b", "shelf_strip_c", "shelf_strip_d"]                  # printed price rails, only for the farthest level: nearer ones get real tags
DIST = (4, 11, 27, 1e9)                                      # the near level is for goods that are round or soft

CLEAN = {f: SHELF_CLEAN for f in "xXyYzZ"}                   # small steel parts come from the unmarked band of the shelf texture
def steel(p): return (.12 + (p[0] + p[1]) * .3, .5095 + p[2] * .05)
def prect(i, z0, z1): x0, y0, x1, y1 = shelf_panel(i); k = lambda z: y0 + (y1 - y0) * min(1, max(0, (z - .13) / 1.95)); return (x0, k(z0), x1, k(z1))
def srect(n): q = au.sign(n); return (q[0], q[1], q[0] + (q[2] - q[0]) * HW / .61, q[3])      # narrower shelves show less of the price strip
def tray(mb, z, depth, strip=None, tilt=0.0, bare=False, y0=.014, board=None):
    """One shelf board on the +Y side, top surface at z. tilt = degrees it hangs down on one end (a lost bracket)."""
    L = mb.lod
    with mb.at((0, 0, z), (0, tilt, 0)):
        nx, ny = (5, 2) if L == 0 else (1, 1); w = HW - .008
        mb.grid(nx, ny, lambda u, v: (w - 2 * w * u, depth - (depth - y0) * v, 0), "rt_shelf", rect=shelf_board(board if board is not None else int(z * 1000) % 6)); f = "Y"
        mb.quad((-w, depth, -.018), (w, depth, -.018), (w, y0, -.022), (-w, y0, -.022), "rt_shelf", rect=SHELF_CLEAN, lm=f)
        if L == 0: mb.box(-w, w, depth - .010, depth + .002, -.042, .006, "rt_shelf", bev=.0025, faces="YZzy", rects=CLEAN)
        elif L == 1: mb.box(-w, w, depth - .010, depth + .002, -.042, .006, "rt_shelf", faces="YZz", rects=CLEAN)
        else: mb.box(-w, w, depth - .010, depth + .002, -.042, .006, "rt_shelf" if not strip else "sign", faces="Y", rects={"Y": srect(strip)} if strip else CLEAN)
        if strip and L < 2: mb.quad((w - .004, depth + .0066, -.041), (-w + .004, depth + .0066, -.041), (-w + .004, depth + .0030, .001), (w - .004, depth + .0030, .001), "rt_tags", rect=TAG_RAIL); mb.quad((w - .004, depth + .002, -.0415), (-w + .004, depth + .002, -.0415), (-w + .004, depth + .0066, -.041), (w - .004, depth + .0066, -.041), "@white", lm=f)
        if L < 2 and not bare:
            for sx in (-1, 1):
                x = sx * (w - .003); P = [(x, y0, -.02), (x, y0, -.095), (x, y0 + .05, -.085), (x, depth * .82, -.022)]; mb.poly(P, (sx, 0, 0), "rt_shelf", uv=steel)
                if L == 0: mb.poly([(x - sx * .003, b, c) for _, b, c in P], (-sx, 0, 0), "rt_shelf", uv=steel)

def tagline(mb, z, depth, tags, limit=None):
    """Price tags on the rail of the board at z. tags = [(right edge, left edge, product)] of every kind of goods on it, seen from the front."""
    if mb.lod == 2: return
    r = random.Random(int(z * 1000) + len(tags)); w, h = TAG_M; lim = (limit or HW) - .014; last = -9
    for a, b, p in tags:
        x = (a + b) / 2 if b - a < w * 1.3 else b - w / 2 - .004; x = min(lim - w / 2, max(-lim + w / 2, x))
        if x - w / 2 < last + .003: continue
        last = x + w / 2; t = math.radians(r.gauss(0, .5)); q = lambda u, v: (x + u * math.cos(t) - v * math.sin(t), depth + .0066 - (z_(v) + .041) / .042 * .0036 + .0009, z + z_(v) + u * math.sin(t)); z_ = lambda v: -.0205 + v
        mb.quad(q(w / 2, -h / 2), q(-w / 2, -h / 2), q(-w / 2, h / 2), q(w / 2, h / 2), "rt_tags", rect=tag_uv(p))
def left_over(mb, z, depth, names, seed):
    """Tags of goods that are long gone."""
    r = random.Random(seed); x = -HW + .03; T = []
    while x < HW - .1: w = r.uniform(.12, .34); T.append((x, min(x + w, HW - .02), r.choice(names))); x += w + .01
    tagline(mb, z, depth, [t for t in T if r.random() < .8])

def frame(mb, levels, peg=False, strips=True, loot=False, skip=(), ends=True):
    """Uprights, back panel, base. levels = shelf heights (the first is the base deck). Returns {(side, level): (tilt of the board, has a price rail)}."""
    L = mb.lod; r = random.Random(mb.seed * 77 + 5); u0, u1, vm = strip_uv("upright_w"); um = (u0 + u1) / 2      # own random numbers: every detail level gets the same strips and tilts
    info = {}
    for sx in (-1, 1):
        a, b = sorted((sx * HW, sx * (HW - .016))); f = {"Y": (um, 0, u1, 2.1 * vm) if sx < 0 else (u0, 0, um, 2.1 * vm)}; f["y"] = (u0, 0, um, 2.1 * vm) if sx < 0 else (um, 0, u1, 2.1 * vm)
        mb.box(a, b, -.030, .030, 0, 2.10, "rt_shelf", faces="YyZ" + ("X" if sx > 0 else "x"), rects={**CLEAN, **f}, mats={"Y": "rt_trim", "y": "rt_trim"})
    for s in (1, -1):
        with mb.at(rot=(0, 0, 0 if s > 0 else 180)):
            zs = [levels[0]] + [z for z in levels[1:]] + [2.07]; w = HW - .014; pan = r.randrange(2)
            for i in range(len(zs) - 1):
                z0, z1 = zs[i], zs[i + 1]; n = (3, 2) if L == 0 else (1, 1); m = "rt_peg" if peg else "rt_shelf"; k = per_m(m)
                mb.grid(*n, lambda u, v: (w - 2 * w * u, .012, z0 + (z1 - z0) * v), m, rect=(0, z0 * k, 2 * w * k, z1 * k) if peg else prect(pan, z0, z1))
            mb.box(-HW, HW, 0, .405, 0, .098, "@kick", faces="YXx")                                # kick plate
            mb.box(-HW, HW, .012, .435, .098, levels[0] - .012, "rt_shelf", faces="Xx" if L == 0 else "", rects=CLEAN)  if L == 0 else None
    for s in (1, -1):
        for i, z in enumerate(levels):
            if (s, i) in skip: continue
            with mb.at(rot=(0, 0, 0 if s > 0 else 180)):
                st = r.choice(STRIP) if strips and not (loot and r.random() < .25) else None; tilt = r.choice((-1, 1)) * r.uniform(3, 7) if loot and 0 < i and r.random() < .16 else 0
                tray(mb, z, .443 if i == 0 else .405, st, tilt, bare=i == 0, board=r.randrange(6)); info[s, i] = (tilt, bool(st))
    mb.box(-HW, HW, -.017, .017, 2.07, 2.10, "rt_shelf", bev=.004, faces="YyZ" + ("Xx" if L == 0 else ""), rects=CLEAN)
    if L == 0:                                               # shim feet
        for sx in (-1, 1): mb.box(sx * .58 - .02, sx * .58 + .02, -.40, .40, 0, .012, "@black", faces="xXyY")
    return info

# ---------------------------------------------------------------- goods on a board
def put(mb, p, x, y, z, yaw=0, pose="stand", full=False, warp=None, fn=None, faces=None):
    """y = where the front of the item is (toward the aisle)."""
    w, h, d = fn.size if fn else au.cell(p)["size_m"]; d = d or w; g = fn or (lambda m, f: goods(m, p, f, warp, faces))
    if pose == "stand": m = trs((x, y - d / 2, z), (0, 0, yaw))
    elif pose == "back": m = trs((x, y - h / 2, z + d / 2 + .001), (90, 0, 180 + yaw)) @ trs((0, 0, -h / 2))
    elif pose == "face": m = trs((x, y - h / 2, z + d / 2 + .001), (-90, 0, yaw)) @ trs((0, 0, -h / 2))
    elif pose == "side": m = trs((x, y - d / 2, z + w / 2 + .001), (0, 90, yaw)) @ trs((0, 0, -h / 2))
    elif pose == "roll": m = trs((x, y - h / 2, z + w / 2 + .001), (0, 90, 90 + yaw)) @ trs((0, 0, -h / 2))
    else: m = trs((x, y - d / 2, z), (pose[0], pose[1], yaw))
    with mb.mat(m): g(mb, full or pose != "stand")

def row(mb, z, avail, items, depth=.405, stack=1, dens=1.0, mess=.12, limit=HW - .024, facing=(2, 4), fns=None, gap=.006, tight=True):
    """Stocks one board of the +Y side from the viewer's right to left. dens = share of facings still there. Returns [(right edge, left edge, product)] for the price tags."""
    r = mb.rng; rb = random.Random(r.getrandbits(32)); x = -limit; items = list(items); r.shuffle(items); q = 0; miss = 0; tags = []; plan = []; keep = .94 if dens > .85 else .55
    while x < limit - .03 and miss <= len(items):
        p = items[q % len(items)]; q += 1; miss += 1; fn = fns.get(p) if fns else None; w, h, d = (fn.size if fn else au.cell(p)["size_m"]); d = d or w
        kind = "fn" if fn else au.cell(p)["kind"]; th = h + {"can": .012, "jar": .048, "bottle": w * .8, "jug": w * .5, "spray": w * .4 + .06}.get(kind, .002)
        if kind in ("bottle", "jug", "spray"): th = h + w * .11 + {"bottle": w * .745, "jug": w * .485, "spray": w * .4 + .042}[kind]
        if th > avail or x + w > limit: continue
        per = int(min(stack if kind in ("can", "box", "jar") else 1, max(1, (avail - .012) // th))); n = r.randint(*facing); x0 = x
        for _ in range(n):
            if x + w > limit: break
            miss = 0; cx = x + w / 2; x += w + gap * r.uniform(.4, 1.6); s = r.random(); back = rb.random(); jx, jy, ja = rb.gauss(0, .004), rb.random() * .012, rb.gauss(0, 3); y = depth - .008 - r.random() * .008; yaw = r.gauss(0, 1.6 if tight else 4); plan.append(None)
            if s > dens:                                     # sold out here, maybe something is left at the back or fallen over
                t = r.random()
                if t < .20 and depth - .02 - 2 * d > .06: put(mb, p, cx, depth - r.uniform(1.0, 1.9) * d - .02, z, yaw * 3, fn=fn, full=kind in ("bag", "box") and mb.lod == 0)
                elif t < .33 and kind in ("box", "bag"): put(mb, p, cx, min(depth - .01, h + .03 + r.random() * .06), z, r.uniform(-28, 28), r.choice(("back", "back", "face")), fn=fn)
                elif t < .44 and kind in ("can", "bottle", "jug", "jar", "spray"): put(mb, p, min(cx, limit - th / 2), depth - .02 - r.random() * .06, z, r.uniform(-40, 40), "roll" if kind == "can" else "side", fn=fn)
                continue
            if s < mess * dens:                              # disturbed
                t = r.random()
                if t < .42: y -= r.uniform(.03, .13); yaw = r.gauss(0, 9)
                elif t < .55 and kind == "box" and h < .3 and h < w * 2.2 and th < avail - .02 and d * 1.0 < avail: put(mb, p, cx, min(depth - .004, h + .02), z, r.uniform(-12, 12), "back"); continue
                elif t < .72: yaw = r.uniform(-24, 24) if d < w * .9 else yaw; y -= abs(math.sin(math.radians(yaw))) * w * .4
                elif t < .80 and kind == "box" and d < .1: put(mb, p, cx, y - .02, z + math.sin(math.radians(9)) * d * .4, yaw, (r.uniform(6, 11), 0)); continue
            m = per if not (per > 1 and r.random() < .16) else per - 1; deep = 0
            while deep < 2 and y - (deep + 1) * (d + .004) - jy - d >= .014 and back <= keep ** (deep + 1): deep += 1
            plan[-1] = (p, fn, kind, w, h, d, th, cx, y, yaw, m, deep, jx, jy, ja, back)
        if x - x0 > .03: tags.append((x0, x - gap, p))
    for i, f in enumerate(plan):                             # a side is open next to a gap, a lower or shallower neighbor, or the end of the board
        op = lambda g: g is None or g[11] < f[11] or g[10] * g[6] < f[10] * f[6] - .03
        if f: stock(mb, z, avail, f, op(plan[i - 1] if i else None), op(plan[i + 1] if i + 1 < len(plan) else None), i in (0, len(plan) - 1))
    return tags
def stock(mb, z, avail, f, ol, orr, end):
    """One facing: the stack in front and up to two rows behind it. Of the rows behind only what one can see gets built: tops, and whole bodies where the side at -X (ol) or +X (orr) is open. end = last one on the board: at the end of a row of shelves one can even look behind it."""
    p, fn, kind, w, h, d, th, cx, y, yaw, m, deep, jx, jy, ja, back = f; r = random.Random(int(back * 1e9)); L = mb.lod; op = ol or orr
    mb.round = end and L == 0
    for k in range(m):
        mb.under = k < m - 1; put(mb, p, cx + (r.gauss(0, .0025) if k else 0), y - (abs(r.gauss(0, .003)) if k else 0), z + k * th, yaw + r.gauss(0, 1.2), fn=fn, full=kind == "bag" and L == 0 and (mb.near or op), faces="YXxZy" if kind == "box" and op and not deep and L == 0 else None)
    mb.under = False
    if L or (kind in ("box", "can") and avail - m * th < .05 and not op): mb.round = False; return
    if not mb.near and kind != "box": deep = min(deep, 1)
    for k in range(1, deep + 1):
        yy = y - k * (d + .004) - jy
        if kind == "box":
            for j in range(m):
                fc = ("x" if ol else "") + ("X" if orr else "") + ("y" if op and k == deep else "") + ("Z" if j == m - 1 else "")
                if fc: mb.box(cx - w / 2, cx + w / 2, yy - d, yy, z + j * th, z + j * th + h, "pkg", faces=fc, rects=pkg_rects(p))
        elif kind == "can":
            c = au.pkg(p, "label"); top = m * th - .003
            with mb.at((cx + jx, yy - w / 2, z), (0, 0, ja)), mb.set(near=mb.near and k == 1, wide=True):
                for j in range(m) if op else (): ring(mb, [(w / 2, j * th), (w / 2, (j + 1) * th - .003)], "pkg", False, c)
                if not op: ring(mb, [(w / 2, top - .035), (w / 2, top)], "pkg", False, (c[0], c[3] - (c[3] - c[1]) * .3, c[2], c[3]))
                lid(mb, w / 2, top, "@metal:tin")
        elif kind in ("bottle", "jug", "spray", "jar", "bag") or getattr(fn, "deep", False):
            l = (k - 1 if op or kind in ("bottle", "jar") else 1) if mb.near else 1 if op else 2
            with mb.set(lod=l, near=mb.near and op and k == 1, plain=True, wide=True, rng=random.Random(int(back * 1e6) + k)): put(mb, p, cx + jx * k, yy, z, yaw + ja, fn=fn, full=kind == "bag" and l < 2)
    mb.round = False

def flags(mb, levels, n, rng, names=("flag_pricedrop", "flag_pricedrop", "flag_save", "flag_doorbuster")):
    for _ in range(n):
        s = rng.choice((1, -1)); z = rng.choice(levels[1:]); x = rng.uniform(-.45, .45); w = rng.choice((.12, .15, .17)); a = rng.uniform(-14, 14); out = rng.uniform(6, 16)
        with mb.at(rot=(0, 0, 0 if s > 0 else 180)):
            with mb.at((x, .4165, z - .020), (out, 0, a * .4)): mb.quad((w / 2, 0, -w), (-w / 2, 0, -w), (-w / 2, 0, 0), (w / 2, 0, 0), "sign_mask", rect=au.sign(rng.choice(names)), lm="Y" if s > 0 else "y")

# ---------------------------------------------------------------- things that are not in the package atlas
def shaped(size):
    def deco(f): f.size = size; return f
    return deco
def drink(name, r, lh, body, cap, kind="bottle"):
    h = lh + r * 2.0
    @shaped((r * 2, lh, 0))
    def f(mb, full): vessel(mb, None, kind, r, lh, full, uv=wrap_uv(name), mat="rt_labels", body=body, cap=cap)
    f.size = (r * 2, h, r * 2); f.deep = True; return f
DR = {n: drink(n, *a) for n, a in dict(second_rate=(.054, .11, "cola", "red"), lime_mgmt=(.054, .11, "lsoda", "green"), you_late=(.054, .11, "osoda", "orange"), root_cause=(.054, .11, "syrup", "cream"), grape_nephew=(.05, .10, "grape", "purple"), punch_out=(.062, .12, "punch", "red"),
    tap_dance=(.044, .09, "water", "blue"), oils_well=(.050, .12, "oil", "green"), ketchup_later=(.038, .085, "red", "white"), ice_tea=(.05, .1, "amber", "yellow"), sparkle=(.044, .09, "clear", "pink"), soy_far=(.034, .075, "soy", "red")).items()}
def flatbox(name, w, h, d, base):
    """A plain carton with one printed front."""
    @shaped((w, h, d))
    def f(mb, full): mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "@paper:" + base, bev=.003 if mb.lod == 0 else 0, faces="xXyYzZ" if full else "YXxZ" if mb.lod < 2 else "Y", mats={"Y": "rt_print"}, rects={"Y": small_uv(name)})
    return f
@shaped((.36, .115, .28))
def towels(mb, full, col=None):
    """Folded towel: soft slab with a rounded front fold."""
    c = col or mb.rng.choice(("cloth_white", "cloth_teal", "cloth_must", "cloth_plum", "cloth_gray", "cloth_blue")); r = mb.rng
    for k in range(2):
        z = k * .056; j = r.uniform(-.008, .008); pr = [(-.14, z), (.118, z), (.134, z + .010), (.140, z + .027), (.134, z + .044), (.118, z + .054), (-.14, z + .054)] if mb.lod == 0 else [(-.14, z), (.13, z), (.14, z + .027), (.13, z + .054), (-.14, z + .054)]
        with mb.at((j, r.uniform(-.006, .004), 0), (0, 0, r.uniform(-1.5, 1.5))):
            mb.profile(pr, -.178, .178, "@paper:" + c, smooth=75)
            if mb.lod < 2: mb.poly([(-.178, a, b) for a, b in pr], (-1, 0, 0), "@paper:" + c); mb.poly([(.178, a, b) for a, b in pr], (1, 0, 0), "@paper:" + c)
def totes(col, lid):
    @shaped((.40, .24, .33))
    def f(mb, full):
        P = lambda a, b, z: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]; lo, hi = P(.165, .135, 0), P(.188, .155, .205)
        for i in ((2, 3), (1, 2), (3, 0)) + (((0, 1),) if full else ()): mb.quad(lo[i[0]], lo[i[1]], hi[i[1]], hi[i[0]], "@" + col)
        mb.box(-.2, .2, -.165, .165, .205, .24, "@" + lid, bev=.008, faces="xXyYZz")
        if mb.lod < 2: mb.quad((.075, .1505, .075), (-.075, .1505, .075), (-.075, .1565, .165), (.075, .1565, .165), "rt_labels", rect=small_uv("tote_label"))
    return f
def pot(r, h, col="terracotta"):
    @shaped((r * 2.1, h, r * 2.1))
    def f(mb, full): n = 18 if mb.close else 10; mb.rev([(r * .68, 0), (r * .92, h * .74), (r * 1.03, h * .74), (r * 1.05, h), (r * .95, h), (r * .9, h * .72), (0, h * .7)] if mb.lod == 0 else [(r * .68, 0), (r, h), (0, h * .98)], "@paper:" + col, n, lo=5, smooth=30)
    return f
@shaped((.34, .33, .12))
def hose(mb, full):
    """Coiled garden hose with its card."""
    n = 3 if mb.lod == 0 else 1; q = 24 if mb.close else 12 if mb.lod == 0 else 8
    for k in range(n): R = .148 - (k % 2) * .012; mb.tube([(R * math.cos(t * math.tau / q), (k - (n - 1) / 2) * .021, .163 + R * math.sin(t * math.tau / q)) for t in range(q)], .0118 if n > 1 else .02, "@green", 7 if full or mb.close else 4, closed=True)
    mb.quad((.075, .043, .09), (-.075, .043, .09), (-.075, .043, .21), (.075, .043, .21), "rt_print", rect=small_uv("hose_card"))
@shaped((.19, .30, .17))
def can_water(mb, full):
    mb.rev([(.075, 0), (.08, .15), (.066, .165)], "@metal:zinc", 18 if mb.close else 10, caps=(False, True), lo=5); mb.tube([(.0, .07, .05), (.0, .15, .20), (.0, .17, .22)], .011, "@metal:zinc", 8 if mb.close else 5)
    if mb.lod == 0: mb.tube(bend([(0, -.07, .13), (0, -.10, .22), (0, -.02, .27), (0, .05, .17)], .05, 3), .006, "@metal:zinc", 5); mb.cyl((0, .168, .218), (0, .186, .238), .012, "@metal:zinc", 7, r1=.028)
@shaped((.34, .25, .12))
def washer(mb, full):
    f = "xXyYzZ" if full else "YXxZ"; mb.box(-.09, .09, -.058, .058, 0, .20, "@wash", bev=.014, faces=f); mb.box(-.055, .055, -.035, .035, .20, .235, "@wash", bev=.01, faces="xXyYZ"); mb.cyl((.03, 0, .235), (.03, 0, .262), .019, "@white", 8, caps=(False, True)); mb.quad((.08, .0592, .03), (-.08, .0592, .03), (-.08, .0592, .15), (.08, .0592, .15), "rt_labels", rect=small_uv("washer"))
washer.size = (.19, .265, .12)
@shaped((.42, .30, .15))
def toolcase(mb, full):
    mb.box(-.21, .21, -.07, .07, 0, .27, "@charcoal", bev=.016, faces="xXyYzZ" if full else "YXxZ"); mb.quad((.12, .0712, .07), (-.12, .0712, .07), (-.12, .0712, .20), (.12, .0712, .20), "rt_labels", rect=small_uv("tool_case"))
    if mb.lod < 2: mb.tube(bend([(-.07, .0, .265), (-.07, 0, .30), (.07, 0, .30), (.07, 0, .265)], .02, 2), .009, "@red", 5); [mb.box(x - .022, x + .022, .068, .078, .235, .272, "@red", bev=.003, faces="YXxZz") for x in (-.14, .14)]
def ball(r, a, b):
    @shaped((r * 2, r * 2, r * 2))
    def f(mb, full):
        n = 20 if mb.close else 10 if mb.lod == 0 else 6; m = 12 if mb.close else 6 if mb.lod == 0 else 4; mb.rev([(r * math.sin(math.pi * i / m), r - r * math.cos(math.pi * i / m)) for i in range(m + 1)], "@" + a, n, smooth=80, lo=5, mats=[("@" + a) if (i * 6 // m if m > 6 else i) % 2 else ("@" + b) for i in range(m)])
    return f
def peg_card(name, w, h, d=.03, two=False, mat="rt_print"):
    @shaped((w, h, d))
    def f(mb, full): mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, mat, bev=.004 if mb.lod == 0 and d > .02 else 0, faces="Yy" if full else "Y", rects={"Y": small_uv(name), "y": small_uv(name)}); (mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "@paper:m_dgray", faces="XxZz") if mb.lod == 0 and d > .02 else None)
    f.tag = dict(battery_card="batt", bulbs_card="bulbs", cables_card="cables", leash_card="leash").get(name); return f
def books(mb, z, avail, dens, mess, limit=HW - .03, depth=.405):
    """Books standing spine out, each with one whole printed spine, some leaning, some lying in piles, some magazines facing the customer. Every detail level draws the same random numbers."""
    tags = []; r = mb.rng; s = au.sign("book_spines"); mag = au.sign("magazines"); x = -limit; L = mb.lod; size = lambda i, k: SPINES[i][1] * SPINE_M * k; tall = lambda i, k: SPINES[i][2] * SPINE_M * (.5 + k / 2)
    def book(i, k, d, h, full=False):
        """The covers take the plain color above the title. k = size factor."""
        x0, b, hh = SPINES[i]; w = size(i, k); pu = lambda px: s[0] + (s[2] - s[0]) * px / 1024; pv = lambda px: s[1] + (s[3] - s[1]) * px / 208; c = (pu(x0 + b * .3), pv(hh - 10), pu(x0 + b * .7), pv(hh - 3))
        mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "sign", faces=("YXx" if L == 0 else "Y") + ("y" if full else ""), rects={"Y": (pu(x0 + .8), pv(.6), pu(x0 + b - .8), pv(hh - .8)), "X": c, "x": c, "y": c}, bev=0); mb.box(-w / 2 + .002, w / 2 - .002, -d / 2, d / 2 - .003, h - .003, h - .003, "@paper:m_white", faces="Z")
    while x < limit - .02:
        if r.random() < .22 and x < limit - .20:             # cover out
            i = r.randrange(4); w = .165; hh = min(.23, avail - .03); u = mag[0] + (mag[2] - mag[0]) * i / 4; n = r.randint(1, 2); tags.append((x, x + .17, "magazine"))
            for _ in range(n):
                if x + w > limit: break
                if r.random() < dens: mb.box(x, x + w, depth - .055, depth - .03, z, z + hh, "sign", faces="YXxZ" if L < 2 else "Y", rects={"Y": (u, mag[1], u + (mag[2] - mag[0]) / 4, mag[3]), "X": (u, mag[1], u + .001, mag[3]), "x": (u, mag[1], u + .001, mag[3]), "Z": (u, mag[1], u + .01, mag[1] + .002)})
                x += w + .008
            continue
        n = r.randint(5, 13); lean = 0; tags.append((x, x + .2, "hardcover" if n % 3 == 0 else "paperback")); run = []
        for _ in range(n):
            i = r.randrange(len(SPINES)); k = r.uniform(.7, 1.0); w = size(i, k); h = min(avail - .02, tall(i, k)); d = r.uniform(.14, .19); gone = r.random() > dens; skip = r.random() < .5; back = abs(r.gauss(0, .006)); a = r.uniform(9, 17) if lean and r.random() < .8 else r.gauss(0, .4); yaw = r.gauss(0, .8)
            if x + w > limit: x = limit; break
            if gone: x += w if skip else 0; lean = 1; continue
            lean = 0; y = depth - .012 - back - d / 2; sh = abs(math.sin(math.radians(a))) * h
            if L < 2:
                with mb.at((x + w / 2 + sh * .5, y, z), (0, -a if a > 1 else a, yaw)): book(i, k, d, h)
            else: run.append((x, x + w))
            x += w + .0008 + sh * (.62 if a > 1 else 0)
        for a, b in joined(run): u0 = (a * 7.3) % (1 - (b - a) / 1.2); mb.box(a, b, depth - .16, depth - .016, z, z + min(avail - .03, .215), "sign", faces="YZ", rects={"Y": (s[0] + (s[2] - s[0]) * u0, s[1], s[0] + (s[2] - s[0]) * (u0 + (b - a) / 1.2), s[3])}, mats={"Z": "@paper:m_white"})      # far away one strip per run
        if r.random() < .3 and x < limit - .24:              # a lying pile
            zz = z
            for _ in range(r.randint(2, 5)):
                i = r.randrange(len(SPINES)); k = r.uniform(.75, 1.0); w = size(i, k); turn = -90 if r.random() < .8 else 90; yaw = r.uniform(-7, 7)
                if zz + w > z + avail: break
                with mb.at((x + .12, depth - .02 - .085, zz + w / 2), (0, turn, yaw)), mb.at((0, 0, -.11)): book(i, k, .17, tall(i, k), L < 2)
                zz += w
            x += .25
    return tags
def joined(run, gap=.03):
    """Merges neighbors into spans."""
    out = []
    for a, b in run:
        if out and a - out[-1][1] < gap: out[-1][1] = b
        else: out.append([a, b])
    return out

def pegs(mb, z0, z1, cards, dens=1.0, dx=None, limit=HW - .05, rowh=None):
    """Hanging packs on hooks between two heights."""
    r = mb.rng; hmax = max(c.size[1] for c in cards); wmax = max(c.size[0] for c in cards); rows = max(1, int((z1 - z0) / (hmax + .05))); dx = dx or wmax + .025; n = int(2 * limit / dx)
    for j in range(rows):
        for i in range(n):
            x = -limit + dx * (i + .5) + (2 * limit - n * dx) / 2; z = z0 + (z1 - z0) * (j + 1) / rows - hmax - .03; c = cards[(i // 2 + j) % len(cards)]; w, h, d = c.size; k = r.randint(1, 4) if r.random() < dens else 0; yo = .20 - r.random() * .05
            if mb.lod == 0: mb.tube([(x, .012, z + h - .012), (x, yo + .03, z + h - .012), (x, yo + .042, z + h + .004)], .0024, "@metal:steel", 4, lo=3)
            if getattr(c, "tag", None) and mb.lod == 0: a = z + h + .004; mb.quad((x + .023, yo + .049, a - .012), (x - .023, yo + .049, a - .012), (x - .023, yo + .043, a + .011), (x + .023, yo + .043, a + .011), "rt_tags", rect=tag_uv(c.tag))
            for q in range(min(k, 2 if mb.lod == 0 else 1)):
                with mb.at((x + r.gauss(0, .003), yo - q * max(d, .02) - .01, z), (r.gauss(0, 2), 0, r.gauss(0, 3))): c(mb, False)

# ---------------------------------------------------------------- the sections
def section(name, levels, rows, dens=1.0, mess=.12, peg=False, seed=1, nflags=1, extra=None, loot=False, skip=(), fns=None):
    """rows = {level index or (side, level): dict(items=..., stack=..., ...)}; the same plan is shuffled differently on both sides."""
    def go():
        lods = []; used = {p for d in rows.values() for p in d.get("items", ())}; near = any(p in ROUND_FNS or p not in (fns or {}) and au.cell(p)["kind"] not in ("box", "blister") for p in used)
        for L, close in ([(0, True)] if near else []) + [(0, False), (1, False), (2, False)]:
            mb = MB(L, seed, close); mb.plain = near and not close; info = frame(mb, levels, peg, loot=loot, skip=skip); rr = random.Random(seed + 99)
            for s in (1, -1):
                with mb.at(rot=(0, 0, 0 if s > 0 else 180)), mb.set(lm="Y" if s > 0 else "y"):
                    for i, z in enumerate(levels):
                        mb.rng = random.Random(seed * 1000 + i * 10 + s)      # same goods in every LOD
                        if (s, i) in skip: continue
                        av = (levels[i + 1] - .045 if i + 1 < len(levels) else 2.16) - z; d = rows.get((s, i), rows.get(i)); d = dict(d) if d else None
                        if not d: continue
                        if (s, i + 1) in skip: av += .3
                        tilt, rail = info[s, i]; dep = .443 if i == 0 else .405
                        if "books" in d:
                            T = books(mb, z, av, dens, mess); rail and tagline(mb, z, dep, T); continue
                        if "pegs" in d: pegs(mb, z + .02, (levels[i + 1] - .06) if i + 1 < len(levels) else 2.05, d["pegs"], dens); continue
                        with mb.at((0, 0, z), (0, tilt, 0)), mb.at((0, 0, -z)):          # goods lean with a board that lost a bracket
                            T = row(mb, z, av - abs(math.sin(math.radians(tilt))) * .5, dens=d.pop("dens", dens), mess=d.pop("mess", mess), depth=dep, fns=fns, **d); rail and tagline(mb, z, dep, T)
            mb.rng = random.Random(seed + 5)
            if extra: extra(mb)
            if L < 2: flags(mb, levels, nflags, rr)
            lods.append(mb)
        if near and lods[0].tris() < 1.15 * lods[1].tris(): near = False; del lods[1]      # nothing gained up close
        publish(name, lods, DIST if near else DIST[1:], ao_len=.30, grime=.30, floor=.30, margin=.014)
    return go
ROUND_FNS = set(DR) | {"ball_a", "ball_b", "ball_c", "hose", "pot_a", "pot_b", "pot_c", "can_water", "petcan"}
def I(items, **k): return dict(items=items.split(), **k)
C5 = [.155, .520, .880, 1.240, 1.600]; T = {}
def both(name, levels, rows, seed, loot=True, **k):
    T["shelf_" + name] = section("shelf_" + name, levels, rows, seed=seed, **k)
    if loot: k = {**k, "nflags": 1, "mess": .5, "dens": .30}; T[f"shelf_{name}_loot"] = section(f"shelf_{name}_loot", levels, rows, seed=seed + 50, loot=True, skip=((1, 3),) if name in ("cereal", "cans", "snacks") else ((-1, 2),), **k)
both("cereal", C5, {0: I("honey_hoopla crunch_oclock cocoa_comets frosted_regrets"), 1: I("cocoa_comets frosted_regrets bran_new_day"), 2: I("honey_hoopla crunch_oclock bran_new_day cocoa_comets"), 3: I("pancake_panic toaster_slabs grandmas_alibi"), 4: I("crunch_oclock frosted_regrets honey_hoopla")}, 11)
both("cans", [.155, .500, .845, 1.190, 1.535], {0: I("has_beens chili_forecast corn_fusion", stack=2, facing=(3, 5)), 1: I("soup_yesterday peach_therapy has_beens", stack=2, facing=(3, 5)), 2: I("smear_campaign mild_panic pickle_dept", facing=(3, 5)), 3: I("corn_fusion chili_forecast soup_yesterday", stack=2, facing=(3, 5)), 4: I("has_beens peach_therapy corn_fusion", stack=2, facing=(3, 5))}, 12)
both("bottles", [.155, .545, .930, 1.300, 1.660], {0: I("second_rate you_late lime_mgmt root_cause", facing=(3, 5)), 1: I("punch_out ice_tea grape_nephew", facing=(3, 4)), 2: I("tap_dance sparkle", facing=(4, 6)), 3: I("oils_well soy_far ketchup_later", facing=(3, 5)), 4: I("second_rate root_cause lime_mgmt", facing=(3, 5))}, 13, fns=DR)
both("snacks", C5, {0: I("loud_chips popped_off knot_sorry", facing=(2, 3)), 1: I("cheese_adjacent crumb_punishment break_room"), 2: I("loud_chips knot_sorry trail_mixup", facing=(2, 3)), 3: I("gummy_lawyers break_room cheese_adjacent"), 4: I("popped_off loud_chips", facing=(2, 3))}, 14)
both("cleaning", [.155, .520, .880, 1.240, 1.600], {0: I("load_bearing ghost_white", facing=(2, 4)), 1: I("lint_condition load_bearing", facing=(3, 4)), 2: I("grime_scene streaks_over", facing=(3, 5)), 3: I("floor_show drain_thought sudden_suds", facing=(3, 5)), 4: I("ghost_white lint_condition floor_show", facing=(3, 4))}, 15)
both("toys_a", [.155, .600, 1.010, 1.420, 1.700], {0: I("race_register block_party", facing=(1, 2)), 1: I("sky_puzzle bone_zone block_party", facing=(1, 2)), 2: I("rc_commuter bone_zone", facing=(1, 2)), 3: I("slime_century", facing=(2, 4)), 4: I("dart_blaster sky_puzzle block_party", facing=(1, 2))}, 16, peg=True)
BL = {"ball_a": ball(.11, "red", "yellow"), "ball_b": ball(.10, "blue", "white"), "ball_c": ball(.12, "lime", "purple")}
def capt(mb, full): goods(mb, "captain_overtime", full)
capt.size = (.20, .30, .06); capt.tag = "captain_overtime"
T["shelf_toys_b"] = section("shelf_toys_b", [.155, .56, .96], {0: I("rc_commuter dart_blaster", facing=(1, 2)), 1: I("ball_a ball_b ball_c", facing=(1, 2)), 2: dict(pegs=[capt])}, seed=17, peg=True, fns=BL)
HOME = {"towels": towels, "tote_a": totes("lgray", "evergreen"), "tote_b": totes("navy", "tag")}
both("home", [.155, .600, 1.010, 1.340, 1.640], {0: I("tote_a tote_b", facing=(1, 2)), 1: I("blendetta thread_count", facing=(1, 2)), 2: I("towels", facing=(1, 2), gap=.02), 3: I("brightish plaque_friday", stack=2, facing=(2, 4)), 4: I("blendetta thread_count towels", facing=(1, 2))}, 18, fns=HOME)
T["shelf_books"] = section("shelf_books", [.155, .475, .795, 1.115, 1.435, 1.755], {i: dict(books=1) for i in range(6)}, seed=19, dens=.93, nflags=1)
GARD = {"pot_a": pot(.13, .22), "pot_b": pot(.09, .16), "pot_c": pot(.11, .20, "m_teal"), "hose": hose, "can_water": can_water, "gloves": peg_card("glove_card", .13, .15, .02)}
T["shelf_garden"] = section("shelf_garden", [.155, .610, 1.020, 1.420, 1.720], {0: I("weed_whisperer hose", facing=(1, 2)), 1: I("pot_a pot_b pot_c", facing=(1, 3)), 2: I("weed_whisperer grow_up can_water", facing=(1, 3)), 3: I("grow_up pot_b", facing=(2, 4)), 4: I("hose can_water pot_c", facing=(1, 2))}, seed=20, fns=GARD, mess=.16, peg=True)
AUTO = {"washer": washer, "toolcase": toolcase, "filters": flatbox("filter_box", .12, .12, .12, "m_orange")}
T["shelf_auto"] = section("shelf_auto", [.155, .540, .920, 1.260, 1.640], {0: I("washer", facing=(3, 5)), 1: I("slick_decision", facing=(3, 6)), 2: I("filters wax_poetic", stack=2, facing=(2, 4)), 3: I("toolcase", facing=(1, 2)), 4: I("slick_decision wax_poetic", facing=(3, 5))}, seed=21, peg=True, fns=AUTO)
T["shelf_pharmacy"] = section("shelf_pharmacy", [.155, .460, .760, 1.050, 1.340, 1.630, 1.880], {0: I("plaque_friday boo_boo", stack=2, facing=(3, 5)), 1: I("nope sinus_times", stack=2, facing=(3, 6)), 2: I("snooze_button boo_boo", stack=2, facing=(3, 5)), 3: I("sinus_times plaque_friday", stack=1, facing=(3, 5)), 4: I("nope snooze_button", stack=2, facing=(3, 6)), 5: I("boo_boo sinus_times", stack=1, facing=(3, 5)), 6: I("plaque_friday nope", stack=1, facing=(3, 5))}, seed=22)
ELEC = {"batt": peg_card("battery_card", .13, .165, .025), "bulbs": peg_card("bulbs_card", .13, .165, .03), "cables": peg_card("cables_card", .13, .165, .025)}
both("electro", [.155, .560, .930, 1.260, 1.560], {0: I("lapcat wanderfi", facing=(1, 2)), 1: I("wanderfi pardon", facing=(1, 3)), 2: I("snap_judgment thumb_war", facing=(2, 3)), 3: I("earmarks cord_salad", facing=(2, 4)), 4: dict(pegs=[ELEC["batt"], ELEC["cables"], ELEC["bulbs"]])}, 23, peg=True)
PETS = {"leash": peg_card("leash_card", .13, .165, .02)}
@shaped((.086, .10, .086))
def petcan(mb, full):
    r = .043; h = .10; u = small_uv("petcan"); du = u[2] - u[0]
    if mb.lod == 2 and not full: mb.box(-r, r, 0, r * .8, 0, h, "rt_labels", faces="Y", rects={"Y": (u[0] + du * .2, u[1], u[0] + du * .8, u[3])}); return
    n = 8 if mb.plain and mb.lod == 0 else 16 if mb.close else 12; ring(mb, [(r, .003 if full else 0), (r, h - .003)], "rt_labels", full, u, n if full else 5)
    if full: can_end(mb, r, .003, n, up=False); can_end(mb, r, h - .003, n)
    else: lid(mb, r, h - .003, "@metal:tin", False, .004)
petcan.deep = True
PETS["petcan"] = petcan
T["shelf_pet"] = section("shelf_pet", [.155, .845, 1.185, 1.510], {0: I("good_boy good_boy litter_ally", facing=(1, 2), gap=.02), 1: I("purrsuasion", facing=(3, 5)), 2: I("petcan", facing=(5, 9)), 3: dict(pegs=[PETS["leash"]])}, seed=24, fns=PETS, peg=True)
def endcap(name="shelf_end", poster=None):
    """Promotion display at the end of an aisle: one sided, header sign on top. poster = on its back, for displays that stand free (one sees the back through the open shelf ends)."""
    global HW; HW = .475; lods = []; Lv = [.155, .60, 1.00, 1.40]
    for L, close in ((0, True), (0, False), (1, False), (2, False)):
        mb = MB(L, 41, close); mb.plain = not close; r = mb.rng; u0, u1, vm = strip_uv("upright_w")
        with mb.at((0, -.225, 0)), mb.set(lm="Y"):
            for sx in (-1, 1): a, b = sorted((sx * HW, sx * (HW - .018))); mb.box(a, b, 0, .04, 0, 2.10, "rt_shelf", faces="YZxX", mats={"Y": "rt_trim"}, rects={**CLEAN, "Y": (u0, 0, u1, 2.1 * vm)}, lm="Y")
            mb.grid(3 if L == 0 else 1, 4 if L == 0 else 1, lambda u, v: (HW - .016 - (2 * HW - .032) * u, .012, .15 + 1.93 * v), "rt_shelf", rect=prect(0, .15, 2.08)); mb.quad((-HW, 0, 0), (HW, 0, 0), (HW, 0, 2.1), (-HW, 0, 2.1), "rt_shelf", rect=prect(1, .13, 2.08), lm="y"); back_poster(mb, poster, 0, 1.34, tilt=-.8, lm="y") if poster and L < 2 else None; mb.box(-HW, HW, 0, .415, 0, .098, "@kick", faces="YXx", lm="Y")
            if L == 0: mb.box(-HW, HW, .012, .435, .098, .143, "rt_shelf", faces="Xx", rects=CLEAN)
            for i, z in enumerate(Lv): tray(mb, z, .44 if i == 0 else .40, "shelf_strip_b" if i % 2 else "shelf_strip_a", bare=i == 0)
            plan = [I("second_rate you_late", facing=(3, 5), mess=.2), I("loud_chips popped_off", facing=(2, 4), mess=.2, dens=.8), I("cheese_adjacent crunch_oclock", facing=(2, 3), mess=.3, dens=.85), I("loud_chips knot_sorry", facing=(2, 4), mess=.1)]
            for i, (z, d) in enumerate(zip(Lv, plan)): mb.rng = random.Random(410 + i); dep = .44 if i == 0 else .40; tagline(mb, z, dep, row(mb, z, (Lv + [1.85])[i + 1] - z - .045, depth=dep, limit=HW - .02, fns=DR, **d))
            mb.box(-HW, HW, .012, .030, 1.862, 2.10, "@white", bev=.003, faces="YXxZz", rects={"Y": au.sign("endcap_doorbuster")}, mats={"Y": "sign"}, lm="Y")
            if L == 0:
                for sx in (-1, 1): mb.box(sx * (HW - .02) - .006, sx * (HW - .02) + .006, .030, .034, 1.90, 1.93, "@metal:steel")
        lods.append(mb)
    HW = .61; publish(name, lods, DIST, ao_len=.3, margin=.014)
T["shelf_end"] = endcap; T["shelf_end_free"] = lambda: endcap("shelf_end_free", "poster_hiring")

def sold_out(mb, info, names, seed):
    for (s, i), (tilt, rail) in info.items():
        if rail:
            with mb.at(rot=(0, 0, 0 if s > 0 else 180)), mb.at((0, 0, C5[i]), (0, tilt, 0)), mb.at((0, 0, -C5[i])): left_over(mb, C5[i], .443 if i == 0 else .405, names, seed * 100 + i * 10 + s)
def fallen():
    """A section that was pushed over: lies on its front, goods fell into the open bins and onto the floor."""
    lie = Matrix.Translation((1.05, 0, .455)) @ Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))          # section up -> -X, section right -> Y, section front -> down
    shell = MB(1, 60)
    with shell.mat(lie): frame(shell, C5, loot=False)
    r = random.Random(61); names = "honey_hoopla crunch_oclock cocoa_comets has_beens chili_forecast soup_yesterday pancake_panic loud_chips cheese_adjacent frosted_regrets corn_fusion toaster_slabs".split(); goods_ = []
    for i, z in enumerate(C5): goods_ += [(p, loose(p, r, (1.05 - z - .27, -.40), (1.05 - z - .09, .40), .98 + k * .055)) for k, p in enumerate(r.choices(names, k=r.randint(9, 13)))]
    goods_ += [(p, loose(p, r, (-1.0, .52 * s), (1.0, .56 * s), .25 + .02 * k)) for k in range(8) for s in (-1, 1) for p in [r.choice(names)]]
    pos = settle([g for _, g in goods_], [shell], 130); lods = []
    for L in range(3):
        mb = MB(L, 60)
        with mb.mat(lie), mb.set(dirt=.12): sold_out(mb, frame(mb, C5, loot=True), names, 62)
        with mb.set(lm="Z", dirt=.08):
            for (p, _), m in zip(goods_, pos):
                if m.translation.z < -.2 or abs(m.translation.x) > 1.15 or abs(m.translation.y) > .74: continue
                with mb.mat(m), mb.set(lod=min(L, 1)): mb.rng = random.Random(p); goods(mb, p, L < 2, faces="xXyYzZ" if L < 2 else "YyZ")
        lods.append(mb)
    publish("shelf_fallen", lods, (11, 27, 1e9), ao_len=.3, grime=.45, floor=.4, margin=.014)
T["shelf_fallen"] = fallen

def empty():
    lods = []
    for L in range(3): mb = MB(L, 31); sold_out(mb, frame(mb, C5, False, loot=True), "honey_hoopla crunch_oclock cocoa_comets has_beens chili_forecast loud_chips second_rate tap_dance break_room plaque_friday last_chance".split(), 33); lods.append(mb)
    publish("shelf_empty", lods, (11, 27, 1e9), ao_len=.3, grime=.45, floor=.4, margin=.014)
T["shelf_empty"] = empty

if __name__ == "__main__": run(T)
