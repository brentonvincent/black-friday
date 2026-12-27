"""Additions of the second weapons artist to common.py (millimeters, +Y muzzle, +Z up, +X right).
  mold(g, "body", f, lo, hi, "polymer", vox=1.0, tris=3000)    soft molded solids (stocks, grips, toy shells) from a signed distance function f(points Nx3) -> mm
  s_box s_cap s_cyl s_ell s_ext s_rev s_grip + s_add s_sub s_and s_sym s_move s_rot s_grow   building blocks for f; k = blend radius
  swell(xs, vs)  soft width curve     s_path(points, radii)  curved bar     sym(half)  mirrored outline with corner radii     band(path, w, t)  strap / cable tie / belt with a flat section     cable(points, r)  smooth round cable     spline(points, step)
  tidy(g, cams)     call right before g.finish(): removes triangles nobody can ever see and gives surfaces near the player's eye more texture"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from common import *                                                 # noqa: F401,F403  (gun scripts import everything from here)
from common import _ob, _finish, _AX, bpy, BVHTree, Vector, Matrix
import bmesh, contextlib, io, traceback

_shared = sys.modules["common"]; _plain_bool = _shared._bool


def _named_bool(a, others, op, solver="MANIFOLD"):
    """The shared boolean, but a cutter that misses its target is reported with the line of the gun script."""
    t = io.StringIO()
    with contextlib.redirect_stdout(t): r = _plain_bool(a, others, op, solver)
    if "check the cutter" in t.getvalue(): w = [f for f in traceback.extract_stack() if os.path.basename(f.filename).startswith("b_") and f.name != "_named_bool"]; print(f"[weapons] boolean {op} did nothing: {os.path.basename(w[-1].filename)} line {w[-1].lineno}: {w[-1].line[:110]}")
    return r


_shared._bool = _named_bool


# ---------------------------------------------------------------- signed distances, vectorised over an (N, 3) array, negative inside
def s_box(lo, hi, r=1.0):
    c, h = (np.array(lo, float) + hi) / 2, (np.array(hi, float) - lo) / 2 - r
    def f(p): q = np.abs(p - c) - h; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def s_cap(a, b, r0, r1=None):
    """Round-ended bar, optionally tapering from r0 to r1."""
    a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; ab = b - a
    def f(p): t = np.clip((p - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (r0 + (r1 - r0) * t)
    return f


def s_cyl(a, b, r, e=1.0, r1=None):
    """Cylinder or cone between two points, edges rounded by e."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); w = (b - a) / L; r1 = r if r1 is None else r1
    def f(p):
        t = (p - a) @ w; q = np.linalg.norm(p - a - t[:, None] * w, axis=1); R = r + (r1 - r) * np.clip(t / L, 0, 1); d = np.stack([q - R + e, np.abs(t - L / 2) - L / 2 + e], 1)
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - e
    return f


def s_ell(c, rad):
    c, rad = np.array(c, float), np.array(rad, float)
    def f(p): q = (p - c) / rad; k = np.linalg.norm(q, axis=1); return k * (k - 1) / np.maximum(np.linalg.norm(q / rad, axis=1), 1e-6)
    return f


def poly_sdf(poly, q):
    """Signed distance of 2D points to a closed outline."""
    a = np.asarray(poly, float); b = np.roll(a, -1, 0); d = np.full(len(q), 1e18); s = np.ones(len(q))
    for i in range(len(a)):
        e = b[i] - a[i]; w = q - a[i]; t = np.clip(w @ e / max(e @ e, 1e-12), 0, 1); v = w - t[:, None] * e; d = np.minimum(d, v[:, 0] ** 2 + v[:, 1] ** 2)
        c1, c2 = q[:, 1] >= a[i, 1], q[:, 1] < b[i, 1]; c3 = e[0] * w[:, 1] > e[1] * w[:, 0]; s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def s_ext(pts, lo, hi, axis="X", r=2.0, half=None):
    """Extruded outline ((y, z), (x, z) or (x, y) corners with optional radius) with every edge rounded by r. half(p) = own half width per point, for swells and tapers."""
    P = fillet(pts, tol=.15); ix = {"X": (1, 2, 0), "Y": (0, 2, 1), "Z": (0, 1, 2)}[axis]
    def f(p):
        a = poly_sdf(P, p[:, ix[:2]]) + r; h = (hi - lo) / 2 if half is None else half(p); b = np.abs(p[:, ix[2]] - (lo + hi) / 2) - h + r
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
    return f


