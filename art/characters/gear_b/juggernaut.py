"""Juggernaut, the boss: a padded bomb suit, up-armored with what this store is made of - cut shelves with their price rails, slotted uprights, cart wire, the green handle of a cart. H = hard sheet, S = soft sheet."""
from kit import *
FAT = 1.30
OLIVE = (.060, .062, .034); TAPE = (.030, .030, .028)
suit = lambda **k: dict(dict(kind="canvas", col=OLIVE, bind=15, bind_col=TAPE, stitch=[19], thread=(.17, .17, .11), quilt=("rows", 64, 11), wrinkle=1.3, stains=[((.030, .027, .021), .34, 60), ((.055, .045, .030), .30, 22)]), **k)
SHELF, UP, RAW = "paint_shelf", "zinc", "raw_steel"


def board(H, part, x0, x1, y0, y1, m, seed, lip=17, cutside=(0, 0), step=(46, 60), tag="shelf", mat=SHELF, slots=True, **kw):
    """A piece of a store shelf: pressed pan with folded lips above and below, sawn off at the sides (cutside = how skew the cuts are), a row of slots near the back edge."""
    a, b = cutside; o = [(x0, y0, 3), (x1, y0, 3), (x1 + b, y1, 3), (x0 + a, y1, 3)]; f = [([(x0 + 9, y0 + 22, 6), (x1 - 9, y0 + 22, 6), (x1 + b - 9, y1 - 24, 6), (x0 + a + 9, y1 - 24, 6)], -7., 6)]; lk = dict(fields=f)
    if slots: lk["slots"] = [dict(box=(x0 + 24, y1 - 21, x1 - 24, y1 - 9), pitch=(27, 12), size=(15, 4.4))]
    return H.add(part, shell(o, m, lip, 0, 1, step, slant=.42, **kw), mat, tag=tag, look=lk, uv=1.05)


def upright(H, part, m, x, y0, y1, w=33, thick=21, mat=UP, tag="upright", tilt=0., share=None, step=52):
    """Slotted post of a shelf: steel channel with two rows of slots."""
    d = (y1 - y0) * math.tan(math.radians(tilt)); o = [(x - w / 2, y0, 4), (x + w / 2, y0, 4), (x + w / 2 + d, y1, 4), (x - w / 2 + d, y1, 4)]
    return H.add(part, shell(o, m, thick, 0, 1, (60, step), slant=.22, arc_step=90), mat, tag=tag, share=share, look=dict(slots=[dict(box=(x - 12, y0 + 10, x - 1, y1 - 10), pitch=(11, 31), size=(5.2, 20), r=1.5), dict(box=(x + 1, y0 + 10, x + 12, y1 - 10), pitch=(11, 31), size=(5.2, 20), r=1.5)] if not tilt else []))


def bolt_on(H, part, m, x, y, z, size=19, h=9, tag="bolt", mat="steel"):
    q = m.to(np.array([[x, y, z]]))[0]; n = unit(m.to(np.array([[x, y, z + 1.]]))[0] - q); return H.add(part, place(C.bolt((0, 0, 0), (0, 0, 1), size, h, "hex", 6), q, tuple(n)), mat, tag=tag, share="jbolt")


