"""The steel of the floating base: glass in the roof, trays and walks of the lower deck with the frames that carry them, stairs, ladders, handrails, the orange paint along every open edge. Gratings and handrails are made by the store's own code (art/map/upper_look.py)."""
from base import *
from forms import *
import layout, kit_concrete, upper_look as UL
C = layout.C; UP, DOWN = C.UP, C.LOW; FLOORS = layout.FLOORS; NEAR = (11, 1e9); H = .24          # H: height of the frame around a tray
def rect(p): xs, zs = [q[0] for q in p], [q[1] for q in p]; return min(xs), max(xs), min(zs), max(zs)
def tray(m, L, W):
    """One section of plated floor along local x: tear plate with a turned down edge."""
    m.box(-L / 2, L / 2, -.03, 0, -W / 2, W / 2, "car_plate", skip="yxX"); m.box(-L / 2, L / 2, -.05, -.03, -W / 2, W / 2, "car_steel", skip="YxX")
    for e in (-1, 1): m.box(-L / 2, L / 2, -H, -.03, min(e * W / 2, e * (W / 2 - .09)), max(e * W / 2, e * (W / 2 - .09)), "car_steel", skip="xXY")
def frame_under(m, L, W, first, last):
    """What carries it: cross beams every meter and a half, a beam across each free end."""
    for x in span(-L / 2, L / 2, 1.5)[1:-1]: m.box(x - .035, x + .035, -H + .02, -.05, -W / 2 + .09, W / 2 - .09, "car_steel", skip="zZY")
    for x, e in ((-L / 2, first), (L / 2, last)):
        if e: s = 1 if x < 0 else -1; m.box(min(x, x + s * .09), max(x, x + s * .09), -H, -.03, -W / 2, W / 2, "car_steel", skip="Y")
def decks(s):
    for n, p, y, kind, area in FLOORS:
        if kind == C.CONCRETE or area == "dock": continue
        x0, x1, z0, z1 = rect(p); ew = x1 - x0 >= z1 - z0; a, b, W = (x0, x1, z1 - z0) if ew else (z0, z1, x1 - x0); mid = (z0 + z1) / 2 if ew else (x0 + x1) / 2; k = max(1, round((b - a) / 6.0)); L = (b - a) / k; key = f"{round(L * 100)}x{round(W * 100)}"; g = s.group(area)
        if L < W: W_, L_ = W, L
        for i in range(k):
            c = a + L * (i + .5); at0 = (c, y, mid) if ew else (mid, y, c); yaw = 0 if ew else 90
            if kind == C.GRATE: s.mesh("car_walk_" + key, lambda m, L=L, W=W: UL.walk(m, L, W, UL.U.GRATE), (6, 16, 1e9), lm=0); s.piece("car_walk_" + key, *at0, yaw=yaw, group=g)
            else:
                s.mesh("car_tray_" + key, lambda m, L=L, W=W: tray(m, L, W), lm=9); s.piece("car_tray_" + key, *at0, yaw=yaw, group=g); e0, e1 = i == 0, i == k - 1; f = f"car_frame_{key}_{int(e0)}{int(e1)}"
                s.mesh(f, lambda m, L=L, W=W, e0=e0, e1=e1: frame_under(m, L, W, e0, e1), lm=0); s.piece(f, *at0, yaw=yaw if ew else 270, group=g)          # local x of a turned one runs south
