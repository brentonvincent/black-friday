"""Heavy: the welder of the crew. Split-leather apron with welded steel plates over it, a welding mask, gauntlets, an ammo crate on a tube frame and a steel feed chute. H = hard sheet, S = soft sheet."""
from kit import *
FAT = 1.
SUEDE = (.165, .083, .036); DARK = (.060, .034, .019)
hide_ = lambda **k: dict(dict(kind="leather", col=SUEDE, suede=.8, rough=.66, stitch=[7, 12], thread=(.30, .24, .13), stitch_len=6.5, burns=1., wrinkle=1.0, stains=[((.030, .021, .015), .36, 70), ((.050, .030, .018), .30, 18)]), **k)
belt_ = lambda **k: dict(dict(kind="leather", col=DARK, rough=.46, stitch=[5], thread=(.28, .22, .12), wrinkle=.2), **k)
OL, RAW, CUT = "paint_olive", "raw_steel", "cut_steel"


def seam(H, m, pts, only, part, r=3.8, seed=1, heat=30):
    """Hand weld along flat points, with its heat colors on the plates."""
    P = m.to(np.array(pts, float)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(L[-1] / 26)); q = np.stack([np.interp(np.linspace(0, L[-1], n + 1), L, P[:, k]) for k in range(3)], 1); H.add(part, sweep([tuple(p) for p in q + np.random.default_rng(seed).normal(0, .8, q.shape)], r, 5), RAW, tag="weld", uv=.75, hard=70); H.mark("heat", pts=[tuple(p) for p in q], w=heat, only=only)


def rivet(H, part, m, x, y, z, share="hrivet", mat="steel_worn"):
    q = m.to(np.array([[x, y, z]]))[0]; n = unit(m.to(np.array([[x, y, z + 1.]]))[0] - q); H.add(part, place(lathe([(0, 0), (0, 8.5), (3, 7.5), (5, 4), (5.6, 0)], axis="Z", seg=8), q, tuple(n)), mat, tag="rivet", share=share, hard=70)


def leather(S):
    T, Bk = big("torso", FAT), big("back", FAT); L = "hvy_apron"
    S.add(L, pad([(-176, -30, 20), (176, -30, 20), (190, 90, 60), (166, 250, 60), (128, 330, 50), (112, 428, 16), (-112, 428, 16), (-128, 330, 50), (-166, 250, 60), (-190, 90, 60)], on_tube(T, 3), 6, 1.5, 40, 0, 1, (66, 72)), "cloth", look=hide_(), tag="bib", uv=.8)
    S.add(L, pad([(-190, -34, 20), (190, -34, 20), (206, 90, 60), (184, 260, 60), (150, 340, 50), (132, 440, 20), (-132, 440, 20), (-150, 340, 50), (-184, 260, 60), (-206, 90, 60)], on_tube(Bk, 3), 6, 1.5, 40, 0, 1, (80, 84)), "cloth", look=hide_(), tag="back", uv=.62)
    Th = big("thigh", FAT); S.add("hvy_leg", pad([(-150, 20, 10), (78, 34, 10), (74, 200, 60), (62, 392, 26), (-96, 398, 26), (-134, 200, 60)], on_tube(Th, 9), 6, 1.5, 40, 0, 1, (52, 56)), "cloth", look=hide_(folds=1), tag="leg", uv=.8)
    a, n = over(104, -8, 170, 7, 11, grow=14); S.add("hvy_strap", ribbon(a, n, 58, 6), "cloth", look=belt_(), tag="strap", uv=.7, hard=50)
    U, F = big("upper", FAT), big("fore", FAT); r = np.radians(np.linspace(-180, 180, 15)[:-1]); ring = lambda Tb, ts, offs: np.array([Tb.at(np.full(14, float(t)), r, o) for t, o in zip(ts, offs)])
    S.add("hvy_sleeve", grid_solid(ring(U, (52, 96, 146, 196, 244, 284), (6, 10, 11, 10, 10, 9)), thick=5, name="slv", close=True), "cloth", look=hide_(folds=1, wrinkle=1.6), tag="sleeve", uv=.62, hard=80)
    S.add("hvy_cuff", grid_solid(ring(F, (88, 130, 172, 212, 240), (36, 27, 18, 9, 4)), thick=5, name="cuff", close=True, back=False), "cloth", look=hide_(stitch=[8, 14, 60], burns=1., wrinkle=1.2), tag="cuff", uv=.75, hard=80)
    A = np.linspace(28, 332, 21); C1 = np.array([[np.array((math.sin(math.radians(q)) * (112 + 10 * k), -28 + math.cos(math.radians(q)) * (106 + 8 * k), 1462 + 14 * (1 - math.cos(math.radians(q))) + 74 * k)) for q in A] for k in (0, .5, 1.)]); S.add("hvy_collar", grid_solid(C1, thick=6, name="collar", back=True), "cloth", look=hide_(), tag="collar", uv=.7, hard=60)
    # belt with a buckle, straps of the plates
    S.add("hvy_belt", hoop(T, 14, 52, 5, 12., 25), "cloth", look=belt_(stitch=[6]), tag="belt", uv=.6)


