"""Soft pieces from sculpts (TripoSG, made from our own generated reference pictures): turned, scaled and cut to fit our person, then a game mesh with a texture layout.
$PY art/characters/gear_p_kit/sculpts.py hood scarf pack     raw sculpts src/raw/*.npz (what they were made from: src/raw/made_from.json)  ->  gear_p_kit/src/sc_<name>.npz: Vh, Fh (fine), V, F, UV (game mesh, metres per corner)"""
import os, sys, time
import numpy as np
from shapes import *
import layers
RAW = os.path.join(layers.SRC, "raw")


def raw(n): z = np.load(f"{RAW}/{n}.npz"); return z["v"].astype(float)[:, [0, 2, 1]] * (-1, 1, 1), z["t"].astype(np.int64)


def pick(V, F, ok, parts=1, small=.02):
    """Keeps the faces whose corners are all ok, then the biggest loose parts."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    F = F[ok[F].all(1)]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))), directed=False); c = np.bincount(lab[F[:, 0]]); best = np.argsort(-c)[:parts]; best = [b for b in best if c[b] > small * c.max()]; F = F[np.isin(lab[F[:, 0]], best)]; u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(F.shape)


def ml(V, F, *steps):
    """pymeshlab filters: (name, dict) ..."""
    import pymeshlab as pm
    s = pm.MeshSet(); s.add_mesh(pm.Mesh(V, F)); [getattr(s, n)(**k) for n, k in steps]; m = s.current_mesh(); return m.vertex_matrix().astype(float), m.face_matrix().astype(np.int64)


def decimate(V, F, n, border=1.):
    A, G = ml(V * 1000., F, ("meshing_remove_duplicate_vertices", {}), ("meshing_remove_null_faces", {}), ("meshing_decimation_quadric_edge_collapse", dict(targetfacenum=int(n), preserveboundary=False, boundaryweight=border, preservenormal=True, planarquadric=True, optimalplacement=True, qualitythr=.35)), ("meshing_remove_unreferenced_vertices", {})); return A / 1000., G


def smooth(V, F, it=2, w=.5, keep_edge=False):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0, return_counts=True); ed, cnt = e; n = len(V); c = np.bincount(ed.reshape(-1), minlength=n).clip(1)[:, None]; b = np.zeros(n, bool); b[ed[cnt == 1].reshape(-1)] = True; V = V.copy()
    for _ in range(it): m = np.stack([np.bincount(ed[:, 0], V[ed[:, 1], k], n) + np.bincount(ed[:, 1], V[ed[:, 0], k], n) for k in range(3)], 1) / c; d = w * (m - V); V += np.where(b[:, None], 0, d) if keep_edge else d
    return V


def calm_border(V, F, it=30, w=.5):
    """Cut edges become smooth lines."""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); b = u[c == 1]; n = len(V); V = V.copy(); k = np.bincount(b.reshape(-1), minlength=n)
    for _ in range(it): m = np.stack([np.bincount(b[:, 0], V[b[:, 1], a], n) + np.bincount(b[:, 1], V[b[:, 0], a], n) for a in range(3)], 1); i = k == 2; V[i] += w * (m[i] / 2 - V[i])
    return V


def layout(V, F, cost=6., it=3):
    """Texture layout of a game mesh, metres per corner."""
    import xatlas
    a = xatlas.Atlas(); a.add_mesh(V.astype(np.float32), F.astype(np.uint32)); o = xatlas.ChartOptions(); o.max_cost = cost; o.max_iterations = it; o.normal_deviation_weight = 1.2; o.roundness_weight = .02; o.straightness_weight = 2.; p = xatlas.PackOptions(); p.resolution = 1024; p.padding = 3; a.generate(o, p); vm, idx, uv = a[0]; back = np.asarray(vm)[idx]; F2 = back.astype(np.int64); UV = np.asarray(uv, float)[idx] * (a.width, a.height); A3 = .5 * np.linalg.norm(np.cross(V[F2[:, 1]] - V[F2[:, 0]], V[F2[:, 2]] - V[F2[:, 0]]), axis=1).sum(); A2 = .5 * np.abs((UV[:, 1, 0] - UV[:, 0, 0]) * (UV[:, 2, 1] - UV[:, 0, 1]) - (UV[:, 2, 0] - UV[:, 0, 0]) * (UV[:, 1, 1] - UV[:, 0, 1])).sum(); return Mesh(V, F2, UV * np.sqrt(A3 / A2))


def save(n, Vh, Fh, m): np.savez_compressed(f"{layers.SRC}/sc_{n}.npz", Vh=Vh.astype(np.float32), Fh=Fh.astype(np.int32), V=m.V.astype(np.float32), F=m.F.astype(np.int32), UV=m.UV.astype(np.float32)); import bake; print(f"{n}: fine {len(Fh)}, game {len(m.F)} triangles, {bake.chart_ids(m).max() + 1} islands", flush=True)


def load(n): z = np.load(f"{layers.SRC}/sc_{n}.npz"); return Mesh(z["V"], z["F"], z["UV"]), (z["Vh"].astype(float), z["Fh"].astype(np.int64))


def fit(V, k, t, turn=0., tilt=0.): return (V * np.asarray(k, float)) @ (rot((0, 0, 1), turn) @ rot((1, 0, 0), tilt)).T + np.asarray(t, float)


def vn(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return unit(np.stack([np.bincount(F.reshape(-1), np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1))


AX = np.array((0, -.030, 0.))
def polar_(V): d = V - AX; return np.degrees(np.arctan2(d[:, 0], d[:, 1])) % 360., np.hypot(d[:, 0], d[:, 1])


def around(ang, val, a): return np.interp(np.asarray(a) % 360., np.r_[ang - 360., ang, ang + 360.], np.tile(val, 3))


def neckline(V, F):
    """Height of the narrowest line between hood and shoulders for every direction: there the hood is cut."""
    import rays
    from scipy.ndimage import gaussian_filter1d
    R_ = rays.Rays(V, F); a = np.arange(0, 360, 4.); z = np.arange(1.530, 1.612, .002); A, Z = np.meshgrid(a, z, indexing="ij"); D = np.stack([np.sin(np.radians(A)), np.cos(np.radians(A)), 0 * A], -1).reshape(-1, 3); O = AX + D * .40; O[:, 2] = Z.reshape(-1); t, _, _ = R_.cast(O, -D, .40); r = (.40 - t).reshape(A.shape); zc = z[np.argmin(r + 1e-4 * np.abs(Z - 1.57) / .01, 1)]; w = np.abs((a + 180) % 360 - 180); front = sm((62 - w) / 22); zc = zc * (1 - front) + 1.5420 * front; back = sm((w - 150) / 15); zc = zc * (1 - back) + 1.5445 * back; return a, gaussian_filter1d(zc, 2.2, mode="wrap")


def skirt(V, F, line, jk, rings=10):
    """The hood goes on below the cut: into the collar at the front and the sides, curled under its roll at the back."""
    import rays
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); _, i, c = np.unique(e, axis=0, return_index=True, return_counts=True); d = d[i[c == 1]]; a, r = polar_(V); ok = np.abs(V[:, 2] - around(*line, a)) < .006; d = d[ok[d].all(1)]; u, q = np.unique(d, return_inverse=True); q = q.reshape(d.shape)
    Vj, Fj, _ = jk; g = np.arange(0, 360, 5.); D = np.stack([np.sin(np.radians(g)), np.cos(np.radians(g)), 0 * g], -1); Rj = rays.Rays(Vj, Fj); hz = np.arange(1.500, 1.590, .002); top = np.full(len(g), 1.50); inner = np.full(len(g), .07); outer = np.full(len(g), .09)
    for z in hz: O = np.repeat(AX[None], len(g), 0) + (0, 0, z); t, _, _ = Rj.cast(O, D, .13); hit = t < .1299; top = np.where(hit & (t < .10), z, top)
    O = AX + 0 * D; O[:, 2] = top - .012; t, _, _ = Rj.cast(O, D, .13); inner = np.where(t < .1299, t, inner); t2, _, _ = Rj.cast(O + D * .16, -D, .16); outer = np.where(t2 < .1599, .16 - t2, outer)
    A, R0 = a[u], r[u]; w = np.abs((A + 180) % 360 - 180); bk = sm((w - 112) / 34); z0 = V[u, 2]; r1 = np.minimum(around(g, inner, A) - .0022, R0) * (1 - bk) + (around(g, outer, A) + .0020) * bk; z1 = (around(g, top, A) - .016) * (1 - bk) + (z0 - .006) * bk; W, P = [V], np.stack([np.sin(np.radians(A)), np.cos(np.radians(A)), 0 * A], 1); n = len(V); G = [F]; prev = u
    for k in range(1, rings + 1): t = k / rings; q_ = AX + P * (R0 + (r1 - R0) * sm(t))[:, None]; q_[:, 2] = z0 + (z1 - z0) * t; W.append(q_); own = n + np.arange(len(u)); G += [np.stack([prev[q[:, 1]], prev[q[:, 0]], own[q[:, 0]]], 1), np.stack([prev[q[:, 1]], own[q[:, 0]], own[q[:, 1]]], 1)]; prev = own; n += len(u)
    return np.concatenate(W), np.concatenate(G)


def hood():
    """Hood of a sweater up over the balaclava; its neck goes into the collar of the jacket."""
    V, F = raw("hood"); V = fit(V, (.186, .198, .207), (0, -.010, 1.658)); V[:, 2] = np.where(V[:, 2] > 1.780, 1.780 + (V[:, 2] - 1.780) * .62, V[:, 2]); hd = layers.layer("hood"); N = vn(V, F); d, g = hd.dn(V); up = sm((V[:, 2] - 1.690) / .03); want = np.where((N * g).sum(1) > 0, .0085, .0040); V = V + g * (np.clip(want - d, 0, .04) * up)[:, None]; hood.line = neckline(V, F); d1, _ = hd.dn(V); return V, F, ((d1 > .0010) | (V[:, 2] < 1.60)) & (V[:, 2] > around(*hood.line, polar_(V)[0])) & ~((V[:, 1] > .0555) & (V[:, 2] < 1.5605) & (np.abs(V[:, 0]) < .070))     # last: its cords, see heads.cord


EDGE = np.array([(0, 1.375), (60, 1.375), (80, 1.400), (92, 1.470), (98, 1.505), (105, 1.535), (112, 1.555), (120, 1.572), (135, 1.574), (150, 1.566), (165, 1.563), (175, 1.559), (185, 1.550), (200, 1.5435), (212, 1.5425), (221, 1.551), (230, 1.560), (240, 1.562), (250, 1.555), (258, 1.536), (266, 1.513), (274, 1.496), (282, 1.478), (290, 1.462), (298, 1.420), (305, 1.375), (359.9, 1.375)])
def scarf():
    """Big scarf up to the nose; its ends are tucked behind the carrier. EDGE: where the cloth ends and the bust of the sculpt begins (angle, height), read off the unrolled sculpt."""
    V, F = raw("scarf"); V = fit(V, (.240, .268, .252), (-.004, -.004, 1.569)); a, _ = polar_(V); low = np.interp(a, *EDGE.T); hd, jk = layers.layer("head"), layers.torso("vesth"); z = V[:, 2]; V[:, 1] -= .055 * sm((1.475 - z) / .09) * (V[:, 1] > 0); d1, _ = hd.dn(V); d2, _ = jk.dn(V); return V, F, (d1 > .0020) & ((d2 > -.0060) | (z > 1.62)) & (z > low)


def dressed():
    """The camper in the vest with the collar of the jacket."""
    import cloth
    b = layers.torso("vesth"); V, F, _ = layers.low("jacket"); X, N = layers.spread(V, F); k = X[:, 2] > 1.47; return Field(cloth.add_layer(b.F.copy(), b.lo, b.h, X[k], N[k], ((-.16, -.17, 1.48), (.16, .12, 1.62))), b.lo, b.h)


def fold_under(V, F, fl, span=(94., 294.), rings=8, drop=.012):
    """The cut edge at the back is folded in towards the collar, so that no open edge hangs in the air."""
    d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); _, i, c = np.unique(np.sort(d, 1), axis=0, return_index=True, return_counts=True); d = d[i[c == 1]]; a, _ = polar_(V); ok = (np.abs(V[:, 2] - np.interp(a, *EDGE.T)) < .010) & (a > span[0]) & (a < span[1]); d = d[ok[d].all(1)]; u, q = np.unique(d, return_inverse=True); q = q.reshape(d.shape); P0 = V[u]; P1 = P0 - V3(0, 0, drop)
    for _ in range(40): e, g = fl.dn(P1); P1 = P1 - g * (np.clip(e - .0012, -.01, .01) * .6)[:, None]
    n, W, G, prev = len(V), [V], [F], u
    for k in range(1, rings + 1): t = k / rings; W.append(P0 + (P1 - P0) * t - V3(0, 0, .0050) * np.sin(np.pi * t) * (1 - t)); own = n + np.arange(len(u)); G += [np.stack([prev[q[:, 1]], prev[q[:, 0]], own[q[:, 0]]], 1), np.stack([prev[q[:, 1]], own[q[:, 0]], own[q[:, 1]]], 1)]; prev = own; n += len(u)
    return np.concatenate(W), np.concatenate(G)


def pack():
    """Small pack, lies on the vest; its own shoulder straps are cut off."""
    V, F = raw("pack"); keep = V[:, 1] > -.262; V = fit(V, (.206, .186, .202), (0, -.214, 1.268), 180); return V, F, keep


def border(F, n): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); b = np.zeros(n, bool); b[u[c == 1].reshape(-1)] = True; return b


def settle(V, F, fl, reach=.055, gap=.0015, top=1.58, far=.09, only=None):
    """The cut lower edge of a cloth sinks down onto the clothes below."""
    from scipy.spatial import cKDTree
    b = border(F, len(V)) & (V[:, 2] < top) & (True if only is None else only(V)); d, n = fl.dn(V); t = cKDTree(V[b]).query(V)[0]; w = sm(1 - t / reach); return V - n * (np.clip(d - gap, 0, far) * w)[:, None]


def make(n, parts, tris, fine=260000, it=2, border=6., after=None):
    V, F, ok = globals()[n](); V, F = pick(V, F, ok, parts); V = calm_border(V, F, 40); V, F = after(V, F) if after else (V, F); Vh, Fh = decimate(V, F, fine) if len(F) > fine * 1.2 else (V, F); Vs = smooth(Vh, Fh, it, .5, True); Vl, Fl = decimate(Vs, Fh, tris, border); save(n, Vh, Fh, layout(Vl, Fl)); return Vl, Fl


def make_hood(): make("hood", 1, 1750, 240000, 4, after=lambda V, F: skirt(V, F, hood.line, layers.low("jacket")))
def make_scarf(): make("scarf", 1, 2900, 300000, 4, after=lambda V, F: fold_under(settle(V, F, layers.torso("vesth"), only=lambda P: (polar_(P)[0] < 88) | (polar_(P)[0] > 300)), F, dressed()))
def make_pack(): make("pack", 3, 1100, 240000, 4)


if __name__ == "__main__":
    for n in sys.argv[1:]: globals()["make_" + n]()
