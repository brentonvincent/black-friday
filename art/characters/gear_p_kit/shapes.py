"""Shapes for the players' gear (numpy). A Mesh has V (points), F (triangles) and UV (metres on the unrolled surface, per corner). Person faces +Y, right side = +X, Z up, bind pose.
Every shape function takes a detail value: small for the game mesh, large for the fine mesh the textures are baked from."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.dirname(HERE); SRC = os.path.join(HERE, "src")
for p in (HERE, CH):
    if p not in sys.path: sys.path.insert(0, p)
V3 = lambda *a: np.array(a, float); unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1)); lerp = lambda a, b, t: np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t


class Mesh:
    """part: number of the thing a face belongs to (set by the outermost merge), so that paint can tell a blade from its handle."""
    def __init__(s, V, F, UV, part=None): s.V, s.F, s.UV, s.part = np.asarray(V, float), np.asarray(F, np.int64), np.asarray(UV, float), part

    def moved(s, M=None, t=(0, 0, 0), k=1.): V = s.V * k; V = V @ np.asarray(M, float).T if M is not None else V; return Mesh(V + np.asarray(t, float), s.F, s.UV, s.part)

    def flipped(s): return Mesh(s.V, s.F[:, ::-1], s.UV[:, ::-1], s.part)

    def mirrored(s): return Mesh(s.V * (-1, 1, 1), s.F[:, ::-1], s.UV[:, ::-1], s.part)

    def warp(s, f): return Mesh(f(s.V), s.F, s.UV, s.part)


def merge(ms):
    """Several meshes as one; their unrolled pieces are put side by side. part = place in the list."""
    V, F, U, K, n, x = [], [], [], [], 0, 0.
    for i, m in enumerate(ms): lo = m.UV.reshape(-1, 2).min(0); hi = m.UV.reshape(-1, 2).max(0); V.append(m.V); F.append(m.F + n); U.append(m.UV - lo + (x, 0)); K.append(np.full(len(m.F), i)); n += len(m.V); x += hi[0] - lo[0] + .004
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(K))


def lattice(P, closed=False, uv=None, skip=None, out=None):
    """Points P (rows, columns, 3) -> Mesh. closed: last column joins the first. uv: (rows, columns [+1 if closed], 2) in metres, else from the lengths of rows and columns. out: a point inside; faces are turned away from it."""
    P = np.asarray(P, float); nv, nu = P.shape[:2]; Q = np.concatenate([P, P[:, :1]], 1) if closed else P; mu = Q.shape[1]
    if uv is None: du = np.linalg.norm(np.diff(Q, axis=1), axis=2); dv = np.linalg.norm(np.diff(Q, axis=0), axis=2); u = np.r_[0, np.cumsum(du.mean(0))]; w = du.sum(1) / max(du.sum(1).max(), 1e-9); v = np.r_[0, np.cumsum(dv.mean(1))]; U, Vv = np.meshgrid(u, v); U = u[-1] / 2 + (U - u[-1] / 2); uv = np.stack([U, Vv], -1)
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(mu - 1), indexing="ij"); i, j = i.reshape(-1), j.reshape(-1)
    if skip is not None: k = ~np.asarray(skip).reshape(-1); i, j = i[k], j[k]
    ix = lambda a, b: a * nu + b % nu; F = np.concatenate([np.stack([ix(i, j), ix(i, j + 1), ix(i + 1, j + 1)], 1), np.stack([ix(i, j), ix(i + 1, j + 1), ix(i + 1, j)], 1)]); U = np.concatenate([np.stack([uv[i, j], uv[i, j + 1], uv[i + 1, j + 1]], 1), np.stack([uv[i, j], uv[i + 1, j + 1], uv[i + 1, j]], 1)]); V = P.reshape(-1, 3)
    k = np.array([len(set(f)) == 3 for f in F.tolist()]); F, U = F[k], U[k]; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ok = np.linalg.norm(n, axis=1) > 1e-13; F, U, n = F[ok], U[ok], n[ok]; m = Mesh(V, F, U)
    if out is not None:
        o = np.asarray(out, float) if not callable(out) else out(V[F].mean(1))
        if (n * (V[F].mean(1) - o)).sum() < 0: m = m.flipped()
    return m


def ears(P):
    """Triangles of a simple flat outline."""
    n = len(P); idx = list(range(n)); area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); T = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if area < 0: idx = idx[::-1]
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1; best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; s = cr(P[a], P[b], P[c])
            if s <= 1e-14: continue
            if any(cr(P[a], P[b], P[p]) >= -1e-14 and cr(P[b], P[c], P[p]) >= -1e-14 and cr(P[c], P[a], P[p]) >= -1e-14 for p in idx if p not in (a, b, c)): continue
            q = s / (np.linalg.norm(np.subtract(P[a], P[c])) + 1e-9) ** 2
            if best is None or q > best[0]: best = (q, k)
        k = best[1] if best else 0; T.append((idx[k - 1], idx[k], idx[(k + 1) % len(idx)])); idx.pop(k)
    T.append(tuple(idx)); return T if area > 0 else [t[::-1] for t in T]


def lathe(prof, n=12, cap0=True, cap1=True, a0=0., squash=(1., 1.)):
    """Profile [(radius, height)] turned around Z. Ends are closed with discs."""
    prof = np.asarray(prof, float); a = a0 + np.arange(n) / n * 2 * np.pi; P = np.stack([prof[:, :1] * np.cos(a)[None] * squash[0], prof[:, :1] * np.sin(a)[None] * squash[1], np.repeat(prof[:, 1:], n, 1)], -1); r = prof[:, 0].max(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; uv = np.stack(np.meshgrid(np.arange(n + 1) / n * 2 * np.pi * r * np.mean(squash), s), -1); m = [lattice(P, True, uv, out=lambda c: np.stack([c[:, 0] * 0, c[:, 1] * 0, c[:, 2]], 1))]
    for on, k, sg in ((cap0, 0, -1), (cap1, -1, 1)):
        if on and prof[k, 0] > 1e-6: ring = P[k]; c = ring.mean(0); Vc = np.concatenate([ring, c[None]]); F = np.array([(i, (i + 1) % n, n) for i in range(n)]); F = F if (sg > 0) else F[:, ::-1]; d = Mesh(Vc, F, Vc[F][..., :2] * (1, sg) * (1, 1)); nz = np.cross(Vc[F[0, 1]] - Vc[F[0, 0]], Vc[F[0, 2]] - Vc[F[0, 0]])[2]; m.append(d if nz * sg > 0 else d.flipped())
    return merge(m) if len(m) > 1 else m[0]


def frames_along(C, up=(0, 0, 1)):
    """Turning-free frames along a path: tangent, side, up."""
    C = np.asarray(C, float); T = unit(np.gradient(C, axis=0)); u = np.asarray(up, float); S, U = [], []; u = u - T[0] * (u @ T[0]); u = unit(u)
    for t in T: u = unit(u - t * (u @ t)); U.append(u); S.append(np.cross(t, u))
    return T, np.array(S), np.array(U)


def sweep(path, section, up=(0, 0, 1), scale=None, caps=True, closed_path=False):
    """A flat outline (closed, [(side, up)]) moved along a path. scale: size factor per path point."""
    C = np.asarray(path, float); T, S, U = frames_along(C, up); sec = np.asarray(section, float); k = np.ones(len(C)) if scale is None else np.asarray(scale, float); P = C[:, None] + (S[:, None] * sec[None, :, :1] + U[:, None] * sec[None, :, 1:]) * k[:, None, None]
    if closed_path: P = np.concatenate([P, P[:1]]); C = np.concatenate([C, C[:1]])
    m = [lattice(P, True, out=lambda c: C[np.argmin(np.linalg.norm(c[:, None] - C[None], axis=2), 1)])]
    if caps and not closed_path:
        for e, sg in ((0, -1), (-1, 1)):
            t = ears(sec.tolist()); F = np.array(t); n = np.cross(P[e][F[0, 1]] - P[e][F[0, 0]], P[e][F[0, 2]] - P[e][F[0, 0]]); d = Mesh(P[e], F, sec[F] * (1, 1)); m.append(d if (n @ T[e]) * sg > 0 else d.flipped())
    return merge(m) if len(m) > 1 else m[0]


def circle(r, n, e=1.): a = np.arange(n) / n * 2 * np.pi; return np.stack([r * np.cos(a), r * e * np.sin(a)], 1)


def rrect(w, h, r, n=3):
    """Rounded rectangle, n segments per corner (n = 0: cut corners)."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in np.radians(a0 + np.linspace(0, 90, n + 2 if n else 2)): out.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(out)