def stairs(s):
    for n, (x, z, dx, dz, w, top, foot) in C.STAIRS.items():
        t = C.steps(n); solid = foot == C.PIT; g = s.group_at(x + dx, top - 1, z + dz) if not solid else s.group("lookout"); far = len(t) * C.STEP_IN; yaw = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dz)]; up = (top - foot) / (len(t) + 1)
        if solid:
            def fn(m):
                for i, q in enumerate(t): low = foot; m.box(i * C.STEP_IN, (i + 1) * C.STEP_IN, low, q[4], -w / 2, w / 2, "car_smooth", mats={"Y": "car_floor"}, skip="yx" + ("" if i == len(t) - 1 or True else "")); m.box((i + 1) * C.STEP_IN - .05, (i + 1) * C.STEP_IN - .01, q[4], q[4] + .003, -w / 2 + .02, w / 2 - .02, "car_rail", skip="y")
            s.mesh("car_steps_" + n, fn, lm=10); s.piece("car_steps_" + n, x, 0, z, yaw=yaw, group=g); continue
        def treads(m):
            for i, q in enumerate(t): y = q[4] - top; m.box(i * C.STEP_IN - .01, (i + 1) * C.STEP_IN + .015, y - .035, y, -w / 2, w / 2, "car_plate"); m.box((i + 1) * C.STEP_IN - .012, (i + 1) * C.STEP_IN + .018, y - .034, y + .002, -w / 2, w / 2, "car_rail")
        def frame(m):
            for e in (-1, 1):
                zc = e * (w / 2 + .025); lo, hi = foot - top, 0.0; m.quad((0, hi - .34, zc), (far, lo - .05 + up - .10, zc), (far, lo + up + .10, zc), (0, hi + .04, zc), "car_steel") if e > 0 else m.quad((far, lo - .05 + up - .10, zc), (0, hi - .34, zc), (0, hi + .04, zc), (far, lo + up + .10, zc), "car_steel")
                zi = zc - e * .02; m.quad((far, lo - .05 + up - .10, zi), (0, hi - .34, zi), (0, hi + .04, zi), (far, lo + up + .10, zi), "car_steel") if e > 0 else m.quad((0, hi - .34, zi), (far, lo - .05 + up - .10, zi), (far, lo + up + .10, zi), (0, hi + .04, zi), "car_steel")
                m.quad((0, hi + .04, zi), (far, lo + up + .10, zi), (far, lo + up + .10, zc), (0, hi + .04, zc), "car_steel") if e < 0 else m.quad((0, hi + .04, zc), (far, lo + up + .10, zc), (far, lo + up + .10, zi), (0, hi + .04, zi), "car_steel")
                P = lambda u, h: (u, hi + (lo + up - hi) * u / far + h, zc); m.pipe([P(-.28, .97), P(0, .97), P(far, .97), P(far + .12, .97 - .08), P(far + .12, .60)], .0212, "car_rail", 8, caps="1"); m.tube(P(0, .50), P(far, .50), .0168, "car_rail", 6)
                for u in span(.12, far - .06, 1.4): m.tube(P(u, -.12), P(u, .97), .019, "car_rail", 6)
        s.mesh("car_treads_" + n, treads, lm=0, lods=(1e9,)); s.mesh("car_stringer_" + n, frame, lm=0, lods=(1e9,)); s.piece("car_treads_" + n, x, top, z, yaw=yaw, group=g); s.piece("car_stringer_" + n, x, top, z, yaw=yaw, group=g)
def ladder(m, h):
    """x: across, the climber looks to -z. Flat rails, round rungs 30 cm apart, handles that go on above the floor."""
    for e in (-1, 1): m.box(e * .25 - .006, e * .25 + .006, 0, h + .05, -.03, .03, "car_rail"); m.pipe([(e * .25, h + .02, 0), (e * .31, h + .30, 0), (e * .31, h + .95, 0), (e * .31, h + 1.08, -.12), (e * .31, h + 1.08, -.32)], .019, "car_rail", 8, caps="1"); m.box(e * .25 - .05, e * .25 + .05, 0, .012, -.05, .05, "car_steel", skip="y")
    for i in range(1, int(h / .30) + 1): m.tube((-.25, i * .30, 0), (.25, i * .30, 0), .0145, "metal_galv", 8)
    with m.lod(0): [m.tube((e * .25, h - .12, 0), (e * .25, h - .12, -.14), .016, "car_steel", 6) for e in (-1, 1)]
def ladders(s):
    s.mesh("car_ladder", lambda m: ladder(m, UP - DOWN), NEAR, lm=0)
    for n, (x, z, a, foot, top) in C.LADDERS.items(): s.piece("car_ladder", x, foot, z, yaw=a, group=s.group_at(x, foot + .3, z))
def outside(x0, z0, x1, z1, y):
    """Which side of an edge has no floor: +1 or -1 along (dz, -dx)."""
    mx, mz, L = (x0 + x1) / 2, (z0 + z1) / 2, math.dist((x0, z0), (x1, z1)); nx, nz = (z1 - z0) / L, -(x1 - x0) / L; on = lambda x, z: any(abs(h - y) < .3 and within(p, x, z) for _, p, h, _, _ in FLOORS); return 1 if not on(mx + nx * .1, mz + nz * .1) else -1
