"""Takes a finished model of ours (data/mesh/<name>.bfm) apart into its loose pieces (every carton, every board) and puts them into a new one, moved, turned or pressed flat.
That is how a pallet that a tank rolled over gets the same cartons as the whole one next to it. The model it comes from stays as it is."""
import os, struct
import numpy as np
from base import *
def un_oct(e):
    e = np.maximum(e.astype(float) / 32767, -1); z = 1 - np.abs(e).sum(1); n = np.stack([e[:, 0], e[:, 1], z], 1); low = z < 0; x, y = e[low, 0], e[low, 1]
    n[low, 0] = (1 - np.abs(y)) * np.where(x >= 0, 1, -1); n[low, 1] = (1 - np.abs(x)) * np.where(y >= 0, 1, -1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
class Parts:
    """level[k] = (distance, [(material, points, normals, uv, colors, number of the loose piece)]), everything per triangle."""
    def __init__(s, name):
        b = open(os.path.join(MESH_DIR, name + ".bfm"), "rb").read(); _, flags, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 28 + 32 + 32
        L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; S = [struct.unpack_from("<II48s", b, o + 56 * i) for i in range(ns)]; o += 56 * ns + 64 * nk
        V = np.frombuffer(b, np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)]), nv, o); o += 32 * nv; C = np.frombuffer(b, "u1", nv * 4, o).reshape(-1, 4); o += 4 * nv; I = np.frombuffer(b, "<u4", ni, o).reshape(-1, 3)
        s.lods = tuple(l[2] for l in L); N = un_oct(V["n"]); s.level = []
        for first, count, _ in L:
            T = [(m.split(b"\0")[0].decode(), I[a // 3:(a + c) // 3]) for a, c, m in S[first:first + count]]; F = np.concatenate([t for _, t in T]); at = np.unique(np.round(V["p"][F.reshape(-1)] / .002).astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3); root = np.arange(at.max() + 1)          # what shares a corner is one piece
            while True:
                low = root[at].min(1); old = root.copy(); [np.minimum.at(root, at[:, k], low) for k in range(3)]; root = root[root]
                if (root == old).all(): break
            piece = np.unique(root[at[:, 0]], return_inverse=True)[1].reshape(-1); q = []; i = 0
            for m, t in T: n = len(t); q.append((m, V["p"][t].astype(float), N[t], V["u0"][t].astype(float), C[t][:, :, :3] / 255.0, piece[i:i + n])); i += n
            s.level.append(q)
    def boxes(s, k=0):
        """Lower and upper corner of every loose piece of one level."""
        n = max(int(q[5].max()) for q in s.level[k]) + 1; lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
        for _, P, _, _, _, c in s.level[k]: [np.minimum.at(lo, c, P[:, j]) for j in range(3)]; [np.maximum.at(hi, c, P[:, j]) for j in range(3)]
        return lo, hi
    def put(s, m, move):
        """move(lo, hi, material) of one piece -> (matrix 3x3, middle it turns about, where that middle goes) or None = leave it away. Pieces of the far levels are asked anew: let the answer hang on their place, not on their number."""
        for k, q in enumerate(s.level):
            lo, hi = s.boxes(k); name = {}
            for mat, _, _, _, _, c in q:
                for i in np.unique(c): name.setdefault(int(i), mat)
            M = {i: move(lo[i], hi[i], name[i]) for i in name}
            with m.lod(k):
                for mat, P, N, U, C, c in q:
                    keep = np.array([M[int(i)] is not None for i in c]); P, N, U, C, c = P[keep], N[keep], U[keep], C[keep], c[keep]
                    if not len(P): continue
                    A = np.stack([M[int(i)][0] for i in c]); a = np.stack([M[int(i)][1] for i in c]); b = np.stack([M[int(i)][2] for i in c]); IT = np.linalg.inv(A).transpose(0, 2, 1); W = np.einsum("nij,nkj->nki", A, P - a[:, None]) + b[:, None]; Q = np.einsum("nij,nkj->nki", IT, N); Q /= np.maximum(np.linalg.norm(Q, axis=2, keepdims=True), 1e-9)
                    m.faces(W, mat, U=np.stack([U[:, :, 0], 1 - U[:, :, 1]], 2), N=Q, C=C)
