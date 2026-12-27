"""Handler: waxed work vest, ball cap, headset, neck gaiter, a jute bite sleeve on the left forearm, treat pouch and a coiled leash. H = hard sheet, S = soft sheet."""
from kit import *
WAX = (.086, .054, .027); HIDE = (.120, .055, .024); JUTE = (.36, .25, .135)
wax = lambda **k: dict(dict(kind="wax", col=WAX, stitch=[6, 11], thread=(.21, .16, .08), wrinkle=.95, stains=[((.032, .022, .013), .34, 60), ((.12, .085, .048), .26, 26)]), **k)
lea = lambda **k: dict(dict(kind="leather", col=HIDE, rough=.44, stitch=[5], thread=(.36, .29, .17), wrinkle=.5), **k)


def vest(H, S):
    T, Bk = torso(), back_torso(); m = on_tube(T, 5); P = "hdl_vest"
    S.add(P, pad([(5, 4, 8), (150, -2, 30), (184, 110, 60), (170, 256, 60), (140, 330, 50), (128, 430, 26), (70, 444, 20), (44, 384, 40), (5, 352, 12)], m, 6, 4, 30, 0, 1, (50, 60)), "cloth", look=wax(), tag="front")
    S.add(P, pad([(-172, 0, 30), (172, 0, 30), (190, 110, 60), (182, 262, 60), (148, 330, 50), (134, 436, 26), (66, 452, 20), (44, 436, 26), (-44, 436, 26), (-66, 452, 20), (-134, 436, 26), (-148, 330, 50), (-182, 262, 60), (-190, 110, 60)], on_tube(Bk, 5), 6, 4, 30, 0, 1, (60, 66)), "cloth", look=wax(seams=[[(-150, 300), (150, 300)]]), tag="back", uv=.8)
    for t, z, q in (("DO NOT", 1248, 44), ("PET", 1162, 84)): S.mark("stencil", text=t, at=(0, -142, z), side="K", size=q, fill="bone", reach=60, only=["back"], wear=.9, alpha=.82)
    a, n = over(98, 6, 160, 9, 11); S.add("hdl_bridge", grid_strap(a, n, 78, 8), "cloth", look=wax(bind=0), tag="bridge", hard=60)
    C1 = np.array([[np.array((math.sin(math.radians(q)) * (90 + 16 * k), -30 + math.cos(math.radians(q)) * (86 + 14 * k), 1474 + 10 * (1 - math.cos(math.radians(q))) + 46 * math.sin(k * 2.2))) for q in np.linspace(30, 330, 19)] for k in (0, .4, .8, 1.1)]); S.add("hdl_collar", grid_solid(C1, thick=6, name="collar", back=True), "cloth", look=wax(col=(.055, .040, .026)), tag="collar", hard=60)
    H.add("hdl_zip", shell([(-9, 6, 2), (9, 6, 2), (9, 350, 2), (-9, 350, 2)], on_tube(T, 10), 3, 0, 1, (60, 58), arc_step=90), "webbing", tag="zip", uv=.8, look=dict(slots=[dict(box=(-4, 8, 4, 348), pitch=(8, 4.4), size=(7, 1.8), r=.6)])); H.add("hdl_zip", box(tuple(T.p(330., 0., 17)), (9, 4, 26)), "brass", tag="pull", bevel=1)
    # pockets, right side: a big one with a bellows and flap, a chest pocket, all with snaps
    for y0, y1, x0, x1, th, key in ((34, 150, 34, 152, 17, "low"), (214, 296, 38, 134, 10, "up")):
        S.add("hdl_pocket", pad([(x0, y0, 14), (x1, y0, 14), (x1 + 2, y1, 5), (x0 - 2, y1, 5)], on_tube(T, 12), th, 5, 22, 0, 1, (40, 44)), "cloth", look=wax(stitch=[5]), tag="pocket" + key); S.add("hdl_pocket", pad([(x0 - 5, y1 - 36, 12), (x1 + 5, y1 - 36, 12), (x1 + 5, y1 + 8, 4), (x0 - 5, y1 + 8, 4)], on_tube(T, 12 + th), 5, 2, 18, 0, 1, (40, 60)), "cloth", look=wax(stitch=[4, 8]), tag="flap" + key)
        for x in (x0 + 18, x1 - 18): q, n, _ = on(T, y1 - 22, x, 12 + th + 6); H.add("hdl_pocket", place(lathe([(0, 0), (0, 7.5), (2, 7.5), (3.5, 5), (3, 0)], axis="Z", seg=8), q, tuple(n)), "brass", tag="snap", share="snap", hard=70)
    # patches of leather on the shoulders, a D ring with a whistle
    q, n, _ = on(T, 384., 96., 17); n = np.array(n, float); up = np.array((0, 0, 1.)); up = up - n * (up @ n); up /= np.linalg.norm(up); si = np.cross(up, n); O = lambda x, z, h=0.: np.array(q) + si * x + up * z + n * h      # lies on the vest: a leather tab, the ring, a cord with a whistle
    S.add("hdl_ring", pad([(86, 384, 5), (106, 384, 5), (106, 408, 5), (86, 408, 5)], on_tube(T, 11), 5, 1.5, 12, 0, 1, (30, 30)), "cloth", look=lea(col=(.090, .046, .022), stitch=[4]), tag="tab", uv=.7)
    H.add("hdl_ring", sweep([tuple(O(math.cos(a) * 14, math.sin(a) * 14 - 13, 3.5 - 1.5 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], 2.4, 5, closed=True), "steel_bright", tag="ring", hard=80); H.add("hdl_ring", sweep([tuple(O(0, -26, 4)), tuple(O(3, -60, 6)), tuple(O(0, -92, 6))], 1.6, 4), "webbing", tag="cord", uv=.5); H.add("hdl_ring", lathe([(0, 0), (0, 5), (28, 5), (30, 8), (44, 8), (46, 5), (46, 0)], tuple(O(0, -140, 7)), "Z", 8), "paint_red", tag="whistle", hard=50)


def grid_strap(P, N, w, thick):
    P, N = np.asarray(P), np.asarray(N); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); X = np.cross(D, N); X /= np.linalg.norm(X, axis=1, keepdims=True); G = np.array([[p + x * u * w / 2 + n * thick * h for u, h in ((-1, .35), (-.8, .95), (0, 1.05), (.8, .95), (1, .35))] for p, x, n in zip(P, X, N)]); return grid_solid(G, np.array([[p + x * u * w / 2 for u in (-1, -.8, 0, .8, 1)] for p, x in zip(P, X)]), thick, "strap")


def head(H, S):
    # cap: six panels, faded, sweat line; curved brim
    c = np.array((0., -12., 1728.)); K_ = [.06, .26, .50, .72, .88, 1.]; th = np.linspace(-180, 180, 25)[:-1]
    def cap(a, k): t = math.radians(a); f = math.cos(t); e = k * (math.pi / 2 + .12); z = math.cos(e) * 104 * (1 + .05 * max(f, 0)); r = math.sin(e); return c + np.array((math.sin(t) * r * 98, f * r * (112 if f > 0 else 108), z + (6 * max(f, 0) * r)))
    G = np.array([[cap(a, k) for a in th] for k in K_]); g = grid_solid(G, thick=3, name="cap", close=True); fl = OUT[g.name]; x0, x1 = fl[0][0], fl[1][0]; w = x1 - x0; col = (.040, .042, .047); sea = [[(x0 + w * (i + .0) / 6 + w / 48, 0), (x0 + w * i / 6 + w / 48, 200)] for i in range(6)]
    S.add("hdl_cap", g, "cloth", look=dict(kind="canvas", col=col, wrinkle=.9, stitch=[], seams=sea, thread=(.10, .10, .11), fade=.8, worn=1.0, stains=[((.075, .072, .066), .32, 16)]), tag="crown", hard=80); H.add("hdl_cap", place(lathe([(0, 0), (0, 8), (3, 7), (5, 3), (5.4, 0)], axis="Z", seg=8), (0, -12, 1831), (0, 0, 1)), "fabric", tag="button", hard=70)
    U_ = np.linspace(-1, 1, 11); B = np.array([[(lambda a, t: np.array((math.sin(a) * (98 + 2 * t), -12 + math.cos(a) * 113 + t * 74 * math.sqrt(max(0., 1 - (u * .93) ** 2)) ** .8, 1734 - 5 * t - 22 * (abs(u) ** 2) * (.35 + .65 * t) - 9 * t * t)))(math.radians(u * 60), t) for u in U_] for t in (0, .35, .7, 1.)]); S.add("hdl_cap", grid_solid(B, B - (0, 0, 4), 4, "brim", back=True), "cloth", look=dict(kind="canvas", col=col, wrinkle=.3, stitch=[5, 12, 19, 26], thread=(.085, .085, .095), fade=.9, worn=1.4), tag="brim", hard=60)
    # headset over the cap: band, two cups, a boom with its microphone
    a = np.radians(np.linspace(-92, 92, 13)); band_ = np.array([(math.sin(t) * 110, -12, 1722 + max(math.cos(t), 0.) * 114) for t in a]); H.add("hdl_set", ribbon(band_, np.array([(math.sin(t), 0, math.cos(t)) for t in a]), 24, 6), "polymer_smooth", tag="band", hard=60, bevel=0)
    for sx in (1, -1):
        H.add("hdl_set", place(lathe([(0, 0), (0, 33), (12, 36), (20, 33), (22, 0)], axis="Z", seg=16), (sx * 90, -8, 1692), (sx, 0, .06), (0, 0, 1)), "foam_black", tag="pad", share="hpad", hard=50); H.add("hdl_set", place(lathe([(0, 0), (0, 34), (14, 31), (21, 22), (23, 8), (23, 0)], axis="Z", seg=16), (sx * 107, -8, 1693), (sx, 0, .06), (0, 0, 1)), "gear_black", tag="cup", share="hcup", hard=45)
    H.add("hdl_set", sweep([tuple(p) for p in smooth_path([(-122, 8, 1676), (-116, 62, 1648), (-92, 112, 1636), (-46, 138, 1634)], 4)], 2.6, 5), "steel_dark", tag="boom", hard=80, uv=.6); H.add("hdl_set", place(lathe([(-13, 0), (-12, 7), (-4, 10.5), (6, 10.5), (13, 7), (14, 0)], axis="Z", seg=10), (-36, 142, 1634), (1, .15, 0)), "foam_black", tag="mic", hard=80); H.add("hdl_set", sweep([(-122, -30, 1670), (-126, -44, 1610), (-104, -70, 1550), (-92, -84, 1490)], 2.6, 4), "rubber", tag="cable", uv=.5, hard=80)
    # gaiter: a tube of fleece, pushed together into folds, up over the nose
    rows = []; rng = np.random.default_rng(4); ph = rng.uniform(0, 6.3, 6)
    for i, k in enumerate(np.linspace(0, 1, 15)):
        r = []
        for q in np.linspace(-180, 180, 27)[:-1]:
            t = math.radians(q); f = math.cos(t); z = 1470 + 204 * k + 32 * max(f, 0) ** 1.5 * k - 30 * max(-f, 0) * k; hd = min(1., max(0., (z - 1560) / 60)); rx, ry, cy = 84 * (1 - hd) + 89 * hd, 84 * (1 - hd) + (118 if f > 0 else 106) * hd, -26 * (1 - hd) - 4 * hd; fold = (1 - .75 * hd) * (math.sin(k * 26 + 1.3 * math.sin(t + ph[0]) + .8 * math.sin(2 * t + ph[1])) * 6.5 + math.sin(k * 41 + 2 * math.sin(t + ph[2])) * 2.5) + hd * 2.6 * math.sin(k * 30 + 3 * math.cos(t)); n = 1.5 if f > .8 and hd > .6 else 0; r.append((math.sin(t) * (rx + 7 + fold), cy + f * (ry + 7 + fold) + n * 5 * (f - .8) * 5, z))
        rows.append(r)
    S.add("hdl_gaiter", grid_solid(np.array(rows), thick=5, name="gaiter", close=True), "cloth", look=dict(kind="felt", col=(.038, .042, .036), wrinkle=2.2, stitch=[7], stains=[((.075, .068, .050), .30, 30)]), tag="gaiter", hard=80, uv=.9)


def sleeve(H, S):
    """Built on the right arm, worn on the left one."""
    F, U = limb("fore"), limb("upper"); r = np.radians(np.linspace(-180, 180, 17)[:-1]); ring = lambda Tb, ts, offs: np.array([Tb.at(np.full(16, float(t)), r, o) for t, o in zip(ts, offs)])
    j = lambda **k: dict(dict(kind="jute", col=JUTE, yarn=5.4, wrinkle=.7, stains=[((.17, .105, .050), .36, 44), ((.10, .062, .034), .24, 20)]), **k)
    S.add("hdl_sleeve", grid_solid(ring(F, (-6, 12, 50, 96, 142, 186, 222, 238), (18, 34, 42, 41, 36, 29, 21, 10)), thick=16, name="jute", close=True, back=False), "cloth", look=j(), tag="jute", hard=80, uv=1.1); S.add("hdl_sleeve2", grid_solid(ring(U, (178, 192, 226, 262, 286), (8, 25, 31, 31, 18)), thick=14, name="jute2", close=True), "cloth", look=j(), tag="jute2", hard=80, uv=1.)
    for t, o, w_ in ((14, 36, 30), (226, 21, 28)): S.add("hdl_sleeve", hoop(F, t, w_, 5, o, 17), "cloth", look=lea(stitch=[5]), tag="cuff", uv=.9, hard=80)
    for t, o in ((78, 43), (164, 33)):
        S.add("hdl_sleeve", hoop(F, t, 26, 4, o, 17), "cloth", look=lea(), tag="strap", uv=.8, hard=80); q = F.at(np.float64(t), np.float64(.35), o + 5); n = unit(q - F.a - F.ax * ((q - F.a) @ F.ax)); H.add("hdl_buckle", place(sweep([(*p, 0) for p in fillet([(-15, -17, 5), (15, -17, 5), (15, 17, 5), (-15, 17, 5)], 60)], 2.6, 5, closed=True), q, tuple(n), tuple(F.ax)), "brass", tag="buckle", share="hbuckle", hard=80)


def belt(H, S):
    T = torso(); S.add("hdl_pouch", pad([(-262, -58, 24), (-168, -58, 24), (-160, 34, 10), (-270, 34, 10)], on_tube(T, 5), 26, 10, 30, 0, 1, (34, 40)), "cloth", look=lea(col=(.090, .046, .022), rough=.52, wrinkle=1.2), tag="pouch"); S.add("hdl_pouch", pad([(-268, 4, 22), (-162, 4, 22), (-158, 48, 6), (-272, 48, 6)], on_tube(T, 32), 5, 1, 20, 0, 1, (36, 60)), "cloth", look=lea(col=(.090, .046, .022), stitch=[5, 9]), tag="lid")
    # the leash: five loops of flat rope on a snap hook, at the right hip
    c = T.p(-6 + 22., 214., 26); n = T.nrm(np.float64(20.), np.float64(214.)); sd = np.cross((0, 0, 1.), n); rng = np.random.default_rng(8)
    for i in range(5):
        w, l = 38 + rng.uniform(-6, 8), 104 + rng.uniform(-16, 18); o = c + n * (i * 7 - 8) + sd * rng.uniform(-8, 8); H.add("hdl_leash", sweep([tuple(o + sd * math.sin(a) * w * (.35 + .65 * (1 - math.cos(a)) / 2) + np.array((0, 0, -l + l * math.cos(a))) + n * 5 * math.sin(3 * a + i)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]], 5, 5, closed=True), "rope", tag="rope", uv=.6, hard=80, share="rope")
    H.add("hdl_leash", sweep([tuple(c + sd * math.sin(a) * 13 + np.array((0, 0, 6 + math.cos(a) * 21)) + n * 6) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], 3.4, 5, closed=True), "steel_bright", tag="hook", hard=80)


def build(H, S): vest(H, S); head(H, S); sleeve(H, S); belt(H, S)
