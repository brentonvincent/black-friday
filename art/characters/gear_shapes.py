"""Black Friday - shapes for gear, wrapped with the flat pieces that gear_sheet.py draws. Runs inside Blender (from gear_shapes import * also brings gear_common).

    a = Atlas("ga_soft")                                                   # gear_src/ga_soft.json knows where every piece lies
    vest = torso(f.surface())                                              # smooth body shape without folds, for stiff layers
    f.add(a.pillow("pouch_mag", .085, .15, .035, m, on(vest, (0, .2, 1.2))), "piece")
Sizes in metres. A shape is modelled lying down (x right, y up, z out of the surface) and set into place by a 4x4 matrix: on(surface, point, up), at(point, out, up).
"""
import json
from gear_common import *


def at(p, out=(0, 1, 0), up=(0, 0, 1), turn=0., lift=0.):
    """Matrix for a shape at p whose front looks along `out`."""
    F = frame_on(p, out, up); c, s = np.cos(turn), np.sin(turn); r, n, u = F[:, 0], F[:, 1], F[:, 2]; M = np.eye(4); M[:3, 0] = r * c + u * s; M[:3, 1] = u * c - r * s; M[:3, 2] = n; M[:3, 3] = np.asarray(p, float) + n * lift
    if np.linalg.det(M[:3, :3]) < 0: M[:3, 0] *= -1
    return M


def on(surf, p, up=(0, 0, 1), turn=0., lift=0., out=None):
    """The same, standing on a surface at the point closest to p. With out (direction it looks to) p is meant like (x, .3, z) = "this x and z, y from the surface in front", (.3, y, z) = from the right side, (0, -.3, z) = from behind."""
    if out is not None:
        o, p = unit(out), np.asarray(p, float); k = int(np.argmax(np.abs(p[:2]))); e = np.zeros(3); e[k] = np.sign(p[k]) or 1.; q, n, _ = surf.ray(p * (1 - np.abs(e)) + e * .5, -e, .5) if abs(p[k]) >= .22 else surf.ray(p + o * .4, -o, 1.)
        if q is None: q, n, _ = surf.near(p); print(f"[gear] nothing hit at {np.round(p, 3)}, nearest point {np.round(q, 3)} taken")
        n = unit(n + 2 * o)
    else: q, n, _ = surf.near(p)
    return at(q, n, up, turn, lift)


def place(P, M): P = np.asarray(P, float); return P @ M[:3, :3].T + M[:3, 3]
def spline(P, n):
    """n points along a smooth curve through P, evenly spaced."""
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False): a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.array(o + [P[-1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, o[:, k]) for k in range(P.shape[1])], 1)


def outward(ob, c=None):
    """Turns the faces so that they look away from c (default: the middle of the object)."""
    P = points(ob); c = P.mean(0) if c is None else np.asarray(c, float); s = sum(np.dot(np.array(p.normal), np.array(p.center) - c) * p.area for p in ob.data.polygons)
    if s < 0: ob.data.flip_normals()
    return ob


