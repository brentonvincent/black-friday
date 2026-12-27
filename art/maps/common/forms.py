"""Big calm shapes from outlines: flat polygons, prisms, sheets with holes, the outer edge of many floors. For kit.Mesh; x, z in meters of the map."""
from base import *
def flat(m, polys, y, mat, up=True, uvs=1.0):
    """Level faces from convex outlines, all in one plane (they share one rectangle of light)."""
    T = []
    for p in polys:
        p = p if area2(p) > 0 else p[::-1]; p = p[::-1] if up else p; T += [[(p[0][0], y, p[0][1]), (p[i][0], y, p[i][1]), (p[i + 1][0], y, p[i + 1][1])] for i in range(1, len(p) - 1)]
    if T: m.faces(np.array(T, float), mat, uvs=uvs)
def upright(m, line, y0, y1, mat, closed=False):
    """Walls without thickness along a line of points; one sees them from the right hand side of whoever walks the line with north up, that is outside when the outline runs clockwise on the plan."""
    q = list(line) + ([line[0]] if closed else [])
    for a, b in zip(q, q[1:]):
        if math.dist(a, b) > 1e-4: m.quad((b[0], y0, b[1]), (a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), mat)
def prism(m, p, y0, y1, mat, top=None, bottom=None, sides=True):
    p = [tuple(q) for q in (p if area2(p) > 0 else p[::-1])]
    if sides: upright(m, p, y0, y1, mat, True)
    if top is not False: flat(m, [p], y1, top or mat)
    if bottom is not False: flat(m, [p], y0, bottom or mat, up=False)
def cut(rects, holes, minus):
    """Rectangles (x0, x1, z0, z1) without holes, as rectangles."""
    for h in holes: rects = [q for r in rects for q in minus(r, h)]
    return rects
def corners(r): return [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
def outline(polys, step=.1, reach=.06):
    """The outer edge of floors that touch each other: (x0, z0, x1, z1), clockwise on the plan, so upright() shows it from outside."""
    P = [p if area2(p) > 0 else p[::-1] for p in polys]; out = []
    for p in P:
        for a, b in zip(p, p[1:] + p[:1]):
            L = math.dist(a, b); k = max(1, round(L / step)); nx, nz = (b[1] - a[1]) / L, -(b[0] - a[0]) / L; run = None
            for i in range(k + 1):
                free = i < k and not any(within(q, a[0] + (b[0] - a[0]) * (i + .5) / k + nx * reach, a[1] + (b[1] - a[1]) * (i + .5) / k + nz * reach) for q in P)
                if free and run is None: run = i
                if not free and run is not None: out.append((a[0] + (b[0] - a[0]) * run / k, a[1] + (b[1] - a[1]) * run / k, a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k)); run = None
    return out
def meet(a, b, c, d):
    """Where the line through a and b meets the one through c and d."""
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]); k = r[0] * s[1] - r[1] * s[0]
    if abs(k) < 1e-9: return b
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / k; return a[0] + r[0] * t, a[1] + r[1] * t
def grown(line, out):
    """An open line of points moved outward (to the left of its way when it runs clockwise on the plan), one distance per side, with clean corners."""
    seg = []
    for (a, b), o in zip(zip(line, line[1:]), out): L = math.dist(a, b); nx, nz = (b[1] - a[1]) / L * o, -(b[0] - a[0]) / L * o; seg.append(((a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz)))
    return [seg[0][0]] + [meet(*p, *q) for p, q in zip(seg, seg[1:])] + [seg[-1][1]]
def span(a, b, step): n = max(1, int(math.ceil((b - a) / step - 1e-6))); return [a + (b - a) * i / n for i in range(n + 1)]
def ringtube(m, x, y, z, R, r, mat, n=40, k=6, a0=0.0, a1=math.tau, axis="y", uv=(1.0, 1.0)):
    """Part of a torus around an axis through x, y, z. uv: how often the picture repeats around the tube and per meter along it."""
    t = np.linspace(a0, a1, n + 1); q = np.linspace(0, math.tau, k + 1); T, Q = np.meshgrid(t, q, indexing="ij"); rad = R + r * np.cos(Q); h = r * np.sin(Q); c, s = np.cos(T), np.sin(T); e = lambda u, v, w: np.stack([u, v, w], -1) if axis == "y" else np.stack([v, u, w], -1)
    V = e(rad * c, h, rad * s) + (x, y, z); N_ = e(np.cos(Q) * c, np.sin(Q), np.cos(Q) * s); U = np.stack([Q / math.tau * uv[0], T * R * uv[1]], -1); f = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, A.shape[2]); P, N2, U2 = f(V), f(N_), f(U)
    g = np.cross(P[0, 1] - P[0, 0], P[0, 2] - P[0, 0])
    if g @ N2[0, 0] < 0: P, N2, U2 = P[:, ::-1], N2[:, ::-1], U2[:, ::-1]
    m.faces(P, mat, U2, N2)
