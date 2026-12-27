"""The concrete of the floating base: decks, belly with its ribs, walls, the hull that leans outward up to the roof, the ceiling with its sunk lamps, the Anchor, the bells, and what one hides behind. Few triangles, big calm shapes.
Shapes follow the approved block pictures (docs/maps/carrier_1.png to _5.png), numbers come from docs/maps/carrier.py."""
import kit
from base import *
from forms import *
import layout, mats
kit.ONE_M |= set(mats.MATS)                                 # one unit of texture per meter
C = layout.C; BELLY, ROOF, TOP = C.BELLY, C.ROOF, layout.ROOF_TOP
FLOORS = layout.FLOORS; FAR = (13, 1e9)
at_level = lambda y, kind=None: [(n, p, a) for n, p, h, k, a in FLOORS if abs(h - y) < .01 and (kind is None or k == kind) and a != "dock"]
HULL = [(-30.5, 14.5), (-30.5, -14.254), (-22.254, -22.5), (22.254, -22.5), (30.5, -14.254), (30.5, 14.5)]          # outer line of the hall, clockwise on the plan
LEAN = [(1.9, 3.0), (1.9, 3.0), (1.6, 6.4), (1.9, 3.0), (1.9, 3.0)]      # how far each side leans out at the roof, and from which height on
COFFER = (3.4, 1.2, .42)                                    # lamps of the hall: length, width, how deep they sit in the ceiling
coffers = [(area, x, z) for area, (kind, L) in C.LAMPS.items() if kind == "coffer" for x, z in L]

def decks(s):
    """The floor of the hall and of the landing deck, the sunken Lookout, burner room and hangar; the belly under them."""
    for i, (n, p, a) in enumerate(at_level(C.UP, C.CONCRETE)):
        n = f"{n}_{i}"; out = a == "landing"; x, z = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        s.one("car_deck_" + n, lambda m, p=p, out=out: flat(m, [p], C.UP, "car_deck" if out else "car_floor"), x, z, lm=9 if not out else 7, dirt=.15); s.one("car_belly_" + n, lambda m, p=p: flat(m, [p], BELLY, "car_belly", up=False), x, z, y=BELLY, group=s.group("ring") if z < 14 else s.group("south"), lm=5)
    rim = outline([p for n, p, a in at_level(C.UP, C.CONCRETE)])
    def edge(m, L):
        for x0, z0, x1, z1 in L: upright(m, [(x0, z0), (x1, z1)], BELLY, C.UP, "car_board")
    for k, near in (("well", True), ("deck", False)):       # the edges of the slab: around the Well and the openings, around the landing deck
        L = [e for e in rim if (e[1] < 14 and e[3] < 14 and abs(e[0]) < 29.9) == near]; s.one("car_edge_" + k, lambda m, L=L: edge(m, L), 0, 0, lm=8, group=s.group("ring" if near else "landing"))
    n, p, a = at_level(C.PIT)[0]; s.one("car_deck_lookout", lambda m: (flat(m, [p], C.PIT, "car_floor"), flat(m, [p], BELLY, "car_belly", up=False)), 0, -19.5, y=C.PIT, lm=9)
    for area in ("burner", "hangar"):
        P = [p for n, p, a in at_level(C.LOW, C.CONCRETE) if a == area]; x, z = (0, -20) if area == "burner" else (0, 22)
        def low(m, P=P, area=area):
            flat(m, P, C.LOW, "car_floor" if area == "burner" else "car_deck"); hx, z0, z1 = (10.9, -24.4, -15.0) if area == "burner" else (21.0, 13.8, 30.8); flat(m, [corners((-hx, hx, z0, z1))], C.LOW - .5, "car_belly", up=False); upright(m, corners((-hx, hx, z0, z1)), C.LOW - .5, C.LOW, "car_board", True)
        s.one("car_low_" + area, low, x, z, y=C.LOW, lm=8)
    x0, x1, z0, z1 = layout.LEDGE; s.one("car_low_ledge", lambda m: m.box(x0, x1, BELLY, C.PIT, z0, z1, "car_smooth", mats={"y": "car_belly"}, skip="Z"), 0, (z0 + z1) / 2, y=BELLY, lm=8, group=s.group("burner"))          # the roof of the burner room where it stands out from under the hull
