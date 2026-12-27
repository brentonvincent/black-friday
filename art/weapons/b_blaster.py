"""Dart Blaster - the wonder weapon. The purple and lime foam-dart toy from the toy aisle (pump action, no batteries, ages 8+) after a long night at the
workbench: three copper coils around the barrel, a bank of capacitors under cable ties, a plasma tube on top, a cordless-drill battery in the stock.
12 darts in a rotating drum. Glow = the cyan the game uses for darts. Also builds eq_dart."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
want = lambda n: ONLY is None or n in ONLY

BZ, DZ, PR = 84.0, 34.0, 50.0                                            # barrel axis, drum axis, pitch circle of the darts
SIGHT = 150.0; Y0, Y1 = 92.0, 180.0                                      # drum from .. to


def dart(g, part, at, key="d", uv=1.0, seg=18, cup=((33.5, 4.8), (37.6, 6.6), (41.5, 9.8), (44.8, 10.9), (43.6, 8.4), (41.0, 4.6), (40.6, 0))):
    """90 mm foam dart pointing along +Y, middle at `at`: suction cup, glowing collar, foam body with a few turns of copper wire, coin cell in the tail."""
    x, y, z = at; A = lambda ob, mat, tag, sh, u=1.0, **k: g.add(part, ob, mat, tag=tag, share=f"{key}_{sh}", uv=u * uv, **k)
    A(lathe(cup, (x, y, z), seg=seg), "rubber_cup", "cup", "cup", 1.1)
    A(lathe([(25.8, 10.2), (32.8, 10.2), (34.2, 5.2)], (x, y, z), seg=seg), "glow", "dartglow", "glow", .8)
    A(lathe([(-43.6, 6.0), (-45, 7.0), (-45, 9.6), (-44, 10.6), (25, 10.6), (26, 9.6)], (x, y, z), seg=seg), "foam_dart", "foam", "foam", 1.0); A(lathe([(-42.6, 0), (-42.6, 6.4)], (x, y, z), seg=seg), "steel_bright", "cell", "cell", .8)
    A(lathe([(2, 10.4), (2.6, 11.2), (15.4, 11.2), (16, 10.4)], (x, y, z), seg=seg), "winding", "wire", "wire", .9)


if want("wpn_blaster"):
    g = Gun("wpn_blaster")
    g.part("mag", (0, 136, DZ)); g.part("dart", (0, 136, BZ)); g.part("coil", (0, 304, BZ)); g.part("trigger", (0, 46, 36))
    P, L, M, K = "toy_purple", "toy_lime", "toy_magenta", "printed"

    # -------------------------------------------------------------- toy shell: round body over the drum, D-shaped stock, trigger guard, all one mould
    body = s_ext([(-66, 58, 22), (-64, 118, 28), (-20, 131, 30), (210, 131, 14), (247, 121, 18), (247, 14, 14), (236, 6, 10), (206, 6, 10), (196, 16, 6), (194, 60, 6), (190, 99, 4), (84, 99, 4), (84, 36, 6), (20, 33, 10), (-30, 42, 14)], -32, 32, r=13, half=swell([6, 40, 62, 100, 131], [23, 27, 32, 32, 25], 24, 2))
    stock = s_ext([(-40, 121, 20), (-150, 121, 40), (-262, 116, 14), (-271, 100, 14), (-271, -36, 16), (-250, -42, 14), (-234, -26, 16), (-231, 46, 20), (-214, 63, 20), (-120, 66, 30), (-50, 58, 10)], -23, 23, r=10.5, half=swell([-280, -200, -110, -50], [22.5, 21, 21.5, 26], 50))
    PROF = [(0, 27, 29, 16), (.2, 22.5, 25, 16.2), (.5, 24.5, 26, 16.8), (.85, 24, 26, 16.4), (1, 27, 29, 17.2)]; A0, A1 = (0, 13, 44), (0, -25, -62); grip = s_grip(A0, A1, PROF, 2.3, 7)
    guard = s_path([(0, 80, 40), (0, 85, 16), (0, 76, -9), (0, 50, -17), (0, 22, -13), (0, 6, -8)], [7, 6.0, 5.8, 5.8, 6.2, 7], k=2, step=8); flat = lambda f, k: (lambda p: f(p * np.array((k, 1, 1))) )
    solid = s_add(s_add(s_add(body, stock, k=16), grip, k=12), flat(guard, .82), k=7)
    drumroom = s_cyl((0, 87, DZ), (0, 193, DZ), 68.5, .8); bore = s_cyl((0, 180, BZ), (0, 260, BZ), 17.2, .5); axle = s_cyl((0, 190, DZ), (0, 198, DZ), 9, .5)
    SCREWS = [(-252, 104), (-252, -22), (-170, 102), (-66, 82), (212, 112), (222, 28), (66, 112), (170, 115)]
    wells = lambda: [cyl((-40, y, z), 5.0, 22.5, "X", 16) for y, z in SCREWS]
    window = prism(fillet([(-24, 66, 3), (58, 63, 2), (61, 104, 4), (12, 108, 2), (-22, 105, 3)]), 19, 50); vents = lambda d: [prism(fillet([(-128 - 11 * k, 108, 2.2), (-123 - 11 * k, 108, 2.2), (-131 - 11 * k, 80, 2.2), (-136 - 11 * k, 80, 2.2)], tol=.1), *((d, 50) if s > 0 else (-50, -d))) for k in range(4) for s in (-1, 1)]
    shell = s_sub(solid, drumroom, bore, axle, s_box((-6, 30, 26), (6, 70, 60), 1), k=.9)
    mold(g, "body", shell, (-34, -272, -76), (34, 248, 132), P, vox=1.45, tris=3700, cuts=[window, *vents(18.2), *wells()], tag="shell", uv=1.05)
    # lime comet panel along each side and lime butt pad, sitting a millimetre proud of the shell
    comet = s_ext([(-226, 111, 6), (-130, 112, 40), (-70, 100, 40), (-26, 58, 14), (-40, 52, 6), (-74, 70, 30), (-130, 92, 40), (-228, 97, 3)], -50, 50, r=.4); pan = s_sub(s_and(s_grow(solid, 1.1), comet, k=.8), s_grow(solid, -2.6), s_box((-14, -300, -100), (14, 300, 200), .2), k=.5); mold(g, "body", pan, (-36, -234, 44), (36, -16, 122), L, vox=.9, tris=1250, cuts=[*vents(10), *wells()], tag="panel", uv=1.0)
    butt = s_sub(s_and(s_grow(stock, 3.0), s_box((-60, -290, -60), (60, -260, 130), 2), k=2.5), s_grow(stock, -3), k=.5); mold(g, "body", butt, (-28, -277, -46), (28, -257, 122), L, vox=1.4, tris=800, tag="butt", uv=.8)
    def phillips(at, s, d=8.6): o = lathe([(-1, 0), (-1, d / 2), (.6, d / 2), (1.9, d * .36), (2.5, 0)], axis="Z", seg=10); cut(o, box((0, 0, 2.2), (d * .62, 1.3, 2.4)), box((0, 0, 2.2), (1.3, d * .62, 2.4))); return rot(place(o, at, (s, 0, 0)), 23 * (at[1] % 7), "X", at)
    for y, z in SCREWS: g.add("body", phillips((-18.6, y, z), -1), "steel", share="ph", tag="screw", uv=1.1)                # like every toy: all screws on one side

    # grip wrapped in racket tape
    ax = np.array(A1, float) - A0; Lg = np.linalg.norm(ax); ax /= Lg; e1 = np.cross(ax, (1, 0, 0)); fat = s_grow(grip, 1.5)
    def tape(p): d = p - np.array(A0); t = d @ ax; a = np.arctan2(d[:, 0], d @ e1) / (2 * math.pi); q = t / 17.5 + a; w = q - np.floor(q); return np.maximum(fat(p) - 1.0 * np.where(w < .88, 1 - w, .12 + (w - .88) / .12 * .88), np.maximum(t - Lg * .975, Lg * .26 - t))
    mold(g, "body", tape, (-24, -66, -80), (24, 48, 30), "griptape", vox=1.0, tris=1000, tag="tape", uv=1.0)
    g.extra["tape"] = [list(map(float, A0)), ax.tolist(), e1.tolist(), 17.5]
    tr = prism(fillet([(40, 40), (52, 40), (54, 28, 7), (50, 16, 10), (55, 2, 4), (50, -1.5, 3), (42.5, 10, 9), (39.5, 28, 8)]), -5.6, 5.6); g.add("trigger", tr, M, bevel=2.0, seg=2, tag="trigger")

    # -------------------------------------------------------------- drum: twelve tubes in a flower shape, lime front and back plates
    n = 60; out = []
    for k in range(n):
        a = 2 * math.pi * k / n; m = (a + math.pi / 12) % (math.pi / 6) - math.pi / 12; r = PR * math.cos(m) + math.sqrt(max(14.6 ** 2 - (PR * math.sin(m)) ** 2, 9.0)); out.append((r * math.sin(a), DZ + r * math.cos(a)))
    hub = prism(out, Y0 + 4, Y1 - 4, "Y"); holes = lambda y0, y1, r: [cyl((PR * math.sin(math.pi / 6 * k), y0, DZ + PR * math.cos(math.pi / 6 * k)), r, y1 - y0, "Y", 12) for k in range(12)]
    cut(hub, *holes(60, 220, 11.5)); cut(hub, tube((0, Y0 + 32, DZ), 80, 47.0, 44, "Y", 60)); g.add("mag", hub, P, tag="drum", uv=1.0)
    for y0, y1 in ((Y0, Y0 + 5), (Y1 - 5, Y1)): pl = prism([(p[0] * 1.02, DZ + (p[1] - DZ) * 1.02) for p in out], y0, y1, "Y"); cut(pl, *holes(60, 220, 11.9)); g.add("mag", pl, L, bevel=.9, tag="plate", uv=1.0, where=lambda c: math.hypot(c[0], c[2] - DZ) > PR + 11.95 or min(math.hypot(c[0] - PR * math.sin(math.pi / 6 * k), c[2] - DZ - PR * math.cos(math.pi / 6 * k)) for k in range(12)) > 12.6)
    g.add("mag", lathe([(Y0 - 6, 0), (Y0 - 6, 11), (Y0 - 4, 15), (Y0 - .5, 19), (Y0 + 1, 19)], (0, 0, DZ), seg=30), M, tag="hub"); g.add("mag", lathe([(Y1 - 1, 24), (Y1 + 1, 24), (Y1 + 4, 14), (Y1 + 9, 8.4), (Y1 + 10, 0)], (0, 0, DZ), seg=30), M, tag="hub")
    for k in range(1, 12): dart(g, "mag", (PR * math.sin(math.pi / 6 * k), 136, DZ + PR * math.cos(math.pi / 6 * k)), seg=12, cup=((33.5, 4.8), (38.6, 7.4), (44.8, 10.9), (42.8, 7.4), (40.6, 0)))
    dart(g, "dart", (0, 136, BZ))

    # -------------------------------------------------------------- barrel, three copper coils between printed plates (part coil), glowing tube inside
    g.add("body", lathe([(0, 14.6), (0, 17), (230, 17), (230, 14.6)], (0, 186, BZ), seg=28, closed=True), "toy_white", tag="barrel", uv=.7)
    CY = 252.0
    for k in range(4):
        y = CY + 31.4 * k; o = [(r * math.cos(a), BZ + r * math.sin(a)) for a, r in ((math.pi / 24 * j, 43.0 if j % 12 not in (0, 1, 11) else 46.5) for j in range(48) if j % 4 == 0 or j % 12 in (1, 2, 10, 11))]; pl = prism(o, y, y + 4.2, "Y"); cut(pl, cyl((0, y - 5, BZ), 20, 16, "Y", 24), *[rot(prism(stadium(-7, BZ + 33, 7, BZ + 33, 3.2, 3), y - 5, y + 12, "Y"), 45 + 90 * j, "Y", (0, 0, BZ)) for j in range(4)]); g.add("coil", pl, K, tag="plate", uv=1.0)
    for k in range(3):
        y = CY + 31.4 * k + 9.8; g.add("coil", lathe([(0, 27), (0, 37.6), (1.4, 39.4), (14.8, 39.4), (16.2, 37.6), (16.2, 27)], (0, y, BZ), seg=34, closed=True), "winding", tag="winding", uv=1.15)
    g.add("coil", lathe([(CY - 2, 18.4), (CY - 2, 25.4), (CY + 100.4, 25.4), (CY + 100.4, 18.4)], (0, 0, BZ), seg=30, closed=True), "glow", tag="glowtube", uv=.7)
    for j in range(4):
        a = math.radians(45 + 90 * j); g.add("coil", cyl((44.5 * math.cos(a), CY - 6, BZ + 44.5 * math.sin(a)), 2.3, 112, "Y", 10), "steel_bright", share="rod", tag="rod", uv=.8)
        for y in (CY - 4.4, CY + 102): g.add("coil", place(prism(ngon(0, 0, 4.4, 6, 0), 0, 3.4, "Z"), (44.5 * math.cos(a), y + (3.4 if y < 300 else 0), BZ + 44.5 * math.sin(a)), (0, -1 if y < 300 else 1, 0)), "steel_bright", share="nut", tag="rod")

    # nose collar, horn, toy front sight, pump tube with its handle
    nose = s_add(s_cyl((0, 356, BZ), (0, 380, BZ), 41, 6), s_ext([(357, 60, 5), (379, 60, 5), (379, 12, 8), (357, 12, 8)], -21, 21, r=7), s_box((-10, 358, 110), (10, 378, 133), 5), k=10); mold(g, "body", s_sub(nose, s_cyl((0, 340, BZ), (0, 400, BZ), 17.2, .5), k=.8), (-42, 355, 8), (42, 381, 135), P, vox=1.3, tris=900, tag="nose", uv=1.0)
    g.add("body", lathe([(0, 17.2), (0, 27), (3, 29.5), (22, 31.5), (44, 36.5), (58, 43.5), (62, 43.0), (60, 38), (44, 31.0), (24, 24.0), (8, 17.2)], (0, 379, BZ), seg=40, closed=True), L, tag="horn", uv=1.05)
    lp = [(57 + 6.2 * math.cos(a) * 1.05, 42.0 + 6.0 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 10)[:-1]]; g.add("body", lathe(lp, (0, 382.4, BZ), seg=36, closed=True), M, tag="lip", uv=1.1)
    fs = prism(fillet([(358, 128, 3), (378, 128, 3), (376, SIGHT - 2, 3), (371, SIGHT + .34, 2), (366, SIGHT - 4, 4)]), -3.0, 3.0); g.add("body", fs, M, bevel=1.4, seg=2, tag="front"); g.add("body", cyl((0, 364.6, SIGHT - 3.6), 1.6, 4, "Y", 10), "paint_white", tag="front", material="wpn_glow_cyan")
    g.add("body", cyl((0, 240, 27), 11.5, 124, "Y", 28, .5), M, tag="pumptube", uv=.7)
    hb = s_ext([(246, 41, 8), (338, 41, 8), (346, 28, 12), (338, -8, 14), (322, -15, 10), (262, -15, 10), (246, -8, 14), (238, 28, 12)], -23, 23, r=9.5, half=swell([-15, 5, 28, 41], [18, 21.5, 23, 19], 14, 2))
    def pump(p): y, z = p[:, 1], p[:, 2]; k = (y - 256) / 12.4; t = np.abs(k - np.floor(k) - .5) * 2; gr = np.clip((t - .30) / .4, 0, 1); gr = gr * gr * (3 - 2 * gr); return hb(p) + 2.8 * gr * np.clip((y - 254) / 5, 0, 1) * np.clip((330 - y) / 5, 0, 1) * np.clip((26 - z) / 6, 0, 1)
    mold(g, "body", s_sub(pump, s_cyl((0, 220, 27), (0, 360, 27), 11.9, .5), k=1), (-26, 236, -17), (26, 348, 43), L, vox=1.25, tris=1150, tag="pump", uv=1.0)
    def clampband(y, z, r, w=8.0, screw=1):                                       # worm-drive hose clamp
        g.add("body", tube((0, y - w / 2, z), r + .9, r - .3, w, "Y", 36), "steel_bright", tag="clamp"); g.add("body", rot(box((0, y, z + r + 3.0), (13, w + 1.6, 6.4)), 52 * screw, "Y", (0, y, z)), "steel_bright", bevel=1.2, tag="clamp"); g.add("body", rot(place(prism(ngon(0, 0, 4.0, 6, 0), 0, 5, "Z"), (6.4, y, z + r + 3.2), (1, 0, 0)), 52 * screw, "Y", (0, y, z)), "steel", bevel=.4, tag="clamp")
    clampband(351.5, 27, 11.6, 7, -1)
    for s in (-1, 1):                                                    # perforated steel strap holding front and back together
        b = prism(fillet([(216, 110, 5), (372, 110, 5), (372, 124, 5), (216, 124, 5)]), 0, 1.9); cut(b, *[cyl((-3, 224 + 12.6 * k, 117), 2.6, 9, "X", 6) for k in range(12)]); move(b, (31.6 if s > 0 else -33.5, 0, 0)); g.add("body", b, "galv", tag="strap", uv=1.1)
        for y in (224, 362.6): g.add("body", bolt((s * 33.3, y, 117), (s, 0, 0), 8.4, 3.4), "steel_bright", share="sb", tag="bolt")

    # -------------------------------------------------------------- capacitors on the left, printed tray, copper bars, cable ties
    CX, CZ, CR = -48.6, 55.0, 15.4; CYS = (-41.0, -7.6, 25.8)
    ty = prism(fillet([(CX - 17.6, -58, 12), (-26, -58, 2), (-26, 43, 2), (CX - 17.6, 43, 12)]), CZ - 5, CZ + 7, "Z"); cut(ty, *[cyl((CX, y, CZ), CR + .4, 20, "Z", 26) for y in CYS]); g.add("body", ty, K, bevel=.8, tag="tray")
    for i, y in enumerate(CYS):
        g.add("body", lathe([(-3, 0), (-3, CR - 1), (-1.6, CR), (47, CR), (48.6, CR - .4), (49.4, CR - 1.8), (48.6, CR - 2.6), (48.2, CR - 3.4), (48.4, 0)], (CX, y, CZ), "Z", 26), "capcan", tag="cap", share="cap", uv=1.25)
        for d in (-5.4, 5.4): g.add("body", bolt((CX, y + d, CZ + 48.4), (0, 0, 1), 7.4, 4.4), "brass", share="term", tag="term")
    for a, b in ((0, 1), (1, 2)): bar = prism(fillet([(CX - 4.4, CYS[a] + 1.0, 4), (CX + 4.4, CYS[a] + 1.0, 4), (CX + 4.4, CYS[b] - 1.0, 4), (CX - 4.4, CYS[b] - 1.0, 4)]), CZ + 48.6, CZ + 50.4, "Z"); g.add("body", bar, "copper", bevel=.3, tag="bar", uv=1.2)
    loop = [(CX + (CR + .9) * math.cos(t), (CYS[0] if math.sin(t) < 0 else CYS[2]) + (CR + .9) * math.sin(t)) for t in np.linspace(-math.pi, math.pi, 33)[:-1]]
    for z in (CZ + 14, CZ + 38): g.add("body", band([(x, y, z) for x, y in loop], 4.8, 1.3), "tie", tag="tie", uv=.8); g.add("body", box((CX - CR - 2.6, CYS[1] + (9 if z > 80 else -14), z), (5.6, 6.6, 7.2)), "tie", bevel=.8, tag="tie"); g.add("body", prism(fillet([(CYS[1] + (12 if z > 80 else -11), z - 2.2, 1), (CYS[1] + (26 if z > 80 else 6), z - 2.2, 1), (CYS[1] + (26 if z > 80 else 6), z + 2.2, 1), (CYS[1] + (12 if z > 80 else -11), z + 2.2, 1)]), CX - CR - 4.4, CX - CR - 3.2), "tie", bevel=.2, tag="tie")

    # -------------------------------------------------------------- plasma tube on top left in two clips
    TX, TZ, TA, TB = -23.5, 141.0, -4.0, 142.0                      # far enough left that both dots of the rear sight stay in view
    g.add("body", lathe([(TA + 8, 0), (TA + 8, 6.6), (TA + 12, 7.6), (TB - 12, 7.6), (TB - 8, 6.6), (TB - 8, 0)], (TX, 0, TZ), seg=24), "plasma", tag="plasma", uv=1.2)
    g.add("body", lathe([(TA + 6, 11.0), (TA + 6, 11.6), (TB - 6, 11.6), (TB - 6, 11.0)], (TX, 0, TZ), seg=28, closed=True), "glass_dark", material="glass", tag="tubeglass")
    for y, u in ((TA, 1), (TB, -1)): g.add("body", lathe([(y, 0), (y, 6), (y + 1.4 * u, 8), (y + 1.6 * u, 11.4), (y + 3 * u, 12.8), (y + 15 * u, 12.8), (y + 16 * u, 12.0), (y + 16 * u, 0)] if u > 0 else [(y - 16, 0), (y - 16, 12.0), (y - 15, 12.8), (y - 3, 12.8), (y - 1.6, 11.4), (y - 1.4, 8), (y, 6), (y, 0)], (TX, 0, TZ), seg=24), "alu_raw", tag="tubecap", uv=1.2)
    for y in (TA + 9, TB - 9): c = tube((TX, y - 5, TZ), 14.4, 12.8, 10, "Y", 22); cut(c, box((TX, y, TZ + 15), (16, 20, 16))); join(c, prism(fillet([(TX - 7, 106), (TX + 9, 118), (TX + 6, TZ - 12.2, 2), (TX - 6, TZ - 12.2, 2)]), y - 5, y + 5, "Y")); g.add("body", c, K, bevel=.5, tag="clip")

    # -------------------------------------------------------------- meter and arming switch facing the player, toy rear sight
    mt = prism(fillet([(-19, 0, 4), (19, 0, 4), (19, 29, 6), (-19, 29, 6)]), 0, 20, "Y"); cut(mt, prism(fillet([(-15.6, 8.6, 2.5), (15.6, 8.6, 2.5), (15.6, 25.6, 4), (-15.6, 25.6, 4)]), -4, 2.4, "Y")); fc = prism(fillet([(-15.6, 8.6, 2.5), (15.6, 8.6, 2.5), (15.6, 25.6, 4), (-15.6, 25.6, 4)]), 2.3, 3.2, "Y"); at = lambda ob: move(rot(ob, -24, "X"), (5, -58, 113.5))
    g.add("body", at(mt), "plastic_black", bevel=1.2, seg=2, tag="meter", uv=1.3); g.add("body", at(fc), "paper", tag="dial", uv=2.2); g.add("body", at(prism(fillet([(-15.4, 8.8, 2.5), (15.4, 8.8, 2.5), (15.4, 25.4, 4), (-15.4, 25.4, 4)]), .7, 1.3, "Y")), "glass_dark", material="glass", tag="meterglass")
    nd = prism([(-.5, -1), (.5, -1), (.24, 11.2), (-.24, 11.2)], 1.6, 2.1, "Y"); rot(nd, 40, "Y"); g.add("body", at(move(nd, (0, 0, 10.4))), "paint_red", tag="needle"); g.add("body", at(bolt((0, 0, 4.6), (0, -1, 0), 4.4, kind="slot")), "steel", tag="meter")
    for x in (-15.4, 15.4): g.add("body", at(bolt((x, 0, 4.4), (0, -1, 0), 3.6, kind="slot")), "steel", share="mts", tag="meter")
    sw = prism(rrect(0, 0, 15, 26, 2.5), 0, 5, "Z"); Q = lambda ob: move(rot(ob, 14, "X"), (31 - 6.5, -8, 127.4)); g.add("body", Q(sw), "plastic_black", bevel=.8, tag="switch", uv=1.2); g.add("body", Q(cyl((0, -2, 4.6), 5.0, 3.4, "Z", 18, .5)), "steel", tag="switch"); tl = lathe([(0, 2.0), (9, 2.1), (13, 2.9), (15.4, 2.6), (16.2, 0)], axis="Z", seg=12); g.add("body", Q(move(rot(tl, 24, "X"), (0, -2, 7))), "chrome", tag="switch", uv=1.2)
    cv = prism(fillet([(-10, 0, 1), (10, 0, 1), (10, 9, 4), (5.5, 14, 4), (-10, 14, 3)]), -6.4, 6.4); cut(cv, prism(fillet([(-12, -2), (8, -2), (8, 8, 3), (4.5, 12, 3), (-12, 12)]), -5.0, 5.0)); g.add("body", Q(move(rot(move(cv, (0, 10, 0)), 98, "X"), (0, 10.5, 5.5))), "plastic_red", bevel=.5, tag="cover", uv=1.2)
    rs = prism(sym([(0, 127), (12, 127), (12, SIGHT + 2, 3), (6.6, SIGHT + 2, 2), (4.4, SIGHT - 5, 3), (0, SIGHT - 5)]), 22, 34, "Y"); g.add("body", rs, L, bevel=1.4, seg=2, tag="rear"); [g.add("body", cyl((s * 8.6, 20.8, SIGHT - 3.4), 1.5, 3, "Y", 10), "paint_white", tag="rear", material="wpn_glow_cyan") for s in (-1, 1)]

    # -------------------------------------------------------------- drill battery in the stock, printed adapter
    ad = prism(fillet([(-212, 74, 3), (-128, 74, 3), (-128, 57, 3), (-212, 57, 3)]), -19, 19); g.add("body", ad, K, bevel=1.0, tag="adapter")
    bt = s_add(s_ext([(-224, 58, 5), (-122, 58, 5), (-120, 20, 7), (-126, 14, 5), (-222, 14, 5), (-226, 20, 7)], -36, 36, r=5), s_ext([(-216, 60, 3), (-130, 60, 3), (-130, 40, 3), (-216, 40, 3)], -28, 28, r=3), k=3); lat = s_box((-40, -196, 26), (40, -152, 42), 3)
    mold(g, "body", s_sub(bt, s_sub(lat, s_box((-33.6, -220, 0), (33.6, -120, 60), 1), k=.5), k=1), (-37, -227, 13), (37, -119, 62), "plastic_black", vox=1.35, tris=950, tag="battery", uv=1.0)
    for s in (-1, 1): bb = prism(fillet([(-190, 28, 3), (-158, 28, 3), (-158, 40, 3), (-190, 40, 3)]), 33.2, 36.2); bevel(bb, .7); cut(bb, *[box((36.8, -174 + 5 * k, 34), (2, 1.6, 20)) for k in range(-2, 3)]); g.add("body", bb if s > 0 else flip(bb), "plastic_red", tag="latch")

    # -------------------------------------------------------------- circuit board behind the sawn window, right side
    pc = prism([(-23, 66.5), (58, 64), (60, 103), (-21, 104)], 20.4, 22.0); g.add("body", pc, "pcb", bevel=.15, tag="pcb", uv=1.3)
    for y, z, w, h in ((-6, 92, 18, 12), (22, 90, 12, 12), (44, 74, 16, 9)): g.add("body", box((23.4, y, z), (3.2, w, h)), "chip", bevel=.3, tag="chip", uv=1.2)
    for i, (y, z) in enumerate(((-14, 75), (-6, 75), (2, 75), (10, 75))): g.add("body", lathe([(-3.4, 0), (-3.4, 1.4), (-2.6, 1.9), (2.6, 1.9), (3.4, 1.4), (3.4, 0)], (23.8, y, z), "Z", 10), "resistor", share="res", tag="res", uv=1.3)
    g.add("body", place(tube((0, 0, 0), 9, 4.6, 6.4, "Z", 24, 1.2), (22, 45, 92), (1, 0, 0)), "winding", tag="toroid", uv=1.2); g.add("body", place(cyl((0, 0, 0), 4.6, 10, "Z", 18, .7), (22, 24, 74), (1, 0, 0)), "capcan", tag="minicap", uv=1.2)
    for y in (30, 36): g.add("body", place(lathe([(0, 1.9), (3.4, 1.9), (4.9, 1.2), (5.4, 0)], axis="Z", seg=10), (22, y, 101), (1, 0, 0)), "glow", tag="led", share="led")

    # -------------------------------------------------------------- wires, silver tape, hot glue
    W = lambda pts, r, mat: g.add("body", wire(pts, r, 7, 12), mat, tag="wire", uv=.8, hard=64)
    W([(CX, CYS[2] + 5.4, CZ + 55), (CX, CYS[2] + 12, CZ + 66), (CX + 3, 74, CZ + 66), (-41, 150, 116), (-40, 206, 110), (-34, 240, 116), (-27, 252, 117)], 3.0, "wire_orange"); W([(CX, CYS[2] - 5.4, CZ + 55), (CX - 3, CYS[2] + 2, CZ + 69), (CX - 2, 66, CZ + 74), (-46, 150, 125), (-45, 212, 118), (-40, 268, 122), (-29, 283, 120)], 3.0, "wire_black")
    W([(CX, CYS[0] - 5.4, CZ + 55), (CX, CYS[0] - 13, CZ + 62), (CX + 8, CYS[0] - 17, CZ + 58), (-29, CYS[0] - 12, CZ + 46)], 2.6, "wire_red"); W([(CX, CYS[0] + 5.4, CZ + 53), (CX - .5, CYS[0] + 5, CZ + 66), (CX + 4, CYS[0] + 3, CZ + 79), (TX - 13, CYS[0] + 6, TZ + 1.5), (TX - 4, CYS[0] + 16, TZ + 1), (TX, TA - 9, TZ), (TX, TA + 2, TZ)], 2.2, "wire_black"); W([(TX, TB - 1, TZ), (TX, TB + 9, TZ), (TX - 4, TB + 24, TZ - 8), (-29, 176, 122), (-29, 190, 114)], 2.2, "wire_red")
    W([(-10, -204, 68), (-14, -222, 78), (-10, -219, 90), (-6, -206, 98)], 2.6, "wire_red"); W([(10, -204, 68), (15, -224, 76), (12, -221, 92), (6, -206, 100)], 2.6, "wire_black")
    for pts in ([(-41, 150, 116), (-46, 150, 125)], [(-40, 206, 110), (-45, 212, 118)]):
        c = np.mean(pts, axis=0); lo = [(c[0] + 5.2 * math.cos(t), c[1], c[2] + 8.4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]; g.add("body", band(lo, 3.4, 1.0, up=(0, 1, 0)), "tie", tag="tie", uv=.7); g.add("body", box((c[0] - 6.0, c[1], c[2] + 2), (3.6, 4.8, 5)), "tie", bevel=.5, tag="tie")
    tp = s_sub(s_and(s_grow(solid, .75), s_rot(s_box((-60, -112, 0), (60, -82, 200), .3), 7, "X", (0, -97, 90)), k=.5), s_grow(solid, -2), k=.4); mold(g, "body", tp, (-32, -122, 48), (32, -72, 126), "ducttape", vox=1.25, tris=700, tag="ducttape", uv=1.0)
    gl = s_add(s_ell((-29, -53, 101), (6, 9, 7)), s_ell((-28, 191, 113), (6, 8, 6)), s_ell((TX, TA + 9, 129), (13, 8, 4)), s_ell((TX - 2, TB - 9, 130), (12, 8, 4)), s_ell((-29, 40, 60), (5, 10, 6)), k=.5); mold(g, "body", gl, (-40, -64, 52), (-6, 202, 137), "glue", vox=1.3, tris=600, tag="glue", uv=.8)

    # -------------------------------------------------------------- sockets, stickers, wear
    g.socket("muzzle", (0, 449, BZ)); g.socket("eject", (-34, 136, 70), fwd=(-1, 0, .2)); g.socket("sight", (0, 100, 131)); g.socket("iron_eye", (0, -165, SIGHT)); g.socket("under", (0, 292, -15), up=(0, 0, -1)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 292, 12)); g.socket("stock", (0, -274, 34))
    g.label("fwoomp", (-29, 221, 78), "L", 44, 33, rot=8, reach=8, only="shell", wear=.45); g.label("fwoomp", (29, 221, 78), "R", 44, 33, rot=-8, reach=8, only="shell", wear=.4); g.label("fwoomp", (2, 196, 131), "T", 40, 30, reach=5, only="shell", wear=.45)
    g.label("ages", (-22, -244, 60), "L", 25, 25, reach=6, only="shell", wear=.35); g.label("not_a_toy", (14, 88, 131), "T", 9, 58, reach=5, only="shell", wear=.12)
    g.label("volt_pack", (-36, -173, 48), "L", 60, 13, reach=3, only="battery", wear=.3); g.label("volt_pack", (36, -173, 48), "R", 60, 13, reach=3, only="battery", wear=.3); g.label("no_lick", (CX - 17.6, -8, CZ + 1), "L", 58, 7.4, reach=3, only="tray", wear=.1)
    g.marks.append(dict(kind="glow", image="fwoomp_dial", at=(5, -56, 131), side=((0, -math.cos(math.radians(24)), math.sin(math.radians(24))), (1, 0, 0)), w=31.2, h=17, reach=8, only="dial", power=.75)); g.marks.append(dict(kind="sleeve", image="cap_print", at=(CX, CYS[2], CZ + 23), axis=(0, 0, 1), up0=(-1, -.4, 0), h=44, r=CR, only="cap", wear=.12, rough=.28, reach=.4))
    g.extra["emissive"] = {"dartglow": (.10, .80, 1.0), "glowtube": (.10, .74, 1.0), "led": (.10, .80, 1.0)}
    g.wear((0, 292, 10), 70, .8, "rub"); g.wear((0, 0, -10), 60, .8, "smudge"); g.wear((0, -262, 34), 90, .6, "rub"); g.wear((0, 436, BZ), 46, .9, "soot"); g.wear((0, 304, BZ), 60, .5, "soot"); g.wear((34, 40, 84), 40, .6, "dirt")
    g.extra.update(mid=(0, 60, 100), hold=dict(pos=(.100, .245, -.190), yaw=2.6, pitch=1.8, roll=-1.5))
    tidy(g, cams=((-105, -300, 230), (0, -190, 165))); g.finish(cull=False)

if want("eq_dart"):
    g = Gun("eq_dart", tex=512, lods=((1.0, 3.0), (.45, 9.0), (.18, 1e9))); g.parts["body"]["origin"] = (0, 33, 0); dart(g, "body", (0, 0, 0), key="e", seg=30); g.socket("tip", (0, 45, 0)); g.socket("tail", (0, -45, 0)); g.extra["emissive"] = {"dartglow": (.10, .80, 1.0)}; prop_views(g, (-8, -46, -8), (8, 46, 8), 1); tidy(g, cams=()); g.finish(cull=False)
