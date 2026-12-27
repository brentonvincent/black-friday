"""Attack dog, step 2: clean quads. The sculpt is halved, thinned, and blown up where the game model needs density (face, paws); Blender's quad remesher
(dog_quads.py) then lays even quads, which shrink back into place here and are mirrored, so both sides match vertex by vertex.
  dog_retopo.py prep <work>   ->   blender -P dog_quads.py -- <work> [quads on one side]   ->   dog_retopo.py finish <work>"""
import os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf_lib import ss
from texkit import Bvh
from dog_sculpt import EYE, EYE_R, LID_W, LID_UP, LID_DOWN, eye_axes, EAR_AXIS
RIM_W = .0108                                              # half width of the lid opening on the eyeball
EAR_Z = .768                                               # above this height the ears are lofted from slices of the sculpt
from scipy.spatial import cKDTree


def sweep(v, origin, axis, stops, mask=None, center=None):
    """Grows everything along an axis so that length and width grow alike: quads stay square and only get finer. stops: [(distance along the axis, growth)]."""
    axis = np.array(axis, float) / np.linalg.norm(axis); q = (v - origin) @ axis; g = np.linspace(min(q.min(), stops[0][0]) - .01, max(q.max(), stops[-1][0]) + .01, 4000); k = np.array(stops, float); s = k[0, 1] + sum((k[i + 1, 1] - k[i, 1]) * ss(g, k[i, 0], k[i + 1, 0]) for i in range(len(k) - 1)); I = np.cumsum(s) * (g[1] - g[0]); I -= np.interp(k[0, 0], g, I) - k[0, 0]
    mid = np.zeros_like(v) + origin + np.outer(q, axis) if center is None else center(q); lat = v - mid; w = np.where(q > k[0, 0], np.interp(q, g, I), q); new = mid + np.outer(w - q, axis) + lat * np.interp(q, g, s)[:, None]; return new if mask is None else np.where(mask[:, None], new, v)


def warp(v):
    """Where the quads get finer: head (muzzle and eyes most), lower legs, paws."""
    z, y = v[:, 2], v[:, 1]; line = lambda pts: (lambda q: np.stack([np.interp(q, pts[:, 0], pts[:, k]) for k in (1, 2, 3)], 1))
    fore = np.array([(-.31, .084, .160, .31), (-.23, .083, .158, .23), (-.12, .079, .168, .12), (-.036, .082, .200, .036), (0, .083, .215, 0)]); hind = np.array([(-.33, .080, -.225, .33), (-.22, .076, -.280, .22), (-.15, .072, -.322, .15), (-.09, .072, -.314, .09), (-.034, .075, -.300, .034), (0, .076, -.290, 0)])
    down = [(-.29, 1.0), (-.17, 1.30), (-.09, 1.40), (-.035, 1.85)]; o = np.zeros(3)
    a = sweep(v, o, (0, 0, -1), down, (y > .05) & (y < .32) & (z < .29), line(fore)); a = sweep(a, o, (0, 0, -1), down, (y > -.42) & (y < -.10) & (z < .29), line(hind))
    a = sweep(a, np.array([0, .255, .575]), (0, .86, .51), [(0, 1.0), (.115, 1.55)]); f = lambda p: sweep(np.array([p], float), np.array([0, .255, .575]), (0, .86, .51), [(0, 1.0), (.115, 1.55)])[0]
    nose, stop = f((0, .56, .67)), f((0, .455, .66)); a = sweep(a, stop, nose - stop, [(0, 1.0), (.05, 1.42)], (y > .40) & (z > .50))
    c = a[np.argmin(np.linalg.norm(v - np.array([0, .5600, .6640]), axis=1))] * [0, 1, 1]; d = a - c; r = np.linalg.norm(d, axis=1); a = c + d * (1 + .45 * ss(r, .075, .020))[:, None]      # nose
    c = a[np.argmin(np.linalg.norm(v - np.array([.0410, .4545, .7045]), axis=1))]; d = a - c; r = np.linalg.norm(d, axis=1); return c + d * (1 + .85 * ss(r, .150, .018))[:, None]


