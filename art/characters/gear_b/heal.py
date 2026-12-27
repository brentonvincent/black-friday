"""gear_b: repairs texture places in src/gb_hard.npz and src/gb_soft.npz. Plain python with numpy; `build.py geo` calls it, running it twice does no harm.
    python3 art/characters/gear_b/heal.py [--look]      (--look: only say what would change)
Two faults come out of the layout, both show as a crooked or striped triangle:
twins   A part that shares the picture of its twin (buckles, bolts, plates of the spine) gets the places of the first in the order of the faces. Blender numbers the faces of a bevel differently when the copy is bent a little differently,
        then the pictures land on the wrong faces. The copy is laid over the first and every face takes the place of the face it lies on.
rings   The last face of a closed belt or strap runs from the end of the picture back to its beginning, the whole length squeezed into a few centimeters. It gets the piece of the face before it, mirrored."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def flat(p):
    """Triangles laid flat: first corner at 0, second on the x axis."""
    a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; x = np.linalg.norm(a, axis=1); t = a / (x[:, None] + 1e-12); u = (b * t).sum(1); v = np.linalg.norm(b - t * u[:, None], axis=1); return x, u, v


def stretch(p, q):
    """Picture per meter of surface in the direction where it is largest and where it is smallest, and the area of the triangle."""
    x, u, v = flat(p); J = np.zeros((len(p), 2, 2)); d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; J[:, :, 0] = d1 / (x[:, None] + 1e-12); J[:, :, 1] = (d2 - J[:, :, 0] * u[:, None]) / (v[:, None] + 1e-12); return np.linalg.svd(J, compute_uv=False), x * v / 2


def faults(V, F, q, least=.05e-4):
    s, A = stretch(V[F], q); m = np.sqrt(s.prod(1)); o = np.argsort(m); mid = m[o][np.searchsorted(np.cumsum(A[o]), A.sum() / 2)]; return ((s[:, 0] > 4 * mid) | (s[:, 1] < .25 * mid)) & (A > least), A


def ring(V, F, q, bad):
    """Places for faces beside a good one: mirrored from it, and from there on simply continued."""
    q = q.copy(); key = {}; todo = set(np.nonzero(bad)[0].tolist()); done = set(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    for f in range(len(F)):
        for i in range(3): key.setdefault(tuple(sorted((int(F[f, i]), int(F[f, (i + 1) % 3])))), []).append(f)
    while todo:
        best = None
        for f in todo:
            for i in range(3):
                for g in key[tuple(sorted((int(F[f, i]), int(F[f, (i + 1) % 3]))))]:
                    if g != f and g not in todo and n[f] @ n[g] > .6: w = np.linalg.norm(V[F[f, i]] - V[F[f, (i + 1) % 3]]) * (3 if g in done else 1); best = max(best, (w, f, i, g)) if best else (w, f, i, g)
        if best is None: break
        _, f, i, g = best; a, b, c = (int(F[f, (i + k) % 3]) for k in range(3)); at = lambda v: q[g][list(F[g]).index(v)]; o = next(int(v) for v in F[g] if v not in (a, b)); e = V[b] - V[a]; l = np.linalg.norm(e); e = e / l; way = lambda v: (lambda d: ((d @ e), np.linalg.norm(d - e * (d @ e))))(V[v] - V[a]); so, ho = way(o); sc, hc = way(c); along = (at(b) - at(a)) / l; into = (at(o) - at(a) - along * so) / max(ho, 1e-9); q[f][i], q[f][(i + 1) % 3], q[f][(i + 2) % 3] = at(a), at(b), at(a) + along * sc + into * (-hc if g in done else min(hc, ho)); todo.discard(f); done.add(f)
    return q, len(done)


def near(c, P):
    """Distance from points to triangles (points, triangles)."""
    a, b, d = P[:, 0], P[:, 1], P[:, 2]; ab, ad = b - a, d - a; q = c[:, None] - a[None]; d1, d2 = (q * ab).sum(2), (q * ad).sum(2); g11, g22, g12 = (ab * ab).sum(1), (ad * ad).sum(1), (ab * ad).sum(1); det = np.maximum(g11 * g22 - g12 * g12, 1e-20); u, v = (g22 * d1 - g12 * d2) / det, (g11 * d2 - g12 * d1) / det; inside_ = (u >= 0) & (v >= 0) & (u + v <= 1); best = np.where(inside_, np.linalg.norm(q - ab * u[..., None] - ad * v[..., None], axis=2), 9.)
    for o, e in ((a, ab), (a, ad), (b, d - b)): w = c[:, None] - o[None]; k = np.clip((w * e).sum(2) / np.maximum((e * e).sum(1), 1e-20), 0, 1); best = np.minimum(best, np.linalg.norm(w - e * k[..., None], axis=2))
    return best


def twin(P, Q, q):
    """Texture places for the triangles P (a copy) from the triangles Q (the first) with the places q. Returns them and how far the two shapes are apart in the middle (m)."""
    X, Y = np.unique(P.reshape(-1, 3).round(6), axis=0), np.unique(Q.reshape(-1, 3).round(6), axis=0); cx, cy = X.mean(0), Y.mean(0); A, B = (np.linalg.svd(z - z.mean(0), full_matrices=False)[2] for z in (X, Y)); best = None
    for sx in (1, -1):
        for sy in (1, -1):
            D = np.diag([sx, sy, 1.]); D[2, 2] = np.sign(np.linalg.det(B.T @ D @ A)); M = B.T @ D @ A; t = cy - M @ cx
            for _ in range(25): Z = X @ M.T + t; i = np.linalg.norm(Z[:, None] - Y[None], axis=2).argmin(1); a, b = X - cx, Y[i] - Y[i].mean(0); u, _, w = np.linalg.svd(b.T @ a); M = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ w))]) @ w; t = Y[i].mean(0) - M @ cx
            e = np.linalg.norm((X @ M.T + t)[:, None] - Y[None], axis=2).min(1).mean(); best = (e, M, t) if best is None or e < best[0] - 1e-6 else best
    e, M, t = best; Z = P @ M.T + t; n = lambda T: (lambda c: c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-15))(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); big = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) > 1e-9; g = (near(Z.mean(1), Q) + .02 * (1 - n(Z) @ n(Q).T) + 9. * ~big[None]).argmin(1); T, uv = Q[g], q[g]; ab, ad = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; g11, g22, g12 = (ab * ab).sum(1), (ad * ad).sum(1), (ab * ad).sum(1); det = g11 * g22 - g12 * g12; r = Z - T[:, :1]; d1, d2 = (r * ab[:, None]).sum(2), (r * ad[:, None]).sum(2); u, v = (g22[:, None] * d1 - g12[:, None] * d2) / det[:, None], (g11[:, None] * d2 - g12[:, None] * d1) / det[:, None]
    return uv[:, :1] + (uv[:, 1:2] - uv[:, :1]) * u[..., None] + (uv[:, 2:] - uv[:, :1]) * v[..., None], e


def main(look):
    for sheet in ("gb_hard", "gb_soft"):
        path = f"{HERE}/src/{sheet}.npz"; z = dict(np.load(path)); tag = z["solid_tag"]; change = 0; parts = sorted({k.split("/")[0] for k in z if k.endswith("/V")}); one = {}
        for part in parts: V, F, uv, S = (z[f"{part}/{k}"] for k in ("V", "F", "uv", "S")); z[part + "/uv"] = uv = uv.astype(float); one.update({int(s): (part, S == s, V[F[S == s]].astype(float)) for s in np.unique(S)})
        first = {}
        for s in sorted(one):
            part, k, P = one[s]; uv = z[part + "/uv"]; key = (len(P), uv[k].astype(np.float32).tobytes()); was = faults(P.reshape(-1, 3), np.arange(len(P) * 3).reshape(-1, 3), uv[k]); how = []; t = first.setdefault(key, s)
            if t != s:
                Q = one[t][2]; a, b = np.stack(flat(P), 1), np.stack(flat(Q), 1); order = (np.abs(a - b).max(1) < np.maximum(.15 * np.abs(b).max(1), .0004)).mean()
                if order < .9: uv[k], e = twin(P, Q, z[one[t][0] + "/uv"][one[t][1]]); how.append(f"laid over its twin {t}, {e * 1000:.1f} mm apart; only {order * 100:.0f} % of the faces came in the same order")
            V, F = z[part + "/V"].astype(float), z[part + "/F"][k]; b, A = faults(V, F, uv[k]); s_, _ = stretch(V[F], uv[k]); mid = np.median(np.sqrt(s_.prod(1))); c = b & ((A > .8e-4) | (s_[:, 0] > 4 * mid))
            if A[c].sum() > .8e-4 and c.sum() <= 8 and tag[s] in ("belt", "strap", "cuff"): uv[k], n = ring(V, F, uv[k], c); how.append(f"{n} faces from their neighbors")
            if how: b, A = faults(V, F, uv[k]); print(f"[kit] {sheet} {part} {tag[s]} {s}: {was[1][was[0]].sum() * 1e4:.1f} -> {A[b].sum() * 1e4:.1f} cm2 with a crooked picture   ({'; '.join(how)})"); change += 1
        for part in parts: z[part + "/uv"] = z[part + "/uv"].astype(np.float32)
        if change and not look: np.savez_compressed(path, **z)
        print(f"[kit] {sheet}: {change} parts repaired" + (" (not written)" if look and change else ""))


if __name__ == "__main__": main("--look" in sys.argv)