def ribs(s):
    """Beams under the belly: a calm grid of concrete, seen from the whole lower deck."""
    for x in range(-27, 31, 6):
        parts = [(14 if abs(x) < 23 else 13, 54 if abs(x) < 23 else 52)] if abs(x) > 8 else [(27, 28)]
        for k, (z, l) in enumerate(parts):
            cuts = [c for c in span(z - l / 2, z + l / 2, 14)]
            for i, (a, b) in enumerate(zip(cuts, cuts[1:])): s.one(f"car_rib_{x + 50}_{i}", lambda m, a=a, b=b, x=x: m.box(x - .25, x + .25, -1.75, BELLY, a, b, "car_belly", skip="YzZ"), x, (a + b) / 2, y=-1.5, lm=6, group=s.group("ring" if (a + b) / 2 < 14 else "south"))
    for z in (-13, 6, 16, 26, 36):
        for x, l in (((-19, 22), (19, 22)) if z in (-13, 6) else ((-15, 29), (15, 29))): s.one(f"car_cross_{z + 50}_{'w' if x < 0 else 'e'}", lambda m, x=x, l=l, z=z: m.box(x - l / 2, x + l / 2, -1.65, BELLY, z - .25, z + .25, "car_belly", skip="Y"), x, z, y=-1.5, lm=6, group=s.group("ring" if z < 14 else "south"))
def walls(s):
    """Walls, big fins under the belly, pillars, the ribs of the south front. The walls of the hull go down to the belly."""
    for w in C.WALLS:
        n, x0, z0, x1, z1, y0, y1, t, cuts = w; hull = n in ("hall_w", "hall_e", "bow_w", "bow_e"); parts = C.wall_parts(w); k = f"{n}_{round(x0) + 50}{round(z0) + 50}" if n in ("rib", "pillar", "keel") else n
        def fn(m, parts=parts, n=n, hull=hull):
            for x, z, l, th, a, lo, hi in parts:
                low = BELLY if hull and lo == C.UP else lo; high = TOP if hull and hi == ROOF or n == "hall_s" and hi == ROOF else hi; at0 = turn(*_uv(x, z, a, l), a)
                with m.at(x, 0, z, yaw=a): m.box(-l / 2, l / 2, low, high, -th / 2, th / 2, "car_board", shift=_shift(x, z, a), skip="" if n in ("rib", "pillar", "keel") else ("Y" if high >= TOP - .01 else ""), bevel=.035 if n in ("pillar", "keel", "rib") else 0)
        s.one("car_wall_" + k, fn, (x0 + x1) / 2, (z0 + z1) / 2, y=(y0 + y1) / 2, lm=8 if n not in ("keel",) else 6, lods=FAR if n in ("pillar", "keel", "rib") else (1e9,), group=s.group_at((x0 + x1) / 2, y0 + .5, (z0 + z1) / 2) if n not in ("hall_s", "keel", "pillar") else s.group({"hall_s": "front", "pillar": "ring", "keel": "ring"}[n]))
    def corner(m):                                          # the four corners of the hull, closed
        for q in ([(-30.5, -14.0), (-30.5, -14.254), (-30.377, -14.377), (-29.9, -13.9)], [(-22.377, -22.377), (-22.254, -22.5), (-21.99, -22.5), (-21.99, -22.0)]):
            for sx in (1, -1): p = [(x * sx, z) for x, z in q]; prism(m, p, BELLY, TOP, "car_board", top=False)
    s.one("car_wall_corners", corner, 0, -18, y=4, lm=6, group=s.group("lookout"))