def bad_faces(t):
    """Faces on edges that are used twice in the same direction or by more than two faces."""
    d = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); f = np.tile(np.arange(len(t)), 3); k = d[:, 0] * (t.max() + 1) + d[:, 1]; _, inv, c = np.unique(k, return_inverse=True, return_counts=True); return np.unique(f[c[inv] > 1])


def clean(v, t):
    """Manifold, consistently oriented, small holes closed."""
    import pymeshlab as pm
    for _ in range(8):
        ms = pm.MeshSet(); ms.add_mesh(pm.Mesh(v, t)); ms.meshing_remove_null_faces(); ms.meshing_remove_duplicate_faces(); ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(vertdispratio=0.0); ms.meshing_remove_unreferenced_vertices(); ms.meshing_close_holes(maxholesize=60, selfintersection=False); a = ms.current_mesh(); v, t = a.vertex_matrix(), a.face_matrix().astype(np.int64); b = bad_faces(t)
        if not len(b): return v, t
        k = np.ones(len(t), bool); k[np.isin(t, t[b]).any(1)] = False; t = t[k]                                    # cut the spot out with its neighbours, closed again in the next round
    raise SystemExit("could not clean the mesh")


def loops(f):
    """Boundary loops of a face list (quads may repeat the last corner), as ordered vertex index arrays."""
    E = np.concatenate([f[:, [i, (i + 1) % f.shape[1]]] for i in range(f.shape[1])]); E = E[E[:, 0] != E[:, 1]]; S = set(map(tuple, E.tolist())); nx = {a: b for a, b in E.tolist() if (b, a) not in S}; out = []
    while nx:
        a = next(iter(nx)); l = [a]; b = nx.pop(a)
        while b != a and b in nx: l.append(b); b = nx.pop(b)
        out.append(np.array(l))
    return out


def almond(v):
    """Position relative to the eyelid opening: 1 = on its edge; and the angle around it."""
    f, a, b = eye_axes(); q = v - EYE; u, w = q @ a, q @ b; hh = np.where(w > 0, LID_UP, LID_DOWN); return np.sqrt((u / LID_W)**2 + (w / hh)**2), np.arctan2(w / hh, u / LID_W)


def membrane(v, t, m, n=900):
    """Stretches the marked skin smoothly between its surroundings."""
    from scipy.sparse import coo_matrix
    E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(v),) * 2).tocsr(); A.data[:] = 1; i = np.flatnonzero(m); B = A[i]; deg = np.asarray(B.sum(1)).ravel()[:, None]; v = v.copy(); on = i[v[i, 0] < 1e-6]
    for _ in range(n): v[i] = v[i] * .2 + .8 * (B @ v) / deg; v[on, 0] = 0
    return v


def trim_spurs(t):
    """Triangles hanging on by one edge go."""
    for _ in range(12):
        E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); _, inv, c = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True); lone = (c[inv.ravel()] == 1).reshape(3, -1).sum(0) >= 2
        if not lone.any(): break
        t = t[~lone]
    return t


def cap(v, t):
    """Closes the cut through the ear with a low dome."""
    for l in loops(t):
        if v[l, 2].min() > EAR_Z - .006 and v[l, 0].min() > .02:
            c = v[l].mean(0); n = len(v); V, T, last = [v], [t], l
            for k, (sc, h) in enumerate(((.72, .0025), (.42, .0040), (.15, .0045))): V.append(c + (v[l] - c) * [sc, sc, 0] + [0, 0, h]); new = np.arange(n, n + len(l)); n += len(l); T += [np.stack([last, new, np.roll(last, -1)], 1)[:, [0, 2, 1]][:, ::-1] * 1, np.stack([np.roll(last, -1), new, np.roll(new, -1)], 1)]; last = new
            V.append((c + [0, 0, .0046])[None]); T.append(np.stack([last, np.full(len(l), n), np.roll(last, -1)], 1)); return np.concatenate(V), np.concatenate(T)
    raise SystemExit("no ear cut found")


