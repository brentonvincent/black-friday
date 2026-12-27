"""Pharmacy: pharm_counter, med_shelf, chair_row.
blender -b --factory-startup -P art/props/depts_pharm.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_kit import *
WH, AL, ST, K = "@enamel", "@metal:alu", "@metal:steel", "@black"
B = lambda mb, v=.004: v if mb.lod == 0 else 0
def amber(mb, x, y, z, yaw=0, r=.023, h=.062, cap="@white", segs=8, label=True, col="@amber"):
    """Prescription bottle: amber plastic, white cap, printed label around the front half."""
    L = mb.lod; n = segs if L == 0 else 5
    if L:                                                    # from afar: the front only, label included
        with mb.at((x, y, z), (0, 0, yaw if L == 1 else 0)):
            if L == 1: s = mb.segs; mb.segs = lambda *a, **k: 3; mb.rev([(r, 0), (r, h)], col, 3, 0, 180, smooth=70); mb.rev([(r * 1.08, h - .001), (r * 1.08, h + .016), (0, h + .016)], cap, 3, 0, 180, smooth=40); mb.segs = s
            else: mb.quad((r, r, 0), (-r, r, 0), (-r, r, h), (r, r, h), col); mb.quad((r * 1.08, r, h), (-r * 1.08, r, h), (-r * 1.08, r, h + .016), (r * 1.08, r, h + .016), cap)
            if label: m, R, _ = pic("pills_label"); q = r * .92; mb.quad((r * .55, q, h * .14), (-r * .55, q, h * .14), (-r * .55, q, h * .80), (r * .55, q, h * .80), m, rect=R) if L == 1 else mb.quad((r * .8, r + .002, h * .14), (-r * .8, r + .002, h * .14), (-r * .8, r + .002, h * .80), (r * .8, r + .002, h * .80), m, rect=R)
        return
    with mb.at((x, y, z), (0, 0, yaw)):
        s = mb.segs; mb.segs = lambda *a, **k: n
        mb.rev([(r, 0), (r, h)], col, n, smooth=70); mb.rev([(r * 1.08, h - .001), (r * 1.08, h + .016), (0, h + .016)], cap, n, smooth=40); mb.segs = s
        if label and L == 0:
            q = pic("pills_label"); m, R, _ = q; A = np.radians(np.linspace(35, 145, 4)); V = [((r + .0008) * math.cos(a), (r + .0008) * math.sin(a), k) for a in A for k in (h * .14, h * .80)]; F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(3)]; U = [(R[0] + (R[2] - R[0]) * i / 3, R[1] + (R[3] - R[1]) * k) for i in range(4) for k in (0, 1)]; mb.add(V, F, [[U[k] for k in f] for f in F], m, 70)
def rxbag(mb, x, y, z, yaw=0, w=.13, h=.21, lay=False):
    """White paper bag with the top folded over and a label."""
    with mb.at((x, y, z), (-86 if lay else 0, 0, yaw)):
        d = .045; mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h * .78, "@m_white", bev=B(mb, .004)); mb.quad((w / 2, d / 2, h * .78), (-w / 2, d / 2, h * .78), (-w / 2, 0, h), (w / 2, 0, h), "@m_white", two=True) if mb.lod < 2 else None; mb.lod < 2 and mb.quad((-w / 2, -d / 2, h * .78), (w / 2, -d / 2, h * .78), (w / 2, 0, h), (-w / 2, 0, h), "@m_white", two=True)
        if mb.lod < 2: front(mb, "dc_rx_" + "abc"[int(abs(x * 31 + yaw)) % 3], 0, h * .30, d / 2 + .001, w=w * .74)
def bin_(mb, x, y, z, w, d, h, col, name=None):
    """Open plastic tray with a sloped front lip."""
    if mb.lod > 1: mb.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, col, faces="xXY")
    else:
        tray(mb, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, .003, col)
        if name: front(mb, name, x, z + h * .18, y + d / 2 + .001, w=min(w * .8, .10))
# ------------------------------------------------------------------------------------------------ counter
def pharm_counter(mb):
    """Drop-off and pick-up counter. The top is flat and clear for terminals at 1.15 m; the glass hangs in posts and leaves a 16 cm slot."""
    L = mb.lod; w, h = 5.0, 1.15; b = B(mb); r = random.Random(5); mb.dirt = .15; yf, yb = .30, -.32
    mb.box(-w / 2, w / 2, yb + .02, yf - .06, 0, .10, "@kick", faces="xXyY"); mb.box(-w / 2, w / 2, yf - .03, yf - .012, .10, h - .04, WH, faces="xXYz"); mb.box(-w / 2, -w / 2 + .02, yb, yf - .03, .10, h - .04, WH, faces="xXyz"); mb.box(w / 2 - .02, w / 2, yb, yf - .03, .10, h - .04, WH, faces="xXyz")
    mb.box(-w / 2, w / 2, -.35, .35, h - .04, h, "dp_quartz", bev=B(mb, .006)); mb.box(-w / 2, w / 2, yf - .013, yf - .006, .86, .98, "@evergreen", faces="xXYzZ"); mb.box(-w / 2, w / 2, yf - .013, yf - .005, .835, .858, "@orange", faces="xXYzZ")
    n = 6
    for i in range(n):                                       # panels of light wood between white joints
        x0, x1 = -w / 2 + i * w / n + .012, -w / 2 + (i + 1) * w / n - .012; mb.box(x0, x1, yf - .013, yf - .004, .135, .81, "dp_wood_light", bev=B(mb, .003), turn=True, faces="xXYzZ")
    if L < 2:
        for i, nm in ((1, "tag_big_a"), ) if 0 else (): pass
        front(mb, "ad_pharmacy" if 0 else "dc_rx_a", 1.05, .42, yf - .0032, w=.0) if 0 else None
    # glass partition
    zs, z1 = h + .16, 2.08; px = (-w / 2 + .03, -1.25, 0, 1.25, w / 2 - .03)
    for x in px: mb.box(x - .016, x + .016, -.016, .016, h, z1 + .02, AL, bev=b, faces="xXyY"); mb.box(x - .04, x + .04, -.04, .04, h, h + .008, AL, bev=b)
    mb.box(-w / 2, w / 2, -.020, .020, z1, z1 + .03, AL, bev=b)
    for a, c in zip(px, px[1:]):
        x0, x1 = a + .02, c - .02; mb.box(x0, x1, -.004, .004, zs, z1 - .002, "dp_glass_case", faces="yY" if L < 2 else "Y")
        if L < 2:
            mb.box(x0, x1, -.007, .007, zs - .008, zs + .004, AL, faces="yYzZ"); xm = (x0 + x1) / 2
            if L == 1: mb.cyl((xm, -.012, 1.52), (xm, .012, 1.52), .055, AL, 20); [mb.box(xm - .026, xm + .026, -.0125, .0125, 1.52 + q - .005, 1.52 + q + .005, "@m_black", faces="yY") for q in (-.018, .018)]
            if L == 0: mb.cyl((xm, -.012, 1.52), (xm, .012, 1.52), .055, AL, 18, bev=.003); [mb.cyl((xm + .028 * math.cos(t), .012, 1.52 + .028 * math.sin(t)), (xm + .028 * math.cos(t), .0125, 1.52 + .028 * math.sin(t)), .006, "@m_black", 5, caps=(False, True)) for t in np.linspace(0, math.tau, 7)[:-1]]
    if L < 2:
        front(mb, "dc_rx_b", -1.88, 1.80, .0052, w=.20, two=False) if 0 else None
        # customer side: card readers; staff side: two work places, paper bags waiting in trays
        for x in (-.66, 1.18):
            with mb.at((x - .30, .20, h), (0, 0, -6)): mb.box(-.045, .045, -.08, .08, 0, .012, "@charcoal"); mb.at; mb.box(-.042, .042, -.075, .075, .012, .040, "@charcoal", bev=b); flatpic(mb, "ui_card", 0, -.03 + .06, .0405, w=.066); flatpic(mb, "tr_cardpad", 0, -.035, .0406, w=.045, h=.07)
        for x in (-1.75, .55):
            with mb.at((x, -.18, h)):
                mb.box(-.11, .11, -.07, .07, 0, .012, K, bev=b); mb.box(-.018, .018, -.018, .018, .01, .12, K, faces="xXyY")
                with mb.at((0, 0, .09), (-9, 0, 180)): mb.box(-.235, .235, -.018, .012, 0, .305, K, bev=B(mb, .006)); front(mb, "ui_pharm", 0, .012, .0126, w=.45, h=.284)
                m, R, _ = pic("tr_kb")
            with mb.at((x, -.30, h), (0, 0, 180)): pass
        for x0, k in ((-.62, 5), (1.75, 6)):
            bin_(mb, x0, -.22, h, .42, .20, .07, "@teal", "dc_rx_a"); [rxbag(mb, x0 - .16 + i * .075, -.22 + r.uniform(-.02, .02), h + .006, 90 + r.uniform(-9, 9), w=.13, h=r.uniform(.19, .23)) for i in range(k - 1)]
        x = 2.22
        for i in range(5): amber(mb, 2.12 + (i % 3) * .055, -.24 + (i // 3) * .06, h, r.uniform(150, 210), segs=8)
        with mb.at((-2.2, -.2, h), (0, 0, 172)): mb.box(-.10, .10, -.09, .09, 0, .12, "@lgray", bev=B(mb, .01)); mb.box(-.055, .055, .088, .095, .05, .075, K); mb.quad((.045, .096, .035), (-.045, .096, .035), (-.045, .12, .0), (.045, .12, .0), "@m_white", two=True)        # label printer
    if L == 2:                                               # screens and paper bags still show over the counter from afar
        for x in (-1.75, .55):
            mb.box(x - .10, x + .10, -.25, -.11, h, h + .012, K, faces="xXyYZ"); mb.box(x - .02, x + .02, -.20, -.16, h + .01, h + .12, K, faces="xXyY")
            with mb.at((x, -.18, h + .09), (-9, 0, 180)): mb.box(-.235, .235, -.018, .012, 0, .305, K, faces="xXyYZ"); front(mb, "ui_pharm", 0, .012, .0126, w=.45, h=.284)
        for x0, k in ((-.62, 5), (1.75, 6)): mb.box(x0 - .21, x0 + .21, -.32, -.12, h, h + .07, "@teal", faces="xXyYZ"); [mb.box(x0 - .182 + i * .075, x0 - .138 + i * .075, -.285, -.155, h + .06, h + .185 + .02 * (i % 2), "@m_white", faces="xXyYZ") for i in range(k - 1)]
        mb.box(-2.30, -2.10, -.29, -.11, h, h + .12, "@lgray", faces="xXyYZ"); mb.box(2.10, 2.25, -.26, -.16, h, h + .07, "@amber", faces="xXyYZ")
    # staff side: shelves behind the front, drawers
    mb.quad((-w / 2 + .02, yf - .031, .10), (w / 2 - .02, yf - .031, .10), (w / 2 - .02, yf - .031, h - .04), (-w / 2 + .02, yf - .031, h - .04), "@panel"); mb.box(-w / 2 + .02, w / 2 - .02, yb + .01, yf - .03, .10, .12, WH, faces="yZ")
    if L < 2:
        for x in np.linspace(-w / 2, w / 2, 6)[1:-1]: mb.box(x - .009, x + .009, yb + .01, yf - .03, .12, h - .04, WH, faces="xXy")
        mb.box(-w / 2 + .02, w / 2 - .02, yb + .06, yf - .03, .56, .575, WH, faces="yzZ")
        for i in (0, 3):                                     # drawers
            x0 = -w / 2 + i * 1.0 + .015
            for k, (z0, z1_) in enumerate(((.13, .42), (.43, .72), (.73, 1.10))): mb.box(x0, x0 + .97, yb - .004, yb + .012, z0, z1_, WH, bev=b); mb.box(x0 + .38, x0 + .59, yb - .022, yb - .012, z1_ - .06, z1_ - .048, ST)
    else:                                                    # the same from afar: compartments, shelf, drawer fronts
        for x in np.linspace(-w / 2, w / 2, 6)[1:-1]: mb.box(x - .009, x + .009, yb + .01, yf - .03, .12, h - .04, WH, faces="xXy")
        mb.box(-w / 2 + .02, w / 2 - .02, yb + .06, yf - .03, .56, .575, WH, faces="yZ")
        for i in (0, 3):
            x0 = -w / 2 + i * 1.0 + .015; mb.box(x0, x0 + .97, yb + .012, yb + .02, .12, 1.10, "@m_dgray", faces="y")
            for z0, z1_ in ((.13, .42), (.43, .72), (.73, 1.10)): mb.box(x0, x0 + .97, yb - .004, yb + .012, z0, z1_, WH, faces="xXyZ"); mb.box(x0 + .38, x0 + .59, yb - .006, yb - .0045, z1_ - .062, z1_ - .046, ST, faces="y")
    rs = random.Random(17)                                   # goods waiting in the open compartments
    for i in (1, 2, 4):
        for z in (.12, .575):
            x = -w / 2 + i * 1.0 + .12
            while x < -w / 2 + (i + 1) * 1.0 - .12: q, e, hh = rs.random(), rs.uniform(-8, 8), rs.uniform(.12, .22); (rxbag(mb, x, -.12, z, 180 + e) if q < .5 else cardboard_box(mb, x + .02, -.10, z, .16, .2, hh, 180) if q < .75 else None); x += .185 if q < .75 else .13
# ------------------------------------------------------------------------------------------------ medicine shelf
MED = ("plaque_friday", "nope", "sinus_times", "snooze_button", "boo_boo")
def goods(mb, name, x, y, z, yaw=0):
    w, h, d = au.pkg_size(name); f, s_, t = (au.pkg(name, k) for k in ("front", "side", "top"))
    with mb.at((x, y, z), (0, 0, yaw)): mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "pkg", faces="xXYZ" if mb.lod == 0 else "YZ", rects={"Y": f, "X": s_, "x": s_, "Z": t})
    return w, h
def med_shelf(mb):
    L = mb.lod; w, d, H = 1.2, .38, 2.18; b = B(mb, .003); r = random.Random(8); mb.dirt = .08
    for s in (-1, 1): mb.box(s * (w / 2 - .011) - .011, s * (w / 2 - .011) + .011, -d / 2, d / 2, 0, H, WH, faces="xXYyZ", bev=b)
    mb.box(-w / 2 + .02, w / 2 - .02, -d / 2, -d / 2 + .012, .08, H, WH, faces="yY", mats={"Y": "@m_dgray"} if L == 2 else None); mb.box(-w / 2 + .02, w / 2 - .02, -d / 2 + .02, d / 2 - .03, 0, .08, "@kick", faces="Y"); mb.box(-w / 2 + .02, w / 2 - .02, -d / 2, d / 2, H - .02, H, WH, faces="YzZ")
    Z = (.08, .42, .70, .925, 1.145, 1.365, 1.585, 1.80, 1.985); K_ = ("bin", "box", "rx", "med", "rx", "med", "rx", "med", "stock"); x0, x1 = -w / 2 + .03, w / 2 - .03
    for i, z in enumerate(Z): mb.box(x0 - .008, x1 + .008, -d / 2 + .01, d / 2 - .01, z, z + .016, WH, faces="YzZ", bev=0); L < 2 and mb.box(x0 - .008, x1 + .008, d / 2 - .012, d / 2 - .004, z + .012, z + .030, "@lgray", faces="YZ")
    for i, (z, kd) in enumerate(zip(Z, K_)):
        z += .016
        if L == 2:
            if kd == "bin": [mb.box(x0 + .15 + q * .375 - .16, x0 + .15 + q * .375 + .16, -.12, .16, z, z + .16, c, faces="YZ") or front(mb, "dc_rx_" + "abc"[q], x0 + .15 + q * .375, z + .03, .162, w=.10) for q, c in enumerate(("@teal", "@blue", "@teal"))]; continue
            if kd == "box": [mb.box(x0 + .13 + q * .27 - .12, x0 + .13 + q * .27 + .12, -.12, .14, z, z + (.20, .16, .22, .20)[q], "cardboard", faces="YZ") or front(mb, "dc_rx_" + "abc"[q % 3], x0 + .17 + q * .27, z + .06, .142, w=.12) for q in range(4)]; continue
        if kd == "bin":
            x = x0 + .15
            for c in ("@teal", "@blue", "@teal"): bin_(mb, x, .02, z, .32, .28, .16, c, "dc_rx_" + "abc"[int(x * 9) % 3]); [rxbag(mb, x - .10 + q * .065, .02 + r.uniform(-.02, .02), z + .01, 90 + r.uniform(-8, 8), w=.15, h=.23) for q in range(4)] if L == 0 and c == "@teal" else None; x += .375
        elif kd == "box": x = x0 + .13; [cardboard_box(mb, x + q * .27 + r.uniform(-.01, .01), .0, z, .24, .28, (.20, .16, .22, .20)[q], r.uniform(-4, 4), "dc_rx_" + "abc"[q % 3]) for q in range(4)]
        elif kd == "med":
            x = x0 + .01; k = i
            while x < x1 - .11:
                nm = MED[k % 5]; ww = au.pkg_size(nm)[0]; nx = 3 if ww < .08 else 2; tall = au.pkg_size(nm)[1]
                for q in range(nx):
                    x += ww / 2
                    if r.random() < .93:
                        goods(mb, nm, x, .10 + r.uniform(-.006, .006), z, r.uniform(-3, 3))
                        if L == 0 and tall < .085 and r.random() < .75: goods(mb, nm, x + r.uniform(-.003, .003), .10 + r.uniform(-.006, .006), z + tall + .0005, r.uniform(-4, 4))
                    x += ww / 2 + .004
                k += 1; x += .010
        elif kd == "stock":                                  # white stock bottles
            x = x0 + .05
            while x < x1 - .04: r.random() < .90 and amber(mb, x, .06 + r.uniform(-.01, .01), z, r.uniform(-20, 20), r=.036, h=.105, cap="@white", col="@m_white", segs=8); x += .080
        else:
            step = .0505; x = x0 + .035; gap = r.randrange(4, 14)
            for q in range(22):
                if q != gap and r.random() < .95: p = (x + q * step, .115 + r.uniform(-.008, .008), z, r.uniform(-24, 24)); (L < 2 or q % 2 == 0) and amber(mb, *p, h=.062 + .014 * (i % 3), segs=8, cap="@white" if (q // 5 + i) % 4 else "@blue", r=.023 if L < 2 else .034)
    if L < 2: [front(mb, "dc_rx_" + "abc"[k % 3], x0 + .16 + .42 * q, z + .002, d / 2 - .0035, w=.05, h=.026) for k, z in enumerate((Z[2], Z[4], Z[6])) for q in range(3)]
# ------------------------------------------------------------------------------------------------ waiting room chairs
def shell(mb, w, col):
    """One molded seat, origin at the seat's middle on the beam line."""
    L = mb.lod; nu, nv = ((6, 13) if L == 0 else (3, 7) if L == 1 else (1, 4)); keep = ((0, 1, 3, 5, 6, 7, 9, 10), (1, 3, 5, 6, 9))[max(0, L - 1)]; S = [(.235, -.035), (.245, .002), (.20, .022), (.08, .006), (-.06, -.002), (-.15, .014), (-.205, .085), (-.225, .20), (-.245, .33), (-.262, .400), (-.275, .408)] ; P = [Vector((0, y, z)) for y, z in S]; ln = [0.0]
    for a, c in zip(P, P[1:]): ln.append(ln[-1] + (c - a).length)
    def at(v):
        if L: j = min(len(keep) - 2, int(v * (len(keep) - 1) + 1e-6)); a_, b_ = keep[j], keep[j + 1]; v = (ln[a_] + (ln[b_] - ln[a_]) * (v * (len(keep) - 1) - j)) / ln[-1]          # fewer rows, but always at the bends
        q = v * ln[-1]; i = min(len(P) - 2, max(0, sum(k <= q for k in ln) - 1)); return P[i].lerp(P[i + 1], min(1, (q - ln[i]) / (ln[i + 1] - ln[i])))
    def f(u, v, off=0.0):
        p = at(v); s = 2 * u - 1; k = .80 + .20 * math.sin(math.pi * min(1, .12 + v * .92)); ww = w / 2 * (1 - .10 * v ** 6) * (.94 + .06 * k); c = .028 * abs(s) ** 2.4 * math.sin(math.pi * min(1, .10 + .9 * v)); t = (at(min(1, v + .02)) - at(max(0, v - .02))).normalized(); n = Vector((0, -t.z, t.y)) * (1 if True else -1); n = n if n.z + n.y * .3 > 0 else -n
        return p + Vector((-s * ww, 0, 0)) + n * (c - off)
    mb.grid(nu, nv, lambda u, v: f(u, v), col, rect=(0, 0, w * 2, 1.7), smooth=80); mb.grid(nu, nv, lambda u, v: f(1 - u, v, .009), col, rect=(0, 0, w * 2, 1.7), smooth=80)
    if L < 3:                                                # closed rim
        E = [(u / nu, 0) for u in range(nu + 1)] + [(1, v / nv) for v in range(1, nv + 1)] + [(u / nu, 1) for u in range(nu - 1, -1, -1)] + [(0, v / nv) for v in range(nv - 1, 0, -1)]
        for a, c in zip(E, E[1:] + E[:1]): mb.quad(f(*c), f(*a), f(*a, .009), f(*c, .009), col, smooth=80)
