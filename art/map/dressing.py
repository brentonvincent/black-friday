"""Set dressing: hanging signs, banners, posters, spilled goods, stains, tipped carts, casings, caution tape, the queue camp outside.
The store tells two stories: the rush at five in the morning (flyers, scuffs, lost baskets from the front doors to the TVs) and the siege that followed (dragged shelves, bullet holes, casings, blood trails towards the pharmacy)."""
import json, math, os, random
import numpy as np
from kit import *
from store import *
from layout import CAMERAS, COLUMNS, SKYLIGHTS, in_play, outdoors, ground_y, cover_y
from outside import LOT_Y, WEST, EAST, SOUTH, GAP, CURB_Z
HERE = os.path.dirname(os.path.abspath(__file__)); DEC = {k: v for k, v in json.load(open(os.path.join(HERE, "decals.json"))).items() if k[0] != "_"}; SHEET = json.load(open(os.path.join(HERE, "decals.json")))["_size"]
GLOSS = {"blood_trail", "blood_pool", "drops"}; SOFT = {"stain_0", "stain_1", "stain_2", "watermark", "scorch", "tires", "scuffs", "footprints"}      # soft edges: blended instead of cut out. Dark marks only: their material takes no light from around, sprayed paint in it would be black

def m_at(m, x, z, fn, y=0.0):
    with m.at(x, y, z): fn()