def _uv(x, z, a, l): return 0, 0
def _shift(x, z, a): u, v = math.cos(a * D), -math.sin(a * D); return (x * u + z * v, 0, -x * v + z * u)          # so that the boards run on from one part of a wall to the next
def hull(s):
    """The skin that leans outward up to the edge of the roof, and the roof itself."""
    ys = sorted({y0 for _, y0 in LEAN} | {TOP}); out = lambda y: grown(HULL, [max(0.0, o * (y - y0) / (TOP - y0)) for o, y0 in LEAN]); ring = {y: out(y) for y in ys}
    for i, name in enumerate(("w", "nw", "n", "ne", "e")):
        def fn(m, i=i):
            for lo, hi in zip(ys, ys[1:]):
                if hi <= LEAN[i][1] + 1e-6: continue
                a, b, c, d = ring[lo][i], ring[lo][i + 1], ring[hi][i + 1], ring[hi][i]; m.quad((b[0], lo, b[1]), (a[0], lo, a[1]), (d[0], hi, d[1]), (c[0], hi, c[1]), "car_board")
            a, b = HULL[i], HULL[i + 1]; c, d = ring[TOP][i + 1], ring[TOP][i]; flat(m, [[a, b, c, d]], TOP, "car_smooth")
            if i in (0, 4): p = HULL[0] if i == 0 else HULL[5]; q = ring[TOP][0] if i == 0 else ring[TOP][5]; T = [(p[0], LEAN[i][1], p[1]), (p[0], TOP, p[1]), (q[0], TOP, q[1])]; m.faces(np.array([T if i == 4 else T[::-1]]), "car_board")          # the end that shows from the landing deck
        a, b = HULL[i], HULL[i + 1]; s.one("car_lean_" + name, fn, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, y=6, lm=4, group=s.group("landing") if i in (0, 4) else s.group("lookout"), flags=0)
    holes = layout.HATCHES; R = [(-30.5, 30.5, -14, 14.5), (-22, 22, -22.5, -14)]; tri = [[(-30.5, -14), (-22, -22.5), (-22, -14)], [(30.5, -14), (22, -14), (22, -22.5)]]
    s.one("car_roof", lambda m: flat(m, [corners(q) for q in cut(R, holes, C.minus)] + tri, TOP, "car_smooth"), 0, -4, y=TOP, lm=2, group=SKY)
    panels = [(x - COFFER[0] / 2, x + COFFER[0] / 2, z - COFFER[1] / 2, z + COFFER[1] / 2) for _, x, z in coffers]; below = cut([(-30, 0, -14, 14), (0, 30, -14, 14), (-22, 0, -22, -14), (0, 22, -22, -14)], holes + panels, C.minus)
    for k, sg in (("w", -1), ("e", 1)):
        def fn(m, sg=sg):
            flat(m, [corners(q) for q in below if (q[0] + q[1]) / 2 * sg > 0] + [[(sg * 30, -14), (sg * 22, -22), (sg * 22, -14)]], ROOF, "car_ceiling", up=False)
            for area, x, z in coffers:                      # the sunk box of a lamp
                if x * sg > 0 or (x == 0 and sg > 0):
                    a, b, h = COFFER[0] / 2, COFFER[1] / 2, ROOF + COFFER[2]; m.quad((x - a, ROOF, z - b), (x + a, ROOF, z - b), (x + a, h, z - b), (x - a, h, z - b), "car_ceiling"); m.quad((x + a, ROOF, z + b), (x - a, ROOF, z + b), (x - a, h, z + b), (x + a, h, z + b), "car_ceiling")
                    m.quad((x - a, ROOF, z + b), (x - a, ROOF, z - b), (x - a, h, z - b), (x - a, h, z + b), "car_ceiling"); m.quad((x + a, ROOF, z - b), (x + a, ROOF, z + b), (x + a, h, z + b), (x + a, h, z - b), "car_ceiling")
        s.one("car_ceiling_" + k, fn, sg * 15, -4, y=ROOF, lm=6, group=s.group("dispatch" if sg < 0 else "sorting"))
    def rims(m):                                            # the thick sides of the openings in the roof
        for x0, x1, z0, z1 in holes: upright(m, corners((x0, x1, z0, z1))[::-1], ROOF, TOP, "car_board", True)
    s.one("car_roof_rims", rims, 0, -4, y=8.6, lm=8, group=s.group("lookout"))
    for x in (-24.6, -16.4, -8.55, 8.55, 16.4, 24.6):       # beams under the ceiling
        l, z, w, y = (36.5, -4, .7, 7.2) if abs(x) < 9 else (36.5, -4, .55, 7.35) if abs(x) < 20 else (29, -.6, .55, 7.35); s.one(f"car_beam_{round(x) + 50}", lambda m, x=x, l=l, z=z, w=w, y=y: m.box(x - w / 2, x + w / 2, y, ROOF, z - l / 2, z + l / 2, "car_ceiling", skip="YzZ" if l > 30 else "YZ"), x, z, y=7.6, lm=6, group=s.group("dispatch" if x < 0 else "sorting"))