def inset(P, d):
    """Closed outline moved inward by d."""
    P = np.asarray(P, float); a, b = np.roll(P, 1, 0), np.roll(P, -1, 0); ar = (P[:, 0] * b[:, 1] - b[:, 0] * P[:, 1]).sum(); e1, e2 = unit(P - a), unit(b - P); n1, n2 = np.stack([-e1[:, 1], e1[:, 0]], 1), np.stack([-e2[:, 1], e2[:, 0]], 1); n = unit(n1 + n2); k = 1 / np.maximum((n * n1).sum(1), .35); return P + n * (d * k)[:, None] * (1 if ar > 0 else -1)


def prism(outline, depth, bevel=.001, seg=1, back=True):
    """Outline in the XZ plane (x, z), front face toward +Y at y = depth / 2, rounded edges. Front, back and rim are separate pieces on the texture."""
    O = np.asarray(outline, float); ar = (O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1]).sum(); O = O if ar > 0 else O[::-1]; prof = []                       # (inset, y)
    for a in np.radians(np.linspace(0, 90, seg + 1)): prof.append((bevel * (1 - np.sin(a + 0)), depth / 2 - bevel * (1 - np.cos(a))))
    prof = [(bevel * (1 - np.sin(a)), depth / 2 - bevel * (1 - np.cos(a))) for a in np.radians(np.linspace(0, 90, seg + 1))]; rows = prof + ([(i, -y) for i, y in prof[::-1]] if back else [(0., -depth / 2)]); R = []
    for i, y in rows: q = inset(O, i) if i > 1e-9 else O; R.append(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    R = np.array(R); c = O.mean(0); rim = lattice(R, True); n = np.cross(rim.V[rim.F[:, 1]] - rim.V[rim.F[:, 0]], rim.V[rim.F[:, 2]] - rim.V[rim.F[:, 0]])
    # the rim must look outward: test with the outline's own normals
    e = np.roll(O, -1, 0) - O; on = np.stack([e[:, 1], -e[:, 0]], 1); k = rim.F[:, 0] % len(O); rim = rim if (n[:, [0, 2]] * on[k]).sum() > 0 else rim.flipped(); m = [rim]; T = np.array(ears(R[0][:, [0, 2]].tolist())); f = Mesh(R[0], T, R[0][T][..., [0, 2]] * (-1, 1)); ny = np.cross(R[0][T[0, 1]] - R[0][T[0, 0]], R[0][T[0, 2]] - R[0][T[0, 0]])[1]; m.append(f if ny > 0 else f.flipped())
    if back: b = Mesh(R[-1], T, R[-1][T][..., [0, 2]]); ny = np.cross(R[-1][T[0, 1]] - R[-1][T[0, 0]], R[-1][T[0, 2]] - R[-1][T[0, 0]])[1]; m.append(b if ny < 0 else b.flipped())
    return merge(m)


def rbox(w, d, h, r=.002, seg=1, bulge=0., back=True, n=1):
    """Box with rounded edges: width X, depth Y, height Z, centred. Front face (+Y) and the four sides hang together on the texture; the back is a piece of its own. bulge: how far the front swells. n: extra cuts per side."""
    lin = lambda s: np.unique(np.concatenate([-s / 2 + r * (1 - np.cos(np.radians(np.linspace(0, 90, seg + 1)))) * 1., np.linspace(-s / 2 + r, s / 2 - r, n + 1), s / 2 - r * (1 - np.cos(np.radians(np.linspace(0, 90, seg + 1))))]).round(9)); X, Y, Z = lin(w), lin(d), lin(h); H = np.array((w, d, h)) / 2 - r
    def on(p):
        q = np.clip(p, -H, H); v = p - q; l = np.linalg.norm(v, axis=-1, keepdims=True); o = np.where(l > 1e-9, q + v / np.maximum(l, 1e-9) * r, p); f = np.clip(p[..., 1:2] / (d / 2), 0, 1) ** 4; o[..., 1:2] += bulge * f * ((1 - (p[..., 0:1] / (w / 2)) ** 2) * (1 - (p[..., 2:3] / (h / 2)) ** 2)).clip(0) ** .8; return o
    m = []
    def face(a, b, fn, uvf, outd):
        A, B_ = np.meshgrid(a, b); P = on(fn(A, B_)); g = lattice(P, uv=uvf(A, B_)); nn = np.cross(g.V[g.F[:, 1]] - g.V[g.F[:, 0]], g.V[g.F[:, 2]] - g.V[g.F[:, 0]]).sum(0); m.append(g if nn @ np.array(outd, float) > 0 else g.flipped())
    c = lambda v, A: np.full(A.shape, v)
    face(X, Z, lambda a, b: np.stack([a, c(d / 2, a), b], -1), lambda a, b: np.stack([-a, b], -1), (0, 1, 0)); face(Y, Z, lambda a, b: np.stack([c(w / 2, a), a, b], -1), lambda a, b: np.stack([-w / 2 - (d / 2 - a), b], -1), (1, 0, 0)); face(Y, Z, lambda a, b: np.stack([c(-w / 2, a), a, b], -1), lambda a, b: np.stack([w / 2 + (d / 2 - a), b], -1), (-1, 0, 0))
    face(X, Y, lambda a, b: np.stack([a, b, c(h / 2, a)], -1), lambda a, b: np.stack([-a, h / 2 + (d / 2 - b)], -1), (0, 0, 1)); face(X, Y, lambda a, b: np.stack([a, b, c(-h / 2, a)], -1), lambda a, b: np.stack([-a, -h / 2 - (d / 2 - b)], -1), (0, 0, -1)); j = weld(cat(m))
    if back: m2 = []; keep, m = m, m2; face(X, Z, lambda a, b: np.stack([a, c(-d / 2, a), b], -1), lambda a, b: np.stack([a, b], -1), (0, -1, 0)); g = m2[0]; lo = j.UV.reshape(-1, 2).max(0)[0]; g.UV = g.UV + (lo + w / 2 + .004, 0); j = weld(cat([j, g]))
    return j


def cat(ms):
    """Joins meshes that already lie side by side on the texture."""
    V, F, U, n = [], [], [], 0
    for m in ms: V.append(m.V); F.append(m.F + n); U.append(m.UV); n += len(m.V)
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(U))


