"""Car bodies from curves. A body is two wrapped skins and two lids: the lower body runs round the car from the middle of the nose to the middle of the tail,
the cabin does the same above it, hood and trunk are the deck between them, the roof closes the top. Outlines (windows, lamps, wheel arches, door gaps) are cut into the
unrolled skin, so their edges are exact at every level of detail and the paint keeps the smooth normals of the curves.
Axes: nose +X, up +Z, half of the car is built at y >= 0 and mirrored. Our own shapes, no real model."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_soft import *
from mathutils.geometry import delaunay_2d_cdt
def curve(pts):
    """Smooth curve through [(x, y)] without overshoot (monotone cubic); constant outside."""
    q = np.array(sorted(pts), float); x, y = q[:, 0], q[:, 1]; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x))
    if len(x) > 2: a, b = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * b > 0; m[1:-1][ok] = (w1 + w2)[ok] / (w1[ok] / a[ok] + w2[ok] / b[ok])
    m[0], m[-1] = d[0], d[-1]
    def f(t):
        t = np.clip(np.asarray(t, float), x[0], x[-1]); i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(h) - 1); s = (t - x[i]) / h[i]; return y[i] * (1 + 2 * s) * (1 - s) ** 2 + m[i] * h[i] * s * (1 - s) ** 2 + y[i + 1] * s * s * (3 - 2 * s) + m[i + 1] * h[i] * s * s * (s - 1)
    return f
def tarea(V, F): a, b = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; return np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
def bump(d): return np.exp(-d * d)
class Ring:
    """Plan outline of one level, half of it: t 0 = middle of the front, 1 = middle of the rear. Front and rear quarters are superellipses, the side between them is almost straight."""
    def __init__(s, xf, xr, w, cf, cr, nf, nr): s.xf, s.xr, s.w, s.cf, s.cr, s.nf, s.nr = xf, xr, w, cf, cr, nf, nr
    def __call__(s, t, w=None, dxf=0.0, dxr=0.0, nf=None, nr=None):
        """t in 0..1; w, dxf, dxr may be arrays: half width and how far the front and the rear are set back."""
        t = np.asarray(t, float); w = s.w if w is None else w; nf = nf or s.nf; nr = nr or s.nr; fa, fb = s.ta, s.tb; p = np.where(t < fa, t / fa, np.where(t > fb, (1 - t) / (1 - fb), 1.0)) * np.pi / 2
        front = t < (fa + fb) / 2; a = np.where(front, s.xf - dxf - s.cf, s.cr - s.xr - dxr); n = np.where(front, nf, nr); c, q = np.cos(p), np.sin(p); r = (np.abs(c / a) ** n + np.abs(q / w) ** n) ** (-1 / n)
        x = np.where(t < fa, s.cf + r * c, np.where(t > fb, s.cr - r * c, s.cf + (s.cr - s.cf) * (t - fa) / (fb - fa))); return x, r * q
    ta, tb = .36, .64
def inpoly(P, poly):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool); A = np.asarray(poly, float); B = np.roll(A, -1, 0)
    for (x0, y0), (x1, y1) in zip(A, B):
        if y0 == y1: continue
        r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r
def dist(P, poly, closed=True):
    A = np.asarray(poly, float); B = np.roll(A, -1, 0); A, B = (A, B) if closed else (A[:-1], B[:-1]); r = np.full(len(P), 1e9)
    for a, b in zip(A, B): d = b - a; k = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1); r = np.minimum(r, np.linalg.norm(P - a - k[:, None] * d, axis=1))
    return r
def dens(poly, step, closed=True):
    A = np.asarray(poly, float); n = len(A) if closed else len(A) - 1; out = []
    for i in range(n): a, b = A[i], A[(i + 1) % len(A)]; k = max(1, int(math.ceil(np.linalg.norm(b - a) / step))); out += [a + (b - a) * j / k for j in range(k)]
    return np.array(out if closed else out + [A[-1]])
def rounded(poly, r, n=4):
    """Closed polygon with rounded corners; r = one radius or one per corner."""
    A = [np.array(p, float) for p in poly]; m = len(A); r = [r] * m if not hasattr(r, "__len__") else r; out = []
    for i in range(m):
        a, b, c = A[i - 1], A[i], A[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; k = min(r[i], lu * .48, lv * .48)
        if k < 1e-4 or n < 1: out.append(b); continue
        p, q = b + u * k, b + v * k; out += [(1 - s) ** 2 * p + 2 * s * (1 - s) * b + s * s * q for s in np.linspace(0, 1, n + 1)]
    return np.array(out)
def flow(pts, n=2):
    """Corner cutting: a polyline becomes a soft curve, its ends stay."""
    A = np.asarray(pts, float)
    for _ in range(n if len(A) > 2 else 0): Q = A[:-1] * .75 + A[1:] * .25; R = A[:-1] * .25 + A[1:] * .75; M = np.stack([Q, R], 1).reshape(-1, 2); A = np.concatenate([A[:1], M[1:-1], A[-1:]])
    return A
def tri2(loops, pts=(), lines=()):
    V, E = [], []
    for L in loops: b = len(V); V += [Vector((float(p[0]), float(p[1]))) for p in L]; E += [(b + i, b + (i + 1) % len(L)) for i in range(len(L))]
    for L in lines: b = len(V); V += [Vector((float(p[0]), float(p[1]))) for p in L]; E += [(b + i, b + i + 1) for i in range(len(L) - 1)]
    V += [Vector((float(p[0]), float(p[1]))) for p in pts]; r = delaunay_2d_cdt(V, E, [], 0, 1e-6); return np.array([v[:] for v in r[0]]), np.array([f[:] for f in r[2]], int).reshape(-1, 3)
class Skin:
    """Collects triangles with exact normals and hands them to the mesh builder, once as they are and once mirrored."""
    def __init__(s, mb): s.mb, s.P, s.N, s.F, s.U, s.M = mb, [], [], [], [], []; s.n = 0
    def put(s, P, N, F, U, mat):
        if len(F) == 0: return
        s.P.append(P); s.N.append(N); s.U.append(U); s.F.append(F + s.n); s.M += [mat] * len(F); s.n += len(P)
    def flush(s, weld=.55, mirror=True):
        if not s.P: return
        P, N, U, F = np.concatenate(s.P), np.concatenate(s.N), np.concatenate(s.U), np.concatenate(s.F); key = {}; g = np.array([key.setdefault((round(a, 4), round(b, 4), round(c, 4)), len(key)) for a, b, c in P.tolist()]); paint = np.zeros(len(P), bool)
        l = np.linalg.norm(N, axis=1, keepdims=True); bad = l[:, 0] < .05; N = N / np.maximum(l, 1e-9)          # all of length one, or the merge below would lose them
        if bad.any():                                         # where the skin folds up to a line its curve gives no direction: take the one of the faces
            q = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); A = np.zeros_like(N); [np.add.at(A, F[:, i], q) for i in range(3)]; N[bad] = (A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12))[bad]
        used = np.zeros(len(P), bool); used[F.ravel()] = True; order = np.argsort(g, kind="stable"); gs = g[order]; cut = np.flatnonzero(np.diff(gs)) + 1
        for idx in np.split(order, cut):                      # skins that meet share their normal, unless they meet at a real edge
            idx = idx[used[idx]]
            if len(idx) > 1:
                M = N[idx]; Q = M.copy()
                for i in range(len(idx)): k = M @ M[i] > weld; q = M[k].sum(0); Q[i] = q / max(np.linalg.norm(q), 1e-9)
                N[idx] = Q
        for sg in ((1, -1) if mirror else (1,)):
            k = np.array([1, sg, 1.0]); T = F if sg > 0 else F[:, ::-1]; V, W = (P * k).tolist(), (N * k).tolist(); s.mb.add(V, [tuple(t) for t in T.tolist()], [[tuple(U[i]) for i in t] for t in T], s.M, 80, normals=[[W[i] for i in t] for t in T.tolist()])
        s.__init__(s.mb)
def surf_normals(fn, A, eps=.004, box=None):
    """Position and normal of the unrolled surface fn(a, b) -> (n, 3)."""
    a, b = A[:, 0], A[:, 1]; lo, hi = box if box is not None else ((-1e9, -1e9), (1e9, 1e9)); a0, a1 = np.maximum(a - eps, lo[0]), np.minimum(a + eps, hi[0]); b0, b1 = np.maximum(b - eps, lo[1]), np.minimum(b + eps, hi[1]); da = fn(a1, b) - fn(a0, b); db = fn(a, b1) - fn(a, b0); n = np.cross(da, db); return fn(a, b), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

class Shell:
    """Shape of one car: every measure in meters. See depts_cars.py for the numbers of each model."""
    bar, flare, nseg, crown = .035, .010, 4.0, .045; bedhole = None; hoodline = None; bulge = .026; cedge = .88; wheels = (); ra = .372
    def __init__(s, **k):
        s.__dict__.update(k); s.zb, s.zt, s.cz = curve(s.zb), curve(s.zt), curve(s.cz); q = np.array(s.prof, float); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q[:, 0]) * .75, np.diff(q[:, 1])))]); d /= d[-1]; s.hv, s.ov, s.vk = curve(list(zip(d, q[:, 0]))), curve(list(zip(d, q[:, 1]))), d
        s.fp, s.rp = curve(s.fprof), curve(s.rprof); s.low = Ring(s.xf, s.xr, s.w, s.cf, s.cr, s.nf, s.nr); s.xm = (s.xf + s.xr) / 2; s.hl = (s.xf - s.xr) / 2
        s.T = np.linspace(0, 1, 2001); p = s.lowp(s.T, .62); s.At = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s.A = s.At[-1]; vv = np.linspace(0, 1, 401); p = s.lowp(np.full(401, .5), vv); s.H = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); s.hh = s.hv(vv); s.vv = vv
        p = s.lowp(s.T, 1.0); s.top = p; o = np.argsort(p[:, 0]); s._ex, s._ey = p[o, 0], p[o, 1]
        s.base, s.eave, s.tring = Ring(*s.cab0), Ring(*s.cab1), Ring(*s.cab2); s.ze, s.zr = curve(s.ze), curve(s.zr); p = s.cabp(s.T, .4); s.Ac = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s.AC = s.Ac[-1]; p = s.cabp(np.full(401, .5), vv); s.HC = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    # ---- lower body
    def lowp(s, t, v):
        t = np.asarray(t, float); v = np.broadcast_to(np.asarray(v, float), t.shape); h, off = s.hv(v), s.ov(v); x, y = s.low(t, w=s.w - off, dxf=s.fp(h), dxr=s.rp(h)); z0, z1 = s.zb(x), s.zt(x); z = z0 + h * (z1 - z0); k = (y / s.w); y = y * (1 - s.bar * ((x - s.xm) / s.hl) ** 2)
        for xw, r in s.wheels:
            d = np.hypot(x - xw, z - r); y = y + s.flare * bump(np.maximum(d - s.ra, 0) / .055) * np.clip(k, 0, 1) ** 8 * (h < .93)
        return np.stack([x, y, z], -1)
    def lowf(s, a, b): return s.lowp(np.interp(a, s.At, s.T), b / s.H)
    def deck(s, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); ye = np.maximum(np.interp(x, s._ex, s._ey), 1e-3); q = np.clip(np.abs(y) / ye, 0, 1); z = s.zt(x) + s.cz(x) * (1 - q ** 2.4)
        if s.hoodline:
            yl, h, w = s.hoodline; k = np.clip((x - (s.cab0[0] - .15)) / .25, 0, 1) * np.clip((s.xf - .22 - x) / .30, 0, 1); d = np.abs(y) - yl(x); z = z + h * k * (1 / (1 + np.exp(d / w)))
        return z
    def deckf(s, x, y): return np.stack([x, y, s.deck(x, y)], -1)
    # ---- cabin
    def cabp(s, t, v):
        t = np.asarray(t, float); v = np.broadcast_to(np.asarray(v, float), t.shape); bx, by = s.base(t); ex, ey = s.eave(t); tx, ty = s.tring(t); B = np.stack([bx, by, s.deck(bx, by)], -1); E = np.stack([ex, ey, s.ze(ex)], -1); T = np.stack([tx, ty, s.zr(tx)], -1); c = s.cedge; Q = B + (E - B) * .90; k = np.clip(v / c, 0, 1)[:, None]; j = np.clip((v - c) / (1 - c), 0, 1)[:, None]
        d = np.stack([np.gradient(by), -np.gradient(bx), bx * 0], -1) if len(t) > 3 and np.ptp(t) > .5 else None; nx = np.stack([np.where(t < .5, np.cos(np.minimum(t / .36, 1) * np.pi / 2), -np.cos(np.minimum((1 - t) / .36, 1) * np.pi / 2)), np.sin(np.minimum(np.minimum(t, 1 - t) / .36, 1) * np.pi / 2), t * 0 + .25], -1); nx /= np.linalg.norm(nx, axis=1, keepdims=True)
        P1 = B + (Q - B) * k + nx * (s.bulge * 6.75 * k * (1 - k) ** 2); P2 = (1 - j) ** 2 * Q + 2 * j * (1 - j) * E + j * j * T; return np.where(v[:, None] <= c, P1, P2)
    def cabf(s, a, b): return s.cabp(np.interp(a, s.Ac, s.T), b / s.HC)
    def rho(s, x, y):
        r = s.tring; f = x > (r.cf + r.cr) / 2; f1 = x > r.cf; f2 = x < r.cr; a = np.where(f1, (x - r.cf) / (r.xf - r.cf), np.where(f2, (r.cr - x) / (r.cr - r.xr), 0)); n = np.where(f, r.nf, r.nr); return (np.abs(a) ** n + np.abs(y / r.w) ** n) ** (1 / n)
    def roof(s, x, y): return s.zr(x) + s.crown * (1 - np.clip(s.rho(x, y), 0, 1) ** 2)
    def rooff(s, x, y): return np.stack([x, y, s.roof(x, y)], -1)
    # ---- where is a point of the car in the unrolled skins
    def side(s, x, z):
        """Lower body, flank: (x, z) in the side view -> (a, b)."""
        h = (z - s.zb(x)) / (s.zt(x) - s.zb(x)); v = float(np.interp(h, s.hh, s.vv)); T = s.T[(s.T > .12) & (s.T < .88)]; X = s.lowp(T, v)[:, 0]; t = float(np.interp(-x, -X, T)); return np.array([np.interp(t, s.T, s.At), v * s.H + (h * .7 if h < 0 else 0)])
    def nose(s, y, z, rear=False):
        """Lower body, front or rear view: (y, z) -> (a, b)."""
        x0 = s.xr if rear else s.xf; h = (z - s.zb(x0)) / (s.zt(x0) - s.zb(x0)); v = float(np.interp(h, s.hh, s.vv)); T = s.T[s.T > .62] if rear else s.T[s.T < .38]
        for _ in range(3): p = s.lowp(T, v); t = float(np.interp(-y, -p[:, 1], T) if rear else np.interp(y, p[:, 1], T)); x = float(np.interp(t, T, p[:, 0])); h = (z - s.zb(x)) / (s.zt(x) - s.zb(x)); v = float(np.interp(h, s.hh, s.vv))
        return np.array([np.interp(t, s.T, s.At), v * s.H])
    def cab(s, x, v):
        """Cabin, flank: x in the side view and v = 0 belt .. 1 roof edge -> (a, b)."""
        T = s.T[(s.T > .05) & (s.T < .95)]; X = s.cabp(T, v)[:, 0]; return np.array([np.interp(float(np.interp(-x, -X, T)), s.T, s.Ac), v * s.HC])
    def caby(s, y, v):
        """Cabin, rear view: y and v -> (a, b)."""
        T = s.T[s.T > .62]; Y = s.cabp(T, v)[:, 1]; return np.array([np.interp(float(np.interp(-y, -Y, T)), s.T, s.Ac), v * s.HC])
    def cabt(s, t, v): return np.array([np.interp(t, s.T, s.Ac), v * s.HC])

class Build:
    """One level of detail of one car."""
    def __init__(s, mb, sh): s.mb, s.sh, s.sk = mb, sh, Skin(mb); s.L = mb.lod
    def region(s, fn, box, cols, rows, polys, mat="dp_paint_car", uvk=1.0, flip=False, gap=None, lines=()):
        """Unrolled rectangle with outlines cut into it. polys = [dict(p=outline, mat=None (hole) or name, inset=, uv=cell rectangle, fit=)]."""
        (a0, b0), (a1, b1) = box; edge = [(a, b0) for a in cols] + [(a1, b) for b in rows[1:]] + [(a, b1) for a in cols[::-1][1:]] + [(a0, b) for b in rows[::-1][1:-1]]; G = np.array([(a, b) for a in cols[1:-1] for b in rows[1:-1]]).reshape(-1, 2); da = np.median(np.diff(cols)); db = np.median(np.diff(rows)); gap = gap or .28 * min(da, db)
        for q in polys: G = G[(dist(G, q["p"]) > gap)] if len(G) else G
        lines = [np.clip(l, box[0], box[1]) for l in lines]
        for l in lines: G = G[dist(G, l, False) > gap] if len(G) else G
        V, F = tri2([edge] + [q["p"] for q in polys], G, lines); c = V[F].mean(1); keep = (c[:, 0] > a0) & (c[:, 0] < a1) & (c[:, 1] > b0) & (c[:, 1] < b1); area = tarea(V, F); keep &= area > 1e-9; F, c = F[keep], c[keep]; V[:, 0] = np.clip(V[:, 0], a0, a1); V[:, 1] = np.clip(V[:, 1], b0, b1)
        P, N = surf_normals(fn, V, box=box); wh = np.full(len(F), -1)
        for i, q in enumerate(polys): wh[(wh < 0) & inpoly(c, q["p"])] = i
        N = N * (-1 if flip else 1); F = F[:, ::-1] if flip else F; s.sk.put(P, N, F[wh < 0], V * uvk, mat)
        for i, q in enumerate(polys):
            f = F[wh == i]
            if not q.get("mat") or not len(f): continue
            U = V * q.get("uvk", uvk); d = q.get("inset", 0.0) if s.L == 0 else 0.0
            if q.get("uv"): r = q["uv"]; lo, hi = np.array(q.get("fit") or (np.asarray(q["p"]).min(0), np.asarray(q["p"]).max(0))); k = (V - lo) / (hi - lo); U = np.stack([r[0] + (r[2] - r[0]) * k[:, 0], r[1] + (r[3] - r[1]) * k[:, 1]], 1)
            s.sk.put(P - N * d, N, f, U, q["mat"])
            up = min([r.get("inset", 0.0) for r in polys[i + 1:] if d > 0 and r.get("inset", 0.0) < 0 and inpoly(np.asarray(q["p"], float).mean(0)[None], r["p"])[0]] or [0.0])          # an opening in raised cladding starts at the cladding, not at the body
            if d and q.get("skirt", "@black"): s.wall(fn, box, q["p"], up, d, q.get("skirt", "@black"))
    def line(s, fn, box, pts, off=0.0, closed=False):
        """Points on the surface along an outline, with normals and the direction of the line."""
        A = np.asarray(pts, float); A = np.clip(A, box[0], box[1]); P, N = surf_normals(fn, A, box=box); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); return P + N * off, N, T
    def strip(s, P, Q, N, mat, closed=False, uv=None):
        n = len(P); V = np.concatenate([P, Q]); M = np.concatenate([N, N]); I = range(n if closed else n - 1); F = []
        for i in I: j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)]
        F = np.array(F, int).reshape(-1, 3); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); w = float(np.linalg.norm(P - Q, axis=1).mean()); U = np.concatenate([np.stack([L, L * 0], 1), np.stack([L, L * 0 + w], 1)]); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (f * M[F[:, 0]]).sum(1).sum() < 0; s.sk.put(V, M, F[:, ::-1] if bad else F, U, mat)
    def wall(s, fn, box, poly, d0, d1, mat):
        """Edge of a recess: from the surface down by d1 along an outline; pieces on the middle line of the car are left out."""
        A = np.asarray(poly, float); n = len(A); c = A.mean(0); P0, N, _ = s.line(fn, box, A, closed=True)
        for run in s.runs(A, box): Q = P0[run]; M = N[run]; T = np.gradient(Q, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); W = np.cross(T, M); mid = P0.mean(0); W = W * np.sign(((mid - Q) * W).sum(1).mean() or 1) * (1 if d1 > d0 else -1); s.strip(Q - M * d0, Q - M * d1, W, mat)
    def runs(s, A, box):
        """Index runs of an outline without the pieces that lie on the edge of the skin (the middle of the car)."""
        n = len(A); a0, a1 = box[0][0], box[1][0]; on = lambda i, j: (abs(A[i][0] - a0) < 1e-4 and abs(A[j][0] - a0) < 1e-4) or (abs(A[i][0] - a1) < 1e-4 and abs(A[j][0] - a1) < 1e-4) or (A[i][1] <= box[0][1] + 1e-6 and A[j][1] <= box[0][1] + 1e-6); ok = [not on(i, (i + 1) % n) for i in range(n)]
        if all(ok): return [list(range(n)) + [0]]
        st = [i for i in range(n) if ok[i] and not ok[i - 1]]; out = []
        for i in st:
            r = [i]
            while ok[r[-1] % n] and len(r) <= n: r.append((r[-1] + 1) % n)
            out.append(r)
        return out
    def ribbon(s, fn, box, pts, w, mat, off=.0009, closed=False, side=0.0, step=.07):
        """Flat band that follows a line on the surface: door gaps, seals, trim. side shifts it to one side."""
        A = dens(pts, step, closed); T = (np.roll(A, -1, 0) - np.roll(A, 1, 0)) if closed else np.gradient(A, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); W = np.stack([-T[:, 1], T[:, 0]], 1); R = [np.clip(A + W * k, box[0], box[1]) for k in (w * (.5 + side), -w * (.5 - side))]; (P, N), (Q, M) = (surf_normals(fn, r, box=box) for r in R); s.strip(P + N * off, Q + M * off, N, mat, closed)
    def lid(s, zf, outer, holes, step, mat="dp_paint_car", uvk=1.0, polys=(), lines=()):
        """Hood, deck or roof: a height field over the plan, between outlines."""
        o = np.asarray(outer, float); lo, hi = o.min(0), o.max(0); n = np.maximum(1, np.ceil((hi - lo) / step).astype(int)); G = np.array([(x, y) for x in np.linspace(lo[0], hi[0], n[0] + 1) for y in np.linspace(0, hi[1], n[1] + 1)]); ok = inpoly(G, o) | (np.abs(G[:, 1]) < 1e-9) & (G[:, 0] > lo[0]) & (G[:, 0] < hi[0]); loops = [o] + [np.asarray(h, float) for h in holes] + [np.asarray(q["p"], float) for q in polys]
        for l in loops: k = dist(G, l) > step * .30; on = np.abs(G[:, 1]) < 1e-9; ok &= k | on
        for h in holes: ok &= ~inpoly(G, h)
        for l in lines: ok &= dist(G, l, False) > step * .30
        V, F = tri2(loops, G[ok], lines); V[:, 1] = np.maximum(V[:, 1], 0); c = V[F].mean(1); keep = inpoly(c, o) & (tarea(V, F) > 1e-9)
        for h in holes: keep &= ~inpoly(c, h)
        F, c = F[keep], c[keep]; fn = lambda x, y: np.stack([x, y, zf(x, y)], -1); P = fn(V[:, 0], V[:, 1]); e = .004; dx = fn(V[:, 0] + e, V[:, 1]) - fn(V[:, 0] - e, V[:, 1]); dy = fn(V[:, 0], V[:, 1] + e) - fn(V[:, 0], V[:, 1] - e); N = np.cross(dx, dy); N /= np.linalg.norm(N, axis=1, keepdims=True); wh = np.full(len(F), -1)
        for i, q in enumerate(polys): wh[inpoly(c, q["p"])] = i
        s.sk.put(P, N, F[wh < 0], V * uvk, mat); [s.sk.put(P, N, F[wh == i], V * uvk, q["mat"]) for i, q in enumerate(polys)]

# ------------------------------------------------------------------------------------------------ parts
ROT_Y = Matrix.Rotation(-math.pi / 2, 4, 'X')               # local +Z -> +Y: things that turn on the axle
def wheel(mb, style="a", R=.32, W=.215, wet=True, back=False, rr=None):
    """Wheel at the origin, axle along Y, outside at +Y. style a = alloy, b = steel."""
    L = mb.lod; h = W / 2; rr = rr or R * .675; T = "dp_tire_wet" if wet else "dp_tire"; n = (30, 20, 14, 11)[min(L, 3)]; segs = mb.segs; mb.segs = lambda *a, **k: n
    def barrel(): mb.rev([(rr - .036, .026), (rr - .024, -h + .040), (rr - .016, -h + .016), (rr + .002, -h + .013)], "@metal:zinc", n, smooth=60); mb.rev([(.030, -.012), (.064, -.010), (.066, .026)], "@metal:dsteel", 16, smooth=40); mb.rev([(0, .0), (.030, -.012)], "@m_black", 12)          # the hollow back of the rim
    try:
        with mb.mat(ROT_Y):
            if L < 2:
                mb.rev([(R - .010, -h + .008), (R - .001, -h + .030), (R, 0), (R - .001, h - .030), (R - .010, h - .008)] if L == 0 else [(R - .006, -h + .01), (R - .006, h - .01)], T, n, rect=(0, .5, 2, 1), smooth=60)
                mb.rev([(R - .010, h - .008), (R - .030, h + .002), (rr + .022, h + .001), (rr, h - .012)] if L == 0 else [(R - .006, h - .01), (rr, h - .006)], T, n, rect=(1, .5, 0, 0), vrow=[0, .22, .8, 1] if L == 0 else None, smooth=60)
                if back or L == 0: mb.rev([(rr, -h + .012), (rr + .022, -h - .001), (R - .030, -h - .002), (R - .010, -h + .008)] if L == 0 else [(rr, -h + .006), (R - .006, -h + .01)], T, n, rect=(1, 0, 0, .5), smooth=60)
            else: mb.rev([(R - .004, -h + .02), (R - .004, h - .004)], T, n, rect=(0, .5, 2, 1), smooth=60); mb.rev([(R - .004, h - .004), (rr, h)], T, n, rect=(1, .5, 0, 0), smooth=60)
            if L == 0 and style == "a":
                A = "@metal:alu"; n = 24; mb.rev([(rr, h - .012), (rr - .008, h - .006), (rr - .015, h - .010), (rr - .020, h - .034), (rr - .024, -h + .03)], A, n, smooth=60); k = -h + .032; mb.rev([(rr - .02, k), (0, k)], "@m_black", 16, smooth=60) if not back else mb.rev([(rr - .022, .028), (0, .028)], "@metal:dzinc", 16); z0 = h - .062
                mb.rev([(rr * .70, z0 - .03), (rr * .70, z0 - .022), (.05, z0 - .022)], "@metal:dsteel", 20); mb.rev([(.066, z0 - .022), (.062, z0 + .022), (.050, z0 + .030), (.030, z0 + .031), (.026, z0 + .036), (0, z0 + .037)], A, 18, mats=[A, A, A, "@charcoal", "@charcoal"], smooth=40)
                if back: barrel()
                for i in range(5):
                    for s in (-1, 1):
                        a0 = math.tau * i / 5; p = lambda r, da, z: (r * math.cos(a0 + s * da), r * math.sin(a0 + s * da), z); c = [(.046, .24, z0 + .024), (rr * .55, .20, z0 + .026), (rr - .016, .205, h - .022)]; V = []
                        for r_, da, z in c: q = Vector(p(r_, da, z)); t = Vector((-q.y, q.x, 0)).normalized() * (.0125 if r_ > .05 else .010); V += [tuple(q - t * 1.35 + Vector((0, 0, -.026))), tuple(q - t), tuple(q + t), tuple(q + t * 1.35 + Vector((0, 0, -.026)))]
                        F = [(4 * j + e, 4 * j + e + 4, 4 * j + e + 5, 4 * j + e + 1) for j in range(2) for e in range(3)]; mb.add(V, F, [[(0, 0)] * 4] * 6, A, 45); mb.add([tuple(v) for v in V], [f[::-1] for f in F[1:0]], [], A) if False else None
            elif L == 0:
                G = "@metal:zinc"; k = min(rr / .216, 1.6); z = lambda d: h - d * k; nb = 5 if R < .4 else 8          # everything grows with the rim
                mb.rev([(rr, z(.012)), (rr - .010, z(.006)), (rr - .018, z(.012)), (rr - .030, z(.050)), (rr * .80, z(.064)), (rr * .765, z(.057)), (rr * .555, z(.043)), (rr * .48, z(.036)), (.066 * k, z(.052)), (.060 * k, z(.022)), (.045 * k, z(.014)), (0, z(.012))], G, n, mats=[G] * 8 + ["@metal:steel"] * 3, smooth=40)
                sl = -(.057 - .043) * k / (rr * .21); up = lambda q: z(.057) + (math.hypot(q[0], q[1]) - rr * .765) * sl          # height of the sloped ring that carries the holes
                for i in range(10):
                    a = math.tau * i / 10; c = (rr * .66 * math.cos(a), rr * .66 * math.sin(a)); B = np.linspace(0, math.tau, 11)[:-1]; C = lambda r_, o: [(lambda q: (*q, up(q) + o))((c[0] + r_ * math.cos(b), c[1] + r_ * math.sin(b))) for b in B]; r0 = rr * .088
                    P0, P1, P2 = C(r0 * 1.26, .0002), C(r0 * 1.12, .0030 * k), C(r0 * .96, .0012); mb.add(P0 + P1 + P2, [(j + 10 * q, (j + 1) % 10 + 10 * q, (j + 1) % 10 + 10 + 10 * q, j + 10 + 10 * q) for q in (0, 1) for j in range(10)], [[(0, 0)] * 4] * 20, G, 50); mb.poly(P2, (0, 0, 1), "@soot")          # hole with a pressed edge
                mb.segs = segs; [mb.cyl((.088 * k * math.cos(a), .088 * k * math.sin(a), z(.048)), (.088 * k * math.cos(a), .088 * k * math.sin(a), z(.026)), .0105 * k, "@metal:steel", 6, caps=(False, True)) for a in np.linspace(0, math.tau, nb + 1)[:-1]]
                if back: barrel()
        if L:
            with mb.set(occ=mb.occ * .75): disc(mb, "lp_rim_" + style, (0, h - (.012 if L < 2 else -.001), 0), rr * (1.02 if L == 1 else 1.05), (0, 1, 0), segs=2 * n)          # as dim as the modelled rim
        if L == 0 and back: disc(mb, "lp_rim_" + style, (0, .026, 0), rr - .034, (0, -1, 0), segs=20)
        if L == 1 and back:
            with mb.mat(ROT_Y): mb.rev([(0, -h + .06), (rr - .03, -h + .05), (rr * 1.01, -h + .008)], "@m_black", n, mats=["@m_black", "@metal:dsteel"], smooth=40)          # the hollow back of the rim
            with mb.set(occ=mb.occ * .35): disc(mb, "lp_rim_" + style, (0, -h + .058, 0), rr - .034, (0, -1, 0), segs=2 * n)
        if (L > 1 and back) or (L in (1, 2) and not back):
            with mb.mat(ROT_Y): mb.rev([(0, -h + .02), (R - .006, -h + .02)], "@m_black", n)          # the inner side shows under the car and on trucks
            if L == 2 and back:
                with mb.set(occ=mb.occ * .35): disc(mb, "lp_rim_" + style, (0, -h + .019, 0), rr * .95, (0, -1, 0), segs=2 * n)
    finally: mb.segs = segs
def seat(mb, x, y, z, w=.50, yaw=0, mat="@cloth:cloth_black", trim="@m_dgray", h=.60):
    """Car seat facing +X; origin at the floor below the cushion's middle."""
    with mb.at((x, y, z), (0, 0, yaw)):
        b = .035; mb.box(-.24, .27, -w / 2, w / 2, .16, .33, mat, bev=b, faces="xXyYZ"); mb.box(-.22, .22, -w * .36, w * .36, 0, .17, trim, faces="xXyY") if mb.lod == 0 else None
        with mb.at((-.24, 0, .27), (0, -17, 0)):
            mb.box(-.10, .035, -w / 2, w / 2, 0, h, mat, bev=b); [mb.box(-.07, .03, q - .12, q + .12, h + .045, h + (.20 if w < .9 else .15), mat, bev=.028) for q in ((0,) if w < .9 else (-w * .32, w * .32))]
            if mb.lod == 0: [mb.cyl((-.02, s * .07, h - .02), (-.02, s * .07, h + .06), .006, "@metal:steel", 6, caps=(False, False)) for s in (-1, 1)]; mb.box(.030, .050, -w / 2 + .002, -w * .31, .06, h * .86, mat, bev=.012, faces="XyYZ"); mb.box(.030, .050, w * .31, w / 2 - .002, .06, h * .86, mat, bev=.012, faces="XyYZ")