def smooth_rims(v, t, n=25):
    """Saw-toothed cuts become smooth curves (the symmetry plane stays)."""
    v = v.copy()
    for l in loops(t):
        fix = np.abs(v[l, 0]) < 1e-6
        for _ in range(n): p = v[l]; q = p * .5 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * .25; q[fix] = p[fix]; v[l] = q
    return v


def prep(w):
    import pymeshlab as pm
    h = np.load(os.path.join(w, "dog_high.npz")); v, t = h["v"].astype(float), h["t"]; t = t[(v[t][:, :, 0] > -1e-6).all(1)]; use = np.unique(t); m = np.zeros(len(v), np.int64); m[use] = np.arange(len(use)); v, t = v[use], m[t]; v[np.abs(v[:, 0]) < 1e-5, 0] = 0
    q = np.load(os.path.join(w, "mouth_tag.npz")); d, i = cKDTree(q["v"]).query(v); deep = (q["deep"][i] & (d < .003)) | ((v[:, 0] < .017) & (v[:, 1] > .395) & (v[:, 1] < .500) & (v[:, 2] > .582) & (v[:, 2] < .660))      # in the middle between palate and floor of the mouth everything goes
    k = (v[:, 1] > .400) & (v[:, 1] < .512) & (v[:, 2] > .575) & (v[:, 2] < .662) & (v[:, 0] > 1e-5); i = np.flatnonzero(k); x1 = .20 - Bvh(v, t).cast(np.stack([0 * i + .20, v[i, 1], v[i, 2]], 1), np.tile([-1.0, 0, 0], (len(i), 1)), .3)[0]; deep[i[v[i, 0] < x1 - .0036]] = True; f = deep[t].all(1)      # seen from the side: whatever lies behind the outer skin is lining
    f |= (v[t][:, :, 2].max(1) > EAR_Z) & (v[t][:, :, 0].min(1) > .02)                                       # ears
    r_, _ = almond(v); v = membrane(v, t, (r_ < 1.45) & (np.linalg.norm(v - EYE, axis=1) < .026) & ((v - EYE) @ eye_axes()[0] > -.004)); v = membrane(v, t, (np.linalg.norm(v - np.array([.0115, .556, .653]), axis=1) < .0125))      # eye and nostril: smooth skin for the remesher, detail comes from the normal map
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    def pieces(t): e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), directed=False)[1]
    t = t[~f]; lab = pieces(t); t = t[lab[t[:, 0]] == np.bincount(lab[t[:, 0]]).argmax()]; print("[retopo] mouth lining removed:", int(f.sum()), "triangles")
    ms = pm.MeshSet(); ms.add_mesh(pm.Mesh(v, t)); ms.meshing_remove_unreferenced_vertices(); ms.meshing_merge_close_vertices(threshold=pm.PureValue(2e-5)); a = ms.current_mesh(); v, t = clean(a.vertex_matrix(), a.face_matrix().astype(np.int64))
    t = trim_spurs(t); t = cap(v, t); v, t = t; v = smooth_rims(v, t)
    ms = pm.MeshSet(); ms.add_mesh(pm.Mesh(v, t)); ms.meshing_decimation_quadric_edge_collapse(targetfacenum=70000, preserveboundary=True, boundaryweight=6.0, preservenormal=True, optimalplacement=True, planarquadric=True, planarweight=.002); a = ms.current_mesh(); v, t = clean(a.vertex_matrix(), a.face_matrix().astype(np.int64))
    lab = pieces(t); t = t[lab[t[:, 0]] == np.bincount(lab[t[:, 0]]).argmax()]; use = np.unique(t); m = np.zeros(len(v), np.int64); m[use] = np.arange(len(use)); v, t = v[use], m[t]; e, c = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0, return_counts=True); print("[retopo] edges by number of faces", np.bincount(c))
    rim = np.unique(np.concatenate(loops(t))); v[np.abs(v[:, 0]) < 2e-4, 0] = 0; v[rim[v[rim, 0] < 6e-4], 0] = 0; np.savez(os.path.join(w, "half.npz"), v=v, t=t, w=warp(v)); print("[retopo] half", len(v), len(t), v.min(0).round(3), v.max(0).round(3))


