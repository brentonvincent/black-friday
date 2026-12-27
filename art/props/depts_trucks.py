"""Big vehicles: delivery_truck (box truck of "Almost There Parcel Delivery"), armored_truck (the Liquidators' stolen cash transporter).
blender -b --factory-startup -P art/props/depts_trucks.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_cars import *
PAINT, FR, DK, K = "dp_paint_car", "@metal:dsteel", "@m_dgray", "@m_black"

# ------------------------------------------------------------------------------------------------ box truck
CAB = dict(xf=3.55, xr=1.80, w=1.075, cf=2.95, cr=2.10, nf=3.6, nr=12.0, prof=[(0, .06), (.03, .03), (.09, .015), (.25, .005), (.5, 0), (.86, .004), (.95, .010), (.985, .018), (1, .024)], fprof=[(0, .10), (.05, .04), (.15, .01), (.35, 0), (.60, .02), (.80, .05), (.92, .08), (1, .12)], rprof=[(0, .02), (.5, 0), (1, 0)], zb=[(3.6, .50), (3.2, .47), (1.8, .47)], under=.02, tub=.62, track=.90, bar=.004,
            zt=[(3.55, 1.20), (3.40, 1.27), (3.15, 1.34), (2.8, 1.39), (1.8, 1.41)], cz=[(3.42, 0), (3.3, .010), (3.0, .03), (2.0, .03)], cab0=(3.325, 1.83, 1.035, 2.70, 2.10, 3.2, 12), cab1=(2.86, 1.83, .965, 2.40, 2.10, 3.4, 12), cab2=(2.72, 1.90, .84, 2.35, 2.10, 3.4, 12), ze=[(2.86, 2.175), (2.5, 2.225), (1.83, 2.225)], zr=[(2.72, 2.225), (2.45, 2.275), (1.9, 2.275)], crown=.055, bulge=.012, cedge=.90, wheels=((2.62, .42),), ra=.475, flare=.014)
def cab_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; lamp = c.P([n(.62, .800), n(.90, .800), sd(3.23, .820), sd(3.19, .985), n(.88, .985), n(.62, .985)], [.02, .03, .03, .04, .04, .02]); q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_b"), trim=1, far=1)]
    if c.L < 3: q += [dict(p=c.P([n(0, .800), n(.53, .800), n(.53, .985), n(0, .985)], [0, .03, .03, 0]), mat="dp_trim_wet", inset=.03, uv=cellr("tr_grille", .5, .05, 1, .95), trim=1), dict(p=c.P([n(0, .47), n(.86, .47), sd(3.18, .50), sd(3.18, .70), n(.86, .705), n(0, .705)], [0, .01, .02, .05, .03, 0]), mat=DK, inset=-.018, skirt=DK)]
    return q
def cab_win(c):
    a, x = c.sh.cabt, c.sh.cab; return [(c.P([a(0, .06), a(.225, .06), a(.225, .86), a(0, .87)], [0, .06, .08, 0]), 1), (c.P([a(.265, .07), a(.268, .84), x(2.00, .86), x(1.985, .06)], [.04, .05, .04, .04]), 1)]
def cab_gaps(c): sh = c.sh; sd = sh.side; n = sh.nose; B = lambda x: float(sh.zt(x)) - .004; return [[sd(3.115, .80), sd(3.11, 1.0), sd(3.03, 1.12), sd(3.02, B(3.02))], [sd(1.93, .56), sd(1.93, B(1.93))], [sd(2.10, .56), sd(1.93, .56)], [n(.55, 1.03), n(.3, 1.05), n(0, 1.055)], [n(.55, 1.03), n(.9, 1.02), sd(3.19, 1.02)]]
def cab_cgaps(c): a, x = c.sh.cabt, c.sh.cab; return [[a(.250, .0), a(.253, .50), a(.256, .88), a(.262, .905), x(2.3, .915), x(1.98, .915), x(1.94, .90), x(1.93, .82), x(1.93, 0)]]
CAB_SP = dict(low=cab_low, win=cab_win, gaps=cab_gaps, cgaps=cab_cgaps, cbands=lambda c: [([c.sh.cabt(0, .012), c.sh.cabt(.12, .012), c.sh.cabt(.215, .012)], .05, K)], tub=(3.2, 1.90), dash=2.78, dashz=1.44, seats=[(2.26, .52, .74, dict(h=.62)), (2.26, -.52, .74, dict(h=.62))])
def box_frame(mb, L):
    """Cargo box: aluminum frame, painted panels, roll-up door."""
    AL = "@metal:alu"; x0, x1, y, z0, z1 = -3.60, 1.70, 1.20, .98, 3.20; b = .012 if L == 0 else 0
    if L > 1:
        mb.box(x0, x1, -y, y, z0, z1, PAINT, faces="xXyYzZ", mats={"z": K}); [mb.quad((sg * -x_ if 0 else x_, 0, 0), (x_, 0, 0), (x_, 0, 0), (x_, 0, 0), PAINT) for x_ in () for sg in ()]
        mb.quad((x0 - .004, 1.06, z0 + .06), (x0 - .004, -1.06, z0 + .06), (x0 - .004, -1.06, z1 - .16), (x0 - .004, 1.06, z1 - .16), PAINT)
        for sg in (1, -1): mb.quad((-.95 + sg * 2.12, sg * (y + .006), 1.13), (-.95 - sg * 2.12, sg * (y + .006), 1.13), (-.95 - sg * 2.12, sg * (y + .006), 2.983), (-.95 + sg * 2.12, sg * (y + .006), 2.983), "lot_mask", rect=au.lot("courier_side"))
        mb.box(-3.4, 1.72, -.44, .44, .60, .985, K, faces="xXyYz"); mb.box(x0 + .02, x0 + .14, -1.10, 1.10, .74, .90, K, faces="xyYzZ"); lm, LR, _ = pic("lp_tail_a"); mb.quad((x0 + .018, 1.08, .76), (x0 + .018, .74, .76), (x0 + .018, .74, .88), (x0 + .018, 1.08, .88), lm, rect=LR); mb.quad((x0 + .018, -.74, .76), (x0 + .018, -1.08, .76), (x0 + .018, -1.08, .88), (x0 + .018, -.74, .88), lm, rect=LR)
        with mb.at((x0 - .008, 0, 0), (0, 0, 90)): mb.quad((.95, 0, 1.75), (-.95, 0, 1.75), (-.95, 0, 2.70), (.95, 0, 2.70), "lot_mask", rect=au.lot("courier_back"))
        return
    e = .012
    def side():
        mb.quad((x1 - .03, y - e, z0 + .10), (x0 + .04, y - e, z0 + .10), (x0 + .04, y - e, z1 - .08), (x1 - .03, y - e, z1 - .08), PAINT, div=2 if L == 0 else 1)
        mb.box(x0, x1, y - .05, y, z0, z0 + .11, AL, faces="xXyYZz", bev=b); mb.box(x0, x1, y - .05, y, z1 - .085, z1 - .012, AL, faces="xXyYZ", bev=b)
        for xa, xb in ((x0, x0 + .07), (x1 - .07, x1)): mb.box(xa, xb, y - .06, y + .001, z0 + .10, z1 - .08, AL, faces="xXY", bev=b)
        if L == 0:
            for x in np.linspace(x0 + .07, x1 - .07, 10)[1:-1]: mb.box(x - .022, x + .022, y - e, y - e + .005, z0 + .11, z1 - .085, PAINT, faces="xXY")
        mb.quad((-.95 + 2.12, y - e + .0065, 1.13), (-.95 - 2.12, y - e + .0065, 1.13), (-.95 - 2.12, y - e + .0065, 1.13 + 1.853), (-.95 + 2.12, y - e + .0065, 1.13 + 1.853), "lot_mask", rect=au.lot("courier_side"))
        m, R, _ = pic("lp_side"); [mb.quad((x + .05, y + .002, z0 + .04), (x - .05, y + .002, z0 + .04), (x - .05, y + .002, z0 + .07), (x + .05, y + .002, z0 + .07), m, rect=sub(R, *q)) for x, q in ((1.5, (.02, .1, .48, .9)), (-3.45, (.52, .1, .98, .9)))]
    side()
    with mb.mat(Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((-(x0 + x1), 0, 0))): 
        with mb.mat(Matrix.Translation((0, 0, 0))): side_r = True; mb_flip = None
        # other side: same panel turned by half a turn; its small lamps swap ends, so amber and red are placed again below
        side()
    mb.quad((x0 + .004, -y + .02, z1 - .017), (x1 - .004, -y + .02, z1 - .017), (x1 - .004, y - .02, z1 - .017), (x0 + .004, y - .02, z1 - .017), PAINT, div=2 if L == 0 else 1); mb.quad((x1 - .002, -y + .05, z0), (x1 - .002, y - .05, z0), (x1 - .002, y - .05, z1 - .05), (x1 - .002, -y + .05, z1 - .05), PAINT); mb.box(x1 - .05, x1, -y + .04, y - .04, z1 - .085, z1 - .012, AL, faces="XZz", bev=b); mb.quad((x0, y, z0 + .004), (x1, y, z0 + .004), (x1, -y, z0 + .004), (x0, -y, z0 + .004), K)
    # rear frame, roll-up door
    mb.box(x0, x0 + .06, -y + .04, y - .04, z1 - .20, z1 - .012, AL, faces="xZz", bev=b); mb.box(x0, x0 + .06, -y + .04, y - .04, z0, z0 + .09, AL, faces="xZz", bev=b); mirrored(mb, lambda: mb.box(x0, x0 + .06, 1.06, y - .061, z0 + .08, z1 - .19, AL, faces="xyY", bev=b)); mb.box(x0 + .004, x0 + .06, -1.06, 1.06, z0 + .085, z0 + .105, K, faces="xZ"); d0, d1 = z0 + .10, z1 - .20; n = 9
    for i in range(n if L == 0 else 1): za, zb = d0 + (d1 - d0) * i / (n if L == 0 else 1), d0 + (d1 - d0) * (i + 1) / (n if L == 0 else 1); mb.box(x0 + .035, x0 + .06, -1.06, 1.06, za, zb - (.004 if L == 0 else 0), PAINT, faces="xzZ", bev=.005 if L == 0 else 0)
    mb.quad((x0 + .058, 1.06, d0), (x0 + .058, -1.06, d0), (x0 + .058, -1.06, d1), (x0 + .058, 1.06, d1), K)
    with mb.at((x0 + .0335, 0, 0), (0, 0, 90)): mb.quad((.95, 0, 1.75), (-.95, 0, 1.75), (-.95, 0, 2.70), (.95, 0, 2.70), "lot_mask", rect=au.lot("courier_back")); front(mb, "lp_plate_d", .72, .90, .045, w=.305) if 0 else None
    if L == 0: mb.box(x0 + .012, x0 + .035, -.05, .05, 1.14, 1.36, "@metal:zinc", bev=.004); mb.tube(bend([(x0 + .012, -.03, 1.20), (x0 - .012, -.03, 1.20), (x0 - .012, -.03, 1.30), (x0 + .012, -.03, 1.30)], .01, 2), .007, "@metal:steel", 6); mb.tube([(x0 + .03, .30, 1.12), (x0 + .02, .31, .98), (x0 + .015, .30, .86)], .012, "@cloth:black", 4)
    m, R, _ = pic("tr_marker")
    for yy, x, sg, q in [(v, x0 - .002, -1, (0, 0, .333, 1)) for v in (-.16, 0, .16, -1.02, 1.02)] + [(v, x1 + .002, 1, (.334, 0, .666, 1)) for v in (-.16, 0, .16, -1.02, 1.02)]:
        with mb.at((x, yy, z1 - .105), (0, 0, -90 * sg)): mb.quad((.045, 0, 0), (-.045, 0, 0), (-.045, 0, .035), (.045, 0, .035), "dp_trim_wet", rect=sub(R, *q))
def chassis(mb, L, xw, r, x0, x1, dual=True, gauge=.42, W=.24, track=.95, style="b"):
    """Ladder frame, rear axle with twin wheels, tank, mud flaps."""
    if L < 2:
        for sg in (-1, 1): mb.box(x0, x1, sg * gauge - .035, sg * gauge + .035, .66, .86, "@m_black", faces="xXyYz")
        mb.cyl((xw, -track + .1, r), (xw, track - .1, r), .055, FR, 8, caps=(False, False)); mb.rev([(0, -.19), (.12, -.15), (.18, 0), (.12, .15), (0, .19)], FR, 10) if False else None
        with mb.at((xw, 0, r), (90, 0, 0)): mb.rev([(.05, -.20), (.13, -.14), (.17, 0), (.13, .14), (.05, .20)], FR, 10, smooth=60)
        mb.cyl((xw, 0, r + .02), (x1 - .4, 0, .70), .04, FR, 7, caps=(False, False))
        for sg in (-1, 1): mb.quad((xw - r - .16, sg * track + .15, .20), (xw - r - .16, sg * track - .37, .20), (xw - r - .13, sg * track - .37, .95), (xw - r - .13, sg * track + .15, .95), "@black", two=True)
    if L < 3:
        for sg in (1, -1):
            with mb.at((xw, sg * track, r), (0, 0, 0 if sg > 0 else 180)):
                with mb.at((0, 0, 0), (0, 25 * sg, 0)): wheel(mb, style, r, W, back=not (dual and L == 0))
                if dual and L == 0:
                    with mb.at((0, -W - .03, 0)): mb.lod = 1; wheel(mb, style, r, W, back=True); mb.lod = 0
    else:
        for sg in (1, -1):
            with mb.at((xw, sg * track, r), (0, 0, 0 if sg > 0 else 180)): wheel(mb, style, r, W, back=True)
def delivery_truck(mb):
    c = Car(mb, Shell(**CAB), CAB_SP); L = c.L; sh = c.sh; c.shellpart(); c.inside(); c.wheels(.24, "b", back=True); small(c, (2.86, 1.00, 1.62, 1.45), [(2.05, 1.18)], ((.585, 0),), "lp_plate_d", ((.02, .20), (-.18, -.012))); box_frame(mb, L); chassis(mb, L, -2.05, .42, -3.45, 2.9)
    if L < 3:                                                # firm name on the doors
        nu, nv = ((9, 6), (5, 3), (2, 2))[L]; R = au.lot("courier_door")          # follows the curve of the door
        for sg in (1, -1): mb.grid(nu, nv, lambda u, v: (lambda p: (p.x, p.y * sg, p.z))(c.on(sh.lowf, c.bl, sh.side(2.72 - .54 * u if sg > 0 else 2.18 + .54 * u, .94 + .405 * v), (.003, .008, .016)[L])[0]), "lot_mask", rect=R, smooth=90)
    if L < 2:
        m, R, _ = pic("lp_tail_a")
        for sg in (1, -1):                                   # rear lamps under the door, step bumper
            with mb.at((-3.615, sg * .86, .80), (0, 0, 90)): mb.quad((.21, 0, 0), (-.21, 0, 0), (-.21, 0, .15), (.21, 0, .15), m, rect=R if sg > 0 else flipu(R))
        mb.box(-3.61, -3.52, -1.10, 1.10, .78, .97, K, faces="xzyY"); mb.box(-3.66, -3.44, -1.02, 1.02, .46, .56, DK, bev=.02 if L == 0 else 0); [mb.box(-3.56, -3.46, s * .60 - .04, s * .60 + .04, .55, .80, K, faces="xXyY") for s in (-1, 1)]
        with mb.at((-3.6605, 0, 0), (0, 0, 90)): front(mb, "lp_plate_d", 0, .60, .04, w=.305); front(mb, "dc_reflect", 0, .475, .001, w=2.0, h=.06)
        def guard():
            for z in (.52, .74): mb.box(-1.45, 1.30, 1.10, 1.13, z, z + .10, "@metal:alu", faces="xXyYzZ", bev=.004 if L == 0 else 0)
            for x in (-1.3, -.1, 1.15): mb.box(x - .03, x + .03, 1.05, 1.10, .50, .98, "@metal:zinc", faces="xXyY")
        mirrored(mb, guard); mb.cyl((-.35, .72, .60), (.75, .72, .60), .24, "@metal:alu", 16, bev=.02); [mb.cyl((x - .02, .72, .60), (x + .02, .72, .60), .245, K, 16, caps=(False, False)) for x in (-.1, .5)]; mb.box(.1, 1.0, -.95, -.55, .42, .82, "@metal:dzinc", bev=.01 if L == 0 else 0)
        mb.box(1.70, 1.82, -.9, .9, .85, 1.0, K, faces="xXzZ")

# ------------------------------------------------------------------------------------------------ armored truck
ARM, RUST = "dp_paint_graphite", "dp_paint_rust"
def plate3(mb, P, n, mat=ARM, t=0.0, bolts=0, inset=.05):
    """Flat armor plate given by its corners, with bolt heads along the edge."""
    mb.poly(P, n, mat)
    if bolts and mb.lod == 0:
        q = [Vector(p) for p in P]; c = sum(q, Vector()) / len(q); nn = Vector(n).normalized()
        for a, b in zip(q, q[1:] + q[:1]):
            L = (b - a).length; k = max(1, int(L / bolts)); d = (b - a) / L; m = nn.cross(d); m = m if m.dot(c - a) > 0 else -m
            for i in range(k): p = a + d * (L * (i + .5) / k) + m * inset; mb.cyl(p, p + nn * .012, .015, ARM, 6, caps=(False, True))
def window(mb, c, n, up, w, h, glass="dp_glass_dark", port=True, fr=.055):
    """Armored window: thick frame, slab of dark glass, gun port below."""
    n = Vector(n).normalized(); up = Vector(up).normalized(); u = up.cross(n); M = Matrix(((u.x, n.x, up.x, c[0]), (u.y, n.y, up.y, c[1]), (u.z, n.z, up.z, c[2]), (0, 0, 0, 1)))
    with mb.mat(M):
        if mb.lod < 2:
            for a, b, z0, z1 in ((-w / 2 - fr, w / 2 + fr, h / 2, h / 2 + fr), (-w / 2 - fr, w / 2 + fr, -h / 2 - fr, -h / 2), (-w / 2 - fr, -w / 2, -h / 2, h / 2), (w / 2, w / 2 + fr, -h / 2, h / 2)): mb.box(a, b, -.01, .035, z0, z1, "@wet:charcoal", bev=.008 if mb.lod == 0 else 0, faces="xXYzZ")
        mb.quad((w / 2, .014, -h / 2), (-w / 2, .014, -h / 2), (-w / 2, .014, h / 2), (w / 2, .014, h / 2), glass)
        if mb.lod == 0:
            ring_screws(mb, [((s * (w / 2 + fr / 2), .035, z), (0, 1, 0)) for s in (-1, 1) for z in (-h / 2 - fr / 2, 0, h / 2 + fr / 2)], .010, "@metal:dsteel")
            if port: mb.cyl((0, -.01, -h / 2 - .17), (0, .030, -h / 2 - .17), .062, "@wet:charcoal", 14, bev=.006); mb.cyl((0, .030, -h / 2 - .17), (0, .034, -h / 2 - .17), .034, K, 10, caps=(False, True)); mb.box(-.05, .05, .030, .042, -h / 2 - .135, -h / 2 - .125, "@metal:dsteel")
def armored_truck(mb):
    L = min(mb.lod, 3); mb.dirt = .30; ARC_ = [(math.cos(a), math.sin(a)) for a in np.linspace(math.pi, 0, (13, 9, 5, 4)[L])]; xa, xb, B = -3.02, .98, 0; YS, ZS = [(1.10, .66), (1.215, .80), (1.215, 2.22), (1.04, 2.58), (0, 2.63)], None; wf, wr, r, ra = 2.12, -1.95, .50, .58
    def half():
        # body: side plate with the wheel cut-out, bevels, roof
        arch = [(wr + ra * a, 1.215, r + ra * b) for a, b in ARC_ if r + ra * b >= .80]; side = [(xa + .06, 1.215, .80), (wr - math.sqrt(max(ra * ra - (.80 - r) ** 2, 0)), 1.215, .80)] + arch + [(wr + math.sqrt(max(ra * ra - (.80 - r) ** 2, 0)), 1.215, .80), (xb, 1.215, .80), (xb, 1.215, 2.22), (xa + .06, 1.215, 2.22)]
        plate3(mb, side, (0, 1, 0)); plate3(mb, [(xa + .06, 1.215, 2.22), (xb, 1.215, 2.22), (xb, 1.04, 2.58), (xa + .06, 1.04, 2.58)], (0, .9, .45), bolts=.42); mb.poly([(xa + .06, 0, 2.63), (xa + .06, 1.04, 2.58), (xb, 1.04, 2.58), (xb, 0, 2.63)], (0, .05, 1), ARM)
        mb.poly([(xa, 0, .74), (xa, 1.10, .74), (xa + .02, 1.14, .84), (xa + .02, 1.14, 2.20), (xa + .02, .99, 2.52), (xa, 0, 2.56)], (-1, 0, 0), ARM); mb.poly([(xa, 1.14, .84), (xa + .06, 1.215, .80), (xa + .06, 1.215, 2.22), (xa, 1.14, 2.20)], (-1, 1, 0), ARM); mb.poly([(xa, 1.14, 2.20), (xa + .06, 1.215, 2.22), (xa + .06, 1.04, 2.58), (xa, .99, 2.52)], (-1, .8, .4), ARM); mb.poly([(xa, .99, 2.52), (xa + .06, 1.04, 2.58), (xa + .06, 0, 2.63), (xa, 0, 2.56)], (-1, 0, 1), ARM)
        # cab: side, windshield, roof slope, hood, nose
        arch = [(wf + ra * a, 1.12, r + ra * b) for a, b in ARC_ if r + ra * b >= .70]; k = math.sqrt(ra * ra - (.70 - r) ** 2); mb.poly([(xb, 1.12, .70), (wf - k, 1.12, .70)] + arch + [(wf + k, 1.12, .70), (2.92, 1.12 if 0 else 1.05, .70), (2.98, 1.02, 1.36), (2.05, 1.12, 1.62), (1.98, 1.12, 1.66), (xb, 1.12, 1.66)], (0, 1, 0), ARM)
        mb.poly([(xb, 1.12, 1.66), (1.98, 1.12, 1.66), (1.42, 1.00, 2.40), (xb, 1.00, 2.40)], (0, 1, .16), ARM); mb.poly([(xb, 1.215, .80), (xb, 1.215, 2.22), (xb, 1.04, 2.58), (xb, 0, 2.63), (xb, 0, 2.30), (xb, .98, 2.30), (xb, 1.10, 1.66), (xb, 1.10, .70)], (1, 0, 0), ARM)
        mb.poly([(1.98, 1.12, 1.66), (1.98, 0, 1.66), (1.42, 0, 2.44), (1.42, 1.00, 2.40)], (1, 0, .7), ARM); mb.poly([(1.42, 0, 2.44), (xb, 0, 2.46), (xb, 1.00, 2.40), (1.42, 1.00, 2.40)], (0, 0, 1), ARM)
        mb.poly([(1.98, 1.12, 1.66), (2.05, 1.12, 1.62), (2.98, 1.02, 1.36 + .06), (2.98, 0, 1.46), (1.98, 0, 1.68)], (.2, 0, 1), ARM); mb.poly([(2.98, 1.02, 1.42), (2.98, 1.02, .70), (2.98, 0, .70), (2.98, 0, 1.46)], (1, 0, 0), ARM); mb.poly([(2.05, 1.12, 1.62), (2.98, 1.02, 1.36), (2.98, 1.02, 1.42)], (0, 1, .1), ARM)
        mb.poly([(2.92, 1.05, .70), (2.98, 1.02, .70), (2.98, 1.02, 1.36)], (1, 1, 0), ARM)
        e, g = math.sqrt(ra * ra - (.80 - r) ** 2), math.sqrt(ra * ra - (.70 - r) ** 2)                                    # underside between the floor and the armor plates
        for p, q in ((xa + .06, wr - e), (wr + e, xb)): mb.quad((p, 1.215, .80), (q, 1.215, .80), (q, 1.03, .73), (p, 1.03, .73), K)
        for p, q in ((xb, wf - g), (wf + g, 2.95)): mb.quad((p, 1.12 if p < 2 else 1.06, .70), (q, 1.12 if q < 2 else 1.03, .70), (q, .98, .695), (p, .98, .695), K)
        if L < 3:                                            # wheel houses, fenders with black edge
            for xw, yy, zlo in ((wf, 1.12, .70), (wr, 1.215, .80)):
                P = [(xw + ra * a, r + ra * b) for a, b in ARC_ if r + ra * b >= zlo - .12]
                for (xq, zq), (x2, z2) in zip(P, P[1:]): mb.quad((xq, .62, zq), (xq, yy, zq), (x2, yy, z2), (x2, .62, z2), K)
                mb.poly([(xw + ra * a, .62, r + ra * b) for a, b in ARC_], (0, 1, 0), K)
                if L < 2:
                    Q = [((xw + (ra + .01) * a, r + (ra + .01) * b), (xw + (ra + .10) * a, r + (ra + .10) * b)) for a, b in ARC_ if r + ra * b >= zlo - .06]
                    for ((a0, b0), (a1, b1)), ((c0, d0), (c1, d1)) in zip(Q, Q[1:]): mb.quad((a0, yy + .06, b0), (a1, yy + .045, b1), (c1, yy + .045, d1), (c0, yy + .06, d0), "@black") if False else (mb.add([(a0, yy + .07, b0), (a1, yy + .055, b1), (c1, yy + .055, d1), (c0, yy + .07, d0), (a1, yy - .01, b1), (c1, yy - .01, d1), (a0, yy - .01, b0), (c0, yy - .01, d0)], [(0, 1, 2, 3), (1, 4, 5, 2), (6, 0, 3, 7)], [[(0, 0)] * 4] * 3, "@black", 30))
        if L < 3:
            window(mb, (1.30, 1.068, 2.02), (0, 1, .162), (0, -.162, 1), .50, .32); window(mb, (1.705, .50, 2.045), (.78, 0, .56), (-.56, 0, .78), .74, .44, port=False)
            for x in (-.15, -1.35, -2.45): window(mb, (x, 1.215, 1.90), (0, 1, 0), (0, 0, 1), .36, .17)
        if L == 2: mb.box(1.74, 1.80, 1.08, 1.42, 1.78, 2.04, K); mb.quad((1.738, 1.405, 1.80), (1.738, 1.215, 1.80), (1.738, 1.215, 2.02), (1.738, 1.405, 2.02), "dp_mirror"); mb.box(.06, .78, 1.215, 1.243, .92, 2.16, ARM, faces="xXYzZ"); window(mb, (.42, 1.243, 1.86), (0, 1, 0), (0, 0, 1), .34, .24); mb.box(.10, 1.30, 1.05, 1.30, .56, .62, "dp_tread", faces="xXYzZ"); mb.box(1.08, 1.68, 1.12, 1.132, 1.15, 1.58, ARM, faces="xXYzZ")
        if L < 2:
            b = .008 if L == 0 else 0; mb.box(.06, .78, 1.215, 1.243, .92, 2.16, ARM, faces="xXYzZ", bev=.012 if L == 0 else 0); [mb.box(.76, .84, 1.225, 1.262, z - .07, z + .07, "@wet:charcoal", bev=b) for z in (1.10, 1.95)]; mb.box(.12, .16, 1.243, 1.29, 1.42, 1.64, "@metal:steel", bev=b)   # guard's door
            window(mb, (.42, 1.243, 1.86), (0, 1, 0), (0, 0, 1), .34, .24)
            for z0 in (.86,): mb.box(-1.20, .02, 1.215, 1.232, z0, z0 + .30, ARM, faces="xXYzZ", bev=.006 if L == 0 else 0); mb.box(-2.98, -2.62, 1.215, 1.232, z0, z0 + .30, ARM, faces="xXYzZ", bev=.006 if L == 0 else 0)
            m, R, _ = pic("tr_louver", wet=True); mb.quad((-.35, 1.2335, .90), (-.85, 1.2335, .90), (-.85, 1.2335, 1.13), (-.35, 1.2335, 1.13), m, rect=R); mb.box(.10, 1.30, 1.05, 1.30, .56, .62, "dp_tread", bev=b); [mb.box(x - .02, x + .02, 1.06, 1.12, .60, .74, K, faces="xXyY") for x in (.2, 1.2)]
            for x, z in ((1.05, 1.05), (1.55, 1.05)): mb.box(x - .02, x + .02, 1.12, 1.15, z, z + .30, "@wet:charcoal", faces="xXYzZ") if x < 1.2 else None
            mb.box(1.08, 1.68, 1.12, 1.132, 1.15, 1.58, ARM, faces="xXYzZ", bev=.006 if L == 0 else 0); mb.box(1.12, 1.30, 1.132, 1.165, 1.44, 1.48, "@metal:steel", bev=b)
            mb.tube(bend([(1.75, 1.10, 1.72), (1.80, 1.34, 1.75), (1.78, 1.36, 2.06), (1.62, 1.08, 2.10)], .05, 2), .014, K, 6); mb.box(1.74, 1.80, 1.20, 1.42, 1.78, 2.04, K, bev=.015 if L == 0 else 0); mb.quad((1.738, 1.405, 1.80), (1.738, 1.215, 1.80), (1.738, 1.215, 2.02), (1.738, 1.405, 2.02), "dp_mirror")
    mirrored(mb, half); mb.poly([(xa, -1.1, .74), (xa, 1.1, .74), (2.9, 1.0, .70), (2.9, -1.0, .70)], (0, 0, -1), K)
    if L == 0: [mb.cyl((x, s * 1.215, z), (x, s * 1.228, z), .015, ARM, 6, caps=(False, True)) for s in (-1, 1) for z in (1.24, 2.16) for x in np.arange(xa + .22, .0, .235)]; [mb.cyl((x, s * 1.215, z), (x, s * 1.228, z), .015, ARM, 6, caps=(False, True)) for s in (-1, 1) for x in (xa + .11,) for z in np.arange(.95, 2.2, .24)]
    # the bank's old lettering shows through the new owners' paint
    for sg in (1, -1):
        with mb.at((0, 0, 0), (0, 0, 0 if sg > 0 else 180)):
            if L < 3:
                x = -.98 * sg; front(mb, "dc_safeish", x, 1.30, 1.2165, w=1.42, wet=True) if L < 2 else mb.quad((x + .60, 1.2165, 1.17), (x - .92, 1.2165, 1.17), (x - .90, 1.2165, 1.84), (x + .58, 1.2165, 1.80), "@wet:dred"); rng = random.Random(3 + sg); P = [(-.72, .02), (-.66, .52), (-.30, .60), (.02, .57), (.40, .62), (.70, .55), (.76, .10), (.44, -.02), (.05, .03), (-.35, -.04)]
                if L < 2: mb.poly([(x - .16 + a * 1.02 + rng.uniform(-.03, .03), 1.218, 1.20 + b * 1.0 + rng.uniform(-.02, .02)) for a, b in P], (0, 1, 0), "@wet:dred")    # the new owners painted over most of it
                front(mb, "liq_truck", x - .16, 1.165, 1.2195, w=1.30, h=.65, paper=True)
    if L < 3:                                                # front: guard, winch, lamps, grille
        with mb.at((2.985, 0, 0), (0, 0, -90)): front(mb, "tr_grille", 0, 1.00, .002, w=1.10, h=.34, wet=True); [front(mb, "lp_head_b", s * .80, 1.02, .004, w=.30, h=.24, rect=cellr("lp_head_b") if s > 0 else flipu(cellr("lp_head_b"))) for s in (1, -1)]
        b = .015 if L == 0 else 0; mb.box(2.98, 3.10, -1.10, 1.10, .58, .84, "@wet:charcoal", bev=b)
        if L == 2:
            for s in (-1, 1): mb.box(3.035, 3.085, s * .42 - .03, s * .42 + .03, .84, 1.46, "@wet:charcoal", faces="xXyYZ"); mb.box(3.035, 3.085, s * 1.00 - .03, s * 1.00 + .03, .84, 1.37, "@wet:charcoal", faces="xXyYZ"); mb.box(3.035, 3.085, *sorted((s * .45, s * .97)), 1.31, 1.37, "@wet:charcoal", faces="xXzZ")
            for z in (.94, 1.20): mb.box(3.035, 3.085, -.39, .39, z - .025, z + .025, "@wet:charcoal", faces="xXzZ")
            with mb.at((3.101, 0, 0), (0, 0, -90)): front(mb, "hazard_stripe", -.70, .66, .002, w=.76, h=.09); front(mb, "hazard_stripe", .70, .66, .002, w=.76, h=.09); front(mb, "lp_plate_b", 0, .635, .002, w=.305)
        if L < 2:
            for s in (-1, 1): mb.tube(bend([(3.05, s * .42, .80), (3.07, s * .42, 1.40), (2.98, s * .42, 1.52)], .08, 3), .032, "@wet:charcoal", 8); mb.tube(bend([(3.06, s * .42, 1.36), (3.06, s * 1.02, 1.34), (3.05, s * 1.02, .82)], .10, 3), .028, "@wet:charcoal", 8); [mb.box(3.045, 3.065, s * (.50 + i * .13) - .008, s * (.50 + i * .13) + .008, .86, 1.36, "@wet:charcoal", faces="xXyY") for i in range(4)] if L == 0 else None; mb.tube(bend([(3.09, s * .62, .64), (3.17, s * .62, .64), (3.17, s * .74, .64), (3.09, s * .74, .64)], .03, 2), .016, "@metal:rusty", 6)
            mb.tube([(3.06, -.42, 1.20), (3.06, .42, 1.20)], .028, "@wet:charcoal", 8); mb.tube([(3.06, -.42, .94), (3.06, .42, .94)], .028, "@wet:charcoal", 8); mb.cyl((3.03, -.20, .90), (3.03, .20, .90), .055, "@metal:steel", 10)
            with mb.at((3.101, 0, 0), (0, 0, -90)): front(mb, "lp_plate_b", 0, .635, .002, w=.305); front(mb, "hazard_stripe", -.70, .66, .002, w=.76, h=.09, paper=False); front(mb, "hazard_stripe", .70, .66, .002, w=.76, h=.09)
    if L < 3:                                                # roof: hatch, light bar, vent
        b = .012 if L == 0 else 0; mb.cyl((-.9, 0, 2.60), (-.9, 0, 2.69), .40, "@wet:charcoal", 20, bev=.01); mb.box(-1.24, -.56, -.05, .05, 2.69, 2.715, "@wet:charcoal", bev=b)
        mb.box(1.02, 1.12, -.66, .66, 2.52, 2.56, "@wet:charcoal", bev=b)
        for y in (-.52, -.18, .18, .52):
            mb.cyl((1.02, y, 2.645), (1.13, y, 2.645), .085, "@wet:charcoal", 14); m, R, _ = pic("lp_round")
            with mb.at((1.133, y, 2.645), (0, 0, -90)): disc(mb, "lp_round", (0, 0, 0), .078, (0, 1, 0), segs=14)
        if L < 2:
            for y, col in ((-.80, "red"), (.80, "red")): mb.cyl((.80, y, 2.585), (.80, y, 2.61), .075, K, 12); mb.cyl((.80, y, 2.61), (.80, y, 2.70), .062, "@glow:led_red", 12, r1=.05, bev=.012)
            mb.box(-2.5, -1.75, -.42, .42, 2.60, 2.78, ARM, bev=.03 if L == 0 else 0); m, R, _ = pic("tr_louver", wet=True); mb.quad((-1.749, .30, 2.63), (-1.749, -.30, 2.63) if 0 else (-1.749, -.30, 2.63), (-1.749, -.30, 2.75), (-1.749, .30, 2.75), m, rect=R) if False else None
    if L > 1:                                                # from afar: the red beacons, at the very end also sign and lamps
        [mb.box(.74, .86, y - .06, y + .06, 2.60, 2.70, "@glow:led_red", faces="xXyYZ") for y in (-.80, .80)]
    if L == 3:
        for sg in (1, -1):
            with mb.at((0, 0, 0), (0, 0, 0 if sg > 0 else 180)): x = -.98 * sg; mb.quad((x + .60, 1.2165, 1.17), (x - .92, 1.2165, 1.17), (x - .90, 1.2165, 1.84), (x + .58, 1.2165, 1.80), "@wet:dred"); front(mb, "liq_truck", -.98 * sg - .16, 1.165, 1.2195, w=1.30, h=.65, paper=True)
        with mb.at((2.985, 0, 0), (0, 0, -90)): [front(mb, "lp_head_b", s * .80, 1.02, .004, w=.30, h=.24, rect=cellr("lp_head_b") if s > 0 else flipu(cellr("lp_head_b"))) for s in (1, -1)]
        with mb.at((xa, 0, 0), (0, 0, 90)): [front(mb, "lp_tail_b", s * 1.03, 1.00, .004, w=.14, h=.42, rect=cellr("lp_tail_b")) for s in (-1, 1)]
        with mb.at((1.133, 0, 2.645), (0, 0, -90)): [front(mb, "lp_round", y, -.07, 0, w=.14, h=.14) for y in (-.52, -.18, .18, .52)]
    if L < 3:                                                # rear doors
        with mb.at((xa, 0, 0), (0, 0, 90)):
            b = .010 if L == 0 else 0
            for s in (-1, 1):
                mb.box(s * .015 if s > 0 else -.92, .92 if s > 0 else -.015, 0, .035, .90, 2.36, ARM, faces="xXYzZ", bev=b)
                if L < 2: [mb.box(s * .90 - .05, s * .90 + .05, .03, .07, z - .06, z + .06, "@wet:charcoal", bev=b) for z in (1.05, 1.62, 2.20)]; mb.tube([(s * .16, .06, .94), (s * .16, .06, 2.32)], .018, "@metal:steel", 7); [mb.box(s * .16 - .04, s * .16 + .04, .03, .085, z - .03, z + .03, "@wet:charcoal", bev=b) for z in (1.0, 1.5, 2.25)]
                window(mb, (s * .50, .035, 2.02), (0, 1, 0), (0, 0, 1), .30, .20); front(mb, "lp_tail_b", s * 1.03, 1.00, .004, w=.14, h=.42, rect=cellr("lp_tail_b"))
            if L == 2: mb.box(-1.12, 1.12, .0, .30, .62, .72, "dp_tread", faces="xXYzZ"); front(mb, "hazard_stripe", -.55, .625, .302, w=1.06, h=.09); front(mb, "hazard_stripe", .55, .625, .302, w=1.06, h=.09); [mb.box(s * .16 - .018, s * .16 + .018, .035, .075, .94, 2.32, "@metal:steel", faces="xXY") for s in (-1, 1)]; front(mb, "lp_plate_b", -.52, 1.16, .037, w=.305)
            if L < 2:
                [mb.tube([(s * .16, .08, 1.28), (s * .36, .10, 1.28)], .013, "@metal:steel", 6) for s in (-1, 1)]
                mb.box(-1.12, 1.12, .0, .30, .62, .72, "dp_tread", bev=b); front(mb, "hazard_stripe", -.55, .625, .302, w=1.06, h=.09); front(mb, "hazard_stripe", .55, .625, .302, w=1.06, h=.09); front(mb, "lp_plate_b", -.52, 1.16, .037, w=.305); front(mb, "no_refunds", .56, 1.12, .037, w=.30, h=.45, paper=True)
                q = [(x, .10, z) for x in (.70, 1.02) for z in (1.6, 2.6)]
    chassis(mb, L, wr, r, -2.8, 2.6, True, .45, .27, .985); 
    if L < 4:
        for sg in (1, -1):
            with mb.at((wf, sg * .985, r), (0, 0, (0 if sg > 0 else 180) + (6 if L < 3 else 0))): wheel(mb, "b", r, .27, back=True)
T = dict(delivery_truck=lambda: four("delivery_truck", delivery_truck, (10, 22, 75, 1e9)), armored_truck=lambda: four("armored_truck", armored_truck, (10, 22, 75, 1e9)))
if __name__ == "__main__": run(T)
