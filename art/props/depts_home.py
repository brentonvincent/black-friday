"""Home: sofa, armchair, bed_display, dresser, kitchen_island, lamp_floor, dining_set.
blender -b --factory-startup -P art/props/depts_home.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_soft import *

def leg(mb, x, y, h, r=.02, mat="wood_dark", splay=(0, 0), r1=None): mb.cyl((x + splay[0], y + splay[1], 0), (x, y, h), (r1 or r * .62), mat, 10, r1=r)
def throw_pillow(mb, S, x, y, z, lean=20, yaw=0, roll=0, mat="dp_knit_red"): S.put(mb, trs((x, y, z), (0, 0, 0)) @ Matrix.Rotation(yaw * D2R, 4, 'Z') @ Matrix.Rotation(-lean * D2R, 4, 'X').inverted() @ Matrix.Rotation(roll * D2R, 4, 'Y'), mat)

def make_sofa(name, cloth, accents, throw=True):
    P = Soft(pillow("sofa_pil", .46, .46, pressure=1.7), (900, 220, 40)); W, D = 2.10, .95; aw = .17; seat = .45
    C = MB(0, 1); softbox(C, (-(W - aw) / 2, .005, .372), (aw + .012, D - .05, .524), .055, "x", (.006, .004, .010), n=(2, 8, 4)); cw = (W - 2 * aw) / 3; softbox(C, (-cw, .115, .378), (cw, .70, .166), .040, "x", (.004, .006, .020), n=(6, 6, 1)); softbox(C, (-cw, -.185, .655), (cw, .20, .42), .060, "x", (.006, .030, .012), n=(6, 1, 5))
    cols = [collider(C.V, C.F, thick=.006), box_col(-W, W, -1, 1.2, -.1, .0)]          # the real shape of arm and cushions, a little larger
    xa = -W / 2 + aw / 2                                     # middle of the arm; the throw is held there and hangs down on both sides in folds
    def fold(v): q = (v[1] - .06) * 6.4; a = .13; x = v[0] - xa; y = .075 + (v[1] - .06) * .74 + .012 * math.sin(v[0] * 7); s_ = min(1, abs(x) / .12); return (xa + x * math.cos(a) - (y - .07) * math.sin(a) * s_, .07 + x * math.sin(a) * .6 + (y - .07) * math.cos(a), .645 + (.008 + .016 * s_) * math.sin(q * 3.1 + v[0] * 2.4) + .010 * s_ * math.sin(q * 7 + 1) + .03 * s_)
    nx, ny = 48, 34; x0, x1 = xa - .40, xa + .50; hold = {j * (nx + 1) + i: 1.0 for j in range(ny + 1) for i in range(nx + 1) if abs(x0 + (x1 - x0) * i / nx - xa) < .028}
    B = Soft(thick(drape("sofa_throw3", x0, x1, -.25, .37, .70, nx, ny, cols, fn=fold, frames=95, tension=9, bend_=.35, mass=.45, dist=.005, self_=True, pin=hold), .007), (1900, 560, 130)) if throw else None
    def f(mb):
        L = mb.lod
        mb.box(-W / 2 + .03, W / 2 - .03, -D / 2 + .04, D / 2 - .05, .10, .16, "@soot", faces="xXyYz"); softbox(mb, (0, -.01, .215), (W - 2 * aw + .02, D - .06, .17), .03, cloth, .002, n=(4, 2, 1))
        for s in (-1, 1): softbox(mb, (s * (W - aw) / 2, .005, .365), (aw, D - .06, .51), .05, cloth, (.006, .004, .010), n=(1, 6, 3), pipe=.004, wob=.0012, seed=s)
        softbox(mb, (0, -D / 2 + .125, .43), (W - 2 * aw + .03, .19, .60), .05, cloth, .008, n=(4, 1, 3), wob=.001)
        cw = (W - 2 * aw) / 3
        for i in range(3):
            x = (1 - i) * cw; softbox(mb, (x, .115, .375), (cw - .006, .70, .155), .035, cloth, (.004, .006, .020), n=(6, 6, 1), pipe=.004, wob=.0022, sag=[.006, .014, .004][i], seed=i * 3.3)
            with mb.at((x, -.185, .655), (-13, 0, [1.5, -1, 2][i])): softbox(mb, (0, 0, 0), (cw - .012, .19, .40), .060, cloth, (.006, .030, .012), n=(6, 1, 5), pipe=.004, wob=.0035, seed=i * 5.1 + 1)
        for sx in (-1, 1):
            for sy in (-1, 1): leg(mb, sx * (W / 2 - .09), sy * (D / 2 - .12), .105, .024, "wood_dark", (sx * .015, sy * .015))
        throw_pillow(mb, P, .665, .02, .665, 22, -20, 4, accents[0]); throw_pillow(mb, P, .30, .115, .65, 27, 12, -8, accents[1])
        if B: B.put(mb, Matrix.Identity(4), accents[2])
        if L < 2: card(mb, "dc_card_sofa", -.10, .30, .466, w=.15, tilt=16)
        if L == 0: flatpic(mb, "tag_hang", .0, 0, 0, w=.0001) if False else None; front(mb, "dc_tag_home", W / 2 - .08, .30, D / 2 - .0185, w=.05)
    ship(name, f, dist=(9, 22, 1e9), grime=.3); P.drop(); B and B.drop()

def armchair():
    P = Soft(pillow("chair_pil", .42, .30, pressure=1.6, n=20), (700, 180, 40)); W, D = .95, .90; aw = .16; M = "dp_leather_tan"
    def f(mb):
        softbox(mb, (0, .0, .22), (W - 2 * aw + .02, D - .10, .16), .025, M, .002, n=(4, 4, 1)); mb.box(-W / 2 + .06, W / 2 - .06, -D / 2 + .08, D / 2 - .08, .11, .15, "@soot", faces="xXyYz")
        for s in (-1, 1):                                    # rolled arms: a drum on a slab
            x = s * (W / 2 - aw / 2); softbox(mb, (x, .02, .33), (aw - .03, D - .10, .40), .03, M, .004, n=(2, 6, 3)); r = aw / 2
            prof = [(0, -.001), (r * .4, .0005), (r * .8, .006), (r * .98, .03), (r, .08), (r * 1.01, .40), (r, D - .19), (r * .98, D - .14), (r * .8, D - .116), (0, D - .108)]
            with mb.at((x, D / 2 - .025, .545), (90, 0, 0)): mb.rev(prof, M, 18, smooth=70, lo=6)
            if mb.lod == 0:
                for k in range(20): a = (k + .5) / 20 * math.tau; q = r * .74; mb.cyl((x + q * math.cos(a), D / 2 - .034, .545 + q * math.sin(a)), (x + q * math.cos(a), D / 2 - .0275, .545 + q * math.sin(a)), .0070, "@metal:brass", 6, r1=.0035, caps=(False, True))
        with mb.at((0, -D / 2 + .155, .60), (-9, 0, 0)): softbox(mb, (0, 0, 0), (W - .10, .22, .62), .085, M, (.004, .016, .010), n=(8, 3, 7), wob=.0015)
        softbox(mb, (0, .085, .395), (W - 2 * aw - .004, .64, .15), .040, M, (.003, .008, .022), n=(7, 7, 2), pipe=.0045, wob=.0022, sag=.010, seed=2)
        with mb.at((0, -.205, .665), (-12, 0, 0)): softbox(mb, (0, 0, 0), (W - 2 * aw - .02, .15, .42), .055, M, (.004, .030, .010), n=(7, 2, 6), pipe=.0045, wob=.003, seed=7)
        for sx in (-1, 1):
            for sy in (-1, 1): leg(mb, sx * (W / 2 - .09), sy * (D / 2 - .12), .115, .026, "wood_dark", (sx * .012, sy * .018))
        throw_pillow(mb, P, .02, -.03, .62, 26, 4, 3, "dp_plaid_red")
        if mb.lod < 2: card(mb, "dc_card_chair", -.10, .27, .478, w=.13, tilt=16, yaw=-8)
    ship("armchair", f, dist=(8, 20, 1e9), grime=.3); P.drop()

def bed_display():
    W, Y0, Y1 = 1.70, -1.05, 1.05; mw = 1.56; top = .62; my0, my1 = Y0 + .15, Y1 - .05
    P = Soft(pillow("bed_pil", .70, .46, pressure=1.5, n=24), (560, 200, 40)); E = Soft(pillow("bed_sham", .58, .58, pressure=1.6, n=22), (560, 200, 40)); A = Soft(pillow("bed_acc", .50, .30, pressure=1.5, n=20), (360, 130, 30))
    cols = [box_col(-mw / 2, mw / 2, my0, my1, 0, top + .005), box_col(-W / 2, W / 2, my0 - .1, my1 + .03, 0, .31), box_col(-3, 3, -3, 3, -.1, .012)]
    def fold(v):                                             # the head end is turned back: that part starts folded over and slightly askew
        x, y, z = v; a = .02 * math.sin(x * 9) + .012 * math.sin(y * 13 + 1); y0 = -.10 + .05 * x; return (x, y0 + (y0 - y), z + .075 + a) if y < y0 else (x, y, z + a)
    D = Soft(thick(drape("bed_duvet3", -mw / 2 - .33, mw / 2 + .31, -.48, my1 + .27, top + .045, 60, 52, cols, fn=fold, frames=85, tension=10, bend_=1.6, mass=.6, dist=.008, self_=True), .022), (3100, 900, 160))
    q = from_object(D.ob, "x"); cols = [collider(q.V, q.F, thick=.006), box_col(-3, 3, -3, 3, -.1, .012)]
    T_ = Soft(thick(drape("bed_throw2", -mw / 2 - .36, mw / 2 + .36, .34, .86, top + .11, 64, 18, cols, frames=80, tension=12, bend_=.6, mass=.5, dist=.006), .008), (1000, 340, 80))
    def f(mb):
        L = mb.lod; cl = "dp_uph_navy"
        softbox(mb, (0, .045, .215), (W - .02, Y1 - Y0 - .10, .21), .035, cl, .003, n=(5, 6, 1), pipe=.0045); mb.box(-W / 2 + .08, W / 2 - .08, Y0 + .16, Y1 - .10, .05, .12, "@soot", faces="xXyY")
        for sx in (-1, 1):
            for y in (Y0 + .20, Y1 - .10): leg(mb, sx * (W / 2 - .10), y, .115, .026, "wood_dark")
        n = 7; cw = W / n                                    # channel-tufted headboard
        for i in range(n): x = -W / 2 + cw * (i + .5); softbox(mb, (x, Y0 + .07, .60), (cw + .004, .13, 1.0), .055, cl, (0, .010, .006), n=(1, 1, 6), wob=.0008, seed=i)
        mb.box(-W / 2 + .012, W / 2 - .012, Y0 - .016, Y0 + .02, .05, 1.075, cl, faces="yxXZz", bev=.006 if L == 0 else 0)          # upholstered back; the cushions end in front of it
        softbox(mb, (0, (my0 + my1) / 2, (top + .32) / 2), (mw, my1 - my0, top - .32), .055, "dp_quilt", (.002, .002, .010), n=(6, 7, 2), pipe=.006); softbox(mb, (0, my0 + .30, top - .02), (mw + .012, .78, .062), .028, "dp_sheet_white", (.001, .001, .004), n=(6, 3, 1), wob=.002) if L < 2 else None
        for s, r in ((-1, 3), (1, -4)): P.put(mb, trs((s * .37, my0 + .215, top + .235), (-62 + 90 - 0, 0, 0)) @ Matrix.Rotation(r * D2R, 4, 'Y'), "dp_sheet_white") if False else P.put(mb, trs((s * .38, my0 + .13, top + .24)) @ Matrix.Rotation(r * D2R, 4, 'Z') @ Matrix.Rotation(24 * D2R, 4, 'X'), "dp_sheet_white")
        for s, r in ((-1, -5), (1, 4)): E.put(mb, trs((s * .33, my0 + .32, top + .26)) @ Matrix.Rotation(r * D2R, 4, 'Z') @ Matrix.Rotation(29 * D2R, 4, 'X'), "dp_botanical")
        A.put(mb, trs((.04, my0 + .50, top + .15)) @ Matrix.Rotation(-6 * D2R, 4, 'Z') @ Matrix.Rotation(33 * D2R, 4, 'X'), "dp_knit_must")
        D.put(mb, Matrix.Identity(4), "dp_sheet_blue"); T_.put(mb, Matrix.Identity(4), "dp_knit_cream")
        if L < 2: card(mb, "dc_mattress", -.46, my1 - .30, top + .062, w=.24, tilt=18, yaw=-5)
    ship("bed_display", f, dist=(9, 22, 1e9), grime=.25); [q.drop() for q in (P, E, A, D, T_)]

def dresser(mb):
    L = mb.lod; X, Y = .75, .25; H = .85; M = "wood_laminate"; z0, z1 = .16, H
    mb.box(-X, X, -Y, Y - .004, z1 - .028, z1, M, bev=.004); mb.box(-X + .01, X - .01, -Y + .003, -Y + .01, z0, z1 - .028, "dp_wood_gray", faces="y")
    for s in (-1, 1): mb.box(s * (X - .008), s * (X - .034), -Y, Y - .012, z0, z1 - .028, M, bev=.002, turn=True)
    mb.box(-X + .034, X - .034, -Y, Y - .03, z0, z0 + .022, M, bev=.002, faces="yYzZ"); mb.box(-X + .034, X - .034, -Y + .01, Y - .05, z0 + .022, z1 - .028, "@soot", faces="Y")
    for sx in (-1, 1):
        for sy in (-1, 1): leg(mb, sx * (X - .10), sy * (Y - .07), z0, .026, "wood_dark", (sx * .035, sy * .015), .013)
    gz = (z1 - .028 - z0 - .022) / 3; gw = (2 * X - .068) / 2
    for r in range(3):
        for c in range(2):
            out = .15 if (r, c) == (1, 0) else .035 if (r, c) == (0, 1) else 0.0; x1 = X - .034 - c * gw; x0 = x1 - gw; za = z0 + .022 + r * gz; y = Y - .012 + out; tilt = 0
            mb.box(x0 + .003, x1 - .003, y - .020, y, za + .003, za + gz - .003, M, bev=.0025)
            for kx in (.27, .73): mb.lod < 2 and mb.cyl((x0 + gw * kx, y, za + gz * .55), (x0 + gw * kx, y + .012, za + gz * .55), .005, "@metal:brass", 8, caps=(False, False)); mb.lod < 2 and mb.cyl((x0 + gw * kx, y + .012, za + gz * .55), (x0 + gw * kx, y + .024, za + gz * .55), .014, "@metal:brass", 12, bev=.004)
            if out > .1 and L < 2:                           # the open one, with folded clothes in it
                mb.box(x0 + .02, x0 + .032, Y - .28 + out, y - .02, za + .012, za + gz - .05, "dp_wood_light", faces="xXZ"); mb.box(x1 - .032, x1 - .02, Y - .28 + out, y - .02, za + .012, za + gz - .05, "dp_wood_light", faces="xXZ"); mb.box(x0 + .02, x1 - .02, Y - .28 + out, y - .02, za + .012, za + .02, "dp_wood_light", faces="zZ")
                for i, m in enumerate(("dp_tee_sky", "dp_tee_white", "dp_tee_must")): softbox(mb, (x0 + .13 + i * .20, y - .13, za + .07), (.18, .20, .09), .028, m, .004, n=(3, 3, 2), wob=.003, seed=i)
    if L < 2:                                                # styled top: framed print, books, bowl
        with mb.at((-.40, -.12, H), (0, 0, 5)), mb.at((0, 0, 0), (9, 0, 0)): w, h = .32, .416; mb.box(-w / 2 - .018, w / 2 + .018, -.02, 0, 0, h + .036, "wood_dark", bev=.003); mb.box(-w / 2 - .004, w / 2 + .004, 0, .0006, .014, h + .022, "@m_white", faces="Y"); front(mb, "dc_art_b", 0, .018, .001, w=w)
        for i, (w, d, h, c, a) in enumerate(((.23, .16, .030, "@m_teal", 4), (.21, .15, .024, "@m_orange", -7), (.18, .13, .028, "@m_sand", 11))):
            z = H + [0, .030, .054][i]
            with mb.at((.42, .0, z), (0, 0, a)): mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, c, bev=.002); mb.box(-w / 2 + .003, w / 2 + .001, -d / 2 + .004, d / 2 + .0006, .003, h - .003, "@m_white", faces="Y")
        with mb.at((.10, -.03, H)): mb.rev([(.035, 0), (.040, .004), (.075, .030), (.095, .062), (.090, .062), (.070, .034), (.0, .012)], "@terracotta", 18, smooth=70)
        card(mb, "dc_card_dresser", .02, .16, H, w=.13)
    else:
        with mb.at((-.40, -.12, H), (0, 0, 5)), mb.at((0, 0, 0), (9, 0, 0)): mb.box(-.178, .178, -.02, 0, 0, .452, "wood_dark", faces="xXyYZ"); front(mb, "dc_art_b", 0, .018, .001, w=.32)
        for z, w, c in ((0, .11, "@m_teal"), (.030, .10, "@m_orange"), (.054, .09, "@m_sand")): mb.box(.42 - w, .42 + w, -.07, .07, H + z, H + z + .027, c, faces="xXyYZ")
        with mb.at((.10, -.03, H)): mb.rev([(.045, 0), (.095, .062), (0, .040)], "@terracotta", 18)
        card(mb, "dc_card_dresser", .02, .16, H, w=.13); return
    if L < 2:
        front(mb, "dc_tag_home", X - .20, .60, Y - .0105, w=.05)

def kitchen_island(mb):
    L = mb.lod; X, Y, H = 1.20, .50, .90; C = "dp_pl_evergreen"; t = .04
    mb.box(-X, X, -Y, Y, H - t, H, "dp_quartz", bev=.004) if L == 2 else None
    sx0, sx1, sy0, sy1 = .30, .82, -.30, .10                 # sink cut-out
    if L < 2:
        for a in ((-X, sx0, -Y, Y), (sx1, X, -Y, Y), (sx0, sx1, -Y, sy0), (sx0, sx1, sy1, Y)): mb.box(*a, H - t, H, "dp_quartz", faces="zZ" + ("x" if a[0] == -X else "X" if a[0] == sx0 and a[2] in (-Y, sy1) and False else "") + ("X" if a[1] == X else "") + ("y" if a[2] == -Y else "") + ("Y" if a[3] == Y else ""), off=(0, 0))
        D = .19; m = "metal_brushed"; mb.box(sx0, sx1, sy0, sy1, H - t, H, "dp_quartz", faces="", off=(0, 0))
        for f, a in (("x", ((sx0, sy0), (sx0, sy1))), ("X", ((sx1, sy1), (sx1, sy0))), ("y", ((sx1, sy0), (sx0, sy0))), ("Y", ((sx0, sy1), (sx1, sy1)))): (ax, ay), (bx_, by) = a; mb.quad((bx_, by, H - D), (ax, ay, H - D), (ax, ay, H), (bx_, by, H), m, two=False) if False else mb.quad((ax, ay, H - D), (bx_, by, H - D), (bx_, by, H), (ax, ay, H), m, two=True)
        mb.box(sx0, sx1, sy0, sy1, H - D - .002, H - D, m, faces="Z"); mb.cyl(((sx0 + sx1) / 2, -.1, H - D), ((sx0 + sx1) / 2, -.1, H - D + .003), .042, "chrome", 14, caps=(False, True))
        P = bend([(.56, -.38, H), (.56, -.38, H + .33), (.56, -.20, H + .33), (.56, -.20, H + .22)], .085, 6); mb.tube(P, .012, "chrome", 10); mb.cyl((.56, -.38, H), (.56, -.38, H + .035), .024, "chrome", 14, bev=.004, caps=(False, True)); mb.cyl((.56, -.20, H + .17), (.56, -.20, H + .225), .016, "chrome", 12); mb.cyl((.584, -.38, H + .06), (.66, -.38, H + .09), .006, "chrome", 8)
    mb.box(-X + .035, X - .035, -Y + .05, Y - .06, 0, .09, "@kick", faces="xXyY"); mb.box(-X + .02, X - .02, -Y + .03, Y - .035, .09, H - t, C, faces="xXyYz")
    def shaker(x0, x1, z0, z1, y, sg, knob=None, drawer=False):
        with mb.at((0, 0, 0), (0, 0, 0 if sg > 0 else 180)):
            if sg < 0: x0, x1 = -x1, -x0
            r = .055 if not drawer else .035; mb.box(x0, x1, y, y + .012, z0, z1, C, bev=.0015, faces="xXYzZ")
            if L < 2:
                for q in ((x0, x1, z0, z0 + r), (x0, x1, z1 - r, z1), (x0, x0 + r, z0 + r, z1 - r), (x1 - r, x1, z0 + r, z1 - r)): mb.box(q[0], q[1], y + .012, y + .020, q[2], q[3], C, bev=.0015, faces="xXYzZ")
            if knob is not None and L < 2: kx, kz, ln = knob; mb.box(kx - ln / 2, kx + ln / 2, y + .040, y + .050, kz - .005, kz + .005, "@metal:brass", bev=.002); [mb.box(kx + s * (ln / 2 - .012) - .004, kx + s * (ln / 2 - .012) + .004, y + .018, y + .042, kz - .004, kz + .004, "@metal:brass", faces="xXzZ") for s in (-1, 1)]
    n = 4; w = (2 * X - .06) / n
    for i in range(n):
        x1 = X - .03 - i * w; x0 = x1 - w
        if i in (1, 3): [shaker(x0 + .003, x1 - .003, a, b, Y - .035, 1, ((x0 + x1) / 2, (a + b) / 2, .16), True) for a, b in ((.10, .36), (.366, .62), (.626, .85))]
        else: shaker(x0 + .003, x1 - .003, .10, .85, Y - .035, 1, None); L < 2 and mb.box((x0 + .05) - .005, (x0 + .05) + .005, Y + .005, Y + .015, .60, .76, "@metal:brass", bev=.002)
        shaker(x0 + .003, x1 - .003, .10, .85, Y - .03, -1)
    if L == 2:                                               # far away: sink, tap, fruit, knives, board
        mb.quad((sx1, sy1, H + .0015), (sx0, sy1, H + .0015), (sx0, sy0, H + .0015), (sx1, sy0, H + .0015), "@m_dgray"); mb.tube([(.56, -.38, H), (.56, -.36, H + .33), (.56, -.21, H + .33), (.56, -.20, H + .18)], .012, "chrome", 6)
        with mb.at((-.42, .12, H), (0, 0, 14)): mb.box(-.21, .21, -.14, .14, 0, .026, "wood_laminate", faces="xXyYZ")
        with mb.at((-.93, -.05, H)): mb.rev([(.055, 0), (.145, .10)], "@white", 7, lo=7); mb.rev([(.14, .085), (.10, .115), (.05, .15), (0, .16)], "@tag", 7, lo=7); mb.box(-.10, -.02, -.11, -.03, .09, .125, "@lime", faces="xXyYZ")
        with mb.at((-1.04, .26, H), (0, 0, 20)): mb.box(-.05, .05, -.07, .07, 0, .20, "wood_dark", faces="xXyYZ"); mb.box(-.036, .036, -.04, .04, .20, .28, "@soot", faces="xXyYZ")
    if L < 2:                                                # dressed top
        with mb.at((-.42, .12, H), (0, 0, 14)): mb.box(-.21, .21, -.14, .14, 0, .026, "wood_laminate", bev=.005)
        wood = lambda x, y, z, a: None
        with mb.at((-.42, .12, H + .026), (0, 0, -18)): mb.box(-.11, .11, -.0008, .0008, .000, .030, "@metal:steel", faces="xXyYZ") if False else mb.poly([(-.10, -.012, .001), (.07, -.018, .001), (.10, .004, .001), (.07, .012, .001), (-.10, .012, .001)], (0, 0, 1), "@metal:steel"); mb.box(-.215, -.10, -.010, .012, .0, .016, "@soot", bev=.004)
        with mb.at((-.93, -.05, H)): mb.rev([(.05, 0), (.055, .006), (.11, .04), (.145, .10), (.138, .10), (.105, .045), (0, .02)], "@white", 20, smooth=70); r = random.Random(2); [mb.rev([(0, -.036), (.022, -.030), (.036, -.004), (.031, .024), (.012, .034), (0, .030)], c, 10, smooth=90) if False else None for c in ("@red",)]
        for i, (x, y, z, c) in enumerate(((-.98, -.08, .075, "@lime"), (-.89, -.03, .073, "@red"), (-.95, .02, .076, "@lime"), (-.915, -.055, .125, "@tag"), (-.90, -.10, .075, "@tag"))):
            with mb.at((x, y, H + z), (i * 40, i * 25, 0)): mb.rev([(.004, -.034), (.022, -.034), (.037, -.004), (.030, .024), (.012, .034), (.003, .028)], c, 12, smooth=90)
        with mb.at((-1.04, .26, H), (0, 0, 20)): mb.box(-.05, .05, -.07, .07, 0, .20, "wood_dark", bev=.006, turn=True); [mb.box(-.036 + i * .018, -.024 + i * .018, -.05 + (i % 2) * .05, -.03 + (i % 2) * .05, .20, .285, "@soot", bev=.003) for i in range(5)]
        card(mb, "dc_card_island", -.12, .36, H, w=.16); flatpic(mb, "flyer_b", 1.00, .28, H + .001, w=.17, rot=8)

def lamp_floor(mb):
    L = mb.lod; H = 1.65; hub = 1.16
    for i in range(3): a = i * 120 + 90; c, s = math.cos(a * D2R), math.sin(a * D2R); mb.cyl((c * .225, s * .225, 0), (c * .022, s * .022, hub), .010, "wood_laminate", 9, r1=.015); L == 0 and mb.cyl((c * .225, s * .225, 0), (c * .2215, s * .2215, .02), .0112, "@metal:brass", 9)
    mb.cyl((0, 0, hub - .035), (0, 0, hub + .02), .034, "@metal:brass", 14, bev=.004); mb.cyl((0, 0, hub + .02), (0, 0, 1.40), .008, "@metal:brass", 8); r0, r1, z0, z1 = .225, .19, 1.27, 1.60
    mb.rev([(r0, z0), (r1, z1)], "dp_shade", 28, lo=10, smooth=80); mb.rev([(r1 - .002, z1), (r0 - .002, z0)], "dp_shade", 28, lo=10, smooth=80) if L == 0 else None
    if L < 2:
        for r, z in ((r0, z0), (r1, z1)): mb.tube([(r * math.cos(k * math.tau / 28), r * math.sin(k * math.tau / 28), z) for k in range(28)], .004, "@m_white", 5, closed=True)
        for k in range(3): a = k * 120 * D2R; mb.cyl((0, 0, z1 - .03), (r1 * math.cos(a), r1 * math.sin(a), z1 - .004), .0022, "@metal:brass", 4, caps=(False, False))
        mb.rev([(.012, 1.40), (.014, 1.42), (.030, 1.47), (.028, 1.50), (.012, 1.52), (0, 1.523)], "dp_strip_warm", 12, smooth=90); mb.cyl((0, 0, z1 - .03), (0, 0, 1.63), .003, "@metal:brass", 6); mb.rev([(.004, 1.62), (.011, 1.634), (.004, 1.648), (0, 1.65)], "@metal:brass", 10)
        mb.tube(bend([(0, .0, hub - .03), (.012, -.04, .55), (.02, -.14, .012), (.06, -.215, .006), (.02, -.222, .006)], .07, 4), .003, "@black", 5); mb.tube([(r0 * .55, .05, 1.40), (r0 * .55, .05, 1.20)], .0012, "@metal:brass", 4); mb.cyl((r0 * .55, .05, 1.19), (r0 * .55, .05, 1.205), .005, "@metal:brass", 8)
        with mb.at((-.018, .225 * .62, .52), (0, 0, 0)): front(mb, "dc_tag_home", 0, -.06, .012, w=.05, two=True)

def chair(mb, M="wood_dark", pad="dp_uph_oat"):
    """Dining chair facing +Y, 0.46 seat."""
    L = mb.lod; w, d, s = .22, .21, .44
    for x in (-1, 1): mb.cyl((x * (w - .005), d - .01, 0), (x * (w - .02), d - .03, s), .013, M, 9, r1=.017); mb.tube([(x * (w - .005), -d - .035, 0), (x * (w - .015), -d, s), (x * (w - .02), -d - .02, .70), (x * (w - .035), -d - .055, .90)], .0155, M, 8, caps=True)
    mb.box(-w, w, -d - .01, d, s - .055, s - .005, M, bev=.004); softbox(mb, (0, .0, s + .012), (2 * w - .01, 2 * d, .040), .018, pad, (.0, .0, .010), n=(4, 4, 1))
    for z, y, h in ((.86, -d - .046, .075), (.72, -d - .026, .045), (.60, -d - .012, .045)): mb.grid(8 if L == 0 else 3 if L == 1 else 1, 1, lambda u, v: ((w - .03) * (1 - 2 * u), y + .020 - .030 * (1 - (2 * u - 1) ** 2) - (v - .5) * h * .16, z + (v - .5) * h), M, rect=(0, 0, .4, h), smooth=60); mb.grid(8 if L == 0 else 3 if L == 1 else 1, 1, lambda u, v: (-(w - .03) * (1 - 2 * u), y + .006 - .030 * (1 - (2 * u - 1) ** 2) - (v - .5) * h * .16, z + (v - .5) * h), M, rect=(0, 0, .4, h), smooth=60); mb.grid(8 if L == 0 else 3 if L == 1 else 1, 1, lambda u, v: ((w - .03) * (1 - 2 * u), y + .020 - .014 * v - .030 * (1 - (2 * u - 1) ** 2) - .5 * h * .16, z + .5 * h), M, rect=(0, 0, .4, .014), smooth=60)
    if L == 0: [mb.cyl((x * (w - .012), -d, .20), (x * (w - .012), d - .02, .20), .008, M, 6, caps=(False, False)) for x in (-1, 1)]
def dining_set(mb):
    L = mb.lod; X, Y, H = .88, .43, .76
    mb.box(-X, X, -Y, Y, H - .032, H, "wood_laminate", bev=.006); mb.box(-X + .10, X - .10, -Y + .09, Y - .09, H - .10, H - .032, "wood_dark", faces="xXyYz")
    for sx in (-1, 1):
        for sy in (-1, 1): leg(mb, sx * (X - .13), sy * (Y - .12), H - .032, .030, "wood_dark", (sx * .045, sy * .035), .016)
    for x, y, a in ((.42, .47, 180), (-.40, .53, 172), (.44, -.48, 4), (-.42, -.47, -2)):
        with mb.at((x, y, 0), (0, 0, a)): chair(mb)
    if L == 2:
        for x, y in ((.42, .24), (-.42, .24), (.42, -.24), (-.42, -.24)):
            with mb.at((x, y, H)): mb.quad((.20, .14, .002), (-.20, .14, .002), (-.20, -.14, .002), (.20, -.14, .002), "dp_burlap"); mb.rev([(.105, .004), (.131, .019), (0, .017)], "@m_teal", 20)
        for x, y, r, c in ((0, 0, .095, "@orange"), (.16, .03, .060, "@m_orange"), (-.15, -.02, .070, "@cream")):
            with mb.at((x, y, H)): mb.rev([(r * .5, 0), (r, r * .4), (r * .4, r * .86), (0, r * .8)], c, 18, smooth=80)
        card(mb, "dc_card_dining", .02, .33, H, w=.14)
    if L < 2:                                                # somebody set the table for a dinner that did not happen
        for x, y, a in ((.42, .24, 0), (-.42, .24, 0), (.42, -.24, 180), (-.42, -.24, 180)):
            with mb.at((x, y, H), (0, 0, a)):
                mb.box(-.20, .20, -.14, .14, 0, .003, "dp_burlap", faces="xXyYZ"); mb.rev([(.075, .003), (.125, .016), (.131, .019), (.126, .021), (.080, .010), (0, .009)], "@white", 22, smooth=60); mb.rev([(.05, .012), (.095, .026), (.098, .030), (.092, .030), (.05, .018), (0, .017)], "@m_teal", 20, smooth=60)
                if L == 0: [mb.box(.150 * s - .008, .150 * s + .008, -.09, .10, .003, .0055, "@metal:steel", bev=.001) for s in (-1, 1)]; mb.rev([(.024, .003), (.030, .008), (.034, .05), (.036, .095), (.034, .095), (.031, .05), (.026, .012), (0, .010)], "dp_glass_case", 14, smooth=70) if False else None; mb.cyl((-.17, -.115, .003), (-.17, -.115, .10), .030, "@clear", 14, r1=.034, caps=(True, False))
        for x, y, r, c in ((0, 0, .095, "@orange"), (.16, .03, .060, "@m_orange"), (-.15, -.02, .070, "@cream")):    # pumpkins
            with mb.at((x, y, H)):
                n = 30 if L == 0 else 12; prof = [(.25, 0), (.72, .10), (.98, .42), (1.0, .62), (.84, .98), (.45, 1.16), (.10, 1.08)]; V = []; R = 10
                mb.grid(n, len(prof) - 1, lambda u, v: ((lambda j: (prof[j][0] * r * (1 - .10 * abs(math.cos(u * R * math.pi)) ** 6) * math.cos(u * math.tau), prof[j][0] * r * (1 - .10 * abs(math.cos(u * R * math.pi)) ** 6) * math.sin(u * math.tau), prof[j][1] * r * .78))(int(round(v * (len(prof) - 1))))), c, smooth=70)
                mb.tube([(0, 0, r * .82), (.004, 0, r * 1.0), (.014, .004, r * 1.16)], r * .10, "@moss", 6, caps=True)
        card(mb, "dc_card_dining", .02, .33, H, w=.14)

T = dict(
    sofa=lambda: make_sofa("sofa", "dp_uph_gray", ("dp_plaid_red", "dp_knit_cream", "dp_knit_must")),
    sofa_b=lambda: make_sofa("sofa_b", "dp_uph_teal", ("dp_knit_must", "dp_botanical", "dp_knit_cream")),
    armchair=armchair, bed_display=bed_display,
    dresser=lambda: ship("dresser", dresser, dist=(8, 20, 1e9)),
    kitchen_island=lambda: ship("kitchen_island", kitchen_island, dist=(9, 22, 1e9)),
    lamp_floor=lambda: ship("lamp_floor", lamp_floor, dist=(8, 20, 1e9), sockets={"light": ((0, 0, 1.44), (0, 0, 0))}),
    dining_set=lambda: ship("dining_set", dining_set, dist=(8, 20, 1e9)))
if __name__ == "__main__": run(T)