def steering(mb, x, y, z, tilt=62):
    with mb.at((x, y, z), (0, tilt, 0)):
        n = 18 if mb.lod == 0 else 10; mb.tube([(.185 * math.cos(math.tau * i / n), .185 * math.sin(math.tau * i / n), 0) for i in range(n)], .014, "@black", 6 if mb.lod == 0 else 4, closed=True); mb.box(-.055, .055, -.07, .07, -.03, .0, "@charcoal", bev=.012); mb.box(-.02, .02, -.18, .18, -.012, -.004, "@charcoal"); mb.box(0, .18, -.02, .02, -.012, -.004, "@charcoal")
def mirror(mb, x, y, z, k=1.0):
    """Door mirror on the +Y side; mirrored for the other side by the caller."""
    B = "@black"
    with mb.at((x, y, z)):
        mb.box(-.03, .04, -.03, .06, -.012, .016, B, bev=.006) if mb.lod == 0 else None
        P = [(-.055, -.070), (-.050, .055), (-.030, .072), (.030, .068), (.075, .030), (.088, -.030), (.070, -.066), (.0, -.080)]
        with mb.at((0, .055, 0), (-90, 0, 0)): mb.extrude([(a * k, -b * k) for a, b in P], 0, .19 * k, "dp_paint_car", bev=.022 if mb.lod == 0 else 0, smooth=60)
        mb.quad((-.0555 * k, .060 + .15 * k, -.055 * k), (-.0555 * k, .068, -.055 * k), (-.0535 * k, .068, .048 * k), (-.0535 * k, .060 + .15 * k, .048 * k), "dp_mirror") if mb.lod < 2 else None