def parapets(s):
    """Low walls of concrete at the edge of the landing deck; the handrail on them is in kit_steel.py."""
    for i, (x0, z0, x1, z1, y) in enumerate(s.parapets):
        L = math.dist((x0, z0), (x1, z1)); a = heading(x0, z0, x1, z1); n = max(1, round(L / 9))
        for k in range(n): p, q = L * k / n, L * (k + 1) / n; u = ((p + q) / 2) / L; x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u; s.one(f"car_parapet_{i}_{k}", lambda m, x=x, z=z, l=q - p, a=a, e0=k == 0, e1=k == n - 1: _para(m, x, z, l, a, e0, e1), x, z, y=y, lm=8, group=s.group("landing"))
def _para(m, x, z, l, a, e0, e1):
    with m.at(x, 0, z, yaw=a): m.box(-l / 2 - .15 * e0, l / 2 + .15 * e1, -.3, .78, -.15, .15, "car_smooth", shift=_shift(x, z, a), skip="y" + ("" if e0 else "x") + ("" if e1 else "X"))
def anchor(s):
    """The two slabs that go through both decks, the drum with thirteen turns of the cable, the hook block, and the cable that goes down to the island."""
    A = C.ANCHOR; za, zb = A["z"]; x0, x1, y, z, r = A["drum"]; t = A["thick"]; g = s.group("lookout")
    for k, x in zip("we", A["slabs"]): s.one("car_anchor_slab_" + k, lambda m, x=x: m.box(x - t / 2, x + t / 2, A["y"][0], A["y"][1], za, zb, "car_board", bevel=.05, skip="Y"), x, z, y=0, lm=10, lods=FAR, group=g)
    def drum(m):
        k = 13; R = (x1 - x0) / k / 2
        with m.lod(0): [ringtube(m, x0 + (i + .5) * 2 * R, y, z, r - R, R * 1.04, "car_rope", 64, 8, axis="x", uv=(1, 1.5)) for i in range(k)]
        with m.lod(1): [ringtube(m, x0 + (i + .5) * 2 * R, y, z, r - R, R * 1.04, "car_rope", 36, 5, axis="x", uv=(1, 1.5)) for i in range(k)]
        m.tube((x0, y, z), (x1, y, z), r - R * 1.6, "car_steel", 40)
        for e, d in ((x0 - .02, 1), (x1 + .02, -1)): m.tube((e, y, z), (e + d * .10, y, z), r + .12, "car_steel", 48, caps="01")          # the cheeks
        m.box(x0 - .02, x1 + .02, 7.7, 8.5, z - .65, z + .65, "car_board", skip="xX")
        for e in (-1, 1): m.tube((e * 3.36, y, z), (e * 3.52, y, z), .55, "car_steel", 24, caps="01"); [m.tube((e * 3.52, y + .40 * math.sin(q), z + .40 * math.cos(q)), (e * 3.56, y + .40 * math.sin(q), z + .40 * math.cos(q)), .05, "car_steel", 6, caps="01") for q in np.arange(8) * math.tau / 8]          # bearings on the outside of the slabs
    s.one("car_anchor_drum", drum, 0, z, y=y, lm=0, lods=(18, 1e9), group=g)
    cx, cz, cr = A["cable"]
    def rope(m):
        for a, b in zip((y, -30, -120), (-30, -120, C.SEA)): m.tube((cx, b, cz), (cx, a, cz), cr * .85, "car_rope", 14 if a > -40 else 6, uvs=1.0)
    s.one("car_anchor_cable", rope, cx, cz, y=0, lm=0, group=g, flags=NO_SHADOW_BAKE)
    def block(m):                                           # the guide the cable runs through before it leaves the drum
        h = .475; m.box(-h, h, y - .15, y + .35, cz - .26, cz + .36, "car_steel", bevel=.03); [m.box(e * .33 - .06, e * .33 + .06, y - .02, y + .22, cz + .36, cz + .375, "car_orange", skip="z") for e in (-1, 1)]
        for e in (-1, 1): m.box(min(e * h, e * 2.66), max(e * h, e * 2.66), y + .02, y + .18, cz - .08, cz + .08, "car_steel")
    s.one("car_anchor_block", block, 0, cz, y=y, lm=0, lods=FAR, group=g)
    mx, mz, mr, m0, m1 = A["mast"]
    def mast(m):
        m.tube((mx, TOP - .1, mz), (mx, 17, mz), .36, "car_steel", 14, r1=.28); m.tube((mx, 17, mz), (mx, m1, mz), .16, "car_steel", 10, r1=.10); m.box(mx - .6, mx + .6, TOP, TOP + .5, mz - .6, mz + .6, "car_smooth", skip="y", bevel=.04)
        for q in range(3): a = q * math.tau / 3; m.tube((mx + 3.4 * math.cos(a), TOP, mz + 3.4 * math.sin(a)), (mx, 16.6, mz), .03, "car_steel", 5)
    s.one("car_mast", mast, mx, mz, y=TOP, lm=0, lods=FAR, group=SKY, flags=EXTERIOR)