class Dress:
    def __init__(s, A): s.A, s.s, s.r = A, A.s, random.Random(77); s.meshes(); s.n = {}
    def meshes(s):
        A = s.A
        for n, (x, y, w, h, W, H) in DEC.items():           # every stain exists twice: lying on the floor and standing on a wall (…w)
            u0, u1, v1, v0 = x / SHEET, (x + w) / SHEET, 1 - y / SHEET, 1 - (y + h) / SHEET; uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; mat = "arch_decal_gloss" if n in GLOSS else "arch_decal_soft" if n in SOFT else "arch_decal"
            A.mesh("arch_dec_" + n, lambda m: m.quad((-W / 2, 0, H / 2), (W / 2, 0, H / 2), (W / 2, 0, -H / 2), (-W / 2, 0, -H / 2), mat, uv, C=(1, 0, .2)), lm=0)
            if n in ("bullets", "watermark", "cracks", "scorch", "spray_arrow", "spray_hold", "stain_0", "stain_2", "blood_pool"): A.mesh("arch_decw_" + n, lambda m: m.quad((-W / 2, -H / 2, 0), (W / 2, -H / 2, 0), (W / 2, H / 2, 0), (-W / 2, H / 2, 0), mat, uv, C=(1, 0, .1)), lm=0)
        x, y, w, h, W, H = DEC["blood_trail"]; u0, u1, v1, v0 = x / SHEET, (x + w) / SHEET, 1 - y / SHEET, 1 - (y + h) / SHEET; A.mesh("arch_dec_blood_far", lambda m: m.quad((-W / 2, 0, H / 2), (W / 2, 0, H / 2), (W / 2, 0, -H / 2), (-W / 2, 0, -H / 2), "arch_decal_blood", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=(1, 0, 0)), lm=0)       # dull enough to stay red when it is seen flat from far away
        for n in ("floor_sale", "floor_queue", "flyer_a", "flyer_b", "flyer_c", "flyer_d", "receipt", "poster_70off", "poster_blackfriday"):
            def sheet(m, n=n):
                import atlas_uv as au
                u0, v0, u1, v1 = au.sign(n); W, H = au.sign_size(n); W, H = (W, H) if n[:5] != "floor" else (1.1, 1.1 * H / W); m.quad((-W / 2, 0, H / 2), (W / 2, 0, H / 2), (W / 2, 0, -H / 2), (-W / 2, 0, -H / 2), "sign_mask" if n[:6] in ("floor_", "flyer_", "receip") else "sign", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=(1, .35, .15))
            A.mesh("arch_sheet_" + n, sheet, lm=0)
        def flyers(m, seed):                                # nine loose flyers in one small mesh
            import atlas_uv as au
            r = np.random.default_rng(seed)
            for k in range(9):
                n = ("flyer_a", "flyer_b", "flyer_c", "flyer_d", "receipt")[int(r.integers(5))]; W, H = au.sign_size(n); u0, v0, u1, v1 = au.sign(n); q = r.uniform(.1, .75); th = r.uniform(0, math.tau)
                with m.at(q * math.cos(th), .001 * k, q * math.sin(th), r.uniform(0, 360)): lift = r.uniform(0, .035) * (k % 3 == 0); m.quad((-W / 2, 0, H / 2), (W / 2, lift, H / 2), (W / 2, lift * .4, -H / 2), (-W / 2, 0, -H / 2), "sign_mask", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=(1, .4, .25))
        for k in range(3): A.mesh("arch_flyers_" + "abc"[k], lambda m, k=k: flyers(m, k + 3), lm=0)
        def lotdec(m, n): import atlas_uv as au; u0, v0, u1, v1 = au.lot(n); W, H = au.lot_size(n); m.quad((-W / 2, 0, H / 2), (W / 2, 0, H / 2), (W / 2, 0, -H / 2), (-W / 2, 0, -H / 2), "lot_decal", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], C=(1, .2, .4))
        for n in ("oil_a", "oil_b", "oil_c", "oil_d", "coolant", "drops", "skid_a", "skid_b"): A.mesh("arch_lot_" + n, lambda m, n=n: lotdec(m, n), lm=0)
        def leafcard(m, n, w, h, up=False):                 # litter lies flat, grass stands (two crossed cards), ivy hangs on a wall facing +Z
            import atlas_uv as au
            u0, v0, u1, v1 = au.leaf(n); uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            if up is False: m.quad((-w / 2, 0, h / 2), (w / 2, 0, h / 2), (w / 2, 0, -h / 2), (-w / 2, 0, -h / 2), "leaves", uv, C=(1, .3, .4))
            elif up == "wall": m.quad((-w / 2, -h, .03), (w / 2, -h, .03), (w / 2, 0, .03), (-w / 2, 0, .03), "leaves", uv, C=(1, .2, .3))
            else: [m.faces(np.array([[(-w / 2 * c, 0, -w / 2 * s_), (w / 2 * c, 0, w / 2 * s_), (w / 2 * c, h, w / 2 * s_), (-w / 2 * c, h, -w / 2 * s_)]]), "leaves", np.array([uv]), (0, 1, 0), (1, .2, .3)) for c, s_ in ((1, 0), (.5, .866), (-.5, .866))]
        for n in ("litter_a", "litter_b"): A.mesh("arch_" + n, lambda m, n=n: leafcard(m, n, 1.2, .3), lm=0)
        A.mesh("arch_grass", lambda m: [m_at(m, x, z, lambda: leafcard(m, "grass", .34, .26, True)) for x, z in ((0, 0), (.22, .10), (-.20, -.07))], lm=0)
        def ivy(m):
            r = np.random.default_rng(12)
            for k in range(15): x = r.uniform(-.9, .9); y = -r.uniform(0, 1.3) * (1 - abs(x) / 1.3); w = r.uniform(.45, .7); m_at(m, x, .004 * k, lambda: leafcard(m, "ivy", w, w, "wall"), y)
        A.mesh("arch_ivy", ivy, lm=0)
        A.mesh("arch_bay_line", lambda m: m.quad((-.05, 0, 5.3), (.05, 0, 5.3), (.05, 0, -5.3), (-.05, 0, -5.3), "arch_paint_yellow", [(0, 0), (.1, 0), (.1, 10.6), (0, 10.6)]), lm=0)
        def deck(m):                                        # the top deck of a shelf section, open to both sides, on four small brackets
            m.box(-.606, .606, 2.080, 2.104, -.37, .37, "metal_white", bevel=.004, C=(.9, .25, .4))
            for x in (-.585, .585):
                for z in (-1, 1): q = np.array([(x, 1.965, z * .031), (x, 2.080, z * .031), (x, 2.080, z * .30)]); m.faces(np.array([q, q[::-1]]), "metal_white", None, None, (.7, .3, .4))
        A.mesh("arch_shelf_deck", deck, (10, 1e9), lm=0)
        A.mesh("arch_sign_cable", lambda m: m.box(-.003, .003, 0, 1, -.003, .003, "metal_galv", skip="yY"), lm=0)
        def board(m, n, w, h):                              # hanging two-sided board, top edge at y = 0
            m.box(-w / 2 - .02, w / 2 + .02, -h - .02, .02, -.015, .015, "metal_dark"); m.sign(n, 0, -h / 2, .016, w=w, h=h)
            with m.at(yaw=180): m.sign(n, 0, -h / 2, .016, w=w, h=h)
        for n in ("doorbuster", "pricedrop", "clearance", "new"): A.mesh("arch_hang_" + n, lambda m, n=n: board(m, "endcap_" + n, 3.2, .8), lm=0)
        def flag(m, n):                                     # small sign that sticks out over an aisle; origin at the shelf edge
            m.tube((0, 0, 0), (.42, 0, 0), .006, "metal_galv", 5)
            for a in (0, 180):
                with m.at(.24, -.02, 0, a): m.sign(n, 0, -.16, .003, h=.32, mat="sign_mask")
        for n in ("pricedrop", "doorbuster", "save"): A.mesh("arch_flag_" + n, lambda m, n=n: flag(m, "flag_" + n), lm=0)
        def casings(m, seed):                               # spent brass, 42 pieces
            r = np.random.default_rng(seed); th = r.uniform(0, math.tau, 42); d = .55 * np.sqrt(r.random(42)) * r.uniform(.4, 1.3, 42)
            for t, q in zip(th, d): x, z, a = q * math.cos(t), q * math.sin(t), r.uniform(0, math.tau); m.tube((x, .0055, z), (x + .021 * math.cos(a), .0055, z + .021 * math.sin(a)), .0052, "arch_brass", 5, caps="1")
        A.mesh("arch_casings_a", lambda m: casings(m, 1), (9, 1e9), lm=0); A.mesh("arch_casings_b", lambda m: casings(m, 2), (9, 1e9), lm=0)
        def tape(m, L, sag):                                # caution tape between two points, printed on both sides
            r = np.random.default_rng(int(L * 10)); xs = np.linspace(0, L, 13); tw = np.cumsum(r.normal(0, .35, 13)); P = [(x, -sag * 4 * (x / L) * (1 - x / L)) for x in xs]
            for k in range(12): a, b = P[k], P[k + 1]; f = lambda p, t, s_: (p[0], p[1] + s_ * .036 * math.cos(t), s_ * .036 * math.sin(t)); q = [f(a, tw[k], -1), f(b, tw[k + 1], -1), f(b, tw[k + 1], 1), f(a, tw[k], 1)]; m.quad(*q, "arch_tape", [(a[0] * 2, 0), (b[0] * 2, 0), (b[0] * 2, 1), (a[0] * 2, 1)]); m.quad(q[1], q[0], q[3], q[2], "arch_tape", [(-b[0] * 2, 0), (-a[0] * 2, 0), (-a[0] * 2, 1), (-b[0] * 2, 1)])
        for L in (3, 5): A.mesh(f"arch_tape_{L}", lambda m, L=L: tape(m, float(L), .05 * L), lm=0)
        def tile_fallen(m):
            r = np.random.default_rng(3)
            for _ in range(9):
                q = r.uniform(.12, .34)
                with m.at(r.uniform(-.7, .7), .002, r.uniform(-.7, .7), r.uniform(0, 360)): m.box(-q, q, 0, .016, -q * .7, q * .7, "arch_ceiling", skip="y")
        A.mesh("arch_tiles_fallen", tile_fallen, lm=0)
        def bags(m):                                        # two dropped paper bags, one on its side
            for x, z, a, roll in ((0, 0, 14, 0), (.42, .16, 60, 90)):
                with m.at(x, 0 if not roll else .1, z, a, roll=roll): m.box(-.16, .16, 0, .38, -.10, .10, "cardboard", skip="Y"); m.sign("paperbag", 0, .19, .101, h=.38, w=.32); a, b, c, C = .1585, .0985, .003, (.35, .3, 0); [m.quad(*q, "cardboard", C=C) for q in (((-a, c, b), (-a, .38, b), (a, .38, b), (a, c, b)), ((-a, c, -b), (a, c, -b), (a, .38, -b), (-a, .38, -b)), ((-a, c, -b), (-a, .38, -b), (-a, .38, b), (-a, c, b)), ((a, c, b), (a, .38, b), (a, .38, -b), (a, c, -b)), ((-a, c, b), (a, c, b), (a, c, -b), (-a, c, -b)))]          # inside, in shade
        A.mesh("arch_bags", bags, lm=0)
        def cable(m, L, seed): r = np.random.default_rng(seed); p = [(0, 0, 0)]; [p.append((p[-1][0] + r.normal(0, .05), p[-1][1] - L / 8, p[-1][2] + r.normal(0, .05))) for _ in range(8)]; m.pipe(p, .009, "rubber", 4)
        A.mesh("arch_cable_a", lambda m: cable(m, 2.6, 1), lm=0); A.mesh("arch_cable_b", lambda m: cable(m, 1.7, 5), lm=0)
        def cloth(m, w, h, mat, y, seed, amp=.035):         # one crumpled piece, w x h meters around the local origin
            q = np.random.default_rng(seed); K = q.uniform(5, 13, (5, 2)); K *= np.where(q.random((5, 2)) < .5, -1, 1); ph = q.uniform(0, math.tau, 5); wob = q.uniform(0, math.tau, 4)
            def at(X, Z): e = np.minimum(1, 5.5 * np.minimum(1 - np.abs(X) / (w / 2 + 1e-6), 1 - np.abs(Z) / (h / 2 + 1e-6)).clip(0)); f = sum(np.sin(X * a + Z * b + p) for (a, b), p in zip(K, ph)) / 5; return np.stack([X + .03 * np.sin(Z * 9 + wob[0]) + .02 * np.sin(Z * 21 + wob[1]), y * (.25 + .75 * e) + .004 + amp * (.35 + .65 * e) * (.5 + .5 * f / .6).clip(0, 1.6), Z + .03 * np.sin(X * 8 + wob[2]) + .02 * np.sin(X * 19 + wob[3])], -1)
            def sheet(nx, nz):
                X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-h / 2, h / 2, nz + 1)); V = at(X, Z); N = np.cross(at(X, Z + .012) - at(X, Z - .012), at(X + .012, Z) - at(X - .012, Z)); N /= np.linalg.norm(N, axis=2, keepdims=True); U = np.stack([X, -Z], 2) * per_m(mat); f = lambda A_: np.stack([A_[1:, :-1], A_[1:, 1:], A_[:-1, 1:], A_[:-1, :-1]], 2).reshape(-1, 4, A_.shape[2]); ao = np.stack([.72 + .28 * (V[..., 1] / (y + amp)).clip(0, 1), np.full(X.shape, .2), np.zeros(X.shape)], 2); m.faces(f(V), mat, f(U), f(N), f(ao))
            with m.lod(0): sheet(max(3, int(w / .055)), max(3, int(h / .055)))
            with m.lod(1): sheet(max(2, int(w / .16)), max(2, int(h / .16)))
        def balls(m):                                       # play balls that rolled out of the cage
            for x, z, rad, c in ((0, 0, .115, "red"), (.62, .34, .105, "yellow"), (-.85, .52, .115, "blue"), (.30, -.92, .10, "green"), (1.30, -.42, .115, "orange"), (-1.42, -.60, .105, "teal")):
                with m.at(x, rad, z):
                    with m.lod(0): m.sphere(rad, f"dp_pl_{c}", 14)
                    with m.lod(1): m.sphere(rad, f"dp_pl_{c}", 7)
        A.mesh("arch_balls", balls, (10, 1e9), lm=0)
        def spill(m, seed):                                 # flower pots that were swept off a table: soil, plants, shards
            import atlas_uv as au
            q = np.random.default_rng(seed)
            def heap(x, z, R, h, n, K):
                am, ph = q.uniform(.04, .13, 5), q.uniform(0, math.tau, 5); t = np.arange(n + 1) * math.tau / n; e = 1 + sum(a * np.sin((k + 2) * t + p) for k, (a, p) in enumerate(zip(am, ph))); w = np.linspace(0, 1, K + 1)[:, None]; g = 1 + .22 * np.sin(3 * t + ph[0])[None] * w * (1 - w) * 4
                rho = R * w * e; H = h * (1 - w ** 2) ** 1.4 * g + .001; V = np.stack([x + rho * np.cos(t), H, z + rho * np.sin(t)], 2); s_ = h * 2.8 * w * (1 - w ** 2).clip(1e-6) ** .4 / R; N = np.stack([s_ * np.cos(t), np.ones_like(H), s_ * np.sin(t)], 2); N /= np.linalg.norm(N, axis=2, keepdims=True); f = lambda a: np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], 2).reshape(-1, 4, a.shape[2])
                m.faces(f(V), "soil", f(np.stack([V[..., 0], -V[..., 2]], 2) * per_m("soil")), f(N))
            with m.lod(0): heap(0, 0, .42, .055, 26, 6); heap(.55, -.30, .20, .03, 16, 4)
            with m.lod(1): heap(0, 0, .42, .055, 12, 3)
            for _ in range(34): t, d_ = q.uniform(0, math.tau), .35 + .5 * q.random(); c = q.uniform(.006, .016); m_at(m, d_ * math.cos(t), d_ * math.sin(t), lambda: m.sphere(c, "soil", 5), c * .7)
            def pot(x, z, yaw, tip, plant):
                with m.at(x, .085 if tip else 0, z, yaw, pitch=84 if tip else 0):
                    m.lathe([(1e-4, 0), (.055, 0), (.076, .12), (.088, .12), (.088, .15), (.072, .15)], "arch_clay", 14); m.lathe([(.072, .142), (1e-4, .142)], "soil", 14)
                    for a in (0, 62, 121) if plant else ():
                        u0, v0, u1, v1 = au.leaf(plant); c, s_ = math.cos(a * D) * .15, math.sin(a * D) * .15; m.quad((-c, .13, -s_), (c, .13, s_), (c, .42, s_), (-c, .42, -s_), "leaves", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            for k, (x, z, a, tip, pl) in enumerate(((.10, .30, 30, 1, "flowers"), (-.45, .12, 200, 1, "flowers"), (.62, -.10, 280, 1, "monstera"), (-.28, -.52, 120, 1, None), (.36, -.58, 0, 0, "flowers"))): pot(x + q.uniform(-.06, .06), z + q.uniform(-.06, .06), a + q.uniform(-25, 25), tip, pl)
            for _ in range(9): t, d_, w_ = q.uniform(0, math.tau), .2 + .55 * q.random(), q.uniform(.02, .045); m_at(m, d_ * math.cos(t), d_ * math.sin(t), lambda: m.box(-w_, w_, .0, .009, -w_ * .7, w_ * .6, "arch_clay", skip="y"))
        A.mesh("arch_spill_garden_a", lambda m: spill(m, 4), (11, 1e9), lm=0); A.mesh("arch_spill_garden_b", lambda m: spill(m, 17), (11, 1e9), lm=0)
        s.camp_meshes(A, cloth)
    def camp_meshes(s, A, cloth):
        """What thousands of people left in front of the doors: belt posts, folding chairs, sleeping bags, blankets, coffee cups, a cooler and a lantern."""
        def post(m, n=12):
            m.lathe([(1e-4, 0), (.165, 0), (.165, .012), (.150, .026), (.035, .040), (.026, .052)], "metal_dark", n * 2); m.tube((0, .05, 0), (0, .90, 0), .026, "arch_steel_dark", n); m.lathe([(.026, .90), (.036, .905), (.036, .975), (.030, .985), (1e-4, .985)], "metal_dark", n)
        def belt(m, P, w=.048):                             # printed belt along points, seen from both sides
            P = [np.array(p, float) for p in P]; at = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
            for a, b, u, v in zip(P, P[1:], at, at[1:]):
                h = np.array([0, w / 2, 0]); m.quad(a - h, b - h, b + h, a + h, "arch_orange", [(u, 0), (v, 0), (v, w), (u, w)]); m.quad(b - h, a - h, a + h, b + h, "arch_orange", [(v, 0), (u, 0), (u, w), (v, w)])
        def line(m):
            for l, n in ((0, 12), (1, 6)):
                with m.lod(l):
                    for x in (-2, 0, 2): m_at(m, x, 0, lambda: post(m, n))
                    for x in (-2, 0): belt(m, [(x + 2 * t, .94 - .10 * 4 * t * (1 - t), 0) for t in np.linspace(.015, .985, 9 if l == 0 else 3)])
        A.mesh("arch_queue_line", line, (12, 1e9), lm=0)
        def down(m, seed):                                  # kicked over: the post on its side, the belt torn out and lying in curls
            q = np.random.default_rng(seed)
            for l, n in ((0, 12), (1, 6)):
                with m.lod(l), m.at(-.45, .1655, 0, 0, roll=-97.4): post(m, n)
            K = 40; t = np.arange(K + 1) / K; a = q.uniform(-.5, .5) + 1.5 * np.sin(4.4 * t + q.uniform(0, 6)) + 1.1 * np.sin(9.5 * t + q.uniform(0, 6)); a -= a[0]; C = np.array([.50, 0]) + np.concatenate([[[0, 0]], np.cumsum(.05 * np.stack([np.cos(a[:-1]), np.sin(a[:-1])], 1), 0)])
            d_ = np.stack([-np.sin(a), np.cos(a)], 1) * .025; y = .010 + .020 * np.sin(11 * t + seed).clip(0, 1); lean = .55 * y * np.sin(7 * t + 2 * seed)                      # the belt lies in soft curls, here and there it lifts off the ground
            f = lambda k, g: np.array([C[k, 0] + g * d_[k, 0], y[k] + g * lean[k], C[k, 1] + g * d_[k, 1]])
            for i in range(K): U = [(i * .05, 0), (i * .05 + .05, 0), (i * .05 + .05, .05), (i * .05, .05)]; b_ = [f(i, 1), f(i + 1, 1), f(i + 1, -1), f(i, -1)]; m.quad(*b_, "arch_orange", U); m.quad(*b_[::-1], "arch_orange", U[::-1])
        A.mesh("arch_queue_down_a", lambda m: down(m, 3), (12, 1e9), lm=0); A.mesh("arch_queue_down_b", lambda m: down(m, 8), (12, 1e9), lm=0)
        def web(m, a, b, c, d, sag, mat, n):                # cloth hung between four corners, both sides
            a, b, c, d = (np.array(q, float) for q in (a, b, c, d)); t = np.linspace(0, 1, n + 1); U, V = np.meshgrid(t, t); W = (a * ((1 - U) * (1 - V))[..., None] + b * (U * (1 - V))[..., None] + c * (U * V)[..., None] + d * ((1 - U) * V)[..., None]) + np.array(sag, float) * (16 * U * (1 - U) * V * (1 - V))[..., None]
            k = per_m(mat) * np.array([np.linalg.norm(b - a), np.linalg.norm(d - a)]); T = np.stack([U, V], 2) * k; f = lambda q: np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], 2).reshape(-1, 4, q.shape[2]); C = np.stack([.62 + .38 * np.maximum(np.abs(2 * U - 1), np.abs(2 * V - 1)), 0 * U + .3, 0 * U], 2)
            m.faces(f(W), mat, f(T), None, f(C)); m.faces(f(W)[:, ::-1], mat, f(T)[:, ::-1], None, f(C)[:, ::-1])
        def chair(m, mat):                                  # folding camp chair, the seat faces -Z
            F, B, Y = -.25, .25, .45
            for l, n, g in ((0, 7, 5), (1, 4, 2)):
                with m.lod(l):
                    T = lambda p, q, r=.0085: m.tube(p, q, r, "metal_dark", n)
                    for z in (F, B): T((-.35, .02, z), (.31, Y, z)); T((.35, .02, z), (-.31, Y, z))
                    for k in (-1, 1):
                        T((k * .35, .02, F), (k * .33, Y + .05, B)); T((k * .35, .02, B), (k * .34, .63, F)); T((k * .33, Y, B), (k * .37, .93, B + .11))
                        web(m, (k * .335, .64, F - .02), (k * .405, .64, F - .02), (k * .405, .62, B + .05), (k * .335, .62, B + .05), (0, -.01, 0), mat, 2)
                        for z in (F, B): m_at(m, k * .35, z, lambda: m.box(-.02, .02, 0, .03, -.02, .02, "plastic_black", skip="y"))
                    web(m, (-.31, Y, B), (.31, Y, B), (.31, Y + .01, F), (-.31, Y + .01, F), (0, -.075, 0), mat, g); web(m, (.335, Y + .02, B + .005), (-.335, Y + .02, B + .005), (-.37, .93, B + .11), (.37, .93, B + .11), (0, 0, .05), mat, g)
        A.mesh("arch_camp_chair_a", lambda m: chair(m, "dp_rip_navy"), (12, 1e9), lm=0); A.mesh("arch_camp_chair_b", lambda m: chair(m, "dp_rip_orange"), (12, 1e9), lm=0)
        def bag(m, mat, lining, seed):                      # mummy bag that somebody climbed out of in a hurry: the top half thrown open
            cloth(m, .74, 1.95, mat, .075, seed, .055)
            with m.at(.34, .012, .42, 24): cloth(m, .62, .95, lining, .05, seed + 1, .05)
            with m.at(-.04, .02, -1.02, 7): cloth(m, .50, .34, "dp_tee_white", .11, seed + 2, .03)
        A.mesh("arch_sleepbag_a", lambda m: bag(m, "dp_puff_blue", "dp_plaid_red", 21), (12, 1e9), lm=0); A.mesh("arch_sleepbag_b", lambda m: bag(m, "dp_puff_olive", "dp_knit_must", 31), (12, 1e9), lm=0)
        A.mesh("arch_blanket_a", lambda m: cloth(m, 1.50, 1.15, "dp_plaid_red", .035, 41, .075), (12, 1e9), lm=0); A.mesh("arch_blanket_b", lambda m: cloth(m, 1.35, 1.25, "dp_plaid_blue", .035, 45, .08), (12, 1e9), lm=0)
        def cups(m, seed):                                  # paper coffee cups, most of them trodden on or rolled away, and their lids
            q = np.random.default_rng(seed)
            for k in range(8):
                x, z, a, up = *q.uniform(-.75, .75, 2), q.uniform(0, 360), k % 4 == 0; c = ("arch_green", "plastic_white", "arch_orange")[k % 3]
                for l, n in ((0, 12), (1, 5)):
                    with m.lod(l), m.at(x, 0 if up else .040, z, a, pitch=0 if up else 86):
                        m.tube((0, 0, 0), (0, .105, 0), .029, "plastic_white", n, .041, caps="0"); m.tube((0, .034, 0), (0, .078, 0), .0332, c, n, .0382)
                        if k % 2: m.tube((0, .103, 0), (0, .114, 0), .043, "plastic_black", n, .040, caps="1")
                        else: m.tube((0, .104, 0), (0, .012, 0), .0402, "arch_steel_dark", n, .028)
                if not k % 2: m_at(m, *q.uniform(-.8, .8, 2), lambda: m.lathe([(.043, 0), (.043, .008), (.036, .011), (1e-4, .011)], "plastic_black", 12))
        A.mesh("arch_cups_a", lambda m: cups(m, 5), (10, 1e9), lm=0); A.mesh("arch_cups_b", lambda m: cups(m, 9), (10, 1e9), lm=0)
        def cooler(m):
            m.box(-.31, .31, .012, .34, -.18, .18, "dp_pl_red", bevel=.022); m.box(-.32, .32, .30, .34, -.19, .19, "plastic_white", bevel=.01); m.box(-.32, .32, .35, .405, -.19, .19, "plastic_white", bevel=.02)
            for k in (-1, 1): m.pipe([(k * .318, .25, -.10), (k * .352, .24, -.09), (k * .352, .24, .09), (k * .318, .25, .10)], .009, "plastic_white", 6)
            m.box(-.05, .05, .29, .37, -.200, -.180, "plastic_white", bevel=.006)
        A.mesh("arch_camp_cooler", cooler, (14, 1e9), lm=0)
        def lantern(m):
            m.lathe([(1e-4, 0), (.062, 0), (.066, .02), (.050, .045), (.044, .05)], "arch_green_dark", 14); m.tube((0, .05, 0), (0, .165, 0), .040, "arch_letter_white", 14); m.lathe([(.044, .165), (.060, .175), (.052, .20), (.018, .215), (1e-4, .215)], "arch_green_dark", 14)
            for k in range(4): a = k * math.pi / 2 + .4; m.tube((.047 * math.cos(a), .045, .047 * math.sin(a)), (.047 * math.cos(a), .17, .047 * math.sin(a)), .003, "arch_steel_dark", 4)
            m.pipe([(.058 * math.cos(t), .185 + .10 * math.sin(t), 0) for t in np.linspace(0, math.pi, 9)], .0028, "arch_steel_dark", 4)
        A.mesh("arch_lantern", lantern, (10, 1e9), lm=0)
    # ---- placing
    def deco(s, mesh, x, z, yaw=0, y=.004, scale=1.0, flags=0, group=None, **kw): return s.A.put(mesh, x, y, z, yaw=yaw, scale=scale, flags=flags | NO_SHADOW_BAKE, group=group, tag="dressing", **kw)
    def dec(s, n, x, z, yaw=None, k=1.0, y=None, **kw): s.lift = (getattr(s, "lift", 0) + 1) % 6; return s.deco("arch_dec_" + n, x, z, s.r.uniform(0, 360) if yaw is None else yaw, .0035 + .0008 * s.lift if y is None else y, (k, 1, k), **kw)
    def flyers(s, x, z, **kw): return s.deco("arch_flyers_" + s.r.choice("abc"), x, z, s.r.uniform(0, 360), ground_y(x, z) + .012, **kw)
    def lot(s, n, x, z, yaw=None, k=1.0): s.lift = (getattr(s, "lift", 0) + 1) % 6; return s.deco("arch_lot_" + n, x, z, s.r.uniform(0, 360) if yaw is None else yaw, ground_y(x, z) + (.0105 if outdoors(x, z) else .0045) + .0007 * s.lift, (k, 1, k), flags=EXTERIOR if outdoors(x, z) else 0)
    def decw(s, n, x, y, z, yaw, k=1.0, roll=0): return s.A.put("arch_decw_" + n, x, y, z, yaw=yaw, roll=roll, scale=(k, k, 1), flags=NO_SHADOW_BAKE, tag="dressing")
    def prop(s, m, x, z, yaw=None, y=0.0, solid=False, **kw):
        kw.setdefault("flags", 0); return s.s.put(m, x, z, s.r.uniform(0, 360) if yaw is None else yaw, y=y, solid=solid, tag="dressing", on=True, **kw)
    def hang(s, m, x, y, z, yaw, half, top=7.72, group=None, scale=1.0, roll=0):
        """Something on two thin wires from the joists; y is its top edge."""
        k = s.s.put(m, x, z, yaw, y=y, solid=False, hang=True, group=group, tag="dressing", flags=PROBE_LIT, roll=roll) if not m.startswith("arch_") else s.A.put(m, x, y, z, yaw=yaw, roll=roll, group=group, tag="dressing"); c, sn = math.cos(yaw * D), math.sin(yaw * D)
        y0 = y + (0 if m.startswith("arch_") else 2.2)                                                                # the department and aisle signs bring 2.2 m of cable with them
        for q in (-half, half): dy = math.sin(roll * D) * q; s.A.put("arch_sign_cable", x + c * q, y0 + dy, z - sn * q, scale=(1, top - y0 - dy, 1), group=group, tag="dressing")
        return k