def weld(m, eps=1e-6):
    """One point where several lie on top of each other (smooth shading across pieces)."""
    k = np.round(m.V / eps).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[m.F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return Mesh(m.V[i], F[ok], m.UV[ok], None if m.part is None else m.part[ok])


def rot(axis, deg): a = np.radians(deg); x, y, z = unit(np.asarray(axis, float)); c, s = np.cos(a), np.sin(a); return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def frame_on(n, up=(0, 0, 1)):
    """3 x 3 matrix for something lying on a surface: X to the right (seen from behind it), Y out of the surface, Z up."""
    n = unit(np.asarray(n, float)); u = unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n)); return np.stack([np.cross(n, u), n, u], 1)


# ================================================================ what the gear lies on
class Field:
    """Distance grid of a layer of clothes; things are laid on it with a distance."""
    def __init__(s, F, lo, h): s.F, s.lo, s.h = np.ascontiguousarray(F, float), np.asarray(lo, float), float(h)

    def smooth(s, sig):
        from scipy.ndimage import gaussian_filter
        s.memo = getattr(s, "memo", {}); k = round(sig, 5)
        if k not in s.memo: s.memo[k] = Field(gaussian_filter(np.clip(s.F, -.05, .08), sig / s.h, truncate=3.), s.lo, s.h)
        return s.memo[k]

    def crop(s, a, b): i = np.maximum(((np.asarray(a) - s.lo) / s.h).astype(int), 0); j = ((np.asarray(b) - s.lo) / s.h).astype(int) + 1; return Field(s.F[i[0]:j[0], i[1]:j[1], i[2]:j[2]].copy(), s.lo + i * s.h, s.h)

    def dn(s, X):
        import base_cloth as C
        X = np.asarray(X, float); sh = X.shape; X = X.reshape(-1, 3); r = _field_dn(s.F, s.lo, s.h, np.ascontiguousarray(X)); return r[:, 0].reshape(sh[:-1]), r[:, 1:].reshape(sh)

    def on(s, X, off=0., it=14, k=.9):
        """Moves points along the gradient until they are off away from the layer."""
        X = np.asarray(X, float).copy(); off = np.asarray(off, float)
        for _ in range(it): d, n = s.dn(X); X += n * ((off - d) * k)[..., None]
        return X

    def ray(s, O, D, far=.6, step=.002):
        """First point from outside where the layer begins."""
        O, D = np.asarray(O, float), unit(np.asarray(D, float)); X = np.broadcast_to(O, np.broadcast(O, D).shape).copy()
        for _ in range(int(far / step)): d, _ = s.dn(X); X += D * np.clip(d, 0, .02)[..., None] * .8
        return X