def finish(w):
    """Tries every remesh that dog_quads.py left and keeps the one with the squarest quads."""
    import glob
    best = None
    for file in sorted(glob.glob(os.path.join(w, "quads_*.npz"))):
        try: V, G, n = assemble(w, file)
        except AssertionError as e: print("[retopo]", os.path.basename(file), "dropped:", str(e)[:120]); continue
        c = V[G]; ed = np.roll(c, -1, 1) - c; ln = np.linalg.norm(ed, axis=2) + 1e-9; u = ed / ln[..., None]; ang = np.abs((u * np.roll(u, 1, 1)).sum(2)); face = c.mean(1)[:, 1] > .36; bad = (ang.max(1) > .80); asp = ln.max(1) / ln.min(1); score = ang.mean() + 2 * bad[face].mean() + bad.mean() + .02 * abs(n - 16) + .03 * np.log(asp).mean(); print("[retopo]", os.path.basename(file), "quads", len(G), "skew %.3f" % ang.mean(), "bad in the face %d" % bad[face].sum(), "eye ring", n, "score %.4f" % score)
        if best is None or score < best[0]: best = (score, V, G, file)
    q = np.load(os.path.join(w, "mouth_tag.npz")); V = best[1]; d, i = cKDTree(q["v"]).query(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1], k=6); g = 1 / (d + 3e-4); jaw = (q["jaw"][i] * g).sum(1) / g.sum(1) * ss(d[:, 0], .012, .006)      # share of the lower jaw, taken from the sculpt
    np.savez(os.path.join(w, "low.npz"), v=V, f=best[2], jaw=jaw); print("[retopo] kept", os.path.basename(best[3]), len(best[1]), "vertices", 2 * len(best[2]), "tris")


def assemble(w, file):
    a = np.load(os.path.join(w, "half.npz")); q = np.load(file); p, F = q["v"].astype(float), q["f"].astype(np.int64)      # F: quads, triangles repeat the last corner
    h = np.load(os.path.join(w, "dog_high.npz")); mid = Bvh(a["w"], a["t"])
    d, i, b, c = mid.closest(p); t = a["t"][i]; o = a["v"][t[:, 0]] * (1 - b - c)[:, None] + a["v"][t[:, 1]] * b[:, None] + a["v"][t[:, 2]] * c[:, None]
    seat_rim(o, p, F, a)
    o, F = cut_eye(o, F, h)
    o, F, ear = add_ear(o, F, h["v"].astype(float), h["t"]); T = Bvh(h["v"].astype(float), h["t"]); o = relax(o, F, ear, T); o = ear_edge(ear_edge(o, F, ear, h["v"].astype(float)), F, ear, h["v"].astype(float), 1, -1); o = round_tail(o, F); mid_line = np.abs(o[:, 0]) < 1e-9
    F = F[~mid_line[F].all(1)]                                                    # a face lying in the middle plane would meet its own mirror image
    nv = len(o); mir = np.arange(nv) + nv; mir[mid_line] = np.arange(nv)[mid_line]; V = np.concatenate([o, o * [-1, 1, 1]]); G = np.concatenate([F, mir[F][:, ::-1]]); use = np.unique(G); m = np.full(len(V), -1); m[use] = np.arange(len(use)); V, G = V[use], m[G]
    G = np.array([np.roll(g, -int(np.flatnonzero(g == np.roll(g, 1))[0])) if len(set(g)) == 3 else g for g in G if len(set(g)) >= 3]); L = loops(G)
    assert len(L) == 3, [(len(l), V[l].mean(0).round(3).tolist()) for l in L]; return V, G, len(L[0]) if abs(V[L[0]].mean(0)[0]) > .01 else len(L[1])


