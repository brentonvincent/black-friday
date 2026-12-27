"""What one sees of the second level: walkways of steel with everything that holds them up, stairs, handrails, ladders, the security office above the entrance, the loft with last year's decorations, the gallery in the dock.
The plan with all numbers is in upper.py, furniture and goods are modelled in upper_parts.py, their pictures come from upper_tex.py. Nothing here has collision of its own.
How the steel is made: a walkway is a row of equal sections (walk()), so that far ones drop to a simpler model and hidden ones are not drawn at all. Handrails are cut into pieces for the same reason. Rods hang from the joists of the roof, never from the air."""
import math
import numpy as np
from kit import *
from store import *
import upper as U
import upper_parts as Q

BEAM, RAIL, BOLT, BLACK, H = "arch_beam", "arch_rail", "metal_galv", "plastic_black", .22            # H: height of the long beams
NEAR = (11, 1e9)                                            # small parts end where they are thinner than a pixel. Counted from the skin of the ball around a piece, not from its middle
def span(a, b, step): n = max(1, int(math.ceil((b - a) / step - 1e-6))); return [a + (b - a) * i / n for i in range(n + 1)]
def sheet(m, x0, x1, z0, z1, y, mat, along="z", up=True):
    """Level sheet with its texture in meters; the bearing bars run across the way (along = the way one walks)."""
    k = 1.0; uv = [(x0 * k, z1 * k), (x1 * k, z1 * k), (x1 * k, z0 * k), (x0 * k, z0 * k)]
    if along == "x": uv = [(v, u) for u, v in uv]
    q = ((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)); m.quad(*(q if up else q[::-1]), mat, uv if up else uv[::-1])
def hexbolt(m, p, d, r=.011, h=.009): p, d = np.array(p, float), np.array(d, float); m.tube(p, p + d * .0025, r * 1.55, BOLT, 8, caps="1"); m.tube(p + d * .0025, p + d * h, r, BOLT, 6, caps="1", smooth=False)