class Atlas:
    def __init__(s, sheet): s.p = json.load(open(f"{HERE}/gear_src/{sheet}.json")); s.sheet = sheet
    def uv(s, piece, x, y): d = s.p[piece]; x, y = np.asarray(x, float), np.asarray(y, float); return np.stack([(0. if d["tile"] else d["u"]) + x * d["s"], d["v"] + y * d["s"]], -1)

    # ---------------------------------------------------------------- pieces with a front and walls
    def _rings(s, name, piece, rings, inner, M, m, top=None):
        """rings: [(points n x 2, depth, uv n x 2)] from outside in; inner: (points, faces, depths, uv) closes the front."""
        P, UV, F = [], [], []; n = len(rings[0][0])
        for p, d, u in rings: P.append(np.c_[p, np.broadcast_to(d, len(p))]); UV.append(u)
        for k in range(len(rings) - 1): F += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
        o = (len(rings) - 1) * n; ip, if_, iu = inner; P.append(ip); UV.append(iu); b = len(rings) * n; idx = lambda i: o + i if i < n else b + i - n; F += [tuple(idx(i) for i in f) for f in if_]; P = np.concatenate(P); return obj(name, place(P, M), F, s.uv(piece, *np.concatenate(UV).T), m)

    def pillow(s, piece, w, h, d, m, M, r=.010, puff=.004, nx=3, ny=4, taper=0., sag=0., root=.004, name=None, surf=None):
        """Pouch or pad: front w x h, d thick, rounded edge r, front bulging by puff. The piece shows the front in its middle and the four sides around it (size at least w + 2 d, h + 2 d). taper = how much narrower the front is than the root; surf bends it over that surface."""
        gx, gy = np.linspace(-1, 1, nx + 1) * (w / 2 - r), np.linspace(-1, 1, ny + 1) * (h / 2 - r); edge = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
        c = np.array([(gx[i], gy[j]) for i, j in edge]); out = np.array([((i == nx) * 1. - (i == 0) * 1., (j == ny) * 1. - (j == 0) * 1.) for i, j in edge]); L = np.linalg.norm(out, axis=1, keepdims=True); o1 = out / L; rim = c + o1 * r; k = 1 - taper; wall = d - r; dome = lambda q: puff * np.prod(np.clip(1 - (q / np.array((w / 2, h / 2))) ** 2, 0, 1), axis=1)
        rings = [(rim, -root, rim + o1 * (wall + root)), (rim * (1 - .3 * taper), wall * .55, rim + o1 * wall * .45), (rim * k, wall, rim), (c * k + o1 * r * .62, d - r * .22, c + o1 * r * .55), (c * k, d + dome(c), c)]; pos = {e: i for i, e in enumerate(edge)}; ip, iu = [], []
        for j in range(1, ny):
            for i in range(1, nx): q = np.array((gx[i], gy[j])); pos[i, j] = len(edge) + len(ip); iu.append(q); ip.append((*(q * k), d + dome(q[None])[0]))
        f = [(pos[i, j], pos[i + 1, j], pos[i + 1, j + 1], pos[i, j + 1]) for i in range(nx) for j in range(ny)]; rings = [(p, z if np.ndim(z) else np.full(len(p), z), u) for p, z, u in rings]
        if sag: rings = [(p, z + sag * np.clip(z / d, 0, 1) * np.clip(.5 - p[:, 1] / h, 0, 1), u) for p, z, u in rings]; ip = [(a, b, z + sag * np.clip(.5 - b / h, 0, 1)) for a, b, z in ip]
        ob = s._rings(name or piece, piece, rings, (np.array(ip).reshape(-1, 3), f, np.array(iu).reshape(-1, 2)), M, m); return s.bend(ob, M, surf, d) if surf else ob

    def plate(s, piece, outline, d, m, M, bevel=.0015, back=False, curve=0., name=None, root=.002, surf=None):
        """Stiff plate cut from the piece along `outline` (metres in the piece), d thick with a beveled edge. curve = bend around y (metres of depth lost at the outline's half width)."""
        Q = np.asarray(outline, float)
        if np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]) < 0: Q = Q[::-1]
        n = len(Q); e = np.roll(Q, -1, 0) - Q; e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12; no = np.stack([e[:, 1], -e[:, 0]], 1); nv = no + np.roll(no, 1, 0); nv /= np.maximum((nv * no).sum(1, keepdims=True), .35); c = Q - nv * bevel; F = [(2 * n + a, 2 * n + b, 2 * n + c_) for a, b, c_ in _ears(c)]; P = np.concatenate([np.c_[Q, np.full(n, -root)], np.c_[Q, np.full(n, d - bevel)], np.c_[c, np.full(n, d)]]); U = np.concatenate([Q + nv * (d + root) * .5, Q, c])
        F += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)]
        if back: F += [tuple(reversed(f)) for f in _ears(Q)]
        if curve: hw = np.abs(Q[:, 0]).max(); P[:, 2] -= curve * (P[:, 0] / hw) ** 2
        ob = obj(name or piece, place(P, M), F, s.uv(piece, *U.T), m); bevel_normals(ob); return s.bend(ob, M, surf, d) if surf else ob

    def bend(s, ob, M, surf, d, reach=.10):
        """Lets a lying shape follow the surface below it: every point is pushed by the height of the surface there against the tangent plane."""
        P = points(ob); Mi = np.linalg.inv(M); L = place(P, Mi); n = M[:3, 2]
        for i in range(len(P)):
            q = place(np.array([[L[i, 0], L[i, 1], 0.]]), M)[0]; h, hn, l = surf.ray(q + n * reach, -n, 2 * reach)
            if h is not None: P[i] += n * (reach - l)
        set_points(ob, P); return ob

    # ---------------------------------------------------------------- surfaces from a grid of points
    def grid(s, piece, P, X, Y, m, thick=0., name=None, out=None, closed=False, rim=True, edge=0.):
        """P[rows, columns, 3] with the place X, Y (metres) of every point in the piece. thick > 0: gets an edge that goes inward. closed: columns run around."""
        P = np.asarray(P, float); ny, nx = P.shape[:2]; X, Y = np.broadcast_to(X, (ny, nx)).astype(float), np.broadcast_to(Y, (ny, nx)).astype(float); idx = np.arange(nx * ny).reshape(ny, nx); F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(ny - 1) for i in range(nx - 1)]; V = P.reshape(-1, 3); U = np.stack([X, Y], -1).reshape(-1, 2); du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; c = np.asarray(out, float) if out is not None else None
        if c is not None and (N * (P - c)).sum() < 0: N = -N; F = [f[::-1] for f in F]
        if thick:
            b = [(0, i) for i in range(nx)] + [(j, nx - 1) for j in range(1, ny)] + [(ny - 1, i) for i in range(nx - 2, -1, -1)] + [(j, 0) for j in range(ny - 2, 0, -1)]
            if closed: runs = [[(0, i) for i in range(nx)], [(ny - 1, i) for i in range(nx - 1, -1, -1)]]
            else: runs = [b + b[:1]]
            flip = c is not None and len(F) and F[0][0] != idx[0, 0]
            for run in runs:
                k = len(V); A = np.array([P[q] for q in run]); B = np.array([P[q] - N[q] * thick for q in run]); a = np.array([(X[q], Y[q]) for q in run]); cen = np.array([X.mean(), Y.mean()]); inn = a + (cen - a) / (np.linalg.norm(cen - a, axis=1, keepdims=True) + 1e-9) * min(thick, .004); V = np.concatenate([V, A, B]); U = np.concatenate([U, a, inn]); r = len(run); F += [((k + i, k + r + i, k + r + i + 1, k + i + 1) if not flip else (k + i, k + i + 1, k + r + i + 1, k + r + i)) for i in range(r - 1)]
        ob = obj(name or piece, V, F, s.uv(piece, *U.T), m); return ob

    def strap(s, piece, path, m, surf=None, width=.025, lift=.0006, thick=.0022, step=.022, n=None, x0=0., up=None, name=None, slack=0., y0=0.):
        """Band along a path; with a surface it lies on it. The piece is a tile strip (runs along x). n = number of sections; slack lets it hang free between its ends."""
        P = np.asarray(path, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = n or max(2, int(round(L / step))); C = spline(P, n + 1) if len(P) > 2 else P[:1] + (P[1:] - P[:1]) * np.linspace(0, 1, n + 1)[:, None]; N = np.zeros_like(C)
        if surf is not None:
            for _ in range(2):
                for i in range(n + 1): q, no, d = surf.near(C[i]); C[i] = q + no * lift; N[i] = no
                N = np.stack([np.convolve(np.pad(N[:, k], 1, "edge"), (.25, .5, .25), "valid") for k in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
            D = np.stack([np.convolve(np.pad(C[:, k], 1, "edge"), (.25, .5, .25), "valid") for k in range(3)], 1); C[1:-1] = np.where(((D - C) * N).sum(1, keepdims=True) > 0, D, C)[1:-1]     # tight: spans hollows, never sinks in
        else: N[:] = unit(up if up is not None else (0, 0, 1))
        if slack: C[:, 2] -= slack * np.sin(np.linspace(0, np.pi, n + 1))
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; W = np.cross(T, N); W /= np.linalg.norm(W, axis=1, keepdims=True) + 1e-12; N = np.cross(W, T); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))] + x0; w = width / 2; row = [(-w, 0, -w), (-w * .96, thick, -w * .93), (w * .96, thick, w * .93), (w, 0, w)]; V, U = [], []
        for y, z, v in row: V.append(C + W * y + N * z); U.append(np.stack([l, np.full(len(l), v + y0)], 1))
        k = n + 1; F = [(a * k + i, a * k + i + 1, (a + 1) * k + i + 1, (a + 1) * k + i) for a in range(3) for i in range(n)]; ob = obj(name or piece, np.concatenate(V), F, s.uv(piece, *np.concatenate(U).T), m); q = ob.data.polygons[n + n // 2]
        if np.dot(np.array(q.normal), N[n // 2]) < 0: ob.data.flip_normals()
        return ob

    # ---------------------------------------------------------------- round things
    def lathe(s, parts, M, n=16, name="round", arc=None, hard=True):
        """parts = [(piece, m, profile [(radius, height)], how)]; how "side": x runs around, y along the profile; "disc": seen from the front. Heights along the matrix' z."""
        obs = []; a = np.linspace(*(arc or (0, 2 * np.pi)), n + 1)
        for piece, m, prof, how in parts:
            pr = np.asarray(prof, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]; R_, A = np.meshgrid(pr[:, 0], a, indexing="ij"); H = np.meshgrid(pr[:, 1], a, indexing="ij")[0]; P = np.stack([R_ * np.cos(A), R_ * np.sin(A), H], -1); d = s.p[piece]
            if how == "disc": X, Y = R_ * np.cos(A), R_ * np.sin(A)
            else: X = (A / (a[-1] - a[0]) - .5 - a[0] / (a[-1] - a[0])) * (d["w"] if not d["tile"] else np.round(2 * np.pi * pr[:, 0].max() / .01) * .01); Y = np.broadcast_to((L - L[-1] / 2)[:, None], A.shape)
            V, F = [], []; k = n + 1; r = len(pr); V = P.reshape(-1, 3); U = np.stack([X, Y], -1).reshape(-1, 2)
            for j in range(r - 1):
                for i in range(n):
                    q = (j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)
                    if pr[j, 0] < 1e-6: q = (j * k + i, (j + 1) * k + i + 1, (j + 1) * k + i)
                    elif pr[j + 1, 0] < 1e-6: q = (j * k + i, j * k + i + 1, (j + 1) * k + i)
                    F.append(q)
            ob = obj(name, place(V, M), F, s.uv(piece, *U.T), m); b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-6); b.normal_update(); b.to_mesh(ob.data); b.free(); obs.append(ob)
        ob = join(obs, name); outward(ob); bevel_normals(ob) if hard else None; return ob

    def tube(s, piece, path, r, m, n=8, step=.02, closed_ends=False, name=None, x0=0., wave=None):
        """Hose or cord: the piece is a tile strip whose height is the way around (2 pi r)."""
        P = np.asarray(path, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); k = max(3, int(round(L / step)) + 1); C = spline(P, k); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); V, U = [], []; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))] + x0; h = s.p[piece]["h"]
        for i in range(k):
            u = u - T[i] * np.dot(u, T[i]); u /= np.linalg.norm(u); v = np.cross(T[i], u); q = r if wave is None else r * (1 + wave * (i % 2))
            for j in range(n + 1): a = j / n * 2 * np.pi; V.append(C[i] + (u * np.cos(a) + v * np.sin(a)) * q); U.append((l[i], (j / n - .5) * h * .98))
        F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(k - 1) for j in range(n)]; ob = obj(name or piece, V, [f[::-1] for f in F], s.uv(piece, *np.array(U).T), m); q = ob.data.polygons[0]; c = C[:2].mean(0)
        if np.dot(np.array(q.normal), np.array(q.center) - c) < 0: ob.data.flip_normals()
        return ob