def seat_rim(o, p, F, a):
    """Puts the boundary of the quads exactly on the boundary of the sculpt, in the same order around the loop: the middle seam onto x = 0, the lip rim onto the lip rim."""
    hl = max(loops(a["t"]), key=len); l = max(loops(F), key=len); W, V = a["w"][hl], a["v"][hl]; D = np.linalg.norm(p[l][:, None] - W[None], axis=-1); k = int(D.min(1).argmin()); l = np.roll(l, -k); D = np.roll(D, -k, 0); j0 = int(D[0].argmin()); D = np.roll(D, -j0, 1)**2; V = np.roll(V, -j0, 0); n, m = D.shape
    cost = np.full(m, 1e9); cost[0] = D[0, 0]; back = np.zeros((n, m), np.int32)                             # cheapest order-keeping match
    for i in range(1, n): c = np.minimum.accumulate(cost); who = np.maximum.accumulate(np.where(cost <= c, np.arange(m), 0)); back[i, 1:] = who[:-1]; cost = np.r_[1e9, c[:-1] + D[i, 1:]]
    j = np.zeros(n, int); j[-1] = int(cost.argmin())
    for i in range(n - 1, 0, -1): j[i - 1] = back[i, j[i]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; mid = V[:, 0] < 1e-6; ch = np.flatnonzero(mid != np.r_[mid[-1], mid[:-1]]); assert len(ch) == 2, V[ch]; corner = [c if mid[c] else c - 1 for c in ch]; pin = {0, n - 1}
    for c in corner: i = int(np.abs(s[j] - s[c]).argmin()); j[i] = c; pin.add(i)
    q = s[j].copy(); free = np.array([i not in pin for i in range(n)])
    for _ in range(40): r = q.copy(); r[1:-1] = q[1:-1] * .5 + (q[2:] + q[:-2]) * .25; q = np.where(free, r, q)
    o[l] = np.stack([np.interp(q, s, V[:, k]) for k in range(3)], 1); o[l[o[l, 0] < 1e-6], 0] = 0


def trim_corners(f, which):
    """A quad that touches the opening with three sides sticks out: drop it, so the rim runs evenly."""
    for _ in range(4):
        E = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); inn = set(map(tuple, E.tolist())); lone = np.array([[(b, a) not in inn and a != b for a, b in zip(q, np.roll(q, -1))] for q in f.tolist()]); ls = [l for l in loops(f) if which(l)]; near = np.isin(f, np.concatenate(ls)).any(1) if ls else np.zeros(len(f), bool); k = (lone.sum(1) >= 3) & near
        if not k.any(): break
        f = f[~k]
    return f


def cut_eye(v, f, hi):
    """Eyelids: a hole in the quads around the eye is refilled with rings that end on the edge of the lid and turn in to the eyeball."""
    c = v[f].mean(1); r, _ = almond(c); e, A, B = eye_axes(); f = f[~((r < 1.60) & ((c - EYE) @ e > 0) & (np.linalg.norm(c - EYE, axis=1) < .030))]; w = lambda l: np.linalg.norm(v[l].mean(0) - EYE) < .02; f = trim_corners(f, w); L = [l for l in loops(f) if w(l)]; assert len(L) == 1, [(len(l), v[l].mean(0)) for l in loops(f)]; l = L[0]; n = len(l)
    th = np.unwrap(almond(v[l])[1]); d = np.sign(th[-1] - th[0]); even = np.arange(n) * d * 2 * np.pi / n; even += (th - even).mean(); V, F, last, k = [v], [f], l, len(v); T = Bvh(hi["v"].astype(float), hi["t"])
    def clear(P): q = P - EYE; deep = q @ e; lat = (q**2).sum(1) - deep**2; return P + np.outer(np.maximum(np.sqrt(np.maximum((EYE_R + .0008)**2 - lat, 0)) - deep, 0) * (np.linalg.norm(q, axis=1) < .02), e)      # the skin lies on the eyeball, never inside it
    near = np.flatnonzero((np.linalg.norm(v - EYE, axis=1) < .018) & ((v - EYE) @ e > 0)); V[0] = v = v.copy(); v[near] = clear(v[near])
    def skin(ang, s): P = EYE + np.outer(np.cos(ang) * (LID_W * s if s > 1.12 else RIM_W * s), A) + np.outer(np.sin(ang) * np.where(np.sin(ang) > 0, LID_UP, LID_DOWN) * s, B); t, *_ = T.cast(P + e * .03, np.tile(-e, (len(P), 1)), .045); t = np.where(np.isfinite(t), t, .03 - .006); return P + e * (.03 - t)[:, None]
    for q, s in ((.45, 1.42), (.85, 1.16), (1.0, 1.0), (1.0, .90)):
        ang = th * (1 - q) + even * q; P = skin(ang, max(s, 1.10))
        if s <= 1.0: P = P - np.outer(np.cos(ang) * RIM_W * (1.10 - s), A) - np.outer(np.sin(ang) * np.where(np.sin(ang) > 0, LID_UP, LID_DOWN) * (1.10 - s), B)
        P = clear(P) - (e * .0026 if s < 1.0 else 0)
        V.append(P); new = np.arange(k, k + n); k += n; F.append(np.stack([np.roll(last, -1), last, new, np.roll(new, -1)], 1)); last = new
    return np.concatenate(V), np.concatenate(F)