# ---------------------------------------------------------------- walkways
def walk(m, L, W, kind):
    """One section along local X, its middle at the origin, the floor at y = 0: two channels, cross members, grating in panels with clips, bolts."""
    for s in (-1, 1):
        o = s * (W / 2 - .005); a, b = sorted((o, o - s * .065)); m.box(-L / 2, L / 2, -H, -.004, o - .005, o + .005, BEAM, skip="xX"); m.box(-L / 2, L / 2, -.016, -.006, a, b, BEAM, skip="xX"); m.box(-L / 2, L / 2, -H, -H + .010, a, b, BEAM, skip="xX")
    X = span(-L / 2, L / 2, 1.25); X = [(p + q) / 2 for p, q in zip(X, X[1:])]; w = W / 2 - .010
    for x in X:
        m.box(x - .004, x + .004, -.135, -.034, -w, w, BEAM, skip="zZ"); m.box(x - .030, x + .030, -.042, -.034, -w, w, BEAM, skip="zZ"); m.box(x - .030, x + .030, -.135, -.127, -w, w, BEAM, skip="zZ")
        with m.lod(0):
            for s in (-1, 1): m.box(x + .004, x + .010, -.130, -.045, s * w - (.07 if s > 0 else 0), s * w + (.07 if s < 0 else 0), BEAM, skip="x"); [hexbolt(m, (x + dx, y, s * W / 2), (0, 0, s)) for dx in (-.03, .03) for y in (-.065, -.11)]
    if kind == U.GRATE:
        sheet(m, -L / 2, L / 2, -W / 2 + .012, W / 2 - .012, -.003, "arch_grating", "x")
        for k, (step, h) in enumerate(((.03125, .027), (.0625, .054), (.125, .108))):      # the bearing bars stand upright: looking along the way the floor closes, looking down it is open. Far away fewer and taller ones close it at the same angle, so nothing is ever finer than a pixel
            with m.lod(k): n = int(L / step) + 1; X_ = np.arange(-n // 2, n // 2 + 1) * step + step / 2; X_ = X_[abs(X_) < L / 2 - .005]; a = np.array([[(x, -.004, -w), (x, -.004, w), (x, -.003 - h, w), (x, -.003 - h, -w)] for x in X_]); b = np.broadcast_to(np.array([(.6, .8, 0), (.6, .8, 0), (.55, -.835, 0), (.55, -.835, 0)]), a.shape); m.faces(np.concatenate([a, a[:, ::-1]]), "arch_grate_bar", None, np.concatenate([b, b * (-1, 1, 1)]), (1, .15, 0))          # their upper edge takes the light of the lamps, their lower one the glow of the floor
        with m.lod(0):
            for x in span(-L / 2, L / 2, L / 2 + .01)[:-1]: m.box(x - .004, x + .004, -.032, .0005, -w, w, "metal_galv", skip="zZy")       # the edge of a panel
            for x in X: [m.box(x - .022, x + .022, -.003, .0035, z - .030, z + .030, "metal_galv", skip="y") or m.tube((x, .0035, z), (x, .0075, z), .007, "metal_dark", 6, caps="1") for z in (-W / 2 + .16, W / 2 - .16)]          # clips that hold it down
    else: m.box(-L / 2, L / 2, -.03, 0, -W / 2, W / 2, "arch_plate", skip="xX")
def rod(m, top, clamp):
    """Threaded rod from the flange of the beam (y = 0 is the floor) to a joist or to a cross channel: nut and plate below, turnbuckle at eye height, clamp on top."""
    m.tube((0, -.05, 0), (0, top, 0), .009, "metal_galv", 6)
    with m.lod(0):
        m.box(-.03, .03, -.024, -.016, -.03, .03, BOLT); m.tube((0, -.040, 0), (0, -.024, 0), .017, BOLT, 6, smooth=False, caps="0"); m.tube((0, -.004, 0), (0, .012, 0), .017, BOLT, 6, smooth=False, caps="1")
        [m.box(s * .013 - .004, s * .013 + .004, 1.62, 1.80, -.009, .009, BOLT) for s in (-1, 1)]; [m.tube((0, y, 0), (0, y + .024, 0), .017, BOLT, 6, smooth=False, caps="01") for y in (1.60, 1.796)]
        if clamp: m.box(-.055, .055, top - .02, top + .012, -.035, .035, BOLT, bevel=.003); [m.box(s * .050 - .008, s * .050 + .008, top, top + .062, -.022, .022, BOLT) for s in (-1, 1)]; hexbolt(m, (.058, top + .03, 0), (1, 0, 0))
        else: m.tube((0, top - .018, 0), (0, top - .002, 0), .017, BOLT, 6, smooth=False, caps="0"); m.box(-.026, .026, top - .002, top + .003, -.026, .026, BOLT)
def trapeze(m, L, joists):
    """Slotted channel across the lower chords of the joists, a clamp at each; the rods hang from it. Its underside is y = 0, the chords begin at .045."""
    m.box(-L / 2, L / 2, 0, .041, -.0205, .0205, "metal_galv")
    with m.lod(0): [(m.box(x - .065, x + .065, .041, .047, -.03, .03, BOLT), [m.box(x + s * .062 - .007, x + s * .062 + .007, .0, .098, -.024, .024, BOLT) for s in (-1, 1)], [hexbolt(m, (x + s * .062, 0, 0), (0, -1, 0)) for s in (-1, 1)]) for x in joists]
def tray(m, L, seed=0):
    """Cable tray along a walkway: two rails, rungs, a handful of cables that do not lie quite straight. Origin: middle of its bottom."""
    for z in (-.10, .10): m.box(-L / 2, L / 2, 0, .05, z - .002, z + .002, "metal_galv", skip="xX")
    r = np.random.default_rng(seed)
    with m.lod(0): [m.box(x - .014, x + .014, .002, .006, -.1, .1, "metal_galv", skip="zZ") for x in span(-L / 2 + .15, L / 2 - .15, .30)]
    with m.lod(1): m.quad((-L / 2, .006, .1), (L / 2, .006, .1), (L / 2, .006, -.1), (-L / 2, .006, -.1), "metal_dark"); m.quad((-L / 2, .004, -.1), (L / 2, .004, -.1), (L / 2, .004, .1), (-L / 2, .004, .1), "metal_dark")
    with m.lod(0):
        for z, rad, c in ((-.07, .012, "rubber"), (-.038, .009, "arch_orange"), (-.005, .014, "rubber"), (.034, .008, "arch_trim"), (.066, .011, "rubber")): t = np.linspace(-L / 2, L / 2, 6); m.pipe([(x, .006 + rad, z + (r.uniform(-.012, .012) if 0 < i < 5 else 0)) for i, x in enumerate(t)], rad, c, 6)
def bracket(m, reach, drop):
    """Wall bracket under a gallery: back plate with four bolts, arm, brace. The wall is z = 0, the arm's top y = 0."""
    m.box(-.06, .06, -drop - .06, 0, 0, .012, BEAM); m.box(-.035, .035, -.07, 0, .012, reach, BEAM); m.bar((0, -drop + .03, .012), (0, -.05, reach - .12), .06, .05, BEAM)
    with m.lod(0): [hexbolt(m, (x, y, .012), (0, 0, 1), .013, .012) for x in (-.038, .038) for y in (-drop - .02, -drop + .10, -.10)]; m.box(-.004, .004, -.19, -.07, .012, .13, BEAM)
def decks(A):
    s = A.s; done = {}
    def put(n, fn, lods, x, y, z, yaw=0): A.mesh(n, fn, lods, lm=0); A.put(n, x, y, z, yaw=yaw)
    for n, (x0, x1, z0, z1, y, kind) in U.DECKS.items():
        if n == "office": continue
        ew = x1 - x0 >= z1 - z0; a, b, W = (x0, x1, z1 - z0) if ew else (z0, z1, x1 - x0); k = max(1, round((b - a) / 5.6)); L = (b - a) / k; key = f"arch_walk_{'p' if kind == U.PLATE else 'g'}{round(L * 100)}x{round(W * 100)}"; mid = (z0 + z1) / 2 if ew else (x0 + x1) / 2
        A.mesh(key, lambda m, L=L, W=W, kind=kind: walk(m, L, W, kind), (6, 16, 1e9) if kind == U.GRATE else NEAR, lm=0)
        for i in range(k): c = a + L * (i + .5); A.put(key, *((c, y, mid) if ew else (mid, y, c)), yaw=0 if ew else 90)
        if n in ("cross", "west", "east", "link_a", "link_b", "dock"):          # cable trays run along the long ones, on the side away from the stairs
            t = f"arch_walk_tray{round(L * 100)}"; A.mesh(t, lambda m, L=L: tray(m, L, 3), NEAR, lm=0); side = {"cross": z0 - .13, "west": x1 + .13, "east": x0 - .13, "link_a": z0 - .13, "link_b": x0 - .13, "dock": z1 - .52}[n]; h = y - H - (.0 if n == "dock" else .02)          # in the dock it lies on the wall brackets
            for i in range(k):
                c = a + L * (i + .5)
                A.put(t, *((c, h, side) if ew else (side, h, c)), yaw=0 if ew else 90)
    # what carries them: rods to the joists of the hall (every 2 m at odd x, lower chord at 7.71), cross channels where the walkway runs along the joists
    A.mesh("arch_walk_rod_j", lambda m: rod(m, 7.71 - U.HALL, True), (14, 1e9), lm=0); A.mesh("arch_walk_rod_t", lambda m: rod(m, 7.667 - U.HALL, False), (14, 1e9), lm=0); A.mesh("arch_walk_rod_d", lambda m: rod(m, 4.89 - U.DOCK_UP, True), (14, 1e9), lm=0)
    A.mesh("arch_walk_trapeze", lambda m: trapeze(m, 4.3, (-2, 0, 2)), (14, 1e9), lm=0); A.mesh("arch_walk_trapeze_s", lambda m: trapeze(m, 2.4, (-1, 1)), (14, 1e9), lm=0); i_ = .038
    for x in range(-17, 18, 4): [A.put("arch_walk_rod_j", x, U.HALL, z) for z in (9.8 + i_, 11.4 - i_)]
    for x in (21, 25, 29): [A.put("arch_walk_rod_j", x, U.HALL, z) for z in (9.8 + i_, 11.4 - i_)]
    for n, m_, x0, x1, zs in (("west", -19, -19.9, -18.3, (-29.6, -26, -21.6, -17.6, -14.2, -9.6, -5.6, -.6, 4.4, 9.6)), ("east", 19, 18.7, 20.3, (-29.6, -26, -21.6, -17.6, -14.2, -9.6, -5.6, -2.6, 2.4, 9.6)), ("link_b", 31, 30.4, 32, (12.6, 16.6, 20.8)), ("loft_landing", 31, 30.4, 32, (27.6,))):
        for z in zs: A.put("arch_walk_trapeze", m_, 7.665, z); [A.put("arch_walk_rod_t", x, U.HALL, z) for x in (x0 + i_, x1 - i_)]
    for z in (12.6, 16.4, 20.2, 26.6): A.put("arch_walk_trapeze_s", 0, 7.665, z); [A.put("arch_walk_rod_t", x, U.HALL, z) for x in (-.8 + i_, .8 - i_)]
    for k in range(0, 21, 2): x = -19.4 + 2.04 * k; (-20 < x < 22 and abs(x - 15.6) > .4 and min(abs(x + 19.25), abs(x - 21.25)) > .8) and A.put("arch_walk_rod_d", x, U.DOCK_UP, -34.1 + i_)
    A.mesh("arch_walk_bracket", lambda m: bracket(m, 1.05, .62), (16, 1e9), lm=0)
    for x in np.arange(-18.4, 22, 4.08):
        if not any(abs(x - q[0]) < q[1] / 2 + .2 for q in ((-16.4, 3.2), (15.4, 3.2))): A.put("arch_walk_bracket", x, U.DOCK_UP - H, -32.3, yaw=180)
    # stubs to the columns beside them, cleats where one floor meets another or a wall
    def stub(L):
        def f(m):
            m.box(-L / 2, L / 2, -.19, -.03, -.004, .004, BEAM); [m.box(-L / 2, L / 2, y, y + .009, -.05, .05, BEAM) for y in (-.19, -.039)]; [m.box(e - .006, e + .006, -.25, .01, -.09, .09, BEAM) for e in (-L / 2 + .006, L / 2 - .006)]
            with m.lod(0): [hexbolt(m, (e * (L / 2 - .012), y, z), (-e, 0, 0), .012) for e in (-1, 1) for y in (-.215, -.015) for z in (-.065, .065)]
        return f
    for n, x0, x1 in (("w", -18.3, -18.17), ("e", 18.17, 18.7)):
        A.mesh("arch_walk_stub_" + n, stub(x1 - x0), (14, 1e9), lm=0)
        for z in (-24, -8, 8): A.put("arch_walk_stub_" + n, (x0 + x1) / 2, U.HALL, z)
    def cleat(m): m.box(0, .10, -.19, -.03, -.004, .004, BEAM); m.box(0, .008, -.19, -.03, 0, .09, BEAM); [hexbolt(m, (.055, y, -.004), (0, 0, -1)) for y in (-.14, -.08)]; [hexbolt(m, (.008, y, .05), (1, 0, 0)) for y in (-.14, -.08)]
    A.mesh("arch_walk_cleat", cleat, (10, 1e9), lm=0)
    for x, z, a in ((-18.3, 9.81, 0), (18.7, 9.81, 180), (-18.3, 11.39, 0), (18.7, 11.39, 180), (20.3, 9.81, 0), (20.3, 11.39, 0), (-.79, 11.4, -90), (.79, 11.4, -90), (-19.89, -32, -90), (-18.31, -32, -90), (18.71, -32, -90), (20.29, -32, -90)): A.put("arch_walk_cleat", x, U.HALL, z, yaw=a)
    def ties(m):                                            # the landing of the office hangs from its wall
        for z in (30.52, 31.88): m.tube((9.215, 5.40, z), (9.96, 3.17, z), .011, "metal_galv", 7); m.box(9.20, 9.212, 5.30, 5.50, z - .05, z + .05, BEAM); [hexbolt(m, (9.212, y, z), (1, 0, 0), .012) for y in (5.33, 5.47)]
    A.one("arch_walk_ties", ties, 9.6, 31.2, lods=(16, 1e9), lm=0)

# ---------------------------------------------------------------- handrails
def rails(A):
    """Tubes in cast fittings: posts bolted to the side of the beam, knee rail, toe board. Where two edges meet there is one post, and a ball closes the corner."""
    R = A.s.rails_up; ends = {}; k = 0
    for i, (x0, z0, x1, z1, y) in enumerate(R):
        for e, p in enumerate(((x0, z0), (x1, z1))):
            q = next((c for c in ends if math.hypot(c[0] - p[0], c[1] - p[1]) < .15 and abs(c[2] - y) < .1), None); ends.setdefault(q or (*p, y), []).append((i, e))
    corner = {}                                             # (rail, end) -> corner point, and does this rail draw the post there
    for c, L in ends.items():
        for n, q in enumerate(L): corner[q] = (c, n == 0, len(L) > 1)
    for i, (x0, z0, x1, z1, y) in enumerate(R):
        L = math.hypot(x1 - x0, z1 - z0)
        if L < .12: continue
        d = ((x1 - x0) / L, (z1 - z0) / L); (c0, own0, join0), (c1, own1, join1) = corner[(i, 0)], corner[(i, 1)]; along = lambda c: (c[0] - x0) * d[0] + (c[1] - z0) * d[1]; t0, t1 = (along(c0) if join0 else .02), (along(c1) if join1 else L - .02); n = max(1, round((t1 - t0) / 5.4)); P = span(t0, t1, 1.5); out = U_out(x0, z0, x1, z1, y)
        for j in range(n):
            a, b = t0 + (t1 - t0) * j / n, t0 + (t1 - t0) * (j + 1) / n; posts = [t for t in P if a - 1e-6 <= t < b - 1e-6 or (j == n - 1 and abs(t - t1) < 1e-6)]
            if join0 and not own0 and j == 0: posts = [t for t in posts if abs(t - t0) > 1e-6]
            if join1 and not own1 and j == n - 1: posts = [t for t in posts if abs(t - t1) > 1e-6]
            m_ = (a + b) / 2; A.one(f"arch_rail_up_{k}", lambda m, q=(x0, z0, d, y, a, b, posts, (j == 0, j == n - 1), out): rail(m, *q), x0 + d[0] * m_, z0 + d[1] * m_, lods=NEAR, lm=0); k += 1
    return k
def U_out(x0, z0, x1, z1, y):
    """Which side of an edge is the open one: +1 or -1 along (dz, -dx)."""
    mx, mz = (x0 + x1) / 2, (z0 + z1) / 2; L = math.hypot(x1 - x0, z1 - z0); nx, nz = (z1 - z0) / L, -(x1 - x0) / L; F = [(a, b, c, d) for a, b, c, d, h, _ in U.DECKS.values() if abs(h - y) < .3] + [U.LOFT] * (y > 3); on = lambda x, z: any(a <= x <= b and c <= z <= d for a, b, c, d in F); hx0, hx1, hz0, hz1 = U.HATCH; hole = lambda x, z: hx0 < x < hx1 and hz0 < z < hz1
    return 1 if (not on(mx + nx * .1, mz + nz * .1) or hole(mx + nx * .1, mz + nz * .1)) else -1
def rail(m, x0, z0, d, y, a, b, posts, last, out):
    at = lambda t, h, o=0.0: (x0 + d[0] * t + d[1] * o * out, y + h, z0 + d[1] * t - d[0] * o * out); up = (0, 1, 0); D3 = np.array((d[0], 0, d[1])); N = np.array((d[1] * out, 0, -d[0] * out))
    for h, r in ((1.05, .0212), (.56, .0168)):
        with m.lod(0): m.tube(at(a, h), at(b, h), r, RAIL, 10)
        with m.lod(1): m.tube(at(a, h), at(b, h), r, RAIL, 6)
        [m.sphere_at(at(t, h), r * 1.12, RAIL) for t, q in ((a, last[0]), (b, last[1])) if q]
    m.bar(at(a, .056, -.004), at(b, .056, -.004), .005, .10, RAIL)                                 # toe board
    for t in posts:
        with m.lod(0):
            m.tube(at(t, -.17), at(t, 1.03), .0190, RAIL, 9); m.bar(at(t - .055, -.10, .006), at(t + .055, -.10, .006), .010, .16, RAIL, ends=True); [hexbolt(m, at(t + q, -.145, .011), N, .010) for q in (-.036, .036)]; [hexbolt(m, at(t + q, -.055, .011), N, .010) for q in (-.036, .036)]
            for h, r in ((1.05, .0212), (.56, .0168)): e0, e1 = max(a, t - .035) if last[0] else t - .035, min(b, t + .035) if last[1] else t + .035; m.tube(at(e0, h), at(e1, h), r + .006, "metal_galv", 10, caps="01"); m.tube(at(t, h - .055), at(t, h - .012), .0255, "metal_galv", 9, caps="0"); (h < 1) and m.tube(at(t, h + .012), at(t, h + .045), .0255, "metal_galv", 9, caps="1"); m.tube(at(t, h - .034, .024), at(t, h - .034, .030), .005, "metal_dark", 6, caps="1")
        with m.lod(1): m.tube(at(t, -.17), at(t, 1.04), .0190, RAIL, 5)
def sphere_at(m, p, r, mat):
    with m.at(*p): m.sphere(r, mat, 8)
Mesh.sphere_at = sphere_at

# ---------------------------------------------------------------- stairs and ladders
def stairs(m, q, base):
    """Stringers bolted to the walkway and to the slab, checkered steps with a yellow nose, sloping handrails, wire mesh in front of the low corner below."""
    x, z, dx, dz, w, top = q; st = U.steps(q); n = len(st) + 1; up = top / n; sx, sz = abs(dz), abs(dx)      # s: across the stairs
    P = lambda t, h, o: (x + dx * t + sx * o, h, z + dz * t + sz * o); L = len(st) * U.RUN; slope = up / U.RUN; line = lambda t: top - up - (t - U.RUN) * slope if t > 0 else top; F, S = np.array((dx, 0, dz), float), np.array((sx, 0, sz), float)
    for o in (-w / 2, w / 2):
        k = math.copysign(1, o); a, b = P(-.04, top - .02, o), P(L, max(up * .5 - .02, .02), o); m.bar(a, b, .010, .27, BEAM, ends=True); [m.bar(P(-.04, top - .02 + e, o - k * .02), P(L, max(up * .5 - .02, .02) + e, o - k * .02), .045, .010, BEAM) for e in (-.13, .13)]
        g = P(L - .16, .006, o); m.box(g[0] - (.13 if dx else .07), g[0] + (.13 if dx else .07), 0, .012, g[2] - (.13 if dz else .07), g[2] + (.13 if dz else .07), BEAM, skip="y")                                                      # foot plate
        with m.lod(0): [hexbolt(m, P(L - .16 + e, .012, o + f), (0, 1, 0), .013, .014) for e in (-.09, .09) for f in (-.045, .045)]; [hexbolt(m, P(.06 + .055 * i, top - .10 - .055 * i * slope - .03 * j, o + k * .005), S * k, .012) for i in range(2) for j in (0, 2)]; [hexbolt(m, P(U.RUN * (i + .5) - .06 + e, top - (i + 1) * up - .020, o + k * .005), S * k, .007, .006) for i in range(len(st)) for e in (0, .11)]
    for x0, x1, z0, z1, y in st:
        m.box(x0, x1, y - .035, y - .002, z0, z1, "arch_plate"); e = (max if (dx or dz) > 0 else min)
        if dx: e = e(x0, x1); m.box(min(e, e - dx * .045), max(e, e - dx * .045), y - .036, y + .001, z0, z1, RAIL)
        else: e = e(z0, z1); m.box(x0, x1, y - .036, y + .001, min(e, e - dz * .045), max(e, e - dz * .045), RAIL)
    for o in (-w / 2, w / 2):
        for h, r in ((.95, .0212), (.50, .0168)):
            pts = [P(-.02, top + (1.05 if h > .9 else .56), o), P(.18, top + h - .02, o), P(L - .08, up + h, o)]
            with m.lod(0): m.pipe(pts, r, RAIL, 10)
            with m.lod(1): m.pipe(pts, r, RAIL, 6)
        m.pipe([P(L - .08, up + .95, o), P(L + .02, up + .90, o), P(L + .04, up + .72, o), P(L + .02, up + .53, o), P(L - .08, up + .50, o)], .0190, RAIL, 8)          # its end comes back in a loop: nothing to catch a sleeve
        for t in span(.3, L - .1, 1.25):
            m.tube(P(t, line(t) - .06, o), P(t, line(t) + .95 + (up if t < .3 else 0), o), .0180, RAIL, 8)
            with m.lod(0): [m.tube(P(t, line(t) + h - .045, o), P(t, line(t) + h - .010, o), .0250, "metal_galv", 8, caps="0") for h in (.95 - .5 * up, .50 - .5 * up)]
    t1 = next((i * U.RUN for i, s_ in enumerate(st) if s_[4] - .05 < U.CAGE), 0); h1 = line(t1) - .16; t0 = L - .12
    for o in (-w / 2 + .01, w / 2 - .01):
        a, b, c = P(t1, .02, o), P(t0, .02, o), P(t1, h1, o); m.faces(np.array([[a, b, c]], float), "arch_chainlink", np.array([[(0, 0), (t0 - t1, 0), (0, h1)]], float)); m.tube(a, c, .020, "metal_galv", 7); m.tube(a, b, .016, "metal_galv", 7); m.tube(P((t0 + t1) / 2, 0, o), P((t0 + t1) / 2, h1 / 2, o), .014, "metal_galv", 6)
    a, b = P(t1, 0, -w / 2 + .01), P(t1, 0, w / 2 - .01); m.quad(a, b, (b[0], h1, b[2]), (a[0], h1, a[2]), "arch_chainlink", [(0, 0), (w, 0), (w, h1), (0, h1)]); m.tube((a[0], h1, a[2]), (b[0], h1, b[2]), .018, "metal_galv", 7); m.tube((a[0], .02, a[2]), (b[0], .02, b[2]), .016, "metal_galv", 7)
    with m.at((a[0] + b[0]) / 2 + dx * .022, h1 + .055, (a[2] + b[2]) / 2 + dz * .022, yaw=math.degrees(math.atan2(-dx, -dz))): Q.paper(m, "mind_head", 0, 0, .046, .52, back=.004)
    # employees only: a plate on the post at the foot, for whoever comes up, and the chain that should hang across
    f = P(L - .10, 0, -w / 2); yaw = math.degrees(math.atan2(dx, dz)); m.tube(P(L - .35, up + .3, -w / 2 - .03), P(L - .35, 1.86, -w / 2 - .03), .0165, RAIL, 8, caps="1")
    with m.at(*P(L - .325, 1.66, -w / 2 - .03), yaw=yaw): m.sign("employees_only", 0, 0, .008, h=.24, depth=.006); base and Q.paper(m, base, 0, -.215, .008, .20, back=.006)
    r = P(L - .05, up + .84, w / 2); e = P(L - .02, .22, w / 2 + .10); m.pipe([r, P(L + .03, .62, w / 2 + .03), e, P(L + .30, .012, w / 2 + .16), P(L + .62, .008, w / 2 + .02)], .007, "metal_galv", 5, caps="1")
def ladder(m, n, x, z, yaw, h):
    """Flat rails, round rungs 30 cm apart, foot plates, brackets to the edge it leads to; the rails go on for 1.1 m above the floor so that one can step off. One chain that nobody hooks in."""
    f = (-math.sin(yaw * D), -math.cos(yaw * D)); r = (-f[1], f[0]); P = lambda o, y, k=0.0: (x + r[0] * o + f[0] * k, y, z + r[1] * o + f[1] * k); R3, F3 = np.array((r[0], 0, r[1])), np.array((f[0], 0, f[1])); gap = .30 if n == "stock_room" else .12
    for o in (-.25, .25):
        s = math.copysign(1, o); m.bar(P(o, 0), P(o, h + .1), .055, .012, RAIL, up=(r[0], 0, r[1])); m.pipe([P(o, h + .1), P(o * 1.25, h + .35), P(o * 1.25, h + 1.0), P(o * 1.25, h + 1.12, .10), P(o * 1.25, h + 1.12, .30)], .019, RAIL, 9, caps="01")
        a, b = P(o - .05, 0, -.05), P(o + .05, 0, .05); m.box(min(a[0], b[0]), max(a[0], b[0]), 0, .010, min(a[2], b[2]), max(a[2], b[2]), BEAM, skip="y")
        if n != "stock_room": m.bar(P(o, h - .11), P(o, h - .11, gap), .010, .07, BEAM, ends=True)
        with m.lod(0):
            [hexbolt(m, P(o + s * .032, .010, e), (0, 1, 0), .010) for e in (-.03, .03)]
            for i in range(1, int(h / .30) + 1): m.tube(P(o + s * .006, i * .30), P(o + s * .011, i * .30), .021, BEAM, 8, caps="1" if s > 0 else "1")          # weld around the end of a rung
            n != "stock_room" and [hexbolt(m, P(o + s * .005, h - .11, e), R3 * s, .010) for e in (.03, gap - .03)]
    for i in range(1, int(h / .30) + 1): m.tube(P(-.25, i * .30), P(.25, i * .30), .0145, "metal_galv", 8)
    if n == "stock_room":                                   # it stands in the opening: arms from its rails to both sides of the shaft
        for o in (-.25, .25):
            for e in (-.10, -.24): m.bar(P(o, h + e), P(math.copysign(.50, o), h + e), .040, .008, BEAM, ends=True); hexbolt(m, P(o, h + e, -.008), -F3, .010)
        return
    c = P(-.3125, h + .92, .02); Q.cable(m, c, P(-.30, h + .10, .05), -.03, .006, "metal_galv", 5)
    with m.at(*P(.44, h + .78, -.02), yaw=yaw + 180): Q.paper(m, "ladder", 0, 0, .03, back=.004)          # on the handrail beside the opening, for whoever comes from below
    with m.at(*P(-.62, h + .80, .02), yaw=yaw): Q.paper(m, "keep_gate", 0, 0, .03, .34, back=.004)

def tarp(m):
    with m.at(0, 0, .51): Q.tarp(m, 1.46, .92, 1.12, .74, 3)
def paint(A, name, L, x, z):
    """Messages, stencils, stains: (print, x, y, z, yaw or "floor", width, turn). One mesh for a room."""
    def f(m):
        for n, px, py, pz, a, w, turn in L:
            if a == "floor": Q.cutflat(m, n, px, py + .004, pz, w, turn)
            else:
                with m.at(px, py, pz, yaw=a): Q.cut(m, n, 0, 0, .005, w, roll=turn)
    A.one(name, f, x, z, lods=(1e9,), lm=0, flags=NO_SHADOW_BAKE)
# ---------------------------------------------------------------- office
def office(A):
    """The security office: panel walls with a window front to the hall. What stands in the way is drawn exactly where the plan has it."""
    O = U.OFFICE; X, z0, z1, top, t = (O[k] for k in ("x", "z0", "z1", "top", "t")); y = U.HALL; walls = [c for c in A.s.colliders if c["tag"] == "office"]
    def shell(m):
        for c in walls: (a, b, e), (i, j, k) = c["c"], c["h"]; m.box(a - i, a + i, b - j, b + j, e - k, e + k, "arch_drywall")
        a, b = -X - .012, X + .012; m.box(a, b, y - .24, y - .02, z0 - .012, z0 + .10, "arch_green", skip="y"); m.box(a, b, top - .22, top + .02, z0 - .015, z0 + .10, "arch_green"); m.box(a, b, top - .26, top - .22, z0 - .016, z0 + .10, "arch_orange")
        for a, b in O["front"]:                             # window frames
            lo, hi = y + O["sill"], y + O["head"]
            for q in span(a, b, 1.46): m.box(q - .025, q + .025, lo, hi, z0 - .005, z0 + t + .005, "arch_alu", skip="yY")
            for q in (lo, hi - .04): m.box(a, b, q, q + .04, z0 - .005, z0 + t + .005, "arch_alu", skip="xX")
            m.box(a - .04, b + .04, lo - .03, lo, z0 - .05, z0 + t + .10, "arch_alu"); m.box(a - .03, b + .03, y + .10, lo - .10, z0 - .012, z0, "arch_facade_green", skip="Z", bevel=.004)
        for a, b, c, d in ((-O["door"] / 2, O["door"] / 2, z0, "front"), (O["side_w"][0], O["side_w"][1], -X, "side"), (O["side_e"][0], O["side_e"][1], X - t, "side")):
            for q in (a, b):                                # door frames
                if d == "front": m.box(q - .03, q + .03, y, y + O["head"], c - .02, c + t + .02, "metal_dark")
                else: m.box(c - .02, c + t + .02, y, y + O["head"], q - .03, q + .03, "metal_dark")
            if d == "front": m.box(a, b, y + O["head"] - .05, y + O["head"], c - .02, c + t + .02, "metal_dark"); m.box(a, b, y, y + .012, c - .03, c + t + .03, "arch_alu", skip="y")
            else: m.box(c - .02, c + t + .02, y + O["head"] - .05, y + O["head"], a, b, "metal_dark"); m.box(c - .03, c + t + .03, y, y + .012, a, b, "arch_alu", skip="y")
        # inside: skirting, a rail where the chairs hit the wall, vinyl floor, hung ceiling
        i0, i1, k0 = -X + t, X - t, z0 + t
        for a, b in ((i0, -O["door"] / 2 - .03), (O["door"] / 2 + .03, i1)): m.box(a, b, y, y + .09, k0, k0 + .012, BLACK, skip="yz"); m.box(a, b, y + .82, y + .92, k0, k0 + .016, "arch_laminate", skip="z", bevel=.003)
        for x, s, (a, b) in ((i0, 1, O["side_w"]), (i1, -1, O["side_e"])):
            for c, d in ((k0, a - .03), (b + .03, z1)): m.box(x, x + s * .012, y, y + .09, c, d, BLACK, skip="y"); m.box(x, x + s * .016, y + .82, y + .92, c, d, "arch_laminate", bevel=.003)
        sheet(m, i0, i1, k0, z1, y + .004, "arch_up_vct"); m.box(-X - .03, X + .03, top, top + .1, z0 - .03, z1, "arch_deck")
    A.one("arch_upper_office", shell, 0, 29.8, lm=14)
    A.one("arch_upper_ceiling", lambda m: Q.hung_ceiling(m, -X + t, X - t, z0 + t, z1, top - .10, ((5, 5), (6, 5), (17, 1), (24, 4))), 0, 29.8, lm=8)
    from arch_out import panes
    cells = [(a, b, y + O["sill"] + .04, y + O["head"] - .04) for a, b, _ in U.panes()]; A.one("arch_upper_glass", lambda m: panes(m, z0 + t / 2 + .005, cells, broken=[i for i, q in enumerate(U.panes()) if q[2]]), 0, z0, lm=0, flags=NO_SHADOW_BAKE)
    P = lambda n, fn, x, y_, z, a=0, g=None, lods=(9, 1e9), **kw: (A.mesh("arch_up_" + n, fn, lods, lm=0), A.put("arch_up_" + n, x, y + y_, z, yaw=a, group=g, **kw))
    F = dict(arch_up_console=Q.console, arch_up_dvr=Q.dvr, arch_up_cabinet=Q.cabinet, arch_up_lockers=Q.lockers, arch_up_desk=Q.desk, arch_up_filing=Q.filing, arch_up_lost=Q.lost, arch_up_chair=Q.chair, arch_up_shelf_a=lambda m: Q.shelf(m, "a"), arch_up_shelf_b=lambda m: Q.shelf(m, "b"), arch_up_backdrop=Q.backdrop, arch_up_throne=Q.throne, arch_up_camp=Q.camp, arch_up_tarp=tarp)
    for n, (mesh, x, z, a, _, _) in U.THINGS.items(): P(mesh[8:], F[mesh], x, 0, z, a, TV if n in ("console", "dvr") else None, (10, 1e9))
    P("coffee", Q.coffee, -7.60, .92, 31.88, 180); P("firstaid", Q.firstaid, 4.55, .92, 31.86, 172); P("keys", Q.keyboard_box, -1.02, 1.38, z0 + t, 0); P("board", Q.board, X - t, 1.46, 28.42, -90); P("clock", Q.clock, X - t, 2.12, 29.72, -90)
    P("plan", lambda m: (Q.paper(m, "fire_plan", 0, 0, .012, .62), m.box(-.33, .33, -.25, .25, 0, .011, "arch_alu", skip="z")), X - t, 1.50, 29.76, -90); P("rules", lambda m: Q.paper(m, "cctv_note", 0, 0, .004, .34), 1.02, 1.55, z0 + t, 0)
    P("corner_w", lambda m: (Q.paper(m, "calendar", -.05, .02, .003, .26), Q.paper(m, "rota", .22, .0, .003, .19, roll=2), Q.paper(m, "still_2", .22, -.26, .004, .15, roll=-3)), -X + t, 1.55, 31.42, 90); P("door", Q.fallen_door, .25, .004, 28.78, 24)
    P("name", lambda m: Q.paper(m, "security", 0, 0, .012, .60, back=.011), 0, 2.225, z0, 180); P("only", lambda m: m.sign("employees_only", 0, 0, .010, h=.25, depth=.009), 1.02, 1.62, z0, 180)
    for x, z, a, k in ((-5.25, 31.35, 0, .62), (5.85, 30.45, 30, .36)): A.put("arch_cable_b", x, top - .06, z, yaw=a, scale=k)          # out of the holes of the ceiling, never where one walks
    s = A.s; s.put("eq_radio", -6.62, 28.06, 200, y=y + .761 + .06, solid=False, on=True, tag="upper"); s.put("eq_flashlight", 1.78, 30.98, 60, y=y + .776 + .02, solid=False, on=True, tag="upper"); s.put("trash_can", -5.95, 27.92, 30, y=y, on=True, tag="upper", scale=.72)
    for x, a in ((-8.95, 215), (8.95, 145)): s.put("security_cam", x, z0 - .20, a, y=y + 2.36, solid=False, hang=True, flags=PROBE_LIT, tag="upper")
    for m_, x, z, a, h in (("box_a", -8.86, 31.62, 88, 0), ("box_b", -8.88, 31.60, 100, .402)): s.put(m_, x, z, a, y=y + h, solid=False, on=True, tag="upper")

    paint(A, "arch_up_office_paint", (("five", -X, y + 1.42, 28.55, -90, 1.50, -2), ("jump", X, y + 1.35, 28.9, 90, .85, 3), ("up", -10.35, .004, 30.3, "floor", .66, -90), ("watermark", -X + t, y + 1.75, 29.2, 90, 1.0, 0), ("scuffs", 0, y + .004, 28.5, "floor", 1.6, 80), ("stain_1", -6.6, y + .004, 30.9, "floor", .8, 30), ("footprints", 4.6, y + .004, 30.2, "floor", 2.6, 96)), 0, 29)
# ---------------------------------------------------------------- loft
def loft(A):
    from layout import rects_minus
    x0, x1, z0, z1 = U.LOFT; hx0, hx1, hz0, hz1 = U.HOLE; y = U.HALL
    def f(m):
        for a, b, c, d in rects_minus(U.LOFT, [U.HOLE]): m.box(a, b, y - .03, y + .008, c, d, "arch_up_osb", skip="yxXzZ")       # a hair above the lid (arch_lids)
        m.box(x0 - .02, x1, y - .24, y + .010, z0 - .02, z0 + .04, BEAM); m.box(x0 - .02, x0 + .04, y - .24, y + .010, z0, z1, BEAM); m.box(x0 + .04, x1, y + .008, y + .016, z0 + .04, z0 + .14, "arch_plate", skip="y"); m.box(x0 + .04, x0 + .14, y + .008, y + .016, z0 + .14, z1, "arch_plate", skip="y")
        e = .004          # the steel stands a little further in than the plaster of the lid behind it: in one plane they flicker
        for a, b, c, d in ((hx0 - .05, hx0 + e, hz0 - .05, hz1 + .05), (hx1 - e, hx1 + .05, hz0 - .05, hz1 + .05), (hx0, hx1, hz0 - .05, hz0 + e), (hx0, hx1, hz1 - e, hz1 + .05)): m.box(a, b, y - .295, y + .014, c, d, RAIL)          # the shaft of the hatch: through the lid and the hung ceiling below
    A.one("arch_upper_loft", f, (x0 + x1) / 2, (z0 + z1) / 2, lm=12)
    P = lambda n, fn, x, h, z, a=0, g=None, lods=(9, 1e9), **kw: (A.mesh("arch_up_" + n, fn, lods, lm=0), A.put("arch_up_" + n, x, y + .008 + h, z, yaw=a, group=g, **kw)); s = A.s
    P("cane", Q.cane, 38.4, 0, 30.9, 30); P("cane", Q.cane, 45.6, 0, 31.5, 200); P("deer", Q.deer, 40.95, 0, 29.15, 156); P("deer", Q.deer, 45.9, 0, 22.7, 20)
    for x, z, a, h, c in ((38.4, 30.9, 30, (.06, .82, .06), (.0, 0)), (45.6, 31.5, 200, (.06, .82, .06), (.0, 0)), (40.95, 29.15, 156, (.52, .60, .20), (.13, -.2)), (45.9, 22.7, 20, (.52, .60, .20), (.13, -.2))): q = math.radians(a); s.box((x + math.cos(q) * c[0] + math.sin(q) * c[1], y + h[1], z - math.sin(q) * c[0] + math.cos(q) * c[1]), h, a, U.WOOD, U.MOVE, tag="upstairs")          # one walks around them, shots pass
    for m_, x, z, a, k in (("tree_pot_b", 46.9, 31.2, 40, .85), ("tree_pot_a", 47.3, 26.4, 100, .9), ("tree_pot_a", 39.2, 22.9, 200, .8), ("mannequin_a", 36.4, 31.4, 200, 1), ("mannequin_b", 35.7, 31.5, 160, 1), ("plush_giant", 33.24, 31.16, 150, .9)): s.put(m_, x, z, a, y=y + .008, on=True, tag="upper", scale=k)
    P("lights", lambda m: Q.lights_string(m, [(46.2, 1.02, 21.8), (43.4, 1.06, 21.8), (40.6, 1.00, 21.8), (37.8, 1.06, 21.8), (35.0, 1.02, 21.8), (33.68, 1.05, 21.8)], 3.2), 0, 0, 0, 0, WARM, (30, 1e9)); P("lights_b", lambda m: Q.lights_string(m, [(32.0, 1.05, 21.86), (32.0, 1.0, 24.2), (32.0, 1.04, 26.2)], 3.2), 0, 0, 0, 0, WARM, (30, 1e9))
    P("bulbs", Q.bulbs, 43.2, 0, 27.3, -90, WARM, (30, 1e9)); P("wreath", Q.wreath, 45.5, 1.72, 31.99, 180); P("bedroll", Q.bedroll, 32.72, 0, 30.2, 0); s.put("arch_lantern", 42.62, 22.70, 30, y=y + .41, solid=False, on=True, tag="upper", group=WARM, flags=PROBE_LIT)
    def lines(m):                                           # bays marked with paint, one for every season
        for a, b, c, d in ((33.35, 38.0, 22.25, 24.0), (38.85, 40.35, 25.3, 28.1), (33.45, 35.1, 27.75, 31.1), (41.9, 45.2, 30.2, 31.7)):
            for q in ((a, b, c, c + .06), (a, b, d - .06, d), (a, a + .06, c + .06, d - .06), (b - .06, b, c + .06, d - .06)): sheet(m, *q, y + .0115, "arch_paint_yellow")
    A.one("arch_up_loft_lines", lines, 39, 27, lods=(1e9,), lm=0, flags=NO_SHADOW_BAKE)
    paint(A, "arch_up_loft_paint", (("love", 42.0, y + 1.42, 24.17, 0, .30, 4), ("st_old", 35.7, y + .009, 24.35, "floor", 1.9, 0), ("st_xmas", 39.6, y + .009, 28.45, "floor", 1.0, 0), ("bob", 33.0, y + 1.28, 32, 180, .82, 2), ("tally", 33.05, y + .86, 32, 180, .80, -2), ("face", 48, y + 1.45, 29.2, -90, .72, 0), ("watermark", 39.8, y + 2.6, 32, 180, 2.2, 0), ("watermark", 48, y + 2.2, 25.6, -90, 1.8, 0), ("tires", 38.4, y + .008, 29.2, "floor", 1.9, 74), ("footprints", 45.3, y + .008, 28.0, "floor", 2.6, 84), ("scuffs", 45.2, y + .008, 26.95, "floor", 1.2, 6), ("stain_0", 43.2, y + .008, 24.6, "floor", 1.3, 0), ("stain_2", 36.0, y + .008, 29.9, "floor", 1.2, 0), ("scuffs", 33.3, y + .008, 27.0, "floor", 1.6, 90)), 40, 27)
def dock(A):
    y, z = U.DOCK_UP, -32.3; P = lambda n, fn, x, h, a=180, g=None, lods=(10, 1e9), **kw: (A.mesh("arch_up_" + n, fn, lods, lm=0), A.put("arch_up_" + n, x, y + h, z, yaw=a, group=g, **kw))
    P("hats", Q.hats, -10.4, 1.62); P("hats", Q.hats, 8.6, 1.62)
    for x, lit in ((-14.0, 1), (-6.0, 0), (10.9, 0), (18.4, 1)): P("bulkhead", Q.bulkhead, x, 1.98, g=DOCK, tint=(1, 1, 1, .8 * lit))
    A.put("arch_up_bulkhead", 2.02, 4.992, -33.6, pitch=90, group=DOCK, tint=(1, 1, 1, .9)); A.put("arch_up_bulkhead", 18.34, 4.992, -33.6, pitch=90, group=DOCK, tint=(1, 1, 1, .9)); A.put("arch_up_bulkhead", -8.18, 4.992, -33.6, pitch=90, group=DOCK, tint=(1, 1, 1, 0)); A.mesh("arch_up_strut", lambda m: m.box(-1.02, 1.02, 0, .041, -.0205, .0205, "metal_galv"), NEAR, lm=0); [A.put("arch_up_strut", x, 4.992, -33.6) for x in (2.02, -8.18, 18.34)]          # one lamp of the ceiling still works
    def pipes(m):
        for h, r, c in ((2.18, .021, "metal_galv"), (2.24, .013, "metal_galv")): m.tube((-19.9, y + h, z - .05), (17.8, y + h, z - .05), r, c, 7)
        with m.lod(0): [m.box(x - .012, x + .012, y + 2.14, y + 2.27, z - .075, z, "metal_galv") for x in np.arange(-19, 17.5, 2.4)]
    A.one("arch_up_dock_pipes", pipes, -1, z, lods=(16, 1e9), lm=0)
    P("punch", Q.punch, -16.4, 1.36); P("panel_box", Q.panel_box, 4.6, .92); P("gallery", lambda m: Q.paper(m, "gallery", 0, 0, .012, .86, back=.010), -16.4, 1.90); P("safety", lambda m: Q.paper(m, "safety", 0, 0, .016, .90, back=.014), -7.7, 1.52); P("no_lean", lambda m: Q.paper(m, "load", 0, 0, .010, .42, back=.008), 12.6, 1.55)
    A.s.put("fire_ext", 6.0, z - .086, 0, y=y + .55, solid=False, hang=True, tag="upper", flags=PROBE_LIT)
    def edge(m): sheet(m, -20, 22, z - 1.73, z - 1.60, y + .003, "arch_paint_yellow"); [sheet(m, x - .55, x + .55, z - .62, z - .06, y + .010, "plastic_black") for x in (-16.4, 17.4)]
    A.one("arch_up_dock_edge", edge, 1, z - .8, lods=(1e9,), lm=0, flags=NO_SHADOW_BAKE)
    paint(A, "arch_up_dock_paint", (("dogs", -2.9, y + 1.36, z, 180, 2.0, 2), ("liq", 15.6, y + 1.30, z, 180, 1.1, -3), ("st_forklift", -11.6, y, z - 1.36, "floor", 1.7, 0), ("st_forklift", 9.6, y, z - 1.36, "floor", 1.7, 0), ("st_bay1", -13.6, y + 1.42, z, 180, 1.0, 0), ("st_bay2", 7.6, y + .72, z, 180, 1.0, 0), ("watermark", -4.6, y + 1.5, z, 180, 2.0, 0), ("watermark", 11.6, y + 1.5, z, 180, 2.1, 0), ("watermark", -18.0, y + 1.1, z, 180, 1.5, 0), ("stain_0", -6.0, y + .001, z - .7, "floor", 1.3, 0), ("stain_2", 3.4, y + .001, z - .9, "floor", 1.2, 0), ("scuffs", -14.6, y + .001, z - .9, "floor", 1.7, 10), ("footprints", 13.6, y + .001, z - .8, "floor", 2.8, 4), ("scuffs", 0.6, y + .001, z - .8, "floor", 1.6, -8)), 1, z)
def signs(A):
    """Numbers of the walkways, loads, warnings: small plates on the steel."""
    y = U.HALL; k = 0
    def plate(n, x, h, z, a, w=None): A.mesh("arch_up_plate_" + n, lambda m: Q.paper(m, n, 0, 0, .010, w, back=.004), (22, 1e9), lm=0); A.put("arch_up_plate_" + n, x, h, z, yaw=a)
    for n, x, h, z, a in (("walk_w", -18.294, y - .115, -10.6, 90), ("walk_e", 18.694, y - .115, -10.6, -90), ("walk_c", -10.2, y - .115, 11.406, 0), ("walk_c", 10.2, y - .115, 11.406, 0), ("walk_m", .806, y - .115, 21.4, 90), ("walk_l", 30.394, y - .115, 17.4, -90)): plate(n, x, h, z, a)
    for x, z, a in ((-18.294, -13.2, 90), (18.694, -13.2, -90), (-12.6, 11.406, 0), (12.6, 11.406, 0), (-.806, 17.4, -90), (30.394, 19.6, -90)): plate("load", x, y - .115, z, a, .36)
    paint(A, "arch_up_hall_paint", (("norefunds", -21.7, y + .52, -32, 0, 1.6, 2), ("face", 22.0, y + .50, -32, 0, .72, 0)), 0, -31)
def build(A): decks(A); rails(A); [A.one("arch_stairs_" + n, lambda m, q=q, n=n: stairs(m, q, "cctv_note" if n in ("office", ) else ""), q[0] + q[2] * 2.4, q[1] + q[3] * 2.4, lods=(12, 1e9), lm=0) for n, q in U.STAIRS.items()]; [A.one("arch_ladder_" + n, lambda m, q=q, n=n: ladder(m, n, *q), q[0], q[1], lods=(12, 1e9), lm=0) for n, q in U.LADDERS.items()]; office(A); loft(A); dock(A); signs(A)