def _load_nb():
    import base_cloth as C, numba as nb
    @nb.njit(parallel=True, cache=False)
    def f(F, lo, h, X):
        o = np.empty((len(X), 4))
        for i in nb.prange(len(X)): o[i, 0], o[i, 1], o[i, 2], o[i, 3] = C._sd(F, lo, h, X[i, 0], X[i, 1], X[i, 2])
        return o
    return f


_dn = None
def _field_dn(F, lo, h, X):
    global _dn
    if _dn is None: _dn = _load_nb()
    return _dn(F, lo, h, X)


def path_on(fl, pts, off=0., n=40, soft=2.):
    """Even path over a layer through a few points."""
    from scipy.interpolate import CubicSpline
    from scipy.ndimage import gaussian_filter1d
    p = np.asarray(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = CubicSpline(t, p)(np.linspace(0, t[-1], n)) if len(p) > 2 else lerp(p[0], p[1], np.linspace(0, 1, n)[:, None])
    for _ in range(6): q = fl.on(q, off, 6); e = q[[0, -1]].copy(); q = gaussian_filter1d(q, soft, axis=0, mode="nearest"); q[[0, -1]] = e; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; q = np.stack([np.interp(np.linspace(0, s[-1], n), s, q[:, k]) for k in range(3)], 1)
    return fl.on(q, off, 8)


def strap(fl, pts, width, thick, off=0., low=True, step=.03, edge=.0012, soft=2., follow=None, ends=True, round_=.5, cross=0, rows=None):
    """Band on a layer: follows a path, its middle as flat as webbing is. Sides reach down to the layer. follow: field for the cross direction (default the same). Unrolled: v along the band, u across."""
    c = path_on(fl, pts, off, 160, soft); L = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); n = (rows or max(2, int(round(L / step))) + 1) if low else int(L / .0025) + 2; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; at = np.linspace(0, L, n); C = np.stack([np.interp(at, s, c[:, k]) for k in range(3)], 1); T = unit(np.gradient(C, axis=0)); _, N = (follow or fl).dn(C); S = unit(np.cross(T, N)); w = np.broadcast_to(np.asarray(width, float), n) if np.ndim(width) == 0 else np.interp(at / L, np.linspace(0, 1, len(width)), width)
    if low and cross: x = np.r_[-1., np.linspace(-1, 1, cross), 1.]; lev = np.r_[-.35, np.ones(cross), -.35]; ins = np.r_[0, edge, np.zeros(cross - 2), -edge, 0]
    elif low: x = np.array((-1., -1., 0., 1., 1.)) if w.max() > .034 else np.array((-1., -1., 1., 1.)); lev = np.array((-.35, 1., 1., 1., -.35)) if len(x) == 5 else np.array((-.35, 1., 1., -.35)); ins = np.array((0, edge, 0, -edge, 0)) if len(x) == 5 else np.array((0, edge, -edge, 0))
    else:
        k = 5; mid = max(11, int(np.max(w) / .006)); a = np.radians(np.linspace(0, 90, k)); x = np.r_[-np.ones(k + 1), np.linspace(-1, 1, mid + 2)[1:-1], np.ones(k + 1)]; lev = np.r_[-.35, 1 - (1 - np.sin(a)) * min(1., edge / max(thick, 1e-6)), np.ones(mid), (1 - (1 - np.sin(a)) * min(1., edge / max(thick, 1e-6)))[::-1], -.35]; ins = np.r_[0, edge * (1 - np.cos(a)), np.zeros(mid), -edge * (1 - np.cos(a))[::-1], 0]
    X = x[None] * w[:, None] / 2 + ins[None]; P = C[:, None] + S[:, None] * X[..., None]; flat = P.copy(); d, Nn = fl.dn(P); on = fl.on(P, off, 10); h = ((on - P) * N[:, None]).sum(-1); h = np.where(h > 0, h, h * round_); P = P + N[:, None] * (h + np.maximum(lev, 0)[None] * thick)[..., None]; under = lev < 0; P[:, under] = P[:, under] - N[:, None] * (.0030)
    uv = np.stack(np.meshgrid(np.r_[0, np.cumsum(np.abs(np.diff(X[0])) + np.abs(np.diff(lev)) * thick)], at), -1); uv[..., 0] -= uv[0, :, 0].mean(); q = P.reshape(-1, 3); m = lattice(P, uv=uv, out=None); nn = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]); mid = np.repeat(N[:, None], len(x), 1).reshape(-1, 3)[m.F[:, 0]]; m = m if (nn * mid).sum() > 0 else m.flipped(); m.path, m.side, m.normal, m.at, m.rows = C, S, N, at, n; return m