# ------------------------------------------------------------------------------------------------ the whole car
def mirrored(mb, fn):
    """fn builds the +Y half; the other side is its mirror image."""
    fn(); 
    with mb.mat(Matrix.Diagonal((1, -1, 1, 1))): fn()
COLS = ((13, 21, 13), (8, 11, 8), (6, 6, 6), (4, 3, 4)); ROWS = (14, 8, 5, 4); ARC = (20, 12, 8, 6); DENS = (.07, .14, .30, 1.0)
class Car(Build):
    """Everything of a car except its wheels' number and small extras. sp = dict of outlines, see depts_cars.py."""
    def __init__(s, mb, sh, sp):
        super().__init__(mb, sh); s.sp = sp; L = s.L = min(mb.lod, 3); f, m, r = COLS[L]; s.T = np.concatenate([np.linspace(0, .36, f), np.linspace(.36, .64, m)[1:], np.linspace(.64, 1, r)[1:]]); s.bl = ((0, 0), (sh.A, sh.H)); s.bc = ((0, 0), (sh.AC, sh.HC)); s.n = 4 if L == 0 else 2 if L == 1 else 0
    def P(s, pts, r=0.0): return dens(rounded(pts, r, s.n), DENS[s.L] * 1.6)
    def arches(s):
        sh, L = s.sh, s.L; out = []
        for xw, r in sh.wheels: q = [sh.side(xw + sh.ra * math.cos(a), r + sh.ra * math.sin(a)) for a in np.linspace(math.pi + .55, -.55, ARC[L])]; q = np.array(q); out.append(q)
        return out
    def shellpart(s):
        """Paint with everything cut into it."""
        sh, sp, L = s.sh, s.sp, s.L; T = s.T; cols = np.interp(T, sh.T, sh.At); rows = np.interp(np.linspace(0, 1, ROWS[L]) ** 1.0, np.linspace(0, 1, 401), sh.vv) * sh.H; s.arc = s.arches(); G = "dp_glass_car" if L < 2 else "dp_glass_dark"
        low = [dict(p=a) for a in s.arc] if L < 3 else []; low += [q for q in sp["low"](s) if L < 3 or q.get("far")]; gl = [flow(l, 2 - L) for l in sp["gaps"](s)] if L < 2 else []; dl = [flow(l, 2 - L) for l in sp.get("dgaps", lambda s: ())(s)] if L < 2 else []; s.region(sh.lowf, s.bl, cols, rows, low, uvk=1.0, lines=[dens(l, .07, False) for l in gl] if L == 0 else ())
        cr = np.interp(T, sh.T, sh.Ac); rr = (np.concatenate([np.linspace(0, sh.cedge, (6, 4, 3, 2)[L]), np.linspace(sh.cedge, 1, (6, 4, 3, 2)[L])[1:]])) * sh.HC; s.win = sp["win"](s); s.region(sh.cabf, s.bc, cr, rr, [dict(p=w, mat=G, inset=.006, skirt="@m_black") if g else dict(p=w, mat="@black") for w, g in s.win] + sp.get("cpoly", lambda c: [])(s), lines=[dens(flow(l, 2 - L), (.07, .16)[L], False) for l in sp.get("cgaps", lambda s: ())(s)] if L < 2 else ())
        ring = sh.lowp(T, 1.0)[:, :2]; cab = sh.cabp(T, 0.0)[:, :2]; step = (.12, .22, .5, 1.2)[L]; s.lid(sh.deck, ring, [cab] + ([sh.bedhole] if sh.bedhole is not None else []), step, lines=[dens(l, .09, False) for l in dl] if L == 0 else ()); s.lid(sh.roof, sh.cabp(T, 1.0)[:, :2], [], step)
        if L == 0:
            for w, g in s.win:
                if g: [s.ribbon(sh.cabf, s.bc, w[r], .017, "@black", .0012, side=-.42) for r in s.runs(w, s.bc)]
            for q in low:
                if q.get("trim"): [s.ribbon(sh.lowf, s.bl, q["p"][r], .005, "@m_black", .0010) for r in s.runs(q["p"], s.bl)]
        if L < 2:
            for l in gl: s.ribbon(sh.lowf, s.bl, l, .0058 if L == 0 else .009, "@m_black", .0009 if L == 0 else .006, step=.07 if L == 0 else .15)      # L1: high enough that the coarser body does not swallow the line
            for l in sp.get("cgaps", lambda s: ())(s): s.ribbon(sh.cabf, s.bc, flow(l, 2 - L), .0055 if L == 0 else .009, "@m_black", .0009 if L == 0 else .006, step=.07 if L == 0 else .15)
            for l in dl: s.ribbon(lambda a, b: sh.deckf(a, b), ((-9, 0), (9, 9)), l, .0058 if L == 0 else .009, "@m_black", .0010 if L == 0 else .006, step=.10 if L == 0 else .15)
        for l, w, m in sp.get("bands", lambda s: ())(s): L < 3 and s.ribbon(sh.lowf, s.bl, l, w, m, (.0014, .006, .012)[L], step=(.09, .15, .3)[L])
        for l, w, m in sp.get("cbands", lambda s: ())(s): L < 3 and s.ribbon(sh.cabf, s.bc, l, w, m, (.0016, .006, .012)[L], step=(.09, .15, .3)[L])
        # wheel houses: a lip that turns inward, then a dark tub
        if L < 3:
            for (xw, r), a in zip(sh.wheels, s.arc):
                P, N, _ = s.line(sh.lowf, s.bl, a, closed=False); k = [i for i in range(len(a)) if a[i][1] >= -.01]; P, N = P[k], N[k]; c = np.array([xw, 0, r]); rad = (P - c) * [1, 0, 1]; rad /= np.linalg.norm(rad, axis=1, keepdims=True); d = .035; Q = P + rad * .004 - [0, d, 0]; Y = sh.tub; W = c + rad * (sh.ra + .004); W[:, 1] = Y
                if L == 0: s.strip(P, Q, -rad * .7 + N * .7, "dp_paint_car"); s.strip(Q, W, -rad, "@m_black")
                else: s.strip(P, W, -rad, "@m_black")
                V = np.concatenate([W, [[xw, Y, W[:, 2].min()]]]); n = len(W); s.sk.put(V, np.tile([0, 1.0, 0], (n + 1, 1)), np.array([(n, i + 1, i) if (V[i + 1] - V[n])[0] * (V[i] - V[n])[2] - (V[i + 1] - V[n])[2] * (V[i] - V[n])[0] < 0 else (n, i, i + 1) for i in range(n - 1)]), V[:, [0, 2]], "@m_black")
        s.sk.flush()
    def inside(s):
        """Dark shapes behind the glass: back of the panels, tub, dashboard, seats."""
        sh, sp, mb, L = s.sh, s.sp, s.mb, s.L
        if L > 1: return
        T = np.concatenate([np.linspace(0, .36, 6), np.linspace(.36, .64, 5)[1:], np.linspace(.64, 1, 6)[1:]]); cr = np.interp(T, sh.T, sh.Ac); rr = np.linspace(0, 1, 5) * sh.HC
        dp = .028 if L == 0 else .050                        # the coarser body cuts its corners: the lining has to stay behind it
        def inner(a, b): P, N = surf_normals(sh.cabf, np.stack([a, b], 1), box=s.bc); return P - N * dp
        s.region(inner, s.bc, cr, rr, [dict(p=w) for w, g in s.win if g], mat="@m_gray", flip=True); o = sh.cabp(T, 1.0)[:, :2]
        for w, g in s.win:                                   # the depth of the window frame: closes the gap between skin and lining
            if g: w = np.asarray(w, float); k = [i for i in range(len(w)) if i % (3 if L == 0 else 1) == 0 or min(abs(w[i][0] - s.bc[0][0]), abs(w[i][0] - s.bc[1][0])) < 1e-4]; s.wall(sh.cabf, s.bc, w[k], .005, dp + .001, "@m_black")
        s.lid(lambda x, y: sh.roof(x, y) - .03, o, [], .4, mat="@m_gray"); s.sk.F[-1] = s.sk.F[-1][:, ::-1]; s.sk.N[-1] = -s.sk.N[-1]
        x1, x0 = sp["tub"]; z0 = .27; z = float(sh.deck(0.0, .5)); s.sk.flush(); X = np.linspace(x0, x1, 7); B = sh.cabp(sh.T, 0.0); o = np.argsort(B[:, 0]); ye = np.interp(X, B[o, 0], B[o, 1]) - .022; y = float(sp.get("tuby", ye.max())); ze = sh.deck(X, ye) + .004
        zw = min(max(r + sh.ra for _, r in sh.wheels) + .012, float(ze.min()) - .03); ti = sh.tub - .01                 # steps in over the wheels, so that nothing shows in the wheel houses
        def half():
            for i in range(6): mb.quad((X[i], ye[i], zw), (X[i + 1], ye[i + 1], zw), (X[i + 1], ye[i + 1], ze[i + 1]), (X[i], ye[i], ze[i]), "@m_dgray"); mb.quad((X[i], ti, zw), (X[i + 1], ti, zw), (X[i + 1], ye[i + 1], zw), (X[i], ye[i], zw), "@m_dgray")
            mb.quad((x0, ti, z0), (x1, ti, z0), (x1, ti, zw), (x0, ti, zw), "@m_black")
        mirrored(mb, half); mb.quad((x1, -ti, z0), (x1, ti, z0), (x0, ti, z0), (x0, -ti, z0), "@m_black"); mb.quad((x0, -y, z0), (x0, y, z0), (x0, y, z), (x0, -y, z), "@m_dgray"); xd = sp["dash"]; zd = sp.get("dashz", z + .03); y = min(y, float(np.interp(xd, X, ye)))
        bx = float(B[:, 0].max()) - .035; wy = lambda x: max(.05, min(y, float(np.interp(x, B[o, 0], B[o, 1])) - .035)); D = [(min(bx, xd + .16 + (bx - xd - .16) * q), zd - .015 + .035 * (1 - q)) for q in (1, .85, .6, .3, 0)] + [(xd + .02, zd - .02), (xd, zd - .08), (xd + .04, zd - .30), (xd + .20, zd - .42)]
        a, b = D[0]; mb.quad((a, wy(a), b), (a, -wy(a), b), (a, -wy(a), b - .22), (a, wy(a), b - .22), "@m_black")          # closes the dash toward the windshield
        for (a, b), (c, d) in zip(D, D[1:]): mb.quad((a, -wy(a), b), (a, wy(a), b), (c, wy(c), d), (c, -wy(c), d), "@m_black")
        m, R, _ = pic("tr_dash"); mb.quad((xd - .004, y - .05, zd - .33), (xd - .004, -y + .05, zd - .33), (xd - .004, -y + .05, zd - .05), (xd - .004, y - .05, zd - .05), m, rect=R); steering(mb, xd - .14, .36 * (y / .76), zd - .06)
        for a in sp["seats"]: seat(mb, *a[:3], **(a[3] if len(a) > 3 else {}))
    def under(s):
        sh, mb, L = s.sh, s.mb, s.L; x0, x1 = sh.xr + .20, sh.xf - .22; z = sh.under; y = sh.w - .10
        if L > 1: ring = sh.lowp(np.linspace(0, 1, 9), 0.0)[:, :2] * [.985, .97]; s.sk.flush(); s.lid(lambda x, y: sh.zb(x) + .02, ring, [], 9, mat="@m_black"); s.sk.F[-1] = s.sk.F[-1][:, ::-1]; s.sk.N[-1] = -s.sk.N[-1]; s.sk.flush(); return
        m, R, _ = pic("tr_under"); f, r = sh.wheels[0], sh.wheels[-1]; ti = sh.tub; ring = sh.lowp(np.linspace(0, 1, 49 if L == 0 else 21), 0.0)[:, :2] * [.994, .985]; O = []; ws = sorted(sh.wheels, reverse=True); k = 0
        for x, y in ring:                                    # plan of the underside with notches for the wheels
            if k < len(ws) and x < ws[k][0] + sh.ra and x > -9: xa, xb = ws[k][0] + sh.ra, ws[k][0] - sh.ra; yy = float(np.interp(xa, ring[::-1, 0], ring[::-1, 1])); O += [(xa, yy), (xa, ti), (xb, ti), (xb, float(np.interp(xb, ring[::-1, 0], ring[::-1, 1])))]; k += 1
            if any(abs(x - w[0]) <= sh.ra for w in ws): continue
            O.append((x, y))
        s.sk.flush(); zf = lambda x, y: sh.zb(x) + sh.under
        for sg in (1, -1): s.lid(zf, O, [], (.45, .9)[L], mat=m); Q = s.sk.P[-1]; s.sk.N[-1] = -s.sk.N[-1]; s.sk.F[-1] = s.sk.F[-1][:, ::-sg]; q = np.stack([(sh.xf - Q[:, 0]) / (sh.xf - sh.xr), .5 + sg * Q[:, 1] / 2 / .95], 1); s.sk.U[-1] = np.stack([R[0] + (R[2] - R[0]) * q[:, 0], R[1] + (R[3] - R[1]) * q[:, 1]], 1); Q[:, 1] *= sg; s.sk.flush(mirror=False)
        z = float(zf(0.0, 0.0))
        if L == 0:
            M = "@metal:rusty"; K = "@metal:dzinc"; ex = sh.xr + .17; mb.tube(bend([(f[0] - .1, .10, z - .015), (.3, .12, z - .02), (-.5, .12, z - .02), (r[0] + .55, .22, z - .01)], .1, 2), .028, M, 7); mb.box(r[0] + .30, r[0] + .72, .06, .38, z - .065, z + .03, M, bev=.03); mb.tube(bend([(r[0] + .30, .22, z - .01), (r[0] + .05, .30, z + .10), (r[0] - .30, .45, z + .02), (ex, .52, z + .045)], .08, 2), .024, M, 7)
            for xw, rr in (f, r): mb.tube([(xw, -.66, rr - .03), (xw, -.30, rr - .10), (xw, .30, rr - .10), (xw, .66, rr - .03)], .032, K, 7); [mb.cyl((xw - .02, sg * .56, rr - .06), (xw - .02, sg * .54, rr + .26), .045, "@metal:dsteel", 8) for sg in (-1, 1)]; [mb.tube([(xw - .02, sg * .52, rr - .05), (xw - .42, sg * .40, z)], .020, K, 6) for sg in (-1, 1)]
            mb.box(f[0] - .28, f[0] + .22, -.22, .20, z - .035, z + .02, "@metal:dzinc", bev=.02)
    def wheels(s, W=.215, style="a", y=None, back=False):
        for xw, r in s.sh.wheels:
            t = y or s.sh.track
            if s.L == 3: t = max(t, max(s.on(s.sh.lowf, s.bl, s.sh.side(xw + d, r + h))[0].y for d in (-.2, 0, .2) for h in (0, .15, .28)) + .014 - W / 2)          # the farthest body has no wheel arches: the wheels stand in front of it
            for sg in (1, -1):
                with s.mb.at((xw, sg * t, r), (0, 0, 0 if sg > 0 else 180)): s.wheel(xw, sg, r, W, style, back)
    def wheel(s, xw, sg, r, W, style, back=False): 
        with s.mb.at((0, 0, 0), (0, 37 * xw + 60 * sg, 0)): wheel(s.mb, style, r, W, back=back)
    def on(s, fn, box, a, out=0.0):
        """Frame on the surface: (position, normal)."""
        P, N = surf_normals(fn, np.array([a], float), box=box); return Vector(P[0] + N[0] * out), Vector(N[0])
    def handle(s, x, z, w=.19):
        """Door handle: a bar over a dark cup."""
        p, n = s.on(s.sh.lowf, s.bl, s.sh.side(x, z)); n = Vector((0, n.y, n.z)).normalized(); u = Vector((1, 0, 0)); v = n.cross(u) * -1; v = u.cross(n) * -1 if v.z < 0 else v; M = Matrix((( u.x, n.x, v.x, p.x), (u.y, n.y, v.y, p.y), (u.z, n.z, v.z, p.z), (0, 0, 0, 1)))
        with s.mb.mat(M): s.mb.box(-w * .30, w * .30, -.004, .0015, -.020, .020, "@m_black", faces="Y"); s.mb.box(-w / 2, w / 2, .012, .026, -.012, .012, "dp_paint_car", bev=.005); [s.mb.box(a - .014, a + .014, 0, .014, -.010, .010, "dp_paint_car", faces="xXzZ") for a in (-w / 2 + .016, w / 2 - .016)]
    def wiper(s, t0, t1, v0=.02, v1=.40, off=.012):
        """From (t0, v0) to (t1, v1) on the windshield; negative t = the car's right half."""
        t = np.linspace(t0, t1, 7); v = v0 + (v1 - v0) * np.linspace(0, 1, 7) ** .8; A = np.array([s.sh.cabt(abs(q), w) for q, w in zip(t, v)]); P, N = surf_normals(s.sh.cabf, A, box=s.bc); k = np.where(t < 0, -1.0, 1.0); P[:, 1] *= k; N[:, 1] *= k; P = P + N * off
        s.mb.tube([tuple(p) for p in P], .006, "@m_black", 5, lo=4)
    def plate(s, z, rear, w=.305, out=.006, name="lp_plate_a"):
        sg = -1 if rear else 1; q = [s.on(s.sh.lowf, s.bl, s.sh.nose(0.0, k, rear), out)[0].x * sg for k in np.linspace(z - w * .25, z + w * .25, 7)]; e = [s.on(s.sh.lowf, s.bl, s.sh.nose(w * .5, k, rear), out)[0].x * sg for k in (z - w * .2, z + w * .2)]; tilt = 0.0; p = Vector((sg * max(q), 0, z + w * .25))
        with s.mb.at((p.x, 0, z), (0, 0, 90 if rear else -90)):
            h = w * .5; s.mb.box(-w / 2 - .006, w / 2 + .006, -.02, 0, -h / 2 - .006, h / 2 + .006, "@charcoal"); front(s.mb, name, 0, -h / 2, .0015, w=w, h=h)

