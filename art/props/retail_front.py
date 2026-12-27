"""Front of the store: checkout lanes 1-8, the impulse rack beside them and the customer service kiosk.
  blender -b --factory-startup -P art/props/retail_front.py [-- checkout_lane checkout_lane_2 impulse_rack kiosk_service]
A lane runs along Y: shoppers load the belt at -Y and leave at +Y, walking on its -X side; the cashier stands on the +X side."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
from retail_machines import lods, front, part, sub, Slope, screws, lerp
T = {}
def onto(mb, r, mat, c, w, d, yaw=0, **kw):
    """Picture lying flat, readable by somebody standing at +Y of it (before yaw)."""
    with mb.at(c, (0, 0, yaw)): mb.quad((w / 2, d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), mat, rect=r, **kw)
def bag(mb, x, y, z, yaw=0, h=.40, full=.8, seed=0):
    """Thin plastic carrier bag with the store print, standing and sagging."""
    r = random.Random(seed); L = mb.lod; w, d = .28, .16; n = 20 if L == 0 else 10; u = small_uv("poly_bag"); ph = [r.uniform(0, 6) for _ in range(4)]
    def P(a, t, k=1.0):
        g = a * math.tau; q = (abs(math.cos(g)) ** 4 + abs(math.sin(g)) ** 4) ** -.25; s = (1 + .05 * math.sin(g * 5 + ph[0] + t * 4) + .03 * math.sin(g * 9 + ph[1])) * lerp(.94, 1.03, math.sin(t * 2.4)) * (1 - .20 * max(0, t - full) / (1 - full + .01)); return (math.cos(g) * q * w / 2 * s * k, math.sin(g) * q * d / 2 * s * k * (1 - .35 * max(0, t - full)), h * t * (1 - .02 * math.sin(g * 3 + ph[2])))
    with mb.at((x, y, z), (0, 0, yaw)):
        R = (0, .10, .28, .46, .64, .82, 1) if L == 0 else (0, .10, .82, 1); mb.grid(n, len(R) - 1, lambda a, t: P(a, R[round(t * (len(R) - 1))]), "@paper:white", smooth=80); mb.grid(n, 2 if L == 0 else 1, lambda a, t: P(1 - a, .35 + .65 * t, .985), "@paper:m_white", smooth=80); mb.grid(4 if L == 0 else 2, 4 if L == 0 else 1, lambda a, t: tuple(Vector(P(.15 + .20 * a, .10 + .72 * t)) * 1.0 + Vector((0, .0016, 0))), "rt_labels", rect=u, smooth=80)
        if L == 0:
            for s in (-1, 1): mb.grid(8, 1, lambda a, t: ((a - .5) * .15 * (1.0 + .25 * t), s * (.045 + .010 * t), h * .93 + (.115 - .028 * t) * math.sin(a * math.pi) ** .55), "@paper:white", two=True, smooth=80)
def register(mb, z, screen="screen_register"):
    """Terminal: drawer, keyboard, monitor to the cashier (+Y), shopper display to -Y, printer with receipt."""
    L = mb.lod; b = .004 if L == 0 else 0; mb.box(-.20, .20, -.20, .20, z, z + .105, "@charcoal", bev=b, faces="xXyYZ"); mb.box(-.185, .185, .200, .206, z + .015, z + .090, "@black", bev=.003 if L == 0 else 0, faces="xXYzZ"); part(mb, "lock", 0, z + .062, .030, .2065) if L == 0 else None
    k = .105 + z; mb.box(-.19, .03, .02, .19, k, k + .022, "@m_dgray", bev=b, faces="xXyYZ"); onto(mb, part_uv("register"), "rt_trim", (-.08, .105, k + .0225), .205, .155)
    mb.box(.06, .19, -.02, .17, k, k + .125, "@charcoal", bev=b * 1.5, faces="xXyYZ"); mb.cyl((-.06, -.09, k), (-.06, -.09, k + .20), .016, "@m_dgray", 9, lo=4, caps=(False, False))
    with mb.at((-.06, -.075, k + .27), (-14, 0, 0)):
        mb.box(-.165, .165, -.018, .016, -.115, .125, "@black", bev=b * 1.4, faces="xXyYzZ"); mb.quad((.150, .0168, -.098), (-.150, .0168, -.098), (-.150, .0168, .110), (.150, .0168, .110), screen, rect=(0, 0, 1, 1))
    if L < 2:
        mb.cyl((.125, -.09, k), (.125, -.09, k + .23), .009, "@m_dgray", 8, lo=4, caps=(False, False)); mb.box(.045, .205, -.105, -.075, k + .225, k + .285, "@charcoal", bev=b, faces="xXyYzZ"); mb.quad((.058, -.1055, k + .237), (.192, -.1055, k + .237), (.192, -.1055, k + .273), (.058, -.1055, k + .273), "@soot"); mb.box(.080, .172, -.1062, -.1058, k + .248, k + .262, "@glow:led_green", faces="y")
        r = small_uv("receipt_long"); mb.grid(1, 6 if L == 0 else 3, lambda u, v: (.150 - .055 * u, .06 + .11 * v * v + .015 * v, k + .127 + .085 * math.sin(v * 2.3) - .02 * v), "rt_labels", rect=(r[0], r[1] + (r[3] - r[1]) * .45, r[2], r[3]), two=True, smooth=80)

def lane(num, closed=False, seed=1):
    def f(mb):
        L = mb.lod; b = .010 if L == 0 else 0; r = random.Random(seed); X0, X1 = -.55, .07; e = "@evergreen"
        # body: recessed plinth, green panels, steel deck with a rubber bumper
        mb.box(X0 + .05, X1 - .04, -1.74, 1.74, 0, .10, "@kick", faces="xXyY"); mb.box(X0 + .02, X1, -1.78, 1.10, .10, .80, e, bev=b, faces="xXyYz"); mb.box(X0 + .02, X1, 1.10, 1.78, .10, .64, e, bev=b, faces="xXyYz")
        mb.box(X0, X1 + .02, -1.80, .62, .80, .850, "rt_counter", bev=.006 if L == 0 else 0, faces="xXyYZz"); mb.box(X0, X1 + .02, 1.08, 1.80, .64, .675, "rt_counter", bev=.006 if L == 0 else 0, faces="xXyYZz"); mb.box(X0, X1 + .02, .62, 1.10, .80, .850, "rt_counter", bev=.006 if L == 0 else 0, faces="xXyYZz")
        mb.box(X0 - .000, X0 + .022, -1.78, 1.78, .36, .44, "@tag", faces="xyYzZ") if L < 2 else mb.quad((X0 + .019, 1.78, .36), (X0 + .019, -1.78, .36), (X0 + .019, -1.78, .44), (X0 + .019, 1.78, .44), "@tag")
        if L < 2:
            [mb.box(X0 - .004, X0 + .022, y0, y1, z0, z0 + .045, "rubber", bev=.008 if L == 0 else 0, faces="xyYzZ") for y0, y1, z0 in ((-1.805, 1.10, .745), (1.10, 1.805, .585))]; mb.box(X0 + .012, X0 + .022, -1.78, 1.78, .10, .16, "@metal:dsteel", faces="xyYZ")
            for y in (-1.02, -.26, .50, 1.10): mb.box(X0 + .0195, X0 + .0215, y - .004, y + .004, .16, .745, "@dgreen", faces="x")
            with mb.at((X0 + .0195, -1.20, .60), (0, 0, 90)): front(mb, small_uv("lanes_open"), "rt_labels", -.24, .24, .001, -.075, .075)
            with mb.at((X0 + .0195, .16, .60), (0, 0, 90)): front(mb, au.sign("logo_sign"), "sign_mask", -.30, .30, .001, -.075, .075)
        # belt with rounded ends between steel rails
        bx0, bx1, by0, by1 = X0 + .075, X1 - .085, -1.72, .13; z = .851; n = 5 if L == 0 else 2
        arc = lambda y, s: [(y + s * .016 * math.sin(a), z - .013 + .016 * math.cos(a)) for a in [math.pi * .5 * i / n for i in range(n, -1, -1)]]; P = arc(by1, 1) + arc(by0, -1)[::-1]; mb.profile(P, bx0, bx1, "@belt", smooth=60)
        for x0, x1 in ((X0 + .050, X0 + .072), (X1 - .082, X1 - .060)): mb.box(x0, x1, -1.76, .17, .845, .868, "@metal:alu", bev=.004 if L == 0 else 0, faces="xXyYZ")
        if L == 0:
            for i in range(8): y = -1.62 + i * .23; mb.quad((bx1 - .012, y + .012, z + .0036), (bx0 + .012, y + .012, z + .0036), (bx0 + .012, y - .002, z + .0036), (bx1 - .012, y - .002, z + .0036), "@bumper") if i in (2, 5) else None        # splices
        # scanner: glass in the deck and in a small tower on the cashier's side
        onto(mb, part_uv("scanner"), "rt_trim", (-.245, .345, .8512), .34, .34, 0); mb.box(X1 - .055, X1 + .015, .16, .54, .85, 1.055, "@charcoal", bev=.012 if L == 0 else 0, faces="xXyYZ"); mb.quad((X1 - .0555, .49, .885), (X1 - .0555, .21, .885), (X1 - .0555, .21, 1.03), (X1 - .0555, .49, 1.03), "rt_trim", rect=part_uv("scanner"))
        # cashier's stand with the register, foot mat, lamp pole
        mb.box(X1 + .02, .50, .60, 1.08, .10, .78, "wood_laminate", bev=.005 if L == 0 else 0, faces="xXyYz"); mb.box(X1 + .04, .48, .62, 1.06, 0, .10, "@kick", faces="xXyY"); mb.box(X1 - .02, .55, .58, 1.10, .78, .805, "rt_counter", bev=.004 if L == 0 else 0, faces="xXyYZz")
        with mb.at((.295, .845, 0), (0, 0, -155)): register(mb, .805)
        if L < 2: mb.box(X1 + .06, .55, -.42, .52, 0, .014, "rubber", bev=.005, faces="xXyYZ"); mb.box(.50, .502, .62, 1.06, .50, .72, "@panel", faces="X"); mb.box(.502, .512, .78, .90, .60, .614, "@metal:dsteel", bev=.003); [mb.quad((.5012, .62 + .003, zz), (.5012, 1.06 - .003, zz), (.5012, 1.06 - .003, zz + .006), (.5012, .623, zz + .006), "@soot") for zz in (.32, .50)]
        if L < 2:                                            # cashier's side: cabinet doors and the note from the night crew
            for y in (-1.70, -1.12, -.54): mb.box(X1 + .0005, X1 + .012, y + .01, y + .57, .15, .72, "@evergreen", bev=.003 if L == 0 else 0, faces="XyYzZ"); mb.box(X1 + .012, X1 + .026, y + .48, y + .50, .55, .66, "@metal:dsteel", bev=.003 if L == 0 else 0, faces="XyYzZ")
            with mb.at((X1 + .0125, -1.40, .46), (0, 0, -90)), mb.at(rot=(0, 3, 0)): front(mb, small_uv("poster_shift"), "rt_labels", -.105, .105, .001, -.14, .14)
        lx, ly = .42, 1.02; mb.cyl((lx, ly, .80), (lx, ly, 2.32), .021, "@metal:alu", 12, lo=5, caps=(False, False)); mb.cyl((lx, ly, .805), (lx, ly, .822), .05, "@metal:dsteel", 14, lo=6) if L < 2 else None
        q = au.sign("lane_closed" if closed else f"lane_{num}"); w = .13
        mb.box(lx - w, lx + w, ly - w, ly + w, 2.31, 2.33, "@charcoal", bev=.004 if L == 0 else 0); mb.box(lx - w, lx + w, ly - w, ly + w, 2.585, 2.60, "@charcoal", bev=.004 if L == 0 else 0)
        for k in range(4):
            with mb.at((lx, ly, 0), (0, 0, 90 * k)): front(mb, q, "sign_lit", -w + .006, w - .006, w - .006, 2.332, 2.584)
        # card reader on the shopper's side
        mb.cyl((X0 + .025, .42, .85), (X0 + .025, .42, 1.02), .012, "@metal:dsteel", 9, lo=4, caps=(False, False))
        with mb.at((X0 + .022, .42, 1.055), (0, 0, 90)), mb.at(rot=(38, 0, 0)): mb.box(-.052, .052, -.026, .012, -.10, .10, "@black", bev=.009 if L == 0 else 0); front(mb, part_uv("pinpad"), "rt_trim", -.046, .046, .0126, -.090, .090)
        # bagging end: carousel posts with a hanging pack of bags, one bag already packed
        if L < 2:
            for x in (X0 + .09, X1 - .07): mb.tube(bend([(x, 1.70, .675), (x, 1.70, 1.07), (x, 1.44, 1.07)], .04, 3), .008, "@metal:steel", 7)
            mb.tube([(X0 + .09, 1.70, .98), (X1 - .07, 1.70, .98)], .006, "@metal:steel", 6)
            hang = lambda i, sg: lambda u, v: (X1 - .085 - .355 * (u if sg > 0 else 1 - u), 1.665 - .012 * i - .010 * math.sin((u if sg > 0 else 1 - u) * 9 + i) - .03 * (1 - v) * math.sin((u if sg > 0 else 1 - u) * 3), .72 + .33 * v)
            mb.grid(6, 3, hang(0, 1), "rt_labels", rect=small_uv("poly_bag"), smooth=80); mb.grid(6, 3, hang(2 if L == 0 else 0, -1), "rt_labels", rect=small_uv("poly_bag"), smooth=80)
            if L == 0: mb.grid(6, 3, hang(1, 1), "@paper:white", two=True, smooth=80)
            bag(mb, -.30, 1.27, .676, 12 + seed * 20, seed=seed)
            with mb.at((-.33, 1.25, .73), (6, 4, 30)): goods(mb, "bran_new_day", True)
        # what shoppers left behind
        for nm, x, y, yaw, lay in LEFT[seed % len(LEFT)]:
            c = au.cell(nm); w_, h_, d_ = c["size_m"]; d_ = d_ or w_
            if L == 2: continue
            with mb.at((x, y, z + .0035 + (d_ / 2 if lay else 0)), (0, 0, yaw)), mb.at((0, 0, 0), (-90 if lay else 0, 0, 0)), mb.at((0, 0, -h_ / 2 if lay else 0)): goods(mb, nm, True)
        for y, a in ((-.62, 3), (-1.18 + .1 * (seed % 3), -7)) if L < 2 else (): 
            with mb.at((-.27, y, z + .003), (0, 0, a)): mb.profile([(.024, 0), (.013, .038), (-.013, .038), (-.024, 0)], -.17, .17, "@tag", smooth=20, caps=True)
        if L == 0: onto(mb, small_uv("receipt_long"), "rt_labels", (-.02, .70, .8515), .055, .29, 40 + seed * 31); onto(mb, au.sign("flyer_b"), "sign_mask", (-.36, .86, .8512), .20, .26, 160 - seed * 23)
    return f
PK = au.products(); pick = lambda k: next(n for n in PK if k in n)
LEFT = [[(pick("honey"), -.30, -.20, 24, 1), (pick("beens"), -.16, -.02, 0, 0), (pick("beens"), -.36, .05, 40, 0), (pick("loud"), -.24, -.42, 200, 1), (pick("ghost"), -.36, -.84, 15, 0), (pick("soup"), -.18, -.98, 0, 0)],
        [(pick("block"), -.27, -.30, 97, 1), (pick("popped"), -.30, -.90, 160, 1), (pick("peach"), -.15, .03, 0, 0), (pick("smear"), -.36, .0, 0, 0)],
        [(pick("blendetta"), -.29, -.16, 14, 0), (pick("plaque"), -.18, -.44, 66, 1), (pick("knot"), -.32, -.86, 12, 1), (pick("load"), -.22, -1.40, 40, 0)],
        [(pick("captain"), -.28, -.12, 188, 1), (pick("crunch"), -.26, -.44, 80, 1), (pick("mild"), -.38, -.86, 0, 0), (pick("mild"), -.27, -.90, 0, 0), (pick("pickle"), -.16, -.84, 0, 0)]]
for i in range(1, 9): T["checkout_lane" if i == 1 else f"checkout_lane_{i}"] = (lambda i: lambda: publish("checkout_lane" if i == 1 else f"checkout_lane_{i}", lods(lane(i, False, i)), dist=(11, 26, 1e9), ao_len=.35, grime=.45, floor=.5, margin=.02))(i)

def impulse(mb):
    """Candy and magazine rack: wire tiers in a green frame, header card, stock half picked over."""
    L = mb.lod; r = mb.rng; W = .45; b = .005 if L == 0 else 0
    for s in (-1, 1): mb.extrude([(s * W, -.20), (s * (W - .022), -.20), (s * (W - .022), .20), (s * W, .20)][::s], 0, .10, "@evergreen", bev=0); mb.poly([(s * W, y, z) for y, z in ((-.2, .1), (.2, .1), (.2, .42), (.02, 1.18), (-.2, 1.18))], (s, 0, 0), "@evergreen"); mb.poly([(s * (W - .022), y, z) for y, z in ((-.2, .1), (.2, .1), (.2, .42), (.02, 1.18), (-.2, 1.18))], (-s, 0, 0), "@evergreen"); [mb.quad((s * W if s > 0 else s * (W - .022), *p), (s * (W - .022) if s > 0 else s * W, *p), (s * (W - .022) if s > 0 else s * W, *q), (s * W if s > 0 else s * (W - .022), *q), "@evergreen") for p, q in (((.2, .1), (.2, .42)), ((.2, .42), (.02, 1.18)))]
    mb.quad((W - .02, -.185, .02), (-W + .02, -.185, .02), (-W + .02, -.185, 1.18), (W - .02, -.185, 1.18), "rt_peg", rect=(0, 0, 3.5, 4.6)); mb.quad((-W, -.20, 0), (W, -.20, 0), (W, -.20, 1.40), (-W, -.20, 1.40), "@panel"); back_poster(mb, "poster_layaway", -.20, .76, tilt=1.2) if L < 2 else None; mb.box(-W + .02, W - .02, -.19, .185, 0, .10, "@kick", faces="yYZ")
    mb.box(-W, W, -.198, -.178, 1.18, 1.40, "@tag", bev=b, faces="xXyYZz"); front(mb, sub(small_uv("lanes_open"), 0, 0, 1, 1), "rt_labels", -.33, .33, -.1775, 1.187, 1.393)
    tiers = [(.115, .190, 0), (.36, .185, 14), (.58, .135, 16), (.79, .085, 18), (.985, .035, 20)]
    stock = [("battery_card", "bulbs_card", "cables_card"), ("candy_a", "gum_a", "candy_b"), ("gum_b", "candy_b", "gum_a"), ("candy_a", "gum_b", "candy_b"), ("mag_a", "mag_b", "mag_a", "mag_b")]
    for ti, (z, y1, tilt) in enumerate(tiers):
        y0 = -.18; dp = y1 - y0
        with mb.at((0, y1, z), (tilt, 0, 0)):                 # front edge at the origin, shelf rises to the back
            mb.box(-W + .023, W - .023, -dp, 0, -.012, 0, "@m_white", faces="yYZz"); mb.box(-W + .023, W - .023, 0, .012, -.016, .034, "@m_white", bev=.003 if L == 0 else 0, faces="yYzZ")
            if L < 2: [front(mb, small_uv("bagtag"), "rt_labels", x - .032, x + .032, .0125, -.012, .030) for k, x in enumerate((-.27, .02, .30))] if L == 0 else None
            if ti < 4:                                       # open cartons with rows of small packs
                x = -W + .035; i = 0
                while x < W - .15:
                    nm = stock[ti][i % 3]; w = .15 if ti else .125; u = small_uv(nm); h = .055 if ti else .165; i += 1; gap = r.random() < .18
                    if ti == 0:                               # hanging-card goods stand in a trough
                        for k in range(5 if L == 0 else 2 if L == 1 else 1):
                            if r.random() < .22 and L == 0: continue
                            y = -.03 - k * .055; mb.box(x, x + w * .92, y - .012, y, .002, h, "@m_white", faces="YxXZ", rects={"Y": u}, mats={"Y": "rt_labels"}) 
                    else:
                        d = min(dp - .02, .20); mb.box(x, x + w, -d, -.004, 0, .030, "@kraft", faces="xXyY" if L < 2 else "Y"); c = {"candy_a": "brown", "candy_b": "blue", "gum_a": "green", "gum_b": "pink"}[nm]; mb.quad((x + w - .002, -.006, .004), (x + .002, -.006, .004), (x + .002, -d + .002, .004), (x + w - .002, -d + .002, .004), "@m_dgray")
                        if L < 2: mb.box(x, x + w, -.006, -.002, .0, .036, "@" + c, faces="YyZ", rects={"Y": u}, mats={"Y": "rt_labels"})
                        m = 2; n = 6 if L == 0 else 1
                        for a in range(m):
                            left = r.randint(1, n) if not gap else 0
                            for k in range(left):
                                yy = -d + .01 + k * (d - .02) / n; hh = .034 + .004 * r.random(); x0 = x + .004 + a * w / m; dy = (d - .02) / n * (.82 if L == 0 else left); mb.box(x0, x0 + w / m - .008, yy, yy + dy, .004, hh, "@" + c, faces="YZxX" if L == 0 else "YZ", rects={"Z": u, "Y": u}, mats={"Z": "rt_labels", "Y": "rt_labels"})
                                if L: break
                    x += w + .012
            else:
                for i, nm in enumerate(stock[4]):
                    x = -.315 + i * .21; u = small_uv(nm)
                    for k in range(3 if L == 0 else 1):
                        if i == 2 and k == 0 and L == 0: continue
                        mb.quad((x + .09, -.010 - k * .012, .002), (x - .09, -.010 - k * .012, .002), (x - .09 + .004 * k, -.030 - k * .012, .185), (x + .09 + .004 * k, -.030 - k * .012, .185), "rt_labels", rect=u, two=True)
T["impulse_rack"] = lambda: publish("impulse_rack", lods(impulse), dist=(8, 18, 1e9), ao_len=.2, grime=.35, floor=.45, min_ao=.12)

def kiosk(mb):
    """Customer service island 5 x 4 m: laminate counters around a staff area, lit canopy sign on four posts. The staff gate is open at x 1.9..2.5, y 0.4..1.4."""
    L = mb.lod; b = .010 if L == 0 else 0; Z = 1.06; e = "@evergreen"; u0, u1, vm = strip_uv("flute")
    # counters: (x0, x1, y0, y1, sides that face shoppers)
    for x0, x1, y0, y1, out, inn in ((-2.5, 2.5, 1.4, 2.0, "YxX", "y"), (-2.5, 2.5, -2.0, -1.4, "yxX", "Y"), (-2.5, -1.9, -1.4, 1.4, "x", "X"), (1.9, 2.5, -1.4, .4, "XY", "x")):
        ins = lambda s, d: d if s in out else -.001 if (y0, y1) == (-1.4, 1.4) or (s in "yY" and s not in inn) else 0
        X0, X1, Y0, Y1 = x0 + (.07 if "x" in out else .03), x1 - (.07 if "X" in out else .03), y0 + (.07 if "y" in out else .03 if "y" in inn else 0), y1 - (.07 if "Y" in out else .03 if "Y" in inn else 0)
        mb.box(X0 + .03, X1 - .03, Y0 + (.03 if "y" in out + inn else 0), Y1 - (.03 if "Y" in out + inn else 0), 0, .12, "@kick", faces="xXyY"); mb.box(X0, X1, Y0, Y1, .12, Z - .045, "wood_laminate", faces=inn); mb.box(X0, X1, Y0, Y1, .12, Z - .045, e, faces=out)
        mb.box(x0, x1, y0, y1, Z - .045, Z, "wood_dark", bev=.010 if L == 0 else 0, faces="xXyYzZ")
        if L < 2:                                            # fluted panels, orange line, light under the counter edge
            for s in out:
                ax = s in "xX"; a0, a1 = (Y0, Y1) if ax else (X0, X1); n = max(1, round((a1 - a0) / .62)); w = (a1 - a0) / n
                yaw = {"Y": 0, "x": 90, "y": 180, "X": -90}[s]; off = {"Y": Y1, "y": -Y0, "x": -X0, "X": X1}[s]
                with mb.at(rot=(0, 0, yaw)):
                    q = lambda t: {"Y": t, "y": -t, "x": t, "X": -t}[s]; t0, t1 = sorted((q(a0), q(a1)))
                    for i in range(n): c = t0 + w * (i + .5); mb.box(c - w / 2 + .012, c + w / 2 - .012, off, off + .012, .17, Z - .155, e, bev=.004 if L == 0 else 0, faces="xXYzZ")
                    mb.box(t0, t1, off, off + .014, Z - .135, Z - .100, "@tag", faces="YzZ"); mb.box(t0 + .02, t1 - .02, off + .004, off + .018, Z - .062, Z - .047, "lamp_tube", faces="Yz"); mb.box(t0, t1, off, off + .010, .12, .155, "@metal:dsteel", faces="YZ")
    if L < 2:                                                # staff side: shelves with returned goods, cable tray
        mb.box(-2.30, 2.30, -1.425, -1.42, .20, .95, "@soot", faces="Y"); mb.box(-1.87, 1.7, 1.415, 1.425, .20, .95, "@soot", faces="y")
        for z in (.38, .68): mb.box(-1.87, 1.7, 1.26, 1.42, z, z + .018, "wood_laminate", faces="yZz"); mb.box(-1.87, 1.85, -1.42, -1.26, z, z + .018, "wood_laminate", faces="YZz")
        r = random.Random(3); names = [n for n in PK if au.cell(n)["kind"] in ("box", "blister") and au.cell(n)["size_m"][1] < .26 and au.cell(n)["size_m"][0] < .24]
        for side in (1, -1):
            for z in (.398, .698):
                x = -1.8
                while x < 1.55:
                    p = r.choice(names); w, h, d = au.cell(p)["size_m"]
                    if r.random() < .55 and L == 0:
                        with mb.at((x + w / 2, side * 1.34, z), (0, 0, (180 if side > 0 else 0) + r.gauss(0, 14))): goods(mb, p, True)
                    x += w + r.uniform(.03, .30)
    # posts, canopy, lit signs
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 2.2, sy * 1.7; mb.box(x - .05, x + .05, y - .05, y + .05, Z, 2.72, "@m_white", bev=.008 if L == 0 else 0, faces="xXyY"); mb.box(x - .075, x + .075, y - .075, y + .075, Z, Z + .03, "@metal:dsteel", bev=.004 if L == 0 else 0, faces="xXyYZ") if L < 2 else None
    H0, H1 = 2.72, 3.40; X, Y = 2.5, 2.0; t = .10
    mb.box(-X, X, -Y, Y, H0, H1, e, bev=.02 if L == 0 else 0, faces="xXyY")
    for z, n in ((H0, -1), (H1, 1)): [mb.quad(*((q if n > 0 else q[::-1])), e) for q in ([(X, Y, z), (-X, Y, z), (-X, Y - t, z), (X, Y - t, z)], [(X, -Y + t, z), (-X, -Y + t, z), (-X, -Y, z), (X, -Y, z)], [(X, Y - t, z), (X - t, Y - t, z), (X - t, -Y + t, z), (X, -Y + t, z)], [(-X + t, Y - t, z), (-X, Y - t, z), (-X, -Y + t, z), (-X + t, -Y + t, z)])]
    x, y = X - t, Y - t; [mb.quad(*q, "@m_white") for q in ([(x, y, H1), (-x, y, H1), (-x, y, H0), (x, y, H0)], [(-x, -y, H1), (x, -y, H1), (x, -y, H0), (-x, -y, H0)], [(x, -y, H1), (x, y, H1), (x, y, H0), (x, -y, H0)], [(-x, y, H1), (-x, -y, H1), (-x, -y, H0), (-x, y, H0)])]
    for z in (H0 + .012, H1 - .012) if L < 2 else (): mb.box(-X - .004, X + .004, -Y - .004, Y + .004, z - .016, z + .016, "@tag", faces="xXyY")
    q = au.sign("service_counter"); g = au.sign("logo_sign")
    for k in (0, 180):
        with mb.at(rot=(0, 0, k)): front(mb, q, "sign_lit", -1.45, 1.45, Y + .003, H0 + .05, H0 + .63)
    for k in (90, -90):
        with mb.at(rot=(0, 0, k)): front(mb, g, "rt_logo_lit", -1.2, 1.2, X + .003, H0 + .04, H0 + .64)
    for bx in (-1.3, 1.3):                                   # light boxes under a slim grid; the map puts its lights here
        for by in (-.9, .9): mb.box(bx - .8, bx + .8, by - .15, by + .15, H0 + .08, H0 + .15, "@m_white", faces="xXyYZ"); mb.quad((bx - .79, by - .14, H0 + .081), (bx - .79, by + .14, H0 + .081), (bx + .79, by + .14, H0 + .081), (bx + .79, by - .14, H0 + .081), "lamp_tube")
    if L < 2:
        for bx in (-2.1, -1.3, 0, 1.3, 2.1): mb.box(bx - .02, bx + .02, -y, y, H0 + .15, H0 + .19, "@m_white", faces="xXzZ")
        for by in (-.9, .9): mb.box(-x, x, by - .02, by + .02, H0 + .15, H0 + .19, "@m_white", faces="yYzZ")
    # the buy station: two touch screens in the middle of the front, more work places around
    for bx, by, yaw, kind in ((0, 1.72, 0, "touch"), (-.62, 1.72, 6, "touch"), (1.45, 1.66, 180, "till"), (-1.75, 1.66, 180, "till"), (-1.0, -1.66, 0, "till"), (.8, -1.72, 180, "touch"), (-2.22, .2, 90, "touch")):
        with mb.at((bx, by, Z), (0, 0, yaw)):
            if kind == "till": register(mb, 0); continue
            mb.box(-.13, .13, -.10, .12, 0, .016, "@charcoal", bev=.006 if L == 0 else 0, faces="xXyYZ"); mb.box(-.03, .03, -.05, -.02, .016, .20, "@charcoal", faces="xXyY")
            with mb.at((0, .0, .215), (-28, 0, 0)): mb.box(-.215, .215, -.026, 0, -.145, .145, "@black", bev=.007 if L == 0 else 0); mb.quad((.198, .0008, -.128), (-.198, .0008, -.128), (-.198, .0008, .128), (.198, .0008, .128), "screen_kiosk", rect=(0, 0, 1, 1)); mb.quad((-.18, -.0268, -.11), (.18, -.0268, -.11), (.18, -.0268, .11), (-.18, -.0268, .11), "rt_trim", rect=part_uv("monitor_back"))
    if L < 2:                                                # small things
        for bx, by, yaw, nm, w in ((.62, 1.74, -8, "kiosk_rules", .30), (-1.22, 1.78, 10, "kiosk_menu", .33), (.1, -1.78, 176, "kiosk_rules", .30)):
            h = small_m(nm, w)[1]
            with mb.at((bx, by, Z), (0, 0, yaw)), mb.at(rot=(-14, 0, 0)): mb.box(-w / 2 - .008, w / 2 + .008, -.008, 0, 0, h + .016, "@m_white", bev=.002, faces="xXyYZ"); front(mb, small_uv(nm), "rt_labels", -w / 2, w / 2, .0008, .008, h + .008)
        with mb.at((.34, 1.86, Z)): mb.rev([(.042, 0), (.042, .008), (.038, .014), (.030, .030), (.012, .042), (0, .044)], "@metal:brass", 14, smooth=60); mb.cyl((0, 0, .042), (0, 0, .054), .006, "@metal:steel", 7)      # counter bell
        r = random.Random(5)
        for i in range(7 if L == 0 else 3): onto(mb, au.sign("flyer_" + "abcd"[i % 4]), "sign_mask", (r.uniform(.8, 1.2), r.uniform(1.62, 1.86), Z + .0012 + i * .0006), .20, .26, r.uniform(-50, 50))
        onto(mb, small_uv("receipt_long"), "rt_labels", (-.30, 1.62, Z + .001), .055, .29, 70); onto(mb, au.sign("receipt"), "sign_mask", (2.2, -.4, Z + .001), .07, .28, 20)
        bag(mb, 2.2, -1.0, Z, 80, seed=4); bag(mb, -2.2, -.7, Z, 100, seed=6)
        for nm, bx, by, yaw, lay in ((pick("blendetta"), 2.18, -.05, 60, 0), (pick("snap"), -2.2, -1.2, 110, 0), (pick("wander"), -.2, -1.62, 195, 1), (pick("pardon"), 1.75, -1.74, 200, 0), (pick("thread"), -2.18, .95, 80, 1)):
            c = au.cell(nm); w_, h_, d_ = c["size_m"]; d_ = d_ or w_
            with mb.at((bx, by, Z + (d_ / 2 if lay else 0)), (0, 0, yaw)), mb.at((0, 0, 0), (-90 if lay else 0, 0, 0)), mb.at((0, 0, -h_ / 2 if lay else 0)): goods(mb, nm, True)
        for cx, cy, a in ((-.9, .75, 30), (.9, .55, 200)):     # stools
            with mb.at((cx, cy, 0), (0, 0, a)):
                mb.cyl((0, 0, .02), (0, 0, .62), .022, "@metal:steel", 9, lo=5, caps=(False, False)); mb.cyl((0, 0, .62), (0, 0, .69), .18, "@m_black", 18, bev=.018, lo=8); mb.tube([(.20 * math.cos(q_), .20 * math.sin(q_), .24) for q_ in [i * math.tau / 16 for i in range(16)]], .009, "@metal:steel", 6, closed=True); [mb.tube([(0, 0, .08), (.24 * math.cos(q_), .24 * math.sin(q_), .03)], .013, "@metal:dsteel", 6) for q_ in [i * math.tau / 5 for i in range(5)]]
        with mb.at((1.35, -.95, 0), (0, 0, 12)): mb.box(-.19, .19, -.14, .14, 0, .42, "@m_dgray", bev=.012, faces="xXyY", warp=lambda p: (p[0] * (1 + .10 * p[2] / .42), p[1] * (1 + .10 * p[2] / .42), p[2])); mb.quad((.19, .13, .36), (-.19, .13, .36), (-.19, -.13, .36), (.19, -.13, .36), "@paper:m_white")
T["kiosk_service"] = lambda: publish("kiosk_service", lods(kiosk), dist=(16, 36, 1e9), ao_len=.45, grime=.35, floor=.45, margin=.03)
if __name__ == "__main__": run(T)