def rails(s):
    """Tubes in cast fittings, as in the store: posts bolted to the side of the frame, knee rail, toe board. Where two rails meet there is one post, and a ball closes the corner. On the concrete parapets only the upper rail."""
    R = s.rails; ends = {}; k = 0; UL.RAIL = "car_rail"; UL.BEAM = "car_steel"
    for i, (x0, z0, x1, z1, y) in enumerate(R):
        for e, p in enumerate(((x0, z0), (x1, z1))): q = next((c for c in ends if math.hypot(c[0] - p[0], c[1] - p[1]) < .15 and abs(c[2] - y) < .1), None); ends.setdefault(q or (*p, y), []).append((i, e))
    corner = {}
    for c, L in ends.items():
        for n, q in enumerate(L): corner[q] = (c, n == 0, len(L) > 1)
    for i, (x0, z0, x1, z1, y) in enumerate(R):
        L = math.dist((x0, z0), (x1, z1)); d = ((x1 - x0) / L, (z1 - z0) / L); (c0, own0, join0), (c1, own1, join1) = corner[(i, 0)], corner[(i, 1)]; along = lambda c: (c[0] - x0) * d[0] + (c[1] - z0) * d[1]; t0, t1 = (along(c0) if join0 else .02), (along(c1) if join1 else L - .02); n = max(1, round((t1 - t0) / 5.4)); P = span(t0, t1, 1.5); out = outside(x0, z0, x1, z1, y)
        for j in range(n):
            a, b = t0 + (t1 - t0) * j / n, t0 + (t1 - t0) * (j + 1) / n; posts = [t for t in P if a - 1e-6 <= t < b - 1e-6 or (j == n - 1 and abs(t - t1) < 1e-6)]
            if join0 and not own0 and j == 0: posts = [t for t in posts if abs(t - t0) > 1e-6]
            if join1 and not own1 and j == n - 1: posts = [t for t in posts if abs(t - t1) > 1e-6]
            m_ = (a + b) / 2; s.one(f"car_rail_{k}", lambda m, q=(x0, z0, d, y, a, b, posts, (j == 0, j == n - 1), out): UL.rail(m, *q), x0 + d[0] * m_, z0 + d[1] * m_, y=0 if y > -1 else y, lods=NEAR, lm=0); k += 1
    for i, (x0, z0, x1, z1, y) in enumerate(s.parapets):
        L = math.dist((x0, z0), (x1, z1)); d = ((x1 - x0) / L, (z1 - z0) / L); at0 = lambda t, h: (x0 + d[0] * t, y + h, z0 + d[1] * t); n = max(1, round(L / 8))
        for j in range(n):
            a, b = L * j / n, L * (j + 1) / n
            def fn(m, a=a, b=b, j=j):
                m.tube(at0(a, 1.05), at0(b, 1.05), .032, "car_rail", 8, caps="01"); [m.tube(at0(t, .76), at0(t, 1.04), .021, "car_rail", 6) for t in span(a + .15, b - .15, 2.0)[:: 1]]
            s.one(f"car_rail_p{i}_{j}", fn, x0 + d[0] * (a + b) / 2, z0 + d[1] * (a + b) / 2, y=y, lm=0, group=s.group("landing"))
def orange(s):
    """Paint along every edge without a handrail, 26 cm wide, and a turned up strip of steel one feels under the boot."""
    for i, (x0, z0, x1, z1, y, kind) in enumerate(s.orange):
        L = math.dist((x0, z0), (x1, z1)); o = outside(x0, z0, x1, z1, y); a = heading(x0, z0, x1, z1); n = (z1 - z0) / L * o, -(x1 - x0) / L * o
        def fn(m, L=L, o=o, kind=kind):
            z = lambda v: o * v                             # local z: positive v lies inside
            a_, b_ = sorted((z(.0), z(.26))); m.box(-L / 2, L / 2, .0, .006, a_, b_, "car_edge", skip="y"); c_, d_ = sorted((z(-.006), z(.0))); m.box(-L / 2, L / 2, -.10, .006, c_, d_, "car_edge")
        s.one(f"car_open_{i}", lambda m: _turned(m, x0, y, z0, x1, z1, a, fn), (x0 + x1) / 2, (z0 + z1) / 2, y=y, lm=0, group=ALWAYS)
def _turned(m, x0, y, z0, x1, z1, a, fn):
    with m.at((x0 + x1) / 2, y, (z0 + z1) / 2, yaw=a): fn(m)