def suit_parts(S):
    T, Bk = big("torso", FAT), big("back", FAT); P = "jug_suit"
    S.add(P, pad([(-168, -34, 40), (168, -34, 40), (196, 110, 60), (188, 250, 60), (150, 330, 50), (132, 440, 30), (62, 452, 24), (-62, 452, 24), (-132, 440, 30), (-150, 330, 50), (-188, 250, 60), (-196, 110, 60)], on_tube(T, 3), 15, 5, 40, 0, 1, (66, 66)), "cloth", look=suit(), tag="front", uv=.8)
    S.add(P, pad([(-176, -30, 40), (176, -30, 40), (208, 110, 60), (196, 250, 60), (160, 330, 50), (138, 446, 30), (62, 462, 24), (-62, 462, 24), (-138, 446, 30), (-160, 330, 50), (-196, 250, 60), (-208, 110, 60)], on_tube(Bk, 3), 15, 5, 40, 0, 1, (66, 66)), "cloth", look=suit(), tag="back", uv=.7)
    # apron that hangs over the groin, seat flap
    S.add(P, pad([(-104, -8, 20), (104, -8, 20), (88, 196, 40), (0, 226, 60), (-88, 196, 40)], Map(lambda F, T=T: T.p(np.full(len(F), 28.), F[:, 0], 26 + F[:, 2]) * (1, 1, 0) + np.stack([F[:, 0] * 0, -F[:, 1] * .10, 1028 - F[:, 1]], 1), lambda Q: np.stack([Q[:, 0] * 1.02, 1028 - Q[:, 2], Q[:, 1] * 0], 1)), 13, 6, 40, 0, 1, (52, 50)), "cloth", look=suit(quilt=("rows", 58, 10)), tag="apron", uv=.85)
    # arms, right side
    U, F, Th, Sh = big("upper", FAT), big("fore", FAT), big("thigh", FAT), big("shin", FAT)
    r = np.radians(np.linspace(-180, 180, 17)[:-1]); tube_ = lambda Tb, ts, offs: np.array([Tb.at(np.full(16, float(t)), r, o) for t, o in zip(ts, offs)])
    S.add("jug_arm", grid_solid(tube_(U, (62, 78, 128, 178, 232, 262, 276), (4, 17, 22, 21, 20, 16, 4)), thick=12, name="slv", close=True), "cloth", look=suit(quilt=("rows", 52, 11), bind=11, stitch=[15]), tag="upper", uv=.7, hard=80)
    S.add("jug_fore", grid_solid(tube_(F, (20, 34, 84, 134, 180, 204, 216), (3, 15, 19, 17, 14, 11, 2)), thick=12, name="slv2", close=True), "cloth", look=suit(quilt=("rows", 52, 11), bind=11, stitch=[15]), tag="fore", uv=.7, hard=80)
    leg = lambda o, inner=.30: o * (1 - (1 - inner) * np.clip(np.sin(r), 0, 1) ** .7)      # thin between the legs, thick outside
    S.add("jug_thigh", grid_solid(np.array([Th.at(np.full(16, float(t)), r, leg(o, .12 if t < 160 else .45)) for t, o in zip((74, 90, 150, 212, 274, 336, 356), (5, 18, 23, 23, 22, 19, 5))]), thick=12, name="slv4", close=True), "cloth", look=suit(quilt=("rows", 54, 11), bind=11, stitch=[15]), tag="thigh", uv=.68, hard=80)
    St = big("seat", FAT); S.add("jug_seat", pad([(-150, 26, 40), (150, 26, 40), (196, 110, 40), (190, 176, 16), (-190, 176, 16), (-196, 110, 40)], on_tube(St, 6), 15, 6, 40, 0, 1, (60, 50)), "cloth", look=suit(quilt=("rows", 54, 11)), tag="seat", uv=.7)
    S.add("jug_shin", grid_solid(np.array([Sh.at(np.full(16, float(t)), r, o) for t, o in zip((78, 92, 150, 210, 272, 334, 352), (3, 15, 19, 20, 22, 26, 12))]), thick=12, name="slv3", close=True), "cloth", look=suit(quilt=("rows", 52, 11), bind=11, stitch=[15]), tag="shin", uv=.7, hard=80)
    # the high collar: two stiff padded walls that lean outwards, open a little in front
    def wall(q, k): a = math.radians(q); e = .5 * (1 - math.cos(a)); return np.array((math.sin(a) * (132 + 16 * k), -24 + math.cos(a) * (134 + 10 * k), 1446 + 20 * e + (150 - 8 * e) * k))
    A = np.linspace(5, 355, 27); G1 = np.array([[wall(q, k) for q in A] for k in (0, .33, .66, 1.)]); In = np.array([[wall(q, k) * (1, 1, 1) - np.array((math.sin(math.radians(q)), math.cos(math.radians(q)), 0)) * 24 for q in A] for k in (0, .33, .66, 1.)]); S.add("jug_collar", grid_solid(G1, In, 24, "collar", back=True), "cloth", look=suit(quilt=("rows", 46, 10), bind=14), tag="collar", uv=.75, hard=70)
    G2 = np.array([[wall(q, k) * (1, 1, 1) + np.array((math.sin(math.radians(q)), math.cos(math.radians(q)), 0)) * (9 - 5 * abs(q) / 17) for q in (-17, -11, 0, 11, 17)] for k in (.03, .34, .66, .97)]); S.add("jug_collar", grid_solid(G2, thick=10, name="throat"), "cloth", look=suit(quilt=("rows", 46, 9), bind=9, stitch=[12]), tag="throat", uv=.8, hard=70)      # covers the opening in front


