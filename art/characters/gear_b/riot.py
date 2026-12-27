"""Riot: tall ballistic shield (own frame: origin = the fist, +Y through the shield, +Z up), helmet with visor, hard shell armor over a padded vest. H = hard sheet, S = soft sheet."""
from kit import *


def shield(H):
    P = "shield"; W, Z0, Z1 = 300., -600., 680.; yo = lambda x: 104 - 62 * (np.abs(x) / W) ** 2.1                          # front face over the width: the sides are swept back
    def to(F): x, z, h = F[:, 0], F[:, 1], F[:, 2]; d = np.gradient(yo(np.linspace(-W, W, 121)), 2 * W / 120); sl = np.interp(x, np.linspace(-W, W, 121), d); k = 1 / np.sqrt(1 + sl ** 2); return np.stack([x - sl * k * h, yo(x) + k * h, z], 1)
    def back(P_): x = P_[:, 0]; d = np.gradient(yo(np.linspace(-W, W, 121)), 2 * W / 120); sl = np.interp(x, np.linspace(-W, W, 121), d); k = 1 / np.sqrt(1 + sl ** 2); return np.stack([x, P_[:, 2], (P_[:, 1] - yo(x)) / k], 1)
    m = Map(to, back); inv = Map(lambda F: to(F * (1, 1, -1) - (0, 0, 7)), lambda P_: (back(P_) + (0, 0, 7)) * (1, 1, -1)); xs = list(np.linspace(-W, W, 11)[1:-1]); out = [(-W, Z0, 46), (W, Z0, 46), (W, Z1, 74), (-W, Z1, 74)]; win = fillet([(-168, 432, 22), (168, 432, 22), (168, 596, 22), (-168, 596, 22)])
    f = slab(fillet(out), 7, 0); cut(f, slab(win, 40, -20)); C.bevel(f, 1.6, 1, 28); f = bend(f, m, xs=xs, ys=[-300, 0, 300], open_back=True, outline=fillet(out)); H.add(P, f, "shield_paint", tag="shield")
    b = slab(fillet(out), 3, 0); cut(b, slab([p for p in win], 40, -20)); b = bend(b, inv, xs=xs, ys=[-300, 0, 300], open_back=True, outline=fillet(out)); H.add(P, b, "polymer_grey", tag="shield_back", uv=.42)
    # window: pane, pressed frame with bolts
    H.add(P, bend(slab(fillet([(-176, 424, 24), (176, 424, 24), (176, 604, 24), (-176, 604, 24)]), 3, -4), m, xs=xs[2:-2], ys=[], open_back=False), "glass_dark", material="gb_glass_shield_visor", tag="pane")
    fr = slab(fillet([(-196, 404, 34), (196, 404, 34), (196, 624, 34), (-196, 624, 34)]), 6.5, 6.5); cut(fr, slab(fillet([(-164, 436, 20), (164, 436, 20), (164, 592, 20), (-164, 592, 20)]), 40, -10)); C.bevel(fr, 2.2, 1, 28, lambda c: c.z > 8); H.add(P, bend(fr, m, xs=[-120, -60, 0, 60, 120], ys=[], outline=fillet([(-196, 404, 34), (196, 404, 34), (196, 624, 34), (-196, 624, 34)])), "steel_worn", tag="winframe")
    for i, (x, z) in enumerate([(x, z) for z in (420, 608) for x in (-150, -50, 50, 150)] + [(-180, 514), (180, 514)]):
        q = to(np.array([[x, z, 13.]]))[0]; n = unit(to(np.array([[x, z, 14.]]))[0] - q); H.add(P, place(C.bolt((0, 0, 0), (0, 0, 1), 11, 4.2, "pin", 8), q, tuple(n)), "steel", tag="bolt", share=f"sbolt{i % 3}")
    # rubber edge: a U profile all around
    o = np.array(fillet([(-W, Z0, 46), (W, Z0, 46), (W, Z1, 74), (-W, Z1, 74)], step=30)); L = np.concatenate([o, o[:1]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); k = []
    for i in range(len(o)):
        a, b_ = L[i], L[i + 1]; n = max(1, int(np.linalg.norm(b_ - a) / (62 if abs(b_[0] - a[0]) > abs(b_[1] - a[1]) else 330))); k += [a + (b_ - a) * j / n for j in range(n)]
    k = np.array(k); path = to(np.concatenate([k, np.full((len(k), 1), 1.5)], 1)); e = sweep([tuple(p) for p in path], 9.5, 5, closed=True, squash=.9); H.add(P, e, "rubber", tag="edge", uv=.55, hard=70)
    # inside: grip at the fist, forearm cradle with strap, pad, load spreaders
    for z in (-62, 62):
        H.add(P, prism([(-16, 0), (16, 0), (12, 92), (-12, 92)], z - 5, z + 5, "Z"), "steel_dark", tag="post", share="post"); q = box((0, 90, z), (74, 8, 44)); H.add(P, q, "steel_dark", tag="foot", share="foot")
    H.add(P, lathe([(-66, 0), (-66, 13), (-60, 16.5), (-20, 15), (0, 17), (22, 15), (60, 16.5), (66, 13), (66, 0)], (0, 0, 0), "Z", 14), "rubber", tag="grip")
    fa = lambda F: np.stack([F[:, 0] - 205, 100 - 68 * np.cos(F[:, 1] / 74.) - 14 + F[:, 2] * -np.cos(F[:, 1] / 74.), 8 + 74 * np.sin(F[:, 1] / 74.) + F[:, 2] * np.sin(F[:, 1] / 74.)], 1)                # band around the forearm
    st = slab(fillet([(-36, -112, 6), (36, -112, 6), (36, 112, 6), (-36, 112, 6)], 60), 5, 0); st = bend(st, Map(fa, lambda Q: np.stack([Q[:, 0] + 205, np.arctan2((Q[:, 2] - 8) / 74, -(Q[:, 1] - 86) / 68) * 74, np.zeros(len(Q))], 1)), xs=[], step=(24, 30), outline=fillet([(-36, -112, 6), (36, -112, 6), (36, 112, 6), (-36, 112, 6)]), open_back=False); H.add(P, st, "webbing", tag="cradle")
    H.add(P, bend(slab(fillet([(-118, -92, 24), (72, -92, 24), (72, 104, 24), (-118, 104, 24)]), 16, 4), Map(lambda F: to(np.stack([F[:, 0] - 190, F[:, 1], -7 - F[:, 2]], 1)), lambda Q: back(Q) * (1, 1, -1) + (190, 0, -7)), step=(48, 60)), "foam_black", tag="pad", uv=.5)
    # what the front says
    H.mark("stencil", text="NO", at=(0, 110, 178), side="F", size=212, fill="white", reach=60, only=["shield"], font="stencil"); H.mark("stencil", text="REFUNDS", at=(0, 110, -32), side="F", size=103, fill="white", reach=80, only=["shield"], font="stencil")
    H.mark("label", image="big_sale", at=(178, 90, -372), side="F", w=150, h=150, rot=-9, reach=60, wear=.62, only=["shield"]); H.mark("label", image="price:$99:95:SKU 6601-V", at=(-188, 90, -432), side="F", w=150, h=88, rot=4, reach=60, wear=.5, only=["shield"])
    H.mark("hits", at=[(-70, 100, 330), (120, 100, 262), (-214, 80, 120), (52, 104, 62), (205, 85, -62), (-120, 100, -196), (20, 104, -330), (-236, 75, 402), (96, 100, -496)], side="F", size=[13, 11, 12, 15, 10, 13, 12, 9, 11], reach=70, only=["shield"]); H.mark("scuff", at=(0, 100, -600), side="F", w=620, h=300, amount=1.0, reach=90, only=["shield"])


HC = np.array((0., -8., 1706.))
def shell_point(th, k, rx=121., ry=146., rz=127., rim=None, lift=0.):
    """Helmet surface: th = degrees from the front (positive to his right), k = 0 crown .. 1 rim."""
    a = math.radians(th); z = rim(abs(th)); e1 = math.asin(max(-.0, min(1., (z - HC[2]) / rz))) if z > HC[2] else -(HC[2] - z) / rz; e = math.pi / 2 + (e1 - math.pi / 2) * k; c = math.cos(e) if e > 0 else 1.; h = math.sin(e) if e > 0 else e; p = 2.25; sx, cy = math.sin(a), math.cos(a); q = (abs(sx) ** p + abs(cy) ** p) ** (-1 / p); return HC + np.array((sx * q * (rx + lift) * c, cy * q * (ry + lift) * c, h * (rz + lift)))


def helmet(H, S):
    P = "riot_helmet"; rim = lambda a: 1750 - 96 * ease(52, 86, a) - 18 * ease(104, 140, a) + 10 * ease(160, 180, a); th = list(np.linspace(-180, 180, 29)[:-1]); ph = [0, .14, .29, .45, .60, .75, .89, 1.]
    H.add(P, dome(lambda a, k: shell_point(a, k, rim=rim), th, ph, 5, True, "shell"), "gear_black", tag="shell", limit=58, hard=60)
    e = [tuple(shell_point(a, 1., rim=rim, lift=-1.)) for a in np.linspace(-180, 180, 31)[:-1]]; H.add(P, sweep(e, 5.2, 5, closed=True), "rubber", tag="rim", uv=.7, hard=75)
    # raised spine and side ridges pressed into the shell
    for x0, w, a0, a1 in ((0, 26, -8, 172),):
        pts, nr = [], []
        for a in np.linspace(a0, a1, 9): t = math.radians(a); pts.append(HC + (x0, math.cos(t) * 146.6, max(math.sin(t), -.35) * 127.6)); nr.append(unit((0, math.cos(t) / 146, math.sin(t) / 127)))
        H.add(P, ribbon(np.array(pts), np.array(nr), w, 3.6), "gear_black", bevel=1.4, tag="spine", hard=60)
    # visor hinge: big plastic knobs on a bracket
    for sx in (1, -1):
        c = shell_point(sx * 78, .80, rim=rim); n = unit((sx, .16, .10)); H.add(P, place(tray(fillet([(-26, -20, 12), (26, -20, 12), (34, 16, 12), (-30, 20, 12)], 45), 9, -4), c + n * 2, n, (0, 1, 0)), "polymer", tag="bracket", share=None); H.add(P, place(lathe([(0, 0), (0, 17), (8, 17), (11, 14.5), (11, 7), (9, 6), (9, 0)], axis="Z", seg=12), c + n * 6, n, (0, 1, 0)), "polymer_smooth", tag="knob", hard=40, share="knob")
        H.add(P, place(prism(stadium(-10, 0, 10, 0, 2.4, 3), 9, 13, "Z"), c + n * 6, n, (0, 1, .4)), "steel", tag="knobslot", share="knobslot")
    # chin cup and straps
    for sx in (1, -1): a = shell_point(sx * 84, 1., rim=rim); q = smooth_path([a + (-sx * 6, 0, 8), a + (-sx * 16, 6, -34), (sx * 62, 62, 1592), (sx * 26, 92, 1570)], 4); S.add(P, ribbon(q, [unit((sx, .45, -.12))] * len(q), 18, 2), "cloth", look=dict(kind="webbing", col=(.040, .040, .043)), tag="chin", uv=.7)
    # sun shade: thin peak over the visor
    H.mark("label", image="tag", at=(0, 150, 1790), side=((0, .86, .5), (-1, 0, 0)), w=40, h=40, reach=30, wear=.45, only=["shell"]); H.mark("stencil", text="0730", at=(0, -150, 1716), side="K", size=30, fill="white", reach=40, only=["shell", "spine"], font="stencil")
    # the visor itself and its frame
    V = "riot_visor"; vr = lambda a, z: (lambda s, c, q: np.array((s * q * (134 + (1770 - z) * .012), -8 + c * q * (164 + (1770 - z) * .10), z)))(math.sin(math.radians(a)), math.cos(math.radians(a)), (abs(math.sin(math.radians(a))) ** 2.3 + abs(math.cos(math.radians(a))) ** 2.3) ** (-1 / 2.3)); lowz = lambda a: 1566 + 62 * ease(40, 84, abs(a)); A = np.linspace(-84, 84, 15); Z = [0, .34, .68, 1.]
    pane = [[vr(a, 1776 + (lowz(a) - 1776) * k) for a in A] for k in Z]; Pn = np.array(pane); ob = C._ob(Pn.reshape(-1, 3), [(i * 15 + j, i * 15 + j + 1, (i + 1) * 15 + j + 1, (i + 1) * 15 + j) for i in range(3) for j in range(14)], "pane", recalc=False)
    if (ob.data.polygons[20].normal @ Vector((0, 1, 0))) < 0: ob.data.flip_normals()
    H.add(V, ob, "glass_dark", material="gb_glass_riot_visor", tag="visor")
    top = np.array([vr(a, 1776) for a in A]); nt = np.array([unit((p - HC) * (1, 1, 0)) for p in top]); H.add(V, ribbon(top + (0, 0, -7) - nt * 3, nt, 22, 9), "polymer", bevel=2, tag="visorbar", hard=60); H.add(V, sweep([tuple(p) for p in [top[0]] + [vr(A[0], z) for z in (1720, 1665)] + [vr(a, lowz(a)) for a in A] + [vr(A[-1], z) for z in (1665, 1720)] + [top[-1]]], 3.4, 5), "rubber", tag="visoredge", uv=.6, hard=75)
    # padded neck flap at the back
    N = "riot_neck"; g = lambda a, k: (lambda p: p * (1, 1, 0) + (0, 0, p[2] - 92 * k) + np.array((math.sin(math.radians(a)) * 8 * k, -10 * k + math.cos(math.radians(a)) * 5 * k, 0)))(shell_point(a, 1., rim=rim, lift=-7)); a_ = np.linspace(104, 256, 13); Pn = np.array([[g(a if a <= 180 else a - 360, k) + unit((g(a if a <= 180 else a - 360, k) - HC) * (1, 1, 0)) * (6 * math.sin(math.pi * min(1, k * 1.0))) for a in a_] for k in (0, .33, .66, 1.)]); In = Pn - np.array([[unit((p - HC) * (1, 1, 0)) for p in r] for r in Pn]) * 9
    S.add(N, grid_solid(Pn, In, 9, "flap"), "cloth", bevel=3, seg=1, look=dict(kind="nylon", col=(.042, .044, .050), quilt=("rows", 31), flat="z"), tag="flap", hard=70)


def _strap(P, N, w, thick):
    """Padded strap: a ribbon with rounded cross section."""
    P, N = np.asarray(P), np.asarray(N); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); X = np.cross(D, N); X /= np.linalg.norm(X, axis=1, keepdims=True); G = np.array([[p + x * u * w / 2 + n * thick * h for u, h in ((-1, .25), (-.72, .92), (0, 1.05), (.72, .92), (1, .25))] for p, x, n in zip(P, X, N)]); B = np.array([[p + x * u * w / 2 for u in (-1, -.72, 0, .72, 1)] for p, x in zip(P, X)]); return grid_solid(G, B, thick, "strap")