BELLS = [(x, z, r, y0, y1) for k, x, z, r, y0, y1 in C.ROUND if k == "bell"]; SMALL = [(x, z, r, y0, y1) for k, x, z, r, y0, y1 in C.ROUND if k == "tray_bell"]
def bell(m, r, y0, y1, slits, n):
    """A bell of concrete, open below, full of hot air: smooth skin, a broad lip, upright slits through which one sees the fire. y counts from its lip."""
    h = y1 - y0; small = r < 2; skin = [(r, 0), (r, .4 if not small else .22), (r * .93, h - (1.2 if not small else .5)), (r * .90, h)]
    m.lathe(skin, "car_bell", n); m.lathe([(r - .45 if not small else r - .2, 0), (r, 0)], "car_bell", n); a = r - (.45 if not small else .2)          # the lip from below
    with m.lod(0):
        t = np.arange(n + 1) * math.tau / n
        for i in range(n): p, q = t[i], t[i + 1]; m.quad((a * math.cos(q), 0, a * math.sin(q)), (a * math.cos(p), 0, a * math.sin(p)), (a * math.cos(p), h - .3, a * math.sin(p)), (a * math.cos(q), h - .3, a * math.sin(q)), "car_bell")          # inside
def fire(m, r, y0, y1, slits, n):
    """What glows of a bell: the fire inside, the slits, a line around the lip. An own piece, so that it can turn dull red."""
    h = y1 - y0; small = r < 2
    k = r - (.5 if not small else .22); y = .9 if not small else .35; t = np.arange(n + 1) * math.tau / n; T = [[(0, y + (.7 if not small else .25), 0), (k * math.cos(p), y, k * math.sin(p)), (k * math.cos(q), y, k * math.sin(q))] for p, q in zip(t, t[1:])]; m.faces(np.array(T), "car_glow")
    lo, hi = (2.0, h - 2.4) if not small else (.75, h - .7)
    for i in range(slits):
        p = i * math.tau / slits; f = lambda yy: r + (r * .93 - r) * (yy - .4) / (h - 1.6) if not small else r + (r * .93 - r) * (yy - .22) / (h - .72); w = .085 if not small else .05
        with m.at(0, 0, 0, yaw=-math.degrees(p)): a, b = f(lo) + .012, f(hi) + .012; m.quad((a, lo, w), (a, lo, -w), (b, hi, -w), (b, hi, w), "car_glow")
    q = (.55, .75) if not small else (.30, .38); m.tube((0, q[0], 0), (0, q[1], 0), r + .012, "car_glow", n)