def warp(mb, fn, v0=0, f0=0, e=.004):
    """Bends everything built since vertex v0 / face f0 by fn((n, 3)) -> (n, 3); given normals follow the bend."""
    P = np.array(mb.V[v0:], float); mb.V[v0:] = [tuple(p) for p in fn(P).tolist()]; key = [k for k in mb.N if k >= f0]
    if not key: return
    I = np.concatenate([np.array(mb.F[k]) for k in key]) - v0; M = np.concatenate([np.array(mb.N[k], float) for k in key]); X = P[I]; J = np.stack([(fn(X + d) - fn(X - d)) / (2 * e) for d in np.eye(3) * e], -1); K = np.stack([np.cross(J[:, :, 1], J[:, :, 2]), np.cross(J[:, :, 2], J[:, :, 0]), np.cross(J[:, :, 0], J[:, :, 1])], -1)
    R = np.einsum("nij,nj->ni", K, M); R /= np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-9); i = 0
    for k in key: n = len(mb.N[k]); mb.N[k] = [tuple(v) for v in R[i:i + n].tolist()]; i += n
def drop(mb, test):
    """Removes faces for which test(material, corner points) holds; returns them as [(material, points)]."""
    keep, out = [], []
    for i, f in enumerate(mb.F): p = [Vector(mb.V[k]) for k in f]; (out.append((mb.M[i], p)) if test(mb.M[i], p) else keep.append(i))
    mb.N = {j: mb.N[i] for j, i in enumerate(keep) if i in mb.N}
    for k in ("F", "UV", "M", "S", "D", "W", "O", "L"): q = getattr(mb, k); setattr(mb, k, [q[i] for i in keep])
    return out
def shards(mb, faces, rng, size=.10, mat="dp_glass_car"):
    """Broken pane: the open edge of the removed faces keeps a crown of splinters."""
    E = {}; mid = sum((sum(p, Vector()) / len(p) for _, p in faces), Vector()) / max(1, len(faces))
    for _, p in faces:
        for a, b in zip(p, p[1:] + p[:1]): k = tuple(sorted((tuple(round(c, 4) for c in a), tuple(round(c, 4) for c in b)))); E[k] = None if k in E else (a, b)
    for e in E.values():
        if not e: continue
        a, b = e; n = max(1, round((b - a).length / .07)); q = [a.lerp(b, i / n) for i in range(n + 1)]
        for i in range(n):
            if rng.random() < .22: continue
            m = q[i].lerp(q[i + 1], rng.uniform(.2, .8)); t = m + (mid - m).normalized() * size * rng.uniform(.25, 1.0); mb.add([q[i], q[i + 1], t], [(0, 1, 2)], [[(0, 0), (.07, 0), (.03, .07)]], mat, 1)
