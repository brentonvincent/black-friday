"""Writes skinned meshes, skeletons and pose clips in the game's formats (src/asset/formats.h) from plain numpy arrays, no Blender. Game axes, metres. Counterpart: art/lib/bfcheck.py."""
import os, struct
import numpy as np
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"))

def oct_(n):
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); p = n[:, :2] / np.abs(n).sum(1, keepdims=True); neg = n[:, 2] < 0
    q = (1 - np.abs(p[:, ::-1])) * np.where(p >= 0, 1.0, -1.0); p[neg] = q[neg]; return np.round(np.clip(p, -1, 1) * 32767).astype(np.int16)

def quat(R):
    """x y z w of a rotation matrix."""
    K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3
    w, v = np.linalg.eigh(K); q = v[:, np.argmax(w)]; return q if q[3] >= 0 else -q

def tangents(P, N, uv, F):
    """Per corner tangent and sign. uv: v runs down like picture rows, green of the normal map points up."""
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; d1, d2 = b - a, c - a; w1, w2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; det = w1[:, 0] * w2[:, 1] - w2[:, 0] * w1[:, 1]; det = np.where(np.abs(det) < 1e-14, 1e-14, det)
    T = (d1 * w2[:, 1:] - d2 * w1[:, 1:]) / det[:, None]; B = (d2 * w1[:, :1] - d1 * w2[:, :1]) / det[:, None]; return T, B

def mesh(name, lods, skeleton="", sockets=()):
    """lods: [(max distance, [part])]; part = dict(P, N per point, F triangles, uv per corner (n,3,2), J, W per point (n,4), col per point (n,3) 0..1, mats = one or several material names that share the triangles)."""
    V = []; I = []; subs = []; recs = []; base = 0; nidx = 0
    for dist, parts in lods:
        first = len(subs); named = []
        for p in parts:
            P, N, F, uv = p["P"], p["N"], p["F"], p["uv"]; T, B = tangents(P, N, uv, F); key = np.concatenate([F.reshape(-1, 1).astype(np.int64), np.round(uv.reshape(-1, 2) * 2 ** 20).astype(np.int64)], 1); u, at, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
            ts = np.zeros((len(u), 3)); bs = np.zeros((len(u), 3)); area = np.repeat(np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1), 3)[:, None]; un = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-20)
            np.add.at(ts, inv, un(np.repeat(T, 3, 0)) * area); np.add.at(bs, inv, un(np.repeat(B, 3, 0)) * area); vi = u[:, 0]; n = N[vi]; t = ts - n * (ts * n).sum(1, keepdims=True); bad = np.linalg.norm(t, axis=1) < 1e-12; t[bad] = np.cross(n[bad], [0.3, 0.9, 0.1]); t = un(t); sgn = np.where((np.cross(n, t) * -bs).sum(1) >= 0, 255, 0)
            r = np.zeros(len(u), dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2), ("c", "u1", 4), ("j", "u1", 4), ("w", "u1", 4)]); r["p"] = P[vi]; r["n"] = oct_(n); r["t"] = oct_(t); r["u0"] = uv.reshape(-1, 2)[at]; col = p.get("col"); r["c"][:, :3] = np.round(np.clip(col[vi], 0, 1) * 255) if col is not None else (255, 0, 0); r["c"][:, 3] = sgn
            w = p["W"][vi]; j = p["J"][vi]; q = np.round(w / np.maximum(w.sum(1, keepdims=True), 1e-9) * 255).astype(int); q[np.arange(len(q)), q.argmax(1)] += 255 - q.sum(1); r["j"] = j; r["w"] = q
            tri = inv.reshape(-1, 3); tri = order(tri); V.append(r); idx = (tri + base).astype(np.uint32).reshape(-1); base += len(r); mats = p["mats"] if isinstance(p["mats"], (list, tuple)) else [p["mats"]]; named += [(m, nidx, len(idx)) for m in mats]; I.append(idx); nidx += len(idx)
        for m, a, n in sorted(named): subs.append((a, n, m))
        recs.append((first, len(subs) - first, float(dist)))
    V = np.concatenate(V); I = np.concatenate(I); lo, hi = V["p"].min(0), V["p"].max(0); area = 0.0; path = os.path.join(DATA, "mesh", name + ".bfm"); tmp = path + ".new"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<7I", 0x334D4642, (1 if skeleton else 0) | 8, len(V), len(I), len(recs), len(subs), len(sockets))); f.write(struct.pack("<8f", *lo, *hi, area, .7)); f.write(skeleton.encode()[:31].ljust(32, b"\0"))
        for a, n, d in recs: f.write(struct.pack("<IIf", a, n, d))
        for a, n, m in subs: f.write(struct.pack("<II", a, n)); f.write(m.encode()[:47].ljust(48, b"\0"))
        for n, b, t, q in sockets: f.write(n.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<i3f4f", b, *t, *q))
        s = np.zeros(len(V), dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)])
        for k in s.dtype.names: s[k] = V[k]
        f.write(s.tobytes()); f.write(V["c"].tobytes())
        if skeleton: e = np.zeros(len(V), dtype=[("j", "u1", 4), ("w", "u1", 4)]); e["j"] = V["j"]; e["w"] = V["w"]; f.write(e.tobytes())
        f.write(I.tobytes())
    os.replace(tmp, path); print(f"mesh {name}: {len(V)} vertices, triangles {[sum(subs[k][1] for k in range(a, a + 1)) // 3 for a, n, _ in recs]} in the first part, materials {sorted(set(m for _, _, m in subs))}")

def order(tri):
    """Neighbouring triangles one after the other, so that the card shades each point once."""
    return tri[np.argsort(tri.min(1), kind="stable")]

def skeleton(name, bones):
    """bones: [(name, parent name or None, 4x4 model space)]"""
    ix = {n: i for i, (n, _, _) in enumerate(bones)}; path = os.path.join(DATA, "anim", name + ".bfs"); M = {n: m for n, _, m in bones}
    with open(path + ".new", "wb") as f:
        f.write(struct.pack("<II", 0x31534642, len(bones)))
        for n, p, m in bones:
            l = np.linalg.inv(M[p]) @ m if p else m; inv = np.linalg.inv(m); assert p is None or ix[p] < ix[n]
            f.write(n.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<i3f4f", ix[p] if p else -1, *l[:3, 3], *quat(l[:3, :3]))); f.write(struct.pack("<16f", *[inv[r, c] for c in range(4) for r in range(4)]))
    os.replace(path + ".new", path); print(f"skeleton {name}: {len(bones)} bones")

def clips(name, bones, clips_):
    """clips_: [(clip name, [dict bone -> 4x4 local])], one or more frames each; bones that are missing keep their rest pose."""
    M = {n: m for n, _, m in bones}; loc = {n: (np.linalg.inv(M[p]) @ m if p else m) for n, p, m in bones}; path = os.path.join(DATA, "anim", name + ".bfa"); total = 0; rec = []; out = []
    for cn, frames in clips_:
        rec.append((cn, len(frames), total)); total += len(frames)
        for fr in frames:
            for n, _, _ in bones: m = fr.get(n, loc[n]); out.append(struct.pack("<4h3f", *[int(round(np.clip(v, -1, 1) * 32767)) for v in quat(m[:3, :3])], *m[:3, 3]))
    with open(path + ".new", "wb") as f:
        f.write(struct.pack("<III", 0x31414642, len(rec), len(bones)))
        for cn, n, first in rec: f.write(cn.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<IfIIf", n, 30.0, 0, first, 0.0))
        f.write(b"".join(out))
    os.replace(path + ".new", path); print(f"clips {name}: {len(rec)}")