def _ears(P):
    """Triangles of a simple outline (counter-clockwise)."""
    P = np.asarray(P, float); I = list(range(len(P))); out = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); guard = 0
    while len(I) > 3 and guard < 5000:
        best = None
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]; A, B_, C = P[a], P[b], P[c]
            if cr(A, B_, C) <= 1e-12: continue
            if any(cr(A, B_, P[q]) >= -1e-12 and cr(B_, C, P[q]) >= -1e-12 and cr(C, A, P[q]) >= -1e-12 for q in I if q not in (a, b, c)): continue
            e = [np.linalg.norm(A - B_), np.linalg.norm(B_ - C), np.linalg.norm(C - A)]; score = max(e) ** 2 / cr(A, B_, C)
            if best is None or score < best[0]: best = (score, k, (a, b, c))
        if best is None: break
        out.append(best[2]); I.pop(best[1]); guard += 1
    if len(I) == 3: out.append(tuple(I))
    return out


def bevel_normals(ob, angle=38.):
    """Edges sharper than `angle` keep hard shading (the corners are split in the exported mesh)."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); c = np.radians(angle)
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.) > c)
    bm.to_mesh(me); bm.free(); return ob


def mirror(ob, name=None):
    """Copy for the other side (x to -x)."""
    o = ob.copy(); o.data = ob.data.copy(); o.name = name or ob.name + "_l"; bpy.context.scene.collection.objects.link(o); P = points(o); P[:, 0] *= -1; set_points(o, P); o.data.flip_normals(); return o


# ================================================================ stiff layers around the trunk and the head
_trunk = {}
def trunk(parts=("shirt", "trousers"), w=.208):
    """The clothes without sleeves: in the bind pose the arms hang beside the chest and would catch every ray from the side."""
    k = (tuple(parts), w)
    if k not in _trunk: s = body(parts); c = np.array([s.V[list(f)].mean(0) for f in s.F]); _trunk[k] = Surface(s.V, [f for f, q in zip(s.F, c) if abs(q[0]) < (w if q[2] < 1.40 else w - .012)])
    return _trunk[k]


def around(surf, phi, z, c=(0, -.008), off=.0, stiff=8, reach=.5, base=None):
    """Smooth hull of a surface in cylinder form: for every angle phi (0 = front, + = the person's right) and height z the distance from the axis, folds bridged. Returns points [z, phi, 3]."""
    phi, z = np.asarray(phi, float), np.asarray(z, float); cy = c if np.ndim(c[1]) else c; r = np.zeros((len(z), len(phi)))
    for j, h in enumerate(z):
        for i, a in enumerate(phi):
            d = np.array((np.sin(a), np.cos(a), 0)); o = np.array((c[0], c[1], h)); q, _, l = surf.ray(o + d * reach, -d, reach); r[j, i] = reach - l if q is not None else np.nan
    for j in range(len(z)):
        bad = np.isnan(r[j]); r[j, bad] = np.interp(phi[bad], phi[~bad], r[j, ~bad]) if (~bad).any() else np.nan
    bad = np.isnan(r[:, 0]); r[bad] = r[~bad][np.abs(z[~bad][None] - z[bad][:, None]).argmin(1)] if bad.any() else r[bad]; R0 = r.copy(); k = np.array((.25, .5, .25)); sm = lambda A: (lambda B_: np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, "edge"), k, "valid"), 0, B_))(np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, "edge"), k, "valid"), 1, A))
    for _ in range(stiff): r = np.maximum(sm(r), R0) if _ < stiff - 2 else .5 * sm(r) + .5 * r
    r = np.maximum(r, R0 - .0015) + off; A, H = np.meshgrid(phi, z); return np.stack([c[0] + r * np.sin(A), c[1] + r * np.cos(A), H], -1)


def arc_x(P):
    """Metres along the columns of a grid, 0 in the middle: the x of the piece that covers it."""
    d = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0); l = np.r_[0, np.cumsum(d)]; return l - l[-1] / 2


def hull(P, X=None): return Surface(P.reshape(-1, 3), [(j * P.shape[1] + i, j * P.shape[1] + i + 1, (j + 1) * P.shape[1] + i + 1, (j + 1) * P.shape[1] + i) for j in range(P.shape[0] - 1) for i in range(P.shape[1] - 1)])