def chair_row(mb):
    L = mb.lod; b = B(mb); mb.dirt = .25; cols = ("dp_pl_evergreen", "dp_pl_evergreen", "dp_pl_orange", "dp_pl_evergreen")
    for i in range(4):
        x = -.735 + i * .49
        with mb.at((x, .035, .445)): shell(mb, .455, cols[i])
        if L < 2: mb.box(x - .10, x + .10, -.10, .13, .405, .425 if L == 0 else .418, "@charcoal", faces="xXyYzZ")
    mb.box(-.98, .98, -.03, .03, .345, .405, "@charcoal", bev=b)
    for x in (-.735, .735):
        mb.box(x - .025, x + .025, -.022, .022, .05, .35, "@charcoal", faces="xXyY", bev=b); mb.tube(bend([(x, .27, .015), (x, .24, .045), (x, -.24, .045), (x, -.27, .015)], .03, 2), .021, ST, 8); [mb.cyl((x, y, 0), (x, y, .02), .022, K, 10) for y in (-.265, .265)]
    if L == 2: [(mb.box(x - .02, x + .02, -.10, .19, .63, .655, K, faces="xXyYZz"), mb.box(x - .012, x + .012, -.012, .012, .40, .63, ST, faces="xXyY")) for x in (-.992, .992)]
    if L < 2:
        for x in (-.98, -.0, .98):                           # arm rests at the ends and in the middle
            if x == 0: continue
            s = 1 if x > 0 else -1; mb.tube(bend([(x, .0, .375), (x + s * .012, .0, .60), (x + s * .012, .16, .635)], .04, 3), .012, ST, 7); mb.box(x + s * .012 - .02, x + s * .012 + .02, -.10, .19, .630, .655, K, bev=B(mb, .008))
T = dict(pharm_counter=lambda: ship("pharm_counter", pharm_counter, (10, 24, 1e9)), med_shelf=lambda: ship("med_shelf", med_shelf, (7, 16, 1e9)), chair_row=lambda: ship("chair_row", chair_row, (9, 20, 1e9)))
if __name__ == "__main__": run(T)