def plates(H, S):
    T, Bk = big("torso", FAT), big("back", FAT); m = on_tube(T, 17); P = "hvy_breast"; e = dict(slant=.35, arc_step=90)
    # breast plate: five pieces of sheet steel, cut, bent and welded by hand
    H.add(P, shell([(-74, 214, 5), (74, 214, 5), (74, 392, 5), (52, 404, 10), (-52, 404, 10), (-74, 392, 5)], m, 8, 0, 1, (80, 95), **e), OL, tag="plate"); H.add(P, shell([(74, 216, 5), (156, 224, 12), (168, 300, 16), (140, 372, 12), (112, 418, 12), (74, 400, 5)], on_tube(T, 15), 8, 0, 1, (48, 70), **e), OL, tag="plate"); H.add(P, shell([(-74, 216, 5), (-74, 400, 5), (-112, 418, 12), (-140, 372, 12), (-168, 300, 16), (-156, 224, 12)], on_tube(T, 15), 8, 0, 1, (48, 70), **e), OL, tag="plate")
    for sx in (-1, 1): seam(H, on_tube(T, 24), [(sx * 74, y, 0) for y in range(218, 398, 20)], ["plate"], P, 4.2, 5 + sx)
    H.add(P, shell([(-60, 262, 5), (56, 258, 5), (60, 330, 5), (-56, 336, 5)], on_tube(T, 25), 6, 0, 1, (60, 80), **e), RAW, tag="patch"); q = [(-60, 262, 0), (56, 258, 0), (60, 330, 0), (-56, 336, 0), (-60, 262, 0)]; qq = [tuple(np.array(a) + (np.array(b) - np.array(a)) * t) for a, b in zip(q[:-1], q[1:]) for t in (0, .34, .67)] + [q[-1]]; seam(H, on_tube(T, 27), qq, ["plate", "patch"], P, 3.6, 9, 24)
    # belly: two hinged plates on leather straps
    H.add("hvy_belly", shell([(-150, 120, 10), (150, 120, 10), (160, 206, 12), (-160, 206, 12)], on_tube(T, 13), 7, 0, 1, (54, 90), **e), RAW, tag="lame"); H.add("hvy_belly", shell([(-140, 34, 16), (140, 34, 16), (152, 126, 10), (-152, 126, 10)], on_tube(T, 18), 7, 0, 1, (54, 90), **e), OL, tag="lame2")
    for x in (-98, 98):
        S.add("hvy_belly", band([(x, 60), (x, 150), (x, 240)], on_tube(T, 26), 34, 4, step=46), "cloth", look=belt_(), tag="strap", uv=.7, share="bstrap")
        for y in (76, 104, 146, 190, 228): rivet(H, "hvy_belly", on_tube(T, 26), x, y, 4)
    # hips, back
    H.add("hvy_hip", shell([(168, -76, 20), (286, -72, 20), (300, 30, 12), (160, 26, 12)], on_tube(T, 14), 7, 0, 1, (40, 56), **e), OL, tag="plate"); [rivet(H, "hvy_hip", on_tube(T, 21), x, 8, 0) for x in (186, 230, 274)]
    H.add("hvy_back", shell([(-150, 110, 14), (150, 110, 14), (164, 230, 20), (140, 400, 20), (-140, 400, 20), (-164, 230, 20)], on_tube(Bk, 14), 7, 0, 1, (70, 100), **e), RAW, tag="plate", uv=.5)
    H.mark("stencil", text="HOT DEALS", at=tuple(T.p(297., 0., 30)), side="F", size=17, fill="white", reach=30, only=["patch"], wear=.45); H.mark("hits", at=[tuple(T.p(float(y), float(x), 24)) for x, y in ((-112, 330), (34, 236), (126, 268), (-36, 300), (-70, 170), (52, 92))], side="F", size=[15, 14, 16, 13, 15, 14], reach=30, only=["plate", "patch", "lame", "lame2"]); H.mark("label", image="price:$34:95:SKU 2219-V", at=tuple(T.p(74., -20., 24)), side="F", w=58, h=33, rot=-5, reach=30, wear=.5, only=["lame2"])
    # tassets: a bent plate over the outside of each thigh, a loose steel lame below it, on two leather straps from the belt
    Th = big("thigh", FAT); H.add("hvy_tasset", shell([(-176, 66, 12), (-62, 76, 12), (-58, 238, 26), (-164, 250, 26)], on_tube(Th, 18), 8, 0, 1, (30, 90), slant=.45, arc_step=90), OL, tag="tasset", look=dict(fields=[([(-160, 88, 8), (-80, 96, 8), (-76, 220, 16), (-149, 230, 16)], 3.5, 8)])); H.add("hvy_tasset", shell([(-164, 222, 10), (-62, 214, 10), (-64, 306, 24), (-150, 318, 24)], on_tube(Th, 13), 7, 0, 1, (30, 90), slant=.45, arc_step=90), RAW, tag="tasset2")
    for x in (-150, -92): S.add("hvy_tasset", band([(x, 6), (x, 60), (x, 118)], on_tube(Th, 26), 30, 4, step=30), "cloth", look=belt_(), tag="strap", uv=.6, share="tstrap"); [rivet(H, "hvy_tasset", on_tube(Th, 26), x, y, 4) for y in (88, 108)]
    H.mark("scuff", at=tuple(Th.p(170., -118., 26)), side=tuple(map(tuple, (Th.nrm(np.float64(170.), np.float64(-118.)), (0, -1., 0)))), w=150, h=220, amount=.9, reach=60, only=["tasset", "tasset2"])
    # shoulder, upper arm
    J, E = MM(R.HEAD["upperarm_r"]), MM(R.HEAD["forearm_r"]); ax = unit(E - J); o = unit((.74, -.02, .67)); b1 = on_ball(J + (-10, -4, -16), o, -ax, (124, 130, 114))
    H.add("hvy_shoulder", shell([(-112, -96, 34), (112, -96, 34), (132, 10, 50), (96, 112, 40), (-96, 112, 40), (-132, 10, 50)], b1, 7, 0, 1, (37, 38), slant=.6, arc_step=60), OL, tag="cap", look=dict(fields=[([(-94, -78, 26), (94, -78, 26), (112, 8, 40), (80, 92, 32), (-80, 92, 32), (-112, 8, 40)], 3.5, 9)])); seam(H, b1, [(-6 + 3 * math.sin(i), -84 + 21 * i, 8) for i in range(9)], ["cap"], "hvy_shoulder", 4., 3); U = big("upper", FAT)
    H.add("hvy_shoulder", shell([(-92, 128, 10), (92, 128, 10), (78, 212, 20), (-78, 212, 20)], on_tube(U, 17), 6, 0, 1, (31, 90), slant=.6, arc_step=90), RAW, tag="lame"); [rivet(H, "hvy_shoulder", on_tube(U, 23), x, 142, 0) for x in (-60, 60)]
    # bracer on the gauntlet, knee, shin
    F = big("fore", FAT); g = on_flare(F, (88, 212), (41, 15)); H.add("hvy_fore", shell([(-48, 96, 12), (48, 96, 12), (38, 208, 12), (-38, 208, 12)], g, 6, 0, 1, (32, 56), slant=.6, arc_step=90), RAW, tag="guard"); [rivet(H, "hvy_fore", g, x, y, 6) for x, y in ((-32, 110), (32, 110), (-26, 196), (26, 196))]
    Kn = MM(R.HEAD["calf_r"]); kb = on_ball(Kn + (0, -8, 2), (.05, 1, .06), (0, 0, 1), (106, 122, 122)); H.add("hvy_knee", shell([(-56, -66, 28), (56, -66, 28), (68, 0, 38), (50, 68, 28), (-50, 68, 28), (-68, 0, 38)], kb, 7, 0, 1, (38, 38), slant=.6, arc_step=60), RAW, tag="cup", look=dict(fields=[([(-36, -42, 20), (36, -42, 20), (44, 0, 26), (32, 44, 20), (-32, 44, 20), (-44, 0, 26)], 4.5, 8)]))
    Sh = big("shin", FAT); H.add("hvy_shin", shell([(-68, 90, 16), (68, 90, 16), (82, 186, 36), (54, 344, 14), (-54, 344, 14), (-82, 186, 36)], on_tube(Sh, 9), 7, 0, 1, (30, 64), slant=.6, arc_step=90), OL, tag="guard", look=dict(fields=[([(-9, 102, 6), (9, 102, 6), (8, 332, 6), (-8, 332, 6)], 6., 7)])); [S.add("hvy_shin", hoop(Sh, t, 32, 4, 12., 13), "cloth", look=belt_(), tag="strap", uv=.5, share="hstrap") for t in (110, 300)]