def glass(m, a, b, nx, nz, y, rest=False, seed=5):
    """Panes between the bars, seen from both sides. rest: only the splinters that stay when the glass is gone."""
    r = np.random.default_rng(seed); w, d = a / nx, b / nz; P = []
    for i in range(nx):
        for k in range(nz):
            x0, x1, z0, z1 = -a / 2 + i * w + .03, -a / 2 + (i + 1) * w - .03, -b / 2 + k * d + .03, -b / 2 + (k + 1) * d - .03
            if not rest: P.append([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]); continue
            c = np.array([(x0 + x1) / 2, (z0 + z1) / 2]) + r.uniform(-.15, .15, 2); L = [np.array(p) + (np.array(q) - p) * t / 6 for p, q in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))) for t in range(6)]; f = r.uniform(.02, .17, len(L)); f[::2] *= .35; f[r.random(len(L)) < .25] = 0; I = [p + (c - p) * v for p, v in zip(L, f)]
            for j in range(len(L)): q = (j + 1) % len(L); P.append([(L[j][0], y, L[j][1]), (L[q][0], y, L[q][1]), (I[q][0], y, I[q][1]), (I[j][0], y, I[j][1])])
    P = np.array(P, float); U = P[..., [0, 2]]; m.faces(P, "glass_dirty", U); m.faces(P[:, ::-1] + (0, .008, 0), "glass_dirty", U[:, ::-1])
def roof_lights(s):
    """Glass in the roof of the hall: bars of steel, panes that burst when somebody comes through on a rope. The panes are the first four pieces with SKYLIGHT_GLASS, in the order of the ropes."""
    y = kit_concrete.TOP - .22
    for i, (x, z, a, b) in enumerate(C.ROOF_LIGHTS):
        nx, nz = 5, 2
        def bars(m, a=a, b=b):
            for k in range(nx + 1): c = -a / 2 + a * k / nx; c = min(max(c, -a / 2 + .03), a / 2 - .03); m.box(c - .03, c + .03, -.07, .03, -b / 2, b / 2, "car_steel", skip="zZ")
            for k in range(nz + 1): c = -b / 2 + b * k / nz; c = min(max(c, -b / 2 + .03), b / 2 - .03); m.box(-a / 2, a / 2, -.06, .02, c - .03, c + .03, "car_steel", skip="xX")
        s.mesh(f"car_roofbars_{round(a * 10)}", bars, lm=0); s.piece(f"car_roofbars_{round(a * 10)}", x, y, z, group=SKY)
        s.mesh(f"car_roofrest_{round(a * 10)}", lambda m, a=a, b=b: glass(m, a, b, nx, nz, .02, True), lm=0); s.piece(f"car_roofrest_{round(a * 10)}", x, y, z, group=SKY, flags=NO_SHADOW_BAKE)
    for i, (x, z, a, b) in enumerate(C.ROOF_LIGHTS): s.mesh(f"car_roofglass_{round(a * 10)}", lambda m, a=a, b=b: glass(m, a, b, nx, nz, .025), lm=0); s.piece(f"car_roofglass_{round(a * 10)}", x, y, z, group=SKY, flags=SKYLIGHT_GLASS | BREAKABLE | NO_SHADOW_BAKE)
def windsock(s):
    """On a pole at the south-west corner of the hall's roof, seen from the landing deck: today there is wind."""
    def fn(m):
        m.tube((0, 0, 0), (0, 3.6, 0), .045, "car_steel", 8, caps="1"); m.box(-.16, .16, 0, .03, -.16, .16, "car_steel", skip="y"); ringtube(m, .32, 3.4, 0, .27, .014, "car_steel", 16, 5, axis="x"); m.tube((0, 3.4, 0), (.32, 3.66, 0), .012, "car_steel", 5); m.tube((0, 3.4, 0), (.32, 3.14, 0), .012, "car_steel", 5)
        P = [(.32 + 2.2 * u, 3.4 - .55 * u ** 1.8, .10 * math.sin(4.2 * u)) for u in np.linspace(0, 1, 11)]
        for i, (a, b) in enumerate(zip(P, P[1:])): r = lambda k: .27 - .13 * k / 10 + .012 * math.sin(k * 2.4); [m.tube(p, q, r(i), "car_orange" if i // 2 % 2 == 0 else "car_smooth", 14, r1=r(i + 1)) if k == 0 else m.tube(q, p, r(i + 1) - .004, "car_orange" if i // 2 % 2 == 0 else "car_smooth", 14, r1=r(i) - .004) for k, (p, q) in enumerate(((a, b), (a, b)))]
    s.mesh("car_windsock", fn, lm=0); s.piece("car_windsock", -24.2, kit_concrete.TOP, 13.6, yaw=-20, group=SKY, flags=NO_SHADOW_BAKE)
def everything(s): decks(s); stairs(s); ladders(s); rails(s); orange(s); roof_lights(s); windsock(s)
