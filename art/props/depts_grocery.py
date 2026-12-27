"""Grocery: fridge_door (dairy; _b drinks, _c frozen), freezer_chest, produce_stand, bread_rack.
blender -b --factory-startup -P art/props/depts_grocery.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_kit import *

SHELF = {                                                    # what stands on each shelf, bottom to top: (kind, name)
 "dairy": [[("jug", "milk")], [("box", "juice"), ("box", "cream"), ("box", "juice")], [("tub", "yogurt"), ("tub", "sour")], [("lie", "eggs"), ("lie", "butter")], [("box", "cheese"), ("tub", "yogurt"), ("box", "cream")]],
 "drinks": [[("bottle", "cola")], [("bottle", "tea"), ("bottle", "cola")], [("bottle", "water")], [("bottle", "sport"), ("bottle", "water")], [("bottle", "tea"), ("bottle", "sport")]],
 "frozen": [[("box", "pizza")], [("box", "peas"), ("tub", "icecream")], [("lie", "dinner"), ("lie", "dinner")], [("tub", "icecream"), ("box", "peas")], [("lie", "dinner"), ("box", "pizza")]]}
def stock(mb, rows, x0, x1, z, zmax, yf, yb, r, gaps=.05, lit=True):
    """Fills one shelf from left to right, two deep. The back row is only a front picture in shade."""
    x = x1 - .012; run = 0; it = None
    while True:
        if run <= 0: it = rows[r.randrange(len(rows))]; run = r.randint(3, 6)
        kind, n = it; m = atlas()[f"cold_{n}" if kind in ("tub", "bottle", "jug") else f"cold_{n}_front"]["m"]; w = m[0] * (1.06 if kind == "tub" else .13 / m[0] if kind == "jug" else 1.0); h = m[1]; d = w if kind in ("tub", "bottle", "jug") else m[2]
        if x - w < x0 + .008: break
        cx = x - w / 2; run -= 1; x -= w + r.uniform(.004, .012); front_y = yf - d / 2 - r.uniform(.004, .03); a = r.uniform(-7, 7)
        up = int((zmax - z - .02) // (h + .012)) if kind in ("tub", "lie") else 1; up = max(1, min(up, 3))
        if r.random() < gaps: front_y -= .22; up = max(1, up - 1)
        if r.random() < gaps * .5: continue
        if z + h > zmax: continue                            # too tall for this shelf
        for k in range(up if r.random() > .12 else max(1, up - 1)):
            zz = z + k * (h + (.012 if kind == "tub" else .001))
            if zz + h > zmax: break
            if kind in ("tub", "bottle", "jug"): wrap_goods(mb, n, kind, cx, front_y, zz, a, lit)
            else: box_goods(mb, n, cx, front_y, zz, a * .5, lit)
        back = r.uniform(0, .03)                             # drawn for every LOD: the same goods must stand there from near and far
        if mb.lod == 0 and front_y - d > yb + .1:            # second row
            mt, rc, _ = pic(f"cold_{n}" if kind in ("tub", "bottle", "jug") else f"cold_{n}_front", lit); rc = sub(rc, .02, .0, .5, 1) if kind in ("tub", "bottle", "jug") else rc; y = front_y - d / 2 - .02 - back
            with mb.set(occ=.45): mb.quad((cx + w * .47, y, z), (cx - w * .47, y, z), (cx - w * .47, y, min(zmax, z + h * up)), (cx + w * .47, y, min(zmax, z + h * up)), mt, rect=rc)

def make_fridge(name, kind, sign, seed):
    X, Y, H = .80, .425, 2.10
    def f(mb):
        L = mb.lod; r = random.Random(seed); mb.gseg = 7; [mb.box(s * X, s * (X - .035), -Y, Y - .055, 0, H, "@enamel", faces="xXY", mats={"X" if s < 0 else "x": "@soft:enamel"}) for s in (-1, 1)]; mb.box(-X, X, -Y, Y - .055, H - .01, H, "@enamel", faces="Z"); mb.box(-X, X, -Y, -Y + .01, 0, H, "metal_galv", faces="y")
        # base with intake grille, lit header
        m, rc, _ = pic("tr_kick"); mb.box(-X - .002, X + .002, Y - .10, Y - .045, 0, .20, "@kick", bev=.004, faces="YzZxX"); mb.quad((X - .03, Y - .0445, .02), (-X + .03, Y - .0445, .02), (-X + .03, Y - .0445, .18), (X - .03, Y - .0445, .18), m, rect=rc) if L < 2 else None
        mb.box(-X - .002, X + .002, Y - .12, Y - .02, 1.84, H + .002, "metal_dark", bev=.006, faces="xXYzZ"); front(mb, sign, 0, 1.850, Y - .0193, w=2 * X - .035, h=.235, lit=True); mb.box(-X + .04, X - .04, Y - .13, Y - .09, 1.826, 1.838, "dp_strip", faces="zy") if L < 2 else None
        # inside: bright liner, shelves with price rails, goods
        x0, x1, yb, yf = -X + .035, X - .035, -Y + .07, Y - .14
        mb.quad((x1, yb, .20), (x0, yb, .20), (x0, yb, 1.84), (x1, yb, 1.84), "@soft:enamel"); mb.box(x0, x1, yb, yf + .06, .20, .215, "@enamel", faces="Z"); mb.box(x0, x1, yb, yf + .08, 1.80, 1.84, "@enamel", faces="z")
        n = 5; z0 = .215; pitch = [.335, .325, .275, .27, .30] if kind != "frozen" else [.34, .29, .28, .29, .39]; z = z0
        for i in range(n):
            if i:
                mb.box(x0 + .004, x1 - .004, yb + .02, yf, z - .012, z - .004, "@hanger", faces="YzZ"); s, r2, _ = pic(f"shelf_strip_{'abcd'[(i + seed) % 4]}"); mb.box(x0 + .004, x1 - .004, yf, yf + .010, z - .024, z + .012, "@white", faces="zZY" if L == 0 else "Y", rects={"Y": r2}, mats={"Y": s})
            stock(mb, SHELF[kind][i], x0 + .02, x1 - .02, z, z + pitch[i] - .03, yf - .004, yb, r); z += pitch[i]
        for x in (x0 + .012, 0, x1 - .012):                   # light tubes behind the door posts
            mb.box(x - .009, x + .009, yf + .045, yf + .06, .24, 1.79, "dp_strip", faces="xXy" if L < 2 else "y")
        # two doors
        for s in (-1, 1):
            xa, xb = sorted((s * .004, s * (X - .003))); y0, y1 = Y - .055, Y - .020; za, zb = .205, 1.835; t = .042
            for q in ((xa, xb, za, za + t), (xa, xb, zb - t, zb), (xa, xa + t, za + t, zb - t), (xb - t, xb, za + t, zb - t)): mb.box(q[0], q[1], y0, y1, q[2], q[3], "metal_dark", bev=.004, faces="xXyYzZ" if L < 2 else "xXY")
            mb.quad((xb - t, y1 - .012, za + t), (xa + t, y1 - .012, za + t), (xa + t, y1 - .012, zb - t), (xb - t, y1 - .012, zb - t), "dp_glass_door"); hx_ = s * .040
            if L < 2:
                mb.tube(bend([(hx_, y1 - .004, .82), (hx_, y1 + .038, .82), (hx_, y1 + .038, 1.32), (hx_, y1 - .004, 1.32)], .02, 3), .009, "@metal:alu", 8)
                [mb.box(s * (X - .05), s * (X - .008), y1 - .01, y1 + .006, z_ - .012, z_ + .012, "@metal:dsteel", bev=.002) for z_ in (za + .02, zb - .02)] if L == 0 else None
        if L < 2: front(mb, "ui_led_freezer" if kind == "frozen" else "ui_led_fridge", .60, 1.8365 - .0, Y - .0185, w=.0001) if False else front(mb, "ui_led_freezer" if kind == "frozen" else "ui_led_fridge", -.70, .06, Y - .0440, w=.085); None
        front(mb, "flag_save", .36, 1.42, Y - .0305, w=.15) if kind != "frozen" else front(mb, "flag_doorbuster", -.42, 1.40, Y - .0305, w=.15)
    ship(name, f, dist=(9, 24, 1e9), grime=.22, floor=.45, ao_len=.25)

def freezer_chest(mb):
    """Open island freezer with sliding glass; frozen goods below, frost on the walls."""
    L = mb.lod; X, Y, H = 1.20, .50, .95; r = random.Random(6); t = .07; zi = .52
    prof = [(-Y + .03, .10), (-Y, .13), (-Y, H - .16), (-Y + .012, H - .10), (-Y + .012, H - .03), (-Y + .04, H), (-Y + t, H), (-Y + t + .012, H - .03)]
    for s in (1, -1):
        P = [(p[0] * -s * -1 if s > 0 else -p[0], p[1]) for p in prof]; P = P if s > 0 else P[::-1]
        mb.profile(P[::-1] if s > 0 else P[::-1], -X, X, "@enamel", smooth=40, mats={(len(prof) - 2 - 2 if s > 0 else 2): "@tag"})
        mb.box(-X + .004, X - .004, s * (Y + .004), s * (Y - .01), .50, .56, "dp_pl_dgray", bev=.008) if L < 2 else None; mb.quad((s * X * 1, s * Y * .94, .0), (-s * X, s * Y * .94, 0), (-s * X, s * Y * .94, .10), (s * X, s * Y * .94, .10), pic("tr_kick")[0], rect=pic("tr_kick")[1])
    for s in (-1, 1):                                        # ends
        mb.box(s * X, s * (X - t), -Y + .0145, Y - .0145, .10, H, "@enamel", bev=.012, faces=("X" if s > 0 else "x") + "yYZ"); mb.box(s * (X - .02), s * (X - .06), -Y + .06, Y - .06, 0, .10, "@kick", faces="xX"); mb.box(s * X, s * (X + .023), -Y + .035, Y - .035, .11, H - .018, "@m_dgray", faces="xXyYZ")          # gasket: closes the joint to the next one
    xi, yi = X - t, Y - t - .012
    for a, b, c, d in (((-xi, yi), (xi, yi), 0, -1), ((xi, -yi), (-xi, -yi), 0, 1), ((xi, yi), (xi, -yi), -1, 0), ((-xi, -yi), (-xi, yi), 1, 0)): mb.quad((a[0], a[1], zi), (b[0], b[1], zi), (b[0], b[1], H - .03), (a[0], a[1], H - .03), "@enamel")
    mb.box(-xi, xi, -yi, yi, zi - .01, zi, "@enamel", faces="Z"); L < 2 and mb.box(-xi, xi, yi - .02, yi - .006, H - .055, H - .042, "dp_strip", faces="yYzZ", mats={"Y": "@m_white", "Z": "@m_white"}); L < 2 and mb.box(-xi, xi, -yi + .006, -yi + .02, H - .055, H - .042, "dp_strip", faces="yYzZ", mats={"y": "@m_white", "Z": "@m_white"})
    for x in (-.40, .38): mb.box(x - .006, x + .006, -yi, yi, zi, H - .12, "@hanger", faces="xXZ")
    # goods lying flat: pizzas in one bay, dinners, bags and tubs in the others
    zt = H - .20
    def flat_box(n, x, y, z, a):
        w, h, d = atlas()[f"cold_{n}_front"]["m"]; f_, sd = pic(f"cold_{n}_front", True), pic(f"cold_{n}_side", True)
        with mb.at((x, y, z), (0, 0, a)): mb.box(-w / 2, w / 2, -h / 2, h / 2, 0, d, f_[0], bev=.002 if L == 0 else 0, faces="xXyYZ" if L < 2 else "Z", rects={"Z": f_[1], "X": sd[1], "x": sd[1], "Y": sd[1], "y": sd[1]})
        return d
    for bx_, by in ((.56, .165), (.56, -.165), (.94, .165), (.94, -.165)):
        z = zi; n_ = r.randint(5, 9)
        with mb.set(occ=.8): mb.box(bx_ - .145, bx_ + .145, by - .145, by + .145, zi, zi + (n_ - 2) * .035, "@navy", faces="xXyY")
        for k in (n_ - 2, n_ - 1): z = zi + k * .036; flat_box("pizza", bx_ + r.uniform(-.012, .012), by + r.uniform(-.012, .012), z, r.uniform(-5, 5) + (180 if by < 0 else 0))
    for i in range(3):
        for j in range(4):
            n_ = r.randint(3, 7)
            for k in range(max(0, n_ - 2), n_): flat_box("dinner", .245 - i * .228 + r.uniform(-.006, .006), -.29 + j * .19 + r.uniform(-.006, .006), zi + k * .046, r.uniform(-4, 4))
            with mb.set(occ=.7): mb.box(.245 - i * .228 - .10, .245 - i * .228 + .10, -.29 + j * .19 - .08, -.29 + j * .19 + .08, zi, zi + max(0, n_ - 2) * .046, "@blue", faces="xXyY")
    for i in range(30 if L < 2 else 12):                     # bags tumbled over each other
        x, y = r.uniform(-1.0, -.52), r.uniform(-.33, .33)
        with mb.at((x, y, zi + .16 + r.uniform(0, .10)), (r.uniform(-28, 28) + 90 * 0, r.uniform(-24, 24), r.uniform(0, 360))):
            m, rc, _ = pic("cold_peas_front", True) if i % 3 else pic("cold_icecream", True)
            if i % 3: mb.grid(3, 4, lambda u, v: ((.5 - u) * .17, (.5 - v) * -.22 * -1, .028 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 4)), m, rect=rc, smooth=80, flip=False) if False else mb.grid(3 if L == 0 else 1, 4 if L == 0 else 2, lambda u, v: ((.5 - u) * .17, (.5 - v) * .22, .004 + .030 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 4)), m, rect=rc, smooth=80)
            else: wrap_goods(mb, "icecream", "tub", 0, 0, -.03, 0, True, True)
    with mb.set(occ=.6): mb.box(-xi, -.41, -yi, yi, zi, zi + .15, "@dgreen", faces="Z")
    for s, y0, y1, z in ((1, -.02, yi, H - .008), (-1, -yi, .02, H - .020)):                         # sliding lids, one half open
        xa, xb = (-.30, 1.10) if s > 0 else (-1.10, .28)
        mb.box(xa + .02, xb - .02, -yi - .01, yi + .01, z - .004, z, "dp_glass_door", faces="Zz") if False else mb.quad((xb - .02, yi + .01, z), (xa + .02, yi + .01, z), (xa + .02, -yi - .01, z), (xb - .02, -yi - .01, z), "dp_glass_door")
        for x in (xa, xb - .03): mb.box(x, x + .03, -yi - .02, yi + .02, z - .008, z + .010, "@metal:alu", bev=.003, faces="xXyYZz")
        L < 2 and mb.box((xb if s < 0 else xa) - .03, (xb if s < 0 else xa) + .05, -.06, .06, z + .010, z + .030, "@charcoal", bev=.006)
    front(mb, "fridge_frozen", 0, .62, Y + .0012, w=1.10)
    if L == 2:
        for s in (1, -1): mb.quad((s * (X - .004), s * (Y + .004), .50), (-s * (X - .004), s * (Y + .004), .50), (-s * (X - .004), s * (Y + .004), .56), (s * (X - .004), s * (Y + .004), .56), "dp_pl_dgray")
        mb.quad((-xi, yi - .004, H - .042), (xi, yi - .004, H - .042), (xi, yi - .004, H - .055), (-xi, yi - .004, H - .055), "dp_strip", two=True); card(mb, "endcap_pricedrop", .55, Y - .05, H, w=.26, tilt=14)
    if L < 2: [sidepic(mb, "ui_led_freezer", s * (X + .001), 0, .74, s, w=.10) for s in (-1, 1)]; card(mb, "endcap_pricedrop", .55, Y - .05, H, w=.26, tilt=14)

def produce_stand(mb):
    """Timber step stand with four sloping bins."""
    L = mb.lod; X, Y, H = 1.0, .60, 1.10; r = random.Random(12); W = "wood_pallet" if False else "dp_wood_gray"; M = "wood_pallet"
    z = lambda y: .985 - (y + Y) / (2 * Y) * .43                 # height of the slope: back high, front low
    for s in (-1, 1):
        for y in (-Y + .04, Y - .04): mb.box(s * X, s * (X - .055), y - .035, y + .035, 0, z(y) - .02, M, bev=.004, turn=True, faces="xXyYz")
        mb.quad((s * (X - .012), -s * (Y - .0), z(-s * Y) - .16), (s * (X - .012), s * Y, z(s * Y) - .16), (s * (X - .012), s * Y, z(s * Y) + .06), (s * (X - .012), -s * Y, z(-s * Y) + .06), M, rect=(0, 0, 1.2, .22)); mb.quad((s * (X - .034), s * Y, z(s * Y) - .16), (s * (X - .034), -s * Y, z(-s * Y) - .16), (s * (X - .034), -s * Y, z(-s * Y) + .06), (s * (X - .034), s * Y, z(s * Y) + .06), M, rect=(0, 0, 1.2, .22)); mb.quad((s * (X - .012), -s * Y, z(-s * Y) + .06), (s * (X - .012), s * Y, z(s * Y) + .06), (s * (X - .034), s * Y, z(s * Y) + .06), (s * (X - .034), -s * Y, z(-s * Y) + .06), M, rect=(0, 0, 1.2, .022))
    for y, h0, h1 in ((Y, -.16, .075), (-Y + .022, -.16, .10), (.011, -.13, .055)): mb.box(-X + .034, X - .034, y - .022, y, z(y) + h0, z(y) + h1, M, bev=.003)
    mb.box(-.011, .011, -Y + .02, Y - .02, z(Y) - .1, z(Y) - .08, M, faces="") ; mb.quad((X - .034, Y - .02, z(Y) - .10), (-X + .034, Y - .02, z(Y) - .10), (-X + .034, -Y + .02, z(-Y) - .10), (X - .034, -Y + .02, z(-Y) - .10), M, rect=(0, 0, 1.9, 1.2))
    mb.quad((X - .034, -Y + .02, z(-Y) - .112), (-X + .034, -Y + .02, z(-Y) - .112), (-X + .034, Y - .02, z(Y) - .112), (X - .034, Y - .02, z(Y) - .112), M, rect=(0, 0, 1.9, 1.2)); f, k = Y - .0215, -Y + .0215                             # board in the middle, front and back end
    for s in (-1, 1): q = [(s * .010, f, z(f) - .10), (s * .010, k, z(k) - .10), (s * .010, k, z(k) + .05), (s * .010, f, z(f) + .05)]; mb.quad(*(q if s < 0 else [q[1], q[0], q[3], q[2]]), M, rect=(0, 0, 1.2, .15), div=4)
    mb.quad((.010, f, z(f) + .05), (-.010, f, z(f) + .05), (-.010, k, z(k) + .05), (.010, k, z(k) + .05), M, rect=(0, 0, .02, 1.2))
    for s in (-1, 1):
        for e in (-1, 1): q = [(s * (X - .012), e * Y, z(e * Y) - .16), (s * (X - .034), e * Y, z(e * Y) - .16), (s * (X - .034), e * Y, z(e * Y) + .06), (s * (X - .012), e * Y, z(e * Y) + .06)]; mb.quad(*(q if s * e > 0 else [q[1], q[0], q[3], q[2]]), M, rect=(0, 0, .022, .22))
    for y in (-Y + .05, Y - .06): mb.box(-X + .05, X - .05, y - .02, y + .02, .18, .26, M, bev=.003)
    if L == 2:                                               # shelf and crates below as plain shapes
        mb.box(-X + .05, X - .05, -Y + .10, Y - .10, .26, .278, M)
        for x, a in ((.50, 4), (-.42, -7)):
            with mb.at((x, 0, .279), (0, 0, a)): mb.box(-.27, .27, -.19, .19, 0, .165, M, faces="xXyY"); mb.quad((.26, .18, .10), (-.26, .18, .10), (-.26, -.18, .10), (.26, -.18, .10), "@m_dgray")
    if L < 2:                                                # slatted shelf with empty crates below
        for i in range(6): y = -Y + .10 + i * .18; mb.box(-X + .05, X - .05, y, y + .10, .26, .278, M, bev=.002)
        for x, a in ((.50, 4), (-.42, -7)):
            with mb.at((x, 0, .279), (0, 0, a)):
                for zz in (.02, .10): [mb.box(-.27, .27, s * .19, s * .178, zz, zz + .065, M, bev=.002) for s in (-1, 1)]; [mb.box(s * .27, s * .258, -.178, .178, zz, zz + .065, M, bev=.002) for s in (-1, 1)]
                [mb.box(sx * .255, sx * .23, sy * .178, sy * .153, 0, .17, M, faces="xXyYZ") for sx in (-1, 1) for sy in (-1, 1)]; mb.box(-.258, .258, -.178, .178, .012, .02, M, faces="Z")
    bins = (("apple", .036, .023, 0.0, .90), ("orange", .040, -X + .036, .0, .95), ("potato", .038, .023, -Y, .72), ("cabbage", .085, -X + .036, -Y, .92))
    for n_, rad, x0, y0, sq in bins if L == 2 else ():       # from afar: one bulging sheet per bin
        x1 = x0 + X - .059; y1 = y0 + Y - .03; y0 += .022; R = food(n_); c = ("apple", "orange", "potato", "cabbage").index(n_)
        with mb.set(occ=.84): mb.grid(3, 3, lambda u, v: (x1 + (x0 - x1) * u, y1 + (y0 - y1) * v, z(y1 + (y0 - y1) * v) + .055 * math.sin(math.pi * u) * math.sin(math.pi * v) - .012), "dp_pile", rect=(c % 2 * .5 + .004, .5 - c // 2 * .5 + .004, c % 2 * .5 + .496, 1 - c // 2 * .5 - .004), smooth=80)
    for n_, rad, x0, y0, sq in bins if L < 2 else ():
        x1 = x0 + X - .059; y1 = y0 + Y - .03; y0 += .022; st = rad * 1.86; nx = int((x1 - x0) / st); ny = int((y1 - y0) / (st * .87)); gone = (r.uniform(x0, x1), r.uniform(y0, y1), rad * 4); c = ("apple", "orange", "potato", "cabbage").index(n_)
        heap = lambda x, y: z(y) - .03 + .055 * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2) * (1 - ((y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 2)          # how the fruit are piled up
        for j in range(ny):
            for i in range(nx):
                x = x0 + rad + (i + .5 * (j % 2)) * st + r.uniform(-.12, .12) * rad; y = y0 + rad + j * st * .87 + r.uniform(-.12, .12) * rad
                if x > x1 - rad * .8: continue
                zz = heap(x, y) - (.055 if math.hypot(x - gone[0], y - gone[1]) < gone[2] else 0) + r.uniform(-.3, .3) * rad; k = rad * r.uniform(.92, 1.06); name_ = "green_apple" if n_ == "apple" and x < x0 + .30 else "onion" if n_ == "potato" and x > x1 - .27 else n_
                rot = (r.uniform(-24, 24), r.uniform(-24, 24), r.uniform(0, 360)); lx, ly = (r.uniform(1.05, 1.32), r.uniform(.86, 1.0)) if name_ == "potato" else (1, 1)
                with mb.mat(Matrix.Translation((x, y, zz)) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Diagonal((lx, ly, 1, 1))): fruit(mb, name_, (0, 0, 0), k, (rot[0], rot[1], 0), sq if n_ != "potato" else r.uniform(.68, .88), (10 if L == 0 else 8) if n_ != "cabbage" else 14, half=True)
        def below(u, v):                                     # the next layer: a picture of the heap at half height, with the same hollow where somebody helped himself
            x, y = x1 + (x0 - x1) * u, y1 + (y0 - y1) * v; q = min(1, max(0, (1.2 - math.hypot(x - gone[0], y - gone[1]) / gone[2]) / .4)); return (x, y, heap(x, y) - .055 * q * q * (3 - 2 * q) - .14 * rad)
        with mb.set(occ=.45): mb.grid(10 if L == 0 else 6, 7 if L == 0 else 4, below, "dp_pile", rect=(c % 2 * .5 + .004, .5 - c // 2 * .5 + .004, c % 2 * .5 + .496, 1 - c // 2 * .5 - .004), smooth=80)
    if L == 2:
        for x, y, n_ in ((.48, Y + .001, "chalk_a"), (-.52, Y + .001, "dc_fruit"), (.52, .012, "dc_fruit"), (-.46, .012, "chalk_c")):
            w = .20 if n_ != "dc_fruit" else .12
            with mb.at((x, y, z(y) + (.02 if y > .5 else .05))): front(mb, n_, 0, 0, .0046, w=w, two=True)
    if L < 2:
        for i, (x, y, n_) in enumerate(((.48, Y + .001, "chalk_a"), (-.52, Y + .001, "dc_fruit"), (.52, .012, "dc_fruit"), (-.46, .012, "chalk_c"))):
            w = .20 if n_ != "dc_fruit" else .12; zz = z(y) + (.02 if y > .5 else .05)
            with mb.at((x, y, zz), (0, 0, r.uniform(-3, 3))): mb.box(-w / 2 - .008, w / 2 + .008, -.006, .004, -.008, fit(n_, w)[1] + .008, "wood_dark", bev=.002); front(mb, n_, 0, 0, .0046, w=w)
        for i in range(5): a = r.uniform(0, 6.28); fruit(mb, ["apple", "orange", "apple", "potato", "orange"][i], (r.uniform(-.9, .9), Y + r.uniform(.05, .16), .036), .036, (i * 60, i * 33, 0))
        mb.box(-X + .10, -X + .30, Y - .015, Y + .018, z(Y) + .078, z(Y) + .084, "@m_white", faces="xXyYZ") if False else None

def loaf(mb, k, l=.27, w=.116, h=.112):
    """Bagged sandwich loaf lying along Y, twisted end toward the viewer; k = 0 red wrap, 1 green wrap. Closed all around: the racks stand free. Texture dp_bread."""
    L = mb.lod; M = "dp_bread"; n = 1024; v0, v1 = 1 - (k + 1) * 400 / n, 1 - k * 400 / n; tile = lambda i: (i * 224 / n + .004, .004, (i + 1) * 224 / n - .004, 224 / n - .004)
    R = [(0, 0), (.44, 0), (.465, .42), (.50, .64), (.42, .90), (0, 1)] if L == 0 else [(0, 0), (.45, 0), (.50, .62), (.30, .97)] if L == 1 else [(.46, 0), (.48, .94)]          # half of the section, from the seam below up one side
    R = R + [(-x, z) for x, z in R[::-1] if L > 1 or x] + ([] if L > 1 else [(0, 0)]); Q = [0.0]                        # ... over the top and down the other side
    for (x, z), (x1, z1) in zip(R, R[1:]): Q.append(Q[-1] + math.hypot(x1 - x, z1 - z))
    U = [.13 + .74 * q / Q[-1] for q in Q] if L > 1 else [q / Q[-1] for q in Q]
    row = [(.535, .13), (.490, .60), (.445, .95), (.0, .985), (-.43, 1), (-.5, .93)] if L == 0 else [(.53, .25), (.45, .96), (-.5, .97)] if L == 1 else [(.50, .86), (-.5, 1)]          # (y / l, size) from the twist to the heel
    P = lambda i, j: (R[i][0] * w * row[j][1], row[j][0] * l, (R[i][1] * row[j][1] + (1 - row[j][1]) * .42 * (1 if j < len(row) - 1 or L > 1 else .2)) * h + .002); mu, mv = len(R) - 1, len(row) - 1
    mb.grid(mu, mv, lambda u, v: P(round(u * mu), round(v * mv)), M, uvfn=lambda u, v: (U[round(u * mu)], v0 + (v1 - v0) * (.015 + .97 * (.545 - row[round(v * mv)][0]) / 1.045)), smooth=70)
    def cap(j, sg, t):                                       # flat end; t = square cell of the sheet, None = the gathered brown end of the bag
        r = tile(t) if t is not None else (.36, v0 + .01, .64, v0 + .10 * (v1 - v0)); p = [P(i, j) for i in range(len(R) - (1 if L < 2 else 0))]; uv = lambda q: (r[0] + (r[2] - r[0]) * (.5 + sg * -.94 * q[0] / w), r[1] + (r[3] - r[1]) * min(.98, .03 + .94 * q[2] / h))
        if t is None and L > 1: p = p[::-1] if (Vector(p[1]) - Vector(p[0])).cross(Vector(p[2]) - Vector(p[0])).y < 0 else p; mb.add(p, [tuple(range(len(p)))], [[uv(q) for q in p]], M, 180, normals=[[(q[0] / w * 1.1, 1, q[2] / h * 1.5 - .45) for q in p]]); return          # shaded as if it were round
        mb.poly(p, (0, sg, 0), M, uv=lambda q: uv(q))
    cap(len(row) - 1, -1, k); L and cap(0, 1, None)
    if L == 0:                                               # twist tie and the gathered end of the bag
        z = .42 * h; y = l * .545; r = tile(2 + k); mb.tube([(0, y - .008, z), (0, y + .006, z)], .0085, "@m_white" if k else "@m_dgray", 6); a, o = (0, y - .002), [(-.034, .046, .020), (-.012, .052, .030), (.012, .050, .026), (.036, .044, .010), (.022, .050, -.020), (-.020, .048, -.018)]
        for i in range(6):
            p, q = o[i], o[(i + 1) % 6]; T = [(0, y, z), (p[0], y + p[1], z + p[2]), (q[0], y + q[1], z + q[2])]; uv = [((r[0] + r[2]) / 2, r[1]), (r[0] + (r[2] - r[0]) * i / 6, r[3]), (r[0] + (r[2] - r[0]) * (i + 1) / 6, r[3])]; mb.add(T, [(0, 1, 2)], [uv], M, 50); mb.add(T, [(2, 1, 0)], [uv[::-1]], M, 50)
def bread_rack(mb):
    L = mb.lod; X, Y, H = .60, .30, 1.80; r = random.Random(4); C = "@black"
    for sx in (-1, 1):
        for sy in (-1, 1): mb.box(sx * X, sx * (X - .025), sy * Y, sy * (Y - .025), 0, H, C, bev=.003, faces="xXyYZ")
        for z in (.12, H - .03): mb.box(sx * X, sx * (X - .022), -Y + .025, Y - .025, z, z + .022, C)
    mb.box(-X, X, -Y, -Y + .022, H - .03, H - .008, C); mb.box(-X, X, Y - .022, Y, H - .03, H - .008, C)
    mb.box(-X + .02, X - .02, Y - .012, Y + .004, H - .20, H - .011, "wood_dark", bev=.003); front(mb, "dc_flour", 0, H - .180, Y + .0045, w=.44)
    tilt = 12
    for k, z in enumerate((.30, .62, .94, 1.26)):
        with mb.at((0, 0, z), (-tilt, 0, 0)):
            if L < 2:
                for i in range(13 if L == 0 else 7): x = -X + .03 + i * (2 * X - .06) / (12 if L == 0 else 6); mb.box(x - .003, x + .003, -Y + .02, Y - .02, -.006, 0, "@metal:zinc", faces="xXZz")
                for y in (-Y + .02, 0, Y - .02): mb.box(-X + .02, X - .02, y - .004, y + .004, -.014, -.006, "@metal:zinc", faces="yYzZ")
            else: [mb.box(x - .004, x + .004, -Y + .02, Y - .02, -.006, 0, "@metal:zinc", faces="Zz") for x in np.linspace(-X + .03, X - .03, 9)]; mb.box(-X + .02, X - .02, -Y + .015, -Y + .025, -.014, 0, "@metal:zinc", faces="yYZ")          # open: the light falls through
            mb.box(-X + .02, X - .02, Y - .024, Y - .016, 0, .045, "@metal:zinc", faces="yYZ"); s_, rc, _ = pic(f"shelf_strip_{'abcd'[k]}"); mb.quad((X - .03, Y - .0155, .004), (-X + .03, Y - .0155, .004), (-X + .03, Y - .0155, .044), (X - .03, Y - .0155, .044), s_, rect=rc)
            if k in (0, 1, 2):
                nm = k % 2
                for i in range(9):
                    if r.random() < .12: continue
                    with mb.at((X - .085 - i * .128 + r.uniform(-.006, .006), -.03 + r.uniform(-.02, .02), 0), (0, 0, r.uniform(-7, 7))): loaf(mb, nm if (i + k) % 5 else 1 - nm)
                    if r.random() < .55:
                        with mb.at((X - .085 - i * .128 + r.uniform(-.02, .02), -.05 + r.uniform(-.03, .03), .112), (r.uniform(-4, 4), r.uniform(-9, 9), r.uniform(-12, 12))): loaf(mb, nm)
            else:                                            # baguettes and round loaves in open baskets
                R = food("crust")
                for i in range(7 if L < 2 else 4):
                    x = X - .09 - i * (.075 if L < 2 else .13); y0, y1 = -.20, .22; a = r.uniform(-.03, .03); n_ = 8 if L == 0 else 4
                    def B(u, v, x=x, a=a): t = v * 2 - 1; rr = .036 * (1 - abs(t) ** 3.2) ** .5 + .002; q = u * math.tau; return (x + a * t + rr * math.cos(q) * 1.05, y0 + (y1 - y0) * v, .035 + rr * math.sin(q) * .85 + .003 * math.sin(v * 38))
                    mb.grid(8 if L == 0 else 5, n_, lambda u, v: B(1 - u, v), "dp_food", rect=sub(R, .02 + .1 * i, 0, .32 + .1 * i, 1), smooth=90)
                for i in range(4):
                    with mb.at((-.06 - i * .135, .02 + .03 * (i % 2), .038), (0, 0, i * 50)): mb.rev([(0, -.037), (.045, -.036), (.062, -.012), (.058, .018), (.034, .042), (0, .050)], "dp_food", 12, rect=R, smooth=90)
    card(mb, "chalk_b", .33, .20, H - .008, w=.20, tilt=8)

T = dict(fridge_door=lambda: make_fridge("fridge_door", "dairy", "fridge_dairy", 3), fridge_door_b=lambda: make_fridge("fridge_door_b", "drinks", "fridge_drinks", 5), fridge_door_c=lambda: make_fridge("fridge_door_c", "frozen", "fridge_frozen", 8),
    freezer_chest=lambda: ship("freezer_chest", freezer_chest, dist=(8, 20, 1e9), grime=.25), produce_stand=lambda: ship("produce_stand", produce_stand, dist=(8, 20, 1e9)), bread_rack=lambda: ship("bread_rack", bread_rack, dist=(8, 20, 1e9)))
if __name__ == "__main__": run(T)