def s_rev(prof, at=(0, 0), axis="Y"):
    """Body of revolution from a closed (position, radius) outline that starts and ends on the axis."""
    P = fillet(prof, tol=.12); P = np.array(P + [(t, -r) for t, r in reversed(P) if r > 1e-6]) if min(p[1] for p in P) < 1e-6 else np.array(P); ix = {"Y": (0, 2, 1), "X": (1, 2, 0), "Z": (0, 1, 2)}[axis]
    return lambda p: poly_sdf(P, np.stack([p[:, ix[2]], np.hypot(p[:, ix[0]] - at[0], p[:, ix[1]] - at[1])], 1))


def _smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4


def s_add(*f, k=.01):
    def g(p):
        d = f[0](p)
        for q in f[1:]: d = _smin(d, q(p), k)
        return d
    return g


def s_sub(a, *b, k=.6):
    def g(p):
        d = a(p)
        for q in b: d = -_smin(-d, q(p), k)
        return d
    return g


def s_and(*f, k=.6):
    def g(p):
        d = f[0](p)
        for q in f[1:]: d = -_smin(-d, -q(p), k)
        return d
    return g


def s_sym(f): return lambda p: f(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1))                                          # mirrored over x = 0
def s_move(f, d): return lambda p: f(p - np.array(d, float))
def s_grow(f, d): return lambda p: f(p) - d


def s_rot(f, deg, axis="X", about=(0, 0, 0)):
    m = np.array(Matrix.Rotation(math.radians(deg), 3, axis)); c = np.array(about, float)
    return lambda p: f((p - c) @ m + c)