def mask(H, S):
    P = "hvy_mask"; rows = [(1852, 86, -8, 42), (1847, 97, 42, 35), (1832, 108, 94, 24), (1802, 117, 139, 9), (1758, 126, 160, 0), (1700, 127, 164, 0), (1640, 122, 164, 0), (1584, 106, 154, 0), (1546, 80, 132, 0)]; A = [-100, -84, -66, -48, -32, -16, 0, 16, 32, 48, 66, 84, 100]
    def pt(a, w, f, z, d=0): t = math.radians(a); q = (abs(math.sin(t)) ** 3 + abs(math.cos(t)) ** 3) ** (-1 / 3) if abs(a) < 90 else 1; return np.array((math.sin(t) * q * w, math.cos(t) * q * f, z - d * (math.sin(t) * q) ** 2))
    G = np.array([[pt(a, w, f, z, d) for a in A] for z, w, f, d in rows]); H.add(P, grid_solid(G, thick=5, name="mask", back=True), "paint_mask", tag="shell", hard=55); ed = [tuple(p) for p in np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1], G[0, -2:0:-1]])]; H.add(P, sweep(ed, 4, 5, closed=True), "rubber", tag="edge", uv=.6, hard=75)
    # headgear: band around the head with a ratchet, a strap over the crown
    a_ = np.radians(np.linspace(82, 278, 13)); q = np.stack([np.sin(a_) * 105, -12 + np.cos(a_) * 121, 1716 + 0 * a_], 1); H.add(P, ribbon(q, np.stack([np.sin(a_), np.cos(a_), 0 * a_], 1), 24, 3.4), "polymer", tag="band", uv=.7, hard=60); b_ = np.radians(np.linspace(4, 84, 7)); H.add(P, ribbon(np.stack([0 * b_, -12 - np.sin(b_) * 122, 1716 + np.cos(b_) * 122], 1), np.stack([0 * b_, -np.sin(b_), np.cos(b_)], 1), 22, 3), "polymer", tag="band", uv=.7, hard=60)
    H.add(P, place(lathe([(0, 0), (0, 25), (6, 25), (8, 22), (17, 21), (19, 18), (19, 0)], axis="Z", seg=12), (0, -133, 1716), (0, -1, 0), (0, 0, 1)), "polymer_smooth", tag="ratchet", hard=40)
    # window: frame, dark green pane, flip lid, hinge
    W = in_frame((0, 163, 1716), (0, 1, .02), (0, 0, 1)); fo = fillet([(-72, -40, 9), (72, -40, 9), (72, 42, 9), (-72, 42, 9)]); fr = slab(fo, 14, -6); cut(fr, slab(fillet([(-55, -26, 5), (55, -26, 5), (55, 26, 5), (-55, 26, 5)]), 60, -30)); C.bevel(fr, 2, 1, 28, lambda c: c.z > 4); H.add(P, bend(fr, W, xs=[], ys=[], outline=fo), "polymer", tag="frame")
    H.add(P, bend(slab([(-57, -28), (57, -28), (57, 28), (-57, 28)], 2, -1), W, xs=[], ys=[]), "glass_weld", tag="pane"); H.add(P, lathe([(-62, 0), (-62, 5), (62, 5), (62, 0)], tuple(W.to(np.array([[0, 45., 6.]]))[0]), "X", 8), "steel", tag="hinge", hard=70)
    for x, y in ((-64, -33), (64, -33), (-64, 35), (64, 35)): H.add(P, place(C.bolt((0, 0, 0), (0, 0, 1), 9, 4, "pin", 8), W.to(np.array([[x, y, 8.]]))[0], (0, 1, .02)), "steel", tag="screw", share="mscrew")
    for sx in (1, -1): c = pt(sx * 88, 126, 160, 1712); n = (sx, .10, 0); H.add(P, place(lathe([(0, 0), (0, 21), (7, 21), (10, 18), (12, 9), (12, 0)], axis="Z", seg=12), c - np.array(n) * 1, n, (0, 0, 1)), "polymer_smooth", tag="knob", hard=40, share="mknob")
    # a rib over the forehead, a rail of steel welded on for show, a sticker, what the glass is good for
    H.add(P, ribbon(np.array([pt(0, w, f, z, d) + (0, 1, 1) for z, w, f, d in rows[:4]] + [(0, 163, 1772)]), np.array([(0, -.04, 1), (0, .2, 1), (0, .55, .8), (0, .88, .45), (0, 1, .1)]), 30, 5), "paint_mask", tag="rib", hard=50)
    H.text("SHADE 11", (0, 170, 1668), "F", size=9, depth=0, font="print", fill="white", alpha=.75, reach=30, only=["shell"]); H.mark("stencil", text="%", at=(-88, 120, 1628), side=((-.62, .78, 0), (-.78, -.62, 0)), size=58, fill="rust", reach=60, only=["shell"], wear=.4); H.mark("hits", at=[(60, 150, 1640), (-54, 140, 1786), (100, 90, 1744)], side="F", size=[13, 12, 14], reach=60, only=["shell"]); H.mark("scuff", at=(0, 150, 1590), side="F", w=200, h=90, amount=.9, reach=80, only=["shell"])
    H.mark("label", image="tag", at=(92, 118, 1628), side=((.62, .78, 0), (-.78, .62, 0)), w=44, h=44, reach=60, wear=.5, only=["shell"])
    # leather bib below the chin and flap over the neck
    A2 = np.linspace(-72, 72, 11); G2 = np.array([[(math.sin(math.radians(a)) * (92 + 24 * k + 5 * k * math.sin(a * .11 + 1)), 18 + math.cos(math.radians(a)) * (108 + 10 * k + 7 * k * math.sin(a * .11 + 1)), 1568 - k * (88 + 44 * math.cos(math.radians(a * 1.05)))) for a in A2] for k in (0, .5, 1.)]); S.add("hvy_bib", grid_solid(G2, thick=5, name="bib"), "cloth", look=hide_(), tag="bib2", uv=.8, hard=60)
    A3 = np.linspace(94, 266, 17); G3 = np.array([[(math.sin(math.radians(a)) * (99 + 6 * k + 6 * k * math.sin(a * .16)), -12 + math.cos(math.radians(a)) * (114 + 3 * k + 7 * k * math.sin(a * .16)), 1722 - k * (112 + 56 * math.sin(math.radians(a - 90)) ** .5 if a > 90 else 112)) for a in A3] for k in (0, .3, .66, 1.)]); S.add("hvy_neck", grid_solid(G3, thick=5, name="nk"), "cloth", look=hide_(folds=1), tag="flap", uv=.7, hard=60)