def bells(s):
    for kind, L, slits, n in (("bell", BELLS, 18, 48), ("tray_bell", SMALL, 10, 28)):
        x, z, r, y0, y1 = L[0]; s.mesh("car_" + kind, lambda m: bell(m, r, y0, y1, slits, n), lm=6 if kind == "bell" else 0, lods=(20, 1e9)); s.mesh(f"car_{kind}_fire", lambda m: fire(m, r, y0, y1, slits, n), lm=0)
        for i, (x, z, r, y0, y1) in enumerate(L): s.piece("car_" + kind, x, y0, z, yaw=i * 20, group=OUT, lm=6 if kind == "bell" else None); s.piece(f"car_{kind}_fire", x, y0, z, yaw=i * 20, group=OUT, flags=NO_SHADOW_BAKE)
# ---------------------------------------------------------------- cover
def slope(m, w, d, h, k, mat, bevel=.03):
    """A low wall that leans in towards the top: k = share of its depth there."""
    a, b = d / 2, d / 2 * k; x = w / 2; c = .06; y = h - bevel
    prof = [(a, 0), (b + (a - b) * bevel / h, y), (b - bevel, h), (-b + bevel, h), (-b - (a - b) * bevel / h, y), (-a, 0)]
    for (z0, y0), (z1, y1) in zip(prof, prof[1:]): m.quad((-x, y0, z0), (x, y0, z0), (x, y1, z1), (-x, y1, z1), mat)
    for e in (-1, 1): T = [[(e * x, prof[0][1], prof[0][0]), (e * x, prof[i][1], prof[i][0]), (e * x, prof[i + 1][1], prof[i + 1][0])] for i in range(1, 5)]; T = [t if e < 0 else t[::-1] for t in T]; m.faces(np.array(T), mat)
def cover_mesh(kind, side):
    w, d, h = C.KINDS[kind]
    def fn(m):
        if kind in ("barrier", "wall"): slope(m, w, d, h, .64, "car_smooth"); [m.box(e * w * .30 - .16, e * w * .30 + .16, 0, .09, -d / 2 - .004, d / 2 + .004, "car_steel", skip="y") for e in (-1, 1)]          # slots for the fork that carries them
        elif kind in ("block", "tower"): m.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, "car_smooth", bevel=.05, skip="y")
        elif kind == "fin":
            m.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, "car_board", bevel=.05, skip="yY"); [m.box(-w / 2 + .05, w / 2 - .05, 2.7, 2.95, e * d / 2 - (.004 if e > 0 else .004), e * d / 2 + .004, side, skip="z" if e > 0 else "Z") for e in (-1, 1)]
        else: m.box(-w / 2, w / 2, 0, h, -d / 2, d / 2, "car_board" if kind in ("blast", "buttress") else "car_smooth", bevel=.05, skip="y" if h < 7 else "yY")
    return fn
CONCRETE_COVER = ("barrier", "wall", "block", "tower", "slab", "fin", "blast", "buttress")
def cover(s):
    for y, Q in C.COVER.items():
        for kind, x, z, a in Q:
            if kind not in CONCRETE_COVER: continue
            side = "car_green" if x < 0 else "car_orange"; n = "car_cover_" + kind + (("_g" if x < 0 else "_o") if kind == "fin" else ""); s.mesh(n, cover_mesh(kind, side), lm=10, lods=(16, 1e9), dirt=.25); s.piece(n, x, y, z, yaw=a)
def everything(s): decks(s); ribs(s); walls(s); hull(s); parapets(s); anchor(s); bells(s); cover(s)