def armor(H, S):
    T, Bk = big("torso", FAT), big("back", FAT); P = "jug_chest"; m = on_tube(T, 24)
    # three cut shelves over chest and belly, two posts welded across, the green handle of a cart on top
    board(H, P, -158, 150, 306, 428, on_tube(T, 25, -1.2), 1, cutside=(12, -8)); board(H, "jug_belly", -176, 182, 178, 316, on_tube(T, 29, .8), 2, cutside=(-6, 5)); board(H, "jug_belly", -164, 158, 46, 190, on_tube(T, 24, -.7), 3, cutside=(-5, 9))
    for i, x in enumerate((-92, 92)): upright(H, "jug_posts", on_tube(T, 44), x, 34, 446, step=54)
    for x in (-92, 92):
        for y in (70, 232, 372): bolt_on(H, "jug_posts", on_tube(T, 44), x, y, 21, 20, 9)
        for y0 in (196, 318):
            for sx in (-1, 1): q = np.array([[x + sx * 18, y0 - 30 + 12 * i, 19. - 1.5] for i in range(6)]); H.add("jug_posts", weld(on_tube(T, 26).to(q), 3.6, int(abs(x) + y0 + sx * 7), 5), RAW, tag="weld", uv=.8, hard=70); H.mark("heat", pts=[tuple(p) for p in on_tube(T, 26).to(q)], w=34, only=["shelf", "upright"])
    hz, hy = 1466, T.p(460., 0., 56)[1]; H.add("jug_handle", lathe([(-172, 0), (-172, 15), (-166, 18), (-60, 18), (-58, 19.5), (58, 19.5), (60, 18), (166, 18), (172, 15), (172, 0)], (0, hy, hz), "X", 14), "polymer_green", tag="handle", hard=50); H.mark("label", image="wordmark", at=(0, hy + 18, hz + 4), side=((0, .94, .34), (-1, 0, 0)), w=112, h=19, reach=20, wear=.35, only=["handle"])
    for sx in (-1, 1): a = np.array((sx * 150, hy, hz)); b = np.array((sx * 92, T.p(438., sx * 92., 60)[1], 1440)); H.add("jug_handle", sweep([tuple(a), tuple((a + b) / 2 + (sx * 8, 10, -4)), tuple(b)], 8.5, 6), "steel_bright", tag="hook", hard=60, share=None)
    # price rails: a strip along the lower lip of two boards, tags still in it
    for part, x0, x1, y, mm, key in ((P, -150, 146, 306, on_tube(T, 43, -1.2), "a"), ("jug_belly", -172, 176, 178, on_tube(T, 47, .8), "b")): H.add(part, shell([(x0, y - 4, 2), (x1, y - 4, 2), (x1, y + 24, 2), (x0, y + 24, 2)], mm, 5, 0, 1, (46, 60), slant=.3, arc_step=90), "polymer_grey", tag="rail" + key)
    lab = lambda x, y, off, img, w, h, rot, tg, wear=.35: (lambda q: H.mark("label", image=img, at=tuple(q), side=tuple(map(tuple, (T.nrm(np.float64(y), np.float64(x)), np.array((-1., 0, 0)) - T.nrm(np.float64(y), np.float64(x)) * (np.array((-1., 0, 0)) @ T.nrm(np.float64(y), np.float64(x)))))), w=w, h=h, rot=rot, reach=26, wear=wear, only=tg))(T.p(np.float64(y), np.float64(x), off))
    for x, im in ((-118, "price:$49:99:SKU 1147-V"), (-44, "price:$12:49:SKU 2208-V"), (34, "price:$79:95:SKU 0316-V"), (112, "price:$5:99:SKU 4410-V")): lab(x, 316, 48, im, 50, 25, 0, ["raila"], .30)
    for x, im in ((-136, "price:$19:99:SKU 3171-V"), (-20, "price:$149:00:SKU 0808-V"), (138, "price:$8:49:SKU 5120-V")): lab(x, 188, 52, im, 50, 25, 0, ["railb"], .30)
    lab(-10, 250, 42, "big_sale", 92, 92, -7, ["shelf"], .52); lab(22, 112, 40, "load", 92, 42, 3, ["shelf"], .45); lab(-26, 368, 40, "doorbuster", 96, 40, -3, ["shelf"], .50)
    H.mark("hits", at=[tuple(T.p(float(y), float(x), 34)) for x, y in ((-54, 398), (52, 282), (128, 222), (-140, 270), (-30, 148), (64, 88), (-122, 96), (38, 402))], side="F", size=[15, 17, 13, 16, 14, 17, 13, 12], reach=30, only=["shelf"]); H.mark("rust", at=tuple(T.p(170., 60., 30)), side="F", w=90, h=150, reach=40, only=["shelf"], amount=.8); H.mark("rust", at=tuple(T.p(260., -150., 30)), side="F", w=70, h=130, reach=50, only=["shelf"], amount=.9)
    # back: a cut pegboard, two posts whose ends stand up behind the shoulders, a car battery with its leads
    P = "jug_back"; mb = on_tube(Bk, 26); H.add(P, shell([(-150, 118, 4), (156, 112, 4), (150, 430, 4), (-144, 424, 4)], mb, 5, 0, 1, (50, 62), slant=.4), SHELF, tag="pegboard", uv=.8, look=dict(slots=[dict(box=(-138, 126, 138, 418), pitch=(25.4, 25.4), size=(6.4, 6.4), r=3.19)]))
    for x in (-104, 104):
        g = Map(lambda F, x=x: np.where(F[:, 1:2] < 380, mb_(Bk, 31).to(F), mb_(Bk, 31).to(np.stack([F[:, 0], np.full(len(F), 380.), F[:, 2]], 1)) + np.stack([F[:, 0] * 0, -(F[:, 1] - 380) * .10, F[:, 1] - 380], 1)), lambda Q: (lambda b, up: np.stack([b[:, 0], Q[:, 2] - 1000, b[:, 2]], 1))(mb_(Bk, 31).back(np.stack([Q[:, 0], Q[:, 1] + np.maximum(Q[:, 2] - 1380, 0) * .10, np.minimum(Q[:, 2], 1380)], 1)), 0)); H.add("jug_horns", shell([(x - 17, 60, 4), (x + 17, 60, 4), (x + 17, 566, 4), (x - 17, 566, 4)], g, 24, 0, 1, (60, 64), slant=.2, open_back=False, arc_step=90), UP, tag="horn", look=dict(slots=[dict(box=(x - 12, 70, x - 1, 556), pitch=(11, 31), size=(5.2, 20), r=1.5), dict(box=(x + 1, 70, x + 12, 556), pitch=(11, 31), size=(5.2, 20), r=1.5)]))
    y = Bk.p(236., 0., 26)[1]; c = np.array((0, y - 58, 1212)); H.add("jug_battery", box(tuple(c), (196, 116, 128)), "polymer", bevel=5, tag="battery"); H.add("jug_battery", box(tuple(c + (0, 0, 71)), (202, 122, 16)), "polymer_smooth", bevel=3, tag="lid"); H.mark("label", image="warning", at=tuple(c + (0, -58, 6)), side="K", w=120, h=52, reach=20, wear=.4, only=["battery"])
    for sx, col in ((-1, "paint_red"), (1, "steel_bright")): H.add("jug_battery", lathe([(0, 0), (0, 10), (15, 8.5), (15, 0)], tuple(c + (sx * 70, 0, 78)), "Z", 10), "steel_bright", tag="pole", share="pole")
    for z in (-34, 36): H.add("jug_battery", box(tuple(c + (0, -2, z)), (206, 126, 24)), "webbing", bevel=1.5, tag="strap", uv=.7)
    # a cut shelf hangs over the seat on two loops of chain
    St = big("seat", FAT); ms = on_tube(St, 40); board(H, "jug_tail", -132, 126, 44, 176, ms, 4, cutside=(9, -6), lip=15, step=(44, 60))
    for sx in (-1, 1): bolt_on(H, "jug_tail", ms, sx * 92, 158, 15, 20, 9); H.add("jug_tail", sweep([tuple(v) for v in ms.to(np.array([[sx * 92., y, z] for y, z in ((158, 22), (186, 20), (214, 14), (238, 4))]))], 5, 5), "zinc", tag="cable", hard=70)
    n_ = St.nrm(np.float64(110.), np.float64(0.)); H.mark("label", image="load", at=tuple(St.p(np.float64(112.), np.float64(-30.), 52)), side=(tuple(n_), (-1., 0, 0)), w=100, h=46, rot=-4, reach=30, wear=.5, only=["shelf"]); H.mark("scuff", at=tuple(St.p(np.float64(110.), np.float64(20.), 52)), side=(tuple(n_), (-1., 0, 0)), w=230, h=130, amount=.9, angle=70, reach=40, only=["shelf"]); H.mark("rust", at=tuple(St.p(np.float64(80.), np.float64(60.), 52)), side=(tuple(n_), (-1., 0, 0)), w=120, h=110, amount=.7, reach=40, only=["shelf"])
    # shoulders: sheets of a shelf end, bent over each other, the upper one with a folded lip
    J = MM(R.HEAD["upperarm_r"]); E = MM(R.HEAD["forearm_r"]); ax = unit(E - J); o = unit((.70, -.02, .714)); b1 = on_ball(J + (-14, -4, -20), o, -ax, (138, 146, 126)); b2 = on_ball(J + (-4, -4, -28), o, -ax, (134, 140, 124))
    H.add("jug_shoulder", shell([(-128, -86, 6), (124, -92, 6), (142, 14, 22), (112, 108, 12), (-116, 104, 12), (-146, 10, 22)], b1, 9, 0, 1, (36, 38), slant=.6), SHELF, tag="shelf", look=dict(fields=[([(-108, -66, 5), (104, -70, 5), (120, 10, 18), (94, 86, 10), (-96, 84, 10), (-124, 8, 18)], -6., 6)], slots=[dict(box=(-92, 90, 92, 101), pitch=(27, 11), size=(15, 4.4))])); U = big("upper", FAT)
    H.add("jug_shoulder", shell([(-112, -190, 6), (108, -186, 6), (128, -70, 14), (-130, -76, 14)], b2, 8, 0, 1, (38, 38), slant=.6), SHELF, tag="shelf2", look=dict(fields=[([(-94, -172, 5), (90, -168, 5), (106, -88, 10), (-108, -92, 10)], -5., 6)]))
    upright(H, "jug_shoulder", b1, 0, -80, 96, 32, 26, tag="upright2", step=36); [bolt_on(H, "jug_shoulder", b1, 0, y, 26, 20, 9) for y in (-58, 74)]
    # forearm: half a post, bent open, two straps; elbow cup
    F = big("fore", FAT); H.add("jug_fore", shell([(-50, 34, 5), (54, 30, 5), (46, 206, 5), (-42, 210, 5)], on_tube(F, 19), 11, 0, 1, (34, 60), slant=.5), SHELF, tag="guard", look=dict(fields=[([(-34, 50, 5), (36, 48, 5), (30, 190, 5), (-28, 192, 5)], -5., 6)], slots=[dict(box=(-22, 60, 22, 184), pitch=(22, 31), size=(5.2, 20), r=1.5)]))
    for t in (66, 176): S.add("jug_fore", hoop(F, t, 30, 3, 21., 13), "cloth", look=dict(kind="webbing", col=(.17, .055, .012)), tag="strap", uv=.6, share="jstrap")
    H.add("jug_elbow", shell([(-54, -60, 20), (54, -60, 20), (62, 6, 26), (42, 62, 20), (-42, 62, 20), (-62, 6, 26)], on_ball(E + (-6, 4, 0), unit((.62, -.66, .28)), -unit(E - J), (94, 98, 90)), 8, 0, 1, (40, 40)), RAW, tag="cup")
    # legs: a shelf over each thigh, a knee cup from a pressed bowl, a post in front of the shin
    Th, Sh = big("thigh", FAT), big("shin", FAT); H.add("jug_thigh", shell([(-110, 112, 5), (96, 126, 5), (88, 312, 5), (-104, 304, 5)], on_tube(Th, 20, -1.5), 13, 0, 1, (42, 66), slant=.5), SHELF, tag="shelf", look=dict(fields=[([(-92, 132, 6), (80, 146, 6), (72, 292, 6), (-87, 284, 6)], -6., 6)], slots=[dict(box=(-84, 298, 70, 308), pitch=(27, 10), size=(15, 4.4))]))
    upright(H, "jug_thigh", on_tube(Th, 31), -58, 104, 330, 32, 19, tag="upright2", step=60); [bolt_on(H, "jug_thigh", on_tube(Th, 31), -58, y, 19, 20, 9) for y in (120, 300)]
    Kn = MM(R.HEAD["calf_r"]); H.add("jug_knee", shell([(-58, -70, 30), (58, -70, 30), (72, 0, 40), (54, 72, 30), (-54, 72, 30), (-72, 0, 40)], on_ball(Kn + (0, -8, 4), (.05, 1, .06), (0, 0, 1), (112, 128, 130)), 9, 0, 1, (40, 40)), RAW, tag="cup", look=dict(fields=[([(-34, -40, 20), (34, -40, 20), (42, 0, 26), (32, 42, 20), (-32, 42, 20), (-42, 0, 26)], 5., 7)])); bolt_on(H, "jug_knee", on_ball(Kn + (0, -8, 4), (.05, 1, .06), (0, 0, 1), (112, 128, 130)), 0, 0, 14, 24, 11)
    H.add("jug_shin", shell([(-74, 72, 5), (74, 72, 5), (60, 336, 5), (-60, 336, 5)], on_tube(Sh, 21), 12, 0, 1, (37, 88), slant=.5), SHELF, tag="shelf", look=dict(fields=[([(-58, 90, 6), (58, 90, 6), (46, 318, 6), (-46, 318, 6)], -5., 6)])); upright(H, "jug_shin", on_tube(Sh, 31), 0, 82, 326, 33, 20, tag="upright2", step=61)
    for t in (108, 292): S.add("jug_shin", hoop(Sh, t, 32, 3, 21., 13), "cloth", look=dict(kind="webbing", col=(.17, .055, .012)), tag="strap", uv=.5, share="jstrap2")
    # these shelves were in use for years, then sawn up and dragged over the floor
    for Tb, y, s_, w_, h_, off in ((Th, 205., -8., 200, 220, 30), (Sh, 205., 0., 160, 280, 30), (F, 120., 0., 110, 190, 28), (T, 370., 60., 200, 120, 34), (T, 250., -70., 200, 130, 38), (T, 110., 70., 220, 150, 34), (Bk, 300., -60., 200, 200, 30)):
        n = Tb.nrm(np.float64(y), np.float64(s_)); up_ = unit(np.array(Tb.ax) - n * (np.array(Tb.ax) @ n)); rt = np.cross(up_, n) if Tb in (T, Bk) else np.cross(n, up_); sd = (tuple(n), tuple(rt)); at = tuple(Tb.p(np.float64(y), np.float64(s_), off)); H.mark("scuff", at=at, side=sd, w=w_, h=h_, amount=.8, angle=62 + 9 * (int(y) % 5), reach=60, only=["shelf", "guard", "pegboard", "upright", "upright2"]); H.mark("rust", at=at, side=sd, w=w_ * .9, h=h_, amount=.55, reach=60, only=["shelf", "guard", "pegboard"])
    H.mark("scuff", at=tuple(J + o * 120), side=(tuple(o), (0, 1., 0)), w=230, h=230, amount=.85, reach=90, only=["shelf", "shelf2", "upright2"]); H.mark("rust", at=tuple(J + o * 120), side=(tuple(o), (0, 1., 0)), w=230, h=230, amount=.6, reach=90, only=["shelf", "shelf2"])
    # a chain between the feet of the posts
    for i in range(15): u = i / 14; x = -92 + 184 * u; y = 44 - 46 * 4 * u * (1 - u); q = T.p(float(y), float(x), 62.); q2 = T.p(float(44 - 46 * 4 * (u + .02) * (.98 - u)), float(x + 3.7), 62.); d = unit(q2 - q); n = T.nrm(np.float64(max(y, 4.)), np.float64(x)); n = unit(n - d * (n @ d)); e = np.cross(d, n); lk = sweep([(-9, -4.6, 0), (-6, -7, 0), (6, -7, 0), (9, -4.6, 0), (9, 4.6, 0), (6, 7, 0), (-6, 7, 0), (-9, 4.6, 0)], 2.5, 3, closed=True); u1, u2 = (n, e) if i % 2 else (e, n); H.add("jug_chain", xform(lk, np.array([[d[r], u1[r], u2[r], q[r]] for r in range(3)] + [[0, 0, 0, 1.]])), "zinc", tag="chain", share="link", hard=80)
    wire(H, "jug_skirt", Map(lambda F: T.p(np.maximum(F[:, 1], 0.) * 0 + 8, F[:, 0], 44 + (60 - F[:, 1]) * .22) * (1, 1, 0) + np.stack([F[:, 0] * 0, F[:, 0] * 0, 1000 + F[:, 1]], 1), None), -176, 176, -96, 44, 11, 4)
    # price tags on strings, never taken off
    sk = lambda s_, z_: T.p(8., s_, 54 + (60 - (z_ - 1000)) * .22) * (1, 1, 0) + (0, 0, z_)
    for i, (q, img, w_, h_, tl) in enumerate(((sk(-128., 1040.), "price:$129:99:SKU 0713-V", 46, 66, 9), (sk(70., 1042.), "price:$24:97:SKU 6120-V", 42, 60, -13), (T.p(196., -122., 60.), "price:$39:00:SKU 1806-V", 42, 60, 12), (T.p(318., 128., 58.), "price:$88:88:SKU 0929-V", 40, 58, -8))):
        n_ = unit((q - T.a) * (1, 1, 0)); rt = np.cross((0, 0, 1.), n_) * -1; c_, s_ = math.cos(math.radians(tl)), math.sin(math.radians(tl)); up_ = np.array((0, 0, 1.)) * c_ + rt * s_; ce = q - up_ * (h_ / 2 + 16); H.add("jug_tag", place(slab(fillet([(-w_ / 2, -h_ / 2, 3), (w_ / 2, -h_ / 2, 3), (w_ / 2, h_ / 2 - 10, 1), (w_ / 2 - 10, h_ / 2, 1), (-w_ / 2 + 10, h_ / 2, 1), (-w_ / 2, h_ / 2 - 10, 1)], 90), 1.6), ce, tuple(n_), tuple(up_)), "polymer_grey", tag=f"card{i}")
        H.add("jug_tag", sweep([tuple(ce + up_ * (h_ / 2 - 8) + n_ * 2), tuple(q + rt * 3 + n_ * 3), tuple(q - n_ * 5 + up_ * 5), tuple(q - rt * 3 + n_ * 1), tuple(ce + up_ * (h_ / 2 - 8) + n_ * 1.7)], 1.1, 3), "webbing", tag=f"string{i}", uv=.5, hard=80); H.mark("label", image=img, at=tuple(ce + n_ * 1.6 - up_ * 3), side=(tuple(n_), tuple(-rt)), w=w_ - 4, h=(w_ - 4) * .56, rot=tl, reach=14, wear=.15, only=[f"card{i}"])
    Uu = big("upper", FAT); wire(H, "jug_armwire", on_tube(Uu, 30), -96, 96, 150, 262, 6, 3)


