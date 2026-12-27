"""Reads our .bfm meshes with plain numpy: points, triangles, submeshes, sockets. Millimetres."""
import os, struct
import numpy as np
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"))
_cache = {}
def quat_mat(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def exists(name): return os.path.exists(f"{DATA}/mesh/{name}.bfm")
def mesh(name):
    """dict(P mm, F, sub = [(material, first triangle, count)], sock = name -> 4x4 mm)"""
    if name in _cache: return _cache[name]
    b = open(f"{DATA}/mesh/{name}.bfm", "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92; lods = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; subs = []
    for i in range(ns): a, n = struct.unpack_from("<II", b, o); subs.append((b[o + 8:o + 56].split(b"\0")[0].decode(), a, n)); o += 56
    sock = {}
    for i in range(nk): v = struct.unpack_from("<i3f4f", b, o + 32); m = np.eye(4); m[:3, :3] = quat_mat(v[4:8]); m[:3, 3] = np.array(v[1:4]) * 1e3; sock[b[o:o + 32].split(b"\0")[0].decode()] = m; o += 64
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("r", "V20")], count=nv, offset=o); o += nv * (36 + (8 if fl & 1 else 0)); I = np.frombuffer(b, "<u4", ni, o); f0, n0, _ = lods[0]; F = []; sub = []; k = 0
    for m, a, n in subs[f0:f0 + n0]: F.append(I[a:a + n].reshape(-1, 3)); sub.append((m, k, n // 3)); k += n // 3
    _cache[name] = dict(P=V["p"].astype(float) * 1e3, F=np.concatenate(F).astype(np.int64), sub=sub, sock=sock); return _cache[name]
def corners(name, material, side=0):
    """Per triangle corner of one submesh: dict(uv, N, T, S = sign of the bitangent), the frame that the shader sees. side: only triangles right (1) or left (-1) of the middle."""
    b = open(f"{DATA}/mesh/{name}.bfm", "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92 + 12 * nl; pick = []
    for i in range(ns):
        a, n = struct.unpack_from("<II", b, o)
        if b[o + 8:o + 56].split(b"\0")[0].decode() == material: pick.append((a, n))
        o += 56
    o += 64 * nk; V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); col = np.frombuffer(b, np.uint8, nv * 4, o + 32 * nv).reshape(-1, 4); I = np.frombuffer(b, "<u4", ni, o + nv * (36 + (8 if fl & 1 else 0)))
    def oct(e): e = e.astype(float) / 32767; z = 1 - np.abs(e).sum(1); q = np.where((z < 0)[:, None], (1 - np.abs(e[:, ::-1])) * np.where(e >= 0, 1.0, -1.0), e); v = np.c_[q, z]; return v / np.linalg.norm(v, axis=1, keepdims=True)
    F = np.concatenate([I[a:a + n].reshape(-1, 3) for a, n in pick]).astype(np.int64)
    if side: F = F[np.sign(V["p"][F].mean(1)[:, 0]) == side]
    S = np.where(col[:, 3:4] > 127, 1.0, -1.0); return dict(uv=V["u"][F].astype(float), N=oct(V["n"])[F], T=oct(V["t"])[F], S=S[F])
if __name__ == "__main__":
    import sys
    for n in sys.argv[1:]: m = mesh(n); print(n, "tris", len(m["F"]), "lo", np.round(m["P"].min(0), 1), "hi", np.round(m["P"].max(0), 1), "\n   ", {k: np.round(v[:3, 3], 1).tolist() for k, v in m["sock"].items()}, "\n   ", [s[0] for s in m["sub"]])