def signs(d):
    H = d.hang
    for n, x, z, yaw in (("electronics", -33.4, -14.0, 0), ("electronics", -21.4, -25.2, 90), ("home", -7.6, -13.4, 0), ("home", 17.2, -25.6, 90), ("garden", 26.2, -11.4, 0), ("garden", 42.8, -11.4, 0), ("toys", -32.8, -9.0, 0), ("toys", -21.2, .6, 90), ("auto", -46.6, 8.6, 90), ("apparel", 21.4, -3.2, 90), ("apparel", 34.2, 10.6, 0), ("grocery", -24.2, 9.4, 0), ("grocery", -17.8, 20.4, 90), ("pharmacy", 21.4, 19.0, 90), ("pharmacy", 37.0, 11.2, 0), ("checkout", -6.0, 14.9, 0), ("checkout", 6.0, 14.9, 0)): H("sign_dept_" + n, x, 4.9, z, yaw, .76)
    for n, x, z, yaw in ((1, -20.3, 13.5, 90), (3, -20.3, 16.9, 90), (2, -20.3, 20.3, 90), (5, -20.3, 23.7, 90), (4, -20.3, 27.0, 90), (1, -32.6, 13.5, 90), (3, -32.6, 16.9, 90), (2, -32.6, 20.3, 90), (5, -32.6, 23.7, 90), (9, -31.0, -4.55, 90), (9, -40.4, -.85, 90), (2, -7.6, -6.65, 90), (11, -7.6, -3.15, 90), (6, -7.6, .35, 90), (4, 7.6, -6.65, 90), (6, 7.6, -3.15, 90), (11, 7.6, .35, 90), (10, -27.4, -24.7, 90), (8, 32.6, -14.6, 0), (12, 26.6, -14.6, 0), (7, 27.3, 13.0, 0), (7, 27.3, 21.6, 0)):
        H(f"sign_aisle_{n}", x, 3.95, z, yaw, .53)
    for n, x, y, z, yaw, roll in (("doorbuster", -14.0, 4.7, -9.4, 0, 0), ("pricedrop", 14.0, 4.7, -9.4, 0, 0), ("clearance", 21.8, 4.6, 4.6, 90, -9), ("pricedrop", -21.8, 4.6, 6.4, 90, 0), ("new", -4.2, 4.6, -20.0, 90, 0), ("doorbuster", -40.6, 4.7, -20.2, 0, 7), ("pricedrop", 34.0, 4.6, -19.0, 0, 0), ("clearance", -44.4, 4.6, 14.4, 0, 0), ("doorbuster", -4.05, 4.8, 24.2, 0, 0), ("new", 45.4, 4.6, -7.6, 90, 0)): H("arch_hang_" + n, x, y, z, yaw, 1.5, roll=roll)
    d.A.put("arch_hang_doorbuster", 0, 3.06, 9.92, yaw=0, tag="dressing")          # right under the catwalk across the hall, on its steel
    # big cloth banners on their own cords
    for x, y, z, yaw in ((-17.0, 4.1, -2.0, 90), (17.4, 4.1, 2.4, 90), (-3.4, 4.1, 19.4, 0), (8.6, 4.1, 19.4, 0), (-27.6, 4.1, -11.0, 0), (36.0, 4.1, -10.2, 0), (-10.0, 4.1, -12.4, 0)):          # in pairs, back to back: from behind a single one shows its print the wrong way round
        for a in (0, 180): t = (yaw + a) * D; d.s.put("banner_blackfriday", x - math.sin(t) * .055, z - math.cos(t) * .055, yaw + a, y=y, solid=False, hang=True, flags=PROBE_LIT, tag="dressing")
    for x, z, a in ((-16.7, 7.3, 200), (17.2, 6.6, 160), (-9.4, 15.2, 180), (9.0, 15.0, 175), (-34.4, -12.6, 20), (19.2, -19.6, 90), (22.0, 10.6, -80), (-3.4, 13.6, 10), (-16.6, 29.2, 210), (30.2, 11.6, 0)): d.prop("poster_stand", x, z, a, solid=True)
    for x, z, a in ((-6.6, 19.9, 40), (4.6, 24.8, 100)): d.s.put("poster_stand", x, z, a, y=.06, pitch=-88, solid=False, tag="dressing", on=True)