def wire(H, part, m, x0, x1, y0, y1, nx, ny, r=2.7):
    """A piece cut out of a shopping cart: rods along y, cross rods, a thicker frame around."""
    ln = lambda p, q, n: [tuple(v) for v in m.to(np.array([[p[0] + (q[0] - p[0]) * i / (n - 1), p[1] + (q[1] - p[1]) * i / (n - 1), 0.] for i in range(n)]))]; k = max(3, int(abs(x1 - x0) / 52) + 1)
    for i in range(1, nx): x = x0 + (x1 - x0) * i / nx; H.add(part, sweep(ln((x, y0), (x, y1), 3), r, 4), "steel_bright", tag="wire", share=part + "v", uv=.55, hard=80)
    for j in range(1, ny): y = y0 + (y1 - y0) * j / ny; H.add(part, sweep(ln((x0, y), (x1, y), k), r, 4), "steel_bright", tag="wire", share=part + "h", uv=.55, hard=80)
    f = ln((x0, y0), (x1, y0), k) + ln((x1, y0), (x1, y1), 3)[1:] + ln((x1, y1), (x0, y1), k)[1:] + ln((x0, y1), (x0, y0), 3)[1:-1]; H.add(part, sweep(f, r * 1.9, 5, closed=True), "steel_bright", tag="frame", uv=.6, hard=75)