def relax(v, f, ring, T, n=6):
    """Evens out the skin around the root of the ear, staying on the sculpt."""
    from scipy.sparse import coo_matrix
    E = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); E = E[E[:, 0] != E[:, 1]]; E = np.concatenate([E, E[:, ::-1]]); A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(v),) * 2).tocsr(); A.data[:] = 1; m = np.zeros(len(v)); m[ring] = 1
    for _ in range(4): m = np.maximum(m, (A @ m > 0) * 1.0)
    m[(v[:, 2] > EAR_Z - .0005) & (v[:, 0] > .02)] = 0; m[v[:, 0] < 1e-6] = 0; i = np.flatnonzero(m); B = A[i]; deg = np.asarray(B.sum(1)).ravel()[:, None]; v = v.copy()
    d, t, _, _ = T.closest(v[i]); N = np.cross(T.e1, T.e2)[np.argsort(T.order)][t]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    for _ in range(n): m = (B @ v) / deg - v[i]; v[i] = T.project(v[i] + .6 * (m - N * (m * N).sum(1)[:, None]))
    return v


def neighbours(f, i): q = f[(f == i).any(1)]; k = np.argwhere(q == i); return np.unique([q[a, (b + s) % 4] for a, b in k for s in (1, 3)])


def ear_edge(v, f, ring, hv, steps=3, side=1):
    """The edges of the ear run on below the cut: the row of vertices under each goes to the outermost points of the sculpt. side: 1 outer edge, -1 inner edge."""
    v = v.copy(); d = EAR_AXIS * side; inr = set(ring.tolist()); i = ring[np.argmax(v[ring, :2] @ d)]; E = hv[(hv[:, 0] > .05) & (hv[:, 1] < .40) & (hv[:, 2] > .70)] if side > 0 else hv[(hv[:, 0] > v[i, 0] - .010) & (hv[:, 0] < .06) & (hv[:, 1] < v[i, 1] + .012) & (hv[:, 1] > .36) & (hv[:, 2] > .74)]
    for k in range(steps):
        n = [j for j in neighbours(f, i) if j not in inr and v[j, 2] < v[i, 2] - .002]
        if not n: break
        j = min(n, key=lambda j: np.linalg.norm(v[j, :2] - v[i, :2]) - .6 * (v[i, 2] - v[j, 2])); s = E[(np.abs(E[:, 2] - v[j, 2]) < .0015) & (np.linalg.norm(E[:, :2] - v[i, :2], axis=1) < .030)]
        if not len(s): break
        v[j] += (s[np.argmax(s[:, :2] @ d)] - v[j]) * (1, .8, .5)[k]; inr.add(j); i = j
    return v


def round_tail(v, f, n=8):
    """The last rows of the tail are pulled into a clean tip."""
    from scipy.sparse import coo_matrix
    E = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); E = np.concatenate([E, E[:, ::-1]]); A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(v),) * 2).tocsr(); A.data[:] = 1; i = np.flatnonzero((v[:, 1] < -.440) & (v[:, 2] < .205) & (v[:, 2] > .12)); B = A[i]; deg = np.asarray(B.sum(1)).ravel()[:, None]; v = v.copy(); on = i[v[i, 0] < 1e-6]
    for _ in range(n): v[i] = v[i] * .5 + .5 * (B @ v) / deg; v[on, 0] = 0
    return v