def pack(H, S):
    """Ammo crate on a frame of tube; y runs backwards. The chute is made of single links, gear_b_looks.py lines them up."""
    Bk = big("back", FAT); y0 = float(Bk.p(236., 0., 26)[1]); w, d, z0, z1 = 172., 176., 1040., 1424.; yb = y0 - d - 12; cz = (z0 + z1) / 2; P = "hvy_pack"; e = dict(slant=.25, arc_step=90, xs=[], ys=[])
    H.add(P, shell([(-w, -(z1 - z0) / 2, 9), (w, -(z1 - z0) / 2, 9), (w, (z1 - z0) / 2, 9), (-w, (z1 - z0) / 2, 9)], in_frame((0, yb + 13, cz), (0, -1, 0), (0, 0, 1)), 15, 0, 1, **e), OL, tag="crate", look=dict(fields=[([(-w + 26, -164, 14), (-26, -164, 14), (-26, 146, 14), (-w + 26, 146, 14)], -8., 8), ([(26, -164, 14), (w - 26, -164, 14), (w - 26, 146, 14), (26, 146, 14)], -8., 8)]))
    for sx in (-1, 1):
        H.add(P, shell([(-d / 2, -(z1 - z0) / 2, 6), (d / 2, -(z1 - z0) / 2, 6), (d / 2, (z1 - z0) / 2, 6), (-d / 2, (z1 - z0) / 2, 6)], in_frame((sx * (w - 13), yb + 6 + d / 2, cz), (sx, 0, 0), (0, 0, 1)), 13, 0, 1, **e), OL, tag="crate", uv=.85, look=dict(fields=[([(-d / 2 + 24, -160, 14), (d / 2 - 24, -160, 14), (d / 2 - 24, 60, 14), (-d / 2 + 24, 60, 14)], -7., 8)])); H.add(P, sweep([(sx * w, yb + d / 2 + 52, 1352), (sx * (w + 24), yb + d / 2 + 40, 1346), (sx * (w + 24), yb + d / 2 - 28, 1346), (sx * w, yb + d / 2 - 40, 1352)], 6, 6), "steel_worn", tag="grip", hard=70)
        H.add(P, sweep([(sx * 118, y0 + 2, 1010), (sx * 118, y0 - 2, 1210), (sx * 114, y0 - 4, 1420), (sx * 100, y0 + 4, 1478), (0, y0 + 6, 1486)], 11, 7), "steel_worn", tag="frame", hard=70); H.add(P, box((sx * 84, yb - 6, 1420), (34, 12, 74)), "steel", tag="latch", bevel=2, share="latch")
    H.add(P, sweep([(-118, y0 + 2, 1016), (0, y0 - 6, 1012), (118, y0 + 2, 1016)], 10, 6), "steel_worn", tag="frame", hard=70)
    H.add(P, shell([(-w - 9, -d / 2 - 9, 8), (w + 9, -d / 2 - 9, 8), (w + 9, d / 2 + 6, 8), (-w - 9, d / 2 + 6, 8)], in_frame((0, yb + d / 2, z1 - 14), (0, 0, 1), (0, 1, 0)), 34, 0, 1, **e), OL, tag="lid", look=dict(fields=[([(-w + 22, -d / 2 + 24, 12), (w - 22, -d / 2 + 24, 12), (w - 22, d / 2 - 28, 12), (-w + 22, d / 2 - 28, 12)], 5., 8)])); H.add(P, box((0, yb + d / 2, z0 + 3), (2 * w - 14, d - 14, 8)), RAW, tag="floor", uv=.4)
    H.add(P, place(slab(fillet([(-52, -28, 6), (52, -28, 6), (52, 28, 6), (-52, 28, 6)], 90), 24, 2), (118, yb + d / 2 + 6, z0 + 6), (0, 0, -1), (0, 1, 0)), "steel_worn", tag="outlet")
    H.mark("label", image="bulk", at=(-86, yb, 1300), side="K", w=118, h=52, reach=24, wear=.45, only=["crate"]); H.mark("stencil", text="400", at=(86, yb, 1290), side="K", size=58, fill="yellow", reach=24, only=["crate"], wear=.5); H.mark("stencil", text="BULK BUY", at=(0, yb, 1112), side="K", size=36, fill="white", reach=26, only=["crate"], wear=.5); H.mark("label", image="big_sale", at=(86, yb, 1190), side="K", w=92, h=92, rot=8, reach=24, wear=.5, only=["crate"]); H.mark("scuff", at=(0, yb, 1060), side="K", w=360, h=140, amount=.9, reach=30, only=["crate"]); H.mark("rust", at=(-120, yb, 1390), side="K", w=90, h=150, reach=30, only=["crate"], amount=.9)
    # shoulder straps of the pack
    a, n = over(124, 34, 150, 20, 9, grow=16); S.add("hvy_packstrap", ribbon(a, n, 54, 10), "cloth", look=dict(kind="webbing", col=(.075, .070, .040)), tag="strap", uv=.6, hard=60)
    # one link of the feed chute, along +Z: a pressed steel ring that slips into the next one
    o = lambda s: [(-41 * s, -17 * s), (-34 * s, -21 * s), (34 * s, -21 * s), (41 * s, -17 * s), (41 * s, 17 * s), (34 * s, 21 * s), (-34 * s, 21 * s), (-41 * s, 17 * s)]; V = [(x, y, z) for z, s in ((-13, .86), (-7, 1.), (9, 1.), (13, .90)) for x, y in o(s)]; H.add("hvy_link", C._ob(V, [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j] for i in range(3) for j in range(8)], "link"), "steel_worn", tag="link", hard=50)


def build(H, S): leather(S); plates(H, S); mask(H, S); pack(H, S)