mb_ = lambda B, off: on_tube(B, off)


def helmet(H, S):
    P = "jug_helmet"; c = np.array((0., -6., 1716.)); rim = lambda a: 1622 + 10 * math.cos(math.radians(a))
    # shell of a bomb suit helmet, thick olive paint
    def pt(th, k): a = math.radians(th); z = rim(th); e1 = -(c[2] - z) / 150; e = math.pi / 2 + (e1 - math.pi / 2) * k; q = (abs(math.sin(a)) ** 2.5 + abs(math.cos(a)) ** 2.5) ** (-1 / 2.5); cc, h = (math.cos(e), math.sin(e)) if e > 0 else (1., e); return c + np.array((math.sin(a) * q * 146 * cc, math.cos(a) * q * 160 * cc, h * 150))
    H.add(P, dome(pt, list(np.linspace(-180, 180, 29)[:-1]), [0, .13, .27, .41, .55, .68, .80, .91, 1.], 6, True, "shell"), "paint_olive", tag="shell", hard=60); H.add(P, sweep([tuple(pt(a, 1.)) for a in np.linspace(-180, 180, 31)[:-1]], 7, 5, closed=True), "rubber", tag="rim", uv=.7, hard=75)
    # welded face of shelf steel: brow, cheeks and chin plate around the slit, three flat facets like cut and bent sheet
    def face(F): x = F[:, 0]; a = np.abs(x); z = F[:, 1]; w = np.maximum(a - 62, 0); y = 178 - w * .60 + np.where(z > 1722, (z - 1722) * -.36, (z - 1722) * .06); return np.stack([np.sign(x) * (np.minimum(a, 62) + w * .82 + F[:, 2] * .55 * (a > 62)), y + F[:, 2] * np.where(a > 62, .84, 1.), z], 1)
    
    def unface(Q): a = np.abs(Q[:, 0]); f = np.stack([np.sign(Q[:, 0]) * (np.minimum(a, 62) + np.maximum(a - 62, 0) / .82), Q[:, 2], a * 0], 1); f[:, 2] = (Q - face(f))[:, 1]; return f
    m = Map(face, unface); L = dict(xs=[-62, 0, 62], ys=[], open_back=False)
    H.add(P, shell([(-152, 1740, 3), (152, 1740, 3), (140, 1800, 8), (92, 1822, 8), (-92, 1822, 8), (-140, 1800, 8)], m, 8, 0, 1, slant=.35, **L), RAW, tag="face")
    H.add(P, shell([(-146, 1604, 8), (146, 1604, 8), (152, 1711, 3), (-152, 1711, 3)], m, 8, 0, 1, slant=.35, **L), SHELF, tag="shelf", look=dict(slots=[dict(box=(-57, 1628, -2, 1686), pitch=(11, 29), size=(5, 20), r=1.5), dict(box=(2, 1628, 57, 1686), pitch=(11, 29), size=(5, 20), r=1.5)]))
    for sx in (-1, 1):
        H.add(P, shell([(sx * 112 - 24, 1700, 3), (sx * 112 + 24, 1700, 3), (sx * 112 + 24, 1750, 3), (sx * 112 - 24, 1750, 3)], Map(lambda F: face(F + (0, 0, 5)), m.back), 9, 0, 1, slant=.35, xs=[], ys=[], open_back=False), RAW, tag="plate")
        E1 = [face(np.array([[sx * 150., z, 2.]]))[0] for z in (1608, 1660, 1722, 1796)]; E2 = [pt(sx * 74, k) + (sx * 1, 0, 0) for k in (.99, .86, .70, .46)]; E2 = [np.array((q[0], q[1], e[2] * .6 + q[2] * .4)) for q, e in zip(E2, E1)]; H.add(P, grid_solid(np.array([[e, (e + q) / 2 + (sx * 5, 0, 0), q] for e, q in zip(E1, E2)]), thick=5, name="cheek"), RAW, tag="cheek", hard=40)
    for z, r in ((1742, 3.6), (1708, 3.4)): q = np.array([[x, z, 9.] for x in np.linspace(-138, 138, 17)]); H.add(P, weld(face(q), r, int(z), 5), RAW, tag="weld", uv=.8, hard=70); H.mark("heat", pts=[tuple(p) for p in face(q)], w=26, only=["face", "shelf", "plate"])
    H.add("jug_visor", bend(slab([(-88, 1708), (88, 1708), (88, 1743), (-88, 1743)], 2, -12), m, xs=[-62, 62], ys=[], open_back=False), "glass_dark", material="gb_jug_led", tag="slit", uv=.5)
    # brow of angle iron, bolts
    q = np.array([[x, 1754., 30.] for x in (-128, -95, -62, -30, 0, 30, 62, 95, 128)]); H.add(P, ribbon(face(q) + (0, 0, 2), np.array([(0, .30, 1.)] * 9), 44, 5), RAW, tag="brow", hard=40)
    for x, z in ((-120, 1784), (120, 1784), (-74, 1806), (74, 1806), (-128, 1626), (128, 1626), (-76, 1618), (76, 1618)): bolt_on(H, P, m, x, z, 8, 18, 9)
    H.mark("stencil", text="AS IS", at=(0, 160, 1784), side="F", size=30, fill="rust", reach=46, only=["face"], alpha=.95, wear=.45); H.mark("hits", at=[(-52, 160, 1772), (84, 150, 1660), (-104, 140, 1690), (44, 160, 1806)], side="F", size=[14, 16, 12, 13], reach=46, only=["face", "shelf"]); H.mark("rust", at=(60, 150, 1660), side="F", w=110, h=100, reach=50, only=["shelf"], amount=.8)
    H.mark("label", image="price:$199:99:SKU 0001-V", at=(-106, 146, 1648), side=((-.58, .81, 0), (-.81, -.58, 0)), w=52, h=30, reach=40, wear=.3, only=["shelf"])
    # neck guard at the back: three padded rings
    g = lambda a, k: (lambda p: np.array((p[0] * (.96 + .10 * k), p[1] * (.96 + .10 * k) - 6 * k, p[2] - 74 * k)))(pt(a, 1.)); a_ = np.linspace(98, 262, 13); G1 = np.array([[g(a if a <= 180 else a - 360, k) for a in a_] for k in (0, .33, .66, 1.)]); S.add("jug_neck", grid_solid(G1, thick=14, name="flap"), "cloth", look=suit(quilt=("rows", 26, 6), bind=9, stitch=[]), tag="flap", hard=70)


def build(H, S): suit_parts(S); armor(H, S); helmet(H, S)
