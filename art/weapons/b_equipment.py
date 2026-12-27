"""Equipment: everything a shopper throws, plants, swallows, wears or calls with. Stands on its bottom center unless noted, front = +Y.
    python3 art/weapons/b_build.py b_equipment --only eq_frag,eq_medkit         (eq_bolt is in b_crossbow.py, eq_dart in b_blaster.py)
Extra meshes for the hands: eq_frag and eq_smoke are complete; `_live` is the same can without pin and lever, `_pin` and `_lever` are the loose pieces in the same place."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
want = lambda n: ONLY is None or n in ONLY
LOD = ((1.0, 2.2), (.40, 7.0), (.14, 1e9)); SMALL = ((1.0, 1.6), (.40, 5.0), (.16, 1e9))
ringpts = lambda r, w, n=8: [(w * math.sin(2 * math.pi * k / n), r + w * math.cos(2 * math.pi * k / n)) for k in range(n)]


def grip_bar(pts, radius, seg=12, step=7.0):
    """Round handle along a curve in the xz plane; radius(t) with t from 0 to 1 along it."""
    P = spline(pts, step); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 2], T[:, 1] * 0, T[:, 0]], 1); a = np.linspace(0, 2 * math.pi, seg, endpoint=False); R = radius(d / d[-1])
    return loft([[tuple(P[i] + R[i] * (math.cos(q) * N[i] + math.sin(q) * np.array((0, 1, 0)))) for q in a] for i in range(len(P))])

def fuse(g, main, pin, lever, z, R, drop, key, paint="paint_olive"):
    """Igniter head on a can of radius R whose top is at z: striker housing, curved safety lever on the +Y side, split pin with its ring on the left."""
    A = lambda part, ob, mat, sh, **k: g.add(part, ob, mat, share=f"{key}_{sh}", **k)
    A(main, lathe([(z - 3, 0), (z - 3, 14.6), (z + 1.6, 14.6), (z + 2.6, 13.6), (z + 7.5, 13.0), (z + 7.5, 0)], axis="Z", seg=24), "steel", "neck", tag="fuse")
    h = prism(fillet([(-11, z + 7, 1), (-11, z + 19, 4), (-4, z + 23.5, 5), (7, z + 23.5, 3), (12, z + 19, 3), (12, z + 7, 1)]), -8.4, 8.4); cut(h, prism(fillet([(-13, z + 14), (-6, z + 14, 2), (2, z + 18.4, 2), (13, z + 18.4), (13, z + 30), (-13, z + 30)]), -5.4, 5.4)); A(main, h, "alu_raw", "head", bevel=.7, tag="fuse")
    A(main, cyl((-9.4, -7.6, z + 18.6), 1.7, 18.8, "X", 10, .3), "steel_bright", "hinge", tag="fuse"); A(main, cyl((-3.4, -3, z + 17), 3.2, 6.8, "X", 12, .4), "steel_dark", "striker", tag="fuse")
    c = fillet([(-11.8, z + 21.6), (-7.6, z + 26.2, 3.4), (10.5, z + 25.4, 7), (R + 4.0, z + 6, 12), (R + 5.2, z - drop * .55, 60), (R + 3.6, z - drop + 7, 14), (R + 7.4, z - drop), (R + 6.2, z - drop - .6), (R + 2.2, z - drop + 7, 12), (R + 3.8, z - drop * .55, 60), (R + 2.6, z + 6.6, 11), (9.9, z + 24.0, 6), (-7.0, z + 24.6, 2.4), (-10.8, z + 20.6)])
    lv = prism(c, -7.4, 7.4); cut(lv, prism(ngon(0, z + 18, 3.2, 14), 5, 20, "Y")); A(lever, lv, paint, "lever", bevel=.45, tag="lever", uv=1.0)
    for s in (-1, 1): ear = prism(fillet([(-9.6, z + 15, 2), (3, z + 19, 3), (9, z + 25), (-8, z + 25.4)]), s * 8.7 - .6, s * 8.7 + .6); A(lever, ear, paint, f"ear{s}", tag="lever")
    A(pin, cyl((-13.5, 6.4, z + 14.6), 1.25, 25.5, "X", 8, .2), "steel_bright", "pin", tag="pin")
    for a in (24, -20): t = cyl((0, 0, 0), .85, 6.4, "X", 6); rot(t, a, "Y"); A(pin, move(t, (11.4, 6.4, z + 14.6)), "steel_bright", f"split{a}", tag="pin")
    A(pin, lathe(ringpts(3.1, 1.0, 6), (-15.6, 6.4, z + 14.6), "Y", 12, closed=True), "steel_bright", "eye", tag="pin"); rg = lathe(ringpts(13.6, 1.25, 8), (0, 0, 0), "X", 30, closed=True); rot(rg, 9, "Y"); A(pin, move(rg, (-17.4, 6.4, z + .6)), "steel_bright", "ring", tag="ring")


def can_parts(g, z, R, drop, paint, mid):
    """Everything twice: complete in the main mesh, and split into live / pin / lever. Copies share their place on the texture. Origin = middle of the can (height mid), so it tumbles right."""
    g.extra["hidden"] = ["live", "pin", "lever"]                          # the main mesh is already complete
    g.parts["body"]["origin"] = (0, 0, mid); g.part("live", (0, 0, mid), socket=False); g.part("pin", (-17.4, 6.4, z + .6)); g.part("lever", (0, -7.6, z + 18.6)); fuse(g, "body", "body", "body", z, R, drop, "f", paint); fuse(g, "live", "pin", "lever", z, R, drop, "f", paint)


if want("eq_frag"):
    g = Gun("eq_frag", tex=1024, lods=LOD); can_parts(g, 60, 31, 50, "paint_olive", 32); R = lambda z: 31.0 * max(1e-3, 1 - abs((z - 32) / 30.6) ** 2.7) ** .43
    for part in ("body", "live"):
        cutz = [11.0, 18.6, 47.4, 54.6]; pr = [(1.5, 0), (1.5, R(4) - 1.5), (3.2, R(4))]
        for z in np.linspace(5.2, 59.4, 15):
            if all(abs(z - q) > 2.6 for q in cutz): pr.append((z, R(z)))
        for q in cutz: pr += [(q - 1.9, R(q - 1.9)), (q - 1.0, R(q) - 1.9), (q + 1.0, R(q) - 1.9), (q + 1.9, R(q + 1.9))]
        pr = sorted(pr[3:]); b = lathe([(1.5, 0), (1.5, R(4) - 1.5), (3.2, R(4))] + pr + [(60.5, 13.0), (60.5, 0)], axis="Z", seg=40); cut(b, *[rot(box((0, 34, zc), (2.4, 12, hh)), 36 * k + 18, "Z") for k in range(10) for zc, hh in ((9, 24.4), (57, 24.6))]); g.add(part, b, "paint_olive", tag="shell", share="shell", uv=1.05)
        g.add(part, lathe([(58.2, 13), (58.2, R(58.2) + .35), (60.9, 14.9), (60.9, 13)], axis="Z", seg=30, closed=True), "paint_yellow", tag="band", share="band")
    for sd, x in (("L", -31), ("R", 31)): g.text("FRAG", (x, 0, 33.2), sd, 7.4, depth=0, font="print", fill="yellow", reach=9, only="shell", spacing=1.05); g.text("VC-4  LOT 1127", (x, 0, 26.6), sd, 2.7, depth=0, fill="yellow", reach=9, only="shell")
    g.label("frag_sticker", (0, -31, 33.6), "K", 23, 12, reach=5, wear=.25, only="shell"); g.wear((-31, 0, 32), 24, .6, "rub"); g.wear((0, 0, 5), 22, .5, "dirt"); g.wear((0, 36, 40), 26, .8, "rub")
    g.socket("grip", (0, 0, 32)); g.extra.update(mid=(0, 0, 42), hold=dict(pos=(.06, .30, -.09), yaw=30, pitch=0, roll=0)); prop_views(g, (-32, -32, 0), (32, 38, 86), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_smoke"):
    g = Gun("eq_smoke", tex=1024, lods=LOD); can_parts(g, 117, 31, 66, "paint_smoke", 60)
    for part in ("body", "live"):
        b = lathe([(2.2, 0), (2.2, 27.4), (0, 28.6), (0, 30.4), (1.2, 31.4), (3.2, 31.4), (4.6, 30.4), (22, 30.4), (23.2, 31.2), (25.2, 31.2), (26.4, 30.4), (92, 30.4), (93.2, 31.2), (95.2, 31.2), (96.4, 30.4), (112.6, 30.4), (114, 31.4), (116.4, 31.4), (117.6, 30.4), (117.6, 28.6), (115.6, 27.6), (115.6, 0)], axis="Z", seg=40); g.add(part, b, "paint_smoke", tag="shell", share="shell", uv=1.0)
        for k in range(4): a = math.pi / 4 + k * math.pi / 2; g.add(part, place(lathe([(-.4, 0), (-.4, 4.3), (.45, 4.6), (.6, 0)], axis="Z", seg=14), (21.4 * math.cos(a), 21.4 * math.sin(a), 115.6)), "foil", tag="foil", share="foil")
    g.marks.append(dict(kind="sleeve", image="smoke_wrap", at=(0, 0, 69), axis=(0, 0, 1), up0=(0, -1, 0), h=86, r=30.4, only="shell", wear=.16, rough=.42, reach=1.2)); g.wear((0, 0, 4), 30, .6, "dirt"); g.wear((-31, 0, 60), 34, .5, "rub")
    g.socket("grip", (0, 0, 60)); g.socket("nozzle", (0, 0, 117)); g.extra.update(mid=(0, 0, 68), hold=dict(pos=(.08, .36, -.13), yaw=30, pitch=0, roll=0)); prop_views(g, (-32, -32, 0), (32, 40, 144), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_claymore"):
    g = Gun("eq_claymore", tex=1024, lods=LOD); YC, RM = -213.0, 213.0
    def slab(x1, t, z0, z1, r, grow=0.0):
        def f(p): q = np.stack([abs(np.hypot(p[:, 0], p[:, 1] - YC) - RM) - (t - r), abs(p[:, 0]) - (x1 - r), abs(p[:, 2] - (z0 + z1) / 2) - ((z1 - z0) / 2 - r)], 1); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r - grow
        return f
    def bow(t0, t1, z0, z1, r, x0, x1, n):
        """Piece of the curved case: rounded section (thickness, height) carried along the arc from x0 to x1."""
        sec = fillet([(t0, z0, r), (t1, z0, r), (t1, z1, r), (t0, z1, r)], tol=.25); return loft([[((RM + t) * math.sin(a), YC + (RM + t) * math.cos(a), z) for t, z in sec] for a in np.linspace(math.asin(x0 / RM), math.asin(x1 / RM), n)])
    g.add("body", bow(-14.2, 13.6, 38, 115, 1.0, -104, 104, 15), "case_olive", tag="case", uv=1.05)
    for z0, z1 in ((35, 44.5), (108.5, 118)): g.add("body", bow(-15.6, 15.6, z0, z1, 3.4, -100, 100, 15), "case_olive", tag="case", uv=1.0)
    for s in (-1, 1):
        g.add("body", bow(-16.2, 16.2, 34.2, 118.8, 4.6, *sorted((s * 98, s * 108.4)), 3), "case_olive", bevel=1.8, seg=2, tag="case", uv=1.0); g.add("body", lathe([(117, 0), (117, 9.0), (118.6, 9.0), (120.2, 7.6), (124, 7.4), (124, 0)], (s * 60, -1, 0), "Z", 22), "case_olive", tag="case", share="well")
        for d in (-1, 1): g.add("body", prism(fillet([(-8.6, 37), (8.6, 37), (6.2, 30, 3), (0, 28.4, 5), (-6.2, 30, 3)]), s * 66 + d * 10.2 - 1.5, s * 66 + d * 10.2 + 1.5), "case_olive", bevel=.5, tag="case", share="ear")
    sight = prism(fillet([(-9, 117), (9, 117), (9, 125, 2), (5.4, 125, 1), (5.4, 121.4, 2), (-5.4, 121.4, 2), (-5.4, 125, 1), (-9, 125, 2)]), -9, 3, "Y"); g.add("body", move(sight, (-24, -1, 0)), "case_olive", bevel=.4, tag="sight")
    for s in (-1, 1):
        g.add("body", cyl((s * 60, -1, 123), 6.0, 7, "Z", 16, .8), "polymer", tag="plug", share="plug")
        g.add("body", prism([(s * 60 + r * math.cos(k * math.pi / 14), -1 + r * math.sin(k * math.pi / 14)) for k, r in enumerate((6.8, 6.8, 6.1, 6.1) * 7)], 124.6, 128.6, "Z"), "polymer", bevel=.35, seg=1, tag="plug", share="plugk")      # ribs for the fingers
        for d in (-1, 1):                                               # scissor legs, flat steel with a folded edge
            foot = np.array((s * 66 + d * 5.5, d * 33, 0.0)); top = np.array((s * 66 + d * 5.5, 0, 33.6)); u = (foot - top) / np.linalg.norm(foot - top); n = np.array((0, u[2], -u[1])); L = np.linalg.norm(foot - top)
            lg = prism(fillet([(-4.6, 0, 4), (4.6, 0, 4), (4.6, L - 4), (0, L + 2.4), (-4.6, L - 4)]), -.8, .8); lg.data.transform(Matrix([[*r, 0] for r in np.stack([np.array((1.0, 0, 0)), n, u], 1).tolist()] + [[0, 0, 0, 1]])); g.add("body", move(lg, tuple(top)), "steel_dark", bevel=.25, tag="leg", share=f"leg{d}", uv=.9)
        g.add("body", cyl((s * 66 - 13.4, 0, 33.6), 1.7, 26.8, "X", 10, .3), "steel", tag="pivot", share="piv")
    # trigger box with its eye and lamp, wired into the plugs, held on with tape
    bx_ = s_sub(s_box((-19, -11, 117), (19, 17, 137), 3.2), s_cyl((-8, 12, 128), (-8, 22, 128), 5.4, .3), k=.8); mold(g, "body", bx_, (-20, -12, 116), (20, 18, 138), "plastic_black", vox=1.0, tris=620, tag="sensor", uv=1.1)
    g.add("body", lathe([(11.6, 0), (11.6, 5.3), (12.6, 5.2), (14.6, 3.4), (15.4, 0)], (-8, 0, 128), "Y", 18), "glass_dark", tag="lens"); g.add("body", lathe([(16.2, 3.4), (18.0, 3.2), (19.6, 2.2), (20.2, 0)], (9, 0, 128), "Y", 14), "glow_red", tag="led")
    g.add("body", tube((9, 16.4, 128), 5.0, 3.3, 1.8, "Y", 16, .3), "chrome", tag="ledring"); tl = lathe([(0, 1.6), (7, 1.8), (9, 2.2), (10.4, 0)], axis="Z", seg=10); g.add("body", move(rot(tl, 22, "Y"), (6, 2, 137)), "chrome", tag="switch"); g.add("body", cyl((6, 2, 136.4), 3.8, 2.0, "Z", 10, .4), "steel", tag="switch")
    for s, m in ((-1, "wire_red"), (1, "wire_black")): g.add("body", cable([(s * 17, 2, 126), (s * 25, 1, 128), (s * 36, -3, 141), (s * 52, -2, 142), (s * 60, -1, 136), (s * 60, -1, 128)], 1.7, 8, 5), m, tag="wire", uv=.8)
    tp = s_sub(s_and(s_grow(s_add(slab(108, 15.6, 35, 118, 5), s_box((-19, -11, 117), (19, 17, 137), 3.2), k=2.0), .55), s_rot(s_box((-12.5, -60, 96), (-1.5, 60, 150), .3), 4, "Y", (0, 0, 120)), k=.3), s_grow(slab(108, 15.6, 35, 118, 5), -1), s_grow(s_box((-19, -11, 117), (19, 17, 137), 3.2), -1), k=.3); mold(g, "body", tp, (-19, -20, 94), (5, 20, 140), "ducttape", vox=1.0, tris=620, tag="tape", uv=.9)
    g.text("FRONT TOWARD", (0, 6, 84), "F", 12.4, depth=-1.0, fill=(.27, .265, .18), alpha=.75, reach=14, only="case"); g.text("CUSTOMER", (0, 6, 62), "F", 14.6, depth=-1.0, fill=(.27, .265, .18), alpha=.75, reach=14, only="case", spacing=1.12); g.text("BACK", (0, -19, 82), "K", 12.4, depth=-1.0, fill=(.27, .265, .18), alpha=.75, reach=12, only="case"); g.text("EMPLOYEES ONLY", (0, -19, 62), "K", 8.2, depth=-1.0, fill=(.27, .265, .18), alpha=.75, reach=12, only="case")
    g.extra["emissive"] = {"led": (1.0, .045, .02)}; g.wear((0, 14, 74), 90, .55, "rub"); g.wear((0, 0, 34), 80, .6, "dirt"); g.wear((0, -20, 74), 60, .4, "smudge"); g.socket("grip", (0, 0, 74)); g.socket("sensor", (9, 21, 128)); g.socket("basket", (0, 0, 0)); g.extra.update(mid=(0, 0, 74), hold=dict(pos=(.05, .42, -.15), yaw=205, pitch=0, roll=0)); prop_views(g, (-109, -60, 0), (109, 36, 150), 1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_medkit"):
    g = Gun("eq_medkit", tex=1024, lods=LOD); case0 = s_box((-120, -40, 5), (120, 40, 170), 13); inner = s_grow(case0, -1.7); recess = lambda y: s_box((-77, min(y, y * 1.6), 14), (77, max(y, y * 1.6), 160), 5)
    ribs3 = [s_box((s * x - 3.2, -41.6, 30), (s * x + 3.2, 41.6, 140), 2.0) for s in (-1, 1) for x in (89, 101)]
    f = s_sub(s_add(case0, *ribs3, k=1.5), s_sub(s_box((-130, -1.1, 0), (130, 1.1, 180), .1), inner, k=.1), recess(38.4), recess(-38.4), s_box((-60, -20, 164), (60, 20, 190), 5), k=1.2); mold(g, "body", f, (-121, -43, 4), (121, 43, 171), "case_white", vox=2.0, tris=2600, tag="case", uv=1.0)
    corner = s_add(*[s_box((min(s * 97, s * 140), -60, z0), (max(s * 97, s * 140), 60, z1), 4) for s in (-1, 1) for z0, z1 in ((-10, 30), (146, 190))], k=.1); mold(g, "body", s_sub(s_and(s_grow(case0, 2.4), corner, k=2.0), s_grow(case0, -.8), k=.4), (-124, -44, 1), (124, 44, 174), "rubber_green", vox=1.9, tris=1500, tag="bumper", uv=.8)
    hd = s_path([(-50, 0, 164), (-49, 0, 181), (-40, 0, 189.5), (0, 0, 191), (40, 0, 189.5), (49, 0, 181), (50, 0, 164)], [6.5, 6.5, 7, 7.6, 7, 6.5, 6.5], k=2, step=8); mold(g, "body", lambda p: hd(p * np.array((1, .8, 1))), (-59, -11, 156), (59, 11, 200), "rubber_green", vox=1.5, tris=760, tag="handle", uv=.9)
    for s in (-1, 1): g.add("body", box((s * 50, 0, 167), (22, 26, 7)), "steel", bevel=1.2, tag="mount", share="mount"); g.add("body", cyl((s * 50 - 12, 0, 172), 3.4, 24, "X", 12, .5), "steel_bright", tag="mount", share="mountpin")
    for s in (-1, 1):
        x = s * 88; lt = prism(fillet([(38.6, 146, 1), (43.8, 147, 1.5), (45.4, 156, 2), (44.4, 170, 3), (36, 174.4, 3), (4, 174.4, 1), (4, 171.6, 1), (36, 170.6, 3), (38.6, 166, 1)]), x - 11, x + 11); g.add("body", lt, "steel_bright", bevel=.7, tag="latch", share="latch"); g.add("body", box((x, 41.4, 141), (26, 4, 12)), "steel", bevel=.8, tag="latch", share="lplate")
    for sx in (-1, 1):
        for sy in (-1, 1): g.add("body", cyl((sx * 88, sy * 24, 0), 8, 6.5, "Z", 14, .8), "rubber", tag="foot", share="foot")
    g.label("art_medkit", (0, 38.4, 87), "F", 138, 138, reach=3, wear=.22, only="case"); g.label("wordmark_green", (0, -38.4, 100), "K", 120, 24, reach=3, wear=.2, only="case"); g.label("refill", (0, -38.4, 72.5), "K", 88, 8.4, reach=3, wear=.12, only="case")
    g.wear((0, 0, 190), 40, .8, "rub"); g.wear((0, 0, 8), 120, .5, "dirt"); g.wear((88, 40, 150), 30, .5, "smudge"); g.socket("grip", (0, 0, 190)); g.extra.update(mid=(0, 0, 96), hold=dict(pos=(.04, .46, -.20), yaw=190, pitch=0, roll=0)); prop_views(g, (-124, -46, 0), (124, 46, 200), 1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_pills"):
    g = Gun("eq_pills", tex=1024, lods=SMALL); g.add("body", lathe([(1.2, 0), (1.2, 14), (0, 15.6), (0, 17.6), (1.6, 19.0), (57.5, 19.0), (60, 17.6), (61, 15.6), (65, 15.6)], axis="Z", seg=40), "amber", tag="bottle", uv=1.0)
    cp = [(62.0, 15.8), (62.0, 20.2), (62.8, 20.8), (75.6, 20.8), (77.0, 19.6), (77.2, 17.6), (76.4, 16.6), (76.4, 0)]; g.add("body", lathe(cp, axis="Z", seg=44), "plastic_white", tag="cap", uv=1.0); g.add("body", knurl_ring((0, 0, 64.0), 21.3, 10.8, 40, "Z", .7), "plastic_white", tag="capribs", uv=.9)
    g.marks.append(dict(kind="sleeve", image="art_pills_label", at=(0, 0, 29), axis=(0, 0, 1), up0=(0, -1, 0), h=36.6, w=100, r=19.0, only="bottle", wear=.10, rough=.46, reach=.5, thick=.10)); g.text("PUSH DOWN", (0, 1.6, 76.4), "T", 3.3, depth=-.25, reach=2, only="cap"); g.text("AND TURN", (0, -5.0, 76.4), "T", 3.3, depth=-.25, reach=2, only="cap")
    g.wear((0, 0, 70), 24, .6, "smudge"); g.socket("grip", (0, 0, 36)); g.extra.update(mid=(0, 0, 38), hold=dict(pos=(.05, .26, -.10), yaw=180, pitch=0, roll=0)); prop_views(g, (-22, -22, 0), (22, 22, 78), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_drink"):
    g = Gun("eq_drink", tex=1024, lods=LOD); H = 156.0
    g.add("body", lathe([(6.5, 0), (5.0, 9), (1.4, 18.5), (0, 21.6), (.5, 23.4), (3, 24.6), (9.4, 28.0), (12, 28.2), (143, 28.2), (145, 28.0), (151.4, 25.4), (152.6, 24.8), (153.6, 25.2), (H - .7, 26.2), (H, 25.6), (H - .3, 24.6), (153.2, 23.6), (150.6, 22.6), (150.0, 21.4), (150.9, 20.0), (151.3, 0)], axis="Z", seg=52), "can", tag="can", uv=1.05)
    op = prism([(9.6 * 1.05 * math.cos(t), 11.4 + 7.4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 23)[:-1]], 151.15, 151.42, "Z"); g.add("body", op, "hole", tag="mouth"); rm = [(9.9 * math.cos(t), 11.4 + 7.7 * math.sin(t), 151.45) for t in np.linspace(0, 2 * math.pi, 23)[:-1]]; g.add("body", sweep(rm, .42, 6, closed=True), "can", tag="tab", uv=.8)
    tb = prism(fillet([(-6.2, 4.5, 4), (6.2, 4.5, 4), (7.4, -6, 4), (6.4, -16.5, 6), (-6.4, -16.5, 6), (-7.4, -6, 4)]), 152.0, 153.5, "Z"); cut(tb, prism(fillet([(-4.0, -6.8, 3), (4.0, -6.8, 3), (3.8, -13.6, 3), (-3.8, -13.6, 3)]), 145, 160, "Z")); g.add("body", tb, "can", bevel=.45, seg=2, tag="tab"); g.add("body", lathe([(151, 3.4), (153.6, 3.2), (154.3, 2.2), (154.4, 0)], axis="Z", seg=14), "can", tag="tab")
    g.marks.append(dict(kind="sleeve", image="art_rush_label", at=(0, 0, 77.5), axis=(0, 0, 1), up0=(0, -1, 0), h=136, r=28.2, only="can", wear=.05, rough=.24, metal=.55, reach=2.2, thick=0.0)); g.marks.append(dict(kind="drops", only=None, amount=1.0))
    g.socket("grip", (0, 0, 78)); g.socket("mouth", (0, 18, 152)); g.extra.update(mid=(0, 0, 78), hold=dict(pos=(.06, .33, -.15), yaw=180, pitch=0, roll=0)); prop_views(g, (-29, -29, 0), (29, 29, 156), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_plate"):
    g = Gun("eq_plate", tex=1024, lods=LOD); poly = np.array(fillet([(-125, 1, 16), (125, 1, 16), (125, 212, 26), (74, 300, 18), (-74, 300, 18), (-125, 212, 26)], tol=.12)); yb = lambda x, z: 4 - (x / 125.0) ** 2 * 17.0 - ((z - 150) / 150.0) ** 2 * 3.0
    def span(x):
        """Lowest and highest point of the outline at x."""
        z = [p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(poly, np.roll(poly, -1, 0)) if abs(q[0] - p[0]) > 1e-6 and (p[0] - x) * (q[0] - x) <= 0]; return min(z), max(z)
    half = [0, 14, 28, 42, 56, 66, 72, 77, 82, 92, 102, 110, 116, 120.5, 123.4, 124.9]; secs = []
    for x in [-v for v in half[:0:-1]] + half:
        z0, z1 = span(x); e = min(1, (125.4 - abs(x)) / 5.0); T, r = 10.5 * (1 - (1 - e) ** 2 * .42), 4.4; hz = [z0 + r * (1 - math.cos(q)) for q in np.linspace(0, math.pi / 2, 4)] + list(np.linspace(z0 + r, z1 - r, 8))[1:-1] + [z1 - r * (1 - math.cos(q)) for q in np.linspace(math.pi / 2, 0, 4)]; off = [T - r * (1 - math.sin(q)) for q in np.linspace(0, math.pi / 2, 4)]; off = off + [T] * 6 + off[::-1]
        secs.append([(x, yb(x, z) + o, z) for z, o in zip(hz, off)] + [(x, yb(x, z) - o, z) for z, o in zip(hz[::-1], off[::-1])])
    g.add("body", loft(secs), "cordura", tag="plate", uv=1.0, wrap=None, hard=50)
    ins = lambda d: [(x * (1 - d / 125), 150 + (z - 150) * (1 - d / 150)) for x, z in [(-125, 6), (-120, 1), (0, 1), (120, 1), (125, 6), (125, 206), (76, 297), (66, 300), (0, 300), (-66, 300), (-76, 297), (-125, 206)]]
    for sd in "FK":
        g.groove(ins(9), sd, 1.6, .55, reach=9, closed=True, only="plate"); L = np.array(ins(12.5) + ins(12.5)[:1])
        for p0, p1 in zip(L[:-1], L[1:]):                                # stitches along the seam
            d = p1 - p0; n = max(1, int(np.linalg.norm(d) / 5.6)); [g.groove([p0 + d * (k + .14) / n, p0 + d * (k + .72) / n], sd, .95, -.28, reach=9, only="plate") for k in range(n)]
    g.label("strike_face", (0, 14, 196), "F", 150, 62, reach=16, wear=.35, only="plate"); g.label("price:$299:99:SKU 1127-P", (-62, 10, 50), "F", 54, 25, rot=4, reach=18, wear=.3, only="plate"); g.text("WEAR FACE", (0, -10, 190), "K", 13, depth=0, font="print", fill="grey", reach=30, only="plate"); g.text("THIS SIDE TOWARD YOU", (0, -10, 166), "K", 7, depth=0, font="print", fill="grey", reach=30, only="plate")
    g.wear((-125, 0, 20), 60, 1.0, "rub"); g.wear((90, 0, 270), 60, 1.0, "rub"); g.wear((0, 0, 10), 100, .7, "dirt"); g.socket("grip", (0, 0, 150)); g.extra.update(mid=(0, 0, 150), hold=dict(pos=(.02, .50, -.26), yaw=195, pitch=0, roll=0)); prop_views(g, (-126, -20, 0), (126, 16, 301), 1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_cash"):
    g = Gun("eq_cash", tex=1024, lods=SMALL); r = np.random.default_rng(3)
    for k, (z0, z1) in enumerate(((0, 6.6), (6.8, 13.4), (13.6, 19.2))): b = box2((-78, -32.5, z0), (78, 32.5, z1)); rot(b, (.5, -.8, .35)[k], "Z"); g.add("body", move(b, ((.6, -.8, .4)[k], (.3, .5, -.6)[k], 0)), "notes", bevel=.35, tag="notes", uv=1.0)
    N = 18; top = []                                                     # the top note has lifted corners
    for i in range(N + 1):
        x = -78 + 156 * i / N; e = max(0, (abs(x) - 24) / 54); zz = 19.5 + 4.6 * e ** 2.2 * (1.0 if x > 0 else .55); top.append([(x, -32.5, zz + (1.2 * e ** 3 if x > 0 else 0)), (x, 32.5, zz), (x, 32.5, zz + .32), (x, -32.5, zz + .32 + (1.2 * e ** 3 if x > 0 else 0))])
    g.add("body", loft(top), "notes", tag="topnote", wrap=None, uv=1.0, hard=50); st = prism([(-33.6, -.5), (33.6, -.5), (33.6, 20.4), (-33.6, 20.4)], -17, 17); cut(st, prism([(-32.9, .1), (32.9, .1), (32.9, 19.9), (-32.9, 19.9)], -40, 40)); g.add("body", st, "strap", bevel=.3, tag="strap", uv=1.0)
    g.label("art_cash_bill", (0, 0, 19.8), "T", 156, 65, reach=7, wear=.08, only="topnote"); g.label("art_cash_bill", (0, 0, 0), "B", 156, 65, reach=1.5, wear=.08, only="notes"); g.text("$2,000", (0, 0, 20.4), "T", 5.6, depth=0, font="print", fill="white", reach=1.5, only="strap"); g.text("VALUE CENTER", (0, 33.6, 13), "F", 2.9, depth=0, font="print", fill="white", reach=1.5, only="strap"); g.text("COUNTED BY: DANA", (0, 33.6, 7.4), "F", 2.1, depth=0, font="print", fill="white", reach=1.5, only="strap"); g.text("$2,000", (0, -33.6, 10), "K", 5.8, depth=0, font="print", fill="white", reach=1.5, only="strap")
    g.socket("grip", (0, 0, 11)); g.extra.update(mid=(0, 0, 11), hold=dict(pos=(.04, .30, -.12), yaw=25, pitch=30, roll=0)); prop_views(g, (-79, -34, 0), (79, 34, 26), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_ammo"):
    g = Gun("eq_ammo", tex=1024, lods=LOD); wall = s_box((-137, -45, 0), (137, 45, 146), 5); pan = lambda y: s_box((-112, min(y, y * 1.5), 16), (112, max(y, y * 1.5), 128), 7); ends = [s_box((min(s * 135.2, s * 150), -30, 18), (max(s * 135.2, s * 150), 30, 126), 6) for s in (-1, 1)]
    dents = lambda p: .9 * np.exp(-((p[:, 0] - 74) ** 2 + (p[:, 2] - 118) ** 2 * 1.8 + (p[:, 1] - 45) ** 2) / 420) + .8 * np.exp(-((p[:, 0] + 96) ** 2 + (p[:, 2] - 30) ** 2 + (p[:, 1] - 45) ** 2) / 300) + 1.1 * np.exp(-((p[:, 0] - 30) ** 2 + (p[:, 2] - 60) ** 2 + (p[:, 1] + 45) ** 2) / 700); w0 = s_sub(wall, pan(43.4), pan(-43.4), *ends, k=2.4)
    mold(g, "body", lambda p: w0(p) + dents(p) * 1.6, (-139, -47, 0), (139, 47, 147), "paint_olive", vox=2.3, tris=2100, tag="box", uv=1.0)
    ld = s_sub(s_add(s_box((-140, -48, 143), (140, 48, 163), 5), s_box((-104, -30, 158), (104, 30, 166.5), 4), k=3), s_box((-136, -44, 130), (136, 44, 156), 2), k=1); mold(g, "body", ld, (-141, -49, 142), (141, 49, 168), "paint_olive", vox=2.2, tris=1300, tag="lid", uv=1.0)
    hp = [(-46, 0, 166), (-46, 0, 172), (-40, 0, 178.5), (-20, 0, 180), (20, 0, 180), (40, 0, 178.5), (46, 0, 172), (46, 0, 166)]; g.add("body", drag(spline(hp, 6), [(-1.2, -11), (1.2, -11), (1.2, 11), (-1.2, 11)], up=(0, 0, 1)), "paint_olive", tag="handle", hard=40); [g.add("body", tube((s * 46, -14, 168), 3.8, 1.8, 28, "Y", 12, .4), "steel", tag="handle", share="hl") for s in (-1, 1)]
    lt = prism(fillet([(139, 96, 2), (145.5, 98, 2), (147, 128, 3), (149.5, 152, 4), (146, 165, 4), (138, 165.6, 1), (138, 162.4, 1), (143.4, 161.4, 3), (145.6, 152, 3), (143.6, 128, 3), (139, 104, 2)]), -17, 17, "Y"); g.add("body", lt, "paint_olive", bevel=.7, tag="latch"); g.add("body", cyl((141.5, -21, 118), 3.2, 42, "Y", 12, .5), "steel", tag="latch"); g.add("body", box((139, 0, 110), (4, 52, 22)), "steel_dark", bevel=.8, tag="latch"); g.add("body", cyl((-141, -30, 156), 3.6, 60, "Y", 12, .5), "steel", tag="hinge")
    for s in (-1, 1): g.add("body", box((-138.6, s * 20, 146), (3, 14, 26)), "steel_dark", bevel=.6, tag="hinge", share="hg")
    g.label("ammo_case", (-51, 43.4, 74), "F", 100, 50, reach=4, wear=.35, only="box"); g.text("VALUE PACK", (58, 43.4, 91), "F", 10.6, depth=0, font="print", fill="yellow", reach=4, only="box"); g.text("800 ROUNDS", (58, 43.4, 73), "F", 8.8, depth=0, font="print", fill="yellow", reach=4, only="box"); g.text("LIMIT ONE", (58, 43.4, 56), "F", 8.8, depth=0, font="print", fill="yellow", reach=4, only="box"); g.text("VALUE PACK", (0, -43.4, 84), "K", 20, depth=0, font="print", fill="yellow", reach=4, only="box"); g.text("800 ROUNDS  LOT 1127", (0, -43.4, 58), "K", 9, depth=0, font="print", fill="yellow", reach=4, only="box")
    g.wear((0, 0, 178), 60, 1.0, "rub"); g.wear((0, 0, 0), 150, .8, "dirt"); g.wear((148, 0, 130), 50, 1.0, "rub"); g.socket("grip", (0, 0, 180)); g.extra.update(mid=(0, 0, 88), hold=dict(pos=(.10, .62, -.30), yaw=200, pitch=0, roll=0)); prop_views(g, (-144, -49, 0), (150, 49, 182), 1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_toolbox"):
    g = Gun("eq_toolbox", tex=1024, lods=LOD); dn = lambda p: 2.4 * np.exp(-((p[:, 0] - 120) ** 2 * .7 + (p[:, 2] - 60) ** 2 + (p[:, 1] - 100) ** 2) / 900) + 2.0 * np.exp(-((p[:, 0] + 160) ** 2 + (p[:, 2] - 100) ** 2 * 1.5 + (p[:, 1] - 100) ** 2) / 1000) + 2.2 * np.exp(-((p[:, 0] + 60) ** 2 * .5 + (p[:, 2] - 190) ** 2 + (p[:, 1] - 40) ** 2) / 900) + 1.8 * np.exp(-((p[:, 0] - 40) ** 2 + (p[:, 2] - 70) ** 2 + (p[:, 1] + 100) ** 2) / 1600)
    tray = s_sub(s_box((-207, -97, 4), (207, 97, 124), 5), *[s_box((-190, s * 95.4 if s > 0 else -130, 20), (190, 130 if s > 0 else -95.4, 34), 3) for s in (-1, 1)], k=2); mold(g, "body", lambda p: tray(p) + dn(p), (-209, -99, 3), (209, 99, 126), "paint_tool", vox=3.0, tris=1900, tag="tray", uv=1.0)
    lid = s_ext([(-101, 121, 3), (101, 121, 3), (101, 140, 10), (62, 184, 14), (30, 190, 8), (-30, 190, 8), (-62, 184, 14), (-101, 140, 10)], -210, 210, r=4); mold(g, "body", lambda p: lid(p) + dn(p), (-211, -102, 120), (211, 102, 192), "paint_tool", vox=3.0, tris=2100, tag="lid", uv=1.0)
    g.add("body", box((0, 0, 122.5), (423, 205, 3)), "steel_dark", bevel=.5, tag="seam", uv=.6)
    g.add("body", grip_bar([(-74, 0, 189), (-73.6, 0, 200), (-68, 0, 209), (-56, 0, 213), (0, 0, 215), (56, 0, 213), (68, 0, 209), (73.6, 0, 200), (74, 0, 189)], lambda t: 6.0 + 2.6 * np.clip(np.minimum(t - .14, .86 - t) / .10, 0, 1) - .5 * (np.abs(t - .5) < .30) * (.5 + .5 * np.cos((t - .5) * 2 * math.pi / .15))), "rubber", tag="handle", wrap=None, uv=.8, hard=50); [g.add("body", box((s * 74, 0, 191), (24, 36, 5)), "steel", bevel=.8, tag="mount", share="mt") for s in (-1, 1)]
    for s in (-1, 1): x = s * 130; g.add("body", prism(fillet([(97, 96, 2), (103, 97, 2), (107, 118, 3), (107, 138, 3), (101, 146, 2), (99, 143, 1), (103, 136, 2), (103, 119, 2), (97, 104, 2)]), x - 17, x + 17), "steel_bright", bevel=.7, tag="latch", share="lt"); g.add("body", box((x, 98.4, 92), (46, 4, 22)), "steel", bevel=.8, tag="latch", share="lp")
    for sx in (-1, 1):
        for sy in (-1, 1): g.add("body", box((sx * 180, sy * 74, 2.5), (34, 26, 5)), "rubber", bevel=1, tag="foot", share="ft")
    g.label("art_patch_liq", (0, 97, 70), "F", 108, 73, reach=8, wear=.12, only="tray"); g.text("NO REFUNDS", (0, 90, 158), ((0, .75, .66), (-1, 0, 0)), 20, depth=0, font="print", fill="white", reach=24, only="lid", alpha=.85); g.text("BREAKERS", (0, -97, 74), "K", 24, depth=0, font="print", fill="white", reach=8, only="tray", alpha=.85)
    g.wear((0, 0, 212), 80, 1.0, "rub"); g.wear((0, 0, 0), 220, .9, "dirt"); g.wear((150, 60, 180), 90, .8, "rub"); g.wear((-150, 100, 100), 80, .8, "rub"); g.socket("grip", (0, 0, 214)); g.extra.update(mid=(0, 0, 105), hold=dict(pos=(.10, .85, -.34), yaw=200, pitch=0, roll=0)); prop_views(g, (-212, -104, 0), (212, 108, 222), 1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_phone"):
    g = Gun("eq_phone", tex=1024, lods=SMALL); shell = s_box((-36.5, -78, .8), (36.5, 78, 11.6), 4.2); corners = [s_cap((s * 33, t * 70, 6.2), (s * 33, t * 76, 6.2), 5.9) for s in (-1, 1) for t in (-1, 1)]; edge = s_sub(s_add(shell, *corners, *[s_box((s * 36.4 - 1.4, -52, 3), (s * 36.4 + 1.4, 40, 9.4), 1.2) for s in (-1, 1)], k=5), s_box((-33.2, -73.6, 10.4), (33.2, 73.6, 20), .6), s_box((-13, -81, 5), (13, -76, 8), 1), k=.6)
    grooves = [s_box((s * 40 - 3, -50 + 5.2 * k, 0), (s * 40 + 3, -48.4 + 5.2 * k, 14), .4) for s in (-1, 1) for k in range(14)]; mold(g, "body", s_sub(edge, *grooves, k=.5), (-41, -84, -1), (41, 84, 13.5), "rubber", vox=.95, tris=2600, tag="shell", uv=1.0)
    g.add("body", box2((-33.4, -73.8, 9.8), (33.4, 73.8, 10.75)), "screen", bevel=.15, tag="screen", uv=1.5); g.add("body", box((0, 69.6, 10.8), (15, 1.8, .3)), "steel_dark", tag="speaker"); g.add("body", cyl((-12.6, 69.6, 10.75), 1.5, .25, "Z", 14), "glass_dark", tag="cam")
    cb = prism(fillet([(-30, 40, 5), (-8, 40, 5), (-8, 70, 5), (-30, 70, 5)]), -.9, 1.2, "Z"); g.add("body", cb, "steel_dark", bevel=.4, tag="bump"); [g.add("body", cyl((-19, y, -1.3), 6.2, .8, "Z", 20, .2), "glass_dark", tag="cam", share="cl") for y in (47.5, 62)]
    for y, h_ in ((28, 16), (6, 9)): g.add("body", box((38.2, y, 6.2), (2.2, h_, 3.6)), "plastic_orange", bevel=.5, tag="button")
    g.marks.append(dict(kind="glow", image="phone_screen", at=(0, 0, 10.75), side="T", w=65.6, h=146.6, reach=1.2, only="screen", power=.62)); g.label("phone_back", (4, -20, .8), "B", 50, 30, reach=2.5, wear=.3, only="shell")
    g.wear((0, 0, 11), 60, .35, "smudge"); g.wear((-36, -76, 6), 24, .9, "rub"); g.wear((36, 76, 6), 24, .9, "rub"); g.socket("grip", (0, 0, 6)); g.socket("screen", (0, 0, 10.8), fwd=(0, 1, 0), up=(0, 0, 1)); g.extra.update(mid=(0, 0, 6), hold=dict(pos=(.03, .24, -.09), yaw=8, pitch=55, roll=0)); prop_views(g, (-40, -82, 0), (40, 82, 12), -1); tidy(g, cams=()); g.finish(cull=False)

if want("eq_flashlight"):
    g = Gun("eq_flashlight", tex=1024, lods=SMALL)
    g.add("body", lathe([(-88, 0), (-88, 7.0), (-86, 8.6), (-85, 10.6), (-83.6, 12.4), (-70, 12.4), (-68.6, 11.4), (-66.4, 11.4), (-65, 12.6), (20, 12.6), (21.6, 11.6), (23.4, 11.6), (24.4, 13.0)] + [p for k in range(4) for p in ((24.6 + 4.2 * k, 14.4), (27.2 + 4.2 * k, 14.4), (27.6 + 4.2 * k, 12.6), (28.4 + 4.2 * k, 12.6))] + [(41.6, 14.4), (45, 15.6), (54, 18.6), (57, 19.2), (74.5, 19.2), (75.4, 18.4), (75.4, 16.6), (72.0, 16.2)], seg=44), "knurl", tag="tube", uv=1.05)
    bz = tube((0, 73.6, 0), 19.6, 16.4, 7.4, "Y", 44, .5); cut(bz, *[rot(box((0, 82, 19), (12, 5.2, 14)), 120 * k + 30, "Y") for k in range(3)]); g.add("body", bz, "steel_dark", bevel=.3, tag="bezel"); g.add("body", lathe([(72.2, 0), (72.2, 16.3)], seg=40), "lens", tag="lens", uv=1.1); g.add("body", lathe([(73.4, 0), (73.4, 16.35), (74.4, 16.35), (74.4, 0)], seg=36), "glass_dark", material="glass", tag="glass")
    g.add("body", lathe([(-93.5, 0), (-92.8, 4.6), (-91, 6.6), (-87, 6.9)], seg=22), "rubber", tag="switch"); sw = place(prism(stadium(-5, 0, 5, 0, 4.6, 6), 0, 4.2, "Z"), (0, 8, 11.4), (0, 0, 1), (1, 0, 0)); g.add("body", sw, "rubber", bevel=1.0, seg=2, tag="button")
    cl = prism(fillet([(12.0, -64), (13.8, -64, 1), (17.4, -58, 3), (17.6, -14, 8), (14.6, -4, 4), (17.4, 5, 1), (16.4, 5.6, .5), (13.2, -4, 4), (16.2, -14, 8), (16.0, -57, 3), (12.0, -61)]), -4.4, 4.4, "Z"); g.add("body", cl, "steel_bright", bevel=.35, tag="clip")
    g.text("VALUE CENTER", (0, 69.4, 19.2), "T", 2.4, depth=0, font="print", fill="laser", reach=7, only="tube"); g.text("NIGHT CREW 07", (0, 63.2, 19.2), "T", 2.0, depth=0, font="print", fill="laser", reach=7, only="tube"); g.wear((0, -30, 0), 60, .7, "rub"); g.wear((0, 78, 0), 24, 1.0, "rub"); g.socket("grip", (0, -20, 0)); g.socket("lens", (0, 76, 0)); g.extra.update(mid=(0, -5, 0), hold=dict(pos=(-.07, .30, -.09), yaw=-6, pitch=2, roll=0)); prop_views(g, (-20, -94, -20), (20, 80, 20), 1); tidy(g, cams=()); g.finish(cull=False)