def shelves(d):
    """Cartons on top of the shelves, price flags on their edges, spilled goods in front of them."""
    s, r = d.s, d.r
    for row in list(s.rows):
        c, sn = math.cos(row["yaw"] * D), math.sin(row["yaw"] * D); at = lambda u, v: (row["x"] + c * u + sn * v, row["z"] - sn * u + c * v); L = row["n"] * SEC
        end = -L                                            # how far along the row the deck is already taken
        for i in range(row["n"]):
            if i in row["holes"]: continue
            u = -L / 2 + (i + .5) * SEC; d.A.put("arch_shelf_deck", *(lambda q: (q[0], 0, q[1]))(at(u, 0)), yaw=row["yaw"], tag="dressing")
            if r.random() >= .5: continue
            pile = []
            for _ in range(r.choice((1, 2, 2, 3))):
                m = r.choice(("box_a", "box_a", "box_b", "box_c")); gap, v, a = r.uniform(.01, .11), r.uniform(-.12, .12), r.choice((0, 0, 90, 180)); a += r.uniform(-9, 9); w, dp, h = P[m]["size"]; c_, s_ = abs(math.cos(a * D)), abs(math.sin(a * D)); pile.append((m, gap, v, a, w * c_ + dp * s_, h))
            open_ = lambda k: k < 0 or k >= row["n"] or k in row["holes"]; e = max(end, u - sum(q[4] + q[1] for q in pile) / 2, u - SEC / 2 - (.04 if open_(i - 1) else .4)); stop = u + SEC / 2 + (.06 if open_(i + 1) else .4); best = None          # side by side, never through each other, never beyond the deck
            for m, gap, v, a, wide, h in pile:
                if e + wide > stop: break
                q = at(e + wide / 2, v); d.prop(m, *q, row["yaw"] + a, y=2.106); e += wide + gap; end = e
                if best is None or h > best[0]: best = (h, q, a)
            t = r.random() < .3 and r.uniform(-12, 12)
            if t and best: d.prop("box_c", *best[1], row["yaw"] + best[2] + t, y=2.108 + best[0])               # a small one on top of the tallest
        for side in (-1, 1):
            for i in range(row["n"]):
                if i in row["holes"]: continue
                u = -L / 2 + (i + r.uniform(.2, .8)) * SEC; x, z = at(u, side * .80)
                if not in_play(x, z): continue
                t = r.random()
                if t < .085: d.prop(r.choice(("debris_a", "debris_b", "debris_b", "debris_d", "debris_d", "debris_b")), x, z)
                elif t < .22: d.prop(r.choice(("box_open", "box_crushed", "box_b", "box_c")), *at(u, side * .72))
                elif t < .25: d.flyers(x, z)
                elif t < .33: d.dec(r.choice(("stain_0", "stain_1", "stain_2", "scuffs")), *at(u, side * 1.0), k=r.uniform(.5, .9))
                if r.random() < .13:
                    n, y, tip = "arch_flag_" + r.choice(("pricedrop", "pricedrop", "doorbuster", "save")), r.choice((1.62, 1.95)), at(u, side * .85); q = at(u, side * .45)
                    if not inside(d, *tip): d.A.put(n, q[0], y, q[1], yaw=row["yaw"] + (-90 if side > 0 else 90), tag="dressing")          # none into a thing that stands back to back with the shelf
def rush(d):
    """The way the crowd ran: from the front doors past the registers to the doorbusters, the TVs and the toys."""
    r = d.r; P = [[(-5.2, 30.6), (-5.0, 25.0), (-8.4, 21.4), (-10.5, 14.8), (-16.2, 12.4), (-16.4, 2.0), (-16.8, -8.6), (-23.0, -11.6), (-33.0, -13.4), (-36.0, -21.0), (-33.4, -28.6)], [(5.2, 30.6), (4.6, 24.6), (5.2, 14.6), (1.2, 13.0), (.4, 6.4)], [(5.0, 24.6), (15.2, 14.6), (20.4, 11.0), (20.6, 2.6), (20.6, -9.8)], [(-23.0, -11.0), (-31.0, -9.4), (-42.6, -8.8), (-42.4, 2.4)]]
    for path in P:
        for (x0, z0), (x1, z1) in zip(path, path[1:]):
            L = math.hypot(x1 - x0, z1 - z0); yaw = math.degrees(math.atan2(-(z1 - z0), x1 - x0))
            for k in range(max(1, int(L / 1.7))):
                t = (k + r.random()) / max(1, int(L / 1.7)); x, z = x0 + (x1 - x0) * t + r.gauss(0, .7), z0 + (z1 - z0) * t + r.gauss(0, .7); q = r.random()
                if q < .30: d.dec("footprints", x, z, yaw + r.uniform(-14, 14) + 180 * (r.random() < .1))
                elif q < .52: d.dec("scuffs", x, z, yaw + r.uniform(-35, 35), r.uniform(.7, 1.1))
                elif q < .80: d.deco("arch_sheet_" + r.choice(("flyer_a", "flyer_b", "flyer_c", "flyer_d", "receipt")), x, z, r.uniform(0, 360), .0045 + r.random() * .003)
                elif q < .85: d.flyers(x, z)
                elif q < .88: d.prop(r.choice(("debris_a", "debris_d")), x, z)
    for x, z in ((-7.2, 23.8), (3.0, 20.8), (-15.6, 14.0), (-18.0, -10.6), (-29.6, -12.2), (13.2, 22.4), (.8, 12.2), (19.8, 6.0), (-38.0, -8.8)): d.deco("arch_bags", x, z, r.uniform(0, 360), .002)
    for x, z, a in ((-9.6, 22.6, 30), (-24.8, -12.4, 70), (17.6, 12.6, 200), (-2.2, 14.4, 100), (7.4, 25.9, 15)): d.s.put("basket_stack", x, z, a, y=.15, roll=90, solid=False, on=True, tag="dressing")
    # carts that lost their wheels in the crush: tipped over, solid, always beside the lane
    for x, z, a, roll in ((-12.6, 25.6, 24, 90), (11.4, 14.6, 140, 90), (-19.6, -4.4, 80, -90), (-32.8, -21.6, 200, 90), (24.4, 13.6, 250, 90)): d.s.put("cart", x, z, a, y=.29, roll=roll, on=True, tag="dressing")
    for x, z, a in ((-4.4, 26.4, 0), (4.4, 26.4, 0), (34.2, 19.9, 180), (40.4, 19.9, 184)): d.deco("arch_sheet_floor_queue", x, z, a, .0042)
    for x, z in ((0, 10.0), (-16.4, -4.2), (16.6, -4.0), (-36.6, -14.6), (20.6, 14.0)): d.deco("arch_sheet_floor_sale", x, z, r.uniform(-20, 20), .0042)
    for x, z, a in ((-3.2, 25.9, 20), (3.0, 7.0, 130), (-40.4, -10.6, 60), (31.6, -15.6, 200), (-35.4, 27.9, 80)): d.prop("wetfloor_sign", x, z, a)
    d.s.put("wetfloor_sign", 26.4, -15.0, 30, y=.06, pitch=88, solid=False, on=True, tag="dressing"); d.s.put("wetfloor_sign", 6.6, 25.0, 130, y=.06, pitch=88, solid=False, on=True, tag="dressing")
