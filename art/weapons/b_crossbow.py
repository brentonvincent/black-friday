"""Rain Check - hunting crossbow. Theme: the umbrella aisle. The pistol grip is a varnished umbrella handle (its hook guards the trigger), the bolts wear
umbrella cloth as vanes, the sight is a bow hunter's ring with three glowing pins. One bolt at a time, three more in the quiver.
Moving parts: limb_l / limb_r turn about their root (z axis), string is drawn cocked; see the README part of docs/changes/weapons_b.md for the shot.
Also builds eq_bolt, the bolt that sticks in things."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
want = lambda n: ONLY is None or n in ONLY

Z, NOCK, LEN = 66.0, 88.0, 500.0                                         # string plane, where the string waits, bolt length with its head
TIP = (300.0, 272.0); ROOT_ = (44.0, 404.0)


def bolt_arrow(g, part, at, glow=True, uv=1.0, key="b", head=True, lengths=1):
    """Hunting bolt pointing along +Y, nock end at `at`: carbon shaft, three cloth vanes (one down), lit nock, three-blade steel head (left out where a hood covers it).
    lengths = pieces of the shaft: a small texture has no room for one strip of 43 cm."""
    x, y, z = at; A = lambda ob, mat, **k: g.add(part, ob, mat, share=f"{key}_{k.pop('sh')}", uv=k.pop("uv", 1.0) * uv, **k)
    q = [16 + 430 * i / lengths for i in range(lengths + 1)]
    for i in range(lengths): A(lathe(([(14, 0), (14, 3.7)] if i == 0 else [(q[i], 0)]) + [(q[i], 4.0), (q[i + 1], 4.0)] + ([(448, 3.4), (448, 0)] if i == lengths - 1 else [(q[i + 1], 0)]), (x, y, z), seg=14), "carbon", tag="shaft", sh="shaft" if lengths == 1 else f"shaft{i}")
    nk = lathe([(0, 0), (0, 3.2), (1, 3.7), (11, 3.9), (14.2, 3.9), (14.2, 0)], (x, y, z), seg=14); cut(nk, prism(stadium(y - 6, z, y + 3.2, z, 1.5), x - 9, x + 9)); A(nk, "paint_orange", tag="nock", sh="nock", **(dict(material="wpn_glow_orange") if glow else {}))
    for k in range(3):
        v = prism(fillet([(y + 26, z + 3.4), (y + 86, z + 3.4), (y + 72, z + 8.6, 4), (y + 38, z + 14.8, 5), (y + 25, z + 14.6, 1.5)]), x - .55, x + .55); rot(v, 180 + 120 * k, "Y", (x, y, z)); g.add(part, v, "vane_white" if k == 0 else "vane", tag="vane", share=f"{key}_vane{int(k == 0)}", uv=1.3 * uv, bevel=.2)
    if not head: return
    A(lathe([(446, 0), (446, 4.1), (450, 4.6), (456, 4.6), (459, 3.7), (464, 3.5), (490, 2.3), (500, .3), (500, 0)], (x, y, z), seg=14), "steel_bright", tag="head", sh="head")
    for k in range(3):
        b = prism([(y + 458, z + 2), (y + 497, z + 1.2), (y + 499.5, z + .6), (y + 465, z + 14.0), (y + 460, z + 14.6)], x - .45, x + .45); cut(b, prism(fillet([(y + 465, z + 4.6, 1), (y + 481, z + 4.2, 1), (y + 467, z + 10.0, 1)]), x - 5, x + 5)); rot(b, 60 + 120 * k, "Y", (x, y, z)); g.add(part, b, "steel_bright", tag="blade", share=f"{key}_blade", uv=1.4 * uv)


if want("wpn_crossbow"):
    g = Gun("wpn_crossbow")
    g.part("string", (0, TIP[1], Z)); g.part("bolt_ammo", (0, NOCK, Z)); g.part("trigger", (0, 44, 33)); g.part("limb_l", (-ROOT_[0], ROOT_[1], Z)); g.part("limb_r", (ROOT_[0], ROOT_[1], Z)); g.part("irons_down", (0, 0, 0), socket=False)
    IR = "wpn_crossbow_irons"; g.extra["same_uv"] = [IR]; TOP = 104.0; SIGHT = TOP + 9 + 22.0

    # -------------------------------------------------------------- flight rail: one extrusion with a groove for the bolt
    fr = prism(sym([(0, 26), (13.5, 26, 2), (13.5, 45, 1), (10.5, 48.5), (10.5, 52), (14.6, 54.5), (14.6, 63.4, .8), (4.6, 63.4, .6), (3.2, 60.4), (0, 59.4)]), 62, 424, "Y"); cut(fr, *[prism(fillet([(150 + 46 * k, 30, 3), (180 + 46 * k, 30, 3), (188 + 46 * k, 43, 3), (158 + 46 * k, 43, 3)]), -30, 30) for k in range(5)]); g.add("body", fr, "alu", bevel=.4, tag="rail", uv=1.25)

    # -------------------------------------------------------------- latch housing with the optic rail on top
    hs = prism(fillet([(-46, 40, 3), (-46, 78, 8), (-30, 93, 6), (-12, TOP, 2), (112, TOP, 2), (121, 96, 4), (121, 76, 2), (102, 72, 2), (102, 40, 2)]), -18.5, 18.5)
    cut(hs, box2((-9, -30, 55), (9, 140, 84)), prism(rrect(0, 68, 26, 13, 2.5), 60, 140, "Y"), box2((-30, 78, 60), (30, 140, 72.6)))
    for s in (-1, 1): a, b = ((16.8, 40) if s > 0 else (-40, -16.8)); cut(hs, prism(fillet([(-34, 60, 3), (52, 60, 3), (66, 78, 4), (66, 95, 3), (-14, 95, 5), (-34, 77, 4)]), a, b))
    g.add("body", hs, "alu", bevel=1.0, seg=2, tag="housing", uv=1.15)
    for i, r in enumerate(rail(-8, 108, (0, 0, TOP - .4))): g.add("body", r, "alu", bevel=.4 if i else .3, tag="rail2", uv=1.2 if i else .8, where=(lambda c: c.z > TOP + 6.2) if i else None)
    for s in (-1, 1):                                                  # claws that hold the string
        c = prism(fillet([(74, 58, 1), (92, 58, 1), (95, 63.5, 2), (91.5, 66.0, 1), (91.6, 70.4, 2.0), (86, 74.5, 3), (74, 74.5, 2)]), 3.4, 7.2); g.add("body", c if s > 0 else flip(c), "steel_bright", bevel=.4, tag="claw")
    rt = prism(fillet([(66, 72, 1), (118, 70.6, 1.5), (118, 73.4, 1.5), (66, 77, 1)]), -4.5, 4.5); g.add("body", rt, "steel", bevel=.4, tag="spring")
    for y, z in ((-30, 50), (88, 50)):
        for s in (-1, 1): g.add("body", bolt((s * 18.5, y, z), (s, 0, 0), 7.5, kind="button"), "steel", share="hb", tag="bolt")
    sl = prism(fillet([(6, 81, 2), (21, 81, 2), (23, 85, 1), (23, 91, 2), (4, 91, 2), (4, 85, 1)]), -21.8, -16.6); cut(sl, *[box((-22, 8 + 3.4 * k, 87), (1.6, 1.3, 12)) for k in range(4)]); g.add("body", sl, "steel", bevel=.6, tag="safety", uv=1.3)

    # -------------------------------------------------------------- riser with pockets for the limbs, foot stirrup
    ri = prism(fillet([(-60, 414, 8), (-52, 436, 8), (-22, 440, 6), (22, 440, 6), (52, 436, 8), (60, 414, 8), (57, 389, 6), (38, 388, 5), (22, 374, 10), (-22, 374, 10), (-38, 388, 5), (-57, 389, 6)]), 43, 89, "Z")
    cut(ri, prism(sym([(0, 58.2), (16, 58.2, 2), (16, 78, 6), (7, 96), (0, 96)]), 340, 460, "Y"))                          # channel for the bolt, open at the top
    for s in (-1, 1): cut(ri, box2((min(s * 27, s * 90), 380, 49.5), (max(s * 27, s * 90), 419, 82.5)), prism(fillet([(s * 24, 424, 2), (s * 46, 424, 3), (s * 43, 431, 2), (s * 24, 433, 2)]), 30, 120, "Z"))
    g.add("body", ri, "alu", bevel=1.1, seg=2, tag="riser", uv=1.1)
    for s in (-1, 1):
        for z, u in ((89, 1), (43, -1)): g.add("body", bolt((s * ROOT_[0], ROOT_[1], z), (0, 0, u), 13, 4.2), "steel", share="lb", tag="bolt")
        g.add("body", bolt((s * 36, 440 - 2.2, 66), (s * .1, 1, 0), 9, 4), "steel", share="lb2", tag="bolt")
    st = sweep(spline([(-30, 436, 47), (-44, 462, 46), (-53, 500, 44), (-54, 540, 42), (-44, 566, 41), (-20, 573, 40), (20, 573, 40), (44, 566, 41), (54, 540, 42), (53, 500, 44), (44, 462, 46), (30, 436, 47)], 9), 5.2, 12); g.add("body", st, "steel", tag="stirrup", uv=.8)
    tr = lathe([(-34, 5.0), (-33, 7.0), (-29, 7.6)] + [p for k in range(7) for p in ((-28 + 8 * k, 7.6), (-23 + 8 * k, 7.6), (-22.4 + 8 * k, 6.6), (-20.6 + 8 * k, 6.6))] + [(29, 7.6), (33, 7.0), (34, 5.0)], (0, 573.4, 40), "X", 16, closed=True); g.add("body", tr, "rubber", tag="tread")

    # -------------------------------------------------------------- limbs: two carbon blades a side, recurved tips; each side is a part
    def limb(part, s):
        c = spline([(ROOT_[0] - 12, ROOT_[1] + 2, 0), (92, 386, 0), (158, 361, 0), (218, 326, 0), (262, 290, 0), (287, 272.5, 0), (301, 270, 0), (312, 277, 0)], 9); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); t = d / d[-1]; T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); n = np.stack([-T[:, 1], T[:, 0], T[:, 2] * 0], 1)
        th = np.interp(t, [0, .12, .55, .9, 1], [5.4, 5.0, 3.6, 2.7, 2.4]); hw = np.interp(t, [0, .5, .86, 1], [7.0, 6.4, 5.4, 4.8])
        for z0 in (Z - 8.4, Z + 8.4):
            S = []
            for k in range(len(c)):
                q = c[k] + (0, 0, z0 + (Z - z0) * .25 * max(0, (t[k] - .8) / .2)); a, b = th[k], hw[k]; e = min(1.4, a * .5); S.append([tuple(q + n[k] * u + np.array((0, 0, v))) for u, v in ((-a + e, -b), (a - e, -b), (a, -b + e), (a, b - e), (a - e, b), (-a + e, b), (-a, b - e), (-a, -b + e))])
            ob = loft(S); g.add(part, ob if s > 0 else flip(ob), "limb", tag="limb", wrap=None, uv=1.25, hard=40)
        k = int(np.argmin(abs(c[:, 0] - 250))); b = place(prism(rrect(0, 0, 13, 32, 3), -2.5, 2.5, "Y"), tuple(c[k] + (0, 0, Z)), (0, 0, 1), tuple(T[k])); g.add(part, b if s > 0 else flip(b), "alu", bevel=.8, tag="clamp")
        tp = prism(fillet([(286, 263, 3), (304, 264, 4), (318, 276, 4), (315, 282, 3), (300, 277, 5), (286, 281, 3)]), Z - 8.5, Z + 8.5, "Z"); cut(tp, tube((302, 270, Z - 2.6), 30, 5.0, 5.2, "Z", 24)); g.add(part, tp if s > 0 else flip(tp), "polymer", bevel=1.0, seg=2, tag="tip")
        wd = prism(fillet([(ROOT_[0] - 13, 392, 2), (ROOT_[0] + 12, 384, 2), (ROOT_[0] + 13, 391.4, 1), (ROOT_[0] - 13, 397.4, 1)]), Z - 15.5, Z + 15.5, "Z"); g.add(part, wd if s > 0 else flip(wd), "rubber", bevel=.5, tag="wedge")
        g.socket("tip", (s * 302, TIP[1] - 1, Z), on=part)
    limb("limb_l", -1); limb("limb_r", 1)

    # -------------------------------------------------------------- string, drawn cocked: loops at the tips, served middle around the claws
    ends = [(-302, TIP[1] - 1, Z), (-7.6, NOCK, Z), (7.6, NOCK, Z), (302, TIP[1] - 1, Z)]; sc = 2.05
    g.add("string", sweep([ends[0], (-154.8, (TIP[1] - 1 + NOCK) / 2, Z), (-9.5, NOCK + .6, Z), (-6, NOCK, Z), (6, NOCK, Z), (9.5, NOCK + .6, Z), (154.8, (TIP[1] - 1 + NOCK) / 2, Z), ends[3]], sc, 8), "bowstring", tag="string", uv=1.0)
    k = np.array((294.4, TIP[1] - 1 - NOCK)) / math.hypot(294.4, TIP[1] - 1 - NOCK); sv = [(-7.6 - k[0] * 58, NOCK + k[1] * 58, Z), (-10, NOCK + .8, Z), (-6, NOCK, Z), (6, NOCK, Z), (10, NOCK + .8, Z), (7.6 + k[0] * 58, NOCK + k[1] * 58, Z)]; g.add("string", sweep(sv, sc + .75, 10), "serving", tag="serving", uv=1.2)
    for s in (-1, 1): e = np.array((s * (302 - k[0] * 34), TIP[1] - 1 - k[1] * 34, Z)); g.add("string", sweep([tuple(e), ends[0] if s < 0 else ends[3]], sc + .6, 10), "serving", tag="serving2", uv=.9); g.add("string", place(lathe([(-6, 0), (-6, 3.4), (-4, 5.4), (4, 5.4), (6, 3.4), (6, 0)], axis="Z", seg=12), (s * (7.6 + k[0] * 150), NOCK + k[1] * 150, Z), (s * k[0], k[1], 0)), "rubber", tag="damper", uv=.9)
    bolt_arrow(g, "bolt_ammo", (0, NOCK, Z))

    # -------------------------------------------------------------- fore-end with wings that keep the thumb below the string
    sec = s_ext([(-19, 58, 2), (-22.5, 40, 6), (-17, 20, 8), (17, 20, 8), (22.5, 40, 6), (19, 58, 2)], 148, 372, "Y", r=3.0); wing = s_box((-33, 150, 51), (33, 368, 56.6), 2.6)
    def ribs_(p): y, z = p[:, 1], p[:, 2]; kk = (y - 178) / 15.0; t = np.abs(kk - np.floor(kk) - .5) * 2; gr = np.clip((t - .40) / .3, 0, 1); gr = gr * gr * (3 - 2 * gr); return sec(p) + 2.2 * gr * np.clip((y - 178) / 4, 0, 1) * np.clip((343 - y) / 4, 0, 1) * np.clip((44 - z) / 4, 0, 1)
    fe = s_sub(s_add(ribs_, wing, k=5), s_box((-15.2, 130, 44), (15.2, 390, 80), .6), s_box((-14.2, 130, 24.6), (14.2, 390, 60), .6), k=1.0); mold(g, "body", fe, (-35, 146, 17), (35, 374, 60), "polymer", vox=1.3, tris=3600, tag="fore", uv=1.0)

    # -------------------------------------------------------------- umbrella handle as the grip, brass ferrule, trigger
    PTH = [(0, 11, 40), (0, 6, 22), (0, -4, -6), (0, -12, -34), (0, -13, -58), (0, -3, -79), (0, 17, -87), (0, 36, -79), (0, 43, -61), (0, 41.5, -48)]; RAD = [12.8, 13.2, 14.6, 14.4, 13.6, 13.0, 12.6, 12.2, 11.8, 11.4]
    ov = s_path(PTH, RAD, k=2.5, step=5); mold(g, "body", s_sub(ov, s_box((-30, -30, 35), (30, 60, 80), .5), k=1), (-17, -30, -104), (17, 58, 37), "varnish", vox=1.1, tris=2600, tag="grip", uv=1.15)
    fl = lathe([(0, 12.2), (0, 14.0), (1.2, 14.8), (9, 14.8), (10.2, 14.0), (10.2, 12.2)], axis="Z", seg=32, closed=True); g.add("body", place(fl, (0, 7.6, 26.6), (0, .24, .97)), "brass", tag="ferrule", uv=1.1)
    cp_ = lathe([(0, 0), (0, 11.4), (1.4, 12.4), (6, 12.4), (8.6, 10.6), (9.6, 0)], axis="Z", seg=28); g.add("body", place(cp_, (0, 41.3, -48.6), (0, -.08, 1)), "brass", tag="ferrule", uv=1.0)
    th = prism(fillet([(-46, 41), (102, 41), (102, 34, 3), (84, 28, 4), (24, 29, 6), (18, 34, 4), (-24, 34, 4), (-46, 37, 2)]), -13.4, 13.4); cut(th, box((0, 43, 34), (8.6, 22, 30))); g.add("body", th, "alu", bevel=.9, tag="lower")
    gd = prism(fillet([(76, 30), (84, 30), (83, 4, 12), (62, -14, 14), (46, -25, 8), (43, -39, 4), (38.5, -38, 4), (42, -22, 8), (58, -8, 14), (76, 6, 8)]), -5.6, 5.6); g.add("body", gd, "steel", bevel=1.0, seg=2, tag="guard")
    tg = prism(fillet([(38, 38), (47, 38), (48, 27, 5), (44.6, 17.5, 9), (47.5, 5.5, 2), (44, 3.4, 1.5), (38.4, 13, 7), (37.6, 27, 6)]), -3.9, 3.9); g.add("trigger", tg, "steel_bright", bevel=1.0, seg=2, tag="trigger")

    # -------------------------------------------------------------- open stock: two tubes, cheek pad, butt
    g.add("body", lathe([(0, 9.2), (0, 12.6), (1, 13.4), (12, 13.4), (13, 12.6), (13, 9.2)], (0, -58, 76), seg=28, closed=True), "steel", tag="collar")
    g.add("body", cyl((0, -268, 76), 9.4, 214, "Y", 24, .4), "alu", tag="tube", uv=.8); lt = cyl((0, 0, 0), 7.6, 236, "Y", 20, .4); rot(lt, 12.4, "X"); g.add("body", move(lt, (0, -272, 0)), "alu", tag="tube", uv=.8)
    jn = prism(fillet([(-62, 38, 3), (-40, 38, 3), (-40, 60, 3), (-52, 62, 3), (-66, 56, 4)]), -11, 11); g.add("body", jn, "alu", bevel=1.0, tag="joint")
    ck = s_sub(s_ext([(-232, 80, 6), (-236, 98, 10), (-110, 98, 12), (-96, 88, 8), (-98, 72, 6), (-228, 72, 6)], -20, 20, r=6.5, half=swell([70, 80, 90, 99], [14.5, 15.5, 14, 11], 10, 2)), s_cyl((0, -260, 76), (0, -80, 76), 9.5, .3), k=.8); mold(g, "body", ck, (-18, -240, 68), (18, -92, 101), "foam_grip", vox=1.3, tris=1500, tag="cheek", uv=1.0)
    bt = s_ext([(-262, 92, 5), (-286, 94, 5), (-290, -46, 6), (-270, -46, 8), (-256, -14, 20), (-252, 60, 24)], -19, 19, r=5.0, half=swell([-60, -20, 40, 95], [16, 15.5, 15.5, 17], 30, 2)); wn = s_box((-40, -276, 4), (40, -262, 58), 6); mold(g, "body", s_sub(bt, wn, k=2), (-20, -292, -48), (20, -248, 96), "polymer", vox=1.3, tris=2200, tag="butt", uv=.95)
    pad = prism(fillet([(-287.5, -46, 1), (-287.5, 93, 1), (-300, 91, 6), (-305.5, 66, 14), (-304, 22, 60), (-305.5, -18, 14), (-300, -46, 5)]), -17.4, 17.4); cut(pad, *[box((0, -306, -34 + 11.6 * k), (60, 9, 4)) for k in range(11)]); g.add("body", pad, "rubber", bevel=1.5, tag="pad", uv=.8)

    # -------------------------------------------------------------- quiver on the left with three spare bolts
    qx = -40.0; hood = s_sub(s_ext([(302, 22, 6), (372, 22, 8), (372, 64, 8), (302, 64, 6)], qx - 12, qx + 12, r=6), s_box((qx - 8, 290, 28), (qx + 8, 366, 58), 3), k=1); mold(g, "body", hood, (qx - 13, 300, 20), (qx + 13, 374, 66), "polymer", vox=1.3, tris=1200, tag="quiver")
    cb = prism(rrect(qx, 43, 18, 36, 3), 176, 188, "Y")
    for z in (32, 43, 54): cut(cb, cyl((qx, 170, z), 4.1, 30, "Y", 16), box((qx - 8, 182, z), (12, 30, 5.4)))
    g.add("body", cb, "rubber", bevel=.8, tag="quiver"); g.add("body", box2((qx + 7, 178, 38), (-20, 186, 48)), "alu", bevel=.8, tag="quiver"); g.add("body", box2((qx + 9, 328, 38), (-20, 340, 48)), "alu", bevel=.8, tag="quiver")
    for i, z in enumerate((32, 43, 54)): bolt_arrow(g, "body", (qx, -128 + (6 if i == 1 else 0), z), glow=False, uv=.72, key="q", head=False)

    # -------------------------------------------------------------- bow hunter's sight: ring on the riser, three glowing pins; peep at the back
    def ring(part, mat, fold):
        y = 402.0; obs = [(tube((0, y - 3, SIGHT - 7), 21.0, 18.6, 7, "Y", 40, .5), "steel_dark", 0, 1.2)]
        obs.append((prism(fillet([(23, 82, 1), (31, 82, 1), (31, SIGHT - 14, 3), (24, SIGHT + 2, 3), (19.0, SIGHT + 1, 1), (18.6, SIGHT - 16, 2), (23, SIGHT - 22, 5)]), y - 2.6, y + 2.6, "Y"), "alu", .6, 1.0))
        for i, (z, m) in enumerate(((SIGHT, "toy_lime"), (SIGHT - 6.4, "paint_orange"), (SIGHT - 12.2, "paint_orange"))): obs.append((cyl((0, y, z), .85, 20.5, "X", 8), "steel", 0, .8)); obs.append((lathe([(-1.6, 0), (-1.6, 1.15), (1.6, 1.15), (1.6, 0)], (0, y, z), seg=12), m, 0, 1.6, "pin_far" if i else "pin"))
        for o in obs:
            if fold: rot(o[0], 96, "Y", (27, y, 86))
            g.add(part, o[0], o[1], bevel=o[2], uv=o[3], tag=o[4] if len(o) > 4 else "iron", material=mat)
    def peep(part, mat, fold):
        y = 2.0; b = prism([(-12.6, 2.5), (-12.6, 8.5), (-9.6, 11.4), (9.6, 11.4), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - 8, y + 9, "Y"); move(b, (0, 0, TOP - .4)); g.add(part, b, "steel_dark", bevel=.5, tag="iron", material=mat)
        p = lathe([(-2.4, 6.0), (-2.4, 7.3), (-1.3, 8.4), (1.3, 8.4), (2.4, 7.3), (2.4, 6.0), (.9, 5.2), (-.9, 5.2)], (0, y, SIGHT), seg=32, closed=True); s1 = prism([(-6, TOP + 10), (6, TOP + 10), (3.6, SIGHT - 7.0), (-3.6, SIGHT - 7.0)], y - 1.8, y + 1.8, "Y")
        for o, w in ((p, 0), (s1, .5)):
            if fold: rot(o, 90, "X", (0, y, TOP + 12.0))
            g.add(part, o, "steel_dark", bevel=w, tag="iron", material=mat, uv=1.4)
        g.add(part, place(knurl_ring((0, 0, 0), 4.4, 5, 14, "Z", .5), (6.6, y, TOP + 13), (1, 0, 0)), "steel_dark", tag="iron", material=mat)
    g.extra["emissive"] = {"pin": (.12, 1.0, .30), "pin_far": (1.0, .30, .05)}; ring("body", IR, False); peep("body", IR, False); ring("irons_down", None, True); peep("irons_down", None, True)

    g.socket("muzzle", (0, NOCK + LEN + 2, Z)); g.socket("eject", (0, NOCK, Z)); g.socket("sight", (0, 52, TOP + 9)); g.socket("iron_eye", (0, -160, SIGHT)); g.socket("under", (0, 260, 22), up=(0, 0, -1)); g.socket("laser", (22.2, 330, 40), up=(1, 0, 0))
    g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 260, 30)); g.socket("mag", (0, NOCK, Z)); g.socket("stock", (0, -304, 24))
    g.text("RAIN CHECK", (-17, 14, 70), "L", 5.4, reach=5, fill="laser"); g.text("175 LB  MOD. RC-1", (-17, 14, 62.6), "L", 2.6, reach=5, fill="laser"); g.text("KEEP FINGERS BELOW RAIL", (-9.6, 250, 63.4), ((0, 0, 1), (0, -1, 0)), 4.4, reach=2, depth=0, font="print", fill="white"); g.text("SER. VC-1127-0901", (17, 14, 66), "R", 2.4, reach=5)
    u = np.array((158 - 92, 361 - 386, 0.0)); u /= np.linalg.norm(u)
    for s, tx in ((-1, "RAIN"), (1, "CHECK")): nn = (-abs(u[1]) * s, -u[0], 0); g.text(tx, (s * 128, 371.5, Z + 8.4), (nn, (u[0], u[1] * s, 0)), 8.4, spacing=1.0, depth=0, fill=(.72, .70, .64), font="print", reach=12, only="limb")
    g.label("rain_coupon", (17, 14, 82), "R", 44, 17, reach=5, only="housing")
    g.wear((0, 260, 30), 70, .7, "rub"); g.wear((0, 0, 0), 60, .7, "smudge"); g.wear((0, 200, 64), 110, .5, "rub"); g.wear((0, 572, 40), 60, .9, "rub")
    g.extra.update(hidden=["irons_down"], mid=(0, 90, 78), hold=dict(pos=(.078, .235, -.170), yaw=1.6, pitch=1.4, roll=-1.2))
    tidy(g, cams=((-105, -300, 210), (0, -190, 150))); g.finish(cull=False)

if want("eq_bolt"):
    g = Gun("eq_bolt", tex=512, lods=((1.0, 3.0), (.4, 9.0), (.15, 1e9))); g.parts["body"]["origin"] = (0, 450, 0); bolt_arrow(g, "body", (0, 0, 0), lengths=4); g.socket("tip", (0, 500, 0)); g.socket("tail", (0, 0, 0)); g.extra.update(hold=dict(pos=(0, .8, -.1), yaw=60, pitch=0, roll=0)); prop_views(g, (-14, 0, -14), (14, 505, 14), 1); tidy(g, cams=()); g.finish(cull=False)