def pad(fl, outline, thick, center, up=(0, 0, 1), out=None, low=True, nx=5, nz=6, r=.012, off=0., puff=0., lift=None, curve=1.):
    """Bag or panel laid on a layer: outline = function(v in 0..1) -> half width, or (w, h) for a rectangle; it bends with the layer. thick may be a function(x, z) of local metres. Edges are round with radius r and go down to the layer."""
    c = np.asarray(center, float); c = fl.on(c[None], 0., 20)[0]; _, n = fl.dn(c[None]); n = unit(np.asarray(out, float)) if out is not None else n[0]; M = frame_on(n, up); w_of, H = outline if callable(outline[0]) else (lambda v: np.full(np.shape(v), outline[0] / 2), outline[1]); e = min(r, .45 * H)
    k = 1 if low else 7; ed = np.linspace(0, 1, k + 1); prof = lambda t: np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); z = np.r_[0, ed[:-1] * 0 - 0][:0]
    def axis(half, m_): a = np.linspace(-1, 1, m_ if low else m_ * 6 + 1); core = a * (half - e); lo_ = -half + e * ed[:-1]; return np.r_[-half, lo_ if not low else [-half + e * .30], core, (-lo_[::-1]) if not low else [half - e * .30], half]
    zc = axis(H / 2, nz); vz = np.clip((zc + H / 2) / H, 0, 1); half = w_of(vz); base = axis(1., 1)[:0]; xs = []
    for h_ in half: xs.append(axis(max(h_, e * 1.05), nx))
    X = np.array(xs); Z = np.repeat(zc[:, None], X.shape[1], 1); de = np.minimum(half[:, None] - np.abs(X), H / 2 - np.abs(Z)).clip(0); lev = prof(np.clip(de / e, 0, 1)); T = thick(X, Z) if callable(thick) else thick; body = lev * T + puff * (1 - (X / np.maximum(half[:, None], 1e-6)) ** 2).clip(0) * (1 - (Z / (H / 2)) ** 2).clip(0); q = c + M[:, 0] * X[..., None] + M[:, 2] * Z[..., None] * 1.
    # lay the flat sheet on the layer along the normal of the middle, then lift by the thickness along the layer's own normal
    p = fl.on(q, off, 24); d, nn = fl.dn(p); p2 = p + unit(nn * curve + n * (1 - curve)) * (body - .003 * (de < 1e-9))[..., None]; m = lattice(p2, uv=np.stack([-X, Z], -1)); g = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]).sum(0); m = m if g @ n > 0 else m.flipped(); m.frame, m.center = M, c; return m