def siege(d):
    r = d.r; s = d.s
    for i, (x, z, a, b, cracked) in enumerate(SKYLIGHTS):   # glass under the broken skylights
        for _ in range(4 if cracked else 0): d.prop("glass_shards", x + r.uniform(-.5, .5) * (a + 1.2), z + r.uniform(-.5, .5) * (b + 1.2))
    for x, z in ((-7.9, 31.4), (7.8, 31.2), (-2.4, 31.2), (-8.0, 28.2), (47.2, -26.0), (47.0, -15.0), (49.4, -23.8), (49.6, -17.2), (-28.4, -24.0), (-46.6, 16.6), (-38.8, 31.0)): d.prop("glass_shards", x, z)
    # spent brass and blood where people made a stand
    for k, (x, z) in enumerate(((-43.2, 13.6), (-46.0, 7.2), (-20.3, -8.0), (-18.0, 6.2), (20.4, -7.4), (19.8, 10.8), (-16.4, 24.2), (16.6, 24.4), (-31.0, -11.0), (33.6, -8.4), (1.2, -9.6), (-26.6, 8.9), (-18.4, -29.0), (19.0, -28.8), (2.4, 2.9), (-2.4, 2.8), (39.0, 20.4), (36.8, 20.2), (-13.0, -36.0), (10.8, -36.6), (-8.4, 33.6))): d.deco("arch_casings_" + "ab"[k % 2], x, z, r.uniform(0, 360), .001)
    for x, z, k in ((-21.6, -7.6, 1.0), (19.4, 12.0, 1.1), (-30.4, -10.4, .8), (36.0, 19.6, 1.2), (3.6, 3.4, .7), (-12.0, -37.0, 1.0), (-45.0, 14.4, .8), (22.6, -27.4, .9), (8.0, 31.0, .8)): d.dec("blood_pool", x, z, k=k)
    for x, z, a, k in ((22.4, 13.0, 25, 1.0), (26.2, 15.6, -40, 1.0), (30.8, 18.6, -28, 1.0), (34.2, 19.8, -8, .9), (-19.0, -8.4, 160, .9), (-15.6, -36.4, 12, 1.0), (-44.6, 11.4, 80, .8)): d.dec("blood_trail", x, z, a, k)
    for x, y, z, yaw, k in ((-47.99, 2.0, -21.4, 90, 1.2), (-47.99, 1.7, 5.6, 90, 1.0), (47.99, 2.1, 3.2, -90, 1.2), (47.99, 1.8, -12.6, -90, 1.1), (-12.9, 1.9, -31.99, 0, 1.2), (19.2, 1.9, -31.99, 0, 1.2), (-12.9, 2.2, 31.99, 180, 1.2), (28.4, 1.8, 31.99, 180, 1.0), (-19.99, 1.9, -36.8, 90, 1.2), (1.5, 2.1, -45.99, 0, 1.3), (11.5, 2.0, -45.99, 0, 1.1), (-56.6, 1.9, -9.99, 0, 1.2), (31.85, 1.6, 24.6, -90, 1.1), (43.6, 1.7, 21.65, 180, 1.0)): d.decw("bullets", x, y, z, yaw, k)
    for x, z, k in ((-60.6, -6.4, .9), (-10.8, -42.6, .9), (44.8, -24.4, .8), (14.8, 30.0, .8)): d.dec("scorch", x, z, k=k)
    for x, y, z, yaw, k in ((30.2, 2.25, 31.985, 180, 1.1), (47.985, 1.75, 14.8, -90, 1.1), (-19.98, 1.7, -43.6, 90, .8)): d.decw("spray_hold", x, y, z, yaw, k)
    for x, y, z, yaw, k, roll in ((-47.985, 1.7, 11.7, 90, .9, 4), (21.8, 1.7, 31.985, 180, .9, 180), (-22.7, 1.6, -31.985, 0, 1.0, -3), (47.985, 1.6, -8.8, -90, .9, 2)): d.decw("spray_arrow", x, y, z, yaw, k, roll)
    for k, (x, y, z, yaw, L) in enumerate(((-3.6, 1.25, 26.9, 100, 3), (13.9, 1.15, 21.0, 60, 5), (-47.6, 1.2, 9.6, -12, 3), (43.6, 1.1, 21.4, 2, 3), (-13.8, 1.0, -44.4, 20, 5), (21.4, 1.1, -10.2, 74, 3))): d.A.put(f"arch_tape_{L}", x, y, z, yaw=yaw, flags=NO_SHADOW_BAKE, tag="dressing")
def wear(d):
    """Traces of years: tire marks, cracks, water rings on walls, leaves blown in, hanging cables, cameras, extinguishers."""
    r = d.r; s = d.s
    for x, z, a in ((-6.4, -41.0, 60), (2.0, -36.4, 95), (10.8, -40.6, 20), (-61.9, 9.4, 0), (-57.9, 9.6, 2), (-61.6, -2.0, 3), (-12.0, -43.0, 0), (52.6, -21.0, 80)): d.dec("tires", x, z, a)
    for x, z in ((-40.0, -3.4), (13.4, 13.0), (-9.4, -11.2), (30.0, -9.6), (-23.4, 10.2), (3.6, 20.6), (-14.6, -36.8), (-55.6, 1.6), (40.6, 11.4), (12.6, -37.2), (-28.6, 25.0)): d.dec("cracks", x, z, k=r.uniform(.8, 1.3))
    for _ in range(46):
        x, z = r.uniform(-46, 46), r.uniform(-30, 30); d.dec(r.choice(("stain_0", "stain_1", "stain_2", "scuffs", "scuffs")), x, z, k=r.uniform(.4, 1.0)) if in_play(x, z) else None
    for x, z, a, k in ((-6.6, 29.4, 0, 1.2), (6.0, 29.0, 30, 1.1), (-4.6, 26.6, 10, 1.0), (5.6, 26.2, 200, .9), (46.6, -25.2, 80, 1.1), (45.6, -16.0, 90, 1.0), (-58.0, 10.0, 0, 1.2), (-61.4, 8.6, 60, 1.0), (49.8, -13.4, 20, 1.3), (55.0, -22.2, 0, 1.3)): d.dec("leaves", x, z, a, k); d.dec("leaves", x + r.uniform(-1.2, 1.2), z + r.uniform(-.6, .6), a + r.uniform(60, 200), k * .8)
    for x, y, z, yaw, k in ((-47.99, 7.2, -14.9, 90, 1.0), (-25.2, 5.6, -31.99, 0, 1.2), (47.99, 2.9, 20.4, -90, 1.2), (-26.0, 3.0, 31.99, 180, 1.2), (45.8, 2.9, 31.99, 180, 1.0), (-63.99, 2.8, -7.0, 90, 1.1), (21.99, 3.0, -36.7, -90, 1.2)): d.decw("watermark", x, y, z, yaw, k)
    for x, y, z in ((-41.0, 8.4, -14.2), (-44.6, 8.4, -11.8), (29.6, 8.4, -18.2), (26.2, 8.4, -15.6), (3.2, 8.4, 2.4), (-33.6, 3.0, -33.6), (-27.2, 3.0, -34.6), (39.2, 2.9, 29.6), (-50.6, 3.6, 21.2), (24.0, 3.0, -33.8), (-9.4, 5.4, -40.2), (13.0, 5.4, -37.0)): d.A.put("arch_cable_" + r.choice("ab"), x, y, z, yaw=r.uniform(0, 360), tag="dressing")
    for x, z in ((-33.2, -33.9), (-27.0, -34.4), (24.2, -34.0), (39.4, 30.1), (-50.8, 21.0), (-41.0, -34.6)): d.deco("arch_tiles_fallen", x, z, r.uniform(0, 360), .001)
    for x, z, yaw in ((-42, -8, 40), (-18, -24, 200), (6, -8, 130), (30, 8, -60), (-6, 24, 15), (-30, 24, 100), (42, -24, 160), (18, 24, -20), (-18, 8, 100)): f = np.array([math.sin(yaw * D), math.cos(yaw * D)]); q = 180 if abs(f[1]) > abs(f[0]) and f[1] > 0 else 0 if abs(f[1]) > abs(f[0]) else -90 if f[0] > 0 else 90; n = (-math.sin(q * D), -math.cos(q * D)); s.put("security_cam", x + n[0] * .32, z + n[1] * .32, q, y=4.4, solid=False, hang=True, flags=PROBE_LIT, tag="dressing")
    for x, z, q in ((-30, -8, 0), (6, -24, 90), (-18, 24, 0), (30, -8, 90), (18, 8, 0), (42, 8, 180), (-42, 24, 90), (-6, -8, 0)): n = (-math.sin(q * D), -math.cos(q * D)); s.put("fire_ext", x + n[0] * .252, z + n[1] * .252, q, y=.75, solid=False, hang=True, flags=PROBE_LIT, tag="dressing")
    # air duct and sprinkler pipe under the low roofs of the dock and the auto shop (the big hall has its own in arch.py)
    for k in range(6): s.put("duct_run", -16.4 + 3 * k, -43.4, 0, y=4.12, solid=False, hang=True, flags=PROBE_LIT, tag="dressing")
    for k in range(5): s.put("duct_run", -50.3, -8.4 + 3 * k, 90, y=4.12, solid=False, hang=True, flags=PROBE_LIT, tag="dressing"); s.put("sprinkler_run", -59.4, -8.4 + 3 * k, 90, y=4.28, solid=False, hang=True, flags=PROBE_LIT, tag="dressing")
    # the long view from the electronics corner: goods that fell off the pallets on the way out
    for m, x, z, a in (("box_open", -40.4, -14.6, 30), ("box_a", -41.0, -15.3, 70), ("box_b", -39.6, -16.4, 12), ("box_crushed", -37.8, -13.0, 0), ("debris_b", -38.6, -15.2, 40), ("debris_a", -36.4, -11.6, 0), ("box_c", -40.2, -12.4, 200), ("debris_d", -34.4, -17.4, 90), ("box_a", -43.6, -14.9, 25), ("flyer_pile", -37.4, -17.8, 0), ("box_open", -32.6, -13.0, 140), ("debris_b", -30.6, -10.2, 0)): d.prop(m, x, z, a)
    for x, z in ((-38.8, -18.6), (-36.0, -15.2), (-40.8, -11.2), (-33.4, -11.6)): d.flyers(x, z)
    # lost goods in the open: a few crushed cartons and paper in every lane
    for _ in range(30):
        x, z = r.uniform(-46, 46), r.uniform(-30, 30)
        if in_play(x, z) and clear(d, x, z, .75): d.prop(r.choice(("debris_a", "debris_b", "debris_d", "box_crushed", "box_open")), x, z)
    for x, z in ((-34.0, -34.6), (-22.6, -33.4), (-8.0, -37.4), (4.6, -43.0), (12.4, -43.6), (-15.6, -40.6), (-61.6, 1.6), (-55.6, -7.6), (-51.0, 8.4), (38.0, 23.6), (43.0, 30.2), (44.8, 28.4), (35.0, 29.6), (51.6, -27.0), (55.0, -17.0)): d.prop(r.choice(("debris_a", "debris_b", "debris_c", "debris_d", "box_open", "box_crushed")), x, z)