def s_grip(a, b, prof, p=2.5, e=3.0, soft=15):
    """Hand grip around the axis a -> b. prof = [(t 0..1, reach forward, reach back, half width), ...]; forward = perpendicular to the axis towards the muzzle. e = end rounding."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); w = (b - a) / L; f0 = np.array((0, 1.0, 0)) - w * w[1]; f0 /= np.linalg.norm(f0); T, F, B, W = np.array(prof, float).T; tt = np.linspace(0, 1, 65)
    def smooth(v): v = np.interp(tt, T, v); k = np.hanning(soft)[1:-1]; k /= k.sum(); return np.convolve(np.pad(v, (soft - 3) // 2, mode="edge"), k, "valid")
    F, B, W = smooth(F), smooth(B), smooth(W)
    def f(q):
        d = q - a; t = d @ w; s = np.clip(t / L, 0, 1); u, v = d @ f0, np.abs(q[:, 0] - a[0]); A = np.where(u > 0, np.interp(s, tt, F), np.interp(s, tt, B)); H = np.interp(s, tt, W); x, y = np.abs(u) / A + 1e-9, v / H + 1e-9
        k = (x ** p + y ** p) ** (1 / p); g = np.hypot(x ** (p - 1) / A, y ** (p - 1) / H) * k ** (1 - p); side = (k - 1) / np.maximum(g, 1e-6); return -_smin(-side, L / 2 - np.abs(t - L / 2), e)
    return f


def swell(xs, vs, soft=30.0, axis=1):
    """Smooth width along one axis for s_ext(half=...): values vs at positions xs, corners rounded over about `soft` mm."""
    t = np.linspace(xs[0] - 60, xs[-1] + 60, 800); v = np.interp(t, xs, vs); n = max(3, int(soft / (t[1] - t[0]))) | 1; k = np.hanning(n + 2)[1:-1]; k /= k.sum(); v = np.convolve(np.pad(v, n // 2, mode="edge"), k, "valid")
    return lambda p: np.interp(p[:, axis], t, v)


def s_path(pts, radii, k=3.0, step=6.0):
    """Round bar along a smooth 3D curve, radius given per point."""
    P = np.array(pts, float); q = spline(P, step); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); at = [d[np.argmin(np.linalg.norm(q - p, axis=1))] for p in P]; r = np.interp(d, at, radii); caps = [s_cap(q[i], q[i + 1], r[i], r[i + 1]) for i in range(len(q) - 1)]
    return s_add(*caps, k=k) if k else s_add(*caps)


def mold(g, part, f, lo, hi, mat, vox=1.0, tris=3000, bevel=0.0, cuts=(), **kw):
    """Mesh the distance function inside lo..hi, reduce it to about `tris` triangles and add it with exact smooth normals. Other arguments as Gun.add.
    cuts: solids taken away afterwards. Slots, wells and windows belong here: carved into the voxels their edges would fray."""
    lo = np.array(lo, float) - 2.1 * vox; n = np.ceil((np.array(hi, float) + 2.1 * vox - lo) / vox).astype(int) + 1
    B = 4; n = (n + B - 1) // B * B; nb = n // B; ax = [lo[k] + vox * np.arange(n[k]) for k in range(3)]                       # coarse blocks first: only those that can hold surface are measured finely
    mid = np.stack(np.meshgrid(*[ax[k].reshape(-1, B).mean(1) for k in range(3)], indexing="ij"), -1).reshape(-1, 3); dm = np.concatenate([f(q) for q in np.array_split(mid, max(1, len(mid) // 60000))]).astype(np.float32); near = np.argwhere((abs(dm) < 1.7 * vox * B * .5 * 1.8 + .4).reshape(nb))
    D = np.repeat(np.repeat(np.repeat(dm.reshape(nb), B, 0), B, 1), B, 2); off = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for q in np.array_split(near, max(1, len(near) // 1500)): I = (q[:, None] * B + off).reshape(-1, 3); D[tuple(I.T)] = f(lo + vox * I)
    S = D < 0; m = n - 1; cn = np.zeros(m, np.int8); acc = np.zeros((*m, 3), np.float32); quads = []; out = [w for w, t in zip(("-x", "+x", "-y", "+y", "-z", "+z"), (S[0], S[-1], S[:, 0], S[:, -1], S[:, :, 0], S[:, :, -1])) if t.any()]
    if out: raise ValueError(f"mold: shape reaches the border of its box at {out}")
    for k in range(3):                                               # every sign change along a grid edge gives one quad between the four cells around it
        a, s = np.moveaxis(D, k, 0), np.moveaxis(S, k, 0); hit = s[:-1] != s[1:]; ix = np.argwhere(hit); d0, d1 = a[:-1][hit], a[1:][hit]; o1, o2 = [q for q in range(3) if q != k]
        c0 = np.zeros((len(ix), 3), int); c0[:, k], c0[:, o1], c0[:, o2] = ix[:, 0], ix[:, 1], ix[:, 2]; pos = c0.astype(np.float32); pos[:, k] += d0 / (d0 - d1); C = []
        for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)): c = c0.copy(); c[:, o1] -= da; c[:, o2] -= db; np.add.at(cn, tuple(c.T), 1); np.add.at(acc, tuple(c.T), pos); C.append(c)
        quads.append(np.stack(C, 1))
    act = cn > 0; idx = np.full(m, -1); idx[act] = np.arange(act.sum()); V = (acc[act] / cn[act][:, None] * vox + lo).astype(float); F = np.concatenate([idx[tuple(np.moveaxis(q, 2, 0))] for q in quads])
    grad = lambda p, h=.35 * vox: np.stack([f(p + np.eye(3)[k] * h) - f(p - np.eye(3)[k] * h) for k in range(3)], 1) / (2 * h)
    for _ in range(3): G = grad(V); V -= np.clip(f(V), -vox, vox)[:, None] * G / np.maximum((G * G).sum(1, keepdims=True), .25)
    ob = _ob(V, F.tolist())
    if len(F) * 2 > tris:
        md = ob.modifiers.new("d", "DECIMATE"); md.ratio = tris / (len(F) * 2); md.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)
    if len(cuts): cut(ob, *cuts)
    kw.setdefault("hard", 178); kw.setdefault("limit", 58); s = g.add(part, ob, mat, wrap=None, **kw); N = grad(s["V"]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); N = N[s["T"]]; fn = np.cross(s["V"][s["T"][:, 1]] - s["V"][s["T"][:, 0]], s["V"][s["T"][:, 2]] - s["V"][s["T"][:, 0]])
    if len(cuts): fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); s["N"] = np.where((np.einsum("ijk,ik->ij", N, fn) > .6)[..., None], N, fn[:, None]); return s      # walls of the cuts are flat
    ok = np.einsum("ijk,ik->ij", N, fn) > 0; s["N"] = np.where(ok[..., None], N, s["N"]); return s


# ---------------------------------------------------------------- curves
def spline(pts, step=3.0, closed=False):
    """Smooth curve through 3D points, resampled about every `step` mm."""
    P = np.array(pts, float); n = len(P); out = []
    for i in range(n if closed else n - 1):
        q = (lambda k: P[k % n]) if closed else (lambda k: P[min(max(k, 0), n - 1)]); a, b, c, d = q(i - 1), q(i), q(i + 1), q(i + 2); k = max(1, round(np.linalg.norm(c - b) / step))
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(k) / k]
    if not closed: out.append(P[-1])
    return np.array(out)


def drag(path, sec, closed=False, up=(0, 0, 1)):
    """Drag a 2D outline (u sideways, v up) along a 3D path."""
    P = np.array(path, float); n = len(P); s = np.array(sec, float); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.array(up, float); u = u - T[0] * (u @ T[0])
    if np.linalg.norm(u) < 1e-3: u = np.cross(T[0], (1, .1, 0))
    R = []
    for i in range(n): u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); R.append(P[i] + s[:, :1] * np.cross(T[i], u) + s[:, 1:] * u)
    m = len(s); F = [[k * m + j, k * m + (j + 1) % m, ((k + 1) % n) * m + (j + 1) % m, ((k + 1) % n) * m + j] for k in range(n if closed else n - 1) for j in range(m)]
    return _ob(np.concatenate(R), F + ([] if closed else [list(range(m)), list(range(m * n - 1, m * (n - 1) - 1, -1))]))


def cable(pts, r, seg=8, step=4.0): return drag(spline(pts, step), ngon(0, 0, r, seg))
def wire(pts, r, seg=7, deg=20.0, far=20.0):
    """Cable with its points where it bends: one every `deg` degrees, on straight runs one every `far` mm."""
    P = spline(pts, .6); T = np.diff(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); keep = [0]; run = 0.0
    for j in range(1, len(P) - 1):
        run += .6
        if run > far or T[keep[-1]] @ T[j] < math.cos(math.radians(deg)): keep.append(j); run = 0.0
    if len(keep) > 2 and np.linalg.norm(P[keep[-1]] - P[-1]) < 1.2: keep.pop()
    return drag(P[keep + [len(P) - 1]], ngon(0, 0, r, seg))
def band(path, w, t, closed=True, up=(0, 0, 1)): return drag(path, [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], closed, up)


def sym(half, tol=.05):
    """Closed outline symmetric about the vertical axis from its right half, bottom to top; corners may carry a radius: (a, b, r)."""
    return fillet(list(half) + [(-q[0], *q[1:]) for q in reversed(half) if abs(q[0]) > 1e-6], tol=tol)


def flip(ob, axis="X"):
    """Mirror a solid in place (common.mirror keeps the original)."""
    m = mirror(ob, axis); delete(ob); return m


# ---------------------------------------------------------------- before finish()
def knob(at, r, length, n=14, axis="Y", depth=.6, both=False):
    """Small turned knob with grip flutes: looks like knurl_ring at a third of its triangles. The far end is chamfered, with both=True the near one too."""
    f = _AX[axis]; c = min(.6, length * .2); R = ([(0, -c), (c, 0)] if both else [(0, 0)]) + [(length - c, 0), (length, -c)]; m = 3 * n
    ang = [(2 * math.pi * (k + u) / n, d) for k in range(n) for u, d in ((-.27, 0), (.27, 0), (.5, depth))]
    v = [np.add(at, f(t, (r + e - d) * math.cos(a), (r + e - d) * math.sin(a))) for t, e in R for a, d in ang]; q = len(R)
    ob = _ob(v, [list(range(m)), [(q - 1) * m + k for k in reversed(range(m))]] + [[i * m + k, i * m + m + k, i * m + m + (k + 1) % m, i * m + (k + 1) % m] for i in range(q - 1) for k in range(m)])
    b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(ob.data); b.free(); return ob


def prop_views(g, lo, hi, face=1, dist=1.0):
    """Cameras that frame a prop whole: show (label side, three quarters), other (opposite side), near, over."""
    m = (np.array(lo) + np.array(hi)) / 2000; R = np.linalg.norm(np.array(hi) - np.array(lo)) / 2000; V = {}
    for n, d, k, f in (("show", (-.55, face * .95, .42), 1.0, 26), ("other", (.62, -face * .90, .50), 1.0, 26), ("near", (.30, face * 1.0, .22), .56, 26), ("over", (-.12, face * .42, 1.0), 1.0, 26), ("flat", (0, face, .02), .92, 26), ("side", (-1.0, face * .30, .42), .98, 26)): d = np.array(d) / np.linalg.norm(d); V[n] = dict(p=tuple((m + d * R * k * dist / math.sin(math.radians(f / 2))).tolist()), t=tuple(m.tolist()), fov=f)
    g.extra["views"] = V


def _spread(t, m, k):
    """More points of a big triangle: a grid, and a row just inside each edge (a rim of half a millimetre may be all that shows)."""
    for u in range(k + 1):
        for v in range(k + 1 - u): yield m + (t[0] * u / k + t[1] * v / k + t[2] * (k - u - v) / k - m) * .96
    for e in range(3):
        for u in np.linspace(.02, .98, k + 3): q = t[e] + (t[e - 1] - t[e]) * u; d = m - q; yield q + d * min(.3, .3 / max(1e-6, np.linalg.norm(d)))


def _heal(T, P, area, live):
    """A sliver beside a visible triangle stays: without it a pinhole can open along the edge."""
    long = np.linalg.norm(np.roll(P, 1, 1) - P, axis=2).max(1); thin = area / np.maximum(long, 1e-9) < .8; e = np.sort(np.stack([T, np.roll(T, -1, 1)], 2), 2).reshape(-1, 2); _, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    for _ in range(2):
        seen = np.zeros(inv.max() + 1, bool); seen[inv[live].reshape(-1)] = True; n = seen[inv].sum(1); live = live | (thin & (n > 0)) | ((area < 5) & (n > 1))
    return live


def tidy(g, cams=((-105, -300, 190), (0, -190, 135)), lo=.72, hi=1.25):
    """Remove triangles no ray can leave (per part, moving parts ignored) and weight texture density by what the cameras (gun mm) see."""
    rng = np.random.default_rng(3); H = rng.normal(size=(200, 3)); H /= np.linalg.norm(H, axis=1, keepdims=True); gone = total = 0
    keep = lambda s, m: s.update(T=s["T"][m], N=s["N"][m], G=s["G"][m])
    for key in g.parts:
        S = [s for s in g.solids if s["part"] == key]
        if not S: continue
        V, F, base = [], [], 0
        for s in S:                                                  # what lies behind glass can be seen
            if "glass" not in s["material"] or len(S) == 1: V.append(s["V"]); F.append(s["T"] + base); base += len(s["V"])
        tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()); eye = [np.array(c, float) for c in cams]
        for s in S:
            P = s["V"][s["T"]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(n, axis=1); n /= np.maximum(area, 1e-12)[:, None]; live = np.zeros(len(P), bool); see = np.zeros(len(P)); total += len(P)
            for i, t in enumerate(P):
                m = t.mean(0); D = H * np.where(H @ n[i] < 0, -1, 1)[:, None] + n[i] * .12; k = min(10, int(max(area[i] ** .5 / 4, np.linalg.norm(np.roll(t, 1, 0) - t, axis=1).max() / 10)) + 1)      # big and long triangles are tested in more places
                for q in (m, *(m + (t - m) * .93), *(m + (np.roll(t, 1, 0) + t - 2 * m) * .47), *(_spread(t, m, k) if k > 1 else ())):
                    o = Vector(q + n[i] * .02)
                    if any(tree.ray_cast(o, Vector(d), 3000)[0] is None for d in D): live[i] = True; break
                for c in eye:
                    d = c - m; L = np.linalg.norm(d); k = d @ n[i] / L
                    if k > .05 and tree.ray_cast(Vector(m + n[i] * .03), Vector(d), L)[0] is None: see[i] = max(see[i], min(1, .35 + .65 * min(1, 380 / L)))
            w = (see * area).sum() / max(area.sum(), 1e-9)
            if s["share"] is None:
                if live.any(): live = _heal(s["T"], P, area, live)
                if live.any() and not live.all(): gone += int((~live).sum()); keep(s, live); area = area[live]
            s["see"] = w
    top = {}
    for s in g.solids:
        if s["share"] is not None: top[s["share"]] = max(top.get(s["share"], 0), s["see"])
    for s in g.solids: s["uvs"] *= lo + (hi - lo) * min(1.0, 1.7 * top.get(s["share"], s["see"]))
    if os.environ.get("BF_STATS"):
        n = {}
        for s in g.solids: k = (s["part"], s["tag"], s["mat"]); n[k] = n.get(k, 0) + len(s["T"])
        for k, v in sorted(n.items(), key=lambda x: -x[1])[:22]: print(f"[weapons]   {v:6d}  {k}")
    print(f"[weapons] {g.name}: dropped {gone} hidden triangles of {total}")