def armor(H, S):
    T = torso(); front = on_tube(T, 13); Tb = back_torso(); rear = on_tube(Tb, 13); G = "gear_black"
    # padded vest below the shells: front and back panel, shoulder bridges, side wings
    vest = dict(kind="nylon", col=(.056, .059, .068), bind=11, stitch=[8, 14], worn=.8); S.add("riot_vest", pad([(-150, 52, 40), (150, 52, 40), (178, 150, 60), (166, 262, 60), (140, 330, 50), (128, 418, 26), (72, 434, 20), (54, 396, 40), (-54, 396, 40), (-72, 434, 20), (-128, 418, 26), (-140, 330, 50), (-166, 262, 60), (-178, 150, 60)], on_tube(T, 3), 9, 3, 30, 0, 1, (60, 64)), "cloth", look=vest, tag="front")
    S.add("riot_vest", pad([(-168, 60, 40), (168, 60, 40), (184, 150, 60), (178, 262, 60), (146, 330, 50), (132, 428, 26), (66, 446, 20), (48, 428, 30), (-48, 428, 30), (-66, 446, 20), (-132, 428, 26), (-146, 330, 50), (-178, 262, 60), (-184, 150, 60)], on_tube(Tb, 3), 9, 3, 30, 0, 1, (60, 64)), "cloth", look=vest, tag="back")
    # padded bridges over the shoulders and the stand-up collar
    a, n = over(94, 8, 158, 6, 11); S.add("riot_bridge", _strap(a, n, 66, 13), "cloth", look=dict(vest, bind=9, stitch=[12]), tag="bridge", hard=60)
    C1 = np.array([[(lambda th, k: np.array((math.sin(th) * (92 - 6 * k), -30 + math.cos(th) * (88 - 8 * k), 1476 + (46 + 16 * (1 - math.cos(th)) * .5) * k)))(math.radians(q), k) for q in np.linspace(38, 322, 19)] for k in (0, .5, 1.)]); C1[1] += (C1[1] - (0, -30, 1500)) * (.045, .045, 0); S.add("riot_collar", grid_solid(C1, thick=13, name="collar", back=True), "cloth", look=dict(vest, bind=9, stitch=[12], quilt=("cols", 46)), tag="collar", hard=60)
    # chest shell (right half), belly lames, back shell with spine, all in scuffed polymer
    H.add("riot_chest", shell([(7, 236, 8), (118, 226, 26), (160, 262, 34), (150, 330, 30), (128, 404, 26), (84, 414, 18), (62, 388, 24), (7, 368, 10)], front, 5.5, 0, 1, (32, 36), relief=lambda x, y: 9 * math.exp(-((x - 72) / 62) ** 2 - ((y - 312) / 70) ** 2)), G, tag="plate", look=dict(fields=[([(24, 254, 10), (112, 246, 22), (138, 272, 24), (130, 328, 22), (110, 376, 18), (72, 370, 20), (24, 348, 12)], 4.5, 7)]))
    H.add("riot_mid", shell([(-17, 226, 8), (17, 226, 8), (13, 382, 10), (-13, 382, 10)], on_tube(T, 20), 5, 0, 1, (40, 42)), G, tag="plate2")
    for i, (y0, y1, w) in enumerate(((172, 238, 142), (116, 184, 136), (58, 128, 126))):
        H.add("riot_belly", shell([(-w + 14, y0, 16), (w - 14, y0, 16), (w, y0 + 24, 14), (w - 6, y1, 14), (-w + 6, y1, 14), (-w, y0 + 24, 14)], on_tube(T, 14 + i * 3.2), 5, 0, 1, (36, 90)), G, tag="lame", uv=.9, look=dict(fields=[([(-w + 34, y0 + 16, 8), (w - 34, y0 + 16, 8), (w - 38, y0 + 34, 8), (-w + 38, y0 + 34, 8)], 3., 6)]))
    H.add("riot_back", shell([(6, 150, 10), (112, 144, 30), (158, 196, 40), (152, 300, 40), (128, 408, 30), (78, 424, 18), (6, 412, 10)], rear, 5.5, 0, 1, (38, 46)), G, tag="plate", uv=.85, look=dict(fields=[([(34, 176, 10), (106, 172, 24), (130, 204, 28), (124, 290, 26), (34, 290, 10)], 4., 7), ([(34, 312, 10), (122, 312, 14), (106, 386, 20), (34, 386, 10)], 4., 7)]))
    for i in range(4): y = 116 + i * 74; H.add("riot_spine", shell([(-24, y, 9), (24, y, 9), (19, y + 82, 9), (-19, y + 82, 9)], on_tube(Tb, 20 + (3 - i) * 1.2), 6, 0, 1, (60, 41), arc_step=50), G, tag="lame", uv=.8, share=f"spine{i % 2}")
    # buckles and webbing at the sides
    for i, y in enumerate((112, 196)):
        S.add("riot_side", band([(128, y + 6), (190, y), (262, y - 2)], on_tube(T, 8), 38, 3, step=40), "cloth", look=dict(kind="webbing", col=(.040, .040, .043)), tag="strap", uv=.8); H.add("riot_side", shell([(-19, -24, 5), (19, -24, 5), (19, 24, 5), (-19, 24, 5)], on_tube(T, 9, 0, 186, y), 7, 0, xs=[], ys=[], arc_step=90, base=2), "polymer_smooth", tag="buckle", share="rbuckle", look=dict(fields=[([(-9, -17, 2), (-3, -17, 2), (-3, 17, 2), (-9, 17, 2)], -5., 1.5), ([(3, -17, 2), (9, -17, 2), (9, 17, 2), (3, 17, 2)], -5., 1.5)]))
    # shoulder: big cap and two lames on the upper arm
    J = MM(R.HEAD["upperarm_r"]); E = MM(R.HEAD["forearm_r"]); ax = unit(E - J); o = unit((.80, -.02, .60)); ball = on_ball(J + (-6, -2, -12), o, -ax, (98, 102, 92))
    H.add("riot_shoulder", shell([(-92, -88, 38), (92, -88, 38), (112, 10, 46), (78, 98, 48), (-78, 98, 48), (-112, 10, 46)], ball, 5.5, 0, 1, (33, 34)), G, tag="cap", look=dict(fields=[([(-66, -62, 24), (66, -62, 24), (82, 6, 28), (54, 70, 32), (-54, 70, 32), (-82, 6, 28)], 4.5, 7)])); U = limb("upper")
    for i, t in enumerate((92, 140)): H.add("riot_shoulder", shell([(-76 + i * 6, t, 14), (76 - i * 6, t, 14), (66 - i * 6, t + 64, 18), (-66 + i * 6, t + 64, 18)], on_tube(U, 11 - i * 4), 5, 0, 1, (30, 80)), G, tag="lame")
    S.add("riot_shoulder", pad([(-88, -84, 38), (88, -84, 38), (106, 10, 46), (74, 94, 48), (-74, 94, 48), (-106, 10, 46)], on_ball(J + (-6, -2, -12), o, -ax, (86, 90, 80)), 9, 4, 24, 0, 1, (44, 46)), "cloth", look=dict(vest, bind=8, stitch=[]), tag="liner", uv=.7)      # padding inside, so that no gap shows below the cap
    # forearm guard with straps, elbow cup
    Fo = limb("fore"); H.add("riot_fore", shell([(-52, 34, 20), (52, 34, 20), (56, 110, 30), (40, 214, 16), (-40, 214, 16), (-56, 110, 30)], on_tube(Fo, 8), 5, 0, 1, (28, 60)), G, tag="guard", look=dict(fields=[([(-13, 52, 8), (13, 52, 8), (10, 198, 8), (-10, 198, 8)], 5., 6), ([(-42, 60, 8), (-24, 60, 8), (-21, 188, 8), (-32, 188, 8)], 2.6, 4), ([(24, 60, 8), (42, 60, 8), (32, 188, 8), (21, 188, 8)], 2.6, 4)]))
    for t in (74, 172): S.add("riot_fore", hoop(Fo, t, 26, 2.4, 6., 13), "cloth", look=dict(kind="webbing", col=(.040, .040, .043)), tag="strap", uv=.6, share="fstrap")
    eb = unit((.62, -.66, .28)); H.add("riot_elbow", shell([(-46, -52, 26), (46, -52, 26), (52, 6, 30), (34, 52, 26), (-34, 52, 26), (-52, 6, 30)], on_ball(E + (-4, 2, 0), eb, -unit(E - J), (66, 70, 62)), 5, 0, 1, (32, 32)), G, tag="cup", look=dict(fields=[([(-26, -30, 16), (26, -30, 16), (22, 30, 16), (-22, 30, 16)], 4., 6)]))
    # legs: thigh plate on a padded panel, knee cup, shin guard
    Th = limb("thigh"); S.add("riot_thigh", pad([(-104, 84, 30), (92, 96, 30), (84, 236, 40), (64, 316, 34), (-72, 316, 34), (-92, 236, 40)], on_tube(Th, 2), 7, 3, 26, 0, 1, (50, 76)), "cloth", look=vest, tag="pad"); H.add("riot_thigh", shell([(-86, 104, 26), (74, 116, 26), (66, 232, 34), (46, 296, 26), (-56, 296, 26), (-76, 232, 34)], on_tube(Th, 11), 5, 0, 1, (32, 60)), G, tag="plate", look=dict(fields=[([(-62, 126, 16), (50, 136, 16), (44, 222, 20), (28, 274, 16), (-38, 274, 16), (-54, 222, 20)], 4., 7)]))
    Kn = MM(R.HEAD["calf_r"]); H.add("riot_knee", shell([(-52, -62, 28), (52, -62, 28), (62, 0, 34), (46, 64, 28), (-46, 64, 28), (-62, 0, 34)], on_ball(Kn + (0, -6, 0), (.05, 1, .06), (0, 0, 1), (90, 104, 99)), 6, 0, 1, (32, 32)), G, tag="cup", look=dict(fields=[([(-34, -38, 20), (34, -38, 20), (40, 0, 22), (28, 40, 20), (-28, 40, 20), (-40, 0, 22)], 4.5, 7)]))
    Sh = limb("shin"); H.add("riot_shin", shell([(-62, 82, 22), (62, 82, 22), (78, 170, 40), (52, 352, 20), (-52, 352, 20), (-78, 170, 40)], on_tube(Sh, 8), 5.5, 0, 1, (28, 56)), G, tag="guard", look=dict(fields=[([(-14, 100, 9), (14, 100, 9), (11, 332, 9), (-11, 332, 9)], 6., 7), ([(-48, 108, 9), (-27, 108, 9), (-24, 322, 9), (-39, 322, 9)], 3., 4), ([(27, 108, 9), (48, 108, 9), (39, 322, 9), (24, 322, 9)], 3., 4)]))
    for t in (112, 262): S.add("riot_shin", hoop(Sh, t, 30, 2.4, 9., 13), "cloth", look=dict(kind="webbing", col=(.040, .040, .043)), tag="strap", uv=.5, share="sstrap")


def build(H, S): shield(H); helmet(H, S); armor(H, S)