def crossings(d):
    """The junctions of the aisles, where two streams of people met: tipped furniture, heaps of clothes, toys and goods that nobody went back for."""
    s = d.s
    for m, x, z, a in (("box_open", -4.7, -20.7, 25), ("box_crushed", -2.8, -22.4, 0), ("debris_d", -.6, -21.3, 40), ("debris_b", 3.4, -22.2, 100), ("box_b", -5.3, -23.0, 60), ("box_c", 1.6, -20.4, 15),                                                        # home, main aisle
                       ("box_open", -28.2, -9.0, 200), ("debris_b", -30.3, -8.5, 30), ("box_b", -29.6, -9.3, 55), ("debris_a", -29.2, -5.9, 0), ("box_crushed", -31.8, -7.0, 0), ("flyer_pile", -27.3, -9.6, 0),                                           # toys
                       ("debris_b", -11.6, 9.3, 70), ("box_open", -9.5, 10.3, 330), ("box_a", -9.9, 7.8, 20), ("box_crushed", -8.4, 9.2, 0), ("debris_a", -7.4, 6.4, 0), ("flyer_pile", -10.8, 10.9, 0), ("box_c", -11.2, 7.2, 75), ("debris_d", -6.6, 11.6, 0),  # center
                       ("debris_a", -20.6, 28.3, 0), ("debris_b", -22.4, 27.3, 130), ("box_open", -21.6, 29.6, 40), ("box_crushed", -24.0, 28.8, 0),                                                                                                       # grocery, front aisle
                       ("box_c", 25.6, -5.4, 20), ("box_c", 28.9, -8.6, 65), ("box_open", 30.6, -4.4, 150), ("debris_d", 24.2, .8, 0)): d.prop(m, x, z, a)                                                                                                  # apparel
    for k, (x, z, a) in enumerate(((28.8, -7.7, 30), (25.9, -6.1, 0), (28.0, -4.6, 140), (32.2, -3.4, 200), (24.6, 1.6, 80), (38.0, 2.4, 100), (34.4, 5.6, 220), (29.4, 6.4, 320), (41.8, -4.8, 10), (21.8, 7.6, 60), (43.6, 8.2, 250))): d.prop("clothes_heap_" + "abbababababa"[k], x, z, a)
    for m, x, z, a, k in (("arch_balls", -28.6, -7.6, 0, 1.0), ("arch_balls", -30.6, -1.4, 130, 1.0), ("arch_balls", -40.6, -9.6, 220, 1.0), ("arch_spill_garden_a", 39.3, -20.7, 20, 1.0), ("arch_spill_garden_b", 40.0, -24.4, 200, 1.0), ("arch_spill_garden_a", 42.5, -19.0, 250, 1.0), ("arch_spill_garden_b", 53.2, -17.4, 60, 1.0), ("arch_spill_garden_a", 46.4, -21.8, 150, 1.0)): in_play(x, z) and d.deco(m, x, z, a, .0055, k)
    s.put("armchair", -.9, -19.9, 236, y=.46, roll=90, on=True, tag="dressing"); s.put("lamp_floor", -2.3, -21.2, 75, y=.17, pitch=84, solid=False, on=True, tint=(1, 1, 1, 0), tag="dressing"); s.put("plush_giant", -31.4, -5.4, 100, y=.34, pitch=-80, solid=False, on=True, tag="dressing")
    s.put("cart", -7.4, 13.2, 290, y=.29, roll=90, on=True, tag="dressing"); s.put("poster_stand", -12.2, 10.6, 200, y=.06, pitch=-88, solid=False, on=True, tag="dressing")
    for x, z in ((-4.0, -21.7), (-1.6, -22.6), (-29.2, -7.8), (-10.6, 9.6), (-8.9, 8.4), (-12.0, 8.2), (-21.4, 28.6), (26.6, -4.4), (30.2, -6.2), (24.8, -.8)): d.flyers(x, z)
def workshop(d):
    """Oil, coolant and tools in the auto shop."""
    for x in (-63.55, -60.0, -59.75, -56.05, -55.8, -52.15): d.A.put("arch_bay_line", x, .0055, 6.2, tag="dressing", flags=NO_SHADOW_BAKE)
    for n, x, z, a, k in (("oil_a", -57.9, 3.2, 20, 1.2), ("oil_b", -57.4, 5.4, 70, 1.0), ("drops", -56.6, 8.6, 0, 1.2), ("oil_c", -53.9, -2.2, 90, 1.0), ("oil_d", -53.2, -4.6, 0, 1.3), ("oil_b", -61.2, 1.4, 10, 1.0), ("drops", -61.9, 8.8, 80, 1.3), ("coolant", -53.2, 9.6, 30, 1.3), ("oil_d", -53.9, 6.0, 0, 1.5), ("oil_a", -54.1, 8.5, 90, 1.1), ("oil_a", -49.4, -8.2, 0, .8), ("drops", -58.4, -7.2, 40, 1.2), ("oil_d", -48.9, -6.4, 0, 1.0), ("oil_a", -57.2, -3.6, 0, .9)): d.lot(n, x, z, a, k)
    for m, x, z, a in (("box_open", -50.2, 5.0, 30), ("box_b", -52.6, -9.0, 20), ("eq_toolbox", -56.2, 3.0, 70), ("eq_toolbox", -52.4, 7.4, 200), ("debris_b", -60.0, 9.4, 0), ("flyer_pile", -50.0, 1.6, 0)): d.prop(m, x, z, a)
def clear(d, x, z, rad):
    if not hasattr(d, "boxes"): d.boxes = np.array([(c["c"][0], c["c"][2], max(c["h"][0], c["h"][2]), c["c"][1] - c["h"][1]) for c in d.s.colliders if c["tag"] not in ("floor", "roof", "clip")])
    b = d.boxes; b = b[b[:, 3] < 1.0]; return not np.any(np.hypot(b[:, 0] - x, b[:, 1] - z) < b[:, 2] * .8 + rad)
def inside(d, x, z, tall=1.3):
    """Is this spot inside of something solid that is taller than `tall`?"""
    for c in d.s.colliders:
        if c["tag"] in ("floor", "roof", "clip") or c["c"][1] + c["h"][1] < tall or c["c"][1] - c["h"][1] > 1.6: continue
        dx, _, dz = rot_yaw(-c["yaw"]) @ np.array([x - c["c"][0], 0, z - c["c"][2]])
        if abs(dx) < c["h"][0] and abs(dz) < c["h"][2]: return True
    return False