def press(V, F, covers, gap=.0035, reach=.030, it=14, most=.020, fixed=None):
    """Cloth under straps and bags: moves the points of a garment inward until nothing of it comes through the covers (list of meshes, outer side = their front). Returns new points."""
    import rays
    Vc = np.concatenate([m.V for m in covers]); Fc = np.concatenate([m.F + k for m, k in zip(covers, np.r_[0, np.cumsum([len(m.V) for m in covers])[:-1]].astype(int))]); R = rays.Rays(Vc, Fc); V = V.copy(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = unit(np.stack([np.bincount(F.reshape(-1), np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1)); B = np.array([(i, j, 4 - i - j) for i in range(5) for j in range(5 - i)], float) / 4; tn = unit(np.cross(Vc[Fc[:, 1]] - Vc[Fc[:, 0]], Vc[Fc[:, 2]] - Vc[Fc[:, 0]])); nv = len(V); moved = np.zeros(nv); most = np.full(nv, most); most[fixed if fixed is not None else np.zeros(nv, bool)] = 0
    for _ in range(it):
        P = np.einsum("bk,tkd->tbd", B, V[F]); D = unit(np.einsum("bk,tkd->tbd", B, N[F])); sh = P.shape[:2]; O = P - D * (reach * .8); d, I, uv = R.cast(O.reshape(-1, 3), D.reshape(-1, 3), reach); hit = I >= 0; hit &= (tn[np.maximum(I, 0)] * D.reshape(-1, 3)).sum(1) > .2; above = np.where(hit, reach * .8 - d + gap, 0).reshape(sh); above = np.where((above > 0) & (above < reach), above, 0)          # how far the cloth stands above the inside of the cover
        if above.max() < 2e-4: break
        w = np.zeros(nv); m = np.zeros((len(F), 3))
        for k in range(3): m[:, k] = (above * (B[:, k] > .3)[None]).max(1)
        np.maximum.at(w, F.reshape(-1), m.reshape(-1)); w = np.minimum(w * .75, most - moved); V -= N * w[:, None]; moved += w
    return V