def add_ear(v, f, hv, ht):
    """Lofts the thin ear: the opening left by the cut keeps its vertices, every slice above repeats them at the same place along its outline."""
    import trimesh
    f = f[~((v[f][:, :, 2].mean(1) > EAR_Z - .0025) & (v[f][:, :, 0].min(1) > .02))]; f = trim_corners(f, lambda l: v[l, 0].min() > .02 and v[l, 2].mean() > .74); L = [l for l in loops(f) if v[l, 2].mean() > EAR_Z - .030 and v[l, 0].min() > .02]; assert len(L) == 1, [(len(l), v[l].mean(0)) for l in loops(f)]; ring = L[0]; v = v.copy(); T = trimesh.Trimesh(hv[:, :], ht[(hv[ht][:, :, 0] > .02).all(1) & (hv[ht][:, :, 2] > EAR_Z - .02).all(1)], process=False)
    way = [None]
    def outline(z):
        s = T.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1.0)); p = np.array(max(s.discrete, key=len))[:-1]; a = p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]; p = p if a.sum() > 0 else p[::-1]        # counter-clockwise from above
        if way[0] is None: d = np.linalg.norm(p[:, None, :2] - p[None, :, :2], axis=-1); i, j = np.unravel_index(d.argmax(), d.shape); i, j = (i, j) if p[i, 0] > p[j, 0] else (j, i)          # starts at the outer edge
        else: q = p[:, :2] @ way[0]; i, j = int(q.argmax()), int(q.argmin())                      # and keeps that side all the way up, also where the tip is round
        u = p[i, :2] - p[j, :2]; u /= np.linalg.norm(u); way[0] = u if way[0] is None else (way[0] * .75 + u * .25) / np.linalg.norm(way[0] * .75 + u * .25); return np.roll(p, -i, 0), (j - i) % len(p)
    def at(p, j, s):                                       # s in 0..1 first side, 1..2 second side
        out = []
        for side, q in ((0, p[:j + 1]), (1, np.concatenate([p[j:], p[:1]]))): c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; out.append(lambda x, q=q, c=c: np.stack([np.interp(x * c[-1], c, q[:, k]) for k in range(3)], -1))
        return np.stack([out[int(min(x, 1.999))](x - int(min(x, 1.999))) for x in s])
    p, j = outline(EAR_Z); fine = np.linspace(0, 2, 801)[:-1]; P = at(p, j, fine); par = fine[np.linalg.norm(v[ring][:, None, :2] - P[None, :, :2], axis=-1).argmin(1)]; o = np.argsort(par); ring = ring[o]; par = par[o]; n = len(ring); half = int(np.clip(np.round((par < 1).sum()), 3, n - 3)); k0 = int(np.argmin(np.minimum(par, 2 - par))); ring = np.roll(ring, -k0); par = np.r_[np.linspace(0, 1, half + 1)[:-1], 1 + np.linspace(0, 1, n - half + 1)[:-1]]; v[ring] = at(p, j, par); V, F, last = [v], [f], ring; n = len(v); top = hv[(hv[:, 0] > .02) & (np.abs(hv[:, 1] - .37) < .06), 2].max(); V, F, last = [v], [f], ring; n = len(v)
    for z in EAR_Z + (top - EAR_Z) * np.array([.13, .27, .41, .55, .68, .80, .89, .95]): V.append(at(*outline(z), par)); new = np.arange(n, n + len(ring)); n += len(ring); F.append(np.stack([last, np.roll(last, -1), np.roll(new, -1), new], 1)); last = new
    tip = hv[(hv[:, 0] > .02) & (hv[:, 2] > top - .002)].mean(0); V.append(tip[None]); F.append(np.stack([last, np.roll(last, -1), np.full(len(ring), n), np.full(len(ring), n)], 1)); return np.concatenate(V), np.concatenate(F), ring


if __name__ == "__main__": {"prep": prep, "finish": finish}[sys.argv[1]](sys.argv[2])