def outside(d):
    """Lot, walk, alley and yards: what the queue left, lost carts, paper and leaves along every edge, oil under the cars, and the things in front of the title camera."""
    s, r = d.s, d.r; X = PROBE_LIT | EXTERIOR
    P = lambda m, x, z, a=None, **kw: s.put(m, x, z, r.uniform(0, 360) if a is None else a, y=ground_y(x, z), solid=False, group=LOT, flags=X, on=True, tag="dressing", **kw)
    for m, x, z, a in (("box_open", -20.4, 36.6, 20), ("box_a", -24.6, 36.4, 40), ("basket_stack", -28.4, 33.4, 30), ("poster_stand", 15.9, 36.0, 170), ("poster_stand", -29.0, 36.0, 160), ("box_b", 19.4, 35.4, 10), ("box_crushed", -16.4, 36.2, 0), ("debris_a", -12.0, 35.2, 0), ("debris_b", 5.8, 38.8, 0), ("box_open", 41.4, 35.0, 60), ("debris_d", 34.0, 36.8, 0), ("debris_b", 50.6, 11.8, 0), ("box_crushed", 51.6, -3.0, 0), ("box_open", 50.6, -5.6, 70), ("debris_a", 57.4, 6.6, 0), ("box_a", 54.8, 19.6, 15), ("box_crushed", 56.4, 13.4, 0), ("debris_d", 50.2, 21.6, 0), ("debris_b", -39.4, -40.2, 0), ("box_open", -45.2, -41.0, 0), ("debris_a", -36.0, -41.0, 0), ("debris_d", 25.0, -39.2, 0), ("box_crushed", 24.8, -46.4, 0), ("debris_b", 30.4, -51.4, 0), ("debris_a", -61.6, 19.2, 0), ("box_crushed", -55.6, 33.4, 0), ("debris_d", -10.4, 48.4, 0), ("debris_b", 12.4, 63.4, 0)): P(m, x, z, a)
    # carts that nobody brought back: solid, always at the side of the lanes
    for x, z, a, roll in ((-11.0, 55.2, 40, 0), (11.6, 57.6, 200, 90), (-19.3, 59.8, 300, 0), (27.0, 55.8, 120, -90), (-33.4, 56.4, 15, 90), (-5.8, 39.4, 200, 90), (52.8, 28.8, 30, 90)): s.put("cart", x, z, a, y=ground_y(x, z) + (.29 if roll else 0), roll=roll, group=LOT, flags=X, on=True, tag="dressing")
    # paper and leaves
    for _ in range(80):
        x, z = r.gauss(0, 14), r.uniform(43.4, 72)
        if clear(d, x, z, .1): d.deco("arch_sheet_" + r.choice(("flyer_a", "flyer_b", "flyer_c", "flyer_d", "receipt")), x, z, r.uniform(0, 360), ground_y(x, z) + .0155 + r.random() * .003, flags=EXTERIOR, group=LOT)
    for x, z in ((-13.2, 40.2), (4.4, 39.6), (-9.8, 43.8), (12.0, 44.0), (-1.2, 47.6), (-24.2, 45.4), (19.8, 52.6), (-5.4, 61.8), (6.4, 64.8), (30.2, 57.4), (-41.6, 56.6), (49.8, 29.6), (50.6, 8.6), (-54.2, 30.6), (-17.0, 37.8), (24.0, 34.6)): d.flyers(x, z, flags=EXTERIOR, group=LOT)
    def edge(x0, z0, x1, z1, n, off=0.0, grass=.35):        # leaves, litter and grass along a wall, fence or curb
        L = math.hypot(x1 - x0, z1 - z0); a = math.degrees(math.atan2(-(z1 - z0), x1 - x0))
        for k in range(n):
            t = (k + r.uniform(.1, .9)) / n; x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; g = ground_y(x, z); q = ("arch_litter_" + r.choice("ab"), x, z, a + r.choice((0, 180)) + r.uniform(-7, 7), g + .013, r.uniform(.8, 1.2)); abs(g - LOT_Y - .14) > .01 and d.deco(*q, flags=EXTERIOR, group=LOT)          # not across the ends of the islands
            if r.random() < grass: t = r.random(); d.deco("arch_grass", x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, r.uniform(0, 360), g, r.uniform(.7, 1.2), flags=EXTERIOR, group=LOT)
    for q in ((-52, 32.6, -15.4, 32.6, 14, 0, 0), (15.4, 32.6, 48, 32.6, 12, 0, 0), (-52, 42.25, -8, 42.25, 15, 0, 0), (8, 42.25, 50, 42.25, 14, 0, 0), (WEST + .25, 33, WEST + .25, 72.6, 15), (WEST + .25, 13, WEST + .25, 32, 7), (EAST - .25, 33, EAST - .25, 72.6, 15), (48.6, -11, 48.6, 5, 5, 0, .15), (48.6, 18.4, 48.6, 27.6, 4, 0, .15), (59.75, -11, 59.75, 2, 5), (59.75, 23, 59.75, 32, 4), (53.2, 12.4, 53.2, 22.4, 4), (57.0, -29.6, 57.0, -23.2, 3), (48.8, -29.7, 57.0, -29.7, 4), (57.7, -25.7, 66.2, -25.7, 4), (66.2, -25.4, 66.2, -16.4, 4), (-55.7, -42.7, -44.0, -42.7, 5), (-43.0, -42.7, -29.4, -42.7, 5), (-55.7, -41, -55.7, -33, 3), (14.8, -53.7, 37.6, -53.7, 7), (37.7, -53, 37.7, -33, 6), (-52.6, 13, -52.6, 30, 5), (-60, 72.7, -14, 72.7, 12), (10, 72.7, 58, 72.7, 12)): edge(*q)
    for x, y, z, a, k in ((59.98, 3.0, -7.6, -90, 1.5), (59.98, 3.0, 26.6, -90, 1.7), (59.98, 3.0, .4, -90, 1.2), (-49.4, 3.0, -42.98, 0, 1.5), (-35.0, 3.0, -42.98, 0, 1.2), (-55.98, 3.0, -38.4, 90, 1.3), (25.4, 3.0, -53.98, 0, 1.6), (33.6, 3.0, -53.98, 0, 1.2), (37.98, 3.0, -39.6, -90, 1.5)): s_ = d.A.put("arch_ivy", x, y + .04, z, yaw=a, scale=(k, k, 1), group=LOT, flags=EXTERIOR | NO_SHADOW_BAKE, tag="dressing")
    # stains: oil in the parking stalls, skid marks behind the trucks that came in too fast
    for k, i in enumerate([i for i in s.instances if i["mesh"].startswith(("car_", "van")) and i["pos"][2] > 44 and i["pos"][2] < 73]): x, z, a = i["pos"][0], i["pos"][2], i["yaw"] * D; q = 1.2 + .5 * r.random(); k % 2 and d.lot(r.choice(("oil_a", "oil_b", "oil_d", "drops")), x + q * math.cos(a), z - q * math.sin(a), None, r.uniform(.9, 1.4))
    for n, x, z, k in (("oil_a", -23.4, 60.6, 1.2), ("oil_b", 23.9, 50.2, 1.3), ("oil_d", 33.0, 61.4, 1.5), ("oil_a", -37.2, 61.2, 1.1), ("oil_b", 31.6, 51.0, 1.2), ("coolant", -9.8, 57.9, 1.4), ("coolant", -8.2, 53.6, 1.0), ("drops", -9.9, 55.6, 1.6), ("oil_c", 50.0, 22.4, 1.0), ("oil_a", 58.4, 26.0, 1.0), ("oil_b", 57.4, 9.4, 1.0), ("oil_a", -57.8, 21.0, 1.0), ("drops", -56.6, 32.6, 1.5), ("oil_d", 26.8, -49.6, 1.5), ("oil_a", 17.6, -47.6, 1.0)): d.lot(n, x, z, None, k)
    for n, x, z, a, k in (("skid_a", 3.6, 68.0, 8, 1.2), ("skid_b", 3.2, 69.7, 4, 1.2), ("skid_a", 12.6, 62.6, 60, 1.0), ("skid_b", -17.0, 53.0, 84, 1.1), ("skid_a", 16.4, 60.6, 96, 1.1), ("skid_b", 60.0, -13.0, 78, .9), ("skid_a", 11.2, 41.2, 12, 1.2), ("skid_b", 10.6, 39.3, 11, 1.2), ("skid_a", -57.0, 33.8, 86, 1.0), ("skid_b", -45.4, 57.0, 10, 1.2), ("skid_a", 47.0, 63.4, 80, 1.1)): d.lot(n, x, z, a, k)
    for x, z in ((-9.2, 54.0), (-10.8, 57.4), (11.8, 63.4), (60.4, -18.0), (-60.4, 47.0), (3.4, 33.6), (-6.4, 34.0), (49.6, -24.6)): P("glass_shards", x, z)
    # where people fought: brass behind the barriers, blood, holes in the walls
    for k, (x, z) in enumerate(((-10.2, 44.4), (8.2, 44.2), (-17.0, 43.8), (-6.6, 54.8), (7.4, 54.2), (24.0, 44.6), (49.6, 7.6), (52.4, 11.0), (-57.6, 33.2), (3.2, 69.2))): d.deco("arch_casings_" + "ab"[k % 2], x, z, r.uniform(0, 360), ground_y(x, z) + .001, flags=EXTERIOR, group=LOT)
    for n, x, z, a, k in (("blood_pool", -7.4, 52.0, 20, 1.2), ("blood_trail", -3.2, 41.2, 82, 1.0), ("blood_trail", 1.6, 45.2, 70, 1.1), ("blood_pool", 50.4, 4.0, 0, 1.0), ("blood_trail", 50.6, 1.2, 96, .9), ("blood_pool", -31.0, -39.0, 0, .9), ("blood_pool", 20.2, -47.4, 0, .9), ("blood_pool", 16.2, 49.0, 0, 1.0)): d.dec(n, x, z, a, k, y=ground_y(x, z) + .0165, flags=EXTERIOR)
    for x, y, z, yaw, k in ((48.31, 1.8, 8.4, 90, 1.2), (59.99, 1.6, 7.0, -90, 1.2), (59.99, 1.5, 30.4, -90, 1.0), (-28.0, 2.6, 32.31, 0, 1.3), (22.6, 2.2, 32.31, 0, 1.2), (-38.4, 1.7, -36.11, 180, 1.0), (22.31, 1.8, -40.0, 90, 1.1)): d.decw("bullets", x, y, z, yaw, k)
    for n, x, y, z, yaw, k in (("spray_arrow", 59.985, 1.7, 1.6, -90, 1.0), ("spray_hold", 48.315, 1.8, 1.6, 90, .9), ("spray_arrow", -46.4, 1.7, -42.985, 0, .9), ("stain_0", 48.312, .8, -6.6, 90, 1.2), ("watermark", 48.312, 2.6, 13.4, 90, 1.4), ("watermark", 22.312, 3.2, -38.4, 90, 1.2)): d.decw(n, x, y, z, yaw, k)
    # caution tape between the cones at the entrance of the lot
    xs = np.linspace(GAP[0] - 1.1, GAP[1] + 1.1, 9)
    for k in range(8): k != 3 and d.A.put("arch_tape_3", xs[k], LOT_Y + .62, SOUTH + .36, scale=((xs[k + 1] - xs[k]) / 3, 1, 1), flags=NO_SHADOW_BAKE | EXTERIOR, group=LOT, tag="dressing")
    title(d)
def title(d):
    """In front of the title camera (second lot, across the street): the cart, the sale poster, the blood that leads to the man in front of the store."""
    s, r = d.s, d.r; X = PROBE_LIT | EXTERIOR; x, _, z = CAMERAS["title"][:3]
    s.put("cart_title", x - .98, z - 2.14, -62, y=LOT_Y, solid=False, group=LOT, flags=X, on=True, tag="title"); s.put("flyer_hero", x + 2.42, z - 4.95, 10, y=LOT_Y, scale=1.3, solid=False, group=LOT, flags=X, on=True, tag="title"); d.deco("arch_sheet_poster_70off", x + 1.24, z - 4.10, 13, LOT_Y + .115, flags=EXTERIOR, group=LOT, pitch=13, roll=-3)
    n = 9
    for k in range(n): q = (k + .3) / n; d.deco("arch_dec_blood_far", x - .55 + 3.5 * q + .12 * math.sin(k * 2.1), z - 5.2 - 26.8 * q, 82 + 5 * math.sin(k * 1.7), LOT_Y + .012 + .0006 * (k % 3), (.95 + .1 * (k % 2), 1, 1.15 - .3 * q), flags=EXTERIOR, group=LOT)
    for u, v, a, n in ((.30, 3.9, 24, "flyer_a"), (-.02, 3.5, 100, "flyer_c"), (1.9, 5.2, 200, "flyer_b"), (2.5, 4.4, 310, "flyer_d"), (-.7, 6.2, 40, "flyer_b"), (1.0, 7.6, 130, "flyer_c"), (3.4, 8.0, 75, "flyer_a"), (-1.8, 9.8, 10, "flyer_d"), (4.4, 12.0, 220, "flyer_b"), (.4, 13.8, 150, "flyer_a"), (3.0, 17.4, 20, "flyer_c"), (-3.2, 16.0, 60, "flyer_a")): d.deco("arch_sheet_" + n, x + u, z - v, a, LOT_Y + .013, 1.15, flags=EXTERIOR, group=LOT)
def camp(d):
    """The queue in front of the doors, as the stampede left it. Its own random numbers: changes here move nothing else."""
    s, A, r = d.s, d.A, random.Random(1125); X = PROBE_LIT | EXTERIOR; near = dict(flags=EXTERIOR, group=LOT)
    for x, z, a in ((-10.2, 34.5, 1), (9.9, 34.6, -2)): s.put("arch_queue_line", x, z, a, group=LOT, flags=X, tag="dressing")
    for k, (x, z, a) in enumerate(((-9.6, 36.9, 28), (-6.6, 36.2, 200), (-2.6, 37.4, 75), (2.4, 35.7, 310), (7.6, 37.0, 160), (11.4, 38.3, 12), (-12.0, 38.6, 118))): d.deco("arch_queue_down_" + "ab"[k % 2], x, z, a, 0.0, **near)
    for k, (x, z, a, pitch, y) in enumerate(((-16.5, 34.5, 200, 0, 0), (-20.5, 33.6, 168, 0, 0), (-24.5, 33.7, 186, 0, 0), (-29.2, 33.9, 208, 0, 0), (20.0, 33.7, 172, 0, 0), (21.2, 34.0, 196, 0, 0), (24.6, 33.5, 186, 0, 0))): s.put("arch_camp_chair_" + "ab"[k % 3 == 1], x, z, a, group=LOT, flags=X, tag="dressing")
    for m, x, z, a, pitch, y in (("arch_camp_chair_b", -8.4, 38.6, 64, 92, .31), ("arch_camp_chair_a", 1.4, 38.9, 205, -90, .33), ("arch_camp_chair_a", -22.8, 37.6, 20, 92, .31), ("arch_camp_chair_b", 13.8, 35.2, 140, 92, .31)): s.put(m, x, z, a, y=y, pitch=pitch, solid=False, on=True, group=LOT, flags=X, tag="dressing")
    for m, x, z, a in (("arch_sleepbag_a", -20.6, 36.9, 158), ("arch_sleepbag_b", -25.2, 37.3, 196), ("arch_sleepbag_b", -14.9, 36.6, 34), ("arch_sleepbag_a", 8.9, 36.0, 248), ("arch_sleepbag_a", 22.6, 35.3, 174), ("arch_blanket_a", -4.4, 36.0, 40), ("arch_blanket_b", -11.2, 40.0, 110), ("arch_blanket_b", -18.4, 36.7, 12), ("arch_blanket_a", 12.4, 36.6, 200), ("arch_blanket_a", 28.0, 34.4, 80), ): d.deco(m, x, z, a, .002, **near)
    for m, x, z, a in (("clothes_heap_b", 1.0, 36.6, 30), ("clothes_heap_a", -7.6, 40.3, 200), ("clothes_heap_b", 53.0, 27.4, 100)): d.prop(m, x, z, a, flags=EXTERIOR)
    for x, z, a in ((-16.4, 35.6, 20), (-23.6, 36.5, -12), (22.4, 33.3, 8)): s.put("arch_camp_cooler", x, z, a, solid=False, on=True, group=LOT, flags=X, tag="dressing")
    s.put("arch_lantern", -23.6, 36.5, 30, y=.405, solid=False, on=True, group=LOT, flags=X, tag="dressing")
    for k, (x, z) in enumerate(((-11.4, 37.2), (-8.6, 35.3), (-5.6, 38.0), (-1.0, 35.5), (3.8, 37.9), (6.4, 35.4), (10.4, 37.2), (-13.6, 37.9), (-17.2, 35.9), (-20.0, 38.2), (-26.4, 36.6), (19.2, 36.4), (24.0, 35.4), (-3.4, 39.3))): d.deco("arch_cups_" + "ab"[k % 2], x, z, r.uniform(0, 360), .001, **near)
    for k, (x, z) in enumerate(((-10.7, 36.2), (-7.4, 38.9), (-5.4, 34.7), (-4.1, 40.3), (-1.6, 38.5), (.4, 34.9), (3.0, 39.9), (5.0, 35.0), (6.4, 37.6), (8.8, 38.9), (11.0, 35.7), (-15.8, 39.2), (-19.2, 39.0), (-23.4, 39.2), (-27.4, 37.6), (20.8, 36.2), (26.4, 35.8), (30.6, 36.4))): d.deco("arch_flyers_" + "abc"[k % 3], x, z, r.uniform(0, 360), .014 + .0012 * (k % 3), **near)
    for x, z, a in ((-6.0, 38.6, 12), (4.2, 36.6, 80), (-12.6, 36.2, 200), (-21.6, 35.9, 300), (21.8, 36.6, 30)): d.deco("arch_bags", x, z, a, 0.0, **near)
    for n, x, z, a in (("floor_queue", -5.2, 35.1, 0), ("floor_queue", 5.2, 35.1, 0), ("floor_queue", -9.0, 33.6, 90), ("poster_70off", -2.0, 36.2, 24), ("poster_blackfriday", 7.0, 39.7, 200), ("poster_70off", -14.0, 39.6, 75)): d.deco("arch_sheet_" + n, x, z, a, .0125, **near)
    # wet shoes from the lot to the doors, spilled coffee, rain that blew in under the canopy
    for k, (x, z, a) in enumerate(((-6.1, 40.2, 94), (-5.4, 37.6, 84), (-5.0, 34.6, 92), (4.6, 40.4, 85), (5.4, 37.4, 96), (5.0, 34.8, 88), (-9.2, 39.4, 52), (9.4, 39.2, 126), (-1.4, 40.6, 120), (1.6, 40.2, 62))): d.dec("footprints", x, z, a, 1.0 + .1 * (k % 3), y=.0106 + .0006 * (k % 4), **near)
    for k, (n, x, z, q) in enumerate((("stain_1", -8.5, 35.6, .8), ("stain_2", -3.0, 38.4, 1.1), ("stain_0", 2.4, 37.6, .9), ("stain_1", 6.8, 36.2, .7), ("stain_2", -11.9, 39.0, 1.0), ("stain_0", -17.6, 37.4, .9), ("stain_1", -25.8, 38.2, 1.1), ("stain_2", 10.4, 36.4, .8), ("scuffs", -4.8, 36.4, 1.2), ("scuffs", 5.6, 38.6, 1.2), ("scuffs", -8.8, 37.6, 1.0))): d.dec(n, x, z, r.uniform(0, 360), q, y=.0076 + .0006 * (k % 4), **near)
ROLLERS = 0.780                                             # height of the conveyor's rollers
def night_shift(d):
    """Loading dock: the shift was still unloading doorbusters. Side alley: looters ran out through the pharmacy door and lost half of it."""
    s, A, r = d.s, d.A, random.Random(1126); X = PROBE_LIT | EXTERIOR; out = dict(flags=EXTERIOR, group=LOT); top = ROLLERS
    for m, x, z, a in (("box_a", -12.7, -40.02, 3), ("box_b", -11.55, -39.95, -14), ("box_a", -10.35, -40.06, 92), ("box_c", -8.9, -39.9, 24), ("box_a", -7.62, -40.05, -6)): s.put(m, x, z, a, y=top, solid=False, on=True, tag="dressing")
    for m, x, z, a in (("box_crushed", -6.5, -39.3, 34), ("box_open", -7.6, -38.2, 200), ("tv_fallen", -6.6, -42.4, 38), ("box_crushed", -14.6, -42.0, 70), ("box_c", -5.7, -40.7, 12)): d.prop(m, x, z, a)
    for m, x, z in (("arch_cups_a", -17.9, -41.4), ("arch_cups_b", -5.6, -38.6), ("arch_cups_a", 36.3, 30.45)): d.deco(m, x, z, r.uniform(0, 360), .001)
    for k in range(11): d.deco("arch_sheet_" + ("receipt", "receipt", "flyer_a", "receipt", "flyer_c")[k % 5], r.uniform(-12.6, -4.6), r.choice((r.uniform(-42.6, -41.0), r.uniform(-39.0, -37.6))), r.uniform(0, 360), .0085 + .0007 * (k % 4))
    for x, z, a, k in ((-8.5, -44.2, 88, 1.0), (-7.6, -41.7, 72, .95), (-13.6, -43.6, 94, 1.0), (-14.4, -38.9, 100, .95), (-6.2, -37.6, 40, .95)): d.dec("footprints", x, z, a, k)
    for n, x, z, k in (("stain_1", -8.6, -43.9, .95), ("stain_2", -13.5, -44.0, 1.0), ("stain_0", -9.6, -38.4, .8), ("scuffs", -7.0, -39.8, 1.1)): d.dec(n, x, z, None, k)
    for m, x, z, a in (("arch_pills_a", 49.3, 28.2, 20), ("arch_pills_b", 50.5, 26.5, 140), ("arch_pills_a", 52.0, 24.8, 250), ("arch_bags", 50.2, 27.3, 70), ("arch_cups_b", 51.6, 28.0, 30)): d.deco(m, x, z, a, .002 if "pills" in m else 0.0, **out)
    for m, x, z, a in (("box_open", 49.5, 25.2, 26), ("box_crushed", 52.7, 23.2, 80), ("box_b", 49.4, 22.0, 200)): s.put(m, x, z, a, solid=False, on=True, group=LOT, flags=X, tag="dressing")
    for k, (x, z) in enumerate(((50.8, 25.2), (52.4, 28.9), (51.6, 21.6), (54.4, 28.2))): d.deco("arch_flyers_" + "bca"[k % 3], x, z, r.uniform(0, 360), .0145 + .001 * k, **out)
    d.deco("arch_sheet_poster_70off", 51.9, 26.2, 196, .0135, **out)
    for x, z, a in ((50.2, 29.1, 20), (51.7, 27.4, 62), (52.3, 24.0, 84)): d.dec("footprints", x, z, a, 1.0, y=.0125, **out)
def lay(d):
    """Everything flat lies on top of what is really there: carpets, mats, walks, islands or the lot. What would hang over a curb moves to the side where most of it lies."""
    import bfio
    for i in d.s.instances:
        p, m = i["pos"], i["mesh"]; h = bfio.mesh_head(m) if i["tag"] == "dressing" and not i.get("tipped") else None
        if h is None or not -.001 < p[1] - ground_y(p[0], p[2]) < .03 or i["rot"][1, 1] < .99 * abs(np.linalg.norm(i["rot"][:, 1])): continue
        q = np.array([(x, 0, z) for x in np.linspace(h["lo"][0], h["hi"][0], 9) for z in np.linspace(h["lo"][2], h["hi"][2], 7)]) @ i["rot"].T; up = p[1] - ground_y(p[0], p[2])
        if h["hi"][1] - h["lo"][1] < .2:
            for _ in range(40):
                g = np.array([ground_y(p[0] + a, p[2] + c) for a, _, c in q]); low = np.abs(g - np.median(g)) < .035
                if low.mean() > .97: break
                e = (q[low].mean(0) - q[~low].mean(0))[[0, 2]]; p[[0, 2]] += .05 * e / max(np.hypot(*e), 1e-6)
        else: g = np.array([ground_y(p[0], p[2])])
        p[1] = float(np.median(g)) + max(cover_y(p[0] + a, p[2] + c) for a, _, c in q) + up
def build(A): d = Dress(A); signs(d); shelves(d); rush(d); siege(d); wear(d); crossings(d); workshop(d); outside(d); camp(d); night_shift(d); lay(d); A.dress = d; return d
